# Pipeline B — Webcam-to-Astra-6.3 Mocap Pipeline (`tools/mocap/`)

Drop any short (5–15 s, 720p) Logitech webcam recording (`.mp4`, `.mov`, `.mkv`) into:
```text
C:\Users\Samuel\Documents\Mars\Blender Toys\mocap_video\
```

## Quick Usage
```powershell
# 1. Convert webcam clip -> contact sheet -> Astra 6.3 keyframes -> Blender 5.3.1 shared AnimationLibrary
py -3 tools/mocap/video_to_anim.py `
    --video "C:\Users\Samuel\Documents\Mars\Blender Toys\mocap_video\probe_cal.mp4" `
    --name probe_calibrate `
    --fps 30

# 2. Review immediately on the Unskinned 53-Bone Skeleton (and side-by-side on skinned Harlan!)
powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target skeleton-review
```

## Fast Rebuild After Dropping New Mixamo `.fbx` Clips
Whenever you add new Mixamo `.fbx` clips to `01_harlan\` or `02_crew\`, rebuild the shared 53-bone animation library in ~12 seconds (zero character mesh or texture re-baking!):
```powershell
& "C:\Steam\steamapps\common\Blender\blender.exe" --background --python tools/blender/build_shared_anim_library.py
```

## Options & Offline Verification
- `--loop`: mark the synthesized mocap clip as looping (`LOOP_LINEAR`).
- `--dry-run`: decode video & generate the 4×4 timestamped contact sheet only (skips Codex & Blender).
- `--self-test`: offline end-to-end verification (contact sheet + JSON schema validation + real Blender 5.3.1 bake to a temp GLB).
- **Optional 3D Pose Boost:** `py -3 -m pip install mediapipe opencv-python` enables automatic 30 fps 3D world pose landmarks (`*_landmarks.json`) alongside the contact sheet; without them, the tool automatically falls back cleanly to Blender 5.3.1's built-in video decoder + contact-sheet synthesis.
