---
name: ci-pipeline-audit
description: "Review CI workflow structure, job dependencies, triggers, permissions, caching and release gates."
---
# CI pipeline audit

1. Locate workflow files and identify their triggers, jobs, runners and permissions.
2. Inspect job identifiers, workflow definitions, repository guidance and deployment configuration.
3. Check least-privilege permissions, pinned third-party actions, fork/PR behavior, secret exposure and deployment approvals.
4. Trace whether tests, lint, type checks, builds and artifact publication actually gate releases.
5. Do not infer successful runs from workflow YAML; use provider run/status data when connected.
6. Report exact file and line evidence, plus concrete changes ordered by risk.
