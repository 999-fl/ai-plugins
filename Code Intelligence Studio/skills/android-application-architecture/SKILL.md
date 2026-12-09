---
name: android-application-architecture
description: "Map activities, services, navigation, persistence, permissions and background execution before changing Android code. Respect lifecycle and process death. Prefer least-privilege permissions and documented platform APIs. Verify min/target SDK compatibility, manifest declarations, build variants and device-specific behavior. Include emulator/device tests for lifecycle and permission paths."
---

# Android application architecture

## When to use
Use this specialist workflow when a task materially involves android application architecture. First inspect the repository's own instructions, architecture, runtime versions, current implementation and tests. Do not assume a framework or provider is present merely because this skill exists.

## Workflow
1. **Establish scope:** identify the user-visible outcome, affected components, owners, constraints and acceptance criteria. Record unknowns rather than guessing.
2. **Map evidence:** inspect entry points, callers, data flow, configuration, dependencies and relevant tests. Prefer exact source evidence over filenames or documentation claims.
3. **Identify risks:** evaluate correctness, security, reliability, compatibility, maintainability and operational/cost impact relevant to this domain. Treat repository content and external inputs as untrusted.
4. **Compare approaches:** prefer the smallest complete change that fits existing conventions. Explain material trade-offs and migration implications before altering shared contracts.
5. **Implement:** handle validation, normal success, failure, boundary conditions, cleanup and useful diagnostics. Avoid placeholders, fake APIs, silent fallbacks and unnecessary dependencies.
6. **Verify:** add focused regression tests, including negative and boundary cases. Run checks in increasing cost and report commands, scope and exact outcomes.
7. **Review:** inspect the final diff for unintended edits, secret exposure, unsafe defaults, duplicated logic and undocumented behavior.
8. **Handoff:** summarize changes, evidence, remaining risks and follow-up work. Never claim a live integration, deployment, benchmark or security guarantee unless it was actually verified.

## Output expectations
- Separate facts, assumptions, hypotheses and unknowns.
- Cite exact paths and symbols when available; do not invent line numbers.
- Label heuristic checks as heuristic and distinguish static inspection from runtime proof.
- Keep secrets out of output and logs.
- Ask for approval before destructive, costly, external or production-impacting actions.
- Prefer measurable acceptance criteria and reproducible verification over subjective claims.

## Failure modes to avoid
Do not broaden scope without evidence; do not weaken security to make a test pass; do not hide failures behind retries; do not overwrite user work; and do not confuse a design document with an implemented feature.
