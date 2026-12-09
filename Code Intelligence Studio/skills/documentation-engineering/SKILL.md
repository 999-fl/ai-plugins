---
name: documentation-engineering
description: "Keep technical documentation accurate, navigable and tied to implementation behavior."
---

# Documentation Engineering

Use when code, APIs, setup, configuration, security behavior or release procedures change.

## Workflow
1. Find the canonical docs and existing terminology before creating a new page.
2. Trace the behavior in source, tests and CI. Treat docs as claims that need evidence.
3. Update the narrowest relevant pages: overview, setup, API reference, configuration, operations, security, migration and troubleshooting as appropriate.
4. Verify every command, path, environment variable, default, artifact name and link against the current repository.
5. Include prerequisites, permissions, expected output, failure handling and cleanup for procedures.
6. Keep examples runnable and avoid embedding real secrets or stale tokens.
7. Remove contradictory legacy instructions and link to one canonical guide.

## Output
Summarize changed docs, the code behavior they describe, validation performed and any unresolved mismatch. Mark planned or unverified behavior clearly; never present a specification as an implemented feature.
