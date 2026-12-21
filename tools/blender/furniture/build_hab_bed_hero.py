"""
build_hab_bed_hero.py — Pure-Blender Hero Bed & 4-State Interactive Bedding for Watney Protocol

Builds & exports:
  game/assets/props/furniture/hab_bed_hero.glb

Exact berth footprint match for game/scripts/site/site_builder.gd (_add_berth):
  - Local origin (0, 0, 0) at floor center directly under bed (bed_cx, ftop, bed_cz).
  - Footprint: width 1.18 m (x in [-0.59, +0.59]), length 1.94 m (z in [-0.97, +0.97]).
  - Headboard at North (z = +0.945 m), foot at South (z = -0.97 m).
  - Mattress top surface strictly at y = +0.490 m (exact match to sleeping NPC supine height!).
  - ZERO negative scaling! Symmetrical continuous side drapes within x in [-0.635, +0.635]
    (clear of outer wall at x = +-0.66 m) + separate toggleable Drawer_PlusX / Drawer_MinusX.
  - 2K seamless procedural PBR textures (albedo + normal + ORM) packed into GLB (7 materials).
  - Named mesh nodes:
      1. BedFrame_Base
      2. Drawer_PlusX, Drawer_MinusX
      3. Mattress_FittedSheet
      4. Pillows_Made, Pillows_Occupied
      5. Bedding_Made, Bedding_FoldedBack, Bedding_TuckedOccupied, Bedding_MessyUnmade
  - Budget: active visible tris <= 12,000, total across all states <= 32,000, 0 lights, 0 negative scales.

100% pure Blender 5.3.1 bmesh + procedural NumPy/PIL 2K PBR maps — ZERO AI image generation.

Usage:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python tools/blender/furniture/build_hab_bed_hero.py -- --render-qa
"""

from __future__ import annotations

import json
import math
import os
import site
import sys

_user_site = site.getusersitepackages()
if _user_site and os.path.isdir(_user_site) and _user_site not in sys.path:
    sys.path.append(_user_site)

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_FURN_DIR = os.path.join(REPO_ROOT, "game", "assets", "props", "furniture")
BED_GLB = os.path.join(OUT_FURN_DIR, "hab_bed_hero.glb")

QA_RENDER_DIR = (
    r"C:\Users\Samuel\.gemini\antigravity\brain"
    r"\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_realism_qa\bed_hero"
)
TEX_CACHE_DIR = os.path.join(QA_RENDER_DIR, "textures_2k")

os.makedirs(OUT_FURN_DIR, exist_ok=True)
os.makedirs(QA_RENDER_DIR, exist_ok=True)
os.makedirs(TEX_CACHE_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE SYSTEM
#   Godot (+X East, +Y Up, +Z North-in-berth / South-foot)
#   Blender (bx, by, bz) = (gx, -gz, gy) -> det = +1 (right-handed!)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> Godot (bx, bz, -by) == (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gmat_rot_x(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "X")


def gmat_rot_y(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def gmat_rot_z(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(-deg), 4, "Y")


def gmat_trs(
    tx: float,
    ty: float,
    tz: float,
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
) -> Matrix:
    return Matrix.Translation(gvec(tx, ty, tz)) @ (
        gmat_rot_y(ry_deg) @ gmat_rot_x(rx_deg) @ gmat_rot_z(rz_deg)
    )


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-8:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# ===========================================================================
# PART 1: 100% SEAMLESS 2K PROCEDURAL PBR TEXTURE SYNTHESIZER (2048x2048)
# ===========================================================================
def _tile_noise(h: int, w: int, fy: int, fx: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((fy, fx), dtype=np.float32)
    ys = np.linspace(0.0, fy, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0.0, fx, w, endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32) % fy
    x0 = np.floor(xs).astype(np.int32) % fx
    y1 = (y0 + 1) % fy
    x1 = (x0 + 1) % fx
    dy = (ys - np.floor(ys))[:, None]
    dx = (xs - np.floor(xs))[None, :]
    uy = dy * dy * (3.0 - 2.0 * dy)
    ux = dx * dx * (3.0 - 2.0 * dx)
    v00 = grid[y0[:, None], x0[None, :]]
    v10 = grid[y0[:, None], x1[None, :]]
    v01 = grid[y1[:, None], x0[None, :]]
    v11 = grid[y1[:, None], x1[None, :]]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (
        v01 * (1.0 - ux) + v11 * ux
    ) * uy


def _fbm(h: int, w: int, fy0: int, fx0: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    fy, fx = fy0, fx0
    for i in range(octaves):
        acc += amp * _tile_noise(h, w, min(h, fy), min(w, fx), seed + i * 71)
        norm += amp
        fy *= 2
        fx *= 2
        amp *= 0.5
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy_up = (np.roll(hmap, 1, axis=0) - np.roll(hmap, -1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy_up * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack(
        (nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5),
        axis=-1,
    )


def _save_png(arr: np.ndarray, path: str, max_dim: int | None = None) -> str:
    u8 = np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)
    im = Image.fromarray(u8, mode="RGB")
    if max_dim is not None and (im.width > max_dim or im.height > max_dim):
        im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
    im.save(path, "PNG", optimize=True, compress_level=9)
    return path


def _save_jpg(arr: np.ndarray, path: str, quality: int = 90, max_dim: int | None = None) -> str:
    u8 = np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)
    im = Image.fromarray(u8, mode="RGB")
    if max_dim is not None and (im.width > max_dim or im.height > max_dim):
        im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
    im.save(path, "JPEG", quality=quality, subsampling=2, optimize=True)
    return path


def synth_frame_slate_2k(tex_dir: str) -> tuple[str, str, str]:
    """512x512 matte powder-coated charcoal aerospace aluminum with micro-stipple."""
    S = 512
    peel = _fbm(S, S, 16, 16, 4, 1101)
    grain = _tile_noise(S, S, 256, 256, 1102)
    macro = _fbm(S, S, 4, 4, 3, 1103)

    base = np.array([0.215, 0.232, 0.262], dtype=np.float32)[None, None, :]
    alb = base * (0.94 + 0.10 * macro[:, :, None] + (peel[:, :, None] - 0.5) * 0.04)
    hgt = np.clip(0.5 + (peel - 0.5) * 0.28 + (grain - 0.5) * 0.16, 0.0, 1.0)
    ao = np.clip(0.95 + (peel - 0.5) * 0.06, 0.88, 1.0)
    rgh = np.clip(0.47 + (peel - 0.5) * 0.09 + (macro - 0.5) * 0.04, 0.38, 0.58)
    met = np.full((S, S), 0.62, dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=1.2)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.02, 0.96), os.path.join(tex_dir, "frame_slate_alb.jpg"), quality=92),
        _save_png(orm, os.path.join(tex_dir, "frame_slate_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "frame_slate_nrm.png"), max_dim=512),
    )


def synth_wood_birch_2k(tex_dir: str) -> tuple[str, str, str]:
    """1024x1024 seamless warm architectural Scandinavian birch / white-oak grain."""
    S = 1024
    # Periodic coordinates: grain runs along X (u), annual rings stack along Y (v)
    yy = np.linspace(0.0, 1.0, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, S, endpoint=False, dtype=np.float32)[None, :]

    warp_lo = _fbm(S, S, 8, 4, 4, 1201)
    warp_hi = _fbm(S, S, 24, 8, 3, 1202)
    pores = _tile_noise(S, S, 256, 32, 1203)
    fine_fiber = _tile_noise(S, S, 512, 64, 1204)

    # Periodic wavy rings across Y with gentle cathedral modulation along X
    ring_phase = (
        yy * 18.0
        + 0.45 * np.sin(xx * math.tau * 2.0 + 0.7)
        + (warp_lo - 0.5) * 2.2
        + (warp_hi - 0.5) * 0.45
    )
    rings = 0.5 + 0.5 * np.sin(ring_phase * math.tau)
    rings_sharp = np.power(rings, 0.65)
    # Fine lengthwise streaks & subtle oak medullary pores
    streaks = _fbm(S, S, 64, 8, 3, 1205)
    pore_dip = np.clip((pores - 0.80) * 5.0, 0.0, 1.0)

    c_light = np.array([0.70, 0.57, 0.42], dtype=np.float32)
    c_mid = np.array([0.60, 0.47, 0.34], dtype=np.float32)
    c_dark = np.array([0.48, 0.36, 0.25], dtype=np.float32)

    t_ring = np.clip(rings_sharp * 0.75 + streaks * 0.25, 0.0, 1.0)
    alb = (
        c_mid[None, None, :] * (1.0 - t_ring[:, :, None])
        + c_light[None, None, :] * t_ring[:, :, None]
    )
    alb = alb * (1.0 - pore_dip[:, :, None] * 0.16) + c_dark[None, None, :] * (
        pore_dip[:, :, None] * 0.16
    )
    alb *= 0.96 + 0.08 * fine_fiber[:, :, None]

    hgt = np.clip(
        0.55 + 0.18 * rings_sharp + 0.10 * streaks - 0.28 * pore_dip + 0.06 * fine_fiber,
        0.0,
        1.0,
    )
    ao = np.clip(0.96 - 0.14 * pore_dip + 0.04 * rings_sharp, 0.78, 1.0)
    rgh = np.clip(0.41 + 0.10 * (1.0 - rings_sharp) + 0.12 * pore_dip, 0.34, 0.62)
    met = np.zeros((S, S), dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=1.45)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.04, 0.96), os.path.join(tex_dir, "wood_birch_alb.jpg"), quality=92),
        _save_png(orm, os.path.join(tex_dir, "wood_birch_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "wood_birch_nrm.png"), max_dim=1024),
    )


def synth_headboard_knit_2k(tex_dir: str) -> tuple[str, str, str]:
    """1024x1024 tailored charcoal woven wool upholstery for tufted headboard."""
    S = 1024
    n_threads = 160  # crisp tactile wool weave
    yy = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[None, :]
    iy = np.floor(yy).astype(np.int32)
    ix = np.floor(xx).astype(np.int32)
    fy = yy - iy
    fx = xx - ix

    # 2x2 basket-twill wool upholstery
    sel = ((ix // 2 + iy) % 2 == 0)
    w_arch = np.sqrt(np.clip(1.0 - ((fx - 0.5) * 1.90) ** 2, 0.0, 1.0))
    f_arch = np.sqrt(np.clip(1.0 - ((fy - 0.5) * 1.90) ** 2, 0.0, 1.0))
    h_w = w_arch * (0.76 + 0.24 * np.sin((yy + (ix % 2)) * math.pi))
    h_f = f_arch * (0.76 + 0.24 * np.sin((xx + (iy % 2) + 1.0) * math.pi))
    top_w = np.where(sel, h_w >= h_f * 0.72, h_w * 0.72 > h_f)
    h_weave = np.maximum(h_w * np.where(top_w, 1.0, 0.56), h_f * np.where(top_w, 0.56, 1.0))

    rng = np.random.default_rng(1301)
    w_var = rng.normal(0.0, 0.055, (1, n_threads)).astype(np.float32)[:, ix[0, :] % n_threads]
    f_var = rng.normal(0.0, 0.055, (n_threads, 1)).astype(np.float32)[iy[:, 0] % n_threads, :]
    macro = _fbm(S, S, 8, 8, 4, 1302)
    fuzz = _tile_noise(S, S, 256, 256, 1303)
    fleck = (_tile_noise(S, S, 192, 192, 1304) > 0.87).astype(np.float32)

    cw = np.array([0.195, 0.202, 0.218], dtype=np.float32)[None, None, :] * (1.0 + w_var[:, :, None])
    cf = np.array([0.162, 0.168, 0.182], dtype=np.float32)[None, None, :] * (1.0 + f_var[:, :, None])
    ck = np.array([0.31, 0.315, 0.33], dtype=np.float32)[None, None, :]

    alb = np.where(top_w[:, :, None], cw, cf)
    alb = alb * (0.93 + 0.14 * macro[:, :, None] + (fuzz[:, :, None] - 0.5) * 0.06)
    alb = alb * (1.0 - fleck[:, :, None] * 0.24) + ck * (fleck[:, :, None] * 0.24)

    ao = np.clip(0.68 + 0.34 * h_weave, 0.58, 1.0)
    alb *= (0.86 + 0.14 * ao[:, :, None])
    # Omit high-frequency white-noise fuzz from normal heightfield for ultra-clean PNG compression & crisp weave normals
    hgt = np.clip(0.14 + 0.78 * h_weave + 0.08 * macro, 0.0, 1.0)
    rgh = np.clip(0.86 + 0.09 * (1.0 - h_weave) + (macro - 0.5) * 0.05, 0.78, 0.96)
    met = np.zeros((S, S), dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=2.4)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.03, 0.96), os.path.join(tex_dir, "headboard_knit_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "headboard_knit_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "headboard_knit_nrm.png"), max_dim=1024),
    )


def synth_sheet_linen_2k(tex_dir: str) -> tuple[str, str, str]:
    """2048x2048 crisp off-white fine percale/linen weave with subtle organic micro-wrinkle normals."""
    S = 2048
    n_threads = 512  # Fine 4 px/thread luxury high-thread-count cotton percale/linen!
    yy = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[None, :]
    iy = np.floor(yy).astype(np.int32)
    ix = np.floor(xx).astype(np.int32)
    fy = yy - iy
    fx = xx - ix

    sel = ((ix + iy) % 2 == 0)
    w_arch = np.sqrt(np.clip(1.0 - ((fx - 0.5) * 1.88) ** 2, 0.0, 1.0))
    f_arch = np.sqrt(np.clip(1.0 - ((fy - 0.5) * 1.88) ** 2, 0.0, 1.0))
    h_weave = np.where(sel, np.maximum(w_arch, f_arch * 0.62), np.maximum(f_arch, w_arch * 0.62))

    # Very subtle organic cotton-linen micro-wrinkle waves (seamless periodic!)
    wrinkle_a = _fbm(S, S, 6, 8, 4, 1401)
    wrinkle_b = _fbm(S, S, 16, 12, 3, 1402)
    wrinkle_ridge = np.sin((wrinkle_a * 4.0 + wrinkle_b * 1.6) * math.pi) * 0.5 + 0.5
    slub = _tile_noise(S, S, 256, 256, 1403)

    # Clean luminous ivory-white percale base
    base = np.array([0.925, 0.910, 0.880], dtype=np.float32)[None, None, :]
    alb = base * (
        0.965
        + 0.025 * h_weave[:, :, None]
        + 0.022 * (wrinkle_a[:, :, None] - 0.5)
        + 0.015 * (slub[:, :, None] - 0.5)
    )

    ao = np.clip(0.88 + 0.12 * h_weave - 0.05 * (1.0 - wrinkle_ridge), 0.78, 1.0)
    hgt = np.clip(0.32 + 0.34 * h_weave + 0.24 * wrinkle_ridge + 0.10 * wrinkle_b, 0.0, 1.0)
    rgh = np.clip(0.83 + 0.07 * (1.0 - h_weave) + (wrinkle_a - 0.5) * 0.05, 0.76, 0.93)
    met = np.zeros((S, S), dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=1.55)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.05, 0.98), os.path.join(tex_dir, "sheet_linen_alb.jpg"), quality=92),
        _save_png(orm, os.path.join(tex_dir, "sheet_linen_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "sheet_linen_nrm.png"), max_dim=1024),
    )


def synth_duvet_quilt_2k(tex_dir: str) -> tuple[str, str, str]:
    """
    2048x2048 NEUTRAL HIGH-VALUE WARM-WHITE soft-baffled cotton duvet PBR suite!
    Designed so runtime Godot StandardMaterial3D.albedo_color cleanly tints to EVERY
    crewmember's duvet palette (from crisp clinical white to deep indigo/espresso)
    with crisp baffled loft, fine cotton weave, soft cloth drape creases, and zero banding!
    """
    S = 2048
    # 1. Fine cotton sateen/percale weave (384 threads across 2048 px -> crisp tactile grain)
    n_threads = 384
    yy = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[None, :]
    iy = np.floor(yy).astype(np.int32)
    ix = np.floor(xx).astype(np.int32)
    fy = yy - iy
    fx = xx - ix
    sel = ((ix + iy) % 2 == 0)
    w_arch = np.sqrt(np.clip(1.0 - ((fx - 0.5) * 1.90) ** 2, 0.0, 1.0))
    f_arch = np.sqrt(np.clip(1.0 - ((fy - 0.5) * 1.90) ** 2, 0.0, 1.0))
    h_weave = np.where(sel, np.maximum(w_arch, f_arch * 0.64), np.maximum(f_arch, w_arch * 0.64))

    # 2. Subtle soft-baffled duvet box quilting (4x4 periodic soft pillows per tile!)
    bu = np.linspace(0.0, 4.0, S, endpoint=False, dtype=np.float32)[None, :]
    bv = np.linspace(0.0, 4.0, S, endpoint=False, dtype=np.float32)[:, None]
    fu = bu - np.floor(bu)
    fv = bv - np.floor(bv)
    # Smooth puffed down-baffle dome (soft stitch dimples at baffle lines)
    puff_u = np.power(np.sin(fu * math.pi), 0.38)
    puff_v = np.power(np.sin(fv * math.pi), 0.38)
    baffle_dome = puff_u * puff_v  # 0 at stitch line, 1 across plush puff center
    # Fine dashed lock-stitch along baffle seams (subtle realism up close!)
    du_edge = np.minimum(fu, 1.0 - fu)
    dv_edge = np.minimum(fv, 1.0 - fv)
    stitch_u = (du_edge < 0.008) & ((np.floor(bv * 28.0).astype(np.int32) % 2) == 0)
    stitch_v = (dv_edge < 0.008) & ((np.floor(bu * 28.0).astype(np.int32) % 2) == 0)
    stitch_pin = np.where(stitch_u | stitch_v, 1.0, 0.0).astype(np.float32)

    # 3. Organic soft folded-cloth creases & micro-slub variation
    drape_a = _fbm(S, S, 6, 6, 4, 1501)
    drape_b = _fbm(S, S, 16, 14, 3, 1502)
    micro_fuzz = _tile_noise(S, S, 512, 512, 1503)
    fold_wave = 0.5 + 0.5 * np.sin((drape_a * 3.5 + drape_b * 1.4) * math.pi)

    # Neutral high-value warm-white albedo (~0.95 average) -> clean multiplicative runtime tinting!
    base = np.array([0.965, 0.960, 0.952], dtype=np.float32)[None, None, :]
    shade = (
        0.90
        + 0.065 * baffle_dome
        + 0.025 * h_weave
        + 0.025 * (drape_a - 0.5)
        + 0.015 * (micro_fuzz - 0.5)
        - 0.045 * stitch_pin
    )
    alb = base * shade[:, :, None]

    # Rich cavity AO in baffle valleys + weave pores so darker tints still read super plush!
    ao = np.clip(
        0.78 + 0.16 * baffle_dome + 0.06 * h_weave - 0.10 * stitch_pin - 0.04 * (1.0 - fold_wave),
        0.66,
        1.0,
    )
    hgt = np.clip(
        0.16 + 0.44 * baffle_dome + 0.18 * h_weave + 0.16 * fold_wave - 0.12 * stitch_pin,
        0.0,
        1.0,
    )
    rgh = np.clip(0.86 + 0.07 * (1.0 - h_weave) + (drape_a - 0.5) * 0.05, 0.78, 0.95)
    met = np.zeros((S, S), dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=2.2)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.10, 0.99), os.path.join(tex_dir, "duvet_quilt_alb.jpg"), quality=92),
        _save_png(orm, os.path.join(tex_dir, "duvet_quilt_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "duvet_quilt_nrm.png"), max_dim=1024),
    )


def synth_throw_knit_2k(tex_dir: str) -> tuple[str, str, str]:
    """
    2048x2048 NEUTRAL HIGH-VALUE WARM-WHITE chunky ribbed-knit blanket PBR suite!
    Rich V-stitch knit wales + deep tactile ribbing so runtime Godot albedo_color cleanly
    reproduces every crewmember's throw & lumbar accent palette!
    """
    S = 2048
    # Exact integer knit columns (72 wales across X, 128 courses along Y -> periodic seamless!)
    n_wales = 72.0
    n_courses = 128.0
    yy = np.linspace(0.0, n_courses, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, n_wales, S, endpoint=False, dtype=np.float32)[None, :]
    fx = xx - np.floor(xx)
    fy = yy - np.floor(yy)
    iw = np.floor(xx).astype(np.int32)

    # Classic 2x2 ribbed knit: alternating raised knit wales & recessed purl channels
    rib_col = np.where((iw % 4) < 2, 1.0, 0.52).astype(np.float32)
    # Chunky chevron V-loop yarn stitch profile
    v_shift = np.abs(fx - 0.5) * 1.45
    loop_y = 0.5 + 0.5 * np.cos((fy + v_shift) * math.tau)
    loop_x = np.power(np.sin(fx * math.pi), 0.65)
    yarn_twist = 0.88 + 0.12 * np.sin((fx * 5.0 + fy * 3.0) * math.tau)
    k_h = np.clip(loop_y * loop_x * rib_col * yarn_twist, 0.0, 1.0)

    macro = _fbm(S, S, 8, 8, 4, 1601)
    fuzz = _tile_noise(S, S, 512, 512, 1602)

    # Neutral high-value warm-white yarn (~0.92 average) for vibrant clean runtime tinting!
    base = np.array([0.96, 0.955, 0.945], dtype=np.float32)[None, None, :]
    shade = 0.78 + 0.21 * k_h + 0.05 * (macro - 0.5) + 0.04 * (fuzz - 0.5)
    alb = base * shade[:, :, None]

    ao = np.clip(0.56 + 0.44 * k_h, 0.48, 1.0)
    # Clean periodic knit-stitch relief in normal map (fuzz stays in albedo/roughness -> ultra-clean lossless PNG!)
    hgt = np.clip(0.12 + 0.82 * k_h + 0.06 * macro, 0.0, 1.0)
    rgh = np.clip(0.89 + 0.07 * (1.0 - k_h) + (fuzz - 0.5) * 0.04, 0.82, 0.97)
    met = np.zeros((S, S), dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=3.0)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.10, 0.99), os.path.join(tex_dir, "throw_knit_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "throw_knit_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "throw_knit_nrm.png"), max_dim=1024),
    )


def synth_steel_brushed_2k(tex_dir: str) -> tuple[str, str, str]:
    """512x512 brushed 316L stainless steel for aerospace drawer bar handles."""
    S = 512
    brush = _tile_noise(S, S, 256, 12, 1701)
    fine = _tile_noise(S, S, 256, 32, 1702)
    macro = _fbm(S, S, 4, 4, 3, 1703)

    base = np.array([0.78, 0.80, 0.83], dtype=np.float32)[None, None, :]
    alb = base * (0.94 + 0.08 * brush[:, :, None] + 0.04 * (macro[:, :, None] - 0.5))
    hgt = np.clip(0.5 + (brush - 0.5) * 0.30 + (fine - 0.5) * 0.14, 0.0, 1.0)
    ao = np.full((S, S), 0.98, dtype=np.float32)
    rgh = np.clip(0.27 + (brush - 0.5) * 0.09 + (macro - 0.5) * 0.04, 0.19, 0.38)
    met = np.full((S, S), 0.92, dtype=np.float32)

    nrm = _height_to_normal_gl(hgt, strength=0.85)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.05, 0.97), os.path.join(tex_dir, "steel_brushed_alb.jpg"), quality=92),
        _save_png(orm, os.path.join(tex_dir, "steel_brushed_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "steel_brushed_nrm.png"), max_dim=512),
    )


def ensure_textures_2k(tex_dir: str, force: bool = False) -> dict[str, tuple[str, str, str]]:
    specs = {
        "frame_slate": ("frame_slate", synth_frame_slate_2k),
        "wood_birch": ("wood_birch", synth_wood_birch_2k),
        "headboard_knit": ("headboard_knit", synth_headboard_knit_2k),
        "sheet_linen": ("sheet_linen", synth_sheet_linen_2k),
        "duvet_quilt": ("duvet_quilt", synth_duvet_quilt_2k),
        "throw_knit": ("throw_knit", synth_throw_knit_2k),
        "steel_brushed": ("steel_brushed", synth_steel_brushed_2k),
    }
    out: dict[str, tuple[str, str, str]] = {}
    for key, (pfx, fn) in specs.items():
        paths = (
            os.path.join(tex_dir, f"{pfx}_alb.jpg"),
            os.path.join(tex_dir, f"{pfx}_orm.png"),
            os.path.join(tex_dir, f"{pfx}_nrm.png"),
        )
        if not force and all(os.path.exists(p) for p in paths):
            out[key] = paths
        else:
            print(f"[BedTex] Synthesizing {key} (JPEG q=92 albedo + supersampled lossless PNG normal/ORM)...")
            out[key] = fn(tex_dir)
    return out


# ===========================================================================
# PART 2: BLENDER 5.3.1 PBR MATERIAL BUILDER (7 PACKED MATERIALS)
# ===========================================================================
def _load_packed_image(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_pbr_mat(
    name: str,
    paths: tuple[str, str, str],
    nrm_str: float = 0.85,
    sheen_weight: float = 0.0,
    sheen_roughness: float = 0.55,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_packed_image(paths[0], "sRGB")
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = _load_packed_image(paths[1], "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    ao_grp = bpy.data.node_groups.get("glTF Settings")
    if ao_grp is None:
        ao_grp = bpy.data.node_groups.new("glTF Settings", "ShaderNodeTree")
        ao_grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    ao_node = nt.nodes.new("ShaderNodeGroup")
    ao_node.node_tree = ao_grp
    nt.links.new(sep.outputs["Red"], ao_node.inputs["Occlusion"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = _load_packed_image(paths[2], "Non-Color")
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = nrm_str
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if sheen_weight > 0.0 and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen_weight
        bsdf.inputs["Sheen Roughness"].default_value = sheen_roughness
    return mat


# ===========================================================================
# PART 3: CLEAN GEOMETRY HELPERS (BEVEL BOXES, HANDLES, SUBSURF CUSHIONS)
# ===========================================================================
def _assign_box_uvs(
    bm: bmesh.types.BMesh,
    faces,
    uv_scale: float = 1.6,
    grain_axis: str = "auto",
) -> None:
    """Metric planar box projection for frame/wood/metal parts (seamless tiling)."""
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if grain_axis == "y_long":
                # Grain along Blender Y (= Godot Z, bed length!)
                if az >= max(ax, ay):
                    lp[uv].uv = (c.y * uv_scale, c.x * uv_scale)
                elif ax >= ay:
                    lp[uv].uv = (c.y * uv_scale, c.z * uv_scale)
                else:
                    lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)
            elif grain_axis == "x_long":
                # Grain along Blender X (= Godot X, headboard width!)
                if az >= max(ax, ay):
                    lp[uv].uv = (c.x * uv_scale, c.y * uv_scale)
                elif ay >= ax:
                    lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)
                else:
                    lp[uv].uv = (c.y * uv_scale, c.z * uv_scale)
            else:
                if az >= max(ax, ay):
                    lp[uv].uv = (c.x * uv_scale, c.y * uv_scale)
                elif ax >= ay:
                    lp[uv].uv = (c.y * uv_scale, c.z * uv_scale)
                else:
                    lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)


def add_bevel_box(
    bm: bmesh.types.BMesh,
    size_g: tuple[float, float, float],
    mat_idx: int,
    xf: Matrix,
    bevel: float = 0.006,
    segs: int = 2,
    uv_scale: float = 1.6,
    grain_axis: str = "auto",
    smooth: bool = True,
) -> None:
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sz, sy, 1.0)), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            offset_type="OFFSET",
            segments=segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        all_v = [v for v in (set(verts) | set(bev.get("verts", []))) if v.is_valid]
    else:
        all_v = verts
    faces = list({f for v in all_v for f in v.link_faces if f.is_valid})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    _assign_box_uvs(bm, faces, uv_scale=uv_scale, grain_axis=grain_axis)
    bmesh.ops.transform(bm, matrix=xf, verts=all_v)


def add_cylinder_bm(
    bm: bmesh.types.BMesh,
    radius: float,
    length: float,
    mat_idx: int,
    xf: Matrix,
    segs: int = 12,
    uv_scale: float = 4.0,
) -> None:
    """Cylinder centered at origin, axis along local Blender Z (= Godot Y)."""
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=length,
    )
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces if f.is_valid})
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = abs(f.normal.z) < 0.7
        for lp in f.loops:
            c = lp.vert.co
            ang = math.atan2(c.y, c.x) / math.tau + 0.5
            lp[uv].uv = (c.z * uv_scale, ang * radius * math.tau * uv_scale)
    bmesh.ops.transform(bm, matrix=xf, verts=verts)


def add_bar_handle_side(
    bm: bmesh.types.BMesh,
    side_sign: float,
    face_x: float,
    y_center: float,
    z_center: float,
    bar_len: float,
    mat_idx: int,
) -> None:
    """Brushed stainless aerospace tubular drawer pull handle projecting cleanly along +-X."""
    standoff_len = 0.024
    bar_r = 0.0065
    post_r = 0.0055
    bar_x = face_x + side_sign * standoff_len

    # Main horizontal bar along Godot Z (= Blender Y -> rotate local Z by 90 deg around X)
    xf_bar = Matrix.Translation(gvec(bar_x, y_center, z_center)) @ Matrix.Rotation(
        math.pi * 0.5, 4, "X"
    )
    add_cylinder_bm(bm, bar_r, bar_len, mat_idx, xf_bar, segs=10)

    # Rounded end caps / standoffs along X
    for dz in (-bar_len * 0.38, +bar_len * 0.38):
        xf_post = Matrix.Translation(
            gvec(face_x + side_sign * standoff_len * 0.5, y_center, z_center + dz)
        ) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        add_cylinder_bm(bm, post_r, standoff_len, mat_idx, xf_post, segs=10)
        # Flange washer flush on drawer face
        xf_fl = Matrix.Translation(
            gvec(face_x + side_sign * 0.0025, y_center, z_center + dz)
        ) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        add_cylinder_bm(bm, post_r * 1.45, 0.005, mat_idx, xf_fl, segs=10)


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    parent: bpy.types.Object | None = None,
    triangulate: bool = True,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if triangulate:
        bmesh.ops.triangulate(
            bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY"
        )
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def join_objects_clean(
    objs: list[bpy.types.Object],
    final_name: str,
    parent: bpy.types.Object | None = None,
    triangulate: bool = True,
) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = final_name
    joined.data.name = final_name + "_Mesh"
    if parent is not None:
        joined.parent = parent
    bpy.ops.object.material_slot_remove_unused()
    if triangulate:
        bm = bmesh.new()
        bm.from_mesh(joined.data)
        bmesh.ops.triangulate(
            bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY"
        )
        bm.to_mesh(joined.data)
        bm.free()
        joined.data.update()
    return joined


# ===========================================================================
# PART 4: BED FRAME, TUFTED HEADBOARD, DRAWERS, MATTRESS & PLUSH PILLOWS
# ===========================================================================
def build_bed_frame(
    root: bpy.types.Object,
    mat_slate: bpy.types.Material,
    mat_wood: bpy.types.Material,
    mat_hb_knit: bpy.types.Material,
) -> bpy.types.Object:
    """
    BedFrame_Base:
      - Floor-flush recessed toe-kick plinth (y = 0.000..0.068 m)
      - Chamfered aerospace slate structural platform (1.18 x 0.262 x 1.94 m, y = 0.068..0.330 m)
      - Warm mitered birch/oak perimeter deck rails (y = 0.326..0.358 m)
      - Architectural birch headboard frame (z = +0.920..+0.970 m, y = 0.330..1.045 m)
      - 5-channel sculpted tufted charcoal wool upholstered headboard pad (pure quad Subsurf!)
    """
    bm = bmesh.new()
    M_SLATE, M_WOOD, M_HB = 0, 1, 2

    # 1. Recessed toe-kick plinth (floor-flush y = 0.0000 .. 0.068 m)
    add_bevel_box(
        bm, (1.060, 0.068, 1.820), M_SLATE, gmat_trs(0.0, 0.034, 0.0), bevel=0.004, segs=1, uv_scale=1.2
    )

    # 2. Main structural platform box (1.18 x 0.262 x 1.94 m, y = 0.068 .. 0.330 m)
    add_bevel_box(
        bm, (1.180, 0.262, 1.940), M_SLATE, gmat_trs(0.0, 0.199, 0.0), bevel=0.009, segs=2, uv_scale=1.2
    )

    # Subtle recessed drawer shadow bezel frame on BOTH sides (z in [-0.28, +0.80])
    for side_s in (-1.0, +1.0):
        add_bevel_box(
            bm,
            (0.010, 0.232, 1.084),
            M_SLATE,
            gmat_trs(side_s * 0.588, 0.199, +0.260),
            bevel=0.002,
            segs=1,
            uv_scale=1.2,
        )

    # 3. Warm Architectural Birch Top Perimeter Deck Rails (y = 0.326 .. 0.358 m)
    #    Clean non-coplanar joinery: side rails sit flush inside frame outer face (x_outer = +-0.588)
    #    and butt cleanly into headboard stiles (z in [-0.970, +0.910]) with ZERO coplanar Z-fighting!
    for side_s in (-1.0, +1.0):
        add_bevel_box(
            bm,
            (0.040, 0.032, 1.880),
            M_WOOD,
            gmat_trs(side_s * 0.568, 0.342, -0.030),
            bevel=0.004,
            segs=2,
            uv_scale=1.1,
            grain_axis="y_long",
        )
    # South foot cross-rail (grain along width X, inset cleanly between side rails!)
    add_bevel_box(
        bm,
        (1.098, 0.032, 0.040),
        M_WOOD,
        gmat_trs(0.0, 0.342, -0.950),
        bevel=0.004,
        segs=2,
        uv_scale=1.1,
        grain_axis="x_long",
    )
    # Inner recessed slatted support deck floor (y = 0.328 .. 0.346 m)
    add_bevel_box(
        bm,
        (1.096, 0.018, 1.850),
        M_SLATE,
        gmat_trs(0.0, 0.337, -0.025),
        bevel=0.002,
        segs=1,
        uv_scale=1.0,
    )

    # 4. Architectural Birch Headboard Surround Frame (z in [+0.904, +0.970], y in [0.328, 1.048])
    #    True mortise-style non-overlapping joinery -> ZERO coplanar dark corner slits!
    # Inset backing panel strictly between stiles & below top cap
    add_bevel_box(
        bm,
        (1.094, 0.678, 0.040),
        M_WOOD,
        gmat_trs(0.0, 0.669, +0.948),
        bevel=0.004,
        segs=1,
        uv_scale=1.0,
        grain_axis="x_long",
    )
    # Left & right vertical stiles stopping cleanly right UNDER top cap (y = 0.328..1.008)
    for side_s in (-1.0, +1.0):
        add_bevel_box(
            bm,
            (0.044, 0.680, 0.062),
            M_WOOD,
            gmat_trs(side_s * 0.568, 0.668, +0.939),
            bevel=0.004,
            segs=2,
            uv_scale=1.0,
            grain_axis="auto",
        )
    # Full-width top architectural cap sitting cleanly ON TOP of stiles (y = 1.008..1.048)
    add_bevel_box(
        bm,
        (1.182, 0.040, 0.066),
        M_WOOD,
        gmat_trs(0.0, 1.028, +0.937),
        bevel=0.004,
        segs=2,
        uv_scale=1.0,
        grain_axis="x_long",
    )

    # 5. Seamless Edge-to-Edge 5-Channel Tufted Charcoal Wool Headboard Pad!
    #    Fills the entire birch headboard recess cleanly (x in [-0.546, +0.546], y in [0.435, 1.008])
    #    with 4 crisp tailored vertical channel flutes and ZERO corner gaps!
    _add_tufted_headboard_pad(
        bm,
        mat_idx=M_HB,
        w_total=1.092,
        y0=0.435,
        y1=1.008,
        z_back=+0.928,
        z_front_base=+0.896,
        n_channels=5,
        puff_amp=0.022,
    )

    return finalize_mesh_obj(
        "BedFrame_Base", bm, [mat_slate, mat_wood, mat_hb_knit], parent=root, triangulate=True
    )


def _add_tufted_headboard_pad(
    bm: bmesh.types.BMesh,
    mat_idx: int,
    w_total: float,
    y0: float,
    y1: float,
    z_back: float,
    z_front_base: float,
    n_channels: int = 5,
    puff_amp: float = 0.022,
) -> None:
    """
    Single continuous rectangular tufted headboard cushion with N crisp vertical fluted channels.
    Zero corner gaps against the birch surround frame; metric panel UVs with zero seams!
    """
    uv = bm.loops.layers.uv.verify()
    uv_scale = 2.2
    # Sample 6 columns per vertical channel (sharp groove pinch at each channel boundary!)
    xs_u: list[float] = []
    for ci in range(n_channels):
        c0 = ci / n_channels
        c1 = (ci + 1) / n_channels
        local_ts = [0.0, 0.08, 0.28, 0.50, 0.72, 0.92] if ci < n_channels - 1 else [0.0, 0.08, 0.28, 0.50, 0.72, 0.92, 1.0]
        for lt in local_ts:
            xs_u.append(c0 + lt * (c1 - c0))
    ys_v = [0.0, 0.05, 0.22, 0.50, 0.78, 0.95, 1.0]

    nu, nv = len(xs_u), len(ys_v)
    front_v: list[list[bmesh.types.BMVert]] = [[None] * nv for _ in range(nu)]
    back_v: list[list[bmesh.types.BMVert | None]] = [[None] * nv for _ in range(nu)]

    for i, ux in enumerate(xs_u):
        gx = (ux - 0.5) * w_total
        # Channel local coordinate in [0, 1] within each vertical rib
        ch_pos = (ux * n_channels) % 1.0
        if i == nu - 1:
            ch_pos = 1.0
        # Full convex channel puff with deep tailored tuck valley right at ch_pos = 0 and 1!
        ch_arch = math.pow(max(0.0, math.sin(ch_pos * math.pi)), 0.42)
        for j, vy in enumerate(ys_v):
            gy = y0 + vy * (y1 - y0)
            v_arch = math.pow(max(0.0, math.sin(vy * math.pi)), 0.28)
            # Soft perimeter frame tuck at extreme top/bottom/outer edges
            edge_tuck = smoothstep(0.0, 0.04, vy) * smoothstep(1.0, 0.96, vy)
            gz = z_front_base - puff_amp * ch_arch * (0.25 + 0.75 * v_arch) * (0.35 + 0.65 * edge_tuck)
            front_v[i][j] = bm.verts.new(gvec(gx, gy, gz))
            if i == 0 or i == nu - 1 or j == 0 or j == nv - 1:
                back_v[i][j] = bm.verts.new(gvec(gx, gy, z_back))

    # Front tufted face (facing South -Z -> Blender +Y! Winding CCW from +Y_bl)
    for i in range(nu - 1):
        for j in range(nv - 1):
            f = bm.faces.new((front_v[i][j], front_v[i + 1][j], front_v[i + 1][j + 1], front_v[i][j + 1]))
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                c = lp.vert.co
                lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)

    # Perimeter side walls closing pad flush into birch surround frame
    for i in range(nu - 1):
        # Bottom wall (j = 0) & Top wall (j = nv - 1)
        f_b = bm.faces.new((front_v[i][0], back_v[i][0], back_v[i + 1][0], front_v[i + 1][0]))
        f_t = bm.faces.new((front_v[i][nv - 1], front_v[i + 1][nv - 1], back_v[i + 1][nv - 1], back_v[i][nv - 1]))
        for f in (f_b, f_t):
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                c = lp.vert.co
                lp[uv].uv = (c.x * uv_scale, c.y * uv_scale)
    for j in range(nv - 1):
        # Left wall (i = 0) & Right wall (i = nu - 1)
        f_l = bm.faces.new((front_v[0][j], front_v[0][j + 1], back_v[0][j + 1], back_v[0][j]))
        f_r = bm.faces.new((front_v[nu - 1][j], back_v[nu - 1][j], back_v[nu - 1][j + 1], front_v[nu - 1][j + 1]))
        for f in (f_l, f_r):
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                c = lp.vert.co
                lp[uv].uv = (c.y * uv_scale, c.z * uv_scale)


def build_side_drawer(
    root: bpy.types.Object,
    side_sign: float,
    mat_slate: bpy.types.Material,
    mat_steel: bpy.types.Material,
) -> bpy.types.Object:
    """
    Toggleable under-bed storage drawer on +X (Drawer_PlusX) or -X (Drawer_MinusX).
    Positioned strictly on North half z in [-0.27, +0.79] (clear of Wardrobe-Chest!).
    Built with positive coordinates & outward normals (ZERO negative scale!).
    """
    name = "Drawer_PlusX" if side_sign > 0.0 else "Drawer_MinusX"
    bm = bmesh.new()
    M_SLATE, M_STEEL = 0, 1

    # Drawer front panel: 0.024 thick, 0.214 tall (y = 0.092..0.306), 1.060 long (z = -0.27..+0.79)
    drw_x = side_sign * (0.590 + 0.012)
    add_bevel_box(
        bm,
        (0.024, 0.214, 1.060),
        M_SLATE,
        gmat_trs(drw_x, 0.199, +0.260),
        bevel=0.005,
        segs=2,
        uv_scale=1.2,
    )
    # Recessed decorative horizontal accent line across drawer face
    add_bevel_box(
        bm,
        (0.004, 0.008, 1.020),
        M_STEEL,
        gmat_trs(side_sign * (0.590 + 0.024), 0.276, +0.260),
        bevel=0.001,
        segs=1,
        uv_scale=2.0,
    )
    # Twin brushed stainless bar handles at z = 0.00 and z = +0.52 (centered on drawer z = +0.26)
    face_x = side_sign * (0.590 + 0.024)
    for hz in (-0.26, +0.26):
        add_bar_handle_side(bm, side_sign, face_x, 0.228, +0.260 + hz, 0.155, M_STEEL)

    return finalize_mesh_obj(name, bm, [mat_slate, mat_steel], parent=root, triangulate=True)


def build_subsurf_pillow_or_pad(
    name: str,
    size_g: tuple[float, float, float],
    xf: Matrix,
    mat: bpy.types.Material,
    crown_axis: str = "y_both",
    crown_amp: float = 0.020,
    edge_sharpness: float = 0.65,
    pinch_edge: bool = False,
    cradle_dimple: float = 0.0,
    cradle_shift_x: float = 0.0,
    subsurf_levels: int = 1,
    uv_scale: float = 2.0,
    fluff_seed: float = 0.0,
    coarse_cage: bool = False,
) -> bpy.types.Object:
    """
    Pure-quad Catmull-Clark subdivided pillow / upholstered pad (ZERO pole pinching!).
    Continuous panel UVs mapped cleanly in real-world meters (ZERO visible UV seams!).
    """
    sx, sy, sz = size_g  # Godot (X, Y=height, Z=depth) -> Blender (X=sx, Y=sz, Z=sy)
    bx_h, by_h, bz_h = sx * 0.5, sz * 0.5, sy * 0.5

    bm = bmesh.new()
    t_e = 0.72 + 0.18 * edge_sharpness
    if pinch_edge:
        u_pts = [-1.0, -0.68, 0.0, +0.68, +1.0]
        v_pts = [-1.0, -0.65, 0.0, +0.65, +1.0]
        w_pts = [-1.0, 0.0, +1.0]
    elif coarse_cage:
        u_pts = [-1.0, 0.0, +1.0]
        v_pts = [-1.0, -0.4, +1.0]
        w_pts = [-1.0, 0.0, +1.0]
    else:
        u_pts = [-1.0, -t_e, 0.0, +t_e, +1.0]
        v_pts = [-1.0, -t_e, 0.0, +t_e, +1.0]
        w_pts = [-1.0, -0.60, +0.60, +1.0]

    nu, nv, nw = len(u_pts), len(v_pts), len(w_pts)
    vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

    def pt(ux: float, uy: float, uz: float) -> Vector:
        px = ux * bx_h
        py = uy * by_h
        pz = uz * bz_h

        wx = math.cos(ux * math.pi * 0.49)
        wy = math.cos(uy * math.pi * 0.49)
        w_c = max(0.0, wx * wy)

        if pinch_edge:
            # Plush boutique-hotel sleeping / lumbar pillow: generous loft tapering to tailored gusset seam!
            ear = 1.0 + 0.024 * (ux * ux) * (uy * uy)
            px *= ear
            py *= ear
            belly = math.pow(w_c, 0.38)
            thick_scale = 0.24 + 0.80 * belly
            pz = uz * bz_h * thick_scale
            # Subtle organic hand-fluffed undulation
            if uz > 0.0:
                pz += 0.005 * math.sin(ux * 3.1 + fluff_seed) * math.cos(uy * 2.4) * w_c
            # Ergonomic head-cradle depression for Pillows_Occupied!
            if cradle_dimple > 0.0 and uz > 0.0:
                dx = (ux - cradle_shift_x) / 0.54
                dy = (uy - 0.05) / 0.60
                pz -= cradle_dimple * math.exp(-(dx * dx + dy * dy))
        else:
            # Upholstered pad / tufted channel cushion
            if abs(ux) > 0.99 and abs(uy) > 0.99:
                px *= 0.985
                py *= 0.985
            if crown_axis == "z_neg":
                # Godot -Z is Blender +Y! Puff face toward +Y_bl (Godot -Z)
                wz = math.cos(uz * math.pi * 0.49)
                if uy > 0.0:
                    py += crown_amp * wx * wz * uy
            elif crown_axis == "y_both":
                if uz > 0.0:
                    pz += crown_amp * w_c * uz
                elif uz < 0.0:
                    pz -= crown_amp * 0.4 * w_c * (-uz)

        return Vector((px, py, pz))

    def gv(iu: int, iv: int, iw: int) -> bmesh.types.BMVert:
        k = (iu, iv, iw)
        v = vmap.get(k)
        if v is None:
            v = bm.verts.new(pt(u_pts[iu], v_pts[iv], w_pts[iw]))
            vmap[k] = v
        return v

    for iu in range(nu - 1):
        for iv in range(nv - 1):
            bm.faces.new((gv(iu, iv, nw - 1), gv(iu + 1, iv, nw - 1), gv(iu + 1, iv + 1, nw - 1), gv(iu, iv + 1, nw - 1)))
            bm.faces.new((gv(iu, iv, 0), gv(iu, iv + 1, 0), gv(iu + 1, iv + 1, 0), gv(iu + 1, iv, 0)))
    for iv in range(nv - 1):
        for iw in range(nw - 1):
            bm.faces.new((gv(nu - 1, iv, iw), gv(nu - 1, iv + 1, iw), gv(nu - 1, iv + 1, iw + 1), gv(nu - 1, iv, iw + 1)))
            bm.faces.new((gv(0, iv, iw), gv(0, iv, iw + 1), gv(0, iv + 1, iw + 1), gv(0, iv + 1, iw)))
    for iu in range(nu - 1):
        for iw in range(nw - 1):
            bm.faces.new((gv(iu, nv - 1, iw), gv(iu, nv - 1, iw + 1), gv(iu + 1, nv - 1, iw + 1), gv(iu + 1, nv - 1, iw)))
            bm.faces.new((gv(iu, 0, iw), gv(iu + 1, 0, iw), gv(iu + 1, 0, iw + 1), gv(iu, 0, iw + 1)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = subsurf_levels
    mod.render_levels = subsurf_levels
    mod.uv_smooth = "PRESERVE_CORNERS"

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

    # Continuous zero-seam panel UVs in local cushion space, then apply world transform!
    bm_p = bmesh.new()
    bm_p.from_mesh(obj.data)
    uv = bm_p.loops.layers.uv.verify()
    for f in bm_p.faces:
        f.smooth = True
        for lp in f.loops:
            c = lp.vert.co
            if crown_axis == "z_neg":
                lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)
            else:
                lp[uv].uv = (c.x * uv_scale, c.y * uv_scale)
    bmesh.ops.transform(bm_p, matrix=xf, verts=bm_p.verts)
    bm_p.to_mesh(obj.data)
    bm_p.free()
    obj.data.update()
    return obj


def build_mattress_fitted_sheet(
    root: bpy.types.Object,
    mat_sheet: bpy.types.Material,
) -> bpy.types.Object:
    """
    Mattress_FittedSheet:
      - Seamless softly rounded quilted mattress wrapped taut in crisp fitted linen sheet.
      - Exact y_top = 0.490 m (verified vertex-exact!).
      - Spans x in [-0.562, +0.562], z in [-0.932, +0.892], y in [0.340, 0.490].
      - Continuous metric top-sheet UVs wrapping smoothly down the sides (ZERO visible seams!).
    """
    bm = bmesh.new()
    nx, nz, ny = 14, 20, 4
    hx = 0.562
    z0, z1 = -0.932, +0.884
    y_bot, y_top = 0.340, 0.490
    ymid = 0.5 * (y_bot + y_top)
    hy = 0.5 * (y_top - y_bot)

    # Non-uniform spacing concentrating smooth bevel loops along edges & corners!
    def edge_grid(n: int) -> list[float]:
        # Smooth Chebyshev-like edge concentration without bunching
        pts = []
        for i in range(n + 1):
            t = i / n  # 0..1
            # Gentle S-curve concentrating slightly near 0 and 1
            s = t - 0.065 * math.sin(t * math.tau)
            pts.append(s * 2.0 - 1.0)
        return pts

    us = edge_grid(nx)
    vs = edge_grid(nz)
    ws = [-1.0, -0.72, +0.72, +1.0]
    vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

    def matt_pt(u: float, v: float, w: float) -> Vector:
        # Superellipsoid-free smooth rounded chamfer box (pure quad hexahedral shell!)
        # Round corners softly in XZ (r_corner = 0.048 m) and top/bottom edge (r_edge = 0.026 m)
        rx = u * hx
        rz = 0.5 * (z0 + z1) + v * 0.5 * (z1 - z0)
        ry = ymid + w * hy

        # Soft vertical corner rounding in XZ
        au, av = abs(u), abs(v)
        if au > 0.88 and av > 0.88:
            cu = (au - 0.88) / 0.12
            cv = (av - 0.88) / 0.12
            r2 = cu * cu + cv * cv
            if r2 > 1.0:
                sc = 1.0 / math.sqrt(r2)
                au_n = 0.88 + 0.12 * cu * sc
                av_n = 0.88 + 0.12 * cv * sc
                rx = math.copysign(au_n * hx, u)
                rz = 0.5 * (z0 + z1) + math.copysign(av_n * 0.5 * (z1 - z0), v)

        # Soft mattress top/bottom shoulder tuck (keeps central top strictly flat at y = 0.490 m!)
        aw = abs(w)
        edge_d = max(au, av)
        if aw > 0.65 and edge_d > 0.88:
            t_sh = smoothstep(0.88, 1.0, edge_d) * smoothstep(0.65, 1.0, aw)
            # Tuck corners inward slightly and lower top edge softly by 1.4 cm along outer rim
            rx *= 1.0 - 0.016 * t_sh
            rz_c = 0.5 * (z0 + z1)
            rz = rz_c + (rz - rz_c) * (1.0 - 0.010 * t_sh)
            if w > 0.0:
                ry -= 0.014 * t_sh
            else:
                ry += 0.010 * t_sh

        # Subtle taut hospital-corner tension crease & whisper-soft linen ripple (<= 1.5 mm, never above 0.490!)
        if w > 0.95:
            ripple = (
                -0.0012
                * (1.0 + math.sin(rx * 11.0 + rz * 7.0) * math.cos(rz * 5.0 - rx * 4.0))
                * smoothstep(0.95, 0.65, edge_d)
            )
            ry = min(y_top, ry + ripple)
        elif abs(w) < 0.85 and edge_d > 0.96:
            # Subtle vertical tautness ripple near corners
            corner_t = smoothstep(0.75, 0.99, min(au, av))
            tuck = 0.003 * corner_t * math.sin(w * 4.5 + au * 6.0)
            rx -= math.copysign(tuck, u)

        return gvec(rx, ry, rz)

    def gv(iu: int, iv: int, iw: int) -> bmesh.types.BMVert:
        k = (iu, iv, iw)
        vt = vmap.get(k)
        if vt is None:
            vt = bm.verts.new(matt_pt(us[iu], vs[iv], ws[iw]))
            vmap[k] = vt
        return vt

    nu, nv, nw = len(us), len(vs), len(ws)
    for iu in range(nu - 1):
        for iv in range(nv - 1):
            bm.faces.new((gv(iu, iv, nw - 1), gv(iu + 1, iv, nw - 1), gv(iu + 1, iv + 1, nw - 1), gv(iu, iv + 1, nw - 1)))
            bm.faces.new((gv(iu, iv, 0), gv(iu, iv + 1, 0), gv(iu + 1, iv + 1, 0), gv(iu + 1, iv, 0)))
    for iv in range(nv - 1):
        for iw in range(nw - 1):
            bm.faces.new((gv(nu - 1, iv, iw), gv(nu - 1, iv + 1, iw), gv(nu - 1, iv + 1, iw + 1), gv(nu - 1, iv, iw + 1)))
            bm.faces.new((gv(0, iv, iw), gv(0, iv, iw + 1), gv(0, iv + 1, iw + 1), gv(0, iv + 1, iw)))
    for iu in range(nu - 1):
        for iw in range(nw - 1):
            bm.faces.new((gv(iu, nv - 1, iw), gv(iu, nv - 1, iw + 1), gv(iu + 1, nv - 1, iw + 1), gv(iu + 1, nv - 1, iw)))
            bm.faces.new((gv(iu, 0, iw), gv(iu + 1, 0, iw), gv(iu + 1, 0, iw + 1), gv(iu, 0, iw + 1)))

    # Continuous wrap-over sheet UVs: extend top sheet coordinates seamlessly down sides by arc distance!
    uv = bm.loops.layers.uv.verify()
    uv_scale = 2.0
    for f in bm.faces:
        f.smooth = True
        f.material_index = 0
        for lp in f.loops:
            c = lp.vert.co  # Blender (gx, -gz, gy)
            drop = max(0.0, y_top - c.z)
            # Push UV gently outward along radial direction as surface drops down the sides -> 0 UV seams!
            dx = c.x
            dy = c.y
            r = math.hypot(dx, dy)
            if r > 1e-5:
                u_c = dx + (dx / r) * drop * 0.92
                v_c = dy + (dy / r) * drop * 0.92
            else:
                u_c, v_c = dx, dy
            lp[uv].uv = (u_c * uv_scale, v_c * uv_scale)

    return finalize_mesh_obj("Mattress_FittedSheet", bm, [mat_sheet], parent=root, triangulate=True)


def build_pillows_made(
    root: bpy.types.Object,
    mat_sheet: bpy.types.Material,
    mat_throw: bpy.types.Material,
) -> bpy.types.Object:
    """
    Pillows_Made:
      - 2 plush sculpted sleeping pillows neatly propped at z = +0.62..+0.86 m
      - 1 tailored accent lumbar pillow in Mat_Bed_Throw_Knit propped centered in front!
    """
    p_l = build_subsurf_pillow_or_pad(
        "Pillow_Made_L",
        size_g=(0.495, 0.172, 0.340),
        xf=gmat_trs(-0.268, 0.580, +0.695, rx_deg=+23.0, ry_deg=+3.5, rz_deg=0.0),
        mat=mat_sheet,
        pinch_edge=True,
        subsurf_levels=1,
        uv_scale=2.2,
        fluff_seed=1.1,
    )
    p_r = build_subsurf_pillow_or_pad(
        "Pillow_Made_R",
        size_g=(0.495, 0.172, 0.340),
        xf=gmat_trs(+0.268, 0.580, +0.695, rx_deg=+23.0, ry_deg=-3.0, rz_deg=0.0),
        mat=mat_sheet,
        pinch_edge=True,
        subsurf_levels=1,
        uv_scale=2.2,
        fluff_seed=2.7,
    )
    lumbar = build_subsurf_pillow_or_pad(
        "Pillow_Made_Lumbar",
        size_g=(0.460, 0.165, 0.155),
        xf=gmat_trs(0.0, 0.568, +0.525, rx_deg=+34.0, ry_deg=+1.5, rz_deg=0.0),
        mat=mat_throw,
        pinch_edge=True,
        subsurf_levels=1,
        uv_scale=1.9,
        fluff_seed=4.2,
    )
    return join_objects_clean([p_l, p_r, lumbar], "Pillows_Made", parent=root, triangulate=True)


def build_pillows_occupied(
    root: bpy.types.Object,
    mat_sheet: bpy.types.Material,
    mat_throw: bpy.types.Material,
) -> bpy.types.Object:
    """
    Pillows_Occupied:
      - 2 softer, flatter sleeping pillows with a gentle ergonomic head cradle depression
        centered around (x = 0.0, z = +0.72 m, y_cradle = 0.545 m) so a sleeping NPC's
        head nestles cleanly into the pillow with ZERO clipping!
      - Accent lumbar pillow tucked cleanly aside on the outer North corner (clear of head!).
    """
    # Primary head-cradling pillow centered right under sleeping NPC head (x = 0.0, z = +0.715 m)
    # Top uncompressed height ~ 0.598 m, cradle dip -0.053 m -> y_cradle = 0.545 m!
    p_main = build_subsurf_pillow_or_pad(
        "Pillow_Occ_Main",
        size_g=(0.550, 0.118, 0.325),
        xf=gmat_trs(+0.015, 0.542, +0.705, rx_deg=+3.5, ry_deg=-2.0, rz_deg=0.0),
        mat=mat_sheet,
        pinch_edge=True,
        cradle_dimple=0.048,
        cradle_shift_x=-0.03,
        subsurf_levels=1,
        uv_scale=2.2,
        fluff_seed=5.3,
    )
    # Second softer pillow slightly angled beside against headboard (stays strictly z <= 0.884 m!)
    p_back = build_subsurf_pillow_or_pad(
        "Pillow_Occ_Back",
        size_g=(0.460, 0.105, 0.285),
        xf=gmat_trs(-0.275, 0.538, +0.720, rx_deg=+10.0, ry_deg=+9.0, rz_deg=0.0),
        mat=mat_sheet,
        pinch_edge=True,
        cradle_dimple=0.018,
        cradle_shift_x=+0.55,
        subsurf_levels=1,
        uv_scale=2.2,
        fluff_seed=6.1,
    )
    # Lumbar pillow tucked cleanly aside at corner (x = +0.415, z = +0.705 -> clear of head & headboard!)
    lumbar_side = build_subsurf_pillow_or_pad(
        "Pillow_Occ_LumbarSide",
        size_g=(0.320, 0.112, 0.140),
        xf=gmat_trs(+0.415, 0.544, +0.705, rx_deg=+14.0, ry_deg=-62.0, rz_deg=0.0),
        mat=mat_throw,
        pinch_edge=True,
        subsurf_levels=1,
        uv_scale=1.9,
        fluff_seed=7.4,
    )
    return join_objects_clean(
        [p_main, p_back, lumbar_side], "Pillows_Occupied", parent=root, triangulate=True
    )


# ===========================================================================
# PART 5: CONTINUOUS ZERO-SEAM PARAMETRIC SCULPTED CLOTH ENGINE
# ===========================================================================
def drape_over_bed(
    sx: float,
    sz: float,
    y_top_base: float = 0.490,
    w_flat: float = 0.520,
    z_flat_s: float = -0.890,
    r_edge: float = 0.056,
    flare_rate: float = 0.15,
    ripple_amp: float = 0.008,
    ripple_freq: float = 11.0,
    ripple_phase: float = 0.0,
    max_abs_x: float = 0.626,
    min_z: float = -0.968,
) -> tuple[float, float, float, float]:
    """
    C^1-continuous arc-length cloth drape over the mattress top, rounded shoulders,
    BOTH side skirts, South foot skirt, and smooth quarter-torus South corners!
    Returns (gx, gy, gz, d_hang) where d_hang > 0 on vertical hanging skirts.
    """
    ox = max(0.0, abs(sx) - w_flat)
    oz = max(0.0, z_flat_s - sz)
    r_over = math.hypot(ox, oz)

    if r_over <= 1e-6:
        return (sx, y_top_base, sz, 0.0)

    dx_dir = math.copysign(ox / r_over, sx) if ox > 1e-7 else 0.0
    dz_dir = (-oz / r_over) if oz > 1e-7 else 0.0
    arc_turn = 0.5 * math.pi * r_edge

    if r_over <= arc_turn:
        th = r_over / r_edge
        horiz = r_edge * math.sin(th)
        drop = r_edge * (1.0 - math.cos(th))
        d_hang = 0.0
    else:
        d_hang = r_over - arc_turn
        # Soft vertical gravity flute waves growing gracefully down the hanging skirt!
        skirt_ang = math.atan2(sz, sx)
        flute = (
            ripple_amp
            * smoothstep(0.0, 0.14, d_hang)
            * (
                0.65 * math.sin(sz * ripple_freq + ripple_phase + (0.8 if sx > 0 else 0.0))
                + 0.35 * math.cos(skirt_ang * 14.0 + ripple_phase)
            )
        )
        horiz = r_edge + flare_rate * d_hang + flute
        drop = r_edge + d_hang

    cx = max(-w_flat, min(w_flat, sx))
    cz = max(z_flat_s, sz)
    gx = cx + dx_dir * horiz
    gz = cz + dz_dir * horiz
    gy = y_top_base - drop

    # Strict clearance guard so side drapes NEVER clip outer berth wall at x = +-0.66 m!
    if abs(gx) > max_abs_x:
        gx = math.copysign(max_abs_x, gx)
    if gz < min_z:
        gz = min_z
    return (gx, gy, gz, d_hang)


def _compute_grid_normals(pts: list[list[Vector]]) -> list[list[Vector]]:
    nu = len(pts)
    nv = len(pts[0])
    nrms: list[list[Vector]] = [[Vector((0, 0, 1)) for _ in range(nv)] for _ in range(nu)]
    for i in range(nu):
        i0 = max(0, i - 1)
        i1 = min(nu - 1, i + 1)
        for j in range(nv):
            j0 = max(0, j - 1)
            j1 = min(nv - 1, j + 1)
            du = pts[i1][j] - pts[i0][j]
            dv = pts[i][j1] - pts[i][j0]
            # Blender coords: +i is +X_bl (+gx), +j is -Y_bl (+gz), so du x dv points -Z_bl;
            # thus dv x du points +Z_bl (+gy UP)!
            n = dv.cross(du)
            if n.length_squared > 1e-12:
                n.normalize()
            else:
                n = Vector((0.0, 0.0, 1.0))
            nrms[i][j] = n
    return nrms


def emit_solidified_cloth_surface(
    bm: bmesh.types.BMesh,
    mid_pts: list[list[Vector]],
    uv_grid: list[list[tuple[float, float]]],
    thick_grid: list[list[float]],
    mat_top: int,
    mat_bot: int | None = None,
    full_underside: bool = False,
    tuck_rings: int = 2,
) -> None:
    """
    Emits a watertight, plushly rounded-hem 3D cloth sheet into `bm` from a parametric
    mid-surface grid `mid_pts[i][j]` with exact continuous arc-length UVs `uv_grid[i][j]`!
    - Top face uses `mat_top`; underside face uses `mat_bot` (defaults to `mat_top`).
    - Rounded 1-step beveled hem lip around the entire perimeter (zero paper-thin edges!).
    - When `full_underside=False`, emits a `tuck_rings`-deep tucked underside return border
      to keep visual solidity from every angle while saving thousands of hidden interior tris!
    """
    if mat_bot is None:
        mat_bot = mat_top
    nu = len(mid_pts)
    nv = len(mid_pts[0])
    nrms = _compute_grid_normals(mid_pts)
    uv_layer = bm.loops.layers.uv.verify()

    # Build top vertex grid
    top_v: list[list[bmesh.types.BMVert]] = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            # Taper thickness gently near the very edge for a soft tailored hem roll!
            ed_i = min(i, nu - 1 - i)
            ed_j = min(j, nv - 1 - j)
            ed = min(ed_i, ed_j)
            ht = 0.5 * thick_grid[i][j] * (0.48 if ed == 0 else (0.86 if ed == 1 else 1.0))
            top_v[i][j] = bm.verts.new(mid_pts[i][j] + nrms[i][j] * ht)

    # Emit top surface quads (CCW looking from +normal -> (i,j), (i,j+1), (i+1,j+1), (i+1,j) since dv x du = +N!)
    for i in range(nu - 1):
        for j in range(nv - 1):
            f = bm.faces.new((top_v[i][j], top_v[i][j + 1], top_v[i + 1][j + 1], top_v[i + 1][j]))
            f.material_index = mat_top
            f.smooth = True
            uvs = (uv_grid[i][j], uv_grid[i][j + 1], uv_grid[i + 1][j + 1], uv_grid[i + 1][j])
            for lp, uvc in zip(f.loops, uvs):
                lp[uv_layer].uv = uvc

    # Build underside vertices (either full grid OR perimeter tuck band of `tuck_rings` rings)
    def is_border_zone(i: int, j: int) -> bool:
        if full_underside:
            return True
        return min(i, nu - 1 - i, j, nv - 1 - j) <= tuck_rings

    bot_v: list[list[bmesh.types.BMVert | None]] = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            if is_border_zone(i, j):
                ed = min(i, nu - 1 - i, j, nv - 1 - j)
                ht = 0.5 * thick_grid[i][j] * (0.48 if ed == 0 else (0.86 if ed == 1 else 1.0))
                bot_v[i][j] = bm.verts.new(mid_pts[i][j] - nrms[i][j] * ht)

    # Emit underside quads (reversed winding so outward normal faces -N!)
    for i in range(nu - 1):
        for j in range(nv - 1):
            v00 = bot_v[i][j]
            v10 = bot_v[i + 1][j]
            v11 = bot_v[i + 1][j + 1]
            v01 = bot_v[i][j + 1]
            if v00 and v10 and v11 and v01:
                f = bm.faces.new((v00, v10, v11, v01))
                f.material_index = mat_bot
                f.smooth = True
                uvs = (uv_grid[i][j], uv_grid[i + 1][j], uv_grid[i + 1][j + 1], uv_grid[i][j + 1])
                for lp, uvc in zip(f.loops, uvs):
                    lp[uv_layer].uv = uvc

    # Emit rounded outer hem lip connecting top perimeter -> mid-hem puffed edge -> bottom perimeter!
    # Walk perimeter in consistent CCW order around the (i, j) grid:
    perim: list[tuple[int, int, int, int]] = []  # (i, j, out_di, out_dj)
    for i in range(nu - 1):
        perim.append((i, 0, 0, -1))
    for j in range(nv - 1):
        perim.append((nu - 1, j, +1, 0))
    for i in range(nu - 1, 0, -1):
        perim.append((i, nv - 1, 0, +1))
    for j in range(nv - 1, 0, -1):
        perim.append((0, j, -1, 0))

    n_p = len(perim)
    mid_hem_v: list[bmesh.types.BMVert] = []
    for (i, j, odi, odj) in perim:
        # Compute outward tangent in cloth plane for a plump rolled hem lip!
        ii = max(0, min(nu - 1, i - odi))
        jj = max(0, min(nv - 1, j - odj))
        out_dir = mid_pts[i][j] - mid_pts[ii][jj]
        if out_dir.length_squared > 1e-12:
            out_dir.normalize()
        else:
            out_dir = Vector((0.0, 0.0, 0.0))
        lip_push = 0.30 * thick_grid[i][j]
        mid_hem_v.append(bm.verts.new(mid_pts[i][j] + out_dir * lip_push))

    for k in range(n_p):
        kn = (k + 1) % n_p
        i0, j0, _, _ = perim[k]
        i1, j1, _, _ = perim[kn]
        t0, t1 = top_v[i0][j0], top_v[i1][j1]
        m0, m1 = mid_hem_v[k], mid_hem_v[kn]
        b0, b1 = bot_v[i0][j0], bot_v[i1][j1]
        uv0, uv1 = uv_grid[i0][j0], uv_grid[i1][j1]

        # Upper hem bevel strip (mat_top)
        f_up = bm.faces.new((t0, t1, m1, m0))
        f_up.material_index = mat_top
        f_up.smooth = True
        for lp, uvc in zip(f_up.loops, (uv0, uv1, uv1, uv0)):
            lp[uv_layer].uv = uvc

        # Lower hem bevel strip (mat_bot)
        f_dn = bm.faces.new((m0, m1, b1, b0))
        f_dn.material_index = mat_bot
        f_dn.smooth = True
        for lp, uvc in zip(f_dn.loops, (uv0, uv1, uv1, uv0)):
            lp[uv_layer].uv = uvc


def _build_foot_throw_into_bm(
    bm: bmesh.types.BMesh,
    mat_idx: int,
    z_s: float = -0.905,
    z_n: float = -0.575,
    half_w: float = 0.805,
    y_offset_fn=None,
    skew_angle_deg: float = 0.0,
    rumple_amp: float = 0.0,
    nu: int = 34,
    nv: int = 12,
    uv_scale: float = 1.65,
) -> None:
    """
    Single continuous ribbed-knit foot throw draped smoothly over top of duvet AND down BOTH
    sides (ZERO separate side-drop blobs, ZERO UV seams!).
    """
    pts: list[list[Vector]] = []
    uvs: list[list[tuple[float, float]]] = []
    thks: list[list[float]] = []

    z_mid = 0.5 * (z_s + z_n)
    skew_tan = math.tan(math.radians(skew_angle_deg))

    for i in range(nu):
        u = -1.0 + 2.0 * (i / (nu - 1))
        sx = u * half_w
        col_pts: list[Vector] = []
        col_uvs: list[tuple[float, float]] = []
        col_thk: list[float] = []
        for j in range(nv):
            v = j / (nv - 1)
            sz_raw = z_s + v * (z_n - z_s)
            # Optional casual diagonal skew + wavy edges for MessyUnmade!
            sz = sz_raw + sx * skew_tan
            if rumple_amp > 0.0:
                sz += rumple_amp * 0.65 * math.sin(sx * 4.5 + v * 2.2)
            # Clamp inside mattress foot slightly so throw drapes cleanly on top & sides
            gx, gy, gz, d_hang = drape_over_bed(
                sx,
                sz,
                y_top_base=0.532,
                w_flat=0.530,
                z_flat_s=-0.896,
                r_edge=0.066,
                flare_rate=0.11,
                ripple_amp=0.006 + rumple_amp * 0.25,
                ripple_freq=14.0,
                ripple_phase=1.3,
                max_abs_x=0.620,
                min_z=-0.964,
            )
            # Sit cleanly proud above the duvet surface (zero Z-fighting!)
            extra_y = y_offset_fn(gx, gz, d_hang) if y_offset_fn is not None else 0.0
            # Soft knitted wave & hem fullness
            wave = (
                0.004 * math.sin(sx * 9.0 + sz * 5.0)
                + rumple_amp * (0.55 * math.sin(sx * 5.2 - sz * 6.5) + 0.45 * math.cos(sx * 3.1 + sz * 8.0))
            ) * (1.0 - smoothstep(0.0, 0.14, d_hang))
            gy += extra_y + wave
            if d_hang > 0.0:
                # Offset outward horizontally on side skirts by ~9 mm so throw wraps cleanly OVER duvet skirt!
                push = 0.009 * smoothstep(0.0, 0.05, d_hang)
                gx = math.copysign(min(0.625, abs(gx) + push), gx)

            col_pts.append(gvec(gx, gy, gz))
            col_uvs.append((sx * uv_scale, (sz_raw - z_mid) * uv_scale))
            col_thk.append(0.015)
        pts.append(col_pts)
        uvs.append(col_uvs)
        thks.append(col_thk)

    emit_solidified_cloth_surface(bm, pts, uvs, thks, mat_top=mat_idx, mat_bot=mat_idx, full_underside=False, tuck_rings=1)


def _build_top_sheet_cuff_into_bm(
    bm: bmesh.types.BMesh,
    mat_idx: int,
    z_s: float = +0.305,
    z_n: float = +0.470,
    half_w: float = 0.775,
    y_offset_fn=None,
    nu: int = 34,
    nv: int = 10,
    uv_scale: float = 2.0,
) -> None:
    """
    Crisp folded-over white cotton top-sheet cuff hugging cleanly over the North edge of
    the duvet and wrapping continuously down both draped sides (zero seam / zero Z-fighting!).
    """
    pts: list[list[Vector]] = []
    uvs: list[list[tuple[float, float]]] = []
    thks: list[list[float]] = []

    for i in range(nu):
        u = -1.0 + 2.0 * (i / (nu - 1))
        sx = u * half_w
        col_pts: list[Vector] = []
        col_uvs: list[tuple[float, float]] = []
        col_thk: list[float] = []
        for j in range(nv):
            v = j / (nv - 1)  # 0 = South edge over duvet, 1 = North edge hugging mattress
            sz = z_s + v * (z_n - z_s)
            gx, gy, gz, d_hang = drape_over_bed(
                sx,
                sz,
                y_top_base=0.526,
                w_flat=0.530,
                z_flat_s=-0.896,
                r_edge=0.065,
                flare_rate=0.10,
                ripple_amp=0.005,
                ripple_freq=10.5,
                ripple_phase=0.4,
                max_abs_x=0.618,
                min_z=-0.962,
            )
            extra_y = y_offset_fn(gx, gz, d_hang) if y_offset_fn is not None else 0.0
            # Soft rounded fold crest across the cuff, tucking smoothly toward mattress at North edge (v -> 1)!
            crest = 0.011 * math.sin(v * math.pi)
            north_tuck = -0.022 * smoothstep(0.68, 1.0, v) * (1.0 - smoothstep(0.0, 0.12, d_hang))
            gy += extra_y + crest + north_tuck
            if d_hang > 0.0:
                push = 0.008 * smoothstep(0.0, 0.05, d_hang)
                gx = math.copysign(min(0.623, abs(gx) + push), gx)

            col_pts.append(gvec(gx, gy, gz))
            col_uvs.append((sx * uv_scale, sz * uv_scale))
            col_thk.append(0.012)
        pts.append(col_pts)
        uvs.append(col_uvs)
        thks.append(col_thk)

    emit_solidified_cloth_surface(bm, pts, uvs, thks, mat_top=mat_idx, mat_bot=mat_idx, full_underside=False, tuck_rings=1)


# ===========================================================================
# PART 6: THE 4 SCULPTED INTERACTIVE BEDDING STATES (SINGLE SEAMLESS MESH EACH!)
# ===========================================================================
def build_bedding_made(
    root: bpy.types.Object,
    mat_duvet: bpy.types.Material,
    mat_sheet: bpy.types.Material,
    mat_throw: bpy.types.Material,
) -> bpy.types.Object:
    """
    State 1 — Bedding_Made:
      Crisp hotel-made bed: continuous smooth quilted duvet (z in [-0.96, +0.44]) draping
      gracefully over both sides & South foot + crisp turned-down white linen cuff +
      neatly folded ribbed-knit foot throw draped continuously down both sides!
    """
    bm = bmesh.new()
    M_DUVET, M_SHEET, M_THROW = 0, 1, 2

    # 1. Continuous Main Duvet Sheet (drapes cleanly outside birch rail x = +-0.588 down to y ~ 0.31 m!)
    nu, nv = 30, 24
    half_w = 0.752
    sz_s, sz_n = -1.045, +0.435  # South wraps smoothly over mattress foot with zero dangling corner point!
    uv_scale = 1.15

    pts: list[list[Vector]] = []
    uvs: list[list[tuple[float, float]]] = []
    thks: list[list[float]] = []

    for i in range(nu):
        u = -1.0 + 2.0 * (i / (nu - 1))
        sx = u * half_w
        col_pts: list[Vector] = []
        col_uvs: list[tuple[float, float]] = []
        col_thk: list[float] = []
        for j in range(nv):
            v = j / (nv - 1)
            sz = sz_s + v * (sz_n - sz_s)
            gx, gy, gz, d_hang = drape_over_bed(
                sx,
                sz,
                y_top_base=0.514,
                w_flat=0.530,
                z_flat_s=-0.896,
                r_edge=0.062,
                flare_rate=0.10,
                ripple_amp=0.004,
                ripple_freq=10.0,
                ripple_phase=0.2,
                max_abs_x=0.616,
                min_z=-0.960,
            )
            # Subtle plush duvet loft & whisper-soft organic hand-smoothed ripple across top
            top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
            loft = (
                0.015 * math.cos(min(1.0, abs(sx) / 0.56) * math.pi * 0.45)
                + 0.004 * math.sin(sx * 5.2 + sz * 3.8)
                + 0.0025 * math.cos(sx * 8.5 - sz * 6.0)
            ) * top_w
            gy += loft
            col_pts.append(gvec(gx, gy, gz))
            col_uvs.append((sx * uv_scale, sz * uv_scale))
            # Soft quilted loft thickness: 2.5 cm on mattress top, 1.6 cm on hanging skirts
            col_thk.append(0.016 + 0.009 * top_w)
        pts.append(col_pts)
        uvs.append(col_uvs)
        thks.append(col_thk)

    emit_solidified_cloth_surface(bm, pts, uvs, thks, mat_top=M_DUVET, mat_bot=M_SHEET, full_underside=False, tuck_rings=1)

    # 2. Crisp Turned-Down White Top Sheet Cuff (z in [+0.31, +0.47])
    _build_top_sheet_cuff_into_bm(
        bm,
        mat_idx=M_SHEET,
        z_s=+0.310,
        z_n=+0.472,
        half_w=0.738,
        y_offset_fn=lambda gx, gz, dh: 0.014 * (1.0 - smoothstep(0.0, 0.08, dh)),
        nu=26,
        nv=7,
    )

    # 3. Neatly Folded Ribbed-Knit Foot Throw (z in [-0.90, -0.57], hangs slightly deeper clear of drawer!)
    _build_foot_throw_into_bm(
        bm,
        mat_idx=M_THROW,
        z_s=-0.900,
        z_n=-0.575,
        half_w=0.785,
        y_offset_fn=lambda gx, gz, dh: 0.016 * (1.0 - smoothstep(0.0, 0.08, dh)),
        nu=26,
        nv=8,
    )

    return finalize_mesh_obj(
        "Bedding_Made", bm, [mat_duvet, mat_sheet, mat_throw], parent=root, triangulate=True
    )


def build_bedding_folded_back(
    root: bpy.types.Object,
    mat_duvet: bpy.types.Material,
    mat_sheet: bpy.types.Material,
    mat_throw: bpy.types.Material,
) -> bpy.types.Object:
    """
    State 2 — Bedding_FoldedBack:
      Inviting hotel turn-down bed with a RAZOR-CLEAN CREASE-ALIGNED parametric quad grid!
      Row j_fold follows the exact diagonal fold line z_fold(sx) so ZERO sawtooth zigzag
      edges ever appear along the 180-deg rolled duvet crease. Rolls smoothly around 4 roll
      loops turning the crisp white inner sheet lining (Mat_Bed_Sheet_Linen) face-up on the
      folded triangular lapel while revealing the smooth fitted mattress sheet underneath!
    """
    bm = bmesh.new()
    M_DUVET, M_SHEET, M_THROW = 0, 1, 2

    nu = 32
    n_body = 14   # rows 0..13: South foot -> exact diagonal fold line (row 13 = fold start!)
    n_roll = 5    # rows 14..18: smooth 180-deg cylindrical roll (phi = pi/5..pi)
    n_flap = 8    # rows 19..26: folded-back lapel resting softly over the duvet!
    nv = n_body + n_roll + n_flap  # 27 rows total
    half_w = 0.752
    sz_s, sz_n = -1.045, +0.455
    uv_scale = 1.15

    # Diagonal fold curve z_fold(sx): sweeps from (-0.54, -0.27) across center (0, +0.12) to (+0.465, +0.455)
    slope = 0.72
    inv_len = 1.0 / math.hypot(1.0, slope)
    nfx = -slope * inv_len   # -0.584 (points North-West into folded corner)
    nfz = +1.0 * inv_len     # +0.811

    pts: list[list[Vector]] = []
    uvs: list[list[tuple[float, float]]] = []
    thks: list[list[float]] = []

    for i in range(nu):
        u = -1.0 + 2.0 * (i / (nu - 1))
        sx = u * half_w
        # Smooth diagonal fold curve clamped cleanly at North duvet edge sz_n!
        z_fold_raw = 0.12 + slope * sx + 0.012 * math.sin(sx * 3.8 + 0.2)
        z_fold = min(sz_n, max(sz_s + 0.40, z_fold_raw))
        l_flap = max(0.0, sz_n - z_fold)  # Flat cloth length past the fold line along +Z
        d_max = l_flap * nfz              # Exact perpendicular distance past diagonal fold line!

        # Smooth plush roll radius that tapers to 0 cleanly right at the hinge corner!
        r_roll = 0.025 * smoothstep(0.0, 0.14, d_max)
        arc_roll = math.pi * r_roll
        d_flat_flap = max(0.0, d_max - arc_roll)

        col_pts: list[Vector] = []
        col_uvs: list[tuple[float, float]] = []
        col_thk: list[float] = []

        for j in range(nv):
            if j < n_body:
                # 1. Unfolded lower/right body: runs smoothly from sz_s up to exact diagonal fold line z_fold!
                t_b = j / (n_body - 1)  # 0 .. 1 (1 == exact fold line!)
                sz_orig = sz_s + t_b * (z_fold - sz_s)
                gx, gy, gz, d_hang = drape_over_bed(
                    sx,
                    sz_orig,
                    y_top_base=0.514,
                    w_flat=0.530,
                    z_flat_s=-0.896,
                    r_edge=0.062,
                    flare_rate=0.10,
                    ripple_amp=0.004,
                    ripple_freq=10.5,
                    ripple_phase=0.5,
                    max_abs_x=0.616,
                    min_z=-0.960,
                )
                top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
                near_fold = smoothstep(0.68, 1.0, t_b) * smoothstep(0.0, 0.12, d_max) * top_w
                loft = (
                    0.014 * math.cos(min(1.0, abs(sx) / 0.56) * math.pi * 0.45)
                    + 0.004 * near_fold * math.sin(sx * 9.5)
                ) * top_w
                gy += loft
                thk = 0.016 + 0.008 * top_w
                col_pts.append(gvec(gx, gy, gz))
                col_uvs.append((sx * uv_scale, sz_orig * uv_scale))
                col_thk.append(thk)
            elif j < n_body + n_roll:
                # 2. Smooth 180-deg cylindrical roll right along the diagonal crease (ZERO sawtooth!)
                #    Expands radial shoulder clearance smoothly by +2.4 cm so the turned-back roll
                #    NEVER intersects the underlying blue duvet skirt along the -X mattress shoulder!
                t_r = (j - (n_body - 1)) / n_roll  # 1/5 .. 5/5 -> phi = pi/5 .. pi
                phi = t_r * math.pi
                d_cur = t_r * arc_roll
                sz_orig = z_fold + (d_cur / nfz if nfz > 1e-5 else 0.0)
                # Base point on diagonal fold line for original point (sx, sz_orig)
                px_line = sx - d_cur * nfx
                pz_line = sz_orig - d_cur * nfz
                sx_eff = px_line + r_roll * math.sin(phi) * nfx
                sz_eff = pz_line + r_roll * math.sin(phi) * nfz
                roll_lift = r_roll * (1.0 - math.cos(phi))
                # Radial shoulder clearance grows smoothly across the roll (0 at phi=0 -> +2.5 cm at phi=pi!)
                side_clear = 0.025 * (0.5 * (1.0 - math.cos(phi))) * smoothstep(0.0, 0.08, d_max)

                gx, gy, gz, d_hang = drape_over_bed(
                    sx_eff,
                    sz_eff,
                    y_top_base=0.514,
                    w_flat=0.530,
                    z_flat_s=-0.896,
                    r_edge=0.062 + side_clear,
                    flare_rate=0.10,
                    ripple_amp=0.003,
                    ripple_freq=10.5,
                    ripple_phase=0.5,
                    max_abs_x=0.625,
                    min_z=-0.961,
                )
                top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
                base_loft = 0.014 * math.cos(min(1.0, abs(sx_eff) / 0.56) * math.pi * 0.45) * top_w
                # Lift cleanly on top AND lift slightly as skirt turns over shoulder so zero grazing!
                gy += base_loft + roll_lift * (0.35 + 0.65 * top_w)
                col_pts.append(gvec(gx, gy, gz))
                col_uvs.append((sx * uv_scale, sz_orig * uv_scale))
                col_thk.append(0.016)
            else:
                # 3. Folded-back lapel lying smoothly over top of duvet (crisp white inner sheet facing UP!)
                t_f = (j - (n_body + n_roll - 1)) / n_flap  # 1/8 .. 8/8
                d_ref = t_f * d_flat_flap
                d_cur = arc_roll + d_ref
                sz_orig = z_fold + (d_cur / nfz if nfz > 1e-5 else 0.0)
                px_line = sx - d_cur * nfx
                pz_line = sz_orig - d_cur * nfz
                sx_eff = px_line - d_ref * nfx
                sz_eff = pz_line - d_ref * nfz

                settle = 0.010 * smoothstep(0.0, 0.42, d_ref)
                flap_wave = 0.004 * math.sin(d_ref * 11.0 + sx * 5.0) * smoothstep(0.0, 0.10, d_ref)
                roll_lift = 2.0 * r_roll - settle + flap_wave
                side_clear = 0.025 * smoothstep(0.0, 0.08, d_max)

                gx, gy, gz, d_hang = drape_over_bed(
                    sx_eff,
                    sz_eff,
                    y_top_base=0.514,
                    w_flat=0.530,
                    z_flat_s=-0.896,
                    r_edge=0.062 + side_clear,
                    flare_rate=0.10,
                    ripple_amp=0.003,
                    ripple_freq=11.0,
                    ripple_phase=0.9,
                    max_abs_x=0.625,
                    min_z=-0.962,
                )
                top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
                base_loft = 0.014 * math.cos(min(1.0, abs(sx_eff) / 0.56) * math.pi * 0.45) * top_w
                gy += base_loft + roll_lift * (0.35 + 0.65 * top_w)
                col_pts.append(gvec(gx, gy, gz))
                col_uvs.append((sx * uv_scale, sz_orig * uv_scale))
                col_thk.append(0.016)

        pts.append(col_pts)
        uvs.append(col_uvs)
        thks.append(col_thk)

    # Full underside enabled so crisp white cotton inner lining (M_SHEET) turns face-up seamlessly across the fold!
    emit_solidified_cloth_surface(
        bm, pts, uvs, thks, mat_top=M_DUVET, mat_bot=M_SHEET, full_underside=True
    )

    # Neatly folded foot throw across the South foot (completely clear of diagonal fold-back!)
    _build_foot_throw_into_bm(
        bm,
        mat_idx=M_THROW,
        z_s=-0.905,
        z_n=-0.595,
        half_w=0.785,
        y_offset_fn=lambda gx, gz, dh: 0.016 * (1.0 - smoothstep(0.0, 0.08, dh)),
        nu=26,
        nv=8,
    )

    return finalize_mesh_obj(
        "Bedding_FoldedBack", bm, [mat_duvet, mat_sheet, mat_throw], parent=root, triangulate=True
    )


def _sleeping_body_elevation(gx: float, gz: float) -> float:
    """
    Smooth anatomical elevation contour OVER a supine sleeping adult NPC (scale_y in [0.93..1.05]):
      - Clears chest/ribcage (max y ~ 0.692 m -> duvet crest ~ 0.730 m)
      - Clears relaxed arms along flanks (|x| <= 0.28 m -> duvet >= 0.655 m)
      - Clears hips, slightly bent knees (z ~ -0.44 m -> duvet ~ 0.720 m) & tented feet (z ~ -0.84 m -> ~0.715 m)
      - Tapers smoothly down at collarbone (z = +0.41 m) so shoulders, neck & head rest cleanly on Pillows_Occupied!
    """
    # Only elevates on the mattress surface area
    ax = abs(gx)
    # 1. Chest & upper torso + arms envelope (z around +0.16..+0.36)
    z_chest = abs(gz - 0.22) / 0.26
    x_chest = ax / 0.345
    h_chest = 0.218 * math.exp(-((x_chest ** 2.4) + (z_chest ** 2.2)))

    # 2. Mid-torso / pelvis contour (z around -0.06)
    z_hip = abs(gz + 0.06) / 0.24
    x_hip = ax / 0.315
    h_hip = 0.204 * math.exp(-((x_hip ** 2.4) + (z_hip ** 2.0)))

    # 3. Relaxed twin thighs & gently bent knees (z around -0.42, subtle twin-leg ridge!)
    z_knee = abs(gz + 0.42) / 0.28
    h_leg_l = math.exp(-((abs(gx + 0.11) / 0.175) ** 2.2 + z_knee * z_knee))
    h_leg_r = math.exp(-((abs(gx - 0.11) / 0.175) ** 2.2 + z_knee * z_knee))
    h_legs = 0.208 * max(h_leg_l, h_leg_r, 0.86 * (h_leg_l + h_leg_r) * 0.55)

    # 4. Soft tented sleeping feet mound (z around -0.82)
    z_foot = abs(gz + 0.82) / 0.145
    h_ft_l = math.exp(-((abs(gx + 0.095) / 0.155) ** 2.0 + z_foot * z_foot))
    h_ft_r = math.exp(-((abs(gx - 0.095) / 0.155) ** 2.0 + z_foot * z_foot))
    h_feet = 0.205 * max(h_ft_l, h_ft_r, 0.85 * (h_ft_l + h_ft_r) * 0.55)

    # Smooth max blend across anatomical zones (soft cloth bridge between chest -> hips -> knees -> feet!)
    raw = max(h_chest, h_hip, h_legs, h_feet)
    # Softly bridge valleys between body peaks so duvet tents naturally like real thick fabric!
    bridge_torso = 0.188 * math.exp(-((ax / 0.32) ** 2.3)) * smoothstep(-0.88, -0.65, gz) * smoothstep(+0.45, +0.26, gz)
    h_body = max(raw, bridge_torso)

    # Gentle taper right at extreme mattress edges (|gx| > 0.54) so side drape joins cleanly
    edge_fade = 1.0 - smoothstep(0.46, 0.59, ax)
    foot_fade = smoothstep(-0.955, -0.875, gz)
    return h_body * edge_fade * foot_fade


def build_bedding_tucked_occupied(
    root: bpy.types.Object,
    mat_duvet: bpy.types.Material,
    mat_sheet: bpy.types.Material,
    mat_throw: bpy.types.Material,
) -> bpy.types.Object:
    """
    State 3 — Bedding_TuckedOccupied:
      Continuous sculpted duvet draped naturally OVER a supine adult sleeping torso/hips/legs
      (z in [-0.95, +0.41]), rising smoothly to y ~ 0.73 m over chest/knees/feet, hugging
      snugly down both flanks with soft diagonal tension folds, with a crisp chest cuff
      across z = +0.34..+0.42 m so the sleeping NPC's shoulders, neck & head rest cleanly
      on Pillows_Occupied with ZERO mesh clipping!
    """
    bm = bmesh.new()
    M_DUVET, M_SHEET, M_THROW = 0, 1, 2

    nu, nv = 30, 24
    # Slightly shorter hanging drop because the duvet volume is lifted over the sleeper's body!
    half_w = 0.700
    sz_s, sz_n = -1.060, +0.415
    uv_scale = 1.15

    pts: list[list[Vector]] = []
    uvs: list[list[tuple[float, float]]] = []
    thks: list[list[float]] = []

    for i in range(nu):
        u = -1.0 + 2.0 * (i / (nu - 1))
        sx = u * half_w
        col_pts: list[Vector] = []
        col_uvs: list[tuple[float, float]] = []
        col_thk: list[float] = []
        for j in range(nv):
            v = j / (nv - 1)
            sz = sz_s + v * (sz_n - sz_s)
            gx, gy, gz, d_hang = drape_over_bed(
                sx,
                sz,
                y_top_base=0.514,
                w_flat=0.520,
                z_flat_s=-0.895,
                r_edge=0.056,
                flare_rate=0.11,
                ripple_amp=0.008,
                ripple_freq=11.0,
                ripple_phase=1.7,
                max_abs_x=0.614,
                min_z=-0.960,
            )
            top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
            h_body = _sleeping_body_elevation(gx, gz) * top_w
            # Organic diagonal tension creases pulling off the torso & knees down toward the flanks!
            flank_band = smoothstep(0.14, 0.28, abs(gx)) * (1.0 - smoothstep(0.42, 0.56, abs(gx))) * top_w
            tension_fold = (
                0.0085
                * flank_band
                * math.sin(gz * 12.5 + abs(gx) * 14.0)
                * (0.5 + 0.5 * math.cos(gz * 5.0))
            )
            # Soft chest-contour curve along the North top edge (hugs snugly around collarbone!)
            gy += h_body + tension_fold + 0.010 * top_w
            col_pts.append(gvec(gx, gy, gz))
            col_uvs.append((sx * uv_scale, sz * uv_scale))
            col_thk.append(0.016 + 0.008 * top_w)
        pts.append(col_pts)
        uvs.append(col_uvs)
        thks.append(col_thk)

    emit_solidified_cloth_surface(bm, pts, uvs, thks, mat_top=M_DUVET, mat_bot=M_SHEET, full_underside=False, tuck_rings=1)

    # Soft turned-down white top-sheet cuff across upper chest/collarbone (z in [+0.325, +0.432])
    def occ_cuff_y(gx: float, gz: float, dh: float) -> float:
        tw = 1.0 - smoothstep(0.0, 0.08, dh)
        return (_sleeping_body_elevation(gx, gz) + 0.012) * tw

    _build_top_sheet_cuff_into_bm(
        bm,
        mat_idx=M_SHEET,
        z_s=+0.325,
        z_n=+0.432,
        half_w=0.698,
        y_offset_fn=occ_cuff_y,
        nu=24,
        nv=7,
    )

    # Ribbed-knit foot throw draped continuously over the sleeper's tented feet (z in [-0.90, -0.60])
    # Extra +3.4 cm clearance over the foot contour guarantees ZERO duvet poke-through!
    def occ_throw_y(gx: float, gz: float, dh: float) -> float:
        tw = 1.0 - smoothstep(0.0, 0.08, dh)
        return (_sleeping_body_elevation(gx, gz) + 0.034) * tw

    _build_foot_throw_into_bm(
        bm,
        mat_idx=M_THROW,
        z_s=-0.900,
        z_n=-0.595,
        half_w=0.768,
        y_offset_fn=occ_throw_y,
        nu=30,
        nv=10,
    )

    return finalize_mesh_obj(
        "Bedding_TuckedOccupied", bm, [mat_duvet, mat_sheet, mat_throw], parent=root, triangulate=True
    )


def build_bedding_messy_unmade(
    root: bpy.types.Object,
    mat_duvet: bpy.types.Material,
    mat_sheet: bpy.types.Material,
    mat_throw: bpy.types.Material,
) -> bpy.types.Object:
    """
    State 4 — Bedding_MessyUnmade:
      Naturally rumpled, tossed-back morning bed!
      Duvet pushed/bunched organically diagonally across the lower two-thirds of the bed
      with sweeping gathered cloth ridges, slack valleys, exposed rumpled white top sheet on
      the upper half, uneven natural side drapes (strictly inside x in [-0.635, +0.635]), and
      casually skewed foot throw! ZERO harsh spikes, ZERO UV seams!
    """
    bm = bmesh.new()
    M_DUVET, M_SHEET, M_THROW = 0, 1, 2

    # 1. Exposed Rumpled White Top Sheet peeking out on the upper-mid bed (z in [-0.15, +0.44])
    nu_s, nv_s = 18, 11
    s_pts: list[list[Vector]] = []
    s_uvs: list[list[tuple[float, float]]] = []
    s_thk: list[list[float]] = []
    for i in range(nu_s):
        u = -1.0 + 2.0 * (i / (nu_s - 1))
        sx = u * 0.625
        cp, cu, ct = [], [], []
        for j in range(nv_s):
            v = j / (nv_s - 1)
            # Crooked top edge where sleeper kicked the sheet back
            z_top_s = 0.24 + 0.16 * u + 0.06 * math.sin(u * 3.8 + 0.6)
            sz = -0.18 + v * (z_top_s - (-0.18))
            gx, gy, gz, dh = drape_over_bed(
                sx, sz, y_top_base=0.498, w_flat=0.520, z_flat_s=-0.892, r_edge=0.056,
                flare_rate=0.12, ripple_amp=0.009, ripple_freq=12.0, ripple_phase=2.1,
                max_abs_x=0.616, min_z=-0.960
            )
            tw = 1.0 - smoothstep(0.0, 0.08, dh)
            # Soft crumpled sheet waves (higher near the crooked pushed-back edge)
            crumple = (
                0.018 * (0.5 + 0.5 * math.sin(sx * 7.2 - sz * 9.0 + 0.5)) * smoothstep(0.3, 0.95, v)
                + 0.010 * (0.5 + 0.5 * math.cos(sx * 11.0 + sz * 6.0))
            ) * tw
            gy += crumple
            cp.append(gvec(gx, gy, gz))
            cu.append((sx * 2.0, sz * 2.0))
            ct.append(0.008)
        s_pts.append(cp)
        s_uvs.append(cu)
        s_thk.append(ct)
    emit_solidified_cloth_surface(bm, s_pts, s_uvs, s_thk, mat_top=M_SHEET, mat_bot=M_SHEET, full_underside=False, tuck_rings=1)

    # 2. Rumpled, Diagonally Tossed-Back Main Duvet (pushed toward lower-right / foot!)
    nu, nv = 28, 22
    uv_scale = 1.15
    pts: list[list[Vector]] = []
    uvs: list[list[tuple[float, float]]] = []
    thks: list[list[float]] = []

    for i in range(nu):
        u = -1.0 + 2.0 * (i / (nu - 1))
        # Asymmetric drape: pulled slightly further off the -X (exit) side and gathered toward +X!
        sx_raw = u * 0.725 + 0.045
        col_pts: list[Vector] = []
        col_uvs: list[tuple[float, float]] = []
        col_thk: list[float] = []
        for j in range(nv):
            v = j / (nv - 1)
            # Crooked tossed-back North edge: low (-0.16 m) on -X exit side, sweeping up (+0.30 m) on +X side!
            z_north_edge = (
                0.06
                + 0.21 * math.tanh(u * 1.45)
                + 0.075 * math.sin(u * 4.4 - 0.5)
                + 0.035 * math.cos(u * 7.5 + 1.1)
            )
            # Slightly uneven South foot edge
            z_south_edge = -1.060 + 0.045 * math.sin(u * 3.1 + 0.8)
            sz = z_south_edge + v * (z_north_edge - z_south_edge)
            # Gentle horizontal cloth scrunch along the gathered wave!
            sx = sx_raw + 0.028 * math.sin(v * 5.2 + u * 2.2) * smoothstep(0.25, 0.95, v)

            gx, gy, gz, d_hang = drape_over_bed(
                sx,
                sz,
                y_top_base=0.514,
                w_flat=0.520,
                z_flat_s=-0.892,
                r_edge=0.058,
                flare_rate=0.13,
                ripple_amp=0.013,
                ripple_freq=12.5,
                ripple_phase=3.2,
                max_abs_x=0.614,
                min_z=-0.960,
            )
            top_w = 1.0 - smoothstep(0.0, 0.09, d_hang)

            # Broad, realistic gathered diagonal cloth ridges (like a thick down duvet shoved aside!)
            diag1 = (gx * 0.65 - gz * 0.76) * 8.5
            diag2 = (gx * 0.42 + gz * 0.91) * 6.2
            # Major bunched ridge right behind the thrown-back diagonal edge!
            bunch_zone = math.exp(-(((v - 0.82) / 0.24) ** 2)) * (0.65 + 0.35 * smoothstep(-0.7, 0.6, u))
            ridge_main = 0.088 * bunch_zone * (0.58 + 0.42 * math.sin(u * 5.5 + 0.4))
            # Secondary sweeping accordion folds across mid-bed
            folds_mid = (
                0.042 * (0.5 + 0.5 * math.sin(diag1 + 0.8)) * smoothstep(0.15, 0.85, v)
                + 0.024 * (0.5 + 0.5 * math.cos(diag2 - 0.4)) * smoothstep(0.10, 0.90, v)
                + 0.012 * (0.5 + 0.5 * math.sin(gx * 13.0 + gz * 10.5))
            )
            # Soft lip roll right at the thrown-back North hem
            lip = 0.020 * math.sin(smoothstep(0.84, 1.0, v) * math.pi)

            gy += (ridge_main + folds_mid + lip + 0.012) * top_w
            col_pts.append(gvec(gx, gy, gz))
            col_uvs.append((sx_raw * uv_scale, (z_south_edge + v * 1.45) * uv_scale))
            col_thk.append(0.016 + 0.010 * top_w)
        pts.append(col_pts)
        uvs.append(col_uvs)
        thks.append(col_thk)

    emit_solidified_cloth_surface(bm, pts, uvs, thks, mat_top=M_DUVET, mat_bot=M_SHEET, full_underside=False, tuck_rings=1)

    # 3. Casually skewed / crumpled ribbed-knit foot throw bunched toward South foot
    def messy_throw_y(gx: float, gz: float, dh: float) -> float:
        tw = 1.0 - smoothstep(0.0, 0.09, dh)
        return (0.056 + 0.034 * (0.5 + 0.5 * math.sin(gx * 6.5 - gz * 8.5 + 0.6))) * tw

    _build_foot_throw_into_bm(
        bm,
        mat_idx=M_THROW,
        z_s=-0.915,
        z_n=-0.565,
        half_w=0.768,
        y_offset_fn=messy_throw_y,
        skew_angle_deg=-15.5,
        rumple_amp=0.030,
        nu=26,
        nv=8,
    )

    return finalize_mesh_obj(
        "Bedding_MessyUnmade", bm, [mat_duvet, mat_sheet, mat_throw], parent=root, triangulate=True
    )


# ===========================================================================
# PART 7: VERIFICATION STATS & CLEAN GLB EXPORT
# ===========================================================================
def compute_bed_stats() -> dict:
    bpy.context.view_layer.update()
    total_tris = 0
    used_mats: set[str] = set()
    lights_count = 0
    neg_scale_nodes: list[str] = []
    node_stats: dict[str, dict] = {}

    for obj in bpy.context.scene.objects:
        if obj.type == "LIGHT":
            lights_count += 1
        sc = obj.scale
        if sc.x < 0 or sc.y < 0 or sc.z < 0:
            neg_scale_nodes.append(obj.name)
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        total_tris += n_tris
        m_names = [m.name for m in mesh.materials if m is not None]
        used_mats.update(m_names)

        mw = obj.matrix_world
        ox, oy, oz = [], [], []
        for v in mesh.vertices:
            w = mw @ v.co
            gx, gy, gz = float(w.x), float(w.z), float(-w.y)
            ox.append(gx)
            oy.append(gy)
            oz.append(gz)
        node_stats[obj.name] = {
            "tris": n_tris,
            "materials": m_names,
            "aabb_min_godot": [round(min(ox), 4), round(min(oy), 4), round(min(oz), 4)],
            "aabb_max_godot": [round(max(ox), 4), round(max(oy), 4), round(max(oz), 4)],
        }

    # Compute active visible tris in each of the 4 states (with 1 drawer active)
    base_common = (
        node_stats["BedFrame_Base"]["tris"]
        + node_stats["Drawer_PlusX"]["tris"]
        + node_stats["Mattress_FittedSheet"]["tris"]
    )
    active_by_state = {
        "made": base_common + node_stats["Pillows_Made"]["tris"] + node_stats["Bedding_Made"]["tris"],
        "folded_back": base_common + node_stats["Pillows_Made"]["tris"] + node_stats["Bedding_FoldedBack"]["tris"],
        "tucked_occupied": base_common + node_stats["Pillows_Occupied"]["tris"] + node_stats["Bedding_TuckedOccupied"]["tris"],
        "messy": base_common + node_stats["Pillows_Made"]["tris"] + node_stats["Bedding_MessyUnmade"]["tris"],
    }
    return {
        "total_tris": total_tris,
        "max_active_tris": max(active_by_state.values()),
        "active_tris_by_state": active_by_state,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "lights_count": lights_count,
        "negative_scale_nodes": neg_scale_nodes,
        "nodes": node_stats,
    }


def export_glb_clean(filepath: str) -> float:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=filepath,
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
    return round(os.path.getsize(filepath) / (1024.0 * 1024.0), 3)


def build_hab_bed_hero(tex: dict[str, tuple[str, str, str]]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Exact 7 PBR materials (<= 7 budget!)
    mat_slate = make_pbr_mat("Mat_Bed_Frame_Slate", tex["frame_slate"], nrm_str=0.65)
    mat_wood = make_pbr_mat("Mat_Bed_Wood_Birch", tex["wood_birch"], nrm_str=0.70)
    mat_hb_knit = make_pbr_mat("Mat_Bed_Headboard_Knit", tex["headboard_knit"], nrm_str=0.95, sheen_weight=0.16)
    mat_sheet = make_pbr_mat("Mat_Bed_Sheet_Linen", tex["sheet_linen"], nrm_str=0.65, sheen_weight=0.18)
    mat_duvet = make_pbr_mat("Mat_Bed_Duvet_Quilt", tex["duvet_quilt"], nrm_str=0.90, sheen_weight=0.22)
    mat_throw = make_pbr_mat("Mat_Bed_Throw_Knit", tex["throw_knit"], nrm_str=1.05, sheen_weight=0.24)
    mat_steel = make_pbr_mat("Mat_Bed_Steel_Brushed", tex["steel_brushed"], nrm_str=0.45)

    root = bpy.data.objects.new("HabBedHero_Root", None)
    bpy.context.scene.collection.objects.link(root)

    build_bed_frame(root, mat_slate, mat_wood, mat_hb_knit)
    build_side_drawer(root, +1.0, mat_slate, mat_steel)
    build_side_drawer(root, -1.0, mat_slate, mat_steel)
    build_mattress_fitted_sheet(root, mat_sheet)
    build_pillows_made(root, mat_sheet, mat_throw)
    build_pillows_occupied(root, mat_sheet, mat_throw)
    build_bedding_made(root, mat_duvet, mat_sheet, mat_throw)
    build_bedding_folded_back(root, mat_duvet, mat_sheet, mat_throw)
    build_bedding_tucked_occupied(root, mat_duvet, mat_sheet, mat_throw)
    build_bedding_messy_unmade(root, mat_duvet, mat_sheet, mat_throw)

    stats = compute_bed_stats()
    stats["file"] = os.path.basename(BED_GLB)
    stats["path"] = BED_GLB
    stats["size_mb"] = export_glb_clean(BED_GLB)

    print("=" * 84)
    print(f"EXPORTED HERO BED: {BED_GLB} ({stats['size_mb']} MB)")
    print(
        f"  TOTAL_TRIS={stats['total_tris']:,} (budget <= 32,000) | "
        f"MAX_ACTIVE_TRIS={stats['max_active_tris']:,} (budget <= 12,000)"
    )
    print(f"  ACTIVE_BY_STATE={stats['active_tris_by_state']}")
    print(
        f"  MATS={stats['material_count']} ({stats['materials']}) | "
        f"LIGHTS={stats['lights_count']} | NEG_SCALES={stats['negative_scale_nodes']}"
    )
    for nname, nd in stats["nodes"].items():
        print(
            f"    - {nname:24s}: {nd['tris']:5d} tris | "
            f"AABB_G={nd['aabb_min_godot']} .. {nd['aabb_max_godot']}"
        )
    print("=" * 84)

    # Hard self-verification assertions!
    assert stats["lights_count"] == 0, "GLB must contain ZERO lights!"
    assert len(stats["negative_scale_nodes"]) == 0, f"Negative scales found: {stats['negative_scale_nodes']}"
    assert stats["material_count"] <= 7, f"Too many materials: {stats['material_count']}"
    assert stats["total_tris"] <= 32000, f"Total tris {stats['total_tris']} exceeds 32,000!"
    assert stats["max_active_tris"] <= 12000, f"Max active tris {stats['max_active_tris']} exceeds 12,000!"
    assert stats["size_mb"] <= 8.0, f"GLB size {stats['size_mb']} MB exceeds 8.0 MB budget!"
    matt_top = stats["nodes"]["Mattress_FittedSheet"]["aabb_max_godot"][1]
    assert abs(matt_top - 0.490) <= 0.002, f"Mattress top y={matt_top} must equal 0.490 m!"
    for bnode in ("Bedding_Made", "Bedding_FoldedBack", "Bedding_TuckedOccupied", "Bedding_MessyUnmade"):
        mnx = stats["nodes"][bnode]["aabb_min_godot"][0]
        mxx = stats["nodes"][bnode]["aabb_max_godot"][0]
        assert mnx >= -0.636 and mxx <= +0.636, f"{bnode} X bounds [{mnx}, {mxx}] exceed +-0.635 m!"
    return stats


# ===========================================================================
# PART 8: BLENDER CYCLES STUDIO QA RENDERER (ALL 4 STATES + FABRIC CLOSE-UP!)
#   Imports the ACTUAL exported hab_bed_hero.glb and applies Player H2 Berth 4
#   runtime tinting (slate-blue duvet + warm terracotta throw) to verify BOTH
#   seamless sculpted geometry AND runtime tinting fidelity!
# ===========================================================================
def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _tint_material_for_qa(mat_name: str, rgb_srgb: tuple[float, float, float]) -> None:
    mat = bpy.data.materials.get(mat_name)
    if mat is None or mat.node_tree is None:
        return
    rgb_lin = tuple(_srgb_to_linear(c) for c in rgb_srgb)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    bc_in = bsdf.inputs["Base Color"]
    if not bc_in.is_linked:
        bsdf.inputs["Base Color"].default_value = (*rgb_lin, 1.0)
        return
    link = bc_in.links[0]
    from_sock = link.from_socket
    nt.links.remove(link)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (*rgb_lin, 1.0)
    nt.links.new(from_sock, mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bc_in)


def _setup_cycles_studio(scene: bpy.types.Scene, w: int = 1400, h: int = 960, samples: int = 48) -> None:
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoiser"):
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.10

    world = bpy.data.worlds.new("BedQAWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.28

    # Warm composite habitat floor at y = 0 + contextual lavacrete wall at x = +0.66 m (Berth 4 outer wall!)
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fm = bpy.data.materials.new("QA_FloorMat")
    fb = fm.node_tree.nodes.get("Principled BSDF")
    fb.inputs["Base Color"].default_value = (0.14, 0.11, 0.09, 1.0)
    fb.inputs["Roughness"].default_value = 0.72
    fl.data.materials.append(fm)

    # Outer wall at x = +0.66 m (verifies zero drape clipping!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=gvec(+0.78, 1.25, 0.0))
    wall = bpy.context.active_object
    wall.scale = (0.24, 3.8, 2.5)
    wm = bpy.data.materials.new("QA_LavacreteWall")
    wb = wm.node_tree.nodes.get("Principled BSDF")
    wb.inputs["Base Color"].default_value = (0.24, 0.14, 0.09, 1.0)
    wb.inputs["Roughness"].default_value = 0.88
    wall.data.materials.append(wm)

    def add_area(name: str, loc_g: tuple[float, float, float], target_g: tuple[float, float, float],
                 energy: float, size: float, color: tuple[float, float, float]):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = gvec(*loc_g)
        direction = gvec(*target_g) - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    add_area("KeyLight", (-2.2, 2.35, -1.1), (0.0, 0.48, 0.0), 190.0, 1.8, (1.0, 0.93, 0.84))
    add_area("FillLight", (-2.4, 1.65, +1.8), (0.0, 0.48, 0.1), 80.0, 2.2, (0.84, 0.91, 1.0))
    add_area("RimLight", (+0.3, 2.10, +1.9), (0.0, 0.55, 0.0), 85.0, 1.4, (1.0, 0.90, 0.78))


def _render_cam(
    scene: bpy.types.Scene,
    out_png: str,
    cam_g: tuple[float, float, float],
    target_g: tuple[float, float, float],
    lens_mm: float = 38.0,
) -> None:
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.02
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = gvec(*cam_g)
    direction = gvec(*target_g) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    print(f"[QA Render] Saved -> {out_png}")


def _set_qa_state(state_id: str, drawer_minus_x: bool = True) -> None:
    vis_map = {
        "Drawer_PlusX": not drawer_minus_x,
        "Drawer_MinusX": drawer_minus_x,
        "Pillows_Made": state_id != "tucked_occupied",
        "Pillows_Occupied": state_id == "tucked_occupied",
        "Bedding_Made": state_id == "made",
        "Bedding_FoldedBack": state_id == "folded_back",
        "Bedding_TuckedOccupied": state_id == "tucked_occupied",
        "Bedding_MessyUnmade": state_id == "messy",
    }
    for nname, is_vis in vis_map.items():
        obj = bpy.data.objects.get(nname)
        if obj is not None:
            obj.hide_render = not is_vis
            obj.hide_viewport = not is_vis


def render_qa_suite() -> list[str]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=BED_GLB)
    _setup_cycles_studio(scene, w=1400, h=960, samples=44)

    # Apply Player H2 Berth 4 runtime palette tinting (verifies dynamic albedo_color tinting!)
    # Duvet: Color(0.33, 0.42, 0.50) | Throw: Color(0.62, 0.37, 0.28)
    _tint_material_for_qa("Mat_Bed_Duvet_Quilt", (0.33, 0.42, 0.50))
    _tint_material_for_qa("Mat_Bed_Throw_Knit", (0.62, 0.37, 0.28))

    outputs: list[str] = []
    cam_hero = (-2.15, 1.52, -1.68)
    tgt_hero = (0.04, 0.46, +0.04)

    for st_id, fname in [
        ("made", "bed_state_made.png"),
        ("folded_back", "bed_state_folded_back.png"),
        ("tucked_occupied", "bed_state_tucked_occupied.png"),
        ("messy", "bed_state_messy.png"),
    ]:
        _set_qa_state(st_id, drawer_minus_x=True)
        out_p = os.path.join(QA_RENDER_DIR, fname)
        _render_cam(scene, out_p, cam_hero, tgt_hero, lens_mm=34.0)
        outputs.append(out_p)

    # Shot 5: Tight close-up fabric seam & drape inspection on Bedding_Made (duvet edge, white cuff, throw drape, drawer handle!)
    _set_qa_state("made", drawer_minus_x=True)
    p_close = os.path.join(QA_RENDER_DIR, "bed_closeup_fabric_seam.png")
    _render_cam(scene, p_close, (-1.18, 0.86, -0.58), (-0.18, 0.46, -0.10), lens_mm=50.0)
    outputs.append(p_close)

    # Shot 6: Close-up of the diagonal fold-back crease & -X mattress edge corner turn-down!
    _set_qa_state("folded_back", drawer_minus_x=True)
    p_fold = os.path.join(QA_RENDER_DIR, "bed_closeup_folded_crease.png")
    _render_cam(scene, p_fold, (-1.28, 0.88, -0.52), (-0.42, 0.44, -0.22), lens_mm=50.0)
    outputs.append(p_fold)

    return outputs


def main() -> None:
    print("[Watney Protocol] Building Hero Bed & 4-State Interactive Bedding (Pure Blender 5.3.1 + 2K Procedural PBR)")
    force_tex = "--refresh-tex" in sys.argv
    tex = ensure_textures_2k(TEX_CACHE_DIR, force=force_tex)
    stats = build_hab_bed_hero(tex)

    manifest_path = os.path.join(QA_RENDER_DIR, "bed_hero_stats.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(f"[Stats] Wrote -> {manifest_path}")

    if "--render-qa" in sys.argv:
        print("[QA] Rendering 6 Cycles Studio QA PNGs (4 states + 2 macro seam close-ups)...")
        render_qa_suite()
        print("[QA] All Blender QA renders complete!")


if __name__ == "__main__":
    main()
