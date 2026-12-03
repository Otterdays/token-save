# Goal mode: verifiable goals for long agent runs

An agent left to run for a long time spends tokens wisely only when it can tell, without a human, whether its last change helped. Without that, it loops, drifts, or claims success. Goal mode writes `.agents/goal.md` so that any loop (a Claude Code `/goal`, a script that re-prompts, or a person typing "continue") has the same target and the same stop rules.

Claude Code's `/goal` (v2.1.139+) has a separate model judge the condition after each turn, from the transcript alone. That judge can't run commands. So word the condition as something the transcript shows, for example "the output of `<full verifier>` in this conversation shows exit code 0", and have the agent run the verifier where its output is visible.

## A good verifier

- **Runnable by the agent:** a single command, no human in the loop.
- **Decisive:** prints pass/fail or a number. Exit code 0 means pass.
- **Fast:** under a few minutes, so the agent gets many tries. If it is slow, make a quick subset check for each change and keep the full check for milestones.
- **Aligned:** improving the score really improves what the user wants. A misaligned verifier is the most expensive mistake in this mode, because the agent will pour tokens into whatever the score rewards (the video describes an agent spending heavily on making a sky look right because screenshots were the judge).
- **Hard to game:** keep held-out cases the agent doesn't see, and never let it edit the verifier or its fixtures.

## Verifier patterns, cheapest first

1. **Existing tests and CI:** "all of `X` passes and nothing that passed before fails".
2. **Differential testing:** run the new code and a reference implementation on the same inputs and compare outputs exactly. This is how a port gets checked (the video's TypeScript-in-Rust project compared its output with the official compiler on real projects, including projects with errors planted on purpose).
3. **Golden files or snapshots:** fixed inputs and approved outputs.
4. **Benchmarks:** "N times faster than baseline, measured by `cmd`", with correctness checks still passing.
5. **Property or fuzz tests:** invariants that must always hold.
6. **Model-as-judge (last resort):** screenshots or outputs graded by other model calls against a reference. Fix the rubric and the reference set ahead of time, and budget for it, since every judging round costs tokens too.

## Stop conditions (always set them)

- **Target met:** stop and report.
- **No progress:** after N iterations (default 5) with no improvement in the metric, stop and write a blocker.
- **Regression:** if a change makes the metric worse or breaks a check that used to pass, revert it.
- **Budget:** a cap on iterations, wall-clock time, or spend, if the user gives one.

## Protocol for each iteration (goes in the goal file)

1. Make one focused change.
2. Run the quick verifier, then append a line to `.agents/goal-log.md`: `iteration · change · metric · kept/reverted`.
3. Run the full verifier at milestones and before you report the goal as met.
4. When something keeps slowing iterations down (queues, slow builds, missing tools), log it in `.agents/blockers.md`. Fixing that is often worth more than the next change.
