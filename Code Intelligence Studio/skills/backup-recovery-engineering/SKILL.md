---
name: backup-recovery-engineering
description: "Prove that backups can restore usable data within stated recovery objectives."
---

# Backup Recovery Engineering

## Purpose and scope
Prove that backups can restore usable data within stated recovery objectives.

## Evidence to gather
Identify critical datasets, write paths, consistency boundaries, encryption keys, retention, backup frequency, RPO/RTO, dependencies and who can initiate recovery. Distinguish replication from backup.

## Specialist procedure
Design versioned, encrypted, integrity-checked backups with least-privilege access, immutable/offline copies where appropriate, retention limits and documented key recovery. Include database consistency, attachment/blob references and schema migrations.

## Verification matrix
Perform restore drills into an isolated target. Verify checksums, row/object counts, permissions, application startup, referential integrity, point-in-time selection and recovery timing. Test missing key, corrupt archive and partial backup scenarios.

## Required handoff
Report measured RPO/RTO, restore evidence, gaps, key custody, runbook and next drill date. A successful backup job is not proof of recoverability.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
