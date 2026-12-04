import { useState, type ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { createQueryClient } from "@/lib/queries";
import type { QueryClient } from "@tanstack/react-query";

export function AppProviders({
  children,
  queryClient,
}: {
  children: ReactNode;
  queryClient?: QueryClient;
}) {
  const [client] = useState(() => queryClient ?? createQueryClient());

  return (
    <QueryClientProvider client={client}>
      <TooltipProvider delayDuration={250} skipDelayDuration={400}>
        {children}
        <Toaster
          position="bottom-right"
          closeButton
          theme="light"
          offset={16}
          toastOptions={{
            classNames: {
              toast:
                "rounded-lg border border-line bg-surface text-ink shadow-overlay font-sans",
              title: "text-sm font-semibold text-ink",
              description: "text-xs leading-relaxed text-ink-secondary",
              actionButton: "bg-accent text-white",
              cancelButton: "bg-canvas text-ink",
              closeButton: "border-line bg-surface text-ink-muted hover:text-ink",
              error: "border-retraction-line",
              success: "border-verified-line",
            },
          }}
        />
      </TooltipProvider>
    </QueryClientProvider>
  );
}
