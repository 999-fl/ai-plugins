import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from code_intelligence_mcp import core
from code_intelligence_mcp.server import handle


class CodeIntelligenceTests(unittest.TestCase):
    def test_exact_tool_registry_and_mcp_initialize(self):
        names = {tool["name"] for tool in core.list_tools()}
        expected = {"analyze_code", "review_code", "create_test_plan", "compare_approaches",
                    "run_tests", "inspect_project", "read_project_file", "inspect_dependencies",
                    "analyze_complexity", "inspect_git_changes", "explain_error", "check_code_secrets"}
        self.assertEqual(len(names), 12)
        self.assertEqual(names, expected)
        self.assertEqual(names, set(core.TOOL_FUNCTIONS))
        response = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(response["result"]["serverInfo"]["version"], "0.8.0")
        instructions = response["result"]["instructions"]
        self.assertIn("project-audit", instructions)
        self.assertIn("do not wait for the user to request or install", instructions)
        listed = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(listed["result"]["tools"]), 108)

    def test_tools_representative_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("def f(x=[]):\n    try:\n        return eval(x[0])\n    except:\n        return None\n", encoding="utf-8")
            (root / "requirements.txt").write_text("requests>=2\n", encoding="utf-8")
            (root / "package.json").write_text("{ malformed", encoding="utf-8")
            py = "def f(x=[]):\n    return eval(x[0])\n"
            self.assertTrue(core.analyze_code(py)["analysis_performed"])
            self.assertTrue(core.review_code(py)["recommendations"])
            self.assertTrue(core.create_test_plan(py)["plan_created"])
            self.assertIn("similarity_estimate", core.compare_approaches("simple", "complex"))
            self.assertEqual(core.inspect_project(tmp)["file_count"], 3)
            self.assertIn("def f", core.read_project_file("main.py", tmp)["content"])
            deps = core.inspect_dependencies(tmp)
            self.assertTrue(any("requests" in str(m) for m in deps["manifests"]))
            self.assertTrue(any(not m["parsed"] for m in deps["manifests"]))
            self.assertTrue(core.analyze_complexity(py)["analysis_performed"])
            self.assertFalse(core.inspect_git_changes(tmp)["available"])
            self.assertTrue(core.explain_error("ModuleNotFoundError: No module named x")["analysis"])
            self.assertEqual(core.check_code_secrets('api_key = "supersecretvalue"')["findings"][0]["value_redacted"], True)

    def test_path_boundaries_and_malformed_code(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            (Path(outside) / "secret").write_text("outside", encoding="utf-8")
            (root / "ok.txt").write_text("safe", encoding="utf-8")
            (root / "escape").symlink_to(Path(outside) / "secret")
            with self.assertRaises(ValueError):
                core.read_project_file("../outside", tmp)
            with self.assertRaises((ValueError, FileNotFoundError)):
                core.read_project_file("escape", tmp)
            self.assertFalse(core.analyze_code("def broken(:", "python")["analysis_performed"])
            self.assertFalse(core.analyze_code("x", "Brainfuck")["analysis_performed"])

    def test_git_inspection_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            Path(tmp, "untracked.txt").write_text("local", encoding="utf-8")
            before = subprocess.run(["git", "status", "--short"], cwd=tmp, capture_output=True, text=True, check=True).stdout
            result = core.inspect_git_changes(tmp)
            after = subprocess.run(["git", "status", "--short"], cwd=tmp, capture_output=True, text=True, check=True).stdout
            self.assertTrue(result["available"])
            self.assertTrue(result["read_only"])
            self.assertEqual(before, after)

    def test_secret_values_never_returned(self):
        secret = "ghp_abcdefghijklmnopqrstuvwxyz012345"
        result = core.check_code_secrets(f'token = "{secret}"')
        self.assertNotIn(secret, json.dumps(result))
        self.assertIn("[REDACTED]", json.dumps(result))
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "secret.py").write_text(f'api_key = "{secret}"', encoding="utf-8")
            read = core.read_project_file("secret.py", tmp)
            self.assertNotIn(secret, json.dumps(read))
            self.assertTrue(read["redactions_applied"])

    def test_empty_project_and_run_test_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(core.inspect_project(tmp)["file_count"], 0)
        prior = os.environ.pop("CODE_INTELLIGENCE_PROJECT_ROOT", None)
        try:
            with self.assertRaisesRegex(ValueError, "requires CODE_INTELLIGENCE_PROJECT_ROOT"):
                core.run_tests("python -m unittest")
        finally:
            if prior is not None:
                os.environ["CODE_INTELLIGENCE_PROJECT_ROOT"] = prior

    def test_run_test_allowlist_and_execution_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "test_sample.py").write_text(
                "import unittest\nclass SmokeTest(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n",
                encoding="utf-8")
            prior = os.environ.get("CODE_INTELLIGENCE_PROJECT_ROOT")
            os.environ["CODE_INTELLIGENCE_PROJECT_ROOT"] = tmp
            try:
                with self.assertRaises(ValueError):
                    core.run_tests("sh -c 'echo unsafe'")
                result = core.run_tests("python -m unittest discover", timeout_seconds=5)
                self.assertEqual(result["return_code"], 0)
                self.assertIn("NOT a security sandbox", result["security_warning"])
            finally:
                if prior is None:
                    os.environ.pop("CODE_INTELLIGENCE_PROJECT_ROOT", None)
                else:
                    os.environ["CODE_INTELLIGENCE_PROJECT_ROOT"] = prior


if __name__ == "__main__":
    unittest.main()
