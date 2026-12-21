# Spec-driven development (SDD) lifecycle

All image work, apart from pure file-format conversions, goes through three phases. **Every phase ends at a gate, and you never cross a gate without the user's explicit approval.**

```
prompt ──▶ 1. REQUIREMENTS ──gate──▶ 2. DESIGN ──gate──▶ 3. IMPLEMENTATION ──gate──▶ done
              ▲          │              ▲      │              ▲            │
              └── edit ──┘              └─edit─┘              └── edit ────┘
```

The documents live in the project under `specs/<slug>/`, versioned with the code. The templates are in `$SKILL/templates/spec/`.

| Phase | File | Template |
|---|---|---|
| 1. Requirements | `specs/<slug>/requirements.md` | `templates/spec/requirements.md` |
| 2. Design | `specs/<slug>/design.md` | `templates/spec/design.md` |
| 3. Implementation | `specs/<slug>/tasks.md` + code | `templates/spec/tasks.md` |

Where a spec stands is decided by the hash-bound records in `specs/<slug>/approvals.json`, which only the researcher's `pixi run Approve` writes (`approvals.md`). Check it with `spec-status.sh`: `approved` / `STALE` / `draft`. The frontmatter `status` is for reading only.

## 0. Orient
Run `bash $SKILL/scripts/spec-status.sh` in the project root, then:
- **No arguments:** resume the only unfinished spec, ask which one if there are several, or ask what to build if there are none.
- **An existing slug:** resume that spec at its first non-approved document. If a draft exists, show a summary of it and the gate; don't regenerate it.
- **Anything else:** treat it as a new prompt. Pick a kebab-case slug, create `specs/<slug>/` and start Phase 1.

Before writing anything, read the project's `CLAUDE.md` (if any), `pixi.toml`, and the code and `modules/` the work touches.

## 1. Requirements: *what*, and how we'll know it works (no design yet)
1. Copy `templates/spec/requirements.md` to the project, with `status: draft`.
2. Fill in:
   - The overview.
   - **Definitions** (D-ids) for every domain term the criteria use, plus the **topology checklist** whenever masks, labels, skeletons, graphs, meshes or point sets are involved (`definitions.md`).
   - **Data contract:** one row per input and output (pixel type, labels/units, coordinates and geometry, interpolator, format), plus the types to wrap.
   - User stories, each with **EARS** acceptance criteria numbered `R1.1`, `R1.2`, …:
     - `WHEN <trigger> THE SYSTEM SHALL <response>`
     - `IF <unwanted> THEN THE SYSTEM SHALL <response>`
     - `WHILE <state> THE SYSTEM SHALL <response>`
     - Domain terms cite D-ids. Mark Claude's suggestions `(proposed)` and unknowns `TBD-USER`; never fill a gap with an assumption.
   - **Outputs & validation.**
   - Non-functional requirements, out of scope, and **open questions**. Don't guess quietly.
3. Summarize briefly in chat (stories, criteria count, open questions), run the **pre-gate questions**, then run the **gate**.

## 2. Design: *how* (still no production code)
**Precondition:** `spec-status.sh` shows requirements `approved`.
1. Copy `templates/spec/design.md`, with `status: draft`.
2. Fill in, grounded in real ITK names and the project's code:
   - **Library search** for every step (`library-tiers.md`): run `guide-search.sh` and `itk-search.py`, and record the hits.
   - **Approvals:** before the design gate, ask question A for each tier-2 use and question B for each hand-coded piece, **separately**. Record the answers in the table.
   - **Parameter register** (`parameters.md`): every parameter of every filter, tier-2 call and hand-coded piece, **defaults included**, enumerated from the source headers, not memory. Each row has units, one basis and a justification. Record the enumeration commands.
   - **Composite filter(s):** internal ITK filters in order, parameters (as P-ids), module, `DEPENDS`, wrapped types (`composite-filter.md`), and a **Mermaid diagram of each filter** (`diagrams.md`). That diagram is the source for the module README.
   - **Pipeline:** the change this makes to the project's `ARCHITECTURE.md` diagram.
   - **Scripts:** each one's figure and printed values (`python-scripts.md`).
   - **Environment:** approved packages and any SuperBuild changes.
   - **Guide citations**, checked against `guide/itk_6_migration_guide.md`.
   - **Test plan** (`testing.md`): V-ids with analytic or reference ground truth, justified tolerances, and invariance tests for physical measurements. Every R-id needs a V-id.
   - **Error handling** (one row per `IF … THEN`), **at least one alternative**, and **traceability**: every requirement ID gets a row. If one can't be met, raise it at the gate.
3. Summarize the key decisions, run the **pre-gate questions**, then run the **gate**.

## 3. Implementation
**Precondition:** `spec-status.sh` shows design `approved`. Only then does the gate guard allow code.
1. Copy `templates/spec/tasks.md`: small, verifiable tasks in order, each naming the requirement IDs it covers and how it's verified.
2. Work through them in order (S1–S8). **Tests come first:** phantoms, then pytest tests citing V-ids, run red with the output pasted in `tasks.md`, and only then algorithm code (the gate guard enforces it). Never change a tolerance to pass; report the failure. Warn before the first SuperBuild (hours, 10–20 GB) and run it in the background. After each task, run its check and tick it off.
3. **Every `Set*` call and member default in C++, and every keyword argument that affects results in Python, cites its P-id** (`// P2`, `# P2`). Display-only arguments are marked `# display`. A value with no P-id means the design is incomplete: stop. **Every script in the design's Scripts table calls `itk_provenance`** (`provenance.md`): `start()` before the run and `run.check(f)` after `Update()`. A provenance mismatch is a failure. Fix the code, or reopen the design; never edit the register to match the code.
4. Stick to the approved design. **A new number is a design change** (`parameters.md` § Changes). If it turns out to be wrong or incomplete, **stop**, explain, and propose going back to the Design gate. Never deviate silently. A newly discovered need for a tier-2 library or hand-coding means asking question A or B first.
5. **Diagrams:** copy each filter diagram into `modules/<Module>/README.md`, and update `ARCHITECTURE.md` (diagram, Components, Changelog) for any pipeline change (`diagrams.md`).
6. **Independent conformance review** (S9, `review.md`): `review.py bundle <slug>`, then a fresh general-purpose Agent that reads only the bundle, then save its reply verbatim and run `review.py record`. Ask the researcher about **each** finding in its own question (fix the code and re-review / reopen the design / dismiss with their reason), and fill `## Deviations` in `tasks.md`. Never write `review.md` yourself, and never offer Accept while a finding is unresolved.
7. Finish with a **verification report**: each requirement ID, how it was verified, and pass/fail. Include failures and skipped checks honestly. Suggest running `/smell` on the diff.
8. Run the **gate**. **Start the gate message with `review.md` in full and the spec-check report, both unedited**, then your summary, saying whether `ARCHITECTURE.md` and which filter diagrams changed. Here "Edit" means the user changes implementation features: apply them, update `tasks.md` (and `design.md` if the design changes), re-verify, and gate again.

## Pre-gate questions and spec-check (every gate)
0. Run `pixi run SpecCheck <slug>` (or `python3 $SKILL/scripts/spec-check.py <slug>`). Fix every ERROR, or turn it into a question. The final report is pasted **unedited** into the gate summary, and **Approve is never offered while it shows an ERROR**.
1. **Collect every `TBD-USER`** in Definitions, the Data contract and the Parameter register.
2. **Ask them** with AskUserQuestion, up to 4 per call, repeated until none remain:
   - each question names the item and gives Claude's candidate values, each with a one-line consequence
   - "Other" takes the user's own value
   - record each answer as `user <date>`, with the user's reason as the justification (ask for the reason if they didn't give one)
3. **Never offer Approve while any `TBD-USER` remains.**
4. In the gate summary, show a table of **every `(proposed)` / `proposed` item verbatim** (ID, value, units, basis, justification), headed **"Approving accepts these proposals."** Don't summarise or omit any.

spec-check enforces `TBD-USER`, the register and traceability mechanically. The gate guard hook enforces approvals (`approvals.md`).

## The gate
Ask with AskUserQuestion:
- **Approve**: "Approve <phase> and continue to <next>". For Phase 3: "Accept the implementation".
- **Edit**: "Request changes to <phase>". The notes or "Other" text are the feedback. If the user chooses Edit with no notes, ask what to change; don't guess.
- **Pause**: "Stop here; resume later".

- **On Approve:** **don't approve it yourself.** Ask the user to run `pixi run Approve <slug> <phase>` in their terminal. That command converts the proposed markers, sets the status and records the hash. Then run `spec-status.sh`, and start the next phase only when it shows `approved`. If Approve refuses, show its output and fix the cause.
- **On Edit:** change only the current phase's document, add a `## Changelog` line, summarize what changed, and gate again.
- **On Pause:** leave the document as a draft and give the resume instruction.

**Rules**
- Never write `status: approved`, never run `approve.py`, never touch `approvals.json`. The gate guard blocks all three.
- Approval questions A and B (`library-tiers.md`) are separate from gates and are never bundled into them.
- If an *earlier*, approved phase has to change, set it to `status: draft` and log it. The hash already marks it, and every later phase, as `STALE`. All of them need re-approval.
- Code under `modules/`, `scripts/` and `tests/` can be written only while a spec is in implementation. A blocked write means: go to the gate, don't work around it.
- Keep chat summaries short. The documents hold the detail.
