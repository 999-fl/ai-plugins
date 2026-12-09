# Remote MCP OAuth and one-run installer

## Acceptance criteria

The hosted `/mcp` endpoint must not accept a fixed, manually configured bearer secret. It must use OAuth access tokens issued through a standards-compliant authorization server. The HTTP Authorization header will still be `Bearer`; that is the normal transport for OAuth access tokens and is not the legacy fixed-token design.

## ChatGPT compatibility contract

Implement and verify all of the following before marking the server ChatGPT-ready:

1. HTTPS-only canonical resource identifier.
2. `GET /.well-known/oauth-protected-resource` (RFC 9728), advertising the exact MCP resource and authorization-server issuer.
3. OAuth authorization-server metadata (RFC 8414) with issuer, authorization endpoint, token endpoint, S256 PKCE, and supported token-endpoint client-auth methods.
4. OAuth 2.1 authorization-code grant with PKCE S256. Echo the exact `resource` parameter from authorization request through token request and bind it to the issued token audience.
5. Use Dynamic Client Registration (DCR) for the supported ChatGPT custom MCP connection flow. The current implementation intentionally does not advertise CIMD (`client_id_metadata_document_supported: false`). DCR accepts only public clients using `token_endpoint_auth_method=none` and an allowlisted ChatGPT HTTPS callback URI. Never accept arbitrary redirect URLs.
6. Short-lived access tokens, refresh-token rotation and revocation, secure code storage, single-use authorization codes, expiry checks and replay protection.
7. Validate every MCP access token's signature, issuer, audience, expiry, not-before and required scope. Invalid tokens return HTTP 401 with a `WWW-Authenticate` header pointing at protected-resource metadata.
8. Every protected MCP tool includes `_meta.securitySchemes: [{type: "oauth2", scopes: ["cis:tools"]}]`. Auth failures surfaced as tool errors include `_meta["mcp/www_authenticate"]` as required by ChatGPT's tool-level linking flow.
9. Never log authorization codes, access tokens, refresh tokens, passwords, or OneDrive refresh credentials.
10. Tests cover happy path, PKCE mismatch, wrong audience/resource, wrong issuer, expired token, replayed code, refresh rotation, revoked token, bad CIMD document, unlisted redirect URI, and missing scopes.

## Identity and OneDrive separation

- Azure is only the compute host and does not determine which OneDrive account is used.
- OneDrive must use a separate Microsoft OAuth authorization-code + PKCE connection, with delegated `Files.ReadWrite.AppFolder` permission.
- Keep the bootstrap refresh credential in the Azure Container Apps secret store. Store the rotated refresh-token state in the OneDrive app folder only as AES-GCM ciphertext, using a key derived from `APP_SECRET` held outside OneDrive. Never store raw tokens in OneDrive.
- The OneDrive user can be a personal Microsoft account different from the Azure subscription owner.
- The first-run UI must display the signed-in Microsoft account and require confirmation before creating `Apps/Code Intelligence Studio`.
- Do not request whole-drive permissions when app-folder permission is sufficient.
- Use ETag conditional writes, bounded retries and explicit conflict handling. Current simple file operations are capped at 50 MB; Graph delta synchronization and resumable uploads are not implemented yet. A write is not "saved" until Graph confirms it.
- OneDrive is the durable store; local container storage is a bounded cache only. Keep an offline queue bounded and fail visibly rather than silently dropping writes.

## One-run Windows installation

Provide `Install-CIS.ps1` as the single entry point. It should:

1. Check Windows PowerShell 5.1+ or PowerShell 7, internet access, and required CLI availability.
2. Offer to install missing Azure CLI and GitHub CLI using their official Microsoft/GitHub installers. Never install from third-party mirrors.
3. Open the browser for the owner to sign in to Azure and GitHub; never request passwords in the script or chat.
4. Verify the selected Azure subscription is the intended Azure for Students offer. Stop unless the user explicitly confirms the subscription's spending limit is enabled and they will not upgrade to Pay-As-You-Go. A budget alert is not accepted as a hard cap.
5. Check the repository and branch, then request the GitHub Actions workflow/package scopes needed to dispatch validation and container publication. Azure deployment runs locally through the authenticated Azure CLI; no Azure client secret or GitHub OIDC federation is required.
6. Build/publish the container through GitHub Actions, deploy only the approved Consumption resources, and output the HTTPS MCP URL.
7. Run Microsoft device-code authorization for the separate OneDrive account using an app registration that supports personal and work/school accounts with delegated `Files.ReadWrite.AppFolder` and `User.Read`. Display the signed-in identity and require explicit confirmation before creating or accessing the app folder.
8. Run live health, protected-resource and authorization-server discovery, MCP initialize/tools/list, per-tool OAuth challenge, OneDrive encrypted write/read and post-revision persistence checks, and spending-limit checks. The actual ChatGPT OAuth callback/consent handshake remains a separate final connection test.
9. Stop on any unsupported plan, unverified spending limit, paid add-on, missing HTTPS, OAuth failure, or storage failure. No fallback host, paid tier, or automatic subscription upgrade.

The installer must be idempotent, support `-WhatIf`, redact secrets, avoid writing credentials to logs, and provide a rollback command that deletes only resources it created after confirmation.

## External prerequisites that cannot be eliminated

- An Azure for Students subscription that belongs to the project owner, with its spending limit still enabled.
- GitHub repository access and permission to configure Actions/OIDC.
- A public HTTPS endpoint (Azure Container Apps supplies a hostname; no separate tunnel is needed for this hosting design).
- A Microsoft Entra app registration for delegated OneDrive app-folder access, or an approved Microsoft identity platform app registration created during setup.
- ChatGPT account/workspace/surface eligibility for custom remote MCP connections.

## Release gate

Do not label the ZIP "one-click" or the MCP endpoint "ChatGPT-compatible" until the acceptance tests above pass against a live HTTPS deployment and the exact OpenAI callback URI shown in the connector setup. Never substitute a static bearer token for missing OAuth functionality.


## Implemented source status (2026-12-09)

The Python cloud backend now contains a first OAuth 2.1 implementation in `code_intelligence_mcp/oauth.py`:
- OAuth protected-resource and authorization-server discovery endpoints.
- DCR for public ChatGPT clients using `none` token endpoint authentication.
- Authorization-code grant with mandatory PKCE S256.
- Exact resource binding to the canonical `PUBLIC_ORIGIN` in authorization and token exchange.
- RFC 9207 `iss` in successful, user-denied and validated authorization-error redirects.
- Short-lived HS256 access tokens checked for signature, issuer, audience, expiry, not-before and scope.
- Rotating refresh tokens, single-use authorization codes, revocation endpoint and bounded form sizes.
- Per-tool `_meta.securitySchemes` and MCP tool errors carrying `_meta["mcp/www_authenticate"]` with the protected-resource metadata URL, as required to trigger ChatGPT's tool-level OAuth UI.

The OAuth database stores DCR clients, pending authorizations, codes and refresh-token hashes in SQLite. In cloud mode it is synchronized as AES-GCM-encrypted `system/oauth-state.sqlite3.enc` in the OneDrive app folder through a serialized single-replica adapter. The memory database is likewise synchronized as encrypted `memory/memory.sqlite3.enc`. The bootstrap OneDrive refresh token is held as an Azure Container Apps secret; the latest rotated token is encrypted in OneDrive. The cloud endpoint only enables MCP when `CODE_INTELLIGENCE_OAUTH_STATE_PERSISTENT=true`; this is an explicit installer attestation after successful live OneDrive identity, app-folder, encrypted write/read, OAuth database and memory round-trip checks. The Bicep default is false. The Windows installer is implemented and performs the live checks described above. Live Graph account testing and end-to-end ChatGPT OAuth interoperability have not yet been run against the user's accounts.


### Current implementation boundaries

- OneDrive app-folder access uses delegated `Files.ReadWrite.AppFolder`; it does not request whole-drive permissions.
- The current adapter supports bounded simple file uploads and ETag conditional writes, with a 50 MB file/snapshot ceiling. Delta sync and resumable upload sessions remain future work.
- The installer deploys with the locally authenticated Azure CLI. GitHub Actions only validates source and publishes the immutable public container image; it does not receive Azure credentials.
- The installer does not create the Microsoft Entra app registration. The owner supplies its client ID and grants the delegated OneDrive permissions.
- The installer verifies OAuth metadata and MCP discovery/auth signaling, but cannot prove that ChatGPT has completed its own browser-based OAuth handshake. That remains the final manual connection test.
