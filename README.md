# Data Collection, Scraping, and Annotation

**Detecting Actionable Suggestions in Filipino-English Code-Switched Government Social Media Comments**

Saint Louis University · School of Accountancy, Management, Computing and Information Studies
AY 2026–2027 · CSE 30-9712 Special Topics 1

---

## Scope of this repository

This repo covers **one stage only**: the acquisition, cleaning, and annotation of the dataset.

| In scope                                                     | Out of scope                             |
| ------------------------------------------------------------ | ---------------------------------------- |
| Selecting eligible government social media accounts          | Related literature / research framing    |
| Collecting comments through official APIs and manual capture | Model training and hyperparameter tuning |
| Cleaning — dedup, spam removal, PII scrubbing                | Feature engineering and evaluation       |
| Annotation — labeling, agreement, adjudication               | Writing the results and conclusion       |
| Split generation and dataset validation                      | —                                        |

Everything a downstream consumer needs is delivered through **`data/processed/`**, governed by
the schema in [`DATA_CONTRACT.md`](DATA_CONTRACT.md).

**Working path:** [`docs/STAGES.md`](docs/STAGES.md) — the six stages with checkboxes, exit
criteria for each, and the open decisions still blocking you.

**Orientation:** [`CONTEXT.md`](CONTEXT.md) maps every file, the 34-column schema, and every
threshold in one place. [`AGENTS.md`](AGENTS.md) holds the operating rules any agent or new
teammate must follow here.

---

## Why this data exists

Social media is where Filipino citizens send feedback to government agencies. Prior work on
these comments has mostly measured **sentiment** — positive, negative, neutral. Sentiment does
not tell you **what the citizen wants the government to do**:

> _"Ang pangit ng kalsada namin"_ — a complaint.
> _"Please repair the damaged road in our barangay"_ — a specific request.

This dataset separates **actionable suggestions and requests** from **other comments** in
Filipino, English, and code-switched public comments on selected Philippine national
government agencies' social media accounts.

### Label taxonomy

| Label                | Meaning                                                                                                           |
| -------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `1` — **actionable** | The comment proposes an identifiable action, or asks for a specific action or response.                           |
| `0` — **other**      | Everything else. Includes complaints without a proposed action and general wishes without an identifiable action. |

The full task definition, inclusion criteria, and annotation rules live in
[`docs/ANNOTATION_GUIDELINES.md`](docs/ANNOTATION_GUIDELINES.md).

---

## Repository layout

```
nlp-data/
├── README.md                    ← you are here
├── CONTEXT.md                   ← repo mapper: stages, files, schema, thresholds
├── AGENTS.md                    ← operating rules for an AI agent working here
├── DATA_CONTRACT.md             ← the dataset schema and rules (read first)
├── requirements.txt
├── .gitignore
├── docs/
│   ├── NLP-PLAN.pdf             ← source: task assignment and proposed research
│   ├── NLP-Final-Paper.pdf      ← source: scope, objectives, label definitions
│   ├── ANNOTATION_GUIDELINES.md ← labeling rules, decision tree, example bank
│   ├── STAGES.md               ← the step-by-step path through this scope
│   ├── COLLECTION_PROTOCOL.md   ← the collection procedure + snapshot format
│   └── DATA_CARD.md             ← (pending) dataset card for the write-up
├── data/
│   ├── README.md                ← layer rules, label encoding, join instructions
│   ├── raw/                     ← immutable payloads            [not committed]
│   ├── interim/                 ← pre-cleaning verbatim text    [not committed]
│   ├── processed/               ← the delivered dataset         [committed]
│   │   ├── dataset_v1.csv           ← primary: Facebook only
│   │   ├── dataset_v1_ext.csv       ← extended: all platforms
│   │   ├── posts_v1.csv             ← post context master
│   │   ├── dataset_v1.metadata.json ← counts, provenance, versions, κ
│   │   └── splits/{train,dev,test}.csv
│   └── provenance/              ← source accounts + collection log [committed]
│       ├── government_agencies.csv
│       └── collection_log.csv
├── src/
│   ├── collect/                 ← orca_browser.py, extract_facebook.js, to_interim.py
│   ├── clean/                   ← normalize, dedup, spam, PII, pipeline
│   └── annotate/                ← labeling tool setup, agreement computation
└── tools/
    ├── split_dataset.py         ← 70/15/15, grouped by post_id
    ├── validate_dataset.py      ← acceptance test (V-01…V-17)
    └── build_release.py        ← assembles data/final/ + zip
tests/
    └── run_all.py               ← the test suite
```

---

## Setup

```bash
git clone https://github.com/edisonmalasan/nlp-data.git
cd nlp-data

python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium      # only needed for the Facebook headless scraper
python tests/run_all.py                         # run the test suite
```

**No credentials, keys, tokens, or `.env` file are needed.** There is nothing to configure
before scraping — the collectors read publicly visible pages and nothing else.

| Dependency                | Used for                                                            |
| ------------------------- | ------------------------------------------------------------------- |
| `requests`                | fetching page HTML and the keyless JSON endpoints                   |
| `beautifulsoup4` + `lxml` | parsing comment nodes out of the HTML                               |
| `playwright`              | the headless browser for Facebook's client-rendered comment threads |
| `pandas` / `numpy`        | the cleaning and annotation tables                                  |
| `scikit-learn`            | agreement statistics and later modeling                             |

**Before any collection begins**, the source list and the collection method must be approved
by the instructor. Record the approval in `docs/COLLECTION_PROTOCOL.md` and log every run in
`data/provenance/collection_log.csv`.

---

## Pipeline

```
        ┌──────────────┐
        │  1. COLLECT  │  read the public HTML/DOM (no keys, no tokens) + manual fallback
        │              │  → data/raw/<platform>/<page>/<run_id>.json   (immutable)
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │   2. CLEAN   │  normalize → dedup (exact + near) → spam filter → PII scrub
        │              │  → data/interim/ → data/processed/  (exclusion ledger logged)
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │  3. ANNOTATE │  guidelines v1.0 → gold set (120, κ≥0.60) → 100% pass
        │              │  → 20% blinded re-label → resolve → labels frozen
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │   4. SPLIT   │  stratified by label, grouped by post_id, seed 42
        │              │  → data/processed/splits/{train,dev,test}.csv
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │  5. VALIDATE │  tools/validate_dataset.py — 17 checks must pass (V-01…V-17)
        │              │  → dataset_v1.metadata.json → hand-off
        └──────────────┘
```

### 1. Collect

Comments are read from the **rendered DOM** of each post page, in **your own signed-in
Chrome**, driven by a computer-use agent. **No API keys, access tokens, OAuth apps, or
account credentials are required** — there is nothing to sign up for and no `.env` file in
this project.

| Platform            | How the comments are read                                                    | Role                                                                |
| ------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| **Facebook**        | Rendered DOM of the public post permalink, scrolled to the end of the thread | **Primary** — matches the study's framing                           |
| **YouTube**         | Rendered DOM of the watch page, including the comment continuation           | Secondary — the weather channel has the most comments of any source |
| **Reddit**          | Rendered DOM of the post page                                                | Optional — sparse, unpredictable yield                              |
| **X**               | Rendered DOM of the post page and its replies                                | Optional — least accessible of the four                             |
| Facebook (fallback) | `src/collect/facebook.py` — its own headless browser                         | Scripted alternative if the agent route stalls                      |

`src/collect/to_interim.py` turns a raw capture into the pipeline's input. The full
procedure, including the raw snapshot format, is in
**[`docs/COLLECTION_PROTOCOL.md`](docs/COLLECTION_PROTOCOL.md)**.

**Practical notes**

- **Facebook** renders its comment list client-side, so a plain `requests` fetch often
  returns the post shell with no comments in it. The headless browser that scrolls the
  thread is the reliable route; the raw-HTML path only works when the comments happen to
  be in the page source.
- **YouTube** embeds the first page of comments in `ytInitialData`; the rest come from
  continuation tokens in the same payload.
- **Reddit** needs a descriptive `User-Agent` header or the requests get throttled.
- **Rate behavior:** use a fixed delay between requests and a realistic `User-Agent`.
  Going too fast gets the client IP temporarily blocked, which costs collection time.
  On a block, log it and stop that source for the run instead of retrying in a loop.

### 2. Clean

Deterministic rules, applied in order. Every removed row is **counted and logged with a
reason code** (`X_DUP_EXACT`, `X_DUP_NEAR`, `X_SPAM`, `X_LANG`, `X_PII`, `X_EMPTY`, …).
Silent drops are not acceptable — the counts belong in the write-up.

- **Dedup** — exact (`dedup_key`) and near (token Jaccard ≥ 0.90). Runs **before** the split.
- **Spam** — template bursts, link/promo regexes, repeated-character padding, account-level
  duplicate bursts.
- **PII scrub** — names, @mentions, phone, email, addresses, ID-like digit runs.
- **Never filter on sentiment, profanity, politics, or length** beyond empty-text removal.

### 3. Annotate

Full rules in [`docs/ANNOTATION_GUIDELINES.md`](docs/ANNOTATION_GUIDELINES.md). The short version:

> **Does the comment identify a concrete action the agency could take or the commenter proposes it take?**
> Yes → `actionable` (1). No → `other` (0).

**Labeling is automated, with human verification.** `src/annotate/auto_annotator.py` runs
three auditable stages:

1. **Cue extraction** — request markers, action verbs, strong request frames, action
   objects, complaint markers, gratitude, reaction, information questions, refusals.
2. **Heuristic scoring** — a suggested label, a confidence, and the rule that fired.
3. **Adjudication** — every row scoring below **0.85** goes to an adjudicator, plus a
   **random 10% audit sample** of the rows it _could_ decide (fixed seed `42`).

- **Never label by politeness markers.** `please` / `dapat` / `sana` / `paki-` are evidence,
  not the definition. The engine encodes this — a marker only counts alongside an action.
- **Always read the post context** (post text, date, agency). The corpus is top-level
  comments only, so there is no parent comment.
- **The most disputed class is never auto-decided** — _"Sana maayos ang kalsada"_ always
  goes to adjudication.
- **Independent verification is required**: ≥ 100 random rows reviewed without seeing the
  engine's label, with the agreement rate and the method (`human_verified` or
  `human_labeled`) recorded.
- **Reliability**: a **20% blinded re-label pass**; **Cohen's κ ≥ 0.60**. This is
  _intra-annotator_ reliability — one annotator on this pass, so it is not inter-annotator
  agreement (the 300-comment human sample is where that is measured). The release ran
  without a washout, so κ is reported as an upper bound.
- **Human sample**: a separate 300-comment blind sample was annotated independently by
  Carl and Krenz (inter-annotator κ = 0.87). It is a sample, not a holdout, and its labels
  are not merged into the dataset.

Describe the dataset labels in the write-up as **Human-assisted annotation verification** — not as manual annotation, and not as human verification.
Describe the 300-comment sample separately as human annotation. Full provenance:
[`docs/ANNOTATION_PROVENANCE.md`](docs/ANNOTATION_PROVENANCE.md).

### 4. Split

70/15/15, stratified by label, **grouped by `post_id`** so the same post's comments never
straddle two splits, seed `42`. Split files are authoritative; join on `comment_id`.

### 5. Validate & release

`tools/validate_dataset.py` must pass with **0 errors** — 17 checks (V-01…V-17, 18 assertions) covering schema, label
encoding, ID uniqueness, agency-registry integrity, post-field consistency, PII leakage,
duplicate leakage, split integrity, class balance, lineage reconciliation, annotation
completeness, and metadata completeness.

Then assemble the release package:

```bash
python tools/build_release.py --check           # is it ready?
python tools/build_release.py --build --zip     # assemble data/final/ and zip it
```

`data/final/` is the single artifact the modeling stage receives — one folder, one zip,
one manifest with checksums. See [`data/final/README.md`](data/final/README.md).

---

## Data lineage — raw → usable → final

Every comment in the delivered dataset traces back through a fixed chain. **Nothing is ever
deleted or edited in place**; each layer is regenerated from the one above it, and the row
count at every step is recorded.

| #   | Stage                 | Lives in                                   | What happens                                                                                                                                   | Rows                     |
| --- | --------------------- | ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| 0   | **Capture**           | `data/raw/<platform>/<page>/<run_id>.json` | The platform API response, stored **exactly as returned**. Nothing filtered, renamed, or reformatted.                                          | `n_raw_captured`         |
| 1   | **Extract**           | `data/interim/comments_captured.csv`       | Each payload flattened into one row per comment and one row per post. Verbatim text. `agency_id` and `post_id` attached. **No filtering yet.** | `n_extracted_to_interim` |
| 2   | **Clean**             | `data/processed/`                          | Exclusion rules → normalization → dedup → spam filters → PII scrub. Every removal is written to the **exclusion ledger** with a reason code.   | `n_candidate_pool`       |
| 3   | **Annotate**          | `data/processed/dataset_v1.csv`            | Labeling under the guidelines. 100% first pass + a 20% blinded re-label pass after a ≥ 7 day washout.                                          | `n_labeled`              |
| 4   | **Split**             | `data/processed/splits/`                   | Stratified by label, grouped by `post_id`, seed 42.                                                                                            | train / dev / test       |
| 5   | **Validate & freeze** | `dataset_v1.metadata.json`                 | Validation script runs; lineage reconciliation written; metadata finalised.                                                                    | **final deliverable**    |

**The reconciliation identity — this must always hold:**

```
n_raw_captured = n_extracted_to_interim = n_candidate_pool + Σ(n_excluded_by_reason.values())
n_candidate_pool = n_labeled = n_usable_final = train + dev + test
```

The cleaning branch and the labeling branch are two separate equalities, not one chain.

If any row cannot be accounted for, it is a bug — not a rounding difference. `n_usable_final`
is the number that fills the paper's `<number>` placeholder.

**Which layer answers which question**

| Question                                                | Answered by                                                                                                           |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| "What exactly did the platform return?"                 | `data/raw/`                                                                                                           |
| "What did we collect before making any judgment calls?" | `data/interim/`                                                                                                       |
| "What was removed, and why?"                            | The exclusion ledger — reason codes `X_DUP_EXACT`, `X_DUP_NEAR`, `X_SPAM`, `X_LANG`, `X_EMPTY`, `X_OFFICIAL`, `X_PII` |
| "What is the labeled dataset a consumer should load?"   | `data/processed/dataset_v1.csv`                                                                                       |
| "Which rows go in which split?"                         | `data/processed/splits/*.csv`                                                                                         |
| "Which government agency is this from?"                 | `agency_id` → `data/provenance/government_agencies.csv`                                                               |
| "Which post was it on?"                                 | `post_id` → `data/processed/posts_v1.csv`                                                                             |

---

## The government agency registry

`data/provenance/government_agencies.csv` is the canonical list of the Philippine
government entities in the study — one row per **(agency, platform)** pair.

**Pre-filled: 47 Facebook accounts, 10 YouTube channels, 5 X accounts - 62 rows across 38 policy domains.**

| Agency                                 | Abbr        | Facebook                    | YouTube                    |
| -------------------------------------- | ----------- | --------------------------- | -------------------------- |
| DOST-PAGASA                            | DOST-PAGASA | `PAGASA.DOST.GOV.PH` (8.1M) | `@DOST_PAGASA` (1.18M)     |
| Department of Health                   | DOH         | `DOHgovPH` (8.19M)          | `UChZQaAATaHjT_wG-kac3qfA` |
| Social Welfare and Development         | DSWD        | `dswdserves`                | `@dswdserves`              |
| Education                              | DepEd       | `DepartmentOfEducation.PH`  | `@DepEd_PH` (151K)         |
| Public Works and Highways              | DPWH        | `dpwhph` (580K)             | `UCVuowoLBD9zXS6Gnjgh-umQ` |
| Interior and Local Government          | DILG        | `dilg.philippines` (2M)     | —                          |
| Disaster Risk Reduction and Management | NDRRMC      | `NDRRMC`                    | —                          |
| Bureau of Fire Protection              | BFP         | `DILGBFP` (492K)            | —                          |
| Trade and Industry                     | DTI         | `DTI.Philippines`           | `@dti_philippines` (62.2K) |
| Environment and Natural Resources      | DENR        | `DENROfficial` (446K)       | —                          |

Every account was confirmed against the agency's own website, and every row carries
`official_verified = true` with a `verification_basis`. The domain spread is deliberate —
weather, health, welfare, education, infrastructure, local government, disaster response,
fire safety, trade and environment — so the dataset is not one agency's complaints.

| Column                                                                   | Meaning                                                                                                                                                   |
| ------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `agency_id`                                                              | Canonical ID, e.g. `dost_pagasa`. The only agency identifier used in the dataset.                                                                         |
| `agency_name` / `agency_abbr`                                            | Official full name and abbreviation, e.g. _Philippine Atmospheric, Geophysical and Astronomical Services Administration_ / `DOST-PAGASA`.                 |
| `agency_type`                                                            | `national_government_agency`, `government_owned_and_controlled_corporation`, `government_corporation`, or `local_government_unit`. LGUs are out of scope. |
| `parent_department` / `parent_department_abbr`                           | Supervising department, e.g. _Department of Science and Technology_ / `DOST`.                                                                             |
| `official_website`                                                       | The agency's own site. Used to cross-check that the account is genuinely official.                                                                        |
| `official_account_url` / `official_account_id` / `official_account_name` | The official account itself. The platform-side ID is what the collector matches against.                                                                  |
| `platform` / `source_page`                                               | Platform and the short slug used in `comment_id`.                                                                                                         |
| `official_verified` / `verification_basis`                               | Whether the account is official, and how that was established (e.g. `linked_from_official_website`).                                                      |
| `comments_enabled`                                                       | Whether comments were publicly visible at collection time.                                                                                                |
| `domains`                                                                | Policy domains, e.g. `weather;disaster_preparedness`.                                                                                                     |
| `eligibility_s1` … `eligibility_s6`                                      | One column per source criterion in the contract. **All six must be `true`** to collect from.                                                              |
| `n_posts_planned` / `collection_method`                                  | Collection plan for this account.                                                                                                                         |

One row per **(agency, platform)** pair — an agency with both a Facebook page and a YouTube
channel has two rows sharing one `agency_id`.

`agency_id` is **stable** across dataset versions, and `agency` / `agency_abbr` in the
dataset are denormalized copies that must match the registry exactly (check V-16).

---

## Dataset conventions

| Convention               | Value                                                                                                                                                                             |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary dataset          | `data/processed/dataset_v1.csv` — **Facebook only**, matching the study's framing                                                                                                 |
| Extended dataset         | `data/processed/dataset_v1_ext.csv` — all platforms; `dataset_v1` is exactly its `platform == "facebook"` subset                                                                  |
| Modeling text field      | `comment_text_norm` (comment only, no post context)                                                                                                                               |
| Label encoding           | `1` = actionable, `0` = other — **use `pos_label=1`**                                                                                                                             |
| Government source        | `agency_id` → `data/provenance/government_agencies.csv` — the canonical registry of Philippine government agencies and their official accounts                                    |
| Split strategy           | 70/15/15, stratified by label, grouped by `post_id`, seed `42`                                                                                                                    |
| Duplicate handling       | Exact (`dedup_key`) and near (Jaccard ≥ 0.90) — **before** the split                                                                                                              |
| Target size              | ✅ 1,657 primary Facebook comments; 1,828 across all platforms                                                                                                                    |
| Reliability result       | Cohen's κ = 0.72 on the 20% blinded re-label subset (intra-annotator; no washout, so an upper bound)                                                                              |
| Independent verification | 120 random rows, blind; 93.3% agreement, κ = 0.79, human-assisted (`verification_method = human_assisted`)                                                                        |
| Human sample agreement   | 300 rows, Carl and Krenz: CARL vs dataset κ = 0.86, KRENZ vs dataset κ = 0.80, **CARL vs KRENZ κ = 0.87** (inter-annotator). Splits: train 205 / dev 55 / test 40 — not a holdout |
| Release package          | `data/final/` — build with `tools/build_release.py --build --zip`                                                                                                                 |
| Missing values           | Empty string (never `NA` / `null` / `None`)                                                                                                                                       |
| `comment_id`             | `<platform>_<source_page>_<seq4>`, e.g. `fb_dost_pagasa_0001` — never reused or renumbered                                                                                        |

---

## Status

| Stage                                 | State                                                   | Output                                    |
| ------------------------------------- | ------------------------------------------------------- | ----------------------------------------- |
| Dataset contract v2.0                 | ✅ Done — 34 columns, validated                         | `DATA_CONTRACT.md`                        |
| Annotation guidelines v1.0            | ✅ Final                                                | `docs/ANNOTATION_GUIDELINES.md`           |
| Source list & collection protocol     | ✅ 62 registry rows; 44 agencies in the released corpus | `data/provenance/government_agencies.csv` |
| Collection pilot                      | ✅                                                      | raw snapshot + yield estimate             |
| Full collection                       | ✅ 403 raw snapshots                                    | raw snapshots, `collection_log.csv`       |
| Cleaning, dedup, PII scrub            | ✅ 4,635 raw → 1,828 kept (1,657 Facebook)              | candidate pool + exclusion ledger         |
| Automated annotation + adjudication   | ✅ 1,828 labelled, 0 pending                            | labeled dataset, `auto_annotator.py`      |
| Independent verification (≥ 100 rows) | ✅ 120 rows, 93.3% agreement, κ = 0.79 (human-assisted) | agreement rate, κ                         |
| Reliability measurement               | ✅ 332 rows, κ = 0.72 (no washout; upper bound)         | 20% blinded re-label, κ                   |
| Human sample annotation               | ✅ 300 rows, inter-annotator κ = 0.87 (Carl and Krenz)  | human decisions preserved separately      |
| Splits + metadata + validation        | ✅ 1,161 / 248 / 248; 18 assertions, 0 errors           | splits, metadata, `validation_report.txt` |
| Release package                       | ✅                                                      | `data/final/` + zip + `MANIFEST.json`     |

🔶 in progress · ⬜ not started · ✅ complete

---

## Milestones

| ID  | Milestone                                          | Output                                              | Depends on           |
| --- | -------------------------------------------------- | --------------------------------------------------- | -------------------- |
| M1  | Decisions D-1…D-6 settled                          | signed section in the contract                      | instructor + team    |
| M2  | **G1 — schema freeze**                             | contract v1.0                                       | M1                   |
| M3  | Source list frozen, collection protocol documented | `government_agencies.csv`, `COLLECTION_PROTOCOL.md` | M2 + approval        |
| M4  | Collection pilot (2 pages × 2 posts)               | raw snapshot + yield estimate                       | M3                   |
| M5  | Full collection                                    | raw snapshots, `collection_log.csv`                 | M4                   |
| M6  | Cleaning, dedup, PII scrub                         | candidate pool + exclusion ledger                   | M5                   |
| M7  | **G2 — data freeze**                               | pool size and exclusion counts known                | M6                   |
| M8  | Gold set (120 rows) labeled, κ computed against it | gold set, κ                                         | M7 + guidelines v1.0 |
| M9  | Auto-annotator gate test (optional)                | gate metrics                                        | M8                   |
| M10 | Full annotation + adjudication                     | labeled dataset                                     | M8 / M9              |
| M11 | **G3 — label freeze**                              | splits, metadata                                    | M10                  |
| M12 | Validation passes, DATA_CARD written               | `validation_report.txt`, `DATA_CARD.md`             | M11                  |
| M13 | Usable-comment count finalized for the write-up    | number + breakdown table                            | M12                  |

**Annotation is the long pole** — it needs four to five weeks of team time. Start it as soon
as the gold set exists; do not wait for collection to be "complete."

---

## Rules for working in this repo

- **Do not hand-edit `data/processed/*.csv`.** Regenerate from `data/raw/` via `src/clean/`.
- **Never commit** anything from `data/raw/` or `data/interim/`.
- **Never silently change a label, a split, or a `comment_id`.** New version, new file,
  changelog entry (`DATA_CONTRACT.md` §17).
- **Schema changes are a contract change.** Propose them in `DATA_CONTRACT.md` §18 first.
- **Bump `guideline_version`** whenever the annotation rules change, and re-annotate
  affected rows. Labels from different guideline versions are never mixed in one release.

---

## Source documents

| Document                        | What it governs here                                                 |
| ------------------------------- | -------------------------------------------------------------------- |
| `docs/NLP-PLAN.pdf`             | Task assignment, proposed research, collection/annotation objectives |
| `docs/NLP-Final-Paper.pdf`      | Label definitions, scope and limits, inclusion criteria              |
| `DATA_CONTRACT.md`              | Schema, dedup/spam/PII rules, splits, validation                     |
| `docs/ANNOTATION_GUIDELINES.md` | The labeling rules and example bank                                  |
| `docs/STAGES.md`                | The step-by-step path through this scope                             |
| `docs/COLLECTION_PROTOCOL.md`   | The collection procedure and raw snapshot format                     |
| `CONTEXT.md`                    | Repo mapper: file inventory, schema, thresholds                      |
| `AGENTS.md`                     | Operating rules for an agent or new teammate                         |

---

## License

Pending instructor review.
