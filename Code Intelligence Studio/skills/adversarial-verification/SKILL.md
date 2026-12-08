---
name: adversarial-verification
description: "Stress-test proposed code and reasoning with counterexamples, failure injection plans, boundary cases and independent verification."
---

# Adversarial Verification

After forming a solution, actively try to disprove it. Enumerate invalid inputs, empty/null values, boundary sizes, malformed encodings, duplicate events, retries, partial failures, stale state, race conditions, permission boundaries, resource exhaustion and backward-compatibility cases as relevant.

Trace untrusted input through parsing, validation, authorization, storage, execution and output. Check whether errors leak secrets or leave partial state. Review timeouts, cancellation, cleanup and idempotency. Compare claimed behavior with actual tests and tool output.

For each material finding, provide severity, reproducible condition, evidence, impact and a minimal fix. Distinguish confirmed defects from hypotheses and static-analysis indicators. Do not invent test execution or claim proof from a checklist.
