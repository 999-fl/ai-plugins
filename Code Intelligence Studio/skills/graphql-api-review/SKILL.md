---
name: graphql-api-review
description: "Review GraphQL schemas and resolvers for contract quality, authorization and query-cost abuse."
---

# Graphql Api Review

## Purpose
Review GraphQL schemas and resolvers for contract quality, authorization and query-cost abuse.

## Evidence to collect
Inspect schema types, nullability, field deprecations, resolver ownership, dataloaders, pagination, directives, persisted queries, introspection and authorization checks.

## Domain procedure
Check N+1 fetches, unbounded connections, recursive fragments, alias/batch abuse, field-level authorization, tenant leaks, error leakage and schema evolution. Define complexity/depth limits and consistent cursor semantics.

## Verification
Test deeply nested queries, aliases, oversized batches, null propagation, resolver failures, cross-tenant object IDs, pagination boundaries and deprecated client compatibility.

## Deliverables
Deliver schema findings, resolver/query cost map, authorization tests and safe complexity limits. Do not rely only on root-field authorization when nested fields expose protected data.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
