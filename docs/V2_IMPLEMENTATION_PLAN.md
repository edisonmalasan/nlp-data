# V2 implementation plan — Member 4

**Status:** working plan; updated as work completes. **Directive:** `docs/GOAL.md`.
**Baseline:** commit `75b5547` (v1 release, contract `2.0-draft`, 34 columns, Facebook-only
primary, 1,657 rows).

## Audit result (before editing)

- The committed v1 release is intact and passes its own validator (18 checks, 0 errors).
- The working tree contained an **uncommitted, off-track regeneration**: it overwrote
  `data/final/` and `data/processed/` v1 artifacts, made the "primary" dataset all-platform
  (1,828 rows), and changed verification κ / agreement without a decision record. That
  conflicts with GOAL §2, §3, §8 and §10. The diff was saved to
  `%TEMP%\nlp-data-offtrack-changes.patch` and the tracked files were restored to the
  committed baseline with `git checkout -- .`. No v1 artifact was modified by this work.
- The repository already has a mature v1 pipeline (`src/annotate`, `src/clean`, `tools/`,
  `tests/run_all.py`) that is reused rather than duplicated.

## Workstreams

| WS | Deliverable | Status |
|---|---|---|
| A | Draft contract `3.0-draft` + pending decisions; source vs responsible agency separated; routing fields in a **companion table** keyed by `comment_id` (v1 schema untouched) | done |
| B | `data/provenance/agency_mandates.csv` from verified Lawphil sources; unverified entries explicitly marked, never used to assign | done (17 verified / 30 gaps) |
| C | Revised guidelines `v1.1-draft` (Task A / Task B) + `docs/ANNOTATION_CUE_BASIS.md` with checked citations and counterexamples | done |
| D | `src/annotate/routing.py` (deterministic draft), `src/annotate/review_workflow.py` (blind export / import / agreement / merge); no human impersonation | done |
| E | `tools/collection_audit.py` generating `docs/COLLECTION_AUDIT.md`; stale `PENDING-RESOLUTION.md` wording corrected | done |
| F | `tools/validate_v2.py`, `tests/test_v2.py`, `tests/run_all.py` registration | done (12 v2 checks, 0 errors; all tests pass) |
| G | `data/final/v2/` provisional package, manifest/checksums, data card, handoffs for M5/M6 | done (provisional; research gates blocked) |

## Non-negotiables carried into v2

1. `label = 1` actionable; `pos_label=1`. v1 labels/splits/comment_ids are never changed.
2. Politeness markers remain evidence, never the definition.
3. Primary modeling field is `comment_text_norm` only; routing fields live in a sidecar.
4. Both models still score the same `test.csv`; split files remain authoritative.
5. No fabricated human annotation, verification, κ, approval or collection record.
   `routing_verification` is `rule_assisted_unverified` until real decisions are imported.
6. Technical readiness and final research release are reported separately.

## Completion evidence to produce

- `python tests/run_all.py` — real output.
- `python tools/validate_dataset.py` — v1 still passes.
- `python tools/validate_v2.py` — v2 checks pass with gate explicitly blocked.
- `python tools/build_v2_release.py --check` and `--build`.
- sha256 comparison of v1 shipped files against `data/final/MANIFEST.json`.
