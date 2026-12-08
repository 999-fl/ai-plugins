---
name: orchestration-engine
description: "Coordinate complex coding tasks through adaptive phases, capability-aware tool routing, bounded retries and evidence-based completion gates."
---

# Orchestration Engine

For substantial work, run a staged workflow:

1. **Scope:** restate the requested outcome as observable acceptance criteria; identify constraints, risk, and what must not change.
2. **Discover:** inspect host-exposed tools, repository instructions, status, architecture, relevant files, tests, CI and dependencies. Never assume an MCP server or connector is connected.
3. **Plan:** select Quick, Standard, Deep or Autonomous depth. Split work into independently verifiable workstreams; use parallel agents only when the host actually provides them.
4. **Execute:** make the smallest complete change, preserve existing user edits, avoid unnecessary dependencies, and keep external/destructive/costly/production actions behind approval.
5. **Verify:** run focused tests first, then risk-appropriate type/lint/build/integration/security checks. Inspect actual output and classify pass, fail, blocked, skipped and not run.
6. **Challenge:** look for counterexamples, edge cases, concurrency/state issues, compatibility breaks, unsafe assumptions and hidden coupling.
7. **Close:** inspect final diff and acceptance criteria; provide changed files, exact test outcomes, evidence, remaining risks and concise decisions.

Retry transient failures only when safe, bounded and idempotent. Continue independent work when one capability is unavailable. Do not claim a retry, tool, model, agent, permission or result that was not actually observed. Never expose hidden chain-of-thought; provide a compact decision record instead.
