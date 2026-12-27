#!/usr/bin/env bash
set -euo pipefail

# Links every skill in this repo into the local skills directories, for
# working on the skills themselves. Each entry is a symlink into this repo,
# so a `git pull` (or a local edit) shows up in the next agent session.
#
#   ~/.claude/skills   Claude Code
#   ~/.agents/skills   Codex and other Agent Skills-compatible harnesses
#
# To use the skills without a checkout, install the plugin instead (README).
#
# Usage: scripts/symlink.sh [skill ...]    (no argument: every skill)
#        scripts/symlink.sh --remove [skill ...]
#
# A real file or folder already at a destination is never removed: the script
# warns and skips it. Only symlinks that point into this repo are replaced or
# removed.

REPO="$(cd "$(dirname "$0")/.." && pwd -P)"
DESTS=("$HOME/.claude/skills" "$HOME/.agents/skills")

remove=0
if [ "${1:-}" = "--remove" ]; then
  remove=1
  shift
fi

# Skills to act on: the arguments, or every folder under skills/ with a SKILL.md.
names=()
if [ "$#" -gt 0 ]; then
  for name in "$@"; do
    if [ ! -f "$REPO/skills/$name/SKILL.md" ]; then
      echo "error: no skill named '$name' (expected skills/$name/SKILL.md)" >&2
      exit 1
    fi
    names+=("$name")
  done
else
  for skill_md in "$REPO"/skills/*/SKILL.md; do
    [ -f "$skill_md" ] || continue
    names+=("$(basename "$(dirname "$skill_md")")")
  done
fi

if [ "${#names[@]}" -eq 0 ]; then
  echo "error: no skills found under $REPO/skills" >&2
  exit 1
fi

# True if $1 is a symlink that resolves into this repo.
points_into_repo() {
  [ -L "$1" ] || return 1
  local resolved
  resolved="$(cd "$(dirname "$1")" && cd "$(dirname "$(readlink "$1")")" 2>/dev/null && pwd -P)" || return 1
  case "$resolved" in
    "$REPO"|"$REPO"/*) return 0 ;;
    *) return 1 ;;
  esac
}

status=0
for dest in "${DESTS[@]}"; do
  # A destination that is itself a link into this repo would make us write
  # links inside the repo's own skills/ tree.
  if [ -L "$dest" ]; then
    case "$(cd "$dest" && pwd -P)" in
      "$REPO"|"$REPO"/*)
        echo "error: $dest is a symlink into this repo; remove it and re-run" >&2
        exit 1
        ;;
    esac
  fi

  for name in "${names[@]}"; do
    src="$REPO/skills/$name"
    target="$dest/$name"

    if [ "$remove" -eq 1 ]; then
      if points_into_repo "$target"; then
        rm "$target"
        echo "removed $target"
      elif [ -e "$target" ] || [ -L "$target" ]; then
        echo "skip $target: not a link into this repo, left as is" >&2
      fi
      continue
    fi

    if [ -e "$target" ] && [ ! -L "$target" ]; then
      echo "skip $target: a real file or folder is there; move it away and re-run" >&2
      status=1
      continue
    fi
    if [ -L "$target" ] && ! points_into_repo "$target"; then
      echo "skip $target: a symlink to somewhere else is there ($(readlink "$target"))" >&2
      status=1
      continue
    fi

    mkdir -p "$dest"
    ln -sfn "$src" "$target"
    echo "linked $target -> $src"
  done
done

exit "$status"
