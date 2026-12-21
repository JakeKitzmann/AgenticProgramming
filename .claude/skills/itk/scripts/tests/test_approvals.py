"""approve.py + hash-based validity (R13.1, R13.2, R13.8)."""
import contextlib
import io
import json
import unittest

from fixtures import Project, load

ap = load("approve")
L = load("speclib")


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.p = Project()

    def tearDown(self):
        self.p.cleanup()

    def approve(self, phase):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = ap.main(["demo", phase, "--root", str(self.p.root)], today="2026-02-02")
        return code, out.getvalue()

    def state(self, phase):
        return L.phase_state(self.p.spec, phase)

    def test_approve_requirements(self):
        code, out = self.approve("requirements")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.state("requirements"), "approved")
        text = self.p.path("specs/demo/requirements.md").read_text()
        self.assertIn("status: approved", text)
        self.assertIn("approved: 2026-02-02", text)
        self.assertNotIn("(proposed)", text)
        self.assertIn("accepts these 1 proposal", out)
        rec = json.loads(self.p.path("specs/demo/approvals.json").read_text())["approvals"][0]
        self.assertEqual(rec["phase"], "requirements")
        self.assertIsNone(rec["based_on"])
        self.assertNotIn("@", rec["approver"])  # never an email

    def test_design_requires_requirements(self):
        code, out = self.approve("design")
        self.assertEqual(code, 1)
        self.assertIn("approve it first", out)

    def test_register_proposed_converted(self):
        self.approve("requirements")
        code, out = self.approve("design")
        self.assertEqual(code, 0, out)
        text = self.p.path("specs/demo/design.md").read_text()
        self.assertIn("| user (design 2026-02-02) |", text)
        self.assertNotRegex(text, r"\|\s*proposed\s*\|\s*$")

    def test_edit_makes_stale(self):
        self.approve("requirements")
        self.p.replace("specs/demo/requirements.md", "report 0", "report zero")
        self.assertEqual(self.state("requirements"), "STALE")

    def test_chain_invalidation(self):
        self.approve("requirements")
        self.approve("design")
        self.assertEqual(self.state("design"), "approved")
        # change and re-approve requirements: design was based on the old hash, so it goes stale
        self.p.replace("specs/demo/requirements.md", "report 0", "report zero")
        self.assertEqual(self.state("design"), "STALE")
        code, out = self.approve("requirements")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.state("requirements"), "approved")
        self.assertEqual(self.state("design"), "STALE")
        self.assertIn("Now STALE", out)

    def test_refuses_on_spec_check_error(self):
        self.p.replace("specs/demo/requirements.md", "| user |", "| TBD-USER |")
        code, out = self.approve("requirements")
        self.assertEqual(code, 1)
        self.assertIn("refused", out)
        self.assertEqual(self.state("requirements"), "draft")
        self.assertFalse(self.p.path("specs/demo/approvals.json").exists())

    def test_reapprove_unchanged_is_noop(self):
        self.approve("requirements")
        code, out = self.approve("requirements")
        self.assertEqual(code, 0)
        self.assertIn("nothing to do", out)
        recs = json.loads(self.p.path("specs/demo/approvals.json").read_text())["approvals"]
        self.assertEqual(len(recs), 1)

    def test_implementation_open(self):
        self.assertIsNone(L.implementation_open(self.p.root))
        self.approve("requirements")
        self.approve("design")
        self.assertEqual(L.implementation_open(self.p.root), "demo")
        code, out = self.approve("implementation")
        self.assertEqual(code, 1, "refused: the review predates the approvals' marker conversion (review-stale-spec)")
        self.assertIn("review-stale-spec", out)
        self.p.review()
        code, out = self.approve("implementation")
        self.assertEqual(code, 0, out)
        self.assertIsNone(L.implementation_open(self.p.root))


if __name__ == "__main__":
    unittest.main()
