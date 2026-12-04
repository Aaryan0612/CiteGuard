from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class VerificationStatus(str, Enum):
    verified_match = "verified_match"
    metadata_mismatch = "metadata_mismatch"
    incomplete = "incomplete"
    unresolved = "unresolved"
    conflicting_records = "conflicting_records"


class ResolutionReason(str, Enum):
    strong_identity_match = "strong_identity_match"
    no_candidate_match = "no_candidate_match"
    insufficient_provider_coverage = "insufficient_provider_coverage"
    ambiguous_candidates = "ambiguous_candidates"
    insufficient_input = "insufficient_input"
    source_conflict = "source_conflict"


class IntegrityFlag(str, Enum):
    doi_mismatch = "doi_mismatch"
    doi_not_resolved = "doi_not_resolved"
    author_mismatch = "author_mismatch"
    year_mismatch = "year_mismatch"
    venue_mismatch = "venue_mismatch"
    title_mismatch = "title_mismatch"
    retraction_notice = "retraction_notice"
    correction_notice = "correction_notice"
    expression_of_concern = "expression_of_concern"
    preprint_only = "preprint_only"
    preprint_vs_published = "preprint_vs_published"
    missing_doi = "missing_doi"
    missing_year = "missing_year"
    missing_venue = "missing_venue"
    potential_duplicate = "potential_duplicate"


class FieldMatchState(str, Enum):
    match = "match"
    partial = "partial"
    mismatch = "mismatch"
    missing_in_input = "missing_in_input"
    missing_in_source = "missing_in_source"
    not_comparable = "not_comparable"


class InputMode(str, Enum):
    auto = "auto"
    raw_list = "raw_list"
    doi = "doi"
    title = "title"
    bibtex = "bibtex"


class ProviderName(str, Enum):
    crossref = "crossref"
    openalex = "openalex"
    arxiv = "arxiv"
    semantic_scholar = "semantic_scholar"


class ProviderTraceStatus(str, Enum):
    ok = "ok"
    no_match = "no_match"
    rate_limited = "rate_limited"
    timeout = "timeout"
    auth_error = "auth_error"
    error = "error"
    skipped = "skipped"


class MatchStrength(str, Enum):
    high = "high"
    moderate = "moderate"
    low = "low"
    insufficient_evidence = "insufficient_evidence"


class ParsedCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_text: str
    title: Optional[str] = None
    authors: list[str] = Field(default_factory=list)
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    publication_type: Optional[str] = None
    extraction_method: Literal["deterministic", "gemini_llm"] = "deterministic"
    extraction_warnings: list[str] = Field(default_factory=list)


class FieldComparison(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: Literal["title", "authors", "year", "venue", "doi", "arxiv_id"]
    submitted: Optional[str] = None
    verified: Optional[str] = None
    similarity: Optional[float] = None
    state: FieldMatchState
    reason: str


class CandidateRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    provider: ProviderName
    source_record_id: str
    title: str
    authors: list[str] = Field(default_factory=list)
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    publication_type: Optional[str] = None
    url: Optional[str] = None
    match_score: float = 0.0
    is_retracted: Optional[bool] = None
    update_notice: Optional[str] = None
    retrieved_at: str


class FormattedCitations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    apa: Optional[str] = None
    ieee: Optional[str] = None
    bibtex: Optional[str] = None


class ProviderTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: ProviderName
    status: ProviderTraceStatus
    latency_ms: int = 0
    cached: bool = False
    http_status: Optional[int] = None
    query_summary: str
    error_message: Optional[str] = None
    retrieved_count: int = 0


class ReferenceResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ref_id: str
    index: int
    raw_text: str
    parsed: ParsedCitation
    status: VerificationStatus
    resolution_reason: ResolutionReason
    match_strength: MatchStrength
    match_score: Optional[float] = None
    flags: list[IntegrityFlag] = Field(default_factory=list)
    explanation: str
    field_diffs: list[FieldComparison] = Field(default_factory=list)
    selected_candidate: Optional[CandidateRecord] = None
    alternate_candidates: list[CandidateRecord] = Field(default_factory=list)
    corrected_citations: Optional[FormattedCitations] = None
    provider_traces: list[ProviderTrace] = Field(default_factory=list)
    human_reviewed: bool = False
    human_note: Optional[str] = None
    selected_candidate_id: Optional[str] = None


class RunSummaryStats(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int = 0
    verified_match: int = 0
    metadata_mismatch: int = 0
    incomplete: int = 0
    unresolved: int = 0
    conflicting_records: int = 0
    retraction_alerts: int = 0


class RunSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    label: str
    created_at: str
    completed_at: Optional[str] = None
    input_mode: InputMode
    use_llm_extraction: bool
    providers_used: list[ProviderName] = Field(default_factory=list)
    processing_time_ms: int = 0
    stats: RunSummaryStats
    run_status: Literal["completed", "partial", "failed"]


class RunDetail(RunSummary):
    references: list[ReferenceResult] = Field(default_factory=list)


class VerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(default="Verification Run", max_length=200)
    raw_text: str
    input_mode: InputMode = InputMode.auto
    use_llm_extraction: bool = False
    providers: list[ProviderName] = Field(
        default_factory=lambda: [ProviderName.crossref, ProviderName.openalex]
    )


class ParseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_text: str
    input_mode: InputMode = InputMode.auto
    use_llm_extraction: bool = False


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    human_reviewed: bool
    human_note: Optional[str] = Field(default=None, max_length=4000)
    selected_candidate_id: Optional[str] = None


class SampleSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    description: str
    raw_text: str


class SamplesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sets: list[SampleSet]


class DashboardSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_runs: int = 0
    total_references: int = 0
    verified_match: int = 0
    metadata_mismatch: int = 0
    incomplete: int = 0
    unresolved: int = 0
    conflicting_records: int = 0
    retraction_alerts: int = 0


class RunsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dashboard: DashboardSummary
    runs: list[RunSummary]


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error: ErrorDetail


class PromptComparisonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_text: str
    dry_run: bool = True
    providers: Optional[list[ProviderName]] = None


class PromptComparisonResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["v1_naive", "v2_structured", "v3_evidence_grounded"]
    label: str
    prompt_text: str
    raw_output: Optional[str] = None
    parsed_verdict: Optional[VerificationStatus] = None
    latency_ms: Optional[int] = None
    structured_valid: Optional[bool] = None
    error_message: Optional[str] = None


class PromptReferenceComparison(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input_reference: str
    retrieved_ground_truth: list[CandidateRecord] = Field(default_factory=list)
    deterministic_status: VerificationStatus
    results: list[PromptComparisonResult]


class PromptComparisonResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comparisons: list[PromptReferenceComparison]
    dry_run: bool
    model_id: Optional[str] = None


class ProviderHealthItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: ProviderName
    enabled: bool
    configured: bool


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded"]
    database: Literal["connected", "error"]
    llm_available: bool
    providers: list[ProviderHealthItem]


class ParseResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: int
    parsed_citations: list[ParsedCitation]
    warnings: list[str] = Field(default_factory=list)


class DeleteRunResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deleted: bool
    run_id: str
