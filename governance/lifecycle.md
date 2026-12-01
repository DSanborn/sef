# Engineering lifecycle and milestone gates

| Milestone | Entry | Work and durable outputs | Measurable exit |
|---|---|---|---|
| Discover | Named stakeholder and starting problem | Observe current workflow, define objective and scope exclusions | Stakeholder can identify the intended user outcome and an observable success condition |
| Specify | Objective owner available | Decompose capabilities and measurable requirements, identify risks and verification fidelity | Every selected approved criterion has a stable ID, owner, test design and prerequisites |
| Design | Reviewed criterion and dependency inventory | Compare interfaces, alternatives, data ownership, threat boundaries and migration | Review records compatibility, failure modes, decision, rollback and case IDs |
| Implement | Definition of Ready satisfied | Claim one coherent increment, reproduce existing boundary, implement and preserve work | Focused positive, negative and adjacent regression observations identify the candidate |
| Integrate | Component checks pass | Exercise public interface on pinned inputs, realistic environment and a prior client | Recorded interoperability, idempotency, cancellation and cleanup where applicable |
| Verify and validate | Reproducible candidate and independent oracle | Run applicable gates and objective-only user trials | Named cases agree with criteria; gaps, skips and human obligations remain visible |
| Release | Reviewable candidate and recoverable deployment | Rebuild from lock, scan, inspect actual payload, sign or attest under site procedure | Required jobs and artifact digests match the exact candidate; maintainer approves deployment |
| Operate and maintain | Authorized rollout and health baseline | Observe service-level indicators; compare error, latency and integrity budgets | Recovery rehearsal restores the specified version and state within the agreed objective |
| Improve | Incident, escaped defect or cycle review | Separate product fault, weak oracle and missing execution; estimate debt and recurrence | Linked corrective criterion detects the original failure and passes a recovery trial |

**Definition of Ready.** Name the approved requirement, independent criterion, responsible owner, dependency readiness, risk and realistic input. Check that the item is available to claim. Define time, cost, attempt and worker limits for this cycle.

**Definition of Done.** Reproduce the outcome through the public entry point, retain reproducible evidence, evaluate a failure and recovery, review affected interfaces, docs and user instructions, and obtain independent review. Record a release decision and outstanding environment obligations. Only the human owner accepts work as Done.

**Sprint operation.** At planning, select a bounded objective and ready items that fit the available review and worker capacity. Link active issues to a sprint, release and parent. At review, compare measured criteria with scope, read back related issue states and carry unfinished work forward. In the retrospective distinguish changed product behavior, ineffective controls, scarce infrastructure and time spent on retries. Give each corrective action an owner and next observation.

**Risk and debt.** Score likelihood and impact on the project's defined scale. Record affected objectives, existing control, evidence, mitigation owner and residual risk. Track accumulated maintenance cost and frequency alongside severity. An exception needs a scope, reason, owner, expiry and independent approval. SEF reports expired exceptions and keeps underlying gate outcomes intact.

**Document governance.** A canonical topic has one owner in [the registry](documents.json). The implemented interface, approved target and measured status are separate records. Record supersession in an ADR, retain old versions, refresh examples and explain divergences. `tools/check_docs.py` detects duplicate topic owners, broken local file links and changed fingerprints of governed sources. Semantic conflicts and stale prose outside the registry require editorial review. Use the [issue](../templates/governance/issue.md), [decision](../templates/governance/decision.md) and [handoff](../templates/governance/handoff.md) templates.
