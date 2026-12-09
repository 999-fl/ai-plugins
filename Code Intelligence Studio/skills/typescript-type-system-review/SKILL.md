---
name: typescript-type-system-review
description: "Use TypeScript's type system to prevent invalid states while keeping inference and APIs maintainable."
---

# Typescript Type System Review

## Purpose
Use TypeScript's type system to prevent invalid states while keeping inference and APIs maintainable.

## Evidence to collect
Inspect tsconfig strictness, public types, generics, discriminated unions, nullability, runtime validation, declaration output and external consumers.

## Domain procedure
Check `any` leakage, unsafe assertions, variance, overly broad index signatures, optional-property semantics, exhaustive handling and mismatch between compile-time types and untrusted runtime data.

## Verification
Run strict type checks, compile consumer examples, test narrowing/exhaustiveness, validate external JSON at runtime and inspect emitted declaration compatibility.

## Deliverables
Deliver type-safety findings, minimal type redesign, compiler/test evidence and migration notes. Types do not validate network or disk input at runtime.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
