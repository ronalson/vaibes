---
name: delegate
description: Hand work to other agents running in Rex panes the user can watch, such as a worker in its own worktree and tab, on this machine or another Rex host such as a remote dev box, or Pi with another model. Each agent gets a task file and writes a result file. Use when the user asks to delegate, run a spec's phases, offload work to another machine, or try another model.
---

# Delegate

Start other agents as interactive sessions in Rex, give each a task file, and read the result file it writes. The user can switch to any agent's pane and talk to it. You plan, start, check, and merge; the agents do the work.

For a review, use the `review` skill. It starts its reviewer the same way.

Agents in panes need Rex. On this machine, `$REX_SESSION` and `$REX_BLOCK` are set when you run in a Rex pane; when they are not, tell the user instead of opening panes here. Scouts, and runs on another Rex host, don't need them.

## Tools

Each tool runs with the model from its own settings. Pass a model only when the user names one.

| Tool | Command |
| --- | --- |
| Claude | `claude --permission-mode auto --add-dir <repo>/context "<prompt>"` |
| `agy` | `agy --mode auto --add-dir <repo>/context -i "<prompt>"` |
| Pi | `pi --model <provider>/<model> "<prompt>"` |

Workers and reviewers use the same command; the task file says whether to change code. `auto` lets the agent work without stopping for each read or edit, and `--add-dir <repo>/context` lets an agent in a worktree read the spec and write its result file. For a repository or pull request you don't trust, leave out `auto`, so the agent asks before it runs anything.

The prompt is always `Read <task file> and do what it says.` Passing it on the command line means you never type into a pane to start an agent.

Pick the tool the user asks for. Otherwise a worker is the same tool as you, and Pi is for a model neither main tool has.

## Scouts

A scout answers one read-only question fast, such as where something is called or what a log says. It runs once in Pi with the machine's scout model and only read tools, and prints its answer, so it needs no pane, task file, or result file:

```bash
pi -p --model "$PI_SCOUT_MODEL" --tools read,grep,find,ls '<question, with the paths it should read>' < /dev/null
```

`PI_SCOUT_MODEL` is set in the machine's shell config. When it is unset, say so instead of picking a model. Check what a scout reports before relying on it.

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
Write `<run folder>/<name>-result.md`: what changed, the commit SHA and branch, each check with its key output, and anything left open. Commit your work on your branch; do not commit `context/`, push, or merge unless this file says to. Write the file's last line only when everything else is in it: `Status: done`, `Status: blocked`, or `Status: failed`.
```

A read-only task leaves out Scope and asks for findings or answers in the result file. A follow-up round gets a new task file and a new result file, such as `<name>-task-2.md` and `<name>-result-2.md`, so an earlier result is never mistaken for the new one.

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

   Keep `.window_id` and `.block_ids[0]`, and add a line to `<run folder>/agents.txt`: `<name> <host or local> <session id> <window id> <block id> <worktree>`.
4. After about 10 seconds, read the pane. If it shows a trust or approval prompt, tell the user which tab it is in and wait.

   ```bash
   rex capture -s "$REX_SESSION" -b <block> --trim | tail -n 40
   ```

Helpers skip the worktree and run in the checkout they read, in a split of your pane. Record them in `agents.txt` with `-` for the window and the worktree:

```bash
rex split -s "$REX_SESSION" -b "$REX_BLOCK" --split=right -c <dir> --keep-open --focus=false --json -- <command>
```

## Wait and read

Wait in the background for the result file's status line, so you are told when it is written. The wait gives up after an hour:

```bash
f=<run folder>/<name>-result.md
for i in $(seq 240); do tail -n 3 "$f" 2>/dev/null | grep -q "^Status: " && break; sleep 15; done; tail -n 1 "$f"
```

If the wait gives up, or the work takes much longer than it should, read the pane. An agent waiting on a prompt or a question is the user's to answer, so tell them. An agent that exited without a result did not finish.

Read the result file before acting on it. `Status: done` is a claim: check that the commit exists, that `git diff --stat <base>...<topic>/<name>` stays in scope, and that the checks were run and shown. Run them yourself when the evidence is thin.

To send a follow-up to the same agent, check that the agent is still the pane's foreground program, then read the pane: send only when it is waiting for input with an empty input box, not mid-turn, on a prompt, or holding text the user typed.

```bash
rex block call -s "$REX_SESSION" -b <block> process | jq -r '.foreground.argv0'   # claude, agy or pi
rex capture -s "$REX_SESSION" -b <block> --trim | tail -n 15
rex send -s "$REX_SESSION" -b <block> 'Read <new task file> and do what it says.'
rex send-key -s "$REX_SESSION" -b <block> enter
```

Anything else in the foreground, such as a shell, means the agent has exited. Never send to your own pane, `$REX_BLOCK`.

## Another machine

The same steps run on another Rex host, such as a remote dev box, so work can continue while this machine is closed. Follow that machine's instructions for where repos and worktrees live. `<repo>` is the host's main checkout of the repository, and the run folder is in its `context/`.

- Give every Rex command `-S <host>`. That host has its own sessions: create one for the run, with the first agent as its first tab, and use its ID in place of `$REX_SESSION`:

  ```bash
  rex -S <host> session new <topic> -c <worktree> --window <name> --keep-open --json -- <command>
  ```

  Keep `.session_id`, and the first tab's `.initial_windows[0].window_id` and `.initial_windows[0].block_ids[0]`. Later agents in the run are `rex -S <host> window new -s <session id> ...` tabs in that session. The user can open the session from the Rex app's remote host.
- Run git and file commands there over `ssh <host>`.
- Have the task file tell the agent to push its branch when it is done. Fetch the branch here to review or merge it.
- Run the wait loop with `ssh <host> '...'`, and read the result with `ssh <host> cat <result>`.

## Phases

When the spec has a `## Phases` section (see `handoff`), run it wave by wave:

1. Create an integration worktree on `<topic>/run` from the current HEAD, and add it to `agents.txt` as `run <host or local> - - - <path>`. Merge there, never in the main checkout.
2. Start one worker per phase in the wave, each on `<topic>/<phase>` from `<topic>/run`, with the phase block quoted in its task file.
3. When every result is in, check each one against its Gate, then merge it with `git -C <integration worktree> merge --no-ff <topic>/<phase>`. Run the gate commands that span phases after the wave merges.
4. A failed gate gets a new task file to the same agent that quotes what failed. A second failure is a stop.
5. Start the next wave from the updated `<topic>/run`.

## Finish

For each line in `agents.txt`, on its host (`-S <host>` and `ssh <host>` for another machine):

1. Close what the run opened: a tab with `rex window close -s <session> <window id>`, a split with `rex block close -s <session> <block id>`, and a session the run created on another host with `rex -S <host> session kill <session id>`.
2. Remove its worktree, if it has one, with `git -C <repo> worktree remove <path>` once `git -C <path> status --porcelain` is empty. Never use `--force`. Remove the integration worktree last.
3. Delete merged branches. Phase branches are merged into `<topic>/run`, not your branch, so list them with `git -C <repo> branch --merged <topic>/run --list '<topic>/*'` and delete each with `git -C <repo> branch -D`, keeping `<topic>/run`. Ask before deleting any branch not in that list.

Then tell the user what each agent did, the checks and their results, where the result files are, and what is still open. Point to `review` for the result.

## Stops

Tell the user and wait when an agent is waiting on a prompt or a question, reports `blocked`, exits without a result, needs a destructive action, or fails its checks twice, or when a merge conflict is not one you can resolve with confidence.
