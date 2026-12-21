
## Setup

Next steps:
  1. exec zsh                          # reload shell to pick up t/cwork + stty -ixon
  2. tmux source ~/.tmux.conf          # if tmux is already running
  3. t                                 # launch the 4-pane Claude workspace
  4. Open a new Claude Code session    # status bar + /smell and /spec available

## Commands for code inspection

/smell

Looks for clean code and design patterns for software development

## Spec Driven Dev

Spec coding lifecycle - adds in software development lifecycle to vibe coding

Begins with prompt spec

This gives requirements

If happy we can approve, then turn requirement spec into desig implementation

If not happy we can edit spec

Go from design, if happy, implement design

If not, edit implementation features

### /itk — spec-driven ITK development

One skill, `.claude/skills/itk/` (symlinked into `~/.claude/skills/itk`), combines the SDD lifecycle above with the ITK rules. It starts on its own for image work, or with `/itk`.

- `/itk <feature description>`: start a new spec in `specs/<slug>/`
- `/itk <slug>`: resume a spec at its current phase
- `/itk`: resume the only open spec, or list them all

Phases (each ends with an Approve / Request changes / Pause gate):
1. `requirements.md`: data and physical space, plus EARS acceptance criteria (R1.1, …)
2. `design.md`: a Library search (ITK first, then ANTs/MONAI/… with manual approval, then hand-coding with specific approval), the composite filters, the scripts, and traceability
3. `tasks.md` + code: C++ composite filters built into a per-project ITK 6.0 SuperBuild (`pixi run SuperBuild`, then `pixi run Build`), minimal `.py` scripts with run-verified `.md` files, and `requirements.txt` via `pixi run Freeze`

The spec for the skill itself is in `specs/itk-skill/`.
