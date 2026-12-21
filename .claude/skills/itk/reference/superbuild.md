# The ITK SuperBuild

Every project builds **its own ITK** from git with a CMake SuperBuild, run through Pixi. Projects never share an ITK build, and they never use prebuilt ITK (conda-forge or PyPI).

```
pixi run SuperBuild   # SuperBuild/CMakeLists.txt → ExternalProject ITK @ ITK_GIT_SHA → build/ITK-build
pixi run Build        # modules/* built as external modules with ITK_DIR=build/ITK-build
```

## Before you start it: warn the user
The first `SuperBuild` takes **hours** (Python wrapping is the slow part) and needs **10–20 GB of disk**.
1. Tell the user this and get a yes.
2. Check `df -h .` and the RAM. Wrapping compiles need about 2 GB per job, so set `CMAKE_BUILD_PARALLEL_LEVEL` in `pixi.toml` to about RAM ÷ 2 GB. The default is 4.
3. Run it with `run_in_background`, and keep working on things that don't need ITK in the meantime.

`pixi run Build` never triggers the SuperBuild. If ITK is missing, it stops and says so.

## What it builds (`SuperBuild/CMakeLists.txt`)
- **ITK at `ITK_GIT_SHA`.** `VerifyPin.cmake` checks that `ITK_GIT_TAG` points at that SHA before configuring.
- **`ITK_WRAP_PYTHON=ON`** with conda-forge SWIG and CastXML. The tool versions in `pixi.toml` mirror ITK's own `[tool.pixi]` python environment.
- `Release`, `BUILD_TESTING=OFF`, and `Module_ITKTestKernel=ON`, which project modules' CTest drivers need. If external-module tests fail to find the test driver, set `BUILD_TESTING=ON` (slower).
- **`ITK_WRAP_DIMS`** (default `2;3`) and **`ITK_WRAP_EXTRA_TYPES`** (default `signed_short;double`, on top of ITK's defaults).
- **`ITK_REMOTE_MODULES`:** tier-1 remote modules (default: RANSAC, Thickness3D, MorphologicalContourInterpolation, LabelErodeDilate, ParabolicMorphology, TextureFeatures, BoneMorphometry, GenericLabelInterpolator, MGHIO, IOMeshSTL, MinimalPathExtraction).
- A ccache launcher. The cache in `~/.cache/itk-skill-ccache` is shared across projects, which speeds up later SuperBuilds.

## Changing it
- **Add a remote module or pixel type:** edit the default list in `SuperBuild/CMakeLists.txt` (it's a cache variable, so delete `build/SuperBuild/CMakeCache.txt` or pass `-D`), then `pixi run SuperBuild`. That's an incremental rebuild.
- **Move the ITK pin.** Default is `v6.0rc01`; switch to `v6.0.0` once it's tagged (`pixi run Doctor` warns when that happens):
  ```bash
  git ls-remote --tags https://github.com/InsightSoftwareConsortium/ITK.git refs/tags/v6.0.0
  ```
  Put the tag and its SHA into `ITK_GIT_TAG`/`ITK_GIT_SHA` in `pixi.toml`, then `rm -rf build/ITK-*`, `pixi run SuperBuild` (a full rebuild), `pixi run Build`, `pixi run Freeze`.
  Also update the skill's `templates/pixi.toml`, so new projects get the new pin.
- **Python version:** it's tied to ITK's environment (`>=3.13.5,<3.14`). Changing it means a full SuperBuild.

## How the filters get "into" ITK
An external module configured with `-DITK_DIR=build/ITK-build` writes its wrapping (Python files, `_<Module>Python` library, `Configuration/<Module>Config.py`) into `build/ITK-build/Wrapping/Generators/Python/itk/`. `import itk` discovers modules only in that `Configuration` directory. `pixi run Link` copies the build's `WrapITK.pth` into the env, so `import itk` resolves there.

**Fallback,** if a module's wrapping doesn't register: put the module inside ITK's source tree (`build/ITK-src/Modules/External/<Name>` as a symlink to `modules/<Name>`), add `-DModule_<Name>=ON` to the SuperBuild, and re-run `SuperBuild`.
