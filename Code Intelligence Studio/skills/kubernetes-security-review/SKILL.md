---
name: kubernetes-security-review
description: "Inspect pod security context, service accounts, RBAC, network policies, secrets, capabilities, host mounts and image provenance."
---

# Kubernetes Security Review

## Purpose
Inspect pod security context, service accounts, RBAC, network policies, secrets, capabilities, host mounts and image provenance.

## Evidence to collect
Review rendered manifests, Helm/Kustomize templates, namespaces, service accounts, roles/bindings, admission policies, ingress, network policies, volumes, image references and resource constraints.

## Domain procedure
Check non-root execution, read-only root filesystem, seccomp, dropped capabilities, privilege escalation, host namespaces, hostPath, wildcard RBAC, default service-account tokens and namespace isolation. Distinguish template defaults from rendered release values.

## Verification
Run manifest policy scans and test rendered output. Validate RBAC effective permissions, network reachability, secret mounts, image digest/signature and pod startup under restricted context. Do not apply changes to a live cluster without approval.

## Deliverables
Deliver resource-by-resource findings, rendered manifest evidence, least-privilege patch and cluster validation plan. Never claim runtime cluster enforcement from static templates alone.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
