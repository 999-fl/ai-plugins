---
name: linux-service-hardening
description: "Harden Linux services through least privilege, controlled startup, filesystem protections and observable operations."
---

# Linux Service Hardening

## Purpose
Harden Linux services through least privilege, controlled startup, filesystem protections and observable operations.

## Evidence to collect
Inspect systemd unit, service user/group, capabilities, writable paths, environment files, sockets, firewall exposure, package provenance, updates and logs.

## Domain procedure
Use dedicated identities, minimal capabilities, `NoNewPrivileges`, filesystem protections, private tmp, restricted address families and explicit writable directories where compatible. Avoid secrets in argv or world-readable env files.

## Verification
Validate unit syntax, effective sandbox properties, startup/restart behavior, denied filesystem/network access, log permissions and graceful shutdown. Test upgrade and rollback with the actual service user.

## Deliverables
Deliver hardened unit/config diff, capability justification, permission matrix and runtime validation. Do not apply hardening blindly if it breaks required device or network access.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
