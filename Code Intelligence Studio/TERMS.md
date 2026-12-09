# Code Intelligence Studio Terms

Last updated: 9 December 2026

Code Intelligence Studio (CIS) is an engineering-intelligence MCP service provided as-is for software development, repository analysis and related workflows.

## Use and responsibility

You are responsible for the repositories, files, credentials and data you connect or submit. You must have permission to access and process that material. Do not use CIS to violate laws, compromise systems, bypass access controls or infringe third-party rights.

## Tool behavior

CIS tools may inspect files, analyze source, run explicitly supported test/quality commands, write project files when enabled, and store project data in the connected OneDrive app folder. Static analysis and AI-generated recommendations can be incomplete or incorrect. Review changes and test results before relying on them.

Cloud tools run with the service identity's permissions and are not a security sandbox. Do not execute untrusted repository code or grant broader permissions than necessary.

## Availability and cost

The intended Azure deployment uses Azure Container Apps Consumption with scale-to-zero and an Azure for Students subscription spending limit. Student credit can be consumed, and the service may be suspended when credit or account eligibility ends. Cold starts, provider outages, account restrictions and token expiry may interrupt access. CIS does not guarantee 100% uptime, unlimited free hosting or uninterrupted availability.

## Third-party services

Use of GitHub, Azure, Microsoft Graph/OneDrive and ChatGPT is also subject to each provider's terms. CIS does not control those providers' availability, policies or account decisions.

## Warranty and liability

CIS is provided without a guarantee that analysis, code changes, security findings, deployments or recommendations are complete or error-free. You remain responsible for reviewing outputs, backups, production changes and data retention.

## Changes

These terms may be updated as CIS evolves. The repository is the canonical source for the current version.
