import { vi } from "vitest";

export function jsonResponse(
  data: unknown,
  status = 200,
  headers: Record<string, string> = { "Content-Type": "application/json" },
): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers(headers),
    json: async () => data,
    text: async () => JSON.stringify(data),
    blob: async () => new Blob([JSON.stringify(data)]),
  } as unknown as Response;
}

export function errorResponse(
  status: number,
  code: string,
  message: string,
  details: Record<string, unknown> = {},
): Response {
  return jsonResponse({ error: { code, message, details } }, status);
}

export interface MockApiOptions {
  health?: Response;
  runs?: Response;
  samples?: Response;
  run?: Response;
  parse?: Response;
  verify?: Response;
  prompts?: Response;
  deleteRun?: Response;
  exportRun?: Response;
}

/**
 * Routes requests by path. Any unexpected path fails loudly so a test cannot
 * pass by silently rendering an empty state.
 */
export function installMockApi(options: MockApiOptions = {}) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input.toString();
    const method = (init?.method ?? "GET").toUpperCase();
    const path = new URL(url).pathname;

    if (path.endsWith("/api/health")) return options.health ?? jsonResponse({});
    if (path.endsWith("/api/samples")) return options.samples ?? jsonResponse({ sets: [] });
    if (path.endsWith("/api/parse")) return options.parse ?? errorResponse(404, "NO_MOCK", "No parse mock");
    if (path.endsWith("/api/verify")) return options.verify ?? errorResponse(404, "NO_MOCK", "No verify mock");
    if (path.endsWith("/api/prompts/compare"))
      return options.prompts ?? errorResponse(404, "NO_MOCK", "No prompt mock");
    if (path.endsWith("/api/runs") && method === "GET") return options.runs ?? jsonResponse({ dashboard: {}, runs: [] });
    if (/\/api\/runs\/[^/]+\/export$/.test(path))
      return options.exportRun ?? errorResponse(404, "NO_MOCK", "No export mock");
    if (/\/api\/runs\/[^/]+\/references\/[^/]+\/review$/.test(path))
      return jsonResponse({});
    if (/\/api\/runs\/[^/]+$/.test(path) && method === "DELETE")
      return options.deleteRun ?? jsonResponse({ deleted: true, run_id: "run_test" });
    if (/\/api\/runs\/[^/]+$/.test(path)) return options.run ?? errorResponse(404, "NOT_FOUND", "No mock run");

    throw new Error(`Unexpected API request in test: ${method} ${url}`);
  });

  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export function offlineFetch() {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    }),
  );
}
