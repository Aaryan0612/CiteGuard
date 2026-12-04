import { Info, TriangleAlert, Minus, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import {
  FIELD_MATCH_STATE_META,
  INTEGRITY_FLAG_META,
  MATCH_STRENGTH_META,
  PROVIDER_TRACE_META,
  RESOLUTION_REASON_LABELS,
  RUN_STATUS_META,
  STATUS_TONE_CLASSES,
  TRACE_TONE_CLASSES,
  VERIFICATION_STATUS_META,
  type FlagSeverity,
} from "@/lib/status";
import type {
  FieldMatchState,
  IntegrityFlag,
  MatchStrength,
  ProviderTraceStatus,
  ResolutionReason,
  RunSummary,
  VerificationStatus,
} from "@/types/api";

export function StatusBadge({
  status,
  className,
}: {
  status: VerificationStatus;
  className?: string;
}) {
  const meta = VERIFICATION_STATUS_META[status];
  const Icon = meta.icon;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-2 py-0.5 text-2xs font-medium",
        STATUS_TONE_CLASSES[meta.tone],
        className,
      )}
    >
      <Icon className="size-3.5 shrink-0" aria-hidden="true" />
      {meta.label}
    </span>
  );
}

export function MatchStrengthValue({
  strength,
  className,
}: {
  strength: MatchStrength;
  className?: string;
}) {
  const meta = MATCH_STRENGTH_META[strength];
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          className={cn(
            "inline-flex cursor-help items-center gap-1 text-xs text-ink-secondary underline decoration-line decoration-dotted underline-offset-4",
            className,
          )}
        >
          {meta.label}
        </span>
      </TooltipTrigger>
      <TooltipContent>{meta.description}</TooltipContent>
    </Tooltip>
  );
}

export function ResolutionReasonValue({ reason }: { reason: ResolutionReason }) {
  return <span className="text-xs text-ink-secondary">{RESOLUTION_REASON_LABELS[reason]}</span>;
}

const FLAG_TONE: Record<FlagSeverity, "retraction" | "mismatch" | "incomplete" | "neutral"> = {
  critical: "retraction",
  warning: "mismatch",
  info: "incomplete",
  neutral: "neutral",
};

function FlagIcon({ severity }: { severity: FlagSeverity }) {
  if (severity === "critical") return <ShieldAlert className="size-3.5" aria-hidden="true" />;
  if (severity === "warning") return <TriangleAlert className="size-3.5" aria-hidden="true" />;
  if (severity === "info") return <Info className="size-3.5" aria-hidden="true" />;
  return <Minus className="size-3.5" aria-hidden="true" />;
}

export function FlagChip({ flag, className }: { flag: IntegrityFlag; className?: string }) {
  const meta = INTEGRITY_FLAG_META[flag];
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Badge
          tone={FLAG_TONE[meta.severity]}
          className={cn("cursor-help whitespace-nowrap", className)}
        >
          <FlagIcon severity={meta.severity} />
          {meta.label}
        </Badge>
      </TooltipTrigger>
      <TooltipContent>{meta.description}</TooltipContent>
    </Tooltip>
  );
}

export function FieldStateBadge({ state }: { state: FieldMatchState }) {
  const meta = FIELD_MATCH_STATE_META[state];
  const tone =
    meta.tone === "verified"
      ? "verified"
      : meta.tone === "mismatch"
        ? "mismatch"
        : meta.tone === "conflict"
          ? "conflict"
          : "neutral";
  return (
    <Badge tone={tone} className="whitespace-nowrap">
      {meta.label}
    </Badge>
  );
}

export function TraceStatusBadge({ status }: { status: ProviderTraceStatus }) {
  const meta = PROVIDER_TRACE_META[status];
  const { badge, icon: Icon } = TRACE_TONE_CLASSES[status];
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          className={cn(
            "inline-flex cursor-help items-center gap-1.5 whitespace-nowrap rounded-sm border px-2 py-0.5 text-2xs font-medium",
            badge,
          )}
        >
          <Icon className="size-3.5" aria-hidden="true" />
          {meta.label}
        </span>
      </TooltipTrigger>
      <TooltipContent>{meta.description}</TooltipContent>
    </Tooltip>
  );
}

export function RunStatusBadge({ runStatus }: { runStatus: RunSummary["run_status"] }) {
  const meta = RUN_STATUS_META[runStatus];
  const tone =
    meta.tone === "verified" ? "verified" : meta.tone === "mismatch" ? "mismatch" : "retraction";
  const Icon = meta.tone === "verified" ? Info : TriangleAlert;
  return (
    <Badge tone={tone}>
      <Icon className="size-3.5" aria-hidden="true" />
      {meta.label}
    </Badge>
  );
}
