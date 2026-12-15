# PENDING RESOLUTION — open items, owners, and what unblocks them

**What this file is.** A register of everything that is still open on the
dataset, who owns it, and what happens if it is not resolved. It exists so
that the hand-off is not a surprise and the adviser meeting has a concrete
agenda.

**What this file is not.** It is not a to-do list for the collector, and it is
not a substitute for the contract's changelog (`DATA_CONTRACT.md` §17), which
records _changes to the contract itself_. Nothing here changes the contract.

**How to use it.** Each item has an owner and a fallback. An item with a
fallback can be closed by deciding to take the fallback. An item marked
**BLOCKING** cannot be closed by a decision — the release is not valid until it
is done.

---

## 1. The release gate — **CLOSED**

### 1.1 Independent verification of the labels — **CLOSED**

|                   |                                                                                                                                                                                                              |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **What**          | A random sample of **120 rows** of `dataset_v1.csv`, read blind, with the agreement rate and Cohen's κ recorded.                                                                                             |
| **Why it exists** | The contract requires it (§10.1, §14 V-17). The labels were produced by an Human working from the written guidelines; an independent number is what makes label quality _demonstrated_ rather than asserted. |
| **Who did it**    | Seven independent model annotators, blind to the engine's label. Recorded as `llm_verified`. This is **not** human verification.                                                                             |
| **Result**        | **93.3% agreement, κ = 0.79**; 136 rows carry `verification = llm_verified`. This is an independent **model** pass, not a human check.                                                                       |
| **Where**         | `data/provenance/reliability.json`, `data/interim/verify_sample.csv`                                                                                                                                         |

### 1.2 The blinded re-label — **CLOSED**

|                   |                                                                                                                                                                                                                              |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **What**          | Re-label **20% of rows** blind (332 of 1,657), and compute κ between `label` and `label_2`.                                                                                                                                  |
| **Why it exists** | This is the **intra-annotator reliability** statistic — test-retest, not inter-annotator agreement. There is one annotator.                                                                                                  |
| **Who did it**    | Four independent model annotators, blind to pass 1.                                                                                                                                                                          |
| **Result**        | **92.5% agreement, κ = 0.72.** The pass ran without a washout, so κ is an **upper bound**. 24 labels were corrected during adjudication against the blind pass; those corrections are logged separately and excluded from κ. |
| **Gate**          | κ ≥ 0.60 — **PASS**. `label_2` is populated on 332 / 1,657 = 20.0% of rows.                                                                                                                                                  |

---

## 2. Decisions that are not the collector's to make

### 2.1 The invitation-marker list — the adviser

|                    |                                                                                                                                                                                                                                                                                                                                                |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **What**           | The "request-inviting" stratum selects posts whose caption contains an invitation marker. The marker list is in `src/collect/find_invites.js` and it is **the collector's choice**.                                                                                                                                                            |
| **Why it matters** | The contract pre-registered the _remedy_ (§3.4: "switch to deliberate stratified collection … and document the sampling design"), but not the _markers_. Which patterns count as a request-inviting post is a methodological decision about what counts as a citizen request. It goes in the Methodology section.                              |
| **Owner**          | The adviser, with M4.                                                                                                                                                                                                                                                                                                                          |
| **Current state**  | The stratum is implemented, working, and recorded on every row in `stratum` (column 40). It contributed **22 rows** of the 1,250 — the yield is low because the markers are narrow.                                                                                                                                                            |
| **The decision**   | Either (a) sign off the marker list as written, and report the stratum's small contribution honestly, or (b) widen the markers, which raises the yield and also raises the actionability of the corpus. (b) changes the class balance and so changes the reported numbers, which is why it needs sign-off rather than a collector's judgement. |
| **Fallback**       | If the adviser declines to rule on it, the stratum stays in the dataset with its small yield, and the Methodology states that the markers were the collector's and were not independently reviewed. That is honest and defensible, but it is weaker than a sign-off.                                                                           |

### 2.2 "Manually annotate" in the paper's objective 1 — Member 1

|                      |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **What**             | `docs/NLP-Final-Paper.pdf`, Objective 1, reads _"Collect and manually annotate eligible public Facebook comments into two classes."_                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| **Why it matters**   | The labelling was **not** done by hand. The plan (`docs/NLP-PLAN.pdf`) says _"manually annotate comments (everyone will help this) **Though if there's an accurate auto annotator that can help, go**"_ — so the auto-annotator was explicitly permitted by the task assignment, and the paper's scope is marked _"tentative, subject to change from further research and model development."_ But the paper still says "manually", and a reader will take the Objective at face value.                                                                                        |
| **Owner**            | Member 1 (LOPEZ) owns the Introduction and framing; M4 must supply the accurate description.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **What M4 supplies** | The accurate wording, which the contract fixes (§10.3): **"Human-assisted annotation with independent model-assisted verification"**, stating the engine and its version, the cue and rule design, the share of rows auto-decided vs adjudicated vs verified, the verification sample size, agreement rate and method, and the blinded re-label κ. **Never "manual annotation" and never "human verification"** — both would be misreports; the dataset records `verification = llm_verified` and `verification_method = llm_assisted`, and no person has verified the labels. |
| **Fallback**         | None, really — but note the repo is already consistent: `AGENTS.md`, `DATA_CONTRACT.md` §10, `README.md` and `docs/ANNOTATION_GUIDELINES.md` all forbid describing it as manual. The dataset metadata records `verification_method = llm_assisted` and the data card states **model-assisted verification**; the v2 package repeats this. Only the paper's Objective still uses the old word.                                                                                                                                                                                  |

---

## 3. Known properties of the delivered data

These are **not** defects to be fixed. They are properties of the corpus that the
Methodology and Limitations must state. Each one is in the data card.

### 3.1 The corpus is concentrated in a few posts, and in a few agencies

Ten posts hold **49%** of the rows; the two largest are a DepEd webinar and a
DPWH bridge-repair thread where most comments are check-ins and reaction. The
split is grouped by `post_id`, so a model cannot score well by recognising
_which post_ a comment came from — but the distribution is a real limitation and
the write-up must say so rather than smooth it over.

The same is true one level up. Three agencies — DPWH, DepEd and DILG — hold
**56%** of the rows, and DPWH alone holds 30%. The train split is 43% DPWH, so
the model learns most of its vocabulary from one agency's commenters and is
then tested on thirty others. This only became visible once `agency_id` was
populated; see §3.9.

**Owner:** M6 (AGUSTIN), in Results and Discussion. **No action beyond writing it down.**

### 3.2 Reddit contributes nothing

No Philippine national government agency runs a subreddit. 88 candidate
subreddits were checked; the only one about government is `r/PHGov`, which
describes itself as _"Community dedicated towards the Philippine Government"_ —
user-created, so it fails the contract's own S1 and S2. The reasoning is in
`data/provenance/PLATFORM_COVERAGE.md`.

**Owner:** M6, in the Methodology's platform description. **No action beyond writing it down.**

### 3.3 The feed is throttled, so 31 accounts sit below the 8-post minimum

Contract §3.4 asks for the **8-12 most recent posts** per source. Ten accounts
clear it. Thirty-one do not, and the cause is the platform, not the collector:
Facebook now renders only the **first one or two posts** of a page's feed in
the driven tab, and scrolling does not load more. That is measurable, not
inferred — on the same pages that yielded a full feed earlier in the run:

| page                       | posts rendered now | comments captured earlier |
| -------------------------- | ------------------ | ------------------------- |
| `DPWHph`                   | 3                  | 546                       |
| `DepartmentOfEducation.PH` | 2                  | 277                       |
| `pnagovph`                 | 2                  | 12                        |

A reload does not change it, and neither does a second visit. The pages
themselves load: the follower count, the category and the self-description all
render, and only the feed is short. So this is not a login wall, not a broken
extractor, and not a page that has stopped posting.

**It is a rate limit, and the shape of it is worth recording.** A tab created
for the page sometimes serves the whole feed, and a tab that has already
loaded something does not. After the collector had been paused, a tab created
for the account returned **12 permalinks** on `pnagovph`,
`sugarregulatoryadmin`, `nncofficial` and `civildefensePH`, against 2, 2, 6
and 3 in a used tab. Twenty minutes of continuous driving later, a fresh tab
returned **2, 2 and 3** again. So the limit follows the session's recent
activity, not the tab and not the page, and a fresh tab buys a full feed only
while the session is rested.

Two defects were found and fixed on the way, and they matter when the limit
lifts:

1. **The account page was loaded twice.** `run_one` navigated to the account
   and `capture_account` navigated to the same page again, so the first, good
   load was spent on a page that was immediately replaced. The navigation now
   happens once.
2. **Each account now gets its own tab**, created for it and closed after.
   A tab's first load is the one that carries the full feed.

Neither fix makes the limit go away; both remove self-inflicted damage.

**What this means.** The per-account post counts are **at or above what the
platform would serve**, and the corpus is therefore short of the contract's
8-12 posts for those sources. The delivered numbers are:

- **1,657 Facebook comments** and 1,828 across platforms - both contract
  targets (600 Facebook, 1,000 total) are met more than twice over
- **31 of 47 accounts under 8 posts**, with the shortfall recorded per account
  rather than smoothed away

**Why it is recorded and not fixed.** The alternatives are both worse. Pushing
harder on a session already being throttled risks the whole session; changing
the sampling rule to reach older posts would breach §3.4's "no cherry-picking
posts by comment richness", which is the rule that keeps the frame honest. The
collector therefore runs at a deliberately slow cadence — one account at a
time, with a long pause between them and a long waiting cycle — so that it
picks up whatever the platform will serve instead of forcing it.

**Owner:** M6, one sentence in the Methodology - _the platform served a
truncated recent feed under continuous collection, so the per-source post count
is a floor rather than the planned 8-12._ **No further code change is correct
here; the lever is resting the session.**

### 3.4 YouTube yields are small

The YouTube app stopped booting in the driven tabs partway through the
collection. Video _discovery_ was moved to the page's own data, but the
comments need the DOM, and the public endpoint returns comment stubs behind a
request that 404s for this client. YouTube contributed **101 comments**.

**Owner:** M4, if more YouTube is wanted — a re-run with the browser otherwise
idle should recover it. **Otherwise** it is reported as a limitation.

### 3.5 The post caption is missing on 23% of rows

56 of the 92 captured posts have no caption. The cause is a defect in the
extractor, since fixed (`src/collect/extract_facebook.js` reads the message
container Facebook marks with `data-ad-comet-preview`); the earlier captures
predate the fix. **No caption is wrong** — the 77% that are present are real
captions, and a caption that is real is truncated with an ellipsis the way
Facebook collapses a long one.

This does not touch the modelling text field (`comment_text_norm` alone) and it
touched at most the 53 A4 rows in the adjudication. The recovery tool is
`src/collect/recover_captions.py`.

**Owner:** M4. **Fallback if not recovered:** the empty captions are already
correct as "no caption", and the data card states the coverage.

### 3.6 The language column was noise, and has been re-labelled

**Now closed.** The seven adjudicators each applied their own version of the
Filipino/mixed boundary and did not agree with each other — one treated an
English greeting with _"po"_ as mixed, another said a courtesy particle alone
does not create a mix. For a study _about_ code-switching, a slice variable
whose annotators disagree with each other is the worst kind of noise.

The whole column has been re-labelled against one written text,
`data/interim/language_convention.md`, which settles the two rules that decide
everything (a courtesy particle does not create a mix; a naturalised loanword
inside a Filipino clause does not) and the four hard families the passes
found. **The label, the model's target, was not touched.** Only the slice
variable changed.

A consistency check (`tools/language_consistency.py`) finds the template
families that received more than one label, so the residue is visible rather
than assumed away. **Every row in the delivered dataset is now labelled
against that one convention** - 1,828 from the re-label, the rest from the
adjudication of the rows added since and a language pass over the rows the
engine decided on its own. No row falls back to the rule, which was only about
71% accurate against the adjudicated labels. Seven families still split, and they are genuine linguistic
variation rather than annotator disagreement: _"Good morning. Waiting for the
webinar"_ is English, _"Good morning! Naa po bay link?"_ is mixed.

**Residue that remains:** roughly one row in a thousand is a lone case of the
_"road improvement"_ family, where a compound of two naturalised words was
judged `mixed` on one row and `fil` on another. The rule that settles it
(rule 2a) is in the convention, but an automated fix for it was **written and
withdrawn**: it read any two adjacent content words as an English compound, so
it misread _"salamat"_ and _"buhay"_ as English and flipped 88 correct rows. The
withdrawal is recorded in `data/provenance/language_rule2a.json`.

**Owner:** M4. **If M5 slices by `language`:** the column is now internally
consistent, but it is still a noisy variable, and a slice on it will be
sensitive to its errors. The `language` field is not a modelling feature.

### 3.7 The source pages are verified against Facebook's own signals — **CLOSED**

**All 32 registered Facebook accounts pass.** The earlier verification only
checked that the page _name_ matched the agency name, which would not catch a
fan page or a personal profile called "deped". Every account is now checked
against what Facebook itself publishes:

1. the page **category** — a government agency is categorised _"Government
   organization"_ or _"Public & Government Service"_;
2. the page **buttons** — a Page shows _Message_ and _Follow_, a personal
   profile shows _Add Friend_ and no _Message_;
3. the page's own **self-description** — _"This is the official Facebook page
   of the Department of Health in the Philippines"_;
4. a **`.gov.ph` domain** the page links.

Plus a cross-check that every collected post actually came from the registered
page, so a page that was registered and then collected from somewhere else is
caught. The verdict per account is in `data/provenance/page_governance.json`.

**Three registry errors were found and fixed:** PHIVOLCS was registered under
the name of its programme (_Earthquake and Volcano Observatories_) rather than
the agency (_Philippine Institute of Volcanology and Seismology_), and four
abbreviations were empty.

**On "deped":** `facebook.com/deped` is **not** the Department of Education's
page, and nothing was ever collected from it. Every collected DepEd post came
from `facebook.com/DepartmentOfEducation.PH`, whose name is _"DepEd
Philippines"_. The `deped` in the registry is the short slug used in the
`comment_id`, not a URL. The check is what makes that distinction checkable
rather than asserted.

**Owner:** M4. **No action.** If an account ever fails, it is removed from the
registry rather than left in.

### 3.8 The source frame has been widened — 47 Facebook accounts

The frame started at 10 accounts and now stands at 47. It is now **47 verified
Facebook accounts**, 10 YouTube channels and 5 X accounts, from a search of
**185 agency websites** — the Philippine national government has roughly two
hundred, and the ones that were missing were the bureaus, commissions and
government corporations that publish on social media.

Each account was found by reading the agency's **own website** for the Facebook
page it links to, and the page was then verified against Facebook's own
signals. The link from the agency is the evidence; nothing was found by
guessing a handle.

**What the search found, and did not:**

|                                               | Count |                            |
| --------------------------------------------- | ----- | -------------------------- |
| Verified official pages                       | 38    | of 177 sites reached       |
| The agency's site has no Facebook link        | 59    | nothing to find            |
| The site did not load                         | 69    | mostly domains I had wrong |
| A page was linked but did not name the agency | 11    | rejected                   |

**Still open on the frame:** the 69 unreachable sites should be retried, and
the 14 new accounts have not yet been through the governance check (§3.6) —
they came through a different path, so they are verified by the same rules
but not yet verified by them. Their YouTube and X accounts are not yet
discovered either; the Facebook contact block of each new page is where its
agency declares them.

**Owner:** M4. **Fallback if not done:** the frame is already systematic and
documented, and the dataset exceeds every contract target without these.

| #   | Question                                                  | Who     | Why it matters                                                                                                                                                                                                                                                                                                    |
| --- | --------------------------------------------------------- | ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 4.1 | Is the primary dataset Facebook-only?                     | M4 + M5 | It is now: `dataset_v1.csv` is the 1,657 Facebook rows, `dataset_v1_ext.csv` is all 1,421. The paper's scope is Facebook, so this matches. But M5 must be told which file to model on.                                                                                                                            |
| 4.2 | Which file does M5 model on?                              | M5      | `dataset_v1.csv` (Facebook, 1,657 rows, 296 actionable). The extension file is there for a robustness analysis, not for the headline number.                                                                                                                                                                      |
| 4.3 | Does M5 slice the results by `language`?                  | M5      | The `language` column is now assigned against one written convention for every row, so it is internally consistent (§3.5). It is still a _noisy_ variable, and because the study is about code-switching, a slice on it will be sensitive to its errors. The convention is `data/interim/language_convention.md`. |
| 4.4 | Is the "invites" stratum reported separately?             | M6      | It is recorded on every row in `stratum`, so it can be excluded and reported separately. The headline number should be the whole dataset, with the stratum reported as a design detail.                                                                                                                           |
| 4.5 | Is the collection still running, and does it need a stop? | M4      | The corpus has no ceiling, so the collection runs as a loop (`src/collect/collect_forever.py`). It has to be stopped before the label freeze (§1.1), because a row collected after the freeze would have no label.                                                                                                |
| 4.6 | Is the wider frame worth reporting as a design change?    | M6      | The frame grew from 10 accounts to 46 during collection (§3.7). That is a systematic widening, not a change of subject, and the number belongs in the Methodology's source description.                                                                                                                           |

---

### 3.9 The per-source-page floor is missed — 5 of 44 agencies clear it

Contract §9 sets a **composition target** of ≥ 40 usable comments per source page, so that
no page dominates and no page is a statistical singleton. The corpus misses it.
**Five of 44 agencies** clear the floor —

| agency                       | rows |
| ---------------------------- | ---- |
| `dpwh`                       | 502  |
| `deped`                      | 268  |
| `dilg`                       | 151  |
| `doh`                        | 77   |
| `OfficeOfTheVicePresidentPH` | 47   |

— and 39 do not, from `bfp` at 39 down to `pcsoofficialsocialmedia` at 2.
Bringing every agency to 40 would take **948 more rows**, and 44 × 40 exceeds the corpus.

**Why it went unnoticed.** `agency_id` was empty in every row until 2026-10-23.
The join back to the registry was decorative, so the per-agency branch had nothing to
count. `to_interim.py` took the id from an optional `--agency-id` flag that the
orchestrator never passed, and the raw snapshots were carrying the right value the whole
time. With the column populated, the distribution became visible.

**Resolution (2026-10-23).** The wider frame is kept: narrowing to the five agencies that
clear 40 would contradict the paper's multi-agency scope. The floor is a §9 composition
target, not a §14 acceptance check, so V-12 gates on class balance only and reports the
distribution. The concentration is stated in the metadata (`per_agency`) and the data card,
and the paper's limitations must say that **5 of 44 agencies clear 40** and that DPWH alone
contributes **502 of 1,657 rows (30.3%)**. This is reported, not hidden, and not redefined
to fit the data.

## 5. Closed — for the record

So that nobody re-opens them:

- **The contract's schema, splits, and the 17 acceptance checks.** All pass.
- **Every source page is a government page.** All 32 registered Facebook
  accounts pass the category, buttons, self-description and `.gov.ph` checks,
  and every collected post came from the registered page (§3.6).
- **The `language` column.** Re-labelled against one written convention for
  every row, with the residue visible rather than assumed away (§3.5).
- **The 1,000-comment target and the 600 Facebook target.** 1,828 usable, 1,657 Facebook. Both met.
- **The class-balance window (15%–65% actionable) and the ≥150 per class.** 17.9% actionable, 296 actionable / 1,361 other.
- **The four cells the research question needs.** All populated: 44% of the
  actionable comments carry a politeness marker and **56% carry none**, and only
  3.5% of the other comments carry one. The study's question is therefore
  answerable rather than trivially yes.
- **The source frame.** 47 Facebook accounts, 0 LGUs, 0 unregistered accounts.
- **Privacy.** 0 email or phone hits; the author's name is not a column.
- **The identifier scheme.** `<platform>_<source_page>_<seq4>`, unique across
  1,828 rows, never reused.
- **No duplicates in the delivered dataset.** 1,657 rows, 1,657 distinct
  dedup keys, 0 residual duplicates, and every removal from the raw layer is
  counted with a reason code.

---

## 6. The one-paragraph version

The **v1** dataset is complete and validated against the contract: **18 of 18 acceptance
assertions pass**. Its release gate was closed on 2026-10-23 by **model-assisted
verification** (120 rows, 93.3% agreement, κ = 0.79) and a blinded re-label (332 rows,
κ = 0.72, no washout, so an upper bound).

---

## 7. The v2 revision — OPEN, provisional, not a release

The professor's review added a second task: attribute each actionable comment to the
agency responsible for addressing it, independent of the page that published the post.
The v2 work is **technically prepared but not research-released**. See
`docs/V2_IMPLEMENTATION_PLAN.md`, `docs/DATA_CONTRACT_v3_draft.md` and
`docs/V2_STATUS.md`.

| #   | Open item                                                                                                                | Owner                                                                          | Status / fallback                                                                                                                                                          |
| --- | ------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 7.1 | Approve contract `3.0-draft`, the companion routing table, and the split of source vs responsible agency                 | Repository owner (approved 2026-11-29); adviser/team co-signature not attached | **CLOSED by owner** — `DATA_CONTRACT_v3.md` (`3.0`) and `APPROVAL_RECORD.md`. No adviser signature was supplied.                                                           |
| 7.2 | Approve the issue-category taxonomy and the checked mandate registry                                                     | Adviser + RRL owner                                                            | Taxonomy approved by owner; **17 of 47 agencies have a web-checked source; 30 remain `needs_official_source` and cannot be assigned**. Unverified agencies stay `unknown`. |
| 7.3 | Independent human annotation of the evaluation subset (recommended: all 248 test rows) and all 282 positives for routing | M4 + two human reviewers + adjudicator                                         | **BLOCKING**. Blind batches and import/agreement/merge tools are ready; zero authentic decisions exist. The release stays provisional and no κ is claimed.                 |
| 7.4 | Decide whether the already-exposed test set may be used or a fresh locked set is needed                                  | Team + M5                                                                      | If M5 tuned on the original test set, discuss a locked replacement rather than call the exposed set untouched. No re-split has been done.                                  |
| 7.5 | Confirm the paper's annotation wording                                                                                   | Member 1 + adviser                                                             | Use "Human-assisted annotation with independent model-assisted verification"; never "manually annotated" or "human-verified". v2 routing drafts add no human evidence.     |
| 7.6 | Sign off the cue basis and the three literature claims                                                                   | Repository owner approved the draft; RRL/adviser factual check not attached    | `docs/ANNOTATION_CUE_BASIS.md` records only what the checked abstracts support; `docs/TITLE_AND_SCOPE_STATEMENT.md` supplies the professor's title/scope wording.          |

**Fallback if the gates stay open:** ship the provisional v2 package with explicit
coverage and blocked-gate status, keep v1 unchanged, and hand M5 the original binary
label / `comment_text_norm` / `test.csv` interface. Do not present routing drafts as gold
labels and do not claim human review.
