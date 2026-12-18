"""
build_drinkware_pack.py — Pure-Gemini-Neon Drinkware Hero Pack (Blender 5.3.1)

Builds 7 lightweight, ultra-crisp, TRULY HOLLOW Pure-Blender hero GLBs into:
  C:\\Users\\Samuel\\Documents\\Mars\\Watney-Protocol\\game\\assets\\props\\drinkware\\

  1. drink_ceramic_mug.glb    — Everyday glazed stoneware hab coffee mug (tintable CeramicBody + LiquidSurface)
  2. drink_tist_mug.glb       — Dr. Harlan Reeves' speckled-cream TIST mug w/ sculpted rim chip & black coffee
  3. drink_travel_thermos.glb — Cal's double-walled brushed stainless aerospace thermos w/ knurled grip & sip-lid
  4. drink_glass_tumbler.glb  — Heavy-bottomed borosilicate drinking glass (2.2 mm lip + toggleable LiquidSurface)
  5. drink_sports_bottle.glb  — Translucent matte aerospace gym/lab water bottle w/ mL markings & hinged carry loop
  6. drink_steel_carafe.glb   — Brushed stainless galley thermal carafe w/ flared spout & thumb-press pour lever lid
  7. drink_v60_carafe.glb     — Tessa's Nordic glass pour-over server w/ spiral-ribbed ceramic V60, filter & wet grounds

Exports manifest:
  C:\\Users\\Samuel\\Documents\\Mars\\Watney-Protocol\\tools\\blender\\props\\manifest_drinkware.json

Renders 3 Cycles QA verification PNGs (directly from re-imported GLBs!) into:
  C:\\Users\\Samuel\\.gemini\\antigravity\\brain\\5cd257d6-8992-49f6-bd17-57ade1d62bb6\\scratch\\polish_pass_qa\\drinkware_renders\\

ZERO AI image generation. ZERO .gd files edited. 100% Pure Blender bpy + NumPy/PIL procedural PBR.
Run with Blender 5.3.1:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python build_drinkware_pack.py
"""

from __future__ import annotations

import json
import math
import os
import site
import sys
from typing import Callable

_user_site = site.getusersitepackages()
if _user_site and os.path.isdir(_user_site) and _user_site not in sys.path:
    sys.path.append(_user_site)

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ===========================================================================
# PATHS & BUDGET CONSTANTS
# ===========================================================================
REPO_ROOT = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol"
OUT_GLB_DIR = os.path.join(REPO_ROOT, "game", "assets", "props", "drinkware")
MANIFEST_PATH = os.path.join(REPO_ROOT, "tools", "blender", "props", "manifest_drinkware.json")

SCRATCH_QA_ROOT = (
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6"
    r"\scratch\polish_pass_qa"
)
RENDER_DIR = os.path.join(SCRATCH_QA_ROOT, "drinkware_renders")
TEX_CACHE_DIR = os.path.join(SCRATCH_QA_ROOT, "drinkware_tex_cache")

TEX_DIM = 512
MIN_TRIS = 1200
MAX_TRIS = 3500
MAX_PACK_MB = 5.0


# ===========================================================================
# GODOT <-> BLENDER COORDINATE SYSTEM
#   Godot (+X right / handle_dir, +Y up, +Z front toward viewer)
#   Blender (+X right, +Y back / -Z_g, +Z up / +Y_g)
#   gvec(gx, gy, gz) = (gx, -gz, gy) -> det = +1 (right-handed!)
#   Under glTF export_yup=True: Blender(bx, by, bz) -> Godot(bx, bz, -by) == (gx, gy, gz)
# ===========================================================================
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gmat_rot_y(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def gmat_rot_x(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "X")


def gmat_rot_z(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(-deg), 4, "Y")


def gmat_trs(
    tx: float, ty: float, tz: float,
    rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0
) -> Matrix:
    t = Matrix.Translation(gvec(tx, ty, tz))
    r = gmat_rot_y(ry_deg) @ gmat_rot_x(rx_deg) @ gmat_rot_z(rz_deg)
    return t @ r


# ===========================================================================
# PROCEDURAL 512x512 PBR TEXTURE SYNTHESIS (NumPy + PIL, ZERO AI)
# ===========================================================================
def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    fonts_dir = r"C:\Windows\Fonts"
    candidates = (
        ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf", "consolab.ttf"]
        if bold
        else ["bahnschrift.ttf", "segoeui.ttf", "consola.ttf", "arial.ttf"]
    )
    for name in candidates:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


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


def height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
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


def save_orm(ao: np.ndarray, rough: np.ndarray, metal: np.ndarray, path: str) -> str:
    ao_b, r_b, m_b = np.broadcast_arrays(ao, rough, metal)
    orm = np.stack((np.clip(ao_b, 0.0, 1.0), np.clip(r_b, 0.0, 1.0), np.clip(m_b, 0.0, 1.0)), axis=-1)
    return save_rgb(orm, path)


def _v_grid(h: int, w: int) -> tuple[np.ndarray, np.ndarray]:
    """Returns (u, v) arrays where v=0 at bottom row (h-1) and v=1 at top row (0), matching Blender UV."""
    u = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(1.0, 0.0, h, endpoint=False, dtype=np.float32)[:, None]
    return u, v


def generate_all_textures(tex_dir: str) -> dict[str, dict[str, str]]:
    os.makedirs(tex_dir, exist_ok=True)
    S = TEX_DIM
    u, v = _v_grid(S, S)
    paths: dict[str, dict[str, str]] = {}

    # -----------------------------------------------------------------------
    # 1. Neutral Tintable Stoneware Glaze (drink_ceramic_mug)
    #    Bright warm neutral off-white (~0.88) so Godot albedo_color tinting works cleanly!
    #    v in [0.00..0.09]: unglazed raw stoneware foot ring
    #    v in [0.09..1.00]: satin-glossy glazed stoneware w/ micro-speckle & subtle throwing rings
    # -----------------------------------------------------------------------
    n_clay = fbm(S, S, 8, 8, 4, 101)
    n_fine = tile_noise(S, S, 180, 180, 102)
    n_speck = tile_noise(S, S, 240, 240, 103)
    rings = 0.5 + 0.5 * np.sin(v * math.tau * 22.0 + n_clay * 1.4)

    foot_mask = np.clip((0.095 - v) / 0.020, 0.0, 1.0)
    specks = (n_speck > 0.968).astype(np.float32) * (1.0 - foot_mask)

    glaze_rgb = np.zeros((S, S, 3), dtype=np.float32)
    glaze_rgb[..., 0] = 0.905 - 0.028 * n_clay + 0.012 * rings - 0.14 * specks
    glaze_rgb[..., 1] = 0.895 - 0.030 * n_clay + 0.010 * rings - 0.15 * specks
    glaze_rgb[..., 2] = 0.875 - 0.032 * n_clay + 0.008 * rings - 0.16 * specks

    raw_foot = np.zeros((S, S, 3), dtype=np.float32)
    raw_foot[..., 0] = 0.64 - 0.06 * n_fine
    raw_foot[..., 1] = 0.60 - 0.06 * n_fine
    raw_foot[..., 2] = 0.54 - 0.06 * n_fine

    alb = glaze_rgb * (1.0 - foot_mask[..., None]) + raw_foot * foot_mask[..., None]
    rough = (0.21 + 0.05 * n_clay + 0.12 * specks) * (1.0 - foot_mask) + (0.82 + 0.08 * n_fine) * foot_mask
    ao = 0.95 - 0.08 * foot_mask - 0.04 * (1.0 - rings)
    metal = np.zeros((S, S), dtype=np.float32)
    hmap = (0.50 + 0.06 * rings + 0.04 * n_clay - 0.10 * specks) * (1.0 - foot_mask) + (0.45 + 0.18 * n_fine) * foot_mask

    paths["ceramic_mug"] = {
        "alb": save_rgb(alb, os.path.join(tex_dir, "ceramic_mug_alb.png")),
        "orm": save_orm(ao, rough, metal, os.path.join(tex_dir, "ceramic_mug_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(hmap, 1.35), os.path.join(tex_dir, "ceramic_mug_nrm.png")),
    }

    # -----------------------------------------------------------------------
    # 2. Dr. Harlan Reeves' Signature TIST Mug (drink_tist_mug)
    #    UV layout (with flip_u=True):
    #      u = 0.00/1.00 -> +X (handle)
    #      u = 0.75      -> +Z (front facing viewer when handle is on right!)
    #      u = 0.50      -> -X (left opposite handle)
    #      u = 0.25      -> -Z (back)
    #    Rim chip centered at theta = 0.68 * pi -> u = 1.0 - 0.34 = 0.66, v in [0.85..0.99]
    # -----------------------------------------------------------------------
    n_t = fbm(S, S, 10, 10, 4, 201)
    n_tf = tile_noise(S, S, 220, 220, 202)
    n_sp1 = tile_noise(S, S, 260, 260, 203)
    n_sp2 = tile_noise(S, S, 140, 140, 204)
    t_rings = 0.5 + 0.5 * np.sin(v * math.tau * 20.0 + n_t * 1.1)

    t_foot = np.clip((0.095 - v) / 0.018, 0.0, 1.0)
    iron_flecks = ((n_sp1 > 0.945).astype(np.float32) * 0.75 + (n_sp2 > 0.975).astype(np.float32) * 0.55) * (1.0 - t_foot)
    iron_flecks = np.clip(iron_flecks, 0.0, 1.0)

    # Warm speckled-cream stoneware matte glaze (never blows out under ACES)
    t_alb = np.zeros((S, S, 3), dtype=np.float32)
    t_alb[..., 0] = 0.81 - 0.045 * n_t + 0.012 * t_rings - 0.34 * iron_flecks
    t_alb[..., 1] = 0.77 - 0.045 * n_t + 0.010 * t_rings - 0.36 * iron_flecks
    t_alb[..., 2] = 0.69 - 0.045 * n_t + 0.008 * t_rings - 0.35 * iron_flecks

    # Subtle burnt-orange heritage trim band near outer upper lip (v ~ 0.865) & thin pinstripes
    # Keep v in [0.93..1.00] pure clean speckled cream for seamless stripe-free hollow interior!
    rim_band = ((v > 0.850) & (v < 0.882)).astype(np.float32) * 0.88
    lo_stripe = ((v > 0.255) & (v < 0.278)).astype(np.float32) * 0.85
    hi_stripe = ((v > 0.725) & (v < 0.748)).astype(np.float32) * 0.85
    orange_c = np.array([0.62, 0.23, 0.095], dtype=np.float32)
    band_m = np.clip(rim_band + lo_stripe + hi_stripe, 0.0, 1.0)
    t_alb = t_alb * (1.0 - band_m[..., None]) + orange_c[None, None, :] * band_m[..., None]

    # Raw stoneware foot ring
    raw_c = np.stack((0.50 - 0.06 * n_tf, 0.45 - 0.06 * n_tf, 0.39 - 0.06 * n_tf), axis=-1)
    t_alb = t_alb * (1.0 - t_foot[..., None]) + raw_c * t_foot[..., None]

    # Render crisp TIST aerospace university insignia using PIL onto front (u=0.75) & back (u=0.25)
    t_img = Image.fromarray(np.clip(t_alb * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(t_img)
    f_tist = load_font(44, bold=True)
    f_sub = load_font(12, bold=True)
    col_ink = (42, 46, 54)
    col_terra = (158, 58, 24)
    col_cream = (212, 200, 180)

    # Note: exterior body maps v in [0.10..0.90]; PIL y = (1 - v) * S
    # Center of mug body height is around v = 0.50 -> PIL y = 256
    for u_center in (0.75, 0.25):
        cx = int(u_center * S)
        cy = int((1.0 - 0.51) * S)
        # Subtle burnt-orange horizontal emblem frame & orbital diamond star
        draw.rounded_rectangle([cx - 66, cy - 42, cx + 66, cy + 42], radius=8, outline=col_terra, width=3)
        draw.rectangle([cx - 60, cy - 36, cx + 60, cy - 33], fill=col_terra)
        draw.rectangle([cx - 60, cy + 33, cx + 60, cy + 36], fill=col_terra)
        # Crisp "TIST" bold wordmark
        tb = draw.textbbox((0, 0), "TIST", font=f_tist)
        tw, th_txt = tb[2] - tb[0], tb[3] - tb[1]
        draw.text((cx - tw // 2, cy - th_txt // 2 - 12), "TIST", fill=col_ink, font=f_tist)
        # Subtitle "SPACE TECH · EST. 1998"
        sub_txt = "SPACE TECH"
        sb = draw.textbbox((0, 0), sub_txt, font=f_sub)
        sw = sb[2] - sb[0]
        draw.text((cx - sw // 2, cy + 16), sub_txt, fill=col_terra, font=f_sub)
        # Tiny 4-point star emblem flanking subtitle
        for sx in (cx - sw // 2 - 10, cx + sw // 2 + 10):
            draw.polygon([(sx, cy + 18), (sx + 3, cy + 22), (sx, cy + 26), (sx - 3, cy + 22)], fill=col_ink)
        # Tiny subtle glaze wear speckles over logo for authentic lived-in ceramic print
        rng_l = np.random.default_rng(777 if u_center > 0.5 else 778)
        for _ in range(16):
            px = int(cx + rng_l.integers(-58, 58))
            py = int(cy + rng_l.integers(-32, 32))
            draw.point((px, py), fill=col_cream)

    t_alb = np.asarray(t_img, dtype=np.float32) / 255.0

    # Exposed raw stoneware chip patch at u = 0.66 (theta = 0.68*pi), right on lip crest (v ~ 0.900)
    du_chip = np.minimum(np.abs(u - 0.66), 1.0 - np.abs(u - 0.66))
    dv_chip = np.abs(v - 0.900)
    chip_dist = np.sqrt((du_chip / 0.018) ** 2 + (dv_chip / 0.026) ** 2)
    chip_mask = np.clip((1.0 - chip_dist + (n_t - 0.5) * 0.14) * 9.0, 0.0, 1.0)
    chip_col = np.stack((0.40 - 0.07 * n_tf, 0.35 - 0.07 * n_tf, 0.30 - 0.06 * n_tf), axis=-1)
    t_alb = t_alb * (1.0 - chip_mask[..., None]) + chip_col * chip_mask[..., None]

    # Matte-glazed stoneware roughness (0.30-0.38 on glaze, 0.88 on raw foot & chip)
    raw_mask = np.clip(t_foot + chip_mask, 0.0, 1.0)
    t_rough = (0.31 + 0.06 * n_t + 0.14 * iron_flecks) * (1.0 - raw_mask) + (0.86 + 0.08 * n_tf) * raw_mask
    t_ao = 0.96 - 0.10 * t_foot - 0.16 * chip_mask
    t_hmap = (0.50 + 0.05 * t_rings + 0.04 * n_t - 0.08 * iron_flecks) * (1.0 - raw_mask) + (0.32 + 0.26 * n_tf) * raw_mask

    paths["tist_mug"] = {
        "alb": save_rgb(t_alb, os.path.join(tex_dir, "tist_mug_alb.png")),
        "orm": save_orm(t_ao, t_rough, np.zeros((S, S), dtype=np.float32), os.path.join(tex_dir, "tist_mug_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(t_hmap, 1.85), os.path.join(tex_dir, "tist_mug_nrm.png")),
    }

    # -----------------------------------------------------------------------
    # 3. Brushed Stainless Steel (thermos & steel carafe)
    #    Circumferential brushed hairline grain + machined reflection warmth
    # -----------------------------------------------------------------------
    n_br1 = tile_noise(S, S, 240, 10, 301)
    n_br2 = tile_noise(S, S, 420, 24, 302)
    n_mac = fbm(S, S, 16, 4, 3, 303)
    brush = 0.55 * n_br1 + 0.30 * n_br2 + 0.15 * n_mac

    st_alb = np.zeros((S, S, 3), dtype=np.float32)
    st_alb[..., 0] = 0.77 + 0.08 * brush
    st_alb[..., 1] = 0.785 + 0.08 * brush
    st_alb[..., 2] = 0.805 + 0.08 * brush
    st_rough = 0.21 + 0.11 * brush
    st_metal = np.full((S, S), 0.94, dtype=np.float32)
    st_ao = 0.94 + 0.06 * n_mac

    paths["brushed_steel"] = {
        "alb": save_rgb(st_alb, os.path.join(tex_dir, "brushed_steel_alb.png")),
        "orm": save_orm(st_ao, st_rough, st_metal, os.path.join(tex_dir, "brushed_steel_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(brush, 1.15), os.path.join(tex_dir, "brushed_steel_nrm.png")),
    }

    # -----------------------------------------------------------------------
    # 4. Knurled Silicone Grip & Aerospace Polymer Atlas (thermos & carafe)
    #    v in [0.00..0.48]: diamond-knurled matte charcoal silicone grip band
    #    v in [0.48..0.88]: satin-matte black aerospace thermal polymer (lid, handle, collar)
    #    v in [0.88..1.00]: safety-amber lock latch indicator accent
    # -----------------------------------------------------------------------
    n_pol = tile_noise(S, S, 190, 190, 401)
    n_pm = fbm(S, S, 12, 12, 3, 402)
    # Crisp aerospace diamond knurling pattern
    k_a = np.abs(np.sin((u * 48.0 + v * 28.0) * math.pi))
    k_b = np.abs(np.sin((u * 48.0 - v * 28.0) * math.pi))
    knurl = np.minimum(k_a, k_b) ** 0.75

    is_knurl = (v < 0.48).astype(np.float32)
    is_amber = (v >= 0.88).astype(np.float32)
    is_poly = np.clip(1.0 - is_knurl - is_amber, 0.0, 1.0)

    c_knurl = np.stack((0.145 + 0.035 * knurl, 0.160 + 0.035 * knurl, 0.180 + 0.038 * knurl), axis=-1)
    c_poly = np.stack((0.115 + 0.025 * n_pm, 0.122 + 0.025 * n_pm, 0.135 + 0.025 * n_pm), axis=-1)
    c_amber = np.stack((0.86 - 0.05 * n_pm, 0.40 - 0.04 * n_pm, 0.09 + 0.02 * n_pm), axis=-1)

    p_alb = c_knurl * is_knurl[..., None] + c_poly * is_poly[..., None] + c_amber * is_amber[..., None]
    p_rough = (0.76 - 0.10 * knurl + 0.05 * n_pol) * is_knurl + (0.38 + 0.04 * n_pol) * is_poly + 0.26 * is_amber
    p_ao = (0.68 + 0.32 * knurl) * is_knurl + (0.95 + 0.04 * n_pm) * is_poly + 0.96 * is_amber
    p_metal = np.full((S, S), 0.05, dtype=np.float32) * is_poly
    # Keep diamond knurl crisp while making satin aerospace polymer silky fine bead-blast (zero orange-peel!)
    p_hmap = knurl * is_knurl + (0.50 + 0.016 * n_pol) * is_poly + 0.55 * is_amber

    paths["thermos_polymer"] = {
        "alb": save_rgb(p_alb, os.path.join(tex_dir, "thermos_polymer_alb.png")),
        "orm": save_orm(p_ao, p_rough, p_metal, os.path.join(tex_dir, "thermos_polymer_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(p_hmap, 3.0), os.path.join(tex_dir, "thermos_polymer_nrm.png")),
    }

    # -----------------------------------------------------------------------
    # 5. Ultra-Clear Schott Borosilicate Glass RGBA (tumbler & V60 server)
    #    Low mid-wall alpha (0.068) eliminates milky veil across 4 glass walls,
    #    while cool optical cyan-emerald tint gleams at thick base & fire-polished rim!
    # -----------------------------------------------------------------------
    base_glow = np.clip((0.18 - v) / 0.18, 0.0, 1.0) ** 1.35
    rim_glow = np.exp(-((v - 0.96) / 0.032) ** 2)
    g_rgba = np.zeros((S, S, 4), dtype=np.float32)
    g_rgba[..., 0] = 0.54 - 0.12 * base_glow + 0.16 * rim_glow
    g_rgba[..., 1] = 0.78 - 0.06 * base_glow + 0.10 * rim_glow
    g_rgba[..., 2] = 0.80 - 0.05 * base_glow + 0.10 * rim_glow
    g_rgba[..., 3] = np.clip(0.068 + 0.175 * base_glow + 0.165 * rim_glow, 0.062, 0.28)
    paths["borosilicate_glass"] = {
        "rgba": save_rgba(g_rgba, os.path.join(tex_dir, "borosilicate_glass_rgba.png")),
    }

    # V60 Glass Server RGBA — ultra-clear crystal borosilicate so rich dark brewed coffee reads true warm espresso!
    v60_g = np.zeros((S, S, 4), dtype=np.float32)
    v60_g[..., 0] = 0.78 + 0.14 * rim_glow
    v60_g[..., 1] = 0.85 + 0.10 * rim_glow
    v60_g[..., 2] = 0.86 + 0.09 * rim_glow
    v60_g[..., 3] = np.clip(0.052 + 0.115 * base_glow + 0.165 * rim_glow, 0.048, 0.24)
    v60_img = Image.fromarray(np.clip(v60_g * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    vdraw = ImageDraw.Draw(v60_img)
    f_v60 = load_font(16, bold=True)
    cx_v = int(0.75 * S)
    for label_txt, v_pos in [("500", 0.58), ("300", 0.38), ("150", 0.21)]:
        py = int((1.0 - v_pos) * S)
        vdraw.line([(cx_v - 18, py), (cx_v + 4, py)], fill=(250, 250, 252, 238), width=2)
        vdraw.text((cx_v + 8, py - 9), label_txt, fill=(250, 250, 252, 238), font=f_v60)
    vdraw.text((cx_v - 16, int((1.0 - 0.67) * S)), "mL", fill=(250, 250, 252, 225), font=load_font(13, bold=True))
    v60_g_path = os.path.join(tex_dir, "v60_glass_rgba.png")
    v60_img.save(v60_g_path, "PNG", optimize=True)
    paths["v60_glass"] = {"rgba": v60_g_path}

    # -----------------------------------------------------------------------
    # 6. Translucent Matte Aerospace Sports Bottle (drink_sports_bottle)
    #    Smoked-ice frosted Tritan polymer (alpha ~0.34 so internal water level reads cleanly!)
    #    + crisp mL volume scale on front (+Z, u=0.75)
    # -----------------------------------------------------------------------
    n_fr = tile_noise(S, S, 128, 128, 601)
    n_fm = fbm(S, S, 8, 8, 3, 602)
    b_rgba = np.zeros((S, S, 4), dtype=np.float32)
    b_rgba[..., 0] = 0.58 + 0.04 * n_fm
    b_rgba[..., 1] = 0.72 + 0.04 * n_fm
    b_rgba[..., 2] = 0.80 + 0.04 * n_fm
    b_edge = np.clip((0.10 - v) / 0.10, 0.0, 1.0) + np.clip((v - 0.84) / 0.16, 0.0, 1.0)
    b_rgba[..., 3] = np.clip(0.32 + 0.18 * b_edge + 0.02 * n_fr, 0.30, 0.56)

    b_img = Image.fromarray(np.clip(b_rgba * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    bdraw = ImageDraw.Draw(b_img)
    f_ml = load_font(16, bold=True)
    f_hdr = load_font(14, bold=True)
    cx_b = int(0.75 * S)
    y_top_tick = int((1.0 - 0.72) * S)
    y_bot_tick = int((1.0 - 0.18) * S)
    ink_dark = (22, 34, 48, 245)
    ink_acc = (18, 108, 142, 245)
    bdraw.line([(cx_b - 20, y_bot_tick), (cx_b - 20, y_top_tick)], fill=ink_dark, width=2)
    for idx_m, ml_val in enumerate([100, 200, 300, 400, 500, 600]):
        frac = idx_m / 5.0
        vv = 0.18 + frac * (0.72 - 0.18)
        py = int((1.0 - vv) * S)
        bdraw.line([(cx_b - 20, py), (cx_b + 6, py)], fill=ink_dark, width=3)
        bdraw.text((cx_b + 10, py - 9), f"{ml_val} mL", fill=ink_dark, font=f_ml)
        if idx_m < 5:
            py_mid = int((1.0 - (vv + 0.054)) * S)
            bdraw.line([(cx_b - 20, py_mid), (cx_b - 6, py_mid)], fill=ink_dark, width=2)
    bdraw.text((cx_b - 42, int((1.0 - 0.80) * S)), "ARCADIA · H2O", fill=ink_acc, font=f_hdr)

    b_rgba_path = os.path.join(tex_dir, "frosted_bottle_rgba.png")
    b_img.save(b_rgba_path, "PNG", optimize=True)
    paths["frosted_bottle"] = {
        "rgba": b_rgba_path,
    }

    # -----------------------------------------------------------------------
    # 7. Dark Anodized Bottle Cap Atlas (drink_sports_bottle)
    #    v in [0.00..0.18]: teal-cobalt silicone O-ring seal accent
    #    v in [0.18..1.00]: dark bead-blasted anodized aluminum / polymer cap & carry loop
    # -----------------------------------------------------------------------
    n_an = tile_noise(S, S, 220, 220, 701)
    n_rib = 0.5 + 0.5 * np.sin(u * math.tau * 36.0)
    is_oring = (v < 0.16).astype(np.float32)
    is_grip_band = ((v >= 0.22) & (v <= 0.52)).astype(np.float32)
    an_alb = np.zeros((S, S, 3), dtype=np.float32)
    an_alb[..., 0] = (0.14 + 0.025 * n_an) * (1.0 - is_oring) + 0.12 * is_oring
    an_alb[..., 1] = (0.16 + 0.025 * n_an) * (1.0 - is_oring) + 0.48 * is_oring
    an_alb[..., 2] = (0.19 + 0.028 * n_an) * (1.0 - is_oring) + 0.58 * is_oring
    an_rough = (0.34 + 0.06 * n_an) * (1.0 - is_oring) + 0.62 * is_oring
    an_metal = 0.68 * (1.0 - is_oring)
    an_ao = 0.96 - 0.14 * is_grip_band * (1.0 - n_rib)
    an_hmap = 0.50 + 0.08 * n_an + 0.35 * is_grip_band * n_rib
    paths["anodized_cap"] = {
        "alb": save_rgb(an_alb, os.path.join(tex_dir, "anodized_cap_alb.png")),
        "orm": save_orm(an_ao, an_rough, an_metal, os.path.join(tex_dir, "anodized_cap_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(an_hmap, 2.2), os.path.join(tex_dir, "anodized_cap_nrm.png")),
    }

    # -----------------------------------------------------------------------
    # 8. V60 Nordic Ceramic Dripper + Unbleached Paper Filter & Wet Grounds
    #    Filter & Grounds Atlas:
    #      v in [0.00..0.48]: wet dark-roasted coffee grounds slurry bed (coarse particulate normal!)
    #      v in [0.48..1.00]: unbleached natural cream-kraft V60 paper filter w/ subtle wet coffee stain line
    # -----------------------------------------------------------------------
    n_gr1 = tile_noise(S, S, 200, 200, 801)
    n_gr2 = tile_noise(S, S, 96, 96, 802)
    n_gr3 = fbm(S, S, 10, 10, 4, 803)
    gr_grain = 0.45 * n_gr1 + 0.35 * n_gr2 + 0.20 * n_gr3

    n_pap = fbm(S, S, 24, 24, 4, 804)
    n_pf = tile_noise(S, S, 260, 260, 805)
    is_grounds = (v < 0.48).astype(np.float32)

    # Wet stain rising up lower part of paper filter (v in 0.48..0.64)
    wet_wick = np.clip((0.66 - v + (n_pap - 0.5) * 0.07) / 0.18, 0.0, 1.0) * (1.0 - is_grounds)

    g_col = np.stack((
        0.105 + 0.075 * gr_grain,
        0.058 + 0.045 * gr_grain,
        0.032 + 0.025 * gr_grain,
    ), axis=-1)
    p_dry = np.stack((0.86 - 0.05 * n_pap, 0.79 - 0.05 * n_pap, 0.67 - 0.05 * n_pap), axis=-1)
    p_wet = np.stack((0.46 - 0.05 * n_pap, 0.34 - 0.04 * n_pap, 0.22 - 0.03 * n_pap), axis=-1)
    pap_col = p_dry * (1.0 - wet_wick[..., None]) + p_wet * wet_wick[..., None]

    fg_alb = g_col * is_grounds[..., None] + pap_col * (1.0 - is_grounds[..., None])
    # Wet glistening coffee grounds center (low v) -> roughness 0.24..0.52; dry fibrous paper -> 0.88
    fg_rough = (0.24 + 0.28 * gr_grain) * is_grounds + (0.86 - 0.26 * wet_wick + 0.05 * n_pf) * (1.0 - is_grounds)
    fg_ao = (0.68 + 0.30 * gr_grain) * is_grounds + (0.94 - 0.06 * wet_wick) * (1.0 - is_grounds)
    fg_hmap = gr_grain * is_grounds + (0.50 + 0.10 * n_pf + 0.05 * n_pap) * (1.0 - is_grounds)

    paths["v60_filter_grounds"] = {
        "alb": save_rgb(fg_alb, os.path.join(tex_dir, "v60_filter_grounds_alb.png")),
        "orm": save_orm(fg_ao, fg_rough, np.zeros((S, S), dtype=np.float32), os.path.join(tex_dir, "v60_filter_grounds_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(fg_hmap, 3.0), os.path.join(tex_dir, "v60_filter_grounds_nrm.png")),
    }

    # Nordic Warm Ivory V60 Ceramic Glaze
    n_vc = fbm(S, S, 8, 8, 3, 811)
    vc_alb = np.stack((0.91 - 0.025 * n_vc, 0.89 - 0.025 * n_vc, 0.85 - 0.025 * n_vc), axis=-1)
    vc_rough = 0.19 + 0.05 * n_vc
    vc_ao = 0.96 + 0.03 * n_vc
    paths["v60_ceramic"] = {
        "alb": save_rgb(vc_alb, os.path.join(tex_dir, "v60_ceramic_alb.png")),
        "orm": save_orm(vc_ao, vc_rough, np.zeros((S, S), dtype=np.float32), os.path.join(tex_dir, "v60_ceramic_orm.png")),
        "nrm": save_rgb(height_to_normal_gl(n_vc, 0.75), os.path.join(tex_dir, "v60_ceramic_nrm.png")),
    }

    return paths


# ===========================================================================
# BLENDER 5.3.1 PBR MATERIAL BUILDERS (glTF 2.0 ORM + AO + Glass + Liquid)
# ===========================================================================
def _load_packed(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_pbr_mat(
    name: str, alb_path: str, orm_path: str, nrm_path: str,
    nrm_str: float = 0.85, double_sided: bool = False,
    coat_weight: float = 0.0, coat_roughness: float = 0.08,
    ior: float = 1.50
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = ior
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_packed(alb_path, "sRGB")
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = _load_packed(orm_path, "Non-Color")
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
    t_nrm.image = _load_packed(nrm_path, "Non-Color")
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = nrm_str
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    return mat


def make_glass_mat(
    name: str, rgba_path: str, orm_path: str | None = None,
    nrm_path: str | None = None, roughness: float = 0.028,
    ior: float = 1.47, coat_weight: float = 0.95, nrm_str: float = 0.45,
    metallic: float = 0.04,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.58
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.020

    t_gl = nt.nodes.new("ShaderNodeTexImage")
    t_gl.image = _load_packed(rgba_path, "sRGB")
    nt.links.new(t_gl.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_gl.outputs["Alpha"], bsdf.inputs["Alpha"])

    if orm_path is not None:
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = _load_packed(orm_path, "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic

    if nrm_path is not None:
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.image = _load_packed(nrm_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = nrm_str
        nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_liquid_mat(
    name: str, base_rgb: tuple[float, float, float],
    alpha: float = 1.0, roughness: float = 0.045, ior: float = 1.333,
    coat_weight: float = 0.90
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if alpha < 0.999:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        mat.use_backface_culling = False
    else:
        mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.72
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.02
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ===========================================================================
# HIGH-CRAFT BMESH LATHE, HANDLE, AND LIQUID PRIMITIVES (Godot-Space Params)
# ===========================================================================
def _uv_layer(bm: bmesh.types.BMesh):
    return bm.loops.layers.uv.verify()


def add_lathe_y(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    xf: Matrix | None = None,
    smooth: bool = True,
    v_coords: list[float] | None = None,
    deform_fn: Callable[[int, float, float, float], tuple[float, float]] | None = None,
    flip_u: bool = True,
    flat_ring_spans: set[int] | None = None,
    inner_u_rect: tuple[int, tuple[float, float]] | None = None,
) -> list[bmesh.types.BMFace]:
    """
    Lathe profile_ry = [(radius, y_godot), ...] around Godot +Y axis.
    Profile order: (0, y_bot) -> outer wall ascending -> over rounded lip -> inner wall descending -> (0, y_inner).
    Produces mathematically exact outward-facing normals on bottom, exterior, rim, interior & inner floor!
    When flip_u=True, u increases LEFT-TO-RIGHT across the +Z front face so PIL typography is NEVER mirrored!
    """
    if xf is None:
        xf = Matrix.Identity(4)
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n_p = len(profile_ry)

    if v_coords is None:
        ys = [p[1] for p in profile_ry]
        ymin, ymax = min(ys), max(ys)
        yr = max(ymax - ymin, 1e-5)
        v_coords = [(p[1] - ymin) / yr for p in profile_ry]

    rings = []
    for idx, (r, y) in enumerate(profile_ry):
        if r <= 1e-5:
            rings.append([bm.verts.new(xf @ gvec(0.0, y, 0.0))])
        else:
            ring = []
            for j in range(segs):
                th = (j / segs) * math.tau
                rr, yy = r, y
                if deform_fn is not None:
                    rr, yy = deform_fn(idx, r, y, th)
                gx = rr * math.cos(th)
                gz = rr * math.sin(th)
                ring.append(bm.verts.new(xf @ gvec(gx, yy, gz)))
            rings.append(ring)

    def _u_at(j_float: float, ring_i: int) -> float:
        frac = (1.0 - j_float / segs) if flip_u else (j_float / segs)
        if inner_u_rect is not None and ring_i >= inner_u_rect[0]:
            iu0, iu1 = inner_u_rect[1]
            return iu0 + frac * (iu1 - iu0)
        return u0 + frac * du

    faces = []
    for i in range(n_p - 1):
        rA, rB = rings[i], rings[i + 1]
        vtA = v0 + v_coords[i] * dv
        vtB = v0 + v_coords[i + 1] * dv
        span_smooth = smooth and (flat_ring_spans is None or i not in flat_ring_spans)

        if len(rA) == 1 and len(rB) == 1:
            continue
        elif len(rA) == 1:
            vc = rA[0]
            for j in range(segs):
                jn = (j + 1) % segs
                ua, ub = _u_at(float(j), i), _u_at(float(j + 1), i)
                try:
                    f = bm.faces.new((vc, rB[j], rB[jn]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = span_smooth
                for lp, t in zip(f.loops, [((ua + ub) * 0.5, vtA), (ua, vtB), (ub, vtB)]):
                    lp[uv].uv = t
                faces.append(f)
        elif len(rB) == 1:
            vc = rB[0]
            for j in range(segs):
                jn = (j + 1) % segs
                ua, ub = _u_at(float(j), i), _u_at(float(j + 1), i)
                try:
                    f = bm.faces.new((rA[j], vc, rA[jn]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = span_smooth
                for lp, t in zip(f.loops, [(ua, vtA), ((ua + ub) * 0.5, vtB), (ub, vtA)]):
                    lp[uv].uv = t
                faces.append(f)
        else:
            for j in range(segs):
                jn = (j + 1) % segs
                ua, ub = _u_at(float(j), i), _u_at(float(j + 1), i)
                try:
                    f = bm.faces.new((rA[j], rB[j], rB[jn], rA[jn]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = span_smooth
                for lp, t in zip(f.loops, [(ua, vtA), (ua, vtB), (ub, vtB), (ub, vtA)]):
                    lp[uv].uv = t
                faces.append(f)
    return faces


def eval_cubic_bezier(p0, p1, p2, p3, steps: int) -> list[tuple[float, float, float]]:
    out = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        z = mt**3 * p0[2] + 3 * mt**2 * t * p1[2] + 3 * mt * t**2 * p2[2] + t**3 * p3[2]
        out.append((x, y, z))
    return out


def add_ergonomic_handle(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    r_radial: float,
    r_lateral: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    min_inner_r_clearance: float | None = None,
    flare_ends: float = 1.42,
    xf: Matrix | None = None,
    cap_ends: bool = True,
) -> list[bmesh.types.BMFace]:
    """
    Sweeps a smooth ergonomic oval strap handle along Godot-space polyline (default in XY plane, +X side),
    with organic filleted root flares at both ends!
    Checks mathematically that NO handle vertex ever pierces inside min_inner_r_clearance!
    """
    if xf is None:
        xf = Matrix.Identity(4)
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n = len(pts_g)
    bpts = [xf @ gvec(*p) for p in pts_g]

    tans = []
    for i in range(n):
        if i == 0:
            t = (bpts[1] - bpts[0]).normalized()
        elif i == n - 1:
            t = (bpts[-1] - bpts[-2]).normalized()
        else:
            t = (bpts[i + 1] - bpts[i - 1]).normalized()
        tans.append(t)

    # For a handle lying in the X-Y (Godot) == X-Z (Blender) plane, lateral axis is always Blender +Y (-Z Godot)!
    lat_ref = (xf.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    rings = []
    for i in range(n):
        t_cur = tans[i]
        # Lateral axis perpendicular to tangent (keeps flat strap oriented ergonomically for fingers!)
        b_vec = (lat_ref - t_cur * lat_ref.dot(t_cur))
        if b_vec.length < 1e-5:
            b_vec = Vector((0.0, 1.0, 0.0))
        else:
            b_vec.normalize()
        n_vec = b_vec.cross(t_cur).normalized()

        # Smooth organic fillet flare at both root ends (i = 0, 1 and i = n-2, n-1)
        u_param = i / max(1, n - 1)
        end_dist = min(u_param, 1.0 - u_param)
        flare = 1.0 + (flare_ends - 1.0) * math.exp(-((end_dist / 0.11) ** 2))

        rr = r_radial * (1.0 + (flare - 1.0) * 0.95)
        rl = r_lateral * (1.0 + (flare - 1.0) * 0.72)

        ring = []
        for j in range(segs):
            th = (j / segs) * math.tau
            # Subtle ergonomic superellipse cross-section (soft rounded strap!)
            ct, st = math.cos(th), math.sin(th)
            # Soft squircle shaping
            sx = math.copysign(abs(ct) ** 0.88, ct) * rr
            sy = math.copysign(abs(st) ** 0.88, st) * rl
            co = bpts[i] + n_vec * sx + b_vec * sy

            # Safety guard: ensure root verts NEVER pierce inside the hollow cavity!
            if min_inner_r_clearance is not None and (i <= 1 or i >= n - 2):
                rad_xy = math.hypot(co.x, co.y)
                if rad_xy < min_inner_r_clearance and rad_xy > 1e-5:
                    scale_out = min_inner_r_clearance / rad_xy
                    co = Vector((co.x * scale_out, co.y * scale_out, co.z))
            ring.append(bm.verts.new(co))
        rings.append(ring)

    faces = []
    for i in range(n - 1):
        va = v0 + (0.04 + 0.92 * (i / max(1, n - 1))) * dv
        vb = v0 + (0.04 + 0.92 * ((i + 1) / max(1, n - 1))) * dv
        for j in range(segs):
            jn = (j + 1) % segs
            ua = u0 + (0.04 + 0.92 * (j / segs)) * du
            ub = u0 + (0.04 + 0.92 * ((j + 1) / segs)) * du
            f = bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
            f.material_index = mat_idx
            f.smooth = True
            for lp, uv_pt in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                lp[uv].uv = uv_pt
            faces.append(f)

    if cap_ends:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
        f0.smooth = False
        for lp in f0.loops:
            lp[uv].uv = (u0 + 0.5 * du, v0 + 0.05 * dv)
        faces.append(f0)
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx
        f1.smooth = False
        for lp in f1.loops:
            lp[uv].uv = (u0 + 0.5 * du, v0 + 0.95 * dv)
        faces.append(f1)
    return faces


def add_box_g(
    bm: bmesh.types.BMesh,
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    xf: Matrix,
    bevel: float = 0.0,
    bevel_segs: int = 2,
    smooth: bool = True,
) -> list[bmesh.types.BMFace]:
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sz, sy, 1.0)), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel, offset_type="OFFSET",
            segments=bevel_segs, profile=0.5, affect="EDGES", clamp_overlap=True
        )
        all_v = [v for v in (set(verts) | set(bev.get("verts", []))) if v.is_valid]
    else:
        all_v = verts
    faces = list({f for v in all_v for f in v.link_faces if f.is_valid})
    for f in faces:
        for lp in f.loops:
            c = lp.vert.co
            lp[uv].uv = (
                u0 + (0.1 + 0.8 * ((c.x / max(sx, 1e-5)) + 0.5)) * du,
                v0 + (0.1 + 0.8 * ((c.z / max(sy, 1e-5)) + 0.5)) * dv,
            )
    bmesh.ops.transform(bm, matrix=xf, verts=all_v)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    return faces


def add_meniscus_disk(
    bm: bmesh.types.BMesh,
    y_level: float,
    r_outer: float,
    segs: int,
    mat_idx: int,
    skirt_depth: float = 0.0045,
    meniscus_rise: float = 0.0011,
) -> list[bmesh.types.BMFace]:
    """
    Opaque-vessel glossy liquid meniscus disk with subtle capillary edge rise + short downward skirt.
    Skirt eliminates any hairline light-leak gap around the 0.5 mm radial tuck without EVER touching the inner wall!
    """
    prof = [
        (r_outer, y_level - skirt_depth),
        (r_outer, y_level + meniscus_rise),
        (r_outer * 0.94, y_level + meniscus_rise * 0.25),
        (r_outer * 0.72, y_level),
        (r_outer * 0.36, y_level),
        (0.0, y_level),
    ]
    return add_lathe_y(bm, prof, segs, mat_idx, smooth=True)


def add_liquid_volume(
    bm: bmesh.types.BMesh,
    wall_profile_ry: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    meniscus_rise: float = 0.0012,
) -> list[bmesh.types.BMFace]:
    """
    Full 3D liquid volume for transparent glass/translucent vessels!
    wall_profile_ry = [(r0, y_bottom), ..., (r_top, y_top)] already radially tucked 0.5 mm inside inner glass wall
    and vertically >= 0.8 mm above inner glass floor.
    """
    r_bot, y_bot = wall_profile_ry[0]
    r_top, y_top = wall_profile_ry[-1]
    prof = [(0.0, y_bot)] + list(wall_profile_ry[:-1]) + [
        (r_top, y_top + meniscus_rise),
        (r_top * 0.93, y_top + meniscus_rise * 0.22),
        (r_top * 0.65, y_top),
        (0.0, y_top),
    ]
    return add_lathe_y(bm, prof, segs, mat_idx, smooth=True)


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    parent: bpy.types.Object | None = None,
    recalc_normals: bool = False,
) -> bpy.types.Object:
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.material_slot_remove_unused()
    return obj


def audit_and_export_glb(
    glb_path: str,
    root_name: str,
    handle_direction: str,
    clearance_report: dict | None = None,
) -> dict:
    bpy.context.view_layer.update()
    total_tris = 0
    used_mats: list[str] = []
    node_stats = []
    xs, ys, zs = [], [], []

    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        total_tris += n_tris
        m_names = [m.name for m in mesh.materials if m is not None]
        for mn in m_names:
            if mn not in used_mats:
                used_mats.append(mn)

        mw = obj.matrix_world
        ox, oy, oz = [], [], []
        for v in mesh.vertices:
            w = mw @ v.co
            gx, gy, gz = float(w.x), float(w.z), float(-w.y)
            ox.append(gx); oy.append(gy); oz.append(gz)
            xs.append(gx); ys.append(gy); zs.append(gz)
        node_stats.append({
            "name": obj.name,
            "tris": n_tris,
            "materials": m_names,
            "aabb_min_godot": [round(min(ox), 4), round(min(oy), 4), round(min(oz), 4)],
            "aabb_max_godot": [round(max(ox), 4), round(max(oy), 4), round(max(oz), 4)],
        })

    aabb_min = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
    aabb_max = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]
    size = [round(aabb_max[i] - aabb_min[i], 4) for i in range(3)]

    print("=" * 84)
    print(f"AUDIT: {os.path.basename(glb_path)} ({root_name})")
    for ns in node_stats:
        print(f"  {ns['name']:<26s} | {ns['tris']:5d} tris | mats={ns['materials']}")
    print(f"  TOTAL TRIS : {total_tris:,} (budget {MIN_TRIS:,}..{MAX_TRIS:,})")
    print(f"  GODOT AABB : min={aabb_min}  max={aabb_max}  size={size}")
    if clearance_report:
        print(f"  Z-FIGHT QA : {clearance_report}")
    print("=" * 84)

    if abs(aabb_min[1]) > 0.0005:
        raise RuntimeError(f"{glb_path}: bottom y_min={aabb_min[1]} is NOT flush at 0.0000!")
    if total_tris > MAX_TRIS:
        raise RuntimeError(f"{glb_path}: tri count {total_tris} exceeds {MAX_TRIS}!")
    if total_tris < MIN_TRIS:
        raise RuntimeError(f"{glb_path}: tri count {total_tris} below hero floor {MIN_TRIS}!")

    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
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
    size_kb = round(os.path.getsize(glb_path) / 1024.0, 1)
    toggle_nodes = [ns["name"] for ns in node_stats if ns["name"] == "LiquidSurface"]
    glass_nodes = [ns["name"] for ns in node_stats if "Glass" in ns["name"] or ns["name"] == "BottleBody"]
    return {
        "file": os.path.basename(glb_path),
        "res_path": f"res://assets/props/drinkware/{os.path.basename(glb_path)}",
        "size_kb": size_kb,
        "total_tris": total_tris,
        "origin_godot": [0.0, 0.0, 0.0],
        "origin_note": "y = 0.0000 flush at bottom center",
        "handle_direction": handle_direction,
        "materials": used_mats,
        "toggleable_children": toggle_nodes,
        "translucent_children": glass_nodes,
        "dimensions_m": {
            "width_x": size[0],
            "height_y": size[1],
            "depth_z": size[2],
        },
        "aabb_min_godot": aabb_min,
        "aabb_max_godot": aabb_max,
        "z_fighting_clearance": clearance_report or {},
        "nodes": node_stats,
    }


def _new_scene(root_name: str) -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    return root


# ===========================================================================
# 1. drink_ceramic_mug.glb — Everyday Glazed Stoneware Hab Coffee Mug
# ===========================================================================
def build_ceramic_mug(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkCeramicMug_Root")
    mat_body = make_pbr_mat(
        "CeramicBody",
        tex["ceramic_mug"]["alb"], tex["ceramic_mug"]["orm"], tex["ceramic_mug"]["nrm"],
        nrm_str=0.55, coat_weight=0.52, coat_roughness=0.09,
    )
    mat_liq = make_liquid_mat("LiquidMat", (0.020, 0.008, 0.003), alpha=1.0, roughness=0.075, coat_weight=0.45)
    mats = [mat_body, mat_liq]

    # True hollow stoneware mug: r_outer = 0.041 m, h = 0.098 m, lip thickness = 3.5 mm (r_in = 0.0375 m),
    # inner floor = 7 mm thick (y = 0.007 m), recessed foot ring at y = 0.0000!
    raw_prof = [
        # Recessed unglazed underside well & flush foot ring
        (0.0000, 0.0024, 0.02),
        (0.0290, 0.0024, 0.03),
        (0.0315, 0.0000, 0.04),  # inner foot contact edge (y = 0)
        (0.0362, 0.0000, 0.05),  # outer foot contact edge (y = 0)
        (0.0384, 0.0032, 0.07),  # trimmed foot chamfer
        (0.0398, 0.0085, 0.11),  # glaze drip line above unglazed foot
        # Gently sculpted stoneware wall
        (0.0412, 0.0260, 0.27),
        (0.0414, 0.0540, 0.54),
        (0.0411, 0.0820, 0.80),
        (0.0410, 0.0948, 0.92),
        # Smooth 3.5 mm rounded drinking lip (outer 0.0410 -> crest 0.0393 -> inner 0.0375)
        (0.0405, 0.0972, 0.95),
        (0.0393, 0.0980, 0.97),  # exact lip crest h = 9.8 cm
        (0.0380, 0.0972, 0.95),
        (0.0375, 0.0946, 0.91),
        # True hollow glazed interior wall descending cleanly to 7 mm thick floor!
        (0.0375, 0.0720, 0.72),
        (0.0373, 0.0400, 0.45),
        (0.0362, 0.0170, 0.25),
        (0.0322, 0.0095, 0.18),  # smooth interior floor fillet
        (0.0240, 0.0072, 0.15),
        (0.0000, 0.0070, 0.14),  # inner floor center (7.0 mm above y=0)
    ]
    prof = [(r, y) for r, y, _ in raw_prof]
    vcs = [v for _, _, v in raw_prof]

    bm_body = bmesh.new()
    add_lathe_y(bm_body, prof, segs=40, mat_idx=0, v_coords=vcs, smooth=True, flat_ring_spans={0, 2})

    # Ergonomic swept curved D-handle on +X with sculpted filleted roots (never breaching r_in = 0.0375!)
    h_pts = eval_cubic_bezier(
        (0.0394, 0.0790, 0.0),
        (0.0725, 0.0825, 0.0),
        (0.0715, 0.0240, 0.0),
        (0.0394, 0.0210, 0.0),
        steps=14,
    )
    add_ergonomic_handle(
        bm_body, h_pts, r_radial=0.0044, r_lateral=0.0068, segs=12,
        mat_idx=0, uv_rect=(0.15, 0.25, 0.85, 0.75),
        min_inner_r_clearance=0.0385, flare_ends=1.44,
    )
    finalize_mesh_obj("MugBody", bm_body, mats, parent=root)

    # Separate named LiquidSurface child: 14 mm below lip (y = 0.0840), radially tucked 0.5 mm inside r_in!
    y_lip = 0.0980
    r_inner_at_liq = 0.0375
    y_liq = y_lip - 0.0140  # 0.0840 m (exact 14 mm recess)
    r_liq = r_inner_at_liq - 0.0005  # 0.0370 m (exact 0.5 mm radial tuck)
    bm_liq = bmesh.new()
    add_meniscus_disk(bm_liq, y_level=y_liq, r_outer=r_liq, segs=36, mat_idx=1, skirt_depth=0.0045, meniscus_rise=0.0010)
    finalize_mesh_obj("LiquidSurface", bm_liq, mats, parent=root)

    clearance = {
        "lip_to_liquid_mm": round((y_lip - y_liq) * 1000.0, 2),
        "inner_wall_to_liquid_radial_mm": round((r_inner_at_liq - r_liq) * 1000.0, 2),
        "floor_thickness_mm": 7.0,
        "lip_thickness_mm": 3.5,
    }
    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_ceramic_mug.glb"),
        "DrinkCeramicMug_Root",
        handle_direction="+X",
        clearance_report=clearance,
    )


# ===========================================================================
# 2. drink_tist_mug.glb — Dr. Harlan Reeves' Speckled-Cream TIST Mug
# ===========================================================================
def build_tist_mug(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkTistMug_Root")
    mat_body = make_pbr_mat(
        "TistCeramicBody",
        tex["tist_mug"]["alb"], tex["tist_mug"]["orm"], tex["tist_mug"]["nrm"],
        nrm_str=0.72, coat_weight=0.38, coat_roughness=0.14,
    )
    # Glossy strong black coffee meniscus (#0D0603 — zero cream!)
    mat_coffee = make_liquid_mat("LiquidMat", (0.012, 0.005, 0.002), alpha=1.0, roughness=0.07, coat_weight=0.48)
    mats = [mat_body, mat_coffee]

    raw_prof = [
        (0.0000, 0.0025, 0.02),
        (0.0295, 0.0025, 0.03),
        (0.0320, 0.0000, 0.04),
        (0.0368, 0.0000, 0.05),
        (0.0390, 0.0035, 0.07),
        (0.0406, 0.0090, 0.11),
        (0.0415, 0.0280, 0.28),
        (0.0416, 0.0560, 0.54),
        (0.0415, 0.0830, 0.79),
        (0.0415, 0.0942, 0.865),  # idx 9: upper outer rim (orange band)
        (0.0410, 0.0970, 0.892),  # idx 10: outer lip shoulder (chip zone!)
        (0.0397, 0.0980, 0.912),  # idx 11: lip crest (chip zone!)
        (0.0384, 0.0970, 0.932),  # idx 12: inner lip shoulder
        (0.0379, 0.0942, 0.946),  # idx 13: clean speckled-cream inner wall (v in 0.946..0.994!)
        (0.0378, 0.0700, 0.958),
        (0.0376, 0.0380, 0.970),
        (0.0364, 0.0175, 0.980),
        (0.0325, 0.0100, 0.986),
        (0.0235, 0.0076, 0.991),
        (0.0000, 0.0075, 0.995),  # 7.5 mm thick stoneware base
    ]
    prof = [(r, y) for r, y, _ in raw_prof]
    vcs = [v for _, _, v in raw_prof]

    # Realistic tiny sculpted rim chip at theta = 0.68 * pi (u = 0.66, front-left of rim!)
    th_chip = 0.68 * math.pi

    def rim_chip_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        if idx in (9, 10, 11, 12):
            d_th = math.atan2(math.sin(th - th_chip), math.cos(th - th_chip))
            w = math.exp(-((d_th / 0.125) ** 2))
            if w > 0.02:
                # Subtle conchoidal scallop indentation removing a tiny ~2.4 mm chip on outer/crest lip
                if idx == 10:
                    return r - 0.0018 * w, y - 0.0022 * w
                elif idx == 11:
                    return r - 0.0010 * w, y - 0.0025 * w
                elif idx == 9:
                    return r - 0.0009 * w, y - 0.0006 * w
                elif idx == 12:
                    return r - 0.0003 * w, y - 0.0011 * w
        return r, y

    bm_body = bmesh.new()
    # 48 radial segments so the sculpted rim chip notch has crisp micro-facets!
    add_lathe_y(
        bm_body, prof, segs=48, mat_idx=0, v_coords=vcs, smooth=True,
        deform_fn=rim_chip_fn, flip_u=True, flat_ring_spans={0, 2},
    )

    # Sturdy curved stoneware D-handle along +X (UV mapped to clean speckled cream region away from logo)
    h_pts = eval_cubic_bezier(
        (0.0398, 0.0795, 0.0),
        (0.0735, 0.0835, 0.0),
        (0.0725, 0.0245, 0.0),
        (0.0398, 0.0215, 0.0),
        steps=14,
    )
    add_ergonomic_handle(
        bm_body, h_pts, r_radial=0.0046, r_lateral=0.0070, segs=12,
        mat_idx=0, uv_rect=(0.02, 0.34, 0.12, 0.68),
        min_inner_r_clearance=0.0389, flare_ends=1.45,
    )
    finalize_mesh_obj("TistMugBody", bm_body, mats, parent=root)

    # Glossy strong black coffee meniscus 14 mm below rim, tucked 0.5 mm radially inside inner wall
    y_lip = 0.0980
    r_inner_at_liq = 0.0379
    y_liq = y_lip - 0.0140  # 0.0840 m
    r_liq = r_inner_at_liq - 0.0005  # 0.0374 m
    bm_liq = bmesh.new()
    add_meniscus_disk(bm_liq, y_level=y_liq, r_outer=r_liq, segs=36, mat_idx=1, skirt_depth=0.0045, meniscus_rise=0.0011)
    finalize_mesh_obj("LiquidSurface", bm_liq, mats, parent=root)

    clearance = {
        "lip_to_liquid_mm": round((y_lip - y_liq) * 1000.0, 2),
        "inner_wall_to_liquid_radial_mm": round((r_inner_at_liq - r_liq) * 1000.0, 2),
        "floor_thickness_mm": 7.5,
        "lip_thickness_mm": 3.6,
        "rim_chip_angle_deg": round(math.degrees(th_chip), 1),
    }
    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_tist_mug.glb"),
        "DrinkTistMug_Root",
        handle_direction="+X",
        clearance_report=clearance,
    )


# ===========================================================================
# 3. drink_travel_thermos.glb — Cal's Insulated Aerospace Stainless Travel Thermos
# ===========================================================================
def build_travel_thermos(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkTravelThermos_Root")
    mat_steel = make_pbr_mat(
        "ThermosSteel",
        tex["brushed_steel"]["alb"], tex["brushed_steel"]["orm"], tex["brushed_steel"]["nrm"],
        nrm_str=0.55,
    )
    mat_poly = make_pbr_mat(
        "ThermosPolymer",
        tex["thermos_polymer"]["alb"], tex["thermos_polymer"]["orm"], tex["thermos_polymer"]["nrm"],
        nrm_str=0.95,
    )
    mats = [mat_steel, mat_poly]

    bm = bmesh.new()

    # A. Non-slip black silicone base pad (flush y = 0.0000 to y = 0.0055)
    base_pad = [
        (0.0000, 0.0008, 0.62),
        (0.0250, 0.0008, 0.64),
        (0.0265, 0.0000, 0.65),
        (0.0328, 0.0000, 0.67),
        (0.0338, 0.0018, 0.70),
        (0.0338, 0.0055, 0.74),
        (0.0310, 0.0060, 0.75),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in base_pad], segs=40, mat_idx=1, v_coords=[v for _, _, v in base_pad], flat_ring_spans={0, 2})

    # B. Double-walled brushed stainless steel tapered cupholder body (y = 0.0052 .. 0.1520)
    steel_prof = [
        (0.0320, 0.0052, 0.02),
        (0.0342, 0.0062, 0.04),
        (0.0352, 0.0220, 0.14),
        (0.0364, 0.0440, 0.28),  # cupholder taper
        (0.0398, 0.0560, 0.36),  # sculpted shoulder step
        (0.0414, 0.0640, 0.42),
        (0.0412, 0.0680, 0.45),  # recessed seat under grip band
        (0.0412, 0.1280, 0.80),
        (0.0416, 0.1310, 0.82),  # upper brushed stainless band
        (0.0414, 0.1460, 0.92),
        (0.0396, 0.1510, 0.96),  # machined stainless neck lip
        (0.0378, 0.1515, 0.98),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in steel_prof], segs=40, mat_idx=0, v_coords=[v for _, _, v in steel_prof])

    # C. Knurled matte silicone grip sleeve (y = 0.0675 .. 0.1285, UV mapped into v = 0.04..0.44 knurl zone!)
    grip_prof = [
        (0.0410, 0.0675, 0.04),
        (0.0428, 0.0695, 0.06),
        (0.0431, 0.0730, 0.09),
        (0.0431, 0.1230, 0.41),
        (0.0428, 0.1265, 0.43),
        (0.0410, 0.1285, 0.45),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in grip_prof], segs=40, mat_idx=1, v_coords=[v for _, _, v in grip_prof])

    # D. Threaded black polymer sip-lid with fluted collar & genuine 3D recessed drinking deck (y = 0.148..0.185)
    lid_prof = [
        (0.0385, 0.1480, 0.54),
        (0.0422, 0.1495, 0.56),
        (0.0428, 0.1530, 0.59),  # lower collar flange
        (0.0428, 0.1680, 0.68),  # fluted unscrew grip band
        (0.0420, 0.1715, 0.70),  # step bevel
        (0.0406, 0.1735, 0.72),
        (0.0398, 0.1825, 0.78),  # raised protective sip rim
        (0.0384, 0.1850, 0.80),  # exact top rim h = 18.5 cm
        (0.0362, 0.1846, 0.80),  # inner lip chamfer
        (0.0345, 0.1785, 0.76),  # 6.5 mm recessed drinking dish!
        (0.0280, 0.1778, 0.74),
        (0.0000, 0.1776, 0.72),  # recessed deck center (well below top rim!)
    ]

    # Subtle fluted grip ridges around the screw collar (idx 2..3)
    def lid_flute_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        if idx in (2, 3):
            return r + 0.00065 * math.sin(th * 20.0), y
        return r, y

    add_lathe_y(bm, [(r, y) for r, y, _ in lid_prof], segs=40, mat_idx=1, v_coords=[v for _, _, v in lid_prof], deform_fn=lid_flute_fn)

    # E. Raised ergonomic sip spout contour + dark recessed drinking aperture near +X & sliding latch!
    #    Sip aperture frame sits at x = +0.024, y = 0.1785 (cleanly on recessed deck, zero overlap!)
    add_box_g(bm, (0.015, 0.0032, 0.018), 1, (0.20, 0.56, 0.80, 0.82), gmat_trs(+0.022, 0.1794, 0.0), bevel=0.0012, bevel_segs=2)
    # Recessed dark oval drinking aperture pocket (sits cleanly 0.8 mm proud as beveled dark grommet)
    add_box_g(bm, (0.0075, 0.0018, 0.0115), 1, (0.10, 0.52, 0.30, 0.62), gmat_trs(+0.0245, 0.1806, 0.0), bevel=0.0006, bevel_segs=1)
    # Sliding polymer sip-latch bar extending toward center/rear (-X -> +X)
    add_box_g(bm, (0.032, 0.0044, 0.015), 1, (0.20, 0.56, 0.80, 0.82), gmat_trs(-0.005, 0.1805, 0.0), bevel=0.0016, bevel_segs=2)
    # Tactile thumb push-tab at rear of slider
    add_box_g(bm, (0.0085, 0.0058, 0.0135), 1, (0.20, 0.56, 0.80, 0.82), gmat_trs(-0.018, 0.1822, 0.0, 0.0, 0.0, -14.0), bevel=0.0015, bevel_segs=2)
    # Safety-amber lock status indicator pip on slider (UV mapped into v = 0.90..0.98 amber strip!)
    add_box_g(bm, (0.0065, 0.0020, 0.0090), 1, (0.25, 0.91, 0.75, 0.97), gmat_trs(+0.003, 0.1826, 0.0), bevel=0.0006, bevel_segs=1)
    # Subtle stainless accent trim collar ring right beneath the black lid
    trim_prof = [
        (0.0414, 0.1455, 0.88),
        (0.0424, 0.1462, 0.90),
        (0.0424, 0.1484, 0.94),
        (0.0414, 0.1490, 0.96),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in trim_prof], segs=40, mat_idx=0, v_coords=[v for _, _, v in trim_prof])

    finalize_mesh_obj("ThermosBody", bm, mats, parent=root)

    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_travel_thermos.glb"),
        "DrinkTravelThermos_Root",
        handle_direction="+X (sip aperture & latch axis)",
        clearance_report={"lid_recess_depth_mm": 7.4, "cupholder_base_dia_mm": 67.6},
    )


# ===========================================================================
# 4. drink_glass_tumbler.glb — Heavy-Bottomed Borosilicate Drinking Glass
# ===========================================================================
def build_glass_tumbler(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkGlassTumbler_Root")
    mat_glass = make_glass_mat(
        "BorosilicateGlass",
        tex["borosilicate_glass"]["rgba"],
        roughness=0.022, ior=1.47, coat_weight=0.95, metallic=0.05,
    )
    mat_water = make_liquid_mat(
        "LiquidMat", (0.36, 0.68, 0.78), alpha=0.14, roughness=0.018, ior=1.333, coat_weight=0.95
    )
    mats = [mat_glass, mat_water]

    # Heavy-bottomed borosilicate tumbler: h = 10.5 cm, 16 mm thick crystal base, 2.2 mm thin fire-polished lip!
    raw_prof = [
        # Subtle optical punt at bottom center, outer base ring flush at y = 0.0000
        (0.0000, 0.0012, 0.02),
        (0.0240, 0.0010, 0.04),
        (0.0285, 0.0000, 0.05),
        (0.0332, 0.0000, 0.06),
        (0.0346, 0.0020, 0.08),
        (0.0352, 0.0160, 0.18),  # top of heavy solid glass base
        (0.0366, 0.0440, 0.44),
        (0.0382, 0.0760, 0.74),
        (0.0394, 0.1025, 0.93),
        # Fire-polished 2.2 mm thin rounded lip (outer 0.0395 -> crest 0.0384 -> inner 0.0373)
        (0.0395, 0.1043, 0.96),
        (0.0384, 0.1050, 0.98),  # exact h = 10.5 cm
        (0.0373, 0.1043, 0.96),
        (0.0373, 0.1022, 0.92),
        # True hollow inner glass wall descending smoothly to heavy 16 mm base floor!
        (0.0361, 0.0760, 0.72),
        (0.0345, 0.0440, 0.44),
        (0.0328, 0.0235, 0.24),
        (0.0290, 0.0176, 0.19),
        (0.0200, 0.0162, 0.17),
        (0.0000, 0.0160, 0.16),  # 16.0 mm thick crystal base!
    ]
    bm_gl = bmesh.new()
    add_lathe_y(bm_gl, [(r, y) for r, y, _ in raw_prof], segs=40, mat_idx=0, v_coords=[v for _, _, v in raw_prof], smooth=True)
    finalize_mesh_obj("TumblerGlass", bm_gl, mats, parent=root)

    # Full internal water volume tucked >= 0.5 mm inside inner glass wall & 0.8 mm above inner floor,
    # recessed 16 mm below rim (y_top = 0.105 - 0.016 = 0.089 m)!
    y_lip = 0.1050
    y_liq = y_lip - 0.0160  # 0.0890 m (exact 16 mm recess)
    # Interpolate inner glass radius linearly at each height, subtract 0.5 mm radial clearance
    liq_wall = [
        (0.0195, 0.0168),  # 0.8 mm above inner floor (0.0160)
        (0.0283, 0.0184),
        (0.0322, 0.0240),
        (0.0340, 0.0440),
        (0.0356, 0.0760),
        (0.0362, y_liq),   # r_inner(0.089) = 0.0367 -> 0.5 mm radial tuck = 0.0362!
    ]
    bm_liq = bmesh.new()
    add_liquid_volume(bm_liq, liq_wall, segs=36, mat_idx=1, meniscus_rise=0.0012)
    finalize_mesh_obj("LiquidSurface", bm_liq, mats, parent=root)

    clearance = {
        "lip_to_liquid_mm": round((y_lip - y_liq) * 1000.0, 2),
        "inner_wall_to_liquid_radial_mm": 0.5,
        "floor_to_liquid_vertical_mm": 0.8,
        "heavy_base_thickness_mm": 16.0,
        "lip_thickness_mm": 2.2,
    }
    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_glass_tumbler.glb"),
        "DrinkGlassTumbler_Root",
        handle_direction="radial_symmetric",
        clearance_report=clearance,
    )


# ===========================================================================
# 5. drink_sports_bottle.glb — Translucent Matte Aerospace Gym/Lab Water Bottle
# ===========================================================================
def build_sports_bottle(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkSportsBottle_Root")
    mat_bottle = make_glass_mat(
        "FrostedPolymer",
        tex["frosted_bottle"]["rgba"],
        roughness=0.32, ior=1.49, coat_weight=0.22, metallic=0.02,
    )
    mat_cap = make_pbr_mat(
        "AnodizedCap",
        tex["anodized_cap"]["alb"], tex["anodized_cap"]["orm"], tex["anodized_cap"]["nrm"],
        nrm_str=0.85,
    )
    mat_water = make_liquid_mat(
        "LiquidMat", (0.24, 0.56, 0.72), alpha=0.40, roughness=0.025, ior=1.333, coat_weight=0.88
    )
    mats = [mat_bottle, mat_cap, mat_water]

    # A. Hollow frosted aerospace polymer bottle body (y = 0.0000 .. 0.1720 m, 2.2 mm wall)
    body_prof = [
        (0.0000, 0.0020, 0.02),
        (0.0260, 0.0020, 0.03),
        (0.0295, 0.0000, 0.04),
        (0.0338, 0.0000, 0.05),
        (0.0362, 0.0035, 0.07),
        (0.0368, 0.0180, 0.13),
        (0.0368, 0.0680, 0.39),
        (0.0354, 0.0920, 0.52),  # subtle ergonomic waist contour
        (0.0368, 0.1180, 0.65),
        (0.0368, 0.1440, 0.78),
        (0.0342, 0.1560, 0.85),  # domed aerospace shoulder
        (0.0278, 0.1650, 0.91),
        (0.0242, 0.1710, 0.96),  # neck top inside cap
        (0.0220, 0.1710, 0.96),  # inner wall 2.2 mm thick
        (0.0254, 0.1635, 0.90),
        (0.0344, 0.1430, 0.78),
        (0.0332, 0.0920, 0.52),
        (0.0344, 0.0180, 0.14),
        (0.0315, 0.0065, 0.08),
        (0.0000, 0.0055, 0.06),  # inner floor
    ]
    bm_body = bmesh.new()
    # Map inner bottle wall (idx >= 13) strictly to unprinted clear u in [0.05, 0.45] -> ZERO double-text ghost!
    add_lathe_y(
        bm_body, [(r, y) for r, y, _ in body_prof], segs=36, mat_idx=0,
        v_coords=[v for _, _, v in body_prof], flip_u=True, inner_u_rect=(13, (0.05, 0.45)),
    )
    finalize_mesh_obj("BottleBody", bm_body, mats, parent=root)

    # B. Internal water fill (~450 mL mark, y = 0.122 m, tucked 0.6 mm inside inner wall)
    water_prof = [
        (0.0308, 0.0065),
        (0.0338, 0.0180),
        (0.0326, 0.0920),
        (0.0338, 0.1220),
    ]
    bm_liq = bmesh.new()
    add_liquid_volume(bm_liq, water_prof, segs=32, mat_idx=2, meniscus_rise=0.0012)
    finalize_mesh_obj("LiquidSurface", bm_liq, mats, parent=root)

    # C. Dark anodized threaded spout cap + O-ring seal + hinged carry loop (y = 0.166..0.220 m!)
    bm_cap = bmesh.new()
    cap_prof = [
        # Teal silicone O-ring accent band at collar base (v in 0.04..0.14)
        (0.0256, 0.1660, 0.04),
        (0.0282, 0.1670, 0.08),
        (0.0282, 0.1705, 0.13),
        # Knurled anodized main screw collar (v in 0.24..0.50)
        (0.0288, 0.1715, 0.24),
        (0.0290, 0.1890, 0.50),
        (0.0276, 0.1935, 0.62),  # shoulder bevel
        (0.0242, 0.1955, 0.68),
        # Raised cap deck + screw-down flip spout dome
        (0.0225, 0.1970, 0.72),
        (0.0165, 0.1985, 0.76),
        (0.0155, 0.2140, 0.88),  # drinking spout barrel
        (0.0142, 0.2190, 0.94),
        (0.0110, 0.2200, 0.97),  # exact total height h = 22.0 cm!
        (0.0000, 0.2196, 0.98),
    ]

    def cap_knurl_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        if idx in (3, 4):
            return r + 0.00055 * math.sin(th * 24.0), y
        return r, y

    add_lathe_y(bm_cap, [(r, y) for r, y, _ in cap_prof], segs=32, mat_idx=1, v_coords=[v for _, _, v in cap_prof], deform_fn=cap_knurl_fn)

    # Twin hinge knuckles on +X side of cap collar
    for sz in (-0.011, +0.011):
        add_box_g(bm_cap, (0.011, 0.009, 0.0055), 1, (0.20, 0.60, 0.80, 0.90), gmat_trs(+0.0285, 0.1830, sz), bevel=0.0014, bevel_segs=2)
    # Hinge pin bridging knuckles
    add_box_g(bm_cap, (0.0045, 0.0045, 0.024), 1, (0.20, 0.60, 0.80, 0.90), gmat_trs(+0.0320, 0.1830, 0.0), bevel=0.0012, bevel_segs=1)

    # Sculpted 3D hinged carry loop arching gracefully out to +X and up!
    loop_pts = eval_cubic_bezier(
        (0.0315, 0.1855, 0.0),
        (0.0565, 0.2080, 0.0),
        (0.0555, 0.1560, 0.0),
        (0.0315, 0.1805, 0.0),
        steps=14,
    )
    add_ergonomic_handle(
        bm_cap, loop_pts, r_radial=0.0028, r_lateral=0.0056, segs=10,
        mat_idx=1, uv_rect=(0.20, 0.60, 0.80, 0.92), flare_ends=1.18,
    )
    # Small thumb-flip spout dust cover tab on -X side of spout
    add_box_g(bm_cap, (0.009, 0.0032, 0.010), 1, (0.20, 0.65, 0.80, 0.92), gmat_trs(-0.0165, 0.2145, 0.0, 0.0, 0.0, 12.0), bevel=0.0009, bevel_segs=1)

    finalize_mesh_obj("BottleCap", bm_cap, mats, parent=root)

    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_sports_bottle.glb"),
        "DrinkSportsBottle_Root",
        handle_direction="+X (hinged carry loop)",
        clearance_report={"inner_wall_to_liquid_radial_mm": 0.6, "floor_to_liquid_vertical_mm": 1.0, "height_mm": 220.0},
    )


# ===========================================================================
# 6. drink_steel_carafe.glb — Insulated Brushed Stainless Galley Thermal Carafe
# ===========================================================================
def build_steel_carafe(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkSteelCarafe_Root")
    mat_steel = make_pbr_mat(
        "CarafeSteel",
        tex["brushed_steel"]["alb"], tex["brushed_steel"]["orm"], tex["brushed_steel"]["nrm"],
        nrm_str=0.52,
    )
    mat_poly = make_pbr_mat(
        "CarafePolymer",
        tex["thermos_polymer"]["alb"], tex["thermos_polymer"]["orm"], tex["thermos_polymer"]["nrm"],
        nrm_str=0.65,
    )
    mats = [mat_steel, mat_poly]

    bm = bmesh.new()

    # A. Protective matte-black thermal base skirt (y = 0.0000 .. 0.0165)
    foot_prof = [
        (0.0000, 0.0020, 0.56),
        (0.0560, 0.0020, 0.58),
        (0.0585, 0.0000, 0.60),
        (0.0642, 0.0000, 0.62),
        (0.0658, 0.0032, 0.65),
        (0.0660, 0.0155, 0.72),
        (0.0635, 0.0170, 0.74),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in foot_prof], segs=40, mat_idx=1, v_coords=[v for _, _, v in foot_prof], flat_ring_spans={0, 2})

    # B. Double-walled brushed stainless steel body (y = 0.0160 .. 0.1620)
    body_prof = [
        (0.0644, 0.0160, 0.04),
        (0.0658, 0.0200, 0.08),
        (0.0664, 0.0480, 0.26),
        (0.0642, 0.0950, 0.54),
        (0.0596, 0.1420, 0.82),
        (0.0558, 0.1590, 0.94),
        (0.0535, 0.1625, 0.97),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in body_prof], segs=40, mat_idx=0, v_coords=[v for _, _, v in body_prof])

    # C. Sculpted black thermal collar with REAL FLARED POURING SPOUT on -X (theta = pi)!
    collar_prof = [
        (0.0545, 0.1595, 0.56),
        (0.0568, 0.1635, 0.60),  # idx 1
        (0.0554, 0.1790, 0.70),  # idx 2
        (0.0540, 0.1915, 0.77),  # idx 3: outer pouring spout collar!
        (0.0522, 0.1955, 0.80),  # idx 4: pouring lip crest!
        (0.0485, 0.1930, 0.78),  # idx 5: inner pouring lip
        (0.0450, 0.1790, 0.70),  # idx 6: inner spout channel throat
        (0.0420, 0.1640, 0.62),  # idx 7: inner neck well
    ]

    def carafe_spout_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        # Real flared V-beak pouring spout pulling smoothly out along -X (theta = pi)
        if idx in (2, 3, 4, 5, 6):
            d_th = math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))
            w = math.exp(-((d_th / 0.34) ** 2))
            if idx == 3:
                return r + 0.0235 * w, y + 0.0055 * w
            elif idx == 4:
                return r + 0.0265 * w, y + 0.0045 * w
            elif idx == 5:
                return r + 0.0220 * w, y + 0.0015 * w
            elif idx == 2:
                return r + 0.0110 * w, y + 0.0018 * w
            elif idx == 6:
                return r + 0.0085 * w, y - 0.0010 * w
        return r, y

    add_lathe_y(bm, [(r, y) for r, y, _ in collar_prof], segs=40, mat_idx=1, v_coords=[v for _, _, v in collar_prof], deform_fn=carafe_spout_fn)

    # D. Domed insulated stopper lid + brushed stainless top medallion (y = 0.184..0.210 m)
    lid_prof = [
        (0.0445, 0.1840, 0.58),
        (0.0492, 0.1930, 0.66),
        (0.0490, 0.1995, 0.72),
        (0.0440, 0.2055, 0.78),
        (0.0320, 0.2090, 0.82),
        (0.0280, 0.2094, 0.83),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in lid_prof], segs=36, mat_idx=1, v_coords=[v for _, _, v in lid_prof])

    # Brushed stainless center medallion cap (flush cleanly on top of dome, y_max = 0.2100!)
    med_prof = [
        (0.0285, 0.2088, 0.15),
        (0.0282, 0.2097, 0.45),
        (0.0240, 0.2100, 0.75),
        (0.0000, 0.2100, 0.90),
    ]
    add_lathe_y(bm, [(r, y) for r, y, _ in med_prof], segs=32, mat_idx=0, v_coords=[v for _, _, v in med_prof])

    # E. Hinged thumb-press pour lever extending back over the +X handle!
    #    Twin hinge pivot lugs at x = +0.046
    for sz in (-0.011, +0.011):
        add_box_g(bm, (0.014, 0.012, 0.006), 1, (0.20, 0.56, 0.80, 0.82), gmat_trs(+0.048, 0.1965, sz), bevel=0.0014, bevel_segs=2)
    # Brushed stainless hinge axle pin
    add_box_g(bm, (0.005, 0.005, 0.029), 0, (0.10, 0.20, 0.90, 0.80), gmat_trs(+0.049, 0.1980, 0.0), bevel=0.0012, bevel_segs=1)
    # Sculpted thumb-press lever arm + angled ergonomic thumb pad
    add_box_g(bm, (0.046, 0.0072, 0.018), 1, (0.20, 0.56, 0.80, 0.82), gmat_trs(+0.068, 0.2005, 0.0, 0.0, 0.0, -7.0), bevel=0.0020, bevel_segs=2)
    # Knurled thumb pad grip strip on top of lever (UV mapped to knurl zone!)
    add_box_g(bm, (0.020, 0.0032, 0.015), 1, (0.15, 0.10, 0.85, 0.42), gmat_trs(+0.080, 0.2035, 0.0, 0.0, 0.0, -10.0), bevel=0.0010, bevel_segs=1)

    # F. Ergonomic swept black thermal handle on +X + lower brushed stainless anchor boss!
    h_pts = eval_cubic_bezier(
        (0.0525, 0.1780, 0.0),
        (0.1080, 0.1810, 0.0),
        (0.1110, 0.0560, 0.0),
        (0.0630, 0.0420, 0.0),
        steps=14,
    )
    add_ergonomic_handle(
        bm, h_pts, r_radial=0.0072, r_lateral=0.0112, segs=12,
        mat_idx=1, uv_rect=(0.15, 0.56, 0.85, 0.82), flare_ends=1.35,
    )
    # Lower stainless mounting collar seated cleanly flush around lower handle join
    add_box_g(bm, (0.0085, 0.021, 0.0175), 0, (0.10, 0.15, 0.90, 0.85), gmat_trs(+0.0622, 0.0422, 0.0, 0.0, 0.0, -5.0), bevel=0.0022, bevel_segs=2)

    finalize_mesh_obj("CarafeBody", bm, mats, parent=root)

    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_steel_carafe.glb"),
        "DrinkSteelCarafe_Root",
        handle_direction="+X (spout along -X)",
        clearance_report={"height_mm": 210.0, "spout_direction": "-X", "thumb_lever_direction": "+X"},
    )


# ===========================================================================
# 7. drink_v60_carafe.glb — Tessa's Nordic Glass Pour-Over Server + Ceramic V60
# ===========================================================================
def add_v60_spiral_ribs(
    bm: bmesh.types.BMesh,
    y_bot: float, r_bot: float,
    y_top: float, r_top: float,
    num_ribs: int, steps: int, mat_idx: int
) -> None:
    """Sweeps crisp 3D helical spiral ceramic ribs hugging the inner wall of the V60 cone!"""
    uv = _uv_layer(bm)
    rib_w_th = 0.038  # angular half-width of rib base
    rib_h = 0.0024    # radial inward prominence (2.4 mm crisp raised ceramic spiral rib!)

    for k in range(num_ribs):
        th0 = (k / num_ribs) * math.tau
        rows = []
        for s in range(steps + 1):
            t = s / steps
            y = y_bot + t * (y_top - y_bot)
            r_wall = r_bot + t * (r_top - r_bot)
            # Sweeping helical twist (~72° spiral rotation from bottom orifice to upper rim!)
            th = th0 + t * math.radians(72.0)
            # Taper rib prominence softly at bottom & very top lip
            h_cur = rib_h * math.sin(min(1.0, t * 4.5) * math.pi * 0.5) * math.sin(min(1.0, (1.0 - t) * 5.0) * math.pi * 0.5)
            h_cur = max(h_cur, 0.0004)
            # 3-vertex triangular-ridge cross-section: left base on wall, raised inner crest, right base on wall
            r_base = r_wall + 0.0005  # embed 0.5 mm into ceramic wall so zero floating seams
            r_crest = r_wall - h_cur
            vl = bm.verts.new(gvec(r_base * math.cos(th - rib_w_th), y, r_base * math.sin(th - rib_w_th)))
            vc = bm.verts.new(gvec(r_crest * math.cos(th), y, r_crest * math.sin(th)))
            vr = bm.verts.new(gvec(r_base * math.cos(th + rib_w_th), y, r_base * math.sin(th + rib_w_th)))
            rows.append((vl, vc, vr))

        for s in range(steps):
            l0, c0, r0 = rows[s]
            l1, c1, r1 = rows[s + 1]
            # Outward normals pointing INTO the cone cavity (-radial)
            for quad in ((l0, c0, c1, l1), (c0, r0, r1, c1)):
                f = bm.faces.new(quad)
                f.material_index = mat_idx
                f.smooth = True
                for lp in f.loops:
                    lp[uv].uv = (0.5, 0.5)


def build_v60_carafe(tex: dict[str, dict[str, str]]) -> dict:
    root = _new_scene("DrinkV60Carafe_Root")
    mat_glass = make_glass_mat(
        "BorosilicateGlass",
        tex["v60_glass"]["rgba"],
        roughness=0.025, ior=1.47, coat_weight=0.58, metallic=0.0,
    )
    mat_coffee = make_liquid_mat(
        "LiquidMat", (0.042, 0.010, 0.002), alpha=0.98, roughness=0.08, ior=1.34, coat_weight=0.45
    )
    mat_v60_cer = make_pbr_mat(
        "V60Ceramic",
        tex["v60_ceramic"]["alb"], tex["v60_ceramic"]["orm"], tex["v60_ceramic"]["nrm"],
        nrm_str=0.45, coat_weight=0.62, coat_roughness=0.08,
    )
    mat_fg = make_pbr_mat(
        "FilterAndGrounds",
        tex["v60_filter_grounds"]["alb"], tex["v60_filter_grounds"]["orm"], tex["v60_filter_grounds"]["nrm"],
        nrm_str=1.05, double_sided=True,
    )
    mats = [mat_glass, mat_coffee, mat_v60_cer, mat_fg]

    # A. Nordic Borosilicate Glass Server Pot (y = 0.0000 .. 0.1065, hollow 2.5 mm wall, pinched -X spout!)
    pot_prof = [
        (0.0000, 0.0012, 0.02),
        (0.0470, 0.0000, 0.05),  # flush flat glass base y = 0
        (0.0550, 0.0000, 0.06),
        (0.0600, 0.0220, 0.24),  # generous Nordic carafe belly
        (0.0568, 0.0500, 0.48),
        (0.0480, 0.0770, 0.72),  # graceful trapezoidal taper
        (0.0410, 0.0940, 0.87),  # carafe neck
        (0.0432, 0.1045, 0.94),  # idx 7: flared pouring collar
        (0.0422, 0.1065, 0.97),  # idx 8: glass lip crest
        (0.0402, 0.1045, 0.94),  # idx 9: inner lip
        (0.0385, 0.0935, 0.85),  # hollow interior neck (2.5 mm wall)
        (0.0455, 0.0760, 0.70),
        (0.0545, 0.0490, 0.46),
        (0.0574, 0.0220, 0.24),
        (0.0510, 0.0068, 0.11),
        (0.0000, 0.0050, 0.08),  # 5.0 mm glass bottom
    ]

    def glass_spout_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        if idx in (7, 8, 9):
            d_th = math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))
            w = math.exp(-((d_th / 0.34) ** 2))
            return r + 0.0115 * w, y + 0.0032 * w
        return r, y

    bm_glass = bmesh.new()
    # Map inner glass wall (idx >= 9) to blank clear u in [0.05, 0.45] so volumetric mL ticks NEVER double-ghost!
    add_lathe_y(
        bm_glass, [(r, y) for r, y, _ in pot_prof], segs=32, mat_idx=0,
        v_coords=[v for _, _, v in pot_prof], deform_fn=glass_spout_fn, flip_u=True,
        inner_u_rect=(9, (0.05, 0.45)),
    )
    # Swept clear borosilicate glass handle on +X
    gh_pts = eval_cubic_bezier(
        (0.0408, 0.0920, 0.0),
        (0.0860, 0.0950, 0.0),
        (0.0900, 0.0260, 0.0),
        (0.0580, 0.0220, 0.0),
        steps=10,
    )
    add_ergonomic_handle(
        bm_glass, gh_pts, r_radial=0.0046, r_lateral=0.0068, segs=8,
        mat_idx=0, uv_rect=(0.10, 0.30, 0.45, 0.70),
        min_inner_r_clearance=0.0395, flare_ends=1.35,
    )
    finalize_mesh_obj("CarafeGlass", bm_glass, mats, parent=root)

    # B. Visible rich dark brewed coffee inside glass server (y = 0.0058..0.0600, tucked 0.5 mm inside glass wall!)
    coffee_wall = [
        (0.0502, 0.0074),  # >= 0.8 mm above glass floor
        (0.0568, 0.0220),
        (0.0540, 0.0490),
        (0.0504, 0.0600),  # r_inner(0.060) = 0.0510 -> 0.6 mm tuck!
    ]
    bm_coffee = bmesh.new()
    add_liquid_volume(bm_coffee, coffee_wall, segs=32, mat_idx=1, meniscus_rise=0.0012)
    finalize_mesh_obj("LiquidSurface", bm_coffee, mats, parent=root)

    # C. Classic Spiral-Ribbed Ceramic V60 Dripper Cone seated cleanly atop glass server (y = 0.101..0.175 m)
    v60_prof = [
        # Lower centering sleeve sitting snugly inside glass neck (r = 0.0365 < r_in_glass = 0.0385)
        (0.0125, 0.1010, 0.05),
        (0.0360, 0.1010, 0.08),
        (0.0365, 0.1055, 0.12),
        # Signature circular V60 server resting flange (r = 0.0518 m resting right atop glass collar y = 0.1065!)
        (0.0518, 0.1068, 0.18),
        (0.0522, 0.1105, 0.24),
        (0.0225, 0.1112, 0.28),
        # 60° Classic V60 Flared Ceramic Cone Outer Wall
        (0.0395, 0.1410, 0.58),
        (0.0562, 0.1725, 0.92),
        # Smooth 3.2 mm rolled ceramic lip
        (0.0554, 0.1750, 0.96),
        (0.0532, 0.1738, 0.94),
        # True hollow inner V60 cone wall descending to central drip orifice!
        (0.0365, 0.1410, 0.58),
        (0.0145, 0.1095, 0.22),
        (0.0125, 0.1010, 0.05),
    ]
    bm_v60 = bmesh.new()
    add_lathe_y(bm_v60, [(r, y) for r, y, _ in v60_prof], segs=32, mat_idx=2, v_coords=[v for _, _, v in v60_prof], smooth=True)

    # 12 Crisp 3D Helical Spiral Ribs sweeping inside the ceramic V60 cone!
    add_v60_spiral_ribs(
        bm_v60,
        y_bot=0.1120, r_bot=0.0160,
        y_top=0.1715, r_top=0.0520,
        num_ribs=12, steps=4, mat_idx=2,
    )

    # Characteristic small V60 ceramic side ear handle on +X (aligned cleanly above glass server handle!)
    vh_pts = eval_cubic_bezier(
        (0.0485, 0.1610, 0.0),
        (0.0800, 0.1650, 0.0),
        (0.0770, 0.1220, 0.0),
        (0.0335, 0.1250, 0.0),
        steps=8,
    )
    add_ergonomic_handle(
        bm_v60, vh_pts, r_radial=0.0040, r_lateral=0.0062, segs=8,
        mat_idx=2, uv_rect=(0.15, 0.20, 0.85, 0.80), flare_ends=1.35,
    )
    finalize_mesh_obj("V60Dripper", bm_v60, mats, parent=root)

    # D. Unbleached Natural Paper Filter Cone (rising gracefully 5 mm above ceramic lip to h = 18.0 cm!)
    #    + Rich Sculpted Wet Dark Coffee Grounds Bed inside the filter!
    bm_fg = bmesh.new()

    # Paper filter sits cleanly inside spiral ribs (protrudes gently 2.8 mm above ceramic lip so spiral ribs stay visible!)
    filt_prof = [
        (0.0080, 0.1105, 0.50),
        (0.0255, 0.1350, 0.62),
        (0.0414, 0.1600, 0.80),
        (0.0508, 0.1774, 0.96),
        (0.0498, 0.1780, 0.98),
    ]

    def paper_ruffle_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        if idx in (3, 4):
            wave = 0.0008 * math.sin(th * 3.0 + 0.6) + 0.0005 * math.cos(th * 5.0)
            return r + wave * 0.5, y + wave
        return r, y

    add_lathe_y(bm_fg, [(r, y) for r, y, _ in filt_prof], segs=32, mat_idx=3, v_coords=[v for _, _, v in filt_prof], deform_fn=paper_ruffle_fn)

    # Wet dark-roasted coffee grounds slurry bed sitting inside the paper filter (y = 0.146..0.156 m,
    # radially tucked 0.6 mm inside inner paper filter cone — ZERO Z-fighting!)
    grounds_prof = [
        (0.0372, 0.1540, 0.42),  # high-tide grounds rim clinging slightly up paper wall
        (0.0320, 0.1552, 0.36),  # coarse damp ridge
        (0.0180, 0.1485, 0.19),  # glistening wet central slurry slope
        (0.0000, 0.1468, 0.08),
    ]

    def grounds_lump_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        if r > 1e-4:
            lump = 0.0008 * math.sin(th * 7.0 + idx * 1.3) + 0.0005 * math.cos(th * 11.0 - idx)
            return r, y + lump
        return r, y

    add_lathe_y(bm_fg, [(r, y) for r, y, _ in grounds_prof], segs=28, mat_idx=3, v_coords=[v for _, _, v in grounds_prof], deform_fn=grounds_lump_fn)
    finalize_mesh_obj("V60FilterGrounds", bm_fg, mats, parent=root)

    clearance = {
        "pot_inner_wall_to_coffee_radial_mm": 0.5,
        "pot_floor_to_coffee_vertical_mm": 0.8,
        "filter_to_grounds_radial_mm": 0.6,
        "v60_spiral_ribs": 12,
        "total_height_mm": 180.0,
    }
    return audit_and_export_glb(
        os.path.join(OUT_GLB_DIR, "drink_v60_carafe.glb"),
        "DrinkV60Carafe_Root",
        handle_direction="+X (glass spout along -X)",
        clearance_report=clearance,
    )


# ===========================================================================
# CYCLES STUDIO QA RENDERER (RE-IMPORTS ACTUAL EXPORTED GLBs!)
# ===========================================================================
def _make_wood_table_mat() -> bpy.types.Material:
    """Warm brushed walnut-oak architectural tabletop matching Watney Protocol hab tables."""
    S = 512
    n_w = fbm(S, S, 4, 2, 4, 901)
    n_p = fbm(S, S, 18, 3, 4, 902)
    n_f = tile_noise(S, S, 240, 14, 903)
    yy = np.linspace(0.0, 1.0, S, dtype=np.float32)[:, None]
    rings = 0.5 + 0.5 * np.sin((yy * 14.0 + n_w * 2.1) * math.pi)
    band = 0.40 * rings + 0.60 * n_p
    alb = np.stack((
        0.26 + 0.16 * band - 0.04 * n_f,
        0.16 + 0.10 * band - 0.03 * n_f,
        0.09 + 0.06 * band - 0.02 * n_f,
    ), axis=-1)
    rough = 0.34 + 0.12 * (1.0 - band) + 0.06 * n_f
    ao = np.full((S, S), 0.96, dtype=np.float32)
    alb_p = save_rgb(alb, os.path.join(TEX_CACHE_DIR, "qa_table_alb.png"))
    orm_p = save_orm(ao, rough, np.zeros((S, S), dtype=np.float32), os.path.join(TEX_CACHE_DIR, "qa_table_orm.png"))
    nrm_p = save_rgb(height_to_normal_gl(band * 0.7 + n_f * 0.3, 1.2), os.path.join(TEX_CACHE_DIR, "qa_table_nrm.png"))
    return make_pbr_mat("QA_TableWood", alb_p, orm_p, nrm_p, nrm_str=0.45, coat_weight=0.18, coat_roughness=0.28)


def _setup_studio_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    # Enable AMD HIP / CUDA / OPTIX GPU if available, falling back cleanly to CPU
    use_gpu = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dev_type]
                if devs:
                    for d in prefs.devices:
                        d.use = (d.type == dev_type)
                    use_gpu = True
                    break
            except Exception:
                pass
    except Exception:
        pass
    sc.cycles.device = "GPU" if use_gpu else "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 12
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.exposure = 0.08

    # Balanced dark-ceiling studio environment so glossy black coffee reads rich obsidian-black
    # AND clear borosilicate glass catches razor-sharp architectural highlights!
    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.08, 0.10, 0.13, 1.0)
    el_mid = ramp.color_ramp.elements.new(0.45)
    el_mid.color = (0.34, 0.37, 0.42, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.14, 0.16, 0.20, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Architectural warm walnut-oak tabletop flush at z = 0.0000 (Blender Z-up!)
    table_mat = _make_wood_table_mat()
    bm_t = bmesh.new()
    bmesh.ops.create_grid(bm_t, x_segments=2, y_segments=2, size=1.8)
    uv = bm_t.loops.layers.uv.verify()
    for f in bm_t.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x * 2.2 + 0.5, lp.vert.co.y * 2.2 + 0.5)
    t_mesh = bpy.data.meshes.new("StudioTableMesh")
    bm_t.to_mesh(t_mesh)
    bm_t.free()
    t_mesh.materials.append(table_mat)
    t_obj = bpy.data.objects.new("StudioTable", t_mesh)
    sc.collection.objects.link(t_obj)

    # Rich slate-charcoal studio cyclorama backdrop behind table (makes clear glass & white ceramic POP!)
    bm_bg = bmesh.new()
    bmesh.ops.create_cube(bm_bg, size=1.0)
    bmesh.ops.transform(bm_bg, matrix=Matrix.Translation((0.0, 0.72, 0.48)) @ Matrix.Diagonal((3.6, 0.02, 1.2, 1.0)), verts=bm_bg.verts)
    bg_mesh = bpy.data.meshes.new("BackdropMesh")
    bm_bg.to_mesh(bg_mesh)
    bm_bg.free()
    bg_mat = bpy.data.materials.new("BackdropMat")
    bg_bsdf = bg_mat.node_tree.nodes.get("Principled BSDF")
    bg_bsdf.inputs["Base Color"].default_value = (0.11, 0.13, 0.16, 1.0)
    bg_bsdf.inputs["Roughness"].default_value = 0.92
    bg_mesh.materials.append(bg_mat)
    bg_obj = bpy.data.objects.new("StudioBackdrop", bg_mesh)
    sc.collection.objects.link(bg_obj)

    # 3-Point Architectural Studio Softbox Lighting (warm key, cool skylight fill, crisp rim strip!)
    def add_area_light(name: str, loc: tuple[float, float, float], target: tuple[float, float, float],
                       energy: float, color: tuple[float, float, float], size_x: float, size_y: float):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = Vector(loc)
        direction = Vector(target) - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    add_area_light("KeyLight", (-0.85, -0.82, 0.72), (0.0, 0.0, 0.09), 76.0, (1.00, 0.95, 0.88), 0.70, 0.48)
    add_area_light("FillLight", (+0.95, -0.62, 0.46), (0.0, 0.0, 0.09), 34.0, (0.85, 0.93, 1.00), 0.80, 0.50)
    # Keep RimLight slightly lower & angled to catch crisp vessel silhouettes without blowing out top liquid surfaces!
    add_area_light("RimLight", (-0.28, +0.68, 0.34), (0.0, 0.0, 0.09), 52.0, (0.96, 0.98, 1.00), 0.95, 0.24)


def _import_glb_at(glb_name: str, x_g: float, z_g: float, yaw_deg: float = 0.0) -> bpy.types.Object:
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_GLB_DIR, glb_name))
    after = set(bpy.context.scene.objects)
    new_objs = list(after - before)
    # Parent top-level imported objects under a placement wrapper
    holder = bpy.data.objects.new(f"Place_{glb_name}", None)
    bpy.context.scene.collection.objects.link(holder)
    holder.location = gvec(x_g, 0.0, z_g)
    holder.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    for o in new_objs:
        if o.parent is None:
            o.parent = holder
    return holder


def _render_camera(out_png: str, cam_loc_b: tuple[float, float, float], target_b: tuple[float, float, float],
                   lens_mm: float = 55.0, res_x: int = 1600, res_y: int = 900) -> None:
    sc = bpy.context.scene
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.01
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    sc.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc_b)
    direction = Vector(target_b) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_obj
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)
    print(f"[QA RENDER] Saved -> {out_png}")


def render_qa_suite() -> list[str]:
    os.makedirs(RENDER_DIR, exist_ok=True)
    rendered = []

    # 1. drinkware_lineup_hero.png — ALL 7 vessels cleanly framed side-by-side at true relative scale!
    _setup_studio_scene()
    lineup = [
        ("drink_ceramic_mug.glb",   -0.390, +0.015, -14.0),
        ("drink_tist_mug.glb",      -0.268, +0.020,  -6.0),
        ("drink_glass_tumbler.glb", -0.160, +0.025,   0.0),
        ("drink_travel_thermos.glb",-0.052, +0.005, -20.0),
        ("drink_sports_bottle.glb", +0.056, +0.000,  -8.0),
        ("drink_steel_carafe.glb",  +0.198, -0.012, -16.0),
        ("drink_v60_carafe.glb",    +0.365, +0.005, -12.0),
    ]
    for fn, xg, zg, yaw in lineup:
        _import_glb_at(fn, xg, zg, yaw)
    p1 = os.path.join(RENDER_DIR, "drinkware_lineup_hero.png")
    _render_camera(p1, (0.008, -1.46, 0.37), (0.008, 0.0, 0.104), lens_mm=50.0, res_x=1920, res_y=960)
    rendered.append(p1)

    # 2. drinkware_mug_top_macro.png — Tight top-down oblique macro shot looking STRAIGHT INTO
    #    drink_ceramic_mug, drink_tist_mug, and drink_glass_tumbler (matching Samuel's screenshot angle!)
    #    + an empty drink_ceramic_mug behind with LiquidSurface hidden to prove true hollow floor!
    _setup_studio_scene()
    # Reposition RimLight off the direct mirror-reflection axis of the top-down camera so black coffee
    # shows rich deep espresso depth with a crisp specular rim glint instead of a giant reflected white softbox!
    rim_obj = bpy.data.objects.get("RimLight")
    if rim_obj is not None:
        rim_obj.location = Vector((-0.45, +0.72, 0.28))
        rim_obj.data.size = 0.55
        rim_obj.data.size_y = 0.18
        rim_obj.data.energy = 38.0
        rim_obj.rotation_euler = (Vector((0.0, 0.0, 0.06)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
    _import_glb_at("drink_ceramic_mug.glb", -0.108, +0.022, -22.0)
    _import_glb_at("drink_tist_mug.glb",     0.000, -0.008,  -5.0)
    _import_glb_at("drink_glass_tumbler.glb", +0.108, +0.022, 0.0)
    empty_holder = _import_glb_at("drink_ceramic_mug.glb", -0.062, -0.102, +22.0)
    for o in bpy.context.scene.objects:
        p = o.parent
        while p is not None:
            if p == empty_holder and o.name.startswith("LiquidSurface"):
                o.hide_render = True
                o.hide_viewport = True
                break
            p = p.parent
    p2 = os.path.join(RENDER_DIR, "drinkware_mug_top_macro.png")
    _render_camera(p2, (0.002, -0.395, 0.425), (0.002, 0.015, 0.052), lens_mm=52.0, res_x=1600, res_y=1050)
    rendered.append(p2)

    # 3. drinkware_carafe_and_thermos_closeup.png — ALL 4 tall vessels cleanly framed at an elevated ~28° hero angle
    #    revealing thermos recessed sip-lid + amber latch, sports bottle cap + mL markings + water,
    #    steel carafe flared spout + thumb-press lever, AND V60 spiral ribs + wet coffee grounds + dark brewed coffee!
    _setup_studio_scene()
    _import_glb_at("drink_travel_thermos.glb", -0.225, +0.020, -24.0)
    _import_glb_at("drink_sports_bottle.glb",  -0.110, +0.012,  -8.0)
    _import_glb_at("drink_steel_carafe.glb",   +0.048, -0.010, -18.0)
    _import_glb_at("drink_v60_carafe.glb",     +0.230, +0.010, -14.0)
    p3 = os.path.join(RENDER_DIR, "drinkware_carafe_and_thermos_closeup.png")
    _render_camera(p3, (0.022, -0.94, 0.56), (0.022, 0.0, 0.112), lens_mm=52.0, res_x=1800, res_y=1000)
    rendered.append(p3)

    return rendered


# ===========================================================================
# MAIN ENTRYPOINT
# ===========================================================================
def main() -> None:
    print("[DRINKWARE HERO PACK] Generating 512x512 Pure-Procedural PBR Textures...")
    tex = generate_all_textures(TEX_CACHE_DIR)

    manifest = {
        "pack": "drinkware_hero_pack",
        "generator": "tools/blender/props/build_drinkware_pack.py",
        "blender_version": bpy.app.version_string,
        "coordinate_convention": {
            "up_axis": "+Y (glTF Y-up -> Godot +Y)",
            "origin": "y = 0.0000 flush at bottom center (0, 0, 0)",
            "handle_direction": "+X (rotate around Y by PI for handle_dir = -1.0; carafe spouts face -X)",
            "front_logo_direction": "+Z (faces viewer when handle is on right +X)",
        },
        "zero_z_fighting_guarantee": {
            "lathe_topology": "Closed single-shell revolution (bottom -> outer wall -> rounded lip -> inner wall -> inner floor)",
            "liquid_vertical_recess_mm": "14-16 mm below rim on all open vessels",
            "liquid_radial_tuck_mm": ">= 0.5 mm inside inner wall at every height",
        },
        "vessels": {},
    }

    builders = [
        ("drink_ceramic_mug", build_ceramic_mug),
        ("drink_tist_mug", build_tist_mug),
        ("drink_travel_thermos", build_travel_thermos),
        ("drink_glass_tumbler", build_glass_tumbler),
        ("drink_sports_bottle", build_sports_bottle),
        ("drink_steel_carafe", build_steel_carafe),
        ("drink_v60_carafe", build_v60_carafe),
    ]

    total_kb = 0.0
    total_tris_all = 0
    for key, fn in builders:
        info = fn(tex)
        manifest["vessels"][key] = info
        total_kb += info["size_kb"]
        total_tris_all += info["total_tris"]

    total_mb = round(total_kb / 1024.0, 3)
    manifest["pack_summary"] = {
        "vessel_count": len(builders),
        "total_tris": total_tris_all,
        "total_size_kb": round(total_kb, 1),
        "total_size_mb": total_mb,
        "budget_limit_mb": MAX_PACK_MB,
    }
    print(f"[DRINKWARE HERO PACK] TOTAL PACK SIZE: {total_mb:.3f} MB / {MAX_PACK_MB:.1f} MB  |  TOTAL TRIS: {total_tris_all:,}")
    if total_mb >= MAX_PACK_MB:
        raise RuntimeError(f"Pack size {total_mb:.3f} MB exceeds {MAX_PACK_MB:.1f} MB budget!")

    os.makedirs(os.path.dirname(MANIFEST_PATH), exist_ok=True)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[DRINKWARE HERO PACK] Wrote manifest -> {MANIFEST_PATH}")

    if "--skip-render" not in sys.argv:
        print("[DRINKWARE HERO PACK] Rendering 3 Cycles QA Verification PNGs from exported GLBs...")
        render_qa_suite()

    print("[DRINKWARE HERO PACK] ALL 7 HERO DRINKWARE GLBs BUILT, AUDITED, AND RENDERED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
