#!/usr/bin/env python3
"""Reconcile published test totals from a data file. Fails closed on malformed,
duplicate or inconsistent records. Missing data is a failure, never a pass."""
from __future__ import annotations

import json
import sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
DATA = V / "registry" / "test_totals.json"


def main() -> int:
    if not DATA.exists():
        print(json.dumps({"result": "BROKEN", "problems": ["missing registry/test_totals.json"]}))
        return 1
    try:
        doc = json.loads(DATA.read_text())
        figures = doc["figures"]
    except (ValueError, KeyError) as e:
        print(json.dumps({"result": "BROKEN", "problems": [f"malformed data: {e}"]}))
        return 1
    problems = []
    names = [f.get("name") for f in figures]
    if len(names) != len(set(names)):
        problems.append("duplicate figure names")
    for f in figures:
        for k in ("name", "collected", "passed", "failed", "errors", "skipped", "xfail"):
            if k not in f:
                problems.append(f"{f.get('name','?')}: missing {k}")
        if problems and "missing" in problems[-1]:
            continue
        total = f["passed"] + f["skipped"] + f["xfail"]
        if total != f["collected"]:
            problems.append(f"{f['name']}: {f['passed']}+{f['skipped']}+{f['xfail']}={total} != {f['collected']}")
        if f["failed"] != 0 or f["errors"] != 0:
            problems.append(f"{f['name']}: non-zero failed/errors")
        for k in ("collected", "passed", "failed", "errors", "skipped", "xfail"):
            if not isinstance(f[k], int) or isinstance(f[k], bool):
                problems.append(f"{f['name']}: {k} not an integer")
    out = {"result": "BROKEN" if problems else "RECONCILED",
           "figures": names, "problems": problems}
    print(json.dumps(out, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
