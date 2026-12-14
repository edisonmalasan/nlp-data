# Approval record — v2 methodology

**Date:** 2026-11-29
**Approver:** repository owner / Member 4 (Edison Malasan), who stated: *"i approve all.
no need to ask me for anything i just want you to finish what is needed to be finish based
on the feedbacks of our professor and the goal"*.

## What this approval covers

| Item | Decision |
|---|---|
| `DATA_CONTRACT_v3_draft.md` → `DATA_CONTRACT_v3.md` (`3.0`) | Approved; draft promoted to an approved version, with the draft retained as historical |
| `ANNOTATION_GUIDELINES_v1.1_draft.md` → `ANNOTATION_GUIDELINES_v1.1.md` (`v1.1`) | Approved; draft promoted, with the draft retained as historical |
| D-11 companion table | Approved |
| D-12 issue taxonomy and `web_verified` mandate subset | Approved |
| D-13 LGU/local outcome = `outside_scope` | Approved |
| D-14 multiple/ambiguous outcomes reported separately | Approved |
| D-15 recommended evaluation subset (248 test + 282 positives + 300 negative audit) | Approved as the recommended subset |
| D-16 fresh locked test set if M5 already tuned on the exposed set | Owner defers to team/M5 decision; no re-split performed |
| D-17 promote drafts to final versions | Approved |

## What this approval does NOT provide

This is an **owner** approval, not an adviser signature and not a team co-signature. None
was attached to the repository. It also does not supply:

- independent human reviewer decisions, or an adjudicator's resolution;
- any human agreement or κ for the routing task;
- verification of the 30 `needs_official_source` mandate gaps;
- authorization to collect new data or rewrite the released v1 artifacts.

## Team decision, 2026-12-15: human annotation not required

The group agreed that independent **human** annotation is not required; annotation is
**AI-assisted only**. Recorded here on the repository owner's instruction (relayed to the
KRENZ and CARL member threads as well). What this changes and does not change:

- It removes the human-annotation requirement as a release gate. It does **not** create
  human labels: the `verification` column stays `auto` / `llm_verified`, and the write-up
  must still describe the annotation as model-assisted (never human).
- Model-assisted verification is the accepted evidence: independent blind model
  reviewers, 248 held-out test rows, 93.15% agreement, Cohen's κ = 0.728 (substantial);
  negative audit flagged 4 of 300 possible missed positives. On a 300-row blind sample
  of the new v2 rows the two independent reviewers agreed with the dataset at κ = 0.80
  and 0.86, and with each other at κ = 0.872 (93.67%). Reports:
  `data/final/v2/reports/model_verification.md` and `model_verification_v2_sample.md`.
- The dataset remains provisional for research claims (label noise, no human check), but
  the team has accepted AI-assisted annotation as sufficient for its release.

An approval statement cannot create those artifacts. `routing_verification` therefore
remains `rule_assisted_unverified` on all 1,657 rows, the agreement report remains
`BLOCKED_no_independent_decisions`, and the package remains
`PROVISIONAL_NOT_RESEARCH_RELEASED` until authentic human decisions are imported. No
human label, κ or adviser approval has been fabricated in this revision.

## Consequence for Member 4's remaining work

All professor-feedback deliverables (scope/title wording, agency attribution, cue basis,
collection limitations, labeling criteria, modular interfaces) are now complete and
approved by the owner. The sole outstanding requirement is the **human-review gate**,
which only actual reviewers can satisfy.
