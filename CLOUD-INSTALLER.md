# Fly.io cloud installer (usage-billed alternative)

The recommended free-usage deployment is now the Oracle Cloud Always Free installer: see OCI-DEPLOYMENT.md and Deploy-Code-Intelligence-Studio-Oracle.sh.

This Windows PowerShell installer remains available if you prefer Fly.io. It deploys the same cloud application, but Fly.io is usage-billed and is not a permanently free host.

## Run

On Windows 11, open PowerShell in the folder containing the script:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Deploy-Code-Intelligence-Studio.ps1
~~~

You need a Fly.io account, an organization-scoped token with permission to create apps and volumes, and an app name that is globally unique on Fly. The installer asks you to confirm before creating billable resources.

## Install on Android and Windows

After deployment, open the printed HTTPS URL in Chrome on Android and choose Install app or Add to Home screen. On Windows, open the same URL in Edge or Chrome and choose Install app. Both devices use the same cloud account and workspace.

## AI tool connection

The installer creates an MCP bearer token and prints it once. Keep it private. The optional endpoint is https://APP-NAME.fly.dev/mcp; compatible MCP clients can use HTTP with Bearer authentication. The Android PWA itself does not require an MCP client.

## Safety and limitations

This is a private single-owner service. Do not share the URL credentials or MCP token. Imported repository source is untrusted input. Cloud file-write and test/quality tools run with the service user's permissions and are not sandboxed. Only import repositories you trust and inspect tool arguments before execution.

If deployment fails after app or volume creation, rerun the script with the same app name and organization; it reuses the app and existing cis_data volume. Do not delete the volume if you want to keep imported repositories and memory.
