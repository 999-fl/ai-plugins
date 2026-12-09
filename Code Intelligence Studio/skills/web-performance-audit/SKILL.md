---
name: web-performance-audit
description: "Audit web performance across loading, rendering, interaction and network behavior."
---

# Web Performance Audit

## Purpose
Audit web performance across loading, rendering, interaction and network behavior.

## Evidence to collect
Capture Core Web Vitals, route bundles, resource waterfall, cache headers, image/font sizes, long tasks, hydration, third-party scripts and representative device/network conditions.

## Domain procedure
Prioritize LCP, INP and CLS contributors. Check render-blocking resources, code splitting, layout shifts, excessive hydration, main-thread work, image dimensions/formats, font loading and cache invalidation.

## Verification
Measure baseline and post-change on equivalent cold/warm runs, throttled network/CPU and representative routes. Verify accessibility and functionality are unchanged.

## Deliverables
Deliver trace-backed bottlenecks, prioritized fixes, before/after metrics and regression budgets. Avoid optimization claims based only on bundle size or local desktop testing.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
