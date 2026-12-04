import { useEffect, useState } from "react";
import { Check, PencilLine, RotateCcw, TriangleAlert, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import { InlineAlert } from "@/components/alerts";
import { EmptyState } from "@/components/empty-state";
import { cn } from "@/lib/utils";
import { referenceLabel } from "@/lib/format";
import type { ParseResponse } from "@/types/api";

interface ParsePreviewProps {
  result: ParseResponse;
  stale: boolean;
  disabled?: boolean;
  onApplyText: (text: string) => void;
  onPreviewAgain: () => void;
}

export function ParsePreview({
  result,
  stale,
  disabled = false,
  onApplyText,
  onPreviewAgain,
}: ParsePreviewProps) {
  const [editing, setEditing] = useState(false);
  const [drafts, setDrafts] = useState<string[]>([]);

  useEffect(() => {
    setDrafts(result.parsed_citations.map((citation) => citation.raw_text));
  }, [result]);

  function startEditing() {
    setDrafts(result.parsed_citations.map((citation) => citation.raw_text));
    setEditing(true);
  }

  function applyEdits() {
    const nextText = drafts
      .map((draft) => draft.trim())
      .filter((draft) => draft.length > 0)
      .join("\n\n");
    onApplyText(nextText);
    setEditing(false);
  }

  function removeEntry(index: number) {
    setDrafts(drafts.map((draft, draftIndex) => (draftIndex === index ? "" : draft)));
  }

  const hasNonEmptyDraft = drafts.some((draft) => draft.trim().length > 0);

  const overLimit = result.count > 20;

  return (
    <section aria-labelledby="parse-preview-heading" className="rounded-xl border border-line bg-surface">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-5 py-4">
        <div>
          <h2 id="parse-preview-heading" className="font-serif text-lg font-medium text-ink">
            Parse preview
          </h2>
          <p className="mt-0.5 text-2xs text-ink-muted">
            {result.count} {result.count === 1 ? "entry" : "entries"} detected. Previewing does not
            query scholarly providers and does not save a run.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {editing ? (
            <>
              <Button type="button" variant="ghost" size="sm" onClick={() => setEditing(false)}>
                <X aria-hidden="true" />
                Cancel
              </Button>
              <Button type="button" size="sm" onClick={applyEdits} disabled={!hasNonEmptyDraft}>
                <Check aria-hidden="true" />
                Apply to input
              </Button>
            </>
          ) : (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={startEditing}
              disabled={disabled || result.parsed_citations.length === 0}
            >
              <PencilLine aria-hidden="true" />
              Edit entries
            </Button>
          )}
          <Button type="button" variant="ghost" size="sm" onClick={onPreviewAgain} disabled={disabled}>
            <RotateCcw aria-hidden="true" />
            Preview again
          </Button>
        </div>
      </div>

      <div className="space-y-4 px-5 py-4">
        {stale ? (
          <InlineAlert tone="neutral" title="This preview is out of date">
            The input or extraction settings changed after this preview. Preview again before
            running so the segmentation you see matches the text that will be submitted.
          </InlineAlert>
        ) : null}

        {overLimit ? (
          <InlineAlert tone="warning" title={`This preview found ${result.count} references`}>
            A run accepts at most 20 references. Remove entries or split the bibliography before
            verifying.
          </InlineAlert>
        ) : null}

        {result.warnings.length > 0 ? (
          <InlineAlert tone="warning" title="Parsing warnings" icon={<TriangleAlert className="size-4" />}>
            <ul className="list-disc space-y-1 pl-4">
              {result.warnings.map((warning, index) => (
                <li key={`${warning}-${index}`}>{warning}</li>
              ))}
            </ul>
          </InlineAlert>
        ) : null}

        {result.parsed_citations.length === 0 ? (
          <EmptyState
            compact
            title="No references detected"
            description="The backend did not segment any entries from this text. Edit the bibliography, change the input mode, or try Gemini extraction if it is configured."
            actions={
              <Button type="button" variant="secondary" size="sm" onClick={onPreviewAgain}>
                Preview again
              </Button>
            }
          />
        ) : (
          <ol className="space-y-3">
            {result.parsed_citations.map((citation, index) => (
              <li
                key={`${citation.raw_text.slice(0, 32)}-${index}`}
                className="rounded-lg border border-line bg-canvas/40 px-4 py-3"
              >
                <div className="flex items-start gap-3">
                  <span className="mt-0.5 font-mono text-2xs tabular-nums text-ink-faint">
                    {referenceLabel(index + 1)}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="text-sm font-medium text-ink">
                        {citation.title ?? "No title extracted"}
                      </p>
                      <Badge tone={citation.extraction_method === "gemini_llm" ? "accent" : "neutral"}>
                        {citation.extraction_method === "gemini_llm"
                          ? "Gemini extraction"
                          : "Deterministic extraction"}
                      </Badge>
                      {citation.extraction_warnings.length > 0 ? (
                        <Badge tone="mismatch">
                          <TriangleAlert className="size-3" aria-hidden="true" />
                          {citation.extraction_warnings.length}{" "}
                          {citation.extraction_warnings.length === 1 ? "warning" : "warnings"}
                        </Badge>
                      ) : null}
                    </div>

                    {editing ? (
                      <>
                        <Textarea
                          className="mt-2 min-h-24 bg-surface font-mono text-xs"
                          value={drafts[index] ?? ""}
                          onChange={(event) => {
                            const next = [...drafts];
                            next[index] = event.target.value;
                            setDrafts(next);
                          }}
                          aria-label={`Reference ${index + 1} text`}
                        />
                        {(drafts[index] ?? "").trim().length === 0 ? (
                          <p className="mt-1 text-2xs font-medium text-mismatch-fg">
                            Empty entries are removed when you apply the edits.
                          </p>
                        ) : null}
                      </>
                    ) : (
                      <>
                        <p className="mt-1 text-xs leading-relaxed text-ink-secondary">
                          {citation.authors.length > 0
                            ? citation.authors.join(", ")
                            : "No authors extracted"}
                          {citation.year ? ` · ${citation.year}` : ""}
                          {citation.venue ? ` · ${citation.venue}` : ""}
                        </p>
                        <p className="mt-1.5 line-clamp-3 text-2xs leading-relaxed text-ink-muted">
                          {citation.raw_text}
                        </p>
                      </>
                    )}

                    <div className="mt-2 flex flex-wrap items-center gap-1.5">
                      {citation.doi ? <Badge tone="neutral" className="font-mono">DOI {citation.doi}</Badge> : null}
                      {citation.arxiv_id ? (
                        <Badge tone="neutral" className="font-mono">arXiv {citation.arxiv_id}</Badge>
                      ) : null}
                      {citation.publication_type ? (
                        <Badge tone="neutral">{citation.publication_type}</Badge>
                      ) : null}
                    </div>

                    {citation.extraction_warnings.length > 0 ? (
                      <ul className="mt-2 list-disc space-y-0.5 pl-4 text-2xs leading-relaxed text-mismatch-fg">
                        {citation.extraction_warnings.map((warning, warningIndex) => (
                          <li key={`${warning}-${warningIndex}`}>{warning}</li>
                        ))}
                      </ul>
                    ) : null}

                    {editing ? (
                      <div className="mt-2 flex justify-end">
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => removeEntry(index)}
                          disabled={(drafts[index] ?? "").trim().length === 0}
                          aria-label={`Clear reference ${index + 1}`}
                        >
                          <X aria-hidden="true" />
                          Clear entry
                        </Button>
                      </div>
                    ) : null}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        )}

        {editing ? (
          <p className={cn("text-2xs leading-relaxed text-ink-muted")}>
            Applying edits joins the entries into the input text and replaces what is currently in
            the textarea. The text you submit is stored unchanged with the run. CiteGuard never
            rewrites the original citation that was submitted.
          </p>
        ) : null}
      </div>
    </section>
  );
}
