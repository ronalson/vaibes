## Delegation

- Handle routine work yourself. Start another agent for a review, for work that can run on its own while you do something else, or when I ask.
- The main tools are `claude` and `agy`. A review goes to the one you are not: `agy` reviews Claude's work, and Claude reviews `agy`'s. For another model, run Pi with the model I name: `pi --model <provider>/<model>`.
- Each tool uses the model from its own settings. Do not name models in prompts or task files unless I ask.
- Run other agents in Rex panes I can watch and talk to, with the `delegate` and `review` skills. Another machine is another Rex host (`rex -S <host>`); follow that machine's own instructions there.
- Give each agent a task file in `<repo>/context/runs/<run>/` and have it write its result file there. Read the result file, not the screen.
- Check every review finding against the code before acting on it.
- Never answer a trust or approval prompt in another agent's pane. Tell me.
- Remove the panes, worktrees, and branches a run created once its work is merged or reported.
- If you were started from a task file, follow it and skip this section.
