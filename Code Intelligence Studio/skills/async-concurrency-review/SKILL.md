---
name: async-concurrency-review
description: "Detect race conditions, deadlocks, cancellation bugs and resource leaks in concurrent code."
---

# Async Concurrency Review

## Purpose and scope
Detect race conditions, deadlocks, cancellation bugs and resource leaks in concurrent code.

## Evidence to gather
Map tasks, threads, event loops, shared mutable state, locks, queues, callbacks, cancellation paths, timeouts and shutdown behavior. Identify which operations can overlap and which invariants must remain atomic.

## Specialist procedure
Check lock ordering and lock scope, re-entrancy, async blocking calls, cancellation-safe cleanup, bounded queues, backpressure, duplicate work, lost updates and stale cache writes. Prefer immutable messages and narrowly scoped synchronization.

## Verification matrix
Use deterministic barriers/fakes to test simultaneous requests, cancellation during I/O, timeout, retry overlap, worker shutdown, lock contention and partial failure. Add stress tests only after deterministic regression coverage.

## Required handoff
Report the shared state, interleaving that causes failure, invariant, fix and concurrency test. Avoid adding locks without proving the race and documenting the lock order.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
