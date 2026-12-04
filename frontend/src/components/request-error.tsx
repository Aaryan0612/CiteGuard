import { ApiError } from "@/lib/api";
import { API_BASE_URL } from "@/lib/api";
import { describeError } from "@/lib/errors";
import { ErrorAlert } from "@/components/alerts";
import { Button } from "@/components/ui/button";

interface RequestErrorProps {
  error: unknown;
  onRetry?: () => void;
  compact?: boolean;
  className?: string;
}

export function RequestError({ error, onRetry, compact = false, className }: RequestErrorProps) {
  const description = describeError(error);
  const isPdfMissing =
    error instanceof ApiError &&
    (error.status === 404 || error.status === 405 || error.status === 501);

  return (
    <ErrorAlert
      title={description.title}
      message={
        description.offline
          ? `CiteGuard could not reach the backend at ${API_BASE_URL}. Start the API, confirm the URL, then retry.`
          : isPdfMissing
            ? "This endpoint is not available on the running backend build."
            : description.message
      }
      code={description.code}
      details={compact ? undefined : description.details}
      className={className}
      actions={
        onRetry ? (
          <Button type="button" variant="secondary" size="sm" onClick={onRetry}>
            Retry
          </Button>
        ) : undefined
      }
    />
  );
}
