---
name: lifemate-project
description: Use when starting a LifeMate session, checking project progress, picking up a task or preparing a handoff.
---

# LifeMate project context

Follow the session protocol in root `AGENTS.md` ("Cách làm việc nhóm"): pull `main`, read `docs/STATE.md`, read your GitHub issue, compare its "Dựa trên" section with `docs/STATE.md`. Do not read historical handoff docs (`docs/handoff/CONTEXT.md`, `PROMPT_NEXT_SESSION.md`, `docs/superpowers/`, old phase reports) unless the task needs them.

Status comes from `docs/STATE.md`, issues, commits and artifacts, not skill prose. Verify Git status/log and actual files before reporting progress. A handoff is a comment on the issue in the template's "Kết quả" format, not a new Markdown file; update `docs/STATE.md` only in the PR that changes a recorded fact.

Dataset may be local under ignored `dataset/`; do not track/push it or read files under `*_environment/`. Preserve the input/SDK boundaries and real model/resource constraints. Use train-only development labels correctly; no public/private labeling to tune. Load `run-uit-hpc` and full UIT policy before school-server advice or work. Roles do not grant delegation authority.
