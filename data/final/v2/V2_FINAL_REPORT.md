# V2 final execution report — Member 4

**Status:** technical readiness achieved; final research release blocked. This report
follows `GOAL.md` §13. Date: 2026-11-27.

---

## 1. Baseline, changes and implemented workstreams

- **Baseline commit:** `75b5547` — released v1 (`2.0-draft`, 34 columns, Facebook-only
  primary, 1,657 rows). No new commit was made; no v1 data file, label, split,
  `comment_id` or `data/final/MANIFEST.json` was changed.
- **Start-of-work audit:** the working tree contained an uncommitted off-track
  regeneration that overwrote v1 artifacts, made the primary all-platform and altered
  verification statistics. The diff was preserved at
  `%TEMP%\nlp-data-offtrack-changes.patch`; tracked files were restored to committed bytes.
- **Workstreams A–G** implemented: draft contract/guidelines; mandate registry; cue basis;
  routing engine and blind-review workflow; collection, privacy and eligibility audits;
  version-aware validator and tests; provisional package and handoffs. Per-workstream
  files, evidence and dependencies: `docs/V2_WORKSTREAM_LOG.md`.

## 2. Before / after statistics (actually measured)

| Measure                            | v1 baseline                                                       | v2 package                                                                                              |
| ---------------------------------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Primary rows                       | 1,657 (Facebook only)                                             | 1,657 — unchanged                                                                                       |
| Extension rows                     | 1,828                                                             | 1,828 — included with explicit "no routing coverage" caveat                                             |
| Label 1 / 0                        | 282 / 1,375 (17.0%)                                               | unchanged                                                                                               |
| Languages fil / eng / mixed        | 755 / 528 / 374                                                   | unchanged                                                                                               |
| Source pages / distinct agency ids | 44 / 44                                                           | unchanged; 47 ids in the 62-row source registry                                                         |
| Train / dev / test                 | 1,161 / 248 / 248                                                 | unchanged; split files authoritative                                                                    |
| Routing status                     | not represented                                                   | 57 `assigned`, 107 `ambiguous`, 102 `unknown`, 16 `outside_scope`, 1,375 `not_applicable`               |
| Assigned to verified mandates      | —                                                                 | dpwh 28; dti 5; deped 4; DA 4; bfp 3; PhilHealth 3; FDA 3; bir 2; BSP 1; NMP 1; PRC 1; NDRRMC 1; DSWD 1 |
| Verification method                | `llm_assisted` (120 rows, 93.3%, κ=0.792; re-label 332, κ=0.7225) | unchanged for the binary label; routing = `rule_assisted_unverified` on all 1,657 rows                  |
| Mandates                           | none                                                              | 17 `web_verified`, 30 `needs_official_source`                                                           |
| Human-reviewed rows                | 0                                                                 | 0                                                                                                       |

The binary label was not recounted to match a target. No kappa is claimed for routing.

## 3. Tests, validators and manifest identifiers

```
python tools/build_mandate_registry.py   -> 47 rows, 17 web_verified
python src/annotate/routing.py            -> 1657 rows, 57 assigned
python src/annotate/review_workflow.py export       -> 248 / 282 / 300 blind rows
python src/annotate/review_workflow.py agreement    -> BLOCKED_no_independent_decisions, kappa=None
python src/annotate/review_workflow.py adjudication -> 0 disputed rows (no decisions)
python src/annotate/review_workflow.py merge        -> 1657 unreviewed_draft
python tools/collection_audit.py         -> primary 1657, ext 1828, 196 posts
python tools/build_dataset_report.py     -> regenerated report; historical JSON untouched
python tools/privacy_audit.py            -> 23 artifacts; hits only in verbatim L0
python tools/cue_examples.py             -> train/dev only; 0 test ids used
python tools/validate_dataset.py         -> 18 checks, 0 errors
python tools/negative_audit.py           -> 1375 negatives screened; 96 flagged, 0 relabels
python tools/validate_v2.py              -> 14 checks, 0 errors
python tests/run_all.py                  -> test_v2: OK / ALL TESTS PASSED
python tools/run_all_checks.py           -> ALL CHECKS PASSED (18 steps, 0 checksum problems)
   evidence log: data/provenance/checks_log.json
python tools/build_v2_release.py --check -> READY TO BUILD PROVISIONAL v2
python tools/build_v2_release.py --build -> 40 files + MANIFEST.json, 0 checksum mismatches
```

Package identifier: `nlp-actionable-comments-v2-provisional`, status
`PROVISIONAL_NOT_RESEARCH_RELEASED`, contract `3.0-draft` (not approved), guideline
`v1.1-draft` (not approved). Reports: `data/final/v2/reports/validation_report.txt`,
`review_agreement.json`, `collection_audit.json`, `privacy_audit.json`, `cue_examples.json`,
`negative_audit.json` (full model-assisted screen of the 1,375 other labels; triage only).

## 4. Human review / approval status and blockers

No human annotation, model pass recorded as human, or adviser approval exists. The v1
reliability figures describe model-assisted passes and are intra-annotator with a zero-day
washout (upper bound), inter-annotator agreement.

| Blocker                                                                                                                                                     | Owner                                      |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| Methodology approval — **owner-approved 2026-11-29** (`docs/APPROVAL_RECORD.md`); drafts promoted to `3.0` / `v1.1`. Adviser/team co-signature not attached | Repository owner; adviser/team if required |
| Obtain ≥ 2 independent human reviewers and adjudication; import decisions                                                                                   | M4 + human reviewers                       |
| Verify 30 `needs_official_source` mandates (taxonomy owner-approved; source checks still absent)                                                            | RRL owner + adviser                        |
| Approve privacy remediation of verbatim L0 text                                                                                                             | Repository owner                           |
| Approve any supplementary collection plan                                                                                                                   | Adviser + owner                            |

These are reported as **blocked**, never marked passed.

## 5. Artifacts and instructions for Members 5 and 6

- **M5:** `data/final/v2/README.md` gives the tested loading example (map `split` from the
  authoritative split files instead of merging whole frames), `pos_label=1` rule,
  `comment_text_norm`-only allowlist, and the routing statuses that must not be collapsed.
  `docs/HANDOFF_M5_M6.md` explains unresolved cases and the evaluation-set question.
- **M6:** `docs/HANDOFF_M5_M6.md` gives measured counts, capture dates, sampling design,
  exclusions, language/source/assigned-agency distributions, limitations, and corrected
  factual wording for the paper ("Human-assisted annotation with independent model-assisted
  verification" — never "manual" or "human-verified").
- Reviewers: `data/final/v2/review/README.md` and blind batches. Import with
  `python src/annotate/review_workflow.py import --decisions <file>`, then rerun
  `agreement`, `adjudication`, `merge`, the package builder and both validators.

## 6. Remaining independent work and next action

All agent-actionable requirements are implemented and verified, and the methodology has
been promoted to approved versions on the owner's 2026-11-29 instruction
(`docs/APPROVAL_RECORD.md`). The remaining action requires external artifacts: authentic
human reviewer decisions and the 30 mandate-source checks listed in §4. An approval
statement cannot supply either, so none were fabricated. The correct statement is
**technical readiness achieved, final research release blocked**; this is not a
declaration that the goal is complete.
