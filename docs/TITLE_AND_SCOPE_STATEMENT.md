# Accurate title and scope statement — for the paper owner (Member 1)

Professor feedback: "fix title". The wording below is the accurate dataset scope that the
write-up must use. Paper framing and the final title remain Member 1's and the adviser's
responsibility; this is the factual input, not an edit of their conclusions.

## Recommended title (descriptive, not final editorial wording)

**Detecting Actionable Suggestions and Requests in Filipino, English and Filipino-English
Code-Switched Comments on Philippine Government Facebook Posts**

## Scope statement

| Item                  | Accurate statement                                                                                                                                                                                                                                                                       |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Source platform       | **Facebook only** is the primary dataset (`dataset_v2.csv`, 1,657 top-level comments). YouTube (101) and X (70) are a separate extension (`dataset_v2_ext.csv`, 1,828 rows), not the headline corpus. Reddit contributed nothing.                                                        |
| Source accounts       | 44 source pages, all verified as official government/national-agency accounts; 47 distinct agency IDs in the 62-row source registry.                                                                                                                                                     |
| Languages             | Filipino 755, English 528, code-switched/mixed 374, under one written language convention. A few Cebuano/Boholano rows in Latin script remain and are counted.                                                                                                                           |
| Time window           | Comments captured 2026-10-20 to 2026-10-22 (UTC) from the most recent public posts visible to one signed-in session; not a probability sample.                                                                                                                                           |
| Task definition       | Binary `actionable` = the comment identifies a concrete action a government body could take; `other` = everything else. `label = 1` actionable; use `pos_label=1`.                                                                                                                       |
| Agency attribution    | A **second, separate task**: draft responsible-agency annotations keyed by `comment_id`, based on checked mandates. 57 rows assigned to 17 web-verified mandates; 107 ambiguous, 102 unknown, 16 outside_scope. These are unverified drafts, not gold labels.                            |
| Source vs responsible | The page that published a post is **not** evidence of who should answer the comment. Source fields are provenance only.                                                                                                                                                                  |
| Annotation method     | **Human-assisted annotation with independent model-assisted verification**, not manual annotation. Verification 120 rows, 93.3% agreement, κ = 0.79; blinded re-label 332 rows, κ = 0.72, 0-day washout (intra-annotator, upper bound). 24 post-hoc label corrections logged separately. |
| Limitations           | Ten posts hold 49.7% of rows; 37 of 44 accounts are below the planned 8-post minimum; 553 rows have no post caption; public availability is not representativeness and does not verify claims or government responsiveness.                                                              |

**Do not write** "manually annotated", "human verification", or "inter-annotator
agreement" for this dataset. The evidence supports model-assisted annotation and
verification only.
