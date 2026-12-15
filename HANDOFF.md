# HANDOFF — the actionable-comment classifier

**From:** Member 4 (dataset producer) · **To:** Member 5 (model) · **Updated:** 2026-12-15
**Status:** technically ready to train; **provisional**

This document describes the data and what is known about it.

---

## 1. The task

Binary classification of Philippine government Facebook comments:

| Value       | Meaning                                                                                |
| ----------- | -------------------------------------------------------------------------------------- |
| `label = 1` | **actionable** — the comment identifies a concrete action a government body could take |
| `label = 0` | **other** — everything else                                                            |

`1` is the positive class, and the project's metrics use `pos_label=1`. A flipped
`pos_label` inverts every reported metric.

## 2. Training files

All under `data/final/v2/training/`, counts verified 2026-12-15:

| File                 |  Rows | Actionable | Other | Description                                                            |
| -------------------- | ----: | ---------: | ----: | ---------------------------------------------------------------------- |
| `train_balanced.csv` | 2,496 |      1,248 | 1,248 | every train positive plus an equal number of train negatives (seed 42) |
| `train_natural.csv`  | 8,452 |      1,248 | 7,204 | the unmodified training split                                          |
| `dev.csv`            | 1,811 |        267 | 1,544 | development split, natural prior                                       |
| `test.csv`           | 1,810 |        267 | 1,543 | held-out split, natural prior                                          |

- The modeling text field is `comment_text_norm`. `post_text` and `context_text_norm` are
  annotation context only and are not part of the primary feature space.
- The balanced view is deterministic (`python tools/build_training_view.py`, seed 42).
- Dev and test keep the natural class prior (~14.8% actionable), so metrics computed on
  them describe the real distribution.
- Splits are grouped by `post_id`: 6,108 unique comment ids, no post straddles two
  splits, no empty normalized text (checked).

```python
import pandas as pd
train = pd.read_csv("train_balanced.csv")
dev = pd.read_csv("dev.csv")
test = pd.read_csv("test.csv")
X_train, y_train = train["comment_text_norm"], train["label"]
```

`load_example.py` in the same folder is the tested version of this snippet.

## 3. The dataset behind these files

Measured 2026-12-15 from `data/processed/v2/dataset_v2.csv` (splits in
`data/processed/v2/splits/`):

| Property                           | Value                                                                                        |
| ---------------------------------- | -------------------------------------------------------------------------------------------- |
| Rows                               | 12,073 (v1's 1,657 preserved byte-for-byte, plus new rows)                                   |
| Columns                            | 34, the contract schema (`DATA_CONTRACT.md` §5.2)                                            |
| Label 1 / 0                        | 1,782 / 10,291 (14.8% actionable)                                                            |
| Platforms                          | Facebook only in the primary file; YouTube/X are the separate extension `dataset_v2_ext.csv` |
| Source pages / agency ids          | 50 / 50 (original frame plus owner-approved widened official pages)                          |
| Distinct posts                     | 1,160                                                                                        |
| Languages (fil / eng / mixed)      | 4,914 / 2,933 / 4,226                                                                        |
| Sampling strata (recent / invites) | 11,860 / 213                                                                                 |
| Rows without a post caption        | 1,461                                                                                        |
| `verification` values              | `auto` 11,937 · `human_verified` 136 · `human_*` 0                                           |

- **Collection:** public comments read from the rendered DOM in a signed-in browser
  session, one driver at a time. Raw captures are immutable in `data/raw/` (gitignored).
  Every cleaning exclusion carries a reason code (`X_DUP_EXACT`, `X_DUP_NEAR`, `X_SPAM`,
  `X_LANG`, `X_OFFICIAL`, `X_EMPTY`, `X_PII`) and the lineage reconciles exactly.
- **Identifier:** `comment_id` = `<platform>_<source_page>_<seq4>`, unique, never reused.
- **Provenance:** `data/provenance/government_agencies.csv` (source registry),
  `data/provenance/collection_log.csv` (collection log),
  `data/provenance/v2/government_agencies_extension.csv` (widened frame).
- **Known gaps:** not a probability sample; the platform's recent-feed window is
  saturated at this depth; many rows lack captions; the extension platforms are thin
  and have no routing annotations.

## 4. Verification and reliability

The main dataset labels are human-assisted and were verified by model passes. Separately, a
300-comment human sample was annotated by two team members, Carl and Krenz. The full
provenance is in `docs/ANNOTATION_PROVENANCE.md`.

| Pass                          | Result                                                                                                    | Reviewer                                     |
| ----------------------------- | --------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| Independent verification (v1) | 120 rows, 93.3% agreement, Cohen's κ = 0.79                                                               | independent model annotator, blind           |
| Blinded re-label (v1)         | 332 rows, κ = 0.72, 0-day washout (an upper bound)                                                        | model annotator, blind                       |
| 300-comment human sample      | CARL vs dataset 93.0%, κ = 0.86 · KRENZ vs dataset 90.0%, κ = 0.80 · **CARL vs KRENZ 93.67%, κ = 0.8716** | Carl and Krenz, independent human annotators |

The `verification` column records the model pass: 136 rows carry `human_verified`, which is
the contract's value for it, while the metadata records `verification_method = human_assisted`.
It does not mean a person labeled those rows. The 300 human decisions are kept separately in
`data/interim/v2/model_review/thread_CARL_v2.csv` and `thread_KRENZ_v2.csv` and were not
merged into the dataset.

**Independent model verification (2026-12-15)** — ten blind model reviewers over the
prepared review batches, joined against the dataset through the admin id map
(`tools/model_verification.py`):

| Measure                                       | Result                                                    |
| --------------------------------------------- | --------------------------------------------------------- |
| Actionability, 248 held-out test rows         | agreement **93.15%**, Cohen's κ = **0.728** (substantial) |
| Confusion (reviewer × dataset)                | TP 28 · FP 3 · FN 14 · TN 203                             |
| Negative audit, 300 rows                      | **4** flagged as possible missed positives                |
| Routing status agreement vs the rule draft    | 40.4% over 282 rows                                       |
| Routing agency exact agreement, both assigned | 95.8% over 24 rows                                        |

**300-row blind sample of the new v2 rows** (150 positives + 150 negatives, seed 42),
annotated independently by two team members, Carl and Krenz:

| Comparison                                |   n | Agreement | Cohen's κ |
| ----------------------------------------- | --: | --------: | --------: |
| KRENZ vs dataset labels                   | 300 |     90.0% |  **0.80** |
| CARL vs dataset labels                    | 300 |     93.0% |  **0.86** |
| KRENZ vs CARL (inter-annotator agreement) | 300 |    93.67% | **0.872** |

The model-verification reports that were once cited here (`model_verification.md`,
`model_verification_v2_sample.md`) were removed with `data/final/v2/reports/` in commits
`8d29327` and `d81a00b`. The figures above are reproduced from the surviving decision files
and `tools/model_verification.py`.

**Interpretation.** κ between 0.72 and 0.87 is substantial-to-almost-perfect agreement
beyond chance. The disagreement with the dataset is mostly in the FN direction (the
dataset says actionable, the reviewer says other): 14 of 248, and 30 (KRENZ) or 21 (CARL)
of 300. The two independent annotators agree with each other (κ = 0.8716) about as well as
each agrees with the dataset, which suggests the criteria are reproducible. The 300 rows
are not a holdout: joined through `review_id_map_v2.csv` they fall in train 205, dev 55 and
test 40.

## 5. Known limits

- Label noise: the main labels are human-assisted. On the 300-comment human sample each annotator agreed with the
  dataset at κ 0.80–0.86 and the two annotators agreed with each other at κ 0.87 rather than near-perfect. The v1
  re-label had no washout, so its κ overstates reliability.
- The test split may already be exposed if it was used for tuning; a fresh locked set
  would be the alternative to reporting it as untouched.
- Non-probability sampling, feed-window saturation, post concentration (a few posts hold
  many rows), missing captions, and thin extension platforms.
- Public comments are not representative of the population, do not verify the factual
  claims inside them, and do not demonstrate government responsiveness or policy
  feasibility.

## 6. Conventions the released package follows

- The primary feature text is `comment_text_norm` only.
- The split files are authoritative; the `split` column in the dataset mirrors them.
- `pos_label=1` in every metric call.
- The routing sidecar is a rule draft (`rule_assisted_unverified`), not a gold label.
- The extension platforms are not relabeled and not routed.
- The package is provisional, not a final research release.

## 7. Reproducing the artifacts

```bash
python tools/cycle_v2.py finalize        # rebuild dataset + splits + progress record
python tools/build_training_view.py      # rebuild the balanced training view
python tools/model_verification.py       # recompute model-assisted agreement and kappa
python tools/validate_v2.py              # version-aware acceptance checks
python tests/run_all.py                 # full test suite
```

Package documentation: `data/final/v2/README.md`, `V2_STATUS.md`, `APPROVAL_RECORD.md`.
