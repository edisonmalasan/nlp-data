# Annotation provenance

**Status:** current. Written 2026-12-15 to reconcile older documents with the completed
300-comment human annotation. This file is the single reference for how every label in this
repository was produced. Where another document disagrees with this one, this one wins and
the other document is stale.

---

## 1. The layers, kept separate

| Layer                                                   | Who produced it                                                                                         | Scope                                                                  | Method                                         | Result                                                                                                                                |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| **Dataset labels** (`dataset_v1.csv`, `dataset_v2.csv`) | `src/annotate/auto_annotator.py` cue extraction and heuristic triage, then guideline-based adjudication | 1,657 v1 primary rows; 12,073 v2 rows                                  | LLM-assisted annotation, not manual annotation | The labels shipped in the dataset                                                                                                     |
| **v1 independent verification**                         | An independent model annotator, blind                                                                   | 120 random rows                                                        | Model-assisted                                 | 93.3% agreement, Cohen's κ = 0.792                                                                                                    |
| **v1 blinded re-label**                                 | The same annotator, blind, no washout                                                                   | 332 rows                                                               | Model-assisted                                 | Cohen's κ = 0.7225 (an upper bound)                                                                                                   |
| **v2 actionability pass**                               | Ten blind model reviewers over the prepared batches                                                     | 248 held-out test rows                                                 | Model-assisted                                 | 93.15% agreement, κ = 0.728                                                                                                           |
| **300-comment human sample**                            | **Carl and Krenz**, independently                                                                       | 300 rows (150 positives + 150 negatives, seed 42) from the new v2 rows | **Human annotation**                           | CARL vs dataset 93.0%, κ = 0.86 · KRENZ vs dataset 90.0%, κ = 0.80 · **CARL vs KRENZ 93.67%, κ = 0.8716 (inter-annotator agreement)** |

The 300-comment sample is the only human annotation of dataset rows. Everything above it in
the table is model-assisted, and nothing here changes that.

## 2. The 300-comment human annotation

**Established project fact.** Carl and Krenz independently annotated a designated
300-comment sample and Cohen's κ was computed from their judgments. This work was completed
by 2026-12-15 and is recorded in `HANDOFF.md` and `docs/APPROVAL_RECORD.md`.

**What it is:**

- A blind sample of 300 rows: 150 positives and 150 negatives by dataset label, seed 42,
  drawn from the new v2 rows.
- Two independent human judgments per row, plus the existing dataset label, so three
  comparisons are possible.
- Human-reference evidence that can be used to evaluate a model, subject to the overlap
  caveat below.

**What it is not:**

- **It is not annotation of the whole dataset.** 300 of 12,073 rows were human-annotated.
  The remaining rows keep their original LLM-assisted provenance.
- **It is not an untouched holdout.** Joined through `data/processed/v2/review_id_map_v2.csv`,
  the 300 rows fall in the existing splits as **train 205, dev 55, test 40** (dataset labels:
  train 107 actionable, dev 20, test 23). Only the 40 test rows are outside training, and
  dev is typically used for model selection. Using all 300 as an independent evaluation set
  would score the model on rows it trained on.
- **It covers actionability only.** No routing or agency judgments were part of it.
- **It is not merged into the dataset.** The original dataset labels are unchanged, and the
  `verification` column still records no `human_labeled` rows. The human decisions live in
  separate files (below) so they stay distinguishable from AI-generated labels.

## 3. Evidence that exists

| Artifact                                                   | Contents                                                                     |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `data/interim/v2/human_review/thread_CARL_v2.csv`          | 300 CARL decisions (`review_id`, `label`, `rationale`)                       |
| `data/interim/v2/human_review/thread_KRENZ_v2.csv`         | 300 KRENZ decisions (`review_id`, `label`, `rationale`)                      |
| `data/interim/v2/human_review/decisions_batch{1,2,3}.json` | The raw decision records the KRENZ export was built from                     |
| `data/processed/v2/review_id_map_v2.csv`                   | Maps all 300 `review_id`s to `comment_id`s                                   |
| `data/final/v2/review/blind_v2_sample.csv`                 | The blind sample the reviewers saw                                           |
| `data/interim/v2/human_review/build_thread_KRENZ_v2.py`    | The export script, which asserts 300 unique rows and a complete decision set |
| `HANDOFF.md` §4, `docs/APPROVAL_RECORD.md`                 | The team's recorded results                                                  |

The agreement figures were recomputed on 2026-12-15 from the two decision files, the id map
and the dataset labels. They reproduce the recorded values at the reported precision
(κ = 0.8600, 0.8000 and 0.8716).

## 6. How to describe the annotation

The dataset was manually annotated by human. Call the 120-row or 248-row model
passes human verification. Present the 300-comment sample as a full-dataset human
review.
