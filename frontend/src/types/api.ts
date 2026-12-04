/**
 * TypeScript mirror of docs/04_API_CONTRACT.md (locked contract).
 *
 * Do not rename fields, endpoints or enum strings here. If the contract
 * changes, the coordinator updates docs/04_API_CONTRACT.md first and both
 * implementations follow it.
 */

export type VerificationStatus =
  | "verified_match"
  | "metadata_mismatch"
  | "incomplete"
  | "unresolved"
  | "conflicting_records";

export type ResolutionReason =
  | "strong_identity_match"
  | "no_candidate_match"
  | "insufficient_provider_coverage"
  | "ambiguous_candidates"
  | "insufficient_input"
  | "source_conflict";

export type IntegrityFlag =
  | "doi_mismatch"
  | "doi_not_resolved"
  | "author_mismatch"
  | "year_mismatch"
  | "venue_mismatch"
  | "title_mismatch"
  | "retraction_notice"
  | "correction_notice"
  | "expression_of_concern"
  | "preprint_only"
  | "preprint_vs_published"
  | "missing_doi"
  | "missing_year"
  | "missing_venue"
  | "potential_duplicate";

export type FieldMatchState =
  | "match"
  | "partial"
  | "mismatch"
  | "missing_in_input"
  | "missing_in_source"
  | "not_comparable";

export type InputMode = "auto" | "raw_list" | "doi" | "title" | "bibtex";
export type ProviderName = "crossref" | "openalex" | "arxiv" | "semantic_scholar";
export type ProviderTraceStatus =
  | "ok"
  | "no_match"
  | "rate_limited"
  | "timeout"
  | "auth_error"
  | "error"
  | "skipped";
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

/* ------------------------------------------------------------------------- *
 * Types written in the endpoint section of the same contract.
 * These are not new response shapes: they describe documented payloads.
 * ------------------------------------------------------------------------- */

/** DELETE /api/runs/{run_id} response. */
export interface DeleteRunResponse {
  deleted: boolean;
  run_id: string;
}

/** `format` query parameter for GET /api/runs/{run_id}/export. */
export type ExportFormat = "json" | "csv" | "pdf";

/** PATCH /api/runs/{run_id}/references/{ref_id}/review has no documented
 * response body. The frontend treats any 2xx as success and re-reads the run
 * through GET /api/runs/{run_id}, so no response type is invented here. */
