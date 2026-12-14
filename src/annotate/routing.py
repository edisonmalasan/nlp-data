"""
routing.py — DRAFT responsible-agency annotation (Task B).

This module does NOT decide a gold agency label. It produces a deterministic,
evidence-bearing *draft* from the comment text and the checked mandate registry,
so a human reviewer can start from a traceable proposal rather than a blank page.

Hard rules:

  1. The source page / agency_id of the post is NEVER used as evidence of
     responsibility. Only the comment's requested action + a checked mandate count.
  2. An agency is assignable only when its mandate row is `web_verified`, has a
     non-empty source_url, and the comment matches that mandate's scope.
  3. A local/LGU matter is `outside_scope`, not an invented national agency.
  4. Competing or unverified alternatives stay `multiple` / `unknown` /
     `ambiguous`. Nothing is resolved to make a multiclass target convenient.
  5. `routing_verification` is `rule_assisted_unverified` for every row until an
     authentic human decision is imported by review_workflow.py.

Usage
-----
    python src/annotate/routing.py \\
        --dataset data/processed/dataset_v1.csv \\
        --mandates data/provenance/agency_mandates.csv \\
        --out data/processed/v2/routing_draft.csv \\
        --report data/processed/v2/routing_draft.metadata.json
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auto_annotator import extract_cues, normalise  # reused cue extraction

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_MANDATES = os.path.join(ROOT, "data", "provenance", "agency_mandates.csv")

GUIDELINE_VERSION = "v1.1-draft"
DRAFT_VERIFICATION = "rule_assisted_unverified"

# A `paki-VERB` imperative ("Pakiayos ang tulay") carries its own action; the
# prefix is not being used as a bare politeness marker here, and this only
# applies to rows the binary annotator already marked actionable.
PAKI_ACTION_RE = re.compile(
    r"\bpaki(?:ayos|ayusin|linis|labas|bigay|check|tingin|punta|sagot|"
    r"tulong|abot|lagay|patay|bukas|sulat)\b")

STATUSES = ("assigned", "ambiguous", "multiple", "outside_scope", "unknown",
            "not_applicable")

ROUTING_FIELDS = [
    "comment_id", "requested_action", "issue_category", "requested_action_cues",
    "responsible_agency_id", "responsible_agency_name", "candidate_agency_ids",
    "routing_status", "routing_evidence", "mandate_ids", "context_used",
    "local_jurisdiction_signal", "routing_verification", "routing_guideline_version",
    "review_priority",
]

# Controlled issue categories. A category is evidence about the *concern*, never a
# substitute for agency identity. The vocabulary is intentionally small and shared
# with agency_mandates.csv.
CATEGORY_SIGNALS = {
    "roads_bridges": [
        "kalsada", "kalye", "daan", "tulay", "bridge", "road", "sidewalk", "lubak",
        "highway", "patiis", "c6", "edsa", "street", "bumps", "median", "drainage",
    ],
    "water_drainage_flood": [
        "drain", "kanal", "tubig", "baha", "flood", "water pipe", "poso", "sewer",
        "water supply", "drainage", "bagyo",
    ],
    "waste_sanitation": [
        "basura", "garbage", "trash", "waste", "landfill", "kalinisan", "sanitation",
        "tapon", "sewage",
    ],
    "basic_education": [
        "eskwela", "school", "classroom", "klase", "teacher", "guro", "mag-aaral",
        "student", "enrollment", "modules", "homework", "scholarship", "moe", "deped",
    ],
    "public_health": [
        "hospital", "ospital", "doctor", "nurse", "gamot", "medicine", "vaccine",
        "bakuna", "hpv", "clinic", "checkup", "sakit", "health center", "mental health",
    ],
    "notifiable_disease_reporting": [
        "notifiable", "reporting", "dengue", "covid", "outbreak", "rabies",
        "disease surveillance", "ipag-ulat", "i-report", "report ang sakit",
    ],
    "health_insurance": [
        "philhealth", "premium", "benefit", "claim", "member", "membership", "yakap",
        "insurance", "id number", "beneficiary",
    ],
    "food_drug_safety": [
        "fda", "food", "drug", "vaccine approval", "supplement", "food product",
        "certificate of product registration", "cosmetic",
    ],
    "social_welfare": [
        "4ps", "pantawid", "ayuda", "cash grant", "beneficiary", "social welfare",
        "dswd", "livelihood assistance", "ulift", "uplift",
    ],
    "consumer_trade": [
        "shopee", "seller", "consumer", "defective item", "refund", "parcel",
        "business name", "store", "online seller", "trade", "dti", "fake product",
    ],
    "tax_revenue": [
        "bir", "tax", "filing", "deadline", "receipt", "resibo", "tax form",
        "internal revenue",
    ],
    "fire_emergency": [
        "fire truck", "firetruck", "fire hydrant", "fire protection", "fire station",
        "sunog", "bombero", "fire safety", "fire prevention",
    ],
    "disaster_management": [
        "ndrrmc", "disaster", "calamity", "evacuation", "relief", "bagyo", "lindol",
        "kalamidad", "flood control",
    ],
    "environmental_management": [
        "illegal discharge", "pollution", "emission", "waste water", "denr", "emb",
        "mining", "forest",
    ],
    "geohazard_monitoring": [
        "phivolcs", "volcano", "bulkan", "earthquake", "lindol", "magnitude",
        "bulusan", "mayon",
    ],
    "professional_licensure": [
        "prc", "license", "licensure", "board exam", "professional id", "oath taking",
        "renewal of license",
    ],
    "identity_immigration": [
        "passport", "nbi", "immigration", "visa", "birth certificate", "clearance",
        "identification", "id application",
    ],
    "central_banking": [
        "bsp", "bangko sentral", "bank", "currency", "circular", "atm", "bank transfer",
    ],
    "gaming": ["pagcor", "casino", "gambling", "slot machine", "win ph"],
    "culture_museum": [
        "museum", "museo", "exhibit", "artifact", "national museum", "gallery",
    ],
    "agriculture_livelihood": [
        "mag-alsa", "pork", "hog", "binhi", "pataba", "farm", "agriculture",
        "livestock", "importation", "fisher", "kalsada sa bukid",
    ],
    "weather_forecasting": [
        "pagasa", "weather", "ulan", "rainfall", "typhoon", "bagyo", "forecast",
    ],
    "transport_traffic": [
        "traffic", "jeepney", "bus", "terminal", "lrta", "train", "rail", "transport",
    ],
    "local_government": [
        "lgus", "lgu", "barangay", "brgy", "munisipyo", "municipal", "city hall",
        "tanod", "mayor", "local government",
    ],
    "public_safety": [
        "police", "pulis", "crime", "security guard", "violence", "threat", "drug",
    ],
    "governance_transparency": [
        "transparency", "resibo", "receipt", "coa", "report", "fund", "budget",
        "corruption", "fakenews",
    ],
}

# Signals that push a roads/water request toward local (LGU) jurisdiction.
LOCAL_ONLY_SIGNALS = [
    "barangay road", "brgy road", "barangay kalsada", "local road", "city road",
    "municipal road", "sa amin", "dito sa amin", "sa barangay", "sa brgy",
    "sitio", "purok", "tanod", "city hall", "munisipyo",
]
# Signals that establish a national responsibility despite a local mention.
NATIONAL_SIGNALS = [
    "national road", "national highway", "dpwh", "department of public works",
    "4ps", "pantawid", "philhealth", "bir", "prc", "fda", "bfp", "ndrrmc",
    "national museum", "bangko sentral", "bsp circular", "dti", "deped",
]

# Categories whose verified mandate must not be assigned when locality is the
# only evidence. These are reported, never silently mapped to a national agency.
LOCAL_EXCLUSIVE_CATEGORIES = {"roads_bridges", "water_drainage_flood",
                              "waste_sanitation", "local_government"}


def read_csv(path: str) -> list:
    with io.open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load_mandates(path: str = DEFAULT_MANDATES) -> list:
    return read_csv(path)


def mandate_index(mandates: list):
    """category -> (assignable, all) mandate rows."""
    assignable = defaultdict(list)
    all_rows = defaultdict(list)
    for m in mandates:
        url = (m.get("source_url") or "").strip()
        verified = (m.get("review_status") == "web_verified" and bool(url))
        for cat in [c.strip() for c in (m.get("issue_categories") or "").split(";") if c.strip()]:
            all_rows[cat].append(m)
            if verified:
                assignable[cat].append(m)
    return assignable, all_rows


def detect_categories(text: str, context: str):
    """Return [(category, [matched signals]), ...] ordered by evidence strength."""
    combined = f"{text} {context}".lower()
    hits = []
    for cat, needles in CATEGORY_SIGNALS.items():
        matched = [n for n in needles if n in combined]
        if matched:
            hits.append((cat, matched))
    hits.sort(key=lambda cm: (-len(cm[1]), cm[0]))
    return hits[:3]


def requested_action(cues, text: str) -> str:
    parts = []
    for group in (cues.action_verb, cues.action_object, cues.strong_frame):
        if group:
            parts.append(" ".join(group[:3]))
    if parts:
        return "; ".join(parts)[:160]
    # A short verbatim excerpt is better than an invented action name.
    return (text[:120] + ("..." if len(text) > 120 else "")) or "unspecified request"


def route_comment(row: dict, mandates: list) -> dict:
    """Produce one draft routing record for one dataset row."""
    text = normalise(row.get("comment_text_norm") or row.get("comment_text") or "")
    context = normalise(row.get("context_text_norm") or row.get("post_text") or "")
    cues = extract_cues(text, context)

    out = {k: "" for k in ROUTING_FIELDS}
    out["comment_id"] = row.get("comment_id", "")
    out["requested_action_cues"] = "; ".join(
        (cues.action_verb[:3] + cues.strong_frame[:3] + cues.action_object[:3]))
    out["routing_verification"] = DRAFT_VERIFICATION
    out["routing_guideline_version"] = GUIDELINE_VERSION

    # Non-actionable comments have no routing target at all.
    if str(row.get("label", "")).strip() != "1":
        out["routing_status"] = "not_applicable"
        out["routing_evidence"] = "label=0; no actionable request to route"
        out["review_priority"] = "none"
        return out

    out["requested_action"] = requested_action(cues, text)
    # An object-only wish ("Sana maayos ang kalsada") is the disputed class in
    # the guidelines. It must not be silently turned into a confident agency
    # assignment: the action itself is not concrete enough here.
    has_action = bool(cues.action_verb or cues.strong_frame or PAKI_ACTION_RE.search(text))
    category_hits = detect_categories(text, context)
    assignable, all_rows = mandate_index(mandates)
    combined = f"{text} {context}".lower()
    local = any(s in combined for s in LOCAL_ONLY_SIGNALS)
    national = any(s in combined for s in NATIONAL_SIGNALS)

    out["context_used"] = "true" if any(
        cat and any(n in context.lower() for n in needles)
        for cat, needles in category_hits
    ) else "false"
    out["local_jurisdiction_signal"] = "true" if local else "false"

    if not category_hits:
        out["routing_status"] = "unknown"
        out["routing_evidence"] = (
            "no controlled issue category matched the comment or its post context; "
            "requested action recorded but agency not inferred")
        out["review_priority"] = "high"
        return out

    cat, needles = category_hits[0]
    out["issue_category"] = cat

    # DILG's checked mandate is supervision of LGUs, not direct service delivery.
    # A bare "LGU / barangay / local government" concern is therefore an
    # outside-scope outcome, never an assignment to DILG.
    if cat == "local_government":
        out["routing_status"] = "outside_scope"
        out["routing_evidence"] = (
            "category=local_government; LGU jurisdiction under RA 7160; "
            "DILG supervises LGUs but does not directly provide the requested "
            "local service; not assigned")
        out["review_priority"] = "high"
        return out

    candidates = []
    for c, _ in category_hits:
        for m in all_rows.get(c, []):
            aid = m.get("agency_id", "")
            if aid and aid not in candidates:
                candidates.append(aid)

    matched_text = "; ".join(needles[:4])
    base = (f"category={cat}; matched={matched_text!r}; "
            f"local_signal={local}; national_signal={national}")

    # Local service matter with no national mandate signal -> outside scope.
    if local and not national and cat in LOCAL_EXCLUSIVE_CATEGORIES:
        out["routing_status"] = "outside_scope"
        out["routing_evidence"] = (
            base + "; local/LGU jurisdiction under RA 7160; not mapped to a national agency")
        out["review_priority"] = "high"
        return out

    if local and national and cat in LOCAL_EXCLUSIVE_CATEGORIES:
        out["routing_status"] = "ambiguous"
        out["candidate_agency_ids"] = ";".join(candidates)
        out["routing_evidence"] = (
            base + "; both local and national jurisdiction signals present; unresolved")
        out["review_priority"] = "high"
        return out

    assignable_rows = assignable.get(cat, [])
    assignable_ids = []
    for m in assignable_rows:
        aid = m.get("agency_id", "")
        if aid and aid not in assignable_ids:
            assignable_ids.append(aid)

    out["candidate_agency_ids"] = ";".join(candidates)
    out["mandate_ids"] = ";".join(dict.fromkeys(
        m.get("mandate_id", "") for m in assignable_rows if m.get("mandate_id")))

    if not has_action:
        out["routing_status"] = "ambiguous"
        out["candidate_agency_ids"] = ";".join(candidates)
        out["routing_evidence"] = (
            base + "; object-only wish with no explicit action verb or strong frame; "
            "requested action not concrete enough for an automatic assignment")
        out["review_priority"] = "high"
        return out

    if len(assignable_ids) == 1 and len(candidates) == 1:
        m = assignable_rows[0]
        out["routing_status"] = "assigned"
        out["responsible_agency_id"] = assignable_ids[0]
        out["responsible_agency_name"] = m.get("agency_name", "")
        out["routing_evidence"] = (
            base + f"; mandate={m.get('mandate_id')} "
            f"({m.get('source_section')}); scope={m.get('jurisdiction')}")
        out["review_priority"] = "normal"
    elif len(assignable_ids) > 1:
        out["routing_status"] = "multiple"
        out["routing_evidence"] = (
            base + "; multiple web_verified mandates match; co-responsibility unresolved")
        out["review_priority"] = "high"
    elif candidates:
        out["routing_status"] = "unknown"
        out["routing_evidence"] = (
            base + "; candidate agencies exist but no web_verified mandate supports "
            "assignment; requires human mandate check")
        out["review_priority"] = "high"
    else:
        out["routing_status"] = "unknown"
        out["routing_evidence"] = base + "; no mandate registry entry for this category"
        out["review_priority"] = "high"
    return out


def build_routing_table(rows: list, mandates: list) -> list:
    return [route_comment(r, mandates) for r in rows]


def write_csv(path: str, rows: list, fields: list) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Draft responsible-agency routing table")
    ap.add_argument("--dataset", default=os.path.join(ROOT, "data", "processed", "dataset_v1.csv"))
    ap.add_argument("--mandates", default=DEFAULT_MANDATES)
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "processed", "v2", "routing_draft.csv"))
    ap.add_argument("--report", default=os.path.join(ROOT, "data", "processed", "v2", "routing_draft.metadata.json"))
    args = ap.parse_args(argv)

    rows = read_csv(args.dataset)
    mandates = load_mandates(args.mandates)
    routing = build_routing_table(rows, mandates)
    write_csv(args.out, routing, ROUTING_FIELDS)

    statuses = Counter(r["routing_status"] for r in routing)
    cats = Counter(r["issue_category"] for r in routing if r["issue_category"])
    by_agency = Counter(r["responsible_agency_id"] for r in routing
                        if r["responsible_agency_id"])
    report = {
        "artifact": "routing_draft",
        "status": "provisional_draft_not_human_verified",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input_dataset": "data/processed/dataset_v1.csv",
        "mandate_registry": "data/provenance/agency_mandates.csv",
        "guideline_version": GUIDELINE_VERSION,
        "routing_verification": DRAFT_VERIFICATION,
        "human_reviewed_rows": 0,
        "method": ("deterministic cue -> issue category -> web_verified mandate match; "
                   "ambiguous, multiple and outside_scope outcomes are preserved"),
        "n_rows": len(routing),
        "n_actionable": sum(1 for r in rows if str(r.get("label", "")).strip() == "1"),
        "status_counts": dict(statuses),
        "category_counts": dict(cats.most_common()),
        "assigned_by_agency": dict(by_agency.most_common()),
        "verified_mandate_count": sum(1 for m in mandates
                                      if m.get("review_status") == "web_verified"),
        "unverified_agency_count": sum(1 for m in mandates
                                       if m.get("review_status") != "web_verified"),
        "caveat": ("These are draft proposals, not gold routing labels. No human has "
                   "reviewed them. Do not use them to train or evaluate a routing model "
                   "until review_workflow.py import/merge records authentic decisions."),
    }
    os.makedirs(os.path.dirname(args.report) or ".", exist_ok=True)
    with io.open(args.report, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    print(f"wrote {args.out} ({len(routing)} rows)")
    print(f"  statuses: {dict(statuses)}")
    print(f"  assigned to verified mandates: {sum(statuses[a] for a in ('assigned',))}")
    print(f"  report -> {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
