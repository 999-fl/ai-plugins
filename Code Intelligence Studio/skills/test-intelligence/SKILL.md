---
name: test-intelligence
description: "Design and evaluate meaningful test coverage across layers and failure boundaries."
---

# Test Intelligence

Use when assessing test suites, designing regression coverage or diagnosing weak quality gates.

## Workflow
1. Inventory unit, integration, contract, end-to-end, property, fuzz, regression, migration and performance tests.
2. Map tests to public behavior, critical paths, security boundaries and state transitions.
3. Identify untested branches: malformed input, missing fields, authorization, stale data, retries, timeouts, concurrency and partial failure.
4. Inspect fixtures, isolation, determinism, cleanup, flakiness and environment assumptions.
5. Use coverage reports as evidence of execution, not as a correctness score.
6. Prefer tests that fail on the defect and pass on the corrected behavior.
7. Record commands and exact outcomes; separate executed tests from suggested tests.

## Output
Provide coverage map, high-risk gaps, flaky tests, proposed cases and observed results. Never imply tests were run when only a test plan was written.
