---
name: secure-implementation
description: "Implement features with threat modelling, least privilege and secure defaults."
---

# Secure Implementation

Use when adding authentication, storage, APIs, file handling, automation or other trust-boundary behavior.

## Workflow
1. Define assets, actors, trust boundaries, entry points and abuse cases.
2. Validate input at boundaries; enforce authorization server-side and per operation.
3. Use parameterized queries, context-aware output encoding and safe serialization.
4. Protect secrets with approved secret stores; redact logs and error responses.
5. Constrain file paths, archive extraction, network destinations, resource use and execution permissions.
6. Check SSRF, injection, path traversal, deserialization, race conditions, insecure defaults, replay and sensitive data exposure.
7. Add negative tests for unauthorized, malformed, oversized, stale and replayed requests.
8. Keep privileges narrow and require explicit approval for destructive, external or production-impacting actions.

## Output
Describe threat model, controls, test evidence, residual risks and any operation that remains unsafe. Distinguish a confirmed vulnerability from a hardening recommendation; avoid unsupported severity claims.
