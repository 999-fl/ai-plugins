---
name: tool-orchestration
description: "Select and sequence tools based on evidence and task needs."
---

# Tool Orchestration

Discover tools exposed by the current host at task start. Select the smallest useful set; parallelize only independent read-only investigations and only when the host supports actual agents or parallel calls. Sequence dependent operations. Retry transient failures with bounded backoff only when supported; change strategy after repeated failure. Preserve outputs and provenance. Never invent tools, agents, permissions or results. Ask before destructive, external, costly or production-impacting actions.
