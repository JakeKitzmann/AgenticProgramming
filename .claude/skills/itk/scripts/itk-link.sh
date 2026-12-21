#!/usr/bin/env bash
# pixi run Link — make `import itk` use the SuperBuild ITK, the same way ITK's own
# pixi `python-exe` task does: copy the build tree's WrapITK.pth into site-packages.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_common.sh"
need_itk
pth="$ITK_BUILD/Wrapping/Generators/Python/WrapITK.pth"
[ -f "$pth" ] || { echo "$pth missing: was ITK built with ITK_WRAP_PYTHON=ON?" >&2; exit 1; }
site="$(python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
cp "$pth" "$site/WrapITK.pth"
