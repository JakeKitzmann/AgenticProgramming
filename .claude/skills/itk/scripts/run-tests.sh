#!/usr/bin/env bash
# pixi run Test — run CTest for every built module (Pixi's task shell has no loops).
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_common.sh"
ran=0
for bdir in "$ROOT"/build/modules/*/; do
  [ -f "$bdir/CTestTestfile.cmake" ] || continue
  ran=1
  ctest --test-dir "$bdir" --output-on-failure
done
[ "$ran" -eq 1 ] || { echo "No built modules with tests. Run 'pixi run Build'." >&2; exit 1; }
