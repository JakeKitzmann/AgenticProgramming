---
spec: <slug>
phase: requirements
status: draft
approved:
---

# Requirements — <Feature name>

## Overview
<One paragraph: the problem, who has it, and what success looks like.>

## Definitions
Every domain term the criteria use, defined so a test could check it (reference/definitions.md). Status is `user`, `(proposed)` (suggested by Claude) or `TBD-USER` (must be answered before the gate).

| ID | Term | Operational definition | Why | Status |
|---|---|---|---|---|
| D1 | <term> | <checkable definition: values, neighbourhood, sizes in mm> | <reason> | TBD-USER |

### Topology checklist
Only when masks, labels, skeletons, graphs, meshes or point sets are involved. Otherwise delete this and write "n/a: <reason>". Each item gets a D-id or `n/a: <reason>`.
- [ ] Neighbourhood connectivity (2D 4/8; 3D 6/18/26): <D…>
- [ ] Holes and cavities: <D…>
- [ ] Cycles and loops: <D…>
- [ ] Junction merging (adjacent branch voxels → one node?): <D…>
- [ ] Endpoint / branch point / spur rules, minimum lengths and sizes in mm: <D…>
- [ ] Graph representation (nodes, edges, edge attributes): <D…>
- [ ] Behaviour at the image boundary: <D…>

## Data contract
One row per input and output. Mark unknowns `TBD-USER` and Claude's suggestions `(proposed)`.

| Dataset | Role | Modality | Pixel type × dim | Labels / intensity units | Coordinates & geometry | Resampling (interpolator) | Format |
|---|---|---|---|---|---|---|---|
| `<name>` | input | <CT, MR, …> | `<float>` × 3 | <HU / a.u. / 0 bg, 1 fg (D1)> | <LPS; anisotropic spacing allowed?; direction honoured> | <none / Linear / NearestNeighbor (labels)> | <NRRD, NIfTI, DICOM series> |

- **Types to wrap for Python:** <pixel types × dimensions the scripts will call with>

## User stories & acceptance criteria

### Story 1 — <short name>
As a <role>, I want <capability>, so that <benefit>.

- **R1.1** WHEN <trigger> THE SYSTEM SHALL <response>. (Use D-ids for domain terms, e.g. "every branch point (D3)".)
- **R1.2** IF <unwanted condition> THEN THE SYSTEM SHALL <response>.

## Outputs & validation
- **Outputs:** <images (type, format), measurements (units), figures>
- **Validation:** <how correctness is judged: reference segmentation, known value, visual review>

## Non-functional requirements
- **NFR1** <performance / memory / platform constraint>

## Out of scope
- <explicitly excluded>

## Open questions
- <unknowns to resolve before approval>

## Changelog
- <YYYY-MM-DD> Initial draft.
