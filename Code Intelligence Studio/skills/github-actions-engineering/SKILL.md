---
name: github-actions-engineering
description: "Build GitHub Actions workflows that are least-privileged, deterministic and resistant to supply-chain compromise."
---

# Github Actions Engineering

## Purpose
Build GitHub Actions workflows that are least-privileged, deterministic and resistant to supply-chain compromise.

## Evidence to collect
Inspect triggers, permissions, action pins, secrets, environments, artifacts, caches, concurrency groups, runner OS and fork/PR trust boundaries.

## Domain procedure
Use SHA-pinned actions, minimal token permissions, protected environments for deployment, OIDC over long-lived cloud secrets, safe shell quoting and explicit artifact provenance. Avoid executing untrusted PR code with privileged secrets.

## Verification
Test push/PR/manual triggers, fork behavior, cancelled jobs, concurrency, cache poisoning, artifact absence, secret masking and exact-commit deploy gates. Confirm failed tests block image publication/deployment.

## Deliverables
Deliver trigger matrix, permission table, threat findings and successful workflow evidence. Never expose secrets in logs or grant write scopes to read-only jobs.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
