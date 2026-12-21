#!/usr/bin/env bash
# List specs under ./specs and the phase each is in, read from frontmatter `status:`.
set -euo pipefail

SPECS_DIR="${1:-specs}"

if [ ! -d "$SPECS_DIR" ]; then
  echo "No $SPECS_DIR/ directory — no specs yet."
  exit 0
fi

status_of() {
  # Print the frontmatter status of file $1, or "missing".
  [ -f "$1" ] || { echo "missing"; return; }
  awk '/^---$/{n++; next} n==1 && /^status:/{print $2; exit}' "$1"
}

found=0
for dir in "$SPECS_DIR"/*/; do
  [ -d "$dir" ] || continue
  found=1
  slug=$(basename "$dir")
  req=$(status_of "$dir/requirements.md")
  des=$(status_of "$dir/design.md")
  tsk=$(status_of "$dir/tasks.md")

  if   [ "$req" != "approved" ]; then phase="1-requirements ($req)"
  elif [ "$des" != "approved" ]; then phase="2-design ($des)"
  elif [ "$tsk" != "approved" ]; then phase="3-implementation ($tsk)"
  else phase="done"
  fi

  printf '%-32s %s\n' "$slug" "$phase"
done

[ "$found" -eq 1 ] || echo "No specs in $SPECS_DIR/."
