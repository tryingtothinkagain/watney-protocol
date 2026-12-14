#!/usr/bin/env python3
"""
Watney Protocol — Pipeline B Shared 53-Bone Animation Library Exporter (Blender 5.3.1)

Builds a lightweight skeleton-only animation pack (`game/assets/npc/animations/crew_shared_anims.glb`)
targeting our canonical 53-bone `rig.game_engine` skeleton (identity rest rotations, Godot -Z forward,
+Y up, +X right, feet at y = 0.000 m, reference height 1.810 m).

Automatically ingests & retargets ALL clips from:
  1. `C:/Users/Samuel/Documents/Mars/Blender Toys/01_harlan/` (Harlan core clips)
  2. `C:/Users/Samuel/Documents/Mars/Blender Toys/02_crew/`   (all crew Mixamo .fbx clips)
  3. `C:/Users/Samuel/Documents/Mars/Blender Toys/mocap_video/baked/` (all *.anim.json clips)

Run headless (~4-8 seconds — ZERO character mesh/Cycles baking!):
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/build_shared_anim_library.py
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_human_blender as P
import build_harlan_stage3 as H

DEFAULT_OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "animations" / "crew_shared_anims.glb"
TOYS_DIR = REPO_ROOT.parent / "Blender Toys"
MOCAP_BAKED_DIR = TOYS_DIR / "mocap_video" / "baked"
FPS = 30

# Keywords used to infer clip metadata for auto-discovered 02_crew/*.fbx clips
ONESHOT_KEYWORDS = ("start", "stop", "nod", "to_sit", "to_stand", "open", "close", "reach", "valve", "wave", "approve")
LOCOMOTION_KEYWORDS = ("walk", "run", "jog", "amble", "stride", "shuffle", "stair")


class CanonicalSkeletonFit:
    """Fast (~0.3s) canonical 53-bone rig.game_engine builder with ZERO mesh/texture baking."""

    def __init__(self):
        base, _, _ = P.parse_obj((H.DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((H.DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = H.cached_human(base)
        self.floor = float(self.dm[list(self.body), 1].min())
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.scale = (H.EYE - 0.034) / (np.mean(eyes, axis=0)[1] - self.floor)
        self.skin = self.metres(self.dm)
        self.arm, self.order, self.parents, self.bones, self.weights = P.build_game_engine_rig(
            self.skin, self.groups, self.indices, self.floor
        )
        self.arm.name = "CrewSkeleton"
        if len(self.order) != 53:
            raise ValueError(f"Expected 53 bones in rig.game_engine, got {len(self.order)}")

        # Approximate boot-sole contact pads (+34 mm sole thickness below bare foot) for exact y=0.000m grounding
        self.sole_samples = {}
        for side in ("l", "r"):
            f_pos = self.bones[f"foot_{side}"]
            b_pos = self.bones[f"ball_{side}"]
            # 6-point rigid boot last footprint (heel + mid + ball/toe, inner & outer edges) at y = 0.000 m
            heel_z = f_pos[2] + 0.055
            toe_z = b_pos[2] - 0.075
            mid_z = 0.5 * (heel_z + toe_z)
            half_w = 0.048
            pts = np.array([
                [f_pos[0] - half_w, 0.0, heel_z],
                [f_pos[0] + half_w, 0.0, heel_z],
                [f_pos[0] - half_w, 0.0, mid_z],
                [f_pos[0] + half_w, 0.0, mid_z],
                [b_pos[0] - half_w, 0.0, toe_z],
                [b_pos[0] + half_w, 0.0, toe_z],
            ], dtype=np.float64)
            self.sole_samples[f"foot_{side}"] = pts - f_pos

    def indices(self, group):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def metres(self, dm):
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        out[:, 1] += 0.034 - self.floor * self.scale
        return out


def add_proxy_skin_mesh(arm_obj):
    """Attach a minimal 1-triangle skinned proxy mesh so glTF 2.0 exports a genuine Godot Skeleton3D."""
    mesh = bpy.data.meshes.new("SkeletonProxyMesh")
    # Tiny degenerate triangle at origin (0, 0, 0)
    mesh.from_pydata([(0.0, 0.0, 0.0), (0.0001, 0.0, 0.0), (0.0, 0.0001, 0.0)], [], [(0, 1, 2)])
    mesh.uv_layers.new(name="UVMap")
    mesh.update()
    obj = bpy.data.objects.new("SkeletonProxy", mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = arm_obj
    vg = obj.vertex_groups.new(name="Root")
    vg.add([0, 1, 2], 1.0, "REPLACE")
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    return obj


def _infer_clip_flags(name):
    low = name.lower()
    is_oneshot = any(k in low for k in ONESHOT_KEYWORDS)
    is_loco = any(k in low for k in LOCOMOTION_KEYWORDS)
    return (not is_oneshot), is_loco


def _load_anim_json(path, fit):
    """Load and interpolate a Pipeline B *.anim.json keyframe file onto the 53-bone skeleton.

    Schema:
      {
        "name": "probe_calibrate",
        "fps": 30,
        "duration": 2.4,
        "loop": true,
        "strip_horizontal_root": false,
        "keyframes": [
          {
            "time": 0.0,
            "pelvis_offset": [0.0, 0.0, 0.0],
            "bones_euler_deg": {"spine_02": [5.0, 0.0, 0.0], "upperarm_r": [-25.0, 10.0, -35.0], ...},
            "bones_quat_xyzw": {"head": [0.0, 0.0, 0.0, 1.0]}  // optional alternative
          }
        ]
      }
    """
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    clip_name = str(doc.get("name") or Path(path).stem.replace(".anim", "")).strip()
    fps = int(doc.get("fps", FPS))
    loop = bool(doc.get("loop", True))
    strip_root = bool(doc.get("strip_horizontal_root", False))
    kfs = sorted(doc.get("keyframes", []), key=lambda k: float(k.get("time", 0.0)))
    if len(kfs) < 2:
        raise ValueError(f"{path}: requires at least 2 keyframes")

    duration = float(doc.get("duration", kfs[-1]["time"]))
    if duration <= 0.05:
        duration = max(0.5, float(kfs[-1]["time"]))
    frame_count = max(2, int(round(duration * fps)))
    valid_bones = set(fit.order)

    # Parse keyframe poses into (time, delta_xyz, {bone: quat_xyzw})
    parsed = []
    for kf in kfs:
        t = float(kf.get("time", 0.0))
        d = np.array(kf.get("pelvis_offset", [0.0, 0.0, 0.0]), dtype=np.float64)
        rot = {}
        for b, eul in (kf.get("bones_euler_deg") or {}).items():
            if b in valid_bones:
                rot[b] = P.quat_from_euler_xyz(float(eul[0]), float(eul[1]), float(eul[2]))
        for b, qv in (kf.get("bones_quat_xyzw") or {}).items():
            if b in valid_bones:
                q = np.array(qv, dtype=np.float64)
                n = np.linalg.norm(q)
                rot[b] = q / n if n > 1e-8 else P.quat_identity()
        parsed.append((t, d, rot))

    if loop and abs(parsed[-1][0] - duration) > 1e-4:
        parsed.append((duration, parsed[0][1].copy(), dict(parsed[0][2])))

    # Sample evenly at `fps` via smoothstep-slerp interpolation
    frames_rot = []
    deltas = []
    times = [p[0] for p in parsed]
    for fi in range(frame_count + 1):
        t = duration * (fi / frame_count)
        # Locate surrounding keyframes
        idx = 0
        while idx + 1 < len(times) - 1 and times[idx + 1] < t:
            idx += 1
        t0, d0, r0 = parsed[idx]
        t1, d1, r1 = parsed[min(idx + 1, len(parsed) - 1)]
        span = max(t1 - t0, 1e-6)
        u = float(np.clip((t - t0) / span, 0.0, 1.0))
        # Smooth cubic Hermite ease between sparse keyframes
        s = u * u * (3.0 - 2.0 * u)
        d_interp = d0 * (1.0 - s) + d1 * s
        r_interp = {}
        for b in fit.order:
            q0 = r0.get(b, P.quat_identity())
            q1 = r1.get(b, P.quat_identity())
            r_interp[b] = H.blend(q0, q1, s)
        frames_rot.append(r_interp)
        deltas.append(d_interp)

    deltas = np.array(deltas, dtype=np.float64)
    if strip_root:
        deltas[:, 0] -= np.mean(deltas[:, 0])
        deltas[:, 2] -= np.mean(deltas[:, 2])

    return clip_name, {
        "fps": float(fps),
        "frames_rot": frames_rot,
        "deltas": deltas,
        "duration": float(frame_count) / float(fps),
        "loop": loop,
        "source_name": Path(path).name,
        "source_kind": "mocap_json",
    }


def collect_all_clips(fit, extra_jsons=None):
    """Collect and retarget clips from 01_harlan/, 02_crew/, and mocap_video/baked/."""
    clips = {}

    # 1. Harlan Batch 1 (01_harlan/ prioritized via H.mixamo_files)
    harlan_files = H.mixamo_files()
    for clip_name, paths in harlan_files.items():
        _, is_looping, strip_root = H.CLIPS[clip_name]
        for p in paths:
            try:
                m = H.retarget_mixamo_fullbody(p, fit, is_looping, strip_root)
                m["loop"] = is_looping
                m["source_kind"] = "mixamo_harlan"
                clips[clip_name] = m
                print(
                    f"[SharedLib] {clip_name:26s} <- 01_harlan/{p.name} "
                    f"({len(m['frames_rot'])-1:3d}f @ {m['fps']:.0f}fps = {m['duration']:.3f}s, loop={is_looping})"
                )
                break
            except Exception as exc:
                print(f"[SharedLib] WARN skipping {p}: {exc!r}")

    # 2. Crew Core Library (02_crew/*.fbx — auto-discovers every Mixamo clip Samuel drops in!)
    crew_dir = TOYS_DIR / "02_crew"
    if crew_dir.exists():
        for p in sorted(crew_dir.rglob("*")):
            if p.suffix.lower() != ".fbx" or p.name.lower() == "x bot.fbx":
                continue
            clip_name = p.stem.lower().replace(" ", "_").replace("-", "_")
            if clip_name in clips:
                continue
            is_looping, strip_root = _infer_clip_flags(clip_name)
            try:
                m = H.retarget_mixamo_fullbody(p, fit, is_looping, strip_root)
                m["loop"] = is_looping
                m["source_kind"] = "mixamo_crew"
                clips[clip_name] = m
                print(
                    f"[SharedLib] {clip_name:26s} <- 02_crew/{p.name} "
                    f"({len(m['frames_rot'])-1:3d}f @ {m['fps']:.0f}fps = {m['duration']:.3f}s, loop={is_looping})"
                )
            except Exception as exc:
                print(f"[SharedLib] WARN skipping {p}: {exc!r}")

    # 3. Custom Webcam-to-Astra-6.3 Mocap JSONs (mocap_video/baked/*.anim.json + --extra-json)
    json_paths = []
    if MOCAP_BAKED_DIR.exists():
        json_paths.extend(sorted(MOCAP_BAKED_DIR.glob("*.anim.json")))
    for ej in (extra_jsons or []):
        ep = Path(ej)
        if ep.exists() and ep not in json_paths:
            json_paths.append(ep)

    for jp in json_paths:
        try:
            clip_name, m = _load_anim_json(jp, fit)
            clips[clip_name] = m
            print(
                f"[SharedLib] {clip_name:26s} <- mocap/{jp.name} "
                f"({len(m['frames_rot'])-1:3d}f @ {m['fps']:.0f}fps = {m['duration']:.3f}s, loop={m['loop']})"
            )
        except Exception as exc:
            print(f"[SharedLib] WARN skipping {jp}: {exc!r}")

    return clips


def bake_nla_tracks(fit, clips):
    """Write grounded 53-bone NLA tracks onto fit.arm."""
    dummy_boot_pts = np.zeros((1, 3), dtype=np.float64)
    fk = P.SkeletonFK(fit.order, fit.parents, fit.bones, fit.skin, dummy_boot_pts, [[("foot_l", 1.0)]])
    fk.sole_samples = fit.sole_samples

    arm = fit.arm
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    anim = arm.animation_data_create()
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    manifest_clips = {}
    first_name = "idle_standing" if "idle_standing" in clips else (next(iter(clips)) if clips else "")
    for name, m in clips.items():
        frames_rot = m["frames_rot"]
        deltas = m["deltas"]
        count = len(frames_rot) - 1
        action = bpy.data.actions.new(name)
        anim.action = action
        prev = {}
        heights = []

        for i in range(count + 1):
            rot = frames_rot[i]
            delta = deltas[i].copy()
            glob = fk.eval_global(rot, delta)
            min_sole = min(
                pos[1] + (fk.sole_samples[key] @ H.rotate(H.inv(q), H.Y)).min()
                for key, (pos, q) in glob.items() if key in fk.sole_samples
            )
            delta[1] -= min_sole
            glob_g = fk.eval_global(rot, delta)
            heights.append(min(
                pos[1] + (fk.sole_samples[key] @ H.rotate(H.inv(q), H.Y)).min()
                for key, (pos, q) in glob_g.items() if key in fk.sole_samples
            ))
            pelvis = arm.pose.bones["pelvis"]
            pelvis.location = tuple(delta)
            pelvis.keyframe_insert("location", frame=i + 1)
            for bone in fit.order:
                q = rot.get(bone, P.quat_identity())
                if bone in prev and prev[bone] @ q < 0:
                    q = -q
                prev[bone] = q
                pb = arm.pose.bones[bone]
                pb.rotation_quaternion = tuple(q[[3, 0, 1, 2]])
                pb.keyframe_insert("rotation_quaternion", frame=i + 1)

        anim.action = None
        track = anim.nla_tracks.new()
        track.name = name
        track.mute = (name != first_name)
        strip = track.strips.new(name, 1, action)
        strip.extrapolation = "NOTHING"

        manifest_clips[name] = {
            "duration": round(float(m["duration"]), 4),
            "frames": int(count),
            "fps": int(round(m["fps"])),
            "loop": bool(m.get("loop", True)),
            "source": str(m.get("source_name", "")),
            "kind": str(m.get("source_kind", "")),
            "sole_contact_mm": [round(float(min(heights) * 1000.0), 3), round(float(max(heights) * 1000.0), 3)],
        }
        print(
            f"[Baked] {name:26s}: {m['duration']:6.3f}s ({count:3d}f), "
            f"sole {min(heights)*1000:.3f}..{max(heights)*1000:.3f} mm"
        )
    scene.frame_set(1)
    return manifest_clips


def build_shared_animation_library(out_glb=DEFAULT_OUT_GLB, extra_jsons=None):
    t0 = time.time()
    out_glb = Path(out_glb).resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    fit = CanonicalSkeletonFit()
    add_proxy_skin_mesh(fit.arm)
    clips = collect_all_clips(fit, extra_jsons=extra_jsons)
    if not clips:
        raise RuntimeError(f"No animation clips found in {TOYS_DIR}")

    manifest_clips = bake_nla_tracks(fit, clips)

    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=False,
        export_normals=False,
        export_tangents=False,
        export_materials="NONE",
        export_skins=True,
        export_def_bones=False,
        export_morph=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_optimize_animation_size=True,
    )

    manifest_path = out_glb.with_suffix(".manifest.json")
    manifest = {
        "skeleton": "rig.game_engine",
        "bone_count": len(fit.order),
        "reference_height_m": H.HEIGHT,
        "reference_eye_height_m": H.EYE,
        "clip_count": len(manifest_clips),
        "clips": manifest_clips,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    size_kb = out_glb.stat().st_size / 1024.0
    print(
        f"SUCCESS: Exported {out_glb} ({size_kb:.1f} KB, {len(manifest_clips)} clips, "
        f"{len(fit.order)} bones) in {time.time() - t0:.2f}s"
    )
    return manifest


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser(description="Export Watney Protocol shared 53-bone animation library GLB")
    parser.add_argument("--out", default=str(DEFAULT_OUT_GLB), help="Output GLB path")
    parser.add_argument("--extra-json", action="append", default=[], help="Optional extra *.anim.json file(s) to include")
    args = parser.parse_args(argv)
    build_shared_animation_library(out_glb=args.out, extra_jsons=args.extra_json)


if __name__ == "__main__":
    main()
