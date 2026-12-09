---
name: mobile-offline-first-design
description: "Design mobile experiences that remain correct when connectivity is absent, intermittent or expensive."
---

# Mobile Offline First Design

## Purpose
Design mobile experiences that remain correct when connectivity is absent, intermittent or expensive.

## Evidence to collect
Map offline journeys, cached entities, write operations, synchronization triggers, conflict policy, identity changes, local encryption and data retention.

## Domain procedure
Define source-of-truth per field, queue durability, idempotent mutation IDs, conflict resolution, retry/backoff, tombstones and user-visible pending/error state. Handle logout/account switch without cross-account cache leakage.

## Verification
Test airplane mode, intermittent connectivity, app kill during sync, duplicate upload, stale server version, concurrent edits, token expiry and device storage pressure. Verify local data is encrypted where sensitivity requires it.

## Deliverables
Deliver offline capability matrix, sync state machine, conflict examples, data deletion behavior and reproducible tests. Do not label a cached screen offline-capable if writes silently disappear.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
