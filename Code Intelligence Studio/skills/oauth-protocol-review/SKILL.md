---
name: oauth-protocol-review
description: "Trace discovery, issuer, resource metadata, client identification, redirect validation, PKCE, code exchange, audience, scopes, expiry and revocation."
---

# Oauth Protocol Review

## Purpose
Trace discovery, issuer, resource metadata, client identification, redirect validation, PKCE, code exchange, audience, scopes, expiry and revocation.

## Evidence to collect
Inspect protected-resource metadata, authorization-server metadata, issuer consistency, CIMD/DCR client validation, redirect allowlists, state/CSRF, PKCE, token storage, resource propagation and token verification.

## Domain procedure
Require S256, exact redirect matching, state binding, issuer identification on success and trusted error redirects, audience/resource equality, scope checks, short access TTL, refresh rotation, replay handling and revocation. Validate CIMD URLs without following redirects or accepting arbitrary hosts.

## Verification
Test wrong issuer/audience, missing resource, PKCE mismatch, state/CSRF failure, callback mismatch, code replay, refresh reuse, revoked token, expired token, malformed CIMD and all authorization error callback paths.

## Deliverables
Deliver an endpoint/claim matrix, threat model, negative tests and a live client interoperability result if available. Prefer an established provider over custom cryptography; never claim compatibility without testing the actual client.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
