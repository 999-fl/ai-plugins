---
name: release-readiness
description: "Prepare evidence-based software releases with version consistency, reproducible builds, changelog, migration, security and rollback checks."
---

# Release Readiness

Inspect version metadata across manifests, lockfiles, changelog, CI, tests, packaging, generated assets, migrations, signing and deployment configuration. Identify uncommitted changes and ensure the release scope is intentional.

Verify build and tests from a clean/reproducible state where available. Review dependency locks, provenance, license notices, secret exposure, API compatibility and migration rollback. Confirm artifacts are the exact outputs of the current source and record hashes when useful.

Never publish, deploy, tag, sign, upload or alter production state without explicit authorization. A checklist is not a release certification; state what was actually built, tested and not tested.
