"""Additional bounded, read-only repository diagnostics.

These checks inspect source/configuration text only. They never import project modules,
execute project scripts, contact external services, or claim authoritative certification.
"""
from __future__ import annotations

import ast
import json
import re
import inspect
from pathlib import Path
from typing import Any

from . import core

LIMIT = 200
TEXT_EXT = {".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".html", ".htm", ".sql", ".yaml", ".yml", ".toml", ".json", ".xml", ".sh", ".tf", ".hcl", ".md"}


def _root(project_root: str | None = None) -> Path:
    return core._root(project_root)


def _files(root: Path):
    return core._walk(root)


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _read(path: Path) -> str:
    try:
        return core._read_text(path)
    except (OSError, ValueError):
        return ""


def _matches(root: Path, suffixes: set[str] | None = None, names: set[str] | None = None):
    for path in _files(root):
        if (suffixes and path.suffix.lower() in suffixes) or (names and path.name in names):
            yield path


def inspect_python_type_hints(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py", ".pyi"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): continue
            args = list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
            missing = [arg.arg for arg in args if arg.annotation is None and arg.arg not in {"self", "cls"}]
            if node.returns is None or missing:
                rows.append({"file": _rel(path, root), "function": node.name, "line": node.lineno,
                             "missing_parameter_annotations": missing, "missing_return_annotation": node.returns is None})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "AST inventory only; untyped boundaries may be intentional and runtime types are not inferred."}


def inspect_python_docstrings(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py", ".pyi"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                if ast.get_docstring(node) is None:
                    rows.append({"file": _rel(path, root), "symbol": node.name, "kind": type(node).__name__, "line": node.lineno})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False, "note": "Public-symbol documentation inventory; docstring policy is project-specific."}


def inspect_python_async_patterns(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.AsyncFunctionDef):
                blocking = [n for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and isinstance(n.func.value, ast.Name) and n.func.value.id in {"time", "subprocess"}]
                if blocking:
                    rows.append({"file": _rel(path, root), "function": node.name, "line": node.lineno,
                                 "possible_blocking_calls": len(blocking), "call_lines": [n.lineno for n in blocking[:20]]})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Heuristic: imported aliases, wrappers and sync-to-threadpool patterns may change whether a call blocks."}


def inspect_python_subprocess_usage(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
                if name in {"run", "Popen", "call", "check_call", "check_output", "system"}:
                    rows.append({"file": _rel(path, root), "line": node.lineno, "call": name,
                                 "shell_true": any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in node.keywords)})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Static call inventory; review argument provenance, allowlists, working directories and timeouts."}


def inspect_python_unsafe_deserialization(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    risky = {"pickle.load", "pickle.loads", "yaml.load", "marshal.loads", "shelve.open", "torch.load"}
    for path in _matches(root, {".py"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call): continue
            fn = node.func
            name = (fn.value.id + "." + fn.attr) if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) else fn.id if isinstance(fn, ast.Name) else ""
            if name in risky:
                safe_yaml = name == "yaml.load" and any(k.arg == "Loader" for k in node.keywords)
                rows.append({"file": _rel(path, root), "line": node.lineno, "call": name,
                             "loader_argument_present": safe_yaml if name == "yaml.load" else None,
                             "severity": "review" if not safe_yaml else "info"})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Call-site heuristic only; a Loader argument is not proof of safe YAML loading."}


def inspect_javascript_dangerous_apis(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    patterns = [(r"\beval\s*\(", "eval"), (r"\bnew\s+Function\s*\(", "Function constructor"),
                (r"\binnerHTML\s*=", "innerHTML assignment"), (r"\bdocument\.write\s*\(", "document.write"),
                (r"\bchild_process\.(?:exec|execSync)\s*\(", "child_process exec")]
    for path in _matches(root, {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}):
        for number, line in enumerate(_read(path).splitlines(), 1):
            for pattern, label in patterns:
                if re.search(pattern, line):
                    rows.append({"file": _rel(path, root), "line": number, "pattern": label,
                                 "evidence": core.redact(line.strip()[:180])})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Static pattern scan; data flow, sanitization and trusted constant use require manual review."}


def inspect_npm_scripts(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, names={"package.json"}):
        try: data = json.loads(_read(path))
        except (ValueError, TypeError): rows.append({"file": _rel(path, root), "valid_json": False}); continue
        scripts = data.get("scripts", {})
        if isinstance(scripts, dict):
            rows.append({"file": _rel(path, root), "valid_json": True,
                         "scripts": [{"name": str(k), "command": core.redact(str(v)[:240])} for k, v in list(scripts.items())[:100]]})
    return {"manifests": rows, "count": len(rows), "note": "Commands are displayed as text and are never executed."}


def inspect_tsconfig(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, names={"tsconfig.json"}):
        try: data = json.loads(re.sub(r"^\s*//.*$", "", _read(path), flags=re.M))
        except ValueError: rows.append({"file": _rel(path, root), "valid_json": False}); continue
        opts = data.get("compilerOptions", {}) if isinstance(data, dict) else {}
        rows.append({"file": _rel(path, root), "valid_json": True,
                     "strict": opts.get("strict"), "noImplicitAny": opts.get("noImplicitAny"),
                     "strictNullChecks": opts.get("strictNullChecks"), "noEmit": opts.get("noEmit"),
                     "target": opts.get("target"), "module": opts.get("module"), "paths_configured": bool(opts.get("paths"))})
    return {"configs": rows, "count": len(rows), "note": "Selected compiler options only; JSONC features beyond full-line comments may not parse."}


def inspect_openapi_documents(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, {".json", ".yaml", ".yml"}):
        if path.name.lower() not in {"openapi.json", "openapi.yaml", "openapi.yml", "swagger.json", "swagger.yaml", "swagger.yml"}: continue
        raw = _read(path)
        try:
            data = json.loads(raw) if path.suffix == ".json" else None
            if data is not None:
                rows.append({"file": _rel(path, root), "valid_json": True, "openapi": data.get("openapi"),
                             "swagger": data.get("swagger"), "path_count": len(data.get("paths", {})) if isinstance(data.get("paths"), dict) else 0,
                             "schema_count": len(data.get("components", {}).get("schemas", {})) if isinstance(data.get("components"), dict) else 0})
            else:
                rows.append({"file": _rel(path, root), "format": "yaml", "bytes": len(raw.encode()), "parsed": False,
                             "note": "YAML parser is not installed in the minimal package."})
        except (ValueError, TypeError):
            rows.append({"file": _rel(path, root), "valid_json": False})
    return {"documents": rows, "count": len(rows)}


def inspect_sql_injection_patterns(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    patterns = [(r"\bexecute\s*\(\s*(?:f[\"']|[\"'][^\"']*%s)", "Possible SQL string interpolation"),
                (r"\b(?:SELECT|UPDATE|DELETE|INSERT)\b.{0,100}\+\s*[A-Za-z_]", "Possible SQL concatenation"),
                (r"\btext\s*\(\s*f[\"']", "Possible interpolated SQL text")]
    for path in _matches(root, {".py", ".js", ".ts", ".sql"}):
        for number, line in enumerate(_read(path).splitlines(), 1):
            for pattern, label in patterns:
                if re.search(pattern, line, re.I):
                    rows.append({"file": _rel(path, root), "line": number, "finding": label,
                                 "evidence": core.redact(line.strip()[:180])})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Heuristic only; parameter binding, query builders, ORM behavior and data flow need review."}


def inspect_secret_file_candidates(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    names = {".env", ".npmrc", ".pypirc", ".netrc", "credentials", "id_rsa", "id_ed25519"}
    suffixes = {".pem", ".key", ".p12", ".pfx", ".keystore"}
    for path in _files(root):
        if path.name.lower() in names or path.suffix.lower() in suffixes:
            rows.append({"file": _rel(path, root), "bytes": path.stat().st_size, "symlink": path.is_symlink()})
            if len(rows) >= LIMIT: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Filename-only candidate inventory; contents are never read and presence does not prove a secret."}


def inspect_container_healthchecks(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, names={"Dockerfile"}):
        text = _read(path); has_health = bool(re.search(r"(?im)^\s*HEALTHCHECK\b", text))
        rows.append({"file": _rel(path, root), "healthcheck_present": has_health,
                     "user_directive_present": bool(re.search(r"(?im)^\s*USER\s+\S+", text)),
                     "base_images": re.findall(r"(?im)^\s*FROM\s+([^\s]+)", text)[:20]})
    return {"dockerfiles": rows, "count": len(rows),
            "note": "Presence checks only; healthcheck correctness and image provenance are not evaluated."}


def inspect_kubernetes_manifests(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, {".yaml", ".yml"}):
        if not any(x in path.parts for x in {"k8s", "kubernetes", "manifests", "charts"}): continue
        text = _read(path)
        kinds = re.findall(r"(?m)^kind:\s*([A-Za-z]+)", text)
        if kinds:
            rows.append({"file": _rel(path, root), "kinds": kinds[:50], "replica_fields": len(re.findall(r"(?m)^\s*replicas:\s*\d+", text)),
                         "privileged_true": len(re.findall(r"(?im)^\s*privileged:\s*true\s*$", text)),
                         "host_path_volumes": len(re.findall(r"(?im)^\s*hostPath:\s*$", text))})
    return {"manifests": rows, "count": len(rows),
            "note": "YAML text heuristics; templates, overlays and rendered manifests are not evaluated."}


def inspect_terraform_resources(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, {".tf", ".hcl"}):
        text = _read(path)
        blocks = re.findall(r'(?m)^\s*resource\s+"([^"]+)"\s+"([^"]+)"', text)
        modules = re.findall(r'(?m)^\s*module\s+"([^"]+)"', text)
        providers = re.findall(r'(?m)^\s*provider\s+"([^"]+)"', text)
        if blocks or modules or providers:
            rows.append({"file": _rel(path, root), "resources": [{"type": a, "name": b} for a, b in blocks[:100]],
                         "modules": modules[:100], "providers": providers[:50]})
    return {"files": rows, "count": len(rows), "note": "HCL block-name inventory; no provider initialization, plan or apply is performed."}


def inspect_sbom_files(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _files(root):
        name = path.name.lower()
        if "sbom" in name or name.endswith((".spdx", ".cdx.json")):
            rows.append({"file": _rel(path, root), "bytes": path.stat().st_size})
            if len(rows) >= LIMIT: break
    return {"files": rows, "count": len(rows), "note": "Inventory only; SBOM authenticity, completeness and vulnerability status are not checked."}


def inspect_test_skip_markers(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    pattern = re.compile(r"\b(skip|skipif|xfail|expectedFailure|Disabled|Ignore|TODO)\b", re.I)
    for path in _files(root):
        if path.suffix.lower() not in TEXT_EXT or not (path.name.startswith("test_") or ".test." in path.name or ".spec." in path.name or "tests" in path.parts or "__tests__" in path.parts): continue
        for number, line in enumerate(_read(path).splitlines(), 1):
            match = pattern.search(line)
            if match:
                rows.append({"file": _rel(path, root), "line": number, "marker": match.group(1), "text": core.redact(line.strip()[:160])})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Lexical test marker inventory; it does not determine whether a test is actually skipped."}


def inspect_xml_configs(project_root: str | None = None) -> dict[str, Any]:
    root = _root(project_root); rows = []
    for path in _matches(root, {".xml"}):
        text = _read(path)
        rows.append({"file": _rel(path, root), "bytes": len(text.encode("utf-8")),
                     "doctype_present": bool(re.search(r"<!DOCTYPE", text, re.I)),
                     "external_entity_declaration": bool(re.search(r"<!ENTITY\s+\S+\s+SYSTEM\s+", text, re.I)),
                     "parser_hardening_required": bool(re.search(r"<!DOCTYPE|<!ENTITY", text, re.I))})
        if len(rows) >= LIMIT: break
    return {"files": rows, "count": len(rows),
            "note": "Declaration scan only; parser configuration and actual XML processing must be reviewed separately."}


def inspect_shell_dangerous_patterns(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    patterns = [(r"\bcurl\b[^|\n]*\|\s*(?:sh|bash)", "Remote script piped to shell"),
                (r"\bwget\b[^|\n]*\|\s*(?:sh|bash)", "Remote script piped to shell"),
                (r"\brm\s+-rf\s+/", "Recursive deletion from filesystem root"),
                (r"\bsudo\s+.*\|\s*(?:sh|bash)", "Privileged piped command")]
    for path in _matches(root, {".sh", ".bash"}):
        for number, line in enumerate(_read(path).splitlines(), 1):
            for pattern, label in patterns:
                if re.search(pattern, line):
                    rows.append({"file": _rel(path, root), "line": number, "finding": label, "evidence": core.redact(line.strip()[:160])})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False, "note": "Static shell pattern scan; variable expansion and sourced files are not resolved."}


def inspect_github_actions_pinning(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".yml", ".yaml"}):
        if ".github/workflows/" not in path.as_posix(): continue
        for number, line in enumerate(_read(path).splitlines(), 1):
            match = re.search(r"\buses:\s*([^\s#]+)", line)
            if match:
                ref = match.group(1).rsplit("@", 1)[-1]
                pinned = bool(re.fullmatch(r"[0-9a-fA-F]{40}", ref))
                rows.append({"file": _rel(path, root), "line": number, "action": match.group(1), "immutable_sha_pin": pinned})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "A 40-character SHA pin is immutable but still requires provenance and version review."}


def inspect_python_exception_bare_handlers(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                rows.append({"file": _rel(path, root), "line": node.lineno, "bare_except": True})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Bare except inventory; broad catches may be intentional but can hide process-control exceptions."}


def inspect_python_mutable_defaults(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): continue
            positional = list(node.args.defaults)
            kwonly = list(node.args.kw_defaults)
            defaults = positional + [x for x in kwonly if x is not None]
            for value in defaults:
                if isinstance(value, (ast.List, ast.Dict, ast.Set)):
                    rows.append({"file": _rel(path, root), "function": node.name, "line": value.lineno,
                                 "default_kind": type(value).__name__})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Literal mutable defaults only; calls returning mutable objects are not inferred."}


def inspect_config_duplicate_keys(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".json"}):
        text = _read(path)
        try: json.loads(text)
        except ValueError: continue
        # Duplicate JSON object keys are detected with object_pairs_hook at every nesting level.
        duplicates: list[str] = []
        def hook(pairs):
            seen = set()
            for key, _ in pairs:
                if key in seen: duplicates.append(str(key))
                seen.add(key)
            return dict(pairs)
        try: json.loads(text, object_pairs_hook=hook)
        except ValueError: continue
        if duplicates:
            rows.append({"file": _rel(path, root), "duplicate_keys": sorted(set(duplicates))[:50], "count": len(duplicates)})
            if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "JSON duplicate-key check; YAML/TOML parsing is not included."}


def inspect_markdown_links(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    pattern = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
    for path in _matches(root, {".md", ".mdx"}):
        text = _read(path)
        for number, line in enumerate(text.splitlines(), 1):
            for match in pattern.finditer(line):
                target = match.group(1).strip("<>")
                if target.startswith(("http://", "https://", "mailto:", "#")): continue
                local = (path.parent / target.split("#", 1)[0]).resolve()
                exists = local.is_relative_to(root) and local.exists()
                rows.append({"file": _rel(path, root), "line": number, "target": target[:240], "local_target_exists": exists})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Inline Markdown links only; reference-style links, generated routes and URL encoding may be missed."}


def inspect_license_headers(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    license_files = [p for p in _files(root) if p.name.upper().startswith("LICENSE")]
    has_license = bool(license_files)
    for path in _matches(root, {".py", ".js", ".ts", ".go", ".rs", ".java", ".cs", ".sh"}):
        text = _read(path)
        first = "\n".join(text.splitlines()[:12])
        has_header = bool(re.search(r"(?i)copyright|SPDX-License-Identifier|licensed under", first))
        if not has_header:
            rows.append({"file": _rel(path, root), "header_present": False, "repository_license_present": has_license})
            if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Header inventory only; repository policy may not require per-file headers."}


def inspect_python_star_imports(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    for path in _matches(root, {".py", ".pyi"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names):
                rows.append({"file": _rel(path, root), "line": node.lineno, "module": node.module})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Static import inventory; package __all__ and runtime export behavior are not evaluated."}


def inspect_python_dynamic_execution(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    names = {"eval", "exec", "compile", "__import__"}
    for path in _matches(root, {".py"}):
        try: tree = ast.parse(_read(path))
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in names:
                rows.append({"file": _rel(path, root), "line": node.lineno, "call": node.func.id})
                if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "Static call inventory; trusted constant use and input provenance require manual review."}


def inspect_frontend_storage_apis(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    patterns = [(r"\blocalStorage\b", "localStorage"), (r"\bsessionStorage\b", "sessionStorage"),
                (r"\bindexedDB\b", "IndexedDB"), (r"\bdocument\.cookie\b", "document.cookie")]
    for path in _matches(root, {".js", ".jsx", ".ts", ".tsx", ".html"}):
        for number, line in enumerate(_read(path).splitlines(), 1):
            for pattern, label in patterns:
                if re.search(pattern, line):
                    rows.append({"file": _rel(path, root), "line": number, "api": label})
                    if len(rows) >= limit: return {"items": rows, "count": len(rows), "truncated": True}
    return {"items": rows, "count": len(rows), "truncated": False,
            "note": "API usage inventory only; data sensitivity, retention and browser security settings are not assessed."}


def inspect_http_security_headers(project_root: str | None = None, max_items: int = 200) -> dict[str, Any]:
    root = _root(project_root); rows = []; limit = max(1, min(int(max_items), LIMIT))
    headers = {"content-security-policy", "strict-transport-security", "x-content-type-options",
               "x-frame-options", "referrer-policy", "permissions-policy"}
    for path in _files(root):
        if path.name.lower() not in {"nginx.conf", "caddyfile", "web.config", "headers", "middleware.ts", "next.config.js"}: continue
        text = _read(path).lower()
        present = sorted(h for h in headers if h in text)
        rows.append({"file": _rel(path, root), "security_header_names_present": present,
                     "missing_from_common_set": sorted(headers - set(present))})
        if len(rows) >= limit: break
    return {"configs": rows, "count": len(rows),
            "note": "Configuration text scan only; headers may be added by upstream infrastructure or framework middleware."}


FUNCTIONS = {
    "inspect_python_type_hints": inspect_python_type_hints,
    "inspect_python_docstrings": inspect_python_docstrings,
    "inspect_python_async_patterns": inspect_python_async_patterns,
    "inspect_python_subprocess_usage": inspect_python_subprocess_usage,
    "inspect_python_unsafe_deserialization": inspect_python_unsafe_deserialization,
    "inspect_javascript_dangerous_apis": inspect_javascript_dangerous_apis,
    "inspect_npm_scripts": inspect_npm_scripts,
    "inspect_tsconfig": inspect_tsconfig,
    "inspect_openapi_documents": inspect_openapi_documents,
    "inspect_sql_injection_patterns": inspect_sql_injection_patterns,
    "inspect_secret_file_candidates": inspect_secret_file_candidates,
    "inspect_container_healthchecks": inspect_container_healthchecks,
    "inspect_kubernetes_manifests": inspect_kubernetes_manifests,
    "inspect_terraform_resources": inspect_terraform_resources,
    "inspect_sbom_files": inspect_sbom_files,
    "inspect_test_skip_markers": inspect_test_skip_markers,
    "inspect_xml_configs": inspect_xml_configs,
    "inspect_shell_dangerous_patterns": inspect_shell_dangerous_patterns,
    "inspect_github_actions_pinning": inspect_github_actions_pinning,
    "inspect_python_exception_bare_handlers": inspect_python_exception_bare_handlers,
    "inspect_python_mutable_defaults": inspect_python_mutable_defaults,
    "inspect_config_duplicate_keys": inspect_config_duplicate_keys,
    "inspect_markdown_links": inspect_markdown_links,
    "inspect_license_headers": inspect_license_headers,
    "inspect_python_star_imports": inspect_python_star_imports,
    "inspect_python_dynamic_execution": inspect_python_dynamic_execution,
    "inspect_frontend_storage_apis": inspect_frontend_storage_apis,
    "inspect_http_security_headers": inspect_http_security_headers,
}

_DESCRIPTIONS = {
    "inspect_python_type_hints": "Inventory public Python functions with missing parameter or return annotations; static only.",
    "inspect_python_docstrings": "Find public Python functions and classes without docstrings.",
    "inspect_python_async_patterns": "Find possible blocking time or subprocess calls inside async Python functions.",
    "inspect_python_subprocess_usage": "Inventory Python process-launch calls and explicit shell=True use for security review.",
    "inspect_python_unsafe_deserialization": "Find common Python pickle, YAML, marshal and framework deserialization calls.",
    "inspect_javascript_dangerous_apis": "Find common JavaScript dynamic execution and HTML injection APIs.",
    "inspect_npm_scripts": "List package.json scripts as redacted text; never executes them.",
    "inspect_tsconfig": "Summarize selected TypeScript compiler strictness and module options.",
    "inspect_openapi_documents": "Inventory OpenAPI/Swagger documents and parse JSON specifications without network access.",
    "inspect_sql_injection_patterns": "Find heuristic SQL interpolation and concatenation patterns without contacting a database.",
    "inspect_secret_file_candidates": "List likely credential-bearing filenames without opening their contents.",
    "inspect_container_healthchecks": "Check Dockerfiles for healthchecks, non-root USER directives and base image names.",
    "inspect_kubernetes_manifests": "Inventory Kubernetes resource kinds and a few risky configuration indicators.",
    "inspect_terraform_resources": "Inventory Terraform resources, modules and providers without initializing or applying.",
    "inspect_sbom_files": "Locate SBOM artifacts by filename; does not validate provenance or vulnerabilities.",
    "inspect_test_skip_markers": "Find skip, xfail, disabled and TODO markers in likely test files.",
    "inspect_xml_configs": "Find XML DOCTYPE and external entity declarations that warrant parser-hardening review.",
    "inspect_shell_dangerous_patterns": "Find selected risky shell command patterns without executing scripts.",
    "inspect_github_actions_pinning": "Check whether GitHub Actions references use immutable 40-character commit SHAs.",
    "inspect_python_exception_bare_handlers": "Find bare except handlers in Python source.",
    "inspect_python_mutable_defaults": "Find literal mutable list, dict and set defaults in Python functions.",
    "inspect_config_duplicate_keys": "Detect duplicate keys in JSON configuration files.",
    "inspect_markdown_links": "Check relative inline Markdown links against files inside the project root.",
    "inspect_license_headers": "Inventory source files without a common SPDX or copyright header.",
    "inspect_python_star_imports": "Find Python star imports that obscure module dependencies.",
    "inspect_python_dynamic_execution": "Find eval, exec, compile and dynamic import call sites in Python.",
    "inspect_frontend_storage_apis": "Inventory browser local/session storage, IndexedDB and document.cookie usage.",
    "inspect_http_security_headers": "Find common HTTP security-header names in server and proxy configuration files.",
}

def list_tools() -> list[dict[str, Any]]:
    result = []
    for name, function in FUNCTIONS.items():
        properties = {}
        for parameter in inspect.signature(function).parameters.values():
            if parameter.name == "project_root":
                properties[parameter.name] = {"type": "string"}
            elif parameter.name in {"max_items", "max_results"}:
                properties[parameter.name] = {"type": "integer"}
        result.append({"name": name, "description": _DESCRIPTIONS[name],
                       "inputSchema": {"type": "object", "properties": properties, "required": []}})
    return result

def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name not in FUNCTIONS:
        raise ValueError(f"Unknown quality audit tool: {name}")
    return core._safe(FUNCTIONS[name](**(arguments or {})))
