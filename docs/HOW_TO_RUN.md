# How to run

## Godot (this machine)

Executable (Godot **4.4+**; this install is Steam **4.7.2**):

`D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`

Use the worktree you are editing — do not switch the primary checkout’s branch under other agents.

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "C:\Users\Samuel\Documents\Mars\Watney-Protocol-d6-worktree\game"
```

Or open that worktree’s `game/project.godot` in the editor and press **F5** (Play).

## Tests (headless)

Expect printed `PASS` lines and process exit code **0**:

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "C:\Users\Samuel\Documents\Mars\Watney-Protocol-d6-worktree\game" --headless -s res://tests/run_tests.gd
```

Script: `game/tests/run_tests.gd` (A3 harness + B2 conservation + B1 time hooks + D6 dry-tank interrupt). Non-zero exit means one or more asserts failed.

## Archive

Old builds: `C:\Users\Samuel\Documents\Mars\Watney-Protocol_archive_2026-12-01`
