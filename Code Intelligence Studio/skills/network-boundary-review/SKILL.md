---
name: network-boundary-review
description: "Review trust boundaries, routing, egress and protocol exposure between components."
---

# Network Boundary Review

## Purpose
Review trust boundaries, routing, egress and protocol exposure between components.

## Evidence to collect
Map public/private interfaces, DNS, ingress controllers, reverse proxies, service meshes, NAT, firewall rules, metadata endpoints, outbound destinations and identity propagation.

## Domain procedure
Check SSRF, DNS rebinding, open redirects, proxy header trust, internal service exposure, egress allowlists, TLS verification, request smuggling and cross-zone credentials. Enforce destination validation after resolution where relevant.

## Verification
Test private-address and metadata-service targets, redirect chains, unusual ports, IPv6 forms, forged forwarding headers, DNS changes and unauthorized east-west access.

## Deliverables
Deliver a boundary diagram, allowed-flow matrix, exploit scenarios, network policy recommendations and tests. Never trust `X-Forwarded-*` from arbitrary clients.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
