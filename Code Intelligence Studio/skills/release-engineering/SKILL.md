---
name: release-engineering
description: "Prepare repeatable, verifiable releases with provenance and rollback awareness."
---

# Release Engineering

Use when preparing tags, packages, container images, installers, app releases or production deployments.

## Workflow
1. Inspect versioning policy, changelog, CI, build scripts, artifact locations and release permissions.
2. Verify tests, static checks, dependency metadata, licenses, secrets, migration notes and compatibility.
3. Build from a known commit and pin immutable source/image identifiers.
4. Record artifact names, hashes, provenance, signatures and workflow run IDs when available.
5. Check installer behavior, upgrade path, configuration migration and rollback.
6. Distinguish a successful build from publication, deployment and live health verification.
7. Obtain explicit approval before tagging, publishing, deploying or changing release state.

## Output
Provide exact commit, artifacts, hashes, CI evidence, release notes, deployment state, rollback plan and post-release checks. Never claim an artifact exists or a release is deployed without a verified result.
