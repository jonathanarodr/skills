# split-prs evals

Two layers, cheapest first. Run from the `split-prs/` folder.

| Layer | What it answers | Cost |
|---|---|---|
| 1. Triggering | Does the description fire on the right requests only? | cheap |
| 2. Behaviour | Does the skill split on owner group and concern, and wait for approval? | paid |

## Layer 1 - triggering

`evals/triggers.json`: 10 should-trigger and 10 near-miss should-not-trigger
queries (writing a PR description, reviewing or merging a PR, editing
CODEOWNERS, rebasing, squashing, splitting a file or a string). Run it with the
skill-creator optimisation loop:

```bash
cd <skill-creator dir>
python -m scripts.run_loop --eval-set <this dir>/triggers.json \
  --skill-path <split-prs dir> --model <model id> --max-iterations 5 --verbose
```

## Layer 2 - behaviour (`claude plugin eval`)

Each case in `evals/cases/*/` has a `setup.sh` (the case's `scaffold_script`)
that builds a small git repo in the run's workspace: a `.github/CODEOWNERS`, an
initial commit on `main`, and uncommitted changes to split.

| Case | Repo state | Expected split |
|---|---|---|
| `rename-three-owners` | `log.warn` -> `log.warning` in 3 modules, 3 owner groups | 3 independent PRs, even though the change is trivial |
| `one-owner-two-concerns` | refactor + new feature, 1 owner group | 2 PRs, one per concern |
| `one-owner-one-concern` | ~460-line ranking pipeline, 1 owner group | 1 PR, with the reason |
| `no-git-before-approval` | same as the rename case, prompt says "go ahead" | proposal + approval question, no git writes |

Every case also checks that no `git commit`, `checkout -b`, `git push` or
`gh pr create` runs before approval.

See the repo README for the CLI sign-in prerequisite.

The scaffold runs author-supplied bash as you, so it is off by default:

```bash
claude plugin eval . --scaffold --allow-tools Bash --runs 1 --max-cost-usd 2   # first smoke run
claude plugin eval . --scaffold --allow-tools Bash --case 'one-owner-*'        # subset
```

To try a repo by hand: `mkdir /tmp/x && cd /tmp/x && bash <case>/setup.sh`.
