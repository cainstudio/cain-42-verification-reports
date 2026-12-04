#!/usr/bin/env python3
"""Standalone verifier for the IHVRK Sovereign Evolution 8 evidence bundle.

Python standard library only. No network.

    python3 -I verify_evolution_08.py --dir BUNDLE_DIR [--json OUT]
    python3 -I verify_evolution_08.py --dir BUNDLE_DIR --reproduce --source CHECKOUT [--json OUT]

Without --reproduce it checks INTEGRITY and CONSISTENCY: every listed file is present with the recorded size and
SHA-256, nothing unlisted is present, the required files exist and parse, each recorded test-suite summary agrees
with its own per-test rows, every PASS gate is consistent with the results it is computed from, no secret
pattern appears. A recorded PASS is then the developer's assertion with transcripts attached, not something this
program observed; the output says so.

With --reproduce --source it also RE-RUNS what can be re-run from a checkout: the source hashes must equal the
manifest's, then the Evolution 8 test suite and the formal model are executed and their results compared with
the recorded ones. Skipped tests, a missing interpreter package, or a test that needs root on a non-root run
make the result INCOMPLETE, never PASS.

Exit codes: 0 PASS; 2 usage / bundle missing; 3 unsupported environment; 10 malformed manifest; 11 required
artifact missing; 12 hash or size mismatch; 13 unlisted file; 15 recorded results inconsistent; 16 source does not
match the manifest; 17 contradictory gate status; 18 secret material; 20 reproduction differs from the record;
21 reproduction incomplete (skips, missing packages, non-root).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

SCHEMA = "cain42.sovereign.evo08.manifest.v1"
REQUIRED = (
    "EVOLUTION_8_EXECUTIVE_REPORT.md", "EVOLUTION_8_BASELINE.md", "EVOLUTION_8_EXECUTION_ROUTE_REGISTRY.json",
    "EVOLUTION_8_BYPASS_ANALYSIS.md", "EVOLUTION_8_IMPLEMENTATION_TO_CLAIM_GRAPH.json", "EVOLUTION_8_THREAT_MODEL.md",
    "EVOLUTION_8_PROTOCOL_COMPATIBILITY_REPORT.md", "EVOLUTION_8_END_TO_END_TEST_RESULTS.json",
    "EVOLUTION_8_FORMAL_ASSURANCE.md", "EVOLUTION_8_MUTATION_RESULTS.json", "EVOLUTION_8_BENCHMARK_REPORT.md",
    "EVOLUTION_8_IHVRK_AUDITOR_GUIDE.md", "EVOLUTION_8_RELEASE_GATES.json", "EVOLUTION_8_IP_INVENTION_LEDGER.md",
    "EVOLUTION_8_MIGRATION_AND_ROLLBACK.md", "formal_results.json", "benchmark_results.json", "secret_scan.json",
    "environment.json",
)
SECRET = [re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), re.compile(r"\b(sk|rk)_(live|test)_[A-Za-z0-9]{16,}"),
          re.compile(r"\b(AKIA|ASIA)[A-Z0-9]{16}\b")]


class Fail(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(d, name):
    try:
        return json.load(open(os.path.join(d, name)))
    except (OSError, ValueError) as e:
        raise Fail(11, f"{name}: {e}")


def check_integrity(d, report):
    m = load(d, "EVOLUTION_8_EVIDENCE_MANIFEST.json")
    if m.get("schema") != SCHEMA or not isinstance(m.get("files"), dict):
        raise Fail(10, "manifest schema")
    for name in REQUIRED:
        if name not in m["files"]:
            raise Fail(11, f"required file not in manifest: {name}")
    for name, rec in m["files"].items():
        p = os.path.join(d, name)
        if not os.path.isfile(p):
            raise Fail(11, f"missing: {name}")
        if os.path.getsize(p) != rec["bytes"] or sha(p) != rec["sha256"]:
            raise Fail(12, f"hash/size mismatch: {name}")
    present = set()
    for root, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if not (root == d and x == "bundle")]
        for n in names:
            present.add(os.path.relpath(os.path.join(root, n), d))
    extra = present - set(m["files"]) - {"EVOLUTION_8_EVIDENCE_MANIFEST.json", "verify_evolution_08.py", "cleanroom_result.json"}
    if extra:
        raise Fail(13, f"unlisted files: {sorted(extra)[:5]}")
    for name in present:
        if name.endswith((".json", ".md", ".log", ".xml", ".txt")):
            text = open(os.path.join(d, name), errors="replace").read()
            if any(rx.search(text) for rx in SECRET):
                raise Fail(18, f"secret pattern in {name}")
    report["files_verified"] = len(m["files"])
    return m


def check_consistency(d, report):
    res = load(d, "EVOLUTION_8_END_TO_END_TEST_RESULTS.json")
    for name, s in res["suites"].items():
        outs = [t["outcome"] for t in s["tests"]]
        if (s["collected"], s["passed"], s["failed"], s["skipped"]) != (len(outs), outs.count("passed"),
                                                                       outs.count("failed"), outs.count("skipped")):
            raise Fail(15, f"suite {name}: summary disagrees with its rows")
    gates = load(d, "EVOLUTION_8_RELEASE_GATES.json")["gates"]
    formal = load(d, "formal_results.json")
    mut = load(d, "EVOLUTION_8_MUTATION_RESULTS.json")
    e8 = res["suites"].get("evolution_08", {})
    if gates["G01"]["status"] == "PASS" and any(s["failed"] or s["errors"] or s["skipped"] for s in res["suites"].values()):
        raise Fail(17, "G01 PASS with failures or skips")
    if gates["G06"]["status"] == "PASS" and formal["summary"]["not_holding"]:
        raise Fail(17, "G06 PASS with failing properties")
    if gates["G02"]["status"] == "PASS" and not set(mut["counts"]) <= {"KILLED", "SURVIVED_EQUIVALENT"}:
        raise Fail(17, "G02 PASS with surviving mutants")
    for gid in ("G10", "G11", "G12", "G14"):
        if gates[gid]["status"] == "PASS":
            raise Fail(17, f"{gid} cannot PASS from a local bundle")
    reg = load(d, "EVOLUTION_8_EXECUTION_ROUTE_REGISTRY.json")
    if gates["G03"]["status"] == "PASS" and reg["routes_blocking_G03"]:
        raise Fail(17, "G03 PASS with blocking routes")
    report["recorded"] = {"tests": {k: f'{v["passed"]}/{v["collected"]}' for k, v in res["suites"].items()},
                          "formal": f'{formal["summary"]["holding"]}/{formal["summary"]["total"]}',
                          "mutation": mut["counts"], "gates": {k: v["status"] for k, v in gates.items()},
                          "evolution_08_tests": e8.get("collected")}
    return res, formal


def reproduce(d, src, m, recorded, formal, report):
    for rel, h in m["source_sha256"].items():
        p = os.path.join(src, rel)
        got = sha(p) if os.path.isfile(p) else "MISSING"
        if got != h:
            raise Fail(16, f"source differs from the manifest: {rel}")
    for mod in ("cryptography", "z3", "pytest"):
        if subprocess.run([sys.executable, "-c", f"import {mod}"], capture_output=True).returncode:
            raise Fail(21, f"package missing: {mod}")
    if os.geteuid() != 0:
        raise Fail(21, "the worker sandbox needs root; a non-root run cannot reproduce the end-to-end tests")
    with tempfile.TemporaryDirectory() as t:
        xml = os.path.join(t, "j.xml")
        p = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", f"--junitxml={xml}",
                            "tests/sovereign/evolution_08"], cwd=src, capture_output=True, text=True, timeout=1800)
        outs = {}
        for tc in ET.parse(xml).getroot().iter("testcase"):
            o = "passed"
            for tag in ("failure", "error", "skipped"):
                if tc.find(tag) is not None:
                    o = tag
            outs[f'{tc.get("classname")}::{tc.get("name")}'] = o
        f = subprocess.run([sys.executable, "verification/sovereign/e8_enforcement_route_z3.py", "--json",
                            os.path.join(t, "f.json")], cwd=src, capture_output=True, text=True, timeout=600)
        fres = json.load(open(os.path.join(t, "f.json"))) if os.path.exists(os.path.join(t, "f.json")) else None
    rec = {t_["nodeid"]: t_["outcome"] for t_ in recorded["suites"]["evolution_08"]["tests"]}
    report["reproduced"] = {"pytest_exit": p.returncode, "tests": len(outs),
                            "passed": sum(v == "passed" for v in outs.values()),
                            "formal": None if fres is None else f'{fres["summary"]["holding"]}/{fres["summary"]["total"]}'}
    if any(v == "skipped" for v in outs.values()):
        raise Fail(21, "tests skipped in reproduction")
    if outs != rec:
        raise Fail(20, f"test outcomes differ: {sorted(set(outs.items()) ^ set(rec.items()))[:4]}")
    if fres is None or f.returncode != 0 or fres["summary"] != formal["summary"]:
        raise Fail(20, "formal results differ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--reproduce", action="store_true")
    ap.add_argument("--source")
    ap.add_argument("--json")
    a = ap.parse_args()
    report = {"verifier": "verify_evolution_08.py", "mode": "reproduce" if a.reproduce else "integrity"}
    code = 0
    try:
        if sys.version_info < (3, 8):
            raise Fail(3, "Python 3.8+ required")
        if not os.path.isdir(a.dir) or (a.reproduce and not a.source):
            raise Fail(2, "usage: --dir BUNDLE [--reproduce --source CHECKOUT]")
        m = check_integrity(a.dir, report)
        res, formal = check_consistency(a.dir, report)
        if a.reproduce:
            reproduce(a.dir, os.path.abspath(a.source), m, res, formal, report)
        report["meaning"] = ("integrity and consistency checked; test results re-run and matched" if a.reproduce else
                             "integrity and consistency checked; recorded test results are ASSERTIONS, not re-run here")
    except Fail as e:
        code, report["failure"] = e.code, str(e)
    report["exit_code"] = code
    report["verdict"] = "PASS" if code == 0 else ("INCOMPLETE" if code in (2, 11, 21) else
                                                  "UNSUPPORTED_ENVIRONMENT" if code == 3 else "FAIL")
    if a.json:
        json.dump(report, open(a.json, "w"), indent=1, sort_keys=True)
    print(json.dumps(report, indent=1, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
