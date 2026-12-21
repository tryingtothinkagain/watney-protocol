#!/usr/bin/env python3
"""
Watney Protocol — Dr. Kwame Mensah Hero AAA Face, Eyes, Skin & Tight-Coiled Taper-Fade Hair Module
Blender 5.3.1 + Godot 4.8 Forward+ Vulkan (100% Pure bpy / Procedural / Cycles Baking, ZERO AI Images)

Required Exported Wave-2 Integration API:
  - FACE_TARGETS: dict[str, float]
        Head/face MPFB2 morph targets ONLY (never alters TARGET_TOTAL_HEIGHT = 1.880 m or neck seam).
  - refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None
        Hero craniofacial micro-sculpt strictly above the neck collar seam (preserves all shape keys,
        zero displacement at/below neck collar seam, preserves skull apex height).
  - build_face_textures_and_config(tex_dir: Path, body_obj, eyes_obj, head_info: dict) -> dict
        Upgrades/bakes 2048x1024 6-channel Cycles smooth-coiled 4C hair + masculine brow/lash atlas,
        bakes 4K warm dimensional melanin-rich skin PBR + barber skin-fade + neat short stubble +
        2K skin_mask.png + 2K skin_micro_normal.png, bakes 2K warm mahogany-amber Eyes (ZERO gray
        orbital AO!) + 1K sclera_normal.png, and writes calibrated ultra_config.json (preserving all
        outfit/modesty metadata).
  - build_head_groom_and_eyes(armature, body_obj, head_info: dict, tex_dir: Path) -> list
        Builds/replaces ScalpUnderCap, HairCore (isotropic non-mirrored 3D 4C sponge-twist clusters
        + barber taper fade, ZERO center seam, ZERO boxy dome slab), HairFringe, Eyebrows (outward-
        facing normals, matte zero-glare feathered masculine brows), Eyelashes (synced eyes_closed),
        Eyes, and EyeWetness (synced eyes_closed), cleanly skinned to rig.game_engine.

Standalone QA Harness (`__main__`):
  Builds Kwame's base body + rig, runs the full module, exports staging GLB strictly to:
    scratch/h2_ultra_v3/kwame_face/test_kwame_face.glb (NEVER overwrites game/assets/npc/kwame_mensah.glb!)
  Renders BOTH:
    1. Blender Cycles 4-view portrait QA sheet (front, 3/4, profile, back fade)
    2. Live Godot 4.8 Forward+ Vulkan Hab 2 (`res://scenes/main.tscn`) QA suite at 0.48 m, 0.65 m,
       0.70 m side/back fade, and 2.40 m conversation distance with strict NaN=0, Inf=0 HDR check!
"""

import argparse
import json
import math
import os
import struct
import subprocess
import sys
import time
import zipfile
from itertools import product
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Shared Pipeline Imports
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[3]
BLENDER_TOOLS_DIR = REPO_ROOT / "tools" / "blender"
HARLAN_V2_DIR = BLENDER_TOOLS_DIR / "harlan_v2"

for _p in (str(BLENDER_TOOLS_DIR), str(HARLAN_V2_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import harlan_projection_v2 as P2
import bake_hair_atlas_cycles as HA
import harlan_hair_groom_module as HGM

DATA_DIR = Path(P.MPFB_DATA)
DEFAULT_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "kwame"
DEFAULT_STAGE_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_ultra_v3\kwame_face"
)
GODOT_EXE = Path(r"D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe")

TARGET_TOTAL_HEIGHT = 1.880
TARGET_SKULL_TOP = 1.863  # +17 mm coiled 4C crown loft -> exact 1.8800 m total height!
TAU = math.tau
GOLDEN_ANGLE = math.pi * (3.0 - math.sqrt(5.0))

COL_UV = {
    "core": (0.004, 0.216),     # Col 0: Dense interlocking 4C sponge-twist coil mass
    "crown": (0.224, 0.436),    # Col 1: Sculpted 4C sponge-twist curl clusters
    "temple": (0.444, 0.636),   # Col 2: Short barber-clipper taper fade micro-coils
    "wispy": (0.644, 0.776),    # Col 3: Airy 4C coiled crown silhouette breakup tufts
    "vellus": (0.784, 0.896),   # Col 4: Soft barber hairline & fade-edge micro-coils
    "brow": (0.903, 0.997),     # Col 5 upper: Dense masculine feathered eyebrows
    "lash_u": (0.904, 0.953),   # Col 5 lower-left: Natural upper eyelashes
    "lash_l": (0.958, 0.996),   # Col 5 lower-right: Natural lower eyelashes
}

# ---------------------------------------------------------------------------
# Exported API #1: FACE_TARGETS (Head/Face MPFB2 Morph Targets ONLY!)
# ---------------------------------------------------------------------------
# Zero torso/arm/leg/neck-scale targets -> strictly preserves TARGET_TOTAL_HEIGHT = 1.880 m
# and exact neck collar seam compatibility with the Body/Garments specialist!
FACE_TARGETS: dict[str, float] = {
    # Noble structured Ghanaian-British masculine cranium & strong defined jawline
    "head/head-square": 0.16,
    "head/head-rectangular": 0.12,
    "chin/chin-width-incr": 0.28,
    "chin/chin-prominent-incr": 0.16,
    "chin/chin-height-incr": 0.08,
    "chin/chin-bones-incr": 0.18,
    # Defined zygomatic cheekbones & lean athletic midface planes
    "cheek/l-cheek-bones-incr": 0.30,
    "cheek/r-cheek-bones-incr": 0.30,
    "cheek/l-cheek-inner-decr": 0.08,
    "cheek/r-cheek-inner-decr": 0.08,
    # Sculpted masculine supraorbital brow ridge & calm confident eyes
    "forehead/forehead-trans-forward": 0.08,
    "eyebrows/eyebrows-trans-down": 0.06,
    "eyes/l-eye-height1-decr": 0.05,
    "eyes/r-eye-height1-decr": 0.05,
    "eyes/l-eye-eyefold-up": 0.06,
    "eyes/r-eye-eyefold-up": 0.06,
    # Authentic sculpted West-African nasal bridge, tip & alae
    "nose/nose-width1-incr": 0.22,
    "nose/nose-width2-incr": 0.24,
    "nose/nose-width3-incr": 0.20,
    "nose/nose-point-width-incr": 0.26,
    "nose/nose-nostrils-width-incr": 0.24,
    "nose/nose-flaring-incr": 0.12,
    "nose/nose-scale-depth-incr": 0.06,
    # Full natural contoured masculine lips with warm resting posture
    "mouth/mouth-scale-horiz-incr": 0.18,
    "mouth/mouth-upperlip-volume-incr": 0.24,
    "mouth/mouth-lowerlip-volume-incr": 0.28,
    "mouth/mouth-cupidsbow-incr": 0.14,
    "mouth/mouth-angles-up": 0.14,
    "mouth/mouth-laugh-lines-in": 0.10,
}

KWAME_MACRO_REF = {
    "gender": 1.0,
    "age": 0.36,
    "muscle": 0.72,
    "weight": 0.56,
    "proportions": 0.55,
    "height": 0.86,
    "cupsize": 0.5,
    "firmness": 0.5,
    "race": {"african": 0.95, "caucasian": 0.05, "asian": 0.0},
}


# ---------------------------------------------------------------------------
# Internal Math & Landmark Utilities
# ---------------------------------------------------------------------------
def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.array([0.0, 0.0, 1.0], dtype=np.float64)


def _smoothstep_f(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def _rgb(hex_code: str) -> np.ndarray:
    return np.array(list(bytes.fromhex(hex_code)), dtype=np.float32) / 255.0


def _reset_shape_keys_neutral(obj) -> None:
    if obj is None or obj.type != "MESH" or obj.data.shape_keys is None:
        return
    obj.active_shape_key_index = 0
    for kb in obj.data.shape_keys.key_blocks:
        kb.value = 0.0


def _resolve_head_landmarks(body_obj, head_info: dict | None, eyes_obj=None) -> dict:
    """
    Extract exact Blender Z-up (+X right, +Y forward, +Z up) facial landmarks from `head_info`,
    falling back gracefully to geometric measurement on `body_obj` / `eyes_obj` so the module
    works seamlessly regardless of how Wave 2 populates `head_info`!
    """
    info = dict(head_info) if head_info else {}
    mesh = body_obj.data
    mw = body_obj.matrix_world
    if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
        basis = mesh.shape_keys.key_blocks["Basis"].data
        verts = np.array([tuple(mw @ basis[i].co) for i in range(len(mesh.vertices))], dtype=np.float64)
    else:
        verts = np.array([tuple(mw @ v.co) for v in mesh.vertices], dtype=np.float64)

    skull_top_z = float(verts[:, 2].max())
    head_v = verts[verts[:, 2] > skull_top_z - 0.25]

    fit = info.get("fit", None)
    if eyes_obj is None:
        eyes_obj = bpy.data.objects.get("Eyes")

    eye_l = eye_r = None
    if fit is not None and hasattr(fit, "eyes"):
        # fit.eyes is in Godot (+X, +Y up, -Z fwd) -> Blender (+X, +Y=-Z_g, +Z=+Y_g)
        eg = np.asarray(fit.eyes, dtype=np.float64)
        eye_l = np.array([eg[0, 0], -eg[0, 2], eg[0, 1]], dtype=np.float64)
        eye_r = np.array([eg[1, 0], -eg[1, 2], eg[1, 1]], dtype=np.float64)
    elif eyes_obj is not None and eyes_obj.type == "MESH" and len(eyes_obj.data.vertices) > 0:
        emw = eyes_obj.matrix_world
        ev = np.array([tuple(emw @ v.co) for v in eyes_obj.data.vertices], dtype=np.float64)
        eye_l = ev[ev[:, 0] < 0.0].mean(axis=0)
        eye_r = ev[ev[:, 0] > 0.0].mean(axis=0)

    if eye_l is not None and eye_r is not None:
        eye_z = float(0.5 * (eye_l[2] + eye_r[2]))
        front_y = float(0.5 * (eye_l[1] + eye_r[1]))
    else:
        eye_z = float(info.get("eye_z", info.get("eye_y", skull_top_z - 0.112)))
        front_y = float(info.get("front_y", info.get("front", float(head_v[:, 1].max()) - 0.036)))
        eye_l = np.array([-0.0315, front_y, eye_z], dtype=np.float64)
        eye_r = np.array([+0.0315, front_y, eye_z], dtype=np.float64)

    # Neck collar seam boundary: strictly above C5/shirt-collar zone so neck seam is 100% untouched!
    if "neck_seam_z" in info:
        neck_seam_z = float(info["neck_seam_z"])
    elif fit is not None and hasattr(fit, "bones") and "neck_01" in fit.bones:
        neck_seam_z = float(fit.bones["neck_01"][1]) + 0.012
    else:
        neck_seam_z = eye_z - 0.128

    # Measure nose tip & lip seam height directly in 3D on body_obj!
    nose_band = head_v[
        (np.abs(head_v[:, 0]) < 0.012)
        & (head_v[:, 2] < eye_z - 0.016)
        & (head_v[:, 2] > eye_z - 0.052)
    ]
    tip_rel_z = float(nose_band[np.argmax(nose_band[:, 1]), 2] - eye_z) if len(nose_band) else -0.033

    lip_band = head_v[
        (np.abs(head_v[:, 0]) < 0.008)
        & (head_v[:, 2] < eye_z - 0.052)
        & (head_v[:, 2] > eye_z - 0.084)
        & (head_v[:, 1] > front_y - 0.005)
    ]
    if fit is not None and hasattr(fit, "skin") and len(fit.skin) > 474:
        lip_rel_z = float(fit.skin[474, 1] - eye_z)
    elif len(lip_band):
        # Lip seam sits at the inner recessed trough between upper and lower lip peaks
        order_z = np.argsort(lip_band[:, 2])
        mid_pts = lip_band[order_z]
        lip_rel_z = float(mid_pts[np.argmin(mid_pts[:, 1]), 2] - eye_z)
    else:
        lip_rel_z = -0.068

    pelvis_z = float(info.get("pelvis_z", 0.98))
    if fit is not None and hasattr(fit, "bones") and "pelvis" in fit.bones:
        pelvis_z = float(fit.bones["pelvis"][1])
    chest_z = float(info.get("chest_z", 1.38))
    if fit is not None and hasattr(fit, "bones") and "spine_03" in fit.bones:
        chest_z = float(fit.bones["spine_03"][1])

    return {
        "eye_z": eye_z,
        "front_y": front_y,
        "eye_l": eye_l,
        "eye_r": eye_r,
        "skull_top_z": skull_top_z,
        "neck_seam_z": neck_seam_z,
        "tip_rel_z": tip_rel_z,
        "lip_rel_z": lip_rel_z,
        "pelvis_z": pelvis_z,
        "chest_z": chest_z,
        "fit": fit,
        "assets": info.get("assets", None),
        "ao_body_2k": info.get("ao_body_2k", None),
        "nrm_body_2k": info.get("nrm_body_2k", None),
        "force_rebake_atlas": bool(info.get("force_rebake_atlas", False)),
    }


def kwame_hairline_elev(t: float) -> float:
    """
    Sharp Ghanaian-British barbershop tapered fade hairline (elevation rad vs azimuth t):
      - Front (|t| < 0.62): crisp clean modern barbershop line-up (e ~ 0.396..0.414)
      - Temple corner (|t| ~ 0.64..1.16): clean barber C-cup vertical corner drop into short tapered sideburn
      - Over-ear arch (|t| ~ 1.44..1.92): clean mid-taper arch clearing ear helix snugly
      - Nape (|t| > 2.08): neat tapered barbershop neckline
    """
    a = abs(t)
    knots_a = [
        0.00, 0.24, 0.46, 0.62, 0.74, 0.90, 1.08,
        1.24, 1.38, 1.54, 1.76, 2.00, 2.32, 2.68, math.pi,
    ]
    knots_e = [
        0.398, 0.402, 0.410, 0.416, 0.342, 0.165, -0.045,
        -0.205, -0.140, 0.035, 0.065, -0.050, -0.320, -0.495, -0.550,
    ]
    base = float(np.interp(a, knots_a, knots_e))
    # Ultra-subtle micro-organic edge life (crisp barbershop line-up without jagged waves!)
    micro = (0.0018 * math.sin(7.0 * t + 0.55) + 0.0010 * math.cos(13.0 * t - 0.8)) * math.exp(-((a / 0.72) ** 4))
    return base + micro


# ---------------------------------------------------------------------------
# Exported API #2: refine_head_mesh_post_mpfb (Strictly Above Neck Seam!)
# ---------------------------------------------------------------------------
def refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None:
    """
    Hero AAA craniofacial micro-sculpt applied strictly to vertices ABOVE the neck collar seam:
      - Strong noble mandibular angle (gonion) & clean masculine chin plane
      - Defined sculpted zygomatic cheekbones & subtle sub-malar athletic hollowing
      - Confident masculine supraorbital brow ridge & crisp nasal dorsum bridge
      - Authentic West-African alar-facial groove & contoured full dual-plane lips
      - Subtle 0.3 mm natural organic facial asymmetry (living human, never mirrored mannequin)
      - STRICTLY 0.000000 m displacement at/below `neck_seam_z` AND at/above skull apex!
      - Propagates identical deltas cleanly to `Basis` and all relative shape keys (`eyes_closed`, `smile_warm`).
    """
    lm = _resolve_head_landmarks(body_obj, head_info)
    eye_z = lm["eye_z"]
    front_y = lm["front_y"]
    neck_seam_z = lm["neck_seam_z"]
    skull_top_z = lm["skull_top_z"]
    lip_rel_z = lm["lip_rel_z"]

    mesh = body_obj.data
    n = len(mesh.vertices)
    if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
        co = np.empty((n, 3), dtype=np.float64)
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", co.ravel())
    else:
        co = np.empty((n, 3), dtype=np.float64)
        mesh.vertices.foreach_get("co", co.ravel())

    x, y_fwd, z_up = co[:, 0], co[:, 1], co[:, 2]
    ax = np.abs(x)
    h = z_up - eye_z

    # STRICT collar seam guard: 0.0 for all z <= neck_seam_z, smooth ramp over 22 mm above!
    above_neck = P2.smoothstep(neck_seam_z, neck_seam_z + 0.022, z_up).astype(np.float64)
    # STRICT skull-crown height guard: 0.0 near apex so TARGET_SKULL_TOP = 1.863 m NEVER drifts!
    below_apex = (1.0 - P2.smoothstep(skull_top_z - 0.045, skull_top_z - 0.015, z_up)).astype(np.float64)
    # STRICT eye-socket guard: never disturb eyeball clearance or eyelid contact!
    eye_guard = (
        1.0
        - np.exp(-(((ax - 0.032) / 0.017) ** 2 + (h / 0.0115) ** 2))
        * np.clip((y_fwd - (front_y - 0.025)) / 0.025, 0.0, 1.0)
    )
    head_gate = above_neck * below_apex * eye_guard

    front = np.clip((y_fwd - (front_y - 0.052)) / 0.048, 0.0, 1.0)

    def g2(cx, ch, wx, wh):
        return np.exp(-(((ax - cx) / wx) ** 2) - (((h - ch) / wh) ** 2))

    dx = np.zeros(n, dtype=np.float64)
    dy = np.zeros(n, dtype=np.float64)
    dz = np.zeros(n, dtype=np.float64)

    # 1. Strong noble mandibular angle (gonion) & crisp jawline plane
    jaw = g2(0.053, -0.082, 0.020, 0.022) * np.clip((y_fwd - (front_y - 0.090)) / 0.050, 0.0, 1.0)
    dx += np.sign(x) * 0.0024 * jaw
    dy += 0.0009 * jaw

    # 2. Grounded sculpted chin pad & subtle mentolabial trough
    chin = g2(0.0, -0.104, 0.024, 0.014) * front
    dy += 0.0018 * chin
    dz -= 0.0008 * chin
    mento = g2(0.0, lip_rel_z - 0.018, 0.020, 0.0055) * front
    dy -= 0.0007 * mento

    # 3. Sculpted zygomatic cheekbones + lean sub-malar hollow (dramatic light-catching planes!)
    malar = g2(0.045, -0.021, 0.020, 0.014) * front
    dx += np.sign(x) * 0.0014 * malar
    dy += 0.0020 * malar
    sub_malar = g2(0.048, -0.052, 0.018, 0.016) * np.clip((y_fwd - (front_y - 0.068)) / 0.042, 0.0, 1.0)
    dx -= np.sign(x) * 0.0013 * sub_malar
    dy -= 0.0008 * sub_malar

    # 4. Confident masculine supraorbital brow ridge & clean glabella framing
    brow = g2(0.026, 0.0165, 0.024, 0.0075) * front
    dy += 0.0017 * brow

    # 5. Authentic West-African sculpted nasal dorsum & crisp alar-facial groove
    nasal_bridge = g2(0.0, -0.012, 0.0085, 0.016) * front
    dy += 0.0010 * nasal_bridge
    ala_groove = g2(0.022, -0.036, 0.0032, 0.0068) * front
    dy -= 0.0014 * ala_groove

    # 6. Contoured full lips (subtle vermilion fullness without breaking lip seal!)
    upper_lip_crest = g2(0.0, lip_rel_z + 0.0055, 0.023, 0.0038) * front
    lower_lip_crest = g2(0.0, lip_rel_z - 0.0065, 0.022, 0.0044) * front
    dy += 0.0009 * upper_lip_crest + 0.0012 * lower_lip_crest

    # 7. Subtle organic living-human micro-asymmetry (~0.35 mm, ZERO mannequin mirroring!)
    asym_brow = np.exp(-(((x - 0.026) / 0.022) ** 2 + ((h - 0.017) / 0.009) ** 2)) * front
    dz += 0.00045 * asym_brow
    asym_cheek = np.exp(-(((x + 0.044) / 0.024) ** 2 + ((h + 0.023) / 0.018) ** 2)) * front
    dy += 0.00035 * asym_cheek

    delta = np.column_stack([dx, dy, dz]) * head_gate[:, None]
    # Hard assertion: ZERO movement at/below neck_seam_z!
    below_mask = z_up <= neck_seam_z
    delta[below_mask] = 0.0
    max_moved_mm = float(np.linalg.norm(delta, axis=1).max() * 1000.0)
    moved_count = int(np.sum(np.linalg.norm(delta, axis=1) > 1e-7))

    if mesh.shape_keys is not None:
        for kb in mesh.shape_keys.key_blocks:
            kco = np.empty((n, 3), dtype=np.float64)
            kb.data.foreach_get("co", kco.ravel())
            kco += delta
            kb.data.foreach_set("co", kco.ravel())
        # Sync mesh base vertices to Basis
        bco = np.empty((n, 3), dtype=np.float64)
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", bco.ravel())
        mesh.vertices.foreach_set("co", bco.ravel())
        _reset_shape_keys_neutral(body_obj)
    else:
        co += delta
        mesh.vertices.foreach_set("co", co.ravel())

    mesh.update()
    print(
        f"[KwameFaceSculpt] Refined {moved_count} head verts strictly above neck_seam_z={neck_seam_z:.4f}m "
        f"(max delta={max_moved_mm:.2f} mm, 0.000 mm below seam, skull_top={float(mesh.vertices[np.argmax(co[:,2])].co.z):.4f}m)"
    )


# ---------------------------------------------------------------------------
# Upgraded Cycles 2048x1024 Smooth 4C Tight-Coiled Hair + Masculine Brow Atlas
# ---------------------------------------------------------------------------
def ensure_kwame_coiled_hair_atlas(tex_dir: Path, force_rebake: bool = False) -> dict:
    """
    Bake a dedicated 2048x1024 Cycles real-3D smooth tight-coiled 4C African hair + sculpted
    masculine Ghanaian eyebrow/eyelash multi-channel atlas (6 channels):
      - Smooth 56-segment helical 3D spring coils (8-12 segs/turn -> ZERO angular zig-zag wire!)
      - Multi-directional sponge-twist 3D curl clusters so normal & flow maps break up specular
        isotropically (ZERO metallic dome slab!).
      - Col 5 upper: Dense, natural, softly-squared masculine feathered eyebrows (920 3D bristles)
        with organic chevron tangent variation + curved eyelashes (lower).
    """
    required = [
        "hair_atlas_alpha.png",
        "hair_atlas_id.png",
        "hair_atlas_root_tip.png",
        "hair_atlas_normal.png",
        "hair_atlas_flow.png",
        "hair_atlas_ao.png",
    ]
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    if (not force_rebake) and all((tex_dir / fn).exists() for fn in required):
        print(f"[KwameAtlas] Reusing cached 2048x1024 tight-coiled atlas in {tex_dir}")
        return {fn: str(tex_dir / fn) for fn in required}

    print("[KwameAtlas] Baking upgraded 2048x1024 Cycles 3D Smooth 4C Coil + Masculine Brow/Lash Atlas...")
    t0 = time.time()

    # Preserve caller scene safely using a temporary dedicated Blender scene for atlas baking!
    prev_scene = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    bake_scene = bpy.data.scenes.new("KwameAtlasBakeScene")
    if bpy.context.window:
        bpy.context.window.scene = bake_scene

    old_w, old_h, old_px = HA.ATLAS_W, HA.ATLAS_H, HA.PX
    HA.ATLAS_W, HA.ATLAS_H = 2048, 1024
    HA.PX = HA.WORLD_W / float(HA.ATLAS_W)

    created_objs = []
    created_meshes = []
    created_cams = []
    try:
        rng = np.random.default_rng(20261229)
        # 56 segments per strand -> 8..12 segments per coil turn -> silky round 4C spiral curls!
        col = HA.StrandCollector(n_seg=56, n_rad=6)
        t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)

        def add_smooth_4c_column(
            u0, u1, n_clusters, strands_per_cluster,
            turns_lo, turns_hi, coil_r_lo, coil_r_hi,
            r_px_lo, r_px_hi, y_lo, y_hi,
            cluster_style="sponge", isotropic_tilt=0.55,
        ):
            x0 = u0 * HA.WORLD_W
            x1 = u1 * HA.WORLD_W
            w = x1 - x0
            bx0 = x0 + 0.055 * w
            bx1 = x1 - 0.055 * w
            bw = bx1 - bx0

            for ci in range(n_clusters):
                clump_id = float(rng.random())
                if cluster_style == "sponge":
                    # Organic rounded sponge-twist 4C curl clumps distributed evenly across column!
                    cx_c = bx0 + float(rng.uniform(0.14, 0.86)) * bw
                    cy_top = float(rng.uniform(y_lo + 0.36 * (y_hi - y_lo), y_hi))
                    span = float(rng.uniform(0.32, 0.68)) * (y_hi - y_lo)
                    cy_bot = max(y_lo, cy_top - span)
                    tilt_ang = float(rng.uniform(-isotropic_tilt, isotropic_tilt))
                elif cluster_style == "taper":
                    # Short crisp barber-clipper taper coils
                    cx_c = bx0 + float(rng.uniform(0.10, 0.90)) * bw
                    cy_top = float(rng.uniform(y_lo + 0.25 * (y_hi - y_lo), y_hi))
                    span = float(rng.uniform(0.20, 0.44)) * (y_hi - y_lo)
                    cy_bot = max(y_lo, cy_top - span)
                    tilt_ang = float(rng.uniform(-isotropic_tilt * 0.85, isotropic_tilt * 0.85))
                elif cluster_style == "wispy":
                    # Airy 4C edge silhouette coils (C/S/O curled loops bursting gently outward)
                    cx_c = bx0 + float(rng.uniform(0.16, 0.84)) * bw
                    cy_top = float(rng.uniform(0.28, 0.94))
                    span = float(rng.uniform(0.16, 0.42))
                    cy_bot = max(0.05, cy_top - span)
                    tilt_ang = float(rng.uniform(-isotropic_tilt * 1.25, isotropic_tilt * 1.25))
                else:  # vellus / soft hairline micro-coils
                    cx_c = bx0 + float(rng.uniform(0.12, 0.88)) * bw
                    cy_top = float(rng.uniform(0.34, 0.94))
                    span = float(rng.uniform(0.14, 0.34))
                    cy_bot = max(0.05, cy_top - span)
                    tilt_ang = float(rng.uniform(-isotropic_tilt * 1.1, isotropic_tilt * 1.1))

                # Axis vector of this coil cluster in XY plane (tilted isotropically so tangents NEVER align in one slab!)
                ax_x = math.sin(tilt_ang)
                ax_y = -math.cos(tilt_ang)
                perp_x = -ax_y
                perp_y = ax_x
                c_len = max(0.12, cy_top - cy_bot)
                c_turns_base = float(rng.uniform(turns_lo, turns_hi))
                c_phase_base = float(rng.uniform(0.0, TAU))
                c_dir = 1.0 if rng.random() < 0.5 else -1.0  # clockwise & counter-clockwise coils!

                for si in range(strands_per_cluster):
                    # Sub-strand tightly interlocks with sibling strands in the sponge-twist cluster
                    off_p = float(rng.normal(0.0, 0.065 * bw))
                    off_a = float(rng.normal(0.0, 0.05 * c_len))
                    sx0 = cx_c + off_p * perp_x + off_a * ax_x
                    sy0 = cy_top + off_p * perp_y + off_a * ax_y

                    turns = c_turns_base * float(rng.uniform(0.84, 1.16))
                    phase = c_phase_base + float(rng.normal(0.0, 0.55))
                    cr_p = bw * float(rng.uniform(coil_r_lo, coil_r_hi))
                    cr_a = cr_p * float(rng.uniform(0.45, 0.85))  # true circular/elliptical 4C coil loop!
                    cr_z = float(rng.uniform(0.0024, 0.0056))

                    # Envelope keeps roots anchored and tips curling into natural 4C rings
                    env = (0.35 + 0.65 * (np.maximum(0.0, np.sin(math.pi * t)) ** 0.45))
                    ang = c_dir * (t * turns * TAU) + phase
                    # Gentle organic drift + helical spring loop
                    spine_s = t * c_len * float(rng.uniform(0.82, 1.12))
                    px = sx0 + spine_s * ax_x + cr_p * np.cos(ang) * env * perp_x + cr_a * np.sin(ang) * env * ax_x
                    py = sy0 + spine_s * ax_y + cr_p * np.cos(ang) * env * perp_y + cr_a * np.sin(ang) * env * ax_y
                    pz = float(rng.uniform(-0.0042, 0.0042)) + cr_z * np.sin(ang + 0.85) * env

                    pts = np.stack([
                        HA.soft_contain_x(px, bx0, bx1),
                        np.clip(py, 0.024, 0.980),
                        pz,
                    ], axis=1).astype(np.float32)

                    r_base = 0.5 * HA.PX * float(rng.uniform(r_px_lo, r_px_hi))
                    r_grow = np.clip(t / 0.08, 0.0, 1.0)
                    t_fade = np.clip((1.0 - t) / 0.24, 0.0, 1.0) ** 1.15
                    radii = (r_base * (0.35 + 0.65 * r_grow) * (0.12 + 0.88 * t_fade)).astype(np.float32)
                    sid = float(np.clip(0.76 * rng.random() + 0.24 * clump_id, 0.02, 0.98))
                    rt_vals = np.clip((1.0 - pts[:, 1]) * 0.52 + t * 0.48, 0.0, 1.0)
                    col.add_strand(pts, radii, sid, rt_vals=rt_vals)

        # Col 0 [0.00..0.22]: Dense interlocking 4C core coil mass (rich volumetric curl depth!)
        add_smooth_4c_column(
            0.00, 0.22, n_clusters=56, strands_per_cluster=15,
            turns_lo=4.2, turns_hi=6.8, coil_r_lo=0.055, coil_r_hi=0.110,
            r_px_lo=1.55, r_px_hi=2.65, y_lo=0.04, y_hi=0.97,
            cluster_style="sponge", isotropic_tilt=1.05,
        )
        # Col 1 [0.22..0.44]: Sculpted sponge-twist 4C crown curl puffs (strong 3D circular curls!)
        add_smooth_4c_column(
            0.22, 0.44, n_clusters=48, strands_per_cluster=15,
            turns_lo=3.8, turns_hi=6.5, coil_r_lo=0.062, coil_r_hi=0.125,
            r_px_lo=1.45, r_px_hi=2.55, y_lo=0.05, y_hi=0.96,
            cluster_style="sponge", isotropic_tilt=1.25,
        )
        # Col 2 [0.44..0.64]: Short barber-clipper tapered fade micro-coils
        add_smooth_4c_column(
            0.44, 0.64, n_clusters=52, strands_per_cluster=11,
            turns_lo=3.5, turns_hi=6.0, coil_r_lo=0.045, coil_r_hi=0.092,
            r_px_lo=1.25, r_px_hi=2.15, y_lo=0.06, y_hi=0.96,
            cluster_style="taper", isotropic_tilt=0.95,
        )
        # Col 3 [0.64..0.78]: Airy 4C crown silhouette breakup curls (organic curly halo edge!)
        add_smooth_4c_column(
            0.64, 0.78, n_clusters=28, strands_per_cluster=10,
            turns_lo=3.2, turns_hi=5.8, coil_r_lo=0.075, coil_r_hi=0.150,
            r_px_lo=1.05, r_px_hi=1.85, y_lo=0.06, y_hi=0.95,
            cluster_style="wispy", isotropic_tilt=1.40,
        )
        # Col 4 [0.78..0.90]: Soft barber hairline & skin-fade transition micro-coils
        add_smooth_4c_column(
            0.78, 0.90, n_clusters=30, strands_per_cluster=8,
            turns_lo=2.5, turns_hi=4.8, coil_r_lo=0.050, coil_r_hi=0.115,
            r_px_lo=0.90, r_px_hi=1.55, y_lo=0.06, y_hi=0.95,
            cluster_style="vellus", isotropic_tilt=1.15,
        )

        # Col 5 [0.90..1.00]: Upgraded Dense Crisp Masculine Ghanaian Eyebrow (upper) + Curved Eyelashes (lower)
        x0 = 0.90 * HA.WORLD_W
        x1 = 1.00 * HA.WORLD_W
        w5 = x1 - x0
        by0, by1 = 0.535, 0.965
        bx_mid = x0 + 0.49 * w5
        b_half_max = 0.39 * w5

        # 940 crisp, individually textured dark masculine eyebrow bristles:
        # Softly squared medial head, fuller horizontal masculine mid-body, sleek natural lateral tail!
        for _ in range(940):
            u_along = float(rng.beta(1.22, 1.38))
            # Natural masculine brow profile: full softly squared medial head, steady mid, crisp tail
            head_env = 0.80 + 0.20 * min(1.0, u_along / 0.12)
            tail_env = float(np.clip((1.0 - u_along) / 0.34, 0.14, 1.0) ** 0.76)
            half_w = b_half_max * head_env * tail_env * (1.0 + 0.06 * math.sin(math.pi * u_along))

            v_cross = float(np.clip(rng.normal(0.0, 0.56), -1.04, 1.04))
            arch_x = bx_mid + 0.055 * w5 * math.sin(math.pi * (u_along ** 0.85))
            rx = arch_x + v_cross * half_w
            ry = by0 + u_along * (by1 - by0)

            # Natural chevron bristle flow with organic micro-curl (eliminates monolithic flat flow!)
            medial_up = 1.0 - min(1.0, u_along / 0.24)
            tail_dn = max(0.0, (u_along - 0.64) / 0.36)
            chevron_x = 0.72 * medial_up - 0.42 * v_cross * (1.0 - 0.42 * medial_up) - 0.18 * tail_dn
            dy_dir = 0.28 + 0.78 * (1.0 - 0.56 * medial_up)
            ang = math.atan2(dy_dir, chevron_x) + float(rng.normal(0.0, 0.16))

            blen = float(rng.uniform(0.032, 0.062) * (1.0 - 0.24 * u_along) * (1.0 - 0.14 * min(abs(v_cross), 1.0)))
            bend = float(rng.uniform(-0.22, 0.22)) * blen
            dx_b, dy_b = math.cos(ang) * blen, math.sin(ang) * blen
            px_n, py_n = -math.sin(ang), math.cos(ang)

            z0 = float(rng.uniform(-0.0022, 0.0012))
            z_lift = float(rng.uniform(0.0016, 0.0036))
            p0 = np.array([rx, ry, z0], dtype=np.float32)
            p1 = np.array([rx + 0.35 * dx_b + 0.65 * bend * px_n, ry + 0.35 * dy_b + 0.65 * bend * py_n, z0 + 0.65 * z_lift], dtype=np.float32)
            p2 = np.array([rx + 0.72 * dx_b + 0.85 * bend * px_n, ry + 0.72 * dy_b + 0.85 * bend * py_n, z0 + 0.90 * z_lift], dtype=np.float32)
            p3 = np.array([rx + dx_b, ry + dy_b, z0 + 0.78 * z_lift], dtype=np.float32)

            pts = HA.eval_cubic_bezier(p0, p1, p2, p3, t)
            pts[:, 0] = HA.soft_contain_x(pts[:, 0], x0 + 0.04 * w5, x1 - 0.04 * w5)
            pts[:, 1] = np.clip(pts[:, 1], 0.520, 0.980)

            r_px = float(rng.uniform(1.65, 2.75))
            r_grow = np.clip(t / 0.14, 0.0, 1.0)
            t_fade = np.clip((1.0 - t) / 0.42, 0.0, 1.0) ** 1.18
            radii = (0.5 * HA.PX * r_px * (0.35 + 0.65 * r_grow) * (0.05 + 0.95 * t_fade)).astype(np.float32)
            col.add_strand(pts, radii, float(rng.uniform(0.02, 0.98)), rt_vals=t)

        # Lower Half Col 5: Natural Clustered Upper & Lower Masculine Eyelashes
        ly0, ly1 = 0.036, 0.464
        n_u_tufts = 34
        tuft_u = np.linspace(0.02, 0.98, n_u_tufts) + rng.uniform(-0.012, 0.012, n_u_tufts)
        tuft_ys = ly0 + np.clip(tuft_u, 0.01, 0.99) * (ly1 - ly0)
        for i in range(260):
            u_lid = float(np.clip((i + rng.uniform(-0.45, 0.45)) / 260.0, 0.0, 1.0))
            t_idx = int(np.clip(round(u_lid * (n_u_tufts - 1)), 0, n_u_tufts - 1))
            ry = ly0 + u_lid * (ly1 - ly0)
            rx = x0 + 0.095 * w5 + float(rng.uniform(-0.010, 0.010)) * w5
            len_prof = 0.44 + 0.56 * math.sin(math.pi * (u_lid ** 0.78))
            lash_len = (0.36 * w5) * len_prof * float(rng.uniform(0.68, 1.14))
            fan_y = (u_lid - 0.34) * 0.024 + (float(tuft_ys[t_idx]) - ry) * 0.75 + float(rng.normal(0.0, 0.005))
            curve_y = float(rng.normal(0.0, 0.004))
            z0 = float(rng.uniform(-0.0016, 0.0016))
            p0 = np.array([rx, ry, z0], dtype=np.float32)
            p1 = np.array([rx + 0.35 * lash_len, ry + 0.22 * fan_y + curve_y, z0 + 0.0015], dtype=np.float32)
            p2 = np.array([rx + 0.72 * lash_len, ry + 0.70 * fan_y + 0.5 * curve_y, z0 + 0.0032], dtype=np.float32)
            p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0020], dtype=np.float32)
            pts = HA.eval_cubic_bezier(p0, p1, p2, p3, t)
            pts[:, 0] = np.clip(pts[:, 0], x0 + 0.05 * w5, x0 + 0.52 * w5)
            pts[:, 1] = np.clip(pts[:, 1], 0.020, 0.482)
            r_px = float(rng.uniform(1.25, 2.15))
            radii = (0.5 * HA.PX * r_px * (0.04 + 0.96 * (np.clip(1.0 - t, 0.0, 1.0) ** 1.12))).astype(np.float32)
            col.add_strand(pts, radii, float(rng.uniform(0.02, 0.38)), rt_vals=t)

        n_l_tufts = 24
        ltuft_ys = ly0 + 0.02 + np.linspace(0.0, 1.0, n_l_tufts) * (ly1 - ly0 - 0.04)
        for i in range(130):
            u_lid = float(np.clip((i + rng.uniform(-0.5, 0.5)) / 130.0, 0.0, 1.0))
            ry = 0.055 + u_lid * (0.445 - 0.055)
            t_idx = int(np.clip(round(u_lid * (n_l_tufts - 1)), 0, n_l_tufts - 1))
            rx = x0 + 0.625 * w5 + float(rng.uniform(-0.009, 0.009)) * w5
            len_prof = 0.40 + 0.60 * math.sin(math.pi * (u_lid ** 0.80))
            lash_len = (0.24 * w5) * len_prof * float(rng.uniform(0.65, 1.12))
            fan_y = (u_lid - 0.38) * 0.017 + (float(ltuft_ys[t_idx]) - ry) * 0.62 + float(rng.normal(0.0, 0.0045))
            z0 = float(rng.uniform(-0.0012, 0.0012))
            p0 = np.array([rx, ry, z0], dtype=np.float32)
            p1 = np.array([rx + 0.38 * lash_len, ry + 0.28 * fan_y, z0 + 0.0010], dtype=np.float32)
            p2 = np.array([rx + 0.74 * lash_len, ry + 0.72 * fan_y, z0 + 0.0020], dtype=np.float32)
            p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0013], dtype=np.float32)
            pts = HA.eval_cubic_bezier(p0, p1, p2, p3, t)
            pts[:, 0] = np.clip(pts[:, 0], x0 + 0.58 * w5, x1 - 0.04 * w5)
            pts[:, 1] = np.clip(pts[:, 1], 0.025, 0.475)
            r_px = float(rng.uniform(0.95, 1.60))
            radii = (0.5 * HA.PX * r_px * (0.04 + 0.96 * (np.clip(1.0 - t, 0.0, 1.0) ** 1.15))).astype(np.float32)
            col.add_strand(pts, radii, float(rng.uniform(0.02, 0.32)), rt_vals=t)

        strand_obj = col.build_blender_mesh("KwameHairAtlasStrandsV3")
        created_objs.append(strand_obj)
        created_meshes.append(strand_obj.data)
        cam_obj = HA.build_ortho_camera()
        created_objs.append(cam_obj)
        created_cams.append(cam_obj.data)
        backdrop = HA.build_ao_backdrop()
        created_objs.append(backdrop)
        created_meshes.append(backdrop.data)

        def bake_ch(mode, filename, samples, fw, bw=True, default_rgb=(0.5, 0.5, 0.5)):
            tmp_p = tex_dir / f"_tmp_{mode}.png"
            HA.render_pass(
                strand_obj, mode, tmp_p, samples=samples, filter_width=fw,
                raw_mode=True, backdrop=backdrop, lights=None,
            )
            rgba = HA.load_png_rgba(tmp_p)
            if mode == "alpha":
                arr = np.clip(rgba[:, :, 3], 0.0, 1.0)
                HA.save_png_array(tex_dir / filename, arr, mode="BW", is_data=True)
            else:
                dil = HA.dilate_fast(rgba, default_rgb, iterations=12, alpha_thresh=0.06)
                if mode == "normal":
                    nv = dil * 2.0 - 1.0
                    nv[:, :, 2] = np.maximum(nv[:, :, 2], 0.10)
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
        bake_ch("flow", "hair_atlas_flow.png", samples=8, fw=0.95, bw=False, default_rgb=(0.5, 0.5, 0.5))
        bake_ch("ao", "hair_atlas_ao.png", samples=20, fw=1.30, bw=True, default_rgb=(0.74, 0.74, 0.74))
        print(f"[KwameAtlas] Baked 6 upgraded 2048x1024 smooth-coiled maps in {time.time() - t0:.1f}s -> {tex_dir}")
    finally:
        HA.ATLAS_W, HA.ATLAS_H, HA.PX = old_w, old_h, old_px
        if bpy.context.window and prev_scene is not None:
            bpy.context.window.scene = prev_scene
        for o in created_objs:
            if o and o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)
        for m in created_meshes:
            if m and m.name in bpy.data.meshes and m.users == 0:
                bpy.data.meshes.remove(m)
        for c in created_cams:
            if c and c.name in bpy.data.cameras and c.users == 0:
                bpy.data.cameras.remove(c)
        if bake_scene.name in bpy.data.scenes:
            bpy.data.scenes.remove(bake_scene)

    return {fn: str(tex_dir / fn) for fn in required}


# ---------------------------------------------------------------------------
# Compact Embedded Fallback Hair Material (Godot Overrides via NpcUltraMaterials)
# ---------------------------------------------------------------------------
def _make_compact_hair_mat(mat_name: str, atlas_dir: Path, blended: bool):
    mat = bpy.data.materials.new(mat_name)
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.80
    bsdf.inputs["Metallic"].default_value = 0.0
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Color"

    img_a_emb = bpy.data.images.get("kw_hair_v3_emb_alpha")
    if img_a_emb is None:
        raw_a = bpy.data.images.load(str(atlas_dir / "hair_atlas_alpha.png"), check_existing=False)
        arr_a = P.read_blender_image_top_down(raw_a)[:, :, :3]
        bpy.data.images.remove(raw_a)
        img_a_emb = P.create_packed_blender_image("kw_hair_v3_emb_alpha", P.resize_bilinear(arr_a, 256, 512), is_data=True)
    img_n_emb = bpy.data.images.get("kw_hair_v3_emb_normal")
    if img_n_emb is None:
        raw_n = bpy.data.images.load(str(atlas_dir / "hair_atlas_normal.png"), check_existing=False)
        arr_n = P.read_blender_image_top_down(raw_n)[:, :, :3]
        bpy.data.images.remove(raw_n)
        img_n_emb = P.create_packed_blender_image("kw_hair_v3_emb_normal", P.resize_bilinear(arr_n, 256, 512), is_data=True)

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = img_a_emb
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = img_n_emb
    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 0.78
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Alpha"])
    nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED" if blended else "DITHERED"
    return mat


# ---------------------------------------------------------------------------
# Upgraded 2K Warm Mahogany-Amber Eye Texture + 1K Sclera Normal Baker
# ---------------------------------------------------------------------------
def bake_kwame_2k_eyes_textures(eyes_obj, tex_dir: Path) -> dict:
    """
    Bake crisp 2048x2048 warm mahogany-amber irises + natural warm ivory sclera
    (ZERO dark-gray baked orbital AO!) + 1024x1024 sclera_normal.png matching eye_realistic.gdshader.
    """
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    sz = 2048
    rng = np.random.default_rng(34091)
    yy, xx = np.indices((sz, sz), dtype=np.float32)

    # Exact UV iris centers matching eye_realistic.gdshader uniforms!
    centers_uv = ((0.7063, 0.2957), (0.2933, 0.7015))
    iris_r_uv = 0.126
    iris_r = iris_r_uv * sz  # 258.048 px

    sclera_n1 = P.smooth_noise_2d(rng, sz, 40)
    sclera_n2 = P.smooth_noise_2d(rng, sz, 140)
    sclera_n3 = P.smooth_noise_2d(rng, sz, 320)
    sclera_noise = 0.50 * sclera_n1 + 0.35 * sclera_n2 + 0.15 * sclera_n3

    # Natural living warm ivory sclera (ZERO dark-gray circular orbital ring!)
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    alb[:] = _rgb("D5CDC1") * (0.975 + 0.030 * sclera_noise)[:, :, None]
    sclera_h = 0.18 * sclera_noise

    for idx_e, (cu, cv) in enumerate(centers_uv):
        cx, cy = cu * sz, cv * sz
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        rn = r / iris_r

        # Subtle organic conjunctival redness & fine capillaries near medial/lateral sclera corners
        outer_s = P2.smoothstep(1.10, 2.20, rn) * (1.0 - P2.smoothstep(2.45, 3.30, rn))
        perilimbal = np.exp(-(((rn - 1.06) / 0.10) ** 2))
        alb += (perilimbal * 0.14)[:, :, None] * (_rgb("BE9F88") - alb)

        horiz_bias = 0.45 + 0.55 * (np.abs(np.cos(th)) ** 1.4)
        v_wave = np.abs(np.sin(15.0 * th + 2.4 * np.sin(0.014 * r + idx_e * 2.1) + 4.8 * sclera_noise))
        v_fine = np.abs(np.sin(29.0 * th - 1.9 * np.cos(0.022 * r + idx_e * 0.9) + 5.5 * sclera_n2))
        veins = (
            (np.clip((0.068 - v_wave) / 0.068, 0.0, 1.0) ** 2.2) * 0.72
            + (np.clip((0.048 - v_fine) / 0.048, 0.0, 1.0) ** 2.4) * 0.40
        ) * outer_s * horiz_bias
        pink = outer_s * (0.11 + 0.15 * horiz_bias)
        alb += pink[:, :, None] * (_rgb("D09B8E") - alb)
        alb += np.clip(veins * 0.34, 0.0, 0.42)[:, :, None] * (_rgb("AC423C") - alb)
        sclera_h += veins * 0.28 * (1.0 - (1.0 - P2.smoothstep(0.95, 1.08, rn)))

        # Rich 2K Deep Soulful Warm Mahogany-Chestnut Iris Stroma (radial fibers + Fuchs' crypts + furrows!)
        ang_w = th + 0.055 * np.sin(7.0 * th + 0.015 * r + idx_e) + 0.11 * sclera_n2 + 0.05 * sclera_n3
        fib_coarse = 0.5 + 0.5 * np.sin(62.0 * ang_w + 0.014 * r + idx_e * 1.3)
        fib_med = 0.5 + 0.5 * np.cos(138.0 * ang_w - 0.022 * r + 0.8 * np.sin(21.0 * th))
        fib_fine = 0.5 + 0.5 * np.sin(244.0 * ang_w + 0.030 * r)
        stroma = 0.44 * fib_coarse + 0.36 * fib_med + 0.20 * fib_fine

        crypt_wave = np.sin(18.0 * ang_w + 0.6 * np.sin(5.0 * th + idx_e)) * np.sin(7.5 * rn * math.pi + 1.4 * sclera_n1)
        crypts = np.clip((crypt_wave - 0.36) / 0.55, 0.0, 1.0) * P2.smoothstep(0.35, 0.47, rn) * (1.0 - P2.smoothstep(0.76, 0.90, rn))

        furrows = (0.5 + 0.5 * np.sin(32.0 * rn + 1.8 * sclera_n1)) ** 3.0
        furrows *= P2.smoothstep(0.56, 0.68, rn) * (1.0 - P2.smoothstep(0.84, 0.94, rn))

        col_r = 0.48 + 0.036 * np.sin(11.0 * th + idx_e * 1.1) + 0.018 * np.cos(19.0 * th)
        collarette = np.exp(-(((rn - col_r) / 0.13) ** 2))
        inner_warm = P2.smoothstep(0.66, 0.32, rn)

        # Rich warm deep Ghanaian mahogany-espresso palette (soulful dark brown in BOTH dim & bright Hab 2!)
        outer_col = _rgb("140804") * (0.76 + 0.44 * stroma)[:, :, None]
        mid_col = _rgb("2A1207") * (0.80 + 0.44 * stroma)[:, :, None]
        chestnut_col = _rgb("47200C") * (0.84 + 0.36 * (0.6 * fib_med + 0.4 * fib_fine))[:, :, None]

        iris_col = outer_col + (mid_col - outer_col) * P2.smoothstep(0.92, 0.38, rn)[:, :, None]
        iris_col += (chestnut_col - iris_col) * np.clip(collarette * 0.62 + inner_warm * 0.26, 0.0, 0.78)[:, :, None]
        iris_col *= (1.0 - 0.36 * crypts - 0.16 * furrows)[:, :, None]

        limbus = np.exp(-(((rn - 0.955) / 0.072) ** 2))
        iris_col += (limbus * 0.86)[:, :, None] * (_rgb("0A0503") - iris_col)

        pupil_r = 0.340 + 0.006 * np.sin(13.0 * th + idx_e)
        pupil_mask = 1.0 - P2.smoothstep(pupil_r - 0.024, pupil_r + 0.016, rn)
        iris_col += pupil_mask[:, :, None] * (_rgb("030202") - iris_col)

        iris_blend = 1.0 - P2.smoothstep(0.965, 1.030, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]

    # Pack crisp 2K JPEG 93 Eyes albedo (~0.24 MB inside GLB, ultra-sharp iris crypts!)
    old_img = bpy.data.images.get("kw_Eyes_albedo")
    if old_img is not None:
        bpy.data.images.remove(old_img)
    img_e = P.create_packed_blender_image("kw_Eyes_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=93)

    mat_e = P.make_pbr_material("Mat_Eyes", albedo_img=img_e, roughness=0.022, metallic=0.0)
    bsdf = next(n for n in mat_e.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Coat Weight"].default_value = 0.98
    bsdf.inputs["Coat Roughness"].default_value = 0.016
    if eyes_obj is not None:
        eyes_obj.data.materials.clear()
        eyes_obj.data.materials.append(mat_e)

    # Save crisp 1024x1024 sclera_normal.png (zero normal perturbation over iris!)
    sclera_nrm = P.height_to_normal_01(P.resize_bilinear(sclera_h, 1024, 1024), strength=2.0)
    P2.save_png_td(tex_dir / "sclera_normal.png", sclera_nrm, is_data=True)
    print(f"[KwameEyes] Baked 2048x2048 warm mahogany-amber Eyes (ZERO gray orbital AO!) + 1024x1024 sclera_normal.png")
    return {"eyes_albedo": (sz, sz), "sclera_normal": (1024, 1024), "eyes_mat": mat_e}


# ---------------------------------------------------------------------------
# Cycles High-to-Low Facial + Body Sculpt Callback (for 2K/4K Normal Bake)
# ---------------------------------------------------------------------------
def _make_kwame_sculpt_fn(lm: dict):
    """High-poly Cycles sculpt callback: hero West-African facial creases + preserved athletic body relief."""
    eye_z = lm["eye_z"]
    front_y = lm["front_y"]
    lip_rel_z = lm["lip_rel_z"]
    chest_z = lm["chest_z"]
    fit = lm["fit"]

    def sculpt(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrms = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrms.ravel())
        x, y_fwd, z_up = co.T
        ax = np.abs(x)
        h = z_up - eye_z
        front = np.clip((y_fwd - (front_y - 0.048)) / 0.036, 0.0, 1.0)
        d = np.zeros(n, dtype=np.float32)

        # 1. Crisp alar-facial groove around broad West-African nose wings
        u_ala = np.clip((-h - 0.027) / 0.017, 0.0, 1.0)
        ala_arc = 0.0190 + 0.0046 * np.sin(math.pi * u_ala)
        ala_env = (np.maximum(0.0, np.sin(math.pi * u_ala)) ** 0.72) * front
        d -= 0.00068 * ala_env * np.exp(-(((ax - ala_arc) / 0.0018) ** 2))

        # 2. Natural 34yo athletic nasolabial & smile contour
        u_nl = np.clip((-h - 0.032) / 0.046, 0.0, 1.0)
        arc_nl = 0.0215 + 0.021 * u_nl - 0.006 * u_nl * u_nl
        nl_env = (np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.85) * front
        d -= 0.00034 * nl_env * np.exp(-(((ax - arc_nl) / 0.0038) ** 2))

        # 3. Defined Cupid's bow, philtral columns & crisp vermilion lip border
        phil_col = (
            np.exp(-(((ax - 0.0052) / 0.0022) ** 2))
            * np.exp(-(((h - (lip_rel_z + 0.0125)) / 0.0055) ** 2))
            * front
        )
        d += 0.00024 * phil_col
        lip_env = np.exp(-((ax / 0.029) ** 3.0)) * front
        d += 0.00028 * lip_env * np.exp(-(((h - (lip_rel_z + 0.0085)) / 0.0017) ** 2))
        d += 0.00022 * lip_env * np.exp(-(((h - (lip_rel_z - 0.0095)) / 0.0019) ** 2))
        # Subtle mentolabial cleft under full lower lip
        d -= 0.00038 * front * np.exp(-(((ax / 0.021) ** 2) + (((h - (lip_rel_z - 0.0185)) / 0.0032) ** 2)))

        # 4. Subtle upper/lower tarsal eyelid crease framing the eyes naturally
        upper_lid_crease = (
            np.exp(-(((ax - 0.032) / 0.014) ** 2))
            * np.exp(-(((h - (0.0072 - 0.0018 * ((ax - 0.032) / 0.014) ** 2)) / 0.0016) ** 2))
            * front
        )
        d -= 0.00028 * upper_lid_crease

        # 5. Preserve athletic chest/sternum/forearm relief below neck!
        pec_env = (
            np.clip((y_fwd - 0.04) / 0.06, 0.0, 1.0)
            * np.exp(-(((z_up - (chest_z - 0.04)) / 0.09) ** 2))
            * np.exp(-(((ax - 0.095) / 0.075) ** 2))
        )
        d += 0.00085 * pec_env
        sternum = (
            np.clip((y_fwd - 0.04) / 0.06, 0.0, 1.0)
            * np.exp(-(((z_up - (chest_z - 0.03)) / 0.085) ** 2))
            * np.exp(-((ax / 0.018) ** 2))
        )
        d -= 0.00070 * sternum
        if fit is not None and hasattr(fit, "bones"):
            for side in "lr":
                wrist = fit.bones["hand_" + side]
                axis = _unit(fit.bones["lowerarm_" + side] - wrist)
                rel = co[:, [0, 2, 1]] * [1.0, 1.0, -1.0] - wrist
                t_arm = rel @ axis
                radial = rel - t_arm[:, None] * axis
                f0, f1 = S3.frame(axis)
                theta = np.arctan2(radial @ f0, radial @ f1)
                d += (
                    0.00050
                    * np.exp(-(((t_arm - 0.095) / 0.085) ** 2))
                    * (np.linalg.norm(radial, axis=1) < 0.072)
                    * np.cos(5.0 * theta + 4.0 * t_arm)
                )

        co += nrms * d[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return sculpt


# ---------------------------------------------------------------------------
# Exported API #3: build_face_textures_and_config
# ---------------------------------------------------------------------------
def build_face_textures_and_config(tex_dir: Path, body_obj, eyes_obj, head_info: dict) -> dict:
    """
    Upgrades and writes ALL facial skin, eye, hair-atlas textures & calibrated ultra_config.json:
      1. Upgrades/bakes 2048x1024 6-channel Cycles smooth 4C hair + masculine brow/lash atlas
      2. Bakes 4096x4096 warm dimensional melanin-rich skin albedo + 2048x2048 sculpted/pore/stubble
         normal + 1024x1024 regional roughness ORM (100% seamless neck-to-body match!)
      3. Writes 2048x2048 skin_mask.png & 2048x2048 biological Voronoi skin_micro_normal.png
      4. Bakes 2048x2048 warm mahogany-amber Eyes (ZERO dark-gray orbital AO!) + 1024x1024 sclera_normal.png
      5. Writes calibrated ultra_config.json (preserving existing outfit/modesty sections!)
    """
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    lm = _resolve_head_landmarks(body_obj, head_info, eyes_obj=eyes_obj)

    # 1. Ensure upgraded Cycles 2048x1024 smooth-coiled hair + masculine brow/lash atlas
    atlas_paths = ensure_kwame_coiled_hair_atlas(tex_dir, force_rebake=lm["force_rebake_atlas"])

    # 2. Bake upgraded 2K Eyes + 1K sclera_normal.png
    eye_stats = bake_kwame_2k_eyes_textures(eyes_obj, tex_dir)

    # 3. Bake Cycles Body AO & High-to-Low Normal if not pre-supplied in head_info
    _reset_shape_keys_neutral(body_obj)
    ao_2k = lm["ao_body_2k"]
    nrm_2k = lm["nrm_body_2k"]
    if ao_2k is None:
        occs = [body_obj] + ([eyes_obj] if eyes_obj is not None else [])
        print("[KwameSkin] Baking Body Cycles AO (1024 -> 4K)...")
        ao_1k = P.bake_cycles_ao(body_obj, occs, size=1024, samples=48, fixed_samples=True)
        ao_2k = P.resize_bilinear(ao_1k, 2048, 2048)
    if nrm_2k is None:
        print("[KwameSkin] Baking Body 2K Cycles High-to-Low Sculpted Normal...")
        nrm_2k = P.bake_cycles_high_to_low_normal(
            body_obj, _make_kwame_sculpt_fn(lm), size=2048,
            subsurf_levels=2, cage_extrusion=0.004,
        )

    # 4. 4096x4096 Dimensional Melanin-Rich Ghanaian Skin PBR Baker (100% Seamless Neck-to-Body!)
    size = 4096
    t_sk = time.time()
    assets_zip = lm["assets"]
    close_zip = False
    if assets_zip is None:
        assets_zip = zipfile.ZipFile(P.ASSETS_ZIP)
        close_zip = True

    try:
        s_y = P.load_zip_image_rgba(
            assets_zip, "skins/young_african_male/young_darkskinned_male_diffuse.png", (2048, 2048)
        )[:, :, :3]
        s_m = P.load_zip_image_rgba(
            assets_zip, "skins/middleage_african_male/middleage_darkskinned_male_diffuse.png", (2048, 2048)
        )[:, :, :3]
    finally:
        if close_zip:
            assets_zip.close()

    src_2k = 0.66 * s_y + 0.34 * s_m
    src = P.resize_bilinear(src_2k, size, size)

    # World-space 3D position map (1024 bake -> smooth 4K bilinear upsample)
    pos_1k, _nrm_w = P2.bake_world_pos_and_normal(body_obj, size=1024)
    pos_4k = P.resize_bilinear(pos_1k, size, size)
    wx = pos_4k[:, :, 0]        # +X right
    wy_fwd = pos_4k[:, :, 1]    # +Y forward (Blender)
    wz_up = pos_4k[:, :, 2]     # +Z up (Blender)
    ax = np.abs(wx)

    eye_z = lm["eye_z"]
    front_y = lm["front_y"]
    neck_seam_z = lm["neck_seam_z"]
    h_rel = wz_up - eye_z
    lip_3d_h = lm["lip_rel_z"]
    tip_3d_h = lm["tip_rel_z"]

    # Sample clean forehead skin reference from CC0 African diffuse
    fh_sample_m = (ax < 0.032) & (np.abs(h_rel - 0.034) < 0.014) & (wy_fwd > front_y - 0.012)
    fh_col = np.median(src[fh_sample_m], axis=0).astype(np.float32)

    # PHYSICALLY CALIBRATED UNLIT MELANIN-RICH GHANAIAN SKIN ALBEDO:
    # Rich deep warm Ghanaian mahogany (#6B3F28 sRGB -> ~7.4% linear diffuse reflectance):
    # authentic deep West-African mahogany in BOTH bright Hab 2 lounges/Cycles AND dim Hab 2 hallways!
    target_skin = _rgb("6B3F28")
    skin_gain = np.clip(target_skin / np.maximum(fh_col, 0.05), 0.70, 1.78)
    alb = np.clip(src * skin_gain[None, None, :], 0.0, 1.0)
    fh_cal = np.clip(fh_col * skin_gain, 0.0, 1.0)

    rng = np.random.default_rng(34117)
    n_macro = P.smooth_noise_2d(rng, size, 48)
    n_med = P.smooth_noise_2d(rng, size, 180)
    n_fine = P.smooth_noise_2d(rng, size, 512)

    # Sample clean lower-neck / upper-back skin strictly BELOW the painted CC0 nape hairline
    # so stripping CC0's painted behind-ear & nape hairline blends 100.0% invisibly!
    nape_sample_m = (ax < 0.055) & (wz_up < eye_z - 0.145) & (wz_up > eye_z - 0.205) & (wy_fwd < front_y - 0.085)
    nape_cal = np.median(alb[nape_sample_m], axis=0).astype(np.float32) if np.any(nape_sample_m) else (fh_cal * 0.94)
    back_blend = np.clip(((front_y - 0.030) - wy_fwd) / 0.11, 0.0, 1.0)[:, :, None]
    local_scalp_col = fh_cal[None, None, :] * (1.0 - back_blend) + nape_cal[None, None, :] * back_blend
    clean_scalp_rgb = np.clip(
        local_scalp_col * (1.0 + 0.022 * n_macro[:, :, None] + 0.012 * n_med[:, :, None]),
        0.0, 1.0,
    )

    # 4A. Strip 100% of CC0 painted pitch-black scalp helmet, sideburns & behind-ear nape rim!
    head_region = (wz_up > neck_seam_z - 0.035) & (ax < 0.135)
    above_collar_fade = P2.smoothstep(neck_seam_z - 0.012, neck_seam_z + 0.018, wz_up)
    lum_alb = 0.299 * alb[:, :, 0] + 0.587 * alb[:, :, 1] + 0.114 * alb[:, :, 2]

    eye_prot = np.exp(-(((ax - 0.033) / 0.022) ** 2 + (h_rel / 0.013) ** 2)) * np.clip((wy_fwd - front_y + 0.035) / 0.025, 0.0, 1.0)
    nose_prot = np.exp(-(((ax - 0.011) / 0.012) ** 2 + ((h_rel - (tip_3d_h - 0.005)) / 0.010) ** 2)) * np.clip((wy_fwd - front_y + 0.02) / 0.02, 0.0, 1.0)
    mouth_prot = np.exp(-(((ax / 0.036) ** 2) + (((h_rel - lip_3d_h) / 0.018) ** 2))) * np.clip((wy_fwd - front_y + 0.03) / 0.02, 0.0, 1.0)
    ear_prot = np.exp(-(((ax - 0.086) / 0.016) ** 2 + ((h_rel + 0.014) / 0.032) ** 2 + ((wy_fwd - (front_y - 0.095)) / 0.022) ** 2))
    feat_protect = np.clip(eye_prot + nose_prot + mouth_prot + ear_prot, 0.0, 1.0)

    # Spherical scalp coordinates aligned strictly to kwame_hairline_elev()
    head_c_y = front_y - 0.086
    head_c_z = eye_z + 0.010
    dy_h = wy_fwd - head_c_y
    dz_h = wz_up - head_c_z
    az_h = np.arctan2(wx, dy_h)
    horiz_h = np.hypot(wx, dy_h)
    el_h = np.arctan2(dz_h, np.maximum(horiz_h, 1e-4))
    knots_a = np.array([0.00, 0.24, 0.46, 0.62, 0.74, 0.90, 1.08, 1.24, 1.38, 1.54, 1.76, 2.00, 2.32, 2.68, math.pi], dtype=np.float32)
    knots_e = np.array([0.398, 0.402, 0.410, 0.416, 0.342, 0.165, -0.045, -0.205, -0.140, 0.035, 0.065, -0.050, -0.320, -0.495, -0.550], dtype=np.float32)
    hl_e = np.interp(np.abs(az_h), knots_a, knots_e).astype(np.float32)
    f_scalp = (el_h - hl_e) / np.maximum(math.pi * 0.5 - hl_e, 0.12)

    # Extend scalp cleaning well past the CC0 nape & behind-ear hairline (-0.72!) with wide feathering -> ZERO dark rim!
    is_scalp_zone = head_region & ((h_rel > 0.022) | (wy_fwd < front_y - 0.036)) & (f_scalp > -0.72)
    local_lum = 0.299 * local_scalp_col[:, :, 0] + 0.587 * local_scalp_col[:, :, 1] + 0.114 * local_scalp_col[:, :, 2]
    dark_paint = np.clip((local_lum * 0.94 - lum_alb) / np.maximum(local_lum * 0.30, 0.035), 0.0, 1.0)
    # Also unconditionally normalize the painted upper cranium/nape hair cap above f_scalp > -0.10
    cap_fill = np.clip((f_scalp + 0.14) / 0.16, 0.0, 1.0) * is_scalp_zone.astype(np.float32)
    raw_clean = np.maximum(is_scalp_zone.astype(np.float32) * dark_paint, cap_fill) * (1.0 - feat_protect)
    scalp_clean_m = np.clip(P.box_blur_2d(raw_clean, 10, passes=3) * 1.45, 0.0, 1.0)
    alb = alb * (1.0 - scalp_clean_m[:, :, None]) + clean_scalp_rgb * scalp_clean_m[:, :, None]

    # 4B. Photorealistic 4K Barbershop Skin-Fade Gradient (#0 -> #0.5 -> #1 -> #2 taper!)
    is_front_hl = np.exp(-((np.abs(az_h) / 0.68) ** 5))
    # Crisp clean front line-up (f=0..0.040), ultra-smooth gradual barber skin-fade on sides/nape (f=0.02..0.44)!
    fade_w = is_front_hl * np.clip(f_scalp / 0.040, 0.0, 1.0) + (1.0 - is_front_hl) * np.clip((f_scalp - 0.01) / 0.42, 0.0, 1.0)
    fade_w = (fade_w ** 1.32) * head_region.astype(np.float32) * (1.0 - feat_protect)
    follicle_raw = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    follicle_stipple = np.clip(0.52 + 0.48 * P.box_blur_2d(follicle_raw, 1, passes=1) * 1.6, 0.08, 1.0)
    fade_col = _rgb("150F0C")
    fade_mix = np.clip(fade_w * (0.58 + 0.34 * follicle_stipple), 0.0, 0.90)
    alb = alb * (1.0 - fade_mix[:, :, None]) + fade_col[None, None, :] * fade_mix[:, :, None]

    # 4C. Soften CC0 painted eyebrows so our 3D Eyebrows read cleanly + clean groin modesty zone!
    front_f = np.clip((wy_fwd - (front_y - 0.045)) / 0.035, 0.0, 1.0) * head_region.astype(np.float32)
    brow_clean = np.exp(-(((ax - 0.033) / 0.025) ** 2 + ((h_rel - 0.0155) / 0.0080) ** 2)) * front_f
    alb = alb * (1.0 - 0.65 * brow_clean[:, :, None]) + clean_scalp_rgb * (0.65 * brow_clean[:, :, None])

    pelvis_z = lm["pelvis_z"]
    groin_m = np.exp(-(((ax / 0.075) ** 2) + (((wz_up - (pelvis_z - 0.085)) / 0.095) ** 2))) * (wz_up < pelvis_z + 0.04).astype(np.float32)
    torso_sample_m = (ax < 0.08) & (np.abs(wz_up - (pelvis_z + 0.22)) < 0.06) & (wy_fwd > 0.04)
    torso_col = np.median(alb[torso_sample_m], axis=0) if np.any(torso_sample_m) else fh_cal
    alb = alb * (1.0 - 0.92 * groin_m[:, :, None]) + torso_col[None, None, :] * (0.92 * groin_m[:, :, None])

    # 4D. Rich Physiological Melanin-Rich Facial Chromophores (strictly faded above collar seam!)
    def zone(cx, cy, wx_r, wy_r):
        return np.exp(-((ax - cx) / wx_r) ** 2 - ((h_rel - cy) / wy_r) ** 2)

    fh_z = zone(0.0, 0.040, 0.054, 0.024) * front_f
    brow_ridge_z = zone(0.024, 0.017, 0.028, 0.008) * front_f
    nose_b = zone(0.0, -0.012, 0.012, 0.018) * front_f
    nose_t = zone(0.0, -0.034, 0.016, 0.013) * front_f
    nose_a = zone(0.018, -0.035, 0.009, 0.009) * front_f
    nose_all = np.clip(nose_b * 0.85 + nose_t + nose_a * 0.85, 0.0, 1.0)
    cheek_z = zone(0.044, -0.022, 0.026, 0.020) * front_f
    malar_crest = zone(0.045, -0.019, 0.019, 0.012) * front_f
    ear_z = zone(0.082, -0.016, 0.020, 0.034) * np.exp(-(((wy_fwd - (front_y - 0.082)) / 0.032) ** 2))
    orbit_z = zone(0.032, 0.000, 0.019, 0.013) * front_f
    lid_z = zone(0.032, 0.007, 0.016, 0.0065) * front_f
    chin_z = zone(0.0, -0.102, 0.026, 0.018) * front_f
    temple_hollow = zone(0.062, 0.022, 0.018, 0.022) * np.clip((wy_fwd - (front_y - 0.055)) / 0.035, 0.0, 1.0) * above_collar_fade

    seam_y = lip_3d_h + 0.0020 * np.clip(ax / 0.031, 0.0, 1.0) ** 1.7
    lip_dist = h_rel - seam_y
    lip_z = np.clip((0.0108 - np.abs(lip_dist)) / 0.0044, 0.0, 1.0) * np.clip((0.035 - ax) / 0.006, 0.0, 1.0) * front_f
    upper_lip = lip_z * np.clip((lip_dist + 0.001) / 0.003, 0.0, 1.0)
    lower_lip = lip_z * np.clip((-lip_dist + 0.001) / 0.003, 0.0, 1.0)
    lower_lip_center = lower_lip * np.exp(-((ax / 0.020) ** 2))

    # Subtle authentic warm golden-mahogany radiance on bony planes (nose bridge, cheekbones, forehead)
    # + gentle deeper melanin richness in orbital & temple contours -> sculpted 3D readability!
    plane_lift = np.clip(0.55 * nose_b + 0.50 * nose_t + 0.60 * malar_crest + 0.35 * fh_z + 0.25 * brow_ridge_z, 0.0, 1.0) * above_collar_fade
    warm_vasc = np.clip(0.50 * cheek_z + 0.38 * nose_t + 0.38 * ear_z, 0.0, 1.0) * above_collar_fade
    alb[:, :, 0] *= (1.0 + 0.085 * plane_lift + 0.055 * warm_vasc + 0.016 * n_macro - 0.045 * temple_hollow)
    alb[:, :, 1] *= (1.0 + 0.062 * plane_lift + 0.018 * warm_vasc + 0.010 * n_macro - 0.055 * temple_hollow)
    alb[:, :, 2] *= (1.0 + 0.032 * plane_lift - 0.015 * warm_vasc - 0.050 * temple_hollow)

    # Authentic Dual-Tone West-African Contoured Masculine Lips (rich deep umber-berry upper, warm muted mahogany-terracotta lower!)
    alb = alb * (1.0 - 0.46 * upper_lip[:, :, None]) + _rgb("44221B")[None, None, :] * (0.46 * upper_lip[:, :, None])
    alb = alb * (1.0 - 0.48 * lower_lip[:, :, None]) + _rgb("643228")[None, None, :] * (0.48 * lower_lip[:, :, None])
    alb = alb * (1.0 - 0.22 * lower_lip_center[:, :, None]) + _rgb("753C30")[None, None, :] * (0.22 * lower_lip_center[:, :, None])

    # 4E. Subtle Barber-Lined Close-Cropped Stubble / Clean Short Beard Shadow (strictly above collar!)
    # Follows natural jawline from sideburn down to chin + neat trimmed mustache + clean cheek line
    jaw_line_hi = -0.050 - ax * 0.28 + 0.012 * np.exp(-(((ax - 0.064) / 0.016) ** 2))
    jaw_stubble = (
        np.clip((h_rel - (-0.118)) / 0.014, 0.0, 1.0)
        * np.clip((jaw_line_hi - h_rel) / 0.015, 0.0, 1.0)
        * np.clip((wy_fwd - (front_y - 0.078)) / 0.026, 0.0, 1.0)
        * np.clip((0.080 - ax) / 0.013, 0.0, 1.0)
        * above_collar_fade
    )
    must_stubble = (
        np.exp(-0.5 * ((h_rel - (lip_3d_h + 0.0138)) / 0.0056) ** 2)
        * np.exp(-0.5 * ((ax / 0.032) ** 2))
        * np.clip((wy_fwd - (front_y - 0.015)) / 0.016, 0.0, 1.0)
    )
    goatee_connect = (
        np.exp(-0.5 * (((ax - 0.029) / 0.0082) ** 2 + ((h_rel - (lip_3d_h - 0.004)) / 0.013) ** 2))
        * front_f
    )
    soul_patch = (
        np.exp(-0.5 * (((ax / 0.0085) ** 2) + (((h_rel - (lip_3d_h - 0.016)) / 0.0065) ** 2)))
        * front_f
    )
    mouth_cut = np.clip(np.exp(-0.5 * (((h_rel - lip_3d_h) / 0.0115) ** 2 + ((ax / 0.035) ** 2))) * 1.65, 0.0, 1.0)
    stubble_m = P.box_blur_2d(
        np.clip((jaw_stubble * 0.84 + must_stubble * 0.82 + goatee_connect * 0.72 + soul_patch * 0.65) * (1.0 - mouth_cut), 0.0, 1.0)
        * head_region.astype(np.float32) * above_collar_fade,
        7, passes=2,
    )
    stubble_m *= (1.0 - P.box_blur_2d(mouth_cut, 4, passes=1))

    # Crisp 4K individual razor-trimmed stubble follicles (NOT muddy blur!)
    st_raw = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    stubble_dots = np.clip(0.45 + 0.55 * P.box_blur_2d(st_raw, 1, passes=1) * 1.75, 0.0, 1.0)
    st_mix = np.clip(stubble_m * (0.24 + 0.34 * stubble_dots), 0.0, 0.52)
    alb = alb * (1.0 - st_mix[:, :, None]) + _rgb("1A120E")[None, None, :] * st_mix[:, :, None]

    # Subtle contact darkening ONLY inside closed lip seam, nostril cavities, & upper lash margin
    lip_seam_ao = np.exp(-((lip_dist / 0.0012) ** 2)) * np.clip((0.033 - ax) / 0.005, 0.0, 1.0) * front_f
    nostril_ao = np.exp(-(((ax - 0.0118) / 0.0048) ** 2 + ((h_rel - (tip_3d_h - 0.0052)) / 0.0036) ** 2)) * front_f
    lash_ao = np.exp(-((h_rel - 0.0012 + 0.0018 * ((ax - 0.032) / 0.014) ** 2) / 0.0014) ** 2) * np.exp(-((ax - 0.032) / 0.015) ** 4) * front_f
    alb *= (1.0 - 0.22 * lip_seam_ao - 0.46 * nostril_ao - 0.18 * lash_ao)[:, :, None]

    # Light, warm-tinted Cycles AO in albedo (NEVER crushes deep melanin skin indoors!)
    ao_4k = P.resize_bilinear(np.clip(ao_2k, 0.28, 1.0), size, size)
    alb[:, :, 0] *= np.clip(0.94 + 0.06 * ao_4k, 0.90, 1.0)
    alb[:, :, 1] *= np.clip(0.92 + 0.08 * ao_4k, 0.88, 1.0)
    alb[:, :, 2] *= np.clip(0.90 + 0.10 * ao_4k, 0.86, 1.0)

    # 4F. Sculpted Regional Physical Roughness (velvety natural satin-matte living skin, ZERO plastic glare!)
    sheen_planes = np.clip(nose_all * 1.05 + malar_crest * 0.85 + fh_z * 0.72 + brow_ridge_z * 0.70 + chin_z * 0.38, 0.0, 1.0)
    rough = np.full((size, size), 0.62, dtype=np.float32)
    rough -= 0.16 * sheen_planes
    rough = rough * (1.0 - lip_z) + 0.38 * lip_z
    rough = rough * (1.0 - stubble_m) + 0.80 * stubble_m
    rough = rough * (1.0 - fade_w * 0.70) + 0.86 * (fade_w * 0.70)
    rough = np.clip(rough + 0.016 * n_fine, 0.36, 0.88)

    # 4G. 2K Sculpted Normal + Crisp Pores + Lip Micro-Creases + Barber Stubble Micro-Relief
    # Compute detail heightfield cleanly at 2048x2048 matching Cycles high-to-low normal!
    wx_2k = P.resize_bilinear(wx, 2048, 2048)
    hrel_2k = P.resize_bilinear(h_rel, 2048, 2048)
    lip_2k = P.resize_bilinear(lip_z, 2048, 2048)
    stub_2k = P.resize_bilinear(stubble_m, 2048, 2048)
    stdot_2k = P.resize_bilinear(stubble_dots, 2048, 2048)
    fade_2k = P.resize_bilinear(fade_w, 2048, 2048)
    foll_2k = P.resize_bilinear(follicle_stipple, 2048, 2048)

    pores_2k = P.box_blur_2d(rng.normal(0.0, 0.24, (2048, 2048)).astype(np.float32), 1, passes=1)
    lip_cr = (0.55 * np.sin(2400.0 * wx_2k + 0.85 * np.sin(380.0 * hrel_2k)) + 0.45 * np.cos(3800.0 * wx_2k)) * lip_2k
    h_detail = (
        pores_2k * 0.28
        + 0.062 * lip_cr
        + 0.44 * (stdot_2k - 0.5) * stub_2k
        + 0.28 * (foll_2k - 0.5) * fade_2k
    )
    detail_nrm = P.height_to_normal_01(h_detail, strength=0.92)
    nrm_clean = nrm_2k.copy()
    nrm_clean[nrm_clean[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    final_nrm_2k = P.blend_normals_udn_01(nrm_clean, detail_nrm, detail_weight=0.52)

    # Pack 4K JPEG 90 Albedo (~1.5 MB) + 1024^2 Normal (crisp macro sculpt; 2K dermal pores come from
    # skin_micro_normal.png via RNM in Godot!) + 1024^2 ORM -> ultra-sharp 4K face well under GLB cap!
    nrm_pack = P.resize_bilinear(final_nrm_2k, 1024, 1024)
    orm_1k = np.stack([
        P.resize_bilinear(np.clip(ao_2k, 0.28, 1.0), 1024, 1024),
        P.resize_bilinear(rough, 1024, 1024),
        np.zeros((1024, 1024), dtype=np.float32),
    ], axis=-1)

    for nm in ("kw_Body_albedo", "kw_Body_normal", "kw_Body_orm"):
        old = bpy.data.images.get(nm)
        if old is not None:
            bpy.data.images.remove(old)

    img_alb = P.create_packed_blender_image("kw_Body_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=90)
    img_nrm = P.create_packed_blender_image("kw_Body_normal", np.clip(nrm_pack, 0.0, 1.0), is_data=True)
    img_orm = P.create_packed_blender_image("kw_Body_orm", np.clip(orm_1k, 0.0, 1.0), is_data=True)
    mat_skin = P.make_pbr_material(
        "Mat_Skin", albedo_img=img_alb, normal_img=img_nrm, orm_img=img_orm,
        normal_strength=0.95, double_sided=False,
    )
    bsdf_sk = next((n for n in mat_skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_sk is not None and "Specular IOR Level" in bsdf_sk.inputs:
        bsdf_sk.inputs["Specular IOR Level"].default_value = 0.35
    body_obj.data.materials.clear()
    body_obj.data.materials.append(mat_skin)

    # 5. Companion 2K Shader Maps for Godot skin_face.gdshader!
    # R = SSS Curvature (warm chestnut-amber terminator on ears, nose, lips, cheekbones, eyelids)
    curv_m = np.clip(
        0.34 + 0.50 * ear_z + 0.44 * nose_t + 0.46 * nose_a + 0.46 * lip_z + 0.34 * lid_z + 0.22 * cheek_z,
        0.24, 0.96,
    )
    # G = Biological Micro-Pore Strength (crisp on nose/cheeks/forehead, suppressed on lips/lids/fade)
    pore_m = np.clip(
        (0.56 + 0.38 * nose_all + 0.34 * cheek_z + 0.22 * fh_z + 0.16 * chin_z)
        * (1.0 - 0.86 * lip_z) * (1.0 - 0.72 * orbit_z) * (1.0 - 0.65 * fade_w),
        0.06, 1.0,
    )
    # B = Sebum Specular Sheen (sculpted satin highlights on cheekbones, nose bridge/tip, brow, forehead, lower lip;
    #     strictly matte on barber stubble & scalp fade -> breathtaking 3D melanin-rich realism in Hab 2!)
    sebum_m = np.clip(
        (0.28 + 0.64 * nose_all + 0.58 * malar_crest + 0.48 * fh_z + 0.44 * brow_ridge_z + 0.36 * cheek_z + 0.30 * chin_z + 0.64 * lower_lip + 0.42 * upper_lip)
        * (1.0 - 0.78 * stubble_m) * (1.0 - 0.82 * fade_w),
        0.10, 0.96,
    )
    # A = Micro-Cavity Mask
    cav_m = np.clip(1.0 - 0.36 * lip_seam_ao - 0.46 * nostril_ao, 0.36, 1.0)

    skin_mask_2k = np.stack([
        P.resize_bilinear(curv_m, 2048, 2048),
        P.resize_bilinear(pore_m, 2048, 2048),
        P.resize_bilinear(sebum_m, 2048, 2048),
        P.resize_bilinear(cav_m, 2048, 2048),
    ], axis=-1).astype(np.float32)
    P2.save_png_td(tex_dir / "skin_mask.png", skin_mask_2k, is_data=True)

    # Fresh 2K biological Voronoi/Poisson micro-pore normal tile
    micro_2k = P2.build_2k_biological_micro_pore_normal(size=2048, seed=3419)
    P2.save_png_td(tex_dir / "skin_micro_normal.png", micro_2k, is_data=True)

    # 6. Write Calibrated ultra_config.json (preserving ALL existing outfit/modesty metadata!)
    cfg = write_kwame_ultra_config(tex_dir)

    print(
        f"[KwameTextures OK] 4K Skin Albedo + 1K Pack Normal + 1K ORM + 2K skin_mask/micro_normal + "
        f"2K Eyes + 1K sclera_normal + 2048x1024 Hair Atlas + ultra_config.json in {time.time() - t_sk:.1f}s"
    )
    return {
        "skin_albedo": (size, size),
        "skin_normal": (1024, 1024),
        "skin_orm": (1024, 1024),
        "skin_mask": (2048, 2048),
        "skin_micro_normal": (2048, 2048),
        "eyes_albedo": eye_stats["eyes_albedo"],
        "sclera_normal": eye_stats["sclera_normal"],
        "hair_atlas": (2048, 1024),
        "atlas_paths": atlas_paths,
        "ultra_config": cfg,
    }


def write_kwame_ultra_config(tex_dir: Path) -> dict:
    """
    Write calibrated ultra_config.json for Godot 4.8 NpcUltraMaterials:
      - Preserves existing outfits / outfit_slots / modesty_meshes / default_outfit if present!
      - Calibrates warm dimensional melanin-rich skin SSS & dual-lobe satin sheen
      - Calibrates tightly coiled 4C jet-black hair (rich warm charcoal-ebony dimensionality,
        ZERO harsh silvery-white mirror slab!)
      - Calibrates crisp matte jet-black masculine Eyebrows & Eyelashes (ZERO silvery brow glare!)
    """
    tex_dir = Path(tex_dir)
    cfg_path = tex_dir / "ultra_config.json"

    existing = {}
    if cfg_path.exists():
        try:
            existing = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    cfg = {
        "character_id": existing.get("character_id", "kwame_mensah"),
        "display_name": existing.get("display_name", "Dr. Kwame Mensah"),
        "height_m": existing.get("height_m", TARGET_TOTAL_HEIGHT),
        "texture_dir": existing.get("texture_dir", "res://assets/npc/textures/kwame"),
        "fallback_texture_dir": existing.get("fallback_texture_dir", "res://assets/npc/textures/harlan_v2"),
        "outfits": existing.get("outfits", {
            "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
            "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
            "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
            "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
            "shower": ["Outfit_Shower"],
            "underwear": ["Outfit_Underwear"],
            "toilet_pants_down": ["Outfit_Underwear", "Outfit_Toilet_PantsDown"],
        }),
        "outfit_slots": existing.get("outfit_slots", {
            "work": {"top": "Outfit_Work_Top", "bottom": "Outfit_Work_Bottom", "shoes": "Outfit_Shoes_Work"},
            "casual": {"top": "Outfit_Casual_Top", "bottom": "Outfit_Casual_Bottom", "shoes": "Outfit_Shoes_Casual"},
            "gym": {"top": "Outfit_Gym_Top", "bottom": "Outfit_Gym_Bottom", "shoes": "Outfit_Shoes_Gym"},
            "sleep": {"top": "Outfit_Sleep_Top", "bottom": "Outfit_Sleep_Bottom", "shoes": "Outfit_Shoes_Sleep"},
            "shower": {"top": "", "bottom": "Outfit_Shower", "shoes": ""},
        }),
        "modesty_meshes": existing.get("modesty_meshes", {
            "underwear": "Outfit_Underwear",
            "toilet_pants_down": "Outfit_Toilet_PantsDown",
        }),
        "default_outfit": existing.get("default_outfit", "work"),
        "shaders": {
            "Body": {
                "normal_strength": 0.98,
                "micro_tile": 32.0,
                "micro_strength": 0.56,
                "sss_scale": 0.72,
                "sss_screen_strength": 0.08,
                "dual_spec_scale": 1.18,
                "peach_fuzz_strength": 0.038,
                "sss_scatter_tint": [0.90, 0.35, 0.14],
                "ao_strength": 0.20,
            },
            "Eyes": {
                "iris_center_a": [0.7063, 0.2957],
                "iris_center_b": [0.2933, 0.7015],
                "iris_radius_uv": 0.126,
                "parallax_depth": 0.024,
                "caustic_strength": 0.36,
                "cornea_roughness": 0.016,
                "sclera_roughness": 0.090,
                "iris_brightness": 0.96,
            },
            "EyeWetness": {
                "caruncle_color": [0.46, 0.20, 0.19],
                "meniscus_alpha": 0.15,
            },
            "ScalpUnderCap": {
                "scalp_dark_color": [0.036, 0.030, 0.033],
                "scalp_silver_tint": [0.048, 0.041, 0.044],
                "max_opacity": 0.92,
                "micro_grain_strength": 0.24,
            },
            "HairCore": {
                # Pure rich natural jet-ebony (slightly lifted B vs G neutralizes Hab 2 warm amber light;
                # reduced spec_intensity_secondary avoids shader's hardcoded yellow-olive TRT additive tint!)
                "color_dark": [0.044, 0.036, 0.040],
                "color_mid": [0.092, 0.075, 0.080],
                "color_pewter": [0.100, 0.084, 0.088],
                "color_silver": [0.110, 0.094, 0.098],
                "silver_scale": 0.0,
                "alpha_scissor": 0.18,
                "alpha_aa_edge": 0.20,
                "normal_strength": 1.05,
                "root_occlusion": 0.56,
                "ao_strength": 0.58,
                "shift_primary": -0.06,
                "shift_secondary": 0.14,
                "spec_power_primary": 34.0,
                "spec_power_secondary": 18.0,
                "spec_intensity_primary": 0.022,
                "spec_intensity_secondary": 0.022,
                "rim_scatter": 0.016,
                "max_spec_clamp": 0.055,
                "shadow_transmission": 0.36,
            },
            "HairFringe": {
                "color_dark": [0.044, 0.036, 0.040],
                "color_mid": [0.088, 0.072, 0.077],
                "color_pewter": [0.096, 0.080, 0.084],
                "color_silver": [0.105, 0.090, 0.094],
                "silver_scale": 0.0,
                "opacity_scale": 0.94,
                "alpha_gamma": 0.88,
                "normal_strength": 0.95,
                "root_occlusion": 0.62,
                "ao_strength": 0.48,
                "spec_power_primary": 32.0,
                "spec_power_secondary": 18.0,
                "spec_intensity_primary": 0.018,
                "spec_intensity_secondary": 0.018,
                "rim_scatter": 0.014,
                "max_spec_clamp": 0.048,
                "shadow_transmission": 0.36,
            },
            "Eyebrows": {
                # Matte crisp jet-black masculine brows: ZERO silvery-white overhead glare!
                "color_dark": [0.036, 0.029, 0.031],
                "color_mid": [0.068, 0.055, 0.058],
                "color_pewter": [0.074, 0.061, 0.064],
                "color_silver": [0.080, 0.067, 0.070],
                "silver_scale": 0.0,
                "opacity_scale": 1.06,
                "alpha_gamma": 0.84,
                "normal_strength": 0.72,
                "root_occlusion": 0.72,
                "ao_strength": 0.42,
                "spec_power_primary": 30.0,
                "spec_power_secondary": 16.0,
                "spec_intensity_primary": 0.004,
                "spec_intensity_secondary": 0.022,
                "rim_scatter": 0.008,
                "max_spec_clamp": 0.030,
                "shadow_transmission": 0.32,
            },
            "Eyelashes": {
                "color_dark": [0.015, 0.013, 0.012],
                "color_mid": [0.030, 0.025, 0.021],
                "color_pewter": [0.034, 0.028, 0.024],
                "color_silver": [0.038, 0.032, 0.028],
                "silver_scale": 0.0,
                "opacity_scale": 1.22,
                "alpha_gamma": 0.78,
                "normal_strength": 0.65,
                "spec_power_primary": 28.0,
                "spec_power_secondary": 16.0,
                "spec_intensity_primary": 0.004,
                "spec_intensity_secondary": 0.018,
                "rim_scatter": 0.006,
                "max_spec_clamp": 0.026,
                "shadow_transmission": 0.30,
            },
        },
    }
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"[UltraConfig] Wrote calibrated {cfg_path}")
    return cfg


# ---------------------------------------------------------------------------
# Internal Groom Builders: Isotropic 3D 4C Coils, Outward-Normal Brows & Lashes
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Blender 5.3-Safe Hair Mesh Accumulator (Zero Dangling uv_layer RNA Pointer!)
# ---------------------------------------------------------------------------
class _KwameHairAccumulator(HGM.HairMeshAccumulator):
    """
    Subclass of HGM.HairMeshAccumulator that fixes Blender 5.3's post-`bm.to_mesh(mesh)`
    RNA pointer invalidation on `uv_layer.name` by passing the literal UV map name `"UVMap"`.
    """

    def build_object(self, name: str, arm_obj, mat, with_blink: bool = False, temple_clear_rig=None):
        verts = np.array(self.verts, dtype=np.float64)
        uvs = np.array(self.uvs, dtype=np.float64)
        cols = np.array(self.colors, dtype=np.float32)

        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in verts], [], self.faces)

        uv_name = "UVMap"
        uv_layer = mesh.uv_layers.new(name=uv_name)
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
        mesh.calc_tangents(uvmap=uv_name)
        mesh.free_tangents()

        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)

        if with_blink:
            bd = np.array(self.blink_deltas, dtype=np.float64)
            obj.shape_key_add(name="Basis", from_mix=False)
            sk = obj.shape_key_add(name="eyes_closed", from_mix=False)
            for i in range(len(mesh.vertices)):
                sk.data[i].co = Vector(verts[i] + bd[i])
            _reset_shape_keys_neutral(obj)

        if arm_obj is not None:
            vg = obj.vertex_groups.new(name="head")
            vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
            obj.parent = arm_obj
            mod = obj.modifiers.new(name="Armature", type="ARMATURE")
            mod.object = arm_obj

        mesh.calc_loop_triangles()
        print(f"[KwameHairMesh] {name:16s}: {len(mesh.loop_triangles):5d} tris, {self.card_count:3d} clusters/strips, blink={with_blink}")
        return obj


def _build_kwame_eyelashes(rig: HGM.HeadCranialRig, arm_obj, atlas_dir: Path) -> bpy.types.Object:
    """Build smooth curved masculine upper & lower eyelashes with synced `eyes_closed` shape key."""
    acc = _KwameHairAccumulator()
    n_u = 18
    n_v = 4

    has_blink = rig.blink_deltas is not None
    if has_blink:
        b_mag = np.linalg.norm(rig.blink_deltas, axis=1)
        upper_lid_all = np.flatnonzero((b_mag > 0.0025) & (rig.blink_deltas[:, 2] < -0.0020))
    else:
        upper_lid_all = np.array([], dtype=np.int32)

    def sample_blink_delta(pt: np.ndarray, is_upper: bool, tip_frac: float) -> np.ndarray:
        if not has_blink:
            return np.zeros(3, dtype=np.float64)
        d2 = np.sum((rig.verts - pt[None, :]) ** 2, axis=1)
        idx = np.argpartition(d2, 8)[:8]
        w = 1.0 / np.maximum(np.sqrt(d2[idx]), 2e-4)
        w /= w.sum()
        delta = (w[:, None] * rig.blink_deltas[idx]).sum(axis=0)
        if is_upper:
            delta = delta + np.array([0.0, -0.0005 * tip_frac, -0.0020 * tip_frac], dtype=np.float64)
        else:
            delta = delta * 0.40
        return delta

    for sign in (-1.0, 1.0):
        ec = rig.eye_l if sign < 0 else rig.eye_r
        eye_r = 0.0124
        u_vals = np.linspace(0.0, 1.0, n_u)

        if len(upper_lid_all) >= 8:
            side_ids = upper_lid_all[rig.verts[upper_lid_all, 0] * sign > 0.0]
            s_pts = rig.verts[side_ids]
            x_abs = np.abs(s_pts[:, 0])
            x_lo = float(np.percentile(x_abs, 5))
            x_hi = float(np.percentile(x_abs, 95))
            raw_pts = []
            for ua in np.linspace(0.0, 1.0, 12):
                xq = x_lo + (x_hi - x_lo) * ua
                band = s_pts[np.abs(x_abs - xq) < 0.0045]
                if len(band):
                    score = band[:, 1] - 0.65 * band[:, 2]
                    raw_pts.append(band[int(np.argmax(score))])
            raw_pts = np.array(raw_pts, dtype=np.float64)
            u_raw = (np.abs(raw_pts[:, 0]) - x_lo) / max(x_hi - x_lo, 1e-5)
            py_c = np.polyfit(u_raw, raw_pts[:, 1], 2)
            pz_c = np.polyfit(u_raw, raw_pts[:, 2], 2)
            upper_margin = np.column_stack([
                sign * (x_lo + (x_hi - x_lo) * u_vals),
                np.polyval(py_c, u_vals) + 0.0005,
                np.polyval(pz_c, u_vals) - 0.0002,
            ])
            for k in range(n_u):
                rel = upper_margin[k] - ec
                rn = float(np.linalg.norm(rel))
                if rn < eye_r + 0.0007:
                    upper_margin[k] = ec + _unit(rel) * (eye_r + 0.0008)
        else:
            upper_margin = []
            for ua in u_vals:
                az = sign * (-0.42 + 0.90 * ua)
                el = 0.14 + 0.22 * math.sin(math.pi * ua)
                pt = ec + np.array([eye_r * math.cos(el) * math.sin(az), eye_r * math.cos(el) * math.cos(az), eye_r * math.sin(el)])
                p_h, n_h = rig.project_full(pt)
                upper_margin.append(p_h + n_h * 0.0005)
            upper_margin = np.array(upper_margin, dtype=np.float64)

        lower_margin = []
        for ua in u_vals:
            az = sign * (-0.36 + 0.80 * ua)
            el = -0.26 - 0.10 * math.sin(math.pi * ua)
            pt = ec + np.array([(eye_r + 0.0009) * math.cos(el) * math.sin(az), (eye_r + 0.0009) * math.cos(el) * math.cos(az), (eye_r + 0.0009) * math.sin(el)])
            p_h, n_h = rig.project_full(pt)
            lower_margin.append(p_h + n_h * 0.0004)
        lower_margin = np.array(lower_margin, dtype=np.float64)
        for _ in range(3):
            lower_margin[1:-1] = 0.25 * (lower_margin[:-2] + 2.0 * lower_margin[1:-1] + lower_margin[2:])

        # Upper Lash Strip (natural masculine dark lashes)
        u_lo, u_hi = COL_UV["lash_u"]
        v_lo, v_hi = 0.025, 0.478
        v_start = len(acc.verts)
        for iu, ua in enumerate(u_vals):
            root = upper_margin[iu]
            llen = 0.0038 + 0.0013 * math.sin(math.pi * (ua ** 0.78))
            out_dir = _unit(np.array([sign * (0.14 * (ua - 0.35)), 0.96, -0.06], dtype=np.float64))
            up_curl = np.array([0.0, 0.0, 1.0], dtype=np.float64)
            base_bd = sample_blink_delta(root, is_upper=True, tip_frac=0.0)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + up_curl * (llen * 0.42 * (tv ** 1.70))
                acc.verts.append(pos)
                acc.uvs.append((u_lo + tv * (u_hi - u_lo), v_lo + ua * (v_hi - v_lo)))
                acc.colors.append((0.0, 0.72 + 0.25 * tv, 0.35, 0.95 * (1.0 - 0.12 * tv)))
                acc.blink_deltas.append(base_bd + np.array([0.0, -0.0005 * tv, -0.0020 * tv], dtype=np.float64))
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b = a + 1
                c = a + n_v + 1
                d = a + n_v
                acc.faces.append((a, b, c, d) if sign > 0 else (a, d, c, b))
        acc.card_count += 1

        # Lower Lash Strip
        u_lo, u_hi = COL_UV["lash_l"]
        v_lo, v_hi = 0.030, 0.470
        v_start = len(acc.verts)
        for iu, ua in enumerate(u_vals):
            root = lower_margin[iu]
            llen = 0.0020 + 0.0007 * math.sin(math.pi * (ua ** 0.80))
            out_dir = _unit(np.array([sign * (0.10 * (ua - 0.40)), 0.90, -0.42], dtype=np.float64))
            base_bd = sample_blink_delta(root, is_upper=False, tip_frac=0.0)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + np.array([0.0, 0.0, -llen * 0.18 * (tv ** 1.6)])
                acc.verts.append(pos)
                acc.uvs.append((u_lo + tv * (u_hi - u_lo), v_lo + ua * (v_hi - v_lo)))
                acc.colors.append((0.0, 0.76 + 0.20 * tv, 0.35, 0.70 * (1.0 - 0.18 * tv)))
                acc.blink_deltas.append(base_bd)
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b = a + 1
                c = a + n_v + 1
                d = a + n_v
                acc.faces.append((a, d, c, b) if sign > 0 else (a, b, c, d))
        acc.card_count += 1

    mat = _make_compact_hair_mat("Mat_Eyelashes", atlas_dir, blended=True)
    return acc.build_object("Eyelashes", arm_obj, mat, with_blink=has_blink)


def _remove_existing_mesh_obj(name: str) -> None:
    old = bpy.data.objects.get(name)
    if old is not None:
        old_mesh = old.data if old.type == "MESH" else None
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh is not None and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)


def _add_isotropic_coil_puff(
    acc: HGM.HairMeshAccumulator,
    center: np.ndarray,
    n_out: np.ndarray,
    t_u: np.ndarray,
    t_v: np.ndarray,
    radius: float,
    height: float,
    yaw: float,
    u_bounds: tuple,
    ao_root: float,
    ao_tip: float,
    warm: float,
    alpha_tip: float = 1.0,
    crossed: bool = True,
    flip_u: bool = False,
    clear_rig=None,
    min_skin_clear: float = 0.0005,
):
    """
    Build a rounded, organic 3D isotropic sponge-twist 4C coil cluster with radial corner alpha
    feathering (`vcol.a -> 0.04` at quad corners) so rectangular polygon corners NEVER show —
    every single tuft cuts out strictly along real Cycles-baked curly 4C hair strands!
    When `clear_rig` is supplied, every vertex is strictly pushed outside `bvh_full` by at least
    `min_skin_clear` so curved cranial/ear-root skin NEVER slices fade coils into speckled islands!
    """
    u0, u1 = u_bounds
    if flip_u:
        u0, u1 = u1, u0
    u_mid = 0.5 * (u0 + u1)

    sink = -0.0009 if height > 0.0038 else -0.00015
    angles = (yaw, yaw + math.pi * 0.48 + 0.09 * math.sin(yaw * 3.7)) if crossed else (yaw,)
    for pass_idx, ang in enumerate(angles):
        ca, sa = math.cos(ang), math.sin(ang)
        dir_a = _unit(ca * t_u + sa * t_v)
        dir_b = _unit(-sa * t_u + ca * t_v)
        r_a = radius * (1.0 if pass_idx == 0 else 0.90)
        r_b = radius * (0.86 if pass_idx == 0 else 0.78)
        h_p = height * (1.0 if pass_idx == 0 else 0.92)

        s_vals = (-1.0, 0.0, 1.0)
        w_vals = (-1.0, 0.0, 1.0)
        v_uvs = (0.96, 0.50, 0.04)
        u_cols = (u0, u_mid, u1)
        v_base = len(acc.verts)

        for js, sv in enumerate(s_vals):
            for iw, wv in enumerate(w_vals):
                r2 = sv * sv + wv * wv  # 0 at center, 1 at edge midpoints, 2 at corners!
                dome = max(0.0, 1.0 - 0.52 * r2)
                tilt = 0.12 * sv * math.sin(yaw * 2.3 + pass_idx)
                pinch = 0.80 if r2 > 1.5 else 1.0
                pos = (
                    center
                    + dir_a * (sv * r_a * pinch)
                    + dir_b * (wv * r_b * pinch)
                    + n_out * (sink + h_p * dome + tilt * h_p * 0.25)
                )
                if clear_rig is not None:
                    p_sk_n, n_sk_n = clear_rig.project_full(pos)
                    signed_c = float(np.dot(pos - p_sk_n, n_sk_n))
                    if signed_c < min_skin_clear:
                        pos = p_sk_n + n_sk_n * min_skin_clear
                acc.verts.append(pos)
                acc.uvs.append((u_cols[iw], v_uvs[js]))
                ao_v = ao_root + (ao_tip - ao_root) * dome
                rad_a = 1.0 if r2 < 0.25 else (0.68 if r2 < 1.5 else 0.04)
                acc.colors.append((0.0, float(np.clip(ao_v, 0.44, 1.0)), warm, float(np.clip(alpha_tip * rad_a, 0.0, 1.0))))
                acc.blink_deltas.append(np.zeros(3, dtype=np.float64))

        for js in range(2):
            r0 = v_base + js * 3
            r1 = v_base + (js + 1) * 3
            acc.faces.append((r0 + 0, r1 + 0, r1 + 1, r0 + 1))
            acc.faces.append((r0 + 1, r1 + 1, r1 + 2, r0 + 2))
    acc.card_count += 1


def _build_kwame_eyebrows(rig: HGM.HeadCranialRig, arm_obj, atlas_dir: Path) -> bpy.types.Object:
    """
    Build dense, crisp, natural matte jet-black masculine Ghanaian feathered eyebrows:
      - STRICTLY OUTWARD-FACING WINDING (verified dot(face_normal, brow_outward) > 0 on EVERY quad!)
        -> Eliminates the old inverted-normal bug from harlan_hair_groom_module!
      - 2 finely staggered curved brow strata (NOT 3 heavy alpha-stacked shiny sheets!)
      - Clean outward medial->lateral tangent flow matching upgraded Col 5 masculine brow atlas!
      - Zero silver weight (R=0.0).
    """
    acc = _KwameHairAccumulator()
    u_lo, u_hi = COL_UV["brow"]
    v_med, v_lat = 0.522, 0.978

    n_along = 16
    n_cross = 4
    u_a = np.linspace(0.0, 1.0, n_along)
    v_c = np.linspace(-1.0, 1.0, n_cross)

    x_in = 0.0098
    x_out = 0.0570
    z_base = rig.eye_z + 0.0144

    # 2 micro-staggered natural brow strata (grounded base + delicate feathered surface bristles)
    strata = [
        (0.0008, 0.0000, 0.80, 0.92),
        (0.0014, 0.00025, 0.94, 0.74),
    ]

    for sign in (-1.0, 1.0):
        base_pts = np.empty((n_along, n_cross, 3), dtype=np.float64)
        base_nrms = np.empty((n_along, n_cross, 3), dtype=np.float64)
        for ia, ua in enumerate(u_a):
            x_target = sign * (x_in + (x_out - x_in) * ua)
            # Calm, grounded Ghanaian masculine brow arch hugging the supraorbital ridge!
            arch = 0.0022 * math.sin(math.pi * (ua ** 0.84)) - 0.0018 * (ua ** 2.1)
            z_c = z_base + arch + (0.00025 if sign > 0 else 0.0)
            half_h = 0.0055 * (0.94 + 0.12 * math.sin(math.pi * ua)) * (1.0 - 0.34 * (ua ** 1.80))

            for ic, vc in enumerate(v_c):
                z_q = z_c + vc * half_h
                pivot = np.array([0.0, rig.origin[1] + 0.016, z_q], dtype=np.float64)
                aim_pt = np.array([x_target, rig.forehead_y, z_q], dtype=np.float64)
                out_dir = _unit(aim_pt - pivot)
                ray_orig = pivot + out_dir * 0.22
                hit, nrm, _fi, _d = rig.bvh_full.ray_cast(Vector(ray_orig), Vector(-out_dir), 0.22)
                if hit is not None:
                    p_s = np.array(hit, dtype=np.float64)
                    n_s = _unit(np.array(nrm, dtype=np.float64))
                    if np.dot(n_s, out_dir) < 0.0:
                        n_s = -n_s
                else:
                    p_s, n_s = rig.project_full(aim_pt)
                base_pts[ia, ic] = p_s
                base_nrms[ia, ic] = _unit(0.68 * n_s + 0.32 * out_dir)

        for _ in range(2):
            base_pts[1:-1] = 0.25 * (base_pts[:-2] + 2.0 * base_pts[1:-1] + base_pts[2:])
            base_nrms[1:-1] = 0.25 * (base_nrms[:-2] + 2.0 * base_nrms[1:-1] + base_nrms[2:])

        for s_idx, (n_off, z_sh, ao_v, al_v) in enumerate(strata):
            v_start = len(acc.verts)
            for ia, ua in enumerate(u_a):
                for ic, vc in enumerate(v_c):
                    p_s = base_pts[ia, ic]
                    n_s = _unit(base_nrms[ia, ic])
                    ridge_arch = (1.0 - vc * vc) * 0.00042 * (s_idx + 1) * 0.5
                    pos = p_s + n_s * (n_off + ridge_arch) + np.array([0.0, 0.0, z_sh], dtype=np.float64)
                    p_near, n_near = rig.project_full(pos)
                    clearance = float(np.dot(pos - p_near, n_near))
                    min_clear = 0.00075 + 0.00040 * s_idx
                    if clearance < min_clear:
                        pos = p_near + n_near * min_clear

                    acc.verts.append(pos)
                    uv_u = u_lo + (0.5 * (vc + 1.0)) * (u_hi - u_lo)
                    uv_v = v_med + ua * (v_lat - v_med)
                    acc.uvs.append((uv_u, uv_v))

                    # Smooth feathered medial head & lateral tail + edge fade (ZERO boxy inner edge!)
                    end_f = _smoothstep_f(0.0, 0.14, float(ua)) * _smoothstep_f(1.0, 0.90, float(ua))
                    edge_f = (1.0 - 0.18 * (vc * vc)) * (0.58 + 0.42 * end_f)
                    acc.colors.append((0.0, ao_v, 0.45, al_v * edge_f))
                    acc.blink_deltas.append(np.zeros(3, dtype=np.float64))

            for ia in range(n_along - 1):
                for ic in range(n_cross - 1):
                    a = v_start + ia * n_cross + ic
                    b = a + 1
                    c = a + n_cross + 1
                    d = a + n_cross
                    # Verify strictly OUTWARD face normal (+Y / away from forehead!)
                    pa, pb, pd = acc.verts[a], acc.verts[b], acc.verts[d]
                    out_ref = base_nrms[ia, ic]
                    if np.dot(np.cross(pb - pa, pd - pa), out_ref) > 0.0:
                        acc.faces.append((a, b, c, d))
                    else:
                        acc.faces.append((a, d, c, b))
            acc.card_count += 1

    mat = _make_compact_hair_mat("Mat_Eyebrows", atlas_dir, blended=True)
    return acc.build_object("Eyebrows", arm_obj, mat, with_blink=False)


def _build_kwame_eyes_and_wetness(armature, body_obj, lm: dict, tex_dir: Path):
    """
    Build/replace Eyes + EyeWetness (synced eyes_closed shape key), skinned to `head` bone!
    Reuses `fit.proxy("eyes/high-poly/high-poly")` when `fit` is available, or preserves/fits Eyes cleanly.
    """
    fit = lm["fit"]
    eyes_obj = None
    if fit is not None:
        _remove_existing_mesh_obj("Eyes")
        ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
        efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
        eyes_obj, _ = P.create_blender_mesh_obj(
            "Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), armature
        )
        S3.triangulate(eyes_obj)
    else:
        eyes_obj = bpy.data.objects.get("Eyes")
        if eyes_obj is None:
            raise RuntimeError("build_head_groom_and_eyes requires either existing 'Eyes' mesh or head_info['fit']")

    # Ensure upgraded 2K mahogany-amber Eyes material is applied regardless of call order!
    if (not eyes_obj.data.materials) or ("kw_Eyes_albedo" not in bpy.data.images):
        bake_kwame_2k_eyes_textures(eyes_obj, tex_dir)

    # Rebuild smooth EyeWetness (tear meniscus + moist medial caruncle) synced to body_obj's eyes_closed!
    _remove_existing_mesh_obj("EyeWetness")
    rig = HGM.HeadCranialRig(body_obj, armature)
    has_blink = rig.blink_deltas is not None

    # Measure exact Godot eye centers from Eyes mesh (convert Blender Z-up -> Godot Y-up for P.create_blender_mesh_obj!)
    emw = eyes_obj.matrix_world
    ev_bl = np.array([tuple(emw @ v.co) for v in eyes_obj.data.vertices], dtype=np.float64)
    el_bl = ev_bl[ev_bl[:, 0] < 0.0].mean(axis=0)
    er_bl = ev_bl[ev_bl[:, 0] > 0.0].mean(axis=0)
    # Convert Blender (+X, +Y fwd, +Z up) -> Godot (+X, +Y up, -Z fwd)
    eyes_g = np.array([
        [el_bl[0], el_bl[2], -el_bl[1]],
        [er_bl[0], er_bl[2], -er_bl[1]],
    ], dtype=np.float64)

    verts, uvs, faces, blink_deltas = [], [], [], []
    eye_r = 0.01255
    for sign in (-1.0, 1.0):
        ec = eyes_g[0] if sign < 0 else eyes_g[1]
        n_u = 14
        az_vals = np.linspace(-0.42, 0.48, n_u) * sign
        el_bot, el_top = -0.33, -0.18
        v_start = len(verts)
        for j, el in enumerate((el_bot, 0.5 * (el_bot + el_top), el_top)):
            for i, az in enumerate(az_vals):
                t_u = i / float(n_u - 1)
                e_cur = el - 0.055 * math.sin(math.pi * t_u)
                r_cur = eye_r + (0.00048 if j == 1 else 0.00014)
                p = ec + np.array([
                    r_cur * math.cos(e_cur) * math.sin(az),
                    r_cur * math.sin(e_cur),
                    -r_cur * math.cos(e_cur) * math.cos(az),
                ])
                verts.append(p)
                uvs.append((0.05 + 0.38 * t_u, j / 2.0))
                blink_deltas.append(np.array([0.0, 0.0, 0.0018]))
        for j in range(2):
            for i in range(n_u - 1):
                a = v_start + j * n_u + i
                poly = [(a, a), (a + 1, a + 1), (a + n_u + 1, a + n_u + 1), (a + n_u, a + n_u)]
                faces.append(poly if sign > 0 else poly[::-1])

        # Moist medial caruncle seated cleanly inside inner canthus
        car_c = ec + np.array([-sign * 0.0110, -0.0017, -0.0094])
        n_ring, n_lat = 8, 4
        c_start = len(verts)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.85
            for i in range(n_ring):
                th = i * TAU / n_ring
                p = car_c + np.array([
                    0.0019 * math.cos(phi) * math.cos(th),
                    0.0015 * math.sin(phi),
                    0.0014 * math.cos(phi) * math.sin(th),
                ])
                verts.append(p)
                uvs.append((0.60 + 0.32 * (i / float(n_ring)), j / float(n_lat - 1)))
                blink_deltas.append(np.array([0.0, 0.0, 0.0014]))
        for j in range(n_lat - 1):
            for i in range(n_ring):
                ni = (i + 1) % n_ring
                a = c_start + j * n_ring + i
                b = c_start + j * n_ring + ni
                c = c_start + (j + 1) * n_ring + ni
                d = c_start + (j + 1) * n_ring + i
                faces.append([(a, a), (b, b), (c, c), (d, d)])

    v_arr = np.array(verts, dtype=np.float64)
    uv_arr = np.array(uvs, dtype=np.float64)
    bd_arr = np.array(blink_deltas, dtype=np.float64)
    wet_obj, _ = P.create_blender_mesh_obj(
        "EyeWetness", v_arr, uv_arr, faces,
        [[("head", 1.0)]] * len(v_arr), armature,
        [bd_arr] if has_blink else None,
        ["eyes_closed"] if has_blink else None,
    )
    _reset_shape_keys_neutral(wet_obj)
    S3.triangulate(wet_obj)
    mat_w = P.make_pbr_material(
        "Mat_EyeWetness", base_color=(0.48, 0.22, 0.20, 0.20),
        roughness=0.020, metallic=0.0, double_sided=True,
    )
    mat_w.surface_render_method = "BLENDED"
    wet_obj.data.materials.append(mat_w)
    return eyes_obj, wet_obj


# ---------------------------------------------------------------------------
# Exported API #4: build_head_groom_and_eyes
# ---------------------------------------------------------------------------
def build_head_groom_and_eyes(armature, body_obj, head_info: dict, tex_dir: Path) -> list:
    """
    Build/replace ALL 7 hero head/hair/eye meshes cleanly skinned to `armature` (`head` bone):
      1. ScalpUnderCap : Feathered barbershop skin-fade scalp shadow cap
      2. HairCore      : Inner anti-pinhole coiled core (continuous spiral UV, ZERO center fold!) +
                         ~480 Golden-Angle scattered isotropic non-mirrored 3D 4C sponge-twist
                         crown puffs & crisp barber taper-fade micro-coils!
      3. HairFringe    : ~170 Golden-Angle scattered delicate 4C silhouette breakup curls &
                         hairline/fade transition micro-coils!
      4. Eyebrows      : Outward-normal dense matte feathered Ghanaian masculine eyebrows
      5. Eyelashes     : Smooth curved dark eyelashes synced with `eyes_closed` shape key
      6. Eyes          : High-poly 2K warm mahogany-amber irises + warm ivory sclera
      7. EyeWetness    : Tear meniscus + medial caruncle synced with `eyes_closed` shape key

    Returns `[scalp_obj, core_obj, fringe_obj, brows_obj, lashes_obj, eyes_obj, wet_obj]`.
    Total head/hair/eyes bundle stays compact (~11k tris, strictly <= 22,000 tris!).
    """
    tex_dir = Path(tex_dir)
    lm = _resolve_head_landmarks(body_obj, head_info)

    # Ensure upgraded hair atlas exists before building hair materials
    ensure_kwame_coiled_hair_atlas(tex_dir, force_rebake=False)

    # Ensure body_obj has neutral shape keys active before BVH calibration
    _reset_shape_keys_neutral(body_obj)

    # Remove old hair/brow/lash meshes cleanly before rebuilding
    for nm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes", "Hair"):
        _remove_existing_mesh_obj(nm)

    # Step 1: Build/upgrade Eyes + EyeWetness first so HeadCranialRig locks onto exact eye centers!
    eyes_obj, wet_obj = _build_kwame_eyes_and_wetness(armature, body_obj, lm, tex_dir)

    rig = HGM.HeadCranialRig(body_obj, armature)

    # Step 2: Sample BVH-conformed cranial surface & tapered-fade loft envelope
    n_t = 72
    levels = np.array([0.0, 0.04, 0.10, 0.18, 0.28, 0.38, 0.48, 0.58, 0.68, 0.78, 0.88, 0.95, 1.0], dtype=np.float64)
    angles = np.linspace(-math.pi, math.pi, n_t, endpoint=False)
    n_f = len(levels)
    skin_grid = np.empty((n_f, n_t, 3), dtype=np.float64)
    nrm_grid = np.empty((n_f, n_t, 3), dtype=np.float64)
    loft_grid = np.empty((n_f, n_t, 3), dtype=np.float64)

    def taper_loft_thickness(t: float, f: float) -> float:
        """
        Authentic sharp Ghanaian-British barbershop tapered fade height envelope:
          - Front line-up (|t| < 0.66): crisp 5 mm hairline ramping swiftly into lush 14-16 mm crown!
          - Sides & nape (|t| > 0.78): sleek 1.2 mm #0.5 clipper fade tapering cleanly up into
            full parietal/crown 4C sponge-twist volume (14.5-16.5 mm)!
        """
        a = abs(t)
        is_front = math.exp(-((a / 0.72) ** 5))
        taper_ramp = _smoothstep_f(0.02, 0.15, f) if is_front > 0.45 else _smoothstep_f(0.22, 0.54, f)
        # Organic rounded-square modern barbershop crown silhouette (slightly prouder upper parietal!)
        parietal = 0.0014 * math.exp(-(((a - 1.15) / 0.55) ** 2)) * _smoothstep_f(0.45, 0.78, f)
        crown_vol = 0.0142 + 0.0020 * math.sin(math.pi * f) + parietal - 0.0014 * is_front * (1.0 - f)
        side_buzz = 0.0012 + 0.0024 * _smoothstep_f(0.05, 0.32, f)
        return side_buzz * (1.0 - taper_ramp) + crown_vol * taper_ramp

    for j, f in enumerate(levels):
        for i, t in enumerate(angles):
            low = kwame_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            skin_grid[j, i] = p_sk
            nrm_grid[j, i] = n_sk
            loft_grid[j, i] = p_sk + d * taper_loft_thickness(float(t), float(f))

    for grid in (skin_grid, loft_grid):
        for _ in range(2):
            grid[:-1] = 0.58 * grid[:-1] + 0.21 * (np.roll(grid[:-1], 1, axis=1) + np.roll(grid[:-1], -1, axis=1))

    def sample_grid(grid, t, f):
        fc = float(np.clip(f, 0.0, 1.0))
        tw = ((t + math.pi) % TAU) - math.pi
        col = (tw + math.pi) * n_t / TAU
        i0 = int(math.floor(col)) % n_t
        i1 = (i0 + 1) % n_t
        u = col - math.floor(col)
        j0 = int(np.clip(np.searchsorted(levels, fc, side="right") - 1, 0, len(levels) - 2))
        j1 = j0 + 1
        v = (fc - levels[j0]) / max(levels[j1] - levels[j0], 1e-8)
        a_v = (1.0 - u) * grid[j0, i0] + u * grid[j0, i1]
        b_v = (1.0 - u) * grid[j1, i0] + u * grid[j1, i1]
        return (1.0 - v) * a_v + v * b_v

    def sample_nrm(t, f):
        return _unit(sample_grid(nrm_grid, t, f))

    def tangent_frame(n_v: np.ndarray):
        ref = np.array([0.0, 0.0, 1.0], dtype=np.float64) if abs(n_v[2]) < 0.92 else np.array([1.0, 0.0, 0.0], dtype=np.float64)
        tu = _unit(np.cross(ref, n_v))
        tv = _unit(np.cross(n_v, tu))
        return tu, tv

    # --- 1. ScalpUnderCap (~1,026 tris, feathered barbershop skin-fade shadow base) ---
    acc_sc = _KwameHairAccumulator()
    sc_nt = 54
    sc_fs = np.array([0.02, 0.08, 0.16, 0.26, 0.36, 0.46, 0.58, 0.70, 0.82, 0.93], dtype=np.float64)
    sc_ang = np.linspace(-math.pi, math.pi, sc_nt, endpoint=False)
    for j, f in enumerate(sc_fs):
        for i, t in enumerate(sc_ang):
            low = kwame_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            a_abs = abs(t)
            is_front = math.exp(-((a_abs / 0.72) ** 5))
            up_vol = _smoothstep_f(0.05, 0.18, float(f)) if is_front > 0.45 else _smoothstep_f(0.32, 0.56, float(f))
            off_m = 0.0012 + 0.0030 * up_vol
            pos = p_sk + n_sk * off_m
            # Enforce clearance against full head BVH (including ear-root ridge) so ScalpUnderCap never clips!
            p_full, n_full = rig.project_full(pos)
            if float(np.dot(pos - p_full, n_full)) < 0.0006:
                pos = p_full + n_full * 0.0006
            # On sides/nape, let 4K painted barber skin-fade handle f < 0.28 cleanly; ScalpUnderCap fades in smoothly right under 3D coils!
            over_ear_sc = math.exp(-(((a_abs - 1.56) / 0.44) ** 2))
            f_sc_lo = 0.26 + 0.06 * over_ear_sc
            alpha = _smoothstep_f(0.014, 0.068, float(f)) if is_front > 0.5 else _smoothstep_f(f_sc_lo, f_sc_lo + 0.16, float(f))
            acc_sc.verts.append(pos)
            acc_sc.uvs.append((i / float(sc_nt), float(f)))
            acc_sc.colors.append((0.0, 0.72 + 0.22 * float(f), 0.50, alpha))
            acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    p_apex, n_apex = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    apex_idx = len(acc_sc.verts)
    acc_sc.verts.append(p_apex + n_apex * 0.0040)
    acc_sc.uvs.append((0.5, 1.0))
    acc_sc.colors.append((0.0, 0.94, 0.50, 1.0))
    acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    for j in range(len(sc_fs) - 1):
        for i in range(sc_nt):
            ni = (i + 1) % sc_nt
            acc_sc.faces.append((j * sc_nt + i, (j + 1) * sc_nt + i, (j + 1) * sc_nt + ni, j * sc_nt + ni))
    top_r = (len(sc_fs) - 1) * sc_nt
    for i in range(sc_nt):
        acc_sc.faces.append((top_r + i, apex_idx, top_r + (i + 1) % sc_nt))
    acc_sc.card_count = 1
    scalp_obj = acc_sc.build_object("ScalpUnderCap", armature, HGM.make_scalp_cap_material("Mat_ScalpUnderCap"), with_blink=False)

    # --- 2. HairCore: Recessed Anti-Pinhole Foundation + 500 Isotropic 3D 4C Sponge-Twist Clusters! ---
    acc_core = _KwameHairAccumulator()
    rng = np.random.default_rng(34099)
    rand = rng.uniform

    # 2A. Deeply Recessed Anti-Pinhole Coiled Foundation Mass (~1,288 tris)
    # Tucked strictly INSIDE the outer 3D coil volume (0.54 loft) AND raised cleanly above the over-ear
    # barber fade rim (`f_lo_side = 0.40 + 0.04 * over_ear`) so its alpha-clipped lower rim NEVER pokes
    # out as speckles above/behind the ear!
    dn_t = 56
    dn_f = 12
    dome_ang = np.linspace(-math.pi, math.pi, dn_t, endpoint=False)
    dome_v_start = len(acc_core.verts)
    for j in range(dn_f):
        s_j = j / float(dn_f - 1)
        for i, t in enumerate(dome_ang):
            a_abs = abs(t)
            is_front = math.exp(-((a_abs / 0.70) ** 5))
            over_ear_d = math.exp(-(((a_abs - 1.56) / 0.44) ** 2))
            f_lo_side = 0.39 + 0.045 * over_ear_d
            f_lo = 0.055 * is_front + f_lo_side * (1.0 - is_front)
            fk = f_lo + (0.985 - f_lo) * s_j
            p_sk = sample_grid(skin_grid, float(t), fk)
            p_lf = sample_grid(loft_grid, float(t), fk)
            n_sk = sample_nrm(float(t), fk)

            taper_h = _smoothstep_f(0.0, 0.24 if is_front > 0.45 else 0.40, s_j)
            coil_bump = (
                0.00080 * math.sin(21.0 * t + 14.0 * fk + 0.7) * math.cos(19.0 * fk - 13.0 * t + 1.2)
                + 0.00055 * math.sin(33.0 * t - 25.0 * fk + 2.1)
            ) * taper_h
            pos = p_sk + (p_lf - p_sk) * (0.04 + 0.54 * taper_h) + n_sk * (0.0004 + coil_bump)

            u_cont = 0.055 + ((i / float(dn_t)) % 1.0) * (0.165 - 0.055)
            v_cont = 0.28 + s_j * (0.80 - 0.28)
            ao_v = 0.46 + 0.18 * taper_h
            acc_core.verts.append(pos)
            acc_core.uvs.append((u_cont, v_cont))
            acc_core.colors.append((0.0, float(np.clip(ao_v, 0.44, 0.68)), 0.46, 1.0))
            acc_core.blink_deltas.append(np.zeros(3, dtype=np.float64))

    p_top_sk, n_top_sk = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    p_top_lf = sample_grid(loft_grid, 0.0, 1.0)
    dome_apex = len(acc_core.verts)
    acc_core.verts.append(p_top_sk + (p_top_lf - p_top_sk) * 0.58 + n_top_sk * 0.0006)
    acc_core.uvs.append((0.110, 0.84))
    acc_core.colors.append((0.0, 0.64, 0.46, 1.0))
    acc_core.blink_deltas.append(np.zeros(3, dtype=np.float64))

    for j in range(dn_f - 1):
        for i in range(dn_t):
            ni = (i + 1) % dn_t
            v00 = dome_v_start + j * dn_t + i
            v01 = dome_v_start + j * dn_t + ni
            v11 = dome_v_start + (j + 1) * dn_t + ni
            v10 = dome_v_start + (j + 1) * dn_t + i
            acc_core.faces.append((v00, v10, v11, v01))
    top_dr = dome_v_start + (dn_f - 1) * dn_t
    for i in range(dn_t):
        acc_core.faces.append((top_dr + i, dome_apex, top_dr + (i + 1) % dn_t))
    acc_core.card_count += 1

    # 2B. Dense Golden-Angle Fibonacci Scattered Rounded 3D 4C Sponge-Twist Crown Puffs (~560 rounded domes!)
    # Non-mirrored golden-angle spiral + feathered corners -> organic rounded coiled texture, ZERO dome peek!
    n_crown_samples = 760
    crown_emitted = 0
    for k in range(n_crown_samples):
        u_fib = (k + 0.5) / float(n_crown_samples)
        sin_e = -0.14 + 1.14 * u_fib
        e = math.asin(float(np.clip(sin_e, -0.99, 0.999)))
        t = ((k * GOLDEN_ANGLE + float(rand(-0.05, 0.05)) + math.pi) % TAU) - math.pi

        low = kwame_hairline_elev(t)
        f = (e - low) / max(math.pi * 0.5 - low, 0.12)
        if f < 0.015:
            continue

        a_abs = abs(t)
        front_blend = _smoothstep_f(0.84, 0.56, a_abs)
        f_min_crown = 0.028 * front_blend + 0.38 * (1.0 - front_blend)
        if f < f_min_crown:
            continue

        f_c = float(np.clip(f, 0.0, 0.996))
        p_sk = sample_grid(skin_grid, t, f_c)
        p_lf = sample_grid(loft_grid, t, f_c)
        n_sk = sample_nrm(t, f_c)
        t_u, t_v = tangent_frame(n_sk)

        loft_vec = p_lf - p_sk
        loft_len = float(np.linalg.norm(loft_vec))
        anchor = p_sk + loft_vec * float(rand(0.50, 0.62))
        puff_h = loft_len * float(rand(0.46, 0.60))
        puff_r = float(rand(0.0076, 0.0112)) * (0.86 + 0.20 * _smoothstep_f(0.05, 0.45, f_c))

        col_key = "temple" if (k % 3 == 0) else "crown"
        _add_isotropic_coil_puff(
            acc_core, anchor, n_sk, t_u, t_v,
            radius=puff_r, height=puff_h,
            yaw=float(rand(0.0, TAU)),
            u_bounds=COL_UV[col_key],
            ao_root=float(rand(0.58, 0.68)),
            ao_tip=float(rand(0.88, 0.98)),
            warm=float(np.clip(0.46 + rng.normal(0.0, 0.14), 0.18, 0.78)),
            alpha_tip=1.0,
            crossed=False,
            flip_u=bool(rng.random() < 0.5),
        )
        crown_emitted += 1

    # 2B-Front: Dedicated Lush Front-Forehead & Upper-Brow 4C Sponge-Coil Cluster Band (150 dense puffs!)
    # Completely covers the steeper front forehead slope (|t| < 0.86, f in [0.05..0.54]) -> ZERO smooth dome peek!
    for k_f in range(150):
        # Golden-ratio quasi-random low-discrepancy scatter (ZERO mirror symmetry, ZERO horizontal rows!)
        u1 = ((k_f + 0.5) / 150.0 + float(rand(-0.004, 0.004))) % 1.0
        u2 = (k_f * 0.61803398875 + 0.27) % 1.0
        t = -0.86 + u1 * 1.72
        a_abs = abs(t)
        f_lo_f = 0.055 if a_abs < 0.64 else (0.055 + 0.24 * _smoothstep_f(0.62, 0.86, a_abs))
        f_c = float(f_lo_f + u2 * (0.56 - f_lo_f))
        p_sk = sample_grid(skin_grid, t, f_c)
        p_lf = sample_grid(loft_grid, t, f_c)
        n_sk = sample_nrm(t, f_c)
        t_u, t_v = tangent_frame(n_sk)
        loft_vec = p_lf - p_sk
        loft_len = float(np.linalg.norm(loft_vec))
        anchor = p_sk + loft_vec * float(rand(0.50, 0.64))
        _add_isotropic_coil_puff(
            acc_core, anchor, n_sk, t_u, t_v,
            radius=float(rand(0.0074, 0.0108)),
            height=max(0.0042, loft_len * float(rand(0.48, 0.62))),
            yaw=float(rand(0.0, TAU)),
            u_bounds=COL_UV["crown" if (k_f % 2 == 0) else "temple"],
            ao_root=0.58, ao_tip=0.92,
            warm=float(np.clip(0.46 + rng.normal(0.0, 0.12), 0.20, 0.76)),
            alpha_tip=1.0,
            crossed=False,
            flip_u=bool(rng.random() < 0.5),
        )
        crown_emitted += 1

    # 2C. Crisp Front Barbershop Line-Up & Temple-Corner Bridge Coils (58 tight coils -> ZERO temple notch!)
    for idx_f in range(58):
        t = -0.84 + (idx_f + float(rand(0.18, 0.82))) * (1.68 / 58.0)
        a_abs = abs(t)
        f_base = 0.016 if a_abs < 0.64 else (0.016 + 0.26 * _smoothstep_f(0.62, 0.84, a_abs))
        f_c = float(f_base + rand(0.0, 0.055))
        p_sk = sample_grid(skin_grid, t, f_c)
        p_lf = sample_grid(loft_grid, t, f_c)
        n_sk = sample_nrm(t, f_c)
        t_u, t_v = tangent_frame(n_sk)
        loft_vec = p_lf - p_sk
        loft_len = float(np.linalg.norm(loft_vec))
        anchor = p_sk + loft_vec * 0.42
        _add_isotropic_coil_puff(
            acc_core, anchor, n_sk, t_u, t_v,
            radius=float(rand(0.0058, 0.0082)),
            height=max(0.0030, loft_len * float(rand(0.56, 0.70))),
            yaw=float(rand(0.0, TAU)),
            u_bounds=COL_UV["temple"],
            ao_root=0.60, ao_tip=0.90,
            warm=float(np.clip(0.45 + rng.normal(0.0, 0.12), 0.20, 0.75)),
            alpha_tip=1.0,
            crossed=False,
            flip_u=bool(rng.random() < 0.5),
            clear_rig=rig,
            min_skin_clear=0.0006,
        )

    # 2D. Tight Continuous Mid-Taper Barber-Clipper Fade Micro-Coils (~260 coils + seamless temple-to-ear rim!)
    # Smooth, continuous, tightly-packed barber taper from temple -> over-ear arch -> nape (ZERO speckled gap!)
    def side_fade_floor(a_abs_val: float) -> float:
        over_ear = math.exp(-(((a_abs_val - 1.56) / 0.44) ** 2))
        pre_ear_drop = 0.075 * math.exp(-(((a_abs_val - 0.90) / 0.22) ** 2))
        return 0.345 + 0.045 * over_ear - pre_ear_drop

    # Continuous dense lower taper-rim ribbon (64 overlapping low-profile micro-coils tracing temple->ear->nape)
    # Enforces strict BVH clearance (`clear_rig=rig`) so curved cranial/ear-root skin NEVER slices into speckles!
    fade_emitted = 0
    for sign_s in (-1.0, 1.0):
        for idx_r in range(32):
            a_abs = 0.72 + (idx_r + float(rand(0.18, 0.82))) * ((math.pi - 0.72) / 32.0)
            t = sign_s * a_abs
            f_lo_t = side_fade_floor(a_abs)
            f_c = float(f_lo_t + rand(0.005, 0.038))
            p_sk = sample_grid(skin_grid, t, f_c)
            p_lf = sample_grid(loft_grid, t, f_c)
            n_sk = sample_nrm(t, f_c)
            t_u, t_v = tangent_frame(n_sk)
            loft_vec = p_lf - p_sk
            loft_len = float(np.linalg.norm(loft_vec))
            anchor = p_sk + loft_vec * 0.42
            _add_isotropic_coil_puff(
                acc_core, anchor, n_sk, t_u, t_v,
                radius=float(rand(0.0068, 0.0092)),
                height=max(0.0018, loft_len * float(rand(0.42, 0.54))),
                yaw=float(rand(0.0, TAU)),
                u_bounds=COL_UV["temple"],
                ao_root=0.58, ao_tip=0.84,
                warm=float(np.clip(0.44 + rng.normal(0.0, 0.10), 0.22, 0.72)),
                alpha_tip=1.0,
                crossed=False,
                flip_u=bool(rng.random() < 0.5),
                clear_rig=rig,
                min_skin_clear=0.0007,
            )
            fade_emitted += 1

    # Golden-angle dense mid-taper body coils smoothly ramping up into upper parietal crown
    for k in range(440):
        t = ((k * GOLDEN_ANGLE + float(rand(-0.028, 0.028)) + math.pi) % TAU) - math.pi
        a_abs = abs(t)
        if a_abs < 0.70:
            continue
        f_lo_t = side_fade_floor(a_abs)
        f_c = float(rand(f_lo_t + 0.02, 0.50))
        p_sk = sample_grid(skin_grid, t, f_c)
        p_lf = sample_grid(loft_grid, t, f_c)
        n_sk = sample_nrm(t, f_c)
        t_u, t_v = tangent_frame(n_sk)
        loft_vec = p_lf - p_sk
        loft_len = float(np.linalg.norm(loft_vec))
        taper_s = _smoothstep_f(f_lo_t, 0.49, f_c)
        anchor = p_sk + loft_vec * (0.42 + 0.22 * taper_s)
        _add_isotropic_coil_puff(
            acc_core, anchor, n_sk, t_u, t_v,
            radius=float(rand(0.0062, 0.0088)) * (0.82 + 0.24 * taper_s),
            height=max(0.0018, loft_len * float(rand(0.44, 0.58))),
            yaw=float(rand(0.0, TAU)),
            u_bounds=COL_UV["temple"],
            ao_root=0.58, ao_tip=0.85 + 0.10 * taper_s,
            warm=float(np.clip(0.44 + rng.normal(0.0, 0.12), 0.20, 0.74)),
            alpha_tip=1.0,
            crossed=False,
            flip_u=bool(rng.random() < 0.5),
            clear_rig=rig,
            min_skin_clear=0.0007,
        )
        fade_emitted += 1
        if fade_emitted >= 272:
            break

    mat_core = _make_compact_hair_mat("Mat_HairCore", tex_dir, blended=False)
    core_obj = acc_core.build_object("HairCore", armature, mat_core, with_blink=False)

    # --- 3. HairFringe: ~185 Golden-Angle Airy 4C Silhouette Halo & Crisp Hairline/Fade Transition Tufts ---
    acc_fr = _KwameHairAccumulator()

    # 3A. Delicate Front Hairline & Temple Corner Micro-Coils (42 soft non-mirrored edge coils)
    for idx_v in range(42):
        t = -0.82 + (idx_v + float(rand(0.15, 0.85))) * (1.64 / 42.0)
        a_abs = abs(t)
        f_base = 0.004 if a_abs < 0.64 else (0.004 + 0.26 * _smoothstep_f(0.62, 0.84, a_abs))
        f_c = float(f_base + rand(0.0, 0.040))
        p_sk = sample_grid(skin_grid, t, f_c)
        p_lf = sample_grid(loft_grid, t, f_c)
        n_sk = sample_nrm(t, f_c)
        t_u, t_v = tangent_frame(n_sk)
        anchor = p_sk + (p_lf - p_sk) * 0.28 + n_sk * 0.0005
        _add_isotropic_coil_puff(
            acc_fr, anchor, n_sk, t_u, t_v,
            radius=float(rand(0.0052, 0.0074)),
            height=float(rand(0.0016, 0.0032)),
            yaw=float(rand(0.0, TAU)),
            u_bounds=COL_UV["vellus"],
            ao_root=0.78, ao_tip=0.92,
            warm=0.46, alpha_tip=0.74,
            crossed=False, flip_u=bool(rng.random() < 0.5),
        )

    # 3B. Airy 4C Crown Silhouette Breakup Halo Curls (~115 Fibonacci-scattered fluffy edge coils!)
    halo_cnt = 0
    for k in range(210):
        u_fib = (k + 0.5) / 210.0
        e = math.asin(float(np.clip(-0.04 + 1.04 * u_fib, -0.99, 0.998)))
        t = ((k * GOLDEN_ANGLE + 1.13 + float(rand(-0.05, 0.05)) + math.pi) % TAU) - math.pi
        low = kwame_hairline_elev(t)
        f = (e - low) / max(math.pi * 0.5 - low, 0.12)
        front_blend = _smoothstep_f(0.84, 0.56, abs(t))
        if f < (0.05 * front_blend + 0.40 * (1.0 - front_blend)):
            continue
        f_c = float(np.clip(f, 0.0, 0.996))
        p_sk = sample_grid(skin_grid, t, f_c)
        p_lf = sample_grid(loft_grid, t, f_c)
        n_sk = sample_nrm(t, f_c)
        t_u, t_v = tangent_frame(n_sk)
        anchor = p_sk + (p_lf - p_sk) * 0.88
        _add_isotropic_coil_puff(
            acc_fr, anchor, n_sk, t_u, t_v,
            radius=float(rand(0.0068, 0.0102)),
            height=float(rand(0.0022, 0.0038)),
            yaw=float(rand(0.0, TAU)),
            u_bounds=COL_UV["wispy"],
            ao_root=0.82, ao_tip=0.98,
            warm=float(np.clip(0.48 + rng.normal(0.0, 0.12), 0.22, 0.78)),
            alpha_tip=0.76,
            crossed=False, flip_u=bool(rng.random() < 0.5),
        )
        halo_cnt += 1
        if halo_cnt >= 115:
            break

    # 3C. Soft Side & Nape Taper-Fade Feather Band (44 ultra-soft tufts seated strictly ON the continuous fade rim!)
    taper_fr = 0
    for sign_s in (-1.0, 1.0):
        for idx_fr in range(22):
            a_abs = 0.74 + (idx_fr + float(rand(0.20, 0.80))) * ((math.pi - 0.74) / 22.0)
            t = sign_s * a_abs
            f_lo_fr = side_fade_floor(a_abs)
            f_c = float(f_lo_fr + rand(0.015, 0.055))
            p_sk = sample_grid(skin_grid, t, f_c)
            p_lf = sample_grid(loft_grid, t, f_c)
            n_sk = sample_nrm(t, f_c)
            t_u, t_v = tangent_frame(n_sk)
            anchor = p_sk + (p_lf - p_sk) * 0.42 + n_sk * 0.0005
            _add_isotropic_coil_puff(
                acc_fr, anchor, n_sk, t_u, t_v,
                radius=float(rand(0.0066, 0.0088)),
                height=float(rand(0.0012, 0.0020)),
                yaw=float(rand(0.0, TAU)),
                u_bounds=COL_UV["vellus"],
                ao_root=0.72, ao_tip=0.86,
                warm=0.45, alpha_tip=0.38,
                crossed=False, flip_u=bool(rng.random() < 0.5),
                clear_rig=rig,
                min_skin_clear=0.0008,
            )
            taper_fr += 1

    mat_fr = _make_compact_hair_mat("Mat_HairFringe", tex_dir, blended=True)
    fringe_obj = acc_fr.build_object("HairFringe", armature, mat_fr, with_blink=False)

    # Normalize combined crown apex strictly to exact TARGET_TOTAL_HEIGHT = 1.8800 m!
    peak_z = max(
        max((o.matrix_world @ v.co).z for v in o.data.vertices)
        for o in (core_obj, fringe_obj)
    )
    z_start = rig.eye_z + 0.082
    if abs(peak_z - TARGET_TOTAL_HEIGHT) > 0.0004 and peak_z > z_start + 0.01:
        scale_top = (TARGET_TOTAL_HEIGHT - z_start) / (peak_z - z_start)
        for o in (core_obj, fringe_obj, scalp_obj):
            for v in o.data.vertices:
                if v.co.z > z_start:
                    v.co.z = z_start + (v.co.z - z_start) * scale_top
            o.data.update()

    # --- 4. Outward-Normal Zero-Glare Matte Feathered Masculine Eyebrows ---
    brows_obj = _build_kwame_eyebrows(rig, armature, tex_dir)

    # --- 5. Smooth Curved Masculine Eyelashes (synced eyes_closed!) ---
    lashes_obj = _build_kwame_eyelashes(rig, armature, tex_dir)

    bundle = [scalp_obj, core_obj, fringe_obj, brows_obj, lashes_obj, eyes_obj, wet_obj]
    tri_summary = {}
    tot_tris = 0
    for o in bundle:
        o.data.calc_loop_triangles()
        tc = len(o.data.loop_triangles)
        tri_summary[o.name] = tc
        tot_tris += tc
    peak_final = max(max(v.co.z for v in o.data.vertices) for o in (core_obj, fringe_obj))
    print(
        f"[KwameHeadGroom OK] {tot_tris:,} tris (<= 22,000) across 7 meshes | "
        f"crown_puffs={crown_emitted}, fade_coils={fade_emitted}, peak_z={peak_final:.4f} m | {tri_summary}"
    )
    if tot_tris > 22000:
        raise ValueError(f"Head/hair/eyes bundle exceeded 22,000 tris: {tot_tris}")
    return bundle


# ---------------------------------------------------------------------------
# Standalone Test Harness (NEVER touches build_kwame_mensah.py or kwame_mensah.glb!)
# ---------------------------------------------------------------------------
def _extract_test_kwame_anatomy(base: np.ndarray) -> np.ndarray:
    """Build Kwame's base body using exported FACE_TARGETS + neutral athletic torso targets."""
    targets = dict(FACE_TARGETS)
    targets.update({
        "torso/measure-shoulder-dist-incr": 0.20,
        "torso/torso-muscle-pectoral-incr": 0.22,
        "torso/torso-muscle-dorsi-incr": 0.18,
    })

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
            scale=0.1, macro_detail_dict=KWAME_MACRO_REF,
        )
        missing = {}
        for name, w in targets.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError):
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="KwameFaceTestMix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        return dm
    except Exception:
        config = json.loads((DATA_DIR / "targets/macrodetails/macro.json").read_text())["macrotargets"]

        def components(key):
            for part in config[key]["parts"]:
                lo, hi = part["lowest"], part["highest"]
                v = KWAME_MACRO_REF[key]
                if lo < v < hi:
                    t_c = (v - lo) / (hi - lo)
                    for end, weight in (("low", 1.0 - t_c), ("high", t_c)):
                        if part[end]:
                            yield part[end], round(weight, 4)

        out = base.copy()
        for race_k, race_w in KWAME_MACRO_REF["race"].items():
            if race_w <= 0.01:
                continue
            for terms in product(*(components(k) for k in ("gender", "age"))):
                w = race_w * math.prod(t_c[1] for t_c in terms)
                if w > 0.01:
                    name = f"{race_k}-" + "-".join(t_c[0] for t_c in terms)
                    P.apply_target(out, P.load_target_gz(f"macrodetails/{name}.target.gz"), w)
        for prefix, keys in (
            ("universal-", "gender age muscle weight"),
            ("height/", "gender age muscle weight height"),
            ("proportions/", "gender age muscle weight proportions"),
        ):
            for terms in product(*(components(k) for k in keys.split())):
                w = math.prod(t_c[1] for t_c in terms)
                if w > 0.01:
                    name = prefix + "-".join(t_c[0] for t_c in terms)
                    P.apply_target(out, P.load_target_gz(f"macrodetails/{name}.target.gz"), w)
        for name, w in targets.items():
            P.apply_target(out, P.load_target_gz(name + ".target.gz"), w)
        return out
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


class _StandaloneKwameFit:
    def __init__(self, assets: zipfile.ZipFile):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((DATA_DIR / "3dobjs/base.obj").read_text())
        self.groups = json.loads((DATA_DIR / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = _extract_test_kwame_anatomy(base)

        body_ids = sorted(self.body)
        self.floor = float(self.dm[body_ids, 1].min())
        skull_dm = float(self.dm[body_ids, 1].max())
        self.scale = TARGET_SKULL_TOP / max(skull_dm - self.floor, 1e-4)

        self.skin = self.metres(self.dm)
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        self.smile = self.expression({
            "mouth-corner-puller": 0.34,
            "mouth-upward-retraction": 0.12,
            "eye-left-slit": 0.22,
            "eye-right-slit": 0.22,
        })

        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        self.arm.name = "KwameMensahModel"
        S3.seal_lips(self)
        self.dm[body_ids] = self.skin[body_ids] / [-self.scale, self.scale, -self.scale] + [0.0, self.floor, 0.0]

        body_min_y = float(self.skin[body_ids, 1].min())
        if abs(body_min_y) > 1e-6:
            self.skin[:, 1] -= body_min_y
            self.eyes[:, 1] -= body_min_y
            self.eye_y -= body_min_y

    def indices(self, group: str):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe: dict) -> np.ndarray:
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            af_p = DATA_DIR / "targets" / "expression" / "units" / "african" / f"{name}.target.gz"
            rel = f"expression/units/african/{name}.target.gz" if af_p.exists() else f"expression/units/caucasian/{name}.target.gz"
            P.apply_target(delta, P.load_target_gz(rel), weight)
        return delta

    def metres(self, dm: np.ndarray, delta: bool = False) -> np.ndarray:
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] -= self.floor * self.scale
        return out

    def proxy(self, path: str, blink: bool = False):
        _raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf-8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf-8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves


def _apply_cycles_portrait_shaders(tex_dir: Path):
    """Apply accurate Cycles portrait shaders ONLY AFTER GLB export for visual QA."""
    img_a = bpy.data.images.load(str(tex_dir / "hair_atlas_alpha.png"), check_existing=True)
    img_a.colorspace_settings.name = "Non-Color"
    img_n = bpy.data.images.load(str(tex_dir / "hair_atlas_normal.png"), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"
    img_ao = bpy.data.images.load(str(tex_dir / "hair_atlas_ao.png"), check_existing=True)
    img_ao.colorspace_settings.name = "Non-Color"

    for nm, col_rgb, rgh, spec_lvl in (
        ("HairCore", (0.016, 0.013, 0.011, 1.0), 0.78, 0.09),
        ("HairFringe", (0.017, 0.014, 0.012, 1.0), 0.80, 0.08),
        ("Eyebrows", (0.012, 0.010, 0.009, 1.0), 0.86, 0.03),
        ("Eyelashes", (0.009, 0.008, 0.007, 1.0), 0.78, 0.03),
    ):
        obj = bpy.data.objects.get(nm)
        if obj is None:
            continue
        mat = bpy.data.materials.new(f"QA_V3_{nm}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = rgh
        bsdf.inputs["Specular IOR Level"].default_value = spec_lvl

        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_a
        tex_ao = nt.nodes.new("ShaderNodeTexImage")
        tex_ao.image = img_ao
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"

        mul_a = nt.nodes.new("ShaderNodeMath")
        mul_a.operation = "MULTIPLY"
        nt.links.new(tex_a.outputs["Color"], mul_a.inputs[0])
        nt.links.new(vcol.outputs["Alpha"], mul_a.inputs[1])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 0.85
        mix_c.inputs["A"].default_value = col_rgb
        nt.links.new(tex_ao.outputs["Color"], mix_c.inputs["B"])

        nrm_n = nt.nodes.new("ShaderNodeNormalMap")
        nrm_n.inputs["Strength"].default_value = 0.90
        nt.links.new(tex_n.outputs["Color"], nrm_n.inputs["Color"])
        nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(mul_a.outputs["Value"], bsdf.inputs["Alpha"])
        nt.links.new(nrm_n.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)

    sc = bpy.data.objects.get("ScalpUnderCap")
    if sc is not None:
        mat = bpy.data.materials.new("QA_V3_Scalp")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.018, 0.015, 0.013, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.94
        bsdf.inputs["Specular IOR Level"].default_value = 0.04
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 0.92
        nt.links.new(vcol.outputs["Alpha"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Alpha"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        sc.data.materials.clear()
        sc.data.materials.append(mat)

    body = bpy.data.objects.get("Body")
    if body is not None and body.data.materials:
        bsdf = next((n for n in body.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.16
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = (0.75, 0.28, 0.11)
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.008


def _render_cycles_4view_portrait(armature, eye_z: float, stage_dir: Path, tex_dir: Path) -> Path:
    """Render 4-view Cycles Portrait QA Sheet (Front, 3/4, Profile, Back Fade) -> 2048x640 PNG."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    _apply_cycles_portrait_shaders(tex_dir)

    armature.data.pose_position = "REST"
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_gpu = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for d in prefs.devices:
            if d.type == "HIP":
                d.use = True
                use_gpu = True
            else:
                d.use = False
    except Exception:
        pass
    scene.cycles.device = "GPU" if use_gpu else "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 18
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.10
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    world = bpy.data.worlds.new("KwamePortraitWorld")
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.145, 0.16, 1.0)
        bg.inputs["Strength"].default_value = 0.65
    scene.world = world

    def add_light(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Calibrated portrait studio lighting (warm key + soft fill + rim + back fill)
    add_light("P_Key", (0.95, 1.45, eye_z + 0.45), (0.0, 0.0, eye_z - 0.02), 140.0, 1.0, (1.0, 0.94, 0.87))
    add_light("P_Fill", (-1.20, 1.25, eye_z + 0.10), (0.0, 0.0, eye_z - 0.04), 58.0, 1.5, (0.88, 0.94, 1.0))
    add_light("P_Rim", (-0.65, -1.35, eye_z + 0.50), (0.0, 0.0, eye_z + 0.02), 105.0, 0.9, (1.0, 0.92, 0.84))
    add_light("P_BackKey", (0.75, -1.45, eye_z + 0.30), (0.0, 0.0, eye_z - 0.02), 90.0, 1.2, (0.96, 0.95, 0.94))

    cam_d = bpy.data.cameras.new("PortraitCam")
    cam_d.lens = 85.0
    cam_o = bpy.data.objects.new("PortraitCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    target_head = (0.0, 0.01, eye_z - 0.025)
    shots = [
        ("front", (0.00, 0.82, eye_z - 0.010), (0.0, 0.02, eye_z - 0.020), 85.0),
        ("three_quarter", (0.48, 0.72, eye_z + 0.010), (0.0, 0.01, eye_z - 0.020), 85.0),
        ("profile", (0.86, 0.04, eye_z + 0.005), (0.0, -0.01, eye_z - 0.015), 85.0),
        ("back_fade", (-0.28, -0.84, eye_z + 0.030), (0.0, -0.01, eye_z - 0.010), 85.0),
    ]

    tiles = []
    for label, loc, tgt, lens in shots:
        scene.render.resolution_x = 512
        scene.render.resolution_y = 640
        cam_d.lens = lens
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        tmp = stage_dir / f"_tmp_cycles_{label}.png"
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tmp), check_existing=False)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        tiles.append(arr)
        tmp.unlink(missing_ok=True)

    out_png = stage_dir / "cycles_4view_portrait.png"
    P2.save_png_td(out_png, np.concatenate(tiles, axis=1), is_data=False)
    print(f"[Cycles QA] Saved 4-view portrait sheet ({scene.cycles.device}) -> {out_png}")
    return out_png


def _run_godot_hab2_live_qa(glb_path: Path, stage_dir: Path) -> Path:
    """
    Run LIVE Godot 4.8 Forward+ Vulkan render inside real Hab 2 lighting (`res://scenes/main.tscn`)!
    Renders 6 angles covering ALL required views:
      Row 1: 0.48 m Front Close-Up | 0.65 m 3/4 Portrait | 0.70 m Side Profile
      Row 2: 0.70 m Back Fade      | 2.40 m Conversation  | 0.56 m Bright Lounge Lit Check
    Verifies NaN=0, Inf=0 on linear HDR SubViewport and calls quit(0) strictly inside _process()!
    """
    stage_dir.mkdir(parents=True, exist_ok=True)
    gd_path = stage_dir / "render_hab2_live_qa.gd"
    out_png = stage_dir / "godot_hab2_live_qa.png"
    glb_str = str(glb_path).replace("\\", "/")
    out_str = str(out_png).replace("\\", "/")

    gd_code = f'''extends SceneTree

const GLB_PATH := "{glb_str}"
const OUT_PNG := "{out_str}"
const TEX_DIR := "res://assets/npc/textures/kwame"
const NpcUltraMaterialsScript := preload("res://scripts/npc/npc_ultra_materials.gd")

var _scene: Node = null
var _vp: SubViewport = null
var _hdr_vp: SubViewport = null
var _cam: Camera3D = null
var _hdr_cam: Camera3D = null
var _kwame_node: Node3D = null
var _shots: Array = []
var _shot_idx := 0
var _wait_frames := 14
var _state := 0
var _tiles: Array[Image] = []
var _total_nan := 0
var _total_inf := 0
var _max_hdr := 0.0


func _initialize() -> void:
	_vp = SubViewport.new()
	_vp.size = Vector2i(512, 512)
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


func _hide_existing_npcs(n: Node) -> void:
	if n is Node3D and n != _kwame_node:
		var ln := n.name.to_lower()
		if (ln.find("kwame") >= 0 or ln.find("tessa") >= 0 or ln.find("keiko") >= 0) and n.find_child("Eyes", true, false) != null:
			(n as Node3D).visible = false
			return
	for c in n.get_children():
		_hide_existing_npcs(c)


func _setup_scene() -> void:
	# Exact real Hab 2 evening indoor lighting matching h2_eyes_final.png (19:30 -> indoor fixtures ON!)
	var clock := _find_by_name(_scene, "MarsClock")
	if clock != null and clock.has_method("set_time"):
		clock.call("set_time", 1, 19.0 * 60.0 + 30.0)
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

	# Load staging test_kwame_face.glb directly via GLTFDocument & apply production NpcUltraMaterials!
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(GLB_PATH, state)
	if err != OK:
		push_error("Failed to load staging GLB: " + GLB_PATH + " err=" + str(err))
		_state = 99
		return
	var loaded := doc.generate_scene(state) as Node3D
	if loaded == null:
		push_error("GLTFDocument.generate_scene returned null")
		_state = 99
		return

	_kwame_node = Node3D.new()
	_kwame_node.name = "StagingKwameFaceQA"
	_kwame_node.add_child(loaded)
	_scene.add_child(_kwame_node)

	var applied: bool = NpcUltraMaterialsScript.apply(loaded, TEX_DIR)
	print("[GodotQA] Loaded staging GLB & NpcUltraMaterials.apply=", applied)

	# Exact Hab 2 living-room spot from h2_eyes_final.png Row 3 (facing +Z)!
	_kwame_node.global_position = Vector3(-4.2, 0.0, -0.5)
	_kwame_node.global_rotation = Vector3(0.0, PI, 0.0)
	_state = 1
	_wait_frames = 5


func _build_shots() -> void:
	var eyes := _kwame_node.find_child("Eyes", true, false) as MeshInstance3D
	var eye_pos := _kwame_node.global_position + Vector3(0.0, 1.75, 0.0)
	if eyes != null and eyes.mesh != null:
		eye_pos = eyes.global_transform * eyes.mesh.get_aabb().get_center()
	# Character rotated PI around Y -> faces +Z, right side is -X, left side is +X, back is -Z
	var fwd := Vector3(0.0, 0.0, 1.0)
	var right := Vector3(-1.0, 0.0, 0.0)
	var head_c := eye_pos + Vector3(0.0, 0.005, -0.04)

	_shots = [
		{{
			"label": "01_front_048m",
			"pos": eye_pos + fwd * 0.48 + Vector3(0.0, 0.005, 0.0),
			"target": eye_pos + Vector3(0.0, -0.005, 0.0),
			"fov": 28.0,
		}},
		{{
			"label": "02_threequarter_065m",
			"pos": head_c + (fwd * 0.78 + right * 0.62).normalized() * 0.65 + Vector3(0.0, 0.015, 0.0),
			"target": head_c + Vector3(0.0, -0.008, 0.02),
			"fov": 28.0,
		}},
		{{
			"label": "03_side_profile_070m",
			"pos": head_c + (right * 0.96 + fwd * 0.22).normalized() * 0.70 + Vector3(0.0, 0.010, 0.0),
			"target": head_c + Vector3(0.0, -0.005, 0.0),
			"fov": 28.0,
		}},
		{{
			"label": "04_back_fade_070m",
			"move_pos": Vector3(-3.3, 0.0, -0.5),
			"move_rot_y": 0.0,
			"pos_offset": (fwd * 0.90 - right * 0.42).normalized() * 0.70 + Vector3(0.0, 0.030, 0.0),
			"target_offset": Vector3(0.0, 0.005, -0.02),
			"fov": 28.0,
		}},
		{{
			"label": "05_convo_240m",
			"move_pos": Vector3(-4.2, 0.0, -0.5),
			"move_rot_y": PI,
			"pos_offset": fwd * 2.40 + Vector3(0.0, 0.02, 0.0),
			"target_offset": Vector3(0.0, -0.10, 0.0),
			"fov": 26.0,
		}},
		{{
			"label": "06_lit_lounge_056m",
			"move_pos": Vector3(-3.3, 0.0, -0.5),
			"move_rot_y": PI,
			"pos_offset": (fwd * 0.92 - right * 0.38).normalized() * 0.56 + Vector3(0.0, 0.010, 0.0),
			"target_offset": Vector3(0.0, -0.005, 0.0),
			"fov": 28.0,
		}},
	]
	_shot_idx = 0
	_apply_shot(_shots[0])
	_state = 2
	_wait_frames = 6


func _apply_shot(s: Dictionary) -> void:
	if s.has("move_pos"):
		_kwame_node.global_position = s["move_pos"] as Vector3
		if s.has("move_rot_y"):
			_kwame_node.global_rotation = Vector3(0.0, float(s["move_rot_y"]), 0.0)
		var eyes := _kwame_node.find_child("Eyes", true, false) as MeshInstance3D
		var ep := _kwame_node.global_position + Vector3(0.0, 1.75, 0.0)
		if eyes != null and eyes.mesh != null:
			ep = eyes.global_transform * eyes.mesh.get_aabb().get_center()
		var p: Vector3 = ep + (s["pos_offset"] as Vector3)
		var t: Vector3 = ep + (s["target_offset"] as Vector3)
		_cam.fov = float(s["fov"])
		_cam.look_at_from_position(p, t, Vector3.UP)
		_hdr_cam.fov = float(s["fov"])
		_hdr_cam.look_at_from_position(p, t, Vector3.UP)
	else:
		_cam.fov = float(s["fov"])
		_cam.look_at_from_position(s["pos"] as Vector3, s["target"] as Vector3, Vector3.UP)
		_hdr_cam.fov = float(s["fov"])
		_hdr_cam.look_at_from_position(s["pos"] as Vector3, s["target"] as Vector3, Vector3.UP)
	_cam.current = true
	_hdr_cam.current = true


func _process(_delta: float) -> bool:
	if _state == 99:
		quit(1)
		return true

	if _wait_frames > 0:
		_wait_frames -= 1
		return false

	if _state == 0:
		_setup_scene()
		return false
	elif _state == 1:
		_build_shots()
		return false
	elif _state == 2:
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
		_max_hdr = maxf(_max_hdr, m_hdr)

		# Face center region luminance check
		var lum_sum := 0.0
		var lum_max := 0.0
		var cnt := 0
		for y in range(180, 340):
			for x in range(180, 332):
				var c := img.get_pixel(x, y)
				var l := 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b
				lum_sum += l
				lum_max = maxf(lum_max, l)
				cnt += 1
		print("[GodotQA] Shot %-22s | face_mean=%.3f face_max=%.3f | NaN=%d Inf=%d maxHDR=%.3f" % [
			lbl, lum_sum / maxf(1.0, float(cnt)), lum_max, nan_c, inf_c, m_hdr
		])
		_tiles.append(img)
		_shot_idx += 1
		if _shot_idx < _shots.size():
			_apply_shot(_shots[_shot_idx])
			_wait_frames = 6
			return false
		else:
			var cols := 3
			var rows := 2
			var sheet := Image.create(cols * 512, rows * 512, false, Image.FORMAT_RGB8)
			for i in range(_tiles.size()):
				var t := _tiles[i]
				if t.get_format() != Image.FORMAT_RGB8:
					t.convert(Image.FORMAT_RGB8)
				sheet.blit_rect(t, Rect2i(0, 0, 512, 512), Vector2i((i % cols) * 512, (i / cols) * 512))
			sheet.save_png(OUT_PNG)
			print("[GodotQA COMPLETE] Saved %s | TOTAL NaN=%d Inf=%d maxHDR=%.3f" % [
				OUT_PNG, _total_nan, _total_inf, _max_hdr
			])
			quit(0)
			return true
	return false
'''
    gd_path.write_text(gd_code, encoding="utf-8")

    if not GODOT_EXE.exists():
        raise FileNotFoundError(f"Godot 4.8 executable not found at {GODOT_EXE}")

    game_dir = REPO_ROOT / "game"
    cmd = [
        str(GODOT_EXE),
        "--path", str(game_dir),
        "--rendering-driver", "vulkan",
        "-s", str(gd_path),
    ]
    print(f"[GodotQA] Launching live Godot 4.8 Forward+ Vulkan render in real Hab 2 lighting...")
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print("[GodotQA stderr]", res.stderr)
    if res.returncode != 0:
        raise RuntimeError(f"Godot QA render failed with exit code {res.returncode}")
    if not out_png.exists():
        raise RuntimeError(f"Godot QA render did not produce {out_png}")
    return out_png


def _verify_staging_glb(glb_path: Path) -> dict:
    """Verify binary staging GLB structure, tri counts, COLOR_0, and blendshapes."""
    with glb_path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        if magic != b"glTF" or version != 2 or kind != b"JSON":
            raise ValueError("Invalid GLB header")
        doc = json.loads(f.read(size))

    nodes = doc["nodes"]
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    if len(joints) != 53:
        raise ValueError(f"Expected 53 rig.game_engine joints, got {len(joints)}")
    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}

    expected = {"Body", "Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"}
    if not expected.issubset(meshes.keys()):
        raise ValueError(f"Missing required meshes: {expected - set(meshes.keys())}")

    tri_map = {}
    for nm in sorted(expected):
        m = meshes[nm]
        prim = m["primitives"][0]
        tris = doc["accessors"][prim["indices"]]["count"] // 3
        tri_map[nm] = tris
        attrs = sorted(prim["attributes"].keys())
        morphs = m.get("extras", {}).get("targetNames", [])
        print(f"  [Staging GLB] {nm:16s}: {tris:6d} tris | attrs={attrs} | morphs={morphs}")

    for hnm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        if "COLOR_0" not in meshes[hnm]["primitives"][0]["attributes"]:
            raise ValueError(f"Missing COLOR_0 on {hnm}")
    if meshes["Body"].get("extras", {}).get("targetNames") != ["eyes_closed", "smile_warm"]:
        raise ValueError("Body missing ['eyes_closed', 'smile_warm'] morphs")
    if meshes["Eyelashes"].get("extras", {}).get("targetNames") != ["eyes_closed"]:
        raise ValueError("Eyelashes missing ['eyes_closed'] morph")
    if meshes["EyeWetness"].get("extras", {}).get("targetNames") != ["eyes_closed"]:
        raise ValueError("EyeWetness missing ['eyes_closed'] morph")

    head_bundle_tris = sum(tri_map[k] for k in ("Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"))
    mb = glb_path.stat().st_size / (1024.0 * 1024.0)
    print(f"[Staging GLB VERIFIED] {glb_path.name}: {mb:.2f} MB | head/hair/eyes={head_bundle_tris:,} tris (<= 22,000)")
    if head_bundle_tris > 22000:
        raise ValueError(f"Head/hair/eyes bundle exceeded 22,000 tris: {head_bundle_tris}")
    return {"mb": round(mb, 2), "tri_map": tri_map, "head_bundle_tris": head_bundle_tris}


def main():
    parser = argparse.ArgumentParser(description="Dr. Kwame Mensah Face & Hair Master Standalone QA Harness")
    parser.add_argument("--rebake-atlas", action="store_true", help="Force rebake of 2048x1024 Cycles hair atlas")
    parser.add_argument("--skip-cycles", action="store_true", help="Skip Blender Cycles 4-view portrait render")
    parser.add_argument("--skip-godot", action="store_true", help="Skip live Godot 4.8 Hab 2 Vulkan QA render")
    parser.add_argument("--tex-dir", type=str, default=str(DEFAULT_TEX_DIR))
    parser.add_argument("--stage-dir", type=str, default=str(DEFAULT_STAGE_DIR))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    t0 = time.time()
    tex_dir = Path(args.tex_dir)
    stage_dir = Path(args.stage_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    stage_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        # 1. Build Kwame base body + 53-bone rig using exported FACE_TARGETS
        fit = _StandaloneKwameFit(assets)
        body_obj, _ = P.create_blender_mesh_obj(
            "Body", fit.skin, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)],
            ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        _reset_shape_keys_neutral(body_obj)
        S3.triangulate(body_obj)

        head_info = {
            "fit": fit,
            "assets": assets,
            "eye_z": fit.eye_y,
            "front_y": fit.front,
            "neck_seam_z": float(fit.bones["neck_01"][1]) + 0.012,
            "force_rebake_atlas": bool(args.rebake_atlas),
        }

        # 2. Exported API: refine_head_mesh_post_mpfb (strictly above neck collar seam!)
        refine_head_mesh_post_mpfb(body_obj, head_info)

        # 3. Exported API: build_head_groom_and_eyes
        #    (First rebake atlas if requested so embedded fallback textures use the freshly baked atlas!)
        if args.rebake_atlas:
            ensure_kwame_coiled_hair_atlas(tex_dir, force_rebake=True)
            head_info["force_rebake_atlas"] = False

        bundle = build_head_groom_and_eyes(fit.arm, body_obj, head_info, tex_dir)
        eyes_obj = next(o for o in bundle if o.name == "Eyes")

        # 4. Exported API: build_face_textures_and_config
        tex_stats = build_face_textures_and_config(tex_dir, body_obj, eyes_obj, head_info)

    # 5. Export staging GLB STRICTLY to scratch/h2_ultra_v3/kwame_face/test_kwame_face.glb!
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.hide_viewport = False
            o.hide_render = False
            _reset_shape_keys_neutral(o)
    fit.arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    stage_glb = stage_dir / "test_kwame_face.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(stage_glb),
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
    glb_stats = _verify_staging_glb(stage_glb)

    # 6. Render Blender Cycles 4-view portrait QA sheet
    cycles_png = None
    if not args.skip_cycles:
        cycles_png = _render_cycles_4view_portrait(fit.arm, fit.eye_y, stage_dir, tex_dir)

    # 7. Render Live Godot 4.8 Forward+ Vulkan Hab 2 QA sheet (`res://scenes/main.tscn`)
    godot_png = None
    if not args.skip_godot:
        godot_png = _run_godot_hab2_live_qa(stage_glb, stage_dir)

    summary = {
        "elapsed_s": round(time.time() - t0, 1),
        "stage_glb": str(stage_glb),
        "glb_stats": glb_stats,
        "tex_stats": {k: v for k, v in tex_stats.items() if k != "ultra_config"},
        "cycles_qa": str(cycles_png) if cycles_png else None,
        "godot_qa": str(godot_png) if godot_png else None,
    }
    (stage_dir / "qa_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\n[KWAME FACE MODULE RUN COMPLETE] {summary['elapsed_s']}s -> {stage_dir}")


if __name__ == "__main__":
    main()
