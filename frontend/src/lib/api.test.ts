import { describe, expect, it, vi } from "vitest";
import { api, ApiError, ApiNetworkError, API_BASE_URL } from "@/lib/api";
import { emptyRunsFixture } from "@/test/fixtures";
import { errorResponse, jsonResponse } from "@/test/mock-api";
import type { VerificationRequest } from "@/types/api";

const verifyPayload: VerificationRequest = {
  label: "Test",
  raw_text: "A reference",
  input_mode: "auto",
  use_llm_extraction: false,
  providers: ["crossref"],
};

describe("typed API client", () => {
  it("uses the documented base URL including the /api prefix", () => {
    expect(API_BASE_URL).toBe("http://localhost:8000/api");
  });

  it("surfaces the standard error envelope", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        errorResponse(422, "INVALID_INPUT", "At least one reference must be provided.", {
          raw_text: "empty",
        }),
      ),
    );

    await expect(api.verifyReferences(verifyPayload)).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
      code: "INVALID_INPUT",
      message: "At least one reference must be provided.",
    });
  });

  it("wraps network failures with an actionable message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );

    await expect(api.getHealth()).rejects.toBeInstanceOf(ApiNetworkError);
  });

  it("builds the documented runs query parameters", async () => {
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) =>
      jsonResponse(emptyRunsFixture),
    );
    vi.stubGlobal("fetch", fetchMock);

    await api.listRuns({ limit: 20, offset: 40 });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(String(fetchMock.mock.calls[0][0])).toBe(
      "http://localhost:8000/api/runs?limit=20&offset=40",
    );
  });

  it("rejects non-JSON success responses instead of rendering undefined data", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: true,
        status: 200,
        headers: new Headers({ "Content-Type": "text/html" }),
        json: async () => {
          throw new Error("Unexpected token <");
        },
      })),
    );

    await expect(api.getHealth()).rejects.toMatchObject({ name: "ApiResponseError" });
  });

  it("returns an export blob with the server filename", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: true,
        status: 200,
        headers: new Headers({
          "Content-Type": "text/csv",
          "Content-Disposition": 'attachment; filename="citeguard-run_test.csv"',
        }),
        blob: async () => new Blob(["index,status\n1,verified_match"], { type: "text/csv" }),
        json: async () => ({}),
      })),
    );

    const file = await api.exportRun("run_test", "csv");

    expect(file.filename).toBe("citeguard-run_test.csv");
    expect(file.format).toBe("csv");
    expect(file.blob.size).toBeGreaterThan(0);
    expect(file.blob.type).toBe("text/csv");
  });

  it("treats a JSON envelope returned for a PDF as a real export error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        jsonResponse(
          { error: { code: "EXPORT_UNAVAILABLE", message: "PDF is not implemented.", details: {} } },
          503,
          { "Content-Type": "application/json" },
        ),
      ),
    );

    await expect(api.exportRun("run_test", "pdf")).rejects.toBeInstanceOf(ApiError);
  });
});
