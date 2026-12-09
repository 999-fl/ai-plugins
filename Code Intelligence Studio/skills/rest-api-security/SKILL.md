---
name: rest-api-security
description: "Review REST endpoints for authentication, authorization, input handling and protocol abuse."
---

# Rest Api Security

## Purpose
Review REST endpoints for authentication, authorization, input handling and protocol abuse.

## Evidence to collect
Inventory routes, methods, object identifiers, auth middleware, CORS, CSRF, serialization, file handling, rate limits and sensitive response fields.

## Domain procedure
Check BOLA/IDOR, mass assignment, parameter pollution, injection, SSRF, open redirects, unsafe deserialization, cache poisoning, method confusion and excessive data exposure. Validate object ownership on every read/write.

## Verification
Test unauthenticated and insufficient-scope access, cross-user IDs, malformed JSON, oversized bodies, alternate HTTP methods, hostile URLs, pagination leaks and error disclosure.

## Deliverables
Deliver route-by-route risk matrix, minimal exploit reproduction, mitigations and negative tests. Do not rely on API gateway auth alone for object-level policy.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
