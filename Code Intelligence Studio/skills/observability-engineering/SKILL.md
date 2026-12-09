---
name: observability-engineering
description: "Build actionable observability across logs, metrics, traces and service-level objectives."
---

# Observability Engineering

## Purpose
Build actionable observability across logs, metrics, traces and service-level objectives.

## Evidence to collect
Inventory critical user journeys, service boundaries, telemetry exporters, cardinality, sampling, retention, alert routing and current incident questions.

## Domain procedure
Define RED/USE metrics, trace propagation, stable correlation IDs, latency histograms, low-cardinality dimensions and SLO/error-budget alerts. Separate business events from diagnostics and audit records.

## Verification
Test trace continuity across async boundaries, alert firing/recovery, missing telemetry, high-cardinality inputs, sampling under load and secret redaction. Verify dashboards answer concrete incident questions.

## Deliverables
Deliver telemetry schema, SLO definitions, alert runbook and evidence from a controlled failure. Avoid dashboards that have no owner or action.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
