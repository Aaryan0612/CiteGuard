import { describe, expect, it } from "vitest";
import {
  VERIFICATION_STATUS_META,
  VERIFICATION_STATUS_ORDER,
  INTEGRITY_FLAG_META,
  PROVIDER_TRACE_META,
} from "@/lib/status";
import type { IntegrityFlag, ProviderTraceStatus, VerificationStatus } from "@/types/api";

describe("contract status language", () => {
  it("maps every canonical status to the exact product label", () => {
    const expected: Record<VerificationStatus, string> = {
      verified_match: "Verified match",
      metadata_mismatch: "Metadata mismatch",
      incomplete: "Incomplete",
      unresolved: "Unresolved",
      conflicting_records: "Conflicting records",
    };

    for (const status of VERIFICATION_STATUS_ORDER) {
      expect(VERIFICATION_STATUS_META[status].label).toBe(expected[status]);
    }
    expect(VERIFICATION_STATUS_ORDER).toHaveLength(5);
  });

  it("describes unresolved as unknown, not as fabrication", () => {
    const definition = VERIFICATION_STATUS_META.unresolved.definition.toLowerCase();
    expect(definition).toContain("not evidence");
    expect(definition).not.toContain("fabricated");
    expect(definition).not.toContain("fake");
  });

  it("keeps retraction language separate from identity status", () => {
    const flag: IntegrityFlag = "retraction_notice";
    expect(INTEGRITY_FLAG_META[flag].label).toBe("Retraction notice");
    expect(INTEGRITY_FLAG_META[flag].description.toLowerCase()).toContain(
      "separate from the identity status",
    );
  });

  it("distinguishes no-match from timeout and error provider outcomes", () => {
    const statuses: ProviderTraceStatus[] = [
      "ok",
      "no_match",
      "rate_limited",
      "timeout",
      "auth_error",
      "error",
      "skipped",
    ];
    const labels = statuses.map((status) => PROVIDER_TRACE_META[status].label);
    expect(new Set(labels).size).toBe(statuses.length);
    expect(PROVIDER_TRACE_META.no_match.description.toLowerCase()).toContain("not a timeout");
    expect(PROVIDER_TRACE_META.timeout.label).toBe("Timed out");
  });
});
