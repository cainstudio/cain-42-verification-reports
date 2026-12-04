# Reproducibility Guide (external researcher)

1. Preserve/verify the baseline kit:
   `sha256sum verification/baseline/cain-verification-kit-2026.10.09.zip`
   → `08c8e74a14c25a7cdf5e9c842fbd7c86286cd542250bb5ff3df4590e3077243a`
2. Unzip it, `pip install -r requirements.txt`, `python3 verify.py` (no network).
3. Validate the registry: `python3 verification/scripts/validate_registry.py`
4. Verify the evidence manifest: `python3 verification/scripts/verify_manifest.py`
5. Reconcile test totals: `python3 verification/scripts/reconcile_test_results.py`
6. Run infrastructure tests: `python3 -m pytest verification/tests -q`

What is reproducible offline: the certificate sample, Merkle fixtures, test reconciliation.
What is not: the full test suite (source not public), live consensus, any independent audit.
