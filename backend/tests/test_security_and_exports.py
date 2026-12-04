from __future__ import annotations

import base64
import csv
import io
import re
import zlib

import httpx
import pytest

from app.extraction.deterministic import parse_citation_deterministic
from app.providers.crossref import CrossrefProvider
from app.reporting.exporters import export_run_csv, export_run_pdf
from app.schemas import (
    CandidateRecord,
    FieldComparison,
    FieldMatchState,
    InputMode,
    IntegrityFlag,
    MatchStrength,
    ParsedCitation,
    ProviderName,
    ProviderTrace,
    ProviderTraceStatus,
    ReferenceResult,
    ResolutionReason,
    RunDetail,
    RunSummaryStats,
    VerificationStatus,
)
from app.verification.classifier import classify_reference


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Decode ASCII85/FlateDecode PDF streams to inspect actual rendered text."""
    chunks: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1).strip()
        if raw_stream.endswith(b"~>"):
            raw_stream = base64.a85decode(raw_stream[:-2], adobe=False)
        try:
            decompressed = zlib.decompress(raw_stream).decode("latin-1", errors="ignore")
            chunks.append(decompressed)
        except zlib.error:
            chunks.append(raw_stream.decode("latin-1", errors="ignore"))
    return "\n".join(chunks)


def test_pdf_export_renders_all_required_sections_and_escapes_xml():
    run = RunDetail(
        run_id="run-pdf-check-1",
        label="PDF Security & Content Audit <Test & Verify>",
        created_at="2026-12-04T15:00:00Z",
        completed_at="2026-12-04T15:00:02Z",
        input_mode=InputMode.auto,
        use_llm_extraction=False,
        providers_used=[ProviderName.crossref, ProviderName.openalex],
        processing_time_ms=1250,
        stats=RunSummaryStats(total=1, metadata_mismatch=1),
        run_status="completed",
        references=[
            ReferenceResult(
                ref_id="ref-1",
                index=0,
                raw_text="Vaswani, A., & Smith, J. (2019). Attention Is All You Need <script>. Nature.",
                parsed=ParsedCitation(
                    raw_text="Vaswani, A., & Smith, J. (2019). Attention Is All You Need <script>. Nature.",
                    title="Attention Is All You Need <script>",
                    authors=["Vaswani, A.", "Smith, J."],
                    year=2019,
                    venue="Nature",
                ),
                status=VerificationStatus.metadata_mismatch,
                resolution_reason=ResolutionReason.strong_identity_match,
                match_strength=MatchStrength.high,
                match_score=72.5,
                flags=[IntegrityFlag.author_mismatch, IntegrityFlag.year_mismatch, IntegrityFlag.venue_mismatch],
                explanation="Strong identity match in openalex, but author, year, and venue disagree.",
                field_diffs=[
                    FieldComparison(
                        field="year",
                        submitted="2019",
                        verified="2017",
                        similarity=0.0,
                        state=FieldMatchState.mismatch,
                        reason="Submitted year disagrees.",
                    )
                ],
                selected_candidate=CandidateRecord(
                    candidate_id="cand-1",
                    provider=ProviderName.openalex,
                    source_record_id="https://openalex.org/W2626778328",
                    title="Attention Is All You Need",
                    authors=["Ashish Vaswani", "Noam Shazeer"],
                    year=2017,
                    venue="arXiv",
                    doi=None,
                    arxiv_id="1706.03762",
                    publication_type="preprint",
                    url="https://openalex.org/W2626778328",
                    match_score=72.5,
                    is_retracted=False,
                    update_notice=None,
                    retrieved_at="2026-12-04T15:00:01Z",
                ),
                alternate_candidates=[],
                corrected_citations=None,
                provider_traces=[
                    ProviderTrace(
                        provider=ProviderName.openalex,
                        status=ProviderTraceStatus.ok,
                        latency_ms=110,
                        cached=False,
                        http_status=200,
                        query_summary="search=Attention",
                        error_message=None,
                        retrieved_count=1,
                    )
                ],
                human_reviewed=False,
                human_note=None,
                selected_candidate_id="cand-1",
            )
        ],
    )

    pdf_bytes = export_run_pdf(run)
    assert pdf_bytes.startswith(b"%PDF-")
    rendered = _extract_pdf_text(pdf_bytes)
    assert "Verification Summary" in rendered
    assert "metadata_mismatch" in rendered
    assert "2026-12-04T15:00:00Z" in rendered
    assert "https://openalex.org/W2626778328" in rendered
    assert "openalex: ok" in rendered
    assert "Attention Is All You Need" in rendered
    assert "2019" in rendered
    assert "2017" in rendered
    assert "Limitations" in rendered


def test_csv_formula_neutralization_and_bibtex_preservation():
    run = RunDetail(
        run_id="run-csv-1",
        label="CSV Audit",
        created_at="2026-12-04T15:00:00Z",
        completed_at="2026-12-04T15:00:01Z",
        input_mode=InputMode.auto,
        use_llm_extraction=False,
        providers_used=[ProviderName.crossref],
        processing_time_ms=10,
        stats=RunSummaryStats(total=2, unresolved=2),
        run_status="completed",
        references=[
            ReferenceResult(
                ref_id="r1",
                index=0,
                raw_text="=CMD|' /C calc'!A0",
                parsed=ParsedCitation(raw_text="=CMD|' /C calc'!A0"),
                status=VerificationStatus.unresolved,
                resolution_reason=ResolutionReason.insufficient_input,
                match_strength=MatchStrength.insufficient_evidence,
                explanation="Unresolved.",
                provider_traces=[],
            ),
            ReferenceResult(
                ref_id="r2",
                index=1,
                raw_text="@article{key, title={Paper}}",
                parsed=ParsedCitation(raw_text="@article{key, title={Paper}}"),
                status=VerificationStatus.unresolved,
                resolution_reason=ResolutionReason.insufficient_input,
                match_strength=MatchStrength.insufficient_evidence,
                explanation="Unresolved.",
                provider_traces=[],
            ),
        ],
    )
    csv_text = export_run_csv(run).decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    assert rows[0]["raw_text"].startswith("'=")
    assert rows[1]["raw_text"] == "@article{key, title={Paper}}"


@pytest.mark.asyncio
async def test_ssrf_malicious_doi_rejected_without_network_call(test_settings):
    called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, json={})

    for bad_doi in ("10.1000/../../admin", "10.1000/foo@127.0.0.1", "10.1000/foo?bar=1"):
        citation = ParsedCitation(raw_text=bad_doi, doi=bad_doi)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            res = await CrossrefProvider(client, test_settings, None).search(citation)
        assert called is False
        assert res.doi_lookup_status == "not_found"


def test_diacritics_author_order_and_mla_parsing():
    mla = 'Vaswani, Ashish, et al. "Attention Is All You Need." Advances in Neural Information Processing Systems, 2017.'
    p_mla = parse_citation_deterministic(mla)
    assert p_mla.title == "Attention Is All You Need"
    assert p_mla.year == 2017
    assert p_mla.authors == ["Vaswani, Ashish"]
    assert "Advances in Neural Information Processing Systems" in (p_mla.venue or "")

    # Diacritics match cleanly
    p_diacritic = parse_citation_deterministic("Müller, K. (2020). Graph Neural Networks. NeurIPS.")
    cand = CandidateRecord(
        candidate_id="c1",
        provider=ProviderName.crossref,
        source_record_id="10.1000/gnn",
        title="Graph Neural Networks",
        authors=["Klaus Muller"],
        year=2020,
        venue="Advances in Neural Information Processing Systems",
        doi="10.1000/gnn",
        retrieved_at="2026-01-01T00:00:00Z",
    )
    out = classify_reference(
        parsed=p_diacritic,
        candidates=[cand],
        traces=[
            ProviderTrace(
                provider=ProviderName.crossref,
                status=ProviderTraceStatus.ok,
                latency_ms=10,
                cached=False,
                http_status=200,
                query_summary="test",
                retrieved_count=1,
            )
        ],
        doi_lookup_outcomes={},
        doi_resolved_candidates=[],
    )
    assert out.status == VerificationStatus.incomplete  # missing DOI in input, but author & venue match!
    assert IntegrityFlag.author_mismatch not in out.flags
    assert IntegrityFlag.venue_mismatch not in out.flags

    # Author order swap triggers author_mismatch
    p_swapped = parse_citation_deterministic("Wilder, E. I., & Walters, W. H. (2023). Test Paper. Nature. https://doi.org/10.1000/t")
    cand_order = CandidateRecord(
        candidate_id="c2",
        provider=ProviderName.crossref,
        source_record_id="10.1000/t",
        title="Test Paper",
        authors=["William H. Walters", "Esther Isabelle Wilder"],
        year=2023,
        venue="Nature",
        doi="10.1000/t",
        retrieved_at="2026-01-01T00:00:00Z",
    )
    out_swap = classify_reference(
        parsed=p_swapped,
        candidates=[cand_order],
        traces=[
            ProviderTrace(
                provider=ProviderName.crossref,
                status=ProviderTraceStatus.ok,
                latency_ms=10,
                cached=False,
                http_status=200,
                query_summary="test",
                retrieved_count=1,
            )
        ],
        doi_lookup_outcomes={"crossref": "resolved"},
        doi_resolved_candidates=[cand_order],
    )
    assert out_swap.status == VerificationStatus.metadata_mismatch
    assert IntegrityFlag.author_mismatch in out_swap.flags


def test_llm_parse_fallback_without_key(make_test_client):
    with make_test_client(None) as client:
        res = client.post(
            "/api/parse",
            json={
                "raw_text": "Vaswani et al. (2017). Attention Is All You Need. arXiv:1706.03762",
                "input_mode": "auto",
                "use_llm_extraction": True,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["count"] == 1
        assert body["parsed_citations"][0]["extraction_method"] == "deterministic"
        assert any("GEMINI_API_KEY" in w for w in body["parsed_citations"][0]["extraction_warnings"])
