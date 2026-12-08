---
name: implementation-and-refactoring
description: "Implement complete, repository-aware code changes with explicit contracts, minimal diffs, regression coverage, and evidence-based verification."
---

# Implementation and Refactoring

1. Inspect project instructions, working-tree status, target files, callers, interfaces, tests, and relevant configuration.
2. Convert the request into observable acceptance criteria. Identify compatibility and migration constraints.
3. Trace the affected execution path and data flow. Do not modify a shared contract without checking its consumers.
4. Plan the smallest coherent patch. Prefer local changes and existing dependencies/conventions.
5. Implement complete behavior: validation, success path, error path, boundary cases, cleanup, and observability where relevant. Avoid TODO placeholders, fake APIs, swallowed errors, broad exception catches, and silent fallback behavior.
6. Add regression tests for the defect or feature. Include negative, boundary, and failure-path tests appropriate to the risk.
7. Run checks in increasing cost: focused test, related test suite, lint/type/build, then integration or end-to-end checks where available.
8. Inspect the final diff for unintended edits, compatibility breaks, secret exposure, unsafe defaults, and missing documentation.
9. Report exact files, behavior, commands and outcomes. Mark checks as passed, failed, skipped, blocked, or not run.

Do not overwrite user work or discard uncommitted changes. Ask before destructive operations, broad migrations, production changes, or risky dependency upgrades. If execution is unavailable, provide complete code and precise verification commands, clearly marked as unrun.
