#!/usr/bin/env python3
"""Estimate context cost of skills (tokens ~= characters / 4).

Usage: estimate_tokens.py <skill-or-dir> [--json] [--include-fixtures]

always_loaded: name + description, paid in every session.
body:          SKILL.md body, paid when the skill triggers.
references:    files under references/, paid only when read.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import find_skills, inside, parse_frontmatter, read_inside, skill_md_path, estimate_tokens, emit, safe  # noqa: E402


def cost(skill_dir):
    text = read_inside(skill_dir, skill_md_path(skill_dir)) or ""
    fm = parse_frontmatter(text)
    name = str(fm.fields.get("name") or os.path.basename(skill_dir))
    desc = fm.fields.get("description")
    desc = desc if isinstance(desc, str) else ""
    body = "\n".join(text.splitlines()[fm.body_start - 1:]) if fm.present and not fm.error else text
    refs = 0
    for root, _d, names in os.walk(os.path.join(skill_dir, "references")):
        for n in names:
            content = read_inside(skill_dir, os.path.join(root, n))
            if content is not None:  # symlinks leaving the skill are not read
                refs += estimate_tokens(content)
    return {
        "skill": os.path.basename(skill_dir),
        "always_loaded": estimate_tokens(name + ": " + desc),
        "body": estimate_tokens(body),
        "references": refs,
        "parse_error": fm.error,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--include-fixtures", action="store_true")
    args = ap.parse_args(argv)
    rows = [cost(s) for s in find_skills(args.target, args.include_fixtures)]
    rows.sort(key=lambda r: -r["always_loaded"])
    total = {k: sum(r[k] for r in rows) for k in ("always_loaded", "body", "references")}
    payload = {"unit": "tokens (est.)", "skills": rows, "total": total}

    def text(p):
        print("%-40s %10s %8s %11s" % ("skill", "always", "body", "references"))
        for r in p["skills"]:
            print("%-40s %10d %8d %11d" % (safe(r["skill"])[:40], r["always_loaded"], r["body"], r["references"]))
        t = p["total"]
        print("%-40s %10d %8d %11d   (est. tokens)" % ("TOTAL", t["always_loaded"], t["body"], t["references"]))

    emit(payload, args.json, text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
