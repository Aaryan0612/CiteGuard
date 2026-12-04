import { Info } from "lucide-react";
import { FieldStateBadge } from "@/components/status-badges";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { EmptyState } from "@/components/empty-state";
import { FIELD_LABELS } from "@/lib/status";
import { formatSimilarity } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { FieldComparison } from "@/types/api";

function FieldValue({
  value,
  field,
}: {
  value: string | null;
  field: FieldComparison["field"];
}) {
  if (value === null || value.trim().length === 0) {
    return <span className="text-ink-muted">Not present</span>;
  }
  const monospace = field === "doi" || field === "arxiv_id";
  return (
    <span className={cn("break-words text-ink", monospace && "font-mono text-xs")}>{value}</span>
  );
}

function SimilarityNote({ similarity }: { similarity: number | null }) {
  if (similarity === null) return null;
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span className="mt-1 inline-flex cursor-help items-center gap-1 text-2xs text-ink-muted underline decoration-line decoration-dotted underline-offset-4">
          <Info className="size-3" aria-hidden="true" />
          Text similarity {formatSimilarity(similarity)}
        </span>
      </TooltipTrigger>
      <TooltipContent>
        A heuristic string comparison for this field, not a probability that the reference is
        correct.
      </TooltipContent>
    </Tooltip>
  );
}

export function FieldComparisonTable({ diffs }: { diffs: FieldComparison[] }) {
  if (diffs.length === 0) {
    return (
      <EmptyState
        compact
        title="No field comparisons returned"
        description="The backend did not return a field-level comparison for this reference. Treat the status and explanation as the available evidence, and inspect the candidate record."
      />
    );
  }

  return (
    <>
      <div className="hidden overflow-hidden rounded-lg border border-line lg:block">
        <table className="w-full table-fixed border-collapse text-left">
          <caption className="sr-only">
            Submitted and retrieved values for each compared bibliographic field
          </caption>
          <colgroup>
            <col className="w-[92px]" />
            <col className="w-[34%]" />
            <col className="w-[34%]" />
            <col />
          </colgroup>
          <thead>
            <tr className="border-b border-line bg-canvas/70">
              <th scope="col" className="px-3 py-2 text-2xs font-semibold text-ink-muted">
                Field
              </th>
              <th scope="col" className="px-3 py-2 text-2xs font-semibold text-ink-muted">
                Submitted
              </th>
              <th scope="col" className="px-3 py-2 text-2xs font-semibold text-ink-muted">
                Retrieved
              </th>
              <th scope="col" className="px-3 py-2 text-2xs font-semibold text-ink-muted">
                Assessment
              </th>
            </tr>
          </thead>
          <tbody>
            {diffs.map((diff) => (
              <tr key={diff.field} className="border-b border-line align-top last:border-b-0">
                <th scope="row" className="px-3 py-3 text-left align-top text-xs font-semibold text-ink">
                  {FIELD_LABELS[diff.field] ?? diff.field}
                </th>
                <td className="px-3 py-3 text-xs leading-relaxed">
                  <FieldValue field={diff.field} value={diff.submitted} />
                </td>
                <td className="px-3 py-3 text-xs leading-relaxed">
                  <FieldValue field={diff.field} value={diff.verified} />
                </td>
                <td className="px-3 py-3">
                  <FieldStateBadge state={diff.state} />
                  <p className="mt-1.5 text-2xs leading-relaxed text-ink-secondary">{diff.reason}</p>
                  <SimilarityNote similarity={diff.similarity} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ul className="space-y-3 lg:hidden">
        {diffs.map((diff) => (
          <li key={diff.field} className="rounded-lg border border-line bg-surface p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-xs font-semibold text-ink">{FIELD_LABELS[diff.field] ?? diff.field}</h4>
              <FieldStateBadge state={diff.state} />
            </div>
            <dl className="mt-3 grid gap-3 sm:grid-cols-2">
              <div>
                <dt className="text-2xs font-medium text-ink-muted">Submitted</dt>
                <dd className="mt-0.5 text-xs leading-relaxed">
                  <FieldValue field={diff.field} value={diff.submitted} />
                </dd>
              </div>
              <div>
                <dt className="text-2xs font-medium text-ink-muted">Retrieved</dt>
                <dd className="mt-0.5 text-xs leading-relaxed">
                  <FieldValue field={diff.field} value={diff.verified} />
                </dd>
              </div>
            </dl>
            <p className="mt-2 text-2xs leading-relaxed text-ink-secondary">{diff.reason}</p>
            <SimilarityNote similarity={diff.similarity} />
          </li>
        ))}
      </ul>
    </>
  );
}
