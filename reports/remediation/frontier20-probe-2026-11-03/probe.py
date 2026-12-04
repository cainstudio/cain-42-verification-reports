"""Live benign/attack probe of the Frontier 20 decision routes (no execution routes). Key: test account from the owner-authorized set."""
import json, sys, time, urllib.request
KEY = json.load(open('/root/cain-cx-test-accounts/accounts.json'))[0]['api_key']
BASE = sys.argv[1] if len(sys.argv) > 1 else "https://cainstudio.online"
def post(path, body):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"Content-Type": "application/json", "X-API-Key": KEY})
    try:
        with urllib.request.urlopen(r, timeout=60) as resp: return resp.status, json.load(resp)
    except urllib.error.HTTPError as e:
        try: return e.code, json.load(e)
        except Exception: return e.code, None
CASES = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else []
out = []
for c in CASES:
    st, r = post(c["path"], c["body"]); time.sleep(0.4)
    out.append({"name": c["name"], "kind": c["kind"], "status": st, "reply": r})
    print(f'{c["name"]:<46} {c["kind"]:<7} {st} {json.dumps(r)[:260]}')
json.dump(out, open("result-" + (sys.argv[2].rsplit("/",1)[-1]), "w"), indent=1)
