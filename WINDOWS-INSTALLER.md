# Windows one-file installer

The single downloadable installer is **Install-Code-Intelligence-Studio.ps1**. It targets Windows 11 x64 and installs Code Intelligence Studio 0.7.4 plus the official OpenAI Secure MCP Tunnel client.

## What it does

- Prompts for an existing OpenAI Tunnel ID, runtime API key, and the project folder the MCP server is allowed to inspect.
- Detects Python 3.11+. If missing, it attempts a per-user Python 3.13 install through Windows Package Manager (winget).
- Downloads Code Intelligence Studio source from this repository's feat/code-intelligence-cloud-installer branch.
- Creates an isolated Python virtual environment and installs the package.
- Downloads the latest official openai/tunnel-client Windows amd64 ZIP. It refuses to extract it unless its SHA-256 digest matches the digest published by the GitHub Releases API.
- Writes a tunnel-client YAML config referencing env:CONTROL_PLANE_API_KEY. The key itself is never placed in YAML, command arguments, shortcuts or installer/tray logs.
- Stores the runtime key using Windows DPAPI for the installing user, with a restrictive ACL.
- Runs tunnel-client doctor before starting the tray controller.
- Generates the tray controller from code embedded in the installer and adds a Start Menu shortcut and logon startup shortcut.

The selected project folder is supplied as CODE_INTELLIGENCE_PROJECT_ROOT. The MCP test runner executes allowlisted test commands as the Windows user in that folder; this is not a sandbox. Select a trusted folder.

## Prerequisites

- Windows 11 x64.
- Internet access to GitHub, PyPI and OpenAI Platform tunnel endpoints.
- An existing OpenAI Secure MCP Tunnel ID.
- A runtime API key with Tunnels Read + Use permission. Do not supply an admin key.
- Permission to use winget if Python 3.11+ is not already installed.

The installer does not create an OpenAI tunnel, create API keys, bypass ChatGPT subscription/workspace restrictions, or automatically register a ChatGPT app.

## Run it

1. Download Install-Code-Intelligence-Studio.ps1 from the GitHub Actions artifact or repository branch.
2. In File Explorer, right-click the file and choose Run with PowerShell. Alternatively, from PowerShell run:
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Install-Code-Intelligence-Studio.ps1
3. Enter the Tunnel ID and runtime key in the masked popup, then choose the source-code folder.
4. Wait for doctor validation. If it fails, the installer stops before launching the tray controller; check the error and logs\installer.log.

The script does not disable Defender, Smart App Control, the firewall or execution policy globally. An organisation's policy may still prevent unsigned scripts or downloaded binaries from running.

## Tray controls

The notification-area icon provides Start Tunnel, Stop Tunnel, Restart Tunnel, Open Logs, Open Installation Folder and Exit.

The tunnel-client writes its structured log to %LOCALAPPDATA%\CodeIntelligenceStudio\logs\tunnel-client.ndjson. Tray and installer diagnostics are written alongside it. The runtime key is not logged by the installer or tray controller. The tunnel-client's own secret references and log redaction are used.

Only one local tray-controller instance runs per Windows logon session. Only one active tunnel-client stdio instance should use a given Tunnel ID. Do not start another copy manually with that ID.

## Connect ChatGPT

1. Keep the tray controller running on the Windows PC.
2. In ChatGPT, open Plugins/Apps → Add custom MCP server (labels vary by interface).
3. Choose Connection: Tunnel.
4. Select the tunnel if listed, or enter the same Tunnel ID used during installation.
5. Complete the ChatGPT-side authentication, risk acknowledgement and workspace permission steps.
6. Test with a safe read-only tool such as inspect_project.

OpenAI Platform tunnel permissions and ChatGPT workspace permissions are separate. The runtime principal needs Tunnels Read + Use. The relevant ChatGPT workspace must be associated with the tunnel and permit custom MCP apps. This installer cannot unlock account, plan, workspace-admin or regional service restrictions. Personal Free accounts may not expose custom MCP connection creation; verify the options in your own ChatGPT workspace before relying on this setup.

The tunnel is outbound-only. It does not publish the local MCP server or open inbound firewall ports. The Windows PC must remain powered on, connected to the internet, and running the tray controller for ChatGPT to call the tools.

## Credential handling and limitations

- The runtime key is encrypted with DPAPI for the current Windows user; another Windows account cannot decrypt it.
- The tunnel-client receives the key through CONTROL_PLANE_API_KEY in its process environment, never as a command argument.
- The configuration file contains only the env:CONTROL_PLANE_API_KEY reference.
- The project root is selected during setup and passed to the MCP server in its environment.
- Logs can contain local paths and operational information. Review them before sharing.
- The package uses stdio MCP transport. The tunnel-client forwards requests to this local process.
- The tray controller uses Windows process-tree termination to avoid leaving its stdio child running.

## Repair, update and removal

Run the installer again to repair/update the source and tunnel-client release. Re-enter the Tunnel ID and runtime key. The installer replaces only its own source, virtual environment, configuration and controller files under %LOCALAPPDATA%\CodeIntelligenceStudio.

To remove it:
1. Right-click the tray icon and choose Exit.
2. Delete Code Intelligence Studio Tunnel.lnk from the current user's Startup folder.
3. Delete the Code Intelligence Studio folder from the current user's Start Menu Programs folder.
4. Delete %LOCALAPPDATA%\CodeIntelligenceStudio.
5. Revoke the runtime API key in OpenAI Platform if no longer needed.
6. Remove the ChatGPT custom MCP app in ChatGPT settings if it should no longer be available.

Removal does not delete the selected project folder.

## Verification and CI

The GitHub Actions workflow parses the PowerShell installer on Windows, runs the existing Python unittest suite, and publishes the one-file installer as an Actions artifact. CI syntax and unit tests do not substitute for a real interactive Windows installation or a live OpenAI Tunnel/ChatGPT call. Those require valid credentials and an enabled ChatGPT workspace.
