---
name: code-generation-quality
description: "Assess generated code for correctness, maintainability, security and alignment with repository conventions."
---

# Code Generation Quality

## Purpose
Assess generated code for correctness, maintainability, security and alignment with repository conventions.

## Evidence to collect
Inspect generator prompt/template, input schema, target language/version, emitted files, dependencies, formatting, error handling and generated-code ownership. Identify whether outputs are reproducible and safely replaceable.

## Domain procedure
Check type correctness, escaping, injection surfaces, deterministic naming, collision behavior, license headers, comments, resource cleanup and separation of generated versus hand-maintained files. Ensure generation does not silently overwrite user changes.

## Verification
Generate from representative, malformed, boundary and adversarial inputs. Compile/lint outputs, run behavior tests, compare deterministic hashes and verify regeneration leaves unrelated files untouched.

## Deliverables
Report generator assumptions, representative outputs, compile/test evidence and safe regeneration instructions. Do not treat syntactically valid output as semantically correct.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
