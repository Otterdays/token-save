# Design notes

These notes are for people changing this skill. They record why it works the way it does, so later edits don't undo decisions that were made on purpose.

## The core claim

Token waste in agent sessions comes from three places: (a) context that is re-sent on every turn without earning its place, (b) tool calls spent rediscovering facts about the repo, and (c) wasted iterations from an agent that can't tell whether it is done or heading the wrong way. A good `AGENTS.md` trades a small, fixed cost on every turn for big reductions in (b) and (c). Most of the savings come from (c).

This claim is not proven, and the best evidence cuts against the naive version of it. See the next section.

## What the evidence changed (0.2.0)

Gloaguen et al., "Evaluating AGENTS.md" (arXiv 2602.11988), found that generated context files don't raise task success, raise cost by about 20%, and that overviews don't shorten the path to the relevant files. Agents do follow the files, so every line turns into behavior. Developer-written files did somewhat better than generated ones, and generated files only helped once a repo's other docs were removed. The Claude Code docs agree on direction: `/doctor` trims directory layouts, dependency lists, and architecture overviews, and keeps pitfalls and conventions that differ from defaults.

So (a) is cheaper than this document first assumed (prompt caching bills a stable file at about a tenth of the input price) and the real risk is a fourth source of waste: (d) steps an agent takes only because a line told it to. Changes made for that reason:

- The budget became a ceiling instead of a target, and Init got a per-line deletion test.
- Map moved to the end of the template and is deleted by default. The linter warns on directory trees.
- The template's fixed lines went from seven to four. The removed ones (pipe output through `tail`, ask one batched question, a separate Blockers section) were generic advice or duplicates. The two remaining work rules are the ones aimed at a measured cost: agents with a context file run more tests, so "narrowest check" points that at the cheap one.
- The README states the study's result and the skill's unproven status, and `references/measure.md` gives an A/B recipe. Its `claude -p --output-format json` fields (`total_cost_usd`, `num_turns`) were checked against Claude Code 2.1.322.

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
- **No HTML comments in the template.** Guidance lives in `references/`, so nothing extra ends up in the generated file. Claude Code strips block comments from `CLAUDE.md` before loading it, but other tools don't.
- **Every `AGENTS.md` gets a sibling `CLAUDE.md` import, nested ones included.** Under Claude Code's default setting, any `CLAUDE.md` on the path turns off native `AGENTS.md` reads for the whole tree. 0.1.0 created the root import and then recommended nested `AGENTS.md` files that Claude Code would never have loaded. The linter now reports both this and a `CLAUDE.md` that lacks the import. Directories named `templates`, `fixtures`, `examples`, `tests`, and similar are exempt.
- **The skill description is short.** It sits in the context of every session where the skill is installed, used or not. Setting `disable-model-invocation: true` would remove it completely, at the price of the skill no longer triggering on "shrink my CLAUDE.md". We kept triggering.
- **No `` !`command` `` injection for the scan.** It would save a tool call, but a failed command aborts the whole skill, and `python3` is missing on some Windows machines.
- **Generic advice and all-caps emphasis are `info`, not `warn`.** The patterns are fuzzy, and `--strict` in someone's CI shouldn't fail on them.
- **Enforcement is offered, not applied.** `permissions.deny` in `.claude/settings.json` blocks secret-file reads for no context cost, but it edits a settings file, so Init only offers it.

## Known limits

- The token estimate is characters divided by 4. Real tokenizers vary by roughly ±20%, so treat it as a budget figure, not a measurement.
- The scanner recognizes common ecosystems. An unusual build system yields "No checks found", and the skill then asks the user.
- The linter's stale-path check only looks at backticked tokens that look like paths. A path written in plain prose isn't checked.
- `scan.py` only reads the root `package.json` and `pyproject.toml`. Monorepo packages are detected but not scanned one by one; the skill suggests nested `AGENTS.md` files for them.
- End-to-end runs of the skill are done by hand (see CONTRIBUTING). The unit tests cover only the scripts.
- Nobody has measured this skill's output against a no-file baseline on a benchmark. The measurement recipe exists so users can do it per repo.
- The cited study is Python-only with four agent and model pairings. Its numbers may not carry over to other languages or newer models.
- The wiring check assumes Claude Code's default `claude-md-or-agents-md` setting. A user who set `claude-md-and-agents-md` gets a warning they can ignore.
