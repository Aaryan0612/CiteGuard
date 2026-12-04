import type { ReactNode } from "react";
import { AlertCircle, CircleAlert, Info, ShieldAlert, TriangleAlert } from "lucide-react";
import { cn } from "@/lib/utils";

type AlertTone = "info" | "success" | "warning" | "critical" | "neutral";

const TONE_CLASSES: Record<AlertTone, string> = {
  info: "border-accent-line bg-accent-soft text-ink",
  success: "border-verified-line bg-verified-bg text-ink",
  warning: "border-mismatch-line bg-mismatch-bg text-ink",
  critical: "border-retraction-line bg-retraction-bg text-ink",
  neutral: "border-line bg-canvas text-ink",
};

const TONE_ICON_CLASSES: Record<AlertTone, string> = {
  info: "text-accent",
  success: "text-verified-fg",
  warning: "text-mismatch-fg",
  critical: "text-retraction-fg",
  neutral: "text-ink-muted",
};

const ICONS = {
  info: Info,
  success: Info,
  warning: TriangleAlert,
  critical: ShieldAlert,
  neutral: CircleAlert,
} as const;

interface InlineAlertProps {
  tone?: AlertTone;
  title: string;
  children?: ReactNode;
  icon?: ReactNode;
  actions?: ReactNode;
  className?: string;
}

export function InlineAlert({
  tone = "info",
  title,
  children,
  icon,
  actions,
  className,
}: InlineAlertProps) {
  const Icon = ICONS[tone];
  return (
    <div className={cn("rounded-lg border px-4 py-3.5", TONE_CLASSES[tone], className)}>
      <div className="flex gap-3">
        <span className={cn("mt-0.5 shrink-0", TONE_ICON_CLASSES[tone])} aria-hidden="true">
          {icon ?? <Icon className="size-4" />}
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-ink">{title}</p>
          {children ? (
            <div className="mt-1 text-xs leading-relaxed text-ink-secondary">{children}</div>
          ) : null}
          {actions ? <div className="mt-3 flex flex-wrap items-center gap-2">{actions}</div> : null}
        </div>
      </div>
    </div>
  );
}

export function ErrorAlert({
  title,
  message,
  code,
  details,
  actions,
  className,
}: {
  title: string;
  message: string;
  code?: string;
  details?: Record<string, unknown>;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <div
      role="alert"
      className={cn(
        "rounded-lg border border-retraction-line bg-retraction-bg px-4 py-3.5",
        className,
      )}
    >
      <div className="flex gap-3">
        <AlertCircle className="mt-0.5 size-4 shrink-0 text-retraction-fg" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-ink">{title}</p>
          <p className="mt-1 text-xs leading-relaxed text-ink-secondary">{message}</p>
          {code ? (
            <p className="mt-2 font-mono text-2xs text-ink-muted">Code: {code}</p>
          ) : null}
          {actions ? <div className="mt-3 flex flex-wrap items-center gap-2">{actions}</div> : null}
          {details && Object.keys(details).length > 0 ? (
            <details className="mt-3 text-xs text-ink-secondary">
              <summary className="cursor-pointer font-medium text-ink">Technical details</summary>
              <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words rounded-md border border-line bg-surface p-3 font-mono text-2xs text-ink-secondary">
                {JSON.stringify(details, null, 2)}
              </pre>
            </details>
          ) : null}
        </div>
      </div>
    </div>
  );
}
