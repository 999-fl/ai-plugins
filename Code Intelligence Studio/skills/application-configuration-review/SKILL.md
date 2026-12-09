---
name: application-configuration-review
description: "Make application configuration predictable, validated, secure and environment-aware."
---

# Application Configuration Review

## Purpose and scope
Make application configuration predictable, validated, secure and environment-aware.

## Evidence to gather
Inventory environment variables, config files, defaults, precedence, secret sources, feature flags, deployment manifests and runtime reload behavior. Identify settings that are silently ignored or differ across environments.

## Specialist procedure
Define types, allowed ranges, required/optional status, safe defaults and startup validation. Keep secrets out of diagnostics, avoid implicit production fallbacks, reject unknown critical values and document restart requirements for non-reloadable settings.

## Verification matrix
Test missing values, malformed types, invalid URLs, boundary values, conflicting sources, secret redaction, development/production parity and configuration migration. Verify the effective configuration without printing secret values.

## Required handoff
Deliver a setting-by-setting contract, failure behavior, migration notes and redacted validation output. Never log raw configuration objects containing credentials.

## Guardrails
- Distinguish observed facts from assumptions and unresolved questions.
- Prefer reversible, minimal changes and preserve user-owned work.
- Do not expose credentials, private data or internal reasoning in output or logs.
- Do not claim runtime, production, compliance or security verification unless the relevant check was actually performed.
