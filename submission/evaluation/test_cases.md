# CiteGuard Formal Test Cases (`TC01`–`TC05`)

All five formal test cases were executed against the live CiteGuard backend (`http://127.0.0.1:8000`) and React frontend (`http://localhost:5173`) querying live **Crossref**, **OpenAlex**, and **arXiv** APIs on `2026-12-04T20:48:29Z–20:48:33Z` UTC.

## Summary Matrix

| Test ID | Objective | Sample ID | Expected Outcome | Actual Outcome | Evidence & Run / Ref ID | Result | Remarks |
|---|---|---|---|---|---|---|---|
| **TC01** | Accurate reference verification | `V01` | `verified_match`; title, authors, year, venue, DOI agree; Crossref/OpenAlex records returned; no material mismatch | `verified_match` (`strong_identity_match`, `match_score=100.0`); all 5 comparable fields `match`; APA 7/IEEE/BibTeX include vol. `13`, issue `1`, art. `14045` | Run `e9cf4aeb-3b5b-402c-af60-b32f35649310`, Ref `cf9c266f-9f53-4170-90b9-6c14cb3322e9`; [TC01 screenshot](../evidence/screenshots/TC01_valid_reference.png), [matrix](../evidence/screenshots/TC01_results_matrix.png) | **PASS** | Crossref (`10.1038/s41598-023-41032-5`) and OpenAlex (`W4386612345`) both returned `ok`; arXiv `no_match` as expected for a *Scientific Reports* journal article. |
| **TC02** | Incomplete reference handling | `I01` | `incomplete`; missing year, venue, DOI exposed without inventing citation text; genuine underlying record identified | `incomplete` (`strong_identity_match`, `match_score=100.0`); flags `missing_year`, `missing_venue`, `missing_doi`; `raw_text` preserved verbatim; matched Crossref `10.1038/s41598-023-41032-5` & OpenAlex `W4386510404` | Run `f764e8d9-7f8f-4cb4-b840-4a0dc88402dd`, Ref `ebf1b8af-ae87-439b-8b5d-d01762927ef1`; [TC02 screenshot](../evidence/screenshots/TC02_incomplete_reference.png) | **PASS** | Missing fields reported as `missing_in_input` in `field_diffs`; safe correction proposed separately without mutating original citation. |
| **TC03** | Incorrect metadata detection | `F01` | `metadata_mismatch`; author, year, venue differences flagged; arXiv evidence linked; unsupported correction avoided | `metadata_mismatch` (`strong_identity_match`, `match_score=68.3`); flags `author_mismatch`, `year_mismatch`, `venue_mismatch`, `preprint_vs_published`; matched arXiv `1706.03762v7` | Run `f4b4d777-fc53-49da-b870-0031c36d886e`, Ref `087df93a-0fb0-4f16-8a1b-5d1f3a848501`; [TC03 screenshot](../evidence/screenshots/TC03_metadata_mismatch.png) | **PASS** | Field diffs clearly report `authors=mismatch (38.7)`, `year=mismatch (2019 vs 2017)`, `venue=mismatch (Nature vs arXiv)`. Corrected citations reflect verified arXiv record `1706.03762`. |
| **TC04** | Unresolved synthetic citation | `U01` | `unresolved`; provider traces recorded; `doi_not_resolved` shown on 404; never labeled "fabricated" from absence alone | `unresolved` (`no_candidate_match`, `match_score=43.8`); flag `doi_not_resolved`; Crossref `ok` (5 low-scoring search hits, DOI 404), OpenAlex `ok` (5 low-scoring hits, DOI 404), arXiv `no_match` | Run `313537bc-fead-4edd-b11f-d3830f07b7d9`, Ref `0d66a372-0ab3-4e93-a44f-c8c91c4b0239`; [TC04 screenshot](../evidence/screenshots/TC04_unresolved_reference.png) | **PASS** | Explanation explicitly states: *"We could not establish a sufficiently reliable match in the scholarly sources checked. This does not prove that the work does not exist."* |
| **TC05** | Retracted publication detection | `E02` | `verified_match` for identity + separate `retraction_notice` flag citing retraction record | `verified_match` (`strong_identity_match`, `match_score=100.0`) with separate `retraction_notice` and `correction_notice` flags; `is_retracted=true`; retraction notice DOI `10.1016/s0140-6736(10)60175-4` and correction DOI `10.1016/s0140-6736(04)15715-2` cited; original article title preserved cleanly | Run `636c94c4-ad78-4273-b8b3-be784d30426d`, Ref `88c6dc99-a710-4813-99d3-631b74337b49`; [TC05 screenshot](../evidence/screenshots/TC05_retraction_notice.png) | **PASS** | Both Crossref (`10.1016/s0140-6736(97)11096-0`) and OpenAlex (`W2117847125`) confirmed the retraction independently from existence status. |

---

## Detailed Execution Protocols & Observations

### TC01 — Accurate Reference Verification (`V01`)
- **Preconditions:** FastAPI backend running on `http://127.0.0.1:8000`; Vite frontend running on `http://localhost:5173`; Crossref, OpenAlex, and arXiv enabled.
- **Execution Steps:** Submitted `CS33-SET-01-VALID` via `POST /api/verify`; inspected `V01` in Run `e9cf4aeb-3b5b-402c-af60-b32f35649310` on `/runs/e9cf4aeb-3b5b-402c-af60-b32f35649310`.
- **Actual Field Comparisons:**
  - `title`: `match` (`100.0`)
  - `authors`: `match` (`100.0`) — `Walters, W. H.; Wilder, E. I.` vs `William H. Walters; Esther Isabelle Wilder`
  - `year`: `match` (`100.0`) — `2023`
  - `venue`: `match` (`100.0`) — `Scientific Reports`
  - `doi`: `match` (`100.0`) — `10.1038/s41598-023-41032-5`
  - `arxiv_id`: `not_comparable`
- **Provider Traces:** `crossref: ok (HTTP 200, hits=1)`, `openalex: ok (HTTP 200, hits=1)`, `arxiv: no_match (HTTP 200, hits=0)`.

### TC02 — Incomplete Reference Handling (`I01`)
- **Preconditions:** Same live providers.
- **Execution Steps:** Submitted `CS33-SET-02-INCOMPLETE`; inspected `I01` (`ref_id=ebf1b8af-ae87-439b-8b5d-d01762927ef1`) in Run `f764e8d9-7f8f-4cb4-b840-4a0dc88402dd`.
- **Actual Field Comparisons & Flags:**
  - `title`: `match` (`100.0`), `authors`: `match` (`100.0`)
  - `year`: `missing_in_input` (source: `2023`)
  - `venue`: `missing_in_input` (source: `Scientific Reports`)
  - `doi`: `missing_in_input` (source: `10.1038/s41598-023-41032-5`)
  - Flags: `["missing_year", "missing_venue", "missing_doi"]`; original `raw_text` preserved unchanged.

### TC03 — Incorrect Metadata Detection (`F01`)
- **Preconditions:** Same live providers (arXiv required because Crossref holds multiple third-party 2025 DOI entries titled *"Attention Is All You Need"*).
- **Execution Steps:** Submitted `CS33-SET-03-INCORRECT`; inspected `F01` (`ref_id=087df93a-0fb0-4f16-8a1b-5d1f3a848501`) in Run `f4b4d777-fc53-49da-b870-0031c36d886e`.
- **Actual Field Comparisons & Flags:**
  - `title`: `match` (`100.0`)
  - `authors`: `mismatch` (`38.7`) — unmatched `Smith, J.`
  - `year`: `mismatch` (`0.0`) — `2019` vs `2017`
  - `venue`: `mismatch` (`36.4`) — `Nature` vs `arXiv`
  - Selected Candidate: `arxiv:1706.03762` (`http://arxiv.org/abs/1706.03762v7`).
  - Alternate Candidate also captured: `openalex:https://openalex.org/W2626778328` (NeurIPS 2017).

### TC04 — Unresolved Synthetic Citation (`U01`)
- **Preconditions:** Same live providers.
- **Execution Steps:** Submitted `CS33-SET-04-UNRESOLVED`; inspected `U01` (`ref_id=0d66a372-0ab3-4e93-a44f-c8c91c4b0239`) in Run `313537bc-fead-4edd-b11f-d3830f07b7d9`.
- **Actual Result:**
  - Exact DOI lookup for `10.9999/jsca.2024.88421` returned HTTP `404` in Crossref and OpenAlex; fallback title search returned unrelated low-scoring candidates (`max match_score = 43.8`).
  - Status: `unresolved` (`no_candidate_match`), flag: `["doi_not_resolved"]`, `selected_candidate: null`, `corrected_citations: null`.

### TC05 — Retracted Publication Detection (`E02`)
- **Preconditions:** Same live providers.
- **Execution Steps:** Submitted `CS33-SET-05-EDGE-CASES`; selected `E02` Wakefield et al. (`ref_id=88c6dc99-a710-4813-99d3-631b74337b49`) in Run `636c94c4-ad78-4273-b8b3-be784d30426d`.
- **Actual Result:**
  - Primary status: `verified_match` (title, first 3 authors + `et al.`, year `1998`, venue `The Lancet`, DOI `10.1016/s0140-6736(97)11096-0` all `match`).
  - Integrity flags (independent axis): `["retraction_notice", "correction_notice"]`.
  - Supporting notice in `selected_candidate.update_notice`:
    `Correction notice (Correction): https://doi.org/10.1016/s0140-6736(04)15715-2; Retraction notice (Retraction): https://doi.org/10.1016/s0140-6736(10)60175-4; Publisher title prefix indicated retraction/withdrawal (RETRACTED:).`
  - Original publication title preserved cleanly in `selected_candidate.title` and APA 7 / IEEE / BibTeX outputs.
