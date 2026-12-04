# CiteGuard Stored Verification Records Manifest

This manifest documents actual persisted verification runs stored in SQLite (`backend/data/citeguard.db`) via the live CiteGuard backend (`http://127.0.0.1:8000`) and verified both through `GET /api/runs` and read-only SQLite inspection after a full backend restart.

## 1. Database Persistence Verification (Post-Restart)

- **Database path:** `backend/data/citeguard.db` (SQLite WAL mode, `PRAGMA foreign_keys=ON`)
- **Tables verified:** `runs`, `reference_results`, `candidate_records`, `provider_traces`, `provider_cache`, `review_events`
- **Persistence check after `uvicorn` restart:**
  - `GET /api/runs?limit=50&offset=0` returned `total_runs = 9`, `total_references = 29`.
  - Read-only SQLite query (`mode=ro`) confirmed:
    - `runs`: `9` (includes the 5 new `CS33-SET-*` evaluation audits + preserved earlier runs including `CG-E2E-001 Mixed Bibliography` `799686d9-626f-4ff3-930b-5046d58ebf39`)
    - `reference_results`: `29` (`0` orphan rows)
    - `candidate_records`: `135` (`0` orphan rows)
    - `provider_traces`: `85` (`0` orphan rows)
    - `review_events`: `1` (pre-existing human review preserved intact)
- **Visual History Proof:** [history_runs.png](screenshots/history_runs.png)

---

## 2. Five Controlled Case Study 33 Audits

### Run 1 — `CS33-SET-01-VALID`
- **Run ID:** `e9cf4aeb-3b5b-402c-af60-b32f35649310`
- **Created at:** `2026-12-04T20:48:29Z` | **Status:** `completed` | **References:** `3` | **Providers:** `crossref`, `openalex`, `arxiv`
- **Exports:** [set01_valid.json](exports/set01_valid.json), [set01_valid.csv](exports/set01_valid.csv)

| Sample | `ref_id` | Status | Flags | Selected Candidate ID | Evidence URL | Provider Traces |
|---|---|---|---|---|---|---|
| **V01** | `cf9c266f-9f53-4170-90b9-6c14cb3322e9` | `verified_match` | `[]` | `cand_crossref_96d01c3cd6a912b4_cf9c266f` | `https://doi.org/10.1038/s41598-023-41032-5` | `crossref: ok (1)`, `openalex: ok (1)`, `arxiv: no_match (0)` |
| **V02** | `90585fd4-368d-40d5-92c3-4bd86dc31192` | `verified_match` | `preprint_vs_published` | `cand_arxiv_a1a0262a54cd0bbc_90585fd4` | `http://arxiv.org/abs/1706.03762v7` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (1)` |
| **V03** | `958b40a3-09d4-445b-96b5-04c7126cd8e6` | `verified_match` | `preprint_vs_published` | `cand_openalex_2f99aaa379e73714_958b40a3` | `https://openalex.org/W2194775991` | `crossref: ok (1)`, `openalex: ok (1)`, `arxiv: ok (1)` |

### Run 2 — `CS33-SET-02-INCOMPLETE`
- **Run ID:** `f764e8d9-7f8f-4cb4-b840-4a0dc88402dd`
- **Created at:** `2026-12-04T20:48:29Z` | **Status:** `completed` | **References:** `3` | **Providers:** `crossref`, `openalex`, `arxiv`
- **Exports:** [set02_incomplete.json](exports/set02_incomplete.json), [set02_incomplete.csv](exports/set02_incomplete.csv)

| Sample | `ref_id` | Status | Flags | Selected Candidate ID | Evidence URL | Provider Traces |
|---|---|---|---|---|---|---|
| **I01** | `ebf1b8af-ae87-439b-8b5d-d01762927ef1` | `incomplete` | `missing_year`, `missing_venue`, `missing_doi` | `cand_crossref_96d01c3cd6a912b4_ebf1b8af` | `https://doi.org/10.1038/s41598-023-41032-5` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: no_match (0)` |
| **I02** | `92388035-b57b-45ce-92bf-35d1061373ed` | `incomplete` | `missing_year`, `missing_venue`, `preprint_vs_published` | `cand_arxiv_955cabf3213dc361_92388035` | `http://arxiv.org/abs/1810.04805v2` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (1)` |
| **I03** | `37241fc0-bb62-4fac-8859-30f500f45151` | `incomplete` | `missing_venue`, `preprint_vs_published` | `cand_arxiv_4627097f8362928c_37241fc0` | `http://arxiv.org/abs/1512.03385v1` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (1)` |

### Run 3 — `CS33-SET-03-INCORRECT`
- **Run ID:** `f4b4d777-fc53-49da-b870-0031c36d886e`
- **Created at:** `2026-12-04T20:48:33Z` | **Status:** `completed` | **References:** `3` | **Providers:** `crossref`, `openalex`, `arxiv`
- **Exports:** [set03_incorrect.json](exports/set03_incorrect.json), [set03_incorrect.csv](exports/set03_incorrect.csv)

| Sample | `ref_id` | Status | Flags | Selected Candidate ID | Evidence URL | Provider Traces |
|---|---|---|---|---|---|---|
| **F01** | `087df93a-0fb0-4f16-8a1b-5d1f3a848501` | `metadata_mismatch` | `author_mismatch`, `year_mismatch`, `venue_mismatch`, `preprint_vs_published` | `cand_arxiv_a1a0262a54cd0bbc_087df93a` | `http://arxiv.org/abs/1706.03762v7` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (5)` |
| **F02** | `8f125d06-66b2-4d4f-93cf-c91739903d84` | `metadata_mismatch` | `doi_mismatch`, `year_mismatch`, `venue_mismatch` | `cand_crossref_96d01c3cd6a912b4_8f125d06` | `https://doi.org/10.1038/s41598-023-41032-5` | `crossref: ok (6)`, `openalex: ok (6)`, `arxiv: no_match (0)` |
| **F03** | `d984531f-5639-4b35-b8cd-3554935296d2` | `metadata_mismatch` | `author_mismatch`, `year_mismatch`, `venue_mismatch`, `preprint_vs_published` | `cand_arxiv_4627097f8362928c_d984531f` | `http://arxiv.org/abs/1512.03385v1` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (1)` |

### Run 4 — `CS33-SET-04-UNRESOLVED`
- **Run ID:** `313537bc-fead-4edd-b11f-d3830f07b7d9`
- **Created at:** `2026-12-04T20:48:33Z` | **Status:** `completed` | **References:** `3` | **Providers:** `crossref`, `openalex`, `arxiv`
- **Exports:** [set04_unresolved.json](exports/set04_unresolved.json), [set04_unresolved.csv](exports/set04_unresolved.csv)

| Sample | `ref_id` | Status | Flags | Selected Candidate ID | Evidence URL | Provider Traces |
|---|---|---|---|---|---|---|
| **U01** | `0d66a372-0ab3-4e93-a44f-c8c91c4b0239` | `unresolved` | `doi_not_resolved` | `null` | `null` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: no_match (0)` |
| **U02** | `4e7a7354-470f-49d8-9a6d-6d62c2bec313` | `unresolved` | `[]` | `null` | `null` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: no_match (0)` |
| **U03** | `50bba7f0-2706-4593-a4a2-2d43785fd5a1` | `unresolved` | `[]` | `null` | `null` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: no_match (0)` |

### Run 5 — `CS33-SET-05-EDGE-CASES`
- **Run ID:** `636c94c4-ad78-4273-b8b3-be784d30426d`
- **Created at:** `2026-12-04T20:48:33Z` | **Status:** `completed` | **References:** `3` | **Providers:** `crossref`, `openalex`, `arxiv`
- **Exports:** [set05_edge_cases.json](exports/set05_edge_cases.json), [set05_edge_cases.csv](exports/set05_edge_cases.csv), [citeguard_evaluation_report.pdf](exports/citeguard_evaluation_report.pdf)

| Sample | `ref_id` | Status | Flags | Selected Candidate ID | Evidence URL | Provider Traces |
|---|---|---|---|---|---|---|
| **E01** | `7052d2bd-f42e-494e-951f-3a7d74b47319` | `verified_match` | `preprint_only` | `cand_arxiv_242232c46a340260_7052d2bd` | `http://arxiv.org/abs/2607.00738v2` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (1)` |
| **E02** | `88c6dc99-a710-4813-99d3-631b74337b49` | `verified_match` | `retraction_notice`, `correction_notice` | `cand_crossref_f7cbf754e1c070f6_88c6dc99` | `https://doi.org/10.1016/s0140-6736(97)11096-0` | `crossref: ok (1)`, `openalex: ok (1)`, `arxiv: no_match (0)` |
| **E03** | `31303eb4-1c40-4745-866e-94a3a622f701` | `verified_match` | `preprint_vs_published` | `cand_arxiv_4627097f8362928c_31303eb4` | `http://arxiv.org/abs/1512.03385v1` | `crossref: ok (5)`, `openalex: ok (5)`, `arxiv: ok (1)` |

## 3. Preserved Earlier Audits
- `799686d9-626f-4ff3-930b-5046d58ebf39` — `CG-E2E-001 Mixed Bibliography` (`2026-12-04T17:04:41Z`, 5 refs, 1 human review event preserved)
- `de5eac31-a189-4090-a69b-b5ec8913a641` — `Set 5 — Edge Cases` (`2026-12-04T16:45:59Z`, 3 refs)
- `2d5d03ab-fa98-4c38-9c1a-f47a15bef46c` — `Set 4 — Unresolved / Synthetic` (`2026-12-04T16:23:13Z`, 3 refs)
- `2c5e3c28-2af6-4f45-b77c-72a571eca264` — `Set 1 — Valid` (`2026-12-04T16:19:34Z`, 3 refs)
