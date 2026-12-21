---
spec: <slug>
phase: design
status: draft
approved:
requirements_approved: <YYYY-MM-DD of the requirements.md approval this design is based on>
---

# Design — <Feature name>

## Pipeline
<The steps from input to output. This becomes the change to the project's `ARCHITECTURE.md` diagram (reference/diagrams.md).>

```mermaid
flowchart LR
  A[input image] --> B[step 1] --> C[step 2] --> D[output + figure]
```

## Library search
One row per pipeline step. Record the commands you ran and what they found (see reference/library-tiers.md).

| Step | Tier-1 search (command → hits) | Tier-1 verdict | Tier-2 considered | Chosen | Approval |
|---|---|---|---|---|---|
| <step> | `guide-search.sh <term>` → §NNN; `itk-search.py <term>` → <names> | ✔ `<ITKFilter>` / ✘ <why> | <lib.function> | ITK / <lib> / hand-code | — / A: <date, yes> / B: <date, yes> |

## Composite filter(s)
| Class | Module | Internal ITK filters (in order) | Exposed parameters (P-ids) | Fixed internal parameters (P-ids) | DEPENDS |
|---|---|---|---|---|---|
| `itk::<Name>ImageFilter` | `modules/<Module>` | `<FilterA>` → `<FilterB>` | P2 | P1, P3 | `ITK<…>` |

**How `<Name>ImageFilter` works.** This is the source of the diagram copied into `modules/<Module>/README.md`:
```mermaid
flowchart LR
  in([itk::Image&lt;float,3&gt;]) --> a[FilterA<br/>param = value] --> b[FilterB<br/>param = value] --> out([itk::Image&lt;unsigned char,3&gt;])
```

- **Getters:** every P-id in the Exposed and Fixed columns has `Get<Parameter>()` on the composite, which run provenance reads back (reference/provenance.md).
- **Wrapping:** `<WRAP_ITK_REAL / explicit pairs>` × dims `<2;3>`
- **Hand-coded pieces:** <none, or the piece + its approval B reference>

## Parameter register
Every parameter of every filter, tier-2 call and hand-coded piece, **defaults included** (reference/parameters.md). Keep the column order fixed and one parameter per row. Code cites the ID at each use (`// P2`, `# P2`). `TBD-USER` rows must be answered before the gate. On approval, `proposed` rows become `user (design <date>)`.

| ID | Component | Parameter | Value | Units | Basis | Justification / source | Decided by |
|---|---|---|---|---|---|---|---|
| P0 | all ITK filters | ProcessObject: NumberOfWorkUnits, ReleaseDataFlag, … | defaults | — | itk-default-accepted | <why they can't change the output here> | proposed |
| P1 | `<FilterA>` | `<Param>` | `<value>` | <mm / voxels / —> | <definition / literature / data-derived / itk-default-accepted / user-decision / sensitivity-tested> | <D-id / [bibkey] §x / formula / reason> | TBD-USER |

**Enumeration commands** (proof nothing was skipped): <for each filter, the header or Doxygen source read, including superclasses>

## Scripts
| Script | Runs | Figure | Printed values |
|---|---|---|---|
| `scripts/<name>.py` | `itk.<FilterName>.New(…)` + `itk_provenance` | `<name>_outputs/result.png`: <what it shows> | <metric (unit)> |

## Environment
- Tier-2 packages to add (each approved): <`pixi add …` / none>. No `[itk]` extras.
- SuperBuild changes: <remote modules / pixel types to enable, or none>

## Guide citations
- §NNN <section>: <what it's used for>. Checked against the ITK 6 migration guide: <ok / change>.

## Error handling
| Condition (req ID) | Behavior |
|---|---|
| R1.2 | <what happens> |

## Test plan
Designed and approved **before any code** (reference/testing.md). Expected values come from analytic phantoms (`tests/phantoms.py`) or an independent reference, never from the code under test. Every requirement needs at least one V-id. Every pytest test cites its V-id. A changed tolerance is a design change.

| ID | Covers | Input | Expected | Tolerance | Tolerance basis | Justification |
|---|---|---|---|---|---|---|
| V1 | <R-ids, D-ids> | <phantom + grid, or dataset> | analytic: <closed-form value> / reference: <source> | <exact / ±x units> | <analytic-bound / convergence-study / literature / user-decision> | <the bound, the resolutions, [bibkey] §x, or your reason> |
| V2 | <R-ids> | <V1 phantom × anisotropic / rotated / translated grids> | analytic: same as V1 | <±x units> | analytic-bound | invariance: physical answer independent of sampling |

- **C++ (CTest):** <which V-ids also run as C++ tests>
- **Scripts:** run with `pixi run Run <name>`; `.md` Outputs filled from that run. Each run checks its effective parameters against this register (`provenance.json`). A script must be listed in the Scripts table above to run.

## Alternatives considered
- **<Option>**: rejected because <reason>.

## Traceability
| Requirement | Satisfied by | Verified by |
|---|---|---|
| R1.1 | `<Component>` | `<test>` |

## Changelog
- <YYYY-MM-DD> Initial draft.
