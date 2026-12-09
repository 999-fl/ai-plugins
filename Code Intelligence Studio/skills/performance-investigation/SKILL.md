---
name: performance-investigation
description: "Investigate performance using measurable hypotheses rather than guesses."
---

# Performance Investigation

Use when latency, throughput, memory, startup time, CPU, I/O or cost is a concern.

## Workflow
1. Establish a workload model and baseline: p50/p95/p99 latency, throughput, concurrency, data size and resource limits.
2. Define a measurable target and identify the user-visible bottleneck.
3. Trace hot paths and collect profiles, query plans, allocation data or runtime metrics appropriate to the stack.
4. Form falsifiable hypotheses and run the smallest controlled benchmark or profiling experiment.
5. Check algorithmic complexity, repeated I/O, N+1 queries, serialization, contention, batching, caching correctness and resource lifecycle.
6. Compare before/after under the same workload; include variance and regressions.
7. Preserve correctness, security and observability. Consider memory/CPU/cost trade-offs.

## Output
Report baseline, workload, bottleneck evidence, experiment, measured change, confidence, side effects and follow-up. Do not claim a speedup from intuition or a single noisy run.
