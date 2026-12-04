import { PROVIDER_META, PROVIDER_ORDER } from "@/lib/status";
import { cn } from "@/lib/utils";
import type { ProviderName } from "@/types/api";

export function ProviderCoverage({
  providers,
  className,
  showUnavailable = false,
}: {
  providers: ProviderName[];
  className?: string;
  showUnavailable?: boolean;
}) {
  const ordered = PROVIDER_ORDER.filter(
    (provider) => providers.includes(provider) || showUnavailable,
  );

  if (providers.length === 0) {
    return <span className={cn("text-xs text-ink-muted", className)}>No providers recorded</span>;
  }

  return (
    <span className={cn("inline-flex flex-wrap items-center gap-x-2 gap-y-1", className)}>
      {ordered.map((provider, index) => {
        const used = providers.includes(provider);
        return (
          <span
            key={provider}
            className={cn(
              "inline-flex items-center gap-1.5 whitespace-nowrap text-2xs",
              used ? "text-ink-secondary" : "text-ink-faint",
            )}
            title={PROVIDER_META[provider].description}
          >
            {index > 0 ? (
              <span aria-hidden="true" className="text-line-strong">
                /
              </span>
            ) : null}
            <span className={cn(used && "font-medium text-ink")}>
              {PROVIDER_META[provider].label}
            </span>
          </span>
        );
      })}
    </span>
  );
}
