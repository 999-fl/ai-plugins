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
- app secrets supplied as secure deployment parameters.

No subscription, resource group, registry, domain, Azure storage account, or billing configuration is created. Durable memory and OAuth state are designed to use the separate OneDrive app folder. Create the resource group inside the correct student subscription before deployment.

## Known limitation

The app's imported repository workspaces remain under `/data` and are **not durable** across scale-to-zero or replacement. Cloud memory and OAuth state now have an encrypted OneDrive app-folder backend when the separate OneDrive account is configured. The installer must verify Graph access and encrypted read/write before setting `oauthStatePersistent=true`. No Azure persistent disk is created.

## Authentication status

The code includes an OAuth 2.1 authorization-code + PKCE server using DCR, resource-bound access tokens, refresh-token rotation and per-tool OAuth metadata. OAuth state is synchronized as an encrypted SQLite file in the OneDrive app folder when the OneDrive identity is configured. The remote MCP endpoint deliberately returns 503 until the installer verifies OneDrive durability and deploys with `oauthStatePersistent=true`. A live ChatGPT OAuth interoperability test is still required.

## Build

The Dockerfile is in `Code Intelligence Studio/`. Publish the image to a public registry such as GitHub Container Registry, then deploy the Bicep template with secure parameter values. Never commit passwords, signing secrets, tokens, or deployment credentials.
