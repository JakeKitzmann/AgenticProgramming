#!/usr/bin/env bash
# One-line setup on a new machine:
#   curl -fsSL https://raw.githubusercontent.com/JakeKitzmann/AgenticProgramming/main/install.sh | bash
#
# Safe to re-run. It:
#   1. clones this repo to $AGENTIC_DIR (default ~/Research/Agentic), or pulls it if it's already there
#   2. links the /itk skill and the /smell command into ~/.claude
#   3. installs Pixi if it's missing (the /itk skill needs it in every project)
#   4. runs the terminal setup (tmux, zsh `t`, status line); set AGENTIC_NO_TERMINAL=1 to skip
# It never builds ITK. That happens per project, with `pixi run SuperBuild`.

set -euo pipefail

REPO_URL="https://github.com/JakeKitzmann/AgenticProgramming.git"
say()  { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m✗\033[0m %s\n' "$*" >&2; exit 1; }

command -v git >/dev/null || die "git is required (macOS: xcode-select --install)"

# --- 1. the repo: use this clone if run from one, else clone/pull ---
# When piped from curl there is no script file, so always clone/pull.
src="${BASH_SOURCE[0]:-}"
here=""
[ -n "$src" ] && [ -f "$src" ] && here="$(cd "$(dirname "$src")" && pwd)"
if [ -n "$here" ] && [ -d "$here/.git" ] && [ -d "$here/.claude/skills/itk" ]; then
  REPO="$here"
  say "using repo at $REPO"
else
  REPO="${AGENTIC_DIR:-$HOME/Research/Agentic}"
  if [ -d "$REPO/.git" ]; then
    git -C "$REPO" pull --ff-only --quiet || warn "couldn't fast-forward $REPO; using it as is"
    say "updated $REPO"
  else
    [ -e "$REPO" ] && die "$REPO exists but isn't a git clone; set AGENTIC_DIR to another path"
    mkdir -p "$(dirname "$REPO")"
    git clone --quiet "$REPO_URL" "$REPO"
    say "cloned into $REPO"
  fi
fi

# --- 2. link the skill and commands into ~/.claude ---
link() {  # link <src> <dst>: back up anything else already at dst
  local src="$1" dst="$2"
  mkdir -p "$(dirname "$dst")"
  if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then
    say "${dst/#$HOME/~} already linked"; return
  fi
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    mv "$dst" "$dst.bak.$(date +%Y%m%d-%H%M%S)"; warn "backed up existing ${dst/#$HOME/~}"
  fi
  ln -s "$src" "$dst"; say "linked ${dst/#$HOME/~}"
}
link "$REPO/.claude/skills/itk" "$HOME/.claude/skills/itk"
for cmd in "$REPO"/.claude/commands/*.md; do
  [ -e "$cmd" ] && link "$cmd" "$HOME/.claude/commands/$(basename "$cmd")"
done

# --- 3. Pixi ---
if command -v pixi >/dev/null || [ -x "$HOME/.pixi/bin/pixi" ]; then
  say "pixi already installed"
else
  curl -fsSL https://pixi.sh/install.sh | sh
  say "installed pixi (open a new shell to get it on PATH)"
fi

# --- 4. terminal setup ---
if [ "${AGENTIC_NO_TERMINAL:-0}" = 1 ]; then
  warn "skipped terminal setup (AGENTIC_NO_TERMINAL=1)"
else
  bash "$REPO/zen-agentic-engineer-config/install.sh"
fi

command -v claude >/dev/null || warn "Claude Code not found: install it from https://claude.com/claude-code"

cat <<EOF

Done. In any project, start Claude Code and run:
  /itk <feature description>    # spec-driven, ITK-first image work
  /smell                        # code-smell review of the current diff
EOF
