import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  CircleHelp,
  FlaskConical,
  History,
  Loader2,
  Play,
  ShieldCheck,
  TableProperties,
} from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Button, buttonVariants } from "@/components/ui/button";
import { FieldError, FieldHint, Input, Label, Textarea } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { RequestError } from "@/components/request-error";
import { Skeleton } from "@/components/ui/skeleton";
import { SegmentedControl } from "@/components/verify/segmented-control";
import { ParsePreview } from "@/components/verify/parse-preview";
import { ProviderSelector } from "@/components/verify/provider-selector";
import { useHealth, useParseReferences, useSamples, useVerifyReferences } from "@/lib/queries";
import { formatCount, pluralize } from "@/lib/format";
import { INPUT_MODE_META, PROVIDER_META } from "@/lib/status";
import { cn } from "@/lib/utils";
import type {
  InputMode,
  ParseResponse,
  ProviderName,
  SampleSet,
} from "@/types/api";

const MAX_CHARACTERS = 30_000;
const MAX_REFERENCES = 20;
const DEFAULT_PROVIDERS: ProviderName[] = ["crossref", "openalex"];

const INPUT_MODE_OPTIONS: Array<{ value: InputMode; label: string }> = [
  { value: "auto", label: "Auto" },
  { value: "raw_list", label: "Bibliography" },
  { value: "doi", label: "DOI" },
  { value: "title", label: "Title" },
  { value: "bibtex", label: "BibTeX" },
];

export function VerifyPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const samplesQuery = useSamples();
  const healthQuery = useHealth();
  const parseMutation = useParseReferences();
  const verifyMutation = useVerifyReferences();

  const [label, setLabel] = useState("");
  const [inputMode, setInputMode] = useState<InputMode>("auto");
  const [rawText, setRawText] = useState("");
  const [useLlm, setUseLlm] = useState(false);
  const [selectedProviders, setSelectedProviders] = useState<ProviderName[]>(DEFAULT_PROVIDERS);
  const [preview, setPreview] = useState<ParseResponse | null>(null);
  const [previewSignature, setPreviewSignature] = useState<string | null>(null);
  const [parseError, setParseError] = useState<unknown>(null);
  const [submitError, setSubmitError] = useState<unknown>(null);
  const [loadedSampleId, setLoadedSampleId] = useState<string | null>(null);
  const appliedSampleRef = useRef<string | null>(null);

  const signature = JSON.stringify([rawText, inputMode, useLlm]);
  const previewStale = preview !== null && previewSignature !== signature;
  const tooLong = rawText.length > MAX_CHARACTERS;
  const llmAvailable = healthQuery.data?.llm_available === true;

  useEffect(() => {
    if (healthQuery.data && !healthQuery.data.llm_available) {
      setUseLlm(false);
    }
  }, [healthQuery.data]);

  const loadSample = (sample: SampleSet) => {
    setRawText(sample.raw_text);
    setLabel((current) => (current.trim().length === 0 ? sample.name : current));
    setLoadedSampleId(sample.id);
    setPreview(null);
    setPreviewSignature(null);
    setParseError(null);
    setSubmitError(null);
    toast.success("Sample set loaded", {
      description: `${sample.name}. This is sample input supplied by the backend, not a stored result.`,
    });
  };

  useEffect(() => {
    const requested = searchParams.get("sample");
    if (!requested || !samplesQuery.data) return;
    if (appliedSampleRef.current === requested) return;

    const sets = samplesQuery.data.sets;
    const sample =
      requested === "first" ? sets[0] : sets.find((item) => item.id === requested) ?? null;

    if (!sample) {
      appliedSampleRef.current = requested;
      toast.error("Sample set not found", {
        description: `The backend did not return a sample set for "${requested}". Choose one from the list below.`,
      });
    } else {
      appliedSampleRef.current = requested;
      loadSample(sample);
    }

    const next = new URLSearchParams(searchParams);
    next.delete("sample");
    setSearchParams(next, { replace: true });
  }, [samplesQuery.data, searchParams, setSearchParams]);

  function toggleProvider(provider: ProviderName) {
    setSelectedProviders((current) => {
      if (current.includes(provider)) return current.filter((item) => item !== provider);
      return [...current, provider].sort(
        (a, b) =>
          ["crossref", "openalex", "arxiv", "semantic_scholar"].indexOf(a) -
          ["crossref", "openalex", "arxiv", "semantic_scholar"].indexOf(b),
      );
    });
  }

  function handlePreview() {
    if (!rawText.trim() || tooLong) return;
    const payloadSignature = JSON.stringify([rawText, inputMode, useLlm]);
    setParseError(null);
    parseMutation.mutate(
      {
        raw_text: rawText,
        input_mode: inputMode,
        use_llm_extraction: llmAvailable && useLlm,
      },
      {
        onSuccess: (data) => {
          setPreview(data);
          setPreviewSignature(payloadSignature);
        },
        onError: (error) => {
          setParseError(error);
        },
      },
    );
  }

  function handleApplyText(text: string) {
    setRawText(text);
    setLoadedSampleId(null);
    toast.info("Input updated", {
      description: "Preview the input again before running verification.",
    });
  }

  const previewBlockingReason = useMemo(() => {
    if (!preview || previewStale) return null;
    if (preview.count === 0) {
      return "The preview detected no references. Edit the input, or choose a different input mode.";
    }
    if (preview.count > MAX_REFERENCES) {
      return `The preview detected ${preview.count} references. A run accepts at most ${MAX_REFERENCES}.`;
    }
    return null;
  }, [preview, previewStale]);

  const blocker = useMemo(() => {
    if (!label.trim()) return "Add a run label so this audit is findable in History.";
    if (!rawText.trim()) return "Paste at least one reference to continue.";
    if (tooLong) return `Reduce the input to ${MAX_CHARACTERS.toLocaleString()} characters or fewer.`;
    if (selectedProviders.length === 0) return "Select at least one scholarly provider.";
    if (previewBlockingReason) return previewBlockingReason;
    return null;
  }, [label, rawText, tooLong, selectedProviders.length, previewBlockingReason]);

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);
    if (blocker) return;

    verifyMutation.mutate(
      {
        label: label.trim(),
        raw_text: rawText,
        input_mode: inputMode,
        use_llm_extraction: llmAvailable && useLlm,
        providers: selectedProviders,
      },
      {
        onSuccess: (run) => {
          toast.success("Verification completed", {
            description: `${run.stats.total} ${pluralize(run.stats.total, "reference")} audited. Opening the evidence matrix.`,
          });
          navigate(`/runs/${encodeURIComponent(run.run_id)}`);
        },
        onError: (error) => {
          setSubmitError(error);
        },
      },
    );
  }

  const sampleSets = samplesQuery.data?.sets ?? [];
  const isSubmitting = verifyMutation.isPending;
  const formDisabled = isSubmitting;

  return (
    <div className="space-y-8">
      <PageHeader
        title="New verification"
        description={
          <>
            Paste a bibliography, a DOI, a title or BibTeX. CiteGuard extracts each entry, queries
            the scholarly sources you choose, and returns the field comparisons and provider traces
            behind every status.
          </>
        }
        actions={
          <Link
            to="/history"
            className={cn(buttonVariants({ variant: "secondary", size: "default" }))}
          >
            <History aria-hidden="true" />
            Open history
          </Link>
        }
      />

      <form onSubmit={handleSubmit} aria-busy={isSubmitting}>
        <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,1fr)_360px]">
          <div className="min-w-0 space-y-6">
            <Card>
              <CardContent className="space-y-6">
                <div>
                  <Label htmlFor="run-label">Run label</Label>
                  <Input
                    id="run-label"
                    className="mt-1.5"
                    placeholder="e.g. AI assignment bibliography, March draft"
                    value={label}
                    onChange={(event) => setLabel(event.target.value)}
                    disabled={formDisabled}
                    aria-describedby="run-label-hint"
                    autoComplete="off"
                  />
                  <FieldHint id="run-label-hint" className="mt-1.5">
                    Stored with the run and shown in History. A label is required so audits are
                    findable later.
                  </FieldHint>
                </div>

                <div>
                  <Label id="input-mode-label">Input mode</Label>
                  <div className="mt-1.5">
                    <SegmentedControl
                      options={INPUT_MODE_OPTIONS}
                      value={inputMode}
                      onChange={(value) => setInputMode(value)}
                      ariaLabel="Input mode"
                      disabled={formDisabled}
                    />
                  </div>
                  <FieldHint className="mt-2">{INPUT_MODE_META[inputMode].hint}</FieldHint>
                </div>

                <div>
                  <div className="flex flex-wrap items-end justify-between gap-2">
                    <Label htmlFor="raw-text">References</Label>
                    <span
                      className={cn(
                        "font-mono text-2xs tabular-nums",
                        tooLong ? "font-medium text-retraction-fg" : "text-ink-muted",
                      )}
                    >
                      {formatCount(rawText.length)} / {formatCount(MAX_CHARACTERS)} characters
                    </span>
                  </div>
                  <Textarea
                    id="raw-text"
                    className="mt-1.5 min-h-[15rem] text-sm"
                    rows={11}
                    placeholder={
                      "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems.\n\nDevlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. NAACL."
                    }
                    value={rawText}
                    onChange={(event) => {
                      setRawText(event.target.value);
                      setLoadedSampleId(null);
                    }}
                    disabled={formDisabled}
                    aria-invalid={tooLong}
                    aria-describedby="raw-text-hint raw-text-count"
                  />
                  <div className="mt-1.5 flex flex-wrap items-start justify-between gap-2">
                    <FieldHint id="raw-text-hint">
                      Up to {MAX_REFERENCES} references per run. The text you submit is preserved
                      unchanged in the stored run.
                    </FieldHint>
                    <span id="raw-text-count" className="sr-only">
                      {rawText.length} of {MAX_CHARACTERS} characters used.
                    </span>
                  </div>
                  {tooLong ? (
                    <FieldError className="mt-1.5">
                      The input is {formatCount(rawText.length - MAX_CHARACTERS)} characters over the
                      30,000 character limit. Shorten it before running.
                    </FieldError>
                  ) : null}
                </div>

                <div className="flex flex-wrap items-center gap-2.5 border-t border-line pt-5">
                  <Button
                    type="button"
                    variant="secondary"
                    onClick={handlePreview}
                    disabled={!rawText.trim() || tooLong || parseMutation.isPending || formDisabled}
                    isLoading={parseMutation.isPending}
                  >
                    {parseMutation.isPending ? "Parsing…" : "Preview parsed entries"}
                  </Button>
                  <span className="text-2xs text-ink-muted">
                    Preview is free: it does not query scholarly providers.
                  </span>
                </div>
                {parseError ? (
                  <RequestError error={parseError} onRetry={handlePreview} compact />
                ) : null}
              </CardContent>
            </Card>

            <section aria-labelledby="samples-heading" className="rounded-xl border border-line bg-surface">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-line px-5 py-4">
                <div>
                  <h2 id="samples-heading" className="font-serif text-lg font-medium text-ink">
                    Sample sets
                  </h2>
                  <p className="mt-0.5 text-2xs leading-relaxed text-ink-muted">
                    Supplied by the backend from the Case Study 33 sample data. They are sample
                    inputs, not stored results.
                  </p>
                </div>
                <Badge tone="neutral">
                  <FlaskConical className="size-3" aria-hidden="true" />
                  Backend samples
                </Badge>
              </div>
              <div className="px-5 py-4">
                {samplesQuery.isPending ? (
                  <div className="grid gap-2 sm:grid-cols-2">
                    {Array.from({ length: 4 }).map((_, index) => (
                      <div key={index} className="space-y-2 rounded-lg border border-line p-3">
                        <Skeleton className="h-3.5 w-32" />
                        <Skeleton className="h-2.5 w-full" />
                      </div>
                    ))}
                  </div>
                ) : samplesQuery.isError ? (
                  <RequestError
                    error={samplesQuery.error}
                    onRetry={() => samplesQuery.refetch()}
                    compact
                  />
                ) : sampleSets.length === 0 ? (
                  <p className="text-xs leading-relaxed text-ink-muted">
                    The backend returned no sample sets. Paste a reference manually instead.
                  </p>
                ) : (
                  <ul className="grid gap-2 sm:grid-cols-2">
                    {sampleSets.map((sample) => (
                      <li key={sample.id}>
                        <button
                          type="button"
                          onClick={() => loadSample(sample)}
                          disabled={formDisabled}
                          aria-pressed={loadedSampleId === sample.id}
                          className={cn(
                            "h-full w-full rounded-lg border px-3 py-3 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface disabled:cursor-not-allowed disabled:opacity-60",
                            loadedSampleId === sample.id
                              ? "border-accent-line bg-accent-soft"
                              : "border-line bg-surface hover:bg-canvas/70",
                          )}
                        >
                          <span className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-ink">{sample.name}</span>
                            {loadedSampleId === sample.id ? (
                              <span className="text-2xs font-medium text-accent">Loaded</span>
                            ) : null}
                          </span>
                          <span className="mt-1 block text-2xs leading-relaxed text-ink-muted">
                            {sample.description}
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </section>

            {preview ? (
              <ParsePreview
                result={preview}
                stale={previewStale}
                disabled={formDisabled}
                onApplyText={handleApplyText}
                onPreviewAgain={handlePreview}
              />
            ) : null}

            <div className="rounded-xl border border-line bg-canvas px-5 py-4">
              <div className="flex gap-3">
                <TableProperties className="mt-0.5 size-4 shrink-0 text-ink-muted" aria-hidden="true" />
                <div>
                  <p className="text-xs font-semibold text-ink">What the run will store</p>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-2xs leading-relaxed text-ink-secondary">
                    <li>The raw citation text you submitted, unchanged.</li>
                    <li>Every candidate record snapshot, provider trace and field comparison.</li>
                    <li>The deterministic status, resolution reason, match strength and integrity flags.</li>
                    <li>Any human review note or alternate-candidate selection you make later.</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>

          <aside className="min-w-0 lg:sticky lg:top-24">
            <Card>
              <CardContent className="space-y-6">
                <ProviderSelector
                  selected={selectedProviders}
                  onToggle={toggleProvider}
                  health={healthQuery.data}
                  healthPending={healthQuery.isPending}
                  healthError={healthQuery.isError}
                  disabled={formDisabled}
                />
                {selectedProviders.length === 0 ? (
                  <FieldError>Select at least one provider to run a verification.</FieldError>
                ) : null}

                <div className="border-t border-line pt-5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <label htmlFor="use-llm" className="text-xs font-semibold text-ink">
                        Use Gemini for messy reference parsing
                      </label>
                      <p id="use-llm-description" className="mt-1 text-2xs leading-relaxed text-ink-muted">
                        {llmAvailable
                          ? "Optional. Gemini only extracts fields from the citation text. It never decides whether the work exists."
                          : healthQuery.isPending
                            ? "Checking whether Gemini is configured on the backend."
                            : healthQuery.isError
                              ? "Gemini availability cannot be confirmed while the backend is offline. Deterministic extraction will be used."
                              : "Gemini is not configured on the backend. Enable it there to use LLM extraction; deterministic extraction is used instead."}
                      </p>
                    </div>
                    <Switch
                      id="use-llm"
                      checked={llmAvailable && useLlm}
                      onCheckedChange={setUseLlm}
                      disabled={!llmAvailable || formDisabled}
                      aria-describedby="use-llm-description"
                    />
                  </div>
                  {!llmAvailable && !healthQuery.isPending ? (
                    <div className="mt-2 flex items-center gap-1.5 text-2xs text-ink-muted">
                      <CircleHelp className="size-3" aria-hidden="true" />
                      LLM extraction is optional. The deterministic path still works without it.
                    </div>
                  ) : null}
                </div>

                <div className="border-t border-line pt-5">
                  <div className="flex gap-2.5">
                    <ShieldCheck className="mt-0.5 size-4 shrink-0 text-ink-muted" aria-hidden="true" />
                    <div>
                      <p className="text-xs font-semibold text-ink">Data flow and privacy</p>
                      <p className="mt-1 text-2xs leading-relaxed text-ink-muted">
                        References go to your CiteGuard backend, then to the providers you select.
                        Provider keys and the Gemini key stay in the backend environment and are
                        never sent to this browser. Runs are stored in the backend database; delete
                        them from History.
                      </p>
                    </div>
                  </div>
                </div>

                <div className="border-t border-line pt-5">
                  {isSubmitting ? (
                    <VerificationPending
                      providerCount={selectedProviders.length}
                      referenceCount={preview && !previewStale ? preview.count : null}
                    />
                  ) : null}

                  {submitError ? (
                    <RequestError error={submitError} compact className="mb-3" />
                  ) : null}

                  <Button
                    type="submit"
                    size="lg"
                    className="w-full"
                    disabled={Boolean(blocker) || isSubmitting}
                    isLoading={isSubmitting}
                  >
                    {isSubmitting ? (
                      "Verifying…"
                    ) : (
                      <>
                        <Play aria-hidden="true" />
                        Run verification
                      </>
                    )}
                  </Button>
                  {blocker ? (
                    <p className="mt-2 text-2xs leading-relaxed text-ink-muted">{blocker}</p>
                  ) : (
                    <p className="mt-2 text-2xs leading-relaxed text-ink-muted">
                      Verification is synchronous. Keep this tab open while providers respond.
                    </p>
                  )}
                  {isSubmitting ? (
                    <p className="mt-2 text-2xs text-ink-muted">
                      The form is locked until the backend responds.
                    </p>
                  ) : null}
                </div>

                <div className="border-t border-line pt-5">
                  <p className="text-2xs font-semibold text-ink">Selected coverage</p>
                  <p className="mt-1 flex flex-wrap gap-x-2 gap-y-1 text-2xs text-ink-secondary">
                    {selectedProviders.length === 0
                      ? "No providers selected"
                      : selectedProviders
                          .map((provider) => PROVIDER_META[provider].label)
                          .join(" / ")}
                  </p>
                </div>
              </CardContent>
            </Card>

            <p className="mt-3 flex items-start gap-1.5 px-1 text-2xs leading-relaxed text-ink-muted">
              <CircleHelp className="mt-0.5 size-3 shrink-0" aria-hidden="true" />
              Scores shown after the run are heuristic ranking values, not probabilities. A no-match
              is not proof that a work does not exist.
            </p>
          </aside>
        </div>
      </form>

    </div>
  );
}

function VerificationPending({
  providerCount,
  referenceCount,
}: {
  providerCount: number;
  referenceCount: number | null;
}) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const timer = globalThis.setInterval(() => setElapsed((value) => value + 1), 1000);
    return () => globalThis.clearInterval(timer);
  }, []);

  return (
    <div role="status" aria-live="polite" className="mb-3 rounded-lg border border-accent-line bg-accent-soft px-3.5 py-3">
      <div className="flex items-center gap-2 text-xs font-semibold text-ink">
        <Loader2 className="size-3.5 animate-spin text-accent" aria-hidden="true" />
        Verification in progress
      </div>
      <div className="mt-2 h-1 overflow-hidden rounded-full bg-accent-line" aria-hidden="true">
        <div className="h-full w-1/3 animate-progress-slide rounded-full bg-accent" />
      </div>
      <p className="mt-2 text-2xs leading-relaxed text-ink-secondary">
        {referenceCount !== null ? `${referenceCount} ${pluralize(referenceCount, "reference")}` : "Your references"}{" "}
        across {providerCount} {pluralize(providerCount, "provider")}. {elapsed}s elapsed. The backend
        reports no percentage, so none is shown.
      </p>
    </div>
  );
}
