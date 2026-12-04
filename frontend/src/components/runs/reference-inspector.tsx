import { useEffect, useState, type ReactNode } from "react";
import { Info, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { Sheet } from "@/components/ui/sheet";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label, Textarea } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { InlineAlert } from "@/components/alerts";
import { RequestError } from "@/components/request-error";
import { EmptyState } from "@/components/empty-state";
import { CopyButton } from "@/components/copy-button";
import { StatusBadge, MatchStrengthValue, FlagChip } from "@/components/status-badges";
import { FieldComparisonTable } from "@/components/runs/field-comparison";
import { CandidateCard } from "@/components/runs/candidate-card";
import { ProviderTraces } from "@/components/runs/provider-traces";
import { CorrectionPreview } from "@/components/runs/correction-preview";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useReviewReference } from "@/lib/queries";
import {
  INTEGRITY_FLAG_META,
  PROVIDER_META,
  RESOLUTION_REASON_LABELS,
  VERIFICATION_STATUS_META,
  sortFlagsBySeverity,
} from "@/lib/status";
import { formatScore, referenceLabel, safeHttpUrl } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { CandidateRecord, IntegrityFlag, ReferenceResult } from "@/types/api";

const NOTICE_FLAGS: IntegrityFlag[] = [
  "retraction_notice",
  "correction_notice",
  "expression_of_concern",
  "preprint_only",
  "preprint_vs_published",
];

function noticeTone(flag: IntegrityFlag): "critical" | "warning" | "info" {
  if (flag === "retraction_notice") return "critical";
  if (flag === "preprint_only" || flag === "preprint_vs_published") return "info";
  return "warning";
}

function InspectorSection({
  title,
  description,
  children,
  first = false,
}: {
  title: string;
  description?: string;
  children: ReactNode;
  first?: boolean;
}) {
  const id = `inspector-${title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
  return (
    <section
      aria-labelledby={id}
      className={cn(!first && "border-t border-line pt-6", first && "pt-0")}
    >
      <h3 id={id} className="font-serif text-lg font-medium tracking-[-0.01em] text-ink">
        {title}
      </h3>
      {description ? (
        <p className="mt-1 text-2xs leading-relaxed text-ink-muted">{description}</p>
      ) : null}
      <div className="mt-3">{children}</div>
    </section>
  );
}

function NoticeBanners({ result }: { result: ReferenceResult }) {
  const noticeFlags = result.flags.filter((flag) => NOTICE_FLAGS.includes(flag));
  if (noticeFlags.length === 0) return null;

  const candidates = [result.selected_candidate, ...result.alternate_candidates].filter(
    (candidate): candidate is CandidateRecord => candidate !== null,
  );

  return (
    <div className="space-y-2.5">
      {noticeFlags.map((flag) => {
        const meta = INTEGRITY_FLAG_META[flag];
        const related = candidates.filter(
          (candidate) =>
            candidate.is_retracted === true ||
            Boolean(candidate.update_notice) ||
            candidate.candidate_id === result.selected_candidate?.candidate_id,
        );
        const tone = noticeTone(flag);

        return (
          <InlineAlert
            key={flag}
            tone={tone}
            title={meta.label}
            icon={tone === "critical" ? <ShieldAlert className="size-4" /> : undefined}
          >
            <p>{meta.description}</p>
            {related.length > 0 ? (
              <ul className="mt-2 space-y-1">
                {related.slice(0, 3).map((candidate) => {
                  const url = safeHttpUrl(candidate.url);
                  return (
                    <li key={candidate.candidate_id} className="flex flex-wrap items-center gap-2">
                      <span className="font-medium text-ink">{candidate.title}</span>
                      <span className="text-ink-muted">({PROVIDER_META[candidate.provider].label})</span>
                      {url ? (
                        <a
                          href={url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-medium text-accent underline underline-offset-2"
                        >
                          Open source record
                        </a>
                      ) : null}
                      {candidate.update_notice ? (
                        <span className="text-ink-secondary">{candidate.update_notice}</span>
                      ) : null}
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p className="mt-2">
                The backend flagged this, but no evidence URL or update notice was returned with the
                result. Inspect the candidate records and provider traces before drawing a
                conclusion.
              </p>
            )}
          </InlineAlert>
        );
      })}
    </div>
  );
}

interface ReferenceInspectorProps {
  runId: string;
  result: ReferenceResult;
  open: boolean;
  onClose: () => void;
}

export function ReferenceInspector({ runId, result, open, onClose }: ReferenceInspectorProps) {
  const reviewMutation = useReviewReference(runId, result.ref_id);
  const [reviewed, setReviewed] = useState(result.human_reviewed);
  const [note, setNote] = useState(result.human_note ?? "");
  const [mutationError, setMutationError] = useState<unknown>(null);
  const [selectTarget, setSelectTarget] = useState<CandidateRecord | null>(null);

  useEffect(() => {
    setReviewed(result.human_reviewed);
    setNote(result.human_note ?? "");
    setMutationError(null);
  }, [result.ref_id, result.human_reviewed, result.human_note]);

  const normalizedNote = note.trim().length > 0 ? note.trim() : null;
  const hasChanges =
    reviewed !== result.human_reviewed || normalizedNote !== result.human_note;

  const otherFlags = sortFlagsBySeverity(result.flags.filter((flag) => !NOTICE_FLAGS.includes(flag)));
  const alternates = result.alternate_candidates.filter(
    (candidate) => candidate.candidate_id !== result.selected_candidate?.candidate_id,
  );
  const isMutating = reviewMutation.isPending;
  const meta = VERIFICATION_STATUS_META[result.status];

  function saveReview() {
    setMutationError(null);
    reviewMutation.mutate(
      {
        human_reviewed: reviewed,
        human_note: normalizedNote,
        selected_candidate_id: result.selected_candidate_id,
      },
      {
        onSuccess: () => toast.success("Review saved", { description: "The review event was stored with this reference." }),
        onError: (error) => setMutationError(error),
      },
    );
  }

  function confirmSelection() {
    if (!selectTarget) return;
    setMutationError(null);
    reviewMutation.mutate(
      {
        human_reviewed: reviewed,
        human_note: normalizedNote,
        selected_candidate_id: selectTarget.candidate_id,
      },
      {
        onSuccess: () => {
          setSelectTarget(null);
          toast.success("Record selected", {
            description:
              "The backend recomputed field comparisons and status using this record. The original citation is unchanged.",
          });
        },
        onError: (error) => setMutationError(error),
      },
    );
  }

  const footer = (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div className="text-2xs leading-relaxed text-ink-muted">
        {hasChanges ? (
          <span className="font-medium text-mismatch-fg">Unsaved review changes</span>
        ) : result.human_reviewed ? (
          <span className="font-medium text-verified-fg">Saved as human reviewed</span>
        ) : (
          "No human review saved"
        )}
      </div>
      <div className="flex items-center gap-2">
        <Button type="button" variant="secondary" onClick={onClose}>
          Close
        </Button>
        <Button
          type="button"
          onClick={saveReview}
          disabled={!hasChanges || isMutating}
          isLoading={isMutating && !selectTarget}
        >
          Save review
        </Button>
      </div>
    </div>
  );

  return (
    <>
      <Sheet
        open={open}
        onOpenChange={(next) => {
          if (!next) onClose();
        }}
        title={`Reference ${referenceLabel(result.index)}`}
        description="Submitted citation, retrieved records, field comparisons and provider traces."
        footer={footer}
      >
        <div className="space-y-6 px-5 py-6 sm:px-7">
          <div className="rounded-xl border border-line bg-canvas/50 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={result.status} />
              <Badge tone={result.human_reviewed ? "accent" : "neutral"}>
                {result.human_reviewed ? "Human reviewed" : "Awaiting human review"}
              </Badge>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-ink-secondary">{meta.definition}</p>

            <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 border-t border-line pt-3 text-2xs">
              <div>
                <dt className="font-medium text-ink-muted">Resolution reason</dt>
                <dd className="mt-0.5 text-ink">{RESOLUTION_REASON_LABELS[result.resolution_reason]}</dd>
              </div>
              <div>
                <dt className="font-medium text-ink-muted">Match strength</dt>
                <dd className="mt-0.5">
                  <MatchStrengthValue strength={result.match_strength} />
                </dd>
              </div>
              <div>
                <dt className="font-medium text-ink-muted">Ranking score</dt>
                <dd className="mt-0.5 inline-flex items-center gap-1 tabular-nums text-ink">
                  {formatScore(result.match_score)}
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <button
                        type="button"
                        className="inline-flex size-4 items-center justify-center rounded-full text-ink-muted hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                        aria-label="About the ranking score"
                      >
                        <Info className="size-3" aria-hidden="true" />
                      </button>
                    </TooltipTrigger>
                    <TooltipContent>
                      A heuristic ranking value, not a calibrated probability. A higher score does
                      not mean a higher chance that the citation is correct.
                    </TooltipContent>
                  </Tooltip>
                </dd>
              </div>
              <div>
                <dt className="font-medium text-ink-muted">Provider traces</dt>
                <dd className="mt-0.5 text-ink">
                  {result.provider_traces.length}{" "}
                  {result.provider_traces.length === 1 ? "source" : "sources"}
                </dd>
              </div>
            </dl>
          </div>

          <NoticeBanners result={result} />

          <InspectorSection
            title="What the engine established"
            description="The explanation is returned by the backend for this fixed result."
            first
          >
            <p className="whitespace-pre-wrap rounded-lg border border-parchment-line bg-parchment p-4 text-sm leading-relaxed text-ink">
              {result.explanation}
            </p>
          </InspectorSection>

          <InspectorSection
            title="Submitted citation"
            description="Stored unchanged. CiteGuard never rewrites the original text."
          >
            <div className="rounded-lg border border-line bg-canvas/60 p-4">
              <p className="raw-citation text-sm">{result.raw_text}</p>
              <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-line pt-3">
                <CopyButton
                  text={result.raw_text}
                  label="Copy citation"
                  successMessage="Original citation copied"
                  variant="ghost"
                  size="sm"
                />
                <span className="text-2xs text-ink-muted">
                  Raw text as submitted with the run.
                </span>
              </div>
            </div>
          </InspectorSection>

          <InspectorSection
            title="Integrity flags"
            description="These flags are independent of the primary identity status."
          >
            {otherFlags.length > 0 ? (
              <ul className="space-y-2">
                {otherFlags.map((flag) => (
                  <li key={flag} className="flex flex-wrap items-start gap-2">
                    <FlagChip flag={flag} />
                    <span className="min-w-0 flex-1 text-2xs leading-relaxed text-ink-secondary">
                      {INTEGRITY_FLAG_META[flag].description}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="rounded-lg border border-line bg-canvas/50 px-4 py-3 text-xs text-ink-muted">
                No additional integrity flags were returned. Notice flags, when present, appear above
                this section.
              </p>
            )}
          </InspectorSection>

          <InspectorSection
            title="Field comparison"
            description="Submitted values beside the selected record. Similarity values are heuristic text comparisons, not probabilities."
          >
            <FieldComparisonTable diffs={result.field_diffs} />
          </InspectorSection>

          <InspectorSection
            title="Candidate records"
            description="Each record is a snapshot from the provider at retrieval time."
          >
            <div className="space-y-3">
              {result.selected_candidate ? (
                <CandidateCard candidate={result.selected_candidate} variant="selected" />
              ) : (
                <EmptyState
                  compact
                  title="No record was selected"
                  description="The deterministic engine did not select a candidate. Check the provider traces for which sources responded, timed out or returned no match."
                />
              )}

              {result.selected_candidate_id && !result.selected_candidate ? (
                <InlineAlert tone="warning" title="Selected candidate was not returned">
                  This result references a selected candidate ID, but the stored candidate record is
                  missing from the response. Reload the audit before relying on the selection.
                </InlineAlert>
              ) : null}

              {alternates.length > 0 ? (
                <div className="pt-2">
                  <h4 className="text-xs font-semibold text-ink">Alternate candidates</h4>
                  <p className="mt-1 text-2xs leading-relaxed text-ink-muted">
                    Selecting an alternate asks the backend to recompute field comparisons and status
                    using that record. It never edits the original citation.
                  </p>
                  <div className="mt-2 space-y-3">
                    {alternates.map((candidate) => (
                      <CandidateCard
                        key={candidate.candidate_id}
                        candidate={candidate}
                        variant="alternate"
                        onSelect={(candidate) => {
                          setMutationError(null);
                          setSelectTarget(candidate);
                        }}
                        selectDisabled={isMutating}
                      />
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          </InspectorSection>

          <InspectorSection
            title="Provider traces"
            description="Every source that was queried, skipped, timed out, or rate limited during this run."
          >
            <ProviderTraces traces={result.provider_traces} />
          </InspectorSection>

          <InspectorSection
            title="Correction preview"
            description="Generated by the backend only when the evidence supports a safe correction."
          >
            <CorrectionPreview citations={result.corrected_citations} rawText={result.raw_text} />
          </InspectorSection>

          <InspectorSection
            title="Human review"
            description="Review events are stored by the backend and do not alter the retrieved evidence."
          >
            <div className="rounded-lg border border-line p-4">
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <label htmlFor="human-reviewed" className="text-xs font-semibold text-ink">
                    Mark this reference as human reviewed
                  </label>
                  <p className="mt-1 text-2xs leading-relaxed text-ink-muted">
                    A review documents a human decision. It does not change the original citation,
                    the candidate snapshot or the provider evidence.
                  </p>
                </div>
                <Switch
                  id="human-reviewed"
                  checked={reviewed}
                  onCheckedChange={setReviewed}
                  disabled={isMutating}
                />
              </div>

              <div className="mt-4">
                <Label htmlFor="review-note">Reviewer note</Label>
                <Textarea
                  id="review-note"
                  className="mt-1.5"
                  rows={4}
                  placeholder="e.g. The intended record is the arXiv preprint version."
                  value={note}
                  onChange={(event) => setNote(event.target.value)}
                  disabled={isMutating}
                  aria-describedby="review-note-hint"
                />
                <p id="review-note-hint" className="mt-1.5 text-2xs leading-relaxed text-ink-muted">
                  Saved with this reference as a review event. {note.trim().length} characters.
                </p>
              </div>

              {mutationError ? (
                <RequestError error={mutationError} compact className="mt-3" />
              ) : null}
            </div>
            {result.human_note ? (
              <div className="mt-3 rounded-lg border border-line bg-canvas/50 px-4 py-3">
                <p className="text-2xs font-semibold text-ink">Previously saved note</p>
                <p className="mt-1 whitespace-pre-wrap text-xs leading-relaxed text-ink-secondary">
                  {result.human_note}
                </p>
              </div>
            ) : null}
          </InspectorSection>

          <div className="border-t border-line pt-4">
            <p className="text-2xs leading-relaxed text-ink-muted">
              A no-match is not an error and is not evidence that the work does not exist. Provider
              traces record what happened during this run, not a promise about future availability.
            </p>
          </div>
        </div>
      </Sheet>

      <Dialog
        open={selectTarget !== null}
        onOpenChange={(next) => {
          if (!next) setSelectTarget(null);
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Select this record as the evidence?</DialogTitle>
            <DialogDescription>
              The backend will recompute field comparisons and the deterministic status using this
              record. Your current review state and note are saved with the selection. The original
              citation is not changed.
            </DialogDescription>
          </DialogHeader>

          {selectTarget ? (
            <div className="rounded-lg border border-line bg-canvas/50 p-3">
              <p className="text-sm font-medium text-ink">{selectTarget.title}</p>
              <p className="mt-1 text-2xs text-ink-secondary">
                {selectTarget.provider} · {selectTarget.year ?? "Year not supplied"} ·{" "}
                {selectTarget.authors.slice(0, 3).join(", ") || "No authors listed"}
              </p>
              <p className="mt-1 break-all font-mono text-2xs text-ink-muted">
                {selectTarget.source_record_id}
              </p>
            </div>
          ) : null}

          {mutationError ? <RequestError error={mutationError} compact /> : null}

          <DialogFooter>
            <Button type="button" variant="secondary" onClick={() => setSelectTarget(null)}>
              Cancel
            </Button>
            <Button type="button" onClick={confirmSelection} isLoading={isMutating}>
              Select record
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

    </>
  );
}
