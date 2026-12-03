# {{project_name}}

{{one line: what this is. Link README for the rest.}}

## Done = verified

Before saying done, run these and report what passed and what you couldn't run.

- Fast, after each change: `{{fast_check}}` (~{{seconds}}s)
- Full, once before finishing: `{{full_check}}` (~{{minutes}}m)
- One test: `{{single_test_command}}`
- CI: `{{ci_file}}`. A change isn't done if CI would fail.

## Work rules

- Run the narrowest check that proves a change; run the full check once, at the end.
- After 2 failed attempts at the same error, stop, describe the blocker, and log it in `.agents/blockers.md`.

## Skip

Generated, vendored, or secret. Don't open these:
- `{{dir_or_file}}`
- `.env*`

Large; read by line range: `{{large_source_file}}`

## Environment

- {{real limit, e.g. "Run one build at a time: a build uses ~6 GB RAM."}}
- {{reusable cache or snapshot, e.g. "Reuse `target/` between runs; don't run `cargo clean`."}}

## Conventions

- {{only conventions that differ from the language or framework default}}

## Gotchas

- {{trap}} → {{what to do instead}}

## Map

- `{{dir}}/`: {{purpose, only where the name hides it}}
