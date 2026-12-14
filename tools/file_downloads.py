"""
file_downloads.py — move browser captures out of the Downloads folder.

Captures are downloaded to the OS Downloads folder because that is the only
file channel the browser offers. This tool files every `browse_cap*.json`
and `browse_capture*.json` into data/raw/facebook/<source_page>/ and removes
the temporary `browse_test_capture*` probes. Other files in Downloads are
never touched.

    python tools/file_downloads.py
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "facebook")
PATTERNS = ("browse_cap*.json", "browse_capture*.json")
TEST_PATTERNS = ("browse_test_capture*.txt",)


def main() -> int:
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    filed, removed, skipped = [], [], []
    for pat in PATTERNS:
        for path in sorted(glob.glob(os.path.join(downloads, pat))):
            try:
                with open(path, encoding="utf-8") as fh:
                    snap = json.load(fh)
                slug = (snap.get("source_page") or "").strip()
                if not slug:
                    skipped.append((os.path.basename(path), "no source_page"))
                    continue
            except Exception as e:  # not a capture
                skipped.append((os.path.basename(path), f"unreadable: {e}"))
                continue
            dest_dir = os.path.join(RAW, slug)
            os.makedirs(dest_dir, exist_ok=True)
            dest = os.path.join(dest_dir, "browse_" + os.path.basename(path))
            if os.path.exists(dest):
                os.remove(path)
                skipped.append((os.path.basename(path), "already filed"))
            else:
                shutil.move(path, dest)
                filed.append((slug, os.path.basename(path),
                              len((snap.get("posts") or [{}])[0].get("comments") or [])))
    for pat in TEST_PATTERNS:
        for path in sorted(glob.glob(os.path.join(downloads, pat))):
            os.remove(path)
            removed.append(os.path.basename(path))

    print(f"filed {len(filed)} capture(s):")
    for slug, name, n in filed:
        print(f"  {slug:28} {n:>4} comments  {name}")
    if removed:
        print(f"removed {len(removed)} test probe(s): {', '.join(removed)}")
    if skipped:
        print(f"skipped {len(skipped)}: {skipped[:5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
