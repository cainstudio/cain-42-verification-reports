# PROJECT IRONCLAD — PROMPT 7
## End-to-End Reproducibility Runbook

**System:** CAIN-42 Trust Fabric Runtime  
**Release Candidate Commit:** `fe250a86f91751bc9eb9881fa24172f3e82aafe9` (Branch: `ironclad-prompt7`)  
**Package:** `cain42-verify.zip` (`521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae`)  

---

### 1. Prerequisites & Clean Environment Setup

No proprietary tools, vendor cloud credentials, or external API keys are required to reproduce all verification and test suites.

- **Operating System:** Linux (Ubuntu 22.04/24.04, Debian 12, or POSIX-compliant container)
- **Runtime:** Python 3.8+ (tested up to Python 3.14.4)
- **Core Dependencies:** Standard Python standard library + `pytest`, `fastapi`, `starlette`, `cryptography` for repository tests.

---

### 2. Standalone Offline Verifier (Zero Dependencies)

The standalone offline verifier operates purely on the standard library (`hashlib`, `json`, `base64`, `sys`, `time`):

```bash
# In repository checkout:
python3 cain42-human-verification-kit/verify.py --human

# Or in JSON output mode:
python3 cain42-human-verification-kit/verify.py --json
```

**Expected Exit Code:** `0` (Success: all 48 checks executed and confirmed)  
**Authoritative Verdict:** `RELEASE_GATE_BLOCKED`  
**Execution Time:** `< 0.10s` (Measured: `0.0547s`)  

---

### 3. Clean Extraction Verification from Release ZIP

To test cold extraction from the exact published ZIP archive:

```bash
TMP_DIR=$(mktemp -d -t cain42-reproduce-XXXXXX)
cp platform-gateway/frontend/evidence/verify/cain42-verify.zip "$TMP_DIR/"
cd "$TMP_DIR"

# Recalculate hash
ACTUAL_HASH=$(sha256sum cain42-verify.zip | awk '{print $1}')
EXPECTED_HASH="521509b263fa3fdded2cb0d35aa99a0c8909647dbd6505a9b6023380bb8e61ae"

if [ "$ACTUAL_HASH" != "$EXPECTED_HASH" ]; then
  echo "FATAL: Hash mismatch! Expected $EXPECTED_HASH, got $ACTUAL_HASH"
  exit 1
fi

unzip -q cain42-verify.zip
python3 verify.py --human

# Cleanup
cd - && rm -rf "$TMP_DIR"
```

---

### 4. Running the Full 77-Test Verification & Adversarial Suite

Run all Prompt 5, 6, and 7 test suites:

```bash
pytest \
  tests/test_human_verification_kit_prompt5_adversarial.py \
  tests/test_prompt6_verifier_adversarial.py \
  tests/test_prompt7_verification_center.py \
  tests/test_cain42_no_bare_dir_links.py \
  tests/test_cain42_truth_registry.py \
  -v
```

**Expected Results Breakdown:**
- `test_human_verification_kit_prompt5_adversarial.py`: **25 PASSED** (adversarial tampering, bad sigs, expired freshness, zip slip)
- `test_prompt6_verifier_adversarial.py`: **25 PASSED** (socket blocking, Merkle roots, quorum thresholds, budget checks)
- `test_prompt7_verification_center.py`: **13 PASSED** (discovery manifest, disclosure policy, secret scrubbing, dedup, gate parity)
- `test_cain42_no_bare_dir_links.py`: **10 PASSED** (zero bare directory links on served static routes)
- `test_cain42_truth_registry.py`: **4 PASSED** (truth registry and homepage parity)
- **Total: 77 PASSED / 0 FAILED** in under 16 seconds.

---

### 5. Running the Release Gate Evaluation Engine

To execute the authoritative release gate evaluation engine directly:

```bash
python3 scripts/ironclad/release_gate_engine.py
```

**Engine Output:**
- Evaluates 7 formal gates
- Produces `RELEASE_GATE_BLOCKED`
- Emits exit code `1` (fail-closed exit on blocked release)

---

### 6. Interactive Verification Center Smoke Testing

Start the Gateway locally to test interactive web routes:

```bash
cd platform-gateway
uvicorn main:app --host 127.0.0.1 --port 8088
```

Verify the following endpoints:
1. `GET http://127.0.0.1:8088/` -> Returns homepage with prominent Independent Verification Center banner.
2. `GET http://127.0.0.1:8088/evidence/verify/index.html` -> Returns Interactive Verification Center.
3. `GET http://127.0.0.1:8088/.well-known/cain-verification.json` -> Returns RFC machine-readable manifest.
4. `GET http://127.0.0.1:8088/api/v1/audit/disclosure-policy` -> Returns coordinated vulnerability disclosure policy.
5. `POST http://127.0.0.1:8088/api/v1/audit/findings` -> Ingests finding, rejects private credentials with HTTP 400.
