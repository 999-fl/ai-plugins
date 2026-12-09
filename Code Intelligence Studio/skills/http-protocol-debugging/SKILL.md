---
name: http-protocol-debugging
description: "Diagnose HTTP failures from wire-level evidence and protocol semantics."
---

# Http Protocol Debugging

## Purpose
Diagnose HTTP failures from wire-level evidence and protocol semantics.

## Evidence to collect
Capture method, URL, headers, body size, status, timing, redirects, TLS details, proxy hops, connection reuse and request/correlation IDs with secrets redacted.

## Domain procedure
Inspect DNS/TLS, SNI, ALPN, proxy forwarding, content negotiation, compression, chunking, keep-alive, HTTP/2 multiplexing, retry semantics, cache validators and intermediary behavior. Distinguish client, gateway and origin responses.

## Verification
Reproduce with minimal curl/httpx requests; test redirects, malformed headers, timeout phases, partial body, compression, connection reset, proxy path and retry/idempotency behavior. Compare direct-origin and proxied requests.

## Deliverables
Provide a timestamped request trace, layer where failure originates, exact reproduction and protocol-level evidence. Never paste live Authorization/Cookie headers into logs.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
