---
name: ios-application-architecture
description: "Design iOS applications around lifecycle, concurrency, persistence, navigation and platform security."
---

# Ios Application Architecture

## Purpose
Design iOS applications around lifecycle, concurrency, persistence, navigation and platform security.

## Evidence to collect
Inspect app targets, Swift modules, deployment target, scene lifecycle, SwiftUI/UIKit boundaries, actors, async tasks, persistence, entitlements, Keychain and background modes.

## Domain procedure
Keep UI state main-actor isolated, cancel tasks when views disappear, define actor ownership for shared state and use background tasks only within OS limits. Check deep links, universal links, data protection classes and least-privilege entitlements.

## Verification
Test scene reconnect, background suspension, process termination, offline launch, Keychain access after lock, permission revocation, universal links and supported OS versions. Verify archive signing and release entitlements.

## Deliverables
Deliver module map, lifecycle/data ownership decisions, entitlement review and tests. Do not assume a background task runs continuously.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
