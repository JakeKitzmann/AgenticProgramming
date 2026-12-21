# Test-first verification against ground truth

A passing test has to mean **the code is right**, not that the test was fitted to the code. So:
1. The tests (inputs, expected values, tolerances) are designed **in the design's Test plan** and approved before any code exists.
2. Expected values come from **ground truth the code can't influence**.
3. The tests are written and run **red** before the algorithm, and the gate guard enforces this.

## The Test plan (design.md)
`| ID | Covers | Input | Expected | Tolerance | Tolerance basis | Justification |`

- **ID:** `V1`, `V2`, … (V for verification). Not T, which collides with T1/T2-weighted MRI and with task steps.
- **Covers:** the R-ids (and D-ids) the test checks. Every R-id needs at least one V-id.
- **Expected:**
  - `analytic: …` (a closed-form value from a phantom)
  - or `reference: …` (annotations, a reference segmentation, a published value)
  - **Never** a value taken from running the code.
- **Tolerance:** `exact`, or a number with units (`±0.7 mm`, `≤ 2 %`, `Dice ≥ 0.85`).
- **Tolerance basis**, exactly one, with its justification:

| Basis | Justification must give |
|---|---|
| `analytic-bound` | the bound and why it holds. For example: counts are integers, so exact; a centreline length error is ≤ one voxel diagonal √(sx²+sy²+sz²) per endpoint. |
| `convergence-study` | the resolutions tested (e.g. 1, 0.5, 0.25 mm), and the criterion that the error shrinks toward the analytic value |
| `literature` | `[bibkey]` + page/section, e.g. inter-rater Dice for the structure |
| `user-decision` | the researcher's reason |

**Never choose or loosen a tolerance to make a failing test pass.** A failure is reported as a failure, with the measured value. Changing a tolerance or an expected value edits `design.md`: the design goes STALE, the gate guard closes, and the researcher must re-approve. That's intended.

## Analytic phantoms: `tests/phantoms.py`
Placed by `init-project.sh`. These are closed-form shapes evaluated on the image's **physical** grid with NumPy. That's the one sanctioned use of array code, because it builds test ground truth, not an image algorithm. **Never build a phantom with a filter under test.**

```python
from phantoms import grid, variants, sphere, capsule, y_bifurcation, torus, box, empty, full, to_image
g = grid(size=(64, 64, 64), spacing=(0.5, 0.5, 0.5))          # x,y,z order; mm
mask, truth = y_bifurcation(g, junction=(16, 16, 16), ends=[(16, 28, 16), (6, 8, 16), (26, 8, 16)], radius=1.5)
image = to_image(mask, g)                                     # itk image with spacing/origin/direction
```

| Phantom | `truth` (continuous shape, closed form) | Typical use |
|---|---|---|
| `sphere(g, center, radius)` | volume 4/3·πr³; 0 endpoints, branch points and cycles; 1 component | volume, connected components, the skeleton of a blob |
| `capsule(g, a, b, radius)` | centreline \|b−a\| (the medial axis is exactly the segment); volume πr²L + 4/3·πr³; 2 endpoints | length, thinning, endpoints |
| `y_bifurcation(g, junction, ends[3], radius)` | 1 branch point, 3 endpoints, centreline = Σ arm lengths | branch-point definitions (D-ids), junction merging |
| `torus(g, center, major R, minor r)` | volume 2π²Rr², centreline 2πR, 1 cycle | cycle handling, loop counting |
| `box(g, lo, hi)` | volume ∏(hi−lo) | boundary handling, sizes |
| `empty(g)`, `full(g)` | 0 / 1 component | edge cases: `IF … THEN` requirements |

- Arrays are in z,y,x order, like `itk.array_view_from_image`.
- Voxelised measurements converge to `truth`. That's exactly what the tolerance covers.
- Need a shape not listed? Add a closed-form function plus its truth, and a test of the phantom itself.
- The phantom geometry has its own tests in the skill (`scripts/tests/test_phantoms.py`).

## Invariance tests (any physical measurement)
`variants(g)` yields `isotropic`, `anisotropic` (z spacing ×3), `rotated` (30° about z, around the grid centre) and `translated` grids over the same physical region. Build the same phantom on each and require the **same physical answer** within tolerance. This catches index-space bugs: ignoring spacing, ignoring direction, assuming origin 0. Keep phantoms near the centre, so the rotated grid doesn't clip them.

## Real-data layer (second)
When the data contract names reference data, add `reference:` rows giving the dataset, the agreement metric with units (Dice, HD95 in mm, a count error), and the threshold with its justification, usually `literature` (inter-rater variability) or `user-decision`. Phantoms come first; real data shows the method transfers.

## Order, enforced
1. **S2:** phantoms for every V-id.
2. **S3:** pytest tests in `tests/`, each citing its V-id (`# V3` above the function, or in its docstring). Tolerance literals carry `# V3`. Run `pixi run TestPython` and paste the **red** output into `tasks.md`.
3. **S4:** only now does the gate guard allow algorithm code under `modules/` (except `modules/*/test/`) and `new-module.sh`. Until every V-id is cited by a pytest test, it blocks them and lists the missing V-ids.
4. **S5:** green, with no tolerance changed.

Writing a C++ test is optional per V-id, and should cite the V-id in the file.

## Checked by spec-check
- plan rows: 7 columns, unique IDs, no placeholders, `analytic:`/`reference:`, tolerance format, basis, literature key + locator, Covers IDs exist
- every R-id has a V-id
- every `test_*` cites an existing V-id
- once code exists, every V-id has a test
