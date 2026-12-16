---
name: split-prs
description: >-
  Splits a large branch, PR, or pile of uncommitted changes into small,
  reviewer-aligned PRs (independent or stacked), grouped by CODEOWNERS and
  concern. Use when the user asks to split, break up, or slice work into PRs,
  says a PR or diff is too big to review, or wants stacked PRs. Not for writing
  a single PR description or merging finished work.
---
# Split to PRs

Turn one pile of work into a few small PRs.

## Hard rules

- Do not create branches, commit, push, or open PRs until the user approves the split plan.
- Never discard user work. No destructive git commands (`reset --hard`, `clean -fdx`, branch deletion, force-push, history rewrite) without explicit approval.
- Always save a recoverable snapshot before moving work around. This often starts from dirty work on `main`, so do not assume there is already a safe branch.
- Stage only named files or hunks. No `git add .` / `git add -A` on the real index (the snapshot below uses a throwaway index).

## 1. Check the state

Compare the current work to the repo's default branch, including committed and uncommitted changes. Summarize the real slices you see, and use the chat history to recover intent.

Before proposing slices, map each touched path to its owners using GitHub's `CODEOWNERS` file. GitHub reads the first one it finds in `.github/CODEOWNERS`, then `CODEOWNERS` at the repo root, then `docs/CODEOWNERS`. Within that file the last matching pattern wins. Paths that share the same owner set form a natural reviewer boundary. If no `CODEOWNERS` file exists, fall back to splitting by concern (directory, module, feature).

## 2. Propose the split

Use judgment on detail. Usually PR titles are enough. Add a one-line scope note only when a title is unclear. Show a Mermaid diagram when there are multiple slices.

Optimize for reviewer-aligned PRs with minimal unrelated diff: split independent owners or concerns, keep tightly coupled changes together, and when stacking is necessary, order foundations before consumers.

Split on two axes, owner group and concern. Size alone never decides:

- Different owner groups get separate PRs, even for trivial or mechanical changes. A rename touching three owner groups becomes three PRs, so each team reviews and ships on its own pace.
- One owner group with several concerns (e.g. a refactor plus a new feature) gets one PR per concern.
- One owner group with a single concern stays one PR, however large. Say so and explain why instead of forcing a split.
- A `CODEOWNERS` line listing several owners is one owner group; do not split it per person.

Default to independent PRs off the default branch. Stack PRs only when the dependency is real.

Ask for approval before starting.

## 3. Execute the split

- If there is uncommitted work, save a recoverable snapshot without changing the working tree or the real index. It covers staged, unstaged and untracked files (ignored files stay out). `git stash create` is not enough: it skips untracked files.

  ```bash
  if [ -n "$(git status --porcelain)" ]; then
    TMP_INDEX=$(mktemp)
    cp "$(git rev-parse --git-path index)" "$TMP_INDEX"
    GIT_INDEX_FILE="$TMP_INDEX" git add -A   # throwaway index only
    TREE=$(GIT_INDEX_FILE="$TMP_INDEX" git write-tree)
    SHA=$(git commit-tree "$TREE" -p HEAD -m "pre-split snapshot")
    git update-ref "refs/backup/pre-split-$(date +%s)" "$SHA"
    rm -f "$TMP_INDEX"
    echo "Backup: $SHA"
  fi
  ```

- For each approved slice, create a branch from the right base, stage and commit only the planned files or hunks, then push and open the PR.

## 4. Report back

Keep it short: PR titles and URLs, plus anything left on the starting branch or working tree. Do not delete the backup ref or original branch unless the user asks.
