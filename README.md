# Agentic

**`/itk`: reliable agentic coding for research image analysis.** A Claude Code skill in which every definition, parameter, test and approval is specified, justified, decided by you, and checked by machines, not by the agent's diligence.

- **Spec-driven:** requirements → design → implementation, each behind a gate that only you can pass.
- **ITK-first:** Claude wires validated ITK filters into C++ composite filters, built into a per-project ITK 6.0. Other libraries need your approval for each use, and hand-coding needs specific approval.
- **Mechanical:**
  - hash-bound approvals that only you can record
  - a hook that blocks code before an approved design
  - tests written against analytic ground truth before any code exists
  - every run checked against your approved parameters
  - an independent review before you accept

The full description, the guarantees and the day-to-day workflow are in **[HANDBOOK.md](HANDBOOK.md)**. This page gets you from zero to operational.

## Contents

| Path | What it is |
|---|---|
| [`HANDBOOK.md`](HANDBOOK.md) | **Start here after setup:** what the tool guarantees, the full spec in summary, a worked example, your commands, changing things, troubleshooting |
| `.claude/skills/itk/` | the **`/itk` skill**: `SKILL.md` (rules), `reference/` (recipes), `scripts/` (checks, hook, provenance, review), `templates/`, `guide/` (ITK Software Guide text) |
| `.claude/commands/smell.md` | **`/smell`:** code-smell review of the current diff |
| `specs/itk-skill/` | the approved spec of the skill itself (requirements, design, tasks with the verification record) |
| `install.sh` | one-line installer |
| `zen-agentic-engineer-config/` | optional terminal setup: tmux, zsh helpers (`t`), status line |
| `agentic.md`, `report.md` | working notes, and the write-up of how the original `/spec` skill was built |
| `ItkSoftwareGuide.pdf` | ITK Software Guide 5.4 (its text is bundled in the skill under `guide/`) |

## Zero to operational

### 0. Prerequisites
| Need | Notes |
|---|---|
| macOS (Apple Silicon) or Linux x86-64 | no root needed: every tool comes through Pixi |
| `git` | macOS: `xcode-select --install` |
| [Claude Code](https://claude.com/claude-code) | signed in |
| **Disk: 10–20 GB per project** | each project builds its own ITK |
| **RAM: 16 GB or more recommended** | ITK's Python wrapping needs about 2 GB per compile job; lower `CMAKE_BUILD_PARALLEL_LEVEL` in `pixi.toml` on smaller machines |
| time | the first ITK build of a project takes **hours** (later ones are faster, through a shared ccache) |

### 1. Install (once per machine)
```bash
curl -fsSL https://raw.githubusercontent.com/JakeKitzmann/AgenticProgramming/main/install.sh | bash
```
This does four things, and is safe to re-run:
1. clones this repo to `~/Research/Agentic`, or pulls it if it's already there
2. links `/itk` and `/smell` into `~/.claude`
3. installs [Pixi](https://pixi.sh) if it's missing
4. runs the terminal setup

It doesn't build ITK. Options:
- `AGENTIC_DIR=<path>` clones somewhere else.
- `AGENTIC_NO_TERMINAL=1` skips the tmux/zsh/status-line setup.

From an existing clone, run `./install.sh`.

Then **open a new shell** and check:
```bash
pixi --version
ls -l ~/.claude/skills/itk      # → …/Agentic/.claude/skills/itk
```

### 2. Create a project (once per project)
```bash
mkdir ~/Research/vessels && cd ~/Research/vessels
git init                                         # provenance records commits; results from uncommitted code are flagged
bash ~/.claude/skills/itk/scripts/init-project.sh --name vessels
pixi install                                     # the toolchain from conda-forge (no ITK yet)
git add -A && git commit -m "init ITK-skill project"
```
`init-project.sh` writes:
- `pixi.toml`, with the pinned ITK and every task
- `SuperBuild/`
- `.claude/settings.json`, the **gate-guard hook**
- `references.bib`
- `tests/phantoms.py`
- `scripts/itk_provenance.py` and `scripts/itk_speclib.py`
- `ARCHITECTURE.md`, `.gitignore` and the folders

It never overwrites anything without `--force`. Put your data in `data/` and decide whether to commit it.

### 3. Build ITK (once per project, in the background)
```bash
pixi run SuperBuild     # ITK 6.0 from git at the pinned SHA, with Python wrapping, into build/  (hours)
pixi run Link           # make `import itk` use that build
pixi run Freeze         # write requirements.txt (Doctor fails until it exists)
pixi run Doctor         # pin, import path, requirements, hook, specs: all should be "ok"
git add requirements.txt && git commit -m "record environment"
```
You can start the spec while this runs: the requirements and design phases don't need ITK built. If you'd rather Claude start the build, it will warn you, ask first, and run it in the background.

### 4. Open Claude Code and check the hook
```bash
claude
```
Inside Claude Code, run `/hooks`. You should see a **PreToolUse** hook running `gate-guard.py`. If Claude Code asks whether to trust the project's settings, say yes, or the hook won't run.

### 5. Your first spec
Describe the analysis. Claude starts `/itk` by itself for image work, or you can call it directly:
```
/itk count branch points and total length of the vessel skeleton in data/vessels.nrrd
```
Then, at every phase:
1. **Read the document** Claude wrote in `specs/<slug>/`.
2. **Answer the questions:** every `TBD-USER` item (a value, a definition, a citation), and each tier-2 library or hand-coding request, which is always asked on its own.
3. **Read the spec-check report** Claude pastes. With any ERROR, there's no Approve.
4. **Choose at the gate:** Approve, Request changes or Pause.
5. **On Approve, record it yourself, in a separate terminal**, not through Claude:
   ```bash
   pixi run Approve <slug> requirements      # then: design, then: implementation
   git add specs/ && git commit -m "approve <slug> <phase>"
   ```
   This refuses on spec-check errors and records a hash of exactly the text you approved. Run it in a normal terminal pane: whether Claude Code's `!` commands pass through the hook isn't verified yet.

| Phase | What you approve | What unlocks |
|---|---|---|
| Requirements | definitions (D-ids), data contract, EARS criteria (R-ids) | the design |
| Design | library choices, **every parameter** (P-ids), composite filters and diagrams, the **test plan** (V-ids, expected values, tolerances), scripts | the gate guard lets Claude write code (tests first) |
| Implementation | the results of the red-then-green tests, the provenance-checked script outputs, and the **independent review** with every finding resolved | done |

### 6. Day to day
```bash
pixi run Run <script>          # every run checks its parameters against the register → scripts/<script>_outputs/provenance.json
pixi run TestPython            # pytest against the analytic phantoms
pixi run SpecCheck <slug>      # lint and traceability at any time
bash ~/.claude/skills/itk/scripts/spec-status.sh   # draft / approved / STALE for every spec
pixi run Doctor                # whole-project health check
```
To change something after approval, such as a parameter value, a tolerance or a requirement, ask Claude. It reopens that document, and you approve it again. Code stays blocked until you do. See [HANDBOOK.md §6](HANDBOOK.md#6-changing-things-after-approval).

### 7. Update the skill
```bash
cd ~/Research/Agentic && git pull       # or re-run the one-line installer
pixi run Doctor                         # in each project: warns if its provenance helper copies are out of date
```

## What it enforces

| | |
|---|---|
| **Nothing unspecified** | every domain term has a definition (D-id). Every filter parameter, **defaults included**, is in a register (P-id) with units, a basis and a justification, decided by you. Code cites the IDs, and a new number is a design change. |
| **Approval is yours, and mechanical** | spec-check before every gate; `pixi run Approve` records a SHA-256 of exactly what you approved; any later edit makes it **STALE**; a hook blocks code before an approved design and blocks Claude from approving anything |
| **Tests first, against ground truth** | every requirement has a V-id whose expected value comes from an analytic phantom (sphere, capsule, Y-bifurcation, torus…) or an independent reference, never from the code, with a justified tolerance. Tests are written and run red before any algorithm code; the hook enforces this. |
| **Every run proves what it ran** | each script reads every parameter back from the running filters and compares it with the register, without tolerance. A mismatch stops the run before a figure is saved. `provenance.json` records the commit (and flags uncommitted code), the ITK pin, environment hashes, input hashes and geometry, and the design approval it was checked against. |
| **Independent review before acceptance** | a fresh subagent that never saw how the code was written checks it against your spec. Its report is bound by hash to the exact code it reviewed. Every finding is fixed, becomes a design change, or is dismissed by you with a reason. |
| **ITK first** | ITK (including remote modules), then eligible libraries (ANTs, greedy, MONAI, nnU-Net, TotalSegmentator, TorchIO, NiBabel, DIPY, nilearn, VTK/PyVista, Open3D, PyRadiomics, pydicom/highdicom), each use approved by you; hand-coding last, with specific approval |
| **C++ composite filters, minimal Python** | pipelines are ITK composite filters in modules built into the project's ITK 6.0 SuperBuild. Python scripts are short `.py` files, each with a `.md` whose outputs come from a real run. |
| **Reproducible** | Pixi for every dependency; ITK pinned by SHA; `pixi run Freeze` writes `requirements.txt`; Mermaid diagrams kept current |

The promise is **detectability, not impossibility**: a bypass leaves evidence (a hash mismatch, a STALE state, a diff). The limits are listed in [HANDBOOK.md §10](HANDBOOK.md#10-limits-what-this-does-not-guarantee).

## Status

- **Built:** all 16 stories of [`specs/itk-skill`](specs/itk-skill/requirements.md).
- **Tested:**
  - 138 unit tests, run with `cd .claude/skills/itk/scripts && python3 -m unittest discover -s tests`
  - each safeguard mutation-checked
  - phantom and provenance parts verified against ITK 5.4.5
- **Still outstanding:** the first end-to-end project run on a capable machine. That covers the ITK 6.0 SuperBuild, module wrapping, a real provenance run and a real subagent review (issue #16).
- **Planned:** sensitivity analysis (#15) and spike mode (#18).

Roadmap: issue #17.
