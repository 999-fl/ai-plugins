---
name: architecture-design
description: "Design or evaluate software architecture, interfaces, migrations, and implementation plans with explicit trade-offs."
---

# Architecture and Design

Use for new features, system design, API/schema changes, major refactors, migrations, or design reviews.

- Start from observed constraints: current architecture, supported versions, deployment, data ownership, latency, scale, reliability, security, and compatibility.
- Define requirements and non-goals. Separate must-haves from preferences.
- Identify components, responsibilities, interfaces, data flow, state ownership, and failure boundaries.
- Compare at least two viable options when the decision is material. Evaluate complexity, operational burden, extensibility, performance, security, reversibility, and migration cost.
- Prefer the smallest design that satisfies the requirements; avoid speculative abstraction and unnecessary dependencies.
- Specify contracts: inputs, outputs, errors, invariants, validation, idempotency, versioning, and observability.
- Plan rollout, migration, backward compatibility, rollback, and data handling.
- Include failure modes, abuse cases, and test strategy.

Deliver a recommendation with rationale, rejected alternatives, assumptions, risks, staged implementation plan, and acceptance criteria. Do not present an inferred constraint as a fact.
