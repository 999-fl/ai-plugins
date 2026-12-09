---
name: desktop-application-security
description: "Review desktop application boundaries, local privileges, IPC and update channels."
---

# Desktop Application Security

## Purpose
Review desktop application boundaries, local privileges, IPC and update channels.

## Evidence to collect
Inspect packaging, auto-updater, code signing, IPC handlers, custom URI schemes, deep links, local storage, credential vault usage, child processes, file dialogs and installer privileges.

## Domain procedure
Check renderer-to-main trust boundaries, origin validation, command injection, path traversal, arbitrary file access, insecure update manifests, downgrade/replay, unsigned binaries and secrets stored in plaintext. Apply least privilege to helpers and services.

## Verification
Test hostile IPC payloads, forged origins, malformed deep links, traversal paths, untrusted update metadata, update rollback and install/uninstall permissions. Verify signatures and updater channel policy.

## Deliverables
Produce a component trust map, exploitable paths, mitigations, platform-specific tests and signing/update requirements. Do not assume desktop packaging makes web content trusted.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
