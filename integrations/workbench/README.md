# External Workbench verification

At the assessed source revision the Test Library exposes `GET /api/v1/test-library/runs/{ident}/report` (operation `library_report`) and `GET /api/v1/test-library/runs/{ident}/artifacts/{filename}`. An independent observer may export a report through an authorized read-only client. Scope access to the run and use the filenames advertised by that report.

Use the standalone inspector on the exported bytes. Supply the expected run UUID, scenario UUID and published integer revision obtained from the authorized invocation.

```sh
python3 inspect_report.py report.json --run "$RUN_ID" --scenario "$SCENARIO_ID" --revision 3
```

Inspection emits the report hash, environment digest, operation versions, step status and evidence levels, execution verdict, end time, cleanup and artifact names. It accepts partial results for diagnosis. For a completed-run gate add `--require-pass`; the gate checks the successful verdict, terminal state, end time, observations and known successful cleanup message. Bind the actual operation and independent result to the local criterion in a separate wrapper. Verify each retrieved artifact against its expected digest and scope the transport authorization outside SEF.

A Workbench RunReport has no SEF case ID or consuming product Git SHA. Supply that binding through independently retained launch and subject inventory. The SDK's registration, compatible contract, challenge, readiness, active session and acknowledged cleanup are reusable producer concepts. A production integration needs subject-side instrumentation, a versioned application contract, measured release isolation and live positive, interrupted and recovered runs. This foundation ships a fixture-tested report reader. It contains no subject integration or SDK runtime.
