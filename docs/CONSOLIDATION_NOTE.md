# Consolidation Note

This final pack consolidates the five supplied Gemini documents with the earlier 19-file CiteGuard pack.

## Adopted from the Gemini documents
- More complete `/api` route structure and typed response contract.
- Concrete provider implementation details.
- Screen-by-screen UI behaviours.
- Prompt Lab dry-run/live design.
- Controlled reference sample set examples.
- Separate Codex and Antigravity copy-paste build prompts.

## Adopted from the earlier CiteGuard pack
- Stronger distinction between provider no-match and provider failure.
- Data provenance and versioned deterministic decision policy.
- Normalized data model and privacy considerations.
- Human review and correction safety.
- Explicit evaluation hygiene, no fabricated metrics, and held-out testing.
- Responsive/accessibility requirements and actual definition of done.

## Corrections made during consolidation
- Replaced numeric `confidence` with heuristic `match_score` plus qualitative `match_strength`.
- Added `doi_not_resolved`, distinct from `doi_mismatch`.
- Made venue mismatch a material mismatch signal.
- Tightened correction safety beyond a single score threshold.
- Made OpenAlex API key optional for the basic pilot while documenting the free-key benefit.
- Updated RefChecker description: its current repository documents web UI, desktop, CLI and HTTP API surfaces.
- Clarified that the 3–13% finding in Rao et al. concerns citation URLs, not the rate of fabricated bibliographic references.
- Corrected Phantom References authors to Mark Russinovich, Ram Shankar Siva Kumar and Ahmed Salem.
- Separated production prompt roles from the V1/V2/V3 prompt-comparison experiment.

The API contract is canonical. If a mismatch appears elsewhere in this pack, update the other document rather than creating a second API definition.
