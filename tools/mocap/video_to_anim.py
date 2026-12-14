#!/usr/bin/env python3
"""
Watney Protocol — Pipeline B Webcam-to-Astra-6.3 Mocap Pipeline

Turns any 5-15 s 720p webcam clip (.mp4 / .mov / .mkv) into a grounded 53-bone
`rig.game_engine` animation inside `game/assets/npc/animations/crew_shared_anims.glb`:

  Step 1: Extract evenly spaced frames (cv2 -> ffmpeg -> Blender 5.3.1 native movieclip)
          and render a labeled 4x4 timestamped contact sheet PNG.
  Step 2: Optional local 3D pose landmarks via MediaPipe (graceful fallback if absent).
  Step 3: Synthesize a validated 30 fps `<name>.anim.json` via Astra 6.3 (`codex.exe exec -i`).
  Step 4: Bake & ground (`sole_y = 0.000 m`) via `tools/blender/build_shared_anim_library.py`.

Examples:
  py -3 tools/mocap/video_to_anim.py --self-test
  py -3 tools/mocap/video_to_anim.py --video "C:\\Users\\Samuel\\Documents\\Mars\\Blender Toys\\mocap_video\\probe_cal.mp4" --name probe_calibrate --fps 30
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
BLENDER_EXE = Path(r"C:\Steam\steamapps\common\Blender\blender.exe")
CODEX_EXE = Path(r"C:\Users\Samuel\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe")
SHARED_LIB_SCRIPT = REPO_ROOT / "tools" / "blender" / "build_shared_anim_library.py"
MOCAP_ROOT = REPO_ROOT.parent / "Blender Toys" / "mocap_video"
BAKED_DIR = MOCAP_ROOT / "baked"

VALID_GAME_ENGINE_BONES = {
    "Root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
    "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
    "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
    "thigh_l", "calf_l", "foot_l", "ball_l",
    "thigh_r", "calf_r", "foot_r", "ball_r",
    "thumb_01_l", "thumb_02_l", "thumb_03_l",
    "index_01_l", "index_02_l", "index_03_l",
    "middle_01_l", "middle_02_l", "middle_03_l",
    "ring_01_l", "ring_02_l", "ring_03_l",
    "pinky_01_l", "pinky_02_l", "pinky_03_l",
    "thumb_01_r", "thumb_02_r", "thumb_03_r",
    "index_01_r", "index_02_r", "index_03_r",
    "middle_01_r", "middle_02_r", "middle_03_r",
    "ring_01_r", "ring_02_r", "ring_03_r",
    "pinky_01_r", "pinky_02_r", "pinky_03_r",
}


# ---------------------------------------------------------------------------
# Step 1: Video Frame Extraction (cv2 -> ffmpeg -> Blender 5.3.1 Native)
# ---------------------------------------------------------------------------
def _extract_frames_cv2(video_path: Path, count: int):
    import cv2  # type: ignore

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"cv2 failed to open {video_path}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    duration = max(0.2, (total - 1) / max(fps, 1.0)) if total > 1 else 2.0
    indices = np.linspace(0, max(total - 1, 0), count).round().astype(int)
    frames = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ok, bgr = cap.read()
        if not ok:
            continue
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        frames.append((float(idx) / max(fps, 1.0), Image.fromarray(rgb)))
    cap.release()
    return frames, duration, fps


def _extract_frames_ffmpeg(video_path: Path, count: int, work_dir: Path):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not on PATH")
    duration = 3.0
    fps = 30.0
    if ffprobe:
        probe = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "format=duration:stream=r_frame_rate", "-of", "json", str(video_path)],
            capture_output=True, text=True, check=False,
        )
        if probe.returncode == 0:
            meta = json.loads(probe.stdout)
            duration = float(meta.get("format", {}).get("duration") or duration)
    out_pat = work_dir / "frame_%03d.png"
    sample_fps = max(0.5, count / max(duration, 0.25))
    subprocess.run(
        [ffmpeg, "-y", "-i", str(video_path), "-vf", f"fps={sample_fps:.4f}", "-vframes", str(count), str(out_pat)],
        check=True, capture_output=True,
    )
    pngs = sorted(work_dir.glob("frame_*.png"))[:count]
    frames = []
    for i, p in enumerate(pngs):
        t = duration * (i / max(len(pngs) - 1, 1))
        frames.append((t, Image.open(p).convert("RGB")))
    return frames, duration, fps


def _extract_frames_blender(video_path: Path, count: int, work_dir: Path):
    """Zero-dependency fallback using Blender 5.3.1's built-in FFmpeg movieclip decoder."""
    if not BLENDER_EXE.exists():
        raise RuntimeError(f"Blender not found at {BLENDER_EXE}")
    helper_py = work_dir / "extract_movieclip.py"
    meta_json = work_dir / "movieclip_meta.json"
    helper_py.write_text(
        f"""
import bpy, json
from pathlib import Path

clip = bpy.data.movieclips.load(r"{str(video_path)}")
total = max(1, int(clip.frame_duration))
fps = float(clip.fps or 30.0)
dur = max(0.2, (total - 1) / max(fps, 1.0))
count = {int(count)}
scene = bpy.context.scene
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"

seq = scene.sequence_editor_create()
strip = seq.sequences.new_movie("Clip", r"{str(video_path)}", 1, 1)
scene.render.resolution_x = clip.size[0]
scene.render.resolution_y = clip.size[1]
scene.render.resolution_percentage = 50
out_entries = []
for i in range(count):
    f = 1 + round((total - 1) * (i / max(count - 1, 1)))
    scene.frame_set(int(f))
    out_p = Path(r"{str(work_dir)}") / f"bl_frame_{{i:03d}}.png"
    scene.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    out_entries.append({{"time": (f - 1) / max(fps, 1.0), "path": str(out_p)}})
Path(r"{str(meta_json)}").write_text(json.dumps({{"duration": dur, "fps": fps, "frames": out_entries}}))
""",
        encoding="utf-8",
    )
    subprocess.run([str(BLENDER_EXE), "--background", "--python", str(helper_py)], check=True)
    meta = json.loads(meta_json.read_text(encoding="utf-8"))
    frames = [(float(e["time"]), Image.open(e["path"]).convert("RGB")) for e in meta["frames"]]
    return frames, float(meta["duration"]), float(meta["fps"])


def extract_video_frames(video_path: Path, count: int, work_dir: Path):
    for name, fn in (
        ("cv2", lambda: _extract_frames_cv2(video_path, count)),
        ("ffmpeg", lambda: _extract_frames_ffmpeg(video_path, count, work_dir)),
        ("blender", lambda: _extract_frames_blender(video_path, count, work_dir)),
    ):
        try:
            frames, dur, fps = fn()
            if frames:
                print(f"[Mocap] Decoded {len(frames)} frames ({dur:.2f}s @ {fps:.1f}fps) via {name}")
                return frames, dur, fps
        except Exception as exc:
            print(f"[Mocap] Decoder '{name}' unavailable/skipped: {exc}")
    raise RuntimeError(f"Could not decode video {video_path} via cv2, ffmpeg, or Blender 5.3.1")


def build_contact_sheet(frames, out_png: Path, cols: int = 4, cell_w: int = 384, cell_h: int = 216):
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (18, 22, 28))
    draw = ImageDraw.Draw(sheet)
    for idx, (t_sec, img) in enumerate(frames):
        r, c = divmod(idx, cols)
        thumb = img.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        x0, y0 = c * cell_w, r * cell_h
        sheet.paste(thumb, (x0, y0))
        # Crisp timestamp badge in top-left of every cell
        draw.rectangle([x0 + 6, y0 + 6, x0 + 132, y0 + 28], fill=(10, 14, 20))
        draw.text((x0 + 12, y0 + 11), f"#{idx+1:02d}  t={t_sec:5.2f}s", fill=(110, 235, 255))
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(55, 72, 88), width=1)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    print(f"[Mocap] Rendered {cols}x{rows} timestamped contact sheet -> {out_png}")
    return out_png


# ---------------------------------------------------------------------------
# Step 2: Optional Local MediaPipe 3D World Pose Tracking
# ---------------------------------------------------------------------------
def try_extract_mediapipe_landmarks(video_path: Path, out_json: Path, target_fps: int = 30):
    try:
        import cv2  # type: ignore
        import mediapipe as mp  # type: ignore
    except ImportError:
        print("[Mocap] MediaPipe/OpenCV not installed -> contact-sheet-only mode (optional: py -3 -m pip install mediapipe opencv-python)")
        return None

    pose = mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1, min_detection_confidence=0.5)
    cap = cv2.VideoCapture(str(video_path))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or target_fps)
    samples = []
    fi = 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)
        if res.pose_world_landmarks:
            pts = [[round(lm.x, 4), round(-lm.y, 4), round(lm.z, 4)] for lm in res.pose_world_landmarks.landmark]
            samples.append({"t": round(fi / max(fps, 1.0), 4), "world_landmarks": pts})
        fi += 1
    cap.release()
    pose.close()
    out_json.write_text(json.dumps({"fps": fps, "samples": samples}), encoding="utf-8")
    print(f"[Mocap] Extracted {len(samples)} MediaPipe 3D pose frames -> {out_json}")
    return out_json


# ---------------------------------------------------------------------------
# Step 3: Schema Validation & Astra 6.3 Keyframe Synthesis
# ---------------------------------------------------------------------------
def validate_anim_json(doc: dict):
    if not isinstance(doc, dict):
        raise ValueError("Root JSON must be an object")
    for req in ("name", "fps", "duration", "keyframes"):
        if req not in doc:
            raise ValueError(f"Missing required field '{req}'")
    kfs = doc["keyframes"]
    if not isinstance(kfs, list) or len(kfs) < 2:
        raise ValueError("keyframes must be a list with at least 2 entries")
    prev_t = -1.0
    for i, kf in enumerate(kfs):
        t = float(kf["time"])
        if t < prev_t:
            raise ValueError(f"Keyframe {i} time {t} is out of order (< {prev_t})")
        prev_t = t
        if "pelvis_offset" in kf and len(kf["pelvis_offset"]) != 3:
            raise ValueError(f"Keyframe {i} pelvis_offset must have 3 floats")
        for b, eul in (kf.get("bones_euler_deg") or {}).items():
            if b not in VALID_GAME_ENGINE_BONES:
                raise ValueError(f"Unknown rig.game_engine bone '{b}' in keyframe {i}")
            if len(eul) != 3:
                raise ValueError(f"Bone '{b}' Euler must have 3 angles [rx, ry, rz]")
        for b, q in (kf.get("bones_quat_xyzw") or {}).items():
            if b not in VALID_GAME_ENGINE_BONES:
                raise ValueError(f"Unknown rig.game_engine bone '{b}' in keyframe {i}")
            if len(q) != 4:
                raise ValueError(f"Bone '{b}' quat must have 4 floats [x, y, z, w]")
    return True


def synthesize_with_astra(contact_sheet: Path, clip_name: str, duration: float, fps: int, loop: bool, landmarks_json: Path | None, out_anim_json: Path):
    if not CODEX_EXE.exists():
        raise RuntimeError(f"Codex CLI not found at {CODEX_EXE}")

    landmark_note = (
        f"\nQuantitative MediaPipe 3D world landmarks are also available at: {landmarks_json}"
        if landmarks_json is not None else "\n(No MediaPipe landmarks — synthesize directly from the timestamped contact sheet.)"
    )
    prompt = f"""You are a Senior Character Animator synthesizing a clean, grounded 30 fps skeletal animation JSON for Watney Protocol (Godot 4.8).

Inspect the attached timestamped contact sheet (`{contact_sheet.name}`) showing a human performing the action `{clip_name}` over `{duration:.2f}s`.{landmark_note}

### Exact `rig.game_engine` Coordinate & Bone Contract
- Right-handed Godot space: `+X` = character's RIGHT, `+Y` = UP, `-Z` = character's FORWARD.
- Identity rest pose (A-pose, arms ~42 deg down at sides): `[0, 0, 0]` Euler degrees = neutral standing A-pose.
  - `+rx` pitches nose/limb UP/BACK, `-rx` pitches FORWARD/DOWN.
  - `+ry` yaws LEFT, `-ry` yaws RIGHT.
  - `+rz` rolls left ear toward left shoulder.
- Allowed bone names (53-bone `rig.game_engine`):
  `pelvis`, `spine_01`, `spine_02`, `spine_03`, `neck_01`, `head`,
  `clavicle_l/r`, `upperarm_l/r`, `lowerarm_l/r`, `hand_l/r`,
  `thigh_l/r`, `calf_l/r`, `foot_l/r`, `ball_l/r`,
  `thumb/index/middle/ring/pinky_01..03_l/r`.

### Output ONLY a Raw Valid JSON Object (No Markdown Prose Outside the JSON)
```json
{{
  "name": "{clip_name}",
  "fps": {fps},
  "duration": {duration:.2f},
  "loop": {str(loop).lower()},
  "strip_horizontal_root": false,
  "notes": "Brief note on motion feel, hand props, or occlusion",
  "keyframes": [
    {{
      "time": 0.0,
      "pelvis_offset": [0.0, 0.0, 0.0],
      "bones_euler_deg": {{
        "spine_02": [0.0, 0.0, 0.0]
      }}
    }}
  ]
}}
```
Author 8 to 16 crisp, anatomically grounded keyframes spanning `0.0` to `{duration:.2f}s` matching the contact sheet timing and weight. Output ONLY valid JSON.
"""
    reply_path = out_anim_json.with_suffix(".codex_raw.txt")
    proc = subprocess.run(
        [
            str(CODEX_EXE), "exec",
            "-C", str(REPO_ROOT),
            "-s", "read-only",
            "--config", 'approval_policy="never"',
            "-i", str(contact_sheet),
            "-o", str(reply_path),
            "-",
        ],
        input=prompt, text=True, check=True,
    )
    raw = reply_path.read_text(encoding="utf-8").strip()
    # Extract JSON block if wrapped in ```json ... ```
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        raise ValueError(f"Astra 6.3 reply did not contain a JSON object:\n{raw[:400]}")
    doc = json.loads(m.group(0))
    doc["name"] = clip_name
    validate_anim_json(doc)
    out_anim_json.parent.mkdir(parents=True, exist_ok=True)
    out_anim_json.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print(f"[Mocap] Validated Astra 6.3 keyframe JSON ({len(doc['keyframes'])} keyframes) -> {out_anim_json}")
    return out_anim_json


# ---------------------------------------------------------------------------
# Step 4: Bake into Shared 53-Bone Animation Library via Blender 5.3.1
# ---------------------------------------------------------------------------
def bake_shared_library(out_glb: Path | None = None, extra_json: Path | None = None):
    cmd = [str(BLENDER_EXE), "--background", "--python", str(SHARED_LIB_SCRIPT)]
    extra_args = []
    if out_glb is not None:
        extra_args.extend(["--out", str(out_glb)])
    if extra_json is not None:
        extra_args.extend(["--extra-json", str(extra_json)])
    if extra_args:
        cmd.append("--")
        cmd.extend(extra_args)
    print(f"[Mocap] Baking shared 53-bone animation library via Blender 5.3.1...")
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# Self-Test Mode (Zero Live Webcam Needed, Zero Codex Credits Burned!)
# ---------------------------------------------------------------------------
def run_self_test():
    print("=== Pipeline B Webcam-to-Anim Self-Test ===")
    with tempfile.TemporaryDirectory(prefix="wp_mocap_selftest_") as td:
        tmp = Path(td)
        # 1. Generate synthetic 16-frame contact sheet & verify Pillow rendering
        frames = []
        for i in range(16):
            t = i * (2.4 / 15.0)
            img = Image.new("RGB", (320, 180), (24 + i * 3, 34 + i * 2, 46))
            d = ImageDraw.Draw(img)
            cx = 160 + int(25 * math.sin(t * 2.5))
            d.ellipse([cx - 18, 22, cx + 18, 58], fill=(210, 185, 160))
            d.line([cx, 58, cx, 120], fill=(120, 175, 130), width=6)
            arm_y = 85 - int(28 * math.sin(math.pi * i / 15.0))
            d.line([cx, 72, cx + 48, arm_y], fill=(210, 185, 160), width=5)
            frames.append((t, img))
        sheet_png = build_contact_sheet(frames, tmp / "selftest_contact_sheet.png", cols=4)
        assert sheet_png.exists() and sheet_png.stat().st_size > 10_000, "Contact sheet PNG invalid"

        # 2. Generate & validate realistic 53-bone *.anim.json (simulated probe calibration reach)
        sample_doc = {
            "name": "selftest_probe_reach",
            "fps": 30,
            "duration": 2.4,
            "loop": True,
            "strip_horizontal_root": False,
            "notes": "Self-test synthetic probe calibration reach motion",
            "keyframes": [
                {"time": 0.0, "pelvis_offset": [0.0, 0.0, 0.0], "bones_euler_deg": {"spine_02": [0.0, 0.0, 0.0], "upperarm_r": [0.0, 0.0, -35.0], "lowerarm_r": [-20.0, 0.0, 0.0]}},
                {"time": 0.8, "pelvis_offset": [0.0, -0.012, 0.0], "bones_euler_deg": {"spine_02": [-6.0, 4.0, 0.0], "upperarm_r": [-42.0, 12.0, -18.0], "lowerarm_r": [-55.0, 8.0, 0.0], "head": [-8.0, 4.0, 0.0]}},
                {"time": 1.6, "pelvis_offset": [0.0, -0.010, 0.0], "bones_euler_deg": {"spine_02": [-5.0, 2.0, 0.0], "upperarm_r": [-38.0, 16.0, -15.0], "lowerarm_r": [-48.0, 12.0, 0.0], "head": [-6.0, 2.0, 0.0]}},
                {"time": 2.4, "pelvis_offset": [0.0, 0.0, 0.0], "bones_euler_deg": {"spine_02": [0.0, 0.0, 0.0], "upperarm_r": [0.0, 0.0, -35.0], "lowerarm_r": [-20.0, 0.0, 0.0]}},
            ],
        }
        validate_anim_json(sample_doc)
        anim_json = tmp / "selftest_probe_reach.anim.json"
        anim_json.write_text(json.dumps(sample_doc, indent=2), encoding="utf-8")
        print(f"  OK: JSON schema validated ({anim_json.name})")

        # 3. Verify real Blender 5.3.1 bake into an isolated temporary GLB (zero prod pollution!)
        tmp_glb = tmp / "selftest_shared_anims.glb"
        bake_shared_library(out_glb=tmp_glb, extra_json=anim_json)
        manifest = json.loads(tmp_glb.with_suffix(".manifest.json").read_text(encoding="utf-8"))
        assert tmp_glb.exists() and tmp_glb.stat().st_size > 100_000, "Baked self-test GLB missing/too small"
        assert "selftest_probe_reach" in manifest["clips"], "Self-test clip missing from baked manifest"
        sole_mm = manifest["clips"]["selftest_probe_reach"]["sole_contact_mm"]
        assert abs(sole_mm[0]) < 0.5 and abs(sole_mm[1]) < 0.5, f"Sole grounding drift: {sole_mm}"
        print(f"  OK: Blender 5.3.1 baked 'selftest_probe_reach' cleanly (sole={sole_mm} mm, {manifest['clip_count']} total clips)")
    print("PASS: video_to_anim.py --self-test succeeded cleanly!")


def main():
    parser = argparse.ArgumentParser(description="Watney Protocol Webcam-to-Astra-6.3 Mocap Pipeline")
    parser.add_argument("--video", type=Path, help="Path to 720p webcam .mp4/.mov/.mkv video")
    parser.add_argument("--name", type=str, help="Output animation clip name (e.g. probe_calibrate)")
    parser.add_argument("--fps", type=int, default=30, help="Target animation FPS (default 30)")
    parser.add_argument("--frames", type=int, default=16, help="Contact sheet frame count (default 16 = 4x4)")
    parser.add_argument("--loop", action="store_true", help="Mark synthesized clip as looping")
    parser.add_argument("--dry-run", action="store_true", help="Extract frames & contact sheet only (skip Codex & Blender)")
    parser.add_argument("--self-test", action="store_true", help="Run full offline pipeline self-test")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    if not args.video or not args.name:
        parser.error("--video and --name are required unless --self-test is passed")
    if not args.video.exists():
        raise FileNotFoundError(f"Video not found: {args.video}")

    clip_name = re.sub(r"[^a-z0-9_]+", "_", args.name.strip().lower()).strip("_")
    work_dir = MOCAP_ROOT / "work" / clip_name
    work_dir.mkdir(parents=True, exist_ok=True)
    BAKED_DIR.mkdir(parents=True, exist_ok=True)

    frames, duration, _ = extract_video_frames(args.video, args.frames, work_dir)
    contact_sheet = build_contact_sheet(frames, work_dir / f"{clip_name}_contact_sheet.png", cols=4)
    landmarks_json = try_extract_mediapipe_landmarks(args.video, work_dir / f"{clip_name}_landmarks.json", target_fps=args.fps)

    if args.dry_run:
        print(f"[Mocap] Dry-run complete! Contact sheet ready at: {contact_sheet}")
        return

    out_anim_json = BAKED_DIR / f"{clip_name}.anim.json"
    synthesize_with_astra(contact_sheet, clip_name, duration, args.fps, args.loop, landmarks_json, out_anim_json)
    bake_shared_library()
    print("\n=== READY TO REVIEW ON UNSKINNED SKELETON ===")
    print(f"  Clip '{clip_name}' is now live in game/assets/npc/animations/crew_shared_anims.glb!")
    print(r"  Launch reviewer: powershell -ExecutionPolicy Bypass -File .\tools\launch.ps1 -Target skeleton-review")


if __name__ == "__main__":
    main()
