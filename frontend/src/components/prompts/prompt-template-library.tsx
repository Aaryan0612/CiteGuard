import { ChevronDown } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { CopyButton } from "@/components/copy-button";
import { PROMPT_TEMPLATES } from "@/lib/prompts";

export function PromptTemplateLibrary() {
  return (
    <section aria-labelledby="template-library-heading">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2
            id="template-library-heading"
            className="font-serif text-2xl font-medium tracking-[-0.015em] text-ink"
          >
            Prompt templates
          </h2>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-ink-muted">
            The three documented experiment prompts, included here so they remain inspectable
            without a model key. When a run completes, the backend-rendered prompt for your input is
            shown with the results.
          </p>
        </div>
        <Badge tone="neutral">Documented templates</Badge>
      </div>

      <div className="mt-4 space-y-3">
        {PROMPT_TEMPLATES.map((template) => (
          <details
            key={template.version}
            className="group rounded-xl border border-line bg-surface [&_summary::-webkit-details-marker]:hidden"
          >
            <summary className="flex cursor-pointer list-none items-start justify-between gap-4 px-5 py-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-canvas">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-ink">{template.label}</p>
                <p className="mt-0.5 text-2xs leading-relaxed text-ink-muted">
                  {template.hypothesis}
                </p>
              </div>
              <ChevronDown
                className="mt-1 size-4 shrink-0 text-ink-muted transition-transform group-open:rotate-180"
                aria-hidden="true"
              />
            </summary>
            <div className="border-t border-line px-5 py-4">
              <div className="overflow-hidden rounded-lg border border-line bg-canvas/60">
                <pre className="max-h-72 overflow-auto whitespace-pre-wrap break-words p-4 font-mono text-2xs leading-relaxed text-ink">
                  {template.promptText}
                </pre>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <CopyButton
                  text={template.promptText}
                  label={`Copy ${template.shortLabel} template`}
                  successMessage={`${template.shortLabel} template copied`}
                  size="sm"
                />
                <span className="text-2xs text-ink-muted">
                  Hypotheses about prompt quality, not measured results.
                </span>
              </div>
            </div>
          </details>
        ))}
      </div>
    </section>
  );
}
