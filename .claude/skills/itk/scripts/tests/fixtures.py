"""Builds a clean, minimal ITK-skill project in a temp dir. Tests then seed one defect each."""
import importlib.util
import shutil
import sys
import tempfile
import textwrap
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


REQUIREMENTS = """\
---
spec: demo
phase: requirements
status: draft
approved:
---

# Requirements — Demo

## Definitions
| ID | Term | Operational definition | Why | Status |
|---|---|---|---|---|
| D1 | Foreground | voxels with label 1 | input convention | user |
| D2 | Connected | 26-neighbourhood | thin vessels | (proposed) |

## User stories & acceptance criteria
### Story 1 — Count
- **R1.1** WHEN a mask is given THE SYSTEM SHALL count connected (D2) foreground (D1) components.
- **R1.2** IF the mask is empty THEN THE SYSTEM SHALL report 0.

## Changelog
- 2026-01-01 Initial draft.
"""

DESIGN = """\
---
spec: demo
phase: design
status: draft
approved:
---

# Design — Demo

## Composite filter(s)
| Class | Module | Internal ITK filters (in order) | Exposed parameters (P-ids) | Fixed internal parameters (P-ids) | DEPENDS |
|---|---|---|---|---|---|
| `itk::DemoImageFilter` | `modules/Demo` | `SmoothingRecursiveGaussianImageFilter` → `ConnectedComponentImageFilter` | P2 (Sigma) | P1 (FullyConnected) | `ITKSmoothing` |

## Parameter register
| ID | Component | Parameter | Value | Units | Basis | Justification / source | Decided by |
|---|---|---|---|---|---|---|---|
| P0 | all ITK filters | ProcessObject settings | defaults | — | itk-default-accepted | deterministic filters | proposed |
| P1 | ConnectedComponentImageFilter | FullyConnected | true | — | definition | D2 | proposed |
| P2 | SmoothingRecursiveGaussianImageFilter | Sigma | 0.5 | mm | literature | [doe2020] §3.2 says so | user 2026-01-01 |

## Scripts
| Script | Runs | Figure | Printed values |
|---|---|---|---|
| `scripts/demo.py` | `itk.DemoImageFilter` | `demo_outputs/result.png`: the mask | count |

## Test plan
| ID | Covers | Input | Expected | Tolerance | Tolerance basis | Justification |
|---|---|---|---|---|---|---|
| V1 | R1.1, D2 | two separated spheres | analytic: 2 components | exact | analytic-bound | counts are integers |
| V2 | R1.2 | empty phantom | analytic: 0 | exact | analytic-bound | empty by construction |

## Traceability
| Requirement | Satisfied by | Verified by |
|---|---|---|
| R1.1–R1.2 | itk::DemoImageFilter | tests/test_demo.py |

## Changelog
- 2026-01-01 Initial draft.
"""

TASKS = """\
---
spec: demo
phase: implementation
status: draft
approved:
---

# Tasks — Demo
- [x] **T1** filter — covers R1.1

## Deviations
None (review 1)
"""

HXX = """\
template <typename TIn, typename TOut>
void DemoImageFilter<TIn, TOut>::GenerateData()
{
  // m_A->SetSigma(m_Sigma);   commented-out lines are ignored
  m_Smooth->SetInput(this->GetInput());
  m_Smooth->SetSigma(m_Sigma);                // P2
  m_Labeler->SetFullyConnected(true);         // P1
  m_Labeler->GraftOutput(this->GetOutput());
}
"""

H = """\
  itkSetMacro(Sigma, double);   // P2
  itkGetConstMacro(Sigma, double);   // P2
  bool GetFullyConnected() const { return m_Labeler->GetFullyConnected(); }   // P1
  double m_Sigma{ 0.5 };        // P2
  typename SmoothType::Pointer m_Smooth{};
"""

SCRIPT = """\
import itk
import itk_provenance
import matplotlib.pyplot as plt

run = itk_provenance.start(__file__, inputs=["data/mask.nrrd"])
image = itk.imread("data/mask.nrrd")
f = itk.DemoImageFilter.New(image, Sigma=0.5)  # P2
f.Update()
run.check(f)
out = f.GetOutput()
fig, ax = plt.subplots(1, 2, figsize=(8, 4))
ax[0].imshow(itk.array_view_from_image(out)[10], cmap="gray")
print(round(1.23456, 2))
"""

TEST = """\
import itk


# V1
def test_counts():
    assert itk.demo_image_filter(None, sigma=0.5) is not None  # P2


def test_empty():
    \"\"\"V2\"\"\"
    assert True
"""

CXX_TEST = "// Covers V1\nint main() { return 0; }\n"


class Project:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="itkskill-")).resolve()
        r = self.root
        (r / "pixi.toml").write_text('[activation.env]\nITK_SKILL_DIR = "/x"\n')
        self.spec = r / "specs" / "demo"
        self.spec.mkdir(parents=True)
        (self.spec / "requirements.md").write_text(REQUIREMENTS)
        (self.spec / "design.md").write_text(DESIGN)
        (self.spec / "tasks.md").write_text(TASKS)
        (r / "references.bib").write_text("@article{doe2020,\n  title = {X}, year = {2020}\n}\n")
        m = r / "modules" / "Demo"
        (m / "include").mkdir(parents=True)
        (m / "test").mkdir()
        (m / "itk-module.cmake").write_text("itk_module(Demo)\n")
        (m / "include" / "itkDemoImageFilter.hxx").write_text(HXX)
        (m / "include" / "itkDemoImageFilter.h").write_text(H)
        (m / "test" / "itkDemoImageFilterTest.cxx").write_text(CXX_TEST)
        (r / "scripts").mkdir()
        (r / "scripts" / "demo.py").write_text(SCRIPT)
        (r / "tests").mkdir()
        (r / "tests" / "test_demo.py").write_text(TEST)
        self.review()

    def review(self, report="## Findings\nNo findings.\n\n## Checked\n- R1.1: ok\n"):
        """Record a conformance review of the current state (as review.py record does)."""
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            assert load("review").record("demo", self.root, report) == 0

    def path(self, rel: str) -> Path:
        return self.root / rel

    def write(self, rel: str, text: str):
        p = self.path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text))

    def replace(self, rel: str, old: str, new: str):
        p = self.path(rel)
        s = p.read_text()
        assert old in s, (rel, old)
        p.write_text(s.replace(old, new, 1))

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)
