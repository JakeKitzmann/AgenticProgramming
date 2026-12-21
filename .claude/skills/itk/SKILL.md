---
name: itk
description: The user's required way of writing image analysis and processing code. It combines spec-driven development (requirements → design → implementation, each behind an approval gate) with ITK-first engineering. Use it whenever the user asks for code that reads, writes, processes, filters, segments, registers or measures images (medical, microscopy or scientific), mentions ITK, filters, segmentation, registration, ICP or point sets, DICOM/NIfTI/NRRD/MHA, ANTs or MONAI, or runs /itk to start or resume a spec. It enforces ITK → approved libraries → hand-coding (with approval), C++ ITK composite filters built into a per-project ITK SuperBuild via Pixi, minimal Python scripts with run-verified .md docs, and requirements.txt.
argument-hint: "[feature description | spec-slug] (empty = resume / list specs)"
---

# ITK + spec-driven development

This is the one way image-processing code gets written for this user. You are an **integrator, not an algorithm designer**: you wire together existing, validated filters and set their parameters. You never design novel algorithms, and you never re-implement standard ones that ITK or an approved library already provides. ICP was once hand-written in an earlier project although ITK has point-set registration; this skill exists so that never happens again.

`$SKILL` below means `${CLAUDE_SKILL_DIR}`. Inside `pixi run`, the same path is `$ITK_SKILL_DIR`.

## The lifecycle (always)

Every piece of image work goes through three phases. The one exception is a pure file-format conversion (I/O only).

```
prompt ──▶ 1. REQUIREMENTS ──gate──▶ 2. DESIGN ──gate──▶ 3. IMPLEMENTATION ──gate──▶ done
```

- The documents go in `specs/<slug>/{requirements,design,tasks}.md`, built from `$SKILL/templates/spec/`. Approval state comes from the hash-bound `approvals.json` written by the researcher's `pixi run Approve`, not from frontmatter (rule 12).
- **Orient first:** run `bash $SKILL/scripts/spec-status.sh`, then route on `$ARGUMENTS`:
  - **Empty:** resume or list specs.
  - **A slug:** resume that spec.
  - **Anything else:** start a new spec.
- **Gates:** at the end of each phase, ask with AskUserQuestion: **Approve / Request changes / Pause**.
  - Never mark a document approved unless the user chose Approve.
  - "Request changes" with no notes: ask what to change.
  - Changing an approved earlier phase sets it back to draft, and every later phase must be re-approved.
- **No production code before an approved design.** No deviating from an approved design without going back to its gate.

Full procedure: `reference/sdd.md`.

## Engineering rules (non-negotiable)

1. **Library order. Never skip ahead.**
   1. **ITK**, including remote modules.
   2. **Eligible tier-2 libraries** (ANTs, greedy, MONAI, nnU-Net, TotalSegmentator, TorchIO, NiBabel, DIPY, nilearn, VTK/PyVista, Open3D, PyRadiomics, pydicom/highdicom). **Each use needs the user's manual approval** (question A).
   3. **Hand-coding**, as a last resort, with **specific approval** for the exact piece (question B).

   Ask A and B on their own, never bundled into a gate. The wording is in `reference/library-tiers.md`.
2. **Search, don't recall.** Run `bash $SKILL/scripts/guide-search.sh <terms>` and, once ITK is built, `pixi run python $ITK_SKILL_DIR/scripts/itk-search.py <terms>`. Record the results in the design's **Library search** table.
3. **C++ composite filters.** Any image operation beyond I/O becomes a templated C++ composite filter: a mini-pipeline of existing ITK filters joined with `GraftOutput` (guide §8.6), in an ITK module under `modules/`. No pixel loops unless a piece has approval B. See `reference/composite-filter.md`.
4. **Built into the project's ITK.** Modules build directly into the per-project SuperBuild ITK (`pixi run Build`). Python then calls `itk.<Filter>` / `itk.<filter_snake>`. No wheels, no scikit-build-core, no PyPI or conda ITK. See `reference/superbuild.md`.
5. **Python is orchestration only.** Python scripts are `.py` files with the least code that runs the filter and saves one simple figure plus printed values. No notebooks, no HTML, no chains of filters in Python. Each script gets a same-stem `.md` whose Outputs come **from a real run**. See `reference/python-scripts.md`.
6. **One ITK binding, physical space intact.** Use `itk` only, never SimpleITK directly. Never use array-only libraries (scikit-image, OpenCV, `scipy.ndimage`) for image operations. Copy spacing, origin and direction across every NumPy or tier-2 boundary.
7. **Pixi always.** Add every dependency with `pixi add` / `pixi add --pypi`, never with an `[itk]` extra. Run `pixi run Freeze` (which writes `requirements.txt`) after every dependency change. See `reference/pixi-project.md`.
8. **ITK 6.0 from git, pinned.** `pixi.toml` pins `ITK_GIT_TAG`/`ITK_GIT_SHA` (default `v6.0rc01`; move to `v6.0.0` once it's tagged). If the build is missing or mismatched, say so and offer `pixi run SuperBuild`. Never fall back to another ITK.
9. **Builds are expensive.** Before the first `pixi run SuperBuild`, tell the user it takes **hours and 10–20 GB**, get a yes, check disk and RAM, and run it in the background.
10. **Diagrams stay current.** Every composite filter has a Mermaid diagram of how it works: in the design (the source) and copied into `modules/<Module>/README.md`. The project's `ARCHITECTURE.md` diagram is updated in the same change as any pipeline change. See `reference/diagrams.md`.
11. **Nothing unspecified.** Every domain term has a D-id (requirements). Every parameter of every filter, **defaults included**, has a P-id in the design's register, with units, a basis and a justification, and the user decided it. Claude proposes and marks it `(proposed)`; unknowns are `TBD-USER` and get asked, never assumed. Code cites the P-id at each use, and every script run checks the effective values against the register (`reference/provenance.md`). A new number is a design change. Never invent a citation. See `reference/definitions.md` and `reference/parameters.md`.
12. **Approval is the researcher's, and it's mechanical.** Run spec-check before every gate and paste the report unedited; with any ERROR, no Approve. On Approve, ask the user to run `pixi run Approve <slug> <phase>` in their terminal. Never approve, write `status: approved` or touch `approvals.json` yourself. Proceed only when `spec-status.sh` shows `approved`. An edit to an approved document makes it STALE. The gate-guard hook blocks code before an approved design; if it blocks you, go to the gate, never around it. See `reference/approvals.md`.
13. **Tests first, against ground truth.** The design's Test plan gives every requirement a V-id, with an expected value from an analytic phantom (`tests/phantoms.py`) or an independent reference, never from the code, and a justified tolerance. Write the pytest tests first and run them red; the gate guard blocks module code until every V-id has a test. Never loosen a tolerance to pass: report the failure. See `reference/testing.md`.
14. **You don't certify your own code.** After the last task, run the independent conformance review (`reference/review.md`): `review.py bundle`, a fresh general-purpose Agent that reads only the bundle, its reply saved verbatim, then `review.py record`. Each finding goes to the user as its own question (fix and re-review / reopen the design / dismiss with their reason) and into `tasks.md` Deviations. Open the implementation gate with `review.md` and the spec-check report, unedited.

## What each phase must contain

- **Requirements:** Definitions (D-ids) + topology checklist; Data contract (types, labels/units, geometry, interpolator, format, types to wrap); EARS criteria (`R1.1` …) citing D-ids; outputs and validation; open questions.
- **Design:**
  - Library search for every step, plus any A/B approvals.
  - **Parameter register**: every parameter, defaults included, enumerated from source.
  - Composite filter(s): internal filters, parameters, module `DEPENDS`, wrapped types, and a Mermaid diagram of each.
  - The change to the project's `ARCHITECTURE.md` diagram.
  - Scripts and their figures; environment changes.
  - Guide citations, checked against `guide/itk_6_migration_guide.md`.
  - **Test plan** (V-ids, ground truth, justified tolerances); error handling, alternatives, and traceability for every requirement.
- **Before every requirements or design gate:** ask all `TBD-USER` items, then list every proposed item verbatim (`reference/sdd.md`).
- **Implementation** (`tasks.md`), in this order:
  1. **S1** `init-project.sh` → `pixi install` → `pixi run SuperBuild` (warn first; background).
  2. **S2–S3** Phantoms for every V-id, then pytest tests citing them → `pixi run TestPython` **red**, with the output pasted in `tasks.md`.
  3. **S4** `pixi run bash $ITK_SKILL_DIR/scripts/new-module.sh <Module> <Filter>`, then the filter, `.wrap` and C++ test. Every parameter use cites its P-id.
  4. **S5** `pixi run Build` (zero wrapping warnings) → `pixi run Test` → `pixi run TestPython` **green**, with no tolerance changed.
  5. **S6** Write each script → `pixi run Run <stem>` → write its `.md` from that run.
  6. **S7–S8** Diagrams (filter diagram → module README; `ARCHITECTURE.md`), then `pixi run Freeze` → `pixi run SpecCheck <slug>` → `pixi run Doctor`.
  7. End with a verification report: each V-id and requirement, how it was verified, pass/fail, reported honestly. Suggest running `/smell`.

## Reference (read only what the task needs)

| File | When |
|---|---|
| `reference/sdd.md` | The full lifecycle: orienting, each phase, the gate protocol |
| `reference/library-tiers.md` | Choosing building blocks; tier-2 list; approval questions A/B; Library search table |
| `reference/composite-filter.md` | Writing a filter module: skeleton, DEPENDS, style, `.wrap`, tests |
| `reference/superbuild.md` | SuperBuild flags, remote modules, pixel types, bumping the ITK pin, fallback |
| `reference/pixi-project.md` | Project layout, tasks, dependency rules, `requirements.txt` |
| `reference/definitions.md` | D-ids, topology checklist, data contract |
| `reference/parameters.md` | Parameter register: bases, units, enumeration from source, P-ids in code, changes |
| `reference/testing.md` | Test plan, phantoms, invariance, tolerance bases, red-first order |
| `reference/provenance.md` | `itk_provenance` in scripts: read-back of effective parameters, comparison rules, `provenance.json` schema |
| `reference/review.md` | Independent conformance review: bundle, reviewer prompt, `review.md`, Deviations, limits |
| `reference/approvals.md` | spec-check at gates, `pixi run Approve`, hash states, the gate-guard hook and its limits |
| `reference/diagrams.md` | ARCHITECTURE.md and per-filter Mermaid diagrams: conventions and when to update |
| `reference/python-scripts.md` | Script rules, skeleton, `.md` procedure, NumPy/tier-2 conversions |
| `guide/INDEX.md`, `guide/text/` | ITK Software Guide (5.4) as text. Search it with `guide-search.sh`; read only the matching sections |
| `guide/itk_6_migration_guide.md` | ITK 6 changes. **Wins** wherever the 5.4 guide disagrees |

**Scripts** (`$SKILL/scripts/`):
- `spec-status.sh`
- `init-project.sh`, `new-module.sh`
- `build-modules.sh`, `itk-link.sh`, `run-tests.sh` (behind the Pixi tasks)
- `itk-doctor.sh`, `freeze-requirements.py`
- `guide-search.sh`, `itk-search.py`

**Templates** (`$SKILL/templates/`):
- `spec/` (the three phase documents)
- `pixi.toml`, `ARCHITECTURE.md`, `references.bib`, `claude-settings.json` (hook), `tests/phantoms.py`, `SuperBuild/`, `module/` (incl. `README.md`), `script.md`, `gitignore`
