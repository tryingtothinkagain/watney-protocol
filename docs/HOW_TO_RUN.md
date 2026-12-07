# How to run

## Godot Engine

- **Installed binary (Windows / Steam):** `D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe` (Godot **4.7.2.stable.steam**, Forward+).
- **Project path:** `C:\Users\Samuel\Documents\Mars\Watney-Protocol\game`

### Quick launch (recommended)

Use [`tools/launch.ps1`](../tools/launch.ps1) from PowerShell:

```powershell
# Launch main build (H1-H3 + H2 Player Lab hydroponics)
powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target main

# Launch NPC morning routine test worktree
powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target npc

# Launch NPC character studio preview worktree
powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target npc-studio
```

> **Agent rule:** Launch the relevant target at the end of every game/code change for director inspection (`D-013`).

## Headless Tests

Run the unified headless test suite via [`tools/run_tests.ps1`](../tools/run_tests.ps1):

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\run_tests.ps1
```

Or run an individual Godot headless test directly:

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --headless --path game -s res://tests/test_hydro_sim.gd
```

## Archive

Prior pre-reset tree (do not reuse without director approval): `C:\Users\Samuel\Documents\Mars\Watney-Protocol_archive_2026-12-01`
