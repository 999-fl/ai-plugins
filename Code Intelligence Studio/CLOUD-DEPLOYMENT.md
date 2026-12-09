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

No subscription, resource group, registry, domain, storage account, or billing configuration is created. Create the resource group inside the correct student subscription before deployment.

## Known limitation

The app currently stores repository snapshots and SQLite memory under `/data`. This template does not attach persistent storage, because persistent Azure storage can incur charges. Data in the container filesystem is **not durable** and may disappear after scale-to-zero, restart, or replacement. Do not use this deployment for important repository data until a zero-out-of-pocket persistent-storage design is verified.

## Authentication status

The code now includes an OAuth 2.1 authorization-code + PKCE server using DCR, resource-bound access tokens, refresh-token rotation and per-tool OAuth metadata. The remote MCP endpoint deliberately returns 503 until durable OAuth state storage is configured and explicitly verified. The current Azure template does not provide that durable storage, so do not deploy or connect it yet. A live ChatGPT OAuth interoperability test is still required.

## Build

The Dockerfile is in `Code Intelligence Studio/`. Publish the image to a public registry such as GitHub Container Registry, then deploy the Bicep template with secure parameter values. Never commit passwords, signing secrets, tokens, or deployment credentials.
