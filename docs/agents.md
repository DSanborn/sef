# Codex and Claude Code collaboration

Install the [shared instructions](../templates/agents/AGENTS.md) through a reviewed edit. Claude Code's [entry point](../templates/agents/CLAUDE.md) imports the same file. The role and evidence contracts apply equally to a human or another agent. The baseline can run without an AI provider.

| Role | Owned decision and output |
|---|---|
| Planner | Objective, exact criterion, eligible issue, dependencies, budget and stopping condition |
| Implementer | Single durable claim, private branch/worktree, focused patch, failing and recovered observations |
| Independent reviewer | Read the candidate and original criteria, challenge code, architecture, security, gains/losses and oracle; record finding and receipt |
| Release maintainer | Verify exact candidate and records, approve exception/acceptance, own remote publication |

An operator can start an isolated checkout with `git worktree add -b feature/topic ../topic HEAD`. Run `sef cycle claim REQ-ID --actor alice --attempts 3 --minutes 60` there. All worktrees of that repository share the Git common-directory claim. `sef cycle status REQ-ID` shows the checkpoint. Each repair consumes `sef cycle attempt`; check the deadline before continuing. Handoff requires a clean committed candidate and fresh passing criteria. Use `sef cycle handoff` with the original requirement and actor; a second reviewer receives the resulting candidate and receipts. A reviewer can run the same cases in another worktree and attach a separate report. Record human disposition in the tracker and release the claim with `sef cycle release`. Handoff/release snapshots remain in local claim history.

Actor names are coordination metadata. Separate identities, approval enforcement and cross-clone claims require the real issue/CI service. In multi-machine operation serialize writers through one approved queue. Worktrees have their own ignored evidence store. Transfer only reviewed evidence to the reviewer. Preserve project state when a service is unavailable; compare the pending intent with the service before retrying.

For context recovery, retain the requirement, current candidate, receipt digests, residual budget, approvals and next unmet criterion in [a handoff](../templates/governance/handoff.md). Keep raw logs and secret environment values out of agent prompts. Bound model time, token and spending limits in the provider before starting an automated session. The local CLI enforces attempt and wall-clock checks at transitions; it does not supervise a paid model session.

Install either skill from [templates/agents/skills](../templates/agents/skills) into the project's `.agents/skills` for Codex or `.claude/skills` for Claude Code, preserving each skill's folder name. Use qualification for a named criterion and reconciliation for reviewed issue projections. Configure only the MCP tools needed for the role. [Official YouTrack MCP guide](https://www.jetbrains.com/help/youtrack/server/model-context-protocol-server.html) · [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp)
