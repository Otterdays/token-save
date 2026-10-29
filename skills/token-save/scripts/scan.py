#!/usr/bin/env python3
"""Repo scan for /token-save.

Prints the compact facts an agent needs to draft AGENTS.md: check commands,
CI steps, layout, files to skip, and existing instruction files. Stdlib only,
read-only, never opens .env files. Output is kept short on purpose: it lands
in the agent's context.

Usage: scan.py [ROOT] [--json] [--max-files N]
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

# Generated, vendored, or cache dirs: agents should never browse these.
HEAVY_DIRS = {
    "node_modules", "dist", "build", "out", "target", ".next", ".nuxt",
    ".svelte-kit", ".turbo", ".parcel-cache", ".cache", "coverage",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
    ".venv", "venv", "vendor", "Pods", "DerivedData", ".gradle", "obj",
    ".terraform", ".serverless", "storybook-static", "_build", ".dart_tool", ".expo",
}  # Not "bin"/"tmp"/"env": too often real source in some repos.
LOCKFILES = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock",
    "poetry.lock", "uv.lock", "Pipfile.lock", "Cargo.lock", "go.sum",
    "composer.lock", "Gemfile.lock", "mix.lock", "pubspec.lock", "flake.lock",
    "packages.lock.json", "gradle.lockfile",
}
GENERATED_SUFFIXES = (".min.js", ".min.css", ".map", ".snap", ".pb.go", "_pb2.py", ".generated.ts", ".g.dart")
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".psd", ".ai", ".sketch", ".fig",
    ".pdf", ".zip", ".gz", ".tgz", ".7z", ".rar", ".jar", ".war", ".exe", ".dll", ".so", ".dylib",
    ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp3", ".mp4", ".mov", ".wav", ".webm",
    ".sqlite", ".db", ".bin", ".wasm", ".pyc", ".class", ".o", ".a", ".glb", ".fbx", ".blend",
}
# CI steps that ship or mutate things are never "checks"; listing them invites accidents.
CI_SKIP = re.compile(r"(?i)\b(release|publish|deploy|upload|docker push|login|gh |aws |gcloud |kubectl|terraform apply|curl |wget )")
INSTRUCTION_FILES = [
    "AGENTS.md", ".claude/AGENTS.md", "CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md",
    ".cursorrules", ".github/copilot-instructions.md", "GEMINI.md", ".windsurfrules",
    ".clinerules", "CONVENTIONS.md", ".aider.conf.yml",
]
INSTRUCTION_DIRS = [".claude/rules", ".cursor/rules", ".github/instructions", ".windsurf/rules"]
CI_GLOBS = [".github/workflows/*.yml", ".github/workflows/*.yaml", ".gitlab-ci.yml",
            ".circleci/config.yml", "azure-pipelines.yml", "bitbucket-pipelines.yml", ".buildkite/*.yml"]
CHECK_WORDS = ("test", "lint", "check", "typecheck", "type-check", "tsc", "build", "format", "fmt", "verify", "e2e", "ci")
LARGE_BYTES = 100_000


def est_tokens(n_chars):
    # ~4 chars/token for English and code; good enough for budgeting.
    return (n_chars + 3) // 4


def read_text(path, limit=200_000):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def list_files(root, max_files):
    """Tracked + untracked-but-not-ignored files via git, else a pruned walk."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
            capture_output=True, timeout=60, check=True,
        ).stdout
        files = [p for p in out.decode("utf-8", "replace").split("\0") if p]
        return files[:max_files], True
    except (OSError, subprocess.SubprocessError):
        pass
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in HEAVY_DIRS and d != ".git"]
        rel = os.path.relpath(dirpath, root)
        for name in filenames:
            files.append(name if rel == "." else os.path.join(rel, name).replace(os.sep, "/"))
            if len(files) >= max_files:
                return files, False
    return files, False


def heavy_dirs_on_disk(root):
    """Heavy dirs present at depth <= 2, even if gitignored (Read/Glob can still hit them)."""
    found = []
    for first in sorted(os.listdir(root)):
        p = root / first
        if not p.is_dir() or first == ".git":
            continue
        if first in HEAVY_DIRS:
            found.append(first + "/")
            continue
        try:
            for second in sorted(os.listdir(p)):
                if second in HEAVY_DIRS and (p / second).is_dir():
                    found.append(f"{first}/{second}/")
        except OSError:
            pass
    return found


def classify(name, ext, size):
    """'lockfile'/'generated'/'binary' = skip; 'large' = real source, read by line range."""
    if name in LOCKFILES:
        return "lockfile"
    if name.endswith(GENERATED_SUFFIXES):
        return "generated"
    if size >= LARGE_BYTES:
        return "binary" if ext in BINARY_EXTS else "large"
    return None


def scan_layout(root, files):
    counts, sizes, exts, flagged, root_files = Counter(), Counter(), Counter(), [], 0
    for rel in files:
        try:
            size = (root / rel).stat().st_size
        except OSError:
            continue
        name = rel.rsplit("/", 1)[-1]
        ext = os.path.splitext(name)[1].lower()
        if "/" in rel:
            top = rel.split("/", 1)[0] + "/"
            counts[top] += 1
            sizes[top] += size
        else:
            root_files += 1
        if ext:
            exts[ext] += 1
        kind = classify(name, ext, size)
        if kind:
            flagged.append((rel, size, kind))
    flagged.sort(key=lambda x: -x[1])
    top = [{"path": k, "files": counts[k], "kb": sizes[k] // 1024} for k, _ in counts.most_common(25)]
    skip = [{"path": p, "kb": s // 1024, "kind": k} for p, s, k in flagged if k != "large"][:15]
    large = [{"path": p, "kb": s // 1024} for p, s, k in flagged if k == "large"][:10]
    return top, root_files, exts.most_common(8), skip, large


def node_commands(root, files):
    out = []
    pkg = root / "package.json"
    if not pkg.is_file():
        return out, False
    try:
        data = json.loads(read_text(pkg))
    except ValueError:
        return ["package.json: invalid JSON"], False
    names = set(files)
    pm = ("pnpm" if "pnpm-lock.yaml" in names else "yarn" if "yarn.lock" in names
          else "bun" if names & {"bun.lockb", "bun.lock"} else "npm")
    out.append(f"package manager: {pm}")
    for name, cmd in (data.get("scripts") or {}).items():
        if any(w in name.lower() for w in CHECK_WORDS) or name in ("dev", "start"):
            run = f"{pm} test" if name == "test" and pm != "bun" else f"{pm} run {name}"
            out.append(f"`{run}` -> {str(cmd)[:90]}")
    mono = bool(data.get("workspaces")) or (root / "pnpm-workspace.yaml").is_file() or (root / "turbo.json").is_file() or (root / "nx.json").is_file()
    return out, mono


def python_commands(root, names):
    out = []
    py = read_text(root / "pyproject.toml") if (root / "pyproject.toml").is_file() else ""
    if not py and not any(n.startswith("requirements") for n in names) and "setup.py" not in names:
        return out
    runner = "uv run " if "uv.lock" in names else "poetry run " if "poetry.lock" in names else ""
    if "[tool.pytest" in py or "pytest" in py or any(n.startswith("tests/") or n.startswith("test/") for n in names):
        out.append(f"`{runner}pytest -q` (single: `{runner}pytest path/test_x.py::test_name`)")
    if "[tool.ruff" in py or "ruff.toml" in names:
        out.append(f"`{runner}ruff check .`")
    if "[tool.mypy" in py or "mypy.ini" in names:
        out.append(f"`{runner}mypy .`")
    if "tox.ini" in names:
        out.append("`tox`")
    if "noxfile.py" in names:
        out.append("`nox`")
    return out


def other_commands(root, names):
    out, mono = [], False
    if "Cargo.toml" in names:
        cargo = read_text(root / "Cargo.toml")
        mono = "[workspace]" in cargo
        out += ["`cargo check`", "`cargo test` (single: `cargo test name`)", "`cargo clippy -- -D warnings`"]
    if "go.mod" in names:
        out += ["`go build ./...`", "`go test ./...` (single: `go test ./pkg -run TestName`)", "`go vet ./...`"]
    if "gradlew" in names:
        out.append("`./gradlew test` (Windows: `gradlew.bat test`)")
    elif "build.gradle" in names or "build.gradle.kts" in names:
        out.append("`gradle test`")
    if "pom.xml" in names:
        out.append("`mvn -q test`")
    if any(n.endswith((".sln", ".csproj", ".fsproj")) for n in names):
        out.append("`dotnet build` / `dotnet test`")
    if "Gemfile" in names:
        out.append("`bundle exec rspec`" if any(n.startswith("spec/") for n in names) else "`bundle exec rake test`")
    if "composer.json" in names:
        try:
            scripts = json.loads(read_text(root / "composer.json")).get("scripts") or {}
            out += [f"`composer {k}`" for k in scripts if any(w in k for w in CHECK_WORDS)]
        except ValueError:
            pass
    if "mix.exs" in names:
        out.append("`mix test`")
    for deno in ("deno.json", "deno.jsonc"):
        if deno in names:
            out.append("`deno task <name>` / `deno test`")
    for mk in ("Makefile", "makefile", "GNUmakefile"):
        if mk in names:
            targets = re.findall(r"^([A-Za-z][\w.-]*):(?!=)", read_text(root / mk), re.M)
            keep = [t for t in dict.fromkeys(targets) if any(w in t.lower() for w in CHECK_WORDS)]
            if keep:
                out.append("make: " + ", ".join(f"`make {t}`" for t in keep[:10]))
    if "justfile" in names or "Justfile" in names:
        jf = read_text(root / ("justfile" if "justfile" in names else "Justfile"))
        recipes = re.findall(r"^([A-Za-z][\w-]*)\s*[^:=\n]*:(?!=)", jf, re.M)
        if recipes:
            out.append("just: " + ", ".join(f"`just {r}`" for r in list(dict.fromkeys(recipes))[:10]))
    if "Taskfile.yml" in names:
        out.append("Taskfile.yml present: `task --list`")
    return out, mono


def ci_steps(root):
    steps, sources = [], []
    for pattern in CI_GLOBS:
        for path in sorted(root.glob(pattern)):
            sources.append(path.relative_to(root).as_posix())
            text = read_text(path)
            # `run: cmd` and the first line of `run: |` blocks; `script:` lists for GitLab.
            for m in re.finditer(r"^\s*-?\s*(?:run|script):\s*(.*)$", text, re.M):
                val = m.group(1).strip()
                if val in ("|", ">", "|-", ">-", ""):
                    rest = text[m.end():].lstrip("\n").splitlines()
                    val = rest[0].strip() if rest else ""
                val = val.strip("'\"")
                if val and not val.startswith(("echo ", "#")) and not CI_SKIP.search(val) and val not in steps:
                    steps.append(val[:100])
    return sources, steps[:25]


def instruction_files(root):
    found = []
    candidates = [root / f for f in INSTRUCTION_FILES]
    for d in INSTRUCTION_DIRS:
        if (root / d).is_dir():
            candidates += sorted((root / d).rglob("*.md")) + sorted((root / d).rglob("*.mdc"))
    # Nested AGENTS.md / CLAUDE.md (load on demand in subdirs), depth <= 3.
    for pattern in ("*/AGENTS.md", "*/*/AGENTS.md", "*/*/*/AGENTS.md", "*/CLAUDE.md", "*/*/CLAUDE.md"):
        candidates += [p for p in sorted(root.glob(pattern)) if not set(p.relative_to(root).parts) & HEAVY_DIRS]
    seen = set()
    for p in candidates:
        if p.is_file() and p not in seen:
            seen.add(p)
            text = read_text(p)
            found.append({
                "path": p.relative_to(root).as_posix(),
                "lines": text.count("\n") + 1,
                "tokens": est_tokens(len(text)),
                "imports_agents_md": bool(re.search(r"^@\.?/?AGENTS\.md\s*$", text, re.M)),
            })
    return found


def scan(root, max_files=200_000):
    root = Path(root).resolve()
    files, via_git = list_files(root, max_files)
    names = set(files)
    top, root_files, exts, skip, large = scan_layout(root, files)
    node, mono_js = node_commands(root, files)
    other, mono_other = other_commands(root, names)
    ci_sources, ci = ci_steps(root)
    readme = next((root / n for n in ("README.md", "README.rst", "README") if (root / n).is_file()), None)
    env_files = sorted(n for n in os.listdir(root) if n.startswith(".env") and (root / n).is_file())
    return {
        "root": root.name,
        "git": via_git,
        "file_count": len(files),
        "languages": [f"{e} ({n})" for e, n in exts],
        "monorepo": mono_js or mono_other,
        "commands": node + python_commands(root, names) + other,
        "ci_sources": ci_sources,
        "ci_steps": ci,
        "top_level": top,
        "root_files": root_files,
        "skip_dirs": heavy_dirs_on_disk(root),
        "skip_files": skip,
        "large_source": large,
        "env_files": env_files,  # names only; contents are never read
        "instruction_files": instruction_files(root),
        "readme_tokens": est_tokens(len(read_text(readme))) if readme else 0,
    }


def render(r):
    lines = [f"# scan: {r['root']}  ({r['file_count']} files{', git' if r['git'] else ', no git'})"]
    if r["languages"]:
        lines.append("langs: " + ", ".join(r["languages"]))
    if r["monorepo"]:
        lines.append("monorepo: yes -> root AGENTS.md stays short; put package detail in nested AGENTS.md")

    def section(title, items):
        if items:
            lines.append(f"\n## {title}")
            lines.extend(f"- {i}" for i in items)

    section("candidate commands (verify before writing them down)", r["commands"])
    section(f"CI steps ({', '.join(r['ci_sources'])})" if r["ci_sources"] else "CI steps", r["ci_steps"])
    section(f"top-level dirs (files, KB; +{r['root_files']} root files)",
            [f"{t['path']} {t['files']}f {t['kb']}KB" for t in r["top_level"]])
    section("skip dirs on disk", r["skip_dirs"])
    section("skip files (lock/generated/binary)", [f"{f['path']} {f['kb']}KB {f['kind']}" for f in r["skip_files"]])
    section("large source (read by line range, never whole)", [f"{f['path']} {f['kb']}KB" for f in r["large_source"]])
    section("env files (never read)", r["env_files"])
    section("existing instruction files", [
        f"{f['path']} {f['lines']}L ~{f['tokens']}tok" + (" [imports AGENTS.md]" if f["imports_agents_md"] else "")
        for f in r["instruction_files"]])
    if r["readme_tokens"]:
        lines.append(f"\nREADME ~{r['readme_tokens']}tok (link it; don't copy it into AGENTS.md)")
    if not r["ci_steps"] and not r["commands"]:
        lines.append("\nNo checks found. Ask the user how work is verified; don't invent commands.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--max-files", type=int, default=200_000)
    args = ap.parse_args(argv)
    if not Path(args.root).is_dir():
        print(f"error: not a directory: {args.root}", file=sys.stderr)
        return 2
    result = scan(args.root, args.max_files)
    out = json.dumps(result, indent=1) if args.json else render(result)
    sys.stdout.buffer.write((out + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
