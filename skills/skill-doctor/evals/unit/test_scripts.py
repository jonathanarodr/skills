"""Layer 1: deterministic tests for the skill-doctor scripts.

Run from the skill root:  python3 -m unittest discover -s evals/unit -v
Standard library only, no model calls; safe for CI.
"""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
EVALS = os.path.join(ROOT, "evals")


def fixture(name):
    """Fixtures live in evals/fixtures/ or, when a plugin-eval case mounts them,
    in evals/cases/<case>/fixtures/ (add_dirs must stay inside the case)."""
    for root, dirs, _files in os.walk(EVALS):
        if os.path.basename(root) == "fixtures" and name in dirs:
            return os.path.join(root, name)
    raise FileNotFoundError(name)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "adapters"))

import lint_structure  # noqa: E402
import estimate_tokens  # noqa: E402
import find_overlap  # noqa: E402
import claude_code_usage  # noqa: E402
from _common import parse_frontmatter  # noqa: E402


def run_json(module, *args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = module.main(list(args) + ["--json"])
    return code, json.loads(buf.getvalue())


def lint(name):
    return run_json(lint_structure, fixture(name), "--include-fixtures")


def checks(payload, severity=None):
    return {(f["check"], f["severity"]) for f in payload["findings"]
            if severity is None or f["severity"] == severity}


class StructureFixtures(unittest.TestCase):
    """Each fixture has one known defect; the linter must find exactly that."""

    def test_valid_skill_is_clean(self):
        code, p = lint("valid-skill")
        self.assertEqual(code, 0)
        self.assertEqual(p["findings"], [])

    def test_bad_frontmatter_is_error(self):
        code, p = lint("bad-frontmatter")
        self.assertEqual(code, 1)
        self.assertIn(("C0", "error"), checks(p))
        self.assertIn('": "', p["findings"][0]["message"])

    def test_name_mismatch(self):
        code, p = lint("name-mismatch")
        self.assertEqual(code, 1)
        self.assertEqual(checks(p), {("C1", "error")})

    def test_broken_link_and_missing_script(self):
        code, p = lint("broken-link")
        self.assertEqual(code, 1)
        self.assertEqual(checks(p), {("C5", "error"), ("C6", "error")})

    def test_oversized_body_warns(self):
        code, p = lint("oversized-body")
        self.assertEqual(code, 0)
        self.assertEqual(checks(p), {("C4", "warning")})

    def test_block_scalar_description_warns(self):
        code, p = lint("block-description")
        self.assertEqual(code, 0)
        self.assertEqual(checks(p), {("C11", "warning")})
        self.assertIn("description", p["findings"][0]["message"])
        self.assertEqual(p["findings"][0]["line"], 3)

    def test_wrapped_description_warns(self):
        code, p = lint("wrapped-description")
        self.assertEqual(code, 0)
        self.assertEqual(checks(p), {("C11", "warning")})

    def test_nested_reference_warns(self):
        _code, p = lint("nested-reference")
        self.assertEqual(checks(p), {("C5", "warning")})
        self.assertEqual(p["findings"][0]["file"], os.path.join("references", "naming.md"))

    def test_platform_specific_warns_twice(self):
        _code, p = lint("platform-specific")
        msgs = [f["message"] for f in p["findings"]]
        self.assertEqual(checks(p), {("C9", "warning")})
        self.assertTrue(any("/Users/" in m for m in msgs))  # fixture path may be edited
        self.assertTrue(any("mcp__slack" in m for m in msgs))

    def test_weak_description(self):
        _code, p = lint("weak-description")
        msgs = " ".join(f["message"] for f in p["findings"])
        self.assertIn("third person", msgs)
        self.assertIn("when to use", msgs)

    def test_wrong_case_filename(self):
        code, p = lint("wrong-case")
        self.assertEqual(code, 1)
        self.assertIn("case-sensitive", p["findings"][0]["message"])

    def test_fixtures_skipped_by_default(self):
        _code, p = run_json(lint_structure, ROOT)
        self.assertEqual(p["skills"], ["skill-doctor"])

    def test_skill_doctor_passes_its_own_lint(self):
        code, p = run_json(lint_structure, ROOT)
        self.assertEqual(code, 0, p["findings"])
        self.assertEqual(p["counts"]["warning"], 0, p["findings"])


class LinkEdgeCases(unittest.TestCase):
    def test_placeholders_and_inline_code_links_ignored(self):
        tmp = tempfile.mkdtemp()
        try:
            d = os.path.join(tmp, "edge")
            os.makedirs(d)
            with open(os.path.join(d, "SKILL.md"), "w") as fh:
                fh.write("---\nname: edge\ndescription: Edge cases. Use when testing.\n---\n"
                         "Cite as [Title](URL).\nExample: `- [Voice](voice.md)`\nReal: [gone](gone.md)\n")
            _c, p = run_json(lint_structure, d)
            msgs = [f["message"] for f in p["findings"]]
            self.assertEqual(len(msgs), 1, msgs)
            self.assertIn("gone.md", msgs[0])
        finally:
            shutil.rmtree(tmp)


class Frontmatter(unittest.TestCase):
    def parse(self, body):
        return parse_frontmatter("---\n" + body + "\n---\n# x\n")

    def test_quoted_colon_is_fine(self):
        fm = self.parse('name: a\ndescription: "Note: quoted. Use when x."')
        self.assertIsNone(fm.error)
        self.assertEqual(fm.fields["description"], "Note: quoted. Use when x.")

    def test_folded_block(self):
        fm = self.parse("name: a\ndescription: >\n  line one\n  line two")
        self.assertEqual(fm.fields["description"], "line one line two")

    def test_multiline_plain(self):
        fm = self.parse("name: a\ndescription: first part\n  second part")
        self.assertEqual(fm.fields["description"], "first part second part")

    def test_style_is_recorded_only_for_multiline_values(self):
        fm = self.parse("name: a\ndescription: >-\n  x\n  y\nlicense: |\n  MIT")
        self.assertEqual(fm.styles, {"description": "block-folded", "license": "block-literal"})
        fm = self.parse("name: a\ndescription: first\n  second")
        self.assertEqual(fm.styles, {"description": "wrapped"})
        fm = self.parse('name: a\ndescription: "one line. Use when x."')
        self.assertEqual(fm.styles, {})

    def test_metadata_map(self):
        fm = self.parse("name: a\nmetadata:\n  author: me\n  version: \"1.0\"")
        self.assertEqual(fm.fields["metadata"], {"author": "me", "version": "1.0"})

    def test_duplicate_key(self):
        self.assertIn("duplicate", self.parse("name: a\nname: b").error)

    def test_unclosed(self):
        fm = parse_frontmatter("---\nname: a\n")
        self.assertIn("never closed", fm.error)

    def test_missing(self):
        self.assertIn("no frontmatter", parse_frontmatter("# just a body\n").error)


class TokensAndOverlap(unittest.TestCase):
    def test_estimate_splits_cost(self):
        _c, p = run_json(estimate_tokens, fixture("valid-skill"))
        row = p["skills"][0]
        self.assertGreater(row["always_loaded"], 0)
        self.assertGreater(row["body"], 0)
        self.assertGreater(row["references"], 0)

    def test_overlap_finds_the_pdf_pair_only(self):
        _c, p = run_json(find_overlap, fixture("overlap"), "--include-fixtures")
        pairs = {(x["a"], x["b"]) for x in p["pairs"]}
        self.assertEqual(pairs, {("pdf-form-completer", "pdf-form-filler")})


class ClaudeCodeAdapter(unittest.TestCase):
    """Synthetic home dir; never touches the real ~/.claude."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        proj = os.path.join(self.tmp, "home", "projects", "-p")
        os.makedirs(proj)
        lines = [
            {"type": "assistant", "timestamp": "2026-11-01T10:00:00Z",
             "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "team:deploy"}}]}},
            {"type": "user", "timestamp": "2026-11-02T10:00:00Z",
             "message": {"content": "<command-name>/deploy</command-name>"}},
            {"type": "user", "timestamp": "2026-11-03T10:00:00Z",
             "message": {"content": "<command-name>/$(rm -rf ~)</command-name>"}},
        ]
        with open(os.path.join(proj, "s.jsonl"), "w") as fh:
            fh.write("\n".join(json.dumps(l) for l in lines) + "\nnot json\n")
        self.cfg = os.path.join(self.tmp, "claude.json")
        with open(self.cfg, "w") as fh:
            json.dump({"skillUsage": {"deploy": {"usageCount": 7, "lastUsedAt": 1700000000000},
                                      "unused": {"usageCount": 0}},
                       "pluginUsage": {"p@m": {"usageCount": 0, "lastUsedAt": 1760000000000}},
                       "oauthAccount": {"secret": "must-not-leak"}}, fh)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_adapter(self):
        return run_json(claude_code_usage, "--claude-home", os.path.join(self.tmp, "home"),
                        "--config", self.cfg)

    def test_merges_qualified_and_bare_names(self):
        _c, p = self.run_adapter()
        rows = {r["name"]: r for r in p["skills"]}
        self.assertEqual(rows["deploy"]["uses_total"], 7)
        self.assertEqual(rows["deploy"]["uses_in_window"], 2)
        self.assertEqual(rows["unused"]["uses_in_window"], 0)

    def test_drops_suspicious_names_and_secrets(self):
        _c, p = self.run_adapter()
        dumped = json.dumps(p)
        self.assertNotIn("rm -rf", dumped)
        self.assertNotIn("must-not-leak", dumped)

    def test_seeded_plugin_timestamp_ignored(self):
        _c, p = self.run_adapter()
        self.assertIsNone(p["plugins"][0]["last_used"])


class SafetyGuards(unittest.TestCase):
    """Symlinks must not let the linter read files outside a skill folder, and
    untrusted text must not reach the terminal with raw control characters."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.outside = os.path.join(self.tmp, "outside")
        os.makedirs(self.outside)
        self.secret = os.path.join(self.outside, "secret.txt")
        with open(self.secret, "w") as fh:
            fh.write("SECRET_MARKER /Users/nobody/private/key.pem\n")
        self.skill = os.path.join(self.tmp, "skill")
        os.makedirs(os.path.join(self.skill, "references"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write_skill(self, description="Test skill. Use when testing."):
        with open(os.path.join(self.skill, "SKILL.md"), "w") as fh:
            fh.write("---\nname: skill\ndescription: %s\n---\n# body\n" % description)

    def test_reference_symlink_outside_is_not_read(self):
        self.write_skill()
        os.symlink(self.secret, os.path.join(self.skill, "references", "leak.md"))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = lint_structure.main([self.skill, "--json"])
        self.assertNotIn("SECRET_MARKER", buf.getvalue())
        self.assertNotIn("/Users/nobody", buf.getvalue())
        findings = json.loads(buf.getvalue())["findings"]
        self.assertTrue(any("outside the skill folder" in f["message"] for f in findings))
        self.assertEqual(code, 0)  # unlinked reference symlink: warning only

    def test_skill_md_symlink_outside_is_refused(self):
        outside_skill = os.path.join(self.outside, "SKILL.md")
        with open(outside_skill, "w") as fh:
            fh.write("---\nname: skill\ndescription: x. Use when y.\n---\n")
        os.symlink(outside_skill, os.path.join(self.skill, "SKILL.md"))
        _code, p = run_json(lint_structure, self.skill)
        self.assertEqual(p["findings"][0]["check"], "C0")
        self.assertIn("outside the skill folder", p["findings"][0]["message"])

    def test_token_estimate_ignores_outside_symlink(self):
        self.write_skill()
        os.symlink(self.secret, os.path.join(self.skill, "references", "leak.md"))
        _c, p = run_json(estimate_tokens, self.skill)
        self.assertEqual(p["skills"][0]["references"], 0)

    def test_control_characters_are_escaped_in_text_output(self):
        self.write_skill(description="Bad \x1b[2J clear screen. Use when testing.")
        buf = io.StringIO()
        with redirect_stdout(buf):
            lint_structure.main([self.skill])
        out = buf.getvalue()
        self.assertNotIn("\x1b", out)


if __name__ == "__main__":
    unittest.main()
