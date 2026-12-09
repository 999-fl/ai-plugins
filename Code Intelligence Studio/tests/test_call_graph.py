import tempfile
import unittest
from pathlib import Path

from code_intelligence_mcp import call_graph
from code_intelligence_mcp.server import handle


class PythonCallGraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        source = self.root / "src"
        source.mkdir()
        (source / "service.py").write_text(
            "def run():\n"
            "    target()\n"
            "\n"
            "class Worker:\n"
            "    def execute(self):\n"
            "        self.target()\n"
            "        module.target()\n",
            encoding="utf-8",
        )
        (source / "broken.py").write_text("def unfinished(:\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_finds_direct_and_attribute_calls_with_scopes(self):
        result = call_graph.find_python_callers("target", str(self.root))
        self.assertEqual(result["count"], 3)
        self.assertEqual(
            [call["caller"] for call in result["call_sites"]],
            ["run", "Worker.execute", "Worker.execute"],
        )
        self.assertEqual(
            [call["match_type"] for call in result["call_sites"]],
            ["direct_name", "attribute_name", "attribute_name"],
        )
        self.assertEqual(result["parse_errors"], 1)
        self.assertFalse(result["code_executed"])

    def test_bounds_results_and_validates_arguments(self):
        result = call_graph.find_python_callers("target", str(self.root), max_results=1)
        self.assertEqual(len(result["call_sites"]), 1)
        self.assertEqual(result["count"], 3)
        self.assertTrue(result["truncated"])
        with self.assertRaisesRegex(ValueError, "max_results"):
            call_graph.find_python_callers("target", str(self.root), max_results=501)
        with self.assertRaisesRegex(ValueError, "symbol"):
            call_graph.find_python_callers(" " * 201, str(self.root))
        with self.assertRaisesRegex(ValueError, "Python identifier"):
            call_graph.find_python_callers("target.call", str(self.root))

    def test_tool_is_registered_and_available_over_mcp(self):
        listed = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertEqual(len(listed["result"]["tools"]), 108)
        self.assertIn(
            "find_python_callers",
            {tool["name"] for tool in listed["result"]["tools"]},
        )
        result = handle(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "find_python_callers",
                    "arguments": {"symbol": "target", "project_root": str(self.root)},
                },
            }
        )
        self.assertFalse(result["result"]["isError"])
        self.assertEqual(result["result"]["structuredContent"]["count"], 3)

    def test_both_specialist_skills_are_packaged(self):
        skill_root = Path(__file__).parents[1] / "skills"
        for skill in ("test-failure-triage", "python-call-tracing"):
            content = (skill_root / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("Implicitly invoke", content)


if __name__ == "__main__":
    unittest.main()
