---
name: sef-reconciliation
description: Review a SEF tracker projection, recover an interrupted write and confirm requirement-to-issue identities.
---
Read the configured destination and compare `sef sync` with the approved catalog change. A preview identifies the planned create or version note. Check project, source keys, generated text, conflicts and unmapped remote keys.

For an authorized write, apply the reviewed digest to the same endpoint and read the preview again. Inspect the mapped issue and check that one key resolves to one issue. Preserve human-owned fields. On an ambiguous earlier write, reconcile the recorded intent against the remote project before retrying. Report the confirmed identity and any pending work.
