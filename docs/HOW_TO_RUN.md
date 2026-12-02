# How to run

## Godot (this machine)

Executable (Godot **4.4+**; this install is Steam **4.7.2**):

`D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`

**Run the game:**

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "C:\Users\Samuel\Documents\Mars\Watney-Protocol\game"
```

Or open `game/project.godot` in the editor and press **F5** (Play).

## Tests (headless)

From PowerShell (this machine). Expect printed `PASS` lines and process exit code **0**.
Point `--path` at **this checkout’s** `game` folder (primary or a git worktree):

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "C:\Users\Samuel\Documents\Mars\Watney-Protocol-c5-worktree\game" --headless -s res://tests/run_tests.gd
```

Script: `game/tests/run_tests.gd` (A3 harness + B2 conservation + C5 instrument gating). Non-zero exit means one or more asserts failed.

## Archive

Old builds: `C:\Users\Samuel\Documents\Mars\Watney-Protocol_archive_2026-12-01`
