# Code Intelligence Studio 0.9.0

Private engineering workspace for repository investigation, implementation planning, code review, debugging, testing, security, release readiness and configurable workflows. Includes 114 registered tools and 106 specialist skills, discoverable through MCP. The optional local STDIO MCP mode remains available.

> **Project handoff:** [PROJECT-CONTEXT.md](PROJECT-CONTEXT.md) is the canonical long-form record of the end goal, architecture, implementation status, requirements and remaining work.

## Cloud PWA

The cloud edition includes an authenticated Android-friendly PWA, remote API, bounded GitHub repository snapshot import, and optional HTTP MCP endpoint. It is designed for a private single-owner deployment.

The Azure for Students deployment template is in `../azure/main.bicep`. It targets Azure Container Apps Consumption with scale-to-zero and no paid add-ons, but it is **not a guarantee of zero Azure usage**. Keep the Azure for Students spending limit enabled and never upgrade to Pay-As-You-Go. Azure student credit can be consumed; the spending limit is the protection against out-of-pocket overrun. See [CLOUD-DEPLOYMENT.md](CLOUD-DEPLOYMENT.md).

The template creates no paid Azure disk. Cloud OAuth state and memory databases are synchronized as AES-GCM-encrypted files in the separate OneDrive app folder. Imported repository workspaces are stored as encrypted snapshots in OneDrive and restored on demand; the active working copy is temporary. Each compressed workspace snapshot is currently limited to 50 MB.

## MCP authentication and ChatGPT support

The remote `/mcp` endpoint now has an OAuth 2.1 authorization-code + PKCE server with DCR, resource-bound short-lived tokens, rotating refresh tokens and per-tool OAuth security metadata. It is **not deployed yet**: MCP access fails closed until the installer confirms that the OAuth database is durable across scale-to-zero and replacement. The OneDrive-backed encrypted storage provider and OAuth-state persistence are implemented in source; the live installer run, Graph account interoperability and ChatGPT connection test remain outstanding. The implementation and installer requirements are documented in [OAUTH-AND-INSTALLER.md](OAUTH-AND-INSTALLER.md).

OpenAI requires OAuth 2.1 authorization-code + PKCE S256, protected-resource and authorization-server metadata, resource/audience binding, per-tool `_meta.securitySchemes`, and runtime auth errors carrying `_meta["mcp/www_authenticate"]`. An OAuth access token is still sent in the HTTP Bearer header; the fixed manually configured bearer secret has been removed from the cloud MCP path. The installer verifies discovery, tool listing and the OAuth challenge before reporting the endpoint ready.

The custom MCP connection must be added through a supported ChatGPT web surface and the OAuth consent completed there. Availability of user-added custom MCP servers inside the ChatGPT Android app has not yet been verified; the separate CIS PWA is Android-friendly. OpenAI's current custom remote MCP requirements and account/surface availability are documented at https://developers.openai.com/plugins/build/auth.

## One-run Windows installer

The repository root contains `Install-CIS.ps1`. It installs Azure CLI and GitHub CLI if needed, authenticates through their official browser/device-code flows, checks the Azure for Students spending limit, builds/publishes the public container image, signs into the separate OneDrive account, deploys the Consumption app, verifies encrypted OneDrive persistence and only then enables MCP OAuth. A Microsoft Entra app registration is required for the OneDrive account; it must support personal and work/school accounts and delegated `Files.ReadWrite.AppFolder` plus `User.Read`. The installer asks for its client ID. The script displays the selected OneDrive identity and requires explicit confirmation before using the app-folder data.

The installer preserves its signing/encryption secret in a DPAPI-protected file under the current Windows user profile so reruns do not invalidate existing OneDrive data. Back up the installation recovery state securely; the DPAPI copy is tied to that Windows user and machine.

## Install

Download [Install-CIS.ps1](https://raw.githubusercontent.com/999-fl/ai-plugins/feat/azure-students-zero-cost/Install-CIS.ps1), then run it from PowerShell with `powershell -NoProfile -ExecutionPolicy Bypass -File .\Install-CIS.ps1`. It authenticates through the official Azure/GitHub flows, asks for the OneDrive Entra app client ID and owner password, verifies the student spending limit, and stops on failed checks. It does not create Azure resources until the owner completes the installer prompts.

## Tools and skills

The registry contains 114 engineering tools and 106 specialist skills. Tools are exposed through MCP `tools/list`; skill metadata and full instructions are available through MCP resources/prompts. This package does not itself provide a hosted LLM or claim a full automatic multi-agent runtime.

## Execution and security

Cloud file-write and test/quality tools execute with the service user's permissions; this is not a disposable sandbox. Only import trusted repositories and review tool arguments. The service is single-owner, not multi-user SaaS. Cloud memory is encrypted before OneDrive persistence; local-mode SQLite remains unencrypted.
