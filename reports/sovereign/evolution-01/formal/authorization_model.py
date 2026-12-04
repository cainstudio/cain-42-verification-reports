#!/usr/bin/env python3
"""Sovereign Evolution 1 -- Z3 model of the authorization decision logic changed in this evolution.

Stand-alone: imports only z3 and the standard library (no CAIN code). Run:
    python3 authorization_model.py            # prints JSON results, exit 0 iff every result matches its expectation

WHAT IS MODELLED (hand-written abstraction, not extracted from source):
  * cain/continuum/hosted_pipeline.py  SovereignProofActionStage.evaluate, HostedGovernancePipeline.evaluate
    (first DENY wins, final ALLOW iff some stage ALLOWs) and HostedPipelineMiddleware strict mode.
  * cain/mcp_proxy.py  the ActionCapabilityToken branch of _evaluate_tool_call_legacy (containment check).
  Each predicate is a Boolean abstraction of one check in that code; the solver searches over every combination of
  inputs, two consecutive requests (for replay) and both code versions:
      FIXED  = the logic at commits c0b6a64b / 3eff02c2
      BEFORE = the logic at 6cfa3b9e (the mutant; it must reproduce the defects the regression tests reproduced)

METHOD: for each invariant we assert the FORBIDDEN state and ask for a satisfying assignment.
  UNSAT -> the forbidden state is unreachable *in this model, under its assumptions*.
  SAT   -> a counterexample exists (printed).        UNKNOWN -> never counted as a pass.
SAT never means ALLOW. A pass is UNSAT for FIXED; the BEFORE column shows the model is sensitive to the defect.

ASSUMPTIONS / ABSTRACTION LIMITS (also in LIMITATIONS of the report):
  A1 Ed25519 verification, SHA-256 digests and canonical JSON are ideal (a signature verifies iff made with the key).
  A2 Only the pinned key's holder can sign as the pinned key (key not compromised).
  A3 The NonceLedger is a single shared, durable set (true within one process; NOT true across the blue/green
     instances or if a write fails -- see T-S46-06).
  A4 Other pipeline stages are abstracted as free ALLOW/ABSTAIN/DENY outputs (any behaviour).
  A5 "EXECUTED" means the middleware calls call_next / the proxy forwards; what the tool then does is out of scope.
  A6 The model does not cover the LLM, the downstream tool, the OS, the kernel or the hardware.
"""
from __future__ import annotations

import json
import sys

import z3

RESULTS = []


def check(name, invariant, version, forbidden, expected, assumptions, extra=()):
    s = z3.Solver()
    s.set("timeout", 10000)
    for c in extra:
        s.add(c)
    s.add(forbidden)
    r = s.check()
    status = "SAT" if r == z3.sat else "UNSAT" if r == z3.unsat else "UNKNOWN"
    cex = None
    if r == z3.sat:
        m = s.model()
        cex = {str(d): str(m[d]) for d in sorted(m.decls(), key=str)}
    RESULTS.append({"property": name, "invariant": invariant, "version": version, "expected": expected,
                    "actual": status, "match": status == expected, "counterexample": cex,
                    "assumptions": assumptions, "smt2_sha256": __import__("hashlib").sha256(
                        s.to_smt2().encode()).hexdigest()})


B = z3.Bool

# --------------------------------------------------------------------------------------------------------------
# Hosted proof stage, request k in {1, 2}
# --------------------------------------------------------------------------------------------------------------


def proof_inputs(k):
    p = lambda n: B(f"r{k}_{n}")  # noqa: E731
    return {
        "present": p("proof_present"), "pinned_cfg": B("stage_pinned_configured"),
        "ledger_cfg": B("stage_ledger_configured"), "signed": p("signed"),
        "signer_is_pin": p("signer_is_pinned_key"), "sig_ok": p("signature_verifies"),
        "proved": p("proof_status_PROVED"), "tool_ok": p("tool_matches"),
        "args_bound": p("arguments_digest_nonempty"), "args_ok": p("arguments_digest_matches"),
        "agent_bound": p("agent_id_nonempty"), "agent_ok": p("agent_matches"),
        "tenant_bound": p("tenant_id_nonempty"), "tenant_ok": p("tenant_matches"),
        "bounded": p("valid_until_set"), "fresh": p("within_validity_window"),
        "nonce_set": p("nonce_nonempty"),
    }


def proof_stage(v, i, nonce_unused):
    """Returns (allow, deny) for the proof stage. nonce_unused: nonce not yet in the ledger."""
    if v == "FIXED":
        valid = z3.And(i["pinned_cfg"], i["ledger_cfg"], i["tool_ok"], i["args_bound"], i["args_ok"],
                       i["agent_bound"], i["agent_ok"], i["tenant_bound"], i["tenant_ok"], i["bounded"], i["fresh"],
                       i["nonce_set"], i["signed"], i["signer_is_pin"], i["sig_ok"], i["proved"], nonce_unused)
    else:  # BEFORE (6cfa3b9e): empty fields skip their checks; unpinned accepts any key; no ledger = no replay check
        replay_ok = z3.Or(z3.Not(i["ledger_cfg"]), z3.Not(i["nonce_set"]), nonce_unused)
        valid = z3.And(i["tool_ok"], z3.Or(z3.Not(i["args_bound"]), i["args_ok"]),
                       z3.Or(z3.Not(i["agent_bound"]), i["agent_ok"]), z3.Or(z3.Not(i["tenant_bound"]), i["tenant_ok"]),
                       z3.Or(z3.Not(i["bounded"]), i["fresh"]), replay_ok, i["signed"],
                       z3.Or(z3.Not(i["pinned_cfg"]), i["signer_is_pin"]), i["sig_ok"], i["proved"])
    allow = z3.And(i["present"], valid)
    deny = z3.And(i["present"], z3.Not(valid))
    return allow, deny


def genuinely_authorized(i, nonce_unused):
    """The ground truth an execution under strict mode must satisfy (independent of either code version)."""
    return z3.And(i["present"], i["pinned_cfg"], i["signed"], i["signer_is_pin"], i["sig_ok"], i["proved"],
                  i["tool_ok"], i["args_bound"], i["args_ok"], i["agent_bound"], i["agent_ok"], i["tenant_bound"],
                  i["tenant_ok"], i["bounded"], i["fresh"], i["nonce_set"], nonce_unused)


def executed(v, i, strict, other_allow, other_deny, nonce_unused, proof_stage_installed):
    allow_p, deny_p = proof_stage(v, i, nonce_unused)
    allow_p = z3.And(proof_stage_installed, allow_p)
    deny_p = z3.And(proof_stage_installed, deny_p)
    any_deny = z3.Or(other_deny, deny_p)
    final_allow = z3.And(z3.Not(any_deny), z3.Or(other_allow, allow_p))
    if v == "FIXED":
        strict_ok = z3.And(final_allow, allow_p)          # only the proof stage's own ALLOW satisfies strict mode
    else:
        strict_ok = final_allow                            # any stage's ALLOW did
    return z3.And(z3.Not(any_deny), z3.Or(z3.Not(strict), strict_ok)), allow_p


strict, other_allow, other_deny, installed = B("strict_mode"), B("other_stage_allow"), B("other_stage_deny"), B(
    "proof_stage_installed")
A_PIPE = ["A1", "A2", "A3", "A4", "A5", "A6"]

for v, exp in (("FIXED", "UNSAT"), ("BEFORE", "SAT")):
    i1 = proof_inputs(1)
    ex, _ = executed(v, i1, strict, other_allow, other_deny, z3.BoolVal(True), installed)
    # I1/I12: strict mode executes without a genuinely authorized proof
    check("strict_mode_executes_without_valid_proof", "I1,I12", v,
          z3.And(strict, ex, z3.Not(genuinely_authorized(i1, z3.BoolVal(True)))), exp, A_PIPE)
    # I8: strict mode executes although the proof's solver status is not PROVED (UNKNOWN / TIMEOUT / REFUTED)
    check("strict_mode_executes_with_unproved_status", "I8", v,
          z3.And(strict, ex, z3.Not(i1["proved"])), exp, A_PIPE)
    # I3: proof stage ALLOWs a proof not signed by the pinned key
    allow1, _ = proof_stage(v, i1, z3.BoolVal(True))
    check("proof_stage_allows_unpinned_signer", "I2,I3", v, z3.And(allow1, z3.Not(i1["signer_is_pin"])), exp, A_PIPE)
    # I5/I13: proof stage ALLOWs when the bound arguments differ or are unbound
    check("proof_stage_allows_unbound_or_changed_arguments", "I5,I13", v,
          z3.And(allow1, z3.Not(z3.And(i1["args_bound"], i1["args_ok"]))), exp, A_PIPE)
    # I6: proof stage ALLOWs for an unbound/different agent or tenant
    check("proof_stage_allows_other_principal", "I6", v,
          z3.And(allow1, z3.Not(z3.And(i1["agent_bound"], i1["agent_ok"], i1["tenant_bound"], i1["tenant_ok"]))),
          exp, A_PIPE)
    # I4: proof stage ALLOWs an expired or unbounded proof
    check("proof_stage_allows_expired_or_unbounded", "I4", v,
          z3.And(allow1, z3.Not(z3.And(i1["bounded"], i1["fresh"]))), exp, A_PIPE)

    # I10/I14: the SAME proof (identical inputs) allowed on two consecutive requests.
    # Ledger semantics: request 1 consumes the nonce iff the stage consumed it (FIXED: only on an otherwise valid
    # proof; BEFORE: whenever a ledger is configured and the nonce is non-empty, before the signature check).
    i2 = proof_inputs(2)
    same = [i1[k] == i2[k] for k in i1]
    a1, _ = proof_stage(v, i1, z3.BoolVal(True))
    a2, _ = proof_stage(v, i2, z3.BoolVal(False))      # second use: the nonce was consumed by the first ALLOW
    check("same_proof_allowed_twice", "I10,I14", v, z3.And(a1, a2, *same), exp, A_PIPE)

# The pinned-key ALLOW is NOT a reachability property of the code alone: model sensitivity check. If A2 is
# dropped (attacker holds the pinned key), FIXED is also bypassable -- reported, never hidden.
i1 = proof_inputs(1)
allow1, _ = proof_stage("FIXED", i1, z3.BoolVal(True))
check("FIXED_allows_attacker_holding_pinned_key", "I3 (A2 dropped)", "FIXED",
      z3.And(allow1, B("attacker_holds_pinned_key"), i1["signer_is_pin"]), "SAT", ["A1", "A3"],
      extra=[B("attacker_holds_pinned_key")])

# I15 anchor: a DENY from any stage is never executed (both versions).
for v in ("FIXED", "BEFORE"):
    i1 = proof_inputs(1)
    ex, _ = executed(v, i1, strict, other_allow, other_deny, z3.BoolVal(True), installed)
    check("any_stage_deny_is_executed", "I1", v, z3.And(ex, other_deny), "UNSAT", A_PIPE)

# --------------------------------------------------------------------------------------------------------------
# MCPGate capability-token branch (cain/mcp_proxy.py)
# --------------------------------------------------------------------------------------------------------------
tok_valid, princ_ok, granted, model_ok, params_ok, nonce_new = (B("token_signature_valid"), B("principal_key_registered_active"),
                                                                 B("identity_grants_tool"), B("model_continuity_ok"),
                                                                 B("action_hash_matches"), B("token_nonce_unused"))
contained, allowlist_allows = B("agent_quarantined_or_killswitch"), B("operator_allowlist_allows")
A_MCP = ["A1", "A2", "A5", "A6", "A7: quarantine state readable and current at decision time"]


def cap_allow(v):
    base = z3.And(tok_valid, princ_ok, granted, model_ok, params_ok, nonce_new)
    return z3.And(base, z3.Not(contained)) if v == "FIXED" else base


for v, exp in (("FIXED", "UNSAT"), ("BEFORE", "SAT")):
    check("mcpgate_token_forwards_contained_agent", "I1,I12", v, z3.And(cap_allow(v), contained), exp, A_MCP)
# Open item D-S46-11, reported honestly: the operator allowlist is still not applied on the token path.
check("mcpgate_token_overrides_operator_allowlist (OPEN D-S46-11)", "I11,I12", "FIXED",
      z3.And(cap_allow("FIXED"), z3.Not(allowlist_allows)), "SAT", A_MCP)
check("mcpgate_token_executes_with_changed_parameters", "I5,I13", "FIXED",
      z3.And(cap_allow("FIXED"), z3.Not(params_ok)), "UNSAT", A_MCP)

print(json.dumps({"schema": "cain42.sovereign.evo01.z3_results.v1", "z3_version": z3.get_version_string(),
                  "results": RESULTS}, indent=2))
sys.exit(0 if all(r["match"] for r in RESULTS) else 1)
