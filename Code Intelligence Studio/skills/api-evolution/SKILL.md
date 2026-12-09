---
name: api-evolution
description: "Evolve APIs and data contracts while detecting compatibility, schema, versioning and migration risks."
---

# API Evolution

Use before changing public APIs, MCP tool schemas, event contracts, database-facing DTOs or generated clients.

## Workflow
1. Inventory public routes/tools, schemas, events, generated clients and downstream consumers.
2. Trace request/response shapes, status codes, auth, pagination, idempotency and error contracts.
3. Compare old and proposed behavior, including defaults, nullability, enum expansion, field removal and semantic changes.
4. Prefer additive, backward-compatible evolution. Do not silently repurpose an existing field or tool name.
5. For breaking changes, define versioning, deprecation window, consumer migration, compatibility adapter and rollback.
6. Update schemas, descriptions, generated artifacts, docs and contract tests together.
7. Test old and new clients against the transition state. Check data migration ordering and mixed-version deployments.

## Output
Provide a change matrix (old/new), affected consumers, compatibility classification, rollout sequence, tests, rollback and unresolved assumptions. Do not claim compatibility based only on matching field names.
