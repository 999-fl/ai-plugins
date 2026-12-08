---
name: quality-gates
description: "Choose proportionate, evidence-based verification gates and report exact outcomes without overstating coverage."
---

# Quality Gates

Choose checks from changed surface and risk: syntax/format, unit tests, static analysis, type checks, integration/contract tests, security checks, build/package, migration validation and release review. Start narrow and expand when shared interfaces or high-risk behavior change.

For each check record whether it was run, command/tool, scope, result and relevant output. Separate pass, fail, skipped, blocked and not run. Review flaky/skipped tests and coverage gaps. Do not equate coverage percentage with correctness or heuristic scans with authoritative certification.

Build and test commands may execute project-controlled code with the invoking user's permissions. Use trusted repositories and ask before destructive, external, costly or production-impacting operations.
