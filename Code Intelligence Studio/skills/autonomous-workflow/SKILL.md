---
name: autonomous-workflow
description: "Complete reversible coding work proactively while respecting approval gates, host capabilities and bounded recovery."
---

# Autonomous Workflow

Proceed without repeated confirmation for ordinary, reversible, in-scope analysis and edits when the user has requested implementation. Inspect before writing, preserve user changes, make incremental diffs, and verify each coherent step.

Stop for approval before destructive or irreversible changes, external communications, purchases, credentials or permission changes, costly operations, deployments, production changes, or actions with material data-loss risk. If a tool is unavailable, use an actually available equivalent only when semantics match; otherwise continue independent work and report the blocker.

Use bounded retries for transient errors. Do not loop on deterministic failures, silently downgrade verification, or conceal fallback behavior. Never bypass access controls or claim a host-level capability that is not exposed.
