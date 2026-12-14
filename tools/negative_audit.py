"""
negative_audit.py — screen ALL 1,375 v1 'other' rows for possible missed positives.

GOAL 7 asks that the 1,375 negative labels be examined for missed positives, not
only the cue-rich cases. The blind review batch samples 300 of them; this tool
adds a deterministic, model-assisted screen over every negative row.

This is TRIAGE, not a relabel. The engine's hardcoded confidences are review
priorities, not calibrated probabilities. Nothing here changes a v1 label. Human
review of a flagged row is required before any label change.

    python tools/negative_audit.py
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
sys.path.insert(0, P("src", "annotate"))
from auto_annotator import extract_cues, score, CONFIDENCE_THRESHOLD  # noqa: E402

DS = P("data", "processed", "dataset_v1.csv")
ID_MAP = P("data", "processed", "v2", "review_id_map.csv")
OUT = P("data", "final", "v2", "reports", "negative_audit.csv")
META = P("data", "final", "v2", "reports", "negative_audit.metadata.json")

FIELDS = ["review_id", "comment_id", "v1_label", "engine_label", "engine_confidence",
          "engine_rule", "risk", "cues", "comment_text", "post_text", "language",
          "source_page"]


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--dataset", default=DS)
    ap.add_argument("--id-map", default=ID_MAP)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--meta", default=META)
    args = ap.parse_args(argv)

    rows = read_csv(args.dataset)
    id_of = {r["comment_id"]: r["review_id"] for r in read_csv(args.id_map)}
    negatives = [r for r in rows if r.get("label") == "0"]
    out, risk_counts = [], Counter()
    by_agency, by_language = defaultdict(Counter), Counter()

    for r in negatives:
        cues = extract_cues(r.get("comment_text_norm") or r.get("comment_text") or "",
                            r.get("context_text_norm") or r.get("post_text") or "")
        s = score(cues)
        # Only engine-suggested ACTIONABLE rows are candidates for a missed
        # positive. Other suggestions agree with v1 and are not exported.
        if s.label != 1:
            risk_counts["no_actionable_signal"] += 1
            continue
        if s.confidence >= CONFIDENCE_THRESHOLD:
            risk = "high_priority"
        else:
            risk = "review_candidate"
        risk_counts[risk] += 1
        by_agency[r.get("source_page", "")][risk] += 1
        by_language[r.get("language", "")] += 1
        out.append({
            "review_id": id_of.get(r["comment_id"], ""),
            "comment_id": r["comment_id"], "v1_label": r.get("label", ""),
            "engine_label": s.label, "engine_confidence": s.confidence,
            "engine_rule": s.rule, "risk": risk,
            "cues": "; ".join((cues.request_marker[:2] + cues.action_verb[:2] +
                               cues.strong_frame[:2] + cues.action_object[:2])),
            "comment_text": r.get("comment_text", ""),
            "post_text": r.get("post_text", ""),
            "language": r.get("language", ""), "source_page": r.get("source_page", ""),
        })

    out.sort(key=lambda x: (-x["engine_confidence"], x["comment_id"]))
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with io.open(args.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)

    meta = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "tool": "tools/negative_audit.py",
        "status": "model_assisted_triage_not_a_relabel",
        "method": ("Every v1 label=0 row was scored by src/annotate/auto_annotator.py "
                   "(cue extraction + heuristic score). Only engine-actionable "
                   "suggestions are exported; confidences are triage priorities, "
                   "not calibrated probabilities."),
        "n_negatives_screened": len(negatives),
        "risk_counts": dict(risk_counts),
        "n_exported": len(out),
        "by_agency": {k: dict(v) for k, v in sorted(by_agency.items())},
        "by_language": dict(by_language),
        "label_changes": 0,
        "instruction": ("A flagged row needs independent human review before its "
                        "v1 label may change. Do not use the engine's suggestion as "
                        "ground truth; do not select test rows by model error."),
    }
    with io.open(args.meta, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)
    print(f"screened {len(negatives)} negatives -> {len(out)} flagged "
          f"({dict(risk_counts)})")
    print(f"  {args.out}\n  {args.meta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
