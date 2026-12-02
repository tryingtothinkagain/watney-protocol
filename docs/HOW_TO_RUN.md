# How to run

## Godot (this machine)

Executable (Godot **4.4+**; this install is Steam **4.7.2**):

`D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe`

Use the worktree you are editing — do not switch the primary checkout’s branch under other agents.

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "C:\Users\Samuel\Documents\Mars\Watney-Protocol-b1-worktree\game"
```

## Tests (headless)

Expect `PASS` lines for B1 time hooks and process exit code **0**:

```powershell
& "D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe" --path "C:\Users\Samuel\Documents\Mars\Watney-Protocol-b1-worktree\game" --headless -s res://tests/run_tests.gd
```

Script: `game/tests/run_tests.gd`.

## Archive

Old builds: `C:\Users\Samuel\Documents\Mars\Watney-Protocol_archive_2026-12-01`
