# Checks

| ID | Check | Done by | Severity |
|---|---|---|---|
| C0 | `SKILL.md` exists, frontmatter present and parseable | `lint_structure.py` | error |
| C1 | `name` format, length, matches folder, reserved words | `lint_structure.py` | error / warning |
| C2 | `description` present, length, no XML, person, has a "when" | `lint_structure.py` | error / warning |
| C3 | description quality: specific, triggers, near-miss boundaries | you, with `description-guide.md` | warning |
| C4 | body under 500 lines; long references have a table of contents | `lint_structure.py` | warning / info |
| C5 | relative links resolve; references one level deep | `lint_structure.py` | error / warning |
| C6 | scripts mentioned in the body exist | `lint_structure.py` | error |
| C7 | non-standard frontmatter keys | `lint_structure.py` | info |
| C8 | two skills whose descriptions overlap enough to misfire | `find_overlap.py` + you | warning |
| C9 | absolute paths, home paths, harness tool names in the core | `lint_structure.py` | warning |
| C10 | skill never or rarely used | adapter | info |
| C11 | `name` or `description` written over several lines (`>-`, `|`, wrapped) | `lint_structure.py` | warning |

## Severity

- **error** - the skill will not load, loads wrong, or points at missing files.
- **warning** - loads, but triggers badly, costs too much, or breaks elsewhere.
- **info** - worth knowing, no action required.

## Notes per check

**C2 "when" heuristic.** The script looks for phrases like "use when", "use for",
"use this", "trigger". Missing means warning, not error: grade it properly in C3.

**C5 nesting.** A link from one file in references/ to another file in references/ is flagged.
Links from references to `scripts/` or `assets/` are fine.

**C8 overlap.** The script scores word overlap (Jaccard over content words,
default threshold 0.35). High score is a hint, not a verdict: read both
descriptions and decide whether a user request could plausibly pick the wrong
one. Fix by sharpening each description's boundary ("not for X, use Y").

**C9 scope.** Lines containing `skill-doctor: ignore` are skipped. Only the portable core is checked: `SKILL.md`, `references/`
outside `references/adapters/`, and `scripts/` outside `scripts/adapters/`.

**C10 data.** Usage numbers come only from an adapter. Report lifetime totals as
"since install" and window activity separately; never mix them.

**C11 single-line frontmatter.** A block scalar (`description: >-`) or a plain value wrapped over
indented lines is valid YAML, but simple parsers (listing scripts, validators, some harnesses)
read only `key: value` on one line. They see `>-` or the first line, and the skill never matches.
Most published skills keep `name` and `description` on one line. Fix: join the lines; quote the
whole value only if it contains `: ` or ` #`. Only `name` and `description` are checked: they
are the fields every harness reads.
