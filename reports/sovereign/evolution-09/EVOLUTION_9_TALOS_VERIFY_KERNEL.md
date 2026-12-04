# Sovereign Evolution 9 — TALOS Verify Kernel

"Verify Kernel" is the product name. The implementation is an application-level verifier in Python (`cain/talos/talos_kernel.py`) running inside the root-owned gate service. It is not an operating-system kernel. Containment comes from the worker launcher's use of Linux namespaces, Landlock, seccomp and capability drop.

## What changed in Evolution 9
| Change | File / function | Security effect |
|---|---|---|
| Write precondition `if_match_sha256` | `cain_talos_protocol.ExecutionRequest` (field, `to_dict`, `validate`), `talos_sandbox_launcher._payload` FS_WRITE, gate `fs_write` | Closes time-of-check/time-of-use on the target's content. The precondition is inside the digest the envelope signs, and the comparison happens on the descriptor that is then written |
| Legacy digests preserved | `ExecutionRequest.to_dict` omits the key when None | Envelopes and evidence from Evolutions 7/8 keep their digests (E9-T-005) |
| Launcher imports moved before Landlock | `talos_sandbox_launcher` top-level `fcntl`, `hashlib`, `stat` | Found during testing: an import after `restrict_self` fails with EACCES in file modes (no stdlib read access) |
| Audit head accessor | `TalosDurableLedger.audit_head` | Receipts cite the hash of the newest audit row |

The 18-step verification order, the protocol (`cain42.talos.v3`), and the trust-root, revocation and consumption logic are unchanged. The Evolution 7 suite (471 tests) passes against the changed code.

## Canonical execution intent (Phase 3.1, as built)
The authoritative intent is two signed objects:
1. **The envelope** (`CainTalosEnvelope`, 28 fields): protocol and schema version, issuer, audience, principal, tenant, agent, session, action, target, resource scope, `parameters_digest`, `context_digest`, policy version and digest, enforcement profile, decision, reason, iat/exp, nonce, kid, algorithm, approval reference, constraints (now including `impact_tier`).
2. **The execution request** (`ExecutionRequest`): mode, argv, code, path, content, cwd, env and, new, `if_match_sha256`. Its domain-separated SHA-256 is the envelope's `parameters_digest`.

The kernel recomputes the request digest itself (step 16). It does not trust a digest a dispatcher supplies.

**Canonical encoding.** `cain45.canon.canon` is JSON with sorted keys, no whitespace and ASCII escaping. It is **not RFC 8785**: JCS orders keys by UTF-16 code unit and specifies number formatting. The difference cannot be reached here, because signed values are ASCII strings, bounded integers, booleans and null; floats, NaN, duplicate keys and invalid UTF-8 are refused (`strict_json_loads`). The pure-Python receipt check in `IHVRK_VERIFY.py` reimplements this encoding independently and agrees with it on the sample receipts.

**Not bound in the intent (stated, not hidden):** tool version beyond the implementation digest; the workload identity of the worker process (the worker is launched by the kernel, not named in the envelope); the identity of the end user behind a client service. The tenant is a label asserted by the calling service.

## Authorization-to-execution binding (Phase 3.2)
Each security-relevant field change either fails the signature or fails a kernel comparison:

| Mutated field | Result | Test |
|---|---|---|
| tool identity / implementation | TARGET_MISMATCH or IMPLEMENTATION_* | E8-M-022/023 |
| tenant / principal / agent / session | IDENTITY_MISMATCH | E8-M-030..032, E7 suite |
| action / target | SCOPE_MISMATCH | E7 suite |
| any argument / argv / code / path / content / env | PARAMETERS_DIGEST_MISMATCH | E8-M-002, E7 suite |
| write precondition | PARAMETERS_DIGEST_MISMATCH | **E9-T-004** |
| capability scope | signature fails (scope is signed) | E7 suite |
| policy version / digest | POLICY_MISMATCH | **E9-G-007**, E7 suite |
| expiry | EXPIRED / LIFETIME_EXCEEDS_POLICY | E7 suite |
| audience (executor) | AUDIENCE_MISMATCH | E7 suite |

The time-of-check/time-of-use gap is now closed for file content when the caller asks for it. It is not closed for commands or tools whose effects depend on state outside the request. Those still run on whatever state exists at execution time.

## Cryptographic protocol review (Phase 3.3)
| Item | State |
|---|---|
| Algorithms | Ed25519 only; `signature_algorithm` must be `Ed25519`; others refused before key lookup |
| Domain separation | Envelope v3, request v1, unbound parameters, human approval, **decision receipt (new)**, **policy state and policy approval (new)** — eight distinct prefixes |
| Key ids and trust roots | Per-kernel trust roots with issuer binding and not_before/not_after; unknown kid → INVALID_SIGNATURE |
| Rotation and revocation | Ledger key revocation, decision revocation, invalidation floor (emergency) |
| Malleability | `cryptography`'s Ed25519 verify rejects non-canonical S. The stdlib verifier in the kit enforces `S < L` explicitly |
| Downgrade | v1/v2 refused (`UNSUPPORTED_PROTOCOL_VERSION`) |
| Signature vs authorization | A valid signature is check 5 of 18; the decision, audience, identity, policy, binding, scope, time, revocation and single use are all separate checks |

## Fail-closed behaviour (Phase 3.4)
| Condition | Behaviour | Evidence |
|---|---|---|
| Gate unavailable | Client returns ENFORCEMENT_UNAVAILABLE / NOT_EXECUTED; OpenShell `talos` executor returns 126 and does not run locally | E8-M-040, **E9-O-002** |
| Ledger cannot commit | INDETERMINATE; no execution | E7 ledger tests |
| Key revoked | REVOKED | E7, E9-D-002 |
| Policy mismatch / no rule / empty rule set | DENY / POLICY_MISMATCH; empty set is deny-all | **E9-G-011**, E9-G-007 |
| Worker isolation handshake fails | ABORTED, nothing delivered | E7 isolation tests |
| Evidence (outcome) not recorded | `evidence_recorded: false` in reply and receipt | E8 tests |
| Receipt cannot be produced | `receipt: null`; the decision and the ledger row stand (a receipt is evidence, not a precondition) | design; see limitations |
| Clock unusable | INDETERMINATE | E7 |
| Resource changed after authorization | PRECONDITION_FAILED (when `if_match` given) | **E9-T-002** |
| Malformed / oversize request | MALFORMED before policy | E8-M-060, E9-T-006 |
| Adapter fallback | none exists in the gate path; OpenShell has an explicit executor switch | E9-O-002 |

## Critical invariants
| Invariant | Threat | Implementation | Positive test | Negative test | Formal | Assumptions / limits |
|---|---|---|---|---|---|---|
| No execution without a valid envelope | forged / missing authorization | `TalosVerifyKernel.execute` | E8-M-001 | E8-M-011, E9-R-004 | E8 F-series, E9-F01 | root on the host defeats it |
| Executed request = authorised request | argument substitution | step 16 | E8-M-001 | E9-T-004, E8-M-002 | E9-F04 | digest is injective (SHA-256) |
| Write replaces only the authorised content | TOCTOU | launcher FS_WRITE | E9-T-001 | E9-T-002/003 | E9-F03 | advisory lock |
| Single use | replay | `consume_authorization_atomic` | E9-D-003 | E9-D-001 | E9-F11 | one host |
| Receipts never authorize | confused evidence | separate key and domain | E9-R-001 | E9-R-004 | E9-F01 | same process holds both keys |
