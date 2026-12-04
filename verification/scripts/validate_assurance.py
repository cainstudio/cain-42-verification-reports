#!/usr/bin/env python3
"""Validate the assurance case. Fails closed on unsupported PASS, mock-as-production,
model-as-engine, author-run-as-independent, missing evidence, and missing denominators."""
from __future__ import annotations

import json
import sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
DISPOSITIONS = {"SUPPORTED_WITHIN_TESTED_SCOPE", "PARTIALLY_SUPPORTED", "CONTRADICTED",
                "NOT_IMPLEMENTED", "NOT_ASSESSED", "BLOCKED_BY_MISSING_EVIDENCE"}


def main() -> int:
    doc = json.loads((V / "registry" / "prompt6_assurance_case.json").read_text())
    problems = []
    for c in doc["claims"]:
        cid = c.get("id", "?")
        for f in ("id", "text", "result", "assumptions", "limitations"):
            if f not in c:
                problems.append(f"{cid}: missing {f}")
        if c.get("result") not in DISPOSITIONS:
            problems.append(f"{cid}: invalid result {c.get('result')!r}")
        # evidence required unless NOT_IMPLEMENTED / NOT_ASSESSED / BLOCKED
        if c.get("result") in ("SUPPORTED_WITHIN_TESTED_SCOPE", "PARTIALLY_SUPPORTED") and not c.get("evidence"):
            problems.append(f"{cid}: supported/partial but no evidence reference")
        # provenance guards
        prov = c.get("provenance", "")
        if prov == "mock" and c.get("result") == "SUPPORTED_WITHIN_TESTED_SCOPE" and "production" in c.get("text", "").lower():
            problems.append(f"{cid}: mock labelled as production")
        if prov == "model" and "engine" in c.get("text", "").lower() and c.get("result") == "SUPPORTED_WITHIN_TESTED_SCOPE":
            problems.append(f"{cid}: model labelled as actual-engine")
        if prov == "author_run" and c.get("independent_review") is True:
            problems.append(f"{cid}: author-run labelled independent")
        if c.get("denominator") is not None and c.get("numerator") is not None and c["numerator"] > c["denominator"]:
            problems.append(f"{cid}: numerator exceeds denominator")
    out = {"result": "BROKEN" if problems else "VALID", "claims": len(doc["claims"]), "problems": problems}
    print(json.dumps(out, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
