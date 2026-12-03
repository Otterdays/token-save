# token-save

Claude Code skill that writes lean, verified AGENTS.md files. Product docs: `README.md`; design rationale: `docs/DESIGN.md`.

## Done = verified

Before saying done, run these and report what passed and what you couldn't run.

- Fast, after each change: `python -m unittest discover -s tests` (~1s)
- Full, once before finishing: the fast check, then `python skills/token-save/scripts/lint.py --root . AGENTS.md CLAUDE.md --strict`, then `claude plugin validate .`
- One test: `python -m unittest tests.test_scripts.LintTests.test_secret_is_error`
- CI: `.github/workflows/ci.yml` runs on Linux, Windows, and macOS with Python 3.9 and 3.13. A change isn't done if CI would fail.

## Map

- `skills/token-save/SKILL.md`: the procedure. It stays in context once invoked, and its `description` is in every session's context even when unused, so keep both short and put explanations in `references/`.
- `skills/token-save/templates/`: copied into users' repos. Every line costs users tokens on every turn.
- `skills/token-save/scripts/`: `scan.py` and `lint.py`. Stdlib only, Python 3.9+, read-only.
- `.claude-plugin/`: plugin and marketplace manifests. The entry name must match the `name` in `plugin.json`.

## Work rules

- Run the narrowest check that proves a change; run the full check once, at the end.
- After 2 failed attempts at the same error, stop, describe the blocker, and log it.
- Each change to scanner or linter behavior gets a test in `tests/test_scripts.py`.
- Record decisions in `docs/DESIGN.md` and user-visible changes in `CHANGELOG.md`.

## Gotchas

- Windows has `python`, not always `python3`; some Linux installs have only `python3`. Docs and scripts must work with either, and so do the commands above.
- The scripts must never read `.env*`. A test enforces this for `scan.py`.
- The template is meant to fail lint (it has placeholders). Don't "fix" that; `test_template_is_flagged_until_filled` depends on it.

## Blockers

Log anything that costs real time (a slow or flaky check, a missing tool, an unclear spec) as one line in `.agents/blockers.md`.
