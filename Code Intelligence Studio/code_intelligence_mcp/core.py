"""Local, read-only code intelligence operations."""

from __future__ import annotations

import ast
import json
import os
import re
import shlex
import subprocess
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

MAX_FILE_BYTES = 1_000_000
MAX_TREE_FILES = 5_000
SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache", "dist", "build"}
EXTENSIONS = {
    ".py": "Python", ".pyi": "Python", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".cjs": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".c": "C", ".h": "C/C++",
    ".cc": "C++", ".cpp": "C++", ".hpp": "C++", ".cs": "C#", ".rb": "Ruby",
    ".php": "PHP", ".swift": "Swift", ".kt": "Kotlin",
}

# Values are captured only to redact them; they are never included in findings.
SECRET_PATTERNS = [
    re.compile(r"(?i)\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"(?i)\b(gh[pousr]_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{20,})\b"),
    re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)\b(\s*[:=]\s*['\"]?)([^'\"\s,;]{6,})"),
    re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]{12,}"),
]


def redact(text: str) -> str:
    for pattern in SECRET_PATTERNS:
        if pattern.groups == 3:
            text = pattern.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", text)
        elif pattern.groups == 2:
            text = pattern.sub(lambda m: f"{m.group(1)}[REDACTED]", text)
        else:
            text = pattern.sub("[REDACTED]", text)
    return text


def _safe(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {k: _safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_safe(v) for v in value]
    return value


def _root(value: str | None = None) -> Path:
    raw = value or os.environ.get("CODE_INTELLIGENCE_PROJECT_ROOT")
    if not raw:
        raise ValueError("project_root is required (or set CODE_INTELLIGENCE_PROJECT_ROOT).")
    root = Path(raw).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("project_root must be an existing directory.")
    return root


def _resolve_file(root: Path, relative_path: str) -> Path:
    if not relative_path or Path(relative_path).is_absolute():
        raise ValueError("path must be a non-empty relative path.")
    if any(part == ".." for part in relative_path.replace("\\", "/").split("/")):
        raise ValueError("path traversal components are not allowed.")
    candidate = (root / relative_path).resolve(strict=True)
    if not candidate.is_relative_to(root):
        raise ValueError("path escapes the configured project root.")
    if not candidate.is_file():
        raise ValueError("path must refer to a regular file.")
    if candidate.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"file exceeds the {MAX_FILE_BYTES}-byte read limit.")
    return candidate


def _walk(root: Path):
    seen = 0
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (Path(current) / d).is_symlink())
        for name in sorted(files):
            path = Path(current) / name
            if path.is_symlink():
                continue
            seen += 1
            if seen > MAX_TREE_FILES:
                raise ValueError(f"project exceeds the {MAX_TREE_FILES}-file inspection limit.")
            yield path


def _read_text(path: Path) -> str:
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"file exceeds the {MAX_FILE_BYTES}-byte analysis limit.")
    return path.read_text(encoding="utf-8", errors="replace")


def _finding(severity: str, title: str, evidence: str, fix: str, line: int | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"severity": severity, "title": title, "evidence": redact(evidence[:240]), "suggested_fix": fix}
    if line is not None:
        result["line"] = line
    return result


def _analyze(text: str, language: str, limit: int = 100) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    supported = language in {"Python", "JavaScript", "TypeScript", "Go", "Rust", "Java", "C", "C/C++", "C++", "C#", "Ruby", "PHP", "Swift", "Kotlin"}

    def add(severity: str, title: str, line_text: str, fix: str, line: int) -> None:
        findings.append(_finding(severity, title, line_text.strip(), fix, line))

    if not supported:
        return {"analysis_performed": False, "language": language or "Unknown",
                "message": "Unsupported language; no code analysis was performed.", "findings": []}

    lines = text.splitlines()
    if language == "Python":
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            return {"analysis_performed": False, "language": language,
                    "message": f"Python syntax error at line {exc.lineno or '?'}: {exc.msg}", "findings": []}
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                add("medium", "Bare exception handler", lines[node.lineno - 1], "Catch specific exception types and handle or re-raise them.", node.lineno)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                add("high", f"Dynamic code execution via {node.func.id}", lines[node.lineno - 1], "Avoid evaluating dynamic strings; use a constrained parser or explicit dispatch.", node.lineno)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for default in node.args.defaults:
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        add("medium", "Mutable function default", lines[node.lineno - 1], "Use None as the default and create a fresh value inside the function.", node.lineno)
                        break
                branches = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.Match)) for n in ast.walk(node))
                if branches > 15:
                    add("low", "High function complexity", node.name, "Split the function into smaller units and simplify branching.", node.lineno)
    else:
        patterns = []
        if language in {"JavaScript", "TypeScript"}:
            patterns = [
                (r"\beval\s*\(", "high", "Dynamic code execution", "Avoid eval; parse input and use explicit dispatch."),
                (r"\bnew\s+Function\s*\(", "high", "Dynamic function construction", "Avoid constructing executable code from strings."),
            ]
        elif language in {"Go", "Rust", "Java", "C", "C/C++", "C++", "C#", "Ruby", "PHP", "Swift", "Kotlin"}:
            patterns = [(r"\beval\s*\(", "high", "Dynamic code execution", "Avoid evaluating dynamic strings and use a constrained parser.")]
        for number, line in enumerate(lines, 1):
            for pattern, severity, title, fix in patterns:
                if re.search(pattern, line):
                    add(severity, title, line, fix, number)
    findings = findings[:max(1, min(int(limit), 200))]
    return {"analysis_performed": True, "language": language, "findings": findings,
            "summary": {"total": len(findings), "by_severity": dict(Counter(f["severity"] for f in findings))}}


def analyze_code(code: str, language: str = "auto", max_findings: int = 100) -> dict[str, Any]:
    if not isinstance(code, str) or not code.strip():
        raise ValueError("code must be a non-empty string.")
    detected = language
    if language.lower() == "auto":
        signatures = [
            ("Python", r"(^|\n)\s*(def |class |import |from )"),
            ("TypeScript", r"\b(interface|type)\s+\w+|\b(const|let)\s+\w+\s*:\s*"),
            ("JavaScript", r"\b(const|let|var)\s+\w+\s*=|\bfunction\s+\w+\s*\("),
            ("Go", r"(^|\n)\s*package\s+\w+|(^|\n)\s*func\s+"),
            ("Rust", r"(^|\n)\s*(pub\s+)?fn\s+\w+|(^|\n)\s*use\s+\w+::"),
            ("Java", r"\b(public|private|protected)\s+(class|interface|static)\b"),
            ("Ruby", r"(^|\n)\s*def\s+\w+|(^|\n)\s*require\s+['\"]"),
            ("PHP", r"<\?php|(^|\n)\s*function\s+\w+\s*\("),
        ]
        detected = next((name for name, signature in signatures if re.search(signature, code)), "")
    else:
        detected = next((name for name in EXTENSIONS.values() if name.lower() == language.lower()), language)
    return _safe(_analyze(code, detected, max_findings))


def review_code(code: str, language: str = "auto") -> dict[str, Any]:
    result = analyze_code(code, language)
    result["review"] = "Review findings are heuristic and should be validated by a maintainer."
    result["recommendations"] = [f["suggested_fix"] for f in result["findings"]]
    return _safe(result)


def create_test_plan(code: str, language: str = "auto") -> dict[str, Any]:
    analysis = analyze_code(code, language)
    if not analysis["analysis_performed"]:
        return {"language": analysis["language"], "plan_created": False,
                "message": "Test plan is limited because this language is unsupported.", "cases": []}
    cases = [{"area": "Normal behavior", "test": "Exercise each public function with representative valid inputs.", "priority": "high"},
             {"area": "Boundary conditions", "test": "Test empty, minimum, maximum, and malformed inputs.", "priority": "high"},
             {"area": "Error handling", "test": "Verify invalid inputs fail clearly without changing external state.", "priority": "medium"}]
    if analysis["language"] == "Python":
        try:
            tree = ast.parse(code)
            for fn in (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_")):
                cases.append({"area": fn.name, "test": f"Cover {fn.name} normal and edge-case behavior.", "priority": "medium"})
        except SyntaxError:
            pass
    return {"language": analysis["language"], "plan_created": True, "cases": cases[:100]}


def compare_approaches(approach_a: str, approach_b: str, criteria: list[str] | None = None) -> dict[str, Any]:
    if not approach_a.strip() or not approach_b.strip():
        raise ValueError("Both approaches must be non-empty.")
    criteria = criteria or ["readability", "maintainability", "performance", "risk"]
    a_words, b_words = set(re.findall(r"\w+", approach_a.lower())), set(re.findall(r"\w+", approach_b.lower()))
    return {"approaches": {"A": redact(approach_a[:2000]), "B": redact(approach_b[:2000])},
            "criteria": [{"criterion": str(c), "assessment": "Requires contextual review; no benchmark or execution was performed."} for c in criteria[:20]],
            "similarity_estimate": round(len(a_words & b_words) / max(1, len(a_words | b_words)), 2),
            "recommendation": "Choose based on measured requirements, maintainability, and project conventions; this comparison is heuristic."}


def inspect_project(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    files = list(_walk(root))
    languages = Counter(EXTENSIONS.get(p.suffix.lower(), "Other") for p in files if p.is_file())
    manifests = [p.relative_to(root).as_posix() for p in files if p.name in {"pyproject.toml", "requirements.txt", "package.json", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "Gemfile"}]
    return {"project_root": str(root), "file_count": len(files), "languages": dict(languages),
            "dependency_manifests": manifests[:100], "top_level_entries": sorted(p.name for p in root.iterdir())[:200],
            "inspection_limit": MAX_TREE_FILES, "network_accessed": False}


def read_project_file(path: str, project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    file = _resolve_file(root, path)
    content = _read_text(file)
    return {"path": file.relative_to(root).as_posix(), "content": redact(content), "redactions_applied": content != redact(content)}


def inspect_dependencies(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    result: list[dict[str, Any]] = []
    names = {"pyproject.toml", "requirements.txt", "package.json", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "Gemfile"}
    for path in _walk(root):
        if path.name not in names:
            continue
        rel = path.relative_to(root).as_posix()
        try:
            data: list[str] = []
            if path.name == "requirements.txt":
                data = [x.split("#", 1)[0].strip() for x in _read_text(path).splitlines()]
                data = [x for x in data if x and not x.startswith(("-", "http:", "https:"))]
            elif path.name == "package.json":
                obj = json.loads(_read_text(path))
                deps = {}
                for key in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
                    deps.update(obj.get(key, {}))
                data = [f"{k}@{v}" for k, v in sorted(deps.items())]
            elif path.name == "pyproject.toml":
                obj = tomllib.loads(_read_text(path))
                raw = obj.get("project", {}).get("dependencies", [])
                data = [str(x) for x in raw]
                optional = obj.get("project", {}).get("optional-dependencies", {})
                data.extend(str(dep) for group in optional.values() for dep in group)
                if not data:
                    data = [str(d) for d in obj.get("tool", {}).get("poetry", {}).get("dependencies", {}) if d != "python"]
            elif path.name == "go.mod":
                data = [line.strip().split()[0] + " " + line.strip().split()[1] for line in _read_text(path).splitlines()
                        if line.strip() and not line.lstrip().startswith("//") and len(line.split()) >= 2 and line.split()[0] in {"require", "replace"}]
            elif path.name == "Cargo.toml":
                obj = tomllib.loads(_read_text(path))
                data = [f"{k} = {v}" for section in ("dependencies", "dev-dependencies", "build-dependencies") for k, v in obj.get(section, {}).items()]
            elif path.name == "pom.xml":
                xml = ET.fromstring(_read_text(path))
                data = [f"{e.findtext('{*}groupId', '')}:{e.findtext('{*}artifactId', '')}:{e.findtext('{*}version', '')}" for e in xml.findall(".//{*}dependency")]
            else:
                data = ["Manifest detected; detailed dependency parsing is not implemented."]
            result.append({"manifest": rel, "dependencies": data[:500], "count": len(data), "parsed": True})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, ET.ParseError) as exc:
            result.append({"manifest": rel, "dependencies": [], "parsed": False, "error": f"Could not parse manifest: {type(exc).__name__}."})
    return {"manifests": result, "dependency_count": sum(m.get("count", 0) for m in result), "network_accessed": False}


def analyze_complexity(code: str, language: str = "auto") -> dict[str, Any]:
    analysis = analyze_code(code, language)
    lang = analysis["language"]
    if not analysis["analysis_performed"]:
        return {"analysis_performed": False, "language": lang, "message": "Complexity analysis unsupported.", "functions": []}
    if lang == "Python":
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return {"analysis_performed": False, "language": lang, "message": f"Syntax error at line {exc.lineno or '?'}: {exc.msg}", "functions": []}
        funcs = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                branches = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp, ast.comprehension)) for n in ast.walk(node))
                funcs.append({"name": node.name, "line": node.lineno, "cyclomatic_estimate": branches + 1,
                              "lines": max(1, (node.end_lineno or node.lineno) - node.lineno + 1)})
        return {"analysis_performed": True, "language": lang, "functions": funcs, "method": "AST branch-count estimate"}
    funcs = [{"name": "file", "cyclomatic_estimate": 1 + len(re.findall(r"\b(if|for|while|case|catch)\b|&&|\|\|", code)),
              "lines": len(code.splitlines())}]
    return {"analysis_performed": True, "language": lang, "functions": funcs,
            "method": "Approximate keyword/operator count; not language AST analysis"}


def inspect_git_changes(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    try:
        status = subprocess.run(["git", "status", "--short", "--branch"], cwd=root, capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "message": f"Git inspection failed: {type(exc).__name__}."}
    if status.returncode:
        return {"available": False, "message": "Project is not a readable Git working tree.", "git_output": redact(status.stderr.strip()[:500])}
    diff = subprocess.run(["git", "diff", "--no-ext-diff", "--unified=2"], cwd=root, capture_output=True, text=True, timeout=10, check=False)
    staged = subprocess.run(["git", "diff", "--cached", "--no-ext-diff", "--unified=2"], cwd=root, capture_output=True, text=True, timeout=10, check=False)
    return {"available": True, "read_only": True, "status": redact(status.stdout[:10_000]),
            "unstaged_diff": redact(diff.stdout[:20_000]), "staged_diff": redact(staged.stdout[:20_000]),
            "diff_truncated": len(diff.stdout) > 20_000 or len(staged.stdout) > 20_000}


def explain_error(error: str, language: str = "auto") -> dict[str, Any]:
    if not error.strip():
        raise ValueError("error must be a non-empty string.")
    suggestions = []
    patterns = [(r"ModuleNotFoundError|No module named", "Python cannot find an imported module.", "Check the environment and declare/install the dependency manually; this tool does not install packages."),
                (r"SyntaxError", "The parser found invalid syntax.", "Inspect the reported line and nearby delimiters, indentation, and language version."),
                (r"PermissionError|EACCES", "The operation lacks required filesystem permissions.", "Check the target path and least-privilege access; avoid running with elevated permissions."),
                (r"FileNotFoundError|ENOENT", "A referenced path does not exist.", "Verify the path, working directory, and spelling."),
                (r"TypeError", "An operation received an unexpected type or argument.", "Check the value's type and the function signature at the reported call site."),
                (r"IndexError|out of range", "An index is outside the available range.", "Validate bounds and handle empty or shorter-than-expected inputs."),
                (r"ConnectionError|ECONNREFUSED|ETIMEDOUT", "A network connection failed.", "Check endpoint availability and configuration; this tool does not make network requests.")]
    for pattern, meaning, fix in patterns:
        if re.search(pattern, error, re.I):
            suggestions.append({"meaning": meaning, "suggested_fix": fix})
    if not suggestions:
        suggestions.append({"meaning": "No specific known error signature matched.", "suggested_fix": "Inspect the complete traceback, identify the first application-owned frame, and reproduce with a minimal input."})
    return {"language": language, "analysis": suggestions, "error_excerpt": redact(error[:1000]), "confidence": "heuristic"}


def check_code_secrets(code: str, filename: str = "<input>") -> dict[str, Any]:
    if not isinstance(code, str):
        raise ValueError("code must be a string.")
    findings = []
    for line_no, line in enumerate(code.splitlines(), 1):
        found = False
        for pattern in SECRET_PATTERNS:
            if pattern.search(line):
                found = True
                break
        if found:
            findings.append({"severity": "high", "line": line_no, "file": redact(filename),
                             "evidence": redact(line.strip()[:180]), "value_redacted": True,
                             "suggested_fix": "Revoke and rotate the credential, remove it from source/history, and use a secret manager or environment variable."})
    return {"scanned": True, "findings": findings, "secrets_found": len(findings), "values_returned": False}


def run_tests(command: str, timeout_seconds: int = 60, project_root: str | None = None) -> dict[str, Any]:
    configured = project_root or os.environ.get("CODE_INTELLIGENCE_PROJECT_ROOT")
    if not configured:
        raise ValueError("run_tests requires CODE_INTELLIGENCE_PROJECT_ROOT or an explicit project_root.")
    root = _root(configured)
    # This is intentionally a small runner allowlist, not a shell. Test code is still arbitrary code.
    argv = shlex.split(command)
    if not argv:
        raise ValueError("command must not be empty.")
    executable = Path(argv[0]).name.lower()
    valid = (
        (executable == "pytest")
        or (executable in {"python", "python3"} and len(argv) >= 3 and argv[1:3] in (["-m", "unittest"], ["-m", "pytest"]))
        or (executable == "go" and len(argv) >= 2 and argv[1] == "test")
        or (executable == "cargo" and len(argv) >= 2 and argv[1] == "test")
        or (executable == "npm" and len(argv) >= 2 and argv[1] == "test")
    )
    if not valid:
        raise ValueError("Unsupported test command. Use pytest, python -m unittest/pytest, go test, cargo test, or npm test.")
    forbidden = {"install", "add", "remove", "publish", "deploy", "clean"}
    if any(Path(arg).name.lower() in forbidden for arg in argv[1:]):
        raise ValueError("Commands that install, remove, publish, deploy, or clean are not allowed.")
    timeout = max(1, min(int(timeout_seconds), 180))
    try:
        proc = subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=timeout, check=False,
                              env={**os.environ, "NO_PROXY": "*", "no_proxy": "*"})
        return {"executed": True, "return_code": proc.returncode, "stdout": redact(proc.stdout[-12_000:]),
                "stderr": redact(proc.stderr[-12_000:]), "timed_out": False, "project_root": str(root),
                "security_warning": "Test commands execute project code with the server user's permissions. This is NOT a security sandbox; use only trusted projects."}
    except subprocess.TimeoutExpired as exc:
        return {"executed": True, "return_code": None, "stdout": redact((exc.stdout or "").decode(errors="replace")[-12_000:] if isinstance(exc.stdout, bytes) else str(exc.stdout or "")[-12_000:]),
                "stderr": redact((exc.stderr or "").decode(errors="replace")[-12_000:] if isinstance(exc.stderr, bytes) else str(exc.stderr or "")[-12_000:]),
                "timed_out": True, "timeout_seconds": timeout,
                "security_warning": "Test commands execute project code with the server user's permissions. This is NOT a security sandbox; use only trusted projects."}


TOOL_FUNCTIONS = {
    "analyze_code": analyze_code, "review_code": review_code, "create_test_plan": create_test_plan,
    "compare_approaches": compare_approaches, "run_tests": run_tests, "inspect_project": inspect_project,
    "read_project_file": read_project_file, "inspect_dependencies": inspect_dependencies,
    "analyze_complexity": analyze_complexity, "inspect_git_changes": inspect_git_changes,
    "explain_error": explain_error, "check_code_secrets": check_code_secrets,
}

TOOL_SCHEMAS = {
    "analyze_code": {"code": "string", "language": "string", "max_findings": "integer"},
    "review_code": {"code": "string", "language": "string"},
    "create_test_plan": {"code": "string", "language": "string"},
    "compare_approaches": {"approach_a": "string", "approach_b": "string", "criteria": "array"},
    "run_tests": {"command": "string", "timeout_seconds": "integer", "project_root": "string"},
    "inspect_project": {"project_root": "string"},
    "read_project_file": {"path": "string", "project_root": "string"},
    "inspect_dependencies": {"project_root": "string"},
    "analyze_complexity": {"code": "string", "language": "string"},
    "inspect_git_changes": {"project_root": "string"},
    "explain_error": {"error": "string", "language": "string"},
    "check_code_secrets": {"code": "string", "filename": "string"},
}

TOOL_DESCRIPTIONS = {
    "analyze_code": "Heuristic static checks with severity, line evidence, and suggested fixes. Python uses AST; other supported languages use limited lexical checks.",
    "review_code": "Actionable static review with severity and evidence; not a substitute for human review.",
    "create_test_plan": "Generate focused normal, boundary, and error-path test cases; Python public functions are listed when parseable.",
    "compare_approaches": "Compare two textual approaches heuristically; no benchmarking or execution is performed.",
    "run_tests": "Run an allowlisted test command in CODE_INTELLIGENCE_PROJECT_ROOT. NOT a security sandbox; only use trusted projects.",
    "inspect_project": "Summarize files, language counts, and dependency manifests while skipping common generated and vendor directories.",
    "read_project_file": "Read a bounded UTF-8 project-relative file; path traversal and symlink escapes are rejected and detected secrets are redacted.",
    "inspect_dependencies": "Parse local dependency manifests only. Does not resolve versions, access the network, or install dependencies.",
    "analyze_complexity": "Estimate Python function complexity using AST; other supported languages use an approximate keyword count.",
    "inspect_git_changes": "Read-only summary of Git status and staged/unstaged diffs; never changes the repository.",
    "explain_error": "Explain common error signatures with pragmatic next steps; heuristic only.",
    "check_code_secrets": "Scan for common credential patterns and return redacted evidence without returning detected values.",
}


def _json_schema(fields: dict[str, str]) -> dict[str, Any]:
    types = {"string": "string", "integer": "integer", "array": "array"}
    props: dict[str, Any] = {}
    required = []
    for name, kind in fields.items():
        props[name] = {"type": types[kind]}
        if name in {"code", "path", "command", "error", "approach_a", "approach_b"}:
            required.append(name)
    return {"type": "object", "properties": props, "required": required}


def list_tools() -> list[dict[str, Any]]:
    return [{"name": name, "description": TOOL_DESCRIPTIONS[name], "inputSchema": _json_schema(TOOL_SCHEMAS[name])}
            for name in TOOL_FUNCTIONS]


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {name}")
    return _safe(TOOL_FUNCTIONS[name](**(arguments or {})))
