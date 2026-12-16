# skills

A collection of agent skills for everyday engineering work. Each skill is a self-contained folder that can be copied into an agent's skills directory and used as-is or adapted.

## Skills

| Skill | Description |
|---|---|
| [skill-doctor](skills/skill-doctor/README.md) | Checks whether an agent skill is well formed before you publish or share it: frontmatter, naming, size, links, context cost and overlap with other skills. |
| [split-prs](skills/split-prs/SKILL.md) | Splits a large branch, PR or pile of uncommitted changes into small PRs that each map to one reviewer group, using GitHub `CODEOWNERS`. Proposes the split and waits for approval before touching git, and backs up all work (untracked files included) first. |

## Installation

Copy the skill folder into your agent's skills directory. For Claude Code, replace `<skill>` with the folder name (for example `split-prs`):

```bash
# personal, available in every project
cp -R skills/<skill> ~/.claude/skills/

# or for a single project
cp -R skills/<skill> .claude/skills/
```

The skill is picked up in the next session.

## Conventions

- Each skill is a folder under `skills/` containing a `SKILL.md` at its root. The folder name must equal the `name` field.
- Tests live in each skill's `evals/` folder. Unit tests run locally at no cost. Tests that run the agent consume subscription quota or API credits.
- Generated reports (`evals/results/`) are not versioned.
- Evals are repo tooling, not part of a skill: skills stay harness-neutral, while the eval runners are Claude Code tools (`claude plugin eval`, the skill-creator trigger loop).
- Behaviour evals start their own `claude` processes, which use the CLI's stored sign-in, not the Claude desktop app's. Before running them, `claude auth status` must show the same organization (the one with your subscription) in `orgId` and `storedLoginOrganizationUuid`. If they differ, every run fails with a misleading "can't use your Claude subscription, usually because a payment is past due". Fix: `claude auth logout`, then `claude auth login --claudeai` and pick the right organization. For CI, use `claude setup-token` and pass the token as the `CLAUDE_CODE_OAUTH_TOKEN` secret.

## Contributing

Open an issue or a pull request. For a new skill, follow the layout of `skills/skill-doctor` and run `skill-doctor` against it before submitting.

## License

Released under the [MIT License](LICENSE).
