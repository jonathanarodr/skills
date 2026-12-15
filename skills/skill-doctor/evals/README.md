# skill-doctor evals

Three layers, cheapest first. Run from the `skill-doctor/` folder.

| Layer | What it answers | Command | Cost |
|---|---|---|---|
| 1. Unit | Do the scripts catch each known defect? | `python3 -m unittest discover -s evals/unit -v` | free, CI |
| 2. Triggering | Does the description fire on the right requests only? | see below | cheap |
| 3. Behaviour | With the skill, is the answer better than without it? | `claude plugin eval . --runs 1` | paid |

## Layer 1 - unit

`evals/unit/test_scripts.py` lints every folder in `evals/fixtures/` and
`evals/cases/*/fixtures/` (cases keep their own fixture inside the case folder,
because plugin eval's `add_dirs` cannot point outside it); each fixture has
exactly one known defect. Includes a self-lint (skill-doctor must pass its own
checks) and adapter tests on a synthetic `~/.claude` (never reads the real one).

## Layer 2 - triggering

`evals/triggers.json`: 10 should-trigger and 10 near-miss should-not-trigger
queries (new skill creation, code linting, CLAUDE.md review, install diagnosis,
description optimisation). Run it with the skill-creator optimisation loop:

```bash
cd <skill-creator dir>
python -m scripts.run_loop --eval-set <this dir>/triggers.json \
  --skill-path <skill-doctor dir> --model <model id> --max-iterations 5 --verbose
```

Each query runs 3 times; 60/40 train/test split; the best description is picked
by test score.

## Layer 3 - behaviour (`claude plugin eval`)

Cases in `evals/cases/*/case.yaml`. Each mounts one fixture with `add_dirs` and
grades with:
- `tool_used: Skill` (`arm: with-only`) - did the skill fire; not part of the score.
- `regex` - the report names the specific defect.
- `tool_used: Edit/Write max 0` - nothing edited before the user confirms.
- `llm` - diagnosis is right and nothing is invented.

```bash
claude plugin eval . --runs 1 --max-cost-usd 2      # first smoke run
claude plugin eval . --case 'detects-*'              # subset
claude plugin eval . --json results.json --trust-plugin --no-publish  # CI
```

Default `--ablation with-without` adds a no-skill baseline arm, so the report
shows how much the skill helps, not only whether the agent passes.
