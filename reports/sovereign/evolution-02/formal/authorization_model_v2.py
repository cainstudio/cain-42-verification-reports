#!/usr/bin/env python3
"""Sovereign Evolution 2 -- Z3 model of MCPGate's decision as of commit eaf8d4fa, plus the enforcement layers below it.

Stand-alone (imports only z3 + stdlib). Run:  python3 authorization_model_v2.py   (exit 0 iff every result matches)

Versions modelled (hand-written Boolean abstraction of cain/mcp_proxy.py, NOT extracted from it):
  E2      = eaf8d4fa  token branch: signature, registered principal+grant, model continuity, parameter hash,
            containment, deterministic baseline (operator allowlist, risk floor -> REQUIRE_APPROVAL), atomic nonce.
  E1      = 3eff02c2  same, without the baseline on the token branch (allowlist/approval overridable).
  BEFORE  = 6cfa3b9e  without containment either.
Both transports (HTTP create_mcp_proxy_app, stdio StdioMCPProxy.run) call process_incoming_request ->
consume_jit_capability before forwarding, so FORWARD is one function of the decision for both (A8).

Method: assert the FORBIDDEN state, search for a satisfying assignment. UNSAT = no counterexample inside this model
under its assumptions; it does not prove the code matches the model (the regression tests are that link).
SAT = counterexample (printed). UNKNOWN never counts as a pass.

Assumptions: A1 ideal crypto/hashes; A2 keys not stolen; A3 one atomic nonce store per process; A5 'executed' means
forwarded to the tool server; A7 containment state current; A8 HTTP and stdio share process_incoming_request;
A9 the tool server does only what the forwarded call asks (an assumption the kernel layer does NOT enforce -- see the
kernel properties, which drop A9).
"""
from __future__ import annotations

import hashlib
import json
import sys

import z3

R = []


def check(name, inv, version, forbidden, expected, assumptions):
    s = z3.Solver()
    s.set("timeout", 10000)
    s.add(forbidden)
    r = s.check()
    status = "SAT" if r == z3.sat else "UNSAT" if r == z3.unsat else "UNKNOWN"
    cex = {str(d): str(s.model()[d]) for d in sorted(s.model().decls(), key=str)} if r == z3.sat else None
    R.append({"property": name, "invariant": inv, "version": version, "expected": expected, "actual": status,
              "match": status == expected, "counterexample": cex, "assumptions": assumptions,
              "smt2_sha256": hashlib.sha256(s.to_smt2().encode()).hexdigest()})


B = z3.Bool
sig, princ, grant, model_ok, params_ok, nonce_new = (B("token_signature_valid"), B("principal_registered_active"),
                                                      B("identity_grants_tool"), B("model_continuity_ok"),
                                                      B("action_hash_matches_call"), B("nonce_unused"))
token_present, contained, state_readable = B("token_present"), B("agent_contained"), B("containment_state_readable")
allowlisted, high_risk, approved = B("operator_allowlist_allows"), B("tool_high_risk_requires_approval"), B(
    "human_approval_verified")
tenant_ok, tool_ok = B("token_tenant_matches_session"), B("token_tool_matches_call")
A = ["A1", "A2", "A3", "A5", "A7", "A8"]

# baseline (no-token) path: allowlist, containment (unreadable = contained), risk floor
contained_eff = z3.Or(contained, z3.Not(state_readable))
baseline_allow = z3.And(allowlisted, z3.Not(contained_eff), z3.Or(z3.Not(high_risk), approved))


def token_checks():
    return z3.And(sig, princ, grant, model_ok, params_ok, tenant_ok, tool_ok)


def decide(v):
    """ALLOW predicate of _evaluate_tool_call_legacy for a request (token branch if a token is present)."""
    if v == "E2":
        tok = z3.And(token_checks(), z3.Not(contained_eff), baseline_allow, nonce_new)
    elif v == "E1":
        tok = z3.And(token_checks(), z3.Not(contained_eff), nonce_new)
    else:  # BEFORE
        tok = z3.And(token_checks(), nonce_new)
    return z3.If(token_present, tok, baseline_allow)


for v, exp_fixed in (("E2", "UNSAT"), ("E1", "SAT"), ("BEFORE", "SAT")):
    fwd = decide(v)
    check("token_holder_executes_tool_outside_operator_allowlist", "I11,I12", v,
          z3.And(fwd, token_present, z3.Not(allowlisted)), exp_fixed, A)
    check("token_holder_skips_mandatory_human_approval", "I11", v,
          z3.And(fwd, token_present, high_risk, z3.Not(approved)), exp_fixed, A)
    check("effective_permission_wider_than_no_token_policy", "intersection", v,
          z3.And(fwd, token_present, z3.Not(baseline_allow)), exp_fixed, A)

for v, exp in (("E2", "UNSAT"), ("E1", "UNSAT"), ("BEFORE", "SAT")):
    check("contained_agent_executes", "I1,I12", v, z3.And(decide(v), contained), exp, A)
    check("unreadable_containment_state_executes", "I9", v, z3.And(decide(v), z3.Not(state_readable)), exp, A)

for v in ("E2", "E1", "BEFORE"):
    f = decide(v)
    check("token_executes_with_changed_arguments", "I5,I13", v, z3.And(f, token_present, z3.Not(params_ok)), "UNSAT", A)
    check("token_crosses_tenant_or_tool", "I6", v,
          z3.And(f, token_present, z3.Not(z3.And(tenant_ok, tool_ok))), "UNSAT", A)
    check("invalid_or_unregistered_token_executes", "I2,I3,I4", v,
          z3.And(f, token_present, z3.Not(z3.And(sig, princ))), "UNSAT", A)

# replay: the same token on two requests; the second sees the nonce consumed by the first ALLOW
nonce_new2 = B("nonce_unused_second")
first = z3.substitute(decide("E2"), (nonce_new, z3.BoolVal(True)))
second = z3.substitute(decide("E2"), (nonce_new, nonce_new2))
check("same_token_executes_twice", "I10,I14", "E2",
      z3.And(token_present, first, second, nonce_new2 == z3.Not(first)), "UNSAT", A)

# transports: HTTP and stdio forward iff the same decision ALLOWs (A8). Forbidden: one transport forwards a call the
# other refuses.
http_fwd, stdio_fwd = B("http_forwards"), B("stdio_forwards")
check("transports_disagree", "route consistency", "E2",
      z3.And(http_fwd == decide("E2"), stdio_fwd == decide("E2"), http_fwd != stdio_fwd), "UNSAT", A)

# --------------------------------------------------------------------------------------------------------------
# Below the decision: what blocks a protected OS operation once the tool server runs (measured in
# tests/test_sovereign_e2_stdio_seccomp_reality.py). A9 is DROPPED here: the tool server may do more than asked.
# --------------------------------------------------------------------------------------------------------------
op_kind = z3.Int("os_operation")  # 0 exec, 1 file write, 2 tcp connect, 3 setuid/ptrace/bpf/chroot
mcp_authorized = B("mcp_call_authorized")
seccomp_on = B("stdio_seccomp_filter_installed")      # stdio transport only; hosted tools run in-process (none)
kernel_blocks = z3.And(seccomp_on, op_kind == 3)       # measured: EPERM only for the privilege class
os_op_happens = z3.And(z3.Not(kernel_blocks), op_kind >= 0, op_kind <= 3)
check("tool_server_performs_unauthorized_exec_file_or_network_op", "kernel layer (A9 dropped)", "E2",
      z3.And(os_op_happens, z3.Not(mcp_authorized), op_kind <= 2), "SAT", ["A1", "measured seccomp list"])
check("tool_server_performs_privilege_syscall_under_stdio_seccomp", "kernel layer", "E2",
      z3.And(os_op_happens, seccomp_on, op_kind == 3), "UNSAT", ["A1", "measured seccomp list"])

print(json.dumps({"schema": "cain42.sovereign.evo02.z3_results.v1", "z3_version": z3.get_version_string(),
                  "model_of": "cain/mcp_proxy.py @ eaf8d4fa", "results": R}, indent=2))
sys.exit(0 if all(r["match"] for r in R) else 1)
