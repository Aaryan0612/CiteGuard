import { ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { StatusBadge } from "@/components/status-badges";
import { CopyButton } from "@/components/copy-button";
import { EmptyState } from "@/components/empty-state";
import { VERSION_LABELS } from "@/lib/status";
import { formatDuration, formatScore, safeHttpUrl } from "@/lib/format";
import { PROVIDER_META } from "@/lib/status";
import type {
  CandidateRecord,
  PromptComparisonResponse,
  PromptComparisonResult,
} from "@/types/api";

export function PromptComparisonPanel({ response }: { response: PromptComparisonResponse }) {
  return (
    <section aria-labelledby="comparison-heading">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2
            id="comparison-heading"
            className="font-serif text-2xl font-medium tracking-[-0.015em] text-ink"
          >
            Comparison results
          </h2>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-ink-muted">
            Advisory model output is shown beside the deterministic status. Model verdicts never
            overwrite the stored production result, and schema-valid JSON is not proof that a verdict
            is true.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={response.dry_run ? "neutral" : "accent"}>
            {response.dry_run ? "Dry run" : "Live model call"}
          </Badge>
          <span className="text-2xs text-ink-muted">
            Model:{" "}
            <span className="font-mono text-2xs text-ink-secondary">
              {response.model_id ?? "not called"}
            </span>
          </span>
        </div>
      </div>

      {response.comparisons.length === 0 ? (
        <EmptyState
          className="mt-4"
          title="No comparisons returned"
          description="The backend completed the request but returned no reference comparisons. Check the input and try again."
        />
      ) : (
        <div className="mt-4 space-y-5">
          {response.comparisons.map((comparison, index) => (
            <article
              key={`${comparison.input_reference.slice(0, 40)}-${index}`}
              className="rounded-xl border border-line bg-surface"
            >
              <div className="border-b border-line px-5 py-4">
                <p className="font-mono text-2xs tabular-nums text-ink-faint">
                  Reference {String(index + 1).padStart(2, "0")}
                </p>
                <p className="mt-1 whitespace-pre-wrap break-words text-sm font-medium leading-relaxed text-ink">
                  {comparison.input_reference}
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <span className="text-2xs font-medium text-ink-muted">
                    Deterministic status (stored)
                  </span>
                  <StatusBadge status={comparison.deterministic_status} />
                  <span className="text-2xs text-ink-muted">
                    This is the product status. It is not derived from any model verdict below.
                  </span>
                </div>
              </div>

              <div className="px-5 py-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-xs font-semibold text-ink">
                    Retrieved scholarly records{" "}
                    <span className="font-normal text-ink-muted">
                      ({comparison.retrieved_ground_truth.length})
                    </span>
                  </h3>
                  <span className="text-2xs text-ink-muted">
                    Provider snapshots supplied to all three prompts
                  </span>
                </div>
                <p className="mt-1 text-2xs leading-relaxed text-ink-muted">
                  The contract field is named retrieved_ground_truth. These are the records the
                  backend retrieved for this comparison, not an adjudicated truth standard.
                </p>
                {comparison.retrieved_ground_truth.length === 0 ? (
                  <p className="mt-3 rounded-lg border border-line bg-canvas/60 px-4 py-3 text-xs text-ink-muted">
                    No records were retrieved. V3 has no evidence to ground on, so its output should
                    be read with that limitation in mind.
                  </p>
                ) : (
                  <ul className="mt-3 grid gap-2 lg:grid-cols-2">
                    {comparison.retrieved_ground_truth.map((record) => (
                      <GroundTruthRecord key={record.candidate_id} record={record} />
                    ))}
                  </ul>
                )}
              </div>

              <div className="border-t border-line px-5 py-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-xs font-semibold text-ink">Prompt experiment results</h3>
                  <span className="text-2xs text-ink-muted">
                    Advisory only. Stored status is unchanged.
                  </span>
                </div>
                <div className="mt-3 grid gap-3 lg:grid-cols-3">
                  {comparison.results.map((result) => (
                    <VersionResultCard
                      key={result.version}
                      result={result}
                      dryRun={response.dry_run}
                      deterministicStatus={comparison.deterministic_status}
                    />
                  ))}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function GroundTruthRecord({ record }: { record: CandidateRecord }) {
  const url = safeHttpUrl(record.url);
  return (
    <li className="rounded-lg border border-line bg-canvas/40 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Badge tone="neutral">{PROVIDER_META[record.provider].label}</Badge>
        <span className="text-2xs tabular-nums text-ink-muted">
          Ranking score {formatScore(record.match_score)}
        </span>
      </div>
      <p className="mt-1.5 text-xs font-semibold leading-snug text-ink">{record.title}</p>
      <p className="mt-0.5 text-2xs leading-relaxed text-ink-secondary">
        {record.authors.slice(0, 3).join(", ") || "No authors listed"}
        {record.year ? ` · ${record.year}` : ""}
        {record.venue ? ` · ${record.venue}` : ""}
      </p>
      <div className="mt-1.5 flex flex-wrap items-center gap-2">
        {record.doi ? (
          <span className="break-all font-mono text-2xs text-ink-muted">DOI {record.doi}</span>
        ) : null}
        {url ? (
          <a
            href={url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-2xs font-medium text-accent underline-offset-2 hover:underline"
          >
            <ExternalLink className="size-3" aria-hidden="true" />
            Source record
          </a>
        ) : null}
      </div>
    </li>
  );
}

function VersionResultCard({
  result,
  dryRun,
  deterministicStatus,
}: {
  result: PromptComparisonResult;
  dryRun: boolean;
  deterministicStatus: PromptComparisonResponse["comparisons"][number]["deterministic_status"];
}) {
  const agrees =
    result.parsed_verdict !== null && result.parsed_verdict === deterministicStatus;
  const schemaBadge =
    result.structured_valid === true
      ? { label: "Schema valid", tone: "verified" as const }
      : result.structured_valid === false
        ? { label: "Schema invalid", tone: "mismatch" as const }
        : { label: "Schema not evaluated", tone: "neutral" as const };

  return (
    <div className="flex min-w-0 flex-col rounded-lg border border-line bg-surface">
      <div className="border-b border-line px-3.5 py-3">
        <p className="text-xs font-semibold text-ink">
          {result.label || VERSION_LABELS[result.version] || result.version}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {dryRun ? (
            <Badge tone="neutral">Dry run: no model call</Badge>
          ) : result.parsed_verdict ? (
            <>
              <Badge tone="accent">Advisory verdict</Badge>
              <StatusBadge status={result.parsed_verdict} />
            </>
          ) : (
            <Badge tone="neutral">No parsed verdict</Badge>
          )}
        </div>
      </div>

      <div className="flex-1 space-y-3 px-3.5 py-3">
        {!dryRun ? (
          <>
            <dl className="grid grid-cols-2 gap-x-3 gap-y-2 text-2xs">
              <div>
                <dt className="text-ink-muted">Stored status</dt>
                <dd className="mt-1">
                  <StatusBadge status={deterministicStatus} />
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Agreement</dt>
                <dd className="mt-1 text-ink">
                  {result.parsed_verdict
                    ? agrees
                      ? "Advisory matches the stored status"
                      : "Advisory differs from the stored status"
                    : "No advisory verdict to compare"}
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Schema validity</dt>
                <dd className="mt-1">
                  <Badge tone={schemaBadge.tone}>{schemaBadge.label}</Badge>
                </dd>
              </div>
              <div>
                <dt className="text-ink-muted">Latency</dt>
                <dd className="mt-1 tabular-nums text-ink">
                  {result.latency_ms === null ? "Not recorded" : formatDuration(result.latency_ms)}
                </dd>
              </div>
            </dl>

            {result.error_message ? (
              <p className="rounded-md border border-retraction-line bg-retraction-bg px-2.5 py-2 text-2xs leading-relaxed text-retraction-fg">
                {result.error_message}
              </p>
            ) : null}

            <div>
              <div className="flex items-center justify-between gap-2">
                <h4 className="text-2xs font-semibold text-ink">Raw model output</h4>
                {result.raw_output ? (
                  <CopyButton
                    text={result.raw_output}
                    iconOnly
                    label="Copy raw model output"
                    successMessage="Raw output copied"
                    variant="ghost"
                    size="icon-sm"
                  />
                ) : null}
              </div>
              <pre className="mt-1 max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-md border border-line bg-canvas/60 p-2.5 font-mono text-2xs leading-relaxed text-ink">
                {result.raw_output ?? "No raw model output was returned."}
              </pre>
            </div>
          </>
        ) : (
          <p className="text-2xs leading-relaxed text-ink-muted">
            Dry run: the backend did not call a model, so there is no advisory verdict, schema
            result or latency. The rendered prompt is shown below.
          </p>
        )}

        <div>
          <div className="flex items-center justify-between gap-2">
            <h4 className="text-2xs font-semibold text-ink">Rendered prompt</h4>
            <CopyButton
              text={result.prompt_text}
              iconOnly
              label="Copy rendered prompt"
              successMessage="Rendered prompt copied"
              variant="ghost"
              size="icon-sm"
            />
          </div>
          {dryRun ? (
            <pre className="mt-1 max-h-56 overflow-auto whitespace-pre-wrap break-words rounded-md border border-line bg-canvas/60 p-2.5 font-mono text-2xs leading-relaxed text-ink">
              {result.prompt_text || "No prompt text was returned."}
            </pre>
          ) : (
            <details className="mt-1 rounded-md border border-line bg-canvas/40">
              <summary className="cursor-pointer px-2.5 py-2 text-2xs font-medium text-ink-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
                View rendered prompt
              </summary>
              <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words border-t border-line p-2.5 font-mono text-2xs leading-relaxed text-ink">
                {result.prompt_text || "No prompt text was returned."}
              </pre>
            </details>
          )}
        </div>
      </div>
    </div>
  );
}
