#!/usr/bin/env python3
"""Structural lint for Agent Skills (checks C0-C2, C4-C7, C9, C11).

Usage: lint_structure.py <skill-or-dir> [--json] [--include-fixtures]
Exit code: 1 if any error was found, else 0.
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    Finding, find_skills, inside, parse_frontmatter, read_inside, rel, emit, safe,
)

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESERVED = ("anthropic", "claude")
STANDARD_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
MAX_NAME = 64
MAX_DESC = 1024
MAX_COMPAT = 500
MAX_BODY_LINES = 500
TOC_THRESHOLD = 100
WHEN_RE = re.compile(
    r"\b(use (it |this )?(when|for|if|whenever|to)|when (the )?user|trigger|invoke)\b", re.I)
FIRST_SECOND_RE = re.compile(r"^\s*(i|i'm|i am|we|you|you can|this skill lets you)\b", re.I)
XML_RE = re.compile(r"<[A-Za-z/][^>]*>")
MD_LINK_RE = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
IMG_LINK_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
TICK_PATH_RE = re.compile(r"`((?:scripts|references|assets)/[^`\s]+)`")
ABS_PATH_RE = re.compile(r"(?<![\w.])(/Users/[^\s`)'\"]+|/home/[^\s`)'\"]+|[A-Za-z]:\\\\Users\\\\[^\s`]+|~/[^\s`)'\"]+)")  # skill-doctor: ignore
HARNESS_TOOL_RE = re.compile(r"\bmcp__[A-Za-z0-9_-]+")


def _strip_code_blocks(text):
    """Blank out fenced code blocks, keeping line numbers stable."""
    out, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return out


def _is_external(target):
    return bool(re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I)) or target.startswith("#")


def _portable_files(skill_dir):
    """SKILL.md plus references/scripts outside the adapters/ subfolders."""
    files = [os.path.join(skill_dir, "SKILL.md")]
    for sub in ("references", "scripts"):
        base = os.path.join(skill_dir, sub)
        for root, dirs, names in os.walk(base):
            dirs[:] = [d for d in dirs if d != "adapters" and d != "__pycache__"]
            for n in sorted(names):
                if n.endswith((".md", ".py", ".sh", ".js", ".ts", ".txt")):
                    files.append(os.path.join(root, n))
    return files


def lint_skill(skill_dir):
    findings = []
    folder = os.path.basename(os.path.normpath(skill_dir))
    skill_md = os.path.join(skill_dir, "SKILL.md")

    def add(check, sev, msg, path=skill_md, line=0, fix=""):
        findings.append(Finding(folder, check, sev, msg, rel(path, skill_dir), line, fix))

    # C0 - file and frontmatter
    if "SKILL.md" not in os.listdir(skill_dir):  # exact case, even on case-insensitive disks
        names = [n for n in os.listdir(skill_dir) if n.lower() == "skill.md"]
        add("C0", "error", "SKILL.md missing" + (" (found %s; name is case-sensitive)" % names[0] if names else ""),
            fix="rename to SKILL.md" if names else "add a SKILL.md")
        return findings
    text = read_inside(skill_dir, skill_md)
    if text is None:
        add("C0", "error", "SKILL.md resolves outside the skill folder (symlink); not read",
            fix="replace the symlink with a real file")
        return findings
    fm = parse_frontmatter(text)
    if fm.error:
        add("C0", "error", "frontmatter does not parse: %s" % fm.error, line=fm.error_line,
            fix="fix the YAML; many harnesses drop every field when it fails to parse")
        return findings

    name = fm.fields.get("name")
    desc = fm.fields.get("description")

    # C1 - name
    if not name:
        add("C1", "error", "'name' is missing", line=1, fix="add name: %s" % folder)
    elif not isinstance(name, str):
        add("C1", "error", "'name' must be a string", line=fm.lines.get("name", 0))
    else:
        ln = fm.lines.get("name", 0)
        if len(name) > MAX_NAME:
            add("C1", "error", "'name' has %d chars (max %d)" % (len(name), MAX_NAME), line=ln)
        if not NAME_RE.match(name):
            add("C1", "error", "'name' %r must be lowercase letters, digits and single hyphens" % name,
                line=ln, fix="name: %s" % re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-"))
        if name != folder:
            add("C1", "error", "'name' %r does not match folder %r" % (name, folder), line=ln,
                fix="rename the folder or set name: %s" % folder)
        for word in RESERVED:
            if word in name:
                add("C1", "warning", "'name' contains reserved word %r (rejected by Claude platforms)" % word, line=ln)

    # C2 - description
    if desc is None or desc == "":
        add("C2", "error", "'description' is missing or empty", line=1,
            fix="add a description saying what the skill does and when to use it")
    elif not isinstance(desc, str):
        add("C2", "error", "'description' must be a string", line=fm.lines.get("description", 0))
    else:
        ln = fm.lines.get("description", 0)
        if len(desc) > MAX_DESC:
            add("C2", "error", "'description' has %d chars (max %d)" % (len(desc), MAX_DESC), line=ln,
                fix="move workflow detail into the body")
        if XML_RE.search(desc):
            add("C2", "error", "'description' contains XML/HTML tags", line=ln)
        if FIRST_SECOND_RE.search(desc):
            add("C2", "warning", "'description' is not in third person", line=ln,
                fix="start with a verb: 'Validates...', 'Generates...'")
        if not WHEN_RE.search(desc):
            add("C2", "warning", "'description' does not say when to use the skill", line=ln,
                fix="add 'Use when ...' with the situations that should trigger it")

    compat = fm.fields.get("compatibility")
    if isinstance(compat, str) and len(compat) > MAX_COMPAT:
        add("C2", "warning", "'compatibility' has %d chars (max %d)" % (len(compat), MAX_COMPAT),
            line=fm.lines.get("compatibility", 0))

    # C11 - name/description written over several lines
    for key in ("name", "description"):
        style = fm.styles.get(key)
        if not style:
            continue
        how = {"block-folded": "a YAML block scalar (>- or >)",
               "block-literal": "a YAML block scalar (| or |-)",
               "wrapped": "a plain value wrapped over several lines"}[style]
        add("C11", "warning",
            "'%s' is written as %s; simple frontmatter parsers read it as a literal %r or only its first line, "
            "so the skill may never trigger" % (key, how, ">-" if style == "block-folded" else "|" if style == "block-literal" else "first line"),
            line=fm.lines.get(key, 0),
            fix="write '%s' on one line (quote the whole value if it contains ': ')" % key)

    # C7 - non-standard keys
    extra = sorted(k for k in fm.fields if k not in STANDARD_KEYS)
    for k in extra:
        add("C7", "info", "non-standard frontmatter key %r (harness-specific; ignored elsewhere)" % k,
            line=fm.lines.get(k, 0))

    # C4 - body size
    body_lines = text.splitlines()[fm.body_start - 1:]
    if len(body_lines) > MAX_BODY_LINES:
        add("C4", "warning", "body has %d lines (keep under %d)" % (len(body_lines), MAX_BODY_LINES),
            line=fm.body_start, fix="move detail into references/ and link it from SKILL.md")

    # C5/C6 - links from SKILL.md
    lines = _strip_code_blocks(text)
    _check_links(skill_dir, skill_md, lines, add, from_reference=False)

    # references: nesting + TOC
    ref_dir = os.path.join(skill_dir, "references")
    for root, _dirs, names in os.walk(ref_dir):
        for n in sorted(names):
            if not n.endswith(".md"):
                continue
            p = os.path.join(root, n)
            rtext = read_inside(skill_dir, p)
            if rtext is None:
                add("C5", "warning", "reference resolves outside the skill folder (symlink); not read", path=p,
                    fix="replace the symlink with a real file")
                continue
            rlines = rtext.splitlines()
            if len(rlines) > TOC_THRESHOLD and not re.search(r"(?im)^#+\s*(contents|table of contents|summary|index)\b", rtext):
                add("C4", "info", "reference has %d lines and no table of contents" % len(rlines), path=p,
                    fix="add a short contents list at the top so partial reads still find sections")
            _check_links(skill_dir, p, _strip_code_blocks(rtext), add, from_reference=True)

    # C9 - portability of the core (one finding per file and kind)
    for p in _portable_files(skill_dir):
        content = read_inside(skill_dir, p)
        if content is None:
            continue
        hits = {"path": [], "tool": []}
        for i, line in enumerate(_strip_code_blocks(content) if p.endswith(".md") else content.splitlines(), 1):
            if "skill-doctor: ignore" in line:
                continue
            m = ABS_PATH_RE.search(line)
            if m:
                hits["path"].append((i, m.group(1).rstrip(".,;:")))
            m = HARNESS_TOOL_RE.search(line)
            if m:
                hits["tool"].append((i, m.group(0)))
        for kind, label, fix in (
                ("path", "absolute or home path", "use a path relative to the skill, or move it to an adapter"),
                ("tool", "harness-specific tool name", "describe the capability, or move it to an adapter")):
            if hits[kind]:
                first_line, first = hits[kind][0]
                more = len(hits[kind]) - 1
                add("C9", "warning", "%s %r in portable core%s" % (
                    label, first, " (+%d more line%s)" % (more, "s" if more > 1 else "") if more else ""),
                    path=p, line=first_line, fix=fix)
    return findings


def _check_links(skill_dir, src, lines, add, from_reference):
    src_dir = os.path.dirname(src)
    ref_root = os.path.join(skill_dir, "references")
    seen = set()
    for i, line in enumerate(lines, 1):
        prose = re.sub(r"`[^`]*`", "", line)  # links shown inside inline code are examples
        targets = [(m.group(1), "link") for m in MD_LINK_RE.finditer(prose)]
        targets += [(m.group(1), "image") for m in IMG_LINK_RE.finditer(prose)]
        targets += [(m.group(1), "tick") for m in TICK_PATH_RE.finditer(line)]
        for target, kind in targets:
            if _is_external(target):
                continue
            target = target.split("#", 1)[0]
            if not target or (target, i) in seen:
                continue
            seen.add((target, i))
            if "\\" in target:
                add("C5", "warning", "link %r uses backslashes" % target, path=src, line=i, fix="use forward slashes")
                continue
            if target.startswith("/"):
                add("C5", "error", "link %r is absolute" % target, path=src, line=i, fix="make it relative")
                continue
            # backtick paths are relative to the skill root; markdown links to the file
            base = skill_dir if kind == "tick" else src_dir
            resolved = os.path.normpath(os.path.join(base, target))
            if kind == "tick" and not os.path.exists(resolved):
                # a reference may also refer to skill-root paths in markdown style
                alt = os.path.normpath(os.path.join(src_dir, target))
                resolved = alt if os.path.exists(alt) else resolved
            if "*" in target or "<" in target or ("." not in target and "/" not in target):
                continue  # glob or placeholder such as (URL), not a concrete path
            if os.path.exists(resolved) and not inside(skill_dir, resolved):
                add("C5", "error", "link %r resolves outside the skill folder (symlink)" % target, path=src, line=i,
                    fix="point it at a file inside the skill, or copy the file in")
                continue
            if not os.path.exists(resolved):
                check = "C6" if target.startswith("scripts/") or "/scripts/" in target else "C5"
                add(check, "error", "%s %r points to a missing file" % ("script" if check == "C6" else "link", target),
                    path=src, line=i, fix="create it or fix the path")
                continue
            if from_reference and resolved.startswith(ref_root + os.sep) and resolved.endswith(".md") \
                    and os.path.normpath(resolved) != os.path.normpath(src):
                add("C5", "warning", "nested reference: links to %r" % rel(resolved, skill_dir), path=src, line=i,
                    fix="link it directly from SKILL.md instead (keep references one level deep)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--include-fixtures", action="store_true",
                    help="also lint skills inside folders named 'fixtures'")
    args = ap.parse_args(argv)
    if not os.path.isdir(args.target):
        print("not a directory: %s" % args.target, file=sys.stderr)
        return 2
    skills = find_skills(args.target, args.include_fixtures)
    findings = []
    for s in skills:
        findings.extend(lint_skill(s))
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in ("error", "warning", "info")}
    payload = {"target": os.path.abspath(args.target), "skills": [os.path.basename(s) for s in skills],
               "counts": counts, "findings": [f.to_dict() for f in findings]}

    def text(p):
        print("%d skills - %d errors, %d warnings, %d info" % (
            len(p["skills"]), counts["error"], counts["warning"], counts["info"]))
        for f in p["findings"]:
            loc = f["file"] + (":%d" % f["line"] if f["line"] else "")
            print("[%s] %s %s %s - %s" % (f["severity"].upper(), f["check"], safe(f["skill"]), safe(loc),
                                          safe(f["message"])))
            if f["fix"]:
                print("        fix: %s" % safe(f["fix"]))
        if not p["skills"]:
            print("no SKILL.md found under target")

    emit(payload, args.json, text)
    return 1 if counts["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
