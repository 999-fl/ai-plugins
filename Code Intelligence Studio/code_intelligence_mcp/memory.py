"""SQLite-backed persistent memory, independent of the MCP transport."""
from __future__ import annotations

import hashlib
import os
import platform
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA_VERSION = 2
MAX_CONTENT_LENGTH = 8_000
MAX_QUERY_LENGTH = 500
MAX_SOURCE_LENGTH = 300
MAX_PROJECT_LENGTH = 300
MAX_CANDIDATES = 5_000
MAX_SEARCH_RESULTS = 10
MAX_LIST_RESULTS = 50
MEMORY_CATEGORIES = (
    "fact",
    "preference",
    "architecture",
    "decision",
    "fix",
    "failed_approach",
    "progress",
    "blocker",
    "lesson",
    "handover",
    "correction",
)

_PRIVATE_KEY = re.compile(
    r"(?is)-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----.*?"
    r"(?:-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----|$)"
)
_SECRET_PATTERNS = (
    (re.compile(r"(?is)-----BEGIN PGP PRIVATE KEY BLOCK-----.*?(?:-----END PGP PRIVATE KEY BLOCK-----|$)"), "[REDACTED PRIVATE KEY]"),
    (re.compile(r"(?i)\bAKIA[0-9A-Z]{16}\b"), "[REDACTED]"),
    (re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"), "[REDACTED]"),
    (re.compile(r"(?i)\bsk-[A-Za-z0-9_-]{20,}\b"), "[REDACTED]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)\bBasic\s+[A-Za-z0-9+/=]{12,}"), "Basic [REDACTED]"),
    (re.compile(r"(?im)^\s*(?:Cookie|Set-Cookie)\s*:\s*.*$"), "Cookie: [REDACTED]"),
    (
        re.compile(
            r"(?i)\b([A-Za-z0-9_.-]*(?:password|passwd|secret|api[_-]?key|cookie|"
            r"access[_-]?token|refresh[_-]?token|auth[_-]?token|token|"
            r"session(?:[_-]?id)?|private[_-]?key|credential)[A-Za-z0-9_.-]*)"
            r"(\s*[:=]\s*['\"]?)([^'\"\s,;}{]{4,})"
        ),
        None,
    ),
    (re.compile(r"(?i)(https?://[^:/@\s]+:)[^@\s]+(@)"), r"\1[REDACTED]\2"),
)
_TOKEN_PATTERN = re.compile(r"[\w-]+", re.UNICODE)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _normalise(value: str) -> str:
    return " ".join(value.casefold().split())


def redact_secrets(value: str) -> str:
    """Redact common credential forms before they can reach SQLite."""
    value = _PRIVATE_KEY.sub("[REDACTED PRIVATE KEY]", value)
    for pattern, replacement in _SECRET_PATTERNS:
        if replacement is None:
            value = pattern.sub(lambda match: f"{match.group(1)}{match.group(2)}[REDACTED]", value)
        else:
            value = pattern.sub(replacement, value)
    return value


def _clean_text(name: str, value: str, maximum: int, *, required: bool = False) -> tuple[str | None, bool]:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string.")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{name} must not be empty.")
    if len(value) > maximum:
        raise ValueError(f"{name} must be at most {maximum} characters.")
    redacted = redact_secrets(value)
    return (redacted or None), redacted != value


def default_database_path() -> Path:
    override = os.environ.get("CODE_INTELLIGENCE_MEMORY_DB")
    if override:
        return Path(override).expanduser().absolute()
    if platform.system() == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "CodeIntelligenceStudio" / "memory.sqlite3"


class MemoryStore:
    """A local SQLite memory store with in-place, versioned schema migrations."""

    def __init__(self, database_path: str | os.PathLike[str] | None = None):
        self._managed_directory = database_path is None
        self._uses_onedrive = self._managed_directory and bool(
            os.environ.get("ONEDRIVE_CLIENT_ID") and os.environ.get("ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN")
        )
        self.database_path = (
            Path(database_path).expanduser().absolute()
            if database_path is not None
            else default_database_path()
        )

    def _connect(self) -> sqlite3.Connection:
        path = self.database_path
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        if os.name != "nt" and self._managed_directory:
            os.chmod(path.parent, 0o700)
        if path.is_symlink():
            raise ValueError("The memory database path must not be a symbolic link.")
        if path.exists() and not path.is_file():
            raise ValueError("The memory database path must be a regular file.")
        if os.name != "nt":
            try:
                descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(descriptor)
            os.chmod(path, 0o600)

        use_onedrive = self._managed_directory and bool(
            os.environ.get("ONEDRIVE_CLIENT_ID") and os.environ.get("ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN")
        )
        if use_onedrive:
            from .onedrive import _client
            connection = _client().open_sqlite("memory/memory.sqlite3.enc", path, "memory-database-v1", timeout=5)
        else:
            connection = sqlite3.connect(path, timeout=5)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.execute("PRAGMA journal_mode = DELETE")
            self._migrate(connection)
            if os.name != "nt":
                os.chmod(path, 0o600)
        except Exception:
            if hasattr(connection, "abort"):
                connection.abort()
            else:
                connection.close()
            raise
        return connection

    @staticmethod
    def _migrate(connection: sqlite3.Connection) -> None:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if version > SCHEMA_VERSION:
            raise RuntimeError(
                f"Memory database schema version {version} is newer than supported "
                f"version {SCHEMA_VERSION}."
            )
        if version == SCHEMA_VERSION:
            return

        # The first version read above is a fast path for already-current databases.
        # Another process/thread may have migrated the schema after that read, so
        # re-read the version only after acquiring SQLite's exclusive migration lock.
        connection.execute("BEGIN EXCLUSIVE")
        try:
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"Memory database schema version {version} is newer than supported "
                    f"version {SCHEMA_VERSION}."
                )
            if version == SCHEMA_VERSION:
                connection.commit()
                return
            if version < 1:
                connection.execute(
                    """
                    CREATE TABLE memories (
                        id TEXT PRIMARY KEY,
                        content TEXT NOT NULL,
                        category TEXT NOT NULL,
                        project TEXT,
                        importance INTEGER NOT NULL CHECK (importance BETWEEN 1 AND 5),
                        source TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                version = 1
                connection.execute("PRAGMA user_version = 1")
            if version < 2:
                connection.execute(
                    "ALTER TABLE memories ADD COLUMN content_hash TEXT NOT NULL DEFAULT ''"
                )
                rows = connection.execute("SELECT id, content FROM memories").fetchall()
                for row in rows:
                    digest = hashlib.sha256(_normalise(row["content"]).encode("utf-8")).hexdigest()
                    connection.execute(
                        "UPDATE memories SET content_hash = ? WHERE id = ?",
                        (digest, row["id"]),
                    )
                connection.execute(
                    "CREATE INDEX idx_memories_dedupe "
                    "ON memories(content_hash, category, project)"
                )
                connection.execute(
                    "CREATE INDEX idx_memories_updated ON memories(updated_at DESC)"
                )
                connection.execute(
                    "CREATE INDEX idx_memories_project ON memories(project, category)"
                )
                connection.execute("PRAGMA user_version = 2")
            connection.commit()
        except Exception:
            connection.rollback()
            raise

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def save(
        self,
        content: str,
        category: str = "fact",
        project: str | None = None,
        importance: int = 3,
        source: str | None = None,
        memory_id: str | None = None,
    ) -> dict[str, Any]:
        clean_content, content_redacted = _clean_text(
            "content", content, MAX_CONTENT_LENGTH, required=True
        )
        clean_project: str | None = None
        project_redacted = False
        if project is not None:
            clean_project, project_redacted = _clean_text(
                "project", project, MAX_PROJECT_LENGTH
            )
        clean_source: str | None = None
        source_redacted = False
        if source is not None:
            clean_source, source_redacted = _clean_text(
                "source", source, MAX_SOURCE_LENGTH
            )
        if category not in MEMORY_CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(MEMORY_CATEGORIES)}.")
        if type(importance) is not int or not 1 <= importance <= 5:
            raise ValueError("importance must be an integer from 1 to 5.")
        if memory_id is not None and (
            not isinstance(memory_id, str) or not memory_id or len(memory_id) > 64
        ):
            raise ValueError("memory_id must be a non-empty ID of at most 64 characters.")

        assert clean_content is not None
        now = _utc_now()
        normalized_content = _normalise(clean_content)
        digest = hashlib.sha256(normalized_content.encode("utf-8")).hexdigest()
        redactions_applied = content_redacted or project_redacted or source_redacted

        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if memory_id is not None:
                existing = connection.execute(
                    "SELECT created_at FROM memories WHERE id = ?", (memory_id,)
                ).fetchone()
                if existing is None:
                    raise ValueError("The selected memory does not exist.")
                connection.execute(
                    """
                    UPDATE memories
                    SET content = ?, category = ?, project = ?, importance = ?, source = ?,
                        updated_at = ?, content_hash = ?
                    WHERE id = ?
                    """,
                    (
                        clean_content,
                        category,
                        clean_project,
                        importance,
                        clean_source,
                        now,
                        digest,
                        memory_id,
                    ),
                )
                saved_id = memory_id
                created = False
                duplicate = False
            else:
                existing = connection.execute(
                    """
                    SELECT id FROM memories
                    WHERE content_hash = ? AND category = ? AND project IS ?
                    ORDER BY updated_at DESC LIMIT 1
                    """,
                    (digest, category, clean_project),
                ).fetchone()
                if existing is not None:
                    saved_id = existing["id"]
                    connection.execute(
                        """
                        UPDATE memories
                        SET content = ?, importance = ?, source = COALESCE(?, source), updated_at = ?,
                            content_hash = ?
                        WHERE id = ?
                        """,
                        (clean_content, importance, clean_source, now, digest, saved_id),
                    )
                    created = False
                    duplicate = True
                else:
                    saved_id = uuid.uuid4().hex
                    connection.execute(
                        """
                        INSERT INTO memories
                            (id, content, category, project, importance, source,
                             created_at, updated_at, content_hash)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            saved_id,
                            clean_content,
                            category,
                            clean_project,
                            importance,
                            clean_source,
                            now,
                            now,
                            digest,
                        ),
                    )
                    created = True
                    duplicate = False

        return {
            "memory_id": saved_id,
            "created": created,
            "duplicate_updated": duplicate,
            "updated": not created,
            "category": category,
            "project": clean_project,
            "importance": importance,
            "stored_content": clean_content[:500],
            "updated_at": now,
            "redactions_applied": redactions_applied,
        }

    @staticmethod
    def _validate_category(category: str | None) -> str | None:
        if category is not None and category not in MEMORY_CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(MEMORY_CATEGORIES)}.")
        return category

    @staticmethod
    def _validate_project(project: str | None) -> str | None:
        if project is None:
            return None
        clean_project, _ = _clean_text("project", project, MAX_PROJECT_LENGTH, required=True)
        return clean_project

    def search(
        self,
        query: str,
        project: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        query, _ = _clean_text("query", query, MAX_QUERY_LENGTH, required=True)
        assert query is not None
        project = self._validate_project(project)
        category = self._validate_category(category)
        if type(limit) is not int or not 1 <= limit <= MAX_SEARCH_RESULTS:
            raise ValueError(f"limit must be an integer from 1 to {MAX_SEARCH_RESULTS}.")
        terms = list(dict.fromkeys(_TOKEN_PATTERN.findall(query.casefold())))[:20]
        if not terms:
            raise ValueError("query must contain at least one searchable word.")

        clauses = " OR ".join(
            "(content LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\' "
            "OR COALESCE(project, '') LIKE ? ESCAPE '\\' OR COALESCE(source, '') LIKE ? ESCAPE '\\')"
            for _ in terms
        )
        parameters: list[Any] = []
        for term in terms:
            escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            parameters.extend((pattern, pattern, pattern, pattern))
        filters = [clauses]
        if project is not None:
            filters.append("(project IS NULL OR project = ? COLLATE NOCASE)")
            parameters.append(project)
        if category is not None:
            filters.append("category = ?")
            parameters.append(category)
        statement = (
            "SELECT id, content, category, project, importance, source, created_at, updated_at "
            f"FROM memories WHERE {' AND '.join(filters)} "
            "ORDER BY updated_at DESC LIMIT ?"
        )
        parameters.append(MAX_CANDIDATES)

        with self._connection() as connection:
            rows = connection.execute(statement, parameters).fetchall()

        now = datetime.now(timezone.utc)
        ranked: list[tuple[float, sqlite3.Row]] = []
        query_terms = set(terms)
        for row in rows:
            if project is not None and row["project"] is not None:
                if _normalise(row["project"]) != _normalise(project):
                    continue
            content = row["content"]
            searchable = _normalise(
                f"{content} {row['category']} {row['project'] or ''} {row['source'] or ''}"
            )
            matching_terms = sum(1 for term in query_terms if term in searchable)
            if not matching_terms:
                continue
            score = matching_terms * 3.0
            score += min(4, sum(searchable.count(term) for term in query_terms)) * 0.25
            if _normalise(query) in searchable:
                score += 3.0
            if project is not None and row["project"] is not None:
                score += 12.0
            score += row["importance"] * 0.35
            if row["category"] == "correction":
                score += 4.0
            try:
                updated = datetime.fromisoformat(row["updated_at"].replace("Z", "+00:00"))
                age = max(0.0, (now - updated).total_seconds())
                score += 4.0 * (0.5 ** (age / timedelta(days=30).total_seconds()))
            except (TypeError, ValueError):
                pass
            ranked.append((score, row))

        ranked.sort(key=lambda result: (result[0], result[1]["updated_at"]), reverse=True)
        results = [
            {
                "memory_id": row["id"],
                "content": row["content"][:1_000],
                "truncated": len(row["content"]) > 1_000,
                "category": row["category"],
                "project": row["project"],
                "importance": row["importance"],
                "source": row["source"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "relevance_score": round(score, 3),
            }
            for score, row in ranked[:limit]
        ]
        return {
            "memories": results,
            "count": len(results),
            "query": query[:200],
            "project_filter": project,
            "candidate_limit": MAX_CANDIDATES,
        }

    def list(
        self,
        category: str | None = None,
        project: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        category = self._validate_category(category)
        project = self._validate_project(project)
        if type(limit) is not int or not 1 <= limit <= MAX_LIST_RESULTS:
            raise ValueError(f"limit must be an integer from 1 to {MAX_LIST_RESULTS}.")
        filters: list[str] = []
        parameters: list[Any] = []
        if category is not None:
            filters.append("category = ?")
            parameters.append(category)
        if project is not None:
            filters.append("project = ? COLLATE NOCASE")
            parameters.append(project)
        where = f" WHERE {' AND '.join(filters)}" if filters else ""
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT id, content, category, project, importance, source, created_at, updated_at "
                f"FROM memories{where} ORDER BY updated_at DESC LIMIT ?",
                (*parameters, limit),
            ).fetchall()
            total = connection.execute(
                f"SELECT COUNT(*) FROM memories{where}", parameters
            ).fetchone()[0]
        return {
            "memories": [
                {
                    "memory_id": row["id"],
                    "content": row["content"][:800],
                    "truncated": len(row["content"]) > 800,
                    "category": row["category"],
                    "project": row["project"],
                    "importance": row["importance"],
                    "source": row["source"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                }
                for row in rows
            ],
            "count": len(rows),
            "total_matching": total,
            "limit": limit,
        }

    def delete(self, memory_id: str) -> dict[str, Any]:
        if not isinstance(memory_id, str) or not memory_id or len(memory_id) > 64:
            raise ValueError("memory_id must be a non-empty ID of at most 64 characters.")
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            if cursor.rowcount == 0:
                raise ValueError("The selected memory does not exist.")
        return {"deleted": True, "memory_id": memory_id}

    def stats(self) -> dict[str, Any]:
        with self._connection() as connection:
            total = connection.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            rows = connection.execute(
                "SELECT category, COUNT(*) AS count FROM memories GROUP BY category ORDER BY category"
            ).fetchall()
        if self._uses_onedrive:
            from .onedrive import _client
            remote = _client().list_folder("memory")
            item = next((x for x in remote["items"] if x["name"] == "memory.sqlite3.enc"), None)
            database_bytes = item.get("size") if item else 0
            database_path = "OneDrive/Apps/Code Intelligence Studio/memory/memory.sqlite3.enc"
            privacy_note = "The persistent OneDrive SQLite database is AES-GCM encrypted; a temporary local working copy exists while a memory operation runs."
        else:
            database_bytes = self.database_path.stat().st_size if self.database_path.exists() else 0
            database_path = str(self.database_path)
            privacy_note = "Local SQLite storage is not encrypted by this implementation."
        return {
            "total_memories": total,
            "categories": {row["category"]: row["count"] for row in rows},
            "database_path": database_path,
            "database_bytes": database_bytes,
            "schema_version": SCHEMA_VERSION,
            "encrypted": self._uses_onedrive,
            "privacy_note": privacy_note,
        }


def _store() -> MemoryStore:
    return MemoryStore()


def memory_save(
    content: str,
    category: str = "fact",
    project: str | None = None,
    importance: int = 3,
    source: str | None = None,
    memory_id: str | None = None,
) -> dict[str, Any]:
    return _store().save(content, category, project, importance, source, memory_id)


def memory_search(
    query: str,
    project: str | None = None,
    category: str | None = None,
    limit: int = 5,
) -> dict[str, Any]:
    return _store().search(query, project, category, limit)


def memory_list(
    category: str | None = None, project: str | None = None, limit: int = 20
) -> dict[str, Any]:
    return _store().list(category, project, limit)


def memory_delete(memory_id: str) -> dict[str, Any]:
    return _store().delete(memory_id)


def memory_stats() -> dict[str, Any]:
    return _store().stats()


TOOL_FUNCTIONS = {
    "memory_save": memory_save,
    "memory_search": memory_search,
    "memory_list": memory_list,
    "memory_delete": memory_delete,
    "memory_stats": memory_stats,
}

TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "memory_save": {
        "type": "object",
        "properties": {
            "content": {"type": "string", "maxLength": MAX_CONTENT_LENGTH},
            "category": {"type": "string", "enum": list(MEMORY_CATEGORIES)},
            "project": {"type": "string", "maxLength": MAX_PROJECT_LENGTH},
            "importance": {"type": "integer", "minimum": 1, "maximum": 5},
            "source": {"type": "string", "maxLength": MAX_SOURCE_LENGTH},
            "memory_id": {"type": "string", "maxLength": 64},
        },
        "required": ["content"],
    },
    "memory_search": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "maxLength": MAX_QUERY_LENGTH},
            "project": {"type": "string", "maxLength": MAX_PROJECT_LENGTH},
            "category": {"type": "string", "enum": list(MEMORY_CATEGORIES)},
            "limit": {"type": "integer", "minimum": 1, "maximum": MAX_SEARCH_RESULTS},
        },
        "required": ["query"],
    },
    "memory_list": {
        "type": "object",
        "properties": {
            "category": {"type": "string", "enum": list(MEMORY_CATEGORIES)},
            "project": {"type": "string", "maxLength": MAX_PROJECT_LENGTH},
            "limit": {"type": "integer", "minimum": 1, "maximum": MAX_LIST_RESULTS},
        },
        "required": [],
    },
    "memory_delete": {
        "type": "object",
        "properties": {"memory_id": {"type": "string", "maxLength": 64}},
        "required": ["memory_id"],
    },
    "memory_stats": {"type": "object", "properties": {}, "required": []},
}

TOOL_DESCRIPTIONS = {
    "memory_save": "Save useful, non-sensitive knowledge to the configured persistent store (encrypted OneDrive app-folder in cloud mode, local SQLite in local mode); credentials are redacted and identical entries are deduplicated.",
    "memory_search": "Search bounded memories in the configured persistent store by keyword and optional project/category, prioritising relevance, matching projects, recent corrections and updates.",
    "memory_list": "Inspect saved memories in the configured persistent store with optional project/category filters and a bounded result count.",
    "memory_delete": "Permanently delete one selected memory by its ID from the configured persistent store.",
    "memory_stats": "Show memory counts, categories, schema version and storage path, including whether the persistent database is encrypted.",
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
        raise ValueError(f"Unknown memory tool: {name}")
    return TOOL_FUNCTIONS[name](**(arguments or {}))
