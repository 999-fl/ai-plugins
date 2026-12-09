---
name: cloud-cost-engineering
description: "Translate architecture into metered resources, quotas, idle behavior, scale settings and failure-on-credit-exhaustion."
---

# Cloud Cost Engineering

## Purpose and scope
Translate architecture into metered resources, quotas, idle behavior, scale settings and failure-on-credit-exhaustion.

## Evidence to gather
Enumerate each resource, SKU, region, replica floor/ceiling, storage, egress, logs, registry, IP, domain, backup and data-transfer charge. Separate included credit from guaranteed free service and identify which resources continue billing while idle.

## Specialist procedure
Model normal, peak, idle and failure cost. Prefer scale-to-zero and consumption-only SKUs only when their cold-start and quota behavior fits. Treat budgets as alerts, verify actual spending-limit protections, and explicitly reject paid fallback paths.

## Verification matrix
Validate deployment plans before resource creation; test quota exhaustion, credit exhaustion, scale-to-zero, cold start and service suspension. Check that no hidden paid dependency is introduced by logging, networking, storage or Marketplace resources.

## Required handoff
Deliver a resource/SKU ledger, cost assumptions, zero-bill safety gates, exhaustion behavior and a teardown/retention plan. Never create paid resources or upgrade billing without explicit authorization.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
