# Agentic

Claude Code configuration for spec-driven, ITK-first image analysis work.

## Contents

| Path | What it is |
|---|---|
| `.claude/skills/itk/` | **`/itk` skill:** spec-driven development combined with the ITK engineering rules (see below) |
| `.claude/commands/smell.md` | **`/smell`:** code-smell review of the current diff (Clean Code, Gang of Four and Python catalogs) |
| `specs/itk-skill/` | The approved spec (requirements, design, tasks) for the `/itk` skill itself |
| `agentic.md` | Working notes on the agentic workflow |
| `report.md` | Write-up of how the original `/spec` skill was built |
| `ItkSoftwareGuide.pdf` | ITK Software Guide (5.4). Its text is bundled inside the skill under `guide/` |
| `zen-agentic-engineer-config/` | Terminal setup only: tmux, zsh helpers (`t`), status line. Has its own README |

## `/itk`

Claude starts the skill on its own for image work, or you can invoke it directly:

```
/itk <feature description>   # start a new spec in specs/<slug>/
/itk <slug>                  # resume a spec at its current phase
/itk                         # resume the only open spec, or list them
```

**Lifecycle.** Requirements → design → implementation, each ending at an Approve / Request changes / Pause gate. The documents live in the target project's `specs/<slug>/`.

**Approval is yours, and it's mechanical:**
- **spec-check:** before every gate, Claude runs `pixi run SpecCheck <slug>` (lint plus traceability from spec to code to tests) and pastes the report. Any ERROR means no Approve.
- **Approve:** you approve by running `pixi run Approve <slug> <phase>` in your terminal. It records a SHA-256 of the exact text you approved in `specs/<slug>/approvals.json`. Editing an approved document makes it, and every later phase, **STALE**.
- **Gate-guard hook:** installed per project, it blocks Claude from writing code before the design is approved and from approving anything itself.

**Rules it enforces:**
- **Library order:** ITK first, including remote modules. Then the eligible libraries (ANTs, greedy, MONAI, nnU-Net, TotalSegmentator, TorchIO, NiBabel, DIPY, nilearn, VTK/PyVista, Open3D, PyRadiomics, pydicom/highdicom), each use only with your manual approval. Hand-coding comes last, with specific approval. Claude wires filters together; it doesn't design algorithms.
- **C++ composite filters:** each pipeline is an ITK composite filter in an ITK module, built into a per-project **ITK 6.0 SuperBuild** with Pixi:
  - `pixi run SuperBuild` builds ITK from git at the pinned tag, with Python wrapping.
  - `pixi run Build` builds the project's filters into that ITK, so Python calls `itk.MyFilter`.
- **Python:** minimal `.py` scripts (one figure plus printed values), each with a `.md` whose outputs come from a real run. No notebooks.
- **Nothing unspecified:** every domain term (connectivity, branch point, labels…) has a written definition (D-id), and every filter parameter, defaults included, is in a register (P-id) with its units, basis and justification, decided by you. Code cites the IDs.
- **Tests first, against ground truth:** the design's Test plan gives every requirement a test (V-id) whose expected value comes from an analytic phantom (`tests/phantoms.py`: sphere, capsule, Y, torus…) or an independent reference, never from the code, with a justified tolerance. Tests are written and run red before any algorithm code; the hook enforces this. A changed tolerance reopens the design.
- **Every run proves what it ran:** each script reads every parameter back from the running filters and compares it with your approved register, without tolerance. Any mismatch stops the run before a figure is saved. `<script>_outputs/provenance.json` records the commit (and flags uncommitted code), the ITK pin, input hashes with image geometry, and the design approval it was checked against.
- **Independent review before acceptance:** before you accept an implementation, a fresh subagent that never saw how the code was written checks it against your approved spec, the register and the test plan. Its report is bound by hash to the exact code it reviewed, and every finding has to be fixed, turned into a design change, or dismissed by you with a reason. Approve refuses otherwise.
- **Diagrams:** Mermaid only. Each composite filter's diagram lives in the design and its module README, and the project's `ARCHITECTURE.md` is updated in the same change as any pipeline change.
- **Environment:** Pixi for every dependency. `pixi run Freeze` writes `requirements.txt`, and `pixi run Doctor` checks the ITK pin, the import path and the requirements.

Everything is documented in `.claude/skills/itk/SKILL.md` and `.claude/skills/itk/reference/`.

> The skill's scripts and templates have only been checked statically. The first real project run (SuperBuild, module wrapping, scripts) is still outstanding; see `specs/itk-skill/tasks.md`.

## Install

On a new machine, one line:

```bash
curl -fsSL https://raw.githubusercontent.com/JakeKitzmann/AgenticProgramming/main/install.sh | bash
```

This clones the repo to `~/Research/Agentic` (or pulls it if it's already there), links `/itk` and `/smell` into `~/.claude`, installs Pixi if it's missing, and runs the terminal setup in `zen-agentic-engineer-config/`. It's safe to re-run, and it doesn't build ITK; each project does that with `pixi run SuperBuild`. Options:
- `AGENTIC_DIR=<path>` clones somewhere else.
- `AGENTIC_NO_TERMINAL=1` skips the tmux/zsh/status-line setup.

From an existing clone, run `./install.sh`.
