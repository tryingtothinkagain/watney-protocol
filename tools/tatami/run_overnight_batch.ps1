<#
.SYNOPSIS
    One-click headless Comfy-Tatami overnight PBR batch runner (Windows PowerShell 5.1).

.DESCRIPTION
    Checks whether ComfyUI is already serving on http://127.0.0.1:<Port>. If not, starts
    D:\ComfyUI\start_comfy_rocm.ps1 headless with verified AMD RX 6750 XT ROCm 7.14 + MIOpen
    GEMM flags, waits until healthy, runs tools\tatami\run_tatami_batch.py with live per-material
    progress & ETA, and cleanly tears down any ComfyUI process tree it spawned inside a finally block.

.EXAMPLE
    .\tools\tatami\run_overnight_batch.ps1 -InputPath .\seed_textures -OutputDir D:\tatami_out
.EXAMPLE
    .\tools\tatami\run_overnight_batch.ps1 -InputPath .\rock.png -OutputDir D:\tatami_out -Size 1024 -NoSeamless
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,

    [Parameter(Mandatory = $true)]
    [string]$OutputDir,

    [int]$Size = 1024,
    [string]$Name = "",
    [switch]$Recursive,
    [switch]$NoSeamless,
    [switch]$NoSkipExisting,
    [switch]$NoPackGodotOrm,
    [switch]$NoContactSheet,
    [switch]$InvertNormalY,
    [switch]$FailFast,
    [string]$ComfyDir = "D:\ComfyUI",
    [int]$Port = 8188,
    [switch]$KeepServer,
    [string[]]$ExtraArgs = @()
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BatchPy = Join-Path $ScriptDir "run_tatami_batch.py"
$VenvPy = Join-Path $ComfyDir "venv\Scripts\python.exe"
$StartComfyPs1 = Join-Path $ComfyDir "start_comfy_rocm.ps1"
$BaseUrl = "http://127.0.0.1:$Port"

if (-not (Test-Path $BatchPy)) {
    throw "Missing batch runner: $BatchPy"
}
if (-not (Test-Path $VenvPy)) {
    throw "Missing ComfyUI Python venv: $VenvPy (expected ComfyUI installed at $ComfyDir)"
}
if (-not (Test-Path $InputPath)) {
    throw "Input path does not exist: $InputPath"
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

function Test-ComfyReady {
    param([string]$Url)
    try {
        $resp = Invoke-WebRequest -Uri "$Url/system_stats" -UseBasicParsing -TimeoutSec 3
        return ($resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

$StartedProc = $null
$ExitCode = 0

try {
    if (Test-ComfyReady -Url $BaseUrl) {
        Write-Host "[tatami] Reusing already-running ComfyUI server at $BaseUrl" -ForegroundColor Cyan
    } else {
        if (-not (Test-Path $StartComfyPs1)) {
            throw "Missing ROCm ComfyUI launcher: $StartComfyPs1"
        }
        $LogOut = Join-Path $OutputDir "comfy_server.stdout.log"
        $LogErr = Join-Path $OutputDir "comfy_server.stderr.log"
        Write-Host "[tatami] Starting ComfyUI ROCm server on $BaseUrl (logs: $OutputDir\comfy_server.*.log)..." -ForegroundColor Cyan

        $psArgs = @(
            "-NoProfile",
            "-ExecutionPolicy", "Bypass",
            "-File", "`"$StartComfyPs1`"",
            "-Listen", "127.0.0.1",
            "-Port", "$Port"
        )
        $StartedProc = Start-Process -FilePath "powershell.exe" `
            -ArgumentList $psArgs `
            -WorkingDirectory $ComfyDir `
            -WindowStyle Hidden `
            -RedirectStandardOutput $LogOut `
            -RedirectStandardError $LogErr `
            -PassThru

        $Deadline = (Get-Date).AddSeconds(120)
        $Ready = $false
        while ((Get-Date) -lt $Deadline) {
            if ($StartedProc.HasExited) {
                Write-Host "[tatami] ComfyUI exited early with code $($StartedProc.ExitCode). Tail of stderr:" -ForegroundColor Red
                if (Test-Path $LogErr) { Get-Content $LogErr -Tail 30 | Write-Host }
                throw "ComfyUI server failed to start."
            }
            if (Test-ComfyReady -Url $BaseUrl) {
                $Ready = $true
                break
            }
            Start-Sleep -Milliseconds 500
        }
        if (-not $Ready) {
            throw "Timed out waiting 120s for ComfyUI server at $BaseUrl"
        }
        Write-Host "[tatami] ComfyUI server is healthy at $BaseUrl (launcher PID $($StartedProc.Id))." -ForegroundColor Green
    }

    $pyArgs = @(
        $BatchPy,
        "--input", $InputPath,
        "--output", $OutputDir,
        "--size", "$Size",
        "--comfy-url", $BaseUrl
    )
    if ($Name -ne "") { $pyArgs += @("--name", $Name) }
    if ($Recursive) { $pyArgs += "--recursive" }
    if ($NoSeamless) { $pyArgs += "--no-seamless" } else { $pyArgs += "--seamless" }
    if ($NoSkipExisting) { $pyArgs += "--no-skip-existing" } else { $pyArgs += "--skip-existing" }
    if ($NoPackGodotOrm) { $pyArgs += "--no-pack-godot-orm" } else { $pyArgs += "--pack-godot-orm" }
    if ($NoContactSheet) { $pyArgs += "--no-contact-sheet" } else { $pyArgs += "--contact-sheet" }
    if ($InvertNormalY) { $pyArgs += "--invert-normal-y" } else { $pyArgs += "--no-invert-normal-y" }
    if ($FailFast) { $pyArgs += "--fail-fast" }
    if ($ExtraArgs.Count -gt 0) { $pyArgs += $ExtraArgs }

    Write-Host "[tatami] Running batch extractor..." -ForegroundColor Cyan
    & $VenvPy @pyArgs
    $ExitCode = $LASTEXITCODE
}
finally {
    if ($null -ne $StartedProc -and -not $KeepServer) {
        Write-Host "[tatami] Shutting down temporary ComfyUI process tree (PID $($StartedProc.Id))..." -ForegroundColor Yellow
        & taskkill.exe /PID $StartedProc.Id /T /F 2>&1 | Out-Null
        if (-not $StartedProc.HasExited) {
            Stop-Process -Id $StartedProc.Id -Force -ErrorAction SilentlyContinue
        }
        Write-Host "[tatami] ComfyUI server cleanly terminated." -ForegroundColor Green
    }
}

exit $ExitCode
