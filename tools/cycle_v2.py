"""
cycle_v2.py — one collection/annotation cycle for the v2 dataset.

`prepare`  files any browser captures already in data/raw, appends them to the
           v2 interim layer (restoring the v1 collection log afterwards),
           cleans the pool, scores the new rows and exports only the rows that
           still have no decision.
`finalize` merges every decision file, applies them, rebuilds dataset_v2.csv,
           extends the v1 splits without moving a v1 row, mirrors the split
           column and rewrites the progress record.

    python tools/cycle_v2.py prepare
    ... adjudicate the exported batches ...
    python tools/cycle_v2.py finalize
"""

from __future__ import annotations

import argparse
import csv
import glob
import io
import json
import os
import shutil
import subprocess
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
PY = sys.executable

INTERIM = P("data", "interim", "v2")
PROCESSED = P("data", "processed", "v2")
LOG = P("data", "provenance", "collection_log.csv")
def decision_files():
    """Every decision file from every round (decisions, decisions2, ...)."""
    return sorted(glob.glob(os.path.join(INTERIM, "decisions*", "*.jsonl")))
ALL_DECISIONS = os.path.join(INTERIM, "all_decisions.jsonl")
BATCHES = os.path.join(INTERIM, "review_batches4")
TARGET = {"actionable": 3000, "other": 5000}


def run(cmd, quiet=False):
    r = subprocess.run([PY] + cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        print((r.stdout or "") + (r.stderr or ""))
        raise SystemExit(f"command failed: {' '.join(cmd)}")
    return r.stdout or ""


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, fields=None):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fields = fields or list(rows[0].keys())
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def append_raw_to_interim():
    snaps = sorted(glob.glob(P("data", "raw", "facebook", "*", "browse_*.json")))
    done = set()
    if os.path.exists(os.path.join(INTERIM, "comments_captured.csv")):
        for r in read_csv(os.path.join(INTERIM, "comments_captured.csv")):
            done.add(r.get("source_snapshot", ""))
    def already_in(s):
        base = os.path.splitext(os.path.basename(s))[0]
        if base in done or ("browse_" + base) in done:
            return True
        # A snapshot may carry its own run_id, which to_interim records
        # instead of the file name. Compare that too, or the same file is
        # appended again on every cycle.
        try:
            run_id = json.load(io.open(s, encoding="utf-8")).get("run_id") or ""
        except Exception:
            run_id = ""
        return bool(run_id) and run_id in done
    empty = []
    todo = []
    for s in snaps:
        if already_in(s):
            continue
        # A capture with no comments can never produce interim rows, so it
        # would be retried on every cycle. It is recorded and skipped.
        try:
            d = json.load(io.open(s, encoding="utf-8"))
            # only comments with text can become rows: to_interim drops empties
            n = sum(1 for p in (d.get("posts") or []) for c in (p.get("comments") or [])
                    if (c.get("comment_text") or "").strip())
        except Exception:
            n = 1
        if n == 0:
            empty.append(s)
        else:
            todo.append(s)
    if empty:
        print(f"skipped {len(empty)} capture(s) with no comments")
    if not todo:
        print("no unfiled captures in the interim layer")
        return 0
    shutil.copy2(LOG, LOG + ".v1backup")
    try:
        for f in todo:
            slug = os.path.basename(os.path.dirname(f))
            run(["src/collect/to_interim.py", "--snapshot", f, "--source-page", slug,
                 "--platform", "facebook", "--outdir", INTERIM, "--append"])
    finally:
        shutil.copy2(LOG + ".v1backup", LOG)
        os.remove(LOG + ".v1backup")
    print(f"appended {len(todo)} capture(s); v1 collection log restored")
    return len(todo)


def accepted_ids():
    ids = set()
    for f in glob.glob(os.path.join(INTERIM, "decisions*", "*.jsonl")):
        for line in io.open(f, encoding="utf-8"):
            line = line.strip()
            if line:
                ids.add(json.loads(line)["comment_id"])
    return ids


def prepare():
    run(["src/clean/pipeline.py",
         "--pool", os.path.join(INTERIM, "comments_captured.csv"),
         "--out", os.path.join(PROCESSED, "candidate_pool.csv"),
         "--ledger-out", os.path.join(INTERIM, "exclusion_ledger.csv"),
         "--report", os.path.join(INTERIM, "cleaning_report.json")])
    pool = read_csv(os.path.join(PROCESSED, "candidate_pool.csv"))
    new = [r for r in pool if (r.get("source_snapshot") or "").startswith("browse_")]
    write_csv(os.path.join(PROCESSED, "new_rows.csv"), new)
    shutil.rmtree(BATCHES, ignore_errors=True)
    run(["src/annotate/auto_annotator.py", "score",
         "--pool", os.path.join(PROCESSED, "new_rows.csv"),
         "--out", os.path.join(INTERIM, "new_scored.csv"),
         "--review-out", BATCHES])
    decided = accepted_ids()
    n_fresh = 0
    for f in sorted(glob.glob(os.path.join(BATCHES, "batch_*.jsonl"))):
        rows = [json.loads(l) for l in io.open(f, encoding="utf-8") if l.strip()]
        fresh = [r for r in rows if r["comment_id"] not in decided]
        n_fresh += len(fresh)
        if fresh:
            with io.open(f, "w", encoding="utf-8") as fh:
                for r in fresh:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        else:
            os.remove(f)
    print(f"pool {len(pool)} | new {len(new)} | decided {len(decided)} | fresh to adjudicate {n_fresh}")


def finalize():
    merged = []
    for f in decision_files():
        for line in io.open(f, encoding="utf-8"):
            line = line.strip()
            if line:
                merged.append(json.loads(line))
    ids = [r["comment_id"] for r in merged]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate decision ids across decision files")
    with io.open(ALL_DECISIONS, "w", encoding="utf-8") as fh:
        for r in merged:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    run(["src/annotate/auto_annotator.py", "apply",
         "--scored", os.path.join(INTERIM, "new_scored.csv"),
         "--decisions", ALL_DECISIONS,
         "--out", os.path.join(PROCESSED, "new_annotated.csv")])

    v1 = read_csv(P("data", "processed", "dataset_v1.csv"))
    new = read_csv(os.path.join(PROCESSED, "new_annotated.csv"))
    write_csv(os.path.join(PROCESSED, "dataset_v2.csv"), v1 + new, list(v1[0].keys()))

    run(["tools/split_extension.py",
         "--dataset", os.path.join(PROCESSED, "new_annotated.csv"),
         "--v1-splits", P("data", "processed", "splits"),
         "--outdir", os.path.join(PROCESSED, "splits"),
         "--report", os.path.join(PROCESSED, "split_extension_report.json")])

    rows = read_csv(os.path.join(PROCESSED, "dataset_v2.csv"))
    split_of = {}
    for name in ("train", "dev", "test"):
        for r in read_csv(os.path.join(PROCESSED, "splits", f"{name}.csv")):
            split_of[r["comment_id"]] = name
    for r in rows:
        r["split"] = split_of.get(r["comment_id"], "")
    write_csv(os.path.join(PROCESSED, "dataset_v2.csv"), rows, list(rows[0].keys()))

    labels = Counter(r["label"] for r in rows)
    act, oth = labels.get("1", 0), labels.get("0", 0)
    progress = P("data", "processed", "v2", "COLLECTION_PROGRESS.md")
    with io.open(progress, "w", encoding="utf-8") as fh:
        fh.write("# Collection progress toward the target\n\n")
        fh.write(f"**Updated:** {__import__('datetime').datetime.utcnow().isoformat()}Z "
                 "(regenerated by `tools/cycle_v2.py finalize`).\n\n")
        fh.write("| Target | Needed | Have | Remaining |\n|---|---:|---:|---:|\n")
        fh.write(f"| Actionable | {TARGET['actionable']:,} | {act:,} | "
                 f"{max(0, TARGET['actionable'] - act):,} |\n")
        fh.write(f"| Other | {TARGET['other']:,} | {oth:,} | "
                 f"{max(0, TARGET['other'] - oth):,} |\n\n")
        fh.write(f"Measured from `data/processed/v2/dataset_v2.csv` ({len(rows):,} rows). "
                 "v1 rows are preserved unchanged; no row is counted before it is "
                 "cleaned and labelled.\n")
    print(f"dataset_v2 {len(rows)} rows | actionable {act} | other {oth} | "
          f"remaining {max(0, TARGET['actionable']-act)}/{max(0, TARGET['other']-oth)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("cmd", choices=["prepare", "finalize", "append"])
    args = ap.parse_args(argv)
    if args.cmd == "append":
        append_raw_to_interim()
        return 0
    if args.cmd == "prepare":
        append_raw_to_interim()
        prepare()
        return 0
    finalize()
    return 0


if __name__ == "__main__":
    sys.exit(main())
