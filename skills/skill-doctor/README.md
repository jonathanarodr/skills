# skill-doctor

Validates agent skills (folders containing a `SKILL.md`) and proposes fixes before you publish or share them.

It never changes anything without confirmation: it diagnoses first, asks, and only then applies the fixes you approve.

It is inspired by the `/skill-doctor` command in Claude Code. That command reports which skills you rarely use and how much context they cost; today that view lives in `/plugin stats` and in Check 1 of `/doctor`. This skill focuses on whether each skill is well formed. Usage analysis (skills that are never invoked) is still available through the Claude Code adapter.

## What it checks

| Check | What it verifies | Severity |
|---|---|---|
| C0 | `SKILL.md` exists and its YAML frontmatter parses | error |
| C1 | `name` is valid and matches the folder name | error |
| C2 | `description` is present, at most 1024 characters, in the third person, and says when to use the skill | error / warning |
| C3 | Description quality (judgment, guided by `references/description-guide.md`) | warning |
| C4 | Body is under 500 lines | warning |
| C5 | Relative links resolve and references are not nested more than one level | error / warning |
| C6 | Scripts mentioned in the skill exist | error |
| C7 | Non-standard frontmatter keys | info |
| C8 | Two skills have descriptions similar enough to trigger on the same request | warning |
| C9 | Absolute paths or harness-specific tool names in the portable core | warning |
| C10 | Skills that are never used (adapter required) | info |
| C11 | `name` or `description` spans several lines (`>-`, `|` or wrapped), which simple parsers misread | warning |

The full rules and their sources are in `references/spec.md` and `references/checks.md`.

## Usage

Run these commands from this folder. All scripts use only the Python 3.9+ standard library.

```bash
# structure of one skill or a directory of skills
python3 scripts/lint_structure.py ~/.claude/skills

# context cost (estimated tokens = characters / 4)
python3 scripts/estimate_tokens.py ~/.claude/skills

# descriptions that overlap
python3 scripts/find_overlap.py ~/.claude/skills --threshold 0.35

# real usage in Claude Code (reads only counters and session counts)
python3 scripts/adapters/claude_code_usage.py --sessions 50
```

Add `--json` to any of them for structured output. `lint_structure.py` exits with code 1 when it finds an error, so it can run in CI.

Folders named `fixtures` are skipped by default. Pass `--include-fixtures` to lint the test cases themselves.

## Tests

### Layer 1: unit tests (free, CI-safe)

```bash
python3 -m unittest discover -s evals/unit -v
```

There are 24 tests. They check that each fixture produces exactly its known defect, that the frontmatter parser handles edge cases, that the adapter merges names without leaking secrets, and that skill-doctor passes its own validation.

Fixtures live in `evals/fixtures/` and in `evals/cases/<case>/fixtures/`. Each one has a single known defect.

### Layer 2: triggering (manual, cheap)

`evals/triggers.json` contains 10 requests that should trigger the skill and 10 near-misses that should not. Use it with the `run_loop` script from `skill-creator` to measure and tune the description. See `evals/README.md`.

### Layer 3: behaviour (uses quota)

Five cases in `evals/cases/` run the agent for real, with and without the skill, and compare the answers.

```bash
claude plugin eval . --runs 1 --max-cost-usd 2 --no-publish --trust-plugin --allow-tools Bash Edit Write
```

Each run starts a separate Claude Code session with your own credentials, so it consumes subscription quota (or is billed, if you use an API key).

Security note: `--trust-plugin` skips the trust prompt, and `--allow-tools Bash Edit Write` lets the agent run commands and edit files as your user. Run layer 3 only on fixtures and cases in this repository, not on skills you have not reviewed.

## Safety

- The scripts make no network calls, run no shell commands, and never write files. They only read.
- Symlinks that point outside a skill folder are not followed. The linter reports them instead of reading the target.
- Terminal output escapes control characters from skill content.
- Only two keys are read from `~/.claude.json` (`skillUsage`, `pluginUsage`); transcripts are counted, never printed.

**Current status:** no valid scores yet. The first attempts failed on case-format issues (now fixed) and on the subscription weekly limit. Reports are written to `evals/results/`, which is not versioned.

## Layout

```
skill-doctor/
├── SKILL.md              # instructions loaded when the skill triggers
├── references/           # rules, checks, description guide, report format
│   └── adapters/         # claude-code.md, generic.md
├── scripts/              # lint_structure, estimate_tokens, find_overlap
│   ├── _common.py        # frontmatter parser and skill discovery
│   └── adapters/         # claude_code_usage.py
└── evals/
    ├── unit/             # layer 1
    ├── fixtures/         # skills with known defects
    ├── triggers.json     # layer 2
    └── cases/            # layer 3, each case with its own fixture
```

## Adding another harness

Create `references/adapters/<harness>.md` and `scripts/adapters/<harness>_usage.py`. The script must print the same JSON shape as `claude_code_usage.py`. The core checks do not change.
