# Supplementary collection — PROPOSAL ONLY, NOT EXECUTED

**Status:** drafted 2026-11-27. **No collection has been run in this revision.**
Browser access to a signed-in Facebook session is available (offered by the repository
owner) but is deliberately **not used**: GOAL §8 requires a documented sampling plan,
target, collection permissions and adviser approval before supplementary scraping, and
GOAL §2 forbids starting a new campaign without evidence of need.

## 1. Evidence of coverage gaps (measured, not assumed)

From `docs/COLLECTION_AUDIT.md`, regenerated from source data:

| Gap | Measured value |
|---|---|
| Posts with no caption | 553 of 1,657 primary rows (33.4%) |
| Source pages below the planned 8-post minimum | 37 of 44 |
| Ten largest posts' share | 824 / 1,657 (49.7%) |
| Extension coverage | YouTube 101, X 70; Reddit 0 |
| Agencies with a checked routing mandate | 17 of 47 (30 `needs_official_source`) |

These are limitations to report; they are **not** by themselves permission to scrape more.
The revised binary labels are unchanged from v1, so no new label-driven gap has yet been
established that would justify changing the corpus.

## 2. Proposed work, in priority order (all gated)

1. **Caption recovery (repair, not new scraping).** Re-read the already-captured post
   permalinks with `src/collect/recover_captions.py` to fill the 553 empty `post_text`
   values. This changes `comment_text_norm`? No — captions are context only; the modeling
   field stays untouched. It would still require regenerating the processed layer from
   `data/raw/`, which is forbidden while preserving the v1 release; do it only in a new
   version with a changelog entry and adviser approval.
2. **Rested-session feed pass (supplementary recent window).** One platform at a time
   (Facebook first), 10–12 accounts, 8–12 *most recent* posts each, no selection by
   comment richness, one browser-driving process at a time, long pauses between accounts.
   Target: judge whether throttling was session-related; do not set a comment-count quota
   that would invite cherry-picking.
3. **YouTube re-run** with the browser otherwise idle, same recent-window rule, to test
   whether the earlier comment-rendering failure was session-related.

**Explicitly out of scope for the proposal:** new platforms, LGU source pages (the
contract restricts *source* eligibility to national agencies), private or non-public
content, login credentials beyond the existing session, caption/keyword-based post
selection, and any re-labelling of the already exposed test set.

## 3. Permissions and approvals required before execution

- Adviser sign-off that a coverage gap justifies supplementary collection and that the
  sampling plan above is acceptable.
- Team decision on whether the corpus scope stays Facebook-primary (GOAL §8); no scope
  change is assumed here.
- Confirmation that the browser will be driven by one process at a time (AGENTS.md §4.6).
- Owner approval for any destructive regeneration of the processed layer; v1 and its
  manifest must remain untouched and any new data becomes a new version.
- Platform terms respected; no bypass of rate limits, no private content, no unnecessary
  personal identifiers captured.

## 4. Current action

**None of the above is authorized yet.** The signed-in browser is available and can be
used, once approval exists, for caption recovery or the rested-session pass. Until then
the v2 package remains provisional with the gaps stated in the data card, the collection
audit and the handoff. The next actionable step for M4 is to obtain the adviser decision
recorded in `docs/PENDING-RESOLUTION.md` §7, not to start the collector.
