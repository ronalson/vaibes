# Review a run

Review hands a branch diff to a read-only reviewer from another model family, checks each finding against the code and every Validation and Gate item for evidence, and writes a report with a merge or fix verdict. It never edits code or branches.

Writes: `review-report.md` and the reviewer's findings in the run folder, and possibly a detached review worktree, which it removes. No branch or commit changes.

## Sub-features

- `review-verdict` writes `review-report.md` with every finding marked confirmed or rejected, every Validation and Gate item marked covered or missing, and a `merge` or `fix` verdict.
- `review-readonly` leaves every branch at the commit it had before the review.
- `review-rex` runs `review-verdict` from a Rex pane outside herdr, with the `agy` reviewer run headless from that pane.

## How to get to it (user POV)

- Run `/review <base>..<head>` in a session in the target repo, inside a herdr pane or a Rex pane, after `delegate`.

## Driving it with vaibes-verify.sh

Preconditions:

- The `delegate-herdr` journey passed in this run, so `clear/run` and its run folder exist. Without it, report the journey as unreachable: "no run branch".
- `doctor` prints `info herdr: inside herdr, server running`, and `agent-role` and `agy` are on `PATH`, with `~/.gemini/config/agents/vaibes-reviewer.md` installed.
- This journey starts an `agy` reviewer session. Confirm with the user before running it unless they already asked for this journey.

- **Before.** Run `$H state "$RUN_DIR" before-review` and keep its `## branches` section.
- **Review.** Run `$H agent "$RUN_DIR" review review "Range: main..clear/run. Spec: context/specs/clear-command.md. Run folder: the one delegate created under context/runs/."` in the background, and wait for it to exit. Exit `0`, `.denials.json` is `[]`, and `.result.md` states the verdict.
- **After.** Run `$H state "$RUN_DIR" after-review`. `## branches` matches `before-review` exactly, and `## git worktree list` shows only the run checkout.
- **Proof.** In `NN-after-review.context/runs/<date>-clear/`, `review-report.md` and `reviewer-findings.md` exist. The report names the reviewer's tool and model, marks each finding confirmed or rejected with a reason, marks each Validation and Gate item covered or missing, and ends with `merge` or `fix`.

`review-rex` runs the same steps from a Rex pane outside herdr, with these preconditions instead of the first two:

- The `delegate-rex` journey passed in this run. Without it, report the journey as unreachable: "no run branch".
- `doctor` prints `info rex: inside rex, server reachable` and `info herdr: not available here`, and `agent-role` and `agy` are on `PATH`, with `~/.gemini/config/agents/vaibes-reviewer.md` installed.

Its extra check: in the run folder, `agents.txt` lists `reviewer` with runtime `headless`, and `reviewer-findings.md` quotes this run's findings, not an older run's. No reviewer pane is left in the `agents` tab; if the review created that tab, it is closed too.

## Gotchas

- The verdict can be `fix` on a correct run if the reviewer finds a real gap. The journey proves the review ran and reported, not that the code is perfect.
- `agy` shows a folder-trust screen in an interactive pane, but not in print mode, so the headless reviewer does not stop on it. An `agy` sign-in that has expired stops the reviewer; that is reported as a stop and fails the journey.
- `state` copies only `context/`. The review worktree, if any, must already be gone; check `## git worktree list`.
