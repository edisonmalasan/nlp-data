"""Per-account actionable yield of the v2 dataset (evidence for collector weighting)."""

import collections
import csv
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "processed", "v2", "dataset_v2.csv")


def main():
    rows = list(csv.DictReader(io.open(PATH, encoding="utf-8")))
    by = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        bucket = by[r["source_page"]]
        bucket[0] += 1
        if r["label"] == "1":
            bucket[1] += 1
    ranked = sorted(((k, v[0], v[1], v[1] / v[0]) for k, v in by.items() if v[0] >= 30),
                    key=lambda x: -x[3])
    print("source_page | rows | actionable | rate (accounts with >= 30 rows)")
    for k, n, act, rate in ranked:
        print("{:42} {:>5} {:>5} {:>6.1%}".format(k, n, act, rate))
    n = len(rows)
    act = sum(1 for r in rows if r["label"] == "1")
    print("overall {} rows | {} actionable | {:.1%}".format(n, act, act / n))


if __name__ == "__main__":
    main()
