# Blind review instructions (human gate — currently open)

These batches are ready to use. **No review has been performed.** Do not report any
agreement statistic until authentic decisions exist.

## Batches

| File | Rows | Task |
|---|---|---|
| `blind_test_actionability.csv` | 248 | Label the held-out test set for Task A (actionability). Recommended minimum for a strong evaluation. |
| `blind_positive_routing.csv` | 282 | For every actionable comment, identify the responsible agency or record `ambiguous` / `multiple` / `unknown` / `outside_scope`. |
| `blind_negative_audit.csv` | 300 | Check for missed positives: 150 cue-bearing and 150 cue-free negatives. |
| `import_template.csv` | 0 | The import format; one row per reviewer per `review_id`. |

Each batch has only `review_id`, `comment_text`, `post_text`, `language`. Labels, heuristic
cues, confidences, source pages and proposed agencies are deliberately hidden. The
`review_id → comment_id` mapping is admin-only (`data/processed/v2/review_id_map.csv`) and
is **not** in these files. `review_id` does not encode the source agency.

An additional **admin-only** artifact, `reports/negative_audit.csv`, screens all 1,375
v1 `other` rows with the engine and flags 96 possible missed positives (9 high priority).
It is model-assisted triage, **not** blind and **not** a relabel; it belongs to the
coordinator, not to a reviewer, and no v1 label was changed. Do not use it to select test
rows by model error.

## Rules for reviewers

1. Use `docs/ANNOTATION_GUIDELINES_v1.1_draft.md` — Task A (actionability) and Task B
   (responsible agency) are separate. An actionable comment can remain unrouted.
2. Judge the **comment**. Post context may disambiguate an action; it may not create a
   request the comment does not make.
3. Politeness markers are evidence, never the definition. Look for a concrete action.
4. For routing, decide the action before matching an agency. Consult
   `agency_mandates.csv`; only `web_verified` rows with a source URL support an assignment.
   A source page or an agency mention is not responsibility. Local/LGU matters are
   `outside_scope`; never invent an LGU from an unspecified location.
5. Record uncertainty honestly. `unknown`, `ambiguous`, `multiple` and `outside_scope`
   are valid final answers.
6. Use at least two independent reviewers who read Filipino, English and code-switching.
   Measure agreement **before** adjudication; a third reviewer or an approved procedure
   resolves disagreements afterwards.

## Importing decisions (do not commit raw reviewer files)

Fill `import_template.csv` with columns:

```
review_id,reviewer_id,reviewer_role,task,label,routing_status,responsible_agency_id,rationale
```

- `reviewer_role` is `human` or `model`. **Never record a model pass as human.**
- `task` is `actionability` or `routing`. For actionability set `label` to `0`/`1`; for
  routing set `routing_status` and, when `assigned`, a `responsible_agency_id` from
  `government_agencies.csv`.
- Keep `reviewer_id` pseudonymous. Do not put names, emails or contact details in the file.
- Keep the filled file local/private; import it to the gitignored interim layer:

```
python src/annotate/review_workflow.py import --decisions <your-filled-file.csv>
python src/annotate/review_workflow.py agreement
python src/annotate/review_workflow.py merge
```

`import` validates IDs, allowed values, completeness, provenance and duplicate
`(review_id, reviewer_id, task)` pairs, and appends accepted rows without editing any
released file. `agreement` reports Cohen's κ and confusion counts with the declared
denominator policy. `merge` writes a **new** sidecar with separate provenance and preserves
the original draft and v1 labels.

Only after those steps and adviser sign-off may the release be promoted from provisional.
