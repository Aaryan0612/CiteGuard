import { useDeferredValue, useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  CalendarDays,
  ChevronRight,
  Clock3,
  FileSearch,
  Plus,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import { ExportMenu } from "@/components/export-menu";
import { InlineAlert } from "@/components/alerts";
import { EmptyState } from "@/components/empty-state";
import { RequestError } from "@/components/request-error";
import { ProviderCoverage } from "@/components/provider-coverage";
import { ResultsSkeleton } from "@/components/runs/run-skeletons";
import { StatusBadge, RunStatusBadge, MatchStrengthValue, FlagChip } from "@/components/status-badges";
import { ReferenceInspector } from "@/components/runs/reference-inspector";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useRun } from "@/lib/queries";
import { ApiError } from "@/lib/api";
import {
  INPUT_MODE_META,
  INTEGRITY_FLAG_META,
  PROVIDER_META,
  VERIFICATION_STATUS_META,
  VERIFICATION_STATUS_ORDER,
  primaryFlag,
  sortFlagsBySeverity,
} from "@/lib/status";
import { formatAuthors, formatDateTime, formatDuration, referenceLabel } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { IntegrityFlag, ReferenceResult, VerificationStatus } from "@/types/api";

type StatusFilter = VerificationStatus | "all";
type FlagFilter = IntegrityFlag | "all";

export function RunResultsPage() {
  const { runId } = useParams<{ runId: string }>();
  const runQuery = useRun(runId);
  const run = runQuery.data;
  const references = useMemo(
    () => [...(run?.references ?? [])].sort((a, b) => a.index - b.index),
    [run?.references],
  );

  const [searchParams, setSearchParams] = useSearchParams();
  const inspectId = searchParams.get("inspect");
  const inspectedRef = references.find((reference) => reference.ref_id === inspectId) ?? null;
  const [lastInspected, setLastInspected] = useState<ReferenceResult | null>(null);

  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [flagFilter, setFlagFilter] = useState<FlagFilter>("all");
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);

  useEffect(() => {
    setLastInspected(null);
    setStatusFilter("all");
    setFlagFilter("all");
    setSearch("");
  }, [runId]);

  useEffect(() => {
    if (inspectedRef) setLastInspected(inspectedRef);
  }, [inspectedRef]);

  const availableFlags = useMemo(() => {
    const unique = new Set<IntegrityFlag>();
    references.forEach((reference) => reference.flags.forEach((flag) => unique.add(flag)));
    return sortFlagsBySeverity(Array.from(unique));
  }, [references]);

  const filtered = useMemo(() => {
    const needle = deferredSearch.trim().toLowerCase();
    return references.filter((reference) => {
      if (statusFilter !== "all" && reference.status !== statusFilter) return false;
      if (flagFilter !== "all" && !reference.flags.includes(flagFilter)) return false;
      if (!needle) return true;
      const haystack = [
        reference.raw_text,
        reference.parsed.title,
        reference.parsed.authors.join(" "),
        reference.parsed.venue,
        reference.parsed.doi,
        reference.parsed.arxiv_id,
        reference.selected_candidate?.title,
        reference.selected_candidate?.doi,
        reference.selected_candidate?.authors.join(" "),
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(needle);
    });
  }, [references, statusFilter, flagFilter, deferredSearch]);

  function openInspector(reference: ReferenceResult) {
    const next = new URLSearchParams(searchParams);
    next.set("inspect", reference.ref_id);
    setSearchParams(next);
  }

  function closeInspector() {
    const next = new URLSearchParams(searchParams);
    next.delete("inspect");
    setSearchParams(next, { replace: true });
  }

  function clearFilters() {
    setStatusFilter("all");
    setFlagFilter("all");
    setSearch("");
  }

  const hasFilters = statusFilter !== "all" || flagFilter !== "all" || search.trim().length > 0;
  const isNotFound = runQuery.error instanceof ApiError && runQuery.error.status === 404;
  const sheetRef = inspectedRef ?? lastInspected;

  if (runQuery.isPending) {
    return (
      <div className="space-y-6">
        <BackLink />
        <ResultsSkeleton />
      </div>
    );
  }

  if (runQuery.isError || !run) {
    return (
      <div className="space-y-6">
        <BackLink />
        {isNotFound ? (
          <EmptyState
            icon={<FileSearch className="size-5" aria-hidden="true" />}
            title="Audit not found"
            description="The backend has no stored run with this ID. It may have been deleted, or the link may be incorrect."
            actions={
              <>
                <Link to="/history" className={cn(buttonVariants({ size: "default" }))}>
                  Open audit history
                </Link>
                <Link
                  to="/verify"
                  className={cn(buttonVariants({ variant: "secondary", size: "default" }))}
                >
                  Start a new audit
                </Link>
              </>
            }
          />
        ) : (
          <RequestError error={runQuery.error} onRetry={() => runQuery.refetch()} />
        )}
      </div>
    );
  }

  return (
    <div className="space-y-7">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <BackLink />
        <Link
          to="/verify"
          className={cn(buttonVariants({ variant: "secondary", size: "sm" }))}
        >
          <Plus aria-hidden="true" />
          New audit
        </Link>
      </div>

      <header className="page-rule pb-6">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="min-w-0">
            <h1 className="display-title break-words">{run.label}</h1>
            <dl className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-ink-secondary">
              <div className="inline-flex items-center gap-1.5">
                <CalendarDays className="size-3.5 text-ink-muted" aria-hidden="true" />
                <dt className="sr-only">Created</dt>
                <dd>
                  <time dateTime={run.created_at}>{formatDateTime(run.created_at)}</time>
                </dd>
              </div>
              <div className="inline-flex items-center gap-1.5">
                <Clock3 className="size-3.5 text-ink-muted" aria-hidden="true" />
                <dt className="sr-only">Processing time</dt>
                <dd>{formatDuration(run.processing_time_ms)}</dd>
              </div>
              <div>
                <dt className="sr-only">Input mode</dt>
                <dd>{INPUT_MODE_META[run.input_mode].label}</dd>
              </div>
              <div>
                <dt className="sr-only">Extraction method</dt>
                <dd>{run.use_llm_extraction ? "LLM-assisted extraction" : "Deterministic extraction"}</dd>
              </div>
              <div className="min-w-0">
                <dt className="sr-only">Run ID</dt>
                <dd className="break-all font-mono text-2xs text-ink-muted">{run.run_id}</dd>
              </div>
            </dl>

            <div className="mt-4 flex flex-wrap items-center gap-2">
              <RunStatusBadge runStatus={run.run_status} />
              <span className="text-2xs text-ink-muted">Providers queried</span>
              <ProviderCoverage providers={run.providers_used} />
            </div>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <ExportMenu runId={run.run_id} />
          </div>
        </div>
      </header>

      {run.run_status === "failed" ? (
        <InlineAlert tone="critical" title="This run failed">
          The backend recorded no meaningful verification result. Reference rows may be incomplete;
          use the provider traces to see what happened, then retry the audit.
          {run.providers_used.length > 0 ? " No claim is made about the existence of any work." : ""}
        </InlineAlert>
      ) : null}

      {run.run_status === "partial" ? (
        <InlineAlert tone="warning" title="Partial provider coverage">
          At least one selected provider failed during this run. The results shown use only the
          sources that responded. A failed provider is not treated as a no-match.
        </InlineAlert>
      ) : null}

      {run.stats.retraction_alerts > 0 ? (
        <InlineAlert
          tone="critical"
          title={`${run.stats.retraction_alerts} ${
            run.stats.retraction_alerts === 1 ? "reference carries" : "references carry"
          } a retraction notice`}
          icon={<ShieldAlert className="size-4" />}
          actions={
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => {
                setStatusFilter("all");
                setFlagFilter("retraction_notice");
              }}
            >
              Show retraction flags
            </Button>
          }
        >
          Retraction is a publication-integrity signal, separate from whether the reference matches
          a scholarly record.
        </InlineAlert>
      ) : null}

      {inspectId && !inspectedRef ? (
        <InlineAlert
          tone="neutral"
          title="That reference is not part of this audit"
          actions={
            <Button type="button" variant="secondary" size="sm" onClick={closeInspector}>
              Clear reference link
            </Button>
          }
        >
          The link requested reference <span className="font-mono text-2xs">{inspectId}</span>, which
          is not present in the stored run.
        </InlineAlert>
      ) : null}

      <section aria-labelledby="reference-results-heading">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2
              id="reference-results-heading"
              className="font-serif text-2xl font-medium tracking-[-0.015em] text-ink"
            >
              Reference results
            </h2>
            <p className="mt-1 text-xs text-ink-muted">
              Select a row to inspect the submitted citation, field comparison, candidate records
              and provider traces.
            </p>
          </div>
          <p className="text-2xs tabular-nums text-ink-muted" role="status" aria-live="polite">
            Showing {filtered.length} of {references.length}{" "}
            {references.length === 1 ? "reference" : "references"}
          </p>
        </div>

        <div className="mt-4 overflow-hidden rounded-xl border border-line bg-surface">
          <div className="border-b border-line px-3 py-2">
            <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by verification status">
              <StatusFilterButton
                label="All"
                count={run.stats.total}
                active={statusFilter === "all"}
                onClick={() => setStatusFilter("all")}
              />
              {VERIFICATION_STATUS_ORDER.map((status) => (
                <StatusFilterButton
                  key={status}
                  label={VERIFICATION_STATUS_META[status].label}
                  count={run.stats[status]}
                  active={statusFilter === status}
                  onClick={() => setStatusFilter(status)}
                />
              ))}
            </div>
          </div>

          <div className="flex flex-col gap-2 border-b border-line px-3 py-3 sm:flex-row sm:items-center">
            <div className="relative min-w-0 flex-1">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-muted"
                aria-hidden="true"
              />
              <label htmlFor="reference-search" className="sr-only">
                Search references by title, author, DOI or raw citation
              </label>
              <Input
                id="reference-search"
                type="search"
                className="h-10 pl-9"
                placeholder="Search title, author, DOI or raw citation"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>

            <div className="flex items-center gap-2">
              <label htmlFor="flag-filter" className="sr-only">
                Filter by integrity flag
              </label>
              <Select
                value={flagFilter}
                onValueChange={(value) => setFlagFilter(value as FlagFilter)}
                disabled={availableFlags.length === 0}
              >
                <SelectTrigger id="flag-filter" className="h-10 w-full sm:w-56">
                  <SelectValue placeholder="All integrity flags" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All integrity flags</SelectItem>
                  {availableFlags.map((flag) => (
                    <SelectItem key={flag} value={flag}>
                      {INTEGRITY_FLAG_META[flag].label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              {hasFilters ? (
                <Button type="button" variant="ghost" size="sm" onClick={clearFilters}>
                  <X aria-hidden="true" />
                  Clear
                </Button>
              ) : null}
            </div>
          </div>

          {references.length === 0 ? (
            <div className="p-5">
              <EmptyState
                compact
                title="This audit has no references"
                description="The stored run contains no reference results. That is not a verification outcome; check the run status and provider traces by retrying the audit."
                actions={
                  <Link to="/verify" className={cn(buttonVariants({ size: "sm" }))}>
                    Start another audit
                  </Link>
                }
              />
            </div>
          ) : filtered.length === 0 ? (
            <div className="p-5">
              <EmptyState
                compact
                title="No references match these filters"
                description="The run contains references, but none match the current status, integrity flag or search. Clear the filters to see the full matrix."
                actions={
                  <Button type="button" variant="secondary" size="sm" onClick={clearFilters}>
                    Clear filters
                  </Button>
                }
              />
            </div>
          ) : (
            <>
              <ResultsTable
                references={filtered}
                onInspect={openInspector}
                inspectedId={inspectedRef?.ref_id ?? null}
              />
              <ResultsCards
                references={filtered}
                onInspect={openInspector}
                inspectedId={inspectedRef?.ref_id ?? null}
              />
            </>
          )}
        </div>
      </section>

      {sheetRef ? (
        <ReferenceInspector
          key={run.run_id}
          runId={run.run_id}
          result={sheetRef}
          open={Boolean(inspectedRef)}
          onClose={closeInspector}
        />
      ) : null}
    </div>
  );
}

function BackLink() {
  return (
    <Link
      to="/history"
      className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-secondary underline-offset-4 hover:text-ink hover:underline"
    >
      <ArrowLeft className="size-3.5" aria-hidden="true" />
      Audit history
    </Link>
  );
}

function StatusFilterButton({
  label,
  count,
  active,
  onClick,
}: {
  label: string;
  count: number;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onClick={onClick}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-2xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-1 focus-visible:ring-offset-surface",
        active
          ? "border-accent-line bg-accent-soft text-accent"
          : "border-transparent text-ink-secondary hover:border-line hover:bg-canvas",
      )}
    >
      {label}
      <span className={cn("tabular-nums", active ? "text-accent" : "text-ink-muted")}>{count}</span>
    </button>
  );
}

function ResultsTable({
  references,
  onInspect,
  inspectedId,
}: {
  references: ReferenceResult[];
  onInspect: (reference: ReferenceResult) => void;
  inspectedId: string | null;
}) {
  return (
    <div className="hidden overflow-x-auto md:block">
      <table className="w-full min-w-[860px] border-collapse text-left">
        <caption className="sr-only">
          Reference verification results. Select a row to open the evidence inspector.
        </caption>
        <thead>
          <tr className="border-b border-line bg-canvas/60">
            <th scope="col" className="w-10 px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              #
            </th>
            <th scope="col" className="px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              Submitted title
            </th>
            <th scope="col" className="w-32 px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              Authors
            </th>
            <th scope="col" className="w-40 px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              Status
            </th>
            <th scope="col" className="w-40 px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              Integrity flag
            </th>
            <th scope="col" className="w-28 px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              Match strength
            </th>
            <th scope="col" className="w-36 px-3 py-2.5 text-2xs font-semibold text-ink-muted">
              Best evidence
            </th>
            <th scope="col" className="w-20 px-3 py-2.5 text-right text-2xs font-semibold text-ink-muted">
              <span className="sr-only">Inspect</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {references.map((reference) => {
            const flag = primaryFlag(reference.flags);
            const extraFlags = reference.flags.length - (flag ? 1 : 0);
            const candidate = reference.selected_candidate;
            const isActive = inspectedId === reference.ref_id;

            return (
              <tr
                key={reference.ref_id}
                tabIndex={0}
                aria-label={`Inspect reference ${reference.index}: ${reference.parsed.title ?? reference.raw_text.slice(0, 80)}`}
                onClick={() => onInspect(reference)}
                onKeyDown={(event) => {
                  if (event.target !== event.currentTarget) return;
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    onInspect(reference);
                  }
                }}
                className={cn(
                  "group cursor-pointer border-b border-line align-top transition-colors last:border-b-0 hover:bg-canvas/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent",
                  isActive && "bg-accent-soft/50",
                )}
              >
                <th
                  scope="row"
                  className="px-3 py-3.5 text-left align-top font-mono text-2xs tabular-nums text-ink-faint"
                >
                  {referenceLabel(reference.index)}
                </th>
                <td className="max-w-[24rem] px-3 py-3.5 align-top">
                  <p className="line-clamp-2 text-sm font-medium leading-snug text-ink">
                    {reference.parsed.title ?? "No title parsed"}
                  </p>
                  <p className="mt-1 line-clamp-1 text-2xs leading-relaxed text-ink-muted">
                    {reference.raw_text}
                  </p>
                </td>
                <td className="px-3 py-3.5 align-top">
                  <p className="line-clamp-2 text-xs leading-relaxed text-ink-secondary">
                    {formatAuthors(reference.parsed.authors, 2)}
                  </p>
                  {reference.parsed.year ? (
                    <p className="mt-0.5 text-2xs tabular-nums text-ink-muted">
                      {reference.parsed.year}
                    </p>
                  ) : null}
                </td>
                <td className="px-3 py-3.5 align-top">
                  <StatusBadge status={reference.status} />
                </td>
                <td className="px-3 py-3.5 align-top">
                  {flag ? (
                    <span className="inline-flex flex-wrap items-center gap-1">
                      <FlagChip flag={flag} />
                      {extraFlags > 0 ? (
                        <span className="text-2xs text-ink-muted">+{extraFlags}</span>
                      ) : null}
                    </span>
                  ) : (
                    <span className="text-2xs text-ink-muted">None</span>
                  )}
                </td>
                <td className="px-3 py-3.5 align-top">
                  <MatchStrengthValue strength={reference.match_strength} />
                </td>
                <td className="px-3 py-3.5 align-top">
                  {candidate ? (
                    <>
                      <span className="text-xs font-medium text-ink">
                        {PROVIDER_META[candidate.provider].label}
                      </span>
                      <span className="mt-0.5 block text-2xs tabular-nums text-ink-muted">
                        {candidate.year ?? "Year not supplied"}
                      </span>
                    </>
                  ) : (
                    <span className="text-2xs text-ink-muted">No record selected</span>
                  )}
                </td>
                <td className="px-3 py-3.5 text-right align-top">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={(event) => {
                      event.stopPropagation();
                      onInspect(reference);
                    }}
                    aria-label={`Inspect reference ${reference.index}`}
                  >
                    Inspect
                    <ChevronRight aria-hidden="true" />
                  </Button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ResultsCards({
  references,
  onInspect,
  inspectedId,
}: {
  references: ReferenceResult[];
  onInspect: (reference: ReferenceResult) => void;
  inspectedId: string | null;
}) {
  return (
    <ul className="divide-y divide-line md:hidden">
      {references.map((reference) => {
        const flag = primaryFlag(reference.flags);
        const candidate = reference.selected_candidate;
        const isActive = inspectedId === reference.ref_id;
        return (
          <li
            key={reference.ref_id}
            className={cn("space-y-3 p-4", isActive && "bg-accent-soft/50")}
          >
            <div className="flex items-start justify-between gap-3">
              <span className="font-mono text-2xs tabular-nums text-ink-faint">
                {referenceLabel(reference.index)}
              </span>
              <StatusBadge status={reference.status} />
            </div>
            <div>
              <p className="text-sm font-medium leading-snug text-ink">
                {reference.parsed.title ?? "No title parsed"}
              </p>
              <p className="mt-1 line-clamp-2 text-2xs leading-relaxed text-ink-muted">
                {reference.raw_text}
              </p>
            </div>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-2xs">
              <div>
                <dt className="text-ink-muted">Authors</dt>
                <dd className="mt-0.5 text-ink-secondary">
                  {formatAuthors(reference.parsed.authors, 2)}
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Match strength</dt>
                <dd className="mt-0.5">
                  <MatchStrengthValue strength={reference.match_strength} />
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Integrity flag</dt>
                <dd className="mt-0.5">
                  {flag ? <FlagChip flag={flag} /> : <span className="text-ink-muted">None</span>}
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Best evidence</dt>
                <dd className="mt-0.5 text-ink-secondary">
                  {candidate
                    ? `${PROVIDER_META[candidate.provider].label}, ${candidate.year ?? "year not supplied"}`
                    : "No record selected"}
                </dd>
              </div>
            </dl>
            <Button
              type="button"
              variant="secondary"
              size="default"
              className="w-full"
              onClick={() => onInspect(reference)}
            >
              Inspect evidence
              <ChevronRight aria-hidden="true" />
            </Button>
          </li>
        );
      })}
    </ul>
  );
}
