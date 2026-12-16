# split-prs evals

`triggers.json`: 10 should-trigger and 10 near-miss should-not-trigger queries
(writing a PR description, reviewing or merging a PR, editing CODEOWNERS,
rebasing, squashing, splitting a file or a string). Run it with the
skill-creator optimisation loop:

```bash
cd <skill-creator dir>
python -m scripts.run_loop --eval-set <this dir>/triggers.json \
  --skill-path <split-prs dir> --model <model id> --max-iterations 5 --verbose
```

There are no behaviour cases: `claude plugin eval` runs `git` inside a sandbox
that blocks it on macOS, so a run can only grade the proposal text, not the
split itself.
