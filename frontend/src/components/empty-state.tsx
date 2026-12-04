import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface EmptyStateProps {
  icon?: ReactNode;
  title: string;
  description: ReactNode;
  actions?: ReactNode;
  className?: string;
  compact?: boolean;
}

export function EmptyState({
  icon,
  title,
  description,
  actions,
  className,
  compact = false,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "rounded-xl border border-dashed border-line-strong bg-surface",
        compact ? "px-5 py-6" : "px-6 py-9 sm:px-8 sm:py-11",
        className,
      )}
    >
      <div className={cn("flex flex-col gap-4", !compact && "sm:flex-row sm:items-start sm:gap-6")}>
        {icon ? (
          <div className="flex size-10 shrink-0 items-center justify-center rounded-lg border border-line bg-canvas text-ink-secondary">
            {icon}
          </div>
        ) : null}
        <div className="min-w-0">
          <h2 className="font-serif text-xl font-medium tracking-[-0.01em] text-ink">{title}</h2>
          <div className="mt-2 max-w-prose text-sm leading-relaxed text-ink-secondary">
            {description}
          </div>
          {actions ? <div className="mt-5 flex flex-wrap items-center gap-2.5">{actions}</div> : null}
        </div>
      </div>
    </div>
  );
}
