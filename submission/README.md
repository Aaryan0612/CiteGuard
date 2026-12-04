# CiteGuard Submission Package — Case Study 33

Navigation index for all evaluation, diagram, persistence, export, and report-ready deliverables under `submission/`.

| Deliverable | File Path | Status | Notes |
|---|---|---|---|
| **Final report (PDF)** | [CiteGuard_Final_Report.pdf](CiteGuard_Final_Report.pdf) | Complete | Full Case Study 33 academic report with workflow, screenshots & live results |
| **Demonstration script** | [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | Complete | Structured 6-minute end-to-end demo script (`0:00–6:00`) |
| **Cinematic launch film (MP4)** | [video/CiteGuard_Launch_Film.mp4](video/CiteGuard_Launch_Film.mp4) | Rendered | 40 seconds, 1080p30, Sarvam narration, captions, music and effects |
| **Full product demo (MP4)** | [video/CiteGuard_Submission_Demo.mp4](video/CiteGuard_Submission_Demo.mp4) | Rendered | 8 min 04 s, 1080p30, H.264 + AAC with embedded subtitles; detailed product walkthrough |
| **Launch teaser (MP4)** | [video/CiteGuard_Launch_Teaser.mp4](video/CiteGuard_Launch_Teaser.mp4) | Rendered | 22 seconds, 1080p30 standalone teaser |
| **Video poster** | [video/CiteGuard_Poster.jpg](video/CiteGuard_Poster.jpg) | Complete | Frame from the closing lockup of the 40-second launch film |
| **Video captions (SRT)** | [video/CiteGuard_Demo_Captions.srt](video/CiteGuard_Demo_Captions.srt) | Complete | 105 synchronized subtitle cues for the full demo |
| **Video narration script** | [video/CiteGuard_Video_Script.md](video/CiteGuard_Video_Script.md) | Complete | Sarvam narration and timings for the launch film and demo |
| **Video storyboard** | [video/CiteGuard_Storyboard.md](video/CiteGuard_Storyboard.md) | Complete | Scene-by-scene timings and visual treatment |
| **Video QA report** | [video/CiteGuard_Video_QA.md](video/CiteGuard_Video_QA.md) | Complete | Export/audio checks and independent-review status |
| **Ground-truth dataset (JSON)** | [evaluation/ground_truth_reference_sets.json](evaluation/ground_truth_reference_sets.json) | Complete | 15 references (5 sets × 3), independently verified `2026-12-04T20:44:33Z` |
| **Reference sets (Markdown)** | [evaluation/reference_sets.md](evaluation/reference_sets.md) | Complete | Human-readable breakdown of Sets 1–5 |
| **Five formal test cases** | [evaluation/test_cases.md](evaluation/test_cases.md) | Complete | TC01–TC05 executed live (`5/5 PASS`) |
| **Prompt comparison** | [evaluation/prompt_comparison.md](evaluation/prompt_comparison.md) | Complete (Live Gemini) | Dry-run + live `gemini-3.5-flash-lite` runs (`prompt_lab_live.json`, `prompt_lab_live_sequential.json`) |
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
| **Video capture manifest** | [video/CiteGuard_Capture_Manifest.md](video/CiteGuard_Capture_Manifest.md) | Complete | Live browser capture sequences & assets |
| **Video credits** | [video/CiteGuard_Credits.md](video/CiteGuard_Credits.md) | Complete | Voice, music, SFX, data, skills attribution |
| **Video sources & selected assets** | [video/work/](video/work/) | Complete | Launch-film HTML, selected real UI captures, audio and render scripts; large temporary intermediates are kept local |
