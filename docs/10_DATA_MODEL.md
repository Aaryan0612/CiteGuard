# 10 — Data Model and Persistence

Use SQLite for the local MVP. Use SQLAlchemy 2 or a small tested repository layer. Preserve enough snapshots to reopen a result without querying providers again.

## 1. Entity relationship overview

```mermaid
erDiagram
  RUN ||--o{ REFERENCE_RESULT : contains
  REFERENCE_RESULT ||--o{ CANDIDATE_RECORD : retrieves
  REFERENCE_RESULT ||--o{ FIELD_COMPARISON : compares
  RUN ||--o{ PROVIDER_TRACE : records
  REFERENCE_RESULT ||--o{ REVIEW_EVENT : reviewed
  PROVIDER_CACHE ||--o{ PROVIDER_CACHE : caches
```

## 2. Tables

### `runs`
- `run_id` TEXT primary key (UUID).
- `label` TEXT.
- `created_at`, `completed_at` ISO timestamp.
- `input_mode`.
- `raw_input` TEXT.
- `use_llm_extraction` INTEGER.
- `prompt_version`, `model_id` nullable.
- `providers_used_json`.
- `processing_time_ms`.
- `run_status` (`completed`, `partial`, `failed`).
- `stats_json`.
- `decision_policy_version`.

### `reference_results`
- `ref_id` TEXT primary key (UUID).
- `run_id` foreign key with cascade.
- `ref_index` integer.
- `raw_text` TEXT (immutable).
- `parsed_json`.
- `status`.
- `resolution_reason`.
- `match_strength`.
- `match_score` numeric (heuristic only).
- `flags_json`.
- `explanation`.
- `field_diffs_json`.
- `selected_candidate_id` nullable.
- `corrected_citations_json` nullable.
- `provider_traces_json`.
- `human_reviewed` integer.
- `human_note` nullable.

### `candidate_records`
- `candidate_id` TEXT primary key.
- `ref_id` foreign key.
- `provider`, `source_record_id`, `url`.
- normalized title, authors JSON, year, venue, DOI, arXiv ID, publication type.
- `match_score` numeric (heuristic).
- `is_retracted` nullable boolean.
- `update_notice` nullable.
- `retrieved_at`.
- `raw_snapshot_json` or a safe normalized response snapshot.

### `provider_traces`
- `trace_id` TEXT primary key.
- `run_id` foreign key.
- `ref_id` nullable foreign key.
- `provider`, `status`, `http_status`, `query_summary`, `latency_ms`, `cached`, `error_message`, `retrieved_count`, `checked_at`.

### `provider_cache`
- `cache_key` TEXT primary key.
- `provider`.
- `response_json`.
- `fetched_at`.
- `expires_at`.

### `review_events`
- `review_event_id` TEXT primary key.
- `ref_id` foreign key.
- `selected_candidate_id` nullable.
- `human_note`.
- `action` (`mark_reviewed`, `select_candidate`, `clear_review`).
- `created_at`.

## 3. Indexes and constraints

- Index `runs.created_at`.
- Index `reference_results.run_id`.
- Unique `(run_id, ref_index)`.
- Index `(provider, source_record_id)` for candidate lookup.
- Index `provider_cache.expires_at`.
- Enable SQLite foreign keys and WAL mode.
- Cascade child records when a run is deleted.
- Do not expose internal rows directly through API.

## 4. Persistence and immutability

- Preserve original raw citation exactly.
- Store normalized provider metadata with source ID and retrieval time.
- Store the decision policy version and prompt/model information.
- A human review is an event; do not destroy the original machine result.
- Exports should include source URLs and retrieval timestamps.
- Cache expiration must not delete historical evidence snapshots already attached to a run.

## 5. Privacy and retention

Local MVP stores data on the user's machine. State the database path and provide a delete-run function. If the application is hosted later, add accounts and ownership scopes before exposing private history publicly. Do not claim institutional privacy guarantees without an appropriate security review.
