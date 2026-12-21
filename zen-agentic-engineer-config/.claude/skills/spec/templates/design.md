---
spec: <slug>
phase: design
status: draft
approved:
requirements_approved: <YYYY-MM-DD of the requirements.md approval this design is based on>
---

# Design — <Feature name>

## Architecture
<How the pieces fit together. Diagram if useful.>

```mermaid
flowchart LR
  A[Input] --> B[Component] --> C[Output]
```

## Components & interfaces
| Component | File | New / changed | Responsibility |
|---|---|---|---|
| `<Name>` | `path/to/file` | new | <one line> |

<Key signatures:>
```
<function / class signatures>
```

## Data model
<Types, schemas, file formats.>

## Error handling
| Condition (req ID) | Behavior |
|---|---|
| R1.2 | <what happens> |

## Testing strategy
<Unit / integration / manual checks, and which requirements each covers.>

## Alternatives considered
- **<Option>**: rejected because <reason>.

## Traceability
| Requirement | Satisfied by | Verified by |
|---|---|---|
| R1.1 | `<Component.method>` | `<test name>` |

## Changelog
- <YYYY-MM-DD> Initial draft.
