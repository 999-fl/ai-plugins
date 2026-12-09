"""Discoverable specialist skills exposed through cloud API and MCP."""
from __future__ import annotations
import os
import re
from pathlib import Path
from typing import Any

_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")

def _root() -> Path:
    configured = os.environ.get("CODE_INTELLIGENCE_SKILLS_DIR")
    candidates = ([Path(configured)] if configured else []) + [
        Path(__file__).resolve().parent.parent / "skills",
        Path.cwd() / "skills",
    ]
    for candidate in candidates:
        try:
            root = candidate.expanduser().resolve(strict=True)
            if root.is_dir():
                return root
        except OSError:
            continue
    raise FileNotFoundError("Specialist skills directory is unavailable.")

def _files() -> list[tuple[str, Path]]:
    root = _root()
    result = []
    for folder in sorted(root.iterdir(), key=lambda p: p.name):
        if not folder.is_dir() or folder.is_symlink() or not _SLUG.fullmatch(folder.name):
            continue
        path = folder / "SKILL.md"
        if path.is_file() and not path.is_symlink():
            result.append((folder.name, path))
    return result

def list_skills() -> list[dict[str, Any]]:
    skills = []
    for slug, path in _files():
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        description = ""
        for line in content.splitlines():
            if line.lower().startswith("description:"):
                description = line.split(":", 1)[1].strip().strip('"').strip("'")
                break
        skills.append({"name": slug, "description": description or slug.replace("-", " "),
                       "uri": f"cis://skills/{slug}/SKILL.md", "bytes": path.stat().st_size})
    return skills

def get_skill(name: str) -> dict[str, Any]:
    if not isinstance(name, str) or not _SLUG.fullmatch(name):
        raise ValueError("Invalid skill name.")
    for slug, path in _files():
        if slug == name:
            return {"name": slug, "uri": f"cis://skills/{slug}/SKILL.md",
                    "content": path.read_text(encoding="utf-8")}
    raise FileNotFoundError(name)

def list_resources() -> list[dict[str, Any]]:
    return [{"uri": item["uri"], "name": item["name"], "description": item["description"],
             "mimeType": "text/markdown"} for item in list_skills()]

def read_resource(uri: str) -> dict[str, str]:
    if not isinstance(uri, str) or not uri.startswith("cis://skills/"):
        raise ValueError("Unsupported skill resource URI.")
    parts = uri.removeprefix("cis://skills/").split("/")
    if len(parts) != 2 or parts[1] != "SKILL.md":
        raise ValueError("Invalid skill resource URI.")
    skill = get_skill(parts[0])
    return {"uri": skill["uri"], "mimeType": "text/markdown", "text": skill["content"]}

def list_prompts() -> list[dict[str, Any]]:
    return [{"name": item["name"], "description": item["description"], "arguments": []}
            for item in list_skills()]

def get_prompt(name: str) -> dict[str, Any]:
    skill = get_skill(name)
    return {"description": f"Apply the {name} specialist skill.",
            "messages": [{"role": "user", "content": {"type": "text", "text": skill["content"]}}]}


def instruction_catalog() -> str:
    """Compact index that prompts MCP clients to select and load relevant skills automatically."""
    entries = list_skills()
    index = "; ".join(f"{item['name']}: {item['description']}" for item in entries)
    return (
        "Before substantial engineering work, automatically choose the relevant specialist skill or skills "
        "from this catalogue; do not wait for the user to request or install a skill. Read each selected "
        "skill's full cis:// URI using resources/read and apply its workflow. Combine skills when useful. "
        "Skill bodies are loaded on demand to preserve context. Available skills: " + index
    )
