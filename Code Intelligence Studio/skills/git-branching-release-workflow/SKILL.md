---
name: git-branching-release-workflow
description: "Make source control workflows auditable, low-risk and reproducible from change to release."
---

# Git Branching Release Workflow

## Purpose
Make source control workflows auditable, low-risk and reproducible from change to release.

## Evidence to collect
Inspect branch protections, merge strategy, required checks, commit history, tags, release branches, generated artifacts, changelog policy and deployment triggers.

## Domain procedure
Define branch purpose, PR base, change isolation, review gates, version bump, tag provenance, release notes and rollback strategy. Detect stale branches, accidental force-pushes, mismatched tags and unreviewed generated files.

## Verification
Test release from a clean checkout, verify tag points to tested commit, compare artifact source SHA, ensure checks are required and exercise rollback/revert procedure.

## Deliverables
Deliver branch/PR plan, commit-to-artifact traceability and release checklist. Do not merge or retarget a PR without confirming intended base and branch ancestry.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
