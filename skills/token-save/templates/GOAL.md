# Goal: {{short name}}

## Objective
{{One or two sentences on the outcome the user wants, in their words.}}

## Verifier
- Quick, after each change: `{{quick_verifier}}` (~{{seconds}}s)
- Full, at milestones: `{{full_verifier}}` (~{{minutes}}m)
- Pass means: {{exit code 0 / metric >= target}}
- Don't edit the verifier, its fixtures, or held-out cases.

## Baseline → target
- Baseline: {{metric value}}, measured with `{{command}}`
- Target: {{metric value}}

## Constraints
- Every check that passes now must keep passing: `{{existing_checks}}`
- {{off-limits areas, dependencies, or APIs}}

## Stop when
- The target is met on the full verifier: report.
- {{5}} iterations in a row bring no improvement: stop and log a blocker.
- A change regresses the metric or breaks a check: revert it.
- {{budget, if given: iterations, hours, or spend}}

## Each iteration
1. Make one focused change.
2. Run the quick verifier, then append to `.agents/goal-log.md`: `n · change · metric · kept/reverted`.
3. Log anything that keeps slowing iterations down to `.agents/blockers.md`.
