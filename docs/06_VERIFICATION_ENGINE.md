# 06 — Verification Engine: Matching, Classification and Safety Policy

This document governs the deterministic decision engine. The API contract exposes its results, but this document defines how to produce them.

## 1. Normalized citation fields

Required internal fields:
- raw text (immutable);
- title;
- ordered author list;
- year and, where possible, publication date;
- venue/container title;
- DOI;
- arXiv ID and version;
- publication type;
- extraction method and warnings.

Each field may be null. Do not fill missing values from model memory.

## 2. Normalization

- Normalize DOI case-insensitively; remove DOI URL prefix and trailing punctuation.
- Normalize arXiv identifiers to canonical ID and version separately.
- Normalize title whitespace, Unicode, punctuation and common hyphenation without discarding meaningful words.
- Normalize author names conservatively. Preserve ordered full names; compare initials and surname tokens as secondary signals.
- Use a small, documented venue alias map (e.g. NeurIPS / Advances in Neural Information Processing Systems). Do not treat all abbreviations as exact matches.
- Normalize years only when the publication type and version context are understood.

## 3. Candidate retrieval and ranking

Use exact identifiers first. If no exact identifier is supplied, retrieve title/bibliographic candidates from Crossref and OpenAlex. Add arXiv or Semantic Scholar as appropriate.

The candidate `match_score` is a ranking heuristic from 0 to 100, not a probability. Store field-level features alongside it.

Suggested initial score for candidates with title:
- title similarity: 55%;
- author compatibility: 25%;
- year compatibility: 10%;
- venue compatibility: 10%.

Re-normalize weights over fields that are present and comparable. Do not award a false zero for fields absent from the citation or source. Exact DOI/arXiv resolution is a strong identity signal but must still be checked against other supplied fields; a DOI that resolves to a different title is a mismatch, not a verified match.

Recommended RapidFuzz methods:
- title: token-sort or token-set similarity, plus normalized exact comparison;
- authors: first-author compatibility and surname overlap, preserving order;
- venue: token-set similarity plus explicit alias map;
- year: exact, small version-related difference or material difference;
- DOI: exact canonical identifier comparison.

For "Vaswani et al.", do not penalize the retrieved author list merely because the citation abbreviated the remaining authors. Compare first author and treat `et al.` as an intentional abbreviation.

## 4. Identity evidence and ambiguity

A candidate is not reliable merely because its title is similar.

A **high-strength identity candidate** generally requires:
- exact DOI/arXiv ID that resolves to a record with compatible title/author identity; OR
- very high title similarity plus compatible first author and supporting year/venue evidence; OR
- near-exact title and author identity when one or more secondary fields are absent.

A **moderate-strength** candidate has several mutually supportive fields but one important field is unavailable or slightly variable.

A **low-strength** candidate is a possible search result, not enough to decide the identity.

Ambiguity rule:
- If the top two candidates are both plausible and their ranking scores are too close (initial margin: fewer than 8 points), do not silently choose one.
- The threshold is a starting heuristic and must be evaluated against the validation set; it is not a calibrated probability.
- A source version difference (preprint vs published proceedings) should be represented as a version relationship where evidence supports it, not automatically called a provider conflict.

## 5. Field comparison

For each field return:
- submitted value;
- retrieved value;
- similarity (0–100 where meaningful);
- match state;
- concise reason.

Possible states:
- `match`: compatible values.
- `partial`: harmless format/abbreviation or small version variation.
- `mismatch`: material contradiction.
- `missing_in_input`: submitted citation omitted a field.
- `missing_in_source`: provider record does not expose the field.
- `not_comparable`: data type or publication model prevents meaningful comparison.

A source's missing field does not mean the user's field is wrong. A missing DOI in a citation is not always an error; not every scholarly work has a DOI.

## 6. Status decision order

Use this deterministic order, after candidate retrieval and normalization:

1. **Duplicate detection.** If two items in the same batch resolve to the same canonical DOI/arXiv ID or high title+author identity, add `potential_duplicate`. Do not change their primary status solely because of duplication.
2. **Conflicting records.** If multiple credible candidates are indistinguishable or authoritative sources materially disagree in a way that cannot be explained by version/publication status, use `conflicting_records`. Preserve all candidates and explain the issue.
3. **Unresolved.** If no candidate meets the identity evidence threshold, use `unresolved`. Set `resolution_reason` to `no_candidate_match`, `insufficient_provider_coverage`, `ambiguous_candidates` or `insufficient_input` as appropriate. Never use the word "fabricated" as a definitive user-facing conclusion.
4. **Metadata mismatch.** If a strong candidate identifies the intended work but a supplied field materially contradicts the best record, use `metadata_mismatch`. Material fields include title, authors, year, venue or DOI. A venue mismatch must not be silently ignored.
5. **Incomplete.** If a strong unique identity match exists, no material contradiction is found, and important citation fields are missing, use `incomplete`. `missing_doi` is a warning where the retrieved work has a DOI; DOI absence alone does not make every non-DOI work incomplete.
6. **Verified match.** If a strong unique identity match exists and all supplied key fields are compatible, use `verified_match`.

A paper can be `verified_match` and simultaneously carry `retraction_notice`, `correction_notice` or `preprint_only`.

## 7. DOI-specific policy

- `doi_mismatch`: DOI resolves, but the resolved DOI record is not the same work as the candidate identified from title/authors, or clearly conflicts with the submitted identity.
- `doi_not_resolved`: exact DOI lookup returned 404/no record from that resolver. This is not proof of fabrication and is not the same as `doi_mismatch`.
- If the DOI provider is down, timed out or rate-limited, do not set either flag merely because lookup failed.

## 8. Publication-integrity flags

Append independent flags where supported:
- `retraction_notice`;
- `correction_notice`;
- `expression_of_concern`;
- `preprint_only`;
- `preprint_vs_published`;
- `potential_duplicate`;
- `missing_doi`, `missing_year`, `missing_venue`.

Each warning must show the provider record and/or official notice link that supports it. If no source is available, state that the flag could not be checked rather than silently treating it as absent.

## 9. Correction safety

Generate APA/IEEE/BibTeX suggestions only when:
- one candidate is uniquely high-strength;
- title and author identity are compatible;
- there is no unresolved source conflict;
- candidate metadata contains the fields required for the output;
- the decision policy has not classified the item as unresolved/conflicting.

Do not enable correction merely because the candidate's aggregate score exceeds a simple threshold. If the submitted DOI resolves to another work, do not auto-select a correction; require explicit human candidate selection first.

Preserve the raw citation and show the proposed correction side by side. User must explicitly copy/accept it.

## 10. Explanation requirements

Each explanation should say:
1. what the system could establish;
2. which fields match or disagree;
3. which sources support the result;
4. which providers were not available or returned no match;
5. what action the user can take next.

For unresolved:
> "We could not establish a sufficiently reliable match in the scholarly sources checked. This does not prove that the work does not exist."

Avoid "fake", "fraudulent" or "hallucinated" as final labels unless a human-reviewed adjudication explicitly supports such a statement and the wording is carefully qualified.
