---
name: resilience-chaos-testing
description: "Test whether systems maintain bounded failure behavior when dependencies, processes or networks fail."
---

# Resilience Chaos Testing

## Purpose
Test whether systems maintain bounded failure behavior when dependencies, processes or networks fail.

## Evidence to collect
Map critical paths, dependency graph, retry/backoff, queues, state stores, health checks, failover and recovery objectives. Identify blast radius before injecting faults.

## Domain procedure
Choose controlled faults such as latency, connection reset, 5xx, process kill, disk pressure, token expiry and partial writes. Define abort thresholds, steady-state baseline and recovery signals.

## Verification
Run in isolated/non-production environments with explicit limits. Verify graceful degradation, bounded retries, queue recovery, data integrity, idempotency and no retry amplification. Stop if safety thresholds are crossed.

## Deliverables
Deliver experiment hypothesis, fault scope, timeline, measured impact, recovery evidence and follow-up. Do not run destructive chaos against production without explicit authorization.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
