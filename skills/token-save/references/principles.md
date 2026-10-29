# Principles for a token-cheap, well-aimed AGENTS.md

The file is loaded into context on every turn, so each line costs tokens again and again. A line belongs in it only if leaving it out would cost the agent more than the line costs. That means one of two things: without it the agent would spend several tool calls finding the fact out, or it would make an expensive mistake.

## What goes in (in this order)

1. **Done = verified.** The exact commands that prove a change works: one fast check per change, one full check before finishing, and how to run a single test. Take them from CI where you can, and run them once before you write them down. This is the most valuable section. An agent that can check its own work stops guessing, retrying, and asking. *(From the video: models are trained against checkable rewards and do best when the task has a pass/fail signal they can run.)*
2. **Map.** Only top-level areas whose purpose isn't obvious from the name, one line each. Skip anything a directory listing makes clear.
3. **Skip list.** Generated, vendored, lock, and huge files. Opening one of these by mistake can burn thousands of tokens in one call.
4. **Work rules.** The template's four rules, which stop the most common wasteful loops: running the whole suite for every change, reading huge files whole, retrying the same failure, and guessing at decisions that belong to the user. Don't add generic advice the model already follows.
5. **Environment and limits.** Real limits the agent can't see: how many builds can run at once, RAM, slow steps, caches or snapshots to reuse, which machine or VM runs what. *(From the video: agents in the TS Rust project spent long stretches stuck in build queues, and progress jumped once the environment let them run checks without waiting. Write limits down so agents don't crash the machine or wait without knowing why.)*
6. **Conventions.** Only the ones that differ from the language or framework default.
7. **Gotchas.** Traps that have already cost time, each written as "trap → what to do".
8. **Blockers.** A pointer to `.agents/blockers.md`. *(From the video: keep asking the agent what is slowing it down, and fix the environment. The log keeps that loop going without costing tokens on each turn: agents append to it and humans read it.)*

## What stays out

- Anything the README, `--help`, or a single `rg` already answers. Link to it instead.
- History, rationale essays, changelogs, praise for the codebase, and motivational prose.
- Volatile facts: dates, "currently", version numbers that drift, team rosters. They go stale, and every edit to the file invalidates the prompt cache.
- Secrets, internal URLs that carry tokens, absolute personal paths.
- Long code blocks. Point to an example file.
- Rules for a single area of the code. Put them in a nested `AGENTS.md` in that directory (loaded only when an agent works there), or for Claude Code only, `.claude/rules/*.md` with `paths:` frontmatter.

## Style

- Imperative and specific: "Run `pnpm test -- path`" rather than "Make sure to test your changes".
- Use whole words and normal grammar. Humans maintain this file, and dropping articles saves little next to cutting whole sections.
- Use bullets, not paragraphs. One fact per bullet.
- Use the repo's own names for things.

## Claude Code wiring

- Claude Code v2.1.277+ reads `AGENTS.md` only when there's no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in the working directory or above it. Older versions never read it.
- A `CLAUDE.md` whose first line is `@AGENTS.md` works on every version and never loads the file twice. Imports don't reduce token cost; they only avoid having two copies to maintain.
- Adding a personal `CLAUDE.local.md` turns off the native `AGENTS.md` read. The import keeps working.

## Budget

- Target: about 1,500 tokens (roughly 100 to 120 lines). Hard limit: 200 lines, which is where the Claude Code docs say adherence starts to drop.
- Estimate tokens as characters divided by 4. `lint.py` prints the estimate.
