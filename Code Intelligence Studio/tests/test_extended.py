import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from code_intelligence_mcp import core
from code_intelligence_mcp.extended import (
    check_toolchain, find_symbols, inspect_ci_workflows, inspect_git_history,
    inspect_project_guidance, run_quality_check, search_project, write_project_file,
)
from code_intelligence_mcp.server import handle


class ExtendedToolTests(unittest.TestCase):
    def test_mcp_exposes_complete_tool_registry(self):
        result = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = result["result"]["tools"]
        self.assertEqual(len(tools), 108)
        self.assertIn("search_project", {x["name"] for x in tools})
        self.assertEqual(
            {x["name"] for x in tools} & {"memory_save", "memory_search", "memory_list", "memory_delete", "memory_stats"},
            {"memory_save", "memory_search", "memory_list", "memory_delete", "memory_stats"},
        )
        self.assertIn("triage_test_failures", {x["name"] for x in tools})
        self.assertIn("find_python_callers", {x["name"] for x in tools})

    def test_search_and_symbols(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "sample.py").write_text("class Widget:\n    def run(self):\n        return 'hello'\n", encoding="utf-8")
            self.assertEqual(search_project("hello", tmp)["count"], 1)
            names = {x["name"] for x in find_symbols(project_root=tmp)["symbols"]}
            self.assertEqual(names, {"Widget", "run"})

    def test_guidance_and_workflows(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "AGENTS.md").write_text("Use tests.\n", encoding="utf-8")
            wf = Path(tmp, ".github", "workflows")
            wf.mkdir(parents=True)
            (wf / "ci.yml").write_text("name: CI\non: [push]\n", encoding="utf-8")
            self.assertEqual(inspect_project_guidance(tmp)["count"], 1)
            self.assertEqual(inspect_ci_workflows(tmp)["count"], 1)

    def test_git_history_and_toolchain(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(inspect_git_history(tmp)["available"])
            self.assertIn("python", check_toolchain(tmp)["tools"])

    def test_quality_check_rejects_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                run_quality_check("arbitrary_shell", tmp)

    def test_guarded_write_requires_opt_in_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "hello.txt")
            prior = os.environ.pop("CODE_INTELLIGENCE_ALLOW_WRITES", None)
            try:
                with self.assertRaises(ValueError):
                    write_project_file("hello.txt", "hello", create_only=True, project_root=tmp)
                os.environ["CODE_INTELLIGENCE_ALLOW_WRITES"] = "1"
                created = write_project_file("hello.txt", "hello", create_only=True, project_root=tmp)
                self.assertTrue(created["created"])
                wrong = "0" * 64
                with self.assertRaisesRegex(ValueError, "did not match"):
                    write_project_file("hello.txt", "changed", expected_sha256=wrong, project_root=tmp)
                good = hashlib.sha256(target.read_bytes()).hexdigest()
                updated = write_project_file("hello.txt", "changed", expected_sha256=good, project_root=tmp)
                self.assertFalse(updated["created"])
                self.assertEqual(target.read_text(), "changed")
            finally:
                os.environ.pop("CODE_INTELLIGENCE_ALLOW_WRITES", None)
                if prior is not None:
                    os.environ["CODE_INTELLIGENCE_ALLOW_WRITES"] = prior


if __name__ == "__main__":
    unittest.main()
