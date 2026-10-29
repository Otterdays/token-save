# {{project_name}}

{{one or two lines: what this is and who uses it. Link README for the rest.}}

## Done = verified

Before saying done, run these and report what passed and what you couldn't run.

- Fast, after each change: `{{fast_check}}` (~{{seconds}}s)
- Full, once before finishing: `{{full_check}}` (~{{minutes}}m)
- One test: `{{single_test_command}}`
- CI: `{{ci_file}}`. A change isn't done if CI would fail.

## Map

- `{{dir}}/`: {{purpose, only if the name doesn't say it}}

## Skip

Generated, vendored, or huge. Don't open these:
- `{{dir_or_file}}`

## Work rules

- Run the narrowest check that proves a change; run the full check once, at the end.
- Read large files by line range. Pipe noisy output through `tail -n 40`.
- After 2 failed attempts at the same error, stop, describe the blocker, and log it.
- When a decision is the user's, ask one batched question. Otherwise take the conventional default and say so.

## Environment

- {{real limit, e.g. "Run one build at a time: a build uses ~6 GB RAM."}}
- {{reusable cache or snapshot, e.g. "Reuse `target/` between runs; don't run `cargo clean`."}}
- Never open, print, or commit `.env*` or other secret files.

## Conventions

- {{only conventions that differ from the language or framework default}}

## Gotchas

- {{trap}} → {{what to do instead}}

## Blockers

Log anything that costs real time (a slow or flaky check, a missing tool, an unclear spec) as one line in `.agents/blockers.md`.
