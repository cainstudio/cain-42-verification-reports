---- MODULE ArgusLease_TTrace_1791733098 ----
EXTENDS Sequences, TLCExt, ArgusLease_TEConstants, Toolbox, Naturals, TLC, ArgusLease

_expression ==
    LET ArgusLease_TEExpression == INSTANCE ArgusLease_TEExpression
    IN ArgusLease_TEExpression!expression
----

_trace ==
    LET ArgusLease_TETrace == INSTANCE ArgusLease_TETrace
    IN ArgusLease_TETrace!trace
----

_inv ==
    ~(
        TLCGet("level") = Len(_TETrace)
        /\
        now = (2)
        /\
        until = (2)
        /\
        from = (0)
        /\
        state = ("EXPIRED")
        /\
        renewals = (0)
        /\
        lastSigner = ("none")
    )
----

_init ==
    /\ state = _TETrace[1].state
    /\ now = _TETrace[1].now
    /\ until = _TETrace[1].until
    /\ from = _TETrace[1].from
    /\ renewals = _TETrace[1].renewals
    /\ lastSigner = _TETrace[1].lastSigner
----

_next ==
    /\ \E i,j \in DOMAIN _TETrace:
        /\ \/ /\ j = i + 1
              /\ i = TLCGet("level")
        /\ state  = _TETrace[i].state
        /\ state' = _TETrace[j].state
        /\ now  = _TETrace[i].now
        /\ now' = _TETrace[j].now
        /\ until  = _TETrace[i].until
        /\ until' = _TETrace[j].until
        /\ from  = _TETrace[i].from
        /\ from' = _TETrace[j].from
        /\ renewals  = _TETrace[i].renewals
        /\ renewals' = _TETrace[j].renewals
        /\ lastSigner  = _TETrace[i].lastSigner
        /\ lastSigner' = _TETrace[j].lastSigner

\* Uncomment the ASSUME below to write the states of the error trace
\* to the given file in Json format. Note that you can pass any tuple
\* to `JsonSerialize`. For example, a sub-sequence of _TETrace.
    \* ASSUME
    \*     LET J == INSTANCE Json
    \*         IN J!JsonSerialize("ArgusLease_TTrace_1791733098.json", _TETrace)

=============================================================================

 Note that you can extract this module `ArgusLease_TEExpression`
  to a dedicated file to reuse `expression` (the module in the 
  dedicated `ArgusLease_TEExpression.tla` file takes precedence 
  over the module `ArgusLease_TEExpression` below).

---- MODULE ArgusLease_TEExpression ----
EXTENDS Sequences, TLCExt, ArgusLease_TEConstants, Toolbox, Naturals, TLC, ArgusLease

expression == 
    [
        \* To hide variables of the `ArgusLease` spec from the error trace,
        \* remove the variables below.  The trace will be written in the order
        \* of the fields of this record.
        state |-> state
        ,now |-> now
        ,until |-> until
        ,from |-> from
        ,renewals |-> renewals
        ,lastSigner |-> lastSigner
        
        \* Put additional constant-, state-, and action-level expressions here:
        \* ,_stateNumber |-> _TEPosition
        \* ,_stateUnchanged |-> state = state'
        
        \* Format the `state` variable as Json value.
        \* ,_stateJson |->
        \*     LET J == INSTANCE Json
        \*     IN J!ToJson(state)
        
        \* Lastly, you may build expressions over arbitrary sets of states by
        \* leveraging the _TETrace operator.  For example, this is how to
        \* count the number of times a spec variable changed up to the current
        \* state in the trace.
        \* ,_stateModCount |->
        \*     LET F[s \in DOMAIN _TETrace] ==
        \*         IF s = 1 THEN 0
        \*         ELSE IF _TETrace[s].state # _TETrace[s-1].state
        \*             THEN 1 + F[s-1] ELSE F[s-1]
        \*     IN F[_TEPosition - 1]
    ]

=============================================================================



Parsing and semantic processing can take forever if the trace below is long.
 In this case, it is advised to uncomment the module below to deserialize the
 trace from a generated binary file.

\*
\*---- MODULE ArgusLease_TETrace ----
\*EXTENDS IOUtils, ArgusLease_TEConstants, TLC, ArgusLease
\*
\*trace == IODeserialize("ArgusLease_TTrace_1791733098.bin", TRUE)
\*
\*=============================================================================
\*

---- MODULE ArgusLease_TETrace ----
EXTENDS ArgusLease_TEConstants, TLC, ArgusLease

trace == 
    <<
    ([now |-> 0,until |-> 2,from |-> 0,state |-> "ACTIVE",renewals |-> 0,lastSigner |-> "none"]),
    ([now |-> 1,until |-> 2,from |-> 0,state |-> "ACTIVE",renewals |-> 0,lastSigner |-> "none"]),
    ([now |-> 2,until |-> 2,from |-> 0,state |-> "ACTIVE",renewals |-> 0,lastSigner |-> "none"]),
    ([now |-> 2,until |-> 2,from |-> 0,state |-> "EXPIRED",renewals |-> 0,lastSigner |-> "none"])
    >>
----


=============================================================================

---- MODULE ArgusLease_TEConstants ----
EXTENDS ArgusLease

CONSTANTS a, i, o

=============================================================================

---- CONFIG ArgusLease_TTrace_1791733098 ----
CONSTANTS
    Mode = "as_built"
    Agent = a
    Issuer = i
    Others = { o }
    Dur = 2
    DefaultDur = 5
    MaxTime = 6
    MaxRenewals = 3
    o = o
    i = i
    a = a

INVARIANT
    _inv

CHECK_DEADLOCK
    \* CHECK_DEADLOCK off because of PROPERTY or INVARIANT above.
    FALSE

INIT
    _init

NEXT
    _next

CONSTANT
    _TETrace <- _trace

ALIAS
    _expression
=============================================================================
\* Generated on Sun Oct 11 15:38:21 UTC 2026