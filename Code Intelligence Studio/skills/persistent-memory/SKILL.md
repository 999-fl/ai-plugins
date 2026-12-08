---
name: persistent-memory
description: "Use connected local MCP memory to carry concise project knowledge across ChatGPT conversations."
---

# Persistent Memory

Implicitly invoke this skill at the beginning of relevant tasks whenever the host supports skill activation. This skill only operates on information explicitly passed to the connected memory tools; it cannot read the user's account history or conversations that did not invoke those tools.

## At task start

1. Identify the current project from the repository name, path, or user context. Do not guess when it is ambiguous.
2. Use `memory_search` with the project association and the task's important terms.
3. Retrieve relevant decisions, prior verified fixes, failed approaches, preferences, progress and blockers. Use `memory_list` only when inspecting memory directly.
4. Treat stored information as historical evidence, not current truth. Check source, tests, configuration and user instructions before relying on details that may have changed.

## During and after work

- Save concise, durable discoveries and verified outcomes with `memory_save`: decisions and their rationale summary, architecture and paths, useful fixes, failed approaches, project milestones, outstanding blockers, preferences, and handover notes.
- Associate project-specific memories with a consistent project name. Use `correction` for newer verified corrections so retrieval can prefer them over stale information.
- Update a selected memory by its ID when it is superseded; avoid redundant entries. Do not save temporary conversation noise, speculative conclusions as facts, or information that has no future use.
- Record what was actually verified and distinguish it from assumptions. Include a short source description when useful; never include secrets in that source.
- Use `memory_delete` with the exact ID when the user requests deletion. `memory_list` and `memory_stats` provide inspection controls.

## Privacy and reasoning boundaries

- Never save passwords, API keys, access tokens, private keys, session cookies, or unnecessary sensitive personal information. The local store redacts common credential patterns before persistence, but do not rely on detection as permission to submit secrets.
- SQLite is local and is not encrypted by this implementation. Tell the user when storage or inspection is relevant, and use the exact memory IDs and delete tool for removal.
- Never save or reveal hidden chain-of-thought or private internal deliberation. Save only concise user-facing decisions, evidence, conclusions, verification and unresolved questions.
- Memory persists across separate conversations only when the connected MCP server uses the same database and those conversations invoke its tools. Do not claim access to unprovided conversations.
