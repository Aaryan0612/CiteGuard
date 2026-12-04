import { Link } from "react-router-dom";
import { RefreshCw } from "lucide-react";
import { API_BASE_URL } from "@/lib/api";
import { backendStateFromHealth, useHealth } from "@/lib/queries";
import { InlineAlert } from "@/components/alerts";
import { Button } from "@/components/ui/button";

export function BackendBanner() {
  const health = useHealth();
  const state = backendStateFromHealth(health);

  if (state === "checking" || state === "online") return null;

  if (state === "offline") {
    return (
      <div className="border-b border-retraction-line bg-retraction-bg">
        <div className="mx-auto flex w-full max-w-content flex-col gap-3 px-5 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-10">
          <div className="flex gap-3">
            <span className="mt-0.5 size-2 shrink-0 rounded-full bg-retraction-fg" aria-hidden="true" />
            <p className="text-xs leading-relaxed text-ink">
              <span className="font-semibold">The CiteGuard API is not reachable.</span>{" "}
              Health, samples, runs and verification all require the backend at{" "}
              <span className="break-all font-mono text-2xs">{API_BASE_URL}</span>. Start it, then
              retry. Your unsent text stays in this tab.
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-2 pl-5 sm:pl-0">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => health.refetch()}
              disabled={health.isFetching}
            >
              <RefreshCw className={health.isFetching ? "animate-spin" : undefined} aria-hidden="true" />
              Retry connection
            </Button>
            <Link
              to="/about"
              className="text-xs font-medium text-ink underline underline-offset-4 hover:text-accent"
            >
              Setup
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="border-b border-mismatch-line bg-mismatch-bg">
      <div className="mx-auto w-full max-w-content px-5 py-2.5 sm:px-6 lg:px-10">
        <InlineAlert
          tone="warning"
          title="The backend reports degraded service"
          className="border-0 bg-transparent px-0 py-0"
        >
          {health.data?.database === "error"
            ? "The database is not connected, so saved runs may be unavailable. "
            : "Some core services are not fully available. "}
          Verification may still work; check system details before relying on results.
        </InlineAlert>
      </div>
    </div>
  );
}
