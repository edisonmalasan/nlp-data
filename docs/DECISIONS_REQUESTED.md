# Decisions and artifacts requested — unblock final research release

**Status (updated 2026-11-29):** the repository owner approved all methodology decisions;
`DATA_CONTRACT_v3.md` (`3.0`) and `ANNOTATION_GUIDELINES_v1.1.md` (`v1.1`) have been
promoted and item 1 below is closed (see `docs/APPROVAL_RECORD.md`). An adviser/team
co-signature is still not attached. Items 2–6 cannot be produced by the data-collection
agent; nothing there has been fabricated.

## 1. What is needed, from whom

| # | Requested artifact | Owner | Effect when supplied |
|---|---|---|---|
| 1 | Signed approval of `DATA_CONTRACT_v3_draft.md`, `ANNOTATION_GUIDELINES_v1.1_draft.md`, D-11…D-17 | **Owner approved 2026-11-29; CLOSED** (`APPROVAL_RECORD.md`); adviser/team co-signature not attached | Drafts promoted to approved `3.0` / `v1.1` |
| 2 | Two independent human reviewer assignments with language competence (Filipino / English / code-switching), plus an adjudicator | M4 + reviewers | Blind batches can be completed and agreement measured |
| 3 | Filled reviewer decision files for the approved subset (recommended: 248 test rows, 282 positives, 300-row negative audit) | Human reviewers | `review_workflow.py import → agreement → adjudication → merge` can produce real provenance and κ |
| 4 | Verification of the 30 `needs_official_source` rows in `data/provenance/agency_mandates.csv` and confirmation of the cue/inventory claims | RRL owner + adviser | More agencies become assignable with traceable mandates |
| 5 | Decision whether a fresh locked evaluation set is needed if M5 already tuned on the exposed test set | Team + M5 | Evaluation design can be locked |
| 6 | Approval for privacy remediation of verbatim L0 fields listed in `docs/PRIVACY_AUDIT.md`, and for the plan in `docs/SUPPLEMENTARY_COLLECTION_PROPOSAL.md` | Repository owner | Remediation / collection can proceed without silently rewriting released files |

## 2. Decision template (items 1 and 5)

```
Decision record — date: __________   decision owner: __________
D-11 companion table vs in-schema routing fields:  APPROVE / REJECT / MODIFY: ______
D-12 issue-category taxonomy and mandate subset:    APPROVE / REJECT / MODIFY: ______
D-13 LGU/local outcome = outside_scope:             APPROVE / REJECT / MODIFY: ______
D-14 multiple/ambiguous outcomes reported separately: APPROVE / REJECT / MODIFY: ______
D-15 evaluation subset (248 test + 282 positives):  APPROVE / REJECT / MODIFY: ______
D-16 fresh locked test set needed?                   YES / NO / DEFER: ______
D-17 promote v1.1-draft and 3.0-draft to final?      APPROVE / DEFER: ______
Notes / conditions: ________________________________________________
```

## 3. Reviewer decision template (items 2 and 3)

Keep reviewer identifiers pseudonymous; do not put names or contact details in the file.
One row per reviewer per `review_id`, in CSV or JSONL:

```
review_id,reviewer_id,reviewer_role,task,label,routing_status,responsible_agency_id,rationale
BL-00001,reviewer-A,human,actionability,1,,,reason for actionable/other
BL-00001,reviewer-A,human,routing,,assigned,dswd,mandate RA 11310 section 14
```

- `reviewer_role` must be `human` or `model`; a model pass must never be recorded as human.
- `task` is `actionability` (`label` 0/1) or `routing` (`routing_status` from the allowed
  set, and `responsible_agency_id` when `assigned`).
- The blind batches are in `data/final/v2/review/`; the admin-only id map is in
  `data/processed/v2/review_id_map.csv`. The model-assisted negative screen is in
  `data/final/v2/reports/negative_audit.csv` and is **not** a blind batch.

## 4. What happens automatically once supplied

```
python src/annotate/review_workflow.py import --decisions <filled-file>
python src/annotate/review_workflow.py agreement
python src/annotate/review_workflow.py adjudication
python src/annotate/review_workflow.py merge
python tools/run_all_checks.py
```

The package can then be promoted from `PROVISIONAL_NOT_RESEARCH_RELEASED` to a final
release **only** if the recorded decisions and agreement support it. Until then the
honest status remains: technical readiness achieved, final research release blocked.
