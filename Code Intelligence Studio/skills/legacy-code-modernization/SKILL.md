---
name: legacy-code-modernization
description: "Modernize legacy systems incrementally while preserving behavior and reducing migration risk."
---

# Legacy Code Modernization

## Purpose
Modernize legacy systems incrementally while preserving behavior and reducing migration risk.

## Evidence to collect
Map critical workflows, external contracts, data ownership, deployment topology, unsupported dependencies, hidden side effects and test coverage. Capture baseline behavior before refactoring.

## Domain procedure
Choose strangler, branch-by-abstraction, adapter, modularization or data migration only where it reduces blast radius. Define compatibility seams, dual-read/write rules, cutover criteria and decommission conditions.

## Verification
Add characterization tests, shadow comparisons, migration rehearsals, rollback drills and data reconciliation. Track performance and error rates before and after each slice.

## Deliverables
Deliver a dependency/behavior map, staged migration plan, measurable exit criteria and rollback path. Avoid big-bang rewrites justified only by code age or aesthetic preference.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
