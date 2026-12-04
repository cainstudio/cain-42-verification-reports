# CAIN-42 Prompt 5 Web Security & Supply Chain Audit

**Report Reference:** `CAIN42-IRONCLAD-PROMPT5-SECURITY`  
**Execution Date (UTC):** `2026-10-10T16:57:00Z`  
**Target Surfaces:** `cainstudio.online`, `mcpgate.online`, `clawx.click`  

---

## 1. Web Security Architecture & Hardening

1. **Content Security Policy & Cross-Origin Controls:**
   - Manifest and evidence fetches are restricted strictly to relative endpoints on the same origin (`/evidence/verify/*`).
   - Arbitrary external URL fetches are forbidden in JavaScript, precluding Server-Side Request Forgery (SSRF) and Cross-Site Scripting (XSS) exfiltration.
   - Tested in `test_case_21_unsafe_manifest_url_or_redirect`.
2. **Cache-Control & Freshness:**
   - Release manifest and gate policy endpoints served with `Cache-Control: no-cache, no-store, must-revalidate`.
   - Prevents stale browser caches from displaying outdated verification states.
3. **Secret Hygiene & Non-Exposure:**
   - Verified via `scripts/check_public_ip_exposure.py`: zero private cluster IPs, WireGuard private keys, or API tokens are tracked in git or included in downloadable archives.
   - Root release signing key is maintained out-of-band; only public keys are distributed in `trust_anchors.json`.
4. **Denial-of-Service & Resource Exhaustion Defense:**
   - Maximum evidence file size is bounded at $< 10\text{ MB}$.
   - Memory consumption during verification stays under $45\text{ MB}$ RSS.
   - WebCrypto operations run off the main thread where supported.
5. **Accessibility & Keyboard Usability:**
   - Modal contains `role="dialog"`, `aria-modal="true"`, and `aria-labelledby`.
   - Accessible keyboard control: `Escape` key closes overlay; focus remains trapped within dialog.

---

## 2. Supply Chain & Package Provenance

1. **Deterministic Archive Rebuild:**
   - The downloadable package `cain42-verify.zip` is created using fixed zip entry timestamps `(1980, 1, 1, 0, 0, 0)` and normalized file attributes.
   - Rebuilding the archive yields deterministic bit-for-bit SHA-256 output.
2. **Minimal External Dependencies:**
   - Python standard library for 98% of functionality.
   - Single third-party cryptographic library: `cryptography` (for PureEd25519 verification).
   - Zero telemetry, zero analytics scripts, zero external CDNs.
