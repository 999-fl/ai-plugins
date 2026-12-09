---
name: cloud-deployment-review
description: "Review cloud deployment designs for secure exposure, repeatability, recoverability and operational fit."
---

# Cloud Deployment Review

## Purpose
Review cloud deployment designs for secure exposure, repeatability, recoverability and operational fit.

## Evidence to collect
Inspect IaC, identity bindings, network ingress/egress, secrets, resource SKUs, health probes, autoscaling, storage, observability, rollback and environment-specific parameters.

## Domain procedure
Trace bootstrap from empty subscription to healthy service. Check idempotency, least privilege, immutable images, secret injection, TLS, dependency readiness, scale-to-zero effects, state durability and teardown boundaries. Compare declared IaC with actual runtime configuration.

## Verification
Run template lint/compile, policy checks, deployment what-if, clean-environment deployment, health checks, restart/scale tests and rollback rehearsal. Verify no paid resources or permissive defaults are introduced.

## Deliverables
Deliver a resource inventory, deployment sequence, security/cost risks, reproducible validation and rollback steps. Separate template validity from a successful live deployment.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
