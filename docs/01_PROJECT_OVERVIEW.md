# 01 — Project Overview and Product Requirements

## 1. Product summary

**CiteGuard** is an evidence-first academic reference verification assistant. It helps students and researchers audit citations before submitting assignments, reports, theses or manuscripts.

Users can paste single references or a bibliography, submit a DOI/title/arXiv ID or BibTeX, and receive a structured report showing:
- whether a credible scholarly record was located;
- which bibliographic fields match or disagree;
- which scholarly providers were queried and whether they succeeded;
- what evidence supports the result;
- whether an independent integrity warning (retraction, correction, preprint/version drift or duplicate) applies;
- whether a safe corrected citation can be proposed.

CiteGuard is an audit assistant, not a replacement for Zotero, a scholarly search engine, a peer reviewer or a guarantee that a cited work supports the surrounding claim.

## 2. Problem statement

AI assistants can produce references that are:
1. **Fabricated:** the cited scholarly work cannot be established or the title/identity is invented.
2. **Bibliographically corrupted:** the work exists, but one or more fields are wrong (authors, year, venue, DOI, title, publication version).
3. **Incomplete:** a real work is identifiable but the submitted citation omits fields needed for a complete reference.
4. **Ambiguous or difficult to resolve:** provider coverage is incomplete, multiple records plausibly match, or sources disagree.

A title-only existence check does not catch a real title paired with incorrect authors or a DOI that belongs to another paper. A model-only "is this real?" response is not independent evidence.

## 3. Target users and jobs-to-be-done

### Primary: students
- Paste AI-generated references before submitting assignments.
- Understand exactly which fields need correction.
- Export a corrected APA/IEEE/BibTeX citation supported by a source record.
- Keep an evidence report for a project or supervisor.

### Secondary: research scholars and faculty
- Audit longer bibliographies.
- Review uncertain entries efficiently.
- Inspect source provenance and retain a reproducible verification record.

### Later: editors and research teams
- Batch manuscript screening.
- Shared review queues and institutional workflows.
- Citation-to-claim support checks (not part of the first release).

## 4. Product promise

"Show me what matches, what does not, which scholarly records support the result, and what remains uncertain."

CiteGuard must not promise that it detects every fabricated reference or that a database absence proves non-existence.

## 5. Product principles

1. **Evidence before verdict.** Every status should be traceable to retrieved provider records and deterministic comparisons.
2. **LLM is not ground truth.** LLMs can parse or explain, but cannot create scholarly records or override the decision engine.
3. **Absence is not proof.** Use `unresolved`, not `fabricated`, when evidence is insufficient.
4. **Separate axes.** Primary identity status is independent of retraction/correction/version flags.
5. **Preserve original input.** Never overwrite the raw citation.
6. **Human review for ambiguity.** Display alternate candidates instead of silently choosing.
7. **Honest scores.** Similarity scores rank candidate records; they are not calibrated probabilities.
8. **Local-first MVP.** The first build needs no user accounts and must run without an LLM key.
9. **Traceable runs.** Store provider outcomes, candidate snapshots, decision policy version, timestamps and human review events.

## 6. Functional scope

### Must ship
- Paste a single reference or multi-reference bibliography.
- Accept DOI, title, arXiv ID/URL and BibTeX input.
- Deterministic DOI/arXiv/BibTeX extraction and best-effort text parsing.
- Optional Gemini extraction for messy citations, disabled when not configured.
- Crossref and OpenAlex lookup.
- arXiv adapter for arXiv-specific records.
- Optional Semantic Scholar adapter.
- Field-level comparison for title, authors, year, venue and DOI.
- Five primary verification statuses plus independent integrity flags.
- Provider trace/provenance display.
- SQLite run history.
- Human review notes and alternate-candidate selection.
- JSON and CSV export; PDF audit export where time permits.
- Sample reference sets and five formal test cases.
- Prompt library and Prompt Lab with dry-run support.

### Strong additions after the core path is stable
- PDF/DOCX reference-list extraction.
- Retraction/correction signals with source links and timestamps.
- APA 7, IEEE and BibTeX correction preview.
- 100-item pilot benchmark and confusion matrix.
- Live model comparison where an LLM key is configured.

### Out of scope for the first release
- Training or fine-tuning an LLM.
- Claim-to-source entailment or literature synthesis.
- User accounts, teams and institutional billing.
- Zotero browser plugin or Word add-in.
- Automated legal/academic misconduct decisions.
- Claiming exhaustive coverage of all scholarly output.

## 7. Product success criteria

A useful first release must:
- identify clear DOI/title matches;
- detect deliberate author/year/venue/DOI mutations when identity evidence is strong;
- show source records and provider failures;
- avoid false accusations caused by missing database coverage;
- persist and reopen results;
- offer correction only when candidate identity is strong and unambiguous;
- be understandable to a student without knowledge of scholarly APIs.

## 8. Language and labels

Use neutral terms:
- "Verified match" means a strong bibliographic identity match in queried sources, not that the paper's claims are correct.
- "Metadata mismatch" means a likely work was identified but submitted bibliographic fields materially disagree.
- "Incomplete" means the work was identified but required citation fields are omitted.
- "Unresolved" means no reliable identity match was established from the sources checked.
- "Conflicting records" means credible evidence cannot be reconciled without review.

Do not display a "Fake" or "Hallucinated" badge as an automatic system conclusion.
