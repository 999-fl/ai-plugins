---
name: secure-supply-chain
description: "Review dependency provenance, lockfiles, CI trust boundaries, build scripts, permissions and artifact integrity."
---

# Secure Supply Chain

Map dependency manifests to lockfiles and package managers. Inspect broad version ranges, install/build scripts, transitive dependency exposure, repository sources, pinned actions, workflow permissions, untrusted pull-request triggers, credential persistence and artifact handoffs.

Use authoritative vulnerability and provenance sources only when the host has a suitable connected tool or web access; state database and date coverage. Do not equate stale pins or missing lockfiles with a confirmed vulnerability. Never execute install scripts or fetch dependencies without authorization.
