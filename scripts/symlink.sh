#!/usr/bin/env bash
set -euo pipefail

# Installs skills from this checkout into agents' skills directories as
# symlinks, so a `git pull` (or a local edit) shows up in the next session.
# To use the skills without a checkout, install the plugin instead (README).
#
# Safety: a real folder already at a destination is never replaced. On
# uninstall, a real folder is removed only when it is an exact copy of the
# skill in this repo; skills directories left empty are removed too.
#
# Agent directories follow the `skills` CLI (vercel-labs/skills,
# src/agents/definitions.ts). Works with the bash 3.2 that ships with macOS.

usage() {
  cat <<'EOF'
Usage: scripts/symlink.sh [install|uninstall] [options] [skill ...]

Without options, in a terminal, asks which skills, scope and agents to use.
With no skill named, acts on every skill under skills/.

Options:
  -a, --agent <name>  Agent(s): repeat it or use commas; "all" for every one.
  -g, --global        Install in the home directory (default).
  -p, --project       Install in the current directory's project.
  -y, --yes           Ask nothing: every skill, global, Claude Code unless
                      -a, -p or skill names say otherwise.
  -l, --list          List the agents and their directories.
  -h, --help          Show this help.
      --remove        Same as uninstall.

Examples:
  scripts/symlink.sh                          # interactive
  scripts/symlink.sh -y                       # every skill, Claude Code, global
  scripts/symlink.sh split-prs -a codex       # one skill, Codex
  scripts/symlink.sh -a claude-code,cursor -p # this project, two agents
  scripts/symlink.sh uninstall -a all -y      # remove everywhere
EOF
}

REPO="$(cd "$(dirname "$0")/.." && pwd -P)"
CLAUDE_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

# --- Agents -----------------------------------------------------------------
# To add one: add it to AGENTS and give it a case in each function below.
AGENTS="claude-code codex cursor gemini-cli github-copilot antigravity"
DEFAULT_AGENT="claude-code"

agent_label() {
  case "$1" in
    claude-code) echo "Claude Code" ;;
    codex) echo "Codex" ;;
    cursor) echo "Cursor" ;;
    gemini-cli) echo "Gemini CLI" ;;
    github-copilot) echo "GitHub Copilot" ;;
    antigravity) echo "Antigravity" ;;
  esac
}

# Skills directory for agent $1 in scope $2 (global|project).
agent_dir() {
  local agent="$1" scope="$2"
  if [ "$scope" = "project" ]; then
    case "$agent" in
      claude-code) echo "$PWD/.claude/skills" ;;
      *) echo "$PWD/.agents/skills" ;;
    esac
    return
  fi
  case "$agent" in
    claude-code) echo "$CLAUDE_HOME/skills" ;;
    antigravity) echo "$HOME/.gemini/config/skills" ;;
    *) echo "$HOME/.agents/skills" ;;
  esac
}

agent_detected() {
  case "$1" in
    claude-code) [ -d "$CLAUDE_HOME" ] ;;
    codex) [ -d "${CODEX_HOME:-$HOME/.codex}" ] ;;
    cursor) [ -d "$HOME/.cursor" ] ;;
    gemini-cli) [ -d "$HOME/.gemini" ] ;;
    github-copilot) [ -d "$HOME/.copilot" ] ;;
    antigravity) [ -d "$HOME/.gemini/antigravity" ] || [ -d "$HOME/.gemini/config" ] ;;
    *) return 1 ;;
  esac
}

normalize_agent() {
  case "$1" in
    claude|claude-code) echo claude-code ;;
    gemini|gemini-cli) echo gemini-cli ;;
    copilot|github-copilot) echo github-copilot ;;
    codex|cursor|antigravity|all) echo "$1" ;;
    *) return 1 ;;
  esac
}

# --- Interactive menus --------------------------------------------------------
# menu <multi|single> <title>: uses MENU_ITEMS, MENU_HINTS and MENU_ON (0/1 per
# item) and leaves the choice in MENU_ON. Draws on /dev/tty.
MENU_ITEMS=(); MENU_HINTS=(); MENU_ON=()

menu() {
  local mode="$1" title="$2" n="${#MENU_ITEMS[@]}" cur=0 i key rest drawn=0 any
  if [ "$mode" = "single" ]; then
    for i in "${!MENU_ON[@]}"; do [ "${MENU_ON[$i]}" = 1 ] && cur=$i; done
  fi
  printf '\033[?25l' >/dev/tty
  while true; do
    [ "$drawn" = 1 ] && printf '\033[%dA' "$((n + 2))" >/dev/tty
    drawn=1
    printf '\033[2K\033[1m%s\033[0m\n' "$title" >/dev/tty
    for ((i = 0; i < n; i++)); do
      local box ptr=" " hint=""
      if [ "$mode" = "multi" ]; then
        if [ "${MENU_ON[$i]}" = 1 ]; then box="[x]"; else box="[ ]"; fi
      else
        if [ "$i" = "$cur" ]; then box="(*)"; else box="( )"; fi
      fi
      [ "$i" = "$cur" ] && ptr=">"
      [ -n "${MENU_HINTS[$i]:-}" ] && hint=" \033[2m${MENU_HINTS[$i]}\033[0m"
      printf "\033[2K %s %s %s$hint\n" "$ptr" "$box" "${MENU_ITEMS[$i]}" >/dev/tty
    done
    if [ "$mode" = "multi" ]; then
      printf '\033[2K\033[2m up/down move, space toggle, a all, enter confirm\033[0m\n' >/dev/tty
    else
      printf '\033[2K\033[2m up/down move, enter confirm\033[0m\n' >/dev/tty
    fi

    IFS= read -rsn1 key </dev/tty || key=""
    if [ "$key" = $'\x1b' ]; then
      IFS= read -rsn2 -t 1 rest </dev/tty || rest=""
      key="$key$rest"
    fi
    case "$key" in
      $'\x1b[A'|k) cur=$(((cur - 1 + n) % n)) ;;
      $'\x1b[B'|j) cur=$(((cur + 1) % n)) ;;
      " ")
        if [ "$mode" = "multi" ]; then
          if [ "${MENU_ON[$cur]}" = 1 ]; then MENU_ON[$cur]=0; else MENU_ON[$cur]=1; fi
        fi
        ;;
      a)
        if [ "$mode" = "multi" ]; then
          any=0
          for i in "${!MENU_ON[@]}"; do [ "${MENU_ON[$i]}" = 0 ] && any=1; done
          for i in "${!MENU_ON[@]}"; do MENU_ON[$i]=$any; done
        fi
        ;;
      "")
        if [ "$mode" = "single" ]; then
          for i in "${!MENU_ON[@]}"; do MENU_ON[$i]=0; done
          MENU_ON[$cur]=1
          break
        fi
        any=0
        for i in "${!MENU_ON[@]}"; do [ "${MENU_ON[$i]}" = 1 ] && any=1; done
        [ "$any" = 1 ] && break
        ;;
    esac
  done
  printf '\033[?25h' >/dev/tty
}

# --- Arguments ----------------------------------------------------------------
action="install"
scope=""
assume_yes=0
agents=()
names=()

add_agents() {
  local parts p a
  IFS=',' read -r -a parts <<< "$1"
  for p in "${parts[@]}"; do
    a="$(normalize_agent "$p")" || {
      echo "error: unknown agent '$p'; supported: $AGENTS, all" >&2
      exit 2
    }
    agents+=("$a")
  done
}

if [ "$#" -gt 0 ]; then
  case "$1" in
    install) shift ;;
    uninstall|remove) action="uninstall"; shift ;;
  esac
fi
while [ "$#" -gt 0 ]; do
  case "$1" in
    -a|--agent)
      [ "$#" -ge 2 ] || { echo "error: $1 needs an agent name" >&2; exit 2; }
      add_agents "$2"; shift 2 ;;
    --agent=*) add_agents "${1#--agent=}"; shift ;;
    -g|--global) scope="global"; shift ;;
    -p|--project) scope="project"; shift ;;
    -y|--yes) assume_yes=1; shift ;;
    -r|--remove) action="uninstall"; shift ;;
    -l|--list)
      for a in $AGENTS; do
        mark=""
        [ "$a" = "$DEFAULT_AGENT" ] && mark="default"
        agent_detected "$a" && mark="${mark:+$mark, }detected"
        printf '%-15s %-32s %s\n' "$a" "$(agent_dir "$a" global | sed "s|^$HOME|~|")" "${mark:+($mark)}"
      done
      exit 0 ;;
    -h|--help) usage; exit 0 ;;
    --) shift; names+=("$@"); break ;;
    -*) echo "error: unknown option $1 (see --help)" >&2; exit 2 ;;
    *) names+=("$1"); shift ;;
  esac
done

all_skills=()
for skill_md in "$REPO"/skills/*/SKILL.md; do
  [ -f "$skill_md" ] || continue
  all_skills+=("$(basename "$(dirname "$skill_md")")")
done
[ "${#all_skills[@]}" -gt 0 ] || { echo "error: no skills found under $REPO/skills" >&2; exit 2; }

for name in ${names[@]+"${names[@]}"}; do
  if [ ! -f "$REPO/skills/$name/SKILL.md" ]; then
    echo "error: no skill named '$name' (expected skills/$name/SKILL.md)" >&2
    exit 2
  fi
done

interactive=0
if [ "$assume_yes" = 0 ] && [ -t 0 ] && [ -t 1 ]; then interactive=1; fi

if [ "$interactive" = 1 ]; then
  # Show the cursor again however the script ends (Ctrl-C included).
  trap '{ printf "\033[?25h" >/dev/tty; } 2>/dev/null || true' EXIT
  printf '\n\033[7m skills \033[0m %s\n\n' "$action"
fi

# Skills
if [ "${#names[@]}" -eq 0 ]; then
  if [ "$interactive" = 1 ]; then
    MENU_ITEMS=("${all_skills[@]}"); MENU_HINTS=(); MENU_ON=()
    for s in "${all_skills[@]}"; do MENU_ON+=(1); done
    menu multi "Which skills?"
    for i in "${!MENU_ON[@]}"; do [ "${MENU_ON[$i]}" = 1 ] && names+=("${all_skills[$i]}"); done
    echo
  else
    names=("${all_skills[@]}")
  fi
fi

# Scope
if [ -z "$scope" ]; then
  if [ "$interactive" = 1 ]; then
    MENU_ITEMS=("Global" "Project")
    MENU_HINTS=("home directory, every project" "$PWD")
    MENU_ON=(1 0)
    menu single "Installation scope"
    if [ "${MENU_ON[1]}" = 1 ]; then scope="project"; else scope="global"; fi
    echo
  else
    scope="global"
  fi
fi

# Agents
if [ "${#agents[@]}" -eq 0 ]; then
  if [ "$interactive" = 1 ]; then
    MENU_ITEMS=(); MENU_HINTS=(); MENU_ON=()
    agent_list=()
    for a in $AGENTS; do
      agent_list+=("$a")
      MENU_ITEMS+=("$(agent_label "$a")")
      hint="$(agent_dir "$a" "$scope" | sed "s|^$HOME|~|")"
      agent_detected "$a" && hint="$hint, detected"
      MENU_HINTS+=("$hint")
      if [ "$action" = "uninstall" ] || [ "$a" = "$DEFAULT_AGENT" ]; then MENU_ON+=(1); else MENU_ON+=(0); fi
    done
    menu multi "Which agents?"
    for i in "${!MENU_ON[@]}"; do [ "${MENU_ON[$i]}" = 1 ] && agents+=("${agent_list[$i]}"); done
    echo
  else
    agents=("$DEFAULT_AGENT")
  fi
fi

# Expand "all".
expanded=()
for a in "${agents[@]}"; do
  if [ "$a" = "all" ]; then
    for b in $AGENTS; do expanded+=("$b"); done
  else
    expanded+=("$a")
  fi
done

# Group agents by destination directory: several agents share ~/.agents/skills.
dests=()
dest_agents=()
for a in "${expanded[@]}"; do
  d="$(agent_dir "$a" "$scope")"
  found=-1
  for i in ${dests[@]+"${!dests[@]}"}; do [ "${dests[$i]}" = "$d" ] && found=$i; done
  if [ "$found" = -1 ]; then
    dests+=("$d"); dest_agents+=("$a")
  else
    case ",${dest_agents[$found]}," in
      *",$a,"*) ;;
      *) dest_agents[$found]="${dest_agents[$found]},$a" ;;
    esac
  fi
done

# --- Helpers --------------------------------------------------------------------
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

# Removes $1 and its parents while they are empty, stopping at $2.
prune_empty() {
  local dir="$1" stop="$2"
  while [ "$dir" != "$stop" ] && [ "$dir" != "/" ] && [ -d "$dir" ] && [ ! -L "$dir" ]; do
    rmdir "$dir" 2>/dev/null || break
    echo "  removed empty $(echo "$dir" | sed "s|^$HOME|~|")"
    dir="$(dirname "$dir")"
  done
}

short() { echo "$1" | sed "s|^$HOME|~|"; }

# --- Run --------------------------------------------------------------------------
if [ "$scope" = "project" ]; then stop="$PWD"; else stop="$HOME"; fi
status=0

for i in "${!dests[@]}"; do
  dest="${dests[$i]}"
  labels=""
  IFS=',' read -r -a group <<< "${dest_agents[$i]}"
  for a in "${group[@]}"; do labels="${labels:+$labels, }$(agent_label "$a")"; done
  echo "$labels: $(short "$dest")"

  if [ -L "$dest" ]; then
    case "$(cd "$dest" && pwd -P)" in
      "$REPO"|"$REPO"/*)
        echo "error: $dest is a symlink into this repo; remove it and re-run" >&2
        exit 1 ;;
    esac
  fi

  touched=0
  for name in "${names[@]}"; do
    src="$REPO/skills/$name"
    target="$dest/$name"

    if [ "$action" = "uninstall" ]; then
      if points_into_repo "$target"; then
        rm "$target"
        echo "  removed $name (link)"
      elif [ -d "$target" ] && [ ! -L "$target" ] && diff -rq "$src" "$target" >/dev/null 2>&1; then
        rm -rf "$target"
        echo "  removed $name (copy identical to this repo)"
      elif [ -e "$target" ] || [ -L "$target" ]; then
        echo "  skip $name: not installed from this repo (or edited since), left as is" >&2
        status=1
      else
        continue
      fi
      touched=1
      continue
    fi

    if [ -e "$target" ] && [ ! -L "$target" ]; then
      echo "  skip $name: a real folder is there; move it away and re-run" >&2
      status=1
      continue
    fi
    if [ -L "$target" ] && ! points_into_repo "$target"; then
      echo "  skip $name: a symlink to somewhere else is there ($(readlink "$target"))" >&2
      status=1
      continue
    fi
    mkdir -p "$dest"
    ln -sfn "$src" "$target"
    echo "  linked $name"
  done

  if [ "$action" = "uninstall" ]; then
    [ "$touched" = 1 ] || echo "  nothing installed here"
    prune_empty "$dest" "$stop"
  fi
done

if [ "$action" = "install" ] && [ "$status" = 0 ]; then
  echo "Done. Start a new agent session to pick the skills up."
fi
exit "$status"
