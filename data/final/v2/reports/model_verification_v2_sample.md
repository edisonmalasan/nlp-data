# Model-assisted verification — v2 blind sample (NOT human)

> Independent model reviewers (KRENZ, CARL), blind to the labels, on the same 300
> rows sampled from the new v2 comments (150 positives + 150 negatives, seed 42).
> Admin id map: `data/processed/v2/review_id_map_v2.csv` (not part of the blind file).
> This is **model-assisted verification**, never human verification.

| Comparison | n | Agreement | Cohen's κ | Confusion |
|---|---:|---:|---:|---|
| KRENZ vs dataset labels | 300 | 90.0% | **0.80** | TP 123 · FP 3 · FN 27 · TN 147 |
| CARL vs dataset labels | 300 | 93.0% | **0.86** | TP 133 · FP 4 · FN 17 · TN 146 |
| **KRENZ vs CARL** (inter-annotator analogue) | 300 | 93.67% | **0.872** | agree-1 122 · agree-0 159 · K1/C0 4 · K0/C1 15 |

Interpretation (Landis & Koch): 0.80–0.87 is *almost perfect* agreement beyond chance.

- The disagreement with the dataset is mostly FN (dataset says actionable, reviewer
  says other): 27 for KRENZ, 17 for CARL. Few positives were invented (FP 3 and 4).
- The two reviewers agree with each other (κ 0.872) about as well as each agrees with
  the dataset, which is what a stable label definition looks like.
- The sample was balanced 50/50 by design, so the κ is not distorted by the ~15% base
  rate; it is not an estimate of test-set accuracy.

**What this does and does not mean.** It supports label quality and shows the
annotation criteria are reproducible across independent annotators. It is not human
verification: no person reviewed these rows, the `verification` column is unchanged,
and the dataset stays provisional for research claims.
