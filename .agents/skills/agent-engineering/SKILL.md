---
name: agent-engineering
description: Use when changing LifeMate agent roles, project instructions, skill routing or handoff execution boundaries.
---

# LifeMate agent engineering

Read root `AGENTS.md`, authorization and phase tracker. Keep one project instruction root at `.agents`; role Markdown files do not install agents or authorize delegation.

Route this project to audio/history, tool-calling, SDK, evaluation and deployment work, not another repository's ledger, actors or simulator versions. Preserve existing tested code and explicit API ownership.

For UIT/H200/Slurm matters, read `run-uit-hpc` and its full local UIT policy before commands. Keep policy evidence and resource limits intact.

The requested next-session batch is P00 through P05, including P01.a/P01.b: separate plans, tests and reports per phase; continue across passed gates, stop at P05 or an actual blocker. Do not replace this with a single giant phase.

Validate relative links, frontmatter and actual helper behavior. Discovery and agent obedience are separate claims; no fresh-agent validation or independent review without real authorized runs. Preserve a recoverable backup before retiring unrelated imported instructions.
