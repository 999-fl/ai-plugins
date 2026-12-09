---
name: api-performance-review
description: "Find API latency and throughput bottlenecks using workload evidence rather than guesswork."
---

# Api Performance Review

## Purpose and scope
Find API latency and throughput bottlenecks using workload evidence rather than guesswork.

## Evidence to gather
Capture request mix, payload sizes, concurrency, p50/p95/p99 latency, error rate, database calls, outbound calls, serialization cost, cache hit rate and resource saturation.

## Specialist procedure
Trace critical endpoints end to end. Identify N+1 queries, unbounded result sets, synchronous blocking in async handlers, repeated auth/metadata lookups, oversized responses, connection churn and missing timeouts. Rank work by measured contribution.

## Verification matrix
Benchmark a representative baseline and candidate change under equivalent load. Test cold/warm cache, concurrent requests, large inputs, downstream slowness and overload. Confirm correctness and resource use alongside latency.

## Required handoff
Report workload assumptions, reproducible measurements, bottleneck evidence, expected trade-offs and regression thresholds. Do not claim a speedup from microbenchmarks that do not represent production traffic.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
