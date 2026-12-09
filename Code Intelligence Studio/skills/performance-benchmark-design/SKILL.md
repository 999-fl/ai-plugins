---
name: performance-benchmark-design
description: "Design benchmarks that measure representative behavior and resist misleading variance."
---

# Performance Benchmark Design

## Purpose
Design benchmarks that measure representative behavior and resist misleading variance.

## Evidence to collect
Define workload model, request distribution, input sizes, concurrency, warm/cold state, environment, hardware, compiler/runtime and success criteria before collecting data.

## Domain procedure
Separate throughput, latency, memory, CPU and tail behavior. Control warmup, sample count, background noise, data generation, cache state and statistical comparison. Include a baseline and meaningful negative controls.

## Verification
Repeat runs, report distributions/confidence, test realistic and stress workloads, profile bottlenecks and verify output correctness. Track regressions against stable thresholds rather than one lucky run.

## Deliverables
Deliver benchmark harness, environment manifest, raw results, analysis and limitations. Do not compare results from materially different runners or workloads.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
