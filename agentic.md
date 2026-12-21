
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

### /spec

Implemented as a skill: `zen-agentic-engineer-config/.claude/skills/spec/` (linked by `install.sh`).

- `/spec <feature description>`: start a new spec in `specs/<slug>/`
- `/spec <slug>`: resume a spec at its current phase
- `/spec`: resume the only open spec, or list them all

Phases (each ends with an Approve / Edit / Pause gate):
1. `requirements.md`: user stories + EARS acceptance criteria (R1.1, …)
2. `design.md`: architecture, interfaces, and a traceability table back to the requirement IDs
3. `tasks.md` + code: ordered tasks, each verified, ending in a per-requirement verification report

Phase status lives in each file's frontmatter (`status: draft|approved`), so specs survive across sessions.
