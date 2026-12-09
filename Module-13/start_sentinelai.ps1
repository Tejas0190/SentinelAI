
# ==================================================
# SENTINELAI 2.0 - STARTUP SCRIPT
# ==================================================

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot

$Backend = Join-Path $PSScriptRoot "backend"

$Frontend = Join-Path $PSScriptRoot "frontend"

$Runtime = Join-Path $PSScriptRoot ".runtime"

$StateFile = Join-Path $Runtime "processes.json"

$Processes = @()


Clear-Host

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "         SENTINELAI 2.0 - STARTUP" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan


# ==================================================
# HELPER FUNCTIONS
# ==================================================

function Test-Port {

    param([int]$Port)

    return [bool](Get-NetTCPConnection `
        -LocalPort $Port `
        -State Listen `
        -ErrorAction SilentlyContinue)

}


function Start-ManagedService {

    param(

        [string]$Name,

        [string]$Executable,

        [string[]]$Arguments,

        [string]$WorkingDirectory

    )

    Write-Host "`nStarting $Name..." -ForegroundColor Yellow

    $Process = Start-Process `
        -FilePath $Executable `
        -ArgumentList $Arguments `
        -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput "$Runtime\$Name.stdout.log" `
        -RedirectStandardError "$Runtime\$Name.stderr.log" `
        -WindowStyle Hidden `
        -PassThru

    $script:Processes += [PSCustomObject]@{

        name = $Name

        process_id = $Process.Id

        start_ticks = $Process.StartTime.ToUniversalTime().Ticks.ToString()

    }

    ConvertTo-Json -InputObject @($script:Processes) -Depth 4 |
        Set-Content -Path $StateFile -Encoding UTF8

}


function Wait-Service {

    param(

        [string]$Name,

        [string]$Url,

        [int]$Attempts = 60

    )

    for ($Attempt = 1; $Attempt -le $Attempts; $Attempt++) {

        try {

            $Response = Invoke-WebRequest `
                -Uri $Url `
                -UseBasicParsing `
                -TimeoutSec 3

            if ($Response.StatusCode -eq 200) {

                Write-Host "[READY] $Name" -ForegroundColor Green

                return

            }

        }
        catch {}

        Start-Sleep -Seconds 2

    }

    throw "$Name failed its readiness check. Inspect $Runtime."

}


# ==================================================
# ENVIRONMENT VALIDATION
# ==================================================

try {

    if (Test-Path $StateFile) {

        throw "Previous startup state exists. Run stop_sentinelai.ps1 first."

    }

    New-Item `
        -ItemType Directory `
        -Path $Runtime `
        -Force | Out-Null

    $Python = (Get-Command python.exe -ErrorAction Stop).Source

    $Node = (Get-Command node.exe -ErrorAction Stop).Source

    $GatewayPython = Join-Path $Backend ".venv\Scripts\python.exe"

    $Vite = Join-Path $Frontend "node_modules\vite\bin\vite.js"

    foreach ($Path in @($GatewayPython, $Vite)) {

        if (-not (Test-Path $Path)) {

            throw "Required dependency missing: $Path"

        }

    }


    # ==============================================
    # LOAD EXISTING SECURITY CONFIGURATION
    # ==============================================

    $RequiredVariables = @(

        "SENTINELAI_API_KEY",

        "SENTINELAI_DASHBOARD_USERNAME",

        "SENTINELAI_DASHBOARD_PASSWORD_HASH"

    )

    foreach ($Name in $RequiredVariables) {

        $Value = [Environment]::GetEnvironmentVariable(
            $Name,
            "User"
        )

        if ([string]::IsNullOrWhiteSpace($Value)) {

            throw "Required environment variable missing: $Name"

        }

        [Environment]::SetEnvironmentVariable(
            $Name,
            $Value,
            "Process"
        )

    }

    Remove-Variable Value -ErrorAction SilentlyContinue

    Write-Host "[PASS] Security configuration loaded" -ForegroundColor Green


    # ==============================================
    # CHECK PORT CONFLICTS
    # ==============================================

    foreach ($Port in @(8000, 8001, 5173)) {

        if (Test-Port -Port $Port) {

            throw "Port $Port is already occupied. Stop the existing service manually."

        }

    }

    Write-Host "[PASS] Application ports available" -ForegroundColor Green


    # ==============================================
    # SERVICE 1 - OLLAMA
    # ==============================================

    if (Test-Port -Port 11434) {

        Write-Host "`nReusing existing Ollama service." -ForegroundColor Cyan

    }
    else {

        $Ollama = (Get-Command ollama.exe -ErrorAction Stop).Source

        Start-ManagedService `
            -Name "ollama" `
            -Executable $Ollama `
            -Arguments @("serve") `
            -WorkingDirectory $Root

    }

    Wait-Service `
        -Name "Ollama Runtime" `
        -Url "http://127.0.0.1:11434/api/version"

    $Models = Invoke-RestMethod `
        -Uri "http://127.0.0.1:11434/api/tags" `
        -TimeoutSec 5

    if (-not ($Models.models.name -contains "qwen3:4b")) {

        throw "Required Qwen model qwen3:4b is missing."

    }

    Write-Host "[PASS] Qwen 3:4B model installed" -ForegroundColor Green


    # ==============================================
    # SERVICE 2 - DETECTION AND REPORTING API
    # ==============================================

    Start-ManagedService `
        -Name "detection-api" `
        -Executable $Python `
        -Arguments @(

            "-m", "uvicorn",

            "Module-10.api.main:app",

            "--host", "127.0.0.1",

            "--port", "8000"

        ) `
        -WorkingDirectory $Root

    Wait-Service `
        -Name "Detection API" `
        -Url "http://127.0.0.1:8000/health"

    $DetectionHealth = Invoke-RestMethod `
        -Uri "http://127.0.0.1:8000/health" `
        -TimeoutSec 5

    if (

        $DetectionHealth.model_loaded -ne $true -or

        $DetectionHealth.feature_count -ne 194

    ) {

        throw "Expected detection model is unavailable."

    }

    Write-Host "[PASS] Detection model loaded" -ForegroundColor Green


    # ==============================================
    # SERVICE 3 - BACKEND GATEWAY
    # ==============================================

    Start-ManagedService `
        -Name "backend-gateway" `
        -Executable $GatewayPython `
        -Arguments @(

            "-m", "uvicorn",

            "main:app",

            "--host", "127.0.0.1",

            "--port", "8001"

        ) `
        -WorkingDirectory $Backend

    Wait-Service `
        -Name "Backend Gateway" `
        -Url "http://127.0.0.1:8001/api/health"


    # ==============================================
    # SERVICE 4 - REACT FRONTEND
    # ==============================================

    Start-ManagedService `
        -Name "frontend" `
        -Executable $Node `
        -Arguments @(

            "`"$Vite`"",

            "--host", "127.0.0.1",

            "--port", "5173",

            "--strictPort"

        ) `
        -WorkingDirectory $Frontend

    Wait-Service `
        -Name "React Frontend" `
        -Url "http://127.0.0.1:5173"


    # ==============================================
    # STARTUP SUMMARY
    # ==============================================

    Write-Host "`n============================================" -ForegroundColor Cyan

    Write-Host " SENTINELAI STARTUP SUCCESSFUL" -ForegroundColor Green

    Write-Host "============================================" -ForegroundColor Cyan

    Write-Host "Dashboard:     http://127.0.0.1:5173"

    Write-Host "Gateway:       http://127.0.0.1:8001"

    Write-Host "Detection API: http://127.0.0.1:8000"

    Write-Host "Ollama:        http://127.0.0.1:11434"

    Write-Host "Logs:          $Runtime"

    Start-Process "http://127.0.0.1:5173"

}
catch {

    Write-Host "`n[ERROR] $($_.Exception.Message)" -ForegroundColor Red

    Write-Host "Inspect the runtime logs if available." -ForegroundColor Yellow

    Write-Host "Use stop_sentinelai.ps1 to stop services launched by this script."

    exit 1

}
