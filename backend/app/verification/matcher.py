from __future__ import annotations

from typing import Optional

from rapidfuzz import fuzz

from app.extraction.deterministic import extract_arxiv_id, normalize_doi
from app.schemas import (
    CandidateRecord,
    FieldComparison,
    FieldMatchState,
    ParsedCitation,
)
from app.verification.normalization import (
    has_et_al_indicator,
    normalize_text,
    normalize_title,
    normalize_venue,
    parse_person_name,
)


def _author_compatible(sub_author: str, cand_author: str) -> tuple[bool, bool]:
    """
    Returns (surname_matches, initials_compatible).
    Handles compound surnames (e.g., 'Siva Kumar' vs 'Kumar') conservatively.
    """
    sub_sur, sub_init = parse_person_name(sub_author)
    cand_sur, cand_init = parse_person_name(cand_author)
    if not sub_sur or not cand_sur:
        return False, False

    surname_match = sub_sur == cand_sur
    if not surname_match:
        # Handle compound surname overlap or minor diacritic/hyphenation difference
        sub_tokens = set(sub_sur.split())
        cand_tokens = set(cand_sur.split())
        if sub_tokens and cand_tokens and (sub_tokens.issubset(cand_tokens) or cand_tokens.issubset(sub_tokens)):
            surname_match = True
        elif fuzz.ratio(sub_sur, cand_sur) >= 90.0:
            surname_match = True

    if not surname_match:
        return False, False

    if not sub_init or not cand_init:
        return True, True

    # Compare first initial strictly; check remaining initials prefix-compatibly
    if sub_init[0] != cand_init[0]:
        return True, False
    min_len = min(len(sub_init), len(cand_init))
    initials_ok = sub_init[:min_len] == cand_init[:min_len]
    return True, initials_ok


def compare_authors(
    submitted: list[str],
    candidate: list[str],
    *,
    has_et_al: bool,
) -> FieldComparison:
    sub_str = "; ".join(submitted) + (" et al." if has_et_al and submitted else "") if submitted else None
    cand_str = "; ".join(candidate) if candidate else None

    if not submitted and not candidate:
        return FieldComparison(
            field="authors",
            submitted=None,
            verified=None,
            similarity=None,
            state=FieldMatchState.not_comparable,
            reason="Authors were omitted in both the submitted citation and the source record.",
        )
    if not submitted:
        return FieldComparison(
            field="authors",
            submitted=None,
            verified=cand_str,
            similarity=None,
            state=FieldMatchState.missing_in_input,
            reason="Authors were omitted in the submitted citation.",
        )
    if not candidate:
        return FieldComparison(
            field="authors",
            submitted=sub_str,
            verified=None,
            similarity=None,
            state=FieldMatchState.missing_in_source,
            reason="Source record does not list authors.",
        )

    # First author compatibility
    first_sur_ok, first_init_ok = _author_compatible(submitted[0], candidate[0])

    # Match each submitted author to candidate authors (preserving order tracking)
    matched_positions: list[int] = []
    unmatched_submitted: list[str] = []
    initial_mismatches = 0

    for sub_auth in submitted:
        found_pos: Optional[int] = None
        found_init_ok = False
        for idx, cand_auth in enumerate(candidate):
            sur_ok, init_ok = _author_compatible(sub_auth, cand_auth)
            if sur_ok:
                found_pos = idx
                found_init_ok = init_ok
                break
        if found_pos is not None:
            matched_positions.append(found_pos)
            if not found_init_ok:
                initial_mismatches += 1
        else:
            unmatched_submitted.append(sub_auth)

    sub_match_ratio = len(matched_positions) / len(submitted)
    # Check order preservation among matched positions
    in_order = matched_positions == sorted(matched_positions)

    if has_et_al:
        # Abbreviated list: penalize only if first author disagrees or submitted co-authors are absent from candidate
        sim = round(sub_match_ratio * (100.0 if in_order else 85.0), 1)
        if not first_sur_ok or unmatched_submitted:
            return FieldComparison(
                field="authors",
                submitted=sub_str,
                verified=cand_str,
                similarity=sim,
                state=FieldMatchState.mismatch,
                reason=(
                    "First author or listed co-authors disagree with the source record"
                    + (f" (unmatched: {', '.join(unmatched_submitted)})." if unmatched_submitted else ".")
                ),
            )
        if not first_init_ok or initial_mismatches > 0:
            return FieldComparison(
                field="authors",
                submitted=sub_str,
                verified=cand_str,
                similarity=max(75.0, sim - 10.0),
                state=FieldMatchState.partial,
                reason="Author surnames match (with 'et al.' abbreviation), though initials differ slightly.",
            )
        return FieldComparison(
            field="authors",
            submitted=sub_str,
            verified=cand_str,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="Submitted author prefix matches the source record; 'et al.' recognized as abbreviation.",
        )

    # Full author list (no et al.)
    cand_coverage = len(set(matched_positions)) / len(candidate)
    combined_sim = round(((sub_match_ratio * 0.7) + (cand_coverage * 0.3)) * 100.0, 1)

    if not first_sur_ok or unmatched_submitted:
        return FieldComparison(
            field="authors",
            submitted=sub_str,
            verified=cand_str,
            similarity=combined_sim,
            state=FieldMatchState.mismatch,
            reason=(
                "Submitted author list materially disagrees with the source record"
                + (f" (unmatched: {', '.join(unmatched_submitted)})." if unmatched_submitted else ".")
            ),
        )

    if not in_order:
        return FieldComparison(
            field="authors",
            submitted=sub_str,
            verified=cand_str,
            similarity=round(combined_sim * 0.85, 1),
            state=FieldMatchState.mismatch,
            reason="Author surnames appear in a different order than the source record.",
        )

    if len(submitted) == len(candidate) and initial_mismatches == 0:
        return FieldComparison(
            field="authors",
            submitted=sub_str,
            verified=cand_str,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="All submitted authors match the source record in order.",
        )

    if cand_coverage >= 0.8 and initial_mismatches == 0:
        return FieldComparison(
            field="authors",
            submitted=sub_str,
            verified=cand_str,
            similarity=combined_sim,
            state=FieldMatchState.match,
            reason="Submitted authors match the source record.",
        )

    return FieldComparison(
        field="authors",
        submitted=sub_str,
        verified=cand_str,
        similarity=combined_sim,
        state=FieldMatchState.partial,
        reason="Submitted authors match the start of the source author list, but some co-authors or initials differ/are omitted.",
    )


def compare_title(submitted: Optional[str], candidate: Optional[str]) -> FieldComparison:
    if not submitted and not candidate:
        return FieldComparison(
            field="title",
            submitted=None,
            verified=None,
            similarity=None,
            state=FieldMatchState.not_comparable,
            reason="Title missing from both input and source.",
        )
    if not submitted:
        return FieldComparison(
            field="title",
            submitted=None,
            verified=candidate,
            similarity=None,
            state=FieldMatchState.missing_in_input,
            reason="Title was not supplied in the input (matched via identifier).",
        )
    if not candidate:
        return FieldComparison(
            field="title",
            submitted=submitted,
            verified=None,
            similarity=None,
            state=FieldMatchState.missing_in_source,
            reason="Source record omitted title.",
        )

    norm_sub = normalize_title(submitted)
    norm_cand = normalize_title(candidate)
    if norm_sub == norm_cand:
        return FieldComparison(
            field="title",
            submitted=submitted,
            verified=candidate,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="Normalized titles match exactly.",
        )

    sim = round(float(fuzz.token_sort_ratio(norm_sub, norm_cand)), 1)
    if sim >= 93.0:
        return FieldComparison(
            field="title",
            submitted=submitted,
            verified=candidate,
            similarity=sim,
            state=FieldMatchState.match,
            reason="Titles match with minor punctuation or formatting differences.",
        )
    if sim >= 75.0:
        return FieldComparison(
            field="title",
            submitted=submitted,
            verified=candidate,
            similarity=sim,
            state=FieldMatchState.partial,
            reason="Titles partially match; wording or subtitle differs.",
        )
    return FieldComparison(
        field="title",
        submitted=submitted,
        verified=candidate,
        similarity=sim,
        state=FieldMatchState.mismatch,
        reason="Submitted title materially differs from the source record.",
    )


def compare_year(
    submitted: Optional[int],
    candidate: Optional[int],
    *,
    is_preprint_context: bool = False,
) -> FieldComparison:
    sub_str = str(submitted) if submitted is not None else None
    cand_str = str(candidate) if candidate is not None else None

    if submitted is None and candidate is None:
        return FieldComparison(
            field="year",
            submitted=None,
            verified=None,
            similarity=None,
            state=FieldMatchState.not_comparable,
            reason="Year missing in both input and source.",
        )
    if submitted is None:
        return FieldComparison(
            field="year",
            submitted=None,
            verified=cand_str,
            similarity=None,
            state=FieldMatchState.missing_in_input,
            reason="Publication year was omitted in the submitted citation.",
        )
    if candidate is None:
        return FieldComparison(
            field="year",
            submitted=sub_str,
            verified=None,
            similarity=None,
            state=FieldMatchState.missing_in_source,
            reason="Source record did not provide a publication year.",
        )

    diff = abs(submitted - candidate)
    if diff == 0:
        return FieldComparison(
            field="year",
            submitted=sub_str,
            verified=cand_str,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="Publication year matches.",
        )
    if diff == 1 and is_preprint_context:
        return FieldComparison(
            field="year",
            submitted=sub_str,
            verified=cand_str,
            similarity=80.0,
            state=FieldMatchState.partial,
            reason="One-year difference consistent with preprint-to-proceedings or online-first publication lag.",
        )
    return FieldComparison(
        field="year",
        submitted=sub_str,
        verified=cand_str,
        similarity=0.0,
        state=FieldMatchState.mismatch,
        reason=f"Submitted year ({submitted}) disagrees with source year ({candidate}).",
    )


def compare_venue(
    submitted: Optional[str],
    candidate: Optional[str],
    *,
    submitted_arxiv: Optional[str] = None,
    candidate_arxiv: Optional[str] = None,
    candidate_pub_type: Optional[str] = None,
) -> FieldComparison:
    if not submitted and not candidate:
        return FieldComparison(
            field="venue",
            submitted=None,
            verified=None,
            similarity=None,
            state=FieldMatchState.not_comparable,
            reason="Venue not present in input or source.",
        )
    if not submitted:
        # Intentional arXiv preprint citation without journal venue
        if submitted_arxiv and (candidate_pub_type == "preprint" or normalize_venue(candidate) == "arxiv"):
            return FieldComparison(
                field="venue",
                submitted=None,
                verified=candidate,
                similarity=None,
                state=FieldMatchState.not_comparable,
                reason="Submitted citation references an arXiv preprint without a journal venue.",
            )
        return FieldComparison(
            field="venue",
            submitted=None,
            verified=candidate,
            similarity=None,
            state=FieldMatchState.missing_in_input,
            reason="Venue was omitted in the submitted citation.",
        )
    if not candidate:
        return FieldComparison(
            field="venue",
            submitted=submitted,
            verified=None,
            similarity=None,
            state=FieldMatchState.missing_in_source,
            reason="Source record does not expose a venue name.",
        )

    norm_sub = normalize_venue(submitted)
    norm_cand = normalize_venue(candidate)
    if norm_sub == norm_cand:
        return FieldComparison(
            field="venue",
            submitted=submitted,
            verified=candidate,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="Venue matches (normalized or documented alias).",
        )

    # Check if citation explicitly cited arXiv preprint and candidate is arXiv or published venue with same arXiv ID
    if norm_sub == "arxiv" and candidate_arxiv and submitted_arxiv == candidate_arxiv and norm_cand != "arxiv":
        return FieldComparison(
            field="venue",
            submitted=submitted,
            verified=candidate,
            similarity=70.0,
            state=FieldMatchState.partial,
            reason="Citation names arXiv preprint while source record reflects the published venue.",
        )

    sort_sim = float(fuzz.token_sort_ratio(norm_sub, norm_cand))
    set_sim = float(fuzz.token_set_ratio(norm_sub, norm_cand))
    if sort_sim >= 85.0:
        return FieldComparison(
            field="venue",
            submitted=submitted,
            verified=candidate,
            similarity=round(sort_sim, 1),
            state=FieldMatchState.match,
            reason="Venue matches closely.",
        )
    if set_sim >= 85.0 and len(min(norm_sub.split(), norm_cand.split(), key=len)) >= 2:
        return FieldComparison(
            field="venue",
            submitted=submitted,
            verified=candidate,
            similarity=round(set_sim, 1),
            state=FieldMatchState.partial,
            reason="Venue partially matches (abbreviated or expanded proceedings title).",
        )

    return FieldComparison(
        field="venue",
        submitted=submitted,
        verified=candidate,
        similarity=round(sort_sim, 1),
        state=FieldMatchState.mismatch,
        reason=f"Submitted venue ('{submitted}') materially disagrees with source venue ('{candidate}').",
    )


def compare_doi(submitted: Optional[str], candidate: Optional[str]) -> FieldComparison:
    norm_sub = normalize_doi(submitted)
    norm_cand = normalize_doi(candidate)

    if not norm_sub and not norm_cand:
        return FieldComparison(
            field="doi",
            submitted=None,
            verified=None,
            similarity=None,
            state=FieldMatchState.not_comparable,
            reason="Neither input nor source record includes a DOI.",
        )
    if not norm_sub:
        return FieldComparison(
            field="doi",
            submitted=None,
            verified=norm_cand,
            similarity=None,
            state=FieldMatchState.missing_in_input,
            reason="DOI was omitted in the submitted citation.",
        )
    if not norm_cand:
        return FieldComparison(
            field="doi",
            submitted=norm_sub,
            verified=None,
            similarity=None,
            state=FieldMatchState.missing_in_source,
            reason="Source record does not expose a DOI.",
        )
    if norm_sub == norm_cand:
        return FieldComparison(
            field="doi",
            submitted=norm_sub,
            verified=norm_cand,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="Normalized DOIs match exactly.",
        )
    return FieldComparison(
        field="doi",
        submitted=norm_sub,
        verified=norm_cand,
        similarity=0.0,
        state=FieldMatchState.mismatch,
        reason=f"Submitted DOI ({norm_sub}) does not match the source record DOI ({norm_cand}).",
    )


def compare_arxiv_id(submitted: Optional[str], candidate: Optional[str]) -> FieldComparison:
    sub_id, _ = extract_arxiv_id(f"arXiv:{submitted}") if submitted else (None, None)
    cand_id, _ = extract_arxiv_id(f"arXiv:{candidate}") if candidate else (None, None)
    sub_id = sub_id or (submitted.lower() if submitted else None)
    cand_id = cand_id or (candidate.lower() if candidate else None)

    if not sub_id and not cand_id:
        return FieldComparison(
            field="arxiv_id",
            submitted=None,
            verified=None,
            similarity=None,
            state=FieldMatchState.not_comparable,
            reason="Neither input nor source record includes an arXiv identifier.",
        )
    if not sub_id:
        return FieldComparison(
            field="arxiv_id",
            submitted=None,
            verified=cand_id,
            similarity=None,
            state=FieldMatchState.missing_in_input,
            reason="arXiv identifier omitted in submitted citation.",
        )
    if not cand_id:
        return FieldComparison(
            field="arxiv_id",
            submitted=sub_id,
            verified=None,
            similarity=None,
            state=FieldMatchState.missing_in_source,
            reason="Source record does not expose an arXiv identifier.",
        )
    if sub_id == cand_id:
        return FieldComparison(
            field="arxiv_id",
            submitted=sub_id,
            verified=cand_id,
            similarity=100.0,
            state=FieldMatchState.match,
            reason="arXiv identifiers match exactly.",
        )
    return FieldComparison(
        field="arxiv_id",
        submitted=sub_id,
        verified=cand_id,
        similarity=0.0,
        state=FieldMatchState.mismatch,
        reason=f"Submitted arXiv ID ({sub_id}) disagrees with source record ({cand_id}).",
    )


def compare_fields(parsed: ParsedCitation, candidate: CandidateRecord) -> list[FieldComparison]:
    et_al = has_et_al_indicator(parsed.raw_text, parsed.extraction_warnings)
    preprint_ctx = bool(
        parsed.arxiv_id
        or candidate.arxiv_id
        or candidate.publication_type == "preprint"
        or normalize_text(candidate.venue) == "arxiv"
    )
    return [
        compare_title(parsed.title, candidate.title),
        compare_authors(parsed.authors, candidate.authors, has_et_al=et_al),
        compare_year(parsed.year, candidate.year, is_preprint_context=preprint_ctx),
        compare_venue(
            parsed.venue,
            candidate.venue,
            submitted_arxiv=parsed.arxiv_id,
            candidate_arxiv=candidate.arxiv_id,
            candidate_pub_type=candidate.publication_type,
        ),
        compare_doi(parsed.doi, candidate.doi),
        compare_arxiv_id(parsed.arxiv_id, candidate.arxiv_id),
    ]


def score_candidate(parsed: ParsedCitation, candidate: CandidateRecord) -> float:
    """
    Compute deterministic heuristic ranking score in [0, 100].
    NOT a calibrated probability. Re-normalizes weights over comparable fields.
    """
    diffs = {d.field: d for d in compare_fields(parsed, candidate)}

    # Pure identifier submission (bare DOI or arXiv ID with no title)
    if not parsed.title:
        doi_diff = diffs["doi"]
        arxiv_diff = diffs["arxiv_id"]
        if doi_diff.state == FieldMatchState.match or arxiv_diff.state == FieldMatchState.match:
            return 95.0
        return 10.0

    weights = {
        "title": 0.55,
        "authors": 0.25,
        "year": 0.10,
        "venue": 0.10,
    }
    weighted_sum = 0.0
    total_weight = 0.0
    for field_name, weight in weights.items():
        comp = diffs[field_name]
        if comp.similarity is not None:
            weighted_sum += comp.similarity * weight
            total_weight += weight

    if total_weight == 0.0:
        return 0.0

    score = weighted_sum / total_weight

    # Exact identifier bonus when title also matches well (helps tie-break exact DOI/arXiv hits)
    if diffs["doi"].state == FieldMatchState.match and (diffs["title"].similarity or 0.0) >= 75.0:
        score = min(100.0, score + 3.0)
    elif diffs["arxiv_id"].state == FieldMatchState.match and (diffs["title"].similarity or 0.0) >= 75.0:
        score = min(100.0, score + 3.0)

    # Penalize severe title mismatch even if year/venue happened to match
    title_sim = diffs["title"].similarity
    if title_sim is not None and title_sim < 45.0:
        score = min(score, title_sim)

    return round(max(0.0, min(100.0, score)), 1)
