---
name: dependency-upgrade-planning
description: "Plan dependency upgrades with compatibility, security and rollback evidence."
---

# Dependency Upgrade Planning

## Purpose
Plan dependency upgrades with compatibility, security and rollback evidence.

## Evidence to collect
Inventory direct/transitive dependencies, runtime/compiler constraints, lockfiles, advisories, changelogs, licenses, release cadence and supported upgrade paths.

## Domain procedure
Group related upgrades carefully; identify major API breaks, peer constraints, native ABI changes, deprecated configuration, security fixes and transitive resolution drift. Prefer supported releases and minimal dependency churn.

## Verification
Run resolver in clean environment, lockfile consistency, unit/integration tests, build/package checks, startup smoke tests and targeted compatibility tests. Compare SBOM/advisories before and after.

## Deliverables
Deliver upgrade order, breaking-change notes, exact version constraints, validation results and rollback path. Do not claim a vulnerability fixed until the resolved version is verified.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
