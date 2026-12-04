# 07 — Frontend and UI/UX Specification (Antigravity)

**Ownership:** Antigravity exclusively owns `frontend/`. Read the API contract before coding. Never implement a fake verification result in live mode.

## 1. Stack

- React + TypeScript + Vite.
- Tailwind CSS.
- shadcn/ui primitives (Button, Badge, Card, Tabs, Table, Sheet/Drawer, Dialog, Input, Textarea, Switch, Tooltip, Skeleton, Select).
- `lucide-react`.
- React Router.
- Typed API client in `src/lib/api.ts`.
- `src/types/api.ts` mirrors `04_API_CONTRACT.md` exactly.

## 2. Product experience

CiteGuard is an evidence-first academic integrity workspace, not a chatbot and not a generic admin template.

Visual direction:
- Warm-paper / editorial research SaaS.
- Calm, precise and professional.
- Generous whitespace; readable dense tables.
- Strong typographic hierarchy.
- Restrained colour and animation.
- Avoid neon gradients, oversized decorative cards and fabricated dashboards.

### Design tokens

| Token | Value | Use |
|---|---|---|
| Canvas | `#FAFAFA` | Main background |
| Surface | `#FFFFFF` | Cards and panels |
| Border | `#E5E7EB` | Hairlines |
| Primary ink | `#0F172A` | Main text |
| Secondary ink | `#475569` | Metadata |
| Muted ink | `#94A3B8` | Timestamps |
| Primary accent | `#2563EB` | Primary action and links |
| Verified | `#ECFDF5` / `#047857` | Verified badge |
| Mismatch | `#FFFBEB` / `#B45309` | Metadata mismatch badge |
| Incomplete | `#F0F9FF` / `#0369A1` | Incomplete badge |
| Unresolved | `#F1F5F9` / `#334155` | Neutral unresolved badge |
| Conflict | `#FFF1F2` / `#BE123C` | Conflicting records badge |
| Retraction | `#FEF2F2` / `#991B1B` | Separate warning banner |

Typography: Inter for UI; JetBrains Mono for DOI, source IDs and machine-readable metadata. Essential text should be readable at standard laptop zoom; avoid essential metadata under 12px.

### Status language
- `verified_match` → Verified match
- `metadata_mismatch` → Metadata mismatch
- `incomplete` → Incomplete
- `unresolved` → Unresolved
- `conflicting_records` → Conflicting records

Use text + icon + colour. Unresolved must look neutral, not like an accusation. Retraction is a separate high-visibility flag, not a replacement for verification status.

## 3. Navigation

Sticky top navigation:
- CiteGuard wordmark + "Evidence-first" descriptor.
- Dashboard (`/`)
- Verify (`/verify`)
- Prompt Lab (`/prompts`)
- History (`/history`)
- Right side: backend health indicator and primary `New Audit` action.

Max content width: 1280px. Use comfortable desktop spacing and a responsive layout down to tablet/mobile.

## 4. Screens

### 4.1 Dashboard (`/`)
Purpose: show recent real activity and start an audit.

Content:
- Page title and short explanation.
- Primary "New verification" action.
- KPI cards derived only from `/api/runs` data: total audited, verified matches, metadata mismatches, unresolved and integrity alerts.
- Recent runs table with label, date/time, provider coverage, status breakdown and open action.
- Short "How CiteGuard decides" explanation.
- Empty state when no runs: "Start your first audit" and "Load Case Study 33 sample set."

Never seed fake dashboard counts in live mode. If sample demo data exists, label it clearly as demo.

### 4.2 Verify workspace (`/verify`)
- Run label input.
- Input mode segmented control: Auto, Raw bibliography, DOI/Title, BibTeX.
- Large textarea with concise example.
- Load sample buttons from `/api/samples`.
- `Preview parsed entries` calls `/api/parse`; show count, extracted pills and warnings.
- Allow users to correct segmentation or edit an entry when parsing is uncertain.
- Provider selectors: Crossref and OpenAlex on by default; arXiv available; Semantic Scholar optional.
- Optional "Use Gemini for messy reference parsing" toggle; disabled with explanation when API key is not configured.
- Privacy and data-flow note.
- `Run verification` calls `/api/verify`.

### 4.3 Results matrix (`/runs/:runId`)
Top section:
- Run label, date, processing time and actual provider coverage.
- Export JSON, CSV and PDF buttons (only show PDF if backend supports it).
- Summary/filter strip: all, verified, mismatch, incomplete, unresolved, conflicting.
- Search box; optional integrity-flag filter.

Table:
- Reference index.
- Submitted title / parsed title.
- Author snippet.
- Status badge.
- Main integrity flag.
- Match strength (High/Moderate/Low/Insufficient evidence), not probability.
- Best evidence source.
- Inspect action.

Click row → evidence drawer/panel.

### 4.4 Evidence and diff inspector
This is the core product screen.

Sections:
1. Status, match strength and human-review state.
2. Separate retraction/correction/version alert banners.
3. Plain-English explanation.
4. Side-by-side submitted vs retrieved field comparison: title, authors, year, venue and DOI.
5. Candidate records with provider, source ID, retrieval timestamp and clickable evidence URL.
6. Provider traces: queried, no match, skipped, timed out, rate limited or error; show latency and cache state.
7. Safe correction preview with APA 7, IEEE and BibTeX tabs; one-click copy and explicit accept.
8. Alternate candidates with "Select this record" action.
9. Reviewer note and "Mark reviewed" action.

If `corrected_citations` is null, explain why correction is unavailable. Do not fabricate correction text in the frontend.

### 4.5 Prompt Lab (`/prompts`)
- Reference input (1–5 items).
- Dry-run switch.
- Show the exact Prompt v1/v2/v3 templates.
- In dry-run, show prompt text plus retrieved scholarly context; no API key required.
- In live mode, show raw LLM outputs, schema-validity, model/version, latency and deterministic ground truth.
- Make clear the Prompt Lab is an educational experiment. LLM advisory verdicts do not change stored production statuses.

### 4.6 History (`/history`)
- Searchable/filterable stored runs.
- Date, label, count and status summary.
- Open, export and delete with confirmation.
- Search and filter derive from `/api/runs` and stored detail; no fake entries.

### 4.7 Settings / About
- Explain configured providers and optional Gemini availability.
- Display no full API secrets.
- Describe local data storage, cache and deletion.
- Link to research/methodology and limitations.

## 5. Interaction and states

Design:
- Empty state.
- Loading state.
- Success.
- Partial provider failure.
- No provider results.
- Malformed input.
- Backend offline.
- Export error.
- Ambiguous-candidate review.
- No correction available.

Do not display fake progress percentages. Use indeterminate progress or real backend progress only.

Use toasts for copy/export. Dialog for deletion and correction confirmation. `Esc` closes drawers/dialogs. Preserve textarea content when errors occur.

## 6. Responsive and accessibility

- Desktop-first at 1280px and 1440px; tablet at 768px.
- On narrow screens, collapse navigation and render result rows as cards.
- Stack field comparisons vertically on mobile.
- Keyboard-operable navigation, controls, drawer and tabs.
- Visible focus states and semantic labels.
- Respect reduced-motion setting.
- Do not use colour alone to convey status.
- Ensure reasonable contrast and no horizontal overflow.

## 7. Frontend acceptance criteria

- `npm run build` succeeds.
- All live screens consume backend responses.
- `src/types/api.ts` exactly mirrors canonical enums and interfaces.
- No hardcoded API data in live mode.
- Backend offline banner is actionable.
- Long titles, long author lists, null fields and partial provider failures render correctly.
- All copy/export/review actions work.
