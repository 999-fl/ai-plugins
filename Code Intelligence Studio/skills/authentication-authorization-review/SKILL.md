---
name: authentication-authorization-review
description: "Verify identity proof, session lifecycle and object-level permission checks across every sensitive path."
---

# Authentication Authorization Review

## Purpose and scope
Verify identity proof, session lifecycle and object-level permission checks across every sensitive path.

## Evidence to gather
Trace login, MFA, token issuance/refresh/revocation, cookies, password reset, logout, service identities, role mapping and authorization middleware. Inventory routes and tool calls that access private data or mutate state.

## Specialist procedure
Check credential storage, password hashing, PKCE/state/nonce where applicable, issuer/audience/scope validation, session fixation, CSRF, CORS, IDOR, role escalation, confused deputy and account recovery. Authorize each object against the authenticated principal, not merely a supplied ID.

## Verification matrix
Test no token, malformed/expired token, wrong issuer/audience, insufficient scope, revoked session, cross-user object reference, role downgrade, CSRF and concurrent refresh. Verify denial is consistent across REST, MCP and background paths.

## Required handoff
Deliver an endpoint/action permission matrix, findings by exploitability, exact negative tests and residual assumptions. Never treat possession of an opaque object ID as authorization.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
