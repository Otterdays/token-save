# Design notes

These notes are for people changing this skill. They record why it works the way it does, so later edits don't undo decisions that were made on purpose.

## The core claim

Token waste in agent sessions comes from three places: (a) context that is re-sent on every turn without earning its place, (b) tool calls spent rediscovering facts about the repo, and (c) wasted iterations from an agent that can't tell whether it is done or heading the wrong way. A good `AGENTS.md` trades a small, fixed cost on every turn for big reductions in (b) and (c). Most of the savings come from (c).

## Mapping from the source video

The source is Theo's "How To Give Claude Unlimited Usage" (youtube.com/watch?v=NBCM_ZoWZo8). Below is a summary in our own words. The transcript is not stored in this repo.

| Idea in the video | Where it lives here |
|---|---|
| Models are trained against verifiable rewards, so frame tasks as pass/fail checks the agent can run itself | `Done = verified` section; Init step 3 runs every command; goal mode requires a verifier |
| Verifier patterns: diffing against a reference implementation, speed targets, screenshots judged by other models | `references/goal.md`, verifier patterns ordered by cost |
| A misaligned verifier sends spend in the wrong direction | `references/goal.md`, the "Aligned" and "Hard to game" criteria |
| Agents are bottlenecked by their environment (build queues, compute); give them what they need | `Environment` section: real limits, caches, snapshots |
| Ask agents what is blocking them, fix it, repeat | `.agents/blockers.md` plus a work rule that tells agents to log blockers |
| Long loops need a goal and a way to resume | `.agents/goal.md` with stop conditions and an iteration log |

What we left out on purpose: the video's advice to buy many subscriptions and run loops for days. The skill points the other way. Stop conditions and the two-failures rule exist to end unproductive loops early.

## Decisions

- **Root-level plugin.** `.claude-plugin/` and `skills/` sit at the repo root, so the same folder works as a plugin, a marketplace, and a source to copy for a personal skill. A personal or project install gives `/token-save`; a plugin install gives `/token-save:token-save`, because Claude Code always prefixes plugin skills.
- **Python stdlib only.** Python is almost always present and needs no install step. Every procedure in `SKILL.md` has a manual fallback.
- **The scan output is compact text.** It lands in the agent's context, so it's capped and summarized. Pass `--json` for tooling and tests.
- **Large source files are never on the skip list.** They are listed separately with a note to read them by line range. An earlier version put `click/core.py` on the skip list, which would have hidden real code.
- **CI release, publish, and deploy steps are filtered out** of the candidate checks, so the skill never suggests a command with side effects as a check.
- **`CLAUDE.md` imports `AGENTS.md` instead of duplicating or symlinking it.** The import works on every Claude Code version, never loads the file twice, and avoids Windows symlink problems.
- **The work rules are short.** The template keeps four rules that target the loops that waste the most. Generic advice the model already follows costs tokens on every turn and was removed after testing.
- **No HTML comments in the template.** Guidance lives in `references/`, so nothing extra ends up in the generated file.

## Known limits

- The token estimate is characters divided by 4. Real tokenizers vary by roughly ±20%, so treat it as a budget figure, not a measurement.
- The scanner recognizes common ecosystems. An unusual build system yields "No checks found", and the skill then asks the user.
- The linter's stale-path check only looks at backticked tokens that look like paths. A path written in plain prose isn't checked.
- `scan.py` only reads the root `package.json` and `pyproject.toml`. Monorepo packages are detected but not scanned one by one; the skill suggests nested `AGENTS.md` files for them.
- End-to-end runs of the skill are done by hand (see CONTRIBUTING). The unit tests cover only the scripts.
