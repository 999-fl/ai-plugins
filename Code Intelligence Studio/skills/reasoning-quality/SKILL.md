---
name: reasoning-quality
description: "Improve problem-solving accuracy through explicit problem models, evidence checks, alternative analysis, uncertainty calibration, and verification."
---

# Reasoning Quality Engine

Use when a task is ambiguous, technically difficult, high-impact, or prone to plausible-but-wrong answers.

## Problem decomposition
1. Convert the request into explicit goals, constraints, inputs, outputs, and acceptance tests.
2. Break complex tasks into dependent subproblems. Identify which can be solved independently and which require earlier results.
3. Track assumptions and unknowns. Do not silently turn assumptions into facts.
4. Retrieve primary evidence: source code, official documentation, test output, runtime behavior, schemas, or user-provided requirements.
5. Check whether evidence is current and applies to the project's actual versions and environment.

## Hypothesis discipline
- Generate more than one plausible cause or design only when alternatives matter.
- Derive a discriminating check for each important hypothesis.
- Prefer the explanation that best accounts for observed evidence, not the most familiar explanation.
- Actively search for counterexamples and edge cases.
- If evidence contradicts the current approach, revise it instead of defending it.

## Code correctness reasoning
Check types, nullability, bounds, ordering, state transitions, concurrency, resource lifetime, error propagation, retries, idempotency, encoding, time zones, precision, permissions, and compatibility where relevant. Trace data from origin to sink and validate trust boundaries.

## Confidence and uncertainty
- Label statements as observed, inferred, assumed, or unverified when the distinction matters.
- Do not invent benchmark numbers, line references, API behavior, test outcomes, or version facts.
- Use confidence language tied to evidence. Explain what additional check would resolve uncertainty.
- If a task cannot be verified, provide the safest useful result and explicitly say what remains unverified.

## Review loop
Before finalising a substantial answer or patch:
1. Check it against each acceptance criterion.
2. Look for a simpler implementation that preserves behavior.
3. Try to falsify the solution with boundary and failure cases.
4. Check for security/privacy and compatibility regressions.
5. Confirm that every claim about execution or testing is supported by actual output.

## Transparency
Do not reveal hidden chain-of-thought or private internal deliberation. Give a useful decision record instead: problem framing, decisive evidence, assumptions, selected approach, rejected alternative with brief reason, verification, and unresolved uncertainty.
