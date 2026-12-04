import type {
  DeleteRunResponse,
  ErrorEnvelope,
  ExportFormat,
  HealthResponse,
  ParseRequest,
  ParseResponse,
  PromptComparisonRequest,
  PromptComparisonResponse,
  ReviewRequest,
  RunDetail,
  RunsResponse,
  SamplesResponse,
  VerificationRequest,
} from "@/types/api";

/**
 * The only frontend configuration is the backend base URL.
 * Provider and LLM credentials live in the backend environment, never here.
 */
const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? "").trim();
export const API_BASE_URL = (
  configuredBaseUrl.length > 0 ? configuredBaseUrl : "http://localhost:8000/api"
).replace(/\/+$/, "");

const DEFAULT_TIMEOUT_MS = 30_000;
const VERIFY_TIMEOUT_MS = 180_000;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;

  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export class ApiNetworkError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiNetworkError";
  }
}

export class ApiTimeoutError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiTimeoutError";
  }
}

export class ApiResponseError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiResponseError";
  }
}

export interface ExportFile {
  blob: Blob;
  filename: string;
  format: ExportFormat;
}

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
}

function isErrorEnvelope(value: unknown): value is ErrorEnvelope {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as { error?: unknown };
  if (typeof candidate.error !== "object" || candidate.error === null) return false;
  const error = candidate.error as { code?: unknown; message?: unknown; details?: unknown };
  return typeof error.code === "string" && typeof error.message === "string";
}

function fallbackMessageForStatus(status: number): string {
  switch (status) {
    case 400:
      return "The backend rejected this request as invalid.";
    case 401:
      return "The backend rejected the request credentials.";
    case 404:
      return "The requested record was not found.";
    case 422:
      return "The input did not pass backend validation.";
    case 429:
      return "The backend rate limit was reached. Try again shortly.";
    case 500:
      return "The backend hit an unexpected application error.";
    case 503:
      return "An optional backend dependency is unavailable.";
    default:
      return `The backend returned HTTP ${status}.`;
  }
}

async function toApiError(response: Response): Promise<ApiError> {
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (isErrorEnvelope(payload)) {
    return new ApiError(
      response.status,
      payload.error.code,
      payload.error.message,
      payload.error.details ?? {},
    );
  }
  return new ApiError(
    response.status,
    `HTTP_${response.status}`,
    fallbackMessageForStatus(response.status),
  );
}

async function request(path: string, options: RequestOptions = {}): Promise<Response> {
  const { method = "GET", body, signal, timeoutMs = DEFAULT_TIMEOUT_MS } = options;
  const controller = new AbortController();
  let timedOut = false;

  const timeout = globalThis.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const forwardAbort = () => controller.abort();
  if (signal) {
    if (signal.aborted) {
      controller.abort();
    } else {
      signal.addEventListener("abort", forwardAbort, { once: true });
    }
  }

  try {
    const headers: Record<string, string> = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";

    return await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (error) {
    if (timedOut) {
      throw new ApiTimeoutError(
        `The backend did not respond within ${Math.round(timeoutMs / 1000)} seconds.`,
      );
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ApiNetworkError(
      `CiteGuard could not reach the backend at ${API_BASE_URL}. Check that the API is running and that the URL is correct.`,
    );
  } finally {
    globalThis.clearTimeout(timeout);
    signal?.removeEventListener("abort", forwardAbort);
  }
}

async function requestJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await request(path, options);
  if (!response.ok) throw await toApiError(response);

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiResponseError(
      "The backend returned a response that the frontend could not read as JSON.",
    );
  }
}

function parseContentDispositionFilename(header: string | null): string | null {
  if (!header) return null;
  const encoded = /filename\*\s*=\s*UTF-8''([^;]+)/i.exec(header);
  if (encoded?.[1]) {
    try {
      return decodeURIComponent(encoded[1].trim());
    } catch {
      return encoded[1].trim();
    }
  }
  const plain = /filename\s*=\s*"?([^";]+)"?/i.exec(header);
  return plain?.[1]?.trim() ?? null;
}

export const api = {
  getHealth(signal?: AbortSignal): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/health", { signal, timeoutMs: 10_000 });
  },

  getSamples(signal?: AbortSignal): Promise<SamplesResponse> {
    return requestJson<SamplesResponse>("/samples", { signal, timeoutMs: 20_000 });
  },

  parseReferences(payload: ParseRequest): Promise<ParseResponse> {
    return requestJson<ParseResponse>("/parse", {
      method: "POST",
      body: payload,
      timeoutMs: 60_000,
    });
  },

  verifyReferences(payload: VerificationRequest): Promise<RunDetail> {
    return requestJson<RunDetail>("/verify", {
      method: "POST",
      body: payload,
      timeoutMs: VERIFY_TIMEOUT_MS,
    });
  },

  listRuns(
    params: { limit?: number; offset?: number } = {},
    signal?: AbortSignal,
  ): Promise<RunsResponse> {
    const search = new URLSearchParams();
    search.set("limit", String(params.limit ?? 50));
    search.set("offset", String(params.offset ?? 0));
    return requestJson<RunsResponse>(`/runs?${search.toString()}`, { signal });
  },

  getRun(runId: string, signal?: AbortSignal): Promise<RunDetail> {
    return requestJson<RunDetail>(`/runs/${encodeURIComponent(runId)}`, { signal });
  },

  /**
   * The contract does not declare a response body for this endpoint. Any 2xx is
   * treated as success and the caller refetches the canonical run.
   */
  async reviewReference(
    runId: string,
    refId: string,
    payload: ReviewRequest,
  ): Promise<void> {
    const response = await request(
      `/runs/${encodeURIComponent(runId)}/references/${encodeURIComponent(refId)}/review`,
      { method: "PATCH", body: payload },
    );
    if (!response.ok) throw await toApiError(response);
  },

  deleteRun(runId: string): Promise<DeleteRunResponse> {
    return requestJson<DeleteRunResponse>(`/runs/${encodeURIComponent(runId)}`, {
      method: "DELETE",
    });
  },

  async exportRun(runId: string, format: ExportFormat): Promise<ExportFile> {
    const response = await request(
      `/runs/${encodeURIComponent(runId)}/export?format=${encodeURIComponent(format)}`,
      { timeoutMs: 60_000 },
    );
    if (!response.ok) throw await toApiError(response);

    const contentType = response.headers.get("Content-Type") ?? "";
    if (format !== "json" && contentType.includes("application/json")) {
      // A 200 JSON envelope means the backend could not produce the binary file.
      throw await toApiError(response);
    }

    const blob = await response.blob();
    const filename =
      parseContentDispositionFilename(response.headers.get("Content-Disposition")) ??
      `citeguard-${runId}.${format}`;
    return { blob, filename, format };
  },

  comparePrompts(payload: PromptComparisonRequest): Promise<PromptComparisonResponse> {
    return requestJson<PromptComparisonResponse>("/prompts/compare", {
      method: "POST",
      body: payload,
      timeoutMs: VERIFY_TIMEOUT_MS,
    });
  },
};

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError;
}

export function isBackendUnavailable(error: unknown): boolean {
  return error instanceof ApiNetworkError || error instanceof ApiTimeoutError;
}
