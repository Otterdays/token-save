# Principles for a token-cheap, well-aimed AGENTS.md

## What the evidence says

The largest controlled study so far (Gloaguen et al., "Evaluating AGENTS.md", arXiv 2602.11988: Claude Code, Codex, and Qwen Code on 438 Python tasks) found:

- **Generated files didn't raise success and cost about 20% more.** Agents took 2 to 4 extra steps per task and spent more reasoning tokens.
- **Files written by the repo's developers beat generated ones**, with a small gain that was not statistically significant.
- **Overviews don't work.** Almost every generated file had a codebase overview, and agents reached the relevant files no sooner.
- **Agents obey.** A tool named in the file got used about 1.6 times per task, against almost never otherwise. So every line changes behavior and costs steps, including lines that weren't needed.
- **Redundancy is the problem.** With the repo's other docs deleted, generated files did help (+2.7%). A file that repeats the README adds cost and nothing else.

What this means here: the file's own tokens are the small cost. Prompt caching bills a stable file at about a tenth of the input price after the first turn. The big cost is the extra work each line causes. Write only what the repo can't tell an agent, prefer facts the user supplies over facts you inferred, and treat "no file needed beyond the check commands" as a valid outcome.

## The test for every line

Without this line, would an agent make a mistake, or spend several tool calls finding the fact? If not, cut it. A line that restates the README, a default of the language, or something a directory listing shows fails the test.

## What goes in (in this order)

1. **Done = verified.** The exact commands that prove a change works: one fast check per change, one full check before finishing, and how to run a single test. Take them from CI where you can, and run them once before you write them down. A command with non-default flags, an odd runner, or a single-test form is exactly what an agent guesses wrong. *(From the video: models are trained against checkable rewards and do best when the task has a pass/fail signal they can run.)*
2. **Work rules.** The template's two rules. "Narrowest check" matters because instruction files push agents to test more; this aims that at the cheap check. "Two failures, then stop" ends retry loops. Don't add generic advice the model already follows.
3. **Skip list.** Generated, vendored, lock, secret, and huge files. Opening one by mistake can burn thousands of tokens in one call. Name large source files separately as "read by line range"; they are real code.
4. **Environment and limits.** Real limits the agent can't see: how many builds can run at once, RAM, slow steps, caches or snapshots to reuse, which machine or VM runs what. *(From the video: agents spent long stretches stuck in build queues, and progress jumped once the environment let them run checks without waiting.)*
5. **Conventions.** Only the ones that differ from the language or framework default, and required tools the agent wouldn't pick on its own.
6. **Gotchas.** Traps that have already cost time, each written as "trap → what to do". These come from the user or from existing notes; don't invent them.
7. **Map, rarely.** Only areas whose purpose the name hides or where the obvious guess is wrong ("`lib/` is vendored; ours is `core/`"). Never a directory tree.

Agents log blockers in `.agents/blockers.md` (the second work rule points there). The log isn't loaded per turn, so it costs nothing until a human reads it and fixes the environment.

## What stays out

- Anything the README, the docs, `--help`, or a single `rg` already answers. Link to it instead.
- Architecture overviews, directory trees, dependency lists, and tech-stack summaries.
- History, rationale essays, changelogs, praise for the codebase, and motivational prose.
- Volatile facts: dates, "currently", version numbers that drift, team rosters. They go stale, and every edit to the file invalidates the prompt cache.
- Secrets, internal URLs that carry tokens, absolute personal paths.
- Long code blocks. Point to an example file.
- Rules for a single area of the code. Put them in a nested `AGENTS.md` in that directory, or for Claude Code only, `.claude/rules/*.md` with `paths:` frontmatter.

## Style

- Imperative and specific: "Run `pnpm test -- path`" rather than "Make sure to test your changes".
- Plain statements. Capitals and "IMPORTANT" make current models over-apply a rule.
- Use whole words and normal grammar. Humans maintain this file, and dropping articles saves little next to cutting whole sections.
- Use bullets, not paragraphs. One fact per bullet.
- Use the repo's own names for things.

## Claude Code wiring

- Claude Code v2.1.277+ reads `AGENTS.md` only when there's no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in the working directory or above it. Older versions, and a few session types, never read it.
- A `CLAUDE.md` containing `@AGENTS.md` works on every version and never loads the file twice. Imports don't reduce token cost; they only avoid having two copies to maintain.
- That root `CLAUDE.md` turns off native reads for the whole tree, so each nested `AGENTS.md` needs its own sibling `CLAUDE.md` containing `@AGENTS.md`. Claude Code loads it when it first reads a file in that directory. Lint reports nested files that are missing one.
- The instruction file is context, not enforcement. For Claude Code, a rule that must hold belongs in `.claude/settings.json`, where it costs no context tokens: `{"permissions": {"deny": ["Read(./.env)", "Read(./.env.*)"]}}`. Keep the Skip line as well; other tools only see `AGENTS.md`.
- Codex stops loading instruction files once they total 32 KiB, without a warning. The lint ceiling keeps one file far below that; many nested files on one path can still add up.

## Budget

- Ceiling: 1,500 tokens (lint warns) and 200 lines, which is where the Claude Code docs say adherence drops. It's a limit, not a target; most repos need well under half.
- Estimate tokens as characters divided by 4. `lint.py` prints the estimate.
