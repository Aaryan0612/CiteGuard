import { useMemo, useState } from "react";
import { FlaskConical, Info, Play, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { FieldHint, Label, Textarea } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { InlineAlert } from "@/components/alerts";
import { RequestError } from "@/components/request-error";
import { EmptyState } from "@/components/empty-state";
import { PromptTemplateLibrary } from "@/components/prompts/prompt-template-library";
import { PromptComparisonPanel } from "@/components/prompts/prompt-comparison-panel";
import { useComparePrompts, useHealth } from "@/lib/queries";
import { ApiError } from "@/lib/api";
import { formatCount } from "@/lib/format";
import { cn } from "@/lib/utils";

const MAX_CHARACTERS = 30_000;

export function PromptLabPage() {
  const healthQuery = useHealth();
  const compareMutation = useComparePrompts();
  const [rawText, setRawText] = useState("");
  const [dryRun, setDryRun] = useState(true);
  const [submitError, setSubmitError] = useState<unknown>(null);
  const [comparedText, setComparedText] = useState<string | null>(null);

  const tooLong = rawText.length > MAX_CHARACTERS;
  const llmAvailable = healthQuery.data?.llm_available;
  const liveUnavailable = !dryRun && llmAvailable === false;
  const liveUnknown = !dryRun && (healthQuery.isPending || healthQuery.isError);
  const isPending = compareMutation.isPending;

  const blocker = useMemo(() => {
    if (!rawText.trim()) return "Add at least one reference to compare.";
    if (tooLong) return `Reduce the input to ${MAX_CHARACTERS.toLocaleString()} characters or fewer.`;
    if (liveUnavailable)
      return "Live comparison needs Gemini on the backend. Switch to dry run or configure the key.";
    return null;
  }, [rawText, tooLong, liveUnavailable]);

  const results = compareMutation.data;
  const resultsAreStale = Boolean(results && comparedText !== rawText);
  const geminiBadge = healthQuery.isPending
    ? { label: "Checking Gemini", tone: "neutral" as const }
    : healthQuery.isError
      ? { label: "Gemini status unknown", tone: "neutral" as const }
      : llmAvailable
        ? { label: "Gemini configured", tone: "verified" as const }
        : { label: "Gemini not configured", tone: "neutral" as const };

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);
    if (blocker) return;

    compareMutation.mutate(
      { raw_text: rawText, dry_run: dryRun },
      {
        onSuccess: () => {
          setComparedText(rawText);
        },
        onError: (error) => {
          setSubmitError(error);
        },
      },
    );
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Prompt Lab"
        description={
          <>
            An educational experiment, not a verification path. The same references are sent
            through three progressively engineered prompts so their behaviour can be compared. The
            deterministic engine still owns every stored production status.
          </>
        }
        meta={
          <Badge tone="neutral">
            <FlaskConical className="size-3" aria-hidden="true" />
            Case Study 33 experiment
          </Badge>
        }
      />

      <InlineAlert tone="info" title="Read the advisory results as observations, not verdicts">
        Model output can be useful for studying prompt behaviour, but it is not scholarly evidence.
        A live verdict never replaces the deterministic status, and a dry run calls no model at all.
        Prompt Lab results are labelled separately from stored audits.
      </InlineAlert>

      <form onSubmit={handleSubmit} aria-busy={isPending}>
        <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
          <Card className="min-w-0">
            <CardContent className="space-y-5">
              <div>
                <div className="flex flex-wrap items-end justify-between gap-2">
                  <Label htmlFor="prompt-references">References to compare</Label>
                  <span
                    className={cn(
                      "font-mono text-2xs tabular-nums",
                      tooLong ? "font-medium text-retraction-fg" : "text-ink-muted",
                    )}
                  >
                    {formatCount(rawText.length)} / {formatCount(MAX_CHARACTERS)}
                  </span>
                </div>
                <Textarea
                  id="prompt-references"
                  className="mt-1.5 min-h-[12rem] text-sm"
                  rows={8}
                  placeholder={
                    "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems."
                  }
                  value={rawText}
                  onChange={(event) => setRawText(event.target.value)}
                  disabled={isPending}
                  aria-invalid={tooLong}
                  aria-describedby="prompt-references-hint"
                />
                <FieldHint id="prompt-references-hint" className="mt-1.5">
                  The backend compares up to five references per request. Additional entries may be
                  ignored. Maximum 30,000 characters. The text is sent as submitted.
                </FieldHint>
                {tooLong ? (
                  <p role="alert" className="mt-1.5 text-2xs font-medium text-retraction-fg">
                    The input is {formatCount(rawText.length - MAX_CHARACTERS)} characters over the
                    limit.
                  </p>
                ) : null}
              </div>

              <div className="rounded-lg border border-line bg-canvas/50 px-4 py-3">
                <p className="text-xs font-semibold text-ink">What this experiment does</p>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-2xs leading-relaxed text-ink-secondary">
                  <li>Retrieves scholarly records with the backend's configured providers.</li>
                  <li>
                    Renders the V1, V2 and V3 prompts against the same references and retrieved
                    records.
                  </li>
                  <li>
                    A dry run returns the prompt text and evidence only. A live run also returns raw
                    model output, schema validity and latency.
                  </li>
                  <li>
                    Final product status in the results matrix is always the deterministic engine's
                    result.
                  </li>
                </ul>
              </div>
            </CardContent>
          </Card>

          <aside className="min-w-0 lg:sticky lg:top-24">
            <Card>
              <CardContent className="space-y-5">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <label htmlFor="dry-run" className="text-xs font-semibold text-ink">
                      Dry run
                    </label>
                    <p id="dry-run-description" className="mt-1 text-2xs leading-relaxed text-ink-muted">
                      {dryRun
                        ? "Renders the prompts and retrieves scholarly records without calling an LLM. No Gemini key is required."
                        : "Calls Gemini for all three prompt versions. Requires a backend key. Output remains advisory."}
                    </p>
                  </div>
                  <Switch
                    id="dry-run"
                    checked={dryRun}
                    onCheckedChange={setDryRun}
                    disabled={isPending}
                    aria-describedby="dry-run-description"
                  />
                </div>

                <div className="flex items-center justify-between gap-2 border-t border-line pt-4">
                  <span className="text-2xs text-ink-muted">Model provider</span>
                  <Badge tone={geminiBadge.tone}>{geminiBadge.label}</Badge>
                </div>

                {liveUnknown ? (
                  <p className="flex items-start gap-1.5 text-2xs leading-relaxed text-ink-muted">
                    <Info className="mt-0.5 size-3 shrink-0" aria-hidden="true" />
                    Gemini availability could not be confirmed. A live request will return a clear
                    error if the backend is not configured.
                  </p>
                ) : null}

                {liveUnavailable ? (
                  <InlineAlert
                    tone="warning"
                    title="Live mode is unavailable"
                    actions={
                      <Button type="button" variant="secondary" size="sm" onClick={() => setDryRun(true)}>
                        Switch to dry run
                      </Button>
                    }
                  >
                    The backend reports that Gemini is not configured. Dry run still renders all
                    three prompts and shows the retrieved scholarly records.
                  </InlineAlert>
                ) : null}

                {submitError ? (
                  <RequestError error={submitError} compact />
                ) : null}

                <Button
                  type="submit"
                  size="lg"
                  className="w-full"
                  disabled={Boolean(blocker) || isPending}
                  isLoading={isPending}
                >
                  {isPending ? "Running comparison…" : (
                    <>
                      <Play aria-hidden="true" />
                      {dryRun ? "Run dry run" : "Run live comparison"}
                    </>
                  )}
                </Button>
                {blocker ? (
                  <p className="text-2xs leading-relaxed text-ink-muted">{blocker}</p>
                ) : (
                  <p className="text-2xs leading-relaxed text-ink-muted">
                    {dryRun
                      ? "No model call and no API key required. Provider retrieval still happens."
                      : "Live output is advisory and is not written into stored verification statuses."}
                  </p>
                )}

                <div className="border-t border-line pt-4">
                  <div className="flex items-start gap-2">
                    <ShieldCheck className="mt-0.5 size-3.5 shrink-0 text-ink-muted" aria-hidden="true" />
                    <p className="text-2xs leading-relaxed text-ink-muted">
                      The lab does not override the deterministic engine. A model verdict that
                      matches the stored status is still only an advisory observation.
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </aside>
        </div>
      </form>

      {results ? (
        <div className="space-y-4">
          {resultsAreStale ? (
            <InlineAlert tone="neutral" title="These results are for the previous input">
              The textarea changed after this comparison ran. Run the experiment again to see results
              for the current text.
            </InlineAlert>
          ) : null}
          <PromptComparisonPanel response={results} />
        </div>
      ) : (
        <EmptyState
          icon={<FlaskConical className="size-5" aria-hidden="true" />}
          title="No comparison has been run yet"
          description="Run a dry run to render all three prompts and retrieve scholarly context without an API key. The results will show the exact prompt text, the retrieved records and the deterministic status side by side."
        />
      )}

      <PromptTemplateLibrary />

      {submitError instanceof ApiError && submitError.status === 503 && !dryRun ? (
        <p className="text-2xs text-ink-muted">
          Tip: dry run renders the same prompts without a model. Switch the dry-run control on to
          continue without Gemini.
        </p>
      ) : null}
    </div>
  );
}
