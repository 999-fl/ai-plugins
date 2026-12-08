---
name: architecture-mapping
description: "Map architecture and data flow before making structural changes."
---

# Architecture Mapping

1. Read repository guidance, manifests, entry points and CI before proposing a design.
2. Map runtime boundaries: processes, modules, services, queues, persistence, external APIs and trust zones.
3. Trace important requests/data from entry point to storage or external sink.
4. Identify ownership, dependency direction, contracts, lifecycle and failure propagation.
5. Compare at least two viable designs when trade-offs materially differ; state cost, migration and rollback implications.
6. Prefer incremental changes that preserve public contracts. Validate the map against code references; label inferred edges.
7. Output a concise component map, key flows, constraints, risks and a staged implementation plan. Never invent components.
