---
spec: <slug>
phase: implementation
status: draft
approved:
design_approved: <YYYY-MM-DD of the design.md approval this plan is based on>
---

# Implementation tasks — <Feature name>

Steps are `S<n>` (not T: that collides with T1/T2-weighted MRI and with the design's V-ids). **Tests come before algorithm code**; the gate guard enforces it.

- [ ] **S1** Project + ITK: `init-project.sh` (if new) → `pixi install` → `pixi run SuperBuild` (warned, background) — verify: `pixi run Doctor` pin + import ok
- [ ] **S2** Phantoms for every V-id from `tests/phantoms.py` — verify: phantom truth matches the plan
- [ ] **S3** pytest tests, one or more per V-id, each citing it — verify: `pixi run TestPython` **fails (red)**; paste the output below
- [ ] **S4** `new-module.sh <Module> <Filter>`; composite filter + DEPENDS + `.wrap`; P-ids on every parameter — covers R… — verify: `pixi run Build` with zero wrapping warnings
- [ ] **S5** C++ test + baseline; `pixi run Test` and `pixi run TestPython` **green**, with no tolerance changed — verify: all V-ids pass
- [ ] **S6** `scripts/<name>.py` → `pixi run Run <name>` → `<name>.md` from that run — covers R… — verify: Outputs match the run
- [ ] **S7** Diagrams: filter diagram from design.md → `modules/<Module>/README.md`; `ARCHITECTURE.md` diagram + Components + Changelog — verify: `pixi run Doctor` shows no diagram warnings
- [ ] **S8** `pixi run Freeze` → `pixi run SpecCheck <slug>` → `pixi run Doctor` — verify: all ok
- [ ] **S9** Independent conformance review (reference/review.md): `review.py bundle` → fresh Agent → `review.py record` → a question per finding → Deviations below — verify: `pixi run SpecCheck <slug>` clean with every task ticked

## Red run (S3)
```
<paste the failing pytest output here, before any algorithm code exists>
```

## Verification report
| V-id | Covers | Test | Result (value vs. expected ± tolerance) |
|---|---|---|---|
| V1 | R1.1 | `tests/test_<name>.py::test_…` | pass / FAIL: <value> |

## Deviations
<!-- One row per finding of the conformance review (reference/review.md), or `None (review <n>)`. Never left empty. -->
| Review | Finding | Category | Resolution |
|---|---|---|---|

## Changelog
- <YYYY-MM-DD> Initial plan.
