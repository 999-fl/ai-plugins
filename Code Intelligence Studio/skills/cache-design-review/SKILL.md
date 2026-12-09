---
name: cache-design-review
description: "Design caches that improve measured latency without serving stale or cross-tenant data."
---

# Cache Design Review

## Purpose and scope
Design caches that improve measured latency without serving stale or cross-tenant data.

## Evidence to gather
Identify cacheable entities, source-of-truth, freshness requirements, invalidation events, key dimensions, tenant/user boundaries, size limits and failure policy.

## Specialist procedure
Check key collision and normalization, authorization-before-cache, TTL versus explicit invalidation, negative caching, stampede protection, stale-while-revalidate, cache poisoning and consistency under concurrent writes.

## Verification matrix
Test cold/warm behavior, invalidation after mutation, tenant separation, expired entries, backend outage, duplicate refreshes, oversized values and version changes. Measure hit rate and end-to-end latency.

## Required handoff
Deliver cache key schema, freshness contract, invalidation flow, fallback behavior, memory bound and tests. Never use a cache hit to bypass current authorization.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
