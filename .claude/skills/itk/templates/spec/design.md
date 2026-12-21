---
spec: <slug>
phase: design
status: draft
approved:
requirements_approved: <YYYY-MM-DD of the requirements.md approval this design is based on>
---

# Design — <Feature name>

## Pipeline
<The steps from input to output, as a diagram when useful.>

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
| Class | Module | Internal ITK filters (in order) | Exposed parameters | DEPENDS |
|---|---|---|---|---|
| `itk::<Name>ImageFilter` | `modules/<Module>` | `<FilterA>` → `<FilterB>` | `<Param>` (<type>, default) | `ITK<…>` |

- **Wrapping:** `<WRAP_ITK_REAL / explicit pairs>` × dims `<2;3>`
- **Hand-coded pieces:** <none, or the piece + its approval B reference>

## Scripts
| Script | Runs | Figure | Printed values |
|---|---|---|---|
| `scripts/<name>.py` | `itk.<filter_snake>` | `<name>_outputs/result.png`: <what it shows> | <metric (unit)> |

## Environment
- Tier-2 packages to add (each approved): <`pixi add …` / none>. No `[itk]` extras.
- SuperBuild changes: <remote modules / pixel types to enable, or none>

## Guide citations
- §NNN <section>: <what it's used for>. Checked against the ITK 6 migration guide: <ok / change>.

## Error handling
| Condition (req ID) | Behavior |
|---|---|
| R1.2 | <what happens> |

## Testing strategy
- **C++ (CTest):** <input → baseline comparison>
- **Python (pytest):** <wrapped filter vs. baseline; physical space preserved>
- **Scripts:** run with `pixi run Run <name>`; `.md` Outputs filled from that run.

## Alternatives considered
- **<Option>**: rejected because <reason>.

## Traceability
| Requirement | Satisfied by | Verified by |
|---|---|---|
| R1.1 | `<Component>` | `<test>` |

## Changelog
- <YYYY-MM-DD> Initial draft.
