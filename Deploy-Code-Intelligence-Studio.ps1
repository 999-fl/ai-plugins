[CmdletBinding()]
param(
    [string]$AppName,
    [string]$Organization,
    [string]$Region = "lhr",
    [switch]$SkipHealthCheck
)
$ErrorActionPreference = "Stop"
$RepositoryArchive = "https://codeload.github.com/999-fl/ai-plugins/zip/refs/heads/feat/code-intelligence-cloud-installer"
$WorkRoot = Join-Path $env:TEMP ("CodeIntelligenceCloud-" + [guid]::NewGuid().ToString("N"))
$FlyToken = $null
$AppPassword = $null
$AppSecret = $null
$McpToken = $null

function Write-Step([string]$Message) { Write-Host ([Environment]::NewLine + "==> " + $Message) -ForegroundColor Cyan }

function Show-InputDialog([string]$Title, [string]$Prompt, [bool]$Secret = $false, [string]$Default = "") {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $form = New-Object System.Windows.Forms.Form
    $form.Text = $Title
    $form.Size = New-Object System.Drawing.Size(560, 190)
    $form.StartPosition = "CenterScreen"
    $form.FormBorderStyle = "FixedDialog"
    $form.MaximizeBox = $false
    $form.MinimizeBox = $false
    $form.TopMost = $true

    $label = New-Object System.Windows.Forms.Label
    $label.Text = $Prompt
    $label.Location = New-Object System.Drawing.Point(14, 14)
    $label.Size = New-Object System.Drawing.Size(515, 42)
    $form.Controls.Add($label)

    $textBox = New-Object System.Windows.Forms.TextBox
    $textBox.Location = New-Object System.Drawing.Point(14, 62)
    $textBox.Size = New-Object System.Drawing.Size(515, 25)
    $textBox.Text = $Default
    $textBox.UseSystemPasswordChar = $Secret
    $form.Controls.Add($textBox)

    $ok = New-Object System.Windows.Forms.Button
    $ok.Text = "Continue"
    $ok.DialogResult = [System.Windows.Forms.DialogResult]::OK
    $ok.Location = New-Object System.Drawing.Point(350, 105)
    $ok.Size = New-Object System.Drawing.Size(85, 30)
    $form.Controls.Add($ok)

    $cancel = New-Object System.Windows.Forms.Button
    $cancel.Text = "Cancel"
    $cancel.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
    $cancel.Location = New-Object System.Drawing.Point(444, 105)
    $cancel.Size = New-Object System.Drawing.Size(85, 30)
    $form.Controls.Add($cancel)

    $form.AcceptButton = $ok
    $form.CancelButton = $cancel
    $form.Add_Shown({ $textBox.Select(); $textBox.Focus() })
    try {
        if ($form.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
            $value = $textBox.Text
            $textBox.Clear()
            return $value
        }
        return $null
    } finally {
        $textBox.Clear()
        $form.Dispose()
    }
}

function Show-ResultDialog([string]$Message) {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $form = New-Object System.Windows.Forms.Form
    $form.Text = "Code Intelligence Studio — Installation complete"
    $form.Size = New-Object System.Drawing.Size(700, 430)
    $form.StartPosition = "CenterScreen"
    $form.TopMost = $true

    $box = New-Object System.Windows.Forms.TextBox
    $box.Multiline = $true
    $box.ReadOnly = $true
    $box.ScrollBars = "Vertical"
    $box.Location = New-Object System.Drawing.Point(12, 12)
    $box.Size = New-Object System.Drawing.Size(660, 320)
    $box.Font = New-Object System.Drawing.Font("Consolas", 10)
    $box.Text = $Message
    $form.Controls.Add($box)

    $copy = New-Object System.Windows.Forms.Button
    $copy.Text = "Copy details"
    $copy.Location = New-Object System.Drawing.Point(470, 345)
    $copy.Size = New-Object System.Drawing.Size(95, 30)
    $copy.Add_Click({ [System.Windows.Forms.Clipboard]::SetText($box.Text) })
    $form.Controls.Add($copy)

    $close = New-Object System.Windows.Forms.Button
    $close.Text = "Close"
    $close.Location = New-Object System.Drawing.Point(577, 345)
    $close.Size = New-Object System.Drawing.Size(95, 30)
    $close.Add_Click({ $form.Close() })
    $form.Controls.Add($close)
    [void]$form.ShowDialog()
    $form.Dispose()
}

function New-RandomToken([int]$Bytes = 32) {
    $buffer = New-Object byte[] $Bytes
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($buffer) } finally { $rng.Dispose() }
    return [Convert]::ToBase64String($buffer).TrimEnd('=').Replace('+','-').Replace('/','_')
}
function Convert-SecureStringToPlain([Security.SecureString]$Value) {
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
function Invoke-Fly([string[]]$Arguments, [string]$Failure) {
    $output = & $script:FlyExe @Arguments 2>&1
    $code = $LASTEXITCODE
    if ($output) { $output | ForEach-Object { Write-Host ([string]$_) } }
    if ($code -ne 0) { throw "$Failure (flyctl exit code $code)." }
    return ($output -join [Environment]::NewLine)
}
function Read-Required([string]$Prompt, [string]$Default = "") {
    while ($true) {
        $suffix = if ($Default) { " [$Default]" } else { "" }
        $value = Read-Host ($Prompt + $suffix)
        if ([string]::IsNullOrWhiteSpace($value) -and $Default) { $value = $Default }
        if (-not [string]::IsNullOrWhiteSpace($value)) { return $value.Trim() }
        Write-Warning "A value is required."
    }
}
function Send-FlySecrets([string]$App, [string]$Text) {
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $script:FlyExe
    $start.Arguments = "secrets import --stage --app $App"
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $start
    if (-not $process.Start()) { throw "Could not start flyctl secrets import." }
    $process.StandardInput.Write($Text)
    $process.StandardInput.Close()
    $stdout = $process.StandardOutput.ReadToEnd()
    $stderr = $process.StandardError.ReadToEnd()
    $process.WaitForExit()
    if ($stdout) { Write-Host $stdout }
    if ($process.ExitCode -ne 0) { throw "Could not securely upload app secrets. $stderr" }
}
try {
    if ($env:OS -ne "Windows_NT" -or -not [Environment]::Is64BitOperatingSystem) {
        throw "Run this bootstrap script on 64-bit Windows. Android installs the finished service as a PWA from its HTTPS URL."
    }
    Write-Host "CODE INTELLIGENCE STUDIO — CLOUD INSTALLER" -ForegroundColor Green
    Write-Host "Creates a private, always-online cloud app. Your PC is only used for setup."
    Write-Host "Fly.io hosting is paid usage; check current pricing before continuing."
    Write-Host "This script creates an app and a persistent 1 GB volume in your Fly account."
    Add-Type -AssemblyName System.Windows.Forms
    $continue = [System.Windows.Forms.MessageBox]::Show("This will create or update a Fly.io app and persistent 1 GB volume. Hosting is usage-billed. Continue?", "Code Intelligence Studio cloud setup", [System.Windows.Forms.MessageBoxButtons]::YesNo, [System.Windows.Forms.MessageBoxIcon]::Warning)
    if ($continue -ne [System.Windows.Forms.DialogResult]::Yes) { return }

    if (-not $AppName) { $AppName = Show-InputDialog -Title "Fly app name" -Prompt "Choose a globally unique app name. Use lowercase letters, numbers and hyphens." }
    if ($null -eq $AppName) { return }
    $AppName = $AppName.Trim()
    $AppName = $AppName.ToLowerInvariant()
    if ($AppName.Length -lt 3 -or $AppName.Length -gt 63 -or $AppName -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$') {
        throw "App name must be 3-63 characters, lowercase letters/numbers, with single hyphens between segments."
    }
    if (-not $Organization) { $Organization = Show-InputDialog -Title "Fly organization" -Prompt "Enter your Fly organization slug (run fly orgs list if unsure)." -Default "personal" }
    if ($null -eq $Organization) { return }
    $Organization = $Organization.Trim()
    if ($Region -notmatch '^[a-z0-9]{3}$') { throw "Region must be a Fly region code such as lhr." }

    $FlyToken = Show-InputDialog -Title "Fly.io access token" -Prompt "Paste an organization-scoped token allowed to create apps and volumes. Input is masked." -Secret $true
    if ($null -eq $FlyToken) { return }
    $FlyToken = $FlyToken.Trim()
    if ($FlyToken.Length -lt 20) { throw "Fly access token looks incomplete." }
    $env:FLY_API_TOKEN = $FlyToken

    $AppPassword = Show-InputDialog -Title "Web app password" -Prompt "Set a sign-in password (14+ characters; letters, numbers, dot, underscore, tilde and hyphen only). Input is masked." -Secret $true
    if ($null -eq $AppPassword) { return }
    if ($AppPassword.Length -lt 14 -or $AppPassword -notmatch '^[A-Za-z0-9._~-]+$') {
        throw "Password must be at least 14 characters and use only letters, numbers, dot, underscore, tilde or hyphen."
    }
    $AppSecret = New-RandomToken 48
    $McpToken = New-RandomToken 48

    Write-Step "Installing official Fly.io CLI"
    $flyCandidates = @((Join-Path $HOME ".fly\bin\fly.exe"),(Join-Path $HOME ".fly\bin\flyctl.exe"))
    $script:FlyExe = $flyCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $script:FlyExe) {
        $installer = Invoke-WebRequest -Uri "https://fly.io/install.ps1" -UseBasicParsing -TimeoutSec 60
        Invoke-Expression $installer.Content
        $script:FlyExe = $flyCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    }
    if (-not $script:FlyExe) { throw "Fly CLI installation did not produce fly.exe. Install it from https://fly.io/docs/flyctl/install/ and rerun." }
    Invoke-Fly @("version") "Fly CLI version check failed" | Out-Null

    Write-Step "Downloading Code Intelligence Studio"
    New-Item -ItemType Directory -Path $WorkRoot -Force | Out-Null
    $archive = Join-Path $WorkRoot "source.zip"
    Invoke-WebRequest -Uri $RepositoryArchive -OutFile $archive -UseBasicParsing -TimeoutSec 180
    Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $WorkRoot "source") -Force
    $packageRoot = Get-ChildItem -LiteralPath (Join-Path $WorkRoot "source") -Directory |
        ForEach-Object { Join-Path $_.FullName "Code Intelligence Studio" } |
        Where-Object { Test-Path (Join-Path $_ "fly.toml") } |
        Select-Object -First 1
    if (-not $packageRoot) { throw "Repository archive did not contain the cloud application." }

    $flyConfig = Join-Path $packageRoot "fly.toml"
    $configText = [IO.File]::ReadAllText($flyConfig)
    $configText = [regex]::Replace($configText, '(?m)^app\s*=\s*"[^"]+"', ('app = "' + $AppName + '"'))
    [IO.File]::WriteAllText($flyConfig, $configText, (New-Object System.Text.UTF8Encoding($false)))

    Write-Step "Checking Fly account and creating the app if needed"
    $status = & $script:FlyExe status --app $AppName 2>&1
    if ($LASTEXITCODE -ne 0) {
        Invoke-Fly @("apps","create",$AppName,"--org",$Organization) "Could not create the Fly app. Check the organization slug and token permissions."
    } else { Write-Host "Using existing app $AppName." }

    Write-Step "Checking persistent storage"
    $volumeOutput = & $script:FlyExe volumes list --app $AppName --json 2>$null
    $volumeExists = $false
    if ($LASTEXITCODE -eq 0 -and $volumeOutput) {
        try {
            $volumeData = ($volumeOutput -join [Environment]::NewLine) | ConvertFrom-Json
            $volumeRows = if ($volumeData -is [array]) { $volumeData } elseif ($volumeData.volumes) { $volumeData.volumes } else { @($volumeData) }
            $volumeExists = [bool]($volumeRows | Where-Object { $_.name -eq "cis_data" -or $_.Name -eq "cis_data" })
        } catch { throw "Could not safely inspect existing Fly volumes: $($_.Exception.Message)" }
    }
    if (-not $volumeExists) {
        Invoke-Fly @("volumes","create","cis_data","--region",$Region,"--size","1","--app",$AppName,"--yes") "Could not create the persistent cis_data volume."
    } else { Write-Host "Persistent cis_data volume already exists." }

    Write-Step "Uploading secrets through flyctl standard input"
    $secretText = "APP_PASSWORD=$AppPassword" + [Environment]::NewLine + "APP_SECRET=$AppSecret" + [Environment]::NewLine + "MCP_ACCESS_TOKEN=$McpToken" + [Environment]::NewLine
    Send-FlySecrets -App $AppName -Text $secretText
    $secretText = $null

    Write-Step "Deploying cloud service with remote build"
    Push-Location $packageRoot
    try { Invoke-Fly @("deploy","--app",$AppName,"--remote-only","--yes") "Cloud deployment failed." }
    finally { Pop-Location }

    $serviceUrl = "https://$AppName.fly.dev"
    if (-not $SkipHealthCheck) {
        Write-Step "Waiting for HTTPS health check"
        $healthy = $false
        for ($attempt = 1; $attempt -le 30; $attempt++) {
            try {
                $health = Invoke-RestMethod -Uri "$serviceUrl/api/health" -TimeoutSec 8
                if ($health.status -eq "ok" -and $health.configured) { $healthy = $true; break }
            } catch {}
            Start-Sleep -Seconds 5
        }
        if (-not $healthy) { throw "Deployment completed but the HTTPS health check did not become ready. Check fly logs --app $AppName and rerun." }
    }

    Write-Step "Installation complete"
    Write-Host "Web app: $serviceUrl" -ForegroundColor Green
    Write-Host "Sign-in password: $AppPassword" -ForegroundColor Yellow
    Write-Host "MCP bearer token: $McpToken" -ForegroundColor Yellow
    Write-Host "Save both credentials in a password manager. They are not written to this PC."
    Write-Host "Android: open the Web app URL in Chrome, menu > Install app / Add to Home screen."
    Write-Host "Windows: open the same URL in Edge or Chrome and choose Install app."
    Write-Host "The cloud service remains online when this PC is off. Keep the Fly volume; deleting it deletes workspace data."
    Write-Host "Fly account usage is billable according to your plan and resource usage."
    $resultText = "Web app: $serviceUrl`r`nSign-in password: $AppPassword`r`nMCP bearer token: $McpToken`r`n`r`nAndroid: open the URL in Chrome and choose Install app / Add to Home screen.`r`nWindows: open the URL in Edge or Chrome and choose Install app.`r`n`r`nSave the credentials in a password manager. The MCP token grants access to your engineering tools."
    Show-ResultDialog -Message $resultText
}
catch {
    Write-Error $_
    exit 1
}
finally {
    Remove-Item Env:FLY_API_TOKEN -ErrorAction SilentlyContinue
    $FlyToken = $null
    $AppPassword = $null
    $AppSecret = $null
    $McpToken = $null
    $secretText = $null
    if (Test-Path -LiteralPath $WorkRoot) { Remove-Item -LiteralPath $WorkRoot -Recurse -Force -ErrorAction SilentlyContinue }
}