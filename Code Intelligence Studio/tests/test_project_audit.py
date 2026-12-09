from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from code_intelligence_mcp import project_audit, server, skills


class ProjectAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "src" / "a.py").write_text(
            "from . import b\n__all__ = ['public_fn']\ndef public_fn():\n    pass\n# TODO: implement\n",
            encoding="utf-8",
        )
        (self.root / "src" / "b.py").write_text(
            "from . import a\nclass PublicType:\n    pass\n",
            encoding="utf-8",
        )
        (self.root / "tests" / "test_a.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
        (self.root / ".env.example").write_text("API_KEY=do-not-return-this-value\nPORT=8080\n", encoding="utf-8")
        (self.root / "Dockerfile").write_text("FROM python:3.12-slim\nUSER app\nCMD python app.py\n", encoding="utf-8")
        (self.root / "compose.yaml").write_text("services:\n  api:\n    image: example\n  worker:\n    image: example\n", encoding="utf-8")
        (self.root / ".github" / "workflows").mkdir(parents=True)
        (self.root / ".github" / "workflows" / "ci.yml").write_text(
            "jobs:\n  lint:\n    runs-on: ubuntu-latest\n  test:\n    runs-on: ubuntu-latest\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_new_tools_are_registered(self):
        names = {item["name"] for item in project_audit.list_tools()}
        self.assertGreaterEqual(len(names), 20)
        self.assertIn("project_tree", names)
        self.assertIn("detect_python_import_cycles", names)
        self.assertIn("inspect_api_routes", names)

    def test_environment_template_never_returns_values(self):
        result = project_audit.inspect_env_templates(str(self.root))
        serialized = str(result)
        self.assertIn("API_KEY", serialized)
        self.assertNotIn("do-not-return-this-value", serialized)
        self.assertFalse(result["templates"][0]["values_read"])

    def test_todo_and_test_layout(self):
        todos = project_audit.find_todos(str(self.root))
        self.assertEqual(todos["count"], 1)
        layout = project_audit.inspect_test_layout(str(self.root))
        self.assertTrue(any(row["path"] == "tests/test_a.py" for row in layout["files"]))

    def test_python_imports_exports_and_cycles(self):
        imports = project_audit.inspect_python_imports("src/a.py", str(self.root))
        self.assertTrue(imports["parsed"])
        self.assertEqual(imports["count"], 1)
        exports = project_audit.inspect_python_exports("src/a.py", str(self.root))
        self.assertEqual(exports["declared_all"], ["public_fn"])
        cycles = project_audit.detect_python_import_cycles(str(self.root))
        self.assertGreaterEqual(cycles["count"], 1)

    def test_docker_compose_and_ci_metadata(self):
        docker = project_audit.inspect_docker_config(str(self.root))
        self.assertEqual(docker["count"], 1)
        compose = project_audit.inspect_compose_files(str(self.root))
        self.assertEqual(compose["compose_files"][0]["services"], ["api", "worker"])
        jobs = project_audit.inspect_ci_jobs(str(self.root))
        self.assertEqual(jobs["workflows"][0]["jobs"], ["lint", "test"])

    def test_complete_registry_has_unique_tools_and_discoverable_skills(self):
        tools = server.list_tools()
        names = [item["name"] for item in tools]
        self.assertGreaterEqual(len(names), 100)
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(skills.list_skills()), 100)
        self.assertIn("project-audit", {item["name"] for item in skills.list_skills()})

    def test_specialist_skill_bodies_are_distinct_and_actionable(self):
        entries = skills.list_skills()
        bodies = [skills.get_skill(item["name"])["content"] for item in entries]
        self.assertGreaterEqual(len(entries), 100)
        self.assertEqual(len(bodies), len(set(bodies)))
        self.assertFalse(any(
            "Use this specialist workflow when a task materially involves" in body
            for body in bodies
        ))
        specialist_names = ["accessibility-engineering","android-application-architecture","api-design-review","api-performance-review","application-configuration-review","application-logging-review","application-security-architecture","architecture-decision-records","async-concurrency-review","authentication-authorization-review","backup-recovery-engineering","build-system-engineering","cache-design-review","cis-onboarding","cloud-cost-engineering","cloud-deployment-review","code-generation-quality","database-index-review","database-transaction-design","dependency-upgrade-planning","desktop-application-security","event-driven-architecture","feature-flag-engineering","file-upload-security","frontend-state-management","git-branching-release-workflow","github-actions-engineering","graphql-api-review","http-protocol-debugging","incident-postmortem","integration-contract-testing","ios-application-architecture","javascript-module-architecture","kubernetes-security-review","latency-budget-design","legacy-code-modernization","linux-service-hardening","mobile-offline-first-design","network-boundary-review","oauth-protocol-review","observability-engineering","open-source-license-review","package-publishing-engineering","performance-benchmark-design","privacy-data-minimization","python-api-design","python-packaging-review","rate-limit-design","release-artifact-verification","repository-migration-planning","resilience-chaos-testing","rest-api-security","supply-chain-provenance","system-design-interview","test-data-management","test-flakiness-investigation","threat-modeling-workshop","typescript-type-system-review","ui-form-validation","web-performance-audit","webhook-security"]
        for name in specialist_names:
            body = skills.get_skill(name)["content"]
            self.assertTrue("## Verification" in body or "## Verification matrix" in body, name)
            self.assertTrue("## Deliverables" in body or "## Required handoff" in body, name)


    def test_tool_dispatch_and_project_metrics(self):
        metrics = project_audit.call_tool("project_metrics", {"project_root": str(self.root)})
        self.assertGreater(metrics["source_files"], 0)
        with self.assertRaises(ValueError):
            project_audit.call_tool("unknown_project_audit_tool", {})


if __name__ == "__main__":
    unittest.main()
