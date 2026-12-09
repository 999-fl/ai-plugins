from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from code_intelligence_mcp import quality_audit, server, skills


class QualityAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "sample.py").write_text(
            "def untyped(value):\n    return eval(value)\n\n"
            "def mutable(items=[]):\n    try:\n        return items\n    except:\n        return []\n",
            encoding="utf-8",
        )
        (self.root / "package.json").write_text(json.dumps({"scripts": {"test": "echo safe"}}), encoding="utf-8")
        (self.root / "tsconfig.json").write_text(json.dumps({"compilerOptions": {"strict": True}}), encoding="utf-8")
        (self.root / "settings.json").write_text('{"mode":"safe","mode":"unsafe"}', encoding="utf-8")
        (self.root / "README.md").write_text("[missing](missing.md)\n", encoding="utf-8")
        (self.root / "Dockerfile").write_text("FROM python:3.12-slim\nUSER app\n", encoding="utf-8")
        (self.root / "src" / "sample.js").write_text("element.innerHTML = input;\neval(input);\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_registry_has_100_plus_unique_tools_and_skills(self):
        tools = server.list_tools()
        names = [item["name"] for item in tools]
        self.assertGreaterEqual(len(names), 100)
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(skills.list_skills()), 100)

    def test_python_static_diagnostics(self):
        types = quality_audit.inspect_python_type_hints(str(self.root))
        self.assertTrue(any(row["function"] == "untyped" for row in types["items"]))
        dynamic = quality_audit.inspect_python_dynamic_execution(str(self.root))
        self.assertTrue(any(row["call"] == "eval" for row in dynamic["items"]))
        mutable = quality_audit.inspect_python_mutable_defaults(str(self.root))
        self.assertTrue(any(row["function"] == "mutable" for row in mutable["items"]))
        bare = quality_audit.inspect_python_exception_bare_handlers(str(self.root))
        self.assertEqual(bare["count"], 1)

    def test_frontend_and_configuration_diagnostics(self):
        js = quality_audit.inspect_javascript_dangerous_apis(str(self.root))
        self.assertGreaterEqual(js["count"], 2)
        duplicates = quality_audit.inspect_config_duplicate_keys(str(self.root))
        self.assertEqual(duplicates["count"], 1)
        scripts = quality_audit.inspect_npm_scripts(str(self.root))
        self.assertEqual(scripts["manifests"][0]["scripts"][0]["name"], "test")
        tsconfig = quality_audit.inspect_tsconfig(str(self.root))
        self.assertTrue(tsconfig["configs"][0]["strict"])

    def test_markdown_and_container_diagnostics(self):
        links = quality_audit.inspect_markdown_links(str(self.root))
        self.assertFalse(links["items"][0]["local_target_exists"])
        health = quality_audit.inspect_container_healthchecks(str(self.root))
        self.assertFalse(health["dockerfiles"][0]["healthcheck_present"])
        self.assertTrue(health["dockerfiles"][0]["user_directive_present"])

    def test_all_tools_have_descriptions_and_schemas(self):
        definitions = quality_audit.list_tools()
        self.assertEqual(len(definitions), len(quality_audit.FUNCTIONS))
        for tool in definitions:
            self.assertTrue(tool["description"])
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertIn("project_root", tool["inputSchema"]["properties"])
        self.assertIn("inspect_python_type_hints", {item["name"] for item in server.list_tools()})


if __name__ == "__main__":
    unittest.main()
