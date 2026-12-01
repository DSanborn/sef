# Changelog

## 1.1.0 · 2026-11-30

Adds a self-contained AI evaluation example and a portable Git input manifest. External report producers can use their own run and scenario identifiers and emit `cleanup_status: complete` for strict acceptance. Use `integrations/external_reports/inspect_report.py` to check an export and `tools/verify_origin.py` to record or verify the evaluation inputs.

## 1.0.0 · 2026-11-30

First standalone local release. Adds the offline CLI, versioned requirements and manifest schemas, dependency and evidence matrix, safe project adoption, journaled policy migration, bounded claims, project profiles, YouTrack projection and worker templates. Includes regression checks and a portable release procedure.

The 0.9.0 directory is a compatibility fixture for migration testing. Version 1.0.0 is the first published candidate in this repository.
