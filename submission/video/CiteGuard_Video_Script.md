# CiteGuard — Video Narration & Caption Script

**Voice:** Sarvam AI Bulbul v4 Flash, `shubh_en_narration`, English (India); generated in short segments and pitch-preservingly accelerated in post.  
**Audio:** Original D-major piano/strings score, more present under narration, with restrained event cues and a -1.5 dB true-peak ceiling.  
**Master runtime:** `483.99s` (8.07 min); **979 spoken words**.  
**Teaser runtime:** `22.00s`; **41 spoken words**.  
**Captions:** [CiteGuard_Demo_Captions.srt](CiteGuard_Demo_Captions.srt), 105 synchronized cues; matching readable text is on screen.

---

## Launch Teaser

> **T01 (`00:00:00.300–00:00:05.148`):** AI citations look real. Correct layout, believable journals, even a DOI.

> **T02 (`00:00:05.528–00:00:09.966`):** Until the author is wrong, the year slips, or the link breaks.

> **T03 (`00:00:10.346–00:00:15.884`):** Meet CiteGuard. It checks Crossref, OpenAlex, and arXiv, field by field.

> **T04 (`00:00:16.204–00:00:19.793`):** CiteGuard. Verify the reference. Inspect the evidence.

---

## Submission Demonstration

### Scene 1 — Cinematic Hook & Launch Opening (`00:00:00.000–00:00:19.199`)

- **S01a (`00:00:00.550–00:00:08.142`):** Imagine preparing a research assignment. You ask an AI tool for academic references, and the list looks completely genuine.
- **S01b (`00:00:08.592–00:00:13.942`):** But what if an author is wrong, the journal doesn't match, or the paper isn't in your sources?
- **S01c (`00:00:14.392–00:00:18.499`):** Meet CiteGuard — an evidence-first academic reference verifier.

### Scene 2 — The Citation Identity Card (`00:00:19.199–00:00:59.117`)

- **S02a (`00:00:19.849–00:00:26.585`):** Think of a citation as a research paper's identity card. It tells readers which published study we are talking about.
- **S02b (`00:00:27.035–00:00:41.262`):** Every academic citation carries bibliographic metadata: the paper's title, author names, publication year, journal or conference, and a persistent DOI — a permanent serial number for a digital publication — or an arXiv ID.
- **S02c (`00:00:41.712–00:00:51.244`):** Just like an altered ID card, a citation can display a genuine paper title paired with a wrong author, wrong year, swapped journal, or broken DOI.
- **S02d (`00:00:51.694–00:00:58.417`):** Before trusting a reference in your own work, you need to verify those details against the original scholarly record.

### Scene 3 — Introducing CiteGuard (`00:00:59.117–00:01:27.786`)

- **S03a (`00:00:59.767–00:01:09.713`):** That is why we built CiteGuard: an evidence-first academic reference verification system designed to help students and researchers check bibliographies before submitting.
- **S03b (`00:01:10.163–00:01:18.758`):** University students, research scholars, academic reviewers, and anyone checking references can inspect real evidence instead of guessing.
- **S03c (`00:01:19.208–00:01:27.086`):** Here on the live CiteGuard Dashboard, saved audits, provider coverage, and clear status summaries are immediately accessible.

### Scene 4 — How CiteGuard Works (`00:01:27.786–00:02:04.005`)

- **S04a (`00:01:28.436–00:01:38.699`):** Behind the dashboard runs a clean five-step workflow. Paste your reference or bibliography, and CiteGuard extracts its metadata cleanly while preserving your original text unchanged.
- **S04b (`00:01:39.149–00:01:52.593`):** Crossref, OpenAlex, and arXiv work like large academic catalogues. CiteGuard searches these catalogues, retrieves publication information, and compares submitted fields against recorded metadata.
- **S04c (`00:01:53.043–00:02:03.305`):** Optional Gemini extraction assists with messy formatting, while deterministic matching rules using scholarly records always decide the verification result.

### Scene 5A — Open Verify & Choose Input (`00:02:04.005–00:02:36.473`)

- **S05a (`00:02:04.655–00:02:09.674`):** Let's explore the live application. From the Dashboard, we navigate to Verify.
- **S05b (`00:02:10.124–00:02:23.444`):** You can paste a single DOI, a paper title, an arXiv ID, BibTeX, or a full reference list up to twenty citations. CiteGuard audits pasted reference text rather than uploading complete research-paper PDFs.
- **S05c (`00:02:23.894–00:02:35.873`):** Selecting Bibliography mode, we load Set One Valid, enable arXiv alongside Crossref and OpenAlex, and preview parsed entries cleanly at zero API cost.

### Scene 5B — Genuine Match (V01) (`00:02:36.473–00:03:11.571`)

- **S05d (`00:02:37.123–00:02:46.820`):** Clicking Run Verification queries the live scholarly catalogues. Opening Reference Zero One — Walters and Wilder, 2023 — shows Verified Match.
- **S05e (`00:02:47.270–00:03:01.478`):** The system found a strong matching publication record, and every comparable field agrees: title, authors, year, Scientific Reports volume 13 issue 1 article 14045, and the resolved DOI.
- **S05f (`00:03:01.928–00:03:10.971`):** Direct evidence links to Crossref and OpenAlex sit beside the comparison so any human reviewer can verify the underlying publication record.

### Scene 5C — Incorrect Metadata (F01) (`00:03:11.571–00:03:47.318`)

- **S05g (`00:03:12.221–00:03:21.485`):** Next, let's check an altered reference: Vaswani and Smith, 2019, Attention Is All You Need, Nature. CiteGuard returns Metadata Mismatch.
- **S05h (`00:03:21.935–00:03:32.851`):** Notice something important. CiteGuard does not simply search for the title and stop when it finds something similar. It compares individual fields to catch a real paper cited inaccurately.
- **S05i (`00:03:33.301–00:03:46.718`):** Against live arXiv record 1706.03762, CiteGuard clearly exposes the author mismatch for J. Smith, year 2019 versus 2017, and venue Nature.

### Scene 5D — Incomplete vs Unresolved (`00:03:47.318–00:04:21.200`)

- **S05j (`00:03:47.968–00:03:57.938`):** Next, compare two distinct outcomes. Submitting Walters and Wilder without year, journal, or DOI yields Incomplete while preserving the raw citation unchanged.
- **S05k (`00:03:58.388–00:04:12.469`):** By contrast, our synthetic Kulkarni and Vance reference returns Unresolved. Incomplete means details are missing. Unresolved means no reliable match was established in searched sources — never proof of fabrication.
- **S05l (`00:04:12.919–00:04:20.600`):** Opening provider traces confirms Crossref and OpenAlex ran title searches plus a 404 DOI lookup cleanly.

### Scene 5E — Retraction Integrity (E02) (`00:04:21.200–00:04:43.983`)

- **S05m (`00:04:21.850–00:04:31.634`):** Now inspect Wakefield and colleagues, 1998 in The Lancet. CiteGuard assigns Verified Match for identity alongside a separate Retraction Notice flag.
- **S05n (`00:04:32.084–00:04:43.433`):** This distinction matters. A publication can genuinely exist and still have been retracted. CiteGuard keeps identity status separate from integrity flags and links the retraction DOI.

### Scene 5F — Review & Export (`00:04:43.983–00:05:00.828`)

- **S05o (`00:04:44.633–00:05:00.128`):** After inspecting evidence, users review field mismatches, compare retrieved candidates, copy verified APA 7, IEEE, or BibTeX corrections only when unambiguous, log human notes, and export a complete report.

### Scene 6 — Prompt Engineering Lab (`00:05:00.828–00:05:58.973`)

- **S06a (`00:05:01.478–00:05:09.734`):** Inside CiteGuard's Prompt Lab, we tested three prompt designs across five references on live Gemini 3.5 Flash Lite.
- **S06b (`00:05:10.184–00:05:22.670`):** V1 used a minimal naive instruction. V2 added structured auditor constraints. V3 injected live Crossref, OpenAlex, and arXiv candidate records right into the prompt.
- **S06c (`00:05:23.120–00:05:33.220`):** An AI model can sound confident even when wrong. Better prompts improve clarity and formatting, yet prompts alone cannot establish scholarly truth.
- **S06d (`00:05:33.670–00:05:58.273`):** In sequential live testing, 14 of 15 outputs completed alongside one transient service error. V1 matched just 2 of 5 labels and invented a wrong journal. V2 matched 5 completed runs yet speculated on synthetic text. V3 stayed record-grounded yet called incomplete I01 verified match — proving deterministic rules remain essential.

### Scene 7 — Controlled Evaluation (`00:05:58.973–00:06:37.764`)

- **S07a (`00:05:59.623–00:06:14.073`):** To evaluate CiteGuard rigorously, we tested five reference sets of three entries each: Valid, Incomplete, Incorrect Frankenstein, Unresolved Synthetic, and Edge Cases — 15 references and five formal tests.
- **S07b (`00:06:14.523–00:06:27.757`):** Across this controlled evaluation, all five formal tests TC01 through TC05 passed, and all 15 primary classifications matched our frozen ground truth with zero false positives.
- **S07c (`00:06:28.207–00:06:37.064`):** These results describe our small, controlled evaluation dataset. They should not be interpreted as proof of 100 percent accuracy across all academic references.

### Scene 8 — Verification History (`00:06:37.764–00:07:02.695`)

- **S08a (`00:06:38.414–00:06:50.593`):** Opening History shows persistence across sessions. CiteGuard saves every audit using SQLite — a self-contained database right on disk — so earlier checks survive reloads and restarts.
- **S08b (`00:06:51.043–00:07:01.995`):** Every saved run retains submitted text, field differences, source snapshots, provider traces, human review history, and reproducible JSON, CSV, and PDF exports.

### Scene 9 — Technical Architecture (`00:07:02.695–00:07:21.411`)

- **S09a (`00:07:03.345–00:07:20.711`):** At the system level, five clean layers work together: React renders the interface, FastAPI handles backend requests, Crossref, OpenAlex, and arXiv serve as academic catalogues, deterministic rules classify every citation, and SQLite stores the full audit trail.

### Scene 10 — Limitations & Closing (`00:07:21.411–00:08:03.990`)

- **S10a (`00:07:22.061–00:07:45.749`):** Before closing, let's note honest limitations. CiteGuard checks bibliographic identity and metadata rather than whether a paper supports in-text scientific claims. Full PDF upload is not implemented, coverage depends on enabled sources, unresolved never proves fabrication, ranking match scores are heuristics rather than probabilities, and Gemini stays optional.
- **S10b (`00:07:46.499–00:08:00.586`):** Academic work depends on trustworthy sources. CiteGuard helps make reference verification transparent by showing not just a verdict, but the evidence behind it. CiteGuard. Verify the reference. Inspect the evidence. Research with confidence.

## 40-second Launch Film (`CiteGuard_Launch_Film.mp4`)

Sarvam Bulbul v4 Flash narration, cut into six short phrases. All spoken lines are burned in as high-contrast captions.

- **00:00.30–00:04.00:** A citation can look perfect. And still be wrong.
- **00:04.25–00:08.75:** The author. The year. The venue. Even the DOI.
- **00:09.15–00:15.30:** CiteGuard checks every field against scholarly records.
- **00:16.00–00:21.90:** Compare the metadata. Follow the evidence to its source.
- **00:23.75–00:30.30:** No record is not proof of fabrication. Uncertainty stays visible.
- **00:32.00–00:38.00:** CiteGuard. Verify the reference. Inspect the evidence.

The opening entry is an explicitly labelled illustrative test fixture with intentionally altered metadata. Product and source views are captured from the live app. A piano/strings bed and sparse confirmation, transition, and field-check sounds support the captions and proof beats.
