# CiteGuard — Project Handoff

CiteGuard is an evidence-first academic reference verification system for Case Study 33.

## Start here
- Read `AGENTS.md` first.
- Read `docs/README.md` for the complete specification index.
- `docs/04_API_CONTRACT.md` is the single source of truth for frontend/backend communication.

## Agent ownership
- Codex: `backend/` only. Start with `docs/12_CODEX_BUILD_PROMPT.md`.
- Antigravity: `frontend/` only. Start with `docs/13_ANTIGRAVITY_BUILD_PROMPT.md`.

## Non-negotiable
LLMs do not decide whether a paper exists. Provider absence is not proof of fabrication. Provider failures are not no-match. Scores are heuristics, not probabilities. Preserve original citation text and evidence provenance.

This package contains specifications and build prompts, not the implemented application.
