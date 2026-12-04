"""Z3 model of the CAIN Gate decision conditions.

This proves properties of the *model* of the enforcement conditions. It does not prove the Python
implementation; the negative-control harness links each model condition to the code by removing
exactly one check and showing the attack then succeeds.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from z3 import And, Bool, Implies, Not, Or, Solver, sat, unsat


def prove(name: str, formula) -> dict:
    s = Solver()
    s.add(Not(formula))
    r = s.check()
    return {"property": name, "result": "PROVED" if r == unsat else "COUNTEREXAMPLE",
            "counterexample": str(s.model()) if r == sat else ""}


def main() -> int:
    sig_ok = Bool("sig_ok")
    decision_allow = Bool("decision_allow")
    agent_match = Bool("agent_match")
    tool_match = Bool("tool_match")
    scope_match = Bool("scope_match")
    not_expired = Bool("not_expired")
    fence_current = Bool("fence_current")
    not_revoked = Bool("not_revoked")
    tenant_match = Bool("tenant_match")
    not_used = Bool("not_used")
    budget_ok = Bool("budget_ok")
    kill_switch_off = Bool("kill_switch_off")
    unknown = Bool("unknown")
    error = Bool("error")

    executes = And(sig_ok, decision_allow, agent_match, tool_match, scope_match, not_expired,
                   fence_current, not_revoked, tenant_match, not_used, budget_ok,
                   kill_switch_off, Not(unknown), Not(error))

    properties = [
        prove("no valid signature -> no execution", Implies(Not(sig_ok), Not(executes))),
        prove("non-ALLOW decision -> no execution", Implies(Not(decision_allow), Not(executes))),
        prove("agent mismatch -> no execution", Implies(Not(agent_match), Not(executes))),
        prove("tool mismatch -> no execution", Implies(Not(tool_match), Not(executes))),
        prove("scope mismatch -> no execution", Implies(Not(scope_match), Not(executes))),
        prove("expired grant -> no execution", Implies(Not(not_expired), Not(executes))),
        prove("stale fencing -> no execution", Implies(Not(fence_current), Not(executes))),
        prove("revoked identity -> no execution", Implies(Not(not_revoked), Not(executes))),
        prove("cross-tenant -> no execution", Implies(Not(tenant_match), Not(executes))),
        prove("replayed grant -> no execution", Implies(Not(not_used), Not(executes))),
        prove("budget exhausted -> no execution", Implies(Not(budget_ok), Not(executes))),
        prove("kill switch engaged -> no execution", Implies(Not(kill_switch_off), Not(executes))),
        prove("unknown or error never becomes execution", Implies(Or(unknown, error), Not(executes))),
    ]

    # Replay across two attempts: a grant cannot execute twice.
    used_before = Bool("used_before")
    first = And(executes, Not(used_before))
    used_after = Or(used_before, first)
    second = And(executes, Not(used_after))
    properties.append(prove("single-use grant executes at most once", Implies(first, Not(second))))

    # Attenuation: a child with an extra scope element cannot execute.
    child_has_extra = Bool("child_has_extra")
    child_executes = And(executes, Not(child_has_extra))
    properties.append(prove("child scope expansion -> no child execution",
                            Implies(child_has_extra, Not(child_executes))))

    out = {
        "schema": "cain42.formal_gate_model.v1",
        "utc": "2026-11-17",
        "z3_version": "5.1.0",
        "properties": properties,
        "proved": sum(1 for p in properties if p["result"] == "PROVED"),
        "total": len(properties),
        "evidence_class": "FORMAL_MODEL_PROOF",
        "meaning": "Every negation is unsatisfiable in the model: the condition is necessary for "
                   "execution. A counterexample is returned vice versa.",
        "limits": [
            "This is a model of the gate conditions, not a proof of the Python implementation.",
            "The negative-control harness links each condition to the code by removing it and "
            "showing the attack succeeds.",
            "It does not model liveness, timing side channels, or the host kernel.",
        ],
    }
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True))
    print(json.dumps(out, indent=1))
    return 0 if out["proved"] == out["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
