"""spec-check: a clean fixture passes; each seeded defect is caught by its rule (R12.8)."""
import contextlib
import io
import unittest

from fixtures import Project, load

sc = load("spec-check")


class SpecCheckTests(unittest.TestCase):
    def setUp(self):
        self.p = Project()

    def tearDown(self):
        self.p.cleanup()

    def run_check(self, phase=None):
        return sc.run("demo", self.p.root, phase)

    def rules(self, level="ERROR", phase=None):
        return [i[2] for i in self.run_check(phase).items if i[0] == level]

    def assertRule(self, rule, level="ERROR", phase=None):
        got = self.rules(level, phase)
        self.assertIn(rule, got, f"expected {level} [{rule}], got {got}")

    # --- clean ---
    def test_clean_fixture_has_no_errors(self):
        rep = self.run_check()
        self.assertEqual(rep.errors, 0, [i for i in rep.items if i[0] == "ERROR"])

    def test_cli_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sc.main(["demo", "--root", str(self.p.root)]), 0)
            self.p.replace("specs/demo/requirements.md", "| user |", "| TBD-USER |")
            self.assertEqual(sc.main(["demo", "--root", str(self.p.root)]), 1)

    # --- requirements (R12.2) ---
    def test_ears_missing_shall(self):
        self.p.replace("specs/demo/requirements.md", "THE SYSTEM SHALL report 0", "the system reports 0")
        self.assertRule("ears")

    def test_ears_if_without_then(self):
        self.p.replace("specs/demo/requirements.md", "is empty THEN THE", "is empty, THE")
        self.assertRule("ears")

    def test_tbd_user(self):
        self.p.replace("specs/demo/requirements.md", "| user |", "| TBD-USER |")
        self.assertRule("tbd")

    def test_undefined_d_id(self):
        self.p.replace("specs/demo/requirements.md", "foreground (D1)", "foreground (D9)")
        self.assertRule("d-id")

    def test_domain_term_without_d_id(self):
        self.p.replace("specs/demo/requirements.md", "IF the mask is empty", "IF the skeleton is empty")
        self.assertRule("undefined-term")

    def test_vague_word_warns(self):
        self.p.replace("specs/demo/requirements.md", "SHALL report 0.", "SHALL report quickly and be robust.")
        self.assertRule("vague", "WARN")

    def test_unused_definition_warns(self):
        self.p.replace("specs/demo/requirements.md", "| D2 | Connected |", "| D2 | Connected |")
        self.p.replace("specs/demo/requirements.md", "connected (D2) ", "")
        self.assertRule("d-unused", "WARN")

    # --- design (R12.3) ---
    def test_register_wrong_column_count(self):
        self.p.replace("specs/demo/design.md", "| P1 | ConnectedComponentImageFilter |", "| P1 |")
        self.assertRule("register-row")

    def test_register_duplicate(self):
        self.p.replace("specs/demo/design.md", "| P2 |", "| P1 |")
        self.assertRule("register-dup")

    def test_register_bad_basis(self):
        self.p.replace("specs/demo/design.md", "| literature |", "| gut-feeling |")
        self.assertRule("register-basis")

    def test_register_placeholder_justification(self):
        self.p.replace("specs/demo/design.md", "| deterministic filters |", "| <why> |")
        self.assertRule("register-empty")

    def test_register_definition_without_d_id(self):
        self.p.replace("specs/demo/design.md", "| definition | D2 |", "| definition | from the spec |")
        self.assertRule("register-definition")

    def test_register_unknown_bib_key(self):
        self.p.replace("specs/demo/design.md", "[doe2020]", "[smith1999]")
        self.assertRule("register-literature")

    def test_register_literature_without_locator(self):
        self.p.replace("specs/demo/design.md", "[doe2020] §3.2 says so", "[doe2020] says so")
        self.assertRule("register-literature")

    def test_register_tbd(self):
        self.p.replace("specs/demo/design.md", "| user 2026-01-01 |", "| TBD-USER |")
        self.assertRule("tbd")

    def test_traceability_missing(self):
        self.p.replace("specs/demo/design.md", "| R1.1–R1.2 |", "| R1.1 |")
        self.assertRule("traceability")

    # --- code (R12.4) ---
    def test_cxx_set_without_p_id(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.hxx", "SetFullyConnected(true);         // P1", "SetFullyConnected(true);")
        self.assertRule("p-id-cxx")

    def test_cxx_member_default_without_p_id(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.h", "double m_Sigma{ 0.5 };        // P2", "double m_Sigma{ 0.5 };")
        self.assertRule("p-id-cxx")

    def test_cxx_wiring_exempt(self):
        rules = self.rules()
        self.assertNotIn("p-id-cxx", rules)

    def test_py_kwarg_without_p_id(self):
        self.p.replace("scripts/demo.py", "Sigma=0.5)  # P2", "sigma=0.5)")
        self.assertRule("p-id-py")

    def test_py_numeric_positional_without_p_id(self):
        self.p.replace("scripts/demo.py", 'print(round(1.23456, 2))', 'x = itk.some_filter(image, 3)')
        self.assertRule("p-id-py")

    def test_py_display_marker_accepted(self):
        self.p.replace("scripts/demo.py", 'print(round(1.23456, 2))', 'v = itk.rescale(image, 255)  # display')
        self.assertNotIn("p-id-py", self.rules())

    def test_p_id_in_code_not_in_register(self):
        self.p.replace("scripts/demo.py", "Sigma=0.5)  # P2", "sigma=0.5)  # P7")
        self.assertRule("p-id-unknown")

    def test_register_p_id_unused_warns(self):
        self.p.replace("specs/demo/design.md", "| P2 |", "| P2 |")
        self.p.replace("modules/Demo/include/itkDemoImageFilter.hxx", "// P1", "// wiring")
        self.p.replace("modules/Demo/include/itkDemoImageFilter.h", "// P1", "")
        self.assertRule("p-id-unused", "WARN")

    # --- tests (R12.5) ---
    def test_pytest_without_v_id(self):
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""empty mask"""')
        self.assertRule("test-v-id")

    def test_pytest_cites_unknown_v_id(self):
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""V9"""')
        self.assertRule("test-v-id")

    def test_pytest_cites_unknown_r_id(self):
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""V2 R4.4"""')
        self.assertRule("test-r-id")

    def test_v_id_without_test(self):
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""V1 again"""')
        self.assertRule("v-unimplemented")

    def test_legacy_r_id_mode_without_plan(self):
        import re
        d = self.p.path("specs/demo/design.md")
        d.write_text(re.sub(r"\| V\d+ \|.*\n", "", d.read_text()))
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""empty mask"""')
        self.assertRule("test-r-id")

    # --- test plan (R14.10) ---
    def test_plan_missing_section(self):
        self.p.replace("specs/demo/design.md", "## Test plan", "## Testing notes")
        self.assertRule("plan")

    def test_plan_wrong_columns(self):
        self.p.replace("specs/demo/design.md", "| V2 | R1.2 | empty phantom |", "| V2 | R1.2 |")
        self.assertRule("plan-row")

    def test_plan_duplicate(self):
        self.p.replace("specs/demo/design.md", "| V2 | R1.2 |", "| V1 | R1.2 |")
        self.assertRule("plan-dup")

    def test_plan_expected_not_independent(self):
        self.p.replace("specs/demo/design.md", "analytic: 0", "whatever the filter outputs")
        self.assertRule("plan-expected")

    def test_plan_tolerance_without_number(self):
        self.p.replace("specs/demo/design.md", "| analytic: 0 | exact |", "| analytic: 0 | small |")
        self.assertRule("plan-tolerance")

    def test_plan_bad_basis(self):
        self.p.replace("specs/demo/design.md", "| exact | analytic-bound | empty by", "| exact | it-passed | empty by")
        self.assertRule("plan-basis")

    def test_plan_placeholder(self):
        self.p.replace("specs/demo/design.md", "| empty by construction |", "| <why> |")
        self.assertRule("plan-empty")

    def test_plan_unknown_covers(self):
        self.p.replace("specs/demo/design.md", "| V2 | R1.2 |", "| V2 | R1.2, R7.7, D9 |")
        self.assertRule("plan-covers")

    def test_plan_requirement_uncovered(self):
        self.p.replace("specs/demo/design.md", "| V2 | R1.2 |", "| V2 | R1.1 |")
        self.assertRule("plan-coverage")

    def test_shipped_phantom_helper_is_exempt(self):
        import shutil
        from fixtures import SCRIPTS
        shutil.copy(SCRIPTS.parent / "templates" / "tests" / "phantoms.py", self.p.path("tests/phantoms.py"))
        self.assertEqual(self.rules(), ["review-stale-code"])  # only the review notices the new file
        self.p.review()
        self.assertEqual(self.run_check().errors, 0)

    def test_tolerance_marker_in_tests(self):
        self.p.replace("tests/test_demo.py", "    assert True", "    assert abs(itk.measure(None, 1.5)) < 2  # V2")
        self.assertNotIn("p-id-py", self.rules())

    def test_cxx_test_without_r_id(self):
        self.p.write("modules/Demo/test/itkDemoImageFilterTest.cxx", "int main() { return 0; }\n")
        self.assertRule("test-r-id")

    def test_untested_requirement_warns(self):
        self.p.replace("tests/test_demo.py", '"""V2"""', '"""V1 again"""')
        self.assertRule("untested", "WARN")

    # --- approval markers (R12.6) and phase scoping ---
    def test_proposed_after_approval(self):
        self.p.replace("specs/demo/requirements.md", "status: draft", "status: approved")
        self.assertRule("proposed-after-approval")

    def test_requirements_phase_ignores_design_errors(self):
        self.p.replace("specs/demo/design.md", "| literature |", "| gut-feeling |")
        self.assertNotIn("register-basis", self.rules(phase="requirements"))


    # --- run provenance (R15.9) ---
    def test_script_without_provenance(self):
        self.p.replace("scripts/demo.py", "run.check(f)\n", "")
        self.assertRule("provenance-missing")

    def test_unlisted_script_needs_no_provenance(self):
        self.p.write("scripts/plot_only.py", "print(1)\n")
        self.assertNotIn("provenance-missing", self.rules())

    def test_fixed_internal_getter_missing(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.h",
                       "  bool GetFullyConnected() const { return m_Labeler->GetFullyConnected(); }   // P1\n", "")
        self.assertRule("getter-missing")

    def test_exposed_getter_missing(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.h", "  itkGetConstMacro(Sigma, double);   // P2\n", "")
        self.assertRule("getter-missing")

    def test_cxx_value_differs_from_register(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.h", "m_Sigma{ 0.5 }", "m_Sigma{ 0.7 }")
        self.assertRule("p-value")

    def test_cxx_float_literal_matches(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.h", "m_Sigma{ 0.5 }", "m_Sigma{ 0.5f }")
        self.assertNotIn("p-value", self.rules())

    def test_cxx_bool_differs_from_register(self):
        self.p.replace("modules/Demo/include/itkDemoImageFilter.hxx", "SetFullyConnected(true)", "SetFullyConnected(false)")
        self.assertRule("p-value")

    def test_python_value_differs_from_register(self):
        self.p.replace("scripts/demo.py", "Sigma=0.5)  # P2", "Sigma=0.25)  # P2")
        self.assertRule("p-value")

    def test_test_value_differs_from_register(self):
        self.p.replace("tests/test_demo.py", "sigma=0.5) is not None  # P2", "sigma=-0.5) is not None  # P2")
        self.assertRule("p-value")

    def test_line_without_literal_is_skipped(self):
        self.p.replace("scripts/demo.py", "Sigma=0.5)  # P2", "Sigma=sigma)  # P2")
        self.assertNotIn("p-value", self.rules())

    def test_check_keyword_is_its_own_p_id(self):
        self.p.replace("scripts/demo.py", "run.check(f)", "run.check(f, P2=0.5)")
        self.p.review()
        self.assertEqual(self.run_check().errors, 0, self.run_check().items)
        self.p.replace("scripts/demo.py", "run.check(f, P2=0.5)", "run.check(f, P7=3)")
        self.assertRule("p-id-unknown")

    def test_vendored_helpers_are_exempt(self):
        self.p.write("scripts/itk_provenance.py", "import json\njson.dumps({}, indent=2)\n")
        self.p.write("scripts/itk_speclib.py", "x = round(1.5, 2)\nopen('f').read(1024)\n")
        self.assertNotIn("p-id-py", self.rules())

if __name__ == "__main__":
    unittest.main()
