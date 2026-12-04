import { ApiError, ApiNetworkError, ApiResponseError, ApiTimeoutError } from "@/lib/api";

export interface ErrorDescription {
  title: string;
  message: string;
  code?: string;
  details?: Record<string, unknown>;
  offline: boolean;
}

export function describeError(error: unknown): ErrorDescription {
  if (error instanceof ApiNetworkError) {
    return {
      title: "Backend unavailable",
      message: error.message,
      offline: true,
    };
  }
  if (error instanceof ApiTimeoutError) {
    return {
      title: "The backend did not respond",
      message: `${error.message} The verification service may still be working; try again or check the backend logs.`,
      offline: false,
    };
  }
  if (error instanceof ApiResponseError) {
    return {
      title: "Unreadable backend response",
      message: error.message,
      offline: false,
    };
  }
  if (error instanceof ApiError) {
    const title =
      error.status === 404
        ? "Record not found"
        : error.status === 422
          ? "Input was rejected"
          : error.status === 429
            ? "Rate limited"
            : error.status === 503
              ? "Service unavailable"
              : error.status >= 500
                ? "Backend error"
                : "Request failed";
    return {
      title,
      message: error.message,
      code: error.code,
      details: error.details,
      offline: false,
    };
  }
  if (error instanceof Error) {
    return {
      title: "Something went wrong",
      message: error.message,
      offline: false,
    };
  }
  return {
    title: "Something went wrong",
    message: "The frontend could not complete this request.",
    offline: false,
  };
}
