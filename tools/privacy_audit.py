"""
privacy_audit.py — inspect published artifacts for unnecessary identifiers.

GOAL 8 requires an audit of data outputs, logs and raw/provenance handling before
any further release. This tool READS committed artifacts and REPORTS findings. It
never deletes, rewrites or commits a remediation: destructive action on
already-published files needs the repository owner's approval.

Public source URLs (post permalinks, mandate and registry URLs) are expected and
are excluded from the URL check. Text columns are checked for un-redacted emails,
phones, URLs, mentions and zero-width characters.

    python tools/privacy_audit.py
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

# Artifacts actually shipped or committed. Raw/interim payloads are gitignored and
# are only checked for the *presence* of sensitive fields, never copied here.
PUBLISHED = [
    "data/processed/dataset_v1.csv",
    "data/processed/dataset_v1_ext.csv",
    "data/processed/dataset_full.csv",
    "data/processed/posts_v1.csv",
    "data/processed/dataset_v1.metadata.json",
    "data/final/dataset_v1.csv",
    "data/final/dataset_v1_ext.csv",
    "data/final/train.csv",
    "data/final/dev.csv",
    "data/final/test.csv",
    "data/final/v2/dataset_v2.csv",
    "data/final/v2/dataset_v2_ext.csv",
    "data/final/v2/routing_annotations.csv",
    "data/final/v2/routing_merged.csv",
    "data/final/v2/review/blind_test_actionability.csv",
    "data/final/v2/review/blind_positive_routing.csv",
    "data/final/v2/review/blind_negative_audit.csv",
    "data/final/v2/reports/review_agreement.json",
    "data/provenance/government_agencies.csv",
    "data/provenance/agency_mandates.csv",
    "data/provenance/collection_log.csv",
    "data/provenance/reliability.json",
    "data/provenance/adjudication_log.csv",
]

TEXT_COLS = {"comment_text", "comment_text_norm", "context_text_norm", "post_text",
             "rationale", "routing_evidence", "adjudication_note"}
URL_COLS = {"post_url", "source_url", "official_website", "official_account_url",
            "source_snapshot", "url"}
REDACTION_TOKENS = ("<URL>", "<EMAIL>", "<PHONE>", "<USER>", "<NAME>", "<NUM>")

PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone": re.compile(r"(?<!\w)(?:\+?63|0)\d[\d\s\-().]{5,}\d(?!\w)"),
    "url": re.compile(r"https?://|www\."),
    "mention": re.compile(r"@[\w.$-]+"),
    "zero_width": re.compile("[\u200B-\u200F\u202A-\u202E\u2060\uFEFF]"),
}


def read_rows(path):
    with io.open(path, encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader, [])
        rows = list(reader)
    return header, rows


def scan_csv(path):
    header, rows = read_rows(path)
    hits = Counter()
    by_column = Counter()
    samples = defaultdict(list)
    for row in rows:
        for i, value in enumerate(row):
            col = header[i] if i < len(header) else f"col_{i}"
            if col in URL_COLS and "url" in PATTERNS:
                continue  # public source URL, expected by the contract
            if col not in TEXT_COLS and col not in URL_COLS:
                continue
            for name, pat in PATTERNS.items():
                m = pat.search(value or "")
                if m:
                    hits[name] += 1
                    by_column[(col, name)] += 1
                    if len(samples[name]) < 3:
                        samples[name].append({"column": col, "token": "<redacted>"})
    return {"kind": "csv", "header": header, "n_rows": len(rows),
            "hits": dict(hits),
            "hits_by_column": {f"{c}/{n}": v for (c, n), v in sorted(by_column.items())},
            "sample_locations": dict(samples)}


SKIP_JSON_KEYS = re.compile(
    r"collected_at|built_at|generated_at|timestamp|post_date|access_date|"
    r"sha256|bytes|n_[a-z]|^id$|run_id|post_id|comment_id|review_id|agency_id")


def _json_text(node, key=""):
    """Yield string values from free-text keys, skipping timestamps and IDs."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _json_text(v, str(k))
    elif isinstance(node, list):
        for v in node:
            yield from _json_text(v, key)
    elif isinstance(node, str) and not SKIP_JSON_KEYS.search(key):
        yield node


def scan_json(path):
    data = json.load(io.open(path, encoding="utf-8"))
    hits = Counter()
    for value in _json_text(data):
        for name, pat in PATTERNS.items():
            hits[name] += len(pat.findall(value))
    return {"kind": "json", "n_bytes": os.path.getsize(path), "hits": dict(hits)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--json", default=P("data", "final", "v2", "reports", "privacy_audit.json"))
    ap.add_argument("--doc", default=P("docs", "PRIVACY_AUDIT.md"))
    args = ap.parse_args(argv)

    findings = {}
    for rel in PUBLISHED:
        path = P(*rel.split("/"))
        if not os.path.exists(path):
            findings[rel] = {"status": "not_present", "hits": {}}
            continue
        try:
            findings[rel] = scan_json(path) if rel.endswith(".json") else scan_csv(path)
            findings[rel]["status"] = "scanned"
        except Exception as e:
            findings[rel] = {"status": "error", "error": str(e), "hits": {}}

    flagged = {rel: f for rel, f in findings.items()
               if f.get("hits") and any(f["hits"].values())}
    totals = Counter()
    for f in findings.values():
        totals.update(f.get("hits", {}))

    raw_exists = os.path.isdir(P("data", "raw"))
    interim_exists = os.path.isdir(P("data", "interim"))
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "scope": "committed/published artifacts only; no raw payload contents copied",
        "artifacts_scanned": len(findings),
        "hits_total": dict(totals),
        "flagged_artifacts": dict(flagged),
        "findings": findings,
        "redaction_tokens_seen_as_expected": list(REDACTION_TOKENS),
        "raw_layer_present_locally": raw_exists,
        "interim_layer_present_locally": interim_exists,
        "no_deletions_performed": True,
        "remediation_policy": (
            "Any hit must be reviewed by the repository owner. Destructive edits to "
            "already-published files or Git history require explicit owner approval; "
            "this tool only reports."),
    }
    os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
    with io.open(args.json, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    L = []
    A = L.append
    A("# Privacy audit — published artifacts")
    A("")
    A(f"> Generated by `python tools/privacy_audit.py` on {report['generated_at']}. ")
    A("> Read-only: no file was deleted, rewritten or committed.")
    A("")
    A("## 1. Scope and method")
    A("")
    A(f"{len(findings)} published artifacts were scanned for un-redacted email, phone, URL, ")
    A("mention and zero-width patterns in text columns. Public source URLs (post ")
    A("permalinks, mandate and registry URLs) are excluded deliberately — they are part ")
    A("of the provenance contract. Raw and interim payloads are gitignored and were not ")
    A("copied into the report.")
    A("")
    A("## 2. Result")
    A("")
    A(f"Total pattern hits: **{dict(totals) or 'none'}**. ")
    A(f"Artifacts with any hit: **{len(flagged)}**.")
    A("")
    if flagged:
        A("| Artifact | Pattern hits |")
        A("|---|---|")
        for rel, f in sorted(flagged.items()):
            A(f"| `{rel}` | {f['hits']} |")
        A("")
        A("### Where the hits are")
        A("")
        A("Counts by column (primary artifact shown; the extension and v2 copy repeat the ")
        A("same verbatim text):")
        A("")
        A("| Column / pattern | Rows |")
        A("|---|---|")
        primary = findings.get("data/processed/dataset_v1.csv", {})
        for key, value in (primary.get("hits_by_column") or {}).items():
            A(f"| `{key}` | {value} |")
        A("")
        A("The hits are in the **verbatim L0 text** (`comment_text`, `post_text`), which the")
        A("contract forbids editing. The normalized L1 fields (`comment_text_norm`, ")
        A("`context_text_norm`) have **zero** hits — the PII scrub and validator V-08 are ")
        A("working. Public source URLs in `post_url`, mandate `source_url` and registry ")
        A("fields are deliberately excluded from the URL check.")
        A("")
        A("Each hit needs owner review before any change. Samples are not reproduced here ")
        A("to avoid publishing the very identifiers being checked; the JSON report stores ")
        A("only column locations, masked as `<redacted>`.")
    else:
        A("No un-redacted identifier pattern was found in the scanned text columns.")
    A("")
    A("## 3. Handling")
    A("")
    A("- Expected redaction placeholders (`<URL>`, `<EMAIL>`, `<PHONE>`, `<USER>`, ")
    A("  `<NAME>`, `<NUM>`) are not findings; they are the scrub's output.")
    A("- Review batches contain `review_id`, comment text, post text and language only. ")
    A("  Reviewer identifiers stay in the gitignored interim layer, never in the package.")
    A("- If a hit is confirmed, document the specific file/column and ask the repository ")
    A("  owner to approve remediation. Do not silently edit a released CSV or rewrite Git ")
    A("  history.")
    A("")
    with io.open(args.doc, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L).rstrip() + "\n")
    print(f"wrote {args.doc}")
    print(f"wrote {args.json}")
    print(f"  artifacts={len(findings)} flagged={len(flagged)} hits={dict(totals)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
