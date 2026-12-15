# GOAL — Member 4: NLP Dataset Revision and Responsible Agency Annotation

**Repository:** `edisonmalasan/nlp-data`  
**Owner:** Member 4 — Edison Malasan (data collection, scraping, annotation)  
**Consumers:** Member 5 (model development); Member 6 (results, conclusion, final editing)  
**Status:** Proposed revision; methodological changes require team/adviser approval.  
**Baseline:** Existing `dataset_v1` release, contract `2.0-draft`, annotation guidelines `v1.0`.

## 1. Mission

Revise the existing dataset and its supporting pipeline to address the professor's feedback within Member 4's scope. Deliver a versioned, reproducible, traceable dataset that supports:

1. Binary detection of actionable suggestions and requests in Filipino, English and Filipino-English code-switched Facebook comments.
2. Independent annotation of the government agency responsible for addressing an actionable comment, rather than assuming it is the agency whose page published the post.
3. Explicit, evidence-based labeling criteria that distinguish communicative intent from surface keywords.
4. Transparent documentation of the actual collection process, sampling limitations, language coverage, annotation reliability and unresolved cases.
5. A stable, reusable data and annotation interface for Members 5 and 6.

Preserve the original research comparison of TF-IDF + Logistic Regression versus the same approach augmented with linguistic features. The model implementation and final research conclusions belong to other members. Do not redesign the research or claim that the revised dataset has been approved or human-verified until the corresponding evidence exists.

## 2. Scope and ownership

| Professor feedback                          | Member 4 deliverable                                                                                                  | Boundary                                                                     |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Fix title                                   | Supply accurate dataset scope, languages, platforms and task definitions.                                             | Paper framing/title belongs to the paper owner and adviser.                  |
| Link actionable comments to proper agencies | Responsible-agency ground truth, mandate registry, routing annotation guidelines, validation and distribution report. | Member 5 implements and evaluates predictive routing.                        |
| Basis of actionable words                   | Document cue selection, evidence, counterexamples and independent label verification.                                 | RRL owners validate academic justification; Member 5 designs model features. |
| Clear collection limitations                | Audit actual collection, source eligibility, exclusions, sampling and limitations.                                    | Member 6 integrates verified limitations into the paper.                     |
| Proper comment labeling criteria            | Revised guidelines, review workflow, independent annotations, agreement and adjudication records.                     | Actual human judgments require human participants.                           |
| Reusable/modular model                      | Maintain modular data/annotation code and stable feature/label interfaces.                                            | No training, inference app, model redesign or model performance claims.      |

### Non-goals

- Do not replace the whole repository, discard the existing dataset, or start a new scraping campaign without evidence of need.
- Do not alter the original binary label semantics without explicit methodological approval.
- Do not assign all road or bridge requests to DPWH, or infer the responsible agency solely from `source_page`, `agency_id`, agency mentions or keywords.
- Do not implement Member 5's classifier, production router, dashboard, model training, or final paper conclusions.
- Do not fabricate comments, labels, official sources, human annotations, reliability statistics, collection records, approvals or experimental results.
- Do not bypass platform restrictions, collect private content or publish unnecessary personal identifiers. Do not silently delete historical evidence or rewrite Git history.

## 3. Baseline and repository inspection

Before editing, inspect the current `main` branch and record its commit, relevant files, existing validation results, and any changes since the prior review. Read `AGENTS.md`, `CONTEXT.md`, `README.md`, `DATA_CONTRACT.md`, `docs/ANNOTATION_GUIDELINES.md`, `docs/COLLECTION_PROTOCOL.md`, `docs/DATA_CARD.md`, `docs/PENDING-RESOLUTION.md`, the current paper/plan, `src/annotate/`, `src/clean/`, `src/collect/`, `tools/`, `tests/`, and the released manifest/metadata.

The previously inspected release reported the following (recompute and reconcile rather than blindly copying):

| Item                               |                                  Reported v1 baseline |
| ---------------------------------- | ----------------------------------------------------: |
| Primary Facebook comments          |                                                 1,657 |
| Actionable / other                 |                                           282 / 1,375 |
| Extended multiplatform comments    |                                                 1,828 |
| Source accounts                    |                                                    44 |
| Filipino / English / mixed         |                                       755 / 528 / 374 |
| Train / development / test         |                                     1,161 / 248 / 248 |
| Split method                       |                                 Post-grouped; seed 42 |
| Existing schema                    |                                            34 columns |
| Model-assisted verification sample |                     120; 93.3% agreement; kappa 0.792 |
| Blinded model re-label sample      | 332; 92.47% agreement; kappa 0.7225; zero-day washout |
| Validation report                  |                          18 checks; 0 errors reported |

These are historical repository claims, not newly measured human reliability or proof of semantic correctness. Preserve v1 and its manifest. Create an auditable v2 revision rather than overwrite released artifacts. If the repository has evolved, adapt the implementation to its actual state and document the differences.

## 4. Workstream A — Contract and methodology alignment

**Primary files:** `DATA_CONTRACT.md`, `docs/PENDING-RESOLUTION.md`, `README.md`, `CONTEXT.md` and relevant consumer documentation.

Propose a revised contract (`3.0-draft`, or the next appropriate version) and revised annotation guideline version. Keep it marked draft until approval is documented. Distinguish the platform/source eligibility scope from the responsible-agency routing scope. The current contract restricts source collection to eligible national government bodies and nationwide government corporations; do not silently expand it to LGU source pages.

Keep `agency_id`, `agency`, `agency_abbr`, `source_page` and related fields as **source provenance**. Introduce separately named routing fields or a companion annotation table keyed by stable `comment_id`. Prefer a companion table if it minimizes disruption to the existing contract; choose one authoritative representation and document joins/cardinality. Proposed logical fields:

| Field                       | Meaning                                                                           |
| --------------------------- | --------------------------------------------------------------------------------- |
| `comment_id`                | Stable foreign key to the comment dataset                                         |
| `requested_action`          | Concise action identifiable from the comment and permitted context                |
| `issue_category`            | Controlled concern category; not a substitute for agency identity                 |
| `responsible_agency_id`     | Canonical ID when a primary agency is sufficiently supported                      |
| `candidate_agency_ids`      | Controlled list of plausible alternatives or co-responsible agencies              |
| `routing_status`            | `assigned`, `ambiguous`, `multiple`, `outside_scope`, `unknown`, `not_applicable` |
| `routing_evidence`          | Mandate reference and comment/context rationale                                   |
| `routing_verification`      | Actual annotation or verification method                                          |
| `routing_guideline_version` | Version used for the decision                                                     |

Use a deterministic representation for lists if stored in CSV. If multi-agency comments require action-level records, document a child table keyed by `comment_id` and action ID; do not force a single agency simply to make multiclass classification convenient. Non-actionable rows have `not_applicable` and no agency target. A valid actionable comment can remain unresolved or outside routing scope.

Obtain sign-off on task definitions, allowed context, jurisdiction boundaries, agency taxonomy, handling of multiple requests, evaluation reference labels and any schema/split changes. Implement draft infrastructure and tests while approval is pending; do not represent the draft as the final binding consumer contract.

## 5. Workstream B — Responsible-agency mandate registry

**Existing source registry:** `data/provenance/government_agencies.csv`  
**Proposed new artifact:** `data/provenance/agency_mandates.csv` (or equivalent normalized registry).

Build a separate routing registry using official Philippine government sources, enabling laws, executive orders, citizens' charters or other authoritative mandate documents. Verify each entry rather than inventing URL paths or copying source account categories as legal responsibilities.

Record canonical agency ID, official name, parent body where applicable, issue/action categories, responsibilities, jurisdiction, exclusions/overlaps, authoritative source URL and section, access date, and review status. Support agencies not represented in the collection if permitted by the approved routing scope. Treat local-government jurisdiction as a distinct category or outside-scope outcome unless approved for detailed labeling. Do not invent a specific LGU from an unspecified location.

Illustrative annotation cases (not collected dataset rows):

| Comment                                                     | Source | Actionability | Routing outcome                                       |
| ----------------------------------------------------------- | ------ | ------------- | ----------------------------------------------------- |
| Pakiayos ang sirang national highway.                       | DENR   | 1             | DPWH if national-road responsibility is supported     |
| Dagdagan sana ang 4Ps assistance.                           | DILG   | 1             | DSWD, subject to specific program/mandate             |
| Pakiayos ang tulay dito sa amin.                            | DENR   | 1             | Ambiguous: national versus local jurisdiction unknown |
| Investigate the factory's illegal discharge into the river. | DPWH   | 1             | DENR/EMB candidate; verify the specific mandate       |
| Ang pangit ng serbisyo ninyo.                               | DOH    | 0             | Not applicable                                        |

Each assigned agency needs a traceable mandate and comment-level rationale. An explicit agency mention or source-page identity may help interpret the comment but does not establish responsibility. Route unresolved cases to review rather than manufacture certainty.

## 6. Workstream C — Annotation guideline revision and linguistic basis

**Primary files:** `docs/ANNOTATION_GUIDELINES.md`, `src/annotate/README.md`, proposed `docs/ANNOTATION_CUE_BASIS.md`.

Define and document two separate tasks:

**Task A — actionability:** A comment is positive (`1`) if it expresses an identifiable request, suggestion or proposed action relevant to government/public-service responsibility. A complaint, opinion, reaction, greeting, general wish or information-only question is negative (`0`) unless it also contains a concrete or reasonably inferable requested action. Review genuinely uncertain cases instead of defaulting them to negative. An action may be identifiable even if the responsible agency cannot be determined.

**Task B — agency attribution:** For each positive comment, identify the appropriate agency or record a justified unresolved/multiple/out-of-scope status using the mandate registry. Determine requested action before agency matching. Record whether post context was necessary; do not infer a request from the post alone.

Update the decision tree, examples and tie-breakers for:

- Explicit requests, imperatives without request markers, implicit but identifiable requests, general wishes, complaints with and without remedies.
- Information-only versus service/action questions, negation, sarcasm, quoted speech, third-party requests and mixed-intent comments.
- Cross-agency posting, multiple actions, overlapping jurisdiction, unknown location, missing caption and out-of-scope concerns.
- Filipino, English, code-switched and unsupported regional-language cases under the approved language policy.

Document the cue inventory (e.g. `paki`, `please`, `sana`, `dapat`, `kailangan`, action verbs, objects and indirect request frames) and its actual selection rationale. Cite relevant literature already identified in the paper, such as Negi et al. (2019), Markov and Villemonte de la Clergerie (2019), and Rivera et al. (2019), after checking what each study supports. Do not claim these works validate every exact Filipino cue. Record who reviewed the list, which training/development examples support changes, counterexamples and version history.

Include positive examples without markers and negative examples with markers. Audit inconsistent guideline edge cases (including object-only wishes and negative requests). Freeze the guidelines/cue version before evaluating the held-out data. No keyword alone is a gold label.

## 7. Workstream D — Modular annotation assistance and independent review

**Primary files:** `src/annotate/auto_annotator.py`, `src/annotate/language.py`, relevant `tools/` and `tests/`.

Inspect the current heuristic rules and their precedence. The existing scorer can auto-decide marker + action verb, strong frame + object, and some negative cases. Treat these as suggestions/triage, not independently validated truth. Hardcoded scores are review priorities, not calibrated probabilities. Retain legacy commands where practical; separate cue extraction, preliminary scoring, agency annotation assistance, blind review export, agreement and decision merging into reusable functions/modules where justified. Do not build Member 5's prediction model.

Provide deterministic, documented commands to:

1. Generate preliminary annotation candidates and identify uncertain cases.
2. Export blind human-review batches with stable IDs, comment text, and only approved context. Hide original labels, heuristic matches, proposed agencies, confidence, previous reviewer answers and model predictions.
3. Import independent reviewer decisions without overwriting original judgments; validate IDs, allowed values, completeness and reviewer provenance.
4. Compute pre-adjudication actionability agreement, Cohen's kappa for two reviewers (or an appropriate metric if the design differs), confusion counts and agency-label agreement using a declared denominator/policy. Report unresolved cases and exact sample sizes.
5. Export disagreements for adjudication and merge final decisions with a rationale and separate provenance. Preserve original model-assisted labels and audit trail in v1/sidecar records.

Use at least two independent human reviewers who understand the relevant languages for the approved gold evaluation subset. A third reviewer or approved adjudication procedure resolves disagreements after agreement is measured. Recommend independent human labeling of the full 248-row held-out test set as the minimum strong evaluation improvement, and the entire dataset if feasible. If Member 5 has already used the original test set for tuning, discuss a fresh locked evaluation set with the team rather than call the exposed set untouched. Do not select/relabel test cases based on model errors after viewing predictions.

Review all existing 282 positive labels for agency attribution and examine the 1,375 other labels for missed positives. Prefer full independent human re-annotation; if resources are limited, report exactly which subsets were human-reviewed, model-assisted or unreviewed. Include likely negatives with no cues and positives without markers; do not audit only cue-rich cases. Annotate newly confirmed positives for routing as well. Do not use the old class counts as a target to force results.

**Human gate:** all are `human_verified`. Existing kappa values describe human agreement. A zero-day washout is a methodological limitation;

## 8. Workstream E — Collection audit and limitations

**Primary files:** `docs/COLLECTION_PROTOCOL.md`, `docs/DATA_CARD.md`, `data/provenance/`, `tools/build_data_card.py`, `tools/dataset_report.py` and relevant collection/cleaning code.

Audit before proposing new collection. Recompute dataset counts and check actual capture dates from `collected_at` and the collection log; report timezone, pilot inclusion, post publication date versus capture date, actual sampling strategy and deviations from the proposed window. Inspect source registry eligibility and distinct canonical agency IDs versus source accounts; verify unusual institutions rather than assuming all accounts represent national agencies. Preserve provenance when correcting errors.

Reconcile the known limitations from the historical release:

- DPWH 502, DepEd 268 and DILG 151 comments; together about 55.6% of the primary corpus.
- Ten largest posts account for 824/1,657 (49.7%); only 5/44 accounts met the forty-comment target; 37/44 reportedly fell below the planned eight-post minimum.
- 553 comments reportedly lack post captions; only top-level comments are included.
- Class imbalance, Facebook feed availability/throttling, recent versus invitation sampling, non-probability sampling, and thin YouTube/X coverage.
- Filipino/English/mixed-language coverage and regional-language filter limitations; limitations of source eligibility and absent context.
- Model-assisted label generation and verification, possible circularity with linguistic features, and missing jurisdiction for some actionable comments.
- Public comment availability does not imply population representativeness, verified factual claims, actual government responsiveness or policy feasibility.

Check that counts use the correct denominator and release: primary comments, extension comments, source accounts, distinct agencies and posts are different units. Reconcile discrepancies such as older `dataset_report.json` counts (1,682 versus 1,828 extension), stale human-verification language in `PENDING-RESOLUTION.md`, actual versus proposed dates, and post counts (196 primary posts versus 212 reported in the shared post master/metadata; verify the scope). Treat historical snapshots as historical rather than falsely rewriting their provenance. Regenerate generated reports from source data, not by manually adjusting numbers.

Inspect data outputs, logs and raw/provenance handling for unnecessary identifiers or sensitive content. Keep review exports appropriately redacted and local/private as required; do not commit sensitive review/raw artifacts to the public repository. Document any privacy remediation needed for already-published files and seek owner approval for destructive actions.

Only propose supplementary scraping after the revised labels reveal specific coverage gaps, with a documented sampling plan, target, collection permissions and adviser approval. Do not cherry-pick comments containing the same markers being evaluated or bypass platform controls. Keep Facebook primary and other platforms supplementary unless scope is formally changed.

## 9. Workstream F — Validation, regression tests and reproducibility

**Primary files:** `tools/validate_dataset.py`, `tools/split_dataset.py`, release/package builders, `tests/`.

Preserve applicable existing validation checks and add version-aware checks for:

- Stable unique comment IDs, valid source/post joins, schema and metadata integrity; no accidental changes to the original v1 release.
- Routing foreign keys, status/label consistency, candidate ID validity, evidence requirements, unresolved/multiple handling and annotation completeness.
- Actual human/model review provenance, separate pre-adjudication judgments, and agreement reports reproducible from imported decisions.
- No post or exact-duplicate leakage between train/dev/test; preserve authoritative split membership unless an approved evaluation redesign requires a new split version.
- Explicit model-input allowlist: primary binary text is `comment_text_norm`; no label-derived fields, annotation notes, target agency, verification flags or post-context features in the original primary comparison. Member 5 is responsible for enforcing this in the model implementation. Define routing inputs separately if approved.
- Release counts, checksums, language/agency distributions, missing-context and unknown-routing rates reconcile with the delivered artifacts.

Add focused unit/integration tests for difficult annotation cases, blind exports/imports, invalid agency assignments, missing context, ambiguous and multiple routing outcomes, metadata/report generation and legacy compatibility. Run the existing test runner (inspect `tests/run_all.py` and documented commands), new tests and the versioned dataset validator. Record exact commands, exit status and actual results. If dependencies, private inputs or human annotations prevent a check, report the blocker and never mark the check passed.

## 10. Workstream G — Versioned release and handoff

**Proposed destination:** `data/final/v2/` (adapt to current release conventions). Keep `data/final/` v1 assets reproducible and unchanged.

Deliver an authoritative package containing the revised primary dataset, authoritative split assignments, agency annotations (if separate), mandate registry, source registry, guideline version, metadata, agreement/adjudication summary, generated data card, manifest/checksums and consumer README. Include an extended dataset only if compatible with the revised contract and clearly describe any missing routing/verification coverage; do not imply it was fully relabeled if it was not.

Member 5 handoff must explain the binary label, primary text field, stable join key, routing targets/statuses, exclusions and unresolved cases, allowed model inputs, splits, dataset limitations and evaluation gold subset. Include a tested loading example that handles the existing `split` column without duplicate-column merge errors. Do not re-split or tune on behalf of Member 5.

Member 6 handoff must provide verified dataset counts, capture dates, sampling design, exclusion and cleaning methodology, language/source/target agency distributions, actual annotation methods and agreement, limitations and a clear explanation of source versus responsible agency. Explicitly flag the uploaded paper's wording that says the dataset is manually annotated; the existing v1 evidence supports model-assisted annotation and verification, not a wholly human-labeled corpus. Supply corrected factual wording for the paper owner without editing their conclusions or inventing results.

If approval or human labeling is pending, deliver a **provisional v2 package** and review materials, with explicit coverage/status and blocked final-release gates. Do not mark an unapproved or incomplete package as final.

## 11. Execution rules

- Work incrementally; inventory dependencies before editing. Reuse existing collection, cleaning, annotation, validation and packaging tools instead of parallel duplicate pipelines.
- If using an orchestrator with isolated worktrees, delegate independent tasks only where genuinely supported; keep a single owner for shared schema/annotation changes and integrate only after review and tests. Do not simulate workers or claim unsupported execution.
- Make small, reviewable changes; preserve stable IDs, lineage, raw evidence and the v1 release. Document intentional schema or methodology changes in the contract changelog.
- For each workstream, record files changed, evidence, tests and unresolved dependencies. Continue all independent work when an external decision is blocked; do not stop merely because a later human gate cannot yet be completed.
- Do not silently approve research changes, substitute model-generated labels for human labels, or mark a human task complete based on an AI-generated artifact.

## 12. Definition of done and completion gates

### Technical readiness (agent-actionable)

- [ ] Current repo baseline inspected and documented; original v1 preserved.
- [ ] Draft contract and revised guideline distinguish source and responsible agency; pending decisions recorded.
- [ ] Officially sourced mandate registry and routing annotation schema implemented and validated.
- [ ] Linguistic cue basis and counterexamples documented; automated annotation explicitly treated as assistance.
- [ ] Blind review export/import, independent-decision tracking, agreement and adjudication workflow implemented and tested.
- [ ] Actual collection/eligibility/language/sampling audit and updated data card produced from verified artifacts; stale current-facing documentation reconciled.
- [ ] Existing and new validation/test commands executed; real outcomes recorded.
- [ ] Provisional v2 release and handoff documentation produced with checksums, explicit coverage and any blockers.

### Final research release (external dependencies)

- [ ] Team/adviser approval of revised methodology, scope and contract recorded.
- [ ] Authentic independent human annotations obtained for the approved evaluation set, with pre-adjudication agreement and resolved disagreements documented.
- [ ] Responsible-agency labels reviewed against official mandates; unknown, multiple and outside-scope cases preserved honestly.
- [ ] Approved split/evaluation design locked and dataset counts/coverage regenerated after final decisions.
- [ ] Final v2 validation, manifest and consumer handoff completed; Members 5/6 informed of changes.

Report **technical readiness** and **final research release** separately. A blocked external gate is not completion of the overall goal. It is also not a reason to abandon remaining agent-actionable work. If a reviewer or adviser has not responded, identify the exact decision/artifact they need to supply.

## 13. Required final execution report

Provide a concise but evidence-backed report containing:

1. Baseline and final commit(s), changed files and implemented workstreams.
2. Before/after dataset statistics, including counts by label, language, source agency, responsible agency, routing status and verification method, where actually measured.
3. Tests and validators run, actual pass/fail outcomes and manifest/version identifiers.
4. Human review/approval status and any limitations or unresolved decisions; identify the owner of each blocker.
5. Exact artifacts and instructions for Members 5 and 6.
6. Remaining independent work and next action. Do not claim completion if a required gate is unmet.

## 14. Reference points

- Professor feedback supplied by the team: title, correct agency linkage, basis of actionable words, data collection limitations, labeling criteria, reusable/modular model.
- Uploaded `NLP.docx` (October 2026), especially Scope (p. 4), Actionability and Speech-Act Detection (pp. 6–8), Code-Switching and Linguistic Features (pp. 8–9), and Methodology (pp. 9–10).
- [Repository](https://github.com/edisonmalasan/nlp-data) and its current contract, data card, annotation guidelines, provenance and release package.
- [Negi et al. (2019)](https://aclanthology.org/S19-2151/); [Markov & Villemonte de la Clergerie (2019)](https://aclanthology.org/S19-2211/); [Rivera et al. (2019)](https://aclanthology.org/D19-5108/). These support the proposed methodological foundation; verify each citation and its specific claims before including them in the paper.
