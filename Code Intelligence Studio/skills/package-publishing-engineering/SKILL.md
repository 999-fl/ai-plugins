---
name: package-publishing-engineering
description: "Publish packages with reproducible builds, trusted provenance, correct metadata and safe release channels."
---

# Package Publishing Engineering

## Purpose
Publish packages with reproducible builds, trusted provenance, correct metadata and safe release channels.

## Evidence to collect
Inspect package manifests, versioning, build scripts, included files, dependency declarations, signing, registry permissions, release tags and artifact retention.

## Domain procedure
Check accidental secrets/test files, package-data inclusion, name squatting risk, immutable versions, provenance attestations, trusted publishing/OIDC and rollback/deprecation process.

## Verification
Build from a clean checkout, inspect archive contents, install into a clean environment, verify import/CLI entry points, compare source SHA and ensure publication only follows required CI.

## Deliverables
Deliver artifact inventory, package hash, provenance/source commit, registry permission model and install smoke-test results. Never publish from an unreviewed or untested working tree.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
