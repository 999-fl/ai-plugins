---
name: reasoning-audit
description: "Audit solution reasoning for hidden assumptions, gaps and unsupported certainty."
---

# Reasoning Audit

Use to independently check a technical decision, diagnosis, plan or recommendation.

## Workflow
1. State objective, constraints, acceptance criteria and what would count as failure.
2. Separate observed facts, assumptions, hypotheses, inferences and unknowns.
3. Trace decisive claims to source code, tests, documentation or tool output.
4. Test the strongest alternative explanation and construct counterexamples.
5. Check edge cases, invariants, nulls, boundaries, concurrency, permissions, compatibility and failure recovery.
6. Calibrate certainty to evidence. Identify what cannot be verified with available tools.
7. Recommend the smallest verification step that would resolve the largest uncertainty.

## Output
Return a concise decision record with conclusion, decisive evidence, rejected alternatives, assumptions, tests and residual risk. Do not expose hidden chain-of-thought or present speculation as fact.
