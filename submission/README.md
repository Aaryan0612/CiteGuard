# CiteGuard Submission Package — Case Study 33

Navigation index for all evaluation, diagram, persistence, export, and report-ready deliverables under `submission/`.

| Deliverable | File Path | Status | Notes |
|---|---|---|---|
| **Ground-truth dataset (JSON)** | [evaluation/ground_truth_reference_sets.json](evaluation/ground_truth_reference_sets.json) | Complete | 15 references (5 sets × 3), independently verified `2026-12-04T20:44:33Z` |
| **Reference sets (Markdown)** | [evaluation/reference_sets.md](evaluation/reference_sets.md) | Complete | Human-readable breakdown of Sets 1–5 |
| **Five formal test cases** | [evaluation/test_cases.md](evaluation/test_cases.md) | Complete | TC01–TC05 executed live (`5/5 PASS`) |
| **Prompt comparison** | [evaluation/prompt_comparison.md](evaluation/prompt_comparison.md) | Complete (Dry-run) | Full V1/V2/V3 prompts + retrieved evidence captured; live Gemini **NOT RUN** (`GEMINI_API_KEY` unset) |
| **Workflow diagram (Mermaid)** | [diagrams/citeguard_workflow.mmd](diagrams/citeguard_workflow.mmd) | Complete | Reflects actual implemented architecture |
| **Workflow diagram (SVG)** | [diagrams/citeguard_workflow.svg](diagrams/citeguard_workflow.svg) | Complete | Rendered via `@mermaid-js/mermaid-cli` |
| **Workflow diagram (PNG)** | [diagrams/citeguard_workflow.png](diagrams/citeguard_workflow.png) | Complete | High-resolution render (`-s 2`) |
| **Workflow explanation** | [diagrams/workflow_explanation.md](diagrams/workflow_explanation.md) | Complete | Stage-by-stage narrative for report/presentation |
| **Stored records manifest** | [evidence/stored_records_manifest.md](evidence/stored_records_manifest.md) | Complete | 5 CS33 run IDs + preserved history verified post-restart |
| **Real application screenshots** | [evidence/screenshots/](evidence/screenshots/) | Complete | `TC01`–`TC05`, `TC01_results_matrix.png`, `history_runs.png`, `verify_parse_preview.png`, `prompt_lab_dry_run.png` |
| **JSON & CSV exports (Sets 1–5)** | [evidence/exports/](evidence/exports/) | Complete | `set01_valid.{json,csv}` .. `set05_edge_cases.{json,csv}` validated |
| **PDF audit report** | [evidence/exports/citeguard_evaluation_report.pdf](evidence/exports/citeguard_evaluation_report.pdf) | Complete | ReportLab export for `CS33-SET-05-EDGE-CASES` (`6,752` bytes, verified readable) |
| **Raw captured evaluation JSONs** | [evidence/actual_runs_raw.json](evidence/actual_runs_raw.json), [evidence/prompt_lab_dry_run.json](evidence/prompt_lab_dry_run.json) | Complete | Unmodified API responses from live runs |
| **Consolidated evaluation summary** | [report_materials/evaluation_summary.md](report_materials/evaluation_summary.md) | Complete | Controlled metrics, TC01–TC05 summary, exports & limitations |
