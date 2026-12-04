# CiteGuard — Evidence-First Academic Reference Verification

**CiteGuard** is a local-first, evidence-first academic reference verification assistant built for **B.Tech CSE — AI Tools & Prompt Engineering (Case Study 33)**. It audits bibliographies (including AI-generated citations) against real scholarly registries—**Crossref**, **OpenAlex**, **arXiv**, and optionally **Semantic Scholar**—to separate fabricated or corrupted citations from legitimate works without letting an LLM decide ground truth.

---

## Key Capabilities

- **Multi-format deterministic extraction** (`POST /api/parse`): Segments and parses APA, IEEE, MLA, BibTeX, bare DOIs, arXiv IDs/URLs, plain titles, and wrapped multi-line bibliographies while preserving `raw_text` verbatim. Optional Gemini extraction (`EXTRACT-01`) assists on messy inputs with strict JSON validation and deterministic fallback.
- **Multi-provider async retrieval**: Queries Crossref, OpenAlex, arXiv, and optional Semantic Scholar concurrently with bounded semaphores, SQLite response caching (`provider_cache`), `Retry-After` backoff, and explicit `ProviderTrace` outcomes (`ok`, `no_match`, `rate_limited`, `timeout`, `auth_error`, `error`, `skipped`).
- **Deterministic verification & safety policy** (`POST /api/verify`):
  - Assigns one primary status: `verified_match`, `metadata_mismatch`, `incomplete`, `unresolved`, or `conflicting_records`.
  - Computes field-level comparisons (`title`, `authors`, `year`, `venue`, `doi`, `arxiv_id`).
  - Separates independent integrity flags (`retraction_notice`, `correction_notice`, `expression_of_concern`, `preprint_only`, `preprint_vs_published`, `doi_mismatch`, `doi_not_resolved`, `potential_duplicate`, `missing_*`).
  - Never treats provider errors as `no_match`, never marks `unresolved` entries as fabricated from absence alone, and treats `match_score` (`0–100`) strictly as a ranking heuristic rather than a probability.
- **Safe citation formatting & exports** (`GET /api/runs/{run_id}/export`): Generates APA 7 (including volume, issue, pages, and article numbers), IEEE, and BibTeX proposals only when candidate identity is strong and unambiguous, preserving original article titles separately from retraction notices. Exports complete runs as **JSON**, **CSV**, and **ReportLab PDF**.
- **Audit history & immutable human review** (`GET /api/runs`, `PATCH /api/runs/{run_id}/references/{ref_id}/review`, `DELETE /api/runs/{run_id}`): Persists runs, candidate snapshots, provider traces, and human review events (`review_events`) in SQLite WAL mode.
- **Case Study 33 Prompt Lab** (`POST /api/prompts/compare`): Compares three progressively engineered prompts (`v1_naive`, `v2_structured`, `v3_evidence_grounded`) in dry-run or live Gemini mode while keeping deterministic status authoritative.

---

## Technology Stack

- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, SQLite (WAL mode + foreign keys), HTTPX, RapidFuzz, `bibtexparser`, ReportLab, optional `google-genai`, Pytest / Pytest-Asyncio.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Radix UI / shadcn-style components, TanStack Query, React Router, Vitest.

---

## Repository Structure

```text
CiteGuard/
├── backend/              # FastAPI API, extraction, providers, verification, exports, tests
│   ├── app/
│   ├── data/             # Case Study 33 starter sample_sets.json & local SQLite DB (gitignored)
│   ├── tests/            # 35 offline tests + 1 live provider smoke test
│   ├── requirements.txt
│   └── .env.example
├── frontend/             # React + TypeScript + Vite UI (consumed via http://localhost:8000/api)
├── docs/                 # Locked API contract (docs/04_API_CONTRACT.md) & engineering specs
└── submission/           # Case Study 33 evaluation package, diagrams, exports, screenshots, report
```

---

## Quick Start

### 1. Backend (`http://127.0.0.1:8000`)
```bash
cd backend
cp .env.example .env   # optional: add GEMINI_API_KEY / GEMINI_MODEL or provider keys
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `GET http://127.0.0.1:8000/api/health` (starts cleanly even with no API keys)

### 2. Frontend (`http://localhost:5173`)
```bash
cd frontend
npm install
npm run dev
```

### 3. Tests
```bash
# Backend offline suite (35 tests)
cd backend && .venv/bin/pytest -v -m "not live"

# Backend live scholarly provider smoke test
cd backend && .venv/bin/pytest -v -m live

# Frontend typecheck, test suite, and production build
cd frontend && npm test && npm run build
```

---

## Submission & Evaluation Package

All Case Study 33 deliverables live under [submission/](submission/README.md):
- **Final Report PDF:** [submission/CiteGuard_Final_Report.pdf](submission/CiteGuard_Final_Report.pdf)
- **Demo Script:** [submission/DEMO_SCRIPT.md](submission/DEMO_SCRIPT.md)
- **8-minute product demo:** [CiteGuard_Submission_Demo.mp4](submission/video/CiteGuard_Submission_Demo.mp4) — full academic walkthrough with embedded captions.
- **40-second cinematic launch film:** [CiteGuard_Launch_Film.mp4](submission/video/CiteGuard_Launch_Film.mp4) — Sarvam narration, burned-in captions, music, and sound cues.
- **22-second teaser:** [CiteGuard_Launch_Teaser.mp4](submission/video/CiteGuard_Launch_Teaser.mp4).
- **Video package:** [storyboard](submission/video/CiteGuard_Storyboard.md), [narration script](submission/video/CiteGuard_Video_Script.md), [poster](submission/video/CiteGuard_Poster.jpg), and [video QA](submission/video/CiteGuard_Video_QA.md).
- **Evaluation Datasets & Formal Tests:** [ground_truth_reference_sets.json](submission/evaluation/ground_truth_reference_sets.json), [reference_sets.md](submission/evaluation/reference_sets.md), [test_cases.md](submission/evaluation/test_cases.md)
- **Three-Prompt Comparison:** [prompt_comparison.md](submission/evaluation/prompt_comparison.md)
- **Workflow Diagrams:** [citeguard_workflow.mmd](submission/diagrams/citeguard_workflow.mmd), [citeguard_workflow.svg](submission/diagrams/citeguard_workflow.svg), [citeguard_workflow.png](submission/diagrams/citeguard_workflow.png)
- **Stored Records, Screenshots & Exports:** [stored_records_manifest.md](submission/evidence/stored_records_manifest.md), [screenshots/](submission/evidence/screenshots/), [exports/](submission/evidence/exports/)
- **Evaluation Summary:** [evaluation_summary.md](submission/report_materials/evaluation_summary.md)
