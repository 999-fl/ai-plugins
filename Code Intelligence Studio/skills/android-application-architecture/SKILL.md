---
name: android-application-architecture
description: "Design maintainable Android applications around lifecycle, state, navigation, storage, permissions and platform constraints."
---

# Android Application Architecture

## Purpose and scope
Design maintainable Android applications around lifecycle, state, navigation, storage, permissions and platform constraints.

## Evidence to gather
Inspect Gradle modules, manifest, target/min SDK, Activity/Service lifecycles, navigation graph, state holders, persistence, background work, permissions, network security config and Compose/View boundaries.

## Specialist procedure
Separate UI state from domain logic and persistence; use lifecycle-aware state collection, repositories for data sources, WorkManager for deferrable work, foreground services only for user-visible ongoing work, and explicit process-death recovery. Check exported components and intent filters.

## Verification matrix
Test rotation, process death, background/foreground transitions, offline startup, permission denial/revocation, deep links, app upgrades, backup/restore and minimum supported API. Verify StrictMode/logcat and release build behavior.

## Required handoff
Deliver a module/data-flow map, lifecycle risks, permission matrix, migration plan and tests. Avoid adding architecture layers without a real change-isolation or testability benefit.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
