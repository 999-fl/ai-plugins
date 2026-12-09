---
name: application-logging-review
description: "Improve logs so operators can diagnose incidents without exposing secrets or creating excessive noise."
---

# Application Logging Review

## Purpose and scope
Improve logs so operators can diagnose incidents without exposing secrets or creating excessive noise.

## Evidence to gather
Inspect logger setup, levels, structured fields, correlation IDs, request lifecycle, exception handling, retention, sampling and sensitive-data paths. Identify duplicated stack traces and unbounded user-controlled fields.

## Specialist procedure
Use structured events with stable names, severity, timestamp, trace/request ID and relevant entity IDs. Redact credentials, cookies, tokens, personal data and payloads; bound field lengths; avoid logging secrets in exception messages; keep audit events distinct from debug logs.

## Verification matrix
Test redaction against representative token formats, nested exceptions, multiline input and encoded values. Verify correlation across service boundaries, log volume under repeated failures and that health probes do not flood logs.

## Required handoff
Provide example sanitized events, field schema, severity policy, retention considerations and evidence that secret-bearing test inputs never appear in captured logs.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
