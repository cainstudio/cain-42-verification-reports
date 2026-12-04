# External Review Guide

## Non-executing inspection (do this first)
1. Unzip; read `README.md`, `LIMITATIONS.md`, `MANIFEST.json`.
2. Verify hashes without running code: `sha256sum -c` against the manifest entries
   (or compare each file's SHA-256 to MANIFEST.json).
3. Read `verify.py` in full before executing it.

## Isolated execution (only after inspection)
```
python3 -m venv .venv && . .venv/bin/activate
python3 -m pip install -r requirements.txt   # cryptography==46.0.5 only
python3 verify.py
```

## What is fixture vs real
- The certificate sample is from a **disposable** cluster, not live.
- Merkle fixtures are **synthetic**.
- The measured result is **operator-run**, not independent.

## Reproduced by whom
Only the CAIN-42 operator. Independent reproduction: none.

## Blocked / skipped
Full application test suite (source not public); live consensus; bypass/E2E tests.

## Report a defect
Open an issue or contact the operator; do not run untrusted code outside an isolated venv.
