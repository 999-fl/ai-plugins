---
name: architecture-decision-records
description: "Create decision records that preserve context, alternatives, consequences and revisit conditions."
---

# Architecture Decision Records

## Purpose and scope
Create decision records that preserve context, alternatives, consequences and revisit conditions.

## Evidence to gather
Gather the decision trigger, constraints, stakeholders, current architecture, operational ownership, scale assumptions, dependencies, security needs and reversibility. Separate hard constraints from preferences.

## Specialist procedure
Write a concise ADR with status, context, decision, alternatives considered, positive/negative consequences, migration impact, failure modes and rejected-option rationale. Link source evidence and related decisions.

## Verification matrix
Check that the decision is implementable, consistent with neighboring ADRs, and explicit about observability, rollback, cost, data ownership and compatibility. Add supersedes/superseded-by links when decisions change.

## Required handoff
Deliver a numbered Markdown ADR and a short decision summary. Do not record an implementation choice as accepted until the accountable owner approves it.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
