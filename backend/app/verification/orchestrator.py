from __future__ import annotations

import asyncio
import time
import uuid
from typing import Optional

import httpx
from rapidfuzz import fuzz

from app.config import Settings
from app.extraction.deterministic import normalize_doi, parse_citation_deterministic
from app.extraction.llm_extractor import EXTRACT_PROMPT_VERSION, extract_with_gemini
from app.extraction.segmentation import segment_references
from app.providers.arxiv import ArxivProvider
from app.providers.base import BaseProvider, CandidateBiblio, ProviderSearchResult
from app.providers.crossref import CrossrefProvider
from app.providers.openalex import OpenAlexProvider
from app.providers.semantic_scholar import SemanticScholarProvider
from app.repository import RunRepository, utc_now_iso
from app.schemas import (
    CandidateRecord,
    InputMode,
    IntegrityFlag,
    ParsedCitation,
    ProviderName,
    ProviderTrace,
    ProviderTraceStatus,
    ReferenceResult,
    RunDetail,
    RunSummaryStats,
    VerificationStatus,
)
from app.verification.classifier import classify_reference
from app.verification.normalization import normalize_title


def build_provider_registry(
    client: httpx.AsyncClient,
    settings: Settings,
    repo: Optional[RunRepository],
) -> dict[ProviderName, BaseProvider]:
    return {
        ProviderName.crossref: CrossrefProvider(client, settings, repo),
        ProviderName.openalex: OpenAlexProvider(client, settings, repo),
        ProviderName.arxiv: ArxivProvider(client, settings, repo),
        ProviderName.semantic_scholar: SemanticScholarProvider(client, settings, repo),
    }


async def parse_references_pipeline(
    *,
    raw_text: str,
    input_mode: InputMode,
    use_llm_extraction: bool,
    settings: Settings,
) -> tuple[list[ParsedCitation], list[str]]:
    segments, seg_warnings = segment_references(raw_text, input_mode)
    parsed_list: list[ParsedCitation] = []
    for seg in segments:
        det = parse_citation_deterministic(seg, input_mode)
        if use_llm_extraction:
            det = await extract_with_gemini(seg, det, settings)
        parsed_list.append(det)
    return parsed_list, seg_warnings


def _apply_batch_duplicate_flags(results: list[ReferenceResult]) -> None:
    """
    Detect duplicate citations in the same run without altering their primary status.
    Two references are flagged as potential_duplicate if they share a canonical DOI,
    canonical arXiv ID, or high normalized title + first-author identity.
    """
    n = len(results)
    duplicate_indices: set[int] = set()

    def identity_tokens(ref: ReferenceResult) -> tuple[Optional[str], Optional[str], str, str]:
        cand = ref.selected_candidate
        doi = normalize_doi(cand.doi if cand else ref.parsed.doi)
        arxiv = (cand.arxiv_id if cand and cand.arxiv_id else ref.parsed.arxiv_id)
        arxiv_norm = arxiv.lower() if arxiv else None
        title = normalize_title(cand.title if cand else ref.parsed.title)
        authors = (cand.authors if cand and cand.authors else ref.parsed.authors)
        first_sur = authors[0].split(",")[0].split()[-1].lower() if authors else ""
        return doi, arxiv_norm, title, first_sur

    identities = [identity_tokens(r) for r in results]
    for i in range(n):
        doi_i, arx_i, title_i, sur_i = identities[i]
        for j in range(i + 1, n):
            doi_j, arx_j, title_j, sur_j = identities[j]
            is_dup = False
            if doi_i and doi_j and doi_i == doi_j:
                is_dup = True
            elif arx_i and arx_j and arx_i == arx_j:
                is_dup = True
            elif (
                title_i
                and title_j
                and len(title_i.split()) >= 3
                and fuzz.token_sort_ratio(title_i, title_j) >= 92.0
                and (not sur_i or not sur_j or sur_i == sur_j)
            ):
                is_dup = True
            if is_dup:
                duplicate_indices.add(i)
                duplicate_indices.add(j)

    for idx in duplicate_indices:
        if IntegrityFlag.potential_duplicate not in results[idx].flags:
            results[idx].flags.append(IntegrityFlag.potential_duplicate)


async def verify_single_citation(
    *,
    index: int,
    parsed: ParsedCitation,
    providers: list[ProviderName],
    registry: dict[ProviderName, BaseProvider],
) -> tuple[ReferenceResult, dict[str, dict]]:
    ref_result, all_snapshots, _ = await verify_single_citation_with_biblio(
        index=index,
        parsed=parsed,
        providers=providers,
        registry=registry,
    )
    return ref_result, all_snapshots


async def verify_single_citation_with_biblio(
    *,
    index: int,
    parsed: ParsedCitation,
    providers: list[ProviderName],
    registry: dict[ProviderName, BaseProvider],
) -> tuple[ReferenceResult, dict[str, dict], dict[str, CandidateBiblio]]:
    ref_id = str(uuid.uuid4())

    # Query requested providers concurrently (each adapter bounds its own concurrency via semaphore)
    async def _run_provider(pname: ProviderName) -> tuple[ProviderName, ProviderSearchResult]:
        adapter = registry.get(pname)
        if adapter is None:
            return pname, ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=pname,
                    status=ProviderTraceStatus.skipped,
                    latency_ms=0,
                    cached=False,
                    http_status=None,
                    query_summary="Provider adapter unavailable.",
                    error_message=None,
                    retrieved_count=0,
                ),
            )
        res = await adapter.search(parsed)
        return pname, res

    outcomes = await asyncio.gather(*[_run_provider(p) for p in providers])

    all_candidates: list[CandidateRecord] = []
    all_traces: list[ProviderTrace] = []
    all_snapshots: dict[str, dict] = {}
    all_biblio: dict[str, CandidateBiblio] = {}
    doi_lookup_outcomes: dict[str, Optional[str]] = {}
    doi_resolved_candidates: list[CandidateRecord] = []

    for pname, outcome in outcomes:
        all_traces.append(outcome.trace)
        for cand in outcome.candidates:
            scoped_id = f"{cand.candidate_id}_{ref_id[:8]}"
            scoped_cand = cand.model_copy(update={"candidate_id": scoped_id})
            all_candidates.append(scoped_cand)
            if cand.candidate_id in outcome.raw_snapshots:
                all_snapshots[scoped_id] = outcome.raw_snapshots[cand.candidate_id]
            if cand.candidate_id in outcome.biblio_by_candidate:
                all_biblio[scoped_id] = outcome.biblio_by_candidate[cand.candidate_id]
            if cand.candidate_id in outcome.doi_resolved_candidate_ids:
                doi_resolved_candidates.append(scoped_cand)
        doi_lookup_outcomes[pname.value] = outcome.doi_lookup_status

    classification = classify_reference(
        parsed=parsed,
        candidates=all_candidates,
        traces=all_traces,
        doi_lookup_outcomes=doi_lookup_outcomes,
        doi_resolved_candidates=doi_resolved_candidates,
        biblio_by_candidate=all_biblio,
    )

    ref_result = ReferenceResult(
        ref_id=ref_id,
        index=index,
        raw_text=parsed.raw_text,
        parsed=parsed,
        status=classification.status,
        resolution_reason=classification.resolution_reason,
        match_strength=classification.match_strength,
        match_score=classification.match_score,
        flags=classification.flags,
        explanation=classification.explanation,
        field_diffs=classification.field_diffs,
        selected_candidate=classification.selected_candidate,
        alternate_candidates=classification.alternate_candidates,
        corrected_citations=classification.corrected_citations,
        provider_traces=all_traces,
        human_reviewed=False,
        human_note=None,
        selected_candidate_id=classification.selected_candidate_id,
    )
    return ref_result, all_snapshots, all_biblio


async def execute_verification_run(
    *,
    label: str,
    raw_text: str,
    input_mode: InputMode,
    use_llm_extraction: bool,
    providers: list[ProviderName],
    settings: Settings,
    client: httpx.AsyncClient,
    repo: RunRepository,
) -> RunDetail:
    start_ts = time.perf_counter()
    run_id = str(uuid.uuid4())
    created_at = utc_now_iso()

    parsed_citations, seg_warnings = await parse_references_pipeline(
        raw_text=raw_text,
        input_mode=input_mode,
        use_llm_extraction=use_llm_extraction,
        settings=settings,
    )
    if seg_warnings and parsed_citations:
        for w in seg_warnings:
            if w not in parsed_citations[0].extraction_warnings:
                parsed_citations[0].extraction_warnings.append(w)

    registry = build_provider_registry(client, settings, repo)

    tasks = [
        verify_single_citation_with_biblio(
            index=idx,
            parsed=parsed,
            providers=providers,
            registry=registry,
        )
        for idx, parsed in enumerate(parsed_citations)
    ]
    ref_triples = await asyncio.gather(*tasks)

    references = [triple[0] for triple in ref_triples]
    all_snapshots: dict[str, dict] = {}
    all_biblio: dict[str, CandidateBiblio] = {}
    for _, snaps, bibs in ref_triples:
        all_snapshots.update(snaps)
        all_biblio.update(bibs)

    _apply_batch_duplicate_flags(references)

    # Compute summary stats
    stats = RunSummaryStats(total=len(references))
    any_provider_failed = False
    any_provider_succeeded = False

    for ref in references:
        if ref.status == VerificationStatus.verified_match:
            stats.verified_match += 1
        elif ref.status == VerificationStatus.metadata_mismatch:
            stats.metadata_mismatch += 1
        elif ref.status == VerificationStatus.incomplete:
            stats.incomplete += 1
        elif ref.status == VerificationStatus.unresolved:
            stats.unresolved += 1
        elif ref.status == VerificationStatus.conflicting_records:
            stats.conflicting_records += 1

        if (
            IntegrityFlag.retraction_notice in ref.flags
            or IntegrityFlag.expression_of_concern in ref.flags
        ):
            stats.retraction_alerts += 1

        for t in ref.provider_traces:
            if t.status in (ProviderTraceStatus.ok, ProviderTraceStatus.no_match):
                any_provider_succeeded = True
            elif t.status in (
                ProviderTraceStatus.rate_limited,
                ProviderTraceStatus.timeout,
                ProviderTraceStatus.auth_error,
                ProviderTraceStatus.error,
            ):
                any_provider_failed = True

    if not references:
        run_status = "failed"
    elif any_provider_failed and not any_provider_succeeded:
        run_status = "partial"  # still produced deterministic unresolved results with traces
    elif any_provider_failed:
        run_status = "partial"
    else:
        run_status = "completed"

    completed_at = utc_now_iso()
    processing_time_ms = int((time.perf_counter() - start_ts) * 1000)

    run_detail = RunDetail(
        run_id=run_id,
        label=label.strip() or "Verification Run",
        created_at=created_at,
        completed_at=completed_at,
        input_mode=input_mode,
        use_llm_extraction=use_llm_extraction,
        providers_used=providers,
        processing_time_ms=processing_time_ms,
        stats=stats,
        run_status=run_status,  # type: ignore[arg-type]
        references=references,
    )

    repo.save_run(
        run=run_detail,
        raw_input=raw_text,
        decision_policy_version=settings.decision_policy_version,
        prompt_version=EXTRACT_PROMPT_VERSION if (use_llm_extraction and settings.llm_available) else None,
        model_id=settings.gemini_model if (use_llm_extraction and settings.llm_available) else None,
        raw_snapshots=all_snapshots,
        biblio_by_candidate=all_biblio,
    )
    return run_detail


def reevaluate_reference_with_review(
    *,
    existing_ref: ReferenceResult,
    all_candidates: list[CandidateRecord],
    human_reviewed: bool,
    human_note: Optional[str],
    selected_candidate_id: Optional[str],
    biblio_by_candidate: Optional[dict[str, CandidateBiblio]] = None,
) -> ReferenceResult:
    """
    Recompute field comparisons and deterministic classification when a human selects an alternate
    candidate or updates review status. Never alters raw_text or parsed metadata.
    """
    target_candidate_id = selected_candidate_id if selected_candidate_id is not None else existing_ref.selected_candidate_id

    if selected_candidate_id is not None:
        # Re-run deterministic classifier forced to the human-selected candidate
        doi_resolved = [
            c
            for c in all_candidates
            if existing_ref.parsed.doi and normalize_doi(c.doi) == normalize_doi(existing_ref.parsed.doi)
        ]
        classification = classify_reference(
            parsed=existing_ref.parsed,
            candidates=all_candidates,
            traces=existing_ref.provider_traces,
            doi_lookup_outcomes={},
            doi_resolved_candidates=doi_resolved,
            forced_candidate_id=selected_candidate_id,
            biblio_by_candidate=biblio_by_candidate,
        )
        # Preserve potential_duplicate flag if previously detected in batch
        flags = list(classification.flags)
        if (
            IntegrityFlag.potential_duplicate in existing_ref.flags
            and IntegrityFlag.potential_duplicate not in flags
        ):
            flags.append(IntegrityFlag.potential_duplicate)

        return existing_ref.model_copy(
            update={
                "status": classification.status,
                "resolution_reason": classification.resolution_reason,
                "match_strength": classification.match_strength,
                "match_score": classification.match_score,
                "flags": flags,
                "explanation": classification.explanation,
                "field_diffs": classification.field_diffs,
                "selected_candidate": classification.selected_candidate,
                "alternate_candidates": classification.alternate_candidates,
                "corrected_citations": classification.corrected_citations,
                "human_reviewed": human_reviewed,
                "human_note": human_note,
                "selected_candidate_id": classification.selected_candidate_id,
            }
        )

    return existing_ref.model_copy(
        update={
            "human_reviewed": human_reviewed,
            "human_note": human_note,
            "selected_candidate_id": target_candidate_id,
        }
    )
