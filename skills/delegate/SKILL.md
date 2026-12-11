---
name: delegate
description: Hand work to other agents running in Rex panes the user can watch: a worker in its own worktree and tab, on this machine or another Rex host such as a remote dev box, or Pi with another model. Each agent gets a task file and writes a result file. Use when the user asks to delegate, run a spec's phases, offload work to another machine, or try another model.
---

# Delegate

Start other agents as interactive sessions in Rex, give each a task file, and read the result file it writes. The user can switch to any agent's pane and talk to it. You plan, start, check, and merge; the agents do the work.

For a review, use the `review` skill. It starts its reviewer the same way.

## Tools

Each tool runs with the model from its own settings. Pass a model only when the user names one.

| Tool | Worker (edits and runs checks) | Reviewer or helper (writes its result file) |
| --- | --- | --- |
| Claude | `claude --permission-mode auto --add-dir <run folder> "<prompt>"` | `claude --permission-mode acceptEdits --add-dir <run folder> "<prompt>"` |
| `agy` | `agy --mode auto --add-dir <run folder> -i "<prompt>"` | `agy --mode accept-edits --add-dir <run folder> -i "<prompt>"` |
| Pi | `pi --model <provider>/<model> "<prompt>"` | same |

The prompt is always `Read <task file> and do what it says.` Passing it on the command line means you never type into a pane to start an agent.

Pick the tool the user asks for. Otherwise a worker is the same tool as you, and Pi is for a model neither main tool has.

## Task file

Write it as `<run folder>/<name>-task.md`. The run folder is `<repo>/context/runs/<date>-<topic>/`. The agent has none of this conversation, so the task file holds everything it needs:

```markdown
# Task: <name>

## Goal
<What to build or find out, and why.>

## Context
<Repo and worktree path, branch, spec path, the files that matter, anything earlier work changed.>

## Scope
<Files or areas it may change. What it must not touch.>

## Done when
<The checks to run, from the repo's own files or the spec's Validation section.>

## Result
Write `<run folder>/<name>-result.md`, starting with `Status: done`, `Status: blocked`, or `Status: failed`. Then: what changed, the commit SHA and branch, each check with its key output, and anything left open. Commit your work on your branch; do not commit `context/`, push, or merge unless this file says to.
```

A read-only task leaves out Scope and asks for findings or answers in the result file.

## Start a worker

1. Create its worktree from the branch the work builds on. Use the worktree folder the machine's instructions give, otherwise `<repo>.worktrees/`:

   ```bash
   git -C <repo> worktree add -b <topic>/<name> <worktree folder>/<topic>-<name> <base>
   ```

2. Write the task file.
3. Open a tab for it in your session, with the command from [Tools](#tools):

   ```bash
   rex window new -s "$REX_SESSION" <topic>-<name> -c <worktree> --keep-open --focus=false --json -- <command>
   ```

   Keep `.window_id` and `.block_ids[0]`, and add a line to `<run folder>/agents.txt`: `<name> <host or local> <window id> <block id> <worktree>`.
4. Read the pane once it has started. If it shows a trust or approval prompt, tell the user which tab it is in and wait.

   ```bash
   rex capture -s "$REX_SESSION" -b <block> --trim | tail -n 40
   ```

Helpers skip the worktree and run in the checkout they read, in a split of your pane: `rex split -s "$REX_SESSION" -b "$REX_BLOCK" --split=right -c <dir> --focus=false --json -- <command>`.

## Wait and read

Wait for the result file in the background, so you are told when it appears:

```bash
until [ -f <run folder>/<name>-result.md ]; do sleep 15; done
```

If it takes much longer than the work should, read the pane. An agent waiting on a prompt or a question is the user's to answer, so tell them.

Read the result file before acting on it. `Status: done` is a claim: check that the commit exists, that `git diff --stat <base>...<topic>/<name>` stays in scope, and that the checks were run and shown. Run them yourself when the evidence is thin.

To send a follow-up to the same agent, first check that the agent is still the pane's foreground program and that its input box is empty:

```bash
rex block call -s "$REX_SESSION" -b <block> process | jq -r '.foreground.argv0'   # claude, agy or pi
rex send -s "$REX_SESSION" -b <block> 'Read <new task file> and do what it says.'
rex send-key -s "$REX_SESSION" -b <block> enter
```

Anything else in the foreground, such as a shell, means the agent has exited. Never send to your own pane, `$REX_BLOCK`.

## Another machine

The same steps run on another Rex host, such as a remote dev box, so work can continue while this machine is closed. Follow that machine's instructions for where repos and worktrees live.

- Give every Rex command `-S <host>`. That host has its own sessions: create one for the run, with the first agent as its first tab, and use its ID in place of `$REX_SESSION`:

  ```bash
  rex -S <host> session new <topic> -c <worktree> --window <name> --keep-open --json -- <command>
  ```

- Run git and file commands there over `ssh <host>`. The repo, worktree, and run folder all live on that host.
- Have the task file tell the agent to push its branch when it is done. Fetch the branch here to review or merge it.
- Wait with `ssh <host> 'until [ -f <result> ]; do sleep 15; done'`, and read the result with `ssh <host> cat <result>`.

## Phases

When the spec has a `## Phases` section (see `handoff`), run it wave by wave:

1. Create an integration worktree on `<topic>/run` from the current HEAD. Merge there, never in the main checkout.
2. Start one worker per phase in the wave, each on `<topic>/<phase>` from `<topic>/run`, with the phase block quoted in its task file.
3. When every result is in, check each one against its Gate, then merge it with `git -C <integration worktree> merge --no-ff <topic>/<phase>`. Run the gate commands that span phases after the wave merges.
4. A failed gate gets one new task file to the same agent that quotes what failed. A second failure is a stop.
5. Start the next wave from the updated `<topic>/run`.

## Finish

1. Close each tab in `agents.txt` with `rex window close -s <session> <window id>`. Then remove its worktree with `git -C <repo> worktree remove <path>`, after checking that `git -C <path> status --porcelain` is empty. Never use `--force`.
2. Delete the branches that were merged. Ask before deleting any that were not.
3. Tell the user what each agent did, the checks and their results, where the result files are, and what is still open. Point to `review` for the result.

## Stops

Tell the user and wait when an agent is waiting on a prompt or a question, reports `blocked`, needs a destructive action, or fails its checks twice, or when a merge conflict is not one you can resolve with confidence.
