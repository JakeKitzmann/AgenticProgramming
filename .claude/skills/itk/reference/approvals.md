# Approvals and the gate guard

**Approval is the researcher's action, bound to the exact text approved.** Claude runs the gate conversation. The researcher makes the approval, with a command, in their own terminal.

## Flow at every gate
1. Claude runs `pixi run SpecCheck <slug>` and pastes the report **unedited** into the gate summary.
   - With any ERROR, there's no Approve option: fix the errors, or ask about them.
   - Before that, the pre-gate questions for `TBD-USER` items (`sdd.md`).
2. Claude asks the gate question (Approve / Request changes / Pause).
3. On **Approve**, Claude says: *"Please run `pixi run Approve <slug> <phase>` in your terminal."*
   - Claude **never** runs it, and never edits `status:` or `approvals.json`; the hook blocks both.
   - `! pixi run Approve …` may work, but the hook docs don't say whether `!` commands go through hooks. If it's blocked, use a terminal pane.
4. Claude runs `bash $SKILL/scripts/spec-status.sh` and continues only when the phase shows `approved`.

## What `pixi run Approve <slug> <phase>` does (`scripts/approve.py`)
1. Refuses unless the previous phase is `approved` (by hash) and spec-check has no ERROR for this phase.
2. Prints every proposed item it's about to accept.
3. Rewrites the markers:
   - `(proposed)` → `user`
   - register `proposed` → `user (<phase> <date>)`
   - frontmatter `status: approved`, `approved: <date>`
4. Appends to `specs/<slug>/approvals.json`:
   - phase, file, **SHA-256** of the approved file, approver (`git config user.name`), date, git HEAD
   - `based_on`: the hash of the previous phase it builds on

   Commit this file with the documents.

## States (`spec-status.sh`)
| State | Meaning |
|---|---|
| `approved` | the file's hash equals its latest record, and the previous phase is `approved` with the hash this record was based on |
| `STALE` | approved once, but the file, or something it builds on, changed since. Treat as draft and re-approve. |
| `draft` | never approved |

- Editing an approved document makes it STALE immediately, and every later phase with it.
- To reopen a document deliberately, Claude sets `status: draft` and adds a changelog line.
- The frontmatter `status` is for reading only; the records decide.

## The gate guard (`scripts/gate-guard.py`, PreToolUse hook)
`init-project.sh` installs it in the project's `.claude/settings.json`. It's inactive outside ITK-skill projects.

| Rule | Blocks |
|---|---|
| a | Write/Edit under `modules/`, `scripts/`, `tests/` unless some spec is **in implementation** (design `approved`, implementation not yet `approved`) |
| b | any edit to `specs/*/approvals.json` |
| c | writing `status: approved` into a spec document |
| d | editing the project's `.claude/settings*.json` |
| e | Bash that runs `approve.py` / `pixi run Approve` or mentions `approvals.json` (stage it with `git add specs/`) |
| f | Bash that visibly writes into `modules/`, `scripts/` or `tests/` (redirection, `tee`, `sed -i`, `cp`/`mv`/`rm`, `new-module.sh`, …) while rule (a) would block |
| g | **tests first:** while the open spec has a V-id no pytest test cites, Write/Edit under `modules/` (except `modules/*/test/`), `new-module.sh`, and Bash writes into `modules/` (`testing.md`) |
| h | any write to `scripts/*_outputs/provenance.json`, through file tools or Bash; only `itk_provenance` writes it when a script runs (`provenance.md`) |
| i | Write/Edit of `specs/*/review.md`, and Bash writes naming it, except `review.py record` (`review.md`) |

A blocked call returns the reason to Claude. If the guard itself errors, it **fails open** with a visible `gate-guard internal error (allowed)` message, so a bug can't wedge the session. Report it.

## What this does and doesn't guarantee
- **Guaranteed:**
  - approvals are bound to content by hash
  - any change after approval shows as `STALE` (`spec-status`, spec-check, Doctor)
  - `approvals.json` is committed, so any edit to it is visible in `git log`
  - every script run records its effective parameters against the approved register (`provenance.md`)
- **Not guaranteed:**
  - Bash write detection is pattern-based, so an obfuscated command could get past rule (f)
  - Claude could, in principle, find another route around the hook
- **The promise is detectability, not impossibility.** A bypass leaves evidence: a hash mismatch, or a diff to `approvals.json`.
- Review the spec diff and `approvals.json` in each PR.

## Tests
`python3 -m unittest` in `scripts/tests/` covers:
- spec-check: one seeded defect per rule, plus a clean fixture
- approvals: approve → valid, edit → stale, chain invalidation, refusal on ERROR, no-op re-approval
- the hook: each rule blocks and allows, non-project passthrough, fail-open
