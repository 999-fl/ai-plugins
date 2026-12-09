---
name: repository-migration-planning
description: "Plan repository or platform migrations with traceable scope, compatibility and rollback."
---

# Repository Migration Planning

## Purpose
Plan repository or platform migrations with traceable scope, compatibility and rollback.

## Evidence to collect
Inventory source/target systems, branches, history, issues, CI, secrets references, release artifacts, external consumers, large files, submodules and ownership.

## Domain procedure
Define mapping for branches/tags/PRs, preserve authorship/history where required, migrate CI secrets by reference not value, and sequence cutover around write freezes and downstream consumers.

## Verification
Run dry-run in a temporary destination, compare refs/counts, verify commit ancestry, build/test migrated code, validate release tags and rehearse rollback before switching canonical URLs.

## Deliverables
Deliver object mapping, cutover checklist, validation evidence, downtime/consistency assumptions and rollback plan. Never delete the source repository until migration acceptance is signed off.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
