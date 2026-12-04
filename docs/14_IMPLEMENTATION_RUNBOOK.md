# 14 — Implementation Runbook

## 1. Prerequisites

- Python 3.11 or newer.
- Node.js LTS and npm.
- Git.
- Optional Gemini API key for live prompt experiments and LLM extraction.
- Optional OpenAlex and Semantic Scholar API keys to raise quotas or enable optional provider access.

## 2. Initial setup

From the repository root:

```bash
mkdir -p backend frontend
```

Place this documentation pack under `docs/`. Create `.gitignore` before adding local secrets or database files.

Suggested `.gitignore` entries:
```gitignore
.env
.env.*
!.env.example
__pycache__/
.pytest_cache/
.venv/
node_modules/
dist/
backend/data/*.db
backend/data/*.sqlite*
*.log
.DS_Store
```

## 3. Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger docs: http://localhost:8000/docs  
Health: http://localhost:8000/api/health

## 4. Frontend setup

In a second terminal:
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## 5. Tests and builds

Backend:
```bash
cd backend
pytest -q
```

Frontend:
```bash
cd frontend
npm run build
```

Use mocked HTTP payloads in unit/API tests. Regular CI should not depend on live scholarly APIs. Keep live provider smoke tests as optional/manual tests.

## 6. Live smoke test

Use:
- a verified DOI from Set 1;
- a title-only reference from Set 2;
- a controlled metadata mutation from Set 3;
- a synthetic unknown citation from Set 4;
- the retracted paper from Set 5.

Confirm:
- DOI exact lookup works;
- title-only retrieval returns candidates;
- Frankenstein citation shows exact field mismatches;
- unknown citation is unresolved, not called fake;
- retraction flag appears separately if the provider supplies evidence;
- provider errors are distinct from no-match.

## 7. Troubleshooting

- `CORS` errors: confirm frontend origin is in FastAPI allowlist.
- Provider timeout/429: verify trace status, obey Retry-After, reduce concurrency; do not label as no-match.
- Gemini unavailable: core verification should still work without the key.
- SQLite locked: confirm one app process, WAL mode and transaction boundaries.
- Frontend schema errors: compare TypeScript interfaces with `04_API_CONTRACT.md`.
- No candidate result: show unresolved with queried source coverage; do not state the work is fake.

## 8. Final release checklist

- Freeze code commit.
- Record package/runtime versions.
- Run unit and API tests.
- Build frontend.
- Run manual live smoke tests.
- Capture real screenshots.
- Export actual verification JSON/CSV/PDF.
- Complete prompt experiment with raw outputs.
- Complete final PDF report with measured results only.
- Record limitations, including sources not queried or unavailable.
