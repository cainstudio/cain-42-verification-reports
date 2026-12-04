"""Formal model of the end-to-end MCP execution route, Sovereign Evolution 8.

The Evolution 7 model (e7_cain_talos_z3.py) covers what happens INSIDE the TALOS kernel. This model covers the
route around it: MCP client -> MCPGate stdio dispatcher -> gate client -> gate service -> issuer -> kernel ->
worker, and the reply back. It imports the Evolution 7 decision chain unchanged and uses it as one stage, so a
property here is stated over the real 34-check kernel chain, not over a Boolean called "authorized".

``ROUTE`` lists the stages in the order the code performs them, with what the caller sees when a stage fails.
The Z3 terms are built from that table. tests/sovereign/evolution_08/test_e8_formal_link.py breaks each stage
in the real implementation and checks that the observed outcome and the "did a worker start" bit equal what
``predict`` says, and that the test covers exactly the stages in this table.

For every property: the counterexample query (UNSAT wanted), a control (SAT: the behaviour guarded is
reachable, so the property is not vacuous) and a mutant (the property fails when the stage is removed).

UNSAT means no counterexample exists IN THIS MODEL. The stages are Booleans meaning "this check passed in the
implementation". The model does not establish that a check is implemented correctly, that Landlock or seccomp
hold, or that no route exists outside the ones enumerated in the execution-route registry. Those are separate
evidence (the linked tests, the mutation run, the registry) with their own limits.

Run:  python3 verification/sovereign/e8_enforcement_route_z3.py [--json OUT]
Exit: 0 only if every property holds, every control is SAT and every mutant is detected.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import z3

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("e7_cain_talos_z3", os.path.join(_HERE, "e7_cain_talos_z3.py"))
e7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e7)

SCHEMA = "cain42.sovereign.evo08.formal.v1"

# (stage, where it is checked, what the MCP client receives when it fails)
ROUTE: List[Tuple[str, str, str]] = [
    ("frame_is_json", "mcp_proxy.StdioMCPProxy.run_talos", "PARSE_ERROR"),
    ("single_object", "mcp_proxy.StdioMCPProxy.run_talos", "INVALID_REQUEST"),
    ("has_request_id", "mcp_proxy.StdioMCPProxy.run_talos", "NO_RESPONSE"),
    ("mcpgate_allows", "mcp_proxy.MCPTransparentInterceptor.process_incoming_request", "MCPGATE_DENIED"),
    ("mcpgate_capability_consumed", "mcp_proxy.MCPTransparentInterceptor.consume_jit_capability", "MCPGATE_DENIED"),
    ("gate_reachable", "talos_gate_client.send_gate_request", "GATE_REFUSED"),
    ("gate_endpoint_trusted", "talos_gate_client.send_gate_request (SO_PEERCRED)", "GATE_REFUSED"),
    ("peer_permitted", "talos_gate_service._Handler / Gate.handle (SO_PEERCRED, per-uid operations)", "GATE_REFUSED"),
    ("request_schema", "talos_gate_service.Gate.handle / _mcp_call", "GATE_REFUSED"),
    ("tool_registered", "talos_gate_service.Gate._mcp_call", "GATE_REFUSED"),
    ("implementation_pinned", "talos_gate_service.Gate._mcp_call", "GATE_REFUSED"),
    ("issuer_allows", "cain_jit_engine.CainJitDecisionEngine (one rule per tool and tenant)", "GATE_REFUSED"),
    ("kernel_allows", "talos_kernel.TalosVerifyKernel.execute (the Evolution 7 chain)", "GATE_REFUSED"),
    ("intent_recorded", "talos_kernel.TalosVerifyKernel.execute", "GATE_REFUSED"),
    ("containment_proven", "talos_worker.run_confined", "GATE_REFUSED"),
]
STAGES = [s for s, _, _ in ROUTE]
# After the worker started: what the client is told.
AFTER = ["reply_received", "tool_succeeded", "evidence_recorded"]


def predict(state: Dict[str, bool]) -> Tuple[str, bool]:
    """The route as plain Python: (what the client receives, whether the workload received the request)."""
    for stage, _where, outcome in ROUTE:
        if not state.get(stage, True):
            return outcome, False
    if not state.get("reply_received", True):
        return "GATE_REFUSED_OUTCOME_UNKNOWN", True
    return ("RESULT" if state.get("tool_succeeded", True) else "RESULT_IS_ERROR"), True


def _vars(suffix: str = "") -> Dict[str, Any]:
    v = {s: z3.Bool(s + suffix) for s in STAGES + AFTER if s != "kernel_allows"}
    v["k"] = e7.guard_vars(suffix)                       # the 34 kernel checks
    return v


def _stage(v: Dict[str, Any], s: str, drop_kernel: str = "") -> Any:
    if s == "kernel_allows":
        return e7.verdict_term(v["k"], drop=drop_kernel) == e7.VC["ALLOW"]
    return v[s]


def executed(v: Dict[str, Any], drop: str = "", drop_kernel: str = "") -> Any:
    """The workload receives the request iff every stage passed. ``drop`` removes one stage (a mutant)."""
    return z3.And([_stage(v, s, drop_kernel) for s in STAGES if s != drop])


def _check(*c: Any) -> str:
    s = z3.Solver()
    s.set("timeout", 20000)
    s.add(*c)
    return str(s.check())


def _prop(pid: str, title: str, source: str, assumptions: str, query: Any, control: Any, mutant: Any,
          tests: str) -> Dict[str, Any]:
    t0 = time.perf_counter()
    r, c, m = _check(query), _check(control), _check(mutant)
    text = z3.simplify(query).sexpr()
    return {"id": pid, "title": title, "source": source, "assumptions": assumptions, "linked_tests": tests,
            "query_sha256": hashlib.sha256(text.encode()).hexdigest(), "result": r, "control_sat": c,
            "mutant_result": m, "mutant_expected": "sat", "holds": r == "unsat" and c == "sat" and m == "sat",
            "kind": "z3", "seconds": round(time.perf_counter() - t0, 4)}


def properties() -> List[Dict[str, Any]]:
    v = _vars()
    ex = executed(v)
    k = v["k"]
    out = []

    def implies_stage(pid, title, stage, tests, kernel_guards=(), assumptions=""):
        need = z3.And([k[g] for g in kernel_guards]) if kernel_guards else _stage(v, stage)
        mutant = executed(v, drop_kernel=kernel_guards[0]) if kernel_guards else executed(v, drop=stage)
        src = next(w for s, w, _ in ROUTE if s == stage)
        out.append(_prop(pid, title, src, assumptions or "Stages are Booleans: 'this check passed'.",
                         z3.And(ex, z3.Not(need)), ex, z3.And(mutant, z3.Not(need)), tests))

    implies_stage("E8-F01", "A worker starts only if the TALOS kernel returned ALLOW for this request (valid "
                  "signature, trusted issuer, unexpired, unrevoked, unconsumed)", "kernel_allows",
                  "E8-M-011, E8-M-024..027; E8-L-kernel_allows")
    implies_stage("E8-F02", "A worker starts only through the gate: the gate was reachable and the endpoint was the "
                  "gate's uid", "gate_reachable", "E8-M-040; E8-L-gate_reachable, E8-L-gate_endpoint_trusted")
    implies_stage("E8-F04", "A worker receives the request only after its containment was proven",
                  "containment_proven", "E8-M-050; E8-L-containment_proven")
    implies_stage("E8-F05", "What runs is what was authorized: the kernel compared the request digest with the "
                  "signed parameters digest", "kernel_allows", "E8-M-020, E8-M-002", kernel_guards=("binding",))
    implies_stage("E8-F06", "Principal, tenant, agent and session of the run are the ones in the authorization",
                  "kernel_allows", "E8-M-021, E8-M-030, E8-M-061", kernel_guards=("principal", "tenant", "agent", "session"))
    implies_stage("E8-F08", "Expiry and revocation are checked on every run", "kernel_allows", "E8-M-024, E8-M-025",
                  kernel_guards=("not_expired", "decision_not_revoked", "key_not_revoked", "floor"))
    implies_stage("E8-F09a", "A tool that is not in the gate's registry does not run", "tool_registered", "E8-M-031, E8-M-023")
    implies_stage("E8-F09b", "A tool whose implementation differs from the one shown at discovery does not run",
                  "implementation_pinned", "E8-M-022, E8-M-023")
    implies_stage("E8-F10", "A policy refusal (no rule for this tool and tenant, or a policy digest the kernel does "
                  "not pin) never becomes a run", "issuer_allows", "E8-M-030; E8-L-issuer_allows")
    implies_stage("E8-F10b", "The kernel pins the policy the issuer used", "kernel_allows", "E7 suite (K20, K21)",
                  kernel_guards=("policy_digest", "policy_version"))
    implies_stage("E8-F11", "A ledger that cannot be read or cannot consume the authorization never permits a run",
                  "kernel_allows", "E8-M-053", kernel_guards=("consume_available", "ledger_lookup", "durable_ledger", "nonce_fresh"))
    implies_stage("E8-F11b", "No run without a recorded execution intent", "intent_recorded", "E8-L-intent_recorded")
    implies_stage("E8-F12a", "A call MCPGate refused never reaches the gate", "mcpgate_allows", "E8-M-010, E8-M-092")
    implies_stage("E8-F12b", "A peer that is not a configured client, or asks for an operation it was not given, "
                  "starts nothing", "peer_permitted", "E8-M-061")
    implies_stage("E8-F12c", "A request that names its own mode, scope, principal or sandbox starts nothing",
                  "request_schema", "E8-M-032, E8-M-060")

    # E8-F03: no direct execution when the gate is unavailable. The mutant adds the fallback a careless
    # integration would have: run locally when the gate cannot be reached.
    fallback = z3.Bool("local_fallback_taken")
    runs_somewhere = z3.Or(ex, z3.And(z3.Not(v["gate_reachable"]), fallback))
    out.append(_prop("E8-F03", "When the gate is unreachable nothing runs anywhere (there is no local fallback)",
                     "mcp_proxy.StdioMCPProxy.run_talos (starts no process); cain-sandbox/talos_exec.py",
                     "The implementation has no fallback branch; the mutant models one.",
                     z3.And(z3.Not(v["gate_reachable"]), ex), z3.And(v["gate_reachable"], ex),
                     z3.And(z3.Not(v["gate_reachable"]), runs_somewhere), "E8-M-040, E8-C-002, E8-C-011, mutants P05, S01"))

    # E8-F12: the legacy child-process route. route_legacy: this proxy has no gate configured.
    legacy, strict = z3.Bool("route_legacy"), z3.Bool("require_talos")
    legacy_runs = z3.And(legacy, z3.Not(strict), v["mcpgate_allows"], v["mcpgate_capability_consumed"])
    legacy_runs_mut = z3.And(legacy, v["mcpgate_allows"], v["mcpgate_capability_consumed"])
    any_run = z3.Or(z3.And(z3.Not(legacy), ex), legacy_runs)
    any_run_mut = z3.Or(z3.And(z3.Not(legacy), ex), legacy_runs_mut)
    talos_path = z3.And(z3.Not(legacy), ex)
    out.append(_prop("E8-F12", "With CAIN_STDIO_REQUIRE_TALOS set, every run of a tool is a run through the TALOS "
                     "route; the child-process route starts nothing",
                     "mcp_proxy.StdioMCPProxy.run",
                     "WITHOUT the switch the legacy route exists and is governed by MCPGate only (control: SAT). "
                     "The property is conditional on the operator setting it.",
                     z3.And(strict, any_run, z3.Not(talos_path)), z3.And(z3.Not(strict), legacy_runs),
                     z3.And(strict, any_run_mut, z3.Not(talos_path)), "E8-M-041, mutant P03"))

    # E8-F13: what the client is told.
    reply, ok, ev = v["reply_received"], v["tool_succeeded"], v["evidence_recorded"]
    says_result = z3.And(ex, reply, ok)
    says_result_mut = z3.And(reply, ok)                                    # D02: a refusal turned into a result
    out.append(_prop("E8-F13a", "A successful result is reported only when a worker ran, its reply arrived and the "
                     "tool succeeded", "mcp_talos_dispatch.TalosGateDispatcher.response_for", "",
                     z3.And(says_result, z3.Not(z3.And(ex, reply, ok))), says_result,
                     z3.And(says_result_mut, z3.Not(ex)), "E8-M-051, mutants D01, D02"))
    says_evidence = z3.And(ex, reply, ev)
    out.append(_prop("E8-F13b", "The response says the outcome was recorded only when the ledger recorded it",
                     "mcp_talos_dispatch.TalosGateDispatcher.response_for", "",
                     z3.And(says_evidence, z3.Not(ev)), says_evidence, z3.And(z3.And(ex, reply), z3.Not(ev)),
                     "E8-M-054, mutant D05"))
    dispatched = z3.And([_stage(v, s) for s in STAGES[:STAGES.index("gate_endpoint_trusted") + 1]])
    says_not_executed = z3.Or(z3.Not(dispatched), z3.And(dispatched, reply, z3.Not(ex)))
    says_not_executed_mut = z3.Or(says_not_executed, z3.And(dispatched, z3.Not(reply)))   # D04
    out.append(_prop("E8-F13c", "The response says NOT_EXECUTED only when no worker started; a lost reply is "
                     "reported as UNKNOWN", "mcp_talos_dispatch.TalosGateDispatcher.response_for",
                     "'dispatched' = every stage up to the trusted endpoint passed, so the request left the client.",
                     z3.And(says_not_executed, ex), says_not_executed, z3.And(says_not_executed_mut, ex),
                     "E8-M-052, mutant D04"))
    return out


def explicit_state() -> List[Dict[str, Any]]:
    """E8-F07: single use under concurrency, by exhaustive exploration (the Evolution 7 explorer, unchanged)."""
    real = [e7.x_concurrent_consume(n, True) for n in (2, 3, 4)]
    mutant = e7.x_concurrent_consume(2, False)
    holds = all(r["complete"] and r["violation"] is None for r in real) and mutant["violation"] not in (None, "STATE_LIMIT")
    return [{"id": "E8-F07", "title": "One authorization starts at most one worker, with 2, 3 or 4 concurrent "
             "presenters (check-and-consume is one ledger transaction)",
             "source": "talos_ledger.TalosDurableLedger.consume_authorization_atomic", "kind": "explicit-state",
             "assumptions": "SQLite BEGIN IMMEDIATE gives the atomicity the model assumes; one ledger file on one "
                            "host. Multi-host presenters are outside the model (gate G10).",
             "linked_tests": "E8-M-026, E8-M-027 (8 threads against the real ledger)",
             "result": "no_violation" if all(r["violation"] is None for r in real) else "violation",
             "states_explored": sum(r["states"] for r in real), "exhaustive": all(r["complete"] for r in real),
             "control_sat": "sat", "mutant_result": "violation_found" if mutant["violation"] not in (None, "STATE_LIMIT") else "none",
             "mutant_expected": "violation_found", "holds": holds}]


def run_all() -> Dict[str, Any]:
    t0 = time.perf_counter()
    props = properties() + explicit_state()
    return {"schema": SCHEMA, "solver": "z3 " + z3.get_version_string(), "python": sys.version.split()[0],
            "model_file_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
            "e7_model_file_sha256": hashlib.sha256(open(os.path.join(_HERE, "e7_cain_talos_z3.py"), "rb").read()).hexdigest(),
            "route": [list(r) for r in ROUTE], "kernel_chain_checks": len(e7.CHAIN), "properties": props,
            "summary": {"total": len(props), "holding": sum(1 for p in props if p["holds"]),
                        "not_holding": [p["id"] for p in props if not p["holds"]]},
            "interpretation": "UNSAT / no_violation: no counterexample within the encoded model and its stated "
                              "assumptions. A local model result; not a proof of the implementation and not "
                              "evidence of production enforcement.",
            "seconds": round(time.perf_counter() - t0, 3)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    res = run_all()
    for p in res["properties"]:
        print(f"{p['id']:<8} {'HOLDS' if p['holds'] else 'FAILS'}  result={p['result']} control={p['control_sat']} "
              f"mutant={p['mutant_result']}  {p['title'][:84]}")
    print(f"{res['summary']['holding']}/{res['summary']['total']} properties hold ({res['solver']}, {res['seconds']}s)")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(res, f, indent=2, sort_keys=True)
    return 0 if not res["summary"]["not_holding"] else 1


if __name__ == "__main__":
    sys.exit(main())
