---
name: application-security-architecture
description: "Threat-model application boundaries and design layered controls against realistic abuse."
---

# Application Security Architecture

## Purpose and scope
Threat-model application boundaries and design layered controls against realistic abuse.

## Evidence to gather
Map users, trust zones, entry points, sensitive data, identities, privileged operations, external dependencies, storage, queues and administrative paths. Identify attacker capabilities and assets before proposing controls.

## Specialist procedure
Model authentication versus authorization, tenant/object ownership, session lifecycle, CSRF, SSRF, injection, deserialization, file handling, secrets, supply chain and abuse/rate limits. Prefer deny-by-default authorization and narrow capabilities.

## Verification matrix
Validate controls with negative tests: unauthenticated access, cross-user object IDs, stale sessions, forged origins, hostile URLs/files, oversized input, replay and privilege escalation. Verify security headers and secret redaction.

## Required handoff
Produce a data-flow diagram, threat scenarios, mitigations, residual risks, test cases and ownership. Do not label a system secure solely because a checklist is complete.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
