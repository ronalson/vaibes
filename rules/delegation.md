## Delegation

- Handle routine work yourself. Delegate only when work can proceed independently and one agent can't finish it in one pass. Do not use subagents to verify or double-check your own work.
- Run scouts and workers with the `delegate` skill and reviews with the `review` skill. Each role is its own agent in a runtime the `delegate` skill supports:
  - `scout`: read-only reconnaissance, `claude --agent scout`; `agent-role scout --via agy|pi` for another model family.
  - `worker`: implementation, `claude --agent worker` in its own worktree.
  - `reviewer`: read-only review from another model family than yours, `agent-role reviewer`: `agy` when you are Claude, Claude on Opus when you are Antigravity.
- Default models, the reviewer's default tool, and read-only flags live only in the agent files (`~/.claude/agents/`, `~/.gemini/config/agents/`) and `agent-role`; role rules for Pi live in `~/.config/agent-roles/`. When no supported runtime is available, say so instead of starting role agents.
- Packets are files with six brief fields: **Goal**, **Use** (non-inheritable context), **Own**, **Do not**, **Return**, **Stop if**. Read-only roles need only Goal, Use, Return, and Stop if. Workers write their results to files under `<repo-root>/context/runs/`; read-only roles' answers come from their transcripts (Claude's or `agy`'s final reply, or Pi's session `.jsonl`).
- Evaluate every reviewer finding against the code before acting on it.
- Give parallel workers separate worktrees and reconcile their results on the main thread before the next step. Remove the worktrees and branches a run created once its work is merged or reported.
- Never answer a trust or approval prompt in a role's session. Leave it for me.
- If you were started as a scout, worker, or reviewer from a packet, follow the packet and skip this section.
