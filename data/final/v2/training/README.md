# Training view (balanced) - v2

Derived from `data/processed/v2/dataset_v2.csv` (sha256 `addafed05d139bb2...`).
The authoritative dataset is **not** modified.

| File                 | Rows |    Actionable |         Other | Use                                 |
| -------------------- | ---: | ------------: | ------------: | ----------------------------------- |
| `train_balanced.csv` | 2496 |          1248 |          1248 | fit the model                       |
| `train_natural.csv`  | 8452 |          1248 |          7204 | alternative fit (use class weights) |
| `dev.csv`            | 1811 | natural prior | natural prior | model selection                     |
| `test.csv`           | 1810 | natural prior | natural prior | final evaluation                    |

- Seed `42`; every train positive kept, negatives subsampled to match.
- Dev/test are **not** rebalanced: report metrics on the real class prior.
- Text field: `comment_text_norm` only. Label: `label` (1 = actionable). Use `pos_label=1`.
- Splits are grouped by `post_id`, so a post never straddles train/dev/test.

```python
import pandas as pd
train = pd.read_csv("train_balanced.csv")
dev = pd.read_csv("dev.csv")
test = pd.read_csv("test.csv")
X_train, y_train = train["comment_text_norm"], train["label"]
```

Caveat: Labels are Human-assisted with model-assisted verification only; the independent human-review gate is still open. This package is technically ready for training, not a final research release.
