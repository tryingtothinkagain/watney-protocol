#!/usr/bin/env python3
"""
Watney Protocol — Dr. Keiko Takahashi Face, Eyes & Hair Master Module (AAA Hero v3, CC0)
Blender 5.3.1 + MPFB2 + Dedicated 4K Cycles Real-Strand Hair Atlas + 4K Skin + 2K Eyes.

Pure procedural Blender bpy / Cycles pipeline (D-036 compliant: ZERO AI image generation).

Public Wave 2 Integration API:
  - FACE_TARGETS: dict[str, float]
  - refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None
  - build_head_groom_and_eyes(armature, body_obj, head_info: dict, tex_dir: Path) -> list
  - build_face_textures_and_config(tex_dir: Path, body_obj, eyes_obj, head_info: dict) -> dict

Standalone Test Harness (never overwrites game/assets/npc/keiko_takahashi.glb!):
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/keiko_face_module.py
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
from itertools import product
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Shared Pipeline Imports
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
TOOLS_BLENDER_DIR = SCRIPT_PATH.parent.parent
REPO_ROOT = TOOLS_BLENDER_DIR.parent.parent
if str(TOOLS_BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_BLENDER_DIR))

import build_human_blender as P
import build_harlan_stage3 as S3

DATA = Path(P.MPFB_DATA)
KEIKO_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "keiko"
STAGING_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_ultra_v3\keiko_face"
)
GODOT_EXE = Path(r"D:\SteamLibrary\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe")
GODOT_PROJECT_DIR = REPO_ROOT / "game"

TARGET_HEIGHT = 1.620
BARE_FOOT_Y = 0.0020
TAU = math.tau

# 4K Cycles Real-Strand Hair Atlas UV Column Bounds (matches hair_marschner_*.gdshader!)
COL_UV = {
    "core":   (0.004, 0.216),
    "crown":  (0.224, 0.436),
    "temple": (0.444, 0.636),
    "wispy":  (0.644, 0.776),
    "vellus": (0.784, 0.896),
    "brow":   (0.903, 0.997),
    "lash_u": (0.904, 0.953),
    "lash_l": (0.958, 0.996),
}

# Reference body macro profile (shared with build_keiko_takahashi.py; never alters TARGET_HEIGHT!)
KEIKO_MACRO = {
    "gender": 0.0,
    "age": 0.56,
    "muscle": 0.48,
    "weight": 0.40,
    "proportions": 0.52,
    "height": 0.36,
    "cupsize": 0.42,
    "firmness": 0.56,
    "race": {"asian": 0.95, "caucasian": 0.05, "african": 0.0},
}

# ---------------------------------------------------------------------------
# Exported API #1: FACE_TARGETS (Head/Face MPFB2 Targets ONLY — zero torso/neck!)
# ---------------------------------------------------------------------------
FACE_TARGETS: Dict[str, float] = {
    # Graceful oval Japanese craniofacial proportions (41yo botanical microbiologist poise)
    "head/head-oval": 0.30,
    "head/head-age-incr": 0.08,
    "head/head-scale-horiz-decr": 0.04,
    "chin/chin-width-decr": 0.22,
    "chin/chin-height-decr": 0.10,
    "chin/chin-prominent-incr": 0.06,
    # Refined East-Asian nose (slender bridge, soft tip lobule, compact projection)
    "nose/nose-point-width-decr": 0.16,
    "nose/nose-width1-decr": 0.12,
    "nose/nose-width2-decr": 0.10,
    "nose/nose-scale-depth-decr": 0.14,
    "nose/nose-scale-vert-decr": 0.06,
    "nose/nose-point-up": 0.06,
    "nose/nose-nostrils-width-decr": 0.06,
    # Warm intelligent resting mouth, defined Cupid's bow & realistic philtrum
    "mouth/mouth-angles-up": 0.18,
    "mouth/mouth-laugh-lines-in": 0.14,
    "mouth/mouth-cupidsbow-incr": 0.18,
    "mouth/mouth-upperlip-volume-incr": 0.10,
    "mouth/mouth-lowerlip-volume-incr": 0.14,
    "mouth/mouth-philtrum-volume-incr": 0.14,
    "mouth/mouth-trans-up": 0.06,
    # Open serene brow arch & natural rounded forehead
    "eyebrows/eyebrows-trans-up": 0.10,
    "forehead/forehead-trans-forward": 0.06,
}
for _side in "lr":
    FACE_TARGETS.update({
        f"cheek/{_side}-cheek-bones-incr": 0.30,
        f"cheek/{_side}-cheek-inner-incr": 0.06,
        f"eyes/{_side}-eye-epicanthus-in": 0.32,
        f"eyes/{_side}-eye-eyefold-down": 0.08,
        f"eyes/{_side}-eye-corner2-up": 0.18,
        f"eyes/{_side}-eye-height1-incr": 0.06,
        f"eyes/{_side}-eye-scale-decr": 0.02,
        f"eyes/{_side}-eye-bag-incr": 0.05,
        f"ears/{_side}-ear-scale-decr": 0.08,
    })


# ---------------------------------------------------------------------------
# Low-Level Math & Image Utilities
# ---------------------------------------------------------------------------
def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-10 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


def smoothstep(e0, e1, x) -> np.ndarray:
    d = np.asarray(e1, dtype=np.float32) - np.asarray(e0, dtype=np.float32)
    sd = np.where(np.abs(d) < 1e-8, 1e-8, d)
    t = np.clip((x - e0) / sd, 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def smoothstep_f(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def rgb(hex_code: str) -> np.ndarray:
    return np.array(list(bytes.fromhex(hex_code)), dtype=np.float32) / 255.0


def fbm_2d(rng: np.random.Generator, size: int, octaves=(16, 48, 128), weights=(0.5, 0.3, 0.2)) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float32)
    ws = 0.0
    for g, w in zip(octaves, weights):
        acc += float(w) * P.smooth_noise_2d(rng, size, g)
        ws += float(w)
    return acc / max(ws, 1e-6)


def save_png_td(path: Path, arr: np.ndarray, is_data: bool = False) -> None:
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
    im = bpy.data.images.new(f"kf_tmp_{path.stem}", width=w, height=h, alpha=has_alpha)
    im.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    im.pixels.foreach_set(rgba[::-1].ravel())
    scene = bpy.context.scene
    old_fmt = scene.render.image_settings.file_format
    old_mode = scene.render.image_settings.color_mode
    old_vt = scene.view_settings.view_transform
    try:
        scene.view_settings.view_transform = "Raw" if is_data else "Standard"
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA" if has_alpha else "RGB"
        im.filepath_raw = str(path)
        im.file_format = "PNG"
        im.save()
    finally:
        scene.view_settings.view_transform = old_vt
        scene.render.image_settings.file_format = old_fmt
        scene.render.image_settings.color_mode = old_mode
        bpy.data.images.remove(im)


def _save_png_bu(path: Path, arr_bu: np.ndarray, mode: str = "RGB", is_data: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    h, w = arr_bu.shape[:2]
    if arr_bu.ndim == 2:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = np.clip(arr_bu, 0.0, 1.0)
    elif arr_bu.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr_bu, 0.0, 1.0)
    else:
        rgba = np.clip(arr_bu, 0.0, 1.0).astype(np.float32)

    img = bpy.data.images.new(f"kf_bu_{path.stem}", width=w, height=h, alpha=(mode == "RGBA"))
    img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    img.pixels.foreach_set(rgba.ravel())

    scene = bpy.context.scene
    old_vt = scene.view_settings.view_transform
    old_cm = scene.render.image_settings.color_mode
    old_fmt = scene.render.image_settings.file_format
    try:
        scene.view_settings.view_transform = "Raw" if is_data else "Standard"
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = mode
        img.filepath_raw = str(path)
        img.file_format = "PNG"
        img.save()
    finally:
        scene.view_settings.view_transform = old_vt
        scene.render.image_settings.color_mode = old_cm
        scene.render.image_settings.file_format = old_fmt
        bpy.data.images.remove(img)


def _enable_cycles_gpu(scene) -> str:
    """Configure Cycles HIP GPU if available (AMD RX 6750 XT), cleanly falling back to CPU."""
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
        use_gpu = False
    scene.cycles.device = "GPU" if use_gpu else "CPU"
    return scene.cycles.device


def _apply_pbr_maps(
    obj,
    albedo: np.ndarray,
    normal: Optional[np.ndarray] = None,
    orm: Optional[np.ndarray] = None,
    rough: float = 0.56,
    metallic: float = 0.0,
    normal_strength: float = 0.88,
    double_sided: bool = False,
    jpeg_quality: int = 90,
):
    name = obj.name
    img_alb = P.create_packed_blender_image(f"kt_{name}_albedo", albedo, is_data=False, jpeg_quality=jpeg_quality)
    img_nrm = P.create_packed_blender_image(f"kt_{name}_normal", normal, is_data=True) if normal is not None else None
    img_orm = P.create_packed_blender_image(f"kt_{name}_orm", orm, is_data=True) if orm is not None else None
    mat = P.make_pbr_material(
        "Mat_" + ("Skin" if name == "Body" else name),
        albedo_img=img_alb,
        normal_img=img_nrm,
        orm_img=img_orm,
        roughness=rough,
        metallic=metallic,
        normal_strength=normal_strength,
        double_sided=double_sided,
    )
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


# ---------------------------------------------------------------------------
# Dedicated 4K Cycles Real-Strand Hair Atlas Baker (Straight Silky Japanese Bob + Brows/Lashes)
# ---------------------------------------------------------------------------
ATLAS_W = 4096
ATLAS_H = 2048
ATLAS_WORLD_W = 2.0
ATLAS_WORLD_H = 1.0
ATLAS_PX = ATLAS_WORLD_W / float(ATLAS_W)


def _eval_cubic_bezier(p0, p1, p2, p3, t):
    mt = 1.0 - t
    mt2 = mt * mt
    t2 = t * t
    return (
        (mt2 * mt)[:, None] * p0[None, :]
        + (3.0 * mt2 * t)[:, None] * p1[None, :]
        + (3.0 * mt * t2)[:, None] * p2[None, :]
        + (t2 * t)[:, None] * p3[None, :]
    )


def _soft_contain_x(x_arr: np.ndarray, x_lo: float, x_hi: float) -> np.ndarray:
    mid = 0.5 * (x_lo + x_hi)
    half = 0.5 * (x_hi - x_lo)
    rel = (x_arr - mid) / max(half, 1e-6)
    soft = np.where(
        np.abs(rel) <= 0.82,
        rel,
        np.sign(rel) * (0.82 + 0.16 * np.tanh((np.abs(rel) - 0.82) / 0.24)),
    )
    return mid + soft * half


class _AtlasStrandCollector:
    """Vectorized 3D cylindrical Bezier hair strand builder for Cycles multi-channel baking."""

    def __init__(self, n_seg: int = 18, n_rad: int = 6):
        self.n_seg = n_seg
        self.n_rad = n_rad
        self.verts_list: List[np.ndarray] = []
        self.faces_list: List[np.ndarray] = []
        self.id_list: List[np.ndarray] = []
        self.rt_list: List[np.ndarray] = []
        self.flow_list: List[np.ndarray] = []
        self.vert_offset = 0
        self.strand_count = 0

        angles = np.linspace(0.0, TAU, n_rad, endpoint=False, dtype=np.float32)
        self.cos_a = np.cos(angles)
        self.sin_a = np.sin(angles)

        r_idx = np.arange(n_seg, dtype=np.int32)[:, None]
        c_idx = np.arange(n_rad, dtype=np.int32)[None, :]
        c_next = (c_idx + 1) % n_rad
        v0 = r_idx * n_rad + c_idx
        v1 = r_idx * n_rad + c_next
        v2 = (r_idx + 1) * n_rad + c_next
        v3 = (r_idx + 1) * n_rad + c_idx
        self.base_quads = np.stack([v0, v1, v2, v3], axis=-1).reshape(-1, 4)
        self.n_verts_per_strand = (n_seg + 1) * n_rad

    def add_strand(self, pts: np.ndarray, radii: np.ndarray, strand_id: float, rt_vals=None) -> None:
        m = pts.shape[0]
        tan = np.empty_like(pts)
        tan[0] = pts[1] - pts[0]
        tan[-1] = pts[-1] - pts[-2]
        tan[1:-1] = pts[2:] - pts[:-2]
        tan = tan / np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-8)

        z_ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        side = np.cross(tan, z_ref[None, :])
        snorm = np.linalg.norm(side, axis=1, keepdims=True)
        side = np.where(snorm > 1e-5, side / np.maximum(snorm, 1e-8), np.array([1.0, 0.0, 0.0], dtype=np.float32))
        up = np.cross(side, tan)
        up = up / np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-8)

        ring_offsets = (
            self.cos_a[None, :, None] * side[:, None, :]
            + self.sin_a[None, :, None] * up[:, None, :]
        ) * radii[:, None, None]
        verts = (pts[:, None, :] + ring_offsets).reshape(-1, 3).astype(np.float32)

        self.verts_list.append(verts)
        self.faces_list.append(self.base_quads + self.vert_offset)
        self.vert_offset += self.n_verts_per_strand
        self.strand_count += 1

        self.id_list.append(np.full(self.n_verts_per_strand, float(strand_id), dtype=np.float32))
        if rt_vals is None:
            rt_vals = np.linspace(0.0, 1.0, m, dtype=np.float32)
        self.rt_list.append(np.repeat(rt_vals.astype(np.float32), self.n_rad))
        flow_v = np.clip(tan * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)
        self.flow_list.append(np.repeat(flow_v, self.n_rad, axis=0))

    def build_mesh_in_scene(self, scene, name: str = "KeikoAtlasStrands"):
        verts = np.concatenate(self.verts_list, axis=0)
        faces = np.concatenate(self.faces_list, axis=0)
        ids = np.concatenate(self.id_list, axis=0)
        rts = np.concatenate(self.rt_list, axis=0)
        flows = np.concatenate(self.flow_list, axis=0)

        n_v, n_f = len(verts), len(faces)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(n_v)
        mesh.vertices.foreach_set("co", verts.ravel())
        mesh.loops.add(n_f * 4)
        mesh.loops.foreach_set("vertex_index", faces.ravel())
        mesh.polygons.add(n_f)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_f * 4, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_f, 4, dtype=np.int32))
        mesh.polygons.foreach_set("use_smooth", np.ones(n_f, dtype=bool))
        mesh.update()

        attr_id = mesh.attributes.new(name="strand_id", type="FLOAT", domain="POINT")
        attr_id.data.foreach_set("value", ids)
        attr_rt = mesh.attributes.new(name="root_tip", type="FLOAT", domain="POINT")
        attr_rt.data.foreach_set("value", rts)
        attr_flow = mesh.attributes.new(name="strand_flow", type="FLOAT_VECTOR", domain="POINT")
        attr_flow.data.foreach_set("vector", flows.ravel())

        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        print(f"  [KeikoAtlas] Built {self.strand_count:,} 3D silky Bezier strands ({n_f * 2:,} tris)")
        return obj


def _add_silky_column(
    col: _AtlasStrandCollector,
    rng: np.random.Generator,
    u0: float,
    u1: float,
    sub_bundles: list,
    n_strands: int,
    r_px_min: float,
    r_px_max: float,
    wave_amp: float,
    wave_freq: float,
    wave_phase: float,
    clump_tight: float,
    tip_converge: float,
    root_taper_len: float,
    tip_taper_start: float,
    stray_prob: float,
    edge_trim_amt: float = 0.14,
    vellus_mode: bool = False,
) -> None:
    x0 = u0 * ATLAS_WORLD_W
    x1 = u1 * ATLAS_WORLD_W
    w = x1 - x0
    margin = w * 0.042
    bx_lo, bx_hi = x0 + margin, x1 - margin
    bw = bx_hi - bx_lo

    t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)
    sin_pi_t = np.maximum(0.0, np.sin(math.pi * t))

    weights = np.array([b[6] for b in sub_bundles], dtype=np.float64)
    weights /= weights.sum()

    guides = []
    for xf0, xf1, w_frac, y_top, y_bot, z_bias, _wt in sub_bundles:
        rx = bx_lo + xf0 * bw
        tx = bx_lo + xf1 * bw
        span_y = y_top - y_bot
        ph = wave_phase + float(rng.normal(0.0, 0.16))
        sw1 = bw * wave_amp * math.sin(ph + 0.5)
        sw2 = bw * wave_amp * math.sin(ph + math.pi * wave_freq * 0.65)
        p0 = np.array([rx, y_top, z_bias + float(rng.uniform(-0.0012, 0.0012))], dtype=np.float32)
        p1 = np.array([rx + (tx - rx) * 0.34 + sw1, y_top - span_y * 0.34, z_bias + float(rng.uniform(-0.0018, 0.0018))], dtype=np.float32)
        p2 = np.array([rx + (tx - rx) * 0.68 + sw2, y_top - span_y * 0.68, z_bias + float(rng.uniform(-0.0018, 0.0018))], dtype=np.float32)
        p3 = np.array([tx, y_bot, z_bias + float(rng.uniform(-0.0012, 0.0012))], dtype=np.float32)
        c_pos = _eval_cubic_bezier(p0, p1, p2, p3, t)
        c_pos[:, 0] += (bw * wave_amp * 0.40) * (sin_pi_t ** 0.9) * np.sin(t * wave_freq * math.pi + ph)
        guides.append({"pos": c_pos, "width": bw * w_frac, "cid": rng.random(), "phase": ph, "y_top": y_top, "y_bot": y_bot})

    counts = rng.multinomial(n_strands, weights)
    for b_idx, cnt in enumerate(counts):
        g = guides[b_idx]
        guide = g["pos"]
        g_w = g["width"]
        for _ in range(int(cnt)):
            is_stray = rng.random() < stray_prob
            if vellus_mode:
                y_start = float(rng.beta(1.2, 2.2) * 0.44 + 0.54)
                length = float(rng.uniform(0.28, 0.66))
                y_end = max(0.045, y_start - length)
                t_start = float(np.clip((g["y_top"] - y_start) / max(g["y_top"] - g["y_bot"], 0.1), 0.0, 0.85))
                t_end = float(np.clip((g["y_top"] - y_end) / max(g["y_top"] - g["y_bot"], 0.1), t_start + 0.12, 1.0))
                t_map = t_start + (t_end - t_start) * t
                pts = np.empty((col.n_seg + 1, 3), dtype=np.float32)
                for k in range(3):
                    pts[:, k] = np.interp(t_map, t, guide[:, k])
                dx0 = float(rng.normal(0.0, g_w * (0.90 if is_stray else 0.52)))
                sweep = float(rng.normal(bw * 0.045, bw * 0.045))
                pts[:, 0] += dx0 + sweep * (t ** 1.35)
                pts[:, 2] += float(rng.uniform(-0.0022, 0.0022))
            else:
                s0 = float(rng.uniform(0.0, 0.045))
                u_lat = float(np.clip(rng.normal(0.0, 0.50), -1.40, 1.40))
                edge_trim = edge_trim_amt * (abs(u_lat) ** 1.45)
                s1 = float(np.clip(rng.uniform(0.84, 1.00) - edge_trim, s0 + 0.35, 1.00))
                t_map = s0 + (s1 - s0) * t
                pts = np.empty((col.n_seg + 1, 3), dtype=np.float32)
                for k in range(3):
                    pts[:, k] = np.interp(t_map, t, guide[:, k])

                lat_scale = g_w * (1.55 if is_stray else 1.0)
                root_off = u_lat * lat_scale
                tip_factor = (1.0 - tip_converge * (t ** 1.25)) * (1.0 - clump_tight * 0.25 * (sin_pi_t ** 1.2))
                if is_stray:
                    arc = float(rng.normal(0.0, g_w * 0.72)) * (sin_pi_t ** 0.85)
                    pts[:, 0] += root_off * (1.0 - 0.18 * t) + arc
                else:
                    pts[:, 0] += root_off * tip_factor

                z_layer = float(rng.uniform(-0.0038, 0.0038))
                z_weave = 0.0011 * sin_pi_t * np.sin(t * float(rng.uniform(1.4, 2.8)) * math.pi + float(rng.uniform(0.0, TAU)))
                pts[:, 2] += z_layer + z_weave

            mw_amp = g_w * float(rng.uniform(0.025, 0.075) * (1.8 if is_stray else 1.0))
            mw_ph = g["phase"] + float(rng.normal(0.0, 0.35 if not is_stray else 1.2))
            pts[:, 0] += mw_amp * (sin_pi_t ** 0.85) * np.sin(t * wave_freq * math.pi + mw_ph)
            pts[:, 0] = _soft_contain_x(pts[:, 0], bx_lo, bx_hi)
            pts[:, 1] = np.clip(pts[:, 1], 0.018, 0.990)

            base_r = 0.5 * ATLAS_PX * float(rng.uniform(r_px_min, r_px_max) * (0.74 if is_stray else 1.0))
            r_grow = np.clip(t / max(root_taper_len, 0.04), 0.0, 1.0)
            r_grow = r_grow * r_grow * (3.0 - 2.0 * r_grow)
            t_fade = np.clip((1.0 - t) / max(1.0 - tip_taper_start, 0.06), 0.0, 1.0) ** 1.20
            if vellus_mode:
                taper = (0.05 + 0.95 * (r_grow ** 1.4)) * (0.04 + 0.96 * (t_fade ** 1.35))
            else:
                taper = (0.20 + 0.80 * r_grow) * (0.05 + 0.95 * t_fade)
            radii = (base_r * taper).astype(np.float32)

            s_id = float(np.clip(0.84 * rng.random() + 0.16 * g["cid"], 0.01, 0.99))
            rt_vals = np.clip((1.0 - pts[:, 1]) * 0.62 + t * 0.38, 0.0, 1.0)
            col.add_strand(pts, radii, s_id, rt_vals=rt_vals)


def _add_keiko_brow_and_lash_column(col: _AtlasStrandCollector, rng: np.random.Generator, u0: float = 0.90, u1: float = 1.00) -> None:
    """
    Column 5 (u in [0.90, 1.00]):
      - Upper half (Y in [0.525, 0.975]): Delicate Anatomically-Tapered Feminine East-Asian Eyebrow (~640 ultra-fine 3D hairs)
        Soft feathery medial head -> refined gentle feminine arch -> slender fine tapered tail!
      - Lower half (Y in [0.025, 0.478]): Fine Curved Feminine Upper (~320) & Delicate Lower (~135) Eyelashes!
    """
    x0 = u0 * ATLAS_WORLD_W
    x1 = u1 * ATLAS_WORLD_W
    w = x1 - x0
    t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)

    # 5A. Natural Feathered Feminine Japanese Eyebrow (soft full feathery head -> graceful arch -> fine tapered tail!)
    by0, by1 = 0.540, 0.960
    bx_mid = x0 + 0.49 * w
    b_half_max = 0.34 * w  # Natural softly-feathered feminine brow fullness (neither pencil-thin nor boxy bar!)

    n_brows = 860
    for _ in range(n_brows):
        u_along = float(rng.beta(1.38, 1.48))
        # Soft feathery medial head (gradual ramp), natural full arch body, finely tapered tail
        head_env = 0.56 + 0.44 * smoothstep_f(0.0, 0.16, u_along)
        tail_env = float(np.clip((1.0 - u_along) / 0.40, 0.12, 1.0) ** 0.88)
        half_w = b_half_max * head_env * tail_env * (1.0 + 0.07 * math.sin(math.pi * u_along))

        v_cross = float(np.clip(rng.normal(0.0, 0.56), -1.08, 1.08))
        arch_x = bx_mid + 0.062 * w * math.sin(math.pi * (u_along ** 0.84))
        rx = arch_x + v_cross * half_w
        ry = by0 + u_along * (by1 - by0)

        medial_up = 1.0 - float(np.clip(u_along / 0.24, 0.0, 1.0))
        tail_dn = float(np.clip((u_along - 0.62) / 0.38, 0.0, 1.0))
        chevron_x = 0.58 * medial_up - 0.34 * v_cross * (1.0 - 0.45 * medial_up) - 0.14 * tail_dn
        dy_dir = 0.34 + 0.78 * (1.0 - 0.52 * medial_up)
        ang = math.atan2(dy_dir, chevron_x) + float(rng.normal(0.0, 0.11))

        blen = float(rng.uniform(0.036, 0.064) * (1.0 - 0.26 * u_along) * (1.0 - 0.16 * min(abs(v_cross), 1.0)))
        bend = float(rng.uniform(-0.13, 0.13)) * blen
        dx, dy = math.cos(ang) * blen, math.sin(ang) * blen
        px_n, py_n = -math.sin(ang), math.cos(ang)

        z0 = float(rng.uniform(-0.0018, 0.0008))
        z_lift = float(rng.uniform(0.0015, 0.0032))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.35 * dx + 0.5 * bend * px_n, ry + 0.35 * dy + 0.5 * bend * py_n, z0 + 0.65 * z_lift], dtype=np.float32)
        p2 = np.array([rx + 0.72 * dx + 0.7 * bend * px_n, ry + 0.72 * dy + 0.7 * bend * py_n, z0 + 0.90 * z_lift], dtype=np.float32)
        p3 = np.array([rx + dx, ry + dy, z0 + 0.78 * z_lift], dtype=np.float32)

        pts = _eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = _soft_contain_x(pts[:, 0], x0 + 0.045 * w, x1 - 0.045 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.524, 0.976)

        r_px = float(rng.uniform(1.55, 2.55))  # Crisp individual feathered brow hairs!
        r_grow = np.clip(t / 0.16, 0.0, 1.0)
        t_fade = np.clip((1.0 - t) / 0.46, 0.0, 1.0) ** 1.18
        radii = (0.5 * ATLAS_PX * r_px * (0.30 + 0.70 * r_grow) * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.02, 0.98)), rt_vals=t)

    # 5B. Lower Half: Fine Curved Feminine Upper (~320) & Delicate Lower (~135) Eyelashes
    ly0, ly1 = 0.032, 0.468
    n_upper_tufts = 38
    tuft_u = np.linspace(0.02, 0.98, n_upper_tufts) + rng.uniform(-0.010, 0.010, n_upper_tufts)
    tuft_ys = ly0 + np.clip(tuft_u, 0.01, 0.99) * (ly1 - ly0)

    n_upper = 320
    for i in range(n_upper):
        u_lid = float(np.clip((i + rng.uniform(-0.42, 0.42)) / float(n_upper), 0.0, 1.0))
        t_idx = int(np.clip(round(u_lid * (n_upper_tufts - 1)), 0, n_upper_tufts - 1))
        ry = ly0 + u_lid * (ly1 - ly0)
        tuft_y = float(tuft_ys[t_idx])
        rx = x0 + 0.088 * w + float(rng.uniform(-0.010, 0.010)) * w

        # Graceful almond feminine length profile (fuller & gently flared toward outer 2/3!)
        len_profile = 0.42 + 0.58 * math.sin(math.pi * (u_lid ** 0.72)) + 0.10 * smoothstep_f(0.55, 0.85, u_lid)
        lash_len = (0.40 * w) * len_profile * float(rng.uniform(0.72, 1.14))
        fan_y = (u_lid - 0.30) * 0.028 + (tuft_y - ry) * 0.72 + float(rng.normal(0.0, 0.0045))
        curve_y = float(rng.normal(0.0, 0.0038))

        z0 = float(rng.uniform(-0.0015, 0.0015))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.34 * lash_len, ry + 0.22 * fan_y + curve_y, z0 + 0.0018], dtype=np.float32)
        p2 = np.array([rx + 0.72 * lash_len, ry + 0.70 * fan_y + 0.4 * curve_y, z0 + 0.0036], dtype=np.float32)
        p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0024], dtype=np.float32)

        pts = _eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = np.clip(pts[:, 0], x0 + 0.045 * w, x0 + 0.525 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.020, 0.482)

        r_px = float(rng.uniform(1.30, 2.25))
        t_fade = np.clip(1.0 - t, 0.0, 1.0) ** 1.15
        radii = (0.5 * ATLAS_PX * r_px * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.02, 0.35)), rt_vals=t)

    n_lower_tufts = 24
    ltuft_ys = ly0 + 0.02 + np.linspace(0.0, 1.0, n_lower_tufts) * (ly1 - ly0 - 0.04)
    n_lower = 135
    for i in range(n_lower):
        u_lid = float(np.clip((i + rng.uniform(-0.48, 0.48)) / float(n_lower), 0.0, 1.0))
        ry = 0.055 + u_lid * (0.445 - 0.055)
        t_idx = int(np.clip(round(u_lid * (n_lower_tufts - 1)), 0, n_lower_tufts - 1))
        rx = x0 + 0.625 * w + float(rng.uniform(-0.009, 0.009)) * w

        len_profile = 0.36 + 0.64 * math.sin(math.pi * (u_lid ** 0.78))
        lash_len = (0.24 * w) * len_profile * float(rng.uniform(0.65, 1.12))
        fan_y = (u_lid - 0.36) * 0.018 + (float(ltuft_ys[t_idx]) - ry) * 0.60 + float(rng.normal(0.0, 0.0045))

        z0 = float(rng.uniform(-0.0012, 0.0012))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.38 * lash_len, ry + 0.28 * fan_y, z0 + 0.0010], dtype=np.float32)
        p2 = np.array([rx + 0.74 * lash_len, ry + 0.72 * fan_y, z0 + 0.0019], dtype=np.float32)
        p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0012], dtype=np.float32)

        pts = _eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = np.clip(pts[:, 0], x0 + 0.58 * w, x1 - 0.04 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.025, 0.475)

        r_px = float(rng.uniform(0.95, 1.55))
        t_fade = np.clip(1.0 - t, 0.0, 1.0) ** 1.18
        radii = (0.5 * ATLAS_PX * r_px * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.02, 0.30)), rt_vals=t)


def _dilate_fast(rgba: np.ndarray, default_rgb, iterations: int = 12, alpha_thresh: float = 0.06) -> np.ndarray:
    rgb_c = rgba[:, :, :3].copy()
    valid = rgba[:, :, 3] > alpha_thresh
    bg = np.array(default_rgb, dtype=np.float32)
    cur = np.where(valid[:, :, None], rgb_c, bg[None, None, :])
    cur_v = valid.copy()
    for _ in range(iterations):
        h, w = cur_v.shape
        acc = np.zeros_like(cur)
        cnt = np.zeros((h, w), dtype=np.float32)
        for src_r, dst_r, src_c, dst_c in (
            (slice(None, -1), slice(1, None), slice(None), slice(None)),
            (slice(1, None), slice(None, -1), slice(None), slice(None)),
            (slice(None), slice(None), slice(None, -1), slice(1, None)),
            (slice(None), slice(None), slice(1, None), slice(None, -1)),
        ):
            m = cur_v[src_r, src_c]
            acc[dst_r, dst_c] += cur[src_r, src_c] * m[:, :, None]
            cnt[dst_r, dst_c] += m
        fill = (~cur_v) & (cnt > 0.0)
        if not np.any(fill):
            break
        cur[fill] = acc[fill] / cnt[fill, None]
        cur_v[fill] = True
    return np.clip(cur, 0.0, 1.0)


def _load_png_rgba_bu(path: Path) -> np.ndarray:
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))


def bake_keiko_hair_atlas_cycles(tex_dir: Path, qa_dir: Optional[Path] = None, force: bool = False) -> Path:
    """
    Bake Keiko's dedicated 4K (4096x2048) Cycles Real-Strand Straight-Silky Japanese Bob
    + Delicate Feminine Eyebrow & Curved Eyelash Atlas directly into `tex_dir/hair_atlas_*.png`.
    Runs inside an isolated temporary Scene so the caller's character scene is untouched!
    """
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    req_files = [
        tex_dir / "hair_atlas_alpha.png",
        tex_dir / "hair_atlas_id.png",
        tex_dir / "hair_atlas_root_tip.png",
        tex_dir / "hair_atlas_normal.png",
        tex_dir / "hair_atlas_flow.png",
        tex_dir / "hair_atlas_ao.png",
    ]
    if not force and all(p.exists() and p.stat().st_size > 10000 for p in req_files):
        print(f"[KeikoAtlas] Reusing existing dedicated 4K atlas in {tex_dir}")
        return tex_dir

    t0 = time.time()
    print("[KeikoAtlas] Baking dedicated 4K Cycles Straight-Silky Bob + Feminine Brow/Lash Atlas...")
    orig_scene = bpy.context.window.scene if bpy.context.window else bpy.context.scene
    bake_scene = bpy.data.scenes.new("KeikoAtlasBakeScene")
    if bpy.context.window:
        bpy.context.window.scene = bake_scene

    created_mats = []
    try:
        rng = np.random.default_rng(20261221)
        col = _AtlasStrandCollector(n_seg=18, n_rad=6)

        # Col 0 [0.00, 0.22]: Lush Dense Straight-Silky Bob Curtain Sheet (opaque down to y=0.14, soft feathered bob hem!)
        col0_bundles = [
            (0.14, 0.16, 0.20, 0.985, 0.085, -0.0018, 0.17),
            (0.32, 0.34, 0.22, 0.988, 0.055,  0.0006, 0.21),
            (0.50, 0.50, 0.24, 0.990, 0.038,  0.0020, 0.24),
            (0.68, 0.66, 0.22, 0.988, 0.055,  0.0008, 0.21),
            (0.86, 0.84, 0.20, 0.985, 0.085, -0.0016, 0.17),
        ]
        _add_silky_column(
            col, rng, 0.00, 0.22, col0_bundles, n_strands=2100,
            r_px_min=2.5, r_px_max=4.2, wave_amp=0.014, wave_freq=0.95, wave_phase=0.3,
            clump_tight=0.28, tip_converge=0.10, root_taper_len=0.07, tip_taper_start=0.82,
            stray_prob=0.035, edge_trim_amt=0.08, vellus_mode=False,
        )

        # Col 1 [0.22, 0.44]: Cohesive 5-Ribbon Layered Silky Bob Outer Sheet (zero wide gaps, lush feathered tips!)
        col1_bundles = [
            (0.13, 0.17, 0.18, 0.982, 0.100, -0.0016, 0.17),
            (0.31, 0.34, 0.19, 0.988, 0.055,  0.0014, 0.22),
            (0.50, 0.50, 0.20, 0.990, 0.035,  0.0022, 0.24),
            (0.69, 0.66, 0.19, 0.986, 0.060,  0.0010, 0.21),
            (0.87, 0.83, 0.17, 0.980, 0.110, -0.0014, 0.16),
        ]
        _add_silky_column(
            col, rng, 0.22, 0.44, col1_bundles, n_strands=1850,
            r_px_min=2.2, r_px_max=3.8, wave_amp=0.022, wave_freq=1.05, wave_phase=0.9,
            clump_tight=0.38, tip_converge=0.22, root_taper_len=0.09, tip_taper_start=0.78,
            stray_prob=0.045, edge_trim_amt=0.11, vellus_mode=False,
        )

        # Col 2 [0.44, 0.64]: Soft Salon-Tapered Side-Swept Japanese Bangs (cohesive roots -> gently feathered tapered tips, ZERO blunt bowl-cut or barcode!)
        col2_bundles = [
            (0.18, 0.28, 0.18, 0.982, 0.240, -0.0014, 0.20),
            (0.40, 0.47, 0.20, 0.988, 0.065,  0.0014, 0.30),
            (0.62, 0.64, 0.20, 0.986, 0.095,  0.0018, 0.28),
            (0.82, 0.76, 0.17, 0.978, 0.220, -0.0012, 0.22),
        ]
        _add_silky_column(
            col, rng, 0.44, 0.64, col2_bundles, n_strands=1480,
            r_px_min=1.80, r_px_max=3.15, wave_amp=0.032, wave_freq=0.95, wave_phase=0.25,
            clump_tight=0.48, tip_converge=0.44, root_taper_len=0.12, tip_taper_start=0.58,
            stray_prob=0.055, edge_trim_amt=0.18, vellus_mode=False,
        )

        # Col 3 [0.64, 0.78]: Silky Airy Face-Framing & Ear-Tuck Wisps
        col3_bundles = [
            (0.20, 0.25, 0.12, 0.965, 0.14, -0.0010, 0.24),
            (0.48, 0.52, 0.13, 0.980, 0.05,  0.0016, 0.34),
            (0.74, 0.70, 0.11, 0.968, 0.10,  0.0004, 0.26),
            (0.86, 0.82, 0.09, 0.945, 0.22, -0.0012, 0.16),
        ]
        _add_silky_column(
            col, rng, 0.64, 0.78, col3_bundles, n_strands=520,
            r_px_min=1.45, r_px_max=2.55, wave_amp=0.058, wave_freq=1.25, wave_phase=1.8,
            clump_tight=0.52, tip_converge=0.45, root_taper_len=0.18, tip_taper_start=0.52,
            stray_prob=0.14, edge_trim_amt=0.18, vellus_mode=False,
        )

        # Col 4 [0.78, 0.90]: Ultra-Soft Vellus / Baby-Hair Hairline & Nape Transition Strip
        col4_bundles = [
            (0.14, 0.20, 0.14, 0.985, 0.05, -0.0008, 0.18),
            (0.34, 0.40, 0.15, 0.985, 0.05,  0.0008, 0.22),
            (0.54, 0.58, 0.15, 0.985, 0.05,  0.0012, 0.22),
            (0.72, 0.76, 0.15, 0.985, 0.05,  0.0004, 0.20),
            (0.88, 0.90, 0.12, 0.985, 0.05, -0.0008, 0.18),
        ]
        _add_silky_column(
            col, rng, 0.78, 0.90, col4_bundles, n_strands=460,
            r_px_min=1.10, r_px_max=1.95, wave_amp=0.040, wave_freq=1.05, wave_phase=0.5,
            clump_tight=0.25, tip_converge=0.18, root_taper_len=0.30, tip_taper_start=0.46,
            stray_prob=0.12, edge_trim_amt=0.15, vellus_mode=True,
        )

        # Col 5 [0.90, 1.00]: Delicate Feminine Japanese Eyebrow + Curved Feminine Eyelashes
        _add_keiko_brow_and_lash_column(col, rng, 0.90, 1.00)

        strand_obj = col.build_mesh_in_scene(bake_scene, "KeikoAtlasStrands")

        cam_d = bpy.data.cameras.new("KeikoAtlasCam")
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = ATLAS_WORLD_W
        cam_d.clip_start = 0.01
        cam_d.clip_end = 10.0
        cam_o = bpy.data.objects.new("KeikoAtlasCam", cam_d)
        bake_scene.collection.objects.link(cam_o)
        cam_o.location = (ATLAS_WORLD_W * 0.5, ATLAS_WORLD_H * 0.5, 1.0)
        cam_o.rotation_euler = (0.0, 0.0, 0.0)
        bake_scene.camera = cam_o

        bd_mesh = bpy.data.meshes.new("KeikoAtlasAOBackdrop")
        bd_mesh.from_pydata(
            [(-0.1, -0.1, -0.010), (ATLAS_WORLD_W + 0.1, -0.1, -0.010),
             (ATLAS_WORLD_W + 0.1, ATLAS_WORLD_H + 0.1, -0.010), (-0.1, ATLAS_WORLD_H + 0.1, -0.010)],
            [], [(0, 1, 2, 3)],
        )
        backdrop = bpy.data.objects.new("KeikoAtlasAOBackdrop", bd_mesh)
        bake_scene.collection.objects.link(backdrop)
        backdrop.visible_camera = False
        backdrop.visible_diffuse = True
        backdrop.visible_glossy = False
        backdrop.visible_shadow = True

        def make_mat(mode: str):
            mat = bpy.data.materials.new(f"KF_Atlas_{mode}")
            created_mats.append(mat)
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            if mode == "alpha":
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
                em.inputs["Strength"].default_value = 1.0
                nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            elif mode in ("id", "root_tip", "flow"):
                attr = nt.nodes.new("ShaderNodeAttribute")
                attr.attribute_name = {"id": "strand_id", "root_tip": "root_tip", "flow": "strand_flow"}[mode]
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Strength"].default_value = 1.0
                nt.links.new(attr.outputs["Vector" if mode == "flow" else "Fac"], em.inputs["Color"])
                nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            elif mode == "normal":
                geom = nt.nodes.new("ShaderNodeNewGeometry")
                mul = nt.nodes.new("ShaderNodeVectorMath")
                mul.operation = "MULTIPLY_ADD"
                mul.inputs[1].default_value = (0.5, 0.5, 0.5)
                mul.inputs[2].default_value = (0.5, 0.5, 0.5)
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Strength"].default_value = 1.0
                nt.links.new(geom.outputs["Normal"], mul.inputs[0])
                nt.links.new(mul.outputs["Vector"], em.inputs["Color"])
                nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            elif mode == "ao":
                ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
                ao.samples = 16
                ao.only_local = False
                ao.inputs["Distance"].default_value = 0.022
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.inputs["From Min"].default_value = 0.12
                mr.inputs["From Max"].default_value = 0.96
                mr.inputs["To Min"].default_value = 0.30
                mr.inputs["To Max"].default_value = 1.00
                em = nt.nodes.new("ShaderNodeEmission")
                em.inputs["Strength"].default_value = 1.0
                nt.links.new(ao.outputs["AO"], mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], em.inputs["Color"])
                nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            return mat

        dev = _enable_cycles_gpu(bake_scene)
        bake_scene.render.engine = "CYCLES"
        bake_scene.render.resolution_x = ATLAS_W
        bake_scene.render.resolution_y = ATLAS_H
        bake_scene.render.resolution_percentage = 100
        bake_scene.render.film_transparent = True
        bake_scene.render.image_settings.file_format = "PNG"
        bake_scene.render.image_settings.color_depth = "8"
        bake_scene.render.image_settings.compression = 15
        bake_scene.cycles.use_adaptive_sampling = False
        bake_scene.cycles.use_denoising = False
        bake_scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
        bake_scene.cycles.max_bounces = 4
        bake_scene.cycles.diffuse_bounces = 2
        bake_scene.cycles.glossy_bounces = 2
        bake_scene.cycles.transparent_max_bounces = 8
        bake_scene.view_settings.view_transform = "Raw"
        bake_scene.view_settings.look = "None"
        bake_scene.view_settings.exposure = 0.0
        bake_scene.view_settings.gamma = 1.0

        tmp_dir = qa_dir if qa_dir is not None else tex_dir
        tmp_dir.mkdir(parents=True, exist_ok=True)

        def run_pass(mode: str, samples: int, filt_w: float) -> np.ndarray:
            tp = tmp_dir / f"_tmp_kf_{mode}.png"
            bake_scene.cycles.samples = samples
            bake_scene.cycles.filter_width = filt_w
            strand_obj.data.materials.clear()
            strand_obj.data.materials.append(make_mat(mode))
            backdrop.hide_render = (mode != "ao")
            bake_scene.render.image_settings.color_mode = "RGBA"
            bake_scene.render.filepath = str(tp)
            t_p = time.time()
            bpy.ops.render.render(write_still=True, scene=bake_scene.name)
            arr = _load_png_rgba_bu(tp)
            try:
                tp.unlink()
            except OSError:
                pass
            print(f"    [AtlasPass] {mode:9s} ({samples:2d} spp, {dev}) {time.time() - t_p:.1f}s")
            return arr

        alpha_rgba = run_pass("alpha", 24, 1.35)
        alpha_ch = np.clip(alpha_rgba[:, :, 3], 0.0, 1.0)
        _save_png_bu(tex_dir / "hair_atlas_alpha.png", alpha_ch, mode="BW", is_data=True)

        id_rgba = run_pass("id", 4, 0.55)
        _save_png_bu(tex_dir / "hair_atlas_id.png", _dilate_fast(id_rgba, (0.5, 0.5, 0.5), 12, 0.10)[:, :, 0], mode="BW", is_data=True)

        rt_rgba = run_pass("root_tip", 12, 1.0)
        _save_png_bu(tex_dir / "hair_atlas_root_tip.png", _dilate_fast(rt_rgba, (0.5, 0.5, 0.5), 12, 0.08)[:, :, 0], mode="BW", is_data=True)

        nrm_rgba = run_pass("normal", 16, 1.20)
        nrm_dil = _dilate_fast(nrm_rgba, (0.5, 0.5, 1.0), 12, 0.08)
        nv = nrm_dil * 2.0 - 1.0
        nv[:, :, 2] = np.maximum(nv[:, :, 2], 0.08)
        nv = nv / np.maximum(np.linalg.norm(nv, axis=2, keepdims=True), 1e-6)
        _save_png_bu(tex_dir / "hair_atlas_normal.png", np.clip(nv * 0.5 + 0.5, 0.0, 1.0), mode="RGB", is_data=True)

        flow_rgba = run_pass("flow", 8, 0.95)
        _save_png_bu(tex_dir / "hair_atlas_flow.png", _dilate_fast(flow_rgba, (0.5, 0.0, 0.5), 12, 0.08), mode="RGB", is_data=True)

        ao_rgba = run_pass("ao", 24, 1.30)
        _save_png_bu(tex_dir / "hair_atlas_ao.png", _dilate_fast(ao_rgba, (0.80, 0.80, 0.80), 12, 0.08)[:, :, 0], mode="BW", is_data=True)

        # Print per-column coverage telemetry
        for cname, (u0_c, u1_c) in COL_UV.items():
            if cname in ("lash_u", "lash_l"):
                continue
            ix0, ix1 = int(u0_c * ATLAS_W), int(u1_c * ATLAS_W)
            sub = alpha_ch[:, ix0:ix1]
            print(f"    [Coverage] {cname:8s}: >0.25={(sub > 0.25).mean() * 100.0:5.1f}% | mean={sub.mean() * 100.0:5.1f}%")
        print(f"[KeikoAtlas] Baked 4K ({ATLAS_W}x{ATLAS_H}) Cycles atlas in {time.time() - t0:.1f}s -> {tex_dir}")
    finally:
        if bpy.context.window and orig_scene:
            bpy.context.window.scene = orig_scene
        for obj in list(bake_scene.objects):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
        for m in created_mats:
            if m.users == 0:
                bpy.data.materials.remove(m)
        bpy.data.scenes.remove(bake_scene)
    return tex_dir


# ---------------------------------------------------------------------------
# Exported API #2: refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None
# ---------------------------------------------------------------------------
def _extract_body_landmarks(body_obj, head_info: dict) -> dict:
    """Measure key head landmarks directly in Blender Z-up space (+X right, +Y forward, +Z up)."""
    mesh = body_obj.data
    n = len(mesh.vertices)
    if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
        co = np.empty((n, 3), dtype=np.float64)
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", co.ravel())
    else:
        co = np.empty((n, 3), dtype=np.float64)
        mesh.vertices.foreach_get("co", co.ravel())

    skull_top_z = float(co[:, 2].max())
    head_v = co[co[:, 2] > skull_top_z - 0.26]

    fit = head_info.get("fit") if isinstance(head_info, dict) else None
    if fit is not None and hasattr(fit, "eye_y") and hasattr(fit, "front"):
        eye_z = float(fit.eye_y)
        front_y = float(fit.front)
        eyes_bl = P.godot_to_blender(fit.eyes)
    elif isinstance(head_info, dict) and "eye_z" in head_info and "front_y" in head_info:
        eye_z = float(head_info["eye_z"])
        front_y = float(head_info["front_y"])
        eyes_bl = np.asarray(head_info.get("eyes_bl", [[-0.030, front_y, eye_z], [0.030, front_y, eye_z]]), dtype=np.float64)
    elif isinstance(head_info, dict) and "eye_y" in head_info and "front" in head_info:
        eye_z = float(head_info["eye_y"])
        front_y = float(head_info["front"])
        eyes_g = head_info.get("eyes")
        eyes_bl = P.godot_to_blender(eyes_g) if eyes_g is not None else np.array([[-0.030, front_y, eye_z], [0.030, front_y, eye_z]], dtype=np.float64)
    else:
        # Pure geometric fallback from body_obj alone (no fit required!)
        eye_z = skull_top_z - 0.108
        mid_nose = head_v[(np.abs(head_v[:, 0]) < 0.012) & (head_v[:, 2] < eye_z - 0.010) & (head_v[:, 2] > eye_z - 0.055)]
        nose_y = float(mid_nose[:, 1].max()) if len(mid_nose) else float(head_v[:, 1].max())
        front_y = nose_y - 0.028
        eyes_bl = np.array([[-0.030, front_y, eye_z], [0.030, front_y, eye_z]], dtype=np.float64)

    # Measure nose tip, chin bottom, lip height
    nose_pts = head_v[(np.abs(head_v[:, 0]) < 0.012) & (head_v[:, 2] < eye_z - 0.012) & (head_v[:, 2] > eye_z - 0.052)]
    nose_tip = nose_pts[int(np.argmax(nose_pts[:, 1]))] if len(nose_pts) else np.array([0.0, front_y + 0.028, eye_z - 0.032])

    chin_pts = head_v[(np.abs(head_v[:, 0]) < 0.020) & (head_v[:, 1] > front_y - 0.055) & (head_v[:, 2] < eye_z - 0.075) & (head_v[:, 2] > eye_z - 0.130)]
    chin_z = float(np.percentile(chin_pts[:, 2], 4)) if len(chin_pts) else (eye_z - 0.104)

    # Lip midline estimate (lock strictly to MPFB2 sealed lip contact vertex 474 when available!)
    old_to_new = head_info.get("body_old_to_new") if isinstance(head_info, dict) else None
    if old_to_new is not None and 474 in old_to_new:
        lip_z = float(co[old_to_new[474], 2])
    else:
        lip_pts = head_v[(np.abs(head_v[:, 0]) < 0.004) & (head_v[:, 1] > front_y - 0.005) & (head_v[:, 2] < nose_tip[2] - 0.012) & (head_v[:, 2] > chin_z + 0.028)]
        lip_z = float(np.median(lip_pts[:, 2])) if len(lip_pts) else (eye_z - 0.062)

    # Strictly above the neck collar seam (shirts/coats end around eye_z - 0.155; chin is ~eye_z - 0.104)
    neck_seam_z = float(head_info.get("neck_seam_z", chin_z - 0.020)) if isinstance(head_info, dict) else (chin_z - 0.020)

    return {
        "skull_top_z": skull_top_z,
        "eye_z": eye_z,
        "front_y": front_y,
        "eyes_bl": eyes_bl,
        "nose_tip": nose_tip,
        "chin_z": chin_z,
        "lip_z": lip_z,
        "neck_seam_z": neck_seam_z,
    }


def _seal_lips_blender_co(co: np.ndarray, eye_z: float, front_y: float, old_to_new: Optional[dict] = None) -> None:
    """Seal upper & lower vermilion lip borders cleanly in Blender Z-up space (+Y fwd, +Z up)."""
    if old_to_new is not None:
        upper_old = [474, 473, 472, 471, 470, 5362, 469, 419, 416, 430, 3733]
        inner_old = [520, 521, 522, 514, 515, 5360, 516, 421, 418, 433, 3732]
        lower_old = [523, 517, 518, 475, 438, 443, 3706]
        if all(i in old_to_new for i in upper_old + inner_old + lower_old):
            upper = [old_to_new[i] for i in upper_old]
            inner = [old_to_new[i] for i in inner_old]
            lower = [old_to_new[i] for i in lower_old]
            knots = [0, 2, 4, 6, 8, 9, 10]
            all_ids = np.arange(len(co))

            def mirror(i):
                d = co - co[i] * np.array([-1.0, 1.0, 1.0])
                return int(all_ids[int(np.argmin(np.sum(d * d, axis=1)))])

            loops = [
                (upper, lower, inner),
                tuple([mirror(i) for i in row] for row in (upper, lower, inner)),
            ]
            for top, bottom, inside in loops:
                contact = 0.48 * co[np.array(top)[knots]] + 0.52 * co[bottom]
                line = np.column_stack([np.interp(np.arange(len(top)), knots, q) for q in contact.T])
                co[inside] += 0.78 * (line - co[top])
                co[bottom] = contact
                co[top] = line


def refine_head_mesh_post_mpfb(body_obj, head_info: dict) -> None:
    """
    Post-MPFB2 anatomical craniofacial micro-sculpt for Dr. Keiko Takahashi (41yo Japanese-American).
    CONTRACT: Edits ONLY vertices strictly above the neck collar seam (`z > neck_seam_z`).
    Every vertex at or below `neck_seam_z` receives EXACT 0.000000 displacement!
    Preserves `eyes_closed` and `smile_warm` relative shape keys cleanly.
    """
    if head_info is None:
        head_info = {}
    lm = _extract_body_landmarks(body_obj, head_info)
    eye_z = lm["eye_z"]
    front_y = lm["front_y"]
    neck_seam_z = lm["neck_seam_z"]

    mesh = body_obj.data
    n = len(mesh.vertices)
    has_sk = mesh.shape_keys is not None and "Basis" in mesh.shape_keys.key_blocks

    co_orig = np.empty((n, 3), dtype=np.float64)
    if has_sk:
        mesh.shape_keys.key_blocks["Basis"].data.foreach_get("co", co_orig.ravel())
    else:
        mesh.vertices.foreach_get("co", co_orig.ravel())

    p = co_orig.copy()
    x, y_fwd, z_up = p.T
    ax = np.abs(x)
    h = z_up - eye_z
    f_rel = y_fwd - front_y

    # Strict neck-seam guard: ZERO displacement at z_up <= neck_seam_z, smooth C1 fade over 22 mm above!
    z_guard = np.clip((z_up - neck_seam_z) / 0.022, 0.0, 1.0)
    z_guard = z_guard * z_guard * (3.0 - 2.0 * z_guard)
    z_guard = np.where(z_up <= neck_seam_z, 0.0, z_guard)

    front = np.clip((f_rel + 0.052) / 0.046, 0.0, 1.0) * z_guard

    def g2(cx, cy, wx, wy):
        return np.exp(-(((ax - cx) / wx) ** 2) - (((h - cy) / wy) ** 2))

    # 1. Sculpted high East-Asian cheekbones & graceful tapered oval jawline
    malar = g2(0.036, -0.020, 0.017, 0.013) * front
    y_fwd += 0.0018 * malar
    x += np.sign(x) * 0.0012 * g2(0.046, -0.020, 0.015, 0.015) * front
    # Subtle soft mid-cheek taper below zygoma -> sculpted elegance (not puffy or flat!)
    sub_malar = g2(0.043, -0.048, 0.016, 0.018) * front
    y_fwd -= 0.0008 * sub_malar
    # Tapered oval jaw & delicate chin contour
    jaw_taper = np.clip(ax / 0.022, 0.0, 1.0) * g2(0.044, -0.078, 0.020, 0.022) * z_guard
    x -= np.sign(x) * 0.0019 * jaw_taper
    # Crisp clean submental under-chin plane (strictly above neck_seam_z)
    submental = np.exp(-((ax / 0.034) ** 2)) * np.exp(-(((h + 0.110) / 0.014) ** 2)) * np.clip((front_y - y_fwd + 0.020) / 0.042, 0.0, 1.0) * z_guard
    z_up += 0.0024 * submental

    # 2. Natural East-Asian almond eyelid contour & subtle epicanthic fold
    # Smooth gentle upper-inner epicanthic fullness + crisp almond upper lid shelf
    epi = g2(0.0175, 0.0042, 0.0068, 0.0042) * front
    y_fwd += 0.00075 * epi
    # Subtle delicate upper eyelid hood contour & gentle lower-lid aegyo-sal fullness (warm 41yo vitality!)
    upper_lid = g2(0.028, 0.0085, 0.013, 0.0038) * front
    y_fwd += 0.00055 * upper_lid
    lower_orb = g2(0.028, -0.0072, 0.013, 0.0032) * front
    y_fwd += 0.00045 * lower_orb

    # 3. Refined Japanese Nasal Anatomy (delicate bridge, soft nasal tip, recessed alar creases, clean nostrils!)
    nasion = g2(0.0, 0.0020, 0.0085, 0.0055) * front
    y_fwd -= 0.0010 * nasion  # Gentle authentic East-Asian soft nasion curve
    # Slender smooth nasal bridge & subtle planar sidewalls
    dorsum_v = np.clip((h + 0.031) / 0.024, 0.0, 1.0) * np.clip((-h - 0.001) / 0.007, 0.0, 1.0) * front
    dorsum_wall = np.exp(-(((ax - 0.0102) / 0.0042) ** 2)) * dorsum_v
    y_fwd -= 0.0008 * dorsum_wall
    x -= np.sign(x) * 0.0005 * dorsum_wall
    # Soft refined nasal tip lobule
    tip_h = float(lm["nose_tip"][2] - eye_z)
    tip_core = g2(0.0, tip_h, 0.0082, 0.0065) * front
    y_fwd -= 0.0009 * tip_core
    z_up += 0.0006 * tip_core
    # Soft rounded alar wings + crisp recessed alar-facial crease (kills "putty nose" look!)
    ala_dome = g2(0.0128, tip_h - 0.0018, 0.0046, 0.0044) * front
    y_fwd += 0.00055 * ala_dome
    alar_groove = g2(0.0168, tip_h - 0.0012, 0.0024, 0.0056) * front
    y_fwd -= 0.0014 * alar_groove
    # Recessed elliptical nostril pits underneath
    nostril_pit = g2(0.0076, tip_h - 0.0052, 0.0034, 0.0024) * front * np.clip((f_rel + 0.002) / 0.014, 0.0, 1.0)
    z_up += 0.0015 * nostril_pit
    y_fwd -= 0.0016 * nostril_pit

    # 4. Realistic Philtrum Columns, Subtle Cupid's Bow & Warm Natural Lip Contour
    lip_h = float(lm["lip_z"] - eye_z)
    phil_mid = g2(0.0, lip_h + 0.0115, 0.0036, 0.0052) * front
    phil_cols = g2(0.0056, lip_h + 0.0105, 0.0028, 0.0056) * front
    y_fwd -= 0.00085 * phil_mid
    y_fwd += 0.00070 * phil_cols

    # Subtle warm resting mouth corners & gentle labiomental crease below lower lip
    mouth_env = front * np.clip((0.038 - ax) / 0.014, 0.0, 1.0) * np.clip((0.018 - np.abs(h - lip_h)) / 0.009, 0.0, 1.0)
    z_up += 0.0009 * mouth_env * g2(0.022, lip_h, 0.0085, 0.0075)
    # Soft lower lip fullness + labiomental contour
    y_fwd += 0.00085 * g2(0.0, lip_h - 0.0058, 0.013, 0.0042) * front
    y_fwd -= 0.0011 * g2(0.0, lip_h - 0.0175, 0.015, 0.0048) * front

    # 5. Soft natural 41yo nasolabial cheek cushion warmth (subtle poise, NEVER plastic doll!)
    u_nl = np.clip((-h - 0.028) / 0.044, 0.0, 1.0)
    arc_nl = 0.0150 + 0.0210 * u_nl - 0.0060 * u_nl * u_nl
    nl_env = (np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.85) * front
    y_fwd += 0.00065 * np.exp(-(((ax - (arc_nl + 0.0068)) / 0.0082) ** 2)) * nl_env
    y_fwd -= 0.00042 * np.exp(-(((ax - arc_nl) / 0.0032) ** 2)) * nl_env

    # Hard verification: zero movement at or below neck_seam_z!
    delta = p - co_orig
    delta[co_orig[:, 2] <= neck_seam_z] = 0.0
    max_below = float(np.max(np.abs(delta[co_orig[:, 2] <= neck_seam_z]))) if np.any(co_orig[:, 2] <= neck_seam_z) else 0.0
    assert max_below == 0.0, f"Neck seam violation: max displacement below seam = {max_below}"

    co_new = co_orig + delta
    old_to_new = head_info.get("body_old_to_new")
    _seal_lips_blender_co(co_new, eye_z, front_y, old_to_new=old_to_new)
    co_new[co_orig[:, 2] <= neck_seam_z] = co_orig[co_orig[:, 2] <= neck_seam_z]

    # Commit back to mesh + preserve relative shape keys cleanly
    mesh.vertices.foreach_set("co", co_new.ravel())
    if has_sk:
        basis_kb = mesh.shape_keys.key_blocks["Basis"]
        total_delta = co_new - co_orig
        basis_kb.data.foreach_set("co", co_new.ravel())
        for kb in mesh.shape_keys.key_blocks:
            if kb.name == "Basis":
                continue
            sk_co = np.empty((n, 3), dtype=np.float64)
            kb.data.foreach_get("co", sk_co.ravel())
            sk_co += total_delta
            if kb.name == "smile_warm":
                _seal_lips_blender_co(sk_co, eye_z, front_y, old_to_new=old_to_new)
            kb.data.foreach_set("co", sk_co.ravel())
    mesh.update()

    # Keep fit synchronized if caller provided KeikoFit in head_info
    fit = head_info.get("fit")
    if fit is not None and old_to_new is not None:
        for old_vi, new_vi in old_to_new.items():
            bx, by, bz = co_new[new_vi]
            g_pt = np.array([bx, bz, -by], dtype=np.float64)
            if bz > neck_seam_z:
                fit.skin[old_vi] = g_pt
                if hasattr(fit, "skin_ref"):
                    fit.skin_ref[old_vi] = g_pt
                if hasattr(fit, "skin_body"):
                    fit.skin_body[old_vi] = g_pt
                if hasattr(fit, "dm"):
                    fit.dm[old_vi] = (g_pt - np.array([0.0, BARE_FOOT_Y, 0.0])) / np.array([-fit.scale, fit.scale, -fit.scale]) + np.array([0.0, fit.floor, 0.0])

    # Refresh measured landmarks into head_info
    head_info.update(_extract_body_landmarks(body_obj, head_info))
    max_head_disp = float(np.linalg.norm(co_new - co_orig, axis=1).max()) * 1000.0
    print(
        f"[KeikoFace] Post-MPFB head sculpt complete: max_head_disp={max_head_disp:.2f} mm | "
        f"neck_seam_z={neck_seam_z:.4f} m (0.000 mm below seam)"
    )


# ---------------------------------------------------------------------------
# Hair Material & BVH Helpers (Clean glTF COLOR_0 Native + Cycles Preview Swap)
# ---------------------------------------------------------------------------
def _prepare_fallback_hair_atlas_images(tex_dir: Path):
    """Compact 512x512 packed fallback alpha/normal from Keiko's dedicated atlas for GLB fallback."""
    cache_a = "kf_hair_atlas_alpha_512"
    cache_n = "kf_hair_atlas_normal_512"
    if cache_a in bpy.data.images and cache_n in bpy.data.images:
        return bpy.data.images[cache_a], bpy.data.images[cache_n]

    def load_down(src_name: str, dst_name: str):
        src = Path(tex_dir) / src_name
        if not src.exists():
            src = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "harlan_v2" / src_name
        im = bpy.data.images.load(str(src), check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        im.scale(512, 512)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        return P.create_packed_blender_image(dst_name, arr, is_data=True)

    return load_down("hair_atlas_alpha.png", cache_a), load_down("hair_atlas_normal.png", cache_n)


def _make_gltf_native_hair_material(mat_name: str, tex_dir: Path, blended: bool = False, is_scalp: bool = False):
    """
    Clean glTF-native direct COLOR_0 material: Blender emits EXACTLY ONE VEC4 COLOR_0 =
    (silver, ao, warmth, alpha) with ZERO COLOR_1, matching NpcUltraMaterials & hair_marschner_*.gdshader!
    """
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    mat.use_backface_culling = is_scalp
    mat.surface_render_method = "BLENDED" if blended else "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90 if is_scalp else 0.72
    bsdf.inputs["Metallic"].default_value = 0.0
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Color"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    if is_scalp:
        nt.links.new(vcol.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        img_a, img_n = _prepare_fallback_hair_atlas_images(tex_dir)
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_a
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n
        nrm_node = nt.nodes.new("ShaderNodeNormalMap")
        nrm_node.inputs["Strength"].default_value = 0.68
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Alpha"])
        nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
        nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def apply_cycles_hair_preview_materials(hair_objs: dict, tex_dir: Path) -> None:
    """Temporarily assign full-4K Cycles dark-espresso preview shaders for Cycles QA renders."""
    full_a_path = Path(tex_dir) / "hair_atlas_alpha.png"
    full_n_path = Path(tex_dir) / "hair_atlas_normal.png"
    img_a = bpy.data.images.load(str(full_a_path), check_existing=True)
    img_a.colorspace_settings.name = "Non-Color"
    img_n = bpy.data.images.load(str(full_n_path), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"

    specs = {
        "ScalpUnderCap": (True, True,  (0.014, 0.011, 0.010), 0.94, 0.04),
        "HairCore":      (False, False, (0.017, 0.013, 0.011), 0.42, 0.14),
        "HairFringe":    (True, False,  (0.018, 0.014, 0.012), 0.44, 0.12),
        "Eyebrows":      (True, False,  (0.020, 0.015, 0.013), 0.72, 0.05),
        "Eyelashes":     (True, False,  (0.011, 0.009, 0.008), 0.56, 0.08),
    }
    for nm, (blended, is_scalp, dark_rgb, rough, spec_ior) in specs.items():
        obj = hair_objs.get(nm)
        if obj is None or not obj.data.materials:
            continue
        mat = obj.data.materials[0]
        mat.use_backface_culling = is_scalp
        mat.surface_render_method = "BLENDED" if blended else "DITHERED"
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_ior
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.0 if (is_scalp or nm == "Eyebrows") else 0.03
            bsdf.inputs["Coat Roughness"].default_value = 0.36

        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(vcol.outputs["Color"], sep.inputs["Color"])
        comb_ao = nt.nodes.new("ShaderNodeCombineColor")
        nt.links.new(sep.outputs["Green"], comb_ao.inputs["Red"])
        nt.links.new(sep.outputs["Green"], comb_ao.inputs["Green"])
        nt.links.new(sep.outputs["Green"], comb_ao.inputs["Blue"])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 0.55
        mix_c.inputs["A"].default_value = (dark_rgb[0], dark_rgb[1], dark_rgb[2], 1.0)
        nt.links.new(comb_ao.outputs["Color"], mix_c.inputs["B"])
        nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])

        if is_scalp:
            nt.links.new(vcol.outputs["Alpha"], bsdf.inputs["Alpha"])
        else:
            tex_a = nt.nodes.new("ShaderNodeTexImage")
            tex_a.image = img_a
            math_a = nt.nodes.new("ShaderNodeMath")
            math_a.operation = "MULTIPLY"
            nt.links.new(tex_a.outputs["Color"], math_a.inputs[0])
            nt.links.new(vcol.outputs["Alpha"], math_a.inputs[1])
            nt.links.new(math_a.outputs["Value"], bsdf.inputs["Alpha"])

            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = img_n
            nrm_node = nt.nodes.new("ShaderNodeNormalMap")
            nrm_node.inputs["Strength"].default_value = 0.58 if nm != "Eyebrows" else 0.35
            nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
            nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def swap_hair_materials_for_gltf_export(hair_objs: dict, tex_dir: Path = KEIKO_TEX_DIR) -> None:
    """Restore clean glTF-native direct COLOR_0 materials (exact single COLOR_0, ZERO COLOR_1!)."""
    specs = {
        "ScalpUnderCap": ("Mat_ScalpUnderCap", True,  True),
        "HairCore":      ("Mat_HairCore",      False, False),
        "HairFringe":    ("Mat_HairFringe",    True,  False),
        "Eyebrows":      ("Mat_Eyebrows",      True,  False),
        "Eyelashes":     ("Mat_Eyelashes",     True,  False),
    }
    for nm, (mat_name, blended, is_scalp) in specs.items():
        obj = hair_objs.get(nm)
        if obj is None:
            continue
        mat = _make_gltf_native_hair_material(mat_name, tex_dir, blended=blended, is_scalp=is_scalp)
        obj.data.materials.clear()
        obj.data.materials.append(mat)


class _KeikoCranialRig:
    """World-space (Blender Z-up, +Y forward, +X character right) cranial landmarks & BVH."""

    def __init__(self, body_obj, eyes_obj, arm_obj):
        self.body_obj = body_obj
        self.arm_obj = arm_obj
        mesh = body_obj.data
        mw = body_obj.matrix_world
        if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
            basis = mesh.shape_keys.key_blocks["Basis"].data
            self.verts = np.array([tuple(mw @ basis[i].co) for i in range(len(mesh.vertices))], dtype=np.float64)
        else:
            self.verts = np.array([tuple(mw @ v.co) for v in mesh.vertices], dtype=np.float64)

        tris_full = []
        for poly in mesh.polygons:
            vs = list(poly.vertices)
            for k in range(1, len(vs) - 1):
                tris_full.append((vs[0], vs[k], vs[k + 1]))
        self.bvh_full = BVHTree.FromPolygons([tuple(v) for v in self.verts], tris_full)

        self.skull_top_z = float(self.verts[:, 2].max())
        head_v = self.verts[self.verts[:, 2] > self.skull_top_z - 0.25]
        self.nose_y = float(head_v[:, 1].max())
        self.back_y = float(head_v[:, 1].min())

        emw = eyes_obj.matrix_world
        ev = np.array([tuple(emw @ v.co) for v in eyes_obj.data.vertices], dtype=np.float64)
        self.eye_l = ev[ev[:, 0] < 0.0].mean(axis=0)  # Character LEFT (-X)
        self.eye_r = ev[ev[:, 0] > 0.0].mean(axis=0)  # Character RIGHT (+X)
        self.eye_z = float(0.5 * (self.eye_l[2] + self.eye_r[2]))
        self.eye_y = float(0.5 * (self.eye_l[1] + self.eye_r[1]))

        fh_mask = (np.abs(head_v[:, 0]) < 0.015) & (head_v[:, 2] > self.eye_z + 0.028) & (head_v[:, 2] < self.eye_z + 0.058)
        self.forehead_y = float(np.percentile(head_v[fh_mask, 1], 92)) if np.any(fh_mask) else (self.eye_y + 0.015)

        temple_v = head_v[(head_v[:, 2] > self.eye_z + 0.025) & (head_v[:, 2] < self.eye_z + 0.060)]
        self.skull_half_x = float(np.percentile(np.abs(temple_v[:, 0]), 98)) if len(temple_v) else 0.068

        # Select ONLY protruding ear pinna vertices (strictly |x| > skull_half_x + 0.002 -> excludes cheeks & skull!)
        ear_mask = (np.abs(head_v[:, 0]) > self.skull_half_x + 0.002) & (head_v[:, 2] > self.eye_z - 0.048) & (head_v[:, 2] < self.eye_z + 0.024)
        ear_pts = head_v[ear_mask]
        self.ear_top_z = float(np.percentile(ear_pts[:, 2], 99)) if len(ear_pts) else (self.eye_z + 0.012)
        self.ear_bot_z = float(np.percentile(ear_pts[:, 2], 1)) if len(ear_pts) else (self.eye_z - 0.042)
        self.ear_front_y = float(np.percentile(ear_pts[:, 1], 98)) if len(ear_pts) else 0.028
        self.ear_back_y = float(np.percentile(ear_pts[:, 1], 2)) if len(ear_pts) else -0.006
        self.ear_max_abs_x = float(np.percentile(np.abs(ear_pts[:, 0]), 99)) if len(ear_pts) else 0.088
        print(
            f"  [KeikoEarPinna] skull_hx={self.skull_half_x:.4f}, ear_max_x={self.ear_max_abs_x:.4f}, "
            f"y=[{self.ear_back_y:.4f}, {self.ear_front_y:.4f}], z=[{self.ear_bot_z:.4f}, {self.ear_top_z:.4f}]"
        )

        self.origin = np.array([0.0, 0.5 * (self.forehead_y + self.back_y) + 0.002, self.eye_z + 0.010], dtype=np.float64)

        # Ear-free cranium BVH for smooth crown raycasts
        ear_v_mask = (
            (np.abs(self.verts[:, 0]) > self.skull_half_x - 0.0012)
            & (self.verts[:, 1] > self.ear_back_y - 0.010)
            & (self.verts[:, 1] < self.ear_front_y + 0.006)
            & (self.verts[:, 2] > self.ear_bot_z - 0.010)
            & (self.verts[:, 2] < self.ear_top_z + 0.004)
        )
        tris_cran = [tri for tri in tris_full if not (ear_v_mask[tri[0]] or ear_v_mask[tri[1]] or ear_v_mask[tri[2]])]
        self.bvh_cranium = BVHTree.FromPolygons([tuple(v) for v in self.verts], tris_cran)

        chin_v = head_v[(np.abs(head_v[:, 0]) < 0.022) & (head_v[:, 1] > self.eye_y - 0.04) & (head_v[:, 2] < self.eye_z - 0.07)]
        self.chin_z = float(np.percentile(chin_v[:, 2], 4)) if len(chin_v) else (self.eye_z - 0.104)

        self.blink_deltas = None
        self.smile_deltas = None
        if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
            kb0 = mesh.shape_keys.key_blocks["Basis"].data
            rot_m = mw.to_3x3()
            if "eyes_closed" in mesh.shape_keys.key_blocks:
                kb1 = mesh.shape_keys.key_blocks["eyes_closed"].data
                self.blink_deltas = np.array(
                    [tuple(rot_m @ (kb1[i].co - kb0[i].co)) for i in range(len(mesh.vertices))],
                    dtype=np.float64,
                )
            if "smile_warm" in mesh.shape_keys.key_blocks:
                kb2 = mesh.shape_keys.key_blocks["smile_warm"].data
                self.smile_deltas = np.array(
                    [tuple(rot_m @ (kb2[i].co - kb0[i].co)) for i in range(len(mesh.vertices))],
                    dtype=np.float64,
                )

    def ray_cranium(self, direction):
        d = unit(direction)
        orig_v = Vector(self.origin)
        dir_v = Vector(d)
        outer = orig_v + dir_v * 0.28
        hit, nrm, _, _ = self.bvh_cranium.ray_cast(outer, -dir_v, 0.28)
        if hit is None:
            hit, nrm, _, _ = self.bvh_full.ray_cast(outer, -dir_v, 0.28)
        if hit is None:
            hit, nrm, _, _ = self.bvh_full.find_nearest(orig_v + dir_v * 0.085)
        p = np.array(hit, dtype=np.float64)
        n = unit(np.array(nrm, dtype=np.float64))
        if np.dot(n, d) < 0.0:
            n = -n
        return p, n

    def clear_body(self, pt, min_clear: float = 0.0038):
        hit, nrm, _, _ = self.bvh_full.find_nearest(Vector(pt))
        p_near = np.array(hit, dtype=np.float64)
        n_near = unit(np.array(nrm, dtype=np.float64))
        signed = float(np.dot(pt - p_near, n_near))
        if signed < min_clear:
            return p_near + n_near * min_clear
        return pt

    def sample_morph(self, pt: np.ndarray, deltas: Optional[np.ndarray], scale: float = 1.0) -> np.ndarray:
        if deltas is None:
            return np.zeros(3, dtype=np.float64)
        d2 = np.sum((self.verts - pt[None, :]) ** 2, axis=1)
        idx = np.argpartition(d2, 8)[:8]
        w = 1.0 / np.maximum(np.sqrt(d2[idx]), 2e-4)
        w /= w.sum()
        return (w[:, None] * deltas[idx]).sum(axis=0) * scale


def _keiko_hairline_elev(t: float) -> float:
    """Smooth feminine East-Asian hairline: stays cleanly ABOVE ear attachment (abs(t)~1.35..1.85) so ScalpUnderCap NEVER clips into ear concha!"""
    a = abs(t)
    knots_a = [0.00, 0.28, 0.56, 0.82, 1.08, 1.32, 1.56, 1.84, 2.15, 2.60, math.pi]
    knots_e = [0.400, 0.410, 0.420, 0.360, 0.195, 0.165, 0.175, 0.110, -0.320, -0.620, -0.710]
    return float(np.interp(a, knots_a, knots_e))


class _HairCardBuilder:
    def __init__(self):
        self.verts: List[np.ndarray] = []
        self.uvs: List[Tuple[float, float]] = []
        self.colors: List[Tuple[float, float, float, float]] = []
        self.faces: List[tuple] = []
        self.blink_deltas: List[np.ndarray] = []
        self.smile_deltas: List[np.ndarray] = []
        self.card_count = 0

    def add_card(
        self,
        path: np.ndarray,
        origin: np.ndarray,
        width: float,
        u_bounds: Tuple[float, float],
        silver_vals: np.ndarray,
        ao_vals: np.ndarray,
        warm_vals: np.ndarray,
        alpha_vals: np.ndarray,
        cup_depth: float = 0.14,
        roll: float = 0.0,
        v_top: float = 0.992,
        v_bot: float = 0.015,
        width_profile=None,
        flip_u: bool = False,
    ) -> None:
        m = len(path)
        u0, u1 = (u_bounds[1], u_bounds[0]) if flip_u else u_bounds
        u_cols = (u0, 0.5 * (u0 + u1), u1)
        s = np.linspace(0.0, 1.0, m, dtype=np.float64)
        v_base = len(self.verts)
        prev_side = None

        for j in range(m):
            p = path[j]
            tan = unit(path[min(m - 1, j + 1)] - path[max(0, j - 1)])
            rad_out = unit(p - origin)
            side = np.cross(rad_out, tan)
            if np.linalg.norm(side) < 1e-6:
                side = prev_side if prev_side is not None else np.array([1.0, 0.0, 0.0])
            else:
                side = unit(side)
                if prev_side is not None and np.dot(side, prev_side) < 0.0:
                    side = -side
            prev_side = side
            nrm = unit(np.cross(tan, side))
            if np.dot(nrm, rad_out) < 0.0:
                nrm = -nrm

            w_fac = float(width_profile[j]) if width_profile is not None else (0.90 + 0.16 * math.sin(math.pi * s[j]) - 0.14 * (s[j] ** 2.2))
            half_w = 0.5 * width * max(0.22, w_fac)
            v_coord = v_top + (v_bot - v_top) * s[j]
            sin_s = math.sin(math.pi * s[j])

            for k_idx, side_i in enumerate((-1.0, 0.0, 1.0)):
                # Taper cross-section cup to 0 at roots & wrap outer edges onto cranium curvature -> ZERO crown ridges!
                cup_env = smoothstep_f(0.0, 0.28, float(s[j]))
                arch = cup_depth * cup_env * half_w * (1.0 - side_i * side_i)
                crown_wrap = -(1.0 - smoothstep_f(0.0, 0.45, float(s[j]))) * (half_w * half_w) * 7.0 * (side_i * side_i)
                twist = side_i * roll * half_w * sin_s
                pos = p + (side_i * half_w) * side + (arch + crown_wrap + twist) * nrm
                self.verts.append(pos)
                self.uvs.append((u_cols[k_idx], v_coord))
                edge_a = float(alpha_vals[j]) * (0.95 if side_i != 0.0 else 1.0)
                self.colors.append((
                    float(np.clip(silver_vals[j], 0.0, 1.0)),
                    float(np.clip(ao_vals[j], 0.0, 1.0)),
                    float(np.clip(warm_vals[j], 0.0, 1.0)),
                    float(np.clip(edge_a, 0.0, 1.0)),
                ))
                self.blink_deltas.append(np.zeros(3, dtype=np.float64))
                self.smile_deltas.append(np.zeros(3, dtype=np.float64))

            if j > 0:
                r0 = v_base + (j - 1) * 3
                r1 = v_base + j * 3
                self.faces.append((r0 + 0, r1 + 0, r1 + 1, r0 + 1))
                self.faces.append((r0 + 1, r1 + 1, r1 + 2, r0 + 2))
        self.card_count += 1

    def build_object(self, name: str, arm_obj, mat, with_morphs: bool = False):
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
                col_attr.data[li].color = (float(cols[vi, 0]), float(cols[vi, 1]), float(cols[vi, 2]), float(cols[vi, 3]))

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

        if with_morphs:
            bd = np.array(self.blink_deltas, dtype=np.float64)
            sd = np.array(self.smile_deltas, dtype=np.float64)
            obj.shape_key_add(name="Basis", from_mix=False)
            sk_b = obj.shape_key_add(name="eyes_closed", from_mix=False)
            sk_s = obj.shape_key_add(name="smile_warm", from_mix=False)
            for i in range(len(mesh.vertices)):
                sk_b.data[i].co = Vector(verts[i] + bd[i])
                sk_s.data[i].co = Vector(verts[i] + sd[i])
            obj.active_shape_key_index = 0
            for kb in obj.data.shape_keys.key_blocks:
                kb.value = 0.0

        vg = obj.vertex_groups.new(name="head")
        vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        obj.parent = arm_obj
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj

        mesh.calc_loop_triangles()
        print(f"  [KeikoHead] {name:16s}: {len(mesh.loop_triangles):5d} tris ({self.card_count:3d} cards)")
        return obj


def _remove_existing_object(name: str) -> None:
    obj = bpy.data.objects.get(name)
    if obj is not None:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data and data.users == 0 and isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)


def _measure_eye_iris_uvs(eyes_obj) -> Tuple[Tuple[float, float], Tuple[float, float], float]:
    """
    Measure exact (u, v_topdown) iris corneal pole centers directly from the Eyes mesh UV map!
    Selects the exact geometric corneal pole vertex (max forward +Y minus radial offset from eye center)
    on each eyeball, matching MPFB2's canonical (0.7060, 0.2935) & (0.2929, 0.6947) poles to <0.001 UV!
    """
    mesh = eyes_obj.data
    uv_layer = mesh.uv_layers.active
    if uv_layer is None:
        return (0.7060, 0.2935), (0.2929, 0.6947), 0.121

    v_co = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float64)
    v2uv = {}
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv = uv_layer.data[li].uv
            if not (uv.x > 0.85 and uv.y < 0.15):
                v2uv[vi] = (float(uv.x), float(1.0 - uv.y))

    centers = []
    for side_mask in (v_co[:, 0] > 0.0, v_co[:, 0] < 0.0):
        ids = [int(i) for i in np.flatnonzero(side_mask) if int(i) in v2uv]
        if not ids:
            continue
        pts = v_co[ids]
        ec = pts.mean(axis=0)
        # In Blender Z-up (+Y forward): corneal pole has max +Y and min radial distance in XZ!
        best = max(ids, key=lambda i: v_co[i, 1] - 0.6 * math.hypot(v_co[i, 0] - ec[0], v_co[i, 2] - ec[2]))
        centers.append(v2uv[best])

    if len(centers) == 2:
        centers.sort(key=lambda c: -c[0])
        # Sanity check against canonical MPFB2 poles; never drift off-axis
        if abs(centers[0][0] - 0.706) < 0.03 and abs(centers[1][0] - 0.293) < 0.03:
            return centers[0], centers[1], 0.121
    return (0.7060, 0.2935), (0.2929, 0.6947), 0.121


# ---------------------------------------------------------------------------
# Exported API #3: build_head_groom_and_eyes(armature, body_obj, head_info, tex_dir) -> list
# ---------------------------------------------------------------------------
def build_head_groom_and_eyes(armature, body_obj, head_info: dict, tex_dir: Path) -> list:
    """
    Build/replace all 7 hero head/hair/eye meshes for Dr. Keiko Takahashi:
      - Eyes, EyeWetness, ScalpUnderCap, HairCore, HairFringe, Eyebrows, Eyelashes
    All cleanly skinned to `rig.game_engine` (`head` bone), with `eyes_closed` & `smile_warm`
    morph targets on EyeWetness, Eyebrows, and Eyelashes!
    Total head/hair/eyes bundle strictly <= 22,000 tris.
    """
    if head_info is None:
        head_info = {}
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)

    # Ensure Keiko's dedicated 4K Cycles straight-silky bob + brow/lash atlas exists!
    bake_keiko_hair_atlas_cycles(
        tex_dir,
        qa_dir=head_info.get("qa_dir"),
        force=bool(head_info.get("force_bake_atlas", False)),
    )

    for nm in ("Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        _remove_existing_object(nm)

    # ------------------------------------------------------------------
    # 1. Build High-Poly Eyes (cleanly stripped of outer moisture sphere)
    # ------------------------------------------------------------------
    fit = head_info.get("fit")
    if fit is not None:
        ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
    else:
        # Standalone fallback directly from MPFB2 assets zip positioned onto body_obj eye landmarks
        lm_tmp = _extract_body_landmarks(body_obj, head_info)
        with zipfile.ZipFile(P.ASSETS_ZIP) as zf:
            raw_v, euv, efaces = P.parse_obj(zf.read("eyes/high-poly/high-poly.obj").decode("utf8", "ignore"))
        ev = raw_v.astype(np.float64) * 0.095
        ev_c = ev.mean(axis=0)
        target_c = np.array([0.0, lm_tmp["eye_z"], -lm_tmp["front_y"]], dtype=np.float64)
        ev = (ev - ev_c) + target_c

    efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
    eyes_obj, _ = P.create_blender_mesh_obj("Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), armature)
    S3.triangulate(eyes_obj)
    eyes_obj.data.calc_loop_triangles()
    print(f"  [KeikoHead] {'Eyes':16s}: {len(eyes_obj.data.loop_triangles):5d} tris")

    # Measure exact iris UVs from Eyes mesh and store for texture baker + ultra_config.json!
    c_a, c_b, r_uv = _measure_eye_iris_uvs(eyes_obj)
    head_info["iris_center_a"] = list(c_a)
    head_info["iris_center_b"] = list(c_b)
    head_info["iris_radius_uv"] = r_uv
    print(f"  [KeikoEyes] Measured exact iris UVs: A=({c_a[0]:.4f}, {c_a[1]:.4f}), B=({c_b[0]:.4f}, {c_b[1]:.4f}), r={r_uv:.4f}")

    # Build cranial BVH rig on the exact refined body_obj + eyes_obj!
    rig = _KeikoCranialRig(body_obj, eyes_obj, armature)
    origin = rig.origin
    rng = np.random.default_rng(43047)
    rand = rng.uniform

    # ------------------------------------------------------------------
    # 2. EyeWetness (smooth lower-lid tear meniscus + pink medial caruncle, eyes_closed + smile_warm!)
    # ------------------------------------------------------------------
    w_verts, w_uvs, w_faces, w_blink, w_smile = [], [], [], [], []
    eye_r = 0.0117
    for sign in (-1.0, 1.0):
        # In Blender Z-up (+Y forward): eye_l is -X, eye_r is +X
        ec_bl = rig.eye_l if sign < 0 else rig.eye_r
        ec_g = np.array([ec_bl[0], ec_bl[2], -ec_bl[1]], dtype=np.float64)
        n_u = 14
        az_vals = np.linspace(-0.42, 0.48, n_u) * sign
        el_bot, el_top = -0.34, -0.21
        v_start = len(w_verts)
        for j, el in enumerate((el_bot, 0.5 * (el_bot + el_top), el_top)):
            for i, az in enumerate(az_vals):
                t_u = i / float(n_u - 1)
                e_cur = el - 0.045 * math.sin(math.pi * t_u)
                r_cur = eye_r + (0.00034 if j == 1 else 0.00009)
                p_g = ec_g + np.array([
                    r_cur * math.cos(e_cur) * math.sin(az),
                    r_cur * math.sin(e_cur),
                    -r_cur * math.cos(e_cur) * math.cos(az),
                ])
                p_bl = P.godot_to_blender(p_g)
                s_d_bl = rig.sample_morph(p_bl, rig.smile_deltas, scale=0.45)
                s_d_g = np.array([s_d_bl[0], s_d_bl[2], -s_d_bl[1]], dtype=np.float64)
                w_verts.append(p_g)
                w_uvs.append((0.05 + 0.38 * t_u, j / 2.0))
                w_blink.append(np.array([0.0, 0.0, 0.0016], dtype=np.float64))
                w_smile.append(s_d_g)
        for j in range(2):
            for i in range(n_u - 1):
                a = v_start + j * n_u + i
                poly = [(a, a), (a + 1, a + 1), (a + n_u + 1, a + n_u + 1), (a + n_u, a + n_u)]
                w_faces.append(poly if sign > 0 else poly[::-1])

        car_c = ec_g + np.array([-sign * 0.0103, -0.0014, -0.0068])
        n_ring, n_lat = 8, 4
        c_start = len(w_verts)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.85
            for i in range(n_ring):
                th = i * TAU / n_ring
                p_g = car_c + np.array([
                    0.0010 * math.cos(phi) * math.cos(th),
                    0.0008 * math.sin(phi),
                    0.0008 * math.cos(phi) * math.sin(th),
                ])
                w_verts.append(p_g)
                w_uvs.append((0.60 + 0.32 * (i / float(n_ring)), j / float(n_lat - 1)))
                w_blink.append(np.array([0.0, 0.0, 0.0011], dtype=np.float64))
                w_smile.append(np.zeros(3, dtype=np.float64))
        for j in range(n_lat - 1):
            for i in range(n_ring):
                ni = (i + 1) % n_ring
                a = c_start + j * n_ring + i
                b, c, d = c_start + j * n_ring + ni, c_start + (j + 1) * n_ring + ni, c_start + (j + 1) * n_ring + i
                w_faces.append([(a, a), (b, b), (c, c), (d, d)])

    wetness_obj, _ = P.create_blender_mesh_obj(
        "EyeWetness",
        np.array(w_verts, dtype=np.float64),
        np.array(w_uvs, dtype=np.float64),
        w_faces,
        [[("head", 1.0)]] * len(w_verts),
        armature,
        [np.array(w_blink, dtype=np.float64), np.array(w_smile, dtype=np.float64)],
        ["eyes_closed", "smile_warm"],
    )
    S3.triangulate(wetness_obj)
    wetness_obj.active_shape_key_index = 0
    if wetness_obj.data.shape_keys:
        for kb in wetness_obj.data.shape_keys.key_blocks:
            kb.value = 0.0
    mat_wet = P.make_pbr_material("Mat_EyeWetness", base_color=(0.82, 0.56, 0.54, 1.0), roughness=0.04, metallic=0.0, double_sided=True)
    bsdf_w = next(n for n in mat_wet.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_w.inputs["Alpha"].default_value = 0.08
    mat_wet.surface_render_method = "BLENDED"
    wetness_obj.data.materials.append(mat_wet)
    wetness_obj.data.calc_loop_triangles()
    print(f"  [KeikoHead] {'EyeWetness':16s}: {len(wetness_obj.data.loop_triangles):5d} tris")

    # ------------------------------------------------------------------
    # 3. ScalpUnderCap (tightly BVH-conformed opaque dark-espresso scalp, ZERO scalp gaps!)
    # ------------------------------------------------------------------
    t_part = -0.34  # Natural off-center left hair part (character's left = -X)
    acc_sc = _HairCardBuilder()
    n_t = 48
    f_levels = np.linspace(0.02, 0.96, 11)
    angles = np.linspace(-math.pi, math.pi, n_t, endpoint=False)
    for f in f_levels:
        for i, t_ang in enumerate(angles):
            low = _keiko_hairline_elev(float(t_ang))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t_ang) * math.cos(e), math.cos(t_ang) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            pos = p_sk + n_sk * (0.0007 + 0.0006 * smoothstep_f(0.06, 0.28, float(f)))
            front_inset = 0.065 * math.exp(-((abs(t_ang) / 1.20) ** 2))
            alpha = smoothstep_f(0.04 + front_inset, 0.16 + front_inset, float(f))
            # Keep opaque dark-espresso density across full crown/back/sides (zero pale scalp gaps!)
            # Fade ScalpUnderCap cleanly to 0 near both ear pinnae so it NEVER pokes through ear conchae!
            near_ear = (abs(pos[0]) > rig.skull_half_x - 0.008) and (rig.ear_bot_z - 0.008 < pos[2] < rig.ear_top_z + 0.006) and (rig.ear_back_y - 0.006 < pos[1] < rig.ear_front_y + 0.008)
            if near_ear:
                alpha = 0.0
            acc_sc.verts.append(pos)
            acc_sc.uvs.append((i / float(n_t), float(f)))
            acc_sc.colors.append((0.0, 0.72 + 0.22 * float(f), 0.45, alpha))
            acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
            acc_sc.smile_deltas.append(np.zeros(3, dtype=np.float64))
    p_apex, n_apex = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    apex_idx = len(acc_sc.verts)
    acc_sc.verts.append(p_apex + n_apex * 0.0013)
    acc_sc.uvs.append((0.5, 1.0))
    acc_sc.colors.append((0.0, 0.94, 0.45, 1.0))
    acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    acc_sc.smile_deltas.append(np.zeros(3, dtype=np.float64))
    for j in range(len(f_levels) - 1):
        for i in range(n_t):
            ni = (i + 1) % n_t
            v00, v01 = j * n_t + i, j * n_t + ni
            v10, v11 = (j + 1) * n_t + i, (j + 1) * n_t + ni
            acc_sc.faces.append((v00, v10, v11, v01))
    top_r = (len(f_levels) - 1) * n_t
    for i in range(n_t):
        acc_sc.faces.append((top_r + i, apex_idx, top_r + (i + 1) % n_t))
    acc_sc.card_count = 1
    scalp_obj = acc_sc.build_object(
        "ScalpUnderCap", armature,
        _make_gltf_native_hair_material("Mat_ScalpUnderCap", tex_dir, blended=True, is_scalp=True),
    )

    # ------------------------------------------------------------------
    # 4. HairCore: Lush Multi-Tiered Chin-Length Japanese Bob (Tucked Behind Left Ear + Soft Side-Swept Bangs!)
    # ------------------------------------------------------------------
    # Balanced classic chin-length graduated Japanese bob hem (neat, refined salon line clearing lab collar!)
    z_bob_front = rig.chin_z - 0.003
    z_bob_side = rig.chin_z + 0.002
    z_bob_back = rig.chin_z + 0.010

    def bob_z_at(t_az: float) -> float:
        a = abs(t_az)
        if a < 1.7:
            w = smoothstep_f(1.0, 1.7, a)
            return z_bob_front * (1.0 - w) + z_bob_side * w
        w = smoothstep_f(1.7, math.pi, a)
        return z_bob_side * (1.0 - w) + z_bob_back * w

    # Helper: Smooth anatomical ear guard (left ear strictly tucked behind pinna; right ear smoothly clears outer helix!)
    def enforce_ear_guard(pt: np.ndarray, is_tuck_left: bool) -> np.ndarray:
        out = pt.copy()
        # Left side (-X, tucked cleanly behind left ear): keep strictly behind ear_back_y throughout ear Z-band!
        if is_tuck_left and out[0] < -0.044 and (rig.ear_bot_z - 0.014) < out[2] < (rig.ear_top_z + 0.004):
            if out[1] > rig.ear_back_y - 0.010:
                out[1] = rig.ear_back_y - 0.010
        # Right side (+X, sleek curtain draping OVER right ear): gentle Gaussian lateral clearance -> ZERO pink ear sliver & ZERO bump!
        elif (not is_tuck_left) and out[0] > 0.056:
            z_mid = 0.5 * (rig.ear_bot_z + rig.ear_top_z)
            y_mid = 0.5 * (rig.ear_back_y + rig.ear_front_y)
            gz = math.exp(-(((out[2] - z_mid) / 0.044) ** 2))
            gy = math.exp(-(((out[1] - y_mid) / 0.032) ** 2))
            env = gz * gy
            if env > 0.04:
                req_x = (rig.skull_half_x + 0.007) + (rig.ear_max_abs_x + 0.0044 - (rig.skull_half_x + 0.007)) * env
                if out[0] < req_x:
                    out[0] = req_x
        return out

    def make_bob_path(
        t_start: float,
        t_end: float,
        e_start: float,
        z_end: float,
        crown_loft: float,
        side_flare: float,
        c_tuck: float,
        n_pts: int = 12,
        min_clear: float = 0.0044,
        ear_tuck_left: bool = False,
    ) -> np.ndarray:
        """
        Smooth high-resolution 12-segment cubic Bezier bob curtain emerging tangent to the skull
        at the crown/part line with a continuous sleek Japanese salon inward C-curve silhouette!
        """
        s = np.linspace(0.0, 1.0, n_pts, dtype=np.float64)
        dt = ((t_end - t_start + math.pi) % TAU) - math.pi
        path = np.empty((n_pts, 3), dtype=np.float64)

        d0 = np.array([math.sin(t_start) * math.cos(e_start), math.cos(t_start) * math.cos(e_start), math.sin(e_start)])
        p_root, n_root = rig.ray_cranium(d0)
        p_root = p_root + n_root * 0.0012

        if ear_tuck_left:
            t_eq = min(-2.02, t_end - 0.14)
            e_eq = 0.04
            d_eq = np.array([math.sin(t_eq) * math.cos(e_eq), math.cos(t_eq) * math.cos(e_eq), math.sin(e_eq)])
            p_sk_eq, _ = rig.ray_cranium(d_eq)
            p_eq = p_sk_eq + np.array([math.sin(t_eq), math.cos(t_eq), 0.08]) * (crown_loft + side_flare * 0.65)
            p_eq[1] = min(p_eq[1], rig.ear_back_y - 0.012)
            t_bot = min(-2.04, t_end)
            rad_eq = math.hypot(p_eq[0] - origin[0], p_eq[1] - origin[1])
            h_dir = np.array([math.sin(t_bot), math.cos(t_bot), 0.0])
            rad_bot = max(0.052, rad_eq + side_flare * 0.06 - c_tuck * 0.92)
            p_bot = np.array([origin[0] + h_dir[0] * rad_bot, origin[1] + h_dir[1] * rad_bot, z_end])
        else:
            t_eq = t_end - 0.12 * dt
            e_eq = 0.10
            d_eq = np.array([math.sin(t_eq) * math.cos(e_eq), math.cos(t_eq) * math.cos(e_eq), math.sin(e_eq)])
            p_sk_eq, _ = rig.ray_cranium(d_eq)
            # Smooth continuous clearance strictly over right ear (+X) — zero kink at cheek, zero pink ear sliver in profile!
            ear_cover = 0.0165 * math.exp(-(((abs(t_eq) - 1.58) / 0.38) ** 2))
            occ_vol = 0.0046 * smoothstep_f(1.9, math.pi, abs(t_eq))
            p_eq = p_sk_eq + np.array([math.sin(t_eq), math.cos(t_eq), 0.06]) * (crown_loft + side_flare + ear_cover + occ_vol)
            t_bot = t_end
            rad_eq = math.hypot(p_eq[0] - origin[0], p_eq[1] - origin[1])
            h_dir = np.array([math.sin(t_bot), math.cos(t_bot), 0.0])
            rad_bot = max(0.050, rad_eq + side_flare * 0.04 - c_tuck)
            p_bot = np.array([origin[0] + h_dir[0] * rad_bot, origin[1] + h_dir[1] * rad_bot, z_end])

        t_mt = t_start + dt * 0.52
        e_mt = max(0.76, e_start * 0.66)
        d_mt = np.array([math.sin(t_mt) * math.cos(e_mt), math.cos(t_mt) * math.cos(e_mt), math.sin(e_mt)])
        p_mt, n_mt = rig.ray_cranium(d_mt)
        c1 = p_mt + n_mt * (crown_loft * 0.96)
        c2 = p_eq + np.array([h_dir[0] * (side_flare * 0.28), h_dir[1] * (side_flare * 0.28), (z_end - p_eq[2]) * 0.44])

        for k, u in enumerate(s):
            om = 1.0 - u
            pt = (om ** 3) * p_root + 3.0 * (om ** 2) * u * c1 + 3.0 * om * (u ** 2) * c2 + (u ** 3) * p_bot
            pt = enforce_ear_guard(pt, ear_tuck_left)
            pt = rig.clear_body(pt, min_clear=min_clear if k > 1 else 0.0012)
            path[k] = pt
        for _ in range(3):
            path[1:-1] = 0.25 * (path[:-2] + 2.0 * path[1:-1] + path[2:])
        for k in range(1, n_pts):
            pt_k = enforce_ear_guard(path[k], True) if ear_tuck_left else path[k]
            path[k] = rig.clear_body(pt_k, min_clear=min_clear if k > 1 else 0.0012)
        return path

    acc_core = _HairCardBuilder()

    def emit_core(path, width, col_key, ao_val, cup=0.14, width_profile=None, v_top=0.990, v_bot=0.018):
        m = len(path)
        s = np.linspace(0.0, 1.0, m)
        silv = np.zeros(m, dtype=np.float64)
        ao = np.clip(ao_val * (0.84 + 0.18 * s), 0.56, 1.0)
        warm = np.full(m, float(np.clip(0.46 + rng.normal(0.0, 0.08), 0.28, 0.68)))
        alpha = np.ones(m, dtype=np.float64)
        acc_core.add_card(
            path, origin, width, COL_UV[col_key], silv, ao, warm, alpha,
            cup_depth=cup, roll=float(rand(-0.035, 0.035)),
            v_top=v_top, v_bot=v_bot, width_profile=width_profile, flip_u=bool(rng.random() < 0.5),
        )

    # Tapered root profile (0.36 at root -> zero protruding corners at crown apex!)
    bob_w_prof = np.interp(np.linspace(0.0, 1.0, 12), [0.0, 0.14, 0.36, 0.70, 0.88, 1.0], [0.36, 0.82, 1.08, 1.06, 0.96, 0.84])

    # Tier 1A: Lush Inner Foundation Bob Curtain (sleek inward jaw-hugging right curtain + full right ear coverage!)
    for t_abs in np.linspace(0.92, math.pi, 34):
        tj = t_abs + rand(-0.014, 0.014)
        t_end = max(0.96, tj + rand(-0.02, 0.03))
        cheek_w = 1.0 - smoothstep_f(0.92, 1.40, t_end)
        path = make_bob_path(
            tj, t_end, e_start=rand(1.24, 1.42),
            z_end=bob_z_at(t_end) + rand(-0.003, 0.004),
            crown_loft=rand(0.0068, 0.0088), side_flare=rand(0.0050, 0.0076) * (1.0 - 0.20 * cheek_w),
            c_tuck=rand(0.024, 0.031) * (1.0 + 0.14 * cheek_w), n_pts=12,
            min_clear=0.0064 if cheek_w > 0.2 else 0.0048, ear_tuck_left=False,
        )
        emit_core(path, width=rand(0.036, 0.044), col_key="core", ao_val=0.72, cup=0.11, width_profile=bob_w_prof)

    # Left side (-X, tucked gracefully over/behind left ear!): 28 smooth cards
    for t_abs in np.linspace(1.18, math.pi, 28):
        is_tuck_zone = t_abs < 2.00
        tj = -(t_abs + rand(-0.016, 0.016))
        t_end = -(max(1.94, t_abs + 0.16) if is_tuck_zone else min(math.pi, t_abs + rand(-0.02, 0.03)))
        path = make_bob_path(
            tj, t_end, e_start=rand(1.24, 1.42),
            z_end=bob_z_at(t_end) + rand(-0.003, 0.004),
            crown_loft=rand(0.0068, 0.0088), side_flare=rand(0.0050, 0.0078),
            c_tuck=rand(0.022, 0.029), n_pts=12,
            min_clear=0.0050, ear_tuck_left=is_tuck_zone,
        )
        emit_core(path, width=rand(0.035, 0.043), col_key="core", ao_val=0.72, cup=0.11, width_profile=bob_w_prof)

    # Tier 1B: Dedicated Lower-Occipital & Nape Thick Inner Backing (tucked strictly INSIDE Tier 1A -> ZERO profile poke-out!)
    nape_w_prof = np.interp(np.linspace(0.0, 1.0, 8), [0.0, 0.2, 0.6, 1.0], [0.76, 1.04, 1.02, 0.88])
    for t_b in np.linspace(-1.38, 1.38, 24):
        tj = math.pi + t_b + rand(-0.020, 0.020)
        e0 = rand(-0.18, 0.14)
        n_pts = 8
        s = np.linspace(0.0, 1.0, n_pts)
        d0 = np.array([math.sin(tj) * math.cos(e0), math.cos(tj) * math.cos(e0), math.sin(e0)])
        p_root, n_root = rig.ray_cranium(d0)
        p_root = p_root + n_root * 0.0016
        z_end = z_bob_back + rand(0.001, 0.007)
        rad_top = math.hypot(p_root[0] - origin[0], p_root[1] - origin[1])
        h_dir = np.array([math.sin(tj), math.cos(tj), 0.0])
        rad_bot = max(0.050, rad_top - rand(0.017, 0.023))
        p_bot = np.array([origin[0] + h_dir[0] * rad_bot, origin[1] + h_dir[1] * rad_bot, z_end])
        c1 = p_root + np.array([h_dir[0] * 0.004, h_dir[1] * 0.004, (z_end - p_root[2]) * 0.36])
        c2 = p_bot + np.array([h_dir[0] * 0.005, h_dir[1] * 0.005, (p_root[2] - z_end) * 0.30])
        path = np.empty((n_pts, 3), dtype=np.float64)
        for k, u in enumerate(s):
            om = 1.0 - u
            pt = (om ** 3) * p_root + 3.0 * (om ** 2) * u * c1 + 3.0 * om * (u ** 2) * c2 + (u ** 3) * p_bot
            path[k] = rig.clear_body(pt, min_clear=0.0032)
        emit_core(path, width=rand(0.036, 0.044), col_key="core", ao_val=0.66, cup=0.08, width_profile=nape_w_prof, v_top=0.98, v_bot=0.10)

    # Tier 1C: Silky Smooth Crown Dome & Off-Center Part Seal (28 sleek flush dome-hugging cards, ZERO crown ridges!)
    dome_w_prof = np.interp(np.linspace(0.0, 1.0, 9), [0.0, 0.18, 0.50, 0.85, 1.0], [0.34, 0.84, 1.08, 0.96, 0.74])
    for k in range(28):
        go_right = k < 17
        if go_right:
            f_r = k / 16.0
            t_start = t_part + 0.01 + f_r * 0.22
            t_end = 0.24 + f_r * 1.75
        else:
            f_l = (k - 17) / 10.0
            t_start = t_part - 0.01 - f_l * 0.18
            t_end = -0.64 - f_l * 1.45
        e_start = rand(1.36, 1.48)
        e_end = rand(0.30, 0.52)
        n_pts = 9
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t_start + (t_end - t_start) * (u ** 0.90)
            eu = e_start + (e_end - e_start) * (u ** 1.04)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0014 + 0.0062 * math.sin(math.pi * (u ** 0.78)) + 0.0020 * u
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0014 if j == 0 else 0.0040)
        emit_core(path, width=rand(0.028, 0.036), col_key="crown", ao_val=0.88, cup=0.06, width_profile=dome_w_prof)

    # Tier 2: Layered Mid & Outer Silky Bob Curtains (66 smooth 12-seg cards hugging crown smoothly!)
    for t_abs in np.linspace(0.92, math.pi, 40):
        tj = t_abs + rand(-0.015, 0.015)
        t_end = max(0.96, tj + rand(-0.02, 0.03))
        cheek_w = 1.0 - smoothstep_f(0.92, 1.40, t_end)
        layer_lift = rand(-0.002, 0.010)
        path = make_bob_path(
            tj, t_end, e_start=rand(1.26, 1.44),
            z_end=bob_z_at(t_end) + layer_lift,
            crown_loft=rand(0.0082, 0.0104), side_flare=rand(0.0060, 0.0088) * (1.0 - 0.22 * cheek_w),
            c_tuck=rand(0.025, 0.032) * (1.0 + 0.14 * cheek_w), n_pts=12,
            min_clear=0.0068 if cheek_w > 0.2 else 0.0054, ear_tuck_left=False,
        )
        emit_core(path, width=rand(0.028, 0.035), col_key="crown", ao_val=0.92, cup=0.12, width_profile=bob_w_prof)

    for t_abs in np.linspace(1.16, math.pi - 0.04, 26):
        is_tuck_zone = t_abs < 2.00
        tj = -(t_abs + rand(-0.018, 0.018))
        t_end = -(max(1.94, t_abs + 0.16) if is_tuck_zone else min(math.pi, t_abs + rand(-0.02, 0.03)))
        layer_lift = rand(-0.002, 0.010)
        path = make_bob_path(
            tj, t_end, e_start=rand(1.26, 1.44),
            z_end=bob_z_at(t_end) + layer_lift,
            crown_loft=rand(0.0082, 0.0104), side_flare=rand(0.0062, 0.0092),
            c_tuck=rand(0.023, 0.030), n_pts=12,
            min_clear=0.0054, ear_tuck_left=is_tuck_zone,
        )
        emit_core(path, width=rand(0.028, 0.035), col_key="crown", ao_val=0.92, cup=0.12, width_profile=bob_w_prof)

    # Tier 3: Refined Salon-Cut Diagonal Side-Swept Japanese Bangs + Continuous Left-Temple Ear-Tuck!
    # Graceful brow-skimming side-swept bangs (~10-14 mm longer than micro-bangs) + non-intersecting depth stratification!
    bang_w_prof = np.interp(np.linspace(0.0, 1.0, 10), [0.0, 0.16, 0.48, 0.80, 1.0], [0.38, 0.86, 1.06, 0.94, 0.68])
    # 3A: Inner cohesive diagonal side-swept bang body (clean inner shell, gently sweeping toward brow line!)
    for k in range(22):
        frac = k / 21.0
        t0 = (t_part - 0.08) + frac * 0.44 + rand(-0.003, 0.003)
        e0 = 1.34 + 0.04 * math.sin(math.pi * frac) + rand(-0.008, 0.008)
        t1 = (t_part - 0.06) + frac * 1.26 + rand(-0.004, 0.004)
        forehead_slope = smoothstep_f(-0.38, 0.72, t1)
        temple_drop = smoothstep_f(0.56, 1.04, t1)
        e1 = 0.048 - 0.162 * forehead_slope - 0.36 * temple_drop + rand(-0.004, 0.004)
        n_pts = 10
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.76) + 0.068 * math.sin(math.pi * u)
            eu = e0 + (e1 - e0) * (u ** 1.06)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0012 + 0.0056 * math.sin(math.pi * (u ** 0.78)) + 0.0020 * (u * u)
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0012 if j == 0 else 0.0040)
        emit_core(path, width=rand(0.025, 0.030), col_key="crown", ao_val=0.88, cup=0.05, width_profile=bang_w_prof, v_top=0.985, v_bot=0.015)

    # 3B: Outer silky tapered diagonal side-swept bangs (cleanly 2.4 mm outside 3A, softly skimming near brow arch!)
    for k in range(22):
        frac = k / 21.0
        t0 = (t_part - 0.06) + frac * 0.44 + rand(-0.003, 0.003)
        e0 = 1.37 + 0.04 * math.sin(math.pi * frac) + rand(-0.008, 0.008)
        t1 = (t_part - 0.03) + frac * 1.30 + rand(-0.004, 0.004)
        forehead_slope = smoothstep_f(-0.38, 0.72, t1)
        temple_drop = smoothstep_f(0.56, 1.04, t1)
        e1 = 0.020 - 0.160 * forehead_slope - 0.36 * temple_drop + rand(-0.005, 0.005)
        n_pts = 10
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.74) + 0.078 * math.sin(math.pi * u)
            eu = e0 + (e1 - e0) * (u ** 1.06)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0022 + 0.0084 * math.sin(math.pi * (u ** 0.76)) + 0.0034 * (u * u)
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0022 if j == 0 else 0.0056)
        emit_core(path, width=rand(0.023, 0.028), col_key="temple", ao_val=0.94, cup=0.06, width_profile=bang_w_prof, v_top=0.985, v_bot=0.015)

    # 3C: Continuous Left-of-Part Sweeping Temple Curtain -> Draped Across Left Temple & Tucked Smoothly OVER/BEHIND Left Ear! (26 smooth locks)
    tuck_w_prof = np.interp(np.linspace(0.0, 1.0, 12), [0.0, 0.16, 0.48, 0.82, 1.0], [0.38, 0.86, 1.08, 0.98, 0.84])
    for k in range(26):
        frac = k / 25.0
        # Slight overlap across t_part (+0.02 -> -0.68) closes any V-notch cleanly!
        t0 = (t_part + 0.02) - frac * 0.72 + rand(-0.004, 0.004)
        e0 = 1.35 + 0.04 * (1.0 - frac) + rand(-0.008, 0.008)
        if k < 8:
            # 8 soft diagonal left-brow & temple locks sweeping gracefully downward across left temple toward top-front ear helix!
            f_fr = k / 7.0
            t1 = (t_part - 0.04) - f_fr * 1.04 + rand(-0.004, 0.004)
            e1 = 0.036 - 0.340 * (f_fr ** 1.06) + rand(-0.005, 0.005)
            n_pts = 10
            s = np.linspace(0.0, 1.0, n_pts)
            path = np.empty((n_pts, 3), dtype=np.float64)
            for j, u in enumerate(s):
                tu = t0 + (t1 - t0) * (u ** 0.78) - 0.045 * math.sin(math.pi * u)
                eu = e0 + (e1 - e0) * (u ** 1.04)
                d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
                p_sk, n_sk = rig.ray_cranium(d)
                lift = 0.0018 + 0.0074 * math.sin(math.pi * (u ** 0.78)) + 0.0028 * (u * u)
                path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0018 if j == 0 else 0.0048)
            emit_core(path, width=rand(0.023, 0.029), col_key="crown" if k < 4 else "temple", ao_val=0.92, cup=0.06, width_profile=bang_w_prof, v_top=0.985, v_bot=0.015)
        else:
            f_tk = (k - 8) / 17.0
            n_pts = 12
            s = np.linspace(0.0, 1.0, n_pts)
            d_root = np.array([math.sin(t0) * math.cos(e0), math.cos(t0) * math.cos(e0), math.sin(e0)])
            p_root, n_root = rig.ray_cranium(d_root)
            p_root = p_root + n_root * 0.0014

            # Sweep smoothly diagonally across the mid/upper left temple right down to the anterior-superior ear sulcus!
            t_tp = -0.84 - f_tk * 0.56
            e_tp = 0.02 - f_tk * 0.07
            d_tp = np.array([math.sin(t_tp) * math.cos(e_tp), math.cos(t_tp) * math.cos(e_tp), math.sin(e_tp)])
            p_tp, n_tp = rig.ray_cranium(d_tp)
            c1 = p_tp + n_tp * (0.0068 + 0.0022 * f_tk)
            c1[2] = max(c1[2], rig.ear_top_z - 0.002 + 0.005 * f_tk)

            # Tuck cleanly behind true ear pinna back edge (ear_back_y - 0.016 -> plenty of clearance!)
            t_bh = -2.06 - f_tk * 0.28
            e_bh = -0.06 - f_tk * 0.10
            d_bh = np.array([math.sin(t_bh) * math.cos(e_bh), math.cos(t_bh) * math.cos(e_bh), math.sin(e_bh)])
            p_bh, n_bh = rig.ray_cranium(d_bh)
            c2 = p_bh + n_bh * (0.0072 + 0.0022 * f_tk)
            c2[1] = min(c2[1], rig.ear_back_y - 0.016)

            t_bot = -2.10 - f_tk * 0.28
            rad_bh = math.hypot(c2[0] - origin[0], c2[1] - origin[1])
            h_dir = np.array([math.sin(t_bot), math.cos(t_bot), 0.0])
            z_end = bob_z_at(t_bot) + rand(-0.003, 0.006)
            rad_bot = max(0.052, rad_bh - rand(0.014, 0.020))
            p_bot = np.array([origin[0] + h_dir[0] * rad_bot, origin[1] + h_dir[1] * rad_bot, z_end])

            path = np.empty((n_pts, 3), dtype=np.float64)
            for j, u in enumerate(s):
                om = 1.0 - u
                path[j] = (om ** 3) * p_root + 3.0 * (om ** 2) * u * c1 + 3.0 * om * (u ** 2) * c2 + (u ** 3) * p_bot
            for _ in range(2):
                path[1:-1] = 0.25 * (path[:-2] + 2.0 * path[1:-1] + path[2:])
            for j in range(1, n_pts):
                path[j] = rig.clear_body(enforce_ear_guard(path[j], True), min_clear=0.0044)
            emit_core(path, width=rand(0.026, 0.032), col_key="core", ao_val=0.90, cup=0.08, width_profile=tuck_w_prof, v_top=0.985, v_bot=0.02)

    # POST-CARD VERTEX-LEVEL LEFT-EAR PINNA EXCLUSION GUARD (keeps true ear concha 100% spotless while preserving natural anterior temple hairline!)
    def scrub_left_ear_pinna_verts(verts_list: List[np.ndarray]) -> None:
        z_lo = rig.ear_bot_z - 0.005
        z_hi = rig.ear_top_z + 0.002
        y_back = rig.ear_back_y - 0.004
        y_front = rig.ear_front_y - 0.004  # Strictly stops before anterior temple hairline!
        x_thresh = -(rig.skull_half_x - 0.004)
        for idx_v, v in enumerate(verts_list):
            if v[0] < x_thresh and z_lo < v[2] < z_hi and y_back < v[1] < y_front:
                nv = v.copy()
                if nv[2] > rig.ear_top_z - 0.008 and nv[1] > 0.5 * (y_back + y_front):
                    nv[2] = rig.ear_top_z + 0.004
                else:
                    nv[1] = y_back - 0.002
                verts_list[idx_v] = rig.clear_body(nv, min_clear=0.0036)

    scrub_left_ear_pinna_verts(acc_core.verts)

    # Strictly clamp crown apex to exact TARGET_HEIGHT (1.620 m)!
    core_v = np.array(acc_core.verts, dtype=np.float64)
    peak_z = float(core_v[:, 2].max())
    z_start = rig.eye_z + 0.065
    if peak_z > z_start + 0.01:
        excess = TARGET_HEIGHT - peak_z
        w_h = np.clip((core_v[:, 2] - z_start) / (peak_z - z_start), 0.0, 1.0) ** 1.35
        core_v[:, 2] += excess * w_h
        acc_core.verts = list(core_v)

    core_obj = acc_core.build_object(
        "HairCore", armature,
        _make_gltf_native_hair_material("Mat_HairCore", tex_dir, blended=False, is_scalp=False),
    )

    # ------------------------------------------------------------------
    # 5. HairFringe: Soft Baby-Hair Hairline + Feathered Bang Tips + Ear-Tuck Wisps + Nape Baby Hairs
    # ------------------------------------------------------------------
    acc_fr = _HairCardBuilder()

    # 5A. Forehead & left-temple ultra-soft vellus baby hairs (26 cards including graceful left sideburn taper!)
    for t_ang in np.linspace(-1.24, 0.92, 26):
        tj = t_ang + rand(-0.018, 0.018)
        t1 = tj + (rand(0.10, 0.22) if tj > t_part else -rand(0.10, 0.22))
        n_pts = 5
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = tj + (t1 - tj) * u
            lk = _keiko_hairline_elev(tu)
            # Soft natural hairline descent down the left temple sideburn in front of the ear
            sideburn_drop = 0.14 * smoothstep_f(-0.88, -1.24, tu)
            eu = (lk - sideburn_drop) - 0.020 * (1.0 - u) + 0.20 * u
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            path[j] = p_sk + n_sk * (0.0010 + 0.0026 * u)
        acc_fr.add_card(
            path, origin, width=rand(0.013, 0.018), u_bounds=COL_UV["vellus"],
            silver_vals=np.zeros(n_pts), ao_vals=np.linspace(0.86, 0.98, n_pts),
            warm_vals=np.full(n_pts, 0.48), alpha_vals=np.array([0.0, 0.52, 0.84, 0.68, 0.0]),
            cup_depth=0.05, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    # 5B. Airy Alpha-Blended Feathered Diagonal Side-Swept Bang Tips (28 smooth 8-seg cards, gracefully skimming brow line!)
    for k in range(28):
        frac = k / 27.0
        t0 = (t_part - 0.10) + frac * 0.52 + rand(-0.006, 0.006)
        t1 = (t_part - 0.10) + frac * 1.40 + rand(-0.008, 0.008)
        e0 = rand(0.74, 1.04)
        forehead_slope = smoothstep_f(-0.38, 0.72, t1)
        temple_drop_w = smoothstep_f(0.58, 1.06, abs(t1))
        # Refined salon side-swept fringe: feather tips softly skim just above left brow (-0.008) -> sweep diagonally past right brow (-0.155) -> temple!
        e1 = -0.006 - 0.148 * forehead_slope - 0.32 * temple_drop_w + rand(-0.009, 0.009)
        n_pts = 8
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.74) + 0.072 * math.sin(math.pi * u)
            eu = e0 + (e1 - e0) * (u ** 1.06)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0028 + 0.0102 * math.sin(math.pi * (u ** 0.78)) + 0.0042 * (u * u)
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0028 if j == 0 else 0.0062)
        col_use = "temple" if (k % 3 != 0) else "wispy"
        acc_fr.add_card(
            path, origin, width=rand(0.018, 0.024), u_bounds=COL_UV[col_use],
            silver_vals=np.zeros(n_pts), ao_vals=np.linspace(0.90, 1.0, n_pts),
            warm_vals=np.full(n_pts, 0.48), alpha_vals=np.array([0.0, 0.38, 0.76, 0.90, 0.90, 0.80, 0.56, 0.0]),
            cup_depth=0.06, roll=float(rand(-0.03, 0.03)), flip_u=bool(rng.random() < 0.5),
        )

    # 5B2. Soft feathered left-temple wispy transition draping gracefully across left temple toward top of left ear (14 cards!)
    for k in range(14):
        frac = k / 13.0
        t0 = (t_part - 0.03) - frac * 0.58
        t1 = (t_part - 0.10) - frac * 1.20
        e0 = rand(0.72, 1.02)
        e1 = 0.008 - 0.35 * (frac ** 1.05) + rand(-0.009, 0.009)
        n_pts = 7
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.78) - 0.042 * math.sin(math.pi * u)
            eu = e0 + (e1 - e0) * (u ** 1.04)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            pt = p_sk + n_sk * (0.0024 + 0.0078 * math.sin(math.pi * (u ** 0.78)) + 0.0028 * u)
            path[j] = rig.clear_body(pt, min_clear=0.0050)
        acc_fr.add_card(
            path, origin, width=rand(0.017, 0.023), u_bounds=COL_UV["temple"],
            silver_vals=np.zeros(n_pts), ao_vals=np.linspace(0.90, 1.0, n_pts),
            warm_vals=np.full(n_pts, 0.48), alpha_vals=np.array([0.0, 0.38, 0.78, 0.88, 0.80, 0.56, 0.0]),
            cup_depth=0.05, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    # 5C. Delicate curved left-temple & cheekbone face-framing strands near ear tuck (6 tapered silky strands!)
    #     Softly frames left cheekbone/temple without touching the ear concha -> balanced, effortless Japanese bob!
    for k in range(6):
        f_ch = k / 5.0
        tj = -(0.88 + f_ch * 0.30) + rand(-0.012, 0.012)
        t_end = tj - rand(0.04, 0.12)
        z_drop = rig.ear_bot_z - 0.022 + f_ch * 0.026 + rand(-0.004, 0.005)
        path = make_bob_path(
            tj, t_end, e_start=rand(0.92, 1.24),
            z_end=z_drop,
            crown_loft=rand(0.0045, 0.0068), side_flare=rand(0.0025, 0.0048),
            c_tuck=rand(0.015, 0.021), n_pts=9,
            min_clear=0.0048, ear_tuck_left=False,
        )
        # Keep strictly forward of left ear pinna front edge so strands softly frame temple/cheekbone with ZERO ear clipping!
        for j_p in range(1, len(path)):
            if path[j_p][2] < rig.ear_top_z + 0.004:
                path[j_p][1] = max(path[j_p][1], rig.ear_front_y + 0.004)
                path[j_p] = rig.clear_body(path[j_p], min_clear=0.0048)
        col_ch = "temple" if k < 3 else "wispy"
        acc_fr.add_card(
            path, origin, width=rand(0.011, 0.016), u_bounds=COL_UV[col_ch],
            silver_vals=np.zeros(9), ao_vals=np.linspace(0.88, 0.98, 9),
            warm_vals=np.full(9, 0.48), alpha_vals=np.array([0.0, 0.34, 0.68, 0.84, 0.86, 0.78, 0.60, 0.34, 0.0]),
            cup_depth=0.05, roll=float(rand(-0.025, 0.025)), flip_u=bool(rng.random() < 0.5),
        )

    # 5D. Subtle outer bob silhouette wisps (16 smooth 9-seg cards, tucked cleanly to crown silhouette!)
    for k in range(16):
        side_s = 1.0 if (k % 2 == 0) else -1.0
        t_abs = rand(1.06, math.pi) if side_s > 0 else rand(2.04, math.pi)
        tj = side_s * t_abs
        t_end = side_s * max(1.08, t_abs + rand(-0.02, 0.03))
        path = make_bob_path(
            tj, t_end, e_start=rand(1.26, 1.44),
            z_end=bob_z_at(t_end) + rand(-0.003, 0.010),
            crown_loft=rand(0.0082, 0.0102), side_flare=rand(0.0062, 0.0088),
            c_tuck=rand(0.023, 0.029), n_pts=9,
            min_clear=0.0060, ear_tuck_left=False,
        )
        acc_fr.add_card(
            path, origin, width=rand(0.013, 0.018), u_bounds=COL_UV["wispy"],
            silver_vals=np.zeros(9), ao_vals=np.linspace(0.88, 0.98, 9),
            warm_vals=np.full(9, 0.48), alpha_vals=np.array([0.0, 0.34, 0.70, 0.84, 0.86, 0.82, 0.70, 0.48, 0.0]),
            cup_depth=0.09, roll=float(rand(-0.05, 0.05)), flip_u=bool(rng.random() < 0.5),
        )

    # 5E. Delicate nape baby hairs (12 cards)
    for k in range(12):
        b_a = np.linspace(-1.08, 1.08, 12)[k]
        tj = math.pi + b_a + rand(-0.025, 0.025)
        n_pts = 5
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            eu = -0.38 - 0.34 * u
            d = np.array([math.sin(tj) * math.cos(eu), math.cos(tj) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            path[j] = p_sk + n_sk * (0.0011 + 0.0016 * math.sin(math.pi * u))
        acc_fr.add_card(
            path, origin, width=rand(0.012, 0.016), u_bounds=COL_UV["vellus"],
            silver_vals=np.zeros(n_pts), ao_vals=np.linspace(0.82, 0.94, n_pts),
            warm_vals=np.full(n_pts, 0.48), alpha_vals=np.array([0.0, 0.45, 0.78, 0.52, 0.0]),
            cup_depth=0.05, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    scrub_left_ear_pinna_verts(acc_fr.verts)

    fr_v = np.array(acc_fr.verts, dtype=np.float64)
    if len(fr_v) and fr_v[:, 2].max() > TARGET_HEIGHT:
        pk = float(fr_v[:, 2].max())
        w_h = np.clip((fr_v[:, 2] - z_start) / max(pk - z_start, 0.01), 0.0, 1.0) ** 1.35
        fr_v[:, 2] += (TARGET_HEIGHT - pk) * w_h
        acc_fr.verts = list(fr_v)

    fringe_obj = acc_fr.build_object(
        "HairFringe", armature,
        _make_gltf_native_hair_material("Mat_HairFringe", tex_dir, blended=True, is_scalp=False),
    )

    # ------------------------------------------------------------------
    # 6. Eyebrows: Delicate Anatomically-Tapered Multi-Layer Feathered East-Asian Feminine Brows!
    #    Consistent non-mirrored UV tangent winding + matte Marschner config -> ZERO silvery glare!
    # ------------------------------------------------------------------
    acc_br = _HairCardBuilder()
    u_lo, u_hi = COL_UV["brow"]
    v_med, v_lat = 0.528, 0.972
    n_along, n_cross = 16, 4
    u_a = np.linspace(0.0, 1.0, n_along)
    v_c = np.linspace(-1.0, 1.0, n_cross)

    # Natural feminine Japanese brow placement (soft feathered head, realistic arch body, fine tapered tail!)
    x_in, x_out = 0.0098, 0.0525
    z_base = rig.eye_z + 0.0132
    strata = [
        (0.00065, -0.00012, 0.78, 0.86, 0.00),  # Soft skin-hugging root bed
        (0.00105,  0.00010, 0.90, 0.98, 0.00),  # Main feathered individual-hair arch
        (0.00145,  0.00030, 0.96, 0.78, 0.00),  # Delicate lifted outer feather hairs
    ]

    for sign in (-1.0, 1.0):
        base_pts = np.empty((n_along, n_cross, 3), dtype=np.float64)
        base_nrms = np.empty((n_along, n_cross, 3), dtype=np.float64)
        for ia, ua in enumerate(u_a):
            x_t = sign * (x_in + (x_out - x_in) * ua)
            # Authentic serene East-Asian gentle arch peaking smoothly at ua ~ 0.65
            arch = 0.0025 * math.sin(math.pi * (ua ** 0.82)) - 0.0014 * (ua ** 2.3)
            z_c = z_base + arch
            # Natural softly feathered feminine brow height (5.2 mm half-height tapering cleanly to 2.0 mm tail!)
            head_taper = 0.82 + 0.18 * smoothstep_f(0.0, 0.16, float(ua))
            tail_taper = 1.0 - 0.60 * (ua ** 1.55)
            half_h = 0.0052 * head_taper * tail_taper
            for ic, vc in enumerate(v_c):
                z_q = z_c + vc * half_h
                pivot = np.array([0.0, origin[1] + 0.015, z_q])
                aim = np.array([x_t, rig.forehead_y, z_q])
                out_dir = unit(aim - pivot)
                hit, nrm, _, _ = rig.bvh_full.ray_cast(Vector(pivot + out_dir * 0.22), Vector(-out_dir), 0.22)
                if hit is not None:
                    p_s = np.array(hit, dtype=np.float64)
                    n_s = unit(np.array(nrm, dtype=np.float64))
                    if np.dot(n_s, out_dir) < 0.0:
                        n_s = -n_s
                else:
                    h2, n2, _, _ = rig.bvh_full.find_nearest(Vector(aim))
                    p_s, n_s = np.array(h2, dtype=np.float64), unit(np.array(n2, dtype=np.float64))
                base_pts[ia, ic] = p_s
                base_nrms[ia, ic] = unit(0.65 * n_s + 0.35 * out_dir)

        for _ in range(2):
            base_pts[1:-1] = 0.25 * (base_pts[:-2] + 2.0 * base_pts[1:-1] + base_pts[2:])
            base_nrms[1:-1] = 0.25 * (base_nrms[:-2] + 2.0 * base_nrms[1:-1] + base_nrms[2:])

        for s_idx, (n_off, z_sh, ao_v, al_v, silv_v) in enumerate(strata):
            v_start = len(acc_br.verts)
            for ia, ua in enumerate(u_a):
                # Soft feathered medial fade so brow head melts naturally into skin (zero stamped bar edge!)
                head_a = 0.42 + 0.58 * smoothstep_f(0.0, 0.20, float(ua))
                tail_a = 1.0 - 0.22 * smoothstep_f(0.75, 1.0, float(ua))
                for ic, vc in enumerate(v_c):
                    p_s, n_s = base_pts[ia, ic], unit(base_nrms[ia, ic])
                    pos = p_s + n_s * (n_off + (1.0 - vc * vc) * 0.00028 * (s_idx + 1) * 0.5) + np.array([0.0, 0.0, z_sh])
                    pos = rig.clear_body(pos, min_clear=0.00055 + 0.00032 * s_idx)
                    acc_br.verts.append(pos)
                    # Mirror U across sign so tangent handedness matches outward face winding identically on BOTH brows!
                    u_t = 0.5 * (vc + 1.0) if sign > 0 else 0.5 * (1.0 - vc)
                    acc_br.uvs.append((u_lo + u_t * (u_hi - u_lo), v_med + ua * (v_lat - v_med)))
                    acc_br.colors.append((silv_v, ao_v, 0.44, al_v * head_a * tail_a * (1.0 - 0.26 * vc * vc)))
                    acc_br.blink_deltas.append(rig.sample_morph(pos, rig.blink_deltas, scale=0.22))
                    acc_br.smile_deltas.append(rig.sample_morph(pos, rig.smile_deltas, scale=0.45))
            for ia in range(n_along - 1):
                for ic in range(n_cross - 1):
                    a = v_start + ia * n_cross + ic
                    b, c, d = a + 1, a + n_cross + 1, a + n_cross
                    # Verify outward normal so both brows have identical front-facing orientation!
                    fn = np.cross(acc_br.verts[b] - acc_br.verts[a], acc_br.verts[c] - acc_br.verts[a])
                    if np.dot(fn, base_nrms[ia, ic]) >= 0.0:
                        acc_br.faces.append((a, b, c, d))
                    else:
                        acc_br.faces.append((a, d, c, b))
            acc_br.card_count += 1

    brows_obj = acc_br.build_object(
        "Eyebrows", armature,
        _make_gltf_native_hair_material("Mat_Eyebrows", tex_dir, blended=True, is_scalp=False),
        with_morphs=(rig.blink_deltas is not None),
    )

    # ------------------------------------------------------------------
    # 7. Eyelashes: 2-Layer Curved Feminine Upper + Delicate Lower Lashes (eyes_closed + smile_warm!)
    # ------------------------------------------------------------------
    acc_la = _HairCardBuilder()
    n_u, n_v = 16, 4
    has_blink = rig.blink_deltas is not None
    b_mag = np.linalg.norm(rig.blink_deltas, axis=1) if has_blink else np.zeros(0)
    upper_lid_all = np.flatnonzero((b_mag > 0.0022) & (rig.blink_deltas[:, 2] < -0.0018)) if has_blink else np.array([], dtype=np.int32)

    for sign in (-1.0, 1.0):
        ec = rig.eye_l if sign < 0 else rig.eye_r
        u_vals = np.linspace(0.0, 1.0, n_u)
        side_ids = upper_lid_all[rig.verts[upper_lid_all, 0] * sign > 0.0] if len(upper_lid_all) >= 8 else np.array([], dtype=np.int32)
        if len(side_ids) >= 8:
            s_pts = rig.verts[side_ids]
            x_abs = np.abs(s_pts[:, 0])
            x_lo, x_hi = float(np.percentile(x_abs, 5)), float(np.percentile(x_abs, 96))
            raw_pts = []
            for ua in np.linspace(0.0, 1.0, 11):
                xq = x_lo + (x_hi - x_lo) * ua
                band = s_pts[np.abs(x_abs - xq) < 0.0042]
                if len(band):
                    raw_pts.append(band[int(np.argmax(band[:, 1] - 0.62 * band[:, 2]))])
            raw_pts = np.array(raw_pts, dtype=np.float64)
            u_raw = (np.abs(raw_pts[:, 0]) - x_lo) / max(x_hi - x_lo, 1e-5)
            py_c = np.polyfit(u_raw, raw_pts[:, 1], 2)
            pz_c = np.polyfit(u_raw, raw_pts[:, 2], 2)
            upper_margin = np.column_stack([
                sign * (x_lo + (x_hi - x_lo) * u_vals),
                np.polyval(py_c, u_vals) + 0.00045,
                np.polyval(pz_c, u_vals) - 0.00018,
            ])
            for k in range(n_u):
                rel = upper_margin[k] - ec
                if np.linalg.norm(rel) < eye_r + 0.0007:
                    upper_margin[k] = ec + unit(rel) * (eye_r + 0.0008)
        else:
            upper_margin = np.array([
                ec + np.array([
                    eye_r * math.cos(0.14 + 0.20 * math.sin(math.pi * ua)) * math.sin(sign * (-0.40 + 0.86 * ua)),
                    eye_r * math.cos(0.14 + 0.20 * math.sin(math.pi * ua)) * math.cos(sign * (-0.40 + 0.86 * ua)),
                    eye_r * math.sin(0.14 + 0.20 * math.sin(math.pi * ua)),
                ]) for ua in u_vals
            ])

        lower_margin = []
        for ua in u_vals:
            az = sign * (-0.34 + 0.76 * ua)
            el = -0.25 - 0.08 * math.sin(math.pi * ua)
            pt = ec + np.array([
                (eye_r + 0.0007) * math.cos(el) * math.sin(az),
                (eye_r + 0.0007) * math.cos(el) * math.cos(az),
                (eye_r + 0.0007) * math.sin(el),
            ])
            h2, n2, _, _ = rig.bvh_full.find_nearest(Vector(pt))
            lower_margin.append(np.array(h2) + unit(np.array(n2)) * 0.00035)
        lower_margin = np.array(lower_margin, dtype=np.float64)
        for _ in range(3):
            lower_margin[1:-1] = 0.25 * (lower_margin[:-2] + 2.0 * lower_margin[1:-1] + lower_margin[2:])

        # 2-Layer Curved Upper Eyelashes (tight-line dense base + gracefully curled outer sweep!)
        u_lo_l, u_hi_l = COL_UV["lash_u"]
        v_lo_l, v_hi_l = 0.025, 0.478
        for layer_idx, (len_scale, curl_z, z_off, alpha_l) in enumerate((
            (0.92, 0.36, -0.00010, 0.98),
            (1.24, 0.58,  0.00018, 0.92),
        )):
            v_start = len(acc_la.verts)
            for iu, ua in enumerate(u_vals):
                root = upper_margin[iu] + np.array([0.0, 0.0, z_off])
                llen = (0.0046 + 0.0022 * math.sin(math.pi * (ua ** 0.74)) + 0.0006 * smoothstep_f(0.55, 0.88, float(ua))) * len_scale
                out_dir = unit(np.array([sign * (0.18 * (ua - 0.30)), 0.94, -0.02 + 0.06 * layer_idx]))
                base_bd = rig.sample_morph(root, rig.blink_deltas, scale=1.0)
                base_sd = rig.sample_morph(root, rig.smile_deltas, scale=0.85)
                for iv in range(n_v):
                    tv = iv / float(n_v - 1)
                    pos = root + out_dir * (llen * tv) + np.array([0.0, 0.0, llen * curl_z * (tv ** 1.62)])
                    acc_la.verts.append(pos)
                    acc_la.uvs.append((u_lo_l + tv * (u_hi_l - u_lo_l), v_lo_l + ua * (v_hi_l - v_lo_l)))
                    acc_la.colors.append((0.0, 0.70 + 0.28 * tv, 0.35, alpha_l * (1.0 - 0.06 * tv)))
                    acc_la.blink_deltas.append(base_bd + np.array([0.0, -0.0004 * tv, -0.0019 * tv]))
                    acc_la.smile_deltas.append(base_sd)
            for iu in range(n_u - 1):
                for iv in range(n_v - 1):
                    a = v_start + iu * n_v + iv
                    b, c, d = a + 1, a + n_v + 1, a + n_v
                    acc_la.faces.append((a, b, c, d) if sign > 0 else (a, d, c, b))
            acc_la.card_count += 1

        # Subtle Delicate Lower Eyelashes
        u_lo_ll, u_hi_ll = COL_UV["lash_l"]
        v_lo_ll, v_hi_ll = 0.030, 0.470
        v_start = len(acc_la.verts)
        for iu, ua in enumerate(u_vals):
            root = lower_margin[iu]
            llen = 0.0020 + 0.0007 * math.sin(math.pi * (ua ** 0.78))
            out_dir = unit(np.array([sign * (0.12 * (ua - 0.38)), 0.90, -0.38]))
            base_bd = rig.sample_morph(root, rig.blink_deltas, scale=0.38)
            base_sd = rig.sample_morph(root, rig.smile_deltas, scale=0.75)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + np.array([0.0, 0.0, -llen * 0.16 * (tv ** 1.6)])
                acc_la.verts.append(pos)
                acc_la.uvs.append((u_lo_ll + tv * (u_hi_ll - u_lo_ll), v_lo_ll + ua * (v_hi_ll - v_lo_ll)))
                acc_la.colors.append((0.0, 0.74 + 0.22 * tv, 0.35, 0.64 * (1.0 - 0.20 * tv)))
                acc_la.blink_deltas.append(base_bd)
                acc_la.smile_deltas.append(base_sd)
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b, c, d = a + 1, a + n_v + 1, a + n_v
                acc_la.faces.append((a, d, c, b) if sign > 0 else (a, b, c, d))
        acc_la.card_count += 1

    lashes_obj = acc_la.build_object(
        "Eyelashes", armature,
        _make_gltf_native_hair_material("Mat_Eyelashes", tex_dir, blended=True, is_scalp=False),
        with_morphs=has_blink,
    )

    hair_objs = {
        "ScalpUnderCap": scalp_obj,
        "HairCore": core_obj,
        "HairFringe": fringe_obj,
        "Eyebrows": brows_obj,
        "Eyelashes": lashes_obj,
    }
    head_objs = [eyes_obj, wetness_obj, scalp_obj, core_obj, fringe_obj, brows_obj, lashes_obj]
    head_info["eyes_obj"] = eyes_obj
    head_info["eye_wetness_obj"] = wetness_obj
    head_info["hair_objs"] = hair_objs
    head_info["head_objs"] = head_objs

    total_head_tris = sum(len(o.data.loop_triangles) for o in head_objs)
    print(f"[KeikoHead] Bundle total: {total_head_tris:,} tris across {len(head_objs)} meshes (budget <= 22,000)")
    assert total_head_tris <= 22000, f"Head/hair/eyes bundle exceeded 22,000 tris: {total_head_tris}"
    return head_objs


# ---------------------------------------------------------------------------
# 4K Facial Skin Meso-Sculpt, Biological Micro-Pores, 2K Eyes & ultra_config.json
# ---------------------------------------------------------------------------
def _keiko_hires_face_relief(x: np.ndarray, h: np.ndarray, front: np.ndarray, tip_h: float, lip_h: float) -> np.ndarray:
    """
    Subtle, lifelike 41yo Japanese female meso-sculpt relief (metres) baked onto 4K tangent normal:
      - Crisp natural East-Asian tapered upper eyelid crease
      - Subtle alar-facial groove & nostril rim bevel
      - Delicate warm laugh-line corner crinkles & soft nasolabial contour (intelligent 41yo warmth!)
      - Crisp subtle vermilion border ('white roll'), philtrum & labiomental crease
    """
    ax = np.abs(x)
    d = np.zeros_like(x, dtype=np.float32)

    def soft_crease(dist, width, depth, env):
        q = dist / width
        d[:] += depth * env * (0.16 * np.exp(-(((q - 1.60) / 1.45) ** 2)) - np.exp(-(q * q)))

    # 1. Delicate tapered East-Asian double-eyelid crease (subtle medial taper -> graceful outer arc)
    lid_env = np.exp(-(((ax - 0.0275) / 0.0135) ** 4))
    lid_arc = 0.0066 + 0.0014 * np.sin(np.clip((ax - 0.015) / 0.024, 0.0, 1.0) * math.pi)
    soft_crease(h - lid_arc, 0.0014, 0.00034, lid_env)

    # 2. Refined alar-facial groove separating soft nasal alae from cheek/upper lip
    u_ala = np.clip((tip_h + 0.005 - h) / 0.013, 0.0, 1.0)
    ala_arc = 0.0135 + 0.0036 * np.sin(math.pi * u_ala)
    ala_env = np.maximum(0.0, np.sin(math.pi * u_ala)) ** 0.72
    soft_crease(ax - ala_arc, 0.0013, 0.00054, ala_env)

    # 3. Delicate warm 41yo eye-corner smile warmth (very fine, never deep harsh lines!)
    dx = ax - 0.0415
    fan = np.clip(dx / 0.0045, 0.0, 1.0) * np.exp(-((dx / 0.0125) ** 2))
    for slope, wt in ((-0.26, 0.85), (0.14, 0.75)):
        soft_crease(h + 0.0008 - slope * dx, 0.0011, 0.00017 * wt, fan)

    # 4. Gentle natural nasolabial contour
    u_nl = np.clip((tip_h - 0.001 - h) / 0.044, 0.0, 1.0)
    arc_nl = 0.0142 + 0.0205 * u_nl - 0.0062 * u_nl * u_nl
    nl_env = np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.85
    q_nl = (ax - arc_nl) / 0.0030
    d += nl_env * (0.00030 * np.exp(-(((q_nl - 1.30) / 1.35) ** 2)) - 0.00036 * np.exp(-(q_nl * q_nl)))

    # 5. Subtle vermilion border white-roll & Cupid's bow + labiomental contour
    lip_env = np.exp(-((ax / 0.022) ** 3.0))
    cupid = 0.0011 * np.exp(-(((ax - 0.0052) / 0.0038) ** 2)) - 0.0007 * np.exp(-((ax / 0.0032) ** 2))
    d += 0.00022 * lip_env * np.exp(-(((h - (lip_h + 0.0058 + cupid)) / 0.0013) ** 2))
    soft_crease(h - (lip_h - 0.0175), 0.0024, 0.00028, np.exp(-((ax / 0.016) ** 2)))

    return d * front


def _build_keiko_2k_micro_pore_normal(size: int = 2048, seed: int = 43901) -> np.ndarray:
    """
    2048x2048 seamless biological feminine dermal micro-relief tile (ZERO white noise!):
      - Fine periodic Worley/Voronoi epidermal micro-folds (34x30 & 68x62)
      - Delicate jittered-lattice sebaceous pores (58x58 & 112x112) calibrated for 41yo East-Asian skin!
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((size, size), dtype=np.float32)
    u = xx / float(size)
    v = yy / float(size)

    def voronoi_creases(gx: int, gy: int, jitter: float = 0.84, crease_w: float = 0.14):
        pts_x = (np.arange(gx)[None, :] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        pts_y = (np.arange(gy)[:, None] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        px, py = u * gx, v * gy
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        f1 = np.full((size, size), 1e6, dtype=np.float32)
        f2 = np.full((size, size), 1e6, dtype=np.float32)
        for dy in (-1, 0, 1):
            ny = (iy + dy) % gy
            for dx in (-1, 0, 1):
                nx = (ix + dx) % gx
                cx = pts_x[ny, nx] + (ix + dx - nx)
                cy = pts_y[ny, nx] + (iy + dy - ny)
                d = np.hypot((px - cx) * 0.92, (py - cy) * 1.08)
                sm = d < f1
                f2 = np.where(sm, f1, np.minimum(f2, d))
                f1 = np.where(sm, d, f1)
        edge = np.maximum(0.0, f2 - f1)
        return (1.0 - np.exp(-((edge / crease_w) ** 1.8))).astype(np.float32)

    def pore_layer(g: int, density: float, r_min: float, r_max: float, depth: float):
        pts_x = (np.arange(g)[None, :] + 0.5 + rng.uniform(-0.38, 0.38, (g, g))).astype(np.float32)
        pts_y = (np.arange(g)[:, None] + 0.5 + rng.uniform(-0.38, 0.38, (g, g))).astype(np.float32)
        active = (rng.random((g, g)) < density).astype(np.float32)
        rad = rng.uniform(r_min, r_max, (g, g)).astype(np.float32)
        amp = rng.uniform(0.65, 1.15, (g, g)).astype(np.float32) * active
        px, py = u * g, v * g
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        pits = np.zeros((size, size), dtype=np.float32)
        for dy in (-1, 0, 1):
            ny = (iy + dy) % g
            for dx in (-1, 0, 1):
                nx = (ix + dx) % g
                cx = pts_x[ny, nx] + (ix + dx - nx)
                cy = pts_y[ny, nx] + (iy + dy - ny)
                d2 = ((px - cx) * 0.94) ** 2 + ((py - cy) * 1.06) ** 2
                r = rad[ny, nx]
                pit = np.exp(-d2 / (r * r)) - 0.14 * np.exp(-d2 / (2.4 * r * r))
                pits -= depth * amp[ny, nx] * pit
        return pits

    c1 = voronoi_creases(34, 30, jitter=0.84, crease_w=0.135)
    c2 = voronoi_creases(68, 62, jitter=0.88, crease_w=0.150)
    p1 = pore_layer(58, density=0.52, r_min=0.064, r_max=0.118, depth=0.52)
    p2 = pore_layer(112, density=0.40, r_min=0.072, r_max=0.130, depth=0.28)
    hmap = P.box_blur_2d(0.42 * c1 + 0.24 * c2 + p1 + p2, radius=2, passes=1)
    return P.height_to_normal_01(hmap, strength=2.6)


def _build_keiko_2k_eyes_textures(tex_dir: Path, eyes_obj, iris_a: Tuple[float, float], iris_b: Tuple[float, float], iris_r_uv: float) -> None:
    """
    2048x2048 crisp photorealistic East-Asian Eyes Albedo + 1024x1024 sclera_normal.png:
      - Clean luminous warm-ivory sclera WITHOUT dark-gray baked orbital AO vignettes!
      - Deep rich dark-espresso Japanese iris with delicate radial crypts, warm chestnut-amber
        collarette, crisp dark limbal ring, & jet-black pupil!
    """
    sz = 2048
    rng = np.random.default_rng(43091)
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    centers = ((iris_a[0] * sz, iris_a[1] * sz), (iris_b[0] * sz, iris_b[1] * sz))
    iris_r = iris_r_uv * sz

    sclera_noise = fbm_2d(rng, sz, octaves=(18, 48, 112), weights=(0.5, 0.3, 0.2))
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    # Natural hydrated warm parchment-ivory sclera (maps to soft balanced ~0.64 linear in eye_realistic.gdshader -> lifelike, never glaring white stickers!)
    alb[:] = rgb("9A928B") * (0.985 + 0.020 * sclera_noise)[:, :, None]
    sclera_h = 0.18 * sclera_noise
    eye_rough = np.full((sz, sz), 0.14, dtype=np.float32)

    for idx_e, (cx, cy) in enumerate(centers):
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)

        # Delicate living conjunctival micro-capillaries strictly in outer sclera corners
        outer_s = smoothstep(iris_r * 1.18, iris_r * 2.30, r) * (1.0 - smoothstep(iris_r * 2.6, iris_r * 3.5, r))
        v1 = np.abs(np.sin(13.0 * th + 2.2 * np.sin(0.013 * r + idx_e * 1.6) + 3.8 * sclera_noise))
        v2 = np.abs(np.sin(23.0 * th - 1.7 * np.cos(0.019 * r - idx_e * 2.1) + 4.1 * sclera_noise))
        veins = (np.clip((0.062 - v1) / 0.062, 0.0, 1.0) ** 2 + 0.55 * np.clip((0.052 - v2) / 0.052, 0.0, 1.0) ** 2)
        veins *= outer_s * (0.48 + 0.36 * np.abs(np.cos(th)))
        pink = outer_s * (0.085 + 0.105 * np.abs(np.cos(th)))
        alb += pink[:, :, None] * (rgb("DFB6AE") - alb)
        alb += np.clip(veins * 0.22, 0.0, 0.30)[:, :, None] * (rgb("BD625C") - alb)
        sclera_h += veins * 0.18

        # Authentic deep soulful dark-espresso Japanese iris (calibrated for eye_realistic.gdshader pow(0.56) lift -> rich dark-brown, NOT orange-amber!)
        rn = r / max(iris_r, 1.0)
        ang_w = th + 0.055 * np.sin(7.0 * th + 0.015 * r) + 0.11 * sclera_noise
        fib_c = 0.5 + 0.5 * np.sin(58.0 * ang_w + 0.011 * r + idx_e)
        fib_m = 0.5 + 0.5 * np.cos(128.0 * ang_w - 0.018 * r + 0.7 * np.sin(19.0 * th))
        fib_f = 0.5 + 0.5 * np.sin(240.0 * ang_w + 0.028 * r)
        stroma = 0.46 * fib_c + 0.34 * fib_m + 0.20 * fib_f

        outer_col = rgb("0B0603") * (0.80 + 0.38 * stroma)[:, :, None]
        mid_col = rgb("1E0F08") * (0.82 + 0.40 * stroma)[:, :, None]
        warm_inner = rgb("361B0E") * (0.84 + 0.34 * fib_m)[:, :, None]

        col_r = 0.45 + 0.038 * np.sin(9.0 * th + idx_e) + 0.022 * np.cos(17.0 * th)
        collarette = np.exp(-(((rn - col_r) / 0.145) ** 2))
        iris_col = outer_col + (mid_col - outer_col) * smoothstep(0.90, 0.36, rn)[:, :, None]
        iris_col += (warm_inner - iris_col) * np.clip(collarette * 0.58 + smoothstep(0.58, 0.28, rn) * 0.24, 0.0, 0.72)[:, :, None]

        # Delicate dark radial crypts adding real 3D optical depth inside the espresso stroma
        crypts = smoothstep(0.62, 0.88, 1.0 - fib_c) * smoothstep(0.36, 0.56, rn) * smoothstep(0.90, 0.68, rn)
        iris_col *= (1.0 - 0.36 * crypts)[:, :, None]

        # Crisp dark limbal ring framing the iris cleanly against warm-ivory sclera
        limbus = np.exp(-(((rn - 0.945) / 0.078) ** 2))
        iris_col += (limbus * 0.94)[:, :, None] * (rgb("050302") - iris_col)

        # Jet-black slightly organic pupil
        pupil_r = 0.295 + 0.007 * np.sin(11.0 * th)
        pupil_mask = 1.0 - smoothstep(pupil_r - 0.030, pupil_r + 0.016, rn)
        iris_col += pupil_mask[:, :, None] * (rgb("010101") - iris_col)

        iris_blend = 1.0 - smoothstep(0.96, 1.035, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]
        # Soft organic upper-eyelid lash contact shadow on top rim of sclera (32% soft natural gradient, ZERO dark gray vignettes!)
        lid_soft = np.clip((-dy - 110.0 + 0.00022 * dx * dx) / 150.0, 0.0, 1.0) * np.clip((520.0 - r) / 100.0, 0.0, 1.0)
        alb *= (1.0 - 0.32 * lid_soft)[:, :, None]
        cornea_m = 1.0 - smoothstep(0.98, 1.08, rn)
        eye_rough = np.minimum(eye_rough, 0.14 * (1.0 - cornea_m) + 0.018 * cornea_m)

    eye_orm = np.stack([
        np.ones((512, 512), dtype=np.float32),
        P.resize_bilinear(eye_rough, 512, 512),
        np.zeros((512, 512), dtype=np.float32),
    ], axis=-1)
    bsdf = _apply_pbr_maps(eyes_obj, np.clip(alb, 0.0, 1.0), orm=eye_orm, rough=0.10, double_sided=True, jpeg_quality=94)
    bsdf.inputs["Coat Weight"].default_value = 0.95
    bsdf.inputs["Coat Roughness"].default_value = 0.015
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50

    save_png_td(
        tex_dir / "sclera_normal.png",
        P.height_to_normal_01(P.resize_bilinear(sclera_h, 1024, 1024), strength=1.5),
        is_data=True,
    )
    print(f"[KeikoEyes] Baked 2K (2048x2048) Eyes albedo + 1K sclera_normal.png -> {tex_dir / 'sclera_normal.png'}")


def _write_keiko_ultra_config(tex_dir: Path, head_info: dict) -> dict:
    """
    Write calibrated game/assets/npc/textures/keiko/ultra_config.json.
    Preserves existing `outfits`, `garment_pant_tint`, and `default_outfit` keys so Wave 2 never loses them!
    """
    cfg_path = tex_dir / "ultra_config.json"
    existing = {}
    if cfg_path.exists():
        try:
            existing = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    iris_a = head_info.get("iris_center_a", [0.7063, 0.2957])
    iris_b = head_info.get("iris_center_b", [0.2933, 0.7015])
    iris_r = float(head_info.get("iris_radius_uv", 0.121))

    default_outfits = {
        "work":   {"top": "Outfit_Work_Top",   "bottom": "Outfit_Work_Bottom",   "shoes": "Outfit_Shoes_Work"},
        "casual": {"top": "Outfit_Casual_Top", "bottom": "Outfit_Casual_Bottom", "shoes": "Outfit_Shoes_Casual"},
        "gym":    {"top": "Outfit_Gym_Top",    "bottom": "Outfit_Gym_Bottom",    "shoes": "Outfit_Shoes_Gym"},
        "sleep":  {"top": "Outfit_Sleep_Top",  "bottom": "Outfit_Sleep_Bottom",  "shoes": "Outfit_Shoes_Sleep"},
        "shower": {"shower": "Outfit_Shower"},
        "underwear": "Outfit_Underwear",
        "toilet_pants_down": "Outfit_Toilet_PantsDown",
    }
    default_tints = {
        "work":   [0.24, 0.26, 0.29],
        "casual": [0.21, 0.26, 0.34],
        "gym":    [0.16, 0.18, 0.20],
        "sleep":  [0.20, 0.29, 0.42],
    }

    cfg = {
        "schema_version": 3,
        "character_id": "keiko_takahashi",
        "display_name": "Dr. Keiko Takahashi",
        "height_m": TARGET_HEIGHT,
        "texture_dir": "res://assets/npc/textures/keiko",
        "hair_atlas_dir": "res://assets/npc/textures/keiko",
        "shared_hair_atlas_dir": "res://assets/npc/textures/keiko",
        "shared_micro_normal": "res://assets/npc/textures/keiko/skin_micro_normal.png",
        "skin_mask": "res://assets/npc/textures/keiko/skin_mask.png",
        "sclera_normal": "res://assets/npc/textures/keiko/sclera_normal.png",
        "skin": {
            "normal_strength": 0.92,
            "micro_tile": 24.0,
            "micro_strength": 0.40,
            "sss_scale": 0.58,
            "sss_screen_strength": 0.0,
            "dual_spec_scale": 0.44,
            "peach_fuzz_strength": 0.034,
            "sss_scatter_tint": [0.92, 0.32, 0.16],
            "ao_strength": 0.40,
        },
        "eyes": {
            "iris_center_a": [round(float(iris_a[0]), 4), round(float(iris_a[1]), 4)],
            "iris_center_b": [round(float(iris_b[0]), 4), round(float(iris_b[1]), 4)],
            "iris_radius_uv": round(iris_r, 4),
            "parallax_depth": 0.024,
            "caustic_strength": 0.42,
            "cornea_roughness": 0.018,
            "sclera_roughness": 0.095,
            "iris_brightness": 0.90,
        },
        "eye_wetness": {
            "caruncle_color": [0.44, 0.27, 0.26],
            "meniscus_alpha": 0.12,
        },
        "scalp_cap": {
            "scalp_dark_color": [0.028, 0.022, 0.019],
            "scalp_silver_tint": [0.045, 0.036, 0.030],
            "max_opacity": 0.96,
            "micro_grain_strength": 0.09,
        },
        # Calibrated glossy jet-espresso Japanese silk Marschner parameters:
        # Rich deep espresso strand readability + soft silk sheen in real Hab 2 5500K light, ZERO Mars sun bleed (shadow_transmission=0.0)!
        "hair_core": {
            "color_dark": [0.044, 0.034, 0.029],
            "color_mid": [0.105, 0.079, 0.064],
            "color_pewter": [0.118, 0.100, 0.090],
            "color_silver": [0.200, 0.188, 0.178],
            "silver_scale": 0.0,
            "alpha_scissor": 0.24,
            "alpha_aa_edge": 0.24,
            "normal_strength": 0.68,
            "root_occlusion": 0.76,
            "ao_strength": 0.44,
            "shift_primary": -0.08,
            "shift_secondary": 0.14,
            "spec_power_primary": 76.0,
            "spec_power_secondary": 26.0,
            "spec_intensity_primary": 0.085,
            "spec_intensity_secondary": 0.155,
            "rim_scatter": 0.034,
            "max_spec_clamp": 0.165,
            "shadow_transmission": 0.0,
        },
        "hair_fringe": {
            "color_dark": [0.044, 0.034, 0.029],
            "color_mid": [0.105, 0.079, 0.064],
            "color_pewter": [0.118, 0.100, 0.090],
            "color_silver": [0.200, 0.188, 0.178],
            "silver_scale": 0.0,
            "opacity_scale": 1.02,
            "alpha_gamma": 0.85,
            "normal_strength": 0.62,
            "root_occlusion": 0.76,
            "ao_strength": 0.42,
            "shift_primary": -0.08,
            "shift_secondary": 0.14,
            "spec_power_primary": 74.0,
            "spec_power_secondary": 26.0,
            "spec_intensity_primary": 0.072,
            "spec_intensity_secondary": 0.132,
            "rim_scatter": 0.028,
            "max_spec_clamp": 0.145,
            "shadow_transmission": 0.0,
        },
        # Matte-feathered delicate dark-brown East-Asian eyebrows -> ZERO silvery glare & ZERO sun bleed!
        "eyebrows": {
            "color_dark": [0.024, 0.018, 0.015],
            "color_mid": [0.054, 0.041, 0.033],
            "color_pewter": [0.085, 0.074, 0.066],
            "color_silver": [0.150, 0.138, 0.128],
            "silver_scale": 0.0,
            "opacity_scale": 0.98,
            "alpha_gamma": 0.88,
            "normal_strength": 0.40,
            "root_occlusion": 0.82,
            "ao_strength": 0.36,
            "spec_power_primary": 52.0,
            "spec_power_secondary": 22.0,
            "spec_intensity_primary": 0.010,
            "spec_intensity_secondary": 0.018,
            "rim_scatter": 0.006,
            "max_spec_clamp": 0.026,
            "shadow_transmission": 0.0,
        },
        "eyelashes": {
            "color_dark": [0.014, 0.011, 0.010],
            "color_mid": [0.028, 0.022, 0.019],
            "silver_scale": 0.0,
            "opacity_scale": 1.36,
            "alpha_gamma": 0.72,
            "normal_strength": 0.38,
            "spec_power_primary": 56.0,
            "spec_power_secondary": 22.0,
            "spec_intensity_primary": 0.012,
            "spec_intensity_secondary": 0.018,
            "rim_scatter": 0.006,
            "max_spec_clamp": 0.028,
            "shadow_transmission": 0.0,
        },
        "outfits": existing.get("outfits", default_outfits),
        "garment_pant_tint": existing.get("garment_pant_tint", default_tints),
        "default_outfit": existing.get("default_outfit", "work"),
    }
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"[Config] Wrote calibrated {cfg_path}")
    return cfg


# ---------------------------------------------------------------------------
# Exported API #4: build_face_textures_and_config(tex_dir, body_obj, eyes_obj, head_info) -> dict
# ---------------------------------------------------------------------------
def build_face_textures_and_config(tex_dir: Path, body_obj, eyes_obj, head_info: dict) -> dict:
    """
    Generate & apply:
      - 4096x4096 luminous warm olive-ivory Japanese skin albedo (100% seamless neck-to-body!)
      - 4096x4096 Cycles High-to-Low sculpted facial normal + delicate lip/lid meso-detail
      - 2048x2048 ORM + 2048x2048 `skin_mask.png` + 2048x2048 `skin_micro_normal.png`
      - 2048x2048 clean `Eyes` albedo + 1024x1024 `sclera_normal.png`
      - Calibrated `ultra_config.json` in `tex_dir`
    """
    if head_info is None:
        head_info = {}
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)

    lm = _extract_body_landmarks(body_obj, head_info)
    eye_z = lm["eye_z"]
    front_y = lm["front_y"]
    tip_h = float(lm["nose_tip"][2] - eye_z)
    lip_h = float(lm["lip_z"] - eye_z)
    neck_seam_z = lm["neck_seam_z"]

    # 1. Bake Cycles AO + 4K High-to-Low Sculpted Facial Normal (unless caller already supplied them!)
    occluders = head_info.get("body_occluders")
    if occluders is None:
        occluders = [body_obj]
        if eyes_obj is not None:
            occluders.append(eyes_obj)
        hc = bpy.data.objects.get("HairCore")
        if hc is not None:
            occluders.append(hc)

    size = 4096
    ao_4k = head_info.get("ao_map")
    if ao_4k is None:
        ao_1k = P.bake_cycles_ao(body_obj, occluders, size=1024, samples=36, fixed_samples=True)
        ao_4k = P.resize_bilinear(ao_1k, size, size)
    elif ao_4k.shape[:2] != (size, size):
        ao_4k = P.resize_bilinear(ao_4k, size, size)

    nrm_4k = head_info.get("normal_map")
    if nrm_4k is None:
        def sculpt_cb(hires_mesh):
            nv = len(hires_mesh.vertices)
            co = np.empty((nv, 3), dtype=np.float32)
            nrm = np.empty((nv, 3), dtype=np.float32)
            hires_mesh.vertices.foreach_get("co", co.ravel())
            hires_mesh.vertices.foreach_get("normal", nrm.ravel())
            x_h, y_h, z_h = co.T
            z_g = np.clip((z_h - neck_seam_z) / 0.020, 0.0, 1.0)
            front_h = np.clip((y_h - (front_y - 0.042)) / 0.030, 0.0, 1.0) * z_g
            delta = _keiko_hires_face_relief(x_h, z_h - eye_z, front_h, tip_h, lip_h)
            co += nrm * delta[:, None]
            hires_mesh.vertices.foreach_set("co", co.ravel())

        nrm_4k = P.bake_cycles_high_to_low_normal(
            body_obj, sculpt_cb, size=size, subsurf_levels=2, cage_extrusion=0.004
        )
    elif nrm_4k.shape[:2] != (size, size):
        nrm_4k = P.resize_bilinear(nrm_4k, size, size)

    # 2. Bake UV-space 3D World Position (2K -> smooth 4K upsample, saves 4x Cycles bake time!)
    pos_2k = S3.positions(body_obj, 2048)
    pos_4k = P.resize_bilinear(pos_2k, size, size)
    x, y_fwd, z_up = np.moveaxis(pos_4k, 2, 0)

    # 3. Load & blend CC0 East-Asian Female Skin Source at 4K (62% young + 38% middleage)
    fit = head_info.get("fit")
    if fit is not None and hasattr(fit, "assets"):
        z_assets = fit.assets
        close_zip = False
    else:
        z_assets = zipfile.ZipFile(P.ASSETS_ZIP)
        close_zip = True
    try:
        s_young = P.load_zip_image_rgba(
            z_assets, "skins/young_asian_female/young_lightskinned_female_diffuse3.png", (2048, 2048)
        )[:, :, :3]
        s_mid = P.load_zip_image_rgba(
            z_assets, "skins/middleage_asian_female/middleage_lightskinned_female_diffuse2.png", (2048, 2048)
        )[:, :, :3]
    finally:
        if close_zip:
            z_assets.close()

    src_2k = 0.62 * s_young + 0.38 * s_mid
    src = P.resize_bilinear(src_2k, size, size)

    # Calibrate unified luminous warm olive-ivory Japanese complexion across ENTIRE body UV -> ZERO neck seam!
    fh_mask = (np.abs(x) < 0.028) & (np.abs(z_up - eye_z - 0.032) < 0.013) & (y_fwd > front_y - 0.012)
    mid_src = np.maximum(0.05, np.median(src[fh_mask], axis=0)) if np.any(fh_mask) else np.array([0.74, 0.58, 0.48], dtype=np.float32)
    base_tone = rgb("CBA182")  # Rich warm olive-ivory Japanese complexion with strong sculptural contrast in Cycles & Hab 2!
    alb = base_tone * (1.0 + (np.clip(src / mid_src, 0.74, 1.22) - 1.0) * 0.50)

    # Subtle multi-scale biological dermal chromophore variation across entire skin (natural living tone!)
    rng = np.random.default_rng(43219)
    mottle_1k = fbm_2d(rng, 1024, octaves=(24, 64, 160), weights=(0.45, 0.35, 0.20)) - 0.5
    mottle_4k = P.resize_bilinear(mottle_1k, size, size)
    alb[:, :, 0] *= (1.0 + 0.026 * mottle_4k)
    alb[:, :, 1] *= (1.0 + 0.019 * mottle_4k)
    alb[:, :, 2] *= (1.0 + 0.012 * mottle_4k)

    # Face-only anatomical pigmentation & vascularity (fades strictly to 0 above neck_seam_z -> ZERO neck seam!)
    face = (z_up > neck_seam_z - 0.005) & (np.abs(x) < 0.102) & (y_fwd > -0.030)
    sx = x[face]
    ax = np.abs(sx)
    h = z_up[face] - eye_z
    f = y_fwd[face] - front_y
    z_face_fade = smoothstep(neck_seam_z - 0.004, neck_seam_z + 0.022, z_up[face])
    front = np.clip((f + 0.044) / 0.032, 0.0, 1.0) * z_face_fade

    def zone(cx, cy, wx, wy):
        return np.exp(-(((ax - cx) / wx) ** 2) - (((h - cy) / wy) ** 2))

    col = alb[face].copy()

    # A. Cleanly scrub dark baked MakeHuman eyebrows so our 3D feathered brows sit on pure living skin!
    brow_clean = zone(0.028, 0.0145, 0.023, 0.0068) * front
    fh_ref = base_tone * np.array([1.01, 1.00, 0.985], dtype=np.float32)
    col = col * (1.0 - 0.90 * brow_clean[:, None]) + fh_ref[None, :] * (0.90 * brow_clean[:, None])

    # B. Refined 3-Zone Facial Chromophore Theory (Subtle, Photographic, Dimensional!)
    nose_z = zone(0.0, tip_h + 0.004, 0.013, 0.022) * front
    nose_tip_z = zone(0.0, tip_h, 0.011, 0.010) * front
    nose_ala_z = zone(0.013, tip_h - 0.001, 0.007, 0.008) * front
    cheek_z = zone(0.038, -0.022, 0.023, 0.019) * front
    ear_z = zone(0.072, -0.012, 0.016, 0.028) * np.exp(-(((f + 0.074) / 0.028) ** 2)) * z_face_fade
    fh_z = zone(0.0, 0.038, 0.050, 0.022) * front
    chin_z = zone(0.0, lip_h - 0.032, 0.020, 0.015) * front
    orbit_z = zone(0.028, 0.000, 0.015, 0.010) * front
    lid_z = zone(0.028, 0.0065, 0.014, 0.0052) * front
    tear_trough_z = zone(0.025, -0.0095, 0.014, 0.0048) * front

    # Delicate healthy cheek/nose/ear capillary warmth
    blush = np.clip(0.36 * cheek_z + 0.30 * nose_tip_z + 0.24 * nose_ala_z + 0.42 * ear_z + 0.16 * chin_z, 0.0, 0.52)
    col += blush[:, None] * (rgb("CE8974") - base_tone)
    # Soft warm golden-ivory forehead, bridge & high zygomatic luminosity
    col += (0.26 * fh_z + 0.16 * zone(0.036, -0.015, 0.016, 0.011) * front + 0.12 * zone(0.0, tip_h + 0.014, 0.005, 0.015) * front)[:, None] * (rgb("D8B494") - base_tone)
    # Subtle natural orbital/under-eye & upper-lid crease depth (realistic eye dimensionality!)
    col += (0.18 * tear_trough_z)[:, None] * (rgb("A68275") - col)
    col += (0.20 * lid_z)[:, None] * (rgb("B08670") - col)

    # C. Natural Warm Rose-Terracotta Lips (locked accurately to 3D vertex 474 seam -> full upper AND lower lip!)
    seam = lip_h + 0.0024 * (np.clip(ax / 0.022, 0.0, 1.0) ** 1.7)
    cupid_arch = 0.0012 * np.exp(-(((ax - 0.0054) / 0.0042) ** 2)) - 0.0007 * np.exp(-((ax / 0.0032) ** 2))
    upper_w = 0.0060 * np.clip(1.0 - (ax / 0.0250) ** 2, 0.08, 1.0) + cupid_arch
    lower_w = 0.0086 * np.clip(1.0 - (ax / 0.0245) ** 2, 0.08, 1.0)
    dh_lip = h - seam
    in_upper = np.clip((upper_w + 0.0014 - dh_lip) / 0.0028, 0.0, 1.0) * smoothstep(-0.0014, 0.0006, dh_lip)
    in_lower = np.clip((lower_w + 0.0014 + dh_lip) / 0.0030, 0.0, 1.0) * smoothstep(-0.0014, 0.0006, -dh_lip)
    lip_lat = np.clip((0.0250 - ax) / 0.0045, 0.0, 1.0) * np.clip((f - 0.002) / 0.010, 0.0, 1.0) * z_face_fade
    upper_lip_m = in_upper * lip_lat
    lower_lip_m = in_lower * lip_lat
    lip_z = np.clip(upper_lip_m + lower_lip_m, 0.0, 1.0)

    # Authentic warm rose-terracotta lips (soft natural gradient across BOTH upper and lower lip!)
    col += upper_lip_m[:, None] * (rgb("B46C64") - col)
    col += lower_lip_m[:, None] * (rgb("BC756C") - col)

    # D. Crisp Subtle Anatomical Contact Occlusion (closed lip seam, nostrils, upper lash tightline!)
    lip_seam_ao = np.exp(-(((h - seam) / 0.00095) ** 2)) * np.clip((0.0235 - ax) / 0.0038, 0.0, 1.0) * front
    nostril_ao = np.exp(-(((ax - 0.0076) / 0.0034) ** 2 + ((h - (tip_h - 0.0052)) / 0.0026) ** 2)) * front
    lash_ao = np.exp(-(((h - 0.0012 + 0.0018 * ((ax - 0.0275) / 0.0125) ** 2) / 0.0014) ** 2)) * np.exp(-(((ax - 0.0275) / 0.0135) ** 4)) * front

    relief = _keiko_hires_face_relief(sx, h, front, tip_h, lip_h)
    cav = np.clip(-relief * 750.0, 0.0, 1.0)
    lip_ridges = (0.55 * np.sin(2800.0 * sx + 0.7 * np.sin(420.0 * h)) + 0.45 * np.cos(4100.0 * sx - 0.5 * np.cos(510.0 * h))) * lip_z
    col *= (1.0 - 0.07 * cav - 0.16 * lip_seam_ao - 0.36 * nostril_ao - 0.32 * lash_ao + 0.016 * lip_ridges)[:, None]
    alb[face] = np.clip(col, 0.0, 1.0)

    # Gentle warm hemoglobin AO tint (keeps skin shadows luminous & alive!)
    ao_clean = np.clip(ao_4k, 0.24, 1.0)
    alb[:, :, 0] *= np.clip(0.94 + 0.06 * ao_clean, 0.90, 1.0)
    alb[:, :, 1] *= np.clip(0.91 + 0.09 * ao_clean, 0.86, 1.0)
    alb[:, :, 2] *= np.clip(0.88 + 0.12 * ao_clean, 0.82, 1.0)

    # 4. Regional Physical Roughness (2K ORM) + 2K `skin_mask.png` (Curvature/Pore/Sebum/Cavity)
    rough = np.full((size, size), 0.55, dtype=np.float32)
    curv_m = np.full((size, size), 0.36, dtype=np.float32)
    pore_m = np.full((size, size), 0.15, dtype=np.float32)
    sebum_m = np.full((size, size), 0.22, dtype=np.float32)
    cav_m = np.ones((size, size), dtype=np.float32)

    nose_all = np.clip(nose_z * 0.75 + nose_tip_z + nose_ala_z * 0.85, 0.0, 1.0)
    t_zone = np.clip(nose_all * 1.10 + fh_z * 0.76 + chin_z * 0.44 + cheek_z * 0.36, 0.0, 1.0)
    r_head = 0.53 - 0.15 * t_zone
    r_head += lip_z * (0.29 - r_head)
    rough[face] = np.clip(r_head, 0.27, 0.59)

    curv_m[face] = np.clip(0.36 + 0.52 * ear_z + 0.44 * nose_tip_z + 0.46 * nose_ala_z + 0.44 * lip_z + 0.30 * lid_z + 0.18 * cheek_z, 0.24, 0.96)
    pore_m[face] = np.clip((0.50 + 0.38 * nose_all + 0.30 * cheek_z + 0.20 * fh_z + 0.14 * chin_z) * (1.0 - 0.88 * lip_z) * (1.0 - 0.74 * orbit_z), 0.06, 0.94)
    sebum_m[face] = np.clip(0.24 + 0.58 * nose_all + 0.44 * fh_z + 0.40 * cheek_z + 0.30 * chin_z + 0.62 * lip_z, 0.16, 0.92)
    cav_m[face] = np.clip(1.0 - 0.34 * lip_seam_ao - 0.44 * nostril_ao, 0.38, 1.0)

    skin_mask_2k = np.stack([
        P.resize_bilinear(curv_m, 2048, 2048),
        P.resize_bilinear(pore_m, 2048, 2048),
        P.resize_bilinear(sebum_m, 2048, 2048),
        P.resize_bilinear(cav_m, 2048, 2048),
    ], axis=-1)
    save_png_td(tex_dir / "skin_mask.png", skin_mask_2k, is_data=True)

    # Dedicated 2K Keiko feminine biological micro-pore normal map
    micro_2k = _build_keiko_2k_micro_pore_normal(size=2048, seed=43901)
    save_png_td(tex_dir / "skin_micro_normal.png", micro_2k, is_data=True)

    # 5. Clean 4K Sculpted + Lip/Relief Normal Map (zero white noise -> crisp 4K detail + compact PNG!)
    lip_h_map = np.zeros((size, size), dtype=np.float32)
    lip_h_map[face] = 0.036 * lip_ridges + 160.0 * relief
    lip_h_smooth = P.box_blur_2d(lip_h_map, radius=1, passes=1)
    nrm_clean = nrm_4k.copy()
    nrm_clean[nrm_clean[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    nrm_final = P.blend_normals_udn_01(nrm_clean, P.height_to_normal_01(lip_h_smooth, 1.25), 0.52)

    # Subtle Cycles preview pore relief blended VERY lightly into 4K albedo (0.8%) so Cycles close-ups look alive!
    pore_tile_4k = np.tile(micro_2k[:, :, 0] - 0.5, (2, 2))
    alb_final = np.clip(alb * (1.0 + 0.016 * pore_tile_4k * pore_m)[:, :, None], 0.0, 1.0)

    # Supersample 4K sculpt/albedo cleanly down to Wave-2-friendly packed GLB maps:
    #   2048x2048 JPEG-92 Body Albedo + 1024x1024 unit-renormalized PNG Body Normal + 1024x1024 PNG ORM
    #   (External skin_mask.png & skin_micro_normal.png stay crisp 2048x2048; Eyes stays crisp 2048x2048 JPEG!)
    alb_2k = np.clip(P.resize_bilinear(alb_final, 2048, 2048), 0.0, 1.0)
    nrm_1k_raw = P.resize_bilinear(nrm_final, 1024, 1024) * 2.0 - 1.0
    nrm_1k_len = np.maximum(np.linalg.norm(nrm_1k_raw, axis=-1, keepdims=True), 1e-6)
    nrm_1k = np.clip((nrm_1k_raw / nrm_1k_len) * 0.5 + 0.5, 0.0, 1.0)
    orm_1k = np.stack([
        P.resize_bilinear(ao_clean, 1024, 1024),
        P.resize_bilinear(rough, 1024, 1024),
        np.zeros((1024, 1024), dtype=np.float32),
    ], axis=-1)

    bsdf_skin = _apply_pbr_maps(
        body_obj, alb_2k, nrm_1k, orm_1k,
        rough=0.55, normal_strength=0.88, double_sided=False, jpeg_quality=92,
    )
    if "Subsurface Weight" in bsdf_skin.inputs:
        bsdf_skin.inputs["Subsurface Weight"].default_value = 0.16
        bsdf_skin.inputs["Subsurface Scale"].default_value = 0.0065

    # 6. Bake 2K Eyes Albedo + 1K sclera_normal.png
    if eyes_obj is not None:
        if "iris_center_a" not in head_info or "iris_center_b" not in head_info:
            c_a, c_b, r_uv = _measure_eye_iris_uvs(eyes_obj)
            head_info["iris_center_a"] = list(c_a)
            head_info["iris_center_b"] = list(c_b)
            head_info["iris_radius_uv"] = r_uv
        _build_keiko_2k_eyes_textures(
            tex_dir,
            eyes_obj,
            tuple(head_info["iris_center_a"]),
            tuple(head_info["iris_center_b"]),
            float(head_info.get("iris_radius_uv", 0.121)),
        )

    # 7. Write calibrated ultra_config.json
    cfg = _write_keiko_ultra_config(tex_dir, head_info)
    print(f"[KeikoSkin] Supersampled 4K -> packed 2K Albedo (JPEG-92) + 1K Normal/ORM + 2K skin_mask/micro_normal -> {tex_dir}")
    return cfg


# ---------------------------------------------------------------------------
# Standalone Test Harness (Cycles 4-View QA + Staging GLB + Live Godot 4.8 Hab 2 QA!)
# ---------------------------------------------------------------------------
def _extract_keiko_base_dm(base: np.ndarray) -> np.ndarray:
    """Apply KEIKO_MACRO + FACE_TARGETS cleanly via native MPFB2 (with cached fallback)."""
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
            macro_detail_dict=KEIKO_MACRO,
        )
        missing = {}
        for name, w in FACE_TARGETS.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            if not path.exists():
                continue
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError):
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="KeikoFaceV3Mix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        print("[MPFB2] Baked native Japanese female anatomy with v3 FACE_TARGETS")
        return dm
    except Exception as exc:
        print(f"[MPFB2] Fallback ({exc!r}), building from cached targets")
        config = json.loads((DATA / "targets/macrodetails/macro.json").read_text())["macrotargets"]

        def components(key):
            for part in config[key]["parts"]:
                lo, hi = part["lowest"], part["highest"]
                v = KEIKO_MACRO[key]
                if lo < v < hi:
                    t = (v - lo) / (hi - lo)
                    for end, weight in (("low", 1.0 - t), ("high", t)):
                        if part[end]:
                            yield part[end], round(weight, 4)

        out = base.copy()
        for race_name, rw in KEIKO_MACRO["race"].items():
            if rw <= 0.005:
                continue
            for terms in product(*(components(k) for k in ("gender", "age"))):
                w = rw * math.prod(t[1] for t in terms)
                if w > 0.01:
                    P.apply_target(out, P.load_target_gz(f"macrodetails/{race_name}-" + "-".join(t[0] for t in terms) + ".target.gz"), w)
        for prefix, keys in (
            ("universal-", "gender age muscle weight"),
            ("height/", "gender age muscle weight height"),
            ("proportions/", "gender age muscle weight proportions"),
        ):
            for terms in product(*(components(k) for k in keys.split())):
                w = math.prod(t[1] for t in terms)
                if w > 0.01:
                    P.apply_target(out, P.load_target_gz(f"macrodetails/{prefix}" + "-".join(t[0] for t in terms) + ".target.gz"), w)
        for name, w in FACE_TARGETS.items():
            tpath = DATA / "targets" / (name + ".target.gz")
            if tpath.exists():
                P.apply_target(out, P.load_target_gz(name + ".target.gz"), w)
        return out
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


class _StandaloneKeikoFit:
    """Minimal standalone rig & body proxy for testing keiko_face_module.py without touching build_keiko_takahashi.py."""

    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = _extract_keiko_base_dm(base)

        body_list = sorted(self.body)
        self.floor = float(self.dm[body_list, 1].min())
        skull_top = float(self.dm[body_list, 1].max())
        self.scale = (TARGET_HEIGHT - 0.015 - BARE_FOOT_Y) / (skull_top - self.floor)
        self.skin = self.metres(self.dm)
        self.skin_ref = self.skin.copy()
        self.skin_body = self.skin.copy()
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        self.smile = self.expression({
            "mouth-corner-puller": 0.46,
            "mouth-upward-retraction": 0.18,
            "eye-left-slit": 0.22,
            "eye-right-slit": 0.22,
        })

        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        self.arm.name = "KeikoTakahashiModel"
        assert len(self.order) == 53 and self.bones["hand_l"][0] < 0, "Unexpected 53-bone rig!"

    def indices(self, group: str):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe: dict):
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            p_asian = DATA / f"targets/expression/units/asian/{name}.target.gz"
            rel = f"expression/units/asian/{name}.target.gz" if p_asian.exists() else f"expression/units/caucasian/{name}.target.gz"
            P.apply_target(delta, P.load_target_gz(rel), weight)
        return delta

    def metres(self, dm, delta: bool = False):
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] += BARE_FOOT_Y - self.floor * self.scale
        return out

    def proxy(self, path: str, blink: bool = False):
        raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves


def _render_cycles_4view_portrait_qa(head_info: dict, out_path: Path, tex_dir: Path) -> None:
    """Render crisp 2x2 Cycles studio portrait sheet: Front | 3/4 (Left Ear Tuck) | Right Profile | Back Hair."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    hair_objs = head_info["hair_objs"]
    apply_cycles_hair_preview_materials(hair_objs, tex_dir)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    _enable_cycles_gpu(scene)
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 32
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.05

    world = bpy.data.worlds.new("KF_StudioWorld")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree
    wn.nodes.clear()
    wout = wn.nodes.new("ShaderNodeOutputWorld")
    bg = wn.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    wn.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    created = []
    eye_z = float(head_info["eye_z"])
    center = Vector((0.0, 0.01, eye_z - 0.012))

    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        created.append(lo)

    add_area("KF_Key",  (0.95, 1.35, eye_z + 0.42), center, 92.0, 1.15, (1.0, 0.96, 0.92))
    add_area("KF_Fill", (-1.15, 1.10, eye_z + 0.10), center, 46.0, 1.50, (0.90, 0.94, 1.0))
    add_area("KF_Rim",  (-0.35, -1.30, eye_z + 0.45), center, 68.0, 1.10, (0.96, 0.97, 1.0))
    add_area("KF_Back", (0.80, -1.35, eye_z + 0.20), center, 42.0, 1.30, (1.0, 0.96, 0.92))

    cam_d = bpy.data.cameras.new("KF_Cam")
    cam_o = bpy.data.objects.new("KF_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    created.append(cam_o)

    views = [
        ("front",   Vector((0.00,  0.72, eye_z + 0.005)), Vector((0.0, 0.02, eye_z - 0.010)), 85.0),
        ("3_4_l",   Vector((-0.46, 0.62, eye_z + 0.015)), Vector((0.0, 0.00, eye_z - 0.012)), 85.0),
        ("profile", Vector((0.76,  0.04, eye_z + 0.005)), Vector((0.0, 0.00, eye_z - 0.012)), 85.0),
        ("back",    Vector((-0.24, -0.76, eye_z + 0.025)), Vector((0.0, -0.02, eye_z - 0.015)), 82.0),
    ]

    tiles = []
    for lbl, loc, tgt, lens in views:
        cam_d.lens = lens
        cam_o.location = loc
        cam_o.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x = 640
        scene.render.resolution_y = 640
        scene.render.resolution_percentage = 100
        tmp_p = str(out_path.parent / f"_tmp_cycles_{lbl}.png")
        scene.render.filepath = tmp_p
        scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp_p, check_existing=False)
        tiles.append(P.read_blender_image_top_down(im)[:, :, :3].copy())
        bpy.data.images.remove(im)
        try:
            os.remove(tmp_p)
        except OSError:
            pass

    sheet = np.concatenate([
        np.concatenate([tiles[0], tiles[1]], axis=1),
        np.concatenate([tiles[2], tiles[3]], axis=1),
    ], axis=0)
    save_png_td(out_path, sheet, is_data=False)
    print(f"[Cycles QA] Saved 4-view portrait sheet -> {out_path}")

    # Clean up lights/cam/world & immediately restore glTF-native COLOR_0 hair materials!
    for o in created:
        bpy.data.objects.remove(o, do_unlink=True)
    scene.world = None
    bpy.data.worlds.remove(world)
    swap_hair_materials_for_gltf_export(hair_objs, tex_dir)


def _verify_staging_glb(path: Path) -> dict:
    with path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON" and length == path.stat().st_size
        doc = json.loads(f.read(size))

    nodes = doc["nodes"]
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    assert len(joints) == 53, f"Expected 53 bones, got {len(joints)}"

    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    tris = {nm: sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"]) for nm, m in meshes.items()}
    head_bundle = ("Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes")
    for nm in head_bundle:
        assert nm in meshes, f"Missing mesh {nm} in staging GLB!"
    bundle_tris = sum(tris[nm] for nm in head_bundle)
    assert bundle_tris <= 22000, f"Head/hair/eyes bundle exceeded 22,000 tris: {bundle_tris}"

    for req_hair in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        pr = meshes[req_hair]["primitives"][0]
        attrs = set(pr["attributes"].keys())
        assert "COLOR_0" in attrs, f"Missing COLOR_0 on {req_hair}"
        assert "COLOR_1" not in attrs, f"Duplicate COLOR_1 on {req_hair}"
        assert "TANGENT" in attrs, f"Missing TANGENT on {req_hair}"

    assert meshes["Body"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["Eyelashes"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["EyeWetness"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]

    mb = path.stat().st_size / (1024.0 * 1024.0)
    print("\n=== Staging GLB Verification (test_keiko_face.glb) ===")
    for nm in sorted(tris):
        print(f"  {nm:20s}: {tris[nm]:6d} tris")
    print(f"  [HEAD/HAIR/EYES]    : {bundle_tris:6d} tris (budget <= 22,000)")
    print(f"  [GLB SIZE]          : {mb:.2f} MB | 53 bones | COLOR_0/TANGENT/Morphs OK")
    return {"tris": tris, "bundle_tris": bundle_tris, "mb": mb}


def _write_and_run_godot_hab2_qa(staging_glb: Path, out_dir: Path) -> None:
    """
    Generate and run a live Godot 4.8 Forward+ Vulkan QA script inside real `res://scenes/main.tscn`
    Hab 2 lighting, loading `test_keiko_face.glb` via GLTFDocument + NpcUltraMaterials.apply(),
    capturing 4 views: 0.48m front close-up, 0.65m 3/4 portrait, 0.70m back/side hair, 2.4m conversation!
    (Always calls quit(0) strictly from _process() so it never hangs!)
    """
    gd_path = out_dir / "render_keiko_face_hab2_qa.gd"
    glb_str = str(staging_glb).replace("\\", "/")
    out_str = str(out_dir).replace("\\", "/")

    gd_code = f'''extends SceneTree

const GLB_PATH := "{glb_str}"
const OUT_DIR := "{out_str}"
const TEX_DIR := "res://assets/npc/textures/keiko"

var _scene: Node = null
var _keiko_root: Node3D = null
var _vp: SubViewport = null
var _hdr_vp: SubViewport = null
var _cam: Camera3D = null
var _hdr_cam: Camera3D = null
var _shots: Array = []
var _shot_idx := 0
var _wait_frames := 0
var _phase := 0
var _tiles: Array[Image] = []
var _total_nan := 0
var _total_inf := 0
var _max_hdr_all := 0.0


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(OUT_DIR)

	_vp = SubViewport.new()
	_vp.size = Vector2i(640, 640)
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_vp.msaa_3d = Viewport.MSAA_DISABLED
	_vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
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
	_phase = 0
	_wait_frames = 14


func _setup_keiko_in_hab2() -> void:
	# Set real Hab 2 daytime/evening indoor lighting (19:30 -> Hab 2 living/common ceiling lights ON!)
	var clock := _find_by_name(_scene, "MarsClock")
	if clock != null and clock.has_method("set_time"):
		clock.call("set_time", 1, 19.0 * 60.0 + 30.0)
	_hide_canvas_layers(_scene)

	var we := _find_world_env(_scene)
	if we != null and we.environment != null:
		_cam.environment = we.environment
		var env_raw := we.environment.duplicate() as Environment
		env_raw.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		env_raw.tonemap_exposure = 1.0
		env_raw.glow_enabled = false
		_hdr_cam.environment = env_raw

	var routines := _find_by_name(_scene, "Hab1CrewRoutines")
	if routines != null:
		routines.set_process(false)
		routines.set_physics_process(false)

	# Load our staging GLB dynamically via GLTFDocument (never touching game/assets/npc/keiko_takahashi.glb!)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(GLB_PATH, state)
	if err != OK:
		push_error("Failed to load staging GLB: %s (err=%d)" % [GLB_PATH, err])
		_phase = 99
		_wait_frames = 1
		return
	var loaded := doc.generate_scene(state) as Node3D
	_keiko_root = Node3D.new()
	_keiko_root.name = "StagingKeikoFace"
	_keiko_root.add_child(loaded)
	_scene.add_child(_keiko_root)

	# Apply full live NpcUltraMaterials shader pipeline using game/assets/npc/textures/keiko/*
	var applied := NpcUltraMaterials.apply(loaded, TEX_DIR)
	print("[GodotQA] NpcUltraMaterials.apply = ", applied)

	# Move player WalkCamera into Hab 2 Common Room (occupancy box z in [0.30..5.50]) & trigger
	# SiteBuilder occupancy lighting so REAL H2_PLAYER 5500K common ceiling pendants (fx_w_common,
	# fx_center, fx_lounge, fx_whall) + ambient probes turn ON cleanly just like gameplay!
	var obs_pos := Vector3(-3.80, 1.65, 3.80)
	var wcam := _find_by_name(_scene, "WalkCamera") as Node3D
	if wcam != null:
		wcam.set_process(false)
		wcam.set_physics_process(false)
		wcam.global_position = obs_pos
	var main_cam := root.get_viewport().get_camera_3d()
	if main_cam != null:
		main_cam.global_position = obs_pos
	var up_group := _find_h2_upstairs_lights(_scene)
	if up_group != null:
		up_group.visible = true
	var sb := _find_by_name(_scene, "SiteBuilder")
	if sb == null:
		sb = _find_node_with_method(_scene, "set_npc_room_occupancy")
	if sb != null:
		sb.call("set_npc_room_occupancy", {{"H2_PLAYER:common": 1, "H2_PLAYER:hall_w": 1}})
		sb.call("update_room_occupancy_lighting", true, obs_pos)
		print("[GodotQA] Hab 2 real lighting active: common=", sb.call("is_room_rendered_lit", "H2_PLAYER", "common"), " hall_w=", sb.call("is_room_rendered_lit", "H2_PLAYER", "hall_w"))

	# Place Keiko cleanly at (-3.80, 0.19, 2.15) facing +Z -> directly illuminated by the real
	# Hab 2 5500K common pendant light fx_w_common at (-3.20, 2.92, 2.75) in front-above-right!
	var orig_keiko := _find_npc_rig(_scene, "keiko")
	if orig_keiko != null and orig_keiko != _keiko_root:
		orig_keiko.visible = false

	_keiko_root.global_position = Vector3(-3.80, 0.19, 2.15)
	_keiko_root.global_rotation = Vector3(0.0, PI, 0.0)
	_phase = 1
	_wait_frames = 20


func _build_shots() -> void:
	var eyes := _keiko_root.find_child("Eyes", true, false) as MeshInstance3D
	var eye_pos := _keiko_root.global_position + Vector3(0.0, 1.50, 0.0)
	if eyes != null and eyes.mesh != null:
		eye_pos = eyes.global_transform * eyes.mesh.get_aabb().get_center()
	# Facing +Z in world space (local -Z rotated by PI around Y -> +Z)
	var fwd := Vector3(0.0, 0.0, 1.0)
	var left_w := Vector3(1.0, 0.0, 0.0)  # Character's LEFT (tucked ear side) is +X world when yaw=PI

	print("[GodotQA] Framing StagingKeikoFace in lit Hab 2 lounge: eye_pos=", eye_pos)
	_shots = [
		# 1. 0.48 m Front Close-Up (level eye-height framing -> zero ceiling bulb in frame corner!)
		{{"label": "front_048m", "pos": eye_pos + fwd * 0.48 + Vector3(0, 0.014, 0), "target": eye_pos - Vector3(0, 0.012, 0), "fov": 27.0}},
		# 2. 0.65 m 3/4 Portrait (character's left side showing tucked ear + diagonal bangs + cheekbone/nose!)
		{{"label": "34_065m", "pos": eye_pos + (fwd * 0.72 + left_w * 0.69).normalized() * 0.65 + Vector3(0, 0.018, 0), "target": eye_pos - Vector3(0, 0.012, 0), "fov": 28.0}},
		# 3. 0.70 m Back/Side Hair View
		{{"label": "back_070m", "pos": eye_pos + (-fwd * 0.88 + left_w * 0.48).normalized() * 0.70 + Vector3(0, 0.030, 0), "target": eye_pos - Vector3(0, 0.015, 0), "fov": 30.0}},
		# 4. 2.40 m Conversation Distance (clean head-and-shoulders conversation framing!)
		{{"label": "conv_240m", "pos": eye_pos + fwd * 2.40 + Vector3(0, 0.03, 0), "target": eye_pos - Vector3(0, 0.02, 0), "fov": 11.5}},
	]
	_shot_idx = 0
	_apply_shot(_shots[0])
	_phase = 2
	_wait_frames = 6


func _apply_shot(s: Dictionary) -> void:
	_cam.fov = float(s["fov"])
	_cam.look_at_from_position(s["pos"] as Vector3, s["target"] as Vector3, Vector3.UP)
	_cam.current = true
	_hdr_cam.fov = float(s["fov"])
	_hdr_cam.look_at_from_position(s["pos"] as Vector3, s["target"] as Vector3, Vector3.UP)
	_hdr_cam.current = true


func _hide_canvas_layers(n: Node) -> void:
	if n is CanvasLayer:
		(n as CanvasLayer).visible = false
	for c in n.get_children():
		_hide_canvas_layers(c)


func _find_world_env(n: Node) -> WorldEnvironment:
	if n is WorldEnvironment:
		return n as WorldEnvironment
	for c in n.get_children():
		var r := _find_world_env(c)
		if r != null:
			return r
	return null


func _find_by_name(n: Node, target: String) -> Node:
	if n.name == target:
		return n
	for c in n.get_children():
		var r := _find_by_name(c, target)
		if r != null:
			return r
	return null


func _find_node_with_method(n: Node, meth: String) -> Node:
	if n.has_method(meth):
		return n
	for c in n.get_children():
		var r := _find_node_with_method(c, meth)
		if r != null:
			return r
	return null


func _find_h2_upstairs_lights(root_n: Node) -> Node3D:
	var stack: Array[Node] = [root_n]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is Node3D and cur.name == "UpstairsLightsCullGroup":
			var gp := (cur as Node3D).global_position
			if absf(gp.x) < 12.0:
				return cur as Node3D
		for ch in cur.get_children():
			stack.append(ch)
	return null


func _find_npc_rig(root_n: Node, cid: String) -> Node3D:
	var stack: Array[Node] = [root_n]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		if cur is Node3D and cur.name.to_lower().find(cid) >= 0 and cur.find_child("Eyes", true, false) != null:
			return cur as Node3D
		for ch in cur.get_children():
			stack.append(ch)
	return null


func _save_sheet_and_quit() -> void:
	var tw := 640
	var th := 640
	var sheet := Image.create(tw * 2, th * 2, false, Image.FORMAT_RGB8)
	for i in range(mini(_tiles.size(), 4)):
		var t := _tiles[i]
		if t.get_format() != Image.FORMAT_RGB8:
			t.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(t, Rect2i(0, 0, tw, th), Vector2i((i % 2) * tw, (i / 2) * th))
	var out_path := OUT_DIR + "/keiko_godot_hab2_qa.png"
	sheet.save_png(out_path)
	print("[GodotQA] Saved live Hab 2 4-view sheet: %s | NaN=%d Inf=%d maxHDR=%.3f" % [
		out_path, _total_nan, _total_inf, _max_hdr_all
	])
	quit(0)


func _process(_delta: float) -> bool:
	if _wait_frames > 0:
		_wait_frames -= 1
		if _wait_frames == 0:
			if _phase == 0:
				_setup_keiko_in_hab2()
			elif _phase == 1:
				_build_shots()
			elif _phase == 2:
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
				print("  [Shot] %-12s | NaN=%d Inf=%d maxHDR=%.3f" % [lbl, nan_c, inf_c, m_hdr])
				img.save_png(OUT_DIR + "/godot_" + lbl + ".png")
				_tiles.append(img)
				_shot_idx += 1
				if _shot_idx < _shots.size():
					_apply_shot(_shots[_shot_idx])
					_wait_frames = 5
				else:
					_save_sheet_and_quit()
					return true
			elif _phase == 99:
				quit(1)
				return true
	return false
'''
    gd_path.write_text(gd_code, encoding="utf-8")
    if not GODOT_EXE.exists():
        print(f"[GodotQA] WARNING: Godot binary not found at {GODOT_EXE}; wrote script to {gd_path}")
        return
    print(f"[GodotQA] Launching live Godot 4.8 Forward+ Hab 2 render -> {out_dir / 'keiko_godot_hab2_qa.png'}")
    cmd = [str(GODOT_EXE), "--path", str(GODOT_PROJECT_DIR), "--script", str(gd_path)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print(res.stdout)
    if res.stderr:
        print("[GodotQA stderr]\n" + res.stderr[-1500:])
    if res.returncode != 0:
        raise RuntimeError(f"Godot QA render failed with exit code {res.returncode}")


def run_standalone_harness(force_bake_atlas: bool = False, run_godot: bool = True) -> None:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    KEIKO_TEX_DIR.mkdir(parents=True, exist_ok=True)

    print("=== Standalone Harness: Dr. Keiko Takahashi Face & Hair Master (v3) ===")
    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        fit = _StandaloneKeikoFit(assets)
        body_obj, old_to_new = P.create_blender_mesh_obj(
            "Body", fit.skin_body, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)], ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        body_obj.active_shape_key_index = 0
        if body_obj.data.shape_keys:
            for kb in body_obj.data.shape_keys.key_blocks:
                kb.value = 0.0

        head_info = {
            "fit": fit,
            "body_old_to_new": old_to_new,
            "eye_y": fit.eye_y,
            "front": fit.front,
            "eyes": fit.eyes,
            "qa_dir": STAGING_DIR,
            "force_bake_atlas": force_bake_atlas,
        }

        # 1. Refine Head Mesh strictly above neck collar seam
        refine_head_mesh_post_mpfb(body_obj, head_info)

        # 2. Build/Replace Eyes, EyeWetness, ScalpUnderCap, HairCore, HairFringe, Eyebrows, Eyelashes
        build_head_groom_and_eyes(fit.arm, body_obj, head_info, KEIKO_TEX_DIR)

        # 3. Bake 4K Facial Skin, 2K Eyes, 2K skin_mask, 2K skin_micro_normal, 1K sclera_normal & ultra_config.json
        build_face_textures_and_config(KEIKO_TEX_DIR, body_obj, head_info["eyes_obj"], head_info)

        # 4. Render Cycles 4-View Studio Portrait QA Sheet
        _render_cycles_4view_portrait_qa(head_info, STAGING_DIR / "keiko_cycles_4view_qa.png", KEIKO_TEX_DIR)

    # 5. Export STAGING GLB (NEVER touching game/assets/npc/keiko_takahashi.glb!)
    staging_glb = STAGING_DIR / "test_keiko_face.glb"
    fit.arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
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
    _verify_staging_glb(staging_glb)

    # 6. Live Godot 4.8 Forward+ Hab 2 Render QA!
    if run_godot:
        _write_and_run_godot_hab2_qa(staging_glb, STAGING_DIR)

    print(f"=== Keiko Face & Hair Master Standalone Run Complete in {time.time() - t0:.1f}s ===")


if __name__ == "__main__":
    force_atlas = "--force-atlas" in sys.argv
    skip_godot = "--skip-godot" in sys.argv
    run_standalone_harness(force_bake_atlas=force_atlas, run_godot=not skip_godot)
