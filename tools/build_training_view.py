"""
build_training_view.py — a balanced TRAINING view derived from dataset_v2.

The authoritative dataset is never modified. This builds a separate,
reproducible training package:

  data/final/v2/training/train_balanced.csv   all train positives + an equal
                                              number of train negatives (seed 42)
  data/final/v2/training/dev.csv              unchanged (natural prior)
  data/final/v2/training/test.csv             unchanged (natural prior)
  data/final/v2/training/README.md            what it is and how to load it
  data/final/v2/training/load_example.py      tested loading example
  data/final/v2/training/manifest.json        counts, seed, source hashes

Why only the train split is balanced: dev and test must keep the real class
prior, otherwise the reported metrics describe a world that does not exist.
Downsampling is a training convenience, not a change to the dataset.

    python tools/build_training_view.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

DATASET = P("data", "processed", "v2", "dataset_v2.csv")
SPLITS = P("data", "processed", "v2", "splits")
OUTDIR = P("data", "final", "v2", "training")
SEED = 42


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the balanced training view")
    ap.add_argument("--dataset", default=DATASET)
    ap.add_argument("--splits", default=SPLITS)
    ap.add_argument("--outdir", default=OUTDIR)
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args(argv)

    rows = read_csv(args.dataset)
    by_id = {r["comment_id"]: r for r in rows}
    fields = list(rows[0].keys())
    split_ids = {}
    for name in ("train", "dev", "test"):
        ids = [r["comment_id"] for r in read_csv(os.path.join(args.splits, f"{name}.csv"))]
        split_ids[name] = ids
        write_csv(os.path.join(args.outdir, f"{name}.csv" if name != "train" else "train_natural.csv"),
                  [by_id[i] for i in ids if i in by_id], fields)

    train = [by_id[i] for i in split_ids["train"] if i in by_id]
    pos = sorted((r for r in train if r["label"] == "1"), key=lambda r: r["comment_id"])
    neg = sorted((r for r in train if r["label"] == "0"), key=lambda r: r["comment_id"])
    rng = random.Random(args.seed)
    keep_neg = rng.sample(neg, min(len(pos), len(neg)))
    balanced = pos + keep_neg
    # deterministic order, grouped by post so a reader can see the grouping
    balanced.sort(key=lambda r: (r["post_id"], r["comment_id"]))
    write_csv(os.path.join(args.outdir, "train_balanced.csv"), balanced, fields)

    post_train = {r["post_id"] for r in train}
    post_bal = {r["post_id"] for r in balanced}
    manifest = {
        "seed": args.seed,
        "source": "data/processed/v2/dataset_v2.csv",
        "source_sha256": sha256(args.dataset),
        "authoritative": False,
        "purpose": "balanced training view; the authoritative dataset is unchanged",
        "label_encoding": {"1": "actionable", "0": "other", "pos_label": 1},
        "modeling_text_field": "comment_text_norm",
        "train_natural": {"rows": len(train),
                          "actionable": len(pos), "other": len(neg),
                          "actionable_rate": round(len(pos) / len(train), 4) if train else 0},
        "train_balanced": {"rows": len(balanced),
                           "actionable": sum(1 for r in balanced if r["label"] == "1"),
                           "other": sum(1 for r in balanced if r["label"] == "0"),
                           "negatives_dropped": len(neg) - len(keep_neg),
                           "posts_kept": len(post_bal), "posts_in_natural_train": len(post_train)},
        "dev_rows": len(split_ids["dev"]), "test_rows": len(split_ids["test"]),
        "dev_test_policy": "unchanged natural prior - do not rebalance the evaluation sets",
        "caveat": ("Labels are Human-assisted with model-assisted verification only; "
                   "the independent human-review gate is still open. This package is "
                   "technically ready for training, not a final research release."),
    }
    with io.open(os.path.join(args.outdir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    readme = f"""# Training view (balanced) - v2

Derived from `data/processed/v2/dataset_v2.csv` (sha256 `{manifest['source_sha256'][:16]}...`).
The authoritative dataset is **not** modified.

| File | Rows | Actionable | Other | Use |
|---|---:|---:|---:|---|
| `train_balanced.csv` | {len(balanced)} | {manifest['train_balanced']['actionable']} | {manifest['train_balanced']['other']} | fit the model |
| `train_natural.csv` | {len(train)} | {len(pos)} | {len(neg)} | alternative fit (use class weights) |
| `dev.csv` | {len(split_ids['dev'])} | natural prior | natural prior | model selection |
| `test.csv` | {len(split_ids['test'])} | natural prior | natural prior | final evaluation |

- Seed `{args.seed}`; every train positive kept, negatives subsampled to match.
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

Caveat: {manifest['caveat']}
"""
    with io.open(os.path.join(args.outdir, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(readme)

    load_example = '''"""Tested loading example for the v2 training view."""
import pandas as pd

train = pd.read_csv("train_balanced.csv")
dev = pd.read_csv("dev.csv")
test = pd.read_csv("test.csv")
for name, df in (("train", train), ("dev", dev), ("test", test)):
    assert df["comment_id"].is_unique, name
    assert set(df["label"]) <= {0, 1}, name
print("train", len(train), "dev", len(dev), "test", len(test))
print("actionable share  train", round(train.label.mean(), 3),
      "dev", round(dev.label.mean(), 3), "test", round(test.label.mean(), 3))
'''
    with io.open(os.path.join(args.outdir, "load_example.py"), "w", encoding="utf-8") as fh:
        fh.write(load_example)

    print(f"wrote {args.outdir}")
    print(f"  train_balanced {len(balanced)} rows "
          f"({manifest['train_balanced']['actionable']} actionable / "
          f"{manifest['train_balanced']['other']} other)")
    print(f"  train_natural  {len(train)} rows ({len(pos)} / {len(neg)})")
    print(f"  dev {len(split_ids['dev'])} | test {len(split_ids['test'])} (natural prior)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
