---
name: test-data-management
description: "Create realistic, safe and reproducible test data without leaking production information."
---

# Test Data Management

## Purpose
Create realistic, safe and reproducible test data without leaking production information.

## Evidence to collect
Inventory fixtures, factories, snapshots, seeded databases, PII fields, test environment sharing, cleanup behavior and data lifecycle.

## Domain procedure
Prefer synthetic or irreversibly anonymized datasets; isolate per-test state, use deterministic seeds, version fixtures and define referential integrity. Avoid shared mutable fixtures and production exports.

## Verification
Test parallel execution, cleanup after failure, schema migration, locale/time-zone boundaries, large datasets and privacy scans. Verify tests do not depend on execution order.

## Deliverables
Deliver fixture strategy, seed/version policy, cleanup guarantees and privacy evidence. Never copy production records into test environments without approved minimization and protection.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
