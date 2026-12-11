---
name: review
description: Get a second opinion from the other main tool (agy when you are Claude, Claude when you are agy) running in a Rex split the user can talk to, then confirm or reject each finding against the code and give a merge or fix verdict. Use after delegate, or when the user asks to review a branch, a pull request, or a repository.
---

# Review

The reviewer is the main tool you are not, so the work is judged by another model family: `agy` reviews Claude's work, and Claude reviews `agy`'s. Use Pi with a named model only when the user asks for it. Its findings are a second opinion. You decide what holds, and you never edit code in this skill.

## Steps

The reviewer opens in a split of your Rex pane. When `$REX_SESSION` and `$REX_BLOCK` are not set, tell the user instead of starting it.

1. **Run folder.** Use the one from `delegate`, or create `<repo>/context/runs/<date>-<topic>/`.
2. **What to review.** For a branch, write the diff and its commits:

   ```bash
   git -C <repo> diff <base>...<head> > <run folder>/review.diff
   git -C <repo> log --oneline <base>..<head> > <run folder>/review-commits.txt
   ```

   The reviewer reads code in a clean checkout at `<head>`: a worktree that has it checked out with an empty `git status --porcelain`, otherwise a new one from `git -C <repo> worktree add --detach <worktree folder>/<topic>-review <head>`. Uncommitted edits would make the files disagree with the diff. For a whole repository, skip the diff and name the areas to cover.
3. **Task file.** Write `<run folder>/review-task.md`:

   ```markdown
   # Task: review <base>..<head>

   ## Goal
   Find defects in this change: <one line on what it does>. Look for bugs, security problems, broken edge cases, and gaps against the spec. Do not edit code.

   ## Context
   - Checkout: `<review checkout>`
   - Diff: `<run folder>/review.diff`; commits: `<run folder>/review-commits.txt`
   - Spec: `<spec path>`, its Goal, Approach, and Validation. Write `none` when there is no spec.
   - Read closely: <risky areas, callers of changed interfaces>

   ## Result
   Write `<run folder>/review.md`. List findings most severe first, each marked high, medium, or low, cited as `path:line`, saying what fails and when. Keep suspicions you could not confirm in their own list. Write `No findings.` when there are none, and say what you checked. Write the last line, `Status: done`, only when everything else is in the file.
   ```

   Leave out the implementer's result files. The reviewer should form its own view.
4. **Start the reviewer** in a split next to your pane, from the review checkout:

   ```bash
   rex split -s "$REX_SESSION" -b "$REX_BLOCK" --split=right -c <review checkout> --keep-open --focus=false --json -- \
     agy --mode auto --add-dir <repo>/context -i "Read <run folder>/review-task.md and do what it says."
   ```

   For a Claude or Pi reviewer, use its command from the `delegate` skill's Tools table. For a pull request or repository you don't trust, leave out `auto`. Keep `.block_ids[0]`. After about 10 seconds, read the pane with `rex capture -s "$REX_SESSION" -b <block> --trim | tail -n 40`. If it shows a trust or approval prompt, tell the user and wait.
5. **Wait** in the background for the status line, as in `delegate`'s Wait and read, with `f=<run folder>/review.md`. If the wait gives up, read the pane.

6. **Check every finding** against the code at `<head>`. Open each cited `path:line`, then mark the finding confirmed (real and reachable) or rejected (misread, unreachable, out of scope, or already handled), with a one-line reason. Keep the reviewer's severity unless the code shows otherwise, and say when you change it. Ignore its suggested fixes.
7. **Check the spec's Validation**, when there is one. Every item and phase Gate needs evidence in the run folder: command output, the fail-first check failing before and passing after, journey artifacts. Rerun anything missing or doubtful yourself. A rerun that fails is a finding.
8. **Report** in `<run folder>/review-report.md`: the verdict, a table of every finding (number, severity, location, finding, confirmed or rejected, reason), and each Validation item as covered or missing. Add your own findings with `self` after the number.

The verdict is **merge** when there are no confirmed high or medium findings and no missing evidence. Otherwise it is **fix**, with the list of what to fix. Fixes go through `delegate` or the main agent, not this skill.

Show the user the verdict, the confirmed findings, and any missing evidence. The report in the run folder is not shown to them.

## After the review

Leave the reviewer's pane open while the user may want to discuss its findings. For a second round after fixes, write `review-task-2.md` asking for `review-2.md`, and send it as `delegate` describes for follow-ups. Close the pane with `rex block close -s "$REX_SESSION" <block>` once the review is settled, and remove the review checkout if you created it, without `--force`. Branches stay as they are; the user decides what lands.

## Stops

Tell the user and wait when the reviewer waits on a prompt or exits without writing `review.md`, or when a finding needs a decision only the user can make, such as whether a behavior change is intended.
