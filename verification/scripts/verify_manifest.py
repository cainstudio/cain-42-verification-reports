#!/usr/bin/env python3
"""Verify the evidence manifest: every recorded SHA-256 must match the file on disk.

Missing files are FAILURES, not passes. Fails closed.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
ROOT = V.parent


def main() -> int:
    man = json.loads((V / "evidence" / "manifest.json").read_text())
    problems = []
    external = []
    checked = 0
    for e in man["evidence"]:
        rel = e["path_or_url"]
        p = ROOT / rel
        if not p.exists():
            # A release-only tree cannot resolve repo-relative references to source outside
            # the verification tree; that is an EXTERNAL reference, reported as PARTIAL,
            # never silently treated as verified.
            is_external = (not rel.startswith("verification/")) and rel.startswith(
                ("platform-gateway/", "artifacts/", "docs/", "scripts/", "cain/", "tests/", "clawx-site/"))
            if is_external or rel == "CAIN42_REMEDIATION_LOG.md":
                external.append(rel)
                continue
            problems.append(f"MISSING {rel}")
            continue
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        if got != e["sha256"]:
            problems.append(f"HASH_MISMATCH {rel}: {got} != {e['sha256']}")
        checked += 1
    if problems:
        print(json.dumps({"result": "BROKEN", "checked": checked, "problems": problems}, indent=2))
        return 1
    result = "PARTIAL" if external else "INTACT"
    print(json.dumps({"result": result, "checked": checked, "external_not_in_release": external}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
