#!/usr/bin/env python3
"""
Watney Protocol — Dr. Tessa Lindholm Hero AAA Face, Eyes & Golden-Blonde High Ponytail Module
(Blender 5.3.1 + Cycles + Godot 4.8 Forward+ Vulkan, 100% Pure Procedural/CC0 — ZERO AI Generation)

Character: Dr. Tessa Lindholm (34, F, Swedish — Analytical Geochemist, Hab 2 Berth 1)
Height:    1.7120 m skull apex + 8 mm golden crown hair loft = 1.7200 m exact standing height.

Exported Wave-2 Integration API:
  - FACE_TARGETS: dict[str, float]
  - refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None
  - build_face_textures_and_config(tex_dir: Path, body_obj, eyes_obj, head_info: dict) -> dict
  - build_head_groom_and_eyes(armature, body_obj, head_info: dict, tex_dir: Path) -> list

Standalone QA Harness (`__main__`):
  Builds Tessa's base body, runs this module, exports staging GLB to:
    scratch/h2_ultra_v3/tessa_face/test_tessa_face.glb
  (NEVER touches `build_tessa_lindholm.py` or `game/assets/npc/tessa_lindholm.glb`!),
  renders a Blender Cycles 4-view portrait QA sheet, AND runs a live Godot 4.8 Forward+
  Vulkan render inside real Hab 2 lighting (`res://scenes/main.tscn`) with NaN/Inf checks!

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/tessa_face_module.py
"""

from __future__ import annotations

import json
import math
import os
import struct
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Shared Pipeline Imports
# ---------------------------------------------------------------------------
THIS_FILE = Path(__file__).resolve()
REPO_ROOT = THIS_FILE.parents[3]
TOOLS_BLENDER = REPO_ROOT / "tools" / "blender"
HARLAN_V2_DIR = TOOLS_BLENDER / "harlan_v2"

for _p in (str(TOOLS_BLENDER), str(HARLAN_V2_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import bake_hair_atlas_cycles as HA
from harlan_hair_groom_module import COL_UV, HairMeshAccumulator, HeadCranialRig, _smoothstep, _unit

TESSA_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "tessa"
STAGING_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_ultra_v3\tessa_face"
)
GODOT_EXE = Path(r"D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe")
PBR_CACHE = Path(os.environ.get("TEMP", "/tmp")) / "wp_pbr_cache"

TARGET_SKULL_HEIGHT = 1.7120
TARGET_TOTAL_HEIGHT = 1.7200
MAX_HEAD_BUNDLE_TRIS = 22000
TAU = math.tau

# ---------------------------------------------------------------------------
# 1. Exported MPFB2 Facial Anatomy Targets (Head/Face ONLY — zero height/neck change!)
# ---------------------------------------------------------------------------
TESSA_MACRO = {
    "gender": 0.0,
    "age": 0.36,        # 34yo poised Swedish analytical geochemist
    "muscle": 0.56,     # Athletic T2 distance runner tone
    "weight": 0.44,     # Lean Scandinavian build
    "proportions": 0.54,
    "height": 0.58,
    "cupsize": 0.44,
    "firmness": 0.62,
    "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
}

FACE_TARGETS: dict[str, float] = {
    # Sculpted Scandinavian oval-heart face, refined jawline & poised chin
    "head/head-oval": 0.22,
    "head/head-scale-horiz-decr": 0.06,
    "chin/chin-width-decr": 0.16,
    "chin/chin-prominent-incr": 0.09,
    "chin/chin-height-decr": 0.04,
    "chin/chin-bones-decr": 0.06,
    # Refined straight Nordic nose & clean narrow alae
    "nose/nose-scale-horiz-decr": 0.14,
    "nose/nose-point-width-decr": 0.18,
    "nose/nose-width1-decr": 0.08,
    "nose/nose-width2-decr": 0.10,
    "nose/nose-curve-concave": 0.03,
    "nose/nose-scale-depth-decr": 0.05,
    "nose/nose-nostrils-width-decr": 0.10,
    # Crisp high Nordic cheekbones & subtle sub-malar composure
    "cheek/l-cheek-bones-incr": 0.30,
    "cheek/r-cheek-bones-incr": 0.30,
    "cheek/l-cheek-volume-decr": 0.10,
    "cheek/r-cheek-volume-decr": 0.10,
    # Clear almond Nordic eyes & defined upper eyelid fold
    "eyes/l-eye-corner2-up": 0.11,
    "eyes/r-eye-corner2-up": 0.11,
    "eyes/l-eye-eyefold-up": 0.09,
    "eyes/r-eye-eyefold-up": 0.09,
    "eyes/l-eye-eyefold-concave": 0.08,
    "eyes/r-eye-eyefold-concave": 0.08,
    "eyes/l-eye-bag-decr": 0.20,
    "eyes/r-eye-bag-decr": 0.20,
    "eyebrows/eyebrows-trans-up": 0.05,
    # Natural philtrum & delicately contoured poised peach-rose lips
    "mouth/mouth-cupidsbow-incr": 0.20,
    "mouth/mouth-angles-up": 0.14,
    "mouth/mouth-upperlip-volume-incr": 0.09,
    "mouth/mouth-lowerlip-volume-incr": 0.14,
    "mouth/mouth-philtrum-volume-incr": 0.10,
    "mouth/mouth-trans-up": 0.07,
    "mouth/mouth-scale-horiz-incr": 0.06,
}


# ---------------------------------------------------------------------------
# Utility Helpers
# ---------------------------------------------------------------------------
def _smoothstep_np(e0, e1, x):
    d = np.asarray(e1, dtype=np.float32) - np.asarray(e0, dtype=np.float32)
    sd = np.where(np.abs(d) < 1e-8, 1e-8, d)
    t = np.clip((x - e0) / sd, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _save_png_td(path: Path, arr: np.ndarray, is_data: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    h, w = arr.shape[:2]
    has_alpha = arr.ndim == 3 and arr.shape[2] == 4
    if arr.ndim == 2:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = np.clip(arr, 0.0, 1.0)
    elif has_alpha:
        rgba = np.clip(arr, 0.0, 1.0).astype(np.float32)
    else:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr, 0.0, 1.0)

    im = bpy.data.images.new(f"tessa_tmp_{path.stem}", width=w, height=h, alpha=has_alpha)
    im.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    im.pixels.foreach_set(rgba[::-1].ravel())
    scene = bpy.context.scene
    old_fmt = scene.render.image_settings.file_format
    old_mode = scene.render.image_settings.color_mode
    try:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA" if has_alpha else "RGB"
        im.filepath_raw = str(path)
        im.file_format = "PNG"
        im.save()
    finally:
        scene.render.image_settings.file_format = old_fmt
        scene.render.image_settings.color_mode = old_mode
        bpy.data.images.remove(im)


def _remove_object_if_exists(name: str):
    obj = bpy.data.objects.get(name)
    if obj is not None:
        mesh = obj.data if obj.type == "MESH" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _infer_head_info(body_obj, head_info: dict | None = None) -> dict:
    """Populate canonical Blender Z-up cranial metrics from `head_info` and/or `body_obj`."""
    info = dict(head_info) if head_info is not None else {}
    mesh = body_obj.data
    n = len(mesh.vertices)
    if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
        co = np.empty((n, 3), dtype=np.float64)
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", co.ravel())
    else:
        co = np.empty((n, 3), dtype=np.float64)
        mesh.vertices.foreach_get("co", co.ravel())

    skull_top_z = float(co[:, 2].max())
    info.setdefault("skull_top_z", skull_top_z)

    eyes_obj = bpy.data.objects.get("Eyes")
    if "eye_z" not in info:
        if "eye_y" in info:
            info["eye_z"] = float(info["eye_y"])
        elif eyes_obj is not None and eyes_obj.type == "MESH" and len(eyes_obj.data.vertices) > 0:
            ev = np.array([tuple(eyes_obj.matrix_world @ v.co) for v in eyes_obj.data.vertices], dtype=np.float64)
            info["eye_z"] = float(ev[:, 2].mean())
            info.setdefault("eye_fwd", float(ev[:, 1].mean()))
            el = ev[ev[:, 0] < 0.0].mean(axis=0)
            er = ev[ev[:, 0] > 0.0].mean(axis=0)
            info.setdefault("eye_l_bl", el)
            info.setdefault("eye_r_bl", er)
        else:
            info["eye_z"] = skull_top_z - 0.1045

    eye_z = float(info["eye_z"])
    info.setdefault("eye_y", eye_z)

    if "eye_fwd" not in info:
        if "front" in info:
            info["eye_fwd"] = float(info["front"])
        else:
            head_v = co[co[:, 2] > skull_top_z - 0.24]
            info["eye_fwd"] = float(head_v[:, 1].max()) - 0.0365
    info.setdefault("front", float(info["eye_fwd"]))

    # Neck collar seam boundary: strictly above collar/shoulder junction (zero edits below this Z!)
    if "neck_seam_z" not in info:
        info["neck_seam_z"] = eye_z - 0.140

    # Measure exact 3D lip midline height directly from body_obj (Blender Z-up: +Y fwd, +Z up)
    if "lip_h_rel" not in info:
        mouth_band = co[
            (np.abs(co[:, 0]) < 0.004)
            & (co[:, 2] > eye_z - 0.078)
            & (co[:, 2] < eye_z - 0.048)
            & (co[:, 1] > float(info["eye_fwd"]) - 0.008)
        ]
        if len(mouth_band) >= 4:
            # Find valley between upper and lower lip peaks along Y (forward)
            order_z = np.argsort(mouth_band[:, 2])
            mb = mouth_band[order_z]
            mid_idx = int(np.argmin(mb[1:-1, 1])) + 1 if len(mb) >= 5 else len(mb) // 2
            info["lip_h_rel"] = float(mb[mid_idx, 2] - eye_z)
        else:
            info["lip_h_rel"] = -0.0615

    # Measure nose tip height relative to eye_z
    if "nose_tip_h_rel" not in info:
        nose_band = co[
            (np.abs(co[:, 0]) < 0.008)
            & (co[:, 2] > eye_z - 0.048)
            & (co[:, 2] < eye_z - 0.015)
        ]
        if len(nose_band) > 0:
            tip_pt = nose_band[int(np.argmax(nose_band[:, 1]))]
            info["nose_tip_h_rel"] = float(tip_pt[2] - eye_z)
        else:
            info["nose_tip_h_rel"] = -0.0315

    return info


# ---------------------------------------------------------------------------
# 2. Dedicated Cycles 2048x1024 Silky Nordic Hair + Delicate Feathered Brow/Lash Atlas
# ---------------------------------------------------------------------------
def _add_tessa_feminine_brow_and_lash_column(
    col: HA.StrandCollector,
    rng: np.random.Generator,
    u0: float = 0.90,
    u1: float = 1.00,
):
    """
    Column 5 (u in [0.90, 1.00], 205 x 1024 px at 2048x1024):
      - Upper half (Y in [0.522, 0.978]): DELICATE FEATHERED FEMININE NORDIC EYEBROW!
        ~410 fine individual tapered 3D micro-hairs (skin visibly breathes between hairs,
        soft airy medial head, refined slender sculpted arch, crisp tapered outer tail —
        ZERO thick solid painted-bar appearance!).
      - Lower half (Y in [0.025, 0.478]): Refined curved feminine clustered upper (~235)
        and delicate sparse lower (~95) eyelashes!
    """
    x0 = u0 * HA.WORLD_W
    x1 = u1 * HA.WORLD_W
    w = x1 - x0
    t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)

    # --- 5A. Natural Softly Full Feathered Feminine Nordic Eyebrow ---
    by0, by1 = 0.538, 0.962
    bx_mid = x0 + 0.48 * w
    # Natural athletic Swedish woman brow width: full enough to read cleanly at 2.4 m,
    # finely feathered with individual micro-hairs so skin breathes naturally at 0.48 m!
    b_half_max = 0.315 * w

    n_brows = 620
    for _ in range(n_brows):
        # Soft airy medial head, naturally full tidy body, gracefully tapered slender tail
        u_along = float(rng.beta(1.42, 1.48))
        head_env = 0.62 + 0.38 * float(np.clip(u_along / 0.15, 0.0, 1.0))
        tail_env = float(np.clip((1.0 - u_along) / 0.40, 0.14, 1.0)) ** 0.88
        half_w = b_half_max * head_env * tail_env * (1.0 + 0.08 * math.sin(math.pi * u_along))

        # Defined lower brow contour with softly feathered upper hairs
        v_raw = float(rng.normal(-0.06, 0.55))
        v_cross = float(np.clip(v_raw, -1.00, 1.04))

        # Graceful natural Nordic arch peaking at u_along ~ 0.64
        arch_x = bx_mid + 0.070 * w * math.sin(math.pi * (u_along ** 0.78)) - 0.022 * w * (u_along ** 2.4)
        rx = arch_x + v_cross * half_w
        ry = by0 + u_along * (by1 - by0)

        medial_up = 1.0 - float(np.clip(u_along / 0.24, 0.0, 1.0))
        tail_dn = float(np.clip((u_along - 0.60) / 0.40, 0.0, 1.0))
        chevron_x = 0.58 * medial_up - 0.34 * v_cross * (1.0 - 0.42 * medial_up) - 0.16 * tail_dn
        dy_dir = 0.36 + 0.78 * (1.0 - 0.54 * medial_up)
        ang = math.atan2(dy_dir, chevron_x) + float(rng.normal(0.0, 0.095))

        blen = float(rng.uniform(0.032, 0.056) * (1.0 - 0.26 * u_along) * (1.0 - 0.16 * min(abs(v_cross), 1.0)))
        bend = float(rng.uniform(-0.12, 0.12)) * blen

        dx = math.cos(ang) * blen
        dy = math.sin(ang) * blen
        px_n = -math.sin(ang)
        py_n = math.cos(ang)

        z0 = float(rng.uniform(-0.0020, 0.0008))
        z_lift = float(rng.uniform(0.0014, 0.0032))

        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.35 * dx + 0.55 * bend * px_n, ry + 0.35 * dy + 0.55 * bend * py_n, z0 + 0.60 * z_lift], dtype=np.float32)
        p2 = np.array([rx + 0.72 * dx + 0.75 * bend * px_n, ry + 0.72 * dy + 0.75 * bend * py_n, z0 + 0.90 * z_lift], dtype=np.float32)
        p3 = np.array([rx + dx, ry + dy, z0 + 0.75 * z_lift], dtype=np.float32)

        pts = HA.eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = HA.soft_contain_x(pts[:, 0], x0 + 0.05 * w, x1 - 0.05 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.522, 0.978)

        # Fine crisp individual tapered micro-hairs (zero solid painted bar, clearly readable!)
        r_px = float(rng.uniform(1.10, 1.88))
        r_grow = np.clip(t / 0.14, 0.0, 1.0)
        t_fade = np.clip((1.0 - t) / 0.46, 0.0, 1.0) ** 1.18
        radii = (0.5 * HA.PX * r_px * (0.30 + 0.70 * r_grow) * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.05, 0.95)), rt_vals=t)

    # --- 5B. Refined Feminine Clustered Upper & Subtle Lower Eyelashes ---
    ly0, ly1 = 0.034, 0.466
    n_upper_tufts = 38
    tuft_u = np.linspace(0.02, 0.98, n_upper_tufts) + rng.uniform(-0.010, 0.010, n_upper_tufts)
    tuft_ys = ly0 + np.clip(tuft_u, 0.01, 0.99) * (ly1 - ly0)

    n_upper_lashes = 235
    for i in range(n_upper_lashes):
        u_lid = float(np.clip((i + rng.uniform(-0.42, 0.42)) / float(n_upper_lashes), 0.0, 1.0))
        t_idx = int(np.clip(round(u_lid * (n_upper_tufts - 1)), 0, n_upper_tufts - 1))
        ry = ly0 + u_lid * (ly1 - ly0)
        tuft_y = float(tuft_ys[t_idx])
        rx = x0 + 0.088 * w + float(rng.uniform(-0.010, 0.010)) * w

        # Gracefully longer toward outer 2/3 of upper lid for subtle Nordic almond frame
        len_profile = 0.38 + 0.62 * math.sin(math.pi * (u_lid ** 0.74))
        lash_len = (0.41 * w) * len_profile * float(rng.uniform(0.74, 1.14))
        fan_y = (u_lid - 0.28) * 0.030 + (tuft_y - ry) * 0.72 + float(rng.normal(0.0, 0.0045))
        curve_y = float(rng.normal(0.0, 0.0038))

        z0 = float(rng.uniform(-0.0014, 0.0014))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.35 * lash_len, ry + 0.22 * fan_y + curve_y, z0 + 0.0016], dtype=np.float32)
        p2 = np.array([rx + 0.72 * lash_len, ry + 0.72 * fan_y + 0.5 * curve_y, z0 + 0.0032], dtype=np.float32)
        p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0020], dtype=np.float32)

        pts = HA.eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = np.clip(pts[:, 0], x0 + 0.05 * w, x0 + 0.52 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.022, 0.480)

        r_px = float(rng.uniform(0.95, 1.65))
        t_fade = np.clip(1.0 - t, 0.0, 1.0) ** 1.18
        radii = (0.5 * HA.PX * r_px * (0.03 + 0.97 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.04, 0.42)), rt_vals=t)

    # Subtle sparse delicate lower lashes
    n_lower_tufts = 20
    ltuft_ys = ly0 + 0.03 + np.linspace(0.0, 1.0, n_lower_tufts) * (ly1 - ly0 - 0.06)
    n_lower_lashes = 96
    for i in range(n_lower_lashes):
        u_lid = float(np.clip((i + rng.uniform(-0.48, 0.48)) / float(n_lower_lashes), 0.0, 1.0))
        ry = 0.060 + u_lid * (0.440 - 0.060)
        t_idx = int(np.clip(round(u_lid * (n_lower_tufts - 1)), 0, n_lower_tufts - 1))
        rx = x0 + 0.625 * w + float(rng.uniform(-0.008, 0.008)) * w

        len_profile = 0.36 + 0.64 * math.sin(math.pi * (u_lid ** 0.80))
        lash_len = (0.22 * w) * len_profile * float(rng.uniform(0.65, 1.10))
        fan_y = (u_lid - 0.35) * 0.016 + (float(ltuft_ys[t_idx]) - ry) * 0.55 + float(rng.normal(0.0, 0.0042))

        z0 = float(rng.uniform(-0.0012, 0.0012))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.38 * lash_len, ry + 0.28 * fan_y, z0 + 0.0010], dtype=np.float32)
        p2 = np.array([rx + 0.74 * lash_len, ry + 0.72 * fan_y, z0 + 0.0018], dtype=np.float32)
        p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0012], dtype=np.float32)

        pts = HA.eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = np.clip(pts[:, 0], x0 + 0.58 * w, x1 - 0.04 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.028, 0.472)

        r_px = float(rng.uniform(0.75, 1.25))
        t_fade = np.clip(1.0 - t, 0.0, 1.0) ** 1.20
        radii = (0.5 * HA.PX * r_px * (0.03 + 0.97 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.04, 0.35)), rt_vals=t)


def ensure_tessa_hair_atlas(tex_dir: Path, force_rebake: bool = False) -> Path:
    """
    Bake Tessa's dedicated 2048x1024 Cycles 3D Silky Nordic Hair + Delicate Feathered Feminine
    Eyebrow & Curved Eyelash Multi-Channel Atlas directly into `tex_dir`:
      - Col 0 [0.00..0.22]: Silky swept volume core clump with softly staggered roots (NO flat root wall!)
      - Col 1 [0.22..0.44]: 4 silky combed golden-blonde flowing sub-locks
      - Col 2 [0.44..0.64]: Tapered ponytail & nape swept locks
      - Col 3 [0.64..0.78]: Airy silky flyaways & delicate face-framing temple tendrils
      - Col 4 [0.78..0.90]: Ultra-soft baby-hair forehead & temple hairline feathering strip
      - Col 5 [0.90..1.00]: Delicate feathered feminine Nordic brow (upper) & curved lashes (lower)

    Preserves the caller's active Blender scene completely by baking in an isolated temporary Scene!
    """
    required = (
        "hair_atlas_alpha.png",
        "hair_atlas_id.png",
        "hair_atlas_root_tip.png",
        "hair_atlas_normal.png",
        "hair_atlas_flow.png",
        "hair_atlas_ao.png",
    )
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    if (not force_rebake) and all((tex_dir / fn).exists() for fn in required):
        print(f"[TessaAtlas] Reusing cached Cycles Nordic hair/brow/lash atlas in {tex_dir}")
        return tex_dir

    print("[TessaAtlas] Baking dedicated 2048x1024 Cycles 3D Silky Nordic Hair + Feathered Brow/Lash Atlas...")
    t0 = time.time()

    orig_scene = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    atlas_scene = bpy.data.scenes.new("TessaHairAtlasBakeScene")
    if bpy.context.window:
        bpy.context.window.scene = atlas_scene

    old_w, old_h, old_px = HA.ATLAS_W, HA.ATLAS_H, HA.PX
    HA.ATLAS_W, HA.ATLAS_H = 2048, 1024
    HA.PX = HA.WORLD_W / float(HA.ATLAS_W)

    created_objs = []
    try:
        rng = np.random.default_rng(34092026)
        col = HA.StrandCollector(n_seg=22, n_rad=5)

        # Col 0 [0.00..0.22]: Silky Dense Swept Core Clump (silky continuous foundation -> ZERO pinhole speckle!)
        HA.add_coherent_hair_column(
            col, rng, 0.00, 0.22,
            sub_bundles=[
                (0.18, 0.22, 0.27, 0.96, 0.14, -0.0010, 1.05),
                (0.41, 0.43, 0.29, 0.99, 0.06, 0.0005, 1.30),
                (0.61, 0.59, 0.28, 0.98, 0.09, -0.0004, 1.25),
                (0.82, 0.78, 0.25, 0.95, 0.17, -0.0012, 1.00),
            ],
            n_strands=1360, r_px_min=1.35, r_px_max=2.25,
            shared_wave_amp=0.050, shared_wave_freq=1.20, shared_wave_phase=0.35,
            clump_tightness=0.40, tip_converge=0.55,
            root_taper_len=0.14, tip_taper_start=0.64, stray_prob=0.05, vellus_mode=False,
        )

        # Col 1 [0.22..0.44]: 4 Silky Combed Flowing Golden-Blonde Ribbon Sub-Locks
        HA.add_coherent_hair_column(
            col, rng, 0.22, 0.44,
            sub_bundles=[
                (0.16, 0.18, 0.16, 0.96, 0.14, -0.0008, 0.95),
                (0.39, 0.36, 0.18, 0.99, 0.06, 0.0010, 1.20),
                (0.62, 0.65, 0.18, 0.98, 0.08, 0.0008, 1.20),
                (0.84, 0.80, 0.15, 0.94, 0.18, -0.0010, 0.90),
            ],
            n_strands=1120, r_px_min=1.15, r_px_max=1.95,
            shared_wave_amp=0.070, shared_wave_freq=1.40, shared_wave_phase=1.15,
            clump_tightness=0.60, tip_converge=0.70,
            root_taper_len=0.16, tip_taper_start=0.58, stray_prob=0.07, vellus_mode=False,
        )

        # Col 2 [0.44..0.64]: Tapered Sleek Ponytail & Nape Locks
        HA.add_coherent_hair_column(
            col, rng, 0.44, 0.64,
            sub_bundles=[
                (0.24, 0.30, 0.17, 0.95, 0.14, -0.0006, 0.95),
                (0.50, 0.50, 0.20, 0.98, 0.05, 0.0010, 1.25),
                (0.76, 0.70, 0.16, 0.94, 0.16, -0.0008, 0.90),
            ],
            n_strands=780, r_px_min=0.90, r_px_max=1.60,
            shared_wave_amp=0.065, shared_wave_freq=1.35, shared_wave_phase=2.10,
            clump_tightness=0.58, tip_converge=0.78,
            root_taper_len=0.22, tip_taper_start=0.56, stray_prob=0.09, vellus_mode=False,
        )

        # Col 3 [0.64..0.78]: Airy Silky Flyaways & Delicate Face-Framing Temple Tendrils
        HA.add_coherent_hair_column(
            col, rng, 0.64, 0.78,
            sub_bundles=[
                (0.24, 0.28, 0.14, 0.95, 0.16, 0.0002, 0.85),
                (0.52, 0.48, 0.15, 0.97, 0.06, 0.0008, 1.10),
                (0.78, 0.74, 0.13, 0.92, 0.22, -0.0006, 0.75),
            ],
            n_strands=260, r_px_min=0.72, r_px_max=1.32,
            shared_wave_amp=0.105, shared_wave_freq=1.65, shared_wave_phase=0.80,
            clump_tightness=0.45, tip_converge=0.68,
            root_taper_len=0.24, tip_taper_start=0.50, stray_prob=0.22, vellus_mode=False,
        )

        # Col 4 [0.78..0.90]: Ultra-Soft Baby-Hair Forehead & Temple Hairline Feathering Strip
        HA.add_coherent_hair_column(
            col, rng, 0.78, 0.90,
            sub_bundles=[
                (0.25, 0.28, 0.26, 0.96, 0.06, 0.0000, 1.0),
                (0.52, 0.50, 0.28, 0.97, 0.05, 0.0004, 1.15),
                (0.76, 0.72, 0.25, 0.95, 0.08, -0.0003, 0.95),
            ],
            n_strands=235, r_px_min=0.60, r_px_max=1.12,
            shared_wave_amp=0.070, shared_wave_freq=1.20, shared_wave_phase=1.60,
            clump_tightness=0.25, tip_converge=0.35,
            root_taper_len=0.28, tip_taper_start=0.46, stray_prob=0.26, vellus_mode=True,
        )

        # Col 5 [0.90..1.00]: Delicate Feathered Feminine Nordic Eyebrow + Curved Eyelashes
        _add_tessa_feminine_brow_and_lash_column(col, rng, u0=0.90, u1=1.00)

        strand_obj = col.build_blender_mesh("TessaHairAtlasStrands")
        cam_obj = HA.build_ortho_camera()
        backdrop = HA.build_ao_backdrop()
        created_objs = [strand_obj, cam_obj, backdrop]

        def bake_ch(mode, filename, samples, fw, bw=True, default_rgb=(0.5, 0.5, 0.5)):
            tmp_p = tex_dir / f"_tmp_tessa_{mode}.png"
            HA.render_pass(
                strand_obj, mode, tmp_p, samples=samples, filter_width=fw,
                raw_mode=True, backdrop=backdrop, lights=None,
            )
            rgba = HA.load_png_rgba(tmp_p)
            if mode == "alpha":
                arr = np.clip(rgba[:, :, 3], 0.0, 1.0)
                # Subtle organic root feather ONLY on top 3.5% (V in 0.965..1.0) so HairCore roots
                # stay dense right up to the hairline without receding into a bald gap!
                # Note: HA.load_png_rgba returns BOTTOM-UP arrays (row 0 = V=0 tip, row h-1 = V=1 root)!
                h_a, w_a = arr.shape
                u_x = np.linspace(0.0, 1.0, w_a, dtype=np.float32)[None, :]
                v_y = np.linspace(0.0, 1.0, h_a, dtype=np.float32)[:, None]
                is_hair = u_x < 0.896
                jit = 0.016 * np.sin(u_x * 240.0) + 0.010 * np.cos(u_x * 520.0)
                root_soft = _smoothstep_np(0.998 - np.abs(jit) * 0.3, 0.958 - jit, v_y)
                arr = np.where(is_hair, arr * root_soft, arr)
                HA.save_png_array(tex_dir / filename, arr, mode="BW", is_data=True)
            else:
                dil = HA.dilate_fast(rgba, default_rgb, iterations=10, alpha_thresh=0.06)
                if mode == "normal":
                    nv = dil * 2.0 - 1.0
                    nv[:, :, 2] = np.maximum(nv[:, :, 2], 0.08)
                    nv = nv / np.maximum(np.linalg.norm(nv, axis=2, keepdims=True), 1e-6)
                    dil = np.clip(nv * 0.5 + 0.5, 0.0, 1.0)
                out_arr = dil[:, :, 0] if bw else dil
                HA.save_png_array(tex_dir / filename, out_arr, mode="BW" if bw else "RGB", is_data=True)
            if tmp_p.exists():
                tmp_p.unlink()

        bake_ch("alpha", "hair_atlas_alpha.png", samples=24, fw=1.35, bw=True)
        bake_ch("id", "hair_atlas_id.png", samples=4, fw=0.55, bw=True, default_rgb=(0.5, 0.5, 0.5))
        bake_ch("root_tip", "hair_atlas_root_tip.png", samples=12, fw=1.0, bw=True, default_rgb=(0.5, 0.5, 0.5))
        bake_ch("normal", "hair_atlas_normal.png", samples=16, fw=1.20, bw=False, default_rgb=(0.5, 0.5, 1.0))
        bake_ch("flow", "hair_atlas_flow.png", samples=8, fw=0.95, bw=False, default_rgb=(0.5, 0.0, 0.5))
        bake_ch("ao", "hair_atlas_ao.png", samples=20, fw=1.30, bw=True, default_rgb=(0.78, 0.78, 0.78))
        print(f"[TessaAtlas] Baked 6 Cycles 2048x1024 Nordic hair/brow/lash maps in {time.time() - t0:.1f}s -> {tex_dir}")
    finally:
        HA.ATLAS_W, HA.ATLAS_H, HA.PX = old_w, old_h, old_px
        for o in created_objs:
            if o is not None and o.name in bpy.data.objects:
                d = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if d is not None and d.users == 0:
                    if isinstance(d, bpy.types.Mesh):
                        bpy.data.meshes.remove(d)
                    elif isinstance(d, bpy.types.Camera):
                        bpy.data.cameras.remove(d)
        if bpy.context.window and orig_scene is not None:
            bpy.context.window.scene = orig_scene
        if atlas_scene.name in bpy.data.scenes:
            bpy.data.scenes.remove(atlas_scene)

    return tex_dir


# ---------------------------------------------------------------------------
# 3. Exported API #1: Post-MPFB Craniofacial Micro-Sculpt (Strictly Above Neck Seam!)
# ---------------------------------------------------------------------------
def refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None:
    """
    Subtle hero Nordic craniofacial refinement applied strictly to vertices ABOVE the neck
    collar seam (`z > neck_seam_z`):
      - Refined straight Nordic nose dorsum, delicate nasal tip & clean alar creases
      - Crisp high malar Scandinavian cheekbones + soft sub-malar poise
      - Defined upper eyelid crease contour & clean orbital framing
      - Natural philtrum & delicately contoured peach-rose Cupid's bow lips
      - Clean tapered feminine jawline & poised chin
    Guarantees:
      - Exact 0.0000 mm displacement on every vertex at or below `neck_seam_z`!
      - Exact 0.0000 mm Z shift on skull apex (`TARGET_SKULL_HEIGHT = 1.7120 m` untouched)!
      - Preserves `eyes_closed` and `smile_warm` shape key offsets seamlessly!
    """
    info = _infer_head_info(body_obj, head_info)
    eye_z = float(info["eye_z"])
    eye_fwd = float(info["eye_fwd"])
    neck_seam_z = float(info["neck_seam_z"])

    mesh = body_obj.data
    n = len(mesh.vertices)
    has_sk = mesh.shape_keys is not None and "Basis" in mesh.shape_keys.key_blocks

    co = np.empty((n, 3), dtype=np.float64)
    if has_sk:
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", co.ravel())
    else:
        mesh.vertices.foreach_get("co", co.ravel())

    # Blender Z-up coordinates: x = +right, y = +forward, z = +up
    x, y_fwd, z_up = co[:, 0], co[:, 1], co[:, 2]
    ax = np.abs(x)
    h = z_up - eye_z

    # HARD NECK COLLAR SEAM GUARD: exact 0.0 at & below neck_seam_z, smooth ramp over 22 mm above
    above_neck = _smoothstep_np(neck_seam_z, neck_seam_z + 0.022, z_up).astype(np.float64)
    # Zero Z edit near crown apex so TARGET_SKULL_HEIGHT never moves by even 0.01 mm!
    below_apex = (1.0 - _smoothstep_np(eye_z + 0.055, eye_z + 0.082, z_up)).astype(np.float64)
    head_env = above_neck * below_apex

    front = np.clip((y_fwd - (eye_fwd - 0.044)) / 0.052, 0.0, 1.0) * head_env

    def g2(cx, ch, wx, wh):
        return np.exp(-((ax - cx) / wx) ** 2 - ((h - ch) / wh) ** 2)

    dx = np.zeros(n, dtype=np.float64)
    dy = np.zeros(n, dtype=np.float64)
    dz = np.zeros(n, dtype=np.float64)

    # 1. Crisp high Nordic malar cheekbones + subtle sub-malar hollowing
    malar = g2(0.0395, -0.0165, 0.0175, 0.0135) * front
    dy += 0.0020 * malar
    dx += np.sign(x) * 0.0014 * malar
    submalar = g2(0.0445, -0.045, 0.0165, 0.0160) * front
    dy -= 0.0012 * submalar

    # 2. Clean refined Nordic jawline tapering smoothly to poised chin
    jaw_front = np.clip((y_fwd - (eye_fwd - 0.088)) / 0.052, 0.0, 1.0) * head_env
    jaw_taper = g2(0.049, -0.075, 0.019, 0.021) * jaw_front
    dx -= np.sign(x) * 0.0018 * jaw_taper
    chin_poise = g2(0.0, -0.095, 0.0155, 0.0125) * front
    dy += 0.0012 * chin_poise

    # 3. Refined straight Nordic nose dorsum, delicate tip & crisp alar creases
    nasion = g2(0.0, 0.002, 0.0080, 0.0055) * front
    dy -= 0.0010 * nasion
    bridge_refine = g2(0.0085, -0.016, 0.0045, 0.014) * front
    dx -= np.sign(x) * 0.00055 * bridge_refine
    nose_tip_h = float(info["nose_tip_h_rel"])
    alar_gr = g2(0.0158, nose_tip_h - 0.001, 0.0026, 0.0058) * front
    dy -= 0.0014 * alar_gr
    tip_poise = g2(0.0, nose_tip_h + 0.001, 0.0072, 0.0065) * front
    dy += 0.0007 * tip_poise
    dz += 0.0004 * tip_poise

    # 4. Defined upper eyelid crease fold (clean Scandinavian orbital structure)
    lid_crease = g2(0.0300, 0.0072, 0.0135, 0.0026) * front
    dy -= 0.00055 * lid_crease

    # 5. Natural philtrum dimple & delicately contoured lips with calm resting corner poise
    lip_h = float(info["lip_h_rel"])
    philtrum = g2(0.0, lip_h + 0.0125, 0.0036, 0.0052) * front
    dy -= 0.00085 * philtrum
    mouth_env = front * np.clip((0.042 - ax) / 0.015, 0.0, 1.0) * np.clip((0.018 - np.abs(h - lip_h)) / 0.009, 0.0, 1.0)
    dz += 0.0011 * mouth_env * g2(0.0235, lip_h, 0.0095, 0.0075)
    # Subtle soft lower-lip fullness center contour
    lower_lip = g2(0.0, lip_h - 0.0048, 0.0115, 0.0035) * front
    dy += 0.00065 * lower_lip

    # Enforce absolute strict zero below neck_seam_z (bit-exact guarantee!)
    below_mask = z_up <= neck_seam_z
    dx[below_mask] = 0.0
    dy[below_mask] = 0.0
    dz[below_mask] = 0.0

    delta = np.column_stack([dx, dy, dz])
    max_below = float(np.max(np.linalg.norm(delta[below_mask], axis=1))) if np.any(below_mask) else 0.0
    max_head = float(np.max(np.linalg.norm(delta, axis=1)))

    if has_sk:
        # Preserve exact relative offsets of all non-Basis shape keys (eyes_closed, smile_warm)
        for kb in mesh.shape_keys.key_blocks:
            k_co = np.empty((n, 3), dtype=np.float64)
            kb.data.foreach_get("co", k_co.ravel())
            k_co += delta
            kb.data.foreach_set("co", k_co.ravel())
        # Sync mesh.vertices with Basis
        b_co = np.empty((n, 3), dtype=np.float64)
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", b_co.ravel())
        mesh.vertices.foreach_set("co", b_co.ravel())
    else:
        co += delta
        mesh.vertices.foreach_set("co", co.ravel())

    mesh.update()
    print(
        f"[TessaFaceSculpt] Refined head strictly above neck_seam_z={neck_seam_z:.4f} m | "
        f"max_head_delta={max_head*1000:.2f} mm | max_below_neck={max_below*1000:.6f} mm"
    )


# ---------------------------------------------------------------------------
# 4. 4K Scandinavian Skin + 2K Nordic Eyes + `ultra_config.json`
# ---------------------------------------------------------------------------
def _build_nordic_micro_pore_normal_2k(size: int = 2048, seed: int = 4407) -> np.ndarray:
    """Seamless 2K biological Voronoi epidermal micro-creases + delicate Scandinavian pores."""
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((size, size), dtype=np.float32)
    u, v = xx / float(size), yy / float(size)

    def voronoi_creases(gx, gy, jitter=0.82, crease_w=0.14):
        pts_x = (np.arange(gx)[None, :] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        pts_y = (np.arange(gy)[:, None] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        px, py = u * gx, v * gy
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        f1 = np.full((size, size), 1e6, dtype=np.float32)
        f2 = np.full((size, size), 1e6, dtype=np.float32)
        for dy_i in (-1, 0, 1):
            ny = (iy + dy_i) % gy
            for dx_i in (-1, 0, 1):
                nx = (ix + dx_i) % gx
                cx = pts_x[ny, nx] + (ix + dx_i - nx)
                cy = pts_y[ny, nx] + (iy + dy_i - ny)
                d = np.hypot((px - cx) * 0.92, (py - cy) * 1.08)
                sm = d < f1
                f2 = np.where(sm, f1, np.minimum(f2, d))
                f1 = np.where(sm, d, f1)
        edge = np.maximum(0.0, f2 - f1)
        return (1.0 - np.exp(-((edge / crease_w) ** 1.8))).astype(np.float32)

    def pore_layer(g, density, r_min, r_max, depth):
        pts_x = (np.arange(g)[None, :] + 0.5 + rng.uniform(-0.36, 0.36, (g, g))).astype(np.float32)
        pts_y = (np.arange(g)[:, None] + 0.5 + rng.uniform(-0.36, 0.36, (g, g))).astype(np.float32)
        active = (rng.random((g, g)) < density).astype(np.float32)
        rad = rng.uniform(r_min, r_max, (g, g)).astype(np.float32)
        amp = rng.uniform(0.55, 1.05, (g, g)).astype(np.float32) * active
        px, py = u * g, v * g
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        pits = np.zeros((size, size), dtype=np.float32)
        for dy_i in (-1, 0, 1):
            ny = (iy + dy_i) % g
            for dx_i in (-1, 0, 1):
                nx = (ix + dx_i) % g
                cx = pts_x[ny, nx] + (ix + dx_i - nx)
                cy = pts_y[ny, nx] + (iy + dy_i - ny)
                d2 = ((px - cx) * 0.94) ** 2 + ((py - cy) * 1.06) ** 2
                r = rad[ny, nx]
                pit = np.exp(-d2 / (r * r)) - 0.14 * np.exp(-d2 / (2.4 * r * r))
                pits -= depth * amp[ny, nx] * pit
        return pits

    c1 = voronoi_creases(26, 24, jitter=0.82, crease_w=0.14)
    c2 = voronoi_creases(52, 48, jitter=0.86, crease_w=0.15)
    p1 = pore_layer(48, density=0.46, r_min=0.062, r_max=0.110, depth=0.42)
    p2 = pore_layer(96, density=0.34, r_min=0.068, r_max=0.120, depth=0.22)
    hmap = P.box_blur_2d(0.40 * c1 + 0.24 * c2 + p1 + p2, radius=1, passes=1)
    return P.height_to_normal_01(hmap, strength=2.6)


def _sculpt_tessa_hires_callback(eye_z: float, eye_fwd: float, lip_h: float, nose_tip_h: float):
    """High-res Cycles normal relief callback (alar creases, Cupid's bow, philtrum, lid fold, clavicles)."""
    def apply(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrm = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrm.ravel())
        x, fwd, z_up = co.T
        ax = np.abs(x)
        h = z_up - eye_z
        front = np.clip((fwd - eye_fwd + 0.042) / 0.030, 0.0, 1.0)
        d = np.zeros(n, dtype=np.float32)

        def soft_crease(dist, width, depth, env):
            q = dist / width
            d[:] += depth * env * (0.18 * np.exp(-((q - 1.6) / 1.4) ** 2) - np.exp(-q * q))

        # 1. Crisp alar-facial groove around nostril wings
        u_ala = np.clip((nose_tip_h + 0.006 - h) / 0.013, 0.0, 1.0)
        ala_arc = 0.0134 + 0.0034 * np.sin(math.pi * u_ala)
        soft_crease(ax - ala_arc, 0.0012, 0.00056, np.maximum(0.0, np.sin(math.pi * u_ala)) ** 0.7 * front)

        # 2. Delicate youthful 34yo nasolabial smile contour (soft, never harsh)
        u_nl = np.clip((-h - 0.028) / 0.044, 0.0, 1.0)
        arc_nl = 0.0155 + 0.0215 * u_nl - 0.006 * u_nl * u_nl
        soft_crease(ax - arc_nl, 0.0036, 0.00020, np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.9 * front)

        # 3. Delicate vermilion Cupid's bow white-roll & subtle philtrum columns
        lip_env = np.exp(-((ax / 0.0215) ** 3.0)) * front
        cupid = 0.0012 * np.exp(-(((ax - 0.0054) / 0.0038) ** 2)) - 0.00075 * np.exp(-((ax / 0.0032) ** 2))
        d += 0.00025 * lip_env * np.exp(-(((h - (lip_h + 0.0048) - cupid) / 0.0012) ** 2))
        d += 0.00024 * front * np.exp(-(((ax - 0.0056) / 0.0026) ** 2 + ((h - (lip_h + 0.0130)) / 0.0052) ** 2))

        # 4. Crisp upper eyelid fold crease
        lid_env = np.exp(-(np.abs((ax - 0.0302) / 0.0138) ** 3.5)) * front
        soft_crease(h - 0.0070 + 0.0024 * ((ax - 0.0302) / 0.0138) ** 2, 0.0013, 0.00040, lid_env)

        # 5. Subtle athletic clavicle ridge (seamless body continuity)
        clav = (
            np.exp(-(((z_up - 1.385 - 0.012 * (ax / 0.12)) / 0.012) ** 2))
            * np.exp(-(((ax - 0.072) / 0.048) ** 2))
            * np.clip((fwd - 0.020) / 0.030, 0.0, 1.0)
        )
        d += 0.0011 * clav

        co += nrm * d[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return apply


def _bake_tessa_eyes_2k(eyes_obj, tex_dir: Path) -> dict:
    """
    Bake crystal-clear 2048x2048 Nordic ice-blue-gray iris texture:
      - Delicate radial starburst stroma + dark Fuchs crypts + circumferential furrows
      - Subtle Scandinavian golden-amber central collarette ring
      - Crisp dark-slate limbal ring + jet-black optical pupil
      - Clean warm-ivory sclera with delicate far-corner capillaries & ZERO dark-gray baked orbital AO!
      - Companion 1024x1024 `sclera_normal.png`!
    """
    sz = 2048
    rng = np.random.default_rng(77341)
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    centers = ((723.3 * 2.0, 302.8 * 2.0), (300.3 * 2.0, 718.3 * 2.0))
    iris_r = 117.0 * 2.0

    sclera_noise = (
        0.50 * P.smooth_noise_2d(rng, sz, 20)
        + 0.30 * P.smooth_noise_2d(rng, sz, 56)
        + 0.20 * P.smooth_noise_2d(rng, sz, 128)
    )
    # Clean luminous warm-ivory sclera (ZERO dark-gray baked orbital AO!)
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    alb[:] = S3.rgb("F0EBE4") * (0.975 + 0.028 * sclera_noise)[:, :, None]
    sclera_h = 0.20 * sclera_noise

    for idx_e, (cx, cy) in enumerate(centers):
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)

        # Delicate peripheral pink tint & fine wispy capillaries strictly in far sclera corners
        outer_s = _smoothstep_np(iris_r * 1.18, iris_r * 2.35, r) * (1.0 - _smoothstep_np(iris_r * 2.6, iris_r * 3.5, r))
        v1 = np.abs(np.sin(13.0 * th + 2.1 * np.sin(0.015 * r + idx_e * 1.7) + 3.8 * sclera_noise))
        v2 = np.abs(np.sin(23.0 * th - 1.7 * np.cos(0.022 * r - idx_e * 2.1) + 4.1 * sclera_noise))
        veins = (
            np.clip((0.068 - v1) / 0.068, 0.0, 1.0) ** 2
            + 0.55 * np.clip((0.055 - v2) / 0.055, 0.0, 1.0) ** 2
        ) * outer_s * (0.55 + 0.45 * np.abs(np.cos(th)))
        pink = outer_s * (0.09 + 0.11 * np.abs(np.cos(th)))
        alb += pink[:, :, None] * (S3.rgb("DFB5AE") - alb)
        alb += np.clip(veins * 0.28, 0.0, 0.38)[:, :, None] * (S3.rgb("BC625C") - alb)
        sclera_h += veins * 0.20

        # Crystal-clear 2K Nordic ice-blue-gray iris with subtle golden-amber central collarette
        rn = r / iris_r
        ang_w = th + 0.055 * np.sin(7.0 * th + 0.018 * r) + 0.095 * sclera_noise
        fib_c = 0.5 + 0.5 * np.sin(58.0 * ang_w + 0.012 * r + idx_e)
        fib_m = 0.5 + 0.5 * np.cos(132.0 * ang_w - 0.020 * r + 0.85 * np.sin(19.0 * th))
        fib_f = 0.5 + 0.5 * np.sin(248.0 * ang_w + 0.032 * r)
        # Starburst radial trabeculae rays radiating cleanly from collarette outward
        starburst = (0.5 + 0.5 * np.sin(36.0 * ang_w + 0.4 * np.sin(11.0 * th))) ** 1.6
        stroma = 0.38 * fib_c + 0.32 * fib_m + 0.18 * fib_f + 0.12 * starburst

        # Subtle wavy collarette ring at rn ~ 0.45
        col_r = 0.44 + 0.042 * np.sin(9.0 * th + idx_e) + 0.024 * np.cos(17.0 * th) + 0.012 * np.sin(27.0 * th)
        collarette_ring = np.exp(-(((rn - col_r) / 0.095) ** 2))
        inner_zone = _smoothstep_np(col_r + 0.10, 0.30, rn)

        # Calibrated specifically for `eye_realistic.gdshader` (which lifts iris with pow(0.56) & sat 1.16)
        outer_slate = S3.rgb("3B5B73") * (0.74 + 0.50 * stroma)[:, :, None]     # deep Nordic fjord blue-slate
        mid_ice = S3.rgb("709EB8") * (0.80 + 0.44 * stroma)[:, :, None]         # luminous Nordic ice-blue-gray
        frost_ray = S3.rgb("AAC9DA") * (0.86 + 0.30 * starburst)[:, :, None]    # crystalline ice-silver trabeculae
        amber_ring = S3.rgb("B08E52") * (0.84 + 0.34 * fib_m)[:, :, None]       # subtle golden-amber central collarette!

        iris_col = outer_slate + (mid_ice - outer_slate) * _smoothstep_np(0.92, 0.46, rn)[:, :, None]
        # Radiating crystalline starburst rays across mid-stroma
        ray_w = np.clip(starburst * 0.42 * _smoothstep_np(0.88, 0.52, rn) * _smoothstep_np(0.32, 0.48, rn), 0.0, 0.55)
        iris_col += (frost_ray - iris_col) * ray_w[:, :, None]
        # Subtle warm golden-amber Nordic central collarette ring around pupillary border
        amber_w = np.clip(collarette_ring * 0.52 + inner_zone * 0.24 * (0.65 + 0.35 * fib_c), 0.0, 0.68)
        iris_col += (amber_ring - iris_col) * amber_w[:, :, None]

        # Delicate anatomical Fuchs crypts & fine circumferential contraction furrows
        crypts = (
            _smoothstep_np(0.62, 0.88, 1.0 - fib_c)
            * _smoothstep_np(0.38, 0.56, rn)
            * _smoothstep_np(0.92, 0.68, rn)
        )
        furrows = (0.5 + 0.5 * np.sin(rn * 42.0 + 0.5 * np.sin(5.0 * th))) ** 6.0 * _smoothstep_np(0.55, 0.86, rn)
        iris_col *= (1.0 - 0.32 * crypts - 0.12 * furrows)[:, :, None]

        # Crisp dark-slate limbal ring framing the ice-blue iris
        limbus = np.exp(-(((rn - 0.945) / 0.064) ** 2))
        iris_col += (limbus * 0.88)[:, :, None] * (S3.rgb("152230") - iris_col)

        # Razor-clean jet-black optical pupil (stays strictly below pupil_clear lum threshold in eye_realistic.gdshader)
        pupil_r = 0.295 + 0.006 * np.sin(11.0 * th)
        pupil_mask = 1.0 - _smoothstep_np(pupil_r - 0.026, pupil_r + 0.016, rn)
        iris_col += pupil_mask[:, :, None] * (S3.rgb("050608") - iris_col)

        # Clean feathered limbal transition onto warm-ivory sclera
        iris_blend = 1.0 - _smoothstep_np(0.965, 1.032, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]

        # Soft natural upper-lid proximity shading ONLY along far upper sclera rim (~22% max,
        # warm neutral — NEVER dark gray orbital AO!) so the eyeball sits grounded at 0.48 m AND 2.4 m!
        upper_lid_soft = np.clip((cy - dy - 52.0 + 0.00024 * dx * dx) / 165.0, 0.0, 1.0) * np.clip((580.0 - r) / 130.0, 0.0, 1.0)
        alb *= (1.0 - 0.22 * (upper_lid_soft ** 1.35))[:, :, None]

    eye_img = P.create_packed_blender_image(
        "tessa_eyes_albedo_2k", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=94
    )
    mat_eye = P.make_pbr_material("Mat_Eyes", albedo_img=eye_img, roughness=0.022, metallic=0.0)
    bsdf = next(n for n in mat_eye.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Coat Weight"].default_value = 0.96
    bsdf.inputs["Coat Roughness"].default_value = 0.016
    eyes_obj.data.materials.clear()
    eyes_obj.data.materials.append(mat_eye)

    sclera_nrm_path = tex_dir / "sclera_normal.png"
    _save_png_td(
        sclera_nrm_path,
        P.height_to_normal_01(P.resize_bilinear(sclera_h, 1024, 1024), strength=1.5),
        is_data=True,
    )
    print(f"[TessaEyes] Baked 2048x2048 Nordic ice-blue-gray iris (ZERO orbital AO) + 1024x1024 {sclera_nrm_path.name}")
    return {"eyes_albedo": (sz, sz), "sclera_normal": (1024, 1024)}


def _build_tessa_ultra_config_dict(existing_cfg: dict | None = None) -> dict:
    """
    Build Tessa's calibrated `ultra_config.json` (LINEAR Marschner hair/brow/lash RGB +
    Scandinavian fair SSS skin + crystal ice-blue eyes), strictly preserving any existing
    outfit mappings so Wave 2 stays 100% intact.
    """
    outfits_keep = {
        "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
        "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
        "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
        "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
        "shower": ["Outfit_Shower"],
        "underwear": ["Outfit_Underwear"],
        "toilet_pants_down": ["Outfit_Toilet_PantsDown"],
    }
    default_outfit = "work"
    if isinstance(existing_cfg, dict):
        if isinstance(existing_cfg.get("outfits"), dict):
            outfits_keep = existing_cfg["outfits"]
        if isinstance(existing_cfg.get("default_outfit"), str):
            default_outfit = existing_cfg["default_outfit"]

    return {
        "character_id": "tessa_lindholm",
        "display_name": "Dr. Tessa Lindholm",
        "height_m": TARGET_TOTAL_HEIGHT,
        "hair_atlas_dir": "res://assets/npc/textures/tessa",
        "fallback_texture_dir": "res://assets/npc/textures/harlan_v2",
        "companion_textures": {
            "skin_mask_tex": "res://assets/npc/textures/tessa/skin_mask.png",
            "micro_normal_tex": "res://assets/npc/textures/tessa/skin_micro_normal.png",
            "sclera_normal_tex": "res://assets/npc/textures/tessa/sclera_normal.png",
        },
        "skin": {
            "normal_strength": 0.94,
            "micro_tile": 32.0,
            "micro_strength": 0.44,
            "sss_scale": 0.62,
            "sss_screen_strength": 0.10,
            "dual_spec_scale": 0.48,
            "peach_fuzz_strength": 0.044,
            "sss_scatter_tint": [0.94, 0.33, 0.22],
            "ao_strength": 0.42,
        },
        "eyes": {
            "iris_center_a": [0.7063, 0.2957],
            "iris_center_b": [0.2933, 0.7015],
            "iris_radius_uv": 0.114,
            "parallax_depth": 0.025,
            "caustic_strength": 0.62,
            "cornea_roughness": 0.016,
            "sclera_roughness": 0.088,
            "iris_brightness": 1.18,
        },
        "eye_wetness": {
            "caruncle_color": [0.64, 0.30, 0.30],
            "meniscus_alpha": 0.15,
        },
        # Warm honey-ash root scalp backing (strictly inset behind hairline -> invisible at forehead/temples!)
        "scalp_cap": {
            "scalp_dark_color": [0.400, 0.330, 0.215],
            "scalp_silver_tint": [0.560, 0.475, 0.320],
            "max_opacity": 0.84,
            "micro_grain_strength": 0.12,
        },
        # True Scandinavian Golden-Honey-Ash-Blonde (calibrated live in bright Hab 2 Vulkan lighting!):
        #   Smooth brushed-back strand continuity (low-speckle MSAA edge + refined silver_scale!)
        "hair_core": {
            "color_dark": [0.435, 0.360, 0.236],
            "color_mid": [0.695, 0.592, 0.402],
            "color_pewter": [0.770, 0.672, 0.470],
            "color_silver": [0.835, 0.745, 0.540],
            "silver_scale": 0.36,
            "alpha_scissor": 0.16,
            "alpha_aa_edge": 0.34,
            "normal_strength": 0.42,
            "root_occlusion": 0.74,
            "ao_strength": 0.36,
            "spec_power_primary": 98.0,
            "spec_power_secondary": 30.0,
            "spec_intensity_primary": 0.028,
            "spec_intensity_secondary": 0.044,
            "rim_scatter": 0.024,
            "max_spec_clamp": 0.115,
            "shadow_transmission": 0.56,
        },
        "hair_fringe": {
            "color_dark": [0.415, 0.344, 0.226],
            "color_mid": [0.675, 0.574, 0.388],
            "color_pewter": [0.750, 0.654, 0.456],
            "color_silver": [0.820, 0.730, 0.528],
            "silver_scale": 0.32,
            "opacity_scale": 0.88,
            "alpha_gamma": 0.98,
            "normal_strength": 0.40,
            "root_occlusion": 0.72,
            "ao_strength": 0.34,
            "spec_power_primary": 96.0,
            "spec_power_secondary": 30.0,
            "spec_intensity_primary": 0.024,
            "spec_intensity_secondary": 0.038,
            "rim_scatter": 0.020,
            "max_spec_clamp": 0.100,
            "shadow_transmission": 0.56,
        },
        # Finely Feathered Nordic Cool Ash-Taupe Eyebrows (cooler & naturally darker than golden hair, ZERO yellow!)
        "eyebrows": {
            "color_dark": [0.105, 0.092, 0.076],
            "color_mid": [0.205, 0.180, 0.145],
            "color_pewter": [0.260, 0.232, 0.190],
            "color_silver": [0.310, 0.280, 0.235],
            "silver_scale": 0.0,
            "opacity_scale": 1.08,
            "alpha_gamma": 0.90,
            "normal_strength": 0.50,
            "root_occlusion": 0.82,
            "ao_strength": 0.34,
            "spec_intensity_primary": 0.020,
            "spec_intensity_secondary": 0.026,
            "rim_scatter": 0.010,
            "max_spec_clamp": 0.065,
            "shadow_transmission": 0.46,
        },
        # Soft Dark-Ash-Brown Feminine Eyelashes (LINEAR: clean natural dark-ash framing!)
        "eyelashes": {
            "color_dark": [0.032, 0.026, 0.022],
            "color_mid": [0.068, 0.056, 0.046],
            "color_pewter": [0.095, 0.080, 0.066],
            "color_silver": [0.125, 0.108, 0.090],
            "silver_scale": 0.0,
            "opacity_scale": 1.30,
            "alpha_gamma": 0.80,
            "normal_strength": 0.50,
            "root_occlusion": 0.86,
            "ao_strength": 0.30,
            "spec_intensity_primary": 0.024,
            "spec_intensity_secondary": 0.030,
            "rim_scatter": 0.010,
            "max_spec_clamp": 0.070,
        },
        "outfits": outfits_keep,
        "default_outfit": default_outfit,
    }


def build_face_textures_and_config(tex_dir: Path, body_obj, eyes_obj, head_info: dict) -> dict:
    """
    Exported API #2:
      - Bakes 4K Scandinavian facial skin Albedo (4096x4096), 4K Cycles High-to-Low Sculpt +
        Dermal Pore Normal (4096x4096), 4K Anatomical ORM / Lip Roughness (4096x4096) onto `body_obj`.
      - Writes 4K `skin_mask.png`, 2K `skin_micro_normal.png`, 1K `sclera_normal.png`, and
        calibrated LINEAR `ultra_config.json` into `tex_dir`.
      - Upgrades `eyes_obj` to 2K crystal-clear Nordic ice-blue-gray iris albedo (ZERO dark orbital AO).
      - Guarantees 100% seamless neck-to-body skin continuity (ZERO neck seam!).
    """
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    info = _infer_head_info(body_obj, head_info)

    eye_z = float(info["eye_z"])
    eye_fwd = float(info["eye_fwd"])
    lip_h = float(info["lip_h_rel"])
    nose_tip_h = float(info["nose_tip_h_rel"])

    size = 4096

    # 1. Clean Cycles AO (Body + Eyes + solid hair/brow occluders ONLY -> zero garment shadow baking!)
    ao_occluders = [body_obj]
    if eyes_obj is not None:
        ao_occluders.append(eyes_obj)
    for nm in ("ScalpUnderCap", "HairCore", "Eyebrows"):
        o = bpy.data.objects.get(nm)
        if o is not None and o.type == "MESH":
            ao_occluders.append(o)

    print("[TessaSkin4K] Baking 2K Cycles AO + 4K High-to-Low Facial Sculpt Normal...")
    ao_2k = P.bake_cycles_ao(body_obj, ao_occluders, size=2048, samples=44, fixed_samples=True)
    ao_4k = P.resize_bilinear(ao_2k, size, size)
    hi_nrm_4k = P.bake_cycles_high_to_low_normal(
        body_obj,
        _sculpt_tessa_hires_callback(eye_z, eye_fwd, lip_h, nose_tip_h),
        size=size,
        subsurf_levels=2,
        cage_extrusion=0.004,
    )

    # 2. Load CC0 base skins cleanly from MakeHuman CC0 archive
    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        s_yng = P.load_zip_image_rgba(
            assets, "skins/young_caucasian_female/young_lightskinned_female_diffuse.png", (size, size)
        )[:, :, :3]
        s_mid = P.load_zip_image_rgba(
            assets, "skins/middleage_caucasian_female/middleage_lightskinned_female_diffuse.png", (size, size)
        )[:, :, :3]
    src = 0.82 * s_yng + 0.18 * s_mid

    # 3. Bake exact 3D rest position on UV map (2048 -> upsampled cleanly to 4096)
    pos_2k = S3.positions(body_obj, 2048)
    pos_4k = P.resize_bilinear(pos_2k, size, size)
    wx, wy_fwd, wz_up = pos_4k[:, :, 0], pos_4k[:, :, 1], pos_4k[:, :, 2]
    ax = np.abs(wx)
    h_rel = wz_up - eye_z
    front_f = np.clip((wy_fwd - (eye_fwd - 0.042)) / 0.032, 0.0, 1.0)

    # Luminous fair cool-rosy Scandinavian porcelain-peach base (#D5A992)
    fh_sample = (ax < 0.028) & (np.abs(h_rel - 0.038) < 0.012) & (wy_fwd > eye_fwd - 0.01)
    src_mid = np.maximum(0.05, np.median(src[fh_sample], axis=0))
    nordic_base = S3.rgb("D5A992")

    # Completely erase baked flat dark CC0 eyebrows so our delicate 3D ash-taupe brows sit on clean skin!
    brow_clean = (
        np.exp(-(((ax - 0.029) / 0.024) ** 2 + ((h_rel - 0.0155) / 0.0085) ** 2))
        * np.clip((wy_fwd - (eye_fwd - 0.015)) / 0.020, 0.0, 1.0)
    )
    chest_clean = (
        _smoothstep_np(0.70, 0.78, wz_up)
        * (1.0 - _smoothstep_np(1.22, 1.32, wz_up))
        * (1.0 - _smoothstep_np(0.15, 0.18, ax))
    )
    keep_detail = 0.52 * (1.0 - 0.96 * brow_clean) * (1.0 - 0.88 * chest_clean)
    alb = nordic_base * (1.0 + (np.clip(src / src_mid, 0.70, 1.22) - 1.0) * keep_detail[:, :, None])

    # Organic dermal chromophore mottling across whole body (zero neck seam!)
    rng = np.random.default_rng(34077)
    n_macro = P.smooth_noise_2d(rng, size, 36)
    n_med = P.smooth_noise_2d(rng, size, 128)
    n_fine = P.smooth_noise_2d(rng, size, 420)

    alb[:, :, 0] *= 1.0 + 0.011 * n_macro + 0.005 * n_med
    alb[:, :, 1] *= 1.0 + 0.006 * n_macro - 0.003 * n_med
    alb[:, :, 2] *= 1.0 - 0.004 * n_macro - 0.003 * n_med

    def zone(cx, ch, wx_s, wh_s):
        return np.exp(-((ax - cx) / wx_s) ** 2 - ((h_rel - ch) / wh_s) ** 2)

    # Smooth fade ending cleanly ABOVE neck collar seam so neck -> clavicle -> body skin is 100% seamless!
    head_m = _smoothstep_np(-0.140, -0.095, h_rel)
    fh_z = zone(0.0, 0.044, 0.052, 0.024) * front_f * head_m
    nose_b = zone(0.0, -0.010, 0.0105, 0.015) * front_f * head_m
    nose_t = zone(0.0, nose_tip_h, 0.0125, 0.0125) * front_f * head_m
    nose_a = zone(0.0135, nose_tip_h - 0.001, 0.0072, 0.0078) * front_f * head_m
    nose_all = np.clip(nose_b * 0.72 + nose_t + nose_a * 0.80, 0.0, 1.0)
    cheek_z = zone(0.0385, -0.0205, 0.0235, 0.0185) * front_f * head_m
    ear_z = zone(0.072, -0.014, 0.017, 0.032) * np.exp(-(((wy_fwd - eye_fwd + 0.072) / 0.030) ** 2)) * head_m
    temple_z = zone(0.058, 0.014, 0.016, 0.030) * head_m
    orbit_z = zone(0.0302, 0.000, 0.0155, 0.0115) * front_f * head_m
    lid_z = zone(0.0302, 0.0068, 0.0138, 0.0058) * front_f * head_m
    chin_z = zone(0.0, -0.095, 0.0195, 0.0155) * front_f * head_m

    # Fair Cool-Rosy Scandinavian 3-Zone Color Theory (natural cool-pink runner flush, luminous ivory forehead/temples)
    rosy_blush = np.clip(0.82 * cheek_z + 0.56 * nose_t + 0.62 * ear_z + 0.22 * chin_z, 0.0, 1.0)
    alb += rosy_blush[:, :, None] * (S3.rgb("CF8C84") - nordic_base) * 0.58
    alb += (0.36 * temple_z * (1.0 - ear_z))[:, :, None] * (S3.rgb("CCA999") - nordic_base)
    alb += (0.26 * fh_z)[:, :, None] * (S3.rgb("DCB49E") - nordic_base)
    # Soft delicate cool-pink under-eye / orbital translucency (healthy, never tired/dark)
    alb += (0.14 * lid_z)[:, :, None] * (S3.rgb("C9998E") - nordic_base)

    # Refined Multi-Scale Organic Nordic Freckling across nose bridge & upper cheekbones (ZERO blotchy spots!)
    freckle_zone = np.clip(
        (zone(0.0, -0.015, 0.0165, 0.0145) * 0.95 + zone(0.032, -0.0165, 0.0195, 0.0120) * 0.78)
        * front_f * head_m,
        0.0,
        1.0,
    )
    fr_map = np.zeros((size, size), dtype=np.float32)
    f_rng = np.random.default_rng(34199)
    f_idx = np.flatnonzero(freckle_zone > 0.08)
    if len(f_idx) > 0:
        px_f = wx.ravel()[f_idx]
        ph_f = h_rel.ravel()[f_idx]
        # Subtle shape-breaking noise so freckles look organically jagged, never rubber-stamped circles!
        nf_mod = np.clip(0.82 + 0.36 * n_fine.ravel()[f_idx], 0.45, 1.25)
        acc_f = np.zeros(len(f_idx), dtype=np.float32)

        # Tier A: ~440 ultra-fine golden-cinnamon sun micro-freckles (0.32..0.72 mm!)
        n_micro = 440
        fx_m = f_rng.uniform(-0.049, 0.049, n_micro).astype(np.float32)
        fh_m = f_rng.uniform(-0.029, -0.002, n_micro).astype(np.float32)
        fr_m = f_rng.uniform(0.00032, 0.00072, n_micro).astype(np.float32)
        fa_m = f_rng.uniform(0.28, 0.62, n_micro).astype(np.float32)
        ar_m = f_rng.uniform(0.75, 1.35, n_micro).astype(np.float32)
        for k in range(n_micro):
            d2 = ((px_f - fx_m[k]) * ar_m[k]) ** 2 + ((ph_f - fh_m[k]) / ar_m[k]) ** 2
            acc_f += fa_m[k] * np.exp(-d2 / (fr_m[k] * fr_m[k]))

        # Tier B: ~72 delicate soft nose-bridge/malar freckles (0.62..1.02 mm, refined organic warmth!)
        n_soft = 72
        fx_s = f_rng.uniform(-0.044, 0.044, n_soft).astype(np.float32)
        fh_s = f_rng.uniform(-0.026, -0.004, n_soft).astype(np.float32)
        fr_s = f_rng.uniform(0.00062, 0.00102, n_soft).astype(np.float32)
        fa_s = f_rng.uniform(0.22, 0.48, n_soft).astype(np.float32)
        for k in range(n_soft):
            d2 = (px_f - fx_s[k]) ** 2 + (ph_f - fh_s[k]) ** 2
            acc_f += fa_s[k] * np.exp(-d2 / (fr_s[k] * fr_s[k]))

        fr_map.ravel()[f_idx] = np.clip(acc_f * nf_mod, 0.0, 0.94) * freckle_zone.ravel()[f_idx]

    freckle_col = S3.rgb("9E6B4B")  # warm light Scandinavian golden-cinnamon (organic, never blotchy!)
    alb = alb * (1.0 - 0.34 * fr_map[:, :, None]) + freckle_col[None, None, :] * (0.34 * fr_map[:, :, None])

    # Delicately Contoured Natural Peach-Rose Lips (locked precisely to sealed vermilion, ZERO below-lip bleed!)
    fit_ref = info.get("fit")
    if fit_ref is not None and hasattr(fit_ref, "skin") and len(fit_ref.skin) > 474:
        lip_h_exact = float(fit_ref.skin[474, 1] - eye_z)
    else:
        lip_h_exact = lip_h + 0.0012
    seam_y = lip_h_exact + 0.0020 * np.clip(ax / 0.0235, 0.0, 1.0) ** 1.75
    lip_dist = h_rel - seam_y
    cupid_arch = 0.0009 * np.exp(-(((ax - 0.0052) / 0.0038) ** 2)) - 0.00055 * np.exp(-((ax / 0.0030) ** 2))
    upper_w = 0.0048 * np.clip(1.0 - (ax / 0.0240) ** 2, 0.08, 1.0) + cupid_arch
    lower_w = 0.0056 * np.clip(1.0 - (ax / 0.0235) ** 2, 0.08, 1.0)
    lip_lim = np.where(lip_dist >= 0.0, upper_w, lower_w)
    lip_m = (
        np.clip((lip_lim + 0.0010 - np.abs(lip_dist)) / 0.0024, 0.0, 1.0)
        * np.clip((0.0242 - ax) / 0.0042, 0.0, 1.0)
        * front_f * head_m
    )
    lip_inner = np.exp(-((lip_dist / 0.0020) ** 2)) * lip_m
    lip_outer_col = S3.rgb("C47E76")   # fresh natural Scandinavian peach-rose
    lip_inner_col = S3.rgb("A65E57")   # subtle richer inner vermilion tone
    lip_rgb = lip_outer_col[None, None, :] * (1.0 - 0.40 * lip_inner[:, :, None]) + lip_inner_col[None, None, :] * (0.40 * lip_inner[:, :, None])
    alb = alb * (1.0 - 0.62 * lip_m[:, :, None]) + lip_rgb * (0.62 * lip_m[:, :, None])

    # Subtle anatomical contact darkening: lip line, nostrils, crisp ash-brown upper lashline frame
    lip_seam_ao = np.exp(-((lip_dist / 0.00085) ** 2)) * np.clip((0.0235 - ax) / 0.0045, 0.0, 1.0) * front_f * head_m
    nostril_ao = np.exp(-(((ax - 0.0076) / 0.0034) ** 2 + ((h_rel - (nose_tip_h - 0.0048)) / 0.0026) ** 2)) * front_f * head_m
    lash_ao = (
        np.exp(-(((h_rel - 0.0014 + 0.0020 * ((ax - 0.0302) / 0.013) ** 2) / 0.0018) ** 2))
        * np.exp(-(((ax - 0.0302) / 0.0145) ** 4))
        * front_f * head_m
    )
    alb *= (1.0 - 0.14 * lip_seam_ao - 0.34 * nostril_ao - 0.42 * lash_ao)[:, :, None]

    # Healthy warm hemoglobin Cycles AO cavity tint (never muddy gray!)
    ao_cl = np.clip(ao_4k, 0.24, 1.0)
    alb[:, :, 0] *= np.clip(0.90 + 0.10 * ao_cl, 0.85, 1.0)
    alb[:, :, 1] *= np.clip(0.86 + 0.14 * ao_cl, 0.80, 1.0)
    alb[:, :, 2] *= np.clip(0.84 + 0.16 * ao_cl, 0.78, 1.0)

    # 4. 4K Combined Tangent Normal (Cycles High-to-Low Sculpt + fine dermal pores & lip pleats!)
    hi_clean = hi_nrm_4k.copy()
    hi_clean[hi_clean[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    pores_4k = P.box_blur_2d(rng.normal(0.0, 0.16, (size, size)).astype(np.float32), 1, passes=1)
    lip_ridges = (
        0.55 * np.sin(2500.0 * wx + 0.85 * np.sin(380.0 * h_rel))
        + 0.45 * np.cos(4000.0 * wx - 0.5 * np.cos(520.0 * h_rel))
    ) * lip_m
    detail_nrm = P.height_to_normal_01(pores_4k * 0.22 + 0.048 * lip_ridges, strength=0.90)
    final_nrm_4k = P.blend_normals_udn_01(hi_clean, detail_nrm, detail_weight=0.46)

    # 5. 4K Skin ORM (R=Cycles AO, G=Anatomical Roughness + natural glossy-matte lip gradient, B=0)
    t_zone = np.clip(nose_all * 1.08 + fh_z * 0.74 + chin_z * 0.42 + cheek_z * 0.34, 0.0, 1.0)
    rough_4k = 0.55 - 0.15 * t_zone + 0.014 * n_fine
    # Natural glossy-matte lip roughness variation: softer moist center (0.28) fading to satin vermilion border (0.40)
    lip_rough = 0.40 - 0.12 * lip_inner
    rough_4k = rough_4k * (1.0 - lip_m) + lip_rough * lip_m
    rough_4k = np.clip(rough_4k, 0.26, 0.64)
    ao_orm = np.clip(0.24 + 0.76 * ao_cl, 0.24, 1.0)
    orm_4k = np.stack([ao_orm, rough_4k, np.zeros_like(ao_orm)], axis=-1)

    # 6. Supersample 4K facial bakes cleanly to Wave-2 GLB-budget dimensions (keeps merged 5-outfit GLB <= 14.5 MB
    #    and matches GlbAssetCache 2048 runtime cap while companion 2K skin_micro_normal supplies crisp pore detail!):
    #      - Albedo: 2048x2048 JPEG q92 (~0.55 MB, anti-aliased from 4K!)
    #      - Normal: 1024x1024 PNG      (~1.10 MB, anti-aliased from 4K Cycles high-to-low!)
    #      - ORM:    1024x1024 PNG      (~0.35 MB, anti-aliased from 4K AO + regional/lip roughness!)
    alb_pack = P.resize_bilinear(np.clip(alb, 0.0, 1.0), 2048, 2048)
    nrm_pack = P.resize_bilinear(final_nrm_4k, 1024, 1024)
    nv_p = nrm_pack * 2.0 - 1.0
    nv_p /= np.maximum(np.linalg.norm(nv_p, axis=2, keepdims=True), 1e-6)
    nrm_pack = np.clip(nv_p * 0.5 + 0.5, 0.0, 1.0)
    orm_pack = P.resize_bilinear(orm_4k, 1024, 1024)

    mat_body = P.make_pbr_material(
        "Mat_Skin",
        albedo_img=P.create_packed_blender_image("tessa_body_albedo", alb_pack, is_data=False, jpeg_quality=92),
        normal_img=P.create_packed_blender_image("tessa_body_normal", nrm_pack, is_data=True),
        orm_img=P.create_packed_blender_image("tessa_body_orm", orm_pack, is_data=True),
        normal_strength=0.88,
        double_sided=False,
    )
    bsdf_b = next(n for n in mat_body.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Subsurface Weight" in bsdf_b.inputs:
        bsdf_b.inputs["Subsurface Weight"].default_value = 0.18
        bsdf_b.inputs["Subsurface Scale"].default_value = 0.008
        bsdf_b.inputs["Subsurface Radius"].default_value = (1.0, 0.40, 0.24)
    body_obj.data.materials.clear()
    body_obj.data.materials.append(mat_body)

    # 7. Save 2K `skin_mask.png` & 2K `skin_micro_normal.png` in `tex_dir` (4K-supersampled!)
    curv_m = np.clip(0.36 + 0.52 * ear_z + 0.44 * nose_t + 0.46 * nose_a + 0.44 * lip_m + 0.30 * lid_z + 0.18 * cheek_z, 0.24, 0.98)
    pore_m = np.clip((0.44 + 0.38 * nose_all + 0.30 * cheek_z + 0.18 * fh_z + 0.14 * chin_z) * (1.0 - 0.90 * lip_m) * (1.0 - 0.78 * orbit_z), 0.06, 1.0)
    sebum_m = np.clip(0.20 + 0.58 * nose_all + 0.42 * fh_z + 0.36 * cheek_z + 0.26 * chin_z + 0.64 * lip_m * (0.65 + 0.35 * lip_inner), 0.14, 0.94)
    cav_m = np.clip(1.0 - 0.34 * lip_seam_ao - 0.42 * nostril_ao, 0.38, 1.0)
    skin_mask_2k = P.resize_bilinear(np.stack([curv_m, pore_m, sebum_m, cav_m], axis=-1).astype(np.float32), 2048, 2048)

    skin_mask_path = tex_dir / "skin_mask.png"
    micro_nrm_path = tex_dir / "skin_micro_normal.png"
    _save_png_td(skin_mask_path, skin_mask_2k, is_data=True)
    _save_png_td(micro_nrm_path, _build_nordic_micro_pore_normal_2k(2048, seed=4407), is_data=True)

    # 8. Upgrade 2K Eyes & sclera_normal.png
    eye_report = {}
    if eyes_obj is not None:
        eye_report = _bake_tessa_eyes_2k(eyes_obj, tex_dir)

    # 9. Write calibrated LINEAR `ultra_config.json` (preserving outfits!)
    cfg_path = tex_dir / "ultra_config.json"
    existing_cfg = None
    if cfg_path.exists():
        try:
            existing_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            existing_cfg = None
    cfg = _build_tessa_ultra_config_dict(existing_cfg)
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")

    print(
        f"[TessaSkin] Baked 4K->2K packed skin albedo + 4K->1K sculpt normal/ORM + 2K {skin_mask_path.name} + "
        f"2K {micro_nrm_path.name} + {cfg_path.name}"
    )
    return {
        "skin_albedo_baked": (size, size),
        "skin_albedo_packed": (2048, 2048),
        "skin_normal_baked": (size, size),
        "skin_normal_packed": (1024, 1024),
        "skin_orm_packed": (1024, 1024),
        "skin_mask": (2048, 2048),
        "skin_micro_normal": (2048, 2048),
        **eye_report,
        "ultra_config_path": str(cfg_path),
        "ultra_config": cfg,
    }


# ---------------------------------------------------------------------------
# 5. Swept Off-Center Nordic Golden-Blonde High Ponytail Groom + Brows + Lashes + Eyes
# ---------------------------------------------------------------------------
def tessa_hairline_elev(t: float) -> float:
    """
    Soft, naturally rounded Scandinavian feminine forehead hairline wrapping smoothly down
    into the temples, snug around the ear crease (ZERO shaved temple/behind-ear undercut!),
    and clean natural high-ponytail nape contour!
    """
    a = abs(t)
    knots_a = [0.00, 0.22, 0.45, 0.66, 0.88, 1.08, 1.28, 1.46, 1.68, 1.92, 2.20, 2.58, math.pi]
    # Natural feminine hairline hugging forehead, soft temple dip in front of ears, clean ear-crease hug & full nape!
    knots_e = [0.392, 0.402, 0.405, 0.348, 0.195, -0.010, -0.145, -0.020, -0.035, -0.260, -0.520, -0.640, -0.675]
    base = float(np.interp(a, knots_a, knots_e))
    # Subtle soft off-center part indentation (~3 mm gentle organic contour)
    part_curve = 0.012 * math.exp(-(((t + 0.26) / 0.16) ** 2))
    organic = (0.010 * math.sin(5.0 * t + 0.4) + 0.006 * math.cos(11.0 * t - 0.5)) * math.exp(-((a / 1.25) ** 4))
    return base + part_curve + organic


class TessaCranialGroomSurface:
    """BVH-conformed female cranial surface with soft off-center swept crown loft + proud high ponytail tie."""

    def __init__(self, rig: HeadCranialRig):
        self.rig = rig
        self.n_t = 90
        self.levels = np.array(
            [0.0, 0.03, 0.07, 0.12, 0.19, 0.28, 0.39, 0.51, 0.63, 0.75, 0.86, 0.94, 1.0],
            dtype=np.float64,
        )
        self.angles = np.linspace(-math.pi, math.pi, self.n_t, endpoint=False)

        n_f = len(self.levels)
        self.skin_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)
        self.nrm_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)
        self.loft_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)

        for j, f in enumerate(self.levels):
            for i, t in enumerate(self.angles):
                low = tessa_hairline_elev(float(t))
                e = low + (math.pi * 0.5 - low) * float(f)
                d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
                p_skin, n_skin = rig.ray_cranium(d)
                self.skin_grid[j, i] = p_skin
                self.nrm_grid[j, i] = n_skin

                root_ramp = _smoothstep(0.0, 0.16, float(f))
                crown = math.sin(float(f) * math.pi * 0.5) ** 1.02
                a = abs(t)
                # Soft feminine swept-back crown & parietal fullness (gently framing upper face, zero buzz-box!)
                front_sweep_r = math.exp(-(((t - 0.34) / 0.62) ** 2) - (((float(f) - 0.28) / 0.34) ** 2))
                front_sweep_l = math.exp(-(((t + 0.72) / 0.52) ** 2) - (((float(f) - 0.26) / 0.32) ** 2))
                part_soft_dip = math.exp(-(((t + 0.26) / 0.14) ** 2) - (((float(f) - 0.18) / 0.28) ** 2))
                side_sleek = 1.0 - 0.22 * math.exp(-(((a - 1.56) / 0.42) ** 2)) * (1.0 - 0.72 * float(f))
                tie_gather = math.exp(-(((a - math.pi) / 0.62) ** 2) - (((float(f) - 0.58) / 0.25) ** 2))

                loft_d = max(
                    0.0014,
                    root_ramp * (
                        (0.0026 + 0.0064 * crown) * side_sleek
                        + 0.0038 * front_sweep_r
                        + 0.0030 * front_sweep_l
                        - 0.0012 * part_soft_dip
                        + 0.0062 * tie_gather
                    ),
                )
                self.loft_grid[j, i] = p_skin + d * loft_d

        for grid in (self.skin_grid, self.loft_grid):
            for _ in range(2):
                grid[:-1] = 0.58 * grid[:-1] + 0.21 * (np.roll(grid[:-1], 1, axis=1) + np.roll(grid[:-1], -1, axis=1))

        # Elevated athletic Nordic High Ponytail anchor on upper occiput (e_tie = 0.56 rad -> graceful high crest!)
        e_tie = 0.56
        d_tie = np.array([0.0, -math.cos(e_tie), math.sin(e_tie)], dtype=np.float64)
        p_occ, n_occ = rig.ray_cranium(d_tie)
        self.tie_dir = _unit(0.60 * d_tie + 0.40 * n_occ)
        self.tie_pos = p_occ + self.tie_dir * 0.0145
        print(f"[TessaHair] High ponytail tie P_tie=({self.tie_pos[0]:.4f}, {self.tie_pos[1]:.4f}, {self.tie_pos[2]:.4f})")

    def _sample(self, grid, t: float, f: float) -> np.ndarray:
        f_c = float(np.clip(f, 0.0, 1.0))
        t_w = ((t + math.pi) % TAU) - math.pi
        col = (t_w + math.pi) * self.n_t / TAU
        i0 = int(math.floor(col)) % self.n_t
        i1 = (i0 + 1) % self.n_t
        u = col - math.floor(col)
        j0 = int(np.clip(np.searchsorted(self.levels, f_c, side="right") - 1, 0, len(self.levels) - 2))
        j1 = j0 + 1
        v = (f_c - self.levels[j0]) / max(self.levels[j1] - self.levels[j0], 1e-8)
        return (1.0 - v) * ((1.0 - u) * grid[j0, i0] + u * grid[j0, i1]) + v * ((1.0 - u) * grid[j1, i0] + u * grid[j1, i1])

    def sample_blend(self, t: float, f: float, layer_blend: float) -> np.ndarray:
        p0 = self._sample(self.skin_grid, t, f)
        p1 = self._sample(self.loft_grid, t, f)
        return p0 + (p1 - p0) * layer_blend

    def sample_normal(self, t: float, f: float) -> np.ndarray:
        return _unit(self._sample(self.nrm_grid, t, f))


def _load_tessa_preview_atlas_blonde(atlas_dir: Path, size: int = 1024):
    """
    Create compact 1024x1024 dimensional honey-ash-blonde RGBA + Normal preview maps from
    Tessa's dedicated Cycles atlas so Blender Cycles renders match Godot's LINEAR Marschner look!
    """
    def load_chan(fname):
        im = bpy.data.images.load(str(atlas_dir / fname), check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        im.scale(size, size)
        arr = P.read_blender_image_top_down(im).copy()
        bpy.data.images.remove(im)
        return arr

    alpha = load_chan("hair_atlas_alpha.png")[:, :, 0]
    sid = load_chan("hair_atlas_id.png")[:, :, 0]
    rt = load_chan("hair_atlas_root_tip.png")[:, :, 0]
    ao = load_chan("hair_atlas_ao.png")[:, :, 0]
    nrm = load_chan("hair_atlas_normal.png")[:, :, :3]

    # Dimensional Nordic Honey-Ash-Blonde (ash-taupe roots -> warm wheat mid -> sunlit champagne tips!)
    root_ash = S3.rgb("69543B")
    dark_bl = S3.rgb("8C724D")
    mid_bl = S3.rgb("CEB17A")
    light_bl = S3.rgb("EEDBAE")
    ao_safe = np.where(alpha > 0.04, np.clip(ao, 0.42, 1.0), 0.84)
    rt_safe = np.where(alpha > 0.04, rt, 0.72)

    mel_raw = (sid * 7.371 + 0.19) % 1.0
    mel = np.clip(0.08 + 0.92 * (mel_raw ** 1.12), 0.0, 1.0)
    rgb_h = dark_bl[None, None, :] * (1.0 - mel[:, :, None]) + mid_bl[None, None, :] * mel[:, :, None]
    root_w = (1.0 - _smoothstep_np(0.02, 0.42, rt_safe)) * 0.56
    tip_w = _smoothstep_np(0.45, 0.94, rt_safe) * 0.36
    rgb_h = rgb_h * (1.0 - root_w[:, :, None]) + root_ash[None, None, :] * root_w[:, :, None]
    rgb_h = rgb_h * (1.0 - tip_w[:, :, None]) + light_bl[None, None, :] * tip_w[:, :, None]
    rgb_h *= (0.68 + 0.34 * ao_safe)[:, :, None]
    bg_bl = S3.rgb("B89B69")
    rgb_h = np.where((alpha > 0.03)[:, :, None], rgb_h, bg_bl[None, None, :])

    u_x = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]
    v_y = np.linspace(1.0, 0.0, size, dtype=np.float32)[:, None]

    # Col 5: Cool Ash-Taupe Nordic Brows (upper) + Soft Dark-Ash-Brown Lashes (lower)
    is_brow = (u_x >= 0.898) & (v_y >= 0.50)
    is_lash = (u_x >= 0.898) & (v_y < 0.50)
    brow_col = np.where(
        (alpha > 0.03)[:, :, None],
        S3.rgb("655849") * (0.82 + 0.30 * mel)[:, :, None],
        S3.rgb("685B4C")[None, None, :],
    )
    lash_col = np.where(
        (alpha > 0.03)[:, :, None],
        S3.rgb("28211B") * (0.86 + 0.18 * mel)[:, :, None],
        S3.rgb("2A221C")[None, None, :],
    )
    rgb_h = np.where(is_brow[:, :, None], brow_col, rgb_h)
    rgb_h = np.where(is_lash[:, :, None], lash_col, rgb_h)

    rgba_preview = np.concatenate([np.clip(rgb_h, 0.0, 1.0), np.clip(alpha[:, :, None], 0.0, 1.0)], axis=-1)
    img_alb = P.create_packed_blender_image("tessa_hair_atlas_rgba", rgba_preview, is_data=False)
    img_nrm = P.create_packed_blender_image("tessa_hair_atlas_nrm", np.clip(nrm, 0.0, 1.0), is_data=True, jpeg_quality=92)
    return img_alb, img_nrm


def _make_tessa_hair_mat(name: str, img_alb, img_nrm, blended: bool = False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Metallic"].default_value = 0.0

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = img_alb
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = img_nrm
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.70

    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_a.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.surface_render_method = "BLENDED" if blended else "DITHERED"
    if not blended and hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
        mat.alpha_threshold = 0.24
    return mat


def _build_swept_to_tie_path(
    surf: TessaCranialGroomSurface,
    t0: float,
    f0: float,
    end_frac: float,
    layer_blend: float,
    lift_mid: float,
    part_sweep_bias: float = 0.24,
    sway_t: float = 0.0,
    n_pts: int = 8,
) -> np.ndarray:
    """
    Build a smooth cranial path starting at (t0, f0) with a natural feminine off-center
    diagonal sweep away from `t_part = -0.26` over the frontal/parietal curve before
    converging cleanly into the high ponytail tie `P_tie`.
    Eliminates both flat forehead buzz-lines and uniform horizontal specular highlight bars!
    """
    rig = surf.rig
    origin = rig.origin
    p_start = surf.sample_blend(t0, f0, layer_blend)
    p_tie = surf.tie_pos

    d0 = _unit(p_start - origin)
    d1 = _unit(p_tie - origin)

    dot_d = float(np.clip(np.dot(d0, d1), -0.999, 0.999))
    omega = math.acos(dot_d)
    side_axis = np.cross(d0, d1)
    if np.linalg.norm(side_axis) < 1e-6:
        side_axis = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    else:
        side_axis = _unit(side_axis)

    # Diagonal feminine arch away from off-center part `t_part = -0.26` on frontal half!
    t_part = -0.26
    front_weight = math.exp(-((abs(t0) / 1.45) ** 2)) * (1.0 - 0.65 * f0)
    part_side = 1.0 if (t0 >= t_part) else -1.0
    # Smoothly sweep laterally outward over forehead/temple before curving smoothly back to P_tie
    lat_dir = np.array([part_side, 0.0, 0.0], dtype=np.float64)
    lat_sweep = part_sweep_bias * front_weight

    s_vals = np.linspace(0.0, end_frac, n_pts, dtype=np.float64)
    path = np.empty((n_pts, 3), dtype=np.float64)
    for k, s in enumerate(s_vals):
        if omega > 1e-4:
            dk = (math.sin((1.0 - s) * omega) * d0 + math.sin(s * omega) * d1) / math.sin(omega)
        else:
            dk = d0

        s_rel = s / max(end_frac, 1e-4)
        # Asymmetric peak at s_rel ~ 0.30 gives authentic feminine diagonal temple-sweep!
        diag_env = math.sin(math.pi * (s_rel ** 0.72)) * ((1.0 - s_rel) ** 0.45)
        dk = dk + lat_dir * (lat_sweep * diag_env)
        if abs(sway_t) > 1e-5:
            dk = dk + side_axis * (sway_t * math.sin(math.pi * s_rel))
        dk = _unit(dk)

        p_sk, n_sk = rig.ray_cranium(dk)
        # Sleek tight root seat (tucked close at s_rel=0 -> ZERO lifted front-crown gap!)
        root_tuck = -0.0004 * ((1.0 - s_rel) ** 2.2)
        base_loft = 0.0015 + 0.0066 * layer_blend * math.sin(math.pi * min(1.0, s_rel * 0.90 + 0.08))
        tie_pull = _smoothstep(0.64, 1.0, s)
        p_cran = p_sk + n_sk * (root_tuck + base_loft + lift_mid * math.sin(math.pi * s_rel))
        path[k] = p_cran * (1.0 - tie_pull) + p_tie * tie_pull

    if n_pts >= 5:
        path[1:-1] = 0.25 * (path[:-2] + 2.0 * path[1:-1] + path[2:])
    return path


def _build_ponytail_strand_path(
    p_tie: np.ndarray,
    angle_rad: float,
    r_root: float,
    r_mid: float,
    r_tip: float,
    length: float,
    arch_back: float,
    arch_up: float,
    wave_amp: float,
    wave_freq: float,
    wave_phase: float,
    n_pts: int = 9,
) -> np.ndarray:
    """
    Lush cascading Scandinavian high ponytail centerline (Blender Z-up, -Y back, +Z up):
    anchored 7 mm INSIDE `p_tie` -> proud upward athletic waterfall arch -> silky S-wave cascade!
    """
    s = np.linspace(0.0, 1.0, n_pts, dtype=np.float64)
    path = np.empty((n_pts, 3), dtype=np.float64)

    for k, u in enumerate(s):
        y_back = -0.007 + arch_back * (1.0 - (1.0 - u) ** 1.62) + 0.016 * u
        z_arch = arch_up * math.sin(math.pi * (u ** 0.64)) * ((1.0 - u) ** 0.48)
        z_drop = z_arch - length * (u ** 1.66)
        center = p_tie + np.array([0.0, -y_back, z_drop], dtype=np.float64)

        bell = math.sin(math.pi * (u ** 0.74))
        r_cur = r_root * ((1.0 - u) ** 2.3) + r_mid * bell + r_tip * (u ** 1.75)
        rx = r_cur * math.cos(angle_rad) * 1.18
        ry = r_cur * math.sin(angle_rad) * 0.88

        wave_x = wave_amp * math.sin(u * wave_freq * math.pi + wave_phase) * (u ** 1.12)
        wave_y = 0.55 * wave_amp * math.cos(u * wave_freq * math.pi + wave_phase) * (u ** 1.18)

        path[k] = center + np.array(
            [rx + wave_x, -ry * 0.84 + wave_y, ry * 0.36 * (1.0 - u)],
            dtype=np.float64,
        )
    return path


class _TessaHairAcc(HairMeshAccumulator):
    """Blender 5.3 safe accumulator supporting both `eyes_closed` and `smile_warm` shape keys."""

    def __init__(self):
        super().__init__()
        self.smile_deltas = []

    def add_card(self, *args, **kwargs):
        n_before = len(self.verts)
        super().add_card(*args, **kwargs)
        n_added = len(self.verts) - n_before
        self.smile_deltas.extend([np.zeros(3, dtype=np.float64)] * n_added)

    def build_object(
        self,
        name: str,
        arm_obj,
        mat,
        with_blink: bool = False,
        with_smile: bool = False,
    ):
        verts = np.array(self.verts, dtype=np.float64)
        uvs = np.array(self.uvs, dtype=np.float64)
        cols = np.array(self.colors, dtype=np.float32)

        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in verts], [], self.faces)

        uv_layer = mesh.uv_layers.new(name="UVMap")
        col_attr = mesh.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
        mesh.color_attributes.active_color = col_attr
        mesh.color_attributes.render_color_index = 0

        for poly in mesh.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                vi = mesh.loops[li].vertex_index
                uv_layer.data[li].uv = (float(uvs[vi, 0]), float(uvs[vi, 1]))
                col_attr.data[li].color = (
                    float(cols[vi, 0]),
                    float(cols[vi, 1]),
                    float(cols[vi, 2]),
                    float(cols[vi, 3]),
                )

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()

        mesh.update()
        mesh.calc_tangents(uvmap="UVMap")
        mesh.free_tangents()

        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)

        if with_blink or with_smile:
            kb0 = obj.shape_key_add(name="Basis", from_mix=False)
            kb0.value = 0.0
            if with_blink:
                bd = np.array(self.blink_deltas, dtype=np.float64)
                sk_b = obj.shape_key_add(name="eyes_closed", from_mix=False)
                sk_b.value = 0.0
                for i in range(len(mesh.vertices)):
                    sk_b.data[i].co = Vector(verts[i] + bd[i])
            if with_smile:
                sd = np.array(self.smile_deltas, dtype=np.float64)
                sk_s = obj.shape_key_add(name="smile_warm", from_mix=False)
                sk_s.value = 0.0
                for i in range(len(mesh.vertices)):
                    sk_s.data[i].co = Vector(verts[i] + sd[i])
            obj.active_shape_key_index = 0

        if arm_obj is not None:
            vg = obj.vertex_groups.new(name="head")
            vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
            obj.parent = arm_obj
            mod = obj.modifiers.new(name="Armature", type="ARMATURE")
            mod.object = arm_obj

        mesh.calc_loop_triangles()
        print(
            f"[TessaGroom] {name:16s}: {len(mesh.loop_triangles):5d} tris, "
            f"{self.card_count:3d} cards/strips, blink={with_blink}, smile={with_smile}"
        )
        return obj


def _extract_body_shape_delta(body_obj, key_name: str) -> np.ndarray | None:
    mesh = body_obj.data
    if not (mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks and key_name in mesh.shape_keys.key_blocks):
        return None
    n = len(mesh.vertices)
    mw_rot = body_obj.matrix_world.to_3x3()
    b0 = mesh.shape_keys.key_blocks["Basis"].data
    b1 = mesh.shape_keys.key_blocks[key_name].data
    return np.array([tuple(mw_rot @ (b1[i].co - b0[i].co)) for i in range(n)], dtype=np.float64)


def _sample_idw_delta(verts: np.ndarray, deltas: np.ndarray | None, pt: np.ndarray, k: int = 8) -> np.ndarray:
    if deltas is None:
        return np.zeros(3, dtype=np.float64)
    d2 = np.sum((verts - pt[None, :]) ** 2, axis=1)
    idx = np.argpartition(d2, k)[:k]
    w = 1.0 / np.maximum(np.sqrt(d2[idx]), 2e-4)
    w /= w.sum()
    return (w[:, None] * deltas[idx]).sum(axis=0)


def _build_eyes_and_wetness_objects(armature, body_obj, head_info: dict):
    """
    Build high-poly `Eyes` + smooth `EyeWetness` (tear meniscus & medial pink caruncle)
    skinned cleanly to `head` bone with `eyes_closed` & `smile_warm` shape keys!
    """
    _remove_object_if_exists("Eyes")
    _remove_object_if_exists("EyeWetness")

    fit = head_info.get("fit")
    if fit is not None and hasattr(fit, "proxy"):
        ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
        eye_centers_g = np.array(fit.eyes, dtype=np.float64)
    else:
        # Standalone fallback: fit MPFB2 high-poly eye OBJ directly onto body_obj orbital sockets!
        info = _infer_head_info(body_obj, head_info)
        with zipfile.ZipFile(P.ASSETS_ZIP) as zf:
            raw_v, euv, efaces = P.parse_obj(zf.read("eyes/high-poly/high-poly.obj").decode("utf8", "ignore"))
        raw_v = np.asarray(raw_v, dtype=np.float64)
        # Convert MH decimetres to Godot metres and center on eye sockets
        c_raw = raw_v.mean(axis=0)
        scale_m = 0.100
        ev = (raw_v - c_raw) * np.array([-scale_m, scale_m, -scale_m])
        eye_y = float(info["eye_z"])
        eye_fwd = float(info["eye_fwd"])
        ev[:, 1] += eye_y
        ev[:, 2] -= eye_fwd
        el = ev[ev[:, 0] < 0.0].mean(axis=0)
        er = ev[ev[:, 0] > 0.0].mean(axis=0)
        eye_centers_g = np.array([el, er], dtype=np.float64)

    # Strip auxiliary corner-marker quad from high-poly eye proxy
    efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
    eyes_obj, _ = P.create_blender_mesh_obj(
        "Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), armature
    )
    S3.triangulate(eyes_obj)
    eyes_obj.data.calc_loop_triangles()
    print(f"[TessaGroom] {'Eyes':16s}: {len(eyes_obj.data.loop_triangles):5d} tris")

    # Smooth `EyeWetness` meniscus + moist pink medial caruncle (in Godot space -> create_blender_mesh_obj converts!)
    # Sample smile_warm lid-slit delta on lower eyelid in Blender space for 1:1 tracking
    rig_v = np.array([tuple(body_obj.matrix_world @ v.co) for v in body_obj.data.vertices], dtype=np.float64)
    smile_bl = _extract_body_shape_delta(body_obj, "smile_warm")

    verts_g, uvs, faces, blink_g, smile_g = [], [], [], [], []
    eye_r = 0.0119
    for sign in (-1.0, 1.0):
        ec = eye_centers_g[0] if sign < 0 else eye_centers_g[1]
        n_u = 18
        az_vals = np.linspace(-0.44, 0.50, n_u) * sign
        el_vals = np.linspace(-0.34, -0.19, 4)
        v_start = len(verts_g)
        for j, el in enumerate(el_vals):
            for i, az in enumerate(az_vals):
                t_u = i / float(n_u - 1)
                t_v = j / float(len(el_vals) - 1)
                e_cur = el - 0.052 * math.sin(math.pi * t_u)
                r_cur = eye_r + 0.00014 + 0.00032 * math.sin(math.pi * t_v)
                p_g = ec + np.array([
                    r_cur * math.cos(e_cur) * math.sin(az),
                    r_cur * math.sin(e_cur),
                    -r_cur * math.cos(e_cur) * math.cos(az),
                ])
                verts_g.append(p_g)
                uvs.append((0.05 + 0.38 * t_u, t_v))
                blink_g.append(np.array([0.0, 0.0, 0.0018]))
                # Convert p_g (Godot: X, Y_up, -Z_fwd) -> Blender (X, -Z_fwd, Y_up) to sample smile delta
                p_bl = np.array([p_g[0], -p_g[2], p_g[1]], dtype=np.float64)
                sd_bl = _sample_idw_delta(rig_v, smile_bl, p_bl) * 0.65
                smile_g.append(np.array([sd_bl[0], sd_bl[2], -sd_bl[1]], dtype=np.float64))

        for j in range(len(el_vals) - 1):
            for i in range(n_u - 1):
                a = v_start + j * n_u + i
                poly = [(a, a), (a + 1, a + 1), (a + n_u + 1, a + n_u + 1), (a + n_u, a + n_u)]
                faces.append(poly if sign > 0 else poly[::-1])

        # Moist pink medial inner caruncle
        car_c = ec + np.array([-sign * 0.0106, -0.0015, -0.0091])
        n_ring, n_lat = 10, 5
        c_start = len(verts_g)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.82
            for i in range(n_ring):
                th = i * TAU / n_ring
                p_g = car_c + np.array([
                    0.0020 * math.cos(phi) * math.cos(th),
                    0.0015 * math.sin(phi),
                    0.0015 * math.cos(phi) * math.sin(th),
                ])
                verts_g.append(p_g)
                uvs.append((0.60 + 0.32 * (i / float(n_ring)), j / float(n_lat - 1)))
                blink_g.append(np.array([0.0, 0.0, 0.0014]))
                smile_g.append(np.zeros(3, dtype=np.float64))
        for j in range(n_lat - 1):
            for i in range(n_ring):
                ni = (i + 1) % n_ring
                a, b = c_start + j * n_ring + i, c_start + j * n_ring + ni
                c, d = c_start + (j + 1) * n_ring + ni, c_start + (j + 1) * n_ring + i
                faces.append([(a, a), (b, b), (c, c), (d, d)])

    wet_obj, _ = P.create_blender_mesh_obj(
        "EyeWetness",
        np.array(verts_g, dtype=np.float64),
        np.array(uvs, dtype=np.float64),
        faces,
        [[("head", 1.0)]] * len(verts_g),
        armature,
        [np.array(blink_g, dtype=np.float64), np.array(smile_g, dtype=np.float64)],
        ["eyes_closed", "smile_warm"],
    )
    if wet_obj.data.shape_keys:
        for kb in wet_obj.data.shape_keys.key_blocks:
            kb.value = 0.0
        wet_obj.active_shape_key_index = 0
    S3.triangulate(wet_obj)
    mat_wet = P.make_pbr_material(
        "Mat_EyeWetness", base_color=(0.72, 0.40, 0.40, 0.22), roughness=0.022, metallic=0.0, double_sided=True
    )
    mat_wet.surface_render_method = "BLENDED"
    wet_obj.data.materials.append(mat_wet)
    wet_obj.data.calc_loop_triangles()
    print(f"[TessaGroom] {'EyeWetness':16s}: {len(wet_obj.data.loop_triangles):5d} tris, blink=True, smile=True")
    return eyes_obj, wet_obj


def build_head_groom_and_eyes(armature, body_obj, head_info: dict, tex_dir: Path) -> list:
    """
    Exported API #3:
    Builds/replaces ALL 8 head/hair/eyes meshes for Dr. Tessa Lindholm, skinned cleanly to
    `rig.game_engine` (`head` bone) with `eyes_closed` & `smile_warm` shape keys:
      1. `ScalpUnderCap`
      2. `HairCore`   (Swept off-center Nordic crown + lush 3-tier golden-blonde high ponytail)
      3. `HairFringe` (Soft feathered baby-hair hairline + temple tendrils + nape fade + flyaways)
      4. `Hairband`   (Ribbed dark-slate elastic scrunchie at P_tie)
      5. `Eyebrows`   (Delicate 2-stratum BVH-conformed feathered Nordic feminine ash-taupe arch)
      6. `Eyelashes`  (Curved double-layer upper + subtle lower feminine lashes, blink+smile synced)
      7. `Eyes`       (High-poly orbital-fitted eyes ready for 2K Nordic iris texture)
      8. `EyeWetness` (Smooth lower tear meniscus + pink medial caruncle, blink+smile synced)

    Strictly enforces total head/hair/eyes bundle `<= 22,000` triangles.
    Returns `[scalp_obj, core_obj, fringe_obj, hb_obj, brows_obj, lashes_obj, eyes_obj, wet_obj]`.
    """
    tex_dir = Path(tex_dir)
    for old_nm in ("ScalpUnderCap", "HairCore", "HairFringe", "Hairband", "Eyebrows", "Eyelashes", "Eyes", "EyeWetness"):
        _remove_object_if_exists(old_nm)

    # 1. Ensure Tessa's dedicated 2048x1024 Cycles 3D hair + feminine brow/lash atlas exists
    ensure_tessa_hair_atlas(tex_dir, force_rebake=bool(head_info.get("force_rebake_atlas", False)))

    # 2. Build Eyes + EyeWetness first so HeadCranialRig reads exact world-space eye centers!
    eyes_obj, wet_obj = _build_eyes_and_wetness_objects(armature, body_obj, head_info)

    # 3. Calibrate Dual-BVH Cranial Analyzer + Swept Nordic Groom Surface
    rig = HeadCranialRig(body_obj, armature)
    surf = TessaCranialGroomSurface(rig)
    smile_deltas_body = _extract_body_shape_delta(body_obj, "smile_warm")
    img_alb, img_nrm = _load_tessa_preview_atlas_blonde(tex_dir, size=1024)

    # --- A. ScalpUnderCap (warm honey-ash shadow cap, STRICTLY inset behind HairCore so NEVER visible on bare skin!) ---
    acc_sc = _TessaHairAcc()
    n_t = 56
    f_lvls = np.array([0.12, 0.19, 0.27, 0.36, 0.47, 0.59, 0.72, 0.84, 0.94], dtype=np.float64)
    angs = np.linspace(-math.pi, math.pi, n_t, endpoint=False)
    for f in f_lvls:
        for i, t in enumerate(angs):
            low = tessa_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            pos = p_sk + n_sk * (0.00065 + 0.00050 * _smoothstep(0.14, 0.38, float(f)))
            # Strictly inset well behind the hairline across forehead, temples & behind-ears -> ZERO beige band!
            front_inset = 0.08 * math.exp(-((abs(t) / 1.45) ** 2))
            alpha = _smoothstep(0.15 + front_inset, 0.38 + front_inset, float(f))
            acc_sc.verts.append(pos)
            acc_sc.uvs.append((i / float(n_t), float(f)))
            acc_sc.colors.append((0.28 * float(f), 0.72 + 0.20 * float(f), 0.50, alpha))
            acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
            acc_sc.smile_deltas.append(np.zeros(3, dtype=np.float64))

    p_apex, n_apex = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    apex_i = len(acc_sc.verts)
    acc_sc.verts.append(p_apex + n_apex * 0.0012)
    acc_sc.uvs.append((0.5, 1.0))
    acc_sc.colors.append((0.30, 0.92, 0.50, 1.0))
    acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    acc_sc.smile_deltas.append(np.zeros(3, dtype=np.float64))

    for j in range(len(f_lvls) - 1):
        for i in range(n_t):
            ni = (i + 1) % n_t
            v00, v01 = j * n_t + i, j * n_t + ni
            v10, v11 = (j + 1) * n_t + i, (j + 1) * n_t + ni
            acc_sc.faces.append((v00, v10, v11, v01))
    top_row = (len(f_lvls) - 1) * n_t
    for i in range(n_t):
        acc_sc.faces.append((top_row + i, apex_i, top_row + (i + 1) % n_t))
    acc_sc.card_count = 1
    mat_sc = P.make_pbr_material("Mat_ScalpUnderCap", base_color=(0.46, 0.37, 0.23, 0.88), roughness=0.94, alpha_mode="BLEND")
    mat_sc.surface_render_method = "BLENDED"
    scalp_obj = acc_sc.build_object("ScalpUnderCap", armature, mat_sc, with_blink=False, with_smile=False)

    # --- B. HairCore (Swept Off-Center Crown + Full Temple/Ear-Crease Wrap + Lush 3-Tier High Ponytail!) ---
    acc_core = _TessaHairAcc()
    rng = np.random.default_rng(347791)
    rand = rng.uniform
    origin = rig.origin

    def add_blonde_card(
        acc,
        path,
        ref_origin,
        width,
        col_key,
        ao_lo,
        ao_hi,
        sun_lo,
        sun_hi,
        cup=0.18,
        alpha_arr=None,
        width_prof=None,
    ):
        m = len(path)
        card_sun_jit = float(rng.normal(0.0, 0.055))
        sun_grad = np.clip(np.linspace(sun_lo, sun_hi, m, dtype=np.float64) + card_sun_jit, 0.0, 0.68)
        ao = np.linspace(ao_lo, ao_hi, m, dtype=np.float64)
        warm = np.full(m, float(np.clip(0.54 + rng.normal(0.0, 0.16), 0.18, 0.90)), dtype=np.float64)
        alp = np.ones(m, dtype=np.float64) if alpha_arr is None else np.asarray(alpha_arr, dtype=np.float64)
        acc.add_card(
            path, ref_origin, width, COL_UV[col_key],
            sun_grad, ao, warm, alp,
            cup_depth=cup, roll=float(rand(-0.14, 0.14)),
            width_profile=width_prof, flip_u=bool(rng.random() < 0.5),
        )

    # 2A. Dense Swept Foundation Ring anchored RIGHT AT THE HAIRLINE (`layer_blend=0.46` -> cleanly underneath 2B & 2C!)
    for t in np.linspace(-math.pi, math.pi, 54, endpoint=False):
        tj = float(t) + rand(-0.022, 0.022)
        f0 = rand(0.005, 0.045)
        path = _build_swept_to_tie_path(
            surf, tj, f0, 0.99, layer_blend=0.46, lift_mid=rand(0.0005, 0.0012),
            part_sweep_bias=0.09, sway_t=rand(-0.018, 0.018), n_pts=8,
        )
        alp_r = np.array([0.84, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
        add_blonde_card(
            acc_core, path, origin, width=rand(0.029, 0.036), col_key="core",
            ao_lo=0.62, ao_hi=0.88, sun_lo=0.06, sun_hi=0.34, cup=0.10, alpha_arr=alp_r,
        )

    # 2B. Mid-Crown & Temple-Ear Continuous Seal (`layer_blend=0.68` -> cleanly layered between 2A & 2C!)
    for t in np.linspace(-math.pi, math.pi, 36, endpoint=False):
        tj = float(t) + rand(-0.028, 0.028)
        f0 = rand(0.14, 0.50)
        path = _build_swept_to_tie_path(
            surf, tj, f0, 0.99, layer_blend=0.68, lift_mid=rand(0.0008, 0.0016),
            part_sweep_bias=0.09, sway_t=rand(-0.022, 0.022), n_pts=8,
        )
        add_blonde_card(
            acc_core, path, origin, width=rand(0.028, 0.035), col_key="core",
            ao_lo=0.70, ao_hi=0.94, sun_lo=0.14, sun_hi=0.40, cup=0.11,
        )

    # 2C. Outer Sculpted Off-Center Swept Golden Crown & Temple Ribbons (64 combed Col 1 ribbons -> brushed-back strand flow!)
    for t in np.linspace(-2.45, 2.45, 64):
        tj = float(t) + rand(-0.018, 0.018)
        f0 = rand(0.000, 0.14)
        side_tame = 0.55 if abs(tj) > 0.80 else 1.0
        path = _build_swept_to_tie_path(
            surf, tj, f0, 1.00, layer_blend=0.96, lift_mid=rand(0.0010, 0.0020) * side_tame,
            part_sweep_bias=0.10, sway_t=rand(-0.020, 0.020), n_pts=8,
        )
        alp_c = np.array([0.86, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
        add_blonde_card(
            acc_core, path, origin, width=rand(0.021, 0.027), col_key="crown",
            ao_lo=0.74, ao_hi=1.00, sun_lo=0.14, sun_hi=0.46, cup=0.09, alpha_arr=alp_c,
        )

    # 2D. Upward-Brushed Rear Nape & Behind-Ear Converging Locks (28 sleek Col 2 locks -> zero behind-ear gap!)
    for b_a in np.linspace(-1.45, 1.45, 28):
        tj = math.pi + float(b_a) + rand(-0.020, 0.020)
        f0 = rand(0.000, 0.10)
        path = _build_swept_to_tie_path(
            surf, tj, f0, 1.00, layer_blend=0.90, lift_mid=rand(0.0009, 0.0018),
            part_sweep_bias=0.03, sway_t=rand(-0.018, 0.018), n_pts=8,
        )
        add_blonde_card(
            acc_core, path, origin, width=rand(0.021, 0.028), col_key="temple",
            ao_lo=0.72, ao_hi=0.96, sun_lo=0.12, sun_hi=0.38, cup=0.11,
        )

    # Hug cranial HairCore outer card edges cleanly onto the skull dome BEFORE appending ponytail cards!
    # Eliminates any 1-2 mm lifted card sliver at grazing forehead/temple profile silhouettes!
    n_cranial_verts = len(acc_core.verts)
    for vi in range(n_cranial_verts):
        v = np.asarray(acc_core.verts[vi], dtype=np.float64)
        # Only clamp cranial dome verts cleanly forward of ponytail tie convergence
        if v[1] > surf.tie_pos[1] + 0.025:
            p_sk, n_sk = rig.project_full(v)
            clr = float(np.dot(v - p_sk, n_sk))
            if clr > 0.0085:
                acc_core.verts[vi] = p_sk + n_sk * (0.0085 + 0.25 * (clr - 0.0085))
            elif clr < 0.0006:
                acc_core.verts[vi] = p_sk + n_sk * 0.0006

    # 2E. LUSH 3-TIER SCANDINAVIAN HIGH GOLDEN-BLONDE PONYTAIL (~114 cards, buttery 11-seg waterfall arch!)
    pt_origin = surf.tie_pos + np.array([0.0, 0.040, -0.105], dtype=np.float64)

    # Tier 1: Inner Core Cylinder (34 dense wide cards -> rich warm honey inner depth!)
    for k in range(34):
        ang = (k / 34.0) * TAU + rand(-0.06, 0.06)
        path = _build_ponytail_strand_path(
            surf.tie_pos, ang,
            r_root=0.0062, r_mid=rand(0.019, 0.028), r_tip=rand(0.006, 0.013),
            length=rand(0.235, 0.285), arch_back=rand(0.072, 0.088), arch_up=rand(0.036, 0.048),
            wave_amp=rand(0.005, 0.010), wave_freq=rand(1.1, 1.6), wave_phase=rand(0, TAU), n_pts=11,
        )
        w_prof = np.array([0.58, 0.80, 0.98, 1.12, 1.16, 1.12, 1.02, 0.88, 0.70, 0.48, 0.26])
        add_blonde_card(
            acc_core, path, pt_origin, width=rand(0.029, 0.037), col_key="core",
            ao_lo=0.62, ao_hi=0.94, sun_lo=0.12, sun_hi=0.40, cup=0.22, width_prof=w_prof,
        )

    # Tier 2: Mid Flowing S-Wave Golden Ribbon Locks (46 sculptural Col 1 locks)
    for k in range(46):
        ang = (k / 46.0) * TAU + rand(-0.08, 0.08)
        path = _build_ponytail_strand_path(
            surf.tie_pos, ang,
            r_root=0.0088, r_mid=rand(0.026, 0.037), r_tip=rand(0.010, 0.020),
            length=rand(0.245, 0.308), arch_back=rand(0.078, 0.098), arch_up=rand(0.044, 0.058),
            wave_amp=rand(0.007, 0.015), wave_freq=rand(1.25, 2.0), wave_phase=rand(0, TAU), n_pts=11,
        )
        w_prof = np.array([0.54, 0.76, 0.96, 1.08, 1.12, 1.06, 0.96, 0.82, 0.64, 0.44, 0.24])
        add_blonde_card(
            acc_core, path, pt_origin, width=rand(0.022, 0.030), col_key="crown",
            ao_lo=0.74, ao_hi=1.00, sun_lo=0.20, sun_hi=0.52, cup=0.24, width_prof=w_prof,
        )

    # Tier 3: Outer Sunlit Champagne-Blonde Tapered Ribbons (34 smooth 13-seg locks -> zero top-arch kink!)
    for k in range(34):
        ang = (k / 34.0) * TAU + rand(-0.10, 0.10)
        path = _build_ponytail_strand_path(
            surf.tie_pos, ang,
            r_root=0.0102, r_mid=rand(0.030, 0.040), r_tip=rand(0.012, 0.023),
            length=rand(0.220, 0.302), arch_back=rand(0.082, 0.104), arch_up=rand(0.044, 0.056),
            wave_amp=rand(0.009, 0.016), wave_freq=rand(1.4, 2.2), wave_phase=rand(0, TAU), n_pts=13,
        )
        w_prof = np.array([0.48, 0.66, 0.82, 0.94, 1.02, 1.06, 1.04, 0.96, 0.84, 0.70, 0.54, 0.36, 0.20])
        add_blonde_card(
            acc_core, path, pt_origin, width=rand(0.018, 0.025), col_key="temple",
            ao_lo=0.82, ao_hi=1.00, sun_lo=0.24, sun_hi=0.56, cup=0.20, width_prof=w_prof,
        )

    # Gently preserve exact standing crown height (`1.720 m`) on frontal/cranial dome ONLY
    crown_z_max = max((v[2] for v in acc_core.verts if v[1] > surf.tie_pos[1] + 0.04), default=TARGET_TOTAL_HEIGHT)
    if crown_z_max > TARGET_TOTAL_HEIGHT + 0.003:
        z_ref = rig.eye_z + 0.088
        compress = (TARGET_TOTAL_HEIGHT - z_ref) / max(crown_z_max - z_ref, 1e-4)
        for vi in range(len(acc_core.verts)):
            v = acc_core.verts[vi]
            if v[2] > z_ref and v[1] > surf.tie_pos[1] + 0.04:
                blend_f = _smoothstep(surf.tie_pos[1] + 0.04, surf.tie_pos[1] + 0.09, v[1])
                new_z = z_ref + (v[2] - z_ref) * compress
                acc_core.verts[vi][2] = v[2] * (1.0 - blend_f) + new_z * blend_f

    mat_core = _make_tessa_hair_mat("Mat_HairCore", img_alb, img_nrm, blended=False)
    core_obj = acc_core.build_object("HairCore", armature, mat_core, with_blink=False, with_smile=False)

    # --- C. HairFringe (Feathered Baby-Hair Forehead/Temples + Graceful Tendrils + Nape + Flyaways!) ---
    acc_fr = _TessaHairAcc()

    # 3A. Soft Swept Forehead & Temple Baby-Hair Transition (58 feathery cards bridging bare forehead INTO HairCore!)
    t_vellus = np.concatenate([
        np.linspace(-1.44, 1.44, 40),
        np.linspace(-1.22, -0.52, 9),
        np.linspace(0.52, 1.22, 9),
    ])
    for t in t_vellus:
        tj = float(t) + rand(-0.022, 0.022)
        n_pts = 6
        s_a = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        # Starts just 0.5..3.0 mm ahead of hairline and sweeps smoothly UP INTO the HairCore roots!
        e_lead = rand(-0.028, 0.002)
        e_span = rand(0.18, 0.34)
        part_side = 1.0 if (tj >= -0.26) else -1.0
        sweep_lat = part_side * rand(0.06, 0.13) * math.exp(-((abs(tj) / 1.30) ** 2))
        for k in range(n_pts):
            tk = tj + sweep_lat * (s_a[k] ** 1.15)
            lk = tessa_hairline_elev(float(tk))
            ek = lk + e_lead * (1.0 - s_a[k]) + e_span * s_a[k]
            dk = np.array([math.sin(tk) * math.cos(ek), math.cos(tk) * math.cos(ek), math.sin(ek)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(dk)
            path[k] = p_sk + n_sk * (0.0007 + 0.0026 * s_a[k])
        alp = np.array([0.0, 0.34, 0.72, 0.78, 0.44, 0.0])
        add_blonde_card(
            acc_fr, path, origin, width=rand(0.015, 0.022), col_key="vellus",
            ao_lo=0.54, ao_hi=0.84, sun_lo=0.00, sun_hi=0.18, cup=0.05, alpha_arr=alp,
        )

    # 3B. Delicate Temple & Pre-Ear Swept Wisps (14 fine wisps growing naturally out of swept temple hair!)
    for sign in (-1.0, 1.0):
        for k in range(7):
            t_r = sign * (0.68 + (k / 6.0) * 0.56 + rand(-0.03, 0.03))
            e_r = tessa_hairline_elev(t_r) + rand(0.00, 0.05)
            d_r = np.array([math.sin(t_r) * math.cos(e_r), math.cos(t_r) * math.cos(e_r), math.sin(e_r)])
            p_r, n_r = rig.ray_cranium(d_r)
            p_r = p_r + n_r * 0.0014
            n_pts = 5
            s_a = np.linspace(0.0, 1.0, n_pts)
            wlen = rand(0.018, 0.032)
            path = np.empty((n_pts, 3), dtype=np.float64)
            for j, u in enumerate(s_a):
                pt = p_r + np.array([
                    sign * (0.0020 * math.sin(math.pi * u)),
                    -wlen * 0.65 * u + 0.003 * math.sin(math.pi * u),
                    -wlen * 0.55 * (u ** 1.15) + 0.002 * (1.0 - u),
                ])
                p_n, n_n = rig.project_full(pt)
                if float(np.dot(pt - p_n, n_n)) < 0.0013:
                    pt = p_n + n_n * 0.0014
                path[j] = pt
            alp = np.array([0.0, 0.55, 0.80, 0.48, 0.0])
            add_blonde_card(
                acc_fr, path, origin, width=rand(0.0065, 0.0095), col_key="vellus",
                ao_lo=0.78, ao_hi=0.96, sun_lo=0.18, sun_hi=0.40, cup=0.07, alpha_arr=alp,
            )

    # 3C. Graceful Slim Face-Framing Temple Tendrils (6 soft S-curved wisps tucked gracefully back toward ear!)
    for sign in (-1.0, 1.0):
        for k in range(3):
            t_root = sign * rand(1.00, 1.24)
            e_root = tessa_hairline_elev(t_root) + rand(0.03, 0.09)
            d_r = np.array([math.sin(t_root) * math.cos(e_root), math.cos(t_root) * math.cos(e_root), math.sin(e_root)])
            p_r, n_r = rig.ray_cranium(d_r)
            p_r = p_r + n_r * 0.0016

            n_pts = 7
            s_a = np.linspace(0.0, 1.0, n_pts)
            drop_len = rand(0.034, 0.056)
            path = np.empty((n_pts, 3), dtype=np.float64)
            for j, u in enumerate(s_a):
                x_s = p_r[0] + sign * (0.0024 * math.sin(math.pi * u) - 0.0025 * (u ** 1.8))
                # Sweep gently BACKWARD toward upper ear so wisps frame temple naturally (never stiff front whiskers!)
                y_s = p_r[1] + 0.003 * math.sin(math.pi * u) - 0.013 * (u ** 1.25)
                z_s = p_r[2] - drop_len * (u ** 1.15)
                pt = np.array([x_s, y_s, z_s], dtype=np.float64)
                p_near, n_near = rig.project_full(pt)
                min_c = 0.0015 + 0.0022 * u
                if float(np.dot(pt - p_near, n_near)) < min_c:
                    pt = p_near + n_near * min_c
                path[j] = pt
            alp = np.array([0.0, 0.52, 0.72, 0.70, 0.58, 0.34, 0.0])
            w_prof = np.array([0.60, 0.86, 0.92, 0.78, 0.60, 0.38, 0.18])
            add_blonde_card(
                acc_fr, path, origin, width=rand(0.0062, 0.0092), col_key="wispy",
                ao_lo=0.72, ao_hi=0.92, sun_lo=0.06, sun_hi=0.30, cup=0.11, alpha_arr=alp, width_prof=w_prof,
            )

    # 3D. Soft Nape & Behind-Ear Baby-Hair Fade (24 feathery cards melting lower rear hairline cleanly into neck!)
    for b_a in np.linspace(-1.42, 1.42, 24):
        tj = math.pi + float(b_a) + rand(-0.02, 0.02)
        path = _build_swept_to_tie_path(
            surf, tj, rand(-0.015, 0.02), 0.38, layer_blend=0.45, lift_mid=0.0009,
            part_sweep_bias=0.0, n_pts=5,
        )
        alp = np.array([0.0, 0.58, 0.86, 0.56, 0.0])
        add_blonde_card(
            acc_fr, path, origin, width=rand(0.014, 0.020), col_key="vellus",
            ao_lo=0.78, ao_hi=0.95, sun_lo=0.14, sun_hi=0.34, cup=0.06, alpha_arr=alp,
        )

    # 3E. Smooth Tucked Ponytail Silhouette Flyaway Wisps (26 buttery 13-seg strands tucked into top bend -> ZERO wire kinks!)
    for k in range(26):
        ang = (k / 26.0) * TAU + rand(-0.10, 0.10)
        path = _build_ponytail_strand_path(
            surf.tie_pos, ang,
            r_root=0.0096, r_mid=rand(0.029, 0.040), r_tip=rand(0.014, 0.028),
            length=rand(0.205, 0.308), arch_back=rand(0.082, 0.106), arch_up=rand(0.043, 0.056),
            wave_amp=rand(0.009, 0.017), wave_freq=rand(1.4, 2.2), wave_phase=rand(0, TAU), n_pts=13,
        )
        # Keep top arch softly blended into main ponytail mass, airy golden wisps along mid-to-tip cascade!
        alp = np.array([0.0, 0.22, 0.54, 0.78, 0.90, 0.92, 0.88, 0.80, 0.68, 0.52, 0.34, 0.16, 0.0])
        add_blonde_card(
            acc_fr, path, pt_origin, width=rand(0.0085, 0.0130), col_key="wispy",
            ao_lo=0.86, ao_hi=1.00, sun_lo=0.26, sun_hi=0.58, cup=0.16, alpha_arr=alp,
        )

    mat_fr = _make_tessa_hair_mat("Mat_HairFringe", img_alb, img_nrm, blended=True)
    fringe_obj = acc_fr.build_object("HairFringe", armature, mat_fr, with_blink=False, with_smile=False)

    # --- D. Matte Ribbed Dark-Slate Elastic Hairband (`Hairband`, ~432 tris, skinned to `head`) ---
    bm_hb = bmesh.new()
    uv_hb = bm_hb.loops.layers.uv.verify()
    hb_axis = _unit(np.array([0.0, -0.84, 0.54], dtype=np.float64))
    hb_u = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    hb_v = _unit(np.cross(hb_axis, hb_u))
    n_maj, n_min = 24, 12
    maj_r, min_r = 0.0175, 0.0064
    rings = []
    for i in range(n_maj):
        th = i * TAU / n_maj
        pleat = 1.0 + 0.13 * math.sin(th * 10.0)
        rad_out = math.cos(th) * hb_u + math.sin(th) * hb_v
        c_pt = surf.tie_pos + rad_out * maj_r
        ring = []
        for j in range(n_min):
            ph = j * TAU / n_min
            pos = c_pt + (math.cos(ph) * rad_out + math.sin(ph) * hb_axis * 1.28) * (min_r * pleat)
            ring.append(bm_hb.verts.new(Vector(pos)))
        rings.append(ring)
    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            f = bm_hb.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
            f.smooth = True
            for lp, uv_c in zip(
                f.loops,
                (
                    (i / n_maj, j / n_min),
                    ((i + 1) / n_maj, j / n_min),
                    ((i + 1) / n_maj, (j + 1) / n_min),
                    (i / n_maj, (j + 1) / n_min),
                ),
            ):
                lp[uv_hb].uv = uv_c
    bmesh.ops.triangulate(bm_hb, faces=bm_hb.faces[:])
    m_hb = bpy.data.meshes.new("Hairband")
    bm_hb.to_mesh(m_hb)
    bm_hb.free()
    m_hb.update()
    mat_hb = P.make_pbr_material("Mat_Hairband", base_color=(0.11, 0.15, 0.19, 1.0), roughness=0.82, metallic=0.0)
    m_hb.materials.append(mat_hb)
    hb_obj = bpy.data.objects.new("Hairband", m_hb)
    bpy.context.collection.objects.link(hb_obj)
    hb_obj.parent = armature
    vg_hb = hb_obj.vertex_groups.new(name="head")
    vg_hb.add(list(range(len(m_hb.vertices))), 1.0, "REPLACE")
    mod_hb = hb_obj.modifiers.new("Armature", "ARMATURE")
    mod_hb.object = armature
    m_hb.calc_loop_triangles()
    print(f"[TessaGroom] {'Hairband':16s}: {len(m_hb.loop_triangles):5d} tris")

    # --- E. Eyebrows (Delicate 2-Stratum BVH-Conformed Feathered Nordic Feminine Arch, Ash-Taupe!) ---
    acc_br = _TessaHairAcc()
    u_lo, u_hi = COL_UV["brow"]
    v_med, v_lat = 0.525, 0.975
    n_along, n_cross = 16, 4
    u_a = np.linspace(0.0, 1.0, n_along)
    v_c = np.linspace(-1.0, 1.0, n_cross)
    x_in, x_out = 0.0108, 0.0552
    z_base = rig.eye_z + 0.0146  # lowered ~2.6 mm onto supraorbital ridge -> poised intelligent 34yo scientist gaze!

    # 2 delicately seated strata (natural Nordic fullness with visible feathered micro-hairs!)
    strata = [
        (0.00065, 0.00000, 0.84, 0.86),
        (0.00120, 0.00024, 0.94, 0.68),
    ]
    for sign in (-1.0, 1.0):
        base_pts = np.empty((n_along, n_cross, 3), dtype=np.float64)
        base_nrms = np.empty((n_along, n_cross, 3), dtype=np.float64)
        for ia, ua in enumerate(u_a):
            x_t = sign * (x_in + (x_out - x_in) * ua)
            # Calm, poised Nordic arch (gentle refined lift at ua ~ 0.66, extended graceful outer tail — zero surprised arc!)
            arch = 0.0033 * math.sin(math.pi * (ua ** 0.78)) - 0.0018 * (ua ** 2.5)
            z_c = z_base + arch
            # Natural medium-slender Nordic brow height (~4.4 mm visible hairs at body, sleek extended outer tail!)
            half_h = 0.0044 * (0.94 + 0.10 * math.sin(math.pi * ua)) * (1.0 - 0.48 * (ua ** 1.50))
            for ic, vc in enumerate(v_c):
                z_q = z_c + vc * half_h
                pivot = np.array([0.0, rig.origin[1] + 0.014, z_q], dtype=np.float64)
                aim = np.array([x_t, rig.forehead_y, z_q], dtype=np.float64)
                odir = _unit(aim - pivot)
                hit, nrm_h, _fi, _d = rig.bvh_full.ray_cast(Vector(pivot + odir * 0.22), Vector(-odir), 0.22)
                if hit is not None:
                    ps, ns_v = np.array(hit, dtype=np.float64), _unit(np.array(nrm_h, dtype=np.float64))
                    if np.dot(ns_v, odir) < 0.0:
                        ns_v = -ns_v
                else:
                    ps, ns_v = rig.project_full(aim)
                base_pts[ia, ic] = ps
                base_nrms[ia, ic] = _unit(0.68 * ns_v + 0.32 * odir)

        for _ in range(2):
            base_pts[1:-1] = 0.25 * (base_pts[:-2] + 2.0 * base_pts[1:-1] + base_pts[2:])
            base_nrms[1:-1] = 0.25 * (base_nrms[:-2] + 2.0 * base_nrms[1:-1] + base_nrms[2:])

        for s_idx, (n_off, z_sh, ao_v, al_v) in enumerate(strata):
            v_start = len(acc_br.verts)
            for ia, ua in enumerate(u_a):
                # Soft organic medial fade-in and fine outer tail fade so brow never has hard endpoints!
                end_fade = _smoothstep(0.0, 0.10, float(ua)) * (1.0 - 0.20 * _smoothstep(0.84, 1.0, float(ua)))
                for ic, vc in enumerate(v_c):
                    ps, ns_v = base_pts[ia, ic], _unit(base_nrms[ia, ic])
                    pos = ps + ns_v * (n_off + (1.0 - vc * vc) * 0.00025) + np.array([0.0, 0.0, z_sh])
                    pn, nn = rig.project_full(pos)
                    min_c = 0.00050 + 0.00035 * s_idx
                    if float(np.dot(pos - pn, nn)) < min_c:
                        pos = pn + nn * min_c
                    acc_br.verts.append(pos)
                    acc_br.uvs.append((u_lo + 0.5 * (vc + 1.0) * (u_hi - u_lo), v_med + ua * (v_lat - v_med)))
                    acc_br.colors.append((0.0, ao_v, 0.48, al_v * (0.45 + 0.55 * end_fade) * (1.0 - 0.14 * vc * vc)))
                    acc_br.blink_deltas.append(np.zeros(3, dtype=np.float64))
                    acc_br.smile_deltas.append(_sample_idw_delta(rig.verts, smile_deltas_body, ps))

            # Outward (+Y forward) face winding on BOTH left & right eyebrows!
            for ia in range(n_along - 1):
                for ic in range(n_cross - 1):
                    a = v_start + ia * n_cross + ic
                    b, c, d = a + 1, a + n_cross + 1, a + n_cross
                    acc_br.faces.append((a, b, c, d) if sign > 0 else (a, d, c, b))
            acc_br.card_count += 1

    mat_br = _make_tessa_hair_mat("Mat_Eyebrows", img_alb, img_nrm, blended=True)
    brows_obj = acc_br.build_object("Eyebrows", armature, mat_br, with_blink=False, with_smile=True)

    # --- F. Eyelashes (Curved Double-Layer Upper + Subtle Lower Feminine Lashes, blink+smile synced!) ---
    acc_ls = _TessaHairAcc()
    n_u, n_v = 18, 4
    has_blink = rig.blink_deltas is not None
    upper_lid_all = (
        np.flatnonzero((np.linalg.norm(rig.blink_deltas, axis=1) > 0.0022) & (rig.blink_deltas[:, 2] < -0.0018))
        if has_blink
        else np.array([], dtype=np.int32)
    )

    for sign in (-1.0, 1.0):
        ec = rig.eye_l if sign < 0 else rig.eye_r
        eye_r = 0.0120
        u_vals = np.linspace(0.0, 1.0, n_u)
        side_ids = upper_lid_all[rig.verts[upper_lid_all, 0] * sign > 0.0] if len(upper_lid_all) >= 8 else np.array([], dtype=np.int32)
        if len(side_ids) >= 8:
            s_pts = rig.verts[side_ids]
            x_abs = np.abs(s_pts[:, 0])
            x_lo, x_hi = float(np.percentile(x_abs, 5)), float(np.percentile(x_abs, 95))
            raw_pts = []
            for ua in np.linspace(0.0, 1.0, 12):
                xq = x_lo + (x_hi - x_lo) * ua
                band = s_pts[np.abs(x_abs - xq) < 0.0045]
                if len(band):
                    raw_pts.append(band[int(np.argmax(band[:, 1] - 0.65 * band[:, 2]))])
            raw_pts = np.array(raw_pts, dtype=np.float64)
            u_raw = (np.abs(raw_pts[:, 0]) - x_lo) / max(x_hi - x_lo, 1e-5)
            upper_margin = np.column_stack([
                sign * (x_lo + (x_hi - x_lo) * u_vals),
                np.polyval(np.polyfit(u_raw, raw_pts[:, 1], 2), u_vals) + 0.00035,
                np.polyval(np.polyfit(u_raw, raw_pts[:, 2], 2), u_vals) - 0.00020,
            ])
            for k in range(n_u):
                rel = upper_margin[k] - ec
                if float(np.linalg.norm(rel)) < eye_r + 0.0006:
                    upper_margin[k] = ec + _unit(rel) * (eye_r + 0.00068)
        else:
            upper_margin = np.array(
                [
                    rig.project_full(
                        ec + np.array([
                            eye_r * math.cos(0.16) * math.sin(sign * (-0.4 + 0.85 * ua)),
                            eye_r * math.cos(0.16),
                            eye_r * math.sin(0.16),
                        ])
                    )[0]
                    for ua in u_vals
                ]
            )

        lower_margin = []
        for ua in u_vals:
            az = sign * (-0.36 + 0.78 * ua)
            el = -0.25 - 0.10 * math.sin(math.pi * ua)
            pt = ec + np.array([
                (eye_r + 0.0008) * math.cos(el) * math.sin(az),
                (eye_r + 0.0008) * math.cos(el) * math.cos(az),
                (eye_r + 0.0008) * math.sin(el),
            ])
            ph, nh = rig.project_full(pt)
            lower_margin.append(ph + nh * 0.00035)
        lower_margin = np.array(lower_margin, dtype=np.float64)
        for _ in range(2):
            lower_margin[1:-1] = 0.25 * (lower_margin[:-2] + 2.0 * lower_margin[1:-1] + lower_margin[2:])

        # Upper Lashes — 2 subtly offset curled feminine lash layers for crisp yet airy definition!
        u_lo_l, u_hi_l = COL_UV["lash_u"]
        for layer_i, (z_off, curl_h, len_s, alp_s) in enumerate(((0.0000, 0.54, 1.00, 1.00), (0.00028, 0.66, 0.88, 0.64))):
            v_start = len(acc_ls.verts)
            for iu, ua in enumerate(u_vals):
                root = upper_margin[iu] + np.array([0.0, 0.0, z_off])
                llen = (0.0056 + 0.0024 * math.sin(math.pi * (ua ** 0.72))) * len_s
                odir = _unit(np.array([sign * (0.18 * (ua - 0.30)), 0.94, -0.05]))
                bd0 = _sample_idw_delta(rig.verts, rig.blink_deltas, root)
                sd0 = _sample_idw_delta(rig.verts, smile_deltas_body, root)
                for iv in range(n_v):
                    tv = iv / float(n_v - 1)
                    pos = root + odir * (llen * tv) + np.array([0.0, 0.0, llen * curl_h * (tv ** 1.58)])
                    acc_ls.verts.append(pos)
                    acc_ls.uvs.append((u_lo_l + tv * (u_hi_l - u_lo_l), 0.025 + ua * 0.453))
                    acc_ls.colors.append((0.0, 0.68 + 0.26 * tv, 0.32, alp_s * (1.0 - 0.06 * tv)))
                    acc_ls.blink_deltas.append(bd0 + np.array([0.0, -0.0005 * tv, -0.0023 * tv]))
                    acc_ls.smile_deltas.append(sd0)
            for iu in range(n_u - 1):
                for iv in range(n_v - 1):
                    a = v_start + iu * n_v + iv
                    acc_ls.faces.append((a, a + n_v, a + n_v + 1, a + 1) if sign > 0 else (a, a + 1, a + n_v + 1, a + n_v))
            acc_ls.card_count += 1

        # Lower Lashes (subtle fine wisp line)
        u_lo_l, u_hi_l = COL_UV["lash_l"]
        v_start = len(acc_ls.verts)
        for iu, ua in enumerate(u_vals):
            root = lower_margin[iu]
            llen = 0.0021 + 0.0006 * math.sin(math.pi * (ua ** 0.80))
            odir = _unit(np.array([sign * (0.10 * (ua - 0.38)), 0.90, -0.44]))
            bd0 = _sample_idw_delta(rig.verts, rig.blink_deltas, root) * 0.38
            sd0 = _sample_idw_delta(rig.verts, smile_deltas_body, root) * 0.72
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + odir * (llen * tv) + np.array([0.0, 0.0, -llen * 0.16 * (tv ** 1.6)])
                acc_ls.verts.append(pos)
                acc_ls.uvs.append((u_lo_l + tv * (u_hi_l - u_lo_l), 0.030 + ua * 0.440))
                acc_ls.colors.append((0.0, 0.74 + 0.22 * tv, 0.32, 0.64 * (1.0 - 0.18 * tv)))
                acc_ls.blink_deltas.append(bd0)
                acc_ls.smile_deltas.append(sd0)
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                acc_ls.faces.append((a, a + 1, a + n_v + 1, a + n_v) if sign > 0 else (a, a + n_v, a + n_v + 1, a + 1))
        acc_ls.card_count += 1

    mat_ls = _make_tessa_hair_mat("Mat_Eyelashes", img_alb, img_nrm, blended=True)
    lashes_obj = acc_ls.build_object("Eyelashes", armature, mat_ls, with_blink=True, with_smile=True)

    bundle = [scalp_obj, core_obj, fringe_obj, hb_obj, brows_obj, lashes_obj, eyes_obj, wet_obj]
    total_tris = 0
    for o in bundle:
        o.data.calc_loop_triangles()
        total_tris += len(o.data.loop_triangles)
    print(f"[TessaGroom TOTAL] Head/Hair/Eyes bundle = {total_tris:,} tris (budget <= {MAX_HEAD_BUNDLE_TRIS:,})")
    assert total_tris <= MAX_HEAD_BUNDLE_TRIS, f"Head bundle exceeded {MAX_HEAD_BUNDLE_TRIS} tris: {total_tris}"
    return bundle


# ---------------------------------------------------------------------------
# 6. Standalone QA Harness (Base Body + Module + Staging GLB + Cycles 4-View + Live Godot 4.8 Hab 2!)
# ---------------------------------------------------------------------------
def _extract_tessa_base_mpfb(base: np.ndarray) -> np.ndarray:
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
            mask_helpers=True, detailed_helpers=True,
            extra_vertex_groups=True, feet_on_ground=True,
            scale=0.1, macro_detail_dict=TESSA_MACRO,
        )
        for name, w in FACE_TARGETS.items():
            tpath = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            if tpath.exists():
                TargetService.load_target(human, str(tpath), weight=w)
            else:
                P.apply_target(base, P.load_target_gz(name + ".target.gz"), w)
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="TessaFaceMix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        return xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


class _StandaloneTessaFit:
    """Minimal standalone anatomical fit for testing `tessa_face_module` in isolation."""

    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((S3.DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((S3.DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = _extract_tessa_base_mpfb(base)

        body_list = sorted(self.body)
        self.floor = float(self.dm[body_list, 1].min())
        self.top = float(self.dm[body_list, 1].max())
        self.scale = TARGET_SKULL_HEIGHT / (self.top - self.floor)

        self.skin = self.metres(self.dm)
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        # Gently relax upper eyelids so upper lid comfortably kisses top ~18% of iris (warm calm Nordic gaze!)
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
        S3.seal_lips(self)
        self.dm[body_list] = self.skin[body_list] / [-self.scale, self.scale, -self.scale] + [0.0, self.floor, 0.0]

        # Ensure exact bare-foot floor flush at y = 0.000 m
        bmin = float(self.skin[body_list, 1].min())
        self.skin[:, 1] -= bmin
        self.eyes[:, 1] -= bmin
        self.eye_y -= bmin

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


def _build_staging_camisole(body_obj, arm_obj, eye_z: float):
    """
    Minimal clean slate-teal staging top strictly BELOW the collarbones (z in [0.95..1.31 m])
    so neck-to-clavicle-to-shoulder skin match is 100% exposed & verifiable while keeping portrait modest!
    """
    mesh = body_obj.data
    n = len(mesh.vertices)
    co = np.empty((n, 3), dtype=np.float64)
    nrm = np.empty((n, 3), dtype=np.float64)
    mesh.vertices.foreach_get("co", co.ravel())
    mesh.vertices.foreach_get("normal", nrm.ravel())

    keep_v = (co[:, 2] >= 0.88) & (co[:, 2] <= 1.315) & (np.abs(co[:, 0]) < 0.148)
    faces = []
    used = set()
    for poly in mesh.polygons:
        vs = list(poly.vertices)
        if all(keep_v[v] for v in vs):
            faces.append(vs)
            used.update(vs)
    if not faces:
        return None
    idx_map = {old: i for i, old in enumerate(sorted(used))}
    verts = [tuple(co[old] + nrm[old] * 0.0045) for old in sorted(used)]
    new_faces = [[idx_map[v] for v in f] for f in faces]

    m = bpy.data.meshes.new("StagingTop")
    m.from_pydata(verts, [], new_faces)
    for p in m.polygons:
        p.use_smooth = True
    m.update()
    mat = P.make_pbr_material("Mat_StagingTop", base_color=(0.13, 0.23, 0.27, 1.0), roughness=0.86, metallic=0.0, double_sided=True)
    m.materials.append(mat)
    o = bpy.data.objects.new("StagingTop", m)
    bpy.context.collection.objects.link(o)
    o.parent = arm_obj
    vg = o.vertex_groups.new(name="spine_03")
    vg.add(list(range(len(m.vertices))), 1.0, "REPLACE")
    mod = o.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return o


def _render_cycles_4view_qa(arm_obj, eye_z: float, out_dir: Path) -> Path:
    """Render Cycles 4-view portrait QA sheet (Front | 3/4 | Profile | Back Ponytail) + Brow/Eye Macro."""
    arm_obj.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Bind vertex-color AO + alpha for Cycles preview so Cycles matches Godot's Marschner vertex color channels!
    for m_name, use_vcol_ao, use_vcol_alpha in (
        ("Mat_ScalpUnderCap", True, True),
        ("Mat_HairCore", True, True),
        ("Mat_HairFringe", True, True),
        ("Mat_Eyebrows", True, True),
        ("Mat_Eyelashes", True, True),
    ):
        mat = bpy.data.materials.get(m_name)
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Color"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(attr.outputs["Color"], sep.inputs["Color"])

        if use_vcol_ao:
            bc_in = bsdf.inputs["Base Color"]
            ao_r = nt.nodes.new("ShaderNodeMath"); ao_r.operation = "POWER"; ao_r.inputs[1].default_value = 0.90
            ao_g = nt.nodes.new("ShaderNodeMath"); ao_g.operation = "POWER"; ao_g.inputs[1].default_value = 1.12
            ao_b = nt.nodes.new("ShaderNodeMath"); ao_b.operation = "POWER"; ao_b.inputs[1].default_value = 1.38
            for nd in (ao_r, ao_g, ao_b):
                nt.links.new(sep.outputs["Green"], nd.inputs[0])
            comb = nt.nodes.new("ShaderNodeCombineColor")
            nt.links.new(ao_r.outputs["Value"], comb.inputs["Red"])
            nt.links.new(ao_g.outputs["Value"], comb.inputs["Green"])
            nt.links.new(ao_b.outputs["Value"], comb.inputs["Blue"])

            mix_ao = nt.nodes.new("ShaderNodeMix")
            mix_ao.data_type = "RGBA"
            mix_ao.blend_type = "MULTIPLY"
            mix_ao.inputs[0].default_value = 0.85
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                nt.links.new(src_sock, mix_ao.inputs[6])
            else:
                mix_ao.inputs[6].default_value = tuple(bc_in.default_value)
            nt.links.new(comb.outputs["Color"], mix_ao.inputs[7])
            nt.links.new(mix_ao.outputs[2], bc_in)

        if use_vcol_alpha:
            a_in = bsdf.inputs["Alpha"]
            mul_a = nt.nodes.new("ShaderNodeMath")
            mul_a.operation = "MULTIPLY"
            if a_in.is_linked:
                src_a = a_in.links[0].from_socket
                nt.links.remove(a_in.links[0])
                nt.links.new(src_a, mul_a.inputs[0])
            else:
                mul_a.inputs[0].default_value = float(a_in.default_value)
            nt.links.new(attr.outputs["Alpha"], mul_a.inputs[1])
            nt.links.new(mul_a.outputs["Value"], a_in)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        if any(d.type == "HIP" for d in prefs.devices):
            for d in prefs.devices:
                d.use = (d.type == "HIP")
            scene.cycles.device = "GPU"
    except Exception:
        pass

    scene.cycles.samples = 36
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 128
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.02

    world = bpy.data.worlds.new("TessaFaceQAWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    wbg.inputs["Strength"].default_value = 0.50
    hdri_p = PBR_CACHE / "hdri" / "studio_small_08_2k.hdr"
    if hdri_p.exists():
        env = wnt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri_p), check_existing=True)
        wnt.links.new(env.outputs["Color"], wbg.inputs["Color"])
        wbg.inputs["Strength"].default_value = 0.52
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    def add_area(name, loc, target, energy, size_l, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size_l
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Blender Z-up: Tessa faces +Y!
    add_area("QA_Key", (0.95, 1.35, eye_z + 0.38), (0, 0, eye_z - 0.02), 55.0, 0.9, (1.0, 0.96, 0.91))
    add_area("QA_Fill", (-1.15, 1.15, eye_z + 0.05), (0, 0, eye_z - 0.03), 30.0, 1.2, (0.88, 0.94, 1.0))
    add_area("QA_Rim", (-0.65, -1.25, eye_z + 0.48), (0, -0.05, eye_z), 62.0, 0.8, (0.98, 0.97, 1.0))
    add_area("QA_Back", (0.75, -1.30, eye_z - 0.05), (0, -0.08, eye_z - 0.05), 36.0, 1.1, (1.0, 0.97, 0.93))

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    def render_shot(loc, target, lens, w, h, tag):
        tmp = out_dir / f"_tmp_cyc_{tag}.png"
        cam_d.lens = lens
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tmp), check_existing=False)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        tmp.unlink(missing_ok=True)
        return arr

    # 4-view portrait plate: Front | 3/4 | Profile | Back Ponytail (clean full-head + ponytail framing!)
    shots = [
        ("front",   (0.00,  0.76, eye_z - 0.010), (0.0,  0.00, eye_z - 0.025), 68),
        ("three_q", (0.44,  0.66, eye_z - 0.010), (0.0, -0.02, eye_z - 0.030), 68),
        ("profile", (0.84,  0.02, eye_z - 0.025), (0.0, -0.07, eye_z - 0.045), 66),
        ("back_pt", (-0.22, -0.84, eye_z - 0.025), (0.0, -0.07, eye_z - 0.070), 64),
    ]
    panels = [render_shot(loc, tgt, lens, 512, 640, tag) for tag, loc, tgt, lens in shots]
    sheet_path = out_dir / "tessa_face_cycles_4view.png"
    _save_png_td(sheet_path, np.concatenate(panels, axis=1), is_data=False)
    print(f"[Cycles QA] Saved 4-view portrait sheet -> {sheet_path}")

    # Macro close-up of hairline + eyebrows + eyes + nose freckles + lips
    macro = render_shot((0.0, 0.42, eye_z + 0.005), (0.0, 0.04, eye_z - 0.005), 105, 768, 768, "macro")
    macro_path = out_dir / "tessa_face_cycles_macro.png"
    _save_png_td(macro_path, macro, is_data=False)
    print(f"[Cycles QA] Saved macro detail render -> {macro_path}")
    return sheet_path


def _run_live_godot_hab2_qa(staging_glb: Path, out_dir: Path) -> dict:
    """
    Run a real live Godot 4.8 Forward+ Vulkan render inside `res://scenes/main.tscn` Hab 2 lighting!
    Loads `staging_glb` via `GLTFDocument`, applies `NpcUltraMaterials.apply(..., "res://assets/npc/textures/tessa")`,
    places Tessa under real Hab 2 living room overhead lights, renders 4 distances:
      1. 0.48 m front close-up (eyes, brows, hairline, freckles, lips)
      2. 0.65 m 3/4 portrait (cheekbones, hairline sweep, temple tendrils, neck seam)
      3. 0.70 m side/back ponytail (high ponytail arch, hairband, nape, silhouette)
      4. 2.40 m conversation distance (full Hab 2 indoor realism read)
    Verifies NaN == 0, Inf == 0 across HDR viewport!
    Calls `quit(0)` strictly from `_process()`, NEVER from `_initialize()`.
    """
    gd_path = out_dir / "render_tessa_hab2_qa.gd"
    glb_posix = staging_glb.as_posix()
    out_posix = out_dir.as_posix()

    gd_code = f'''extends SceneTree

const STAGING_GLB := "{glb_posix}"
const OUT_DIR := "{out_posix}"
const TESSA_TEX_DIR := "res://assets/npc/textures/tessa"
const NpcUltraMaterialsScript := preload("res://scripts/npc/npc_ultra_materials.gd")

var _scene: Node = null
var _test_rig: Node3D = null
var _vp: SubViewport = null
var _hdr_vp: SubViewport = null
var _cam: Camera3D = null
var _hdr_cam: Camera3D = null
var _shots: Array = []
var _shot_idx := 0
var _wait_frames := 0
var _stage := 0
var _tiles: Array[Image] = []
var _total_nan := 0
var _total_inf := 0
var _max_hdr_all := 0.0
var _done := false


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(OUT_DIR)

	_vp = SubViewport.new()
	_vp.size = Vector2i(768, 768)
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_vp.msaa_3d = Viewport.MSAA_4X
	root.add_child(_vp)
	_cam = Camera3D.new()
	_cam.fov = 28.0
	_cam.current = true
	_vp.add_child(_cam)

	_hdr_vp = SubViewport.new()
	_hdr_vp.size = Vector2i(256, 256)
	_hdr_vp.use_hdr_2d = true
	_hdr_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_hdr_vp)
	_hdr_cam = Camera3D.new()
	_hdr_cam.fov = 28.0
	_hdr_cam.current = true
	_hdr_vp.add_child(_hdr_cam)

	var ps := ResourceLoader.load("res://scenes/main.tscn") as PackedScene
	_scene = ps.instantiate()
	root.add_child(_scene)
	_vp.world_3d = root.world_3d
	_hdr_vp.world_3d = root.world_3d
	_wait_frames = 22
	_stage = 0


func _hide_canvas_layers(n: Node) -> void:
	if n is CanvasLayer:
		(n as CanvasLayer).visible = false
	for c in n.get_children():
		_hide_canvas_layers(c)


func _find_by_name(n: Node, target: String) -> Node:
	if n.name == target:
		return n
	for c in n.get_children():
		var r := _find_by_name(c, target)
		if r != null:
			return r
	return null


func _find_world_env(n: Node) -> WorldEnvironment:
	if n is WorldEnvironment:
		return n as WorldEnvironment
	for c in n.get_children():
		var r := _find_world_env(c)
		if r != null:
			return r
	return null


func _hide_existing_npcs(root_n: Node) -> void:
	var stack: Array[Node] = [root_n]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is Node3D and (cur.name.to_lower().find("tessa") >= 0 or cur.name.to_lower().find("keiko") >= 0 or cur.name.to_lower().find("kwame") >= 0):
			if cur.find_child("Eyes", true, false) != null:
				(cur as Node3D).visible = false
				continue
		for ch in cur.get_children():
			stack.append(ch)


func _spawn_staging_tessa() -> void:
	var clock := _find_by_name(_scene, "MarsClock")
	if clock != null and clock.has_method("set_time"):
		clock.call("set_time", 1, 540.0)
	var sb := _find_by_name(_scene, "SiteBuilder")
	if sb != null and sb.has_method("update_room_occupancy_lighting"):
		sb.call("update_room_occupancy_lighting", true, Vector3(0.05, 1.6, 2.6))
	_hide_canvas_layers(_scene)

	var routines := _find_by_name(_scene, "Hab1CrewRoutines")
	if routines != null:
		routines.set_process(false)
		routines.set_physics_process(false)

	var we := _find_world_env(_scene)
	if we != null and we.environment != null:
		_cam.environment = we.environment
		var env_raw := we.environment.duplicate() as Environment
		env_raw.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		env_raw.tonemap_exposure = 1.0
		env_raw.glow_enabled = false
		_hdr_cam.environment = env_raw

	_hide_existing_npcs(_scene)

	var gltf := GLTFDocument.new()
	var state := GLTFState.new()
	var err := gltf.append_from_file(STAGING_GLB, state)
	if err != OK:
		push_error("Failed to load staging GLB: %s (err=%d)" % [STAGING_GLB, err])
		_done = true
		return

	var inst := gltf.generate_scene(state) as Node3D
	if inst == null:
		push_error("Failed to instantiate staging GLB scene")
		_done = true
		return

	_test_rig = Node3D.new()
	_test_rig.name = "TessaFaceStagingTest"
	_test_rig.add_child(inst)
	_scene.add_child(_test_rig)

	# Place Tessa in the real brightly-lit open Hab 2 central lounge (y=0.19 floor, facing +Z under overhead fixtures!)
	_test_rig.global_position = Vector3(0.05, 0.19, 2.40)
	_test_rig.global_rotation = Vector3(0.0, PI, 0.0)

	var ok := NpcUltraMaterialsScript.apply(_test_rig, TESSA_TEX_DIR)
	print("[GodotQA] Applied NpcUltraMaterials(tessa) -> ok=%s" % str(ok))

	_stage = 1
	_wait_frames = 6


func _setup_shots() -> void:
	var eyes := _test_rig.find_child("Eyes", true, false) as MeshInstance3D
	var eye_pos := _test_rig.global_position + Vector3(0.0, 1.605, 0.0)
	if eyes != null and eyes.mesh != null:
		eye_pos = eyes.global_transform * eyes.mesh.get_aabb().get_center()
	var fwd := Vector3(0.0, 0.0, 1.0)
	var right := Vector3(-1.0, 0.0, 0.0) # viewer right when facing Tessa

	print("[GodotQA] Staging Tessa eye_pos=%s (Hab 2 living room live Vulkan)" % str(eye_pos))

	_shots = [
		{{
			"label": "01_closeup_048m",
			"pos": eye_pos + fwd * 0.48 + Vector3(0.0, 0.004, 0.0),
			"target": eye_pos - Vector3(0.0, 0.008, 0.0),
			"fov": 27.0,
		}},
		{{
			"label": "02_three_quarter_065m",
			"pos": eye_pos + (fwd * 0.80 + right * 0.60).normalized() * 0.65 + Vector3(0.0, 0.006, 0.0),
			"target": eye_pos - Vector3(0.0, 0.020, 0.0),
			"fov": 29.0,
		}},
		{{
			"label": "03_side_back_ponytail_070m",
			"pos": eye_pos + (-fwd * 0.68 + right * 0.73).normalized() * 0.74 + Vector3(0.0, -0.020, 0.0),
			"target": eye_pos - Vector3(0.0, 0.065, 0.07),
			"fov": 36.0,
		}},
		{{
			"label": "04_conversation_240m",
			"pos": eye_pos + (fwd * 0.97 + right * 0.24).normalized() * 2.40 + Vector3(0.0, 0.02, 0.0),
			"target": eye_pos - Vector3(0.0, 0.14, 0.0),
			"fov": 32.0,
		}},
	]
	_shot_idx = 0
	_apply_shot(_shots[0])
	_stage = 2
	_wait_frames = 6


func _apply_shot(s: Dictionary) -> void:
	_cam.fov = float(s["fov"])
	_cam.look_at_from_position(s["pos"] as Vector3, s["target"] as Vector3, Vector3.UP)
	_cam.current = true
	_hdr_cam.fov = float(s["fov"])
	_hdr_cam.look_at_from_position(s["pos"] as Vector3, s["target"] as Vector3, Vector3.UP)
	_hdr_cam.current = true


func _finish() -> void:
	var tw := 768
	var th := 768
	var sheet := Image.create(tw * 2, th * 2, false, Image.FORMAT_RGB8)
	for i in range(mini(_tiles.size(), 4)):
		var t := _tiles[i]
		if t.get_format() != Image.FORMAT_RGB8:
			t.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(t, Rect2i(0, 0, tw, th), Vector2i((i % 2) * tw, (i / 2) * th))
	var sheet_p := OUT_DIR + "/tessa_face_godot_hab2_qa.png"
	sheet.save_png(sheet_p)

	var stats := {{
		"nan_count": _total_nan,
		"inf_count": _total_inf,
		"max_hdr": _max_hdr_all,
		"sheet_path": sheet_p,
	}}
	var f := FileAccess.open(OUT_DIR + "/godot_hab2_qa_stats.json", FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(stats, "  ") + "\\n")
		f.close()

	print("[GodotQA DONE] Saved %s | NaN=%d Inf=%d maxHDR=%.3f" % [sheet_p, _total_nan, _total_inf, _max_hdr_all])
	_done = true


func _process(_delta: float) -> bool:
	if _done:
		quit(0)
		return true

	if _wait_frames > 0:
		_wait_frames -= 1
		if _wait_frames == 0:
			if _stage == 0:
				_spawn_staging_tessa()
			elif _stage == 1:
				_setup_shots()
			elif _stage == 2:
				var img := _vp.get_texture().get_image()
				var himg := _hdr_vp.get_texture().get_image()
				var lbl := String(_shots[_shot_idx]["label"])
				var nan_c := 0
				var inf_c := 0
				var m_hdr := 0.0
				for y in range(himg.get_height()):
					for x in range(himg.get_width()):
						var hc := himg.get_pixel(x, y)
						if is_nan(hc.r) or is_nan(hc.g) or is_nan(hc.b):
							nan_c += 1
						elif is_inf(hc.r) or is_inf(hc.g) or is_inf(hc.b):
							inf_c += 1
						else:
							m_hdr = maxf(m_hdr, maxf(hc.r, maxf(hc.g, hc.b)))
				_total_nan += nan_c
				_total_inf += inf_c
				_max_hdr_all = maxf(_max_hdr_all, m_hdr)

				var indiv_p := "%s/godot_%s.png" % [OUT_DIR, lbl]
				img.save_png(indiv_p)
				_tiles.append(img)
				print("  [Shot] %-26s | NaN=%d Inf=%d maxHDR=%.3f -> %s" % [lbl, nan_c, inf_c, m_hdr, indiv_p])

				_shot_idx += 1
				if _shot_idx < _shots.size():
					_apply_shot(_shots[_shot_idx])
					_wait_frames = 6
				else:
					_finish()
	return false
'''
    gd_path.write_text(gd_code, encoding="utf-8")

    cmd = [
        str(GODOT_EXE),
        "--path", str(REPO_ROOT / "game"),
        "--script", str(gd_path),
    ]
    print(f"[GodotQA] Launching live Godot 4.8 Forward+ Vulkan Hab 2 QA: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print(res.stdout)
    if res.stderr:
        print("[GodotQA stderr]\n" + res.stderr)
    if res.returncode != 0:
        raise RuntimeError(f"Godot QA exited with code {res.returncode}")

    stats_p = out_dir / "godot_hab2_qa_stats.json"
    stats = json.loads(stats_p.read_text(encoding="utf-8"))
    assert stats["nan_count"] == 0 and stats["inf_count"] == 0, f"HDR NaN/Inf detected: {stats}"
    return stats


def _verify_staging_glb(glb_path: Path) -> dict:
    with glb_path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON"
        doc = json.loads(f.read(size))

    nodes = doc["nodes"]
    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    tri_map = {
        nm: sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"])
        for nm, m in meshes.items()
    }
    head_bundle = ["ScalpUnderCap", "HairCore", "HairFringe", "Hairband", "Eyebrows", "Eyelashes", "Eyes", "EyeWetness"]
    for nm in head_bundle:
        assert nm in meshes, f"Missing mesh in staging GLB: {nm}"

    for hnm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        attrs = set(meshes[hnm]["primitives"][0]["attributes"].keys())
        assert "COLOR_0" in attrs, f"Missing COLOR_0 on {hnm}"
        assert "TANGENT" in attrs, f"Missing TANGENT on {hnm}"

    assert meshes["Body"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["Eyelashes"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["EyeWetness"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["Eyebrows"].get("extras", {}).get("targetNames") == ["smile_warm"]

    bundle_tris = sum(tri_map[nm] for nm in head_bundle)
    assert bundle_tris <= MAX_HEAD_BUNDLE_TRIS, f"Head bundle {bundle_tris} > {MAX_HEAD_BUNDLE_TRIS}"

    print("\n[Staging GLB Mesh Breakdown]")
    for nm in sorted(tri_map.keys()):
        morphs = meshes[nm].get("extras", {}).get("targetNames", [])
        print(f"  {nm:18s}: {tri_map[nm]:6d} tris | morphs={morphs}")
    print(f"  HEAD/HAIR/EYES BUNDLE TOTAL: {bundle_tris:,} tris (<= {MAX_HEAD_BUNDLE_TRIS:,}) | GLB = {length/1e6:.2f} MB")
    return {"bundle_tris": bundle_tris, "tri_map": tri_map, "glb_mb": round(length / 1e6, 2)}


def main():
    t0 = time.time()
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    TESSA_TEX_DIR.mkdir(parents=True, exist_ok=True)

    force_atlas = ("--rebake-atlas" in sys.argv) or not (TESSA_TEX_DIR / "hair_atlas_alpha.png").exists()
    skip_godot = "--skip-godot" in sys.argv
    godot_only = "--godot-only" in sys.argv

    if godot_only:
        staging_glb = STAGING_DIR / "test_tessa_face.glb"
        cfg_path = TESSA_TEX_DIR / "ultra_config.json"
        existing_cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else None
        cfg_path.write_text(json.dumps(_build_tessa_ultra_config_dict(existing_cfg), indent=2) + "\n", encoding="utf-8")
        godot_stats = _run_live_godot_hab2_qa(staging_glb, STAGING_DIR)
        print(f"[Godot-Only QA DONE] {godot_stats}")
        return

    print("=== Dr. Tessa Lindholm Face & Hair Master — Standalone Build & QA ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        fit = _StandaloneTessaFit(assets)
        body_obj, _ = P.create_blender_mesh_obj(
            "Body", fit.skin, fit.uv, fit.faces, fit.weights, fit.arm,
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
            "force_rebake_atlas": force_atlas,
        }

        # 1. Post-MPFB head micro-sculpt (strictly above neck collar seam!)
        refine_head_mesh_post_mpfb(body_obj, head_info)

        # 2. Build/replace all 8 head groom & eye meshes
        groom_objs = build_head_groom_and_eyes(fit.arm, body_obj, head_info, TESSA_TEX_DIR)
        eyes_obj = next(o for o in groom_objs if o.name == "Eyes")

        # 3. Bake 4K skin textures + 2K Nordic eyes + companion maps + calibrated ultra_config.json
        tex_report = build_face_textures_and_config(TESSA_TEX_DIR, body_obj, eyes_obj, head_info)

        # 4. Minimal below-clavicle modesty staging top (neck/collarbones 100% visible!)
        _build_staging_camisole(body_obj, fit.arm, fit.eye_y)

    # 5. Export staging GLB ONLY to scratch/h2_ultra_v3/tessa_face/test_tessa_face.glb!
    staging_glb = STAGING_DIR / "test_tessa_face.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(staging_glb),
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
        export_animations=False,
    )
    glb_stats = _verify_staging_glb(staging_glb)

    # 6. Blender Cycles 4-view portrait + macro QA renders
    _render_cycles_4view_qa(fit.arm, fit.eye_y, STAGING_DIR)

    # 7. Live Godot 4.8 Forward+ Vulkan Hab 2 lighting QA renders
    godot_stats = {}
    if not skip_godot:
        godot_stats = _run_live_godot_hab2_qa(staging_glb, STAGING_DIR)

    summary = {
        "elapsed_sec": round(time.time() - t0, 1),
        "staging_glb": str(staging_glb),
        "glb_stats": glb_stats,
        "textures": {k: v for k, v in tex_report.items() if k != "ultra_config"},
        "godot_hab2_qa": godot_stats,
    }
    (STAGING_DIR / "tessa_face_qa_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\n[ALL DONE] Tessa Face & Hair Master standalone QA finished in {summary['elapsed_sec']}s!")


if __name__ == "__main__":
    main()
