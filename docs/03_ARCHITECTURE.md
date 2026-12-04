# 03 — System Architecture

## 1. Technology

### Frontend
- React + TypeScript + Vite.
- Tailwind CSS and shadcn/ui components.
- React Router.
- lucide-react icons.
- TanStack Query or a small typed fetch layer for server state.

### Backend
- Python 3.11+.
- FastAPI.
- Pydantic v2.
- `httpx` asynchronous HTTP clients.
- RapidFuzz for deterministic string matching.
- SQLite for local persistence.
- ReportLab for PDF export.
- Optional Gemini SDK for extraction, advisory assessment and Prompt Lab only.

## 2. High-level architecture

```mermaid
flowchart TD
    U[User] --> FE[React + TypeScript]
    FE --> API[FastAPI REST API]
    API --> SEG[Reference segmentation]
    SEG --> EXT[Deterministic extraction]
    EXT --> LLM[Optional LLM extraction]
    EXT --> ORCH[Provider orchestration]
    LLM --> ORCH
    ORCH --> CR[Crossref]
    ORCH --> OA[OpenAlex]
    ORCH --> AR[arXiv]
    ORCH --> SS[Optional Semantic Scholar]
    CR --> NORMAL[Candidate normalization]
    OA --> NORMAL
    AR --> NORMAL
    SS --> NORMAL
    NORMAL --> MATCH[Candidate ranking + field diffs]
    MATCH --> POLICY[Deterministic decision policy]
    POLICY --> DB[(SQLite)]
    POLICY --> REPORT[Evidence + correction report]
    REPORT --> FE
```

## 3. Component responsibilities

### Frontend
- Accept and preview input.
- Display progress without fake percentages.
- Show results, field differences, provider traces and candidate records.
- Allow human review and candidate selection.
- Expose exports and Prompt Lab outputs.
- Never compute the final verification status itself.

### FastAPI routes
- Validate input and output schemas.
- Orchestrate services.
- Persist runs and results.
- Return the contract in `04_API_CONTRACT.md`.

### Extraction
- Preserve original raw text.
- Split the bibliography into individual entries.
- Extract available title, authors, year, venue, DOI and arXiv ID.
- Use optional LLM extraction only when explicitly enabled and configured.

### Provider adapters
- Query one scholarly source at a time through a common interface.
- Normalize its response to `CandidateRecord`.
- Return a `ProviderTrace` for every attempted or skipped source.
- Respect source-specific limits and caching.

### Verification engine
- Rank candidate records.
- Compare fields.
- Determine one primary status and independent integrity flags.
- Keep score and evidence separate from final decision.
- Never ask an LLM to determine whether a paper exists.

### Persistence
- Store run metadata, reference results, candidate metadata snapshots, provider traces, review events and HTTP response cache.
- Store enough normalized evidence to reopen a report without re-querying APIs.

## 4. Request lifecycle

1. User pastes references or loads a sample set.
2. Frontend calls `POST /api/parse` for a preview, or `POST /api/verify` directly.
3. Backend creates the run and stores original input.
4. Segmenter identifies individual references and stable ordering.
5. Extractor creates structured metadata.
6. Retrieval orchestrator chooses sources based on identifiers and available fields.
7. Provider adapters query sources asynchronously with bounded concurrency, caching, timeouts and retries.
8. Normalizer converts source results into common candidates.
9. Matcher ranks candidates and compares fields.
10. Decision policy returns status, resolution reason, match strength and integrity flags.
11. Backend stores candidates, diffs, provider traces and decision policy version.
12. Frontend renders the result.
13. User may inspect candidates, add a human review note, select an alternate candidate or copy a safe correction.
14. User exports the run.

## 5. Retrieval strategy

- DOI supplied: attempt exact DOI resolution first. If it resolves, compare the resolved record with the submitted title/authors; if it points to a different work, set `doi_mismatch`. If it does not resolve, set `doi_not_resolved`; this is not the same as a DOI resolving to the wrong work.
- arXiv ID supplied: exact arXiv lookup first; then optionally find a published version through provider-linked DOI or title/authors.
- DOI absent: query Crossref and OpenAlex by normalized title and useful author tokens. Add arXiv search if the work appears to be a preprint or CS/AI/math/physics paper.
- Semantic Scholar is an optional source and should not be required for the base MVP.
- Stop broad retrieval only when identity evidence is strong enough; record skipped providers.
- Do not send identical broad queries to every provider if an exact identifier has already resolved the work.

## 6. Synchronous versus asynchronous processing

The first MVP may process up to 20 references synchronously inside `POST /api/verify`, using async provider calls and a bounded request timeout. The UI shows an indeterminate loading state and provider progress messages only when the backend can report actual progress.

For larger hosted usage, add a durable task queue and status polling/SSE. Do not describe FastAPI in-process `BackgroundTasks` as a durable queue.

## 7. Reliability and provider etiquette

- Use per-provider timeout and concurrency controls.
- Distinguish `NO_MATCH`, `RATE_LIMITED`, `TIMEOUT`, `AUTH_ERROR` and provider/server error.
- Retry only retryable failures, with bounded exponential backoff and jitter.
- Cache responses by provider + normalized query/identifier with configurable TTL.
- Crossref: send a descriptive User-Agent and `mailto` parameter; cache repeated lookups.
- OpenAlex: basic queries can be made without a key; support `OPENALEX_API_KEY` when configured. Its current docs state a free key increases daily budget tenfold and is needed for cursor paging.
- Semantic Scholar: optional adapter, respect API key and rate limits.
- arXiv: be courteous, cache and avoid excessive parallel queries.
- Provider error never means no match.

## 8. Security and privacy

- Local MVP uses no authentication; bind local development server to localhost.
- Do not expose a no-auth local instance to the public internet.
- Provider secrets stay in backend `.env`; never use Vite-exposed environment variables for secrets.
- Ignore `.env`, database files, generated reports and uploaded private documents in Git.
- Treat raw citations, uploaded content and provider metadata as untrusted data.
- Do not send whole PDFs to an LLM by default. If document extraction is added, explain the transfer and obtain explicit opt-in.
- Sanitize filenames and enforce upload limits if file uploads are implemented.
- Do not log full user bibliographies at normal production log levels.

## 9. Source of truth

The backend decision policy is the source of truth. UI components display the status and evidence returned by the backend. LLM output may provide observations or explanations but cannot mutate the deterministic decision result.
