param(
    [string]$Filter = "test_*.gd"
)

$ErrorActionPreference = "Continue"
$godot = "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
$repoRoot = Split-Path -Parent $PSScriptRoot
$gameDir  = Join-Path $repoRoot "game"
$testDir  = Join-Path $gameDir "tests"

if (-not (Test-Path $godot)) {
    Write-Error "Godot binary not found at: $godot"
    exit 1
}

$tests = Get-ChildItem -Path $testDir -Filter $Filter -File | Sort-Object Name
if (-not $tests) {
    Write-Error "No test scripts matched '$Filter' in $testDir"
    exit 1
}

$passed = 0
$failed = @()

foreach ($t in $tests) {
    $resPath = "res://tests/$($t.Name)"
    $outFile = Join-Path $env:TEMP "wp_test_$($t.BaseName)_out.txt"
    $errFile = Join-Path $env:TEMP "wp_test_$($t.BaseName)_err.txt"
    Remove-Item $outFile, $errFile -Force -ErrorAction SilentlyContinue

    Write-Host "=== Running $($t.Name) ===" -ForegroundColor Cyan
    $proc = Start-Process -FilePath $godot `
        -ArgumentList @("--headless", "--path", $gameDir, "-s", $resPath) `
        -Wait -PassThru -NoNewWindow `
        -RedirectStandardOutput $outFile `
        -RedirectStandardError $errFile

    if (Test-Path $outFile) {
        $out = Get-Content $outFile -Raw
        if ($out) { Write-Host $out.TrimEnd() }
    }
    if (Test-Path $errFile) {
        $err = Get-Content $errFile -Raw
        if ($err) { Write-Host $err.TrimEnd() -ForegroundColor Yellow }
    }
    Remove-Item $outFile, $errFile -Force -ErrorAction SilentlyContinue

    if ($proc.ExitCode -eq 0) {
        Write-Host "PASS: $($t.Name)" -ForegroundColor Green
        $passed++
    } else {
        Write-Host "FAIL: $($t.Name) (exit $($proc.ExitCode))" -ForegroundColor Red
        $failed += $t.Name
    }
}

Write-Host ""
Write-Host "Summary: $passed/$($tests.Count) passed." -ForegroundColor $(if ($failed.Count -eq 0) { "Green" } else { "Red" })
if ($failed.Count -gt 0) {
    Write-Host "Failed: $($failed -join ', ')" -ForegroundColor Red
    exit 1
}
exit 0
