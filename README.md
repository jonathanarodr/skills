# skills

A collection of agent skills for everyday engineering work. Each skill is a self-contained folder that works as-is or adapted, installed as a Claude Code plugin, linked from a checkout or copied into an agent's skills directory.

## Skills

| Skill | Description |
|---|---|
| [skill-doctor](skills/skill-doctor/README.md) | Checks whether an agent skill is well formed before you publish or share it: frontmatter, naming, size, links, context cost and overlap with other skills. |
| [split-prs](skills/split-prs/SKILL.md) | Splits a large branch, PR or pile of uncommitted changes into small PRs that each map to one reviewer group, using GitHub `CODEOWNERS`. Proposes the split and waits for approval before touching git, and backs up all work (untracked files included) first. |

## Installation

### Claude Code: plugin (recommended)

```bash
claude plugin marketplace add jonathanarodr/skills
claude plugin install jonathanarodr-skills@jonathanarodr
```

On Claude Code 2.1.275 or later, one step does both: `/plugin install jonathanarodr-skills --marketplace jonathanarodr/skills`. The plugin installs every skill in this repo and picks up new versions with `claude plugin update jonathanarodr-skills`. Its skills are listed under the plugin name, for example `jonathanarodr-skills:split-prs`.

### Local checkout: symlinks (for working on the skills)

```bash
git clone https://github.com/jonathanarodr/skills.git
cd skills
scripts/symlink.sh                       # every skill, for Claude Code
scripts/symlink.sh split-prs             # only the skills you name
scripts/symlink.sh -a codex              # another agent
scripts/symlink.sh -a claude-code,codex  # several, or -a all
```

| Agent (`-a`) | Directory |
|---|---|
| `claude-code` (default) | `~/.claude/skills` |
| `codex` | `~/.agents/skills` (also read by other harnesses that follow Agent Skills) |

Each skill is linked, not copied, so a `git pull` or a local edit shows up in the next session. The script never removes a real folder that is already there: it warns and skips it. `scripts/symlink.sh --remove` (with the same `-a`) takes the links away again; `--list` shows the agents and `--help` the options. Use either the plugin or the symlinks for Claude Code, not both, or each skill is listed twice.

### Other harnesses: copy

Copy the skill folder into the harness's skills directory, for example:

```bash
cp -R skills/<skill> ~/.agents/skills/
```

The skill is picked up in the next session.

## Conventions

- Each skill is a folder under `skills/` containing a `SKILL.md` at its root. The folder name must equal the `name` field. A new skill also goes in the `skills` list of `.claude-plugin/plugin.json`; bump `version` there and in `.claude-plugin/marketplace.json` on each release.
- Tests live in each skill's `evals/` folder. Unit tests run locally at no cost. Tests that run the agent consume subscription quota or API credits.
- Generated reports (`evals/results/`) are not versioned.
- Evals are repo tooling, not part of a skill: skills stay harness-neutral, while the eval runners are Claude Code tools (`claude plugin eval`, the skill-creator trigger loop).
- Behaviour evals start their own `claude` processes, which use the CLI's stored sign-in, not the Claude desktop app's. Before running them, `claude auth status` must show the same organization (the one with your subscription) in `orgId` and `storedLoginOrganizationUuid`. If they differ, every run fails with a misleading "can't use your Claude subscription, usually because a payment is past due". Fix: `claude auth logout`, then `claude auth login --claudeai` and pick the right organization. For CI, use `claude setup-token` and pass the token as the `CLAUDE_CODE_OAUTH_TOKEN` secret.

## Contributing

Open an issue or a pull request. For a new skill, follow the layout of `skills/skill-doctor` and run `skill-doctor` against it before submitting.

## License

Released under the [MIT License](LICENSE).
