# Annotation guidelines v1.1 (source vs responsible agency)

**Status:** `v1.1`, promoted from `v1.1-draft` on 2026-11-29 by the repository owner's
explicit approval; recorded in `docs/APPROVAL_RECORD.md`. An adviser/team co-signature is
not separately attached. The binding guidelines for the released v1 dataset remain
`docs/ANNOTATION_GUIDELINES.md` (`v1.0`). Nothing here changes a v1 label, split or
comment_id, and no human annotation is claimed by this approval.

**Why a new version.** The professor's review separated two questions that v1 conflated:
_(a)_ is the comment an actionable suggestion/request, and _(b)_ which agency should
address it. A comment can be clearly actionable while its responsible agency is unknown,
ambiguous, multiple, or outside the national-agency routing scope. Task B must therefore
never be allowed to override Task A.

---

## 1. Two tasks, two outputs

|                    | Task A — actionability                                                                              | Task B — agency attribution                                                             |
| ------------------ | --------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Question           | Does the comment identify a concrete action a government/public-service body could take?            | Which agency is responsible, _given_ that an action was identified?                     |
| Target             | `label` ∈ {0, 1} (`1` = actionable)                                                                 | `routing_status` + `responsible_agency_id` / candidates                                 |
| Applies to         | Every comment                                                                                       | Only `label = 1` rows                                                                   |
| May be unresolved? | No — every row needs a decision, but genuinely uncertain rows go to adjudication, not a default `0` | Yes — `unknown`, `ambiguous`, `multiple`, `outside_scope` are valid final answers       |
| Evidence           | Comment text; post caption as context                                                               | Comment's requested action + a checked mandate in `data/provenance/agency_mandates.csv` |

**Hard rule:** an action can be identifiable even when no agency can be determined. Never
downgrade `label = 1` to `0` because routing is unresolved.

**Hard rule:** politeness markers (`please`, `dapat`, `sana`, `paki-`) are _evidence_, never
the definition. A marker only counts with an action verb, a strong request frame, or an
action object. `maayos ang` ("the road is fixed") is a state, not an action.

---

## 2. Allowed context and what it may be used for

- The annotator sees: `comment_text` (verbatim), `post_text` (post caption), `post_date`,
  and `language`. Reviews are blind — no label, no heuristic cue, no confidence, no
  proposed agency, no source page, no previous reviewer answer.
- Post context may **disambiguate** an action ("please fix it" on a bridge post) and an
  issue category. It may **not** create a request that the comment does not contain.
  A comment that is only a reaction on a request-inviting post stays `0`.
- The corpus is top-level comments only; there is no parent comment.
- `comment_text_norm` is the only modeling field. `post_text` / `context_text_norm` are
  annotation aids and a separately labelled robustness analysis, not features of the
  primary comparison.

---

## 3. Task A decision tree (ordered)

1. **Explicit request or imperative** — "Pakiayos ang tulay", "Please provide the link",
   "Ilabas nyo resibo". → `1` when an action is identifiable.
2. **Strong frame + action object** — "Kailangan ng sapat na pondo para sa mga guro",
   "Dapat may follow-up inspection". → `1`. The frame carries the request; the object makes
   it concrete.
3. **Action verb without a marker** — "Ayusin yan bago mag-election", "Lagyan ng CCTV".
   → `1`. Absence of `please` is not evidence against actionability.
4. **Request marker + object only** — "Sana maayos ang kalsada". → **adjudicate**, never
   auto-decide. This is the single most disputed class in v1 (v1 guidelines §5.3 #35 vs
   #36). Decide from whether a concrete action is identifiable, not from `sana`.
5. **Information-only question** — "Magkano ang enrollment fee?", "When is the webinar?"
   → `0`, unless it also asks the agency to _do_ something ("pahingi po ng link" is a
   service request → `1`).
6. **Complaint / opinion / reaction with no remedy** — "Ang pangit ng kalsada", "Grabe ang
   traffic", "Salamat po", "Same here". → `0`.
7. **Complaint with a proposed remedy** — "Sira ang daan, dapat ayusin nila". → `1`.
8. **Negation, sarcasm, quoted speech, third-party request** — read the whole comment.
   "Hindi po ako nagbibingi, share lang" → `0`. "Sabi niya ayusin daw" reported speech is
   `0` unless the commenter adopts the request ("Oo, ayusin nga nila"). A third-party
   request ("Pakiabot sa may-ari ng jeep") is `1` if it asks a public body to act.
9. **Mixed intent** — label `1` if any concrete action is requested; record the competing
   reading in `adjudication_note`.
10. **Genuinely uncertain** → adjudication. Do **not** default to `0` to avoid work.

**Missing caption.** 553 primary rows have no `post_text` because the caption extractor
was corrected after those captures. Do not invent context or infer a request from a post
that is not shown. Label from the comment alone where it is self-contained; if the
comment is demonstrably context-dependent ("fix it too", "same here"), record the
uncertainty in `adjudication_note` and route it to adjudication. Routing may then be
`unknown` or `ambiguous`, never a guessed agency.

**Language policy.** `language` is a noisy slice variable, not a label and not a feature.
Under the written convention in `data/interim/language_convention.md`, a courtesy particle
(`po`) alone does not create a mix and a naturalised loanword inside a Filipino clause
does not either. Unsupported regional languages are excluded at cleaning (`X_LANG`); a
couple of Cebuano / Boholano rows in Latin script remain, labelled on the same criteria
and counted, not quietly filtered. Read Filipino, English and code-switched comments by
the same action criteria — no language gets a looser or stricter definition.

---

## 4. Task B decision tree (ordered)

1. If `label = 0` → `routing_status = not_applicable`, no agency target.
2. Identify the **requested action** first (`requested_action`), then the **issue
   category** (`issue_category`) from the controlled list in `routing.py`. A category is
   a concern label, not an agency identity.
3. Find mandate rows for that category in `agency_mandates.csv`. Only rows with
   `review_status = web_verified` **and** a non-empty `source_url` may support an
   assignment. Read `jurisdiction` and `exclusions_overlaps`, not just the agency name.
4. Decide the status:
   - **assigned** — exactly one verified mandate matches the action _and_ there is no
     competing candidate and no unresolved jurisdiction signal. Record the mandate id and
     section in `routing_evidence`.
   - **multiple** — two or more verified mandates match (e.g. a river discharge request
     touching both DENR/EMB and DPWH). List all in `candidate_agency_ids`; do not pick one
     for convenience.
   - **ambiguous** — national and local jurisdiction signals both present, or the
     locality/scope is unknown.
   - **outside_scope** — the matter is LGU/local service delivery, private conduct, or a
     concern outside the approved national-agency routing scope. Do not invent an LGU from
     an unspecified place.
   - **unknown** — no checked mandate supports an assignment, or the category is not in
     the registry. This is a valid final answer, not a failure to label.
5. An explicit agency mention or a `source_page` is **context only**. It can help read the
   comment; it never establishes responsibility. Do not assign every road or bridge
   request to DPWH — local roads are LGU matters under RA 7160.
6. Record whether post context was needed (`context_used`) and a one-line rationale.

### Worked cases (illustrative, not dataset rows)

| Comment                                                     | Source page | Actionability | Routing outcome                                                         |
| ----------------------------------------------------------- | ----------- | ------------- | ----------------------------------------------------------------------- |
| Pakiayos ang sirang national highway.                       | DENR        | 1             | DPWH if the national-road signal is supported; cite EO 124              |
| Dagdagan sana ang 4Ps assistance.                           | DILG        | 1             | DSWD, RA 11310 §14 (lead agency)                                        |
| Pakiayos ang tulay dito sa amin.                            | DENR        | 1             | Ambiguous: national vs local jurisdiction unknown                       |
| Investigate the factory's illegal discharge into the river. | DPWH        | 1             | Candidate DENR/EMB — specific mandate must be checked before assignment |
| Ang pangit ng serbisyo ninyo.                               | DOH         | 0             | Not applicable                                                          |
| Sana maayos ang kalsada.                                    | DOH         | adjudicate    | If `1`, unknown/ambiguous unless national-road evidence exists          |

---

## 5. Cue inventory — evidence, not rules

The cue inventory and its limitations are documented in `docs/ANNOTATION_CUE_BASIS.md`.
The v1 engine's cue lists are reused as triage signals. Hardcoded confidences are review
priorities, not calibrated probabilities. No keyword alone is a gold label. The disputed
`request_marker + object_only` class keeps its 0.60 score and always routes to adjudication.

---

## 6. Review workflow and provenance

1. `python src/annotate/routing.py` writes a deterministic draft sidecar.
2. `python src/annotate/review_workflow.py export` writes blind batches with stable
   `review_id`s. The id→comment map is admin-only and is not in the blind file.
3. Two independent reviewers who understand Filipino, English and code-switching label
   the approved evaluation subset. Recommended minimum: the full 248-row held-out test set
   for actionability, all 282 positives for routing, and the 300-row negative audit.
4. `review_workflow.py import` validates and appends decisions; it never edits v1 or the
   draft. `agreement` reports Cohen's κ, confusion counts and exact denominators.
   `merge` produces a new sidecar; unresolved disagreements stay `needs_adjudication`.
5. A third reviewer or an approved adjudication procedure resolves disagreements _after_
   agreement is measured.

**Human gate:** agents may prepare batches, import authentic decisions and generate
reports. They must not impersonate reviewers, fabricate adjudication, convert
`human_verified` to `human_verified`, or claim an adviser approval that has not been given.
If real human decisions are unavailable, the release is **provisional** and the gate is
reported as blocked.

---

## 7. Version history

| Version      | Date       | Change                                                                                                                                                                                                      |
| ------------ | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `v1.0`       | 2026-10-23 | Binding v1 guidelines: single actionability task, example bank, adjudication rules.                                                                                                                         |
| `v1.1-draft` | 2026-11-27 | Split into Task A (actionability, unchanged semantics) and Task B (responsible agency); added mandate-based routing, status vocabulary, blind-review workflow and human gate. Pending adviser/RRL sign-off. |
| `v1.1`       | 2026-11-29 | Repository owner (M4)                                                                                                                                                                                       | Promoted the draft to approved `v1.1` on the owner's explicit instruction. Human-review gate is a separate requirement and remains open; no annotation or κ is fabricated by this promotion. |
