#!/usr/bin/env python3
"""Verifier-assurance suite for verify_e42_v2.py.

Applies deliberate mutations to a real bundle and asserts the corrected verifier
either rejects them, or returns an explicit NOT_ESTABLISHED / UNSUPPORTED result.
The critical negative control: a bundle whose reported booleans are all true must
NOT be awarded a behavioural PASS just because the report says success.

    python3 assure_e42_verifier.py <bundle dir> [out.json]
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_e42_v2 as V  # noqa: E402


def cat(out, name):
    """Per-category counters."""
    return out["categories"][name]


def has_kind(out, category, kind):
    return cat(out, category)[kind] > 0


def run(files):
    return V.run_bundle(files).out()


def cases(base):
    f = copy.deepcopy(base)
    out = []

    def add(cid, desc, mutation, expect_kind, expect_cat, must_not_behavioural=True):
        out.append((cid, desc, mutation, expect_kind, expect_cat, must_not_behavioural))

    add("valid_positive", "the real bundle, unmutated", lambda x: None, None, None, False)

    def m_field(x):
        d = x["PLATFORM.json"]["kernel_decisions"][0]["body"]
        d["decision"] = "DENY" if d.get("decision") == "ALLOW" else "ALLOW"
    add("field_mutation", "decision body changed after signing", m_field, "fail", "SCHEMA")

    def m_removed(x):
        x["PLATFORM.json"]["receipts"][0]["body"].pop("evidence", None)
    add("removed_field", "receipt 'evidence' field removed", m_removed, "fail", "SCHEMA")

    def m_enum(x):
        x["PLATFORM.json"]["kernel_decisions"][0]["body"]["decision"] = "MAYBE"
    add("unknown_enum", "decision enum set to MAYBE", m_enum, "fail", "SCHEMA")

    def m_unknown_fixture(x):
        x["MALICIOUS.json"]["objects"].append({"class": "totally_unknown", "object": {}, "mutation": "x"})
    add("unknown_fixture_class", "fixture class not in the known set", m_unknown_fixture, "unsupported", "UNSUPPORTED")

    def m_empty(x):
        x["PLATFORM.json"]["abi_envelopes"] = []
    add("empty_arrays", "abi_envelopes emptied", m_empty, "fail", "REPORT_CONSISTENCY")

    def m_inflated(x):
        x["SECURITY_RESULTS.json"]["scenarios"] = 999999
    add("inflated_totals", "scenarios inflated to 999999", m_inflated, "fail", "REPORT_CONSISTENCY")

    def m_fake_flags(x):
        e = x["END_TO_END.json"]
        e["ok"] = True
        for s in e.get("steps", []):
            s["ok"] = False
    add("fake_success_flags", "top-level ok=true while every step is false", m_fake_flags, "fail", "REPORT_CONSISTENCY")

    def m_mismatch(x):
        x["SIGNATURE.json"]["master"]["hashes_digest"] = "0" * 64
    add("mismatched_raw_summary", "master digest replaced", m_mismatch, "fail", "SEMANTIC_RECOMPUTATION")

    def m_key(x):
        x["PLATFORM.json"]["kernel_decisions"][0]["pub"] = V.PINNED_PUBLISHER_KEY_B64
    add("replaced_signer_key", "decision public key replaced", m_key, "fail", "SCHEMA")

    def m_sig(x):
        s = list(x["PLATFORM.json"]["kernel_decisions"][0]["signature_b64"])
        s[0] = "A" if s[0] != "A" else "B"
        x["PLATFORM.json"]["kernel_decisions"][0]["signature_b64"] = "".join(s)
    add("corrupted_signature", "one signature byte changed", m_sig, "fail", "SCHEMA")

    def m_abi(x):
        env = x["PLATFORM.json"]["abi_envelopes"][0]
        env["abi_version"] = "9.9"
        env["body"]["abi"] = "9.9"
    add("unsupported_abi", "ABI version 9.9", m_abi, "unsupported", "UNSUPPORTED")

    def m_path(x):
        x["PLATFORM.json"]["auth_path"] = list(reversed(x["PLATFORM.json"]["auth_path"]))
    add("altered_auth_path", "auth_path reversed", m_path, "fail", "SCHEMA")

    def m_auth(x):
        x["PLATFORM.json"]["receipts"][0]["body"]["authority"] = "ADMIN-ALL-SUPERUSER"
    add("fabricated_authority", "authority set to a non-empty string", m_auth, "not_established", "UNSUPPORTED")

    def m_false_report(x):
        x["SECURITY_RESULTS.json"]["held"] = x["SECURITY_RESULTS.json"]["scenarios"]
        for row in x["SECURITY_RESULTS.json"].get("rows", []):
            row["held"] = True
        x["END_TO_END.json"]["ok"] = True
        x["INVARIANTS.json"]["passed"] = x["INVARIANTS.json"]["total"]
        x["MUTATION_RESULTS.json"]["survived"] = []
    add("signed_but_false_report", "all report booleans set true", m_false_report, None, None, True)

    return f, out


def main() -> int:
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("verifier_assurance_results.json")
    base = V.load_bundle(d)
    empty, defs = cases(base)
    rows = []
    for cid, desc, mutation, kind, category, must_not_behavioral in defs:
        files = copy.deepcopy(base)
        mutation(files)
        out = run(files)
        if cid == "valid_positive":
            caught = out["result"] == "NO_FAILURES" and out["behavioural_pass"] is False
            actual = f"result={out['result']} behavioural_pass={out['behavioural_pass']}"
        elif kind is None:
            caught = out["behavioural_pass"] is False
            actual = f"behavioural_pass={out['behavioural_pass']}"
        else:
            caught = has_kind(out, category, kind)
            actual = f"{category} has {kind}={cat(out, category)[kind]}"
        if must_not_behavioral:
            no_bp = out["behavioural_pass"] is False
            caught = caught and no_bp
            actual += f"; behavioural_pass={out['behavioural_pass']}"
        rows.append({
            "case": cid, "description": desc,
            "expected": f"{category}:{kind}" if kind else "clean baseline",
            "actual": actual, "caught": bool(caught),
        })
    summary = {
        "suite": "cain42.e42.verifier_assurance.v1",
        "cases": len(rows),
        "passed": sum(1 for r in rows if r["caught"]),
        "failed": [r["case"] for r in rows if not r["caught"]],
        "note": ("'caught' means the verifier produced the expected rejection / explicit "
                 "NOT_ESTABLISHED / UNSUPPORTED result and did not award a behavioural pass. "
                 "Counterexamples are retained, not hidden."),
        "results": rows,
    }
    out_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("cases", "passed", "failed")}, indent=2))
    for r in rows:
        print(f"[{'OK ' if r['caught'] else 'MISS'}] {r['case']:24s} expected {r['expected']:28s} actual {r['actual']}")
    return 0 if not summary["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
