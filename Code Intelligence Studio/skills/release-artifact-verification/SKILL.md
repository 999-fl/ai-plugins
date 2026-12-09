---
name: release-artifact-verification
description: "Prove a release artifact corresponds to reviewed source and passed required checks."
---

# Release Artifact Verification

## Purpose
Prove a release artifact corresponds to reviewed source and passed required checks.

## Evidence to collect
Collect source commit, tag, workflow run, builder identity, dependency lock, build inputs, artifact name/hash, signing/provenance and publication destination.

## Domain procedure
Verify immutable commit/tag mapping, clean build inputs, expected package contents, version metadata, signatures/attestations and absence of secrets/debug artifacts. Reject floating tags as provenance proof.

## Verification
Recompute hashes after download, install in clean environment, compare embedded version/source metadata and verify workflow checks on the exact source SHA. Test missing/altered artifact failure.

## Deliverables
Deliver source-to-artifact trace, SHA-256, workflow evidence, package inspection and release blockers. A green workflow on a different commit is not evidence for this artifact.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
