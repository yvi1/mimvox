# AGENTS.md

- For OpenSpec propose/apply/verify/archive workflows, use the local `openspec-git-discipline` skill to enforce proposal commits before apply and merge-before-archive discipline.
- In Codex CLI, before spawning `adversarial-author`, `adversarial-reviewer`, `senior-dev`, or `senior-qa`, read `.agents/agents/<role>.md` from this repository and include its full instructions in the delegation message alongside the task.
- In Copilot CLI, use the matching repository agent in `.github/agents/` for these roles; each profile directs the agent to read and follow the shared instructions in `.agents/agents/`.- The `code-reviewer` role is not a CLI subagent in any CLI: the main agent runs it as an Orca worker on Codex (`gpt-6.3-astra`) through the Orca `orchestration` skill, as `operations.apply.guidance` in `openspec/config.yaml` says. The Claude Code subagent `.claude/agents/code-reviewer.md` (Opus 5.6) is only its fallback when Codex cannot run.
- OpenSpec files and agent folders exist only in the fork `yvi1/mimvox`: keep them out of every pull request to `tarpetos/mimvox` (see `context` in `openspec/config.yaml`).
