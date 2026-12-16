# Rules enforced

Based on the open Agent Skills format and Anthropic's skill authoring best
practices. Harness-specific rules live in `adapters/`, not here.

## Folder

- A skill is a directory containing `SKILL.md` (exact case).
- Optional siblings: `scripts/` (executable code), `references/` (docs loaded on
  demand), `assets/` (templates and files used in output). Other names work but
  are unconventional.

## Frontmatter

YAML between two `---` lines at the very top of `SKILL.md`.

| Field | Required | Rule |
|---|---|---|
| `name` | yes | 1-64 chars, lowercase letters, digits and hyphens; no leading, trailing or doubled hyphen; equals the folder name |
| `description` | yes | 1-1024 chars, no XML tags, says what the skill does **and** when to use it, third person |
| `license` | no | license name or bundled file |
| `compatibility` | no | up to 500 chars, environment requirements |
| `metadata` | no | string key/value map |
| `allowed-tools` | no | tools pre-approved for the skill (experimental, support varies) |

`name` and `description` stay on one line: block scalars (`>-`, `|`) and wrapped values are valid
YAML but not read by every parser (warning).

Any other key is reported as info: it may be meaningful to one harness and
ignored by the rest. A frontmatter block that fails to parse is an error: many
harnesses then drop every field and fall back to the folder name.

Names containing the reserved words `anthropic` or `claude` are rejected by
Claude platforms (warning).

## Body

- Under 500 lines. Move detail to `references/` and say when to read each file.
- References one level deep: `SKILL.md` links to them; they do not link to other
  references. Agents often preview nested files partially.
- Reference files over ~100 lines should start with a table of contents (info).
- Relative links only, forward slashes, and every linked file must exist.
- No absolute or home-directory paths, no harness-specific tool names in the
  portable core (move those to an adapter).

## Progressive disclosure, why it matters

1. `name` + `description` of every installed skill are always in context.
2. The `SKILL.md` body loads when the skill triggers.
3. Files under `references/`, `scripts/`, `assets/` load only when read.

So the description is the most expensive and most important text: it is paid
for in every session and it alone decides whether the skill triggers.
