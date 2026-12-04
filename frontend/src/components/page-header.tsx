import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface PageHeaderProps {
  title: string;
  description: ReactNode;
  actions?: ReactNode;
  meta?: ReactNode;
  className?: string;
}

export function PageHeader({ title, description, actions, meta, className }: PageHeaderProps) {
  return (
    <header className={cn("page-rule pb-6 sm:pb-8", className)}>
      <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
        <div className="min-w-0 max-w-3xl">
          <h1 className="display-title">{title}</h1>
          <div className="lede mt-3">{description}</div>
        </div>
        {actions || meta ? (
          <div className="flex shrink-0 flex-col items-start gap-3 lg:items-end">
            {meta}
            {actions ? <div className="flex flex-wrap items-center gap-2.5">{actions}</div> : null}
          </div>
        ) : null}
      </div>
    </header>
  );
}
