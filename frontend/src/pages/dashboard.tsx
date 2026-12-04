import { Link } from "react-router-dom";
import { ArrowUpRight, Database, FilePlus2, Library, ShieldAlert } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { PageHeader } from "@/components/page-header";
import { StatLedger } from "@/components/stat-ledger";
import { InlineAlert } from "@/components/alerts";
import { EmptyState } from "@/components/empty-state";
import { RequestError } from "@/components/request-error";
import { StatusBreakdown } from "@/components/status-breakdown";
import { ProviderCoverage } from "@/components/provider-coverage";
import { ProviderCoverageSkeleton } from "@/components/runs/run-skeletons";
import { RunStatusBadge } from "@/components/status-badges";
import { Skeleton } from "@/components/ui/skeleton";
import { useRuns } from "@/lib/queries";
import { formatDateTime, formatCount, formatDuration, pluralize } from "@/lib/format";
import { VERIFICATION_STATUS_META, VERIFICATION_STATUS_ORDER } from "@/lib/status";
import { cn } from "@/lib/utils";
import type { RunSummary } from "@/types/api";

export function DashboardPage() {
  const runsQuery = useRuns(8, 0);
  const dashboard = runsQuery.data?.dashboard;
  const runs = runsQuery.data?.runs ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Reference verification, with the evidence attached."
        description={
          <>
            Audit citations against scholarly provider records before you submit them. Every audit
            keeps its provider traces, field comparisons and source links so a result can be
            inspected instead of trusted.
          </>
        }
        actions={
          <Link to="/verify" className={cn(buttonVariants({ size: "default" }))}>
            <FilePlus2 aria-hidden="true" />
            New verification
          </Link>
        }
      />

      {runsQuery.isPending ? (
        <DashboardSkeleton />
      ) : runsQuery.isError ? (
        <div className="space-y-4">
          <RequestError error={runsQuery.error} onRetry={() => runsQuery.refetch()} />
          <EmptyState
            icon={<Database className="size-5" aria-hidden="true" />}
            title="Dashboard data comes from the backend"
            description="CiteGuard does not ship seeded counts or placeholder runs. Once the API is reachable, this page will show only audits that were actually stored."
            actions={
              <Link to="/about" className={cn(buttonVariants({ variant: "secondary", size: "default" }))}>
                View setup and system details
              </Link>
            }
          />
        </div>
      ) : dashboard ? (
        <>
          <StatLedger
            label="Stored audit summary"
            stats={[
              {
                label: "References audited",
                value: formatCount(dashboard.total_references),
                hint: `Across ${formatCount(dashboard.total_runs)} ${pluralize(dashboard.total_runs, "audit")}`,
              },
              {
                label: "Verified matches",
                value: formatCount(dashboard.verified_match),
                hint: "Identity established",
              },
              {
                label: "Metadata mismatches",
                value: formatCount(dashboard.metadata_mismatch),
                hint: "Fields disagree",
              },
              {
                label: "Unresolved",
                value: formatCount(dashboard.unresolved),
                hint: "No reliable match",
              },
              {
                label: "Integrity alerts",
                value: formatCount(dashboard.retraction_alerts),
                hint: "Retraction notices",
                tone: dashboard.retraction_alerts > 0 ? "critical" : "muted",
              },
            ]}
          />

          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-2xs text-ink-muted">
            <span>
              <span className="font-medium text-ink-secondary">
                {formatCount(dashboard.incomplete)}
              </span>{" "}
              incomplete
            </span>
            <span aria-hidden="true">/</span>
            <span>
              <span className="font-medium text-ink-secondary">
                {formatCount(dashboard.conflicting_records)}
              </span>{" "}
              conflicting records
            </span>
            <span aria-hidden="true">/</span>
            <span>
              {formatCount(dashboard.total_runs)} stored {pluralize(dashboard.total_runs, "audit")}
            </span>
          </div>

          {dashboard.retraction_alerts > 0 ? (
            <InlineAlert
              tone="critical"
              title={`${formatCount(dashboard.retraction_alerts)} ${pluralize(
                dashboard.retraction_alerts,
                "reference carries",
                "references carry",
              )} a retraction notice`}
              icon={<ShieldAlert className="size-4" />}
              actions={
                <Link
                  to="/history"
                  className={cn(buttonVariants({ variant: "secondary", size: "sm" }))}
                >
                  Review stored audits
                </Link>
              }
            >
              A retraction notice is a publication-integrity signal. It is reported separately from
              whether the reference matches a scholarly record.
            </InlineAlert>
          ) : null}

          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
            <section aria-labelledby="recent-runs-heading" className="min-w-0">
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div>
                  <h2
                    id="recent-runs-heading"
                    className="font-serif text-2xl font-medium tracking-[-0.015em] text-ink"
                  >
                    Recent audits
                  </h2>
                  <p className="mt-1 text-xs text-ink-muted">
                    Latest stored runs. Counts are derived from the backend, never seeded here.
                  </p>
                </div>
                <Link
                  to="/history"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-accent underline-offset-4 hover:underline"
                >
                  View all audits
                  <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </Link>
              </div>

              <div className="mt-4">
                {runs.length === 0 ? (
                  <EmptyState
                    icon={<Library className="size-5" aria-hidden="true" />}
                    title="No audits yet"
                    description="There are no stored runs to show. Start with a pasted bibliography, or load a sample set from the backend to see how a real audit reads."
                    actions={
                      <>
                        <Link to="/verify" className={cn(buttonVariants({ size: "default" }))}>
                          Start your first audit
                        </Link>
                        <Link
                          to="/verify?sample=first"
                          className={cn(
                            buttonVariants({ variant: "secondary", size: "default" }),
                          )}
                        >
                          Load a Case Study 33 sample set
                        </Link>
                      </>
                    }
                  />
                ) : (
                  <RecentRunsTable runs={runs} />
                )}
              </div>
            </section>

            <aside className="min-w-0 lg:sticky lg:top-24 lg:self-start">
              <section
                aria-labelledby="how-decides-heading"
                className="rounded-xl border border-parchment-line bg-parchment px-5 py-5"
              >
                <h2
                  id="how-decides-heading"
                  className="font-serif text-xl font-medium tracking-[-0.01em] text-ink"
                >
                  How CiteGuard decides
                </h2>
                <p className="mt-2 text-xs leading-relaxed text-ink-secondary">
                  The deterministic engine ranks candidates from provider records and compares
                  fields. Retrieval records are the evidence; an LLM never sets the stored status.
                </p>
                <dl className="mt-5 space-y-4">
                  {VERIFICATION_STATUS_ORDER.map((status) => {
                    const meta = VERIFICATION_STATUS_META[status];
                    return (
                      <div key={status}>
                        <dt>
                          <span
                            className={cn(
                              "inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 text-2xs font-medium",
                              status === "verified_match" &&
                                "border-verified-line bg-verified-bg text-verified-fg",
                              status === "metadata_mismatch" &&
                                "border-mismatch-line bg-mismatch-bg text-mismatch-fg",
                              status === "incomplete" &&
                                "border-incomplete-line bg-incomplete-bg text-incomplete-fg",
                              status === "unresolved" &&
                                "border-unresolved-line bg-unresolved-bg text-unresolved-fg",
                              status === "conflicting_records" &&
                                "border-conflict-line bg-conflict-bg text-conflict-fg",
                            )}
                          >
                            {meta.label}
                          </span>
                        </dt>
                        <dd className="mt-1.5 text-2xs leading-relaxed text-ink-secondary">
                          {meta.definition}
                        </dd>
                      </div>
                    );
                  })}
                </dl>
                <Link
                  to="/about#methodology"
                  className="mt-5 inline-flex text-xs font-medium text-accent underline-offset-4 hover:underline"
                >
                  Read the methodology and limits
                </Link>
              </section>
            </aside>
          </div>
        </>
      ) : null}
    </div>
  );
}

function RecentRunsTable({ runs }: { runs: RunSummary[] }) {
  return (
    <>
      <div className="hidden overflow-hidden rounded-xl border border-line bg-surface md:block">
        <table className="w-full border-collapse text-left">
          <caption className="sr-only">Most recent stored audits</caption>
          <thead>
            <tr className="border-b border-line bg-canvas/60">
              <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                Audit
              </th>
              <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                Created
              </th>
              <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                Providers
              </th>
              <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                Status breakdown
              </th>
              <th scope="col" className="px-4 py-2.5 text-right text-2xs font-semibold text-ink-muted">
                <span className="sr-only">Open</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.run_id} className="group border-b border-line last:border-b-0 hover:bg-canvas/60">
                <th scope="row" className="max-w-[26rem] px-4 py-3.5 text-left align-top font-normal">
                  <Link
                    to={`/runs/${encodeURIComponent(run.run_id)}`}
                    className="line-clamp-2 font-medium text-ink underline-offset-4 hover:text-accent hover:underline"
                  >
                    {run.label}
                  </Link>
                  <span className="mt-1 flex flex-wrap items-center gap-2">
                    <RunStatusBadge runStatus={run.run_status} />
                    <span className="mono-id text-2xs text-ink-faint">{run.run_id}</span>
                  </span>
                </th>
                <td className="px-4 py-3.5 align-top text-xs text-ink-secondary">
                  <time dateTime={run.created_at}>{formatDateTime(run.created_at)}</time>
                  <span className="mt-0.5 block text-2xs text-ink-muted">
                    {formatDuration(run.processing_time_ms)}
                  </span>
                </td>
                <td className="px-4 py-3.5 align-top">
                  <ProviderCoverage providers={run.providers_used} />
                </td>
                <td className="px-4 py-3.5 align-top">
                  <StatusBreakdown stats={run.stats} compact />
                </td>
                <td className="px-4 py-3.5 text-right align-top">
                  <Link
                    to={`/runs/${encodeURIComponent(run.run_id)}`}
                    className="inline-flex h-8 items-center gap-1 rounded-md border border-transparent px-2.5 text-xs font-medium text-accent transition-colors hover:border-line hover:bg-surface"
                    aria-label={`Open audit ${run.label}`}
                  >
                    Open
                    <ArrowUpRight className="size-3.5" aria-hidden="true" />
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ul className="space-y-3 md:hidden">
        {runs.map((run) => (
          <li key={run.run_id} className="rounded-xl border border-line bg-surface p-4">
            <div className="flex items-start justify-between gap-3">
              <Link
                to={`/runs/${encodeURIComponent(run.run_id)}`}
                className="font-medium leading-snug text-ink underline-offset-4 hover:text-accent hover:underline"
              >
                {run.label}
              </Link>
              <RunStatusBadge runStatus={run.run_status} />
            </div>
            <p className="mt-2 text-2xs text-ink-muted">
              <time dateTime={run.created_at}>{formatDateTime(run.created_at)}</time> ·{" "}
              {formatDuration(run.processing_time_ms)}
            </p>
            <div className="mt-3">
              <ProviderCoverage providers={run.providers_used} />
            </div>
            <div className="mt-3 border-t border-line pt-3">
              <StatusBreakdown stats={run.stats} />
            </div>
            <Link
              to={`/runs/${encodeURIComponent(run.run_id)}`}
              className="mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-accent"
            >
              Open audit
              <ArrowUpRight className="size-3.5" aria-hidden="true" />
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-8">
      <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-3 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, index) => (
          <div key={index} className="space-y-3 bg-surface px-4 py-4 sm:px-5 sm:py-5">
            <Skeleton className="h-2.5 w-24" />
            <Skeleton className="h-8 w-16" />
            <Skeleton className="h-2.5 w-28" />
          </div>
        ))}
      </div>
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="space-y-4">
          <Skeleton className="h-7 w-40" />
          <div className="overflow-hidden rounded-xl border border-line bg-surface">
            {Array.from({ length: 4 }).map((_, index) => (
              <div key={index} className="flex items-center gap-6 border-b border-line p-4 last:border-b-0">
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-4 w-2/3" />
                  <Skeleton className="h-3 w-1/3" />
                </div>
                <ProviderCoverageSkeleton />
                <Skeleton className="h-4 w-20" />
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4 rounded-xl border border-parchment-line bg-parchment p-5">
          <Skeleton className="h-6 w-44" />
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-5/6" />
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="space-y-2">
              <Skeleton className="h-4 w-32" />
              <Skeleton className="h-3 w-full" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
