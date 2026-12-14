"""
model_verification.py — agreement of independent model reviewers with the labels.

Reads the blind reviewer decisions in data/interim/v2/model_review/ (written by
separate model annotators who never saw the dataset labels) and computes, against
the current dataset:

  * actionability (held-out test batch): confusion counts, agreement, Cohen's kappa
  * negative audit: how many rows labelled 0 were flagged as possible positives
  * routing: status agreement and exact agency agreement vs the routing draft

This is MODEL-ASSISTED verification. It is never recorded as human verification
and it does not change the `verification` column or the v1 reliability artifacts.
A model pass can raise confidence in the labels; it cannot substitute for the
independent human review the contract requires.

    python tools/model_verification.py
"""

from __future__ import annotations

import argparse
import csv
import glob
import io
import json
import os
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

REVIEW = P("data", "interim", "v2", "model_review")
ID_MAP = P("data", "processed", "v2", "review_id_map.csv")
DATASET = P("data", "processed", "v2", "dataset_v2.csv")
ROUTING = P("data", "processed", "v2", "routing_draft.csv")
OUT_JSON = P("data", "final", "v2", "reports", "model_verification.json")
OUT_MD = P("data", "final", "v2", "reports", "model_verification.md")


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def kappa(a, b):
    """Cohen's kappa for two binary sequences."""
    n = len(a)
    if not n:
        return None, None
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    ca = Counter(a)
    cb = Counter(b)
    pe = sum((ca[v] / n) * (cb[v] / n) for v in set(a) | set(b))
    if pe == 1:
        return round(po, 4), 1.0
    return round(po, 4), round((po - pe) / (1 - pe), 4)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--review", default=REVIEW)
    ap.add_argument("--id-map", default=ID_MAP)
    ap.add_argument("--json", default=OUT_JSON)
    ap.add_argument("--doc", default=OUT_MD)
    args = ap.parse_args(argv)

    files = sorted(glob.glob(os.path.join(args.review, "*.csv")))
    decisions = []
    for f in files:
        for r in read_csv(f):
            r["_file"] = os.path.basename(f)
            decisions.append(r)

    cid_of = {r["review_id"]: r["comment_id"] for r in read_csv(args.id_map)}
    ds = {r["comment_id"]: r for r in read_csv(DATASET)}
    route = {r["comment_id"]: r for r in read_csv(ROUTING)}

    act_pairs = []          # (reviewer, dataset)
    neg_flags = []
    neg_n = 0
    route_rows = []
    seen = set()
    for d in decisions:
        rid = d.get("review_id", "")
        cid = cid_of.get(rid)
        role = (d.get("reviewer_role") or "").lower()
        task = (d.get("task") or "").lower()
        # scope de-duplication per task AND branch: the same review_id can
        # legitimately appear in the test, audit and routing batches
        branch = "neg" if d.get("_file", "").startswith("neg_") else "act"
        key = (task, branch, rid)
        if not cid or cid not in ds or key in seen:
            continue
        seen.add(key)
        row = ds[cid]
        if role != "model":
            continue
        if task == "actionability":
            lab = (d.get("label") or "").strip()
            if lab not in ("0", "1"):
                continue
            f = d["_file"]
            if f.startswith("neg_"):
                neg_n += 1
                if lab == "1":
                    neg_flags.append(rid)
            else:
                act_pairs.append((int(lab), int(row["label"])))
        elif task == "routing":
            rr = route.get(cid)
            if rr:
                route_rows.append((d, rr))

    a = [x for x, _ in act_pairs]
    b = [y for _, y in act_pairs]
    agree, k = kappa(a, b)
    tp = sum(1 for x, y in act_pairs if x == 1 and y == 1)
    fp = sum(1 for x, y in act_pairs if x == 1 and y == 0)
    fn = sum(1 for x, y in act_pairs if x == 0 and y == 1)
    tn = sum(1 for x, y in act_pairs if x == 0 and y == 0)

    status_agree = sum(1 for d, rr in route_rows
                       if (d.get("routing_status") or "").lower() == (rr.get("routing_status") or "").lower())
    both_assigned = [(d, rr) for d, rr in route_rows
                     if (d.get("routing_status") or "").lower() == "assigned"
                     and rr.get("routing_status") == "assigned"]
    agency_agree = sum(1 for d, rr in both_assigned
                       if (d.get("responsible_agency_id") or "") == (rr.get("responsible_agency_id") or ""))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": "model_assisted_verification",
        "verification_method": "llm_assisted",
        "human_verified": False,
        "note": ("Independent model reviewers, blind to the dataset labels. This is not "
                 "human verification and does not change the verification column."),
        "reviewer_files": [os.path.basename(f) for f in files],
        "n_rows_reviewed": len(seen),
        "actionability": {
            "n": len(act_pairs), "agreement": agree, "cohens_kappa": k,
            "confusion_reviewer_rows_dataset_cols": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
            "interpretation": ("substantial" if k is not None and 0.61 <= k <= 0.80 else
                               "almost perfect" if k is not None and k > 0.80 else
                               "moderate" if k is not None and 0.41 <= k <= 0.60 else
                               "fair_or_below"),
        },
        "negative_audit": {
            "n": neg_n,
            "flagged_as_possible_missed_positives": len(neg_flags),
            "review_ids": neg_flags,
            "note": "rows the dataset labels 0 that a blind reviewer labelled 1",
        },
        "routing": {
            "n": len(route_rows),
            "status_agreement": round(status_agree / len(route_rows), 4) if route_rows else None,
            "n_both_assigned": len(both_assigned),
            "agency_exact_agreement": round(agency_agree / len(both_assigned), 4) if both_assigned else None,
            "note": "agreement with the rule draft, not accuracy: there is no gold routing label",
        },
    }
    os.makedirs(os.path.dirname(args.json), exist_ok=True)
    with io.open(args.json, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    act = report["actionability"]
    neg = report["negative_audit"]
    rt = report["routing"]
    md = f"""# Model-assisted verification (NOT human)

> Generated by `tools/model_verification.py` on {report['generated_at']}.
> Independent model reviewers, blind to the labels. This is **not** human verification.

| Measure | Value |
|---|---|
| Rows reviewed | {report['n_rows_reviewed']} |
| Actionability agreement | {act['agreement']} over {act['n']} rows |
| Cohen's κ | {act['cohens_kappa']} ({act['interpretation']}) |
| Confusion (reviewer × dataset) | TP {act['confusion_reviewer_rows_dataset_cols']['TP']} · FP {act['confusion_reviewer_rows_dataset_cols']['FP']} · FN {act['confusion_reviewer_rows_dataset_cols']['FN']} · TN {act['confusion_reviewer_rows_dataset_cols']['TN']} |
| Negative audit flagged as possible positives | {neg['flagged_as_possible_missed_positives']} of {neg['n']} |
| Routing status agreement vs draft | {rt['status_agreement']} over {rt['n']} rows |
| Routing agency exact agreement | {rt['agency_exact_agreement']} over {rt['n_both_assigned']} both-assigned |

**What this does and does not mean.** A model pass can support label quality; it cannot
substitute for the independent human review the contract requires. The `verification`
column is unchanged and the dataset remains provisional for research release.
"""
    with io.open(args.doc, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(f"wrote {args.json}")
    print(f"wrote {args.doc}")
    print(f"  actionability agreement={act['agreement']} kappa={act['cohens_kappa']} n={act['n']}")
    print(f"  negative audit flagged={neg['flagged_as_possible_missed_positives']}/{neg['n']}")
    print(f"  routing status agreement={rt['status_agreement']} agency={rt['agency_exact_agreement']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
