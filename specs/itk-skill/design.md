---
spec: itk-skill
phase: design
status: approved
approved: 2026-12-21
requirements_approved: 2026-12-21
---

# Design — ITK skill

## Research findings that shape this design
Checked on 2026-12-21 against ITK `v6.0rc01` (commit `3b55097`) and ITKModuleTemplate `main`:

1. **ITK 6 builds its Python wrapping with conda-forge tools.** The ITK repo's own `pyproject.toml` `[tool.pixi]` `python` environment uses Python `>=3.13.5,<3.14`, numpy `>=2.3.4`, `swig >=4.4.1`, `castxml 0.8`, `cmake >=4`, `cxx-compiler` and `ninja`. Its build flags are `ITK_WRAP_PYTHON=ON`, `ITK_USE_SYSTEM_SWIG=ON` and `ITK_USE_SYSTEM_CASTXML=ON`, and its `python-exe` task makes `import itk` work by copying the build tree's `Wrapping/Generators/Python/WrapITK.pth` into site-packages. **Our project environment copies these version constraints and flags exactly**, so the SuperBuild uses the same toolchain ITK is tested with.
2. **conda-forge ITK can't wrap external modules.** `libitk-devel 5.4.8` is configured with `ITK_WRAP_PYTHON OFF` (verified in a scratch Pixi env), and conda-forge has no 6.x. So ITK comes from the SuperBuild (R7.6, R7.8).
3. **External modules write their wrapping into the ITK tree they build against.** `ITKModuleExternal.cmake` sets `ITK_BINARY_DIR` to `ITK_DIR`. `WrappingConfigCommon.cmake` then puts the module's Python files, shared libraries and `Configuration/<Module>Config.py` into `${ITK_DIR}/Wrapping/Generators/Python/itk/`. That's what "build the filters into the SuperBuild ITK" means in practice (R4.2).
4. **`import itk` discovers modules from one directory**, `itkConfig.path/Configuration/*Config.py` (`itk/support/base.py::_initialize`). Because of finding 3, the project's modules land in exactly that directory.
5. **ITKModuleTemplate** (cookiecutter) gives the standard layout: `include/`, `src/`, `test/`, `wrapping/` (with `itk_wrap_module`, `itk_auto_load_submodules`, `itk_wrap_class` and `itk_wrap_image_filter`), `itk-module.cmake` and `CMakeLists.txt` (`find_package(ITK)` + `include(ITKModuleExternal)`). It also generates a scikit-build-core `pyproject.toml` (pinning `itk == 5.4.*`), an example `MinimalStandardRandomVariateGenerator` class and an ExternalData `DATA{}` test baseline. We remove all three.
6. **PyPI ITK can sneak in and shadow ours.** `monai[itk]` and `highdicom[itk]` pull the PyPI `itk` package, which would win over the `.pth`-added SuperBuild tree. nnU-Net, TotalSegmentator, TorchIO, PyRadiomics and picsl-greedy depend on SimpleITK, which doesn't conflict.
7. **SynthSeg / SynthStrip aren't installable through Pixi.** They're on neither PyPI nor conda-forge, so they drop out of tier 2 as R1.7 allows.
8. **ITKElastix isn't usable with a source-built ITK.** Its wheels target PyPI ITK, and Elastix isn't an ITK 6 remote module. It's dropped from the tier-1 examples; ITK's registration framework (v4) remains tier 1.
9. **The bundled Software Guide is for ITK 5.4.0.** ITK `v6.0rc01` ships `Documentation/docs/migration_guides/itk_6_migration_guide.md`, which we bundle as an overlay that wins wherever the two disagree.
10. **No `v6.0.0` tag exists yet.** The newest 6.0 tag is `v6.0rc01`. The SuperBuild pins that and switches when `v6.0.0` appears (R7.7).

## Architecture

```mermaid
flowchart TB
  subgraph Skill["~/.claude/skills/itk  (symlink → <this repo>/.claude/skills/itk)"]
    SK[SKILL.md — rules + workflow]
    REF[reference/*.md — recipes]
    GD[guide/ — INDEX + text + ITK 6 migration guide]
    SC[scripts/ — init, new-module, build-modules, doctor, freeze, search]
    TP[templates/ — pixi.toml, SuperBuild/, script.md]
  end
  subgraph Project["<project>/"]
    PX[pixi.toml + pixi.lock + requirements.txt]
    SB[SuperBuild/CMakeLists.txt<br/>ExternalProject_Add ITK @ pinned SHA]
    MOD[modules/&lt;Name&gt;/ — ITKModuleTemplate layout]
    PY[scripts/x.py + x.md + x_outputs/]
    subgraph B["build/  (git-ignored)"]
      ISRC[ITK-src/]
      IBLD[ITK-build/ — wrapping ON<br/>Wrapping/Generators/Python/itk/]
      MB[modules/&lt;Name&gt;/]
    end
  end
  SK -->|init-project.sh| PX & SB
  PX -->|pixi run SuperBuild| SB --> ISRC --> IBLD
  PX -->|pixi run Build| MB -->|wrapping written into| IBLD
  PY -->|import itk via WrapITK.pth| IBLD
```

**Flow for a piece of image work:**
1. The skill activates (R1.1). Pure I/O conversions skip `/spec`. Everything else goes through the `/spec` skill (R2.1), with the ITK addendum.
2. **Requirements** capture the image specifics (R2.2).
3. **Design** includes a "Library search" (R1.3). Any tier-2 use or hand-coding goes to the user as a separate approval question before the design gate (R1.4, R1.5).
4. **Implementation:**
   1. If the project is new, `init-project.sh` sets up Pixi and the SuperBuild.
   2. `pixi run SuperBuild` runs once, in the background, after a time and disk warning (NFR5).
   3. `new-module.sh` scaffolds a module, and the composite filter is written.
   4. `pixi run Build` builds it, plus the C++ tests, `pixi run TestPython`, and the scripts via `pixi run Run`.
   5. Each script's `.md` is filled in from its real run.
   6. `pixi run Freeze` writes `requirements.txt`, then `pixi run Doctor` checks everything.

## Components & interfaces

### Skill files (`.claude/skills/itk/`)
| File | Responsibility | Reqs |
|---|---|---|
| `SKILL.md` | Trigger description; the non-negotiable rules (library order, approvals, integrator role, C++ composite filters, Python rules, Pixi rules); the workflow above; pointers to the reference files. Target ≤150 lines. | R1.1–R1.6, R1.9, R1.10, R2.1, NFR3 |
| `reference/library-tiers.md` | Tier-1 search procedure; the eligible tier-2 list with Pixi install names, doc URLs and SimpleITK/PyPI-ITK notes; the R1.8 checklist; the exact wording of the R1.4 and R1.5 approval questions; the "Library search" table format. | R1.2–R1.8, R1.10, R1.11 |
| `reference/sdd.md` | The SDD lifecycle (formerly the `/spec` skill): orienting, the three phases, the gate protocol, the ITK items each phase must contain. | R2.1–R2.3 |
| `templates/spec/{requirements,design,tasks}.md` | Phase templates with the ITK sections built in (data & physical space; Library search; composite filters; scripts). | R2.2, R2.3 |
| `scripts/spec-status.sh` | Lists `specs/*` and the phase each one is in. | R2.1 |
| `reference/composite-filter.md` | Recipe: `new-module.sh`; the composite filter `.h`/`.hxx` skeleton (mini-pipeline + `GraftOutput`); the style checklist; `.wrap` patterns; the C++ test; the pytest. Cites guide §8.6, the "How To Create A Module" chapter (§9.5 Wrapping), the Coding Style Guide and the ITK 6 migration guide. | R3.1–R3.6, R4.1, R4.3, R4.4 |
| `reference/superbuild.md` | What the SuperBuild does, its flags, adding remote modules or pixel types, bumping the ITK pin, ccache, and the time/disk warning. | R7.6–R7.8, R7.10, NFR5 |
| `reference/pixi-project.md` | The project `pixi.toml`, the task list, the dependency rules (`pixi add` only, never the `[itk]` extra), the `requirements.txt` format. | R7.1–R7.5, R7.9 |
| `reference/python-scripts.md` | Script rules, the minimal script skeleton, the companion `.md` template, and the run-then-document procedure. | R5.1, R5.2, R6.1–R6.7 |
| `guide/INDEX.md`, `guide/text/*.txt` | The Software Guide, copied as text only (about 1.8 MB, no PDFs); the index rewritten to link to `text/`. | R8.1 |
| `guide/itk_6_migration_guide.md` | Fetched from ITK at `v6.0rc01`. | R8.2 |
| `templates/pixi.toml` | Project manifest (below). | R7.1–R7.3 |
| `templates/SuperBuild/CMakeLists.txt` | The SuperBuild (below). | R7.6, R7.8 |
| `templates/gitignore` | `build/`, `.pixi/`. | — |
| `templates/script.md` | Companion-doc template. | R6.3 |
| `scripts/init-project.sh` | Copies the templates into the current project, fills in the project name and skill path, runs `pixi install`, and commits nothing. | R7.1 |
| `scripts/new-module.sh` | Runs cookiecutter on ITKModuleTemplate at a pinned commit, then applies the patches below. | R3.2 |
| `scripts/build-modules.sh` | For each `modules/*/`: configure with `-DITK_DIR=build/ITK-build`, build, and fail on wrapping warnings. | R4.2, R4.3 |
| `scripts/itk-link.sh` | Copies `build/ITK-build/Wrapping/Generators/Python/WrapITK.pth` into the env's site-packages (ITK's own mechanism, finding 1). | R4.2, R5.1 |
| `scripts/itk-doctor.sh` | Project health checks (Error handling). | R1.10, R7.5, R7.10 |
| `scripts/freeze-requirements.py` | Writes `requirements.txt`; `--check` exits 1 with a diff if it's stale. | R7.4, R7.5, R7.9 |
| `scripts/guide-search.sh` | `guide-search.sh <term>…` → `<NNN> <Section title>:<line>: <match>`. | R1.3, R8.2, R8.3 |
| `scripts/itk-search.py` | `itk-search.py <term>` → matching `itk.*` classes and snake_case functions from the **project's actual SuperBuild**. | R1.3 |

**Installer:** no change is needed. `~/.claude/skills/itk` is a symlink to this repo's `.claude/skills/itk`; `install.sh` (terminal config) isn't involved.

### Project layout
```
<project>/
  pixi.toml  pixi.lock  requirements.txt  .gitignore
  SuperBuild/CMakeLists.txt
  modules/<Name>/            # ITKModuleTemplate layout; no pyproject.toml
  tests/test_<name>.py       # pytest for wrapped filters (R4.4)
  scripts/<name>.py  <name>.md  <name>_outputs/*.png
  specs/<slug>/{requirements,design,tasks}.md
  build/                     # git-ignored
    SuperBuild/  ITK-src/  ITK-build/  ITK-stamp/  modules/<Name>/
```

### SuperBuild (`templates/SuperBuild/CMakeLists.txt`, condensed)
```cmake
cmake_minimum_required(VERSION 3.28)
project(ITKSuperBuild NONE)
include(ExternalProject)

set(ITK_GIT_TAG "" CACHE STRING "ITK tag (recorded)")
set(ITK_GIT_SHA "" CACHE STRING "ITK commit to check out")
set(ITK_REMOTE_MODULES "" CACHE STRING "Remote modules to enable")
set(ITK_WRAP_EXTRA_TYPES "signed_short;double" CACHE STRING "Extra wrapped pixel types")

set(_extra_args "")
foreach(m IN LISTS ITK_REMOTE_MODULES)
  list(APPEND _extra_args -DModule_${m}:BOOL=ON)
endforeach()
foreach(t IN LISTS ITK_WRAP_EXTRA_TYPES)
  list(APPEND _extra_args -DITK_WRAP_${t}:BOOL=ON)
endforeach()

ExternalProject_Add(ITK
  GIT_REPOSITORY https://github.com/InsightSoftwareConsortium/ITK.git
  GIT_TAG        ${ITK_GIT_SHA}               # exact commit (R7.6)
  SOURCE_DIR     ${CMAKE_BINARY_DIR}/../ITK-src
  BINARY_DIR     ${CMAKE_BINARY_DIR}/../ITK-build
  STAMP_DIR      ${CMAKE_BINARY_DIR}/../ITK-stamp
  CMAKE_GENERATOR Ninja
  CMAKE_CACHE_ARGS
    -DCMAKE_BUILD_TYPE:STRING=Release
    -DCMAKE_CXX_COMPILER_LAUNCHER:STRING=ccache
    -DBUILD_TESTING:BOOL=OFF -DBUILD_EXAMPLES:BOOL=OFF
    -DModule_ITKTestKernel:BOOL=ON            # external modules' CTest drivers (verified in T1)
    -DITK_WRAP_PYTHON:BOOL=ON
    -DITK_USE_SYSTEM_SWIG:BOOL=ON -DITK_USE_SYSTEM_CASTXML:BOOL=ON
    -DPython3_EXECUTABLE:FILEPATH=$ENV{CONDA_PREFIX}/bin/python
    -DITK_WRAP_IMAGE_DIMS:STRING=2;3
    ${_extra_args}
  INSTALL_COMMAND ""
  UPDATE_DISCONNECTED ON                      # don't re-fetch on every run
)
```
It's configured from `build/SuperBuild`, so ITK's source and build directories sit next to it under `build/`.

**Default `ITK_REMOTE_MODULES`:** `RANSAC Thickness3D MorphologicalContourInterpolation LabelErodeDilate ParabolicMorphology TextureFeatures BoneMorphometry GenericLabelInterpolator MGHIO IOMeshSTL MinimalPathExtraction`. These are tier-1 remote modules that ITK's own CI enables. Adding one later means re-running `SuperBuild`, which is incremental.

### Project manifest (`templates/pixi.toml`, condensed)
```toml
[workspace]
name = "<project>"
channels = ["conda-forge"]
platforms = ["osx-arm64", "linux-64"]

[activation.env]
ITK_GIT_TAG = "v6.0rc01"
ITK_GIT_SHA = "3b55097784eb724c3ba6d44bf5565128a8c88e0e"
CCACHE_DIR = "$HOME/.cache/itk-skill-ccache"     # shared across projects (R7.8 MAY)
CCACHE_BASEDIR = "$PIXI_PROJECT_ROOT"            # relative paths → cache hits across projects

[dependencies]       # mirrors ITK v6.0rc01's own python env (finding 1)
python = ">=3.13.5,<3.14"
numpy = ">=2.3.4,<3"
cmake = ">=4.0.3,<5"
cxx-compiler = ">=1.10.0,<2"
ninja = ">=1.13.0,<2"
swig = ">=4.4.1"
castxml = ">=0.8.0,<0.9"
ccache = ">=4.13.6,<5"
git = "*"
matplotlib = "*"
pytest = "*"
cookiecutter = "*"

[tasks]
SuperBuild = { cmd = """cmake -S SuperBuild -B build/SuperBuild -GNinja \
  -DITK_GIT_TAG=$ITK_GIT_TAG -DITK_GIT_SHA=$ITK_GIT_SHA \
  && cmake --build build/SuperBuild""", description = "Build ITK 6.0 with Python wrapping (hours on first run)" }
Build      = { cmd = "<skill>/scripts/build-modules.sh", description = "Build modules/* into the SuperBuild ITK" }
Link       = "<skill>/scripts/itk-link.sh"
Test       = { cmd = "for d in build/modules/*/; do ctest --test-dir $d --output-on-failure || exit 1; done", depends-on = ["Build"] }
TestPython = { cmd = "pytest tests", depends-on = ["Build", "Link"] }
Run        = { cmd = "python scripts/{{ s }}.py", args = ["s"], depends-on = ["Link"] }
Freeze     = "python <skill>/scripts/freeze-requirements.py"
Doctor     = { cmd = "<skill>/scripts/itk-doctor.sh", depends-on = ["Link"] }
```
- `<skill>` is replaced by an absolute path at init.
- `Build` deliberately does **not** depend on `SuperBuild`, so it can never start an hours-long build by surprise (NFR5). If ITK is missing, it stops with "run `pixi run SuperBuild` first".
- Approved tier-2 libraries are added with `pixi add` or `pixi add --pypi`, **never with the `[itk]` extra** (finding 6).

### `new-module.sh` patches to the template output
1. Delete the `MinimalStandardRandomVariateGenerator` class, its wrap file and its test.
2. Delete `pyproject.toml` (R3.2, R4.2).
3. Replace the `DATA{}` ExternalData baseline with a local `test/Baseline/*.mha` comparison, so tests need no network.
4. Delete the generated `.github/` workflows.

### Composite filter shape (in `reference/composite-filter.md`)
```cpp
template <typename TInputImage, typename TOutputImage = TInputImage>
class ITK_TEMPLATE_EXPORT <Name>ImageFilter : public ImageToImageFilter<TInputImage, TOutputImage>
{
public:
  ITK_DISALLOW_COPY_AND_MOVE(<Name>ImageFilter);
  using Self = …; using Superclass = …; using Pointer = SmartPointer<Self>;
  itkNewMacro(Self);
  itkOverrideGetNameOfClassMacro(<Name>ImageFilter);   // ITK 6 spelling; check the migration guide
  itkSetMacro(<Param>, <Type>); itkGetConstMacro(<Param>, <Type>);
protected:
  <Name>ImageFilter();               // creates the internal ITK filters and connects them
  void GenerateData() override;      // graft input → run the mini-pipeline → GraftOutput (guide §8.6)
  void PrintSelf(std::ostream &, Indent) const override;
private:
  typename <ExistingFilterA>::Pointer m_A;
  typename <ExistingFilterB>::Pointer m_B;
  <Type> m_<Param>{};
};
```
There is no `DynamicThreadedGenerateData` and no pixel loop unless a piece has R1.5 approval (R3.5).

### Python script shape (in `reference/python-scripts.md`)
```python
"""<one line: what this runs>. Docs: <name>.md"""
from pathlib import Path
import itk, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt

out = Path(__file__).with_name(Path(__file__).stem + "_outputs"); out.mkdir(exist_ok=True)
image = itk.imread("data/input.nrrd", itk.F)
result = itk.<name>_image_filter(image, <param>=…)        # wrapped composite filter
print(f"<metric>: {…}")

fig, ax = plt.subplots(1, 2, figsize=(8, 4))
ax[0].imshow(itk.array_view_from_image(image)[mid], cmap="gray"); ax[0].set_title("input")
ax[1].imshow(itk.array_view_from_image(result)[mid], cmap="gray"); ax[1].set_title("result")
fig.savefig(out / "result.png", dpi=150, bbox_inches="tight")
```
Rules: no `argparse` unless the user needs CLI inputs; no classes; no `plt.show()`; no HTML.

## Diagrams (Story 9, issues #3 and #4)

Two kinds of diagram, both **Mermaid in Markdown** (R9.5), both maintained by the skill as part of normal work.

**1. Project architecture: `ARCHITECTURE.md` at the project root (R9.1, R9.2)**
- Created by `init-project.sh` from `templates/ARCHITECTURE.md`: a `flowchart LR` skeleton plus a `## Changelog` section.
- The node conventions (in `reference/diagrams.md`):
  - input data are stadium nodes `([input.nrrd])`
  - composite filters are rectangles labelled with the class and module, `[itk::LungMaskImageFilter<br/>modules/LungSegmentation]`
  - approved tier-2 steps are hexagons `{{ants.registration}}`
  - scripts are subroutine nodes `[[scripts/segment_lungs.py]]`
  - outputs are parallelograms `[/mask.nrrd/]`
- **When it's updated:** any change that adds, removes, reorders or rewires a module, filter, tier-2 step or script. The diagram and a dated changelog line are updated *in the same change*.
- **How it's enforced:**
  - The implementation task template has a "Diagrams" task.
  - The Phase 3 gate summary has to say whether `ARCHITECTURE.md` changed.
  - `Doctor` checks it (below).

**2. Algorithm diagram: one per composite filter (R9.3, R9.4)**
- `new-module.sh` writes `modules/<Module>/README.md` from `templates/module/README.md`, replacing cookiecutter's README. It holds a one-paragraph description, a `flowchart LR` of the filter's internals, a parameter table, and the input/output image types.
- The diagram shows: input image (type) → each internal ITK filter in order, with its key parameter values → `GraftOutput` → output image (type). An approved hand-coded piece is drawn with a dashed border and its approval reference.
- The **same** Mermaid block goes into the spec's `design.md` under "Composite filter(s)". The design template gets a placeholder block for it.
- When the internals change, both copies are updated (R9.4). The design is the source; the README is copied from it.
- Note: `itk-module.cmake` reads `README.md` as the module `DESCRIPTION`, so the Mermaid text ends up in the module description too. That's harmless (it's only used for documentation), so it's accepted.

**3. `Doctor` check (R9.6)**
New check 6 in `itk-doctor.sh`, reported as **WARN** so it doesn't block a build:
- `ARCHITECTURE.md` is missing, or has no ```` ```mermaid ```` block.
- A directory under `modules/` isn't named anywhere in `ARCHITECTURE.md`.
- A `modules/<Name>/README.md` is missing or has no ```` ```mermaid ```` block.

**Files changed or added**
| File | Change |
|---|---|
| `templates/ARCHITECTURE.md` | new |
| `templates/module/README.md` | new |
| `reference/diagrams.md` | new: conventions, the update triggers, examples of both diagrams |
| `scripts/init-project.sh` | also places `ARCHITECTURE.md` |
| `scripts/new-module.sh` | writes the module README from the template |
| `scripts/itk-doctor.sh` | check 6 |
| `templates/spec/design.md` | Mermaid placeholder per composite filter; the pipeline section points at `ARCHITECTURE.md` |
| `templates/spec/tasks.md` | a "Diagrams" task |
| `reference/sdd.md` | design must contain each filter diagram; implementation must update `ARCHITECTURE.md`; the gate summary mentions diagram changes |
| `SKILL.md` | rule 10 (diagrams); reference table row |

## Definitions, data contract and parameter register (Stories 10–11, issues #9 and #7)

**Principle.** Every choice that can change a computed image or number is written in a spec, has an ID, has a reason, and was decided by the user. Claude may *propose*, and is required to say so.

### 1. Requirements template: `Definitions` + `Data contract` (R10.1–R10.6)
`templates/spec/requirements.md` replaces "Data & physical space" with:

```markdown
## Definitions
| ID | Term | Operational definition | Why | Status |
|---|---|---|---|---|
| D1 | Foreground | voxels with label 1; everything else is background | mask convention of the input data | user |
| D2 | Connected | 26-neighbourhood (face, edge or vertex adjacency) | oblique 1-voxel vessels break under 6-conn | (proposed) |
| D3 | Branch point | skeleton voxel with ≥ 3 skeleton neighbours under D2; adjacent ones merge into one node | — | TBD-USER |

### Topology checklist   (only when masks / labels / skeletons / graphs / meshes / point sets are involved)
- [ ] Connectivity: D… / n/a: <reason>
- [ ] Holes & cavities: …   - [ ] Cycles: …   - [ ] Junction merging: …
- [ ] Endpoint / branch / spur rules (sizes in mm): …   - [ ] Graph representation: …   - [ ] Image boundary: …

## Data contract
| Dataset | Role | Pixel type × dim | Labels / units | Coordinates & geometry | Resampling | Format |
|---|---|---|---|---|---|---|
| `ct` | input | `short` × 3 | HU | LPS; anisotropic spacing allowed; direction honoured | none | NRRD |
| `mask` | output | `unsigned char` × 3 | 0 bg, 1 vessel (D1) | same grid as `ct` | — | NRRD |
```

- The **Status** column is one of `user`, `(proposed)` or `TBD-USER`. The data contract uses the same markers inline.
- Acceptance criteria use D-ids for domain terms (R10.2).

`reference/definitions.md` (new) holds:
- the rules above
- the **topology checklist** with what each item means
- the ITK equivalent where there is one. For example, the `FullyConnected` flag on connectivity-aware filters: `false` = face neighbours only (4 in 2D, 6 in 3D), `true` = all neighbours (8 in 2D, 26 in 3D). The checklist says to verify each such mapping in the filter's header or Doxygen, never from memory.
- worked examples: vessel skeleton, connected-component counting, surface mesh

### 2. Design template: `Parameter register` (R11.1–R11.6, R11.9)
`templates/spec/design.md` gets this section, and the Composite filter(s) table's "Exposed parameters" column now refers to P-ids:

```markdown
## Parameter register
| ID | Component | Parameter | Value | Units | Basis | Justification / source | Decided by |
|---|---|---|---|---|---|---|---|
| P0 | all ITK filters | ProcessObject: NumberOfWorkUnits, ReleaseDataFlag, … | defaults | — | itk-default-accepted | don't affect output values for these deterministic filters | proposed |
| P1 | ConnectedComponentImageFilter | FullyConnected | true | — | definition | D2 (26-conn) | user (design 2026-..) |
| P2 | SmoothingRecursiveGaussianImageFilter | Sigma | 0.5 | mm | literature | [<bibkey>] <page/section>: <what the source says that fixes this value> | proposed |
| P3 | … | NumberOfHistogramBins | 128 (default) | bins | itk-default-accepted | 12-bit CT range / 128 ≈ 32 HU per bin, finer than tissue contrast | proposed |
```

- **Fixed column order**, one parameter per row, the ID in the first column, so `spec-check` (#13) and provenance (#12) can parse it without a second file.
- **Basis vocabulary** (R11.2): `definition`, `literature`, `data-derived`, `itk-default-accepted`, `user-decision`, `sensitivity-tested`. Each has a required justification form, given in `reference/parameters.md`.
- **Decided by** is `proposed`, `TBD-USER`, `user <date>` or `user (design <date>)`.

`reference/parameters.md` (new) covers:
- **Enumerating parameters without trusting recall** (until #8 automates it). Read the class header and every superclass up to `ImageToImageFilter`, from `build/ITK-src` if present, otherwise the GitHub source at the pinned SHA. List every `itkSet*Macro`, `itkBooleanMacro` and public `Set*` method, then record the command used in the Library search table.
- The `ProcessObject` group rule (R11.4): stochastic or sampling parameters (metric sampling, random seeds, multi-threaded stochastic optimizers) always get their own row, plus a fixed seed.
- Units (R11.3): physical first. `UseImageSpacing`-style flags are parameters in their own right.
- Tier-2 calls (each keyword argument) and approved hand-coded pieces (each constant) are registered the same way.
- The code-comment convention (R11.7, below) and the change rule (R11.8).

`templates/references.bib` (new) is an empty BibTeX file with one example comment. `init-project.sh` places it (R11.9).

### 3. Gate behaviour (R10.5, R10.6, R11.5, R11.6) — `reference/sdd.md`
Before offering a requirements or design gate:
1. **Collect blockers:** every `TBD-USER` in Definitions, the Data contract or the register.
2. **Ask them** with AskUserQuestion, up to 4 per call, repeated until none remain:
   - each question names the item, Claude's candidate values with one-line consequences, and "Other" for the user's own value and reason
   - answers are recorded as `user <date>`, with the user's reason as the justification
3. **Only then** show the gate. The summary includes a table of **every `(proposed)` item verbatim** (ID, value, units, basis, justification), headed "Approving accepts these proposals."
4. **On Approve:**
   - in the register, `proposed` becomes `user (design <date>)`
   - in Definitions, `(proposed)` becomes `user`

This is enforced by instructions only until #11 (hooks) and #13 (`spec-check`) exist. The design states this openly.

### 4. Code convention (R11.7)
**C++.** In `itkFilter.hxx`/`.h`, every member default and every `Set*` call on an internal filter carries a P-id comment:
```cpp
itkSetMacro(Sigma, double);           // P2
double m_Sigma{ 0.5 };                // P2
m_Labeler->SetFullyConnected(true);   // P1
```

**Python.** Every keyword argument that affects results carries one:
```python
mask = itk.vessel_mask_image_filter(ct, sigma=0.5)  # P2
```

- The approved value appears in the C++ default **and** explicitly in the script call, so the run is self-describing and #12 can check it.
- Display-only arguments (colormap, figsize, window/level for display) are exempt, and are marked `# display` for clarity.

`composite-filter.md`, `python-scripts.md` and the `itkFilter.hxx` / `itkFilter.h` skeletons show this convention.

### 5. Change rule (R11.8)
Changing a register value after approval reopens `design.md`: status back to draft, a changelog line, and the design gate again, before the code changes. `sdd.md` Phase 3 says this explicitly: "a new number is a design change".

### Files changed or added
| File | Change |
|---|---|
| `templates/spec/requirements.md` | Definitions + topology checklist + Data contract (replaces Data & physical space) |
| `templates/spec/design.md` | Parameter register; composite table refers to P-ids |
| `templates/references.bib` | new |
| `reference/definitions.md` | new |
| `reference/parameters.md` | new |
| `reference/sdd.md` | Phase 1/2 contents; pre-gate blocker questions; proposed-items table; change rule |
| `reference/composite-filter.md`, `reference/python-scripts.md` | P-id comment convention |
| `templates/module/itkFilter.h`, `itkFilter.hxx` | P-id comments in the skeleton |
| `scripts/init-project.sh` | places `references.bib` |
| `SKILL.md` | rule 11 "Nothing unspecified"; reference rows |

## spec-check and mechanical approvals (Stories 12–13, issues #13 and #11)

**Principle: enforce mechanically, not in prose.** Every script here is standard-library Python 3, so the hook runs with the system `python3` and needs no Pixi env or ITK.

### Components
| File | Role |
|---|---|
| `scripts/speclib.py` | shared code: project-root detection, frontmatter, section and Markdown-table parsing, ID extraction (with range expansion `R10.1–R10.4`), SHA-256, `approvals.json` load and validity |
| `scripts/spec-check.py <slug> [--phase P]` | the lint and traceability report (R12.1–R12.6); exit 1 on any ERROR |
| `scripts/approve.py <slug> <phase>` | the user's approval (R13.1) |
| `scripts/gate-guard.py` | PreToolUse hook (R13.4, R13.5) |
| `scripts/spec-status.sh` | now prints the hash-based state: `approved` / `STALE` / `draft` (R13.2) |
| `templates/claude-settings.json` | the project hook config; `init-project.sh` places it as `.claude/settings.json` |
| `templates/pixi.toml` | new tasks `SpecCheck` (args `slug`) and `Approve` (args `slug`, `phase`) |
| `scripts/itk-doctor.sh` | checks 7–8: spec-check on every spec, hook installed, stale approvals |
| `scripts/tests/` | `unittest` suites for all three scripts, with fixture builders (R12.8, R13.8) |

### Approval record and validity (R13.1, R13.2)
`specs/<slug>/approvals.json` is append-only history; the latest record per phase counts:
```json
{"approvals": [{"phase": "design", "file": "design.md", "sha256": "…", "approver": "<git user.name>",
  "date": "2026-12-21", "git_head": "<sha or null>", "based_on": {"phase": "requirements", "sha256": "…"}}]}
```
- A phase is **valid** when three things hold:
  - its file's SHA-256 equals the latest record's
  - the previous phase is valid
  - `based_on.sha256` equals the previous phase's current record. Re-approving requirements therefore invalidates the design until the design is re-approved.
- Otherwise the phase is `STALE` if a record exists, or `draft` if none does.
- The frontmatter `status` is kept for readability only. spec-check warns when it says `approved` but the hash says otherwise.
- Only `git config user.name` is stored as the approver, never the email.

`approve.py` takes these steps, in this order:
1. Validate the arguments.
2. Require the previous phase to be valid.
3. Run spec-check for this phase; refuse on any ERROR.
4. List every proposed item.
5. Rewrite the markers:
   - `(proposed)` → `user`
   - a register `| proposed |` → `| user (<phase> <date>) |`
   - frontmatter `status: approved`, `approved: <date>`
6. Hash the rewritten file and append the record.
7. Print the result and the next step.

### Hook: `gate-guard.py` (R13.4, R13.5)
Configured in the project's `.claude/settings.json`: `PreToolUse`, matcher `Write|Edit|MultiEdit|NotebookEdit|Bash`, command `python3 "@SKILL_DIR@/scripts/gate-guard.py"`.
- **Input:** stdin JSON `tool_name`, `tool_input` (`file_path`, `content`, `new_string`, `command`) and `cwd`; `CLAUDE_PROJECT_DIR` is available.
- **Output:** exit 2 with a reason on stderr blocks the call and shows Claude the reason. Exit 0 allows it, with the normal permission flow continuing.
- **Project detection:** walk up from the target path (or `cwd`) to a directory with `specs/` and a `pixi.toml` that names `ITK_SKILL_DIR`. If none is found, exit 0 (R13.5).
- **"Implementation open":** some spec has a valid design approval and no valid implementation approval.
- **Rules:**
  - (a) code paths `modules/`, `scripts/`, `tests/` are blocked unless implementation is open
  - (b) `specs/*/approvals.json` is always blocked
  - (c) blocked when the new text (`content` / `new_string`) matches `^status:\s*approved` in `specs/**.md`
  - (d) `.claude/settings*.json` is always blocked
  - (e) blocked when a Bash command matches `approve\.py|pixi run Approve|approvals\.json`
  - (f) blocked when a Bash command names `modules/`, `scripts/` or `tests/` **and** a write operator (`>`/`>>` other than to `/dev/null`, `tee`, `sed -i`, `cp`, `mv`, `rm`, `mkdir`, `touch`, `ln`, `new-module.sh`, `open(… 'w'`), while implementation is closed
- **Fails open:** an internal error gives exit 1 (non-blocking, visible to the user) with `gate-guard internal error (allowed): …`.
- **The `!` question:** the hook docs don't say whether `!` commands go through PreToolUse. So the instruction is: run Approve **in a terminal** (your tmux pane), or try `! pixi run Approve …`. If rule (e) blocks it, use the terminal. This gets verified on first use (#16).

### spec-check rules (R12.2–R12.6)
- **Criteria:**
  - a criterion is the `- **Rn.m**` line plus its indented continuation lines
  - EARS means the criterion contains `SHALL`, and one starting with `IF` also contains `THEN`
  - the domain-term list and the vague-word list are module constants
- **Tables:** parsed by header. Register rows are `| P<n> |` rows under `## Parameter register`; struck rows `~~P4~~` are skipped. A placeholder is a cell matching `^<.*>$`.
- **Literature:** keys are `[key]`, resolved against `@type{key,` in `references.bib`. A locator is one of `§ p. pp. sec section ch. chapter eq. table fig`.
- **C++:** checked per line, with full-line comments skipped. The patterns are `itkSet\w*Macro\(`, a non-empty `m_\w+\{…\}` and `->Set\w+\(`. Exempt: `Set\w*Input\w*`, `GraftOutput`, `// wiring`. Required marker: `//\s*P\d+`.
- **Python:** `ast` + `tokenize`. For each call keyword and each numeric-literal positional argument, a marker must appear in a comment on a line the argument spans, or on the call's last line:
  - markers are `# P<n>` and `# display`, and in `tests/` also `# R<n.m>` (a tolerance belongs to its criterion until #10 adds test IDs)
  - exempt: calls on `plt`/`ax`/`axs`/`axes`/`fig`, builtins, and `mkdir`/`savefig`/`write_text`
- **Tests:**
  - every pytest `test_*` function must cite an R-id in its body or in the 2 lines above it
  - every `modules/*/test/*.cxx` must cite an R-id in the file
- **"Code exists"** means some `modules/*/itk-module.cmake` or `scripts/*.py` is present.

### Gate procedure change (R12.7, R13.3) — `reference/sdd.md`
Before a gate:
1. `pixi run SpecCheck <slug>`.
2. Paste the report unedited.
3. With any ERROR there is no Approve option; fix the errors or ask about them first.

On **Approve**, Claude doesn't edit the status. It asks the user to run `pixi run Approve <slug> <phase>` in their terminal, then checks `spec-status.sh` and continues only when that shows `approved`. Reopening an approved document means Claude sets `status: draft` and logs it. The hash then shows the change regardless.

### Limits, stated in `reference/approvals.md` (R13.7)
- Bash write detection is pattern-based. An obfuscated command could get past it.
- Claude could, in principle, find another route around the hook.
- What is guaranteed:
  - approvals are hash-bound
  - `approvals.json` is committed
  - every change to an approved document shows up as `STALE`
  - every edit to `approvals.json` shows up in `git log`

  The promise is **detectability**, not impossibility.

## Test-first verification (Story 14, issue #10)

### Test plan format (R14.1, R14.2, R14.6) — `templates/spec/design.md`
The Testing strategy section becomes:
```markdown
## Test plan
| ID | Covers | Input | Expected | Tolerance | Tolerance basis | Justification |
|---|---|---|---|---|---|---|
| V1 | R1.1, D4 | Y phantom, 0.5 mm iso | analytic: 1 branch point, 3 endpoints | exact | analytic-bound | counts are integers; the topology is exact by construction |
| V2 | R1.2, D7 | capsule L=20 mm r=2 mm; spacings 0.25/0.5/1 mm | analytic: centreline length 20 mm | ±1 voxel diagonal (mm) | convergence-study | error shrinks with spacing: V2 records all three |
| V3 | R1.2 | V2 phantom × {anisotropic, rotated, translated} | analytic: same as V2 | ±1 voxel diagonal (mm) | analytic-bound | invariance (R14.5) |
| V4 | R1.3 | `ref_masks` (data contract) | reference: Dice vs. annotation | ≥ 0.85 | literature | [key] §x inter-rater Dice |
```
- **Fixed 7 columns.**
- **Expected** must start with `analytic:` or `reference:` (R14.3).
- **Tolerance** is `exact` or contains a number, with units.
- **Tolerance basis** is one of `analytic-bound`, `convergence-study`, `literature`, `user-decision`. `literature` follows the same bib/locator rule as the register.

### Phantoms (R14.3–R14.5) — `templates/tests/phantoms.py`, placed at `tests/phantoms.py`
Pure NumPy over **physical** coordinates; `itk` is used only to wrap the result as an image.
```python
g = grid(size=(64, 64, 64), spacing=(0.5, 0.5, 0.5), origin=(0, 0, 0), direction=None)
mask, truth = sphere(g, center=(16, 16, 16), radius=8)       # truth: volume_mm3, endpoints, branch_points, cycles
mask, truth = capsule(g, a=(6, 16, 16), b=(26, 16, 16), radius=2)   # centreline_mm = |b - a|
mask, truth = y_bifurcation(g, junction=…, ends=[…, …, …], radius=…) # branch_points = 1, endpoints = 3
mask, truth = torus(g, center=…, major=…, minor=…)            # cycles = 1, volume = 2π²Rr²
mask, truth = box(g, lo=…, hi=…); empty(g); full(g)
for name, gv in variants(g):    # isotropic, anisotropic (×(1, 1, 3)), rotated 30° about z, translated origin
    ...
image = to_image(mask, g)       # itk image with spacing/origin/direction set
```
- Physical point of index `i`: `origin + D · (spacing ⊙ i)`. Arrays are in z,y,x order, matching `itk.array_view_from_image`.
- **`truth`** is a dict of closed-form values. `volume_mm3` is the continuous volume. The voxelised volume converges to it, and that's what the convergence tolerance covers.
- The skeleton-related truths (endpoints, branch points, cycles, centreline length) describe the **continuous** shape, as definitions D-x would. Whether a thinning result matches them is exactly what the test checks.
- `to_image` uses `itk.image_view_from_array` and sets spacing, origin and direction. The `itk.matrix_from_array` call is verified on first real use (#16), since ITK isn't installed here.

`reference/testing.md` (new) covers:
- the catalogue with formulas
- independence: never build a phantom with a filter under test
- the invariance recipe
- the four tolerance bases, with worked examples
- "never loosen a tolerance to pass"
- the red-first procedure
- the real-data layer

### Ordering and the hook (R14.8, R14.9)
- **Tasks template order:**
  - S1 project
  - S2 phantoms
  - S3 pytest tests from the plan, run them, paste the **red** output into `tasks.md`
  - S4 module scaffold + filter
  - S5 build, then the tests turn green
  - S6 scripts
  - S7 diagrams
  - S8 freeze/doctor

  Tasks are renamed `S<n>` (steps) so they can't be confused with V-ids or with MRI T1/T2.
- **`gate-guard.py` rule (g):** when a spec is in implementation and `speclib.unimplemented_v_ids(root, slug)` is non-empty, block:
  - Write/Edit under `modules/` except `modules/*/test/`
  - Bash `new-module.sh` / `cookiecutter`
  - Bash writes into `modules/`

  The message lists the missing V-ids.
- **`speclib.py` gains:**
  - `plan_v_ids(design_text)`: V-ids from the Test plan table
  - `tests_v_ids(root)`: V-ids cited by pytest `test_*` functions (body + the 2 lines above), found with `ast`
  - `unimplemented_v_ids(root, slug)`

### spec-check additions (R14.10)
- **Design:**
  - malformed plan row (≠ 7 columns, duplicate ID)
  - placeholder or empty cell
  - `Expected` without `analytic:`/`reference:`
  - tolerance not `exact` and without a number
  - basis outside the vocabulary
  - `literature` without a bib key + locator
  - Covers citing an unknown R-id or D-id
  - an R-id with no V-id
  - a missing `## Test plan` section
- **Tests, when a plan exists:**
  - each `test_*` must cite an existing V-id; R-id citation alone no longer counts
  - once code exists, every V-id needs a test
  - "untested R-id" is computed through the plan
- **Markers:** in `tests/`, `# V<n>` is accepted for literals and kwargs; `# R<n.m>` stays accepted for specs without a plan.

### Stale-on-change (R14.11)
No new code. The plan lives in `design.md`, so editing a tolerance changes its hash. The design becomes STALE, `implementation_open` goes false, and the hook closes code writes until the user re-approves. `testing.md` and `approvals.md` say so.

### Files
| File | Change |
|---|---|
| `templates/spec/design.md` | Testing strategy → Test plan table |
| `templates/spec/tasks.md` | `S<n>` steps in red-first order, red-output slot |
| `templates/tests/phantoms.py` | new |
| `scripts/init-project.sh` | places `tests/phantoms.py` |
| `scripts/speclib.py`, `spec-check.py`, `gate-guard.py` | V-id parsing; plan checks; rule (g) |
| `scripts/tests/` | fixture gets a plan; new tests for plan rules and rule (g); `test_phantoms.py` (skipped without NumPy; itk part skipped without itk) |
| `reference/testing.md` | new |
| `reference/sdd.md`, `approvals.md`, `SKILL.md`, `composite-filter.md`, `python-scripts.md` | test-first rule; pointers |

## Run provenance (Story 15, issue #12)

Checked on 2026-12-21 against ITK 5.4.5 Python (the local `/opt/anaconda3` install; ITK 6.0 is confirmed in #16):
- `itk.ImageIOFactory.CreateImageIO(path, itk.CommonEnums.IOFileMode_ReadMode)` + `ReadImageInformation()` gives size, spacing, origin, direction and pixel type **without reading the pixels**.
- Getters return Python `bool` / `float` / `int`, or ITK array types (`itkSize3`, `itkVector…`) that iterate as lists.
- `itk.<Filter>.New(image, Radius=2)` stores `[2, 2, 2]`: ITK broadcasts a scalar across dimensions. The comparison has to allow for that.
- `itk.Version.GetITKVersion()` returns `"5.4.5"`.

### Components
```mermaid
flowchart LR
  S[scripts/&lt;stem&gt;.py] -- "start(__file__, inputs)" --> H[scripts/itk_provenance.py]
  H -- "finds spec, checks approval" --> SL[scripts/itk_speclib.py<br/>= skill speclib.py]
  SL --> D[specs/&lt;slug&gt;/design.md<br/>register · composite table · Scripts]
  SL --> A[specs/&lt;slug&gt;/approvals.json]
  S -- "check(filter, …)" --> H
  H -- "Get&lt;Param&gt;() read-back" --> F[running filter objects]
  H --> J[&lt;stem&gt;_outputs/provenance.json]
  H --> O[stdout block → .md Outputs]
```

| File | Role |
|---|---|
| `scripts/itk_provenance.py` (skill) → `scripts/itk_provenance.py` (project) | the helper. Copied by `init-project.sh` (R15.10). |
| `scripts/speclib.py` (skill) → `scripts/itk_speclib.py` (project) | the same standard-library parser, copied under a project-unique name. The helper imports `itk_speclib`, falling back to `speclib` when run from the skill (tests). |
| `scripts/speclib.py` | new shared functions: `register_rows`, `composite_rows`, `script_paths`, `getter_name`, `parse_value`, `values_equal`. spec-check and the helper use the **same** comparison code. |
| `scripts/spec-check.py` | three new rules (R15.9); the two copied files are exempt from the P-id lint and don't count as "code exists". |
| `scripts/init-project.sh` | copies the two files. |
| `scripts/itk-doctor.sh` | check 9: SHA-256 of each copy vs the skill's; WARN on drift (R15.10). |

### Script shape (two helper lines, R15.1)
```python
"""<one line>. Docs: <name>.md"""
from pathlib import Path
import itk, matplotlib
import itk_provenance
matplotlib.use("Agg"); import matplotlib.pyplot as plt

run = itk_provenance.start(__file__, inputs=["data/ct.nrrd"])   # refuses without an approved design
image = itk.imread("data/ct.nrrd", itk.F)
f = itk.VesselMaskImageFilter.New(image, Sigma=0.5)              # P2
f.Update()
run.check(f)                       # read back, compare, write provenance.json; exits 1 on mismatch
mask = f.GetOutput()
...                                # print values, save figure (after the check, so no figure from a mismatched run)
```
Scripts use the **object form** (`.New(…)`, `Update()`) instead of the functional `itk.vessel_mask_image_filter(…)`, because the functional form returns only the image and there is nothing left to read back. Script-level values that no filter holds (a tier-2 seed, a computed radius) are passed by P-id: `run.check(f, P7=seed)`. They're compared the same way, with source `script`.

### What a filter owns (R15.2)
For each object passed to `check`:
1. `cls = obj.GetNameOfClass()`
2. If a Composite filter row's Class (with `itk::` and template arguments stripped) equals `cls`, its P-ids are the Exposed column plus the Fixed internal column.
3. Otherwise its P-ids are the register rows whose Component (with backticks, `itk::` and template arguments stripped) equals `cls`. This covers a stock ITK filter called directly from a script.
4. If neither gives any P-ids, the result is an `unregistered component` mismatch. A filter with no registered parameters is itself an unspecified choice.
5. For each P-id, `getattr(obj, getter_name(parameter))()`, where `getter_name("Labeler.FullyConnected") == "GetLabelerFullyConnected"`. A missing attribute is a `no getter` mismatch.
6. P0 (the `ProcessObject` group) is never read back (R11.4).

### Composite getters (R15.2, `reference/composite-filter.md`, `templates/module/itkFilter.h`)
```cpp
itkSetMacro(Sigma, double);   // P2
itkGetConstMacro(Sigma, double);                                   // P2  exposed: macro getter
bool GetFullyConnected() const { return m_Labeler->GetFullyConnected(); }   // P1  fixed: reads the internal filter
```
The fixed getter reads the internal filter, so it reports what the internal filter actually holds. Wrapping exposes these `const` methods automatically. They are wrapped methods of the composite, so no `.wrap` change is needed.

### Value comparison (R15.3): `speclib.parse_value` / `values_equal`
Applied to the register Value with backticks and a trailing ` (default)` removed:

| Register text | Parsed as | Equal when |
|---|---|---|
| `true` / `false` (any case) | bool | effective `is` the same bool |
| integer or decimal (`2`, `0.5`, `1e-3`) | number | `float(e) == float(r)` (float64), **or** `np.float32`-style equality via `struct` round-trip (`struct.unpack('f', struct.pack('f', x))`, standard library) |
| `[a, b, c]` or `(a, b, c)` | list | same length, element-wise by the rules above |
| a scalar, compared against an iterable effective value | — | every element equals the scalar (ITK's broadcast; see the findings above) |
| anything else (`ZeroFluxNeumann`, `Linear`) | string | `str(e)`, or `e.name` if present, equals it exactly (enum spelling in ITK 6 is confirmed in #16) |
| basis `data-derived` | formula | not compared; recorded as `derived` with the effective value |

No tolerance enters anywhere: float32 equality is "the same decimal stored in a `float` member", not "close".

### Approval and spec lookup (R15.5)
`start()` runs `find_root(script)`. It looks for the spec whose design's `## Scripts` table lists `scripts/<stem>.py`. It refuses with exit 2 and a message on stderr if:
- no design lists the script, or more than one does;
- `phase_state(spec_dir, "design") != "approved"` (draft or STALE);
- the script isn't inside an ITK-skill project.

It loads the register and the composite table from that approved file, so the comparison is always against the hashed text the researcher approved.

### Recording (R15.6–R15.8)
- **git:**
  - `git rev-parse HEAD`
  - `git status --porcelain -- modules scripts tests specs`, ignoring `scripts/*_outputs/`: the run's own outputs don't make it dirty
  - no git, or no commit → `commit: null, dirty: true, reason`
- **ITK:**
  - the pin from `pixi.toml` (`ITK_GIT_TAG` / `ITK_GIT_SHA`, read by regex; the source of truth, independent of how the script was launched)
  - the run-time version from `itk.Version.GetITKVersion()`, or `null` if that call fails
- **Environment:** SHA-256 of `requirements.txt` and `pixi.lock` (`null` if absent).
- **Inputs:** SHA-256 for every path given to `start`. If ITK can read the header, also the image block. Otherwise `image: null`, for example for a CSV.
- **The dirty warning** is the first line printed by `start()`, so it is at the top of the copied stdout.
- **The block** is printed by `check()`:
  ```
  provenance: specs/demo design 3f2a9c1e0b7d (approved 2026-12-21) · commit 9b1c2d3e4f5a (clean) · ITK 6.0.0 (pin v6.0.0 1234abcd5678)
  inputs: data/ct.nrrd 7d4e2a1b9c0f
  parameters: 3 match, 1 derived, 0 mismatch → scripts/demo_outputs/provenance.json
  ```

### `provenance.json` (data model)
```json
{
  "schema": "itk-skill-provenance/1",
  "status": "ok | mismatch",
  "script": "scripts/demo.py",
  "time_utc": "2026-12-21T14:03:11Z",
  "python": "3.13.5", "platform": "macOS-15.2-arm64-arm-64bit",
  "git": {"commit": "9b1c…", "dirty": false, "dirty_files": []},
  "itk": {"pin_tag": "v6.0rc01", "pin_sha": "3b55…", "runtime_version": "6.0.0"},
  "environment": {"requirements.txt": "sha256…", "pixi.lock": "sha256…"},
  "spec": {"slug": "demo", "design_sha256": "3f2a…", "approved": "2026-12-21", "approver": "JakeKitzmann"},
  "inputs": [{"path": "data/ct.nrrd", "sha256": "7d4e…",
              "image": {"size": [512, 512, 300], "spacing": [0.7, 0.7, 1.25], "origin": [0, 0, 0],
                        "direction": [[1,0,0],[0,1,0],[0,0,1]], "component": "float", "pixel": "scalar"}}],
  "parameters": [{"id": "P2", "component": "VesselMaskImageFilter", "parameter": "Sigma", "register": "0.5",
                  "effective": 0.5, "source": "VesselMaskImageFilter.GetSigma", "result": "match"}],
  "mismatches": []
}
```
`effective` is JSON-native: an ITK array becomes a list, and an enum becomes its name. The approver is the git `user.name` from the approval record, never an email.

### spec-check rules (R15.9)
| Rule | Check | When |
|---|---|---|
| `provenance-missing` | each `scripts/<x>.py` in a design's Scripts table that exists calls `itk_provenance.start(` and `.check(` (AST: attribute calls) | code phase |
| `getter-missing` | for each composite row whose `modules/<Module>` exists, each owned P-id (except P0) has `Get<Name>` in that module's headers, as `itkGet\w*Macro\(\s*<Name>\b` or `\bGet<Name>\s*\(` | code phase |
| `p-value` | on a code line (`modules/**/*.h|hxx`, `scripts/*.py`, `tests/**/*.py`) whose comment cites `P<n>` with a literal, non-`data-derived` register Value: the line's literals (C++: numbers with an optional `f`, `true`/`false`; Python: AST constants on that line) must include one that `values_equal`s the register value. Lines with no literal (`SetSigma(m_Sigma)`) are skipped; the initialiser line that holds the literal is checked instead. | code phase |

### Files changed or added
| File | Change |
|---|---|
| `scripts/itk_provenance.py` | new |
| `scripts/speclib.py` | register/composite/scripts parsing; `getter_name`, `parse_value`, `values_equal` |
| `scripts/spec-check.py` | rules above; exemptions for the copied files |
| `scripts/init-project.sh`, `scripts/itk-doctor.sh` | copy the files; drift check 9 |
| `scripts/gate-guard.py`, `reference/approvals.md` | rule (h); rules table row |
| `scripts/tests/test_gate_guard.py` | rule (h) cases |
| `scripts/tests/fixtures.py` | fixture gets a Composite filter table, a Scripts table, getters in the header, and a provenance-using script |
| `scripts/tests/test_provenance.py` | new (stand-in filters; git temp repo; a real-ITK case skipped without `itk`) |
| `scripts/tests/test_spec_check.py` | cases for the three rules |
| `reference/provenance.md` | new: API, schema, ownership and comparison rules, limits |
| `reference/python-scripts.md`, `templates/script.md` | object-form skeleton with the two lines; Outputs shows the block and the dirty warning |
| `reference/composite-filter.md`, `templates/module/itkFilter.h` | getters for exposed and fixed parameters |
| `templates/spec/design.md` | note under Composite filter(s) and Scripts: the getter convention, and that every script is checked |
| `reference/sdd.md`, `SKILL.md` | Phase 3 points to provenance; one reference-table row |

### Limits (stated in `reference/provenance.md`)
- Read-back sees what the filter object holds. A composite could hold a value and still not pass it to the internal filter in `GenerateData()`. The fixed-getter rule (read the internal filter) narrows that gap, and the V-id tests against phantoms are what close it.
- Python-side values are checked statically (`p-value`) or by `check(…, P7=…)`. A value computed and used without a P-id comment is caught by the existing `p-id-py` rule, not by provenance.
- `provenance.json` can't be edited by Claude through its tools (gate-guard rule h, R15.13). As with `approvals.json`, a determined workaround through an unusual shell command is possible. The guard makes tampering visible and deliberate; it doesn't make it impossible.

### Gate-guard rule (h) (R15.13)
- **File tools:** a path under the project whose name is `provenance.json` and whose parent folder ends in `_outputs` is blocked: "provenance.json is written only by itk_provenance when a script runs".
- **Bash:** a command naming `provenance.json` together with a `WRITE_OPS` match is blocked. Reading it (`cat`, `python -m json.tool`) and running scripts (`pixi run Run x`) are allowed.
- Rule (h) holds in every phase, like rule (b).

## Independent conformance review (Story 16, issue #14)

### Flow (`reference/sdd.md` Phase 3, after the last task)
```mermaid
flowchart LR
  A[all tasks ticked] --> B["review.py bundle &lt;slug&gt;<br/>→ build/review/&lt;slug&gt;-bundle.md"]
  B --> C["Agent (general-purpose, fresh)<br/>reads ONLY the bundle"]
  C --> D["report text<br/>→ build/review/&lt;slug&gt;-report.md (verbatim)"]
  D --> E["review.py record &lt;slug&gt;<br/>→ specs/&lt;slug&gt;/review.md<br/>header: hashes + fingerprint"]
  E --> F{findings?}
  F -- none --> G["Deviations: None (review n)"]
  F -- yes --> H["question per finding:<br/>fix code / reopen design / dismiss + reason"]
  H -- fix --> B
  H -- reopen --> I[design gate]
  H -- dismiss --> J[Deviations row]
  G --> K["spec-check --phase implementation clean → gate shows review.md + report unedited"]
  J --> K
```

### `scripts/review.py`
| Command | Does |
|---|---|
| `review.py bundle <slug> [--root DIR]` | Writes `build/review/<slug>-bundle.md` and prints its path. Refuses if the design isn't `approved`. The bundle holds, in order: (1) the reviewer prompt from `reference/review.md`; (2) the approved `requirements.md`; (3) the approved `design.md`; (4) the spec-check report for the implementation phase, with review rules off; (5) the diff, `git diff <design record's git_head> -- modules scripts tests`, plus the full text of untracked files there. If the record has no `git_head`, every file in those folders is given in full. It never includes `tasks.md` or `approvals.json`. |
| `review.py record <slug> <report-file> [--root DIR]` | Validates the report format (below) and writes `specs/<slug>/review.md`: a header, then the report **byte-for-byte**. It refuses a report with neither a findings table nor the line `No findings.`, and a finding with an unknown category. |

The bundle lives under `build/`, which is gitignored: it is a working file, not a record.

### Reviewer prompt (`reference/review.md`, fixed text, R16.2)
The prompt says:
- **Role:** you are an independent conformance reviewer. Use only the bundle. Do not open other files, and do not run code.
- **Checks:**
  - every R-id, against the code and tests
  - every P-id: its value, its units, and where it's used
  - every Composite filter row: internal filters, order, owned P-ids, getters
  - every V-id: is the test's input, expected value and tolerance the plan's?
  - every library call outside ITK, against the Library search table's approvals
- **Output:** exactly the format below; nothing else.

```
## Findings
| ID | Category | Location | Spec (quoted) | Code does |
|---|---|---|---|---|
| F1 | deviation | modules/Vessel/include/itkVesselMaskImageFilter.hxx:42 | P3 "FullyConnected = true" | calls SetFullyConnected(false) |

## Checked
<one line per R-id, P-id, V-id: ok / see F<n> / unverifiable>
```
If there are no findings, the `## Findings` section contains only `No findings.` Categories are `deviation`, `uncovered`, `weak-test`, `unapproved` and `unverifiable`.

### `review.md` header (R16.3), written by `review.py record`
```
---
review: 2                                  # increments on each record
date: 2026-12-21
commit: 9b1c2d3e4f5a…                      # git HEAD at record time (null without git)
requirements_sha256: …                     # of the approved files, checked against approvals.json
design_sha256: …
code_fingerprint: …                        # speclib.code_fingerprint(root)
---
<report, verbatim>
```
`speclib.code_fingerprint(root)` is the SHA-256 of `"\n".join(f"{path}\t{sha256(file)}")` over the sorted files under `modules/`, `scripts/` and `tests/`. It excludes `*_outputs/` and `__pycache__/` folders, and `*.pyc`. Running scripts doesn't change it; any edit to the code does.

### `tasks.md` `## Deviations` (R16.4)
```
## Deviations
| Review | Finding | Category | Resolution |
|---|---|---|---|
| 1 | F1 | deviation | fixed |
| 2 | F1 | uncovered | dismissed by user 2026-12-21: logging only, no effect on outputs |
```
or `None (review 2)` when the current review has no findings. Valid resolutions are `fixed`, `design reopened YYYY-MM-DD`, and `dismissed by user YYYY-MM-DD: <reason>`, where the reason is non-empty.

### spec-check rules (R16.7)
They apply in the implementation phase. They are **ERROR** when spec-check runs with `--phase implementation`, which is what `approve.py implementation` uses, or when every `- [ ]` in `tasks.md` is ticked. While tasks are still open they are **WARN** (`review pending`), so Doctor and mid-work checks stay usable.

| Rule | Check |
|---|---|
| `review-missing` | `specs/<slug>/review.md` is absent |
| `review-stale-spec` | the header's requirements or design hash ≠ the current approved record's sha256 |
| `review-stale-code` | the header's `code_fingerprint` ≠ the current fingerprint |
| `deviations-missing` | no `## Deviations` section, or one with neither rows nor a `None` line |
| `deviation-unresolved` | a finding of the current review has no row for (review n, F-id); or that row says `fixed` (a re-review must no longer report it); or a row's resolution doesn't match the valid forms; or `dismissed` has no reason |

`approve.py` already refuses on any ERROR, so acceptance can't be recorded for unreviewed, changed or unresolved code.

**Amendment (found during implementation; approved by the user 2026-12-21):** the review rules are skipped for a spec whose implementation is already validly approved. The fingerprint covers the whole project, so without this, later work on spec B would make accepted spec A show `review-stale-code` for ever. The acceptance record is what binds A's review, and editing A's documents makes the acceptance STALE, which brings the rules back.

### Gate guard: rule (i), the mechanism behind R16.3
- File-tool writes to `specs/*/review.md` are blocked: the header is the script's.
- A Bash command naming `review.md` with a write operation is blocked, unless it is `review.py record`.
- `build/review/*` is writable: that's where the verbatim report is saved before `record`.

### Gate (R16.5, R16.6)
- A question is asked for each finding: *Fix the code* / *Reopen the design* / *Dismiss (give a reason)*. Findings are never bundled into the gate question.
- The implementation gate message starts with `review.md` (in full) and the spec-check report, both pasted unedited. Claude's own summary comes after them.
- Accept is offered only when `spec-check --phase implementation` is clean.

### Files
| File | Change |
|---|---|
| `scripts/review.py` | new: `bundle`, `record` |
| `scripts/speclib.py` | `code_fingerprint`, `review_header`, `deviation_rows`, `review_findings`, `tasks_all_done` |
| `scripts/spec-check.py` | the five rules; strict/lenient by phase and ticks |
| `scripts/gate-guard.py`, `reference/approvals.md` | rule (i) |
| `reference/review.md` | new: the prompt (the text `bundle` embeds), the flow, the formats, the limits (R16.8) |
| `templates/spec/tasks.md` | S9 conformance review; `## Deviations` section |
| `reference/sdd.md`, `SKILL.md` | Phase 3 step and gate; rule 14 and a reference row |
| `scripts/tests/fixtures.py`, `test_review.py`, `test_spec_check.py`, `test_gate_guard.py` | tests (R16.9) |

### Limits (R16.8, in `reference/review.md`)
- **Same model family.** The reviewer is independent of the implementation history, not of the model's blind spots.
- **Verbatim is a procedure.** The fingerprint proves *which code* was reviewed. It doesn't prove that the report text wasn't changed before `record`.
- **The bundle is the reviewer's whole view.** A reviewer could still open other files, and the prompt tells it not to.
- **Review adds to tests (Story 14) and provenance (Story 15); it doesn't replace them.**

## Data model
- **`requirements.txt`:**
  ```
  # Generated by freeze-requirements.py on <date>. Regenerate with: pixi run Freeze
  matplotlib==3.x.y
  numpy==2.x.y
  …                                   # every Python distribution in the env, exact pins
  # --- Built from source by the SuperBuild ---
  # ITK          v6.0rc01  3b55097784eb724c3ba6d44bf5565128a8c88e0e
  # ITK remote modules: RANSAC Thickness3D …
  # --- Non-Python tools (conda-forge, from pixi.lock) ---
  # cmake 4.x.y | cxx-compiler 1.x.y (clang 19.x) | ninja 1.x.y | swig 4.x.y | castxml 0.8.x | ccache 4.x.y | python 3.13.x
  ```
  The Python pins come from `importlib.metadata.distributions()`. The tool versions come from `pixi list --json`. The ITK lines come from `git -C build/ITK-src rev-parse HEAD`, checked against `ITK_GIT_TAG`/`ITK_GIT_SHA`, plus the SuperBuild cache's `ITK_REMOTE_MODULES`.
- **Companion `.md`** (`templates/script.md`): `# <name>` / `**Date implemented:** YYYY-MM-DD` / `## Implementation` / `## Algorithms` (a table of filter, built-in or custom, key parameters, guide section) / `## Outputs` (embedded PNGs + a fenced block of the exact stdout from the run) / `## Changelog`.
- **"Library search" table** (in each feature's `design.md`):

  | Step | Tier-1 search (command → hits) | Tier-1 verdict | Tier-2 considered | Chosen | Approval |
  |---|---|---|---|---|---|

## Error handling
| Condition (req) | Behavior |
|---|---|
| No ITK or tier-2 implementation for a piece (R1.5) | Stop. Ask a separate AskUserQuestion: "Hand-code <piece>?", listing the candidates checked. Options: Approve hand-coding / Reject (redesign or drop the step). Record the answer in the Library search table. |
| A tier-2 library is proposed (R1.4) | Separate AskUserQuestion naming the step, library and function, the ITK candidates and their shortfalls, and any SimpleITK/PyPI-`itk` dependency. Options: Approve this use / Reject. Never bundled with a gate. |
| Wrapping warns about unwrapped base classes or types (R4.3) | `build-modules.sh` greps the build log for wrapping `WARNING` lines and exits non-zero if it finds any. Usual fix: add the missing `itk_wrap_*` instantiations. |
| Script fails or writes no output (R6.6) | Outputs section reads `_Not run: <error>_`. Fix the script or report the failure. |
| `requirements.txt` out of sync (R7.5) | `Doctor` runs `freeze-requirements.py --check`; on a mismatch it prints the diff, regenerates the file and reports it. |
| SuperBuild ITK missing, or built from a different commit (R7.10) | `Build` and `Doctor` check that `build/ITK-build/ITKConfig.cmake` exists and that `git -C build/ITK-src rev-parse HEAD` equals `ITK_GIT_SHA`. Otherwise they say so and offer `pixi run SuperBuild`. They never fall back to another ITK. |
| `import itk` resolves outside `build/ITK-build` (finding 6) | `Doctor` fails if `itk.__file__` isn't under `build/ITK-build`, or if any `itk`/`itk-*` distribution is installed in the env. Fix: remove the package or the `[itk]` extra. |
| A `v6.0.0` tag now exists (R7.7) | `Doctor` runs `git ls-remote --tags` (when online) and reports that the pin should move. Changing `ITK_GIT_TAG`/`ITK_GIT_SHA` and re-running `SuperBuild` does it. |
| Effective parameter differs from the register, has no getter, or the filter is unregistered (R15.4) | `check()` writes `provenance.json` with `status: mismatch` and the rows, prints them, and exits 1. Outputs follow R6.6. |
| Script's design is draft or STALE, or no single design lists it (R15.5) | `start()` exits 2 with the reason on stderr. Nothing runs. |
| Working tree dirty (R15.7) | The run goes ahead. `dirty: true` plus the files; `WARNING: results from uncommitted code: …` is printed first. |
| Project copies of the helper differ from the skill's (R15.10) | Doctor check 9 WARNs and names the file. Re-copy with `init-project.sh --force` (or by hand). |
| Review reports findings (R16.5) | One question per finding (fix / reopen design / dismiss with reason); Accept withheld until `spec-check --phase implementation` is clean. |
| Code or spec changed after the review (R16.7) | `review-stale-code` / `review-stale-spec` ERROR; run the review again. |
| Malformed reviewer report (R16.2) | `review.py record` refuses and writes nothing; re-run the reviewer. |

## Testing strategy
1. **Script checks** in scratch directories:
   - `guide-search.sh`: a known term returns its known section.
   - `freeze-requirements.py --check`: a stale file exits 1.
   - `itk-doctor.sh`: a fake SHA mismatch fails with a message, and so does a stray PyPI `itk`.
   - `new-module.sh`: the output has no RandomVariate files, no `pyproject.toml` and no `DATA{}`.
   - `build-modules.sh`: a missing ITK gives a clear error.
2. **SuperBuild spike (T1):** a real `pixi run SuperBuild` at `v6.0rc01` in an example project, then `pixi run Link` and `python -c "import itk; print(itk.__file__, itk.Version.GetITKVersion())"`.
3. **End-to-end example project:** a small composite filter, "smooth then Otsu threshold" (`SmoothingRecursiveGaussianImageFilter` → `OtsuThresholdImageFilter`).
   - `pixi run Build` makes it importable as `itk.<Name>ImageFilter`.
   - `pixi run Test` and `pixi run TestPython` pass.
   - A script runs via `pixi run Run`, and its `.md` is filled from that real run.
   - `pixi run Freeze` writes `requirements.txt`, and `pixi run Doctor` passes.
4. **Behavioral checks of `SKILL.md`** in a fresh Claude Code session:
   - (a) An image request triggers the skill and `/spec`.
   - (b) An ICP request leads to ITK point-set registration, not hand-coding.
   - (c) A request that would need MONAI produces the separate R1.4 approval question.

5. **Provenance (Story 15):** `scripts/tests/test_provenance.py` runs without an ITK build, using stand-in filter classes with `GetNameOfClass` and getters:
   - a match writes `status: ok` and exits 0
   - a value mismatch, a missing getter and an unregistered filter each exit 1 with that row
   - float32 equality, scalar broadcast, bool strictness, enum names and `derived` rows
   - a dirty temp git repo is flagged, and the warning is the first stdout line
   - draft, STALE and unlisted scripts are refused
   - one real-ITK case (`MedianImageFilter` Radius, header metadata from a written `.nrrd`) runs where `itk` imports (5.4.5 locally), and is skipped otherwise

6. **Conformance review (Story 16):** `scripts/tests/test_review.py` covers these cases:
   - the bundle contains the prompt, both approved docs, the report and the diff, and no `tasks.md`
   - `record` writes the header with a correct fingerprint and the body byte-for-byte, and refuses malformed reports
   - the fingerprint ignores `*_outputs/` and changes on a code edit
   - each spec-check rule (missing, stale spec, stale code, Deviations missing/empty, unresolved, `fixed` while still reported, dismissal without a reason), plus strict vs lenient
   - rule (i) blocks and allows

## Alternatives considered
- **Reviewer = the `/code-review` skill.** Rejected by the user (R16.1): it looks for bugs, not conformance, and doesn't take the spec as its only context.
- **Reviewer writes `review.md` itself.** Rejected: the header (hashes, fingerprint) must come from a script, and the reviewer gets no write tools by instruction.
- **Global finding IDs instead of (review, F-id).** Rejected: keeping the reviewer's own numbering keeps the report verbatim.
- **A `GetEffectiveParameters()` map on each composite (C++ `std::map`)**. Rejected: it needs STL map wrapping, and a hand-maintained map can drift from the real getters. The register's Parameter column plus `getter_name` is one convention, and spec-check enforces it.
- **A "Read back" column in the register.** Rejected: it adds a ninth column whose content follows mechanically from the Parameter cell.
- **Intercepting `Set*` calls in Python** (wrapping `itk.*.New`). Rejected: it records what was asked, not what the object holds, and it can't see C++ internals.
- **The helper imported from the skill.** Rejected by the user (R15.10): runs must reproduce without the skill.
- **Phantoms built with ITK spatial objects** (`SpatialObjectToImageFilter`). Rejected as the default: it uses ITK to make the ground truth for ITK code, and it has no torus primitive. Closed-form NumPy indicators are simpler and independent. The ITK route stays available, documented as an alternative.
- **Gate guard as a global hook in `~/.claude/settings.json`.** Rejected: a per-project `.claude/settings.json` is versioned with the project, visible to the researcher, and only active where it applies.
- **Frontmatter `status` as the approval record** (the previous design). Rejected: Claude can write it, and it doesn't bind to content.
- **Register in a separate `parameters.yaml`** (machine-readable). Rejected: it splits the design across two files, and the user reviews Markdown. The fixed-column table is just as parseable for #12/#13.
- **Register only exposed parameters** (the old "Exposed parameters" column). Rejected: silent defaults inside composite filters are exactly the hidden choices Story 11 exists to surface.
- **A. Prebuilt ITK (conda-forge or PyPI):** rejected. conda-forge has wrapping off and no 6.x (finding 2), and PyPI has only 6.0b2.
- **B. Per-project wheels via scikit-build-core:** rejected (R4.2). They'd be invisible to `import itk` (finding 4), and they're unnecessary once ITK is built from source.
- **C. One shared ITK build per tag across projects:** rejected by the user in favor of per-project SuperBuilds (R7.8). Per-project costs build time, but it isolates each project's modules. ccache offsets part of the cost.
- **D. Modules built inside the SuperBuild as more `ExternalProject_Add` steps:** this would make one command build everything, but the user wants `SuperBuild` and `Build` as separate steps. Keeping them separate also means a filter change never re-checks the ITK tree.
- **E. Modules inside ITK's source tree (`build/ITK-src/Modules/External/<Name>` + `-DModule_<Name>=ON`):** every module change would mean reconfiguring ITK. Kept as the fallback if T5 shows external-module wrapping doesn't register.

## Risks & spikes
| Risk | Check | Fallback |
|---|---|---|
| ITK `v6.0rc01` wrapping build fails on macOS arm64 with these tools | T1 | Try ITK `main` at a recorded SHA; report to the user |
| `Module_ITKTestKernel=ON` with `BUILD_TESTING=OFF` doesn't give external modules a test driver | T1 + T5 | `BUILD_TESTING=ON` in the SuperBuild (longer) |
| External-module wrapping doesn't register in `itk.Configuration` | T5 | Alternative E |
| `$HOME` / `$PIXI_PROJECT_ROOT` not expanded in `[activation.env]` | T3 | Set them inside the task commands instead |
| ccache gets few cross-project hits (absolute paths in generated wrapping code) | Measured on the second example project; not blocking | Accept the full build time |
| The 5.4 guide's advice is outdated for 6.0 | Migration-guide overlay; `SKILL.md` says it wins | — |

## Traceability
| Requirement | Satisfied by | Verified by |
|---|---|---|
| R1.1 | `SKILL.md` description (trigger terms) | Behavioral check 4a |
| R1.2 | `SKILL.md` rules; `library-tiers.md` order | Behavioral check 4b |
| R1.3 | `guide-search.sh`, `itk-search.py`; Library search table | Script checks; example design has the table |
| R1.4 | `library-tiers.md` approval question; Error handling row | Behavioral check 4c |
| R1.5 | `library-tiers.md` hand-coding question; Error handling row | Behavioral check 4b |
| R1.6 | `SKILL.md` integrator rule; recipe has no pixel loops | Review of the example filter |
| R1.7 | `library-tiers.md` list, without SynthSeg/SynthStrip (finding 7) | Review |
| R1.8 | `library-tiers.md` qualification checklist inside the R1.4 question | Review |
| R1.9 | `SKILL.md` + `library-tiers.md` exclusion | Review; behavioral check |
| R1.10 | `SKILL.md` rule: `itk` only in project code | Review of the example scripts |
| R1.11 | `python-scripts.md` conversion rules | Example script review |
| R2.1 | `SKILL.md` lifecycle section + `reference/sdd.md` (built into the same skill; I/O-only exception) | Behavioral check 4a |
| R2.2 | `templates/spec/requirements.md` (Data & physical space) | Example project's `requirements.md` |
| R2.3 | `templates/spec/design.md` (Library search, approvals) | Example project's `design.md` |
| R3.1 | `composite-filter.md` skeleton | Example filter compiles |
| R3.2 | `new-module.sh` (ITKModuleTemplate; `pyproject.toml` removed) | Script check |
| R3.3 | `composite-filter.md` style checklist | Review of the example filter |
| R3.4 | Local-baseline test from `new-module.sh`; `Test` task | `pixi run Test` passes |
| R3.5 | `composite-filter.md` (only with R1.5 approval) | Review |
| R3.6 | `composite-filter.md` `GenerateData` + `GraftOutput` | Example filter + test |
| R4.1 | `composite-filter.md` wrap patterns; template `wrapping/` | Example builds and wraps |
| R4.2 | `Build` → `build-modules.sh` with `-DITK_DIR=build/ITK-build`; wrapping written into the SuperBuild's `itk` package (finding 3) | `import itk; itk.<Name>ImageFilter` works; no module wheel in `pip list` |
| R4.3 | `build-modules.sh` warning scan | Example build log |
| R4.4 | `tests/test_<name>.py` pattern; `TestPython` task | `pixi run TestPython` passes |
| R5.1 | `python-scripts.md` | Example script |
| R5.2 | `python-scripts.md` + `SKILL.md` rule | Review |
| R6.1 | `python-scripts.md` (`.py` only) | Review |
| R6.2 | Script shape (≈20 lines, Agg, savefig) | Review of the example script |
| R6.3 | `templates/script.md` | Example `.md` |
| R6.4 | Run-then-document procedure; `Run` task | Example `.md` Outputs match a real run |
| R6.5 | `<stem>_outputs/` in the script shape | Example outputs folder |
| R6.6 | Error handling row | Script check with a failing script |
| R6.7 | Change procedure + `.md` Changelog | Review |
| R7.1 | `init-project.sh` + `templates/pixi.toml`; `pixi.lock` committed | Example project |
| R7.2 | `pixi-project.md` rules | Review |
| R7.3 | Tasks `SuperBuild`, `Build`, `Test`, `TestPython`, `Run`, `Freeze`, `Doctor`, `Link` | `pixi task list` in the example |
| R7.4 | `freeze-requirements.py` | Example `requirements.txt` |
| R7.5 | `freeze-requirements.py --check` in `Doctor` | Script check |
| R7.6 | SuperBuild `GIT_TAG ${ITK_GIT_SHA}` + `ITK_WRAP_PYTHON=ON` | T1 |
| R7.7 | `Doctor` tag check + `superbuild.md` bump procedure | Review; manual check when 6.0.0 is tagged |
| R7.8 | Per-project `SuperBuild/` + `pixi run SuperBuild`; ccache dir shared | T1; second example project |
| R7.9 | `requirements.txt` ITK section | Example `requirements.txt` |
| R7.10 | `Build`/`Doctor` existence + SHA checks | Script check with a fake mismatch |
| R8.1 | `guide/` (text + INDEX only) | `du -sh guide`; no PDFs |
| R8.2 | `guide-search.sh`; designs cite sections; migration-guide overlay | Example design cites §8.6 |
| R8.3 | `SKILL.md`: read only the matching sections | Review |
| R9.1 | `templates/ARCHITECTURE.md` + `init-project.sh` | Static review; first project run DEFERRED |
| R9.2 | `reference/diagrams.md` triggers; tasks-template "Diagrams" task; Phase 3 gate summary; `Doctor` check 6 | Static review |
| R9.3 | `templates/module/README.md` + `new-module.sh`; design-template placeholder | Static review |
| R9.4 | `reference/diagrams.md` (design is source, README copied) | Static review |
| R9.5 | Mermaid-only in all templates and `diagrams.md` | Static review |
| R9.6 | `itk-doctor.sh` check 6 | `bash -n`; run DEFERRED |
| R10.1–R10.4 | Requirements template Definitions/checklist/Data contract; `reference/definitions.md` | Static review |
| R10.5, R10.6 | `sdd.md` pre-gate blocker questions + proposed-items table | Static review; mechanical in #11/#13 |
| R11.1–R11.4 | Design-template register; `reference/parameters.md` | Static review |
| R11.5, R11.6 | `sdd.md` gate behaviour | Static review; mechanical in #11/#13 |
| R11.7 | P-id convention in skeletons, `composite-filter.md`, `python-scripts.md` | Static review; checked by #13 |
| R11.8 | `sdd.md` change rule | Static review |
| R11.9 | `templates/references.bib` + `init-project.sh` | `bash -n`; scratch run of `init-project.sh` |
| R12.1–R12.6 | `spec-check.py` + `speclib.py` | `scripts/tests/test_spec_check.py` (a seeded defect per rule + a clean fixture) |
| R12.7 | `pixi.toml` SpecCheck, Doctor check 7, `sdd.md` gate | Static review; `bash -n` |
| R12.8 | `scripts/tests/` | `python3 -m unittest` |
| R13.1, R13.2 | `approve.py`, `speclib.py` validity, `spec-status.sh` | `test_approve.py` (approve → valid, edit → stale, chain invalidation, refusal on ERROR) |
| R13.3 | `sdd.md`, `SKILL.md` rule 12 | Static review |
| R13.4, R13.5 | `gate-guard.py`, `templates/claude-settings.json`, `init-project.sh` | `test_gate_guard.py` (each rule blocks/allows; non-project passthrough; fail-open) |
| R13.6 | Doctor check 8 | `bash -n` |
| R13.7 | `reference/approvals.md` | Static review |
| R13.8 | `scripts/tests/` | `python3 -m unittest` |
| R14.1, R14.2, R14.6, R14.10 | Test plan template; spec-check plan rules | `test_spec_check.py` new cases |
| R14.3–R14.5 | `phantoms.py`, `testing.md` | `test_phantoms.py` (volumes, counts, invariance, convergence) |
| R14.7 | Test plan `reference:` rows; `testing.md` | Static review |
| R14.8 | tasks template S1–S8 | Static review |
| R14.9 | `gate-guard.py` rule (g), `speclib.unimplemented_v_ids` | `test_gate_guard.py` new cases |
| R14.11 | hash chain (existing); docs | `test_gate_guard.py`: editing the plan closes the gate |
| R14.12 | `scripts/tests/` | `python3 -m unittest` |
| R15.1, R15.6, R15.8 | `itk_provenance.start/check`, JSON schema | `test_provenance.py` (record fields, block, ok exit) |
| R15.2 | ownership rules, `getter_name`, composite getter convention | `test_provenance.py` (composite + stock + unregistered + missing getter) |
| R15.3 | `speclib.parse_value` / `values_equal` | `test_provenance.py` comparison cases |
| R15.4 | `check()` mismatch path | `test_provenance.py` (exit 1, rows in JSON) |
| R15.5 | `start()` approval lookup | `test_provenance.py` (draft, STALE, unlisted refused) |
| R15.7 | dirty detection, warning first | `test_provenance.py` (temp git repo) |
| R15.9 | spec-check `provenance-missing`, `getter-missing`, `p-value` | `test_spec_check.py` new cases |
| R15.10 | `init-project.sh` copies; Doctor check 9 | scratch `init-project.sh` run; `bash -n` |
| R15.11 | `reference/provenance.md` and pointers | Static review |
| R15.12 | `scripts/tests/` | `python3 -m unittest` |
| R15.13 | `gate-guard.py` rule (h) | `test_gate_guard.py` (Write/Edit blocked, Bash write blocked, read and run allowed) |
| R16.1 | `review.py bundle`; `sdd.md` Phase 3 step (Agent tool, general-purpose) | `test_review.py` (bundle contents, no tasks.md) |
| R16.2 | `reference/review.md` prompt + format; `record` validation | `test_review.py` (malformed refused) |
| R16.3 | `review.py record` header; `code_fingerprint`; gate-guard (i) | `test_review.py`; `test_gate_guard.py` |
| R16.4 | tasks template Deviations; `deviation_rows` | `test_spec_check.py` |
| R16.5, R16.6 | `sdd.md` gate procedure | Static review |
| R16.7 | spec-check review rules | `test_spec_check.py` |
| R16.8 | `reference/review.md` limits | Static review |
| R16.9 | `scripts/tests/` | `python3 -m unittest` |
| NFR1 | Skill in this repo's `.claude/skills/itk`, symlinked into `~/.claude/skills/` | `ls -la ~/.claude/skills/itk` |
| NFR2 | `platforms = ["osx-arm64", "linux-64"]`; POSIX shell scripts | macOS run; Linux not tested this round |
| NFR3 | `SKILL.md` ≤150 lines; detail in `reference/` | `wc -l` |
| NFR4 | All tools via Pixi (including `git`); no sudo or brew | Review of the scripts |
| NFR5 | Warning in `SKILL.md`/`superbuild.md`; `SuperBuild` run in the background; `Build` never triggers it | T1 |

## Changelog
- 2026-12-21 Initial draft (shared ITK build per tag).
- 2026-12-21 Removed scikit-build-core and wheels; modules build directly into ITK.
- 2026-12-21 Rewritten around a per-project CMake SuperBuild through Pixi: `pixi run SuperBuild` builds ITK at the pinned SHA under `build/`, and `pixi run Build` builds `modules/*` into it. Dropped `itk-build.sh`, `BUILD_INFO` and the shared-tree collision handling. Added `init-project.sh`, `build-modules.sh`, a shared ccache and the `v6.0.0` tag check in `Doctor`.
- 2026-12-21 Approved.
- 2026-12-21 Skill location changed to this repo's `.claude/skills/itk/` (NFR1).
- 2026-12-21 Merged the `/spec` skill into this one: `reference/sdd.md`, `templates/spec/`, `scripts/spec-status.sh`; `spec-addendum.md` removed.
- 2026-12-21 Approved (final gate).
- 2026-12-21 Added the Diagrams section for Story 9 (issues #3 and #4).
- 2026-12-21 Diagrams design approved.
- 2026-12-21 Added the Definitions / data contract / parameter register design (Stories 10–11).
- 2026-12-21 Stories 10–11 design approved.
- 2026-12-21 Added the spec-check and mechanical approvals design (Stories 12–13); verified hook semantics against the Claude Code hooks docs.
- 2026-12-21 Stories 12–13 design approved.
- 2026-12-21 Added the test-first verification design (Story 14); tasks become S-steps.
- 2026-12-21 Story 14 design approved.
- 2026-12-21 Added the run provenance design (Story 15); checked the ITK Python calls on 5.4.5.
- 2026-12-21 Design gate: added gate-guard rule (h) for R15.13 (user choice). Story 15 design approved.
- 2026-12-21 Added the independent conformance review design (Story 16).
- 2026-12-21 Story 16 design approved.
- 2026-12-21 Reopened during T22: amendment, review rules skipped for specs whose implementation is validly approved (whole-project fingerprint would otherwise go stale on later specs' work).
- 2026-12-21 Amendment approved; design re-approved.
