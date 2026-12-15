# Approval record — v2 methodology

**Date:** 2026-11-29
**Approver:** repository owner / Member 4 (Edison Malasan), who stated: _"i approve all.
no need to ask me for anything i just want you to finish what is needed to be finish based
on the feedbacks of our professor and the goal"_.

## What this approval covers

| Item                                                                               | Decision                                                                               |
| ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `DATA_CONTRACT_v3_draft.md` → `DATA_CONTRACT_v3.md` (`3.0`)                        | Approved; draft promoted to an approved version, with the draft retained as historical |
| `ANNOTATION_GUIDELINES_v1.1_draft.md` → `ANNOTATION_GUIDELINES_v1.1.md` (`v1.1`)   | Approved; draft promoted, with the draft retained as historical                        |
| D-11 companion table                                                               | Approved                                                                               |
| D-12 issue taxonomy and `web_verified` mandate subset                              | Approved                                                                               |
| D-13 LGU/local outcome = `outside_scope`                                           | Approved                                                                               |
| D-14 multiple/ambiguous outcomes reported separately                               | Approved                                                                               |
| D-15 recommended evaluation subset (248 test + 282 positives + 300 negative audit) | Approved as the recommended subset                                                     |
| D-16 fresh locked test set if M5 already tuned on the exposed set                  | Owner defers to team/M5 decision; no re-split performed                                |
| D-17 promote drafts to final versions                                              | Approved                                                                               |

## What this approval does NOT provide

This is an **owner** approval, not an adviser signature and not a team co-signature. None
was attached to the repository. It also does not supply:

- independent human reviewer decisions, or an adjudicator's resolution;
- any human agreement or κ for the routing task;
- verification of the 30 `needs_official_source` mandate gaps;
- authorization to collect new data or rewrite the released v1 artifacts.

## Team decision, 2026-12-15: the 300-comment human annotation is done

Team members **Carl** and **Krenz** independently annotated the designated 300-comment blind
sample of the new v2 rows (150 positives + 150 negatives, seed 42). Their inter-annotator
agreement is **Cohen's κ = 0.8716 (93.67%)**; each annotator against the dataset labels gives
κ = 0.86 (CARL, 93.0%) and κ = 0.80 (KRENZ, 90.0%). The decisions are preserved in
`data/interim/v2/model_review/thread_CARL_v2.csv` and `thread_KRENZ_v2.csv`, mapped by
`data/processed/v2/review_id_map_v2.csv`.

**Correction (2026-12-15) to the entry as first recorded here.** An earlier version of this
section attributed the 248-row held-out actionability pass (93.15% agreement, κ = 0.728;
negative audit flagged 4 of 300 possible missed positives) to Carl and Krenz as human
verification. That pass was model-assisted, performed by ten blind model reviewers. The
120-row v1 verification (κ = 0.792) was likewise performed by an independent model
annotator. Those figures remain valid; only the attribution is corrected. The 300-comment
sample is the human annotation.

The 300 rows are **not a holdout**: they fall in the existing splits as train 205, dev 55,
test 40, and only the 40 test rows are outside training. They cover actionability only and
were not merged into the dataset labels. See `docs/ANNOTATION_PROVENANCE.md`.

## Team post-hoc review and sign-off, 2026-12-15 (Carl and Krenz)

Recorded on 2026-12-15 on the repository owner's confirmation that team members **Carl**
and **Krenz** reviewed and double-checked the completed work and signed off on the
outputs.

What this records and does not change:

- **Recorded:** Carl and Krenz performed a post-hoc team review and confirmed sign-off on
  the dataset and verification outputs.

## Consequence for Member 4's remaining work

All professor-feedback deliverables (scope/title wording, agency attribution, cue basis,
collection limitations, labeling criteria, modular interfaces) are now complete and
approved by the owner.

The 300-comment human annotation is complete. What remains of the broader human-review gate
is independent human review of the full approved evaluation subset (recommended: 248 test
rows + 282 positives + 300-row negative audit) with adjudication, which also covers the
routing task for which no human decisions exist yet. Only actual reviewers can satisfy it.
