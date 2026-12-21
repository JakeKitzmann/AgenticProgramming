---
name: spec
description: Spec-driven development lifecycle — turn a prompt into an approved requirements spec, then an approved design, then an implementation, with an approve/edit gate between each phase. Use when the user runs /spec, asks to build a feature "spec first" or "with a spec", wants requirements or a design doc before coding, or asks to build a new non-trivial feature where agreeing on requirements and design first would help. Not for small fixes, one-line changes or questions.
argument-hint: "[feature description | spec-slug] (empty = resume / list)"
---

# /spec — Spec-driven development

This adds a software development lifecycle to vibe coding. Work moves through
three phases. **Every phase ends at a gate, and you never cross a gate without
the user's explicit approval.**

```
prompt ──▶ 1. REQUIREMENTS ──gate──▶ 2. DESIGN ──gate──▶ 3. IMPLEMENTATION ──gate──▶ done
              ▲          │              ▲      │              ▲            │
              └── edit ──┘              └─edit─┘              └── edit ────┘
```

- **Approve**: the phase's document is frozen (`status: approved`) and you go on to the next phase.
- **Edit**: you revise the *current* phase from the user's feedback, then show the gate again. Loop as many times as needed.

Artifacts live in the project, under `specs/<slug>/`, so the spec is versioned with the code:

| Phase | File | Template |
|---|---|---|
| 1. Requirements | `specs/<slug>/requirements.md` | [templates/requirements.md](templates/requirements.md) |
| 2. Design | `specs/<slug>/design.md` | [templates/design.md](templates/design.md) |
| 3. Implementation | `specs/<slug>/tasks.md` + code | [templates/tasks.md](templates/tasks.md) |

Each file's YAML frontmatter has `status: draft | approved`. That status is the
single source of truth for where a spec is, so you can resume one in a later session.

---

## Step 0 — Orient

If you started this skill on your own, because the user didn't type `/spec`,
first check with the user in one short question: "This looks like a good fit
for spec-driven development (requirements → design → implementation, with
approval at each step). Want to go spec-first, or should I just build it?" If
they decline, drop the skill and do the task normally.

Run the status script to see which specs exist and what phase each one is in:

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/spec-status.sh"
```

Then route on `$ARGUMENTS`:

- **Empty**: if exactly one spec is unfinished, resume it. If several are, list them and ask which to resume. If none exist, ask the user what they want to build.
- **It matches an existing slug** under `specs/`: resume that spec at its current phase.
- **Anything else**: it is a new feature prompt. Pick a short kebab-case slug, create `specs/<slug>/`, and start Phase 1.

To resume, find the first document that isn't `approved` and re-enter that phase's gate.
If its draft already exists, show a summary of it and the gate. Don't regenerate it.

Before writing anything, read the project's `CLAUDE.md` (if any) and skim the
code the feature touches, so the spec is grounded in the real codebase.

---

## Phase 1 — Requirements

**Goal:** pin down *what* to build and how we'll know it works. Do not design or implement yet.

1. Copy the structure of `templates/requirements.md` into `specs/<slug>/requirements.md`, with `status: draft`.
2. Fill it in from the prompt:
   - **Overview**: one paragraph covering the problem and who it's for.
   - **User stories**: `As a <role>, I want <capability>, so that <benefit>.`
   - **Acceptance criteria** for each story, in EARS form, each one testable and numbered (`R1.1`, `R1.2`, …):
     - `WHEN <trigger> THE SYSTEM SHALL <response>`
     - `IF <unwanted condition> THEN THE SYSTEM SHALL <response>`
     - `WHILE <state> THE SYSTEM SHALL <response>`
   - **Non-functional requirements**: performance, compatibility, security, and anything else that applies.
   - **Out of scope**: say plainly what this spec won't do.
   - **Open questions**: things you couldn't infer. Don't guess quietly; list them here.
3. Present a short summary in chat (stories, criteria count, open questions), then run the **gate**.

## Phase 2 — Design

**Precondition:** `requirements.md` has `status: approved`. If it doesn't, go back to Phase 1.

**Goal:** decide *how* to build it. Still no production code.

1. Create `specs/<slug>/design.md` from `templates/design.md`, with `status: draft`.
2. Fill it in, grounded in the existing code (cite real files and symbols):
   - **Architecture**: components and how they interact. Include a diagram (mermaid or ASCII) when it helps.
   - **Components & interfaces**: new or changed modules, classes, and functions with their signatures.
   - **Data model**: types, schemas, file formats.
   - **Error handling**: one entry for each `IF … THEN` requirement.
   - **Testing strategy**: how each requirement will be verified.
   - **Alternatives considered**: at least one, and why it was rejected.
   - **Traceability**: a table mapping every requirement ID to the design element that satisfies it. Each requirement needs a row. If one can't be satisfied, stop and raise it at the gate.
3. Summarize the key decisions in chat and run the **gate**.

## Phase 3 — Implementation

**Precondition:** `design.md` has `status: approved`.

1. Create `specs/<slug>/tasks.md` from `templates/tasks.md`: an ordered checklist of small, independently verifiable tasks. Each task names the requirement IDs it covers and how it will be verified. Show the plan briefly, then start.
2. Work the tasks in order. After each one, run its verification (tests, build, or a run) and tick it off (`- [x]`) in `tasks.md`.
3. Stick to the approved design. If implementing it shows the design is wrong or incomplete, **stop**. Explain the problem and propose going back to the Design gate. Don't silently deviate.
4. When all tasks are done, give a verification report: each requirement ID, how it was verified, and pass or fail. Report honestly, including any failures and skipped checks. Suggest running `/smell` on the diff.
5. Run the **gate**. Here "Edit" means the user changes implementation features. Apply them, update `tasks.md` (and `design.md` if the design changes), re-verify, and show the gate again.

---

## The gate

At the end of every phase, ask with the AskUserQuestion tool:

- **Approve**: "Approve <phase> and continue to <next phase>". For Phase 3: "Accept the implementation".
- **Edit**: "Request changes to <phase>". The user's notes or "Other" text is the feedback.
- **Pause**: "Stop here; resume later with /spec <slug>".

On **Approve**: set `status: approved` and `approved: <YYYY-MM-DD>` in that file's frontmatter, then start the next phase.
On **Edit**: apply the feedback to the current phase's document only, add a line to that file's `## Changelog`, re-summarize what changed, and show the gate again.
On **Pause**: leave the status as `draft` and end with the resume command.

**Rules:**
- Never mark a document `approved` unless the user chose Approve.
- If the user edits an *earlier*, already-approved phase, set that file back to `draft`. Every later phase then has to be re-checked against it and re-approved.
- Keep chat summaries short. The documents hold the detail.
