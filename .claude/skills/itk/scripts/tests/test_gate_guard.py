"""gate-guard hook: each rule blocks and allows correctly (R13.4, R13.5, R13.8). Runs the real script."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import SCRIPTS, Project, load

ap = load("approve")
GUARD = SCRIPTS / "gate-guard.py"


def hook(payload: dict):
    r = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload), capture_output=True, text=True)
    return r.returncode, r.stderr


class GateGuardTests(unittest.TestCase):
    def setUp(self):
        self.p = Project()

    def tearDown(self):
        self.p.cleanup()

    def open_implementation(self):
        with contextlib.redirect_stdout(io.StringIO()):
            ap.main(["demo", "requirements", "--root", str(self.p.root)])
            ap.main(["demo", "design", "--root", str(self.p.root)])

    def write(self, rel, content="x = 1\n", tool="Write"):
        ti = {"file_path": str(self.p.root / rel)}
        ti["content" if tool == "Write" else "new_string"] = content
        return hook({"tool_name": tool, "tool_input": ti, "cwd": str(self.p.root)})

    def bash(self, cmd):
        return hook({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(self.p.root)})

    # (a) code paths
    def test_code_write_blocked_before_design_approval(self):
        code, err = self.write("modules/Demo/include/itkX.h")
        self.assertEqual(code, 2)
        self.assertIn("no spec is in implementation", err)
        for rel in ("scripts/a.py", "tests/test_a.py"):
            self.assertEqual(self.write(rel)[0], 2, rel)

    def test_code_write_allowed_in_implementation(self):
        self.open_implementation()
        self.assertEqual(self.write("scripts/a.py")[0], 0)
        self.assertEqual(self.write("modules/Demo/include/itkX.h", tool="Edit")[0], 0)

    def test_code_write_blocked_after_acceptance(self):
        self.open_implementation()
        self.p.review()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ap.main(["demo", "implementation", "--root", str(self.p.root)]), 0)
        self.assertEqual(self.write("scripts/a.py")[0], 2)

    def test_spec_docs_writable_anytime(self):
        self.assertEqual(self.write("specs/demo/design.md", "status: draft\n")[0], 0)

    # (b) approvals.json
    def test_approvals_json_blocked(self):
        self.open_implementation()
        code, err = self.write("specs/demo/approvals.json", "{}")
        self.assertEqual(code, 2)
        self.assertIn("researcher", err)

    # (c) status: approved
    def test_status_approved_blocked(self):
        self.assertEqual(self.write("specs/demo/design.md", "---\nstatus: approved\n---\n")[0], 2)
        self.assertEqual(self.write("specs/demo/design.md", "status: approved", tool="Edit")[0], 2)

    # (d) settings
    def test_settings_blocked(self):
        self.assertEqual(self.write(".claude/settings.json", "{}")[0], 2)
        self.assertEqual(self.write(".claude/settings.local.json", "{}")[0], 2)

    # (e) approve via Bash
    def test_bash_approve_blocked(self):
        for cmd in ("pixi run Approve demo design", "python3 /x/scripts/approve.py demo design",
                    "cat specs/demo/approvals.json"):
            self.assertEqual(self.bash(cmd)[0], 2, cmd)

    # (f) Bash writes into code dirs
    def test_bash_code_writes_blocked_when_closed(self):
        for cmd in ("echo x > scripts/a.py", "sed -i '' s/a/b/ modules/Demo/x.h", "cp a.py scripts/",
                    "bash /skill/scripts/new-module.sh Demo Filter", "cat <<'EOF' > tests/t.py"):
            self.assertEqual(self.bash(cmd)[0], 2, cmd)

    def test_bash_reads_allowed_when_closed(self):
        for cmd in ("cat scripts/demo.py", "grep -n '->Set' modules/Demo/include/x.hxx",
                    "ls tests/ 2>/dev/null", "pixi run Run demo", "git status",
                    "python3 /skill/itk/scripts/spec-check.py demo > /tmp/report.txt"):
            self.assertEqual(self.bash(cmd)[0], 0, cmd)

    def test_bash_code_writes_allowed_when_open(self):
        self.open_implementation()
        self.assertEqual(self.bash("echo x > scripts/a.py")[0], 0)

    # (g) tests first (R14.9)
    def remove_v2_test(self):
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""not yet"""')

    def test_module_code_blocked_until_all_v_ids_tested(self):
        self.remove_v2_test()
        self.open_implementation()
        code, err = self.write("modules/Demo/include/itkDemoImageFilter.hxx")
        self.assertEqual(code, 2)
        self.assertIn("tests first", err)
        self.assertIn("V2", err)
        self.assertEqual(self.bash("bash /skill/scripts/new-module.sh Demo Filter")[0], 2)
        self.assertEqual(self.bash("echo x > modules/Demo/include/x.h")[0], 2)

    def test_tests_and_module_tests_writable_before_algorithm(self):
        self.remove_v2_test()
        self.open_implementation()
        self.assertEqual(self.write("tests/test_more.py")[0], 0)
        self.assertEqual(self.write("modules/Demo/test/itkDemoTest.cxx")[0], 0)
        self.assertEqual(self.write("scripts/run.py")[0], 0)

    def test_module_code_allowed_once_all_v_ids_tested(self):
        self.open_implementation()
        self.assertEqual(self.write("modules/Demo/include/itkDemoImageFilter.hxx")[0], 0)
        self.assertEqual(self.bash("bash /skill/scripts/new-module.sh Demo Filter")[0], 0)

    def test_changing_a_tolerance_closes_the_gate(self):
        self.open_implementation()
        self.p.replace("specs/demo/design.md", "| analytic: 0 | exact |", "| analytic: 0 | ±1 |")
        code, err = self.write("modules/Demo/include/itkDemoImageFilter.hxx")
        self.assertEqual(code, 2)
        self.assertIn("no spec is in implementation", err)

    # (h) provenance.json (R15.13)
    def test_provenance_json_blocked_for_file_tools(self):
        self.open_implementation()
        for tool in ("Write", "Edit"):
            code, err = self.write("scripts/demo_outputs/provenance.json", '{"status": "ok"}', tool=tool)
            self.assertEqual(code, 2, tool)
            self.assertIn("provenance.json", err)

    def test_provenance_json_blocked_for_bash_writes(self):
        self.open_implementation()
        for cmd in ("echo '{}' > scripts/demo_outputs/provenance.json",
                    "sed -i '' s/mismatch/ok/ scripts/demo_outputs/provenance.json",
                    "python3 -c \"open('scripts/demo_outputs/provenance.json','w').write('{}')\"",
                    "rm scripts/demo_outputs/provenance.json"):
            self.assertEqual(self.bash(cmd)[0], 2, cmd)

    def test_provenance_json_reads_and_runs_allowed(self):
        for cmd in ("cat scripts/demo_outputs/provenance.json", "python3 -m json.tool scripts/demo_outputs/provenance.json",
                    "pixi run Run demo"):
            self.assertEqual(self.bash(cmd)[0], 0, cmd)

    def test_other_outputs_writable_in_implementation(self):
        self.open_implementation()
        self.assertEqual(self.write("scripts/demo_outputs/notes.json", "{}")[0], 0)

    # (i) review.md (R16.3)
    def test_review_md_blocked_for_file_tools(self):
        self.open_implementation()
        for tool in ("Write", "Edit"):
            code, err = self.write("specs/demo/review.md", "## Findings\nNo findings.\n", tool=tool)
            self.assertEqual(code, 2, tool)
            self.assertIn("review.py record", err)

    def test_review_md_bash(self):
        self.assertEqual(self.bash("echo x >> specs/demo/review.md")[0], 2)
        self.assertEqual(self.bash("sed -i '' s/F1/F2/ specs/demo/review.md")[0], 2)
        for cmd in ("python3 /skill/scripts/review.py record demo build/review/demo-report.md",
                    "cat specs/demo/review.md", "cat reference/review.md > /tmp/prompt.txt"):
            self.assertEqual(self.bash(cmd)[0], 0, cmd)

    def test_review_working_files_writable(self):
        self.assertEqual(self.write("build/review/demo-report.md", "## Findings\nNo findings.\n")[0], 0)

    # (R13.5) passthrough and fail-open
    def test_non_project_passthrough(self):
        d = Path(tempfile.mkdtemp())
        code, _ = hook({"tool_name": "Write", "tool_input": {"file_path": str(d / "scripts/a.py"), "content": "status: approved"}, "cwd": str(d)})
        self.assertEqual(code, 0)
        self.assertEqual(hook({"tool_name": "Bash", "tool_input": {"command": "pixi run Approve x y"}, "cwd": str(d)})[0], 0)

    def test_fail_open_on_bad_input(self):
        r = subprocess.run([sys.executable, str(GUARD)], input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("internal error (allowed)", r.stderr)


if __name__ == "__main__":
    unittest.main()
