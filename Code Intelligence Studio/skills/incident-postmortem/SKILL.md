---
name: incident-postmortem
description: "Produce blameless postmortems that convert incidents into verifiable system improvements."
---

# Incident Postmortem

## Purpose
Produce blameless postmortems that convert incidents into verifiable system improvements.

## Evidence to collect
Collect impact window, affected users, service objectives, detection time, response timeline, deploy/config events, logs, metrics, traces and decisions made during mitigation.

## Domain procedure
Separate trigger, technical root cause, contributing conditions, detection gaps and organizational/systemic factors. Avoid blame language and unsupported causal claims. Assess blast radius, data integrity and recovery completeness.

## Verification
Validate timeline against telemetry, confirm remediation effectiveness, test monitoring alerts and ensure action items have owners, due dates and measurable completion criteria.

## Deliverables
Deliver executive summary, impact, timeline, causal analysis, what went well/poorly, corrective actions and residual risks. Do not publish secrets or speculate about individual intent.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
