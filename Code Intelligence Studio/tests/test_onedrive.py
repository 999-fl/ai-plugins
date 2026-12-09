import unittest

from code_intelligence_mcp import onedrive


class OneDriveProviderTests(unittest.TestCase):
    def test_encrypted_refresh_state_round_trip_and_authentication(self):
        store = object.__new__(onedrive.OneDriveAppFolder)
        store.secret = "s" * 48
        encrypted = store._encrypt("refresh-token-secret")
        self.assertNotIn(b"refresh-token-secret", encrypted)
        self.assertEqual(store._decrypt(encrypted), "refresh-token-secret")
        other = object.__new__(onedrive.OneDriveAppFolder)
        other.secret = "x" * 48
        with self.assertRaises(onedrive.OneDriveError):
            other._decrypt(encrypted)

    def test_path_validation_blocks_traversal_and_absolute_paths(self):
        for value in ("../secret", "/absolute", "a/../../b", "a\\b", ".hidden"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                onedrive._safe_path(value)
        self.assertEqual(onedrive._safe_path("projects/demo/context.json"), "projects/demo/context.json")

    def test_tools_are_registered_with_bounded_schemas(self):
        names = {tool["name"] for tool in onedrive.list_tools()}
        self.assertEqual(names, set(onedrive.TOOL_FUNCTIONS))
        self.assertEqual(len(names), 6)
        for tool in onedrive.list_tools():
            self.assertTrue(tool["description"])
            self.assertEqual(tool["inputSchema"]["type"], "object")
        self.assertIn("expected_etag", onedrive.TOOL_SCHEMAS["onedrive_write_file"])

    def test_encrypted_sqlite_round_trip_to_remote_file(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        remote = {}
        store = object.__new__(onedrive.OneDriveAppFolder)
        store.secret = "s" * 48

        def read_file(path):
            if path not in remote:
                raise onedrive.OneDriveError("Microsoft Graph request failed with HTTP 404.")
            return remote[path]

        def write_file(path, content, **kwargs):
            remote[path] = content
            return {"saved": True}

        with tempfile.TemporaryDirectory() as tmp, patch.object(store, "read_file", side_effect=read_file), patch.object(store, "write_file", side_effect=write_file):
            local = Path(tmp, "memory.sqlite3")
            connection = store.open_sqlite("memory/test.sqlite3.enc", local, "test-database")
            connection.execute("CREATE TABLE sample (value TEXT)")
            connection.execute("INSERT INTO sample VALUES (?)", ("durable",))
            connection.close()
            self.assertIn("memory/test.sqlite3.enc", remote)
            self.assertNotIn(b"durable", remote["memory/test.sqlite3.enc"])
            restored = store.open_sqlite("memory/test.sqlite3.enc", local, "test-database")
            self.assertEqual(restored.execute("SELECT value FROM sample").fetchone()[0], "durable")
            restored.close()

    def test_cold_start_bootstraps_then_uses_rotated_refresh_token(self):
        from unittest.mock import Mock, call
        import threading
        import time

        store = object.__new__(onedrive.OneDriveAppFolder)
        store._token_lock = threading.Lock()
        store._access_token = ""
        store._access_expiry = 0
        store._refresh_token = ""
        store.bootstrap = "bootstrap"
        store._refresh = Mock(side_effect=[
            {"access_token": "bootstrap-access", "refresh_token": "bootstrap-rotated", "expires_in": 3600},
            {"access_token": "saved-access", "refresh_token": "saved-rotated", "expires_in": 3600},
            {"access_token": "next-access", "refresh_token": "next-rotated", "expires_in": 3600},
        ])
        store._load_saved_refresh = Mock(return_value="saved-refresh")
        store._save_refresh = Mock()

        first = store.access_token()
        second = store.access_token(force_refresh=True)
        self.assertEqual(first, "saved-access")
        self.assertEqual(second, "next-access")
        self.assertEqual(store._refresh.call_args_list, [call("bootstrap"), call("saved-refresh"), call("saved-rotated")])
        self.assertEqual(store._refresh_token, "next-rotated")

    def test_missing_credentials_fail_closed(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {}, clear=True), self.assertRaises(onedrive.OneDriveError):
            onedrive.OneDriveAppFolder()


if __name__ == "__main__":
    unittest.main()
