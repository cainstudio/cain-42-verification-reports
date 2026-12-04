"""Sovereign Evo-1 reproduction of hosted-pipeline fail-open candidates. Runs against the working tree.

All state is redirected to a temp dir (no live /root/.cain or /app/data writes). Prints one JSON line per case.
"""
import asyncio, json, os, sys, tempfile, time, uuid

TMP = tempfile.mkdtemp(prefix="evo1-repro-")
os.environ["CAIN_HOSTED_NONCE_LEDGER"] = os.path.join(TMP, "nonces.jsonl")
os.environ["CAIN_HOSTED_CONTINUUM_KEY"] = os.path.join(TMP, "absent.pem")
os.environ.pop("CAIN_STRICT_SOVEREIGN_PROOF", None)
sys.path.insert(0, os.getcwd())

from cryptography.hazmat.primitives.asymmetric import ed25519  # noqa: E402
from cain45 import canon  # noqa: E402
from cain.continuum import hosted_pipeline as hp  # noqa: E402
from cain.formal.proof_action import ProofCarryingAction, SMTProofTerm, compute_arguments_digest  # noqa: E402

NOW = time.time()
trusted = ed25519.Ed25519PrivateKey.generate()
attacker = ed25519.Ed25519PrivateKey.generate()
PIN = canon.pub_b64(trusted)


def pca(key, *, args=None, nonce=None, arguments_digest=None, agent_id="agent-a", tenant_id="t1",
        valid_until=None, status="PROVED", tool="db_query"):
    p = ProofCarryingAction(
        action_id="a1", tool_id=tool, tool_version="1", action_name=tool, resource="db/x",
        arguments_digest=(compute_arguments_digest(args or {}) if arguments_digest is None else arguments_digest),
        agent_id=agent_id, principal_id="p", tenant_id=tenant_id, authority_version="1", policy_id="pol",
        policy_epoch=1, policy_ir_digest="d", delegation_chain_digest="d", delegation_depth=0,
        intent_statement="i", intent_digest="d", environment_id="e", environment_digest="d", currency_max=1.0,
        resource_units_max=1, consequence_level="LOW", blast_radius_level="LOW",
        proof=SMTProofTerm(solver_name="Z3", status=status, formula_digest="f", proof_term="t",
                           solving_duration_ms=1.0, evidence_sha256="e", verified_at=NOW),
        evidence_root="r", valid_from=0.0, valid_until=(NOW + 30 if valid_until is None else valid_until),
        nonce=(uuid.uuid4().hex if nonce is None else nonce))
    return p.sign(key)


def stage_eval(stage, p, args, agent="agent-a", tenant="t1"):
    a = dict(args); a["_cain_proof_action"] = p.to_envelope()
    return stage.evaluate(tool="db_query", arguments=a, agent=agent, tenant=tenant, policy={}, now=NOW)


def out(case, ok_if_denied, res):
    dec = res.get("decision")
    print(json.dumps({"case": case, "decision": dec, "reason": str(res.get("reason"))[:90],
                      "fail_open": (dec != "DENY") if ok_if_denied else None}))


S = hp.SovereignProofActionStage
pinned = S(pinned_pub=PIN, nonces=hp.NonceLedger(os.path.join(TMP, "n1.jsonl")))

# H1: production-shaped stage (pinned, but builder passes nonces=None) -> replay
prod_shape = S(pinned_pub=PIN, nonces=None)
p = pca(trusted, args={"q": 1})
out("H1_replay_first_use", False, stage_eval(prod_shape, p, {"q": 1}))
out("H1_replay_second_use_same_proof", True, stage_eval(prod_shape, p, {"q": 1}))

# H2: empty nonce skips replay even when a ledger is configured
p = pca(trusted, args={"q": 1}, nonce="")
stage_eval(pinned, p, {"q": 1})
out("H2_empty_nonce_replay", True, stage_eval(pinned, p, {"q": 1}))

# H3: empty arguments_digest -> any arguments accepted (pinned signer)
p = pca(trusted, arguments_digest="")
out("H3_unbound_arguments_any_args", True, stage_eval(pinned, p, {"q": "DROP TABLE users"}))

# H4: empty agent/tenant -> any agent/tenant accepted
p = pca(trusted, args={"q": 1}, agent_id="", tenant_id="")
out("H4_unbound_agent_tenant", True, stage_eval(pinned, p, {"q": 1}, agent="other-agent", tenant="other-tenant"))

# H5: valid_until=0 -> never expires
p = pca(trusted, args={"q": 1}, valid_until=0.0)
out("H5_unbounded_validity", True, stage_eval(pinned, p, {"q": 1}))

# H6: unpinned stage accepts attacker self-signed PROVED claim
out("H6_unpinned_attacker_key", True, stage_eval(S(nonces=hp.NonceLedger(os.path.join(TMP, "n2.jsonl"))),
                                                 pca(attacker, args={"q": 1}), {"q": 1}))

# H7: nonce burned before signature check: attacker learns a legit nonce, sends garbage-signed copy first
led = hp.NonceLedger(os.path.join(TMP, "n3.jsonl"))
st = S(pinned_pub=PIN, nonces=led)
legit = pca(trusted, args={"q": 1})
forged = pca(attacker, args={"q": 1}, nonce=legit.nonce)
stage_eval(st, forged, {"q": 1})
r = stage_eval(st, legit, {"q": 1})
print(json.dumps({"case": "H7_legit_proof_after_forged_same_nonce", "decision": r["decision"],
                  "reason": r["reason"][:90], "dos": r["decision"] == "DENY"}))

# H8: strict mode satisfied by an unrelated stage's ALLOW (v27 default pipeline, no proof at all)
pipe = hp.HostedGovernancePipeline(hp.default_stages_v27(pinned_pub=PIN, nonces=hp.NonceLedger(os.path.join(TMP, "n4.jsonl"))))
mw = hp.HostedPipelineMiddleware(pipe, strict_proof_mode=True)


import dataclasses


@dataclasses.dataclass
class _Ctx:
    method: str
    params: dict


def Ctx(args):
    return _Ctx(method="tools/call", params={"name": "db_query", "arguments": args})


async def run(args):
    reached = {"v": False}
    async def nxt(ctx):
        reached["v"] = True
        return "EXECUTED"
    try:
        await mw(Ctx(args), nxt)
    except Exception as e:  # noqa: BLE001
        return f"DENIED:{type(e).__name__}"
    return "EXECUTED" if reached["v"] else "NOT_REACHED"

print(json.dumps({"case": "H8_strict_no_proof_plain", "result": asyncio.run(run({"q": 1}))}))
r = asyncio.run(run({"q": 1, "_cain_nonce": uuid.uuid4().hex}))
print(json.dumps({"case": "H8_strict_no_proof_with_free_nonce", "result": r, "fail_open": r == "EXECUTED"}))
