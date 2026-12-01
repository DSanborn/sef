# Adopt, upgrade and recover

Keep an unpacked SEF release in a tools directory, or pin the foundation repository as a read-only dependency at an exact commit. On a second computer, extract the ZIP, run `python3 -B examples/demo.py` from its top-level `sef` directory, then put that directory's `bin` on PATH. A ZIP extractor that discards executable modes can invoke `python3 /path/to/sef/bin/sef`. The CLI reads its adjacent schemas, profiles and templates. Move the complete distribution together.

## Existing repository

1. Start from a known Git candidate. Record existing tests, CI entry points, agent instructions, package locks and any uncommitted work. Select one product outcome small enough for an independently observed regression.
2. From the project root run `sef adopt --dry-run`. The plan creates a private `.sef` subtree. Run `sef adopt` after reviewing the paths. An existing `.sef` directory is a collision. Inspect its manifest and preserve it. Other files in the project stay under their current owners.
3. Replace the proposed teaching requirement in `.sef/catalog.json` with the product objective, capability, approved criterion, real implementation paths and case. Include the actual test code and dependencies under `inputs`. Exercise both the failure and recovery. The [executable adoption example](../examples/demo.py) performs this conversion on an existing arithmetic library.
4. Select profiles in `.sef/manifest.json`. Each entry in `overrides` maps a check such as `python.test` to a reviewed argument array. Optional wrappers can translate the project tool's results into named positive observations. Keep credentials in the worker environment. `sef doctor` reports missing tools. `sef validate` checks both contracts.
5. Commit project configuration, product files and tests. Then run `sef verify --run`, `sef gates`, `sef report --format markdown` and inspect the retained logs. Submit the exact commit and receipts for review. A missing approved criterion, drifted policy or failed gate requires a fresh review. Runtime state and logs live below the ignored `.sef/state/`.
6. Compare any existing repository instructions with [the agent templates](../templates/agents). Copy selected guidance into the owning files by review. Introduce CI through the project's existing pipeline entry point.

## First criterion for an AI project

Choose an observable outcome. For a document classifier, one criterion might be “given the billing fixture, return valid JSON with category `billing`.” Put the fixture, prompt, expected result and checker under version control. List their paths in the case inputs. Record the model revision and evaluation settings with the run.

A local fixture lets you exercise the checker before paying for a model call. Feed it an incorrect category and confirm that it fails, then restore the expected result. Run the same check on real model output before crediting the model. If your team already has an evaluation runner, the [external report example](../integrations/external_reports/README.md) shows how to carry its run identity, verdict and observations into a case.

## Controlled baseline change

A consumer manifest identifies SEF version, compatible schema major, minimum Python, adopted profiles, enabled capabilities, integrations, command overrides, exceptions and vendor-owned file hashes. The issue tracker, assessment and verification capabilities can be enabled separately. `general` is the base profile.

Version 1.1 can upgrade a 1.0 baseline or the supplied 0.9 compatibility fixture. Only `.sef/policy.md` and the baseline fields in the manifest change. The catalog, project tests and overrides have separate ownership. `sef doctor` reports local edits to the managed policy. Preserve the edit on a branch and reconcile it before upgrading.

```sh
sef upgrade --dry-run
sef upgrade
sef doctor
sef rollback --dry-run
sef rollback
```

The project lock serializes changes. A pending journal records both configurations before the first replacement. After an interrupted upgrade, run `sef rollback --dry-run` to inspect recovery. Restoring the saved version checks both files against the known old and new values. If the manifest or policy has since changed, recover on a separate branch by three-way review. Retain the last upgrade checkpoint until its supported rollback window closes. Newly initialized projects have no prior upgrade checkpoint.
