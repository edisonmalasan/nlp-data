# Handoff — Member 5 (model) and Member 6 (results)

**Package:** `data/final/v2/` — **PROVISIONAL**, not a final research release. The
methodology is owner-approved (`docs/APPROVAL_RECORD.md`, 2026-11-29); the human-review gate
is still open.
**Read with:** `README.md` in the package, `V2_STATUS.md`, `APPROVAL_RECORD.md`,
`TITLE_AND_SCOPE_STATEMENT.md`, `MANIFEST.json`.

## 1. Member 5 — model development

**What is unchanged and usable now**

- `dataset_v2.csv`: the released v1 primary dataset, 1,657 Facebook comments, 34 columns,
  byte-identical content to `data/final/dataset_v1.csv`.
- `label = 1` actionable, `0` other. Use `pos_label=1` in every metric call and report the
  confusion matrix as `[[TN, FP], [FN, TP]]` for `labels=[0, 1]`.
- `comment_text_norm` is the **only** primary text field. Do not concatenate `post_text` or
  `context_text_norm`; they are annotation context and a separately labelled robustness
  analysis.
- `splits/{train,dev,test}.csv` are authoritative (1,161 / 248 / 248), grouped by
  `post_id`, seed 42. Both models score the same `test.csv`. Map splits from those files
  rather than merging whole frames (the package `README.md` has a tested loading example).
- Exclusions: 282 actionable / 1,375 other; 17.0% actionable; languages 755 fil /
  528 eng / 374 mixed.

**What is new but NOT gold**

- `routing_annotations.csv` is a 1:1 sidecar keyed by `comment_id`. It is a deterministic
  rule draft (`routing_verification = rule_assisted_unverified` on every row), not a human
  label. Statuses: 57 `assigned`, 107 `ambiguous`, 102 `unknown`, 16 `outside_scope`,
  1,375 `not_applicable`. **Do not collapse ambiguous/multiple/unknown rows into a single
  agency class** or train/evaluate a router on these drafts as ground truth.
- Only 17 of 47 agencies have a `web_verified` mandate in `agency_mandates.csv`. Source
  pages (`government_agencies.csv`, `source_page`, `agency_id`) are provenance, not targets.
- No `label`, split or `comment_id` may be changed or renumbered; no re-splitting here.

**What M5 must decide**

- If the original test set was already used for tuning, a fresh locked evaluation set must
  be discussed with the team; do not report the exposed set as untouched.
- Model-input allowlist for the primary comparison: `comment_text_norm` only. Routing
  inputs are a separate, approved task — do not mix them into the binary comparison.

## 2. Member 6 — results, conclusion, editing

**Verified dataset facts to report** (recomputed in `docs/COLLECTION_AUDIT.md`):

- 1,657 primary Facebook comments; extension 1,828 across Facebook/YouTube/X.
- Capture window 2026-10-20T13:45Z to 2026-10-22T22:00Z, UTC; 415 logged runs; 196 distinct
  posts in the dataset (212 in the post master — state the unit).
- 44 source pages; 37 below the planned 8-post minimum; ten posts hold 49.7% of rows;
  DPWH + DepEd + DILG hold 55.6%; 553 rows (33.4%) have no caption.
- Cleaning/exclusion ledger: 4,415 raw captured = 1,657 candidate + 2,758 excluded
  (`X_DUP_EXACT` 2,468; `X_SPAM` 110; `X_OFFICIAL` 69; `X_DUP_NEAR` 76; `X_LANG` 35).
  Deduplication precedes spam filtering, and every removal has a reason code.
- Source-agency distribution (primary): dpwh 502, deped 268, dilg 151, doh 77,
  OfficeOfTheVicePresidentPH 47; five of 44 agencies clear the 40-comment floor.
- Routing distribution (draft only): 57 assigned to a web-checked mandate — dpwh 28,
  dti 5, deped 4, DA 4, bfp 3, PhilHealth 3, FDA 3, bir 2, and one each to BSP, NMP,
  PRC, NDRRMC and DSWD. 107 ambiguous, 102 unknown, 16 outside_scope. These are not
  gold labels; report the unresolved categories separately.
- Sampling is non-probability: recent public posts visible to a signed-in session, not
  chosen by comment richness. Public availability is not population representativeness,
  does not verify claimants' factual assertions, and does not prove agency responsiveness.
- Source-vs-responsible distinction: the page that published a post does not establish
  who should answer a comment. Routing is a separate mandate-based task; unresolved cases
  are preserved honestly.

**Corrected wording for the paper owner (do not edit conclusions or invent results):**

> The dataset was produced by **Human-assisted annotation with independent model-assisted
> verification**, not manual annotation by a human researcher. Comments were labelled by
> `src/annotate/auto_annotator.py` (cue extraction → heuristic triage → guideline-based
> adjudication); low-confidence rows and a random 10% audit sample were adjudicated. An
> independent model annotator, blind to the first pass, verified 120 rows (93.3% agreement,
> Cohen's κ = 0.79; `verification = human_verified`, `verification_method = llm_assisted`).
> A blinded re-label of 332 rows gave κ = 0.72. With one annotator this is
> **intra-annotator reliability (test-retest)**, not inter-annotator agreement; the
> re-label had a **0-day washout**, so κ is an **upper bound**. Twenty-four post-hoc label
> corrections are logged separately in `data/provenance/adjudication_log.csv`.

Do **not** write "manually annotated", "human verification" or "inter-annotator
agreement". The v2 routing drafts add no human evidence and must not be described as
human-reviewed or approved.

## 3. Open gates (owners)

| Gate                                                                                  | Owner                |
| ------------------------------------------------------------------------------------- | -------------------- |
| Approve `DATA_CONTRACT_v3_draft.md`, `ANNOTATION_GUIDELINES_v1.1_draft.md`, D-11…D-17 | Adviser + team + M5  |
| Verify the 30 `needs_official_source` mandates and the cue taxonomy                   | Adviser + RRL owner  |
| Obtain ≥ 2 independent human reviewers and adjudicate disagreements                   | M4 + human reviewers |
| Decide whether a fresh locked evaluation set is needed                                | Team + M5            |

Until these close, report **technical readiness achieved, final research release blocked**.
