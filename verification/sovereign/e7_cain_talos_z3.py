"""Formal models for CAIN-42 x TALOS, Sovereign Evolution 7.

What is here, and what an UNSAT result means:

  M1  Verification decision procedure. ``CHAIN`` lists the kernel's checks in the order the code performs them,
      with the verdict each failure returns. The Z3 term is built from that table. The SAME table is replayed
      against the real kernel by tests/sovereign/evolution_07/test_e7_formal_link.py, so the model is checked
      against the implementation, not only against itself.
  M2  Execution gate: executed <=> ALLOW and intent recorded and every required sandbox control measured.
  M3  Scope attenuation over bit-vector sets and integer limits.
  M4  New-ledger quarantine / invalidation-floor arithmetic over integers.
  M5  Envelope lifetime arithmetic over integers.
  M6  Non-interference: with an invalid signature the verdict does not depend on ledger or identity state.
  X1-X4  Bounded explicit-state exploration (plain Python, exhaustive over interleavings) of concurrent
      consumption, crashes, ledger loss and revocation.

For every property the script records the query, the assumptions, the solver result, a SAT control (the
property is not vacuous: the guarded behaviour is reachable) and a mutant (the property fails when the
control is removed). UNSAT means: no counterexample exists IN THIS MODEL under the stated assumptions. It is
not a proof of the Python code, the kernel, Landlock, seccomp, SQLite or Ed25519. The abstraction boundary of
each model is stated in its ``assumptions``.

Run:  python3 verification/sovereign/e7_cain_talos_z3.py [--json OUT]
Exit: 0 only if every property holds, every control is SAT and every mutant is detected.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import z3

SCHEMA = "cain42.sovereign.evo07.formal.v1"

# (guard, verdict returned when the guard fails). Order = order of checks in TalosVerifyKernel._verify.
CHAIN: List[Tuple[str, str]] = [
    ("structure", "MALFORMED"),
    ("protocol", "INDETERMINATE"),
    ("algorithm", "INVALID_SIGNATURE"),
    ("trust_root", "INVALID_SIGNATURE"),
    ("signature", "INVALID_SIGNATURE"),
    ("issuer", "INVALID_SIGNATURE"),
    ("key_window", "INVALID_SIGNATURE"),
    ("clock", "INDETERMINATE"),
    ("ttl", "INDETERMINATE"),
    ("not_expired", "EXPIRED"),
    ("not_future", "INDETERMINATE"),
    ("ledger_lookup", "INDETERMINATE"),
    ("key_not_revoked", "REVOKED"),
    ("decision_not_revoked", "REVOKED"),
    ("not_deny", "DENY"),
    ("audience", "IDENTITY_MISMATCH"),
    ("principal", "IDENTITY_MISMATCH"),
    ("tenant", "IDENTITY_MISMATCH"),
    ("agent", "IDENTITY_MISMATCH"),
    ("session", "IDENTITY_MISMATCH"),
    ("action", "SCOPE_MISMATCH"),
    ("target", "SCOPE_MISMATCH"),
    ("policy_version", "POLICY_MISMATCH"),
    ("policy_digest", "POLICY_MISMATCH"),
    ("profile", "ENFORCEMENT_UNAVAILABLE"),
    ("approval", "DENY"),
    ("request_valid", "MALFORMED"),
    ("binding", "SCOPE_MISMATCH"),
    ("scope", "SCOPE_MISMATCH"),
    ("durable_ledger", "ENFORCEMENT_UNAVAILABLE"),
    ("consume_available", "INDETERMINATE"),
    ("nonce_fresh", "REPLAYED"),
    ("no_clock_rollback", "INDETERMINATE"),
    ("floor", "REVOKED"),
]
GUARDS = [g for g, _ in CHAIN]
PRE_AUTH = GUARDS[:GUARDS.index("signature") + 1]        # checks that run on unauthenticated input
SANDBOX_CONTROLS = ["launcher_ready", "pdeathsig", "namespaces", "net_isolation", "rlimits", "capabilities_zero",
                    "no_new_privs", "landlock_fs", "landlock_denial_observed", "landlock_tcp", "seccomp_filter",
                    "seccomp_unix_denial_observed", "pid_namespace_init", "pid_namespace_verified_by_parent"]
VERDICTS = ["ALLOW", "DENY", "EXPIRED", "REPLAYED", "INVALID_SIGNATURE", "IDENTITY_MISMATCH", "SCOPE_MISMATCH",
            "POLICY_MISMATCH", "REVOKED", "INDETERMINATE", "ENFORCEMENT_UNAVAILABLE", "MALFORMED"]


def predict(state: Dict[str, bool], chain: Optional[List[Tuple[str, str]]] = None) -> str:
    """The decision procedure as plain Python: verdict of the first failing guard, else ALLOW."""
    for guard, verdict in (chain or CHAIN):
        if not state.get(guard, True):
            return verdict
    return "ALLOW"


# z3 has one global context and refuses to declare the same enumeration sort twice, so loading this file a second
# time (the e7 and e8 formal-link tests both load it by path, under different module names) used to abort test
# collection. Declare once per process and reuse.
if getattr(z3, "_cain_e7_verdict_sort", None) is None:
    z3._cain_e7_verdict_sort = z3.EnumSort("VerdictE7", VERDICTS)
Verdict, _VERDICT_CONSTS = z3._cain_e7_verdict_sort
VC = dict(zip(VERDICTS, _VERDICT_CONSTS))


def guard_vars(suffix: str = "") -> Dict[str, Any]:
    return {g: z3.Bool(g + suffix) for g in GUARDS}


def verdict_term(v: Dict[str, Any], drop: str = "") -> Any:
    term = VC["ALLOW"]
    for guard, verdict in reversed(CHAIN):
        if guard == drop:
            continue                                   # the mutant: this check is not performed
        term = z3.If(z3.Not(v[guard]), VC[verdict], term)
    return term


def _check(*constraints: Any) -> str:
    s = z3.Solver()
    s.set("timeout", 20000)
    s.add(*constraints)
    return str(s.check())


def _prop(pid: str, title: str, represents: str, assumptions: str, query: Any, control: Any, mutant: Any,
          expect_mutant: str = "sat") -> Dict[str, Any]:
    t0 = time.perf_counter()
    result, control_r, mutant_r = _check(query), _check(control), _check(mutant)
    holds = result == "unsat" and control_r == "sat" and mutant_r == expect_mutant
    text = z3.simplify(query).sexpr() if z3.is_expr(query) else str(query)
    return {"id": pid, "title": title, "represents": represents, "assumptions": assumptions,
            "counterexample_query": text if len(text) < 1500 else text[:1500] + " ...",
            "query_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "result": result, "control_sat": control_r, "mutant_result": mutant_r, "mutant_expected": expect_mutant,
            "holds": holds, "kind": "z3", "seconds": round(time.perf_counter() - t0, 4)}


def m1_properties() -> List[Dict[str, Any]]:
    v = guard_vars()
    verdict = verdict_term(v)
    out = []
    groups = [
        ("F7-01", "No ALLOW without a valid signature by a configured trust root, bound issuer and key window",
         ["algorithm", "trust_root", "signature", "issuer", "key_window"]),
        ("F7-02", "No ALLOW on malformed, legacy or unknown-protocol envelopes", ["structure", "protocol"]),
        ("F7-03", "No ALLOW without a usable clock, outside the validity window, or beyond the lifetime bound",
         ["clock", "ttl", "not_expired", "not_future"]),
        ("F7-04", "No ALLOW for a revoked key, revoked decision, or an envelope under the invalidation floor",
         ["key_not_revoked", "decision_not_revoked", "floor"]),
        ("F7-05", "No ALLOW on any identity mismatch (audience, principal, tenant, agent, session)",
         ["audience", "principal", "tenant", "agent", "session"]),
        ("F7-06", "No ALLOW on action or target mismatch", ["action", "target"]),
        ("F7-07", "Exact authorization-to-execution binding: no ALLOW unless the request to be run is valid, "
                  "hashes to the signed parameters_digest, and lies inside the signed scope",
         ["request_valid", "binding", "scope"]),
        ("F7-08", "No ALLOW on policy version or digest mismatch", ["policy_version", "policy_digest"]),
        ("F7-09", "CAIN DENY is terminal; REQUIRE_APPROVAL needs a verified approval", ["not_deny", "approval"]),
        ("F7-10", "Replay resistance: no ALLOW for a consumed nonce", ["nonce_fresh"]),
        ("F7-11", "Fail closed on ledger failure, non-durable ledger, or clock rollback",
         ["ledger_lookup", "durable_ledger", "consume_available", "no_clock_rollback"]),
        ("F7-12", "No ALLOW for an unsupported enforcement profile", ["profile"]),
    ]
    for pid, title, guards in groups:
        violated = z3.Or([z3.Not(v[g]) for g in guards])
        # Mutant: the checks in this group are all skipped. The property must then fail (SAT).
        mv = VC["ALLOW"]
        for guard, verd in reversed(CHAIN):
            if guard not in guards:
                mv = z3.If(z3.Not(v[guard]), VC[verd], mv)
        out.append(_prop(
            pid, title, "TalosVerifyKernel._verify, steps for: " + ", ".join(guards),
            "Each check is abstracted to one Boolean that is true iff the real check passes. The model says "
            "nothing about whether the real check computes that Boolean correctly (e.g. that Ed25519 verification "
            "is sound); that link is the differential test E7-F-LINK-*.",
            z3.And(verdict == VC["ALLOW"], violated),
            z3.And(verdict == VC["ALLOW"], z3.And([v[g] for g in guards])),
            z3.And(mv == VC["ALLOW"], violated)))
    # Every individual guard is load-bearing, and every verdict value is reachable.
    per_guard = {g: _check(verdict_term(v, drop=g) == VC["ALLOW"], z3.Not(v[g])) for g in GUARDS}
    reach = {name: _check(verdict == VC[name]) for name in VERDICTS}
    out.append({"id": "F7-13", "title": "Every one of the %d checks is individually necessary and every verdict "
                "value is reachable" % len(GUARDS), "represents": "the whole decision procedure", "kind": "z3",
                "assumptions": "Same abstraction as F7-01..12.",
                "counterexample_query": "for each guard g: verdict_without(g) == ALLOW and not g  (expected SAT)",
                "query_sha256": hashlib.sha256(json.dumps(CHAIN).encode()).hexdigest(),
                "result": "unsat" if _check(verdict == VC["ALLOW"], z3.Or([z3.Not(v[g]) for g in GUARDS])) == "unsat" else "sat",
                "control_sat": "sat" if all(r == "sat" for r in reach.values()) else "unsat",
                "mutant_result": "sat" if all(r == "sat" for r in per_guard.values()) else "unsat",
                "mutant_expected": "sat", "per_guard_mutants": per_guard, "verdict_reachability": reach,
                "holds": all(r == "sat" for r in per_guard.values()) and all(r == "sat" for r in reach.values()),
                "seconds": 0.0})
    return out


def m2_execution_gate() -> Dict[str, Any]:
    v = guard_vars()
    c = {name: z3.Bool("ctl_" + name) for name in SANDBOX_CONTROLS}
    intent, fault = z3.Bool("intent_recorded"), z3.Bool("worker_boundary_fault")
    allow = verdict_term(v) == VC["ALLOW"]
    delivered = z3.And(allow, intent, z3.Not(fault), z3.And(list(c.values())))
    weak = z3.And(allow, z3.Not(fault), z3.And([c[n] for n in SANDBOX_CONTROLS if n != "landlock_denial_observed"]))
    bad = z3.Or(z3.Not(allow), z3.Not(intent), fault, z3.Or([z3.Not(x) for x in c.values()]))
    return _prop("F7-14", "The request is delivered to the worker only after ALLOW, a recorded execution intent "
                 "and every required sandbox control being measured (fail closed on verifier, ledger, worker and "
                 "sandbox failure)", "TalosVerifyKernel.execute + talos_worker.run_confined/required_controls_missing",
                 "Controls are Booleans meaning 'the launcher reported it measured this control' (and, for the PID "
                 "namespace, 'the parent verified it in /proc'). The model does not establish that a measured "
                 "control is effective against a given attack; the isolation tests E7-W-* observe that.",
                 z3.And(delivered, bad), delivered, z3.And(weak, bad))


def m3_scope() -> Dict[str, Any]:
    bits = 16
    rp, cp, rw, cw, rports, cports = (z3.BitVec(n, bits) for n in ("req_r", "ceil_r", "req_w", "ceil_w", "req_p", "ceil_p"))
    rnet, cnet = z3.Bools("req_net ceil_net")
    rmem, cmem, rt, ct = z3.Ints("req_mem ceil_mem req_t ceil_t")
    net = z3.And(rnet, cnet, (rports & cports) != 0)
    eff_r, eff_w = rp & cp, rw & cw
    eff_p = z3.If(net, rports & cports, z3.BitVecVal(0, bits))
    eff_mem, eff_t = z3.If(rmem < cmem, rmem, cmem), z3.If(rt < ct, rt, ct)
    widened = z3.Or(eff_r & ~cp != 0, eff_w & ~cw != 0, eff_p & ~cports != 0, z3.And(net, z3.Not(cnet)),
                    eff_mem > cmem, eff_t > ct)
    mut_w = rw | cw                                                # the mutant: union instead of intersection
    return _prop("F7-15", "Scope monotonicity / privilege attenuation: the effective scope never exceeds the rule "
                 "ceiling in read paths, write paths, network, ports, memory or time",
                 "CainJitDecisionEngine._attenuate_scope and ResourceScope.is_within",
                 "Path sets and port sets are modelled as 16-bit sets (membership of a path under a ceiling root is "
                 "one bit); the component-wise path comparison itself is tested, not modelled (E7-A-090).",
                 widened, z3.And(eff_r != 0, eff_w != 0, net), mut_w & ~cw != 0)


def m4_floor() -> Dict[str, Any]:
    iat, t_consume, created, allowance = z3.Ints("iat t_consume created allowance")
    env = z3.And(allowance >= 0, t_consume <= created,              # consumed in the old ledger, no later than the
                 iat <= t_consume + allowance)                      # creation second; old verifier's skew rule
    floor = created + 1
    accepted_new = z3.Not(iat - allowance < floor)
    accepted_mut = z3.Not(iat < floor)                              # the rule before the fix found in this evolution
    return _prop("F7-16", "A replaced or newly created ledger cannot be used to replay: any envelope the old "
                 "ledger could have consumed is refused by the new one (also covers the emergency floor)",
                 "TalosDurableLedger._create_schema / consume_authorization_atomic floor rule",
                 "Integer seconds. Assumes the verifier that accepted the envelope enforced iat <= now + allowance "
                 "and that the old consumption happened no later than the new ledger's creation second. Does NOT "
                 "cover restoring an older copy of the same ledger without raising the floor (documented limit).",
                 z3.And(env, accepted_new), z3.And(allowance == 5, iat == created + 6, accepted_new),
                 z3.And(env, accepted_mut))


def m5_lifetime() -> Dict[str, Any]:
    iat, exp, now, tol, max_ttl = z3.Ints("iat exp now tol max_ttl")
    accepted = z3.And(tol >= 0, max_ttl > 0, exp > iat, exp - iat <= max_ttl, now <= exp, iat <= now + tol)
    mut = z3.And(tol >= 0, max_ttl > 0, exp > iat, now <= exp, iat <= now + tol)      # lifetime bound dropped
    return _prop("F7-17", "Bounded validity: an accepted envelope has at most max_ttl + tolerance seconds left, "
                 "and none after exp", "TalosVerifyKernel._verify step 7 and validate_envelope (exp > iat)",
                 "Integer seconds on the kernel's own clock. A clock moved backwards is outside this model; the "
                 "ledger high-water mark (X-series, E7-A-044) covers rollback.",
                 z3.And(accepted, exp - now > max_ttl + tol), z3.And(accepted, exp - now == max_ttl),
                 z3.And(mut, exp - now > max_ttl + tol))


def m6_noninterference() -> Dict[str, Any]:
    a, b = guard_vars("_a"), guard_vars("_b")
    same_pre = z3.And([a[g] == b[g] for g in PRE_AUTH])
    unauth = z3.Or([z3.Not(a[g]) for g in PRE_AUTH])
    va, vb = verdict_term(a), verdict_term(b)
    # Mutant: revocation lookup moved before the signature check (the Evolution 5/6 order).
    order = [c for c in CHAIN if c[0] in ("key_not_revoked", "decision_not_revoked")] + \
            [c for c in CHAIN if c[0] not in ("key_not_revoked", "decision_not_revoked")]

    def term(v):
        t = VC["ALLOW"]
        for guard, verdict in reversed(order):
            t = z3.If(z3.Not(v[guard]), VC[verdict], t)
        return t
    return _prop("F7-18", "No oracle before authentication: for an envelope that fails a pre-authentication check, "
                 "the verdict is the same whatever the ledger, identity, policy or scope state is",
                 "ordering of TalosVerifyKernel._verify (signature before any ledger read)",
                 "Covers the verdict value only, not timing.",
                 z3.And(same_pre, unauth, va != vb), z3.And(same_pre, unauth, va == vb),
                 z3.And(same_pre, unauth, term(a) != term(b)))


# ----------------------------------------------------------------------------------------------------------
# Bounded explicit-state exploration. Small transition systems, every interleaving enumerated.
# ----------------------------------------------------------------------------------------------------------

def _explore(initial: Tuple, step: Callable[[Tuple], List[Tuple]], bad: Callable[[Tuple], bool],
             limit: int = 2_000_000) -> Dict[str, Any]:
    seen, frontier, violation = {initial}, [initial], None
    while frontier:
        s = frontier.pop()
        if bad(s):
            violation = s
            break
        for n in step(s):
            if n not in seen:
                if len(seen) >= limit:
                    return {"states": len(seen), "violation": "STATE_LIMIT", "complete": False}
                seen.add(n)
                frontier.append(n)
    return {"states": len(seen), "violation": violation, "complete": violation is None}


def x_concurrent_consume(workers: int, atomic: bool, bad=None) -> Dict[str, Any]:
    """N verifiers hold the same valid envelope. State: (consumed, executions, pcs). pc: 0 start, 1 checked
    'not consumed' (non-atomic variant only), 2 done."""
    def step(s):
        consumed, execs, pcs = s
        out = []
        for i, pc in enumerate(pcs):
            def with_pc(v, c=consumed, e=execs):
                return (c, e, pcs[:i] + (v,) + pcs[i + 1:])
            if pc == 0:
                if atomic:                                   # check-and-insert is one transaction
                    out.append((True, execs + 1, pcs[:i] + (2,) + pcs[i + 1:]) if not consumed else with_pc(2))
                else:
                    out.append(with_pc(1) if not consumed else with_pc(2))
            elif pc == 1:                                    # insert + execute, after a separate check
                out.append((True, execs + 1, pcs[:i] + (2,) + pcs[i + 1:]))
        return out
    return _explore((False, 0, (0,) * workers), step, bad or (lambda s: s[1] > 1))


def x_crash_recovery(durable: bool, floor_rule: bool, bad=None) -> Dict[str, Any]:
    """One envelope, a verifier that can crash at any point and restart up to twice. State:
    (ledger_has_nonce, intent, executions, phase, restarts, vouches). The durable ledger keeps its rows over a
    crash; the volatile one loses them. ``vouches`` is false once a ledger lost history: with the floor rule
    such a ledger refuses the (old) envelope."""
    def step(s):
        has, intent, execs, phase, restarts, vouches = s
        out = []
        if phase == "idle":
            if not has and (vouches or not floor_rule):
                out.append((True, "AUTHORIZED", execs, "consumed", restarts, vouches))
        elif phase == "consumed":
            out.append((has, "STARTED", execs, "started", restarts, vouches))
        elif phase == "started":
            out.append((has, "STARTED", execs + 1, "ran", restarts, vouches))
        elif phase == "ran":
            out.append((has, "COMPLETED", execs, "done", restarts, vouches))
        if restarts < 2 and phase != "idle":                 # crash + restart at any point after the first step
            if durable:
                out.append((has, intent, execs, "idle", restarts + 1, vouches))
            else:
                out.append((False, None, execs, "idle", restarts + 1, False))
        return out
    return _explore((False, None, 0, "idle", 0, True), step, bad or (lambda s: s[2] > 1))


def x_revocation(check_inside_txn: bool, bad=None) -> Dict[str, Any]:
    """Revocation commits at an arbitrary point relative to a verifier. Bad state: the action executed although
    the revocation had committed before the consumption transaction began."""
    def step(s):
        revoked, pc, revoked_before_txn, executed = s
        out = []
        if not revoked:
            out.append((True, pc, pc <= 1, executed))        # pc<=1: the consume transaction has not begun
        if pc == 0:                                          # pre-check outside the transaction
            out.append((revoked, 1 if not revoked else 9, revoked_before_txn, executed))
        elif pc == 1:                                        # the consume transaction
            if check_inside_txn and revoked:
                out.append((revoked, 9, revoked_before_txn, executed))
            else:
                out.append((revoked, 2, revoked_before_txn, True))
        return out
    return _explore((False, 0, False, False), step, bad or (lambda s: s[3] and s[2]))


def x_execution_states(retry_uncertain: bool = False, bad=None) -> Dict[str, Any]:
    """The execution-intent state machine, including crash + reconcile. Bad state: the same authorised
    execution is started twice. The mutant lets an UNCERTAIN execution be started again (automatic retry)."""
    trans = {"AUTHORIZED": ("STARTED", "ABORTED"),
             "STARTED": ("COMPLETED", "FAILED", "TIMED_OUT", "UNCERTAIN", "ABORTED")}
    if retry_uncertain:
        trans["UNCERTAIN"] = ("STARTED",)

    def step(s):
        state, starts = s
        return [(n, starts + (1 if n == "STARTED" else 0)) for n in trans.get(state, ())]
    return _explore(("AUTHORIZED", 0), step, bad or (lambda s: s[1] > 1))


def x_properties() -> List[Dict[str, Any]]:
    out = []

    def add(pid, title, represents, assumptions, real, mutant, control_ok):
        holds = real["complete"] and real["violation"] is None and mutant["violation"] not in (None, "STATE_LIMIT") \
            and control_ok
        out.append({"id": pid, "title": title, "represents": represents, "assumptions": assumptions,
                    "kind": "explicit-state", "result": "no_violation" if real["violation"] is None else "violation",
                    "states_explored": real["states"], "exhaustive": real["complete"],
                    "control_sat": "sat" if control_ok else "unsat",
                    "mutant_result": "violation_found" if mutant["violation"] not in (None, "STATE_LIMIT") else "none",
                    "mutant_expected": "violation_found", "mutant_counterexample": repr(mutant["violation"]),
                    "holds": holds})
    real = [x_concurrent_consume(n, True) for n in (2, 3, 4)]
    agg = {"states": sum(r["states"] for r in real), "complete": all(r["complete"] for r in real),
           "violation": next((r["violation"] for r in real if r["violation"] is not None), None)}
    add("F7-19", "Concurrent consumption: with 2, 3 or 4 verifiers holding one envelope, at most one execution in "
        "every interleaving", "TalosDurableLedger.consume_authorization_atomic (BEGIN IMMEDIATE)",
        "Check-and-insert is one atomic step, as SQLite provides for one database file on one host. Not a model of "
        "two ledger files or two hosts.", agg, x_concurrent_consume(2, False),
        x_concurrent_consume(3, True, bad=lambda s: s[1] == 1)["violation"] is not None)
    add("F7-20", "Crash, restart and retry at any point never yield a second execution (durable ledger; and a "
        "ledger that lost its history refuses the envelope under the floor rule)",
        "ledger durability + new-ledger invalidation floor + kernel.execute ordering",
        "Up to two crashes. 'Durable' assumes a committed SQLite transaction survives the crash. The volatile "
        "variant models ledger loss/replacement, not restore of an older copy.",
        {"states": x_crash_recovery(True, True)["states"] + x_crash_recovery(False, True)["states"],
         "complete": x_crash_recovery(True, True)["complete"] and x_crash_recovery(False, True)["complete"],
         "violation": x_crash_recovery(True, True)["violation"] or x_crash_recovery(False, True)["violation"]},
        x_crash_recovery(False, False),
        x_crash_recovery(True, True, bad=lambda s: s[2] == 1 and s[3] == "done")["violation"] is not None)
    add("F7-21", "Revocation ordering: a revocation committed before the consumption transaction began always "
        "prevents execution", "revocation re-checked inside consume_authorization_atomic",
        "A revocation that commits after consumption does not stop an execution already authorised (bounded by "
        "the scope's wall-clock limit; cancellation of a running worker is not implemented).",
        x_revocation(True), x_revocation(False),
        x_revocation(True, bad=lambda s: s[3] and not s[0])["violation"] is not None
        and x_revocation(True, bad=lambda s: s[1] == 9)["violation"] is not None)
    es = x_execution_states()
    add("F7-22", "Ambiguous outcomes: an execution intent is started at most once; terminal states (including "
        "UNCERTAIN after a crash) never change, so nothing is retried automatically",
        "talos_ledger._TRANSITIONS, transition_execution, reconcile_incomplete",
        "State machine only; that the kernel calls it in this order is tested (E7-L-010..012, E7-E-038).",
        es, x_execution_states(retry_uncertain=True),
        all(x_execution_states(bad=lambda s, t=t: s[0] == t)["violation"] is not None
            for t in ("COMPLETED", "FAILED", "TIMED_OUT", "ABORTED", "UNCERTAIN")))
    return out


def run_all() -> Dict[str, Any]:
    t0 = time.perf_counter()
    props = m1_properties() + [m2_execution_gate(), m3_scope(), m4_floor(), m5_lifetime(), m6_noninterference()] \
        + x_properties()
    return {
        "schema": SCHEMA,
        "solver": "z3 " + z3.get_version_string(),
        "python": sys.version.split()[0],
        "model_file_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
        "decision_chain": CHAIN,
        "sandbox_controls": SANDBOX_CONTROLS,
        "properties": props,
        "summary": {"total": len(props), "holding": sum(1 for p in props if p["holds"]),
                    "not_holding": [p["id"] for p in props if not p["holds"]]},
        "interpretation": "UNSAT / no_violation means no counterexample exists within the encoded model and its "
                          "stated assumptions. It is a local model result, not a proof of the implementation and "
                          "not evidence of production enforcement.",
        "seconds": round(time.perf_counter() - t0, 3),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args()
    res = run_all()
    for p in res["properties"]:
        print(f"{p['id']}  {'HOLDS' if p['holds'] else 'FAILS'}  result={p['result']} control={p['control_sat']} "
              f"mutant={p['mutant_result']}  {p['title'][:88]}")
    print(f"{res['summary']['holding']}/{res['summary']['total']} properties hold ({res['solver']}, {res['seconds']}s)")
    if args.json:
        with open(args.json, "w") as f:
            json.dump(res, f, indent=2, sort_keys=True)
    return 0 if not res["summary"]["not_holding"] else 1


if __name__ == "__main__":
    sys.exit(main())
