# Cloud storage architecture

## Decision

Use the owner's OneDrive as the durable data store through Microsoft Graph. Keep the Azure Container App stateless and use only its temporary filesystem for cache and scratch files. Google Drive can be added later behind the same provider interface, but do not require two providers for the first working release.

The preferred OneDrive location is the app-specific folder exposed through Microsoft Graph's special `approot` path. It keeps this application's data in its own folder under `Apps/` and avoids granting access to the owner's entire drive where the account and Graph permission model support the app-folder scope. If the tenant does not support the required delegated app-folder permission, stop and request explicit consent for the narrowest supported alternative; do not silently request full-drive access.

## Proposed folder layout

```text
OneDrive/
└── Apps/
    └── Code Intelligence Studio/
        ├── system/
        │   ├── manifest.json
        │   ├── settings.json
        │   └── schema-version.json
        ├── memory/
        │   ├── profile.json
        │   ├── long-term.json
        │   ├── decisions.jsonl
        │   └── conversations/
        ├── projects/
        │   └── <project-id>/
        │       ├── project.json
        │       ├── notes/
        │       ├── context/
        │       └── artifacts/
        ├── skills/
        │   ├── enabled.json
        │   └── custom/
        ├── knowledge/
        │   ├── references/
        │   └── indexes/
        ├── backups/
        │   └── daily/
        └── trash/
```

The application should create this structure on first successful connection. Files are ordinary OneDrive items in the app folder and can be inspected or removed by the owner.

## Data rules

- OneDrive is the source of truth for durable state; local container storage is cache only.
- Use JSON for small structured state, JSONL for append-only event/decision logs, and binary uploads for project artifacts.
- Maintain a manifest with schema version, file IDs, ETags, last-modified timestamps and checksums.
- Use conditional writes with ETags to avoid overwriting newer data; write a new version then update the manifest.
- Keep a small encrypted-in-transit cache only. Never store Microsoft refresh tokens, app secrets, passwords, or MCP credentials in the Drive folder.
- OAuth tokens belong in a dedicated secret store if available; otherwise use encrypted application state with a key held outside OneDrive and do not deploy until this is implemented safely.
- Provide export, restore, retention and delete controls.
- Treat all files synced from OneDrive as untrusted input; validate schemas, size limits and paths before loading.
- On API outage or quota/rate limit, preserve pending writes in bounded temporary storage and retry with backoff. Do not silently report a write as saved until Graph confirms it.
- Backups must be versioned and bounded to prevent unlimited storage growth.

## Azure and £0 requirement

OneDrive storage does not make Azure compute free. Azure remains only the HTTPS/MCP process; the Azure for Students spending limit must stay enabled and the subscription must never be upgraded to Pay-As-You-Go. The app must not create paid storage, databases, registries, monitoring workspaces or network add-ons.

A student subscription's included credit may be consumed by compute. The spending limit is the safeguard against out-of-pocket overrun, not proof that usage consumes no credit. If the service is suspended when credit is exhausted, data remains in OneDrive.

## Current implementation status

The current cloud backend still writes workspace snapshots to its local data directory and does not yet have Microsoft Graph OAuth or a storage-provider abstraction. This document is the implementation target, not a claim that OneDrive sync is already working.

## References

- Microsoft Graph app folder: https://learn.microsoft.com/en-us/graph/onedrive-sharepoint-appfolder
- Microsoft Graph permissions: https://learn.microsoft.com/en-us/graph/permissions-reference
- Google Drive application data folder: https://developers.google.com/workspace/drive/api/guides/appdata
