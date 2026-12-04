# CiteGuard Verification Workflow Explanation

This document explains the end-to-end architecture and decision workflow depicted in [citeguard_workflow.mmd](citeguard_workflow.mmd).

## Stage-by-Stage Breakdown

1. **User Input (`1. User Input`)**: The user pastes a single DOI, title, arXiv identifier, BibTeX entry, or multi-reference bibliography (up to 20 references / 30,000 characters) into the Verify References page (`POST /api/verify`) or loads one of the five sample sets (`GET /api/samples`).
2. **Provider & Option Selection (`2. Select Providers & Options`)**: The user selects which scholarly registries to query (`crossref`, `openalex`, `arxiv`, and optionally `semantic_scholar`) and whether optional Gemini extraction (`use_llm_extraction`) should be attempted.
3. **Immutable Input Preservation (`3. Preserve Immutable raw_input & raw_text`)**: CiteGuard preserves the exact submitted text in both the run record and each reference's `raw_text`. No correction or normalization ever overwrites the original submission.
4. **Deterministic Segmentation & Parsing (`4. Deterministic Segmentation & Parsing`)**: The backend splits wrapped multi-line entries, numbered lists, blank-line-separated blocks, and BibTeX entries, extracting titles, ordered authors (`et al.`-aware), years, venues, DOIs, and arXiv IDs while recording extraction warnings when formatting is ambiguous.
5. **Optional Gemini Extraction (`5a / 5b`)**: Only if `use_llm_extraction=true` AND `GEMINI_API_KEY` is configured on the backend does CiteGuard invoke Gemini (`EXTRACT-01`) with delimited untrusted input and strict Pydantic validation. When disabled, unconfigured, timed out, or returning invalid JSON, CiteGuard falls back deterministically (`5b`). LLMs never determine scholarly existence.
6. **Async Provider Retrieval (`6. Async Provider Orchestrator`)**: Selected provider adapters run asynchronously behind bounded semaphores, per-provider timeouts, SQLite response caching (`provider_cache`), and `Retry-After` exponential backoff for HTTP 429/5xx responses.
7. **Explicit Provider Tracing (`7. Record ProviderTrace`)**: Every queried or skipped provider produces a `ProviderTrace` distinguishing `ok`, `no_match`, `rate_limited`, `timeout`, `auth_error`, `error`, and `skipped`. A timeout or rate limit is never collapsed into `no_match`.
8. **Candidate Normalization (`8. Candidate Normalization`)**: Provider responses are normalized into `CandidateRecord` entries plus internal bibliographic locators (`volume`, `issue`, `pages`, `article_number`). Publisher retraction prefixes (e.g. `RETRACTED:`) are separated from the original article title so retraction status does not corrupt title metadata.
9. **Field-Level Matching (`9. Field Matching & Comparison`)**: RapidFuzz and rule-based comparators compare `title`, `authors`, `year`, `venue`, `doi`, and `arxiv_id` into `match`, `partial`, `mismatch`, `missing_in_input`, `missing_in_source`, or `not_comparable`.
10. **Heuristic Candidate Ranking (`10. Heuristic Candidate Ranking`)**: Candidates are scored `0–100` using re-normalized field weights (55% title, 25% authors, 10% year, 10% venue). This score is a ranking heuristic, not a calibrated probability.
11. **Deterministic Status Classification (`11. Deterministic Classifier`)**: The policy engine assigns one of five mutually exclusive primary statuses:
    - `verified_match` — strong unique identity and compatible fields;
    - `metadata_mismatch` — strong identity match with material contradictions (`author_mismatch`, `year_mismatch`, `venue_mismatch`, `title_mismatch`, or `doi_mismatch`);
    - `incomplete` — strong unique identity with omitted key citation fields and no contradiction;
    - `unresolved` — insufficient evidence or provider outages (never labeled "fabricated" from absence alone);
    - `conflicting_records` — multiple plausible distinct works within 8 ranking points or irreconcilable evidence.
12. **Independent Integrity Flags (`12. Separate Integrity Flags`)**: Flags such as `retraction_notice`, `correction_notice`, `expression_of_concern`, `preprint_only`, `preprint_vs_published`, `doi_mismatch`, `doi_not_resolved`, `missing_*`, and `potential_duplicate` are computed on a separate axis from existence status. Safe APA 7, IEEE, and BibTeX citation suggestions are generated only when identity is strong, unambiguous, and free of `doi_mismatch`.
13. **SQLite Persistence (`13. SQLite Persistence`)**: Runs, reference results, normalized candidate snapshots, raw JSON snapshots, provider traces, and cache entries are stored transactionally in SQLite (WAL mode, foreign keys enabled).
14. **Interactive Inspection (`14. React Frontend`)**: The frontend renders the run summary, status badges, field comparison table, candidate evidence links, and provider traces.
15. **Human Review (`15. Human Review`)**: Reviewers can record notes or choose an alternate candidate (`PATCH /api/runs/{run_id}/references/{ref_id}/review`). Selecting an alternate candidate deterministically recomputes field diffs and citations while logging an immutable `review_events` row.
16. **Report Exports (`16. Export Reports`)**: Users can export complete run audits as JSON (`application/json`), CSV (`text/csv`), or a formatted ReportLab PDF report (`application/pdf`).
