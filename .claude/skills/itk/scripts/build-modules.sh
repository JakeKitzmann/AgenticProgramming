#!/usr/bin/env bash
# pixi run Build — build every modules/<Name> into the SuperBuild ITK (R4.2).
# Each module is an ITK external module configured with ITK_DIR=build/ITK-build, so its
# wrapping is written into that ITK's Python package and `itk.<Filter>` becomes importable.
# Fails if the build log contains wrapping warnings (R4.3).
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_common.sh"
need_itk

found=0
for dir in "$ROOT"/modules/*/; do
  [ -f "$dir/itk-module.cmake" ] || continue
  found=1
  name="$(basename "$dir")"
  bdir="$ROOT/build/modules/$name"
  log="$bdir/build.log"
  mkdir -p "$bdir"
  echo "==> $name"
  cmake -S "$dir" -B "$bdir" -GNinja \
    -DITK_DIR="$ITK_BUILD" \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON \
    -DCMAKE_CXX_COMPILER_LAUNCHER=ccache 2>&1 | tee "$log"
  cmake --build "$bdir" 2>&1 | tee -a "$log"
  if grep -iE "warning.*(not wrapped|wrap|igenerator|swig)" "$log" >/dev/null; then
    echo "Wrapping warnings in $name (R4.3). Fix the .wrap files before continuing:" >&2
    grep -iE "warning.*(not wrapped|wrap|igenerator|swig)" "$log" | sort -u >&2
    exit 1
  fi
done

[ "$found" -eq 1 ] || { echo "No modules in modules/. Create one with new-module.sh." >&2; exit 1; }
echo "Built. Run 'pixi run Link' (done automatically by TestPython/Run) to import them via itk."
