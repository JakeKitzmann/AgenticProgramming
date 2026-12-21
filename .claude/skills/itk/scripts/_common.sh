# Shared helpers for the ITK skill scripts. Source from the project root.
ROOT="${PIXI_PROJECT_ROOT:-$PWD}"
ITK_SRC="$ROOT/build/ITK-src"
ITK_BUILD="$ROOT/build/ITK-build"

need_itk() {
  # Stop with a clear message unless the SuperBuild ITK exists and matches the pin (R7.10).
  if [ ! -f "$ITK_BUILD/ITKConfig.cmake" ]; then
    echo "No SuperBuild ITK at $ITK_BUILD. Run 'pixi run SuperBuild' first (hours on first run)." >&2
    return 1
  fi
  local head
  head="$(git -C "$ITK_SRC" rev-parse HEAD 2>/dev/null || true)"
  if [ -n "${ITK_GIT_SHA:-}" ] && [ "$head" != "$ITK_GIT_SHA" ]; then
    echo "SuperBuild ITK is at '${head:-unknown}', but pixi.toml pins $ITK_GIT_TAG ($ITK_GIT_SHA)." >&2
    echo "Re-run 'pixi run SuperBuild'. Not falling back to another ITK." >&2
    return 1
  fi
}
