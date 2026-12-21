# Writing a composite filter module

Every ITK pipeline, meaning a chain of existing ITK filters, is packaged as a **C++ composite filter** in an ITK module and built into the project's SuperBuild ITK. Python then calls it as `itk.<Name>`. Chaining ITK filters in Python is not allowed.

Guide sections, found with `guide-search.sh`: **§012 "How To Write A Filter"**, especially 8.6 "How To Write A Composite Filter"; **§013 "How To Create A Module"**, especially 9.5 "Wrapping" and Table 9.1; **§018 "Coding Style Guide"**. Check `guide/itk_6_migration_guide.md` for renamed macros and APIs; it wins over the 5.4 guide.

## 1. Scaffold
```bash
pixi run bash $ITK_SKILL_DIR/scripts/new-module.sh <ModuleName> <FilterName>
```
This writes `modules/<ModuleName>/` in the ITKModuleTemplate layout (`include/`, `test/`, `wrapping/`, `itk-module.cmake`, `CMakeLists.txt`), with the composite skeleton in `include/itk<FilterName>.h/.hxx`. There's no `pyproject.toml` and no wheel: the module builds directly into ITK.

## 2. Fill in the filter
- Tests come **before** this code: the design's Test plan V-ids, implemented as pytest tests on analytic phantoms and run red first (`testing.md`).
- Header: one `typename <Filter>::Pointer m_X;` per internal filter; Set/Get macros for each exposed parameter. **Every macro, member default and internal `Set*` call carries its register ID** (`// P2`), and fixed internal parameters are set explicitly even when they equal the ITK default (`parameters.md`).
- **A getter for every P-id the filter owns**, the Exposed and the Fixed internal ones, named `Get` + the register's Parameter cell (`Labeler.FullyConnected` → `GetLabelerFullyConnected`). A fixed getter returns the **internal filter's** value, so run provenance reads what will actually run (`provenance.md`):
  ```cpp
  itkGetConstMacro(Sigma, double);                                     // P2  exposed
  bool GetFullyConnected() const { return m_B->GetFullyConnected(); }  // P1  fixed internal
  ```
  spec-check reports `getter-missing` for any owned P-id without one.
- Constructor: `New()` each internal filter and connect them (`m_B->SetInput(m_A->GetOutput())`).
- `GenerateData()`:
  ```cpp
  m_A->SetInput(this->GetInput());
  m_A->SetSigma(m_Sigma);                 // P2  (exposed, forwarded)
  m_B->SetFullyConnected(true);           // P1  (fixed internal; D2)
  m_B->GraftOutput(this->GetOutput());    // the last filter writes into our output buffer
  m_B->Update();
  this->GraftOutput(m_B->GetOutput());    // copy the meta-data (spacing, origin, region) back
  ```
- `PrintSelf`: print every parameter.
- **No pixel loops and no `DynamicThreadedGenerateData`** unless a piece has hand-coding approval (`library-tiers.md`, question B). If it does, put that piece in its own small filter that implements `DynamicThreadedGenerateData`, and chain it inside the composite.

## 3. `itk-module.cmake` dependencies
Add the ITK module of every internal filter to `DEPENDS`. To find the module of a filter:
```bash
grep -rl "itk<Filter>.h" build/ITK-src/Modules/*/*/include | sed 's|/include/.*||' \
  | xargs -I{} grep -h "itk_module(" {}/itk-module.cmake
```
For example, `SmoothingRecursiveGaussianImageFilter` is in `ITKSmoothing` and `OtsuThresholdImageFilter` is in `ITKThresholding`.

## 4. Style checklist (Coding Style Guide §018)
- `ITK_DISALLOW_COPY_AND_MOVE`, the `Self`/`Superclass`/`Pointer`/`ConstPointer` aliases, `itkNewMacro`, and `itkOverrideGetNameOfClassMacro` (the ITK 6 name; confirm in the migration guide).
- Members are `m_CamelCase`; template parameters are `TInputImage`/`TOutputImage`.
- Doxygen `\class`, `\brief` and `\ingroup <ModuleName>`.
- Include guards `itk<Name>_h` / `itk<Name>_hxx`; the `.hxx` is included under `#ifndef ITK_MANUAL_INSTANTIATION`.
- Run clang-format with the module's `.clang-format`.

## 5. Wrapping (`wrapping/itk<Filter>.wrap`)
```cmake
itk_wrap_class("itk::<Filter>" POINTER)
  itk_wrap_image_filter("${WRAP_ITK_REAL}" 2)      # input and output from the same pixel-type list
itk_end_wrap_class()
```
- Choose the type lists from the requirements: `WRAP_ITK_REAL` (float, double), `WRAP_ITK_SCALAR` (integers + reals), `WRAP_ITK_INT`, `WRAP_ITK_USIGN_INT`. See guide §013 Table 9.1.
- Dimensions come from the SuperBuild's `ITK_WRAP_DIMS` (default `2;3`). Only types that the SuperBuild wraps (`ITK_WRAP_EXTRA_TYPES`) are available.
- For different input and output types, for example a float image in and a label image out, use `itk_wrap_template` with explicit type pairs. Search `guide-search.sh itk_wrap_template` for the pattern.
- `pixi run Build` fails on wrapping warnings. Fix them by wrapping the missing types; don't suppress them.

The snake_case function name is derived automatically: `LungMaskImageFilter` → `itk.lung_mask_image_filter(image, sigma=…)`.

## 6. Tests
- **C++ (CTest):** `test/itk<Filter>Test.cxx` reads `test/Input/…`, runs the filter and writes the output. The CTest entry compares that output with `test/Baseline/…`. To create the baseline, run the test once, review the output visually (in a script figure), then commit it as the baseline. Keep inputs small and synthetic or anonymised.
- **Python (pytest),** in `tests/test_<filter>.py`:
  ```python
  import itk, numpy as np
  def test_<filter>_matches_baseline():
      image = itk.imread("modules/<M>/test/Input/itk<F>TestInput.mha", itk.F)
      result = itk.<filter_snake>(image, <param>=<value>)
      baseline = itk.imread("modules/<M>/test/Baseline/itk<F>TestOutput.mha")
      np.testing.assert_allclose(itk.array_view_from_image(result), itk.array_view_from_image(baseline))
      assert result.GetSpacing() == image.GetSpacing()   # physical space preserved
  ```
- Run them with `pixi run Build && pixi run Test && pixi run TestPython`.
