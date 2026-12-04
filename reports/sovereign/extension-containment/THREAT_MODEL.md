# CAIN-42 Sovereign Extension Containment: Threat Model

**Document Reference:** `CAIN42-THREAT-SOVEREIGN-EXT-v1`  
**Classification:** Operational Security & Architecture Standard  
**Target Environment:** Customer-Controlled Sovereign Host (On-Premises / Air-Gapped / Sovereign Cloud)  
**Status:** VALIDATED  

---

## 1. System Overview & Objective

The **CAIN-42 Sovereign Extension Containment Architecture** provides complete, customer-controlled, offline-capable execution containment for third-party extensions, tools, plugins, and autonomous agent capabilities.

Traditional execution runtimes rely on advisory permissions, language-level sandboxes, or network firewalls that inspect only conversational text. When autonomous AI systems execute code, invoke tools, or run native binaries, traditional guards fail because attackers exploit the *execution channel*.

**Core Mandate:**
1. **Zero Unsandboxed Fallback:** Every extension MUST execute within capability-restricted WebAssembly (Wasm) or a Bubblewrap container. Failure of isolation primitives triggers immediate execution refusal (fail-closed).
2. **Dual-Layer Network Lockdown:** Default-deny egress enforced simultaneously at the container namespace layer (unshared network stack with loopback only) and at the kernel layer via eBPF `cgroup_skb/egress` packet filtering.
3. **Immutability & Least Privilege:** System filesystems are mounted strictly read-only (`--remount-ro /`); processes run under unprivileged dedicated identities (`UID/GID 65534 nobody`); dangerous syscalls are blocked by Seccomp-BPF filters.
4. **Offline Validity & Anti-Rollback:** Local policies are cryptographically signed using Ed25519 offline master keys; versions must strictly monotonically increase; validity windows and maximum offline operating hours are strictly enforced.
5. **Causal Evidence & Tamper-Evident Audit:** Every action emits an Ed25519-signed execution receipt, and every daemon event is written to a hash-chained SQLite WAL ledger ($H_k = \text{SHA256}(H_{k-1} \parallel \text{canon}(E_k))$).

---

## 2. Attacker Model & Capabilities

We consider an adversary with one or more of the following capabilities:

| Adversary Persona | Assumed Attacker Capability | Objective |
|:---|:---|:---|
| **Malicious Plugin Author (ADV-01)** | Ships untrusted Wasm or native ELF binaries containing malicious logic, obfuscated payloads, or exploits. | Escape the sandbox, gain host root, exfiltrate confidential customer data, or establish persistent control. |
| **Compromised Agent / Supply-Chain Tool (ADV-02)** | An authorized tool that was compromised or prompted into executing malicious actions via prompt/tool injection. | Read sensitive files (`/etc/shadow`, credentials), perform lateral movement, or invoke undeclared capabilities. |
| **Network Egress Adversary (ADV-03)** | Attempts to connect to external Command & Control (C2) servers via TCP/UDP, DNS tunneling, or proxy environment variables (`HTTP_PROXY`, `ALL_PROXY`). | Exfiltrate memory dumps, credentials, or proprietary models. |
| **Resource Exhaustion Adversary (ADV-04)** | Attempts fork bombs, unbounded memory allocations, infinite loops, or disk fills to deny service to the host. | Crash the host OS, hang the agent runtime, or cause OOM killing of governance daemons. |
| **Local Tampering Adversary (ADV-05)** | Modifies local JSON policy files on disk, attempts to replay older signed policies, or deletes rows from the local audit ledger. | Downgrade security posture, bypass extension revocations, or erase evidence of malicious actions. |

---

## 3. Threat Classification (STRIDE Analysis)

### 3.1 Spoofing (Identity & Policy Falsification)
- **Threat:** Attacker creates a forged policy granting full permissions or registers an unauthorized extension.
- **Countermeasure:** All `SovereignLocalPolicy` files must be signed with authorized Ed25519 offline master keys (`canon.sign`). Unsigned or signature-mismatched policies are rejected fail-closed with `PolicyTamperingError`.
- **Receipt Spoofing Defense:** All execution receipts carry the hypervisor node's Ed25519 signature over canonical RFC 8785 JSON fields.

### 3.2 Tampering (Modification of Code, Policy, or Audit Logs)
- **Threat T1 (Policy Tampering):** Modifying allowlisted destinations or changing `default_egress_action` from `DENY` to `ALLOW`.
  - *Defense:* Invalidates the Ed25519 signature immediately.
- **Threat T2 (Policy Rollback / Replay):** Replaying an older valid policy that lacked recent revocations.
  - *Defense:* Enforces strict monotonic version checks: $\text{version}_{\text{new}} > \text{version}_{\text{current}}$. Any $\le$ version is rejected with `PolicyRollbackError`.
- **Threat T3 (Audit Ledger Tampering):** Deleting or editing records in SQLite WAL to hide unauthorized behavior.
  - *Defense:* Every audit event is chained via SHA-256 ($H_k = \text{SHA256}(H_{k-1} \parallel \text{Event})$). Any modified row, deleted record, or reordered sequence breaks the chain and triggers `AuditLogTamperingError` upon the next integrity verification or daemon restart.

### 3.3 Repudiation (Denial of Action)
- **Threat:** Extension claims it did not perform an action or produced a different output.
- **Countermeasure:** `CainExtensionHypervisor` produces an Ed25519-signed `ExtensionExecutionResult.receipt` binding input SHA-256, output SHA-256, exit code, duration, violations, timestamp, and isolation modes into an immutable cryptographic artifact.

### 3.4 Information Disclosure (Exfiltration & Lateral Reading)
- **Threat I1 (Protected File Access):** Attempting to read `/etc/shadow`, `/root`, SSH keys, or cloud metadata credentials.
  - *Defense:* Bubblewrap creates private mount namespaces. Root mounts are unshared. Host `/root` and `/etc/shadow` are not mounted or masked.
- **Threat I2 (Filesystem Tampering):** Attempting to write backdoors into `/usr/bin`, `/bin`, or `/lib`.
  - *Defense:* Final mount phase executes `--remount-ro /`, ensuring all system directories return `EROFS` (Read-only file system).
- **Threat I3 (Unauthorized Network Egress):** Sending data out via raw sockets or DNS tunneling.
  - *Defense:* Container network namespace has no external network interfaces (only loopback). If raw net egress is attempted, the kernel eBPF `cgroup_skb/egress` filter drops packets destined for non-allowlisted destinations with `EPERM`.

### 3.5 Denial of Service (Resource Starvation)
- **Threat D1 (Fork Bomb / PID Exhaustion):** Recursively spawning subprocesses.
  - *Defense:* `pids.max` enforced at the cgroup v2 boundary (default 16–32 PIDs) plus POSIX `RLIMIT_NPROC`.
- **Threat D2 (Memory Exhaustion / OOM):** Allocating hundreds of gigabytes of RAM.
  - *Defense:* `memory.max` enforced at the cgroup v2 boundary (e.g. 128 MB) plus POSIX `RLIMIT_AS`. Exceeding limits triggers SIGKILL / OOM without impacting host processes.
- **Threat D3 (Infinite Loop / CPU Saturation):** Burning 100% CPU indefinitely.
  - *Defense:* Hypervisor enforces strict execution deadlines (`max_execution_time_sec`). Upon expiration, the hypervisor sends `SIGKILL` to the entire process group (`killpg`) and triggers `cgroup.kill`.
- **Threat D4 (IO Flood):** Generating multi-gigabyte stdout/stderr streams to exhaust memory or disk.
  - *Defense:* Hard byte limits (`max_input_bytes`, `max_output_bytes`). Oversized inputs are refused prior to execution; oversized outputs are truncated and flagged with `OUTPUT_LIMIT_EXCEEDED`.

### 3.6 Elevation of Privilege (Sandbox Escapes)
- **Threat E1 (Dangerous Syscalls):** Calling `ptrace`, `bpf`, `mount`, `unshare`, `setns`, `pivot_root`, `kexec_load`, or `io_uring_setup`.
  - *Defense:* Strict Seccomp-BPF filter loaded via `--seccomp <fd>` blocks all 17 high-risk syscalls, returning `-EPERM` immediately without kernel execution.
- **Threat E2 (Privilege Escalation via setuid / capabilities):** Running setuid binaries inside the sandbox.
  - *Defense:* Enforces `PR_SET_NO_NEW_PRIVS` via `prctl`, maps container credentials to unprivileged `UID 65534`, and drops all Linux capabilities.

---

## 4. Trust Assumptions & Boundary Summary

1. **Host Kernel Integrity:** The host Linux kernel (v5.8+, tested on v7.0.0) is assumed uncompromised at boot time and enforces cgroups v2, eBPF verifier, and seccomp.
2. **Offline Master Key Security:** The offline Ed25519 master private key is stored securely by the customer operator (e.g. air-gapped HSM/KMS) and never loaded onto the untrusted execution agent.
3. **No Unsandboxed Fallback Guarantee:** The software runtime contains zero bypass flags, zero mock modes, and zero fallback routines that execute code outside of Wasm or Bubblewrap.
