"""Tests for skills/token-save/scripts. Run: python -m unittest discover -s tests -v"""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "token-save" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


scan = load("scan")
lint = load("lint")


def write(root, rel, text=""):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def run_lint(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = lint.main(list(argv) + ["--json"])
    return code, json.loads(buf.getvalue())


GOOD_AGENTS = """# demo

Demo service.

## Done = verified

- Fast: `npm test`
- Map: `src/`
"""


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_node_repo_with_pnpm_ci_and_heavy_dirs(self):
        write(self.root, "package.json", json.dumps({"scripts": {"test": "vitest", "lint": "eslint .", "deploy": "x"},
                                                     "workspaces": ["packages/*"]}))
        write(self.root, "pnpm-lock.yaml", "lock")
        write(self.root, ".github/workflows/ci.yml", "jobs:\n  t:\n    steps:\n      - run: pnpm test\n      - run: |\n          pnpm lint\n")
        write(self.root, "node_modules/x/index.js", "x")
        write(self.root, "src/index.ts", "export {}")
        r = scan.scan(self.root)
        self.assertIn("package manager: pnpm", r["commands"])
        self.assertTrue(any(c.startswith("`pnpm test`") for c in r["commands"]))
        self.assertTrue(any("pnpm run lint" in c for c in r["commands"]))
        self.assertFalse(any("deploy" in c for c in r["commands"]), "non-check scripts are noise")
        self.assertEqual(r["ci_steps"], ["pnpm test", "pnpm lint"])
        self.assertIn("node_modules/", r["skip_dirs"])
        self.assertTrue(r["monorepo"])
        self.assertTrue(any(f["kind"] == "lockfile" for f in r["skip_files"]))

    def test_large_source_is_read_by_range_not_skipped(self):
        write(self.root, "src/core.py", "x = 1\n" * 30_000)
        write(self.root, "media/logo.png", "x" * 200_000)
        r = scan.scan(self.root)
        self.assertEqual([f["path"] for f in r["large_source"]], ["src/core.py"])
        self.assertEqual([f["path"] for f in r["skip_files"]], ["media/logo.png"])

    def test_ci_release_steps_are_not_checks(self):
        write(self.root, ".github/workflows/rel.yml",
              "steps:\n  - run: npm test\n  - run: gh release create v1\n  - run: npm publish\n")
        self.assertEqual(scan.scan(self.root)["ci_steps"], ["npm test"])

    def test_env_files_listed_never_read(self):
        write(self.root, ".env", "SECRET=supersecretvalue")
        out = scan.render(scan.scan(self.root))
        self.assertIn(".env", out)
        self.assertNotIn("supersecretvalue", out)

    def test_instruction_files_and_import_detection(self):
        write(self.root, "AGENTS.md", GOOD_AGENTS)
        write(self.root, "CLAUDE.md", "@AGENTS.md\n")
        write(self.root, "pkg/AGENTS.md", "# pkg\n")
        found = {f["path"]: f for f in scan.scan(self.root)["instruction_files"]}
        self.assertTrue(found["CLAUDE.md"]["imports_agents_md"])
        self.assertIn("pkg/AGENTS.md", found)

    def test_empty_repo_says_ask_user(self):
        self.assertIn("Ask the user", scan.render(scan.scan(self.root)))

    def test_python_and_go_detection(self):
        write(self.root, "pyproject.toml", "[tool.pytest.ini_options]\n[tool.ruff]\n")
        write(self.root, "uv.lock", "")
        write(self.root, "go.mod", "module x\n")
        cmds = " ".join(scan.scan(self.root)["commands"])
        self.assertIn("uv run pytest", cmds)
        self.assertIn("uv run ruff check", cmds)
        self.assertIn("go test ./...", cmds)


class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write(self.root, "src/index.ts", "")

    def tearDown(self):
        self.tmp.cleanup()

    def levels(self, text, *extra):
        p = write(self.root, "AGENTS.md", text)
        code, out = run_lint(str(p), "--root", str(self.root), *extra)
        return code, [(f["level"], f["msg"]) for f in out["findings"]]

    def test_good_file_passes_clean(self):
        code, findings = self.levels(GOOD_AGENTS)
        self.assertEqual(code, 0)
        self.assertEqual(findings, [])

    def test_secret_is_error(self):
        code, findings = self.levels(GOOD_AGENTS + "\nkey: ghp_" + "a" * 36 + "\n")
        self.assertEqual(code, 1)
        self.assertTrue(any(l == "error" and "GitHub token" in m for l, m in findings))

    def test_stale_path_and_missing_import(self):
        code, findings = self.levels(GOOD_AGENTS + "- `lib/gone/`\n@docs/missing.md\n")
        self.assertEqual(code, 1)
        self.assertTrue(any("path not found: lib/gone/" in m for _, m in findings))
        self.assertTrue(any("import target missing" in m for _, m in findings))

    def test_contextual_mentions_resolve_anywhere_in_repo(self):
        write(self.root, "tools/x/scripts/scan.py", "")
        _, findings = self.levels(GOOD_AGENTS + "- `scan.py` in `scripts/`\n")
        self.assertFalse(any("path not found" in m for _, m in findings))

    def test_commands_with_spaces_not_treated_as_paths(self):
        _, findings = self.levels(GOOD_AGENTS + "- `pytest tests/test_x.py -q`\n")
        self.assertFalse(any("path not found" in m for _, m in findings))

    def test_budget_and_strict(self):
        big = GOOD_AGENTS + "".join(f"- rule number {i} with some words\n" for i in range(150))
        code, findings = self.levels(big, "--budget", "500")
        self.assertEqual(code, 0)
        self.assertTrue(any("budget" in m for _, m in findings))
        code, _ = self.levels(big, "--budget", "500", "--strict")
        self.assertEqual(code, 1)

    def test_missing_verify_section_warns(self):
        _, findings = self.levels("# demo\n\nSome text.\n")
        self.assertTrue(any("no Done/Verify" in m for _, m in findings))

    def test_volatile_placeholder_abs_path(self):
        _, findings = self.levels(GOOD_AGENTS + "- Last updated 2026-01-01\n- {{fast_check}}\n- see /home/alice/x\n")
        msgs = " ".join(m for _, m in findings)
        self.assertIn("volatile", msgs)
        self.assertIn("placeholder", msgs)
        self.assertIn("absolute user path", msgs)

    def test_cross_file_duplicate(self):
        line = "- Never commit generated files under the dist folder\n"
        a = write(self.root, "AGENTS.md", GOOD_AGENTS + line)
        c = write(self.root, "CLAUDE.md", "@AGENTS.md\n" + line)
        _, out = run_lint(str(a), str(c), "--root", str(self.root))
        self.assertTrue(any("same line in" in f["msg"] for f in out["findings"]))

    def test_claude_md_without_import_hides_agents_md(self):
        write(self.root, "CLAUDE.md", "# notes\n\nSee AGENTS.md for the rules of this repo.\n")
        _, findings = self.levels(GOOD_AGENTS)
        self.assertTrue(any("without an `@AGENTS.md` import" in m for _, m in findings))
        write(self.root, "CLAUDE.md", "@AGENTS.md\n")
        code, findings = self.levels(GOOD_AGENTS)
        self.assertEqual((code, findings), (0, []))

    def test_import_inside_code_does_not_count(self):
        write(self.root, "CLAUDE.md", "Use `@AGENTS.md` like this:\n```\n@AGENTS.md\n```\n")
        _, findings = self.levels(GOOD_AGENTS)
        self.assertTrue(any("without an `@AGENTS.md` import" in m for _, m in findings))

    def test_dot_claude_import_and_no_claude_file_are_fine(self):
        self.assertEqual(self.levels(GOOD_AGENTS)[1], [])
        write(self.root, "pkg/AGENTS.md", "# pkg\n")
        self.assertEqual(self.levels(GOOD_AGENTS)[1], [], "no CLAUDE.md: native read covers nested files")
        write(self.root, ".claude/CLAUDE.md", "Shared rules: @../AGENTS.md\n")
        _, findings = self.levels(GOOD_AGENTS)
        self.assertFalse(any("without an" in m for _, m in findings))

    def test_nested_agents_md_needs_sibling_import(self):
        write(self.root, "CLAUDE.md", "@AGENTS.md\n")
        write(self.root, "pkg/api/AGENTS.md", "# api\n")
        write(self.root, "node_modules/dep/AGENTS.md", "# dep\n")
        write(self.root, "skill/templates/AGENTS.md", "# {{name}}\n")
        _, findings = self.levels(GOOD_AGENTS)
        hits = [m for _, m in findings if "never loads" in m]
        self.assertEqual(len(hits), 1)
        self.assertIn("add pkg/api/CLAUDE.md", hits[0])
        write(self.root, "pkg/api/CLAUDE.md", "@AGENTS.md\n")
        self.assertEqual(self.levels(GOOD_AGENTS)[1], [])

    def test_directory_tree_warns(self):
        tree = "```\nsrc/\n├── api/\n├── web/\n└── db/\n```\n"
        _, findings = self.levels(GOOD_AGENTS + tree)
        self.assertTrue(any(l == "warn" and "directory tree (3 lines)" in m for l, m in findings))

    def test_generic_advice_and_shouting_are_info_only(self):
        text = GOOD_AGENTS + "- Write clean code.\n- IMPORTANT: you MUST lint. NEVER skip it.\n- Run `MUST_PASS=1 npm test`\n"
        code, findings = self.levels(text, "--strict")
        self.assertEqual(code, 0, "info findings never fail a build")
        self.assertTrue(any(l == "info" and "generic advice 'clean code'" in m for l, m in findings))
        self.assertTrue(any(l == "info" and m.startswith("3 all-caps") for l, m in findings))

    def test_template_is_flagged_until_filled(self):
        tmpl = (SCRIPTS.parent / "templates" / "AGENTS.md").read_text(encoding="utf-8")
        _, findings = self.levels(tmpl)
        self.assertTrue(any("placeholder" in m for _, m in findings))


if __name__ == "__main__":
    unittest.main()
