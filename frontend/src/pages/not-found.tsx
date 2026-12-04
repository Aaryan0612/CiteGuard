import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { EmptyState } from "@/components/empty-state";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-2xl py-8">
      <p className="font-mono text-xs text-ink-muted">404</p>
      <h1 className="display-title mt-2">Page not found</h1>
      <EmptyState
        className="mt-6"
        icon={<Compass className="size-5" aria-hidden="true" />}
        title="This route does not exist"
        description="The address may be mistyped, or the audit may have been deleted. Use the navigation to return to a real workspace."
        actions={
          <>
            <Link to="/" className={cn(buttonVariants({ size: "default" }))}>
              Go to dashboard
            </Link>
            <Link
              to="/history"
              className={cn(buttonVariants({ variant: "secondary", size: "default" }))}
            >
              Open audit history
            </Link>
          </>
        }
      />
    </div>
  );
}
