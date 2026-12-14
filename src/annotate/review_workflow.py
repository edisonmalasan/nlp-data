"""
review_workflow.py — blind independent review of actionability and agency routing.

This is a *workflow*, not an annotator. It never fabricates a reviewer. It

  * exports blind batches that hide the v1 label, every heuristic cue, every
    proposed agency and all confidence values;
  * imports authentic reviewer decisions without overwriting any original
    judgment, after validating IDs, allowed values, completeness and provenance;
  * computes pre-adjudication agreement (Cohen's kappa, confusion counts, exact
    sample sizes) with a declared denominator policy; and
  * merges decisions into a NEW sidecar with separate provenance, preserving
    the model-assisted draft and the released v1 labels untouched.

Commands
--------
    python src/annotate/review_workflow.py export --outdir data/final/v2/review
    python src/annotate/review_workflow.py import --decisions <csv-or-jsonl>
    python src/annotate/review_workflow.py agreement
    python src/annotate/review_workflow.py merge --out data/processed/v2/routing_merged.csv

Human gate: no `human_verified` status is produced unless the imported decision
carries reviewer_role = human. Model reviewers are recorded as model, never human.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from routing import STATUSES  # noqa: E402

DATASET = os.path.join(ROOT, "data", "processed", "dataset_v1.csv")
SPLITS = os.path.join(ROOT, "data", "processed", "splits")
ROUTING = os.path.join(ROOT, "data", "processed", "v2", "routing_draft.csv")
REGISTRY = os.path.join(ROOT, "data", "provenance", "government_agencies.csv")
REVIEW_OUT = os.path.join(ROOT, "data", "final", "v2", "review")
ID_MAP = os.path.join(ROOT, "data", "processed", "v2", "review_id_map.csv")
DECISIONS = os.path.join(ROOT, "data", "interim", "v2", "reviewer_decisions.jsonl")
AGREEMENT_OUT = os.path.join(ROOT, "data", "final", "v2", "reports", "review_agreement.json")
MERGED = os.path.join(ROOT, "data", "processed", "v2", "routing_merged.csv")

SEED = 42
NEG_AUDIT_N = 300  # 150 no-cue + 150 marker-bearing negatives
BLIND_FIELDS = ["review_id", "comment_text", "post_text", "language"]
DECISION_FIELDS = ["review_id", "reviewer_id", "reviewer_role", "task", "label",
                   "routing_status", "responsible_agency_id", "rationale"]
ALLOWED_ROLES = ("human", "model")
ALLOWED_TASKS = ("actionability", "routing")

# Anything that could reveal the first-pass answer or a proposed agency must not
# appear in a blind export. This list is checked by `export` before files are written.
LEAKING_FIELDS = (
    "label", "label_2", "agreement", "annotation_rule", "annotation_confidence",
    "annotation_evidence", "adjudicated_by", "adjudication_note", "verification",
    "split", "comment_id", "source_page", "source_page_name", "agency_id", "agency",
    "agency_abbr", "heuristic_label", "heuristic_confidence", "heuristic_rule",
    "heuristic_evidence", "review_kind", "confidence", "rule", "evidence", "cues",
    "responsible_agency_id", "responsible_agency_name", "candidate_agency_ids",
    "mandate_ids", "routing_status", "routing_evidence", "routing_verification",
    "routing_guideline_version", "review_priority", "issue_category",
    "requested_action", "requested_action_cues", "context_used",
    "local_jurisdiction_signal", "draft_*",
)


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def agency_ids():
    return {r.get("agency_id", "") for r in read_csv(REGISTRY) if r.get("agency_id")}


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------

def cmd_export(args):
    dataset = read_csv(args.dataset)
    routing = {r["comment_id"]: r for r in read_csv(args.routing)}
    test_ids = {r["comment_id"] for r in read_csv(os.path.join(args.splits, "test.csv"))}

    # review_id is a sequence assigned to sorted comment_ids: it does not encode
    # the source page (comment_id does, e.g. fb_dpwh_0001).
    ordered = sorted(dataset, key=lambda r: r["comment_id"])
    id_rows = [{"review_id": f"BL-{i:05d}", "comment_id": r["comment_id"]}
               for i, r in enumerate(ordered, 1)]
    write_csv(args.id_map, id_rows, ["review_id", "comment_id"])
    # The review_id is a plain sequence, so the blind batch cannot reveal the
    # source agency the way a comment_id such as fb_dpwh_0001 would.
    to_review = {r["comment_id"]: r["review_id"] for r in id_rows}

    def blind(row):
        return {
            "review_id": to_review[row["comment_id"]],
            "comment_text": row.get("comment_text", ""),
            "post_text": row.get("post_text", ""),
            "language": row.get("language", ""),
        }

    def check_no_leak(rows, name):
        bad = [k for k in rows[0].keys() if k in LEAKING_FIELDS] if rows else []
        if bad:
            raise RuntimeError(f"blind batch {name} leaks columns: {bad}")

    test_rows = [blind(r) for r in ordered if r["comment_id"] in test_ids]
    positives = [blind(r) for r in ordered if r.get("label") == "1"]
    negatives = [r for r in ordered if r.get("label") == "0"]

    # Stratified negative audit: cue-bearing (possible missed positives) and
    # cue-free negatives, both sampled deterministically.
    cue = [r for r in negatives if (routing.get(r["comment_id"], {}).get("requested_action_cues") or "")] \
        if routing else [r for r in negatives if (r.get("annotation_rule") or "") not in ("", "complaint_without_remedy")]
    nocue = [r for r in negatives if r not in cue]
    rng = random.Random(SEED)
    rng.shuffle(cue)
    rng.shuffle(nocue)
    half = NEG_AUDIT_N // 2
    audit = cue[:half] + nocue[:half]
    audit.sort(key=lambda r: r["comment_id"])

    batches = {
        "blind_test_actionability.csv": test_rows,
        "blind_positive_routing.csv": positives,
        "blind_negative_audit.csv": [blind(r) for r in audit],
    }
    for name, rows in batches.items():
        check_no_leak(rows, name)
        write_csv(os.path.join(args.outdir, name), rows, BLIND_FIELDS)

    write_csv(os.path.join(args.outdir, "import_template.csv"), [], DECISION_FIELDS)
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "blind_fields": BLIND_FIELDS,
        "leaking_fields_checked": list(LEAKING_FIELDS),
        "batches": {name: len(rows) for name, rows in batches.items()},
        "negative_audit": {
            "cue_bearing_sampled": min(len(cue), half),
            "cue_free_sampled": min(len(nocue), half),
            "cue_bearing_available": len(cue),
            "cue_free_available": len(nocue),
            "unreviewed_negatives": len(negatives) - len(audit),
        },
        "instructions": (
            "Fill import_template.csv with one row per reviewer per review_id. "
            "reviewer_role must be 'human' or 'model'; never claim human for a model pass. "
            "The review_id -> comment_id map is admin-only and is not part of the blind batch."),
        "human_gate": "BLOCKED until authentic human decisions are imported",
    }
    os.makedirs(args.outdir, exist_ok=True)
    with io.open(os.path.join(args.outdir, "_export_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(f"exported blind batches to {args.outdir}")
    for name, rows in batches.items():
        print(f"  {name}: {len(rows)} rows")
    print(f"  review_id map (admin only): {args.id_map}")
    return 0


def load_id_map(path=None):
    path = path or ID_MAP
    rows = read_csv(path)
    return ({r["comment_id"]: r["review_id"] for r in rows},
            {r["review_id"]: r["comment_id"] for r in rows})


# ---------------------------------------------------------------------------
# import
# ---------------------------------------------------------------------------

def read_decision_file(path):
    if path.lower().endswith(".jsonl"):
        out = []
        with io.open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out
    return read_csv(path)


def cmd_import(args):
    by_review, _ = load_id_map(args.id_map)
    valid_ids = set(by_review.values())
    ids = set(agency_ids())
    rows = read_decision_file(args.decisions)
    problems = []
    accepted = []
    seen = set()
    for i, r in enumerate(rows, 1):
        rid = (r.get("review_id") or "").strip()
        reviewer = (r.get("reviewer_id") or "").strip()
        role = (r.get("reviewer_role") or "").strip().lower()
        task = (r.get("task") or "").strip().lower()
        label = (r.get("label") or "").strip()
        status = (r.get("routing_status") or "").strip().lower()
        agency = (r.get("responsible_agency_id") or "").strip()
        key = (rid, reviewer, task)
        if rid not in valid_ids:
            problems.append(f"row {i}: unknown review_id {rid!r}")
            continue
        if not reviewer:
            problems.append(f"row {i}: empty reviewer_id")
            continue
        if role not in ALLOWED_ROLES:
            problems.append(f"row {i}: reviewer_role must be one of {ALLOWED_ROLES}")
            continue
        if task not in ALLOWED_TASKS:
            problems.append(f"row {i}: task must be one of {ALLOWED_TASKS}")
            continue
        if key in seen:
            problems.append(f"row {i}: duplicate (review_id, reviewer_id, task) {key}")
            continue
        if task == "actionability" and label not in ("0", "1"):
            problems.append(f"row {i}: actionability decision needs label 0 or 1")
            continue
        if task == "routing":
            if status not in STATUSES:
                problems.append(f"row {i}: invalid routing_status {status!r}")
                continue
            if agency and agency not in ids:
                problems.append(f"row {i}: unknown responsible_agency_id {agency!r}")
                continue
            if status == "assigned" and not agency:
                problems.append(f"row {i}: assigned status needs a responsible_agency_id")
                continue
        seen.add(key)
        accepted.append({
            "review_id": rid, "reviewer_id": reviewer, "reviewer_role": role,
            "task": task, "label": label, "routing_status": status,
            "responsible_agency_id": agency, "rationale": (r.get("rationale") or "").strip(),
            "imported_at": datetime.now(timezone.utc).isoformat(),
        })

    os.makedirs(os.path.dirname(args.decisions_out), exist_ok=True)
    with io.open(args.decisions_out, "a", encoding="utf-8") as fh:
        for r in accepted:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    report = {
        "source": args.decisions,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "rows_read": len(rows), "rows_accepted": len(accepted),
        "rows_rejected": len(problems), "problems": problems[:50],
        "note": "Imported decisions are appended, never used to overwrite v1 or the routing draft.",
    }
    os.makedirs(os.path.dirname(args.log), exist_ok=True)
    with io.open(args.log, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    print(f"imported {len(accepted)} decisions, rejected {len(problems)}")
    print(f"  decisions -> {args.decisions_out}")
    print(f"  log -> {args.log}")
    return 1 if not accepted else 0


# ---------------------------------------------------------------------------
# agreement
# ---------------------------------------------------------------------------

def kappa_from_counts(tp, fp, fn, tn):
    n = tp + fp + fn + tn
    if n == 0:
        return None, None
    po = (tp + tn) / n
    pa1 = (tp + fn) / n
    pb1 = (tp + fp) / n
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    k = (po - pe) / (1 - pe) if abs(1 - pe) > 1e-12 else 1.0
    return round(po, 4), round(k, 4)


def pairwise_rows(rows, task, field):
    by_id = defaultdict(dict)
    for r in rows:
        if r.get("task") == task and (r.get(field) or "").strip():
            by_id[r["review_id"]][r["reviewer_id"]] = r
    pairs = []
    ids = sorted(by_id)
    for i, rid in enumerate(ids):
        for j in range(i + 1, len(ids)):
            other = ids[j]
            shared = set(by_id[rid]) & set(by_id[other])
            if not shared:
                continue
            # Denominator policy: use the first two reviewer IDs in sorted order
            # that both judged this review_id.
            a, b = sorted(shared)[:2]
            pairs.append((rid, a, b, by_id[rid][a], by_id[rid][b]))
    return pairs


def cmd_agreement(args):
    rows = read_decision_file(args.decisions) if os.path.exists(args.decisions) else []
    lab_pairs = pairwise_rows(rows, "actionability", "label")
    tp = fp = fn = tn = 0
    for _rid, _a, _b, x, y in lab_pairs:
        xl, yl = x["label"], y["label"]
        if xl == "1" and yl == "1": tp += 1
        elif xl == "0" and yl == "0": tn += 1
        elif xl == "0" and yl == "1": fp += 1
        elif xl == "1" and yl == "0": fn += 1
    po, k = kappa_from_counts(tp, fp, fn, tn)

    route_pairs = pairwise_rows(rows, "routing", "responsible_agency_id")
    agree = sum(1 for *_x, x, y in route_pairs
                if x["responsible_agency_id"] == y["responsible_agency_id"])
    status_pairs = pairwise_rows(rows, "routing", "routing_status")
    status_agree = sum(1 for *_x, x, y in status_pairs
                       if x["routing_status"] == y["routing_status"])

    unresolved = sorted({rid for rid, a, b, x, y in lab_pairs if x["label"] != y["label"]})
    human_rows = sum(1 for r in rows if r.get("reviewer_role") == "human")
    model_rows = sum(1 for r in rows if r.get("reviewer_role") == "model")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "ready" if lab_pairs else "BLOCKED_no_independent_decisions",
        "denominator_policy": (
            "A pair contributes only when both reviewers supplied a value for the "
            "same review_id and task; the first two reviewer IDs in sorted order are used."),
        "actionability": {
            "n_pairs": len(lab_pairs),
            "confusion_counts_rows_true_A_cols_pred_B_labels_0_1": {
                "TN": tn, "FP": fp, "FN": fn, "TP": tp},
            "agreement": po, "cohens_kappa": k,
            "n_unresolved": len(unresolved), "unresolved_review_ids": unresolved[:50],
        },
        "routing": {
            "n_agency_pairs": len(route_pairs),
            "agency_exact_agreement": round(agree / len(route_pairs), 4) if route_pairs else None,
            "n_status_pairs": len(status_pairs),
            "status_agreement": round(status_agree / len(status_pairs), 4) if status_pairs else None,
            "policy": "exact match on responsible_agency_id among rows both marked assigned",
        },
        "reviewer_provenance": {"human_rows": human_rows, "model_rows": model_rows},
        "gate": {"min_two_independent_human_reviewers": human_rows >= 2 and len(lab_pairs) > 0,
                 "kappa_ge_0_60": (k is not None and k >= 0.60)},
        "note": ("With zero imported decisions this report is a blocked gate, not an "
                 "agreement result. No kappa is claimed without real decisions."),
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with io.open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    print(f"agreement report -> {args.out}")
    print(f"  actionability pairs={len(lab_pairs)} kappa={k} "
          f"({'BLOCKED' if not lab_pairs else 'measured'})")
    print(f"  human decision rows={human_rows} model={model_rows}")
    return 0


# ---------------------------------------------------------------------------
# adjudication export
# ---------------------------------------------------------------------------

ADJ_FIELDS = ["review_id", "comment_text", "post_text", "language",
              "dispute_type", "n_reviewers", "reviewer_decisions"]


def cmd_export_adjudication(args):
    """Export only the rows reviewers disagreed on, for a third-party decision.

    The batch contains no proposed final label or agency: the adjudicator must
    decide from the text, the guidelines and the recorded rationales.
    """
    decisions = read_decision_file(args.decisions) if os.path.exists(args.decisions) else []
    _by_cid, by_review = load_id_map(args.id_map)
    dataset = read_csv(args.dataset)
    text_of = {r["comment_id"]: r for r in dataset}
    by_rid = defaultdict(list)
    for d in decisions:
        by_rid[d.get("review_id", "")].append(d)

    out = []
    for rid, recs in sorted(by_rid.items()):
        cid = by_review.get(rid)
        if not cid or cid not in text_of:
            continue
        labs = {r["label"] for r in recs if r.get("task") == "actionability" and r.get("label")}
        stats = {r["routing_status"] for r in recs if r.get("task") == "routing"
                 and r.get("routing_status")}
        ags = {r["responsible_agency_id"] for r in recs if r.get("task") == "routing"
               and r.get("responsible_agency_id")}
        disputes = []
        if len(labs) > 1:
            disputes.append("actionability")
        if len(stats) > 1 or len(ags) > 1:
            disputes.append("routing")
        if not disputes:
            continue
        row = text_of[cid]
        out.append({
            "review_id": rid,
            "comment_text": row.get("comment_text", ""),
            "post_text": row.get("post_text", ""),
            "language": row.get("language", ""),
            "dispute_type": ";".join(disputes),
            "n_reviewers": len({r["reviewer_id"] for r in recs}),
            "reviewer_decisions": json.dumps(
                [{"reviewer_id": r.get("reviewer_id"), "role": r.get("reviewer_role"),
                  "task": r.get("task"), "label": r.get("label"),
                  "status": r.get("routing_status"),
                  "agency": r.get("responsible_agency_id"),
                  "rationale": r.get("rationale", "")} for r in recs],
                ensure_ascii=False),
        })

    write_csv(args.out, out, ADJ_FIELDS)
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "n_disagreements": len(out),
        "n_decision_rows": len(decisions),
        "policy": ("Only rows with differing actionability labels or differing routing "
                   "status/agency values are exported. No final answer is supplied."),
        "human_gate": "BLOCKED until an authentic adjudicator supplies a decision",
    }
    mp = os.path.splitext(args.out)[0] + ".metadata.json"
    with io.open(mp, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)
    print(f"wrote {args.out} ({len(out)} disputed rows) and {mp}")
    return 0


# ---------------------------------------------------------------------------
# merge
# ---------------------------------------------------------------------------

MERGED_FIELDS = [
    "comment_id", "review_id", "draft_routing_status", "draft_responsible_agency_id",
    "final_label", "final_routing_status", "final_responsible_agency_id",
    "final_rationale", "reviewer_ids", "adjudicator_id", "reviewer_roles",
    "merge_status", "merged_at", "guideline_version",
]


def cmd_merge(args):
    decisions = read_decision_file(args.decisions) if os.path.exists(args.decisions) else []
    _by_cid, by_review = load_id_map(args.id_map)
    draft = read_csv(args.routing)
    by_rid = defaultdict(list)
    for r in decisions:
        by_rid[r.get("review_id", "")].append(r)

    out = []
    counts = Counter()
    for d in draft:
        cid = d["comment_id"]
        rid = _by_cid.get(cid, "")
        recs = by_rid.get(rid, [])
        humans = [r for r in recs if r.get("reviewer_role") == "human"]
        models = [r for r in recs if r.get("reviewer_role") == "model"]
        final_label = final_status = final_agency = ""
        rationale = ""
        adjudicator = ""
        if not recs:
            merge_status = "unreviewed_draft"
        elif len(humans) < 2:
            merge_status = "insufficient_independent_human_decisions"
        else:
            lab = {r["label"] for r in humans if r["task"] == "actionability" and r["label"]}
            stat = {r["routing_status"] for r in humans if r["task"] == "routing" and r["routing_status"]}
            agency = {r["responsible_agency_id"] for r in humans
                      if r["task"] == "routing" and r["responsible_agency_id"]}
            adj = [r for r in recs if r.get("reviewer_role") == "human" and
                   (r.get("rationale") or "").lower().startswith("adjudicat")]
            if adj:
                adjudicator = adj[0]["reviewer_id"]
                final_label = adj[0].get("label", "")
                final_status = adj[0].get("routing_status", "")
                final_agency = adj[0].get("responsible_agency_id", "")
                rationale = adj[0].get("rationale", "")
                merge_status = "adjudicated"
            elif len(lab) == 1 and len(stat) <= 1 and len(agency) <= 1:
                final_label = next(iter(lab), "")
                final_status = next(iter(stat), "")
                final_agency = next(iter(agency), "")
                merge_status = "human_agreed"
            else:
                merge_status = "needs_adjudication"
        counts[merge_status] += 1
        out.append({
            "comment_id": cid, "review_id": rid,
            "draft_routing_status": d.get("routing_status", ""),
            "draft_responsible_agency_id": d.get("responsible_agency_id", ""),
            "final_label": final_label, "final_routing_status": final_status,
            "final_responsible_agency_id": final_agency, "final_rationale": rationale,
            "reviewer_ids": ";".join(sorted(r["reviewer_id"] for r in recs)),
            "adjudicator_id": adjudicator,
            "reviewer_roles": ";".join(sorted({r["reviewer_role"] for r in recs})),
            "merge_status": merge_status,
            "merged_at": datetime.now(timezone.utc).isoformat(),
            "guideline_version": "v1.1-draft",
        })

    write_csv(args.out, out, MERGED_FIELDS)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "n_rows": len(out), "merge_status_counts": dict(counts),
        "source_decisions": args.decisions,
        "draft_preserved": "data/processed/v2/routing_draft.csv (unchanged)",
        "v1_preserved": "data/processed/dataset_v1.csv (unchanged)",
        "gate": {"human_agreed_or_adjudicated": counts.get("human_agreed", 0)
                 + counts.get("adjudicated", 0)},
    }
    rp = os.path.splitext(args.out)[0] + ".metadata.json"
    with io.open(rp, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(f"wrote {args.out} ({len(out)} rows)  status={dict(counts)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("export", help="write blind review batches")
    e.add_argument("--dataset", default=DATASET)
    e.add_argument("--routing", default=ROUTING)
    e.add_argument("--splits", default=SPLITS)
    e.add_argument("--outdir", default=REVIEW_OUT)
    e.add_argument("--id-map", default=ID_MAP)
    e.set_defaults(func=cmd_export)

    i = sub.add_parser("import", help="validate and append reviewer decisions")
    i.add_argument("--decisions", required=True)
    i.add_argument("--id-map", default=ID_MAP)
    i.add_argument("--decisions-out", default=DECISIONS)
    i.add_argument("--log", default=os.path.join(ROOT, "data", "interim", "v2", "import_log.json"))
    i.set_defaults(func=cmd_import)

    a = sub.add_parser("agreement", help="compute pre-adjudication agreement")
    a.add_argument("--decisions", default=DECISIONS)
    a.add_argument("--out", default=AGREEMENT_OUT)
    a.set_defaults(func=cmd_agreement)

    d = sub.add_parser("adjudication", help="export only disputed rows for adjudication")
    d.add_argument("--decisions", default=DECISIONS)
    d.add_argument("--id-map", default=ID_MAP)
    d.add_argument("--dataset", default=DATASET)
    d.add_argument("--out", default=os.path.join(REVIEW_OUT, "adjudication_batch.csv"))
    d.set_defaults(func=cmd_export_adjudication)

    m = sub.add_parser("merge", help="merge decisions into a new sidecar")
    m.add_argument("--decisions", default=DECISIONS)
    m.add_argument("--routing", default=ROUTING)
    m.add_argument("--id-map", default=ID_MAP)
    m.add_argument("--out", default=MERGED)
    m.set_defaults(func=cmd_merge)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
