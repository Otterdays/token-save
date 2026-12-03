# Contributing

## Before you open a PR

Use `python3` where `python` isn't installed.

```bash
python -m unittest discover -s tests -v
```

```bash
python skills/token-save/scripts/lint.py --root . AGENTS.md CLAUDE.md --strict
```

```bash
claude plugin validate .
```

## Rules for changes

- **SKILL.md is re-sent on every turn while the skill is active.** Keep the procedure in it and put explanations in `references/`. Don't let it grow past about 100 lines.
- **Every line of the template ends up in every user's context on every turn.** Before adding one, show that it saves more than it costs.
- **Scripts stay stdlib-only, read-only, and compatible with Python 3.9.** Never read `.env*` or other secret files.
- **Each change to scanner or linter behavior gets a test** in `tests/test_scripts.py`.
- **Record decisions** in `docs/DESIGN.md` and user-visible changes in `CHANGELOG.md`.

## Manual end-to-end check

Run this after changing `SKILL.md` or the templates.

1. Make a throwaway repo with a package manifest, a CI workflow, an existing `CLAUDE.md` that contains a stale path and some filler, a `.cursorrules` file, a `dist/` directory, and a `.env` file.
2. Load this checkout as a plugin and run the skill: `claude --plugin-dir /path/to/token-save`, then `/token-save:token-save`.
3. Confirm that:
   - every command written down was actually run, including the single-test command
   - `.env` was never read
   - the stale path was dropped
   - `CLAUDE.md` is `@AGENTS.md` followed only by Claude-specific lines
   - the result has no directory tree and repeats nothing from the README
   - any nested `AGENTS.md` has a sibling `CLAUDE.md` containing `@AGENTS.md`
   - lint passes
   - the report includes the before → after token count
