---
name: latency-budget-design
description: "Allocate end-to-end latency budgets across client, service, storage and dependency boundaries."
---

# Latency Budget Design

## Purpose
Allocate end-to-end latency budgets across client, service, storage and dependency boundaries.

## Evidence to collect
Collect user-facing SLO, request classes, p50/p95/p99, cold-start behavior, retry policy, queue wait, database latency and external dependency distributions.

## Domain procedure
Set per-hop deadlines that sum below the end-to-end budget, reserve time for serialization/response, avoid retry amplification and distinguish queueing from service time. Account for tail latency, fan-out and cold starts.

## Verification
Load test realistic fan-out and concurrency; inject slow dependencies, connection pool exhaustion, cold cache and retry storms. Verify deadlines propagate and work is cancelled when the caller times out.

## Deliverables
Deliver a budget table, measurement method, timeout hierarchy, overload behavior and alert thresholds. Do not sum averages and present them as a tail-latency guarantee.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
