import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderApp } from "@/test/render";
import { errorResponse, installMockApi, jsonResponse, offlineFetch } from "@/test/mock-api";
import {
  emptyRunsFixture,
  healthFixture,
  parseFixture,
  runDetailFixture,
  runsFixture,
  samplesFixture,
} from "@/test/fixtures";

const health = () => jsonResponse(healthFixture);
const emptyRuns = () => jsonResponse(emptyRunsFixture);

describe("route smoke tests", () => {
  it("renders the dashboard with the stored empty state", async () => {
    installMockApi({ health: health(), runs: emptyRuns() });
    renderApp("/");

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: /reference verification, with the evidence attached/i,
      }),
    ).toBeInTheDocument();
    expect(await screen.findByText("No audits yet")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /start your first audit/i })).toBeInTheDocument();
    expect(screen.getByText(/how citeguard decides/i)).toBeInTheDocument();
  });

  it("renders the verify workspace", async () => {
    installMockApi({ health: health(), samples: jsonResponse(samplesFixture) });
    renderApp("/verify");

    expect(
      await screen.findByRole("heading", { level: 1, name: "New verification" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Run label")).toBeInTheDocument();
    expect(screen.getByLabelText("References")).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: /set 1 - valid/i })).toBeInTheDocument();
  });

  it("renders the history empty state", async () => {
    installMockApi({ health: health(), runs: emptyRuns() });
    renderApp("/history");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Audit history" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("No stored audits yet")).toBeInTheDocument();
  });

  it("renders Prompt Lab with no result yet", async () => {
    installMockApi({ health: health() });
    renderApp("/prompts");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Prompt Lab" }),
    ).toBeInTheDocument();
    expect(screen.getByText("No comparison has been run yet")).toBeInTheDocument();
    expect(screen.getByText("V1 · Naive zero-shot")).toBeInTheDocument();
  });

  it("renders the About page", async () => {
    installMockApi({ health: health() });
    renderApp("/about");

    expect(
      await screen.findByRole("heading", { level: 1, name: "About CiteGuard" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "How a result is decided" })).toBeInTheDocument();
  });

  it("renders the not-found page for an unknown route", async () => {
    installMockApi({ health: health() });
    renderApp("/does-not-exist");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
  });

  it("renders a stored run and its reference matrix", async () => {
    installMockApi({
      health: health(),
      runs: jsonResponse(runsFixture),
      run: jsonResponse(runDetailFixture),
    });
    renderApp("/runs/run_test");

    expect(
      await screen.findByRole("heading", {
        level: 1,
        name: "Transformer bibliography test",
      }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Reference results")).toBeInTheDocument();
    expect(screen.getByText(/1 reference carries a retraction notice/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /show retraction flags/i })).toBeInTheDocument();
    expect(screen.getAllByText("Verified match").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Unresolved").length).toBeGreaterThan(0);
  });

  it("renders a clear not-found state for a missing run", async () => {
    installMockApi({
      health: health(),
      runs: jsonResponse(runsFixture),
      run: errorResponse(404, "RUN_NOT_FOUND", "No run exists with that id."),
    });
    renderApp("/runs/missing_run");

    expect(await screen.findByText("Audit not found")).toBeInTheDocument();
    expect(screen.getByText(/no stored run with this id/i)).toBeInTheDocument();
  });
});

describe("backend offline and evidence inspector", () => {
  it("shows an actionable offline banner instead of fake dashboard data", async () => {
    offlineFetch();
    renderApp("/");

    expect(
      await screen.findAllByText(/the citeguard api is not reachable/i),
    ).not.toHaveLength(0);
    expect(screen.getByRole("button", { name: /retry connection/i })).toBeInTheDocument();
    expect(screen.getByText("Dashboard data comes from the backend")).toBeInTheDocument();
  });

  it("opens the evidence inspector from a deep link", async () => {
    installMockApi({
      health: health(),
      runs: jsonResponse(runsFixture),
      run: jsonResponse(runDetailFixture),
    });
    renderApp("/runs/run_test?inspect=ref_1");

    const dialog = await screen.findByRole("dialog");
    expect(
      await within(dialog).findByRole("heading", { name: "Reference 01" }),
    ).toBeInTheDocument();

    expect(within(dialog).getByRole("heading", { name: "Field comparison" })).toBeInTheDocument();
    expect(within(dialog).getByRole("heading", { name: "Candidate records" })).toBeInTheDocument();
    expect(within(dialog).getByRole("heading", { name: "Provider traces" })).toBeInTheDocument();
    expect(within(dialog).getByRole("heading", { name: "Correction preview" })).toBeInTheDocument();
    expect(within(dialog).getByRole("heading", { name: "Human review" })).toBeInTheDocument();
    expect(within(dialog).getAllByText("Retraction notice").length).toBeGreaterThan(0);
    expect(within(dialog).getAllByText(/retraction published 2024-06-01/i).length).toBeGreaterThan(0);
    expect(within(dialog).getByRole("tab", { name: "APA 7" })).toBeInTheDocument();
    expect(within(dialog).getByRole("tab", { name: "IEEE" })).toBeInTheDocument();
    expect(within(dialog).getByRole("tab", { name: "BibTeX" })).toBeInTheDocument();
    const sourceLinks = within(dialog).getAllByRole("link", { name: /open source record/i });
    expect(
      sourceLinks.some(
        (link) => link.getAttribute("href") === "https://example.org/crossref/record",
      ),
    ).toBe(true);
    expect(within(dialog).getByRole("button", { name: /save review/i })).toBeDisabled();
    expect(within(dialog).getByText("No match")).toBeInTheDocument();
    expect(within(dialog).getByText("Timed out")).toBeInTheDocument();
    expect(within(dialog).getByText("Skipped")).toBeInTheDocument();
  });
});

describe("verification workflow", () => {
  it("validates input, previews parsing, and submits the contract payload", async () => {
    const user = userEvent.setup();
    const fetchMock = installMockApi({
      health: health(),
      samples: jsonResponse(samplesFixture),
      parse: jsonResponse(parseFixture),
      verify: jsonResponse(runDetailFixture),
      run: jsonResponse(runDetailFixture),
      runs: jsonResponse(runsFixture),
    });
    renderApp("/verify");

    const runButton = await screen.findByRole("button", { name: /run verification/i });
    expect(runButton).toBeDisabled();
    expect(screen.getByText(/add a run label/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText("Run label"), "Transformer audit");
    await user.type(
      screen.getByLabelText("References"),
      "Vaswani, A., et al. (2017). Attention Is All You Need. Advances in Neural Information Processing Systems.",
    );
    expect(runButton).toBeEnabled();

    await user.click(screen.getByRole("button", { name: /preview parsed entries/i }));
    expect(await screen.findByText(/1 entry detected/i)).toBeInTheDocument();
    expect(screen.getAllByText("Attention Is All You Need").length).toBeGreaterThan(0);

    await user.click(screen.getByRole("button", { name: /run verification/i }));
    expect(
      await screen.findByRole("heading", { level: 1, name: "Transformer bibliography test" }),
    ).toBeInTheDocument();

    const verifyCall = fetchMock.mock.calls.find(([input]) =>
      String(input).endsWith("/api/verify"),
    );
    expect(verifyCall).toBeTruthy();
    const payload = JSON.parse(String(verifyCall?.[1]?.body));
    expect(payload.label).toBe("Transformer audit");
    expect(payload.input_mode).toBe("auto");
    expect(payload.use_llm_extraction).toBe(false);
    expect(payload.providers).toEqual(["crossref", "openalex"]);
    expect(payload.raw_text).toContain("Attention Is All You Need");
  });
});
