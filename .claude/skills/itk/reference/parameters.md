# Parameter register

**No number or choice that can change a result is made silently.** Every parameter of every filter in the pipeline (ITK, approved tier-2, approved hand-coded), **defaults included**, has a row in the design's Parameter register, and was decided by the user.

## Columns (fixed order, one parameter per row)
`| ID | Component | Parameter | Value | Units | Basis | Justification / source | Decided by |`

- **ID:** `P0`, `P1`, … Never reuse an ID. If a parameter is removed, strike the row (`~~P4~~ removed <date>: <why>`).
- **Value:** the literal value as code would use it. For a default left untouched, write `<value> (default)`.
- **Units:**
  - `mm`, `mm²`, `mm³`, `HU`, `voxels`, `iterations`, `bins`, or `—` for unitless or boolean
  - prefer **physical units**; if a filter only takes voxels, register the mm value and a `data-derived` conversion
- **Decided by:**
  - `TBD-USER` must be asked before the gate
  - `proposed` is Claude's suggestion, listed at the gate
  - `user <date>` means the user chose it individually
  - `user (design <date>)` means it was proposed and then accepted by design approval

## Basis: exactly one per row
| Basis | Justification must contain |
|---|---|
| `definition` | the D-id it implements (D2 → `FullyConnected = true`) |
| `literature` | a `[bibkey]` from `references.bib` **plus page or section**, and what the source says that fixes this value |
| `data-derived` | the formula over input properties, e.g. `round(1.0 mm / min(spacing))`. The provenance record (#12) logs the computed value. |
| `itk-default-accepted` | why the default suits *this* data. "It's the default" is not a reason. |
| `user-decision` | the user's reason, in their words |
| `sensitivity-tested` | a link to the sweep result (#15) and the range over which the output was stable |

**Never invent a citation.** If no source has been read, the basis isn't `literature`. Use `TBD-USER` and ask.

## Enumerate from source, not from memory
Until `itk-params` (#8) automates it, do this for **every** filter, and record what you read in the design's "Enumeration commands" line:
```bash
SRC=build/ITK-src     # or a checkout of ITK at $ITK_GIT_SHA (see superbuild.md)
H=$(git -C $SRC ls-files '*/itkConnectedComponentImageFilter.h')
grep -nE 'itk(Set|Get|Boolean)[A-Za-z]*Macro|^\s*(virtual\s+)?void\s+Set[A-Z]' $SRC/$H
grep -nE 'using Superclass\s*=' $SRC/$H    # then repeat on the superclass, up to ImageToImageFilter
```
- Defaults are in the constructor or member initialisers (`.h`/`.hxx`). Read them; don't assume them.
- For tier-2 calls, list **every** keyword argument of the function signature from the installed package's source or docs, not just the ones you plan to pass.

## The `ProcessObject` group (P0)
Settings inherited from `itk::ProcessObject` (`NumberOfWorkUnits`, `ReleaseDataFlag`, `AbortGenerateData`, …) go into **one** row with a shared justification. **Exceptions get their own rows:** anything stochastic or order-dependent, such as metric sampling percentage and strategy, random seeds, and multi-threaded stochastic optimisers. Fix the seeds, and register them.

## In code (R11.7)
**C++.** Every member default and every `Set*` call carries its ID:
```cpp
itkSetMacro(Sigma, double);           // P2
double m_Sigma{ 0.5 };                // P2
m_Labeler->SetFullyConnected(true);   // P1
```

**Python.** The approved value is passed **explicitly** even when it equals the C++ default, so the run describes itself:
```python
mask = itk.vessel_mask_image_filter(ct, sigma=0.5)  # P2
plt.imshow(view, cmap="gray")                        # display
```

Display-only settings are exempt and are marked `# display`.

## Changes
**A new number is a design change.** If a register value has to change after the design is approved:
1. Stop.
2. Set `design.md` back to draft and add a changelog line with the old value, the new value and the reason.
3. Run the design gate again.
4. Only then change the code.
