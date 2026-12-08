---
name: workflow-customisation
description: "Configure and tune the coding toolkit behavior for a project, team, or task using explicit user preferences."
---

# Workflow Customisation

Use when the user asks to customise coding behavior, output style, autonomy, review strictness, test policy, or model strategy.

1. Look for `.code-intelligence/profile.yaml` when file access is available. If absent, ask for preferences only when needed; otherwise use balanced defaults.
2. Apply profile fields as user preferences, subject to higher-priority instructions, tool permissions, safety, and actual capability.
3. Resolve conflicts transparently: safety and explicit task constraints take precedence over profile defaults; repository conventions take precedence over generic style preferences unless the user requests migration.
4. Support per-task overrides without silently rewriting the saved profile.
5. When suggesting ChatGPT customisation, distinguish project profile preferences from ChatGPT account settings. Provide manual guidance for model picker, custom instructions, personalization, memory, or available reasoning controls, but do not claim to change them.
6. Offer presets only as starting points: cautious (plan and ask before edits), balanced (minimal autonomous patch with verification), proactive (broader implementation with explicit risk checkpoints).
7. State which preferences were applied and any unsupported fields.

The included `config/profile-template.yaml` is a user-editable template. The plugin cannot persist changes to the user account account or guarantee that a project profile is automatically loaded unless the host exposes that file in context.
