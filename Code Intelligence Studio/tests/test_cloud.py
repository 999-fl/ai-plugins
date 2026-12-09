import io
import json
import os
import stat
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from code_intelligence_mcp import cloud


class CloudSessionTests(unittest.TestCase):
    def test_signed_session_validation_and_expiry(self):
        secret = "s" * 40
        token = cloud.create_session(secret, now=100_000)
        self.assertTrue(cloud.verify_session(token, secret, now=100_001))
        self.assertFalse(cloud.verify_session(token, "x" * 40, now=100_001))
        self.assertFalse(cloud.verify_session(token, secret, now=100_000 + cloud.SESSION_TTL_SECONDS + 1))
        self.assertFalse(cloud.verify_session(token + "x", secret, now=100_001))
        self.assertFalse(cloud.verify_session(None, secret, now=100_001))


class CloudWorkspaceTests(unittest.TestCase):
    def make_archive(self, entries):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as archive:
            for name, content, mode in entries:
                info = zipfile.ZipInfo(name)
                if mode is not None:
                    info.external_attr = mode << 16
                archive.writestr(info, content)
        stream.seek(0)
        return stream

    def test_safe_extract_imports_code_and_skips_secret_and_vendor_paths(self):
        archive = self.make_archive([
            ("repo/", "", stat.S_IFDIR | 0o755),
            ("repo/src/main.py", "print('hello')", stat.S_IFREG | 0o644),
            ("repo/.env", "PASSWORD=not-for-cloud", stat.S_IFREG | 0o600),
            ("repo/node_modules/pkg/index.js", "ignored", stat.S_IFREG | 0o644),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "repo"
            result = cloud.safe_extract_zip(archive, destination)
            self.assertEqual(result["files_imported"], 1)
            self.assertTrue((destination / "src" / "main.py").is_file())
            self.assertFalse((destination / ".env").exists())
            self.assertFalse((destination / "node_modules").exists())

    def test_safe_extract_rejects_parent_traversal(self):
        archive = self.make_archive([("repo/../../outside.txt", "unsafe", stat.S_IFREG | 0o644)])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(HTTPException):
                cloud.safe_extract_zip(archive, Path(tmp) / "repo")

    def test_safe_extract_rejects_symlinks(self):
        archive = self.make_archive([("repo/link", "target", stat.S_IFLNK | 0o777)])
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(HTTPException):
                cloud.safe_extract_zip(archive, Path(tmp) / "repo")

    def test_cloud_tool_registry_exposes_full_toolset_and_workspace_paths(self):
        definitions = {tool["name"]: tool for tool in cloud._remote_tool_definitions()}
        self.assertEqual(cloud.DISABLED_REMOTE_TOOLS, frozenset())
        self.assertGreaterEqual(len(definitions), 56)
        for name in ("run_tests", "run_quality_check", "write_project_file", "inspect_project"):
            self.assertIn(name, definitions)
            schema = definitions[name]["inputSchema"]
            self.assertNotIn("project_root", schema["properties"])
            self.assertIn("workspace_id", schema["properties"])
            self.assertIn("workspace_id", schema["required"])

    def test_skill_registry_lists_and_reads_specialist_skills(self):
        from code_intelligence_mcp import skills
        entries = skills.list_skills()
        self.assertGreaterEqual(len(entries), 35)
        first = entries[0]
        loaded = skills.read_resource(first["uri"])
        self.assertEqual(loaded["mimeType"], "text/markdown")
        self.assertTrue(loaded["text"].strip())
        self.assertEqual(len(skills.list_prompts()), len(entries))
        self.assertIn("messages", skills.get_prompt(first["name"]))

    def test_workspace_id_is_resolved_to_private_imported_snapshot(self):
        workspace_id = uuid.uuid4().hex
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"CODE_INTELLIGENCE_DATA_DIR": tmp}):
            folder = cloud._workspace_dir() / workspace_id
            (folder / "repo").mkdir(parents=True)
            (folder / "repo" / "main.py").write_text("print('ok')", encoding="utf-8")
            (folder / "metadata.json").write_text(json.dumps({"workspace_id": workspace_id}), encoding="utf-8")
            result = cloud.invoke_remote_tool("inspect_project", {"workspace_id": workspace_id})
            self.assertEqual(result["file_count"], 1)
            with self.assertRaises(HTTPException):
                cloud.invoke_remote_tool("inspect_project", {"workspace_id": workspace_id, "project_root": tmp})

    def test_mcp_advertises_tools_resources_and_prompts(self):
        initialized = cloud._mcp_handle({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}})
        instructions = initialized["result"]["instructions"]
        self.assertIn("project-audit", instructions)
        self.assertIn("do not wait for the user to request or install", instructions)
        tools = cloud._mcp_handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        self.assertIn("run_tests", {item["name"] for item in tools["result"]["tools"]})
        resources = cloud._mcp_handle({"jsonrpc": "2.0", "id": 2, "method": "resources/list", "params": {}})
        self.assertGreaterEqual(len(resources["result"]["resources"]), 35)
        prompts = cloud._mcp_handle({"jsonrpc": "2.0", "id": 3, "method": "prompts/list", "params": {}})
        self.assertEqual(len(prompts["result"]["prompts"]), len(resources["result"]["resources"]))


class CloudHttpTests(unittest.TestCase):
    def test_http_login_and_mcp_requires_durable_oauth_state(self):
        env = {
            "APP_PASSWORD": "correct horse battery staple 123",
            "APP_SECRET": "a" * 48,
            "PUBLIC_ORIGIN": "https://cis.example.test",
            "COOKIE_SECURE": "0",
            "CODE_INTELLIGENCE_OAUTH_STATE_PERSISTENT": "false",
        }
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {**env, "CODE_INTELLIGENCE_DATA_DIR": tmp}, clear=False), TestClient(cloud.app) as client:
            self.assertEqual(client.get("/api/tools").status_code, 401)
            login = client.post("/api/login", json={"password": env["APP_PASSWORD"]})
            self.assertEqual(login.status_code, 200)
            self.assertEqual(client.get("/api/tools").status_code, 200)
            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertFalse(health.json()["mcp_enabled"])
            headers = {"Accept": "application/json, text/event-stream"}
            discovery = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                headers=headers,
            )
            self.assertEqual(discovery.status_code, 200)
            listed = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                headers=headers,
            )
            self.assertEqual(listed.status_code, 200)
            invocation = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "memory_stats", "arguments": {}}},
                headers=headers,
            )
            self.assertEqual(invocation.status_code, 503)
            self.assertIn("durable OAuth state", invocation.text)


if __name__ == "__main__":
    unittest.main()
