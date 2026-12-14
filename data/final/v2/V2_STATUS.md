# V2 status — technical readiness vs research release

**Package:** `data/final/v2/` (`PROVISIONAL_NOT_RESEARCH_RELEASED`).
**Baseline:** commit `75b5547` — released v1, contract `2.0-draft`, 34 columns,
Facebook-only primary, 1,657 rows.
**Updated:** 2026-11-27. Owner: M4 (MALASAN).

> **Technical readiness and final research release are different things.** The first is
> agent-actionable and is implemented below. The second needs external decisions and
> authentic human judgments and is explicitly **blocked**. A blocked external gate is not
> completion of the overall goal, and it is not a reason to abandon the rest of the work.

## 1. Audit and preservation

- The working tree at the start contained an uncommitted off-track regeneration that
  overwrote released v1 artifacts, made the primary dataset all-platform (1,828 rows) and
  altered verification statistics. The diff was preserved at
  `%TEMP%\nlp-data-offtrack-changes.patch`; tracked files were restored to the committed
  baseline. `tools/validate_v2.py` V2-01 confirms no v1 artifact changed relative to HEAD.
- A Windows CRLF checkout artifact in quoted CSV fields was corrected by restoring exact
  committed blob bytes; v1 V-07 passes again with 0 mismatches.
- `data/final/MANIFEST.json` and `data/final/v1` files were not edited by this work.

## 2. Technical readiness — implemented, with evidence

| Workstream                             | Delivered                                                                                                                                                                                                                                                               | Evidence                                                                                                                                         |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| A — contract/method                    | `docs/DATA_CONTRACT_v3_draft.md`, `docs/V2_IMPLEMENTATION_PLAN.md`; companion-table design keeps the 34-column v1 schema intact; D-11…D-17 open                                                                                                                         | `tools/validate_v2.py` V2-02, V2-10                                                                                                              |
| B — mandate registry                   | `data/provenance/agency_mandates.csv` (47 rows; 17 `web_verified` from checked Lawphil sources, 30 `needs_official_source` with empty URL), generator + README; `docs/ROUTING_SCOPE_CANDIDATES.md` lists unapproved non-collection candidates as non-assignable         | `tools/build_mandate_registry.py`; `tests/test_v2.py::test_mandates`                                                                             |
| C — guidelines/cues                    | `docs/ANNOTATION_GUIDELINES_v1.1_draft.md` (Task A / Task B), `docs/ANNOTATION_CUE_BASIS.md` with three ACL citations checked against their abstracts; train/dev-only cue examples                                                                                      | `docs/ANNOTATION_CUE_BASIS.md` §3, §5; `tools/cue_examples.py` (0 test ids)                                                                      |
| D — modular review                     | `src/annotate/routing.py`, `src/annotate/review_workflow.py` (export/import/agreement/merge/adjudication), `tools/negative_audit.py` (all 1,375 negatives screened; 96 flagged, 9 high priority); deterministic drafts, blind exports, validation of imported decisions | `tests/test_v2.py::test_route_examples`, `test_import_validation`, `test_kappa`, `test_merge_preserves_sources`, `test_negative_audit_is_triage` |
| E — collection audit                   | `tools/collection_audit.py` → `docs/COLLECTION_AUDIT.md` + JSON; unusual non-department institutions checked individually; stale `PENDING-RESOLUTION.md` verification wording fixed; stale `dataset_report.json` reported as stale, not hand-edited                     | regenerated artifacts; §3–§4 of the audit                                                                                                        |
| F — validation/tests                   | `tools/validate_v2.py` (14 checks), `tests/test_v2.py` registered in `tests/run_all.py`                                                                                                                                                                                 | `python tests/run_all.py` → **ALL TESTS PASSED**; v1 `python tools/validate_dataset.py` → **18 checks, 0 errors**                                |
| G — package/handoff                    | `data/final/v2/` with primary + extension datasets, splits, routing sidecars, mandate/source registries, guidelines, cue basis, audits, blind batches, data card, manifest/checksums, handoff README; `docs/V2_WORKSTREAM_LOG.md`, `docs/V2_FINAL_REPORT.md`            | `tools/build_v2_release.py --build`; validator V2-11, V2-13                                                                                      |
| E (privacy) — published-artifact audit | `tools/privacy_audit.py` → `docs/PRIVACY_AUDIT.md` + JSON; read-only, no deletions                                                                                                                                                                                      | hits confined to verbatim L0 fields; L1 normalized text clean; remediation needs owner approval                                                  |
| E (collection) — coverage-gap proposal | `docs/SUPPLEMENTARY_COLLECTION_PROPOSAL.md` — sampled, permission-gated, **not executed** despite browser availability                                                                                                                                                  | no new scraping without adviser sign-off; v1 remains untouched                                                                                   |

### Before / after (actually measured)

| Measure                   | v1 baseline                     | v2 package                                                                                                    |
| ------------------------- | ------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Primary rows / labels     | 1,657 / 282 actionable          | unchanged                                                                                                     |
| Splits                    | 1,161 / 248 / 248               | unchanged                                                                                                     |
| Schema                    | 34 columns                      | unchanged; routing in a 1:1 sidecar                                                                           |
| Responsible-agency drafts | none                            | 1,657 sidecar rows: 57 `assigned`, 107 `ambiguous`, 102 `unknown`, 16 `outside_scope`, 1,375 `not_applicable` |
| Mandate sources           | none                            | 17 web-checked, 30 explicit gaps                                                                              |
| Human reviews             | 0 (`human_verified` model pass) | 0 — `rule_assisted_unverified` everywhere                                                                     |

### Commands and results

```
python tools/build_mandate_registry.py     -> 47 rows, 17 web_verified
python src/annotate/routing.py              -> 1657 rows, 57 assigned
python src/annotate/review_workflow.py export -> 248 / 282 / 300 blind rows
python src/annotate/review_workflow.py agreement -> BLOCKED_no_independent_decisions, kappa=None
python src/annotate/review_workflow.py merge  -> 1657 unreviewed_draft
python src/annotate/review_workflow.py adjudication -> 0 disputed rows (no decisions yet)
python tools/collection_audit.py            -> primary 1657, ext 1828, 196 posts
python tools/build_dataset_report.py        -> regenerated v2 report; stale JSON left intact
python tools/cue_examples.py                -> train/dev cue examples; 0 test ids used
python tools/negative_audit.py              -> 1375 negatives screened; 96 flagged, 0 relabels
python tools/validate_dataset.py            -> 18 checks, 0 errors
python tests/run_all.py                     -> ALL TESTS PASSED
python tools/build_v2_release.py --check    -> READY TO BUILD PROVISIONAL v2
python tools/build_v2_release.py --build    -> 44 files + MANIFEST.json; PROVISIONAL
python tools/validate_v2.py                 -> 14 checks, 0 errors
python tools/privacy_audit.py               -> 23 artifacts; hits only in verbatim L0
python tools/run_all_checks.py              -> ALL CHECKS PASSED (18 steps, 0 checksum problems)
   evidence log: data/provenance/checks_log.json
```

Final verification (actual output, 2026-11-27): `python tests/run_all.py` →
**ALL TESTS PASSED** (test_clean, test_to_interim, test_scraper, test_split_validate,
test_v2); `python tools/validate_dataset.py` → **18 checks, 0 errors**;
`python tools/build_v2_release.py --check` → **READY TO BUILD PROVISIONAL v2**;
`python tools/validate_v2.py` → **14 checks, 0 errors**. The v2 report is stored at
`data/final/v2/reports/validation_report.txt`. The untracked `data/final.zip` at the repo
root is a stale convenience archive from the discarded off-track run; it is not part of
either release and was left in place rather than deleted.

## 3. Final research release — BLOCKED (external owners)

| Gate                 | Needed artifact / decision                                                                                                                                                                 | Owner                                      |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------ |
| Methodology sign-off | **Owner-approved 2026-11-29** (`docs/APPROVAL_RECORD.md`); `3.0` and `v1.1` promoted. Adviser/team co-signature not separately attached                                                    | Repository owner; adviser/team if required |
| Mandate review       | Taxonomy approved by owner; **30 `needs_official_source` agencies still need checked sources** before assignment                                                                           | Adviser + RRL owner                        |
| Human annotation     | ≥ 2 independent human reviewers on the approved subset (recommended: all 248 test rows + 282 positives + 300-row negative audit); adjudication after agreement                             | M4 + human reviewers                       |
| Evaluation design    | Decide whether a fresh locked test set is needed if M5 already tuned on the exposed one                                                                                                    | Team + M5                                  |
| Privacy review       | `docs/PRIVACY_AUDIT.md` found identifier patterns only in verbatim L0 `comment_text` / `post_text`; normalized L1 text is clean. No file was edited — any remediation needs owner approval | Repository owner (M4)                      |
| Final release        | Promote drafts to final versions, regenerate counts/manifest, notify M5/M6                                                                                                                 | Adviser + M4                               |

Exact fill-in templates and artifact formats for these gates are in
`docs/DECISIONS_REQUESTED.md` (packaged as `DECISIONS_REQUESTED.md`).

Until the human-review and mandate-source items close: no κ is claimed for routing, no
`human_verified` value is written, and the package is labelled provisional. The owner's
approval of the methodology does not supply human decisions, adviser signature or mandate
sources. The v1 verification figures remain model-assisted, intra-annotator and upper
bound. `docs/TITLE_AND_SCOPE_STATEMENT.md` carries the professor's title/scope input.

## 4. Next independent action

Import authentic reviewer decisions with `review_workflow.py import`, then rerun
`agreement` and `merge`, regenerate the package and rerun both validators. If approval is
still pending, keep the provisional package and report the exact blocker rather than
declaring the goal complete.
