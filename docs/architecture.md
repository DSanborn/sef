# Architecture and ownership

SEF is a POSIX file-based CLI. Python's standard library covers process groups, hashing, file transactions, Git invocation and the HTTPS client. This keeps the offline baseline transferable. Multi-host scheduling, component registries and application telemetry remain adapter concerns.

| Boundary | Inputs | Outputs and authority |
|---|---|---|
| Requirements | Draft 2020-12 contracts, reviewed project JSON and project paths | A validated graph, impact set and criterion matrix |
| Verification | Selected case, declared files, environment, command and oracle | Immutable log and receipt; a current projection decides coverage |
| Quality | Adopted profiles, objective evidence and domain rubric | Bounded gate observations, evidence gaps and measured dimensions |
| Lifecycle | Distributed baseline and consumer manifest | Install plan, managed-hash comparison, durable upgrade/rollback checkpoint |
| Integration | Configured project identity, credential provider and reviewed source keys | A projected issue, confirmed mapping, note and additive relation |
| Collaboration | Approved requirement, actor, Git worktree, deadlines and attempt budget | A single claim across linked worktrees and candidate-specific handoff history |
| Operations | Worker image, tracked file set, artifact digest and scoped credentials | A tested candidate, immutable package and readback evidence |

`bin/sef` dispatches through `sef_core/cli.py`. The catalog and evidence modules do not consult a tracker. Tracker projections consume current verification state. Read-only reporting runs without a service. `sef_core/io.py` owns strict JSON parsing, schema checks, path confinement, atomic writes and advisory locks.

## ADR-001 · Separate declared scope from observation

A requirement can be approved with uncovered criteria. A case must resolve to a criterion. An approved architecture file, a passing process and a successful remote request each answer different questions. The report credits a criterion only when it has implementation references and all of its named cases have fresh positive observations. Partial coverage remains visible in the numerator and denominator.

## ADR-002 · Share versioned contracts and keep installation additive

A versioned JSON manifest and two public schemas enable independent editors and reporting. The bundled validator implements the specific JSON Schema keywords used by those contracts. Graph constraints and filesystem checks run after structural validation. An adopter may use a full Draft 2020-12 validator as an independent cross-check. A release ships schemas, templates and executable code together.

The single managed policy file makes migration and rollback inspectable. Project-specific instructions and catalogs remain editable. Full starting templates are examples and fall outside vendor-owned upgrade surfaces.

## ADR-003 · Keep the execution trust boundary explicit

Reading and validating project configuration is separate from running its commands. Case commands and profile overrides are trusted project code with the privileges of the caller. Use a disposable, least-privileged worker for an unfamiliar checkout. Only a reviewed command runs through the local runner. A retained hash detects corruption or later changes. Independent signing and remote immutable storage require the consuming site's release infrastructure.

## ADR-004 · Preserve independent project management

The versioned catalog owns product scope, and execution records own measured results. Teams using the optional YouTrack adapter keep assignments and workflow state in their tracker. Verification updates append issue notes so people can edit the description independently. The tracker transport preserves installation path prefixes and refuses redirects. An operator configures administrative credentials separately from the routine issue writer.
