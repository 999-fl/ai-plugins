import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from code_intelligence_mcp import cloud, onedrive


class FakeOneDrive:
    def __init__(self):
        self.files = {}

    def ensure_folder(self, path):
        return {"folder": path}

    def encrypt_blob(self, content, purpose):
        return ("enc:" + purpose + ":").encode() + content

    def decrypt_blob(self, content, purpose):
        prefix = ("enc:" + purpose + ":").encode()
        if not content.startswith(prefix):
            raise ValueError("bad test encryption")
        return content[len(prefix):]

    def write_file(self, path, content, **kwargs):
        self.files[path] = content
        return {"saved": True}

    def read_file(self, path):
        if path not in self.files:
            raise onedrive.OneDriveError("Microsoft Graph request failed with HTTP 404.")
        return self.files[path]

    def list_folder(self, path=""):
        prefix = path.rstrip("/") + "/" if path else ""
        names = set()
        for key in self.files:
            if key.startswith(prefix):
                remainder = key[len(prefix):]
                if "/" in remainder:
                    names.add(remainder.split("/", 1)[0])
        return {"items": [{"name": name, "is_folder": True} for name in sorted(names)]}


class WorkspacePersistenceTests(unittest.TestCase):
    def test_workspace_snapshot_round_trip_and_remote_listing(self):
        workspace_id = "a" * 32
        metadata = {"workspace_id": workspace_id, "full_name": "owner/repo", "created_at": "2026-12-09T00:00:00Z"}
        fake = FakeOneDrive()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp, "workspaces")
            folder = base / workspace_id
            (folder / "repo" / "src").mkdir(parents=True)
            (folder / "repo" / "src" / "main.py").write_text("print('persisted')\n", encoding="utf-8")
            (folder / "metadata.json").write_text(__import__("json").dumps(metadata), encoding="utf-8")
            with patch.dict("os.environ", {"ONEDRIVE_CLIENT_ID": "client", "ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN": "refresh"}, clear=False), patch.object(
                cloud, "_workspace_dir", return_value=base
            ), patch.object(onedrive, "_client", return_value=fake):
                cloud._persist_workspace(workspace_id, folder, metadata)
                self.assertIn(f"projects/{workspace_id}/workspace.zip.enc", fake.files)
                self.assertIn(f"projects/{workspace_id}/metadata.json.enc", fake.files)
                import shutil
                shutil.rmtree(folder)
                restored = cloud._workspace_path(workspace_id)
                self.assertEqual((restored / "src" / "main.py").read_text(encoding="utf-8"), "print('persisted')\n")
                self.assertEqual(cloud._workspace_metadata(workspace_id)["full_name"], "owner/repo")
                import shutil
                shutil.rmtree(base / workspace_id)
                listed = cloud.list_workspaces()
                self.assertEqual(listed[0]["workspace_id"], workspace_id)


if __name__ == "__main__":
    unittest.main()
