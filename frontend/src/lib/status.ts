import {
  BadgeCheck,
  CircleDashed,
  CircleHelp,
  GitCompareArrows,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import type {
  FieldMatchState,
  InputMode,
  IntegrityFlag,
  MatchStrength,
  ProviderName,
  ProviderTraceStatus,
  ResolutionReason,
  VerificationStatus,
} from "@/types/api";

export type Tone = "verified" | "mismatch" | "incomplete" | "unresolved" | "conflict";

export interface VerificationStatusMeta {
  label: string;
  definition: string;
  tone: Tone;
  icon: LucideIcon;
}

export const VERIFICATION_STATUS_ORDER: VerificationStatus[] = [
  "verified_match",
  "metadata_mismatch",
  "incomplete",
  "unresolved",
  "conflicting_records",
];

export const VERIFICATION_STATUS_META: Record<VerificationStatus, VerificationStatusMeta> = {
  verified_match: {
    label: "Verified match",
    definition:
      "A strong identity match was found and the submitted fields are compatible. This says the record exists, not that the work supports any claim.",
    tone: "verified",
    icon: BadgeCheck,
  },
  metadata_mismatch: {
    label: "Metadata mismatch",
    definition:
      "A likely record was identified, but one or more submitted fields materially disagree with it.",
    tone: "mismatch",
    icon: TriangleAlert,
  },
  incomplete: {
    label: "Incomplete",
    definition:
      "A strong identity match was found, but required citation fields are missing from the submission.",
    tone: "incomplete",
    icon: CircleDashed,
  },
  unresolved: {
    label: "Unresolved",
    definition:
      "No reliable identity match was established from the sources that were checked. This is not evidence that the work does not exist.",
    tone: "unresolved",
    icon: CircleHelp,
  },
  conflicting_records: {
    label: "Conflicting records",
    definition:
      "Credible records cannot be reconciled without review. Inspect the candidates before deciding.",
    tone: "conflict",
    icon: GitCompareArrows,
  },
};

export const STATUS_TONE_CLASSES: Record<Tone, string> = {
  verified: "border-verified-line bg-verified-bg text-verified-fg",
  mismatch: "border-mismatch-line bg-mismatch-bg text-mismatch-fg",
  incomplete: "border-incomplete-line bg-incomplete-bg text-incomplete-fg",
  unresolved: "border-unresolved-line bg-unresolved-bg text-unresolved-fg",
  conflict: "border-conflict-line bg-conflict-bg text-conflict-fg",
};

export const STATUS_DOT_CLASSES: Record<Tone, string> = {
  verified: "bg-verified-fg",
  mismatch: "bg-mismatch-fg",
  incomplete: "bg-incomplete-fg",
  unresolved: "bg-unresolved-fg",
  conflict: "bg-conflict-fg",
};

export const RESOLUTION_REASON_LABELS: Record<ResolutionReason, string> = {
  strong_identity_match: "Strong identity match",
  no_candidate_match: "No candidate matched",
  insufficient_provider_coverage: "Insufficient provider coverage",
  ambiguous_candidates: "Ambiguous candidates",
  insufficient_input: "Insufficient input",
  source_conflict: "Source conflict",
};

export const MATCH_STRENGTH_META: Record<
  MatchStrength,
  { label: string; description: string }
> = {
  high: {
    label: "High",
    description: "Several mutually supporting identity fields, or a resolving identifier.",
  },
  moderate: {
    label: "Moderate",
    description: "Supportive evidence with one important field unavailable or variable.",
  },
  low: {
    label: "Low",
    description: "A possible search result, not enough to establish identity.",
  },
  insufficient_evidence: {
    label: "Insufficient evidence",
    description: "The available records do not support an identity decision.",
  },
};

export const INPUT_MODE_META: Record<InputMode, { label: string; hint: string }> = {
  auto: {
    label: "Auto-detect",
    hint: "Let CiteGuard segment and detect identifiers in the pasted text.",
  },
  raw_list: {
    label: "Raw bibliography",
    hint: "A bibliography with one or more references. Segmentation is best effort.",
  },
  doi: {
    label: "DOI",
    hint: "A single DOI. The backend resolves it before broader retrieval.",
  },
  title: {
    label: "Title",
    hint: "A single title. Identity evidence will come from title and author searches.",
  },
  bibtex: {
    label: "BibTeX",
    hint: "One or more BibTeX entries.",
  },
};

export const PROVIDER_META: Record<
  ProviderName,
  { label: string; description: string; optional: boolean }
> = {
  crossref: {
    label: "Crossref",
    description: "DOI registration metadata.",
    optional: false,
  },
  openalex: {
    label: "OpenAlex",
    description: "Open scholarly record graph.",
    optional: false,
  },
  arxiv: {
    label: "arXiv",
    description: "Preprint records and versions.",
    optional: true,
  },
  semantic_scholar: {
    label: "Semantic Scholar",
    description: "Optional scholarly index.",
    optional: true,
  },
};

export const PROVIDER_ORDER: ProviderName[] = [
  "crossref",
  "openalex",
  "arxiv",
  "semantic_scholar",
];

export const PROVIDER_TRACE_META: Record<
  ProviderTraceStatus,
  { label: string; description: string; tone: Tone | "neutral" | "critical" }
> = {
  ok: {
    label: "Queried",
    description: "The provider responded successfully.",
    tone: "verified",
  },
  no_match: {
    label: "No match",
    description:
      "The provider was queried successfully and returned no candidate. This is not a timeout or an error.",
    tone: "unresolved",
  },
  rate_limited: {
    label: "Rate limited",
    description: "The provider refused requests because its rate limit was reached.",
    tone: "mismatch",
  },
  timeout: {
    label: "Timed out",
    description: "The provider did not respond within the configured timeout.",
    tone: "mismatch",
  },
  auth_error: {
    label: "Auth error",
    description: "The provider rejected the backend credentials or key.",
    tone: "critical",
  },
  error: {
    label: "Error",
    description: "The provider returned an unexpected error.",
    tone: "critical",
  },
  skipped: {
    label: "Skipped",
    description:
      "The provider was not queried, for example because an identifier already resolved the work.",
    tone: "neutral",
  },
};

export const TRACE_TONE_CLASSES: Record<
  ProviderTraceStatus,
  { badge: string; icon: LucideIcon }
> = {
  ok: { badge: "border-verified-line bg-verified-bg text-verified-fg", icon: BadgeCheck },
  no_match: {
    badge: "border-unresolved-line bg-unresolved-bg text-unresolved-fg",
    icon: CircleHelp,
  },
  rate_limited: {
    badge: "border-mismatch-line bg-mismatch-bg text-mismatch-fg",
    icon: TriangleAlert,
  },
  timeout: {
    badge: "border-mismatch-line bg-mismatch-bg text-mismatch-fg",
    icon: CircleDashed,
  },
  auth_error: {
    badge: "border-retraction-line bg-retraction-bg text-retraction-fg",
    icon: TriangleAlert,
  },
  error: {
    badge: "border-retraction-line bg-retraction-bg text-retraction-fg",
    icon: TriangleAlert,
  },
  skipped: {
    badge: "border-line bg-canvas text-ink-muted",
    icon: CircleHelp,
  },
};

export const FIELD_MATCH_STATE_META: Record<
  FieldMatchState,
  { label: string; tone: Tone | "neutral"; description: string }
> = {
  match: {
    label: "Match",
    tone: "verified",
    description: "The values are compatible.",
  },
  partial: {
    label: "Partial",
    tone: "mismatch",
    description: "Harmless formatting, abbreviation or small version variation.",
  },
  mismatch: {
    label: "Mismatch",
    tone: "conflict",
    description: "The values materially contradict each other.",
  },
  missing_in_input: {
    label: "Missing in citation",
    tone: "neutral",
    description: "The submitted citation omits this field.",
  },
  missing_in_source: {
    label: "Not in source",
    tone: "neutral",
    description: "The provider record does not expose this field.",
  },
  not_comparable: {
    label: "Not comparable",
    tone: "neutral",
    description: "The data cannot be meaningfully compared.",
  },
};

export const FIELD_LABELS: Record<string, string> = {
  title: "Title",
  authors: "Authors",
  year: "Year",
  venue: "Venue",
  doi: "DOI",
  arxiv_id: "arXiv ID",
};

export type FlagSeverity = "critical" | "warning" | "info" | "neutral";

export interface IntegrityFlagMeta {
  label: string;
  shortLabel: string;
  description: string;
  severity: FlagSeverity;
}

export const INTEGRITY_FLAG_META: Record<IntegrityFlag, IntegrityFlagMeta> = {
  retraction_notice: {
    label: "Retraction notice",
    shortLabel: "Retraction",
    description:
      "A retraction notice is associated with the matching record. This is separate from the identity status.",
    severity: "critical",
  },
  expression_of_concern: {
    label: "Expression of concern",
    shortLabel: "Concern",
    description:
      "The publisher has issued an expression of concern for the matching record.",
    severity: "warning",
  },
  correction_notice: {
    label: "Correction notice",
    shortLabel: "Correction",
    description: "A correction or erratum is associated with the matching record.",
    severity: "warning",
  },
  doi_mismatch: {
    label: "DOI points to a different work",
    shortLabel: "DOI mismatch",
    description:
      "The submitted DOI resolved to a record that does not match the title and author identity.",
    severity: "warning",
  },
  doi_not_resolved: {
    label: "DOI did not resolve",
    shortLabel: "DOI unresolved",
    description:
      "The submitted DOI did not resolve in the provider that was checked. This is not proof that the work does not exist.",
    severity: "warning",
  },
  author_mismatch: {
    label: "Author mismatch",
    shortLabel: "Authors",
    description: "The submitted authors materially disagree with the retrieved record.",
    severity: "warning",
  },
  year_mismatch: {
    label: "Year mismatch",
    shortLabel: "Year",
    description: "The submitted year materially disagrees with the retrieved record.",
    severity: "warning",
  },
  venue_mismatch: {
    label: "Venue mismatch",
    shortLabel: "Venue",
    description: "The submitted venue materially disagrees with the retrieved record.",
    severity: "warning",
  },
  title_mismatch: {
    label: "Title mismatch",
    shortLabel: "Title",
    description: "The submitted title materially disagrees with the retrieved record.",
    severity: "warning",
  },
  preprint_only: {
    label: "Preprint only",
    shortLabel: "Preprint",
    description:
      "Only a preprint record was found. A peer-reviewed version may or may not exist.",
    severity: "info",
  },
  preprint_vs_published: {
    label: "Preprint and published versions differ",
    shortLabel: "Version",
    description:
      "A preprint and a published version are both present. Compare versions before citing.",
    severity: "info",
  },
  missing_doi: {
    label: "DOI missing from citation",
    shortLabel: "Missing DOI",
    description: "The citation omits a DOI that the retrieved record exposes.",
    severity: "neutral",
  },
  missing_year: {
    label: "Year missing from citation",
    shortLabel: "Missing year",
    description: "The citation omits a publication year.",
    severity: "neutral",
  },
  missing_venue: {
    label: "Venue missing from citation",
    shortLabel: "Missing venue",
    description: "The citation omits a venue or container title.",
    severity: "neutral",
  },
  potential_duplicate: {
    label: "Potential duplicate reference",
    shortLabel: "Duplicate",
    description:
      "Another reference in the same run appears to resolve to the same work.",
    severity: "neutral",
  },
};

const FLAG_SEVERITY_ORDER: Record<FlagSeverity, number> = {
  critical: 0,
  warning: 1,
  info: 2,
  neutral: 3,
};

export function sortFlagsBySeverity(flags: IntegrityFlag[]): IntegrityFlag[] {
  return [...flags].sort(
    (a, b) =>
      FLAG_SEVERITY_ORDER[INTEGRITY_FLAG_META[a].severity] -
      FLAG_SEVERITY_ORDER[INTEGRITY_FLAG_META[b].severity],
  );
}

export function primaryFlag(flags: IntegrityFlag[]): IntegrityFlag | null {
  return sortFlagsBySeverity(flags)[0] ?? null;
}

export const RUN_STATUS_META: Record<
  "completed" | "partial" | "failed",
  { label: string; tone: Tone | "critical"; description: string }
> = {
  completed: {
    label: "Completed",
    tone: "verified",
    description: "The run completed with the providers that were queried.",
  },
  partial: {
    label: "Partial coverage",
    tone: "mismatch",
    description:
      "At least one provider failed, but the run produced results from the sources that were available.",
  },
  failed: {
    label: "Failed",
    tone: "critical",
    description: "No meaningful verification result could be created for this run.",
  },
};

export const VERSION_LABELS: Record<string, string> = {
  v1_naive: "V1 · Naive zero-shot",
  v2_structured: "V2 · Structured role",
  v3_evidence_grounded: "V3 · Evidence-grounded",
};

export function isCriticalFlag(flag: IntegrityFlag): boolean {
  return INTEGRITY_FLAG_META[flag].severity === "critical";
}
