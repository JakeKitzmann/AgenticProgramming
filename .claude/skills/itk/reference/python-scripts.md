# Python scripts and their `.md` files

Python is for **orchestration only**: I/O, parameters, calling the wrapped composite filters (`itk.<name>`) and approved tier-2 functions, and plotting or summarising results. No image algorithms in Python: no pixel loops, no hand-written numerics, and no chains of ITK filters (those belong in a composite filter).

## Rules
- `.py` files only. **No notebooks, no HTML reports, no viewers.**
- Use the **least code** that loads the input, runs the algorithm and shows the result. That's usually about 20 lines. No `argparse` unless the user needs command-line inputs, no classes, no frameworks.
- Show results as one simple matplotlib figure, saved as PNG into `scripts/<stem>_outputs/`, plus printed key values. Use the `Agg` backend; don't call `plt.show()`.
- Use `itk` only, never SimpleITK directly. Keep physical space intact:
  - **ITK → NumPy:** `itk.array_view_from_image(img)` (a view, axes in z,y,x order).
  - **NumPy → ITK:** `out = itk.image_view_from_array(arr); out.CopyInformation(reference)`, or set spacing, origin and direction explicitly.
  - **Tier-2 boundaries** (ANTs, MONAI, …): convert through NumPy and copy spacing, origin and direction explicitly on both sides. Note the axis order.
- **Provenance on every run** (`provenance.md`): `itk_provenance.start(__file__, inputs=[…])` first, and `run.check(f, …)` right after `Update()`. Use the object form (`itk.<Filter>.New(…)`), not the functional `itk.<filter_snake>(…)`, so that there's an object to read back from.
- **Every keyword argument that affects results cites its register ID** (`sigma=0.5,  # P2`), and is passed explicitly even when it equals the default. Display-only arguments are marked `# display` (`parameters.md`).
- Show anisotropic data with the right aspect ratio (`aspect=spacing[1]/spacing[0]` for the slice shown).

## Skeleton
```python
"""<one line: what this runs>. Docs: <name>.md"""
from pathlib import Path
import itk, matplotlib
import itk_provenance
matplotlib.use("Agg")
import matplotlib.pyplot as plt

run = itk_provenance.start(__file__, inputs=["data/<input>"])
out = Path(__file__).with_name(Path(__file__).stem + "_outputs")
out.mkdir(exist_ok=True)

image = itk.imread("data/<input>", itk.F)
f = itk.<FilterName>.New(image, <Param>=<value>)  # P<n>
f.Update()
run.check(f)                     # reads back every P-id; exits 1 on a mismatch, before anything is saved
result = f.GetOutput()
print(f"<metric>: {<value>:.3f} <unit>")

mid = image.shape[0] // 2 if image.ndim == 3 else slice(None)
fig, ax = plt.subplots(1, 2, figsize=(8, 4))
ax[0].imshow(itk.array_view_from_image(image)[mid], cmap="gray"); ax[0].set_title("input")
ax[1].imshow(itk.array_view_from_image(result)[mid], cmap="gray"); ax[1].set_title("result")
for a in ax: a.axis("off")
fig.savefig(out / "result.png", dpi=150, bbox_inches="tight")
```

## The companion `.md` (same stem: `segment_lungs.py` → `segment_lungs.md`)
Start from `templates/script.md`. It has: **Date implemented**, **Implementation** (step by step), **Algorithms** (a table of filter, built-in or custom, key parameters, guide section), **Outputs**, and **Changelog**.

**Procedure (don't change the order):**
1. Write the script.
2. Run it: `pixi run Run <stem>`.
3. If it fails or writes nothing, set Outputs to `_Not run: <error>_`, then fix the script or report the failure. Don't invent results.
4. Fill in Outputs **from that run**: embed every PNG it saved (`![result](<stem>_outputs/result.png)`) and paste its stdout **exactly** in a fenced block. That copies the provenance block, and the `WARNING: results from uncommitted code` line if there is one. A provenance mismatch (exit 1) counts as a failure (step 3).
5. Fill in the date, Implementation and Algorithms.

**When the script changes:** re-run it, replace the Outputs with the new run's results, and add a dated Changelog line saying what changed.
