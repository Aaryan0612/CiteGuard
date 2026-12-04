from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import quote

from app.extraction.deterministic import extract_arxiv_id, normalize_doi
from app.providers.base import (
    BaseProvider,
    CandidateBiblio,
    ProviderSearchResult,
    make_candidate_id,
    strip_retraction_title_prefix,
    utc_now_iso,
)
from app.schemas import CandidateRecord, ParsedCitation, ProviderName, ProviderTrace, ProviderTraceStatus

S2_BASE = "https://api.semanticscholar.org/graph/v1"
S2_FIELDS = "paperId,title,authors,year,venue,journal,externalIds,publicationTypes,url"
_VALID_DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s?#\\@\x00-\x1f]+$")


def _clean_opt_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_s2_paper_with_biblio(
    item: dict[str, Any],
) -> Optional[tuple[CandidateRecord, CandidateBiblio]]:
    raw_title = str(item.get("title") or "").strip()
    if not raw_title:
        return None

    title, prefix_notice = strip_retraction_title_prefix(raw_title)

    paper_id = str(item.get("paperId") or "").strip()
    ext_ids = item.get("externalIds") or {}
    doi = normalize_doi(ext_ids.get("DOI")) if isinstance(ext_ids, dict) else None
    arxiv_raw = ext_ids.get("ArXiv") if isinstance(ext_ids, dict) else None
    arxiv_id, _ = extract_arxiv_id(f"arXiv:{arxiv_raw}") if arxiv_raw else (None, None)

    source_id = paper_id or doi or arxiv_id or title[:80]

    authors: list[str] = []
    if isinstance(item.get("authors"), list):
        for auth in item["authors"]:
            if isinstance(auth, dict) and auth.get("name"):
                authors.append(str(auth["name"]).strip())

    year: Optional[int] = None
    if item.get("year") is not None:
        try:
            year = int(item["year"])
        except (TypeError, ValueError):
            year = None

    venue = str(item.get("venue") or "").strip() or None
    journal_obj = item.get("journal") if isinstance(item.get("journal"), dict) else {}
    if not venue and journal_obj.get("name"):
        venue = _clean_opt_str(journal_obj.get("name"))
    biblio = CandidateBiblio(
        volume=_clean_opt_str(journal_obj.get("volume")),
        issue=None,
        pages=_clean_opt_str(journal_obj.get("pages")),
        article_number=None,
    )

    pub_types = item.get("publicationTypes")
    pub_type = pub_types[0] if isinstance(pub_types, list) and pub_types else None
    url = item.get("url") or (f"https://www.semanticscholar.org/paper/{paper_id}" if paper_id else None)

    cand = CandidateRecord(
        candidate_id=make_candidate_id(ProviderName.semantic_scholar, source_id),
        provider=ProviderName.semantic_scholar,
        source_record_id=source_id,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
        arxiv_id=arxiv_id,
        publication_type=pub_type,
        url=url,
        match_score=0.0,
        is_retracted=True if prefix_notice else None,
        update_notice=prefix_notice,
        retrieved_at=utc_now_iso(),
    )
    return cand, biblio


def normalize_s2_paper(item: dict[str, Any]) -> Optional[CandidateRecord]:
    res = normalize_s2_paper_with_biblio(item)
    return res[0] if res is not None else None


class SemanticScholarProvider(BaseProvider):
    provider_name = ProviderName.semantic_scholar
    max_concurrency = 2

    def _headers(self) -> dict[str, str]:
        headers = {
            "User-Agent": "CiteGuard/1.0 (evidence-first reference verifier)",
            "Accept": "application/json",
        }
        key = self.settings.semantic_scholar_api_key.strip()
        if key:
            headers["x-api-key"] = key
        return headers

    async def search(self, citation: ParsedCitation) -> ProviderSearchResult:
        candidates: list[CandidateRecord] = []
        raw_snapshots: dict[str, dict[str, Any]] = {}
        biblio_by_candidate: dict[str, CandidateBiblio] = {}
        seen_ids: set[str] = set()
        doi_resolved_ids: set[str] = set()
        doi_lookup_status: Optional[str] = None

        total_latency = 0
        all_cached = True
        last_http_status: Optional[int] = None
        last_error: Optional[str] = None
        final_status: ProviderTraceStatus = ProviderTraceStatus.no_match
        query_parts: list[str] = []

        exact_id: Optional[str] = None
        if citation.doi:
            clean_doi = normalize_doi(citation.doi)
            if clean_doi and _VALID_DOI_RE.match(clean_doi) and ".." not in clean_doi:
                exact_id = f"DOI:{quote(clean_doi, safe='/')}"
                query_parts.append(f"DOI={clean_doi}")
        elif citation.arxiv_id:
            clean_arxiv, _ = extract_arxiv_id(f"arXiv:{citation.arxiv_id}")
            if clean_arxiv:
                exact_id = f"ARXIV:{quote(clean_arxiv, safe='')}"
                query_parts.append(f"arXiv={clean_arxiv}")

        if exact_id:
            res = await self._fetch_json_or_text(
                url=f"{S2_BASE}/paper/{exact_id}",
                params={"fields": S2_FIELDS},
                headers=self._headers(),
                cache_scope="paper",
            )
            total_latency += res.latency_ms
            all_cached = all_cached and res.cached
            last_http_status = res.http_status
            if res.status == ProviderTraceStatus.ok and isinstance(res.payload, dict):
                normalized = normalize_s2_paper_with_biblio(res.payload)
                if normalized is not None:
                    cand, biblio = normalized
                    candidates.append(cand)
                    raw_snapshots[cand.candidate_id] = res.payload
                    biblio_by_candidate[cand.candidate_id] = biblio
                    seen_ids.add(cand.candidate_id)
                    if citation.doi:
                        doi_resolved_ids.add(cand.candidate_id)
                        doi_lookup_status = "resolved"
                    final_status = ProviderTraceStatus.ok
            elif res.status == ProviderTraceStatus.no_match:
                if citation.doi:
                    doi_lookup_status = "not_found"
            else:
                if citation.doi:
                    doi_lookup_status = "failed"
                final_status = res.status
                last_error = res.error_message

        if citation.title and not candidates:
            query_parts.append(f"query={citation.title[:80]}")
            res = await self._fetch_json_or_text(
                url=f"{S2_BASE}/paper/search",
                params={"query": citation.title, "limit": 5, "fields": S2_FIELDS},
                headers=self._headers(),
                cache_scope="search",
            )
            total_latency += res.latency_ms
            all_cached = all_cached and res.cached
            last_http_status = res.http_status if res.http_status is not None else last_http_status
            if res.status == ProviderTraceStatus.ok and isinstance(res.payload, dict):
                data = res.payload.get("data", [])
                if isinstance(data, list):
                    for item in data:
                        if not isinstance(item, dict):
                            continue
                        normalized = normalize_s2_paper_with_biblio(item)
                        if normalized is not None:
                            cand, biblio = normalized
                            if cand.candidate_id not in seen_ids:
                                candidates.append(cand)
                                raw_snapshots[cand.candidate_id] = item
                                biblio_by_candidate[cand.candidate_id] = biblio
                                seen_ids.add(cand.candidate_id)
                if candidates:
                    final_status = ProviderTraceStatus.ok
                elif final_status not in (
                    ProviderTraceStatus.rate_limited,
                    ProviderTraceStatus.timeout,
                    ProviderTraceStatus.auth_error,
                    ProviderTraceStatus.error,
                ):
                    final_status = ProviderTraceStatus.no_match
            elif not candidates:
                final_status = res.status
                last_error = res.error_message or last_error

        if not query_parts:
            return ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=self.provider_name,
                    status=ProviderTraceStatus.skipped,
                    latency_ms=0,
                    cached=False,
                    http_status=None,
                    query_summary="Skipped: no DOI, arXiv ID, or title available for Semantic Scholar query.",
                    error_message=None,
                    retrieved_count=0,
                ),
            )

        if candidates:
            final_status = ProviderTraceStatus.ok

        return ProviderSearchResult(
            candidates=candidates,
            trace=ProviderTrace(
                provider=self.provider_name,
                status=final_status,
                latency_ms=total_latency,
                cached=all_cached,
                http_status=last_http_status,
                query_summary="; ".join(query_parts),
                error_message=last_error if final_status != ProviderTraceStatus.ok else None,
                retrieved_count=len(candidates),
            ),
            raw_snapshots=raw_snapshots,
            biblio_by_candidate=biblio_by_candidate,
            doi_lookup_status=doi_lookup_status,
            doi_resolved_candidate_ids=doi_resolved_ids,
        )
