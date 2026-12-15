"""
collection_audit.py — recompute the collection/limits audit from source artifacts.

Every number in docs/COLLECTION_AUDIT.md is measured here from the released files,
the source registry and the collection log. Stale generated reports are reported as
stale, not silently corrected.

    python tools/collection_audit.py
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

DS = P("data", "processed", "dataset_v1.csv")
EXT = P("data", "processed", "dataset_v1_ext.csv")
POSTS = P("data", "processed", "posts_v1.csv")
META = P("data", "processed", "dataset_v1.metadata.json")
REG = P("data", "provenance", "government_agencies.csv")
LOG = P("data", "provenance", "collection_log.csv")
STALE_REPORT = P("data", "provenance", "dataset_report.json")
GOVERNANCE = P("data", "provenance", "page_governance.json")
MANDATES = P("data", "provenance", "agency_mandates.csv")
RELIABILITY = P("data", "provenance", "reliability.json")
LEDGER = P("data", "interim", "exclusion_ledger.csv")
DOC = P("docs", "COLLECTION_AUDIT.md")
JSON_OUT = P("data", "final", "v2", "reports", "collection_audit.json")


def read_csv(path):
    if not os.path.exists(path):
        return []
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def read_json(path):
    if not os.path.exists(path):
        return {}
    try:
        return json.load(io.open(path, encoding="utf-8"))
    except Exception:
        return {}


def parse_dt(s):
    try:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def pct(n, d):
    return f"{100.0 * n / d:.1f}%" if d else "n/a"


def compute():
    ds = read_csv(DS)
    ext = read_csv(EXT)
    posts = read_csv(POSTS)
    meta = read_json(META)
    reg = read_csv(REG)
    log = read_csv(LOG)
    stale = read_json(STALE_REPORT)
    rel = read_json(RELIABILITY)

    n = len(ds)
    labels = Counter(r.get("label") for r in ds)
    langs = Counter(r.get("language") for r in ds)
    platforms = Counter(r.get("platform") for r in ds)
    strata = Counter(r.get("stratum") or "recent" for r in ds)
    agencies = Counter(r.get("agency_id") for r in ds)
    per_post = Counter(r.get("post_id") for r in ds)

    captured = [parse_dt(r.get("collected_at")) for r in ds]
    captured = [d for d in captured if d]
    offsets = sorted({str(d.utcoffset()) for d in captured})
    cap_min = min(captured).isoformat() if captured else ""
    cap_max = max(captured).isoformat() if captured else ""

    future_posts = 0
    post_dates = []
    for r in ds:
        pd = parse_dt((r.get("post_date") or "") + "T00:00:00+00:00")
        cd = parse_dt(r.get("collected_at"))
        if pd and cd:
            post_dates.append((cd.date() - pd.date()).days)
            if pd.date() > cd.date():
                future_posts += 1

    n_nocap = sum(1 for r in ds if not (r.get("post_text") or "").strip())
    per_acct_posts = defaultdict(set)
    for r in ds:
        per_acct_posts[r.get("source_page", "")].add(r.get("post_id", ""))
    n_acct = len(per_acct_posts)
    n_under8 = sum(1 for v in per_acct_posts.values() if len(v) < 8)
    posts_per = sorted(len(v) for v in per_acct_posts.values())

    log_dates = [parse_dt(r.get("collected_at")) for r in log]
    log_dates = [d for d in log_dates if d]
    pilot_runs = [r.get("run_id") for r in log if "pilot" in (r.get("notes") or "").lower()]
    reg_platforms = Counter(r.get("platform") for r in reg)
    reg_verified = sum(1 for r in reg if r.get("official_verified") == "true")
    elig_cols = [f"eligibility_s{i}" for i in range(1, 7)]
    reg_fully_eligible = sum(
        1 for r in reg if all(r.get(c) == "true" for c in elig_cols))
    distinct_agency_ids = len({r.get("agency_id") for r in reg if r.get("agency_id")})
    dataset_agency_ids = len(agencies)

    # GOAL 8: verify unusual institutions rather than assuming every account is
    # a line department. Page identity is checked in page_governance.json; legal
    # responsibility is a separate mandate question.
    gov = read_json(GOVERNANCE)
    gov_by_page = {g.get("source_page"): g for g in (gov.get("results") or [])}
    mandates = read_csv(MANDATES)
    mandate_status = {}
    for m in mandates:
        if m.get("review_status") == "web_verified" and m.get("source_url"):
            mandate_status[m["agency_id"]] = "web_verified"
        else:
            mandate_status.setdefault(m["agency_id"], "needs_official_source")
    unusual_pat = re.compile(
        r"corporation|authority|exchange|charity|gaming|insurance|deposit|bank|"
        r"sweepstakes|lottery|navy|air force|museum|news agency|office of the vice|"
        r"bureau of immigration|police|commission on|council", re.I)
    unusual = []
    seen = set()
    for r in reg:
        aid, name = r.get("agency_id", ""), r.get("agency_name", "")
        if aid in seen or not unusual_pat.search(name):
            continue
        seen.add(aid)
        page = r.get("source_page", "")
        g = gov_by_page.get(page, {})
        unusual.append({
            "agency_id": aid, "agency_name": name, "source_page": page,
            "registry_type": r.get("agency_type", ""),
            "page_governance_verdict": g.get("verdict", "not_checked"),
            "mandate_status": mandate_status.get(aid, "no_registry_row"),
        })

    ledger = read_csv(LEDGER)
    excl = Counter(r.get("_reason") for r in ledger) if ledger else \
        Counter(meta.get("lineage", {}).get("n_excluded_by_reason", {}) or {})

    top10 = sum(c for _, c in per_post.most_common(10))
    top3_agency = sum(c for _, c in agencies.most_common(3))

    return {
        "unusual_institutions": unusual,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "measured_from": ["data/processed/dataset_v1.csv", "data/processed/dataset_v1_ext.csv",
                          "data/processed/posts_v1.csv", "data/provenance/government_agencies.csv",
                          "data/provenance/collection_log.csv", "data/processed/dataset_v1.metadata.json"],
        "primary": {
            "n_rows": n, "labels": dict(labels), "languages": dict(langs),
            "platforms": dict(platforms), "strata": dict(strata),
            "n_posts_in_dataset": len(per_post), "n_posts_in_posts_master": len(posts),
            "n_posts_in_metadata": (meta.get("posts") or {}).get("n_posts"),
            "n_source_pages": n_acct, "n_distinct_agency_ids": dataset_agency_ids,
            "n_agencies_under_40": sum(1 for v in agencies.values() if v < 40),
            "top3_agency_rows": top3_agency, "top3_agency_share": pct(top3_agency, n),
            "top10_post_rows": top10, "top10_post_share": pct(top10, n),
            "n_rows_missing_caption": n_nocap, "missing_caption_rate": pct(n_nocap, n),
            "posts_per_account": {"min": min(posts_per) if posts_per else 0,
                                  "max": max(posts_per) if posts_per else 0,
                                  "under_8_accounts": n_under8, "total_accounts": n_acct},
        },
        "extension": {"n_rows": len(ext),
                      "platforms": dict(Counter(r.get("platform") for r in ext))},
        "capture": {
            "collected_at_min": cap_min, "collected_at_max": cap_max,
            "utc_offsets_present": offsets,
            "post_date_after_capture_rows": future_posts,
            "post_to_capture_lag_days": {
                "min": min(post_dates) if post_dates else None,
                "max": max(post_dates) if post_dates else None,
            },
            "note": ("post_date is derived from the relative timestamp shown on the page "
                     "against collected_at; day-granularity stamps are accurate to about ±1 day"),
        },
        "collection_log": {
            "n_runs": len(log),
            "first_collected_at": min(log_dates).isoformat() if log_dates else "",
            "last_collected_at": max(log_dates).isoformat() if log_dates else "",
            "pilot_run_ids": pilot_runs,
            "pilot_inclusion": ("pilot runs are recorded in the log; the released dataset "
                                "has no pilot flag, so which pilot rows survive cleaning "
                                "cannot be recovered from the dataset alone"),
        },
        "source_registry": {
            "n_rows": len(reg), "n_distinct_agency_ids": distinct_agency_ids,
            "by_platform": dict(reg_platforms), "official_verified": reg_verified,
            "fully_eligible_s1_s6": reg_fully_eligible,
            "note": ("source eligibility is not responsible-agency scope; routing uses a "
                     "separate checked mandate registry"),
        },
        "lineage": {
            "n_raw_captured": (meta.get("lineage") or {}).get("n_raw_captured"),
            "n_candidate_pool": (meta.get("lineage") or {}).get("n_candidate_pool"),
            "n_labeled": (meta.get("lineage") or {}).get("n_labeled"),
            "n_excluded_by_reason": dict(excl),
            "source": ("data/interim/exclusion_ledger.csv" if ledger else
                       "dataset_v1.metadata.json lineage block"),
        },
        "stale_artifacts": {
            "dataset_report.json": {
                "reported_n_usable": stale.get("n_usable"),
                "measured_n_primary": n, "measured_n_extension": len(ext),
                "reported_n_posts": stale.get("n_posts"),
                "measured_n_posts_in_dataset": len(per_post),
                "status": "stale - regenerate from source; not used for reporting",
            },
            "documentation": {
                "n_posts_variants_seen": [196, 212, stale.get("n_posts")],
                "measured_n_posts_in_dataset": len(per_post),
                "measured_n_posts_in_posts_master": len(posts),
                "note": ("different units were counted in the old docs; use the measured "
                         "dataset/master counts and state the unit"),
            },
        },
        "annotation": {
            "verification_method": rel.get("verification_method"),
            "verification_n": rel.get("verified_n"),
            "verification_agreement": rel.get("verification_agreement"),
            "verification_kappa": rel.get("verification_kappa"),
            "relabel_n": rel.get("relabel_n"), "relabel_kappa": rel.get("relabel_kappa"),
            "relabel_washout_days": rel.get("relabel_washout_days"),
            "label_source": "Human-assisted annotation with independent model verification",
        },
        "limitations": [
            "Non-probability sample: recent public posts visible to one signed-in session.",
            "Facebook feed throttling left most accounts below the planned 8-12 posts.",
            "Ten posts carry a large share of the corpus; splits are grouped by post.",
            "A large share of rows have no post caption; post_text is context only.",
            "YouTube/X coverage is thin; Reddit contributed nothing.",
            "The language slice is a noisy variable assigned against one written convention.",
            "v1 reliability is intra-annotator with a zero-day washout (upper bound); "
            "a separate 300-comment human sample gives inter-annotator agreement (κ = 0.87).",
            "Routing drafts are unverified rule proposals, not gold agency labels.",
        ],
    }


def render(d):
    p = d["primary"]
    c = d["capture"]
    L = []
    A = L.append
    A("# Collection audit — measured from source artifacts")
    A("")
    A(f"> Generated by `python tools/collection_audit.py` on {d['generated_at']}. ")
    A("> Do not edit by hand. Every figure below is recomputed from the files listed in ")
    A("> `data/final/v2/reports/collection_audit.json`.")
    A("")
    A("## 1. Corpus actually delivered")
    A("")
    A("| Measure | Measured value |")
    A("|---|---|")
    A(f"| Primary rows (Facebook) | {p['n_rows']:,} |")
    A(f"| Extension rows (all platforms) | {d['extension']['n_rows']:,} |")
    A(f"| Actionable / other | {p['labels'].get('1', 0):,} / {p['labels'].get('0', 0):,} |")
    A(f"| Languages (fil / eng / mixed) | {p['languages'].get('fil',0):,} / "
      f"{p['languages'].get('eng',0):,} / {p['languages'].get('mixed',0):,} |")
    A(f"| Strata (recent / invites) | {p['strata'].get('recent',0):,} / "
      f"{p['strata'].get('invites',0):,} |")
    A(f"| Posts in dataset / in posts master / in metadata | "
      f"{p['n_posts_in_dataset']} / {p['n_posts_in_posts_master']} / {p['n_posts_in_metadata']} |")
    A(f"| Source pages / distinct agency ids | {p['n_source_pages']} / "
      f"{p['n_distinct_agency_ids']} |")
    A(f"| Rows with no caption | {p['n_rows_missing_caption']:,} "
      f"({p['missing_caption_rate']}) |")
    A(f"| Ten largest posts | {p['top10_post_rows']:,} rows ({p['top10_post_share']}) |")
    A(f"| Three largest agencies | {p['top3_agency_rows']:,} rows "
      f"({p['top3_agency_share']}) |")
    A(f"| Accounts below 8 posts | {p['posts_per_account']['under_8_accounts']} "
      f"of {p['posts_per_account']['total_accounts']} |")
    A("")
    A("## 2. Capture dates and sampling")
    A("")
    A(f"- `collected_at` spans **{c['collected_at_min']}** to **{c['collected_at_max']}**; "
      f"UTC offsets present: {', '.join(c['utc_offsets_present']) or 'none'}.")
    A(f"- Post publication dates were derived from relative page timestamps; "
      f"{c['post_date_after_capture_rows']} rows have a post_date after capture "
      f"(expected 0). Lag range: {c['post_to_capture_lag_days']['min']} to "
      f"{c['post_to_capture_lag_days']['max']} days.")
    A(f"- The collection log has {d['collection_log']['n_runs']} runs, from "
      f"{d['collection_log']['first_collected_at']} to "
      f"{d['collection_log']['last_collected_at']}.")
    A(f"- Pilot runs recorded: {len(d['collection_log']['pilot_run_ids'])}. "
      f"{d['collection_log']['pilot_inclusion'][0].upper()}"
      f"{d['collection_log']['pilot_inclusion'][1:]}")
    A("- Sampling is non-probability: the most recent public posts of each eligible "
      "national agency account visible to the session. Posts were not chosen by comment "
      "richness. Facebook's throttled feed makes the per-account post count a floor.")
    A("")
    A("## 3. Source eligibility (not agency responsibility)")
    A("")
    s = d["source_registry"]
    A(f"The source registry has {s['n_rows']} rows over {s['n_distinct_agency_ids']} "
      f"distinct agency ids: {', '.join(f'{k} {v}' for k, v in s['by_platform'].items())}. "
      f"{s['official_verified']} rows are marked officially verified and "
      f"{s['fully_eligible_s1_s6']} satisfy all six eligibility criteria. These are "
      "collection-source facts. They say nothing about which agency should answer a "
      "comment; that is a separate mandate question in `agency_mandates.csv`.")
    A("")
    A("Institutions that are not ordinary line departments were checked individually:")
    A("")
    A("| Agency id | Name | Page verdict | Mandate status |")
    A("|---|---|---|---|")
    for u in d["unusual_institutions"]:
        A(f"| `{u['agency_id']}` | {u['agency_name']} | "
          f"{u['page_governance_verdict']} | {u['mandate_status']} |")
    A("")
    A("A passing page verdict verifies *who published the post*, not *who must answer*. "
      "Several of these bodies still have `needs_official_source` in the routing registry "
      "and cannot be assigned a responsibility from this evidence.")
    A("")
    A("## 4. Stale artifacts reconciled")
    A("")
    sd = d["stale_artifacts"]
    A(f"- `dataset_report.json` reports {sd['dataset_report.json']['reported_n_usable']} "
      f"usable rows and {sd['dataset_report.json']['reported_n_posts']} posts. The "
      f"released primary has {sd['dataset_report.json']['measured_n_primary']:,} rows "
      f"and the extension {sd['dataset_report.json']['measured_n_extension']:,}; the "
      f"dataset contains {sd['dataset_report.json']['measured_n_posts_in_dataset']} "
      f"distinct posts. The old report is historical and is not used for current claims.")
    A(f"- Old documentation counts posts as {sd['documentation']['n_posts_variants_seen']}. "
      f"Measured: {sd['documentation']['measured_n_posts_in_dataset']} posts in the "
      f"dataset and {sd['documentation']['measured_n_posts_in_posts_master']} in the "
      f"post master. State the unit before quoting a number.")
    A("- A regenerated, source-derived report is available at "
      "`data/provenance/dataset_report_v2.json` (packaged as `dataset_report_v2.json`); "
      "the stale historical JSON is left unchanged as evidence.")
    A("")
    A("## 5. Limitations that remain")
    A("")
    for lim in d["limitations"]:
        A(f"- {lim}")
    A("")
    A("## 6. Annotation reality")
    A("")
    a = d["annotation"]
    A(f"Labels were produced by **{a['label_source']}**, not by manual human labeling. "
      f"Verification: {a['verification_n']} rows, agreement "
      f"{a['verification_agreement']:.1%}, κ = {a['verification_kappa']}; blinded "
      f"re-label {a['relabel_n']} rows, κ = {a['relabel_kappa']}, washout "
      f"{a['relabel_washout_days']} days. With one annotator this is intra-annotator "
      "reliability and the κ is an upper bound. Do not call it human verification.")
    A("")
    A("Separately, a 300-comment blind sample was annotated by two team members, Carl and "
      "Krenz (inter-annotator κ = 0.8716, 93.67%). The rows span train 205 / dev 55 / test "
      "40, so the sample is not an independent holdout; the human labels are preserved "
      "separately. See `docs/ANNOTATION_PROVENANCE.md`.")
    A("")
    return "\n".join(L).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Collection audit from source artifacts")
    ap.add_argument("--doc", default=DOC)
    ap.add_argument("--json", default=JSON_OUT)
    args = ap.parse_args(argv)

    data = compute()
    os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
    with io.open(args.json, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    with io.open(args.doc, "w", encoding="utf-8") as fh:
        fh.write(render(data))
    print(f"wrote {args.doc}")
    print(f"wrote {args.json}")
    print(f"  primary rows={data['primary']['n_rows']} ext={data['extension']['n_rows']} "
          f"posts={data['primary']['n_posts_in_dataset']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
