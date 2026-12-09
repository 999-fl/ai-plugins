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

    def test_cloud_tool_registry_removes_execution_and_root_paths(self):
        definitions = {tool["name"]: tool for tool in cloud._remote_tool_definitions()}
        self.assertTrue(cloud.DISABLED_REMOTE_TOOLS.isdisjoint(definitions))
        schema = definitions["inspect_project"]["inputSchema"]
        self.assertNotIn("project_root", schema["properties"])
        self.assertIn("workspace_id", schema["properties"])
        self.assertIn("workspace_id", schema["required"])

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

    def test_disabled_execution_tool_is_rejected(self):
        with self.assertRaises(HTTPException):
            cloud.invoke_remote_tool("run_tests", {"command": "python -m unittest"})


class CloudHttpTests(unittest.TestCase):
    def test_http_login_and_mcp_bearer_authentication(self):
        secret = "a" * 48
        token = "b" * 48
        env = {
            "APP_PASSWORD": "correct horse battery staple 123",
            "APP_SECRET": secret,
            "MCP_ACCESS_TOKEN": token,
            "COOKIE_SECURE": "0",
        }
        with patch.dict(os.environ, env, clear=False), TestClient(cloud.app) as client:
            self.assertEqual(client.get("/api/tools").status_code, 401)
            login = client.post("/api/login", json={"password": env["APP_PASSWORD"]})
            self.assertEqual(login.status_code, 200)
            self.assertEqual(client.get("/api/tools").status_code, 200)
            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "ok")
            unauthenticated = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                headers={"Accept": "application/json, text/event-stream"},
            )
            self.assertEqual(unauthenticated.status_code, 401)
            mcp = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                headers={"Authorization": "Bearer " + token, "Accept": "application/json, text/event-stream"},
            )
            self.assertEqual(mcp.status_code, 200)
            self.assertEqual(mcp.json()["result"]["protocolVersion"], "2025-11-25")


if __name__ == "__main__":
    unittest.main()
