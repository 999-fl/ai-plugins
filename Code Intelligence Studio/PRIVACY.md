# Code Intelligence Studio Privacy Notice

Last updated: 9 December 2026

Code Intelligence Studio (CIS) is a remote MCP engineering service. ChatGPT is the conversational AI interface; CIS provides tools, specialist workflows and project storage.

## Data processed

When you connect and use CIS, the service may process:
- MCP requests, tool arguments and tool results;
- source files and repository metadata you explicitly import from GitHub;
- project notes, decisions and memories you explicitly save;
- OAuth authorization state and token metadata needed to maintain your connection;
- technical service metadata needed to operate the service.

Do not submit passwords, private keys, access tokens or other secrets as project notes or source files. CIS includes secret-pattern redaction in selected analysis and memory paths, but that is not a guarantee that every secret will be detected.

## Storage

CIS uses a separate Microsoft OneDrive account selected by the installer. It requests delegated access to the application-specific OneDrive folder, not unrestricted access to the entire drive.

Cloud memory, OAuth state, rotated OneDrive token state and imported repository snapshots are encrypted with AES-GCM before being written to the OneDrive app folder. The encryption key is derived from an application secret held in Azure Container Apps configuration. The service can decrypt this data while processing requests. Temporary working copies may exist in the running container and are not the durable source of truth.

The Azure Container App uses Consumption hosting and may scale to zero. Imported repository snapshots and durable memory are intended to survive restarts through OneDrive, but availability depends on Azure student credit, Microsoft account access, network availability and successful token renewal.

## Third-party services

CIS relies on:
- GitHub for source code, CI and container image distribution;
- Microsoft Azure for remote compute;
- Microsoft Graph/OneDrive for user-authorized storage;
- OpenAI ChatGPT as the MCP client and AI interface.

Each provider processes data under its own terms and privacy policies. CIS does not receive your ChatGPT account password.

## Access and deletion

The connected OneDrive account controls the app-specific data folder. You can inspect and delete stored CIS data from OneDrive. Deleting that data can remove project memories, OAuth state or repository snapshots and may require reconnecting or re-importing projects.

## Security

CIS uses HTTPS, OAuth 2.1 authorization-code flow with PKCE, resource-bound access tokens, encrypted OneDrive state, bounded file operations and a single-replica cloud design. Cloud tools run with the service identity's permissions and are not a general-purpose sandbox. Review code and tool permissions before using CIS with sensitive repositories.

## Contact

For questions or security reports, use the repository's GitHub Issues page: https://github.com/999-fl/ai-plugins/issues
