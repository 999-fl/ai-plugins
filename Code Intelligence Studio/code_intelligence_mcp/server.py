"""Minimal MCP stdio server implementing the tools protocol."""
from __future__ import annotations
import json
import sys
from typing import Any
from . import __version__
from .extended import call_tool as extended_call_tool, list_tools as extended_list_tools
from . import orchestration, skills

PROTOCOL_VERSION = "2024-11-05"

def _reply(request_id: Any, result: Any = None, error: dict[str, Any] | None = None) -> dict[str, Any]:
    message: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
    message["error" if error else "result"] = error if error else result
    return message

def list_tools() -> list[dict[str, Any]]:
    return extended_list_tools() + orchestration.list_tools()

def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name in orchestration.FUNCTIONS:
        return orchestration.call_tool(name, arguments)
    return extended_call_tool(name, arguments)

def handle(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    request_id = message.get("id")
    params = message.get("params") or {}
    if method == "notifications/initialized": return None
    if method == "initialize":
        version = params.get("protocolVersion", PROTOCOL_VERSION)
        return _reply(request_id, {"protocolVersion": version if isinstance(version, str) else PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False},
                             "resources": {"subscribe": False, "listChanged": False},
                             "prompts": {"listChanged": False}},
            "serverInfo": {"name": "code-intelligence-mcp", "version": __version__},
            "instructions": "All registered engineering tools are available through tools/list. Discover specialist skills through resources/list and load complete instructions through resources/read; skill prompts are also available through prompts/list and prompts/get."})
    if method == "ping": return _reply(request_id, {})
    if method == "tools/list": return _reply(request_id, {"tools": list_tools()})
    if method == "resources/list": return _reply(request_id, {"resources": skills.list_resources()})
    if method == "resources/read":
        try: return _reply(request_id, {"contents": [skills.read_resource(params.get("uri"))]})
        except (ValueError, FileNotFoundError) as exc: return _reply(request_id, error={"code": -32602, "message": str(exc)})
    if method == "prompts/list": return _reply(request_id, {"prompts": skills.list_prompts()})
    if method == "prompts/get":
        try: return _reply(request_id, skills.get_prompt(params.get("name")))
        except (ValueError, FileNotFoundError) as exc: return _reply(request_id, error={"code": -32602, "message": str(exc)})
    if method == "tools/call":
        try:
            result = call_tool(params.get("name"), params.get("arguments") or {})
            return _reply(request_id, {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "structuredContent": result, "isError": False})
        except (ValueError, TypeError, OSError) as exc:
            result = {"error": str(exc), "error_type": type(exc).__name__}
            return _reply(request_id, {"content": [{"type": "text", "text": json.dumps(result)}], "structuredContent": result, "isError": True})
    if request_id is None: return None
    return _reply(request_id, error={"code": -32601, "message": f"Method not found: {method}"})

def main() -> None:
    for line in sys.stdin:
        message: dict[str, Any] = {}
        try:
            message = json.loads(line)
            if not isinstance(message, dict): raise ValueError("JSON-RPC message must be an object.")
            response = handle(message)
        except (json.JSONDecodeError, ValueError) as exc:
            response = _reply(None, error={"code": -32700, "message": f"Invalid JSON-RPC message: {exc}"})
        except Exception as exc:
            response = _reply(message.get("id"), error={"code": -32603, "message": f"Internal error: {type(exc).__name__}"})
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()

if __name__ == "__main__": main()
