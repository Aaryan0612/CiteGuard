import { CheckCircle2, CircleSlash, Info } from "lucide-react";
import { cn } from "@/lib/utils";
import { PROVIDER_META, PROVIDER_ORDER } from "@/lib/status";
import type { HealthResponse, ProviderName } from "@/types/api";

interface ProviderSelectorProps {
  selected: ProviderName[];
  onToggle: (provider: ProviderName) => void;
  health: HealthResponse | undefined;
  healthPending: boolean;
  healthError: boolean;
  disabled?: boolean;
}

export function ProviderSelector({
  selected,
  onToggle,
  health,
  healthPending,
  healthError,
  disabled = false,
}: ProviderSelectorProps) {
  return (
    <fieldset disabled={disabled} className="min-w-0">
      <legend className="text-xs font-semibold text-ink">Scholarly providers</legend>
      <p className="mt-1 text-2xs leading-relaxed text-ink-muted">
        Each selected source is queried and traced separately. A provider failure is reported as a
        failure, never as a no-match.
      </p>

      <div className="mt-3 space-y-2">
        {PROVIDER_ORDER.map((provider) => {
          const meta = PROVIDER_META[provider];
          const config = health?.providers?.find((item) => item.provider === provider);
          const unavailable = config ? !config.enabled : false;
          const checked = selected.includes(provider);
          const disabledByConfig = unavailable || disabled;

          return (
            <label
              key={provider}
              className={cn(
                "flex cursor-pointer items-start gap-3 rounded-lg border px-3 py-2.5 transition-colors",
                checked ? "border-accent-line bg-accent-soft/60" : "border-line bg-surface hover:bg-canvas/60",
                disabledByConfig && "cursor-not-allowed opacity-60 hover:bg-surface",
              )}
            >
              <input
                type="checkbox"
                className="mt-0.5 size-4 shrink-0 accent-[#2563EB]"
                checked={checked}
                onChange={() => onToggle(provider)}
                disabled={disabledByConfig}
                aria-describedby={`provider-${provider}-note`}
              />
              <span className="min-w-0">
                <span className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-medium text-ink">{meta.label}</span>
                  {meta.optional ? (
                    <span className="text-2xs text-ink-muted">Optional</span>
                  ) : null}
                  {config ? (
                    config.enabled ? (
                      <span className="inline-flex items-center gap-1 text-2xs text-verified-fg">
                        <CheckCircle2 className="size-3" aria-hidden="true" />
                        Enabled
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-2xs text-ink-muted">
                        <CircleSlash className="size-3" aria-hidden="true" />
                        Disabled by backend
                      </span>
                    )
                  ) : null}
                </span>
                <span id={`provider-${provider}-note`} className="mt-0.5 block text-2xs leading-relaxed text-ink-muted">
                  {meta.description}
                  {config && !config.configured
                    ? " The backend reports this provider as enabled but unconfigured; it may fail during the run."
                    : ""}
                </span>
              </span>
            </label>
          );
        })}
      </div>

      {healthPending ? (
        <p className="mt-2.5 text-2xs text-ink-muted">Checking provider configuration…</p>
      ) : healthError ? (
        <p className="mt-2.5 flex items-start gap-1.5 text-2xs leading-relaxed text-mismatch-fg">
          <Info className="mt-0.5 size-3 shrink-0" aria-hidden="true" />
          Provider configuration cannot be confirmed while the backend is offline. Selection is
          still available, but the run will fail until the API is reachable.
        </p>
      ) : null}
    </fieldset>
  );
}
