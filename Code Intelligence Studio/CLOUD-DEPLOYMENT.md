# Azure for Students deployment

This is a **deployment template**, not a live deployment. It targets Azure Container Apps Consumption and deliberately uses scale-to-zero, one replica maximum, no paid add-ons, no Log Analytics workspace, no private registry, and no persistent disk.

## Cost safety

- Keep the Azure for Students spending limit enabled. Never convert the subscription to Pay-As-You-Go.
- Azure budgets and alerts are notifications, not hard spending caps.
- Student credit can be consumed by deployed resources. The template cannot guarantee that Azure usage is free; the subscription spending limit is the protection against out-of-pocket overrun.
- Do not deploy unless the subscription overview confirms the student offer and spending limit.
- Do not add Azure Files, databases, NAT Gateway, Application Gateway, private endpoints, paid monitoring, or Marketplace resources.
- If student credit is exhausted, the app may be suspended. This is intentional; do not upgrade the subscription to restore it.

## Deploy shape

`main.bicep` creates only:
- one Consumption-only Container Apps managed environment;
- one Container App using a public container image;
- external HTTPS ingress to port 8080;
- scale-to-zero (0–1 replicas);
- app secrets supplied as secure deployment parameters, including the separate OneDrive bootstrap refresh token;
- a configurable canonical HTTPS origin and an OAuth enablement gate that defaults to false.

No subscription, resource group, registry, domain, Azure storage account, or billing configuration is created. Durable memory and OAuth state are designed to use the separate OneDrive app folder. Create the resource group inside the correct student subscription before deployment.

## Known limitation

The app's imported repository workspaces remain under `/data` and are **not durable** across scale-to-zero or replacement. Cloud memory and OAuth state now have an encrypted OneDrive app-folder backend when the separate OneDrive account is configured. The installer must verify Graph access and encrypted read/write before setting `oauthStatePersistent=true`. No Azure persistent disk is created.

## Authentication status

The code includes an OAuth 2.1 authorization-code + PKCE server using DCR, resource-bound access tokens, refresh-token rotation and per-tool OAuth metadata. OAuth state is synchronized as an encrypted SQLite file in the OneDrive app folder when the OneDrive identity is configured. The remote MCP endpoint deliberately returns 503 until the installer verifies OneDrive durability and deploys with `oauthStatePersistent=true`. A live ChatGPT OAuth interoperability test is still required.

## Build

The Dockerfile is in `Code Intelligence Studio/`. Publish the image to a public registry such as GitHub Container Registry, then deploy the Bicep template with secure parameter values. Never commit passwords, signing secrets, tokens, or deployment credentials.


## One-run Windows installation

Run the repository-root `Install-CIS.ps1` from Windows PowerShell. It installs Azure CLI and GitHub CLI from winget if missing, signs in using official device/browser flows, verifies that the selected subscription is Azure for Students with `subscriptionPolicies.spendingLimit=On`, waits for the exact GitHub Actions container build, and makes the GHCR package public.

The installer then requests the Microsoft Entra app registration client ID for OneDrive and performs device-code sign-in to the **separate OneDrive account**. The app registration must:
- support accounts in any organizational directory and personal Microsoft accounts;
- enable public-client/device-code flows;
- have delegated Microsoft Graph `Files.ReadWrite.AppFolder` and `User.Read` permissions;
- require no client secret.

The installer deploys the app with MCP disabled, sets its canonical HTTPS origin, logs into the PWA, and calls `/api/onedrive/verify`. That verification creates/checks the standard app-folder layout, tests a temporary file write/read/delete, verifies that the encrypted OAuth SQLite database survives a close/reopen cycle, and verifies encrypted memory save/search/delete. Only after all checks pass does it redeploy with `oauthStatePersistent=true` and confirm `/api/health` reports MCP enabled.

The OneDrive bootstrap refresh token is stored as an Azure Container Apps secret. The current rotated token is encrypted with AES-GCM and stored in the OneDrive app folder. The OAuth database and memory database are also AES-GCM encrypted before OneDrive persistence. The encryption key is derived from `APP_SECRET`, which must remain stable. The installer keeps that secret in a DPAPI-protected local state file under the same Windows user profile so reruns do not invalidate stored data.

Microsoft documents a 90-day maximum inactivity window for non-SPA refresh tokens, renewed when a token is used; tokens can also be revoked earlier. The bootstrap token is redeemed on cold start, so an app used at least once within that window can refresh its inactivity window. If the service is unused for more than 90 days or Microsoft revokes the token, rerun the installer and sign in again. [Microsoft Learn](https://learn.microsoft.com/azure/active-directory/develop/refresh-tokens). See [Microsoft's refresh-token documentation](https://learn.microsoft.com/en-us/entra/identity-platform/refresh-tokens). If the DPAPI state file is lost, do not generate a replacement secret over an existing OneDrive data set; recover the original installer state first.

## Deployment parameters

Required Bicep parameters:
- `containerImage`: public GHCR image, pinned to a commit SHA.
- `appPassword`: private PWA owner password (secure parameter).
- `appSecret`: stable random signing/encryption secret (secure parameter).
- `onedriveClientId`: Microsoft Entra public-client application ID.
- `onedriveBootstrapRefreshToken`: refresh token from the separate OneDrive account (secure parameter).
- `environmentName` and `appName`: unique Azure resource names.

Optional parameters:
- `publicOrigin`: canonical HTTPS origin; initially blank, then set to the generated Container App hostname.
- `oauthStatePersistent`: defaults to false. Only set true after live OneDrive/OAuth-state/memory persistence verification.
