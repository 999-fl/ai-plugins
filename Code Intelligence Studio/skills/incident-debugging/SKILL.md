---
name: incident-debugging
description: "Run disciplined root-cause analysis for production-like failures."
---

# Incident Debugging

Use for outages, failed deployments, data loss, authentication incidents and intermittent faults.

## Workflow
1. Capture exact symptoms, scope, start time, environment, recent changes and reproduction.
2. Separate immediate impact mitigation from permanent root-cause correction.
3. Build a timeline from logs, metrics, traces, deployment events and request IDs.
4. Find the first application-owned failure; distinguish primary cause from downstream symptoms.
5. Form competing hypotheses and test them with the smallest safe experiment.
6. Prefer reversible mitigations. Preserve logs and state; do not delete evidence or run destructive commands.
7. Verify recovery with observable signals and check for recurrence.

## Output
Provide impact, timeline, confirmed cause, contributing factors, evidence, mitigation, permanent fix, prevention, owner actions and unknowns. If evidence is insufficient, state the leading hypothesis and the next discriminating test rather than asserting a root cause.
