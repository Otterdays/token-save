# Changelog

## 0.2.0

Reworked around published evidence that generated instruction files raise cost without raising success (arXiv 2602.11988), and around current Claude Code loading rules.

- Fixed: nested `AGENTS.md` files the skill proposed never loaded in Claude Code, because the root `CLAUDE.md` it creates turns off native reads. Each nested file now gets a sibling `CLAUDE.md` containing `@AGENTS.md`.
- `lint.py`: new warnings for a `CLAUDE.md` that doesn't import `AGENTS.md`, nested `AGENTS.md` files Claude Code can't reach, and directory trees. New `info` notes for generic advice and all-caps emphasis.
- Template: fixed lines cut from seven to four. Map moved last, Blockers folded into a work rule, `.env*` moved to Skip, large files get their own "read by line range" line.
- Init: per-line deletion test, 1,500 tokens is now a ceiling rather than a target, and two optional follow-ups (a `permissions.deny` rule for secrets, and measuring the file's effect).
- New `references/measure.md`: an A/B recipe using `claude -p --output-format json`.
- Goal mode: notes on wording a condition for Claude Code's `/goal`, whose judge can't run commands.
- Shorter skill description, since it loads into every session.

## 0.1.0

- `/token-save` with init, audit, and goal modes.
- `scan.py`: read-only repo scan that covers commands, CI checks, layout, skip lists, large source files, and existing instruction files.
- `lint.py`: instruction-file linter that checks the token budget, secrets, stale paths and imports, volatile wording, placeholders, duplicates, and filler.
- Templates for `AGENTS.md`, `GOAL.md`, and `.agents/blockers.md`.
- Plugin and marketplace manifests, install scripts, and CI.
