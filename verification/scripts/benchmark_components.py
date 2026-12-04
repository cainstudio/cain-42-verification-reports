#!/usr/bin/env python3
"""Phase G reproducible local microbenchmarks for verified components.

Measures cryptographic verification and decision latency on synthetic inputs.
Separate from full-system measurements. Documents environment and method.
Writes verification/evidence/prompt4_benchmark_results.json.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platform-gateway"))
sys.path.insert(0, str(ROOT / "verification" / "harness"))
OUT = ROOT / "verification/evidence/prompt4_benchmark_results.json"


def load(path, name):
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    loader.exec_module(m)
    return m


def pct(xs, p):
    xs = sorted(xs)
    k = min(len(xs) - 1, int(round((p / 100) * (len(xs) - 1))))
    return xs[k]


def summarize(xs):
    return {"n": len(xs), "p50_ms": round(pct(xs, 50) * 1000, 4), "p95_ms": round(pct(xs, 95) * 1000, 4),
            "p99_ms": round(pct(xs, 99) * 1000, 4), "mean_ms": round(statistics.mean(xs) * 1000, 4),
            "min_ms": round(min(xs) * 1000, 4), "max_ms": round(max(xs) * 1000, 4)}


def main() -> int:
    from cain_action_proof_epoch6 import ActionProofEngine, compute_sha256
    from e2e_harness import Gate, MockTool, Audit, make_proof
    E13 = load(ROOT / "verification/govbpf/verify_e13.py", "e13_bench")

    E = ActionProofEngine()
    proof = make_proof(E)
    N = 2000

    # warm-up
    for _ in range(50):
        E.verify_proof(make_proof(E))
        E13.qc_ok({"schema": E13.ACT, "body": {}, "sigs": []}, E13.ACT, {"r1": "AA"}, 1)

    def timeit(fn, n=N):
        xs = []
        for _ in range(n):
            t = time.perf_counter()
            fn()
            xs.append(time.perf_counter() - t)
        return summarize(xs)

    # issue once, verify many (valid)
    p_valid = make_proof(E)
    verify = timeit(lambda: E.verify_proof(p_valid))
    issue = timeit(lambda: E.issue_proof(
        agent_id="a", model_id="m", tenant_id="t", memory_prov=compute_sha256({"a": 1}),
        obs_prov=compute_sha256({"b": 2}), plan_hash=compute_sha256({"p": 1}), traj_hash=compute_sha256({"t": 1}),
        authority_scope=["x"], capability_hash=compute_sha256({"c": 1}), world_state_version="v",
        expected_effect={}, mcp_tool_identity="tool:m", reversibility="REVERSIBLE", impact="LOW",
        postcondition_req={}, quorum_evidence={"signed_nodes_count": 3}), n=500)

    # mock E2E (valid)
    def e2e():
        gate = Gate(E)
        gate.run(make_proof(E), MockTool(), Audit(), "r")
    e2e_s = timeit(e2e, n=500)

    # qc_ok over an empty cert (rejection path)
    qc = timeit(lambda: E13.qc_ok({"schema": E13.ACT, "body": {}, "sigs": []}, E13.ACT, {"r1": "AA"}, 1))

    out = {
        "schema": "cain42.prompt4.benchmark.v1",
        "environment": {"platform": platform.platform(), "python": sys.version.split()[0],
                        "processor": platform.processor() or "unknown", "note": "single process, local host"},
        "method": {"warmup": 50, "samples_action_verify": N, "samples_action_issue": 500,
                   "samples_e2e": 500, "samples_qc": N,
                   "percentile": "nearest-rank", "outliers": "none excluded"},
        "results": {"action_proof_issue": issue, "action_proof_verify_valid": verify,
                    "qc_ok_reject_path": qc, "mock_e2e_end_to_end": e2e_s},
        "limitations": ["cryptographic microbenchmarks, not full-system; no network, no consensus round",
                        "not extrapolated to production capacity"],
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out["results"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
