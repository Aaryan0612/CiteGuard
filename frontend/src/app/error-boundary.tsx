import { Component, type ErrorInfo, type ReactNode } from "react";
import { TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";

interface ErrorBoundaryState {
  error: Error | null;
}

export class AppErrorBoundary extends Component<{ children: ReactNode }, ErrorBoundaryState> {
  state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("CiteGuard UI error", error, info.componentStack);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="rounded-xl border border-retraction-line bg-retraction-bg px-6 py-8">
          <div className="flex size-10 items-center justify-center rounded-lg border border-retraction-line bg-surface text-retraction-fg">
            <TriangleAlert className="size-5" aria-hidden="true" />
          </div>
          <h1 className="mt-4 font-serif text-2xl font-medium text-ink">
            This screen could not be rendered
          </h1>
          <p className="mt-2 max-w-prose text-sm leading-relaxed text-ink-secondary">
            The interface hit an unexpected error. Your saved audits are stored by the backend and
            are not affected. Reload the page, or return to the dashboard.
          </p>
          <pre className="mt-4 max-w-full overflow-x-auto rounded-md border border-line bg-surface p-3 font-mono text-2xs text-ink-secondary">
            {this.state.error.message}
          </pre>
          <div className="mt-5 flex flex-wrap gap-2">
            <Button type="button" onClick={() => window.location.reload()}>
              Reload page
            </Button>
            <Button type="button" variant="secondary" onClick={() => window.location.assign("/")}>
              Go to dashboard
            </Button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
