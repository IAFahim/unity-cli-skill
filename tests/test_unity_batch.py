import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/unity-cli-field-notes/scripts/unity-batch.sh"

EDITOR = """#!/usr/bin/env python3
import os
import sys
from pathlib import Path

args = sys.argv[1:]
def path(option):
    value = Path(args[args.index(option) + 1])
    assert value.is_absolute()
    return value

scenario = os.environ.get("SCENARIO", "pass")
path("-projectPath")
log = path("-logFile")
if scenario == "missing-log":
    sys.exit(0)
if "-runTests" in args:
    assert "-quit" not in args
    log.write_text("Unity test execution")
    xml = path("-testResults")
    if scenario == "missing":
        sys.exit(0)
    root = '<test-run result="Skipped:Ignored" total="2" passed="1" failed="0" skipped="1" inconclusive="0">'
    cases = '<test-case result="Passed" /><test-case result="Skipped" />'
    if scenario == "inconclusive":
        root = root.replace('skipped="1"', 'skipped="0"').replace('inconclusive="0"', 'inconclusive="1"')
        cases = cases.replace('result="Skipped"', 'result="Inconclusive" fullname="Example.GpuMirror"')
    if scenario == "skip":
        root = root.replace('passed="1"', 'passed="0"').replace('skipped="1"', 'skipped="2"')
        cases = cases.replace("Passed", "Skipped")
    if scenario == "inconsistent":
        cases = cases.replace("Passed", "Failed")
    if scenario == "malformed":
        cases = "<test-case"
    xml.write_text(root + cases + "</test-run>")
    sys.exit(2 if scenario == "exit-two" else 0)
assert "-quit" in args
messages = {
    "burst": "Assets/Job.cs(2): error BC1001: bad Burst job",
    "early": "Unity initialized",
    "warnings": "Assets/Component.cs(2): warning CS1001: source warning",
    "no-license": "Aborting batchmode due to failure: No valid Unity Editor license found",
}
completion = os.environ.get("COMPLETION", "Cleanup CoreCLR" if "-executeMethod" in args else "Exiting batchmode successfully now!")
log.write_text(messages.get(scenario, completion) + "\\n")
if scenario in {"burst", "warnings", "no-license"}:
    with log.open("a") as editor_log:
        editor_log.write(completion + "\\n")
"""


class BatchTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="unity batch ")
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        (self.root / "Project folder").mkdir()
        editor = self.root / "fake Editor"
        editor.write_text(EDITOR)
        editor.chmod(0o755)
        self.env = dict(os.environ, UNITY=str(editor), OUT="report folder", FILTER="")

    def batch(self, scenario, *operations):
        return subprocess.run(
            ["bash", str(SCRIPT), "Project folder", *operations],
            cwd=self.root, env=dict(self.env, SCENARIO=scenario), text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10,
        )

    def test_compile_requires_a_complete_clean_log(self):
        for scenario, diagnostic in (
            ("early", "completed batch run"),
            ("burst", "errorBurst=1"),
            ("warnings", "warnings=1"),
            ("missing-log", "missing or unreadable Unity log"),
            ("no-license", "Unity logged errors"),
        ):
            with self.subTest(scenario=scenario):
                result = self.batch(scenario, "compile")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(diagnostic, result.stdout)

    def test_tests_require_current_complete_nunit_and_a_successful_exit(self):
        passing = self.batch("pass", "PlayMode")
        self.assertEqual(passing.returncode, 0, passing.stdout)
        for scenario in ("missing", "skip", "malformed", "inconsistent", "missing-log", "exit-two"):
            with self.subTest(scenario=scenario):
                result = self.batch(scenario, "PlayMode")
                self.assertNotEqual(result.returncode, 0, result.stdout)
                if scenario == "exit-two":
                    self.assertEqual(result.returncode, 2, result.stdout)
        reports = self.root / "report folder"
        self.assertEqual(len(list(reports.glob("run.*"))), 7)
        self.assertEqual(len(list(reports.glob("run.*/*.xml"))), 5)

    def test_inconclusive_case_overrides_skipped_run_label_even_on_exit_zero(self):
        result = self.batch("inconclusive", "EditMode")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("Inconclusive Example.GpuMirror", result.stdout)

    def test_completed_compile_method_and_mixed_nunit_pass(self):
        result = self.batch("pass", "compile", "method:Example.Probe.Run", "EditMode", "PlayMode", "EditMode")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('passed="1" failed="0" skipped="1"', result.stdout)
        reports = self.root / "report folder"
        self.assertEqual(len(list(reports.glob("run.*/*.log"))), 5)
        self.assertEqual(len(list(reports.glob("run.*/*.xml"))), 3)

    def test_compile_accepts_unity7_beta_quit_line(self):
        saved = self.env
        self.env = dict(saved, COMPLETION="Batchmode quit successfully invoked - shutting down!")
        try:
            result = self.batch("pass", "compile")
            self.assertEqual(result.returncode, 0, result.stdout)
        finally:
            self.env = saved


if __name__ == "__main__":
    unittest.main()
