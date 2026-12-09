---
name: open-source-license-review
description: "Identify license obligations and provenance risks across source, dependencies, assets and generated artifacts."
---

# Open Source License Review

## Purpose
Identify license obligations and provenance risks across source, dependencies, assets and generated artifacts.

## Evidence to collect
Inventory package lockfiles, vendored code, copied snippets, fonts/icons, datasets, models, generated files, transitive dependencies and existing notices.

## Domain procedure
Match exact versions and source origins to license texts. Check copyleft scope, attribution, notice retention, source-offer obligations, patent clauses, trademark restrictions and license compatibility. Flag unknown provenance separately from known incompatibility.

## Verification
Rebuild an SBOM/license report from the release artifact, verify notices are packaged, scan for unlicensed vendored content and compare dependency changes against the prior release.

## Deliverables
Deliver component/version/license/provenance matrix, obligation summary, unresolved items and release blockers. Do not give legal certainty where license interpretation requires counsel.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
