---
name: container-security-audit
description: "Assess Dockerfiles and Compose configuration for privilege, image, secret, network, health and persistence risks."
---
# Container security audit

1. Inspect Dockerfiles, Compose files, ignore files, dependency manifests and deployment configuration.
2. Check base-image provenance and pinning, non-root execution, writable paths, exposed ports and health checks.
3. Look for secrets copied into image layers, broad build contexts, privileged mode, host mounts and excessive capabilities.
4. Check service dependencies, persistent data, restart behavior and network exposure.
5. Treat command summaries as evidence of configuration only; do not execute images or containers without explicit authorization.
6. Separate confirmed misconfiguration from context-dependent recommendations.
