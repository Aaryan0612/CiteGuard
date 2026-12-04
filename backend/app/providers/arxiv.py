from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any, Optional

from app.extraction.deterministic import extract_arxiv_id, normalize_doi
from app.providers.base import (
    BaseProvider,
    ProviderSearchResult,
    make_candidate_id,
    strip_retraction_title_prefix,
    utc_now_iso,
)
from app.schemas import CandidateRecord, ParsedCitation, ProviderName, ProviderTrace, ProviderTraceStatus

ARXIV_API_URL = "https://export.arxiv.org/api/query"
_ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def parse_arxiv_atom(xml_text: str) -> tuple[list[CandidateRecord], dict[str, dict[str, Any]]]:
    candidates: list[CandidateRecord] = []
    snapshots: dict[str, dict[str, Any]] = {}
    root = ET.fromstring(xml_text)

    for entry in root.findall("atom:entry", _ATOM_NS):
        entry_id_el = entry.find("atom:id", _ATOM_NS)
        title_el = entry.find("atom:title", _ATOM_NS)
        if entry_id_el is None or title_el is None:
            continue

        entry_url = (entry_id_el.text or "").strip()
        raw_title = re.sub(r"\s+", " ", (title_el.text or "").strip())
        if not raw_title or raw_title.lower() == "error":
            continue
        title, prefix_notice = strip_retraction_title_prefix(raw_title)

        arxiv_id, version = extract_arxiv_id(entry_url)
        source_id = arxiv_id or entry_url

        authors: list[str] = []
        for auth_el in entry.findall("atom:author", _ATOM_NS):
            name_el = auth_el.find("atom:name", _ATOM_NS)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())

        year: Optional[int] = None
        pub_el = entry.find("atom:published", _ATOM_NS)
        if pub_el is not None and pub_el.text:
            m = re.match(r"^(\d{4})", pub_el.text.strip())
            if m:
                year = int(m.group(1))

        doi_el = entry.find("arxiv:doi", _ATOM_NS)
        doi = normalize_doi(doi_el.text) if doi_el is not None and doi_el.text else None

        journal_el = entry.find("arxiv:journal_ref", _ATOM_NS)
        venue = journal_el.text.strip() if journal_el is not None and journal_el.text else "arXiv"

        cid = make_candidate_id(ProviderName.arxiv, source_id)
        cand = CandidateRecord(
            candidate_id=cid,
            provider=ProviderName.arxiv,
            source_record_id=source_id,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            arxiv_id=arxiv_id,
            publication_type="preprint",
            url=entry_url if entry_url.startswith("http") else (f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else None),
            match_score=0.0,
            is_retracted=True if prefix_notice else None,
            update_notice="; ".join(filter(None, [f"arXiv version {version}" if version else None, prefix_notice])) or None,
            retrieved_at=utc_now_iso(),
        )
        candidates.append(cand)
        snapshots[cid] = {
            "id": entry_url,
            "arxiv_id": arxiv_id,
            "version": version,
            "title": title,
            "authors": authors,
            "year": year,
            "doi": doi,
            "venue": venue,
        }

    return candidates, snapshots


class ArxivProvider(BaseProvider):
    provider_name = ProviderName.arxiv
    max_concurrency = 2

    async def search(self, citation: ParsedCitation) -> ProviderSearchResult:
        headers = {
            "User-Agent": "CiteGuard/1.0 (evidence-first reference verifier)",
            "Accept": "application/atom+xml, application/xml, text/xml",
        }

        if citation.arxiv_id:
            clean_id, _ = extract_arxiv_id(f"arXiv:{citation.arxiv_id}")
            query_id = clean_id or citation.arxiv_id.strip()
            params = {"id_list": query_id, "max_results": 3}
            query_summary = f"id_list={query_id}"
            res = await self._fetch_json_or_text(
                url=ARXIV_API_URL,
                params=params,
                headers=headers,
                cache_scope="id",
                expect_json=False,
            )
        elif citation.title:
            # Clean title for Lucene-style arXiv search query
            cleaned_title = re.sub(r'["():\[\]]', " ", citation.title)
            cleaned_title = re.sub(r"\s+", " ", cleaned_title).strip()
            params = {"search_query": f'ti:"{cleaned_title}"', "max_results": 5}
            query_summary = f'ti:"{cleaned_title[:80]}"'
            res = await self._fetch_json_or_text(
                url=ARXIV_API_URL,
                params=params,
                headers=headers,
                cache_scope="title",
                expect_json=False,
            )
        else:
            return ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=self.provider_name,
                    status=ProviderTraceStatus.skipped,
                    latency_ms=0,
                    cached=False,
                    http_status=None,
                    query_summary="Skipped: no arXiv ID or title available for arXiv query.",
                    error_message=None,
                    retrieved_count=0,
                ),
            )

        if res.status != ProviderTraceStatus.ok or not res.raw_text:
            return ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=self.provider_name,
                    status=res.status,
                    latency_ms=res.latency_ms,
                    cached=res.cached,
                    http_status=res.http_status,
                    query_summary=query_summary,
                    error_message=res.error_message,
                    retrieved_count=0,
                ),
            )

        try:
            candidates, snapshots = parse_arxiv_atom(res.raw_text)
        except ET.ParseError as exc:
            return ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=self.provider_name,
                    status=ProviderTraceStatus.error,
                    latency_ms=res.latency_ms,
                    cached=res.cached,
                    http_status=res.http_status,
                    query_summary=query_summary,
                    error_message=f"Malformed Atom XML from arXiv: {exc}",
                    retrieved_count=0,
                ),
            )

        status = ProviderTraceStatus.ok if candidates else ProviderTraceStatus.no_match
        return ProviderSearchResult(
            candidates=candidates,
            trace=ProviderTrace(
                provider=self.provider_name,
                status=status,
                latency_ms=res.latency_ms,
                cached=res.cached,
                http_status=res.http_status,
                query_summary=query_summary,
                error_message=None,
                retrieved_count=len(candidates),
            ),
            raw_snapshots=snapshots,
        )
