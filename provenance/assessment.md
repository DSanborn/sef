# Extraction assessment

The source was a clean My Little ATAK Helpers checkout at `20d85408663d9cf9aeffef4aceeb88e6b8c83232`. The inventory covered 1,573 tracked paths across engineering docs, plans, catalogs, historical evidence, CI, scripts, tests, agent instructions, service modules, SDKs, deployment configuration and frontend journeys. The [machine-readable assessment](source-assessment.json) records 21 capability families, source file SHA-256s, selected case IDs, historical receipt/candidate identities, limitations and extraction destinations. `python3 tools/verify_origin.py /path/to/source` independently checks the retained references against Git objects. Running SEF on a consumer does not need the source checkout.

There were 3 objectives, 9 features, 27 capabilities, 148 requirements, 151 cases and 14 findings. All 598 historical receipt files matched their content-addressed names. They covered 127 distinct cases. The source matrix at this revision reported 146 active approved requirements, of which 18 were verified, 5 partial, 12 blocked, 107 stale and 4 unverified. A historical positive result establishes that an identified source case passed at the recorded candidate. It does not qualify its portable replacement.

| Classification | Meaning in the source map |
|---|---|
| Implemented and verified | Identified implementation and historical execution in the recorded scope; inspect receipt revision and scope before reuse |
| Implemented but unverified | Implementation inspected, applicable independent execution evidence missing for the stated use |
| Partially implemented | Some components or environments qualified, substantial parts remain open |
| Documented only | Method, design or acceptance exists; execution credit requires implementation and an observation |
| Proposed | Candidate extension or generalization with no qualifying portable implementation |

**Decisions.** Reimplement the requirement graph, receipt scope, idempotent reconciliation, quality controls, durable handoffs, source-bound documentation and software baseline as small offline modules. Keep hosted worker and service integration optional. Replace machine-specific service deployment with endpoint configuration and deployment templates that target existing infrastructure.

**Additional lessons.** Preserve the denominator when configuration exclusions reduce combinatorial test coverage. Record observer cost and unknown state when telemetry is unavailable. Correlate process ownership before cleanup. An accepted protocol request, a measured application result and cleanup each require independent observations. Check a shipped package's contents in addition to testing its source. Reconciliation of generated documentation should detect stale source inputs. The source-map entries identify which of these have a portable implementation and which are design guidance.

**Excluded material.** The archive contains newly authored general-purpose code, synthetic examples and provenance metadata. Subject applications, simulation protocols, device workflows, licensed binaries, existing service deployment secrets, historical logs and proprietary SDK implementations are outside the distribution. Raw historical receipts remain in their original source repository. The public Workbench report contract is an optional boundary for future qualified integration.
