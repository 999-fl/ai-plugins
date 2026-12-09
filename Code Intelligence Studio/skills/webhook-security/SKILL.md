---
name: webhook-security
description: "Secure webhook ingestion and delivery against forgery, replay, duplicate processing, SSRF and delivery storms."
---

# Webhook Security

## Purpose
Secure webhook ingestion and delivery against forgery, replay, duplicate processing, SSRF and delivery storms.

## Evidence to collect
Map each provider, endpoint, signing algorithm, secret rotation method, timestamp tolerance, event identifier, delivery retry policy, source network, payload schema, downstream side effect and acknowledgement behavior. Inspect raw-body handling, reverse proxies, queueing and audit logs.

## Domain procedure
1. Verify signatures over the exact raw request bytes using constant-time comparison; reject unsigned or unsupported algorithms and never trust a parsed/re-serialized body.
2. Validate timestamp freshness and bind the signature to the intended endpoint/provider. Design key rotation with overlapping current/next secrets and explicit retirement.
3. Persist a unique provider/event ID before acknowledging delivery. Make handlers idempotent so retries cannot repeat payments, deployments, notifications or destructive actions.
4. Enforce body size, content type, schema version, request timeout and per-provider rate limits. Do not fetch arbitrary URLs embedded in payloads; route any callback URL through SSRF-safe destination validation.
5. Acknowledge quickly after durable enqueue, then process asynchronously with bounded retries, exponential backoff, dead-letter handling and operator replay controls.
6. Protect outbound webhook delivery with TLS verification, signed payloads, stable event IDs, bounded response reads and destination allowlists where the product contract permits them.

## Verification
Test invalid signature, altered body, stale/future timestamp, replayed event ID, duplicate concurrent delivery, rotated key, malformed JSON, oversized body, slow consumer, downstream outage, retry exhaustion and malicious callback URLs. Confirm no side effect occurs before authentication and idempotency checks pass.

## Deliverables
Provide a provider-by-provider trust matrix, signature verification evidence, replay/idempotency design, retry/dead-letter policy, secret-rotation runbook and negative tests. Distinguish inbound verification from outbound signing and never claim delivery exactly once.

## Safety and quality rules
- Keep signing secrets out of logs, URLs, error messages and test output.
- Use provider-documented canonicalization and signature formats; do not invent a compatible scheme.
- Preserve raw request bytes until signature verification completes.
- Never allow a webhook payload to select an unrestricted internal network destination.
