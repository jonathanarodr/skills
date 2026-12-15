# Report format

Use the user's language. Keep the lead short; details go below it.

```markdown
# Skill doctor: <target>

**<N> skills checked - <E> errors, <W> warnings, <I> info.**
<One or two sentences: the most important consequence, e.g. "2 skills will not
load at all; 3 skills compete for the same requests.">

## Errors
- **<skill>** (`<file>:<line>`) - <what breaks>. Fix: <exact change>.

## Warnings
- ...

## Context cost
| Skill | Always loaded (est.) | Body (est.) | References (est.) |
|---|---|---|---|

## Usage (only with an adapter)
| Skill | Uses since install | Used in last <window> | Last used |
|---|---|---|---|

## Proposed fixes
1. <group> - <files touched> - <effect>
```

Then ask the single confirmation question from the workflow.

Rules:
- Group fixes by kind (frontmatter fixes, link fixes, splitting oversized bodies,
  description rewrites, disabling unused skills), not by skill.
- Description rewrites are proposals: show old and new text side by side.
- Never quote secrets or long bodies; quote only the offending lines.
