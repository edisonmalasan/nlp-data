# HANDOFF — training the actionable-comment classifier

**From:** Member 4 (dataset producer) · **To:** Member 5 (model) · **Updated:** 2026-12-15
**Status:** technically ready to train; **provisional** (independent human review of labels is still open).

---

## 1. The task

Binary classification of Philippine government Facebook comments:

| Value | Meaning |
|---|---|
| `label = 1` | **actionable** — the comment identifies a concrete action a government body could take |
| `label = 0` | **other** — everything else |

**Always use `pos_label=1`.** A flipped `pos_label` inverts every metric.

## 2. What to train on

All files are under `data/final/v2/training/`. Counts verified on 2026-12-15.

| File | Rows | Actionable | Other | Use |
|---|---:|---:|---:|---|
| `train_balanced.csv` | **2,496** | **1,248** | **1,248** | **fit the model** (recommended) |
| `train_natural.csv` | 8,452 | 1,248 | 7,204 | alternative fit with class weights |
| `dev.csv` | 1,811 | 267 | 1,544 | model selection / thresholding |
| `test.csv` | 1,810 | 267 | 1,543 | final evaluation |

- **Text field: `comment_text_norm` and nothing else.** Do not add `post_text` or `context_text_norm` to the feature space for the primary comparison.
- Balanced view: every train positive kept, negatives subsampled to match (seed 42, deterministic). Regenerate with `python tools/build_training_view.py`.
- Dev/test are **not** rebalanced on purpose: report metrics on the real ~14.8% prior.
- Splits are grouped by `post_id`; a post never straddles train/dev/test. 6,108 unique ids, 0 straddling posts, 0 empty texts (verified).

```python
import pandas as pd
train = pd.read_csv("train_balanced.csv")
dev = pd.read_csv("dev.csv")
test = pd.read_csv("test.csv")
X_train, y_train = train["comment_text_norm"], train["label"]
```

`load_example.py` in the same folder is the tested version of this snippet.

## 2b. The dataset behind these files

Measured 2026-12-15 from `data/processed/v2/dataset_v2.csv` (the authoritative file; splits in `data/processed/v2/splits/`):

| Property | Value |
|---|---|
| Rows | 12,073 (v1's 1,657 preserved byte-for-byte plus new rows) |
| Columns | the 34-column contract schema (`DATA_CONTRACT.md` §5.2) |
| Label 1 / 0 | 1,782 / 10,291 (14.8% actionable) |
| Platforms | Facebook only in the primary file (YouTube/X are the separate extension `dataset_v2_ext.csv`) |
| Source pages / agency ids | 50 / 50 (the original frame plus owner-approved widened official pages) |
| Distinct posts | 1,160 |
| Languages (fil / eng / mixed) | 4,914 / 2,933 / 4,226 (one written convention) |
| Sampling strata (recent / invites) | 11,860 / 213 |
| Rows without a post caption | 1,461 |
| `verification` values | `auto` 11,937 · `llm_verified` 136 · `human_*` **0** |

- **Collection:** public comments read from the rendered DOM in a signed-in browser session, one driver at a time; every raw capture is kept immutable in `data/raw/` (gitignored). Every cleaning exclusion carries a reason code (`X_DUP_EXACT`, `X_DUP_NEAR`, `X_SPAM`, `X_LANG`, `X_OFFICIAL`, `X_EMPTY`, `X_PII`) and the lineage reconciles exactly.
- **Identifier:** `comment_id` = `<platform>_<source_page>_<seq4>`, unique and never reused.
- **Provenance:** source registry `data/provenance/government_agencies.csv`; collection log `data/provenance/collection_log.csv`; widened-frame registry `data/provenance/v2/government_agencies_extension.csv`.
- **Known gaps:** not a probability sample; the platform's recent-feed window is saturated at this depth; many rows lack captions; the extension platforms are thin and not routed.

## 3. What to report

```python
from sklearn.metrics import classification_report, f1_score, confusion_matrix
pred = model.predict(X_test)
print(classification_report(y_test, pred, pos_label=1, zero_division=0))
print("macro F1:", f1_score(y_test, pred, pos_label=1, average="macro"))
print(confusion_matrix(y_test, pred, labels=[0, 1]))   # [[TN, FP], [FN, TP]]
```

Report macro-F1, per-class precision/recall/F1, and the confusion matrix. If you also report the balanced-view numbers, label them separately from the natural-prior test numbers.

## 4. Known limits you must carry into the write-up

- **Labels are LLM-assisted with model-assisted verification only.** No independent human reviewer has checked them. Agreement figures: 120-row verification, 93.3%, κ = 0.79; blinded re-label 332 rows, κ = 0.72 with a 0-day washout (an upper bound, not true test-retest). Do not describe this as manual or human-verified annotation.
- **The test split may already be exposed** if it was used for tuning. If so, do not report it as untouched; agree on a fresh locked set with the team.
- The corpus is not a probability sample: 44 source pages plus widened official pages, the recent-feed window only, ten posts holding a large share of rows, and no captions on many rows.
- **Agency routing is not training-ready.** `data/final/v2/routing_annotations.csv` is a rule draft (`rule_assisted_unverified`, no human decisions); only 17 of 47 agencies have a verified mandate. Do not train on it as ground truth.
- 1,782 actionable comments exist in the full dataset; the owner target is 3,000. The count is short of that, but the training view is complete for the data collected.

## 4b. Verification status (team policy: AI-assisted only)

**Team decision 2026-12-15:** human annotation is not required; AI-assisted annotation is
accepted (`docs/APPROVAL_RECORD.md`). The labels have still **not** been verified by any
independent human, and the write-up must say model-assisted, never human. What exists:

| Pass | Result | Who did it |
|---|---|---|
| Independent verification | 120 rows, 93.3% agreement, Cohen's κ = 0.79 | Independent **model** annotator, blind to pass 1 |
| Blinded re-label | 332 rows, κ = 0.72, **0-day washout** (upper bound, intra-annotator) | **Model** annotator, blind to pass 1 |
| Human review | **none** | `verification` has 0 `human_verified` / `human_labeled` rows |

**Why it matters for training:** label noise caps what any model can learn and makes every reported metric provisional. κ = 0.72–0.79 is substantial agreement, not near-perfect, and the washout was zero, so the re-label κ overstates true reliability.

**Additional model-assisted pass (2026-12-15, `data/final/v2/reports/model_verification.md`):**

| Measure | Result |
|---|---|
| Actionability agreement, 248 blind test rows | **93.15%**, Cohen's κ = **0.728** (substantial) |
| Confusion (reviewer × dataset) | TP 28 · FP 3 · FN 14 · TN 203 |
| Negative audit flagged as possible missed positives | 4 of 300 |
| Routing status agreement vs the draft | 40.4% over 282 rows |
| Routing agency exact agreement (both assigned) | 95.8% over 24 rows |
| v2 sample, 300 new rows: KRENZ vs dataset / CARL vs dataset | κ **0.80** / **0.86** |
| v2 sample: KRENZ vs CARL (inter-annotator analogue) | κ **0.872**, 93.67% agreement |

Reports: `data/final/v2/reports/model_verification.md` (830 rows) and
`model_verification_v2_sample.md` (300 new rows, two independent reviewers).

**Human review (optional under the team decision, not a gate):** if people ever do it,
use ≥ 2 independent reviewers on the same rows, measure agreement first, then adjudicate
disagreements. The tooling for that is already in place.

**How to do it (no labels are shown to reviewers):**

```bash
# blind batches (already generated): review_id, comment_text, post_text, language ONLY
data/final/v2/review/blind_test_actionability.csv
data/final/v2/review/blind_positive_routing.csv
data/final/v2/review/blind_negative_audit.csv
data/final/v2/review/import_template.csv     # fill one row per reviewer per review_id
data/final/v2/review/README.md               # reviewer instructions

# after review
python src/annotate/review_workflow.py import --decisions <filled-file>
python src/annotate/review_workflow.py agreement        # κ, confusion counts, exact denominators
python src/annotate/review_workflow.py adjudication     # only disputed rows
python src/annotate/review_workflow.py merge            # new sidecar; v1 + draft preserved
```

`reviewer_role` must be `human` or `model`; a model pass is never recorded as human. The `review_id` → `comment_id` map is admin-only (`data/processed/v2/review_id_map.csv`) and is not part of the blind batch. Reviewer identifiers stay in the gitignored interim layer, never in the package.

## 5. Do not

- Concatenate post context into the primary features.
- Re-split the data or renumber `comment_id`s.
- Use a `pos_label` other than 1.
- Treat the extension platforms (`dataset_v2_ext.csv`) as fully relabeled or routed.
- Present the provisional package as a final research release.

## 6. Reproduce

```bash
python tools/cycle_v2.py finalize        # rebuild dataset + splits + progress record
python tools/build_training_view.py      # rebuild the balanced training view
python tools/validate_v2.py              # version-aware acceptance checks
python tests/run_all.py                 # full test suite
```

Package documentation: `data/final/v2/README.md`, `V2_STATUS.md`, `APPROVAL_RECORD.md`.
