import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ChevronRight,
  Download,
  FileText,
  MoreHorizontal,
  Search,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/page-header";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { EmptyState } from "@/components/empty-state";
import { RequestError } from "@/components/request-error";
import { StatusBreakdown } from "@/components/status-breakdown";
import { ProviderCoverage } from "@/components/provider-coverage";
import { RunStatusBadge } from "@/components/status-badges";
import { useDeleteRun, useExportRun, useInfiniteRuns } from "@/lib/queries";
import { ApiError } from "@/lib/api";
import { downloadBlob } from "@/lib/clipboard";
import { describeError } from "@/lib/errors";
import { formatCount, formatDateTime, formatDuration, pluralize } from "@/lib/format";
import { INPUT_MODE_META, VERIFICATION_STATUS_ORDER } from "@/lib/status";
import { cn } from "@/lib/utils";
import type { ExportFormat, RunSummary, VerificationStatus } from "@/types/api";

type HistoryFilter = "all" | VerificationStatus | "retraction";

const FILTER_LABELS: Record<HistoryFilter, string> = {
  all: "Any status",
  verified_match: "Contains verified matches",
  metadata_mismatch: "Contains metadata mismatches",
  incomplete: "Contains incomplete references",
  unresolved: "Contains unresolved references",
  conflicting_records: "Contains conflicting records",
  retraction: "Contains retraction alerts",
};

export function HistoryPage() {
  const runsQuery = useInfiniteRuns(50);
  const deleteMutation = useDeleteRun();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<HistoryFilter>("all");
  const [deleteTarget, setDeleteTarget] = useState<RunSummary | null>(null);
  const [deleteError, setDeleteError] = useState<unknown>(null);

  const runs = useMemo(
    () => runsQuery.data?.pages.flatMap((page) => page.runs) ?? [],
    [runsQuery.data],
  );
  const dashboard = runsQuery.data?.pages[0]?.dashboard;
  const totalStored = dashboard?.total_runs ?? runs.length;

  const filtered = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return runs.filter((run) => {
      if (filter !== "all") {
        if (filter === "retraction") {
          if (run.stats.retraction_alerts === 0) return false;
        } else if (run.stats[filter] === 0) {
          return false;
        }
      }
      if (!needle) return true;
      return `${run.label} ${run.run_id}`.toLowerCase().includes(needle);
    });
  }, [runs, search, filter]);

  const hasFilters = search.trim().length > 0 || filter !== "all";
  const isInitialLoading = runsQuery.isPending;

  function confirmDelete() {
    if (!deleteTarget) return;
    setDeleteError(null);
    deleteMutation.mutate(deleteTarget.run_id, {
      onSuccess: () => {
        toast.success("Audit deleted", {
          description: `"${deleteTarget.label}" and its stored results were removed.`,
        });
        setDeleteTarget(null);
      },
      onError: (error) => setDeleteError(error),
    });
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Audit history"
        description={
          <>
            Every stored run, with its provider coverage and status summary. Search and filters apply
            to the audits loaded from the backend; nothing on this page is generated locally.
          </>
        }
        actions={
          <Link to="/verify" className={cn(buttonVariants({ size: "default" }))}>
            <FileText aria-hidden="true" />
            New audit
          </Link>
        }
      />

      {isInitialLoading ? (
        <HistorySkeleton />
      ) : runsQuery.isError && runs.length === 0 ? (
        <RequestError error={runsQuery.error} onRetry={() => runsQuery.refetch()} />
      ) : runs.length === 0 ? (
        <EmptyState
          icon={<FileText className="size-5" aria-hidden="true" />}
          title="No stored audits yet"
          description="CiteGuard has no saved runs. Start an audit to build a history you can reopen, export or delete."
          actions={
            <>
              <Link to="/verify" className={cn(buttonVariants({ size: "default" }))}>
                Start an audit
              </Link>
              <Link
                to="/verify?sample=first"
                className={cn(buttonVariants({ variant: "secondary", size: "default" }))}
              >
                Load a Case Study 33 sample
              </Link>
            </>
          }
        />
      ) : (
        <>
          <div className="flex flex-col gap-3 rounded-xl border border-line bg-surface px-3 py-3 sm:flex-row sm:items-center">
            <div className="relative min-w-0 flex-1">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-muted"
                aria-hidden="true"
              />
              <label htmlFor="history-search" className="sr-only">
                Search audits by label or run ID
              </label>
              <Input
                id="history-search"
                type="search"
                className="h-10 pl-9"
                placeholder="Search by label or run ID"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="history-filter" className="sr-only">
                Filter audits by status
              </label>
              <Select value={filter} onValueChange={(value) => setFilter(value as HistoryFilter)}>
                <SelectTrigger id="history-filter" className="h-10 w-full sm:w-64">
                  <SelectValue placeholder="Any status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Any status</SelectItem>
                  {VERIFICATION_STATUS_ORDER.map((status) => (
                    <SelectItem key={status} value={status}>
                      {FILTER_LABELS[status]}
                    </SelectItem>
                  ))}
                  <SelectItem value="retraction">{FILTER_LABELS.retraction}</SelectItem>
                </SelectContent>
              </Select>
              {hasFilters ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setSearch("");
                    setFilter("all");
                  }}
                >
                  <X aria-hidden="true" />
                  Clear
                </Button>
              ) : null}
            </div>
          </div>

          <div className="flex flex-wrap items-end justify-between gap-2">
            <h2 className="font-serif text-2xl font-medium tracking-[-0.015em] text-ink">
              Stored audits
            </h2>
            <p className="text-2xs tabular-nums text-ink-muted" role="status" aria-live="polite">
              Showing {filtered.length} of {formatCount(runs.length)} loaded
              {totalStored > runs.length ? ` (${formatCount(totalStored)} stored)` : ""}
            </p>
          </div>

          {filtered.length === 0 ? (
            <EmptyState
              compact
              title="No audits match these filters"
              description="The loaded audits do not contain a match. Clear the filters, or load older audits if the run you need is not loaded yet."
              actions={
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={() => {
                    setSearch("");
                    setFilter("all");
                  }}
                >
                  Clear filters
                </Button>
              }
            />
          ) : (
            <div className="overflow-hidden rounded-xl border border-line bg-surface">
              <div className="hidden md:block">
                <table className="w-full border-collapse text-left">
                  <caption className="sr-only">Stored verification audits</caption>
                  <thead>
                    <tr className="border-b border-line bg-canvas/60">
                      <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                        Audit
                      </th>
                      <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                        Created
                      </th>
                      <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                        References
                      </th>
                      <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                        Coverage
                      </th>
                      <th scope="col" className="px-4 py-2.5 text-2xs font-semibold text-ink-muted">
                        Status summary
                      </th>
                      <th scope="col" className="px-4 py-2.5 text-right text-2xs font-semibold text-ink-muted">
                        <span className="sr-only">Actions</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((run) => (
                      <tr key={run.run_id} className="border-b border-line align-top last:border-b-0 hover:bg-canvas/50">
                        <th scope="row" className="max-w-[20rem] px-4 py-3.5 text-left font-normal">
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
                            {INPUT_MODE_META[run.input_mode].label} ·{" "}
                            {formatDuration(run.processing_time_ms)}
                          </span>
                        </td>
                        <td className="px-4 py-3.5 align-top">
                          <span className="text-sm font-medium tabular-nums text-ink">
                            {formatCount(run.stats.total)}
                          </span>
                          <span className="mt-0.5 block text-2xs text-ink-muted">
                            {run.use_llm_extraction ? "LLM extraction" : "Deterministic extraction"}
                          </span>
                        </td>
                        <td className="px-4 py-3.5 align-top">
                          <ProviderCoverage providers={run.providers_used} />
                        </td>
                        <td className="px-4 py-3.5 align-top">
                          <StatusBreakdown stats={run.stats} compact />
                          {run.stats.retraction_alerts > 0 ? (
                            <span className="mt-1.5 flex items-center gap-1 text-2xs font-medium text-retraction-fg">
                              <ShieldAlert className="size-3" aria-hidden="true" />
                              {run.stats.retraction_alerts}{" "}
                              {pluralize(run.stats.retraction_alerts, "retraction alert")}
                            </span>
                          ) : null}
                        </td>
                        <td className="px-4 py-3.5 text-right align-top">
                          <RunActionsMenu
                            run={run}
                            onDelete={() => {
                              setDeleteError(null);
                              setDeleteTarget(run);
                            }}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <ul className="divide-y divide-line md:hidden">
                {filtered.map((run) => (
                  <li key={run.run_id} className="space-y-3 p-4">
                    <div className="flex items-start justify-between gap-3">
                      <Link
                        to={`/runs/${encodeURIComponent(run.run_id)}`}
                        className="font-medium leading-snug text-ink underline-offset-4 hover:text-accent hover:underline"
                      >
                        {run.label}
                      </Link>
                      <RunActionsMenu
                        run={run}
                        onDelete={() => {
                          setDeleteError(null);
                          setDeleteTarget(run);
                        }}
                      />
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <RunStatusBadge runStatus={run.run_status} />
                      <span className="text-2xs text-ink-muted">
                        <time dateTime={run.created_at}>{formatDateTime(run.created_at)}</time>
                      </span>
                    </div>
                    <p className="text-2xs text-ink-muted">
                      {formatCount(run.stats.total)} {pluralize(run.stats.total, "reference")} ·{" "}
                      {formatDuration(run.processing_time_ms)}
                    </p>
                    <ProviderCoverage providers={run.providers_used} />
                    <div className="border-t border-line pt-3">
                      <StatusBreakdown stats={run.stats} compact />
                    </div>
                    <Link
                      to={`/runs/${encodeURIComponent(run.run_id)}`}
                      className="inline-flex items-center gap-1.5 text-xs font-medium text-accent"
                    >
                      Open audit
                      <ChevronRight className="size-3.5" aria-hidden="true" />
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {totalStored > runs.length ? (
            <div className="flex flex-col items-start gap-2 border-t border-line pt-4 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-2xs leading-relaxed text-ink-muted">
                Search and filters cover the {formatCount(runs.length)} loaded audits. Load older
                audits to extend them.
              </p>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => runsQuery.fetchNextPage()}
                disabled={runsQuery.isFetchingNextPage || !runsQuery.hasNextPage}
                isLoading={runsQuery.isFetchingNextPage}
              >
                Load older audits
              </Button>
            </div>
          ) : null}

          {runsQuery.isFetchNextPageError ? (
            <RequestError error={runsQuery.error} onRetry={() => runsQuery.fetchNextPage()} compact />
          ) : null}
        </>
      )}

      <Dialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open && !deleteMutation.isPending) {
            setDeleteTarget(null);
            setDeleteError(null);
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete this audit permanently?</DialogTitle>
            <DialogDescription>
              {deleteTarget ? (
                <>
                  &quot;{deleteTarget.label}&quot; and its dependent records will be removed from the
                  backend database. This includes reference results, candidate snapshots and provider
                  traces. Export a copy first if you need it.
                </>
              ) : null}
            </DialogDescription>
          </DialogHeader>
          {deleteError ? <RequestError error={deleteError} compact /> : null}
          <DialogFooter>
            <Button
              type="button"
              variant="secondary"
              onClick={() => setDeleteTarget(null)}
              disabled={deleteMutation.isPending}
            >
              Cancel
            </Button>
            <Button
              type="button"
              variant="destructive"
              onClick={confirmDelete}
              isLoading={deleteMutation.isPending}
            >
              <Trash2 aria-hidden="true" />
              Delete audit
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function RunActionsMenu({ run, onDelete }: { run: RunSummary; onDelete: () => void }) {
  const exportMutation = useExportRun(run.run_id);

  function handleExport(format: ExportFormat) {
    const toastId = toast.loading(`Preparing ${format.toUpperCase()} export…`);
    exportMutation.mutate(format, {
      onSuccess: (file) => {
        downloadBlob(file.blob, file.filename);
        toast.success(`${format.toUpperCase()} export downloaded`, {
          id: toastId,
          description: file.filename,
        });
      },
      onError: (error) => {
        if (
          format === "pdf" &&
          error instanceof ApiError &&
          [404, 405, 500, 501, 503].includes(error.status)
        ) {
          toast.error("PDF export is not available", {
            id: toastId,
            description:
              "This backend build did not return a PDF. JSON and CSV exports are still available.",
          });
          return;
        }
        const description = describeError(error);
        toast.error(description.title, { id: toastId, description: description.message });
      },
    });
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={`Actions for audit ${run.label}`}
          disabled={exportMutation.isPending}
        >
          <MoreHorizontal aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>Audit actions</DropdownMenuLabel>
        <DropdownMenuItem asChild>
          <Link to={`/runs/${encodeURIComponent(run.run_id)}`}>
            <ChevronRight className="size-4" aria-hidden="true" />
            Open audit
          </Link>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={() => handleExport("json")}>
          <Download className="size-4" aria-hidden="true" />
          Export JSON
        </DropdownMenuItem>
        <DropdownMenuItem onSelect={() => handleExport("csv")}>
          <Download className="size-4" aria-hidden="true" />
          Export CSV
        </DropdownMenuItem>
        <DropdownMenuItem onSelect={() => handleExport("pdf")}>
          <Download className="size-4" aria-hidden="true" />
          Export PDF (if supported)
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onSelect={onDelete}
          className="text-retraction-fg focus:bg-retraction-bg focus:text-retraction-fg"
        >
          <Trash2 className="size-4" aria-hidden="true" />
          Delete audit
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function HistorySkeleton() {
  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        <Skeleton className="h-10 flex-1" />
        <Skeleton className="h-10 w-64" />
      </div>
      <div className="overflow-hidden rounded-xl border border-line bg-surface">
        {Array.from({ length: 6 }).map((_, index) => (
          <div key={index} className="flex items-center gap-6 border-b border-line p-4 last:border-b-0">
            <div className="flex-1 space-y-2">
              <Skeleton className="h-4 w-2/3" />
              <Skeleton className="h-3 w-1/3" />
            </div>
            <Skeleton className="h-4 w-24" />
            <Skeleton className="h-4 w-28" />
            <Skeleton className="h-8 w-8" />
          </div>
        ))}
      </div>
    </div>
  );
}
