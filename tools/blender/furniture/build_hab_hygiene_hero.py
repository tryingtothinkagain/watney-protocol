"""
build_hab_hygiene_hero.py — Pure-Blender Hero Hygiene Suite Artist (Blender 5.3.1)

Builds & exports ONE shared modular hero GLB for all 12 Watney Protocol hygiene pods
(6 pods in H1-H3 + 6 pods in H4-H6, 100% shared GPU meshes & textures via GlbAssetCache):
  game/assets/props/furniture/hab_hygiene_hero.glb

Exact 3 modular self-contained hero sub-assemblies (each at local origin (0, 0, 0),
floor flush y_min = 0.000 m, back flush on wet wall x = 0.000 m, projecting +X = to_corr,
ZERO negative scales — West pods simply rotate PI around Y!):

  1. HeroVanityUnit       (main x:[0.00..0.52], y:[0.00..1.92], z:[-0.62..+0.62] + towel bar z=-0.74)
     - Vanity_Main        : Floating cantilevered charcoal-slate cabinet w/ twin fluted drawers,
                            brushed-titanium lip pulls, under-cabinet warm LED accent, Mars P-trap
                            plumbing riser anchoring y_min=0.000, sculpted Corian/terrazzo countertop
                            (y=0.855) w/ GENUINELY HOLLOWED recessed oval ceramic washbasin, slotted
                            drain & overflow ring, curved gooseneck mixer faucet (spout tip exact
                            (+0.200, 1.040, 0.000)), architectural mirror frame (y:[1.13..1.91],
                            z:[-0.49..+0.49], open 0.92x0.72 aperture for PlanarMirrorScript at
                            x=+0.032), vertical side frosted LED bars, floating toiletry ledges,
                            cantilevered hand-towel bar (z=-0.74, y=0.96).
     - VanityProps_Optional: Matte pump hand-soap dispenser & hollowed stoneware toothbrush tumbler
                            with 2 sculpted toothbrushes.
     - HandTowel_Optional : Softly sculpted, multi-pleat draped waffle-cotton hand towel.

  2. HeroShowerUnit       (x:[0.00..1.80], y:[0.00..2.05], z:[-0.82..+0.82])
     - Shower_Main        : Molded low-profile non-slip ribbed composite shower pan (y:[0.00..0.025])
                            with recessed stainless linear floor drain trench & slotted grate,
                            brushed-titanium thermostatic shower tower (x:[0.00..0.09], y:[0.22..2.02])
                            w/ knurled flow/temp dials + blue/red anodized rings, curved arm & wide
                            circular rainhead diffuser (exact center (+0.350, 1.950, 0.000) w/ 36
                            silicone micro-nubs), vertical slide rail + handheld wand + catenary
                            braided hose, recessed anodized caddy shelf (z=+0.52, y=1.18) w/ guard
                            rail, wall-mounted brushed-steel robe/towel double peg (0.04, 1.48, +0.76).
     - ShowerProps_Optional: 3 sculpted labeled bottles (matte sage shampoo pump, amber body-wash,
                            charcoal basalt scrub jar w/ 2K procedural labels).

  3. HeroVacuumToilet     (x:[0.00..0.66], y:[0.00..1.05], z:[-0.46..+0.46])
     - Toilet_Main        : Concealed-cistern wet-wall service housing (x:[0.00..0.22], y:[0.00..0.90])
                            w/ recessed brushed-chrome dual-flush pneumatic actuator plate (y=0.76,
                            small/large buttons + green "VAC READY" LED), wall-hung matte-porcelain
                            vacuum toilet bowl (x:[0.20..0.64], y:[0.10..0.415]) w/ GENUINELY HOLLOWED
                            interior basin, swirl rim & stainless central vacuum flapper valve,
                            contoured open toilet seat flush at y=0.422, knurled 0.38g assist grab
                            bar (y=0.84 wall mounts arching over cistern), recessed TP dispenser
                            housing (z=+0.40, y=0.66).
     - ToiletLid_Hero     : SEPARATE NAMED HINGED LID with EXACT pivot origin (+0.245, 0.432, 0.000)
                            so ToiletLid_Hero.rotation.z = +86 deg swings cleanly upright with ZERO
                            clipping against cistern or actuator plate!
     - ToiletPaper_Optional: Quilted embossed toilet-paper roll w/ hollow kraft core & draped sheet.

Hard Budgets:
  - Total triangles <= 18,000 across all 3 sub-assemblies combined
  - Materials <= 6 packed PBR materials (JPEG q=90 albedo + 1024 PNG normals + 512 PNG ORM)
  - Total GLB <= 6.5 MB, ZERO lights, ZERO negative scales, ZERO Z-fighting
  - 100% Pure Blender 5.3.1 bmesh + procedural NumPy/PIL PBR — ZERO AI image generation.

Usage:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python-exit-code 1 `
      --python tools/blender/furniture/build_hab_hygiene_hero.py -- --render-qa
"""

from __future__ import annotations

import json
import math
import os
import site
import struct
import sys

_user_site = site.getusersitepackages()
if _user_site and os.path.isdir(_user_site) and _user_site not in sys.path:
    sys.path.append(_user_site)

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# PATHS & BUDGETS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_FURN_DIR = os.path.join(REPO_ROOT, "game", "assets", "props", "furniture")
HYGIENE_GLB = os.path.join(OUT_FURN_DIR, "hab_hygiene_hero.glb")

QA_DIR = (
    r"C:\Users\Samuel\.gemini\antigravity\brain"
    r"\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\action_choreography_qa\hygiene_hero"
)
TEX_DIR = os.path.join(QA_DIR, "textures_2k")

MAX_TRIS = 18000
MAX_MATS = 6
MAX_GLB_MB = 6.5

LID_PIVOT_G = (0.245, 0.432, 0.000)

os.makedirs(OUT_FURN_DIR, exist_ok=True)
os.makedirs(QA_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE SYSTEM
#   Godot (+X = to_corr into room, +Y = Up, +Z = North along wet wall)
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
# PART 1: PROCEDURAL PBR TEXTURE SYNTHESIZER (NumPy + PIL, ZERO AI)
# ===========================================================================
def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    fonts_dir = r"C:\Windows\Fonts"
    cands = (
        ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf", "consolab.ttf"]
        if bold
        else ["bahnschrift.ttf", "segoeui.ttf", "arial.ttf", "consola.ttf"]
    )
    for name in cands:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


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
        acc += amp * _tile_noise(h, w, min(h, fy), min(w, fx), seed + i * 73)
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


def synth_porcelain_white(tex_dir: str) -> tuple[str, str, str]:
    """1. Warm high-gloss sanitary ceramic (roughness ~0.14)."""
    S = 1024
    glaze_lo = _fbm(S, S, 6, 6, 4, 2101)
    glaze_hi = _tile_noise(S, S, 128, 128, 2102)
    base = np.array([0.938, 0.930, 0.914], dtype=np.float32)[None, None, :]
    alb = base * (0.988 + 0.016 * (glaze_lo[:, :, None] - 0.5) + 0.006 * (glaze_hi[:, :, None] - 0.5))
    hgt = np.clip(0.50 + (glaze_lo - 0.5) * 0.14 + (glaze_hi - 0.5) * 0.05, 0.0, 1.0)
    ao = np.clip(0.985 + (glaze_lo - 0.5) * 0.02, 0.95, 1.0)
    rgh = np.clip(0.140 + (glaze_lo - 0.5) * 0.032 + (glaze_hi - 0.5) * 0.014, 0.10, 0.19)
    met = np.zeros((S, S), dtype=np.float32)
    nrm = _height_to_normal_gl(hgt, strength=0.45)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.05, 0.98), os.path.join(tex_dir, "hyg_porcelain_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "hyg_porcelain_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "hyg_porcelain_nrm.png"), max_dim=1024),
    )


def synth_brushed_titanium(tex_dir: str) -> tuple[str, str, str]:
    """2. Anisotropic brushed stainless / titanium metal (metallic=0.92, rough=0.26)."""
    S = 1024
    brush_a = _fbm(S, S, 256, 8, 4, 2201)
    brush_b = _tile_noise(S, S, 512, 16, 2202)
    macro = _fbm(S, S, 6, 6, 3, 2203)
    streak = brush_a * 0.68 + brush_b * 0.32
    base = np.array([0.79, 0.81, 0.835], dtype=np.float32)[None, None, :]
    alb = base * (0.935 + 0.10 * streak[:, :, None] + 0.04 * (macro[:, :, None] - 0.5))
    hgt = np.clip(0.50 + (streak - 0.5) * 0.36 + (macro - 0.5) * 0.10, 0.0, 1.0)
    ao = np.clip(0.96 + (streak - 0.5) * 0.06, 0.90, 1.0)
    rgh = np.clip(0.260 + (streak - 0.5) * 0.095 + (macro - 0.5) * 0.04, 0.18, 0.36)
    met = np.full((S, S), 0.92, dtype=np.float32)
    nrm = _height_to_normal_gl(hgt, strength=0.95)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.05, 0.97), os.path.join(tex_dir, "hyg_titanium_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "hyg_titanium_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "hyg_titanium_nrm.png"), max_dim=1024),
    )


def synth_cabinet_slate(tex_dir: str) -> tuple[str, str, str]:
    """3. Matte architectural powdercoat charcoal-slate aluminum (rough=0.58)."""
    S = 1024
    peel = _fbm(S, S, 24, 24, 4, 2301)
    micro = _tile_noise(S, S, 384, 384, 2302)
    anod = _tile_noise(S, S, 256, 16, 2303)
    macro = _fbm(S, S, 4, 4, 3, 2304)
    base = np.array([0.225, 0.248, 0.278], dtype=np.float32)[None, None, :]
    alb = base * (
        0.94
        + 0.09 * macro[:, :, None]
        + (peel[:, :, None] - 0.5) * 0.05
        + (anod[:, :, None] - 0.5) * 0.03
    )
    hgt = np.clip(0.50 + (peel - 0.5) * 0.26 + (micro - 0.5) * 0.18 + (anod - 0.5) * 0.08, 0.0, 1.0)
    ao = np.clip(0.94 + (peel - 0.5) * 0.07, 0.86, 1.0)
    rgh = np.clip(0.580 + (peel - 0.5) * 0.085 + (macro - 0.5) * 0.04, 0.48, 0.68)
    met = np.full((S, S), 0.36, dtype=np.float32)
    nrm = _height_to_normal_gl(hgt, strength=1.15)
    orm = np.stack((ao, rgh, met), axis=-1)
    return (
        _save_jpg(np.clip(alb, 0.03, 0.95), os.path.join(tex_dir, "hyg_slate_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "hyg_slate_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "hyg_slate_nrm.png"), max_dim=1024),
    )


def synth_corian_terrazzo(tex_dir: str) -> tuple[str, str, str]:
    """4. Warm off-white speckled solid-surface Corian / terrazzo stone (rough=0.32)."""
    S = 1024
    cloud = _fbm(S, S, 8, 8, 4, 2401)
    fine = _tile_noise(S, S, 256, 256, 2402)
    base = np.array([0.855, 0.838, 0.806], dtype=np.float32)[None, None, :]
    alb = base * (0.97 + 0.05 * (cloud[:, :, None] - 0.5) + 0.02 * (fine[:, :, None] - 0.5))
    rgh = np.clip(0.320 + (cloud - 0.5) * 0.055 + (fine - 0.5) * 0.025, 0.25, 0.40)
    hgt = np.clip(0.52 + (cloud - 0.5) * 0.14 + (fine - 0.5) * 0.08, 0.0, 1.0)
    ao = np.clip(0.97 + (cloud - 0.5) * 0.03, 0.92, 1.0)
    met = np.full((S, S), 0.02, dtype=np.float32)

    # Seamless wrapped polygonal mineral terrazzo aggregate chips (pure PIL/NumPy!)
    im_alb = Image.fromarray(np.clip(alb * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    im_rgh = Image.fromarray(np.clip(rgh * 255.0, 0, 255).astype(np.uint8), mode="L")
    im_hgt = Image.fromarray(np.clip(hgt * 255.0, 0, 255).astype(np.uint8), mode="L")
    d_alb = ImageDraw.Draw(im_alb)
    d_rgh = ImageDraw.Draw(im_rgh)
    d_hgt = ImageDraw.Draw(im_hgt)

    rng = np.random.default_rng(2409)
    chip_palette = [
        ((102, 108, 114), 72, 138),   # Basalt grey-charcoal
        ((164, 152, 134), 84, 144),   # Warm sandstone
        ((188, 132, 104), 78, 142),   # Subtle Mars terracotta mineral
        ((238, 234, 224), 66, 150),   # Quartz ivory
        ((134, 138, 132), 80, 140),   # Olive-slate feldspar
    ]
    for _ in range(1350):
        cx = float(rng.uniform(0.0, S))
        cy = float(rng.uniform(0.0, S))
        rad = float(rng.exponential(3.4) + 1.4)
        rad = min(rad, 11.5)
        n_pts = int(rng.integers(4, 8))
        ang0 = float(rng.uniform(0.0, math.tau))
        pts_rel = []
        for k in range(n_pts):
            a = ang0 + k * (math.tau / n_pts) + float(rng.uniform(-0.28, 0.28))
            rr = rad * float(rng.uniform(0.62, 1.18))
            pts_rel.append((math.cos(a) * rr, math.sin(a) * rr))
        col, r_val, h_val = chip_palette[int(rng.integers(0, len(chip_palette)))]
        # Tile across 3x3 periodic boundary wraps for 100% seamlessness!
        for ox in (-S, 0, S):
            if cx + ox < -16 or cx + ox > S + 16:
                continue
            for oy in (-S, 0, S):
                if cy + oy < -16 or cy + oy > S + 16:
                    continue
                poly = [(cx + ox + px, cy + oy + py) for px, py in pts_rel]
                d_alb.polygon(poly, fill=col)
                d_rgh.polygon(poly, fill=r_val)
                d_hgt.polygon(poly, fill=h_val)

    alb_out = np.asarray(im_alb, dtype=np.float32) / 255.0
    rgh_out = np.asarray(im_rgh, dtype=np.float32) / 255.0
    hgt_out = np.asarray(im_hgt, dtype=np.float32) / 255.0
    nrm = _height_to_normal_gl(hgt_out, strength=0.85)
    orm = np.stack((ao, rgh_out, met), axis=-1)
    return (
        _save_jpg(np.clip(alb_out, 0.04, 0.98), os.path.join(tex_dir, "hyg_corian_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "hyg_corian_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "hyg_corian_nrm.png"), max_dim=1024),
    )


def synth_waffle_and_props_atlas_2k(tex_dir: str) -> tuple[str, str, str]:
    """
    5. 2048x2048 Procedural Multi-Region Atlas (Mat_Hyg_Waffle_Fabric):
       UV convention: u in [0..1] left->right, v in [0..1] bottom->top (PIL y = (1 - v) * S).
       - Top-Left  u:[0.00..0.50], v:[0.50..1.00] (PIL x:[0..1024], y:[0..1024]):
           Deep honeycomb waffle-cotton hand towel w/ woven stripe hem!
       - Top-Right u:[0.50..1.00], v:[0.50..1.00] (PIL x:[1024..2048], y:[0..1024]):
           u:[0.50..0.90]: Quilted diamond-embossed 2-ply toilet paper w/ perforation lines
           u:[0.90..1.00]: Spiral-wound kraft cardboard core tube
       - Bottom    u:[0.00..1.00], v:[0.00..0.50] (PIL x:[0..2048], y:[1024..2048]):
           v:[0.08..0.50] (PIL y:[1024..1884]):
             Panel 3A u:[0.00..0.25]: Matte Sage Shampoo Pump Bottle + crisp 2K apothecary label
             Panel 3B u:[0.25..0.50]: Amber Body-Wash Bottle + crisp 2K label
             Panel 3C u:[0.50..0.72]: Charcoal Basalt Scrub Jar + crisp 2K label
             Panel 3D u:[0.72..0.92]: Warm Sand Vanity Pump Hand-Soap Bottle + crisp 2K label
             Panel 3E u:[0.92..1.00]: Speckled Stoneware Toothbrush Tumbler
           v:[0.00..0.08] (PIL y:[1884..2048]): Micro-accent swatches:
             [0.00..0.15] Cold Blue Anodized Ring (met=0.78, rgh=0.26)
             [0.15..0.30] Hot Coral-Red Anodized Ring (met=0.78, rgh=0.26)
             [0.30..0.45] Dark Silicone Rainhead Nubs (met=0.00, rgh=0.68)
             [0.45..0.60] Toothbrush Teal Handle (met=0.00, rgh=0.34)
             [0.60..0.75] Toothbrush Terracotta Handle (met=0.00, rgh=0.34)
             [0.75..0.90] Toothbrush White Bristles (met=0.00, rgh=0.58)
             [0.90..1.00] Matte Black Pump/Caps (met=0.05, rgh=0.36)
    """
    S = 2048
    H2 = S // 2
    alb = np.full((S, S, 3), 0.5, dtype=np.float32)
    ao = np.full((S, S), 0.96, dtype=np.float32)
    rgh = np.full((S, S), 0.72, dtype=np.float32)
    met = np.zeros((S, S), dtype=np.float32)
    hgt = np.full((S, S), 0.5, dtype=np.float32)

    # --- REGION 1: WAFFLE-COTTON HAND TOWEL (PIL x:0..1024, y:0..1024) ---
    n_cells = 44.0
    wy = np.linspace(0.0, n_cells, H2, endpoint=False, dtype=np.float32)[:, None]
    wx = np.linspace(0.0, n_cells, H2, endpoint=False, dtype=np.float32)[None, :]
    fx = wx - np.floor(wx)
    fy = wy - np.floor(wy)
    # Recessed square-diamond waffle pockets with woven ridge walls
    dx = np.abs(fx - 0.5) * 2.0
    dy = np.abs(fy - 0.5) * 2.0
    ridge_x = np.power(np.clip(dx, 0.0, 1.0), 1.8)
    ridge_y = np.power(np.clip(dy, 0.0, 1.0), 1.8)
    waffle_wall = np.maximum(ridge_x, ridge_y)
    # Secondary yarn twill inside ridges & pockets
    yarn_u = 0.5 + 0.5 * np.sin(wx * math.tau * 5.0 + np.floor(wy * 5.0) * 1.4)
    yarn_v = 0.5 + 0.5 * np.sin(wy * math.tau * 5.0 + np.floor(wx * 5.0) * 1.4)
    yarn = 0.5 * yarn_u + 0.5 * yarn_v
    macro_w = _fbm(H2, H2, 8, 8, 4, 2501)
    fuzz_w = _tile_noise(H2, H2, 256, 256, 2502)

    # Woven architectural hem stripe near v in [0.525..0.565] -> PIL y in [890..975]
    v_waffle = np.linspace(1.0, 0.5, H2, endpoint=False, dtype=np.float32)[:, None]
    stripe_a = ((v_waffle > 0.528) & (v_waffle < 0.546)).astype(np.float32)
    stripe_b = ((v_waffle > 0.553) & (v_waffle < 0.562)).astype(np.float32)
    stripe_m = np.clip(stripe_a + stripe_b, 0.0, 1.0)

    c_towel = np.array([0.46, 0.555, 0.585], dtype=np.float32)[None, None, :]
    c_stripe = np.array([0.84, 0.83, 0.79], dtype=np.float32)[None, None, :]
    towel_col = c_towel * (1.0 - stripe_m[:, :, None]) + c_stripe * stripe_m[:, :, None]

    w_h = np.clip(0.16 + 0.68 * waffle_wall + 0.10 * yarn + 0.06 * macro_w, 0.0, 1.0)
    w_ao = np.clip(0.62 + 0.36 * waffle_wall + 0.04 * yarn, 0.55, 1.0)
    towel_alb = towel_col * (0.82 + 0.22 * waffle_wall[:, :, None] + 0.06 * (macro_w[:, :, None] - 0.5) + 0.04 * (fuzz_w[:, :, None] - 0.5))

    alb[0:H2, 0:H2] = towel_alb
    ao[0:H2, 0:H2] = w_ao
    rgh[0:H2, 0:H2] = np.clip(0.86 + 0.09 * (1.0 - waffle_wall) + 0.03 * (fuzz_w - 0.5), 0.78, 0.96)
    hgt[0:H2, 0:H2] = w_h

    # --- REGION 2: QUILTED TOILET PAPER + KRAFT CORE (PIL x:1024..2048, y:0..1024) ---
    tp_w = int(0.40 * S)  # x: 1024..1843
    cr_w = H2 - tp_w      # x: 1843..2048
    ty = np.linspace(0.0, 18.0, H2, endpoint=False, dtype=np.float32)[:, None]
    tx = np.linspace(0.0, 16.0, tp_w, endpoint=False, dtype=np.float32)[None, :]
    # Soft diamond quilted embossing
    d1 = np.abs(((tx + ty) % 1.0) - 0.5) * 2.0
    d2 = np.abs(((tx - ty) % 1.0) - 0.5) * 2.0
    quilt = np.power(np.minimum(d1, d2), 0.55)
    # Subtle micro-crepe fiber
    crepe = _tile_noise(H2, tp_w, 256, 128, 2505)
    tp_macro = _fbm(H2, tp_w, 6, 6, 3, 2506)
    # Perforation stitch lines every 25% of V
    perf_band = np.abs(((ty / 4.5) % 1.0) - 0.5) < 0.012
    perf_dash = ((np.floor(tx * 6.0).astype(np.int32) % 2) == 0)
    perf = (perf_band & perf_dash).astype(np.float32)

    c_tp = np.array([0.945, 0.938, 0.916], dtype=np.float32)[None, None, :]
    alb[0:H2, H2:H2 + tp_w] = c_tp * (0.94 + 0.055 * quilt[:, :, None] + 0.025 * (crepe[:, :, None] - 0.5) - 0.14 * perf[:, :, None])
    ao[0:H2, H2:H2 + tp_w] = np.clip(0.88 + 0.11 * quilt - 0.18 * perf, 0.65, 1.0)
    rgh[0:H2, H2:H2 + tp_w] = np.clip(0.89 + 0.06 * (1.0 - quilt), 0.82, 0.96)
    hgt[0:H2, H2:H2 + tp_w] = np.clip(0.34 + 0.46 * quilt + 0.10 * crepe + 0.06 * tp_macro - 0.25 * perf, 0.0, 1.0)

    # Kraft cardboard inner core
    cy_k = np.linspace(0.0, 1.0, H2, endpoint=False, dtype=np.float32)[:, None]
    cx_k = np.linspace(0.0, 1.0, cr_w, endpoint=False, dtype=np.float32)[None, :]
    k_noise = _fbm(H2, cr_w, 16, 8, 4, 2508)
    spiral = (np.abs(((cy_k * 6.0 + cx_k * 1.5) % 1.0) - 0.5) < 0.025).astype(np.float32)
    c_kraft = np.array([0.55, 0.43, 0.31], dtype=np.float32)[None, None, :]
    alb[0:H2, H2 + tp_w:S] = c_kraft * (0.90 + 0.16 * k_noise[:, :, None] - 0.18 * spiral[:, :, None])
    ao[0:H2, H2 + tp_w:S] = np.clip(0.92 - 0.15 * spiral, 0.72, 1.0)
    rgh[0:H2, H2 + tp_w:S] = 0.87
    hgt[0:H2, H2 + tp_w:S] = np.clip(0.50 + 0.14 * (k_noise - 0.5) - 0.22 * spiral, 0.0, 1.0)

    # --- REGION 3: TOILETRY BOTTLES + STONEWARE TUMBLER + SWATCHES (PIL y:1024..2048) ---
    y_bot0 = H2          # v = 0.50 -> y = 1024
    y_sw0 = int(S * 0.92)  # v = 0.08 -> y = 1884
    panel_h = y_sw0 - y_bot0
    bot_noise = _fbm(panel_h, S, 12, 24, 3, 2520)

    # Helper x ranges for panels 3A..3E
    xA0, xA1 = 0, int(0.25 * S)
    xB0, xB1 = xA1, int(0.50 * S)
    xC0, xC1 = xB1, int(0.72 * S)
    xD0, xD1 = xC1, int(0.92 * S)
    xE0, xE1 = xD1, S

    # Base bottle materials before PIL label overlay
    # 3A: Matte Sage Shampoo
    alb[y_bot0:y_sw0, xA0:xA1] = np.array([0.36, 0.48, 0.42], dtype=np.float32) * (0.96 + 0.08 * bot_noise[:, xA0:xA1, None])
    rgh[y_bot0:y_sw0, xA0:xA1] = 0.44
    # 3B: Glossy Apothecary Amber Body Wash
    alb[y_bot0:y_sw0, xB0:xB1] = np.array([0.44, 0.21, 0.075], dtype=np.float32) * (0.95 + 0.10 * bot_noise[:, xB0:xB1, None])
    rgh[y_bot0:y_sw0, xB0:xB1] = 0.20
    # 3C: Matte Charcoal Scrub Jar
    alb[y_bot0:y_sw0, xC0:xC1] = np.array([0.19, 0.205, 0.225], dtype=np.float32) * (0.95 + 0.10 * bot_noise[:, xC0:xC1, None])
    rgh[y_bot0:y_sw0, xC0:xC1] = 0.52
    # 3D: Warm Sand Matte Ceramic Hand-Soap Bottle
    alb[y_bot0:y_sw0, xD0:xD1] = np.array([0.77, 0.73, 0.66], dtype=np.float32) * (0.96 + 0.08 * bot_noise[:, xD0:xD1, None])
    rgh[y_bot0:y_sw0, xD0:xD1] = 0.46
    # 3E: Speckled Matte Stoneware Toothbrush Tumbler
    sp_e = _tile_noise(panel_h, xE1 - xE0, 128, 32, 2530)
    flecks_e = (sp_e > 0.935).astype(np.float32)
    alb[y_bot0:y_sw0, xE0:xE1] = (
        np.array([0.68, 0.64, 0.58], dtype=np.float32)[None, None, :]
        * (0.95 + 0.08 * bot_noise[:, xE0:xE1, None])
        * (1.0 - 0.45 * flecks_e[:, :, None])
    )
    rgh[y_bot0:y_sw0, xE0:xE1] = 0.54
    hgt[y_bot0:y_sw0, xE0:xE1] = 0.50 + 0.08 * (bot_noise[:, xE0:xE1] - 0.5) - 0.12 * flecks_e

    # Strip 3F: Micro-accent swatches (PIL y: 1884..2048)
    swatches = [
        (0.00, 0.15, (0.14, 0.48, 0.86), 0.26, 0.78),  # Cold Blue anodized
        (0.15, 0.30, (0.86, 0.22, 0.16), 0.26, 0.78),  # Hot Coral-Red anodized
        (0.30, 0.45, (0.21, 0.23, 0.25), 0.68, 0.00),  # Dark Silicone rainhead nubs
        (0.45, 0.60, (0.20, 0.56, 0.58), 0.34, 0.00),  # Toothbrush Teal
        (0.60, 0.75, (0.74, 0.36, 0.23), 0.34, 0.00),  # Toothbrush Terracotta
        (0.75, 0.90, (0.95, 0.96, 0.98), 0.56, 0.00),  # Toothbrush White Bristles
        (0.90, 1.00, (0.13, 0.14, 0.15), 0.36, 0.05),  # Matte Black Pump / Caps
    ]
    for u0, u1, rgb_s, r_s, m_s in swatches:
        xs0, xs1 = int(u0 * S), int(u1 * S)
        alb[y_sw0:S, xs0:xs1] = np.array(rgb_s, dtype=np.float32)
        rgh[y_sw0:S, xs0:xs1] = r_s
        met[y_sw0:S, xs0:xs1] = m_s
        hgt[y_sw0:S, xs0:xs1] = 0.50

    # --- Crisp 2K PIL Typography Labels onto Panels 3A, 3B, 3C, 3D ---
    im_alb = Image.fromarray(np.clip(alb * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    im_rgh = Image.fromarray(np.clip(rgh * 255.0, 0, 255).astype(np.uint8), mode="L")
    im_hgt = Image.fromarray(np.clip(hgt * 255.0, 0, 255).astype(np.uint8), mode="L")
    da = ImageDraw.Draw(im_alb)
    dr = ImageDraw.Draw(im_rgh)
    dh = ImageDraw.Draw(im_hgt)

    f_xl = _load_font(34, bold=True)
    f_lg = _load_font(26, bold=True)
    f_md = _load_font(20, bold=False)
    f_sm = _load_font(17, bold=True)
    f_xs = _load_font(15, bold=False)

    def draw_label_card(
        x0: int, x1: int, y0: int, y1: int,
        bg_col: tuple[int, int, int],
        border_col: tuple[int, int, int],
        accent_col: tuple[int, int, int],
        text_col: tuple[int, int, int],
        brand: str, title1: str, title2: str, sub: str, footer: str,
        label_rgh: int = 165,
    ) -> None:
        # Keep label within central ~52% of circumference (~185 deg) so entire title reads cleanly from front!
        pad_x = int((x1 - x0) * 0.24)
        lx0, lx1 = x0 + pad_x, x1 - pad_x
        da.rectangle([lx0, y0, lx1, y1], fill=bg_col, outline=border_col, width=4)
        da.rectangle([lx0 + 8, y0 + 8, lx1 - 8, y1 - 8], outline=accent_col, width=2)
        da.rectangle([lx0 + 10, y0 + 10, lx1 - 10, y0 + 44], fill=accent_col)
        dr.rectangle([lx0, y0, lx1, y1], fill=label_rgh)
        dh.rectangle([lx0, y0, lx1, y1], fill=142)

        cx = (lx0 + lx1) // 2
        da.text((cx, y0 + 27), brand, fill=bg_col, font=f_sm, anchor="mm")
        da.text((cx, y0 + 112), title1, fill=text_col, font=f_xl, anchor="mm")
        if title2:
            da.text((cx, y0 + 154), title2, fill=text_col, font=f_lg, anchor="mm")
        da.line([(lx0 + 22, y0 + 190), (lx1 - 22, y0 + 190)], fill=accent_col, width=3)
        da.text((cx, y0 + 226), sub, fill=text_col, font=f_md, anchor="mm")
        da.text((cx, y1 - 32), footer, fill=accent_col, font=f_xs, anchor="mm")

    # 3A: Sage Shampoo label (centered horizontally in panel -> front +X face of cylinder!)
    draw_label_card(
        xA0, xA1, y_bot0 + 180, y_sw0 - 150,
        bg_col=(240, 236, 224), border_col=(62, 82, 70), accent_col=(74, 108, 88),
        text_col=(36, 46, 40),
        brand="SOLARIS BOTANICALS", title1="SHAMPOO", title2="LOW-FOAM",
        sub="GREYWATER SAFE · 0.38g", footer="ARES HAB-H2 · 350 mL",
    )

    # 3B: Amber Body Wash label
    draw_label_card(
        xB0, xB1, y_bot0 + 180, y_sw0 - 150,
        bg_col=(34, 32, 30), border_col=(204, 152, 92), accent_col=(204, 148, 86),
        text_col=(238, 232, 220),
        brand="MARS HAB CARE", title1="BODY WASH", title2="CEDAR + CLAY",
        sub="BALANCED pH · CLOSED LOOP", footer="BATCH SOL-412 · 300 mL",
    )

    # 3C: Charcoal Scrub Jar (shorter wider wrap label!)
    draw_label_card(
        xC0, xC1, y_bot0 + 250, y_sw0 - 210,
        bg_col=(232, 226, 214), border_col=(182, 96, 62), accent_col=(182, 96, 62),
        text_col=(30, 32, 36),
        brand="BASALT MINERAL", title1="SCRUB", title2="EXFOLIATING",
        sub="FINE VOLCANIC SILT", footer="NET WT 200 g",
    )

    # 3D: Vanity Sand Hand-Soap label
    draw_label_card(
        xD0, xD1, y_bot0 + 190, y_sw0 - 160,
        bg_col=(246, 243, 236), border_col=(72, 80, 88), accent_col=(58, 72, 84),
        text_col=(34, 40, 46),
        brand="HAB HYGIENE", title1="HAND SOAP", title2="GENTLE FOAM",
        sub="EUCALYPTUS + OAT", footer="REFILLABLE · 250 mL",
    )

    # 3E: Subtle warm rim glaze band at top of tumbler
    da.rectangle([xE0, y_bot0, xE1, y_bot0 + 68], fill=(214, 206, 194))

    alb_final = np.asarray(im_alb, dtype=np.float32) / 255.0
    rgh_final = np.asarray(im_rgh, dtype=np.float32) / 255.0
    hgt_final = np.asarray(im_hgt, dtype=np.float32) / 255.0
    nrm = _height_to_normal_gl(hgt_final, strength=2.1)
    orm = np.stack((ao, rgh_final, met), axis=-1)
    return (
        _save_jpg(np.clip(alb_final, 0.02, 0.99), os.path.join(tex_dir, "hyg_waffle_atlas_alb.jpg"), quality=90),
        _save_png(orm, os.path.join(tex_dir, "hyg_waffle_atlas_orm.png"), max_dim=512),
        _save_png(nrm, os.path.join(tex_dir, "hyg_waffle_atlas_nrm.png"), max_dim=1024),
    )


def synth_led_accent(tex_dir: str) -> str:
    """
    6. 512x256 Emissive Texture for Mat_Hyg_LED_Accent:
       - Left half  u:[0.00..0.50]: Warm 3800K frosted vanity/under-cabinet LED diffuser
       - Right half u:[0.50..1.00]: Crisp emerald-green "VAC READY" status LED strip
    """
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (255, 242, 218))
    d = ImageDraw.Draw(im)

    # Left half: soft warm-white frosted diffuser with gentle edge vignette
    arr = np.asarray(im, dtype=np.float32) / 255.0
    vy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    frost = 0.92 + 0.08 * (1.0 - vy * vy)
    arr[:, :W // 2, 0] = 1.00 * frost
    arr[:, :W // 2, 1] = 0.94 * frost
    arr[:, :W // 2, 2] = 0.84 * frost

    # Right half: dark glass bezel + crisp glowing green VAC READY indicator
    arr[:, W // 2:, 0] = 0.04
    arr[:, W // 2:, 1] = 0.14
    arr[:, W // 2:, 2] = 0.08
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([W // 2 + 16, 44, W - 16, H - 44], radius=18, fill=(22, 110, 56), outline=(72, 248, 136), width=5)
    d.ellipse([W // 2 + 34, H // 2 - 20, W // 2 + 74, H // 2 + 20], fill=(110, 255, 160))
    f_led = _load_font(28, bold=True)
    d.text((W // 2 + 158, H // 2), "VAC READY", fill=(150, 255, 185), font=f_led, anchor="mm")

    out_path = os.path.join(tex_dir, "hyg_led_accent_emissive.png")
    im.save(out_path, "PNG", optimize=True, compress_level=9)
    return out_path


def ensure_all_textures(tex_dir: str, force: bool = False) -> dict:
    pbr_specs = {
        "porcelain": ("hyg_porcelain", synth_porcelain_white),
        "titanium": ("hyg_titanium", synth_brushed_titanium),
        "slate": ("hyg_slate", synth_cabinet_slate),
        "corian": ("hyg_corian", synth_corian_terrazzo),
        "waffle": ("hyg_waffle_atlas", synth_waffle_and_props_atlas_2k),
    }
    out: dict = {}
    for key, (pfx, fn) in pbr_specs.items():
        paths = (
            os.path.join(tex_dir, f"{pfx}_alb.jpg"),
            os.path.join(tex_dir, f"{pfx}_orm.png"),
            os.path.join(tex_dir, f"{pfx}_nrm.png"),
        )
        if not force and all(os.path.exists(p) for p in paths):
            out[key] = paths
        else:
            print(f"[HygTex] Synthesizing {key}...")
            out[key] = fn(tex_dir)

    led_path = os.path.join(tex_dir, "hyg_led_accent_emissive.png")
    if force or not os.path.exists(led_path):
        print("[HygTex] Synthesizing led_accent...")
        led_path = synth_led_accent(tex_dir)
    out["led"] = led_path
    return out


# ===========================================================================
# PART 2: BLENDER 5.3.1 PACKED PBR MATERIALS (EXACTLY 6 MATERIALS)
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
    name: str,
    paths: tuple[str, str, str],
    nrm_str: float = 0.85,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.06,
    sheen_weight: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_packed(paths[0], "sRGB")
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = _load_packed(paths[1], "Non-Color")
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
    t_nrm.image = _load_packed(paths[2], "Non-Color")
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = nrm_str
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if sheen_weight > 0.0 and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen_weight
        bsdf.inputs["Sheen Roughness"].default_value = 0.55
    return mat


def make_led_mat(name: str, emissive_path: str, strength: float = 2.4) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_em = nt.nodes.new("ShaderNodeTexImage")
    t_em.image = _load_packed(emissive_path, "sRGB")
    nt.links.new(t_em.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


# Material slot indices (shared across all meshes so material order is uniform)
M_PORCELAIN = 0
M_TITANIUM = 1
M_SLATE = 2
M_CORIAN = 3
M_WAFFLE = 4
M_LED = 5


# ===========================================================================
# PART 3: PURE BMESH GEOMETRY PRIMITIVES (CLEAN UVs, ZERO Z-FIGHTING)
# ===========================================================================
def _set_uv_rect(bm: bmesh.types.BMesh, faces, u0: float, u1: float, v0: float, v1: float) -> None:
    uv = bm.loops.layers.uv.verify()
    uc = 0.5 * (u0 + u1)
    vc = 0.5 * (v0 + v1)
    for f in faces:
        for lp in f.loops:
            lp[uv].uv = (uc, vc)


def _assign_box_uvs(bm: bmesh.types.BMesh, faces, uv_scale: float = 1.6, uv_rect: tuple[float, float, float, float] | None = None) -> None:
    uv = bm.loops.layers.uv.verify()
    if uv_rect is not None:
        u0, u1, v0, v1 = uv_rect
        _set_uv_rect(bm, faces, u0, u1, v0, v1)
        return
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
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
    bevel: float = 0.005,
    segs: int = 2,
    uv_scale: float = 1.6,
    smooth: bool = True,
    uv_rect: tuple[float, float, float, float] | None = None,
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
    _assign_box_uvs(bm, faces, uv_scale=uv_scale, uv_rect=uv_rect)
    bmesh.ops.transform(bm, matrix=xf, verts=all_v)


def add_uv_quad_box(
    bm: bmesh.types.BMesh,
    size_g: tuple[float, float, float],
    mat_idx: int,
    xf: Matrix,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
) -> None:
    """Bevel-free clean box where the +X face maps cleanly across [u0..u1] x [v0..v1] (great for LED badges!)."""
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sz, sy, 1.0)), verts=verts)
    faces = list({f for v in verts for f in v.link_faces if f.is_valid})
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
        if f.normal.x > 0.8:
            # Facing +X toward room: screen LEFT = -Y_blender (+Z_godot), screen RIGHT = +Y_blender (-Z_godot)
            # So increasing c.y maps u0 -> u1 left-to-right cleanly!
            for lp in f.loops:
                c = lp.vert.co
                tu = (0.5 + c.y / max(sz, 1e-6))
                tv = (0.5 + c.z / max(sy, 1e-6))
                lp[uv].uv = (u0 + tu * (u1 - u0), v0 + tv * (v1 - v0))
        else:
            for lp in f.loops:
                lp[uv].uv = (u0 + 0.05 * (u1 - u0), v0 + 0.5 * (v1 - v0))
    bmesh.ops.transform(bm, matrix=xf, verts=verts)


def add_cylinder_bm(
    bm: bmesh.types.BMesh,
    r1: float,
    r2: float,
    length: float,
    mat_idx: int,
    xf: Matrix,
    segs: int = 16,
    uv_scale: float = 3.5,
    uv_rect: tuple[float, float, float, float] | None = None,
    cap_ends: bool = True,
) -> None:
    """Cylinder aligned along Blender Z (= Godot Y) before xf."""
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=length
    )
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces if f.is_valid})
    uv = bm.loops.layers.uv.verify()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = abs(f.normal.z) < 0.72
        if uv_rect is not None:
            u0, u1, v0, v1 = uv_rect
            for lp in f.loops:
                lp[uv].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
        else:
            for lp in f.loops:
                c = lp.vert.co
                ang = math.atan2(c.y, c.x) / math.tau + 0.5
                lp[uv].uv = (c.z * uv_scale, ang * max(r1, r2) * math.tau * uv_scale)
    bmesh.ops.transform(bm, matrix=xf, verts=verts)


def add_knurled_dial_bm(
    bm: bmesh.types.BMesh,
    radius: float,
    depth: float,
    mat_idx: int,
    xf: Matrix,
    flutes: int = 20,
    amp: float = 0.0014,
) -> None:
    """Precision machined knurled cylinder along local Blender Z (= Godot Y), ready to orient along +X."""
    n = flutes * 2
    ring_bot = []
    ring_top = []
    hz = depth * 0.5
    for i in range(n):
        ang = i * math.tau / n
        r = radius + (amp if (i % 2 == 0) else -amp)
        ring_bot.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, -hz)))
        ring_top.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, +hz)))
    # Beveled front cap ring
    ring_cap = [
        bm.verts.new((math.cos(i * math.tau / n) * (radius - 0.003), math.sin(i * math.tau / n) * (radius - 0.003), hz + 0.0025))
        for i in range(n)
    ]
    c_top = bm.verts.new((0.0, 0.0, hz + 0.0025))
    c_bot = bm.verts.new((0.0, 0.0, -hz))

    uv = bm.loops.layers.uv.verify()
    new_verts = ring_bot + ring_top + ring_cap + [c_top, c_bot]
    new_faces = []
    for i in range(n):
        j = (i + 1) % n
        f1 = bm.faces.new((ring_bot[i], ring_bot[j], ring_top[j], ring_top[i]))
        f1.smooth = False  # Crisp machined knurl facets!
        f2 = bm.faces.new((ring_top[i], ring_top[j], ring_cap[j], ring_cap[i]))
        f2.smooth = True
        f3 = bm.faces.new((ring_cap[i], ring_cap[j], c_top))
        f3.smooth = False
        f4 = bm.faces.new((ring_bot[j], ring_bot[i], c_bot))
        f4.smooth = False
        new_faces.extend((f1, f2, f3, f4))
    for f in new_faces:
        f.material_index = mat_idx
        for lp in f.loops:
            c = lp.vert.co
            lp[uv].uv = (c.z * 8.0, math.atan2(c.y, c.x) * 0.5)
    bmesh.ops.transform(bm, matrix=xf, verts=new_verts)


def add_lathe_profile(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    xf: Matrix,
    u_range: tuple[float, float] = (0.0, 1.0),
    v_range: tuple[float, float] = (0.0, 1.0),
    close_bottom: bool = False,
    close_top: bool = False,
    front_plus_x: bool = True,
) -> None:
    """
    Revolves (radius, godot_y) around Godot Y (= Blender Z).
    If front_plus_x=True, theta=0 (+X face) maps to the horizontal CENTER of u_range
    so bottle labels centered in the UV panel face directly toward +X!
    """
    uv = bm.loops.layers.uv.verify()
    rings = []
    # Compute cumulative arc length for distortion-free V
    arc = [0.0]
    for k in range(1, len(profile_ry)):
        dr = profile_ry[k][0] - profile_ry[k - 1][0]
        dy = profile_ry[k][1] - profile_ry[k - 1][1]
        arc.append(arc[-1] + math.hypot(dr, dy))
    total_arc = max(arc[-1], 1e-6)

    for r, gy in profile_ry:
        ring = []
        for i in range(segs):
            # theta = 0 at +X, going CCW in Blender XY (which is Godot +X -> -Z -> -X -> +Z)
            theta = i * math.tau / segs
            ring.append(bm.verts.new((math.cos(theta) * r, math.sin(theta) * r, gy)))
        rings.append(ring)

    u0, u1 = u_range
    v0, v1 = v_range
    all_v = [v for r in rings for v in r]
    faces = []

    for k in range(len(rings) - 1):
        vk0 = v0 + (arc[k] / total_arc) * (v1 - v0)
        vk1 = v0 + (arc[k + 1] / total_arc) * (v1 - v0)
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = mat_idx
            f.smooth = True
            # Map angle so theta=0 (+X) sits at u = 0.5*(u0+u1) and reads left-to-right from +X!
            # From +X looking toward -X: left is +Z (Blender -Y, theta=-pi/2), right is -Z (Blender +Y, theta=+pi/2).
            # So increasing theta moves left -> right across the front!
            a_i = ((i / segs) + 0.5) % 1.0 if front_plus_x else (i / segs)
            a_j = ((i + 1) / segs + 0.5) % 1.0 if front_plus_x else ((i + 1) / segs)
            if a_j < a_i:
                a_j = 1.0
            ui = u0 + a_i * (u1 - u0)
            uj = u0 + a_j * (u1 - u0)
            uvs = [(ui, vk0), (uj, vk0), (uj, vk1), (ui, vk1)]
            for lp, uv_pt in zip(f.loops, uvs):
                lp[uv].uv = uv_pt
            faces.append(f)

    if close_bottom and profile_ry[0][0] > 1e-5:
        cb = bm.verts.new((0.0, 0.0, profile_ry[0][1]))
        all_v.append(cb)
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((rings[0][j], rings[0][i], cb))
            f.material_index = mat_idx
            f.smooth = False
            for lp in f.loops:
                lp[uv].uv = (u0 + 0.05 * (u1 - u0), v0 + 0.05 * (v1 - v0))
    if close_top and profile_ry[-1][0] > 1e-5:
        ct = bm.verts.new((0.0, 0.0, profile_ry[-1][1]))
        all_v.append(ct)
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((rings[-1][i], rings[-1][j], ct))
            f.material_index = mat_idx
            f.smooth = False
            for lp in f.loops:
                lp[uv].uv = (u0 + 0.05 * (u1 - u0), v1 - 0.05 * (v1 - v0))

    bmesh.ops.transform(bm, matrix=xf, verts=all_v)


def add_tube_sweep(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radii: float | list[float],
    segs: int,
    mat_idx: int,
    cap_start: bool = True,
    cap_end: bool = True,
    uv_scale: float = 5.0,
    uv_rect: tuple[float, float, float, float] | None = None,
) -> None:
    """Parallel-transport smooth circular tube swept through 3D Godot points."""
    pts = [gvec(*p) for p in pts_g]
    n_pts = len(pts)
    if isinstance(radii, (int, float)):
        r_list = [float(radii)] * n_pts
    else:
        r_list = [float(r) for r in radii]

    # Parallel transport frames for zero-twist smooth sweeping
    tangents = []
    for i in range(n_pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n_pts - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-8:
            t = Vector((0, 0, 1))
        else:
            t.normalize()
        tangents.append(t)

    up_ref = Vector((0, 1, 0)) if abs(tangents[0].y) < 0.9 else Vector((1, 0, 0))
    nrm = (up_ref - tangents[0] * up_ref.dot(tangents[0])).normalized()
    frames = [(nrm, tangents[0].cross(nrm).normalized())]
    for i in range(1, n_pts):
        t0, t1 = tangents[i - 1], tangents[i]
        axis = t0.cross(t1)
        if axis.length > 1e-6:
            ang = math.acos(max(-1.0, min(1.0, t0.dot(t1))))
            q = Matrix.Rotation(ang, 3, axis.normalized())
            nrm = (q @ nrm).normalized()
        nrm = (nrm - t1 * nrm.dot(t1)).normalized()
        frames.append((nrm, t1.cross(nrm).normalized()))

    uv = bm.loops.layers.uv.verify()
    rings = []
    arc = [0.0]
    for i in range(1, n_pts):
        arc.append(arc[-1] + (pts[i] - pts[i - 1]).length)

    for i in range(n_pts):
        p = pts[i]
        r = r_list[i]
        u_ax, v_ax = frames[i]
        ring = []
        for s in range(segs):
            a = s * math.tau / segs
            co = p + (u_ax * math.cos(a) + v_ax * math.sin(a)) * r
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True
            if uv_rect is not None:
                u0, u1, v0, v1 = uv_rect
                for lp in f.loops:
                    lp[uv].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
            else:
                v_a = arc[i] * uv_scale
                v_b = arc[i + 1] * uv_scale
                u_a = (s / segs) * r_list[i] * math.tau * uv_scale
                u_b = ((s + 1) / segs) * r_list[i] * math.tau * uv_scale
                for lp, pt in zip(f.loops, [(v_a, u_a), (v_a, u_b), (v_b, u_b), (v_b, u_a)]):
                    lp[uv].uv = pt

    if cap_start:
        c0 = bm.verts.new(pts[0])
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[0][sn], rings[0][s], c0))
            f.material_index = mat_idx
            f.smooth = False
            if uv_rect is not None:
                u0, u1, v0, v1 = uv_rect
                for lp in f.loops:
                    lp[uv].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
    if cap_end:
        c1 = bm.verts.new(pts[-1])
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[-1][s], rings[-1][sn], c1))
            f.material_index = mat_idx
            f.smooth = False
            if uv_rect is not None:
                u0, u1, v0, v1 = uv_rect
                for lp in f.loops:
                    lp[uv].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    parent: bpy.types.Object,
    location_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = gvec(*location_g)
    obj.parent = parent
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ===========================================================================
# PART 4: HERO SUB-ASSEMBLY 1 — HeroVanityUnit
#   Footprint: main x:[0.00..0.52], y:[0.00..1.92], z:[-0.62..+0.62]
#   + cantilevered hand-towel bar at z = -0.74, y = 0.96
#   Exact alignment points:
#     - Countertop top: y = 0.855 m
#     - Gooseneck faucet spout tip: (+0.200, 1.040, 0.000)
#     - Mirror frame: y:[1.13..1.91], z:[-0.49..+0.49], open 0.92x0.72 window
#       framing PlanarMirrorScript at x = +0.032
# ===========================================================================
def _ray_rect_intersect(cx: float, cz: float, dx: float, dz: float, x0: float, x1: float, z0: float, z1: float) -> tuple[float, float]:
    """Intersection of ray (cx, cz) + t*(dx, dz) (t > 0) with axis-aligned rectangle [x0..x1] x [z0..z1]."""
    ts = []
    if dx > 1e-8:
        ts.append((x1 - cx) / dx)
    elif dx < -1e-8:
        ts.append((x0 - cx) / dx)
    if dz > 1e-8:
        ts.append((z1 - cz) / dz)
    elif dz < -1e-8:
        ts.append((z0 - cz) / dz)
    t = min(val for val in ts if val > 0.0)
    return (cx + dx * t, cz + dz * t)


def _build_countertop_and_hollow_basin(bm: bmesh.types.BMesh) -> None:
    """
    Sculpted solid-surface Corian/terrazzo countertop (y_top = 0.855 m) with a
    100% manifold radial cutout bridged directly to a GENUINELY HOLLOWED oval
    recessed porcelain washbasin (curved bowl down to y = 0.722 m), brushed-steel
    slotted drain & overflow ring, plus raised backsplash lip along x = 0.
    """
    uv = bm.loops.layers.uv.verify()
    cx, cz = 0.275, 0.000
    rx_h, rz_h = 0.162, 0.252  # Inner oval aperture: x in [0.113..0.437], z in [-0.252..+0.252]
    x0, x1 = 0.000, 0.515
    z0, z1 = -0.600, +0.600
    y_top = 0.855
    y_bot = 0.830
    n_seg = 32

    # 1. Corian Countertop slab with genuine oval aperture (ZERO coplanar overlap!)
    r_inner_lip = []   # Slightly chamfered inner dip into basin
    r_inner_top = []   # Top inner edge of oval cutout
    r_outer_top = []   # Outer top chamfer start
    r_outer_edge = []  # Outer rounded vertical edge top
    r_outer_bot = []   # Outer bottom edge
    r_inner_bot = []   # Underside inner edge meeting basin rim

    for i in range(n_seg):
        a = i * math.tau / n_seg
        ca, sa = math.cos(a), math.sin(a)
        ix = cx + rx_h * ca
        iz = cz + rz_h * sa
        ox, oz = _ray_rect_intersect(cx, cz, ca, sa, x0, x1, z0, z1)
        # Subtle corner rounding on front outer corners (keep back x=0 flush on wet wall!)
        if ox > x1 - 0.02 and abs(oz) > abs(z1) - 0.02:
            ox -= 0.004
            oz -= math.copysign(0.004, oz)

        # Inset 3 mm from outer edge for crisp top bevel
        bx = ox - (0.004 if ox > 0.01 else 0.0)
        bz = oz - math.copysign(0.004, oz) if abs(oz) > 0.58 else oz

        r_inner_lip.append(bm.verts.new(gvec(ix, y_top - 0.006, iz)))
        r_inner_top.append(bm.verts.new(gvec(cx + (rx_h + 0.005) * ca, y_top, cz + (rz_h + 0.005) * sa)))
        r_outer_top.append(bm.verts.new(gvec(bx, y_top, bz)))
        r_outer_edge.append(bm.verts.new(gvec(ox, y_top - 0.004, oz)))
        r_outer_bot.append(bm.verts.new(gvec(ox, y_bot, oz)))
        r_inner_bot.append(bm.verts.new(gvec(ix, y_bot, iz)))

    def bridge_corian(ra, rb, smooth_f: bool = False):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            f.material_index = M_CORIAN
            f.smooth = smooth_f
            for lp in f.loops:
                gx, gy, gz = b2g(lp.vert.co)
                lp[uv].uv = (gz * 1.45, gx * 1.45 + gy * 0.6)

    bridge_corian(r_inner_lip, r_inner_top, True)
    bridge_corian(r_inner_top, r_outer_top, False)
    bridge_corian(r_outer_top, r_outer_edge, True)
    bridge_corian(r_outer_edge, r_outer_bot, False)
    bridge_corian(r_outer_bot, r_inner_bot, False)
    bridge_corian(r_inner_bot, r_inner_lip, True)

    # Raised backsplash lip flush against wet wall x in [0.000..0.022], y in [0.855..0.955]
    add_bevel_box(
        bm, (0.022, 0.102, 1.200), M_CORIAN,
        gmat_trs(0.011, 0.905, 0.000), bevel=0.003, segs=2, uv_scale=1.5,
    )

    # 2. GENUINELY HOLLOWED Recessed Oval Ceramic Washbasin (Mat_Hyg_Porcelain_White)
    # Closed double-walled ceramic bowl (inner glossy bowl -> undermount lip -> outer shell bottom)
    # so bmesh.ops.recalc_face_normals ALWAYS locks interior bowl normals strictly INWARD/UPWARD!
    basin_profile = [
        # Outer under-counter bowl underside (hidden inside hollow cabinet well y:0.71..0.85)
        (0.180, 0.118, 0.708, -0.030),
        (0.760, 0.760, 0.745, -0.018),
        (1.035, 1.035, 0.822, -0.002),
        (1.030, 1.030, 0.852, 0.000),   # Outer upper rim tucked cleanly beneath Corian overhang
        # Inner glazed ceramic washbasin wall curving smoothly down to sump floor (y = 0.722!)
        (0.996, 0.996, 0.850, 0.000),   # Visible glazed ceramic rim collar
        (0.985, 0.985, 0.840, -0.002),
        (0.948, 0.948, 0.818, -0.006),
        (0.875, 0.875, 0.788, -0.012),
        (0.745, 0.745, 0.758, -0.019),
        (0.560, 0.545, 0.735, -0.025),
        (0.340, 0.295, 0.724, -0.029),
        (0.180, 0.118, 0.721, -0.030),  # Sump perimeter around drain collar (x ≈ 0.245)
    ]
    b_rings = []
    for sx_f, sz_f, by, dx_s in basin_profile:
        ring = []
        for i in range(n_seg):
            a = i * math.tau / n_seg
            px = cx + dx_s + rx_h * sx_f * math.cos(a)
            pz = cz + rz_h * sz_f * math.sin(a)
            ring.append(bm.verts.new(gvec(px, by, pz)))
        b_rings.append(ring)

    # Cap bottom exterior of closed ceramic bowl & recessed dark drain throat on interior
    v_ext_c = bm.verts.new(gvec(cx - 0.030, 0.706, cz))
    v_drain_c = bm.verts.new(gvec(cx - 0.030, 0.717, cz))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f_ext = bm.faces.new((b_rings[0][j], b_rings[0][i], v_ext_c))
        f_ext.material_index = M_PORCELAIN
        f_ext.smooth = True
        for lp in f_ext.loops:
            lp[uv].uv = (0.5, 0.5)
    for k in range(len(b_rings) - 1):
        ra, rb = b_rings[k], b_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            f.material_index = M_PORCELAIN
            f.smooth = True
            for lp in f.loops:
                gx, gy, gz = b2g(lp.vert.co)
                lp[uv].uv = (gz * 2.2, gx * 2.2 + gy * 1.5)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f = bm.faces.new((b_rings[-1][i], b_rings[-1][j], v_drain_c))
        f.material_index = M_SLATE  # Dark inner drain throat beneath chrome strainer!
        f.smooth = False
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)

    # 3. Brushed-Steel Slotted Drain Strainer seated flush at (0.245, 0.722, 0.000)
    drain_x = cx - 0.030  # 0.245 m
    # Outer beveled chrome ring (hollow annular washer built from 16 segments)
    n_d = 16
    r_do, r_di = 0.029, 0.019
    d_out_t, d_in_t, d_in_b = [], [], []
    for i in range(n_d):
        a = i * math.tau / n_d
        ca, sa = math.cos(a), math.sin(a)
        d_out_t.append(bm.verts.new(gvec(drain_x + r_do * ca, 0.7225, r_do * sa)))
        d_in_t.append(bm.verts.new(gvec(drain_x + r_di * ca, 0.7235, r_di * sa)))
        d_in_b.append(bm.verts.new(gvec(drain_x + r_di * ca, 0.7180, r_di * sa)))
    for i in range(n_d):
        j = (i + 1) % n_d
        for quad in ((d_out_t[i], d_in_t[i], d_in_t[j], d_out_t[j]), (d_in_t[i], d_in_b[i], d_in_b[j], d_in_t[j])):
            f = bm.faces.new(quad)
            f.material_index = M_TITANIUM
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (lp.vert.co.x * 10.0, lp.vert.co.y * 10.0)
    # Raised pop-up / slotted chrome cap slightly above dark throat gap
    add_cylinder_bm(bm, 0.0155, 0.0165, 0.0045, M_TITANIUM, gmat_trs(drain_x, 0.7255, 0.000), segs=14)
    # Cross-bar spider vanes inside drain slot
    for ang_deg in (0.0, 60.0, 120.0):
        add_bevel_box(bm, (0.038, 0.0025, 0.003), M_TITANIUM, gmat_trs(drain_x, 0.7215, 0.000, ry_deg=ang_deg), bevel=0.0)

    # 4. Brushed-Steel Overflow Ring on back-upper basin wall (x=0.125, y=0.818, z=0.000, facing +X)
    ov_x, ov_y = 0.124, 0.818
    # Recessed dark overflow hole
    add_cylinder_bm(bm, 0.0095, 0.0095, 0.006, M_SLATE, gmat_trs(ov_x - 0.001, ov_y, 0.000, rz_deg=90.0), segs=12)
    # Outer metallic overflow bezel ring (torus-like ring via sweep)
    ov_pts = [
        (ov_x + 0.0025, ov_y + 0.0115 * math.sin(i * math.tau / 12), 0.0115 * math.cos(i * math.tau / 12))
        for i in range(13)
    ]
    add_tube_sweep(bm, ov_pts, 0.0026, segs=6, mat_idx=M_TITANIUM, cap_start=False, cap_end=False)


def _build_gooseneck_faucet(bm: bmesh.types.BMesh) -> None:
    """
    High-craft curved tubular gooseneck mixer faucet:
      - Mounted on Corian deck behind basin at (0.068, 0.855, 0.000)
      - Smooth curved gooseneck arc terminating at EXACT spout tip (+0.200, 1.040, 0.000)
      - Swivel aerator nozzle + ergonomic side single-lever temperature handle
    """
    # Base escutcheon ring & dark base gasket
    add_cylinder_bm(bm, 0.025, 0.023, 0.004, M_SLATE, gmat_trs(0.068, 0.857, 0.000), segs=14)
    add_cylinder_bm(bm, 0.024, 0.020, 0.012, M_TITANIUM, gmat_trs(0.068, 0.865, 0.000), segs=14)
    # Vertical cylindrical mixer cartridge housing
    add_cylinder_bm(bm, 0.019, 0.018, 0.092, M_TITANIUM, gmat_trs(0.068, 0.916, 0.000), segs=14)
    add_cylinder_bm(bm, 0.018, 0.013, 0.014, M_TITANIUM, gmat_trs(0.068, 0.968, 0.000), segs=14)

    # Ergonomic side single-lever temperature handle on +Z side (y = 0.922)
    add_cylinder_bm(bm, 0.0125, 0.0125, 0.024, M_TITANIUM, gmat_trs(0.068, 0.922, 0.022, rx_deg=90.0), segs=10)
    # Subtle hot/cold indicator collar ring at lever root
    add_cylinder_bm(
        bm, 0.0132, 0.0132, 0.003, M_WAFFLE,
        gmat_trs(0.068, 0.922, 0.019, rx_deg=90.0), segs=10, uv_rect=(0.17, 0.28, 0.01, 0.06),
    )
    # Sleek tapered ergonomic lever paddle sweeping upward-outward along +Z / +Y
    lever_pts = [
        (0.068, 0.922, 0.032),
        (0.072, 0.938, 0.055),
        (0.078, 0.958, 0.082),
        (0.082, 0.972, 0.104),
    ]
    add_tube_sweep(bm, lever_pts, [0.0068, 0.0058, 0.0050, 0.0040], segs=8, mat_idx=M_TITANIUM)

    # Continuous graceful tubular gooseneck sweep:
    # Vertical rise from (0.068, 0.970, 0) -> semicircular arch radius R=0.066 centered at (0.134, 1.058, 0)
    # -> apex at (0.134, 1.124, 0) -> vertical drop straight to spout aerator top (0.200, 1.055, 0)
    arc_cx, arc_cy, arc_r = 0.134, 1.058, 0.066  # 0.134 - 0.066 = 0.068, 0.134 + 0.066 = 0.200!
    pts = [
        (0.068, 0.968, 0.000),
        (0.068, 1.020, 0.000),
    ]
    n_arc = 12
    for i in range(n_arc + 1):
        ang = math.pi * (1.0 - i / n_arc)  # pi (-X) -> pi/2 (+Y apex) -> 0 (+X)
        px = arc_cx + arc_r * math.cos(ang)
        py = arc_cy + arc_r * math.sin(ang)
        pts.append((px, py, 0.000))
    pts.append((0.200, 1.050, 0.000))
    add_tube_sweep(bm, pts, 0.0110, segs=12, mat_idx=M_TITANIUM, cap_start=False, cap_end=True)

    # Swivel aerator nozzle collar terminating at EXACT y = 1.040 m, x = +0.200, z = 0.000!
    add_cylinder_bm(bm, 0.0132, 0.0120, 0.014, M_TITANIUM, gmat_trs(0.200, 1.047, 0.000), segs=12)
    # Recessed dark aerator mesh disk flush at exact y = 1.040 m
    add_cylinder_bm(bm, 0.0102, 0.0102, 0.002, M_SLATE, gmat_trs(0.200, 1.041, 0.000), segs=10)


def _build_vanity_mirror_and_ledges(bm: bmesh.types.BMesh) -> None:
    """
    Architectural beveled anodized-aluminum mirror surround frame:
      - Outer envelope: y in [1.13..1.91], z in [-0.49..+0.49]
      - Exact open interior aperture: 0.92 x 0.72 (y:[1.16..1.88], z:[-0.46..+0.46])
        leaving PlanarMirrorScript completely unobstructed at x = +0.032!
      - Vertical side frosted-diffuser LED vanity light bars (Mat_Hyg_LED_Accent)
      - Sleek cantilevered twin toiletry ledges underneath (clear of gooseneck faucet!)
    """
    # Recessed dark backing plate strictly behind x = 0.032 (x in [0.000..0.022])
    add_bevel_box(bm, (0.022, 0.774, 0.974), M_SLATE, gmat_trs(0.011, 1.520, 0.000), bevel=0.0)

    # Perimeter outer charcoal-slate frame rails (y:[1.13..1.91], z:[-0.49..+0.49], open y:[1.16..1.88], z:[-0.46..+0.46])
    add_bevel_box(bm, (0.044, 0.030, 0.980), M_SLATE, gmat_trs(0.022, 1.895, 0.000), bevel=0.003, segs=1)
    add_bevel_box(bm, (0.044, 0.030, 0.980), M_SLATE, gmat_trs(0.022, 1.145, 0.000), bevel=0.003, segs=1)
    add_bevel_box(bm, (0.044, 0.720, 0.030), M_SLATE, gmat_trs(0.022, 1.520, -0.475), bevel=0.003, segs=1)
    add_bevel_box(bm, (0.044, 0.720, 0.030), M_SLATE, gmat_trs(0.022, 1.520, +0.475), bevel=0.003, segs=1)

    # Forward-projecting chamfered brushed-titanium architectural trim bezel framing the mirror opening
    add_bevel_box(bm, (0.018, 0.016, 0.968), M_TITANIUM, gmat_trs(0.042, 1.888, 0.000), bevel=0.0025, segs=1)
    add_bevel_box(bm, (0.018, 0.016, 0.968), M_TITANIUM, gmat_trs(0.042, 1.152, 0.000), bevel=0.0025, segs=1)
    add_bevel_box(bm, (0.018, 0.720, 0.016), M_TITANIUM, gmat_trs(0.042, 1.520, -0.468), bevel=0.0025, segs=1)
    add_bevel_box(bm, (0.018, 0.720, 0.016), M_TITANIUM, gmat_trs(0.042, 1.520, +0.468), bevel=0.0025, segs=1)

    # Integrated vertical side frosted-diffuser LED vanity light bars (left half of LED texture: warm 3800K white!)
    for sz in (-0.484, +0.484):
        add_uv_quad_box(
            bm, (0.014, 0.708, 0.016), M_LED,
            gmat_trs(0.044, 1.520, sz), u0=0.04, u1=0.46, v0=0.08, v1=0.92,
        )
        for ey in (1.162, 1.878):
            add_bevel_box(bm, (0.018, 0.008, 0.020), M_TITANIUM, gmat_trs(0.044, ey, sz), bevel=0.0)

    # Sleek floating brushed-steel + Corian toiletry ledge assembly under mirror (y = 1.005..1.020)
    add_bevel_box(bm, (0.022, 0.022, 0.940), M_TITANIUM, gmat_trs(0.011, 1.012, 0.000), bevel=0.0)
    for sgn in (-1.0, +1.0):
        zc = sgn * 0.300
        add_bevel_box(bm, (0.118, 0.014, 0.320), M_CORIAN, gmat_trs(0.059, 1.013, zc), bevel=0.0025, segs=1)
        add_bevel_box(bm, (0.104, 0.006, 0.304), M_TITANIUM, gmat_trs(0.052, 1.003, zc), bevel=0.0)
        rail_pts = [
            (0.005, 1.046, zc - 0.148),
            (0.110, 1.046, zc - 0.148),
            (0.114, 1.046, zc - 0.140),
            (0.114, 1.046, zc + 0.140),
            (0.110, 1.046, zc + 0.148),
            (0.005, 1.046, zc + 0.148),
        ]
        add_tube_sweep(bm, rail_pts, 0.0032, segs=6, mat_idx=M_TITANIUM)


def _build_vanity_props_optional(bm: bmesh.types.BMesh) -> None:
    """
    Personal vanity props seated cleanly on the twin floating toiletry ledges (y_base = 1.020):
      - +Z ledge (z = +0.29, x = 0.072): Matte Sand Pump Hand-Soap Dispenser w/ 2K label
      - -Z ledge (z = -0.29, x = 0.072): Genuinely HOLLOW Stoneware Toothbrush Tumbler + 2 Toothbrushes
    """
    # 1. Matte Sand Pump Hand-Soap Dispenser (Panel 3D: u:[0.72..0.92], v:[0.08..0.50])
    soap_prof = [
        (0.028, 0.000),
        (0.032, 0.005),
        (0.032, 0.088),
        (0.029, 0.098),
        (0.016, 0.108),
        (0.014, 0.112),
    ]
    add_lathe_profile(
        bm, soap_prof, segs=14, mat_idx=M_WAFFLE,
        xf=gmat_trs(0.072, 1.020, +0.290),
        u_range=(0.725, 0.915), v_range=(0.085, 0.495), close_bottom=True, close_top=True,
    )
    # Matte black threaded collar + brushed-titanium pump stem & angled dispenser spout
    add_cylinder_bm(bm, 0.0155, 0.0155, 0.018, M_WAFFLE, gmat_trs(0.072, 1.139, +0.290), segs=12, uv_rect=(0.91, 0.99, 0.01, 0.07))
    add_cylinder_bm(bm, 0.0045, 0.0045, 0.018, M_TITANIUM, gmat_trs(0.072, 1.155, +0.290), segs=8)
    add_cylinder_bm(bm, 0.0110, 0.0095, 0.014, M_WAFFLE, gmat_trs(0.072, 1.168, +0.290), segs=10, uv_rect=(0.91, 0.99, 0.01, 0.07))
    spout_pts = [
        (0.072, 1.168, +0.290),
        (0.096, 1.170, +0.290),
        (0.112, 1.165, +0.290),
        (0.118, 1.156, +0.290),
    ]
    add_tube_sweep(bm, spout_pts, [0.0045, 0.0038, 0.0032, 0.0028], segs=6, mat_idx=M_WAFFLE, uv_rect=(0.91, 0.99, 0.01, 0.07))

    # 2. Genuinely HOLLOW Speckled Stoneware Toothbrush Tumbler (Panel 3E: u:[0.92..1.00], v:[0.08..0.50])
    tumbler_prof = [
        (0.027, 0.000),  # Outer foot
        (0.032, 0.008),
        (0.035, 0.062),
        (0.036, 0.094),
        (0.0345, 0.098),  # Rounded rim top
        (0.0315, 0.098),  # Inner rim lip
        (0.0305, 0.092),
        (0.028, 0.016),   # Deep hollow interior wall!
        (0.002, 0.012),   # Interior floor
    ]
    add_lathe_profile(
        bm, tumbler_prof, segs=14, mat_idx=M_WAFFLE,
        xf=gmat_trs(0.072, 1.020, -0.290),
        u_range=(0.925, 0.995), v_range=(0.085, 0.495), close_bottom=True, close_top=True,
    )

    # 3. Two Sculpted Toothbrushes resting naturally inside the hollow tumbler (teal & terracotta!)
    tb_specs = [
        ((0.068, 1.034, -0.302), (0.084, 1.182, -0.266), (0.46, 0.59, 0.01, 0.07)),  # Teal
        ((0.076, 1.034, -0.276), (0.086, 1.176, -0.314), (0.61, 0.74, 0.01, 0.07)),  # Terracotta
    ]
    for p0, p1, h_uv in tb_specs:
        v0 = Vector(p0)
        v1 = Vector(p1)
        d = v1 - v0
        pts = [
            tuple(v0 + d * 0.00),
            tuple(v0 + d * 0.35),
            tuple(v0 + d * 0.62),
            tuple(v0 + d * 0.84),
            tuple(v0 + d * 0.98),
        ]
        add_tube_sweep(bm, pts, [0.0046, 0.0054, 0.0042, 0.0030, 0.0048], segs=6, mat_idx=M_WAFFLE, uv_rect=h_uv)
        head_c = v0 + d * 0.93
        bristle_c = head_c + Vector((0.0055, 0.0, 0.0))
        add_bevel_box(
            bm, (0.008, 0.018, 0.007), M_WAFFLE,
            gmat_trs(bristle_c.x, bristle_c.y, bristle_c.z, rz_deg=-8.0),
            bevel=0.0, uv_rect=(0.76, 0.89, 0.01, 0.07),
        )


def _build_hand_towel_optional(bm: bmesh.types.BMesh) -> None:
    """
    Softly sculpted, multi-pleat draped waffle-cotton hand towel hanging organically
    over the cantilevered towel bar at (x = 0.072, y = 0.960, z = -0.740).
    True thin solidified cloth shell with smooth gravity pleats & bottom hem!
    """
    uv = bm.loops.layers.uv.verify()
    bar_x, bar_y, bar_z = 0.072, 0.960, -0.740
    bar_r = 0.0115  # Clears 0.0085 metal bar cleanly with zero Z-fighting!
    nu = 14  # Across towel width (Z)
    nv = 16  # Along towel drape arc (back hem -> over bar -> front hem)
    thick = 0.0055

    def cloth_point(su: float, sv: float) -> tuple[float, float, float]:
        # su in [-1..+1] width, sv in [0..1] (0=back hem, 0.44=top of bar, 1.0=front hem)
        # Width widens gently as towel relaxes below the bar
        if sv < 0.36:
            # Back hanging panel (y: 0.695 -> 0.960)
            t = sv / 0.36  # 0 at bottom back hem, 1 at bar back tangent
            drop = 1.0 - t
            half_w = 0.102 + 0.016 * (drop ** 1.1)
            pleat = (
                0.0085 * math.sin(su * math.pi * 2.5 + 0.3)
                + 0.0040 * math.cos(su * math.pi * 4.0)
            ) * smoothstep(0.0, 0.65, drop)
            gx = bar_x - bar_r - 0.008 * drop + pleat * 0.7
            gy = bar_y - 0.255 * drop - 0.008 * abs(pleat)
            gz = bar_z + su * half_w
        elif sv <= 0.52:
            # Wrapping smoothly OVER the top of the towel bar!
            t = (sv - 0.36) / 0.16  # 0 (back -X) -> 0.5 (top +Y) -> 1.0 (front +X)
            ang = math.pi * (1.0 - t)
            half_w = 0.102
            gx = bar_x + bar_r * math.cos(ang)
            gy = bar_y + bar_r * math.sin(ang) + 0.002 * math.cos(su * math.pi * 1.5) * math.sin(ang)
            gz = bar_z + su * half_w
        else:
            # Front hanging panel (longer & lushly pleated, y: 0.960 -> 0.635)
            t = (sv - 0.52) / 0.48  # 0 at bar front tangent -> 1 at front bottom hem
            half_w = 0.102 + 0.022 * (t ** 1.05)
            pleat = (
                0.0125 * math.sin(su * math.pi * 2.5 - 0.25)
                + 0.0055 * math.cos(su * math.pi * 4.5 + 0.4)
            ) * smoothstep(0.0, 0.55, t)
            # Soft gravity curve slightly bowing outward then settling vertically
            bow = 0.012 * math.sin(t * math.pi * 0.85)
            gx = bar_x + bar_r + bow + pleat
            gy = bar_y - 0.320 * t - 0.010 * (1.0 - su * su) * t
            gz = bar_z + su * half_w
        return (gx, gy, gz)

    # Build front & back solid cloth skins + stitched closed perimeter rim
    grid_outer = []
    grid_inner = []
    for iv in range(nv + 1):
        sv = iv / nv
        row_o, row_i = [], []
        for iu in range(nu + 1):
            su = -1.0 + 2.0 * (iu / nu)
            p = gvec(*cloth_point(su, sv))
            row_o.append(p)
        grid_outer.append(row_o)

    # Compute smooth per-vertex outward normal to offset inner skin cleanly
    v_out = []
    v_in = []
    for iv in range(nv + 1):
        ro, ri = [], []
        for iu in range(nu + 1):
            p = grid_outer[iv][iu]
            pu = grid_outer[iv][min(nu, iu + 1)] - grid_outer[iv][max(0, iu - 1)]
            pv = grid_outer[min(nv, iv + 1)][iu] - grid_outer[max(0, iv - 1)][iu]
            n = pv.cross(pu)
            if n.length < 1e-8:
                n = Vector((1, 0, 0))
            else:
                n.normalize()
            ro.append(bm.verts.new(p + n * (thick * 0.5)))
            ri.append(bm.verts.new(p - n * (thick * 0.5)))
        v_out.append(ro)
        v_in.append(ri)

    # Map cleanly into Region 1 of 2K atlas: u in [0.02..0.48], v in [0.51..0.98]
    # Note: woven hem stripe is near v=0.53..0.56 -> place sv=1.0 (front hem) at v=0.515!
    def uv_towel(iu: int, iv: int) -> tuple[float, float]:
        u = 0.02 + (iu / nu) * 0.46
        # Symmetric V from top fold (v=0.96) down to hems (v=0.51) so stripe appears on BOTH front & back hems!
        dist_from_fold = abs((iv / nv) - 0.44) / 0.56
        v = 0.96 - dist_from_fold * 0.45
        return (u, v)

    for iv in range(nv):
        for iu in range(nu):
            f1 = bm.faces.new((v_out[iv][iu], v_out[iv][iu + 1], v_out[iv + 1][iu + 1], v_out[iv + 1][iu]))
            f2 = bm.faces.new((v_in[iv][iu], v_in[iv + 1][iu], v_in[iv + 1][iu + 1], v_in[iv][iu + 1]))
            for f, coords in (
                (f1, (uv_towel(iu, iv), uv_towel(iu + 1, iv), uv_towel(iu + 1, iv + 1), uv_towel(iu, iv + 1))),
                (f2, (uv_towel(iu, iv), uv_towel(iu, iv + 1), uv_towel(iu + 1, iv + 1), uv_towel(iu + 1, iv))),
            ):
                f.material_index = M_WAFFLE
                f.smooth = True
                for lp, c_uv in zip(f.loops, coords):
                    lp[uv].uv = c_uv

    # Stitch all 4 cloth edges cleanly (watertight thin woven fabric!)
    for iu in range(nu):
        for r_o, r_i, rev in ((v_out[0], v_in[0], False), (v_out[nv], v_in[nv], True)):
            quad = (r_o[iu], r_i[iu], r_i[iu + 1], r_o[iu + 1]) if not rev else (r_o[iu], r_o[iu + 1], r_i[iu + 1], r_i[iu])
            f = bm.faces.new(quad)
            f.material_index = M_WAFFLE
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (0.25, 0.52)
    for iv in range(nv):
        for col, rev in ((0, True), (nu, False)):
            quad = (
                (v_out[iv][col], v_out[iv + 1][col], v_in[iv + 1][col], v_in[iv][col])
                if not rev
                else (v_out[iv][col], v_in[iv][col], v_in[iv + 1][col], v_out[iv + 1][col])
            )
            f = bm.faces.new(quad)
            f.material_index = M_WAFFLE
            f.smooth = True
            for lp in f.loops:
                lp[uv].uv = (0.04, 0.72)


def build_hero_vanity_unit(materials: list[bpy.types.Material]) -> bpy.types.Object:
    root = bpy.data.objects.new("HeroVanityUnit", None)
    root.location = Vector((0.0, 0.0, 0.0))
    bpy.context.scene.collection.objects.link(root)

    # --- 1. Vanity_Main ---
    bm = bmesh.new()

    # Floating cantilevered charcoal-slate carcass (y in [0.36..0.830], x in [0.00..0.48], z in [-0.57..+0.57])
    # Built WITH A GENUINE OPEN BASIN WELL (z:[-0.27..+0.27], x:[0.08..0.45], y:[0.695..0.830]) so the
    # recessed hollow porcelain oval washbasin drops cleanly inside with ZERO clipping or flat deck blockage!
    # 1. Lower continuous cabinet box below the basin bottom (y:[0.364..0.696])
    add_bevel_box(bm, (0.470, 0.332, 1.140), M_SLATE, gmat_trs(0.235, 0.530, 0.000), bevel=0.004, segs=1)
    # 2. Upper left & right solid cabinet cheeks flanking the recessed oval basin (y:[0.692..0.830])
    add_bevel_box(bm, (0.470, 0.138, 0.295), M_SLATE, gmat_trs(0.235, 0.761, -0.4225), bevel=0.004, segs=1)
    add_bevel_box(bm, (0.470, 0.138, 0.295), M_SLATE, gmat_trs(0.235, 0.761, +0.4225), bevel=0.004, segs=1)
    # 3. Upper rear wall cleat & front apron rail framing the hollow basin pocket (clear of x:[0.10..0.445]!)
    add_bevel_box(bm, (0.092, 0.138, 0.556), M_SLATE, gmat_trs(0.046, 0.761, 0.000), bevel=0.0)
    add_bevel_box(bm, (0.022, 0.138, 0.556), M_SLATE, gmat_trs(0.459, 0.761, 0.000), bevel=0.0)
    # Recessed brushed-titanium horizontal shadow divider strip between upper & lower drawers
    add_bevel_box(bm, (0.020, 0.012, 1.116), M_TITANIUM, gmat_trs(0.474, 0.597, 0.000), bevel=0.0)

    # Twin architectural slatted/fluted drawer fronts (lower y:[0.382..0.584], upper y:[0.610..0.812])
    for dy_c in (0.483, 0.711):
        # Drawer backing slab
        add_bevel_box(bm, (0.018, 0.200, 1.106), M_SLATE, gmat_trs(0.478, dy_c, 0.000), bevel=0.002, segs=1)
        # 18 crisp sculpted vertical architectural flutes across z in [-0.525..+0.525]
        n_flutes = 18
        for fi in range(n_flutes):
            fz = -0.522 + fi * (1.044 / (n_flutes - 1))
            add_bevel_box(
                bm, (0.012, 0.172, 0.032), M_SLATE,
                gmat_trs(0.491, dy_c - 0.008, fz), bevel=0.0, smooth=False,
            )
        # Full-width recessed brushed-titanium J-profile lip pull along top edge of each drawer
        add_bevel_box(bm, (0.022, 0.014, 1.102), M_TITANIUM, gmat_trs(0.491, dy_c + 0.092, 0.000), bevel=0.002, segs=1)
        add_bevel_box(bm, (0.008, 0.018, 1.102), M_TITANIUM, gmat_trs(0.501, dy_c + 0.088, 0.000), bevel=0.0)

    # Subtle under-cabinet warm-white LED trim accent (y = 0.358, emissive only, ZERO Light3D!)
    add_bevel_box(bm, (0.026, 0.008, 1.040), M_TITANIUM, gmat_trs(0.320, 0.362, 0.000), bevel=0.0)
    add_uv_quad_box(
        bm, (0.020, 0.007, 1.020), M_LED,
        gmat_trs(0.320, 0.357, 0.000), u0=0.06, u1=0.44, v0=0.12, v1=0.88,
    )

    # Exposed aerospace Mars Greywater P-Trap & Supply Riser (anchors y_min = 0.000 m cleanly!)
    add_cylinder_bm(bm, 0.056, 0.050, 0.014, M_TITANIUM, gmat_trs(0.085, 0.007, 0.000), segs=14)
    add_cylinder_bm(bm, 0.024, 0.024, 0.352, M_TITANIUM, gmat_trs(0.085, 0.188, 0.000), segs=12)
    ptrap_pts = [
        (0.245, 0.370, 0.000),
        (0.245, 0.280, 0.000),
        (0.240, 0.252, 0.000),
        (0.215, 0.242, 0.000),
        (0.185, 0.255, 0.000),
        (0.165, 0.285, 0.000),
        (0.135, 0.295, 0.000),
        (0.085, 0.295, 0.000),
        (0.000, 0.295, 0.000),
    ]
    add_tube_sweep(bm, ptrap_pts, 0.017, segs=10, mat_idx=M_TITANIUM)
    add_cylinder_bm(bm, 0.036, 0.036, 0.008, M_TITANIUM, gmat_trs(0.004, 0.295, 0.000, rz_deg=90.0), segs=12)
    for sz in (-0.082, +0.082):
        add_cylinder_bm(bm, 0.018, 0.018, 0.008, M_TITANIUM, gmat_trs(0.004, 0.240, sz, rz_deg=90.0), segs=10)
        sup_pts = [
            (0.004, 0.240, sz),
            (0.048, 0.240, sz),
            (0.062, 0.260, sz),
            (0.068, 0.365, sz * 0.72),
        ]
        add_tube_sweep(bm, sup_pts, 0.0065, segs=6, mat_idx=M_TITANIUM)

    # Countertop + genuinely hollowed oval ceramic washbasin + drain + overflow + backsplash
    _build_countertop_and_hollow_basin(bm)

    # Curved gooseneck mixer faucet (spout tip exact (+0.200, 1.040, 0.000))
    _build_gooseneck_faucet(bm)

    # Mirror surround frame + side LED bars + floating toiletry ledges
    _build_vanity_mirror_and_ledges(bm)

    # Brushed-steel cantilevered hand-towel bar at z = -0.74, y = 0.96
    bar_x, bar_y, bar_z = 0.072, 0.960, -0.740
    for pz in (bar_z - 0.132, bar_z + 0.132):
        add_cylinder_bm(bm, 0.022, 0.020, 0.008, M_TITANIUM, gmat_trs(0.004, bar_y, pz, rz_deg=90.0), segs=12)
        add_cylinder_bm(bm, 0.0075, 0.0075, bar_x, M_TITANIUM, gmat_trs(bar_x * 0.5, bar_y, pz, rz_deg=90.0), segs=8)
    add_cylinder_bm(bm, 0.0085, 0.0085, 0.316, M_TITANIUM, gmat_trs(bar_x, bar_y, bar_z, rx_deg=90.0), segs=10)

    finalize_mesh_obj("Vanity_Main", bm, materials, root)

    # --- 2. VanityProps_Optional (soap dispenser & hollow toothbrush tumbler w/ 2 toothbrushes) ---
    bm_p = bmesh.new()
    _build_vanity_props_optional(bm_p)
    finalize_mesh_obj("VanityProps_Optional", bm_p, materials, root)

    # --- 3. HandTowel_Optional (sculpted waffle-cotton draped towel) ---
    bm_t = bmesh.new()
    _build_hand_towel_optional(bm_t)
    finalize_mesh_obj("HandTowel_Optional", bm_t, materials, root)

    return root


# ===========================================================================
# PART 5: HERO SUB-ASSEMBLY 2 — HeroShowerUnit
#   Footprint: x:[0.00..1.80], y:[0.00..2.05], z:[-0.82..+0.82]
#   Exact alignment points:
#     - Shower pan deck: y:[0.000..0.025] w/ recessed linear drain at x=0.35
#     - Shower tower column: x:[0.00..0.09], y:[0.22..2.02]
#     - Circular rainhead diffuser center: (+0.350, 1.950, 0.000)
#     - Recessed caddy shelf: z=+0.52, y=1.18 (ShowerProps_Optional)
#     - Robe/towel double peg: (0.04, 1.48, +0.76)
# ===========================================================================
def _build_shower_pan_and_linear_drain(bm: bmesh.types.BMesh) -> None:
    """
    Molded low-profile non-slip ribbed composite shower pan (x:[0.00..1.80], y:[0.00..0.025], z:[-0.82..+0.82])
    with a genuine recessed rectangular cutout around the stainless linear floor drain trench
    at x:[0.295..0.405], z:[-0.52..+0.52] (dead-center under rainhead spray x=0.35!) — ZERO Z-fighting!
    """
    uv = bm.loops.layers.uv.verify()

    # Build the composite pan out of 4 clean non-overlapping mitered deck zones framing the drain opening
    # Drain aperture: dx0=0.292, dx1=0.408, dz0=-0.525, dz1=+0.525
    dx0, dx1 = 0.292, 0.408
    dz0, dz1 = -0.525, +0.525
    px0, px1 = 0.000, 1.800
    pz0, pz1 = -0.820, +0.820

    # Four solid composite slab sections surrounding the recessed drain (flush at y=0.000, top y=0.021)
    # 1. Back strip (wet-wall side): x:[0.000..0.292], z:[-0.820..+0.820]
    add_bevel_box(bm, (dx0 - px0, 0.021, pz1 - pz0), M_CORIAN, gmat_trs(0.5 * (px0 + dx0), 0.0105, 0.0), bevel=0.002, segs=1, uv_scale=1.2)
    # 2. Front large standing deck: x:[0.408..1.800], z:[-0.820..+0.820]
    add_bevel_box(bm, (px1 - dx1, 0.021, pz1 - pz0), M_CORIAN, gmat_trs(0.5 * (dx1 + px1), 0.0105, 0.0), bevel=0.002, segs=1, uv_scale=1.2)
    # 3. South wing beside drain: x:[0.292..0.408], z:[-0.820..-0.525]
    add_bevel_box(bm, (dx1 - dx0, 0.021, dz0 - pz0), M_CORIAN, gmat_trs(0.5 * (dx0 + dx1), 0.0105, 0.5 * (pz0 + dz0)), bevel=0.002, segs=1, uv_scale=1.2)
    # 4. North wing beside drain: x:[0.292..0.408], z:[+0.525..+0.820]
    add_bevel_box(bm, (dx1 - dx0, 0.021, pz1 - dz1), M_CORIAN, gmat_trs(0.5 * (dx0 + dx1), 0.0105, 0.5 * (dz1 + pz1)), bevel=0.002, segs=1, uv_scale=1.2)

    # Low-profile perimeter molded curb lips raising outer rim to exact y = 0.025 m
    add_bevel_box(bm, (0.042, 0.005, 1.640), M_CORIAN, gmat_trs(0.021, 0.0225, 0.000), bevel=0.0, uv_scale=1.2)
    add_bevel_box(bm, (0.046, 0.005, 1.640), M_CORIAN, gmat_trs(1.777, 0.0225, 0.000), bevel=0.0, uv_scale=1.2)
    add_bevel_box(bm, (1.712, 0.005, 0.042), M_CORIAN, gmat_trs(0.898, 0.0225, -0.799), bevel=0.0, uv_scale=1.2)
    add_bevel_box(bm, (1.712, 0.005, 0.042), M_CORIAN, gmat_trs(0.898, 0.0225, +0.799), bevel=0.0, uv_scale=1.2)

    # Non-slip molded composite traction ribs across standing zone (x:[0.56..1.64], z:[-0.66..+0.66])
    n_ribs = 12
    for ri in range(n_ribs):
        rx = 0.56 + ri * (1.08 / (n_ribs - 1))
        add_bevel_box(
            bm, (0.036, 0.0038, 1.280), M_CORIAN,
            gmat_trs(rx, 0.0225, 0.000), bevel=0.0, uv_scale=1.4, smooth=False,
        )

    # Recessed dark slate drainage trough floor sitting at y = 0.000..0.006 inside the aperture
    add_bevel_box(bm, (0.114, 0.006, 1.046), M_SLATE, gmat_trs(0.350, 0.003, 0.000), bevel=0.0)
    # Recessed circular outlet sump port inside dark trough
    add_cylinder_bm(bm, 0.026, 0.026, 0.004, M_TITANIUM, gmat_trs(0.350, 0.007, 0.000), segs=12)

    # Beveled stainless steel perimeter trench collar framing the drain opening
    add_bevel_box(bm, (0.012, 0.018, 1.050), M_TITANIUM, gmat_trs(dx0 + 0.006, 0.013, 0.000), bevel=0.0)
    add_bevel_box(bm, (0.012, 0.018, 1.050), M_TITANIUM, gmat_trs(dx1 - 0.006, 0.013, 0.000), bevel=0.0)
    add_bevel_box(bm, (0.116, 0.018, 0.012), M_TITANIUM, gmat_trs(0.350, 0.013, dz0 + 0.006), bevel=0.0)
    add_bevel_box(bm, (0.116, 0.018, 0.012), M_TITANIUM, gmat_trs(0.350, 0.013, dz1 - 0.006), bevel=0.0)

    # Removable slotted stainless linear grate (y = 0.017..0.0205, 5 longitudinal rails + 13 cross bars!)
    for gx in (0.318, 0.334, 0.350, 0.366, 0.382):
        add_bevel_box(bm, (0.007, 0.0035, 1.016), M_TITANIUM, gmat_trs(gx, 0.0188, 0.000), bevel=0.0, smooth=False)
    for gi in range(13):
        gz = -0.490 + gi * (0.980 / 12.0)
        add_bevel_box(bm, (0.088, 0.0032, 0.012), M_TITANIUM, gmat_trs(0.350, 0.0180, gz), bevel=0.0, smooth=False)


def _build_shower_tower_and_wand(bm: bmesh.types.BMesh) -> None:
    """
    Sleek brushed-titanium thermostatic shower tower column (x:[0.00..0.09], y:[0.22..2.02])
    + knurled flow & temp dials w/ blue/red anodized rings
    + curved overhead arm & circular rainhead diffuser at EXACT (+0.350, 1.950, 0.000) w/ 36 silicone nubs
    + vertical slide rail + sculpted handheld shower wand + catenary braided metal hose!
    """
    # Wall shadow-reveal mounting plinth (x:[0.000..0.018], y:[0.220..2.020], z:[-0.098..+0.098])
    add_bevel_box(bm, (0.018, 1.800, 0.196), M_SLATE, gmat_trs(0.009, 1.120, 0.000), bevel=0.002, segs=1)
    # Main chamfered brushed-titanium tower column body (x:[0.014..0.074], y:[0.228..2.012], z:[-0.106..+0.106])
    add_bevel_box(bm, (0.062, 1.784, 0.212), M_TITANIUM, gmat_trs(0.044, 1.120, 0.000), bevel=0.008, segs=2)

    # Crisp dark architectural panel reveal grooves on tower face
    for gy in (0.44, 0.96, 1.38, 1.82):
        add_bevel_box(bm, (0.004, 0.004, 0.192), M_SLATE, gmat_trs(0.074, gy, 0.000), bevel=0.0)

    # Lower body-jet / water-temp sensor port micro-detail (y = 0.72)
    add_cylinder_bm(bm, 0.016, 0.018, 0.008, M_SLATE, gmat_trs(0.075, 0.720, 0.000, rz_deg=90.0), segs=16)
    add_cylinder_bm(bm, 0.011, 0.011, 0.010, M_TITANIUM, gmat_trs(0.077, 0.720, 0.000, rz_deg=90.0), segs=14)

    # --- Precision Knurled Rotary Controls (Flow Diverter at y=1.24, Thermostatic Temp at y=1.08) ---
    # 1. Upper Flow / Diverter Dial (y = 1.240)
    add_cylinder_bm(bm, 0.036, 0.034, 0.010, M_SLATE, gmat_trs(0.076, 1.240, 0.000, rz_deg=90.0), segs=18)
    add_knurled_dial_bm(bm, 0.025, 0.030, M_TITANIUM, gmat_trs(0.094, 1.240, 0.000, rz_deg=90.0), flutes=14, amp=0.0014)
    add_bevel_box(bm, (0.008, 0.022, 0.005), M_SLATE, gmat_trs(0.111, 1.248, 0.000), bevel=0.0)

    # 2. Lower Thermostatic Temp Dial (y = 1.080) w/ crisp Cold-Blue (upper/front-left) & Hot-Red (lower/right) anodized rings!
    add_cylinder_bm(bm, 0.042, 0.039, 0.010, M_SLATE, gmat_trs(0.076, 1.080, 0.000, rz_deg=90.0), segs=18)
    cold_pts = [
        (0.083, 1.080 + 0.0355 * math.sin(a), +0.0355 * math.cos(a))
        for a in np.linspace(0.20, math.pi - 0.20, 8)
    ]
    hot_pts = [
        (0.083, 1.080 - 0.0355 * math.sin(a), +0.0355 * math.cos(a))
        for a in np.linspace(0.20, math.pi - 0.20, 8)
    ]
    add_tube_sweep(bm, cold_pts, 0.0036, segs=6, mat_idx=M_WAFFLE, uv_rect=(0.02, 0.13, 0.01, 0.07))
    add_tube_sweep(bm, hot_pts, 0.0036, segs=6, mat_idx=M_WAFFLE, uv_rect=(0.17, 0.28, 0.01, 0.07))
    add_knurled_dial_bm(bm, 0.029, 0.032, M_TITANIUM, gmat_trs(0.096, 1.080, 0.000, rz_deg=90.0), flutes=16, amp=0.0014)
    add_cylinder_bm(bm, 0.0045, 0.0045, 0.012, M_WAFFLE, gmat_trs(0.098, 1.111, 0.000), segs=8, uv_rect=(0.17, 0.28, 0.01, 0.07))

    # --- Curved Overhead Arm & Wide Sculpted Circular Rainhead Diffuser (center exact (+0.350, 1.950, 0.000)) ---
    arm_pts = [
        (0.064, 1.945, 0.000),
        (0.105, 1.988, 0.000),
        (0.165, 2.022, 0.000),
        (0.245, 2.032, 0.000),
        (0.312, 2.024, 0.000),
        (0.344, 2.002, 0.000),
        (0.350, 1.976, 0.000),
    ]
    add_tube_sweep(bm, arm_pts, 0.0135, segs=12, mat_idx=M_TITANIUM, cap_start=False, cap_end=True)
    add_cylinder_bm(bm, 0.022, 0.016, 0.018, M_TITANIUM, gmat_trs(0.350, 1.970, 0.000), segs=14)

    # Wide sculpted aerodynamic circular rainhead diffuser (r = 0.125 m, centered at exact (+0.350, 1.950, 0.000)!)
    rh_prof = [
        (0.002, 1.964),
        (0.036, 1.964),
        (0.092, 1.958),
        (0.124, 1.951),
        (0.125, 1.945),
        (0.120, 1.940),
        (0.002, 1.940),
    ]
    add_lathe_profile(
        bm, rh_prof, segs=24, mat_idx=M_TITANIUM,
        xf=gmat_trs(0.350, 0.000, 0.000), close_bottom=True, close_top=True,
    )
    # Dark recessed silicone diffuser plate ring + 24 micro-nozzle silicone nubs (2 concentric rings: 8, 16)
    add_cylinder_bm(bm, 0.112, 0.112, 0.002, M_SLATE, gmat_trs(0.350, 1.9395, 0.000), segs=20)
    for ring_r, n_nubs in ((0.044, 8), (0.092, 16)):
        for i in range(n_nubs):
            a = i * math.tau / n_nubs
            nx = 0.350 + ring_r * math.cos(a)
            nz = ring_r * math.sin(a)
            add_cylinder_bm(
                bm, 0.0026, 0.0034, 0.0055, M_WAFFLE,
                gmat_trs(nx, 1.9365, nz), segs=5, uv_rect=(0.32, 0.43, 0.01, 0.07),
            )

    # --- Vertical Slide Rail + Sculpted Handheld Shower Wand + Braided Flexible Hose (z = -0.26) ---
    rail_z = -0.265
    rail_x = 0.056
    for ry in (0.940, 1.720):
        add_cylinder_bm(bm, 0.020, 0.018, 0.008, M_TITANIUM, gmat_trs(0.004, ry, rail_z, rz_deg=90.0), segs=10)
        add_cylinder_bm(bm, 0.009, 0.009, rail_x, M_TITANIUM, gmat_trs(rail_x * 0.5, ry, rail_z, rz_deg=90.0), segs=8)
    add_cylinder_bm(bm, 0.0105, 0.0105, 0.810, M_TITANIUM, gmat_trs(rail_x, 1.330, rail_z), segs=10)

    # Sliding wand cradle bracket at y = 1.38
    add_cylinder_bm(bm, 0.0165, 0.0165, 0.046, M_SLATE, gmat_trs(rail_x, 1.380, rail_z), segs=10)
    add_bevel_box(bm, (0.034, 0.022, 0.024), M_TITANIUM, gmat_trs(rail_x + 0.022, 1.380, rail_z), bevel=0.0)

    # Sculpted handheld shower wand docked in cradle (tilted +16 deg forward toward +X!)
    wand_xf = gmat_trs(rail_x + 0.036, 1.380, rail_z, rz_deg=-16.0)
    wand_prof = [
        (0.0095, -0.115),
        (0.0115, -0.102),
        (0.0145, -0.020),
        (0.0135, +0.050),
        (0.0180, +0.088),
        (0.0240, +0.105),
    ]
    add_lathe_profile(bm, wand_prof, segs=12, mat_idx=M_TITANIUM, xf=wand_xf, close_bottom=True, close_top=True)
    head_xf = wand_xf @ gmat_trs(0.016, 0.116, 0.000, rz_deg=72.0)
    add_cylinder_bm(bm, 0.044, 0.040, 0.018, M_TITANIUM, head_xf, segs=16)
    add_cylinder_bm(bm, 0.037, 0.037, 0.004, M_WAFFLE, head_xf @ gmat_trs(0.0, 0.009, 0.0), segs=14, uv_rect=(0.32, 0.43, 0.01, 0.07))

    hose_end_b = wand_xf @ gvec(0.0, -0.116, 0.0)
    hx1, hy1, hz1 = b2g(hose_end_b)
    add_cylinder_bm(bm, 0.012, 0.012, 0.018, M_TITANIUM, gmat_trs(0.052, 0.900, -0.112, rx_deg=90.0), segs=10)
    hose_pts = []
    n_h = 18
    for i in range(n_h + 1):
        t = i / n_h
        gx = (1.0 - t) * 0.052 + t * hx1 + 0.038 * math.sin(t * math.pi)
        gz = (1.0 - t) * (-0.116) + t * hz1 - 0.012 * math.sin(t * math.pi)
        y_lin = (1.0 - t) * 0.900 + t * hy1
        sag = 0.480 * (t ** 0.85) * ((1.0 - t) ** 0.95) * 3.1
        gy = y_lin - sag
        hose_pts.append((gx, gy, gz))
    add_tube_sweep(bm, hose_pts, 0.0074, segs=8, mat_idx=M_TITANIUM, uv_scale=18.0)


def _build_shower_caddy_and_peg(bm: bmesh.types.BMesh) -> None:
    """
    - Architectural anodized recessed shower caddy shelf at (z = +0.52, y = 1.18) with guard rail
    - Wall-mounted brushed-steel robe/towel double peg at (x = 0.04, y = 1.48, z = +0.76)
    """
    cz, cy = +0.520, 1.180
    # Back anodized mounting plate flush on wet wall x = 0.000
    add_bevel_box(bm, (0.014, 0.072, 0.410), M_SLATE, gmat_trs(0.007, cy + 0.020, cz), bevel=0.0)
    # Main recessed caddy shelf deck (built with real drainage slots between slats!)
    add_bevel_box(bm, (0.014, 0.026, 0.400), M_SLATE, gmat_trs(0.138, cy, cz), bevel=0.0025, segs=1)
    for sz in (cz - 0.193, cz + 0.193):
        add_bevel_box(bm, (0.145, 0.026, 0.014), M_SLATE, gmat_trs(0.0725, cy, sz), bevel=0.0025, segs=1)
    # 4 slatted shelf floor bars (flush top at y = 1.190 for bottles, clean drainage gaps between!)
    for sx in (0.032, 0.062, 0.092, 0.120):
        add_bevel_box(bm, (0.022, 0.012, 0.376), M_SLATE, gmat_trs(sx, cy + 0.004, cz), bevel=0.0)
    # Brushed-titanium 0.38g bottle retention guard rail around perimeter at y = 1.242
    g_pts = [
        (0.008, cy + 0.062, cz - 0.190),
        (0.132, cy + 0.062, cz - 0.190),
        (0.140, cy + 0.062, cz - 0.180),
        (0.140, cy + 0.062, cz + 0.180),
        (0.132, cy + 0.062, cz + 0.190),
        (0.008, cy + 0.062, cz + 0.190),
    ]
    add_tube_sweep(bm, g_pts, 0.0042, segs=6, mat_idx=M_TITANIUM)
    for sz in (cz - 0.185, cz + 0.185):
        add_cylinder_bm(bm, 0.004, 0.004, 0.052, M_TITANIUM, gmat_trs(0.136, cy + 0.036, sz), segs=6)

    # Wall-mounted brushed-steel robe/towel double peg at exact (x = 0.04, y = 1.48, z = +0.76)
    py, pz = 1.480, +0.760
    add_bevel_box(bm, (0.010, 0.052, 0.104), M_TITANIUM, gmat_trs(0.005, py, pz), bevel=0.0025, segs=1)
    for dz in (-0.026, +0.026):
        add_cylinder_bm(bm, 0.0085, 0.0075, 0.058, M_TITANIUM, gmat_trs(0.037, py, pz + dz, rz_deg=90.0), segs=10)
        add_cylinder_bm(bm, 0.0115, 0.0135, 0.026, M_TITANIUM, gmat_trs(0.064, py + 0.008, pz + dz), segs=10)


def _build_shower_props_optional(bm: bmesh.types.BMesh) -> None:
    """
    3 distinct sculpted personal care bottles seated cleanly on the shower caddy shelf (y_base = 1.190):
      1. Matte Sage Shampoo Pump Bottle     (z = +0.405, Panel 3A)
      2. Amber Body-Wash Apothecary Bottle  (z = +0.525, Panel 3B)
      3. Charcoal Basalt Mineral Scrub Jar  (z = +0.642, Panel 3C)
    """
    y0 = 1.190
    bx = 0.076

    # 1. Matte Sage Shampoo Pump Bottle (Panel 3A: u:[0.00..0.25], v:[0.08..0.50])
    sham_prof = [
        (0.027, 0.000),
        (0.031, 0.006),
        (0.031, 0.118),
        (0.028, 0.132),
        (0.015, 0.146),
        (0.013, 0.152),
    ]
    add_lathe_profile(
        bm, sham_prof, segs=14, mat_idx=M_WAFFLE,
        xf=gmat_trs(bx, y0, +0.405),
        u_range=(0.008, 0.242), v_range=(0.085, 0.495), close_bottom=True, close_top=True,
    )
    add_cylinder_bm(bm, 0.0145, 0.0145, 0.016, M_WAFFLE, gmat_trs(bx, y0 + 0.160, +0.405), segs=10, uv_rect=(0.91, 0.99, 0.01, 0.07))
    add_cylinder_bm(bm, 0.0042, 0.0042, 0.016, M_TITANIUM, gmat_trs(bx, y0 + 0.175, +0.405), segs=8)
    add_cylinder_bm(bm, 0.010, 0.009, 0.012, M_WAFFLE, gmat_trs(bx, y0 + 0.186, +0.405), segs=10, uv_rect=(0.91, 0.99, 0.01, 0.07))
    add_tube_sweep(
        bm, [(bx, y0 + 0.186, +0.405), (bx + 0.026, y0 + 0.187, +0.405), (bx + 0.038, y0 + 0.179, +0.405)],
        [0.0042, 0.0034, 0.0026], segs=6, mat_idx=M_WAFFLE, uv_rect=(0.91, 0.99, 0.01, 0.07),
    )

    # 2. Amber Body-Wash Apothecary Bottle (Panel 3B: u:[0.25..0.50], v:[0.08..0.50])
    wash_prof = [
        (0.026, 0.000),
        (0.0295, 0.005),
        (0.0295, 0.122),
        (0.024, 0.136),
        (0.013, 0.146),
        (0.012, 0.154),
    ]
    add_lathe_profile(
        bm, wash_prof, segs=14, mat_idx=M_WAFFLE,
        xf=gmat_trs(bx, y0, +0.525),
        u_range=(0.258, 0.492), v_range=(0.085, 0.495), close_bottom=True, close_top=True,
    )
    add_cylinder_bm(bm, 0.0155, 0.0150, 0.024, M_WAFFLE, gmat_trs(bx, y0 + 0.165, +0.525), segs=12, uv_rect=(0.91, 0.99, 0.01, 0.07))

    # 3. Charcoal Basalt Mineral Scrub Jar (Panel 3C: u:[0.50..0.72], v:[0.08..0.50])
    jar_prof = [
        (0.031, 0.000),
        (0.0355, 0.006),
        (0.0365, 0.056),
        (0.0345, 0.064),
    ]
    add_lathe_profile(
        bm, jar_prof, segs=14, mat_idx=M_WAFFLE,
        xf=gmat_trs(bx, y0, +0.642),
        u_range=(0.508, 0.712), v_range=(0.085, 0.495), close_bottom=True, close_top=True,
    )
    add_cylinder_bm(bm, 0.036, 0.035, 0.016, M_TITANIUM, gmat_trs(bx, y0 + 0.072, +0.642), segs=14)


def build_hero_shower_unit(materials: list[bpy.types.Material]) -> bpy.types.Object:
    root = bpy.data.objects.new("HeroShowerUnit", None)
    root.location = Vector((0.0, 0.0, 0.0))
    bpy.context.scene.collection.objects.link(root)

    bm = bmesh.new()
    _build_shower_pan_and_linear_drain(bm)
    _build_shower_tower_and_wand(bm)
    _build_shower_caddy_and_peg(bm)
    finalize_mesh_obj("Shower_Main", bm, materials, root)

    bm_p = bmesh.new()
    _build_shower_props_optional(bm_p)
    finalize_mesh_obj("ShowerProps_Optional", bm_p, materials, root)

    return root


# ===========================================================================
# PART 6: HERO SUB-ASSEMBLY 3 — HeroVacuumToilet
#   Footprint: x:[0.00..0.66], y:[0.00..1.05], z:[-0.46..+0.46]
#   Exact alignment points:
#     - Concealed-cistern service housing: x:[0.00..0.22], y:[0.00..0.90]
#     - Dual-flush pneumatic actuator plate: y = 0.76 (w/ green "VAC READY" LED)
#     - Wall-hung genuinely hollowed porcelain bowl: x:[0.20..0.64], y:[0.10..0.415]
#     - Contoured open toilet seat: resting flush at y = 0.422 m
#     - SEPARATE NAMED HINGED LID: ToiletLid_Hero w/ EXACT pivot (+0.245, 0.432, 0.000)
#       -> rotation.z = +86 deg swings cleanly upright with ZERO clipping!
#     - 0.38g assist grab bar: y = 0.84 wall mounts arching cleanly above cistern
#     - Recessed TP dispenser & quilted roll: z = +0.40, y = 0.66 (ToiletPaper_Optional)
# ===========================================================================
def _toilet_oval_xz(a: float, x_back: float, x_front: float, half_z: float, rear_square: float = 0.35) -> tuple[float, float]:
    """
    Smooth D-oval contour for modern aerospace wall-hung porcelain toilet:
      a = 0 -> front tip (+X), a = pi -> rear back wall (-X).
      Rear half squares gently toward cistern mounting shroud!
    """
    ca = math.cos(a)
    sa = math.sin(a)
    cx = 0.5 * (x_back + x_front)
    rx = 0.5 * (x_front - x_back)
    if ca >= 0.0:
        # Smooth organic oval nose
        px = cx + rx * ca
        pz = half_z * sa
    else:
        # Rear smoothly blends slightly fuller D-profile toward cistern wall
        t_back = -ca  # 0 at mid -> 1 at rear
        sq_x = -(abs(ca) ** (1.0 - 0.32 * rear_square))
        sq_z = math.copysign(abs(sa) ** (1.0 - 0.25 * rear_square), sa)
        px = cx + rx * sq_x
        pz = half_z * (sa * (1.0 - 0.35 * t_back) + sq_z * (0.35 * t_back))
    return (px, pz)


def _build_hollow_vacuum_bowl_and_seat(bm: bmesh.types.BMesh) -> None:
    """
    100% continuous watertight lofted ceramic shell for the wall-hung aerospace vacuum toilet:
      - Smooth curved outer belly (x:[0.205..0.640], y:[0.105..0.415], z:[-0.192..+0.192])
      - Contoured top swirl rim curling gracefully into a GENUINELY HOLLOWED 20 cm deep
        porcelain interior funnel down to y = 0.214 m!
      - Machined stainless central vacuum flapper valve at bottom of hollowed bowl!
      - Contoured ergonomic open toilet seat resting flush at y = 0.422 m!
    """
    uv = bm.loops.layers.uv.verify()
    n_seg = 28

    # Continuous closed cross-section loop:
    # bottom belly center -> outer walls UP -> top rim -> inner swirl overhang ->
    # deep hollowed interior bowl DOWN -> central vacuum sump throat!
    # Tuple: (x_back, x_front, half_z, y_height, rear_square, is_inner_bowl)
    shell_stations = [
        # --- Outer sculpted wall-hung ceramic belly (hovering cleanly at y >= 0.105 m) ---
        (0.205, 0.420, 0.075, 0.105, 0.65, False),  # Lower keel bottom edge
        (0.205, 0.505, 0.125, 0.140, 0.62, False),  # Smooth swept underside belly
        (0.205, 0.575, 0.162, 0.200, 0.58, False),
        (0.205, 0.618, 0.184, 0.280, 0.54, False),
        (0.205, 0.638, 0.193, 0.358, 0.50, False),
        (0.205, 0.640, 0.194, 0.402, 0.48, False),  # Upper outer rim edge
        # --- Rounded porcelain top rim ---
        (0.212, 0.628, 0.184, 0.415, 0.45, False),  # Top rim crown (y = 0.415!)
        (0.295, 0.598, 0.152, 0.414, 0.20, False),  # Inner rim shoulder (leaves flat rear hinge deck x:0.21..0.29!)
        # --- Contoured swirl rim overhang tuck ---
        (0.302, 0.592, 0.148, 0.402, 0.12, True),
        (0.296, 0.598, 0.152, 0.388, 0.12, True),   # Subtle recessed swirl-flush gallery under-rim!
        # --- GENUINELY HOLLOWED interior porcelain basin curving into stainless vacuum sump ---
        (0.314, 0.578, 0.140, 0.358, 0.08, True),
        (0.342, 0.552, 0.116, 0.318, 0.05, True),
        (0.374, 0.526, 0.088, 0.280, 0.02, True),
        (0.398, 0.506, 0.062, 0.258, 0.00, True),
        (0.404, 0.500, 0.052, 0.248, 0.00, True),   # Central vacuum valve throat (center x=0.452, y=0.248)
    ]

    rings = []
    for xb, xf, hz, by, rsq, _ in shell_stations:
        ring = []
        for i in range(n_seg):
            a = i * math.tau / n_seg
            px, pz = _toilet_oval_xz(a, xb, xf, hz, rear_square=rsq)
            ring.append(bm.verts.new(gvec(px, by, pz)))
        rings.append(ring)

    # Cap underside keel cleanly
    v_keel_c = bm.verts.new(gvec(0.300, 0.103, 0.000))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f = bm.faces.new((rings[0][j], rings[0][i], v_keel_c))
        f.material_index = M_PORCELAIN
        f.smooth = True
        for lp in f.loops:
            gx, gy, gz = b2g(lp.vert.co)
            lp[uv].uv = (gx * 2.0, gz * 2.0)

    # Bridge every station around the continuous outer -> rim -> hollow inner shell!
    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            f.material_index = M_PORCELAIN
            f.smooth = True
            for lp in f.loops:
                gx, gy, gz = b2g(lp.vert.co)
                lp[uv].uv = (gz * 2.2, gx * 2.2 + gy * 1.4)

    # Dark interior throat cap beneath stainless vacuum flapper valve
    v_sump_c = bm.verts.new(gvec(0.452, 0.242, 0.000))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f = bm.faces.new((rings[-1][i], rings[-1][j], v_sump_c))
        f.material_index = M_SLATE
        f.smooth = False
        for lp in f.loops:
            lp[uv].uv = (0.5, 0.5)

    # --- Stainless Central Vacuum Flapper Valve at (0.452, 0.250, 0.000) ---
    vx, vy = 0.452, 0.250
    # Dark elastomer perimeter sealing gasket ring
    add_cylinder_bm(bm, 0.056, 0.053, 0.007, M_SLATE, gmat_trs(vx, vy + 0.001, 0.000), segs=24)
    # Brushed-titanium machined valve seat collar
    add_cylinder_bm(bm, 0.048, 0.046, 0.008, M_TITANIUM, gmat_trs(vx, vy + 0.0035, 0.000), segs=24)
    # Recessed twin brushed-titanium clamshell vacuum flapper doors w/ crisp central seam
    add_bevel_box(bm, (0.036, 0.006, 0.072), M_TITANIUM, gmat_trs(vx - 0.019, vy + 0.0075, 0.000, rz_deg=6.0), bevel=0.0012, segs=1)
    add_bevel_box(bm, (0.036, 0.006, 0.072), M_TITANIUM, gmat_trs(vx + 0.019, vy + 0.0075, 0.000, rz_deg=-6.0), bevel=0.0012, segs=1)
    # Dark central vacuum seam slit
    add_bevel_box(bm, (0.0035, 0.007, 0.076), M_SLATE, gmat_trs(vx, vy + 0.0082, 0.000), bevel=0.0)

    # --- Ergonomic Contoured Open Toilet Seat resting flush at y = 0.422 m ---
    seat_n = 28
    # Cross-section normalized radial u in [0..1] (0=inner edge, 1=outer edge), height around y=0.422
    seat_cs = [
        (0.00, 0.419),  # Inner edge mid
        (0.14, 0.4255), # Gently cupped inner top lip
        (0.45, 0.4275), # Ergonomic saddle top (flush ~0.422-0.427)
        (0.82, 0.4260), # Outer top crown
        (1.00, 0.4205), # Outer rounded edge
        (0.88, 0.4160), # Underside outer
        (0.45, 0.4160), # Underside flat resting on rim pads
        (0.10, 0.4165), # Underside inner
    ]
    n_cs = len(seat_cs)
    seat_rings = []
    for i in range(seat_n):
        a = i * math.tau / seat_n
        ix, iz = _toilet_oval_xz(a, 0.324, 0.584, 0.128, rear_square=0.14)
        ox, oz = _toilet_oval_xz(a, 0.270, 0.634, 0.186, rear_square=0.38)
        ring = []
        for u_t, sy in seat_cs:
            px = ix + u_t * (ox - ix)
            pz = iz + u_t * (oz - iz)
            ring.append(bm.verts.new(gvec(px, sy, pz)))
        seat_rings.append(ring)

    for i in range(seat_n):
        inext = (i + 1) % seat_n
        r0, r1 = seat_rings[i], seat_rings[inext]
        for k in range(n_cs):
            kn = (k + 1) % n_cs
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = M_PORCELAIN
            f.smooth = True
            for lp in f.loops:
                gx, gy, gz = b2g(lp.vert.co)
                lp[uv].uv = (gz * 2.5, gx * 2.5)

    # 4 tiny slate rubber bumper pads cleanly seating the open toilet seat on bowl rim (y=0.415..0.4165)
    for bx_p, bz_p in ((0.38, -0.150), (0.38, +0.150), (0.55, -0.128), (0.55, +0.128)):
        add_cylinder_bm(bm, 0.008, 0.008, 0.003, M_SLATE, gmat_trs(bx_p, 0.4158, bz_p), segs=8)

    # Rear Brushed-Titanium Hinge Mount Posts flanking exact pivot (+0.245, 0.432, 0.000)
    px_h, py_h, _ = LID_PIVOT_G
    for hz in (-0.092, +0.092):
        # Circular base escutcheon seated on rear porcelain deck (y=0.414)
        add_cylinder_bm(bm, 0.015, 0.013, 0.006, M_TITANIUM, gmat_trs(px_h, 0.417, hz), segs=14)
        # Vertical stainless hinge pillar rising to pivot axis y=0.432
        add_cylinder_bm(bm, 0.009, 0.009, 0.018, M_TITANIUM, gmat_trs(px_h, 0.425, hz), segs=12)
        # Outer cylindrical hinge barrel aligned along Z
        add_cylinder_bm(bm, 0.010, 0.010, 0.022, M_TITANIUM, gmat_trs(px_h, py_h, hz, rx_deg=90.0), segs=14)
    # Continuous stainless hinge axle rod spanning between the twin posts along Z at (0.245, 0.432)
    add_cylinder_bm(bm, 0.0055, 0.0055, 0.196, M_TITANIUM, gmat_trs(px_h, py_h, 0.000, rx_deg=90.0), segs=12)


def _build_toilet_lid_hero(materials: list[bpy.types.Material], parent: bpy.types.Object) -> bpy.types.Object:
    """
    SEPARATE NAMED HINGED LID NODE `ToiletLid_Hero`:
      - Exact pivot origin at (+0.245, 0.432, 0.000) in HeroVacuumToilet coordinates!
      - Local vertices extend forward along +X from dx = +0.010 to dx = +0.392.
      - Under Godot rotation.z = +86 deg (cos=0.0698, sin=0.9976):
          x_world = 0.245 + dx*0.0698 - dy*0.9976 >= 0.233 m (strictly > 0.220 cistern front!)
          y_world <= 0.824 m (strictly < 0.890 cistern top & < 0.975 grab bar!)
      - MATHEMATICALLY & VISUALLY GUARANTEED ZERO CLIPPING!
    """
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()

    # 1. Twin brushed-titanium hinge knuckles/leaves gripping the hinge axle at local (0, 0, ±0.068)
    for hz in (-0.068, +0.068):
        add_cylinder_bm(bm, 0.0092, 0.0092, 0.022, M_TITANIUM, gmat_trs(0.000, 0.000, hz, rx_deg=90.0), segs=14)
        # Sleek metallic hinge leaf tongue connecting knuckle to porcelain lid rear edge
        add_bevel_box(bm, (0.024, 0.009, 0.020), M_TITANIUM, gmat_trs(0.014, 0.001, hz), bevel=0.0015, segs=1)

    # 2. Sculpted Curved Porcelain Lid Shell (relative to hinge (0.245, 0.432, 0.000))
    n_seg = 28
    # Build smooth domed top & concave underside with rounded ergonomic perimeter edge!
    # Concentric radial rings from r_scale = 0.0 (center) -> 0.45 -> 0.78 -> 0.94 -> 1.00 (outer edge)
    # -> underside 0.94 -> 0.72 -> 0.38 -> 0.0 (underside center)
    dx_b, dx_f, hz_max = 0.015, 0.392, 0.190
    cx_l = 0.5 * (dx_b + dx_f)  # 0.2035

    top_center = bm.verts.new(gvec(cx_l, +0.0165, 0.000))
    bot_center = bm.verts.new(gvec(cx_l, +0.0035, 0.000))

    # Station tuples: (rad_scale, dy_base, rear_sq, front_taper)
    lid_rings_spec = [
        (0.42, +0.0158, 0.25),  # Top inner dome
        (0.76, +0.0135, 0.35),  # Top mid crown
        (0.94, +0.0095, 0.42),  # Top outer bevel start
        (1.00, +0.0025, 0.44),  # Outer rounded perimeter lip
        (0.97, -0.0045, 0.42),  # Underside outer wrap skirt (hugs seat edge cleanly!)
        (0.84, -0.0030, 0.38),  # Underside contact rim clearing seat top (0.427 - 0.432 = -0.005)
        (0.50, +0.0020, 0.28),  # Concave underside arch
    ]

    l_rings = []
    for r_sc, dy_v, rsq in lid_rings_spec:
        ring = []
        xb_r = cx_l - (cx_l - dx_b) * r_sc
        xf_r = cx_l + (dx_f - cx_l) * r_sc
        hz_r = hz_max * r_sc
        for i in range(n_seg):
            a = i * math.tau / n_seg
            px, pz = _toilet_oval_xz(a, xb_r, xf_r, hz_r, rear_square=rsq)
            # Slight rear slope down near hinge (dx < 0.06) so rear bevel stays sleek & extra clear at +86 deg!
            rear_fade = smoothstep(0.015, 0.085, px)
            dy_adj = dy_v * (0.72 + 0.28 * rear_fade) if dy_v > 0.0 else dy_v
            ring.append(bm.verts.new(gvec(px, dy_adj, pz)))
        l_rings.append(ring)

    # Top dome center fan
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f = bm.faces.new((top_center, l_rings[0][j], l_rings[0][i]))
        f.material_index = M_PORCELAIN
        f.smooth = True
        for lp in f.loops:
            gx, gy, gz = b2g(lp.vert.co)
            lp[uv].uv = (gz * 2.4, gx * 2.4)

    # Bridge lid profile rings
    for k in range(len(l_rings) - 1):
        ra, rb = l_rings[k], l_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            f.material_index = M_PORCELAIN
            f.smooth = True
            for lp in f.loops:
                gx, gy, gz = b2g(lp.vert.co)
                lp[uv].uv = (gz * 2.4, gx * 2.4)

    # Bottom concave center fan
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f = bm.faces.new((l_rings[-1][i], l_rings[-1][j], bot_center))
        f.material_index = M_PORCELAIN
        f.smooth = True
        for lp in f.loops:
            gx, gy, gz = b2g(lp.vert.co)
            lp[uv].uv = (gz * 2.4, gx * 2.4)

    # Subtle low-profile warm-white soft-close bumper pads on underside front edge (never look like dark dots!)
    for bz in (-0.095, +0.095):
        add_cylinder_bm(bm, 0.005, 0.005, 0.002, M_CORIAN, gmat_trs(0.325, -0.0040, bz), segs=8)

    return finalize_mesh_obj("ToiletLid_Hero", bm, materials, parent, location_g=LID_PIVOT_G)


def _build_toilet_cistern_grabbar_tp(bm: bmesh.types.BMesh) -> None:
    """
    - Brushed-aluminum & matte-slate recessed concealed-cistern wet-wall service housing
      (x:[0.00..0.22], y:[0.00..0.90], z:[-0.24..+0.24])
    - Recessed brushed-chrome dual-flush pneumatic vacuum actuator plate (y=0.76) w/
      distinct small/large tactile buttons + subtle green "VAC READY" status LED!
    - Knurled brushed-stainless 0.38g assist grab bar (mounted on wet wall at y=0.84,
      sweeping smoothly up & over the 0.90 m cistern to y=0.975 with ZERO intersection!)
    - Sculpted recessed anodized toilet-paper dispenser bracket at (z=+0.40, y=0.66)
    """
    # 1. Concealed-cistern wet-wall service housing (flush floor y=0.000, flush wet wall x=0.000)
    add_bevel_box(bm, (0.212, 0.880, 0.472), M_SLATE, gmat_trs(0.106, 0.440, 0.000), bevel=0.006, segs=1)
    for sz in (-0.236, +0.236):
        add_bevel_box(bm, (0.016, 0.870, 0.010), M_TITANIUM, gmat_trs(0.206, 0.438, sz), bevel=0.0)
    add_bevel_box(bm, (0.218, 0.020, 0.480), M_CORIAN, gmat_trs(0.109, 0.890, 0.000), bevel=0.003, segs=1)
    add_bevel_box(bm, (0.006, 0.005, 0.448), M_TITANIUM, gmat_trs(0.213, 0.560, 0.000), bevel=0.0)

    # 2. Recessed Brushed-Chrome Dual-Flush Pneumatic Vacuum Actuator Plate (centered at y = 0.760)
    ay = 0.760
    add_bevel_box(bm, (0.010, 0.132, 0.216), M_TITANIUM, gmat_trs(0.212, ay, 0.000), bevel=0.0025, segs=1)
    add_bevel_box(bm, (0.004, 0.088, 0.184), M_SLATE, gmat_trs(0.216, ay - 0.010, 0.000), bevel=0.0)
    add_bevel_box(bm, (0.009, 0.072, 0.056), M_TITANIUM, gmat_trs(0.218, ay - 0.010, -0.056), bevel=0.002, segs=1)
    add_bevel_box(bm, (0.009, 0.072, 0.104), M_TITANIUM, gmat_trs(0.218, ay - 0.010, +0.032), bevel=0.002, segs=1)
    add_bevel_box(bm, (0.003, 0.004, 0.034), M_SLATE, gmat_trs(0.2225, ay - 0.010, -0.056), bevel=0.0)
    add_bevel_box(bm, (0.003, 0.004, 0.074), M_SLATE, gmat_trs(0.2225, ay - 0.010, +0.032), bevel=0.0)
    add_uv_quad_box(
        bm, (0.005, 0.022, 0.098), M_LED,
        gmat_trs(0.2165, ay + 0.048, 0.000), u0=0.52, u1=0.98, v0=0.14, v1=0.86,
    )

    # 3. Knurled Brushed-Stainless 0.38g Assist Grab Bar
    for sgn in (-1.0, +1.0):
        fz = sgn * 0.385
        add_cylinder_bm(bm, 0.032, 0.029, 0.010, M_TITANIUM, gmat_trs(0.005, 0.840, fz, rz_deg=90.0), segs=14)
    grab_pts = [
        (0.008, 0.840, -0.385),
        (0.078, 0.840, -0.385),
        (0.096, 0.840, -0.365),
        (0.096, 0.840, -0.305),
        (0.096, 0.865, -0.275),
        (0.096, 0.945, -0.255),
        (0.096, 0.975, -0.220),
        (0.096, 0.975, +0.220),
        (0.096, 0.945, +0.255),
        (0.096, 0.865, +0.275),
        (0.096, 0.840, +0.305),
        (0.096, 0.840, +0.365),
        (0.078, 0.840, +0.385),
        (0.008, 0.840, +0.385),
    ]
    add_tube_sweep(bm, grab_pts, 0.0155, segs=10, mat_idx=M_TITANIUM)
    for ki in range(9):
        kz = -0.160 + ki * (0.320 / 8.0)
        add_cylinder_bm(bm, 0.0172, 0.0172, 0.014, M_TITANIUM, gmat_trs(0.096, 0.975, kz, rx_deg=90.0), segs=10)
    for sgn in (-1.0, +1.0):
        add_cylinder_bm(bm, 0.0172, 0.0172, 0.018, M_TITANIUM, gmat_trs(0.096, 0.840, sgn * 0.335, rx_deg=90.0), segs=10)

    # 4. Sculpted Recessed Anodized Toilet-Paper Dispenser Housing (z = +0.398, y = 0.66, strictly <= +0.460!)
    tp_z, tp_y = +0.398, 0.660
    add_bevel_box(bm, (0.014, 0.148, 0.118), M_SLATE, gmat_trs(0.007, tp_y + 0.008, tp_z), bevel=0.0)
    add_bevel_box(bm, (0.128, 0.012, 0.118), M_SLATE, gmat_trs(0.064, tp_y + 0.072, tp_z), bevel=0.0025, segs=1)
    add_bevel_box(bm, (0.012, 0.026, 0.118), M_TITANIUM, gmat_trs(0.124, tp_y + 0.060, tp_z), bevel=0.0)
    add_bevel_box(bm, (0.088, 0.026, 0.012), M_TITANIUM, gmat_trs(0.044, tp_y, tp_z - 0.056), bevel=0.0)
    add_cylinder_bm(bm, 0.008, 0.008, 0.114, M_TITANIUM, gmat_trs(0.074, tp_y, tp_z, rx_deg=90.0), segs=10)
    add_cylinder_bm(bm, 0.013, 0.013, 0.008, M_TITANIUM, gmat_trs(0.074, tp_y, tp_z + 0.054, rx_deg=90.0), segs=10)


def _build_toilet_paper_optional(bm: bmesh.types.BMesh) -> None:
    """
    Plump quilted embossed toilet-paper roll at (x = 0.074, y = 0.660, z = +0.400)
    with genuinely hollow spiral-wound kraft cardboard inner core tube & softly hanging
    perforated front tissue sheet!
    """
    uv = bm.loops.layers.uv.verify()
    rx, ry, rz = 0.074, 0.660, +0.398
    r_out = 0.052
    r_in = 0.021
    half_len = 0.048
    segs = 18

    # 1. Hollow quilted toilet paper roll body (aligned along Z!)
    tp_prof = [
        (r_in, -half_len),
        (r_out - 0.003, -half_len),
        (r_out, -half_len + 0.003),
        (r_out, +half_len - 0.003),
        (r_out - 0.003, +half_len),
        (r_in, +half_len),
    ]
    add_lathe_profile(
        bm, tp_prof, segs=segs, mat_idx=M_WAFFLE,
        xf=gmat_trs(rx, ry, rz, rx_deg=90.0),
        u_range=(0.51, 0.89), v_range=(0.51, 0.99), close_bottom=False, close_top=False,
    )

    # 2. Recessed hollow kraft cardboard inner core tube (Region 2 right strip: u:[0.91..0.99], v:[0.51..0.99])
    core_prof = [
        (r_in - 0.002, -half_len - 0.001),
        (r_in, -half_len - 0.001),
        (r_in, +half_len + 0.001),
        (r_in - 0.002, +half_len + 0.001),
        (r_in - 0.002, -half_len - 0.001),
    ]
    add_lathe_profile(
        bm, core_prof, segs=12, mat_idx=M_WAFFLE,
        xf=gmat_trs(rx, ry, rz, rx_deg=90.0),
        u_range=(0.91, 0.99), v_range=(0.51, 0.99), close_bottom=False, close_top=False,
    )

    # 3. Softly draped perforated hanging front sheet peeling tangentially off +X side of roll!
    nu, nv = 4, 7
    sheet_t = 0.0016
    g_out, g_in = [], []
    for iv in range(nv + 1):
        sv = iv / nv  # 0 at tangent on roll -> 1 at bottom dangling edge (y = 0.548)
        ro, ri = [], []
        for iu in range(nu + 1):
            su = -1.0 + 2.0 * (iu / nu)
            # Gentle curl forward & subtle wavy breeze flutter at bottom hem
            gx = rx + r_out + 0.004 * math.sin(sv * math.pi * 1.1) + 0.0022 * math.sin(su * math.pi * 1.5) * sv
            gy = ry - 0.112 * sv
            gz = rz + su * (half_len - 0.001)
            ro.append(bm.verts.new(gvec(gx + sheet_t * 0.5, gy, gz)))
            ri.append(bm.verts.new(gvec(gx - sheet_t * 0.5, gy, gz)))
        g_out.append(ro)
        g_in.append(ri)

    for iv in range(nv):
        for iu in range(nu):
            u0 = 0.54 + (iu / nu) * 0.32
            u1 = 0.54 + ((iu + 1) / nu) * 0.32
            v0 = 0.96 - (iv / nv) * 0.42
            v1 = 0.96 - ((iv + 1) / nv) * 0.42
            f1 = bm.faces.new((g_out[iv][iu], g_out[iv][iu + 1], g_out[iv + 1][iu + 1], g_out[iv + 1][iu]))
            f2 = bm.faces.new((g_in[iv][iu], g_in[iv + 1][iu], g_in[iv + 1][iu + 1], g_in[iv][iu + 1]))
            for f, coords in (
                (f1, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))),
                (f2, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))),
            ):
                f.material_index = M_WAFFLE
                f.smooth = True
                for lp, c_uv in zip(f.loops, coords):
                    lp[uv].uv = c_uv


def build_hero_vacuum_toilet(materials: list[bpy.types.Material]) -> bpy.types.Object:
    root = bpy.data.objects.new("HeroVacuumToilet", None)
    root.location = Vector((0.0, 0.0, 0.0))
    bpy.context.scene.collection.objects.link(root)

    bm = bmesh.new()
    _build_toilet_cistern_grabbar_tp(bm)
    _build_hollow_vacuum_bowl_and_seat(bm)
    finalize_mesh_obj("Toilet_Main", bm, materials, root)

    # Separate named hinged lid node with EXACT pivot (+0.245, 0.432, 0.000)!
    _build_toilet_lid_hero(materials, root)

    bm_tp = bmesh.new()
    _build_toilet_paper_optional(bm_tp)
    finalize_mesh_obj("ToiletPaper_Optional", bm_tp, materials, root)

    return root


# ===========================================================================
# PART 7: STATS, MATHEMATICAL CLEARANCE VERIFICATION & GLB EXPORT
# ===========================================================================
def _compute_world_aabb_godot(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    deps = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(deps)
    mw = eo.matrix_world
    pts = [b2g(mw @ v.co) for v in eo.data.vertices]
    mn = [round(min(p[i] for p in pts), 4) for i in range(3)]
    mx = [round(max(p[i] for p in pts), 4) for i in range(3)]
    return mn, mx


def _verify_toilet_lid_clearance() -> dict:
    """
    Mathematically verifies EVERY vertex of ToiletLid_Hero rotated +86 deg around Godot +Z
    clears the concealed cistern front face (x = 0.220) and top/grab bar with ZERO clipping!
    """
    lid = bpy.data.objects["ToiletLid_Hero"]
    px, py, pz = b2g(lid.matrix_world.translation)
    th = math.radians(86.0)
    ct, st = math.cos(th), math.sin(th)
    min_x_open = 1e9
    max_y_open = -1e9
    min_y_open = 1e9
    max_x_open = -1e9
    for v in lid.data.vertices:
        dx, dy, dz = b2g(v.co)
        wx = px + dx * ct - dy * st
        wy = py + dx * st + dy * ct
        min_x_open = min(min_x_open, wx)
        max_x_open = max(max_x_open, wx)
        min_y_open = min(min_y_open, wy)
        max_y_open = max(max_y_open, wy)
    return {
        "pivot_godot": [round(px, 4), round(py, 4), round(pz, 4)],
        "open_86deg_x_range": [round(min_x_open, 4), round(max_x_open, 4)],
        "open_86deg_y_range": [round(min_y_open, 4), round(max_y_open, 4)],
        "clearance_to_cistern_front_0p220_m": round(min_x_open - 0.220, 4),
    }


def compute_suite_stats() -> dict:
    bpy.context.view_layer.update()
    total_tris = 0
    lights_count = 0
    neg_scale_nodes = []
    used_mats = set()
    nodes = {}
    assemblies = {}

    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            lights_count += 1
        if any(s < 0.0 for s in obj.scale):
            neg_scale_nodes.append(obj.name)

    for root_name in ("HeroVanityUnit", "HeroShowerUnit", "HeroVacuumToilet"):
        r_obj = bpy.data.objects[root_name]
        a_tris = 0
        a_min = [1e9, 1e9, 1e9]
        a_max = [-1e9, -1e9, -1e9]
        children_info = {}
        for ch in r_obj.children:
            if ch.type != "MESH":
                continue
            tris = sum(len(p.vertices) - 2 for p in ch.data.polygons)
            total_tris += tris
            a_tris += tris
            for m in ch.data.materials:
                if m is not None:
                    used_mats.add(m.name)
            mn, mx = _compute_world_aabb_godot(ch)
            for k in range(3):
                a_min[k] = min(a_min[k], mn[k])
                a_max[k] = max(a_max[k], mx[k])
            pivot_g = [round(c, 4) for c in b2g(ch.matrix_world.translation)]
            info = {
                "tris": tris,
                "pivot_godot": pivot_g,
                "aabb_min_godot": mn,
                "aabb_max_godot": mx,
            }
            children_info[ch.name] = info
            nodes[ch.name] = info
        assemblies[root_name] = {
            "tris": a_tris,
            "aabb_min_godot": [round(v, 4) for v in a_min],
            "aabb_max_godot": [round(v, 4) for v in a_max],
            "children": children_info,
        }

    return {
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "lights_count": lights_count,
        "negative_scale_nodes": neg_scale_nodes,
        "assemblies": assemblies,
        "nodes": nodes,
        "toilet_lid_clearance": _verify_toilet_lid_clearance(),
    }


def _read_glb_json(filepath: str) -> dict:
    with open(filepath, "rb") as f:
        magic, version, length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF", "Not a valid GLB file!"
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        assert chunk_type == b"JSON", "First GLB chunk is not JSON!"
        return json.loads(f.read(chunk_len).decode("utf-8"))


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


def build_hab_hygiene_hero(tex: dict) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    materials = [
        make_pbr_mat("Mat_Hyg_Porcelain_White", tex["porcelain"], nrm_str=0.45, coat_weight=0.45, coat_roughness=0.05),
        make_pbr_mat("Mat_Hyg_Brushed_Titanium", tex["titanium"], nrm_str=0.65),
        make_pbr_mat("Mat_Hyg_Cabinet_Slate", tex["slate"], nrm_str=0.75),
        make_pbr_mat("Mat_Hyg_Corian_Terrazzo", tex["corian"], nrm_str=0.65),
        make_pbr_mat("Mat_Hyg_Waffle_Fabric", tex["waffle"], nrm_str=1.05, sheen_weight=0.14),
        make_led_mat("Mat_Hyg_LED_Accent", tex["led"], strength=2.4),
    ]

    build_hero_vanity_unit(materials)
    build_hero_shower_unit(materials)
    build_hero_vacuum_toilet(materials)

    stats = compute_suite_stats()
    stats["file"] = os.path.basename(HYGIENE_GLB)
    stats["path"] = HYGIENE_GLB
    stats["size_mb"] = export_glb_clean(HYGIENE_GLB)

    # Verify GLB JSON directly: exact root names & exact ToiletLid_Hero translation!
    gltf = _read_glb_json(HYGIENE_GLB)
    glb_nodes_by_name = {n.get("name", ""): n for n in gltf.get("nodes", [])}
    lid_trans = glb_nodes_by_name.get("ToiletLid_Hero", {}).get("translation", [0.0, 0.0, 0.0])
    stats["glb_verified_root_nodes"] = [
        gltf["nodes"][idx]["name"] for idx in gltf["scenes"][gltf.get("scene", 0)]["nodes"]
    ]
    stats["glb_verified_lid_translation"] = [round(v, 4) for v in lid_trans]
    stats["glb_material_names"] = [m.get("name", "") for m in gltf.get("materials", [])]

    print("=" * 90)
    print(f"EXPORTED HERO HYGIENE SUITE: {HYGIENE_GLB} ({stats['size_mb']} MB, budget <= {MAX_GLB_MB} MB)")
    print(f"  TOTAL_TRIS={stats['total_tris']:,} (budget <= {MAX_TRIS:,}) | MATS={stats['material_count']} (<= {MAX_MATS})")
    print(f"  LIGHTS={stats['lights_count']} | NEG_SCALES={stats['negative_scale_nodes']}")
    print(f"  GLB ROOT NODES: {stats['glb_verified_root_nodes']}")
    print(f"  GLB ToiletLid_Hero translation: {stats['glb_verified_lid_translation']}")
    print(f"  LID +86 deg clearance check: {stats['toilet_lid_clearance']}")
    for aname, ad in stats["assemblies"].items():
        print(f"  [{aname:18s}] {ad['tris']:5d} tris | AABB={ad['aabb_min_godot']}..{ad['aabb_max_godot']}")
        for cname, cd in ad["children"].items():
            print(f"      - {cname:22s}: {cd['tris']:5d} tris | pivot={cd['pivot_godot']} | AABB={cd['aabb_min_godot']}..{cd['aabb_max_godot']}")
    print("=" * 90)

    # Hard self-verification assertions (George Washington honesty check!)
    assert stats["lights_count"] == 0, "GLB must contain ZERO lights!"
    assert len(stats["negative_scale_nodes"]) == 0, f"Negative scales found: {stats['negative_scale_nodes']}"
    assert stats["material_count"] <= MAX_MATS, f"Too many materials: {stats['material_count']}"
    assert stats["total_tris"] <= MAX_TRIS, f"Total tris {stats['total_tris']} exceeds {MAX_TRIS}!"
    assert stats["size_mb"] <= MAX_GLB_MB, f"GLB size {stats['size_mb']} MB exceeds {MAX_GLB_MB} MB!"
    for rname in ("HeroVanityUnit", "HeroShowerUnit", "HeroVacuumToilet"):
        assert rname in stats["glb_verified_root_nodes"], f"Missing root node {rname}!"
        ymin = stats["assemblies"][rname]["aabb_min_godot"][1]
        assert abs(ymin) <= 0.001, f"{rname} y_min={ymin} is not flush on floor 0.000!"
    for idx, exp in enumerate(LID_PIVOT_G):
        assert abs(lid_trans[idx] - exp) <= 0.0005, f"ToiletLid_Hero translation {lid_trans} != {LID_PIVOT_G}"
    assert stats["toilet_lid_clearance"]["clearance_to_cistern_front_0p220_m"] >= 0.008, (
        f"ToiletLid_Hero clips or grazes cistern at +86 deg: {stats['toilet_lid_clearance']}"
    )
    return stats


# ===========================================================================
# PART 8: CYCLES STUDIO QA RENDERER (RE-IMPORTS ACTUAL EXPORTED GLB!)
#   Produces:
#     1. hygiene_vanity_qa.png               (2-panel: Full Hero 3/4 + Close-Up Hollow Oval Basin/Faucet/Props)
#     2. hygiene_shower_qa.png               (2-panel: Full Hero 3/4 + Close-Up Tower Dials/Rainhead/Bottles/Drain)
#     3. hygiene_toilet_closed_and_open_qa.png (3-panel: Lid CLOSED 0° + Lid OPEN +86° Side/3Q + Top-Down Hollow Bowl & Vacuum Valve!)
# ===========================================================================
def _setup_cycles_studio(scene: bpy.types.Scene, w: int = 900, h: int = 860, samples: int = 44) -> None:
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
    scene.view_settings.exposure = 0.05

    world = bpy.data.worlds.new("HygieneQAWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.18, 0.20, 0.23, 1.0)
        bg.inputs["Strength"].default_value = 0.35

    # Floor slab (y = 0.000) in Mars hygiene slate-ceramic finish
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(2.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "_QA_Floor"
    fm = bpy.data.materials.new("_QA_FloorMat")
    fb = fm.node_tree.nodes.get("Principled BSDF")
    fb.inputs["Base Color"].default_value = (0.18, 0.20, 0.22, 1.0)
    fb.inputs["Roughness"].default_value = 0.52
    fl.data.materials.append(fm)

    # Wet wall backdrop strictly behind x = 0.000 (front face at x = -0.002 so zero Z-fighting!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=gvec(-0.082, 1.35, 0.0))
    wl = bpy.context.active_object
    wl.name = "_QA_WetWall"
    wl.scale = (0.16, 4.6, 2.7)
    wm = bpy.data.materials.new("_QA_WetWallMat")
    wb = wm.node_tree.nodes.get("Principled BSDF")
    wb.inputs["Base Color"].default_value = (0.28, 0.24, 0.21, 1.0)  # Warm Mars lavacrete-ceramic wall
    wb.inputs["Roughness"].default_value = 0.74
    wl.data.materials.append(wm)

    # Studio softbox lighting highlighting porcelain gloss, brushed titanium, and hollow bowls
    def add_area(name: str, loc_g, tgt_g, energy: float, size: float, col):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = gvec(*loc_g)
        lo.rotation_euler = (gvec(*tgt_g) - lo.location).to_track_quat("-Z", "Y").to_euler()

    add_area("_QA_Key", (2.10, 2.35, -1.25), (0.25, 0.85, 0.0), 210.0, 1.6, (1.00, 0.96, 0.91))
    add_area("_QA_Fill", (2.30, 1.55, +1.55), (0.25, 0.85, 0.0), 105.0, 2.0, (0.86, 0.92, 1.00))
    add_area("_QA_Top", (0.85, 2.55, +0.05), (0.35, 0.55, 0.0), 95.0, 1.2, (1.00, 0.97, 0.92))


def _set_subtree_visible(root_name: str, visible: bool) -> None:
    r = bpy.data.objects.get(root_name)
    if r is None:
        return
    r.hide_render = not visible
    r.hide_viewport = not visible
    for ch in r.children_recursive:
        ch.hide_render = not visible
        ch.hide_viewport = not visible


def _render_cam(scene: bpy.types.Scene, out_png: str, cam_g, tgt_g, lens_mm: float = 36.0) -> None:
    cd = bpy.data.cameras.new("_QACam")
    cd.lens = lens_mm
    cd.clip_start = 0.02
    co = bpy.data.objects.new("_QACam", cd)
    scene.collection.objects.link(co)
    co.location = gvec(*cam_g)
    co.rotation_euler = (gvec(*tgt_g) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.cameras.remove(cd, do_unlink=True)


def _stitch_labeled_panels(panels: list[tuple[str, str]], out_path: str) -> str:
    imgs = [Image.open(p).convert("RGB") for p, _ in panels]
    w, h = imgs[0].size
    bar_h = 40
    canvas = Image.new("RGB", (w * len(imgs), h + bar_h), (22, 25, 29))
    draw = ImageDraw.Draw(canvas)
    font = _load_font(20, bold=True)
    for idx, (im, (_, label)) in enumerate(zip(imgs, panels)):
        canvas.paste(im, (idx * w, bar_h))
        draw.rectangle([idx * w, 0, (idx + 1) * w - 1, bar_h - 1], fill=(28, 32, 38))
        draw.line([(idx * w, 0), (idx * w, h + bar_h)], fill=(65, 72, 80), width=2)
        draw.text((idx * w + 16, bar_h // 2), label, fill=(240, 236, 226), font=font, anchor="lm")
    canvas.save(out_path, "PNG", optimize=True)
    for p, _ in panels:
        try:
            os.remove(p)
        except OSError:
            pass
    print(f"[QA Render] Saved -> {out_path}")
    return out_path


def render_hygiene_qa_suite() -> list[str]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=HYGIENE_GLB)
    _setup_cycles_studio(scene, w=860, h=860, samples=42)

    # Add a mock chrome mirror glass pane at exact PlanarMirrorScript plane x=+0.032 ONLY during Vanity QA
    # so we verify the mirror frame cleanly surrounds PlanarMirrorScript with ZERO Z-fighting!
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=gvec(0.032, 1.520, 0.000))
    mock_mir = bpy.context.active_object
    mock_mir.name = "_QA_MockPlanarMirror"
    mock_mir.scale = (0.720, 0.920, 1.0)
    mock_mir.rotation_euler = (0.0, math.pi * 0.5, 0.0)
    mm = bpy.data.materials.new("_QA_MirrorMat")
    mb = mm.node_tree.nodes.get("Principled BSDF")
    mb.inputs["Base Color"].default_value = (0.48, 0.52, 0.56, 1.0)
    mb.inputs["Metallic"].default_value = 0.96
    mb.inputs["Roughness"].default_value = 0.04
    mock_mir.data.materials.append(mm)

    outputs = []

    # ------------------------------------------------------------------
    # 1. VANITY QA: Full Hero 3/4 + Close-Up Hollow Oval Basin & Faucet
    # ------------------------------------------------------------------
    _set_subtree_visible("HeroVanityUnit", True)
    _set_subtree_visible("HeroShowerUnit", False)
    _set_subtree_visible("HeroVacuumToilet", False)
    mock_mir.hide_render = False
    bpy.context.view_layer.update()

    p_van1 = os.path.join(QA_DIR, "_tmp_vanity_full.png")
    p_van2 = os.path.join(QA_DIR, "_tmp_vanity_basin.png")
    _render_cam(scene, p_van1, (1.88, 1.38, -1.28), (0.18, 0.96, -0.14), lens_mm=34.0)
    _render_cam(scene, p_van2, (0.86, 1.34, +0.36), (0.24, 0.84, 0.00), lens_mm=40.0)
    outputs.append(_stitch_labeled_panels(
        [
            (p_van1, "HeroVanityUnit — 3/4 Hero (Mirror Frame, LED Bars, Fluted Cabinet, Towel)"),
            (p_van2, "HeroVanityUnit — Close-Up (Hollow Oval Basin, Drain, Gooseneck Faucet, Props)"),
        ],
        os.path.join(QA_DIR, "hygiene_vanity_qa.png"),
    ))

    # ------------------------------------------------------------------
    # 2. SHOWER QA: Full Hero 3/4 + Detail Dials/Bottles/Wand + Rainhead Nubs!
    # ------------------------------------------------------------------
    _set_subtree_visible("HeroVanityUnit", False)
    _set_subtree_visible("HeroShowerUnit", True)
    _set_subtree_visible("HeroVacuumToilet", False)
    mock_mir.hide_render = True
    bpy.context.view_layer.update()

    p_shw1 = os.path.join(QA_DIR, "_tmp_shower_full.png")
    p_shw2 = os.path.join(QA_DIR, "_tmp_shower_detail.png")
    p_shw3 = os.path.join(QA_DIR, "_tmp_shower_rainhead.png")
    _render_cam(scene, p_shw1, (2.45, 1.48, -1.55), (0.48, 0.94, +0.02), lens_mm=30.0)
    _render_cam(scene, p_shw2, (1.14, 1.44, +0.82), (0.14, 1.24, +0.16), lens_mm=38.0)
    _render_cam(scene, p_shw3, (0.98, 1.62, -0.62), (0.24, 1.88, +0.06), lens_mm=40.0)
    outputs.append(_stitch_labeled_panels(
        [
            (p_shw1, "HeroShowerUnit — 3/4 Hero (Ribbed Pan, Linear Drain, Tower, Wand & Hose)"),
            (p_shw2, "HeroShowerUnit — Mid Detail (Knurled Dials, Blue/Red Rings, Caddy Bottles)"),
            (p_shw3, "HeroShowerUnit — Upper Detail (Curved Arm, Rainhead Silicone Nubs, Peg)"),
        ],
        os.path.join(QA_DIR, "hygiene_shower_qa.png"),
    ))

    # ------------------------------------------------------------------
    # 3. VACUUM TOILET QA: Lid CLOSED (0°) + Lid OPEN (+86°) + Top-Down Hollow Bowl!
    # ------------------------------------------------------------------
    _set_subtree_visible("HeroVanityUnit", False)
    _set_subtree_visible("HeroShowerUnit", False)
    _set_subtree_visible("HeroVacuumToilet", True)
    mock_mir.hide_render = True

    lid = bpy.data.objects["ToiletLid_Hero"]
    lid.rotation_mode = "XYZ"

    # Frame A: Lid CLOSED (0 deg)
    lid.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    p_toi1 = os.path.join(QA_DIR, "_tmp_toilet_closed.png")
    _render_cam(scene, p_toi1, (1.35, 0.88, -0.82), (0.28, 0.52, +0.04), lens_mm=36.0)

    # Frame B: Lid OPEN (+86 deg around Godot +Z == -86 deg around Blender +Y!)
    lid.rotation_euler = (0.0, -math.radians(86.0), 0.0)
    bpy.context.view_layer.update()
    p_toi2 = os.path.join(QA_DIR, "_tmp_toilet_open.png")
    _render_cam(scene, p_toi2, (1.35, 0.88, -0.82), (0.28, 0.52, +0.04), lens_mm=36.0)

    # Frame C: High Top-Down 3/4 Close-Up looking straight down into HOLLOW porcelain funnel,
    # stainless central vacuum flapper valve, and un-mirrored green "VAC READY" LED!
    p_toi3 = os.path.join(QA_DIR, "_tmp_toilet_hollow.png")
    _render_cam(scene, p_toi3, (0.88, 1.24, +0.26), (0.40, 0.36, 0.00), lens_mm=38.0)

    outputs.append(_stitch_labeled_panels(
        [
            (p_toi1, "HeroVacuumToilet — ToiletLid_Hero CLOSED (0 deg)"),
            (p_toi2, "HeroVacuumToilet — ToiletLid_Hero OPEN (+86 deg, ZERO Clipping!)"),
            (p_toi3, "HeroVacuumToilet — Open Bowl Close-Up (Hollow Basin, Vacuum Valve, LED)"),
        ],
        os.path.join(QA_DIR, "hygiene_toilet_closed_and_open_qa.png"),
    ))
    return outputs


def main() -> None:
    print("[Watney Protocol] Building Hero Hygiene Suite GLB (Pure Blender 5.3.1 + 2K Procedural PBR)")
    force_tex = "--refresh-tex" in sys.argv
    tex = ensure_all_textures(TEX_DIR, force=force_tex)
    stats = build_hab_hygiene_hero(tex)

    manifest_path = os.path.join(QA_DIR, "hygiene_hero_stats.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(f"[Stats] Wrote -> {manifest_path}")

    if "--render-qa" in sys.argv:
        print("[QA] Rendering Cycles studio QA plates from actual re-imported GLB...")
        render_hygiene_qa_suite()
        print("[QA] All hygiene hero QA plates complete!")


if __name__ == "__main__":
    main()
