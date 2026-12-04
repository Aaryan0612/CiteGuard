import type { ReactNode } from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

interface SheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: ReactNode;
  description: string;
  children: ReactNode;
  footer?: ReactNode;
  className?: string;
}

/**
 * Side panel built on Radix Dialog. It keeps focus trapping, Escape handling,
 * overlay dismissal and focus restoration instead of reimplementing them.
 */
export function Sheet({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
  className,
}: SheetProps) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-40 bg-ink/30 data-[state=open]:animate-fade-in" />
        <DialogPrimitive.Content
          className={cn(
            "fixed inset-y-0 right-0 z-50 flex w-full flex-col border-l border-line bg-surface shadow-overlay focus:outline-none sm:max-w-2xl lg:max-w-3xl data-[state=open]:animate-sheet-in",
            className,
          )}
        >
          <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4 sm:px-7 sm:py-5">
            <div className="min-w-0">
              <DialogPrimitive.Title className="font-serif text-xl font-medium leading-snug text-ink">
                {title}
              </DialogPrimitive.Title>
              <DialogPrimitive.Description className="mt-1 text-xs leading-relaxed text-ink-muted">
                {description}
              </DialogPrimitive.Description>
            </div>
            <DialogPrimitive.Close className="-mr-1 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md text-ink-muted transition-colors hover:bg-canvas hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
              <X className="size-5" aria-hidden="true" />
              <span className="sr-only">Close panel</span>
            </DialogPrimitive.Close>
          </div>

          <div className="flex-1 overflow-y-auto overscroll-contain">{children}</div>
          {footer ? (
            <div className="border-t border-line bg-surface px-5 py-4 sm:px-7">{footer}</div>
          ) : null}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
