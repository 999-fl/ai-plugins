---
name: release-documentation
description: "Prepare release readiness, changelogs, migration notes, pull-request descriptions, and technical documentation."
---

# Release and Documentation

Use for release preparation, PRs, changelogs, version changes, migration guides, and handoffs.

- Inspect the actual diff, version files, CI configuration, tests, and documented compatibility promises.
- Summarise user-visible changes, fixes, breaking changes, migrations, deprecations, and known limitations.
- Verify that docs and examples match actual behavior; do not invent flags, endpoints, commands, or guarantees.
- Include upgrade steps, configuration changes, rollback considerations, data migration, and support matrix when relevant.
- Build a release checklist from evidence: tests, lint/type checks, security/dependency review, packaging, reproducibility, artifacts, and deployment approvals.
- Draft concise PR sections: context, implementation, test evidence, screenshots/logs if supplied, risk, and rollout.

Clearly label checks that were not run. Do not claim a release is ready if required evidence is missing. Do not publish, tag, deploy, or create releases without explicit authorisation.
