from __future__ import annotations

import httpx
import pytest

from app.database import get_session_factory, init_db
from app.providers.arxiv import ArxivProvider
from app.providers.crossref import CrossrefProvider
from app.providers.openalex import OpenAlexProvider
from app.providers.semantic_scholar import SemanticScholarProvider
from app.repository import RunRepository
from app.schemas import ParsedCitation, ProviderTraceStatus


@pytest.mark.asyncio
async def test_crossref_exact_doi_and_retraction_and_cache(test_settings):
    init_db(test_settings.resolved_database_url)
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        assert "api.crossref.org" in str(request.url)
        return httpx.Response(
            200,
            json={
                "message": {
                    "DOI": "10.1016/S0140-6736(97)11096-0",
                    "title": ["Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children"],
                    "author": [{"given": "AJ", "family": "Wakefield"}],
                    "container-title": ["The Lancet"],
                    "published-print": {"date-parts": [[1998]]},
                    "type": "journal-article",
                    "URL": "https://doi.org/10.1016/s0140-6736(97)11096-0",
                    "updated-by": [
                        {
                            "type": "retraction",
                            "label": "Retraction",
                            "DOI": "10.1016/S0140-6736(10)60175-4",
                        }
                    ],
                }
            },
        )

    transport = httpx.MockTransport(handler)
    citation = ParsedCitation(
        raw_text="Wakefield 1998",
        title="Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children",
        authors=["Wakefield, A. J."],
        year=1998,
        venue="The Lancet",
        doi="10.1016/s0140-6736(97)11096-0",
    )

    with get_session_factory()() as db:
        repo = RunRepository(db)
        async with httpx.AsyncClient(transport=transport) as client:
            provider = CrossrefProvider(client, test_settings, repo)
            res1 = await provider.search(citation)
            res2 = await provider.search(citation)

    assert call_count == 1
    assert res1.trace.status == ProviderTraceStatus.ok
    assert res1.trace.cached is False
    assert len(res1.candidates) == 1
    assert res1.candidates[0].is_retracted is True
    assert "Retraction" in (res1.candidates[0].update_notice or "")
    assert res1.doi_lookup_status == "resolved"

    assert res2.trace.status == ProviderTraceStatus.ok
    assert res2.trace.cached is True
    assert res2.trace.latency_ms == 0


@pytest.mark.asyncio
async def test_openalex_404_is_no_match_not_error(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "not found"})

    citation = ParsedCitation(
        raw_text="Unknown DOI",
        doi="10.9999/nonexistent.1234",
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = OpenAlexProvider(client, test_settings, None)
        res = await provider.search(citation)

    assert res.trace.status == ProviderTraceStatus.no_match
    assert res.trace.http_status == 404
    assert res.doi_lookup_status == "not_found"
    assert res.candidates == []


@pytest.mark.asyncio
async def test_provider_429_rate_limit_and_timeout_distinguished(test_settings):
    def rate_limit_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "0"})

    citation = ParsedCitation(raw_text="Attention Is All You Need", title="Attention Is All You Need")
    async with httpx.AsyncClient(transport=httpx.MockTransport(rate_limit_handler)) as client:
        provider = CrossrefProvider(client, test_settings, None)
        provider.max_retries = 1
        res_rl = await provider.search(citation)

    assert res_rl.trace.status == ProviderTraceStatus.rate_limited
    assert res_rl.trace.http_status == 429

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler)) as client:
        provider = OpenAlexProvider(client, test_settings, None)
        provider.max_retries = 0
        res_to = await provider.search(citation)

    assert res_to.trace.status == ProviderTraceStatus.timeout
    assert res_to.trace.http_status is None


@pytest.mark.asyncio
async def test_provider_auth_error_and_malformed_json(test_settings):
    def auth_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "Forbidden"})

    citation = ParsedCitation(raw_text="Some title", title="Some title")
    async with httpx.AsyncClient(transport=httpx.MockTransport(auth_handler)) as client:
        s2 = SemanticScholarProvider(client, test_settings, None)
        res_auth = await s2.search(citation)
    assert res_auth.trace.status == ProviderTraceStatus.auth_error
    assert res_auth.trace.http_status == 403

    def bad_json_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"{not valid json")

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_json_handler)) as client:
        oa = OpenAlexProvider(client, test_settings, None)
        res_bad = await oa.search(citation)
    assert res_bad.trace.status == ProviderTraceStatus.error
    assert "Malformed JSON" in (res_bad.trace.error_message or "")


@pytest.mark.asyncio
async def test_arxiv_atom_xml_and_malformed_xml(test_settings):
    atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/1706.03762v7</id>
    <published>2017-06-12T17:57:34Z</published>
    <title>Attention Is All You Need</title>
    <author><name>Ashish Vaswani</name></author>
    <author><name>Noam Shazeer</name></author>
  </entry>
</feed>"""

    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=atom_xml)

    citation = ParsedCitation(raw_text="arXiv:1706.03762", arxiv_id="1706.03762")
    async with httpx.AsyncClient(transport=httpx.MockTransport(ok_handler)) as client:
        arx = ArxivProvider(client, test_settings, None)
        res = await arx.search(citation)

    assert res.trace.status == ProviderTraceStatus.ok
    assert len(res.candidates) == 1
    c = res.candidates[0]
    assert c.arxiv_id == "1706.03762"
    assert c.year == 2017
    assert c.authors == ["Ashish Vaswani", "Noam Shazeer"]

    def bad_xml_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<feed><broken>")

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_xml_handler)) as client:
        arx = ArxivProvider(client, test_settings, None)
        res_bad = await arx.search(citation)
    assert res_bad.trace.status == ProviderTraceStatus.error
    assert "Malformed Atom XML" in (res_bad.trace.error_message or "")
