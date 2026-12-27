#!/usr/bin/env bash
set -euo pipefail

# Links skills from this checkout into an agent's skills directory, for
# working on the skills themselves. Each entry is a symlink into this repo,
# so a `git pull` (or a local edit) shows up in the next agent session.
# To use the skills without a checkout, install the plugin instead (README).
#
# A real file or folder already at a destination is never removed: the script
# warns and skips it. Only symlinks that point into this repo are replaced or
# removed.

usage() {
  cat <<'EOF'
Usage: scripts/symlink.sh [--agent <name>]... [--remove] [skill ...]

Links skills from this checkout into an agent's skills directory.
With no skill named, every skill under skills/ is linked.

Options:
  -a, --agent <name>  Agent to install for; repeat it or use commas for
                      several (default: claude-code). Use "all" for every one.
  -r, --remove        Remove the links this script made, instead of adding them.
  -l, --list          List the supported agents and their directories.
  -h, --help          Show this help.

Examples:
  scripts/symlink.sh                          # every skill, Claude Code
  scripts/symlink.sh split-prs                # one skill, Claude Code
  scripts/symlink.sh -a codex                 # every skill, Codex
  scripts/symlink.sh -a claude-code,codex     # both
  scripts/symlink.sh --remove -a all          # undo everywhere
EOF
}

# Supported agents. To add one, add it to AGENTS and to agent_dir.
AGENTS="claude-code codex"
DEFAULT_AGENT="claude-code"

agent_dir() {
  case "$1" in
    claude-code) echo "$HOME/.claude/skills" ;;
    codex)       echo "$HOME/.agents/skills" ;;
    *)           return 1 ;;
  esac
}

REPO="$(cd "$(dirname "$0")/.." && pwd -P)"

remove=0
agents=()
names=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    -a|--agent)
      [ "$#" -ge 2 ] || { echo "error: $1 needs an agent name" >&2; exit 2; }
      IFS=',' read -r -a parts <<< "$2"
      agents+=("${parts[@]}")
      shift 2
      ;;
    --agent=*)
      IFS=',' read -r -a parts <<< "${1#--agent=}"
      agents+=("${parts[@]}")
      shift
      ;;
    -r|--remove) remove=1; shift ;;
    -l|--list)
      for a in $AGENTS; do
        mark=""; [ "$a" = "$DEFAULT_AGENT" ] && mark=" (default)"
        printf '%-12s %s%s\n' "$a" "$(agent_dir "$a")" "$mark"
      done
      exit 0
      ;;
    -h|--help) usage; exit 0 ;;
    --) shift; names+=("$@"); break ;;
    -*) echo "error: unknown option $1 (see --help)" >&2; exit 2 ;;
    *) names+=("$1"); shift ;;
  esac
done

# Resolve agents: default, "all", and validate names.
[ "${#agents[@]}" -gt 0 ] || agents=("$DEFAULT_AGENT")
resolved=()
for a in "${agents[@]}"; do
  if [ "$a" = "all" ]; then
    for b in $AGENTS; do resolved+=("$b"); done
  elif agent_dir "$a" >/dev/null; then
    resolved+=("$a")
  else
    echo "error: unknown agent '$a'; supported: $AGENTS, all" >&2
    exit 2
  fi
done
# De-duplicate, keeping order.
agents=()
for a in "${resolved[@]}"; do
  case " ${agents[*]-} " in *" $a "*) ;; *) agents+=("$a") ;; esac
done

# Skills to act on: the arguments, or every folder under skills/ with a SKILL.md.
if [ "${#names[@]}" -gt 0 ]; then
  for name in "${names[@]}"; do
    if [ ! -f "$REPO/skills/$name/SKILL.md" ]; then
      echo "error: no skill named '$name' (expected skills/$name/SKILL.md)" >&2
      exit 2
    fi
  done
else
  for skill_md in "$REPO"/skills/*/SKILL.md; do
    [ -f "$skill_md" ] || continue
    names+=("$(basename "$(dirname "$skill_md")")")
  done
fi
if [ "${#names[@]}" -eq 0 ]; then
  echo "error: no skills found under $REPO/skills" >&2
  exit 2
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
for agent in "${agents[@]}"; do
  dest="$(agent_dir "$agent")"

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
        echo "[$agent] removed $target"
      elif [ -e "$target" ] || [ -L "$target" ]; then
        echo "[$agent] skip $target: not a link into this repo, left as is" >&2
      fi
      continue
    fi

    if [ -e "$target" ] && [ ! -L "$target" ]; then
      echo "[$agent] skip $target: a real file or folder is there; move it away and re-run" >&2
      status=1
      continue
    fi
    if [ -L "$target" ] && ! points_into_repo "$target"; then
      echo "[$agent] skip $target: a symlink to somewhere else is there ($(readlink "$target"))" >&2
      status=1
      continue
    fi

    mkdir -p "$dest"
    ln -sfn "$src" "$target"
    echo "[$agent] linked $target -> $src"
  done
done

exit "$status"
