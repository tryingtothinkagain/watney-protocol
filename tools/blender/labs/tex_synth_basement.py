"""
tex_synth_basement.py — Pure-Procedural 2K PBR + Windows GDI+ Stencil Synthesizer
for Pure-Gemini-Neon Basement Hall Hero Pass (H1 Nadya 5-Axis CNC Shop & H3 Mei 1350C Basalt Kiln Hall).

ZERO AI image generation. ZERO repository edits.
Uses NumPy + Pillow + Windows System.Drawing (GDI+) vector typography (UTF-8 BOM PS1 for crisp Cyrillic & °C).
Generates 2048x2048 Albedo, ORM (R=AO, G=Roughness, B=Metallic), OpenGL (+Y) Normal, Glass RGBA, and Emissive maps
strictly inside scratch/basement_hero_halls/textures/.
"""

from __future__ import annotations

import math
import os
import subprocess
import numpy as np
from PIL import Image


# ===========================================================================
# VECTORIZED PROCEDURAL NOISE & PBR HELPERS
# ===========================================================================
def tile_noise(h: int, w: int, fy: int, fx: int, seed: int) -> np.ndarray:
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
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def fbm(h: int, w: int, fy0: int, fx0: int, octaves: int, seed: int, persistence: float = 0.5) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    fy, fx = fy0, fx0
    for i in range(octaves):
        acc += amp * tile_noise(h, w, min(h, fy), min(w, fx), seed + i * 73)
        norm += amp
        fy *= 2
        fx *= 2
        amp *= persistence
    return acc / max(norm, 1e-6)


def height_to_normal_gl(hmap: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """OpenGL (+Y up) tangent-space normal map from float32 heightmap in [0, 1]."""
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy_up = (np.roll(hmap, 1, axis=0) - np.roll(hmap, -1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy_up * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1)


def save_rgb(arr: np.ndarray, path: str) -> str:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(path, "PNG", optimize=True)
    return path


def save_rgba(arr: np.ndarray, path: str) -> str:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGBA").save(path, "PNG", optimize=True)
    return path


def paste_region(dst_rgb: np.ndarray, dst_orm: np.ndarray, dst_h: np.ndarray,
                 y0: int, x0: int, rgb: np.ndarray, ao: np.ndarray, rough: np.ndarray,
                 metal: np.ndarray, hmap: np.ndarray) -> None:
    hh, ww = rgb.shape[:2]
    dst_rgb[y0:y0 + hh, x0:x0 + ww] = rgb
    dst_orm[y0:y0 + hh, x0:x0 + ww, 0] = ao
    dst_orm[y0:y0 + hh, x0:x0 + ww, 1] = rough
    dst_orm[y0:y0 + hh, x0:x0 + ww, 2] = metal
    dst_h[y0:y0 + hh, x0:x0 + ww] = hmap


def composite_gdi_rgba(dst_rgb: np.ndarray, gdi_png_path: str,
                       dst_orm: np.ndarray | None = None,
                       rough_override: float | None = None,
                       metal_override: float | None = None,
                       dst_h: np.ndarray | None = None,
                       bump_delta: float = 0.0) -> None:
    """Alpha-composites a 2K GDI+ overlay PNG onto dst_rgb (and optionally tweaks ORM/height)."""
    img = Image.open(gdi_png_path).convert("RGBA")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    a = arr[:, :, 3:4]
    rgb = arr[:, :, :3]
    dst_rgb[:] = dst_rgb * (1.0 - a) + rgb * a
    mask = a[:, :, 0]
    if dst_orm is not None:
        if rough_override is not None:
            dst_orm[:, :, 1] = dst_orm[:, :, 1] * (1.0 - mask) + rough_override * mask
        if metal_override is not None:
            dst_orm[:, :, 2] = dst_orm[:, :, 2] * (1.0 - mask) + metal_override * mask
    if dst_h is not None and abs(bump_delta) > 1e-6:
        dst_h[:] = np.clip(dst_h + mask * bump_delta, 0.0, 1.0)


# ===========================================================================
# PROCEDURAL MATERIAL SWATCH GENERATORS (Pure NumPy)
# ===========================================================================
def swatch_powder_coat(h: int, w: int, base_rgb: tuple[float, float, float],
                       seed: int, rough_base: float = 0.36, metal_val: float = 0.14,
                       panel_grid: tuple[int, int] | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    n_macro = fbm(h, w, 6, 6, 4, seed)
    n_peel = tile_noise(h, w, 240, 240, seed + 17)
    n_fine = tile_noise(h, w, 480, 480, seed + 31)
    col = np.array(base_rgb, dtype=np.float32)[None, None, :]
    rgb = np.clip(col * (0.94 + 0.10 * n_macro[:, :, None] + 0.03 * (n_peel[:, :, None] - 0.5)), 0.0, 1.0)
    ao = np.clip(0.92 + 0.08 * n_macro, 0.0, 1.0)
    rough = np.clip(rough_base + 0.08 * (n_macro - 0.5) + 0.04 * (n_peel - 0.5), 0.12, 0.92)
    metal = np.full((h, w), metal_val, dtype=np.float32)
    hmap = np.clip(0.50 + 0.09 * (n_peel - 0.5) + 0.04 * (n_fine - 0.5), 0.0, 1.0)

    if panel_grid is not None:
        ny, nx = panel_grid
        yy = np.arange(h)[:, None]
        xx = np.arange(w)[None, :]
        sy = h // ny
        sx = w // nx
        seam = ((yy % sy) < 3) | ((xx % sx) < 3)
        rgb[seam] *= 0.65
        ao[seam] *= 0.55
        hmap[seam] = 0.22
        rough[seam] = np.clip(rough[seam] + 0.18, 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_brushed_metal(h: int, w: int, base_rgb: tuple[float, float, float],
                         seed: int, rough_base: float = 0.28, metal_val: float = 0.92,
                         horizontal: bool = True, heat_tint: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    if horizontal:
        grain = fbm(h, w, 180, 8, 3, seed)
        fine = tile_noise(h, w, 460, 14, seed + 13)
    else:
        grain = fbm(h, w, 8, 180, 3, seed)
        fine = tile_noise(h, w, 14, 460, seed + 13)
    mott = fbm(h, w, 6, 6, 3, seed + 29)
    col = np.array(base_rgb, dtype=np.float32)[None, None, :]
    rgb = col * (0.86 + 0.20 * grain[:, :, None] + 0.08 * (fine[:, :, None] - 0.5))
    if heat_tint:
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        band = np.clip(0.5 + 0.5 * np.sin((yy * 2.2 + mott * 0.7) * math.pi), 0.0, 1.0)
        straw = np.array([0.82, 0.64, 0.40], dtype=np.float32)[None, None, :]
        blue = np.array([0.42, 0.48, 0.66], dtype=np.float32)[None, None, :]
        tint = straw * (1.0 - band[:, :, None]) + blue * band[:, :, None]
        rgb = rgb * 0.52 + tint * 0.48
    rgb = np.clip(rgb, 0.0, 1.0)
    ao = np.clip(0.88 + 0.12 * mott, 0.0, 1.0)
    rough = np.clip(rough_base + 0.12 * (grain - 0.5) + 0.06 * (mott - 0.5), 0.10, 0.75)
    metal = np.full((h, w), metal_val, dtype=np.float32)
    hmap = np.clip(0.50 + 0.18 * (grain - 0.5) + 0.08 * (fine - 0.5), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_cast_iron(h: int, w: int, base_rgb: tuple[float, float, float],
                     seed: int, rough_base: float = 0.52, metal_val: float = 0.55) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    n1 = fbm(h, w, 16, 16, 4, seed)
    n2 = tile_noise(h, w, 280, 280, seed + 19)
    n3 = tile_noise(h, w, 512, 512, seed + 41)
    dimple = 0.55 * n2 + 0.45 * n3
    col = np.array(base_rgb, dtype=np.float32)[None, None, :]
    rgb = np.clip(col * (0.84 + 0.24 * n1[:, :, None] + 0.10 * (dimple[:, :, None] - 0.5)), 0.0, 1.0)
    ao = np.clip(0.84 + 0.16 * dimple, 0.0, 1.0)
    rough = np.clip(rough_base + 0.18 * (1.0 - dimple) + 0.08 * (n1 - 0.5), 0.24, 0.88)
    metal = np.full((h, w), metal_val, dtype=np.float32)
    hmap = np.clip(0.50 + 0.28 * (dimple - 0.5) + 0.12 * (n1 - 0.5), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_titanium_milled(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Machined Ti-6Al-4V aerospace billet with crisp concentric face-mill toolpath swirls!"""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    r1 = np.sqrt((xx - 0.35) ** 2 + (yy - 0.45) ** 2)
    r2 = np.sqrt((xx - 0.72) ** 2 + (yy - 0.58) ** 2)
    swirl = 0.5 + 0.25 * np.sin(r1 * 210.0) + 0.25 * np.sin(r2 * 185.0)
    fine = tile_noise(h, w, 260, 260, seed)
    col = np.array([0.66, 0.65, 0.63], dtype=np.float32)[None, None, :]
    rgb = np.clip(col * (0.90 + 0.14 * swirl[:, :, None] + 0.05 * (fine[:, :, None] - 0.5)), 0.0, 1.0)
    ao = np.clip(0.92 + 0.08 * swirl, 0.0, 1.0)
    rough = np.clip(0.22 + 0.10 * (1.0 - swirl), 0.12, 0.42)
    metal = np.full((h, w), 0.94, dtype=np.float32)
    hmap = np.clip(0.50 + 0.18 * (swirl - 0.5), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_hazard_chevron(h: int, w: int, seed: int, stripe_freq: float = 10.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    phase = (xx + yy * 0.85) * stripe_freq
    stripe = (np.floor(phase) % 2.0) < 1.0
    n = fbm(h, w, 12, 12, 3, seed)
    scuff = tile_noise(h, w, 180, 180, seed + 11)
    c_yel = np.array([0.91, 0.68, 0.07], dtype=np.float32)
    c_blk = np.array([0.075, 0.078, 0.085], dtype=np.float32)
    rgb = np.where(stripe[:, :, None], c_yel[None, None, :], c_blk[None, None, :]).astype(np.float32)
    rgb = np.clip(rgb * (0.90 + 0.14 * n[:, :, None] - 0.06 * (scuff[:, :, None] < 0.12)), 0.0, 1.0)
    ao = np.clip(0.90 + 0.10 * n, 0.0, 1.0)
    rough = np.clip(0.38 + 0.12 * (n - 0.5) + 0.10 * (~stripe).astype(np.float32), 0.22, 0.72)
    metal = np.full((h, w), 0.08, dtype=np.float32)
    hmap = np.clip(0.50 + 0.08 * (scuff - 0.5) + 0.04 * stripe.astype(np.float32), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_rubber_tread(h: int, w: int, seed: int, yellow_border: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    # Diamond plate / industrial anti-fatigue mat ribs
    u = (xx * 24.0) % 1.0
    v = (yy * 16.0) % 1.0
    d1 = np.abs(u - 0.5) + np.abs(v - 0.5) * 0.45
    d2 = np.abs(((xx * 24.0 + 0.5) % 1.0) - 0.5) * 0.45 + np.abs(((yy * 16.0 + 0.5) % 1.0) - 0.5)
    tread = ((d1 < 0.22) | (d2 < 0.22)).astype(np.float32)
    n = fbm(h, w, 16, 16, 3, seed)
    speck = tile_noise(h, w, 320, 320, seed + 9)
    rgb = np.full((h, w, 3), 0.095, dtype=np.float32)
    rgb += (0.025 * tread + 0.02 * (n - 0.5) + 0.015 * (speck - 0.5))[:, :, None]
    if yellow_border:
        bd = (xx < 0.055) | (xx > 0.945) | (yy < 0.075) | (yy > 0.925)
        yel = np.array([0.88, 0.66, 0.08], dtype=np.float32)[None, None, :]
        rgb = np.where(bd[:, :, None], yel * (0.90 + 0.14 * n[:, :, None]), rgb)
    rgb = np.clip(rgb, 0.0, 1.0)
    ao = np.clip(0.76 + 0.24 * tread, 0.0, 1.0)
    rough = np.clip(0.78 - 0.10 * tread + 0.08 * (speck - 0.5), 0.48, 0.95)
    metal = np.zeros((h, w), dtype=np.float32)
    hmap = np.clip(0.35 + 0.42 * tread + 0.08 * (speck - 0.5), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_abrasive_wheel(h: int, w: int, base_rgb: tuple[float, float, float],
                          seed: int, grit: int = 320) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    g1 = tile_noise(h, w, grit, grit, seed)
    g2 = tile_noise(h, w, min(512, grit * 2), min(512, grit * 2), seed + 23)
    n = fbm(h, w, 10, 10, 3, seed + 5)
    grain = 0.55 * g1 + 0.45 * g2
    col = np.array(base_rgb, dtype=np.float32)[None, None, :]
    rgb = np.clip(col * (0.76 + 0.34 * grain[:, :, None] + 0.12 * (n[:, :, None] - 0.5)), 0.0, 1.0)
    ao = np.clip(0.70 + 0.30 * grain, 0.0, 1.0)
    rough = np.clip(0.86 + 0.12 * (1.0 - grain), 0.72, 0.99)
    metal = np.full((h, w), 0.05, dtype=np.float32)
    hmap = np.clip(0.25 + 0.60 * grain, 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_refractory_brick(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """High-alumina white ceramic-fiber refractory brick for 1,350C electric kiln!"""
    n1 = fbm(h, w, 12, 12, 4, seed)
    pore = tile_noise(h, w, 340, 340, seed + 17)
    fine = tile_noise(h, w, 512, 512, seed + 37)
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    # Subtle brick mortar grid (6 rows x 4 cols)
    row_i = np.floor(yy * 6.0)
    xx_off = (xx * 4.0 + 0.5 * (row_i % 2.0)) % 1.0
    yy_off = (yy * 6.0) % 1.0
    joint = (yy_off < 0.032) | (xx_off < 0.022)
    # Warm thermal toast near bottom/inner edge
    scorch = np.clip((yy - 0.58) * 1.4, 0.0, 0.45) * (0.5 + 0.5 * n1)
    c_white = np.array([0.74, 0.71, 0.65], dtype=np.float32)[None, None, :]
    c_toast = np.array([0.58, 0.46, 0.34], dtype=np.float32)[None, None, :]
    rgb = c_white * (1.0 - scorch[:, :, None]) + c_toast * scorch[:, :, None]
    rgb *= (0.86 + 0.16 * n1[:, :, None] - 0.14 * (pore[:, :, None] < 0.22))
    rgb[joint] *= 0.52
    rgb = np.clip(rgb, 0.0, 1.0)
    ao = np.clip(0.86 + 0.14 * pore - 0.28 * joint.astype(np.float32), 0.0, 1.0)
    rough = np.clip(0.90 + 0.08 * (1.0 - pore), 0.80, 0.99)
    metal = np.zeros((h, w), dtype=np.float32)
    hmap = np.clip(0.55 + 0.22 * (pore - 0.5) + 0.10 * (fine - 0.5) - 0.34 * joint.astype(np.float32), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_basalt_wool(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Dark felted spun Martian basalt-fiber mineral wool!"""
    f1 = fbm(h, w, 90, 18, 4, seed)
    f2 = fbm(h, w, 24, 110, 4, seed + 31)
    n = fbm(h, w, 10, 10, 3, seed + 59)
    fibers = 0.52 * f1 + 0.48 * f2
    c_dark = np.array([0.075, 0.072, 0.068], dtype=np.float32)[None, None, :]
    c_bronze = np.array([0.165, 0.145, 0.125], dtype=np.float32)[None, None, :]
    rgb = c_dark * (1.0 - fibers[:, :, None]) + c_bronze * fibers[:, :, None]
    rgb = np.clip(rgb * (0.85 + 0.28 * n[:, :, None]), 0.0, 1.0)
    ao = np.clip(0.68 + 0.32 * fibers, 0.0, 1.0)
    rough = np.clip(0.84 + 0.14 * (1.0 - fibers), 0.72, 0.98)
    metal = np.full((h, w), 0.06, dtype=np.float32)
    hmap = np.clip(0.25 + 0.58 * fibers + 0.12 * n, 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_raw_basalt_clay(h: int, w: int, seed: int, wet: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Raw Martian basalt clay: matte bone-dry ash-gray greenware OR slick damp dark-gray wheel clay."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    n = fbm(h, w, 10, 10, 4, seed)
    speck = tile_noise(h, w, 320, 320, seed + 19)
    # Concentric potter's wheel throwing striations along horizontal axis
    rings = 0.5 + 0.5 * np.sin((yy * 58.0 + n * 1.4) * math.tau)
    if wet:
        c_base = np.array([0.21, 0.205, 0.20], dtype=np.float32)[None, None, :]
        rough_base = 0.34
    else:
        # Distinct matte chalky gray greenware (unmistakably unfired vs glossy upstairs stoneware!)
        c_base = np.array([0.46, 0.45, 0.435], dtype=np.float32)[None, None, :]
        rough_base = 0.90
    rgb = c_base * (0.88 + 0.16 * n[:, :, None] + 0.06 * (rings[:, :, None] - 0.5))
    # Tiny dark volcanic basalt mineral flecks
    fleck = (speck < 0.08).astype(np.float32)
    rgb = np.clip(rgb * (1.0 - 0.32 * fleck[:, :, None]), 0.0, 1.0)
    ao = np.clip(0.84 + 0.12 * rings + 0.04 * n, 0.0, 1.0)
    rough = np.clip(rough_base + 0.08 * (1.0 - rings) + 0.06 * (n - 0.5), 0.20, 0.98)
    metal = np.zeros((h, w), dtype=np.float32)
    hmap = np.clip(0.50 + 0.22 * (rings - 0.5) + 0.10 * (n - 0.5) - 0.14 * fleck, 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_birch_wood(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Warm oiled studio ash/birch wood for Mei's potter's stool and ware-boards."""
    n_warp = fbm(h, w, 4, 2, 4, seed)
    n_plank = fbm(h, w, 14, 3, 4, seed + 11)
    fine = tile_noise(h, w, 240, 16, seed + 23)
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    rings = 0.5 + 0.5 * np.sin((yy * 11.0 + n_warp * 1.6) * math.pi)
    band = 0.4 * rings + 0.6 * n_plank
    c1 = np.array([0.52, 0.39, 0.24], dtype=np.float32)[None, None, :]
    c2 = np.array([0.74, 0.60, 0.41], dtype=np.float32)[None, None, :]
    rgb = np.clip(c1 * (1.0 - band[:, :, None]) + c2 * band[:, :, None] + 0.03 * (fine[:, :, None] - 0.5), 0.0, 1.0)
    ao = np.clip(0.88 + 0.12 * band, 0.0, 1.0)
    rough = np.clip(0.54 + 0.14 * (1.0 - band), 0.34, 0.78)
    metal = np.zeros((h, w), dtype=np.float32)
    hmap = np.clip(0.50 + 0.14 * (band - 0.5) + 0.06 * (fine - 0.5), 0.0, 1.0)
    return rgb, ao, rough, metal, hmap


def swatch_glaze_test_tiles(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """4-column glaze test strip atlas: raw clay bottom foot + 4 distinct glossy basalt glazes on upper 68%."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    n = fbm(h, w, 14, 14, 4, seed)
    speck = tile_noise(h, w, 260, 260, seed + 17)
    # 4 glaze colors across X columns: iron-amber, basalt-obsidian, martian-celadon, ochre-rust
    cols = [
        np.array([0.62, 0.29, 0.09], dtype=np.float32),
        np.array([0.11, 0.11, 0.12], dtype=np.float32),
        np.array([0.17, 0.42, 0.39], dtype=np.float32),
        np.array([0.52, 0.37, 0.19], dtype=np.float32),
    ]
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    c_raw = np.array([0.48, 0.46, 0.44], dtype=np.float32)
    drip_y = 0.68 + 0.05 * np.sin(xx * math.tau * 8.0) + 0.04 * (n - 0.5)
    is_glaze = yy < drip_y
    for i, c in enumerate(cols):
        m = (xx >= i * 0.25) & (xx < (i + 1) * 0.25 + 1e-4)
        g_col = c[None, None, :] * (0.82 + 0.32 * n[:, :, None] + 0.12 * (speck[:, :, None] > 0.85))
        r_col = c_raw[None, None, :] * (0.90 + 0.16 * n[:, :, None])
        rgb = np.where(m[:, :, None], np.where(is_glaze[:, :, None], g_col, r_col), rgb)
    rgb = np.clip(rgb, 0.0, 1.0)
    ao = np.clip(0.88 + 0.12 * n, 0.0, 1.0)
    rough = np.where(is_glaze, np.clip(0.14 + 0.08 * n, 0.08, 0.30), np.clip(0.88 + 0.08 * n, 0.78, 0.96)).astype(np.float32)
    metal = np.where(is_glaze, 0.06, 0.0).astype(np.float32)
    hmap = np.where(is_glaze, 0.58 + 0.08 * n, 0.46 + 0.12 * (speck - 0.5)).astype(np.float32)
    return rgb, ao, rough, metal, hmap


# ===========================================================================
# WINDOWS GDI+ 2K VECTOR STENCILING & HMI SCREEN RENDERER (Pure System.Drawing)
# ===========================================================================
GDI_PS1_SCRIPT = r'''
param([string]$OutDir)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

function New-Canvas([int]$w, [int]$h, [int]$a, [int]$r, [int]$gCol, [int]$b) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::FromArgb($a, $r, $gCol, $b))
    return @($bmp, $g)
}

function Draw-Text($g, [string]$txt, [string]$fontName, [float]$size, $style, $color, [float]$x, [float]$y, [float]$w, [float]$h, [string]$align="Center") {
    $f = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $br = New-Object System.Drawing.SolidBrush($color)
    $sf = New-Object System.Drawing.StringFormat([System.Drawing.StringFormat]::GenericTypographic)
    if ($align -eq "Left") { $sf.Alignment = [System.Drawing.StringAlignment]::Near }
    elseif ($align -eq "Right") { $sf.Alignment = [System.Drawing.StringAlignment]::Far }
    else { $sf.Alignment = [System.Drawing.StringAlignment]::Center }
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $rect = New-Object System.Drawing.RectangleF($x, $y, $w, $h)
    $g.DrawString($txt, $f, $br, $rect, $sf)
    $f.Dispose(); $br.Dispose(); $sf.Dispose()
}

function Fill-Rect($g, $color, [float]$x, [float]$y, [float]$w, [float]$h) {
    $br = New-Object System.Drawing.SolidBrush($color)
    $g.FillRectangle($br, $x, $y, $w, $h)
    $br.Dispose()
}

function Draw-Rect($g, $color, [float]$lw, [float]$x, [float]$y, [float]$w, [float]$h) {
    $p = New-Object System.Drawing.Pen($color, $lw)
    $g.DrawRectangle($p, $x, $y, $w, $h)
    $p.Dispose()
}

function Draw-HazardStripe($g, [float]$x, [float]$y, [float]$w, [float]$h, [float]$step=26) {
    $state = $g.Save()
    $g.SetClip((New-Object System.Drawing.RectangleF($x, $y, $w, $h)))
    Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 232, 174, 18)) $x $y $w $h
    $br = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 20, 22, 26))
    for ($sx = $x - $h; $sx -lt ($x + $w + $h); $sx += ($step * 2)) {
        $pts = @(
            (New-Object System.Drawing.PointF($sx, ($y + $h))),
            (New-Object System.Drawing.PointF(($sx + $step), ($y + $h))),
            (New-Object System.Drawing.PointF(($sx + $step + $h), $y)),
            (New-Object System.Drawing.PointF(($sx + $h), $y))
        )
        $g.FillPolygon($br, $pts)
    }
    $br.Dispose()
    $g.Restore($state)
}

$Bold = [System.Drawing.FontStyle]::Bold
$Reg  = [System.Drawing.FontStyle]::Regular
$CWhite = [System.Drawing.Color]::FromArgb(255, 242, 244, 248)
$CSub   = [System.Drawing.Color]::FromArgb(255, 178, 188, 202)
$CDark  = [System.Drawing.Color]::FromArgb(255, 22, 25, 30)
$CChar  = [System.Drawing.Color]::FromArgb(255, 34, 38, 46)
$CYel   = [System.Drawing.Color]::FromArgb(255, 238, 182, 24)
$CAmb   = [System.Drawing.Color]::FromArgb(255, 255, 146, 26)
$CRed   = [System.Drawing.Color]::FromArgb(255, 214, 42, 34)
$CCyn   = [System.Drawing.Color]::FromArgb(255, 58, 218, 242)
$CGrn   = [System.Drawing.Color]::FromArgb(255, 64, 226, 118)

# ===========================================================================
# 1. CNC ENCLOSURE STENCILS & PENDANT KEYPAD OVERLAY (2048x2048 transparent)
#    Regions (PIL top-left pixels):
#      Header Banner  : x=[0..1024],   y=[1024..1280]  (MERIDIAN FAB-01 // 5-AXIS CNC)
#      Cyrillic Decal : x=[0..1024],   y=[1280..1536]  (НАДЯ · ЦЕХ-1 // ОСТОРОЖНО)
#      Safety Placard : x=[0..1024],   y=[1536..2048]  (Machine Spec & Coolant Lockout)
#      Pendant Keypad : x=[1024..2048],y=[1024..2048]  (CNC Operator Keypad, Dials, Softkeys)
# ===========================================================================
$c = New-Canvas 2048 2048 0 0 0 0; $bmp=$c[0]; $g=$c[1]

# 1A: Header Banner (0, 1024, 1024, 256)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 28, 32, 39)) 12 1036 1000 232
Draw-Rect $g $CYel 6 18 1042 988 220
Fill-Rect $g $CYel 18 1042 26 220
Fill-Rect $g $CYel 980 1042 26 220
Draw-Text $g "MERIDIAN FAB-01 // 5-AXIS CNC" "Segoe UI" 54 $Bold $CWhite 54 1054 916 106 "Center"
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 54, 62, 74)) 80 1166 864 4
Draw-Text $g "SIMULTANEOUS 5-AXIS TRUNNION  ·  24,000 RPM HSK-63A  ·  Ti-6Al-4V" "Consolas" 24 $Bold $CYel 54 1180 916 64 "Center"

# 1B: Cyrillic Shop Decal (0, 1280, 1024, 256)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 26, 29, 35)) 16 1292 992 232
Draw-HazardStripe $g 22 1298 980 34 22
Draw-HazardStripe $g 22 1484 980 34 22
Draw-Rect $g $CYel 4 22 1298 980 220
Fill-Rect $g $CRed 44 1348 16 120
Draw-Text $g "НАДЯ · ЦЕХ-1 // ОСТОРОЖНО" "Segoe UI" 56 $Bold $CWhite 72 1344 910 86 "Center"
Draw-Text $g "ВЫСОКИЕ ОБОРОТЫ ШПИНДЕЛЯ · ЗАЩИТНЫЕ ОЧКИ ОБЯЗАТЕЛЬНЫ" "Segoe UI" 22 $Bold $CYel 72 1424 910 48 "Center"

# 1C: Machine Safety / Specs Placard (0, 1536, 1024, 512)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 32, 36, 44)) 24 1560 976 464
Draw-Rect $g $CSub 5 30 1566 964 452
Fill-Rect $g $CYel 30 1566 964 78
Draw-Text $g "CAUTION — AUTOMATIC TOOL CHANGER (16-POCKET ATC)" "Segoe UI" 32 $Bold $CDark 40 1572 944 66 "Center"
Draw-Text $g "SPINDLE: 24,000 RPM / 28 kW DIRECT DRIVE" "Consolas" 28 $Bold $CWhite 60 1668 900 48 "Left"
Draw-Text $g "TRUNNION: A ±115° / C 360° CONTINUOUS" "Consolas" 28 $Bold $CWhite 60 1724 900 48 "Left"
Draw-Text $g "COOLANT: 40 BAR THROUGH-SPINDLE + AUGER" "Consolas" 28 $Bold $CWhite 60 1780 900 48 "Left"
Draw-Text $g "POWER: 480V 3-PHASE / LOCKOUT BEFORE SERVICE" "Consolas" 28 $Bold $CAmb 60 1836 900 48 "Left"
Draw-HazardStripe $g 48 1916 928 76 28

# 1D: CNC Control Pendant Keypad Panel (1024, 1024, 1024, 1024)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 34, 38, 45)) 1024 1024 1024 1024
Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 72, 80, 92)) 6 1044 1044 984 984
Draw-Text $g "MERIDIAN CNC-5X OPERATOR INTERFACE" "Segoe UI" 30 $Bold $CSub 1060 1054 952 54 "Center"

# Key grid (6 cols x 4 rows)
$keys = @(
    @("PROG","OFFSET","SET","POS","ALARM","GRAPH"),
    @("X","Y","Z","A","C","F / S"),
    @("7","8","9","G","M","T"),
    @("4","5","6","1","2","3")
)
for ($r=0; $r -lt 4; $r++) {
    for ($k=0; $k -lt 6; $k++) {
        $kx = 1074 + $k * 154
        $ky = 1134 + $r * 116
        Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 56, 62, 72)) $kx $ky 136 94
        Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 110, 120, 134)) 3 $kx $ky 136 94
        Draw-Text $g $keys[$r][$k] "Consolas" 28 $Bold $CWhite $kx $ky 136 94 "Center"
    }
}
# Cycle Start (Green), Feed Hold (Amber), Reset (Red)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 28, 152, 68)) 1084 1640 280 120
Draw-Rect $g $CWhite 4 1084 1640 280 120
Draw-Text $g "CYCLE START" "Segoe UI" 32 $Bold $CWhite 1084 1640 280 120 "Center"

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 214, 134, 18)) 1396 1640 280 120
Draw-Rect $g $CWhite 4 1396 1640 280 120
Draw-Text $g "FEED HOLD" "Segoe UI" 32 $Bold $CDark 1396 1640 280 120 "Center"

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 184, 38, 34)) 1708 1640 280 120
Draw-Rect $g $CWhite 4 1708 1640 280 120
Draw-Text $g "SPINDLE STOP" "Segoe UI" 30 $Bold $CWhite 1708 1640 280 120 "Center"

# Rotary Override Dial Markings (Feed % & Spindle %)
$pDial = New-Object System.Drawing.Pen($CSub, 4)
foreach ($cx in @(1240, 1536, 1832)) {
    $g.DrawEllipse($pDial, $cx - 82, 1814, 164, 164)
}
$pDial.Dispose()
Draw-Text $g "FEED %" "Consolas" 26 $Bold $CYel 1140 1980 200 38 "Center"
Draw-Text $g "RAPID %" "Consolas" 26 $Bold $CYel 1436 1980 200 38 "Center"
Draw-Text $g "SPINDLE %" "Consolas" 26 $Bold $CYel 1732 1980 200 38 "Center"

$bmp.Save((Join-Path $OutDir "_gdi_cnc_decals.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ===========================================================================
# 2. CNC BACKLIT HMI G-CODE TOOLPATH SCREEN + LED WORKLIGHT ATLAS (2048x2048)
#    Regions (PIL top-left):
#      G-Code HMI Screen : x=[0..1536],    y=[0..1536]   (Backlit dark-navy + cyan/amber/green 5-axis UI!)
#      Bay Worklight LED : x=[1536..2048], y=[0..512]    (Crisp 5000K white bay strip LEDs)
#      Beacon Green      : x=[1536..2048], y=[512..1024] (Active Green status stack ring)
#      Beacon Amber/Red  : x=[1536..2048], y=[1024..2048](Standby dim amber & red stack rings)
#      Status Indicators : x=[0..1536],    y=[1536..2048](Buttons/indicators)
# ===========================================================================
$c = New-Canvas 2048 2048 255 8 14 22; $bmp=$c[0]; $g=$c[1]

# Top status bar
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 16, 36, 56)) 16 16 1504 92
Draw-Rect $g $CCyn 4 16 16 1504 1504
Draw-Text $g "MERIDIAN CNC-5X  //  PROG: O0418_TI_LED_RACK_BRACKET.NC" "Consolas" 34 $Bold $CCyn 36 24 1140 76 "Left"
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 22, 138, 64)) 1240 28 260 68
Draw-Text $g "RUN · AUTO" "Segoe UI" 32 $Bold $CWhite 1240 28 260 68 "Center"

# Left Pane: 3D Toolpath Viewport (x=36..940, y=132..960)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 6, 12, 20)) 36 132 904 828
Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 36, 98, 128)) 3 36 132 904 828
# Subtle engineering grid
$pGrid = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(80, 32, 92, 118), 2)
for ($gx = 96; $gx -lt 940; $gx += 80) { $g.DrawLine($pGrid, $gx, 132, $gx, 960) }
for ($gy = 192; $gy -lt 960; $gy += 80) { $g.DrawLine($pGrid, 36, $gy, 940, $gy) }
$pGrid.Dispose()

# Draw isometric titanium LED rack bracket wireframe + bright cyan/amber 5-axis toolpaths!
$pPart = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 130, 198, 228), 5)
$pPath = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 64, 245, 152), 4)
$pRapid = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 255, 168, 36), 3)
$pRapid.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
# Outer billet outline
$ptsPart = @(
    (New-Object System.Drawing.PointF(180, 620)),
    (New-Object System.Drawing.PointF(480, 760)),
    (New-Object System.Drawing.PointF(810, 560)),
    (New-Object System.Drawing.PointF(510, 420))
)
$g.DrawPolygon($pPart, $ptsPart)
$ptsTop = @(
    (New-Object System.Drawing.PointF(180, 520)),
    (New-Object System.Drawing.PointF(480, 660)),
    (New-Object System.Drawing.PointF(810, 460)),
    (New-Object System.Drawing.PointF(510, 320))
)
$g.DrawPolygon($pPart, $ptsTop)
for ($i=0; $i -lt 4; $i++) { $g.DrawLine($pPart, $ptsPart[$i], $ptsTop[$i]) }
# Concentric helical pocketing toolpath loops
for ($k=0; $k -lt 5; $k++) {
    $off = $k * 26
    $g.DrawEllipse($pPath, (290 + $off), (410 + $off * 0.55), (380 - $off * 2), (170 - $off * 1.1))
}
# Spindle vector arrow & rapid moves
$g.DrawLine($pRapid, 490, 210, 490, 485)
$g.DrawLine($pRapid, 490, 210, 660, 390)
$g.DrawEllipse((New-Object System.Drawing.Pen($CAmb, 5)), 474, 469, 32, 32)
$pPart.Dispose(); $pPath.Dispose(); $pRapid.Dispose()
Draw-Text $g "5-AXIS SIMULTANEOUS PREVIEW · A:+22.5° C:135.0°" "Consolas" 24 $Bold $CCyn 48 914 880 38 "Left"

# Right Pane: Live 5-Axis DRO Coordinates (x=964..1496, y=132..960)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 10, 20, 32)) 964 132 532 828
Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 36, 98, 128)) 3 964 132 532 828
Draw-Text $g "MACHINE WORK COORDS (G54)" "Segoe UI" 26 $Bold $CYel 984 148 492 48 "Left"
$axes = @(
    @("X", "+142.504", $CCyn),
    @("Y", " -38.210", $CCyn),
    @("Z", " -12.408", $CCyn),
    @("A", " +22.500°", $CAmb),
    @("C", "+135.000°", $CAmb)
)
for ($i=0; $i -lt 5; $i++) {
    $ay = 216 + $i * 102
    Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 16, 30, 46)) 984 $ay 492 84
    Draw-Text $g $axes[$i][0] "Segoe UI" 46 $Bold $axes[$i][2] 998 $ay 64 84 "Center"
    Draw-Text $g $axes[$i][1] "Consolas" 44 $Bold $CWhite 1068 $ay 390 84 "Right"
}
# Spindle RPM & Load bar
Draw-Text $g "SPINDLE: 18,400 RPM   LOAD: 42%" "Consolas" 24 $Bold $CGrn 984 748 492 44 "Left"
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 22, 42, 58)) 984 798 492 36
Fill-Rect $g $CGrn 988 802 220 28
Draw-Text $g "TOOL: T04 Ø12 CARBIDE 5-FLUTE" "Consolas" 22 $Bold $CWhite 984 854 492 40 "Left"
Draw-Text $g "COOLANT: 38.4 BAR · TEMP 21.2°C" "Consolas" 22 $Bold $CCyn 984 898 492 40 "Left"

# Bottom Pane: Active G-Code Block Listing (x=36..1496, y=986..1496)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 8, 16, 26)) 36 986 1460 510
Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 36, 98, 128)) 3 36 986 1460 510
$gcodes = @(
    "N1140 G43.4 H04 Z50.000 M08 (TCPC 5-AXIS ENGAGE)",
    "N1150 G00 X118.200 Y-42.000 A22.500 C135.000 S18400 M03",
    "N1160 G01 Z-8.250 F320.0 (HELIX ENTRY TI-6AL-4V)",
    "> N1170 G01 X142.504 Y-38.210 Z-12.408 A22.500 C135.000 F450.0",
    "N1180 G01 X166.810 Y-29.105 Z-12.408 A24.150 C141.200 F450.0",
    "N1190 G02 X174.200 Y-14.600 I6.200 J8.400 F420.0",
    "N1200 G01 X158.000 Y+12.800 Z-12.408 A19.800 C152.600 F450.0"
)
for ($i=0; $i -lt $gcodes.Count; $i++) {
    $gy = 1006 + $i * 68
    if ($i -eq 3) {
        Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 22, 86, 118)) 48 ($gy - 4) 1436 62
        Draw-Text $g $gcodes[$i] "Consolas" 30 $Bold $CWhite 64 $gy 1408 54 "Left"
    } else {
        Draw-Text $g $gcodes[$i] "Consolas" 28 $Reg $CSub 64 $gy 1408 54 "Left"
    }
}

# Right Strip Emissive Swatches
# Bay Worklight 5000K White (1536..2048, 0..512)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 236, 246, 255)) 1536 0 512 512
# Beacon Green Active (1536..2048, 512..1024)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 38, 240, 108)) 1536 512 512 512
# Beacon Amber Dim (1536..2048, 1024..1536)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 84, 52, 10)) 1536 1024 512 512
# Beacon Red Dim (1536..2048, 1536..2048)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 76, 16, 14)) 1536 1536 512 512
# Bottom Indicator strip (0..1536, 1536..2048): dark with green/amber/cyan status LEDs
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 22, 168, 82)) 0 1536 512 512
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 240, 152, 22)) 512 1536 512 512
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 48, 212, 240)) 1024 1536 512 512

$bmp.Save((Join-Path $OutDir "_gdi_cnc_hmi_emissive.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ===========================================================================
# 3. SHOP DRILL PRESS & GRINDER STENCILS OVERLAY (2048x2048 transparent)
#    Regions (PIL top-left):
#      Drill Press Plate : x=[0..1024],   y=[1024..1536]  (MERIDIAN DRILL-02 + Speed Chart)
#      Grinder Safety    : x=[1024..2048],y=[1024..1536]  (EYE PROTECTION / MAX 3450 RPM)
# ===========================================================================
$c = New-Canvas 2048 2048 0 0 0 0; $bmp=$c[0]; $g=$c[1]

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 26, 30, 36)) 24 1044 976 472
Draw-Rect $g $CWhite 5 30 1050 964 460
Fill-Rect $g $CYel 30 1050 964 88
Draw-Text $g "MERIDIAN DRILL-02 // 16-SPEED RADIAL" "Segoe UI" 38 $Bold $CDark 40 1056 944 76 "Center"
Draw-Text $g "SPINDLE SPEED CHART (RPM)   ·   CHUCK: Ø16mm" "Consolas" 28 $Bold $CYel 56 1156 912 48 "Center"
Draw-Text $g "LOW  :  180  ·  260  ·  380  ·  540 RPM  (Ti / STEEL)" "Consolas" 26 $Bold $CWhite 64 1226 896 46 "Left"
Draw-Text $g "MID  :  720  ·  960  · 1280  · 1650 RPM  (ALUMINUM)" "Consolas" 26 $Bold $CWhite 64 1282 896 46 "Left"
Draw-Text $g "HIGH : 2100  · 2580  · 2950  · 3320 RPM  (COMPOSITE)" "Consolas" 26 $Bold $CWhite 64 1338 896 46 "Left"
Draw-HazardStripe $g 54 1414 916 68 24

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 26, 30, 36)) 1048 1044 976 472
Draw-Rect $g $CYel 6 1056 1052 960 456
Fill-Rect $g $CRed 1056 1052 960 94
Draw-Text $g "WARNING — BENCH GRINDER" "Segoe UI" 42 $Bold $CWhite 1068 1058 936 82 "Center"
Draw-Text $g "USE SPARK SHIELDS & EYE PROTECTION" "Segoe UI" 36 $Bold $CYel 1068 1172 936 62 "Center"
Draw-Text $g "LEFT: 36-GRIT SiC   ·   RIGHT: 80-GRIT Al2O3" "Consolas" 28 $Bold $CWhite 1068 1252 936 52 "Center"
Draw-Text $g "MAX WHEEL SPEED: 3,450 RPM  ·  CHECK GAP <= 2mm" "Consolas" 26 $Bold $CSub 1068 1316 936 50 "Center"
Draw-HazardStripe $g 1080 1396 912 82 26

$bmp.Save((Join-Path $OutDir "_gdi_shop_decals.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ===========================================================================
# 4. MEI BASALT KILN STENCILS OVERLAY (2048x2048 transparent)
#    Regions (PIL top-left):
#      Canopy Banner   : x=[0..2048],    y=[1024..1280]  (ARCADIA KILN-01 // 1350°C BASALT CERAMICS & WOOL)
#      High Temp Sign  : x=[0..1024],    y=[1280..1792]  (DANGER HIGH TEMP — 1350°C)
#      HV DC Bus Sign  : x=[1024..2048], y=[1280..1792]  (480V / 500V DC BUS)
#      Spinneret Plate : x=[0..2048],    y=[1792..2048]  (Pt-Rh BASALT WOOL SPINNERET)
# ===========================================================================
$c = New-Canvas 2048 2048 0 0 0 0; $bmp=$c[0]; $g=$c[1]

# 4A: Canopy Header Banner (0, 1024, 2048, 256)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 28, 30, 34)) 12 1034 2024 236
Draw-Rect $g $CAmb 6 18 1040 2012 224
Fill-Rect $g $CAmb 18 1040 34 224
Fill-Rect $g $CAmb 1996 1040 34 224
Draw-Text $g "ARCADIA KILN-01 // 1350°C BASALT CERAMICS & WOOL" "Segoe UI" 64 $Bold $CWhite 66 1054 1916 112 "Center"
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 78, 56, 38)) 120 1172 1808 4
Draw-Text $g "MARTIAN BASALT CRUCIBLE MELT  ·  Pt-Rh FIBER SPINNERET  ·  H3 CERAMICS LAB" "Consolas" 30 $Bold $CYel 66 1184 1916 64 "Center"

# 4B: DANGER HIGH TEMP — 1350°C (0, 1280, 1024, 512)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 24, 24, 28)) 24 1300 976 472
Draw-Rect $g $CRed 8 32 1308 960 456
Fill-Rect $g $CRed 32 1308 960 128
Draw-Text $g "▲  DANGER  ▲" "Segoe UI" 66 $Bold $CWhite 44 1316 936 112 "Center"
Draw-Text $g "DANGER HIGH TEMP — 1350°C" "Segoe UI" 54 $Bold $CYel 44 1468 936 86 "Center"
Draw-Text $g "MOLTEN BASALT & SiC ELEMENTS · DO NOT OPEN ABOVE 250°C" "Consolas" 24 $Bold $CWhite 48 1564 928 52 "Center"
Draw-HazardStripe $g 52 1648 920 92 28

# 4C: 480V / 500V DC BUS (1024, 1280, 1024, 512)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 24, 26, 30)) 1048 1300 976 472
Draw-Rect $g $CYel 8 1056 1308 960 456
Draw-HazardStripe $g 1056 1308 960 88 26
Draw-Text $g "HIGH VOLTAGE — ARC FLASH HAZARD" "Segoe UI" 38 $Bold $CRed 1068 1412 936 64 "Center"
Draw-Text $g "480V / 500V DC BUS" "Segoe UI" 76 $Bold $CYel 1068 1478 936 110 "Center"
Draw-Text $g "3-ZONE SCR KILN FEED · ISOLATE BREAKER BEFORE SERVICE" "Consolas" 24 $Bold $CWhite 1068 1602 936 50 "Center"
Draw-HazardStripe $g 1056 1672 960 92 26

# 4D: Pt-Rh Spinneret Chamber Plate (0, 1792, 2048, 256)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 30, 33, 38)) 24 1808 2000 224
Draw-Rect $g $CSub 5 32 1816 1984 208
Draw-Text $g "Pt-Rh CENTRIFUGE SPINNERET // MARTIAN BASALT WOOL (`$6.46/PLUG R&D)" "Segoe UI" 46 $Bold $CWhite 48 1834 1952 84 "Center"
Draw-Text $g "ROTOR: 6,200 RPM · NOZZLE TEMP: 1,340°C · MINERAL FIBER CATCH TRAY BELOW" "Consolas" 30 $Bold $CAmb 48 1924 1952 72 "Center"

$bmp.Save((Join-Path $OutDir "_gdi_kiln_decals.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ===========================================================================
# 5. KILN GLOWING 1350C VIEWPORT + PID RAMP-SOAK CONTROLLER EMISSIVE (2048x2048)
#    Regions (PIL top-left):
#      PID Controller Screen : x=[0..1024],    y=[0..1024]   (PV: 1348°C / SV: 1350°C · BASALT MELT)
#      1350C Viewport Glow   : x=[1024..2048], y=[0..1024]   (Searing incandescent orange-amber hearth + SiC bars!)
#      Molten Basalt Stream  : x=[0..1024],    y=[1024..2048](White-hot to orange lava glow for spinneret throat)
#      Pilot Lamps           : x=[1024..2048], y=[1024..2048](Amber/Red/Green indicator tiles)
# ===========================================================================
$c = New-Canvas 2048 2048 255 12 10 10; $bmp=$c[0]; $g=$c[1]

# 5A: PID Ramp-Soak Controller Screen (0..1024, 0..1024)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 10, 14, 18)) 12 12 1000 1000
Draw-Rect $g $CAmb 6 18 18 988 988
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 38, 22, 12)) 18 18 988 94
Draw-Text $g "ARCADIA PID-01 // RAMP-SOAK KILN CONTROLLER" "Segoe UI" 34 $Bold $CAmb 32 26 960 78 "Center"

# Huge PV & SV Readouts
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 20, 12, 10)) 46 138 932 210
Draw-Rect $g $CRed 4 46 138 932 210
Draw-Text $g "PV (PROCESS)" "Consolas" 30 $Bold $CAmb 70 150 320 48 "Left"
Draw-Text $g "PV: 1348°C" "Consolas" 112 $Bold ([System.Drawing.Color]::FromArgb(255, 255, 118, 34)) 64 198 896 134 "Center"

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 10, 24, 16)) 46 372 932 162
Draw-Rect $g $CGrn 4 46 372 932 162
Draw-Text $g "SV: 1350°C · BASALT MELT" "Consolas" 56 $Bold $CGrn 64 388 896 130 "Center"

# Ramp-Soak Thermal Profile Curve Graph (46..978, 560..840)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 8, 12, 16)) 46 560 932 280
Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 58, 72, 86)) 3 46 560 932 280
$pG2 = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(70, 80, 96, 110), 2)
for ($gx = 146; $gx -lt 978; $gx += 100) { $g.DrawLine($pG2, $gx, 560, $gx, 840) }
for ($gy = 616; $gy -lt 840; $gy += 56) { $g.DrawLine($pG2, 46, $gy, 978, $gy) }
$pG2.Dispose()
$pCurve = New-Object System.Drawing.Pen($CAmb, 7)
$ptsC = @(
    (New-Object System.Drawing.PointF(70, 818)),
    (New-Object System.Drawing.PointF(290, 742)),
    (New-Object System.Drawing.PointF(470, 650)),
    (New-Object System.Drawing.PointF(760, 650)),
    (New-Object System.Drawing.PointF(940, 780))
)
$g.DrawLines($pCurve, $ptsC)
$pCurve.Dispose()
# Active cursor dot on soak plateau (cleanly separated from header text!)
$brDot = New-Object System.Drawing.SolidBrush($CGrn)
$g.FillEllipse($brDot, 634, 634, 32, 32)
$brDot.Dispose()
Draw-Text $g "SEG 03: SOAK 1350°C · ELAPSED 02:14 / 04:00" "Consolas" 26 $Bold $CYel 64 570 880 38 "Left"

# Bottom 3-zone thermocouple & DC bus bar
Draw-Text $g "Z1: 1349°C   Z2: 1348°C   Z3: 1346°C" "Consolas" 32 $Bold $CWhite 46 864 932 54 "Center"
Draw-Text $g "500V DC BUS: 498.4 V  ·  SCR LOAD: 78%  ·  EXHAUST: ON" "Consolas" 26 $Bold $CCyn 46 926 932 54 "Center"

# 5B: 1350C High-Temp Viewport Glow (1024..2048, 0..1024) — Smooth radial furnace radiance + SiC rods!
$gp = New-Object System.Drawing.Drawing2D.GraphicsPath
$gp.AddEllipse(920, -100, 1232, 1224)
$pgb = New-Object System.Drawing.Drawing2D.PathGradientBrush($gp)
$pgb.CenterPoint = New-Object System.Drawing.PointF(1536, 512)
$pgb.CenterColor = [System.Drawing.Color]::FromArgb(255, 255, 246, 186)
$cb = New-Object System.Drawing.Drawing2D.ColorBlend(4)
$cb.Colors = @(
    [System.Drawing.Color]::FromArgb(255, 118, 22, 4),
    [System.Drawing.Color]::FromArgb(255, 228, 72, 10),
    [System.Drawing.Color]::FromArgb(255, 255, 178, 42),
    [System.Drawing.Color]::FromArgb(255, 255, 248, 196)
)
$cb.Positions = @(0.0, 0.32, 0.68, 1.0)
$pgb.InterpolationColors = $cb
$g.FillRectangle($pgb, 1024, 0, 1024, 1024)
$pgb.Dispose(); $gp.Dispose()
# Subtle vertical darker-orange SiC heating element rod silhouettes inside hearth
$brRod = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(95, 165, 36, 5))
foreach ($rx in @(1170, 1340, 1510, 1680, 1850)) {
    $g.FillRectangle($brRod, $rx, 40, 26, 944)
}
$brRod.Dispose()
Draw-Rect $g ([System.Drawing.Color]::FromArgb(255, 90, 18, 4)) 38 1043 19 986 986

# 5C: Molten Basalt Stream Glow (0..1024, 1024..2048)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 255, 156, 36)) 0 1024 1024 1024
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 255, 224, 112)) 160 1024 704 1024

# 5D: Pilot Indicator Lamps (1024..2048, 1024..2048)
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 255, 148, 20)) 1024 1024 512 512
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 248, 38, 28)) 1536 1024 512 512
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 36, 232, 104)) 1024 1536 512 512
Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 255, 220, 148)) 1536 1536 512 512

$bmp.Save((Join-Path $OutDir "_gdi_kiln_glow_pid.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ===========================================================================
# 6. MEI POTTERY STATION STENCILS OVERLAY (2048x2048 transparent)
#    Regions (PIL top-left):
#      Rack Header   : x=[0..1024],    y=[1536..1792]  (GREENWARE DRYING — BASALT CLAY R&D)
#      Wheel Plate   : x=[1024..2048], y=[1536..1792]  (ARCADIA CERAMICS // WHEEL-01)
#      Glaze Card    : x=[0..2048],    y=[1792..2048]  (TEST GLAZE LOGS)
# ===========================================================================
$c = New-Canvas 2048 2048 0 0 0 0; $bmp=$c[0]; $g=$c[1]

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 34, 38, 44)) 20 1554 984 220
Draw-Rect $g $CYel 5 28 1562 968 204
Draw-Text $g "GREENWARE DRYING — DO NOT TOUCH" "Segoe UI" 42 $Bold $CWhite 44 1574 936 92 "Center"
Draw-Text $g "UNFIRED MARTIAN BASALT CLAY · SHRINKAGE 11.4% · MEI LAB" "Consolas" 24 $Bold $CYel 44 1676 936 68 "Center"

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 32, 36, 42)) 1044 1554 984 220
Draw-Rect $g $CSub 5 1052 1562 968 204
Draw-Text $g "ARCADIA CERAMICS // WHEEL-01" "Segoe UI" 44 $Bold $CWhite 1068 1576 936 92 "Center"
Draw-Text $g "DIRECT-DRIVE 0-300 RPM · REV/FWD · 24V DC" "Consolas" 26 $Bold $CCyn 1068 1676 936 68 "Center"

Fill-Rect $g ([System.Drawing.Color]::FromArgb(255, 34, 38, 44)) 24 1808 2000 220
Draw-Rect $g $CAmb 5 32 1816 1984 204
Draw-Text $g "GLAZE TEST LOG — H3 BASALT KILN (1350°C)   B-01: Fe2O3 AMBER   B-02: OBSIDIAN   B-03: CELADON-TEAL   B-04: MATTE REGOLITH" "Consolas" 27 $Bold $CWhite 54 1842 1940 152 "Center"

$bmp.Save((Join-Path $OutDir "_gdi_pottery_decals.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

Write-Host "GDI_STENCILS_OK"
'''


def _run_gdi_stencils(tex_dir: str) -> dict[str, str]:
    ps1_path = os.path.join(tex_dir, "_render_gdi_stencils.ps1")
    # UTF-8 WITH BOM so Windows PowerShell 5.1 decodes Cyrillic (НАДЯ · ЦЕХ-1 // ОСТОРОЖНО) & °C with 100% fidelity!
    with open(ps1_path, "w", encoding="utf-8-sig") as f:
        f.write(GDI_PS1_SCRIPT)
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1_path, "-OutDir", tex_dir],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or "GDI_STENCILS_OK" not in res.stdout:
        raise RuntimeError(f"GDI+ stencil script failed (rc={res.returncode}):\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    return {
        "cnc_decals": os.path.join(tex_dir, "_gdi_cnc_decals.png"),
        "cnc_hmi": os.path.join(tex_dir, "_gdi_cnc_hmi_emissive.png"),
        "shop_decals": os.path.join(tex_dir, "_gdi_shop_decals.png"),
        "kiln_decals": os.path.join(tex_dir, "_gdi_kiln_decals.png"),
        "kiln_glow": os.path.join(tex_dir, "_gdi_kiln_glow_pid.png"),
        "pottery_decals": os.path.join(tex_dir, "_gdi_pottery_decals.png"),
    }


def _make_safety_glass_rgba(h: int, w: int, tint_rgb: tuple[float, float, float],
                            alpha_center: float, frit_border: float = 0.045,
                            seed: int = 701, speck_bot: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """2K Polycarbonate/Quartz Glass RGBA + ORM + Normal."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    n = fbm(h, w, 10, 10, 3, seed)
    drop = tile_noise(h, w, 180, 180, seed + 19)

    rgba = np.zeros((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.array(tint_rgb, dtype=np.float32)[None, None, :]
    rgba[:, :, 3] = alpha_center + 0.03 * n

    # Dark ceramic frit perimeter gasket border
    if frit_border > 0.0:
        frit = (xx < frit_border) | (xx > 1.0 - frit_border) | (yy < frit_border) | (yy > 1.0 - frit_border)
        rgba[frit, :3] = np.array([0.06, 0.065, 0.075], dtype=np.float32)
        rgba[frit, 3] = 0.90

    # Faint coolant/spark mist near bottom edge only (keeps upper 85% crystal-clear!)
    if speck_bot:
        mist = (yy > 0.78) & (drop > 0.86)
        rgba[mist, :3] = rgba[mist, :3] * 0.6 + 0.35
        rgba[mist, 3] = np.clip(rgba[mist, 3] + 0.14, 0.0, 0.95)

    orm = np.zeros((h, w, 3), dtype=np.float32)
    orm[:, :, 0] = 1.0
    orm[:, :, 1] = np.clip(0.045 + 0.03 * n, 0.02, 0.25)
    orm[:, :, 2] = 0.0
    hmap = np.clip(0.5 + 0.06 * (n - 0.5), 0.0, 1.0)
    nrm = height_to_normal_gl(hmap, strength=0.6)
    return rgba, orm, nrm


# ===========================================================================
# ATLAS COMPOSERS (ALL 2048x2048)
# ===========================================================================
def generate_all(tex_dir: str) -> dict[str, dict[str, str]]:
    os.makedirs(tex_dir, exist_ok=True)
    print(f"[TEX] Synthesizing 2K PBR + Windows GDI+ Stencils into {tex_dir} ...")
    gdi = _run_gdi_stencils(tex_dir)
    S = 2048
    out: dict[str, dict[str, str]] = {}

    # -----------------------------------------------------------------------
    # 1. NADYA 5-AXIS CNC (4 Mats: Enclosure_2K, MachineryMetal_2K, SafetyGlass, HMI_Emissive_2K)
    # -----------------------------------------------------------------------
    # 1A: CNC Enclosure Atlas (Top row: White Coat [0..1024], Slate Coat [1024..1536], Yellow/Hazard [1536..2048];
    #     Bottom half [y=1024..2048]: GDI+ Header Banner, Cyrillic Decal, Specs Placard, Pendant Keypad)
    rgb = np.zeros((S, S, 3), dtype=np.float32)
    orm = np.zeros((S, S, 3), dtype=np.float32)
    hmap = np.full((S, S), 0.5, dtype=np.float32)

    paste_region(rgb, orm, hmap, 0, 0, *swatch_powder_coat(1024, 1024, (0.76, 0.78, 0.80), 101, 0.36, 0.12, None))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_powder_coat(1024, 512, (0.21, 0.235, 0.27), 102, 0.42, 0.28, None))
    paste_region(rgb, orm, hmap, 0, 1536, *swatch_powder_coat(512, 512, (0.91, 0.68, 0.07), 103, 0.34, 0.10))
    paste_region(rgb, orm, hmap, 512, 1536, *swatch_hazard_chevron(512, 512, 104, stripe_freq=8.0))
    # Fill lower half with base dark slate before GDI+ stencil overlay
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_powder_coat(1024, 2048, (0.14, 0.16, 0.19), 105, 0.38, 0.15))
    composite_gdi_rgba(rgb, gdi["cnc_decals"], dst_orm=orm, rough_override=0.30, metal_override=0.06, dst_h=hmap, bump_delta=0.04)

    cnc_enc_alb = save_rgb(rgb, os.path.join(tex_dir, "cnc_enclosure_alb.png"))
    cnc_enc_orm = save_rgb(orm, os.path.join(tex_dir, "cnc_enclosure_orm.png"))
    cnc_enc_nrm = save_rgb(height_to_normal_gl(hmap, 2.2), os.path.join(tex_dir, "cnc_enclosure_nrm.png"))

    # 1B: CNC Machinery Metal Atlas (4 quadrants):
    #   TL [0..1024, 0..1024]   : Brushed Stainless Interior Bay & Auger
    #   TR [0..1024, 1024..2048]: Dark Anodized Cast Gunmetal (Trunnion, Pendant Arm, Carousel)
    #   BL [1024..2048, 0..1024]: Milled Titanium Ti-6Al-4V (Workpiece + Precision Ground Chrome/Steel Rails)
    #   BR [1024..2048, 1024..2048]: Split into 4 sub-tiles:
    #       [1024..1536, 1024..1536] Bright Chrome / Spindle / MPG Wheel
    #       [1024..1536, 1536..2048] Safety Red Anodized (E-Stop Mushroom)
    #       [1536..2048, 1024..1536] Vulcanized Rubber (Feet, Way Covers, Cable)
    #       [1536..2048, 1536..2048] Carbide / Tool-Steel Gold-TiN Flutes & Clamps
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_brushed_metal(1024, 1024, (0.52, 0.55, 0.58), 111, 0.34, 0.88, True))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_cast_iron(1024, 1024, (0.16, 0.175, 0.20), 112, 0.44, 0.74))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_titanium_milled(1024, 1024, 113))
    paste_region(rgb, orm, hmap, 1024, 1024, *swatch_brushed_metal(512, 512, (0.86, 0.87, 0.89), 114, 0.15, 0.96, False))
    paste_region(rgb, orm, hmap, 1024, 1536, *swatch_powder_coat(512, 512, (0.82, 0.10, 0.08), 115, 0.26, 0.24))
    paste_region(rgb, orm, hmap, 1536, 1024, *swatch_rubber_tread(512, 512, 116, yellow_border=False))
    paste_region(rgb, orm, hmap, 1536, 1536, *swatch_brushed_metal(512, 512, (0.78, 0.62, 0.24), 117, 0.22, 0.94, True))

    cnc_met_alb = save_rgb(rgb, os.path.join(tex_dir, "cnc_machinery_alb.png"))
    cnc_met_orm = save_rgb(orm, os.path.join(tex_dir, "cnc_machinery_orm.png"))
    cnc_met_nrm = save_rgb(height_to_normal_gl(hmap, 2.4), os.path.join(tex_dir, "cnc_machinery_nrm.png"))

    # 1C: CNC Safety Glass (ultra-clear optical polycarbonate with crisp black ceramic frit border!)
    gl_rgba, gl_orm, gl_nrm = _make_safety_glass_rgba(1024, 1024, (0.70, 0.84, 0.84), 0.085, frit_border=0.036, seed=121, speck_bot=True)
    cnc_gl_rgba = save_rgba(gl_rgba, os.path.join(tex_dir, "cnc_safety_glass_rgba.png"))
    cnc_gl_orm = save_rgb(gl_orm, os.path.join(tex_dir, "cnc_safety_glass_orm.png"))
    cnc_gl_nrm = save_rgb(gl_nrm, os.path.join(tex_dir, "cnc_safety_glass_nrm.png"))

    out["cnc"] = {
        "enc_alb": cnc_enc_alb, "enc_orm": cnc_enc_orm, "enc_nrm": cnc_enc_nrm,
        "met_alb": cnc_met_alb, "met_orm": cnc_met_orm, "met_nrm": cnc_met_nrm,
        "gl_rgba": cnc_gl_rgba, "gl_orm": cnc_gl_orm, "gl_nrm": cnc_gl_nrm,
        "hmi_emit": gdi["cnc_hmi"],
    }

    # -----------------------------------------------------------------------
    # 2. SHOP GRINDER + DRILL PRESS (3 Mats: CastIronPaint_2K, SteelAndStone_2K, SparkGlass)
    # -----------------------------------------------------------------------
    # 2A: CastIronPaint Atlas:
    #   TL [0..1024, 0..1024]     : Hammered Industrial Slate-Blue Machine Enamel
    #   TR [0..1024, 1024..2048]  : Anti-Vibration Rubber Mat w/ Safety-Yellow Border
    #   BL [1024..1536, 0..1024]  : Drill Press GDI+ Nameplate + Speed Chart
    #   BR [1024..1536, 1024..2048]: Grinder Safety GDI+ Placard
    #   BotLeft [1536..2048, 0..1024]   : Safety Red Enamel (Stop Paddle / Knobs)
    #   BotRight[1536..2048, 1024..1536]: Safety Green Enamel (Start Paddle)
    #   BotFarR [1536..2048, 1536..2048]: Black Phenolic / Dark Charcoal Cast Iron
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_cast_iron(1024, 1024, (0.20, 0.25, 0.30), 201, 0.44, 0.42))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_rubber_tread(1024, 1024, 202, yellow_border=True))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_powder_coat(512, 2048, (0.12, 0.14, 0.16), 203, 0.36, 0.12))
    paste_region(rgb, orm, hmap, 1536, 0, *swatch_powder_coat(512, 1024, (0.80, 0.11, 0.09), 204, 0.28, 0.12))
    paste_region(rgb, orm, hmap, 1536, 1024, *swatch_powder_coat(512, 512, (0.12, 0.62, 0.26), 205, 0.28, 0.12))
    paste_region(rgb, orm, hmap, 1536, 1536, *swatch_cast_iron(512, 512, (0.10, 0.11, 0.125), 206, 0.48, 0.56))
    composite_gdi_rgba(rgb, gdi["shop_decals"], dst_orm=orm, rough_override=0.30, metal_override=0.06, dst_h=hmap, bump_delta=0.03)

    shop_paint_alb = save_rgb(rgb, os.path.join(tex_dir, "shop_paint_alb.png"))
    shop_paint_orm = save_rgb(orm, os.path.join(tex_dir, "shop_paint_orm.png"))
    shop_paint_nrm = save_rgb(height_to_normal_gl(hmap, 2.5), os.path.join(tex_dir, "shop_paint_nrm.png"))

    # 2B: SteelAndStone Atlas:
    #   TL [0..1024, 0..1024]     : Turned Ground Steel Column / Chrome Handles / Chuck
    #   TR [0..1024, 1024..2048]  : Machined Raw Cast-Iron Worktable & Vise Steel
    #   BL [1024..2048, 0..1024]  : Coarse 36-Grit Dark Silicon-Carbide Grinding Wheel
    #   BR [1024..2048, 1024..1536]: Fine 80-Grit White-Gray Aluminum-Oxide Grinding Wheel
    #   BR2[1024..2048, 1536..2048]: Quench Cup Dark Water + Copper/Brass Accents
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_brushed_metal(1024, 1024, (0.78, 0.80, 0.82), 211, 0.24, 0.94, False))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_brushed_metal(1024, 1024, (0.48, 0.50, 0.53), 212, 0.34, 0.88, True))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_abrasive_wheel(1024, 1024, (0.28, 0.30, 0.31), 213, grit=280))
    paste_region(rgb, orm, hmap, 1024, 1024, *swatch_abrasive_wheel(1024, 512, (0.76, 0.74, 0.71), 214, grit=420))
    paste_region(rgb, orm, hmap, 1024, 1536, *swatch_powder_coat(1024, 512, (0.14, 0.24, 0.28), 215, 0.08, 0.05))

    shop_met_alb = save_rgb(rgb, os.path.join(tex_dir, "shop_steelstone_alb.png"))
    shop_met_orm = save_rgb(orm, os.path.join(tex_dir, "shop_steelstone_orm.png"))
    shop_met_nrm = save_rgb(height_to_normal_gl(hmap, 2.8), os.path.join(tex_dir, "shop_steelstone_nrm.png"))

    # 2C: Grinder Spark Glass (crystal-clear polycarbonate spark shields!)
    sgl_rgba, sgl_orm, sgl_nrm = _make_safety_glass_rgba(1024, 1024, (0.64, 0.80, 0.86), 0.105, frit_border=0.032, seed=221, speck_bot=False)
    shop_gl_rgba = save_rgba(sgl_rgba, os.path.join(tex_dir, "grinder_glass_rgba.png"))
    shop_gl_orm = save_rgb(sgl_orm, os.path.join(tex_dir, "grinder_glass_orm.png"))
    shop_gl_nrm = save_rgb(sgl_nrm, os.path.join(tex_dir, "grinder_glass_nrm.png"))

    out["shop"] = {
        "paint_alb": shop_paint_alb, "paint_orm": shop_paint_orm, "paint_nrm": shop_paint_nrm,
        "met_alb": shop_met_alb, "met_orm": shop_met_orm, "met_nrm": shop_met_nrm,
        "gl_rgba": shop_gl_rgba, "gl_orm": shop_gl_orm, "gl_nrm": shop_gl_nrm,
    }

    # -----------------------------------------------------------------------
    # 3. MEI 1350C BASALT KILN & FIBER SPINNERET (4 Mats: ChassisStencils_2K, RefractoryBasalt_2K, GlowPID_Emissive_2K, QuartzGlass)
    # -----------------------------------------------------------------------
    # 3A: Kiln Chassis & Stencils Atlas:
    #   TL [0..1024, 0..1024]     : Brushed 316L Stainless Steel (Outer skin, Overhead Canopy Hood, Spinneret Drum)
    #   TR [0..1024, 1024..1536]  : Dark Charcoal High-Temp Insulated Steel (Frame, Door, Skid, HV Box)
    #   TR2[0..1024, 1536..2048]  : Heat-Blued / Heat-Tinted Stainless (Viewport Bezel, Pt-Rh Nozzle Ring, Exhaust)
    #   Bot[1024..2048, 0..2048]  : GDI+ Stencils (ARCADIA KILN-01, DANGER HIGH TEMP 1350C, 480V/500V DC BUS, SPINNERET)
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_brushed_metal(1024, 1024, (0.76, 0.77, 0.78), 301, 0.30, 0.90, True))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_cast_iron(1024, 512, (0.15, 0.16, 0.18), 302, 0.50, 0.52))
    paste_region(rgb, orm, hmap, 0, 1536, *swatch_brushed_metal(1024, 512, (0.66, 0.62, 0.58), 303, 0.28, 0.90, True, heat_tint=True))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_powder_coat(1024, 2048, (0.14, 0.15, 0.17), 304, 0.40, 0.14))
    composite_gdi_rgba(rgb, gdi["kiln_decals"], dst_orm=orm, rough_override=0.30, metal_override=0.06, dst_h=hmap, bump_delta=0.04)

    kiln_ch_alb = save_rgb(rgb, os.path.join(tex_dir, "kiln_chassis_alb.png"))
    kiln_ch_orm = save_rgb(orm, os.path.join(tex_dir, "kiln_chassis_orm.png"))
    kiln_ch_nrm = save_rgb(height_to_normal_gl(hmap, 2.3), os.path.join(tex_dir, "kiln_chassis_nrm.png"))

    # 3B: Kiln Refractory & Basalt Wool Atlas:
    #   TL [0..1024, 0..1024]     : Crisp White Ceramic-Fiber Refractory Firebrick (Door plug edge & throat!)
    #   TR [0..1024, 1024..2048]  : Dark Felted Martian Basalt-Fiber Wool (Catch tray felt + hydroponic plugs!)
    #   BL [1024..2048, 0..1024]  : Crushed Raw Martian Basalt Feedstock Rock (Hopper pebbles!)
    #   BR1[1024..1536, 1024..2048]: High-Temp Red Insulated Handle Grip / Emergency Isolator
    #   BR2[1536..2048, 1024..2048]: Copper HV Busbars & Brass Hardware
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_refractory_brick(1024, 1024, 311))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_basalt_wool(1024, 1024, 312))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_abrasive_wheel(1024, 1024, (0.20, 0.17, 0.155), 313, grit=140))
    paste_region(rgb, orm, hmap, 1024, 1024, *swatch_powder_coat(512, 1024, (0.78, 0.14, 0.10), 314, 0.36, 0.08))
    paste_region(rgb, orm, hmap, 1536, 1024, *swatch_brushed_metal(512, 1024, (0.85, 0.46, 0.24), 315, 0.24, 0.94, True))

    kiln_ref_alb = save_rgb(rgb, os.path.join(tex_dir, "kiln_refractory_alb.png"))
    kiln_ref_orm = save_rgb(orm, os.path.join(tex_dir, "kiln_refractory_orm.png"))
    kiln_ref_nrm = save_rgb(height_to_normal_gl(hmap, 3.0), os.path.join(tex_dir, "kiln_refractory_nrm.png"))

    # 3C: Quartz Viewport Glass (heat-tinted warm amber quartz, ultra-clear center so 1350C glow blazes through!)
    qgl_rgba, qgl_orm, qgl_nrm = _make_safety_glass_rgba(1024, 1024, (0.92, 0.72, 0.45), 0.14, frit_border=0.055, seed=321, speck_bot=False)
    kiln_gl_rgba = save_rgba(qgl_rgba, os.path.join(tex_dir, "kiln_quartz_glass_rgba.png"))
    kiln_gl_orm = save_rgb(qgl_orm, os.path.join(tex_dir, "kiln_quartz_glass_orm.png"))
    kiln_gl_nrm = save_rgb(qgl_nrm, os.path.join(tex_dir, "kiln_quartz_glass_nrm.png"))

    out["kiln"] = {
        "ch_alb": kiln_ch_alb, "ch_orm": kiln_ch_orm, "ch_nrm": kiln_ch_nrm,
        "ref_alb": kiln_ref_alb, "ref_orm": kiln_ref_orm, "ref_nrm": kiln_ref_nrm,
        "gl_rgba": kiln_gl_rgba, "gl_orm": kiln_gl_orm, "gl_nrm": kiln_gl_nrm,
        "glow_emit": gdi["kiln_glow"],
    }

    # -----------------------------------------------------------------------
    # 4. MEI POTTERY STATION & GREENWARE RACK (3 Mats: HardwareWood_2K, RawBasaltClay_2K, PowerLED)
    # -----------------------------------------------------------------------
    # 4A: Pottery Hardware & Wood Atlas:
    #   TL [0..1024, 0..1024]     : Aerospace Slate-Charcoal Steel Frame & Drying Rack
    #   TR1[0..512, 1024..2048]   : Aerospace Off-White Powder Coat (Potter's Wheel Housing)
    #   TR2[512..1024, 1024..2048]: Brushed Machined Aluminum (Wheelhead w/ rings, Pedal, Bucket)
    #   BL [1024..1536, 0..1024]  : Oiled Studio Birch/Ash Wood (Stool, Ware-Boards, Ribs)
    #   BR [1024..1536, 1024..2048]: Molded Slate-Teal Polypropylene Splash Pan
    #   Bot[1536..2048, 0..2048]  : GDI+ Labels (GREENWARE DRYING, ARCADIA CERAMICS WHEEL-01, GLAZE LOG)
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_powder_coat(1024, 1024, (0.21, 0.23, 0.26), 401, 0.42, 0.36))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_powder_coat(512, 1024, (0.73, 0.72, 0.69), 402, 0.38, 0.08))
    paste_region(rgb, orm, hmap, 512, 1024, *swatch_brushed_metal(512, 1024, (0.80, 0.82, 0.84), 403, 0.24, 0.92, True))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_birch_wood(512, 1024, 404))
    paste_region(rgb, orm, hmap, 1024, 1024, *swatch_powder_coat(512, 1024, (0.24, 0.33, 0.36), 405, 0.40, 0.04))
    paste_region(rgb, orm, hmap, 1536, 0, *swatch_powder_coat(512, 2048, (0.16, 0.18, 0.20), 406, 0.38, 0.10))
    composite_gdi_rgba(rgb, gdi["pottery_decals"], dst_orm=orm, rough_override=0.35, metal_override=0.04, dst_h=hmap, bump_delta=0.03)

    pot_hw_alb = save_rgb(rgb, os.path.join(tex_dir, "pottery_hw_alb.png"))
    pot_hw_orm = save_rgb(orm, os.path.join(tex_dir, "pottery_hw_orm.png"))
    pot_hw_nrm = save_rgb(height_to_normal_gl(hmap, 2.2), os.path.join(tex_dir, "pottery_hw_nrm.png"))

    # 4B: Raw Basalt Clay & Glaze Test Tiles Atlas:
    #   TL [0..1024, 0..1024]     : Raw Unfired Bone-Dry Gray Basalt-Clay Greenware (MATTE, dusty ash-gray!)
    #   TR [0..1024, 1024..2048]  : Wet / Leather-Hard Dark Basalt Clay on Wheelhead (Satin wet throwing rings!)
    #   BL [1024..2048, 0..1024]  : 4-Column Experimental Glaze Test Tiles (raw foot + glossy test dips!)
    #   BR1[1024..1536, 1024..2048]: Liquid Basalt Clay Slip (creamy gray-taupe in bucket)
    #   BR2[1536..2048, 1024..2048]: Natural Sea Sponge (ochre porous)
    rgb.fill(0.0); orm.fill(0.0); hmap.fill(0.5)
    paste_region(rgb, orm, hmap, 0, 0, *swatch_raw_basalt_clay(1024, 1024, 411, wet=False))
    paste_region(rgb, orm, hmap, 0, 1024, *swatch_raw_basalt_clay(1024, 1024, 412, wet=True))
    paste_region(rgb, orm, hmap, 1024, 0, *swatch_glaze_test_tiles(1024, 1024, 413))
    paste_region(rgb, orm, hmap, 1024, 1024, *swatch_powder_coat(512, 1024, (0.38, 0.36, 0.33), 414, 0.14, 0.02))
    paste_region(rgb, orm, hmap, 1536, 1024, *swatch_abrasive_wheel(512, 1024, (0.76, 0.58, 0.24), 415, grit=160))

    pot_clay_alb = save_rgb(rgb, os.path.join(tex_dir, "pottery_clay_alb.png"))
    pot_clay_orm = save_rgb(orm, os.path.join(tex_dir, "pottery_clay_orm.png"))
    pot_clay_nrm = save_rgb(height_to_normal_gl(hmap, 2.6), os.path.join(tex_dir, "pottery_clay_nrm.png"))

    out["pottery"] = {
        "hw_alb": pot_hw_alb, "hw_orm": pot_hw_orm, "hw_nrm": pot_hw_nrm,
        "clay_alb": pot_clay_alb, "clay_orm": pot_clay_orm, "clay_nrm": pot_clay_nrm,
    }

    print("[TEX] ALL 2K PBR + GDI+ TEXTURE ATLASES SYNTHESIZED SUCCESSFULLY!")
    return out


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    generate_all(os.path.join(here, "textures"))
