---
name: database-transaction-design
description: "Design transactions that preserve invariants under concurrency and partial failure."
---

# Database Transaction Design

## Purpose
Design transactions that preserve invariants under concurrency and partial failure.

## Evidence to collect
Map business invariants, tables/documents, isolation level, transaction boundaries, external side effects, retries, idempotency keys and expected contention.

## Domain procedure
Check lost updates, write skew, phantom reads, deadlocks, lock ordering, long-running transactions, retry safety and outbox/inbox needs. Keep external network calls outside database transactions unless a documented protocol requires otherwise.

## Verification
Test concurrent updates, duplicate delivery, rollback after mid-operation failure, deadlock retry, timeout, serialization conflicts and idempotent replay. Verify constraints enforce critical invariants at the database boundary.

## Deliverables
Deliver invariant-to-transaction mapping, isolation rationale, retry policy, lock-order notes and concurrency regression tests. Do not assume application-level checks are atomic.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
