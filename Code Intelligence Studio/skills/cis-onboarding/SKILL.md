---
name: cis-onboarding
description: "Connect Code Intelligence Studio safely and verify that the user's configured instance exposes the intended tools and skills."
---

# Cis Onboarding

## Purpose and scope
Connect Code Intelligence Studio safely and verify that the user's configured instance exposes the intended tools and skills.

## Evidence to gather
Explain the difference between ChatGPT as the reasoning interface and CIS as the remote MCP capability layer. Check server URL, HTTPS, OAuth discovery, callback configuration, scopes, per-tool security metadata and service health.

## Specialist procedure
Guide connection through ChatGPT's custom MCP/plugin flow, verify OAuth authorization and test read-only discovery before any write-capable tools. Confirm the selected server identity and review permissions, privacy and service-owner controls.

## Verification matrix
Verify protected-resource metadata, authorization-server metadata, `tools/list`, resources/prompts discovery, an authenticated harmless tool call, token refresh and revocation. Confirm Android availability only after the same account connection is visible in the mobile client.

## Required handoff
Return the exact server URL, connection status, authenticated scopes, discovered tool/skill totals and unresolved limitations. Never ask the user to paste access or refresh tokens into chat.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
