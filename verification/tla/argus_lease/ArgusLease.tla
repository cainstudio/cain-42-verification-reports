------------------------------ MODULE ArgusLease ------------------------------
(***************************************************************************)
(* CAIN ARGUS Autonomous Assurance Lease -- bounded model of               *)
(* cain/argus/lease.py (AutonomousAssuranceLease: check, observe_impact,   *)
(* renew, revoke).                                                         *)
(*                                                                         *)
(* Mode = "as_built"  models the code as it was at commit b12c1123.        *)
(* Mode = "fixed"     models the corrected rules now in lease.py.          *)
(*                                                                         *)
(* Scope: this proves properties of THIS MODEL over a bounded clock        *)
(* (0..MaxTime). It does not prove the Python. The link between the two is *)
(* tests/test_argus_lease_tla.py, which replays every TLC counterexample   *)
(* against lease.py.                                                       *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS
    Mode,        \* "as_built" or "fixed"
    Agent,       \* the leased agent
    Issuer,      \* the principal that issued the lease (lease.issued_by)
    Others,      \* any other principals (attackers, operators, peers)
    Dur,         \* the duration the issuer granted (valid_until - valid_from)
    DefaultDur,  \* the fallback duration renew() uses (3600 s in the code)
    MaxTime,     \* clock bound for model checking
    MaxRenewals  \* renewal-count bound for model checking

ASSUME Mode \in {"as_built", "fixed"}
ASSUME Dur \in Nat /\ Dur > 0 /\ DefaultDur \in Nat /\ MaxTime \in Nat /\ MaxRenewals \in Nat

Principals == {Agent, Issuer} \cup Others

States == {"ACTIVE", "EXPIRED", "REAUTHORIZATION_PENDING",
           "REAUTHORIZATION_REQUIRED", "RESTRICTED", "REVOKED"}

\* Impact actions from the ContinuousReauthorizationEngine.
Impacts == {"HALT", "RESTRICT", "REAUTHORIZE", "CONTINUE"}

VARIABLES
    now,         \* current time
    state,       \* lease.state
    from,        \* lease.valid_from
    until,       \* lease.valid_until
    renewals,    \* lease.renewal_count
    lastSigner   \* signer of the most recent successful renewal ("none" if never)

vars == <<now, state, from, until, renewals, lastSigner>>

Init ==
    /\ now = 0
    /\ state = "ACTIVE"
    /\ from = 0
    /\ until = Dur
    /\ renewals = 0
    /\ lastSigner = "none"

(***************************************************************************)
(* check(now): the answer the runtime acts on.                             *)
(***************************************************************************)
CheckValid ==
    IF Mode = "as_built"
    THEN \* as built: anything not REVOKED / RESTRICTED and unexpired is valid
         state \notin {"REVOKED", "RESTRICTED"} /\ now < until
    ELSE state = "ACTIVE" /\ now < until

Tick ==
    /\ now < MaxTime
    /\ now' = now + 1
    /\ UNCHANGED <<state, from, until, renewals, lastSigner>>

\* check() persists EXPIRED once the clock passes valid_until.
Check ==
    /\ state # "REVOKED"
    /\ now >= until
    /\ state # "EXPIRED"
    /\ IF Mode = "as_built"
       THEN state' = "EXPIRED"
       ELSE \* fixed: expiry does not wash out a RESTRICTED or reauthorization state
            state' = IF state = "ACTIVE" THEN "EXPIRED" ELSE state
    /\ state' # state
    /\ UNCHANGED <<now, from, until, renewals, lastSigner>>

\* observe_impact(impact)
ObserveImpact(i) ==
    /\ i # "CONTINUE"
    /\ IF Mode = "fixed" THEN state # "REVOKED" ELSE TRUE   \* REVOKED is absorbing
    /\ state' = CASE i = "HALT"        -> "REVOKED"
                  [] i = "RESTRICT"    -> "RESTRICTED"
                  [] i = "REAUTHORIZE" -> "REAUTHORIZATION_PENDING"
    /\ state' # state
    /\ UNCHANGED <<now, from, until, renewals, lastSigner>>

RenewableStates ==
    {"EXPIRED", "REAUTHORIZATION_PENDING", "REAUTHORIZATION_REQUIRED", "ACTIVE"}

(***************************************************************************)
(* renew(requested_by, evidence, independent_signer, issued_by)            *)
(*   claimed  = the issued_by ARGUMENT the caller passes                   *)
(*   roots    = number of distinct evidence roots; fresh = all FRESH       *)
(***************************************************************************)
Renew(req, signer, claimed, roots, fresh) ==
    /\ req # Agent
    /\ signer # Agent
    /\ IF Mode = "as_built"
       THEN signer = claimed           \* compared to the caller's argument
       ELSE signer = Issuer            \* compared to the lease's own issuer
    /\ roots >= 2
    /\ fresh
    /\ state \in RenewableStates
    /\ LET d == IF Mode = "as_built"
                THEN IF until > now THEN until - now ELSE DefaultDur
                ELSE Dur
       IN /\ from' = now
          /\ until' = now + d
    /\ state' = "ACTIVE"
    /\ renewals' = renewals + 1
    /\ lastSigner' = signer
    /\ UNCHANGED now

\* revoke(by): the agent cannot revoke unilaterally (refusal = no state change)
Revoke(by) ==
    /\ by # Agent
    /\ state' = "REVOKED"
    /\ state' # state
    /\ UNCHANGED <<now, from, until, renewals, lastSigner>>

Next ==
    \/ Tick
    \/ Check
    \/ \E i \in Impacts : ObserveImpact(i)
    \/ \E req, signer, claimed \in Principals, roots \in 0..2, fresh \in BOOLEAN :
            Renew(req, signer, claimed, roots, fresh)
    \/ \E by \in Principals : Revoke(by)

Spec == Init /\ [][Next]_vars

\* State-space bound for TLC (used as CONSTRAINT, not part of the spec).
Bounds == renewals <= MaxRenewals

-----------------------------------------------------------------------------
(* SAFETY PROPERTIES *)

TypeOK ==
    /\ now \in 0..MaxTime
    /\ state \in States
    /\ from \in Nat /\ until \in Nat
    /\ renewals \in Nat
    /\ lastSigner \in Principals \cup {"none"}

\* L1  Bounded lease: no grant ever exceeds the duration the issuer chose.
BoundedLease == until - from <= Dur

\* L2  Valid means ACTIVE: a lease that is pending or required to
\*     reauthorize, restricted, expired or revoked never answers "valid".
ValidOnlyWhenActive == CheckValid => state = "ACTIVE"

\* L3  Only the lease's issuer can renew it (no hijack by a third party).
OnlyIssuerRenews == renewals > 0 => lastSigner = Issuer

\* L4  The agent never renews its own lease.
AgentNeverRenews == lastSigner # Agent

\* L5  Revocation is absorbing: once REVOKED, the lease stays REVOKED.
RevokedAbsorbing == [][state = "REVOKED" => state' = "REVOKED"]_vars

\* L6  Validity never outlives valid_until.
NoValidityPastExpiry == CheckValid => now < until

\* L7  The agent cannot move the lease to a better state on its own: every
\*     transition into ACTIVE is a renewal signed by a non-agent principal.
NoSelfPromotion == [][(state' = "ACTIVE" /\ state # "ACTIVE")
                        => (renewals' = renewals + 1 /\ lastSigner' # Agent)]_vars
-----------------------------------------------------------------------------
(* NON-VACUITY WITNESSES -- each one MUST be violated in both modes.        *)
(* A violation proves the behaviour is reachable, so L1-L7 are not true     *)
(* merely because renewal, expiry, revocation or reauthorization never      *)
(* happen in the model.                                                     *)
W_NeverRenewed      == renewals = 0
W_NeverExpired      == state # "EXPIRED"
W_NeverRevoked      == state # "REVOKED"
W_NeverPending      == state # "REAUTHORIZATION_PENDING"
W_NeverRenewedAfterExpiry == ~(renewals > 0 /\ from >= Dur)
=============================================================================
