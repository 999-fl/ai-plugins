---
name: frontend-state-management
description: "Design frontend state so updates are predictable, testable and resilient to navigation and network failures."
---

# Frontend State Management

## Purpose
Design frontend state so updates are predictable, testable and resilient to navigation and network failures.

## Evidence to collect
Inventory local component state, shared stores, server cache, URL state, persistence, async requests, subscriptions and cross-tab behavior.

## Domain procedure
Define ownership and lifetime for each state value. Prevent stale responses overwriting newer state, duplicate fetches, derived-state drift, mutation leaks and cache invalidation gaps. Keep secrets out of persistent browser storage.

## Verification
Test rapid navigation, out-of-order responses, retries, cancellation, offline/online transitions, refresh/deep links, multi-tab changes and stale cached data. Verify loading, empty, error and success states.

## Deliverables
Deliver a state ownership map, transition model, cache invalidation rules and deterministic UI tests. Avoid introducing a global store for state used by one component.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
