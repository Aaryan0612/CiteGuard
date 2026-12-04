import { Badge } from "@/components/ui/badge";
import { TraceStatusBadge } from "@/components/status-badges";
import { InlineAlert } from "@/components/alerts";
import { formatDuration } from "@/lib/format";
import { PROVIDER_META } from "@/lib/status";
import type { ProviderTrace } from "@/types/api";

export function ProviderTraces({ traces }: { traces: ProviderTrace[] }) {
  if (traces.length === 0) {
    return (
      <InlineAlert tone="neutral" title="No provider traces were stored">
        The backend did not return a trace for this reference. Provider coverage cannot be
        reconstructed from the frontend.
      </InlineAlert>
    );
  }

  return (
    <div>
      <ul className="space-y-2">
        {traces.map((trace, index) => (
          <li
            key={`${trace.provider}-${index}`}
            className="rounded-lg border border-line bg-surface px-4 py-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-ink">
                  {PROVIDER_META[trace.provider].label}
                </span>
                <TraceStatusBadge status={trace.status} />
                {trace.cached ? <Badge tone="neutral">Cached response</Badge> : null}
              </div>
              <span className="text-2xs tabular-nums text-ink-muted">
                {formatDuration(trace.latency_ms)}
              </span>
            </div>

            <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1.5 text-2xs sm:grid-cols-3">
              <div>
                <dt className="text-ink-muted">HTTP status</dt>
                <dd className="mt-0.5 tabular-nums text-ink">
                  {trace.http_status ?? "Not available"}
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Records retrieved</dt>
                <dd className="mt-0.5 tabular-nums text-ink">{trace.retrieved_count}</dd>
              </div>
              <div>
                <dt className="text-ink-muted">Cache</dt>
                <dd className="mt-0.5 text-ink">{trace.cached ? "Cache hit" : "Live request"}</dd>
              </div>
              <div className="col-span-2 sm:col-span-3">
                <dt className="text-ink-muted">Query</dt>
                <dd className="mt-0.5 break-words font-mono text-2xs text-ink-secondary">
                  {trace.query_summary || "No query summary supplied"}
                </dd>
              </div>
            </dl>

            {trace.status === "no_match" ? (
              <p className="mt-2 border-t border-line pt-2 text-2xs leading-relaxed text-ink-muted">
                No match means this provider responded successfully and returned no candidate. It is
                not a timeout, an error, or proof that the work does not exist.
              </p>
            ) : null}

            {trace.error_message ? (
              <p className="mt-2 rounded-md border border-retraction-line bg-retraction-bg px-2.5 py-2 text-2xs leading-relaxed text-retraction-fg">
                {trace.error_message}
              </p>
            ) : null}
          </li>
        ))}
      </ul>
      <p className="mt-2 text-2xs leading-relaxed text-ink-muted">
        Provider traces describe what happened during this run. They are not a live availability
        check for future runs.
      </p>
    </div>
  );
}
