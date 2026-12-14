"""
build_dataset_report.py — regenerate the dataset report from source data.

`data/provenance/dataset_report.json` is historical (it reports 1,682 usable rows
and 173 posts). GOAL 8 asks that discrepancies be reconciled by regenerating from
source rather than hand-editing numbers. This tool writes a NEW versioned report;
the historical file is left untouched as evidence.

    python tools/build_dataset_report.py
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
from collections import Counter, defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

DS = P("data", "processed", "dataset_v1.csv")
EXT = P("data", "processed", "dataset_v1_ext.csv")
POSTS = P("data", "processed", "posts_v1.csv")
REG = P("data", "provenance", "government_agencies.csv")
META = P("data", "processed", "dataset_v1.metadata.json")
OLD = P("data", "provenance", "dataset_report.json")
OUT = P("data", "provenance", "dataset_report_v2.json")


def read(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args(argv)

    ds, ext, posts, reg = read(DS), read(EXT), read(POSTS), read(REG)
    meta = {}
    if os.path.exists(META):
        meta = json.load(io.open(META, encoding="utf-8"))
    old = {}
    if os.path.exists(OLD):
        old = json.load(io.open(OLD, encoding="utf-8"))

    n = len(ds)
    labels = Counter(r.get("label") for r in ds)
    langs = Counter(r.get("language") for r in ds)
    platforms = Counter(r.get("platform") for r in ds)
    strata = Counter(r.get("stratum") or "recent" for r in ds)
    agencies = Counter(r.get("agency_id") for r in ds)
    per_post = Counter(r.get("post_id") for r in ds)
    ext_platforms = Counter(r.get("platform") for r in ext)
    reg_platforms = Counter(r.get("platform") for r in reg)

    report = {
        "artifact": "dataset_report_v2",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "builder": "tools/build_dataset_report.py",
        "sources": ["data/processed/dataset_v1.csv", "data/processed/dataset_v1_ext.csv",
                    "data/processed/posts_v1.csv", "data/provenance/government_agencies.csv",
                    "data/processed/dataset_v1.metadata.json"],
        "historical_report": {
            "path": "data/provenance/dataset_report.json",
            "left_unchanged": True,
            "reported_n_usable": old.get("n_usable"),
            "reported_n_posts": old.get("n_posts"),
            "reported_n_agencies": old.get("n_agencies"),
            "status": "stale historical snapshot; superseded by this regenerated report",
        },
        "units": {
            "primary_comments": n,
            "extension_comments": len(ext),
            "source_posts_in_dataset": len(per_post),
            "source_posts_in_master": len(posts),
            "source_posts_in_metadata": (meta.get("posts") or {}).get("n_posts"),
            "source_registry_rows": len(reg),
            "distinct_registry_agency_ids": len({r.get("agency_id") for r in reg if r.get("agency_id")}),
            "source_pages_in_primary": len({r.get("source_page") for r in ds}),
            "distinct_agency_ids_in_primary": len(agencies),
        },
        "primary": {
            "labels": dict(labels),
            "actionable_rate": round(labels.get("1", 0) / n, 4) if n else 0,
            "languages": dict(langs), "platforms": dict(platforms),
            "strata": dict(strata),
            "per_agency": dict(agencies.most_common()),
            "top10_posts": dict(per_post.most_common(10)),
            "top10_share": round(sum(c for _, c in per_post.most_common(10)) / n, 4) if n else 0,
            "agencies_under_40": sum(1 for v in agencies.values() if v < 40),
        },
        "extension": {"n_rows": len(ext), "platforms": dict(ext_platforms),
                      "routing_coverage": "none in v2; primary sidecar covers 1,657 rows only"},
        "registry": {"by_platform": dict(reg_platforms)},
        "note": ("Counts are reported by unit. Primary (Facebook only), extension "
                 "(all platforms), posts, source pages and distinct agency ids are not "
                 "interchangeable denominators."),
    }
    with io.open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(f"wrote {args.out}")
    print(f"  primary={n} extension={len(ext)} posts={len(per_post)} "
          f"(master {len(posts)}) agencies={len(agencies)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
