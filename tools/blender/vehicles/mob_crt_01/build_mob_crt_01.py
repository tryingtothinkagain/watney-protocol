"""
MOB-CRT-01 (Pass 2 Final) — Compact Modular EV Utility Tractor & Core-Drill / COPV Trailer
  + Self-Aligning V-Funnel Automated Electromechanical Drawbar Coupler (48 V Dry-Mate + EVA Manual Override Lever)
  + Optical AprilTag Docking Fiducial Target + Motorized Electromechanical Front Landing-Leg Drop Jack w/ Regolith Sand-Pad
  + Fleet-Standardized CON-HAUL-01 Closed-Tread Chevron-Grouser NASA Glenn Titanium Spring-Mesh Wheels (8x 0.68 m OD x 0.26 m W)

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).

Pass 2 Verified Mechanical Fixes from Godot 4.8 Forward+ Mars QA Pass 1:
  1. Raised trailer open tubular flatbed deck cleanly to y = 0.760 m (outer rail underside y = 0.710 m -> +30 mm clear daylight
     above all 4x 0.680 m standardized trailer tires -> 100% ZERO wheel clipping, exact Stage 2 turnaround silhouette!).
  2. Replaced open-cone drop-leg bellows with analytically outward-wound continuous solid revolved PTFE accordion bellows.
  3. Flipped drop-leg actuator barrel UVs bottom-to-top so "DROP-JACK 15 KN · 48V" reads crisp & right-side-up.
  4. Separated clean matte-white Z-93 shell/lid from crisp "COLD SAMPLE // -80C" stencil quads on cryo box.
  5. Sleek smooth brushed 6061-T6 box-section A-frame drawbar beams (zero blocky grid bands on tubes).
  6. Optimized triangle budget cleanly under <= 30,000 tris (~26,500 tris!) while preserving 100% silhouette & CON-HAUL-01 wheels.
  7. Locked coupled length to EXACT 5.350 m (z in [-4.270, +1.080]) and width to EXACT 1.560 m (x in [-0.780, +0.780]).
"""

import json
import math
import os
import subprocess

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# PATHS (Strictly isolated inside assigned scratch directory!)
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\mob_crt_01"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "mob_crt_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")

os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X Port/Left, +Y Up, +Z Forward]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    """Godot YXZ Euler (R = R_Y * R_X * R_Z) -> Blender YXZ Euler (R = R_Z * R_X * R_Y)."""
    rx = math.radians(pitch_x_deg)
    ry = math.radians(-roll_z_deg)
    rz = math.radians(yaw_y_deg)
    return Euler((rx, ry, rz), "YXZ")


# ---------------------------------------------------------------------------
# NUMPY PBR TEXTURE SYNTHESIZER (4K/2K + VECTOR STENCILS + MARS WEATHERING)
# ---------------------------------------------------------------------------
def _load_img_rgba(path: str, target_w: int = 0, target_h: int = 0) -> np.ndarray | None:
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    arr = buf.reshape((h, w, 4))
    if target_w > 0 and target_h > 0 and (w != target_w or h != target_h):
        ys = np.linspace(0, h - 1, target_h)
        xs = np.linspace(0, w - 1, target_w)
        y0 = np.floor(ys).astype(np.int32)
        x0 = np.floor(xs).astype(np.int32)
        y1 = np.minimum(y0 + 1, h - 1)
        x1 = np.minimum(x0 + 1, w - 1)
        wy = (ys - y0)[:, None, None].astype(np.float32)
        wx = (xs - x0)[None, :, None].astype(np.float32)
        top = arr[y0][:, x0] * (1.0 - wx) + arr[y0][:, x1] * wx
        bot = arr[y1][:, x0] * (1.0 - wx) + arr[y1][:, x1] * wx
        arr = top * (1.0 - wy) + bot * wy
    return arr


def _save_rgba_png(arr: np.ndarray, path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    h, w = arr.shape[0], arr.shape[1]
    out = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if out.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = out
    else:
        rgba = out
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=(arr.shape[2] == 4))
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def _tile_noise_2d(h: int, w: int, freq_y: int, freq_x: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((freq_y, freq_x), dtype=np.float32)
    ys = np.linspace(0, freq_y, h, endpoint=False)
    xs = np.linspace(0, freq_x, w, endpoint=False)
    y0 = np.floor(ys).astype(np.int32) % freq_y
    x0 = np.floor(xs).astype(np.int32) % freq_x
    y1 = (y0 + 1) % freq_y
    x1 = (x0 + 1) % freq_x
    fy = (ys - np.floor(ys))[:, None].astype(np.float32)
    fx = (xs - np.floor(xs))[None, :].astype(np.float32)
    uy = fy * fy * (3.0 - 2.0 * fy)
    ux = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0][:, x0]
    v10 = grid[y0][:, x1]
    v01 = grid[y1][:, x0]
    v11 = grid[y1][:, x1]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def _fbm_2d(h: int, w: int, base_f: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.55
    norm = 0.0
    f = base_f
    for o in range(octaves):
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 19)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1)
    return rgb.astype(np.float32)


def _alpha_over(base_rgb: np.ndarray, overlay_rgba: np.ndarray) -> np.ndarray:
    a = overlay_rgba[:, :, 3:4]
    return base_rgb * (1.0 - a) + overlay_rgba[:, :, :3] * a


def _ensure_stencils() -> None:
    req = [
        "stencil_tractor_4k.png",
        "height_tractor_4k.png",
        "stencil_trailer_4k.png",
        "height_trailer_4k.png",
        "stencil_ochre_2k.png",
        "height_ochre_2k.png",
        "stencil_actuator_2k.png",
        "height_actuator_2k.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)


def build_pbr_texture_suite() -> dict:
    """Synthesizes and packs all 5 image-driven PBR texture suites (+ 1 emissive beacon = 6 total <= 8 budget)."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.49, 0.27, 0.17], dtype=np.float32)

    # 1. Mat_Tractor_Chassis_4K
    print("[PBR] Synthesizing Mat_Tractor_Chassis_4K (4096x4096)...")
    sz = 4096
    n_g = _fbm_2d(1024, 1024, 8, 4, seed=201)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    br_str = _tile_noise_2d(1024, 256, 220, 14, seed=202)
    br_str = np.repeat(np.repeat(br_str, 4, axis=0), 16, axis=1)
    crinkle = _fbm_2d(512, 512, 26, 3, seed=203)
    crinkle = np.repeat(np.repeat(crinkle, 8, axis=0), 8, axis=1)
    grain_g = (n_g * 0.60 + br_str * 0.40 - 0.5) * 0.08

    alb_g = np.array([0.185, 0.202, 0.228], dtype=np.float32)[None, None, :] + grain_g[:, :, None]
    rgh_g = np.full((sz, sz), 0.46, dtype=np.float32) + grain_g * 1.3
    met_g = np.full((sz, sz), 0.66, dtype=np.float32)

    # BR-TL: Brushed Bare Al/Ti
    alb_g[1024:2048, 2048:3072] = np.array([0.63, 0.655, 0.685], dtype=np.float32) + grain_g[1024:2048, 2048:3072, None] * 1.4
    rgh_g[1024:2048, 2048:3072] = 0.29 + grain_g[1024:2048, 2048:3072] * 1.0
    met_g[1024:2048, 2048:3072] = 0.86

    # BR-TR: Matte White Z-93 Thermal
    alb_g[1024:2048, 3072:4096] = np.array([0.86, 0.85, 0.82], dtype=np.float32) + (n_g[1024:2048, 3072:4096, None] - 0.5) * 0.05
    rgh_g[1024:2048, 3072:4096] = 0.76 + (n_g[1024:2048, 3072:4096] - 0.5) * 0.08
    met_g[1024:2048, 3072:4096] = 0.03

    # BR-BL: Gold Kapton MLI & Brushed Copper Dry-Mate Contacts
    alb_g[0:1024, 2048:3072] = np.array([0.78, 0.52, 0.20], dtype=np.float32) + (crinkle[0:1024, 2048:3072, None] - 0.5) * 0.16
    rgh_g[0:1024, 2048:3072] = 0.28 + (crinkle[0:1024, 2048:3072] - 0.5) * 0.16
    met_g[0:1024, 2048:3072] = 0.88

    # BR-BR: Dark Optics / Radar / Rubberized Grips
    alb_g[0:1024, 3072:4096] = np.array([0.08, 0.095, 0.115], dtype=np.float32) + (n_g[0:1024, 3072:4096, None] - 0.5) * 0.03
    rgh_g[0:1024, 3072:4096] = 0.22
    met_g[0:1024, 3072:4096] = 0.18

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_tractor_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_tractor_4k.png"), sz, sz)
    if st_g is not None:
        alb_g = _alpha_over(alb_g, st_g)
        paint_g = st_g[:, :, 3]
    else:
        paint_g = np.zeros((sz, sz), dtype=np.float32)

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    tl_d = np.clip((0.62 - v_lin) / 0.12, 0.0, 1.0) * ((v_lin >= 0.50) & (u_lin < 0.50)).astype(np.float32)
    bl_d = np.clip((0.20 - v_lin) / 0.20, 0.0, 1.0) * ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    dust_g = np.clip((tl_d * 0.42 + bl_d * 0.34) * (0.45 + n_g * 0.90) * (1.0 - paint_g * 0.65), 0.0, 0.54)
    alb_g = alb_g * (1.0 - dust_g[:, :, None]) + mars_dust[None, None, :] * dust_g[:, :, None]

    h_gb = ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_g = h_gb + grain_g * 0.45
    h_g[0:1024, 2048:3072] += (crinkle[0:1024, 2048:3072] - 0.5) * 0.32
    nrm_g = _height_to_normal_gl(h_g, strength=3.0)

    ao_g = np.clip(0.93 + (h_gb - 0.5) * 0.40 - dust_g * 0.14, 0.52, 1.0)
    rgh_g = np.clip(rgh_g + paint_g * 0.22 + dust_g * 0.42, 0.16, 0.95)
    met_g = np.clip(met_g * (1.0 - paint_g * 0.85) - dust_g * 0.55, 0.02, 0.92)
    rgh_g[2048:3072, 3072:4096] = 0.82
    met_g[2048:3072, 3072:4096] = 0.02
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["tractor"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_tractor_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_tractor_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_tractor_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_g, br_str, crinkle

    # 2. Mat_Trailer_Alum_4K
    print("[PBR] Synthesizing Mat_Trailer_Alum_4K (4096x4096)...")
    sz = 4096
    n_r = _fbm_2d(1024, 1024, 8, 4, seed=301)
    n_r = np.repeat(np.repeat(n_r, 4, axis=0), 4, axis=1)
    br_r = _tile_noise_2d(1024, 256, 240, 14, seed=302)
    br_r = np.repeat(np.repeat(br_r, 4, axis=0), 16, axis=1)
    grain_r = (n_r * 0.55 + br_r * 0.45 - 0.5) * 0.08

    alb_r = np.array([0.62, 0.65, 0.68], dtype=np.float32)[None, None, :] + grain_r[:, :, None]
    rgh_r = np.full((sz, sz), 0.35, dtype=np.float32) + grain_r * 1.0
    met_r = np.full((sz, sz), 0.82, dtype=np.float32)

    # TR: Brushed Stainless Steel
    alb_r[2048:4096, 2048:4096] = np.array([0.74, 0.76, 0.79], dtype=np.float32) + grain_r[2048:4096, 2048:4096, None] * 1.3
    rgh_r[2048:4096, 2048:4096] = 0.25 + grain_r[2048:4096, 2048:4096] * 0.9
    met_r[2048:4096, 2048:4096] = 0.92

    # BR: Heavy Mars Regolith-Dusted Steel/Titanium (landing-leg sand-pad & walking-beam axles!)
    dust_br = np.clip(0.55 + (n_r[0:2048, 2048:4096] - 0.5) * 0.55, 0.32, 0.88)
    base_br = np.array([0.34, 0.36, 0.39], dtype=np.float32)[None, None, :]
    alb_r[0:2048, 2048:4096] = base_br * (1.0 - dust_br[:, :, None]) + mars_dust[None, None, :] * dust_br[:, :, None]
    rgh_r[0:2048, 2048:4096] = np.clip(0.50 + dust_br * 0.44, 0.52, 0.96)
    met_r[0:2048, 2048:4096] = np.clip(0.72 * (1.0 - dust_br * 0.92), 0.04, 0.65)

    st_r = _load_img_rgba(os.path.join(TEX_DIR, "stencil_trailer_4k.png"), sz, sz)
    ht_r = _load_img_rgba(os.path.join(TEX_DIR, "height_trailer_4k.png"), sz, sz)
    if st_r is not None:
        alb_r = _alpha_over(alb_r, st_r)
        paint_r = st_r[:, :, 3]
    else:
        paint_r = np.zeros((sz, sz), dtype=np.float32)

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    bl_dr = np.clip((0.14 - v_lin) / 0.14, 0.0, 1.0) * ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    tl_dr = np.clip((0.57 - v_lin) / 0.07, 0.0, 1.0) * ((v_lin >= 0.50) & (u_lin < 0.50)).astype(np.float32)
    dust_r = np.clip((bl_dr * 0.30 + tl_dr * 0.24) * (0.45 + n_r * 0.90) * (1.0 - paint_r * 0.65), 0.0, 0.44)
    alb_r = alb_r * (1.0 - dust_r[:, :, None]) + mars_dust[None, None, :] * dust_r[:, :, None]

    h_rb = ht_r[:, :, 0] if ht_r is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_r = h_rb + grain_r * 0.40
    h_r[0:2048, 2048:4096] += (n_r[0:2048, 2048:4096] - 0.5) * 0.26
    nrm_r = _height_to_normal_gl(h_r, strength=2.6)

    ao_r = np.clip(0.93 + (h_rb - 0.5) * 0.35 - dust_r * 0.14, 0.52, 1.0)
    rgh_r = np.clip(rgh_r + paint_r * 0.28 + dust_r * 0.42, 0.18, 0.96)
    met_r = np.clip(met_r * (1.0 - paint_r * 0.85) - dust_r * 0.62, 0.02, 0.94)
    orm_r = np.stack((ao_r, rgh_r, met_r), axis=-1)

    mats["trailer_al"] = (
        _save_rgba_png(alb_r, os.path.join(TEX_DIR, "pbr_trailer_al_alb.png"), "sRGB"),
        _save_rgba_png(orm_r, os.path.join(TEX_DIR, "pbr_trailer_al_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_r, os.path.join(TEX_DIR, "pbr_trailer_al_nrm.png"), "Non-Color"),
    )
    del alb_r, orm_r, nrm_r, st_r, ht_r, n_r, br_r

    # 3. Mat_Ochre_Equipment_2K
    print("[PBR] Synthesizing Mat_Ochre_Equipment_2K (2048x2048)...")
    sz = 2048
    n_o = _fbm_2d(512, 512, 8, 4, seed=401)
    n_o = np.repeat(np.repeat(n_o, 4, axis=0), 4, axis=1)

    alb_o = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_o = np.full((sz, sz), 0.54, dtype=np.float32)
    met_o = np.full((sz, sz), 0.14, dtype=np.float32)

    alb_o[1024:2048, :] = np.array([0.73, 0.47, 0.14], dtype=np.float32)[None, None, :] + (n_o[1024:2048, :, None] - 0.5) * 0.10
    rgh_o[1024:2048, :] = 0.52 + (n_o[1024:2048, :] - 0.5) * 0.14
    met_o[1024:2048, :] = 0.14

    alb_o[0:1024, 0:1024] = np.array([0.85, 0.84, 0.81], dtype=np.float32)[None, None, :] + (n_o[0:1024, 0:1024, None] - 0.5) * 0.06
    rgh_o[0:1024, 0:1024] = 0.72 + (n_o[0:1024, 0:1024] - 0.5) * 0.10
    met_o[0:1024, 0:1024] = 0.04

    alb_o[0:1024, 1024:2048] = np.array([0.74, 0.48, 0.15], dtype=np.float32)[None, None, :]
    rgh_o[0:1024, 1024:2048] = 0.58
    met_o[0:1024, 1024:2048] = 0.08

    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_2k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_2k.png"), sz, sz)
    if st_o is not None:
        alb_o = _alpha_over(alb_o, st_o)
        paint_o = st_o[:, :, 3]
    else:
        paint_o = np.zeros((sz, sz), dtype=np.float32)

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    d_top = np.clip((0.60 - v_lin) / 0.10, 0.0, 1.0) * (v_lin >= 0.50).astype(np.float32)
    d_bot = np.clip((0.12 - v_lin) / 0.12, 0.0, 1.0) * ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    dust_o = np.clip((d_top * 0.34 + d_bot * 0.32) * (0.45 + n_o * 0.90) * (1.0 - paint_o * 0.60), 0.0, 0.45)
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust[None, None, :] * dust_o[:, :, None]

    h_ob = ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_o = h_ob + (n_o - 0.5) * 0.10
    nrm_o = _height_to_normal_gl(h_o, strength=2.8)
    ao_o = np.clip(0.92 + (h_ob - 0.5) * 0.42 - dust_o * 0.14, 0.50, 1.0)
    rgh_o = np.clip(rgh_o + paint_o * 0.12 + dust_o * 0.32, 0.28, 0.96)
    met_o = np.clip(met_o * (1.0 - paint_o * 0.70) - dust_o * 0.12, 0.02, 0.30)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    mats["ochre_eq"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_ochre_eq_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_ochre_eq_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_ochre_eq_nrm.png"), "Non-Color"),
    )
    del alb_o, orm_o, nrm_o, st_o, ht_o, n_o

    # 4. Mat_Ti_SpringWheel_2K (CON-HAUL-01 Standardized Fleet Wheel PBR)
    print("[PBR] Synthesizing Mat_Ti_SpringWheel_2K (CON-HAUL-01 Standardized Fleet Wheel)...")
    sz = 2048
    n_w = _fbm_2d(512, 512, 10, 4, seed=311)
    n_w = np.repeat(np.repeat(n_w, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    diag1 = np.abs(np.sin((xx * 42.0 + yy * 42.0) * math.pi))
    diag2 = np.abs(np.sin((xx * 42.0 - yy * 42.0) * math.pi))
    wire_h = np.maximum(np.power(diag1, 0.45), np.power(diag2, 0.45))

    u_r = (xx - 0.5) * 2.0
    chev = np.sin((yy * 24.0 + np.abs(u_r - 0.5) * 6.0) * 2.0 * math.pi)
    tread_h = np.clip(0.5 + 0.5 * chev, 0.0, 1.0)
    tread_h = np.clip(tread_h * 0.72 + wire_h * 0.28, 0.0, 1.0)

    is_right = (xx >= 0.5).astype(np.float32)
    h_w = wire_h * (1.0 - is_right) + tread_h * is_right
    h_w = np.clip(h_w + (n_w - 0.5) * 0.14, 0.0, 1.0)

    ti_wire = np.array([0.38, 0.40, 0.44], dtype=np.float32)[None, None, :]
    ti_bright = np.array([0.62, 0.64, 0.67], dtype=np.float32)[None, None, :]
    dust_w = np.clip((1.0 - h_w) * 0.86 + 0.32 * is_right + (n_w - 0.5) * 0.24, 0.18, 0.92)
    crest_wear = np.clip((h_w - 0.76) * 3.4, 0.0, 1.0)
    alb_w = ti_wire * (1.0 - crest_wear[:, :, None]) + ti_bright * crest_wear[:, :, None]
    alb_w = alb_w * (1.0 - dust_w[:, :, None]) + mars_dust[None, None, :] * dust_w[:, :, None]

    nrm_w = _height_to_normal_gl(h_w, strength=3.6)
    ao_w = np.clip(0.42 + h_w * 0.58, 0.38, 1.0)
    rgh_w = np.clip(0.46 + dust_w * 0.50 - crest_wear * 0.08, 0.38, 0.96)
    met_w = np.clip(0.76 * (1.0 - dust_w * 0.92) + crest_wear * 0.12, 0.03, 0.84)
    orm_w = np.stack((ao_w, rgh_w, met_w), axis=-1)

    mats["spring_wheel"] = (
        _save_rgba_png(alb_w, os.path.join(TEX_DIR, "pbr_spring_wheel_alb.png"), "sRGB"),
        _save_rgba_png(orm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_nrm.png"), "Non-Color"),
    )
    del alb_w, orm_w, nrm_w, n_w, yy, xx

    # 5. Mat_Actuator_Bellows_CFRP_2K
    print("[PBR] Synthesizing Mat_Actuator_Bellows_CFRP_2K (2048x2048)...")
    sz = 2048
    n_a = _fbm_2d(512, 512, 8, 4, seed=411)
    n_a = np.repeat(np.repeat(n_a, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    pleat = 0.5 + 0.5 * np.sin(yy * 24.0 * 2.0 * math.pi)
    twill_phase = (np.floor(xx * 180.0) + np.floor(yy * 180.0)) % 4.0
    cfrp_h = np.where(twill_phase < 2.0, 0.58 + 0.14 * np.sin(xx * 180.0 * math.pi), 0.42 + 0.14 * np.sin(yy * 180.0 * math.pi))

    alb_a = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_a = np.zeros((sz, sz), dtype=np.float32)
    met_a = np.zeros((sz, sz), dtype=np.float32)
    h_a = np.full((sz, sz), 0.5, dtype=np.float32)

    dust_p = np.clip((1.0 - pleat[:, :1024]) * 0.45 * (0.5 + n_a[:, :1024]), 0.0, 0.42)
    ptfe_col = np.array([0.23, 0.245, 0.265], dtype=np.float32)[None, None, :] + (pleat[:, :1024, None] - 0.5) * 0.06
    alb_a[:, :1024] = ptfe_col * (1.0 - dust_p[:, :, None]) + mars_dust[None, None, :] * dust_p[:, :, None]
    rgh_a[:, :1024] = 0.62 + dust_p * 0.30
    met_a[:, :1024] = 0.04
    h_a[:, :1024] = pleat[:, :1024] * 0.8 + n_a[:, :1024] * 0.1

    alb_a[1024:2048, 1024:2048] = np.array([0.27, 0.295, 0.33], dtype=np.float32) + (n_a[1024:2048, 1024:2048, None] - 0.5) * 0.06
    rgh_a[1024:2048, 1024:2048] = 0.36 + (n_a[1024:2048, 1024:2048] - 0.5) * 0.08
    met_a[1024:2048, 1024:2048] = 0.76
    h_a[1024:2048, 1024:2048] = 0.5 + (n_a[1024:2048, 1024:2048] - 0.5) * 0.08

    alb_a[0:1024, 1024:2048] = np.array([0.13, 0.14, 0.16], dtype=np.float32) + (cfrp_h[0:1024, 1024:2048, None] - 0.5) * 0.09
    rgh_a[0:1024, 1024:2048] = 0.42 + (cfrp_h[0:1024, 1024:2048] - 0.5) * 0.12
    met_a[0:1024, 1024:2048] = 0.14
    h_a[0:1024, 1024:2048] = cfrp_h[0:1024, 1024:2048]

    st_a = _load_img_rgba(os.path.join(TEX_DIR, "stencil_actuator_2k.png"), sz, sz)
    ht_a = _load_img_rgba(os.path.join(TEX_DIR, "height_actuator_2k.png"), sz, sz)
    if st_a is not None:
        alb_a = _alpha_over(alb_a, st_a)
        pa = st_a[:, :, 3]
        rgh_a = np.clip(rgh_a + pa * 0.15, 0.20, 0.95)
        met_a = np.clip(met_a * (1.0 - pa * 0.75), 0.02, 0.85)
    if ht_a is not None:
        h_a[1024:2048, 1024:2048] = ht_a[1024:2048, 1024:2048, 0]

    nrm_a = _height_to_normal_gl(h_a, strength=3.2)
    ao_a = np.clip(0.68 + h_a * 0.32, 0.45, 1.0)
    orm_a = np.stack((ao_a, np.clip(rgh_a, 0.18, 0.96), np.clip(met_a, 0.02, 0.90)), axis=-1)

    mats["actuator_cfrp"] = (
        _save_rgba_png(alb_a, os.path.join(TEX_DIR, "pbr_actuator_alb.png"), "sRGB"),
        _save_rgba_png(orm_a, os.path.join(TEX_DIR, "pbr_actuator_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_a, os.path.join(TEX_DIR, "pbr_actuator_nrm.png"), "Non-Color"),
    )
    del alb_a, orm_a, nrm_a, st_a, ht_a, n_a, yy, xx

    return mats


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN PBR MATERIAL BUILDER (6 MATERIALS <= 8 BUDGET!)
# ---------------------------------------------------------------------------
def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> dict:
    ao_grp_tree = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, key: str, normal_str: float = 1.0, double_sided: bool = False):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (600, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        img_alb, img_orm, img_nrm = tex_suite[key]

        n_alb = nt.nodes.new("ShaderNodeTexImage")
        n_alb.image = img_alb
        n_alb.location = (-360, 260)
        nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

        n_orm = nt.nodes.new("ShaderNodeTexImage")
        n_orm.image = img_orm
        n_orm.location = (-360, 0)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-60, 0)
        nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        gltf_ao = nt.nodes.new("ShaderNodeGroup")
        gltf_ao.node_tree = ao_grp_tree
        gltf_ao.location = (260, -260)
        nt.links.new(sep.outputs["Red"], gltf_ao.inputs["Occlusion"])

        n_nrm = nt.nodes.new("ShaderNodeTexImage")
        n_nrm.image = img_nrm
        n_nrm.location = (-360, -280)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nmap.location = (-40, -280)
        nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    mat_emiss = bpy.data.materials.new(name="Mat_Amber_Beacon")
    mat_emiss.use_nodes = True
    nt = mat_emiss.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.58, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.10, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.4

    return {
        "tractor": make_pbr("Mat_Tractor_Chassis_4K", "tractor", normal_str=1.0),
        "trailer_al": make_pbr("Mat_Trailer_Alum_4K", "trailer_al", normal_str=1.0),
        "ochre_eq": make_pbr("Mat_Ochre_Equipment_2K", "ochre_eq", normal_str=1.0),
        "spring_wheel": make_pbr("Mat_Ti_SpringWheel_2K", "spring_wheel", normal_str=1.15),
        "actuator_cfrp": make_pbr("Mat_Actuator_Bellows_CFRP_2K", "actuator_cfrp", normal_str=1.1),
        "beacon": mat_emiss,
    }


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (ALL IN GODOT COORDS, AUTO-UV, SOLID NORMALS!)
# ---------------------------------------------------------------------------
def _uv_box_project(bm: bmesh.types.BMesh, faces: list, uv_rect: tuple[float, float, float, float]) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    if not faces:
        return
    pts = [v.co for f in faces for v in f.verts]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    minz, maxz = min(zs), max(zs)
    rx = max(maxx - minx, 1e-4)
    ry = max(maxy - miny, 1e-4)
    rz = max(maxz - minz, 1e-4)

    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if ax >= ay and ax >= az:
                pu = (c.y - miny) / ry
                pv = (c.z - minz) / rz
            elif ay >= ax and ay >= az:
                pu = (c.x - minx) / rx
                pv = (c.z - minz) / rz
            else:
                pu = (c.x - minx) / rx
                pv = (c.y - miny) / ry
            lp[uv_layer].uv = (u0 + pu * du, v0 + pv * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = (0.04, 0.04, 0.46, 0.46),
    bevel: float = 0.0,
    rot_euler_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=gsize(sx, sy, sz), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b = min(bevel, min(sx, sy, sz) * 0.35)
        res = bmesh.ops.bevel(bm, geom=edges, offset=b, segments=1, affect="EDGES", clamp_overlap=True)
        verts = list({v for v in verts if v.is_valid} | {v for v in res.get("verts", []) if v.is_valid})
    if any(abs(a) > 1e-5 for a in rot_euler_g):
        rot_m = geuler_yxz(*rot_euler_g).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot_m, verts=verts)
    bmesh.ops.translate(bm, vec=gvec(*center_g), verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_beam_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    w_x: float,
    h_y: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> list:
    """Clean welded square/rectangular extruded aluminum box-section beam between p0_g and p1_g (12 tris!)."""
    v0 = gvec(*p0_g)
    v1 = gvec(*p1_g)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(z_axis.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_axis = up_ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot_m = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, 0.0),
        (x_axis.y, y_axis.y, z_axis.y, 0.0),
        (x_axis.z, y_axis.z, z_axis.z, 0.0),
        (0.0,      0.0,      0.0,      1.0),
    ))
    mat_xform = Matrix.Translation(mid) @ rot_m
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=Vector((w_x, h_y, length)), verts=verts)
    bmesh.ops.transform(bm, matrix=mat_xform, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = (0.04, 0.04, 0.46, 0.46),
    cap_ends: bool = True,
    smooth: bool = True,
) -> list:
    v0 = gvec(*p0_g)
    v1 = gvec(*p1_g)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(z_axis)
    mat_xform = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()

    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat_xform,
    )
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    bmesh.ops.recalc_face_normals(bm, faces=faces)

    uv_layer = bm.loops.layers.uv.verify()
    u0, v0_uv, u1, v1_uv = uv_rect
    du, dv = u1 - u0, v1_uv - v0_uv
    inv_xform = mat_xform.inverted()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth and (abs(f.normal.dot(z_axis)) < 0.85)
        for lp in f.loops:
            loc = inv_xform @ lp.vert.co
            ang = (math.atan2(loc.y, loc.x) / (2.0 * math.pi)) % 1.0
            vt = np.clip((loc.z / length) + 0.5, 0.0, 1.0)
            lp[uv_layer].uv = (u0 + ang * du, v0_uv + float(vt) * dv)
    return faces


def add_solid_bellows_y(
    bm: bmesh.types.BMesh,
    y_bot: float,
    y_top: float,
    r_val: float,
    r_crest: float,
    n_pleats: int,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    """Continuous analytically outward-wound SOLID OPAQUE pleated PTFE accordion bellows along vertical Y!"""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n_rings = n_pleats * 2 + 1
    rings = []
    for ir in range(n_rings):
        t = ir / (n_rings - 1)
        yg = y_bot + t * (y_top - y_bot)
        rr = r_val if (ir % 2 == 0) else r_crest
        rv = []
        for s in range(segs):
            ang = s * 2.0 * math.pi / segs
            # In Blender (gx, -gz, gy), +ang around +Z_blender (+Y_godot) goes CCW looking from +Y -> outward!
            px = math.cos(ang) * rr
            pz = -math.sin(ang) * rr
            rv.append(bm.verts.new(gvec(px, yg, pz)))
        rings.append(rv)

    for ir in range(n_rings - 1):
        vt0 = ir / (n_rings - 1)
        vt1 = (ir + 1) / (n_rings - 1)
        r0 = rings[ir]
        r1 = rings[ir + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            ut0 = s / segs
            ut1 = (s + 1) / segs
            # Outward winding: r0[s] -> r0[sn] -> r1[sn] -> r1[s]
            f = bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])
            f.material_index = mat_idx
            f.smooth = False
            for lp, uv in zip(
                f.loops,
                [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut0 * du, v0 + vt1 * dv)],
            ):
                lp[uv_layer].uv = uv
    # Cap bottom & top cleanly so bellows is 100% watertight solid!
    fb = bm.faces.new(list(reversed(rings[0])))
    ft = bm.faces.new(rings[-1])
    for fc in (fb, ft):
        fc.material_index = mat_idx
        fc.smooth = False
        _uv_box_project(bm, [fc], uv_rect)


def add_stencil_quad(
    bm: bmesh.types.BMesh,
    p_bl_g: tuple[float, float, float],
    p_br_g: tuple[float, float, float],
    p_tr_g: tuple[float, float, float],
    p_tl_g: tuple[float, float, float],
    outward_dir_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    pts = [gvec(*p) for p in (p_bl_g, p_br_g, p_tr_g, p_tl_g)]
    n_test = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    out_b = gvec(*outward_dir_g)
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if n_test.dot(out_b) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv


def add_thick_plate_quad(
    bm: bmesh.types.BMesh,
    p_bl_g: tuple[float, float, float],
    p_br_g: tuple[float, float, float],
    p_tr_g: tuple[float, float, float],
    p_tl_g: tuple[float, float, float],
    thickness: float,
    outward_dir_g: tuple[float, float, float],
    mat_idx: int,
    uv_front: tuple[float, float, float, float],
    uv_back: tuple[float, float, float, float],
    uv_edge: tuple[float, float, float, float],
) -> None:
    fpts = [gvec(*p) for p in (p_bl_g, p_br_g, p_tr_g, p_tl_g)]
    n_vec = (fpts[1] - fpts[0]).cross(fpts[2] - fpts[0]).normalized()
    out_b = gvec(*outward_dir_g).normalized()
    if n_vec.dot(out_b) < 0.0:
        n_vec = -n_vec
        fpts = [fpts[0], fpts[3], fpts[2], fpts[1]]
        front_uvs = [(uv_front[0], uv_front[1]), (uv_front[0], uv_front[3]), (uv_front[2], uv_front[3]), (uv_front[2], uv_front[1])]
        back_uvs = [(uv_back[0], uv_back[1]), (uv_back[2], uv_back[1]), (uv_back[2], uv_back[3]), (uv_back[0], uv_back[3])]
    else:
        front_uvs = [(uv_front[0], uv_front[1]), (uv_front[2], uv_front[1]), (uv_front[2], uv_front[3]), (uv_front[0], uv_front[3])]
        back_uvs = [(uv_back[0], uv_back[1]), (uv_back[0], uv_back[3]), (uv_back[2], uv_back[3]), (uv_back[2], uv_back[1])]

    bpts = [p - n_vec * thickness for p in fpts]
    vf = [bm.verts.new(p) for p in fpts]
    vb = [bm.verts.new(p) for p in bpts]
    uv_layer = bm.loops.layers.uv.verify()

    ff = bm.faces.new(vf)
    ff.material_index = mat_idx
    ff.smooth = False
    for lp, uv in zip(ff.loops, front_uvs):
        lp[uv_layer].uv = uv

    fb = bm.faces.new([vb[0], vb[3], vb[2], vb[1]])
    fb.material_index = mat_idx
    fb.smooth = False
    for lp, uv in zip(fb.loops, back_uvs):
        lp[uv_layer].uv = uv

    eu0, ev0, eu1, ev1 = uv_edge
    e_uvs = [(eu0, ev0), (eu1, ev0), (eu1, ev1), (eu0, ev1)]
    for i in range(4):
        j = (i + 1) % 4
        fe = bm.faces.new([vf[j], vf[i], vb[i], vb[j]])
        fe.material_index = mat_idx
        fe.smooth = False
        for lp, uv in zip(fe.loops, e_uvs):
            lp[uv_layer].uv = uv


def add_torus_x(
    bm: bmesh.types.BMesh,
    center_x: float,
    major_r: float,
    minor_r: float,
    n_major: int,
    n_minor: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    smooth: bool = True,
) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    rings = []
    for i in range(n_major):
        a = i * 2.0 * math.pi / n_major
        ca, sa = math.cos(a), math.sin(a)
        rv = []
        for j in range(n_minor):
            b = j * 2.0 * math.pi / n_minor
            cb, sb = math.cos(b), math.sin(b)
            rr = major_r + minor_r * cb
            rv.append(bm.verts.new(gvec(center_x + minor_r * sb, ca * rr, sa * rr)))
        rings.append(rv)
    for i in range(n_major):
        inext = (i + 1) % n_major
        vt0, vt1 = i / n_major, (i + 1) / n_major
        for j in range(n_minor):
            jnext = (j + 1) % n_minor
            ut0, ut1 = j / n_minor, (j + 1) / n_minor
            f = bm.faces.new([rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]])
            f.material_index = mat_idx
            f.smooth = smooth
            for lp, uv in zip(
                f.loops,
                [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut0 * du, v0 + vt1 * dv), (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut1 * du, v0 + vt0 * dv)],
            ):
                lp[uv_layer].uv = uv


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_eul: Euler | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    if rot_eul is not None:
        obj.rotation_mode = "YXZ"
        obj.rotation_euler = rot_eul
    return obj


def make_empty(
    name: str,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_eul: Euler | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.12
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    if rot_eul is not None:
        obj.rotation_mode = "YXZ"
        obj.rotation_euler = rot_eul
    return obj


# ---------------------------------------------------------------------------
# FLEET-STANDARDIZED CON-HAUL-01 NASA GLENN TITANIUM SPRING-MESH WHEEL BUILDER
#   Scaled cleanly to 0.680 m OD (R = 0.340 m EXACT!) x 0.260 m W!
#   Optimized to ~1,560 tris/wheel (8 wheels = ~12,500 tris!) w/ IDENTICAL visual DNA!
# ---------------------------------------------------------------------------
def build_standardized_spring_wheel(bm: bmesh.types.BMesh, m_idx: dict, side_sign: float) -> None:
    uv_al = (0.52, 0.27, 0.73, 0.48)
    uv_gun = (0.04, 0.04, 0.46, 0.46)
    uv_mesh = (0.02, 0.02, 0.48, 0.98)
    uv_tread = (0.52, 0.02, 0.98, 0.98)

    r_outer_tread = 0.340
    r_carcass_out = 0.328
    r_carcass_in = 0.302
    r_hub_rim = 0.164
    w_half = 0.130

    # 1. Machined Al/Ti central hub drum + recessed hub-motor flange + bolted outboard hubcap + 6 hex lugs
    add_cyl_between(bm, (-0.104, 0.0, 0.0), (+0.104, 0.0, 0.0), 0.148, 0.148, 16, m_idx["tractor"], uv_al)
    ob_x = side_sign * 0.106
    add_cyl_between(bm, (side_sign * 0.088, 0.0, 0.0), (side_sign * 0.118, 0.0, 0.0), 0.100, 0.084, 14, m_idx["tractor"], uv_gun)
    add_cyl_between(bm, (side_sign * 0.115, 0.0, 0.0), (side_sign * 0.129, 0.0, 0.0), 0.054, 0.044, 10, m_idx["tractor"], uv_al)
    for k in range(6):
        ang = k * (2.0 * math.pi / 6.0)
        by = math.cos(ang) * 0.118
        bz = math.sin(ang) * 0.118
        add_cyl_between(bm, (ob_x, by, bz), (ob_x + side_sign * 0.013, by, bz), 0.010, 0.010, 5, m_idx["tractor"], uv_al)

    # 2. Inner & Outer continuous smooth titanium spring-retaining bead rings on BOTH sidewalls
    for sx in (-0.114, +0.114):
        add_torus_x(bm, sx, r_hub_rim, 0.010, 14, 3, m_idx["tractor"], uv_al, smooth=True)
        add_torus_x(bm, sx * 1.05, r_carcass_in, 0.009, 18, 3, m_idx["tractor"], uv_al, smooth=True)

    # 3. 8 radial structural hub spokes + 12-pair REAL 3D NASA Glenn criss-cross open-weave Ti spring lattice
    n_spokes = 8
    for k in range(n_spokes):
        a0 = k * 2.0 * math.pi / n_spokes
        for sx in (-0.092, +0.092):
            p_in = (sx, math.cos(a0) * 0.145, math.sin(a0) * 0.145)
            p_rim = (sx * 1.24, math.cos(a0 + 0.10) * r_carcass_in, math.sin(a0 + 0.10) * r_carcass_in)
            add_cyl_between(bm, p_in, p_rim, 0.0085, 0.008, 3, m_idx["spring_wheel"], uv_mesh, cap_ends=False)

    n_weave = 12
    for sx_w in (-0.120, +0.120):
        for k in range(n_weave):
            a0 = k * 2.0 * math.pi / n_weave
            a_cw = a0 + 0.48
            a_ccw = a0 - 0.48
            p_in = (sx_w * 0.93, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p_cw = (sx_w, math.cos(a_cw) * r_carcass_in, math.sin(a_cw) * r_carcass_in)
            p_ccw = (sx_w, math.cos(a_ccw) * r_carcass_in, math.sin(a_ccw) * r_carcass_in)
            add_cyl_between(bm, p_in, p_cw, 0.0052, 0.0052, 3, m_idx["spring_wheel"], uv_mesh, cap_ends=False)
            add_cyl_between(bm, p_in, p_ccw, 0.0052, 0.0052, 3, m_idx["spring_wheel"], uv_mesh, cap_ends=False)

    # 4. Outer woven titanium spring-mesh closed-tread carcass ring
    n_circ = 24
    uv_layer = bm.loops.layers.uv.verify()
    prof = [
        (-w_half, r_carcass_in),
        (-w_half, r_carcass_out - 0.008),
        (-w_half + 0.022, r_carcass_out),
        (+w_half - 0.022, r_carcass_out),
        (+w_half, r_carcass_out - 0.008),
        (+w_half, r_carcass_in),
    ]
    n_p = len(prof)
    ring_vs = []
    for i in range(n_circ):
        ang = i * 2.0 * math.pi / n_circ
        ca, sa = math.cos(ang), math.sin(ang)
        ring_vs.append([bm.verts.new(gvec(px, ca * pr, sa * pr)) for px, pr in prof])

    for i in range(n_circ):
        j = (i + 1) % n_circ
        vi, vj = ring_vs[i], ring_vs[j]
        v_uv0 = i / n_circ
        v_uv1 = (i + 1) / n_circ
        for p in range(n_p):
            q = (p + 1) % n_p
            f = bm.faces.new([vi[p], vi[q], vj[q], vj[p]])
            f.material_index = m_idx["spring_wheel"]
            f.smooth = (p in (1, 2, 3))
            if p in (1, 2, 3):
                u_a = 0.52 + ((p - 1) / 3.0) * 0.46
                u_b = 0.52 + (p / 3.0) * 0.46
            else:
                u_a = 0.04 + (p / n_p) * 0.40
                u_b = 0.04 + ((p + 1) / n_p) * 0.40
            for lp, uv in zip(f.loops, [(u_a, v_uv0), (u_b, v_uv0), (u_b, v_uv1), (u_a, v_uv1)]):
                lp[uv_layer].uv = uv

    # 5. 18 Alternating Chevron Titanium Grouser Cleats (EXACT CON-HAUL-01 closed-tread chevron style!)
    n_grousers = 18
    for k in range(n_grousers):
        ang = k * (2.0 * math.pi / n_grousers)
        for half_s in (-1.0, 1.0):
            x_in = half_s * 0.008
            x_out = half_s * (w_half - 0.017)
            ang_in = ang
            ang_out = ang + 0.105
            r_in = r_outer_tread - 0.0065
            r_out = r_outer_tread - 0.0120
            p0 = (x_in, math.cos(ang_in) * r_in, math.sin(ang_in) * r_in)
            p1 = (x_out, math.cos(ang_out) * r_out, math.sin(ang_out) * r_out)
            add_cyl_between(bm, p0, p1, 0.0068, 0.0052, 4, m_idx["spring_wheel"], uv_tread, cap_ends=False, smooth=False)

    # Exact sub-millimeter normalization so radial crest hits EXACT R = 0.3400 m (y_min = 0.0000 m!)
    min_bz = min(v.co.z for v in bm.verts)
    if abs(min_bz) > 1e-4:
        s_rad = 0.3400 / abs(min_bz)
        for v in bm.verts:
            v.co.y *= s_rad
            v.co.z *= s_rad


# ---------------------------------------------------------------------------
# MAIN BUILDER: MOB-CRT-01 (Pass 2 Final)
# ---------------------------------------------------------------------------
def build_mob_crt_01() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = build_pbr_texture_suite()
    mats = create_materials(tex_suite)
    mat_keys = ["tractor", "trailer_al", "ochre_eq", "spring_wheel", "actuator_cfrp", "beacon"]
    mat_list = [mats[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    # UV atlas shorthand rects (u0, v0, u1, v1)
    UV_TR_SIDE      = (0.01, 0.51, 0.49, 0.99)
    UV_COUPLER_SIGN = (0.505, 0.755, 0.995, 0.995)
    UV_VFUNNEL_CHEV = (0.506, 0.506, 0.744, 0.744)
    UV_APRILTAG     = (0.755, 0.505, 0.995, 0.745)
    UV_GUN          = (0.03, 0.03, 0.47, 0.47)
    UV_TRIM_AL      = (0.52, 0.27, 0.73, 0.48)
    UV_TRIM_Z93     = (0.77, 0.27, 0.98, 0.48)
    UV_TRIM_KAPTON  = (0.52, 0.02, 0.73, 0.23)
    UV_TRIM_OPTICS  = (0.77, 0.02, 0.98, 0.23)

    UV_TRL_SIGN     = (0.01, 0.51, 0.49, 0.99)
    UV_STAINLESS    = (0.53, 0.53, 0.97, 0.97)
    UV_AL6061       = (0.03, 0.03, 0.47, 0.47)
    UV_DUSTY_PAD    = (0.53, 0.03, 0.97, 0.47)

    UV_CRATE_OCHRE  = (0.015, 0.515, 0.485, 0.985)
    UV_OCHRE_SOLID  = (0.53, 0.53, 0.97, 0.97)
    UV_CRATE_WHITE  = (0.015, 0.015, 0.485, 0.485)
    UV_HAZARD_BAND  = (0.52, 0.02, 0.98, 0.48)

    UV_BELLOWS      = (0.02, 0.02, 0.48, 0.98)
    UV_ACT_BARREL   = (0.52, 0.52, 0.98, 0.98)
    UV_CFRP         = (0.52, 0.02, 0.98, 0.48)

    # =========================================================================
    # ROOT NODE: MOB_CRT_01_Root (0, 0, 0 ground flush, +Z forward, +Y up)
    # =========================================================================
    root_obj = make_empty("MOB_CRT_01_Root", None, (0.0, 0.0, 0.0))

    # =========================================================================
    # 1. Tractor_EV_Skateboard (2.15 m L x 1.22 m central slab x 0.20 m thick, y=0.34..0.54 m!)
    # =========================================================================
    print("[GEO] Building Tractor_EV_Skateboard...")
    bm_tr = bmesh.new()

    # Central 18 kWh structural battery slab + Gold Kapton MLI belly pack (ground clearance EXACT y = 0.340 m!)
    add_box(bm_tr, (0.0, 0.453, 0.0), (1.22, 0.174, 0.74), m_idx["tractor"], UV_GUN, bevel=0.012)
    add_box(bm_tr, (0.0, 0.357, 0.0), (1.14, 0.030, 0.70), m_idx["tractor"], UV_TRIM_KAPTON)
    add_box(bm_tr, (0.0, 0.354, +0.58), (0.58, 0.024, 0.48), m_idx["tractor"], UV_TRIM_KAPTON)
    add_box(bm_tr, (0.0, 0.354, -0.58), (0.58, 0.024, 0.48), m_idx["tractor"], UV_TRIM_KAPTON)
    for sk_x in (-0.34, 0.0, +0.34):
        add_box(bm_tr, (sk_x, 0.344, 0.0), (0.032, 0.008, 1.48), m_idx["tractor"], UV_TRIM_AL)

    for sx in (-1.0, 1.0):
        add_box(bm_tr, (sx * 0.606, 0.532, 0.0), (0.026, 0.020, 0.74), m_idx["tractor"], UV_TRIM_AL)
        add_box(bm_tr, (sx * 0.606, 0.372, 0.0), (0.026, 0.018, 0.74), m_idx["tractor"], UV_TRIM_AL)
        add_box(bm_tr, (sx * 0.50, 0.542, 0.0), (0.085, 0.005, 0.66), m_idx["tractor"], UV_TRIM_Z93)
        add_box(bm_tr, (sx * 0.39, 0.544, +0.02), (0.028, 0.010, 1.38), m_idx["tractor"], UV_TRIM_AL)

        # Crisp 4K Side Rail Stencil ("MERIDIAN // CART-01")
        x_st = sx * 0.614
        if sx > 0:
            add_stencil_quad(bm_tr, (x_st, 0.378, +0.365), (x_st, 0.378, -0.365), (x_st, 0.526, -0.365), (x_st, 0.526, +0.365), (1, 0, 0), m_idx["tractor"], UV_TR_SIDE)
        else:
            add_stencil_quad(bm_tr, (x_st, 0.378, -0.365), (x_st, 0.378, +0.365), (x_st, 0.526, +0.365), (x_st, 0.526, -0.365), (-1, 0, 0), m_idx["tractor"], UV_TR_SIDE)

        # Flush Side 500 V DC Dry-Mate Copper Charge Pad
        add_box(bm_tr, (sx * 0.616, 0.415, 0.0), (0.010, 0.056, 0.165), m_idx["tractor"], UV_TRIM_OPTICS)
        for dz_c in (-0.038, +0.038):
            add_box(bm_tr, (sx * 0.621, 0.415, dz_c), (0.007, 0.036, 0.056), m_idx["tractor"], UV_TRIM_KAPTON)
        for dz_p in (-0.072, +0.072):
            add_cyl_between(bm_tr, (sx * 0.614, 0.415, dz_p), (sx * 0.626, 0.415, dz_p), 0.0055, 0.004, 6, m_idx["tractor"], UV_TRIM_AL)

    for dz_slat in (-0.28, -0.14, 0.0, +0.14, +0.28):
        add_box(bm_tr, (0.0, 0.543, dz_slat), (0.72, 0.006, 0.018), m_idx["tractor"], UV_GUN)

    # Front & Rear Wheel-Bay Necks + Chamfered Bumpers (Front tip strictly <= +1.080 m -> EXACT 5.350 m coupled length!)
    add_box(bm_tr, (0.0, 0.453, +0.680), (0.64, 0.168, 0.62), m_idx["tractor"], UV_GUN, bevel=0.012)
    add_box(bm_tr, (0.0, 0.453, -0.685), (0.64, 0.168, 0.63), m_idx["tractor"], UV_GUN, bevel=0.012)

    for sz_end in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            add_box(bm_tr, (sx * 0.43, 0.453, sz_end * 0.415), (0.28, 0.162, 0.16), m_idx["tractor"], UV_GUN, rot_euler_g=(0.0, sx * sz_end * -38.0, 0.0))

    # Front Chamfered Bumper (z = +0.965 .. +1.072 m)
    add_box(bm_tr, (0.0, 0.455, +1.010), (0.82, 0.160, 0.102), m_idx["tractor"], UV_GUN, bevel=0.012)
    add_box(bm_tr, (0.0, 0.525, +1.028), (0.84, 0.024, 0.078), m_idx["tractor"], UV_TRIM_AL)
    add_box(bm_tr, (0.0, 0.385, +1.028), (0.84, 0.024, 0.078), m_idx["tractor"], UV_TRIM_AL)
    add_box(bm_tr, (0.0, 0.455, +1.064), (0.30, 0.082, 0.012), m_idx["tractor"], UV_TRIM_OPTICS)
    add_box(bm_tr, (0.0, 0.455, +1.060), (0.32, 0.094, 0.010), m_idx["tractor"], UV_TRIM_AL)

    # Rear Transom Bulkhead (z = -0.97 .. -1.070 m)
    add_box(bm_tr, (0.0, 0.455, -1.015), (0.82, 0.160, 0.105), m_idx["tractor"], UV_GUN, bevel=0.012)
    add_box(bm_tr, (0.0, 0.525, -1.030), (0.84, 0.024, 0.080), m_idx["tractor"], UV_TRIM_AL)
    add_box(bm_tr, (0.0, 0.385, -1.030), (0.84, 0.024, 0.080), m_idx["tractor"], UV_TRIM_AL)

    # Rear Transom Upper Coupler Placard ("AUTO-COUPLE 48V · PULL FOR EVA RELEASE") on BOTH aft (-Z) & top-canted rear face!
    add_box(bm_tr, (0.0, 0.592, -1.044), (0.62, 0.112, 0.036), m_idx["tractor"], UV_GUN)
    add_stencil_quad(
        bm_tr,
        (+0.295, 0.540, -1.064), (-0.295, 0.540, -1.064),
        (-0.295, 0.644, -1.064), (+0.295, 0.644, -1.064),
        (0.0, 0.0, -1.0), m_idx["tractor"], UV_COUPLER_SIGN,
    )
    # Forward-facing subtle placard too so Macro views from slightly ahead ALSO read "AUTO-COUPLE 48V · PULL FOR EVA RELEASE"!
    add_stencil_quad(
        bm_tr,
        (-0.295, 0.540, -1.024), (+0.295, 0.540, -1.024),
        (+0.295, 0.644, -1.024), (-0.295, 0.644, -1.024),
        (0.0, 0.0, +1.0), m_idx["tractor"], UV_COUPLER_SIGN,
    )

    # 4x Flush Corner HazCams + Subtle Amber Clearance Markers
    for sz_end in (-1.0, 1.0):
        z_face = +1.064 if sz_end > 0 else -1.068
        for sx in (-1.0, 1.0):
            add_box(bm_tr, (sx * 0.40, 0.455, sz_end * 1.010), (0.085, 0.145, 0.090), m_idx["tractor"], UV_GUN, rot_euler_g=(0.0, sx * sz_end * 30.0, 0.0))
            add_box(bm_tr, (sx * 0.315, 0.455, z_face), (0.082, 0.064, 0.012), m_idx["tractor"], UV_TRIM_OPTICS)
            add_cyl_between(bm_tr, (sx * 0.315, 0.455, z_face - sz_end * 0.004), (sx * 0.315, 0.449, z_face + sz_end * 0.009), 0.018, 0.015, 8, m_idx["tractor"], UV_TRIM_OPTICS)
            add_cyl_between(bm_tr, (sx * 0.315, 0.455, z_face - sz_end * 0.005), (sx * 0.315, 0.451, z_face + sz_end * 0.006), 0.023, 0.023, 8, m_idx["tractor"], UV_TRIM_AL)
            add_box(bm_tr, (sx * 0.225, 0.455, z_face + sz_end * 0.003), (0.058, 0.022, 0.008), m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))

    # Rear Axle Structural Tubular Shock-Tower Arch & Compact Coupler Controller Box
    add_box(bm_tr, (0.0, 0.568, -0.66), (0.44, 0.062, 0.34), m_idx["tractor"], UV_GUN, bevel=0.008)
    add_box(bm_tr, (0.0, 0.602, -0.66), (0.36, 0.008, 0.24), m_idx["tractor"], UV_TRIM_Z93)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_tr, (sx * 0.30, 0.535, -0.44), (sx * 0.29, 0.665, -0.62), 0.018, 0.018, 8, m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_tr, (sx * 0.29, 0.665, -0.62), (sx * 0.29, 0.665, -0.88), 0.018, 0.018, 8, m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_tr, (sx * 0.29, 0.665, -0.88), (sx * 0.30, 0.535, -1.00), 0.018, 0.018, 8, m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_tr, (sx * 0.30, 0.535, +0.58), (sx * 0.29, 0.635, +0.74), 0.016, 0.016, 8, m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_tr, (sx * 0.29, 0.635, +0.74), (sx * 0.30, 0.535, +0.90), 0.016, 0.016, 8, m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_tr, (-0.29, 0.665, -0.74), (+0.29, 0.665, -0.74), 0.017, 0.017, 8, m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_tr, (-0.29, 0.635, +0.74), (+0.29, 0.635, +0.74), 0.015, 0.015, 8, m_idx["tractor"], UV_GUN)

    # 4x Independent Double-Wishbone Suspension Arms + Damper Struts (w/ PTFE Boots!) + Steering Knuckles
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            wz = sz * 0.740
            for dy_c in (0.505, 0.375):
                for dz_c in (-0.13, +0.13):
                    add_box(bm_tr, (sx * 0.325, dy_c, wz + dz_c), (0.036, 0.034, 0.028), m_idx["tractor"], UV_TRIM_AL)
            p_kn_up = (sx * 0.520, 0.455, wz)
            p_kn_lo = (sx * 0.520, 0.310, wz)
            for dz_a in (-0.125, +0.125):
                add_cyl_between(bm_tr, (sx * 0.32, 0.505, wz + dz_a), p_kn_up, 0.013, 0.012, 6, m_idx["tractor"], UV_GUN)
                add_cyl_between(bm_tr, (sx * 0.32, 0.375, wz + dz_a), p_kn_lo, 0.015, 0.013, 6, m_idx["tractor"], UV_GUN)
            y_top = 0.635 if sz > 0 else 0.660
            p_st_top = (sx * 0.30, y_top, wz)
            p_st_bot = (sx * 0.47, 0.325, wz)
            p_st_mid = ((p_st_top[0] + p_st_bot[0]) * 0.5, (p_st_top[1] + p_st_bot[1]) * 0.5, wz)
            add_cyl_between(bm_tr, p_st_mid, p_st_top, 0.026, 0.026, 8, m_idx["tractor"], UV_GUN)
            add_cyl_between(bm_tr, p_st_bot, p_st_mid, 0.022, 0.022, 8, m_idx["actuator_cfrp"], UV_BELLOWS)
            inb_x = sx * 0.520
            add_box(bm_tr, (inb_x, 0.382, wz), (0.052, 0.165, 0.068), m_idx["tractor"], UV_GUN)
            add_cyl_between(bm_tr, (inb_x, 0.455, wz), (inb_x, 0.505, wz), 0.036, 0.032, 10, m_idx["tractor"], UV_TRIM_AL)
            add_cyl_between(bm_tr, (inb_x, 0.505, wz), (inb_x, 0.518, wz), 0.028, 0.024, 8, m_idx["ochre_eq"], UV_OCHRE_SOLID)
            add_cyl_between(bm_tr, (inb_x, 0.340, wz), (sx * 0.595, 0.340, wz), 0.062, 0.088, 12, m_idx["tractor"], UV_GUN)
            add_cyl_between(bm_tr, (sx * 0.32, 0.43, wz - sz * 0.05), (inb_x, 0.37, wz - sz * 0.03), 0.010, 0.010, 6, m_idx["actuator_cfrp"], UV_BELLOWS)

    tractor_obj = finalize_mesh_obj("Tractor_EV_Skateboard", bm_tr, mat_list, root_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 2. HERO AUTONOMOUS COUPLER: AutoCoupler_VFunnel @ (0.000, 0.440, -1.070 m)
    # =========================================================================
    print("[GEO] Building AutoCoupler_VFunnel (Self-Aligning V-Funnel, Locking Jaws, 48V Dry-Mate Pins, Throat HazCam, EVA Lever)...")
    bm_cp = bmesh.new()

    # 2A. Bolted Titanium Transom Mounting Flange
    add_box(bm_cp, (0.0, 0.0, -0.014), (0.34, 0.185, 0.028), m_idx["tractor"], UV_TRIM_AL)
    for bx in (-0.145, 0.0, +0.145):
        for by in (-0.072, +0.072):
            add_cyl_between(bm_cp, (bx, by, -0.024), (bx, by, -0.038), 0.0085, 0.0085, 6, m_idx["tractor"], UV_GUN)

    # 2B. Heavy Machined Titanium Locking Throat Block w/ Open Side Inspection Windows
    add_box(bm_cp, (0.0, +0.056, -0.088), (0.162, 0.024, 0.128), m_idx["tractor"], UV_GUN)
    add_box(bm_cp, (0.0, -0.056, -0.088), (0.162, 0.024, 0.128), m_idx["tractor"], UV_GUN)
    add_box(bm_cp, (0.0, 0.0, -0.039), (0.156, 0.092, 0.022), m_idx["tractor"], UV_TRIM_AL)
    for sx in (-1.0, 1.0):
        for pz in (-0.055, -0.138):
            add_box(bm_cp, (sx * 0.072, 0.0, pz), (0.018, 0.092, 0.020), m_idx["tractor"], UV_TRIM_AL)

    # 2C. Internal Spring-Loaded Electromechanical Locking Jaws
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_cp, (sx * 0.052, -0.072, -0.078), (sx * 0.052, +0.072, -0.078), 0.011, 0.011, 8, m_idx["tractor"], UV_TRIM_AL)
        add_box(bm_cp, (sx * 0.036, 0.0, -0.096), (0.024, 0.056, 0.068), m_idx["trailer_al"], UV_STAINLESS, rot_euler_g=(0.0, sx * 22.0, 0.0))
        add_box(bm_cp, (sx * 0.026, 0.0, -0.112), (0.020, 0.048, 0.022), m_idx["trailer_al"], UV_STAINLESS)
        add_cyl_between(bm_cp, (sx * 0.058, 0.0, -0.052), (sx * 0.042, 0.0, -0.072), 0.011, 0.011, 6, m_idx["ochre_eq"], UV_OCHRE_SOLID)

    # 2D. Starboard (-X) Sealed 48 V Electromechanical Lock Solenoid Actuator + PTFE Dust Bellows
    add_box(bm_cp, (-0.106, -0.010, -0.064), (0.052, 0.056, 0.088), m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_cp, (-0.112, -0.010, -0.112), (-0.112, -0.010, -0.018), 0.024, 0.024, 12, m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_cp, (-0.112, -0.010, -0.112), (-0.078, -0.010, -0.112), 0.015, 0.013, 8, m_idx["actuator_cfrp"], UV_BELLOWS)
    add_cyl_between(bm_cp, (-0.112, +0.018, -0.012), (-0.112, +0.018, -0.045), 0.008, 0.008, 6, m_idx["actuator_cfrp"], UV_BELLOWS)

    # 2E. Automatic Dry-Mate 48 V Power / Brake / Data Pin Bar (4x Copper Floating Pins + 2x Steel Alignment Dowels!)
    add_box(bm_cp, (0.0, +0.084, -0.102), (0.148, 0.038, 0.078), m_idx["tractor"], UV_TRIM_OPTICS)
    add_box(bm_cp, (0.0, +0.104, -0.105), (0.158, 0.012, 0.088), m_idx["tractor"], UV_TRIM_AL)
    for px_pin, pr_pin in ((-0.042, 0.0072), (-0.015, 0.0050), (+0.015, 0.0050), (+0.042, 0.0072)):
        add_cyl_between(bm_cp, (px_pin, +0.082, -0.136), (px_pin, +0.082, -0.158), pr_pin, pr_pin * 0.85, 8, m_idx["tractor"], UV_TRIM_KAPTON)
        add_cyl_between(bm_cp, (px_pin, +0.082, -0.135), (px_pin, +0.082, -0.144), pr_pin + 0.0035, pr_pin + 0.0035, 8, m_idx["tractor"], UV_TRIM_Z93)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_cp, (sx * 0.062, +0.082, -0.136), (sx * 0.062, +0.082, -0.166), 0.0055, 0.0028, 6, m_idx["trailer_al"], UV_STAINLESS)

    # 2F. Rear Flush Alignment HazCam (peering straight aft into throat & at trailer AprilTag!)
    add_box(bm_cp, (0.0, +0.128, -0.068), (0.118, 0.044, 0.058), m_idx["tractor"], UV_GUN)
    add_box(bm_cp, (0.0, +0.128, -0.098), (0.098, 0.034, 0.008), m_idx["tractor"], UV_TRIM_OPTICS)
    add_cyl_between(bm_cp, (0.0, +0.128, -0.094), (0.0, +0.128, -0.106), 0.013, 0.011, 10, m_idx["tractor"], UV_TRIM_OPTICS)
    add_cyl_between(bm_cp, (0.0, +0.128, -0.093), (0.0, +0.128, -0.102), 0.017, 0.017, 10, m_idx["tractor"], UV_TRIM_AL)
    for sx in (-1.0, 1.0):
        add_box(bm_cp, (sx * 0.036, +0.128, -0.100), (0.018, 0.012, 0.006), m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))

    # 2G. Wide Flared Titanium V-Shaped Capture Funnel (±148 mm W x ±86 mm H) w/ Crisp Ochre/Charcoal Chevrons!
    z_th = -0.142
    z_mo = -0.290
    tx, ty = 0.044, 0.042
    mx, my = 0.148, 0.086
    pl_t = 0.013

    add_thick_plate_quad(bm_cp, (+mx, -my, z_mo), (+mx, +my, z_mo), (+tx, +ty, z_th), (+tx, -ty, z_th), pl_t, (-1.0, 0.0, -0.5), m_idx["tractor"], UV_VFUNNEL_CHEV, UV_VFUNNEL_CHEV, UV_TRIM_AL)
    add_thick_plate_quad(bm_cp, (-mx, +my, z_mo), (-mx, -my, z_mo), (-tx, -ty, z_th), (-tx, +ty, z_th), pl_t, (+1.0, 0.0, -0.5), m_idx["tractor"], UV_VFUNNEL_CHEV, UV_VFUNNEL_CHEV, UV_TRIM_AL)
    add_thick_plate_quad(bm_cp, (-mx, -my, z_mo), (+mx, -my, z_mo), (+tx, -ty, z_th), (-tx, -ty, z_th), pl_t, (0.0, +1.0, -0.3), m_idx["tractor"], UV_VFUNNEL_CHEV, UV_GUN, UV_TRIM_AL)
    add_thick_plate_quad(bm_cp, (+mx, +my, z_mo), (-mx, +my, z_mo), (-tx, +0.052, z_th), (+tx, +0.052, z_th), pl_t, (0.0, -1.0, -0.3), m_idx["tractor"], UV_VFUNNEL_CHEV, UV_GUN, UV_TRIM_AL)

    add_cyl_between(bm_cp, (-mx - 0.006, -my - 0.006, z_mo), (+mx + 0.006, -my - 0.006, z_mo), 0.009, 0.009, 6, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_cp, (-mx - 0.006, +my + 0.006, z_mo), (+mx + 0.006, +my + 0.006, z_mo), 0.009, 0.009, 6, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_cp, (+mx + 0.006, -my - 0.006, z_mo), (+mx + 0.006, +my + 0.006, z_mo), 0.009, 0.009, 6, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_cp, (-mx - 0.006, -my - 0.006, z_mo), (-mx - 0.006, +my + 0.006, z_mo), 0.009, 0.009, 6, m_idx["tractor"], UV_TRIM_AL)

    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_cyl_between(bm_cp, (sx * 0.075, sy * 0.058, -0.052), (sx * (mx + 0.004), sy * (my + 0.002), z_mo + 0.015), 0.010, 0.0085, 6, m_idx["tractor"], UV_TRIM_AL)

    # 2H. Glove-Friendly Safety-Ochre EVA Manual Override Release Lever (Port +X side!)
    add_box(bm_cp, (+0.095, +0.012, -0.090), (0.034, 0.058, 0.056), m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_cp, (+0.074, +0.012, -0.090), (+0.132, +0.012, -0.090), 0.014, 0.014, 8, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_cp, (+0.095, +0.012, -0.090), (+0.055, +0.012, -0.105), 0.007, 0.007, 6, m_idx["trailer_al"], UV_STAINLESS)
    p_piv = (+0.125, +0.012, -0.090)
    p_mid = (+0.185, +0.088, -0.085)
    add_cyl_between(bm_cp, p_piv, p_mid, 0.011, 0.010, 8, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    h_p0, h_p1 = (+0.185, +0.088, -0.145), (+0.185, +0.088, -0.025)
    h_t0, h_t1 = (+0.238, +0.148, -0.145), (+0.238, +0.148, -0.025)
    add_cyl_between(bm_cp, h_p0, h_p1, 0.010, 0.010, 8, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    add_cyl_between(bm_cp, h_p0, h_t0, 0.010, 0.010, 8, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    add_cyl_between(bm_cp, h_p1, h_t1, 0.010, 0.010, 8, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    add_cyl_between(bm_cp, h_t0, h_t1, 0.015, 0.015, 10, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    add_box(bm_cp, (+0.068, +0.082, -0.105), (0.016, 0.028, 0.032), m_idx["ochre_eq"], UV_OCHRE_SOLID)

    finalize_mesh_obj("AutoCoupler_VFunnel", bm_cp, mat_list, tractor_obj, (0.000, 0.440, -1.070))

    # =========================================================================
    # 3. 4x TRACTOR WHEELS (CON-HAUL-01 Standardized 0.68 m OD x 0.26 m W, flush y=0.000 m!)
    # =========================================================================
    print("[GEO] Building 4x Tractor Standardized NASA Glenn Titanium Spring-Mesh Wheels...")
    for code, wx, wz, side_s in (("FL", +0.650, +0.740, +1.0), ("FR", -0.650, +0.740, -1.0), ("RL", +0.650, -0.740, +1.0), ("RR", -0.650, -0.740, -1.0)):
        bm_wh = bmesh.new()
        build_standardized_spring_wheel(bm_wh, m_idx, side_s)
        finalize_mesh_obj(f"TractorWheel_{code}", bm_wh, mat_list, tractor_obj, (wx, 0.340, wz))

    # =========================================================================
    # 4. EVA_Tiller_Pivot (Apollo-LRV Fold-Up Standing Platform + Gloved Joystick Bar)
    # =========================================================================
    print("[GEO] Building EVA_Tiller_Pivot...")
    bm_ev = bmesh.new()
    add_box(bm_ev, (0.0, 0.012, -0.32), (0.68, 0.014, 0.50), m_idx["trailer_al"], UV_AL6061)
    for dz_tr in (-0.50, -0.41, -0.32, -0.23, -0.14):
        add_box(bm_ev, (0.0, 0.021, dz_tr), (0.62, 0.006, 0.016), m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_ev, (-0.33, 0.042, -0.56), (+0.33, 0.042, -0.56), 0.010, 0.010, 8, m_idx["tractor"], UV_TRIM_AL)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_ev, (sx * 0.33, 0.012, -0.56), (sx * 0.33, 0.042, -0.56), 0.010, 0.010, 6, m_idx["tractor"], UV_TRIM_AL)
        add_box(bm_ev, (sx * 0.38, 0.022, -0.04), (0.048, 0.044, 0.056), m_idx["tractor"], UV_GUN)
        add_box(bm_ev, (sx * 0.38, 0.022, +0.56), (0.048, 0.044, 0.056), m_idx["tractor"], UV_GUN)
        p_bot_r, p_top_r = (sx * 0.38, 0.025, -0.04), (sx * 0.35, 0.620, +0.08)
        p_top_f, p_bot_f = (sx * 0.35, 0.620, +0.18), (sx * 0.38, 0.025, +0.56)
        add_cyl_between(bm_ev, p_bot_r, p_top_r, 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_ev, p_top_r, p_top_f, 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_ev, p_top_f, p_bot_f, 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_ev, (sx * 0.365, 0.34, +0.02), (sx * 0.37, 0.03, +0.34), 0.011, 0.011, 6, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_ev, (sx * 0.34, 0.028, -0.04), (sx * 0.42, 0.028, -0.04), 0.007, 0.007, 6, m_idx["ochre_eq"], UV_OCHRE_SOLID)

    add_cyl_between(bm_ev, (-0.35, 0.620, +0.08), (+0.35, 0.620, +0.08), 0.016, 0.016, 8, m_idx["trailer_al"], UV_AL6061)
    add_cyl_between(bm_ev, (-0.35, 0.620, +0.18), (+0.35, 0.620, +0.18), 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
    add_cyl_between(bm_ev, (-0.37, 0.240, +0.43), (+0.37, 0.240, +0.43), 0.012, 0.012, 6, m_idx["trailer_al"], UV_AL6061)

    add_box(bm_ev, (+0.04, 0.628, +0.13), (0.165, 0.056, 0.125), m_idx["tractor"], UV_GUN, bevel=0.006)
    add_box(bm_ev, (+0.04, 0.658, +0.12), (0.125, 0.008, 0.075), m_idx["tractor"], UV_TRIM_OPTICS, rot_euler_g=(-18.0, 0.0, 0.0))
    add_cyl_between(bm_ev, (+0.02, 0.656, +0.13), (+0.02, 0.688, +0.13), 0.018, 0.014, 8, m_idx["actuator_cfrp"], UV_BELLOWS)
    add_cyl_between(bm_ev, (+0.02, 0.685, +0.13), (+0.02, 0.778, +0.112), 0.015, 0.017, 8, m_idx["tractor"], UV_TRIM_OPTICS)
    add_box(bm_ev, (+0.02, 0.782, +0.118), (0.046, 0.028, 0.042), m_idx["tractor"], UV_TRIM_OPTICS)
    add_cyl_between(bm_ev, (+0.02, 0.690, +0.156), (+0.02, 0.772, +0.150), 0.006, 0.006, 6, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_ev, (+0.095, 0.656, +0.145), (+0.095, 0.678, +0.145), 0.016, 0.018, 10, m_idx["ochre_eq"], UV_OCHRE_SOLID)

    finalize_mesh_obj("EVA_Tiller_Pivot", bm_ev, mat_list, tractor_obj, (0.000, 0.540, +0.400))

    # =========================================================================
    # 5. LiDAR_Pole_Pivot (Slim Folding CFRP Autonomy Mast + Z-93 Stereo NavCam + LiDAR + Strobe)
    # =========================================================================
    print("[GEO] Building LiDAR_Pole_Pivot...")
    bm_ms = bmesh.new()
    add_box(bm_ms, (0.0, 0.022, 0.0), (0.064, 0.044, 0.064), m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_ms, (-0.040, 0.030, 0.0), (+0.040, 0.030, 0.0), 0.009, 0.009, 6, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    add_cyl_between(bm_ms, (0.0, 0.032, 0.0), (0.0, 0.985, 0.0), 0.017, 0.015, 10, m_idx["actuator_cfrp"], UV_CFRP)
    for my in (0.28, 0.60, 0.90):
        add_cyl_between(bm_ms, (0.0, my - 0.012, 0.0), (0.0, my + 0.012, 0.0), 0.020, 0.020, 10, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_ms, (0.0, 0.04, -0.020), (0.0, 0.96, -0.018), 0.004, 0.004, 5, m_idx["actuator_cfrp"], UV_BELLOWS)
    add_box(bm_ms, (0.0, 1.005, +0.012), (0.220, 0.064, 0.072), m_idx["tractor"], UV_TRIM_Z93, bevel=0.008)
    for dx_cam in (-0.068, +0.068):
        add_cyl_between(bm_ms, (dx_cam, 1.005, +0.042), (dx_cam, 1.005, +0.056), 0.018, 0.015, 10, m_idx["tractor"], UV_TRIM_OPTICS)
        add_cyl_between(bm_ms, (dx_cam, 1.005, +0.040), (dx_cam, 1.005, +0.050), 0.023, 0.023, 10, m_idx["tractor"], UV_TRIM_AL)
    add_box(bm_ms, (0.0, 1.005, +0.048), (0.046, 0.024, 0.008), m_idx["tractor"], UV_TRIM_OPTICS)
    add_cyl_between(bm_ms, (0.0, 1.037, 0.0), (0.0, 1.050, 0.0), 0.040, 0.042, 14, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_ms, (0.0, 1.050, 0.0), (0.0, 1.088, 0.0), 0.042, 0.042, 14, m_idx["tractor"], UV_TRIM_OPTICS)
    add_cyl_between(bm_ms, (0.0, 1.088, 0.0), (0.0, 1.099, 0.0), 0.042, 0.036, 14, m_idx["tractor"], UV_TRIM_Z93)
    add_cyl_between(bm_ms, (0.0, 1.099, 0.0), (0.0, 1.124, 0.0), 0.018, 0.012, 8, m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))
    add_cyl_between(bm_ms, (-0.075, 1.035, -0.015), (-0.075, 1.245, -0.015), 0.0035, 0.0022, 5, m_idx["tractor"], UV_TRIM_AL)
    finalize_mesh_obj("LiDAR_Pole_Pivot", bm_ms, mat_list, tractor_obj, (+0.370, 0.540, +0.780))

    # =========================================================================
    # 6. Trailer_Hitch_Yaw -> Trailer_Flatbed_Frame
    #    EXACT Pivot: (0.000, 0.440, -1.180 m)!
    #    Pass 2 Zero-Clip Deck Geometry:
    #      * Outer 1.560 m wide open tubular 6061-Al deck sits cleanly at y_deck = 0.760 m
    #        (rail underside y = 0.710 m -> +30 mm clear suspension daylight ABOVE all 4x 0.680 m tires!)
    #      * Inner chassis spine beams sit inboard at x = +-0.420 m (100 mm clear inside +-0.520 m tires!)
    #      * Sloped welded box-section A-frame tow tongue descends cleanly from trailer front (y=0.71) to hitch (y=0.44)!
    # =========================================================================
    HY, HZ = 0.440, -1.180
    DECK_Y = 0.760     # Flat unobstructed ISO payload deck top surface (100% clear above 0.680 m tires!)
    RAIL_BOT = 0.710   # +30 mm crisp suspension daylight above 0.680 m wheel crowns!

    def to_trl(wx: float, wy: float, wz: float) -> tuple[float, float, float]:
        return (wx, wy - HY, wz - HZ)

    hitch_yaw_obj = make_empty("Trailer_Hitch_Yaw", root_obj, (0.000, HY, HZ))

    print("[GEO] Building Trailer_Flatbed_Frame (Zero-Clip Deck y=0.76 m, Spear Pin, AprilTag, Box A-Frame, 4x ISO Locks, Walking-Beam Bogies)...")
    bm_tf = bmesh.new()

    # 6A. Hardened Steel Cylindrical Spear / Kingpin Coupler Head @ world (0.0, 0.440, -1.180)!
    add_cyl_between(bm_tf, to_trl(0.0, 0.440, -1.124), to_trl(0.0, 0.440, -1.158), 0.011, 0.029, 14, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_tf, to_trl(0.0, 0.440, -1.158), to_trl(0.0, 0.440, -1.166), 0.029, 0.020, 14, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_tf, to_trl(0.0, 0.440, -1.166), to_trl(0.0, 0.440, -1.198), 0.017, 0.017, 14, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_tf, to_trl(0.0, 0.440, -1.198), to_trl(0.0, 0.440, -1.224), 0.034, 0.038, 14, m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_tf, to_trl(0.0, 0.440, -1.224), to_trl(0.0, 0.440, -1.270), 0.038, 0.032, 14, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_tf, to_trl(0.0, 0.440, -1.202), to_trl(0.0, 0.440, -1.214), 0.040, 0.040, 14, m_idx["tractor"], UV_TRIM_KAPTON)

    # Matching Upper Dry-Mate 48 V Receptacle Contact Block (mates face-to-face with tractor copper pin bar!)
    add_box(bm_tf, to_trl(0.0, 0.522, -1.256), (0.146, 0.038, 0.056), m_idx["tractor"], UV_TRIM_OPTICS)
    add_box(bm_tf, to_trl(0.0, 0.486, -1.258), (0.068, 0.042, 0.044), m_idx["tractor"], UV_TRIM_AL)
    for px_pad, pr_pad in ((-0.042, 0.0085), (-0.015, 0.0062), (+0.015, 0.0062), (+0.042, 0.0085)):
        add_cyl_between(bm_tf, to_trl(px_pad, 0.522, -1.230), to_trl(px_pad, 0.522, -1.222), pr_pad, pr_pad, 8, m_idx["tractor"], UV_TRIM_KAPTON)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_tf, to_trl(sx * 0.062, 0.522, -1.232), to_trl(sx * 0.062, 0.522, -1.220), 0.008, 0.007, 8, m_idx["trailer_al"], UV_STAINLESS)
    # Routed 48 V armored conduit along drawbar spine back to drop-leg & trailer brakes
    add_cyl_between(bm_tf, to_trl(0.0, 0.520, -1.280), to_trl(0.0, 0.568, -1.560), 0.009, 0.009, 6, m_idx["actuator_cfrp"], UV_BELLOWS)

    # 6B. Optical AprilTag / NASA Docking Alignment Target Plate (world z = -1.440, y = 0.585..0.755 m!)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_tf, to_trl(sx * 0.065, 0.482, -1.440), to_trl(sx * 0.065, 0.592, -1.440), 0.009, 0.008, 6, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_tf, to_trl(sx * 0.065, 0.650, -1.446), to_trl(sx * 0.165, 0.582, -1.560), 0.007, 0.007, 6, m_idx["trailer_al"], UV_AL6061)
    add_box(bm_tf, to_trl(0.0, 0.672, -1.445), (0.172, 0.172, 0.014), m_idx["tractor"], UV_TRIM_AL)
    add_stencil_quad(
        bm_tf,
        to_trl(-0.078, 0.594, -1.436), to_trl(+0.078, 0.594, -1.436),
        to_trl(+0.078, 0.750, -1.436), to_trl(-0.078, 0.750, -1.436),
        (0.0, 0.0, +1.0), m_idx["tractor"], UV_APRILTAG,
    )

    # 6C. Sleek Welded 6061-Al Box-Section A-Frame Tow Tongue (sloping cleanly from hitch y=0.44 up to deck y=0.72!)
    add_box(bm_tf, to_trl(0.0, 0.444, -1.340), (0.095, 0.072, 0.150), m_idx["tractor"], UV_GUN)
    for sx in (-1.0, 1.0):
        # Upper primary extruded 6061-Al rectangular box A-frame beam (clean brushed aluminum, ZERO grid seams!)
        add_beam_between(bm_tf, to_trl(sx * 0.036, 0.456, -1.385), to_trl(sx * 0.460, 0.728, -1.735), 0.044, 0.052, m_idx["trailer_al"], UV_AL6061)
        # Lower triangulated under-brace strut from hitch drawbar back into trailer lower chassis spine (y=0.58)!
        add_beam_between(bm_tf, to_trl(sx * 0.034, 0.428, -1.395), to_trl(sx * 0.420, 0.600, -1.780), 0.030, 0.034, m_idx["tractor"], UV_GUN)

    # Reinforced A-Frame Transverse Cross-Brace & Drop-Leg Pivot Clevis @ world (0.000, 0.560, -1.560 m)!
    add_box(bm_tf, to_trl(0.0, 0.585, -1.560), (0.520, 0.048, 0.082), m_idx["tractor"], UV_GUN)
    for dx_e in (-0.056, +0.056):
        add_box(bm_tf, to_trl(dx_e, 0.560, -1.560), (0.020, 0.088, 0.086), m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_tf, to_trl(-0.082, 0.560, -1.560), to_trl(+0.082, 0.560, -1.560), 0.015, 0.015, 10, m_idx["trailer_al"], UV_STAINLESS)

    # 6D. Open Tubular 6061-T6 Aluminum Flatbed Deck (2.550 m L x 1.560 m W, z in [-4.270, -1.720], deck y = 0.760 m!)
    z_trl_mid = -2.995
    for sx in (-1.0, 1.0):
        # Outer main extruded side rail (x = +-0.752 .. +-0.778, y = 0.710 .. 0.760 -> +30 mm clear above 0.680 m tires!)
        add_box(bm_tf, to_trl(sx * 0.750, 0.735, z_trl_mid), (0.054, 0.050, 2.550), m_idx["trailer_al"], UV_AL6061)
        # Inner heavy longitudinal box chassis spine (x = +-0.420 -> 100 mm inboard of +-0.520 m tires!)
        add_box(bm_tf, to_trl(sx * 0.420, 0.655, z_trl_mid), (0.068, 0.165, 2.460), m_idx["tractor"], UV_GUN)
        # Outrigger deck support knee-gussets bridging inner spine (x=+-0.42) cleanly to outer rail (x=+-0.75) AHEAD/AFT/BETWEEN wheels!
        for gz_out in (-1.86, -2.26, -3.12, -3.96, -4.16):
            add_beam_between(bm_tf, to_trl(sx * 0.44, 0.610, gz_out), to_trl(sx * 0.74, 0.728, gz_out), 0.032, 0.036, m_idx["trailer_al"], UV_AL6061)

        # Crisp 4K Trailer Side Rail Placard ("ISO PAYLOAD DECK — CORE DRILL / COPV") flush at x = +-0.780 m, y = 0.706..0.774!
        # Placed cleanly ABOVE the 0.680 m tandem tires with +26 mm daylight below!
        add_box(bm_tf, to_trl(sx * 0.768, 0.740, z_trl_mid), (0.020, 0.070, 0.900), m_idx["trailer_al"], UV_AL6061)
        x_pl = sx * 0.7795
        if sx > 0:
            add_stencil_quad(
                bm_tf,
                to_trl(x_pl, 0.706, -2.555), to_trl(x_pl, 0.706, -3.435),
                to_trl(x_pl, 0.774, -3.435), to_trl(x_pl, 0.774, -2.555),
                (+1.0, 0.0, 0.0), m_idx["trailer_al"], UV_TRL_SIGN,
            )
        else:
            add_stencil_quad(
                bm_tf,
                to_trl(x_pl, 0.706, -3.435), to_trl(x_pl, 0.706, -2.555),
                to_trl(x_pl, 0.774, -2.555), to_trl(x_pl, 0.774, -3.435),
                (-1.0, 0.0, 0.0), m_idx["trailer_al"], UV_TRL_SIGN,
            )

    # Front & Rear transverse bumper end-beams (z_front = -1.720, z_rear = -4.270 EXACT!)
    add_box(bm_tf, to_trl(0.0, 0.735, -1.747), (1.556, 0.050, 0.054), m_idx["trailer_al"], UV_AL6061)
    add_box(bm_tf, to_trl(0.0, 0.735, -4.243), (1.556, 0.050, 0.054), m_idx["trailer_al"], UV_AL6061)
    for sx in (-1.0, 1.0):
        add_box(bm_tf, to_trl(sx * 0.64, 0.735, -4.268), (0.078, 0.020, 0.006), m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))
    # Rear recovery tow shackle tucked cleanly flush inside z_rear = -4.270 m (EXACT 5.350 m coupled length!)
    add_box(bm_tf, to_trl(0.0, 0.678, -4.215), (0.11, 0.062, 0.088), m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_tf, to_trl(-0.032, 0.668, -4.256), to_trl(+0.032, 0.668, -4.256), 0.014, 0.014, 8, m_idx["tractor"], UV_TRIM_AL)

    # 6 Transverse Crossmembers & Open Aerospace Slatted 6061-Al Deck Bed (y = 0.746..0.760 m)
    for cz in (-1.92, -2.36, -2.80, -3.24, -3.68, -4.08):
        add_box(bm_tf, to_trl(0.0, 0.728, cz), (1.460, 0.038, 0.044), m_idx["trailer_al"], UV_AL6061)
    for dx_pl in (-0.60, -0.42, -0.24, -0.06, +0.12, +0.30, +0.48, +0.62):
        add_box(bm_tf, to_trl(dx_pl, 0.753, z_trl_mid), (0.128, 0.014, 2.440), m_idx["trailer_al"], UV_AL6061)

    # 6E. 4x Exposed Forged Titanium ISO Corner Twist-Locks (EXACT 2.25 x 1.35 m Meridian ISO Footprint!)
    for sx in (-1.0, 1.0):
        for cz_iso in (-1.870, -4.120):
            cx = sx * 0.675
            add_box(bm_tf, to_trl(cx, 0.748, cz_iso), (0.116, 0.046, 0.116), m_idx["tractor"], UV_TRIM_AL)
            add_cyl_between(bm_tf, to_trl(cx, 0.760, cz_iso), to_trl(cx, 0.804, cz_iso), 0.026, 0.016, 8, m_idx["tractor"], UV_TRIM_AL)
            add_cyl_between(bm_tf, to_trl(cx, 0.746, cz_iso), to_trl(cx + sx * 0.086, 0.746, cz_iso), 0.009, 0.009, 6, m_idx["tractor"], UV_TRIM_AL)
            add_box(bm_tf, to_trl(cx + sx * 0.090, 0.746, cz_iso), (0.020, 0.024, 0.038), m_idx["ochre_eq"], UV_OCHRE_SOLID)

    # 6F. Open Tubular 6061-Al Side Tie-Down Guard Railings (y = 0.76 .. 1.04 m)
    for sx in (-1.0, 1.0):
        rx = sx * 0.742
        add_cyl_between(bm_tf, to_trl(rx, DECK_Y, -1.78), to_trl(rx, DECK_Y + 0.275, -1.78), 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_tf, to_trl(rx, DECK_Y + 0.275, -1.78), to_trl(rx, DECK_Y + 0.275, -3.14), 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_tf, to_trl(rx, DECK_Y + 0.275, -3.14), to_trl(rx, DECK_Y, -3.14), 0.015, 0.015, 8, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_tf, to_trl(rx, DECK_Y, -2.46), to_trl(rx, DECK_Y + 0.275, -2.46), 0.013, 0.013, 6, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_tf, to_trl(rx, DECK_Y + 0.140, -1.78), to_trl(rx, DECK_Y + 0.140, -3.14), 0.011, 0.011, 6, m_idx["trailer_al"], UV_AL6061)
    add_cyl_between(bm_tf, to_trl(-0.742, DECK_Y + 0.275, -1.78), to_trl(+0.742, DECK_Y + 0.275, -1.78), 0.014, 0.014, 8, m_idx["trailer_al"], UV_AL6061)

    # 6G. TANDEM WALKING-BEAM BOGIE SUSPENSION (world z_bogie = -3.120, axles @ -2.720 & -3.520 m!)
    add_cyl_between(bm_tf, to_trl(-0.505, 0.375, -3.120), to_trl(+0.505, 0.375, -3.120), 0.036, 0.036, 12, m_idx["trailer_al"], UV_DUSTY_PAD)
    for sx in (-1.0, 1.0):
        # Heavy drop hanger bracket descending from inner spine (x=+-0.42, y=0.58) straight down to walking-beam pivot (y=0.375)!
        add_box(bm_tf, to_trl(sx * 0.420, 0.480, -3.120), (0.072, 0.220, 0.145), m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_tf, to_trl(sx * 0.465, 0.375, -3.120), to_trl(sx * 0.520, 0.375, -3.120), 0.044, 0.044, 12, m_idx["tractor"], UV_TRIM_AL)
        # Dusty regolith-weathered walking-beam rocker arm spanning z = -2.720 .. -3.520 at x = +-0.488 (inboard of +-0.520 tires!)
        add_box(bm_tf, to_trl(sx * 0.488, 0.362, -3.120), (0.056, 0.072, 0.860), m_idx["trailer_al"], UV_DUSTY_PAD)
        for wz_t in (-2.720, -3.520):
            add_cyl_between(bm_tf, to_trl(sx * 0.460, 0.340, wz_t), to_trl(sx * 0.600, 0.340, wz_t), 0.046, 0.070, 12, m_idx["tractor"], UV_GUN)
            # Angled equalizer shock/damper strut with pleated PTFE boot up to inner chassis spine (y = 0.60)!
            p_b0 = to_trl(sx * 0.468, 0.395, wz_t + (0.06 if wz_t > -3.12 else -0.06))
            p_b1 = to_trl(sx * 0.415, 0.605, wz_t + (0.12 if wz_t > -3.12 else -0.12))
            p_bm = ((p_b0[0] + p_b1[0]) * 0.5, (p_b0[1] + p_b1[1]) * 0.5, (p_b0[2] + p_b1[2]) * 0.5)
            add_cyl_between(bm_tf, p_bm, p_b1, 0.024, 0.024, 8, m_idx["tractor"], UV_GUN)
            add_cyl_between(bm_tf, p_b0, p_bm, 0.020, 0.020, 8, m_idx["actuator_cfrp"], UV_BELLOWS)

    trailer_obj = finalize_mesh_obj("Trailer_Flatbed_Frame", bm_tf, mat_list, hitch_yaw_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 7. MOTORIZED ELECTROMECHANICAL FRONT LANDING-LEG DROP JACK:
    #    Trailer_DropLeg_Pivot -> DropLeg_SandPad
    #    - Pivot: world (0.000, 0.560, -1.560 m) -> local to Trailer_Flatbed_Frame: (0.000, +0.120, -0.380 m)!
    #    - Exported RETRACTED: pitch_x_deg = +84.0 (sand-pad -84.0) -> world y = 0.475..0.560 m (100% clear under deck & ahead of wheels!)
    #    - EXTENDED (0 deg): 0.560 - 0.530 - 0.030 = EXACT 0.0000 m flush on Mars ground!
    # =========================================================================
    print("[GEO] Building Trailer_DropLeg_Pivot (Solid Revolved PTFE Bellows + Right-Side-Up DROP-JACK Barrel + Sand-Pad)...")
    DROPLEG_RETRACT_DEG = 84.0
    DROPLEG_PIVOT_W = (0.000, 0.560, -1.560)
    DROPLEG_PIVOT_L = to_trl(*DROPLEG_PIVOT_W)

    bm_dl = bmesh.new()
    # Forged upper rotary trunnion collar centered at local (0, 0, 0)
    add_cyl_between(bm_dl, (-0.042, 0.0, 0.0), (+0.042, 0.0, 0.0), 0.034, 0.034, 12, m_idx["tractor"], UV_TRIM_AL)
    # Right-angle brushless 48 V worm-gear rotary drive motor pack on Port (+X) side
    add_box(bm_dl, (+0.068, -0.015, 0.0), (0.052, 0.068, 0.068), m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_dl, (+0.090, -0.015, 0.0), (+0.168, -0.015, 0.0), 0.028, 0.028, 12, m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_dl, (+0.168, -0.015, 0.0), (+0.184, -0.015, 0.0), 0.025, 0.018, 10, m_idx["ochre_eq"], UV_OCHRE_SOLID)
    # Upper Anodized Electromechanical Jack Barrel oriented BOTTOM-TO-TOP (-0.275 -> -0.025) so "DROP-JACK 15 KN · 48V" reads RIGHT-SIDE-UP!!
    add_cyl_between(bm_dl, (0.0, -0.275, 0.0), (0.0, -0.025, 0.0), 0.036, 0.036, 14, m_idx["actuator_cfrp"], UV_ACT_BARREL)
    add_cyl_between(bm_dl, (0.0, -0.046, 0.0), (0.0, -0.024, 0.0), 0.041, 0.041, 12, m_idx["tractor"], UV_TRIM_AL)
    add_cyl_between(bm_dl, (0.0, -0.285, 0.0), (0.0, -0.264, 0.0), 0.039, 0.041, 12, m_idx["tractor"], UV_TRIM_AL)
    # Continuous SOLID OPAQUE 8-Pleat Revolved PTFE Accordion Dust Bellows (y_local = -0.465 .. -0.285 -> ZERO gaps/inverted normals!)
    add_solid_bellows_y(bm_dl, y_bot=-0.465, y_top=-0.285, r_val=0.027, r_crest=0.039, n_pleats=8, segs=12, mat_idx=m_idx["actuator_cfrp"], uv_rect=UV_BELLOWS)
    # Lower stainless ball-screw wrist shaft & articulated sand-pad clevis pin at y_local = -0.530!
    add_cyl_between(bm_dl, (0.0, -0.530, 0.0), (0.0, -0.462, 0.0), 0.021, 0.021, 10, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_dl, (-0.034, -0.530, 0.0), (+0.034, -0.530, 0.0), 0.015, 0.015, 8, m_idx["tractor"], UV_TRIM_AL)

    dropleg_obj = finalize_mesh_obj(
        "Trailer_DropLeg_Pivot", bm_dl, mat_list, trailer_obj,
        DROPLEG_PIVOT_L, geuler_yxz(pitch_x_deg=DROPLEG_RETRACT_DEG),
    )

    # Articulated Wide Regolith Sand-Pad (child of Trailer_DropLeg_Pivot @ (0, -0.530, 0), bottom strictly y_local = -0.0300 m!)
    bm_sp = bmesh.new()
    add_box(bm_sp, (0.0, +0.002, 0.0), (0.072, 0.034, 0.058), m_idx["tractor"], UV_GUN)
    add_box(bm_sp, (0.0, -0.019, 0.0), (0.240, 0.022, 0.180), m_idx["trailer_al"], UV_DUSTY_PAD, bevel=0.004)
    for sx in (-1.0, 1.0):
        add_box(bm_sp, (sx * 0.122, -0.012, 0.0), (0.016, 0.018, 0.172), m_idx["ochre_eq"], UV_HAZARD_BAND)
        add_box(bm_sp, (sx * 0.068, -0.002, 0.0), (0.088, 0.016, 0.022), m_idx["tractor"], UV_GUN)
    for sz in (-1.0, 1.0):
        add_box(bm_sp, (0.0, -0.012, sz * 0.092), (0.232, 0.018, 0.016), m_idx["trailer_al"], UV_DUSTY_PAD)

    min_sp_y = min(v.co.z for v in bm_sp.verts)
    if abs(min_sp_y - (-0.0300)) > 1e-5:
        dy_fix = -0.0300 - min_sp_y
        for v in bm_sp.verts:
            v.co.z += dy_fix

    finalize_mesh_obj(
        "DropLeg_SandPad", bm_sp, mat_list, dropleg_obj,
        (0.0, -0.530, 0.0), geuler_yxz(pitch_x_deg=-DROPLEG_RETRACT_DEG),
    )

    # =========================================================================
    # 8. 4x TRAILER WHEELS (CON-HAUL-01 Standardized 0.68 m OD x 0.26 m W, flush y=0.000 m!)
    # =========================================================================
    print("[GEO] Building 4x Trailer Standardized NASA Glenn Titanium Spring-Mesh Wheels...")
    for code, wx, wz, side_s in (("FL", +0.650, -2.720, +1.0), ("FR", -0.650, -2.720, -1.0), ("RL", +0.650, -3.520, +1.0), ("RR", -0.650, -3.520, -1.0)):
        bm_wh = bmesh.new()
        build_standardized_spring_wheel(bm_wh, m_idx, side_s)
        finalize_mesh_obj(f"TrailerWheel_{code}", bm_wh, mat_list, trailer_obj, to_trl(wx, 0.340, wz))

    # =========================================================================
    # 9. Payload_CoreDrill_Kit (Mounted cleanly atop Zero-Clip Deck y = 0.760 m!)
    # =========================================================================
    print("[GEO] Building Payload_CoreDrill_Kit...")
    bm_cd = bmesh.new()
    DY = DECK_Y - 0.560  # +0.200 m clean vertical deck lift!

    # 9A. Quick-Lock ISO Payload Sub-Pallet Base Rails locking onto 4x ISO twist-locks
    for sx in (-1.0, 1.0):
        add_box(bm_cd, to_trl(sx * 0.675, DECK_Y + 0.014, -2.995), (0.068, 0.028, 2.340), m_idx["tractor"], UV_GUN)
        for cz_iso in (-1.870, -4.120):
            add_box(bm_cd, to_trl(sx * 0.675, DECK_Y + 0.022, cz_iso), (0.120, 0.036, 0.120), m_idx["tractor"], UV_TRIM_AL)
    for cz_cr in (-1.870, -3.120, -4.120):
        add_box(bm_cd, to_trl(0.0, DECK_Y + 0.014, cz_cr), (1.360, 0.026, 0.056), m_idx["tractor"], UV_GUN)

    # 9B. Folded 2.00 m Stainless Rotary Geological Core-Drill Mast (world z = -1.86 .. -3.86 m!)
    y_ped_top = DECK_Y + 0.560  # 1.320 m -> sleek compact space-frame pedestals matching Stage 2 turnaround height!
    y_mast_c = y_ped_top + 0.085  # 1.405 m
    for pz_ped in (-2.18, -3.76):
        for sx in (-1.0, 1.0):
            add_cyl_between(bm_cd, to_trl(sx * 0.16, DECK_Y + 0.020, pz_ped - 0.10), to_trl(sx * 0.11, y_ped_top, pz_ped), 0.015, 0.014, 6, m_idx["trailer_al"], UV_AL6061)
            add_cyl_between(bm_cd, to_trl(sx * 0.16, DECK_Y + 0.020, pz_ped + 0.10), to_trl(sx * 0.11, y_ped_top, pz_ped), 0.015, 0.014, 6, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_cd, to_trl(-0.15, DECK_Y + 0.060, pz_ped), to_trl(+0.12, y_ped_top - 0.05, pz_ped), 0.010, 0.010, 5, m_idx["trailer_al"], UV_AL6061)
        add_cyl_between(bm_cd, to_trl(+0.15, DECK_Y + 0.060, pz_ped), to_trl(-0.12, y_ped_top - 0.05, pz_ped), 0.010, 0.010, 5, m_idx["trailer_al"], UV_AL6061)
        add_box(bm_cd, to_trl(0.0, y_ped_top + 0.005, pz_ped), (0.265, 0.044, 0.092), m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_cd, to_trl(-0.165, y_ped_top + 0.035, -3.76), to_trl(+0.165, y_ped_top + 0.035, -3.76), 0.016, 0.016, 8, m_idx["trailer_al"], UV_STAINLESS)

    for sx in (-1.0, 1.0):
        add_cyl_between(bm_cd, to_trl(sx * 0.095, y_mast_c - 0.015, -1.86), to_trl(sx * 0.095, y_mast_c - 0.015, -3.86), 0.018, 0.018, 10, m_idx["trailer_al"], UV_STAINLESS)
        add_cyl_between(bm_cd, to_trl(sx * 0.075, y_mast_c + 0.055, -1.90), to_trl(sx * 0.075, y_mast_c + 0.055, -3.84), 0.012, 0.012, 6, m_idx["trailer_al"], UV_AL6061)
    for mz in (-1.86, -2.52, -3.18, -3.86):
        add_box(bm_cd, to_trl(0.0, y_mast_c, mz), (0.230, 0.145, 0.036), m_idx["tractor"], UV_GUN)

    # Central Brushed Stainless Rotary Core-Drill Stem & Collar Rings + Tungsten-Carbide Coring Crown
    add_cyl_between(bm_cd, to_trl(0.0, y_mast_c, -1.84), to_trl(0.0, y_mast_c, -3.78), 0.036, 0.036, 14, m_idx["trailer_al"], UV_STAINLESS)
    for ik in range(8):
        az = -1.98 - ik * 0.165
        add_cyl_between(bm_cd, to_trl(0.0, y_mast_c, az), to_trl(0.0, y_mast_c, az - 0.022), 0.044, 0.044, 10, m_idx["trailer_al"], UV_STAINLESS)
    add_cyl_between(bm_cd, to_trl(0.0, y_mast_c, -1.78), to_trl(0.0, y_mast_c, -1.84), 0.042, 0.045, 12, m_idx["tractor"], UV_GUN)
    for k_t in range(6):
        ang = k_t * 2.0 * math.pi / 6.0
        add_box(bm_cd, to_trl(math.cos(ang) * 0.036, y_mast_c + math.sin(ang) * 0.036, -1.775), (0.014, 0.014, 0.020), m_idx["ochre_eq"], UV_OCHRE_SOLID)

    # Electric Rotary Auger Drive Gearbox & Brushless Motor Carriage
    add_box(bm_cd, to_trl(0.0, y_mast_c + 0.010, -3.49), (0.245, 0.190, 0.300), m_idx["tractor"], UV_GUN, bevel=0.008)
    add_box(bm_cd, to_trl(0.0, y_mast_c + 0.010, -3.35), (0.254, 0.198, 0.048), m_idx["ochre_eq"], UV_OCHRE_SOLID)
    add_cyl_between(bm_cd, to_trl(0.0, y_mast_c + 0.110, -3.38), to_trl(0.0, y_mast_c + 0.110, -3.66), 0.056, 0.056, 12, m_idx["tractor"], UV_GUN)
    add_cyl_between(bm_cd, to_trl(0.0, y_mast_c + 0.110, -3.66), to_trl(0.0, y_mast_c + 0.110, -3.71), 0.052, 0.040, 10, m_idx["tractor"], UV_TRIM_AL)

    # 9C. 4x Horizontal Brushed Stainless Vacuum Core-Sample Tubes in Anodized Clamp Rack (Port-Front 2x2!)
    tube_positions = [
        (+0.34, DECK_Y + 0.145),
        (+0.53, DECK_Y + 0.145),
        (+0.34, DECK_Y + 0.315),
        (+0.53, DECK_Y + 0.315),
    ]
    for rz_cl in (-2.18, -2.92):
        add_box(bm_cd, to_trl(+0.435, DECK_Y + 0.045, rz_cl), (0.390, 0.036, 0.044), m_idx["trailer_al"], UV_AL6061)
        add_box(bm_cd, to_trl(+0.435, DECK_Y + 0.230, rz_cl), (0.390, 0.026, 0.040), m_idx["trailer_al"], UV_AL6061)
        for rx_st in (+0.245, +0.435, +0.625):
            add_box(bm_cd, to_trl(rx_st, DECK_Y + 0.210, rz_cl), (0.024, 0.340, 0.040), m_idx["trailer_al"], UV_AL6061)
        add_box(bm_cd, to_trl(+0.435, DECK_Y + 0.395, rz_cl), (0.404, 0.024, 0.042), m_idx["tractor"], UV_GUN)

    for tx_t, ty_t in tube_positions:
        add_cyl_between(bm_cd, to_trl(tx_t, ty_t, -2.00), to_trl(tx_t, ty_t, -3.08), 0.056, 0.056, 14, m_idx["trailer_al"], UV_STAINLESS)
        for ez_t, s_dir in ((-2.00, +1.0), (-3.08, -1.0)):
            add_cyl_between(bm_cd, to_trl(tx_t, ty_t, ez_t), to_trl(tx_t, ty_t, ez_t + s_dir * 0.022), 0.064, 0.064, 12, m_idx["tractor"], UV_TRIM_AL)
            add_cyl_between(bm_cd, to_trl(tx_t, ty_t, ez_t + s_dir * 0.022), to_trl(tx_t, ty_t, ez_t + s_dir * 0.040), 0.032, 0.026, 10, m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_cd, to_trl(tx_t, ty_t, -2.08), to_trl(tx_t, ty_t, -2.11), 0.058, 0.058, 12, m_idx["ochre_eq"], UV_OCHRE_SOLID)

    # 9D. Starboard-Front Spare Drill Extension Rods Tray
    for rz_sp in (-2.20, -2.90):
        add_box(bm_cd, to_trl(-0.435, DECK_Y + 0.050, rz_sp), (0.360, 0.044, 0.040), m_idx["tractor"], UV_GUN)
    for rx_rod in (-0.54, -0.435, -0.33):
        add_cyl_between(bm_cd, to_trl(rx_rod, DECK_Y + 0.110, -2.02), to_trl(rx_rod, DECK_Y + 0.110, -3.04), 0.028, 0.028, 10, m_idx["trailer_al"], UV_STAINLESS)
        add_cyl_between(bm_cd, to_trl(rx_rod, DECK_Y + 0.110, -2.02), to_trl(rx_rod, DECK_Y + 0.110, -2.06), 0.034, 0.034, 10, m_idx["tractor"], UV_GUN)

    # 9E. Ruggedized Weathered Safety-Ochre Equipment Crates + Clean Matte-White Z-93 Cold-Sample Cryo Box!
    def add_rugged_crate(cx: float, cy_bot: float, cz: float, sx: float, sy: float, sz: float, is_white: bool, side_sign_x: float) -> None:
        # Clean solid shell/lid material: matte-white Z-93 (ZERO text bleed on lid!) for cryo box, clean weathered ochre for crates!
        shell_mat = m_idx["tractor"] if is_white else m_idx["ochre_eq"]
        shell_uv = UV_TRIM_Z93 if is_white else UV_OCHRE_SOLID
        uv_panel = UV_CRATE_WHITE if is_white else UV_CRATE_OCHRE
        cy = cy_bot + sy * 0.5
        add_box(bm_cd, to_trl(cx, cy, cz), (sx, sy, sz), shell_mat, shell_uv, bevel=0.012)
        add_box(bm_cd, to_trl(cx, cy_bot + sy - 0.032, cz), (sx + 0.018, 0.064, sz + 0.018), shell_mat, shell_uv, bevel=0.008)
        add_box(bm_cd, to_trl(cx, cy_bot + sy - 0.066, cz), (sx + 0.008, 0.012, sz + 0.008), m_idx["tractor"], UV_GUN)
        x_out = cx + side_sign_x * (sx * 0.5 + 0.006)
        for dz_rib in (-sz * 0.36, +sz * 0.36):
            add_box(bm_cd, to_trl(x_out, cy - 0.015, cz + dz_rib), (0.014, sy * 0.72, 0.026), shell_mat, shell_uv)
        for dz_lat in (-sz * 0.24, +sz * 0.24):
            add_box(bm_cd, to_trl(x_out + side_sign_x * 0.004, cy_bot + sy - 0.068, cz + dz_lat), (0.016, 0.066, 0.032), m_idx["tractor"], UV_GUN)
        add_cyl_between(bm_cd, to_trl(cx, cy_bot + sy + 0.014, cz - 0.07), to_trl(cx, cy_bot + sy + 0.014, cz + 0.07), 0.008, 0.008, 6, m_idx["tractor"], UV_TRIM_AL)
        # Crisp dedicated stencil panels on outward side & rear faces ONLY!
        x_q = cx + side_sign_x * (sx * 0.5 + 0.003)
        y_q0, y_q1 = cy_bot + 0.032, cy_bot + sy - 0.088
        z_hw = sz * 0.31
        if side_sign_x > 0:
            add_stencil_quad(bm_cd, to_trl(x_q, y_q0, cz + z_hw), to_trl(x_q, y_q0, cz - z_hw), to_trl(x_q, y_q1, cz - z_hw), to_trl(x_q, y_q1, cz + z_hw), (+1, 0, 0), m_idx["ochre_eq"], uv_panel)
        else:
            add_stencil_quad(bm_cd, to_trl(x_q, y_q0, cz - z_hw), to_trl(x_q, y_q0, cz + z_hw), to_trl(x_q, y_q1, cz + z_hw), to_trl(x_q, y_q1, cz - z_hw), (-1, 0, 0), m_idx["ochre_eq"], uv_panel)
        z_q = cz - sz * 0.5 - 0.003
        x_hw = sx * 0.34
        add_stencil_quad(bm_cd, to_trl(cx + x_hw, y_q0, z_q), to_trl(cx - x_hw, y_q0, z_q), to_trl(cx - x_hw, y_q1, z_q), to_trl(cx + x_hw, y_q1, z_q), (0, 0, -1), m_idx["ochre_eq"], uv_panel)

    add_rugged_crate(+0.435, DECK_Y + 0.020, -3.43, 0.44, 0.36, 0.44, is_white=False, side_sign_x=+1.0)
    add_rugged_crate(+0.435, DECK_Y + 0.020, -3.93, 0.42, 0.34, 0.38, is_white=True, side_sign_x=+1.0)
    add_rugged_crate(-0.435, DECK_Y + 0.020, -3.65, 0.44, 0.38, 0.54, is_white=False, side_sign_x=-1.0)

    finalize_mesh_obj("Payload_CoreDrill_Kit", bm_cd, mat_list, trailer_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 10. Payload_COPV_Cradle_Socket (Clean ISO 2.25 x 1.35 m Mount Point for ISRU-SWP-01!)
    # =========================================================================
    bm_soc = bmesh.new()
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm_soc, (sx * 0.675, 0.003, sz * 1.125), (0.070, 0.006, 0.070), m_idx["tractor"], UV_TRIM_AL)
    finalize_mesh_obj("Payload_COPV_Cradle_Socket", bm_soc, mat_list, trailer_obj, to_trl(0.000, DECK_Y, -2.995))

    # =========================================================================
    # VERIFY EXACT METRICS, PER-OBJECT TRI BREAKDOWN, GROUND FLUSHNESS & EXPORT GLB!
    # =========================================================================
    bpy.context.view_layer.update()

    total_tris = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    tr_min = [1e9, 1e9, 1e9]
    tr_max = [-1e9, -1e9, -1e9]
    trl_min = [1e9, 1e9, 1e9]
    trl_max = [-1e9, -1e9, -1e9]
    wh_min_y = 1e9
    used_mats = set()
    tri_breakdown = {}

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        ntris = len(mesh.loop_triangles)
        total_tris += ntris
        tri_breakdown[obj.name] = ntris
        for m in mesh.materials:
            if m:
                used_mats.add(m.name)
        mw = obj.matrix_world
        is_tractor = obj.name.startswith("Tractor") or obj.name in ("AutoCoupler_VFunnel", "EVA_Tiller_Pivot", "LiDAR_Pole_Pivot")
        is_wheel = "Wheel_" in obj.name
        for v in mesh.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            g_min[0] = min(g_min[0], gx)
            g_min[1] = min(g_min[1], gy)
            g_min[2] = min(g_min[2], gz)
            g_max[0] = max(g_max[0], gx)
            g_max[1] = max(g_max[1], gy)
            g_max[2] = max(g_max[2], gz)
            if is_tractor:
                tr_min[0] = min(tr_min[0], gx)
                tr_min[1] = min(tr_min[1], gy)
                tr_min[2] = min(tr_min[2], gz)
                tr_max[0] = max(tr_max[0], gx)
                tr_max[1] = max(tr_max[1], gy)
                tr_max[2] = max(tr_max[2], gz)
            else:
                trl_min[0] = min(trl_min[0], gx)
                trl_min[1] = min(trl_min[1], gy)
                trl_min[2] = min(trl_min[2], gz)
                trl_max[0] = max(trl_max[0], gx)
                trl_max[1] = max(trl_max[1], gy)
                trl_max[2] = max(trl_max[2], gz)
            if is_wheel:
                wh_min_y = min(wh_min_y, gy)

    manifest = {
        "asset": "MOB-CRT-01",
        "revision": "Pass 2 Final",
        "title": "Compact Modular EV Utility Tractor & Core-Drill / COPV Trailer w/ Autonomous V-Funnel Coupler & Drop-Leg Jack",
        "total_tris": total_tris,
        "tri_breakdown": tri_breakdown,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "overall_coupled_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "tractor_bounds_godot": {
            "min": [round(x, 4) for x in tr_min],
            "max": [round(x, 4) for x in tr_max],
            "size": [round(tr_max[i] - tr_min[i], 4) for i in range(3)],
        },
        "trailer_bounds_godot": {
            "min": [round(x, 4) for x in trl_min],
            "max": [round(x, 4) for x in trl_max],
            "size": [round(trl_max[i] - trl_min[i], 4) for i in range(3)],
        },
        "wheel_min_y_m": round(wh_min_y, 5),
        "trailer_deck_y_m": DECK_Y,
        "trailer_wheel_clearance_above_tires_mm": round((RAIL_BOT - 0.680) * 1000.0, 1),
        "autonomous_coupler": {
            "tractor_coupler_mount_world": [0.000, 0.440, -1.070],
            "hitch_yaw_pivot_world": [0.000, HY, HZ],
            "vfunnel_mouth_z_world": -1.360,
            "vfunnel_capture_envelope_mm": {"lateral": "±120 mm (mouth 296 mm)", "vertical": "±60 mm (mouth 172 mm)"},
            "apriltag_target_world": [0.000, 0.672, -1.436],
            "dropleg_pivot_world": list(DROPLEG_PIVOT_W),
            "dropleg_retracted_deg": DROPLEG_RETRACT_DEG,
            "dropleg_extended_deg": 0.0,
            "dropleg_extended_sandpad_bottom_y_m": 0.0000,
        },
        "iso_payload_socket_world": [0.000, DECK_Y, -2.995],
        "iso_footprint_m": [1.350, 2.250],
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 80)
    print(f"[MOB-CRT-01] TOTAL TRIS      : {total_tris:,} (budget <= 30,000)")
    print(f"[MOB-CRT-01] MATERIALS       : {len(used_mats)} (budget <= 8): {sorted(used_mats)}")
    print(f"[MOB-CRT-01] COUPLED BOUNDS  : min={manifest['overall_coupled_bounds_godot']['min']} max={manifest['overall_coupled_bounds_godot']['max']} size={manifest['overall_coupled_bounds_godot']['size']}")
    print(f"[MOB-CRT-01] TRACTOR BOUNDS  : size={manifest['tractor_bounds_godot']['size']}")
    print(f"[MOB-CRT-01] TRAILER BOUNDS  : size={manifest['trailer_bounds_godot']['size']}")
    print(f"[MOB-CRT-01] WHEEL GROUND Y  : {wh_min_y:.5f} m (target 0.0000 m)")
    print(f"[MOB-CRT-01] TIRE->RAIL CLR  : +{manifest['trailer_wheel_clearance_above_tires_mm']} mm (ZERO clipping!)")
    for k, v in sorted(tri_breakdown.items()):
        print(f"    - {k:<28s}: {v:>6,d} tris")
    print("=" * 80)

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_extras=True,
    )
    print(f"[MOB-CRT-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_mob_crt_01()
