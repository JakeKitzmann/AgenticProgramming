# Definitions and data contract

The algorithm has to implement **the user's** definitions. A domain term that isn't defined in writing gets defined by whatever the code happens to do, and that hidden choice is exactly what this skill exists to prevent.

## Rules
1. **Every domain term an acceptance criterion uses gets a D-id**: foreground, connected, object, skeleton, branch point, endpoint, spur, cycle, vessel, surface, boundary, and so on. Criteria cite it: "WHEN … THE SYSTEM SHALL count every branch point (D4)".
2. **Operational:** a test could check it. Give values, neighbourhoods and sizes **in physical units**. "Small objects" is not a definition; "connected components (D2) with volume < 5 mm³" is.
3. **Each definition gets a one-line *why*.**
4. **Status:**
   - `user`: the user said it.
   - `(proposed)`: Claude suggested it. It's listed word for word in the gate summary, and approving the requirements accepts it.
   - `TBD-USER`: it can't be inferred. Ask the user before the gate. Never fill it in with an assumption.
5. **Filter parameters that implement a definition** cite it in the register with basis `definition`: `FullyConnected = true`, basis definition, D2.

## Topology checklist
Use it whenever masks, label maps, skeletons, graphs, meshes or point sets are involved. Every item gets a D-id or `n/a: <reason>`.

| Item | Decide | Typical ITK knob (verify in the header) |
|---|---|---|
| Neighbourhood connectivity | 2D: 4 (face) or 8 (face + vertex). 3D: 6 (face), 18 (+ edge) or 26 (+ vertex) | `FullyConnected`: `false` = face only, `true` = all neighbours. **There is no 18 option** in most filters; if you need 18, say so, because it changes the filter choice. |
| Foreground / background | Label values, and whether "not foreground" is one class or several | `ForegroundValue`, `BackgroundValue`, `InsideValue`, `OutsideValue` |
| Holes and cavities | Fill them? Count them? Does an enclosed cavity count as background? | hole-filling filters; the background connectivity is the complement of the foreground's (26 ↔ 6) |
| Cycles and loops | Keep, break or count them? | graph post-processing |
| Junction merging | Do adjacent branch voxels count as one node or several? | post-processing on skeleton |
| Endpoint / branch / spur | Neighbour counts under the chosen connectivity; minimum spur length in mm (pruning) | pruning iterations are in **voxels**, so convert from mm and record the formula (basis `data-derived`) |
| Minimum object size | A threshold in mm³ (or mm² in 2D), not voxels | e.g. `MinimumObjectSize` (voxels): convert from mm³ |
| Graph representation | Nodes (branch points, endpoints?); edges (voxel paths?); attributes (length in mm, radius, tortuosity) | — |
| Image boundary | Objects touching the border: keep, drop or flag? Padding / boundary condition for neighbourhood ops | boundary condition classes such as `ZeroFluxNeumannBoundaryCondition` |
| Physical space | Lengths along a voxel path measured in mm using spacing (anisotropic) | `UseImageSpacing` on filters that have it |

## Data contract
One row per input and output (template in `templates/spec/requirements.md`). The questions to answer:
- **Pixel type × dimension.**
- **Labels and their meaning,** or the intensity units (HU, a.u.).
- **Coordinates:**
  - LPS or RAS
  - origin and direction honoured
  - anisotropic spacing allowed?
  - what happens when two inputs aren't on the same grid
- **Resampling interpolator.** Labels must never use linear interpolation: use `NearestNeighbor` or the GenericLabelInterpolator remote module.
- **File format,** and for DICOM how the series is selected.

## Worked example: vessel skeleton
| ID | Term | Operational definition | Why |
|---|---|---|---|
| D1 | Vessel (foreground) | label 1 in the input mask | input convention |
| D2 | Connected | 26-neighbourhood in 3D | thin oblique vessels would break under 6-connectivity |
| D3 | Skeleton | 1-voxel-thick, topology-preserving medial set of D1 under D2 | the graph must keep the vessel tree's topology |
| D4 | Branch point | skeleton voxel with ≥ 3 skeleton neighbours (D2); adjacent ones merge into one node | otherwise one junction is counted 2–4 times |
| D5 | Endpoint | skeleton voxel with exactly 1 skeleton neighbour (D2) | — |
| D6 | Spur | an endpoint-to-branch segment shorter than 1.0 mm, removed before counting | discretisation noise; value from the user |
| D7 | Segment length | sum of physical distances between consecutive skeleton voxels (spacing-aware) | voxel counts are wrong on anisotropic data |
| D8 | Cycle | kept; reported as count = E − N + C (edges − nodes + components) | anastomoses are real |
