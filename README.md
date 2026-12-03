# token-save

**A Claude Code skill for writing and auditing compact, verified `AGENTS.md` files.** It helps coding agents find the project-specific checks, constraints, and pitfalls they need, while keeping routine instructions out of every turn.

`AGENTS.md` is a shared instruction-file format used by Claude Code, Codex, Cursor, Copilot, Gemini CLI, and other coding agents. token-save creates one file that can guide several tools.

## What it does

- **Initialize** (`/token-save` or `/token-save init`): inspect a repository, run candidate checks, combine useful existing guidance, then write `AGENTS.md`, Claude Code wiring in `CLAUDE.md`, and a blocker log. Finally, lint the result.
- **Audit** (`/token-save audit`): find risky or wasteful instructions such as broken commands, stale paths, secret references, duplicated guidance, and content Claude Code will not load. It proposes edits for approval.
- **Set a goal** (`/token-save goal "make X 2x faster"`): create `.agents/goal.md` with a measurable target, baseline, verifier, and stop conditions for a longer task.

The goal is a small file with only repo-specific information that prevents wasted work: checks that prove completion, files to avoid, and known traps. The skill verifies commands before recording them and reports the estimated token count before and after. It does not commit, push, delete project files, or read `.env*` files.

The benefit of generated instruction files is not established. A controlled study found that generated files did not improve task success and increased cost in its Python tasks; token-save is designed to keep the file minimal and does not claim benchmark-proven savings. See [the evidence and limits](#evidence-and-design) below.

## Install and use

### Requirements

- Claude Code **v2.1.69+** for `${CLAUDE_SKILL_DIR}`.
- Python **3.9+** for the helper scripts. Without Python, the skill can follow its manual procedure, but more slowly.

### Choose an install method

**Personal skill** — installs `/token-save` for your user.

```bash
git clone https://github.com/Otterdays/token-save && sh token-save/scripts/install.sh
```

```powershell
git clone https://github.com/Otterdays/token-save; ./token-save/scripts/install.ps1
```

**Claude Code plugin** — installs `/token-save:token-save` (plugin commands include the plugin name).

```bash
claude plugin marketplace add Otterdays/token-save
claude plugin install token-save@otterdays-token-save
```

**Per-project skill** — copy `skills/token-save/` to `<repo>/.claude/skills/token-save/` and commit it. Contributors to that repository can then run `/token-save`.

### Run a command

Start a new Claude Code session after installing, then choose a command:

| Command | Use it to |
|---|---|
| `/token-save` | Create or refresh project guidance. |
| `/token-save audit` | Review existing `AGENTS.md` and `CLAUDE.md` files and get proposed improvements. |
| `/token-save goal "make X 2x faster"` | Set up a verifiable goal for a long-running task. |

## Evidence and design

The controlled study [“Evaluating AGENTS.md”](https://arxiv.org/abs/2602.11988) examined 438 Python tasks across Claude Code, Codex, and Qwen Code. It found generated context files did not raise task success and increased cost by about 20%; codebase overviews did not help agents find relevant files sooner. The study also found that agents follow instructions, developer-written files did better than generated ones, and generated files helped when other project documentation was removed.

The result is a cautious design:

- Keep the file minimal; 1,500 tokens and 200 lines are ceilings, not targets. A five-line file is fine.
- Include checks and project-specific constraints only when they add information beyond the README and other documentation.
- Put explanations and optional guidance in linked references instead of the always-loaded instruction file.
- Treat the research as a reason to measure, not as proof that token-save saves tokens. The study covered Python and four agent/model pairings, measured task success rather than safety or wasted retries, and this skill has not been benchmarked against a no-file baseline. [`references/measure.md`](skills/token-save/references/measure.md) describes an A/B method for a user's own repository.

Claude Code's instruction-file loading rules also shape the output: the skill wires every `AGENTS.md` to a sibling `CLAUDE.md` containing `@AGENTS.md`, including nested files, so Claude Code can load the guidance consistently.

## Technical reference

### Repository contents

- `.claude-plugin/` — plugin and marketplace manifests.
- `docs/` — design rationale and known limits.
- `scripts/` — personal skill installers for Bash and PowerShell.
- `skills/token-save/SKILL.md` — the short procedure loaded by Claude Code.
- `skills/token-save/references/` — longer explanations loaded on demand, including goal, measurement, and writing principles.
- `skills/token-save/scripts/` — standard-library Python repository scanner and instruction-file linter.
- `skills/token-save/templates/` — starter files copied into user repositories.
- `tests/` — Python unit tests for the scripts.

### Run checks locally

Use `python3` if your system does not provide `python`.

```bash
python -m unittest discover -s tests -v
python skills/token-save/scripts/lint.py --root . AGENTS.md CLAUDE.md --strict
claude plugin validate .
```

To use the linter in a project's CI:

```yaml
- run: python3 path/to/lint.py --root . AGENTS.md CLAUDE.md --strict
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for change rules and the manual end-to-end procedure. The project CI runs the test suite, strict lint, and scanner on Linux, Windows, and macOS with Python 3.9 and 3.13.

## License

MIT. See [LICENSE](LICENSE).
