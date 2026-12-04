import { useState } from "react";
import { Copy, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { CopyButton } from "@/components/copy-button";
import { InlineAlert } from "@/components/alerts";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { copyText } from "@/lib/clipboard";
import type { FormattedCitations } from "@/types/api";

type CorrectionFormat = "apa" | "ieee" | "bibtex";

const FORMAT_META: Array<{ key: CorrectionFormat; label: string; copyLabel: string }> = [
  { key: "apa", label: "APA 7", copyLabel: "Copy APA 7" },
  { key: "ieee", label: "IEEE", copyLabel: "Copy IEEE" },
  { key: "bibtex", label: "BibTeX", copyLabel: "Copy BibTeX" },
];

export function CorrectionPreview({
  citations,
  rawText,
}: {
  citations: FormattedCitations | null;
  rawText: string;
}) {
  const [acceptFormat, setAcceptFormat] = useState<CorrectionFormat | null>(null);
  const [isCopying, setIsCopying] = useState(false);

  const available = FORMAT_META.filter(({ key }) => Boolean(citations?.[key]));
  const acceptedText = acceptFormat && citations ? citations[acceptFormat] : null;

  async function acceptCorrection() {
    if (!acceptedText) return;
    setIsCopying(true);
    try {
      await copyText(acceptedText);
      toast.success("Correction copied", {
        description:
          "The suggestion is on your clipboard. The stored original citation was not changed.",
      });
      setAcceptFormat(null);
    } catch {
      toast.error("Could not copy the correction", {
        description: "Your browser blocked clipboard access. Select the text and copy it manually.",
      });
    } finally {
      setIsCopying(false);
    }
  }

  return (
    <div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-line bg-canvas/60 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-xs font-semibold text-ink">Submitted citation</h4>
            <CopyButton
              text={rawText}
              label="Copy original"
              successMessage="Original citation copied"
              variant="ghost"
              size="sm"
            />
          </div>
          <p className="raw-citation mt-2 border-t border-line pt-3 text-sm">{rawText}</p>
          <p className="mt-3 text-2xs leading-relaxed text-ink-muted">
            Stored unchanged. CiteGuard never rewrites the citation you submitted.
          </p>
        </div>

        <div className="rounded-lg border border-line bg-surface p-4">
          <h4 className="text-xs font-semibold text-ink">Proposed correction</h4>
          {citations ? (
            available.length > 0 ? (
              <Tabs defaultValue={available[0].key} className="mt-2">
                <TabsList>
                  {FORMAT_META.map(({ key, label }) => (
                    <TabsTrigger key={key} value={key} disabled={!citations[key]}>
                      {label}
                    </TabsTrigger>
                  ))}
                </TabsList>
                {FORMAT_META.map(({ key, label, copyLabel }) => {
                  const text = citations[key];
                  return (
                    <TabsContent key={key} value={key}>
                      {text ? (
                        <>
                          <div className="rounded-md border border-line bg-canvas/60 p-3">
                            <pre
                              className={
                                key === "bibtex"
                                  ? "max-h-64 overflow-auto whitespace-pre-wrap break-words font-mono text-2xs leading-relaxed text-ink"
                                  : "whitespace-pre-wrap break-words font-serif text-sm leading-relaxed text-ink"
                              }
                            >
                              {text}
                            </pre>
                          </div>
                          <div className="mt-3 flex flex-wrap items-center gap-2">
                            <CopyButton
                              text={text}
                              label={copyLabel}
                              successMessage={`${label} correction copied`}
                              size="sm"
                            />
                            <Button
                              type="button"
                              size="sm"
                              variant="secondary"
                              onClick={() => setAcceptFormat(key)}
                            >
                              <ShieldCheck aria-hidden="true" />
                              Accept correction
                            </Button>
                          </div>
                        </>
                      ) : (
                        <p className="mt-3 text-xs text-ink-muted">
                          This format was not returned for the record.
                        </p>
                      )}
                    </TabsContent>
                  );
                })}
              </Tabs>
            ) : (
              <InlineAlert
                tone="neutral"
                className="mt-2"
                title="No formatted text was supplied"
              >
                The backend returned a correction object, but every format was null, so there is
                nothing safe to show. The original citation remains available.
              </InlineAlert>
            )
          ) : (
            <InlineAlert tone="neutral" className="mt-2" title="No correction available">
              The backend did not return a correction for this reference. CiteGuard only proposes
              formatted citations when a single high-confidence record supports the suggestion and
              the deterministic policy allows it. No correction text is generated in the browser.
            </InlineAlert>
          )}
          <p className="mt-3 text-2xs leading-relaxed text-ink-muted">
            Corrections are proposals. Accepting one copies it to your clipboard; it does not rewrite
            the stored citation or mark the reference as resolved.
          </p>
        </div>
      </div>

      <Dialog open={acceptFormat !== null} onOpenChange={(open) => (!open ? setAcceptFormat(null) : null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Accept this correction?</DialogTitle>
            <DialogDescription>
              Accepting copies the proposed citation to your clipboard so you can use it in your
              document. The stored original citation and the verification result stay unchanged.
            </DialogDescription>
          </DialogHeader>
          {acceptedText ? (
            <div className="max-h-56 overflow-auto rounded-md border border-line bg-canvas/70 p-3">
              <pre className="whitespace-pre-wrap break-words font-mono text-2xs leading-relaxed text-ink">
                {acceptedText}
              </pre>
            </div>
          ) : null}
          <DialogFooter>
            <Button type="button" variant="secondary" onClick={() => setAcceptFormat(null)}>
              Cancel
            </Button>
            <Button type="button" onClick={acceptCorrection} isLoading={isCopying}>
              <Copy aria-hidden="true" />
              Accept and copy
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
