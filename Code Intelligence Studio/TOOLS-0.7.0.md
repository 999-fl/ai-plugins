# Code Intelligence Studio 0.7.2 — 49 local MCP tools

The 37 tools from 0.6.1 remain available. This release adds 12 read-only specialist tools:

1. `inspect_ci_security` — workflow permissions, privileged triggers, mutable action tags and credential persistence.
2. `inspect_sql_migrations` — risky SQL migration patterns with file/line evidence.
3. `inspect_lockfile_alignment` — manifest-to-lockfile presence checks.
4. `inspect_test_quality` — test/assert/skip lexical indicators; not a coverage score.
5. `inspect_environment_contract` — environment variable name usage versus sample declarations; never returns values.
6. `inspect_web_accessibility` — common static HTML/JSX accessibility warning patterns.
7. `inspect_dead_code_candidates` — approximate unreferenced function/class candidates.
8. `inspect_release_readiness` — version/changelog/CI/test metadata checklist.
9. `inspect_large_files` — large-file inventory for packaging/performance triage.
10. `inspect_migration_inventory` — migration-related file inventory.
11. `inspect_i18n_parity` — nested JSON locale-key parity checks.
12. `inspect_project_health` — bounded composite read-only triage.

## Tool and reasoning modes

The skills add adaptive orchestration, adversarial verification, release gates, secure supply-chain review, API evolution, test strategy, performance engineering and autonomous workflow discipline. They direct the model to use actual host-exposed tools only, parallelise only when genuine agent support exists, and return evidence-based decision records rather than hidden chain-of-thought.

## Safety and limitations

The 12 new tools are read-only. Several are static heuristics and may produce false positives or miss dynamic behavior. They do not query external vulnerability databases, contact services, run tests, modify files, or publish releases. Existing write and command tools retain their previous restrictions. Test/build/quality commands can execute repository code with the MCP server user's permissions; they are not a sandbox.

A packaged plugin update does not connect the separately run stdio MCP server. The host must support and be configured for that MCP connection before local tools are callable from ChatGPT.
