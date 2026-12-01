# Inspect an external evaluation report

A CI runner, model evaluation harness or application test suite can export a JSON report for SEF to inspect. Supply the expected run ID, scenario ID and revision from the job that requested the evaluation. A scenario is a named group of checks, such as an answer-format evaluation.

Run the bundled fixture from the foundation root. It uses a synthetic observation and runs offline.

```sh
python3 integrations/external_reports/inspect_report.py \
  integrations/external_reports/example.json \
  --run eval-017 --scenario answer-format --revision 2 --require-pass
```

The inspector prints a summary with the digest of the original report. In strict mode it also prints `Observed completed evaluation with confirmed cleanup` after all checks pass. A project case can use that complete line as its required output. Omit `--require-pass` to inspect failed or unfinished runs.

| Field | Meaning |
|---|---|
| `id`, `scenario_id`, `revision` | Two nonempty string identifiers and the integer revision of the evaluation definition. They must match the independently supplied values. |
| `state`, `execution_verdict` | Run status and overall verdict. Both must equal `passed` for strict acceptance. |
| `started`, `ended` | Finite numeric times in seconds on the same clock. Strict acceptance requires an end at or after the start. |
| `cleanup_status` | The harness emits `complete` after confirming cleanup. In-progress, failed or unknown cleanup leaves strict acceptance pending. |
| `results` | Each observation has a step, operation and status. Strict acceptance requires at least one observation and every status must equal `passed`. Optional `operation_version` and `evidence_level` describe the observation. |
| `artifacts`, `environment_sha256` | Optional artifact references and environment digest for later review. |

Use the [example report](example.json) to map your runner's fields. When a criterion requires a particular metric, model revision, test population or artifact, check that evidence in the consuming case as well. The summary identifies the reported execution and its bytes. Reproducing the evaluation requires the relevant model, inputs and environment.
