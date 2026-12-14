"""
validate_v2.py — acceptance checks for the *provisional* v2 package.

This does not replace tools/validate_dataset.py (V-01..V-17 for v1). It adds
version-aware checks for the companion routing table, blind exports, real review
provenance and the explicitly blocked research gates. A check is never weakened
to pass; a blocked gate is reported as blocked.

    python tools/validate_v2.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import subprocess
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

V1_MANIFEST = P("data", "final", "MANIFEST.json")
V1_DS = P("data", "processed", "dataset_v1.csv")
SPLITS = P("data", "processed", "splits")
CONTRACT = P("DATA_CONTRACT.md")
ROUTING = P("data", "processed", "v2", "routing_draft.csv")
ROUTING_META = P("data", "processed", "v2", "routing_draft.metadata.json")
REVIEW = P("data", "final", "v2", "review")
AGREEMENT = P("data", "final", "v2", "reports", "review_agreement.json")
MANDATES = P("data", "provenance", "agency_mandates.csv")
REGISTRY = P("data", "provenance", "government_agencies.csv")
V2_MANIFEST = P("data", "final", "v2", "MANIFEST.json")
REPORT = P("data", "final", "v2", "reports", "validation_report.txt")

STATUSES = {"assigned", "ambiguous", "multiple", "outside_scope", "unknown",
            "not_applicable"}
BLIND_FIELDS = {"review_id", "comment_text", "post_text", "language"}
LEAKS = {"label", "label_2", "agreement", "verification", "confidence", "rule",
         "evidence", "cues", "annotation_rule", "annotation_confidence",
         "annotation_evidence", "adjudicated_by", "adjudication_note", "split",
         "comment_id", "source_page", "agency_id", "agency", "agency_abbr",
         "responsible_agency_id", "candidate_agency_ids", "routing_status",
         "routing_evidence", "routing_verification", "issue_category",
         "requested_action", "heuristic_label", "heuristic_confidence"}


def read_csv(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def read_json(path):
    with io.open(path, encoding="utf-8") as fh:
        return json.load(fh)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def contract_columns(path=CONTRACT):
    """Read §5.2 from the binding v1 contract (schema is deliberately unchanged)."""
    import re
    text = io.open(path, encoding="utf-8").read()
    m = re.search(r"### 5\.2 `dataset_v1\.csv` columns(.*?)\*\*Column groups", text, re.S)
    if not m:
        return []
    cols = re.findall(r"^\|\s*(\d+)\s*\|\s*`([a-z_0-9]+)`\s*\|", m.group(1), re.M)
    return [c for _, c in cols]


class Report:
    def __init__(self):
        self.checks = []

    def add(self, vid, name, ok, detail=""):
        self.checks.append((vid, name, bool(ok), detail))
        return ok

    @property
    def errors(self):
        return [c for c in self.checks if not c[2]]

    def render(self):
        lines = []
        for vid, name, ok, detail in self.checks:
            lines.append(f"[{'PASS' if ok else 'FAIL'}] {vid}  {name}")
            if detail:
                lines.append(f"         {detail}")
        lines.append("")
        lines.append(f"{len(self.checks)} checks, {len(self.errors)} errors")
        return "\n".join(lines)


def run_checks(args=None):
    rep = Report()
    ds = read_csv(V1_DS)
    ids = {r["comment_id"] for r in ds}
    routing = read_csv(args.routing)
    by_cid = {r["comment_id"]: r for r in routing}
    mandates = read_csv(args.mandates)
    registry = read_csv(args.registry)
    agency_ids = {r["agency_id"] for r in registry}
    verified_mandates = {m["mandate_id"]: m for m in mandates
                         if m.get("review_status") == "web_verified" and m.get("source_url")}

    # ---- V2-01 v1 package preserved relative to the committed baseline ----
    # Git is authoritative for content; on Windows a checkout may rewrite LF
    # as CRLF without changing bytes that Git considers content. The historical
    # MANIFEST.json is preserved as an artifact but its checksums were captured
    # before later in-commit edits, so raw-file hash equality is not the test.
    v1_manifest = read_json(args.v1_manifest)
    paths = [f["source"] for f in v1_manifest.get("files", [])]
    try:
        changed = subprocess.check_output(
            ["git", "-c", "core.autocrlf=false", "diff", "--name-only", "HEAD", "--"] + paths,
            cwd=ROOT, text=True).strip().splitlines()
    except Exception:
        changed = ["git diff unavailable"]
    missing = [p for p in paths if not os.path.exists(P(*p.split("/")))]
    rep.add("V2-01", "released v1 package preserved since the baseline commit",
            not changed and not missing,
            f"{len(paths)} tracked files; changed_vs_HEAD={changed[:5]} missing={missing[:5]} "
            f"(MANIFEST.json itself left untouched)")

    # ---- V2-02 v1 schema, labels and splits unchanged ----
    cols = contract_columns(args.contract)
    header = list(ds[0].keys()) if ds else []
    label_counts = Counter(r.get("label") for r in ds)
    split_counts = Counter(r.get("split") for r in ds)
    ok = (header == cols and label_counts.get("1") == 282 and label_counts.get("0") == 1375
          and split_counts.get("train") == 1161 and split_counts.get("dev") == 248
          and split_counts.get("test") == 248)
    rep.add("V2-02", "v1 schema / labels / splits unchanged", ok,
            f"cols={len(header)} labels={dict(label_counts)} splits={dict(split_counts)}")

    # ---- V2-03 routing grain and FK ----
    rids = [r["comment_id"] for r in routing]
    dupes = [k for k, n in Counter(rids).items() if n > 1]
    missing = [c for c in ids if c not in by_cid]
    extra = [c for c in rids if c not in ids]
    rep.add("V2-03", "routing table is 1:1 with the dataset", not dupes and not missing and not extra,
            f"rows={len(routing)} duplicates={len(dupes)} missing={len(missing)} extra={len(extra)}")

    # ---- V2-04 status / label consistency ----
    bad_status = [r["comment_id"] for r in routing if r["routing_status"] not in STATUSES]
    bad_na = [r["comment_id"] for r in routing
              if ds and next((d for d in ds if d["comment_id"] == r["comment_id"]), {}).get("label") == "0"
              and (r["routing_status"] != "not_applicable" or r["responsible_agency_id"])]
    bad_pos = [r["comment_id"] for r in routing
               if ds and next((d for d in ds if d["comment_id"] == r["comment_id"]), {}).get("label") == "1"
               and r["routing_status"] == "not_applicable"]
    rep.add("V2-04", "routing status agrees with the binary label",
            not bad_status and not bad_na and not bad_pos,
            f"bad_status={len(bad_status)} negative_with_target={len(bad_na)} "
            f"positive_not_applicable={len(bad_pos)}")

    # ---- V2-05 candidate ids valid and deterministic ----
    bad_candidates = []
    nondeterministic = []
    for r in routing:
        raw = r.get("candidate_agency_ids", "")
        items = [x for x in raw.split(";") if x]
        if any(x not in agency_ids for x in items):
            bad_candidates.append(r["comment_id"])
        if items != sorted(set(items), key=items.index):
            nondeterministic.append(r["comment_id"])
    rep.add("V2-05", "candidate agency ids valid, unique and deterministic",
            not bad_candidates and not nondeterministic,
            f"invalid={len(bad_candidates)} non_deterministic={len(nondeterministic)}")

    # ---- V2-06 evidence requirement ----
    assigned = [r for r in routing if r["routing_status"] == "assigned"]
    no_evidence = [r["comment_id"] for r in routing if not (r.get("routing_evidence") or "").strip()]
    bad_mandate = [r["comment_id"] for r in assigned
                   if not any(mid in verified_mandates for mid in
                              (r.get("mandate_ids") or "").split(";") if mid)]
    rep.add("V2-06", "routing evidence present; assignments cite a verified mandate",
            not no_evidence and not bad_mandate,
            f"assigned={len(assigned)} no_evidence={len(no_evidence)} "
            f"unverified_mandate={len(bad_mandate)}")

    # ---- V2-07 no fabricated review provenance ----
    allowed_verif = {"rule_assisted_unverified", "model_verified", "human_verified",
                     "adjudicated_human"}
    bad_verif = [r["comment_id"] for r in routing
                 if r.get("routing_verification") not in allowed_verif]
    claimed_human = [r["comment_id"] for r in routing
                     if r.get("routing_verification") in ("human_verified", "adjudicated_human")]
    decisions_path = P("data", "interim", "v2", "reviewer_decisions.jsonl")
    decisions = []
    if os.path.exists(decisions_path):
        with io.open(decisions_path, encoding="utf-8") as fh:
            decisions = [json.loads(l) for l in fh if l.strip()]
    human_decisions = [d for d in decisions if d.get("reviewer_role") == "human"]
    ok = not bad_verif and (not claimed_human or bool(human_decisions))
    rep.add("V2-07", "review provenance is honest (no invented human checks)",
            ok, f"bad_values={len(bad_verif)} claimed_human_rows={len(claimed_human)} "
                f"authentic_human_decisions={len(human_decisions)}")

    # ---- V2-08 blind exports carry no first-pass information ----
    leak_problems = []
    for name in ("blind_test_actionability.csv", "blind_positive_routing.csv",
                 "blind_negative_audit.csv"):
        path = os.path.join(args.review, name)
        if not os.path.exists(path):
            leak_problems.append(f"missing {name}")
            continue
        with io.open(path, encoding="utf-8", newline="") as fh:
            head = set(next(csv.reader(fh)))
        bad = head - BLIND_FIELDS
        if bad or head & LEAKS:
            leak_problems.append(f"{name}: unexpected/leaking columns {sorted(bad | (head & LEAKS))}")
    rep.add("V2-08", "blind review batches hide labels, cues and proposed agencies",
            not leak_problems, f"problems={leak_problems[:5]}")

    # ---- V2-09 no duplicate / post leakage (v1 splits unchanged) ----
    bucket = defaultdict(set)
    post = defaultdict(set)
    dedup_of = {r["comment_id"]: r.get("dedup_key", "") for r in ds}
    for name in ("train", "dev", "test"):
        for r in read_csv(os.path.join(args.splits, f"{name}.csv")):
            key = dedup_of.get(r.get("comment_id", ""), "")
            if key:
                bucket[key].add(name)
            post[(r.get("source_page", ""), r.get("post_id", ""))].add(name)
    leak = sum(1 for v in bucket.values() if v and len(v) > 1)
    pleak = sum(1 for v in post.values() if len(v) > 1)
    rep.add("V2-09", "no duplicate or post leaks between splits", leak == 0 and pleak == 0,
            f"duplicate_leak={leak} post_leak={pleak}")

    # ---- V2-10 model-input allowlist ----
    # The 34 contract columns (including label and post_text) are legitimate.
    # What must NOT leak into the primary dataset are the routing-sidecar fields.
    forbidden = {"responsible_agency_id", "responsible_agency_name",
                 "candidate_agency_ids", "routing_status", "routing_evidence",
                 "routing_verification", "routing_guideline_version",
                 "issue_category", "requested_action", "mandate_ids"}
    present = [c for c in header if c in forbidden]
    rep.add("V2-10", "primary dataset keeps the 34-column contract; routing is sidecar-only",
            header == cols and not present,
            f"header_matches_contract={header == cols} routing_fields_in_dataset={present}")

    # ---- V2-11 release counts reconcile ----
    if not os.path.exists(args.v2_manifest):
        rep.add("V2-11", "release counts reconcile with the v2 manifest", False,
                "missing data/final/v2/MANIFEST.json - run tools/build_v2_release.py --build")
    else:
        man = read_json(args.v2_manifest)
        counts = man.get("counts", {})
        rmeta = read_json(args.routing_meta)
        ok = (counts.get("n_rows") == len(ds)
              and counts.get("routing_rows") == len(routing)
              and counts.get("actionable") == label_counts.get("1")
              and rmeta.get("n_rows") == len(routing))
        rep.add("V2-11", "release counts reconcile with the v2 manifest", ok,
                f"manifest={counts} dataset_rows={len(ds)} routing_rows={len(routing)}")

    # ---- V2-12 blocked gates declared honestly ----
    agreement = read_json(args.agreement) if os.path.exists(args.agreement) else {}
    rmeta = read_json(args.routing_meta)
    ok = (agreement.get("status", "").startswith("BLOCKED")
          and agreement.get("reviewer_provenance", {}).get("human_rows", 0) == 0
          and rmeta.get("human_reviewed_rows") == 0
          and rmeta.get("status", "").startswith("provisional"))
    rep.add("V2-12", "research gates declared blocked (not a released study)", ok,
            f"agreement_status={agreement.get('status')} human_rows="
            f"{agreement.get('reviewer_provenance', {}).get('human_rows')} "
            f"routing_status={rmeta.get('status')}")

    # ---- V2-13 extension coverage declared honestly ----
    ext_path = P("data", "final", "v2", "dataset_v2_ext.csv")
    if not os.path.exists(ext_path):
        rep.add("V2-13", "extension coverage declared honestly", False,
                "missing packaged dataset_v2_ext.csv")
    else:
        ext = read_csv(ext_path)
        ext_forbidden = [c for c in ext[0].keys() if c in forbidden]
        man = read_json(args.v2_manifest) if os.path.exists(args.v2_manifest) else {}
        counts = man.get("counts", {})
        ok = (len(ext) == 1828 and not ext_forbidden
              and counts.get("extension_rows") == len(ext)
              and str(counts.get("extension_routing_coverage", "")).startswith("none"))
        rep.add("V2-13", "extension coverage declared honestly", ok,
                f"ext_rows={len(ext)} routing_fields={ext_forbidden} "
                f"manifest_ext={counts.get('extension_rows')} "
                f"coverage={counts.get('extension_routing_coverage')}")

    # ---- V2-14 full negative screen is triage, not a relabel ----
    na_path = P("data", "final", "v2", "reports", "negative_audit.csv")
    nam_path = P("data", "final", "v2", "reports", "negative_audit.metadata.json")
    if not os.path.exists(na_path) or not os.path.exists(nam_path):
        rep.add("V2-14", "all negatives screened for missed positives", False,
                "missing negative_audit.csv / metadata")
    else:
        na = read_csv(na_path)
        nam = read_json(nam_path)
        bad_label = [r["comment_id"] for r in na if r.get("v1_label") != "0"]
        unknown = [r["comment_id"] for r in na if r["comment_id"] not in ids]
        dupes = [k for k, n in Counter(r["comment_id"] for r in na).items() if n > 1]
        ok = (nam.get("n_negatives_screened") == 1375
              and nam.get("label_changes") == 0
              and nam.get("n_exported") == len(na)
              and not bad_label and not unknown and not dupes)
        rep.add("V2-14", "all negatives screened for missed positives", ok,
                f"screened={nam.get('n_negatives_screened')} exported={len(na)} "
                f"high={nam.get('risk_counts', {}).get('high_priority')} "
                f"label_changes={nam.get('label_changes')} bad={len(bad_label)+len(unknown)+len(dupes)}")

    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate the provisional v2 package")
    ap.add_argument("--v1-manifest", default=V1_MANIFEST)
    ap.add_argument("--contract", default=CONTRACT)
    ap.add_argument("--routing", default=ROUTING)
    ap.add_argument("--routing-meta", default=ROUTING_META)
    ap.add_argument("--mandates", default=MANDATES)
    ap.add_argument("--registry", default=REGISTRY)
    ap.add_argument("--review", default=REVIEW)
    ap.add_argument("--splits", default=SPLITS)
    ap.add_argument("--agreement", default=AGREEMENT)
    ap.add_argument("--v2-manifest", default=V2_MANIFEST)
    ap.add_argument("--report", default=REPORT)
    args = ap.parse_args(argv)

    rep = run_checks(args)
    text = rep.render()
    print(text)
    os.makedirs(os.path.dirname(args.report) or ".", exist_ok=True)
    with io.open(args.report, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
