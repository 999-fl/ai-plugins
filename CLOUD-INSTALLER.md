# One-file cloud installer

Deploy-Code-Intelligence-Studio.ps1 deploys the cloud edition so the service is not dependent on your home PC.

## What it automates

- Installs the official Fly.io CLI if it is not already installed.
- Downloads the cloud source from this repository branch.
- Creates or reuses a Fly app and its persistent cis_data volume.
- Prompts for the Fly organization token and app password using masked input.
- Generates independent app-signing and MCP bearer secrets.
- Sends secrets to Fly through standard input (fly secrets import), not command-line arguments or a committed file.
- Builds remotely, deploys, and checks the HTTPS health endpoint.
- Prints the URL and credentials once, then removes its temporary source files.

## Run

On Windows 11, open PowerShell in the folder containing the script:

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Deploy-Code-Intelligence-Studio.ps1

You need a Fly.io account, an organization-scoped token with permission to create apps and volumes, and an app name that is globally unique on Fly. Find your organization slug with fly orgs list. The installer defaults to personal; change it when your account uses another organization.

The script asks you to confirm before creating billable cloud resources. Fly.io is not guaranteed free; check current pricing and billing settings first. The script creates one 1 GB persistent volume in the selected region (default lhr, London).

## Install on Android and Windows

The script is the one-time cloud deployer; Android does not run PowerShell scripts. After deployment, open the printed HTTPS URL in Chrome on Android and choose Install app or Add to Home screen. On Windows, open the same URL in Edge or Chrome and choose Install app. Both devices use the same cloud account and workspace.

## AI tool connection

The installer creates an MCP bearer token and prints it once. Keep it private. The optional endpoint is https://APP-NAME.fly.dev/mcp; compatible MCP clients can use HTTP with Bearer authentication. The Android PWA itself does not require an MCP client.

## Safety and limitations

This is a private single-owner service. Do not share the URL credentials or MCP token. Imported repository source is untrusted input. The current cloud execution model runs enabled file-write and test/quality tools with the service user's permissions; it is not a disposable sandbox. Only import repositories you trust and inspect tool arguments before execution. The installer does not merge the PR, configure a GitHub Actions secret, or grant ChatGPT/other clients MCP access automatically.

If deployment fails after app or volume creation, rerun the script with the same app name and organization; it reuses the app and an existing cis_data volume. Do not delete the volume if you want to keep imported repositories and memory.
