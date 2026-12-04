from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import quote

from app.extraction.deterministic import extract_arxiv_id, normalize_doi
from app.providers.base import (
    BaseProvider,
    CandidateBiblio,
    HttpFetchResult,
    ProviderSearchResult,
    make_candidate_id,
    strip_retraction_title_prefix,
    utc_now_iso,
)
from app.schemas import CandidateRecord, ParsedCitation, ProviderName, ProviderTrace, ProviderTraceStatus

CROSSREF_BASE = "https://api.crossref.org"
_VALID_DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s?#\\@\x00-\x1f]+$")


def _extract_year(item: dict[str, Any]) -> Optional[int]:
    for key in ("published-print", "published-online", "published", "issued", "created"):
        part = item.get(key)
        if isinstance(part, dict):
            date_parts = part.get("date-parts")
            if isinstance(date_parts, list) and date_parts and isinstance(date_parts[0], list) and date_parts[0]:
                try:
                    return int(date_parts[0][0])
                except (TypeError, ValueError):
                    continue
    return None


def _extract_authors(item: dict[str, Any]) -> list[str]:
    authors: list[str] = []
    raw_authors = item.get("author")
    if not isinstance(raw_authors, list):
        return authors
    for auth in raw_authors:
        if not isinstance(auth, dict):
            continue
        given = (auth.get("given") or "").strip()
        family = (auth.get("family") or "").strip()
        name = (auth.get("name") or "").strip()
        if family and given:
            authors.append(f"{given} {family}")
        elif family:
            authors.append(family)
        elif name:
            authors.append(name)
    return authors


def _extract_update_flags(item: dict[str, Any]) -> tuple[Optional[bool], Optional[str]]:
    notices: list[str] = []
    is_retracted: Optional[bool] = None

    for key in ("updated-by", "update-to"):
        updates = item.get(key)
        if isinstance(updates, list):
            for upd in updates:
                if not isinstance(upd, dict):
                    continue
                upd_type = str(upd.get("type") or "").lower()
                label = str(upd.get("label") or upd.get("type") or "").strip()
                upd_doi = upd.get("DOI")
                if "retract" in upd_type or "retract" in label.lower():
                    is_retracted = True
                    msg = f"Retraction notice ({label or upd_type})"
                    if upd_doi:
                        msg += f": https://doi.org/{upd_doi}"
                    notices.append(msg)
                elif "concern" in upd_type or "concern" in label.lower():
                    msg = f"Expression of concern ({label or upd_type})"
                    if upd_doi:
                        msg += f": https://doi.org/{upd_doi}"
                    notices.append(msg)
                elif "correct" in upd_type or "errat" in upd_type or "corrig" in upd_type:
                    msg = f"Correction notice ({label or upd_type})"
                    if upd_doi:
                        msg += f": https://doi.org/{upd_doi}"
                    notices.append(msg)

    relation = item.get("relation")
    if isinstance(relation, dict):
        for rel_key, rel_items in relation.items():
            rel_lower = rel_key.lower()
            if "retract" in rel_lower:
                is_retracted = True
                rel_doi = None
                if isinstance(rel_items, list) and rel_items and isinstance(rel_items[0], dict):
                    rel_doi = rel_items[0].get("id")
                notices.append(
                    f"Retracted ({rel_key})" + (f": {rel_doi}" if rel_doi else "")
                )

    return is_retracted, "; ".join(notices) if notices else None


def _clean_opt_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def normalize_crossref_work_with_biblio(
    item: dict[str, Any],
) -> Optional[tuple[CandidateRecord, CandidateBiblio]]:
    titles = item.get("title")
    raw_title = ""
    if isinstance(titles, list) and titles:
        raw_title = str(titles[0]).strip()
    elif isinstance(titles, str):
        raw_title = titles.strip()
    if not raw_title:
        return None

    title, prefix_notice = strip_retraction_title_prefix(raw_title)

    doi = normalize_doi(item.get("DOI"))
    source_id = doi or str(item.get("URL") or title[:80])

    container = item.get("container-title")
    venue = None
    if isinstance(container, list) and container:
        venue = str(container[0]).strip() or None
    elif isinstance(container, str):
        venue = container.strip() or None

    url = item.get("URL")
    if not url and doi:
        url = f"https://doi.org/{doi}"

    arxiv_id, _ = extract_arxiv_id(str(item.get("URL") or ""))
    is_retracted, update_notice = _extract_update_flags(item)
    if prefix_notice:
        is_retracted = True
        if update_notice:
            update_notice = f"{update_notice}; {prefix_notice}"
        else:
            update_notice = prefix_notice

    biblio = CandidateBiblio(
        volume=_clean_opt_str(item.get("volume")),
        issue=_clean_opt_str(item.get("issue")),
        pages=_clean_opt_str(item.get("page")),
        article_number=_clean_opt_str(item.get("article-number")),
    )

    cand = CandidateRecord(
        candidate_id=make_candidate_id(ProviderName.crossref, source_id),
        provider=ProviderName.crossref,
        source_record_id=source_id,
        title=title,
        authors=_extract_authors(item),
        year=_extract_year(item),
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


def normalize_crossref_work(item: dict[str, Any]) -> Optional[CandidateRecord]:
    res = normalize_crossref_work_with_biblio(item)
    return res[0] if res is not None else None


class CrossrefProvider(BaseProvider):
    provider_name = ProviderName.crossref

    def _headers(self) -> dict[str, str]:
        mailto = self.settings.crossref_mailto.strip()
        ua = "CiteGuard/1.0 (https://github.com/citeguard; evidence-first reference verifier)"
        if mailto:
            ua = f"CiteGuard/1.0 (mailto:{mailto})"
        return {"User-Agent": ua, "Accept": "application/json"}

    def _base_params(self) -> dict[str, Any]:
        mailto = self.settings.crossref_mailto.strip()
        return {"mailto": mailto} if mailto else {}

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

        # 1. Exact DOI lookup if present
        if citation.doi:
            clean_doi = normalize_doi(citation.doi)
            if clean_doi and _VALID_DOI_RE.match(clean_doi) and ".." not in clean_doi:
                query_parts.append(f"DOI={clean_doi}")
                doi_url = f"{CROSSREF_BASE}/works/{quote(clean_doi, safe='')}"
                res: HttpFetchResult = await self._fetch_json_or_text(
                    url=doi_url,
                    params=self._base_params(),
                    headers=self._headers(),
                    cache_scope="doi",
                )
                total_latency += res.latency_ms
                all_cached = all_cached and res.cached
                last_http_status = res.http_status

                if res.status == ProviderTraceStatus.ok and isinstance(res.payload, dict):
                    msg = res.payload.get("message")
                    if isinstance(msg, dict):
                        normalized = normalize_crossref_work_with_biblio(msg)
                        if normalized is not None:
                            cand, biblio = normalized
                            candidates.append(cand)
                            raw_snapshots[cand.candidate_id] = msg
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

        # 2. Bibliographic search if no exact DOI candidate OR if title exists and DOI didn't resolve or might mismatch
        should_search_bib = bool(citation.title) and (
            not doi_resolved_ids or citation.doi is not None
        )
        # Skip redundant bib search if DOI resolved cleanly AND title already closely matches
        if doi_resolved_ids and citation.title and candidates:
            from rapidfuzz import fuzz

            title_sim = fuzz.token_sort_ratio(citation.title.lower(), candidates[0].title.lower())
            if title_sim >= 85.0:
                should_search_bib = False

        if should_search_bib and citation.title:
            bib_query = citation.title
            if citation.authors:
                first_author = citation.authors[0].split(",")[0].strip()
                if first_author:
                    bib_query = f"{citation.title} {first_author}"
            query_parts.append(f"query.bibliographic={bib_query[:80]}")

            params = self._base_params()
            params["query.bibliographic"] = bib_query
            params["rows"] = 5
            bib_res = await self._fetch_json_or_text(
                url=f"{CROSSREF_BASE}/works",
                params=params,
                headers=self._headers(),
                cache_scope="bib",
            )
            total_latency += bib_res.latency_ms
            all_cached = all_cached and bib_res.cached
            last_http_status = bib_res.http_status if bib_res.http_status is not None else last_http_status

            if bib_res.status == ProviderTraceStatus.ok and isinstance(bib_res.payload, dict):
                items = bib_res.payload.get("message", {}).get("items", [])
                if isinstance(items, list):
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        normalized = normalize_crossref_work_with_biblio(item)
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
                final_status = bib_res.status
                last_error = bib_res.error_message or last_error

        if not query_parts:
            return ProviderSearchResult(
                candidates=[],
                trace=ProviderTrace(
                    provider=self.provider_name,
                    status=ProviderTraceStatus.skipped,
                    latency_ms=0,
                    cached=False,
                    http_status=None,
                    query_summary="Skipped: no DOI or title available for Crossref query.",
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
