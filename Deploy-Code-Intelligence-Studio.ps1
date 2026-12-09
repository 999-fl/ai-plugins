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
    $continue = Read-Host "Continue? Type YES"
    if ($continue -cne "YES") { return }

    if (-not $AppName) { $AppName = Read-Required "Choose a unique Fly app name (lowercase letters, numbers and hyphens)" }
    $AppName = $AppName.ToLowerInvariant()
    if ($AppName.Length -lt 3 -or $AppName.Length -gt 63 -or $AppName -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$') {
        throw "App name must be 3-63 characters, lowercase letters/numbers, with single hyphens between segments."
    }
    if (-not $Organization) { $Organization = Read-Required "Fly organization slug (run fly orgs list if unsure)" "personal" }
    if ($Region -notmatch '^[a-z0-9]{3}$') { throw "Region must be a Fly region code such as lhr." }

    $secureFlyToken = Read-Host "Paste a Fly.io organization access token (masked)" -AsSecureString
    $FlyToken = Convert-SecureStringToPlain $secureFlyToken
    $secureFlyToken.Dispose()
    if ($FlyToken.Length -lt 20) { throw "Fly access token looks incomplete." }
    $env:FLY_API_TOKEN = $FlyToken

    $securePassword = Read-Host "Set the web-app sign-in password (14+ URL-safe characters; masked)" -AsSecureString
    $AppPassword = Convert-SecureStringToPlain $securePassword
    $securePassword.Dispose()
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
    $configText = [regex]::Replace($configText, '(?m)^app\s*=\s*"[^"]+"', ('app = "' + $AppName + '"'), 1)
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