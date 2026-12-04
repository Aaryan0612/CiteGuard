# CiteGuard — 5–7 Minute Demonstration Script (Case Study 33)

**Target Duration:** 6 minutes  
**Setup Before Recording:**
- Backend running on `http://127.0.0.1:8000` (`.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000`)
- Frontend running on `http://localhost:5173` (`cd frontend && npm run dev`)
- Browser open at `http://localhost:5173` (1440px window, zoom 100%)

---

## 0:00 – 0:50 | Introduction & Core Principle (Dashboard)
1. **Screen:** Dashboard (`http://localhost:5173`). Point to the **Online** health pill in the top bar and the aggregate ledger cards loaded from SQLite.
2. **Narration:**
   - *"AI assistants frequently hallucinate references or corrupt real ones—mixing a real paper title with wrong co-authors, years, venues, or DOIs. Asking an LLM 'is this citation real?' is not verification."*
   - *"CiteGuard is an evidence-first academic reference verifier. It queries real scholarly registries—Crossref, OpenAlex, and arXiv—runs deterministic field-by-field comparisons, and uses LLMs strictly as optional extraction or advisory helpers, never as ground truth."*

---

## 0:50 – 2:00 | Input Parsing & Valid Reference Audit (`TC01`)
1. **Action:** Click **Verify** (`/verify`). Click **Set 1 — Valid** to load the three starter references (`V01` Walters & Wilder 2023 DOI, `V02` Vaswani et al. 2017 arXiv, `V03` He et al. 2016 CVPR DOI).
2. **Action:** Enable **arXiv** alongside **Crossref** and **OpenAlex**. Click **Preview parsed entries** (`POST /api/parse`).
3. **Narration:** *"Parse preview runs locally at zero API cost and shows extracted titles, authors, years, DOIs, and arXiv IDs while preserving the exact submitted citation text."*
4. **Action:** Click **Run verification**. On the Results page, click `V01` (*Walters & Wilder*) to open the inspector drawer.
5. **Show:**
   - Status badge: **Verified match** (`Strong identity match`, ranking score `100/100` with heuristic tooltip).
   - **Field comparison table**: all 5 comparable fields `match`.
   - **Citation correction preview**: APA 7 (`Scientific Reports, 13(1), Article 14045`), IEEE (`vol. 13, no. 1, Art. no. 14045`), and BibTeX (`eid = {14045}`) populated from Crossref metadata.
   - **Provider traces**: Crossref (`ok`), OpenAlex (`ok`), arXiv (`no_match`).

---

## 2:00 – 3:15 | Detecting Metadata Mutations & Unresolved Entries (`TC03` & `TC04`)
1. **Action:** Open **History** (`/history`) and click `CS33-SET-03-INCORRECT` (or run Set 3 live). Inspect **Reference 00 (`F01`)** (*Vaswani, A., & Smith, J. (2019). Attention Is All You Need. Nature.*).
2. **Show:**
   - Status: **Metadata mismatch** with three independent flags: `Author mismatch`, `Year mismatch`, `Venue mismatch`.
   - Field comparison clearly exposes `Smith, J.` (unmatched), `2019` vs `2017`, and `Nature` vs `arXiv`, backed by the live arXiv record `1706.03762v7`.
   - Briefly click **Reference 01 (`F02`)** to highlight `DOI mismatch` (Walters & Wilder citation paired with ResNet's DOI `10.1109/cvpr.2016.90`, where auto-correction is safely suppressed).
3. **Action:** Switch to `CS33-SET-04-UNRESOLVED` and inspect **Reference 00 (`U01`)**.
4. **Show & Narrate:**
   - Status: **Unresolved** with flag `DOI not resolved` (Crossref/OpenAlex returned HTTP 404).
   - *"Crucially, CiteGuard never labels an unresolved entry 'fake' or 'fabricated' solely from database absence—it explicitly states that checked sources did not establish a match."*

---

## 3:15 – 4:15 | Retraction Integrity Separation (`TC05`)
1. **Action:** Open `CS33-SET-05-EDGE-CASES` and click **Reference 01 (`E02`)** (Wakefield et al., 1998, *The Lancet*).
2. **Show & Narrate:**
   - Primary status is **Verified match** (because the bibliographic citation accurately identifies the real 1998 publication), while **Retraction notice** and **Correction notice** appear on a separate integrity axis citing the Crossref retraction DOI (`10.1016/s0140-6736(10)60175-4`) and OpenAlex `is_retracted: true`.
   - Point out that the generated citation preserves the original article title without embedding `"RETRACTED:"` inside the title text.

---

## 4:15 – 5:15 | Prompt Engineering Lab (`V1` vs `V2` vs `V3`)
1. **Action:** Navigate to **Prompt Lab** (`/prompts`). Paste a representative citation (e.g., `F01`: `Vaswani, A., & Smith, J. (2019). Attention Is All You Need. Nature.`), ensure **Dry run** is toggled appropriately (live if `GEMINI_API_KEY` is active), and run the comparison.
2. **Show & Narrate:**
   - Contrast **V1 (Naive zero-shot)**, **V2 (Structured role, no retrieval)**, and **V3 (Retrieved-evidence-grounded)** side-by-side with CiteGuard's fixed `retrieved_ground_truth` candidates and `deterministic_status`.
   - Emphasize that LLM verdicts in the Prompt Lab are advisory observations only and never overwrite CiteGuard's deterministic verification status.

---

## 5:15 – 6:00 | Persistence, Human Review & Exports (Wrap-up)
1. **Action:** Return to **History** (`/history`), search `"CS33"`, and reload the browser page (`Cmd+R`) to prove all runs persist in SQLite across reloads.
2. **Action:** Open any run and click **Export → PDF audit report** (and mention JSON/CSV exports).
3. **Closing Line:** *"CiteGuard delivers transparent, evidence-backed reference auditing with field-level diffs, explicit provider traces, immutable SQLite review history, and reproducible JSON, CSV, and PDF exports."*
