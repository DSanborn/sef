# Engineering instructions

Read the project instructions, active decision records and the approved criterion before editing. Inspect working tree changes and the prior evidence for the case. Use `sef trace REQ-ID` to find the case and dependent work.

For an authorized bounded cycle, claim the requirement with `sef cycle claim` in a committed worktree. Assign a single implementer. Record the user objective, implementation boundary, time budget, reproducible signal and remaining uncertainty. Each repair consumes an attempt. Use the shared project tracker to coordinate separate clones.

Capture baseline failure, positive result and recovery through the public entry point. Run the affected case and project gates. Point the reviewer to the commit, exact receipt IDs, acceptance text and any still-unverified environment. Allow the reviewer to reproduce independently. The maintainer owns acceptance, deployment and external publication.
