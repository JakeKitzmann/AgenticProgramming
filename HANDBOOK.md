# The `/itk` handbook

What the tool is, what it guarantees, the full specification in summary, and how a research project runs with it day to day. For installation and first-time setup, see the [README](README.md#zero-to-operational). The normative specification is in [`specs/itk-skill/`](specs/itk-skill/), and this handbook summarises it.

**Contents**
1. [Purpose](#1-purpose)
2. [What you get: the guarantees](#2-what-you-get-the-guarantees)
3. [Concepts and IDs](#3-concepts-and-ids)
4. [The lifecycle in practice: a worked example](#4-the-lifecycle-in-practice-a-worked-example)
5. [Your commands vs. Claude's](#5-your-commands-vs-claudes)
6. [Changing things after approval](#6-changing-things-after-approval)
7. [The full specification (Stories 1–16)](#7-the-full-specification-stories-116)
8. [Components reference](#8-components-reference)
9. [Mechanical checks reference](#9-mechanical-checks-reference)
10. [Limits: what this does not guarantee](#10-limits-what-this-does-not-guarantee)
11. [Status and roadmap](#11-status-and-roadmap)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. Purpose

Agentic coding is fast, but in research code its typical failure is quiet: a default parameter nobody chose, a 6- vs 26-connectivity decision made silently, a tolerance loosened until the test passes, a hand-written algorithm where a validated one existed. These bugs don't crash anything. They change results.

`/itk` is a Claude Code skill that makes such choices **visible, decided by you, and checked by machines rather than by the agent's diligence**. It combines two things:

- **Spec-driven development (SDD).** Every piece of image work goes requirements → design → implementation, and each phase ends at a gate that only you can pass. The spec is the contract, and it is where responsibility lives. If the code does what the approved spec says, a wrong result traces back to a decision you can read, date and revisit.
- **ITK-first engineering.** Claude is an integrator, not an algorithm designer. It wires together validated filters (ITK first, then libraries you approve one use at a time, and hand-coding only with specific approval) into C++ composite filters, builds them into a per-project ITK 6.0, and calls them from minimal Python scripts.

## 2. What you get: the guarantees

| You want to be sure that… | Mechanism | Enforced by |
|---|---|---|
| every domain term means one thing | Definitions table (D-ids) and a topology checklist in the requirements | spec-check: `undefined-term`, `d-id` |
| no parameter is chosen silently | Parameter register (P-ids): every parameter of every filter, **defaults included**, with value, units, basis and justification | spec-check: `register-*`, `p-id-cxx`, `p-id-py`, `p-id-unknown` |
| no value, citation or definition is assumed | `TBD-USER` items must be answered by you; Claude's suggestions are marked `(proposed)` and listed verbatim at the gate | spec-check: `tbd`, `proposed-after-approval` |
| approval really came from you, for exactly this text | `pixi run Approve`, which you run, records a SHA-256 of the approved file; any later edit makes it **STALE** | `approve.py`, hash chain in `speclib.py` |
| no code exists before an approved design | gate-guard hook | hook rules (a), (f) |
| Claude can't approve its own work | gate-guard hook | hook rules (b)–(e) |
| tests aren't fitted to the code | Test plan (V-ids) approved before code; expected values from analytic phantoms or independent references; justified tolerances; tests written and run **red** first | hook rule (g); spec-check `plan-*`, `test-v-id`, `v-unimplemented` |
| the code that ran used the values you approved | run provenance: every parameter is read back from the live filter objects and compared with the register, with no tolerance; a mismatch stops the run | `itk_provenance.py`; spec-check `p-value`, `getter-missing`, `provenance-missing`; hook rule (h) |
| results trace to exact code, environment and data | `provenance.json`: commit and dirty flag, ITK pin, environment hashes, input hashes and geometry, design approval hash | `itk_provenance.py` |
| the agent that wrote the code doesn't certify it | an independent conformance review by a fresh subagent, bound by fingerprint to the exact code it reviewed; every finding resolved by you | `review.py`; spec-check `review-*`, `deviation*`; hook rule (i) |
| the environment is reproducible | Pixi for everything, ITK built from git at a pinned SHA, `requirements.txt` with exact versions | `pixi run Doctor`, `pixi run Freeze` |
| hand-coding never replaces an existing algorithm | library order ITK → approved tier-2 → hand-code; a Library search table records what was searched | skill rules; your questions A and B |

The overall promise is **detectability, not impossibility**. See [§10](#10-limits-what-this-does-not-guarantee).

## 3. Concepts and IDs

| ID | Where | Meaning |
|---|---|---|
| `R3.2` | requirements.md | an acceptance criterion in EARS form (`WHEN … THE SYSTEM SHALL …`) |
| `D4` | requirements.md, Definitions | an operational definition of a term (for example, "branch point = skeleton voxel with ≥ 3 neighbours under D2") |
| `P7` | design.md, Parameter register | one parameter of one component; cited in code as `// P7` or `# P7` |
| `V2` | design.md, Test plan | a verification: input, expected value (`analytic:` or `reference:`), tolerance and its basis. pytest tests cite it. (Not "T", which collides with T1/T2-weighted MRI.) |
| `S4` | tasks.md | an implementation step (S1–S9, in red-first order) |
| `F1` | review.md | a finding of the conformance review |

**Register bases.** Each P-id has exactly one basis:
- `definition`: follows from a D-id
- `literature`: a `[bibkey]` from `references.bib` with a page or section
- `data-derived`: a written formula, such as `round(1.0 mm / min(spacing))`
- `itk-default-accepted`: needs a reason why the default suits *this* data
- `user-decision`: your reason
- `sensitivity-tested`: a link to the sweep result

**Tolerance bases.** Each V-id's tolerance has exactly one basis: `analytic-bound`, `convergence-study`, `literature` or `user-decision`.

**Approval states**, shown by `spec-status.sh`:
- `draft`: never approved
- `approved`: the hash matches, and so does the chain to the previous phase
- `STALE`: edited after approval, or an earlier phase was re-approved

## 4. The lifecycle in practice: a worked example

*Goal: count branch points and total vessel length in a 3D vessel mask.*

### Phase 1: Requirements (what, and how we'll know)
You open Claude Code in your project and type:
```
/itk count branch points and total length of the vessel skeleton in data/vessels.nrrd
```
Claude writes `specs/vessel-skeleton/requirements.md`. It contains:
- **Definitions D1–D8:**
  - vessel = label 1
  - connected = 26-neighbourhood
  - skeleton = 1-voxel-thick, topology-preserving medial set
  - branch point = ≥ 3 skeleton neighbours, adjacent ones merged
  - endpoint = exactly 1 neighbour
  - spur = an endpoint-to-branch segment shorter than 1.0 mm, removed
  - length = spacing-aware sum of distances
  - cycles = kept and counted as E − N + C
- **Data contract:** pixel types, label values, geometry, file formats, and the types to wrap.
- **EARS criteria:** for example, `R1.2 WHEN the skeleton is computed THE SYSTEM SHALL count branch points (D4)…`.

Before the gate, Claude asks every `TBD-USER` item. For example: *"Spur threshold (D6): what length, and why?"* It then lists each `(proposed)` item verbatim. It runs `pixi run SpecCheck vessel-skeleton` and pastes the report. With any ERROR there is no Approve option.

**Gate:** Approve / Request changes / Pause. If you choose Approve, Claude asks you to run, in **your own terminal**:
```
pixi run Approve vessel-skeleton requirements
```
This refuses if spec-check has errors. It converts the proposals to decisions, hashes the file, and appends the record to `specs/vessel-skeleton/approvals.json`. Commit that file with the document.

### Phase 2: Design (how; still no code)
Claude writes `design.md`:
- **Library search:** `guide-search.sh` and `itk-search.py` hits for each step. In this example it finds an ITK thinning filter (for instance `BinaryThinningImageFilter3D`, in a remote module), so nothing is hand-coded. Any tier-2 library use, or any hand-coding, gets its own question (A or B) to you, never bundled into the gate.
- **Composite filter table and a Mermaid diagram:** internal filters in order, owned P-ids, module, `DEPENDS`, wrapped types.
- **Parameter register:** every parameter of every filter, defaults included, enumerated from the ITK headers (the enumeration commands are recorded). For example:

  | ID | Component | Parameter | Value | Units | Basis | Justification | Decided by |
  |---|---|---|---|---|---|---|---|
  | P1 | ConnectedComponentImageFilter | FullyConnected | true | — | definition | D2 | proposed |
  | P4 | spur pruning | MinLength | 1.0 | mm | user-decision | "shorter spurs are noise at our resolution" | user 2026-12-21 |
- **Test plan:** for example, V1 is a Y-bifurcation phantom, analytic 1 branch point and 3 endpoints, `exact`, `analytic-bound`. V2 is the same phantom on anisotropic, rotated and translated grids, with the same answer (invariance). V3 is a torus phantom, analytic 1 cycle. Every R-id has at least one V-id.
- **Scripts table**, error handling, alternatives, and traceability for every R-id.

Same pre-gate questions, the same spec-check, the same gate. Approve with `pixi run Approve vessel-skeleton design`. **Now, and only now, the gate guard lets Claude write code.**

### Phase 3: Implementation (red first, then green)
Claude works through `tasks.md`:
1. **S1** Project and ITK. `pixi run SuperBuild` is warned about first (hours, 10–20 GB) and runs in the background.
2. **S2–S3** Phantoms from `tests/phantoms.py`, then pytest tests citing V1–V3. `pixi run TestPython` **fails**, and the red output is pasted into `tasks.md`. Until every V-id has a test, the hook blocks all module code.
3. **S4** `new-module.sh`, then the composite filter. Every `Set*` and member default carries `// P<n>`. There is a getter for every owned P-id; fixed ones read the internal filter.
4. **S5** `pixi run Build` (zero wrapping warnings), `pixi run Test`, then `pixi run TestPython` **green**, with no tolerance changed. A failing test is reported as a failure, never "fixed" by loosening the tolerance.
5. **S6** `scripts/vessel_stats.py` runs with `pixi run Run vessel_stats`. The script does this:
   ```python
   run = itk_provenance.start(__file__, inputs=["data/vessels.nrrd"])
   f = itk.VesselSkeletonImageFilter.New(mask, SpurLength=1.0)  # P4
   f.Update()
   run.check(f)   # every P-id read back and compared, or exit 1 before any figure is saved
   ```
   Its `.md` is filled from that real run, including the provenance block:
   ```
   provenance: specs/vessel-skeleton design 3f2a9c1e0b7d (approved 2026-12-21) · commit 9b1c2d3e4f5a (clean) · ITK 6.0.0 (pin …)
   inputs: data/vessels.nrrd 7d4e2a1b9c0f
   parameters: 6 match, 1 derived, 0 mismatch → scripts/vessel_stats_outputs/provenance.json
   ```
6. **S7–S8** Diagrams, `Freeze`, `SpecCheck`, `Doctor`.
7. **S9** Independent review:
   - `review.py bundle` writes the reviewer's only input: the prompt, your approved documents, the spec-check report and the code diff.
   - A fresh subagent reviews it. It never sees `tasks.md` or the conversation.
   - Its reply is saved verbatim, and `review.py record` writes `specs/vessel-skeleton/review.md` with hashes of the spec and code.
   - For **each** finding you're asked: *fix the code* (then re-review), *reopen the design*, or *dismiss with your reason*. The answers go into `tasks.md` `## Deviations`.

**Implementation gate.** The message opens with `review.md` and the spec-check report, both unedited, then the verification report (each V-id: value vs. expected ± tolerance, pass/fail). If you accept, run `pixi run Approve vessel-skeleton implementation`. It refuses if the review is missing, stale or has unresolved findings.

## 5. Your commands vs. Claude's

| Only you | Claude (you may also) |
|---|---|
| `pixi run Approve <slug> <phase>`, in your own terminal | `pixi run SpecCheck <slug>`, `bash $SKILL/scripts/spec-status.sh` |
| answering gate, A/B and finding questions | writing specs, code, tests and scripts within the gates |
| editing `.claude/settings.json` (the hook) | `pixi run Build / Test / TestPython / Run / Freeze / Doctor` |
| deciding `TBD-USER` values, tolerances and dismissals | `review.py bundle` / `record`, and the reviewer subagent |
| committing and pushing | proposing values, always marked `(proposed)` |

## 6. Changing things after approval

| You want to… | What happens |
|---|---|
| change a parameter value | **A new number is a design change.** `design.md` goes back to draft with a changelog line (old → new, why), then the design gate and Approve again. The hash makes the design STALE, so the hook blocks code until it's re-approved. Provenance would catch the code running a value the register doesn't have. |
| change a tolerance or an expected value | the same: it's a design change (R14.11) |
| add or change a requirement | reopen `requirements.md`. Re-approving it makes the design and implementation STALE, and they're re-checked and re-approved. |
| add a library | question A (tier 2) or B (hand-code) first, then a design change |
| tweak code after the review | the code fingerprint changes, so spec-check reports `review-stale-code`. Run the review again. |
| run a script with uncommitted code | allowed, but marked: `dirty: true`, and a `WARNING: results from uncommitted code` line lands in the `.md`. Commit and re-run before results go into a paper. |
| explore freely | spike mode (quarantined) is planned in #18. Until then, explore outside the project or in a branch that isn't merged. |

## 7. The full specification (Stories 1–16)

The normative text is [`specs/itk-skill/requirements.md`](specs/itk-skill/requirements.md); [`design.md`](specs/itk-skill/design.md) and [`tasks.md`](specs/itk-skill/tasks.md) hold the design and the verification record. Every story below is approved.

| # | Story | Key requirements |
|---|---|---|
| 1 | **ITK first, hand-coding last** | R1.1–R1.11: ITK (including remote modules) first; the eligible tier-2 list (ANTs, greedy, MONAI, nnU-Net, TotalSegmentator, TorchIO, NiBabel, DIPY, nilearn, VTK/PyVista, Open3D, PyRadiomics, pydicom/highdicom), **each use approved by you**; hand-coding only with specific approval; no array-only image libraries; one ITK binding; metadata preserved |
| 2 | **Always spec-driven** | R2.x: every image task goes through the three phases; only pure I/O conversions skip |
| 3 | **Pipelines as C++ composite filters** | R3.x: ITKModuleTemplate layout under `modules/`; composite filters only, no pixel loops without approval |
| 4 | **Python wrapping built into ITK** | R4.x: `.wrap` files; modules build into the project's SuperBuild ITK (no wheels); zero wrapping warnings; a pytest per wrapped filter |
| 5 | **Use from Python** | R5.x: Python orchestrates only (I/O, calls, plots) |
| 6 | **Minimal, documented scripts** | R6.1–R6.7: `.py` only; least code; one figure plus printed values; a same-stem `.md` whose Outputs come from a real run |
| 7 | **Reproducible environments** | R7.1–R7.10: Pixi for every dependency; ITK 6.0 from git at a pinned SHA (`v6.0rc01` until `v6.0.0`); per-project SuperBuild; `requirements.txt` with exact pins and the ITK SHA |
| 8 | **Software Guide as reference** | R8.x: guide text bundled and searchable; ITK 6 migration guide overrides it |
| 9 | **Diagrams that stay current** | R9.1–R9.6: Mermaid; one diagram per composite filter (design and module README); project `ARCHITECTURE.md` updated with every pipeline change |
| 10 | **Definitions and data contract** | R10.1–R10.6: D-ids, topology checklist, data contract, `TBD-USER` and `(proposed)` marking |
| 11 | **Parameter register** | R11.1–R11.9: every parameter, defaults included; units; one basis; P-ids in code; a new number is a design change; `references.bib` |
| 12 | **spec-check** | R12.1–R12.8: lint plus traceability from spec to code to tests, run before every gate, report pasted unedited |
| 13 | **Approvals you make, enforced by hooks** | R13.1–R13.8: `pixi run Approve`; hash-chained `approvals.json`; gate-guard hook; fail-open, visibly |
| 14 | **Test-first against ground truth** | R14.1–R14.12: Test plan (V-ids); analytic phantoms; invariance tests; justified tolerances; red-first order enforced by the hook |
| 15 | **Run provenance** | R15.1–R15.13: read-back of effective parameters by P-id; comparison without tolerance; fail on mismatch; refuse without an approved design; code, environment and input record; dirty runs marked; static value checks; `provenance.json` protected |
| 16 | **Independent conformance review** | R16.1–R16.9: fresh-context reviewer on a spec-only bundle; fixed finding categories; `review.md` bound to code by fingerprint; required Deviations; enforced by spec-check and Approve |

Non-functional requirements:
- **NFR1:** a single skill, symlinked into `~/.claude`.
- **NFR2:** macOS arm64 and Linux.
- **NFR3:** a short `SKILL.md`, with the detail in `reference/`.
- **NFR4:** no root and no system installs.
- **NFR5:** SuperBuild warnings and background runs.

## 8. Components reference

Everything lives in `.claude/skills/itk/` (written `$SKILL` below; `$ITK_SKILL_DIR` inside `pixi run`).

**Skill files**
| Path | Purpose |
|---|---|
| `SKILL.md` | the rules Claude follows (14 engineering rules plus the lifecycle) |
| `reference/sdd.md` | the full lifecycle and gate protocol |
| `reference/definitions.md`, `parameters.md`, `testing.md`, `provenance.md`, `review.md`, `approvals.md` | the specification machinery, one topic each |
| `reference/library-tiers.md`, `composite-filter.md`, `superbuild.md`, `pixi-project.md`, `python-scripts.md`, `diagrams.md` | the engineering recipes |
| `guide/` | ITK Software Guide text, index, and the ITK 6 migration guide |
| `templates/` | spec templates, `pixi.toml`, SuperBuild, module skeleton, script `.md`, `phantoms.py`, `references.bib`, hook settings |

**Scripts**
| Script | Run by | Does |
|---|---|---|
| `init-project.sh` | you or Claude, once | writes `pixi.toml`, SuperBuild, hook settings, `references.bib`, `tests/phantoms.py`, the provenance helper copies, `ARCHITECTURE.md`, folders |
| `spec-status.sh` / `speclib.py status` | anyone | hash-based state of every spec |
| `spec-check.py` (`pixi run SpecCheck`) | Claude before every gate | lint plus traceability (§9) |
| `approve.py` (`pixi run Approve`) | **you only** | hash-bound approval record |
| `gate-guard.py` | Claude Code, before each tool call | the PreToolUse hook (§9) |
| `itk_provenance.py` (copied to `scripts/`) | every script | read-back, comparison, `provenance.json` |
| `review.py` | Claude at S9 | reviewer bundle; recording `review.md` |
| `new-module.sh` | Claude at S4 | scaffold a module from ITKModuleTemplate |
| `build-modules.sh`, `itk-link.sh`, `run-tests.sh` | Pixi tasks | build, link and test modules |
| `guide-search.sh`, `itk-search.py` | Claude in design | search the guide and the built ITK, rather than recalling from memory |
| `freeze-requirements.py` (`pixi run Freeze`) | Claude | `requirements.txt` |
| `itk-doctor.sh` (`pixi run Doctor`) | anyone | pin, import path, stray PyPI ITK, requirements, diagrams, spec-check on every spec, hook present, stale approvals, helper drift |

**A project's layout**
```
pixi.toml  pixi.lock  requirements.txt  references.bib  ARCHITECTURE.md
.claude/settings.json            # gate-guard hook
SuperBuild/                      # builds ITK at the pin
specs/<slug>/                    # requirements.md design.md tasks.md approvals.json review.md
modules/<Module>/                # composite filter module (+ README with diagram)
tests/phantoms.py  tests/test_*.py
scripts/<name>.py  <name>.md  <name>_outputs/ (figures, provenance.json)
scripts/itk_provenance.py  scripts/itk_speclib.py   # skill copies; don't edit
build/                           # git-ignored: ITK source/build, module builds, review bundles
```

## 9. Mechanical checks reference

**Gate-guard hook rules** (`.claude/settings.json`; active only inside ITK-skill projects)
| Rule | Blocks Claude from… |
|---|---|
| a | writing under `modules/`, `scripts/`, `tests/` unless a spec is in implementation (design approved, implementation not yet) |
| b | editing `approvals.json` |
| c | writing `status: approved` into a spec |
| d | editing `.claude/settings*.json` |
| e | running Approve, or touching `approvals.json`, via Bash |
| f | Bash writes into code folders while (a) would block |
| g | module code before every V-id has a pytest test (tests first) |
| h | writing `provenance.json` |
| i | writing `review.md` other than through `review.py record` |

**spec-check rules**, by area:
- **Requirements:** `ears`, `d-id`, `undefined-term`, `vague` (WARN), `d-unused` (WARN), `tbd`, `proposed-after-approval`
- **Register:** `register-row`, `register-dup`, `register-empty`, `register-basis`, `register-definition`, `register-literature`, `register-decided`
- **Test plan:** `plan`, `plan-row`, `plan-dup`, `plan-empty`, `plan-expected`, `plan-tolerance`, `plan-basis`, `plan-literature`, `plan-covers`, `plan-coverage`
- **Traceability:** `traceability`
- **Code:** `p-id-cxx`, `p-id-py`, `p-id-unknown`, `p-id-unused` (WARN), `p-value`, `getter-missing`, `provenance-missing`, `syntax`
- **Tests:** `test-v-id`, `test-r-id`, `v-unimplemented`, `untested` (WARN)
- **Review:** `review-missing`, `review-stale-spec`, `review-stale-code`, `deviations-missing`, `deviation-unresolved`

  These are strict at Approve and once all tasks are ticked, WARN while tasks are open, and skipped for already-accepted specs.

Every rule has a unit test. The suite is in `$SKILL/scripts/tests/` and runs with `python3 -m unittest discover -s tests` from `$SKILL/scripts`. It has 138 tests and needs no ITK build; the real-ITK and NumPy cases are skipped when those are missing.

## 10. Limits: what this does not guarantee

- **Detectability, not impossibility.** The hook matches Bash write patterns; an obfuscated command could get past it. A bypass still leaves evidence: a hash mismatch, a STALE state, or a diff to a committed record.
- **Specs can be wrong.** The tool guarantees that the code matches *your* spec. It can't make the spec scientifically right. That's why definitions, bases and justifications are written down where reviewers, co-authors and future you can read them.
- **Read-back sees what the filter object holds.** A composite could hold a value and not use it. Phantom tests are what close that gap.
- **The reviewer is the same model family.** It's independent of the implementation history, not of the model's blind spots, so still read `review.md` and the diff yourself. The fingerprint proves *which* code was reviewed, not that the report wasn't edited before it was recorded.
- **Real data.** Phantoms test the algorithm's definition. Agreement with reality needs the real-data layer: reference annotations, as rows in the Test plan.

## 11. Status and roadmap

- **Built and unit-tested:** everything in §7–§9. 138 tests pass, and each safeguard was mutation-checked (disable it, and a test fails).
- **Verified on ITK 5.4.5 only:** phantom-to-image conversion, provenance read-back, and header metadata.
- **Not yet run end to end** (the first real project on a capable machine, #16):
  - the ITK 6.0 SuperBuild
  - module wrapping
  - a real script run with provenance
  - a real subagent review
  - whether `!`-prefixed commands in Claude Code pass through the hook (until that's known, run Approve in a separate terminal)
- **Planned:**
  - #15 sensitivity analysis, for parameters no source can fix
  - #18 quarantined spike mode, for exploration
  - #8 automatic parameter enumeration (`itk-params`)

Tracking issue: #17.

## 12. Troubleshooting

| Symptom | Cause, and what to do |
|---|---|
| `gate-guard: writing … is blocked: no spec is in implementation` | The design isn't approved, or is STALE. Finish the design gate, then run `pixi run Approve <slug> design` yourself. |
| `tests first (R14.9): … blocked` | Some V-id has no pytest test. Write the tests from the Test plan, run them red, and record the output in `tasks.md`. |
| `itk_provenance: refusing to run` | The script isn't in exactly one design's Scripts table, or that design is draft or STALE. |
| `MISMATCH P2 …`, exit 1 | The code runs a value that isn't in the register. Fix the code, or reopen the design. Never edit the register to match the code. |
| `✗ refused: spec-check reports N error(s)` from Approve | Run `pixi run SpecCheck <slug>`, fix the errors at the gate, and approve again. |
| `review-stale-code` | The code changed after the review. Run S9 again. |
| `pixi run Doctor`: helper copies differ | The skill was updated. Re-copy `scripts/itk_provenance.py` and `scripts/itk_speclib.py` from `$SKILL/scripts/` (`speclib.py` → `itk_speclib.py`). |
| `import itk` loads the wrong ITK | `pixi run Link`. Remove any PyPI `itk` package or `[itk]` extra. Doctor reports both. |
| SuperBuild runs out of memory | Lower `CMAKE_BUILD_PARALLEL_LEVEL` in `pixi.toml`. Wrapping needs about 2 GB per job. |
