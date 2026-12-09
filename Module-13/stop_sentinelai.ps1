# ==================================================
# SENTINELAI 2.0 - SHUTDOWN SCRIPT V2
# ==================================================

$ErrorActionPreference = "Stop"

$Runtime = Join-Path $PSScriptRoot ".runtime"
$StateFile = Join-Path $Runtime "processes.json"

$Failed = $false

Clear-Host

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "       SENTINELAI 2.0 - SHUTDOWN V2" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan


# ==================================================
# STOP RECORDED MANAGED PROCESSES
# ==================================================

if (Test-Path $StateFile) {

    $Processes = @(
        Get-Content $StateFile -Raw |
            ConvertFrom-Json
    )

    for ($Index = $Processes.Count - 1; $Index -ge 0; $Index--) {

        $Entry = $Processes[$Index]

        $Process = Get-Process `
            -Id $Entry.process_id `
            -ErrorAction SilentlyContinue

        if (-not $Process) {
            continue
        }

        try {

            $ActualStart = $Process.StartTime.ToUniversalTime().Ticks.ToString()

            if ($ActualStart -ne [string]$Entry.start_ticks) {

                Write-Host "[SKIP] Process identity changed: $($Entry.name)" -ForegroundColor Yellow

                continue
            }

            Write-Host "Stopping managed service: $($Entry.name)" -ForegroundColor Yellow

            & taskkill.exe /PID $Entry.process_id /T /F

            if ($LASTEXITCODE -ne 0) {
                $Failed = $true
            }

        }
        catch {

            $Failed = $true

            Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red

        }

    }

}
else {

    Write-Host "[INFO] No process state file found." -ForegroundColor Yellow

    Write-Host "[INFO] Using port-based service discovery." -ForegroundColor Cyan

}


Start-Sleep -Seconds 2


# ==================================================
# FALLBACK - IDENTIFY ACTUAL PORT OWNERS
# ==================================================

$Services = @(

    @{
        Name = "React Frontend"
        Port = 5173
        Pattern = [regex]::Escape(
            (Join-Path $PSScriptRoot "frontend\node_modules")
        ) + '.*vite[\\/]bin[\\/]vite\.js'
        Executable = "node.exe"
    },

    @{
        Name = "Backend Gateway"
        Port = 8001
        Pattern = [regex]::Escape(
            (Join-Path $PSScriptRoot "backend\.venv\Scripts\python.exe")
        ) + '.*-m\s+uvicorn\s+main:app'
        Executable = "python.exe"
    },

    @{
        Name = "Detection API"
        Port = 8000
        Pattern = '-m\s+uvicorn\s+Module-10\.api\.main:app'
        Executable = "python.exe"
    }

)


foreach ($Service in $Services) {

    $Connections = @(
        Get-NetTCPConnection `
            -LocalPort $Service.Port `
            -State Listen `
            -ErrorAction SilentlyContinue
    )

    if ($Connections.Count -eq 0) {

        Write-Host "[FREE] Port $($Service.Port)" -ForegroundColor Green

        continue

    }

    $ProcessIds = $Connections.OwningProcess |
        Sort-Object -Unique

    foreach ($ProcessId in $ProcessIds) {

        $ProcessInfo = Get-CimInstance Win32_Process `
            -Filter "ProcessId = $ProcessId"

        if (

            $ProcessInfo -and

            $ProcessInfo.Name -eq $Service.Executable -and

            $ProcessInfo.CommandLine -match $Service.Pattern

        ) {

            try {

                Write-Host "Stopping $($Service.Name) - PID $ProcessId" -ForegroundColor Yellow

                Stop-Process `
                    -Id $ProcessId `
                    -Force `
                    -ErrorAction Stop

                Write-Host "[STOPPED] $($Service.Name)" -ForegroundColor Green

            }
            catch {

                $Failed = $true

                Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red

            }

        }
        else {

            $Failed = $true

            Write-Host "[WARNING] Unrecognized process on port $($Service.Port)." -ForegroundColor Red

            Write-Host "Process $ProcessId was not stopped."

        }

    }

}


# ==================================================
# FINAL PORT VERIFICATION
# ==================================================

Start-Sleep -Seconds 2

Write-Host "`nVerifying application ports..." -ForegroundColor Cyan

foreach ($Port in @(8000, 8001, 5173)) {

    $Listening = Get-NetTCPConnection `
        -LocalPort $Port `
        -State Listen `
        -ErrorAction SilentlyContinue

    if ($Listening) {

        $Failed = $true

        Write-Host "[OCCUPIED] Port $Port" -ForegroundColor Red

    }
    else {

        Write-Host "[FREE] Port $Port" -ForegroundColor Green

    }

}


# ==================================================
# CLEANUP
# ==================================================

if (-not $Failed) {

    if (Test-Path $StateFile) {

        Remove-Item $StateFile -Force

    }

    Write-Host "`n============================================" -ForegroundColor Cyan
    Write-Host " SENTINELAI SHUTDOWN SUCCESSFUL" -ForegroundColor Green
    Write-Host "============================================" -ForegroundColor Cyan

}
else {

    Write-Host "`nSHUTDOWN COMPLETED WITH WARNINGS" -ForegroundColor Yellow

    exit 1

}

Write-Host "Database and trained models preserved."
Write-Host "Externally started Ollama service preserved."