# Measuring whether the file helps

Published results say instruction files often cost more than they save, so check yours instead of assuming. This spends real tokens: agree on a budget with the user first.

## Method

1. Pick 3 to 5 tasks this repo has already solved: commits or closed issues whose fix came with a test. Use the issue text as the prompt and that test as the pass check.
2. For each task, make two throwaway worktrees at the commit before the fix: `git worktree add <dir> <commit>^`. In one, copy in the current instruction files. In the other, delete `AGENTS.md`, `CLAUDE.md`, and any nested copies.
3. Run the same headless command in each worktree: `claude -p "<issue text>" --output-format json`, with whatever permission flags the task needs. From the JSON, record `total_cost_usd` and `num_turns`. Then run the task's test and record pass or fail.
4. Repeat each side at least 3 times. Single runs vary a lot.
5. Remove the worktrees: `git worktree remove <dir>`.

## Reading the result

- Compare pass rate first, then cost, then turns.
- A cost difference under about 10% on this few runs is noise.
- Same pass rate and higher cost with the file: trim it and measure again. Look at which lines the agent acted on in the transcripts; those are the ones costing steps.
- Lower pass rate with the file: a line is sending agents the wrong way. Find it before anything else.
