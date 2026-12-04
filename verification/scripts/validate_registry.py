#!/usr/bin/env python3
"""Validate the CAIN-42 verification registry. Fails closed."""
from __future__ import annotations

import json
import sys
from pathlib import Path

V = Path(__file__).resolve().parents[1]
REQUIRED = ["id", "text", "category", "type", "criticality", "origin", "affected", "evidence_required",
            "supporting_evidence", "procedure", "result", "environment", "counterevidence", "depends_on",
            "test_provenance", "reviewer", "disposition", "reason"]
DISPOSITIONS = {"VERIFIED_SOURCE", "VERIFIED_LOCAL_TEST", "VERIFIED_STAGING", "VERIFIED_PRODUCTION",
                "INDEPENDENTLY_REPRODUCED", "PARTIAL", "REPORTED_UNREPRODUCED", "CONTRADICTED",
                "NOT_ASSESSED", "NOT_IMPLEMENTED", "NOT_APPLICABLE"}


def main() -> int:
    errors = []
    claims = json.loads((V / "registry" / "claims.json").read_text())["claims"]
    ids = [c.get("id") for c in claims]
    if len(ids) != len(set(ids)):
        errors.append("duplicate claim ids")
    for c in claims:
        cid = c.get("id", "?")
        for f in REQUIRED:
            if f not in c:
                errors.append(f"{cid}: missing field {f}")
        if c.get("disposition") not in DISPOSITIONS:
            errors.append(f"{cid}: invalid disposition {c.get('disposition')!r}")
        for dep in c.get("depends_on", []):
            if dep not in ids:
                errors.append(f"{cid}: depends_on unknown claim {dep}")
        if not isinstance(c.get("supporting_evidence"), list):
            errors.append(f"{cid}: supporting_evidence must be a list")
    for name in ("products.json", "components.json", "deployments.json"):
        try:
            json.loads((V / "registry" / name).read_text())
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: {e}")
    if errors:
        print(json.dumps({"result": "INVALID", "errors": errors}, indent=2))
        return 1
    print(json.dumps({"result": "VALID", "claims": len(claims), "dispositions":
                      sorted({c["disposition"] for c in claims})}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
