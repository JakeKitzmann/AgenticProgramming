"""Conformance review (R16.1–R16.9): bundle contents, verbatim record, fingerprint, spec-check rules, guard rule (i)."""
import contextlib
import io
import subprocess
import unittest

from fixtures import Project, load

rv = load("review")
sc = load("spec-check")
ap = load("approve")
import speclib as L  # noqa: E402

FINDING = """## Findings
| ID | Category | Location | Spec (quoted) | Code does |
|---|---|---|---|---|
| F1 | deviation | modules/Demo/include/itkDemoImageFilter.hxx:7 | P1 "FullyConnected = true" | sets false |

## Checked
- P1: see F1
"""


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return fn(*a, **k)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.p = Project()

    def tearDown(self):
        self.p.cleanup()

    def rules(self, phase=None, level="ERROR"):
        return [i[2] for i in sc.run("demo", self.p.root, phase).items if i[0] == level]

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.p.root), "-c", "user.name=T", "-c", "user.email=t@example.invalid", *args],
                       check=True, capture_output=True)

    def approve_design(self):
        for ph in ("requirements", "design"):
            self.assertEqual(quiet(ap.main, ["demo", ph, "--root", str(self.p.root)]), 0)

    # ---- bundle (R16.1) ----
    def test_bundle_refuses_unapproved_design(self):
        self.assertEqual(quiet(rv.bundle, "demo", self.p.root), 1)

    def test_bundle_contents(self):
        self.git("init", "-q")
        self.git("add", "specs", "pixi.toml", "references.bib")
        self.git("commit", "-qm", "spec")
        self.approve_design()
        self.assertEqual(quiet(rv.bundle, "demo", self.p.root), 0)
        b = self.p.path("build/review/demo-bundle.md").read_text()
        self.assertTrue(b.startswith("# Instructions for the conformance reviewer"))
        self.assertIn("# Approved requirements.md", b)
        self.assertIn(self.p.path("specs/demo/design.md").read_text(), b)
        self.assertIn("spec-check:", b)
        self.assertIn("#### modules/Demo/include/itkDemoImageFilter.hxx", b)  # untracked → full text
        self.assertIn("m_Labeler->SetFullyConnected(true);", b)
        self.assertNotIn("# Tasks — Demo", b)
        self.assertNotIn("approvals", b.split("# Code", 1)[1])

    def test_bundle_diff_since_design_approval(self):
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "all")
        self.approve_design()  # git_head = that commit
        self.p.replace("scripts/demo.py", "print(round(1.23456, 2))", "print(round(1.23456, 3))")
        quiet(rv.bundle, "demo", self.p.root)
        code = self.p.path("build/review/demo-bundle.md").read_text().split("# Code", 1)[1]
        self.assertIn("```diff", code)
        self.assertIn("+print(round(1.23456, 3))", code)
        self.assertNotIn("#### modules/", code)  # committed, unchanged → not repeated in full

    # ---- record (R16.2, R16.3) ----
    def test_record_header_and_verbatim_body(self):
        self.assertEqual(quiet(rv.record, "demo", self.p.root, FINDING, today="2026-02-02"), 0)
        text = self.p.path("specs/demo/review.md").read_text()
        h = L.frontmatter(text)
        self.assertEqual(h["review"], "2")  # the fixture recorded review 1
        self.assertEqual(h["date"], "2026-02-02")
        self.assertEqual(h["code_fingerprint"], L.code_fingerprint(self.p.root))
        self.assertEqual(h["design_sha256"], L.sha256(self.p.spec / "design.md"))
        self.assertTrue(text.endswith(FINDING))
        self.assertEqual(L.review_findings(text), [("F1", "deviation")])

    def test_record_refuses_malformed(self):
        for bad in ("Looks good to me!", "## Findings\n\n## Checked\n", FINDING.replace("| deviation |", "| style |")):
            before = self.p.path("specs/demo/review.md").read_text()
            self.assertEqual(quiet(rv.record, "demo", self.p.root, bad), 1, bad)
            self.assertEqual(self.p.path("specs/demo/review.md").read_text(), before)

    def test_fingerprint_ignores_outputs_and_tracks_code(self):
        fp = L.code_fingerprint(self.p.root)
        self.p.write("scripts/demo_outputs/result.png", "png")
        self.p.write("tests/__pycache__/x.pyc", "bytecode")
        self.assertEqual(L.code_fingerprint(self.p.root), fp)
        self.p.replace("modules/Demo/include/itkDemoImageFilter.hxx", "// P2", "// P2 ")
        self.assertNotEqual(L.code_fingerprint(self.p.root), fp)

    # ---- spec-check (R16.7) ----
    def test_clean_reviewed_fixture(self):
        self.assertEqual(self.rules("implementation"), [])

    def test_review_missing(self):
        self.p.path("specs/demo/review.md").unlink()
        self.assertIn("review-missing", self.rules())

    def test_code_changed_after_review(self):
        self.p.replace("scripts/demo.py", "print(round(1.23456, 2))", "print(round(1.23456, 3))")
        self.assertIn("review-stale-code", self.rules())

    def test_spec_changed_after_review(self):
        self.p.replace("specs/demo/design.md", "## Changelog", "## Changelog\n- 2026-01-02 edit.")
        self.assertIn("review-stale-spec", self.rules())

    def test_deviations_missing_or_empty(self):
        self.p.replace("specs/demo/tasks.md", "None (review 1)\n", "")
        self.assertIn("deviations-missing", self.rules())
        self.p.replace("specs/demo/tasks.md", "## Deviations\n", "")
        self.assertIn("deviations-missing", self.rules())

    def with_finding(self, row):
        quiet(rv.record, "demo", self.p.root, FINDING)
        self.p.replace("specs/demo/tasks.md", "None (review 1)\n",
                       "| Review | Finding | Category | Resolution |\n|---|---|---|---|\n" + row + "\n")

    def test_finding_without_row(self):
        self.with_finding("| 1 | F1 | deviation | fixed |")  # a row for the OLD review only
        self.assertIn("deviation-unresolved", self.rules())

    def test_fixed_but_still_reported(self):
        self.with_finding("| 2 | F1 | deviation | fixed |")
        self.assertIn("deviation-unresolved", self.rules())

    def test_dismissal_needs_a_reason(self):
        self.with_finding("| 2 | F1 | deviation | dismissed by user 2026-02-02: |")
        self.assertIn("deviation-unresolved", self.rules())

    def test_dismissed_with_reason_is_clean(self):
        self.with_finding("| 2 | F1 | deviation | dismissed by user 2026-02-02: reviewer misread the default |")
        self.assertEqual(self.rules("implementation"), [])

    def test_design_reopened_is_a_valid_resolution_form(self):
        self.with_finding("| 2 | F1 | deviation | design reopened 2026-02-02 |")
        self.assertEqual(self.rules("implementation"), [])

    def test_lenient_while_tasks_open(self):
        self.p.path("specs/demo/review.md").unlink()
        self.p.replace("specs/demo/tasks.md", "- [x] **T1**", "- [ ] **T1**")
        self.assertNotIn("review-missing", self.rules())
        self.assertIn("review-missing", self.rules(level="WARN"))
        self.assertIn("review-missing", self.rules("implementation"))  # what Approve uses

    def test_approve_implementation_refuses_stale_review(self):
        self.approve_design()
        self.assertEqual(quiet(ap.main, ["demo", "implementation", "--root", str(self.p.root)]), 1)
        self.p.review()
        self.assertEqual(quiet(ap.main, ["demo", "implementation", "--root", str(self.p.root)]), 0)


    def test_accepted_spec_ignores_later_code_changes(self):
        self.approve_design()
        self.p.review()
        self.assertEqual(quiet(ap.main, ["demo", "implementation", "--root", str(self.p.root)]), 0)
        self.p.write("scripts/next_feature.py", "print(1)\n")  # another spec's work, after acceptance
        self.assertNotIn("review-stale-code", self.rules() + self.rules(level="WARN"))


if __name__ == "__main__":
    unittest.main()
