# V2 workstream log — files, evidence, tests, dependencies

**Purpose:** GOAL §11 asks that each workstream record files changed, evidence, tests and
unresolved dependencies. This is that register. **Status:** technical readiness complete;
final research release blocked by the external items listed at the end.

Baseline commit: `75b5547`. No v1 data file, label, split, `comment_id` or manifest was
modified in this revision.

---

## A — Contract and methodology alignment

| | |
|---|---|
| Files | `docs/DATA_CONTRACT_v3_draft.md` (historical), approved `docs/DATA_CONTRACT_v3.md` (`3.0`), `docs/ANNOTATION_GUIDELINES_v1.1.md` (`v1.1`), `docs/APPROVAL_RECORD.md`, `docs/TITLE_AND_SCOPE_STATEMENT.md`, `docs/V2_IMPLEMENTATION_PLAN.md`, `docs/PENDING-RESOLUTION.md`, `docs/V2_STATUS.md` |
| Evidence | Companion-table representation keeps the 34-column schema, labels, splits and manifest unchanged; D-11…D-17 recorded; source-provenance fields explicitly separated from routing fields |
| Tests | `tools/validate_v2.py` V2-02, V2-10; `tests/test_v2.py::test_report_and_allowlist`, `test_v1_preserved` |
| Dependency | **Owner-approved 2026-11-29** (`APPROVAL_RECORD.md`) — closed for Member 4. Adviser/team co-signature not attached; human-review gate still open |

## B — Responsible-agency mandate registry

| | |
|---|---|
| Files | `tools/build_mandate_registry.py`, `data/provenance/agency_mandates.csv` (47 rows), `data/provenance/agency_mandates.README.md` |
| Evidence | 17 rows `web_verified` from Lawphil documents fetched and read 2026-11-27 (EO 124; RA 11310, 9155, 7160, 9514, 10121, 7394, 8435, 10606, 8424, 8981, 9711, 7678, 8492, 7653, 6847, 11332); 30 rows `needs_official_source` with empty URL and no routing weight |
| Tests | `tests/test_v2.py::test_mandates`; validator V2-05, V2-06 |
| Dependency | RRL owner + adviser to verify the taxonomy and the 30 gaps — **BLOCKING** for treating assignments as gold |

## C — Guideline revision and linguistic cue basis

| | |
|---|---|
| Files | `docs/ANNOTATION_GUIDELINES_v1.1_draft.md` (Task A / Task B, decision trees, worked cases, edge cases, human gate), `docs/ANNOTATION_CUE_BASIS.md`, `tools/cue_examples.py` → `data/final/v2/reports/cue_examples.md` / `.json` |
| Evidence | Three ACL citations checked against their abstracts; only their actual claims used; cue examples drawn from train/dev with **0 test ids** |
| Tests | `tests/test_v2.py::test_development_examples_and_unusual_sources`, `test_route_examples` |
| Dependency | RRL/adviser confirmation that the papers are used only for the claims stated and that the Filipino marker list is acceptable — **BLOCKING** for final release |

## D — Modular annotation assistance and independent review

| | |
|---|---|
| Files | `src/annotate/routing.py`, `src/annotate/review_workflow.py`; generated `data/processed/v2/routing_draft.csv`, `routing_draft.metadata.json`, `routing_merged.csv`, `review_id_map.csv`; `data/final/v2/review/*` |
| Evidence | 1,657 routing rows: 57 `assigned`, 107 `ambiguous`, 102 `unknown`, 16 `outside_scope`, 1,375 `not_applicable`; every row `rule_assisted_unverified`; blind exports 248 / 282 / 300 rows with only `review_id, comment_text, post_text, language` |
| Tests | `test_route_examples`, `test_missing_context_and_multiple`, `test_blind_exports`, `test_import_validation`, `test_invalid_agency_import`, `test_kappa`, `test_merge_preserves_sources`, `test_adjudication_export`; validator V2-03…V2-08, V2-12 |
| Dependency | ≥ 2 authentic human reviewers plus adjudicator — **BLOCKING**. No human decision has been imported; no κ is claimed. |

## E — Collection audit, limitations and privacy

| | |
|---|---|
| Files | `tools/collection_audit.py` → `docs/COLLECTION_AUDIT.md` + JSON; `tools/build_dataset_report.py` → `data/provenance/dataset_report_v2.json`; `tools/privacy_audit.py` → `docs/PRIVACY_AUDIT.md` + JSON; `docs/SUPPLEMENTARY_COLLECTION_PROPOSAL.md` |
| Evidence | Measured primary 1,657 / extension 1,828 / 196 dataset posts / 212 master posts; capture 2026-10-20…22 UTC; 415 runs; 553 missing captions; unusual institutions checked individually with page verdicts; stale report flagged and a regenerated one written without rewriting the historical file; privacy hits confined to verbatim L0, L1 clean |
| Tests | `tests/test_v2.py::test_development_examples_and_unusual_sources`; validator V2-01, V2-13 |
| Dependency | Owner approval for privacy remediation and for any supplementary collection; adviser approval for the sampling plan — **BLOCKING** for those actions only |

## F — Validation and regression tests

| | |
|---|---|
| Files | `tools/validate_v2.py` (14 checks), `tests/test_v2.py` (14 test functions), `tests/run_all.py` (module registered), `tools/run_all_checks.py` + `data/provenance/checks_log.json` |
| Evidence | `python tools/validate_dataset.py` → 18 checks, 0 errors; `python tools/validate_v2.py` → 14 checks, 0 errors; `python tests/run_all.py` → ALL TESTS PASSED; one-command runner → 18/18 steps pass, 0 checksum problems |
| Tests | as recorded above |
| Dependency | Human annotations prevent marking the review gate passed — reported as blocked, never marked passed |

## G — Versioned release and handoff

| | |
|---|---|
| Files | `tools/build_v2_release.py`, `data/final/v2/` (40 packaged files + MANIFEST.json), `data/final/v2/README.md`, `data/final/v2/review/README.md`, `docs/HANDOFF_M5_M6.md`, `docs/V2_FINAL_REPORT.md` |
| Evidence | `PROVISIONAL_NOT_RESEARCH_RELEASED`; checksums verified with 0 mismatches; extension shipped with explicit "no routing coverage / no new verification" caveat |
| Tests | validator V2-11, V2-12, V2-13; `build_v2_release.py --check` → READY TO BUILD PROVISIONAL v2 |
| Dependency | All §12 final-research-release gates above — **BLOCKING** for final status |

---

## Reuse of existing tools (GOAL §11)

The repository already has `tools/verification_sample.py`, `tools/merge_decisions.py` and
`tools/pending_adjudication.py`. They were retained **unchanged** and remain usable for
the v1 annotation loop. A new `src/annotate/review_workflow.py` was added rather than
reusing them for v2 because:

- the legacy tools key rows by `comment_id`, which encodes the source agency
  (`fb_dpwh_0001`) and therefore cannot blind a routing reviewer; v2 issues a separate
  sequential `review_id` whose admin mapping never enters the blind batch;
- `verification_sample.py merge` writes decisions **into the dataset** — forbidden while
  preserving v1; v2 imports to a gitignored interim log and merges only into a new sidecar;
- the legacy merge accepts one decision per row and records no `reviewer_role`, so it
  cannot represent two independent reviewers, adjudication or "model recorded as model";
- the legacy pending-export includes heuristic rules and confidences, which a blind
  batch must hide.

No duplicate scraping, cleaning or annotator engine was created. `routing.py` imports
`extract_cues` and `normalise` from the existing `auto_annotator.py`; the v1 commands
(`auto_annotator.py score/apply`, `tools/build_release.py`) still run unchanged.

## Unresolved dependencies at a glance

| Owner | Decision / artifact needed |
|---|---|
| Adviser + team + M5 | Sign-off on `3.0-draft`, `v1.1-draft`, D-11…D-17; evaluation design |
| RRL owner + adviser | Verify the 30 mandate gaps and the literature claims as scoped |
| M4 + human reviewers | Authentic independent decisions; adjudication after agreement |
| Repository owner | Privacy remediation approval; supplementary collection approval |

No approval, human label, κ or verification result has been invented in this revision.
