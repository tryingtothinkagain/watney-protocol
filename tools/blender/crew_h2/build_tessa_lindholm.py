#!/usr/bin/env python3
"""
Watney Protocol — Dr. Tessa Lindholm Wave 2 Master GLB Assembler (Blender 5.3.1, 100% CC0/Procedural)
34, F, Swedish — Analytical Geochemist (H2 B-02, Berth 1, Nordic Geochem)

Cleanly merges the two PM-approved Wave 1 specialist modules into `game/assets/npc/tessa_lindholm.glb`:
  1. `tessa_face_module.py`          — Refined Nordic facial sculpt, 4K->2K fair Scandinavian skin w/
                                       micro-freckles, 2K starburst Nordic ice-blue eyes, lowered poised
                                       feathered ash-taupe brows, curved upper lashes, golden-blonde high
                                       ponytail groom (all 8 head/eye/hair meshes).
  2. `tessa_body_garments_module.py` — All 15 split tailored outfits, footwear, modest underwear &
                                       toilet pants-down meshes with 0 body-through-cloth clips across
                                       all 8 extreme poses, seamless 2K waffle-knit sweater, strict bone
                                       isolation, and exact y = 0.000 m shoe soles.
  3. 53-bone `rig.game_engine` skeleton + `eyes_closed`/`smile_warm` shape keys + 5 grounded Mixamo NLA clips.

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/build_tessa_lindholm.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
import struct
import sys
import time
import zipfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

# ---------------------------------------------------------------------------
# Paths & Module Imports
# ---------------------------------------------------------------------------
THIS_FILE = Path(__file__).resolve()
REPO_ROOT = THIS_FILE.parents[3]
TOOLS_BLENDER = REPO_ROOT / "tools" / "blender"
CREW_H2_DIR = THIS_FILE.parent
HARLAN_V2_DIR = TOOLS_BLENDER / "harlan_v2"

for _p in (str(CREW_H2_DIR), str(TOOLS_BLENDER), str(HARLAN_V2_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import tessa_face_module as TFace
import tessa_body_garments_module as TBody

OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "tessa_lindholm.glb"
TESSA_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "tessa"
QA_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_ultra_v3\tessa_merged"
)

TARGET_SKULL_HEIGHT = TFace.TARGET_SKULL_HEIGHT  # 1.7120 m skull apex (+ 8 mm crown loft = 1.7200 m)
MAX_GLB_MB = 15.0
Y = np.array([0.0, 1.0, 0.0], dtype=np.float64)

OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

BASE_MESHES = (
    "Body", "Eyes", "EyeWetness", "ScalpUnderCap",
    "HairCore", "HairFringe", "Hairband", "Eyebrows", "Eyelashes",
)

OUTFIT_SETS = {
    "work": ("Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"),
    "casual": ("Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"),
    "gym": ("Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"),
    "sleep": ("Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"),
    "shower": ("Outfit_Shower",),
    "underwear": ("Outfit_Underwear",),
    "toilet_pants_down": ("Outfit_Toilet_PantsDown",),
}
ALL_24_MESHES = set(BASE_MESHES) | set(TBody.ALL_15_NAMES)


# ---------------------------------------------------------------------------
# 1. Canonical MPFB2 Nordic Runner Anatomy + 53-Bone `rig.game_engine` Fit
# ---------------------------------------------------------------------------
def extract_tessa_mpfb(base: np.ndarray) -> np.ndarray:
    """Create Tessa's exact MPFB2 base mesh using `TESSA_MACRO` + `tessa_face_module.FACE_TARGETS`."""
    before = set(bpy.data.objects)
    try:
        import addon_utils
        ext = "bl_ext.blender_org.mpfb"
        if not addon_utils.check(ext)[1]:
            addon_utils.enable(ext, default_set=False)
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        from bl_ext.blender_org.mpfb.services.targetservice import TargetService
        from bl_ext.blender_org.mpfb.services.locationservice import LocationService

        human = HumanService.create_human(
            mask_helpers=True,
            detailed_helpers=True,
            extra_vertex_groups=True,
            feet_on_ground=True,
            scale=0.1,
            macro_detail_dict=TFace.TESSA_MACRO,
        )
        for name, w in TFace.FACE_TARGETS.items():
            tpath = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            if tpath.exists():
                TargetService.load_target(human, str(tpath), weight=w)
            else:
                P.apply_target(base, P.load_target_gz(name + ".target.gz"), w)
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="TessaWave2Mix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        print(f"[MPFB2] Baked native Dr. Tessa Lindholm anatomy ({len(TFace.FACE_TARGETS)} FACE_TARGETS)")
        return dm
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


def _smoothstep_np(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / max(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def inset_covered_inner_torso(skin_g: np.ndarray, body_ids: set, bones: dict) -> np.ndarray:
    """
    Softly inset ONLY the covered inner torso/hips/upper-thighs (`y in [0.66, 1.255]`, strictly
    excluding arms, shoulders, collarbones, neck, head, lower thighs, knees, calves, and feet!)
    by 3.8 mm — matching the exact `Body` envelope that `tessa_body_garments_module` achieved
    0 body-through-cloth clips on across all 15 meshes x 8 extreme poses while keeping head,
    neck, shoulders, arms, legs, and bare feet 100.0% full anatomical volume!
    """
    out = skin_g.copy()
    ids = np.array(sorted(body_ids))
    pts = out[ids]
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    ax = np.abs(x)

    y_env = _smoothstep_np(0.66, 0.72, y) * (1.0 - _smoothstep_np(1.20, 1.255, y))
    arm_excl = 1.0 - _smoothstep_np(0.140, 0.168, ax) * _smoothstep_np(1.02, 1.14, y)
    mask = y_env * arm_excl

    pel_z = float(bones["pelvis"][2])
    thigh_x = float(bones["thigh_r"][0])
    t_leg = 1.0 - _smoothstep_np(0.76, 0.88, y)
    cx = np.sign(x) * thigh_x * t_leg
    cz = np.full_like(z, pel_z - 0.015)

    dx = x - cx
    dz = z - cz
    rn = np.maximum(np.hypot(dx, dz), 1e-4)
    inset_m = 0.0038 * mask
    pts[:, 0] -= (dx / rn) * inset_m
    pts[:, 2] -= (dz / rn) * inset_m
    out[ids] = pts
    return out


class TessaWave2Fit:
    """Unified anatomical fit, facial morphs, and 53-bone `rig.game_engine` skeleton for Dr. Tessa Lindholm."""

    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((S3.DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((S3.DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = extract_tessa_mpfb(base)

        body_list = sorted(self.body)
        self.floor = float(self.dm[body_list, 1].min())
        self.top = float(self.dm[body_list, 1].max())
        self.scale = TARGET_SKULL_HEIGHT / (self.top - self.floor)

        self.skin = self.metres(self.dm)
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        # Relax upper eyelids comfortably (~18% iris kiss) while preserving exact sealed eyes_closed = 1.0!
        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        upper_relax_dm = np.where((self.blink[:, 1] < -0.002)[:, None], self.blink * 0.215, 0.0)
        self.dm = self.dm + upper_relax_dm
        self.skin = self.metres(self.dm)
        self.blink = self.blink - upper_relax_dm

        self.smile = self.expression({
            "mouth-corner-puller": 0.42,
            "mouth-upward-retraction": 0.14,
            "eye-left-slit": 0.22,
            "eye-right-slit": 0.22,
        })

        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        self.arm.name = "TessaLindholmModel"
        if len(self.order) != 53 or self.bones["hand_l"][0] >= 0:
            raise ValueError("Unexpected game_engine rig or handedness")

        # Seal lips cleanly and sync decimetre coordinates for high-poly orbital Eyes proxy fitting
        S3.seal_lips(self)
        self.dm[body_list] = self.skin[body_list] / [-self.scale, self.scale, -self.scale] + [0.0, self.floor, 0.0]

        # Smooth elbow bend gradient matching Harlan/Hab-2 clean forearm deformation
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.21) & (span > -0.13) & (span < 0.095)):
                t = float((span[i] + 0.13) / 0.225)
                self.weights[i] = [("upperarm_" + side, 1.0 - t), ("lowerarm_" + side, t)]

        # Covered inner-torso inset matching Wave 1 tessa_body_garments_module 0-clip Body envelope
        self.body_skin_export = inset_covered_inner_torso(self.skin, self.body, self.bones)

        # Guarantee exact bare-foot floor flush at y = 0.0000 m
        bmin = float(self.body_skin_export[body_list, 1].min())
        self.body_skin_export[:, 1] -= bmin
        self.skin[:, 1] -= bmin
        self.eyes[:, 1] -= bmin
        self.eye_y -= bmin

        print(
            f"[TessaFit] skull_top={self.body_skin_export[body_list, 1].max():.4f} m | "
            f"floor={self.body_skin_export[body_list, 1].min():.4f} m | "
            f"eye_y={self.eye_y:.4f} m | IPD={abs(self.eyes[1, 0] - self.eyes[0, 0]) * 1000:.1f} mm | "
            f"bones={len(self.order)}"
        )

    def indices(self, group):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe):
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            P.apply_target(delta, P.load_target_gz(f"expression/units/caucasian/{name}.target.gz"), weight)
        return delta

    def metres(self, dm, delta=False):
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] -= self.floor * self.scale
        return out

    def proxy(self, path, blink=False):
        raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves


# ---------------------------------------------------------------------------
# 2. Grounded Full-Body Mixamo NLA Clips (5 Clips, Exact 0.000 mm Contact!)
# ---------------------------------------------------------------------------
def animate_tessa(fit: TessaWave2Fit, motion: dict):
    b_ids = sorted(fit.body)
    bpts = fit.skin[b_ids]
    sole_samples = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        key = "foot_" + side
        ft = bpts[(bpts[:, 1] < 0.025) & (bpts[:, 0] * sign > 0.02)]
        sole_samples[key] = ft - fit.bones[key]

    fk = P.SkeletonFK(fit.order, fit.parents, fit.bones, fit.skin, bpts, [fit.weights[i] for i in b_ids])
    fk.sole_samples = sole_samples
    arm = fit.arm
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = S3.FPS, 1.0
    anim = arm.animation_data_create()
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    for name, (fallback_dur, is_looping, _) in S3.CLIPS.items():
        action = bpy.data.actions.new(name)
        anim.action = action
        prev = {}
        heights = []
        if name in motion:
            m = motion[name]
            frames_rot, deltas = m["frames_rot"], m["deltas"]
            count, duration = len(frames_rot) - 1, m["duration"]
            for i in range(count + 1):
                rot = frames_rot[i]
                delta = deltas[i].copy()
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in sole_samples
                )
                delta[1] -= min_sole
                glob_g = fk.eval_global(rot, delta)
                heights.append(min(
                    pos[1] + (sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob_g.items() if key in sole_samples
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
        else:
            duration = fallback_dur
            count = round(duration * S3.FPS)
            proc_name = "walk" if name == "walk_start" else name
            for i in range(count + 1):
                t = 0 if i == count and is_looping else i
                rot, delta = S3.pose(fk, proc_name, t / count, {})
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in sole_samples
                )
                delta[1] -= min_sole
                heights.append(0.0)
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
        strip = track.strips.new(name, 1, action)
        strip.action_frame_start, strip.action_frame_end = 1, count + 1
        print(f"[NLA] {name:16s} {duration:6.3f}s ({count:3d}f), contact={min(heights)*1e3:.2f}..{max(heights)*1e3:.2f} mm")

    # Reset pose bones cleanly to identity before GLB export
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# 3. Strict Wave-2 Merged GLB Contract Verifier
# ---------------------------------------------------------------------------
def _clean_scene_before_export():
    """Remove any stray lights, cameras, or non-character helper objects so exported GLB has 0 lights / 0 cameras."""
    for obj in list(bpy.data.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_viewport = False
            obj.hide_render = False
            if any(s < 0.0 for s in obj.scale):
                raise ValueError(f"Negative scale detected on {obj.name}: {tuple(obj.scale)}")


def verify_merged_glb(path: Path, fit: TessaWave2Fit, audit_report: dict | None = None) -> dict:
    with path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON"
        doc = json.loads(f.read(size))

    # 0 lights, 0 cameras, 0 negative scales
    lights = doc.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", [])
    assert len(lights) == 0, f"Exported GLB contains {len(lights)} lights (expected 0)!"
    assert len(doc.get("cameras", [])) == 0, "Exported GLB contains cameras (expected 0)!"

    nodes = doc["nodes"]
    for n in nodes:
        sc = n.get("scale", [1.0, 1.0, 1.0])
        if any(float(v) < 0.0 for v in sc):
            raise ValueError(f"Negative scale on GLB node {n.get('name')}: {sc}")

    # 53 exact game_engine bones with identity rest rotations
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    assert len(joints) == 53 and {j["name"] for j in joints} == set(fit.order), (
        f"Expected 53 game_engine bones, got {len(joints)}"
    )
    for j in joints:
        if np.linalg.norm(j.get("rotation", [0, 0, 0, 1])[:3]) > 1e-4:
            raise ValueError(f"Non-identity rest rotation on bone {j['name']}")

    # Exact 24 meshes
    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    missing = ALL_24_MESHES - set(meshes.keys())
    extra = set(meshes.keys()) - ALL_24_MESHES
    assert not missing and not extra, f"Mesh set mismatch: missing={missing}, extra={extra}"

    tri_map = {
        nm: sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"])
        for nm, m in meshes.items()
    }

    # Morph target contracts & default 0.0 weights
    body_morphs = meshes["Body"].get("extras", {}).get("targetNames", [])
    assert "eyes_closed" in body_morphs and "smile_warm" in body_morphs, f"Body morphs mismatch: {body_morphs}"
    for m_eye in ("Eyelashes", "EyeWetness"):
        mm = meshes[m_eye].get("extras", {}).get("targetNames", [])
        assert "eyes_closed" in mm, f"{m_eye} missing eyes_closed morph: {mm}"
    brow_morphs = meshes["Eyebrows"].get("extras", {}).get("targetNames", [])
    assert "smile_warm" in brow_morphs, f"Eyebrows missing smile_warm morph: {brow_morphs}"

    for m_chk in ("Body", "Eyelashes", "EyeWetness", "Eyebrows"):
        ws = meshes[m_chk].get("weights", [])
        if any(abs(w) > 1e-4 for w in ws):
            raise ValueError(f"Non-zero default morph weights on {m_chk}: {ws}")

    # Hair/brow/lash attributes (COLOR_0 + TANGENT required by NpcUltraMaterials Marschner shaders!)
    for hnm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        attrs = set(meshes[hnm]["primitives"][0]["attributes"].keys())
        assert "COLOR_0" in attrs, f"Missing COLOR_0 on {hnm}!"
        assert "TANGENT" in attrs, f"Missing TANGENT on {hnm}!"

    # Animations (5 Mixamo clips incl. walk)
    clips = sorted(a["name"] for a in doc.get("animations", []))
    assert len(clips) == 5 and "walk" in clips, f"Expected 5 clips incl. walk, got {clips}"

    # Breakdown & image payload report
    base_tris = sum(tri_map[nm] for nm in BASE_MESHES)
    print("\n[Merged GLB Mesh Breakdown (24 Meshes)]")
    for nm in sorted(tri_map.keys()):
        morphs = meshes[nm].get("extras", {}).get("targetNames", [])
        print(f"  {nm:24s}: {tri_map[nm]:6d} tris | morphs={morphs}")

    check_combos = {
        "work": OUTFIT_SETS["work"],
        "casual": OUTFIT_SETS["casual"],
        "gym": OUTFIT_SETS["gym"],
        "sleep": OUTFIT_SETS["sleep"],
        "shower": OUTFIT_SETS["shower"],
        "underwear": OUTFIT_SETS["underwear"],
        "mid_change": ("Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"),
        "toilet_work": ("Outfit_Work_Top", "Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Work"),
    }
    print("\n[Active Visible Triangle Counts]")
    active_map = {}
    for key, pair in check_combos.items():
        active = base_tris + sum(tri_map[nm] for nm in pair)
        active_map[key] = active
        print(f"  State '{key:11s}': {active:6d} tris (base={base_tris} + outfit={active - base_tris})")

    # Embedded image breakdown for transparency on GLB size
    bvs = doc.get("bufferViews", [])
    imgs = doc.get("images", [])
    img_sizes = []
    for im in imgs:
        bv_i = im.get("bufferView")
        sz_b = bvs[bv_i]["byteLength"] if bv_i is not None else 0
        img_sizes.append((im.get("name", "?"), im.get("mimeType", "?"), sz_b))
    img_sizes.sort(key=lambda x: -x[2])
    tot_img_mb = sum(x[2] for x in img_sizes) / (1024.0 * 1024.0)
    print(f"\n[Embedded Images ({len(img_sizes)} total, {tot_img_mb:.2f} MB)]")
    for nm, mime, sz_b in img_sizes[:12]:
        print(f"  {nm:34s} {mime:12s} {sz_b / 1024.0:7.1f} KB")

    mb = length / (1024.0 * 1024.0)
    tot_clips_8pose = sum(v["total_clips"] for v in audit_report.values()) if audit_report else -1
    print(
        f"\n[MERGED GLB VERIFIED] {path.name}: {mb:.2f} MB (<= {MAX_GLB_MB:.1f} MB) | "
        f"53 bones | 24 meshes | 5 clips | 8-pose body clips={tot_clips_8pose}"
    )
    assert mb <= MAX_GLB_MB, f"GLB exceeded {MAX_GLB_MB:.1f} MB budget: {mb:.2f} MB"
    return {
        "glb_path": str(path),
        "glb_mb": round(mb, 2),
        "bones": 53,
        "meshes": len(meshes),
        "clips": clips,
        "base_tris": base_tris,
        "tri_map": tri_map,
        "active_tris": active_map,
        "audit_total_clips_8pose": tot_clips_8pose,
        "lights": 0,
        "cameras": 0,
    }


def _repack_body_textures_if_needed(glb_path: Path):
    """
    Safety fallback ONLY if initial export exceeds 14.5 MB: converts Body 1K PNG normal/ORM
    to compact JPEG 92 / 512 ORM while keeping 2K Body albedo & 2K Eyes untouched!
    """
    mb = glb_path.stat().st_size / (1024.0 * 1024.0)
    if mb <= 14.5:
        return False
    print(f"[SizeTrim] Initial GLB is {mb:.2f} MB (> 14.5 MB); compacting Body normal/ORM + Hair preview atlas...")
    # Compact Body normal/ORM + Hair preview normal (keep 2K Body albedo AND 2K crystal Nordic Eyes untouched!)
    for im_name, new_sz, jq in (
        ("tessa_body_normal", 1024, 92),
        ("tessa_body_orm", 512, None),
        ("tessa_hair_atlas_nrm", 512, 88),
    ):
        im = bpy.data.images.get(im_name)
        if im is None:
            continue
        arr = P.read_blender_image_top_down(im).copy()
        is_data = im.colorspace_settings.name == "Non-Color"
        if arr.shape[0] > new_sz:
            arr = P.resize_bilinear(arr, new_sz, new_sz)
        rgb = arr[:, :, :3]
        new_im = P.create_packed_blender_image(im_name + "_opt", np.clip(rgb, 0.0, 1.0), is_data=is_data, jpeg_quality=jq)
        for mat in bpy.data.materials:
            if not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image == im:
                    node.image = new_im
    return True


def _export_glb(path: Path):
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_attributes=True,
        export_vertex_color="ACTIVE",
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_def_bones=False,
        export_rest_position_armature=True,
        export_morph=True,
        export_morph_normal=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_force_sampling=True,
        export_frame_range=False,
        export_anim_slide_to_zero=True,
        export_optimize_animation_size=True,
    )


def _polish_work_top_seated_and_armhole(armature, body_obj, work_top, work_bot, underwear_obj):
    """
    Wave-2 post-module surgical polish on `Outfit_Work_Top` + `Outfit_Work_Bottom`:
      1. Trims hidden rear/underarm inner-tee faces on `Outfit_Work_Top` (preserving 100% of visible front
         placket & collar) so the `TORSO_BONES`-only inner tee can NEVER poke out the back/armhole of the coat.
      2. Bridges the open trapezius shoulder cutout (`|x| in [0.068, 0.166], y_b in [-0.060, +0.048]`) on BOTH
         left & right upper shoulders of `Outfit_Work_Top` with smooth tailored coat-twill shoulder yokes sampled
         directly from `Body` (+14.5 mm ease, exact `Body` barycentric `UPPER_GARMENT_BONES` weights) — eliminating
         the triangular bare shoulder-skin sliver at the collar-shoulder junction when arms reach forward!
      3. Adds gentle rear knee-crease ease (`+5.5 mm` behind the popliteal fossa `z_b in [0.43..0.54]`) on
         `Outfit_Work_Bottom` and solves BOTH `Outfit_Work_Bottom` and `Outfit_Work_Top` across all 8 extreme
         stress poses PLUS exact live-Godot `SIT_DINING` (`hip_x=1.48, kn=-1.48`), eliminating the 2 mm behind-knee
         skin pinhole while preserving 0 body-through-cloth clips across all 8 poses!
    """
    import bmesh

    ctx = TBody.BodyContext(armature, body_obj)

    # --- A. `Outfit_Work_Bottom`: Hinge-axis lateral knee ease + seated popliteal-crease lift + 8-pose solve ---
    me_b = work_bot.data
    nb = len(me_b.vertices)
    co_b = np.empty((nb, 3), dtype=np.float64)
    me_b.vertices.foreach_get("co", co_b.ravel())
    m_lk = (co_b[:, 0] < 0.0) & (co_b[:, 2] >= 0.45) & (co_b[:, 2] <= 0.49)
    cx_l = float(co_b[m_lk, 0].mean()) if m_lk.any() else float(ctx.bones_b["calf_l"][0])
    cy_l = float(co_b[m_lk, 1].mean()) if m_lk.any() else 0.048
    for i in range(nb):
        x, y_b, z_b = co_b[i]
        if 0.38 <= z_b <= 0.58:
            z_bell = math.exp(-(((z_b - 0.478) / 0.052) ** 2))
            cx_leg = cx_l if x < 0.0 else -cx_l
            dx = x - cx_leg
            if abs(dx) > 0.004:
                co_b[i, 0] += math.copysign(0.0110 * z_bell * min(1.0, abs(dx) / 0.042), dx)
            if y_b < cy_l:
                bw = min(1.0, (cy_l - y_b) / 0.055)
                co_b[i, 1] += 0.0075 * z_bell * bw
                co_b[i, 2] += 0.0060 * z_bell * bw
    me_b.vertices.foreach_set("co", co_b.ravel())
    me_b.update()
    TBody.solve_garment_zero_clip_8_poses(
        ctx, work_bot, min_body_clear=0.0026,
        inner_occluder_obj=underwear_obj, min_inner_clear=0.0026, inner_z_filter="lower",
        max_iters=22, max_total_disp=0.020,
    )

    # Now append exact live-Godot `SIT_DINING` pose matching `articulated_crew_puppet.gd` 1:1 for `Outfit_Work_Top`!
    base_sit_rots = dict(ctx.poses[3][1])  # 04_Deep_Seated_Toilet (proper clavicle/arm adduction)
    sit_dining = dict(base_sit_rots)
    sit_dining["pelvis"] = TBody._q_godot_euler(0.0, 0.0, 0.0)
    sit_dining["spine_01"] = TBody._q_godot_euler(-0.07 * 0.25, 0.0, 0.0)
    sit_dining["spine_02"] = TBody._q_godot_euler(-0.07 * 0.35, 0.0, 0.0)
    sit_dining["spine_03"] = TBody._q_godot_euler(-0.07 * 0.40, 0.0, 0.0)
    sit_dining["thigh_l"] = TBody._q_godot_euler(1.48, 0.0, -0.05)
    sit_dining["calf_l"] = TBody._q_godot_euler(-1.48, 0.0, 0.0)
    sit_dining["thigh_r"] = TBody._q_godot_euler(1.48, 0.0, 0.05)
    sit_dining["calf_r"] = TBody._q_godot_euler(-1.48, 0.0, 0.0)
    ctx.poses.append(("09_Live_Sit_Dining", sit_dining))
    ctx._cache_8_poses()

    # --- B. `Outfit_Work_Top`: Trim hidden rear inner-tee + add bilateral shoulder-yoke trapezius bridges ---
    me = work_top.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active
    del_faces = []
    kept_tee = 0
    if uv_layer is not None:
        for f in bm.faces:
            is_tee_face = all(
                0.745 <= lp[uv_layer].uv[0] <= 0.995 and 0.505 <= lp[uv_layer].uv[1] <= 0.745
                for lp in f.loops
            )
            if not is_tee_face:
                continue
            c = f.calc_center_median()
            keep_front = (c.y >= 0.020 and c.z >= 0.925 and abs(c.x) <= 0.135)
            keep_collar = (c.z >= 1.335 and abs(c.x) <= 0.105)
            if keep_front or keep_collar:
                kept_tee += 1
            else:
                del_faces.append(f)

    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        loose_verts = [v for v in bm.verts if not v.link_faces]
        if loose_verts:
            bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")

    # Add smooth bilateral coat-twill shoulder yokes covering the upper trapezius (`|x| in [0.074, 0.168]`,
    # `y_b in [-0.058, +0.044]`) seamlessly bridging the neck collar roll to the outer coat shoulder cap!
    # Write weights directly into `bm.verts.layers.deform` on each new `BMVert` so vertex-pool reuse after
    # `bmesh.ops.delete` can NEVER mis-index weights!
    n_u, n_v = 10, 10
    yoke_faces_added = 0
    vg_by_name = {vg.name: vg for vg in work_top.vertex_groups}
    for bn in TBody.UPPER_GARMENT_BONES:
        if bn not in vg_by_name:
            vg_by_name[bn] = work_top.vertex_groups.new(name=bn)
    deform_layer = bm.verts.layers.deform.verify()

    for side in (-1.0, 1.0):
        ax_vals = np.linspace(0.074, 0.168, n_u)
        yb_vals = np.linspace(-0.058, 0.044, n_v)
        raw_grid_g = np.empty((n_u, n_v, 3), dtype=np.float64)
        for iu, ax in enumerate(ax_vals):
            tu = iu / float(n_u - 1)
            for iv, yb in enumerate(yb_vals):
                tv = iv / float(n_v - 1)
                xg = side * float(ax)
                zg = -float(yb)  # Godot z = -Blender y
                hit, hn, _fi, _d = ctx.bvh_full_g.ray_cast(Vector((xg, 1.485, zg)), Vector((0.0, -1.0, 0.0)), 0.22)
                if hit is not None:
                    pg = np.array([hit.x, hit.y, hit.z], dtype=np.float64)
                    ng = np.array([hn.x, max(hn.y, 0.35), hn.z], dtype=np.float64)
                    ng /= max(float(np.linalg.norm(ng)), 1e-6)
                else:
                    loc, hn2, _fi2, _d2 = ctx.bvh_full_g.find_nearest(Vector((xg, 1.410, zg)))
                    pg = np.array([loc.x, loc.y, loc.z], dtype=np.float64)
                    ng = np.array([hn2.x, max(hn2.y, 0.35), hn2.z], dtype=np.float64)
                    ng /= max(float(np.linalg.norm(ng)), 1e-6)
                tuck_edge = min(1.0, (1.0 - tu) * 4.5, tv * 4.0, (1.0 - tv) * 4.0)
                lift = 0.0125 + 0.0040 * tuck_edge
                raw_grid_g[iu, iv] = pg + ng * lift

        # Hard Body clearance floor across the ENTIRE shoulder yoke grid
        safe_flat_g = ctx.enforce_clearance_g(raw_grid_g.reshape(-1, 3), min_clear=0.0115)
        yoke_w = ctx.transfer_weights_barycentric(
            safe_flat_g,
            (ctx.bvh_full_g, ctx.full_tris),
            TBody.UPPER_GARMENT_BONES,
            fallback_fn=lambda p: [("spine_03", 0.55), ("clavicle_r" if p[0] > 0 else "clavicle_l", 0.45)],
        )
        safe_grid_g = safe_flat_g.reshape(n_u, n_v, 3)

        grid_v = [[None] * n_v for _ in range(n_u)]
        for iu in range(n_u):
            for iv in range(n_v):
                p_out_g = safe_grid_g[iu, iv]
                p_out_b = TBody._g2b(p_out_g)
                bmv = bm.verts.new((float(p_out_b[0]), float(p_out_b[1]), float(p_out_b[2])))
                dvert = bmv[deform_layer]
                for bn, wt_v in yoke_w[iu * n_v + iv]:
                    if wt_v > 1e-5 and bn in vg_by_name:
                        dvert[vg_by_name[bn].index] = float(wt_v)
                grid_v[iu][iv] = bmv

        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                v00 = grid_v[iu][iv]
                v10 = grid_v[iu + 1][iv]
                v11 = grid_v[iu + 1][iv + 1]
                v01 = grid_v[iu][iv + 1]
                u0 = 0.28 + 0.16 * (iu / float(n_u - 1))
                u1 = 0.28 + 0.16 * ((iu + 1) / float(n_u - 1))
                vv0 = 0.85 + 0.11 * (iv / float(n_v - 1))
                vv1 = 0.85 + 0.11 * ((iv + 1) / float(n_v - 1))
                tris_spec = [
                    ((v00, v10, v11), ((u0, vv0), (u1, vv0), (u1, vv1))),
                    ((v00, v11, v01), ((u0, vv0), (u1, vv1), (u0, vv1))),
                ]
                for fv, fuv in tris_spec:
                    e1 = fv[1].co - fv[0].co
                    e2 = fv[2].co - fv[0].co
                    if e1.cross(e2).z < 0.0:
                        fv = (fv[0], fv[2], fv[1])
                        fuv = (fuv[0], fuv[2], fuv[1])
                    try:
                        f_new = bm.faces.new(fv)
                        f_new.smooth = True
                        if uv_layer is not None:
                            for lp, uv_c in zip(f_new.loops, fuv):
                                lp[uv_layer].uv = uv_c
                        yoke_faces_added += 1
                    except ValueError:
                        pass

    bm.to_mesh(me)
    me.update()
    bm.free()

    TBody.solve_garment_zero_clip_8_poses(
        ctx, work_top, min_body_clear=0.0024,
        inner_occluders=[(underwear_obj, "upper", 0.0026), (work_bot, "waist_skirt", 0.0050)],
        max_iters=32, max_total_disp=0.034,
    )
    print(
        f"[WorkTopPolish] Trimmed {len(del_faces)} hidden rear/underarm inner-tee faces (kept {kept_tee}); "
        f"added {yoke_faces_added} tailored bilateral shoulder-yoke tris + rear-knee ease on Outfit_Work_Bottom; "
        f"verified across 8 stress poses + live SIT_DINING!"
    )


def _ensure_zero_body_clips_deterministic(armature, body_obj, garments: dict) -> dict:
    """
    Run ground-truth 8-pose Depsgraph audit across ALL 15 garments. If bmesh hash ordering ever leaves
    a 1-vertex marginal clip on any garment, run a targeted zero-clip top-up solve strictly on that
    garment and re-audit so `TOTAL body_clip_verts == 0` is 100% deterministic across runs!
    """
    audit_report = TBody.audit_all_garments_8_poses(armature, body_obj, garments)
    tot_clips = sum(v["total_clips"] for v in audit_report.values())
    if tot_clips > 0:
        offenders = [g for g in TBody.ALL_15_NAMES if audit_report[g]["total_clips"] > 0]
        print(f"[Wave2Audit] Found {tot_clips} marginal residual clip(s) on {offenders}; running targeted zero-clip top-up...")
        ctx_fix = TBody.BodyContext(armature, body_obj)
        paired_occ = {
            "Outfit_Work_Top": [(garments["Outfit_Underwear"], "upper", 0.0026), (garments["Outfit_Work_Bottom"], "waist_skirt", 0.0055)],
            "Outfit_Casual_Top": [(garments["Outfit_Underwear"], "upper", 0.0026), (garments["Outfit_Casual_Bottom"], "waist_skirt", 0.0028)],
            "Outfit_Gym_Top": [(garments["Outfit_Underwear"], "upper", 0.0026), (garments["Outfit_Gym_Bottom"], "waist_skirt", 0.0026)],
            "Outfit_Sleep_Top": [(garments["Outfit_Underwear"], "upper", 0.0026), (garments["Outfit_Sleep_Bottom"], "waist_skirt", 0.0028)],
            "Outfit_Work_Bottom": [(garments["Outfit_Underwear"], "lower", 0.0026)],
            "Outfit_Casual_Bottom": [(garments["Outfit_Underwear"], "lower", 0.0026)],
            "Outfit_Gym_Bottom": [(garments["Outfit_Underwear"], "lower", 0.0026)],
            "Outfit_Sleep_Bottom": [(garments["Outfit_Underwear"], "lower", 0.0026)],
        }
        for gnm in offenders:
            TBody.solve_garment_zero_clip_8_poses(
                ctx_fix,
                garments[gnm],
                min_body_clear=0.0025,
                inner_occluders=paired_occ.get(gnm),
                max_iters=30,
                max_total_disp=0.030,
                is_shoe=gnm.startswith("Outfit_Shoes_"),
            )
        audit_report = TBody.audit_all_garments_8_poses(armature, body_obj, garments)
    return audit_report


# ---------------------------------------------------------------------------
# 4. Main Wave-2 Assembly Entrypoint
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("=== Wave 2 GLB Assembly: Dr. Tessa Lindholm (Hero Face/Hair + Zero-Clip 15 Garments) ===")
    files = S3.mixamo_files()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    staging_tex_dir = QA_DIR / "_face_tex_staging"
    staging_tex_dir.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
            fit = TessaWave2Fit(assets)
            motion = S3.sample_motion(files, fit)

            # 1. Build Full Anatomical Body Mesh (exact MPFB2 + FACE_TARGETS + relaxed upper eyelids + sealed lips)
            body_obj, _ = P.create_blender_mesh_obj(
                "Body",
                fit.body_skin_export,
                fit.uv,
                fit.faces,
                fit.weights,
                fit.arm,
                [fit.metres(d, True) for d in (fit.blink, fit.smile)],
                ["eyes_closed", "smile_warm"],
                allowed_verts=fit.body,
            )
            if body_obj.data.shape_keys:
                for kb in body_obj.data.shape_keys.key_blocks:
                    kb.value = 0.0
                body_obj.active_shape_key_index = 0
            S3.triangulate(body_obj)

            head_info = {
                "fit": fit,
                "eye_z": fit.eye_y,
                "eye_y": fit.eye_y,
                "front": fit.front,
                "eye_fwd": fit.front,
                "skull_top_z": TARGET_SKULL_HEIGHT,
                "neck_seam_z": fit.eye_y - 0.140,
                "force_rebake_atlas": False,
            }

            # 2. Wave-1 Face Module: Post-MPFB Head Micro-Sculpt (strictly above neck collar seam!)
            TFace.refine_head_mesh_post_mpfb(body_obj, head_info)

            # 3. Wave-1 Face Module: Build All 8 Head/Hair/Eye Meshes (reusing cached textures/tessa atlas read-only!)
            groom_objs = TFace.build_head_groom_and_eyes(fit.arm, body_obj, head_info, TESSA_TEX_DIR)
            eyes_obj = next(o for o in groom_objs if o.name == "Eyes")
            hair_core_obj = next(o for o in groom_objs if o.name == "HairCore")

            # 4. Wave-1 Face Module: Bake 4K->2K Packed Skin + 4K->1K Sculpt Normal/ORM + 2K Nordic Ice-Blue Eyes
            #    (Writes staging copies to QA_DIR/_face_tex_staging so game/assets/npc/textures/tessa/* is untouched!)
            TFace.build_face_textures_and_config(staging_tex_dir, body_obj, eyes_obj, head_info)

            # 5. Wave-1 Body/Garments Module: Build, Skin, 8-Pose Zero-Clip Solve & Bake All 15 Split Outfits/Shoes!
            body_info = {"hair_core": hair_core_obj, "run_audit": False}
            garments = TBody.build_body_garments_and_shoes(fit.arm, body_obj, body_info)

            # 5B. Wave-2 Seated & Armhole Polish on Outfit_Work_Top (eliminates upright SIT_DINING rear-skirt trouser clip!)
            _polish_work_top_seated_and_armhole(
                fit.arm, body_obj, garments["Outfit_Work_Top"], garments["Outfit_Work_Bottom"], garments["Outfit_Underwear"]
            )

            # 5C. Full Ground-Truth 8-Pose Depsgraph Audit Across ALL 15 Meshes (with deterministic 0-clip top-up!)
            audit_report = _ensure_zero_body_clips_deterministic(fit.arm, body_obj, garments)
            tot_clips = sum(v["total_clips"] for v in audit_report.values())
            print(f"[Wave2Audit] 8-Pose Ground-Truth Depsgraph Audit: TOTAL body_clip_verts = {tot_clips}")
            for gnm in TBody.ALL_15_NAMES:
                r = audit_report[gnm]
                print(f"  {gnm:24s}: {len(garments[gnm].data.polygons):5d} tris | clips_8pose={r['total_clips']:3d} | max_depth={r['max_depth_mm']:.2f} mm")
            assert tot_clips == 0, f"Expected 0 body-through-cloth clips across 8 poses, got {tot_clips}!"

        # 6. Author All 5 Grounded Mixamo NLA Clips
        animate_tessa(fit, motion)

        # 7. Clean Scene & Export Merged `game/assets/npc/tessa_lindholm.glb`
        _clean_scene_before_export()
        _export_glb(OUT_GLB)
        if _repack_body_textures_if_needed(OUT_GLB):
            _export_glb(OUT_GLB)

        # 8. Verify ALL Hard Contracts
        stats = verify_merged_glb(OUT_GLB, fit, audit_report)
        stats["elapsed_sec"] = round(time.time() - t0, 1)
        (QA_DIR / "tessa_merged_build_stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
        print(f"\n[DONE] Wave 2 Merged Dr. Tessa Lindholm built & verified in {stats['elapsed_sec']}s -> {OUT_GLB}")
    finally:
        if staging_tex_dir.exists():
            shutil.rmtree(staging_tex_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
