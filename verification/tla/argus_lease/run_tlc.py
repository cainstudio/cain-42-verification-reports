#!/usr/bin/env python3
"""Model-check ArgusLease.tla with TLC, one property per run, in both modes.

    python3 verification/tla/argus_lease/run_tlc.py [--jar PATH] [--out DIR]

Needs Java 11+ and tla2tools.jar (https://github.com/tlaplus/tlaplus/releases).
The jar is found via --jar, $TLA2TOOLS_JAR, or /root/tla2tools.jar.

TLC stops at the first violation, so each property gets its own run. Expected
outcome:
  * fixed     -- every safety property L1-L7 HOLDS; every witness W_* is VIOLATED
  * as_built  -- the result for each property is recorded with its counterexample;
                 EXPECTED_AS_BUILT lists what the b12c1123 code is known to break.
Exit status is 0 only if every run matches the expectation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = "ArgusLease"

CONSTANTS = """CONSTANTS
    Mode = "{mode}"
    Agent = a
    Issuer = i
    Others = {{o}}
    Dur = 2
    DefaultDur = 5
    MaxTime = 6
    MaxRenewals = 3
"""

# name -> (kind, description)
SAFETY = {
    "TypeOK": ("INVARIANT", "type correctness"),
    "BoundedLease": ("INVARIANT", "L1 no grant exceeds the issuer's duration"),
    "ValidOnlyWhenActive": ("INVARIANT", "L2 only an ACTIVE lease answers valid"),
    "OnlyIssuerRenews": ("INVARIANT", "L3 only the lease's issuer can renew it"),
    "AgentNeverRenews": ("INVARIANT", "L4 the agent never renews its own lease"),
    "RevokedAbsorbing": ("PROPERTY", "L5 once REVOKED, always REVOKED"),
    "NoValidityPastExpiry": ("INVARIANT", "L6 never valid at or after valid_until"),
    "NoSelfPromotion": ("PROPERTY", "L7 every move into ACTIVE is a non-agent renewal"),
}
WITNESSES = {
    "W_NeverRenewed": "renewal is reachable",
    "W_NeverExpired": "expiry is reachable",
    "W_NeverRevoked": "revocation is reachable",
    "W_NeverPending": "reauthorization-pending is reachable",
    "W_NeverRenewedAfterExpiry": "renewal after expiry is reachable",
}
# What the code at b12c1123 is known to violate (see README.md, findings A-D).
EXPECTED_AS_BUILT_VIOLATED = {"BoundedLease", "ValidOnlyWhenActive", "OnlyIssuerRenews", "RevokedAbsorbing"}


def find_jar(arg: str | None) -> str:
    for cand in (arg, os.environ.get("TLA2TOOLS_JAR"), "/root/tla2tools.jar"):
        if cand and os.path.isfile(cand):
            return cand
    sys.exit("tla2tools.jar not found: pass --jar or set TLA2TOOLS_JAR")


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_one(jar: str, mode: str, name: str, kind: str, logdir: str) -> dict:
    cfg = CONSTANTS.format(mode=mode) + "SPECIFICATION Spec\nCONSTRAINT Bounds\nCHECK_DEADLOCK FALSE\n"
    cfg += f"{kind} {name}\n"
    with tempfile.TemporaryDirectory() as tmp:
        cfg_path = os.path.join(tmp, f"{SPEC}.cfg")
        with open(cfg_path, "w") as f:
            f.write(cfg)
        t0 = time.monotonic()
        proc = subprocess.run(
            ["java", "-XX:+UseParallelGC", "-cp", jar, "tlc2.TLC", "-workers", "1",
             "-metadir", os.path.join(tmp, "states"), "-config", cfg_path, os.path.join(HERE, f"{SPEC}.tla")],
            capture_output=True, text=True, timeout=600)
        secs = round(time.monotonic() - t0, 2)
    out = proc.stdout + proc.stderr
    log = os.path.join(logdir, f"{mode}__{name}.log")
    with open(log, "w") as f:
        f.write(out)
    if "Model checking completed. No error has been found." in out:
        verdict = "HOLDS"
    elif re.search(r"(Invariant|Action property|Temporal properties?) .*(is )?violated", out) or \
            "is violated" in out:
        verdict = "VIOLATED"
    else:
        verdict = "TLC_ERROR"   # parse/semantic error: never counted as HOLDS
    m = re.search(r"(\d+) distinct states found", out)
    depth = re.search(r"depth of the complete state graph search is (\d+)", out)
    trace_len = len(re.findall(r"^State \d+:", out, flags=re.M))
    return {"mode": mode, "property": name, "kind": kind, "verdict": verdict,
            "distinct_states": int(m.group(1)) if m else None,
            "depth": int(depth.group(1)) if depth else None,
            "counterexample_states": trace_len or None, "seconds": secs,
            "log": os.path.relpath(log, HERE)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jar")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    args = ap.parse_args()
    jar = find_jar(args.jar)
    logdir = os.path.join(args.out, "logs")
    os.makedirs(logdir, exist_ok=True)
    java_v = subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.splitlines()[0]
    tlc_v = subprocess.run(["java", "-cp", jar, "tlc2.TLC", "-version"], capture_output=True, text=True)
    tlc_v = next((l for l in (tlc_v.stdout + tlc_v.stderr).splitlines() if "TLC" in l), "unknown")

    runs, mismatches = [], []
    for mode in ("fixed", "as_built"):
        for name, (kind, _) in SAFETY.items():
            r = run_one(jar, mode, name, kind, logdir)
            if mode == "fixed":
                r["expected"] = "HOLDS"
            else:
                r["expected"] = "VIOLATED" if name in EXPECTED_AS_BUILT_VIOLATED else "HOLDS"
            runs.append(r)
        for name in WITNESSES:
            r = run_one(jar, mode, name, "INVARIANT", logdir)
            r["expected"] = "VIOLATED"
            runs.append(r)
    for r in runs:
        r["match"] = r["verdict"] == r["expected"]
        if not r["match"]:
            mismatches.append(f"{r['mode']}:{r['property']} expected {r['expected']} got {r['verdict']}")
        print(f"{r['mode']:9} {r['property']:27} {r['verdict']:9} expected {r['expected']:9}"
              f"{'' if r['match'] else '   <-- MISMATCH'}")

    result = {
        "schema": "cain42.tla.argus-lease.results.v1",
        "spec": f"{SPEC}.tla", "spec_sha256": sha256(os.path.join(HERE, f"{SPEC}.tla")),
        "tla2tools_sha256": sha256(jar), "tlc_version": tlc_v.strip(), "java": java_v.strip(),
        "constants": {"Agent": "a", "Issuer": "i", "Others": ["o"], "Dur": 2, "DefaultDur": 5,
                      "MaxTime": 6, "MaxRenewals": 3},
        "descriptions": {**{k: v[1] for k, v in SAFETY.items()}, **WITNESSES},
        "scope": "bounded model (clock 0..6, <=3 renewals, 3 principals); proves the model, not lease.py",
        "runs": runs, "all_match": not mismatches, "mismatches": mismatches,
    }
    with open(os.path.join(args.out, "tlc_results.json"), "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print("ALL MATCH" if not mismatches else f"{len(mismatches)} MISMATCH(ES)")
    return 0 if not mismatches else 1


if __name__ == "__main__":
    sys.exit(main())
