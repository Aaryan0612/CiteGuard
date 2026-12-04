import { cn } from "@/lib/utils";

export interface LedgerStat {
  label: string;
  value: number | string;
  hint?: string;
  tone?: "default" | "critical" | "muted";
}

interface StatLedgerProps {
  stats: LedgerStat[];
  className?: string;
  label?: string;
}

/**
 * A ledger strip, not a row of decorative cards. Values are separated by
 * hairlines and each one carries its own definition.
 */
export function StatLedger({ stats, className, label = "Audit summary" }: StatLedgerProps) {
  return (
    <div
      role="group"
      aria-label={label}
      className={cn(
        "grid gap-px overflow-hidden rounded-xl border border-line bg-line",
        "grid-cols-2 sm:grid-cols-3 lg:grid-cols-5",
        className,
      )}
    >
      {stats.map((stat) => (
        <div key={stat.label} className="flex min-w-0 flex-col gap-1 bg-surface px-4 py-4 sm:px-5 sm:py-5">
          <span className="text-2xs font-medium text-ink-muted">{stat.label}</span>
          <span
            className={cn(
              "table-numeric text-2xl font-semibold tracking-[-0.02em] text-ink sm:text-3xl",
              stat.tone === "critical" && "text-retraction-fg",
              stat.tone === "muted" && "text-ink-secondary",
            )}
          >
            {stat.value}
          </span>
          {stat.hint ? (
            <span className="text-2xs leading-snug text-ink-muted">{stat.hint}</span>
          ) : null}
        </div>
      ))}
    </div>
  );
}
