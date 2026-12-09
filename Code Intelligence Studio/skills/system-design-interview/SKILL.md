---
name: system-design-interview
description: "Structure system-design analysis around requirements, bottlenecks, trade-offs and operational failure modes."
---

# System Design Interview

## Purpose
Structure system-design analysis around requirements, bottlenecks, trade-offs and operational failure modes.

## Evidence to collect
Clarify users, use cases, scale, latency/availability targets, consistency, data retention, privacy, budget, regions and team constraints before drawing components.

## Domain procedure
Estimate traffic/storage/bandwidth, define APIs/data model, choose partitioning/caching/queues, analyze hot keys, fan-out, consistency and failure domains. Explain alternatives and why they fit the stated constraints.

## Verification
Walk through overload, region loss, duplicate events, partial writes, migrations, abuse and observability. Validate estimates with order-of-magnitude calculations and revise architecture when assumptions change.

## Deliverables
Deliver requirements, estimates, architecture diagram, key trade-offs, bottlenecks, failure plan and open questions. Do not present an unqualified technology shopping list.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
