---
name: change-impact-analysis
description: "Estimate blast radius before editing shared interfaces or core behavior."
---

# Change Impact Analysis

Use before changing shared modules, exported symbols, schemas, storage, configuration or core workflows.

## Workflow
1. Identify changed symbols, files, exports, API schemas, config keys, database models, events and generated artifacts.
2. Find direct callers, implementers, tests, docs, workflows, deployment consumers and external integrations.
3. Trace transitive dependencies and runtime dispatch paths. Inspect dynamic imports, reflection and plugin registries where relevant.
4. Classify each dependency as confirmed, likely or unknown; separate dead references from active behavior.
5. Check backward compatibility, migrations, feature flags, rollout order, cache invalidation and rollback.
6. Identify tests that prove the impact boundary and tests that must be added.

## Output
Return a dependency map, high-risk consumers, affected tests, migration steps and residual unknowns. Name-based search is only a candidate list; inspect actual references and execution paths before calling a dependency confirmed.
