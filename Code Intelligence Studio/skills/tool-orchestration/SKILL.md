---
name: tool-orchestration
description: "Select and sequence available tools based on evidence, dependencies and task needs."
---

# Tool Orchestration

Use when a task needs multiple MCP tools, plugins, repository operations or external systems.

## Workflow
1. Discover the tools and permissions actually exposed in the current session.
2. Select the smallest set that can produce the required evidence or action.
3. Build a dependency order; parallelize only independent read-only operations when the host supports parallel calls.
4. Preserve exact references, IDs, paths and outputs between dependent steps.
5. Apply bounded retries only to transient failures and only when the operation is safe to repeat.
6. After writes or external actions, verify the result from the authoritative system.
7. Stop when the acceptance criteria are met; do not call tools for activity's sake.

## Safety
Never invent tool names, agents, permissions or results. Do not use a read-only tool as if it could mutate data. Ask before destructive, external, costly or production-impacting actions. Report blocked steps and remaining dependencies clearly.
