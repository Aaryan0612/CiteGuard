# CiteGuard — Scene-by-Scene Storyboard & Shot Plan

**Format:** 1920 × 1080 (16:9), 30 fps, H.264 + AAC Stereo  
**Brand Tokens (from `frontend/tailwind.config.ts`):** Dark slate `#0F172A`, Paper `#FAFAFA`, Surface `#FFFFFF`, Parchment `#FBF9F4`, Ink `#0F172A`, Accent Cobalt `#2563EB`, Verified `#047857`, Mismatch `#B45309`, Retraction `#991B1B`.  
**Typography:** *Newsreader* / Georgia serif wordmark & display headings, *Inter* sans body, *JetBrains Mono* identifiers.

**Silent-viewing support:** Every voice line appears as a large, high-contrast lower-third caption, split at readable phrase boundaries and synchronized to the generated speech. Captions begin below the framed product UI.

**Audio direction:** One continuous original piano-and-strings score, lifted above the old mix and side-chain ducked gently under the voice. Sparse, quiet paper and interface cues mark the metadata checks, the mismatch, the retraction distinction, the controlled-evaluation result and the final resolve.

---

## Standalone Brag-Slim Teaser (`CiteGuard_Launch_Teaser.mp4` — ~22s)

| Beat | Window | Visual Action & Camera | On-Screen Words (≤5 words/read) | Sound Design / Music |
|---|---|---|---|---|
| **B1 Hook** | `00:00–00:07` | Dark `#0F172A` editorial stage. Believable citation card rises cleanly; splits into 5 identity pills (`Title`, `Authors`, `Year`, `Venue`, `DOI`). | `Look real?` / `Look closer.` | Quiet dark piano motif; soft paper slide + subtle alert glint |
| **B2 Tension** | `00:07–00:13` | `Smith, J.`, `2019`, `Nature` pulse amber (`mismatch`); synthetic DOI fades unresolved. | `Wrong author.` `Wrong venue.` | Minor harmonic tension, damped tick on each highlight |
| **B3 Reveal** | `00:13–00:18` | Screen wipes into crisp `#FAFAFA` CiteGuard UI (`Newsreader` wordmark -> real live captures of `V01`, `F01`, `E02` badges). | `CiteGuard` / `Field-by-field proof` | Bright cobalt chord swell + subtle UI confirm press |
| **B4 End Card** | `00:18–00:22` | Settled `#FAFAFA` brand lockup (`CiteGuard — Evidence-first`), tagline, and GitHub link (`CiteGuard_Poster.jpg`). | `Verify the reference.` `Inspect the evidence.` | Final resolved major triad ring-out (no voice collision) |

---

## Primary Submission Film (`CiteGuard_Submission_Demo.mp4` — 10 Scenes)

> Note: Exact scene cut boundaries lock automatically to the measured TTS narration track (`work/timeline.json`), ensuring subtitles and visuals remain synchronized to the millisecond with bottom safe-zone caption space (`y = 975–1060 px`) never covering UI controls.

| Scene | Window (Measured) | Title | Audio IDs | Shot & Visual Treatment | What the Viewer Must Read | Transition Out |
|---|---|---|---|---|---|---|
| **1** | `00:00:00.000–00:00:19.199` (`19.20s`) | **Cinematic Hook / Opening** | `S01a`–`S01c` | Integrated Brag-Slim opening: `#0F172A` stage, citation card splitting into fields, amber anomaly tags, flood into `CiteGuard` wordmark. | References look real until fields disagree -> CiteGuard. | Clean cream-paper wipe into Scene 2 |
| **2** | `00:00:19.199–00:00:59.117` (`39.92s`) | **The Identity Card Problem** | `S02a`–`S02d` | Animated paper ID card diagram showing all 5 bibliographic fields (`Title`, `Authors`, `Year`, `Venue`, `DOI/arXiv ID`), then illustrating mismatched ID card fields vs original record card. | Citation = research paper ID card; match against scholarly record. | Spring slide into live Dashboard |
| **3** | `00:00:59.117–00:01:27.786` (`28.67s`) | **Introducing CiteGuard** | `S03a`–`S03c` | Animated role badges (`Students`, `Scholars`, `Reviewers`, `Auditors`) transitioning cleanly into **real live CiteGuard Dashboard capture** (`Online` health badge + SQLite ledger summary). | Evidence-first verification for everyone handling citations. | Cross-slide from Dashboard to Pipeline |
| **4** | `00:01:27.786–00:02:04.005` (`36.22s`) | **How CiteGuard Works** | `S04a`–`S04c` | Clean 5-step animated architecture diagram: `1. Paste` -> `2. Extract Metadata` -> `3. Query Crossref / OpenAlex / arXiv` -> `4. Compare Field by Field` -> `5. Verdict + Evidence`, noting Gemini is strictly optional parsing. | Three public catalogues; deterministic rules own final truth. | Morph wipe into real Verify screen |
| **5A** | `00:02:04.005–00:02:36.473` (`32.47s`) | **Walkthrough: Open Verify** | `S05a`–`S05c` | **Live Chrome capture** on `/`: cursor moves deliberately to `Verify`, highlights input modes (`Auto`, `Bibliography`, `DOI`, `Title`, `BibTeX`), loads `Set 1 — Valid`, enables `arXiv`, clicks `Preview parsed entries`. | Pasted citations (not full-PDF upload) + local zero-cost parse preview. | Direct smooth UI transition |
| **5B** | `00:02:36.473–00:03:11.571` (`35.10s`) | **Walkthrough: Valid Match (`V01`)** | `S05d`–`S05f` | **Live Chrome capture**: clicks `Run verification`, opens `V01` inspector (`CS33-SET-01`), smooth 1.45× zoom onto `Verified match`, all-green 5-field table, Vol 13(1) Art. 14045 citation, and Crossref/OpenAlex evidence links. | All 5 fields agree + clickable source links verify the match. | Smooth cut to Set 3 (`F01`) |
| **5C** | `00:03:11.571–00:03:47.318` (`35.75s`) | **Walkthrough: Metadata Mismatch (`F01`)** | `S05g`–`S05i` | **Live Chrome capture**: opens `CS33-SET-03-INCORRECT` -> `F01`, highlights `Metadata mismatch`, zoom spotlight on `Author mismatch (Smith, J.)`, `Year (2019 vs 2017)`, `Venue (Nature vs arXiv)`, backed by `arXiv:1706.03762v7`. | Matching a title isn't enough; field diffing catches corrupted metadata. | Smooth cut to `I01` & `U01` |
| **5D** | `00:03:47.318–00:04:21.200` (`33.88s`) | **Walkthrough: Incomplete vs Unresolved** | `S05j`–`S05l` | **Live Chrome capture**: first `I01` (`Incomplete`, `missing_year/venue/doi`, raw text preserved), then `U01` (`Unresolved`, `DOI not resolved` 404, neutral explanation + expanded Crossref/OpenAlex provider traces). | Incomplete != Unresolved; Unresolved != Fake. | Slide transition to `E02` |
| **5E** | `00:04:21.200–00:04:43.983` (`22.78s`) | **Walkthrough: Retraction Integrity (`E02`)** | `S05m`–`S05n` | **Live Chrome capture**: opens `CS33-SET-05-EDGE-CASES` -> `E02` (Wakefield et al. 1998 *Lancet*), spotlight on `Verified match` primary badge paired with separate `Retraction notice` linking retraction DOI `10.1016/s0140-6736(10)60175-4`. | Real identity status stays separate from integrity retraction flags. | Clean pan to citation preview & exports |
| **5F** | `00:04:43.983–00:05:00.828` (`16.84s`) | **Walkthrough: Post-Audit Actions** | `S05o` | **Live Chrome capture**: demonstrates field-diff inspector, external link actions, safe APA 7 / IEEE / BibTeX copy controls (`V01`), review notes drawer, and `Export` menu (`JSON`, `CSV`, `PDF`). | Inspect proof, copy safe citations, log review, export report. | Dissolve into Prompt Lab screen |
| **6** | `00:05:00.828–00:05:58.973` (`58.15s`) | **Prompt Engineering Lab** | `S06a`–`S06d` | **Live Chrome capture** of `/prompts` + crisp animated scorecard overlay comparing V1 vs V2 vs V3 on `gemini-3.5-flash-lite` (`14/15` sequential completions, 1 `ServerError`, `V1=2/5`, `V2=5/5`, `V3` missed `I01`). | Better prompts improve clarity; deterministic rules guarantee status. | Clean slide into Scene 7 scorecard |
| **7** | `00:05:58.973–00:06:37.764` (`38.79s`) | **Evaluation & Controlled Results** | `S07a`–`S07c` | Animated `#FAFAFA` evaluation dashboard: 5 sets × 3 entries = `15/15` exact matches, `5/5` (`TC01`–`TC05` PASS), `0/6` false positives + prominent `"Small Controlled Evaluation (N=15)"` qualifier banner and matrix thumbnails. | Verified accuracy on controlled cases; honest sample scope caveat. | Wipe into `/history` live capture |
| **8** | `00:06:37.764–00:07:02.695` (`24.93s`) | **Verification History & Persistence** | `S08a`–`S08b` | **Live Chrome capture** of `/history`: types `"CS33"` into search filter, shows all 5 Case Study 33 runs + `CG-E2E-001`, reloads browser cleanly showing SQLite persistence intact, opens Export menu. | SQLite saves every audit, trace, candidate snapshot, and review locally. | Morph into 5-layer architecture card |
| **9** | `00:07:02.695–00:07:21.411` (`18.72s`) | **Simple Technical Architecture** | `S09a` | Clean animated diagram incorporating [citeguard_workflow.png](../diagrams/citeguard_workflow.png) alongside 5 labeled stack cards (`React`, `FastAPI`, `Crossref/OpenAlex/arXiv`, `Deterministic Engine`, `SQLite`). | Clear, auditable separation of UI, API, sources, rules, and storage. | Fade to transparent closing card |
| **10** | `00:07:21.411–00:08:03.990` (`42.58s`) | **Limitations & Closing** | `S10a`–`S10b` | Clean editorial checklist of 6 explicit limitations (no claim entailment, no full-PDF auto upload, provider coverage, unresolved != fake, heuristic match score, optional Gemini) -> resolves to final lockup: `CiteGuard`, tagline, and `github.com/Aaryan0612/CiteGuard`. | Honest system boundaries + *"Verify the reference. Inspect the evidence."* | 3-second settled hold fade |
## 40-second Cinematic Launch Film (`CiteGuard_Launch_Film.mp4`)

| Window | Beat | Picture & type | Audio |
|---|---|---|---|
| `00:00–00:04` | Hook | Full citation card enters beside the large headline. | Sarvam: “A citation can look perfect. And still be wrong.” |
| `00:04–00:09` | Field errors | Explicitly illustrative test entry; author, year, venue and DOI mismatch rows highlight in sequence. | Sarvam lists the four fields; ticks mark the active row. |
| `00:09–00:16` | Product proof | Live CiteGuard capture, then animated field comparison: title match; authors, year and venue mismatch. | “CiteGuard checks every field against scholarly records.” |
| `00:16–00:24` | Evidence | Verified-match comparison and separate retraction/correction source evidence. | “Compare the metadata. Follow the evidence to its source.” |
| `00:24–00:31` | Uncertainty | Large “A missing record is not proof of fabrication” statement; match, mismatch and unresolved remain distinct. | “No record is not proof of fabrication. Uncertainty stays visible.” |
| `00:31–00:40` | Close | CiteGuard lockup, sources, and a genuine product comparison crop; hold the tagline through the end. | Sarvam CTA, piano/strings resolve and a restrained confirmation hit. |

**Disclosure:** The opening is a labelled test fixture with intentionally altered fields. The product and source evidence panels are live CiteGuard captures. The final minor visual adjustments after the last independent review have not been reviewed again.
