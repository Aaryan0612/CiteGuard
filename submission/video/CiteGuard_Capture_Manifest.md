# CiteGuard — Live Application Capture & Asset Manifest

All product demonstrations inside [CiteGuard_Submission_Demo.mp4](CiteGuard_Submission_Demo.mp4), [CiteGuard_Launch_Teaser.mp4](CiteGuard_Launch_Teaser.mp4), and [CiteGuard_Launch_Film.mp4](CiteGuard_Launch_Film.mp4) use genuine frames captured directly from Google Chrome (`1440 × 810` @ `2x` device scale factor -> `2880 × 1620` lossless PNG) interacting live with CiteGuard's React frontend (`http://localhost:5173`) and FastAPI + SQLite backend (`http://127.0.0.1:8000`).

---

## 1. Live Browser Capture Sequences (`work/captures/`)

| Clip ID | Scene(s) | Captured Frame Count | Real Interaction Recorded | SQLite / API Integrity |
|---|---|---|---|---|
| `cap_dashboard` | Scene 3 | `21` | Live Dashboard load (`Online` health badge, aggregate audit ledger counts, smooth scroll). | Read-only `GET /api/runs` & `/api/health`. |
| `cap_verify_parse` | Scene 5A | `60` | Navigate Dashboard -> `/verify`, switch to `Bibliography`, click `Set 1 — Valid`, ensure `arXiv` checked, click `Preview parsed entries`, scroll extracted cards. | Local `POST /api/parse` (zero provider calls). |
| `cap_verify_run_v01` | Scene 5B, Teaser Beat 3 | `53` | Click `Run verification` on `Set 1 — Valid`, wait for live run completion, click Row 00 (`V01` Walters & Wilder 2023), scroll drawer through field table & APA 7/IEEE/BibTeX citation. | Temporary recording run `82aa8f6a-3d11-4f48-888e-b26d695b8b54` cleaned up cleanly afterward (`DELETE /api/runs/...`) to keep the 9 existing audits untouched. |
| `cap_tc03_f01` | Scene 5C, Teaser Beat 3 | `33` | Open `CS33-SET-03-INCORRECT` (`f4b4d777-fc53-49da-b870-0031c36d886e`), inspect `F01` (*Vaswani & Smith, 2019, Attention Is All You Need, Nature*), scroll author/year/venue mismatches & arXiv `1706.03762`. | Existing persisted Case Study 33 run. |
| `cap_i01_u01` | Scene 5D | `58` | Open `CS33-SET-02-INCOMPLETE` (`f764e8d9-...`, `I01` frames `0–26`), then switch to `CS33-SET-04-UNRESOLVED` (`313537bc-...`, `U01` frames `27–57`) and scroll drawer down to `Provider traces` (`404` DOI lookup). | Existing persisted Case Study 33 runs. |
| `cap_tc05_e02` | Scene 5E, Teaser Beat 3 | `31` | Open `CS33-SET-05-EDGE-CASES` (`636c94c4-...`), inspect `E02` (*Wakefield et al., 1998, The Lancet*), scroll to `Retraction notice` (`10.1016/s0140-6736(10)60175-4`) & `Correction notice`. | Existing persisted Case Study 33 run. |
| `cap_post_audit` | Scene 5F | `44` | On `CS33-SET-01-VALID` (`e9cf4aeb-...`), inspect `V01` field comparisons, close drawer, click `Export` dropdown showing `JSON`, `CSV`, and `PDF audit report`. | Existing persisted Case Study 33 run. |
| `cap_prompt_lab` | Scene 6 | `65` | Navigate to `/prompts`, inspect Prompt Lab controls & template accordion cards (paired in Scene 6 with full captured run `prompt_lab_dry_run.png` & live `gemini-3.5-flash-lite` scorecard). | Zero destructive DB edits. |
| `cap_history` | Scene 8 | `28` | Navigate to `/history`, type `"CS33"` into audit search filter, reload page cleanly (`Page.reload`) confirming SQLite persistence intact. | Preserved all `9` stored runs (`29` refs, `135` candidates, `85` traces, `1` review event). |

---

## 2. Static & Vector Project Assets Reused

- [workflow.png](work/assets/workflow.png) — High-resolution workflow diagram copied from [submission/diagrams/citeguard_workflow.png](../diagrams/citeguard_workflow.png) (`1568 × 5658`).
- [prompt_lab_dry_run.png](work/assets/prompt_lab_dry_run.png) — Real `/prompts` full-page comparison output copied from [submission/evidence/screenshots/prompt_lab_dry_run.png](../evidence/screenshots/prompt_lab_dry_run.png).
- [tc01_matrix.png](work/assets/tc01_matrix.png) — Real `CS33-SET-01-VALID` results matrix copied from [submission/evidence/screenshots/TC01_results_matrix.png](../evidence/screenshots/TC01_results_matrix.png).
- [CiteGuard_Poster.jpg](CiteGuard_Poster.jpg) — Settled `1920 × 1080` poster frame exported from `CiteGuard_Launch_Film.mp4` at `t = 39.20s`.

## 3. Launch Film Evidence

- `CiteGuard_Launch_Film.mp4` uses live product captures from `cap_tc03_f01`, `cap_verify_run_v01`, and `cap_tc05_e02`; the source frames show the real CiteGuard UI and the corresponding field/evidence results.
- The opening citation card is marked `ILLUSTRATIVE TEST ENTRY`; its intentionally altered metadata is a demonstration fixture, not a claim about the cited paper.

## 4. Privacy & Honesty Verification

- Zero personal emails, passwords, API keys, `.env` values, or private user rows appear in any frame.
- `semantic_scholar` remained disabled/unconfigured; live provider footage strictly shows `Crossref`, `OpenAlex`, and `arXiv`.
- All quoted live Gemini metrics (`14/15` sequential completions, `1` transient `ServerError`, `V1=2/5`, `V2=5/5`, `V3` missing `I01`) match [prompt_lab_live_sequential.json](../evidence/prompt_lab_live_sequential.json) and [prompt_comparison.md](../evaluation/prompt_comparison.md).
