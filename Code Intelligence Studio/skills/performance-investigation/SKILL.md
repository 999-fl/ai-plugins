---
name: performance-investigation
description: "Investigate performance using measurable hypotheses rather than guesses."
---

# Performance Investigation

Establish a baseline and target metric first: latency distribution, throughput, CPU, memory, I/O, allocations or startup time. Trace hot paths and data volume. Form falsifiable bottleneck hypotheses, then select the smallest profiling or benchmark experiment. Check algorithmic complexity, query patterns, caching correctness, contention, batching and resource lifecycle. Do not claim a speedup without measurements. Preserve correctness and document trade-offs.
