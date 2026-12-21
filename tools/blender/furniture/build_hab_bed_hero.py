"""
build_hab_bed_hero.py — Pure-Blender Hero Bed & Continuous Shape-Key Morphing Bedding

Builds & exports:
  game/assets/props/furniture/hab_bed_hero.glb

Exact berth footprint match for game/scripts/site/site_builder.gd (_add_berth):
  - Local origin (0, 0, 0) at floor center directly under bed (bed_cx, ftop, bed_cz).
  - Footprint: width 1.18 m (x in [-0.59, +0.59]), length 1.94 m (z in [-0.97, +0.97]).
  - Headboard at North (z = +0.945 m), foot at South (z = -0.97 m).
  - Mattress top surface strictly at y = +0.490 m (exact match to sleeping NPC supine height!).
  - ZERO negative scaling! Symmetrical continuous side drapes within x in [-0.635, +0.635]
    (clear of outer wall at x = +-0.66 m) + separate toggleable Drawer_PlusX / Drawer_MinusX.
  - 7 packed seamless procedural PBR materials (JPEG q=90-92 2K fabric albedos + Lanczos
    supersampled lossless PNG normals/ORM -> compact <= 7.5 MB GLB!).
  - Unified-topology Shape-Key Morphing Bedding & Pillows (`export_morph=True`, `export_morph_normal=True`):
      1. BedFrame_Base
      2. Drawer_PlusX, Drawer_MinusX
      3. Mattress_FittedSheet (exact y_top = 0.490 m)
      4. Pillows_Dynamic  (Basis = made; Shape Key: `occupied`)
      5. Bedding_Dynamic  (Basis = made; Shape Keys: `folded_back_plus_x`, `folded_back_minus_x`,
                           `peel_lift_plus_x`, `peel_lift_minus_x`, `tucked_occupied`, `messy`)
  - Budget: active visible tris <= 11,000, GLB size <= 7.5 MB, 0 lights, 0 negative scales.

100% pure Blender 5.3.1 bmesh + procedural NumPy/PIL PBR maps — ZERO AI image generation.

Usage:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python-exit-code 1 ^
      --python tools/blender/furniture/build_hab_bed_hero.py -- --render-qa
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
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_FURN_DIR = os.path.join(REPO_ROOT, "game", "assets", "props", "furniture")
BED_GLB = os.path.join(OUT_FURN_DIR, "hab_bed_hero.glb")

LEGACY_TEX_DIR = (
    r"C:\Users\Samuel\.gemini\antigravity\brain"
    r"\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_realism_qa\bed_hero\textures_2k"
)
QA_RENDER_DIR = (
    r"C:\Users\Samuel\.gemini\antigravity\brain"
    r"\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\action_choreography_qa\bed_sleep"
)
TEX_CACHE_DIR = LEGACY_TEX_DIR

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


def b2g(v: Vector) -> tuple[float, float, float]:
    return (float(v.x), float(v.z), float(-v.y))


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
# PART 1: 100% SEAMLESS PROCEDURAL PBR TEXTURE SYNTHESIZER (2K FABRIC ALBEDOS)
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
    S = 1024
    yy = np.linspace(0.0, 1.0, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, S, endpoint=False, dtype=np.float32)[None, :]
    warp_lo = _fbm(S, S, 8, 4, 4, 1201)
    warp_hi = _fbm(S, S, 24, 8, 3, 1202)
    pores = _tile_noise(S, S, 256, 32, 1203)
    fine_fiber = _tile_noise(S, S, 512, 64, 1204)
    ring_phase = (
        yy * 18.0
        + 0.45 * np.sin(xx * math.tau * 2.0 + 0.7)
        + (warp_lo - 0.5) * 2.2
        + (warp_hi - 0.5) * 0.45
    )
    rings = 0.5 + 0.5 * np.sin(ring_phase * math.tau)
    rings_sharp = np.power(rings, 0.65)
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
    hgt = np.clip(0.55 + 0.18 * rings_sharp + 0.10 * streaks - 0.28 * pore_dip + 0.06 * fine_fiber, 0.0, 1.0)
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
    S = 1024
    n_threads = 160
    yy = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, n_threads, S, endpoint=False, dtype=np.float32)[None, :]
    iy = np.floor(yy).astype(np.int32)
    ix = np.floor(xx).astype(np.int32)
    fy = yy - iy
    fx = xx - ix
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
    S = 2048
    n_threads = 512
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
    wrinkle_a = _fbm(S, S, 6, 8, 4, 1401)
    wrinkle_b = _fbm(S, S, 16, 12, 3, 1402)
    wrinkle_ridge = np.sin((wrinkle_a * 4.0 + wrinkle_b * 1.6) * math.pi) * 0.5 + 0.5
    slub = _tile_noise(S, S, 256, 256, 1403)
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
    S = 2048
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
    bu = np.linspace(0.0, 4.0, S, endpoint=False, dtype=np.float32)[None, :]
    bv = np.linspace(0.0, 4.0, S, endpoint=False, dtype=np.float32)[:, None]
    fu = bu - np.floor(bu)
    fv = bv - np.floor(bv)
    baffle_dome = np.power(np.sin(fu * math.pi), 0.38) * np.power(np.sin(fv * math.pi), 0.38)
    du_edge = np.minimum(fu, 1.0 - fu)
    dv_edge = np.minimum(fv, 1.0 - fv)
    stitch_u = (du_edge < 0.008) & ((np.floor(bv * 28.0).astype(np.int32) % 2) == 0)
    stitch_v = (dv_edge < 0.008) & ((np.floor(bu * 28.0).astype(np.int32) % 2) == 0)
    stitch_pin = np.where(stitch_u | stitch_v, 1.0, 0.0).astype(np.float32)
    drape_a = _fbm(S, S, 6, 6, 4, 1501)
    drape_b = _fbm(S, S, 16, 14, 3, 1502)
    micro_fuzz = _tile_noise(S, S, 512, 512, 1503)
    fold_wave = 0.5 + 0.5 * np.sin((drape_a * 3.5 + drape_b * 1.4) * math.pi)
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
    ao = np.clip(0.78 + 0.16 * baffle_dome + 0.06 * h_weave - 0.10 * stitch_pin - 0.04 * (1.0 - fold_wave), 0.66, 1.0)
    hgt = np.clip(0.16 + 0.44 * baffle_dome + 0.18 * h_weave + 0.16 * fold_wave - 0.12 * stitch_pin, 0.0, 1.0)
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
    S = 2048
    n_wales = 72.0
    n_courses = 128.0
    yy = np.linspace(0.0, n_courses, S, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, n_wales, S, endpoint=False, dtype=np.float32)[None, :]
    fx = xx - np.floor(xx)
    fy = yy - np.floor(yy)
    iw = np.floor(xx).astype(np.int32)
    rib_col = np.where((iw % 4) < 2, 1.0, 0.52).astype(np.float32)
    v_shift = np.abs(fx - 0.5) * 1.45
    loop_y = 0.5 + 0.5 * np.cos((fy + v_shift) * math.tau)
    loop_x = np.power(np.sin(fx * math.pi), 0.65)
    yarn_twist = 0.88 + 0.12 * np.sin((fx * 5.0 + fy * 3.0) * math.tau)
    k_h = np.clip(loop_y * loop_x * rib_col * yarn_twist, 0.0, 1.0)
    macro = _fbm(S, S, 8, 8, 4, 1601)
    fuzz = _tile_noise(S, S, 512, 512, 1602)
    base = np.array([0.96, 0.955, 0.945], dtype=np.float32)[None, None, :]
    shade = 0.78 + 0.21 * k_h + 0.05 * (macro - 0.5) + 0.04 * (fuzz - 0.5)
    alb = base * shade[:, :, None]
    ao = np.clip(0.56 + 0.44 * k_h, 0.48, 1.0)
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
            print(f"[BedTex] Synthesizing {key}...")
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
# PART 3: STATIC FRAME, DRAWERS & MATTRESS (SPOTLESS LOCKED GEOMETRY)
# ===========================================================================
def _assign_box_uvs(bm: bmesh.types.BMesh, faces, uv_scale: float = 1.6, grain_axis: str = "auto") -> None:
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if grain_axis == "y_long":
                if az >= max(ax, ay):
                    lp[uv].uv = (c.y * uv_scale, c.x * uv_scale)
                elif ax >= ay:
                    lp[uv].uv = (c.y * uv_scale, c.z * uv_scale)
                else:
                    lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)
            elif grain_axis == "x_long":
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
            bm, geom=edges, offset=bevel, offset_type="OFFSET",
            segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True,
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
    bm: bmesh.types.BMesh, radius: float, length: float, mat_idx: int, xf: Matrix, segs: int = 12, uv_scale: float = 4.0
) -> None:
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=length)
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
    bm: bmesh.types.BMesh, side_sign: float, face_x: float, y_center: float, z_center: float, bar_len: float, mat_idx: int
) -> None:
    standoff_len = 0.024
    bar_r = 0.0065
    post_r = 0.0055
    bar_x = face_x + side_sign * standoff_len
    xf_bar = Matrix.Translation(gvec(bar_x, y_center, z_center)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    add_cylinder_bm(bm, bar_r, bar_len, mat_idx, xf_bar, segs=10)
    for dz in (-bar_len * 0.38, +bar_len * 0.38):
        xf_post = Matrix.Translation(gvec(face_x + side_sign * standoff_len * 0.5, y_center, z_center + dz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        add_cylinder_bm(bm, post_r, standoff_len, mat_idx, xf_post, segs=10)
        xf_fl = Matrix.Translation(gvec(face_x + side_sign * 0.0025, y_center, z_center + dz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        add_cylinder_bm(bm, post_r * 1.45, 0.005, mat_idx, xf_fl, segs=10)


def finalize_mesh_obj(
    name: str, bm: bmesh.types.BMesh, materials: list[bpy.types.Material], parent: bpy.types.Object | None = None, triangulate: bool = True
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if triangulate:
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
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


def _add_tufted_headboard_pad(
    bm: bmesh.types.BMesh, mat_idx: int, w_total: float, y0: float, y1: float,
    z_back: float, z_front_base: float, n_channels: int = 5, puff_amp: float = 0.022
) -> None:
    uv = bm.loops.layers.uv.verify()
    uv_scale = 2.2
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
        ch_pos = 1.0 if i == nu - 1 else (ux * n_channels) % 1.0
        ch_arch = math.pow(max(0.0, math.sin(ch_pos * math.pi)), 0.42)
        for j, vy in enumerate(ys_v):
            gy = y0 + vy * (y1 - y0)
            v_arch = math.pow(max(0.0, math.sin(vy * math.pi)), 0.28)
            edge_tuck = smoothstep(0.0, 0.04, vy) * smoothstep(1.0, 0.96, vy)
            gz = z_front_base - puff_amp * ch_arch * (0.25 + 0.75 * v_arch) * (0.35 + 0.65 * edge_tuck)
            front_v[i][j] = bm.verts.new(gvec(gx, gy, gz))
            if i == 0 or i == nu - 1 or j == 0 or j == nv - 1:
                back_v[i][j] = bm.verts.new(gvec(gx, gy, z_back))
    for i in range(nu - 1):
        for j in range(nv - 1):
            f = bm.faces.new((front_v[i][j], front_v[i + 1][j], front_v[i + 1][j + 1], front_v[i][j + 1]))
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                c = lp.vert.co
                lp[uv].uv = (c.x * uv_scale, c.z * uv_scale)
    for i in range(nu - 1):
        f_b = bm.faces.new((front_v[i][0], back_v[i][0], back_v[i + 1][0], front_v[i + 1][0]))
        f_t = bm.faces.new((front_v[i][nv - 1], front_v[i + 1][nv - 1], back_v[i + 1][nv - 1], back_v[i][nv - 1]))
        for f in (f_b, f_t):
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                c = lp.vert.co
                lp[uv].uv = (c.x * uv_scale, c.y * uv_scale)
    for j in range(nv - 1):
        f_l = bm.faces.new((front_v[0][j], front_v[0][j + 1], back_v[0][j + 1], back_v[0][j]))
        f_r = bm.faces.new((front_v[nu - 1][j], back_v[nu - 1][j], back_v[nu - 1][j + 1], front_v[nu - 1][j + 1]))
        for f in (f_l, f_r):
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                c = lp.vert.co
                lp[uv].uv = (c.y * uv_scale, c.z * uv_scale)


def build_bed_frame(root, mat_slate, mat_wood, mat_hb_knit) -> bpy.types.Object:
    bm = bmesh.new()
    M_SLATE, M_WOOD, M_HB = 0, 1, 2
    add_bevel_box(bm, (1.060, 0.068, 1.820), M_SLATE, gmat_trs(0.0, 0.034, 0.0), bevel=0.004, segs=1, uv_scale=1.2)
    add_bevel_box(bm, (1.180, 0.262, 1.940), M_SLATE, gmat_trs(0.0, 0.199, 0.0), bevel=0.009, segs=2, uv_scale=1.2)
    for side_s in (-1.0, +1.0):
        add_bevel_box(bm, (0.010, 0.232, 1.084), M_SLATE, gmat_trs(side_s * 0.588, 0.199, +0.260), bevel=0.002, segs=1, uv_scale=1.2)
    for side_s in (-1.0, +1.0):
        add_bevel_box(bm, (0.040, 0.032, 1.880), M_WOOD, gmat_trs(side_s * 0.568, 0.342, -0.030), bevel=0.004, segs=2, uv_scale=1.1, grain_axis="y_long")
    add_bevel_box(bm, (1.098, 0.032, 0.040), M_WOOD, gmat_trs(0.0, 0.342, -0.950), bevel=0.004, segs=2, uv_scale=1.1, grain_axis="x_long")
    add_bevel_box(bm, (1.096, 0.018, 1.850), M_SLATE, gmat_trs(0.0, 0.337, -0.025), bevel=0.002, segs=1, uv_scale=1.0)
    add_bevel_box(bm, (1.094, 0.678, 0.040), M_WOOD, gmat_trs(0.0, 0.669, +0.948), bevel=0.004, segs=1, uv_scale=1.0, grain_axis="x_long")
    for side_s in (-1.0, +1.0):
        add_bevel_box(bm, (0.044, 0.680, 0.062), M_WOOD, gmat_trs(side_s * 0.568, 0.668, +0.939), bevel=0.004, segs=2, uv_scale=1.0, grain_axis="auto")
    add_bevel_box(bm, (1.182, 0.040, 0.066), M_WOOD, gmat_trs(0.0, 1.028, +0.937), bevel=0.004, segs=2, uv_scale=1.0, grain_axis="x_long")
    _add_tufted_headboard_pad(bm, mat_idx=M_HB, w_total=1.092, y0=0.435, y1=1.008, z_back=+0.928, z_front_base=+0.896, n_channels=5, puff_amp=0.022)
    return finalize_mesh_obj("BedFrame_Base", bm, [mat_slate, mat_wood, mat_hb_knit], parent=root, triangulate=True)


def build_side_drawer(root, side_sign: float, mat_slate, mat_steel) -> bpy.types.Object:
    name = "Drawer_PlusX" if side_sign > 0.0 else "Drawer_MinusX"
    bm = bmesh.new()
    M_SLATE, M_STEEL = 0, 1
    drw_x = side_sign * (0.590 + 0.012)
    add_bevel_box(bm, (0.024, 0.214, 1.060), M_SLATE, gmat_trs(drw_x, 0.199, +0.260), bevel=0.005, segs=2, uv_scale=1.2)
    add_bevel_box(bm, (0.004, 0.008, 1.020), M_STEEL, gmat_trs(side_sign * (0.590 + 0.024), 0.276, +0.260), bevel=0.001, segs=1, uv_scale=2.0)
    face_x = side_sign * (0.590 + 0.024)
    for hz in (-0.26, +0.26):
        add_bar_handle_side(bm, side_sign, face_x, 0.228, +0.260 + hz, 0.155, M_STEEL)
    return finalize_mesh_obj(name, bm, [mat_slate, mat_steel], parent=root, triangulate=True)


def build_mattress_fitted_sheet(root, mat_sheet) -> bpy.types.Object:
    bm = bmesh.new()
    nx, nz = 14, 20
    hx = 0.562
    z0, z1 = -0.932, +0.884
    y_bot, y_top = 0.340, 0.490
    ymid, hy = 0.5 * (y_bot + y_top), 0.5 * (y_top - y_bot)

    def edge_grid(n: int) -> list[float]:
        return [(i / n - 0.065 * math.sin((i / n) * math.tau)) * 2.0 - 1.0 for i in range(n + 1)]

    us, vs, ws = edge_grid(nx), edge_grid(nz), [-1.0, -0.72, +0.72, +1.0]
    vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}

    def matt_pt(u: float, v: float, w: float) -> Vector:
        rx = u * hx
        rz = 0.5 * (z0 + z1) + v * 0.5 * (z1 - z0)
        ry = ymid + w * hy
        au, av = abs(u), abs(v)
        if au > 0.88 and av > 0.88:
            cu, cv = (au - 0.88) / 0.12, (av - 0.88) / 0.12
            r2 = cu * cu + cv * cv
            if r2 > 1.0:
                sc = 1.0 / math.sqrt(r2)
                rx = math.copysign((0.88 + 0.12 * cu * sc) * hx, u)
                rz = 0.5 * (z0 + z1) + math.copysign((0.88 + 0.12 * cv * sc) * 0.5 * (z1 - z0), v)
        aw = abs(w)
        edge_d = max(au, av)
        if aw > 0.65 and edge_d > 0.88:
            t_sh = smoothstep(0.88, 1.0, edge_d) * smoothstep(0.65, 1.0, aw)
            rx *= 1.0 - 0.016 * t_sh
            rz_c = 0.5 * (z0 + z1)
            rz = rz_c + (rz - rz_c) * (1.0 - 0.010 * t_sh)
            ry += (-0.014 if w > 0.0 else 0.010) * t_sh
        if w > 0.95:
            ripple = -0.0012 * (1.0 + math.sin(rx * 11.0 + rz * 7.0) * math.cos(rz * 5.0 - rx * 4.0)) * smoothstep(0.95, 0.65, edge_d)
            ry = min(y_top, ry + ripple)
        elif abs(w) < 0.85 and edge_d > 0.96:
            rx -= math.copysign(0.003 * smoothstep(0.75, 0.99, min(au, av)) * math.sin(w * 4.5 + au * 6.0), u)
        return gvec(rx, ry, rz)

    def gv(iu, iv, iw):
        k = (iu, iv, iw)
        if k not in vmap:
            vmap[k] = bm.verts.new(matt_pt(us[iu], vs[iv], ws[iw]))
        return vmap[k]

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

    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = True
        f.material_index = 0
        for lp in f.loops:
            c = lp.vert.co
            drop = max(0.0, y_top - c.z)
            r = math.hypot(c.x, c.y)
            u_c = c.x + (c.x / r) * drop * 0.92 if r > 1e-5 else c.x
            v_c = c.y + (c.y / r) * drop * 0.92 if r > 1e-5 else c.y
            lp[uv].uv = (u_c * 2.0, v_c * 2.0)
    return finalize_mesh_obj("Mattress_FittedSheet", bm, [mat_sheet], parent=root, triangulate=True)


# ===========================================================================
# PART 4: UNIFIED SHAPE-KEY MORPHING PILLOWS (`Pillows_Dynamic`)
#   Exact same vertex topology for Basis (`made`) & Shape Key `occupied`!
# ===========================================================================
def _eval_pillow_local_pt(
    ux: float, uy: float, uz: float, size_g: tuple[float, float, float],
    fluff_seed: float, cradle_dimple: float = 0.0, cradle_shift_x: float = 0.0
) -> Vector:
    sx, sy, sz = size_g  # Godot (X, Y=height, Z=depth) -> Blender (X=sx, Y=sz, Z=sy)
    bx_h, by_h, bz_h = sx * 0.5, sz * 0.5, sy * 0.5
    wx = math.cos(ux * math.pi * 0.49)
    wy = math.cos(uy * math.pi * 0.49)
    w_c = max(0.0, wx * wy)
    ear = 1.0 + 0.024 * (ux * ux) * (uy * uy)
    px = ux * bx_h * ear
    py = uy * by_h * ear
    belly = math.pow(w_c, 0.38)
    thick_scale = 0.24 + 0.80 * belly
    pz = uz * bz_h * thick_scale
    if uz > 0.0:
        pz += 0.005 * math.sin(ux * 3.1 + fluff_seed) * math.cos(uy * 2.4) * w_c
    if cradle_dimple > 0.0 and uz > 0.0:
        dx = (ux - cradle_shift_x) / 0.54
        dy = (uy - 0.05) / 0.60
        pz -= cradle_dimple * math.exp(-(dx * dx + dy * dy))
    return Vector((px, py, pz))


def _emit_morph_pillow_part(
    bm: bmesh.types.BMesh,
    occ_positions: list[Vector],
    mat_idx: int,
    uv_scale: float,
    made_size: tuple[float, float, float],
    made_xf: Matrix,
    occ_size: tuple[float, float, float],
    occ_xf: Matrix,
    fluff_seed: float,
    occ_cradle_dimple: float = 0.0,
    occ_cradle_shift_x: float = 0.0,
) -> None:
    """
    Emits a smooth pure-quad pillow (9 x 9 x 5 grid -> ~512 tris, matching Subsurf-1 plushness!)
    directly into `bm` while simultaneously recording its exact vertex-matched `occupied` position!
    """
    u_pts = [-1.0, -0.86, -0.64, -0.34, 0.0, +0.34, +0.64, +0.86, +1.0]
    v_pts = [-1.0, -0.84, -0.60, -0.32, 0.0, +0.32, +0.60, +0.84, +1.0]
    w_pts = [-1.0, -0.58, 0.0, +0.58, +1.0]
    nu, nv, nw = len(u_pts), len(v_pts), len(w_pts)

    uv_layer = bm.loops.layers.uv.verify()
    vmap: dict[tuple[int, int, int], bmesh.types.BMVert] = {}
    uv_local: dict[tuple[int, int, int], tuple[float, float]] = {}

    def gv(iu: int, iv: int, iw: int) -> bmesh.types.BMVert:
        k = (iu, iv, iw)
        v = vmap.get(k)
        if v is None:
            ux, uy, uz = u_pts[iu], v_pts[iv], w_pts[iw]
            p_m_loc = _eval_pillow_local_pt(ux, uy, uz, made_size, fluff_seed, 0.0, 0.0)
            p_o_loc = _eval_pillow_local_pt(ux, uy, uz, occ_size, fluff_seed, occ_cradle_dimple, occ_cradle_shift_x)
            v = bm.verts.new(made_xf @ p_m_loc)
            occ_positions.append(occ_xf @ p_o_loc)
            uv_local[k] = (p_m_loc.x * uv_scale, p_m_loc.y * uv_scale)
            vmap[k] = v
        return v

    def add_quad(k0, k1, k2, k3):
        f = bm.faces.new((gv(*k0), gv(*k1), gv(*k2), gv(*k3)))
        f.material_index = mat_idx
        f.smooth = True
        for lp, kk in zip(f.loops, (k0, k1, k2, k3)):
            lp[uv_layer].uv = uv_local[kk]

    for iu in range(nu - 1):
        for iv in range(nv - 1):
            add_quad((iu, iv, nw - 1), (iu + 1, iv, nw - 1), (iu + 1, iv + 1, nw - 1), (iu, iv + 1, nw - 1))
            add_quad((iu, iv, 0), (iu, iv + 1, 0), (iu + 1, iv + 1, 0), (iu + 1, iv, 0))
    for iv in range(nv - 1):
        for iw in range(nw - 1):
            add_quad((nu - 1, iv, iw), (nu - 1, iv + 1, iw), (nu - 1, iv + 1, iw + 1), (nu - 1, iv, iw + 1))
            add_quad((0, iv, iw), (0, iv, iw + 1), (0, iv + 1, iw + 1), (0, iv + 1, iw))
    for iu in range(nu - 1):
        for iw in range(nw - 1):
            add_quad((iu, nv - 1, iw), (iu, nv - 1, iw + 1), (iu + 1, nv - 1, iw + 1), (iu + 1, nv - 1, iw))
            add_quad((iu, 0, iw), (iu + 1, 0, iw), (iu + 1, 0, iw + 1), (iu, 0, iw + 1))


def build_pillows_dynamic(root, mat_sheet, mat_throw) -> bpy.types.Object:
    """
    Unified-topology `Pillows_Dynamic`:
      - Basis: `made` (2 plush propped hotel pillows + centered accent lumbar)
      - Shape Key `occupied`: Pillow_L softens gently on -X, Pillow_R slides cleanly to
        center (x=+0.015, z=+0.705) with ergonomic head-cradle depression (y_cradle=0.545 m),
        and Pillow_Lumbar slides smoothly aside to corner (+0.415, +0.705) — ZERO crossing!
    """
    bm = bmesh.new()
    occ_positions: list[Vector] = []
    M_SHEET, M_THROW = 0, 1

    # Pillow L (-X side): stays on -X, softens & reclines cleanly from 23 deg -> 10 deg
    _emit_morph_pillow_part(
        bm, occ_positions, M_SHEET, uv_scale=2.2,
        made_size=(0.495, 0.172, 0.320),
        made_xf=gmat_trs(-0.268, 0.580, +0.725, rx_deg=+23.0, ry_deg=+3.5),
        occ_size=(0.455, 0.105, 0.285),
        occ_xf=gmat_trs(-0.275, 0.538, +0.738, rx_deg=+10.0, ry_deg=+9.0),
        fluff_seed=1.1, occ_cradle_dimple=0.018, occ_cradle_shift_x=+0.55,
    )
    # Pillow R (+X side -> primary head cradle at center x=+0.015, z=+0.725, y_cradle=0.545 m!)
    _emit_morph_pillow_part(
        bm, occ_positions, M_SHEET, uv_scale=2.2,
        made_size=(0.495, 0.172, 0.320),
        made_xf=gmat_trs(+0.268, 0.580, +0.725, rx_deg=+23.0, ry_deg=-3.0),
        occ_size=(0.540, 0.118, 0.305),
        occ_xf=gmat_trs(+0.015, 0.542, +0.725, rx_deg=+3.5, ry_deg=-2.0),
        fluff_seed=2.7, occ_cradle_dimple=0.048, occ_cradle_shift_x=-0.03,
    )
    # Accent Lumbar (stays strictly forward of pillow back-plane -> ZERO mid-morph pass-through!)
    _emit_morph_pillow_part(
        bm, occ_positions, M_THROW, uv_scale=1.9,
        made_size=(0.455, 0.162, 0.145),
        made_xf=gmat_trs(0.0, 0.566, +0.512, rx_deg=+34.0, ry_deg=+1.5),
        occ_size=(0.310, 0.106, 0.130),
        occ_xf=gmat_trs(+0.415, 0.534, +0.525, rx_deg=+12.0, ry_deg=-26.0),
        fluff_seed=4.2,
    )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")

    mesh = bpy.data.meshes.new("Pillows_Dynamic_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_sheet)
    mesh.materials.append(mat_throw)
    mesh.update()

    assert len(mesh.vertices) == len(occ_positions), f"Pillow vert mismatch: {len(mesh.vertices)} vs {len(occ_positions)}"

    obj = bpy.data.objects.new("Pillows_Dynamic", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root

    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_basis.value = 0.0
    sk_occ = obj.shape_key_add(name="occupied", from_mix=False)
    sk_occ.value = 0.0
    for vi, co in enumerate(occ_positions):
        sk_occ.data[vi].co = co
    mesh.update()
    return obj


# ===========================================================================
# PART 5: UNIFIED-TOPOLOGY CONTINUOUS SHAPE-KEY MORPHING BEDDING (`Bedding_Dynamic`)
# ===========================================================================
def drape_over_bed(
    sx: float,
    sz: float,
    y_top_base: float = 0.490,
    w_flat: float = 0.530,
    z_flat_s: float = -0.896,
    r_edge: float = 0.062,
    flare_rate: float = 0.10,
    ripple_amp: float = 0.005,
    ripple_freq: float = 10.0,
    ripple_phase: float = 0.0,
    max_abs_x: float = 0.618,
    min_z: float = -0.962,
) -> tuple[float, float, float, float]:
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
    if abs(gx) > max_abs_x:
        gx = math.copysign(max_abs_x, gx)
    if gz < min_z:
        gz = min_z
    return (gx, gy, gz, d_hang)


def _sleeping_body_elevation(gx: float, gz: float) -> float:
    ax = abs(gx)
    z_chest = abs(gz - 0.22) / 0.26
    x_chest = ax / 0.345
    h_chest = 0.218 * math.exp(-((x_chest ** 2.4) + (z_chest ** 2.2)))
    z_hip = abs(gz + 0.06) / 0.24
    x_hip = ax / 0.315
    h_hip = 0.204 * math.exp(-((x_hip ** 2.4) + (z_hip ** 2.0)))
    z_knee = abs(gz + 0.42) / 0.28
    h_leg_l = math.exp(-((abs(gx + 0.11) / 0.175) ** 2.2 + z_knee * z_knee))
    h_leg_r = math.exp(-((abs(gx - 0.11) / 0.175) ** 2.2 + z_knee * z_knee))
    h_legs = 0.208 * max(h_leg_l, h_leg_r, 0.86 * (h_leg_l + h_leg_r) * 0.55)
    z_foot = abs(gz + 0.82) / 0.145
    h_ft_l = math.exp(-((abs(gx + 0.095) / 0.155) ** 2.0 + z_foot * z_foot))
    h_ft_r = math.exp(-((abs(gx - 0.095) / 0.155) ** 2.0 + z_foot * z_foot))
    h_feet = 0.205 * max(h_ft_l, h_ft_r, 0.85 * (h_ft_l + h_ft_r) * 0.55)
    raw = max(h_chest, h_hip, h_legs, h_feet)
    bridge_torso = 0.188 * math.exp(-((ax / 0.32) ** 2.3)) * smoothstep(-0.88, -0.65, gz) * smoothstep(+0.45, +0.26, gz)
    h_body = max(raw, bridge_torso)
    edge_fade = 1.0 - smoothstep(0.46, 0.59, ax)
    foot_fade = smoothstep(-0.955, -0.875, gz)
    return h_body * edge_fade * foot_fade


def _compute_grid_normals(pts: list[list[Vector]]) -> list[list[Vector]]:
    nu, nv = len(pts), len(pts[0])
    nrms = [[Vector((0, 0, 1)) for _ in range(nv)] for _ in range(nu)]
    for i in range(nu):
        i0, i1 = max(0, i - 1), min(nu - 1, i + 1)
        for j in range(nv):
            j0, j1 = max(0, j - 1), min(nv - 1, j + 1)
            n = (pts[i][j1] - pts[i][j0]).cross(pts[i1][j] - pts[i0][j])
            nrms[i][j] = n.normalized() if n.length_squared > 1e-12 else Vector((0.0, 0.0, 1.0))
    return nrms


def _solidify_cloth_positions(
    mid_pts: list[list[Vector]],
    thick_grid: list[list[float]],
    full_underside: bool = False,
    tuck_rings: int = 1,
) -> list[Vector]:
    """
    Deterministic vertex position generator matching `emit_solidified_cloth_topology` 1:1!
    Order:
      1. Top surface grid (i in 0..nu-1, j in 0..nv-1)
      2. Bottom surface grid (all (i,j) if full_underside else border zone <= tuck_rings)
      3. Perimeter rounded mid-hem lip (clockwise around outer border)
    """
    nu, nv = len(mid_pts), len(mid_pts[0])
    nrms = _compute_grid_normals(mid_pts)
    out: list[Vector] = []

    # 1. Top surface
    for i in range(nu):
        for j in range(nv):
            ed = min(i, nu - 1 - i, j, nv - 1 - j)
            ht = 0.5 * thick_grid[i][j] * (0.48 if ed == 0 else (0.86 if ed == 1 else 1.0))
            out.append(mid_pts[i][j] + nrms[i][j] * ht)

    # 2. Bottom surface
    def is_border_zone(i: int, j: int) -> bool:
        return full_underside or (min(i, nu - 1 - i, j, nv - 1 - j) <= tuck_rings)

    for i in range(nu):
        for j in range(nv):
            if is_border_zone(i, j):
                ed = min(i, nu - 1 - i, j, nv - 1 - j)
                ht = 0.5 * thick_grid[i][j] * (0.48 if ed == 0 else (0.86 if ed == 1 else 1.0))
                out.append(mid_pts[i][j] - nrms[i][j] * ht)

    # 3. Perimeter mid-hem lip
    perim: list[tuple[int, int, int, int]] = []
    for i in range(nu - 1):
        perim.append((i, 0, 0, -1))
    for j in range(nv - 1):
        perim.append((nu - 1, j, +1, 0))
    for i in range(nu - 1, 0, -1):
        perim.append((i, nv - 1, 0, +1))
    for j in range(nv - 1, 0, -1):
        perim.append((0, j, -1, 0))

    for (i, j, odi, odj) in perim:
        ii = max(0, min(nu - 1, i - odi))
        jj = max(0, min(nv - 1, j - odj))
        out_dir = mid_pts[i][j] - mid_pts[ii][jj]
        if out_dir.length_squared > 1e-12:
            out_dir.normalize()
        else:
            out_dir = Vector((0.0, 0.0, 0.0))
        out.append(mid_pts[i][j] + out_dir * (0.30 * thick_grid[i][j]))

    return out


def _emit_solidified_cloth_topology(
    bm: bmesh.types.BMesh,
    mid_pts: list[list[Vector]],
    uv_grid: list[list[tuple[float, float]]],
    thick_grid: list[list[float]],
    mat_top: int,
    mat_bot: int,
    full_underside: bool = False,
    tuck_rings: int = 1,
) -> int:
    """Emits solidified cloth quads into `bm` in the EXACT vertex order of `_solidify_cloth_positions`."""
    nu, nv = len(mid_pts), len(mid_pts[0])
    positions = _solidify_cloth_positions(mid_pts, thick_grid, full_underside=full_underside, tuck_rings=tuck_rings)
    uv_layer = bm.loops.layers.uv.verify()
    idx = 0

    top_v: list[list[bmesh.types.BMVert]] = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            top_v[i][j] = bm.verts.new(positions[idx])
            idx += 1

    for i in range(nu - 1):
        for j in range(nv - 1):
            f = bm.faces.new((top_v[i][j], top_v[i][j + 1], top_v[i + 1][j + 1], top_v[i + 1][j]))
            f.material_index = mat_top
            f.smooth = True
            for lp, uvc in zip(f.loops, (uv_grid[i][j], uv_grid[i][j + 1], uv_grid[i + 1][j + 1], uv_grid[i + 1][j])):
                lp[uv_layer].uv = uvc

    def is_border_zone(i: int, j: int) -> bool:
        return full_underside or (min(i, nu - 1 - i, j, nv - 1 - j) <= tuck_rings)

    bot_v: list[list[bmesh.types.BMVert | None]] = [[None] * nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            if is_border_zone(i, j):
                bot_v[i][j] = bm.verts.new(positions[idx])
                idx += 1

    for i in range(nu - 1):
        for j in range(nv - 1):
            v00, v10, v11, v01 = bot_v[i][j], bot_v[i + 1][j], bot_v[i + 1][j + 1], bot_v[i][j + 1]
            if v00 and v10 and v11 and v01:
                f = bm.faces.new((v00, v10, v11, v01))
                f.material_index = mat_bot
                f.smooth = True
                for lp, uvc in zip(f.loops, (uv_grid[i][j], uv_grid[i + 1][j], uv_grid[i + 1][j + 1], uv_grid[i][j + 1])):
                    lp[uv_layer].uv = uvc

    perim: list[tuple[int, int]] = []
    for i in range(nu - 1):
        perim.append((i, 0))
    for j in range(nv - 1):
        perim.append((nu - 1, j))
    for i in range(nu - 1, 0, -1):
        perim.append((i, nv - 1))
    for j in range(nv - 1, 0, -1):
        perim.append((0, j))

    mid_hem_v: list[bmesh.types.BMVert] = []
    for _ in perim:
        mid_hem_v.append(bm.verts.new(positions[idx]))
        idx += 1

    assert idx == len(positions)
    n_p = len(perim)
    for k in range(n_p):
        kn = (k + 1) % n_p
        i0, j0 = perim[k]
        i1, j1 = perim[kn]
        t0, t1 = top_v[i0][j0], top_v[i1][j1]
        m0, m1 = mid_hem_v[k], mid_hem_v[kn]
        b0, b1 = bot_v[i0][j0], bot_v[i1][j1]
        uv0, uv1 = uv_grid[i0][j0], uv_grid[i1][j1]
        f_up = bm.faces.new((t0, t1, m1, m0))
        f_up.material_index = mat_top
        f_up.smooth = True
        for lp, uvc in zip(f_up.loops, (uv0, uv1, uv1, uv0)):
            lp[uv_layer].uv = uvc
        f_dn = bm.faces.new((m0, m1, b1, b0))
        f_dn.material_index = mat_bot
        f_dn.smooth = True
        for lp, uvc in zip(f_dn.loops, (uv0, uv1, uv1, uv0)):
            lp[uv_layer].uv = uvc
    return len(positions)


def _eval_folded_duvet_point(
    sx: float, sz: float, peel_side: float, y_extra: float = 0.0
) -> tuple[float, float, float, float]:
    """
    Evaluates a smooth diagonal folded-back duvet point on the symmetrical unified grid!
    `peel_side = -1.0` peels the -X aisle corner (East berths, including Player Berth 4);
    `peel_side = +1.0` peels the +X aisle corner (West berths, e.g. Keiko/Tessa/Nadya).
    Uses a generous plush roll radius (r_roll = 0.040 m) + smooth radial shoulder clearance
    (+25 mm) so BOTH +X and -X peels have ZERO sawtooth and ZERO skirt overlap!
    """
    # Mirror X into canonical -X peel frame (sx_c < 0 is peeled corner!), then mirror result back!
    sx_c = -peel_side * sx
    # Diagonal fold curve: sweeps from (-0.54, -0.27) across (0, +0.12) to (+0.45, +0.445)
    slope = 0.70
    inv_len = 1.0 / math.hypot(1.0, slope)
    nfx = -slope * inv_len   # -0.573 (points toward peeled -X/+Z corner)
    nfz = +1.0 * inv_len     # +0.819

    # Signed perpendicular distance past diagonal fold line (positive = rolled/reflected lapel!)
    t_along = sx_c * nfz - (sz - 0.12) * nfx
    fold_bow = 0.014 * math.sin(t_along * 2.8 + 0.2)
    d_f = (sx_c * nfx + (sz - 0.12) * nfz) + fold_bow
    r_roll = 0.038
    arc_roll = math.pi * r_roll

    if d_f <= 0.0:
        gx_c, gy, gz, d_hang = drape_over_bed(
            sx_c, sz, y_top_base=0.514, w_flat=0.530, z_flat_s=-0.896, r_edge=0.062,
            flare_rate=0.10, ripple_amp=0.004, ripple_freq=10.5, ripple_phase=0.5,
            max_abs_x=0.616, min_z=-0.960,
        )
        top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
        loft = (
            0.014 * math.cos(min(1.0, abs(sx_c) / 0.56) * math.pi * 0.45)
            + 0.004 * math.exp(-((d_f / 0.18) ** 2)) * math.sin(t_along * 9.0)
        ) * top_w
        gy += loft + y_extra * top_w
        return (-peel_side * gx_c, gy, gz, d_hang)

    px_line = sx_c - d_f * nfx
    pz_line = sz - d_f * nfz
    if d_f <= arc_roll:
        phi = d_f / r_roll  # 0 .. pi
        sx_eff = px_line + r_roll * math.sin(phi) * nfx
        sz_eff = pz_line + r_roll * math.sin(phi) * nfz
        roll_lift = r_roll * (1.0 - math.cos(phi))
        side_clear = 0.026 * (0.5 * (1.0 - math.cos(phi)))
    else:
        d_ref = d_f - arc_roll
        sx_eff = px_line - d_ref * nfx
        sz_eff = pz_line - d_ref * nfz
        settle = 0.016 * smoothstep(0.0, 0.45, d_ref)
        flap_wave = 0.004 * math.sin(d_ref * 10.5 + t_along * 4.5) * smoothstep(0.0, 0.12, d_ref)
        roll_lift = 2.0 * r_roll - settle + flap_wave
        side_clear = 0.026

    gx_c, gy, gz, d_hang = drape_over_bed(
        sx_eff, sz_eff, y_top_base=0.514, w_flat=0.530, z_flat_s=-0.896,
        r_edge=0.062 + side_clear, flare_rate=0.10, ripple_amp=0.003,
        ripple_freq=11.0, ripple_phase=0.9, max_abs_x=0.625, min_z=-0.962,
    )
    top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
    base_loft = 0.014 * math.cos(min(1.0, abs(sx_eff) / 0.56) * math.pi * 0.45) * top_w
    # Smooth vertical lift along top & rounded shoulder so zero blue/white overlap!
    gy += base_loft + roll_lift * (0.38 + 0.62 * top_w) + y_extra * (0.5 + 0.5 * top_w)
    return (-peel_side * gx_c, gy, gz, d_hang)


def _laplacian_smooth_fold_band(
    pts: list[list[Vector]], sx_vals: list[float], sz_vals: list[float], peel_side: float, passes: int = 2
) -> list[list[Vector]]:
    """
    Applies 2 gentle tangential smoothing passes STRICTLY inside the diagonal roll-crease band
    so a symmetrical rectangular cloth grid folds as smoothly as a crease-aligned mesh!
    """
    nu, nv = len(pts), len(pts[0])
    slope = 0.70
    inv_len = 1.0 / math.hypot(1.0, slope)
    nfx, nfz = -slope * inv_len, +1.0 * inv_len
    cur = [[pts[i][j].copy() for j in range(nv)] for i in range(nu)]

    for _ in range(passes):
        nxt = [[cur[i][j].copy() for j in range(nv)] for i in range(nu)]
        for i in range(1, nu - 1):
            for j in range(1, nv - 1):
                sx_c = -peel_side * sx_vals[i]
                sz = sz_vals[j]
                d_f = sx_c * nfx + (sz - 0.12) * nfz
                # Smooth weight peaks smoothly around the diagonal roll band [-0.04 .. +0.16 m]
                w_band = math.exp(-(((d_f - 0.06) / 0.085) ** 2))
                if w_band > 0.05:
                    avg = (cur[i - 1][j] + cur[i + 1][j] + cur[i][j - 1] + cur[i][j + 1]) * 0.25
                    nxt[i][j] = cur[i][j].lerp(avg, 0.42 * w_band)
        cur = nxt
    return cur


def _eval_peel_mid_duvet_point(
    sx: float, sz: float, peel_side: float, normal_extra: float = 0.0
) -> tuple[float, float, float]:
    """
    Evaluates a TRUE 90-degree billowing mid-peel cloth surface at `t = 0.5`!
    Because the cloth smoothly curves UP through 90 deg around the diagonal fold line,
    solidifying this mid-surface produces a true horizontal-tilted normal `n_half` that
    is orthogonal to both `+Y` (Basis) and `-Y` (Folded). Solving the corrective shape key as:
        `LiftKey = Basis + Solidify(MidHalf) - 0.5 * (Basis + Folded)`
    guarantees `||P_top(t) - P_bot(t)|| >= 2 * ht` at EVERY `t in [0, 1]` -> ZERO blue/white
    surface crossover, ZERO speckles, ZERO cuff bleed!
    """
    sx_c = -peel_side * sx
    slope = 0.70
    inv_len = 1.0 / math.hypot(1.0, slope)
    nfx = -slope * inv_len   # points toward peeled -X/+Z corner
    nfz = +1.0 * inv_len

    t_along = sx_c * nfz - (sz - 0.12) * nfx
    fold_bow = 0.014 * math.sin(t_along * 2.8 + 0.2)
    d_f = (sx_c * nfx + (sz - 0.12) * nfz) + fold_bow

    if d_f <= 0.0:
        gx_c, gy, gz, d_hang = drape_over_bed(
            sx_c, sz, y_top_base=0.514, w_flat=0.530, z_flat_s=-0.896, r_edge=0.062,
            flare_rate=0.10, ripple_amp=0.004, ripple_freq=10.5, ripple_phase=0.5,
            max_abs_x=0.616, min_z=-0.960,
        )
        top_w = 1.0 - smoothstep(0.0, 0.08, d_hang)
        loft = (
            0.014 * math.cos(min(1.0, abs(sx_c) / 0.56) * math.pi * 0.45)
            + 0.004 * math.exp(-((d_f / 0.18) ** 2)) * math.sin(t_along * 9.0)
        ) * top_w
        gy += loft + normal_extra * top_w
        if d_hang > 0.0 and normal_extra != 0.0:
            gx_c = math.copysign(min(0.628, abs(gx_c) + normal_extra * 0.5 * smoothstep(0.0, 0.05, d_hang)), gx_c)
        return (-peel_side * gx_c, gy, gz)

    # Project onto diagonal crease line, then curl smoothly UP through alpha (~95 deg)!
    px_line = sx_c - d_f * nfx
    pz_line = sz - d_f * nfz
    # Anchor point on bed surface along the crease line (clamped smoothly to bed/skirt)
    gx_line, gy_line, gz_line, dh_line = drape_over_bed(
        px_line, pz_line, y_top_base=0.514, w_flat=0.530, z_flat_s=-0.896, r_edge=0.064,
        flare_rate=0.10, ripple_amp=0.003, ripple_freq=10.5, ripple_phase=0.5,
        max_abs_x=0.618, min_z=-0.960,
    )
    top_w = 1.0 - smoothstep(0.0, 0.08, dh_line)
    gy_line += 0.014 * math.cos(min(1.0, abs(px_line) / 0.56) * math.pi * 0.45) * top_w

    # Smooth 90-deg roll into graceful arching hand-lifted sheet wave!
    r_mid = 0.075
    alpha_roll = 0.52 * math.pi  # ~93.6 deg
    arc_mid = r_mid * alpha_roll
    if d_f <= arc_mid:
        phi = d_f / r_mid
        along_nf = r_mid * math.sin(phi)
        lift_y = r_mid * (1.0 - math.cos(phi))
        # Local surface normal along the roll arc: cos(phi)*Y - sin(phi)*n_f
        ny_loc = math.cos(phi)
        nnf_loc = -math.sin(phi)
    else:
        d_ext = d_f - arc_mid
        # Smooth organic forward-billowing curve (continues slightly past vertical like pulled cloth!)
        curv = 0.34 * smoothstep(0.0, 0.55, d_ext)
        ang = alpha_roll + curv
        along_nf = r_mid * math.sin(alpha_roll) + d_ext * math.cos(ang) * 0.72
        lift_y = r_mid * (1.0 - math.cos(alpha_roll)) + d_ext * math.sin(ang) * 0.68
        ny_loc = math.cos(ang)
        nnf_loc = -math.sin(ang)

    # Gentle aisle-side outward clearance so side-skirt vertices clear mattress shoulder cleanly
    aisle_clear = -0.055 * smoothstep(0.40, 0.58, -sx_c) * smoothstep(0.02, 0.22, d_f)
    # Soft organic cloth billow wave along diagonal
    billow = 0.012 * math.sin(t_along * 4.5 + d_f * 5.0) * smoothstep(0.04, 0.25, d_f)

    gx_c = gx_line + along_nf * nfx + aisle_clear + (normal_extra + billow) * nnf_loc * nfx
    gz = gz_line + along_nf * nfz + (normal_extra + billow) * nnf_loc * nfz
    gy = gy_line + lift_y + (normal_extra + billow) * ny_loc

    # Ensure every lifted cloth vertex stays strictly clear above mattress top + lower duvet
    if abs(gx_c) < 0.595 and gz > -0.94:
        gy = max(gy, 0.548 + 0.045 * smoothstep(0.03, 0.20, d_f))

    return (-peel_side * gx_c, gy, gz)


def _build_peel_lift_corrective_positions(
    basis_pos: list[Vector],
    folded_pos: list[Vector],
    duvet_basis_g,
    cuff_basis_g,
    throw_basis_g,
    peel_side: float,
) -> list[Vector]:
    """
    Solves the EXACT solidified corrective shape key `LiftKey`:
        `LiftKey = Basis + Solidify(Mid90Deg) - 0.5 * (Basis + Folded)`
    so that `P(0.5) = Basis + 0.5*(Folded-Basis) + 1.0*(LiftKey-Basis) == Solidify(Mid90Deg)`!
    Result: true 3D 180-degree rotating cloth thickness (blue top & white underside NEVER cross!).
    """
    nu_d, nv_d = len(duvet_basis_g[0]), len(duvet_basis_g[0][0])
    half_w_d = 0.752
    sz_s_d, sz_n_d = -1.045, +0.440
    sx_vals = [(-1.0 + 2.0 * (i / (nu_d - 1))) * half_w_d for i in range(nu_d)]
    sz_vals = [
        sz_s_d + (1.0 - math.pow(1.0 - (j / (nv_d - 1)), 1.38)) * (sz_n_d - sz_s_d)
        for j in range(nv_d)
    ]

    mid_d_pts: list[list[Vector]] = []
    for i in range(nu_d):
        sx = sx_vals[i]
        col = []
        for j in range(nv_d):
            gx, gy, gz = _eval_peel_mid_duvet_point(sx, sz_vals[j], peel_side=peel_side, normal_extra=0.0)
            col.append(gvec(gx, gy, gz))
        mid_d_pts.append(col)
    mid_d_pts = _laplacian_smooth_fold_band(mid_d_pts, sx_vals, sz_vals, peel_side=peel_side, passes=2)

    # Cuff rides cleanly +15 mm outside the mid-peel duvet's exterior normal!
    nu_c, nv_c = len(cuff_basis_g[0]), len(cuff_basis_g[0][0])
    half_w_c = 0.742
    mid_c_pts: list[list[Vector]] = []
    for i in range(nu_c):
        u = -1.0 + 2.0 * (i / (nu_c - 1))
        sx = u * half_w_c
        col = []
        for j in range(nv_c):
            v = j / (nv_c - 1)
            sz_cuff = +0.315 + v * 0.125
            gx, gy, gz = _eval_peel_mid_duvet_point(sx, sz_cuff, peel_side=peel_side, normal_extra=0.018)
            col.append(gvec(gx, gy, gz))
        mid_c_pts.append(col)

    mid_solid: list[Vector] = []
    mid_solid.extend(_solidify_cloth_positions(mid_d_pts, duvet_basis_g[2], full_underside=True))
    mid_solid.extend(_solidify_cloth_positions(mid_c_pts, cuff_basis_g[2], full_underside=False, tuck_rings=1))
    # Foot throw is stationary during peel, so midpoint = exact average of Basis & Folded!
    n_throw_start = len(mid_solid)
    for vi in range(n_throw_start, len(basis_pos)):
        mid_solid.append(0.5 * (basis_pos[vi] + folded_pos[vi]))

    assert len(mid_solid) == len(basis_pos)
    out: list[Vector] = []
    for vi in range(len(basis_pos)):
        out.append(basis_pos[vi] + mid_solid[vi] - 0.5 * (basis_pos[vi] + folded_pos[vi]))
    return out


def _compute_bedding_grids(state_id: str) -> tuple[
    tuple[list[list[Vector]], list[list[tuple[float, float]]], list[list[float]]],
    tuple[list[list[Vector]], list[list[tuple[float, float]]], list[list[float]]],
    tuple[list[list[Vector]], list[list[tuple[float, float]]], list[list[float]]],
]:
    """
    Computes exact (mid_pts, uvs, thks) for ALL 3 sub-parts of `Bedding_Dynamic` with 100%
    IDENTICAL grid dimensions across every state:
      - Main Duvet:  36 x 26 (full 2-sided + rolled hem)
      - Top Cuff:    26 x 6  (1-ring tuck)
      - Foot Throw:  26 x 7  (1-ring tuck)
    """
    # -----------------------------------------------------------------------
    # 1. MAIN DUVET GRID (nu=36, nv=26 — dense in upper fold zone!)
    # -----------------------------------------------------------------------
    nu_d, nv_d = 36, 26
    half_w_d = 0.752
    sz_s_d, sz_n_d = -1.045, +0.440
    uv_scale_d = 1.15

    # Symmetrical X grid & upper-concentrated Z grid (dense ~3.8 cm quads across fold & chest!)
    sx_vals = [(-1.0 + 2.0 * (i / (nu_d - 1))) * half_w_d for i in range(nu_d)]
    # Power warp concentrates rows smoothly toward the North (+Z) upper half where folding happens
    sz_vals = [
        sz_s_d + (1.0 - math.pow(1.0 - (j / (nv_d - 1)), 1.38)) * (sz_n_d - sz_s_d)
        for j in range(nv_d)
    ]

    d_pts: list[list[Vector]] = []
    d_uvs: list[list[tuple[float, float]]] = []
    d_thk: list[list[float]] = []

    for i in range(nu_d):
        sx = sx_vals[i]
        u = sx / half_w_d
        cp, cu, ct = [], [], []
        for j in range(nv_d):
            sz = sz_vals[j]
            v = j / (nv_d - 1)
            if state_id == "made":
                gx, gy, gz, dh = drape_over_bed(
                    sx, sz, y_top_base=0.514, w_flat=0.530, z_flat_s=-0.896, r_edge=0.062,
                    flare_rate=0.10, ripple_amp=0.004, ripple_freq=10.0, ripple_phase=0.2,
                    max_abs_x=0.616, min_z=-0.960,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                loft = (
                    0.015 * math.cos(min(1.0, abs(sx) / 0.56) * math.pi * 0.45)
                    + 0.004 * math.sin(sx * 5.2 + sz * 3.8)
                    + 0.0025 * math.cos(sx * 8.5 - sz * 6.0)
                ) * tw
                gy += loft
                thk = 0.016 + 0.009 * tw
            elif state_id in ("folded_back_minus_x", "folded_back_plus_x"):
                peel_side = -1.0 if state_id == "folded_back_minus_x" else +1.0
                gx, gy, gz, dh = _eval_folded_duvet_point(sx, sz, peel_side=peel_side, y_extra=0.0)
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                thk = 0.016 + 0.006 * tw
            elif state_id == "tucked_occupied":
                # Pulls slightly tighter over the sleeper's torso/hips/knees/feet!
                sx_occ = sx * 0.94
                sz_occ = -1.035 + ((sz - sz_s_d) / (sz_n_d - sz_s_d)) * (0.415 - (-1.035))
                gx, gy, gz, dh = drape_over_bed(
                    sx_occ, sz_occ, y_top_base=0.514, w_flat=0.524, z_flat_s=-0.895, r_edge=0.058,
                    flare_rate=0.10, ripple_amp=0.007, ripple_freq=11.0, ripple_phase=1.7,
                    max_abs_x=0.614, min_z=-0.960,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                h_body = _sleeping_body_elevation(gx, gz) * tw
                flank = smoothstep(0.14, 0.28, abs(gx)) * (1.0 - smoothstep(0.42, 0.56, abs(gx))) * tw
                t_fold = 0.0085 * flank * math.sin(gz * 12.5 + abs(gx) * 14.0) * (0.5 + 0.5 * math.cos(gz * 5.0))
                gy += h_body + t_fold + 0.010 * tw
                thk = 0.016 + 0.008 * tw
            elif state_id == "messy":
                # Diagonally kicked/tossed-back rumpled morning bed!
                sx_raw = sx * 0.96 + 0.042
                z_n_edge = (
                    0.06
                    + 0.21 * math.tanh(u * 1.45)
                    + 0.075 * math.sin(u * 4.4 - 0.5)
                    + 0.035 * math.cos(u * 7.5 + 1.1)
                )
                z_s_edge = -1.040 + 0.040 * math.sin(u * 3.1 + 0.8)
                v_lin = (sz - sz_s_d) / (sz_n_d - sz_s_d)
                sz_m = z_s_edge + v_lin * (z_n_edge - z_s_edge)
                sx_m = sx_raw + 0.028 * math.sin(v_lin * 5.2 + u * 2.2) * smoothstep(0.25, 0.95, v_lin)
                gx, gy, gz, dh = drape_over_bed(
                    sx_m, sz_m, y_top_base=0.514, w_flat=0.526, z_flat_s=-0.894, r_edge=0.060,
                    flare_rate=0.12, ripple_amp=0.012, ripple_freq=12.5, ripple_phase=3.2,
                    max_abs_x=0.616, min_z=-0.960,
                )
                tw = 1.0 - smoothstep(0.0, 0.09, dh)
                diag1 = (gx * 0.65 - gz * 0.76) * 8.5
                diag2 = (gx * 0.42 + gz * 0.91) * 6.2
                bunch = math.exp(-(((v_lin - 0.82) / 0.24) ** 2)) * (0.65 + 0.35 * smoothstep(-0.7, 0.6, u))
                ridge_main = 0.088 * bunch * (0.58 + 0.42 * math.sin(u * 5.5 + 0.4))
                folds_mid = (
                    0.042 * (0.5 + 0.5 * math.sin(diag1 + 0.8)) * smoothstep(0.15, 0.85, v_lin)
                    + 0.024 * (0.5 + 0.5 * math.cos(diag2 - 0.4)) * smoothstep(0.10, 0.90, v_lin)
                    + 0.012 * (0.5 + 0.5 * math.sin(gx * 13.0 + gz * 10.5))
                )
                lip = 0.020 * math.sin(smoothstep(0.84, 1.0, v_lin) * math.pi)
                gy += (ridge_main + folds_mid + lip + 0.012) * tw
                thk = 0.016 + 0.010 * tw
            else:
                raise ValueError(state_id)

            cp.append(gvec(gx, gy, gz))
            cu.append((sx * uv_scale_d, sz * uv_scale_d))
            ct.append(thk)
        d_pts.append(cp)
        d_uvs.append(cu)
        d_thk.append(ct)

    if state_id in ("folded_back_minus_x", "folded_back_plus_x"):
        peel_side = -1.0 if state_id == "folded_back_minus_x" else +1.0
        d_pts = _laplacian_smooth_fold_band(d_pts, sx_vals, sz_vals, peel_side=peel_side, passes=2)

    # -----------------------------------------------------------------------
    # 2. TOP SHEET CUFF (nu=26, nv=6 — moves seamlessly WITH the duvet!)
    # -----------------------------------------------------------------------
    nu_c, nv_c = 26, 6
    half_w_c = 0.742
    c_zs, c_zn = +0.312, +0.472
    c_pts: list[list[Vector]] = []
    c_uvs: list[list[tuple[float, float]]] = []
    c_thk: list[list[float]] = []

    for i in range(nu_c):
        u = -1.0 + 2.0 * (i / (nu_c - 1))
        sx = u * half_w_c
        cp, cu, ct = [], [], []
        for j in range(nv_c):
            v = j / (nv_c - 1)
            sz_base = c_zs + v * (c_zn - c_zs)
            if state_id == "made":
                gx, gy, gz, dh = drape_over_bed(
                    sx, sz_base, y_top_base=0.526, w_flat=0.530, z_flat_s=-0.896, r_edge=0.065,
                    flare_rate=0.10, ripple_amp=0.005, ripple_freq=10.5, ripple_phase=0.4,
                    max_abs_x=0.620, min_z=-0.962,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                crest = 0.011 * math.sin(v * math.pi)
                n_tuck = -0.022 * smoothstep(0.68, 1.0, v) * (1.0 - smoothstep(0.0, 0.12, dh))
                gy += 0.014 * tw + crest + n_tuck
                if dh > 0.0:
                    gx = math.copysign(min(0.625, abs(gx) + 0.007 * smoothstep(0.0, 0.05, dh)), gx)
            elif state_id in ("folded_back_minus_x", "folded_back_plus_x"):
                # Cuff rides WITH the duvet: peels smoothly onto the folded white lapel on the open side,
                # and stays hugged cleanly along the unfolded upper cuff on the far side!
                peel_side = -1.0 if state_id == "folded_back_minus_x" else +1.0
                sz_cuff = +0.315 + v * 0.125
                gx, gy, gz, dh = _eval_folded_duvet_point(sx, sz_cuff, peel_side=peel_side, y_extra=0.012)
                if dh > 0.0:
                    gx = math.copysign(min(0.628, abs(gx) + 0.005 * smoothstep(0.0, 0.05, dh)), gx)
            elif state_id == "tucked_occupied":
                sx_o = sx * 0.94
                sz_o = +0.325 + v * (+0.432 - (+0.325))
                gx, gy, gz, dh = drape_over_bed(
                    sx_o, sz_o, y_top_base=0.526, w_flat=0.524, z_flat_s=-0.895, r_edge=0.063,
                    flare_rate=0.10, ripple_amp=0.005, ripple_freq=10.5, ripple_phase=0.4,
                    max_abs_x=0.618, min_z=-0.962,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                crest = 0.011 * math.sin(v * math.pi)
                n_tuck = -0.020 * smoothstep(0.68, 1.0, v) * (1.0 - smoothstep(0.0, 0.12, dh))
                gy += (_sleeping_body_elevation(gx, gz) + 0.014) * tw + crest + n_tuck
                if dh > 0.0:
                    gx = math.copysign(min(0.624, abs(gx) + 0.007 * smoothstep(0.0, 0.05, dh)), gx)
            elif state_id == "messy":
                # Rumpled white top sheet peeking out organically ahead of the pushed-back duvet!
                sx_m = sx * 0.85
                z_edge_s = 0.05 + 0.19 * math.tanh(u * 1.4) + 0.05 * math.sin(u * 4.0)
                sz_m = (z_edge_s - 0.06) + v * 0.24
                gx, gy, gz, dh = drape_over_bed(
                    sx_m, sz_m, y_top_base=0.502, w_flat=0.524, z_flat_s=-0.894, r_edge=0.060,
                    flare_rate=0.11, ripple_amp=0.009, ripple_freq=12.0, ripple_phase=2.1,
                    max_abs_x=0.618, min_z=-0.960,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                crumple = (
                    0.020 * (0.5 + 0.5 * math.sin(sx_m * 7.2 - sz_m * 9.0 + 0.5)) * smoothstep(0.25, 0.95, v)
                    + 0.010 * (0.5 + 0.5 * math.cos(sx_m * 11.0 + sz_m * 6.0))
                ) * tw
                gy += crumple
            cp.append(gvec(gx, gy, gz))
            cu.append((sx * 2.0, sz_base * 2.0))
            ct.append(0.011)
        c_pts.append(cp)
        c_uvs.append(cu)
        c_thk.append(ct)

    # -----------------------------------------------------------------------
    # 3. RIBBED-KNIT FOOT THROW (nu=26, nv=7 — continuous drape over foot!)
    # -----------------------------------------------------------------------
    nu_t, nv_t = 26, 7
    half_w_t = 0.785
    t_zs, t_zn = -0.900, -0.575
    t_zmid = 0.5 * (t_zs + t_zn)
    t_pts: list[list[Vector]] = []
    t_uvs: list[list[tuple[float, float]]] = []
    t_thk: list[list[float]] = []

    for i in range(nu_t):
        u = -1.0 + 2.0 * (i / (nu_t - 1))
        sx = u * half_w_t
        cp, cu, ct = [], [], []
        for j in range(nv_t):
            v = j / (nv_t - 1)
            sz_raw = t_zs + v * (t_zn - t_zs)
            if state_id == "made":
                gx, gy, gz, dh = drape_over_bed(
                    sx, sz_raw, y_top_base=0.532, w_flat=0.530, z_flat_s=-0.896, r_edge=0.066,
                    flare_rate=0.11, ripple_amp=0.006, ripple_freq=14.0, ripple_phase=1.3,
                    max_abs_x=0.620, min_z=-0.964,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                gy += 0.016 * tw + 0.004 * math.sin(sx * 9.0 + sz_raw * 5.0) * tw
                if dh > 0.0:
                    gx = math.copysign(min(0.626, abs(gx) + 0.009 * smoothstep(0.0, 0.05, dh)), gx)
            elif state_id in ("folded_back_minus_x", "folded_back_plus_x"):
                sz_f = -0.905 + v * (-0.595 - (-0.905))
                gx, gy, gz, dh = drape_over_bed(
                    sx, sz_f, y_top_base=0.532, w_flat=0.530, z_flat_s=-0.896, r_edge=0.066,
                    flare_rate=0.11, ripple_amp=0.006, ripple_freq=14.0, ripple_phase=1.3,
                    max_abs_x=0.620, min_z=-0.964,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                gy += 0.016 * tw + 0.004 * math.sin(sx * 9.0 + sz_f * 5.0) * tw
                if dh > 0.0:
                    gx = math.copysign(min(0.626, abs(gx) + 0.009 * smoothstep(0.0, 0.05, dh)), gx)
            elif state_id == "tucked_occupied":
                sx_o = sx * 0.97
                sz_o = -0.900 + v * (-0.595 - (-0.900))
                gx, gy, gz, dh = drape_over_bed(
                    sx_o, sz_o, y_top_base=0.532, w_flat=0.526, z_flat_s=-0.896, r_edge=0.066,
                    flare_rate=0.11, ripple_amp=0.006, ripple_freq=14.0, ripple_phase=1.3,
                    max_abs_x=0.620, min_z=-0.964,
                )
                tw = 1.0 - smoothstep(0.0, 0.08, dh)
                gy += (_sleeping_body_elevation(gx, gz) + 0.036) * tw + 0.004 * math.sin(sx_o * 9.0 + sz_o * 5.0) * tw
                if dh > 0.0:
                    gx = math.copysign(min(0.626, abs(gx) + 0.009 * smoothstep(0.0, 0.05, dh)), gx)
            elif state_id == "messy":
                sx_m = sx * 0.97
                skew_tan = math.tan(math.radians(-15.5))
                sz_m = (-0.915 + v * (-0.565 - (-0.915))) + sx_m * skew_tan + 0.019 * math.sin(sx_m * 4.5 + v * 2.2)
                gx, gy, gz, dh = drape_over_bed(
                    sx_m, sz_m, y_top_base=0.532, w_flat=0.528, z_flat_s=-0.896, r_edge=0.066,
                    flare_rate=0.12, ripple_amp=0.013, ripple_freq=14.0, ripple_phase=1.3,
                    max_abs_x=0.620, min_z=-0.964,
                )
                tw = 1.0 - smoothstep(0.0, 0.09, dh)
                wave = 0.028 * (0.55 * math.sin(sx_m * 5.2 - sz_m * 6.5) + 0.45 * math.cos(sx_m * 3.1 + sz_m * 8.0))
                gy += (0.056 + 0.034 * (0.5 + 0.5 * math.sin(gx * 6.5 - gz * 8.5 + 0.6)) + wave) * tw
                if dh > 0.0:
                    gx = math.copysign(min(0.626, abs(gx) + 0.009 * smoothstep(0.0, 0.05, dh)), gx)
            cp.append(gvec(gx, gy, gz))
            cu.append((sx * 1.65, (sz_raw - t_zmid) * 1.65))
            ct.append(0.015)
        t_pts.append(cp)
        t_uvs.append(cu)
        t_thk.append(ct)

    return (d_pts, d_uvs, d_thk), (c_pts, c_uvs, c_thk), (t_pts, t_uvs, t_thk)


def _grids_to_flat_positions(duvet_g, cuff_g, throw_g) -> list[Vector]:
    out: list[Vector] = []
    out.extend(_solidify_cloth_positions(duvet_g[0], duvet_g[2], full_underside=True))
    out.extend(_solidify_cloth_positions(cuff_g[0], cuff_g[2], full_underside=False, tuck_rings=1))
    out.extend(_solidify_cloth_positions(throw_g[0], throw_g[2], full_underside=False, tuck_rings=1))
    return out


def build_bedding_dynamic(root, mat_duvet, mat_sheet, mat_throw) -> bpy.types.Object:
    """
    Single unified-topology continuous cloth mesh `Bedding_Dynamic` carrying 6 real Blender
    Shape Keys on top of `Basis` (`made`):
      - `folded_back_plus_x`  (West berth open aisle on +X)
      - `folded_back_minus_x` (East berth open aisle on -X, e.g. Player Berth 4)
      - `peel_lift_plus_x`    (parabolic hand-lift arc corrective for +X peel -> 0 mid-morph clip!)
      - `peel_lift_minus_x`   (parabolic hand-lift arc corrective for -X peel -> 0 mid-morph clip!)
      - `tucked_occupied`     (supine adult body drape + chest cuff + tented foot throw)
      - `messy`               (rumpled kicked-back morning bed + exposed crumpled sheet)
    """
    basis_d, basis_c, basis_t = _compute_bedding_grids("made")
    fold_px_d, fold_px_c, fold_px_t = _compute_bedding_grids("folded_back_plus_x")
    fold_mx_d, fold_mx_c, fold_mx_t = _compute_bedding_grids("folded_back_minus_x")
    tuck_d, tuck_c, tuck_t = _compute_bedding_grids("tucked_occupied")
    messy_d, messy_c, messy_t = _compute_bedding_grids("messy")

    # Compute solidified flat positions for Basis & target states first
    basis_pos = _grids_to_flat_positions(basis_d, basis_c, basis_t)
    fold_px_pos = _grids_to_flat_positions(fold_px_d, fold_px_c, fold_px_t)
    fold_mx_pos = _grids_to_flat_positions(fold_mx_d, fold_mx_c, fold_mx_t)
    tuck_pos = _grids_to_flat_positions(tuck_d, tuck_c, tuck_t)
    messy_pos = _grids_to_flat_positions(messy_d, messy_c, messy_t)

    # Exact solidified 90-degree billowing cloth corrective arcs (ZERO top/bot surface crossover!)
    lift_px_pos = _build_peel_lift_corrective_positions(
        basis_pos, fold_px_pos, basis_d, basis_c, basis_t, peel_side=+1.0
    )
    lift_mx_pos = _build_peel_lift_corrective_positions(
        basis_pos, fold_mx_pos, basis_d, basis_c, basis_t, peel_side=-1.0
    )

    # Emit Basis topology ONCE (triangulated cleanly before attaching Shape Keys!)
    bm = bmesh.new()
    M_DUVET, M_SHEET, M_THROW = 0, 1, 2
    n_d = _emit_solidified_cloth_topology(bm, basis_d[0], basis_d[1], basis_d[2], M_DUVET, M_SHEET, full_underside=True)
    n_c = _emit_solidified_cloth_topology(bm, basis_c[0], basis_c[1], basis_c[2], M_SHEET, M_SHEET, full_underside=False, tuck_rings=1)
    n_t = _emit_solidified_cloth_topology(bm, basis_t[0], basis_t[1], basis_t[2], M_THROW, M_THROW, full_underside=False, tuck_rings=1)
    total_v = n_d + n_c + n_t

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")

    mesh = bpy.data.meshes.new("Bedding_Dynamic_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_duvet)
    mesh.materials.append(mat_sheet)
    mesh.materials.append(mat_throw)
    mesh.update()

    assert len(mesh.vertices) == total_v, f"Bedding_Dynamic vert count mismatch: {len(mesh.vertices)} vs {total_v}"

    obj = bpy.data.objects.new("Bedding_Dynamic", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root

    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_basis.value = 0.0

    key_specs = [
        ("folded_back_plus_x", fold_px_pos),
        ("folded_back_minus_x", fold_mx_pos),
        ("peel_lift_plus_x", lift_px_pos),
        ("peel_lift_minus_x", lift_mx_pos),
        ("tucked_occupied", tuck_pos),
        ("messy", messy_pos),
    ]
    for kname, verts_co in key_specs:
        assert len(verts_co) == total_v, f"Shape key {kname} count mismatch: {len(verts_co)} vs {total_v}"
        sk = obj.shape_key_add(name=kname, from_mix=False)
        sk.value = 0.0
        for vi, co in enumerate(verts_co):
            sk.data[vi].co = co
    mesh.update()
    return obj


# ===========================================================================
# PART 6: VERIFICATION STATS & CLEAN GLB EXPORT (WITH MORPH TARGETS + NORMALS!)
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
        sk_names = [kb.name for kb in mesh.shape_keys.key_blocks] if mesh.shape_keys else []

        # Compute AABB across Basis AND all shape keys!
        mw = obj.matrix_world
        ox, oy, oz = [], [], []
        for v in mesh.vertices:
            w = mw @ v.co
            gx, gy, gz = float(w.x), float(w.z), float(-w.y)
            ox.append(gx); oy.append(gy); oz.append(gz)
        sk_aabbs = {}
        if mesh.shape_keys:
            for kb in mesh.shape_keys.key_blocks:
                if kb.name == "Basis":
                    continue
                kx, ky, kz = [], [], []
                for p in kb.data:
                    w = mw @ p.co
                    kx.append(float(w.x)); ky.append(float(w.z)); kz.append(float(-w.y))
                sk_aabbs[kb.name] = {
                    "min_g": [round(min(kx), 4), round(min(ky), 4), round(min(kz), 4)],
                    "max_g": [round(max(kx), 4), round(max(ky), 4), round(max(kz), 4)],
                }

        node_stats[obj.name] = {
            "tris": n_tris,
            "verts": len(mesh.vertices),
            "materials": m_names,
            "shape_keys": sk_names,
            "aabb_min_godot": [round(min(ox), 4), round(min(oy), 4), round(min(oz), 4)],
            "aabb_max_godot": [round(max(ox), 4), round(max(oy), 4), round(max(oz), 4)],
            "shape_key_aabbs": sk_aabbs,
        }

    active_tris = (
        node_stats["BedFrame_Base"]["tris"]
        + node_stats["Drawer_PlusX"]["tris"]
        + node_stats["Mattress_FittedSheet"]["tris"]
        + node_stats["Pillows_Dynamic"]["tris"]
        + node_stats["Bedding_Dynamic"]["tris"]
    )
    return {
        "total_tris": total_tris,
        "active_tris": active_tris,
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
        export_morph=True,
        export_morph_normal=True,
        export_morph_tangent=False,
        export_extras=True,
    )
    return round(os.path.getsize(filepath) / (1024.0 * 1024.0), 3)


def build_hab_bed_hero(tex: dict[str, tuple[str, str, str]]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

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
    build_pillows_dynamic(root, mat_sheet, mat_throw)
    build_bedding_dynamic(root, mat_duvet, mat_sheet, mat_throw)

    stats = compute_bed_stats()
    stats["file"] = os.path.basename(BED_GLB)
    stats["path"] = BED_GLB
    stats["size_mb"] = export_glb_clean(BED_GLB)

    print("=" * 88)
    print(f"EXPORTED MORPHABLE HERO BED: {BED_GLB} ({stats['size_mb']} MB, budget <= 7.5 MB)")
    print(f"  TOTAL_TRIS={stats['total_tris']:,} | ACTIVE_TRIS={stats['active_tris']:,} (budget <= 11,000)")
    print(f"  MATS={stats['material_count']} | LIGHTS={stats['lights_count']} | NEG_SCALES={stats['negative_scale_nodes']}")
    for nname, nd in stats["nodes"].items():
        sk_info = f" | KEYS={nd['shape_keys']}" if nd["shape_keys"] else ""
        print(f"    - {nname:22s}: {nd['tris']:5d} tris | AABB={nd['aabb_min_godot']}..{nd['aabb_max_godot']}{sk_info}")
        for kn, ka in nd.get("shape_key_aabbs", {}).items():
            print(f"        key[{kn:20s}]: AABB={ka['min_g']}..{ka['max_g']}")
    print("=" * 88)

    # Hard self-verification assertions!
    assert stats["lights_count"] == 0, "GLB must contain ZERO lights!"
    assert len(stats["negative_scale_nodes"]) == 0, f"Negative scales found: {stats['negative_scale_nodes']}"
    assert stats["material_count"] <= 7, f"Too many materials: {stats['material_count']}"
    assert stats["active_tris"] <= 11000, f"Active tris {stats['active_tris']} exceeds 11,000!"
    assert stats["size_mb"] <= 7.5, f"GLB size {stats['size_mb']} MB exceeds 7.5 MB budget!"
    matt_top = stats["nodes"]["Mattress_FittedSheet"]["aabb_max_godot"][1]
    assert abs(matt_top - 0.490) <= 0.002, f"Mattress top y={matt_top} must equal 0.490 m!"
    bd = stats["nodes"]["Bedding_Dynamic"]
    for sk_check in ("folded_back_plus_x", "folded_back_minus_x", "tucked_occupied", "messy"):
        mnx = bd["shape_key_aabbs"][sk_check]["min_g"][0]
        mxx = bd["shape_key_aabbs"][sk_check]["max_g"][0]
        assert mnx >= -0.636 and mxx <= +0.636, f"{sk_check} X bounds [{mnx}, {mxx}] exceed +-0.635 m!"
    return stats


# ===========================================================================
# PART 7: CYCLES INTERMEDIATE MORPH QA STRIP RENDERER
#   Imports the ACTUAL exported hab_bed_hero.glb and renders labeled intermediate
#   morph contact strips (folded 0/0.35/0.7/1, tucked 0/0.5/1, messy 1/0.5/0)!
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


def _setup_cycles_studio(scene: bpy.types.Scene, w: int = 800, h: int = 580, samples: int = 36, wall_x_sign: float = +1.0) -> None:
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

    world = bpy.data.worlds.new("BedMorphQAWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.28

    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fm = bpy.data.materials.new("QA_FloorMat")
    fb = fm.node_tree.nodes.get("Principled BSDF")
    fb.inputs["Base Color"].default_value = (0.14, 0.11, 0.09, 1.0)
    fb.inputs["Roughness"].default_value = 0.72
    fl.data.materials.append(fm)

    # Outer wall at x = wall_x_sign * 0.66 m
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=gvec(wall_x_sign * 0.78, 1.25, 0.0))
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

    s = -wall_x_sign  # Aisle side
    add_area("KeyLight", (s * 2.2, 2.35, -1.1), (0.0, 0.48, 0.0), 190.0, 1.8, (1.0, 0.93, 0.84))
    add_area("FillLight", (s * 2.4, 1.65, +1.8), (0.0, 0.48, 0.1), 80.0, 2.2, (0.84, 0.91, 1.0))
    add_area("RimLight", (-s * 0.3, 2.10, +1.9), (0.0, 0.55, 0.0), 85.0, 1.4, (1.0, 0.90, 0.78))


def _apply_qa_morphs(aisle_sign: float, folded: float, tucked: float, messy: float, pillow_occ: float) -> None:
    dp = bpy.data.objects.get("Drawer_PlusX")
    dm = bpy.data.objects.get("Drawer_MinusX")
    if dp:
        dp.hide_render = not (aisle_sign > 0.0)
        dp.hide_viewport = not (aisle_sign > 0.0)
    if dm:
        dm.hide_render = not (aisle_sign < 0.0)
        dm.hide_viewport = not (aisle_sign < 0.0)

    bd = bpy.data.objects.get("Bedding_Dynamic")
    if bd and bd.data.shape_keys:
        kbs = bd.data.shape_keys.key_blocks
        lift = math.sin(max(0.0, min(1.0, folded)) * math.pi)
        vals = {
            "folded_back_plus_x": folded if aisle_sign > 0.0 else 0.0,
            "peel_lift_plus_x": lift if aisle_sign > 0.0 else 0.0,
            "folded_back_minus_x": folded if aisle_sign < 0.0 else 0.0,
            "peel_lift_minus_x": lift if aisle_sign < 0.0 else 0.0,
            "tucked_occupied": tucked,
            "messy": messy,
        }
        for k, val in vals.items():
            if k in kbs:
                kbs[k].value = float(val)

    pd = bpy.data.objects.get("Pillows_Dynamic")
    if pd and pd.data.shape_keys and "occupied" in pd.data.shape_keys.key_blocks:
        pd.data.shape_keys.key_blocks["occupied"].value = float(pillow_occ)
    bpy.context.view_layer.update()


def _render_cam(scene, out_png: str, cam_g, target_g, lens_mm: float = 34.0) -> None:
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


def _stitch_strip(frame_specs: list[tuple[str, str]], out_path: str) -> str:
    imgs = [Image.open(p).convert("RGB") for p, _ in frame_specs]
    w, h = imgs[0].size
    bar_h = 36
    canvas = Image.new("RGB", (w * len(imgs), h + bar_h), (24, 26, 30))
    draw = ImageDraw.Draw(canvas)
    for idx, (im, (_, label)) in enumerate(zip(imgs, frame_specs)):
        canvas.paste(im, (idx * w, bar_h))
        draw.rectangle([idx * w, 0, (idx + 1) * w - 1, bar_h - 1], fill=(28, 32, 38))
        draw.text((idx * w + 14, 10), label, fill=(238, 234, 224))
    canvas.save(out_path, "PNG", optimize=True)
    for p, _ in frame_specs:
        try:
            os.remove(p)
        except OSError:
            pass
    print(f"[QA Strip] Saved -> {out_path}")
    return out_path


def render_morph_qa_strips() -> list[str]:
    outputs: list[str] = []

    # --- STRIPS 1, 2, 3: East Berth (aisle = -X, Player Berth 4 slate-blue + terracotta) ---
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=BED_GLB)
    _setup_cycles_studio(scene, w=820, h=580, samples=34, wall_x_sign=+1.0)
    _tint_material_for_qa("Mat_Bed_Duvet_Quilt", (0.33, 0.42, 0.50))
    _tint_material_for_qa("Mat_Bed_Throw_Knit", (0.62, 0.37, 0.28))

    cam_e = (-2.15, 1.52, -1.68)
    tgt_e = (0.04, 0.46, +0.04)

    # Strip 1: Folded Peel 0.0 -> 0.35 -> 0.70 -> 1.0 (verifies smooth parabolic peel arc, zero clipping!)
    f_specs = []
    for t_val in (0.0, 0.35, 0.70, 1.0):
        _apply_qa_morphs(-1.0, folded=t_val, tucked=0.0, messy=0.0, pillow_occ=0.0)
        tmp = os.path.join(QA_RENDER_DIR, f"_tmp_fold_e_{int(t_val*100)}.png")
        _render_cam(scene, tmp, cam_e, tgt_e, lens_mm=34.0)
        f_specs.append((tmp, f"East Berth (-X) Peel | folded={t_val:.2f} | lift={math.sin(t_val*math.pi):.2f}"))
    outputs.append(_stitch_strip(f_specs, os.path.join(QA_RENDER_DIR, "qa_strip_folded_peel_minus_x.png")))

    # Strip 2: Tucked Pull-Up (0.0 -> 0.50 -> 1.00, with pillow_occ 0.0 -> 0.50 -> 1.00!)
    t_specs = []
    for t_val in (0.0, 0.50, 1.0):
        _apply_qa_morphs(-1.0, folded=0.0, tucked=t_val, messy=0.0, pillow_occ=t_val)
        tmp = os.path.join(QA_RENDER_DIR, f"_tmp_tuck_{int(t_val*100)}.png")
        _render_cam(scene, tmp, cam_e, tgt_e, lens_mm=34.0)
        t_specs.append((tmp, f"Tucked Pull-Up | tucked={t_val:.2f} | pillow_occ={t_val:.2f}"))
    outputs.append(_stitch_strip(t_specs, os.path.join(QA_RENDER_DIR, "qa_strip_tucked_pullup.png")))

    # Strip 3: Messy -> Make Bed (messy = 1.00 -> 0.50 -> 0.00!)
    m_specs = []
    for m_val in (1.0, 0.50, 0.0):
        _apply_qa_morphs(-1.0, folded=0.0, tucked=0.0, messy=m_val, pillow_occ=0.0)
        tmp = os.path.join(QA_RENDER_DIR, f"_tmp_messy_{int(m_val*100)}.png")
        _render_cam(scene, tmp, cam_e, tgt_e, lens_mm=34.0)
        m_specs.append((tmp, f"Make Bed Sweep | messy={m_val:.2f}"))
    outputs.append(_stitch_strip(m_specs, os.path.join(QA_RENDER_DIR, "qa_strip_messy_to_made.png")))

    # --- STRIP 4: West Berth (+X aisle, e.g. Dr. Keiko indigo + moss throw!) ---
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=BED_GLB)
    _setup_cycles_studio(scene, w=820, h=580, samples=34, wall_x_sign=-1.0)
    _tint_material_for_qa("Mat_Bed_Duvet_Quilt", (0.19, 0.26, 0.40))
    _tint_material_for_qa("Mat_Bed_Throw_Knit", (0.32, 0.46, 0.30))

    cam_w = (+2.15, 1.52, -1.68)
    tgt_w = (-0.04, 0.46, +0.04)
    w_specs = []
    for t_val in (0.0, 0.35, 0.70, 1.0):
        _apply_qa_morphs(+1.0, folded=t_val, tucked=0.0, messy=0.0, pillow_occ=0.0)
        tmp = os.path.join(QA_RENDER_DIR, f"_tmp_fold_w_{int(t_val*100)}.png")
        _render_cam(scene, tmp, cam_w, tgt_w, lens_mm=34.0)
        w_specs.append((tmp, f"West Berth (+X) Peel | folded={t_val:.2f} | lift={math.sin(t_val*math.pi):.2f}"))
    outputs.append(_stitch_strip(w_specs, os.path.join(QA_RENDER_DIR, "qa_strip_folded_peel_plus_x.png")))

    return outputs


def main() -> None:
    print("[Watney Protocol] Building Morphable Hero Bed (Pure Blender 5.3.1 + Unified Shape-Key Cloth)")
    force_tex = "--refresh-tex" in sys.argv
    tex = ensure_textures_2k(TEX_CACHE_DIR, force=force_tex)
    stats = build_hab_bed_hero(tex)

    manifest_path = os.path.join(QA_RENDER_DIR, "bed_morph_stats.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(f"[Stats] Wrote -> {manifest_path}")

    if "--render-qa" in sys.argv:
        print("[QA] Rendering 4 Cycles intermediate morph QA strips (14 total studio frames)...")
        render_morph_qa_strips()
        print("[QA] All morph QA strips complete!")


if __name__ == "__main__":
    main()
