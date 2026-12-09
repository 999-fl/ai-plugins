---
name: rate-limit-design
description: "Protect endpoints and tools against abuse while preserving legitimate burst behavior."
---

# Rate Limit Design

## Purpose
Protect endpoints and tools against abuse while preserving legitimate burst behavior.

## Evidence to collect
Inventory expensive operations, identity dimensions, unauthenticated paths, tenant quotas, concurrency, burst requirements, shared storage and retry behavior.

## Domain procedure
Choose token bucket/sliding window/concurrency limits per operation. Define key derivation, distributed consistency, trusted proxy handling, `Retry-After`, fail-open/closed policy and fairness. Avoid attacker-controlled high-cardinality keys.

## Verification
Test boundary bursts, clock skew, parallel workers, key spoofing, shared NAT, anonymous traffic, backend outage, retry storms and limit reset. Verify headers and observability.

## Deliverables
Deliver policy table, key model, thresholds/rationale, client retry guidance and load-test evidence. Never rate-limit solely by an untrusted forwarded IP.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
