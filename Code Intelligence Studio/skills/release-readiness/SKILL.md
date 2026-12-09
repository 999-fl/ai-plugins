---
name: release-readiness
description: "Evaluate release hygiene, changelog, licensing, CI gates, dependency locks, versioning and rollback readiness."
---
# Release readiness

1. Inspect changelog, license/notice files, version declarations, lockfiles and release workflows.
2. Confirm CI gates actually run and are required before publication; inspect provider run evidence if available.
3. Check artifact provenance, reproducible build inputs, signing, checksums and publication permissions.
4. Verify migration/rollback notes, data persistence and compatibility constraints.
5. Do not infer legal compliance from a license-file preview or release readiness from static metadata alone.
6. Produce a go/no-go report with evidence, blockers and explicitly unverified items.
