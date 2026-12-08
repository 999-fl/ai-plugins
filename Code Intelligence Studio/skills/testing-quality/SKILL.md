---
name: testing-quality
description: "Create effective test strategies, test cases, regression coverage, and failure analysis across software layers."
---

# Testing and Quality Engineering

Use when adding features, fixing bugs, reviewing test coverage, or diagnosing test failures.

- Derive tests from contracts, invariants, user journeys, and failure modes.
- Cover happy path, boundaries, invalid input, missing data, permissions, timeouts, retries, concurrency, persistence, and backward compatibility as applicable.
- Choose the right layer: unit for isolated logic; integration for real boundaries; contract for interfaces; end-to-end for critical journeys. Avoid overusing brittle UI tests.
- Use deterministic fixtures, controlled clocks/randomness, isolated external services, and cleanup.
- Assert observable behavior, not private implementation details.
- Include regression tests for every confirmed defect and tests for security boundaries.
- Consider property-based, fuzz, mutation, load, and accessibility testing when justified.
- Review flakiness, coverage gaps, test runtime, and false confidence from mocks.

If execution is available and authorised, run the narrowest relevant test first, then broader checks. Capture exact commands and outcomes. Distinguish passed, failed, skipped, not run, and blocked. Never claim success from a test plan alone.
