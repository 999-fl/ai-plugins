---
name: javascript-module-architecture
description: "Improve JavaScript/TypeScript module boundaries, dependency direction and runtime loading behavior."
---

# Javascript Module Architecture

## Purpose
Improve JavaScript/TypeScript module boundaries, dependency direction and runtime loading behavior.

## Evidence to collect
Map entry points, import graph, package exports, build targets, module format, dynamic imports, circular dependencies and shared state.

## Domain procedure
Check ESM/CJS interoperability, side-effect imports, tree-shaking, public API stability, dependency inversion, singleton leakage and browser/server boundary mistakes. Split modules by cohesive responsibility, not arbitrary file size.

## Verification
Test import from supported runtimes, circular dependency detection, package exports, tree-shaken production build, SSR/browser bundles and type declarations. Confirm behavior after clean install.

## Deliverables
Deliver dependency graph, proposed boundary changes, compatibility impact and build/runtime evidence. Avoid architectural churn without measurable coupling or testability gains.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
