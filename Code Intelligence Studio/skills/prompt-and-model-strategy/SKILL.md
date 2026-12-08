---
name: prompt-and-model-strategy
description: "Create reusable coding prompts and recommend task-appropriate model strategies using only models and controls actually available."
---

# Prompt and Model Strategy

Use when the user wants better coding results, model routing, agent roles, prompt templates, or model customisation advice.

## Task-to-model recommendation
Classify task needs: deep reasoning/architecture, code generation, large-context repository synthesis, fast edits, multilingual/code breadth, tool calling, or low-cost iteration. Recommend model traits and a workflow, not an imaginary model capability. If the user provides an available model list, rank candidates against explicit criteria: coding quality, reasoning reliability, context capacity, tool/function support, latency, availability, and cost/limits. Mark unknown metrics as unknown. If no list is available, recommend capability traits only.

## ChatGPT boundary
This skill cannot change the model selected in ChatGPT, subscription entitlements, reasoning effort, memory, custom instructions, connectors, or account settings. It cannot silently discover every free model or access external provider APIs without a connected tool and authorisation. Explain the relevant user-facing setting to change manually when asked, and note that labels/options vary by plan and client.

## Reasoning transparency
Do not request or reveal hidden chain-of-thought or private internal deliberation. Provide a concise decision summary instead: goal, key evidence, assumptions, alternatives considered, chosen approach, uncertainty, and verification plan.

## Prompt design
Write prompts with role, objective, context, constraints, inputs, required outputs, acceptance criteria, tool permissions, stop conditions, and verification. Keep reusable instructions separate from task-specific data. Include a concise mode and a deep mode when useful.

## Agent orchestration
Define each role's bounded responsibility and expected artifact. Use true parallel agents only if the host exposes them; otherwise perform sequential review passes. Require a critic/reviewer pass and evidence-based reconciliation. Do not multiply agents when a single strong pass is more efficient.
