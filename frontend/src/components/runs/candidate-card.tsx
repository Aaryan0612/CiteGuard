import { ExternalLink, Info, TriangleAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { formatDateTime, formatScore, safeHttpUrl } from "@/lib/format";
import { PROVIDER_META } from "@/lib/status";
import { cn } from "@/lib/utils";
import type { CandidateRecord } from "@/types/api";

interface CandidateCardProps {
  candidate: CandidateRecord;
  variant: "selected" | "alternate";
  onSelect?: (candidate: CandidateRecord) => void;
  selectDisabled?: boolean;
}

export function CandidateCard({ candidate, variant, onSelect, selectDisabled }: CandidateCardProps) {
  const sourceUrl = safeHttpUrl(candidate.url);
  const headingId = `candidate-${candidate.candidate_id}`;
  const retractionState =
    candidate.is_retracted === true
      ? { label: "Retraction recorded", tone: "retraction" as const }
      : candidate.is_retracted === false
        ? { label: "No retraction recorded", tone: "neutral" as const }
        : { label: "Retraction status not supplied", tone: "neutral" as const };

  return (
    <article
      aria-labelledby={headingId}
      className={cn(
        "rounded-lg border p-4",
        variant === "selected" ? "border-accent-line bg-accent-soft/40" : "border-line bg-surface",
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="neutral">{PROVIDER_META[candidate.provider].label}</Badge>
          {variant === "selected" ? (
            <Badge tone="accent">Selected evidence</Badge>
          ) : (
            <Badge tone="neutral">Alternate candidate</Badge>
          )}
          <Badge tone={retractionState.tone}>{retractionState.label}</Badge>
        </div>
        <Tooltip>
          <TooltipTrigger asChild>
            <span className="inline-flex cursor-help items-center gap-1 text-2xs text-ink-muted underline decoration-line decoration-dotted underline-offset-4">
              <Info className="size-3" aria-hidden="true" />
              Ranking score {formatScore(candidate.match_score)}
            </span>
          </TooltipTrigger>
          <TooltipContent>
            A heuristic ranking value used to order candidates. It is not a probability that the
            reference is correct.
          </TooltipContent>
        </Tooltip>
      </div>

      <h4 id={headingId} className="mt-3 text-sm font-semibold leading-snug text-ink">
        {candidate.title}
      </h4>
      <p className="mt-1 text-xs leading-relaxed text-ink-secondary">
        {candidate.authors.length > 0 ? candidate.authors.join(", ") : "No authors listed"}
      </p>

      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 border-t border-line pt-3 text-2xs">
        <div>
          <dt className="font-medium text-ink-muted">Year</dt>
          <dd className="mt-0.5 tabular-nums text-ink">{candidate.year ?? "Not supplied"}</dd>
        </div>
        <div>
          <dt className="font-medium text-ink-muted">Publication type</dt>
          <dd className="mt-0.5 text-ink">{candidate.publication_type ?? "Not supplied"}</dd>
        </div>
        <div className="col-span-2">
          <dt className="font-medium text-ink-muted">Venue</dt>
          <dd className="mt-0.5 text-ink">{candidate.venue ?? "Not supplied"}</dd>
        </div>
        <div>
          <dt className="font-medium text-ink-muted">DOI</dt>
          <dd className="mt-0.5 break-all font-mono text-2xs text-ink">
            {candidate.doi ?? "Not supplied"}
          </dd>
        </div>
        <div>
          <dt className="font-medium text-ink-muted">arXiv ID</dt>
          <dd className="mt-0.5 break-all font-mono text-2xs text-ink">
            {candidate.arxiv_id ?? "Not supplied"}
          </dd>
        </div>
        <div className="col-span-2">
          <dt className="font-medium text-ink-muted">Source record ID</dt>
          <dd className="mt-0.5 break-all font-mono text-2xs text-ink">{candidate.source_record_id}</dd>
        </div>
        <div className="col-span-2">
          <dt className="font-medium text-ink-muted">Retrieved</dt>
          <dd className="mt-0.5 text-ink">
            <time dateTime={candidate.retrieved_at}>{formatDateTime(candidate.retrieved_at)}</time>
          </dd>
        </div>
      </dl>

      {candidate.update_notice ? (
        <p className="mt-3 flex items-start gap-1.5 rounded-md border border-mismatch-line bg-mismatch-bg px-2.5 py-2 text-2xs leading-relaxed text-mismatch-fg">
          <TriangleAlert className="mt-0.5 size-3 shrink-0" aria-hidden="true" />
          <span>
            <span className="font-semibold">Update notice:</span> {candidate.update_notice}
          </span>
        </p>
      ) : null}

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {sourceUrl ? (
          <a
            href={sourceUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-9 items-center gap-1.5 rounded-md border border-line-strong bg-surface px-3 text-xs font-medium text-ink transition-colors hover:border-ink-faint hover:bg-canvas focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            <ExternalLink className="size-3.5" aria-hidden="true" />
            View source record
          </a>
        ) : (
          <span className="text-2xs text-ink-muted">No source URL was returned for this record.</span>
        )}

        {variant === "alternate" && onSelect ? (
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => onSelect(candidate)}
            disabled={selectDisabled}
          >
            Select this record
          </Button>
        ) : null}
      </div>
    </article>
  );
}
