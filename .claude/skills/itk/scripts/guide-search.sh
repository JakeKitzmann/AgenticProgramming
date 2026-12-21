#!/usr/bin/env bash
# Search the bundled ITK Software Guide (plain text) and the ITK 6 migration guide.
# Prints sections ranked by hit count, with the first few matching lines per section,
# so only the relevant sections need to be read (R8.3).
#
#   guide-search.sh <term> [<term> ...]     terms are case-insensitive regexes, OR-ed
#   GUIDE_MAX_LINES=5 guide-search.sh ...   matching lines shown per section (default 5)
#
# Exit status: 0 if anything matched, 1 if nothing did, 2 on usage error.
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: guide-search.sh <term> [<term> ...]" >&2
  exit 2
fi

GUIDE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../guide" && pwd)"
MAX_LINES="${GUIDE_MAX_LINES:-5}"

pattern_args=()
for term in "$@"; do pattern_args+=(-e "$term"); done

title_of() {
  # Section title for a text file, from INDEX.md ("| 12 | III … › How To Write A Filter | 220–233 | [txt](text/012_….txt) |").
  local base="$1"
  awk -F'|' -v f="text/$base" 'index($0, f) { t=$3; gsub(/^ +| +$|\*\*/, "", t); print t; exit }' "$GUIDE/INDEX.md"
}

# Count hits per file, highest first.
hits=$( { grep -i -c "${pattern_args[@]}" "$GUIDE"/text/*.txt "$GUIDE/itk_6_migration_guide.md" 2>/dev/null || true; } \
  | awk -F: '$NF > 0' | sort -t: -k2 -nr )

if [ -z "$hits" ]; then
  echo "No matches for: $*" >&2
  exit 1
fi

while IFS=: read -r file count; do
  base=$(basename "$file")
  if [ "$base" = "itk_6_migration_guide.md" ]; then
    num="ITK6"; title="ITK 6 Migration Guide (takes precedence over the 5.4 guide)"
  else
    num="${base%%_*}"; title=$(title_of "$base")
  fi
  rel="${file#"$GUIDE"/}"
  printf '\n== %s — %s (%s hits)  [guide/%s]\n' "$num" "$title" "$count" "$rel"
  grep -i -n "${pattern_args[@]}" "$file" | head -n "$MAX_LINES" | cut -c1-160 | sed 's/^/   /'
done <<<"$hits"
