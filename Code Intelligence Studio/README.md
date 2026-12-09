# Code Intelligence Studio 0.8.0

Cloud-first private engineering workspace. The cloud PWA runs on a persistent host so it remains available while your personal devices are offline. The optional local STDIO MCP mode remains available.

ChatGPT-first engineering intelligence for repository investigation, implementation planning, code review, debugging, testing, security, release readiness and configurable workflows. Includes 56 tools in the optional local MCP server and a specialist skill library.


## Cloud PWA (0.8.0)

The cloud edition adds an authenticated Android-first PWA, a remote API exposing the complete registered tool catalogue, bounded GitHub repository snapshot import, persistent volume storage and an optional HTTP MCP endpoint. It is designed for a private single-owner deployment and does not require a home PC to remain powered on.

Run [Deploy-Code-Intelligence-Studio.ps1](../Deploy-Code-Intelligence-Studio.ps1) on Windows for the guided one-file cloud deployment, then install the HTTPS PWA on Android or Windows. See [CLOUD-DEPLOYMENT.md](CLOUD-DEPLOYMENT.md) for details. Cloud file-write and test/quality tools execute with the service user's permissions; this is not a disposable sandbox. Only import trusted repositories and review tool arguments. Imported snapshots and SQLite memory remain private to the deployment; SQLite is not encrypted by this package. This is an early single-owner release, not a multi-user SaaS or a permanently free hosting guarantee.

The PWA can be installed from Chrome on Android using Install app / Add to Home screen, and is also usable from Windows and any modern browser. ChatGPT's native Android app does not currently support connecting a custom MCP server, so the PWA is the Android user interface; the optional MCP endpoint is for compatible MCP clients.

## 0.7.4 additions

`triage_test_failures` parses supplied pytest, unittest, Jest or generic test output into concise failure records, redacted excerpts, observed counts and cautious next steps. It never executes tests or claims to prove root cause. `find_python_callers` adds bounded AST-based caller lookup with file, line and enclosing-scope evidence without importing or executing project code. The `test-failure-triage` and `python-call-tracing` skills guide ChatGPT to verify these static findings against current source and reproduce failures before proposing fixes.

## 0.7.3 additions

The five persistent-memory tools extend the existing 49-tool suite. A local SQLite engine stores useful facts, preferences, architecture, decisions, fixes, failed approaches, progress, blockers, lessons and handover notes. It deduplicates normalized repeats, supports explicit updates/deletion, and ranks searches by keyword relevance, project match, importance, recency and recent corrections. Memory is independent of stdio transport and uses only the Python standard library.

The `persistent-memory` specialist skill encourages implicit use where supported. It asks ChatGPT to search connected memory at the start of relevant work, verify potentially stale details, and save concise verified outcomes. A plugin cannot independently read ChatGPT account history: memory spans conversations only when the connected MCP server uses the same database and those conversations invoke its tools.

## Reasoning and orchestration

Use adaptive Quick / Standard / Deep / Autonomous modes. Define acceptance criteria, separate evidence from assumptions, trace interfaces and data flow, compare material alternatives, test counterexamples, implement minimal coherent changes, verify with real checks, and perform independent architecture/security/test/release reviews. Use true parallel agents only when the host actually exposes them. Provide concise decision records, evidence, uncertainty and verification—not hidden chain-of-thought.

Project profiles customise autonomy, reasoning depth, quality gates, review strictness, tool preferences, model-selection recommendations and output format. Model preferences are advisory: the plugin cannot change the model selected by ChatGPT, unlock permissions, create agent capabilities or bypass host restrictions.

## Local MCP server and persistent storage

Python 3.11+; no runtime dependencies. Install the package and run `code-intelligence-mcp` or `python -m code_intelligence_mcp`. Set `CODE_INTELLIGENCE_PROJECT_ROOT` to the project directory. See `config/server.env.example` and `TOOLS-0.7.4.md`.

The database defaults to `%LOCALAPPDATA%\CodeIntelligenceStudio\memory.sqlite3` on Windows and `$XDG_DATA_HOME/CodeIntelligenceStudio/memory.sqlite3` on Linux/macOS (falling back to `~/.local/share/CodeIntelligenceStudio/memory.sqlite3`). Set `CODE_INTELLIGENCE_MEMORY_DB` to override the file location. On POSIX, the database file is restricted to the current user where supported. **SQLite storage is not encrypted by this implementation.** Common credential patterns are redacted before persistence; do not submit secrets or rely on redaction as a substitute for avoiding them.

Use `memory_list` and `memory_stats` to inspect stored information. `memory_delete` permanently removes one selected entry using its returned `memory_id`. `memory_search` accepts an optional project filter; it can also return project-independent memories.

### Windows installation

In PowerShell, install Python 3.11 or later, then from the extracted package directory run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
$env:CODE_INTELLIGENCE_PROJECT_ROOT = "C:\path\to\your\project"
# Optional: set a custom persistent-memory database file.
$env:CODE_INTELLIGENCE_MEMORY_DB = "$env:LOCALAPPDATA\CodeIntelligenceStudio\memory.sqlite3"
code-intelligence-mcp
```

The default database location needs no environment override. Keep the server process running while the host uses its stdio MCP connection.

The server's tools operate within the configured project root and apply bounded file/output limits. Existing writes remain disabled unless explicitly enabled with `CODE_INTELLIGENCE_ALLOW_WRITES=1`; updates require the observed SHA-256. No unrestricted shell, network fetch, dependency installation, deployment or privilege escalation is added.

## Important integration boundary

This package contains ChatGPT skills/instructions and a separately runnable stdio MCP server. Updating the package does not automatically connect that server or expose its local tools in ChatGPT. Configure a supported MCP connection in the host and verify the discovered tool list. Memories are available to ChatGPT only through connected MCP invocations; unprovided conversations are not read or indexed. Test/build/quality commands execute repository code with the server user's permissions and are not a sandbox.

## Verification

Run `python -m unittest discover -s tests -v`. Tests cover memory persistence, migrations, deduplication, ranking, project isolation, secret redaction, deletion, test-log parsing, MCP registration, and compatibility with all 49 existing engineering tools. Heuristic checks are indicators, not authoritative security, accessibility, coverage or release certifications.
