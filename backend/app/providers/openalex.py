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

OPENALEX_BASE = "https://api.openalex.org"
_VALID_DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s?#\\@\x00-\x1f]+$")


def _clean_opt_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_openalex_work_with_biblio(
    item: dict[str, Any],
) -> Optional[tuple[CandidateRecord, CandidateBiblio]]:
    raw_title = (item.get("display_name") or item.get("title") or "").strip()
    if not raw_title:
        return None

    title, prefix_notice = strip_retraction_title_prefix(raw_title)

    oa_id = str(item.get("id") or "").strip()
    doi = normalize_doi(item.get("doi"))
    source_id = oa_id or doi or title[:80]

    authors: list[str] = []
    authorships = item.get("authorships")
    if isinstance(authorships, list):
        for auth in authorships:
            if not isinstance(auth, dict):
                continue
            author_obj = auth.get("author")
            if isinstance(author_obj, dict) and author_obj.get("display_name"):
                authors.append(str(author_obj["display_name"]).strip())

    year: Optional[int] = None
    if item.get("publication_year") is not None:
        try:
            year = int(item["publication_year"])
        except (TypeError, ValueError):
            year = None

    venue: Optional[str] = None
    primary_loc = item.get("primary_location")
    if isinstance(primary_loc, dict):
        source = primary_loc.get("source")
        if isinstance(source, dict) and source.get("display_name"):
            venue = str(source["display_name"]).strip()

    biblio_obj = item.get("biblio") if isinstance(item.get("biblio"), dict) else {}
    volume = _clean_opt_str(biblio_obj.get("volume"))
    issue = _clean_opt_str(biblio_obj.get("issue"))
    first_page = _clean_opt_str(biblio_obj.get("first_page"))
    last_page = _clean_opt_str(biblio_obj.get("last_page"))
    pages: Optional[str] = None
    if first_page and last_page and first_page != last_page:
        pages = f"{first_page}-{last_page}"
    elif first_page:
        pages = first_page
    elif last_page:
        pages = last_page

    biblio = CandidateBiblio(
        volume=volume,
        issue=issue,
        pages=pages,
        article_number=None,
    )

    arxiv_id: Optional[str] = None
    ids_obj = item.get("ids")
    if isinstance(ids_obj, dict):
        for val in ids_obj.values():
            if isinstance(val, str):
                aid, _ = extract_arxiv_id(val)
                if aid:
                    arxiv_id = aid
                    break
    if not arxiv_id and isinstance(item.get("locations"), list):
        for loc in item["locations"]:
            if not isinstance(loc, dict):
                continue
            for k in ("landing_page_url", "pdf_url"):
                aid, _ = extract_arxiv_id(str(loc.get(k) or ""))
                if aid:
                    arxiv_id = aid
                    break
            if arxiv_id:
                break

    is_retracted_raw = item.get("is_retracted")
    is_retracted = bool(is_retracted_raw) if is_retracted_raw is not None else None
    notices: list[str] = []
    if is_retracted:
        notices.append("Marked as retracted in OpenAlex.")
    if prefix_notice:
        is_retracted = True
        notices.append(prefix_notice)
    update_notice = "; ".join(notices) if notices else None

    url = oa_id if oa_id.startswith("http") else (f"https://doi.org/{doi}" if doi else None)

    cand = CandidateRecord(
        candidate_id=make_candidate_id(ProviderName.openalex, source_id),
        provider=ProviderName.openalex,
        source_record_id=source_id,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        doi=doi,
        arxiv_id=arxiv_id,
        publication_type=item.get("type"),
        url=url,
        match_score=0.0,
        is_retracted=is_retracted,
        update_notice=update_notice,
        retrieved_at=utc_now_iso(),
    )
    return cand, biblio


def normalize_openalex_work(item: dict[str, Any]) -> Optional[CandidateRecord]:
    res = normalize_openalex_work_with_biblio(item)
    return res[0] if res is not None else None


class OpenAlexProvider(BaseProvider):
    provider_name = ProviderName.openalex

    def _base_params(self) -> dict[str, Any]:
        key = self.settings.openalex_api_key.strip()
        return {"api_key": key} if key else {}

    def _headers(self) -> dict[str, str]:
        return {
            "User-Agent": "CiteGuard/1.0 (evidence-first reference verifier)",
            "Accept": "application/json",
        }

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

        # 1. Exact DOI lookup
        if citation.doi:
            clean_doi = normalize_doi(citation.doi)
            if clean_doi and _VALID_DOI_RE.match(clean_doi) and ".." not in clean_doi:
                query_parts.append(f"DOI={clean_doi}")
                doi_url = f"{OPENALEX_BASE}/works/https://doi.org/{quote(clean_doi, safe='/')}"
                res = await self._fetch_json_or_text(
                    url=doi_url,
                    params=self._base_params(),
                    headers=self._headers(),
                    cache_scope="doi",
                )
                total_latency += res.latency_ms
                all_cached = all_cached and res.cached
                last_http_status = res.http_status

                if res.status == ProviderTraceStatus.ok and isinstance(res.payload, dict):
                    normalized = normalize_openalex_work_with_biblio(res.payload)
                    if normalized is not None:
                        cand, biblio = normalized
                        candidates.append(cand)
                        raw_snapshots[cand.candidate_id] = res.payload
                        biblio_by_candidate[cand.candidate_id] = biblio
                        seen_ids.add(cand.candidate_id)
                        doi_resolved_ids.add(cand.candidate_id)
                        doi_lookup_status = "resolved"
                        final_status = ProviderTraceStatus.ok
                elif res.status == ProviderTraceStatus.no_match:
                    doi_lookup_status = "not_found"
                else:
                    doi_lookup_status = "failed"
                    final_status = res.status
                    last_error = res.error_message
            else:
                query_parts.append(f"DOI=invalid({citation.doi})")
                doi_lookup_status = "not_found"

        # 2. Title / bibliographic search when title is present and needed
        should_search_title = bool(citation.title) and (
            not doi_resolved_ids or citation.doi is not None
        )
        if doi_resolved_ids and citation.title and candidates:
            from rapidfuzz import fuzz

            if fuzz.token_sort_ratio(citation.title.lower(), candidates[0].title.lower()) >= 85.0:
                should_search_title = False

        if should_search_title and citation.title:
            query_parts.append(f"search={citation.title[:80]}")
            params = self._base_params()
            params["search"] = citation.title
            params["per-page"] = 5

            search_res = await self._fetch_json_or_text(
                url=f"{OPENALEX_BASE}/works",
                params=params,
                headers=self._headers(),
                cache_scope="search",
            )
            total_latency += search_res.latency_ms
            all_cached = all_cached and search_res.cached
            last_http_status = (
                search_res.http_status if search_res.http_status is not None else last_http_status
            )

            if search_res.status == ProviderTraceStatus.ok and isinstance(search_res.payload, dict):
                results = search_res.payload.get("results", [])
                if isinstance(results, list):
                    for item in results:
                        if not isinstance(item, dict):
                            continue
                        normalized = normalize_openalex_work_with_biblio(item)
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
                final_status = search_res.status
                last_error = search_res.error_message or last_error

        if not query_parts:
            return ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=self.provider_name,
                    status=ProviderTraceStatus.skipped,
                    latency_ms=0,
                    cached=False,
                    http_status=None,
                    query_summary="Skipped: no DOI or title available for OpenAlex query.",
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
