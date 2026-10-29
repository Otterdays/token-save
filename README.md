# token-save

A Claude Code skill, run as `/token-save`, that writes a **lean, verified `AGENTS.md`** for your repo. The file tells coding agents three things up front: how to prove their work is done, where things are, and what never to open. Agents waste fewer tokens finding those out and spend less time heading in the wrong direction.

`AGENTS.md` is read by Claude Code, Codex, Cursor, Copilot, Gemini CLI, and others, so a single file serves every tool.

## What it does

| Command | Result |
|---|---|
| `/token-save` or `/token-save init` | Scans the repo, **runs** the check commands to confirm they work, merges any existing agent instruction files, and writes `AGENTS.md`, `CLAUDE.md` (containing `@AGENTS.md`), and `.agents/blockers.md`. Then lints the result. |
| `/token-save audit` | Lints the existing instruction files and ranks problems by tokens wasted per turn: stale paths, secrets, duplication, filler, volatile facts. Proposes a trimmed version and applies it only if you approve. |
| `/token-save goal "make X 2x faster"` | Writes `.agents/goal.md` for long-running agent loops: a verifier the agent can run itself, the baseline, the target, and stop conditions. |

It never commits, pushes, deletes files, or reads `.env*` files.

## Install

You need Claude Code **v2.1.69 or later** for `${CLAUDE_SKILL_DIR}`, and Python 3.9+ for the helper scripts. The skill still works without Python, just more slowly.

**Personal skill** (the command is `/token-save`):

```bash
git clone https://github.com/Otterdays/token-save && sh token-save/scripts/install.sh
```

```powershell
git clone https://github.com/Otterdays/token-save; ./token-save/scripts/install.ps1
```

**Plugin** (the command is `/token-save:token-save`; plugins always prefix their skills with the plugin name):

```bash
claude plugin marketplace add Otterdays/token-save
```

```bash
claude plugin install token-save@otterdays-token-save
```

**Per project**: copy `skills/token-save/` into `<repo>/.claude/skills/token-save/` and commit it. Everyone working in that repo then gets `/token-save`.

## Why these choices

**Verification comes first.** An agent that can run a pass/fail check stops guessing, retrying, and asking. The skill runs every command it writes down, including the single-test form, before it records it. During testing, two plausible-looking commands turned out to be broken. An unverified command in `AGENTS.md` is worse than none, because the agent trusts it.

**Every line has to pay its way.** The file is sent on every turn. A line stays only if leaving it out would cost more, either in tool calls spent rediscovering the fact or in a costly mistake. The budget is about 1,500 tokens, with a hard limit of 200 lines (the Claude Code docs say adherence drops above that).

**The goal is fewer wasted tokens, not a smaller file.** On a tiny repo the generated file can cost *more* per turn than a vague one-liner did. The savings come from fewer wasted calls, retries, and wrong turns. The skill reports the before → after token count either way.

**It works with Claude Code's loading rules.** Claude Code reads `AGENTS.md` natively only from v2.1.277, and only when there's no `CLAUDE.md`. A personal `CLAUDE.local.md` also turns the native read off. A one-line `CLAUDE.md` containing `@AGENTS.md` works on every version and never loads the file twice.

**Detail loads only where it's needed.** Package-specific notes go in nested `AGENTS.md` files, which load only when an agent works in that directory. Long explanations go in linked docs.

**Agents report blockers.** `.agents/blockers.md` is a one-line-per-entry log that agents append to whenever something wastes their time. It isn't loaded on every turn, so it costs nothing until a human reads it and fixes the environment.

**No volatile facts.** Dates, "currently", and version numbers that drift go stale, and every edit to the file invalidates the prompt cache.

## Source

This skill came out of Theo's (t3.gg) video ["How To Give Claude Unlimited Usage"](https://www.youtube.com/watch?v=NBCM_ZoWZo8). The video is **not** about saving tokens. It's about running agents for days on purpose. Its ideas about direction carry over to everyday work, though:

1. **Make the task verifiable.** Models are trained on checkable rewards and do best when they can run a pass/fail check themselves, for example by comparing their output against a reference implementation, a benchmark target, or screenshots graded against a reference.
2. **Give agents the environment they need.** Agents waiting in build queues or short on compute stall, and fixing that sped up progress more than better prompts did.
3. **Ask agents what is blocking them**, fix it, and repeat. This is a loop, not a one-time setup.
4. **A misaligned verifier is expensive.** Agents will pour tokens into whatever the check rewards, so the check needs to match what you actually want.

The skill turns (1) into the **Done = verified** section and goal mode, (2) into the **Environment** section, and (3) into the blocker log. The conservation rules (budget, skip list, imports, no volatile content, linting) were added on top. See [docs/DESIGN.md](docs/DESIGN.md) for the full mapping and known limits.

## Repo layout

```
skills/token-save/
  SKILL.md                 procedure (kept short: it's re-sent every turn while active)
  references/principles.md what goes in AGENTS.md and what stays out (loaded on demand)
  references/goal.md       verifier patterns and stop rules for goal mode
  templates/               AGENTS.md, GOAL.md, blockers.md
  scripts/scan.py          read-only repo scan, stdlib only
  scripts/lint.py          instruction-file linter; exit 1 on errors, usable in CI
.claude-plugin/            plugin and marketplace manifests
tests/                     unittest suite for the scripts
```

## Use the linter in CI

```yaml
- run: python3 path/to/lint.py --root . AGENTS.md CLAUDE.md --strict
```

## Develop

```bash
python -m unittest discover -s tests -v
```

```bash
claude plugin validate .
```

See [CONTRIBUTING.md](CONTRIBUTING.md). License: MIT.
