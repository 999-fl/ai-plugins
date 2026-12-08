---
name: performance-engineering
description: "Investigate performance using workload models, profiling evidence, algorithmic analysis and regression benchmarks."
---

# Performance Engineering

Define the performance objective and representative workload. Inspect algorithmic complexity, hot paths, allocations, I/O, caching, concurrency, memory growth and tail latency. Form measurable hypotheses and choose the least intrusive profiler or benchmark actually available.

Capture a baseline before changing code. Optimise only measured bottlenecks, preserve semantics, and compare before/after results under equivalent conditions. Include variance and environment details. Never present an unmeasured optimization as a proven speedup.
