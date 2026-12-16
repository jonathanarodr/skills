"""Shared helpers: skill discovery, frontmatter parsing, findings.

Standard library only (Python 3.9+). The frontmatter parser handles the YAML
subset skills use in practice (scalars, quoted strings, block scalars, one level
of maps and lists) and reports the mistakes that break real parsers, such as an
unquoted value containing ": ".
"""

import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple

SKILL_FILE = "SKILL.md"
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}


@dataclass
class Finding:
    skill: str
    check: str
    severity: str  # error | warning | info
    message: str
    file: str = ""
    line: int = 0
    fix: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass
class Frontmatter:
    fields: Dict[str, object] = field(default_factory=dict)
    lines: Dict[str, int] = field(default_factory=dict)  # key -> 1-based line
    # key -> how the value spans lines: "block-folded" (>, >-), "block-literal" (|, |-)
    # or "wrapped" (plain scalar continued on indented lines). Single-line values are absent.
    styles: Dict[str, str] = field(default_factory=dict)
    body_start: int = 1  # 1-based line where the body starts
    error: Optional[str] = None
    error_line: int = 0
    present: bool = False
    raw: str = ""  # the frontmatter text, without delimiters


def _has_skill_file(names) -> bool:
    # any case, so a misnamed skill.md is found and then reported by C0
    return any(n.lower() == SKILL_FILE.lower() for n in names)


def skill_md_path(skill_dir: str) -> str:
    """Path of the skill file as it exists on disk (whatever its case)."""
    for n in sorted(os.listdir(skill_dir)):
        if n.lower() == SKILL_FILE.lower():
            return os.path.join(skill_dir, n)
    return os.path.join(skill_dir, SKILL_FILE)


def find_skills(target: str, include_nested_fixtures: bool = False) -> List[str]:
    """Return skill directories under target (target itself if it is one).

    Directories named `fixtures` are skipped unless asked, so a skill's own test
    fixtures are not linted as if they were installed skills.
    """
    target = os.path.abspath(target)
    if _has_skill_file(os.listdir(target)):
        return [target]
    found = []
    for root, dirs, files in os.walk(target):
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and not d.startswith(".")
            and (include_nested_fixtures or d != "fixtures")
        )
        if _has_skill_file(files):
            found.append(root)
            dirs[:] = []  # a skill's own subfolders are not separate skills
    return found


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def inside(root: str, path: str) -> bool:
    """True if path (after resolving symlinks) is root or lies under it."""
    real_root = os.path.realpath(root)
    real = os.path.realpath(path)
    return real == real_root or real.startswith(real_root + os.sep)


def read_inside(root: str, path: str) -> Optional[str]:
    """Read a skill file only if it resolves inside the skill folder.

    Symlinks pointing elsewhere are never followed, so a skill cannot make the
    linter read (and echo) files outside its own folder.
    """
    if not os.path.isfile(path) or not inside(root, path):
        return None
    return read_text(path)


_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def safe(value) -> str:
    """Make untrusted text printable: control characters become \\xNN escapes."""
    return _CONTROL_RE.sub(lambda m: "\\x%02x" % ord(m.group(0)), str(value))


def _unquote(value: str, lineno: int) -> Tuple[object, Optional[str]]:
    v = value.strip()
    if not v:
        return "", None
    if v[0] in "\"'":
        q = v[0]
        if len(v) < 2 or v[-1] != q:
            return None, "unterminated quoted string"
        inner = v[1:-1]
        if q == "'":
            return inner.replace("''", "'"), None
        try:
            return json.loads(v), None
        except ValueError:
            return inner, None
    if v.startswith("[") and v.endswith("]"):
        items = [i.strip().strip("\"'") for i in v[1:-1].split(",") if i.strip()]
        return items, None
    if v.startswith(("[", "{")):
        return None, "unterminated flow collection"
    if re.search(r":(\s|$)", v):
        return None, 'unquoted value contains ": " (quote the whole value)'
    if v.startswith(("&", "*", "!", "|", ">", "@", "`", "%")) and v[0] not in "|>":
        return None, "value starts with a reserved YAML character (quote it)"
    lowered = v.lower()
    if lowered in ("true", "false"):
        return lowered == "true", None
    if lowered in ("null", "~"):
        return None, None
    return v, None


def parse_frontmatter(text: str) -> Frontmatter:
    fm = Frontmatter()
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fm.error = "no frontmatter: SKILL.md must start with a '---' line"
        fm.error_line = 1
        return fm
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        fm.present = True
        fm.error = "frontmatter is never closed with a second '---' line"
        fm.error_line = 1
        return fm
    fm.present = True
    fm.body_start = end + 2
    block = lines[1:end]
    fm.raw = "\n".join(block)

    i = 0
    while i < len(block):
        lineno = i + 2  # 1-based, accounting for the opening ---
        line = block[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if "\t" in line[: len(line) - len(line.lstrip())]:
            fm.error, fm.error_line = "tab used for indentation", lineno
            return fm
        if line[0] == " ":
            fm.error, fm.error_line = "unexpected indentation", lineno
            return fm
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:(.*)$", line)
        if not m:
            fm.error, fm.error_line = "expected 'key: value'", lineno
            return fm
        key, rest = m.group(1), m.group(2)
        if key in fm.fields:
            fm.error, fm.error_line = "duplicate key '%s'" % key, lineno
            return fm
        fm.lines[key] = lineno
        rest_s = rest.strip()
        # collect indented continuation lines
        j = i + 1
        cont = []
        while j < len(block) and (not block[j].strip() or block[j].startswith((" ", "\t"))):
            cont.append(block[j])
            j += 1
        while cont and not cont[-1].strip():
            cont.pop()
        if rest_s in ("|", ">", "|-", ">-", "|+", ">+"):
            texts = [c.strip() for c in cont]
            if rest_s.startswith("|"):
                value = "\n".join(texts).strip("\n")
            else:
                value = " ".join(t for t in texts if t)
            fm.fields[key] = value
            fm.styles[key] = "block-literal" if rest_s.startswith("|") else "block-folded"
        elif rest_s == "" and cont:
            stripped = [c.strip() for c in cont if c.strip()]
            if all(s.startswith("- ") or s == "-" for s in stripped):
                fm.fields[key] = [s[1:].strip().strip("\"'") for s in stripped]
            else:
                sub = {}
                for k, c in enumerate(cont):
                    s = c.strip()
                    if not s or s.startswith("#"):
                        continue
                    mm = re.match(r"^([A-Za-z0-9_.-]+)\s*:(.*)$", s)
                    if not mm:
                        fm.error = "expected 'key: value' inside '%s'" % key
                        fm.error_line = lineno + 1 + k
                        return fm
                    val, err = _unquote(mm.group(2), lineno + 1 + k)
                    if err:
                        fm.error, fm.error_line = err, lineno + 1 + k
                        return fm
                    sub[mm.group(1)] = val
                fm.fields[key] = sub
        else:
            if cont and rest_s and rest_s[0] not in "\"'[{":
                # multi-line plain scalar: folded into one line
                rest_s = " ".join([rest_s] + [c.strip() for c in cont if c.strip()])
                fm.styles[key] = "wrapped"
            value, err = _unquote(rest_s, lineno)
            if err:
                fm.error, fm.error_line = err, lineno
                return fm
            fm.fields[key] = value
        i = j
    return fm


def estimate_tokens(text: str) -> int:
    return (len(text) + 3) // 4


def rel(path: str, base: str) -> str:
    try:
        return os.path.relpath(path, base)
    except ValueError:
        return path


def emit(payload, as_json: bool, text_fn) -> None:
    if as_json:
        json.dump(payload, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
    else:
        text_fn(payload)
