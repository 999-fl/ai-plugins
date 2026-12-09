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

    def test_missing_credentials_fail_closed(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {}, clear=True), self.assertRaises(onedrive.OneDriveError):
            onedrive.OneDriveAppFolder()


if __name__ == "__main__":
    unittest.main()
