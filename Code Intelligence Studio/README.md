# Code Intelligence Studio 0.8.0

Private engineering workspace for repository investigation, implementation planning, code review, debugging, testing, security, release readiness and configurable workflows. Includes 80 registered tools and 45 specialist skills, discoverable through MCP. The optional local STDIO MCP mode remains available.

## Cloud PWA

The cloud edition includes an authenticated Android-friendly PWA, remote API, bounded GitHub repository snapshot import, and optional HTTP MCP endpoint. It is designed for a private single-owner deployment.

The Azure for Students deployment template is in `../azure/main.bicep`. It targets Azure Container Apps Consumption with scale-to-zero and no paid add-ons, but it is **not a guarantee of zero Azure usage**. Keep the Azure for Students spending limit enabled and never upgrade to Pay-As-You-Go. Azure student credit can be consumed; the spending limit is the protection against out-of-pocket overrun. See [CLOUD-DEPLOYMENT.md](CLOUD-DEPLOYMENT.md).

The current template has no persistent volume. Repository snapshots and SQLite memory can be lost after scale-to-zero, restart or replacement. Do not store important data there until a persistent storage option with verified cost protection is available.

## MCP authentication and ChatGPT support

The remote `/mcp` endpoint currently uses a bearer token. ChatGPT OAuth is not yet implemented or tested, so this endpoint is not ready for ChatGPT OAuth registration.

OpenAI currently documents custom remote MCP connections as web-only and available to ChatGPT Business and Enterprise/Edu workspaces; personal Free accounts and the Android app cannot be assumed to support this connection path. The PWA remains usable separately in an Android browser. See OpenAI's [custom MCP connection requirements](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt).

## Tools and skills

The registry contains 80 engineering tools and 45 specialist skills. Tools are exposed through MCP `tools/list`; skill metadata and full instructions are available through MCP resources/prompts. This package does not itself provide a hosted LLM or claim a full automatic multi-agent runtime.

## Execution and security

Cloud file-write and test/quality tools execute with the service user's permissions; this is not a disposable sandbox. Only import trusted repositories and review tool arguments. The service is single-owner, not multi-user SaaS. SQLite memory is not encrypted by this package.
