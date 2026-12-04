from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from rapidfuzz import fuzz

from app.extraction.deterministic import extract_arxiv_id, normalize_doi
from app.providers.base import CandidateBiblio
from app.reporting.formatters import format_corrected_citations
from app.schemas import (
    CandidateRecord,
    FieldComparison,
    FieldMatchState,
    FormattedCitations,
    IntegrityFlag,
    MatchStrength,
    ParsedCitation,
    ProviderTrace,
    ProviderTraceStatus,
    ResolutionReason,
    VerificationStatus,
)
from app.verification.matcher import compare_fields, score_candidate
from app.verification.normalization import normalize_title, normalize_venue


@dataclass
class ClassificationOutput:
    status: VerificationStatus
    resolution_reason: ResolutionReason
    match_strength: MatchStrength
    match_score: Optional[float]
    flags: list[IntegrityFlag]
    explanation: str
    field_diffs: list[FieldComparison]
    selected_candidate: Optional[CandidateRecord]
    alternate_candidates: list[CandidateRecord]
    corrected_citations: Optional[FormattedCitations]
    selected_candidate_id: Optional[str]


def _are_same_work(a: CandidateRecord, b: CandidateRecord) -> bool:
    doi_a = normalize_doi(a.doi)
    doi_b = normalize_doi(b.doi)
    if doi_a and doi_b and doi_a == doi_b:
        return True
    arx_a = a.arxiv_id.lower() if a.arxiv_id else None
    arx_b = b.arxiv_id.lower() if b.arxiv_id else None
    if arx_a and arx_b and arx_a == arx_b:
        return True
    title_sim = fuzz.token_sort_ratio(normalize_title(a.title), normalize_title(b.title))
    if title_sim >= 90.0:
        # Compatible first author or one lacks authors
        if not a.authors or not b.authors:
            return True
        sur_a = a.authors[0].split()[-1].lower()
        sur_b = b.authors[0].split()[-1].lower()
        if sur_a == sur_b or fuzz.ratio(sur_a, sur_b) >= 85.0:
            return True
    return False


def _assess_strength(parsed: ParsedCitation, cand: CandidateRecord, diffs: dict[str, FieldComparison]) -> MatchStrength:
    title_diff = diffs["title"]
    author_diff = diffs["authors"]
    doi_diff = diffs["doi"]
    arxiv_diff = diffs["arxiv_id"]

    # Pure identifier lookup
    if not parsed.title:
        if doi_diff.state == FieldMatchState.match or arxiv_diff.state == FieldMatchState.match:
            return MatchStrength.high
        return MatchStrength.insufficient_evidence

    title_sim = title_diff.similarity or 0.0

    # High identity: exact identifier + compatible title, or very strong title + compatible authors (or authors omitted)
    if (doi_diff.state == FieldMatchState.match or arxiv_diff.state == FieldMatchState.match) and title_sim >= 75.0:
        return MatchStrength.high

    if title_sim >= 90.0:
        if author_diff.state in (
            FieldMatchState.match,
            FieldMatchState.partial,
            FieldMatchState.missing_in_input,
            FieldMatchState.missing_in_source,
        ):
            return MatchStrength.high
        # Strong title match even if authors were swapped in a Frankenstein reference (F03: ResNet title + wrong authors)
        if title_sim >= 95.0 and len(normalize_title(parsed.title).split()) >= 4:
            return MatchStrength.high

    if title_sim >= 78.0 and author_diff.state in (FieldMatchState.match, FieldMatchState.partial):
        return MatchStrength.moderate

    if title_sim >= 65.0 and cand.match_score >= 60.0:
        return MatchStrength.low

    return MatchStrength.insufficient_evidence


def _pick_preferred_same_work_candidate(
    parsed: ParsedCitation,
    ranked: list[CandidateRecord],
    biblio_by_candidate: Optional[dict[str, CandidateBiblio]] = None,
) -> list[CandidateRecord]:
    """
    When the top candidate is tied/near-tied with another record for the SAME work
    (e.g. arXiv preprint vs Crossref/OpenAlex published record), order the preferred
    record matching the citation's identifier/venue intent first.
    """
    if len(ranked) < 2:
        return ranked

    top = ranked[0]
    same_work_group = [top]
    others = []
    for c in ranked[1:]:
        if _are_same_work(top, c) and abs(top.match_score - c.match_score) <= 10.0:
            same_work_group.append(c)
        else:
            others.append(c)

    if len(same_work_group) == 1:
        return ranked

    bib_map = biblio_by_candidate or {}

    def preference_key(c: CandidateRecord) -> tuple[int, int, int, float]:
        # 1. Prefer exact DOI or arXiv match to input
        id_match = 0
        if parsed.doi and normalize_doi(c.doi) == normalize_doi(parsed.doi):
            id_match = 2
        elif parsed.arxiv_id and c.arxiv_id and c.arxiv_id.lower() == parsed.arxiv_id.lower():
            if not parsed.doi and (c.publication_type == "preprint" or normalize_venue(c.venue) == "arxiv"):
                id_match = 2
            else:
                id_match = 1
        # 2. Prefer record that carries retraction/update notice so integrity signal isn't hidden
        has_notice = 1 if (c.is_retracted or c.update_notice) else 0
        # 3. Prefer richer bibliographic metadata (DOI + venue + authors + volume/issue/pages/article_number)
        bib = bib_map.get(c.candidate_id)
        bib_richness = 0
        if bib is not None:
            bib_richness = (
                int(bool(bib.volume))
                + int(bool(bib.issue))
                + int(bool(bib.pages))
                + (2 if bib.article_number else 0)
            )
        richness = int(bool(c.doi)) + int(bool(c.venue)) + int(bool(c.authors)) + bib_richness
        return (id_match, has_notice, richness, c.match_score)

    same_work_group.sort(key=preference_key, reverse=True)
    return same_work_group + others


def _collect_integrity_flags(
    *,
    parsed: ParsedCitation,
    selected: Optional[CandidateRecord],
    all_candidates: list[CandidateRecord],
    diffs: dict[str, FieldComparison],
    doi_lookup_outcomes: dict[str, Optional[str]],
    doi_resolved_candidates: list[CandidateRecord],
    is_intentional_preprint: bool,
) -> list[IntegrityFlag]:
    flags: list[IntegrityFlag] = []

    def add_flag(f: IntegrityFlag) -> None:
        if f not in flags:
            flags.append(f)

    # DOI policy flags
    if parsed.doi:
        norm_sub_doi = normalize_doi(parsed.doi)
        if doi_resolved_candidates:
            # Check if resolved DOI record matches the selected work (or submitted title/authors)
            if selected is not None:
                if normalize_doi(selected.doi) != norm_sub_doi:
                    add_flag(IntegrityFlag.doi_mismatch)
            else:
                # No strong identity match at all, yet DOI resolved to a work whose title disagrees
                resolved = doi_resolved_candidates[0]
                if parsed.title and fuzz.token_sort_ratio(normalize_title(parsed.title), normalize_title(resolved.title)) < 65.0:
                    add_flag(IntegrityFlag.doi_mismatch)
        else:
            statuses = [v for v in doi_lookup_outcomes.values() if v is not None]
            if statuses and all(s == "not_found" for s in statuses):
                add_flag(IntegrityFlag.doi_not_resolved)

    if selected is None:
        return flags

    # Field mismatch flags
    if diffs["title"].state == FieldMatchState.mismatch:
        add_flag(IntegrityFlag.title_mismatch)
    if diffs["authors"].state == FieldMatchState.mismatch:
        add_flag(IntegrityFlag.author_mismatch)
    if diffs["year"].state == FieldMatchState.mismatch:
        add_flag(IntegrityFlag.year_mismatch)
    if diffs["venue"].state == FieldMatchState.mismatch:
        add_flag(IntegrityFlag.venue_mismatch)
    if diffs["doi"].state == FieldMatchState.mismatch:
        # Check if submitted DOI actually resolved to another work
        if doi_resolved_candidates:
            add_flag(IntegrityFlag.doi_mismatch)

    # Missing field flags (only when source exposes them and not intentionally omitted for preprint)
    if diffs["year"].state == FieldMatchState.missing_in_input:
        add_flag(IntegrityFlag.missing_year)
    if diffs["venue"].state == FieldMatchState.missing_in_input and not is_intentional_preprint:
        add_flag(IntegrityFlag.missing_venue)
    if diffs["doi"].state == FieldMatchState.missing_in_input and not is_intentional_preprint:
        add_flag(IntegrityFlag.missing_doi)

    # Retraction / correction / expression of concern across corroborating records for same work
    related_records = [selected] + [c for c in all_candidates if _are_same_work(selected, c)]
    for rec in related_records:
        if rec.is_retracted:
            add_flag(IntegrityFlag.retraction_notice)
        notice_lower = (rec.update_notice or "").lower()
        if "retract" in notice_lower:
            add_flag(IntegrityFlag.retraction_notice)
        if "concern" in notice_lower:
            add_flag(IntegrityFlag.expression_of_concern)
        if "correct" in notice_lower or "errat" in notice_lower or "corrig" in notice_lower:
            add_flag(IntegrityFlag.correction_notice)

    # Preprint / version relationship flags
    has_preprint = any(
        c.publication_type == "preprint" or normalize_venue(c.venue) == "arxiv" or bool(c.arxiv_id)
        for c in related_records
    )
    has_published = any(
        bool(c.doi) and not (c.doi or "").lower().startswith("10.48550/arxiv.")
        and c.publication_type != "preprint"
        and normalize_venue(c.venue) != "arxiv"
        for c in related_records
    )
    if has_preprint and has_published:
        add_flag(IntegrityFlag.preprint_vs_published)
    elif has_preprint and not has_published and (
        selected.publication_type == "preprint" or normalize_venue(selected.venue) == "arxiv"
    ):
        add_flag(IntegrityFlag.preprint_only)

    return flags


def _build_explanation(
    *,
    status: VerificationStatus,
    resolution_reason: ResolutionReason,
    parsed: ParsedCitation,
    selected: Optional[CandidateRecord],
    diffs: list[FieldComparison],
    flags: list[IntegrityFlag],
    traces: list[ProviderTrace],
) -> str:
    ok_sources = sorted({t.provider.value for t in traces if t.status == ProviderTraceStatus.ok})
    no_match_sources = sorted({t.provider.value for t in traces if t.status == ProviderTraceStatus.no_match})
    failed_sources = sorted(
        {
            f"{t.provider.value} ({t.status.value})"
            for t in traces
            if t.status in (
                ProviderTraceStatus.timeout,
                ProviderTraceStatus.rate_limited,
                ProviderTraceStatus.auth_error,
                ProviderTraceStatus.error,
            )
        }
    )

    parts: list[str] = []

    if status == VerificationStatus.unresolved:
        parts.append(
            "We could not establish a sufficiently reliable match in the scholarly sources checked. "
            "This does not prove that the work does not exist."
        )
        if IntegrityFlag.doi_not_resolved in flags:
            parts.append(
                f"Exact lookup for submitted DOI '{parsed.doi}' returned no record in the responding registry."
            )
        if IntegrityFlag.doi_mismatch in flags:
            parts.append(
                f"Submitted DOI '{parsed.doi}' resolved to a different work that does not match the submitted title/authors."
            )
    elif status == VerificationStatus.conflicting_records:
        parts.append(
            "Multiple plausible candidate records were retrieved with closely ranked scores or irreconcilable metadata."
        )
    elif status == VerificationStatus.metadata_mismatch and selected is not None:
        mismatched = [d.field for d in diffs if d.state == FieldMatchState.mismatch]
        parts.append(
            f"A strong identity match was located in {selected.provider.value} ('{selected.title}'), "
            f"but submitted fields disagree on: {', '.join(mismatched)}."
        )
    elif status == VerificationStatus.incomplete and selected is not None:
        missing = [d.field for d in diffs if d.state == FieldMatchState.missing_in_input]
        parts.append(
            f"The cited work was identified in {selected.provider.value} ('{selected.title}'), "
            f"with no material contradiction, but the submitted reference omits: {', '.join(missing) or 'key bibliographic fields'}."
        )
    elif status == VerificationStatus.verified_match and selected is not None:
        parts.append(
            f"Submitted fields match the retrieved scholarly record in {selected.provider.value} ('{selected.title}')."
        )

    if IntegrityFlag.retraction_notice in flags:
        parts.append(
            "Independent integrity alert: source metadata indicates this work carries a retraction notice."
        )
    if IntegrityFlag.expression_of_concern in flags:
        parts.append("Independent integrity alert: an expression of concern is linked to this record.")
    if IntegrityFlag.correction_notice in flags:
        parts.append("Note: a published correction or erratum notice is linked to this record.")
    if IntegrityFlag.preprint_vs_published in flags:
        parts.append("Version note: both an arXiv preprint and a published version exist in retrieved records.")

    if ok_sources:
        parts.append(f"Supporting sources queried: {', '.join(ok_sources)}.")
    if no_match_sources:
        parts.append(f"Sources returning no match: {', '.join(no_match_sources)}.")
    if failed_sources:
        parts.append(f"Unavailable or failed sources: {', '.join(failed_sources)}.")

    if status == VerificationStatus.unresolved:
        parts.append("Next step: verify the title, DOI, or venue manually or supply a direct identifier.")
    elif status == VerificationStatus.conflicting_records:
        parts.append("Next step: inspect the alternate candidates and select the intended record.")
    elif status in (VerificationStatus.metadata_mismatch, VerificationStatus.incomplete):
        parts.append("Next step: review the field differences and inspect the evidence URL before accepting a correction.")

    return " ".join(parts)


def classify_reference(
    *,
    parsed: ParsedCitation,
    candidates: list[CandidateRecord],
    traces: list[ProviderTrace],
    doi_lookup_outcomes: dict[str, Optional[str]],
    doi_resolved_candidates: list[CandidateRecord],
    forced_candidate_id: Optional[str] = None,
    biblio_by_candidate: Optional[dict[str, CandidateBiblio]] = None,
) -> ClassificationOutput:
    """
    Deterministic classification engine implementing docs/06_VERIFICATION_ENGINE.md.
    """
    bib_map = biblio_by_candidate or {}
    # Rank all candidates
    scored: list[CandidateRecord] = []
    for cand in candidates:
        s = score_candidate(parsed, cand)
        scored.append(cand.model_copy(update={"match_score": s}))
    scored.sort(key=lambda c: c.match_score, reverse=True)

    # Human-selected candidate override (still uses deterministic field diffs & status rules!)
    if forced_candidate_id:
        forced = next((c for c in scored if c.candidate_id == forced_candidate_id), None)
        if forced is not None:
            alternates = [c for c in scored if c.candidate_id != forced_candidate_id]
            return _classify_against_selected(
                parsed=parsed,
                selected=forced,
                alternates=alternates,
                all_candidates=scored,
                traces=traces,
                doi_lookup_outcomes=doi_lookup_outcomes,
                doi_resolved_candidates=doi_resolved_candidates,
                human_selected=True,
                biblio=bib_map.get(forced.candidate_id),
            )

    scored = _pick_preferred_same_work_candidate(parsed, scored, bib_map)

    if not scored:
        has_enough_input = bool(
            parsed.doi or parsed.arxiv_id or (parsed.title and len(parsed.title.split()) >= 3)
        )
        failed_providers = any(
            t.status
            in (
                ProviderTraceStatus.timeout,
                ProviderTraceStatus.rate_limited,
                ProviderTraceStatus.auth_error,
                ProviderTraceStatus.error,
            )
            for t in traces
        )
        ok_providers = any(t.status == ProviderTraceStatus.ok for t in traces)
        if not has_enough_input:
            reason = ResolutionReason.insufficient_input
        elif failed_providers and not ok_providers:
            reason = ResolutionReason.insufficient_provider_coverage
        else:
            reason = ResolutionReason.no_candidate_match

        flags = _collect_integrity_flags(
            parsed=parsed,
            selected=None,
            all_candidates=[],
            diffs={},
            doi_lookup_outcomes=doi_lookup_outcomes,
            doi_resolved_candidates=doi_resolved_candidates,
            is_intentional_preprint=False,
        )
        explanation = _build_explanation(
            status=VerificationStatus.unresolved,
            resolution_reason=reason,
            parsed=parsed,
            selected=None,
            diffs=[],
            flags=flags,
            traces=traces,
        )
        return ClassificationOutput(
            status=VerificationStatus.unresolved,
            resolution_reason=reason,
            match_strength=MatchStrength.insufficient_evidence,
            match_score=None,
            flags=flags,
            explanation=explanation,
            field_diffs=[],
            selected_candidate=None,
            alternate_candidates=[],
            corrected_citations=None,
            selected_candidate_id=None,
        )

    top = scored[0]
    top_diffs_list = compare_fields(parsed, top)
    top_diffs = {d.field: d for d in top_diffs_list}
    strength = _assess_strength(parsed, top, top_diffs)

    # Check ambiguity between top two DISTINCT works
    distinct_runner_up: Optional[CandidateRecord] = None
    for cand in scored[1:]:
        if not _are_same_work(top, cand):
            distinct_runner_up = cand
            break

    if (
        distinct_runner_up is not None
        and top.match_score >= 65.0
        and distinct_runner_up.match_score >= 65.0
        and (top.match_score - distinct_runner_up.match_score) < 8.0
    ):
        flags = _collect_integrity_flags(
            parsed=parsed,
            selected=None,
            all_candidates=scored,
            diffs=top_diffs,
            doi_lookup_outcomes=doi_lookup_outcomes,
            doi_resolved_candidates=doi_resolved_candidates,
            is_intentional_preprint=False,
        )
        explanation = _build_explanation(
            status=VerificationStatus.conflicting_records,
            resolution_reason=ResolutionReason.ambiguous_candidates,
            parsed=parsed,
            selected=None,
            diffs=top_diffs_list,
            flags=flags,
            traces=traces,
        )
        return ClassificationOutput(
            status=VerificationStatus.conflicting_records,
            resolution_reason=ResolutionReason.ambiguous_candidates,
            match_strength=MatchStrength.low,
            match_score=top.match_score,
            flags=flags,
            explanation=explanation,
            field_diffs=top_diffs_list,
            selected_candidate=None,
            alternate_candidates=scored[:6],
            corrected_citations=None,
            selected_candidate_id=None,
        )

    # Unresolved if top candidate does not meet identity evidence threshold
    if strength in (MatchStrength.low, MatchStrength.insufficient_evidence):
        has_enough_input = bool(
            parsed.doi or parsed.arxiv_id or (parsed.title and len(parsed.title.split()) >= 3)
        )
        failed_providers = any(
            t.status
            in (
                ProviderTraceStatus.timeout,
                ProviderTraceStatus.rate_limited,
                ProviderTraceStatus.auth_error,
                ProviderTraceStatus.error,
            )
            for t in traces
        )
        if not has_enough_input:
            reason = ResolutionReason.insufficient_input
        elif (
            distinct_runner_up is not None
            and top.match_score >= 60.0
            and (top.match_score - distinct_runner_up.match_score) < 8.0
        ):
            reason = ResolutionReason.ambiguous_candidates
        elif failed_providers and not any(t.status == ProviderTraceStatus.ok for t in traces):
            reason = ResolutionReason.insufficient_provider_coverage
        else:
            reason = ResolutionReason.no_candidate_match

        flags = _collect_integrity_flags(
            parsed=parsed,
            selected=None,
            all_candidates=scored,
            diffs=top_diffs,
            doi_lookup_outcomes=doi_lookup_outcomes,
            doi_resolved_candidates=doi_resolved_candidates,
            is_intentional_preprint=False,
        )
        explanation = _build_explanation(
            status=VerificationStatus.unresolved,
            resolution_reason=reason,
            parsed=parsed,
            selected=None,
            diffs=top_diffs_list,
            flags=flags,
            traces=traces,
        )
        return ClassificationOutput(
            status=VerificationStatus.unresolved,
            resolution_reason=reason,
            match_strength=strength,
            match_score=top.match_score,
            flags=flags,
            explanation=explanation,
            field_diffs=[],
            selected_candidate=None,
            alternate_candidates=scored[:5],
            corrected_citations=None,
            selected_candidate_id=None,
        )

    return _classify_against_selected(
        parsed=parsed,
        selected=top,
        alternates=scored[1:6],
        all_candidates=scored,
        traces=traces,
        doi_lookup_outcomes=doi_lookup_outcomes,
        doi_resolved_candidates=doi_resolved_candidates,
        human_selected=False,
        biblio=bib_map.get(top.candidate_id),
    )


def _classify_against_selected(
    *,
    parsed: ParsedCitation,
    selected: CandidateRecord,
    alternates: list[CandidateRecord],
    all_candidates: list[CandidateRecord],
    traces: list[ProviderTrace],
    doi_lookup_outcomes: dict[str, Optional[str]],
    doi_resolved_candidates: list[CandidateRecord],
    human_selected: bool,
    biblio: Optional[CandidateBiblio] = None,
) -> ClassificationOutput:
    diffs_list = compare_fields(parsed, selected)
    diffs = {d.field: d for d in diffs_list}
    strength = _assess_strength(parsed, selected, diffs)

    is_intentional_preprint = bool(
        parsed.arxiv_id
        and not parsed.doi
        and (
            selected.publication_type == "preprint"
            or normalize_venue(selected.venue) == "arxiv"
            or selected.arxiv_id == parsed.arxiv_id
        )
    )

    flags = _collect_integrity_flags(
        parsed=parsed,
        selected=selected,
        all_candidates=all_candidates,
        diffs=diffs,
        doi_lookup_outcomes=doi_lookup_outcomes,
        doi_resolved_candidates=doi_resolved_candidates,
        is_intentional_preprint=is_intentional_preprint,
    )

    # Status decision order (docs/06 Section 6):
    # 4. Metadata mismatch
    has_material_mismatch = any(d.state == FieldMatchState.mismatch for d in diffs_list) or (
        IntegrityFlag.doi_mismatch in flags
    )
    if has_material_mismatch:
        status = VerificationStatus.metadata_mismatch
    else:
        # 5. Incomplete
        missing_key_fields = (
            diffs["title"].state == FieldMatchState.missing_in_input
            or diffs["authors"].state == FieldMatchState.missing_in_input
            or diffs["year"].state == FieldMatchState.missing_in_input
            or (diffs["venue"].state == FieldMatchState.missing_in_input and not is_intentional_preprint)
            or (
                diffs["doi"].state == FieldMatchState.missing_in_input
                and not is_intentional_preprint
                and parsed.arxiv_id is None
            )
        )
        if missing_key_fields:
            status = VerificationStatus.incomplete
        else:
            status = VerificationStatus.verified_match

    # Correction safety (docs/06 Section 9)
    correction_allowed = (
        status in (VerificationStatus.verified_match, VerificationStatus.metadata_mismatch, VerificationStatus.incomplete)
        and (strength == MatchStrength.high or human_selected)
        and (IntegrityFlag.doi_mismatch not in flags or human_selected)
        and bool(selected.title)
    )
    corrected = (
        format_corrected_citations(selected, biblio=biblio) if correction_allowed else None
    )

    explanation = _build_explanation(
        status=status,
        resolution_reason=ResolutionReason.strong_identity_match,
        parsed=parsed,
        selected=selected,
        diffs=diffs_list,
        flags=flags,
        traces=traces,
    )

    return ClassificationOutput(
        status=status,
        resolution_reason=ResolutionReason.strong_identity_match,
        match_strength=strength,
        match_score=selected.match_score,
        flags=flags,
        explanation=explanation,
        field_diffs=diffs_list,
        selected_candidate=selected,
        alternate_candidates=alternates,
        corrected_citations=corrected,
        selected_candidate_id=selected.candidate_id,
    )
