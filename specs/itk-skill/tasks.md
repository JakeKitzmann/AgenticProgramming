---
spec: itk-skill
phase: implementation
status: approved
approved: 2026-12-21
design_approved: 2026-12-21
---

# Implementation tasks — ITK skill

**Constraints from the user (2026-12-21):** no ITK build on this machine, and no project test runs. "Just write the skill." Verification is therefore **static only**: `bash -n`, `python -m py_compile`, line counts, and review against the design. Anything that needs running ITK, Pixi environments or cookiecutter is **DEFERRED** to the first real use in another repo.

Skill root: `.claude/skills/itk/` (below, `itk/`).

- [x] **T1** Bundle the guide: text sections → `itk/guide/text/`, text-only `INDEX.md`, `itk_6_migration_guide.md` at `v6.0rc01`. Covers R8.1, R8.2. Verified: no PDFs, 1.9 MB, 66/66 INDEX links resolve.
- [x] **T2** `scripts/guide-search.sh`. Covers R1.3, R8.2, R8.3. Verified: "composite filter" → §012 first; "EuclideanDistancePointMetric" → §057 Point Set Registration; an unknown term exits 1; no args exits 2.
- [x] **T3** Templates: `pixi.toml`, `SuperBuild/CMakeLists.txt`, `SuperBuild/VerifyPin.cmake`, `gitignore`, `script.md`. Covers R6.3, R7.1, R7.3, R7.6, R7.8. Verified before the "stop testing" instruction: `pixi task list` lists all 8 tasks; `$HOME`/`$PIXI_PROJECT_ROOT` expand in `[activation.env]` (design risk retired); a configure-only SuperBuild run writes `ITK_WRAP_IMAGE_DIMS "2;3"`, `Module_RANSAC`, `ITK_WRAP_double` and the ccache launchers into the ITK initial cache; `VerifyPin.cmake` rejects a mismatched SHA. Its success path wasn't confirmed (the scratch clone was at the wrong commit), so that's DEFERRED.
- [x] **T4** `scripts/init-project.sh`. Covers R7.1. Verify: `bash -n`; review.
- [x] **T5** `scripts/new-module.sh` + `templates/module/` (composite `.h`/`.hxx`/test skeletons; ITKModuleTemplate pinned at `c1e0bbd`). Covers R3.2, R3.1, R3.6. Verify: `bash -n`; review. Running it is DEFERRED.
- [x] **T6** `scripts/build-modules.sh`, `scripts/itk-link.sh`, `scripts/run-tests.sh`. Covers R4.2, R4.3, R7.10. Verify: `bash -n`; review.
- [x] **T7** `scripts/itk-doctor.sh`. Covers R1.10, R7.5, R7.7, R7.10. Verify: `bash -n`; review.
- [x] **T8** `scripts/freeze-requirements.py`. Covers R7.4, R7.5, R7.9. Verify: `py_compile`; review.
- [x] **T9** `scripts/itk-search.py`. Covers R1.3. Verify: `py_compile`; review.
- [x] **T10** Reference docs (`library-tiers`, `spec-addendum`, `composite-filter`, `superbuild`, `pixi-project`, `python-scripts`). Covers R1.2–R1.11, R2.2, R2.3, R3.x, R4.x, R5.x, R6.x, R7.x. Verify: review against the traceability table.
- [x] **T11** `SKILL.md`. Covers R1.1, R1.2, R1.6, R1.9, R1.10, R2.1, NFR3. Verify: ≤150 lines; frontmatter parses.
- [x] **T12** Install: `~/.claude/skills/itk` → `<repo>/.claude/skills/itk` (and `spec` and `/smell` re-pointed after the move). Covers NFR1. Verified with `ls -la`.
- [x] **T14** Merge the SDD lifecycle into the ITK skill: `reference/sdd.md`, `templates/spec/*` (ITK sections built in), `scripts/spec-status.sh`, SKILL.md lifecycle section; remove `.claude/skills/spec` and its `~/.claude` link; update `agentic.md`. Covers R2.1, NFR1. Verified: SKILL.md 90 lines; no stale `/spec` or `spec-addendum` references; `bash -n spec-status.sh`.
- [x] **T15** Diagrams (Story 9, issues #3/#4): `templates/ARCHITECTURE.md`, `templates/module/README.md`, `reference/diagrams.md`; `init-project.sh` places ARCHITECTURE.md; `new-module.sh` writes the module README; `Doctor` check 6; spec design/tasks templates, `sdd.md` and `SKILL.md` rule 10. Covers R9.1–R9.6. Verified: `bash -n` on the changed scripts; review.
- [x] **T16** Definitions + data contract (Story 10, #9): requirements template (Definitions, topology checklist, Data contract), `reference/definitions.md`, `sdd.md` Phase 1 + pre-gate questions. Covers R10.1–R10.6. Verified: review.
- [x] **T17** Parameter register (Story 11, #7): design template register + enumeration line, `reference/parameters.md`, `templates/references.bib` + `init-project.sh`, P-id convention in `composite-filter.md`, `python-scripts.md`, `itkFilter.h/.hxx`, `sdd.md` Phase 2/3 + gate rules, `SKILL.md` rule 11, README. Covers R11.1–R11.9. Verified: `bash -n`; scratch `init-project.sh` places `references.bib`; review.
- [x] **T18** spec-check (Story 12, #13): `scripts/speclib.py`, `scripts/spec-check.py` (requirements, register, traceability, P-ids in C++/Python, test R-ids, proposed-after-approval, phase scoping); Pixi `SpecCheck`; Doctor check 7; `sdd.md` gate step. Covers R12.1–R12.8. Verified: `test_spec_check.py` 32 tests (a seeded defect per rule + a clean fixture) pass on Python 3.13 and macOS system 3.9; unfilled template correctly fails.
- [x] **T19** Mechanical approvals (Story 13, #11): `scripts/approve.py`, hash chain in `speclib.py`, `spec-status.sh` → hash states, `scripts/gate-guard.py` rules a–f + passthrough + fail-open, `templates/claude-settings.json` placed by `init-project.sh`, Pixi `Approve`, Doctor check 8, `reference/approvals.md` (incl. limits), `sdd.md`/`SKILL.md` rule 12, README. Covers R13.1–R13.8. Verified: `test_approvals.py` 8 + `test_gate_guard.py` 13 tests pass; scratch `init-project.sh` → installed hook command blocks a premature `scripts/` write (exit 2). NOT verified: whether `!` commands pass through hooks (verify on first use, #16).
- [x] **T20** Test-first verification (Story 14, #10): Test plan (V-ids) in the design template; `templates/tests/phantoms.py` (sphere, capsule, Y, torus, box, empty, full; physical grids; `variants`; `to_image`), placed by `init-project.sh`; tasks template → S1–S8 red-first with a red-run slot; spec-check plan rules + V-id test citation (legacy R-id mode kept) + `# V<n>` marker + phantom-helper exemption; gate-guard rule (g) tests-first; `reference/testing.md`; `sdd.md`, `approvals.md`, `composite-filter.md`, `SKILL.md` rule 13, README. Covers R14.1–R14.12. Verified: 80 unit tests pass (Python 3.13; 3.9 with the 9 phantom tests skipped, no NumPy); `to_image` geometry round-trip checked against **ITK 5.4.5** (PyPI, not the 6.0 SuperBuild); mutation check: disabling rule (g) or plan coverage fails its test; scratch init places `tests/phantoms.py`.
- [x] **T21** Run provenance (Story 15, #12): `speclib.py` register/composite/scripts parsing + `getter_name`/`parse_value`/`values_equal`; `scripts/itk_provenance.py`; spec-check rules `provenance-missing`, `getter-missing`, `p-value` + exemptions; gate-guard rule (h); `init-project.sh` copies; Doctor check 9; fixtures; `test_provenance.py`; `reference/provenance.md`; skeleton/template/doc pointers. Covers R15.1–R15.13. Verified: 116 unit tests pass (Python 3.13; 3.9 with 10 skipped: phantoms + real ITK); `test_provenance.py` runs the helper as a real script against an approved fixture project in a temp git repo; real-ITK case (`MedianImageFilter` Radius read back as `[2, 2, 2]`, header metadata from a written `.nrrd`) on **ITK 5.4.5**; mutation check: disabling float32 equality, bool strictness, R15.5 refusal, R15.4 exit, the outputs-not-dirty exclusion, rule (h), `p-value` or `getter-missing` each fails its tests; scratch `init-project.sh` places identical copies, which raise no spec-check errors; found and fixed a negated-literal bug in `p-value` (`-0.5` matched `0.5`).
- [x] **T22** Conformance review (Story 16, #14): `scripts/review.py` (bundle, record); `speclib.py` fingerprint/header/deviation parsing; spec-check review rules (strict/lenient); gate-guard rule (i); `reference/review.md`; tasks template S9 + Deviations; `sdd.md`, `SKILL.md`, `approvals.md`; tests. Covers R16.1–R16.9. Verified: 138 unit tests pass (Python 3.13; 3.9 with 10 skipped); `test_review.py` 20 tests (bundle contents incl. no `tasks.md`, diff since the design-approval commit vs untracked full text, verbatim record + header, malformed reports refused, fingerprint ignores outputs, every spec-check rule, strict/lenient, Approve refusal, accepted-spec skip); rule (i) blocks/allows; CLI smoke run of `record` and `bundle`; mutation check: disabling stale-code, strict mode, fixed-but-still-reported, resolution forms, record validation, fingerprint exclusions, rule (i) or the diff base each fails its tests. Design amendment found during implementation: review rules skipped for accepted specs (whole-project fingerprint). NOT run: a real subagent review on a real project (#16).
- [ ] **T13** DEFERRED to the first real use: SuperBuild, end-to-end example project, running the scripts, behavioral checks in a fresh session.

## Verification report
Static verification only (user instruction). **Ran** = executed here; **Static** = `bash -n` / `py_compile` / review; **DEFERRED** = needs a real project with a SuperBuild.

| Requirement | How verified | Result |
|---|---|---|
| R1.1 | `SKILL.md` description lists the trigger terms; frontmatter parses (`name`, `description`) | Static ✔ · behavioral trigger DEFERRED |
| R1.2–R1.8 | `SKILL.md` rule 2 + `library-tiers.md` (order, search procedure, tier-2 table, qualification rule, approval questions A/B) | Static ✔ · behavioral (ICP, MONAI) DEFERRED |
| R1.3 | `guide-search.sh` | Ran ✔ (§012, §057; exit 1/2 paths) · `itk-search.py` DEFERRED |
| R1.9–R1.11 | `SKILL.md` rule 7, `library-tiers.md`, `python-scripts.md` conversions; `Doctor` stray-ITK check | Static ✔ |
| R2.1–R2.3 | `SKILL.md` lifecycle + `reference/sdd.md` + `templates/spec/*` | Static ✔ |
| R3.1–R3.6 | `composite-filter.md`, `templates/module/*`, `new-module.sh` patches | Static ✔ · compile DEFERRED |
| R4.1–R4.4 | `composite-filter.md` (wrap, pytest), `build-modules.sh` (ITK_DIR, warning scan), `itk-link.sh` | Static ✔ · build/import DEFERRED |
| R5.1–R5.2 | `python-scripts.md`, `SKILL.md` rule 6 | Static ✔ |
| R6.1–R6.7 | `python-scripts.md` procedure + `templates/script.md` | Static ✔ |
| R7.1–R7.3 | `init-project.sh`, `templates/pixi.toml` | Ran ✔ `pixi task list` (8 tasks), `[activation.env]` expansion · `init-project.sh` itself Static |
| R7.4–R7.5, R7.9 | `freeze-requirements.py` (`--check`), `Doctor` | Static ✔ · run DEFERRED |
| R7.6, R7.8 | `templates/SuperBuild/*` | Ran ✔ configure-only (cache args incl. `2;3`, remote modules, ccache); `VerifyPin` rejects a wrong SHA · success path + build DEFERRED |
| R7.7, R7.10 | `_common.sh::need_itk`, `itk-doctor.sh` (pin, tag, v6.0.0 notice) | Static ✔ |
| R8.1–R8.3 | `guide/` | Ran ✔ no PDFs, 1.9 MB, 66/66 links; migration guide bundled |
| R9.1–R9.6 | Templates + `diagrams.md` + `init-project.sh`/`new-module.sh`/`itk-doctor.sh` check 6 + `SKILL.md` rule 10 | Static ✔ · run DEFERRED |
| R10.1–R10.6 | Requirements template, `definitions.md`, `sdd.md` pre-gate questions | Static ✔ · mechanical checks in #11/#13 |
| R11.1–R11.9 | Design template register, `parameters.md`, skeletons, `references.bib` | Static ✔ · scratch init ✔ · P-id check in #13 |
| R12.1–R12.8 | `spec-check.py`, `speclib.py`, Doctor 7, `sdd.md` | 32 unit tests ✔ |
| R13.1–R13.8 | `approve.py`, `gate-guard.py`, settings template, Doctor 8, `approvals.md` | 21 unit tests ✔ · installed-hook smoke ✔ · `!` behaviour UNVERIFIED |
| R14.1–R14.12 | Test plan template, `phantoms.py`, spec-check plan rules, gate-guard (g), `testing.md` | 80 unit tests ✔ · phantom geometry vs closed form ✔ · `to_image` on ITK 5.4.5 ✔ (6.0 DEFERRED) |
| NFR1 | `~/.claude/skills/itk` → `<repo>/.claude/skills/itk` | Ran ✔ |
| NFR2 | `osx-arm64` + `linux-64`; scripts avoid bash-4 features | Static ✔ · Linux untested |
| R15.1–R15.13 | `itk_provenance.py`, `speclib.py` comparison, spec-check R15.9 rules, gate-guard (h), `init-project.sh`/Doctor check 9, `provenance.md` | 116 unit tests ✔ · real ITK 5.4.5 read-back + header ✔ · mutation check ✔ · Doctor check 9 `bash -n` only · ITK 6.0 DEFERRED (#16) |
| R16.1–R16.9 | `review.py`, `speclib.py` review parsing + fingerprint, spec-check review rules, gate-guard (i), `reference/review.md`, tasks template S9 + Deviations | 138 unit tests ✔ · mutation check ✔ · real subagent review DEFERRED (#16) |
| NFR3 | `SKILL.md` 106 lines; detail in `reference/` | Ran ✔ |
| NFR4, NFR5 | Pixi-only tools (incl. `git`); `SKILL.md` rule 10 + `superbuild.md`; `Build` never triggers `SuperBuild` | Static ✔ |

**Known gaps:** nothing here has been exercised against a real ITK build. The first real use should run, in order: `init-project.sh`, `pixi run SuperBuild`, `new-module.sh`, `Build`/`Test`/`TestPython`, a script plus its `.md`, `Freeze`, `Doctor`. That run will confirm the design's open risks: `Module_ITKTestKernel` with `BUILD_TESTING=OFF`, external-module wrapping registering in `itk.Configuration`, and ccache hit rates.

## Changelog
- 2026-12-21 Initial plan. ITK builds are out of bounds on this machine (user instruction), so the build-dependent verification is deferred.
- 2026-12-21 Skill location changed to this repo's `.claude/skills/itk/` (NFR1).
- 2026-12-21 Switched to static-only verification (user: "just write the skill"). T1–T3 and T12 done. Design note: Pixi's task shell has no `for` loops, so the C++ test loop moved into `scripts/run-tests.sh`.
- 2026-12-21 T4–T11 done (static verification). Verification report filled in.
- 2026-12-21 The user accepted the implementation and asked to merge SDD into the skill; T14 done.
- 2026-12-21 Approved (final gate).
- 2026-12-21 T15 (diagrams, issues #3/#4) done; reopened for implementation acceptance.
- 2026-12-21 Gate feedback: added a root `install.sh`, a one-line `curl … | bash` setup for a new machine (clone or pull, link `~/.claude`, Pixi, terminal setup), and documented it in the README. Tested in a throwaway HOME: fresh clone, idempotent re-run, run from a local clone.
- 2026-12-21 Implementation accepted.
- 2026-12-21 T16–T17 (issues #9, #7) done; reopened for implementation acceptance.
- 2026-12-21 T16–T17 accepted.
- 2026-12-21 T18–T19 (issues #13, #11) done; reopened for implementation acceptance.
- 2026-12-21 T18–T19 accepted.
- 2026-12-21 T20 (issue #10) done; reopened for implementation acceptance.
- 2026-12-21 T20 accepted.
- 2026-12-21 T21 (issue #12) done; reopened for implementation acceptance.
- 2026-12-21 T21 accepted.
- 2026-12-21 T22 (issue #14) done; reopened for implementation acceptance.
- 2026-12-21 T22 accepted.
