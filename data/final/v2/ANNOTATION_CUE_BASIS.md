# Basis for the annotation cues — DRAFT

**Status:** `cue-basis-v1.1-draft`, 2026-11-27. Reviewed so far by M4 only as a pipeline
draft. The RRL owner must confirm the academic justification and the adviser must sign
off before this is presented as the study's final cue design. This document does **not**
retroactively validate the v1 labels.

## 1. What a cue is, and what it is not

A cue is a surface signal that raises the _priority_ of a row for adjudication. It is not
a definition and it is not a gold label. The label is decided by the action identifiable
in the comment, under `docs/ANNOTATION_GUIDELINES_v1.1_draft.md`.

Two hard constraints carried over from v1:

1. `please`, `dapat`, `sana`, `paki-` are **evidence only**. The research question is
   whether adding them as _features_ helps a TF-IDF baseline. If labels were marker-based,
   the answer would be trivially yes and the study would measure nothing.
2. A marker counts only alongside an action verb, a strong request frame, or an action
   object. `maayos ang` was removed from `ACTION_VERBS` because "the road is fixed" is a
   state, not an action.

## 2. Cue inventory actually used by the engine

Cue lists live in `src/annotate/auto_annotator.py` (`src/annotate/language.py` handles the
separate language slice). They are recall-oriented: a false firing costs one adjudication;
a cue that never fires silently misses a request.

| Cue family            | Examples in the engine                                                                                   | Role                               | Counterexample that must not be auto-decided                                      |
| --------------------- | -------------------------------------------------------------------------------------------------------- | ---------------------------------- | --------------------------------------------------------------------------------- |
| Request markers       | `please`, `pls`, `kindly`, `paki-`, `pakiusap`, `sana`, `dapat`, `kailangan`, `i suggest`, `we request`  | Evidence only                      | "Please vote in the election" — marker, no government action for the agency → `0` |
| Action verbs          | `ayusin`, `linisin`, `palitan`, `ibigay`, `dagdagan`, `fix`, `repair`, `provide`, `release`, `implement` | Identifies an action               | "Naayos na ang kalsada" — state/result, not a request → `0`                       |
| Strong request frames | `dapat`, `kailangan`, `need to`, `should`, `humingi`, `ipagbigay`                                        | Can carry a request with an object | "Dapat lang na mag-aral" — general norm, no public-service action → `0`           |
| Action objects        | `kalsada`, `tulay`, `basura`, `eskwela`, `guro`, `hospital`, `4ps`, `permit`, `road`, `vaccine`          | Makes a request concrete           | A bare object list with no request ("kalsada, tulay") → adjudicate                |
| Complaint markers     | `pangit`, `sira`, `baha`, `grabe`, `worst`, `bad service`                                                | Signals possible `0`               | "Sira ang daan, pakiayos" — complaint **with** remedy → `1`                       |
| Gratitude / reaction  | `salamat`, `thanks`, `haha`, `kudos`                                                                     | Signals pure reaction              | "Salamat, sana tuloy-tuloy ang pag-aayos" — gratitude **plus** request → `1`      |
| Information question  | `magkano`, `kailan`, `saan`, `how much`, `when`, `is there`                                              | Signals `0`                        | "Magkano ang bayad, pwede ba kayong magbigay ng breakdown?" → service request     |
| Refusal               | `not a complaint`, `just sharing`, `informational lang`                                                  | Strong `0` frame                   | "Not a complaint, pero dapat ayusin nila" → adopts a request                      |
| Negation              | `hindi ... kailangan/ayusin/please` (proximity window)                                                   | Kills a nearby request             | "Hindi ko kailangan ng tulong" → `0`                                              |

The engine's scoring order and confidences are documented in `DATA_CONTRACT.md` §10.7.
Confidences are triage priorities. The disputed `request_marker + object_only` class
(e.g. _"Sana maayos ang kalsada"_) scores 0.60 and always goes to adjudication.

## 3. Why these cue families — literature, checked

The three references named in the task assignment were fetched from the ACL Anthology on
2026-11-27. Their actual titles and abstracts support the following, and **no more**:

- **Negi, Daudert & Buitelaar (2019)**, _"SemEval-2019 Task 9: Suggestion Mining from
  Online Reviews and Forums"_ (S19-2151). Establishes suggestion mining as a shared,
  benchmarked task with labelled data in feedback-forum and hotel-review domains. It
  supports treating "suggestion/request" as a distinct label from sentiment and evaluating
  on a held-out set. It does **not** validate any Filipino cue, this study's label
  definitions, or a code-switched corpus.

- **Markov & Villemonte de la Clergerie (2019)**, _"INRIA at SemEval-2019 Task 9:
  Suggestion Mining Using SVM with Handcrafted Features"_ (S19-2211). Reports an SVM with
  handcrafted features including function words, sentiment features, digits and **verbs**;
  best F1 51.18% (single domain) and 73.30% (cross domain). It supports the general choice
  to include verb and lexical cues in a suggestion detector. It does **not** establish that
  `sana`, `dapat` or `paki-` are predictive in Filipino, and it does not endorse this
  study's model or threshold.

- **Rivera et al. (2019)**, _"Annotation Process for the Dialog Act Classification of a
  Taglish E-commerce Q&A Corpus"_ (D19-5108). A corpus of 7,265 Lazada Philippines posts,
  annotated **manually by three human annotators** with a 28-tag dialog-act scheme; 34% of
  posts had multiple intent tags. It supports (i) the feasibility of Taglish/Code-switched
  annotation, (ii) using more than one independent reviewer and measuring agreement, and
  (iii) allowing multi-intent comments rather than forcing a single reading. It is
  e-commerce dialog acts, **not** government suggestions, and its inter-annotator process
  is exactly what this revision cannot yet claim.

**What is not claimed.** No source cited here validates the exact Filipino marker list.
The marker list is a collector/annotator draft from the collected examples and the v1
adjudication notes (`data/provenance/adjudication_log.csv`); it needs RRL and adviser
review. The v1 reliability figures are _intra_-annotator (test-retest) with a zero-day
washout — an upper bound — not inter-annotator agreement and human verification.

## 4. Examples that anchor the criteria

**Actionable with no marker**

- "Lagyan ng cctv ang labas at loob ng classroom." → `1` (verb + object).
- "Aircon ang need hindi sando." → `1` (object + implicit action, context-supported).

**Not actionable despite a marker**

- "Salamat po, sana tuloy-tuloy ang trabaho." on a road-finishing post — v1 adjudication
  treated many of these as `0` where no _new_ action is requested; the ones that ask for a
  specific follow-up inspection are `1`. This boundary is why object-only wishes are
  adjudicated.

**Disputed / unresolved**

- "Sana maayos ang kalsada." → adjudicate Task A; if `1`, routing is `unknown` or
  `ambiguous` unless a national-road signal is present.
- "Pakiayos ang tulay dito sa amin." → `1`, routing `ambiguous` (national vs LGU).

## 5. Development examples supporting the inventory

`tools/cue_examples.py` samples the **train and dev splits only** (never the held-out
test set) for each cue family, plus positives without a marker and negatives with one.
The generated report is `data/final/v2/reports/cue_examples.md` (JSON summary alongside).
In this revision no cue was changed on the basis of that sample — it documents where the
existing cues fired in development data. The `refusal` family has no train/dev example,
which is recorded as zero rather than filled with a test-set case.

## 6. Version history and ownership

| Version              | Date          | Who changed it | What                                                                                                                                      |
| -------------------- | ------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| cue-list v1.0        | 2026-10-20…23 | M4             | Cue families in `auto_annotator.py`; `maayos ang` removed as a state verb; disputed class pinned to adjudication.                         |
| cue-basis v1.1-draft | 2026-11-27    | M4             | Documented selection rationale, counterexamples and checked literature; separated actionability cues from mandate-based routing evidence. |

**Open:** RRL owner to verify that the three citations are used only for the claims above;
adviser to sign off the marker list and the issue-category taxonomy. Until then this is a
provisional basis, not a validated instrument.
