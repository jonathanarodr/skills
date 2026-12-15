# Adapter: Claude Code

Use when running inside Claude Code. Adds check C10 (usage) and the locations
Claude Code loads skills from.

## Where skills live

| Scope | Path |
|---|---|
| Personal | `~/.claude/skills/<name>/SKILL.md` |
| Project | `.claude/skills/<name>/SKILL.md` |
| Plugin | `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/skills/<name>/SKILL.md` |

When the user says "check my skills" without a path, lint personal and project
scopes. Plugin skills are owned by their plugin: report, but propose disabling
the plugin rather than editing its files.

## Usage data (C10)

Run:

```bash
python3 scripts/adapters/claude_code_usage.py --json
```

Options: `--sessions N` (most recent transcripts to scan, default 50),
`--claude-home PATH` (default `~/.claude`), `--config PATH` (default
`~/.claude.json`).

It reads only:
- `skillUsage` and `pluginUsage` from `~/.claude.json` - lifetime counters since
  install (`usageCount`, `lastUsedAt`). Nothing else in that file, which also
  holds secrets.
- The N most recent `~/.claude/projects/*/*.jsonl` transcripts, counting `Skill`
  tool calls (`input.skill`) and `<command-name>/x</command-name>` slash
  invocations. Counts only; transcript text is never printed.

Reading the result:
- `uses_total` is lifetime. `uses_in_window` and `last_used` come from the scan.
- A nested skill may be recorded as `dir:name` or bare `name`; the script merges
  both.
- `pluginUsage.lastUsedAt` is seeded on install/enable, so for a plugin with
  `usageCount` 0 trust only the transcript count.

## Claude Code-specific frontmatter

These keys are valid in Claude Code and reported as info (C7) by the core:
`disable-model-invocation`, `user-invocable`, `argument-hint`, `model`,
`context`, `agent`, `hooks`, `when_to_use`, `version`. Do not propose removing
them for a skill that only targets Claude Code.

## Disabling an unused skill

Prefer reversible moves: for a personal skill, move the folder out of
`~/.claude/skills/`; for a plugin, disable the plugin. Ask before either.

Quote every path and end options with `--`, so a folder name cannot inject
commands or flags:

```bash
mv -- "$HOME/.claude/skills/<name>" "$HOME/.claude/skills-disabled/<name>"
```

`<name>` must be the exact folder name the user confirmed. If it contains
quotes, `$`, backticks, `;` or control characters, refuse and report it.
