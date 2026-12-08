# Code Intelligence Studio 0.6.1

Adds 17 advanced read-only repository tools to the existing 20-tool local MCP server (37 total), plus 12 specialist engineering skills and a substantially expanded project profile.

## New MCP tools

`inspect_tree`, `read_project_files`, `inspect_test_inventory`, `inspect_coverage_report`, `inspect_api_surface`, `inspect_config_surface`, `inspect_docker_security`, `inspect_package_scripts`, `inspect_todo_debt`, `inspect_change_impact`, `inspect_file_history`, `inspect_dependency_risk`, `inspect_docs_links`, `inspect_duplicate_blocks`, `inspect_python_import_graph`, `inspect_error_handling`, `inspect_json_toml`.

All new tools are read-only. They use bounded file traversal, project-root validation and secret redaction where text is returned. Heuristic tools identify candidates, not proof. Dependency risk inspection is not a CVE scan; coverage inspection reads existing reports and does not run tests.

## Skills added

Architecture mapping, API contract audit, dependency risk audit, test intelligence, performance investigation, secure implementation, incident debugging, change-impact analysis, documentation engineering, release engineering, tool orchestration and reasoning audit.

## Boundaries

The local MCP server must be installed and separately connected to a supported host. Updating the plugin does not connect it automatically. The server does not change model selection, unlock permissions, expose hidden chain-of-thought, provide arbitrary shell/network access, install dependencies, deploy, or bypass approvals.
