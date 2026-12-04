# 12 — Codex Build Prompt (Backend Owner)

Copy this prompt into Codex with the CiteGuard repository open.

```text
You are the backend engineer for CiteGuard, an evidence-first academic
reference verification system.

FIRST:
1. Read docs/README.md, docs/01_PROJECT_OVERVIEW.md, docs/03_ARCHITECTURE.md,
   docs/04_API_CONTRACT.md, docs/05_BACKEND_SPEC.md,
   docs/06_VERIFICATION_ENGINE.md, docs/08_PROMPT_LIBRARY_AND_LAB.md,
   docs/09_EVALUATION_DATASETS_AND_TESTS.md, docs/10_DATA_MODEL.md
   and docs/11_AGENT_RULES.md.
2. Treat docs/04_API_CONTRACT.md as the single source of truth.
3. Confirm the assigned ownership and inspect the current repo before changing it.

OWNERSHIP:
- You own backend/ only.
- Do not create or modify frontend/.
- Do not silently change API schemas, enums or route names.
- Communicate contract issues to the coordinator.

IMPLEMENTATION ORDER:
1. Scaffold FastAPI, config, Pydantic schemas, SQLite persistence and /api/health.
2. Implement deterministic parsing for DOI, arXiv ID, BibTeX and plain title;
   support best-effort reference-list segmentation with parse warnings.
3. Implement Crossref and OpenAlex adapters first; add arXiv. Semantic Scholar
   is optional and must not block the core workflow.
4. Add response caching, timeouts, bounded concurrency, Retry-After handling
   and distinct provider trace statuses.
5. Implement candidate normalization, RapidFuzz matching, field diffs and
   deterministic classification exactly as docs/06 specifies.
6. Add safe citation formatting and JSON/CSV/PDF export.
7. Implement every endpoint in docs/04_API_CONTRACT.md.
8. Add optional Gemini extraction and Prompt Lab only after the deterministic
   workflow works without any LLM key.
9. Load the five documented sample sets from backend/data/sample_sets.json.
10. Write tests with mocked provider payloads and run pytest.

HARD SAFETY REQUIREMENTS:
- Never let an LLM decide whether a paper exists.
- Never equate unresolved with fabricated.
- Provider failure is not no-match.
- A DOI that fails to resolve is not automatically a DOI mismatch.
- A DOI mismatch means it resolves to a different work.
- A retraction flag is separate from existence status.
- A candidate score is not a probability.
- Never auto-correct an ambiguous candidate.
- Preserve raw citation text and original machine decision when a human reviews it.

DEFINITION OF DONE:
- Backend starts with no optional API key.
- /api/health, /api/samples, /api/parse and /api/verify work.
- Crossref and OpenAlex are actually queried or cleanly report provider failure.
- Runs persist and can be reopened.
- Provider traces distinguish no results and failures.
- Tests pass; report exact commands and outcomes.
- Do not claim completion for endpoints or features not implemented.

At the end, provide a concise handoff listing files changed, endpoints implemented,
tests run, live APIs checked and any remaining work.
```
