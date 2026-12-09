---
name: event-driven-architecture
description: "Design event flows that remain reliable under retries, duplicates, reordering and consumer outages."
---

# Event Driven Architecture

## Purpose
Design event flows that remain reliable under retries, duplicates, reordering and consumer outages.

## Evidence to collect
Map producers, brokers, topics, schemas, partitions, ordering keys, consumers, retention, dead-letter queues, replay and side effects.

## Domain procedure
Define event identity, schema evolution, delivery semantics, idempotent handlers, outbox publishing, poison-message policy, ordering scope and backpressure. Avoid assuming exactly-once delivery across independent systems.

## Verification
Test duplicate/replayed events, out-of-order sequences, consumer crash before/after commit, broker outage, schema-version mismatch, poison messages and partition rebalance.

## Deliverables
Deliver event catalog, compatibility rules, ordering/idempotency guarantees, recovery playbook and observable lag/error metrics.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
