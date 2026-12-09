---
name: supply-chain-provenance
description: "Establish trustworthy origin and integrity for source, dependencies, build tools and release artifacts."
---

# Supply Chain Provenance

## Purpose
Establish trustworthy origin and integrity for source, dependencies, build tools and release artifacts.

## Evidence to collect
Inventory source remotes, commit signatures, action/container digests, package registries, lockfiles, SBOMs, build runners, signing keys and release provenance.

## Domain procedure
Check dependency confusion, typosquatting, mutable tags, unpinned actions, compromised maintainer paths, unsigned artifacts, untrusted build inputs and secret exposure to forked code.

## Verification
Verify checksums/signatures/attestations, regenerate SBOM, inspect transitive dependencies, confirm provenance binds artifact to source SHA and test that untrusted PRs cannot access publish credentials.

## Deliverables
Deliver provenance chain, trust gaps, pinning actions, SBOM and release policy. Treat a package name or HTTPS download alone as insufficient provenance.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
