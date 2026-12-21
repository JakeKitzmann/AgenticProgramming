# Library tiers: search order, approvals, eligible libraries

You are an **integrator**. You wire existing, validated implementations together and set their parameters. You never design novel algorithms, and you never re-implement standard ones (ICP, Otsu, region growing, demons, connected components, …) that a library already provides.

*Why this exists:* in an earlier project ICP was written by hand, although ITK has point-set registration (`itk::EuclideanDistancePointMetric` + an optimizer; guide §057 "Registration › Point Set Registration").

## Order (never skip ahead)
1. **Tier 1, ITK:** core classes and filters, plus ITK remote modules.
2. **Tier 2, eligible libraries** (list below). **Every use needs the user's manual approval** (question A).
3. **Tier 3, hand-coding:** last resort, **with specific approval** (question B).

## Tier-1 search procedure (do it; don't rely on memory)
For each step of the pipeline:
1. `bash $SKILL/scripts/guide-search.sh <terms>`: the Software Guide plus the ITK 6 migration guide. Read only the matching sections.
2. `pixi run python $SKILL/scripts/itk-search.py <terms>`: names in the project's real ITK (needs `pixi run SuperBuild`). Use `--doc <Name>` for a docstring.
3. If ITK isn't built yet, search the source instead: `grep -rl <Term> build/ITK-src/Modules/*/*/include` after the SuperBuild's download step, or the ITK Doxygen at https://docs.itk.org/projects/doxygen/en/latest/.
4. Check the remote modules: `ls build/ITK-src/Modules/Remote/*.remote.cmake`. Enabling one is a SuperBuild change (see `superbuild.md`).

Record every search in the design's **Library search** table, including near-misses:

| Step | Tier-1 search (command → hits) | Tier-1 verdict | Tier-2 considered | Chosen | Approval |
|---|---|---|---|---|---|
| Rigid point registration | `guide-search.sh EuclideanDistancePointMetric` → §057 | ✔ `EuclideanDistancePointMetric` + `LevenbergMarquardtOptimizer` | — | ITK | — |

## Tier 2: eligible libraries (eligible ≠ approved)
Check availability with `pixi search <name>` (conda-forge) before falling back to `pixi add --pypi`. **Never install an `[itk]` extra**: `monai[itk]` and `highdicom[itk]` pull PyPI ITK, which shadows the SuperBuild ITK (`pixi run Doctor` catches this).

| Area | Library | Use for | Install | Note |
|---|---|---|---|---|
| Registration | ANTs (ANTsPy) | SyN deformable registration, templates | `--pypi antspyx` | bundles its own ITK internally (fine) |
| Registration | greedy | fast affine/deformable registration | `--pypi picsl-greedy` | depends on SimpleITK |
| DL / segmentation | MONAI | pretrained models, transforms, inference | `--pypi monai` | **no `[itk]` extra** |
| DL / segmentation | nnU-Net | inference with pretrained models | `--pypi nnunetv2` | SimpleITK; training is out of scope |
| DL / segmentation | TotalSegmentator | 100+ structures in CT/MR | `--pypi TotalSegmentator` | SimpleITK |
| DL / segmentation | TorchIO | physical-space-aware transforms | `--pypi torchio` | overlaps MONAI; SimpleITK |
| Neuro | NiBabel | NIfTI / CIFTI / GIfTI / FreeSurfer surfaces | `nibabel` | |
| Neuro | DIPY | diffusion MRI | `dipy` | |
| Neuro | nilearn | statistics / ML on brain images | `nilearn` | |
| Geometry | VTK / PyVista | mesh processing | `vtk pyvista` | |
| Geometry | Open3D | point clouds | `--pypi open3d` | only after ITK point-set registration is ruled out |
| Measurement | PyRadiomics | IBSI radiomics features | `--pypi pyradiomics` | SimpleITK |
| DICOM | pydicom / highdicom | tags, DICOM SEG/SR | `pydicom`, `--pypi highdicom` | plain DICOM image I/O stays in ITK; **no `[itk]` extra** |

**Not eligible:**
- SynthSeg / SynthStrip: not installable through Pixi.
- FSL / FreeSurfer: no Pixi packages, and FSL's license is non-commercial.
- Direct SimpleITK in project code: use one binding, `itk`. Libraries that use SimpleITK internally are fine.
- Array-only libraries for image operations (scikit-image, OpenCV, `scipy.ndimage`): they drop spacing, origin and direction. They're allowed only for math on extracted values.

### A library that isn't on the list
It qualifies as tier 2 only if **all** of these hold, and you state how in question A:
- (a) actively maintained
- (b) widely used or peer-reviewed
- (c) installable through Pixi (conda-forge or PyPI)
- (d) keeps physical-space metadata, or converts cleanly to and from ITK images

If any fails, it counts as hand-coding (question B).

## Approval questions
Ask these **on their own** with AskUserQuestion, before the design gate. Never fold them into "Approve design".

**A. Tier-2 use, one question per use:**
> "Step '<step>': use `<library>.<function>`? ITK candidates checked: `<A>` (<why it falls short>), `<B>` (<why>). Dependencies: <SimpleITK / PyTorch / none>; installed via `pixi add <…>`."
> Options: **Approve this use** / **Reject — stay with ITK** / **Reject — find another option**

**B. Hand-coding, one question per piece:**
> "Hand-code '<exact piece>' (≈<size>, inside composite filter `<Name>`)? Checked: ITK `<…>`, remote modules `<…>`, tier-2 `<…>`. None fits because <reason>."
> Options: **Approve hand-coding this piece** / **Reject — redesign or drop the step**

Record each answer, with its date, in the Library search table's Approval column. Without a yes, don't use it.
