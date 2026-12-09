---
name: privacy-data-minimization
description: "Reduce collection, retention and exposure of personal or sensitive data throughout a system."
---

# Privacy Data Minimization

## Purpose
Reduce collection, retention and exposure of personal or sensitive data throughout a system.

## Evidence to collect
Map data subjects, data categories, collection points, purposes, recipients, logs, analytics, backups, processors, retention and deletion pathways.

## Domain procedure
Challenge each field for necessity; prefer derived/coarse data, short retention, purpose limitation and access separation. Check consent/legal basis assumptions, data residency, export/delete workflows, identifiers in logs and third-party SDK leakage.

## Verification
Test deletion across primary DB, caches, object storage, search indexes, logs and backups according to policy. Verify analytics redaction, access controls, export completeness and retention expiry.

## Deliverables
Deliver data inventory, minimization decisions, retention schedule, deletion evidence and unresolved compliance questions. Do not claim legal compliance from technical controls alone.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
