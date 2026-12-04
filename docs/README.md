# CiteGuard — Final Project & Engineering Pack

**Product:** CiteGuard — Evidence-First Academic Reference Verification  
**Assignment:** AI Tools & Prompt Engineering, Case Study 33  
**Implementation:** React + TypeScript + Vite + Tailwind/shadcn/ui; Python + FastAPI; SQLite  
**Coding-agent split:** Codex owns `backend/`; Antigravity owns `frontend/`.

## Read order

1. `01_PROJECT_OVERVIEW.md` — problem, users, product scope and principles.
2. `02_RESEARCH_AND_PRIOR_ART.md` — literature and existing systems.
3. `03_ARCHITECTURE.md` — component boundaries and request lifecycle.
4. `04_API_CONTRACT.md` — the single source of truth for frontend/backend integration.
5. `05_BACKEND_SPEC.md` — Codex's implementation instructions.
6. `06_VERIFICATION_ENGINE.md` — candidate matching, status decisions and correction safety.
7. `07_FRONTEND_UI_UX_SPEC.md` — Antigravity's UI and UX instructions.
8. `08_PROMPT_LIBRARY_AND_LAB.md` — production prompts and assignment prompt experiment.
9. `09_EVALUATION_DATASETS_AND_TESTS.md` — controlled data, expected outcomes and metrics.
10. `10_DATA_MODEL.md` — persistent storage schema.
11. `11_AGENT_RULES.md` — shared collaboration and safety rules.
12. `12_CODEX_BUILD_PROMPT.md` — copy-paste task for Codex.
13. `13_ANTIGRAVITY_BUILD_PROMPT.md` — copy-paste task for Antigravity.
14. `14_IMPLEMENTATION_RUNBOOK.md` — local setup, launch, testing and troubleshooting.
15. `15_CASE_STUDY_MAPPING.md` — assignment deliverables and evidence checklist.

## Repository layout

```text
citeguard/
├── docs/                         # this documentation pack
├── backend/                      # Codex-owned
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── database.py
│   │   ├── api/routes.py
│   │   ├── extraction/
│   │   ├── providers/
│   │   ├── verification/
│   │   └── reporting/
│   ├── data/sample_sets.json
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/                     # Antigravity-owned
│   ├── src/
│   │   ├── types/api.ts
│   │   ├── lib/api.ts
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── .gitignore
└── README.md
```

## Contract authority

`04_API_CONTRACT.md` is the only authoritative frontend/backend contract. If another document conflicts with it, follow the API contract and update the conflicting document before implementation. Do not silently invent endpoint names or fields.

## Product principles

- Scholarly records, not LLM memory, provide evidence for reference identity.
- An LLM may assist with extraction and explanation; it cannot decide ground truth.
- `unresolved` does not mean fabricated.
- Existence status and publication-integrity flags are separate.
- Every result exposes provider coverage, source records and field-level differences.
- Heuristic scores are ranking signals, not probabilities.
- Corrected citations are proposals; the original citation is preserved.
- A result is not "working" until the app has been run and tested.

## Two-hour target versus complete capstone

The first two-hour sprint should aim for a real vertical slice: paste citation → call at least Crossref and OpenAlex → compare metadata → display evidence → save a run. Do not pretend this also completes every provider, all prompt experiments, the 100-item benchmark, file extraction, native PDF export or final submission report.

The engineering specifications define the complete target. Agents should implement the vertical slice first and keep the architecture extensible.

## Definition of done

- Backend and frontend start using documented commands.
- `GET /api/health` works and accurately reports provider/LLM availability.
- A known DOI and a title-only reference can be tested against live scholarly providers.
- A controlled author/year/venue mutation is displayed in the field diff.
- Provider timeout, rate limit and no-result are distinct.
- An unknown entry is not declared fabricated solely because it is not found.
- A saved run can be reopened.
- JSON and CSV exports are valid; PDF export is tested if implemented.
- Backend tests and frontend build pass.
- Screenshots and final report contain actual outputs only.

## Included documents

- `01_PROJECT_OVERVIEW.md`
- `02_RESEARCH_AND_PRIOR_ART.md`
- `03_ARCHITECTURE.md`
- `04_API_CONTRACT.md`
- `05_BACKEND_SPEC.md`
- `06_VERIFICATION_ENGINE.md`
- `07_FRONTEND_UI_UX_SPEC.md`
- `08_PROMPT_LIBRARY_AND_LAB.md`
- `09_EVALUATION_DATASETS_AND_TESTS.md`
- `10_DATA_MODEL.md`
- `11_AGENT_RULES.md`
- `12_CODEX_BUILD_PROMPT.md`
- `13_ANTIGRAVITY_BUILD_PROMPT.md`
- `14_IMPLEMENTATION_RUNBOOK.md`
- `15_CASE_STUDY_MAPPING.md`
- `AGENTS.md`
- `CONSOLIDATION_NOTE.md`
