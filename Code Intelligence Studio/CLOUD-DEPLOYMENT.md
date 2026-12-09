# Code Intelligence Studio — Cloud deployment

## Installation

Use the one-file guided installer at the repository root: Deploy-Code-Intelligence-Studio.ps1. It provisions the Fly.io app, persistent volume, required secrets, remote build, deployment and HTTPS health check. See [CLOUD-INSTALLER.md](../CLOUD-INSTALLER.md).

The cloud service remains available while your Windows PC is off. Android and Windows connect to the same HTTPS PWA. Android does not run PowerShell; install the PWA from Chrome after the cloud installer prints the service URL.

## What the cloud edition exposes

- Authenticated Android-first PWA for repository workspaces.
- Complete registered engineering tool catalogue, including supported file mutation and test/quality execution.
- Specialist skills discoverable as MCP resources/prompts and authenticated REST endpoints.
- Bounded GitHub repository import into private persistent workspaces.
- Optional HTTP MCP endpoint at /mcp, protected by a separate bearer token.
- Persistent volume for repository snapshots and SQLite memory.

The current registry is 56+ engineering tools and 38 specialist skills. These are immediately discoverable by a connected MCP client; skills are loaded on demand rather than injected wholesale into the model context. The model/client must actually request the skill resources and invoke tools. This package does not itself provide a hosted LLM, paid model API, or automatic subagent runtime.

## Execution and security

This is a private single-owner deployment, not a multi-user SaaS. Authentication, workspace-ID resolution, path validation, bounded repository import and request limits remain enabled.

Cloud tools that modify files or execute configured tests/quality commands run with the cloud service user's permissions. They are not isolated in a disposable sandbox. Imported source code is untrusted: only import repositories you trust, inspect tool arguments before execution, and do not expose the service to other users. Do not use this deployment as a public shared coding service until per-user authorization and disposable execution workers are implemented.

SQLite memory is not encrypted by this package. Common secret-like files are skipped during repository import, but output redaction is best-effort and is not a substitute for secret management. Imports are bounded to 50 MB compressed, 100 MB extracted, 5,000 files and 1 MB per file. Large files and common generated/vendor folders are skipped. Imported snapshots do not automatically refresh when GitHub changes.

## Fly.io cost and persistence

Fly.io hosting is usage-billed and is not guaranteed to be free. Check current provider pricing, payment requirements and billing alerts before deployment. The installer creates a 1 GB persistent volume in the selected region (default London, lhr). Keep the volume: deleting it deletes imported workspaces and memory. A single running machine is configured for persistent availability; it is not a high-availability multi-region deployment.

## Manual deployment

If not using the installer:

1. Create a Fly app and replace the placeholder app name in fly.toml.
2. Create a 1 GB volume named cis_data in the same region, mounted at /data.
3. Set APP_PASSWORD (14+ characters), APP_SECRET (32+ random characters) and MCP_ACCESS_TOKEN (32+ random characters) as Fly secrets.
4. Run fly deploy --remote-only from the Code Intelligence Studio folder.
5. Wait for /api/health to report status=ok and configured=true.

Never commit secrets, add them to build arguments or paste them into repository files.

## Android and Windows

Open the HTTPS app URL in Chrome on Android and choose Install app or Add to Home screen. On Windows, open the same URL in Edge or Chrome and choose Install app. The PWA shell may be cached, but sign-in, repository operations, analysis and memory require an internet connection.

## GitHub repository access

To list private repositories, create a fine-grained personal access token limited to only the repositories needed, with read-only Metadata and Contents permissions. Enter it only in the connection screen. For public repositories, import by owner and repository name without a token.

## Optional MCP endpoint

The endpoint is https://YOUR-APP.fly.dev/mcp. It requires an HTTP Bearer token matching MCP_ACCESS_TOKEN. MCP compatibility has not been validated against every client. The Android PWA is the primary user interface and does not require an MCP client.
