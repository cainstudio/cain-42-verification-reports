# Sovereign Evolution 8 — Formal assurance

Model: `verification/sovereign/e8_enforcement_route_z3.py`. It imports the Evolution 7 kernel model (34-check chain)
unchanged and wraps it in the 15-stage route `ROUTE`:
- MCP framing
- MCPGate decision and capability
- gate reachability and endpoint uid
- peer operation set
- request schema
- registry and implementation pin
- issuer
- kernel
- intent
- containment

Results are in `formal_results.json`: **21/21 properties hold** with z3 5.1.0.
- 20 are Z3 properties. Each one is an UNSAT counterexample query, plus a SAT control showing the property is not vacuous, plus a mutant that removes the stage and must become SAT.
- One is an explicit-state property, E8-F07, covering concurrent consumption by 2–4 presenters with the non-atomic mutant violating.

| Requested claim | Property |
|---|---|
| every protected execution requires valid authorization | E8-F01 |
| admitted by the intended boundary | E8-F02 |
| no gate outage triggers direct execution | E8-F03 (mutant models a fallback) |
| no execution after containment failure | E8-F04 |
| plan matches the authorized request | E8-F05 |
| principal and tenant bound | E8-F06 |
| single-use authorization | E8-F07 |
| revocation and expiry not bypassable | E8-F08 |
| unregistered tool cannot run as registered | E8-F09a, E8-F09b |
| policy failure cannot allow | E8-F10, E8-F10b |
| ledger failure cannot permit | E8-F11, E8-F11b |
| legacy route cannot bypass | E8-F12 (only with `CAIN_STDIO_REQUIRE_TALOS`; without it the legacy route exists, which is the SAT control), E8-F12a-c |
| evidence failure not reported as complete | E8-F13b; also E8-F13a (success only when it ran and succeeded), E8-F13c (NOT_EXECUTED only when nothing ran) |

## Link to the implementation

`tests/sovereign/evolution_08/test_e8_formal_link.py` holds one breaker per stage, and it fails if `ROUTE` and the
breakers diverge.
- Each breaker breaks its stage in the real proxy, gate, kernel and worker. The test then checks that the client-visible outcome and "did the workload receive the request" equal `predict()`. All 15 do.
- The unbroken route, a failing tool and a lost reply also match the model.
- Modelling note: "started" means the request was handed to the workload. When containment is not proven, the launcher starts and stops without receiving the request, and the test observes exactly that.

## Mutation

`scripts/sovereign/mutation_e8.py` makes 36 single-line source mutants across the gate, gate client, dispatcher,
proxy and service client. **36/36 are killed** (`EVOLUTION_8_MUTATION_RESULTS.json`).

The first run had one survivor, G17: the tool's own timeout ceiling was ignored. A test was added that asks for 30 s
on a 1 s tool, and the mutant is now killed. No mutant is classified as equivalent.

## Outside the model

- Stages are Booleans. The model does not show that each check is implemented correctly; the tests and mutants are the evidence for that.
- It does not cover Landlock, seccomp, SQLite or Ed25519.
- It does not cover routes absent from the registry, such as R05 and R11–R20.
- It does not prove the absence of other routes.
- It does not cover multi-host operation.
