---
name: api-design-review
description: "Review API contracts for consistency, evolvability, client usability and safe failure behavior."
---

# Api Design Review

## Purpose and scope
Review API contracts for consistency, evolvability, client usability and safe failure behavior.

## Evidence to gather
Inventory routes, methods, schemas, status codes, auth scopes, pagination, idempotency, versioning, error envelopes, rate limits and generated clients. Compare the published OpenAPI contract with runtime behavior.

## Specialist procedure
Check resource naming, HTTP semantics, required versus nullable fields, stable identifiers, cursor behavior, filtering/sorting, retry semantics, concurrency controls and backward compatibility. Ensure errors are machine-readable without leaking internals.

## Verification matrix
Add contract tests for valid/invalid payloads, boundary lengths, missing scopes, duplicate requests, pagination boundaries, stale versions and old-client compatibility. Diff generated OpenAPI for accidental breaking changes.

## Required handoff
Produce endpoint-level findings with consumer impact, compatibility classification, recommended schema changes and contract-test evidence. Do not silently change a public contract.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
