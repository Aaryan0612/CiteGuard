# 04 — Locked API Contract (Single Source of Truth)

Both agents MUST implement this contract exactly. Do not silently rename endpoints, response properties or enum strings. Any change must be proposed to the coordinator and reflected here before code is changed.

## 1. Base configuration

- Backend: `http://localhost:8000`
- API prefix: `/api`
- Frontend dev origin: `http://localhost:5173`
- CORS allow origins: `http://localhost:5173`, `http://127.0.0.1:5173`
- JSON content type: `application/json`
- Export types: `application/json`, `text/csv`, `application/pdf`
- Timestamps: ISO-8601 UTC strings.
- Initial limit: maximum 20 references per verification request; maximum raw input 30,000 characters.

## 2. Canonical enums

### `VerificationStatus`
- `verified_match`
- `metadata_mismatch`
- `incomplete`
- `unresolved`
- `conflicting_records`

### `ResolutionReason`
- `strong_identity_match`
- `no_candidate_match`
- `insufficient_provider_coverage`
- `ambiguous_candidates`
- `insufficient_input`
- `source_conflict`

### `IntegrityFlag`
- `doi_mismatch` — submitted DOI resolved to a different work than the best title/author identity.
- `doi_not_resolved` — submitted DOI did not resolve in the provider checked.
- `author_mismatch`
- `year_mismatch`
- `venue_mismatch`
- `title_mismatch`
- `retraction_notice`
- `correction_notice`
- `expression_of_concern`
- `preprint_only`
- `preprint_vs_published`
- `missing_doi`
- `missing_year`
- `missing_venue`
- `potential_duplicate`

### `FieldMatchState`
- `match`
- `partial`
- `mismatch`
- `missing_in_input`
- `missing_in_source`
- `not_comparable`

### `InputMode`
- `auto`
- `raw_list`
- `doi`
- `title`
- `bibtex`

### `ProviderName`
- `crossref`
- `openalex`
- `arxiv`
- `semantic_scholar`

### `ProviderTraceStatus`
- `ok`
- `no_match`
- `rate_limited`
- `timeout`
- `auth_error`
- `error`
- `skipped`

### `MatchStrength`
- `high`
- `moderate`
- `low`
- `insufficient_evidence`

**Important:** Scores are heuristic ranking values, not probabilities. Do not name a raw similarity score `confidence` or display it as "88% chance correct."

## 3. TypeScript interfaces (mirror in Pydantic)

```ts
export type VerificationStatus =
  | "verified_match" | "metadata_mismatch" | "incomplete"
  | "unresolved" | "conflicting_records";

export type ResolutionReason =
  | "strong_identity_match" | "no_candidate_match"
  | "insufficient_provider_coverage" | "ambiguous_candidates"
  | "insufficient_input" | "source_conflict";

export type IntegrityFlag =
  | "doi_mismatch" | "doi_not_resolved" | "author_mismatch"
  | "year_mismatch" | "venue_mismatch" | "title_mismatch"
  | "retraction_notice" | "correction_notice" | "expression_of_concern"
  | "preprint_only" | "preprint_vs_published"
  | "missing_doi" | "missing_year" | "missing_venue"
  | "potential_duplicate";

export type FieldMatchState =
  | "match" | "partial" | "mismatch"
  | "missing_in_input" | "missing_in_source" | "not_comparable";

export type InputMode = "auto" | "raw_list" | "doi" | "title" | "bibtex";
export type ProviderName = "crossref" | "openalex" | "arxiv" | "semantic_scholar";
export type ProviderTraceStatus =
  | "ok" | "no_match" | "rate_limited" | "timeout"
  | "auth_error" | "error" | "skipped";
export type MatchStrength = "high" | "moderate" | "low" | "insufficient_evidence";

export interface ParsedCitation {
  raw_text: string;
  title: string | null;
  authors: string[];
  year: number | null;
  venue: string | null;
  doi: string | null;
  arxiv_id: string | null;
  publication_type: string | null;
  extraction_method: "deterministic" | "gemini_llm";
  extraction_warnings: string[];
}

export interface FieldComparison {
  field: "title" | "authors" | "year" | "venue" | "doi" | "arxiv_id";
  submitted: string | null;
  verified: string | null;
  similarity: number | null; // heuristic 0..100, not probability
  state: FieldMatchState;
  reason: string;
}

export interface CandidateRecord {
  candidate_id: string;
  provider: ProviderName;
  source_record_id: string;
  title: string;
  authors: string[];
  year: number | null;
  venue: string | null;
  doi: string | null;
  arxiv_id: string | null;
  publication_type: string | null;
  url: string | null;
  match_score: number; // heuristic ranking value, 0..100
  is_retracted: boolean | null;
  update_notice: string | null;
  retrieved_at: string;
}

export interface FormattedCitations {
  apa: string | null;
  ieee: string | null;
  bibtex: string | null;
}

export interface ProviderTrace {
  provider: ProviderName;
  status: ProviderTraceStatus;
  latency_ms: number;
  cached: boolean;
  http_status: number | null;
  query_summary: string;
  error_message: string | null;
  retrieved_count: number;
}

export interface ReferenceResult {
  ref_id: string;
  index: number;
  raw_text: string;
  parsed: ParsedCitation;
  status: VerificationStatus;
  resolution_reason: ResolutionReason;
  match_strength: MatchStrength;
  match_score: number | null; // heuristic, not a calibrated probability
  flags: IntegrityFlag[];
  explanation: string;
  field_diffs: FieldComparison[];
  selected_candidate: CandidateRecord | null;
  alternate_candidates: CandidateRecord[];
  corrected_citations: FormattedCitations | null;
  provider_traces: ProviderTrace[];
  human_reviewed: boolean;
  human_note: string | null;
  selected_candidate_id: string | null;
}

export interface RunSummaryStats {
  total: number;
  verified_match: number;
  metadata_mismatch: number;
  incomplete: number;
  unresolved: number;
  conflicting_records: number;
  retraction_alerts: number;
}

export interface RunSummary {
  run_id: string;
  label: string;
  created_at: string;
  completed_at: string | null;
  input_mode: InputMode;
  use_llm_extraction: boolean;
  providers_used: ProviderName[];
  processing_time_ms: number;
  stats: RunSummaryStats;
  run_status: "completed" | "partial" | "failed";
}

export interface RunDetail extends RunSummary {
  references: ReferenceResult[];
}

export interface VerificationRequest {
  label: string;
  raw_text: string;
  input_mode: InputMode;
  use_llm_extraction: boolean;
  providers: ProviderName[];
}

export interface ParseRequest {
  raw_text: string;
  input_mode: InputMode;
  use_llm_extraction: boolean;
}

export interface ReviewRequest {
  human_reviewed: boolean;
  human_note: string | null;
  selected_candidate_id: string | null;
}

export interface SampleSet {
  id: string;
  name: string;
  description: string;
  raw_text: string;
}

export interface SamplesResponse {
  sets: SampleSet[];
}

export interface DashboardSummary {
  total_runs: number;
  total_references: number;
  verified_match: number;
  metadata_mismatch: number;
  incomplete: number;
  unresolved: number;
  conflicting_records: number;
  retraction_alerts: number;
}

export interface RunsResponse {
  dashboard: DashboardSummary;
  runs: RunSummary[];
}

export interface ErrorEnvelope {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
}

export interface PromptComparisonRequest {
  raw_text: string;
  dry_run: boolean;
  providers?: ProviderName[];
}

export interface PromptComparisonResult {
  version: "v1_naive" | "v2_structured" | "v3_evidence_grounded";
  label: string;
  prompt_text: string;
  raw_output: string | null;
  parsed_verdict: VerificationStatus | null;
  latency_ms: number | null;
  structured_valid: boolean | null;
  error_message: string | null;
}

export interface PromptReferenceComparison {
  input_reference: string;
  retrieved_ground_truth: CandidateRecord[];
  deterministic_status: VerificationStatus;
  results: PromptComparisonResult[];
}

export interface PromptComparisonResponse {
  comparisons: PromptReferenceComparison[];
  dry_run: boolean;
  model_id: string | null;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  database: "connected" | "error";
  llm_available: boolean;
  providers: Array<{
    provider: ProviderName;
    enabled: boolean;
    configured: boolean;
  }>;
}

export interface ParseResponse {
  count: number;
  parsed_citations: ParsedCitation[];
  warnings: string[];
}
```

## 4. Endpoints

### `GET /api/health`
Returns `HealthResponse`. `status` is `degraded` if database initialization failed or the API is unable to serve the basic workflow. Provider live availability should not be falsely asserted by this endpoint; it reports configuration/enabled state.

### `GET /api/samples`
Returns preloaded Case Study 33 sample sets:
```json
{
  "sets": [
    {
      "id": "set_1_valid",
      "name": "Set 1 — Valid",
      "description": "Genuine references with accurate submitted metadata.",
      "raw_text": "..."
    }
  ]
}
```

### `POST /api/parse`
Request:
```json
{
  "raw_text": "Vaswani et al. (2017). Attention Is All You Need. arXiv:1706.03762",
  "input_mode": "auto",
  "use_llm_extraction": false
}
```
Response: `ParseResponse`. This endpoint does not call scholarly providers.

### `POST /api/verify`
Request:
```json
{
  "label": "ML assignment bibliography",
  "raw_text": "Vaswani et al. (2019). Attention Is All You Need. Nature.",
  "input_mode": "auto",
  "use_llm_extraction": false,
  "providers": ["crossref", "openalex", "arxiv"]
}
```
Response: `RunDetail` with HTTP 200 after the run has completed and been persisted. `providers` may omit optional providers; Crossref and OpenAlex should be the default. Use a 422 error for invalid or oversized input.

### `GET /api/runs?limit=50&offset=0`
Returns:
```json
{
  "dashboard": {
    "total_runs": 0,
    "total_references": 0,
    "verified_match": 0,
    "metadata_mismatch": 0,
    "incomplete": 0,
    "unresolved": 0,
    "conflicting_records": 0,
    "retraction_alerts": 0
  },
  "runs": []
}
```
All dashboard values must derive from stored runs, never hardcoded demo values.

### `GET /api/runs/{run_id}`
Returns `RunDetail`, or 404.

### `PATCH /api/runs/{run_id}/references/{ref_id}/review`
Request:
```json
{
  "human_reviewed": true,
  "human_note": "The intended record is the arXiv preprint version.",
  "selected_candidate_id": "candidate-id-or-null"
}
```
When a candidate is selected, recompute field diffs and status using the same deterministic policy. Store an immutable review event. Do not overwrite the original citation or raw candidate snapshot.

### `DELETE /api/runs/{run_id}`
Deletes the run and dependent records; response:
```json
{"deleted": true, "run_id": "..."}
```

### `GET /api/runs/{run_id}/export`
Query parameter `format` is one of `json`, `csv` or `pdf`. Returns the selected file with correct content type and `Content-Disposition`. JSON and CSV are required for MVP; PDF is a required capstone target.

### `POST /api/prompts/compare`
Request:
```json
{
  "raw_text": "Reference string",
  "dry_run": true,
  "providers": ["crossref", "openalex"]
}
```
Response: `PromptComparisonResponse`.

Runs the three prompt experiment versions on up to five references. `dry_run: true` returns rendered prompt text and retrieved evidence without calling an LLM; `raw_output`, `latency_ms`, `structured_valid` and `parsed_verdict` are null in dry-run mode. `dry_run: false` executes only if Gemini is configured; otherwise return 503 with a clear error. Final product status remains the deterministic engine's result, never the LLM's advisory verdict.

## 5. Standard error envelope

All errors:
```json
{
  "error": {
    "code": "INVALID_INPUT",
    "message": "At least one reference must be provided.",
    "details": {}
  }
}
```

Use suitable HTTP codes: 400 bad request, 404 not found, 422 validation/input error, 429 internal rate limit if applicable, 500 unexpected application error, 503 optional dependency unavailable.

## 6. API consistency requirements

- Return all declared fields; use `null` for absent optional values.
- Enum spellings must match exactly.
- Do not leak raw SQLAlchemy/SQLite rows.
- Use a typed TypeScript API client and matching Pydantic schemas.
- `ProviderTrace.status=no_match` means the provider was queried successfully and returned no candidate; it is not a timeout/error.
- `run_status=partial` when one or more provider services failed but the run produced results from available sources.
- `run_status=failed` only when no meaningful verification result could be created.
