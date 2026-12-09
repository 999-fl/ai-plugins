---
name: threat-modeling-workshop
description: "Facilitate a practical threat model that prioritizes attacker paths and verifiable mitigations."
---

# Threat Modeling Workshop

## Purpose
Facilitate a practical threat model that prioritizes attacker paths and verifiable mitigations.

## Evidence to collect
Define system scope, assets, actors, trust boundaries, data flows, entry points, privileges, deployment context and attacker assumptions with system owners.

## Domain procedure
Use STRIDE or abuse-case analysis where useful. Enumerate spoofing, tampering, repudiation, information disclosure, denial of service and privilege escalation. Rank by likelihood, impact, exposure and existing controls.

## Verification
Convert high-priority threats into testable security requirements and negative tests. Review mitigations against residual risk, operational burden and bypass paths.

## Deliverables
Deliver data-flow diagram, prioritized threat register, owners, mitigations, tests and accepted residual risks. Do not treat a workshop checklist as proof that threats are eliminated.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
