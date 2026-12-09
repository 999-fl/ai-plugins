---
name: accessibility-engineering
description: "Make interfaces perceivable, operable, understandable and robust for assistive technology."
---

# Accessibility Engineering

## Purpose and scope
Make interfaces perceivable, operable, understandable and robust for assistive technology.

## Evidence to gather
Inspect semantic structure, heading order, landmarks, accessible names, focus order, keyboard interactions, form labels, status announcements, contrast, zoom/reflow and reduced-motion behavior.

## Specialist procedure
Audit one complete user journey using keyboard only, then inspect the accessibility tree. Verify that controls expose role/name/state, errors are associated with fields, dynamic updates are announced without stealing focus, and non-text content has useful alternatives.

## Verification matrix
Test keyboard traversal, visible focus, 200–400% zoom, high contrast, screen-reader names, validation errors, modal focus containment/return, and touch target sizing. Use automated scanners only as a supplement to manual checks.

## Required handoff
Report barriers by user impact, affected journey, WCAG criterion, reproducible steps, proposed fix and retest evidence. Never claim conformance from a scanner score alone.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
