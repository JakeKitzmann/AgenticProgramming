"""Run provenance (R15.1–R15.8, R15.12): the helper run as a real script against a fixture project.
Filters are stand-ins (no ITK build); one case uses real ITK where `itk` imports."""
import contextlib
import io
import json
import os
import struct
import subprocess
import sys
import textwrap
import unittest

from fixtures import SCRIPTS, Project, load

ap = load("approve")
import speclib as L  # noqa: E402

STANDIN = '''\
import sys
import itk_provenance


class DemoImageFilter:
    def __init__(self, sigma, fc, radius=2):
        self.s, self.fc, self.r = sigma, fc, radius

    def GetNameOfClass(self):
        return "DemoImageFilter"

    def GetSigma(self):
        return self.s

    def GetFullyConnected(self):
        return self.fc

    def GetLabelerRadius(self):
        return self.r


run = itk_provenance.start(__file__, inputs=["data/mask.nrrd"])
{body}
print("done")
'''

EXTRA_ROWS = (
    "| P3 | ConnectedComponentImageFilter | Labeler.Radius | round(1.0 mm / min(spacing)) | voxels | data-derived | "
    "1 mm in voxels | user 2026-01-01 |\n"
    "| P4 | MedianImageFilter | Radius | 2 | voxels | user-decision | test value | user 2026-01-01 |\n"
)


def have_itk() -> bool:
    try:
        import itk  # noqa: F401
        return True
    except Exception:
        return False


class ProvenanceRunTests(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        p = self.p
        p.replace("specs/demo/design.md", "| P2 (Sigma) | P1 (FullyConnected) |", "| P2 (Sigma) | P1 (FullyConnected), P3 |")
        p.replace("specs/demo/design.md", "| P2 | SmoothingRecursiveGaussianImageFilter", EXTRA_ROWS + "| P2 | SmoothingRecursiveGaussianImageFilter")
        p.replace("modules/Demo/include/itkDemoImageFilter.h", "  double m_Sigma",
                  "  unsigned int GetLabelerRadius() const { return m_Labeler->GetRadius(); }   // P3\n  double m_Sigma")
        p.write("data/mask.nrrd", "not really an image\n")
        self.script("run.check(DemoImageFilter(0.5, True))")

    def tearDown(self):
        self.p.cleanup()

    # ---- helpers ----
    def approve(self, *phases):
        with contextlib.redirect_stdout(io.StringIO()):
            for ph in phases:
                self.assertEqual(ap.main(["demo", ph, "--root", str(self.p.root)]), 0, f"approve {ph}")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.p.root), *args], check=True, capture_output=True)

    def commit(self):
        self.git("init", "-q")
        self.git("-c", "user.name=Test", "-c", "user.email=t@example.invalid", "add", "-A")
        self.git("-c", "user.name=Test", "-c", "user.email=t@example.invalid", "commit", "-qm", "fixture")

    def script(self, body, name="demo"):
        self.p.write(f"scripts/{name}.py", STANDIN.replace("{body}", textwrap.dedent(body)))

    def run_script(self, name="demo"):
        env = dict(os.environ, PYTHONPATH=str(SCRIPTS))
        return subprocess.run([sys.executable, f"scripts/{name}.py"], cwd=self.p.root, env=env,
                              capture_output=True, text=True, timeout=120)

    def record(self, name="demo"):
        return json.loads(self.p.path(f"scripts/{name}_outputs/provenance.json").read_text())

    def ready(self):
        self.approve("requirements", "design")
        self.commit()

    # ---- R15.1, R15.6, R15.8: a matching run ----
    def test_match_writes_record_and_block(self):
        self.ready()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        rec = self.record()
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(rec["schema"], "itk-skill-provenance/1")
        res = {e["id"]: e["result"] for e in rec["parameters"]}
        self.assertEqual(res, {"P2": "match", "P1": "match", "P3": "derived"})
        self.assertFalse(rec["git"]["dirty"], rec["git"])
        self.assertEqual(len(rec["git"]["commit"]), 40)
        approval = L.latest(L.load_approvals(self.p.spec), "design")
        self.assertEqual(rec["spec"]["design_sha256"], approval["sha256"])
        self.assertEqual(rec["spec"]["slug"], "demo")
        self.assertEqual(rec["inputs"][0]["sha256"], L.sha256(self.p.path("data/mask.nrrd")))
        self.assertIn("parameters: 2 match, 1 derived, 0 mismatch", r.stdout)
        self.assertTrue(r.stdout.startswith("provenance: specs/demo design "), r.stdout)
        self.assertIn("done", r.stdout)

    def test_derived_records_effective_value(self):
        self.script("run.check(DemoImageFilter(0.5, True, radius=3))")
        self.ready()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        p3 = next(e for e in self.record()["parameters"] if e["id"] == "P3")
        self.assertEqual((p3["result"], p3["effective"], p3["source"]), ("derived", 3, "DemoImageFilter.GetLabelerRadius"))

    # ---- R15.4: mismatches ----
    def test_value_mismatch_exits_1(self):
        self.script("run.check(DemoImageFilter(0.7, True))")
        self.ready()
        r = self.run_script()
        self.assertEqual(r.returncode, 1)
        rec = self.record()
        self.assertEqual(rec["status"], "mismatch")
        self.assertEqual([(m["id"], m["register"], m["effective"]) for m in rec["mismatches"]], [("P2", "0.5", 0.7)])
        self.assertIn("MISMATCH P2", r.stderr)
        self.assertNotIn("done", r.stdout)

    def test_bool_mismatch(self):
        self.script("run.check(DemoImageFilter(0.5, False))")
        self.ready()
        self.assertEqual(self.run_script().returncode, 1)
        self.assertEqual([m["id"] for m in self.record()["mismatches"]], ["P1"])

    def test_missing_getter_is_a_mismatch(self):
        self.script("""\
            del DemoImageFilter.GetFullyConnected
            run.check(DemoImageFilter(0.5, True))""")
        self.ready()
        self.assertEqual(self.run_script().returncode, 1)
        m = self.record()["mismatches"]
        self.assertEqual([(x["id"], x["reason"]) for x in m], [("P1", "no getter GetFullyConnected")])

    def test_unregistered_filter_is_a_mismatch(self):
        self.script("""\
            class Other:
                def GetNameOfClass(self):
                    return "OtherImageFilter"
            run.check(Other())""")
        self.ready()
        self.assertEqual(self.run_script().returncode, 1)
        self.assertIn("unregistered component", self.record()["mismatches"][0]["reason"])

    def test_script_values_by_p_id(self):
        self.script("run.check(DemoImageFilter(0.5, True), P2=0.5, P9=1)")
        self.ready()
        self.assertEqual(self.run_script().returncode, 1)
        rec = self.record()
        script_rows = [e for e in rec["parameters"] if e["source"] == "script"]
        self.assertEqual([(e["id"], e["result"]) for e in script_rows], [("P2", "match"), ("P9", "mismatch")])
        self.assertEqual(rec["mismatches"][0]["reason"], "P-id not in the register")

    # ---- R15.5: refusal ----
    def test_refuses_without_approved_design(self):
        self.approve("requirements")
        self.commit()
        r = self.run_script()
        self.assertEqual(r.returncode, 2)
        self.assertIn("design.md is draft", r.stderr)
        self.assertFalse(self.p.path("scripts/demo_outputs/provenance.json").exists())

    def test_refuses_stale_design(self):
        self.ready()
        self.p.replace("specs/demo/design.md", "| 0.5 | mm |", "| 0.7 | mm |")
        r = self.run_script()
        self.assertEqual(r.returncode, 2)
        self.assertIn("STALE", r.stderr)

    def test_refuses_unlisted_script(self):
        self.script("run.check(DemoImageFilter(0.5, True))", name="other")
        self.ready()
        r = self.run_script("other")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not listed in any design", r.stderr)

    # ---- R15.7: dirty tree ----
    def test_dirty_tree_is_marked_and_warned_first(self):
        self.ready()
        self.p.write("modules/Demo/include/extra.h", "// new\n")
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("WARNING: results from uncommitted code: modules/Demo/include/extra.h"), r.stdout)
        g = self.record()["git"]
        self.assertTrue(g["dirty"])
        self.assertEqual(g["dirty_files"], ["modules/Demo/include/extra.h"])
        self.assertIn("(DIRTY)", r.stdout)

    def test_own_outputs_do_not_make_the_tree_dirty(self):
        self.ready()
        self.assertEqual(self.run_script().returncode, 0)
        r = self.run_script()  # outputs from the first run are now untracked
        self.assertFalse(self.record()["git"]["dirty"], self.record()["git"])
        self.assertNotIn("WARNING", r.stdout)

    def test_no_git_is_dirty(self):
        self.approve("requirements", "design")
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        g = self.record()["git"]
        self.assertEqual((g["commit"], g["dirty"]), (None, True))
        self.assertTrue(r.stdout.startswith("WARNING: results from uncommitted code: not a git repository"), r.stdout)

    # ---- real ITK (5.4.5 locally; ITK 6.0 in #16) ----
    @unittest.skipUnless(have_itk(), "itk not importable")
    def test_real_itk_read_back_and_header(self):
        self.script("""\
            import itk, numpy as np
            img = itk.image_from_array(np.zeros((4, 5, 6), np.float32))
            img.SetSpacing([0.5, 0.7, 2.0])
            itk.imwrite(img, "data/mask.nrrd")
            run = itk_provenance.start(__file__, inputs=["data/mask.nrrd"])
            m = itk.MedianImageFilter.New(img, Radius=2)
            m.Update()
            run.check(m)""")
        self.ready()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        rec = self.record()
        self.assertEqual([(e["id"], e["effective"], e["result"]) for e in rec["parameters"]], [("P4", [2, 2, 2], "match")])
        img = rec["inputs"][-1]["image"]
        self.assertEqual(img["size"], [6, 5, 4])
        self.assertEqual(img["spacing"], [0.5, 0.7, 2.0])
        self.assertEqual(img["component"], "float")
        self.assertIsNotNone(rec["itk"]["runtime_version"])


class ValueComparisonTests(unittest.TestCase):
    """R15.3: no tolerance anywhere."""

    def eq(self, cell, effective):
        return L.values_equal(L.parse_value(cell), effective)

    def test_parse(self):
        self.assertEqual(L.parse_value("`0.5` (default)"), 0.5)
        self.assertIs(L.parse_value("True"), True)
        self.assertEqual(L.parse_value("2"), 2)
        self.assertEqual(L.parse_value("[1, 2.5, 3]"), [1, 2.5, 3])
        self.assertEqual(L.parse_value("ZeroFluxNeumann"), "ZeroFluxNeumann")

    def test_float64_and_float32(self):
        self.assertTrue(self.eq("0.1", 0.1))
        f32 = struct.unpack("f", struct.pack("f", 0.1))[0]  # a `float` member holding 0.1
        self.assertNotEqual(f32, 0.1)
        self.assertTrue(self.eq("0.1", f32))
        self.assertFalse(self.eq("0.1", 0.1000001))
        self.assertTrue(self.eq("2", 2.0))

    def test_bool_is_strict(self):
        self.assertTrue(self.eq("true", True))
        self.assertFalse(self.eq("true", 1))
        self.assertFalse(self.eq("1", True))

    def test_vectors_and_broadcast(self):
        self.assertTrue(self.eq("[1, 1, 2]", [1, 1, 2]))
        self.assertFalse(self.eq("[1, 1, 2]", [1, 1]))
        self.assertTrue(self.eq("2", (2, 2, 2)))
        self.assertFalse(self.eq("2", [2, 2, 3]))

    def test_enum_and_string(self):
        class E:
            name = "ZeroFluxNeumann"
        self.assertTrue(self.eq("ZeroFluxNeumann", E()))
        self.assertFalse(self.eq("Periodic", E()))

    def test_getter_name(self):
        self.assertEqual(L.getter_name("Sigma"), "GetSigma")
        self.assertEqual(L.getter_name("`Labeler.FullyConnected`"), "GetLabelerFullyConnected")


if __name__ == "__main__":
    unittest.main()
