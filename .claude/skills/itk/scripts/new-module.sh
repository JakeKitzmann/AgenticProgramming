#!/usr/bin/env bash
# Scaffold an ITK module for a composite filter (R3.2), from ITKModuleTemplate.
#
#   new-module.sh <ModuleName> <FilterName>      e.g. new-module.sh LungSegmentation LungMaskImageFilter
#
# Run from the project root, through Pixi so cookiecutter comes from the project env:
#   pixi run bash $ITK_SKILL_DIR/scripts/new-module.sh <ModuleName> <FilterName>
#
# Result: modules/<ModuleName>/ in the ITKModuleTemplate layout, with:
#   - the template's example class, examples/, pyproject.toml, .github/ and CDash config removed
#   - the template's pixel-iterating sample filter replaced by a composite-filter skeleton
#   - README.md replaced by the algorithm-diagram template (reference/diagrams.md)
#   - the ExternalData DATA{} baseline replaced by a local test/Baseline/ comparison
set -euo pipefail

TEMPLATE_REPO="https://github.com/InsightSoftwareConsortium/ITKModuleTemplate.git"
TEMPLATE_SHA="c1e0bbd0de257c8dd531a5a96cd3f3541143084e"   # main @ 2026-10-02

if [ "$#" -ne 2 ]; then
  echo "usage: new-module.sh <ModuleName> <FilterName>" >&2
  exit 2
fi
MODULE="$1"
FILTER="$2"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="modules/$MODULE"

[ -f pixi.toml ] || { echo "Run from the project root (no pixi.toml here)." >&2; exit 1; }
[ ! -e "$DEST" ] || { echo "$DEST already exists." >&2; exit 1; }
command -v cookiecutter >/dev/null || { echo "cookiecutter not found: run through 'pixi run'." >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

cookiecutter --no-input --checkout "$TEMPLATE_SHA" --output-dir "$tmp" "$TEMPLATE_REPO" \
  project_name="ITK$MODULE" module_name="$MODULE" filter_name="$FILTER"
mkdir -p modules
mv "$tmp/ITK$MODULE" "$DEST"
cd "$DEST"

# 1. Remove the template's example class, examples, Python packaging and CI.
rm -f include/itkMinimalStandardRandomVariateGenerator.h \
      src/itkMinimalStandardRandomVariateGenerator.cxx \
      test/itkMinimalStandardRandomVariateGeneratorTest.cxx \
      wrapping/itkMinimalStandardRandomVariateGenerator.wrap \
      pyproject.toml CTestConfig.cmake
rm -rf src examples .github
# Header-only module now: drop the examples hook from the top-level CMakeLists.
sed -e '/itk_module_examples()/d' CMakeLists.txt > CMakeLists.txt.tmp && mv CMakeLists.txt.tmp CMakeLists.txt
# A header-only module has no library to share.
sed -e '/ENABLE_SHARED/d' itk-module.cmake > itk-module.cmake.tmp && mv itk-module.cmake.tmp itk-module.cmake

# 2. Composite-filter skeleton instead of the pixel-iterating sample filter.
for pair in "itkFilter.h:include/itk$FILTER.h" "itkFilter.hxx:include/itk$FILTER.hxx" "itkFilterTest.cxx:test/itk${FILTER}Test.cxx" "README.md:README.md"; do
  src="${pair%%:*}"; dst="${pair#*:}"
  sed -e "s|@FILTER@|$FILTER|g" -e "s|@MODULE@|$MODULE|g" "$SKILL_DIR/templates/module/$src" > "$dst"
done

# 3. Local baseline instead of ExternalData (tests must not need the network).
rm -f test/Baseline/*.sha512
mkdir -p test/Baseline test/Input
cat > test/CMakeLists.txt <<EOF
itk_module_test()

set(${MODULE}Tests
  itk${FILTER}Test.cxx
  )

CreateTestDriver(${MODULE} "\${${MODULE}-Test_LIBRARIES}" "\${${MODULE}Tests}")

# Input and baseline images live in the repo (small, synthetic or anonymised).
itk_add_test(NAME itk${FILTER}Test
  COMMAND ${MODULE}TestDriver
    --compare
      \${CMAKE_CURRENT_SOURCE_DIR}/Baseline/itk${FILTER}TestOutput.mha
      \${ITK_TEST_OUTPUT_DIR}/itk${FILTER}TestOutput.mha
  itk${FILTER}Test
    \${CMAKE_CURRENT_SOURCE_DIR}/Input/itk${FILTER}TestInput.mha
    \${ITK_TEST_OUTPUT_DIR}/itk${FILTER}TestOutput.mha
  )
EOF

cat <<EOF
Created $DEST for itk::$FILTER.
Next (see reference/composite-filter.md):
  - fill in include/itk$FILTER.h/.hxx with the existing ITK filters chosen in the design's Library search
  - add their modules to DEPENDS in itk-module.cmake
  - set pixel types and dimensions in wrapping/itk$FILTER.wrap (from the requirements)
  - add test/Input/itk${FILTER}TestInput.mha and a reviewed test/Baseline/itk${FILTER}TestOutput.mha
  - draw the filter's diagram in the spec's design.md and copy it into $DEST/README.md
  - add the module to ARCHITECTURE.md (diagram + Components + Changelog)
  - pixi run Build && pixi run Test
EOF
