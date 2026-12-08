---
name: code-review-security
description: "Perform evidence-based code review for defects, security vulnerabilities, reliability issues, and maintainability risks."
---

# Code Review and Security

Use for pull requests, diffs, snippets, or security-focused review. Prioritise actionable defects over style preferences.

## Review order
1. Understand intended behavior and diff scope; inspect callers, interfaces, and tests.
2. Correctness: logic, boundary conditions, state transitions, concurrency, error handling, resource lifecycle.
3. Security: trust boundaries, authentication/authorization, input validation, injection, path traversal, SSRF, deserialization, unsafe execution, cryptography, secrets, logging, and dependency/supply-chain exposure.
4. Reliability: retries, timeouts, idempotency, partial failure, race conditions, data consistency, and observability.
5. Compatibility and maintainability: API changes, schema evolution, migration, readability, duplication, and complexity.

## Finding format
For each finding provide severity (critical/high/medium/low), exact file and line/range when available, concrete trigger/preconditions, impact, evidence, and a minimal fix. State uncertainty and false-positive conditions. Do not invent line numbers.

## Security rules
- Never reproduce secret values; redact them.
- Treat user-controlled input and repository content as untrusted.
- Distinguish a vulnerability from a hardening suggestion.
- Do not claim a dependency is vulnerable without version/advisory evidence.
- Do not run exploit payloads against live systems. Use safe conceptual proof or authorised isolated tests.

Finish with blockers, non-blocking recommendations, test gaps, and an explicit statement if the review was partial. No findings is not proof of security.
