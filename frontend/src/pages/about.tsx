import { Link } from "react-router-dom";
import { CheckCircle2, CircleAlert, Database, FileWarning, RefreshCw, Server } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { RequestError } from "@/components/request-error";
import { InlineAlert } from "@/components/alerts";
import { StatusBadge } from "@/components/status-badges";
import { useHealth } from "@/lib/queries";
import { API_BASE_URL } from "@/lib/api";
import {
  PROVIDER_META,
  PROVIDER_ORDER,
  VERIFICATION_STATUS_META,
  VERIFICATION_STATUS_ORDER,
} from "@/lib/status";
import { cn } from "@/lib/utils";

const SECTIONS = [
  { id: "methodology", label: "How a result is decided" },
  { id: "limitations", label: "Limits and honest language" },
  { id: "system", label: "Backend and providers" },
  { id: "data", label: "Data, storage and deletion" },
];

export function AboutPage() {
  const healthQuery = useHealth();
  const health = healthQuery.data;

  return (
    <div className="space-y-8">
      <PageHeader
        title="About CiteGuard"
        description={
          <>
            CiteGuard is an evidence-first reference verification workspace for students and
            researchers. It shows what the scholarly sources returned, which fields agree, which
            providers failed, and what remains uncertain.
          </>
        }
        meta={<Badge tone="neutral">Case Study 33 · academic integrity</Badge>}
        actions={
          <Link to="/verify" className={cn(buttonVariants({ size: "default" }))}>
            Start an audit
          </Link>
        }
      />

      <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_220px]">
        <div className="min-w-0 space-y-12">
          <section id="methodology" className="scroll-mt-24" aria-labelledby="methodology-heading">
            <SectionHeading
              id="methodology-heading"
              title="How a result is decided"
              description="The backend performs every verification step. The browser never computes or overrides a status."
            />
            <div className="mt-4 space-y-4">
              <ol className="space-y-3">
                {[
                  {
                    title: "Segment and extract",
                    detail:
                      "The bibliography is split into entries. A deterministic extractor reads title, authors, year, venue, DOI and arXiv ID. Gemini extraction is optional and only supplies fields.",
                  },
                  {
                    title: "Retrieve provider records",
                    detail:
                      "Selected scholarly sources are queried with per-provider traces, timeouts and caching. A failure is recorded as a failure, never as a no-match.",
                  },
                  {
                    title: "Rank and compare",
                    detail:
                      "Candidate records are ranked with a heuristic score. Title, authors, year, venue, DOI and arXiv ID are compared field by field.",
                  },
                  {
                    title: "Apply the deterministic policy",
                    detail:
                      "The backend assigns one primary status and independent integrity flags. The UI displays the returned decision as-is.",
                  },
                  {
                    title: "Preserve the evidence",
                    detail:
                      "The raw citation, candidate snapshots, field comparisons, provider traces and any human review event are stored with the run.",
                  },
                ].map((step, index) => (
                  <li key={step.title} className="flex gap-3">
                    <span className="mt-0.5 font-mono text-2xs tabular-nums text-ink-faint">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <div>
                      <p className="text-sm font-semibold text-ink">{step.title}</p>
                      <p className="mt-0.5 text-xs leading-relaxed text-ink-secondary">
                        {step.detail}
                      </p>
                    </div>
                  </li>
                ))}
              </ol>

              <div className="rounded-xl border border-line bg-surface p-5">
                <h3 className="font-serif text-lg font-medium text-ink">The five statuses</h3>
                <dl className="mt-3 space-y-3">
                  {VERIFICATION_STATUS_ORDER.map((status) => (
                    <div key={status} className="flex flex-col gap-1 sm:flex-row sm:gap-3">
                      <dt className="w-40 shrink-0">
                        <StatusBadge status={status} />
                      </dt>
                      <dd className="text-xs leading-relaxed text-ink-secondary">
                        {VERIFICATION_STATUS_META[status].definition}
                      </dd>
                    </div>
                  ))}
                </dl>
                <p className="mt-4 border-t border-line pt-3 text-2xs leading-relaxed text-ink-muted">
                  Integrity flags such as retraction notices, corrections and preprint differences
                  are a separate axis. A reference can be a verified match and still carry a
                  retraction flag.
                </p>
              </div>
            </div>
          </section>

          <section id="limitations" className="scroll-mt-24" aria-labelledby="limitations-heading">
            <SectionHeading
              id="limitations-heading"
              title="Limits and honest language"
              description="The product is useful because it is explicit about what it did not establish."
            />
            <div className="mt-4 space-y-3">
              <InlineAlert tone="warning" title="Unresolved is not an accusation">
                If no candidate meets the identity threshold, the status is unresolved. That means
                the sources checked did not establish a reliable match. It is not proof that the work
                does not exist, and CiteGuard does not label references fabricated.
              </InlineAlert>
              <div className="rounded-xl border border-line bg-surface p-5">
                <h3 className="flex items-center gap-2 text-sm font-semibold text-ink">
                  <FileWarning className="size-4 text-ink-muted" aria-hidden="true" />
                  What CiteGuard cannot tell you
                </h3>
                <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-ink-secondary">
                  <li>Whether a cited work supports the claim in your writing.</li>
                  <li>Whether a reference is fabricated, plagiarised or misconduct.</li>
                  <li>That provider coverage is exhaustive across every scholarly source.</li>
                  <li>That the absence of a record proves non-existence.</li>
                  <li>That a heuristic ranking score is a probability of correctness.</li>
                  <li>That a retraction flag is complete if the provider does not expose it.</li>
                  <li>That a human review makes a result true.</li>
                </ul>
              </div>
              <p className="text-xs leading-relaxed text-ink-secondary">
                A verified match means a credible identity match was found in the sources that were
                queried and the submitted fields are compatible. It does not certify the work's
                quality, conclusions or suitability for a bibliography.
              </p>
            </div>
          </section>

          <section id="system" className="scroll-mt-24" aria-labelledby="system-heading">
            <SectionHeading
              id="system-heading"
              title="Backend and provider configuration"
              description="This page reads the health endpoint. It reports configuration, not live provider availability."
            />
            <div className="mt-4 rounded-xl border border-line bg-surface">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
                <div className="flex items-center gap-2">
                  <Server className="size-4 text-ink-muted" aria-hidden="true" />
                  <span className="text-sm font-semibold text-ink">Health</span>
                  {health ? (
                    <Badge tone={health.status === "ok" ? "verified" : "mismatch"}>
                      {health.status === "ok" ? "Operational" : "Degraded"}
                    </Badge>
                  ) : healthQuery.isError ? (
                    <Badge tone="retraction">Unreachable</Badge>
                  ) : (
                    <Badge tone="neutral">Checking</Badge>
                  )}
                </div>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={() => healthQuery.refetch()}
                  disabled={healthQuery.isFetching}
                >
                  <RefreshCw className={healthQuery.isFetching ? "animate-spin" : undefined} aria-hidden="true" />
                  Check again
                </Button>
              </div>

              <div className="px-5 py-4">
                {healthQuery.isError ? (
                  <div className="space-y-3">
                    <RequestError error={healthQuery.error} compact />
                    <div className="rounded-lg border border-line bg-canvas/60 p-3">
                      <p className="text-2xs font-semibold text-ink">Documented local start command</p>
                      <pre className="mt-1 overflow-x-auto whitespace-pre-wrap break-all font-mono text-2xs text-ink-secondary">
{`cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`}
                      </pre>
                      <p className="mt-2 text-2xs leading-relaxed text-ink-muted">
                        Expected API prefix: <span className="break-all font-mono">{API_BASE_URL}</span>.
                        Configure the frontend with <span className="font-mono">VITE_API_BASE_URL</span>{" "}
                        if the backend runs elsewhere. Provider keys belong in the backend
                        environment only.
                      </p>
                    </div>
                  </div>
                ) : healthQuery.isPending ? (
                  <p className="text-xs text-ink-muted">Checking backend health…</p>
                ) : health ? (
                  <>
                    <dl className="grid gap-3 text-xs sm:grid-cols-2">
                      <div className="flex items-center justify-between gap-3 rounded-md border border-line px-3 py-2">
                        <dt className="text-ink-muted">API endpoint</dt>
                        <dd className="break-all text-right font-mono text-2xs text-ink">
                          {API_BASE_URL}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3 rounded-md border border-line px-3 py-2">
                        <dt className="flex items-center gap-1.5 text-ink-muted">
                          <Database className="size-3.5" aria-hidden="true" />
                          Database
                        </dt>
                        <dd className="inline-flex items-center gap-1.5 font-medium text-ink">
                          {health.database === "connected" ? (
                            <CheckCircle2 className="size-3.5 text-verified-fg" aria-hidden="true" />
                          ) : (
                            <CircleAlert className="size-3.5 text-retraction-fg" aria-hidden="true" />
                          )}
                          {health.database === "connected" ? "Connected" : "Error"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3 rounded-md border border-line px-3 py-2">
                        <dt className="text-ink-muted">Gemini extraction</dt>
                        <dd className="font-medium text-ink">
                          {health.llm_available ? "Configured" : "Not configured"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between gap-3 rounded-md border border-line px-3 py-2">
                        <dt className="text-ink-muted">Run status</dt>
                        <dd className="font-medium text-ink">
                          {health.status === "ok" ? "Operational" : "Degraded"}
                        </dd>
                      </div>
                    </dl>

                    <div className="mt-4">
                      <h3 className="text-xs font-semibold text-ink">Providers</h3>
                      <table className="mt-2 w-full border-collapse text-left">
                        <caption className="sr-only">Configured scholarly providers</caption>
                        <thead>
                          <tr className="border-b border-line">
                            <th scope="col" className="py-2 text-2xs font-semibold text-ink-muted">
                              Provider
                            </th>
                            <th scope="col" className="py-2 text-2xs font-semibold text-ink-muted">
                              Enabled
                            </th>
                            <th scope="col" className="py-2 text-2xs font-semibold text-ink-muted">
                              Configured
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {PROVIDER_ORDER.map((provider) => {
                            const config = health.providers.find(
                              (item) => item.provider === provider,
                            );
                            return (
                              <tr key={provider} className="border-b border-line last:border-b-0">
                                <th scope="row" className="py-2.5 text-left text-xs font-medium text-ink">
                                  {PROVIDER_META[provider].label}
                                  <span className="mt-0.5 block text-2xs font-normal text-ink-muted">
                                    {PROVIDER_META[provider].description}
                                  </span>
                                </th>
                                <td className="py-2.5 align-top text-xs text-ink-secondary">
                                  {config ? (config.enabled ? "Yes" : "No") : "Not reported"}
                                </td>
                                <td className="py-2.5 align-top text-xs text-ink-secondary">
                                  {config ? (config.configured ? "Yes" : "No") : "Not reported"}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                      <p className="mt-3 text-2xs leading-relaxed text-ink-muted">
                        Enabled and configured are configuration states. A provider can still time
                        out, rate limit or return no match during a run; those outcomes appear in the
                        per-reference provider traces.
                      </p>
                    </div>
                  </>
                ) : null}
              </div>
            </div>
          </section>

          <section id="data" className="scroll-mt-24" aria-labelledby="data-heading">
            <SectionHeading
              id="data-heading"
              title="Data, storage and deletion"
              description="The documented local MVP is account-free and keeps verification records in the backend database."
            />
            <div className="mt-4 space-y-3 text-xs leading-relaxed text-ink-secondary">
              <p>
                References are sent to the CiteGuard backend and then to the scholarly providers you
                select. Provider credentials and any Gemini key stay in the backend environment and
                are never included in this browser bundle.
              </p>
              <p>
                Stored runs contain the raw citation text, reference results, candidate snapshots,
                provider traces, field comparisons and review events. The documented MVP uses a
                local SQLite database. The running backend is the source of truth for how data is
                stored in your deployment.
              </p>
              <p>
                Delete an audit from{" "}
                <Link to="/history" className="font-medium text-accent underline-offset-4 hover:underline">
                  Audit history
                </Link>
                . Deletion is performed by the backend and removes dependent records. Export a copy
                first with JSON, CSV or, where supported, PDF.
              </p>
              <div className="rounded-lg border border-line bg-canvas/60 p-4">
                <p className="font-semibold text-ink">Prompt Lab boundary</p>
                <p className="mt-1">
                  Prompt Lab is an educational experiment. Dry runs call no model. Live model output
                  is stored as advisory experiment output and never changes the deterministic status
                  of a stored audit.
                </p>
              </div>
            </div>
          </section>
        </div>

        <aside className="order-first lg:order-last lg:sticky lg:top-24">
          <nav aria-label="On this page" className="rounded-xl border border-line bg-surface p-4">
            <p className="text-2xs font-semibold text-ink">On this page</p>
            <ul className="mt-2 space-y-1">
              {SECTIONS.map((section) => (
                <li key={section.id}>
                  <a
                    href={`#${section.id}`}
                    className="block rounded-md px-2 py-1.5 text-xs text-ink-secondary transition-colors hover:bg-canvas hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                  >
                    {section.label}
                  </a>
                </li>
              ))}
            </ul>
            <div className="mt-3 border-t border-line pt-3">
              <p className="text-2xs leading-relaxed text-ink-muted">
                Case Study 33 · AI Tools and Prompt Engineering. CiteGuard is an audit assistant,
                not a guarantee of scholarly correctness.
              </p>
            </div>
          </nav>
        </aside>
      </div>
    </div>
  );
}

function SectionHeading({
  id,
  title,
  description,
}: {
  id: string;
  title: string;
  description: string;
}) {
  return (
    <div>
      <h2 id={id} className="font-serif text-2xl font-medium tracking-[-0.015em] text-ink">
        {title}
      </h2>
      <p className="mt-1 max-w-2xl text-xs leading-relaxed text-ink-muted">{description}</p>
    </div>
  );
}
