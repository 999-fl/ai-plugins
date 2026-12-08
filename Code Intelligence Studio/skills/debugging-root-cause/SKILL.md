---
name: debugging-root-cause
description: "Diagnose software failures systematically from logs, stack traces, reproduction steps, and code evidence."
---

# Debugging and Root Cause

Use for crashes, failing tests, unexpected behavior, performance regressions, and environment problems.

1. Capture the exact symptom, expected result, actual result, environment/version, recent changes, and reproduction steps.
2. Separate the first causal error from downstream noise. Read the full relevant stack trace and surrounding logs.
3. Trace the failing value/state through producers, transformations, boundaries, and consumers.
4. Generate ranked hypotheses with evidence that supports and contradicts each.
5. Design the smallest discriminating experiment. Change one variable at a time; preserve a failing reproduction.
6. Fix the root cause, not merely the visible symptom. Avoid broad exception swallowing, arbitrary sleeps, or disabling checks.
7. Add a regression test that fails before the fix and passes after it.
8. Verify adjacent behavior and report environment-specific limitations.

Never fabricate command output or claim a reproduction occurred if it did not. Do not request or print secrets. If logs may contain credentials or personal data, redact before analysis.

Output: symptom, confirmed cause or ranked hypotheses, evidence, minimal fix, regression test, verification, and remaining uncertainty.
