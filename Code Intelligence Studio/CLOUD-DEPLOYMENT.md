# Code Intelligence Studio — Cloud deployment

## What this release provides

This is an early, private, single-owner cloud deployment of Code Intelligence Studio 0.8.0.

- A responsive installable web app (PWA) for Android, Windows, tablets and desktop browsers.
- A persistent cloud volume for imported repository snapshots and the existing SQLite memory engine.
- GitHub repository import with a fine-grained token held in the browser session.
- A restricted set of read-only engineering tools.
- An optional stateless HTTP MCP endpoint at /mcp using the legacy JSON-RPC tool lifecycle.

The service does not require your home PC or laptop to be powered on.

## Important limits

This deployment is intentionally read-only. It does not push commits or pull requests, write repository files, run tests, build code, install dependencies, execute shell commands or inspect the container host. Those features need a separate disposable sandbox worker before they are safe to expose.

The first version is one private owner account, not a public multi-user SaaS. Repository snapshots and the memory database are stored on the mounted volume. The existing SQLite memory engine does not encrypt its database; restrict access to the Fly application and its volume, and do not import repositories containing data you are not comfortable storing on that service. Common secret-like files are skipped at import and code-output redaction is best-effort, not a substitute for secret management.

Imports are limited to a 50 MB compressed archive, 100 MB of extracted files, 5,000 files and 1 MB per file. Large files and common generated/vendor folders are skipped. Source snapshots are not automatically refreshed when GitHub changes.

## Deploy to Fly.io

Fly.io is the initial deployment target because it can run a persistent container with a mounted volume and HTTPS. Its current Free Plan provides up to $5/month in usage credits, requires a payment card, and switches to pay-as-you-go when usage exceeds the credit. Persistent storage and regional machine pricing vary. This is not a guarantee of permanently free hosting. Check the provider's live pricing and set billing alerts before leaving the service running.

1. Create a Fly.io account and open the Fly.io dashboard or install flyctl.
2. Create a new app for the Code Intelligence Studio folder. Choose a globally unique app name, then replace the placeholder in fly.toml with that exact name.
3. Create a 1 GB persistent volume in the London region named cis_data and attach it at /data. The configuration already declares the mount.
4. Configure these secrets in the Fly app's Secrets section:
   - APP_PASSWORD: a unique password of at least 14 characters.
   - APP_SECRET: a random secret of at least 32 characters, used to sign session cookies.
   - MCP_ACCESS_TOKEN: a separate random bearer token of at least 32 characters. This is only needed when using the optional MCP endpoint.
5. Add a GitHub repository Actions secret named FLY_API_TOKEN containing a Fly deploy token. Keep it separate from APP_PASSWORD, APP_SECRET and MCP_ACCESS_TOKEN.
6. Once this workflow has been merged into the repository's default branch (`main`), open the Actions tab, select **Deploy Code Intelligence Studio to Fly.io**, then choose **Run workflow**. GitHub only allows manual dispatch for workflows present on the default branch. GitHub's hosted runner builds and deploys from the Code Intelligence Studio folder; your laptop does not need to be online. Before the workflow reaches `main`, use the Fly dashboard or `flyctl deploy` to perform the first deployment.
7. Wait for the /api/health check to pass, then open the app's HTTPS URL.

Do not put these secrets in GitHub files, commits, build arguments or the repository. Store them only in the hosting provider's secret manager. Keep one machine running and retain the volume; deleting the volume deletes imported snapshots and memory.

## Android and Windows

Open the HTTPS app URL in Chrome on Android. Use Chrome's menu and choose Install app or Add to Home screen. It then opens as a standalone PWA. No APK or local server is required. On Windows, open the same URL in Edge or Chrome; the interface adapts to the browser window.

The PWA shell can be cached for faster loading, but repository analysis, login and memory require an internet connection to the cloud service.

## GitHub token

To list private repositories, create a fine-grained personal access token limited to the repositories you need, with read-only Metadata and Contents permissions. Enter it only in the connection screen. It is held in that browser tab's session storage and is not written to the cloud workspace database. For public repositories, enter the owner and repository name directly without a token.

## Optional MCP endpoint

The cloud endpoint is https://YOUR-APP.fly.dev/mcp. It requires an HTTP Bearer token matching MCP_ACCESS_TOKEN. This endpoint is a stateless compatibility layer for the older JSON-RPC MCP lifecycle implemented in this package; it has not yet been validated against every 2026 MCP client. The PWA is the primary interface and does not depend on MCP client support.

## Operational checklist

- HTTPS is forced by the deployment configuration.
- The app runs as a non-root container user.
- The volume is mounted separately from the disposable container filesystem.
- Password and token values are provided through the hosting provider's secret manager.
- API requests and repository imports are bounded; no imported code is executed.
- The cloud service is private and single-owner. Do not expose it as a shared team service without adding user accounts, workspace ownership and per-user authorization.
