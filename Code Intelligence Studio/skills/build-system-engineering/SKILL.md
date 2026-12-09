---
name: build-system-engineering
description: "Make builds reproducible, deterministic, diagnosable and safe across developer and CI environments."
---

# Build System Engineering

## Purpose and scope
Make builds reproducible, deterministic, diagnosable and safe across developer and CI environments.

## Evidence to gather
Inspect build graph, compiler/toolchain versions, dependency resolution, environment inputs, generated code, caches, artifact naming, signing and CI runner assumptions.

## Specialist procedure
Pin or constrain toolchains, separate build and runtime dependencies, make generated outputs deterministic, avoid network fetches during release builds where feasible, isolate secrets to signing stages and preserve provenance metadata.

## Verification matrix
Test clean build, cached build, offline/dependency outage behavior, cross-platform paths, reproducibility hashes, missing compiler, malformed inputs and artifact contents. Compare outputs from independent clean runners when feasible.

## Required handoff
Deliver the build graph, pinned tool versions, reproducibility evidence, cache boundaries, artifact manifest and recovery instructions. Do not hide build failures behind stale artifacts.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
