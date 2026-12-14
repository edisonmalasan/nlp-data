"""
split_extension.py — place NEW rows into the existing split design without
moving a single v1 row.

The v1 split files are authoritative and are never rewritten. New posts are
assigned greedily (largest first) to the split whose per-label counts stay
closest to the 70/15/15 targets after adding them, using the v1 counts as a
fixed starting point. A whole post moves together.

    python tools/split_extension.py \\
        --dataset data/processed/v2/new_annotated.csv \\
        --v1-splits data/processed/splits \\
        --outdir data/processed/v2/splits \\
        --report data/processed/v2/split_extension_report.json
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
from collections import Counter, defaultdict

RATIOS = {"train": 0.70, "dev": 0.15, "test": 0.15}
SPLIT_FIELDS = ["comment_id", "split", "platform", "source_page", "post_id", "label"]


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Extend splits with new posts")
    ap.add_argument("--dataset", required=True, help="new labeled rows (comment_id, post_id, label, ...)")
    ap.add_argument("--v1-splits", default="data/processed/splits")
    ap.add_argument("--outdir", default="data/processed/v2/splits")
    ap.add_argument("--report", default="data/processed/v2/split_extension_report.json")
    args = ap.parse_args(argv)

    new_rows = read_csv(args.dataset)
    v1 = {name: read_csv(os.path.join(args.v1_splits, f"{name}.csv"))
          for name in ("train", "dev", "test")}
    v1_ids = {r["comment_id"] for bucket in v1.values() for r in bucket}

    current = {name: Counter(r.get("label", "") for r in bucket) for name, bucket in v1.items()}
    totals = Counter()
    for bucket in v1.values():
        for r in bucket:
            totals[r.get("label", "")] += 1
    for r in new_rows:
        totals[r.get("label", "")] += 1
    targets = {name: {lab: round(total * ratio) for lab, total in totals.items()}
               for name, ratio in RATIOS.items()}

    # A post already placed in v1 must keep its split: comments on the same
    # post never straddle two splits.
    post_split = {}
    for name, bucket in v1.items():
        for r in bucket:
            post_split[(r.get("source_page", ""), r.get("post_id", ""))] = name

    groups = defaultdict(list)
    for r in new_rows:
        if r["comment_id"] in v1_ids:
            continue  # never re-assign an existing row
        groups[(r.get("source_page", ""), r.get("post_id", ""))].append(r)

    assigned = {}
    for key, members in groups.items():
        if key in post_split:
            for m in members:
                assigned[m["comment_id"]] = post_split[key]
                current[post_split[key]][m.get("label", "")] += 1
    for _key, members in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if all(m["comment_id"] in assigned for m in members):
            continue
        group_counts = Counter(m.get("label", "") for m in members)
        best, best_cost = None, None
        for name in ("train", "dev", "test"):
            cost = 0.0
            for lab in set(list(group_counts) + list(targets[name])):
                target = targets[name].get(lab, 0)
                before = current[name].get(lab, 0)
                after = before + group_counts.get(lab, 0)
                cost += (after - target) ** 2 - (before - target) ** 2
            if best_cost is None or cost < best_cost - 1e-9:
                best, best_cost = name, cost
        for lab, n in group_counts.items():
            current[best][lab] += n
        for m in members:
            assigned[m["comment_id"]] = best

    out = {}
    for name in ("train", "dev", "test"):
        rows = [{"comment_id": r["comment_id"], "split": name,
                 "platform": r.get("platform", ""), "source_page": r.get("source_page", ""),
                 "post_id": r.get("post_id", ""), "label": r.get("label", "")}
                for r in v1[name]]
        rows += [{"comment_id": r["comment_id"], "split": name,
                  "platform": r.get("platform", ""), "source_page": r.get("source_page", ""),
                  "post_id": r.get("post_id", ""), "label": r.get("label", "")}
                 for r in new_rows if assigned.get(r["comment_id"]) == name]
        write_csv(os.path.join(args.outdir, f"{name}.csv"), rows, SPLIT_FIELDS)
        out[name] = len(rows)

    report = {
        "v1_rows_kept": {name: len(bucket) for name, bucket in v1.items()},
        "new_rows_assigned": len(assigned),
        "new_rows_skipped_existing": len(new_rows) - len(assigned),
        "split_totals": out,
        "ratios": RATIOS,
        "grouped_by": "post_id",
        "note": "v1 split membership is preserved exactly; only new posts were placed.",
    }
    os.makedirs(os.path.dirname(args.report) or ".", exist_ok=True)
    with io.open(args.report, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"assigned {len(assigned)} new rows; split totals {out}")
    print(f"report -> {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
