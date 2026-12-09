---
name: dependency-risk-audit
description: "Review dependency hygiene, provenance, license and upgrade risk."
---

# Dependency Risk Audit

Use when reviewing package manifests, lockfiles, containers, build plugins or supply-chain exposure.

## Workflow
1. Inventory manifests, lockfiles, optional extras, vendored code, base images and CI-installed tools.
2. Distinguish declared, resolved, transitive, optional, development and runtime dependencies.
3. Check version ranges, lockfile freshness, duplicate packages, unpinned actions/images, integrity hashes and package sources.
4. Inspect maintenance/provenance only where repository or authoritative registry evidence exists.
5. Check licenses and policy constraints. Do not infer a license from package name.
6. For CVEs, use current authoritative advisory data and match the affected version/range. Never claim a vulnerability from an old scanner snippet alone.
7. Recommend the smallest safe upgrade and the regression tests needed.

## Output
Report package, version, role, evidence, risk, exploitability context, recommended action and verification. Do not install, upgrade or remove dependencies without authorization.
