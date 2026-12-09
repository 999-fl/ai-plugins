# Code Intelligence Studio — Windows cloud installer

The current installer is the repository-root **`Install-CIS.ps1`**. It deploys the remote Code Intelligence Studio service; it does not install a local tunnel or require the Windows PC to stay powered on.

## What it sets up

- Installs Azure CLI and GitHub CLI from official winget packages if missing.
- Authenticates to GitHub and the Azure subscription owner through official browser/device-code flows.
- Refuses to deploy unless the selected Azure for Students subscription reports `spendingLimit=On`.
- Waits for the exact GitHub Actions build and publishes the container to GitHub Container Registry.
- Signs into a separate OneDrive account using Microsoft device-code OAuth.
- Deploys a single-replica Azure Container Apps Consumption service with scale-to-zero.
- Verifies OneDrive app-folder access, encrypted OAuth-state persistence, encrypted memory persistence and workspace snapshot storage.
- Enables the remote MCP endpoint only after the OneDrive persistence verification succeeds.
- Prints the HTTPS MCP endpoint for ChatGPT.

No local MCP tunnel, inbound firewall port, home-PC uptime or local Python environment is required for the hosted service.

## Required OneDrive app registration

Before running the installer, create a Microsoft Entra app registration that:
- supports accounts in any organizational directory **and personal Microsoft accounts**;
- enables public-client/device-code flows;
- has delegated Microsoft Graph permissions `Files.ReadWrite.AppFolder` and `User.Read`;
- does not require an app client secret.

The installer asks for its Client ID. It then displays a Microsoft device code; sign into the separate OneDrive account that owns the 1 TB storage. This identity does not need to match the Azure subscription owner.

## Run

1. Download `Install-CIS.ps1` from the repository.
2. Right-click it and choose **Run with PowerShell**.
3. Complete the GitHub and Azure browser/device-code sign-ins if requested.
4. Complete the separate OneDrive device-code sign-in.
5. Enter the OneDrive app registration Client ID and choose a private owner password when prompted.
6. Wait for the installer to verify storage and display the HTTPS MCP endpoint.

The script installs and invokes Azure CLI/GitHub CLI itself; users should not need to assemble deployment commands manually.

## ChatGPT connection

The hosted endpoint is `https://<container-app-hostname>/mcp`. Add it as a custom remote MCP connection in ChatGPT and complete the OAuth authorization page. The service uses OAuth 2.1 authorization-code + PKCE with Dynamic Client Registration; it does not use a fixed bearer token.

The same remote service can be reached from any ChatGPT client surface that supports the user's custom MCP connection. Mobile availability is controlled by ChatGPT's current account, plan and client support. It is not guaranteed by the installer.

## Cost and availability limits

- Azure Container Apps is configured for Consumption, zero minimum replicas and one maximum replica.
- The installer checks that the Azure for Students spending limit is enabled and does not upgrade billing or select a paid fallback.
- Student credit can still be consumed. This is not unlimited free hosting or a 100% uptime guarantee.
- Scale-to-zero can cause cold starts. If student credit is exhausted, the app may be suspended rather than generating an out-of-pocket charge.
- The Azure resource group, Container App and managed environment are created in the selected student subscription. No paid database, Azure disk, NAT gateway or monitoring workspace is provisioned.

## Persistence and reauthentication

Cloud memory, OAuth state and repository workspace snapshots are stored in the OneDrive app-specific folder. SQLite databases and the rotated OneDrive refresh-token state are AES-GCM encrypted using a key derived from `APP_SECRET`. The bootstrap refresh token is stored as an Azure Container Apps secret.

Microsoft documents a 90-day maximum inactivity window for non-SPA refresh tokens, renewed when used; tokens may be revoked earlier. The bootstrap token is redeemed on cold start. If the service is unused for more than 90 days or Microsoft revokes the token, rerun the installer and sign in again. The installer stores its encryption secret in a DPAPI-protected file under the current Windows user profile. Rerun it as the same Windows user on the same installation; do not delete that state file while OneDrive data exists.

## Current limitations

- The installer source is present and its PowerShell syntax is checked in CI, but it has not yet been run end-to-end against the owner's real Windows, Azure and OneDrive accounts.
- Live ChatGPT OAuth interoperability and Android client availability have not yet been verified.
- The installer still needs explicit `-WhatIf` support and confirmation-gated rollback.
- If the local DPAPI state file is lost, recover the original `APP_SECRET` before redeploying; generating a new one would make existing encrypted OneDrive state unreadable.
