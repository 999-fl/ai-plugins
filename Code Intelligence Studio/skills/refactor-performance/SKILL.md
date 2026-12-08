---
name: refactor-performance
description: "Improve code structure and runtime performance while preserving behavior and measuring trade-offs."
---

# Refactoring and Performance

Use for cleanup, simplification, performance tuning, scalability, memory use, and technical debt.

## Refactoring
- Establish existing behavior with tests or explicit invariants before editing.
- Identify one coherent change and keep diffs small.
- Preserve public contracts, serialization, ordering, error semantics, and side effects unless a breaking change is requested.
- Avoid mixing formatting, dependency upgrades, and behavior changes.
- Remove abstractions only when evidence shows they add complexity; avoid speculative generalisation.

## Performance
- Define the user-visible or system-level metric (latency percentile, throughput, memory, startup, battery, bundle size).
- Profile or benchmark before optimising; identify the dominant cost.
- Check algorithmic complexity, I/O, network round trips, allocation, caching, contention, and rendering.
- Consider cache invalidation, memory growth, stale data, and concurrency when proposing caching.
- Benchmark representative workloads and compare before/after under equivalent conditions.

Report baseline, bottleneck evidence, change, measured impact, trade-offs, and regression checks. If no profiler/benchmark ran, label the improvement as a hypothesis rather than measured fact.
