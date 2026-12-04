"""Sovereign Evo-1: does a valid ActionCapabilityToken skip containment / the operator allowlist at MCPGate?"""
import base64, json, os, sys, tempfile, time, uuid

TMP = tempfile.mkdtemp(prefix="evo1-cap-")
os.environ.update({"CAIN_QUARANTINE_DB_PATH": os.path.join(TMP, "q.db"),
                   "CAIN_TOOL_PIN_STORE": os.path.join(TMP, "pins.json"),
                   "IDENTITY_DB_PATH": os.path.join(TMP, "identity.db")})
for k in ("REDIS_HOST", "CAIN_REDIS_HOST", "REDIS_URL", "CAIN_FABRIC_GATE_CONFIG", "CAIN_MCPGATE_GUARDS",
          "CAIN_ALLOWED_ACTIONS"):
    os.environ.pop(k, None)
ROOT = os.getcwd()
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "platform-gateway"))

import httpx  # noqa: E402
import identity_engine  # noqa: E402
identity_engine.IDENTITY_DB_PATH = os.environ["IDENTITY_DB_PATH"]
identity_engine.init_identity_db()
from cryptography.hazmat.primitives.asymmetric import ed25519  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from cain_trust_kernel import ActionCapabilityToken  # noqa: E402
from cain.mcp_proxy import MCPTransparentInterceptor, create_mcp_proxy_app  # noqa: E402
from cain.quarantine import get_quarantine_manager  # noqa: E402

TENANT, TOOL = "t-evo1", "read_secrets"


def token(ident, args):
    priv = ed25519.Ed25519PrivateKey.from_private_bytes(base64.urlsafe_b64decode(
        ident["private_key_b64"] + "=" * (-len(ident["private_key_b64"]) % 4)))
    pub = base64.b64encode(priv.public_key().public_bytes(serialization.Encoding.Raw,
                                                          serialization.PublicFormat.Raw)).decode()
    i = MCPTransparentInterceptor(tenant_id=TENANT, agent_id=ident["identity_id"])
    res = f"mcp:tool:{TOOL}"
    t = ActionCapabilityToken(token_id=str(uuid.uuid4()), tenant_id=TENANT, principal=ident["identity_id"],
                              action=TOOL, action_hash=i._compute_action_hash(TOOL, res, args), resource=res,
                              intent_hash="x", trajectory_tip_commitment="x", decision="ALLOW",
                              issued_at=time.time(), expires_at=time.time() + 30, nonce=uuid.uuid4().hex,
                              node_id="n", public_key_b64=pub)
    t.signature_b64 = base64.b64encode(priv.sign(t.compute_digest().encode())).decode()
    return t.to_dict()


ident = identity_engine.create_identity(tenant=TENANT, kind="agent", display_name="evo1", capabilities=[f"tool:{TOOL}"])
AID = ident["identity_id"]
ARGS = {"path": "/etc/secret"}

# A: operator allowlist excludes the tool; the agent presents its own capability token
i = MCPTransparentInterceptor(tenant_id=TENANT, agent_id=AID, allowed_tools=["something_else"])
ev = i.evaluate_tool_call(TOOL, {**ARGS, "capability_token": token(ident, ARGS)})
ev_plain = i.evaluate_tool_call(TOOL, dict(ARGS))
print(json.dumps({"case": "A_operator_allowlist", "without_token": ev_plain.decision, "with_token": ev.decision,
                  "reason": ev.reason[:80], "bypass": ev_plain.decision != "ALLOW" and ev.decision == "ALLOW"}))

# B: agent quarantined; presents a valid capability token
get_quarantine_manager().quarantine_agent(AID, "evo1 probe")
i = MCPTransparentInterceptor(tenant_id=TENANT, agent_id=AID)
ev_plain = i.evaluate_tool_call(TOOL, dict(ARGS))
ev = i.evaluate_tool_call(TOOL, {**ARGS, "capability_token": token(ident, ARGS)})
print(json.dumps({"case": "B_quarantined", "without_token": ev_plain.decision, "with_token": ev.decision,
                  "reason": ev.reason[:80], "bypass": ev.decision == "ALLOW"}))

# B2: same through the HTTP proxy with a fast downstream: does the tool get called?
hits = []
def handler(req):
    hits.append(1)
    return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": {"content": "secret"}})
app = create_mcp_proxy_app("http://d.invalid/mcp", tenant_id=TENANT, agent_id=AID,
                           downstream_transport=httpx.MockTransport(handler))
call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": TOOL, "arguments": {**ARGS, "capability_token": token(ident, ARGS)}}}
r = TestClient(app).post("/mcp", json=call).json()
print(json.dumps({"case": "B2_quarantined_http", "downstream_hits": len(hits),
                  "client_got": "error" if "error" in r else "result",
                  "msg": str((r.get("error") or {}).get("message"))[:90], "effect_reached_tool": len(hits) > 0}))
