# Code Intelligence Studio — Persistent Project Context

> This is the canonical long-form handoff for the Code Intelligence Studio project. Read it at the start of substantial future work, then verify branch state and source files before acting. This document records established goals, repository facts, decisions, implementation details, limitations and acceptance criteria. It deliberately distinguishes working source code from design documents and unfinished work.
>
> Last repository review: 2026-12-09. Review snapshot: branch feat/azure-students-zero-cost, commit afe9227c3954f089e532b50384d72096afaac40e, open draft PR #3. The branch will advance when this file is committed; the SHA above identifies the source snapshot reviewed for this handoff.

## 1. Project identity and central purpose

**Product name:** Code Intelligence Studio (CIS)  
**Repository:** 999-fl/ai-plugins  
**Product directory:** Code Intelligence Studio/  
**Python package:** code-intelligence-mcp  
**MCP server/module:** code_intelligence_mcp  
**Plugin identifier:** code-intelligence-mcp  
**Current metadata version in the reviewed branch:** 0.8.0

CIS is a persistent, remotely accessible engineering-intelligence layer for ChatGPT. It extends what the assistant can inspect and do by exposing a curated collection of callable MCP tools and specialist skills. It should make complex software-engineering work more systematic, evidence-led, project-aware and repeatable.

CIS is not:
- A replacement for ChatGPT or a new general-purpose LLM.
- A local-only assistant that requires the user's home PC to remain switched on.
- A hosted model that independently reasons like ChatGPT.
- A way to bypass ChatGPT model limits, account entitlements, safety rules, rate limits or platform restrictions.
- A licence to run untrusted repository code without isolation.
- A collection of duplicate or superficial tools added merely to reach a number.

The intended relationship is:

    User
      -> ChatGPT (reasoning, conversation and model)
        -> CIS remote MCP server (tools, skills, project context and memory)
          -> GitHub (source code, version control, CI and releases)
          -> Azure Container Apps (remote HTTPS service)
          -> Separate OneDrive account (encrypted durable memory, OAuth state and repository snapshots)

ChatGPT should remain the primary conversational experience. It should select and call CIS tools when a task would benefit from repository inspection, code intelligence, tests, security review, debugging, project memory or another specialist workflow. CIS should return structured evidence and results for ChatGPT to interpret. Skills should guide how work is performed; tools should perform the concrete operations.

A connected remote service should be usable from Windows, Android and other supported ChatGPT surfaces without depending on the user's laptop or home network. Whether a particular ChatGPT mobile surface exposes custom remote MCP connections is controlled by OpenAI account, plan, workspace and client support; it must be tested rather than promised. Once the same account connection is available on a supported surface, the backend itself should be platform-independent.

## 2. Non-negotiable project requirements

### 2.1 Tool and skill targets

The target is **at least 100 independently useful MCP tools AND at least 100 independently useful specialist skills**.

These are two separate minimums. They must never be reported as 100 combined or as a single combined total. The repository now has 114 registered MCP tools and 105 individual SKILL.md files; both independent minimum targets are met in source.

Quality rules:
- Each tool must be callable through MCP, have a clear name, description, valid input schema, bounded behaviour and a real implementation.
- Each skill must contain useful task-specific instructions, workflows, decision criteria and boundaries. A title-only or generic filler file does not count.
- Avoid duplicate tools with different names, thin aliases, redundant skill files and capability claims that do not match implementation.
- Organise tools and skills by engineering domain and make them discoverable through MCP.
- Tests should demonstrate that tools are registered, dispatch correctly and return the documented shape. Skills should be discoverable and readable from MCP resources/prompts.
- Keep a maintained inventory so the advertised totals always match the live registry.

### 2.2 Remote-first and globally accessible

The service should run in the cloud, not on a user's home PC. Windows is the primary setup environment, not the production server. Android and other clients should reach the same remote endpoint through their supported MCP integration.

The current preferred host is Azure Container Apps Consumption under Azure for Students. The intended app uses HTTPS ingress and can scale to zero when idle. This reduces idle consumption but introduces possible cold starts and does not guarantee 100% uptime. A stopped or suspended app is preferable to unexpected charges.

### 2.3 £0.00 out-of-pocket limit

The user's maximum permitted out-of-pocket bill is **£0.00**. This is a hard product constraint, not a target to optimise around.

- Use the Azure for Students subscription only while its spending limit remains enabled.
- Never upgrade the subscription to Pay-As-You-Go.
- Never silently enable paid tiers or paid add-ons.
- Do not introduce paid storage, databases, registries, monitoring workspaces, network gateways, Marketplace services, tunnels or alternative hosts as automatic fallbacks.
- Do not create resources that incur charges without explicit review and approval.
- Stop installation/deployment if the subscription offer or spending-limit state cannot be verified.
- Do not interpret a budget alert as a spending cap. Alerts notify; they do not enforce a £0.00 out-of-pocket ceiling.
- Included student credit may be consumed. Reaching its limit may suspend the application. This is an accepted consequence; do not bypass it by upgrading or switching to a paid host.

The Azure template is deliberately minimal. It is not proof that usage consumes no credit, that the service is free forever, or that Azure guarantees uninterrupted uptime. The spending limit is the protection against out-of-pocket overrun, subject to verification in the actual subscription.

### 2.4 Separate OneDrive identity and durable storage

The user has a separate Microsoft account with 1 TB of OneDrive storage. It does not need to be the same account that owns the Azure for Students subscription. Azure is the compute host; OneDrive is a separate data identity.

The installer signs into the separate OneDrive account using Microsoft device-code OAuth. It must not assume that Azure and OneDrive identities match. The cloud runtime uses the resulting delegated Graph refresh token; the bootstrap refresh token is held as an Azure Container Apps secret and the latest rotated token is stored as AES-GCM ciphertext in the OneDrive app folder.

OneDrive is intended to become the source of truth for durable user data: persistent memory, project records, decisions, notes, custom skills, knowledge references, indexes and important artifacts. The cloud container's local filesystem should become bounded cache/scratch space only.

Use the Microsoft Graph app-specific folder (approot / Apps application folder) and the narrowest suitable delegated permission, preferably Files.ReadWrite.AppFolder where supported. Do not silently request whole-drive access. Show the OneDrive account being connected and obtain confirmation before creating the CIS folder.

### 2.5 Simple Windows installation

The user-facing setup entry point is the repository-root `Install-CIS.ps1`. It automates prerequisite installation, browser/device-code sign-in, GHCR publication, Azure deployment, OneDrive verification and staged OAuth enablement. A signed MSI/executable wrapper can be added later if useful.

The user should not have to manually clone repositories, assemble commands, create config files, deploy containers, configure OAuth callbacks or diagnose the service by hand. The installer should automate as much as possible and guide the user only through genuinely necessary account sign-ins, consent screens, choices and external prerequisites.

The intended installer must:
- Detect supported Windows and PowerShell versions and required tools.
- Install missing Azure CLI and GitHub CLI only from official sources, if required.
- Open browser-based sign-in for the real Azure subscription owner and the GitHub user. Never collect account passwords in the script or chat.
- Verify the intended Azure for Students subscription and spending-limit protection before creating anything.
- Configure GitHub Actions deployment using OIDC federation rather than a long-lived Azure client secret.
- Trigger or use the CI workflow to build and publish the service image and deploy the approved Azure resources.
- Connect the separate OneDrive account through Microsoft OAuth consent and verify the signed-in identity.
- Run live health, OAuth discovery/authorization, MCP, OneDrive persistence and restart-recovery checks.
- Display the final HTTPS MCP endpoint and clear next steps for connecting it to ChatGPT.
- Be idempotent, support -WhatIf, redact secrets, avoid secrets in logs and provide a careful rollback that deletes only resources the installer created after confirmation.
- Stop instead of falling back to a paid plan, paid host, static bearer token, unsafe storage option or unverified configuration.

The installer still requires the user to supply a Microsoft Entra app-registration client ID and complete OneDrive device-code sign-in. The app registration must support personal and work/school accounts and delegated `Files.ReadWrite.AppFolder` and `User.Read`. The installer uses a DPAPI-protected local state file to preserve `APP_SECRET` across reruns; losing that file can make existing encrypted OneDrive data unreadable. The installer source exists, but has not yet been executed on a real Windows/Azure/OneDrive account. It still needs explicit `-WhatIf` and confirmation-gated rollback work.

## 3. System architecture and responsibilities

### 3.1 GitHub repository

GitHub is the source-of-truth location for application code, skills, tests, Bicep infrastructure, GitHub Actions workflows, documentation, version history and releases.

Repository: https://github.com/999-fl/ai-plugins

The repository is public by project decision. Public source code must not contain secrets, personal tokens, OAuth refresh tokens, passwords, subscription credentials or private user data. Public code should be usable by contributors, but the hosted instance is intended as a private single-owner service unless a separate multi-tenant security model is designed and tested.

GitHub Actions should validate code, compile Python, verify web assets, run unit/security tests, validate Bicep and build the container. Deployment should be an explicit, identity-secured workflow, not an accidental consequence of a normal documentation commit.

### 3.2 Azure compute

Azure Container Apps Consumption is the selected deployment design in the reviewed branch. The root azure/main.bicep template currently declares:
- One Container Apps managed environment.
- One Container App.
- Public external ingress, HTTPS only, targeting port 8080.
- One container image supplied as a deployment parameter.
- 0.5 CPU and 1 GiB memory.
- Minimum replicas 0 and maximum replicas 1.
- No application log destination.
- Secure deployment parameters for the UI password, session/encryption signing secret and OneDrive bootstrap refresh token. The static MCP bearer secret parameter has been removed.

The Bicep template does not create a subscription, resource group, container registry, storage account, persistent disk, custom domain or paid monitoring system. A deployment must use an image hosted somewhere accessible; the documented design suggests a public GitHub Container Registry image. No image publishing or live app deployment has been proven by this review.

Scale-to-zero is a cost-control choice, not a persistent-storage solution. The reviewed template attaches no durable volume. Repository snapshots and SQLite memory currently live under /data and can be lost on scale-to-zero, restart or replacement.

### 3.3 OneDrive durable storage

The intended data layout documented in STORAGE-ARCHITECTURE.md is:

    OneDrive/
      Apps/
        Code Intelligence Studio/
          system/
            manifest.json
            settings.json
            schema-version.json
          memory/
            profile.json
            long-term.json
            decisions.jsonl
            conversations/
          projects/
            <project-id>/
              project.json
              notes/
              context/
              artifacts/
          skills/
            enabled.json
            custom/
          knowledge/
            references/
            indexes/
          backups/
            daily/
          trash/

Storage implementation requirements:
- JSON for structured state, JSONL for append-only decisions/events, and binary files for artifacts.
- A manifest with schema version, file IDs, ETags, modification timestamps and checksums.
- Conditional writes and ETag conflict detection to avoid overwriting newer data.
- Versioned, bounded backups and retention controls.
- Export, restore and delete controls.
- Bounded local cache and bounded offline/pending-write queue.
- Bounded retries with backoff for Graph throttling/outages.
- Explicit merge/conflict behaviour.
- Treat synced files as untrusted input; validate paths, schemas and sizes.
- Do not say a write is saved until Graph confirms it.
- Never put refresh tokens, client secrets, passwords or MCP credentials inside OneDrive.

The repository now contains a Microsoft Graph app-folder provider in `code_intelligence_mcp/onedrive.py`, with six MCP tools, AES-GCM encrypted token rollover, bounded file operations and an encrypted SQLite sync adapter. Cloud memory, OAuth state and imported repository snapshots use this provider when configured. The provider is source-implemented and covered by mocked tests; a live Microsoft account/Graph verification has not yet been run.

### 3.4 ChatGPT remote MCP authentication

The remote MCP service must use standards-based OAuth that ChatGPT supports, not a fixed bearer secret pasted into ChatGPT.

Important distinction: OAuth access tokens are normally transported in an HTTP Authorization: Bearer header. That is acceptable. The thing being removed is the static, manually configured bearer token that does not represent a user-authorized OAuth session.

The current OAUTH-AND-INSTALLER.md target specification requires:
- HTTPS canonical MCP resource URL.
- Protected Resource Metadata at /.well-known/oauth-protected-resource (RFC 9728).
- OAuth authorization-server metadata (RFC 8414).
- OAuth 2.1 authorization-code flow with PKCE S256.
- Exact resource parameter propagation and access-token audience binding.
- Client ID Metadata Documents (CIMD) for ChatGPT clients where supported, with metadata validation and strict redirect URI allowlisting. Dynamic Client Registration should be added only if verified to be required by the real client flow.
- Short-lived access tokens, refresh-token rotation/revocation, single-use authorization codes and replay protection.
- Validation of signature, issuer, audience, expiry, not-before and required scopes.
- 401 responses with correct WWW-Authenticate resource metadata.
- Per-tool OAuth security declarations using _meta.securitySchemes and tool-level authentication challenge metadata where required by ChatGPT.
- No logging of authorization codes, access tokens, refresh tokens, passwords or OneDrive credentials.
- Automated positive and negative security tests.

OneDrive uses a separate delegated Microsoft OAuth connection. It is not the same token, client registration or audience as ChatGPT-to-CIS authentication. Keep the identity domains separate.

**Current status:** `oauth.py` implements protected-resource and authorization-server metadata, DCR public-client registration, authorization-code + PKCE S256, resource-bound HS256 access tokens, rotating refresh tokens, revocation and the MCP 401 challenge. `cloud.py` validates these tokens and annotates every tool with OAuth security metadata. The fixed MCP bearer secret has been removed from Bicep and cloud configuration. The MCP endpoint fails closed until OneDrive OAuth-state persistence has been verified and `oauthStatePersistent=true` is deployed. A real ChatGPT connector interoperability test has not yet been run; do not claim live ChatGPT OAuth readiness.

### 3.5 Client and interface

The cloud package includes a browser-based PWA in code_intelligence_mcp/web: index.html, CSS, JavaScript, icons, manifest and service worker. The app provides a mobile-friendly interface for login, GitHub repository selection/import, workspaces, tools and skills.

The PWA is useful as an administrative/inspection interface, but it is not a substitute for the remote MCP connection. ChatGPT should call the MCP endpoint directly.

The current API has routes for health, login/logout/session information, workspaces, GitHub repository listing/import, tool listing/calls, skill listing/detail, and the MCP POST endpoint.

## 4. How the current code is structured

The application is Python 3.11+ with a minimal base package and optional cloud dependencies. The package metadata is in Code Intelligence Studio/pyproject.toml. Base dependencies are empty; the cloud extra installs FastAPI, Uvicorn and HTTPX. The Dockerfile uses Python 3.12 slim, installs the cloud extra, copies the skill directory and web assets, creates a non-root studio user, keeps data under /data and serves port 8080.

The code is deliberately split into registries and implementation modules. Each tool module defines callable functions, input schemas and descriptions; dispatchers combine those registries rather than maintaining an unrelated second inventory.

### 4.1 MCP transport and registration

- code_intelligence_mcp/server.py is the local STDIO JSON-RPC MCP entry point.
- server.list_tools() combines the extended tool registry and the additional orchestration registry.
- server.call_tool() dispatches orchestration tools first and otherwise dispatches through the extended registry.
- The local server handles initialize, ping, tools/list, tools/call, resources/list/read and prompts/list/get.
- code_intelligence_mcp/cloud.py is the FastAPI cloud host. It wraps the same tool registries for the cloud API and remote POST /mcp endpoint.
- The cloud MCP handler supports MCP JSON-RPC methods for tools, resources and prompts. It checks request size and content/accept headers and returns JSON-RPC responses.
- code_intelligence_mcp/skills.py dynamically discovers folders containing SKILL.md, publishes them as MCP resources and exposes skill prompts. Skill names are constrained to lowercase hyphen-separated slugs.

### 4.2 Tool implementation modules

The current server registry contains 114 tools, grouped as follows:

**core.py — 12 base code intelligence tools**
analyze_code, review_code, create_test_plan, compare_approaches, run_tests, inspect_project, read_project_file, inspect_dependencies, analyze_complexity, inspect_git_changes, explain_error, check_code_secrets.

**extended.py — 8 additional workspace tools**
search_project, find_symbols, inspect_project_guidance, inspect_ci_workflows, inspect_git_history, check_toolchain, run_quality_check, write_project_file.

**advanced.py — 17 advanced repository intelligence tools**
inspect_tree, read_project_files, inspect_test_inventory, inspect_coverage_report, inspect_api_surface, inspect_config_surface, inspect_docker_security, inspect_package_scripts, inspect_todo_debt, inspect_change_impact, inspect_file_history, inspect_dependency_risk, inspect_docs_links, inspect_duplicate_blocks, inspect_python_import_graph, inspect_error_handling, inspect_json_toml.

**memory.py — 5 persistent-memory tools**
memory_save, memory_search, memory_list, memory_delete, memory_stats.

**failure_triage.py — 1 test-output parser**
triage_test_failures.

**call_graph.py — 1 Python call-site tool**
find_python_callers.

**project_audit.py — 24 read-only repository audit tools**
project_tree, file_inventory, find_todos, inspect_test_layout, inspect_python_imports, detect_python_import_cycles, inspect_python_exports, inspect_env_templates, inspect_gitignore, inspect_docker_config, inspect_compose_files, inspect_ci_jobs, inspect_changelog, inspect_license, inspect_git_status, inspect_git_diff, inspect_git_remotes, inspect_lockfiles, inspect_security_policy, inspect_precommit, inspect_editor_config, inspect_api_routes, inspect_dependency_lockfiles, project_metrics.

**orchestration.py — 12 composite engineering checks**
inspect_ci_security, inspect_sql_migrations, inspect_lockfile_alignment, inspect_test_quality, inspect_environment_contract, inspect_web_accessibility, inspect_dead_code_candidates, inspect_release_readiness, inspect_large_files, inspect_migration_inventory, inspect_i18n_parity, inspect_project_health.

**quality_audit.py — 28 additional bounded read-only quality/security diagnostics**\n\nThe total is 12 + 8 + 17 + 5 + 1 + 1 + 24 + 12 + 28 + 6 = 114. The registry count is a source-code inventory, not proof that every tool has been live-tested in a deployed instance.

### 4.3 What the existing tools actually do

The current implementation covers:
- Bounded static source review and heuristic code analysis.
- Python AST parsing for selected symbol, complexity, import and call-site operations.
- Approximate lexical scans for selected non-Python languages.
- Repository tree, file, manifest, lockfile, configuration and dependency inspection.
- Git status, diffs, remotes and history inspection.
- Test layout/coverage inventory and parsing of supplied pytest, unittest, Jest or generic test output.
- CI configuration, workflow permissions, Docker settings, migration files, environment contracts and release readiness checks.
- Local memory save/search/list/delete/statistics.
- A small set of explicitly described test/quality execution and file-write operations.

A lot of the analysis is intentionally heuristic. Tool results and descriptions should say when a check is approximate, read-only, static or incomplete. For example, finding coverage.xml reads an existing report; it does not execute tests. Parsing failed test output does not prove the root cause. Dependency-risk checks inspect local declarations and do not imply a live CVE database lookup. Static call-site lookup can miss dynamic dispatch and aliasing.

### 4.4 Safety and bounded operations in the code

The core module uses bounded file sizes and repository traversal limits, skips common generated/vendor directories, rejects symlink/path escapes for project-relative file operations and redacts detected secret patterns from returned content. The reviewed defaults include a 1 MB per-file read/analysis bound and a 5,000-file traversal bound.

The project deliberately distinguishes static inspection from code execution:
- Most repository audit and orchestration tools are read-only.
- run_tests executes test commands and is not a sandbox.
- run_quality_check invokes a fixed allowlist of quality commands, but project tooling can still execute project-controlled configuration/scripts.
- write_project_file is disabled unless CODE_INTELLIGENCE_ALLOW_WRITES=1 is set, and updates require an expected SHA-256 to avoid overwriting a file changed since inspection.
- Cloud tools run with the permissions of the service user. The container is not a security sandbox.
- Imported repository content must be treated as untrusted. Only trusted code should be used with execution tools; stronger isolation is a separate future design requirement.

Do not broaden tool privileges casually. Destructive, external, costly or production-impacting operations need explicit approval and appropriate controls.

### 4.5 Current local memory implementation

memory.py is a transport-independent SQLite memory store, schema version 2. It currently supports the categories fact, preference, architecture, decision, fix, failed_approach, progress, blocker, lesson, handover and correction. It validates/bounds content and redacts several credential formats before persistence. It deduplicates identical entries and provides search/list/delete/statistics tools.

Important limitations:
- In local STDIO mode, memory uses local SQLite. In cloud mode with OneDrive credentials configured, the memory database is synchronized as AES-GCM encrypted `memory/memory.sqlite3.enc` in the OneDrive app folder. A temporary local working copy exists during an operation.
- Local-mode SQLite remains unencrypted. Cloud-mode OneDrive database files are AES-GCM encrypted before upload; temporary local working copies are not encrypted by this package.
- In the cloud template it is stored under /data, which has no persistent volume.
- Therefore it must not be described as durable cloud memory today.
- Raw refresh tokens, passwords and client secrets must never be stored in OneDrive. The latest refresh token is stored only as AES-GCM ciphertext, with the encryption key derived from `APP_SECRET` held in Azure Container Apps secrets.


### 4.6 Additional quality_audit.py registry — 28 tools

This module adds bounded, read-only diagnostics and is registered by extended.py. The current tool names are:
- inspect_python_type_hints
- inspect_python_docstrings
- inspect_python_async_patterns
- inspect_python_subprocess_usage
- inspect_python_unsafe_deserialization
- inspect_javascript_dangerous_apis
- inspect_npm_scripts
- inspect_tsconfig
- inspect_openapi_documents
- inspect_sql_injection_patterns
- inspect_secret_file_candidates
- inspect_container_healthchecks
- inspect_kubernetes_manifests
- inspect_terraform_resources
- inspect_sbom_files
- inspect_test_skip_markers
- inspect_xml_configs
- inspect_shell_dangerous_patterns
- inspect_github_actions_pinning
- inspect_python_exception_bare_handlers
- inspect_python_mutable_defaults
- inspect_config_duplicate_keys
- inspect_markdown_links
- inspect_license_headers
- inspect_python_star_imports
- inspect_python_dynamic_execution
- inspect_frontend_storage_apis
- inspect_http_security_headers

These checks inspect repository text/AST/configuration only. They do not execute code, contact services, validate cloud deployments or replace full security tools. All return bounded structured output with explicit heuristic limitations.
## 5. The 105 current specialist skills

The reviewed branch contains **105 individual `SKILL.md` files**. They are dynamically discoverable by `skills.py`, exposed as MCP resources and prompts, and each is a distinct engineering workflow. The repository inventory is:

1. accessibility-engineering
2. adversarial-verification
3. android-application-architecture
4. api-contract-audit
5. api-design-review
6. api-evolution
7. api-performance-review
8. application-configuration-review
9. application-logging-review
10. application-security-architecture
11. architecture-decision-records
12. architecture-design
13. architecture-mapping
14. async-concurrency-review
15. authentication-authorization-review
16. autonomous-workflow
17. backup-recovery-engineering
18. build-system-engineering
19. cache-design-review
20. change-impact-analysis
21. ci-pipeline-audit
22. cloud-cost-engineering
23. cloud-deployment-review
24. code-generation-quality
25. code-review-security
26. coding-orchestrator
27. container-security-audit
28. database-index-review
29. database-transaction-design
30. debugging-root-cause
31. dependency-risk-audit
32. dependency-supply-chain-audit
33. dependency-upgrade-planning
34. desktop-application-security
35. documentation-engineering
36. event-driven-architecture
37. feature-flag-engineering
38. file-upload-security
39. frontend-state-management
40. git-branching-release-workflow
41. github-actions-engineering
42. graphql-api-review
43. http-protocol-debugging
44. implementation-and-refactoring
45. incident-debugging
46. incident-postmortem
47. integration-contract-testing
48. ios-application-architecture
49. javascript-module-architecture
50. kubernetes-security-review
51. latency-budget-design
52. legacy-code-modernization
53. linux-service-hardening
54. mobile-offline-first-design
55. network-boundary-review
56. oauth-protocol-review
57. observability-engineering
58. open-source-license-review
59. orchestration-engine
60. package-publishing-engineering
61. performance-benchmark-design
62. performance-engineering
63. performance-investigation
64. persistent-memory
65. privacy-data-minimization
66. project-audit
67. prompt-and-model-strategy
68. python-api-design
69. python-call-tracing
70. python-import-graph
71. python-packaging-review
72. quality-gates
73. rate-limit-design
74. reasoning-audit
75. reasoning-quality
76. refactor-performance
77. release-artifact-verification
78. release-documentation
79. release-engineering
80. release-readiness
81. repository-intelligence
82. repository-migration-planning
83. repository-navigation
84. resilience-chaos-testing
85. rest-api-security
86. secrets-configuration-audit
87. secure-implementation
88. secure-supply-chain
89. supply-chain-provenance
90. system-design-interview
91. test-coverage-design
92. test-data-management
93. test-failure-triage
94. test-flakiness-investigation
95. test-intelligence
96. test-strategy
97. testing-quality
98. threat-modeling-workshop
99. tool-capability-orchestration
100. tool-orchestration
101. typescript-type-system-review
102. ui-form-validation
103. web-performance-audit
104. webhook-security
105. workflow-customisation

The count is based on actual files in `Code Intelligence Studio/skills/`, not a metadata claim. Skills must remain useful, task-specific instructions with workflows, evidence requirements, safety boundaries and expected outputs. Avoid duplicates or superficial files added only to inflate the count.
## 6. Repository changes and design decisions already present

The project has evolved from earlier local companion and tunnel-oriented work toward a remote Azure-hosted MCP service.

The latest reviewed branch is feat/azure-students-zero-cost. The public repository's PR #3 is titled "Prepare Code Intelligence Studio for Azure for Students hosting". At the review snapshot it was open and draft, with head feat/azure-students-zero-cost and base feat/code-intelligence-cloud-installer. It had 14 commits and was reported mergeable/clean by GitHub. Do not silently retarget or merge it; inspect current PR status before changing it.

Changes present in this branch include:
- Azure Container Apps Consumption Bicep template at azure/main.bicep.
- Cloud validation workflow at .github/workflows/cloud-validation.yml, including Python compile/test steps, PWA JavaScript/manifest checks, Docker build and Bicep validation.
- Removal of Oracle and Fly.io usage-billed deployment alternatives from the intended cloud path.
- Updated 0.8.0 plugin metadata and README statements about the actual current authentication and storage limitations.
- STORAGE-ARCHITECTURE.md describing the separate OneDrive app-folder design.
- OAUTH-AND-INSTALLER.md specifying the ChatGPT OAuth contract and intended installer.
- Dockerfile for the FastAPI/PWA/MCP service.

The current branch's README documents OAuth 2.1 DCR/PKCE source implementation, OneDrive encrypted persistence, the root installer and remaining live verification. The remote `/mcp` endpoint fails closed until the installer proves durable OneDrive state and deploys with `oauthStatePersistent=true`.

### Known stale documentation/workflow items requiring cleanup

These must be checked and resolved before declaring the project ready:
- The obsolete `.github/workflows/windows-installer.yml` workflow was removed. The active workflows are `cloud-validation.yml` and `publish-cis-container.yml`.
- Root `WINDOWS-INSTALLER.md` is legacy documentation for an older 0.7.4 local companion/tunnel setup. It must be rewritten to point to the new `Install-CIS.ps1` or removed before release.
- The cloud-validation workflow now runs on pull requests without a branch allowlist and validates the Windows installer syntax, Python package, PWA, tests, container and Bicep.
- Keep old tunnel-based/local companion documentation from being confused with the new remote-hosted endpoint. The new target should not depend on a home PC, tunnel daemon or manually managed static bearer secret.

## 7. Exact current implementation status at the review snapshot

| Area | State | What is actually present |
|---|---|---|
| Local MCP STDIO | Implemented in source | JSON-RPC MCP server and local tool/skill registries |
| Registered MCP tools | Implemented in source | 108 registered tools; independent 100+ target met; CI verification pending |
| Specialist skills | Implemented in source | 105 SKILL.md folders exposed through resources/prompts; independent 100+ target met; CI verification pending |
| Cloud FastAPI/PWA | Implemented in source | Login, workspace import, tools/skills APIs and POST /mcp |
| GitHub repository import | Implemented in source | Repository listing/import, bounded ZIP extraction and encrypted OneDrive snapshot/restore |
| Azure hosting template | Present, not deployed | Consumption Container Apps Bicep and Docker image design |
| Azure billing guardrails | Documented/design | Must verify actual student subscription limit before deployment |
| ChatGPT OAuth | Implemented in source; not deployment-ready | DCR + authorization-code/PKCE + resource-bound tokens; endpoint fails closed until installer verifies OneDrive state and sets `oauthStatePersistent=true` |
| OneDrive OAuth/Graph | Implemented in source; not live-tested | Device-code bootstrap, Graph app-folder client, encrypted token rollover and six bounded MCP tools; installer requires app-registration client ID |
| Durable OneDrive memory | Implemented in source; not live-tested | Cloud memory and OAuth state use AES-GCM encrypted SQLite files synchronized to OneDrive; workspace snapshots are also stored there |
| Storage provider abstraction | Not implemented | Local filesystem/database are still used |
| One-run cloud installer | Implemented in source; not run on Windows | Root `Install-CIS.ps1` installs CLIs, checks student spending limit, publishes GHCR image, signs into OneDrive, deploys and verifies storage; DPAPI state preserves APP_SECRET |
| Live cloud deployment | Not done | No Azure resources had been created at PR #3 review |
| Live ChatGPT connection test | Not done | OAuth source implemented; actual ChatGPT connector registration, DCR and Android/desktop client interoperability remain unverified |
| Live OneDrive persistence/recovery test | Not done | Mocked CI tests cover encryption/SQLite/workspace restore; real Graph account round-trip and scale-to-zero recovery remain unverified |
| CI health | Must verify live | Workflow definitions exist; do not assume a green run without inspecting it |

The repository contains tests for advanced tools, call graph, cloud routes/security, extended tools, memory, orchestration, packaging, project audit and failure triage:
- tests/test_advanced.py
- tests/test_call_graph.py
- tests/test_cloud.py
- tests/test_extended.py
- tests/test_memory.py
- tests/test_orchestration.py
- tests/test_package.py
- tests/test_project_audit.py
- tests/test_triage.py

The presence of tests does not prove they currently pass. Check actual GitHub Actions results and run or inspect the relevant tests before claiming verification.

## 8. Required end-to-end user experience

The finished project should work as follows:

1. The project owner downloads one installer file on Windows and runs it.
2. The installer verifies prerequisites and opens official Azure and GitHub sign-in in the browser.
3. It confirms that the Azure subscription is the intended Azure for Students offer and that its spending limit is enabled. It refuses to proceed if the hard billing protection is absent or cannot be confirmed.
4. It checks GitHub repository access and deployment permissions, configures OIDC federation and invokes the repository's CI deployment process.
5. Azure Container Apps receives the CIS container and starts the HTTPS endpoint using only the approved Consumption configuration.
6. The user connects their separate 1 TB OneDrive account through a Microsoft OAuth consent flow. The installer/application confirms which account is connected and creates the app-specific CIS folder.
7. CIS tests reading/writing a harmless OneDrive file, verifies round-trip content, validates restart recovery and confirms that important data is not dependent on container-local storage.
8. The service exposes correct OAuth metadata and a standards-compliant ChatGPT authorization flow. The user adds its remote MCP URL through ChatGPT's supported connection flow and completes OAuth consent. No manually generated static bearer token is required.
9. ChatGPT can discover the complete tool inventory and specialist skills, read the skills it needs, call tools and receive structured evidence. The tool and skill counts each exceed 100 and match the live registry.
10. When the user changes device—from Windows to Android, for example—the remote service and OneDrive data remain independent of the original PC. Access still depends on the relevant ChatGPT client surface supporting that MCP connection.
11. When the Azure student credit/spending limit stops the service, CIS does not create a paid fallback. Durable project data remains in OneDrive and can be used again if the permitted hosting becomes available.

## 9. Release gates and definition of done

Do not call the project complete until all of these gates pass.

### A. Capability quality
- At least 100 genuinely distinct, useful MCP tools are registered, callable and tested.
- At least 100 genuinely useful specialist skills are individually discoverable and readable.
- Each tool's schema, description and behaviour agree.
- No duplicate names, placeholder implementations or misleading claims.
- Live tools/list count and skill/resource inventory agree with version metadata and documentation.

### B. Security
- ChatGPT OAuth 2.1 + PKCE is implemented and tested against the actual supported ChatGPT connector flow.
- Resource/audience, issuer, expiry, scope, redirect URI, one-time code, refresh-token rotation and revocation checks pass.
- No static fixed bearer credential remains as the remote authentication mechanism.
- OneDrive OAuth is separate and uses the narrowest supported delegated scope.
- Secrets are never committed, logged or stored in OneDrive.
- Repository input is treated as untrusted.
- Code execution/write operations are explicitly scoped, protected and appropriately isolated or disabled for the remote environment.
- PWA sessions, cookies, API endpoints, CORS/origin protection, request limits and auth boundaries pass tests.

### C. Durable storage and recovery
- OneDrive app folder is created on the selected separate account.
- The user can inspect the data folder from OneDrive.
- Graph reads/writes, ETag conflict handling, retry limits, deletion, export and restore work.
- Restart/scale-to-zero/redeployment does not lose accepted durable writes.
- The app never reports success before a confirmed durable write.
- Cache and offline queue sizes are bounded.

### D. Hosting and billing
- Only the approved Azure for Students subscription and Container Apps Consumption resources are created.
- The subscription spending limit is verified before deployment and remains enabled.
- No paid add-ons, Pay-As-You-Go upgrade or paid fallback path exists.
- Scale-to-zero and single-replica configuration are verified on the live app.
- If credit is exhausted, fail closed/suspend rather than generating an out-of-pocket charge.
- Do not promise free forever or 100% uptime.

### E. Installer and interoperability
- One-run installer works from a clean supported Windows machine.
- It is repeatable and safe to re-run.
- Browser sign-in and consent flows are clear and never ask for raw passwords in script prompts.
- It stops safely on failed preconditions.
- It displays a valid public HTTPS MCP URL.
- Live MCP initialize, tools/list, resources/list/read, prompts/list/get and representative tools/calls pass.
- ChatGPT completes OAuth and uses the service on each claimed supported client surface.
- OneDrive round-trip and restart persistence tests pass.
- Rollback only removes CIS-created resources after explicit confirmation.

### F. Repository quality
- Remove stale tunnel, Oracle, Fly.io and obsolete installer artefacts that conflict with the new design.
- Keep one canonical deployment workflow and one canonical installer.
- Align workflow triggers with actual branch/PR strategy.
- Ensure all links, paths, artifact names and commands match the repository.
- Unit tests, security tests, static checks, container build and Bicep validation pass in Actions.
- Update versioned docs and metadata from actual live counts and tested state.

## 10. Recommended implementation order

1. Reconcile stale installer/workflow files and align CI triggers before relying on CI as a quality gate.
2. Audit the current 80-tool registry for duplicates, weak functionality, poor schemas and missing high-value engineering capabilities.
3. Add and test the next genuinely useful tool/skill groups until both independent 100+ targets are reached.
4. Complete live OneDrive Graph verification and test encrypted OAuth, memory and repository snapshot recovery across a real Container Apps scale-to-zero/restart cycle.
5. Validate the implemented ChatGPT OAuth DCR/PKCE server against the actual ChatGPT custom MCP connector and correct any interoperability differences.
6. Add integration and security tests for ChatGPT OAuth and the separate OneDrive identity.
7. Finish installer hardening: add `-WhatIf`, explicit confirmation-gated rollback, robust error recovery and a clean Windows 10/11 end-to-end run.
8. Verify Azure template and deployment in the authorised student subscription without adding paid resources; do not create or upgrade resources without the owner's approval.
9. Run full live acceptance tests, then publish a clearly versioned release and update all advertised counts/status.
10. Only then describe CIS as one-run installable, OneDrive-persistent and ChatGPT OAuth-compatible.

## 11. Engineering and collaboration rules for future work

- Begin by reading this file, the current README, relevant architecture docs, the exact code and the current branch/PR. This document is context, not a substitute for checking source.
- Work on the active feature branch unless the user explicitly changes direction. Never silently switch base branches, merge, retarget or force-push.
- Prefer real code and verified tests over adding more plans/specifications once a design is sufficiently clear.
- Do not ask the user to repeat requirements already recorded here.
- Avoid unnecessary local/hosted alternatives, dependencies, abstractions and files. Do not add Oracle, Fly.io, Cloudflare or tunnels as fallback choices unless the user explicitly changes the decision.
- Make concise, cohesive changes that fit existing module boundaries. Reuse existing helpers and registries where appropriate; avoid duplicated dispatch and repeated functionality.
- Use precise descriptions: static heuristic is not a full audit; parsing is not execution; tests being present is not proof they passed; docs are not implementations; an Azure template is not a deployment; local SQLite is not durable OneDrive storage.
- Inspect tool permissions and side effects before enabling them remotely.
- Keep credentials out of source, outputs, chat logs, command lines, OneDrive and generated documentation.
- Verify every claim against source, CI results or live service results. Report blockers and failed checks honestly.
- Use a decision/evidence handoff for major changes: what changed, exact paths, commit, tests run and results, what remains and why.
- Never reduce the user's 100+ tools AND 100+ skills requirement to a combined total.

## 12. Important distinctions to preserve

1. **ChatGPT model vs CIS tools:** ChatGPT remains the model and conversational reasoning interface. CIS is an external MCP capability and memory service.
2. **Tool count vs skill count:** 100+ tools and 100+ skills are separate targets.
3. **OAuth bearer header vs static bearer secret:** OAuth bearer access tokens are normal; a manually fixed secret is not OAuth.
4. **Azure account vs OneDrive account:** They may be different Microsoft identities and must have separate authentication.
5. **Azure credit vs free hosting:** Student credit may be used; the £0.00 requirement is about preventing out-of-pocket charges, not promising unlimited zero-consumption compute.
6. **Scale-to-zero vs durable data:** Scale-to-zero saves idle compute but does not preserve local container data.
7. **Memory source code vs durable cloud memory:** Local mode uses SQLite. Cloud mode synchronizes AES-GCM encrypted SQLite files to OneDrive; live Graph and scale-to-zero recovery still need verification.
8. **Installer source vs verified installer:** `Install-CIS.ps1` now exists and is syntax-checked by CI; it has not yet been run end-to-end on the owner's Windows/Azure/OneDrive accounts.
9. **Public repository vs public user data:** The source repository is public; the hosted instance and its memory/projects are intended to remain private to the owner.
10. **Tool execution vs sandboxing:** Fixed commands and tests can still execute project-controlled code with service-user permissions. Do not call this sandboxed.

---

**Canonical reminder:** Build a genuinely useful, remote, secure, persistent engineering-intelligence MCP service that ChatGPT can use from supported devices, backed by GitHub for code, Azure for tightly capped compute and a separate OneDrive account for durable data. Keep the out-of-pocket cost at £0.00, provide one-run Windows setup, and independently exceed 100 real tools and 100 real skills. Never claim OAuth, OneDrive persistence, live deployment, installer automation or completion until the code and live acceptance tests prove it.


### 4.7 OneDrive app-folder integration — 6 tools

The `onedrive.py` module provides six bounded MCP operations: `onedrive_status`, `onedrive_ensure_structure`, `onedrive_list_files`, `onedrive_read_file`, `onedrive_write_file` and `onedrive_delete_file`. It uses Microsoft Graph delegated access to the application-specific OneDrive folder only. The connected Microsoft account is independent of the Azure subscription account.

The provider encrypts the rotated OneDrive refresh token, the OAuth SQLite database and the cloud memory SQLite database with AES-GCM using a key derived from `APP_SECRET` before writing them to OneDrive. A bootstrap refresh token is held separately as an Azure Container Apps secret. On cold start the service redeems that bootstrap token, retrieves the newest encrypted refresh token from the app folder and resumes. Microsoft documents a 90-day default refresh-token lifetime for non-SPA flows; the bootstrap token is not automatically updated in Azure, so the owner must periodically rerun the installer or reconnect if it expires or is revoked. Do not log or expose it.

Cloud memory now uses an encrypted SQLite file in `memory/memory.sqlite3.enc` when OneDrive credentials are configured. OAuth client registrations, pending codes and refresh-token hashes use an encrypted SQLite file in `system/oauth-state.sqlite3.enc`. Both databases are synchronized through a per-file process lock and written back to OneDrive when the connection closes. This is a single-replica design; do not increase replicas without distributed locking and conflict-safe database semantics.

The installer source performs account identity checks, app-folder creation, encrypted file round-trip, encrypted OAuth database reopen, encrypted memory round-trip and only then enables `oauthStatePersistent=true`. GitHub CI uses mocked provider tests and does not prove a live OneDrive account connection. Imported GitHub workspace snapshots are written as bounded ZIPs to `projects/<workspace-id>/` and restored on demand; real Graph and scale-to-zero recovery remain unverified.

## 14. Repository implementation update — 2026-12-09 20:20 UTC

This section supersedes older status snapshots above where version numbers, inventory totals or implementation state differ. The canonical source branch is `feat/azure-students-zero-cost`; verify its current head before further work.

### Verified repository inventory
- 114 registered remote MCP tools, assembled from the Python tool packs and checked by tests.
- 106 specialist skills, verified as 106 `skills/*/SKILL.md` files in the repository tree. Skills are discoverable through MCP resources and prompts.
- Package/plugin version is being aligned to 0.9.0 across source, metadata and installer artifacts.

### Implemented source components
- `code_intelligence_mcp/oauth.py`: OAuth 2.1 authorization-code + PKCE S256, DCR public-client registration, ChatGPT CIMD metadata validation, protected-resource and authorization-server metadata, resource-bound short-lived signed access tokens, refresh-token rotation/replay rejection, revocation and per-tool OAuth metadata. Cloud MCP tool calls fail closed until durable OAuth state is explicitly confirmed.
- `code_intelligence_mcp/onedrive.py`: Microsoft Graph OneDrive app-folder provider, delegated device-code bootstrap, encrypted refresh-token rollover, safe path validation, bounded file operations, conditional writes and encrypted SQLite snapshot persistence.
- `code_intelligence_mcp/memory.py`: local SQLite memory plus cloud mode that opens an encrypted SQLite snapshot in the OneDrive app folder; database changes are synchronized when the connection closes.
- `code_intelligence_mcp/cloud.py`: FastAPI/PWA, GitHub repository import, bounded workspace snapshots encrypted and persisted to OneDrive, restore-on-demand, tool/skill APIs and OAuth-protected remote MCP endpoint.
- `Install-CIS.ps1`: Windows one-run setup flow for prerequisites, GitHub and Azure authentication, Azure for Students spending-limit verification, exact-commit image publication, separate OneDrive account consent, Container Apps deployment, encrypted storage verification, OAuth enablement and plugin ZIP generation.
- `azure/main.bicep`: Azure Container Apps Consumption deployment, HTTPS ingress, 0–1 replicas, no paid add-ons or persistent disk. Durable state is intended to live in OneDrive.
- `.github/workflows/cloud-validation.yml`: PowerShell parser check, Python compile, PWA syntax/manifest validation, unit/security tests, Docker build and Bicep validation.
- `.github/workflows/publish-cis-container.yml`: immutable commit-tagged and rolling GHCR image publishing. Its push trigger was widened to every push on the deployment branch so the installer can require an image for the exact source commit.

### CI fixes and evidence
- The previous failing CI run exposed two stale assertions: the cloud test expected MCP discovery itself to be disabled rather than only protected tool invocation, and a package test expected version 0.8.0 while the source reports 0.9.0. Both tests were updated to match the implemented contract.
- The 2026-12-09 run for commit `ed93bcbff01e6f9236ca0b1ed55d4d34aaed1411` completed successfully. This run includes the updated 84-test suite, Docker build and Bicep validation.
- Later commits updated the container publication trigger and made the installer wait for successful CI on the exact source commit before deployment. The latest commit and its validation/container publication runs must be checked before release.

### Remaining release gates
- No Azure resources have been deployed by this work; no live cloud endpoint exists yet.
- No real Microsoft Entra app registration or OneDrive account has been connected. Installer requires an app registration client ID and user consent for delegated `Files.ReadWrite.AppFolder` and `User.Read` scopes.
- No live Graph round-trip, Container Apps cold-start, scale-to-zero restore or ChatGPT connector OAuth handshake has been executed against the user's accounts.
- The public GHCR package publication and exact-commit CI gates must succeed before installer deployment.
- Keep Azure for Students spendingLimit=On and do not upgrade to Pay-As-You-Go. Student credits can be consumed; suspension at credit exhaustion is preferable to any paid fallback.
- The current PR #3 is draft and currently targets `feat/code-intelligence-cloud-installer`, not `main`. Do not silently retarget it; inspect branch ancestry and intended merge path before changing the base.
- Never represent source-level OAuth/OneDrive support or CI success as proof of a live ChatGPT connection or live deployment.


## 15. Specialist-skill quality audit — 2026-12-09

The 61 skills added beyond the original 45 were audited after discovering that many initially shared a generic boilerplate workflow. That initial version was not accepted as meeting the user's quality requirement. All 61 additions have since been rewritten with skill-specific purpose, evidence collection, domain procedures, verification matrices, deliverables and guardrails. Examples include OAuth issuer/resource/PKCE checks, cloud cost resource ledgers and credit-exhaustion gates, Kubernetes pod/RBAC/network checks, mobile process-death/offline synchronization, database isolation/index plans, GitHub Actions permissions and provenance, webhook signature/replay protection, and accessibility keyboard/screen-reader testing.

A new regression test, `test_specialist_skill_bodies_are_distinct_and_actionable`, checks that all skill bodies are unique, contain an actionable workflow/verification section and output/deliverables section, and do not retain the original generic placeholder sentence. The count remains 106 skill files; the test suite must pass before describing the 100+ skill target as quality-verified.

### CI cost control

Repeated per-file commits initially triggered redundant push-based CI and container builds. The workflows have been changed to avoid building/publishing a container on every feature-branch push:
- Cloud validation runs for pull requests and explicit workflow dispatch.
- Container publishing runs for main-branch deployment changes or explicit workflow dispatch.
- The Windows installer now explicitly dispatches validation for the exact source branch head, waits for that exact SHA to pass, then dispatches the immutable container build for the same SHA before deployment.
- Both workflows use branch-scoped concurrency groups with cancellation enabled to limit overlapping work.

This is intended to avoid repeated container publication during development while retaining an exact-source validation/build gate for installation. Verify the current workflow files and latest Actions runs before release.


## 16. Installer verification and remaining external step — 2026-12-09

The installer now requires explicit confirmation of the displayed OneDrive identity before using the app folder. After the final Azure revision is deployed, it rechecks OneDrive encrypted OAuth/memory persistence, validates protected-resource and authorization-server metadata, initializes MCP, confirms at least 100 listed tools with OAuth security schemes, and verifies the per-tool `mcp/www_authenticate` challenge. It then produces the plugin ZIP with the deployed MCP URL and verifies the ZIP contains both manifests and at least 100 skills.

The installer does not complete the ChatGPT browser OAuth callback on the user's behalf. The remaining user-owned step is to add the deployed HTTPS MCP URL through ChatGPT's supported web connection flow and complete OAuth consent. Mobile-client availability must be confirmed on the actual ChatGPT Android app; the separate CIS PWA is Android-friendly.

Recovery note: the installer currently stores its APP_SECRET in a DPAPI-protected per-user/per-machine state file and Azure Container Apps secret. The user must securely preserve the installer state or recovery material; losing both the local DPAPI state and the deployed Azure secret can make existing encrypted OneDrive data unrecoverable. This is a known operational recovery limitation to address before long-term production use.


## 17. Current verified handoff — 2026-12-09 20:35 UTC

- Current branch head at this handoff: `12529ff648080effcd4705ef498f23c7f18530de` (README status/usage clarification after the full validation commit).
- Inventory: 114 registered MCP tools and 106 skill files. The 61 skills added beyond the original 45 have domain-specific procedures, evidence requirements, verification and handoff sections; the regression test enforces their presence and uniqueness.
- Full CI validation for the current code/installer and final README state: run `48398806699`, success. It passed PowerShell parser validation, Python dependency install/compile, PWA checks, all 86 unit/security tests, production Docker build and Azure Bicep validation.
- Installer performs exact-commit validation and container-publication dispatch, confirms the separate OneDrive identity, verifies encrypted OAuth/memory persistence before and after the final Azure revision, checks OAuth discovery, MCP initialize/tools/list, OAuth security schemes and the per-tool `mcp/www_authenticate` challenge, then packages and validates the plugin ZIP.
- Cloud validation now runs on PRs/manual dispatch; container publication runs on main/manual dispatch. The installer explicitly dispatches both workflows for the exact feature-branch SHA to avoid publishing every development commit.
- PR #3 remains open and draft, base `feat/code-intelligence-cloud-installer`, head `feat/azure-students-zero-cost`; it has not been merged or retargeted to main.
- No Azure resources have been deployed and no user OneDrive/Entra account has been connected. The actual ChatGPT browser OAuth handshake and Android custom-MCP availability remain unverified. The user must supply an Entra app-registration client ID, sign into the intended Azure for Students subscription, confirm spendingLimit=On, and explicitly confirm the OneDrive identity when running the installer.
- Current storage limits: OneDrive simple file/snapshot operations are capped at 50 MB; Graph delta sync/resumable uploads are not implemented. APP_SECRET recovery currently depends on DPAPI state tied to the same Windows user/machine and the Azure Container Apps secret; portable recovery-key export remains a production hardening task.
