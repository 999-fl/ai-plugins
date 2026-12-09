# Code Intelligence Studio — Cloud deployment

## Recommended: Oracle Cloud Always Free

Use the one-file Oracle Cloud deployment script from Oracle Cloud Shell. It provisions a VM.Standard.A1.Flex instance within the documented Always Free allowance (2 OCPUs and 12 GB RAM), a 100 GB boot volume, network access, Docker, persistent application storage, DuckDNS updates and Caddy-managed HTTPS.

Follow OCI-DEPLOYMENT.md for account setup and the exact launch command. This route avoids Fly.io's usage-billed hosting, but Oracle Always Free is quota-limited, requires card verification, can have regional capacity shortages and may reclaim idle instances. It is not unlimited compute or guaranteed uptime.

## Previous Fly.io alternative

Deploy-Code-Intelligence-Studio.ps1 remains available for a guided Windows deployment to Fly.io. Fly.io is usage-billed and not guaranteed free.

## What the cloud edition exposes

- Authenticated Android-first PWA for repository workspaces.
- Complete registered engineering tool catalogue, including supported file mutation and test/quality execution.
- Specialist skills discoverable as MCP resources/prompts and authenticated REST endpoints.
- Bounded GitHub repository import into private persistent workspaces.
- Optional HTTP MCP endpoint at /mcp, protected by a separate bearer token.
- Persistent storage for repository snapshots and SQLite memory.

The current registry is 80 engineering tools and 45 specialist skills. These are discoverable by a connected MCP client; skill instructions load on demand. The model/client must request the relevant resources and invoke tools. This package does not itself provide a hosted LLM or automatic subagent runtime.

## Execution and security

This is a private single-owner deployment, not a multi-user SaaS. Authentication, workspace-ID resolution, path validation, bounded repository import and request limits remain enabled.

Cloud tools that modify files or execute configured tests/quality commands run with the cloud service user's permissions. They are not isolated in a disposable sandbox. Imported source code is untrusted: only import repositories you trust, inspect tool arguments before execution, and do not expose the service to other users.

SQLite memory is not encrypted by this package. Common secret-like files are skipped during repository import, but output redaction is best-effort and is not a substitute for secret management. Imports are bounded to 50 MB compressed, 100 MB extracted, 5,000 files and 1 MB per file. Large files and common generated/vendor folders are skipped. Imported snapshots do not automatically refresh when GitHub changes.

## Android and Windows

Open the HTTPS app URL in Chrome on Android and choose Install app or Add to Home screen. On Windows, open the same URL in Edge or Chrome and choose Install app. The PWA shell may be cached, but sign-in, repository operations, analysis and memory require an internet connection.

## GitHub repository access

To list private repositories, create a fine-grained personal access token limited to only the repositories needed, with read-only Metadata and Contents permissions. Enter it only in the connection screen. For public repositories, import by owner and repository name without a token.

## Optional MCP endpoint

The endpoint is https://YOUR-DOMAIN/mcp. It requires an HTTP Bearer token matching MCP_ACCESS_TOKEN. MCP compatibility has not been validated against every client. The Android PWA is the primary user interface and does not require an MCP client.
