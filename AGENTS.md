# CiteGuard — Repository Agent Instructions

This file is intended to be copied to the repository root as `AGENTS.md` so coding agents can discover the shared constraints automatically.

Read `docs/README.md`, `docs/04_API_CONTRACT.md` and `docs/11_AGENT_RULES.md` before coding. The detailed specifications and role-specific prompts live under `docs/`.

# 11 — Shared AI Agent Rules

You are contributing to CiteGuard, an evidence-first academic reference verification system. Read this file and your assigned spec before writing code.

## Non-negotiable rules

1. Never call a reference fabricated solely because a provider returned no record.
2. Distinguish `no_match`, `rate_limited`, `timeout`, `auth_error` and `error`.
3. LLMs may extract or explain. They do not establish scholarly truth and cannot override deterministic final status.
4. Preserve the original citation text unchanged.
5. Never invent source records, metadata, test data provenance or performance metrics.
6. Every result must expose provider coverage, evidence links and field comparisons.
7. A heuristic score is not a probability.
8. Keep provider/API keys in backend environment variables only.
9. Demo data must be visibly labelled; never mix it with live results.
10. Follow the API contract exactly.
11. Do not overwrite another agent's files or silently alter the API contract.
12. Do not say the application works unless you ran it or a relevant test.

## Ownership

CURRENT BUILD OWNERSHIP

- Antigravity: backend/\*\*, backend tests and backend dependencies.
- DeepSeek Harness: frontend/\*\*, frontend tests and frontend dependencies.
- Project coordinator: root README, docs/\*\*, shared API contract,
  .gitignore and shared project configuration.

Neither implementation agent may edit the other agent's files.

The API contract is immutable unless the coordinator approves
and updates it.

- If an agent must change a shared contract, it must propose the change and wait for the coordinator to update the contract.

## Integration protocol

1. Read `04_API_CONTRACT.md`.
2. Codex creates Pydantic schemas from it and implements the backend.
3. Antigravity creates TypeScript types from the same document.
4. Codex starts the API and provides sample actual responses.
5. Antigravity tests the UI against the live API.
6. Any schema discrepancy is fixed in the contract first, then in both implementations.

## Quality rules

- Prefer explicit types and simple modules.
- Keep route handlers thin.
- Keep providers isolated behind a common interface.
- Keep classification deterministic and unit tested.
- Use bounded retries and request limits.
- Avoid overengineering, premature microservices and unnecessary authentication.
- Use comments only where they clarify non-obvious decisions.

## Required handoff report

Each agent must report:

- files created/changed;
- commands run;
- tests/builds and exact pass/fail output;
- live provider calls actually verified;
- known limitations;
- assumptions made;
- integration notes for the other agent.
