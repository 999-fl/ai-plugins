---
name: file-upload-security
description: "Protect upload pipelines from malicious content, resource exhaustion and unsafe retrieval."
---

# File Upload Security

## Purpose
Protect upload pipelines from malicious content, resource exhaustion and unsafe retrieval.

## Evidence to collect
Trace upload endpoints, MIME detection, filenames, archive extraction, temporary storage, antivirus/scanning, object storage, processing queues and download authorization.

## Domain procedure
Enforce size/count limits, content sniffing, extension allowlists, random storage keys, path normalization, archive bomb limits, symlink rejection, malware quarantine, safe parsers and tenant-bound retrieval. Store outside executable web roots.

## Verification
Test polyglots, spoofed MIME, double extensions, traversal, zip bombs, nested archives, symlinks, oversized streams, malformed images/documents and cross-tenant download attempts.

## Deliverables
Deliver an upload threat model, limit table, quarantine/retention policy, negative tests and safe download headers. Never trust client-supplied filename or Content-Type.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
