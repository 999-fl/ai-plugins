import unittest

from code_intelligence_mcp import failure_triage
from code_intelligence_mcp.server import handle


class TestFailureTriageTests(unittest.TestCase):
    def test_pytest_failure_summary_classifies_and_counts(self):
        output = """============================= short test summary info =============================
FAILED tests/test_api.py::test_retry_limit - AssertionError: expected 3, got 2
ERROR tests/test_db.py::test_connection - ImportError: No module named missing_driver
========================= 1 failed, 1 error, 4 passed in 1.2s =========================
"""
        result = failure_triage.triage_test_failures(output)
        self.assertEqual(result["format"], "pytest")
        self.assertEqual(result["result_status"], "failed")
        self.assertEqual(result["failure_count"], 2)
        self.assertEqual(result["failures"][0]["kind"], "assertion")
        self.assertEqual(result["failures"][1]["kind"], "import_error")
        self.assertEqual(result["observed_counts"]["passed"], 4)
        self.assertEqual(result["observed_counts"]["errors"], 1)

    def test_unittest_traceback_extracts_source_and_exception(self):
        output = """FAIL: test_contract (tests.test_api.ApiTests)
Traceback (most recent call last):
  File "/workspace/tests/test_api.py", line 14, in test_contract
    self.assertEqual(actual, expected)
AssertionError: 200 != 201

Ran 1 test in 0.01s

FAILED (failures=1)
"""
        result = failure_triage.triage_test_failures(output, format="unittest")
        self.assertEqual(result["failure_count"], 1)
        self.assertEqual(result["observed_counts"]["tests_run"], 1)
        self.assertEqual(result["failures"][0]["kind"], "assertion")
        self.assertIn("test_api.py", result["failures"][0]["traceback_excerpt"])
        self.assertIn("AssertionError", result["failures"][0]["message"])

    def test_pytest_collection_error_is_not_misreported_as_unknown(self):
        result = failure_triage.triage_test_failures(
            "ERROR collecting tests/test_import.py\nImportError: missing package\n"
        )
        self.assertEqual(result["format"], "pytest")
        self.assertEqual(result["failures"][0]["kind"], "collection")

    def test_jest_and_generic_logs_are_bounded_and_do_not_execute(self):
        output = """FAIL src/widget.test.js
  ● renders its error state
    Expected: "ready"
    Received: "loading"
Tests: 1 failed, 6 passed, 7 total
"""
        result = failure_triage.triage_test_failures(output)
        self.assertEqual(result["format"], "jest")
        self.assertEqual(result["failure_count"], 1)
        self.assertEqual(result["failures"][0]["kind"], "assertion")
        self.assertFalse(result["tests_executed"])
        self.assertFalse(result["network_accessed"])

        passed = failure_triage.triage_test_failures("Ran 2 tests in 0.1s\n\nOK\n")
        self.assertEqual(passed["result_status"], "passed")
        self.assertEqual(passed["failures"], [])

    def test_credentials_are_redacted_and_input_is_bounded(self):
        token = "ghp_abcdefghijklmnopqrstuvwxyz012345"
        result = failure_triage.triage_test_failures(
            f"FAILED tests/test_auth.py::test_auth - AssertionError: token={token}"
        )
        self.assertTrue(result["output_redacted"])
        self.assertNotIn(token, str(result))
        with self.assertRaisesRegex(ValueError, "at most"):
            failure_triage.triage_test_failures("x" * (failure_triage.MAX_LOG_LENGTH + 1))
        with self.assertRaisesRegex(ValueError, "max_failures"):
            failure_triage.triage_test_failures("FAIL: test_x", format="unittest", max_failures=21)

    def test_failure_result_limit_and_tool_registration(self):
        output = "\n".join(f"FAIL: test_{index}" for index in range(5))
        result = failure_triage.triage_test_failures(output, format="unittest", max_failures=2)
        self.assertEqual(result["failure_count"], 5)
        self.assertEqual(len(result["failures"]), 2)
        self.assertTrue(result["failures_truncated"])

        listing = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        tools = listing["result"]["tools"]
        self.assertEqual(len(tools), 108)
        self.assertIn("triage_test_failures", {tool["name"] for tool in tools})
        called = handle(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "triage_test_failures",
                    "arguments": {"output": "FAIL: test_sample"},
                },
            }
        )
        self.assertFalse(called["result"]["isError"])
        self.assertEqual(called["result"]["structuredContent"]["failure_count"], 1)


if __name__ == "__main__":
    unittest.main()
