# Report: `/spec` skill for spec-driven development

**Date:** 2026-12-21
**Status:** Built and installed locally. **Update (2026-12-21):** the skill and `/smell` moved from `zen-agentic-engineer-config/.claude/` to this repo's `.claude/`, and `install.sh` was restored to terminal-only; the paths below are the original ones.

## Goal

Build a Claude Code skill for the spec-driven development lifecycle described in `agentic.md`. The lifecycle adds a software development process to vibe coding:

1. Start with a prompt and turn it into a **requirements spec**. Approve it, or edit it until you're happy.
2. Turn the approved requirements into a **design**. Approve it, or edit it.
3. **Implement** the approved design. Accept the result, or edit the implementation's features.

## Approach

I followed the existing `/smell` command's conventions. It lives in `zen-agentic-engineer-config/.claude/commands/`, and `install.sh` symlinks it into `~/.claude/`.

I made `/spec` a **skill** (a folder with a `SKILL.md`) rather than a single command file, because it comes with template files and a helper script. I also extended the installer to link skills as well as commands.

## What the skill does

```
prompt ──▶ 1. REQUIREMENTS ──gate──▶ 2. DESIGN ──gate──▶ 3. IMPLEMENTATION ──gate──▶ done
              ▲          │              ▲      │              ▲            │
              └── edit ──┘              └─edit─┘              └── edit ────┘
```

### Usage
- `/spec <feature description>` starts a new spec in `specs/<slug>/` in the current project.
- `/spec <slug>` resumes a spec at its current phase.
- `/spec` on its own resumes the only unfinished spec, or lists them if there are several.

### Phases
| Phase | Output | Contents |
|---|---|---|
| 1. Requirements | `requirements.md` | Overview, user stories, numbered acceptance criteria in EARS form (`WHEN … THE SYSTEM SHALL …`), non-functional requirements, out of scope, open questions |
| 2. Design | `design.md` | Architecture (with a diagram), components and interfaces, data model, error handling, testing strategy, alternatives considered, and a traceability table mapping every requirement ID to the design |
| 3. Implementation | `tasks.md` + code | Ordered, verifiable tasks ticked off as they're done, then a pass/fail verification report per requirement and a suggestion to run `/smell` on the changes |

### Gates
Each phase ends with a question offering three choices:
- **Approve**: marks the document `status: approved` with a date, then moves to the next phase.
- **Edit**: revises the current phase from the user's feedback, adds a changelog entry, and shows the gate again.
- **Pause**: leaves the document as a draft so it can be resumed later with `/spec <slug>`.

### Rules that keep the process honest
- Claude never marks a phase approved unless the user chose Approve.
- If the user edits a phase that was already approved, it goes back to draft, and every later phase has to be re-checked and approved again.
- If implementation shows the design is wrong, Claude stops and brings the user back to the design gate instead of quietly deviating from it.
- The verification report has to include failures and skipped checks.

### Resuming across sessions
Each document's frontmatter records `status: draft | approved`, and that field is the only record of where a spec is. `scripts/spec-status.sh` reads it and prints each spec's current phase, so work can pick up in a new session.

## Files

**New**, in `zen-agentic-engineer-config/.claude/skills/spec/`:
| File | Purpose |
|---|---|
| `SKILL.md` | Workflow instructions: orientation, the three phases, and the gate protocol |
| `templates/requirements.md` | Requirements template |
| `templates/design.md` | Design template |
| `templates/tasks.md` | Task list and verification report template |
| `scripts/spec-status.sh` | Lists specs and the phase each one is in |

**Changed:**
- `zen-agentic-engineer-config/install.sh`: now symlinks every `.claude/skills/*/` folder into `~/.claude/skills/`, with the same idempotent backup-and-relink behavior as commands. It also makes the skill scripts executable and mentions `/spec` in the next-steps message.
- `agentic.md`: added a `/spec` usage section and updated the next-steps line.

**Installed:** symlinked `~/.claude/skills/spec` to the skill folder in this repo, so `/spec` works in new Claude Code sessions.

## Verification
- Ran `bash -n install.sh`: no syntax errors.
- Tested `spec-status.sh` on four sample specs in a scratch directory, one at each stage. It correctly reported `1-requirements (draft)`, `2-design (draft)`, `3-implementation (missing)` and `done`. With no `specs/` directory, it printed "No specs/ directory — no specs yet."
- **Not yet tested:** a full run through all three phases in a live session.

## Design choices you may want to revisit
- **Automatic invocation:** Claude can start the skill on its own when a request looks like non-trivial feature work, or when the user asks for "spec first", requirements, or a design doc before coding. It skips small fixes and questions. When it starts the skill without the user typing `/spec`, it first asks whether they want to go spec-first or just build it. (Originally the skill was user-triggered only, via `disable-model-invocation: true`. That line was removed.)
- **Spec location:** specs are written to `specs/<slug>/` in the project root.
- **Requirement format:** EARS-style acceptance criteria, chosen because each one is testable and can be traced through design and verification.

## Next steps
1. Run `/spec` on a small real feature to try the full lifecycle.
2. Commit the changes once you're happy with them.
