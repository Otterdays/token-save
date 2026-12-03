#!/usr/bin/env python3
"""Lint agent instruction files (AGENTS.md, CLAUDE.md, ...) for token cost and misdirection.

Every line in these files is re-sent on every agent turn, so waste compounds.
Checks: size budget, secrets, stale paths, missing verify section, Claude Code
wiring (CLAUDE.md that hides AGENTS.md, nested AGENTS.md that never loads),
directory trees, volatile content, long code blocks, absolute user paths,
placeholders, duplicates, filler, generic advice, shouting. Stdlib only.
Exit 1 on errors (or warnings with --strict).

Usage: lint.py [FILE ...] [--root DIR] [--budget 1500] [--max 3000] [--strict] [--json]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_FILES = ["AGENTS.md", "CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"]
MAX_LINES = 200  # Claude Code docs: target under 200 lines per file.

SECRET_PATTERNS = [
    (r"AKIA[0-9A-Z]{16}", "AWS access key"),
    (r"\bsk-(?:ant-|proj-|live_|test_)?[A-Za-z0-9_-]{20,}", "API secret key"),
    (r"\bgh[pousr]_[A-Za-z0-9]{30,}", "GitHub token"),
    (r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "Slack token"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"\bAIza[0-9A-Za-z_-]{35}\b", "Google API key"),
    (r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['\"]?[^\s'\"`<>{}]{8,}", "credential assignment"),
]
FILLER = re.compile(
    r"(?i)\b(please|make sure to|it is (?:very )?important(?: to| that)?|remember to|"
    r"note that|in order to|be sure to|you should always|feel free to|basically|simply)\b")
VOLATILE = re.compile(
    r"(?i)(\blast updated\b|\bas of\b|\btoday\b|\bcurrently\b|\b20\d\d-\d\d-\d\d\b|"
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2},? 20\d\d\b)")
ABS_USER_PATH = re.compile(r"(?i)([a-z]:\\users\\[^\\\s`]+|/home/[^/\s`]+|/Users/[^/\s`]+)")
PLACEHOLDER = re.compile(r"(\{\{[^}]+\}\}|\bTODO\b|\bTBD\b|\bFIXME\b|<fill[^>]*>)")
VERIFY_HEADING = re.compile(r"(?im)^#{1,4}\s*.*\b(done|verif\w*|check\w*|test\w*|validat\w*)\b")
INLINE_CODE = re.compile(r"`([^`\n]+)`")
PATHLIKE = re.compile(r"^\.{0,2}/?[\w@.-]+(?:/[\w@.-]*)+$|^[\w-]+\.(?:md|json|ya?ml|toml|py|ts|js|rs|go|sh|ps1|txt|cfg|ini|lock)$")
FENCE_MAX = 12
TREE = re.compile(r"[├└]──|\|--\s")
TREE_MIN = 3
# Advice a model follows anyway: each line costs tokens and adds a requirement without adding a fact.
GENERIC = re.compile(
    r"(?i)\b(clean code|best practices|be careful|high[- ]quality|readable code|well[- ]documented|"
    r"meaningful (?:variable |function )?names|solid principles|keep it simple|production[- ]ready|"
    r"think step[- ]by[- ]step|you are an? (?:expert|senior|world[- ]class))\b")
SHOUT = re.compile(r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|MANDATORY)\b")
IMPORT = re.compile(r"(?<![\w`@/.])@([\w./~-]+)")
CLAUDE_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
# An AGENTS.md under one of these is a sample or fixture, not a live instruction file.
NOT_LIVE = {"templates", "template", "fixtures", "testdata", "examples", "tests", "test"}


def est_tokens(text):
    return (len(text) + 3) // 4


def strip_fences(lines):
    """Yield (lineno, line, in_fence)."""
    in_fence = False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            yield i, line, True
            continue
        yield i, line, in_fence


SKIP_WALK = {".git", "node_modules", ".venv", "venv", "dist", "build", "target", "__pycache__", "vendor"}
_INDEX = {}


def repo_index(root):
    """All repo paths (files and dirs, '/'-joined, dirs with trailing '/'), cached per root."""
    key = str(root.resolve())
    if key not in _INDEX:
        paths = set()
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_WALK]
            rel = Path(dirpath).relative_to(root).as_posix()
            prefix = "" if rel == "." else rel + "/"
            paths.update(prefix + d + "/" for d in dirnames)
            paths.update(prefix + f for f in filenames)
            if len(paths) > 100_000:
                break
        _INDEX[key] = paths
    return _INDEX[key]


def path_exists(tok, path, root):
    """Exists relative to the file, the root, or as a suffix of any repo path (mentions in context)."""
    if (path.parent / tok).exists() or (root / tok).exists():
        return True
    norm = tok.lstrip("./")
    want_dir = norm.endswith("/")
    for p in repo_index(root):
        if p == norm or p.endswith("/" + norm):
            return True
        if not want_dir and (p == norm + "/" or p.endswith("/" + norm + "/")):
            return True
    return False


def looks_like_path(tok):
    if " " in tok or "*" in tok or "<" in tok or "$" in tok or "://" in tok or tok.startswith(("-", "@")):
        return False
    return bool(PATHLIKE.match(tok))


def imports_file(src, target):
    """True if src is a symlink to target or has an @import (outside code fences) resolving to it."""
    try:
        if src.resolve() == target.resolve():
            return True
        lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    for _, line, in_fence in strip_fences(lines):
        if in_fence:
            continue
        for ref in IMPORT.findall(INLINE_CODE.sub("", line)):
            if (src.parent / ref.rstrip(".,:;")).resolve() == target.resolve():
                return True
    return False


def wiring_findings(path, root):
    """Claude Code reads AGENTS.md natively only when no CLAUDE.md, .claude/CLAUDE.md, or
    CLAUDE.local.md sits in the working directory or above. Once one exists, every AGENTS.md
    (root or nested) reaches Claude only through an @import or symlink."""
    claude = [root / f for f in CLAUDE_FILES if (root / f).is_file()]
    if not claude:
        return []
    out = []
    if not any(imports_file(c, path) for c in claude):
        names = ", ".join(c.relative_to(root).as_posix() for c in claude)
        out.append(("warn", f"{names} exists without an `@AGENTS.md` import: Claude Code reads it instead of this file"))
    for rel in sorted(repo_index(root)):
        if not rel.endswith("/AGENTS.md") or NOT_LIVE & set(rel.split("/")):
            continue
        nested = root / rel
        if not imports_file(nested.parent / "CLAUDE.md", nested):
            out.append(("warn", f"{rel} never loads in Claude Code (a root CLAUDE.md turns off native "
                                f"AGENTS.md reads); add {rel[:-9]}CLAUDE.md containing `@AGENTS.md`"))
    return out


def lint_file(path, root, budget, hard_max):
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    findings = []

    def add(level, line, msg):
        findings.append({"file": path.as_posix(), "line": line, "level": level, "msg": msg})

    tokens = est_tokens(text)
    if tokens > hard_max:
        add("error", 0, f"~{tokens} tokens > hard max {hard_max}; move detail to nested AGENTS.md or docs")
    elif tokens > budget:
        add("warn", 0, f"~{tokens} tokens > budget {budget}; every turn pays this")
    if len(lines) > MAX_LINES:
        add("error", 0, f"{len(lines)} lines > {MAX_LINES}; adherence drops on long files")

    is_root_instructions = path.name in ("AGENTS.md",) and path.parent.resolve() == root.resolve()
    if is_root_instructions and not VERIFY_HEADING.search(text):
        add("warn", 0, "no Done/Verify/Test section: agents can't prove work is done")
    if is_root_instructions:
        for level, msg in wiring_findings(path, root):
            add(level, 0, msg)

    fence_start, filler_hits, seen = None, 0, {}
    tree_lines, tree_start, shouts = 0, 0, 0
    for i, line, in_fence in strip_fences(lines):
        if line.lstrip().startswith(("```", "~~~")):
            if fence_start is None:
                fence_start = i
            else:
                if i - fence_start - 1 > FENCE_MAX:
                    add("warn", fence_start, f"code block {i - fence_start - 1} lines; link a file instead")
                fence_start = None
            continue
        for pat, label in SECRET_PATTERNS:
            if re.search(pat, line):
                add("error", i, f"possible {label}; never put secrets in instruction files")
                break
        if ABS_USER_PATH.search(line):
            add("warn", i, "absolute user path: leaks local info, breaks for other devs")
        if TREE.search(line):
            tree_lines += 1
            tree_start = tree_start or i
        if in_fence:
            continue
        shouts += len(SHOUT.findall(INLINE_CODE.sub("", line)))
        generic = GENERIC.search(INLINE_CODE.sub("", line))
        if generic:
            add("info", i, f"generic advice '{generic.group(0)}': models do this unprompted; keep repo-specific facts only")
        if PLACEHOLDER.search(line):
            add("warn", i, f"unfilled placeholder: {PLACEHOLDER.search(line).group(0)}")
        if VOLATILE.search(line):
            add("warn", i, f"volatile wording '{VOLATILE.search(line).group(0)}': goes stale, churns prompt cache")
        filler_hits += len(FILLER.findall(line))
        stripped = line.strip()
        if stripped.startswith("@") and len(stripped) > 1 and " " not in stripped:
            target = (path.parent / stripped[1:]).resolve()
            if not target.exists():
                add("error", i, f"import target missing: {stripped}")
        for tok in INLINE_CODE.findall(line):
            tok = tok.strip().rstrip(".,:;")
            if looks_like_path(tok):
                if not path_exists(tok, path, root):
                    add("warn", i, f"path not found: {tok} (stale map misdirects agents)")
        key = stripped.lower()
        if len(key) > 25 and not key.startswith(("#", "|", "---")):
            if key in seen:
                add("warn", i, f"duplicate of line {seen[key]}")
            else:
                seen[key] = i
    if tree_lines >= TREE_MIN:
        add("warn", tree_start, f"directory tree ({tree_lines} lines): agents list directories themselves and overviews "
                                "don't speed them up; keep only areas whose purpose the name hides")
    if shouts >= 3:
        add("info", 0, f"{shouts} all-caps emphasis words (IMPORTANT/MUST/NEVER...): current models over-apply shouted rules; state them plainly")
    if filler_hits >= 3:
        add("info", 0, f"{filler_hits} filler phrases (please/make sure to/note that...); state rules directly")
    return {"file": path.as_posix(), "tokens": tokens, "lines": len(lines)}, findings, text


def cross_file_duplicates(texts):
    findings, owner = [], {}
    for name, text in texts:
        for i, line in enumerate(text.splitlines(), 1):
            key = line.strip().lower()
            if len(key) <= 25 or key.startswith(("#", "|", "```", "---")):
                continue
            if key in owner and owner[key][0] != name:
                findings.append({"file": name, "line": i, "level": "warn",
                                 "msg": f"same line in {owner[key][0]}:{owner[key][1]}; keep one copy (import instead)"})
            owner.setdefault(key, (name, i))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--root", default=".", help="repo root for resolving paths (default: .)")
    ap.add_argument("--budget", type=int, default=1500, help="warn above this many est. tokens per file")
    ap.add_argument("--max", type=int, default=3000, dest="hard_max", help="error above this many est. tokens")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.root)
    paths = [Path(f) for f in args.files] or [root / f for f in DEFAULT_FILES if (root / f).is_file()]
    if not paths:
        print("no instruction files found (looked for AGENTS.md, CLAUDE.md)", file=sys.stderr)
        return 2
    stats, findings, texts = [], [], []
    for p in paths:
        if not p.is_file():
            findings.append({"file": p.as_posix(), "line": 0, "level": "error", "msg": "file not found"})
            continue
        s, f, t = lint_file(p, root, args.budget, args.hard_max)
        stats.append(s)
        findings += f
        texts.append((p.as_posix(), t))
    findings += cross_file_duplicates(texts)

    errors = sum(f["level"] == "error" for f in findings)
    warns = sum(f["level"] == "warn" for f in findings)
    if args.json:
        print(json.dumps({"stats": stats, "findings": findings, "errors": errors, "warnings": warns}, indent=1))
    else:
        for s in stats:
            print(f"{s['file']}: {s['lines']} lines, ~{s['tokens']} tokens")
        order = {"error": 0, "warn": 1, "info": 2}
        for f in sorted(findings, key=lambda f: (order[f["level"]], f["file"], f["line"])):
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"{f['level'].upper():5} {loc}  {f['msg']}")
        total = sum(s["tokens"] for s in stats)
        print(f"total ~{total} tokens/turn; {errors} error(s), {warns} warning(s)")
    return 1 if errors or (args.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())
