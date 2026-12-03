---
name: token-save
description: Create, refresh, or audit a minimal, verified AGENTS.md (with CLAUDE.md wiring) so agents stop wasting tokens, or write a verifiable goal file for a long agent loop. Use for /token-save and for requests to create, shrink, or audit AGENTS.md or CLAUDE.md.
argument-hint: "[init | audit | goal <objective>]"
allowed-tools: Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/*) Bash(python ${CLAUDE_SKILL_DIR}/scripts/*)
---

# /token-save

Mode from `$ARGUMENTS`: empty or `init` or `update` → **Init**. `audit` → **Audit**. `goal <objective>` → **Goal**.

Scripts are stdlib Python. Try `python3`, then `python`. Quote the path if it has spaces. No Python: do the same steps by hand (list manifests, CI files, top-level dirs) and say the scripts were skipped.

- Scan: `python3 ${CLAUDE_SKILL_DIR}/scripts/scan.py .`
- Lint: `python3 ${CLAUDE_SKILL_DIR}/scripts/lint.py --root . AGENTS.md CLAUDE.md`

Ground rules for every mode:
- Write only facts you verified in this repo. No invented commands, paths, or conventions.
- Shorter wins. Measured across agents, instruction files raise cost by about 20% and generated overviews don't raise success, so a line has to earn its place and a five-line file is a fine result.
- Never open `.env*` or other secret files. Never copy secrets into any file.
- Don't commit, push, or delete files. Show what changed and let the user commit.

## Init

1. Run Scan. Read [references/principles.md](references/principles.md) once.
2. Read existing instruction files the scan lists (AGENTS.md, CLAUDE.md, Cursor/Copilot/Gemini rules). Keep every true fact an agent would otherwise get wrong. Drop what the README, the docs, or one command already tells it.
3. Pick the check commands. Prefer what CI runs. Run every command you'll write down once, including the single-test form, with a time limit of about 3 minutes, and note how long each took. A command that fails or finds no tests gets fixed or left out. Ask before running anything that installs packages, needs network or credentials, or takes longer. Mark commands you could not run `(unverified)`.
4. Ask the user at most one batched question, only for what the repo can't tell you (what "done" means beyond the checks, areas agents must not touch, hardware limits, traps that have cost them time). If they skip it, leave that part out. No TODO placeholders.
5. Fill [templates/AGENTS.md](templates/AGENTS.md). Delete any section with nothing real in it; most repos end up with no Map. Then test each remaining line: without it, would an agent make a mistake or spend several calls? If not, cut it. Ceiling: 1,500 tokens and 200 lines; most repos need well under half.
6. If `AGENTS.md` already exists, merge into it instead of replacing it. Before writing, list any human-written line you are removing and why.
7. Wire up Claude Code. It reads `AGENTS.md` natively only from v2.1.277 and only while no `CLAUDE.md` exists, so the import is the setup that works everywhere:
   - No `CLAUDE.md`: create one containing just `@AGENTS.md`.
   - `CLAUDE.md` exists without the import: add `@AGENTS.md` as its first line, move shared content into `AGENTS.md`, keep only Claude-specific lines in `CLAUDE.md`.
   - Other tools' files (`.cursorrules`, `.github/copilot-instructions.md`, `GEMINI.md`): ask before trimming them to a pointer to `AGENTS.md`.
8. Monorepo or area-specific rules: keep the root file short and propose a nested `AGENTS.md` per package. Give each one a sibling `CLAUDE.md` containing `@AGENTS.md`; without it Claude Code never loads the nested file once a root `CLAUDE.md` exists.
9. Create `.agents/blockers.md` from [templates/blockers.md](templates/blockers.md) if missing.
10. Run Lint. Fix every error and every warning you can, then lint again.
11. Report in under 10 lines: files written, token estimate before → after, which commands were verified (with time) and which were not, and what you left out on purpose. If the per-turn token count went up, say so. Then offer two optional follow-ups, each needing a yes: enforcing the secret-file rule with a `permissions.deny` entry, and measuring the file's effect ([references/measure.md](references/measure.md)).

## Audit

1. Run Lint on every instruction file the scan finds, then read [references/principles.md](references/principles.md).
2. Rank problems by risk of sending agents the wrong way, then by tokens wasted per turn: wrong commands, stale paths, secrets, files Claude Code never loads, directory trees and overviews, duplication across files and with the README, generic advice.
3. Spot-check up to three documented commands and paths against the repo.
4. Show a trimmed draft with the before → after token estimate. Apply it only after the user says yes.
5. Claude Code v2.1.283+ users can also run `/doctor prompt-audit` for a wider check of rules, skills, and subagents.

## Goal

For long-running or autonomous work: an agent only makes steady progress against a check it can run itself.

1. Read [references/goal.md](references/goal.md).
2. Agree on a verifier with the user: a command that prints pass/fail or a number. Don't write the goal file without one; help design it instead.
3. Run the verifier once to record the baseline. Fill [templates/GOAL.md](templates/GOAL.md) as `.agents/goal.md`, with stop conditions.
4. Add one line under the Done section of `AGENTS.md` pointing to `.agents/goal.md`, then run Lint.
