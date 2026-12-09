---
name: api-contract-audit
description: "Audit API and integration contracts for compatibility, security and correctness."
---

# API Contract Audit

Use when reviewing an API, MCP surface, plugin, SDK, webhook or service integration.

## Workflow
1. Inventory routes, methods, schemas, serializers, clients, auth middleware, generated clients and contract tests.
2. Trace each request from caller through parsing, validation, authorization, business logic, persistence and response serialization.
3. Compare required/optional fields, types, nullability, defaults, enums, status codes, headers, error bodies and version behavior.
4. Check pagination, ordering, filtering, idempotency, retries, rate limits, timeouts, request size and concurrency semantics.
5. Check authentication challenges, scopes, resource/audience binding, tenant/user isolation and authorization at every operation.
6. Identify consumers and compatibility risks. Distinguish breaking changes from additive changes.
7. Recommend contract tests for success, malformed input, missing fields, forbidden access, stale versions, retries and partial failures.

## Output
Provide the contract map, confirmed incompatibilities, undocumented behavior, severity, affected callers, evidence and minimal migration steps. Mark inferred routes or heuristic discovery as incomplete; never claim exhaustive coverage without tracing the actual implementation and consumers.
