# 15 — Case Study 33 Assignment Mapping

The uploaded assignment sheet asks for a functional reference verification assistant, three prompts and output comparisons, five reference sets, five test cases with scholarly evidence, workflow and stored records, and a final PDF report plus demonstration video.

| Assignment requirement | CiteGuard implementation | Evidence to submit |
|---|---|---|
| Functional reference verification assistant | React + FastAPI, DOI/title/raw-list/BibTeX input, scholarly providers and structured results | Local demo, screenshots, sample API response |
| Three prompts and output comparisons | Production prompts for extraction, verification and classification (plus optional explanation); Prompt Lab V1/V2/V3 experiment | Prompt text, identical inputs, raw outputs and comparison table |
| Five reference sets | Valid, incomplete, incorrect, unresolved/synthetic and edge cases | `sample_sets.json`, ground truth and expected status |
| Five test cases and scholarly evidence | TC01–TC05 in evaluation plan with DOI/provider/source URLs | Test matrix, retrieved source records, pass/fail logs |
| Workflow diagram and stored verification records | Architecture diagram and SQLite persistence | Architecture image, database evidence, JSON/CSV exports |
| Final PDF and demo video | PDF audit export and report; short recorded end-to-end demo | Final PDF, video link/file, README |

## Suggested final report sections

1. Abstract.
2. Introduction and problem statement.
3. Real-world need and intended users.
4. Literature review.
5. Existing systems and limitations.
6. Research gap and hypotheses.
7. Objectives and scope.
8. System architecture and workflow.
9. Prompt engineering methodology.
10. Implementation and technology stack.
11. Five reference sets and five test cases.
12. Experimental setup and evaluation metrics.
13. Results (measured only).
14. Discussion, limitations and ethical considerations.
15. Conclusion and future work.
16. References and appendices.

## Important scope boundary

The initial system verifies publication identity and bibliographic metadata. It does not prove that the cited paper supports the sentence or claim in the user's document. Claim-to-source verification is a future research extension.

## Minimum evidence package

- Five sample datasets with ground truth and evidence links.
- Five test logs with actual outputs.
- Three prompt versions and output comparison.
- API provider traces (including failures/no-match).
- Stored verification run.
- JSON and CSV export; PDF where implemented.
- Screenshots of input, results matrix, field diff and history.
- Final build/test output.
- Demo video showing a valid reference, a metadata mutation and an unresolved entry.
