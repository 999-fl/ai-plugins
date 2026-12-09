---
name: dependency-supply-chain-audit
description: "Assess dependency manifests and lockfiles for provenance, reproducibility, lifecycle scripts and supply-chain risk."
---
# Dependency supply-chain audit

1. Inventory dependency manifests and lockfiles; identify package managers and runtime/tooling dependencies.
2. Check lockfile presence and consistency, source registries, direct URL/VCS dependencies and unpinned versions.
3. Review lifecycle/install scripts, post-install hooks, optional native binaries and dependency confusion exposure.
4. Distinguish metadata observations from vulnerability results; do not claim a package is safe or vulnerable without current advisory evidence.
5. Prefer minimal, reviewed updates and preserve lockfile reproducibility.
6. Never install dependencies from untrusted repositories as part of static inspection.
