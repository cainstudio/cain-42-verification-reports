"""Formal model of the Sovereign Evolution 9 additions.

Covers: decision receipts vs authorization, the write precondition (time of check / time of use), policy-change
governance (threshold approval, proposer exclusion, invariants, stale proposals, lineage, version pinning),
impact tiers, emergency denies, the empty-rule-set fix, single-use consumption across processes, and the
OpenShell executor's no-fallback rule.

Each property has three solver runs:
  query    the counterexample (UNSAT wanted: no counterexample IN THIS MODEL)
  control  the guarded behaviour is reachable (SAT: the property is not vacuous)
  mutant   the model with the control removed or weakened (SAT: the property detects that weakening);
           the mutant's model is kept as a witness, which is the counterexample a test should reproduce.

What this does not establish: that the Python implements these Booleans and functions correctly. Digests and
signatures are modelled as injective / unforgeable functions; SQLite's BEGIN IMMEDIATE is modelled as a total
order of transactions. The implementation link is the ``impl`` and ``tests`` fields, checked by
tests/sovereign/evolution_09/test_e9_formal_link.py (the functions exist, the tests exist and pass), and the
mutation run (scripts/sovereign/mutation_e9.py), which breaks the same controls in the code.

Run:  python3 verification/sovereign/e9_governance_receipts_z3.py [--json OUT]
Exit: 0 only if every property holds, every control is SAT and every mutant is detected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from typing import Any, Callable, Dict, List

import z3

SCHEMA = "cain42.sovereign.evo09.formal.v1"


def _solve(*c: Any):
    s = z3.Solver()
    s.set("timeout", 20000)
    s.add(*c)
    r = s.check()
    return str(r), (s.model() if r == z3.sat else None)


def _witness(m) -> Dict[str, str]:
    if m is None:
        return {}
    return {str(d): str(m[d]) for d in sorted(m.decls(), key=str)[:24]}


PROPS: List[Dict[str, Any]] = []


def prop(pid: str, title: str, impl: List[str], tests: List[str], assumptions: str):
    def deco(fn: Callable[[], tuple]):
        PROPS.append({"id": pid, "title": title, "impl": impl, "tests": tests, "assumptions": assumptions, "fn": fn})
        return fn
    return deco


# ------------------------------------------------------------------------------------------- receipts
Key = z3.DeclareSort("Key")
Domain = z3.DeclareSort("Domain")


@prop("E9-F01", "A decision receipt never authorizes execution",
      ["cain/talos/talos_receipts.py:signing_input", "cain/talos/talos_gate_service.py:Gate.__init__ (receipt_key)",
       "cain/talos/talos_kernel.py:TalosVerifyKernel._verify (steps 4-5)"],
      ["E9-R-004"], "signatures are unforgeable: a signature verifies only for (key, domain, message) it was made with")
def _f01():
    issuer, receipt_key, signer = z3.Consts("issuer receipt_key signer", Key)
    d_env, d_rcpt, sdom = z3.Consts("d_env d_rcpt sdom", Domain)
    presented_is_receipt = z3.Bool("presented_is_receipt")
    # the kernel accepts a signature only by its trust root, over the envelope domain
    accepted = z3.And(signer == issuer, sdom == d_env)
    world = z3.And(z3.Implies(presented_is_receipt, z3.And(signer == receipt_key, sdom == d_rcpt)))
    sep = z3.And(issuer != receipt_key, d_env != d_rcpt)
    q = z3.And(world, sep, accepted, presented_is_receipt)
    control = z3.And(world, sep, accepted, z3.Not(presented_is_receipt))
    mutant = z3.And(world, issuer == receipt_key, d_env == d_rcpt, accepted, presented_is_receipt)
    return q, control, mutant


@prop("E9-F02", "A verified refusal receipt never claims a run",
      ["cain/talos/talos_receipts.py:verify_receipt"], ["E9-R-006", "E9-R-003"],
      "states are the ledger's execution states")
def _f02():
    S = z3.Datatype("ExecState")
    for n in ("NOT_EXECUTED", "ABORTED", "UNCERTAIN", "COMPLETED", "FAILED", "TIMED_OUT"):
        S.declare(n)
    S = S.create()
    st, allow = z3.Const("state", S), z3.Bool("verdict_allow")
    ok_refusal = z3.Or(st == S.NOT_EXECUTED, st == S.ABORTED, st == S.UNCERTAIN)
    verified = z3.Or(allow, ok_refusal)
    claims_run = z3.Or(st == S.COMPLETED, st == S.FAILED, st == S.TIMED_OUT)
    return (z3.And(verified, z3.Not(allow), claims_run), z3.And(verified, allow, claims_run),
            z3.And(z3.BoolVal(True), z3.Not(allow), claims_run))


# ------------------------------------------------------------------------------------------- precondition
@prop("E9-F03", "A write with a precondition replaces only the content it was authorised against, even if the "
      "file changes after authorization",
      ["cain/talos/talos_sandbox_launcher.py:_payload FS_WRITE", "cain/talos/cain_talos_protocol.py:ExecutionRequest"],
      ["E9-T-001", "E9-T-002", "E9-T-003"], "the compare and the write use one descriptor under an exclusive lock; "
      "a writer that ignores advisory locks is outside the model")
def _f03():
    pre, c_auth, c_open = z3.Ints("precondition content_at_authorization content_at_open")
    written = z3.Bool("written")
    impl = written == (c_open == pre)                # launcher compares the content it opened
    weak = written == (c_auth == pre)                # time-of-check variant
    return (z3.And(impl, written, c_open != pre), z3.And(impl, written, c_auth != c_open),
            z3.And(weak, written, c_open != pre))


@prop("E9-F04", "The precondition is inside the signed request digest",
      ["cain/talos/cain_talos_protocol.py:ExecutionRequest.to_dict/digest", "cain/talos/talos_kernel.py:_verify step 16"],
      ["E9-T-004", "E9-T-005"], "the digest is injective on the canonical request")
def _f04():
    # The digest is a constructor over (body, precondition): injective by construction, no quantifier needed.
    Dg = z3.Datatype("RequestDigest")
    Dg.declare("d", ("body", z3.IntSort()), ("pre", z3.IntSort()))
    Dg = Dg.create()
    b, pa, pb = z3.Ints("body pre_authorised pre_presented")
    accepted = Dg.d(b, pa) == Dg.d(b, pb)
    accepted_weak = Dg.d(b, 0) == Dg.d(b, 0)        # weakened: the precondition is not in the digest
    return z3.And(accepted, pa != pb), accepted, z3.And(accepted_weak, pa != pb)


# ------------------------------------------------------------------------------------------- governance
@prop("E9-F05", "A policy version activates only with the threshold of distinct trusted approvers, the proposer "
      "excluded", ["cain/talos/talos_policy_governance.py:counted_approvers", "...:activate"],
      ["E9-G-001", "E9-G-005"], "three approver identities, threshold 2; signatures unforgeable")
def _f05():
    signed = [z3.Bool(f"signed_{i}") for i in range(3)]
    trusted = [z3.Bool(f"trusted_{i}") for i in range(3)]
    proposer = z3.Int("proposer")
    good = [z3.And(signed[i], trusted[i], proposer != i) for i in range(3)]
    # implementation: activate counts trusted signers other than the proposer
    active = z3.Sum([z3.If(g, 1, 0) for g in good]) >= 2
    # weakened: the proposer's own signature counts
    active_weak = z3.Sum([z3.If(z3.And(signed[i], trusted[i]), 1, 0) for i in range(3)]) >= 2
    # the property, stated independently: two DIFFERENT approvers, neither the proposer, signed
    two_others = z3.Or([z3.And(good[i], good[j]) for i in range(3) for j in range(i + 1, 3)])
    rng = z3.And(proposer >= 0, proposer <= 2)
    return (z3.And(rng, active, z3.Not(two_others)), z3.And(rng, active),
            z3.And(rng, active_weak, z3.Not(two_others)))


Tier = z3.Datatype("Tier")
for _t in ("READ_ONLY", "REVERSIBLE", "HIGH_IMPACT", "IRREVERSIBLE"):
    Tier.declare(_t)
Tier = Tier.create()


def _invariants(allow, tier, wildcard_tenant, within_ceiling, bare_star, drop=""):
    inv = {
        "INV-04": within_ceiling,
        "INV-05": z3.Not(z3.And(allow, z3.Or(tier == Tier.HIGH_IMPACT, tier == Tier.IRREVERSIBLE))),
        "INV-06": z3.Not(z3.And(allow, wildcard_tenant, tier != Tier.READ_ONLY)),
        "INV-07": z3.Not(z3.And(allow, bare_star)),
    }
    return z3.And([v for k, v in inv.items() if k != drop])


@prop("E9-F06", "An active policy never contains an ALLOW that the mandatory invariants forbid",
      ["cain/talos/talos_policy_governance.py:invariant_violations", "...:activate", "...:verify_bundle"],
      ["E9-G-003", "E9-G-009"], "one rule; invariants checked at activation and again at load")
def _f06():
    allow, wc, within, star = z3.Bools("allow wildcard_tenant within_ceiling bare_star")
    tier = z3.Const("tier", Tier)
    active = _invariants(allow, tier, wc, within, star)
    bad = z3.And(allow, tier == Tier.IRREVERSIBLE)
    return (z3.And(active, bad), z3.And(active, allow), z3.And(_invariants(allow, tier, wc, within, star, "INV-05"), bad))


@prop("E9-F07", "A HIGH_IMPACT or IRREVERSIBLE rule never yields an ALLOW envelope",
      ["cain/talos/cain_jit_engine.py:CainJitDecisionEngine.evaluate_proposal (tier_needs_approval)"],
      ["E9-G-012"], "the matched rule's tier is the one evaluated")
def _f07():
    rule_allow = z3.Bool("rule_allow")
    tier = z3.Const("tier", Tier)
    hi = z3.Or(tier == Tier.HIGH_IMPACT, tier == Tier.IRREVERSIBLE)
    env_allow = z3.And(rule_allow, z3.Not(hi))
    weak = rule_allow
    return z3.And(env_allow, hi), z3.And(env_allow, tier == Tier.REVERSIBLE), z3.And(weak, hi)


@prop("E9-F08", "An emergency deny dominates every rule; an empty rule set allows nothing",
      ["cain/talos/cain_jit_engine.py:evaluate_proposal (emergency_denies)", "...:__init__ (rules is not None)"],
      ["E9-G-006", "E9-G-011"], "rule matching is a Boolean per rule")
def _f08():
    em, rule_match, empty = z3.Bools("emergency_match rule_match empty_rules")
    default_allow = z3.Bool("default_rules_allow")
    allow = z3.And(z3.Not(em), z3.Not(empty), rule_match)
    weak = z3.And(z3.Not(em), z3.Or(z3.And(z3.Not(empty), rule_match), z3.And(empty, default_allow)))
    return (z3.And(allow, z3.Or(em, empty)), allow, z3.And(weak, z3.Or(em, empty)))


@prop("E9-F09", "The kernel accepts an envelope only from the policy version and digest it pins; a proposal "
      "applies only to the version it names",
      ["cain/talos/talos_kernel.py:_verify step 13", "cain/talos/talos_policy_governance.py:apply_proposal"],
      ["E9-G-004", "E9-G-007"], "versions are integers, digests injective")
def _f09():
    kv, ev, cur, base = z3.Ints("kernel_version envelope_version current_version proposal_base")
    accepted = kv == ev
    applied = base == cur
    return (z3.And(z3.Or(z3.And(accepted, kv != ev), z3.And(applied, base != cur))), z3.And(accepted, applied),
            z3.And(z3.BoolVal(True), kv != ev))


@prop("E9-F10", "A lineage verifies only if every state names its parent's digest",
      ["cain/talos/talos_policy_governance.py:verify_lineage"], ["E9-G-008"],
      "three versions; the state digest is injective")
def _f10():
    # A state's digest is modelled as the state itself (injective by construction).
    s0, s1, s1x, p1, p2 = z3.Ints("s0 s1 s1_edited parent_of_1 parent_of_2")
    ok = z3.And(p1 == s0, p2 == s1x)                 # verify_lineage: each parent field equals the digest before
    weak = p1 == s0                                  # weakened: only the root link is checked
    return (z3.And(ok, p2 == s1, s1x != s1), z3.And(ok, s1x == s1, p2 == s1), z3.And(weak, p2 == s1, s1x != s1))


# ------------------------------------------------------------------------------------------- replay, routes
@prop("E9-F11", "Concurrent presenters in separate processes: at most one consumption",
      ["cain/talos/talos_ledger.py:consume_authorization_atomic (BEGIN IMMEDIATE)"], ["E9-D-001", "E9-D-003"],
      "transactions are totally ordered (SQLite write lock on one host); NOT a cross-host claim")
def _f11():
    n = 3
    order = [z3.Int(f"order_{i}") for i in range(n)]
    seen = [z3.Bool(f"saw_consumed_{i}") for i in range(n)]
    ok = [z3.Bool(f"consumed_{i}") for i in range(n)]
    distinct = z3.And(z3.Distinct(order), *[z3.And(o >= 0, o < n) for o in order])
    serial = z3.And([seen[i] == z3.Or([z3.And(order[j] < order[i], ok[j]) for j in range(n) if j != i])
                     for i in range(n)])
    rule = z3.And([ok[i] == z3.Not(seen[i]) for i in range(n)])
    two = z3.Sum([z3.If(o, 1, 0) for o in ok]) >= 2
    racy = z3.And([ok[i] == z3.Not(seen[i]) for i in range(n)])  # every reader saw "unconsumed" (no lock)
    return (z3.And(distinct, serial, rule, two), z3.And(distinct, serial, rule, z3.Or(ok)),
            z3.And(z3.And([z3.Not(s) for s in seen]), racy, two))


@prop("E9-F12", "OpenShell never runs a command locally unless the executor is 'local'",
      ["platform-gateway/cain_openshell_gateway.py:execute_sandboxed_command / _execute_elsewhere"],
      ["E9-O-001", "E9-O-002"], "the executor value is read once per call")
def _f12():
    E = z3.Datatype("Executor")
    for n in ("local", "talos", "disabled", "other"):
        E.declare(n)
    E = E.create()
    ex, gate_ok = z3.Const("executor", E), z3.Bool("gate_ran")
    local_run = ex == E.local
    weak_local = z3.Or(ex == E.local, z3.And(ex == E.talos, z3.Not(gate_ok)))
    return (z3.And(local_run, ex != E.local), local_run, z3.And(weak_local, ex != E.local))


def run() -> Dict[str, Any]:
    out = []
    t_all = time.perf_counter()
    for p in PROPS:
        t0 = time.perf_counter()
        q, c, m = p["fn"]()
        r, _ = _solve(q)
        cr, _ = _solve(c)
        mr, mm = _solve(m)
        out.append({"id": p["id"], "title": p["title"], "impl": p["impl"], "linked_tests": p["tests"],
                    "assumptions": p["assumptions"], "result": r, "control_sat": cr, "mutant_result": mr,
                    "mutant_counterexample": _witness(mm),
                    "query_sha256": hashlib.sha256(z3.simplify(q).sexpr().encode()).hexdigest(),
                    "holds": r == "unsat" and cr == "sat" and mr == "sat", "seconds": round(time.perf_counter() - t0, 4)})
    return {"schema": SCHEMA, "z3_version": z3.get_version_string(), "properties": out,
            "holding": sum(1 for p in out if p["holds"]), "total": len(out),
            "seconds": round(time.perf_counter() - t_all, 3),
            "limits": "a model of the decision structure; it does not prove the Python, SQLite, Ed25519, Landlock "
                      "or the kernel, and says nothing about hosts other than one"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    rep = run()
    for p in rep["properties"]:
        print(f'{p["id"]}  {"HOLDS" if p["holds"] else "FAILS"}  result={p["result"]} control={p["control_sat"]} '
              f'mutant={p["mutant_result"]}  {p["title"][:90]}')
    print(f'{rep["holding"]}/{rep["total"]} properties hold (z3 {rep["z3_version"]}, {rep["seconds"]}s)')
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1, sort_keys=True)
    return 0 if rep["holding"] == rep["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
