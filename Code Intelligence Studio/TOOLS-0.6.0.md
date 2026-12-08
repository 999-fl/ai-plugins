# Code Intelligence Studio 0.6.1 — 37 local MCP tools

Existing 20 tools: analyze_code, review_code, create_test_plan, compare_approaches, run_tests, inspect_project, read_project_file, inspect_dependencies, analyze_complexity, inspect_git_changes, explain_error, check_code_secrets, search_project, find_symbols, inspect_project_guidance, inspect_ci_workflows, inspect_git_history, check_toolchain, run_quality_check, write_project_file.

New 17 tools: inspect_tree, read_project_files, inspect_test_inventory, inspect_coverage_report, inspect_api_surface, inspect_config_surface, inspect_docker_security, inspect_package_scripts, inspect_todo_debt, inspect_change_impact, inspect_file_history, inspect_dependency_risk, inspect_docs_links, inspect_duplicate_blocks, inspect_python_import_graph, inspect_error_handling, inspect_json_toml.

The 17 new tools are read-only. Existing writes remain disabled by default and hash-guarded when explicitly enabled. Quality/test execution is code execution with server-user permissions, not a sandbox. No tool claims vulnerability-database coverage, full language parsing, runtime API completeness, or semantic clone detection.

To connect, run the MCP server on a host-supported connection path and verify the discovered tool list. A packaged plugin update does not establish that connection.
