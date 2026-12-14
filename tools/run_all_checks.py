"""
run_all_checks.py — one deterministic command for all v2 evidence.

Runs every generator, validator and test in a fixed order, captures exit status and
output, then verifies the v2 manifest checksums. The log is written to
data/provenance/checks_log.json (provenance, not inside the package, so packaging
checksums stay stable).

    python tools/run_all_checks.py

Exit status is 1 if any step fails. No human decision or approval is inferred.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)

# Order matters: generators first, validators next, package build after the
# reports are final, then a second validator run (same output bytes) and a
# read-only checksum verification.
STEPS = [
    ("mandates", [sys.executable, "tools/build_mandate_registry.py"]),
    ("routing", [sys.executable, "src/annotate/routing.py"]),
    ("blind_export", [sys.executable, "src/annotate/review_workflow.py", "export"]),
    ("agreement", [sys.executable, "src/annotate/review_workflow.py", "agreement"]),
    ("adjudication_export", [sys.executable, "src/annotate/review_workflow.py", "adjudication"]),
    ("merge", [sys.executable, "src/annotate/review_workflow.py", "merge"]),
    ("collection_audit", [sys.executable, "tools/collection_audit.py"]),
    ("dataset_report", [sys.executable, "tools/build_dataset_report.py"]),
    ("privacy_audit", [sys.executable, "tools/privacy_audit.py"]),
    ("cue_examples", [sys.executable, "tools/cue_examples.py"]),
    ("negative_audit", [sys.executable, "tools/negative_audit.py"]),
    ("build_check", [sys.executable, "tools/build_v2_release.py", "--check"]),
    ("validate_v1", [sys.executable, "tools/validate_dataset.py"]),
    ("validate_v2_first", [sys.executable, "tools/validate_v2.py"]),
    ("build_package", [sys.executable, "tools/build_v2_release.py", "--build"]),
    ("validate_v2_final", [sys.executable, "tools/validate_v2.py"]),
    ("tests", [sys.executable, "tests/run_all.py"]),
]


def checksum_check():
    manifest_path = P("data", "final", "v2", "MANIFEST.json")
    if not os.path.exists(manifest_path):
        return 1, ["MANIFEST.json missing"]
    with open(manifest_path, encoding="utf-8") as fh:
        man = json.load(fh)
    bad = []
    for f in man.get("files", []):
        path = P("data", "final", "v2", *f["packaged_as"].split("/"))
        if not os.path.exists(path):
            bad.append(f"missing: {f['packaged_as']}")
            continue
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(65536), b""):
                h.update(block)
        if h.hexdigest() != f["sha256"]:
            bad.append(f"checksum drift: {f['packaged_as']}")
    return (1 if bad else 0), bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--log", default=P("data", "provenance", "checks_log.json"))
    args = ap.parse_args(argv)

    results = []
    all_ok = True
    for name, cmd in STEPS:
        started = time.time()
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        ok = proc.returncode == 0
        all_ok &= ok
        results.append({
            "name": name, "command": " ".join(cmd), "exit_code": proc.returncode,
            "ok": ok, "seconds": round(time.time() - started, 2),
            "stdout": proc.stdout[-6000:], "stderr": proc.stderr[-2000:],
        })
        print(f"[{'PASS' if ok else 'FAIL'}] {name} (exit {proc.returncode})")

    cs_rc, problems = checksum_check()
    all_ok &= cs_rc == 0
    results.append({"name": "manifest_checksums", "command": "tools/run_all_checks.py",
                    "exit_code": cs_rc, "ok": cs_rc == 0, "problems": problems})
    print(f"[{'PASS' if cs_rc == 0 else 'FAIL'}] manifest_checksums "
          f"({len(problems)} problems)")

    log = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "runner": "tools/run_all_checks.py",
        "all_ok": all_ok,
        "n_steps": len(results),
        "n_failed": sum(1 for r in results if not r["ok"]),
        "steps": results,
        "note": ("Exit status covers technical checks only. Human review, adviser "
                 "approval and mandate verification remain externally blocked; no "
                 "approval is inferred by this runner."),
    }
    os.makedirs(os.path.dirname(args.log) or ".", exist_ok=True)
    with open(args.log, "w", encoding="utf-8") as fh:
        json.dump(log, fh, indent=2, ensure_ascii=False)
    print(f"log -> {args.log}")
    print("ALL CHECKS PASSED" if all_ok else f"{log['n_failed']} CHECK(S) FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
