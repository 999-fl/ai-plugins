---
name: feature-flag-engineering
description: "Design feature flags that support safe rollout without becoming permanent hidden complexity."
---

# Feature Flag Engineering

## Purpose
Design feature flags that support safe rollout without becoming permanent hidden complexity.

## Evidence to collect
Inventory flag purpose, owner, type, default, targeting rules, evaluation location, persistence, expiry and rollback behavior.

## Domain procedure
Separate release, experiment and operational kill-switch flags. Check secure targeting, deterministic cohorts, server/client consistency, fail-open versus fail-closed behavior, stale cache and interaction with authorization.

## Verification
Test default state, missing provider, provider outage, user/tenant targeting, percentage stability, concurrent evaluation and flag removal. Confirm old branches can be deleted after rollout.

## Deliverables
Deliver a flag registry with owner and expiry, rollout/rollback plan, telemetry and removal issue. Never use a feature flag as a substitute for permission checks.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
