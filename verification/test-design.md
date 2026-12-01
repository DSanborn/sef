# Verification design and operations

Start with the independently observable user or system outcome. Distinguish the action, the observation channel and the oracle. For environmental tests capture desired configuration, observed software and hardware versions, ownership and time source. Register the observer before the action. Keep original, receiver and monotonic times separate when measuring latency.

| Method | Suitable observation | Boundary to retain |
|---|---|---|
| Unit or contract | Deterministic public return or rejected invalid input | Function/API version, fixtures and exact assertions |
| Integration or system | Data received by an independent consumer | Service/worker identity, input digest, timeout and cleanup |
| End-to-end or UX | User achieves an objective from a realistic initial state | Public entry, independent operator, viewport/accessibility, failure and recovery |
| Regression or reliability | A known defect is detected, interruption and retry restore state | Reproduction and recovery, attempts, ownership and resource accounting |
| Performance | Latency and throughput at defined concurrency | Warm-up, sample size, percentile, machine class, variation and observer cost |
| Manual or hardware | Attributable observation in an identified real environment | Operator, timestamp, instrument uncertainty and missing coverage |

Choose representative combinations and state excluded pairs. Report feasible combinations exercised over feasible combinations identified; a count of test invocations cannot establish interaction coverage. For stochastic cases retain seeds, repetitions, confidence bounds and acceptance tolerance.

The case catalog acts as a portable test library. `sef verify --run --case VC-ID` executes trusted argv in order under the project lock. Each case gets a process group, a timeout up to one hour and a 1 MiB combined output limit. The runner kills remaining members of that group on exit. Detached services and hardware need an explicit owner-aware cleanup adapter. A test wrapper emits its required marker as a complete line only after the actual oracle passes. Manual cases report pending. The supplied self-qualification wrapper rejects skipped, missing, duplicated and unexpectedly successful tests.

Receipts include outcome, log hash, times, duration, command, selected environment, Python and platform, fingerprint and clean Git revision when available. Local working-file observations can support exploration. A release claim needs a clean commit and independent reproduction. Inspect the newest receipt and raw log under `.sef/state`. Failure logs also receive content hashes. Command output can include private data, so keep raw evidence in a restricted store and share only reviewed extracts. Preserve release evidence under the site's retention policy, prune by reviewed release eligibility and test restoration on a separate worker.

Use GitHub schedules or the existing GitLab scheduler to invoke the same pinned worker and cases. Serialize exclusive hardware trials with a CI resource group. Split independent cases into jobs with separate writable project state; retain their logs and receipts separately. A cross-worker aggregation service and a live reservation scheduler are future integrations.
