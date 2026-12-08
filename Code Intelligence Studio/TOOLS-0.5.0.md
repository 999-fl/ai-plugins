# Code Intelligence Studio 0.5.0 — expanded MCP tools

This release expands the separately runnable local MCP server from 12 to 20 tools.

## New tools

| Tool | Purpose |
|---|---|
| `search_project` | Literal/regex search across source and selected project files |
| `find_symbols` | Locate functions, classes and type declarations |
| `inspect_project_guidance` | Read AGENTS, README, contribution and build guidance |
| `inspect_ci_workflows` | Inspect GitHub Actions workflow definitions |
| `inspect_git_history` | Read recent commit subjects and dates |
| `check_toolchain` | Check installed language/tool versions |
| `run_quality_check` | Run fixed allowlisted lint, type-check, build and static checks |
| `write_project_file` | Create or hash-guard update a project file when explicitly enabled |

## Existing tools

The original 12 tools remain: static code analysis, code review, test-plan generation, approach comparison, test execution, project inspection, bounded file reads, dependency manifest inspection, complexity analysis, Git diff/status inspection, error explanation, and secret scanning.

## Server configuration

Set `CODE_INTELLIGENCE_PROJECT_ROOT` to an explicit project directory. The server refuses project operations without a valid root. Writes are disabled by default; set `CODE_INTELLIGENCE_ALLOW_WRITES=1` only when you deliberately want guarded file writes. Example configuration is in `config/server.env.example`.

The server uses stdio MCP and has no runtime dependencies beyond Python 3.11+. It does not provide a shell tool, arbitrary command execution, network access, dependency installation, deployment, or privilege escalation. The named quality checks are fixed command presets, but builds/lint tools can execute project-defined configuration and are not a security sandbox.

## Important host integration boundary

Adding tools to this Python MCP server does not automatically connect it to the ChatGPT plugin. The server must be installed/run and connected through a host that supports MCP server connections. The packaged plugin skills can guide workflows, but they do not themselves expose these local server tools.
