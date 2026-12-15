# Provisional v2 package — Member 5 / Member 6 handoff

**Status: PROVISIONAL. Not a final research release.** The binary task is the unchanged,
validated v1 dataset. The responsible-agency sidecar is an unverified rule draft. The
methodology (`DATA_CONTRACT_v3.md` `3.0`, `ANNOTATION_GUIDELINES_v1.1.md` `v1.1`) was
approved by the repository owner on 2026-11-29 (`APPROVAL_RECORD.md`); an adviser/team
co-signature is not attached. No human annotation, human agreement or adviser approval is
claimed here. See `V2_STATUS.md` and `MANIFEST.json`.

## 1. What is authoritative

| Fact               | Value                                                                                                                             |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------- |
| Primary comments   | `dataset_v2.csv` — 1,657 rows, byte-identical content to released `data/final/dataset_v1.csv`                                     |
| Extension          | `dataset_v2_ext.csv` — unchanged v1 extension, 1,828 rows; **no routing coverage and no new verification**                        |
| Binary label       | `label = 1` actionable, `0` other. **Always `pos_label=1`.**                                                                      |
| Modeling text      | `comment_text_norm` only. Not `post_text`, not `context_text_norm`.                                                               |
| Splits             | `splits/train.csv`, `dev.csv`, `test.csv` are authoritative; join on `comment_id`. The `split` column in the dataset is a mirror. |
| Responsible agency | `routing_annotations.csv`, 1:1 with the dataset on `comment_id`; **draft only**                                                   |
| Mandates           | `agency_mandates.csv` — only `web_verified` rows with a URL may support an assignment                                             |
| Source provenance  | `government_agencies.csv` — where a comment was collected, **not** who should answer it                                           |

## 2. Loading example (avoids duplicate-column merge errors)

The split files contain a `split` column. Do **not** merge whole split frames into the
dataset — that creates `split_x` / `split_y`. Map the authoritative assignment instead:

```python
import pandas as pd

ds = pd.read_csv("dataset_v2.csv")
split_files = {name: pd.read_csv(f"splits/{name}.csv")
               for name in ("train", "dev", "test")}

# Authoritative assignment, joined without duplicate columns.
authoritative = pd.concat(
    [f[["comment_id", "split"]] for f in split_files.values()],
    ignore_index=True,
)
ds["split"] = ds["comment_id"].map(authoritative.set_index("comment_id")["split"])
assert ds["split"].notna().all()

text = ds["comment_text_norm"]      # the ONLY primary feature text
y = ds["label"]                     # 1 = actionable
test_ids = set(split_files["test"]["comment_id"])
X_test = ds[ds["comment_id"].isin(test_ids)]

# Routing is a separate task; join only if doing the approved robustness analysis.
routing = pd.read_csv("routing_annotations.csv")
ds = ds.merge(routing.drop(columns=["routing_verification"]),
              on="comment_id", how="left", validate="one_to_one")
```

Both models must score the same `test.csv`. Do not re-split or tune on the test set here.

## 3. Routing fields and honest handling of uncertainty

`routing_status` ∈ `assigned`, `ambiguous`, `multiple`, `outside_scope`, `unknown`,
`not_applicable`. `not_applicable` means `label = 0`. An actionable comment may legitimately
remain unresolved: 57 rows are `assigned` to a web-checked mandate, 107 `ambiguous`,
102 `unknown`, 16 `outside_scope`. **Do not force these into a single-agency class** for a
convenient multiclass target; report them separately.

`candidate_agency_ids` is a `;`-separated, de-duplicated, deterministic list.
`routing_verification` is `rule_assisted_unverified` on every row — a model pass has not
been recorded as human, and none will be until real decisions are imported through
`review_workflow.py`. `routing_merged.csv` currently contains only `unreviewed_draft`.

## 4. Independent review materials

`review/blind_test_actionability.csv` (248 rows, the held-out test set),
`review/blind_positive_routing.csv` (282 positives) and `review/blind_negative_audit.csv`
(300 negatives: 150 cue-bearing, 150 cue-free) contain only `review_id`, `comment_text`,
`post_text`, `language`. They hide labels, cues, confidences, source pages and proposed
agencies. The `review_id → comment_id` map is admin-only in
`data/processed/v2/review_id_map.csv` and is not part of the blind batch.

Reviewers: see `review/README.md`. Two independent human reviewers should label the
approved subset; a third/adjudicator resolves disagreements after agreement is measured.
Import with `python src/annotate/review_workflow.py import --decisions <file>`, then rerun
`agreement` and `merge`. Keep reviewer identifiers private; do not commit raw decisions.

## 5. Limitations to carry into the write-up

- The labels were produced by **Human-assisted annotation with independent model-assisted
  verification**, not manual human annotation. Verification: 120 rows, 93.3% agreement,
  κ = 0.79; blinded re-label 332 rows, κ = 0.72 with a 0-day washout. This is
  intra-annotator reliability and an upper bound, inter-annotator agreement.
- 1,657 primary rows come from 44 source pages; 37 are below the planned 8-post minimum;
  ten posts hold 49.7% of rows; 553 rows have no post caption; YouTube/X coverage is thin.
- The `language` slice is internally consistent under one written convention but noisy.
- Only 17 of 47 agencies have a checked routing mandate; 30 are explicit gaps.
- Public comments are not a representative sample, do not verify the factual claims in
  them, and do not prove government responsiveness or policy feasibility.

## 6. Checksums

`MANIFEST.json` lists sha256 for every packaged file, counts, blocked gates and the
package version. The released v1 package under `../` is unchanged.

**Do not describe this package as final, approved, or human-verified.**
