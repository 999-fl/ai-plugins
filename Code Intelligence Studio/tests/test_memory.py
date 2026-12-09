import json
import os
import sqlite3
import tempfile
from contextlib import closing
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from code_intelligence_mcp import advanced, core, memory, orchestration, project_audit, quality_audit, onedrive
from code_intelligence_mcp import extended
from code_intelligence_mcp.server import handle, list_tools


LEGACY_TOOL_NAMES = {
    "analyze_code", "analyze_complexity", "check_code_secrets", "check_toolchain",
    "compare_approaches", "create_test_plan", "explain_error", "find_symbols",
    "inspect_api_surface", "inspect_change_impact", "inspect_ci_security",
    "inspect_ci_workflows", "inspect_config_surface", "inspect_coverage_report",
    "inspect_dead_code_candidates", "inspect_dependencies", "inspect_dependency_risk",
    "inspect_docker_security", "inspect_docs_links", "inspect_duplicate_blocks",
    "inspect_environment_contract", "inspect_error_handling", "inspect_file_history",
    "inspect_git_changes", "inspect_git_history", "inspect_i18n_parity",
    "inspect_json_toml", "inspect_large_files", "inspect_lockfile_alignment",
    "inspect_migration_inventory", "inspect_package_scripts", "inspect_project",
    "inspect_project_guidance", "inspect_project_health", "inspect_python_import_graph",
    "inspect_release_readiness", "inspect_sql_migrations", "inspect_test_inventory",
    "inspect_test_quality", "inspect_todo_debt", "inspect_tree", "inspect_web_accessibility",
    "read_project_file", "read_project_files", "review_code", "run_quality_check",
    "run_tests", "search_project", "write_project_file",
}


class PersistentMemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name, "memory.sqlite3")
        self.store = memory.MemoryStore(self.database)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_search_and_restart_persistence(self):
        saved = self.store.save(
            "The API client retries twice after a timeout.",
            category="decision",
            project="atlas",
            importance=4,
            source="verified integration test",
        )
        restarted = memory.MemoryStore(self.database)
        result = restarted.search("API retries timeout", project="atlas")
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["memories"][0]["memory_id"], saved["memory_id"])
        self.assertEqual(result["memories"][0]["category"], "decision")
        self.assertEqual(result["memories"][0]["source"], "verified integration test")
        self.assertTrue(self.database.is_file())

    def test_duplicate_detection_and_explicit_update(self):
        first = self.store.save(
            "Use SQLite for local memory.", project="atlas", source="verified test"
        )
        duplicate = self.store.save("  USE   SQLite for local memory. ", project="atlas")
        self.assertEqual(first["memory_id"], duplicate["memory_id"])
        self.assertTrue(duplicate["duplicate_updated"])
        self.assertEqual(self.store.stats()["total_memories"], 1)
        self.assertEqual(self.store.list()["memories"][0]["source"], "verified test")

        updated = self.store.save(
            "SQLite memory is encrypted at rest.",
            category="correction",
            project="atlas",
            memory_id=first["memory_id"],
        )
        self.assertFalse(updated["created"])
        self.assertEqual(self.store.stats()["total_memories"], 1)
        self.assertEqual(
            self.store.search("encrypted", project="atlas")["memories"][0]["category"],
            "correction",
        )

    def test_concurrent_duplicate_saves_remain_deduplicated(self):
        def save_once(_):
            return memory.MemoryStore(self.database).save(
                "Concurrent SQLite writes share one fact.", project="atlas"
            )

        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(save_once, range(8)))
        self.assertEqual(len({result["memory_id"] for result in results}), 1)
        self.assertEqual(memory.MemoryStore(self.database).stats()["total_memories"], 1)

    def test_project_matching_and_global_memories(self):
        target = self.store.save("PostgreSQL connection pool is capped at eight.", project="atlas")
        self.store.save("PostgreSQL connection pool is capped at twenty.", project="borealis")
        global_memory = self.store.save("PostgreSQL pools should have an explicit cap.")
        results = self.store.search("PostgreSQL connection pool cap", project="atlas")
        ids = {item["memory_id"] for item in results["memories"]}
        self.assertIn(target["memory_id"], ids)
        self.assertIn(global_memory["memory_id"], ids)
        self.assertEqual(len(ids), 2)

    def test_search_ranking_prioritises_corrections_and_project_match(self):
        self.store.save(
            "The cache invalidation rule is event driven.",
            category="fact",
            project="other",
            importance=5,
        )
        correction = self.store.save(
            "Correction: cache invalidation is version driven.",
            category="correction",
            project="atlas",
            importance=1,
        )
        result = self.store.search("cache invalidation", project="atlas")
        self.assertEqual(result["memories"][0]["memory_id"], correction["memory_id"])

    def test_redacts_credentials_before_database_persistence(self):
        token = "ghp_abcdefghijklmnopqrstuvwxyz012345"
        password = "password=not-for-persistence-123"
        generic_token = "token=another-secret-value"
        aws_secret = "aws_secret_access_key=credential-secret-value"
        cookie = "Cookie: sessionid=private-session-value"
        private_key = "-----BEGIN PRIVATE KEY-----\nprivate-key-material\n-----END PRIVATE KEY-----"
        value = f"{token}\n{password}\n{generic_token}\n{aws_secret}\n{cookie}\n{private_key}"
        result = self.store.save(value, source="access_token=other-secret-value")
        self.assertTrue(result["redactions_applied"])
        listed = self.store.list()["memories"][0]
        persisted = self.database.read_bytes()
        for secret in (token, "not-for-persistence-123", "another-secret-value",
                       "credential-secret-value", "private-session-value",
                       "private-key-material", "other-secret-value"):
            self.assertNotIn(secret, listed["content"])
            self.assertNotIn(secret.encode(), persisted)
        self.assertIn("[REDACTED", listed["content"])

    def test_delete_only_selected_memory(self):
        first = self.store.save("Keep the API timeout configurable.")
        second = self.store.save("Keep the API retry budget configurable.")
        result = self.store.delete(first["memory_id"])
        self.assertTrue(result["deleted"])
        remaining = self.store.list()
        self.assertEqual([item["memory_id"] for item in remaining["memories"]], [second["memory_id"]])
        with self.assertRaisesRegex(ValueError, "does not exist"):
            self.store.delete(first["memory_id"])

    def test_database_initialization_migrates_v1_schema(self):
        legacy_path = Path(self.tmp.name, "legacy.sqlite3")
        with closing(sqlite3.connect(legacy_path)) as connection:
            connection.execute(
                """
                CREATE TABLE memories (
                    id TEXT PRIMARY KEY, content TEXT NOT NULL, category TEXT NOT NULL,
                    project TEXT, importance INTEGER NOT NULL, source TEXT,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("legacy-id", "Keep migration history.", "lesson", None, 3, None, "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
            )
            connection.execute("PRAGMA user_version = 1")
            connection.commit()
        migrated = memory.MemoryStore(legacy_path)
        result = migrated.search("migration history")
        self.assertEqual(result["memories"][0]["memory_id"], "legacy-id")
        with closing(sqlite3.connect(legacy_path)) as connection:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], memory.SCHEMA_VERSION)
            columns = {row[1] for row in connection.execute("PRAGMA table_info(memories)")}
        self.assertIn("content_hash", columns)

    def test_new_database_initializes_and_reports_unencrypted_storage(self):
        stats = self.store.stats()
        self.assertEqual(stats["total_memories"], 0)
        self.assertEqual(stats["schema_version"], memory.SCHEMA_VERSION)
        self.assertFalse(stats["encrypted"])
        self.assertTrue(Path(stats["database_path"]).is_file())
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], memory.SCHEMA_VERSION)

    def test_default_database_location_override_and_xdg(self):
        with patch.dict(os.environ, {"CODE_INTELLIGENCE_MEMORY_DB": str(self.database)}):
            self.assertEqual(memory.default_database_path(), self.database.absolute())
        with patch.dict(os.environ, {"XDG_DATA_HOME": self.tmp.name}, clear=True), patch.object(
            memory.platform, "system", return_value="Linux"
        ):
            self.assertEqual(
                memory.default_database_path(),
                Path(self.tmp.name, "CodeIntelligenceStudio", "memory.sqlite3"),
            )
        with patch.dict(os.environ, {"LOCALAPPDATA": self.tmp.name}, clear=True), patch.object(
            memory.platform, "system", return_value="Windows"
        ):
            self.assertEqual(
                memory.default_database_path(),
                Path(self.tmp.name, "CodeIntelligenceStudio", "memory.sqlite3"),
            )

    @unittest.skipIf(os.name == "nt", "POSIX file modes are not available on Windows")
    def test_default_database_and_directory_have_restrictive_modes(self):
        with patch.dict(os.environ, {"XDG_DATA_HOME": self.tmp.name}, clear=True), patch.object(
            memory.platform, "system", return_value="Linux"
        ):
            store = memory.MemoryStore()
            store.stats()
        self.assertEqual(store.database_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(store.database_path.parent.stat().st_mode & 0o777, 0o700)

    def test_cloud_memory_uses_encrypted_onedrive_sqlite(self):
        remote = {}
        provider = object.__new__(onedrive.OneDriveAppFolder)
        provider.secret = "s" * 48

        def read_file(path):
            if path not in remote:
                raise onedrive.OneDriveError("Microsoft Graph request failed with HTTP 404.")
            return provider.decrypt_blob(remote[path], "memory-database-v1")

        def write_file(path, content, **kwargs):
            remote[path] = content
            return {"saved": True}

        with patch.dict(os.environ, {
            "CODE_INTELLIGENCE_MEMORY_DB": str(Path(self.tmp.name, "cloud-memory.sqlite3")),
            "ONEDRIVE_CLIENT_ID": "test-client",
            "ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN": "test-bootstrap",
        }, clear=False), patch.object(provider, "read_file", side_effect=read_file), patch.object(
            provider, "write_file", side_effect=write_file
        ), patch.object(provider, "list_folder", return_value={
            "items": [{"name": "memory.sqlite3.enc", "size": 512}]
        }), patch.object(onedrive, "_client", return_value=provider):
            saved = memory.MemoryStore().save("Cloud memory persists through OneDrive.", project="atlas")
            restored = memory.MemoryStore().search("Cloud memory persists", project="atlas")
            stats = memory.MemoryStore().stats()
        self.assertEqual(restored["count"], 1)
        self.assertEqual(restored["memories"][0]["memory_id"], saved["memory_id"])
        self.assertTrue(stats["encrypted"])
        self.assertIn("OneDrive", stats["database_path"])
        self.assertIn("memory/memory.sqlite3.enc", remote)
        self.assertNotIn(b"Cloud memory persists", remote["memory/memory.sqlite3.enc"])

    def test_mcp_registers_all_tool_packs_and_memory_tools(self):
        self.assertEqual(len(LEGACY_TOOL_NAMES), 49)
        listed = list_tools()
        names = {tool["name"] for tool in listed}
        self.assertTrue(LEGACY_TOOL_NAMES.issubset(names))
        self.assertEqual(
            names - LEGACY_TOOL_NAMES,
            set(memory.TOOL_FUNCTIONS) | {"triage_test_failures", "find_python_callers"} | set(project_audit.FUNCTIONS) | set(quality_audit.FUNCTIONS) | set(onedrive.TOOL_FUNCTIONS),
        )
        self.assertEqual(len(names), 114)
        self.assertEqual(len(core.list_tools()), 12)
        self.assertEqual(len(extended.EXTRA_FUNCTIONS), 8)
        self.assertEqual(len(advanced.list_tools()), 17)
        self.assertEqual(len(orchestration.list_tools()), 12)
        self.assertEqual(set(memory.TOOL_SCHEMAS), set(memory.TOOL_FUNCTIONS))
        self.assertTrue(all(tool["inputSchema"]["type"] == "object" for tool in memory.list_tools()))

    def test_json_rpc_memory_tool_round_trip(self):
        with patch.dict(os.environ, {"CODE_INTELLIGENCE_MEMORY_DB": str(self.database)}):
            save_response = handle(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "memory_save",
                        "arguments": {"content": "The release uses a stable schema.", "project": "atlas"},
                    },
                }
            )
            search_response = handle(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "memory_search",
                        "arguments": {"query": "stable schema", "project": "atlas"},
                    },
                }
            )
        self.assertFalse(save_response["result"]["isError"])
        structured = search_response["result"]["structuredContent"]
        self.assertEqual(structured["count"], 1)
        self.assertIn("stable schema", json.dumps(structured))

    def test_inputs_and_outputs_are_bounded(self):
        with self.assertRaisesRegex(ValueError, "at most"):
            self.store.save("x" * (memory.MAX_CONTENT_LENGTH + 1))
        with self.assertRaisesRegex(ValueError, "limit"):
            self.store.search("test", limit=memory.MAX_SEARCH_RESULTS + 1)
        saved = self.store.save("Durable " + ("evidence " * 200))
        result = self.store.list(limit=1)
        self.assertEqual(result["count"], 1)
        self.assertTrue(result["memories"][0]["truncated"])
        self.assertEqual(saved["memory_id"], result["memories"][0]["memory_id"])


if __name__ == "__main__":
    unittest.main()
