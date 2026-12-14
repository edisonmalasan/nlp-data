"""Focused tests for the provisional v2 routing/review workflow.

    python tests/test_v2.py

Each check is independent and uses temporary files for reviewer decisions so no
synthetic judgment is ever mistaken for an authentic annotation.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "src", "annotate"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import routing
import review_workflow as rw
import validate_v2


def _read(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_mandates():
    fails = []
    mandates = routing.load_mandates()
    if len(mandates) != 47:
        fails.append(f"expected 47 mandate rows, got {len(mandates)}")
    for m in mandates:
        if m["review_status"] == "web_verified" and not m["source_url"]:
            fails.append(f"verified mandate without URL: {m['mandate_id']}")
    # A comment whose only category has no verified mandate must stay unknown.
    unverified = [m for m in mandates if m["review_status"] != "web_verified"]
    if unverified:
        row = {"comment_id": "x", "label": "1",
               "comment_text_norm": "Sana may dagdag na serbisyo sa=nan",
               "context_text_norm": ""}
        out = routing.route_comment(row, mandates)
        if out["responsible_agency_id"]:
            fails.append("unverified mandate produced an assignment")
    return fails


def test_route_examples():
    fails = []
    mandates = routing.load_mandates()
    cases = [
        ({"label": "1", "comment_text_norm": "Pakiayos ang national highway",
          "context_text_norm": ""}, "dpwh"),
        ({"label": "1", "comment_text_norm": "Dagdagan sana ang 4Ps assistance",
          "context_text_norm": ""}, "dswd"),
    ]
    for row, want in cases:
        out = routing.route_comment(row, mandates)
        if out["routing_status"] != "assigned" or out["responsible_agency_id"] != want:
            fails.append(f"expected {want}, got {out['routing_status']}/"
                         f"{out['responsible_agency_id']} for {row['comment_text_norm']}")
    # Local road must not become a national assignment.
    out = routing.route_comment({"label": "1", "comment_text_norm":
                                 "Pakiayos ang barangay road dito sa amin",
                                 "context_text_norm": ""}, mandates)
    if out["responsible_agency_id"] == "dpwh":
        fails.append("local barangay road was assigned to DPWH")
    # Non-actionable has no routing target.
    out = routing.route_comment({"label": "0", "comment_text_norm": "Salamat po",
                                 "context_text_norm": ""}, mandates)
    if out["routing_status"] != "not_applicable" or out["responsible_agency_id"]:
        fails.append("label=0 row has a routing target")
    # The disputed object-only wish stays unresolved, not a DPWH assignment.
    out = routing.route_comment({"label": "1", "comment_text_norm":
                                 "Sana maayos ang kalsada", "context_text_norm": ""},
                                mandates)
    if out["responsible_agency_id"] or out["routing_status"] == "assigned":
        fails.append("object-only wish was auto-assigned to an agency")
    return fails


def test_draft_is_not_gold():
    fails = []
    rows = _read(os.path.join(ROOT, "data", "processed", "v2", "routing_draft.csv"))
    if any(r.get("routing_verification") != "rule_assisted_unverified" for r in rows):
        fails.append("a draft row claims verified provenance")
    meta = json.load(io.open(os.path.join(ROOT, "data", "processed", "v2",
                                          "routing_draft.metadata.json"), encoding="utf-8"))
    if meta.get("human_reviewed_rows") != 0:
        fails.append("draft metadata claims human review")
    return fails


def test_blind_exports():
    fails = []
    base = os.path.join(ROOT, "data", "final", "v2", "review")
    for name in ("blind_test_actionability.csv", "blind_positive_routing.csv",
                 "blind_negative_audit.csv"):
        p = os.path.join(base, name)
        if not os.path.exists(p):
            fails.append(f"missing {name}")
            continue
        with io.open(p, encoding="utf-8", newline="") as fh:
            head = set(next(csv.reader(fh)))
        bad = head - set(rw.BLIND_FIELDS)
        if bad:
            fails.append(f"{name} leaks columns: {sorted(bad)}")
    return fails


def test_import_validation():
    fails = []
    id_map = rw.ID_MAP
    _by_cid, by_review = rw.load_id_map(id_map)
    valid_rid = sorted(by_review)[0]
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "decisions.csv")
        with io.open(src, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=rw.DECISION_FIELDS)
            w.writeheader()
            w.writerow({"review_id": "NO-SUCH-ID", "reviewer_id": "h1",
                        "reviewer_role": "human", "task": "actionability",
                        "label": "1", "routing_status": "", "responsible_agency_id": "",
                        "rationale": ""})
            w.writerow({"review_id": valid_rid, "reviewer_id": "h2",
                        "reviewer_role": "human", "task": "routing",
                        "label": "", "routing_status": "bogus",
                        "responsible_agency_id": "", "rationale": ""})
            w.writerow({"review_id": valid_rid, "reviewer_id": "h3",
                        "reviewer_role": "model", "task": "actionability",
                        "label": "1", "routing_status": "", "responsible_agency_id": "",
                        "rationale": ""})
        out = os.path.join(td, "decisions.jsonl")
        log = os.path.join(td, "log.json")
        before = hashlib.sha256(open(os.path.join(ROOT, "data", "processed",
                                                  "dataset_v1.csv"), "rb").read()).hexdigest()
        rc = rw.cmd_import(type("A", (), {"decisions": src, "id_map": id_map,
                                          "decisions_out": out, "log": log})())
        after = hashlib.sha256(open(os.path.join(ROOT, "data", "processed",
                                                 "dataset_v1.csv"), "rb").read()).hexdigest()
        rep = json.load(io.open(log, encoding="utf-8"))
        if rc != 0 or rep["rows_accepted"] != 1 or rep["rows_rejected"] != 2:
            fails.append(f"import validation wrong: {rep['rows_accepted']} accepted, "
                         f"{rep['rows_rejected']} rejected")
        if before != after:
            fails.append("import modified the released dataset")
    return fails


def test_kappa():
    fails = []
    po, k = rw.kappa_from_counts(20, 6, 2, 92)
    if abs(po - 0.9333) > 0.001 or abs(k - 0.792) > 0.01:
        fails.append(f"kappa mismatch: agreement={po} kappa={k}")
    po2, k2 = rw.kappa_from_counts(10, 0, 0, 10)
    if po2 != 1.0 or k2 != 1.0:
        fails.append(f"perfect agreement mismatch: {po2}/{k2}")
    return fails


def test_merge_preserves_sources():
    fails = []
    with tempfile.TemporaryDirectory() as td:
        dec = os.path.join(td, "d.jsonl")
        _by_cid, by_review = rw.load_id_map(rw.ID_MAP)
        valid = sorted(by_review)[:1]
        with io.open(dec, "w", encoding="utf-8") as fh:
            for rid in valid:
                for who, role in (("h1", "human"), ("h2", "human")):
                    fh.write(json.dumps({"review_id": rid, "reviewer_id": who,
                                         "reviewer_role": role, "task": "actionability",
                                         "label": "1", "routing_status": "",
                                         "responsible_agency_id": "", "rationale": ""}) + "\n")
        draft_before = hashlib.sha256(open(rw.ROUTING, "rb").read()).hexdigest()
        ds_before = hashlib.sha256(open(rw.DATASET, "rb").read()).hexdigest()
        out = os.path.join(td, "merged.csv")
        rw.cmd_merge(type("A", (), {"decisions": dec, "routing": rw.ROUTING,
                                    "id_map": rw.ID_MAP, "out": out})())
        rows = _read(out)
        if len(rows) != 1657:
            fails.append(f"merged row count {len(rows)}")
        if hashlib.sha256(open(rw.ROUTING, "rb").read()).hexdigest() != draft_before:
            fails.append("merge modified the draft")
        if hashlib.sha256(open(rw.DATASET, "rb").read()).hexdigest() != ds_before:
            fails.append("merge modified v1 dataset")
        if not any(r["merge_status"] == "human_agreed" for r in rows):
            fails.append("two agreeing human decisions were not recorded")
    return fails


def test_v1_preserved():
    fails = []
    paths = ["data/processed/dataset_v1.csv", "data/final/dataset_v1.csv",
             "data/final/MANIFEST.json", "docs/ANNOTATION_GUIDELINES.md"]
    try:
        changed = subprocess.check_output(
            ["git", "-c", "core.autocrlf=false", "diff", "--name-only", "HEAD", "--"] + paths,
            cwd=ROOT, text=True).strip()
    except Exception as e:
        return [f"git check failed: {e}"]
    if changed:
        fails.append(f"v1 artifacts changed relative to baseline: {changed}")
    return fails


def test_invalid_agency_import():
    fails = []
    _by_cid, by_review = rw.load_id_map(rw.ID_MAP)
    rid = sorted(by_review)[0]
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "d.csv")
        with io.open(src, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=rw.DECISION_FIELDS)
            w.writeheader()
            w.writerow({"review_id": rid, "reviewer_id": "h9", "reviewer_role": "human",
                        "task": "routing", "label": "", "routing_status": "assigned",
                        "responsible_agency_id": "NOT_A_REAL_AGENCY", "rationale": ""})
        out, log = os.path.join(td, "o.jsonl"), os.path.join(td, "l.json")
        rw.cmd_import(type("A", (), {"decisions": src, "id_map": rw.ID_MAP,
                                     "decisions_out": out, "log": log})())
        rep = json.load(io.open(log, encoding="utf-8"))
        if rep["rows_accepted"] != 0 or rep["rows_rejected"] != 1:
            fails.append(f"unknown agency was not rejected: {rep['problems']}")
    return fails


def test_missing_context_and_multiple():
    fails = []
    mandates = routing.load_mandates()
    # No request in the comment, rich post context: still not a routing target.
    out = routing.route_comment({"label": "0", "comment_text_norm": "Nice photo",
                                 "context_text_norm": "road repair update"}, mandates)
    if out["routing_status"] != "not_applicable":
        fails.append("post context created a routing target for label=0")
    # Bare reference with no context must not manufacture an agency.
    out = routing.route_comment({"label": "1", "comment_text_norm": "Paki-check ito",
                                 "context_text_norm": ""}, mandates)
    if out["responsible_agency_id"] or out["context_used"] == "true":
        fails.append("missing context produced an agency assignment")
    # Two verified mandates for one category -> multiple, never an arbitrary pick.
    two = [
        {"agency_id": "a1", "agency_name": "A1", "issue_categories": "roads_bridges",
         "review_status": "web_verified", "source_url": "https://example.org/a",
         "mandate_id": "M-a1", "jurisdiction": "x", "source_section": "s1"},
        {"agency_id": "a2", "agency_name": "A2", "issue_categories": "roads_bridges",
         "review_status": "web_verified", "source_url": "https://example.org/b",
         "mandate_id": "M-a2", "jurisdiction": "y", "source_section": "s2"},
    ]
    out = routing.route_comment({"label": "1", "comment_text_norm":
                                 "Ayusin ang kalsada", "context_text_norm": ""}, two)
    if out["routing_status"] != "multiple" or out["responsible_agency_id"]:
        fails.append(f"competing mandates resolved to one agency: {out['routing_status']}")
    return fails


def test_adjudication_export():
    fails = []
    _by_cid, by_review = rw.load_id_map(rw.ID_MAP)
    r1, r2 = sorted(by_review)[:2]
    with tempfile.TemporaryDirectory() as td:
        dec = os.path.join(td, "d.jsonl")
        with io.open(dec, "w", encoding="utf-8") as fh:
            for rid in (r1, r2):
                for who, lab in (("h1", "1"), ("h2", "0")):
                    fh.write(json.dumps({"review_id": rid, "reviewer_id": who,
                                         "reviewer_role": "human", "task": "actionability",
                                         "label": lab, "routing_status": "",
                                         "responsible_agency_id": "", "rationale": "test"}) + "\n")
        out = os.path.join(td, "adj.csv")
        rw.cmd_export_adjudication(type("A", (), {"decisions": dec, "id_map": rw.ID_MAP,
                                                  "dataset": rw.DATASET, "out": out})())
        rows = _read(out)
        if len(rows) != 2:
            fails.append(f"expected 2 disagreements, got {len(rows)}")
        if any(c in rows[0] for c in ("label", "final_responsible_agency_id")):
            fails.append("adjudication batch contains a final answer column")
    return fails


def test_report_and_allowlist():
    fails = []
    import build_v2_release as b
    ds = [{"label": "1", "language": "fil"}]
    routing_rows = [{"routing_status": "assigned", "responsible_agency_id": "dpwh"}]
    card = b.build_data_card(ds, routing_rows,
                             {"routing_verification": "rule_assisted_unverified",
                              "human_reviewed_rows": 0},
                             {"status": "BLOCKED", "reviewer_provenance": {"human_rows": 0}},
                             ext=[{"platform": "facebook"}, {"platform": "youtube"}])
    if "no routing coverage" not in card or "BLOCKED" not in card:
        fails.append("generated data card omits coverage/blocked-gate disclosure")
    contract = io.open(os.path.join(ROOT, "docs", "DATA_CONTRACT_v3_draft.md"),
                       encoding="utf-8").read()
    if "comment_text_norm" not in contract:
        fails.append("model-input allowlist not documented in the draft contract")
    header = list(_read(os.path.join(ROOT, "data", "processed", "dataset_v1.csv"))[0].keys())
    if "comment_text_norm" not in header or "routing_status" in header:
        fails.append("model-input field or sidecar separation wrong")
    return fails


def test_negative_audit_is_triage():
    fails = []
    meta = json.load(io.open(os.path.join(ROOT, "data", "final", "v2", "reports",
                                          "negative_audit.metadata.json"), encoding="utf-8"))
    rows = _read(os.path.join(ROOT, "data", "final", "v2", "reports", "negative_audit.csv"))
    if meta.get("n_negatives_screened") != 1375 or meta.get("label_changes") != 0:
        fails.append("negative audit does not cover all negatives without relabeling")
    if any(r.get("v1_label") != "0" for r in rows):
        fails.append("a positive row entered the negative audit")
    if any(r.get("risk") not in ("high_priority", "review_candidate") for r in rows):
        fails.append("a row was exported without an actionable engine suggestion")
    _by_cid, by_review = rw.load_id_map(rw.ID_MAP)
    if any(r.get("review_id") not in by_review for r in rows):
        fails.append("flagged row has no stable review id")
    return fails


def test_development_examples_and_unusual_sources():
    fails = []
    cue_summary = json.load(io.open(P := os.path.join(
        ROOT, "data", "final", "v2", "reports", "cue_examples.json"), encoding="utf-8"))
    if cue_summary.get("test_ids_used") != 0:
        fails.append("cue examples used the held-out test set")
    if not cue_summary.get("families", {}).get("positive_without_marker"):
        fails.append("no positive-without-marker examples recorded")
    audit = json.load(io.open(os.path.join(
        ROOT, "data", "final", "v2", "reports", "collection_audit.json"), encoding="utf-8"))
    unusual = audit.get("unusual_institutions", [])
    if not unusual:
        fails.append("no unusual-institution verification recorded")
    if any(u.get("page_governance_verdict") != "PASS" for u in unusual):
        fails.append("an unusual institution lacks a verified page verdict")
    return fails


def test_legacy_tools_untouched():
    fails = []
    legacy = ["src/annotate/auto_annotator.py", "tools/verification_sample.py",
              "tools/merge_decisions.py", "tools/pending_adjudication.py",
              "tools/build_release.py", "tests/fb_fixture.html"]
    for rel in legacy:
        try:
            current = open(os.path.join(ROOT, rel), "rb").read()
            committed = subprocess.check_output(["git", "show", "HEAD:" + rel],
                                                cwd=ROOT)
        except Exception as e:
            fails.append(f"{rel}: {e}")
            continue
        if current != committed:
            fails.append(f"{rel} changed relative to baseline")
    return fails


TESTS = [test_mandates, test_route_examples, test_draft_is_not_gold, test_blind_exports,
         test_import_validation, test_kappa, test_merge_preserves_sources, test_v1_preserved,
         test_invalid_agency_import, test_missing_context_and_multiple,
         test_adjudication_export, test_report_and_allowlist,
         test_negative_audit_is_triage,
         test_development_examples_and_unusual_sources,
         test_legacy_tools_untouched]


def run():
    fails = []
    for t in TESTS:
        try:
            r = t()
        except Exception as e:
            r = [f"{t.__name__} raised {e!r}"]
        if r:
            fails.extend(f"{t.__name__}: {x}" for x in r)
    return fails


if __name__ == "__main__":
    f = run()
    print("\n".join(f) if f else "test_v2: OK")
    raise SystemExit(1 if f else 0)
