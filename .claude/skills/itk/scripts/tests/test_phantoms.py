"""The phantom helper's analytic truth is right, and it's grid-independent (R14.12).

Skipped when NumPy isn't installed; the itk wrapping test is skipped without itk.
"""
import importlib.util
import math
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

TEMPLATE = Path(__file__).resolve().parents[2] / "templates" / "tests" / "phantoms.py"


def load():
    spec = importlib.util.spec_from_file_location("phantoms", TEMPLATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipIf(np is None, "NumPy not installed")
class PhantomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ph = load()

    def g(self, spacing=0.5, n=64):
        return self.ph.grid((n, n, n), (spacing,) * 3, (0, 0, 0))

    def test_array_order_is_zyx(self):
        g = self.ph.grid((10, 20, 30), (1, 1, 1))
        mask, _ = self.ph.empty(g)
        self.assertEqual(mask.shape, (30, 20, 10))

    def test_physical_points_follow_itk_convention(self):
        R = self.ph.rotation_z(90)
        g = self.ph.grid((3, 3, 3), (2.0, 1.0, 1.0), (10, 0, 0), R)
        # index (1,0,0) → origin + R·(2,0,0) = (10, 2, 0)
        np.testing.assert_allclose(g["points"][:, 1], [10.0, 2.0, 0.0], atol=1e-12)

    def test_sphere_volume_converges(self):
        errs = []
        for sp in (1.0, 0.5, 0.25):
            n = int(round(32 / sp))
            g = self.ph.grid((n, n, n), (sp,) * 3)
            mask, truth = self.ph.sphere(g, (16, 16, 16), 8)
            errs.append(abs(self.ph.measured_volume(mask, g) - truth["volume_mm3"]) / truth["volume_mm3"])
        self.assertLess(errs[-1], 0.01)
        self.assertLess(errs[2], errs[0])

    def test_capsule_truth(self):
        g = self.g(0.25, 128)
        mask, truth = self.ph.capsule(g, (6, 16, 16), (26, 16, 16), 2)
        self.assertAlmostEqual(truth["centreline_mm"], 20.0)
        self.assertLess(abs(self.ph.measured_volume(mask, g) - truth["volume_mm3"]) / truth["volume_mm3"], 0.02)
        self.assertEqual((truth["endpoints"], truth["branch_points"]), (2, 0))

    def test_torus_truth(self):
        g = self.g(0.25, 128)
        mask, truth = self.ph.torus(g, (16, 16, 16), 8, 2)
        self.assertAlmostEqual(truth["volume_mm3"], 2 * math.pi ** 2 * 8 * 4)
        self.assertLess(abs(self.ph.measured_volume(mask, g) - truth["volume_mm3"]) / truth["volume_mm3"], 0.02)
        self.assertEqual(truth["cycles"], 1)

    def test_y_bifurcation(self):
        g = self.g()
        mask, truth = self.ph.y_bifurcation(g, (16, 16, 16), [(16, 28, 16), (6, 8, 16), (26, 8, 16)], 1.5)
        self.assertEqual((truth["branch_points"], truth["endpoints"]), (1, 3))
        self.assertGreater(mask.sum(), 0)
        with self.assertRaises(ValueError):
            self.ph.y_bifurcation(g, (16, 16, 16), [(1, 1, 1)], 1)

    def test_box_empty_full(self):
        g = self.g(1.0, 20)
        mask, truth = self.ph.box(g, (2, 2, 2), (10, 6, 4))
        self.assertEqual(truth["volume_mm3"], 64.0)
        self.assertEqual(self.ph.measured_volume(mask, g), 9 * 5 * 3)  # inclusive grid samples
        self.assertEqual(self.ph.empty(g)[0].sum(), 0)
        self.assertEqual(self.ph.full(g)[0].sum(), 20 ** 3)

    def test_variants_give_same_physical_volume(self):
        g = self.ph.grid((128, 128, 128), (0.25,) * 3)
        vols = {}
        for name, gv in self.ph.variants(g):
            mask, truth = self.ph.sphere(gv, (16, 16, 16), 6)
            vols[name] = self.ph.measured_volume(mask, gv)
        self.assertEqual(set(vols), {"isotropic", "anisotropic", "rotated", "translated"})
        for name, v in vols.items():
            self.assertLess(abs(v - truth["volume_mm3"]) / truth["volume_mm3"], 0.03, name)

    def test_to_image_sets_geometry(self):
        try:
            import itk
        except ImportError:
            self.skipTest("itk not installed")
        g = self.ph.grid((8, 9, 10), (0.5, 0.6, 0.7), (1, 2, 3), self.ph.rotation_z(30))
        img = self.ph.to_image(self.ph.full(g)[0], g)
        np.testing.assert_allclose(list(img.GetSpacing()), [0.5, 0.6, 0.7])
        np.testing.assert_allclose(list(img.GetOrigin()), [1, 2, 3])
        np.testing.assert_allclose(itk.array_from_matrix(img.GetDirection()), self.ph.rotation_z(30), atol=1e-12)
        # the itk array view matches the mask (z,y,x) with no transposition
        self.assertEqual(itk.array_view_from_image(img).shape, (10, 9, 8))


if __name__ == "__main__":
    unittest.main()
