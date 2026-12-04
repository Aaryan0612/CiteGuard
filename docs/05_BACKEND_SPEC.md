# 05 — Backend Engineering Specification (Codex)

**Ownership:** Codex exclusively owns `backend/`. Do not edit `frontend/`.

## 1. Stack and dependencies

- Python 3.11+
- `fastapi`
- `uvicorn[standard]`
- `pydantic>=2`
- `pydantic-settings`
- `httpx`
- `rapidfuzz`
- `sqlalchemy>=2`
- `python-dotenv`
- `reportlab`
- `google-genai` (optional; only called when configured)
- `pytest`
- `pytest-asyncio`

Use compatible current versions; do not pin to obsolete versions unless required by the local environment.

## 2. Environment

Create `backend/.env.example`:
```env
DATABASE_URL=sqlite:///./data/citeguard.db
CROSSREF_MAILTO=
OPENALEX_API_KEY=
SEMANTIC_SCHOLAR_API_KEY=
GEMINI_API_KEY=
GEMINI_MODEL=
REQUEST_TIMEOUT_SECONDS=8
CACHE_TTL_HOURS=24
MAX_REFERENCES_PER_RUN=20
MAX_INPUT_CHARS=30000
```

- `GEMINI_MODEL` is configurable; do not hardcode a model name into logic.
- Empty optional keys must not prevent app startup.
- Crossref and OpenAlex are default providers; arXiv is available for matching arXiv records; Semantic Scholar is optional.
- OpenAlex supports basic API access without a key; a free key increases its daily budget and supports cursor paging.
- Never commit `.env`, secrets or the local database.

## 3. Suggested backend structure

```text
backend/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── schemas.py
│   ├── database.py
│   ├── api/routes.py
│   ├── extraction/
│   │   ├── segmentation.py
│   │   ├── deterministic.py
│   │   └── llm_extractor.py
│   ├── providers/
│   │   ├── base.py
│   │   ├── crossref.py
│   │   ├── openalex.py
│   │   ├── arxiv.py
│   │   └── semantic_scholar.py
│   ├── verification/
│   │   ├── normalization.py
│   │   ├── matcher.py
│   │   ├── classifier.py
│   │   └── orchestrator.py
│   └── reporting/
│       ├── formatters.py
│       └── exporters.py
├── data/
│   └── sample_sets.json
├── tests/
├── requirements.txt
└── .env.example
```

## 4. Reference segmentation and extraction

### 4.1 Segmentation
- Preserve exact original input in the run record.
- Support blank-line separated entries, numbered references, bracketed IEEE numbers and BibTeX entries.
- Do not split on every line break; reference entries may wrap across multiple lines.
- Return parse warnings when segmentation is uncertain.
- Expose parsed reference count before verification where possible.
- Never silently drop a line or reference.

### 4.2 Deterministic parser
Implement reliable first:
- DOI normalization: support `doi:`, `https://doi.org/`, `http://dx.doi.org/` and bare DOI; strip trailing punctuation safely.
- arXiv ID extraction: support `arXiv:YYMM.NNNNN`, optional version suffix, and arxiv.org URLs.
- BibTeX parsing: use a mature parser if possible; handle `article`, `inproceedings`, `misc`, `book`, `phdthesis` and unknown types gracefully.
- Bare DOI: set DOI and leave title/authors/year null until retrieval.
- Plain title: if only a short title line is provided, treat it as title.
- APA/IEEE/MLA extraction: implement best-effort heuristics and return warnings for ambiguous parsing.
- Author parsing must preserve order, initials, particles, suffixes and names with compound surnames. Do not assume splitting every author on comma is safe for APA format.

### 4.3 Optional Gemini extractor
Invoke only if `use_llm_extraction=true` and `GEMINI_API_KEY` is configured.
- Use the prompt in `08_PROMPT_LIBRARY_AND_LAB.md`.
- Ask for strict JSON matching Pydantic schema.
- Treat raw citation as untrusted data and delimit it.
- Validate output; no missing field may be invented.
- On timeout, malformed JSON or schema failure, fall back to deterministic parsing and append an extraction warning.
- Store prompt version and model ID.
- Never call Gemini for verification ground truth.

## 5. Provider adapter interface

Each provider adapter should expose an async method:
```python
async def search(self, citation: ParsedCitation) -> tuple[list[CandidateRecord], ProviderTrace]:
    ...
```
and a consistent result-normalization function.

Adapters:
- `CrossrefProvider`
- `OpenAlexProvider`
- `ArxivProvider`
- `SemanticScholarProvider` (optional)

### Crossref
- Base: `https://api.crossref.org`
- Use exact DOI route for DOI input, then bibliographic search if needed.
- For title search, query `works` with `query.bibliographic` or appropriate query fields; request a small top-k.
- Include `mailto` and descriptive User-Agent.
- Inspect Crossref update metadata and source relations for retraction/correction signals; preserve exact notice relation and source URL.
- Do not assume the absence of a Crossref retraction signal proves a paper is not retracted.

### OpenAlex
- Base: `https://api.openalex.org`
- DOI lookup through the work DOI route; normalize DOI URL.
- Title search `/works?search=...&per-page=...`.
- Optional `api_key` query parameter or supported authorization header from config.
- Extract `display_name`, author display names, publication year, primary location source, DOI, arXiv IDs where available, `is_retracted`, and OpenAlex ID/URL.
- Avoid deprecated API fields; use current documentation.

### arXiv
- Use `https://export.arxiv.org/api/query`.
- Exact identifier lookup before title search.
- Parse Atom XML with `xml.etree.ElementTree`.
- Extract title, ordered authors, published date, ID, DOI where present, and version.
- Do not treat arXiv submission year as proof of the final journal/conference publication year.

### Semantic Scholar
- Optional; off by default unless user enables it or config makes it available.
- Use `x-api-key` when configured.
- Request only fields required by CandidateRecord.
- Handle rate limits explicitly.
- Never make the core app depend on its availability.

## 6. HTTP reliability

- Reuse `httpx.AsyncClient` per app lifecycle where practical.
- Apply provider-specific timeout.
- Limit concurrent requests with semaphores.
- Cache normalized request/response by provider + query.
- Retry 429 and selected 5xx responses with bounded exponential backoff and jitter; obey `Retry-After` where supplied.
- Do not retry invalid queries or authentication errors indefinitely.
- `404` on exact DOI means the DOI lookup had no record; do not call it a successful paper mismatch without a separate matching candidate.
- Store HTTP status, latency, cache hit and concise error in ProviderTrace.

## 7. API implementation
Implement every endpoint in `04_API_CONTRACT.md`. Keep route handlers thin:
- validate request;
- call service;
- serialize Pydantic response;
- return structured error envelope.

## 8. Persistence
Persist:
- runs;
- reference results;
- candidate records (normalized snapshots);
- provider traces/checks;
- API response cache;
- human review events.

Use SQLite foreign keys and WAL mode. Use transaction boundaries for complete verification runs and review updates. See `10_DATA_MODEL.md`.

## 9. Export
- JSON: complete RunDetail.
- CSV: one row per reference; include status, parsed fields, flags, candidate values, source URL and review state.
- PDF: ReportLab; include run label, timestamp, provider coverage, summary counts, each reference's submitted vs retrieved fields, flags, explanations and evidence URLs. PDF export must not imply official certification.

## 10. Required tests
- Extraction tests: DOI, arXiv, BibTeX, APA/IEEE samples, wrapped multi-line references, malformed entries.
- Provider tests: successful lookup, no result, 404, 429, 5xx, timeout, malformed payload, missing optional key.
- Matching tests: `et al.`, author ordering, initials, diacritics, venue aliases, DOI mismatch and year version drift.
- Classifier tests: unresolved != fabricated; provider error != no match; retraction flag independent of existence status; venue mismatch is not ignored; correction denied for ambiguous candidates.
- API tests for all contract endpoints with mocked providers.
- Run `pytest` and report the actual result.

## 11. Backend completion report
At handoff, list:
- files created/changed;
- commands run;
- pytest results;
- provider calls verified live (if any);
- known limitations;
- frontend assumptions and API contract confirmation.
