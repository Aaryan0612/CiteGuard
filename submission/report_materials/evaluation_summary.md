# CiteGuard Case Study 33 — Evaluation Summary

## 1. Purpose of the Evaluation

This evaluation validates **CiteGuard**—an evidence-first academic reference verification assistant—against a frozen 15-reference controlled dataset across five categories, five formal test cases (`TC01`–`TC05`), SQLite persistence checks, report exports (JSON, CSV, PDF), and Case Study 33's three-prompt engineering comparison framework.

---

## 2. Five Controlled Reference Sets & Results

All 15 references in [ground_truth_reference_sets.json](../evaluation/ground_truth_reference_sets.json) (see readable summary in [reference_sets.md](../evaluation/reference_sets.md)) were verified against live **Crossref**, **OpenAlex**, and **arXiv** APIs (`providers: ["crossref", "openalex", "arxiv"]`).

| Set Label | Run ID | Total | Expected Status | Actual Outputs |
|---|---|---|---|---|
| `CS33-SET-01-VALID` | `e9cf4aeb-3b5b-402c-af60-b32f35649310` | 3 | `3 × verified_match` | `3 × verified_match` (`V01`, `V02`, `V03`) |
| `CS33-SET-02-INCOMPLETE` | `f764e8d9-7f8f-4cb4-b840-4a0dc88402dd` | 3 | `3 × incomplete` | `3 × incomplete` (`I01`, `I02`, `I03`) |
| `CS33-SET-03-INCORRECT` | `f4b4d777-fc53-49da-b870-0031c36d886e` | 3 | `3 × metadata_mismatch` | `3 × metadata_mismatch` (`F01`, `F02` with `doi_mismatch`, `F03`) |
| `CS33-SET-04-UNRESOLVED` | `313537bc-fead-4edd-b11f-d3830f07b7d9` | 3 | `3 × unresolved` | `3 × unresolved` (`U01` with `doi_not_resolved`, `U02`, `U03`) |
| `CS33-SET-05-EDGE-CASES` | `636c94c4-ad78-4273-b8b3-be784d30426d` | 3 | `3 × verified_match` (with edge flags) | `3 × verified_match` (`E01` `preprint_only`, `E02` `retraction_notice` + `correction_notice`, `E03` `preprint_vs_published`) |

---

## 3. Quantitative Metrics (Small Controlled Evaluation Set)

> **Scope Caveat:** This is a **small controlled demonstration ($N = 15$)** designed to test targeted CiteGuard behaviours, not a statistically generalizable academic benchmark.

- **References evaluated:** `15`
- **Correctly classified primary statuses:** `15 / 15`
- **Accuracy on this controlled set:** `100.0%` (`1.0000`)
- **False-positive mismatches on genuine valid/edge references (`V01–V03`, `E01–E03`):** `0 / 6` (`0.0%`)
- **Unresolved rate:** `3 / 15` (`20.0%`, corresponding strictly to the 3 synthetic entries `U01–U03`)
- **Provider errors/outages during the 5 runs:** `0` (`crossref`, `openalex`, and `arxiv` all responded with `ok` or `no_match` across all 15 references)

### Per-Class Breakdown

| Class | Support | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|---|
| `verified_match` | 6 | 6 | 0 | 0 | 1.00 | 1.00 |
| `incomplete` | 3 | 3 | 0 | 0 | 1.00 | 1.00 |
| `metadata_mismatch` | 3 | 3 | 0 | 0 | 1.00 | 1.00 |
| `unresolved` | 3 | 3 | 0 | 0 | 1.00 | 1.00 |
| `conflicting_records` | 0 | 0 | 0 | 0 | N/A | N/A |

---

## 4. Formal Test Cases (`TC01`–`TC05`)

All five formal test cases documented in [test_cases.md](../evaluation/test_cases.md) achieved **PASS** on live execution:
- **TC01 (`V01`):** `verified_match`, `match_score=100.0`, full APA 7 (`13(1), Article 14045`), IEEE (`vol. 13, no. 1, Art. no. 14045`), and BibTeX (`eid = {14045}`). Evidence: [TC01 screenshot](../evidence/screenshots/TC01_valid_reference.png), [results matrix](../evidence/screenshots/TC01_results_matrix.png).
- **TC02 (`I01`):** `incomplete`, flags `missing_year`, `missing_venue`, `missing_doi`, original text preserved. Evidence: [TC02 screenshot](../evidence/screenshots/TC02_incomplete_reference.png).
- **TC03 (`F01`):** `metadata_mismatch`, flags `author_mismatch`, `year_mismatch`, `venue_mismatch`, matched arXiv `1706.03762v7`. Evidence: [TC03 screenshot](../evidence/screenshots/TC03_metadata_mismatch.png).
- **TC04 (`U01`):** `unresolved` (`no_candidate_match`) with `doi_not_resolved` on HTTP 404 DOI lookup; never labeled fabricated. Evidence: [TC04 screenshot](../evidence/screenshots/TC04_unresolved_reference.png).
- **TC05 (`E02`):** `verified_match` with independent `retraction_notice` and `correction_notice` citing `10.1016/s0140-6736(10)60175-4` and `10.1016/s0140-6736(04)15715-2`, while preserving the original article title cleanly. Evidence: [TC05 screenshot](../evidence/screenshots/TC05_retraction_notice.png).

---

## 5. Prompt Engineering Comparison Findings

- All three prompt versions (`v1_naive`, `v2_structured`, `v3_evidence_grounded`) were executed both in dry-run mode and **live** via `POST /api/prompts/compare` (`dry_run: false`, model `gemini-3.5-flash-lite`) across `V01`, `I01`, `F01`, `U01`, and `E02` alongside live retrieved scholarly records and CiteGuard's deterministic statuses ([prompt_comparison.md](../evaluation/prompt_comparison.md), [prompt_lab_live.json](../evidence/prompt_lab_live.json), [prompt_lab_live_sequential.json](../evidence/prompt_lab_live_sequential.json)).
- **Live JSON validity & reliability:** Single-batch burst execution achieved `9 / 15` (`60.0%`) structured JSON completions (`6` transient Gemini preview `ServerError` failures); spaced sequential execution (`2.5s` pacing) achieved `14 / 15` (`93.3%`, with `V01` V3 hitting `1` transient `ServerError` after succeeding at `1240ms` in the batch run).
- **Prompt fidelity findings:**
  - `v1_naive` achieved only `2 / 5` status matches in sequential Run B, hallucinated a wrong journal (*Journal of Librarianship and Information Science* instead of *Scientific Reports*) on `I01`, conflated retraction with `metadata_mismatch` on `E02`, and claimed `U01` was *"fabricated"* without database proof.
  - `v2_structured` achieved `5 / 5` status matches in Run B when completed cleanly, catching `incomplete` on `I01` while still speculating on synthetic `U01` buzzwords from parametric priors.
  - `v3_evidence_grounded` never hallucinated outside metadata, maintained neutral `unresolved` wording on `U01`, and flagged `E02` retraction separately, while classifying `I01` as `verified_match` because omitted-field override rules live cleanly in CiteGuard's deterministic classifier rather than prompt prose.

---

## 6. Workflow Diagram, Persistence & Exports

- **Workflow diagram:** [citeguard_workflow.mmd](../diagrams/citeguard_workflow.mmd), rendered to [citeguard_workflow.svg](../diagrams/citeguard_workflow.svg) and [citeguard_workflow.png](../diagrams/citeguard_workflow.png), with stage-by-stage narrative in [workflow_explanation.md](../diagrams/workflow_explanation.md).
- **Persistence:** Verified in [stored_records_manifest.md](../evidence/stored_records_manifest.md) and [history_runs.png](../evidence/screenshots/history_runs.png). Across a backend restart, `GET /api/runs` and read-only SQLite inspection both confirmed 9 total runs (the 5 `CS33-SET-*` audits + 4 preserved prior audits including `CG-E2E-001 Mixed Bibliography`), 29 references, 135 candidates, 85 traces, 1 preserved review event, and 0 orphan rows.
- **Exports validated:** All 10 JSON/CSV exports (`set01_valid.*`–`set05_edge_cases.*`) and [citeguard_evaluation_report.pdf](../evidence/exports/citeguard_evaluation_report.pdf) (`6,752` bytes, verified `%PDF-` header and decompressed readable text streams) are stored in `submission/evidence/exports/`.

---

## 7. Known Limitations

1. **Transient Gemini preview `ServerError` under burst calls:** `gemini-3.5-flash-lite` preview exhibited intermittent HTTP 5xx `ServerError` responses (`6/15` in batch burst mode, `1/15` in `2.5s`-spaced sequential mode). Deterministic verification availability remained `100%` because LLM execution is strictly advisory/optional.
2. **Optional Semantic Scholar omitted from the 5-set batch:** Unauthenticated Semantic Scholar queries are susceptible to HTTP 429 rate limits, so the controlled runs used CiteGuard's three primary providers (`crossref`, `openalex`, `arxiv`).
3. **Zero `conflicting_records` sample in the 15-reference set:** The deterministic `conflicting_records` branch is verified in automated unit tests ([test_verification.py](../../backend/tests/test_verification.py)) rather than triggered by the 15 starter references.
4. **Small controlled sample size ($N=15$):** Accuracy (`15/15`) demonstrates functional correctness on the Case Study 33 scenarios, not broad prevalence across arbitrary bibliographies.
