"""Bounded parser for supplied test-runner output; never executes tests."""
from __future__ import annotations

import re
from typing import Any

from . import core, memory

MAX_LOG_LENGTH = 30_000
MAX_FAILURES = 20
MAX_EXCERPT_LENGTH = 500
_ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_PYTEST_FAILURE = re.compile(r"^\s*(FAILED|ERROR)\s+(.+?)\s*$")
_UNITTEST_FAILURE = re.compile(r"^\s*(FAIL|ERROR):\s+(.+?)\s*$")
_JEST_FAILURE = re.compile(r"^\s*●\s+(.+?)\s*$")
_COUNT_PATTERN = re.compile(
    r"\b(\d+)\s+(failed|failure|failures|error|errors|passed|pass|skipped|xfailed|xpassed)\b",
    re.I,
)
_UNITTEST_COUNT_PATTERN = re.compile(r"\b(failures|errors)\s*=\s*(\d+)\b", re.I)
_TRACE_LINE = re.compile(r'^\s*File "([^"]+)", line (\d+)')

_NEXT_STEPS = {
    "assertion": "Compare the asserted contract with the actual value, then verify whether the implementation or test expectation is wrong.",
    "import_error": "Check the active environment, import path, and declared dependency before changing application code.",
    "syntax_error": "Inspect the reported file and line together with the configured language/runtime version.",
    "timeout": "Check for blocking work or unavailable dependencies, then reproduce with an explicit timeout.",
    "collection": "Inspect test discovery, fixtures, and import-time setup before interpreting downstream failures.",
    "runtime_error": "Trace the first application-owned frame and reproduce the smallest failing case.",
    "unclassified": "Inspect the complete failing test and first application-owned traceback frame; this parser cannot establish root cause.",
}


def _failure_kind(value: str) -> str:
    lowered = value.casefold()
    if "timeout" in lowered or "timed out" in lowered:
        return "timeout"
    if "syntaxerror" in lowered or "syntax error" in lowered:
        return "syntax_error"
    if any(token in lowered for token in ("collect", "fixture", "setup error")):
        return "collection"
    if any(token in lowered for token in ("importerror", "modulenotfounderror", "cannot find module")):
        return "import_error"
    if "assert" in lowered or (
        "expected" in lowered and ("actual" in lowered or "received" in lowered)
    ):
        return "assertion"
    if any(token in lowered for token in ("error", "exception", "traceback")):
        return "runtime_error"
    return "unclassified"


def _summary_counts(lines: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for line in lines:
        for match in _COUNT_PATTERN.finditer(line):
            name = match.group(2).casefold()
            if name in {"failed", "failure", "failures"}:
                name = "failed"
            elif name in {"error", "errors"}:
                name = "errors"
            elif name == "pass":
                name = "passed"
            counts[name] = max(counts.get(name, 0), int(match.group(1)))
        for match in _UNITTEST_COUNT_PATTERN.finditer(line):
            name = "failed" if match.group(1).casefold() == "failures" else "errors"
            counts[name] = max(counts.get(name, 0), int(match.group(2)))
    return counts


def _failure_record(status: str, heading: str, context: list[str]) -> dict[str, str]:
    clean_heading = heading.strip()
    summary = clean_heading
    if " - " in clean_heading:
        clean_heading, summary = clean_heading.split(" - ", 1)
    evidence = [line.strip() for line in context if line.strip()]
    trace_lines = [match.group(0).strip() for line in context if (match := _TRACE_LINE.match(line))]
    message_lines = [
        line for line in evidence
        if "Error" in line
        or "Exception" in line
        or any(token in line.casefold() for token in ("assert", "expected", "received"))
    ]
    message = summary if summary != clean_heading else (message_lines[-1] if message_lines else "")
    combined = " ".join((heading, *evidence))
    kind = _failure_kind(combined)
    excerpt = " | ".join((trace_lines[-2:] + message_lines[-2:])[-3:])
    return {
        "status": status.casefold(),
        "test": clean_heading[:MAX_EXCERPT_LENGTH],
        "kind": kind,
        "message": message[:MAX_EXCERPT_LENGTH],
        "traceback_excerpt": excerpt[:MAX_EXCERPT_LENGTH],
        "suggested_next_step": _NEXT_STEPS[kind],
    }


def triage_test_failures(
    output: str,
    format: str = "auto",
    max_failures: int = 10,
) -> dict[str, Any]:
    """Extract bounded failure summaries from pytest, unittest, Jest, or generic logs."""
    if not isinstance(output, str) or not output.strip():
        raise ValueError("output must be a non-empty string.")
    if len(output) > MAX_LOG_LENGTH:
        raise ValueError(f"output must be at most {MAX_LOG_LENGTH} characters.")
    if not isinstance(format, str) or format not in {"auto", "pytest", "unittest", "jest", "generic"}:
        raise ValueError("format must be auto, pytest, unittest, jest, or generic.")
    if type(max_failures) is not int or not 1 <= max_failures <= MAX_FAILURES:
        raise ValueError(f"max_failures must be an integer from 1 to {MAX_FAILURES}.")

    sanitized = memory.redact_secrets(_ANSI_ESCAPE.sub("", output))
    lines = sanitized.splitlines()
    detected_format = format
    if detected_format == "auto":
        if any(
            "short test summary info" in line.casefold()
            or line.lstrip().startswith(("FAILED", "ERROR"))
            and ("::" in line or "collecting" in line.casefold())
            for line in lines
        ):
            detected_format = "pytest"
        elif any(_UNITTEST_FAILURE.match(line) for line in lines):
            detected_format = "unittest"
        elif any(_JEST_FAILURE.match(line) for line in lines) or any("Tests:" in line and "failed" in line for line in lines):
            detected_format = "jest"
        else:
            detected_format = "generic"

    if detected_format == "pytest":
        summary_start = next(
            (i + 1 for i, line in enumerate(lines) if "short test summary info" in line.casefold()),
            0,
        )
        scan_lines = lines[summary_start:]
        matcher = _PYTEST_FAILURE
    elif detected_format == "unittest":
        scan_lines = lines
        matcher = _UNITTEST_FAILURE
    elif detected_format == "jest":
        scan_lines = lines
        matcher = _JEST_FAILURE
    else:
        scan_lines = lines
        matcher = re.compile(r"^\s*(FAILED|FAIL|ERROR)\s*:\s*(.+?)\s*$", re.I)

    failures: list[dict[str, str]] = []
    for index, line in enumerate(scan_lines):
        match = matcher.match(line)
        if not match:
            continue
        status = match.group(1) if detected_format != "jest" else "FAIL"
        heading = match.group(2) if detected_format != "jest" else match.group(1)
        if detected_format == "pytest" and heading.startswith("("):
            continue
        if detected_format == "generic" and heading.casefold().startswith(("(", "short test summary")):
            continue
        context: list[str] = []
        for following in scan_lines[index + 1:]:
            if matcher.match(following) or re.match(r"^\s*(?:Ran \d+ tests?|=+\s*\d+ (?:failed|passed))", following, re.I):
                break
            if following.strip():
                context.append(following)
            if len(context) >= 20:
                break
        failures.append(_failure_record(status, heading, context))
    failure_count = len(failures)
    failures = failures[:max_failures]

    counts = _summary_counts(lines)
    if detected_format == "unittest":
        ran = re.search(r"\bRan\s+(\d+)\s+tests?\b", sanitized)
        if ran:
            counts["tests_run"] = int(ran.group(1))
    result_status = "failed" if failure_count or counts.get("failed", 0) or counts.get("errors", 0) else "unknown"
    if result_status == "unknown" and (
        re.search(r"(?m)^\s*OK\s*$", sanitized)
        or counts.get("passed", 0) > 0
        or re.search(r"\b0\s+failed\b", sanitized, re.I)
    ):
        result_status = "passed"

    return {
        "format": detected_format,
        "result_status": result_status,
        "failures": failures,
        "failure_count": failure_count,
        "failures_truncated": failure_count > max_failures,
        "observed_counts": counts,
        "output_redacted": sanitized != _ANSI_ESCAPE.sub("", output),
        "summary": (
            f"Parsed {failure_count} failure record(s); test output is evidence, not proof of root cause."
            if failure_count else
            "No individual failure records were parsed; status is based only on explicit summary markers."
        ),
        "input_was_truncated": False,
        "network_accessed": False,
        "tests_executed": False,
    }


TOOL_FUNCTIONS = {"triage_test_failures": triage_test_failures}
TOOL_SCHEMAS = {
    "triage_test_failures": {
        "type": "object",
        "properties": {
            "output": {"type": "string", "maxLength": MAX_LOG_LENGTH},
            "format": {"type": "string", "enum": ["auto", "pytest", "unittest", "jest", "generic"]},
            "max_failures": {"type": "integer", "minimum": 1, "maximum": MAX_FAILURES},
        },
        "required": ["output"],
    }
}
TOOL_DESCRIPTIONS = {
    "triage_test_failures": "Parse supplied pytest, unittest, Jest or generic test output into bounded failure records, redacted excerpts and cautious next steps. Does not execute tests or prove root cause."
}


def list_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": name,
            "description": TOOL_DESCRIPTIONS[name],
            "inputSchema": TOOL_SCHEMAS[name],
        }
        for name in TOOL_FUNCTIONS
    ]


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown test-triage tool: {name}")
    return core._safe(TOOL_FUNCTIONS[name](**(arguments or {})))
