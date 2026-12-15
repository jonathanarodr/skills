# skills

A collection of agent skills for everyday engineering work. Each skill is a self-contained folder that can be copied into an agent's skills directory and used as-is or adapted.

## Skills

| Skill | Description |
|---|---|
| [skill-doctor](skills/skill-doctor/README.md) | Checks whether an agent skill is well formed before you publish or share it: frontmatter, naming, size, links, context cost and overlap with other skills. |

## Installation

Copy the skill folder into your agent's skills directory. For Claude Code:

```bash
# personal, available in every project
cp -R skills/skill-doctor ~/.claude/skills/

# or for a single project
cp -R skills/skill-doctor .claude/skills/
```

The skill is picked up in the next session.

## Conventions

- Each skill is a folder under `skills/` containing a `SKILL.md` at its root. The folder name must equal the `name` field.
- Tests live in each skill's `evals/` folder. Unit tests run locally at no cost. Tests that run the agent consume subscription quota or API credits.
- Generated reports (`evals/results/`) are not versioned.

## Contributing

Open an issue or a pull request. For a new skill, follow the layout of `skills/skill-doctor` and run `skill-doctor` against it before submitting.

## License

Released under the [MIT License](LICENSE).
