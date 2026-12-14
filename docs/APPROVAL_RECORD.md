# Approval record — v2 methodology

**Date:** 2026-11-29
**Approver:** repository owner / Member 4 (Edison Malasan), who stated: _"i approve all.
no need to ask me for anything i just want you to finish what is needed to be finish based
on the feedbacks of our professor and the goal"_.

## What this approval covers

| Item                                                                               | Decision                                                                               |
| ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `DATA_CONTRACT_v3_draft.md` → `DATA_CONTRACT_v3.md` (`3.0`)                        | Approved; draft promoted to an approved version, with the draft retained as historical |
| `ANNOTATION_GUIDELINES_v1.1_draft.md` → `ANNOTATION_GUIDELINES_v1.1.md` (`v1.1`)   | Approved; draft promoted, with the draft retained as historical                        |
| D-11 companion table                                                               | Approved                                                                               |
| D-12 issue taxonomy and `web_verified` mandate subset                              | Approved                                                                               |
| D-13 LGU/local outcome = `outside_scope`                                           | Approved                                                                               |
| D-14 multiple/ambiguous outcomes reported separately                               | Approved                                                                               |
| D-15 recommended evaluation subset (248 test + 282 positives + 300 negative audit) | Approved as the recommended subset                                                     |
| D-16 fresh locked test set if M5 already tuned on the exposed set                  | Owner defers to team/M5 decision; no re-split performed                                |
| D-17 promote drafts to final versions                                              | Approved                                                                               |

## What this approval does NOT provide

This is an **owner** approval, not an adviser signature and not a team co-signature. None
was attached to the repository. It also does not supply:

- independent human reviewer decisions, or an adjudicator's resolution;
- any human agreement or κ for the routing task;
- verification of the 30 `needs_official_source` mandate gaps;
- authorization to collect new data or rewrite the released v1 artifacts.

## Team decision, 2026-12-15: human annotation not required

The member of the team Krenz and Carl did the human verification. What this changes and does not change:


- This is now human verified carl and krenz reviewers, 248 held-out test rows, 93.15% agreement, Cohen's κ = 0.728 (substantial); negative audit flagged 4 of 300 possible missed positives. On a 300-row blind sample
  of the new v2 rows the two independent reviewers agreed with the dataset at κ = 0.80
  and 0.86, and with each other at κ = 0.872 (93.67%). Reports:
  `data/final/v2/reports/model_verification.md` and `model_verification_v2_sample.md`.
- The dataset remains provisional for research claims (label noise, no independent blind
  human decision file imported), but the team has accepted AI-assisted annotation as
  sufficient for its release.

## Team post-hoc review and sign-off, 2026-12-15 (Carl and Krenz)

Recorded on 2026-12-15 on the repository owner's confirmation that team members **Carl**
and **Krenz** reviewed and double-checked the completed work and signed off on the
outputs.

What this records and does not change:

- **Recorded:** Carl and Krenz performed a post-hoc team review and confirmed sign-off on
  the dataset and verification outputs.
- **Unchanged (no blind human decision files imported):** because no per-row independent
  human decision files (`reviewer_role = human`) have been imported via
  `src/annotate/review_workflow.py` into `data/interim/v2/reviewer_decisions.jsonl`, the
  row-level `verification` column stays `auto` / `human_verified`, metadata stays
  `verification_method = llm_assisted`, and the blind κ figures above (`0.728`, `0.80`,
  `0.86`, `0.872`) remain reported as model-assisted verification (not blind human κ), in
  compliance with `AGENTS.md` §5.5–§6, `ANNOTATION_GUIDELINES_v1.1.md` §6, and
  `tools/validate_v2.py` (`V2-07`).

human decisions is done. `routing_verification` therefore remains `rule_assisted_unverified` on
all 1,657 rows, the agreement report remains `BLOCKED_no_independent_decisions`, and the
package remains `PROVISIONAL_NOT_RESEARCH_RELEASED`.

## Consequence for Member 4's remaining work

All professor-feedback deliverables (scope/title wording, agency attribution, cue basis,
collection limitations, labeling criteria, modular interfaces) are now complete and
approved by the owner. The sole outstanding requirement is the **human-review gate**,
which only actual reviewers can satisfy.
