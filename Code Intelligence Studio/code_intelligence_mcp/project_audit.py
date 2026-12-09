"""Read-only repository audit tools with bounded output and no project-code execution."""
from __future__ import annotations

import ast
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any
from importlib.util import resolve_name
from urllib.parse import urlsplit, urlunsplit

from . import core

LIMIT = 200
TEXT_LIMIT = 16000
SOURCE_SUFFIXES = set(core.EXTENSIONS)
LOCKFILES = {
    "poetry.lock", "uv.lock", "Pipfile.lock", "package-lock.json", "pnpm-lock.yaml",
    "yarn.lock", "Cargo.lock", "go.sum", "Gemfile.lock", "composer.lock",
    "bun.lock", "bun.lockb", "packages.lock.json",
}


def _root(project_root: str | None = None) -> Path:
    return core._root(project_root)


def _read(path: Path) -> str:
    try:
        return core._read_text(path)
    except (OSError, ValueError):
        return ""


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def project_tree(project_root: str | None = None, max_depth: int = 4, max_entries: int = 250) -> dict[str, Any]:
    root = _root(project_root)
    depth_limit = max(1, min(int(max_depth), 8))
    entry_limit = max(1, min(int(max_entries), LIMIT))
    rows: list[dict[str, Any]] = []
    truncated = False
    for current, dirs, files in os.walk(root, followlinks=False):
        here = Path(current)
        depth = len(here.relative_to(root).parts)
        dirs[:] = sorted(d for d in dirs if d not in core.SKIP_DIRS and not (here / d).is_symlink())
        if depth >= depth_limit:
            dirs[:] = []
        for name in sorted(dirs) + sorted(files):
            path = here / name
            if path.is_symlink():
                continue
            rows.append({"path": _relative(path, root), "kind": "directory" if path.is_dir() else "file"})
            if len(rows) >= entry_limit:
                truncated = True
                break
        if truncated:
            break
    return {"entries": rows, "count": len(rows), "truncated": truncated, "max_depth": depth_limit}


def file_inventory(project_root: str | None = None, max_files: int = 5000) -> dict[str, Any]:
    root = _root(project_root)
    counts: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    total = 0
    for path in core._walk(root):
        if not path.is_file():
            continue
        suffix = path.suffix.lower() or "[no extension]"
        counts[suffix] += 1
        try:
            sizes[suffix] += path.stat().st_size
        except OSError:
            pass
        total += 1
        if total >= max(1, min(int(max_files), core.MAX_TREE_FILES)):
            break
    return {"file_count": total, "by_extension": [{"extension": k, "files": counts[k], "bytes": sizes[k]} for k in sorted(counts)]}


def find_todos(project_root: str | None = None, markers: list[str] | None = None, max_results: int = 100) -> dict[str, Any]:
    root = _root(project_root)
    terms = markers or ["TODO", "FIXME", "HACK", "XXX"]
    terms = [str(x)[:32] for x in terms[:12] if str(x)]
    results = []
    limit = max(1, min(int(max_results), LIMIT))
    for path in core._walk(root):
        if path.suffix.lower() not in SOURCE_SUFFIXES and path.name not in {"README.md", "AGENTS.md", "Makefile"}:
            continue
        content = _read(path)
        for number, line in enumerate(content.splitlines(), 1):
            found = [term for term in terms if term.casefold() in line.casefold()]
            if found:
                results.append({"path": _relative(path, root), "line": number, "markers": found, "text": core.redact(line.strip()[:300])})
                if len(results) >= limit:
                    return {"items": results, "count": len(results), "truncated": True}
    return {"items": results, "count": len(results), "truncated": False}


def inspect_test_layout(project_root: str | None = None, max_results: int = 200) -> dict[str, Any]:
    root = _root(project_root)
    patterns = ("test_", "_test.", ".test.", ".spec.", "spec_")
    rows = []
    for path in core._walk(root):
        rel = _relative(path, root)
        if path.name in {"pytest.ini", "tox.ini", "jest.config.js", "vitest.config.ts", "playwright.config.ts"} or any(x in path.name for x in patterns) or any(x in rel.split("/")[:-1] for x in {"tests", "test", "__tests__", "spec"}):
            rows.append({"path": rel, "bytes": path.stat().st_size if path.is_file() else 0})
            if len(rows) >= max(1, min(int(max_results), LIMIT)):
                return {"files": rows, "count": len(rows), "truncated": True}
    return {"files": rows, "count": len(rows), "truncated": False}


def inspect_python_imports(path: str, project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    file = core._resolve_file(root, path)
    if file.suffix not in {".py", ".pyi"}:
        raise ValueError("path must identify a Python source file.")
    source = _read(file)
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {"parsed": False, "path": path, "error": f"Syntax error at line {exc.lineno or '?'}: {exc.msg}", "imports": []}
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append({"module": alias.name, "alias": alias.asname, "line": node.lineno, "kind": "import"})
        elif isinstance(node, ast.ImportFrom):
            imports.append({"module": "." * node.level + (node.module or ""), "names": [x.name for x in node.names], "line": node.lineno, "kind": "from"})
    return {"parsed": True, "path": _relative(file, root), "imports": imports[:LIMIT], "count": len(imports)}


def _python_modules(root: Path) -> dict[str, Path]:
    result = {}
    for path in core._walk(root):
        if path.suffix not in {".py", ".pyi"}:
            continue
        rel = path.relative_to(root)
        parts = list(rel.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        if parts:
            result[".".join(parts)] = path
    return result


def detect_python_import_cycles(project_root: str | None = None, max_cycles: int = 50) -> dict[str, Any]:
    root = _root(project_root)
    modules = _python_modules(root)
    graph: dict[str, set[str]] = {name: set() for name in modules}
    for name, path in modules.items():
        try:
            tree = ast.parse(_read(path))
        except SyntaxError:
            continue
        package = name if path.name == "__init__.py" else name.rpartition(".")[0]
        for node in ast.walk(tree):
            target = None
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in modules:
                        graph[name].add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                try:
                    base = "." * node.level + (node.module or "")
                    if node.level:
                        resolved = resolve_name(base, package)
                    else:
                        resolved = base
                    if resolved in modules:
                        graph[name].add(resolved)
                    for alias in node.names:
                        candidate = resolved + "." + alias.name if resolved else alias.name
                        if candidate in modules:
                            graph[name].add(candidate)
                except (ImportError, ValueError):
                    pass
    cycles: list[list[str]] = []
    visited: set[str] = set()
    stack: list[str] = []
    active: set[str] = set()
    def visit(node: str) -> None:
        if len(cycles) >= max(1, min(int(max_cycles), 100)):
            return
        if node in active:
            start = stack.index(node)
            cycle = stack[start:] + [node]
            key = tuple(cycle)
            if key not in seen:
                seen.add(key)
                cycles.append(cycle)
            return
        if node in visited:
            return
        visited.add(node)
        active.add(node)
        stack.append(node)
        for child in sorted(graph.get(node, ())):
            visit(child)
        stack.pop()
        active.remove(node)
    seen: set[tuple[str, ...]] = set()
    for module in sorted(graph):
        visit(module)
    return {"modules_scanned": len(modules), "cycles": cycles, "count": len(cycles), "note": "Static import graph only; dynamic imports and namespace resolution may be missed."}


def inspect_python_exports(path: str, project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    file = core._resolve_file(root, path)
    if file.suffix not in {".py", ".pyi"}:
        raise ValueError("path must identify a Python source file.")
    try:
        tree = ast.parse(_read(file))
    except SyntaxError as exc:
        return {"parsed": False, "error": f"Syntax error at line {exc.lineno or '?'}: {exc.msg}"}
    exports = None
    public = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
            public.append(node.name)
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    value = node.value
                    if isinstance(value, (ast.List, ast.Tuple)):
                        exports = [x.value for x in value.elts if isinstance(x, ast.Constant) and isinstance(x.value, str)]
    return {"parsed": True, "path": _relative(file, root), "declared_all": exports, "public_definitions": public[:LIMIT], "public_count": len(public)}


def inspect_env_templates(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    rows = []
    for name in (".env.example", ".env.sample", ".env.template", ".env.defaults"):
        path = root / name
        if not path.is_file() or path.is_symlink():
            continue
        keys = []
        for line in _read(path).splitlines():
            match = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
            if match:
                keys.append(match.group(1))
        rows.append({"path": name, "variable_names": sorted(set(keys)), "count": len(set(keys)), "values_read": False})
    return {"templates": rows, "count": len(rows), "note": "Only variable names are returned; values are never exposed."}


def inspect_gitignore(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    paths = [p for p in (root / ".gitignore", root / ".dockerignore") if p.is_file() and not p.is_symlink()]
    return {"files": [{"path": _relative(p, root), "content": core.redact(_read(p)[:TEXT_LIMIT])} for p in paths], "count": len(paths)}


def inspect_docker_config(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    rows = []
    for path in core._walk(root):
        if path.name.lower() != "dockerfile" and not path.name.lower().startswith("dockerfile."):
            continue
        directives = []
        for number, line in enumerate(_read(path).splitlines(), 1):
            match = re.match(r"^\s*([A-Z]+)\s+(.*)$", line)
            if match and match.group(1) in {"FROM", "USER", "WORKDIR", "EXPOSE", "HEALTHCHECK", "ENTRYPOINT", "CMD", "COPY", "ADD"}:
                value = core.redact(match.group(2).strip()[:240])
                if match.group(1) in {"CMD", "ENTRYPOINT"}:
                    value = "[command present; contents omitted]"
                directives.append({"instruction": match.group(1), "value": value, "line": number})
        rows.append({"path": _relative(path, root), "directives": directives[:100]})
    return {"dockerfiles": rows, "count": len(rows)}


def inspect_compose_files(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    rows = []
    for name in ("compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml"):
        path = root / name
        if not path.is_file() or path.is_symlink():
            continue
        text = _read(path)
        services = []
        in_services = False
        for line in text.splitlines():
            if re.match(r"^services\s*:\s*(?:#.*)?$", line):
                in_services = True
                continue
            if in_services:
                if line and not line[0].isspace():
                    break
                match = re.match(r"^\s{2}([A-Za-z0-9_.-]+)\s*:\s*(?:#.*)?$", line)
                if match:
                    services.append(match.group(1))
        rows.append({"path": name, "services": services[:100], "count": len(services)})
    return {"compose_files": rows, "count": len(rows)}


def inspect_ci_jobs(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    rows = []
    folder = root / ".github" / "workflows"
    if folder.is_dir() and not folder.is_symlink():
        for path in sorted(folder.iterdir()):
            if path.is_symlink() or not path.is_file() or path.suffix.lower() not in {".yml", ".yaml"}:
                continue
            text = _read(path)
            in_jobs = False
            jobs = []
            for line in text.splitlines():
                if re.match(r"^jobs\s*:\s*(?:#.*)?$", line):
                    in_jobs = True
                    continue
                if in_jobs:
                    if line and not line[0].isspace():
                        break
                    match = re.match(r"^\s{2}([A-Za-z0-9_.-]+)\s*:\s*(?:#.*)?$", line)
                    if match:
                        jobs.append(match.group(1))
            rows.append({"path": _relative(path, root), "jobs": jobs[:100], "count": len(jobs)})
    return {"workflows": rows, "count": len(rows), "parser": "bounded YAML structure heuristic; not a full YAML parser"}


def inspect_changelog(project_root: str | None = None, max_lines: int = 100) -> dict[str, Any]:
    root = _root(project_root)
    candidates = ("CHANGELOG.md", "CHANGES.md", "HISTORY.md", "NEWS.md")
    for name in candidates:
        path = root / name
        if path.is_file() and not path.is_symlink():
            lines = _read(path).splitlines()
            count = max(1, min(int(max_lines), 200))
            return {"path": name, "content": core.redact("\n".join(lines[:count])), "lines_returned": min(len(lines), count), "truncated": len(lines) > count}
    return {"available": False, "message": "No common changelog file found."}


def inspect_license(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    names = ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "NOTICE")
    found = []
    for name in names:
        path = root / name
        if path.is_file() and not path.is_symlink():
            content = _read(path)
            found.append({"path": name, "bytes": path.stat().st_size, "preview": core.redact(content[:1500])})
    return {"files": found, "count": len(found), "note": "Presence or a short preview is not a legal determination of license compliance."}


def _git(root: Path, *args: str, limit: int = TEXT_LIMIT) -> dict[str, Any]:
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "error": type(exc).__name__}
    if result.returncode:
        return {"available": False, "message": "Git command unavailable for this workspace.", "return_code": result.returncode}
    output = core.redact((result.stdout or "")[:limit])
    return {"available": True, "output": output, "truncated": len(result.stdout or "") > limit}


def inspect_git_status(project_root: str | None = None) -> dict[str, Any]:
    return _git(_root(project_root), "status", "--short", "--branch")


def inspect_git_diff(project_root: str | None = None, max_chars: int = TEXT_LIMIT) -> dict[str, Any]:
    return _git(_root(project_root), "diff", "--no-ext-diff", "--unified=3", limit=max(1000, min(int(max_chars), TEXT_LIMIT)))


def inspect_git_remotes(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    result = _git(root, "remote", "-v", limit=8000)
    if not result.get("available"):
        return result
    cleaned = []
    for line in result["output"].splitlines():
        fields = line.split()
        if len(fields) >= 2:
            raw = fields[1]
            try:
                parsed = urlsplit(raw)
                if parsed.scheme and parsed.netloc:
                    host = parsed.hostname or ""
                    if parsed.port:
                        host += ":" + str(parsed.port)
                    raw = urlunsplit((parsed.scheme, host, parsed.path, "", ""))
                elif "@" in raw and ":" in raw:
                    raw = raw.split("@", 1)[1]
            except ValueError:
                raw = "[remote URL redacted]"
            cleaned.append({"name": fields[0], "url": raw, "direction": fields[2] if len(fields) > 2 else ""})
    return {"available": True, "remotes": cleaned, "count": len(cleaned), "credentials_removed": True}


def inspect_lockfiles(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    found = []
    for path in core._walk(root):
        if path.name in LOCKFILES:
            found.append({"path": _relative(path, root), "bytes": path.stat().st_size})
    return {"files": found[:LIMIT], "count": len(found), "truncated": len(found) > LIMIT}


def inspect_security_policy(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    candidates = ("SECURITY.md", ".github/SECURITY.md", "CODEOWNERS", ".github/CODEOWNERS",
                  ".github/dependabot.yml", ".github/dependabot.yaml", "renovate.json",
                  ".github/renovate.json", ".github/secret_scanning.yml")
    rows = []
    for name in candidates:
        path = root / name
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
            rows.append({"path": name, "present": True, "bytes": path.stat().st_size})
    return {"policy_files": rows, "count": len(rows), "missing_common_files": [x for x in candidates if x not in {r["path"] for r in rows}]}


def inspect_precommit(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    for name in (".pre-commit-config.yaml", ".pre-commit-config.yml"):
        path = root / name
        if path.is_file() and not path.is_symlink():
            content = _read(path)
            return {"available": True, "path": name, "content": core.redact(content[:TEXT_LIMIT]), "truncated": len(content) > TEXT_LIMIT}
    return {"available": False, "message": "No pre-commit configuration found."}


def inspect_editor_config(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    names = (".editorconfig", ".gitattributes", ".vscode/extensions.json", ".vscode/settings.json")
    rows = []
    for name in names:
        path = root / name
        if path.is_file() and not path.is_symlink():
            content = _read(path)
            rows.append({"path": name, "content": core.redact(content[:8000]), "truncated": len(content) > 8000})
    return {"files": rows, "count": len(rows)}


def inspect_api_routes(project_root: str | None = None, max_results: int = 200) -> dict[str, Any]:
    root = _root(project_root)
    routes = []
    for path in core._walk(root):
        if path.suffix not in {".py", ".pyi"}:
            continue
        try:
            tree = ast.parse(_read(path))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                    continue
                method = decorator.func.attr.lower()
                if method not in {"get", "post", "put", "patch", "delete", "options", "head", "route", "api_route"}:
                    continue
                route = decorator.args[0].value if decorator.args and isinstance(decorator.args[0], ast.Constant) and isinstance(decorator.args[0].value, str) else None
                routes.append({"method": method.upper(), "path": route, "function": node.name, "file": _relative(path, root), "line": decorator.lineno})
                if len(routes) >= max(1, min(int(max_results), LIMIT)):
                    return {"routes": routes, "count": len(routes), "truncated": True}
    return {"routes": routes, "count": len(routes), "truncated": False}


def inspect_dependency_lockfiles(project_root: str | None = None) -> dict[str, Any]:
    return inspect_lockfiles(project_root)


def project_metrics(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root)
    files = 0
    lines = 0
    bytes_total = 0
    languages: Counter[str] = Counter()
    for path in core._walk(root):
        if path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        content = _read(path)
        files += 1
        lines += len(content.splitlines())
        bytes_total += len(content.encode("utf-8"))
        languages[core.EXTENSIONS.get(path.suffix.lower(), "Other")] += 1
    return {"source_files": files, "source_lines": lines, "source_bytes": bytes_total,
            "files_by_language": dict(languages), "note": "Counts are approximate; generated and skipped directories are excluded."}


FUNCTIONS = {
    "project_tree": project_tree,
    "file_inventory": file_inventory,
    "find_todos": find_todos,
    "inspect_test_layout": inspect_test_layout,
    "inspect_python_imports": inspect_python_imports,
    "detect_python_import_cycles": detect_python_import_cycles,
    "inspect_python_exports": inspect_python_exports,
    "inspect_env_templates": inspect_env_templates,
    "inspect_gitignore": inspect_gitignore,
    "inspect_docker_config": inspect_docker_config,
    "inspect_compose_files": inspect_compose_files,
    "inspect_ci_jobs": inspect_ci_jobs,
    "inspect_changelog": inspect_changelog,
    "inspect_license": inspect_license,
    "inspect_git_status": inspect_git_status,
    "inspect_git_diff": inspect_git_diff,
    "inspect_git_remotes": inspect_git_remotes,
    "inspect_lockfiles": inspect_lockfiles,
    "inspect_security_policy": inspect_security_policy,
    "inspect_precommit": inspect_precommit,
    "inspect_editor_config": inspect_editor_config,
    "inspect_api_routes": inspect_api_routes,
    "inspect_dependency_lockfiles": inspect_dependency_lockfiles,
    "project_metrics": project_metrics,
}
SCHEMAS: dict[str, dict[str, Any]] = {
    "project_tree": {"max_depth": {"type": "integer"}, "max_entries": {"type": "integer"}, "project_root": {"type": "string"}},
    "file_inventory": {"max_files": {"type": "integer"}, "project_root": {"type": "string"}},
    "find_todos": {"markers": {"type": "array", "items": {"type": "string"}}, "max_results": {"type": "integer"}, "project_root": {"type": "string"}},
    "inspect_test_layout": {"max_results": {"type": "integer"}, "project_root": {"type": "string"}},
    "inspect_python_imports": {"path": {"type": "string"}, "project_root": {"type": "string"}},
    "detect_python_import_cycles": {"max_cycles": {"type": "integer"}, "project_root": {"type": "string"}},
    "inspect_python_exports": {"path": {"type": "string"}, "project_root": {"type": "string"}},
}
for _name in FUNCTIONS:
    SCHEMAS.setdefault(_name, {"project_root": {"type": "string"}})
DESCRIPTIONS = {
    "project_tree": "Return a bounded project tree without following symlinks or entering generated directories.",
    "file_inventory": "Count project files and bytes by extension within the configured inspection limit.",
    "find_todos": "Find TODO, FIXME, HACK and XXX markers in source and project guidance.",
    "inspect_test_layout": "Locate likely test files and common test-runner configuration files.",
    "inspect_python_imports": "Parse one Python file and list its static import statements.",
    "detect_python_import_cycles": "Build an approximate static Python import graph and report cycles; no code is imported or executed.",
    "inspect_python_exports": "List public Python definitions and a literal __all__ declaration.",
    "inspect_env_templates": "List variable names from example env templates without returning values.",
    "inspect_gitignore": "Read .gitignore and .dockerignore rules with secret redaction.",
    "inspect_docker_config": "Summarize selected Dockerfile instructions without exposing command bodies.",
    "inspect_compose_files": "List service names from common Compose files using a bounded structural heuristic.",
    "inspect_ci_jobs": "List job identifiers from GitHub Actions workflow YAML using a bounded heuristic.",
    "inspect_changelog": "Read a bounded opening section of a common changelog file.",
    "inspect_license": "Locate common license and notice files and return a short redacted preview.",
    "inspect_git_status": "Read git status; does not change the working tree.",
    "inspect_git_diff": "Read a bounded, redacted working-tree diff; does not change the working tree.",
    "inspect_git_remotes": "List Git remotes with embedded credentials removed.",
    "inspect_lockfiles": "Locate common dependency lockfiles without parsing or executing them.",
    "inspect_security_policy": "Check for common security policy, CODEOWNERS and dependency-update files.",
    "inspect_precommit": "Read common pre-commit configuration with redaction.",
    "inspect_editor_config": "Read editor and Git attribute configuration with redaction.",
    "inspect_api_routes": "Find Python web-route decorators using AST without importing application code.",
    "inspect_dependency_lockfiles": "Locate dependency lockfiles without parsing or executing them.",
    "project_metrics": "Calculate approximate source-file, line, byte and language counts.",
}


def list_tools() -> list[dict[str, Any]]:
    result = []
    for name, function in FUNCTIONS.items():
        properties = SCHEMAS[name]
        required = ["path"] if "path" in properties else []
        result.append({"name": name, "description": DESCRIPTIONS[name],
                       "inputSchema": {"type": "object", "properties": properties, "required": required}})
    return result


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name not in FUNCTIONS:
        raise ValueError(f"Unknown project audit tool: {name}")
    return core._safe(FUNCTIONS[name](**(arguments or {})))
