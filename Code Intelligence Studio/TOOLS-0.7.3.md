# Code Intelligence Studio 0.7.3 — 54 local MCP tools

The 49 existing engineering tools are preserved. Five tools provide persistent local memory across ChatGPT conversations that invoke the connected MCP server:

| Tool | Purpose |
|---|---|
| `memory_save` | Save or update durable knowledge, deduplicating normalized repeats |
| `memory_search` | Search by keywords with project, importance, recency and correction ranking |
| `memory_list` | Inspect bounded memory entries, optionally filtered by project/category |
| `memory_delete` | Permanently delete one entry by its `memory_id` |
| `memory_stats` | Show counts, categories, schema version and storage path |

Memory records have an ID, content, category, optional project/source, importance, creation/update timestamps, and a normalized content hash. Categories include facts, preferences, architecture, decisions, fixes, failed approaches, progress, blockers, lessons, handovers and corrections. Inputs, result counts and returned content are bounded.

## Database location and permissions

The engine uses Python's built-in `sqlite3` library, with no added runtime dependency.

- Windows default: `%LOCALAPPDATA%\CodeIntelligenceStudio\memory.sqlite3`
- Linux/macOS default: `$XDG_DATA_HOME/CodeIntelligenceStudio/memory.sqlite3`, or `~/.local/share/CodeIntelligenceStudio/memory.sqlite3` when `XDG_DATA_HOME` is unset.
- Override: set `CODE_INTELLIGENCE_MEMORY_DB` to the desired database file.

On POSIX systems the database file is created with user-only permissions where supported. The database is **not encrypted** by this implementation. Do not store unnecessary sensitive personal information. Common passwords, API keys, access tokens, private keys and session-cookie forms are redacted before they are persisted; this detection is not exhaustive, so do not pass credentials to the tools.

Use `memory_list` or `memory_stats` to inspect stored data and `memory_delete` with an exact returned `memory_id` to remove one entry. Storage remains local; it is not transmitted by the memory engine.

## ChatGPT integration boundary

The `persistent-memory` skill encourages automatic invocation at the start of relevant tasks where the host supports implicit skill invocation. It directs ChatGPT to identify the project, search for relevant decisions/fixes/blockers, verify possibly stale memories against current evidence, and save concise verified results. It must not store hidden chain-of-thought; save user-facing decisions, evidence and conclusions instead.

The plugin cannot read a ChatGPT account's complete conversation history. Memories can span separate conversations only when the MCP server uses the same database and those conversations invoke its connected tools. Adding the tools or skill does not connect the local stdio server automatically. The same `MemoryStore` can be used by a future authenticated remote transport without changing the database layer.

## Windows setup

From the extracted package directory in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
$env:CODE_INTELLIGENCE_PROJECT_ROOT = "C:\path\to\your\project"
code-intelligence-mcp
```

The default database is under `%LOCALAPPDATA%`. To override it, set for example:

```powershell
$env:CODE_INTELLIGENCE_MEMORY_DB = "D:\CodeIntelligenceStudio\memory.sqlite3"
```

Use `python -m unittest discover -s tests -v` to run the package test suite.
