---
name: secrets-configuration-audit
description: "Review environment templates and configuration handling without exposing secret values."
---
# Secrets and configuration audit

1. Locate environment templates and deployment/configuration files.
2. Use inspect_env_templates to enumerate variable names only; never print secret values.
3. Check whether real .env files, keys, certificates or credential files are excluded from version control and build contexts.
4. Inspect secret injection, rotation, least privilege, logging and client-side exposure.
5. Treat pattern-based redaction as best-effort; do not copy secrets into reports, prompts or test fixtures.
6. Recommend secret-manager references and safe placeholders, not real credentials.
