---
spec: <slug>
phase: implementation
status: draft
approved:
design_approved: <YYYY-MM-DD of the design.md approval this plan is based on>
---

# Implementation tasks — <Feature name>

- [ ] **T1** Project + ITK: `init-project.sh` (if new) → `pixi install` → `pixi run SuperBuild` (warned, background) — verify: `pixi run Doctor` pin + import ok
- [ ] **T2** `new-module.sh <Module> <Filter>`; composite filter + DEPENDS + `.wrap` — covers R… — verify: `pixi run Build` with zero wrapping warnings
- [ ] **T3** C++ test + baseline — covers R… — verify: `pixi run Test`
- [ ] **T4** pytest — covers R… — verify: `pixi run TestPython`
- [ ] **T5** `scripts/<name>.py` → `pixi run Run <name>` → `<name>.md` from that run — covers R… — verify: Outputs match the run
- [ ] **T6** Diagrams: filter diagram from design.md → `modules/<Module>/README.md`; `ARCHITECTURE.md` diagram + Components + Changelog — covers R9.x — verify: `pixi run Doctor` shows no diagram warnings
- [ ] **T7** `pixi run Freeze` → `pixi run Doctor` — verify: all ok

## Verification report
| Requirement | How verified | Result |
|---|---|---|
| R1.1 | `<test / command>` | pass / fail |

## Changelog
- <YYYY-MM-DD> Initial plan.
