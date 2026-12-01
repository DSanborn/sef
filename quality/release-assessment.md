# SEF 1.0 engineering assessment

The release objective is an offline engineering foundation that another repository can adopt without losing its existing work. The foundation catalog binds seven approved criteria to seven case groups. The tests exercise the public CLI in disposable repositories, with structured transport fixtures for service operations. [Named test obligations](../verification/obligations.json) · [Release qualification record](qualification.json)

| Surface | Disposition | Evidence and limits |
|---|---|---|
| Local lifecycle, requirements, trace, evidence and status | Implemented and verified locally | New/existing project, malformed input, skipped result, stale receipt, exact commit scope, drift, interrupted migration and rollback are exercised |
| Quality assessments and profiles | Partial | Executable coverage and profile gates, thirteen declared rubric dimensions and manual adjudication. Language, engine, accessibility and GPU toolchains need adopter qualification |
| YouTrack | Implemented and verified against fixtures | Requirement issue create, append-only update, idempotent preview, duplicate detection, ambiguity recovery, hierarchy and phased project/field/board/sprint/search setup, plus dedicated type, state and release version bundles. Real permissions, workflow attachment, dashboard widgets and hosted readback remain open |
| Agent operation | Partial | Shared worktree claims, deadlines, bounded attempts and handoff history exercised. Provider instructions and optional MCP configs are shipped. Live provider sessions, distributed ownership and automated token enforcement need external infrastructure |
| Worker/registry/storage | Partial | Local source archive, fixture S3 readback and deployment-plan preconditions tested. Compose, IaC, GPU overlays and deployment guidance require an authorized worker and real registry/object store |
| Workbench integration | Implemented and verified at the report boundary | Synthetic contract input, expected run/scenario/revision, separate execution and cleanup. Live authentication, artifact retrieval, SDK and application-session qualification are outstanding |
| Security and supply chain | Partial | Hygiene, digest, release-file and license policy controls have negative tests. Full current scanner suite, signing, identity assurance and hosted provenance remain release-site obligations |
| SDLC and documentation | Implemented locally or documented | Canonical topic ownership, governed source fingerprints, local links, measurable stage exits and templates. Semantic conflict resolution, independent acceptance and maturity judgements require a reviewer |

## Independent review and corrective work

Reviewers reproduced false positives from a skipped test and the teaching example in an existing project. They found dirty sources attributed to a clean SHA, a review claim without a return path, a bootstrap approval reusable on another endpoint and issue updates capable of replacing concurrent human prose. Regression tests now exercise those boundaries. Workbench inspection gained an explicit completed-run mode, and bootstrap exposes remaining operator-owned setup. Independent retests confirmed dirty-worktree release and refusal of a stale field-bundle approval. The release checker enforces agreement between test discovery and the named obligations.

## Remaining debt and next criteria

1. Qualify both hosted CI configurations on the exact candidate and preserve original job reports. Qualify toolchain dependencies, scanner data age, release signing and registry promotion on the designated platform.
2. Exercise a dedicated test project on the existing YouTrack installation after authorization. Check permission denials, pagination, custom fields and bundle ownership, project queries, sprint membership, release versions, dashboard visibility, OAuth and recovery after an ambiguous write. Existing remote services were outside local validation.
3. Exercise AVA's first real criterion on its actual build. Validate the SDK/Workbench report boundary with run-bound artifacts and a separately measured candidate, include interrupted/recovered runs and independent human review.
4. Measure platform-specific profiles and nonfunctional targets. Verify actual GPU/driver identity, quality of human first use, reproducibility across hosts, backup restore objectives and distributed worker contention. Extend portable state locking and receipt signing before multi-host write coordination.
5. Decide publication licensing with the owner before external distribution. No third-party source or source-project license was transplanted; this release records no legal grant on the owner's behalf.
