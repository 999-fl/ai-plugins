"""Static Python call-site lookup; source is parsed but never executed."""
from __future__ import annotations

import ast
from typing import Any

from . import core, memory

MAX_SYMBOL_LENGTH = 200
MAX_CALL_SITES = 500
MAX_CONTEXT_LENGTH = 250


def find_python_callers(
    symbol: str,
    project_root: str | None = None,
    max_results: int = 100,
) -> dict[str, Any]:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string.")
    symbol = symbol.strip()
    if len(symbol) > MAX_SYMBOL_LENGTH:
        raise ValueError(f"symbol must be at most {MAX_SYMBOL_LENGTH} characters.")
    if not symbol.isidentifier():
        raise ValueError("symbol must be a Python identifier.")
    if type(max_results) is not int or not 1 <= max_results <= MAX_CALL_SITES:
        raise ValueError(f"max_results must be an integer from 1 to {MAX_CALL_SITES}.")

    root = core._root(project_root)
    matches: list[dict[str, Any]] = []
    match_count = 0
    files_scanned = 0
    parse_errors = 0
    for path in core._walk(root):
        if path.suffix.lower() not in {".py", ".pyi"}:
            continue
        try:
            source = core._read_text(path)
        except (OSError, ValueError):
            continue
        files_scanned += 1
        try:
            tree = ast.parse(source, filename=path.relative_to(root).as_posix())
        except SyntaxError:
            parse_errors += 1
            continue

        parents: dict[ast.AST, ast.AST] = {}
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                parents[child] = parent
        lines = source.splitlines()
        call_nodes = sorted(
            (node for node in ast.walk(tree) if isinstance(node, ast.Call)),
            key=lambda node: (node.lineno, node.col_offset),
        )
        for node in call_nodes:
            if isinstance(node.func, ast.Name):
                if node.func.id != symbol:
                    continue
                strategy = "direct_name"
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr != symbol:
                    continue
                strategy = "attribute_name"
            else:
                continue

            scope: list[str] = []
            ancestor = parents.get(node)
            while ancestor is not None:
                if isinstance(ancestor, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    scope.append(ancestor.name)
                elif isinstance(ancestor, ast.Lambda):
                    scope.append(f"lambda@{ancestor.lineno}")
                ancestor = parents.get(ancestor)
            try:
                callee = ast.unparse(node.func)
            except (AttributeError, ValueError):
                callee = symbol
            match_count += 1
            if len(matches) < max_results:
                matches.append(
                    {
                        "symbol": memory.redact_secrets(symbol),
                        "caller": memory.redact_secrets(".".join(reversed(scope)) or "<module>"),
                        "callee_expression": memory.redact_secrets(callee[:MAX_SYMBOL_LENGTH]),
                        "match_type": strategy,
                        "path": path.relative_to(root).as_posix(),
                        "line": node.lineno,
                        "evidence": memory.redact_secrets(
                            lines[node.lineno - 1].strip()[:MAX_CONTEXT_LENGTH]
                        ),
                    }
                )
    return {
        "symbol": symbol,
        "call_sites": matches[:max_results],
        "count": match_count,
        "truncated": match_count > max_results,
        "files_scanned": files_scanned,
        "parse_errors": parse_errors,
        "analysis": (
            "AST call-site matches by direct name or attribute name. Attribute matches may "
            "refer to unrelated methods; aliases, reflection, dynamic dispatch and generated "
            "calls can be missed. Verify each result against its definition."
        ),
        "code_executed": False,
        "network_accessed": False,
    }


TOOL_FUNCTIONS = {"find_python_callers": find_python_callers}
TOOL_SCHEMAS = {
    "find_python_callers": {
        "type": "object",
        "properties": {
            "symbol": {"type": "string", "maxLength": MAX_SYMBOL_LENGTH},
            "project_root": {"type": "string"},
            "max_results": {"type": "integer", "minimum": 1, "maximum": MAX_CALL_SITES},
        },
        "required": ["symbol"],
    }
}
TOOL_DESCRIPTIONS = {
    "find_python_callers": "Find bounded Python AST call sites by direct or attribute name, with caller scope and file/line evidence. Parses but never executes project code; validate dynamic/aliased calls manually."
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


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown call-graph tool: {name}")
    return core._safe(TOOL_FUNCTIONS[name](**(arguments or {})))
