import { Link } from "react-router-dom";
import { useState } from "react";
import { CheckCircle2, CircleAlert, Clock3, Copy, RefreshCw, ServerCrash } from "lucide-react";
import { API_BASE_URL } from "@/lib/api";
import { copyText } from "@/lib/clipboard";
import { cn } from "@/lib/utils";
import { PROVIDER_META } from "@/lib/status";
import { backendStateFromHealth, useHealth } from "@/lib/queries";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

const STATE_META = {
  online: {
    label: "Backend online",
    short: "Online",
    dot: "bg-verified-fg",
    text: "text-verified-fg",
  },
  degraded: {
    label: "Backend degraded",
    short: "Degraded",
    dot: "bg-mismatch-fg",
    text: "text-mismatch-fg",
  },
  offline: {
    label: "Backend offline",
    short: "Offline",
    dot: "bg-retraction-fg",
    text: "text-retraction-fg",
  },
  checking: {
    label: "Checking backend",
    short: "Checking",
    dot: "bg-ink-faint",
    text: "text-ink-muted",
  },
} as const;

export function HealthIndicator({ variant = "desktop" }: { variant?: "desktop" | "mobile" }) {
  const health = useHealth();
  const state = backendStateFromHealth(health);
  const meta = STATE_META[state];
  const [copied, setCopied] = useState(false);

  async function copyApiUrl() {
    try {
      await copyText(API_BASE_URL);
      setCopied(true);
      toast.success("API URL copied");
      globalThis.setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Could not copy the API URL");
    }
  }

  const providers = health.data?.providers ?? [];

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          type="button"
          className={cn(
            "inline-flex h-9 items-center gap-2 rounded-md border border-transparent px-2 text-xs font-medium transition-colors hover:border-line hover:bg-canvas focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
            variant === "mobile" && "h-11 w-full justify-start border-line bg-surface px-3",
          )}
          aria-label={`${meta.label}. Open backend status details.`}
        >
          <span className={cn("size-2 shrink-0 rounded-full", meta.dot)} aria-hidden="true" />
          <span className={variant === "mobile" ? "text-ink" : "hidden text-ink-secondary sm:inline"}>
            {variant === "mobile" ? meta.label : meta.short}
          </span>
          {variant === "mobile" ? null : (
            <span className="sr-only sm:hidden">{meta.short}</span>
          )}
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-[min(22rem,calc(100vw-2rem))]">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold text-ink">Backend status</p>
            <p className={cn("mt-1 inline-flex items-center gap-1.5 text-xs font-medium", meta.text)}>
              {state === "online" ? (
                <CheckCircle2 className="size-3.5" aria-hidden="true" />
              ) : state === "checking" ? (
                <Clock3 className="size-3.5" aria-hidden="true" />
              ) : state === "degraded" ? (
                <CircleAlert className="size-3.5" aria-hidden="true" />
              ) : (
                <ServerCrash className="size-3.5" aria-hidden="true" />
              )}
              {meta.label}
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={() => health.refetch()}
            aria-label="Retry backend health check"
            disabled={health.isFetching}
          >
            <RefreshCw className={cn("size-4", health.isFetching && "animate-spin")} aria-hidden="true" />
          </Button>
        </div>

        <dl className="mt-4 space-y-2 border-t border-line pt-3 text-xs">
          <div className="flex items-center justify-between gap-3">
            <dt className="text-ink-muted">Database</dt>
            <dd className="font-medium text-ink">
              {health.data ? (health.data.database === "connected" ? "Connected" : "Error") : "Unknown"}
            </dd>
          </div>
          <div className="flex items-center justify-between gap-3">
            <dt className="text-ink-muted">Gemini extraction</dt>
            <dd className="font-medium text-ink">
              {health.data
                ? health.data.llm_available
                  ? "Configured"
                  : "Not configured"
                : "Unknown"}
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3">
            <dt className="text-ink-muted">API endpoint</dt>
            <dd className="min-w-0 text-right">
              <span className="mono-id">{API_BASE_URL}</span>
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="ml-1 inline-flex align-middle"
                onClick={copyApiUrl}
                aria-label="Copy API URL"
              >
                {copied ? (
                  <CheckCircle2 className="size-3.5" aria-hidden="true" />
                ) : (
                  <Copy className="size-3.5" aria-hidden="true" />
                )}
              </Button>
            </dd>
          </div>
        </dl>

        <div className="mt-4 border-t border-line pt-3">
          <p className="text-2xs font-semibold text-ink">Provider configuration</p>
          <p className="mt-0.5 text-2xs leading-relaxed text-ink-muted">
            This reports configuration, not a live availability check. A provider can still time out
            or rate limit during a run.
          </p>
          {providers.length > 0 ? (
            <ul className="mt-2 space-y-1.5">
              {providers.map((provider) => (
                <li key={provider.provider} className="flex items-center justify-between gap-3 text-xs">
                  <span className="text-ink">{PROVIDER_META[provider.provider].label}</span>
                  <span className="text-2xs text-ink-muted">
                    {provider.enabled ? (provider.configured ? "Enabled, configured" : "Enabled, unconfigured") : "Disabled"}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-2xs text-ink-muted">
              {health.isError
                ? "Provider configuration is unavailable while the backend is offline."
                : "No provider configuration was returned."}
            </p>
          )}
        </div>

        <div className="mt-4 flex items-center justify-between gap-2 border-t border-line pt-3">
          <Link
            to="/about"
            className="text-xs font-medium text-accent underline-offset-4 hover:underline"
          >
            System details
          </Link>
          <span className="text-2xs text-ink-muted">Polled every 30 seconds</span>
        </div>
      </PopoverContent>
    </Popover>
  );
}
