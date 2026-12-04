#!/usr/bin/env python3
"""Validate catalog dispositions. Fails closed on count mismatches, duplicates,
missing IDs, invalid statuses, or a denominator that does not sum."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

V = Path(__file__).resolve().parents[1]
VALID = {"IMPLEMENTATION_FOUND", "TEST_REFERENCE_FOUND", "TEST_EXECUTED_PASS", "TEST_EXECUTED_FAIL",
         "PARTIAL_IMPLEMENTATION", "NOT_IMPLEMENTED", "DUPLICATE", "UNRESOLVED"}
CRITICAL = {"BYZANTINE_CONSENSUS", "CRYPTOGRAPHIC_EVIDENCE", "EXECUTION_CONFINEMENT",
            "VERIFICATION_AND_ASSURANCE", "AGENT_IDENTITY_AND_CAPABILITY"}


def main() -> int:
    doc = json.loads((V / "registry" / "prompt5_catalog_dispositions.json").read_text())
    rows = doc["records"]
    denom = doc["denominator"]["catalog_total"]
    problems = []
    if len(rows) != denom:
        problems.append(f"record count {len(rows)} != denominator {denom}")
    ids = [r["way_id"] for r in rows]
    if len(ids) != len(set(ids)):
        problems.append("duplicate way_ids")
    if any(not r.get("way_id") for r in rows):
        problems.append("missing way_id")
    bad = [r["way_id"] for r in rows if r["disposition"] not in VALID]
    if bad:
        problems.append(f"invalid dispositions: {bad[:5]}")
    counts = Counter(r["disposition"] for r in rows)
    if sum(counts.values()) != denom:
        problems.append(f"disposition sum {sum(counts.values())} != {denom}")
    crit = [r for r in rows if r["domain"] in CRITICAL]
    crit_counts = Counter(r["disposition"] for r in crit)
    out = {"result": "BROKEN" if problems else "VALID",
           "denominator": denom, "totals": dict(counts),
           "totals_sum": sum(counts.values()),
           "critical_denominator": len(crit), "critical_totals": dict(crit_counts),
           "critical_sum": sum(crit_counts.values()), "problems": problems}
    print(json.dumps(out, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
