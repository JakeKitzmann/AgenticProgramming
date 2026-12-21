#!/usr/bin/env bash
# Set up the current directory as an ITK-skill project (R7.1).
#
#   init-project.sh [--name <project-name>] [--force]
#
# Writes pixi.toml, ARCHITECTURE.md (pipeline diagram), references.bib (register citations),
# .claude/settings.json (gate-guard hook), tests/phantoms.py (analytic ground truth),
# scripts/itk_provenance.py + scripts/itk_speclib.py (run provenance), SuperBuild/, .gitignore entries and the standard folders.
# Refuses to overwrite existing files unless --force. Installs nothing and builds
# nothing: afterwards run `pixi install`, then `pixi run SuperBuild` (hours; warn the user first).
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATES="$SKILL_DIR/templates"
NAME="$(basename "$PWD")"
FORCE=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --name) NAME="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

place() {
  # place <src> <dst>: copy a template unless dst exists (or --force)
  if [ -e "$2" ] && [ "$FORCE" -ne 1 ]; then
    echo "skip   $2 (exists; use --force to overwrite)"
    return
  fi
  mkdir -p "$(dirname "$2")"
  cp "$1" "$2"
  echo "write  $2"
}

place "$TEMPLATES/pixi.toml" pixi.toml
# Fill placeholders (portable sed -i for macOS and Linux).
sed -e "s|@PROJECT_NAME@|$NAME|g" -e "s|@SKILL_DIR@|$SKILL_DIR|g" pixi.toml > pixi.toml.tmp && mv pixi.toml.tmp pixi.toml

place "$TEMPLATES/ARCHITECTURE.md" ARCHITECTURE.md
sed -e "s|@PROJECT_NAME@|$NAME|g" -e "s|@DATE@|$(date +%Y-%m-%d)|g" ARCHITECTURE.md > ARCHITECTURE.md.tmp && mv ARCHITECTURE.md.tmp ARCHITECTURE.md

place "$TEMPLATES/references.bib" references.bib
place "$TEMPLATES/tests/phantoms.py" tests/phantoms.py
# Run provenance (R15.10): committed with the project so runs reproduce without the skill. Don't edit them.
place "$SKILL_DIR/scripts/itk_provenance.py" scripts/itk_provenance.py
place "$SKILL_DIR/scripts/speclib.py" scripts/itk_speclib.py

# Gate-guard hook (R13.4): blocks code before an approved design, and self-approval.
if [ -e .claude/settings.json ] && [ "$FORCE" -ne 1 ]; then
  grep -q gate-guard.py .claude/settings.json \
    && echo "skip   .claude/settings.json (gate guard present)" \
    || echo "WARN   .claude/settings.json exists without the gate guard: merge templates/claude-settings.json by hand"
else
  place "$TEMPLATES/claude-settings.json" .claude/settings.json
  sed -e "s|@SKILL_DIR@|$SKILL_DIR|g" .claude/settings.json > .claude/settings.json.tmp && mv .claude/settings.json.tmp .claude/settings.json
fi

place "$TEMPLATES/SuperBuild/CMakeLists.txt" SuperBuild/CMakeLists.txt
place "$TEMPLATES/SuperBuild/VerifyPin.cmake" SuperBuild/VerifyPin.cmake

touch .gitignore
while IFS= read -r line; do
  grep -qxF "$line" .gitignore || { echo "$line" >> .gitignore; echo "ignore $line"; }
done < "$TEMPLATES/gitignore"

for d in modules tests scripts specs; do
  mkdir -p "$d"
done

cat <<EOF

Project '$NAME' initialised. Next:
  1. pixi install                 # toolchain from conda-forge (no ITK yet)
  2. pixi run SuperBuild          # builds ITK at the pinned tag; HOURS and 10-20 GB on first run
  3. $SKILL_DIR/scripts/new-module.sh <ModuleName> <FilterName>
  4. pixi run Build && pixi run Test && pixi run TestPython
  5. pixi run Freeze && pixi run Doctor
Commit pixi.toml, pixi.lock, SuperBuild/, requirements.txt. Never commit build/.
EOF
