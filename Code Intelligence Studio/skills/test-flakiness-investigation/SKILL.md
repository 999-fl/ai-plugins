---
name: test-flakiness-investigation
description: "Find and remove nondeterminism in tests without weakening assertions."
---

# Test Flakiness Investigation

## Purpose
Find and remove nondeterminism in tests without weakening assertions.

## Evidence to collect
Collect repeated-run history, failure signatures, environment, test order, concurrency, timing, external dependencies, random seeds and shared resources.

## Domain procedure
Classify race, clock/timezone, eventual consistency, port collision, leaked state, network dependency, order dependence and resource exhaustion. Reproduce with fixed seed and controlled repetition before changing code.

## Verification
Run isolated and parallel repetitions, inject deterministic clocks/fakes, verify cleanup, and compare failure rate before/after. Keep assertions meaningful; quarantine only with owner and expiry.

## Deliverables
Deliver failure taxonomy, reproduction, confirmed cause or next discriminating experiment, fix and flake-rate evidence. Do not add sleeps or retry loops as the default fix.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
