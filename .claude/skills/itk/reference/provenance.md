# Run provenance

**Every result can be traced to a state the researcher approved.** Each script run reads back the parameters the filters actually hold, compares them with the approved register, and records the code, environment and inputs in `scripts/<stem>_outputs/provenance.json`. A mismatch stops the run before any figure is saved.

## In a script (two lines)
```python
import itk_provenance
run = itk_provenance.start(__file__, inputs=["data/ct.nrrd"])   # 1: before the run
image = itk.imread("data/ct.nrrd", itk.F)
f = itk.VesselMaskImageFilter.New(image, Sigma=0.5)              # P2
f.Update()
run.check(f)                                                     # 2: after Update(), before printing or plotting
```
- **Object form, not the functional form.** `itk.vessel_mask_image_filter(...)` returns only the image, so nothing is left to read back.
- `run.check(f1, f2, P7=seed)` checks several filters, plus script-level values that no filter holds. Each keyword is a P-id (source `script`).
- `itk_provenance.py` and `itk_speclib.py` are copied into the project's `scripts/` by `init-project.sh` and committed, so a run can be reproduced without the skill installed. **Never edit them.** `pixi run Doctor` warns if they differ from the skill's copies.

## What `start()` refuses (exit 2, nothing runs)
- The script isn't listed in exactly one design's `## Scripts` table.
- That design is `draft` or `STALE` (`spec-status.sh`): there is no approved register to compare against.
- The script isn't inside an ITK-skill project.

## What `check()` reads, per filter object
1. `cls = f.GetNameOfClass()`.
2. **Composite filter:** the row in the design's Composite filter table whose Class is `cls`. It owns the P-ids in its Exposed and Fixed internal columns.
3. **Stock ITK filter used directly:** the register rows whose Component is `cls`.
4. **Neither:** a mismatch (`unregistered component`). A filter nobody registered is an unspecified choice.
5. Each P-id is read with `Get` + the register's Parameter cell, non-alphanumerics removed: `Sigma` → `GetSigma`, `Labeler.FullyConnected` → `GetLabelerFullyConnected`. If there's no such getter, that's a mismatch (`no getter`).
6. P0, the `ProcessObject` group, is not read back (R11.4).

Composite filters therefore declare a getter for **every** P-id they own (`composite-filter.md`). A fixed internal parameter's getter returns the internal filter's value, not a copy:
```cpp
itkGetConstMacro(Sigma, double);                                            // P2  exposed
bool GetFullyConnected() const { return m_Labeler->GetFullyConnected(); }  // P1  fixed: reads the internal filter
```

## Comparison: no tolerance anywhere
| Register Value | Equal when the effective value… |
|---|---|
| `true` / `false` | is the same `bool`. `1` is not `true`. |
| a number | is equal as float64, **or** equal as float32 (a C++ `float` member holding the same decimal) |
| `[a, b, c]` | has the same length and is equal element by element |
| a scalar, against an array | has every element equal to it (ITK spreads `Radius=2` into `[2, 2, 2]`) |
| text (an enum name) | is the same string, or its `.name` is |
| basis `data-derived` | isn't compared: it is recorded as `derived`, with the computed value |

`(default)` and backticks in the register cell are ignored. On any mismatch, `check()` still writes `provenance.json` with `"status": "mismatch"`, prints each row to stderr, and exits 1. The `.md` Outputs then read `_Not run: …_` (R6.6). Fix the code or reopen the design. **Never** edit the register just to make it match the code: that's a design change (`parameters.md`).

## Dirty working tree
Uncommitted changes under `modules/`, `scripts/`, `tests/` or `specs/` don't stop the run. The run's own `*_outputs/` files don't count. The record gets `"dirty": true` and the list of files, and the **first** line printed is:
```
WARNING: results from uncommitted code: modules/Vessel/include/itkVesselMaskImageFilter.hxx
```
Because the `.md` Outputs copy stdout verbatim (R6.4), results from uncommitted code are visibly marked there. Before results go into a paper or a report, commit and re-run.

## Printed block (copied into the `.md` Outputs)
```
provenance: specs/vessels design 3f2a9c1e0b7d (approved 2026-12-21) · commit 9b1c2d3e4f5a (clean) · ITK 6.0.0 (pin v6.0.0 1234abcd5678)
inputs: data/ct.nrrd 7d4e2a1b9c0f
parameters: 3 match, 1 derived, 0 mismatch → scripts/segment_vessels_outputs/provenance.json
```

## `provenance.json` (schema `itk-skill-provenance/1`)
| Key | Content |
|---|---|
| `status` | `ok` or `mismatch` |
| `script`, `time_utc`, `python`, `platform` | what ran, and when and where |
| `git` | `commit`, `dirty`, `dirty_files` (and `reason` when there's no git or no commit) |
| `itk` | `pin_tag`, `pin_sha` (from `pixi.toml`) and `runtime_version` (`itk.Version.GetITKVersion()`) |
| `environment` | SHA-256 of `requirements.txt` and `pixi.lock` |
| `spec` | `slug`, `design_sha256`, `approved` (date) and `approver` (git user name) of the approval record the register came from |
| `inputs[]` | `path`, `sha256`, and `image` (`size`, `spacing`, `origin`, `direction`, `component`, `pixel`), read from the header only. `null` for non-images. |
| `parameters[]` | `id`, `component`, `parameter`, `register`, `effective`, `source` (`Class.GetX` or `script`), `result` (`match` / `mismatch` / `derived`), `reason` |
| `mismatches[]` | the `parameters` rows whose result is `mismatch` |

## Static checks (spec-check)
| Rule | Catches |
|---|---|
| `provenance-missing` | a script in a design's Scripts table that doesn't call `itk_provenance.start(...)` and `run.check(...)` |
| `getter-missing` | a P-id owned by a composite filter with no `Get<Name>` in its module's headers |
| `p-value` | a line citing `P<n>` whose literal differs from the register value, including tier-2 keyword arguments and script constants, which can't be read back at run time. Lines without a literal (`SetSigma(m_Sigma)`) are skipped; the initialiser that holds the literal is checked instead. |

## Protection
The gate guard blocks Claude from writing any `scripts/*_outputs/provenance.json`, whether through file tools or Bash writes (rule h, `approvals.md`). Only the helper writes it, when a script runs.

## Limits
- Read-back sees what the filter object holds. A composite filter could hold the right value and still not pass it on inside `GenerateData()`. The fixed-getter rule narrows this gap, and the V-id tests against phantoms (`testing.md`) close it.
- A value computed in Python and used without a P-id comment is caught by spec-check's `p-id-py` rule, not by provenance.
- As with `approvals.json`, rule (h) makes tampering visible and deliberate, not impossible.
- `itk.Version.GetITKVersion()`, the `ImageIO` header read and the enum spelling were checked on ITK 5.4.5. They are confirmed on the 6.0 SuperBuild in #16.
