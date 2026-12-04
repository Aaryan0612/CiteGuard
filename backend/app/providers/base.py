from __future__ import annotations

import asyncio
import hashlib
import json
import random
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import TYPE_CHECKING, Any, Optional

import httpx

from app.config import Settings
from app.schemas import CandidateRecord, ParsedCitation, ProviderName, ProviderTrace, ProviderTraceStatus

if TYPE_CHECKING:
    from app.repository import RunRepository


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def make_candidate_id(provider: ProviderName, source_record_id: str) -> str:
    digest = hashlib.sha256(f"{provider.value}:{source_record_id}".encode("utf-8")).hexdigest()[:16]
    return f"cand_{provider.value}_{digest}"


def make_cache_key(provider: ProviderName, endpoint: str, params_or_query: str) -> str:
    digest = hashlib.sha256(f"{provider.value}:{endpoint}:{params_or_query}".encode("utf-8")).hexdigest()
    return f"{provider.value}:{digest}"


_RETRACTION_TITLE_PREFIX_RE = re.compile(
    r"^\s*(?:\[(?:retracted|withdrawn)(?:\s+article)?\]\s*|"
    r"(?:retracted(?:\s+article)?|withdrawn(?:\s+article)?)\s*[:\-–—]\s*)",
    re.IGNORECASE,
)


def strip_retraction_title_prefix(title: str) -> tuple[str, Optional[str]]:
    """
    Separate leading publisher retraction/withdrawal prefixes (e.g., 'RETRACTED: ')
    from the original article title so citations preserve the original title.
    """
    cleaned = title.strip()
    match = _RETRACTION_TITLE_PREFIX_RE.match(cleaned)
    if not match:
        return cleaned, None
    stripped = cleaned[match.end() :].strip()
    if not stripped:
        return cleaned, None
    prefix_text = match.group(0).strip()
    return stripped, f"Publisher title prefix indicated retraction/withdrawal ({prefix_text})."


@dataclass(frozen=True)
class CandidateBiblio:
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    article_number: Optional[str] = None


@dataclass
class ProviderSearchResult:
    candidates: list[CandidateRecord]
    trace: ProviderTrace
    raw_snapshots: dict[str, dict[str, Any]] = field(default_factory=dict)
    biblio_by_candidate: dict[str, CandidateBiblio] = field(default_factory=dict)
    doi_lookup_status: Optional[str] = None  # "resolved", "not_found", "failed", None
    doi_resolved_candidate_ids: set[str] = field(default_factory=set)


@dataclass
class HttpFetchResult:
    status: ProviderTraceStatus
    http_status: Optional[int]
    payload: Optional[Any]
    raw_text: Optional[str]
    latency_ms: int
    cached: bool
    error_message: Optional[str] = None


def parse_retry_after(header_value: Optional[str]) -> Optional[float]:
    if not header_value:
        return None
    stripped = header_value.strip()
    try:
        seconds = float(stripped)
        return max(0.0, min(seconds, 10.0))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(stripped)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = (dt - datetime.now(timezone.utc)).total_seconds()
        return max(0.0, min(delta, 10.0))
    except Exception:
        return None


class BaseProvider(ABC):
    provider_name: ProviderName
    max_concurrency: int = 3
    max_retries: int = 2

    def __init__(
        self,
        client: httpx.AsyncClient,
        settings: Settings,
        cache_repo: Optional[RunRepository] = None,
    ) -> None:
        self.client = client
        self.settings = settings
        self.cache_repo = cache_repo
        self._semaphore = asyncio.Semaphore(self.max_concurrency)

    @abstractmethod
    async def search(self, citation: ParsedCitation) -> ProviderSearchResult:
        raise NotImplementedError

    async def _fetch_json_or_text(
        self,
        *,
        url: str,
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
        cache_scope: str,
        expect_json: bool = True,
    ) -> HttpFetchResult:
        sorted_params = json.dumps(params or {}, sort_keys=True)
        cache_key = make_cache_key(self.provider_name, url, f"{cache_scope}:{sorted_params}")

        if self.cache_repo is not None:
            cached_raw = self.cache_repo.get_cached_response(cache_key)
            if cached_raw is not None:
                try:
                    cached_obj = json.loads(cached_raw)
                    return HttpFetchResult(
                        status=ProviderTraceStatus(cached_obj["status"]),
                        http_status=cached_obj.get("http_status"),
                        payload=cached_obj.get("payload"),
                        raw_text=cached_obj.get("raw_text"),
                        latency_ms=0,
                        cached=True,
                        error_message=cached_obj.get("error_message"),
                    )
                except Exception:
                    pass

        start = time.perf_counter()
        last_result: Optional[HttpFetchResult] = None

        async with self._semaphore:
            for attempt in range(self.max_retries + 1):
                try:
                    response = await self.client.get(
                        url,
                        params=params,
                        headers=headers,
                        timeout=self.settings.request_timeout_seconds,
                    )
                    elapsed_ms = int((time.perf_counter() - start) * 1000)

                    if response.status_code == 200:
                        if expect_json:
                            try:
                                data = response.json()
                            except ValueError as exc:
                                return HttpFetchResult(
                                    status=ProviderTraceStatus.error,
                                    http_status=200,
                                    payload=None,
                                    raw_text=None,
                                    latency_ms=elapsed_ms,
                                    cached=False,
                                    error_message=f"Malformed JSON payload from provider: {exc}",
                                )
                            result = HttpFetchResult(
                                status=ProviderTraceStatus.ok,
                                http_status=200,
                                payload=data,
                                raw_text=None,
                                latency_ms=elapsed_ms,
                                cached=False,
                            )
                        else:
                            result = HttpFetchResult(
                                status=ProviderTraceStatus.ok,
                                http_status=200,
                                payload=None,
                                raw_text=response.text,
                                latency_ms=elapsed_ms,
                                cached=False,
                            )
                        self._save_cache(cache_key, result)
                        return result

                    if response.status_code == 404:
                        result = HttpFetchResult(
                            status=ProviderTraceStatus.no_match,
                            http_status=404,
                            payload=None,
                            raw_text=None,
                            latency_ms=elapsed_ms,
                            cached=False,
                            error_message=None,
                        )
                        self._save_cache(cache_key, result)
                        return result

                    if response.status_code in (401, 403):
                        return HttpFetchResult(
                            status=ProviderTraceStatus.auth_error,
                            http_status=response.status_code,
                            payload=None,
                            raw_text=None,
                            latency_ms=elapsed_ms,
                            cached=False,
                            error_message=f"Provider rejected credentials/access (HTTP {response.status_code}).",
                        )

                    if response.status_code == 429:
                        last_result = HttpFetchResult(
                            status=ProviderTraceStatus.rate_limited,
                            http_status=429,
                            payload=None,
                            raw_text=None,
                            latency_ms=elapsed_ms,
                            cached=False,
                            error_message="Provider rate limit exceeded (HTTP 429).",
                        )
                        if attempt < self.max_retries:
                            retry_after = parse_retry_after(response.headers.get("Retry-After"))
                            delay = retry_after if retry_after is not None else min(4.0, (0.5 * (2**attempt)) + random.uniform(0.05, 0.25))
                            await asyncio.sleep(delay)
                            continue
                        return last_result

                    if 500 <= response.status_code < 600:
                        last_result = HttpFetchResult(
                            status=ProviderTraceStatus.error,
                            http_status=response.status_code,
                            payload=None,
                            raw_text=None,
                            latency_ms=elapsed_ms,
                            cached=False,
                            error_message=f"Provider server error (HTTP {response.status_code}).",
                        )
                        if attempt < self.max_retries:
                            delay = min(3.0, (0.4 * (2**attempt)) + random.uniform(0.05, 0.2))
                            await asyncio.sleep(delay)
                            continue
                        return last_result

                    return HttpFetchResult(
                        status=ProviderTraceStatus.error,
                        http_status=response.status_code,
                        payload=None,
                        raw_text=None,
                        latency_ms=elapsed_ms,
                        cached=False,
                        error_message=f"Unexpected HTTP {response.status_code} from provider.",
                    )

                except httpx.TimeoutException:
                    elapsed_ms = int((time.perf_counter() - start) * 1000)
                    last_result = HttpFetchResult(
                        status=ProviderTraceStatus.timeout,
                        http_status=None,
                        payload=None,
                        raw_text=None,
                        latency_ms=elapsed_ms,
                        cached=False,
                        error_message="Provider request timed out.",
                    )
                    if attempt < self.max_retries:
                        await asyncio.sleep(0.25 * (attempt + 1))
                        continue
                    return last_result

                except httpx.RequestError as exc:
                    elapsed_ms = int((time.perf_counter() - start) * 1000)
                    return HttpFetchResult(
                        status=ProviderTraceStatus.error,
                        http_status=None,
                        payload=None,
                        raw_text=None,
                        latency_ms=elapsed_ms,
                        cached=False,
                        error_message=f"Network error contacting provider ({type(exc).__name__}).",
                    )

        return last_result or HttpFetchResult(
            status=ProviderTraceStatus.error,
            http_status=None,
            payload=None,
            raw_text=None,
            latency_ms=int((time.perf_counter() - start) * 1000),
            cached=False,
            error_message="Provider request failed after retries.",
        )

    def _save_cache(self, cache_key: str, result: HttpFetchResult) -> None:
        if self.cache_repo is None:
            return
        try:
            serialized = json.dumps(
                {
                    "status": result.status.value,
                    "http_status": result.http_status,
                    "payload": result.payload,
                    "raw_text": result.raw_text,
                    "error_message": result.error_message,
                }
            )
            self.cache_repo.set_cached_response(
                cache_key=cache_key,
                provider=self.provider_name.value,
                response_json=serialized,
                ttl_hours=self.settings.cache_ttl_hours,
            )
        except Exception:
            pass
