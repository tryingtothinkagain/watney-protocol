param(
    [ValidateSet("main", "npc", "npc-studio", "skeleton-review")]
    [string]$Target = "main"
)

$ErrorActionPreference = "Stop"
$godot = "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"
$root  = "C:\Users\Samuel\Documents\Mars"

if (-not (Test-Path $godot)) {
    throw "Godot binary not found at: $godot"
}

$launchArgs = switch ($Target) {
    "main"            { @("--path", "$root\Watney-Protocol\game") }
    "npc"             { @("--path", "$root\Watney-Protocol-npc-routines\game", "res://scenes/main.tscn", "--", "--watch-npc", "--sleep-sec=3.0") }
    "npc-studio"      { @("--path", "$root\Watney-Protocol-npc-visuals\game", "--resolution", "1600x960", "res://scenes/npc/crew_visual_preview.tscn", "--", "--play-routine") }
    "skeleton-review" { @("--path", "$root\Watney-Protocol\game", "--resolution", "1600x960", "res://scenes/npc/skeleton_review_sandbox.tscn") }
}

Write-Host "Launching Watney Protocol ($Target)..." -ForegroundColor Cyan
Start-Process -FilePath $godot -ArgumentList $launchArgs
