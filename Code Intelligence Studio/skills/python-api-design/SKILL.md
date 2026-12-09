---
name: python-api-design
description: "Design Python APIs with explicit contracts, typing, error semantics and stable extension points."
---

# Python Api Design

## Purpose
Design Python APIs with explicit contracts, typing, error semantics and stable extension points.

## Evidence to collect
Inspect public functions/classes, annotations, defaults, exceptions, context managers, async behavior, serialization, compatibility promises and call sites.

## Domain procedure
Prefer keyword-only options for extensible APIs, precise protocols/types, immutable defaults, explicit ownership/cleanup and domain-specific exceptions. Check sync/async consistency, iterator exhaustion, cancellation and import side effects.

## Verification
Test public examples, type-check representative callers, exercise invalid inputs, default behavior, resource cleanup, subclass/protocol compatibility and supported Python versions.

## Deliverables
Deliver API surface diff, migration notes, typing evidence and tests. Avoid exposing internal mutable objects or changing exceptions/defaults without assessing callers.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
