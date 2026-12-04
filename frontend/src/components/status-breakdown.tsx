import { VERIFICATION_STATUS_META, VERIFICATION_STATUS_ORDER } from "@/lib/status";
import { cn } from "@/lib/utils";
import type { RunSummaryStats, VerificationStatus } from "@/types/api";

interface StatusBreakdownProps {
  stats: RunSummaryStats;
  className?: string;
  compact?: boolean;
}

/**
 * Text-first breakdown. Colour is a secondary cue; every count is readable
 * without seeing colour.
 */
export function StatusBreakdown({ stats, className, compact = false }: StatusBreakdownProps) {
  if (stats.total === 0) {
    return <span className="text-xs text-ink-muted">No references</span>;
  }

  const rows = VERIFICATION_STATUS_ORDER.map((status) => ({
    status,
    count: stats[status],
  })).filter((row) => row.count > 0);

  const summary = rows
    .map((row) => `${row.count} ${VERIFICATION_STATUS_META[row.status].label.toLowerCase()}`)
    .join(", ");

  return (
    <div className={cn("flex min-w-0 flex-col gap-1.5", className)}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1" aria-label={`Status breakdown: ${summary}`}>
        {rows.map((row) => (
          <span
            key={row.status}
            className={cn(
              "inline-flex items-center gap-1.5 whitespace-nowrap text-2xs tabular-nums text-ink-secondary",
              !compact && "text-xs",
            )}
          >
            <span
              aria-hidden="true"
              className={cn(
                "size-1.5 rounded-full",
                row.status === "verified_match" && "bg-verified-fg",
                row.status === "metadata_mismatch" && "bg-mismatch-fg",
                row.status === "incomplete" && "bg-incomplete-fg",
                row.status === "unresolved" && "bg-unresolved-fg",
                row.status === "conflicting_records" && "bg-conflict-fg",
              )}
            />
            <span className="sr-only">{VERIFICATION_STATUS_META[row.status].label}: </span>
            <span className="font-medium text-ink">{row.count}</span>
            {compact ? null : (
              <span className="text-ink-muted">
                {VERIFICATION_STATUS_META[row.status].label.toLowerCase()}
              </span>
            )}
          </span>
        ))}
        {stats.retraction_alerts > 0 ? (
          <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-2xs tabular-nums text-retraction-fg">
            <span aria-hidden="true" className="size-1.5 rounded-full bg-retraction-fg" />
            <span className="font-medium">{stats.retraction_alerts}</span>
            <span>retraction {stats.retraction_alerts === 1 ? "alert" : "alerts"}</span>
          </span>
        ) : null}
      </div>
      {compact ? null : (
        <span className="truncate text-2xs text-ink-muted">{stats.total} references audited</span>
      )}
    </div>
  );
}

export function statusCount(stats: RunSummaryStats, status: VerificationStatus): number {
  return stats[status];
}
