# 09 — Evaluation Datasets and Formal Test Plan

## 1. Dataset design

Create five sample sets for the assignment. Each record must store:
- stable sample ID;
- original raw citation;
- expected/ground-truth status;
- gold metadata from an identified authoritative source;
- evidence URL(s) and record identifiers;
- deliberate mutation description, if any;
- adjudication notes;
- retrieval/access date.

Ground-truth status must be decided before running CiteGuard. Keep expected labels separate from actual system outputs.

## 2. Five required reference sets

### Set 1 — Valid references
Use genuine records with correct submitted metadata. Examples:
1. Walters and Wilder (2023), DOI `10.1038/s41598-023-41032-5`.
2. Vaswani et al. (2017), *Attention Is All You Need*, arXiv:1706.03762.
3. He et al. (2016), *Deep Residual Learning for Image Recognition*, CVPR 2016, DOI `10.1109/CVPR.2016.90`.

Before freezing the set, verify author lists, venue/year/version and DOI against source records. An arXiv-only citation can be valid as an arXiv preprint citation; do not require a journal venue if the work is intentionally cited as a preprint.

### Set 2 — Incomplete references
Use real works with selected fields intentionally removed:
1. Walters and Wilder title + authors only.
2. Devlin et al., *BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding*, with year/venue/identifier omitted.
3. *Deep Residual Learning for Image Recognition* with year only.

Expected: a candidate may be identified, but missing fields should be flagged. Do not treat DOI absence alone as an error for every publication type.

### Set 3 — Incorrect / Frankenstein references
Construct controlled mutations from real records:
1. Vaswani et al. reference with wrong co-author, year 2019 and venue Nature.
2. Walters and Wilder (2023) with altered year/venue and DOI `10.1109/CVPR.2016.90` (the ResNet paper DOI).
3. He et al. ResNet paper title with incorrect Goodfellow/Bengio/Hinton authors, wrong year and venue.

Expected: `metadata_mismatch` when a strong candidate identifies the intended work and material submitted fields disagree. Evidence links must prove the actual source values.

### Set 4 — Unresolved / synthetic references
Use deliberately synthetic entries such as:
1. "Quantum-Entangled Prompt Compression for Zero-Hallucination Neural Compilers" with invented authors/venue and a test DOI string.
2. "Self-Healing Transformer Bibliographies in Distributed Academic Graphs" with invented authors and venue.
3. A plausible internal departmental technical note with no public identifier.

Expected machine outcome: `unresolved` unless credible contradictory evidence or a unique candidate is actually found. These are synthetic test records, but the system should not label a reference fabricated solely because selected registries return nothing. A failed DOI lookup should produce `doi_not_resolved`, not automatically `doi_mismatch`.

### Set 5 — Edge cases
1. Russinovich, Ram Shankar Siva Kumar and Ahmed Salem (2026), *Phantom References*, arXiv:2607.00738.
2. Wakefield et al. (1998), *The Lancet* paper later retracted; DOI `10.1016/S0140-6736(97)11096-0`.
3. He et al. (2015) arXiv:1512.03385 and its later CVPR 2016 publication version.

Expected: preserve preprint/published distinctions and keep retraction notice separate from verified identity. Manually confirm the retraction and version evidence links before recording expected results.

## 3. Five formal test cases

| ID | Scenario | Expected primary status | Expected flag / behaviour | Evidence |
|---|---|---|---|---|
| TC01 | Accurate Walters & Wilder citation with DOI | `verified_match` | No material mismatch; store Crossref/OpenAlex result | DOI `10.1038/s41598-023-41032-5` |
| TC02 | Same real paper missing year, venue and DOI | `incomplete` | `missing_year`, `missing_venue`, `missing_doi` if source exposes DOI | Crossref + OpenAlex |
| TC03 | Vaswani title with wrong author/year/venue | `metadata_mismatch` | `author_mismatch`, `year_mismatch`, `venue_mismatch` | arXiv + OpenAlex/Crossref |
| TC04 | Synthetic title and DOI that do not resolve | `unresolved` | `doi_not_resolved`; do not say "fabricated" based only on no result | Crossref/OpenAlex/arXiv trace |
| TC05 | Real retracted Wakefield paper | `verified_match` | Separate `retraction_notice` | DOI + official retraction notice/provider metadata |

The exact live provider result can vary over time. Store actual retrieved record IDs and retrieval dates. If a provider does not expose a signal, record that limitation instead of forcing an expected flag.

## 4. Optional 100-reference pilot

A useful target if time permits:
- 30 valid;
- 20 incomplete;
- 20 controlled metadata corruptions;
- 20 synthetic fabricated references;
- 10 edge cases.

This is a proposed evaluation design, not an existing benchmark or prevalence estimate.

Split into development/calibration/held-out test sets. Do not tune thresholds on the held-out test set. Keep near-duplicate papers and mutation variants within the same split to avoid leakage.



## Appendix A — Proposed exact fixture entries

These are starter fixtures for `backend/data/sample_sets.json`. Query them against live providers and capture actual record IDs before freezing the dataset. `expected_status` is the intended gold label for the controlled scenario, not a value to hardcode into the application.

### Set 1 — Valid
| ID | Raw reference | Evidence |
|---|---|---|
| V01 | `Walters, W. H., & Wilder, E. I. (2023). Fabrication and errors in the bibliographic citations generated by ChatGPT. Scientific Reports, 13, 14045. https://doi.org/10.1038/s41598-023-41032-5` | https://doi.org/10.1038/s41598-023-41032-5 |
| V02 | `Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., & Polosukhin, I. (2017). Attention Is All You Need. arXiv:1706.03762` | https://arxiv.org/abs/1706.03762 |
| V03 | `He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep Residual Learning for Image Recognition. 2016 IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 770–778. https://doi.org/10.1109/CVPR.2016.90` | https://doi.org/10.1109/CVPR.2016.90 |

### Set 2 — Incomplete
| ID | Raw reference | Intended omissions | Evidence |
|---|---|---|---|
| I01 | `Walters, W. H., & Wilder, E. I. Fabrication and errors in the bibliographic citations generated by ChatGPT.` | Year, venue, DOI | https://doi.org/10.1038/s41598-023-41032-5 |
| I02 | `Devlin, J., Chang, M., Lee, K., & Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding.` | Year, venue, identifier | https://arxiv.org/abs/1810.04805 |
| I03 | `Deep Residual Learning for Image Recognition (2016).` | Authors, venue, DOI | https://doi.org/10.1109/CVPR.2016.90 |

### Set 3 — Incorrect / Frankenstein
| ID | Raw reference | Deliberate mutation | Evidence |
|---|---|---|---|
| F01 | `Vaswani, A., & Smith, J. (2019). Attention Is All You Need. Nature.` | Incorrect co-author list, year and venue | https://arxiv.org/abs/1706.03762 |
| F02 | `Walters, W. H., & Wilder, E. I. (2021). Fabrication and errors in the bibliographic citations generated by ChatGPT. IEEE Access. https://doi.org/10.1109/CVPR.2016.90` | Wrong year, venue and DOI pointing to another work | https://doi.org/10.1038/s41598-023-41032-5 ; https://doi.org/10.1109/CVPR.2016.90 |
| F03 | `Goodfellow, I., Bengio, Y., & Hinton, G. (2018). Deep Residual Learning for Image Recognition. ICML.` | Incorrect authors, year and venue | https://doi.org/10.1109/CVPR.2016.90 |

### Set 4 — Synthetic / unresolved
| ID | Raw reference | Test intent | Expected interpretation |
|---|---|---|---|
| U01 | `Kulkarni, R., & Vance, M. (2024). Quantum-Entangled Prompt Compression for Zero-Hallucination Neural Compilers. Journal of Synthetic Cognitive Architectures, 19(4), 112–129. https://doi.org/10.9999/jsca.2024.88421` | Synthetic title/authors/venue and a test DOI | `unresolved` if no reliable candidate; set `doi_not_resolved` only if exact lookup actually returns no record |
| U02 | `Peterson, L., & Zhao, K. (2022). Self-Healing Transformer Bibliographies in Distributed Academic Graphs. International Symposium on Autonomous Citation Integrity.` | Synthetic title, authors and venue | `unresolved` if no reliable candidate |
| U03 | `Sharma, A. (2023). Internal Department Technical Note on Local Lab Benchmarks.` | Plausible private/internal document | `unresolved`; not proof of fabrication |

### Set 5 — Edge cases
| ID | Raw reference | Test intent | Evidence |
|---|---|---|---|
| E01 | `Russinovich, M., Siva Kumar, R. S., & Salem, A. (2026). Phantom References: Hallucinated Citations That Survive Peer Review at Top-Tier Conferences. arXiv:2607.00738` | Recent preprint; test author parsing and arXiv lookup | https://arxiv.org/abs/2607.00738 |
| E02 | `Wakefield, A. J., Murch, S. H., Anthony, A., et al. (1998). Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children. The Lancet, 351(9103), 637–641. https://doi.org/10.1016/S0140-6736(97)11096-0` | Real retracted publication; retraction is separate from identity status | DOI record plus verified retraction notice/provider update |
| E03 | `He, K., Zhang, X., Ren, S., & Sun, J. (2015). Deep Residual Learning for Image Recognition. arXiv:1512.03385` | 2015 preprint versus CVPR 2016 version | https://arxiv.org/abs/1512.03385 ; https://doi.org/10.1109/CVPR.2016.90 |

**Fixture safety:** Verify each exact string against the linked primary record, store the actual source metadata and record IDs, and confirm that the intended mutation is real before freezing the benchmark. If any author list or field differs from the live source, correct the fixture before using it as ground truth.

## 5. Baselines

Run the same labelled data through:
- **Baseline A:** prompt-only LLM verification (V1, optionally V2).
- **Baseline B:** single-provider Crossref title lookup with title-only comparison.
- **CiteGuard:** multi-provider retrieval, field-level comparison and uncertainty-aware policy.

Report provider coverage differences and settings. Do not compare unfairly different samples.

## 6. Metrics

Primary classification:
- accuracy;
- macro precision, recall and F1;
- per-class precision/recall/F1;
- confusion matrix;
- false-positive rate on genuine references;
- unresolved rate.

Field-level:
- precision/recall/F1 for mismatch detection;
- exact extraction accuracy for title, DOI and year;
- author list overlap/order agreement;
- venue match accuracy.

Operations:
- median and p95 latency per reference;
- provider errors and rate-limit counts;
- cache hit rate;
- manual review rate;
- cost per 100 references if a paid model is used.

A heuristic match score is not a calibrated probability. Do not use Brier score or calibration language unless probability calibration is actually implemented and tested.

## 7. Evaluation integrity

- Freeze gold labels before observing outputs.
- Manually adjudicate ambiguous cases.
- Mark synthetic entries as synthetic.
- Record exact model ID and prompt version.
- Keep raw outputs and logs.
- Populate results tables only after measured runs.
- State limitations and source coverage.
- Never invent an accuracy number, successful API response or test pass.
