---
spec: itk-skill
phase: requirements
status: approved
approved: 2026-12-21
---

# Requirements — ITK skill

## Overview
When writing image analysis or processing code, Claude tends to reach for whatever library is convenient (NumPy, scikit-image, OpenCV, SciPy), which leads to inconsistent, hard-to-validate code that isn't spatially aware. This skill makes **ITK the first line** for all image work, with established libraries such as ANTs and MONAI second and hand-coding a last resort that needs specific approval. Claude's job is to **wire together existing filters**, not to design or re-implement algorithms. Every piece of image-processing work starts with spec-driven development (`/spec`). Every ITK pipeline, meaning a chain of existing ITK filters, is packaged as a **C++ ITK composite filter** in an ITK module, **wrapped for Python** with ITK's wrapping system so they load as `itk.<FilterName>`, and **used from Python** through that wrapping. The Python side is small, plain `.py` scripts that run the algorithm and show the results, each with a companion `.md` that documents it and records its real outputs. Each project's environment is managed with **Pixi**, and a `requirements.txt` records the software versions. The ITK Software Guide in this repo is the reference Claude consults. The skill is for the user (a researcher doing image analysis) working in Claude Code.

## User stories & acceptance criteria

### Story 1 — ITK first, hand-coding last
As a researcher, I want Claude to build image pipelines by wiring together existing, validated implementations (ITK first, then established libraries such as ANTs and MONAI) and never by hand-coding algorithms those libraries already provide, so that my results rest on tested code and stay spatially correct (origin, spacing, direction).

*Motivating incident:* in a previous project ICP was implemented by hand, although ITK provides it (point-set registration with `itk::EuclideanDistancePointMetric` and an optimizer; Software Guide "Registration › Point Set Registration"). This story exists to prevent that.

- **R1.1** WHEN the user asks for code that reads, writes, processes, segments, registers, filters or measures images THE SYSTEM SHALL activate the ITK skill.
- **R1.2** WHEN choosing how to implement an image operation THE SYSTEM SHALL follow this order and SHALL NOT move to a later tier until the earlier ones have been checked:
  1. **ITK:** core ITK classes and filters, plus ITK remote modules (for example ITKElastix `itk-elastix` for registration, TubeTK for tubular structures, and other `itk-*` packages).
  2. **Established libraries:** the eligible tier-2 list (R1.7), or another library that meets the qualification rule (R1.8). Every use requires manual approval (R1.4).
  3. **Hand-coding (last resort):** writing the algorithm logic itself. This requires specific approval (R1.5).
- **R1.3** WHEN checking a tier THE SYSTEM SHALL actually search it (the Software Guide index, ITK class and module names, and the library's API docs), not rely on memory. It SHALL record what it found, including near-matches, in the design document's "Library search" section.
- **R1.4** WHEN THE SYSTEM proposes using a tier-2 library for any step (whether on the R1.7 list or qualifying under R1.8) THE SYSTEM SHALL get the user's **manual approval** for that specific use, in a separate question rather than as part of a gate approval. The question names the step, the library and function proposed, the ITK candidates that were considered, and why each falls short. Without that approval, THE SYSTEM SHALL NOT use the library. Being on the R1.7 list makes a library eligible, not pre-approved.
- **R1.5** IF no ITK or tier-2 implementation covers a piece of the work THEN THE SYSTEM SHALL ask for **specific approval** to hand-code it, in a separate question rather than as part of a gate approval. The question names exactly what would be hand-coded, the candidates that were checked, and why none fits. Without that approval, THE SYSTEM SHALL NOT hand-code it.
- **R1.6** THE SYSTEM SHALL act as an integrator: it wires together existing filters and library calls, and sets their parameters. It SHALL NOT design novel algorithms, and SHALL NOT re-implement standard ones (for example ICP, Otsu, region growing, demons, connected components) that exist in ITK, ANTs or MONAI.
- **R1.7** The eligible tier-2 libraries are (each use still needs approval under R1.4):
  - **Registration:** ANTs (ANTsPy), greedy (`picsl-greedy`).
  - **Deep learning and segmentation:** MONAI, nnU-Net (inference with pretrained models), TotalSegmentator, TorchIO.
  - **Neuroimaging:** NiBabel, DIPY, SynthSeg / SynthStrip, nilearn.
  - **Geometry and measurement:** VTK / PyVista, Open3D (point clouds, used only after ITK point-set registration has been ruled out), PyRadiomics.
  - **DICOM:** pydicom / highdicom (tags, DICOM SEG and SR). Plain DICOM image I/O stays in ITK.
- **R1.8** A library that isn't on the R1.7 list qualifies as tier 2 only if it is (a) actively maintained, (b) widely used or peer-reviewed, (c) installable through Pixi (conda-forge or PyPI), and (d) keeps physical-space metadata or converts cleanly to and from ITK images. THE SYSTEM SHALL state how it meets each point in the R1.4 approval question and in the design's "Library search" section. A library that fails any point counts as hand-coding (R1.5).
- **R1.9** THE SYSTEM SHALL NOT use array-only libraries (scikit-image, OpenCV, `scipy.ndimage` and similar) for image operations, because they drop spacing, origin and direction. Using them for non-image math on extracted values (for example statistics on a measurement table) is allowed.
- **R1.10** THE SYSTEM SHALL use one ITK Python binding, the `itk` package. It SHALL NOT use SimpleITK directly in project code. Tier-2 libraries that use SimpleITK internally (for example PyRadiomics, TorchIO) are fine, with conversion at the boundary under R1.11.
- **R1.11** WHEN image data moves between ITK and NumPy or a tier-2 library THE SYSTEM SHALL keep image metadata (origin, spacing, direction) intact, for example via `itk.image_view_from_array` plus copying the metadata, `itk.array_view_from_image`, or the library's own ITK conversion functions.

### Story 2 — Always spec-driven
As a researcher, I want all image-processing work to go through spec-driven development, so that requirements and design are agreed before code is written.

- **R2.1** WHEN the ITK skill activates for new work THE SYSTEM SHALL run it through the skill's built-in spec-driven lifecycle (requirements → design → implementation, with gates). The lifecycle and the ITK rules are **one skill**, not a separate `/spec` skill.
- **R2.2** WHEN writing the requirements for ITK work THE SYSTEM SHALL capture image-specific details: dimensions, pixel types, input/output formats, and physical-space assumptions.
- **R2.3** WHEN writing the design for ITK work THE SYSTEM SHALL include a "Library search" section (R1.3) listing the ITK classes and remote modules considered, and any tier-2 library functions considered, with the chosen building block for each step of the pipeline. Any step that uses a tier-2 library SHALL reference its R1.4 approval, and any step marked for hand-coding SHALL reference its R1.5 approval.

### Story 3 — ITK pipelines as C++ composite filters
As a researcher, I want each ITK pipeline packaged in C++ as a proper ITK filter that wires existing ITK filters together, so that it is fast, pipeline-compatible and reusable.

- **R3.1** WHEN the design calls for an image operation built from ITK (anything beyond I/O) THE SYSTEM SHALL implement it as a templated C++ composite filter that derives from the right ITK base (for example `itk::ImageToImageFilter`), following the guide's "How To Write A Filter" chapter.
- **R3.2** THE SYSTEM SHALL put new filters in an ITK module created from the ITKModuleTemplate layout (`include/`, `src/` if needed, `test/`, `wrapping/`, `itk-module.cmake`, `CMakeLists.txt`). No `pyproject.toml` or other Python packaging files, following "How To Create A Module".
- **R3.3** THE SYSTEM SHALL follow the ITK Coding Style Guide: naming, `itkNewMacro`, `itkSetMacro`/`itkGetMacro`, `PrintSelf`, and the `ITK_DISALLOW_COPY_AND_MOVE` macro.
- **R3.4** THE SYSTEM SHALL write a C++ test for each filter, registered with CTest.
- **R3.5** WHERE a hand-coded piece has been approved under R1.5 and its pixel work can run in parallel THE SYSTEM SHALL implement it with `DynamicThreadedGenerateData`. Filters without an approved hand-coded piece SHALL contain no custom pixel logic.
- **R3.6** THE SYSTEM SHALL implement composite filters as an internal mini-pipeline of existing ITK filters that uses `GraftOutput`, following the guide's §8.6 "How To Write A Composite Filter". It SHALL NOT chain the filters in Python.

### Story 4 — Python wrapping built into ITK
As a researcher, I want my C++ filters wrapped so they load like any other ITK filter, so that I can call them from Python with `itk.MyFilter`.

- **R4.1** WHEN a C++ filter is created THE SYSTEM SHALL add the wrapping configuration (`wrapping/CMakeLists.txt` with `itk_wrap_module`/`itk_auto_load_submodules`, and a `<Class>.wrap` file using `itk_wrap_class`/`itk_wrap_image_filter`) for the pixel types and dimensions in the requirements.
- **R4.2** THE SYSTEM SHALL build each module directly into the project's SuperBuild ITK (R7.8), so that its wrapping becomes part of that ITK's `itk` package and `import itk; itk.MyFilter` works alongside the stock ITK filters. It SHALL NOT package modules as wheels or use scikit-build-core.
- **R4.3** IF wrapping emits warnings about unwrapped base classes or types THEN THE SYSTEM SHALL fix them before marking the task done.
- **R4.4** THE SYSTEM SHALL include a Python test (pytest) that calls each wrapped filter and checks its output against the C++ test or a known result.

### Story 5 — Use from Python
As a researcher, I want my analysis scripts in Python, calling ITK, my wrapped filters and approved tier-2 libraries, so that I keep Python ergonomics while the heavy lifting runs in C++.

- **R5.1** WHEN writing analysis or application code THE SYSTEM SHALL write it in Python (as `.py` scripts, per Story 6), using the `itk` package for I/O (such as `itk.imread` and `itk.imwrite`), the wrapped composite filters for ITK processing, and tier-2 library APIs (for example `ants.registration`, MONAI transforms) only where the user approved them under R1.4.
- **R5.2** THE SYSTEM SHALL keep Python to orchestration: I/O, parameters, calling wrapped filters and library functions, and downstream analysis or plotting of results. It SHALL NOT implement image algorithms in Python (no per-pixel loops, no hand-written numerical methods). Chains of ITK filters go into C++ composite filters (Story 3).

### Story 6 — Minimal, documented Python scripts
As a researcher, I want each Python script to be a short `.py` file that runs the algorithm and shows the result, with a Markdown file next to it recording what it does and what it actually produced, so that the code stays easy to read and the results are on record.

- **R6.1** THE SYSTEM SHALL write Python code as `.py` files only. It SHALL NOT create Jupyter notebooks (`.ipynb`) or generated HTML reports.
- **R6.2** THE SYSTEM SHALL keep each script to the minimum code needed to (a) load the input, (b) run the algorithm through the wrapped ITK filter(s), and (c) visualize and save the results. Visualization is a simple figure (for example matplotlib `imshow` of the input next to the output) and printed key values. No GUI frameworks, web dashboards, class hierarchies, or argument parsers beyond what's essential.
- **R6.3** WHEN a script is written THE SYSTEM SHALL also write a companion Markdown file with the same stem (`segment_lungs.py` → `segment_lungs.md`) containing:
  - **Date implemented** (YYYY-MM-DD).
  - **Implementation:** what the script does, step by step.
  - **Algorithms:** each ITK filter it runs, built-in or custom, with its key parameters, and the Software Guide section it comes from.
  - **Outputs:** the images and values the script produced (R6.4).
- **R6.4** WHEN the companion `.md` is written THE SYSTEM SHALL first run the script (through `pixi run`), then fill in the Outputs section from that real run: embed the saved output images as relative links (for example `![result](segment_lungs_outputs/result.png)`) and copy the printed values exactly. It SHALL NOT write outputs before the script has run, and SHALL NOT make them up.
- **R6.5** THE SYSTEM SHALL make scripts save their figures as PNG files in a folder next to the script (`<stem>_outputs/`), so the `.md` can embed them.
- **R6.6** IF the script fails or produces no output THEN THE SYSTEM SHALL fix it or report the failure, and SHALL NOT fill in the Outputs section.
- **R6.7** WHEN a script changes THE SYSTEM SHALL re-run it and update its `.md` (Outputs, and a dated entry describing the change).

### Story 7 — Reproducible environments
As a researcher, I want every project's environment tracked with Pixi and its versions recorded in a `requirements.txt`, so that results are reproducible.

- **R7.1** WHEN starting or touching an ITK project THE SYSTEM SHALL make sure there is a `pixi.toml` (or a `[tool.pixi]` section in `pyproject.toml`) and a committed `pixi.lock`.
- **R7.2** THE SYSTEM SHALL add every dependency (ITK, the C++ toolchain, CMake, Ninja, Python, test tools) through `pixi add`, and SHALL NOT use bare `pip install`, `conda install` or `brew install` for project dependencies.
- **R7.3** THE SYSTEM SHALL define Pixi tasks for the common steps, including at least **`SuperBuild`** (build ITK, R7.8), **`Build`** (build the project's ITK filters into the SuperBuild ITK, R4.2), C++ tests, Python tests, running scripts, and regenerating `requirements.txt`.
- **R7.4** WHEN dependencies change THE SYSTEM SHALL regenerate `requirements.txt` with exact versions (`name==version`) from the Pixi environment.
- **R7.5** IF `requirements.txt` doesn't match the Pixi environment THEN THE SYSTEM SHALL regenerate it, and SHALL report the mismatch.
- **R7.6** THE SYSTEM SHALL default to **ITK 6.0**, built from the ITK git repository (`https://github.com/InsightSoftwareConsortium/ITK`) at a pinned tag, with Python wrapping on (`ITK_WRAP_PYTHON=ON`). The default pin is `v6.0rc01` (commit `3b55097`), the newest 6.0 tag as of 2026-12-21.
- **R7.7** WHEN a `v6.0.0` tag exists in the ITK repository THE SYSTEM SHALL use it as the default pin in place of the release candidate.
- **R7.8** THE SYSTEM SHALL build ITK per project with a CMake **SuperBuild** run through Pixi (`pixi run SuperBuild`). The SuperBuild fetches ITK from git at the pinned tag (R7.6) and builds it with Python wrapping inside the project's build directory, using only Pixi-managed tools (compiler, CMake, Ninja, SWIG/CastXML, Python). Projects SHALL NOT share an ITK build. A shared compiler cache (ccache) MAY be used to speed up later projects.
- **R7.9** THE SYSTEM SHALL record the ITK git tag and full commit SHA in `requirements.txt` (in its commented tools section), alongside the Python pins.
- **R7.10** IF the project's SuperBuild ITK is missing or was built from a different tag or commit than the project pins THEN THE SYSTEM SHALL say so and offer to run `pixi run SuperBuild`, and SHALL NOT silently fall back to another ITK.

### Story 8 — Software Guide as reference
As a researcher, I want Claude to consult the ITK Software Guide, so that its code follows ITK's documented patterns instead of guesses.

- **R8.1** THE SYSTEM SHALL bundle the guide's section index and plain-text sections (`INDEX.md`, `text/*.txt`, about 1.8 MB) inside the skill folder, so the skill works in any repo. The PDFs SHALL NOT be bundled.
- **R8.2** WHEN designing or implementing ITK code THE SYSTEM SHALL look up the relevant guide section(s) through the index, and SHALL cite the section in the design document.
- **R8.3** THE SYSTEM SHALL read only the relevant sections, not load the whole guide into context.

### Story 9 — Diagrams that stay current (issues #3, #4)
As a researcher, I want an architecture diagram of the whole pipeline and a diagram of every algorithm, kept up to date automatically, so that I can see how the project and each filter work without reading the code.

- **R9.1** WHEN a project is initialised THE SYSTEM SHALL create `ARCHITECTURE.md` at the project root, containing a Mermaid diagram of the pipeline: inputs → each composite filter and approved tier-2 step → scripts → outputs.
- **R9.2** WHEN the pipeline changes (a module, filter, tier-2 step or script is added, removed, reordered or rewired) THE SYSTEM SHALL update the `ARCHITECTURE.md` diagram in the same change, and add a dated line to its changelog.
- **R9.3** WHEN a new algorithm (composite filter) is created THE SYSTEM SHALL add a Mermaid diagram of how it works to the module's `README.md`: its internal ITK filters in order, the exposed parameters, and the input and output image types. The same diagram SHALL be embedded in the spec's `design.md`.
- **R9.4** WHEN a composite filter's internal pipeline or parameters change THE SYSTEM SHALL update its diagram in the module `README.md` and in `design.md`.
- **R9.5** THE SYSTEM SHALL write diagrams as Mermaid in Markdown only, with no generated images and no extra dependencies.
- **R9.6** IF `ARCHITECTURE.md` is missing or doesn't mention every module in `modules/`, or a module's `README.md` has no Mermaid diagram, THEN `pixi run Doctor` SHALL report it.

### Story 10 — Definitions and data contract (issue #9)
As a researcher, I want every domain term and every data convention defined in writing before any code exists, so that the algorithm implements *my* definitions of connectivity, topology and labels, not whatever the code happens to do.

- **R10.1** WHEN writing `requirements.md` THE SYSTEM SHALL include a **Definitions** section, with one numbered entry (`D1`, `D2`, …) per domain term the acceptance criteria use (for example foreground, connected, skeleton, branch point, endpoint, spur, cycle, vessel, object, surface). Each entry is an operational definition that a test could check, plus a one-line *why*.
- **R10.2** THE SYSTEM SHALL write acceptance criteria that reference D-ids for domain terms (`… every branch point (D4) …`) rather than leaving a term undefined.
- **R10.3** WHEN the work involves binary masks, label maps, skeletons, graphs, meshes or point sets THE SYSTEM SHALL go through the **topology checklist** (`reference/definitions.md`) and either define each applicable item or mark it `n/a: <reason>`. The checklist covers:
  - neighbourhood connectivity (2D 4/8; 3D 6/18/26, or face/edge/vertex)
  - holes and cavities
  - cycles and loops
  - merging adjacent junction voxels
  - endpoint, branch-point and spur rules, with minimum lengths and sizes in physical units
  - the graph representation (what nodes, edges and edge attributes are)
  - behaviour at the image boundary
- **R10.4** THE SYSTEM SHALL include a **Data contract** section, replacing "Data & physical space". For every input and output image or dataset it records:
  - pixel type and dimension
  - label values and their meaning
  - intensity units (HU, a.u., …)
  - coordinate convention (LPS/RAS), and how spacing, origin and direction are handled, with whether anisotropic voxels are allowed
  - the interpolator used for any resampling
  - the file format
- **R10.5** IF a definition or contract item can't be inferred from the user's prompt or data THEN THE SYSTEM SHALL mark it `TBD-USER` and ask the user. It SHALL NOT fill it with an assumption, and SHALL NOT offer Approve at the requirements gate while any `TBD-USER` remains. Instead, the gate asks those questions.
- **R10.6** WHEN Claude proposes a definition or contract value (rather than the user stating it) THE SYSTEM SHALL mark it `(proposed)`, and the gate summary SHALL list every proposed item verbatim, so approving the requirements is an informed decision about each one.

### Story 11 — Parameter register (issue #7)
As a researcher, I want every parameter of every filter written down with its value, units and justification, defaults included, and decided by me, so that no result depends on a value nobody chose.

- **R11.1** WHEN writing `design.md` THE SYSTEM SHALL include a **Parameter register**: one row (`P1`, `P2`, …) per parameter of every ITK filter, approved tier-2 call and hand-coded piece in the pipeline, **including parameters left at their default**. Columns: ID, component, parameter, value, units, basis, justification/source, decided by.
- **R11.2** THE SYSTEM SHALL give each row exactly one **basis**:
  - `definition`: follows from a D-id; cite it
  - `literature`: cite a key in the project's `references.bib`, with the page or section
  - `data-derived`: a formula over input properties, such as `2 × max(spacing)`, written out
  - `itk-default-accepted`: still needs a reason why the default suits this data
  - `user-decision`: the user's stated reason
  - `sensitivity-tested`: links to the sweep result
- **R11.3** THE SYSTEM SHALL state units for every numeric value, distinguishing physical units (mm) from voxels. Where a filter supports both, it SHALL prefer physical units, or justify voxels.
- **R11.4** Parameters inherited from `itk::ProcessObject` that can't change results (`NumberOfWorkUnits`, `ReleaseDataFlag`, …) SHALL be listed together in one register group with a shared justification. Any that **can** change results (for example, threading in stochastic registration metrics) SHALL get their own row.
- **R11.5** IF a value has no justification THEN THE SYSTEM SHALL mark it `TBD-USER` and SHALL NOT offer Approve at the design gate while any remain. Instead, the gate asks the user for each value and its reason.
- **R11.6** WHEN Claude proposes a value THE SYSTEM SHALL record `decided by: proposed`, and the gate summary SHALL list every proposed row (value, units, basis, justification). On approval those rows become `user (design approval <date>)`. Rows the user chose individually record `user <date>`.
- **R11.7** THE SYSTEM SHALL use no unregistered numeric literal or enum choice that affects computed images or values. Every `Set*` call in `modules/**/*.hxx`, and every keyword argument that affects results in `scripts/*.py`, SHALL carry a comment with its P-id (`// P3`, `# P3`). Pure display settings (colormap, figure size, display window) are exempt.
- **R11.8** WHEN a register value changes after design approval THE SYSTEM SHALL treat it as a design change: reopen `design.md` (status back to draft), log it in the changelog, and re-run the design gate before the code changes.
- **R11.9** THE SYSTEM SHALL keep literature sources in `references.bib` at the project root, created by `init-project.sh`. Every `literature` row SHALL cite a key that exists there.

### Story 12 — spec-check: lint and automated traceability (issue #13)
As a researcher, I want a script, not Claude's diligence, to check that my spec is complete and that the code matches it, so that gaps and drift are caught mechanically.

- **R12.1** THE SYSTEM SHALL provide `scripts/spec-check.py <slug>` (Python standard library only), run in the project root, which checks every spec document that exists and prints a report of `ERROR` and `WARN` lines, each with its file, line and rule. It SHALL exit non-zero if there is any ERROR.
- **R12.2** For `requirements.md` it SHALL report:
  - **ERROR:** an acceptance criterion not in EARS form (WHEN/IF/WHILE/WHERE … THE SYSTEM SHALL, or THE SYSTEM SHALL …)
  - **ERROR:** any `TBD-USER`
  - **ERROR:** a cited D-id that isn't defined
  - **ERROR:** a criterion using a listed domain term (connected, connectivity, skeleton, branch point, endpoint, spur, cycle, foreground, background, object, hole, boundary, label, surface, vessel) without citing a D-id
  - **WARN:** a vague word (robust, accurate, appropriate, reasonable, small, large, fast, good, sufficient, approximately) with no number in the same criterion
  - **WARN:** a D-id defined but never cited
- **R12.3** For `design.md` it SHALL report:
  - **ERROR:** a malformed Parameter register row (not 8 columns, or a duplicate ID)
  - **ERROR:** a basis outside the vocabulary, or an empty or placeholder justification or units
  - **ERROR:** any `TBD-USER`
  - **ERROR:** a `definition` row with no existing D-id
  - **ERROR:** a `literature` row whose `[key]` isn't in `references.bib`, or that gives no page or section
  - **ERROR:** a requirement ID missing from the Traceability table
- **R12.4** For code, once a design exists, it SHALL report as ERROR:
  - in `modules/**/*.h` and `*.hxx`: an `itkSet*Macro`, a member default (`m_X{ value }`) or a `->Set*(…)` call that carries no `// P<n>`. Input/output wiring (`SetInput*`, `GraftOutput`) and lines marked `// wiring` are exempt.
  - in `scripts/*.py` and `tests/*.py`: a call keyword argument, or a numeric-literal positional argument, with no `# P<n>` or `# display`. Calls on `plt`, `ax`, `axs`, `fig` and Python builtins are exempt.
  - a P-id cited in code but not in the register
  - a P-id in the register never used in code (WARN)
- **R12.5** For tests it SHALL report:
  - **ERROR:** a pytest `test_*` function, or a C++ test file, that cites no requirement ID
  - **ERROR:** a cited requirement ID that doesn't exist
  - **WARN:** once code exists, a requirement ID with no test citing it
- **R12.6** WHEN a document is approved, spec-check SHALL report any `(proposed)` or `proposed` marker still in it as ERROR (approval converts them, Story 13).
- **R12.7** `pixi run Doctor` SHALL run spec-check on every spec, and `pixi run SpecCheck <slug>` SHALL run it on one. Before every gate, Claude SHALL run it and paste the report unedited into the gate summary, and SHALL NOT offer Approve while it reports any ERROR.
- **R12.8** spec-check SHALL have its own automated tests: fixture specs with seeded defects, one per rule, plus a clean fixture that passes. They run with `python3 -m unittest` without ITK.

### Story 13 — Approvals the researcher makes, enforced by hooks (issue #11)
As a researcher, I want approval to be an action only I can take, tied to the exact text I approved, so that responsibility for each phase is provably mine and nothing proceeds on a document that changed after I approved it.

- **R13.1** THE SYSTEM SHALL provide `pixi run Approve <slug> <phase>` (`scripts/approve.py`, standard library only), which the **user** runs. It SHALL:
  1. refuse unless the previous phase is validly approved, and spec-check reports no ERROR for this phase
  2. print every proposed item it is about to accept
  3. convert `(proposed)` → `user` and `proposed` → `user (<phase> <date>)`
  4. set `status: approved` and `approved: <date>`
  5. record the approval in `specs/<slug>/approvals.json`: phase, file, SHA-256 of the approved file, approver (`git config user.name`), date, git HEAD, and the hash of the previous phase's file it was based on
- **R13.2** A phase SHALL count as approved only while its file's SHA-256 matches its latest approval record **and** the previous phase is still validly approved. Otherwise it's **stale**. `spec-status.sh`, spec-check and Doctor SHALL show `approved`, `STALE (changed after approval)` or `draft` from these records, not from the frontmatter.
- **R13.3** Claude SHALL NOT approve. After the user picks Approve at a gate, Claude SHALL ask them to run `! pixi run Approve <slug> <phase>` and SHALL continue only once spec-status shows the phase as approved.
- **R13.4** `init-project.sh` SHALL place a project `.claude/settings.json` with a PreToolUse hook (`scripts/gate-guard.py`, standard library only, fast). It SHALL block (exit 2, with a reason Claude sees):
  - **(a)** Write/Edit under `modules/`, `scripts/` or `tests/` unless some spec has a valid design approval and no valid implementation approval (that is, it's in implementation)
  - **(b)** any Write/Edit to `specs/*/approvals.json`
  - **(c)** Write/Edit that would put `status: approved` into a spec document
  - **(d)** Write/Edit to the project's `.claude/settings*.json`
  - **(e)** Bash commands that run `approve.py` / `pixi run Approve`, or that mention `approvals.json`
  - **(f)** Bash commands that visibly write into `modules/`, `scripts/` or `tests/` (redirection, `tee`, `sed -i`, `cp`/`mv`/`rm`, `new-module.sh`) while (a) would block
- **R13.5** The hook SHALL do nothing outside ITK-skill projects (no `specs/` directory and no `pixi.toml` naming `ITK_SKILL_DIR`), and SHALL fail open, with a visible warning, on its own internal errors, so a hook bug can't wedge the session.
- **R13.6** Doctor SHALL check that the project hook is installed, and SHALL list every stale approval.
- **R13.7** The docs SHALL say plainly what this does and doesn't guarantee:
  - Bash detection is heuristic.
  - A determined bypass is possible, but it shows up as a hash mismatch or in git history (`approvals.json` is committed).
  - The guarantee is **detectability**, not impossibility.
- **R13.8** The approval tooling and hook SHALL have automated tests (approve → valid; edit → stale; chain invalidation; each hook rule blocks and allows correctly) that run with `python3 -m unittest`.

### Story 14 — Test-first verification against ground truth (issue #10)
As a researcher, I want the tests, including their expected answers and tolerances, designed and approved by me before any algorithm code exists, and checked against ground truth that the algorithm can't influence, so that a passing test means the code is right, not that the test was fitted to the code.

- **R14.1** WHEN writing `design.md` THE SYSTEM SHALL include a **Test plan** table with columns ID (`V1`, `V2`, …; V for verification — not T, which collides with T1/T2-weighted MRI and with task IDs), Covers (R-ids and D-ids), Input, Expected, Tolerance and Tolerance justification. Each tolerance states its units.
- **R14.2** THE SYSTEM SHALL cover every requirement ID with at least one V-id, and every V-id SHALL cite only existing R-ids and D-ids.
- **R14.3** THE SYSTEM SHALL derive expected values independently of the code under test:
  - from **analytic phantoms**, built from closed-form shapes evaluated on the image's physical grid, never produced by the filters being tested, with the expected value computed in closed form
  - or from a stated independent reference (annotations, a published value)
  - The Expected column says which.
- **R14.4** THE SYSTEM SHALL provide a phantom helper (`templates/tests/phantoms.py`, NumPy plus `itk` for image I/O only), placed by `init-project.sh`, and a catalogue in `reference/testing.md`:
  - sphere, capsule/cylinder segment, Y-bifurcation, torus, box, and empty/all-foreground edge cases
  - each with its analytic properties: volume, centreline length, number of endpoints and branch points, number of cycles
- **R14.5** WHEN a requirement involves physical measurements or geometry THE SYSTEM SHALL plan **invariance tests**: the same phantom under anisotropic spacing, a non-identity direction and a translated origin must give the same physical answer within tolerance.
- **R14.6** THE SYSTEM SHALL justify every tolerance with exactly one of:
  - `analytic-bound`: a stated discretisation bound
  - `convergence-study`: the result at two or more resolutions, approaching the analytic value
  - `literature`: a `[bibkey]` plus locator
  - `user-decision`: the user's reason

  A tolerance SHALL NOT be chosen or loosened to make a failing test pass. A failing test is reported as a failure.
- **R14.7** WHEN the data contract names reference data (annotations, reference segmentations) THE SYSTEM SHALL add real-data rows to the plan: dataset, agreement metric (with units), threshold and its justification, as a second layer after the phantoms.
- **R14.8** THE SYSTEM SHALL order implementation tasks as:
  1. phantoms
  2. tests written from the plan, and **run red** (the failing output recorded in `tasks.md`)
  3. implementation
  4. tests green
- **R14.9** WHILE any V-id of the spec in implementation isn't cited by a pytest function under `tests/`, the gate guard SHALL block writes to `modules/` (except `modules/*/test/`) and `new-module.sh`. **Tests exist before algorithm code.**
- **R14.10** spec-check SHALL additionally report as ERROR:
  - a malformed Test plan row, or a missing or placeholder tolerance or justification
  - an R-id with no V-id
  - a V-id citing an unknown R-id or D-id
  - a test function that cites no existing V-id (V-ids replace direct R-id citation once a plan exists)
  - once code exists, a V-id that no test implements

  In `tests/`, `# V<n>` is a valid marker for numeric literals and keyword arguments (tolerances).
- **R14.11** Changing a tolerance or an expected value after design approval is a design change. The approval hash makes the design STALE, which closes the gate guard until it's re-approved. The docs SHALL say so.
- **R14.12** The new spec-check and gate-guard rules SHALL have unit tests, and the phantom helper SHALL have tests that check its analytic properties (for example, voxelised sphere volume converges to 4/3·π·r³ as spacing decreases).

### Story 15 — Run provenance: what actually ran (issue #12)
As a researcher, I want every script run to record the parameter values the filters actually used, read back from the running objects, together with the exact code, environment and inputs, and to fail if any value differs from my approved register, so that every result can be traced to a state I approved and a silent mismatch can't reach a figure.

- **R15.1** WHEN a script runs a registered component THE SYSTEM SHALL write `scripts/<stem>_outputs/provenance.json` through a shipped helper, `itk_provenance.py`, costing the script about two lines: one call before the run (inputs) and one after it (the filter objects).
- **R15.2** THE SYSTEM SHALL read the **effective parameters** back from the filter objects after `Update()`, keyed by P-id:
  - The P-ids a composite filter owns are the Exposed and Fixed internal columns of its row in the design's Composite filter table.
  - Each one is read through a getter on the composite named `Get` + the register's Parameter cell with non-alphanumerics removed (`Sigma` → `GetSigma`; `Labeler.FullyConnected` → `GetLabelerFullyConnected`, the form to use when two internal filters share a parameter name).
  - A getter for a fixed internal parameter SHALL return the value held by the internal filter (`m_Labeler->GetFullyConnected()`), not a copy kept by the composite. (user 2026-12-21)
- **R15.3** THE SYSTEM SHALL compare each effective value with the register's Value cell (`(default)` and backticks stripped):
  - booleans, integers, strings and enums exactly
  - floating-point values equal when they are equal as float64 or as float32 (so a `float` member holding the registered decimal matches), with no other tolerance
  - vectors element-wise by the same rules
  - a `data-derived` row (its Value is a formula) is recorded with its computed value and marked `derived`, not compared
- **R15.4** IF any effective value differs from the register, or a P-id the composite owns has no getter THEN THE SYSTEM SHALL still write `provenance.json` with `"status": "mismatch"` and the differing rows (P-id, register value, effective value), print them, and exit non-zero. The `.md` Outputs then follow R6.6.
- **R15.5** IF the spec that lists the script (the design's Scripts table) has no currently approved design (draft or STALE, per R13.2) THEN THE SYSTEM SHALL refuse to run and say why, because there is no approved register to compare against. (user 2026-12-21)
- **R15.6** THE SYSTEM SHALL record in `provenance.json`:
  - the script path, the date and time (UTC), Python version and platform
  - the git commit, a `dirty` flag and the list of modified or untracked files under `modules/`, `scripts/`, `tests/` and `specs/`
  - the ITK tag and SHA the project pins, and the ITK version reported at run time
  - the SHA-256 of `requirements.txt` and `pixi.lock`
  - for each input file: path, SHA-256, and for images size, spacing, origin, direction and pixel type
  - the spec slug and the design approval record the register came from (its sha256 and date)
  - every effective parameter (P-id, component, parameter, register value, effective value, `match` / `mismatch` / `derived`)
- **R15.7** WHILE the working tree is dirty (R15.6) THE SYSTEM SHALL still run, set `"dirty": true` with the file list, and print a warning line first (`WARNING: results from uncommitted code: <files>`), so that it is copied into the `.md` Outputs and the results are visibly from uncommitted code. (user 2026-12-21)
- **R15.8** THE SYSTEM SHALL print a short provenance block (commit and dirty flag, ITK version, input hashes shortened to 12 characters, `parameters: N match, M derived, 0 mismatch`) to stdout, so that R6.4's verbatim copy of stdout puts it into the `.md` Outputs.
- **R15.9** spec-check SHALL additionally report as ERROR:
  - a script in the design's Scripts table that doesn't call the helper
  - a P-id owned by a composite filter (R15.2) whose getter isn't declared in the module's headers
  - a `// P<n>` or `# P<n>` line whose literal value differs from the register's literal Value. This covers what can't be read back at run time, such as tier-2 keyword arguments and constants in scripts.
- **R15.10** THE SYSTEM SHALL place the helper, and the standard-library spec parser it needs, **in the project**: copied by `init-project.sh` and committed with the code, so that a run works and can be reproduced without the skill installed. `itk-doctor` SHALL warn when the project's copies differ from the skill's. (user 2026-12-21)
- **R15.11** THE SYSTEM SHALL document the helper, the JSON schema and the comparison rules in `reference/provenance.md`, add the two helper lines to the script skeleton (`reference/python-scripts.md`), the read-back getters to the composite filter skeleton (`reference/composite-filter.md`, `templates/module/`), and the provenance block to `templates/script.md`.
- **R15.12** The helper and the new spec-check rules SHALL have unit tests that need no ITK build (stand-in filter objects): matching values, each kind of mismatch, a missing getter, float32 equality, `derived` rows, a dirty tree, and refusal without an approved design; and gate-guard rule (h) has unit tests.
- **R15.13** THE gate guard SHALL block Claude from writing any `scripts/*_outputs/provenance.json` (rule h: file tools, and Bash commands that name `provenance.json` together with a write operation). Only the helper writes it, when a script runs. The limit is the same as for `approvals.json`: this is detectability, not impossibility (R13.7). (user 2026-12-21)

### Story 16 — Independent conformance review before acceptance (issue #14)
As a researcher, I want the code checked against my approved spec by a reviewer that didn't write it and never saw how it was written, with its report shown to me unedited and bound to the exact code it reviewed, so that the agent that wrote the code isn't the one certifying it.

- **R16.1** WHEN every implementation task is done, and before the implementation gate, THE SYSTEM SHALL run a **conformance review** by a fresh-context subagent (the Agent tool, with no implementation history). The subagent is given only:
  - the approved `requirements.md` and `design.md`
  - the current spec-check report
  - the code diff since the design approval: `git diff <design approval's git_head>` over `modules/`, `scripts/` and `tests/`, plus untracked files there

  It SHALL NOT be given `tasks.md`, the conversation, or Claude's own explanation of the code. The reviewer is a general-purpose subagent on the same model. (user 2026-12-21)
- **R16.2** THE SYSTEM SHALL keep the reviewer's instructions in `reference/review.md`, as a fixed prompt. The reviewer reports every finding in one of these categories:
  - `deviation`: the code differs from the design, the parameter register, the Composite filter table or the Test plan
  - `uncovered`: behaviour that no requirement asks for
  - `weak-test`: a test that doesn't check what its V-id's Input, Expected and Tolerance say
  - `unapproved`: hand-coding without approval B, or a tier-2 call without approval A
  - `unverifiable`: a requirement whose verification can't be judged from the material given

  Each finding gives an ID (`F1`, `F2`, …), the category, `file:line`, the spec text it is checked against (R/D/P/V-id, quoted), and what the code does instead. "No findings" SHALL be stated explicitly.
- **R16.3** THE SYSTEM SHALL save the reviewer's report verbatim as `specs/<slug>/review.md`, under a header written by a script (not by Claude):
  - the date and the reviewed git commit
  - the SHA-256 of the approved `requirements.md` and `design.md` it was checked against
  - a **code fingerprint**: SHA-256 over the sorted paths and contents of `modules/`, `scripts/` and `tests/`, excluding `*_outputs/` and `__pycache__/`
- **R16.4** THE SYSTEM SHALL require a `## Deviations` section in `tasks.md` with one row per finding: ID, category, and resolution. Each resolution is one of:
  - `fixed`: the code now matches the spec, and a re-review no longer reports the finding
  - `design reopened <date>`: the spec changes instead (R11.8)
  - `dismissed by user <date>: <reason>`, only on the researcher's explicit choice at a question (user 2026-12-21: allowed, for false positives)

  With no findings, the section SHALL say `None (review <date>)`. An empty section is not valid.
- **R16.5** IF the review reports a finding THEN THE SYSTEM SHALL ask the researcher how to resolve each one (fix the code, reopen the design, or dismiss with a reason), and SHALL NOT offer Accept at the implementation gate while any finding is unresolved. After a `fixed` resolution, the review is run again on the new code.
- **R16.6** THE implementation gate summary SHALL show `review.md` and the spec-check report **unedited**, before Claude's own summary.
- **R16.7** spec-check (implementation phase) SHALL additionally report as ERROR:
  - no `review.md`
  - a `review.md` whose requirements or design hash differs from the current approved files
  - a code fingerprint that differs from the current code: the code changed after the review
  - a missing or empty `## Deviations` section
  - a finding in `review.md` with no row in Deviations, or a row with no valid resolution

  Because `approve.py` already refuses on any spec-check ERROR, the researcher can't record acceptance of unreviewed, changed or unresolved code.
- **R16.8** THE SYSTEM SHALL state the limits in `reference/review.md`:
  - the reviewer is another instance of the same model family, so it is independent of the implementation history but not of the model's blind spots
  - "verbatim" is a procedure, and the fingerprint proves only *which code* was reviewed, not that the report wasn't edited
  - review complements the tests and provenance; it doesn't replace them
- **R16.9** The fingerprint, the `review.md` header script and the new spec-check rules SHALL have unit tests: a clean reviewed fixture; code changed after review; a stale spec hash; a missing review; Deviations missing, empty or unresolved; and a `dismissed` row without a reason.

## Non-functional requirements
- **NFR1** The skill is a single skill in this repo's `.claude/skills/itk/` (it absorbs the former `/spec` skill), symlinked into `~/.claude/skills/` so it applies in any repo. `zen-agentic-engineer-config` holds terminal configuration only.
- **NFR2** The workflow runs on macOS (Apple Silicon, the user's machine) and Linux.
- **NFR3** The skill's `SKILL.md` stays short. Detailed recipes (filter skeleton, wrap files, Pixi setup) go in separate reference files that are read only when needed.
- **NFR4** Builds have to work without root access or system-wide installs, using Pixi-managed tools only.
- **NFR5** The first `pixi run SuperBuild` in a project takes up to a few hours and about 10–20 GB of disk (less on later projects with ccache hits). The skill SHALL warn about this before starting, and SHALL run it in the background.

## Out of scope
- Designing novel algorithms or re-implementing standard ones (R1.6), unless a specific piece has R1.5 approval.
- Contributing modules upstream to ITK (Remote module index, Gerrit or GitHub PRs to ITK).
- Wrapping for languages other than Python.
- Jupyter notebooks, HTML reports and interactive viewers (see R6.1, R6.2).
- Training deep-learning models. MONAI is in scope as a tier-2 library (pretrained models, transforms, inference) under R1.2.
- Packaging modules as Python wheels, or publishing anything to PyPI.
- Visualization tooling beyond basic use of ITK or matplotlib.

## Open questions
**Story 16 (2026-12-21):**
1. **Hooks and subagents.** The gate guard also applies to the reviewer's tool calls. The reviewer only reads files and returns text, and a script writes `review.md`, so this isn't a problem.
2. **This repo's own spec** (`specs/itk-skill`) isn't a Pixi project, so the mechanical checks don't apply to it. The review can still be run on it by hand.

**Story 15 (2026-12-21):**
1. **Python-side values** (tier-2 keyword arguments, constants in scripts) have no object to read back. R15.9 checks them statically against the register instead.
2. **The ITK 6.0 run-time version call** (`itk.Version.GetITKVersion()` exists in 5.4) is to be confirmed on the SuperBuild in #16.
3. **The `ProcessObject` group (P0)** isn't read back. It is by definition the group whose values can't change the result (R11.4).

**Story 14 (2026-12-21):**
1. **Phantoms use NumPy over physical coordinates** (closed-form indicator functions), not ITK filters. This is the one sanctioned use of array code. It builds *ground truth for tests*, it's never an image algorithm, and its independence from the ITK code under test is the point.
2. **The test-first hook (R14.9)** needs only pytest tests to cite every V-id; C++ tests can follow the module scaffold.

**Stories 12–13 (2026-12-21):**
1. **`approvals.json`, not `.yml`** (the issue said yml): JSON is parseable with the standard library, so the hook needs no dependencies.
2. **Do `!` commands go through hooks?** If Claude Code runs the user's `!` commands through PreToolUse hooks, rule (e) would block the user's own Approve. The design must verify this. Fallback: run Approve in a terminal pane.
3. **This repo's own spec** (`specs/itk-skill`) isn't a Pixi project, so it keeps gate-only approval.

**Stories 10–11 (2026-12-21):**
1. **Phase for the register.** It's in `design.md`, because the parameters only exist once the filters are chosen. Definitions stay in requirements.
2. **Automatic checks.** Until `spec-check` (#13) and the hooks (#11) exist, the `TBD-USER` and P-id rules are enforced only by the skill's instructions and the gate summary. Those issues make them mechanical.

Resolved (2026-12-21): modules use the ITKModuleTemplate layout and build directly into the project's SuperBuild ITK (R3.2, R4.2, R7.8). The earlier scikit-build-core/wheel choice was dropped when ITK moved to a source build. The guide text is bundled in the skill (R8.1). Every algorithm is C++, including compositions of existing filters (R3.6, R5.2).

Still to verify in design: whether SynthSeg / SynthStrip can be installed through Pixi without the full FreeSurfer distribution (R1.9c). If they can't, they drop out of tier 2.

Resolved at approval (2026-12-21, defaults accepted):
1. **ITK version:** ~~latest ITK 5.4.x~~ changed 2026-12-21 to ITK 6.0 built from ITK git, pinned to `v6.0rc01` until `v6.0.0` is tagged (R7.6–R7.10). Background: 6.0.0 isn't released, conda-forge has no 6.x, and conda-forge's 5.4.8 `libitk-devel` is built with `ITK_WRAP_PYTHON OFF`, so it can't wrap external modules anyway.
2. **requirements.txt scope:** exact Python package pins, plus the conda-only tools (cmake, compilers, libitk) in a commented section.
3. **Strictness of "always SDD":** all algorithm work goes through `/spec`. Only pure file-format conversions (I/O only) skip it.

## Changelog
- 2026-12-21 Initial draft.
- 2026-12-21 Applied gate answers: ITKModuleTemplate + scikit-build-core build path (R3.2, R4.2), guide text bundled (R8.1), all algorithms in C++ including composite filters (R1.2, R2.3, R3.1, new R3.6, R5.1, R5.2).
- 2026-12-21 Added Story 6: minimal `.py` scripts, each with a companion `.md` (date, implementation, algorithms, outputs from a real run). Renumbered the environment story to 7 (R7.x) and the guide story to 8 (R8.x).
- 2026-12-21 Approved. Accepted the defaults for ITK version, requirements.txt scope and SDD strictness.
- 2026-12-21 Reopened (status back to draft). Default ITK changed to 6.0, built from ITK git at `v6.0rc01` and moving to `v6.0.0` once tagged. Added R7.6–R7.10 and NFR5, and changed R4.2 to build against that ITK instead of prebuilt ITK.
- 2026-12-21 Rewrote Story 1 as ITK first → tier 2 (ANTs, MONAI, …) → hand-coding as a last resort that needs specific approval (R1.2–R1.6, with ICP as the motivating incident). Claude's role is integrator, not algorithm designer. Story 3 is now composite filters only, with custom pixel logic only when approved (R3.5). Python may call tier-2 libraries (R5.1, R5.2). MONAI moved from out-of-scope to tier 2.
- 2026-12-21 Added the tier-2 library list (R1.7), the qualification rule for other libraries (R1.8), the array-only library exclusion (R1.9) and the single-ITK-binding rule (R1.10). Metadata preservation is now R1.11. ITK remote modules (ITKElastix, TubeTK) named as tier 1. FSL and FreeSurfer are not on the list.
- 2026-12-21 R1.4 changed: every proposed use of a tier-2 library needs the user's manual approval in a separate question. The R1.7 list is now "eligible", not pre-approved. R1.2, R1.8, R2.3 and R5.1 updated to match.
- 2026-12-21 Approved.
- 2026-12-21 Reopened. Dropped scikit-build-core and wheel packaging, which were left over from the prebuilt-PyPI-ITK plan. Modules now build directly into the shared ITK 6.0 build (R4.2), and `pyproject.toml` is removed from the module layout (R3.2).
- 2026-12-21 Re-approved after the R3.2/R4.2 change.
- 2026-12-21 Reopened. ITK is now built per project with a CMake SuperBuild through Pixi: `pixi run SuperBuild` builds ITK, `pixi run Build` builds the filters into it. R7.8 changed from one shared build per version to per-project builds with optional ccache. R4.2, R7.3, R7.10 and NFR5 updated to match.
- 2026-12-21 Re-approved after the SuperBuild change.
- 2026-12-21 Reopened. NFR1: the skill moved from `zen-agentic-engineer-config/.claude/` to this repo's `.claude/` (user instruction); zen config is terminal-only.
- 2026-12-21 Merged the SDD lifecycle into the ITK skill (user: "one skill which requires the exact code writing I desire"). R2.1 and NFR1 updated.
- 2026-12-21 Approved (final gate).
- 2026-12-21 Reopened for GitHub issues #3 and #4: added Story 9 (Mermaid diagrams: project `ARCHITECTURE.md` kept current on every pipeline change; one diagram per composite filter in its module README and the design). Format and location chosen by the user.
- 2026-12-21 Story 9 approved.
- 2026-12-21 Reopened for issues #9 and #7: added Story 10 (Definitions D-ids, topology checklist, data contract, TBD-USER/proposed marking) and Story 11 (parameter register with P-ids, bases, units, defaults included, P-id comments in code, `references.bib`).
- 2026-12-21 Stories 10–11 approved.
- 2026-12-21 Reopened for issues #13 and #11: added Story 12 (spec-check lint + traceability, R12.1–R12.8) and Story 13 (user-run hashed approvals, PreToolUse gate guard, R13.1–R13.8).
- 2026-12-21 Stories 12–13 approved.
- 2026-12-21 Reopened for issue #10: added Story 14 (test plan with T-ids, analytic phantoms, invariance tests, justified tolerances, red-first ordering enforced by the gate guard, spec-check rules), R14.1–R14.12.
- 2026-12-21 Story 14 approved at the gate, then renamed test-plan IDs from T-ids to V-ids at the user's choice (T collides with T1/T2-weighted MRI and with task IDs) before freezing.
- 2026-12-21 Story 14 (V-ids) approved.
- 2026-12-21 Reopened for issue #12: added Story 15 (run provenance: read-back of effective parameters by P-id, comparison with the approved register, failure on mismatch, code/environment/input record, spec-check static value checks), R15.1–R15.12.
- 2026-12-21 Story 15 gate answers: dirty runs are marked, not refused (R15.7); helper copied into the project (R15.10, plus a doctor drift warning); R15.2 live read-back and R15.5 refusal accepted. Approved.
- 2026-12-21 Reopened at the design gate: added R15.13 (gate-guard rule h protects `provenance.json`) at the user's choice, and extended R15.12 to test it. Re-approved.
- 2026-12-21 Reopened for issue #14: added Story 16 (independent conformance review by a fresh-context subagent, fixed categories, `review.md` bound to code by fingerprint, required Deviations section with resolutions, spec-check enforcement), R16.1–R16.9.
- 2026-12-21 Story 16 gate answers: fresh general-purpose subagent on the same model, spec-only context (R16.1); dismissal allowed only by the user with a reason (R16.4). Approved.
