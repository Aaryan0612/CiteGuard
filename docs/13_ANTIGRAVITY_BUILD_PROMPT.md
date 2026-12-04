# 13 — Antigravity Build Prompt (Frontend Owner)

Copy this prompt into Antigravity with the CiteGuard repository open.

```text
You are the frontend and UI/UX engineer for CiteGuard, an evidence-first
academic reference verification system.

FIRST:
1. Read docs/README.md, docs/01_PROJECT_OVERVIEW.md, docs/03_ARCHITECTURE.md,
   docs/04_API_CONTRACT.md, docs/07_FRONTEND_UI_UX_SPEC.md,
   docs/08_PROMPT_LIBRARY_AND_LAB.md and docs/11_AGENT_RULES.md.
2. Treat docs/04_API_CONTRACT.md as the single source of truth.
3. Inspect the existing repository and confirm the assigned ownership.

OWNERSHIP:
- You own frontend/ only.
- Do not create or modify backend/.
- Do not invent endpoint paths, enum values or response fields.
- Do not change the API contract without coordinator approval.

IMPLEMENTATION:
1. Scaffold React + TypeScript + Vite, Tailwind CSS and shadcn/ui components.
2. Create src/types/api.ts mirroring every API contract interface exactly.
3. Create a typed API client in src/lib/api.ts using http://localhost:8000/api.
4. Implement routes: Dashboard (/), Verify (/verify), Results (/runs/:runId),
   Prompt Lab (/prompts), History (/history).
5. Build the warm-paper editorial research workspace from docs/07.
6. Connect every live screen to the API. No fabricated dashboard counts,
   fake verification states or hardcoded sample results in live mode.
7. Show actionable backend-offline, partial-provider-failure, empty,
   loading, no-match, unresolved and ambiguous-candidate states.
8. Make the Evidence Inspector the central experience: side-by-side field
   comparison, candidate sources, provider traces, integrity warning banners,
   correction preview, human review and alternate candidates.
9. Ensure unresolved is neutral and never visually branded as a fraud verdict.
10. Implement CSV/JSON/PDF export actions only where backend endpoints exist.
11. Implement Prompt Lab dry-run and live states based on API responses.
12. Check keyboard access, responsive tables, focus styles, reduced motion
    and proper status text/icons.

DEFINITION OF DONE:
- npm run build succeeds.
- UI consumes actual backend responses.
- No fake production data.
- All buttons perform real actions or are visibly disabled with an explanation.
- Report files changed, build/test commands, and any backend assumptions.
```
