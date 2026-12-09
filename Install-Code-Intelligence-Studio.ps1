#requires -Version 5.1
<#
One-file Windows 11 x64 installer for Code Intelligence Studio + OpenAI Secure MCP Tunnel.
The tray controller is embedded below and generated during installation.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$SourceBranch = 'feat/code-intelligence-cloud-installer'
$RepoArchive = "https://github.com/999-fl/ai-plugins/archive/refs/heads/$SourceBranch.zip"
$AppRoot = Join-Path $env:LOCALAPPDATA 'CodeIntelligenceStudio'
$LogRoot = Join-Path $AppRoot 'logs'
$TempRoot = Join-Path $env:TEMP ('CodeIntelligenceStudio-' + [guid]::NewGuid().ToString('N'))
$KeyFile = Join-Path $AppRoot 'runtime-key.dpapi'
$ConfigFile = Join-Path $AppRoot 'tunnel-client.yaml'
$TrayFile = Join-Path $AppRoot 'CodeIntelligence-Tray.ps1'
$InstallFile = Join-Path $AppRoot 'install.json'
$TunnelExe = Join-Path $AppRoot 'tunnel-client.exe'
$VenvPath = Join-Path $AppRoot '.venv'
$VenvPython = Join-Path $VenvPath 'Scripts\python.exe'
$ClientLog = Join-Path $LogRoot 'tunnel-client.ndjson'
$InstallerLog = Join-Path $LogRoot 'installer.log'
$apiKey = $null

function Show-Message {
    param([string]$Message, [string]$Title = 'Code Intelligence Studio', [string]$Kind = 'Information')
    $icon = [System.Windows.Forms.MessageBoxIcon]::Information
    if ($Kind -eq 'Error') { $icon = [System.Windows.Forms.MessageBoxIcon]::Error }
    if ($Kind -eq 'Warning') { $icon = [System.Windows.Forms.MessageBoxIcon]::Warning }
    [void][System.Windows.Forms.MessageBox]::Show($Message, $Title,
        [System.Windows.Forms.MessageBoxButtons]::OK, $icon)
}

function Write-InstallerLog {
    param([string]$Message)
    $safe = $Message
    if ($apiKey) { $safe = $safe.Replace($apiKey, '[REDACTED]') }
    $safe = [regex]::Replace($safe, '(?i)(sk-[A-Za-z0-9_-]{16,})', '[REDACTED]')
    $safe = [regex]::Replace($safe, '(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]{12,}', '$1[REDACTED]')
    if (Test-Path $LogRoot) { Add-Content -LiteralPath $InstallerLog -Value ('{0:u} {1}' -f (Get-Date), $safe) -Encoding UTF8 }
}

function Show-TextInput {
    param([string]$Title, [string]$Prompt, [bool]$Secret = $false)
    $form = New-Object System.Windows.Forms.Form
    $form.Text = $Title
    $form.Width = 610
    $form.Height = 190
    $form.StartPosition = 'CenterScreen'
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.MinimizeBox = $false
    $form.TopMost = $true
    $label = New-Object System.Windows.Forms.Label
    $label.Left = 14
    $label.Top = 14
    $label.Width = 565
    $label.Height = 42
    $label.Text = $Prompt
    $box = New-Object System.Windows.Forms.TextBox
    $box.Left = 14
    $box.Top = 62
    $box.Width = 565
    $box.UseSystemPasswordChar = $Secret
    $ok = New-Object System.Windows.Forms.Button
    $ok.Text = 'Continue'
    $ok.Left = 390
    $ok.Top = 104
    $ok.Width = 90
    $ok.DialogResult = [System.Windows.Forms.DialogResult]::OK
    $cancel = New-Object System.Windows.Forms.Button
    $cancel.Text = 'Cancel'
    $cancel.Left = 489
    $cancel.Top = 104
    $cancel.Width = 90
    $cancel.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
    $form.Controls.AddRange(@($label, $box, $ok, $cancel))
    $form.AcceptButton = $ok
    $form.CancelButton = $cancel
    try {
        if ($form.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { return $box.Text }
        return $null
    }
    finally { $box.Clear(); $form.Dispose() }
}

function Set-PrivateAcl {
    param([string]$Path, [bool]$Directory = $false)
    $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
    $systemSid = New-Object System.Security.Principal.SecurityIdentifier('S-1-5-18')
    if ($Directory) {
        $acl = New-Object System.Security.AccessControl.DirectorySecurity
        $inherit = [System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit
        $acl.SetAccessRuleProtection($true, $false)
        $acl.SetOwner($sid)
        $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid, [System.Security.AccessControl.FileSystemRights]::FullControl, $inherit, [System.Security.AccessControl.PropagationFlags]::None, [System.Security.AccessControl.AccessControlType]::Allow))
        $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($systemSid, [System.Security.AccessControl.FileSystemRights]::FullControl, $inherit, [System.Security.AccessControl.PropagationFlags]::None, [System.Security.AccessControl.AccessControlType]::Allow))
    }
    else {
        $acl = New-Object System.Security.AccessControl.FileSecurity
        $acl.SetAccessRuleProtection($true, $false)
        $acl.SetOwner($sid)
        $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid, [System.Security.AccessControl.FileSystemRights]::FullControl, [System.Security.AccessControl.AccessControlType]::Allow))
        $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($systemSid, [System.Security.AccessControl.FileSystemRights]::FullControl, [System.Security.AccessControl.AccessControlType]::Allow))
    }
    Set-Acl -LiteralPath $Path -AclObject $acl
}

function Find-Python311 {
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($version in @('3.14', '3.13', '3.12', '3.11')) {
            $candidate = & $launcher.Source "-$version" -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $candidate) {
                $path = ($candidate | Select-Object -First 1).Trim()
                if ($path -and (Test-Path -LiteralPath $path)) { return $path }
            }
        }
    }
    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($python) {
        $candidate = & $python.Source -c 'import sys; print(sys.executable if sys.version_info >= (3,11) else "")' 2>$null
        if ($LASTEXITCODE -eq 0 -and $candidate) {
            $path = ($candidate | Select-Object -First 1).Trim()
            if ($path -and (Test-Path -LiteralPath $path)) { return $path }
        }
    }
    return $null
}

function Quote-Yaml {
    param([string]$Value)
    return "'" + $Value.Replace("'", "''") + "'"
}

function New-Shortcut {
    param([string]$Path, [string]$Target, [string]$Arguments, [string]$WorkingDirectory)
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($Path)
    $shortcut.TargetPath = $Target
    $shortcut.Arguments = $Arguments
    $shortcut.WorkingDirectory = $WorkingDirectory
    $shortcut.WindowStyle = 7
    $shortcut.Description = 'Code Intelligence Studio Secure MCP Tunnel'
    $shortcut.Save()
}

function Invoke-Checked {
    param([string]$File, [string[]]$Arguments, [string]$Failure)
    $output = & $File @Arguments 2>&1
    $exitCode = $LASTEXITCODE
    if ($output) { $output | ForEach-Object { Write-InstallerLog ([string]$_) } }
    if ($exitCode -ne 0) { throw "$Failure (exit code $exitCode). See $InstallerLog" }
}

try {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $osVersion = [Environment]::OSVersion.Version
    if ($env:OS -ne 'Windows_NT' -or [Environment]::Is64BitOperatingSystem -ne $true -or $osVersion.Build -lt 22000) {
        throw 'This installer requires 64-bit Windows 11 (build 22000) or later.'
    }

    New-Item -ItemType Directory -Force -Path $AppRoot, $LogRoot, $TempRoot | Out-Null
    Set-PrivateAcl -Path $AppRoot -Directory $true
    Set-PrivateAcl -Path $LogRoot -Directory $true
    Write-InstallerLog 'Installer started.'

    while ($true) {
        $tunnelId = Show-TextInput -Title 'OpenAI Secure MCP Tunnel' -Prompt 'Enter your existing Tunnel ID from OpenAI Platform.'
        if ($null -eq $tunnelId) { return }
        $tunnelId = $tunnelId.Trim()
        if ($tunnelId -match '^tunnel_(?:[a-z0-9]{32}|[a-z0-9]{4}_[a-z0-9]{32})$') { break }
        Show-Message 'Tunnel ID format is invalid. Copy the complete lowercase tunnel_ ID from OpenAI Platform and try again.' 'Invalid Tunnel ID' 'Warning'
    }

    while ($true) {
        $apiKey = Show-TextInput -Title 'OpenAI runtime API key' -Prompt 'Paste a Runtime API key with Tunnels Read + Use permission. Do NOT use an admin key. The entry is masked and stored using Windows DPAPI.' -Secret $true
        if ($null -eq $apiKey) { return }
        $apiKey = $apiKey.Trim()
        if ($apiKey.Length -ge 20 -and $apiKey -notmatch '\s') { break }
        $apiKey = $null
        Show-Message 'The runtime API key is empty or contains whitespace. Paste the complete key again.' 'Invalid runtime key' 'Warning'
    }

    $folderDialog = New-Object System.Windows.Forms.FolderBrowserDialog
    $folderDialog.Description = 'Choose the source-code project folder Code Intelligence Studio may inspect.'
    $folderDialog.ShowNewFolderButton = $true
    $folderDialog.SelectedPath = [Environment]::GetFolderPath('MyDocuments')
    try {
        if ($folderDialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { return }
        $projectRoot = (Resolve-Path -LiteralPath $folderDialog.SelectedPath).Path
    }
    finally { $folderDialog.Dispose() }

    $pythonExe = Find-Python311
    if (-not $pythonExe) {
        $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
        if (-not $winget) {
            Show-Message 'Python 3.11+ is required. winget was not found. Install Python from https://www.python.org/downloads/windows/ and rerun this installer.' 'Python prerequisite' 'Warning'
            return
        }
        Write-Host 'Installing Python 3.13 for the current Windows user...'
        $installOutput = & $winget.Source install --id Python.Python.3.13 --exact --scope user --silent --accept-package-agreements --accept-source-agreements 2>&1
        $installCode = $LASTEXITCODE
        $installOutput | ForEach-Object { Write-InstallerLog ([string]$_) }
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
        $pythonExe = Find-Python311
        if (-not $pythonExe) { throw "Python installation did not produce a usable Python 3.11+ interpreter (winget exit code $installCode). Install Python manually and rerun." }
    }

    Write-Host 'Downloading Code Intelligence Studio source...'
    $sourceZip = Join-Path $TempRoot 'ai-plugins.zip'
    Invoke-WebRequest -Uri $RepoArchive -OutFile $sourceZip -UseBasicParsing -TimeoutSec 180
    $sourceExtract = Join-Path $TempRoot 'repo'
    Expand-Archive -LiteralPath $sourceZip -DestinationPath $sourceExtract -Force
    $packageRoot = Get-ChildItem -LiteralPath $sourceExtract -Directory | ForEach-Object {
        Join-Path $_.FullName 'Code Intelligence Studio'
    } | Where-Object { Test-Path (Join-Path $_ 'pyproject.toml') } | Select-Object -First 1
    if (-not $packageRoot) { throw 'The repository archive did not contain Code Intelligence Studio/pyproject.toml.' }

    $sourceNext = Join-Path $AppRoot 'source.next'
    $sourceCurrent = Join-Path $AppRoot 'source'
    $sourceBackup = Join-Path $AppRoot 'source.previous'
    if (Test-Path $sourceNext) { Remove-Item -LiteralPath $sourceNext -Recurse -Force }
    New-Item -ItemType Directory -Path $sourceNext -Force | Out-Null
    Copy-Item -Path (Join-Path $packageRoot '*') -Destination $sourceNext -Recurse -Force
    if (Test-Path $sourceBackup) { Remove-Item -LiteralPath $sourceBackup -Recurse -Force }
    if (Test-Path $sourceCurrent) { Move-Item -LiteralPath $sourceCurrent -Destination $sourceBackup }
    try { Move-Item -LiteralPath $sourceNext -Destination $sourceCurrent }
    catch {
        if ((Test-Path $sourceBackup) -and -not (Test-Path $sourceCurrent)) { Move-Item -LiteralPath $sourceBackup -Destination $sourceCurrent }
        throw
    }

    if (-not (Test-Path $VenvPython)) {
        Invoke-Checked -File $pythonExe -Arguments @('-m', 'venv', $VenvPath) -Failure 'Could not create the Python virtual environment'
    }
    Invoke-Checked -File $VenvPython -Arguments @('-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools>=68') -Failure 'Could not prepare the Python package builder'
    Invoke-Checked -File $VenvPython -Arguments @('-m', 'pip', 'install', '--force-reinstall', '--no-deps', '--no-build-isolation', $sourceCurrent) -Failure 'Could not install Code Intelligence Studio'
    Invoke-Checked -File $VenvPython -Arguments @('-c', 'import code_intelligence_mcp; import code_intelligence_mcp.server; print(code_intelligence_mcp.__version__)') -Failure 'The MCP package import check failed'

    Write-Host 'Downloading the official OpenAI tunnel-client release...'
    $release = Invoke-RestMethod -Uri 'https://api.github.com/repos/openai/tunnel-client/releases/latest' -Headers @{ 'Accept' = 'application/vnd.github+json'; 'User-Agent' = 'CodeIntelligenceStudioInstaller' } -TimeoutSec 60
    $asset = $release.assets | Where-Object { $_.name -match '^tunnel-client-v[^/]+-windows-amd64\.zip$' } | Select-Object -First 1
    if (-not $asset) { throw "Latest tunnel-client release ($($release.tag_name)) has no Windows amd64 CLI ZIP asset." }
    if ($asset.digest -notmatch '^sha256:([0-9a-fA-F]{64})$') { throw 'GitHub did not publish a SHA-256 digest; refusing an unverifiable tunnel-client download.' }
    $expectedHash = $Matches[1].ToLowerInvariant()
    $tunnelZip = Join-Path $TempRoot 'tunnel-client.zip'
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $tunnelZip -UseBasicParsing -TimeoutSec 180
    $actualHash = (Get-FileHash -LiteralPath $tunnelZip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) { throw 'The tunnel-client SHA-256 check failed. The archive will not be installed.' }
    $tunnelExtract = Join-Path $TempRoot 'tunnel-client'
    Expand-Archive -LiteralPath $tunnelZip -DestinationPath $tunnelExtract -Force
    $tunnelBinary = Get-ChildItem -LiteralPath $tunnelExtract -Filter 'tunnel-client.exe' -File -Recurse | Select-Object -First 1
    if (-not $tunnelBinary) { throw 'The verified ZIP did not contain tunnel-client.exe.' }
    Copy-Item -LiteralPath $tunnelBinary.FullName -Destination $TunnelExe -Force

    $mcpCommand = '"' + $VenvPython.Replace('\', '/') + '" -m code_intelligence_mcp'
    $config = @(
        'config_version: 1'
        'control_plane:'
        "  tunnel_id: $(Quote-Yaml $tunnelId)"
        '  api_key: env:CONTROL_PLANE_API_KEY'
        'log:'
        '  level: info'
        '  format: json'
        "  file: $(Quote-Yaml $ClientLog.Replace('\', '/'))"
        'health:'
        '  listen_addr: 127.0.0.1:0'
        'mcp:'
        '  commands:'
        '    - channel: main'
        "      command: $(Quote-Yaml $mcpCommand)"
        ''
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $ConfigFile -Value $config -Encoding UTF8

    # DPAPI current-user encryption. No cleartext credential is written to disk or passed in argv.
    $secureKey = ConvertTo-SecureString -String $apiKey -AsPlainText -Force
    $encryptedKey = ConvertFrom-SecureString -SecureString $secureKey
    Set-Content -LiteralPath $KeyFile -Value $encryptedKey -Encoding ASCII
    Set-PrivateAcl -Path $KeyFile
    $secureKey.Dispose()
    $secureKey = $null

    $env:CONTROL_PLANE_API_KEY = $apiKey
    $env:CODE_INTELLIGENCE_PROJECT_ROOT = $projectRoot
    $env:TUNNEL_CLIENT_CONFIG = $ConfigFile
    try {
        $doctorOutput = & $TunnelExe doctor --explain 2>&1
        $doctorCode = $LASTEXITCODE
        foreach ($line in $doctorOutput) { Write-InstallerLog ([string]$line) }
    }
    finally {
        Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
        Remove-Item Env:CODE_INTELLIGENCE_PROJECT_ROOT -ErrorAction SilentlyContinue
        Remove-Item Env:TUNNEL_CLIENT_CONFIG -ErrorAction SilentlyContinue
    }
    if ($doctorCode -ne 0) {
        Remove-Item -LiteralPath $KeyFile -Force -ErrorAction SilentlyContinue
        throw "OpenAI tunnel-client doctor failed (exit code $doctorCode). Check the Tunnel ID and Tunnels Read + Use permission. The tray controller was not started."
    }

    [ordered]@{
        app_version = '0.7.4'
        tunnel_client_version = [string]$release.tag_name
        tunnel_id = $tunnelId
        project_root = $projectRoot
        python_executable = $VenvPython
        config_file = $ConfigFile
        installed_utc = [DateTime]::UtcNow.ToString('o')
    } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $InstallFile -Encoding UTF8

    $traySource = @'
# Tray controller generated by Install-Code-Intelligence-Studio.ps1.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$script:AppRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:Install = Get-Content -LiteralPath (Join-Path $script:AppRoot 'install.json') -Raw | ConvertFrom-Json
$script:ConfigFile = [string]$script:Install.config_file
$script:ProjectRoot = [string]$script:Install.project_root
$script:TunnelExe = Join-Path $script:AppRoot 'tunnel-client.exe'
$script:KeyFile = Join-Path $script:AppRoot 'runtime-key.dpapi'
$script:ClientLog = Join-Path $script:AppRoot 'logs\tunnel-client.ndjson'
$script:TrayLog = Join-Path $script:AppRoot 'logs\tray.log'
$script:ApiKey = $null
$script:Process = $null
$script:ExpectedStop = $false
$script:Mutex = New-Object System.Threading.Mutex($false, 'Local\CodeIntelligenceStudioTray')
$created = $false
try { $created = $script:Mutex.WaitOne(0, $false) } catch { $created = $false }
if (-not $created) { exit 0 }

function Write-TrayLog([string]$Message) {
    $safe = $Message
    if ($script:ApiKey) { $safe = $safe.Replace($script:ApiKey, '[REDACTED]') }
    $safe = [regex]::Replace($safe, '(?i)(sk-[A-Za-z0-9_-]{16,})', '[REDACTED]')
    Add-Content -LiteralPath $script:TrayLog -Value ('{0:u} {1}' -f (Get-Date), $safe) -Encoding UTF8
}
function Get-PlainSecret {
    $encrypted = (Get-Content -LiteralPath $script:KeyFile -Raw).Trim()
    $secure = ConvertTo-SecureString -String $encrypted
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr); $secure.Dispose() }
}
function Update-Status([string]$Status) {
    if (-not $script:Notify) { return }
    $script:Notify.Text = 'Code Intelligence Studio - ' + $Status
    if ($script:Notify.Text.Length -gt 63) { $script:Notify.Text = $script:Notify.Text.Substring(0, 63) }
}
function Start-Tunnel {
    if ($script:Process) {
        try { $script:Process.Refresh(); if (-not $script:Process.HasExited) { Update-Status 'Running'; return } } catch {}
        $script:Process = $null
    }
    $script:ExpectedStop = $false
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $script:TunnelExe
    $psi.Arguments = 'run'
    $psi.WorkingDirectory = $script:AppRoot
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.EnvironmentVariables['CONTROL_PLANE_API_KEY'] = $script:ApiKey
    $psi.EnvironmentVariables['TUNNEL_CLIENT_CONFIG'] = $script:ConfigFile
    $psi.EnvironmentVariables['CODE_INTELLIGENCE_PROJECT_ROOT'] = $script:ProjectRoot
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo = $psi
    if (-not $p.Start()) { throw 'Windows could not start tunnel-client.exe.' }
    $script:Process = $p
    Update-Status 'Running'
    Write-TrayLog ('Tunnel started; PID ' + $p.Id)
}
function Stop-Tunnel {
    $script:ExpectedStop = $true
    if ($script:Process) {
        try {
            $script:Process.Refresh()
            if (-not $script:Process.HasExited) {
                & taskkill.exe /PID $script:Process.Id /T /F 2>$null | Out-Null
                [void]$script:Process.WaitForExit(8000)
                Write-TrayLog ('Tunnel stopped; PID ' + $script:Process.Id)
            }
        } catch { Write-TrayLog ('Stop reported: ' + $_.Exception.GetType().Name) }
        try { $script:Process.Dispose() } catch {}
        $script:Process = $null
    }
    Update-Status 'Stopped'
}
try {
    $script:ApiKey = Get-PlainSecret
    $script:Notify = New-Object System.Windows.Forms.NotifyIcon
    $script:Notify.Icon = [System.Drawing.SystemIcons]::Application
    $script:Notify.Visible = $true
    $script:Notify.Text = 'Code Intelligence Studio - Starting'
    $menu = New-Object System.Windows.Forms.ContextMenuStrip
    $startItem = $menu.Items.Add('Start Tunnel')
    $stopItem = $menu.Items.Add('Stop Tunnel')
    $restartItem = $menu.Items.Add('Restart Tunnel')
    [void]$menu.Items.Add('-')
    $logsItem = $menu.Items.Add('Open Logs')
    $folderItem = $menu.Items.Add('Open Installation Folder')
    [void]$menu.Items.Add('-')
    $exitItem = $menu.Items.Add('Exit')
    $script:Notify.ContextMenuStrip = $menu
    $startItem.Add_Click({ try { Start-Tunnel } catch { Write-TrayLog ('Start failed: ' + $_.Exception.GetType().Name); [void][System.Windows.Forms.MessageBox]::Show('Could not start the tunnel. Check the logs.', 'Code Intelligence Studio', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Error) } })
    $stopItem.Add_Click({ Stop-Tunnel })
    $restartItem.Add_Click({ Stop-Tunnel; Start-Sleep -Milliseconds 500; try { Start-Tunnel } catch { Write-TrayLog ('Restart failed: ' + $_.Exception.GetType().Name) } })
    $logsItem.Add_Click({ Start-Process -FilePath 'explorer.exe' -ArgumentList (Join-Path $script:AppRoot 'logs') })
    $folderItem.Add_Click({ Start-Process -FilePath 'explorer.exe' -ArgumentList $script:AppRoot })
    $exitItem.Add_Click({
        Stop-Tunnel
        $script:Notify.Visible = $false
        $script:Notify.Dispose()
        $menu.Dispose()
        [System.Windows.Forms.Application]::Exit()
    })
    $timer = New-Object System.Windows.Forms.Timer
    $timer.Interval = 3000
    $timer.Add_Tick({
        if ($script:Process) {
            try {
                $script:Process.Refresh()
                if ($script:Process.HasExited) {
                    $exitCode = $script:Process.ExitCode
                    $script:Process.Dispose()
                    $script:Process = $null
                    Update-Status 'Stopped unexpectedly'
                    if (-not $script:ExpectedStop) {
                        $script:Notify.BalloonTipTitle = 'Code Intelligence Studio'
                        $script:Notify.BalloonTipText = 'The tunnel process exited. Open Logs or choose Restart Tunnel.'
                        $script:Notify.BalloonTipIcon = [System.Windows.Forms.ToolTipIcon]::Warning
                        $script:Notify.ShowBalloonTip(5000)
                        Write-TrayLog ('Tunnel exited unexpectedly; exit code ' + $exitCode)
                    }
                }
            } catch { Write-TrayLog ('Process monitor reported: ' + $_.Exception.GetType().Name) }
        }
    })
    $timer.Start()
    Start-Tunnel
    [System.Windows.Forms.Application]::Run()
}
catch {
    Write-TrayLog ('Tray controller failed: ' + $_.Exception.GetType().Name)
    [void][System.Windows.Forms.MessageBox]::Show('The tray controller could not start. Open the installation logs.', 'Code Intelligence Studio', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Error)
}
finally {
    Stop-Tunnel
    if ($timer) { $timer.Stop(); $timer.Dispose() }
    if ($script:Notify) { $script:Notify.Visible = $false; $script:Notify.Dispose() }
    $script:ApiKey = $null
    try { $script:Mutex.ReleaseMutex() } catch {}
    $script:Mutex.Dispose()
}
'@
    Set-Content -LiteralPath $TrayFile -Value $traySource -Encoding UTF8
    Set-PrivateAcl -Path $TrayFile

    $startupFolder = [Environment]::GetFolderPath('Startup')
    $startMenuFolder = Join-Path ([Environment]::GetFolderPath('Programs')) 'Code Intelligence Studio'
    New-Item -ItemType Directory -Force -Path $startMenuFolder | Out-Null
    $powershellExe = (Get-Command powershell.exe).Source
    $trayArgs = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $TrayFile + '"'
    New-Shortcut -Path (Join-Path $startupFolder 'Code Intelligence Studio Tunnel.lnk') -Target $powershellExe -Arguments $trayArgs -WorkingDirectory $AppRoot
    New-Shortcut -Path (Join-Path $startMenuFolder 'Code Intelligence Studio.lnk') -Target $powershellExe -Arguments $trayArgs -WorkingDirectory $AppRoot

    if (Test-Path $sourceBackup) { Remove-Item -LiteralPath $sourceBackup -Recurse -Force }
    Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue
    $apiKey = $null
    Start-Process -FilePath $powershellExe -WindowStyle Hidden -ArgumentList $trayArgs

    $nl = [Environment]::NewLine
    $finish = @(
        'Installation finished. The tray controller was launched and is configured to start at sign-in.'
        ''
        'Next, configure ChatGPT manually:'
        '1. Open ChatGPT Plugins/Apps and choose Add custom MCP server.'
        '2. Choose Connection: Tunnel.'
        '3. Select or paste this Tunnel ID: ' + $tunnelId
        '4. Complete workspace authentication/permission prompts and create the app.'
        '5. Test a read-only tool such as inspect_project.'
        ''
        'ChatGPT account and workspace restrictions still apply. The local tunnel cannot enable custom MCP access on an account that does not offer it.'
        'The Windows PC must remain powered on and connected while ChatGPT uses the tools.'
        ''
        'Logs: ' + $LogRoot
        'Install folder: ' + $AppRoot
    ) -join $nl
    Show-Message $finish
    Write-InstallerLog 'Installation completed; tray controller launch requested.'
}
catch {
    Write-InstallerLog ('INSTALLATION FAILED: ' + $_.Exception.Message)
    Show-Message ($_.Exception.Message + [Environment]::NewLine + 'See installer log if the log folder was created.') 'Installation failed' 'Error'
}
finally {
    Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:CODE_INTELLIGENCE_PROJECT_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:TUNNEL_CLIENT_CONFIG -ErrorAction SilentlyContinue
    $apiKey = $null
    if (Test-Path $TempRoot) { Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue }
}
) { break }
        Show-Message 'Tunnel ID format is invalid. Copy the complete lowercase tunnel_ ID from OpenAI Platform and try again.' 'Invalid Tunnel ID' 'Warning'
    }

    while ($true) {
        $apiKey = Show-TextInput -Title 'OpenAI runtime API key' -Prompt 'Paste a Runtime API key with Tunnels Read + Use permission. Do NOT use an admin key. The entry is masked and stored using Windows DPAPI.' -Secret $true
        if ($null -eq $apiKey) { return }
        $apiKey = $apiKey.Trim()
        if ($apiKey.Length -ge 20 -and $apiKey -notmatch '\s') { break }
        $apiKey = $null
        Show-Message 'The runtime API key is empty or contains whitespace. Paste the complete key again.' 'Invalid runtime key' 'Warning'
    }

    $folderDialog = New-Object System.Windows.Forms.FolderBrowserDialog
    $folderDialog.Description = 'Choose the source-code project folder Code Intelligence Studio may inspect.'
    $folderDialog.ShowNewFolderButton = $true
    $folderDialog.SelectedPath = [Environment]::GetFolderPath('MyDocuments')
    try {
        if ($folderDialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { return }
        $projectRoot = (Resolve-Path -LiteralPath $folderDialog.SelectedPath).Path
    }
    finally { $folderDialog.Dispose() }

    $pythonExe = Find-Python311
    if (-not $pythonExe) {
        $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
        if (-not $winget) {
            Show-Message 'Python 3.11+ is required. winget was not found. Install Python from https://www.python.org/downloads/windows/ and rerun this installer.' 'Python prerequisite' 'Warning'
            return
        }
        Write-Host 'Installing Python 3.13 for the current Windows user...'
        $installOutput = & $winget.Source install --id Python.Python.3.13 --exact --scope user --silent --accept-package-agreements --accept-source-agreements 2>&1
        $installCode = $LASTEXITCODE
        $installOutput | ForEach-Object { Write-InstallerLog ([string]$_) }
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
        $pythonExe = Find-Python311
        if (-not $pythonExe) { throw "Python installation did not produce a usable Python 3.11+ interpreter (winget exit code $installCode). Install Python manually and rerun." }
    }

    Write-Host 'Downloading Code Intelligence Studio source...'
    $sourceZip = Join-Path $TempRoot 'ai-plugins.zip'
    Invoke-WebRequest -Uri $RepoArchive -OutFile $sourceZip -UseBasicParsing -TimeoutSec 180
    $sourceExtract = Join-Path $TempRoot 'repo'
    Expand-Archive -LiteralPath $sourceZip -DestinationPath $sourceExtract -Force
    $packageRoot = Get-ChildItem -LiteralPath $sourceExtract -Directory | ForEach-Object {
        Join-Path $_.FullName 'Code Intelligence Studio'
    } | Where-Object { Test-Path (Join-Path $_ 'pyproject.toml') } | Select-Object -First 1
    if (-not $packageRoot) { throw 'The repository archive did not contain Code Intelligence Studio/pyproject.toml.' }

    $sourceNext = Join-Path $AppRoot 'source.next'
    $sourceCurrent = Join-Path $AppRoot 'source'
    $sourceBackup = Join-Path $AppRoot 'source.previous'
    if (Test-Path $sourceNext) { Remove-Item -LiteralPath $sourceNext -Recurse -Force }
    New-Item -ItemType Directory -Path $sourceNext -Force | Out-Null
    Copy-Item -Path (Join-Path $packageRoot '*') -Destination $sourceNext -Recurse -Force
    if (Test-Path $sourceBackup) { Remove-Item -LiteralPath $sourceBackup -Recurse -Force }
    if (Test-Path $sourceCurrent) { Move-Item -LiteralPath $sourceCurrent -Destination $sourceBackup }
    try { Move-Item -LiteralPath $sourceNext -Destination $sourceCurrent }
    catch {
        if ((Test-Path $sourceBackup) -and -not (Test-Path $sourceCurrent)) { Move-Item -LiteralPath $sourceBackup -Destination $sourceCurrent }
        throw
    }

    if (-not (Test-Path $VenvPython)) {
        Invoke-Checked -File $pythonExe -Arguments @('-m', 'venv', $VenvPath) -Failure 'Could not create the Python virtual environment'
    }
    Invoke-Checked -File $VenvPython -Arguments @('-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools>=68') -Failure 'Could not prepare the Python package builder'
    Invoke-Checked -File $VenvPython -Arguments @('-m', 'pip', 'install', '--force-reinstall', '--no-deps', '--no-build-isolation', $sourceCurrent) -Failure 'Could not install Code Intelligence Studio'
    Invoke-Checked -File $VenvPython -Arguments @('-c', 'import code_intelligence_mcp; import code_intelligence_mcp.server; print(code_intelligence_mcp.__version__)') -Failure 'The MCP package import check failed'

    Write-Host 'Downloading the official OpenAI tunnel-client release...'
    $release = Invoke-RestMethod -Uri 'https://api.github.com/repos/openai/tunnel-client/releases/latest' -Headers @{ 'Accept' = 'application/vnd.github+json'; 'User-Agent' = 'CodeIntelligenceStudioInstaller' } -TimeoutSec 60
    $asset = $release.assets | Where-Object { $_.name -match '^tunnel-client-v[^/]+-windows-amd64\.zip$' } | Select-Object -First 1
    if (-not $asset) { throw "Latest tunnel-client release ($($release.tag_name)) has no Windows amd64 CLI ZIP asset." }
    if ($asset.digest -notmatch '^sha256:([0-9a-fA-F]{64})$') { throw 'GitHub did not publish a SHA-256 digest; refusing an unverifiable tunnel-client download.' }
    $expectedHash = $Matches[1].ToLowerInvariant()
    $tunnelZip = Join-Path $TempRoot 'tunnel-client.zip'
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $tunnelZip -UseBasicParsing -TimeoutSec 180
    $actualHash = (Get-FileHash -LiteralPath $tunnelZip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) { throw 'The tunnel-client SHA-256 check failed. The archive will not be installed.' }
    $tunnelExtract = Join-Path $TempRoot 'tunnel-client'
    Expand-Archive -LiteralPath $tunnelZip -DestinationPath $tunnelExtract -Force
    $tunnelBinary = Get-ChildItem -LiteralPath $tunnelExtract -Filter 'tunnel-client.exe' -File -Recurse | Select-Object -First 1
    if (-not $tunnelBinary) { throw 'The verified ZIP did not contain tunnel-client.exe.' }
    Copy-Item -LiteralPath $tunnelBinary.FullName -Destination $TunnelExe -Force

    $mcpCommand = '"' + $VenvPython.Replace('\', '/') + '" -m code_intelligence_mcp'
    $config = @(
        'config_version: 1'
        'control_plane:'
        "  tunnel_id: $(Quote-Yaml $tunnelId)"
        '  api_key: env:CONTROL_PLANE_API_KEY'
        'log:'
        '  level: info'
        '  format: json'
        "  file: $(Quote-Yaml $ClientLog.Replace('\', '/'))"
        'mcp:'
        '  commands:'
        '    - channel: main'
        "      command: $(Quote-Yaml $mcpCommand)"
        ''
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $ConfigFile -Value $config -Encoding UTF8

    # DPAPI current-user encryption. No cleartext credential is written to disk or passed in argv.
    $secureKey = ConvertTo-SecureString -String $apiKey -AsPlainText -Force
    $encryptedKey = ConvertFrom-SecureString -SecureString $secureKey
    Set-Content -LiteralPath $KeyFile -Value $encryptedKey -Encoding ASCII
    Set-PrivateAcl -Path $KeyFile
    $secureKey.Dispose()
    $secureKey = $null

    $env:CONTROL_PLANE_API_KEY = $apiKey
    $env:CODE_INTELLIGENCE_PROJECT_ROOT = $projectRoot
    $env:TUNNEL_CLIENT_CONFIG = $ConfigFile
    try {
        $doctorOutput = & $TunnelExe doctor --explain 2>&1
        $doctorCode = $LASTEXITCODE
        foreach ($line in $doctorOutput) { Write-InstallerLog ([string]$line) }
    }
    finally {
        Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
        Remove-Item Env:CODE_INTELLIGENCE_PROJECT_ROOT -ErrorAction SilentlyContinue
        Remove-Item Env:TUNNEL_CLIENT_CONFIG -ErrorAction SilentlyContinue
    }
    if ($doctorCode -ne 0) {
        Remove-Item -LiteralPath $KeyFile -Force -ErrorAction SilentlyContinue
        throw "OpenAI tunnel-client doctor failed (exit code $doctorCode). Check the Tunnel ID and Tunnels Read + Use permission. The tray controller was not started."
    }

    [ordered]@{
        app_version = '0.7.4'
        tunnel_client_version = [string]$release.tag_name
        tunnel_id = $tunnelId
        project_root = $projectRoot
        python_executable = $VenvPython
        config_file = $ConfigFile
        installed_utc = [DateTime]::UtcNow.ToString('o')
    } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $InstallFile -Encoding UTF8

    $traySource = @'
# Tray controller generated by Install-Code-Intelligence-Studio.ps1.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$script:AppRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:Install = Get-Content -LiteralPath (Join-Path $script:AppRoot 'install.json') -Raw | ConvertFrom-Json
$script:ConfigFile = [string]$script:Install.config_file
$script:ProjectRoot = [string]$script:Install.project_root
$script:TunnelExe = Join-Path $script:AppRoot 'tunnel-client.exe'
$script:KeyFile = Join-Path $script:AppRoot 'runtime-key.dpapi'
$script:ClientLog = Join-Path $script:AppRoot 'logs\tunnel-client.ndjson'
$script:TrayLog = Join-Path $script:AppRoot 'logs\tray.log'
$script:ApiKey = $null
$script:Process = $null
$script:ExpectedStop = $false
$script:Mutex = New-Object System.Threading.Mutex($false, 'Local\CodeIntelligenceStudioTray')
$created = $false
try { $created = $script:Mutex.WaitOne(0, $false) } catch { $created = $false }
if (-not $created) { exit 0 }

function Write-TrayLog([string]$Message) {
    $safe = $Message
    if ($script:ApiKey) { $safe = $safe.Replace($script:ApiKey, '[REDACTED]') }
    $safe = [regex]::Replace($safe, '(?i)(sk-[A-Za-z0-9_-]{16,})', '[REDACTED]')
    Add-Content -LiteralPath $script:TrayLog -Value ('{0:u} {1}' -f (Get-Date), $safe) -Encoding UTF8
}
function Get-PlainSecret {
    $encrypted = (Get-Content -LiteralPath $script:KeyFile -Raw).Trim()
    $secure = ConvertTo-SecureString -String $encrypted
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr); $secure.Dispose() }
}
function Update-Status([string]$Status) {
    if (-not $script:Notify) { return }
    $script:Notify.Text = 'Code Intelligence Studio - ' + $Status
    if ($script:Notify.Text.Length -gt 63) { $script:Notify.Text = $script:Notify.Text.Substring(0, 63) }
}
function Start-Tunnel {
    if ($script:Process) {
        try { $script:Process.Refresh(); if (-not $script:Process.HasExited) { Update-Status 'Running'; return } } catch {}
        $script:Process = $null
    }
    $script:ExpectedStop = $false
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $script:TunnelExe
    $psi.Arguments = 'run'
    $psi.WorkingDirectory = $script:AppRoot
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.EnvironmentVariables['CONTROL_PLANE_API_KEY'] = $script:ApiKey
    $psi.EnvironmentVariables['TUNNEL_CLIENT_CONFIG'] = $script:ConfigFile
    $psi.EnvironmentVariables['CODE_INTELLIGENCE_PROJECT_ROOT'] = $script:ProjectRoot
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo = $psi
    if (-not $p.Start()) { throw 'Windows could not start tunnel-client.exe.' }
    $script:Process = $p
    Update-Status 'Running'
    Write-TrayLog ('Tunnel started; PID ' + $p.Id)
}
function Stop-Tunnel {
    $script:ExpectedStop = $true
    if ($script:Process) {
        try {
            $script:Process.Refresh()
            if (-not $script:Process.HasExited) {
                & taskkill.exe /PID $script:Process.Id /T /F 2>$null | Out-Null
                [void]$script:Process.WaitForExit(8000)
                Write-TrayLog ('Tunnel stopped; PID ' + $script:Process.Id)
            }
        } catch { Write-TrayLog ('Stop reported: ' + $_.Exception.GetType().Name) }
        try { $script:Process.Dispose() } catch {}
        $script:Process = $null
    }
    Update-Status 'Stopped'
}
try {
    $script:ApiKey = Get-PlainSecret
    $script:Notify = New-Object System.Windows.Forms.NotifyIcon
    $script:Notify.Icon = [System.Drawing.SystemIcons]::Application
    $script:Notify.Visible = $true
    $script:Notify.Text = 'Code Intelligence Studio - Starting'
    $menu = New-Object System.Windows.Forms.ContextMenuStrip
    $startItem = $menu.Items.Add('Start Tunnel')
    $stopItem = $menu.Items.Add('Stop Tunnel')
    $restartItem = $menu.Items.Add('Restart Tunnel')
    [void]$menu.Items.Add('-')
    $logsItem = $menu.Items.Add('Open Logs')
    $folderItem = $menu.Items.Add('Open Installation Folder')
    [void]$menu.Items.Add('-')
    $exitItem = $menu.Items.Add('Exit')
    $script:Notify.ContextMenuStrip = $menu
    $startItem.Add_Click({ try { Start-Tunnel } catch { Write-TrayLog ('Start failed: ' + $_.Exception.GetType().Name); [void][System.Windows.Forms.MessageBox]::Show('Could not start the tunnel. Check the logs.', 'Code Intelligence Studio', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Error) } })
    $stopItem.Add_Click({ Stop-Tunnel })
    $restartItem.Add_Click({ Stop-Tunnel; Start-Sleep -Milliseconds 500; try { Start-Tunnel } catch { Write-TrayLog ('Restart failed: ' + $_.Exception.GetType().Name) } })
    $logsItem.Add_Click({ Start-Process -FilePath 'explorer.exe' -ArgumentList (Join-Path $script:AppRoot 'logs') })
    $folderItem.Add_Click({ Start-Process -FilePath 'explorer.exe' -ArgumentList $script:AppRoot })
    $exitItem.Add_Click({
        Stop-Tunnel
        $script:Notify.Visible = $false
        $script:Notify.Dispose()
        $menu.Dispose()
        [System.Windows.Forms.Application]::Exit()
    })
    $timer = New-Object System.Windows.Forms.Timer
    $timer.Interval = 3000
    $timer.Add_Tick({
        if ($script:Process) {
            try {
                $script:Process.Refresh()
                if ($script:Process.HasExited) {
                    $exitCode = $script:Process.ExitCode
                    $script:Process.Dispose()
                    $script:Process = $null
                    Update-Status 'Stopped unexpectedly'
                    if (-not $script:ExpectedStop) {
                        $script:Notify.BalloonTipTitle = 'Code Intelligence Studio'
                        $script:Notify.BalloonTipText = 'The tunnel process exited. Open Logs or choose Restart Tunnel.'
                        $script:Notify.BalloonTipIcon = [System.Windows.Forms.ToolTipIcon]::Warning
                        $script:Notify.ShowBalloonTip(5000)
                        Write-TrayLog ('Tunnel exited unexpectedly; exit code ' + $exitCode)
                    }
                }
            } catch { Write-TrayLog ('Process monitor reported: ' + $_.Exception.GetType().Name) }
        }
    })
    $timer.Start()
    Start-Tunnel
    [System.Windows.Forms.Application]::Run()
}
catch {
    Write-TrayLog ('Tray controller failed: ' + $_.Exception.GetType().Name)
    [void][System.Windows.Forms.MessageBox]::Show('The tray controller could not start. Open the installation logs.', 'Code Intelligence Studio', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Error)
}
finally {
    Stop-Tunnel
    if ($timer) { $timer.Stop(); $timer.Dispose() }
    if ($script:Notify) { $script:Notify.Visible = $false; $script:Notify.Dispose() }
    $script:ApiKey = $null
    try { $script:Mutex.ReleaseMutex() } catch {}
    $script:Mutex.Dispose()
}
'@
    Set-Content -LiteralPath $TrayFile -Value $traySource -Encoding UTF8
    Set-PrivateAcl -Path $TrayFile

    $startupFolder = [Environment]::GetFolderPath('Startup')
    $startMenuFolder = Join-Path ([Environment]::GetFolderPath('Programs')) 'Code Intelligence Studio'
    New-Item -ItemType Directory -Force -Path $startMenuFolder | Out-Null
    $powershellExe = (Get-Command powershell.exe).Source
    $trayArgs = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $TrayFile + '"'
    New-Shortcut -Path (Join-Path $startupFolder 'Code Intelligence Studio Tunnel.lnk') -Target $powershellExe -Arguments $trayArgs -WorkingDirectory $AppRoot
    New-Shortcut -Path (Join-Path $startMenuFolder 'Code Intelligence Studio.lnk') -Target $powershellExe -Arguments $trayArgs -WorkingDirectory $AppRoot

    if (Test-Path $sourceBackup) { Remove-Item -LiteralPath $sourceBackup -Recurse -Force }
    Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue
    $apiKey = $null
    Start-Process -FilePath $powershellExe -WindowStyle Hidden -ArgumentList $trayArgs

    $nl = [Environment]::NewLine
    $finish = @(
        'Installation finished. The tray controller was launched and is configured to start at sign-in.'
        ''
        'Next, configure ChatGPT manually:'
        '1. Open ChatGPT Plugins/Apps and choose Add custom MCP server.'
        '2. Choose Connection: Tunnel.'
        '3. Select or paste this Tunnel ID: ' + $tunnelId
        '4. Complete workspace authentication/permission prompts and create the app.'
        '5. Test a read-only tool such as inspect_project.'
        ''
        'ChatGPT account and workspace restrictions still apply. The local tunnel cannot enable custom MCP access on an account that does not offer it.'
        'The Windows PC must remain powered on and connected while ChatGPT uses the tools.'
        ''
        'Logs: ' + $LogRoot
        'Install folder: ' + $AppRoot
    ) -join $nl
    Show-Message $finish
    Write-InstallerLog 'Installation completed; tray controller launch requested.'
}
catch {
    Write-InstallerLog ('INSTALLATION FAILED: ' + $_.Exception.Message)
    Show-Message ($_.Exception.Message + [Environment]::NewLine + 'See installer log if the log folder was created.') 'Installation failed' 'Error'
}
finally {
    Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:CODE_INTELLIGENCE_PROJECT_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:TUNNEL_CLIENT_CONFIG -ErrorAction SilentlyContinue
    $apiKey = $null
    if (Test-Path $TempRoot) { Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue }
}
