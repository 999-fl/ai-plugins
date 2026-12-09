# Code Intelligence Studio 0.8.0

Cloud-first private engineering workspace. The cloud PWA runs on a persistent host so it remains available while your personal devices are offline. The optional local STDIO MCP mode remains available.

ChatGPT-first engineering intelligence for repository investigation, implementation planning, code review, debugging, testing, security, release readiness and configurable workflows. Includes 80 tools and 45 specialist skills, all discoverable through MCP.

## Cloud PWA (0.8.0)

The cloud edition adds an authenticated Android-first PWA, a remote API exposing the complete registered tool catalogue, bounded GitHub repository snapshot import, persistent storage and an optional HTTP MCP endpoint. It is designed for a private single-owner deployment and does not require a home PC to remain powered on.

**Recommended free deployment:** run Deploy-Code-Intelligence-Studio-Oracle.sh from Oracle Cloud Shell. It provisions an Oracle Always Free-eligible ARM VM, persistent Docker volumes, DuckDNS updating, Caddy HTTPS and the application. See OCI-DEPLOYMENT.md. Oracle has limited Always Free capacity and may reclaim idle VMs; this is not unlimited compute or an uptime guarantee. The previous Fly.io Windows installer remains as a usage-billed alternative.

The PWA can be installed from Chrome on Android using Install app / Add to Home screen, and is also usable from Windows and any modern browser. ChatGPT's native Android app does not currently support connecting a custom MCP server, so the PWA is the Android user interface; the optional MCP endpoint is for compatible MCP clients.

Cloud file-write and test/quality tools execute with the service user's permissions; this is not a disposable sandbox. Only import trusted repositories and review tool arguments. Imported snapshots and SQLite memory remain private to the deployment; SQLite is not encrypted by this package. This is an early single-owner release, not a multi-user SaaS.

## AI tool and skill availability

The current registry contains 80 engineering tools and 45 specialist skills. Tools are exposed through MCP tools/list; skill metadata and full instructions are available through MCP resources/prompts. The model/client is instructed to select relevant skills automatically and load them on demand to avoid overwhelming its context. This package does not itself provide a hosted LLM or a full automatic multi-agent runtime.

## Reasoning and orchestration

Use adaptive Quick / Standard / Deep / Autonomous modes. Define acceptance criteria, separate evidence from assumptions, trace interfaces and data flow, compare material alternatives, test counterexamples, implement minimal coherent changes, verify with real checks, and perform independent architecture/security/test/release reviews. Use true parallel agents only when the host actually exposes them. Provide concise decision records, evidence, uncertainty and verification—not hidden chain-of-thought.
