#requires -Version 5.1
<#
.SYNOPSIS
  Installs Code Intelligence Studio into an Azure for Students subscription.
.DESCRIPTION
  One-run Windows setup: GitHub Container Registry image, Azure Container Apps
  Consumption compute, and a separate OneDrive account for encrypted durable state.
  The installer refuses subscriptions without an explicitly enabled spending limit.
  It never upgrades billing or selects a paid fallback.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$Repository = "999-fl/ai-plugins",
    [string]$Branch = "feat/azure-students-zero-cost",
    [string]$ResourceGroup = "rg-code-intelligence-studio",
    [string]$Location = "uksouth",
    [string]$AppName = "",
    [string]$EnvironmentName = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step([string]$Message) { Write-Host ""; Write-Host "==> $Message" -ForegroundColor Cyan }
function Fail([string]$Message) { throw $Message }

function Invoke-Native([string]$File, [string[]]$Arguments) {
    & $File @Arguments
    if ($LASTEXITCODE -ne 0) { Fail "$File failed with exit code $LASTEXITCODE." }
}

function Ensure-Command([string]$Name, [string]$WingetId) {
    if (Get-Command $Name -ErrorAction SilentlyContinue) { return }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Fail "Windows Package Manager (winget) is required to install $Name. Install App Installer from Microsoft Store, then rerun."
    }
    Write-Step "Installing $Name from the official Windows Package Manager source"
    Invoke-Native "winget" @("install", "--id", $WingetId, "--exact", "--silent", "--accept-package-agreements", "--accept-source-agreements")
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    $known = @("$env:ProgramFiles\Microsoft SDKs\Azure\CLI2\wbin", "$env:LOCALAPPDATA\Programs\GitHub CLI", "$env:ProgramFiles\GitHub CLI")
    foreach ($item in $known) { if (Test-Path $item) { $env:Path += ";$item" } }
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) { Fail "$Name installed but is not available in PATH. Open a new PowerShell window and rerun." }
}

function ConvertTo-PlainText([Security.SecureString]$Value) {
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
}

function New-RandomSecret([int]$Bytes = 48) {
    $buffer = New-Object byte[] $Bytes
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($buffer) } finally { $rng.Dispose() }
    [Convert]::ToBase64String($buffer).TrimEnd("=").Replace("+", "-").Replace("/", "_")
}

function Get-OneDriveBootstrapToken([string]$ClientId) {
    $scope = "offline_access Files.ReadWrite.AppFolder User.Read"
    $device = Invoke-RestMethod -Method Post -Uri "https://login.microsoftonline.com/common/oauth2/v2.0/devicecode" -ContentType "application/x-www-form-urlencoded" -Body @{ client_id = $ClientId; scope = $scope } -TimeoutSec 60
    Write-Step "Sign in to the separate OneDrive account"
    Write-Host $device.message -ForegroundColor Yellow
    try { Start-Process $device.verification_uri } catch { Write-Host "Open $($device.verification_uri) in a browser." }
    $deadline = (Get-Date).AddSeconds([int]$device.expires_in)
    $interval = [Math]::Max(5, [int]$device.interval)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds $interval
        try {
            $token = Invoke-RestMethod -Method Post -Uri "https://login.microsoftonline.com/common/oauth2/v2.0/token" -ContentType "application/x-www-form-urlencoded" -Body @{
                grant_type = "urn:ietf:params:oauth:grant-type:device_code"
                client_id = $ClientId
                device_code = $device.device_code
            } -TimeoutSec 60
            if (-not $token.refresh_token) { Fail "Microsoft did not issue offline_access. Check the app registration and delegated permissions." }
            return $token
        }
        catch {
            $response = $_.Exception.Response
            if ($null -eq $response) { throw }
            $reader = New-Object -TypeName IO.StreamReader -ArgumentList $response.GetResponseStream()
            try { $errorBody = $reader.ReadToEnd() | ConvertFrom-Json } finally { $reader.Dispose() }
            switch ($errorBody.error) {
                "authorization_pending" { continue }
                "slow_down" { $interval += 5; continue }
                "authorization_declined" { Fail "OneDrive sign-in was declined." }
                "expired_token" { Fail "The OneDrive device code expired. Rerun the installer." }
                default { Fail "OneDrive sign-in failed: $($errorBody.error_description)" }
            }
        }
    }
    Fail "OneDrive sign-in timed out. Rerun the installer."
}

function Write-RestrictedParameterFile([hashtable]$Parameters) {
    $file = Join-Path $env:TEMP ("cis-deploy-" + [guid]::NewGuid().ToString("N") + ".json")
    $document = @{
        '$schema' = "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#"
        contentVersion = "1.0.0.0"
        parameters = $Parameters
    }
    [IO.File]::WriteAllText($file, ($document | ConvertTo-Json -Depth 12), ([Text.UTF8Encoding]::new($false)))
    & icacls $file /inheritance:r /grant:r "$($env:USERDOMAIN)\$($env:USERNAME):(R,W)" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Remove-Item $file -Force -ErrorAction SilentlyContinue
        Fail "Could not restrict access to the temporary deployment parameter file."
    }
    return $file
}

$StateDirectory = Join-Path $env:LOCALAPPDATA "CodeIntelligenceStudio"
$StateFile = Join-Path $StateDirectory "install-state.dpapi"

function Load-InstallState {
    if (-not (Test-Path $StateFile)) { return $null }
    $protected = Get-Content -Path $StateFile -Raw
    $secure = ConvertTo-SecureString $protected
    $json = ConvertTo-PlainText $secure
    return $json | ConvertFrom-Json
}

function Save-InstallState([hashtable]$State) {
    New-Item -ItemType Directory -Path $StateDirectory -Force | Out-Null
    $secure = ConvertTo-SecureString ($State | ConvertTo-Json -Depth 6) -AsPlainText -Force
    $protected = ConvertFrom-SecureString $secure
    [IO.File]::WriteAllText($StateFile, $protected, (New-Object Text.UTF8Encoding($false)))
    & icacls $StateDirectory /inheritance:r /grant:r "$($env:USERDOMAIN)\$($env:USERNAME):(OI)(CI)(F)" | Out-Null
    if ($LASTEXITCODE -ne 0) { Fail "Could not restrict access to the encrypted installer state." }
}

function Deploy-CIS(
    [string]$Template, [string]$Image, [string]$OwnerPassword, [string]$SigningSecret,
    [string]$OneDriveClientId, [string]$OneDriveRefreshToken, [string]$Origin, [bool]$PersistentState
) {
    $parameters = @{
        location = @{ value = $Location }
        containerImage = @{ value = $Image }
        appPassword = @{ value = $OwnerPassword }
        appSecret = @{ value = $SigningSecret }
        onedriveClientId = @{ value = $OneDriveClientId }
        onedriveBootstrapRefreshToken = @{ value = $OneDriveRefreshToken }
        publicOrigin = @{ value = $Origin }
        oauthStatePersistent = @{ value = $PersistentState }
        environmentName = @{ value = $EnvironmentName }
        appName = @{ value = $AppName }
    }
    $parameterFile = Write-RestrictedParameterFile $parameters
    try {
        Invoke-Native "az" @("deployment", "group", "create", "--name", ("cis-" + [guid]::NewGuid().ToString("N").Substring(0, 8)), "--resource-group", $ResourceGroup, "--template-file", $Template, "--parameters", ("@" + $parameterFile), "--output", "none")
    }
    finally { Remove-Item $parameterFile -Force -ErrorAction SilentlyContinue }
}

if ($WhatIfPreference) {
    Write-Host "WhatIf: no packages will be installed, no sign-ins will be initiated, no GitHub package visibility will change, and no Azure resources will be created."
    Write-Host "Planned flow: verify GitHub and Azure for Students spendingLimit=On; publish the pinned GHCR image; authenticate the separate OneDrive account; deploy Consumption Container Apps; verify encrypted OneDrive OAuth/memory/workspace state; then enable MCP OAuth."
    return
}

try {
    $appSecret = $null
    $installState = Load-InstallState
    if ($installState) {
        if ($PSBoundParameters.ContainsKey("ResourceGroup") -and $ResourceGroup -ne $installState.ResourceGroup) { Fail "This installer state belongs to resource group $($installState.ResourceGroup)." }
        if ($PSBoundParameters.ContainsKey("Location") -and $Location -ne $installState.Location) { Fail "This installer state belongs to Azure region $($installState.Location)." }
        $ResourceGroup = $installState.ResourceGroup
        $Location = $installState.Location
        $AppName = $installState.AppName
        $EnvironmentName = $installState.EnvironmentName
        $appSecret = $installState.AppSecret
    }

    Write-Step "Checking Windows prerequisites"
    Ensure-Command "az" "Microsoft.AzureCLI"
    Ensure-Command "gh" "GitHub.cli"

    Write-Step "Authenticating to GitHub"
    & gh auth status 2>$null
    if ($LASTEXITCODE -ne 0) { Invoke-Native "gh" @("auth", "login", "--hostname", "github.com", "--git-protocol", "https", "--web") }
    Invoke-Native "gh" @("auth", "refresh", "--hostname", "github.com", "--scopes", "read:packages,write:packages,repo,workflow")
    Invoke-Native "gh" @("repo", "view", $Repository, "--json", "nameWithOwner", "--jq", ".nameWithOwner")

    Write-Step "Authenticating to the Azure subscription owner account"
    $accounts = @()
    try { $accounts = @(& az account list --all --output json | ConvertFrom-Json) } catch { $accounts = @() }
    if ($accounts.Count -eq 0) {
        Invoke-Native "az" @("login", "--use-device-code")
        $accounts = @(& az account list --all --output json | ConvertFrom-Json)
    }
    $students = @($accounts | Where-Object { $_.state -eq "Enabled" -and $_.name -match "Azure for Students" })
    if ($students.Count -eq 0) { Fail "No enabled Azure for Students subscription was found. No resources were created." }
    if ($students.Count -eq 1) { $subscription = $students[0] }
    else {
        for ($i = 0; $i -lt $students.Count; $i++) { Write-Host "[$i] $($students[$i].name)  $($students[$i].id)" }
        $choice = Read-Host "Select the Azure for Students subscription number"
        if ($choice -notmatch '^\d+$' -or [int]$choice -ge $students.Count) { Fail "Invalid subscription selection." }
        $subscription = $students[[int]$choice]
    }
    Invoke-Native "az" @("account", "set", "--subscription", $subscription.id)
    $subscriptionDetails = (& az rest --method get --url "https://management.azure.com/subscriptions/$($subscription.id)?api-version=2022-12-01" --output json | ConvertFrom-Json)
    if ($subscriptionDetails.state -ne "Enabled") { Fail "The selected subscription is not enabled." }
    if ($subscriptionDetails.subscriptionPolicies.spendingLimit -ne "On") {
        Fail "Azure did not confirm spendingLimit=On. To preserve the £0.00 limit, deployment has been stopped."
    }
    Write-Host "Verified Azure for Students spending limit: On" -ForegroundColor Green

    Write-Step "Waiting for the exact GitHub container image"
    $encodedBranch = [uri]::EscapeDataString($Branch)
    $commit = (& gh api "repos/$Repository/commits/$encodedBranch" --jq ".sha").Trim()
    $image = "ghcr.io/999-fl/code-intelligence-studio:$commit"

    Write-Step "Dispatching validation for the exact source commit"
    Invoke-Native "gh" @("workflow", "run", "cloud-validation.yml", "--repo", $Repository, "--ref", $Branch)
    $validationRunId = $null
    for ($attempt = 0; $attempt -lt 90; $attempt++) {
        $checks = @(& gh run list --repo $Repository --workflow "cloud-validation.yml" --branch $Branch --limit 20 --json databaseId,status,conclusion,headSha | ConvertFrom-Json)
        $check = $checks | Where-Object { $_.headSha -eq $commit } | Select-Object -First 1
        if ($check) {
            $validationRunId = $check.databaseId
            if ($check.status -eq "completed") {
                if ($check.conclusion -ne "success") { Fail "Source validation failed for commit $commit. See GitHub Actions run $validationRunId." }
                break
            }
        }
        Start-Sleep -Seconds 10
    }
    if (-not $validationRunId) { Fail "No validation run was found for exact source commit $commit." }
    $validation = (& gh run view $validationRunId --repo $Repository --json status,conclusion,headSha | ConvertFrom-Json)
    if ($validation.status -ne "completed" -or $validation.conclusion -ne "success" -or $validation.headSha -ne $commit) {
        Fail "The exact source commit has not passed CI validation."
    }

    Invoke-Native "gh" @("workflow", "run", "publish-cis-container.yml", "--repo", $Repository, "--ref", $Branch)
    $runId = $null
    for ($attempt = 0; $attempt -lt 90; $attempt++) {
        $runs = @(& gh run list --repo $Repository --workflow "publish-cis-container.yml" --branch $Branch --limit 10 --json databaseId,status,conclusion,headSha | ConvertFrom-Json)
        $match = $runs | Where-Object { $_.headSha -eq $commit } | Select-Object -First 1
        if ($match) {
            $runId = $match.databaseId
            if ($match.status -eq "completed") {
                if ($match.conclusion -ne "success") { Fail "Container publication workflow failed. See GitHub Actions run $runId." }
                break
            }
        }
        Start-Sleep -Seconds 10
    }
    if (-not $runId) { Fail "No container publication run was found for commit $commit." }
    $run = (& gh run view $runId --repo $Repository --json status,conclusion,headSha | ConvertFrom-Json)
    if ($run.status -ne "completed" -or $run.conclusion -ne "success" -or $run.headSha -ne $commit) { Fail "The exact container image build did not complete successfully." }
    Invoke-Native "gh" @("api", "--method", "PUT", "/user/packages/container/code-intelligence-studio/visibility", "-f", "visibility=public")
    Write-Host "Container image published and set public: $image" -ForegroundColor Green

    Write-Step "Connecting the separate OneDrive account"
    $clientId = Read-Host "OneDrive Microsoft Entra app registration Client ID"
    if ($clientId -notmatch "^[0-9a-fA-F-]{36}$") { Fail "A valid OneDrive app registration Client ID is required." }
    $oneDriveTokens = Get-OneDriveBootstrapToken $clientId
    $graphHeaders = @{ Authorization = "Bearer $($oneDriveTokens.access_token)" }
    $account = Invoke-RestMethod -Method Get -Uri 'https://graph.microsoft.com/v1.0/me?$select=id,displayName,userPrincipalName,mail' -Headers $graphHeaders -TimeoutSec 60
    Write-Host "Connected OneDrive identity: $($account.displayName) ($($account.userPrincipalName))" -ForegroundColor Green
    if ($installState -and $account.id -ne $installState.OneDriveAccountId) { Fail "This installation is linked to a different OneDrive account. Refusing to switch storage identities." }
    $accountConfirmation = Read-Host "Type USE-THIS-ONEDRIVE-ACCOUNT to store CIS data in this account"
    if ($accountConfirmation -cne "USE-THIS-ONEDRIVE-ACCOUNT") { Fail "OneDrive account was not explicitly confirmed." }
    $null = Invoke-RestMethod -Method Get -Uri "https://graph.microsoft.com/v1.0/me/drive/special/approot" -Headers $graphHeaders -TimeoutSec 60

    $ownerPasswordSecure = Read-Host "Set the private Code Intelligence Studio owner password (14+ characters)" -AsSecureString
    $ownerPassword = ConvertTo-PlainText $ownerPasswordSecure
    if ($ownerPassword.Length -lt 14) { Fail "Owner password must contain at least 14 characters." }
    if (-not $appSecret) { $appSecret = New-RandomSecret 48 }

    if (-not $AppName) { $AppName = "cis-" + [guid]::NewGuid().ToString("N").Substring(0, 8) }
    if (-not $EnvironmentName) { $EnvironmentName = "cis-env-" + [guid]::NewGuid().ToString("N").Substring(0, 8) }

    if (-not $installState) {
        $existingApps = @(& az resource list --resource-group $ResourceGroup --resource-type "Microsoft.App/containerApps" --output json | ConvertFrom-Json)
        if ($LASTEXITCODE -eq 0 -and $existingApps.Count -gt 0) { Fail "An existing CIS Container App was found but the encrypted installer state is missing. Refusing to rotate its encryption key." }
    }
    Save-InstallState @{
        AppSecret = $appSecret
        OneDriveClientId = $clientId
        OneDriveAccountId = $account.id
        ResourceGroup = $ResourceGroup
        Location = $Location
        AppName = $AppName
        EnvironmentName = $EnvironmentName
    }

    Write-Step "Creating the Azure resource group"
    Invoke-Native "az" @("group", "create", "--name", $ResourceGroup, "--location", $Location, "--output", "none")

    $work = Join-Path $env:TEMP ("cis-install-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $work | Out-Null
    $template = Join-Path $work "main.bicep"
    try {
        Invoke-WebRequest -Uri "https://raw.githubusercontent.com/$Repository/$Branch/azure/main.bicep" -OutFile $template -UseBasicParsing
        Write-Step "Deploying the scale-to-zero Container App with MCP disabled"
        Deploy-CIS $template $image $ownerPassword $appSecret $clientId $oneDriveTokens.refresh_token "" $false

        $fqdn = (& az resource show --resource-group $ResourceGroup --resource-type "Microsoft.App/containerApps" --name $AppName --query "properties.configuration.ingress.fqdn" --output tsv).Trim()
        if (-not $fqdn) { Fail "Azure did not return the Container App HTTPS hostname." }
        $origin = "https://$fqdn"

        Write-Step "Setting the canonical HTTPS origin"
        Deploy-CIS $template $image $ownerPassword $appSecret $clientId $oneDriveTokens.refresh_token $origin $false

        Write-Step "Verifying OneDrive identity, encrypted OAuth state and persistent memory"
        $session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
        $loginBody = @{ password = $ownerPassword } | ConvertTo-Json
        $null = Invoke-RestMethod -Method Post -Uri "$origin/api/login" -WebSession $session -ContentType "application/json" -Body $loginBody -TimeoutSec 180
        $verification = Invoke-RestMethod -Method Post -Uri "$origin/api/onedrive/verify" -WebSession $session -ContentType "application/json" -Body "{}" -TimeoutSec 180
        if (-not $verification.verified -or -not $verification.oauth_database -or -not $verification.memory_database) {
            Fail "OneDrive persistence verification did not pass. MCP will remain disabled."
        }

        Write-Step "Enabling OAuth only after durable storage verification"
        Deploy-CIS $template $image $ownerPassword $appSecret $clientId $oneDriveTokens.refresh_token $origin $true
        $postRevisionStorage = Invoke-RestMethod -Method Post -Uri "$origin/api/onedrive/verify" -WebSession $session -ContentType "application/json" -Body "{}" -TimeoutSec 180
        if (-not $postRevisionStorage.verified -or -not $postRevisionStorage.oauth_database -or -not $postRevisionStorage.memory_database) {
            Fail "OneDrive persistence did not survive the final Container App revision."
        }
        $resourceMetadata = Invoke-RestMethod -Method Get -Uri "$origin/.well-known/oauth-protected-resource" -TimeoutSec 60
        if ($resourceMetadata.resource -ne $origin -or $origin -notin $resourceMetadata.authorization_servers) {
            Fail "Protected-resource metadata does not identify the deployed MCP origin."
        }
        $authorizationMetadata = Invoke-RestMethod -Method Get -Uri "$origin/.well-known/oauth-authorization-server" -TimeoutSec 60
        if ($authorizationMetadata.issuer -ne $origin -or "S256" -notin $authorizationMetadata.code_challenge_methods_supported -or -not $authorizationMetadata.client_id_metadata_document_supported) {
            Fail "OAuth authorization-server metadata is incomplete or inconsistent."
        }
        $mcpHeaders = @{ Accept = "application/json, text/event-stream" }
        $initializeBody = @{ jsonrpc = "2.0"; id = 1; method = "initialize"; params = @{} } | ConvertTo-Json -Depth 8
        $initialize = Invoke-RestMethod -Method Post -Uri "$origin/mcp" -Headers $mcpHeaders -ContentType "application/json" -Body $initializeBody -TimeoutSec 60
        if (-not $initialize.result.serverInfo.name) { Fail "MCP initialize did not return server information." }
        $listBody = @{ jsonrpc = "2.0"; id = 2; method = "tools/list"; params = @{} } | ConvertTo-Json -Depth 8
        $toolList = Invoke-RestMethod -Method Post -Uri "$origin/mcp" -Headers $mcpHeaders -ContentType "application/json" -Body $listBody -TimeoutSec 60
        $toolCount = @($toolList.result.tools).Count
        if ($toolCount -lt 100) { Fail "The deployed MCP endpoint exposes only $toolCount tools; at least 100 are required." }
        $securedToolCount = 0
        foreach ($tool in @($toolList.result.tools)) {
            if (@($tool._meta.securitySchemes | Where-Object { $_.type -eq "oauth2" }).Count -gt 0) { $securedToolCount++ }
        }
        if ($securedToolCount -lt 100) { Fail "Only $securedToolCount MCP tools advertise OAuth security schemes." }
        $challengeBody = @{ jsonrpc = "2.0"; id = 3; method = "tools/call"; params = @{ name = "memory_stats"; arguments = @{} } } | ConvertTo-Json -Depth 8
        $challengeResponse = Invoke-RestMethod -Method Post -Uri "$origin/mcp" -Headers $mcpHeaders -ContentType "application/json" -Body $challengeBody -TimeoutSec 60
        if (-not $challengeResponse.result._meta.'mcp/www_authenticate') { Fail "Unauthenticated MCP tool calls do not expose ChatGPT's OAuth challenge metadata." }
        $health = Invoke-RestMethod -Method Get -Uri "$origin/api/health" -TimeoutSec 180
        if (-not $health.mcp_enabled) { Fail "The service deployed but MCP OAuth is not enabled. Do not connect it to ChatGPT yet." }

        Write-Host ""
        Write-Host "Code Intelligence Studio installation completed." -ForegroundColor Green
        Write-Host "MCP endpoint: $origin/mcp"
        Write-Host "Connected OneDrive: $($verification.account.displayName)"
        Write-Host "Azure subscription: $($subscription.name)"
        Write-Host "Scale: 0–1 Container Apps Consumption replicas"
        Write-Host "Billing protection: spendingLimit=On"
        Write-Host "Next: add the HTTPS MCP endpoint in ChatGPT and complete OAuth authorization."

        Write-Step "Building the portable ChatGPT plugin ZIP"
        try {
            $repoArchive = Join-Path $work "repository.zip"
            Invoke-WebRequest -Uri "https://github.com/$Repository/archive/refs/heads/$Branch.zip" -OutFile $repoArchive -UseBasicParsing
            $extractRoot = Join-Path $work "repository"
            Expand-Archive -Path $repoArchive -DestinationPath $extractRoot -Force
            $sourceRoot = Get-ChildItem -Path $extractRoot -Directory | Where-Object {
                Test-Path (Join-Path $_.FullName "Code Intelligence Studio\plugin-package\plugin.json")
            } | Select-Object -First 1
            if (-not $sourceRoot) { Fail "The plugin package templates were not found in the downloaded repository." }

            $pluginRoot = Join-Path $work "Code-Intelligence-Studio-Plugin"
            New-Item -ItemType Directory -Path $pluginRoot -Force | Out-Null
            Copy-Item -Path (Join-Path $sourceRoot.FullName "Code Intelligence Studio\plugin-package\*") -Destination $pluginRoot -Recurse -Force
            Copy-Item -Path (Join-Path $sourceRoot.FullName "Code Intelligence Studio\skills") -Destination $pluginRoot -Recurse -Force
            Copy-Item -Path (Join-Path $sourceRoot.FullName "Code Intelligence Studio\PRIVACY.md") -Destination $pluginRoot -Force
            Copy-Item -Path (Join-Path $sourceRoot.FullName "Code Intelligence Studio\TERMS.md") -Destination $pluginRoot -Force

            $mcpFile = Join-Path $pluginRoot "mcp.json"
            $mcpConfig = Get-Content -Path $mcpFile -Raw | ConvertFrom-Json
            $mcpServer = $mcpConfig.mcpServers.PSObject.Properties["code-intelligence-studio"].Value
            $mcpServer.url = "$origin/mcp"
            $mcpConfig | ConvertTo-Json -Depth 16 | Set-Content -Path $mcpFile -Encoding UTF8

            $skillCount = @(Get-ChildItem -Path (Join-Path $pluginRoot "skills") -Directory | Where-Object {
                Test-Path (Join-Path $_.FullName "SKILL.md")
            }).Count
            if ($skillCount -lt 100) { Fail "Plugin package contains only $skillCount skills; at least 100 are required." }

            $desktop = Join-Path $env:USERPROFILE "Desktop"
            New-Item -ItemType Directory -Path $desktop -Force | Out-Null
            $pluginZip = Join-Path $desktop "Code-Intelligence-Studio-Plugin.zip"
            Compress-Archive -Path (Join-Path $pluginRoot "*") -DestinationPath $pluginZip -CompressionLevel Optimal -Force
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            $archiveCheck = [IO.Compression.ZipFile]::OpenRead($pluginZip)
            try {
                if (-not $archiveCheck.GetEntry("plugin.json") -or -not $archiveCheck.GetEntry("mcp.json")) {
                    Fail "The generated ZIP is missing its root plugin manifests."
                }
                $packagedSkills = @($archiveCheck.Entries | Where-Object { $_.FullName -match "^skills/[^/]+/SKILL\.md$" }).Count
                if ($packagedSkills -lt 100) { Fail "The generated ZIP contains only $packagedSkills skills." }
            }
            finally { $archiveCheck.Dispose() }
            Write-Host ("Plugin ZIP: {0} ({1} skills)" -f $pluginZip, $packagedSkills) -ForegroundColor Green
        }
        catch {
            Write-Warning "The cloud service is deployed, but plugin ZIP packaging failed: $($_.Exception.Message)"
        }
    }
    finally {
        Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
        $ownerPassword = $null
        $appSecret = $null
        $oneDriveTokens = $null
        $installState = $null
    }
}
catch {
    Write-Host ""
    Write-Host "Installation stopped safely: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "No paid fallback or subscription upgrade was attempted."
    exit 1
}
