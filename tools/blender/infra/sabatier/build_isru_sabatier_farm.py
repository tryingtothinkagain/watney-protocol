"""
ISRU-SAB-01 + ISRU-LOX-01 + ISRU-CH4-01 + ISRU-DEP-01 (26 m^2 Process Radiator)
Pad-Side Sabatier Methalox Propellant Plant & Cryogenic Tank Farm — Arcadia Planitia (+100, +310)

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).

Produces 4 clean terrain-snapped modular GLBs sharing <= 8 unified PBR materials, ALL y_min = 0.0000 m exact:
  1. isru_sabatier_skid.glb   (<= 28,000 tris) — 4.60 x 2.75 x 2.90 m open Ti frame (4.20 m w/ CO vent)
  2. isru_lox_sphere.glb      (<= 14,000 tris) — Dia 2.60 m quilted gold-Kapton MLI LOX sphere (instanced 2x)
  3. isru_ch4_tank.glb        (<= 12,000 tris) — Dia 2.60 x 4.40 m quilted silver-MLI LCH4 cryo bullet tank
  4. isru_radiator_26m2.glb   (<=  6,500 tris) — 8.50 x 3.00 m (26 m^2) N-S matte-white Z-93 radiator + valves
  5. pivot_manifest.json      — Verified per-module tris, shared materials, exact bounds, y_min, sockets & offsets

Coordinate contract (strictly verified for Godot 4.8 Forward+ via glTF export_yup=True):
  - Godot (gx, gy, gz) [+X East, +Y Up, +Z South/Outpost-facing]
  - Blender (bx, by, bz) = (gx, -gz, gy)
  - Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz).
  - ALL 4 GLBs rest strictly flush at y_min = 0.0000 m exact!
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
# ISOLATED WORKSPACE PATHS
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\sabatier"
TEX_DIR = os.path.join(BASE_DIR, "textures")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")

OUT_SKID = os.path.join(BASE_DIR, "isru_sabatier_skid.glb")
OUT_LOX = os.path.join(BASE_DIR, "isru_lox_sphere.glb")
OUT_CH4 = os.path.join(BASE_DIR, "isru_ch4_tank.glb")
OUT_RAD = os.path.join(BASE_DIR, "isru_radiator_26m2.glb")

os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


# ---------------------------------------------------------------------------
# NUMPY PBR TEXTURE SYNTHESIZER (8 SHARED PBR MATERIALS ACROSS ALL 4 GLBs!)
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
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 29)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


def _foil_crinkle_2d(sz: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Synthesizes authentic sharp-faceted aerospace Kapton/Mylar MLI foil crinkle!
    Includes bold macro foil folds (visible from 8-12 m hero shots) + sharp micro crinkles!"""
    s = 1024
    # Multi-scale ridged cellular facets: macro (freq 6, 12) + medium (24) + fine (52, 104)
    n0 = _tile_noise_2d(s, s, 6, 6, seed + 3)
    n1 = _tile_noise_2d(s, s, 12, 12, seed)
    n2 = _tile_noise_2d(s, s, 24, 24, seed + 17)
    n3 = _tile_noise_2d(s, s, 52, 52, seed + 41)
    n4 = _tile_noise_2d(s, s, 104, 104, seed + 73)

    # Ridged absolute-value waves create sharp angular foil crease lines & bright planar facets!
    r0 = 1.0 - np.abs(n0 * 2.0 - 1.0)
    r1 = 1.0 - np.abs(n1 * 2.0 - 1.0)
    r2 = 1.0 - np.abs(n2 * 2.0 - 1.0)
    r3 = 1.0 - np.abs(n3 * 2.0 - 1.0)
    r4 = 1.0 - np.abs(n4 * 2.0 - 1.0)

    # Crisp angular tension folds (NASA JWST / Apollo MLI crumpled diamond geometry!)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) / float(s)
    w_diag = 1.0 - np.abs(np.sin((xx * 9.0 + yy * 7.0 + n0 * 2.8) * math.pi))
    w_cross = 1.0 - np.abs(np.sin((xx * 7.0 - yy * 11.0 + n1 * 2.4) * math.pi))

    h_s = (
        np.power(r0, 1.55) * 0.28
        + np.power(r1, 1.50) * 0.26
        + np.power(r2, 1.50) * 0.18
        + np.power(r3, 1.55) * 0.10
        + np.power(r4, 1.50) * 0.05
        + np.power(w_diag, 1.4) * 0.07
        + np.power(w_cross, 1.4) * 0.06
    )
    h_s = (h_s - h_s.min()) / max(float(h_s.max() - h_s.min()), 1e-5)
    crease_s = np.clip((0.44 - h_s) * 2.8, 0.0, 1.0)

    if sz != s:
        rep = sz // s
        h_full = np.repeat(np.repeat(h_s, rep, axis=0), rep, axis=1)
        c_full = np.repeat(np.repeat(crease_s, rep, axis=0), rep, axis=1)
        return h_full, c_full
    return h_s, crease_s


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.8) -> np.ndarray:
    """Bottom-to-top height array -> OpenGL (+Y green up) tangent-space normal RGB [0..1]."""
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
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)


def build_shared_pbr_suite() -> dict:
    """Builds & packs ALL 8 shared PBR materials for the entire Sabatier Methalox Propellant Farm!"""
    if os.environ.get("REUSE_PBR") == "1":
        pbr_keys = ["gold_mli", "silver_mli", "z93_rad", "stainless", "gunmetal", "cfrp", "ochre"]
        all_ok = os.path.exists(os.path.join(TEX_DIR, "pbr_scada_emissive.png")) and all(
            os.path.exists(os.path.join(TEX_DIR, f"pbr_{k}_{s}.png"))
            for k in pbr_keys for s in ("alb", "orm", "nrm")
        )
        if all_ok:
            print("[PBR] REUSE_PBR=1: Loading existing 8 packed PBR texture sets from disk...")
            tex = {}
            for k in pbr_keys:
                imgs = []
                for s, cs in (("alb", "sRGB"), ("orm", "Non-Color"), ("nrm", "Non-Color")):
                    im = bpy.data.images.load(os.path.join(TEX_DIR, f"pbr_{k}_{s}.png"), check_existing=False)
                    im.colorspace_settings.name = cs
                    im.pack()
                    imgs.append(im)
                tex[k] = tuple(imgs)
            im_e = bpy.data.images.load(os.path.join(TEX_DIR, "pbr_scada_emissive.png"), check_existing=False)
            im_e.colorspace_settings.name = "sRGB"
            im_e.pack()
            tex["scada_em"] = im_e
            return tex

    _ensure_stencils()
    tex = {}
    mars_dust = np.array([0.49, 0.295, 0.205], dtype=np.float32)  # #7D4B34 Arcadia MGS-1 ferric silt

    # -----------------------------------------------------------------------
    # 1. Mat_Quilted_Gold_MLI_4K (4096 x 4096)
    #    - Top Half (V 0.5..1.0): Quilted Gold-Kapton MLI w/ vertical gore seams & silver Kapton tape
    #    - BL-Top (U 0..0.5, V 0.25..0.50): Equatorial Z-93/Al Girth Strap w/ "LOX-01" stencil
    #    - BL-Bot (U 0..0.5, V 0.00..0.25): Direct High-Contrast "LOX-01" Badge Placard
    #    - BR (U 0.5..1.0, V 0.0..0.5): Clean Seamless Quilted Gold-Kapton MLI (domes/caps)
    # -----------------------------------------------------------------------
    print("[PBR 1/8] Synthesizing Mat_Quilted_Gold_MLI_4K (4096x4096)...")
    sz = 4096
    h_gold, cr_gold = _foil_crinkle_2d(sz, seed=101)
    n_mac = np.repeat(np.repeat(_fbm_2d(1024, 1024, 8, 4, seed=109), 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    # Vertical gore panels (12 across top half) + silver Kapton seam tape!
    top_m = (yy >= 0.50).astype(np.float32)
    gore_phase = (xx * 12.0) % 1.0
    gore_dist = np.minimum(gore_phase, 1.0 - gore_phase)
    tape_m = ((gore_dist < 0.030) & (yy >= 0.50)).astype(np.float32)
    stitch_m = ((np.abs(gore_dist - 0.038) < 0.006) & (np.sin(yy * 280.0 * math.pi) > 0.2) & (yy >= 0.50)).astype(np.float32)
    # Horizontal mid-gore quilt pillow seam
    h_seam = ((np.abs(yy - 0.75) < 0.004) | (np.abs(yy - 0.58) < 0.003) | (np.abs(yy - 0.92) < 0.003)).astype(np.float32)
    tape_m = np.maximum(tape_m, h_seam * 0.75)

    # Pillow dome subtle curvature per gore
    pillow = np.sin(gore_phase * math.pi) * 0.14 * top_m

    # Rich authentic Kapton amber-gold (#C49434 -> calibrated for ACES Mars light)
    gold_base = np.array([0.82, 0.60, 0.19], dtype=np.float32)[None, None, :]
    gold_hi = np.array([0.94, 0.74, 0.29], dtype=np.float32)[None, None, :]
    silver_tape = np.array([0.80, 0.82, 0.85], dtype=np.float32)[None, None, :]

    facet_t = np.clip((h_gold - 0.35) * 1.4, 0.0, 1.0)[:, :, None]
    alb_g = gold_base * (1.0 - facet_t) + gold_hi * facet_t + (n_mac[:, :, None] - 0.5) * 0.08
    alb_g = alb_g * (1.0 - tape_m[:, :, None]) + silver_tape * tape_m[:, :, None]
    alb_g = alb_g * (1.0 - stitch_m[:, :, None] * 0.45)

    # Subtle Arcadia dust in deep foil creases (never dulls the gold gleam!)
    dust_g = np.clip(cr_gold * 0.26 * (0.45 + n_mac * 0.75) * (1.0 - tape_m * 0.7), 0.0, 0.28)
    alb_g = alb_g * (1.0 - dust_g[:, :, None]) + mars_dust[None, None, :] * dust_g[:, :, None]

    # Overlay 4K GDI+ LOX-01 equatorial collar & badge stencils in BL quadrant
    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gold_mli_4k.png"), sz, sz)
    paint_g = st_g[:, :, 3] if st_g is not None else np.zeros((sz, sz), dtype=np.float32)
    if st_g is not None:
        alb_g = _alpha_over(alb_g, st_g)

    # Height -> Crisp faceted crinkle OpenGL normal (bold authentic Kapton foil specular breakup!)
    h_tot = h_gold * 0.88 + pillow + tape_m * 0.08 - stitch_m * 0.16
    # Flatten crinkle smoothly on painted collar/badge region (BL) so typography stays laser-sharp!
    bl_m = ((yy < 0.50) & (xx < 0.50)).astype(np.float32)
    h_tot = h_tot * (1.0 - bl_m * 0.90) + (0.5 + (n_mac - 0.5) * 0.06) * (bl_m * 0.90)
    nrm_g = _height_to_normal_gl(h_tot, strength=5.8)

    # ORM: Gold Kapton metallic=0.86, roughness=0.26..0.38; Z-93 collar matte=0.68, metallic=0.06
    ao_g = np.clip(0.95 - cr_gold * 0.28 * (1.0 - bl_m) - stitch_m * 0.22, 0.55, 1.0)
    rgh_g = np.clip(0.28 + cr_gold * 0.14 + dust_g * 0.42 - tape_m * 0.06, 0.20, 0.82)
    met_g = np.clip(0.87 + tape_m * 0.04 - dust_g * 0.55, 0.25, 0.92)
    # Matte painted band / placard in BL
    rgh_g = rgh_g * (1.0 - paint_g) + (0.64 + (n_mac - 0.5) * 0.08) * paint_g
    met_g = met_g * (1.0 - paint_g) + 0.08 * paint_g
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    tex["gold_mli"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gold_mli_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gold_mli_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gold_mli_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, h_gold, cr_gold, h_tot

    # -----------------------------------------------------------------------
    # 2. Mat_Quilted_Silver_MLI_4K (4096 x 4096)
    #    - Top Half (V 0.5..1.0): Quilted Silver-Mylar MLI w/ thin gold-Kapton seam tape
    #    - BL-Top (U 0..0.5, V 0.25..0.50): Crisp "LCH4-01 // FLAMMABLE CRYO" Placard
    #    - BL-Bot (U 0..0.5, V 0.00..0.25): Z-93 White Thermal Saddle Band
    #    - BR (U 0.5..1.0, V 0.0..0.5): Clean Seamless Quilted Silver-Mylar MLI
    # -----------------------------------------------------------------------
    print("[PBR 2/8] Synthesizing Mat_Quilted_Silver_MLI_4K (4096x4096)...")
    h_sil, cr_sil = _foil_crinkle_2d(sz, seed=202)
    s_panel = (xx * 8.0) % 1.0
    s_dist = np.minimum(s_panel, 1.0 - s_panel)
    gtape_m = ((s_dist < 0.024) & (yy >= 0.50)).astype(np.float32)
    s_hseam = ((np.abs(yy - 0.75) < 0.004) & (yy >= 0.50)).astype(np.float32)
    gtape_m = np.maximum(gtape_m, s_hseam * 0.85)

    sil_base = np.array([0.75, 0.775, 0.81], dtype=np.float32)[None, None, :]
    sil_hi = np.array([0.88, 0.90, 0.93], dtype=np.float32)[None, None, :]
    gold_trim = np.array([0.82, 0.60, 0.20], dtype=np.float32)[None, None, :]

    sfacet = np.clip((h_sil - 0.35) * 1.4, 0.0, 1.0)[:, :, None]
    alb_s = sil_base * (1.0 - sfacet) + sil_hi * sfacet + (n_mac[:, :, None] - 0.5) * 0.07
    alb_s = alb_s * (1.0 - gtape_m[:, :, None]) + gold_trim * gtape_m[:, :, None]

    dust_s = np.clip(cr_sil * 0.24 * (0.45 + n_mac * 0.75) * (1.0 - gtape_m * 0.6), 0.0, 0.26)
    alb_s = alb_s * (1.0 - dust_s[:, :, None]) + mars_dust[None, None, :] * dust_s[:, :, None]

    st_s = _load_img_rgba(os.path.join(TEX_DIR, "stencil_silver_mli_4k.png"), sz, sz)
    paint_s = st_s[:, :, 3] if st_s is not None else np.zeros((sz, sz), dtype=np.float32)
    if st_s is not None:
        alb_s = _alpha_over(alb_s, st_s)

    h_st = h_sil * 0.88 + gtape_m * 0.07
    h_st = h_st * (1.0 - bl_m * 0.90) + (0.5 + (n_mac - 0.5) * 0.06) * (bl_m * 0.90)
    nrm_s = _height_to_normal_gl(h_st, strength=5.6)

    ao_s = np.clip(0.95 - cr_sil * 0.26 * (1.0 - bl_m), 0.56, 1.0)
    rgh_s = np.clip(0.25 + cr_sil * 0.13 + dust_s * 0.42, 0.19, 0.80)
    met_s = np.clip(0.89 - dust_s * 0.55, 0.28, 0.93)
    rgh_s = rgh_s * (1.0 - paint_s) + (0.68 + (n_mac - 0.5) * 0.08) * paint_s
    met_s = met_s * (1.0 - paint_s) + 0.05 * paint_s
    orm_s = np.stack((ao_s, rgh_s, met_s), axis=-1)

    tex["silver_mli"] = (
        _save_rgba_png(alb_s, os.path.join(TEX_DIR, "pbr_silver_mli_alb.png"), "sRGB"),
        _save_rgba_png(orm_s, os.path.join(TEX_DIR, "pbr_silver_mli_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_s, os.path.join(TEX_DIR, "pbr_silver_mli_nrm.png"), "Non-Color"),
    )
    del alb_s, orm_s, nrm_s, st_s, h_sil, cr_sil, h_st

    # -----------------------------------------------------------------------
    # 3. Mat_Z93_Radiator_4K (4096 x 4096)
    #    - Left Half (U 0..0.5): Matte-White Z-93 Heat-Pipe Ribbed Radiator Cassettes + Stencil
    #    - Right Half (U 0.5..1.0): Clean Matte-White Z-93 Sunshield Umbrella Caps & Collars
    # -----------------------------------------------------------------------
    print("[PBR 3/8] Synthesizing Mat_Z93_Radiator_4K (4096x4096)...")
    left_m = (xx < 0.50).astype(np.float32)
    right_m = 1.0 - left_m

    # Vertical heat-pipe fin micro-ribs on left half (32 crisp vertical channels) + horizontal collector seam
    rib_wave = 0.5 + 0.5 * np.sin(xx * 64.0 * 2.0 * math.pi)
    rib_prof = np.power(rib_wave, 0.65)
    h_seam_r = ((np.abs(yy - 0.06) < 0.005) | (np.abs(yy - 0.94) < 0.005) | (np.abs(yy - 0.50) < 0.003)).astype(np.float32)
    # Subtle radial panel seams on right half (sunshield umbrella gore lines!)
    sun_seam = ((np.abs(((xx - 0.5) * 16.0) % 1.0 - 0.5) > 0.488) & (xx >= 0.50)).astype(np.float32)

    z93_col = np.array([0.845, 0.835, 0.810], dtype=np.float32)[None, None, :]  # #DFDDD7 calibrated for Mars ACES
    alb_r = z93_col + (n_mac[:, :, None] - 0.5) * 0.065 + (rib_prof[:, :, None] - 0.5) * 0.035 * left_m[:, :, None]
    alb_r = alb_r * (1.0 - h_seam_r[:, :, None] * 0.24 * left_m[:, :, None])
    alb_r = alb_r * (1.0 - sun_seam[:, :, None] * 0.16)

    # Subtle wind-blown Arcadia ferric dust along lower 18% of radiator panels
    low_dust_r = np.clip((0.20 - yy) / 0.20, 0.0, 1.0) * left_m * (0.45 + n_mac * 0.85) * 0.32
    soft_dust_r = np.clip((n_mac - 0.42) * 0.24, 0.0, 0.12) * right_m
    dust_r = np.clip(low_dust_r + soft_dust_r, 0.0, 0.36)
    alb_r = alb_r * (1.0 - dust_r[:, :, None]) + mars_dust[None, None, :] * dust_r[:, :, None]

    st_r = _load_img_rgba(os.path.join(TEX_DIR, "stencil_z93_rad_4k.png"), sz, sz)
    if st_r is not None:
        alb_r = _alpha_over(alb_r, st_r)

    h_r = (
        (0.5 + (rib_prof - 0.5) * 0.42 - h_seam_r * 0.28) * left_m
        + (0.5 - sun_seam * 0.22) * right_m
        + (n_mac - 0.5) * 0.08
    )
    nrm_r = _height_to_normal_gl(h_r, strength=3.4)
    ao_r = np.clip(0.95 - (1.0 - rib_prof) * 0.14 * left_m - h_seam_r * 0.25 * left_m - sun_seam * 0.18, 0.62, 1.0)
    rgh_r = np.clip(0.73 + (n_mac - 0.5) * 0.10 + dust_r * 0.22, 0.62, 0.94)
    met_r = np.clip(0.03 * (1.0 - dust_r), 0.01, 0.06)
    orm_r = np.stack((ao_r, rgh_r, met_r), axis=-1)

    tex["z93_rad"] = (
        _save_rgba_png(alb_r, os.path.join(TEX_DIR, "pbr_z93_rad_alb.png"), "sRGB"),
        _save_rgba_png(orm_r, os.path.join(TEX_DIR, "pbr_z93_rad_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_r, os.path.join(TEX_DIR, "pbr_z93_rad_nrm.png"), "Non-Color"),
    )
    del alb_r, orm_r, nrm_r, st_r, h_r, rib_wave, rib_prof

    # -----------------------------------------------------------------------
    # 4. Mat_Stainless_Process_2K (2048 x 2048)
    #    - Left Half (U 0..0.5): Cold-rolled Brushed 316L Stainless Steel w/ ring-weld bands
    #    - Top-Right (U 0.5..1.0, V 0.5..1.0): Braided Stainless Steel Cryo Flex Hose
    #    - Bot-Right (U 0.5..1.0, V 0.0..0.5): Bead-Blasted Anodized 7075-T6 Aluminum (SOEC/Louvers)
    # -----------------------------------------------------------------------
    print("[PBR 4/8] Synthesizing Mat_Stainless_Process_2K (2048x2048)...")
    sz2 = 2048
    n2 = np.repeat(np.repeat(_fbm_2d(512, 512, 10, 4, seed=401), 4, axis=0), 4, axis=1)
    br_h = np.repeat(np.repeat(_tile_noise_2d(512, 128, 220, 12, seed=402), 4, axis=0), 16, axis=1)
    yy2, xx2 = np.mgrid[0:sz2, 0:sz2].astype(np.float32) / float(sz2)

    alb_st = np.zeros((sz2, sz2, 3), dtype=np.float32)
    rgh_st = np.zeros((sz2, sz2), dtype=np.float32)
    met_st = np.zeros((sz2, sz2), dtype=np.float32)
    h_st2 = np.full((sz2, sz2), 0.5, dtype=np.float32)

    # Left half: Brushed 316L Stainless Steel (#CED3DA) with circumferential weld rings
    weld = (np.abs(((yy2 * 4.0) % 1.0) - 0.5) > 0.482).astype(np.float32)
    st_grain = (br_h * 0.55 + n2 * 0.45 - 0.5) * 0.08
    ss_col = np.array([0.78, 0.805, 0.835], dtype=np.float32)[None, None, :] + st_grain[:, :1024, None]
    # Subtle warm weld-temper discoloration along weld seam
    weld_col = np.array([0.62, 0.56, 0.50], dtype=np.float32)[None, None, :]
    alb_st[:, :1024] = ss_col * (1.0 - weld[:, :1024, None] * 0.55) + weld_col * (weld[:, :1024, None] * 0.55)
    rgh_st[:, :1024] = 0.25 + st_grain[:, :1024] * 0.8 + weld[:, :1024] * 0.16
    met_st[:, :1024] = 0.89 - weld[:, :1024] * 0.10
    h_st2[:, :1024] = 0.5 + st_grain[:, :1024] * 0.9 + weld[:, :1024] * 0.22

    # Top-Right: Woven Braided Stainless Flex Hose
    braid_a = np.abs(np.sin((xx2[1024:, 1024:] * 64.0 + yy2[1024:, 1024:] * 64.0) * math.pi))
    braid_b = np.abs(np.sin((xx2[1024:, 1024:] * 64.0 - yy2[1024:, 1024:] * 64.0) * math.pi))
    braid_h = np.maximum(np.power(braid_a, 0.55), np.power(braid_b, 0.55))
    alb_st[1024:, 1024:] = np.array([0.64, 0.67, 0.71], dtype=np.float32)[None, None, :] + (braid_h[:, :, None] - 0.5) * 0.22
    rgh_st[1024:, 1024:] = 0.34 - (braid_h - 0.5) * 0.12
    met_st[1024:, 1024:] = 0.86
    h_st2[1024:, 1024:] = braid_h

    # Bot-Right: Anodized 7075-T6 Aluminum (#A0A6AC) w/ fine bead-blast & cooling micro-ribs
    rib_al = 0.5 + 0.5 * np.sin(yy2[:1024, 1024:] * 48.0 * 2.0 * math.pi)
    alb_st[:1024, 1024:] = np.array([0.60, 0.625, 0.655], dtype=np.float32)[None, None, :] + (n2[:1024, 1024:, None] - 0.5) * 0.08
    rgh_st[:1024, 1024:] = 0.37 + (n2[:1024, 1024:] - 0.5) * 0.09
    met_st[:1024, 1024:] = 0.79
    h_st2[:1024, 1024:] = 0.5 + (rib_al - 0.5) * 0.18 + (n2[:1024, 1024:] - 0.5) * 0.10

    nrm_st = _height_to_normal_gl(h_st2, strength=3.0)
    ao_st = np.clip(0.84 + (h_st2 - 0.5) * 0.36, 0.52, 1.0)
    orm_st = np.stack((ao_st, np.clip(rgh_st, 0.18, 0.85), np.clip(met_st, 0.40, 0.94)), axis=-1)

    tex["stainless"] = (
        _save_rgba_png(alb_st, os.path.join(TEX_DIR, "pbr_stainless_alb.png"), "sRGB"),
        _save_rgba_png(orm_st, os.path.join(TEX_DIR, "pbr_stainless_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_st, os.path.join(TEX_DIR, "pbr_stainless_nrm.png"), "Non-Color"),
    )
    del alb_st, orm_st, nrm_st, h_st2, n2, br_h, yy2, xx2

    # -----------------------------------------------------------------------
    # 5. Mat_Gunmetal_Frame_4K (4096 x 4096)
    #    - TL (U 0..0.5, V 0.5..1.0): Bead-Blasted Dark Titanium / Gunmetal (#32363C) Structural Frame
    #    - TR (U 0.5..1.0, V 0.5..1.0): Heavy Arcadia Basalt-Dusted Ground Sand-Pads & Saddles
    #    - BL (U 0..0.5, V 0.0..0.5): Diamond-Tread / Perforated Skid Deck Grating
    #    - BR (U 0.5..1.0, V 0.0..0.5): 4K GDI+ Bourdon Pressure Gauges, SCADA Fascia & Valve Legend!
    # -----------------------------------------------------------------------
    print("[PBR 5/8] Synthesizing Mat_Gunmetal_Frame_4K (4096x4096)...")
    br4 = np.repeat(np.repeat(_tile_noise_2d(1024, 256, 200, 16, seed=501), 4, axis=0), 16, axis=1)
    grain_m = (n_mac * 0.62 + br4 * 0.38 - 0.5) * 0.085

    alb_m = np.array([0.205, 0.220, 0.242], dtype=np.float32)[None, None, :] + grain_m[:, :, None]
    rgh_m = np.full((sz, sz), 0.47, dtype=np.float32) + grain_m * 1.2
    met_m = np.full((sz, sz), 0.63, dtype=np.float32)
    h_m = 0.5 + grain_m * 0.9

    # TR (y>=2048, x>=2048): Heavy Arcadia Basalt Dust-Grounded Sand-Pads (#7D4B34 pooled on gunmetal!)
    tr_dust = np.clip(0.56 + (n_mac[2048:, 2048:] - 0.5) * 0.62, 0.22, 0.88)
    alb_m[2048:, 2048:] = alb_m[2048:, 2048:] * (1.0 - tr_dust[:, :, None]) + mars_dust[None, None, :] * tr_dust[:, :, None]
    rgh_m[2048:, 2048:] = np.clip(0.52 + tr_dust * 0.44, 0.50, 0.95)
    met_m[2048:, 2048:] = np.clip(0.58 * (1.0 - tr_dust * 0.92), 0.02, 0.55)
    h_m[2048:, 2048:] = 0.5 + (n_mac[2048:, 2048:] - 0.5) * 0.35

    # BL (y<2048, x<2048): Perforated Diamond-Plate Aerospace Deck Grating + settled regolith dust
    gx_d = (xx[:2048, :2048] * 48.0) % 1.0
    gy_d = (yy[:2048, :2048] * 48.0) % 1.0
    diam = np.abs(gx_d - 0.5) + np.abs(gy_d - 0.5)
    lug = np.clip((0.36 - diam) * 5.0, 0.0, 1.0)
    hole = np.clip((diam - 0.72) * 8.0, 0.0, 1.0)
    bl_dust = np.clip((1.0 - lug) * 0.40 * (0.5 + n_mac[:2048, :2048]), 0.0, 0.48)
    alb_bl = np.array([0.19, 0.205, 0.225], dtype=np.float32)[None, None, :] + lug[:, :, None] * 0.09 - hole[:, :, None] * 0.12
    alb_m[:2048, :2048] = alb_bl * (1.0 - bl_dust[:, :, None]) + mars_dust[None, None, :] * bl_dust[:, :, None]
    rgh_m[:2048, :2048] = np.clip(0.46 + bl_dust * 0.44 - lug * 0.08, 0.34, 0.94)
    met_m[:2048, :2048] = np.clip(0.62 - bl_dust * 0.50, 0.06, 0.68)
    h_m[:2048, :2048] = 0.5 + lug * 0.32 - hole * 0.30

    # Overlay 4K GDI+ Gauges, SCADA Fascia & Valve Legend into BR quadrant (y<2048, x>=2048)
    st_m = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_4k.png"), sz, sz)
    paint_m = st_m[:, :, 3] if st_m is not None else np.zeros((sz, sz), dtype=np.float32)
    if st_m is not None:
        alb_m = _alpha_over(alb_m, st_m)
    # Glossy glass cover over gauges (y=1024..2048, x=2048..3072 -> Blender bottom-up: GDI y 2048..3072 is Blender row 1024..2048!)
    rgh_m = rgh_m * (1.0 - paint_m) + 0.38 * paint_m
    met_m = met_m * (1.0 - paint_m) + 0.10 * paint_m
    rgh_m[1024:2048, 2048:3072] = 0.16  # Clean instrument glass over Bourdon pressure gauges!
    h_m[0:2048, 2048:4096] = 0.5 + (n_mac[0:2048, 2048:4096] - 0.5) * 0.04

    nrm_m = _height_to_normal_gl(h_m, strength=3.0)
    ao_m = np.clip(0.92 + (h_m - 0.5) * 0.45, 0.50, 1.0)
    orm_m = np.stack((ao_m, np.clip(rgh_m, 0.14, 0.96), np.clip(met_m, 0.02, 0.72)), axis=-1)

    tex["gunmetal"] = (
        _save_rgba_png(alb_m, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_m, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_m, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_m, orm_m, nrm_m, st_m, h_m, br4

    # -----------------------------------------------------------------------
    # 6. Mat_CFRP_ThermalBreak_2K (2048 x 2048)
    #    - Left Half (U 0..0.5): Woven 2x2 Twill Dark Carbon-Fiber Struts (#24272B)
    #    - Right Half (U 0.5..1.0): G10/FR4 Cryogenic Thermal Isolator Collars (#9C8B68)
    # -----------------------------------------------------------------------
    print("[PBR 6/8] Synthesizing Mat_CFRP_ThermalBreak_2K (2048x2048)...")
    sz2 = 2048
    n_c = np.repeat(np.repeat(_fbm_2d(512, 512, 10, 4, seed=601), 4, axis=0), 4, axis=1)
    yy2, xx2 = np.mgrid[0:sz2, 0:sz2].astype(np.float32) / float(sz2)

    twill = (np.floor(xx2 * 160.0) + np.floor(yy2 * 160.0)) % 4.0
    cfrp_h = np.where(twill < 2.0, 0.58 + 0.14 * np.sin(xx2 * 160.0 * math.pi), 0.42 + 0.14 * np.sin(yy2 * 160.0 * math.pi))

    alb_cf = np.zeros((sz2, sz2, 3), dtype=np.float32)
    rgh_cf = np.zeros((sz2, sz2), dtype=np.float32)
    met_cf = np.zeros((sz2, sz2), dtype=np.float32)
    h_cf = np.full((sz2, sz2), 0.5, dtype=np.float32)

    # Left half: Dark matte woven CFRP (#24272B)
    alb_cf[:, :1024] = np.array([0.14, 0.15, 0.17], dtype=np.float32)[None, None, :] + (cfrp_h[:, :1024, None] - 0.5) * 0.08
    rgh_cf[:, :1024] = 0.45 + (cfrp_h[:, :1024] - 0.5) * 0.12
    met_cf[:, :1024] = 0.12
    h_cf[:, :1024] = cfrp_h[:, :1024]

    # Right half: Warm machined G10/FR4 cryogenic isolator composite (#9C8B68) w/ fine lathe grooves
    lathe = 0.5 + 0.5 * np.sin(yy2[:, 1024:] * 96.0 * 2.0 * math.pi)
    alb_cf[:, 1024:] = np.array([0.58, 0.52, 0.39], dtype=np.float32)[None, None, :] + (n_c[:, 1024:, None] - 0.5) * 0.07
    rgh_cf[:, 1024:] = 0.58 + (n_c[:, 1024:] - 0.5) * 0.08
    met_cf[:, 1024:] = 0.05
    h_cf[:, 1024:] = 0.5 + (lathe - 0.5) * 0.20 + (n_c[:, 1024:] - 0.5) * 0.08

    nrm_cf = _height_to_normal_gl(h_cf, strength=3.0)
    ao_cf = np.clip(0.76 + (h_cf - 0.5) * 0.35, 0.50, 1.0)
    orm_cf = np.stack((ao_cf, np.clip(rgh_cf, 0.28, 0.85), np.clip(met_cf, 0.02, 0.25)), axis=-1)

    tex["cfrp"] = (
        _save_rgba_png(alb_cf, os.path.join(TEX_DIR, "pbr_cfrp_alb.png"), "sRGB"),
        _save_rgba_png(orm_cf, os.path.join(TEX_DIR, "pbr_cfrp_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_cf, os.path.join(TEX_DIR, "pbr_cfrp_nrm.png"), "Non-Color"),
    )
    del alb_cf, orm_cf, nrm_cf, h_cf, n_c, yy2, xx2

    # -----------------------------------------------------------------------
    # 7. Mat_SafetyOchre_Hazard_4K (4096 x 4096)
    #    - Top Half (V 0.5..1.0): "ISRU-SAB-01 // METHALOX" Hero Safety-Ochre Placard
    #    - Bot-Left (U 0..0.5, V 0..0.5): Weathered Muted Meridian Safety-Ochre Enamel (#BD7D26)
    #    - Bot-Right (U 0.5..1.0, V 0..0.5): Hazard Chevrons + "EXPLOSIVE CH4/LOX — NO IGNITION"
    # -----------------------------------------------------------------------
    print("[PBR 7/8] Synthesizing Mat_SafetyOchre_Hazard_4K (4096x4096)...")
    ochre_base = np.array([0.74, 0.49, 0.15], dtype=np.float32)[None, None, :]  # #BD7D26
    alb_o = ochre_base + (n_mac[:, :, None] - 0.5) * 0.075

    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_4k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_4k.png"), sz, sz)
    if st_o is not None:
        alb_o = _alpha_over(alb_o, st_o)

    # Very light aerospace dust speckling along edges (keeps typography razor-crisp!)
    dust_o = np.clip((n_mac - 0.55) * 0.25, 0.0, 0.14)
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust[None, None, :] * dust_o[:, :, None]

    h_ob = ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_o = h_ob + (n_mac - 0.5) * 0.06
    nrm_o = _height_to_normal_gl(h_o, strength=2.6)
    ao_o = np.clip(0.94 + (h_ob - 0.5) * 0.40, 0.62, 1.0)
    rgh_o = np.clip(0.54 + (n_mac - 0.5) * 0.10 + dust_o * 0.25, 0.42, 0.85)
    met_o = np.clip(0.14 - dust_o * 0.10, 0.04, 0.18)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    tex["ochre"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_ochre_nrm.png"), "Non-Color"),
    )
    del alb_o, orm_o, nrm_o, st_o, ht_o, h_o, h_ob, n_mac, yy, xx

    # -----------------------------------------------------------------------
    # 8. Mat_SCADA_Emissive (256 x 256 4-band indicator strip — 1 slot for Green/Amber/Red/Screen!)
    #    - U 0.00..0.25: Green PRODUCTION LED
    #    - U 0.25..0.50: Warm Amber ZBO-STANDBY LED
    #    - U 0.50..0.75: Dim Red VENT Alarm LED
    #    - U 0.75..1.00: Subtle Dark-Teal SCADA Backlight Glow
    # -----------------------------------------------------------------------
    print("[PBR 8/8] Synthesizing Mat_SCADA_Emissive (256x256 4-band aerospace indicator)...")
    es = 256
    em_arr = np.zeros((es, es, 3), dtype=np.float32)
    em_arr[:, 0:64] = np.array([0.24, 0.92, 0.42], dtype=np.float32)    # Green PRODUCTION
    em_arr[:, 64:128] = np.array([0.96, 0.68, 0.18], dtype=np.float32)  # Amber ZBO-STANDBY
    em_arr[:, 128:192] = np.array([0.78, 0.18, 0.12], dtype=np.float32) # Dim Red VENT
    em_arr[:, 192:256] = np.array([0.12, 0.34, 0.30], dtype=np.float32) # Subtle SCADA Screen
    tex["scada_em"] = _save_rgba_png(em_arr, os.path.join(TEX_DIR, "pbr_scada_emissive.png"), "sRGB")

    return tex


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN SHARED MATERIAL LIBRARY (EXACTLY 8 MATERIALS!)
# ---------------------------------------------------------------------------
def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_shared_materials(tex: dict) -> dict:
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

        img_alb, img_orm, img_nrm = tex[key]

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

    # Material 8: Subtle Aerospace SCADA Status LEDs & Screen Indicator (ZERO sci-fi neon!)
    mat_em = bpy.data.materials.new(name="Mat_SCADA_Emissive")
    mat_em.use_nodes = True
    nt_e = mat_em.node_tree
    nt_e.nodes.clear()
    out_e = nt_e.nodes.new("ShaderNodeOutputMaterial")
    bsdf_e = nt_e.nodes.new("ShaderNodeBsdfPrincipled")
    nt_e.links.new(bsdf_e.outputs["BSDF"], out_e.inputs["Surface"])
    n_em = nt_e.nodes.new("ShaderNodeTexImage")
    n_em.image = tex["scada_em"]
    nt_e.links.new(n_em.outputs["Color"], bsdf_e.inputs["Base Color"])
    nt_e.links.new(n_em.outputs["Color"], bsdf_e.inputs["Emission Color"])
    bsdf_e.inputs["Emission Strength"].default_value = 1.9
    bsdf_e.inputs["Roughness"].default_value = 0.22
    bsdf_e.inputs["Metallic"].default_value = 0.05

    return {
        "gold_mli": make_pbr("Mat_Quilted_Gold_MLI_4K", "gold_mli", normal_str=1.22),
        "silver_mli": make_pbr("Mat_Quilted_Silver_MLI_4K", "silver_mli", normal_str=1.18),
        "z93_rad": make_pbr("Mat_Z93_Radiator_4K", "z93_rad", normal_str=1.08),
        "stainless": make_pbr("Mat_Stainless_Process_2K", "stainless", normal_str=1.05),
        "gunmetal": make_pbr("Mat_Gunmetal_Frame_4K", "gunmetal", normal_str=1.08),
        "cfrp": make_pbr("Mat_CFRP_ThermalBreak_2K", "cfrp", normal_str=1.12),
        "ochre": make_pbr("Mat_SafetyOchre_Hazard_4K", "ochre", normal_str=1.00),
        "scada_em": mat_em,
    }


# ---------------------------------------------------------------------------
# UV SUB-RECT CONSTANTS (All 8 Shared Materials)
# ---------------------------------------------------------------------------
# Mat_Quilted_Gold_MLI_4K
UV_GOLD_GORE = (0.005, 0.505, 0.995, 0.995)
UV_GOLD_CLEAN = (0.505, 0.005, 0.995, 0.495)
UV_GOLD_BAND = (0.005, 0.255, 0.495, 0.495)
UV_GOLD_BADGE = (0.022, 0.018, 0.478, 0.232)

# Mat_Quilted_Silver_MLI_4K
UV_SILVER_GORE = (0.005, 0.505, 0.995, 0.995)
UV_SILVER_CLEAN = (0.505, 0.005, 0.995, 0.495)
UV_SILVER_PLACARD = (0.014, 0.262, 0.486, 0.486)
UV_SILVER_SADDLE = (0.005, 0.005, 0.495, 0.245)

# Mat_Z93_Radiator_4K
UV_Z93_CASSETTE = (0.005, 0.005, 0.495, 0.995)
UV_Z93_CLEAN = (0.505, 0.005, 0.995, 0.995)

# Mat_Stainless_Process_2K
UV_SS_BRUSHED = (0.01, 0.01, 0.49, 0.99)
UV_SS_BRAID = (0.51, 0.51, 0.99, 0.99)
UV_AL_ANODIZED = (0.51, 0.01, 0.99, 0.49)

# Mat_Gunmetal_Frame_4K
UV_GUN_FRAME = (0.01, 0.51, 0.49, 0.99)
UV_GUN_DUSTPAD = (0.51, 0.51, 0.99, 0.99)
UV_GUN_GRATING = (0.01, 0.01, 0.49, 0.49)
UV_GAUGE_1 = (0.504, 0.379, 0.621, 0.496)   # SABATIER bar
UV_GAUGE_2 = (0.629, 0.379, 0.746, 0.496)   # SOEC O2 bar
UV_GAUGE_3 = (0.504, 0.254, 0.621, 0.371)   # CO2 CRYO kPa
UV_GAUGE_4 = (0.629, 0.254, 0.746, 0.371)   # GLYCOL bar
UV_SCADA_DOOR = (0.752, 0.252, 0.998, 0.498)
UV_VALVE_TAG = (0.506, 0.006, 0.994, 0.244)

# Mat_CFRP_ThermalBreak_2K
UV_CFRP_TWILL = (0.01, 0.01, 0.49, 0.99)
UV_G10_ISO = (0.51, 0.01, 0.99, 0.99)

# Mat_SafetyOchre_Hazard_4K
UV_OCHRE_HERO = (0.006, 0.506, 0.994, 0.994)
UV_OCHRE_CLEAN = (0.01, 0.01, 0.49, 0.49)
UV_OCHRE_CHEVRON = (0.505, 0.348, 0.995, 0.495)
UV_OCHRE_HAZARD = (0.505, 0.005, 0.995, 0.340)

# Mat_SCADA_Emissive
UV_LED_GREEN = (0.04, 0.10, 0.21, 0.90)
UV_LED_AMBER = (0.29, 0.10, 0.46, 0.90)
UV_LED_RED = (0.54, 0.10, 0.71, 0.90)
UV_LED_SCREEN = (0.79, 0.10, 0.96, 0.90)


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (GODOT COORDS, AUTO-UV, WATERTIGHT!)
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
                u = (c.y - miny) / ry
                v = (c.z - minz) / rz
            elif ay >= ax and ay >= az:
                u = (c.x - minx) / rx
                v = (c.z - minz) / rz
            else:
                u = (c.x - minx) / rx
                v = (c.y - miny) / ry
            lp[uv_layer].uv = (u0 + u * du, v0 + v * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    rot_euler_b: Euler | None = None,
    bevel: float = 0.0,
) -> list:
    before = set(bm.faces)
    sx, sy, sz = gsize(*size_g)
    m_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    m_rot = rot_euler_b.to_matrix().to_4x4() if rot_euler_b is not None else Matrix.Identity(4)
    m_loc = Matrix.Translation(gvec(*center_g))
    xf = m_loc @ m_rot @ m_scale
    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    new_faces = [f for f in bm.faces if f not in before]
    if bevel > 0.0:
        edges = list({e for f in new_faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        new_faces = [f for f in bm.faces if f not in before]
    for f in new_faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    _uv_box_project(bm, new_faces, uv_rect)
    return new_faces


def add_uv_quad(
    bm: bmesh.types.BMesh,
    bl_g: tuple[float, float, float],
    br_g: tuple[float, float, float],
    tr_g: tuple[float, float, float],
    tl_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> bmesh.types.BMFace:
    """Explicit oriented quad in Godot coords with exact left-to-right, bottom-to-top UV!"""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    v_bl = bm.verts.new(gvec(*bl_g))
    v_br = bm.verts.new(gvec(*br_g))
    v_tr = bm.verts.new(gvec(*tr_g))
    v_tl = bm.verts.new(gvec(*tl_g))
    f = bm.faces.new((v_bl, v_br, v_tr, v_tl))
    f.material_index = mat_idx
    f.smooth = False
    uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_ends: bool = True,
    smooth: bool = True,
) -> list:
    a = gvec(*p0_g)
    b = gvec(*p1_g)
    diff = b - a
    length = diff.length
    if length < 1e-5:
        return []
    mid = (a + b) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    xf = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=xf,
    )
    vset = set(res["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_ring_flange(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    axis_g: tuple[float, float, float],
    r_outer: float,
    thickness: float,
    n_bolts: int,
    bolt_r_ring: float,
    mat_flange: int,
    uv_flange: tuple[float, float, float, float],
    mat_bolt: int,
    uv_bolt: tuple[float, float, float, float],
    segs: int = 16,
) -> None:
    """Adds a bolted circular aerospace pipe/vessel flange with real 3D hex bolt bosses!"""
    ax = Vector(axis_g).normalized()
    c = Vector(center_g)
    p0 = c - ax * (thickness * 0.5)
    p1 = c + ax * (thickness * 0.5)
    add_cyl_between(bm, tuple(p0), tuple(p1), r_outer, r_outer, segs, mat_flange, uv_flange, True, True)
    if n_bolts <= 0:
        return
    ref = Vector((0.0, 1.0, 0.0)) if abs(ax.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    b_rad = max(0.008, min(0.022, (r_outer - bolt_r_ring) * 0.45))
    b_len = thickness + b_rad * 2.2
    for i in range(n_bolts):
        ang = 2.0 * math.pi * i / n_bolts
        bc = c + (u * math.cos(ang) + v * math.sin(ang)) * bolt_r_ring
        add_cyl_between(bm, tuple(bc - ax * (b_len * 0.5)), tuple(bc + ax * (b_len * 0.5)), b_rad, b_rad, 6, mat_bolt, uv_bolt, True, False)


def add_spoked_handwheel(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    axis_g: tuple[float, float, float],
    radius: float,
    mat_wheel: int,
    uv_wheel: tuple[float, float, float, float],
    mat_hub: int,
    uv_hub: tuple[float, float, float, float],
    rim_segs: int = 16,
    spokes: int = 4,
) -> None:
    """Adds a crisp 3D spoked cryo/glycol valve handwheel (torus rim + central hub + spokes)."""
    ax = Vector(axis_g).normalized()
    c = Vector(center_g)
    ref = Vector((0.0, 1.0, 0.0)) if abs(ax.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    tube_r = max(0.011, radius * 0.115)

    # Torus rim built as ring of cylindrical segments (watertight & low-poly!)
    pts = [c + (u * math.cos(2.0 * math.pi * i / rim_segs) + v * math.sin(2.0 * math.pi * i / rim_segs)) * radius for i in range(rim_segs)]
    for i in range(rim_segs):
        p0 = pts[i]
        p1 = pts[(i + 1) % rim_segs]
        # Slight overlap so joints are seamless
        d = (p1 - p0).normalized() * (tube_r * 0.25)
        add_cyl_between(bm, tuple(p0 - d), tuple(p1 + d), tube_r, tube_r, 8, mat_wheel, uv_wheel, False, True)

    # Central hub + nut
    add_cyl_between(bm, tuple(c - ax * (tube_r * 1.4)), tuple(c + ax * (tube_r * 1.4)), radius * 0.22, radius * 0.20, 10, mat_hub, uv_hub, True, True)
    add_cyl_between(bm, tuple(c + ax * (tube_r * 1.2)), tuple(c + ax * (tube_r * 2.2)), radius * 0.12, radius * 0.12, 6, mat_hub, uv_hub, True, False)

    # Spokes
    for i in range(spokes):
        ang = 2.0 * math.pi * i / spokes
        p_end = c + (u * math.cos(ang) + v * math.sin(ang)) * radius
        add_cyl_between(bm, tuple(c), tuple(p_end), tube_r * 0.72, tube_r * 0.72, 6, mat_wheel, uv_wheel, False, True)


def add_pipe_path(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    elbow_balls: bool = True,
) -> None:
    """Sweeps a clean pipe or braided flex hose along Godot waypoints with smooth elbow spheres."""
    for i in range(len(pts_g) - 1):
        add_cyl_between(bm, pts_g[i], pts_g[i + 1], radius, radius, segs, mat_idx, uv_rect, True, True)
    if elbow_balls and len(pts_g) > 2:
        for pt in pts_g[1:-1]:
            res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=radius * 1.03, matrix=Matrix.Translation(gvec(*pt)))
            vset = set(res["verts"])
            faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
            for f in faces:
                f.material_index = mat_idx
                f.smooth = True
            _uv_box_project(bm, faces, uv_rect)


def add_sand_pad(
    bm: bmesh.types.BMesh,
    x_g: float,
    z_g: float,
    radius: float,
    height: float,
    mat_pad: int,
    uv_pad: tuple[float, float, float, float],
    mat_bolt: int,
    uv_bolt: tuple[float, float, float, float],
    segs: int = 16,
) -> None:
    """Beveled circular basalt-dusted aerospace sand-pad resting STRICTLY flush at y = 0.0000 m!"""
    add_cyl_between(bm, (x_g, 0.0000, z_g), (x_g, height * 0.52, z_g), radius, radius * 0.96, segs, mat_pad, uv_pad, True, True)
    add_cyl_between(bm, (x_g, height * 0.52, z_g), (x_g, height, z_g), radius * 0.96, radius * 0.72, segs, mat_pad, uv_pad, True, True)
    # 4 perimeter anchor bolts
    for bi in range(4):
        ang = bi * math.pi * 0.5 + math.pi * 0.25
        bx = x_g + math.cos(ang) * radius * 0.80
        bz = z_g + math.sin(ang) * radius * 0.80
        add_cyl_between(bm, (bx, height * 0.45, bz), (bx, height * 0.95, bz), 0.016, 0.016, 6, mat_bolt, uv_bolt, True, False)


def add_gauge_assembly(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radius: float,
    facing_z_sign: float,
    mat_gun: int,
    mat_ss: int,
    uv_gauge: tuple[float, float, float, float],
) -> None:
    """Analog Bourdon pressure gauge: stainless stem + dark bezel + crisp 4K dial face."""
    cx, cy, cz = center_g
    depth = 0.044
    # Stem underneath
    add_cyl_between(bm, (cx, cy - radius * 1.45, cz), (cx, cy - radius * 0.85, cz), 0.014, 0.014, 8, mat_ss, UV_SS_BRUSHED, True, True)
    # Cylindrical casing
    add_cyl_between(bm, (cx, cy, cz - depth * 0.5 * facing_z_sign), (cx, cy, cz + depth * 0.5 * facing_z_sign), radius, radius * 1.03, 14, mat_gun, UV_GUN_FRAME, True, True)
    # Dial quad inset slightly proud of front bezel
    fz = cz + (depth * 0.5 + 0.003) * facing_z_sign
    r_d = radius * 0.88
    if facing_z_sign > 0:
        add_uv_quad(bm, (cx - r_d, cy - r_d, fz), (cx + r_d, cy - r_d, fz), (cx + r_d, cy + r_d, fz), (cx - r_d, cy + r_d, fz), mat_gun, uv_gauge)
    else:
        add_uv_quad(bm, (cx + r_d, cy - r_d, fz), (cx - r_d, cy - r_d, fz), (cx - r_d, cy + r_d, fz), (cx + r_d, cy + r_d, fz), mat_gun, uv_gauge)


def add_crinkled_mli_sphere(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radius: float,
    u_segs: int,
    v_segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    crinkle_amp: float = 0.013,
    n_gores: int = 12,
    seed: int = 11,
) -> None:
    """Builds a watertight crinkled quilted MLI sphere with explicit gore UVs & faceted foil displacement!"""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    cx, cy, cz = center_g
    rng = np.random.default_rng(seed)

    # Pre-build grid of vertices (v_segs + 1 rings, u_segs + 1 seam columns for clean UV wrap)
    grid = []
    for iv in range(v_segs + 1):
        phi = math.pi * iv / v_segs  # 0 (top pole) -> pi (bottom pole)
        ring = []
        # Taper displacement smoothly to zero at poles & right along equator collar!
        sin_p = math.sin(phi)
        equat_pinch = min(1.0, abs(phi - math.pi * 0.5) / 0.14)
        amp = crinkle_amp * (sin_p ** 0.8) * (0.25 + 0.75 * equat_pinch)
        for iu in range(u_segs + 1):
            theta = 2.0 * math.pi * (iu % u_segs) / u_segs
            # Deterministic faceted crinkle + gore pinch
            gore_s = abs(math.sin(theta * n_gores * 0.5))
            gore_pinch = -0.008 * math.exp(-((gore_s * 6.0) ** 2)) * sin_p
            if iu < u_segs:
                w1 = math.sin(theta * 5.0 + phi * 7.0) * math.cos(theta * 3.0 - phi * 6.0)
                w2 = float(rng.uniform(-1.0, 1.0)) * 0.55
                dr = (w1 * 0.55 + w2 * 0.45) * amp + gore_pinch
            else:
                dr = None
            ring.append((theta, phi, dr))
        # Wrap seam displacement identically!
        ring[-1] = (ring[-1][0], ring[-1][1], ring[0][2])
        v_ring = []
        for theta, phi, dr in ring:
            r = radius + dr
            gx = cx + r * math.sin(phi) * math.cos(theta)
            gy = cy + r * math.cos(phi)
            gz = cz + r * math.sin(phi) * math.sin(theta)
            v_ring.append(bm.verts.new(gvec(gx, gy, gz)))
        grid.append(v_ring)

    for iv in range(v_segs):
        v_top = v1 - (iv / v_segs) * dv
        v_bot = v1 - ((iv + 1) / v_segs) * dv
        for iu in range(u_segs):
            u_a = u0 + (iu / u_segs) * du
            u_b = u0 + ((iu + 1) / u_segs) * du
            v00 = grid[iv][iu]
            v10 = grid[iv][iu + 1]
            v11 = grid[iv + 1][iu + 1]
            v01 = grid[iv + 1][iu]
            try:
                f = bm.faces.new((v00, v01, v11, v10))
            except ValueError:
                continue
            f.material_index = mat_idx
            f.smooth = True
            for lp, uv in zip(f.loops, ((u_a, v_top), (u_a, v_bot), (u_b, v_bot), (u_b, v_top))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def add_curved_cyl_band(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radius: float,
    y_bot: float,
    y_top: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    u_repeats: int = 4,
    thickness: float = 0.032,
) -> None:
    """Adds a clean cylindrical equatorial girth ring/collar around Y with crisp repeated horizontal stencil UVs!"""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    cx, _, cz = center_g
    r_in = radius - thickness

    out_top, out_bot, in_top, in_bot = [], [], [], []
    for i in range(segs + 1):
        ang = 2.0 * math.pi * (i % segs) / segs
        ca, sa = math.cos(ang), math.sin(ang)
        out_top.append(bm.verts.new(gvec(cx + radius * ca, y_top, cz + radius * sa)))
        out_bot.append(bm.verts.new(gvec(cx + radius * ca, y_bot, cz + radius * sa)))
        in_top.append(bm.verts.new(gvec(cx + r_in * ca, y_top, cz + r_in * sa)))
        in_bot.append(bm.verts.new(gvec(cx + r_in * ca, y_bot, cz + r_in * sa)))

    for i in range(segs):
        t0 = ((i * u_repeats) / segs) % 1.0
        t1 = (((i + 1) * u_repeats) / segs) % 1.0
        if t1 <= t0:
            t1 = 1.0
        # NOTE: Looking from outside at angle ang, going +ang (CCW from +Y top view: +X -> +Z -> -X -> -Z)
        # moves RIGHT-TO-LEFT on screen! So we reverse u (t1 -> t0) so text reads LEFT-TO-RIGHT!
        ua = u0 + (1.0 - t0) * du
        ub = u0 + (1.0 - t1) * du
        # Outer band face (outward normal)
        f_out = bm.faces.new((out_bot[i + 1], out_bot[i], out_top[i], out_top[i + 1]))
        f_out.material_index = mat_idx
        f_out.smooth = True
        for lp, uv in zip(f_out.loops, ((ub, v0), (ua, v0), (ua, v1), (ub, v1))):
            lp[uv_layer].uv = uv
        # Top & bottom rims
        f_top = bm.faces.new((out_top[i], in_top[i], in_top[i + 1], out_top[i + 1]))
        f_bot = bm.faces.new((in_bot[i], out_bot[i], out_bot[i + 1], in_bot[i + 1]))
        for fr in (f_top, f_bot):
            fr.material_index = mat_idx
            fr.smooth = False
            for lp in fr.loops:
                lp[uv_layer].uv = (u0 + 0.02 * du, v0 + 0.02 * dv)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def add_curved_spherical_cap(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    r_outer: float,
    r_inner_hole: float,
    y_rim: float,
    y_crown: float,
    thickness: float,
    u_segs: int,
    r_rings: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    """Adds a watertight thick domed Z-93 white sunshield umbrella cap with central vent collar hole!"""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    cx, _, cz = center_g

    top_grid, bot_grid = [], []
    for ir in range(r_rings + 1):
        t = ir / r_rings  # 0 = inner hole, 1 = outer rim
        r = r_inner_hole + (r_outer - r_inner_hole) * t
        # Smooth spherical-cap dome profile
        y_t = y_crown - (y_crown - y_rim) * (t ** 1.85)
        y_b = y_t - thickness
        rt, rb = [], []
        for iu in range(u_segs):
            ang = 2.0 * math.pi * iu / u_segs
            ca, sa = math.cos(ang), math.sin(ang)
            rt.append(bm.verts.new(gvec(cx + r * ca, y_t, cz + r * sa)))
            rb.append(bm.verts.new(gvec(cx + r * ca, y_b, cz + r * sa)))
        top_grid.append(rt)
        bot_grid.append(rb)

    def _set_uv(f, t0, t1, iu0, iu1):
        ua = u0 + (iu0 / u_segs) * du
        ub = u0 + (iu1 / u_segs) * du
        va = v0 + t0 * dv
        vb = v0 + t1 * dv
        for lp, uv in zip(f.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
            lp[uv_layer].uv = uv

    for ir in range(r_rings):
        t0, t1 = ir / r_rings, (ir + 1) / r_rings
        for iu in range(u_segs):
            inext = (iu + 1) % u_segs
            # Top face
            ft = bm.faces.new((top_grid[ir][iu], top_grid[ir][inext], top_grid[ir + 1][inext], top_grid[ir + 1][iu]))
            ft.material_index = mat_idx
            ft.smooth = True
            _set_uv(ft, t0, t1, iu, iu + 1)
            # Underside face
            fb = bm.faces.new((bot_grid[ir + 1][iu], bot_grid[ir + 1][inext], bot_grid[ir][inext], bot_grid[ir][iu]))
            fb.material_index = mat_idx
            fb.smooth = True
            _set_uv(fb, t0, t1, iu, iu + 1)

    # Close outer rim and inner vent collar rim
    for iu in range(u_segs):
        inext = (iu + 1) % u_segs
        fo = bm.faces.new((top_grid[-1][iu], top_grid[-1][inext], bot_grid[-1][inext], bot_grid[-1][iu]))
        fi = bm.faces.new((bot_grid[0][iu], bot_grid[0][inext], top_grid[0][inext], top_grid[0][iu]))
        for fr in (fo, fi):
            fr.material_index = mat_idx
            fr.smooth = False
            for lp in fr.loops:
                lp[uv_layer].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


# ---------------------------------------------------------------------------
# SCENE OBJECT HELPERS & PER-MODULE EXPORT / AUDIT
# ---------------------------------------------------------------------------
def clear_scene_objects() -> None:
    """Removes scene objects & mesh data blocks while preserving the 8 shared PBR materials & textures."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)


def make_empty(name: str, parent, loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.25
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    return obj


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Converts BMesh into a Blender object; prunes unused materials so each GLB stays lean!"""
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    used_indices = sorted({f.material_index for f in bm.faces})
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for f in bm.faces:
        f.material_index = remap[f.material_index]

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for old_i in used_indices:
        mesh.materials.append(mat_list[old_i])

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    return obj


def audit_and_export_glb(tag: str, out_path: str, tri_budget: int, sockets: dict) -> dict:
    """Audits exact tris, materials, Godot world bounds & y_min == 0.0000 m, then exports GLB!"""
    bpy.context.view_layer.update()
    total_tris = 0
    used_mats = set()
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    node_names = []

    for obj in bpy.data.objects:
        node_names.append(obj.name)
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        total_tris += len(mesh.loop_triangles)
        for m in mesh.materials:
            if m:
                used_mats.add(m.name)
        mw = obj.matrix_world
        for v in mesh.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            g_min[0] = min(g_min[0], gx)
            g_min[1] = min(g_min[1], gy)
            g_min[2] = min(g_min[2], gz)
            g_max[0] = max(g_max[0], gx)
            g_max[1] = max(g_max[1], gy)
            g_max[2] = max(g_max[2], gz)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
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
    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    size_vec = [round(g_max[i] - g_min[i], 4) for i in range(3)]
    y_min = round(g_min[1], 4)

    status = "OK" if (total_tris <= tri_budget and abs(y_min) < 0.0005) else "WARN"
    print("=" * 80)
    print(f"[{tag}] {status} | TRIS: {total_tris:,} / {tri_budget:,} | MATS: {len(used_mats)} | SIZE: {size_mb:.2f} MB")
    print(f"[{tag}] BOUNDS (Godot X,Y,Z): min={[round(x, 4) for x in g_min]} max={[round(x, 4) for x in g_max]} size={size_vec}")
    print(f"[{tag}] y_min = {y_min:.4f} m | GLB -> {out_path}")
    print("=" * 80)

    return {
        "glb_file": os.path.basename(out_path),
        "glb_path": out_path,
        "glb_size_mb": round(size_mb, 2),
        "tris": total_tris,
        "tri_budget": tri_budget,
        "materials": sorted(used_mats),
        "material_count": len(used_mats),
        "y_min_m": y_min,
        "bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": size_vec,
        },
        "sockets_godot": sockets,
        "nodes": sorted(node_names),
    }


# ===========================================================================
# MODULE 1: isru_sabatier_skid.glb (<= 28,000 tris)
#   4.60 m (X) x 2.75 m (Y frame, 4.20 m CO vent) x 2.90 m (Z)
#   Exact Stage 1 spec envelope + Stage 2 Turnaround Panel 02 industrial craft!
# ===========================================================================
def build_sabatier_skid(mat_list: list, m: dict) -> dict:
    clear_scene_objects()
    root = make_empty("ISRU_SAB_01_Root", None, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 1A. SkidFrame_Titanium (4.60 x 2.75 x 2.90 m open tubular Ti frame + sand-pads + hero placards!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # 6 Basalt-dusted circular sand-pads resting STRICTLY at y_min = 0.0000 m!
    for px in (-2.04, 0.0, +2.04):
        for pz in (-1.20, +1.20):
            add_sand_pad(bm, px, pz, 0.27, 0.068, m["gunmetal"], UV_GUN_DUSTPAD, m["stainless"], UV_SS_BRUSHED, segs=14)
            # Shock-mount pedestal collar up to lower frame beam
            add_cyl_between(bm, (px, 0.064, pz), (px, 0.165, pz), 0.11, 0.12, 12, m["gunmetal"], UV_GUN_FRAME, True, True)

    # Lower perimeter I-beam / rectangular box frame (4.60 x 2.90 m @ y = 0.16..0.30 m)
    add_box(bm, (0.0, 0.230, +1.385), (4.600, 0.140, 0.130), m["gunmetal"], UV_GUN_FRAME, bevel=0.012)
    add_box(bm, (0.0, 0.230, -1.385), (4.600, 0.140, 0.130), m["gunmetal"], UV_GUN_FRAME, bevel=0.012)
    add_box(bm, (-2.235, 0.230, 0.0), (0.130, 0.140, 2.900), m["gunmetal"], UV_GUN_FRAME, bevel=0.012)
    add_box(bm, (+2.235, 0.230, 0.0), (0.130, 0.140, 2.900), m["gunmetal"], UV_GUN_FRAME, bevel=0.012)
    # Transverse floor cross-beams
    for cx in (-1.35, -0.58, +0.62, +1.45):
        add_box(bm, (cx, 0.225, 0.0), (0.095, 0.115, 2.660), m["gunmetal"], UV_GUN_FRAME)
    # Perforated diamond-tread aerospace skid deck grating
    add_box(bm, (0.0, 0.295, 0.0), (4.360, 0.036, 2.660), m["gunmetal"], UV_GUN_GRATING)

    # 4 corner vertical tubular titanium posts + 2 front/rear mid-bay columns (up to y = 2.75 m)
    for sx in (-2.18, +2.18):
        for sz in (-1.33, +1.33):
            add_cyl_between(bm, (sx, 0.28, sz), (sx, 2.71, sz), 0.062, 0.062, 12, m["gunmetal"], UV_GUN_FRAME, True, True)
            # Corner top/bottom triangular gusset brackets
            add_box(bm, (sx * 0.94, 0.39, sz * 0.94), (0.20, 0.18, 0.18), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
            add_box(bm, (sx * 0.94, 2.57, sz * 0.94), (0.20, 0.18, 0.18), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
            # Top-corner crane lifting padeyes w/ safety-ochre chamfer lug
            add_box(bm, (sx, 2.77, sz), (0.14, 0.12, 0.05), m["ochre"], UV_OCHRE_CLEAN, bevel=0.008)

    # Mid-bay structural divider posts (framing reactor / SOEC / compressor bays!)
    for mx in (-0.64, +0.64):
        for sz in (-1.33, +1.33):
            add_cyl_between(bm, (mx, 0.28, sz), (mx, 2.68, sz), 0.044, 0.044, 10, m["gunmetal"], UV_GUN_FRAME, True, True)

    # Top perimeter rectangular titanium beams (top face y = 2.750 m exact!)
    add_box(bm, (0.0, 2.695, +1.330), (4.500, 0.110, 0.110), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
    add_box(bm, (0.0, 2.695, -1.330), (4.500, 0.110, 0.110), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
    add_box(bm, (-2.180, 2.695, 0.0), (0.110, 0.110, 2.770), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
    add_box(bm, (+2.180, 2.695, 0.0), (0.110, 0.110, 2.770), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
    # Top cross-ties & equipment mounting rails
    for cx in (-1.28, -0.64, +0.64, +1.42):
        add_box(bm, (cx, 2.690, 0.0), (0.080, 0.080, 2.620), m["gunmetal"], UV_GUN_FRAME)

    # Diagonal tubular corner wind/rigidity struts on side & rear bays (aerospace truss look!)
    add_cyl_between(bm, (-2.18, 0.34, -1.33), (-2.18, 2.62, +1.33), 0.032, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (-2.18, 0.34, +1.33), (-2.18, 2.62, -1.33), 0.032, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (-2.18, 0.34, -1.33), (-0.64, 2.62, -1.33), 0.032, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (+0.64, 0.34, -1.33), (+2.18, 2.62, -1.33), 0.032, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)
    # Mid-height safety-ochre hazard bumper rails along lower front & rear corners
    add_box(bm, (0.0, 0.230, +1.454), (4.420, 0.068, 0.016), m["ochre"], UV_OCHRE_CHEVRON)
    add_box(bm, (0.0, 0.230, -1.454), (4.420, 0.068, 0.016), m["ochre"], UV_OCHRE_CHEVRON)

    # HERO SAFETY-OCHRE NAMEPLATE PLACARD ("ISRU-SAB-01 // METHALOX") — Front (+Z) & Rear (-Z)!
    # Matches Stage 2 Turnaround Panel 02 top-center ochre placard!
    for sz_sign in (+1.0, -1.0):
        pz_back = sz_sign * 1.375
        pz_face = sz_sign * 1.404
        add_box(bm, (0.0, 2.340, pz_back), (1.520, 0.460, 0.048), m["gunmetal"], UV_GUN_FRAME, bevel=0.008)
        if sz_sign > 0:
            add_uv_quad(bm, (-0.74, 2.12, pz_face), (+0.74, 2.12, pz_face), (+0.74, 2.56, pz_face), (-0.74, 2.56, pz_face), m["ochre"], UV_OCHRE_HERO)
        else:
            add_uv_quad(bm, (+0.74, 2.12, pz_face), (-0.74, 2.12, pz_face), (-0.74, 2.56, pz_face), (+0.74, 2.56, pz_face), m["ochre"], UV_OCHRE_HERO)

    # Side "EXPLOSIVE CH4 / LOX — NO IGNITION" Hazard Plaques on West (-X) and East (+X) upper beams
    for sx_sign in (-1.0, +1.0):
        px_back = sx_sign * 2.225
        px_face = sx_sign * 2.252
        add_box(bm, (px_back, 2.340, -0.78), (0.042, 0.400, 0.640), m["gunmetal"], UV_GUN_FRAME, bevel=0.006)
        if sx_sign > 0:
            add_uv_quad(bm, (px_face, 2.15, -0.47), (px_face, 2.15, -1.09), (px_face, 2.53, -1.09), (px_face, 2.53, -0.47), m["ochre"], UV_OCHRE_HAZARD)
        else:
            add_uv_quad(bm, (px_face, 2.15, -1.09), (px_face, 2.15, -0.47), (px_face, 2.53, -0.47), (px_face, 2.53, -1.09), m["ochre"], UV_OCHRE_HAZARD)

    finalize_mesh_obj("SkidFrame_Titanium", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 1B. Sabatier_Reactor_Column (Left Bay x = -1.36, z = -0.18)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    rx, rz = -1.36, -0.18
    # 4 vertical support legs bolted to skid deck
    for bi in range(4):
        ang = bi * math.pi * 0.5 + math.pi * 0.25
        lx = rx + math.cos(ang) * 0.42
        lz = rz + math.sin(ang) * 0.42
        add_cyl_between(bm, (lx, 0.30, lz), (lx, 0.72, lz), 0.048, 0.042, 8, m["gunmetal"], UV_GUN_FRAME, True, True)
        add_box(bm, (lx, 0.32, lz), (0.14, 0.04, 0.14), m["gunmetal"], UV_GUN_FRAME)

    # Main brushed 316L vertical catalytic reactor shell (Dia 1.00 m, y = 0.68..2.02 m)
    add_cyl_between(bm, (rx, 0.68, rz), (rx, 2.02, rz), 0.50, 0.50, 24, m["stainless"], UV_SS_BRUSHED, True, True)
    # Torispherical top & bottom pressure domes
    for dy, sc_y in ((2.02, 0.50), (0.68, 0.46)):
        res = bmesh.ops.create_uvsphere(
            bm, u_segments=24, v_segments=10, radius=0.50,
            matrix=Matrix.Translation(gvec(rx, dy, rz)) @ Matrix.Diagonal((1.0, 1.0, sc_y, 1.0)),
        )
        vset = set(res["verts"])
        faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
        for f in faces:
            f.material_index = m["stainless"]
            f.smooth = True
        _uv_box_project(bm, faces, UV_SS_BRUSHED)

    # Heavy bolted waist & neck pressure flanges (with 12 hex bolts each!)
    add_ring_flange(bm, (rx, 0.74, rz), (0, 1, 0), 0.57, 0.065, 12, 0.535, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 24)
    add_ring_flange(bm, (rx, 1.96, rz), (0, 1, 0), 0.57, 0.065, 12, 0.535, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 24)
    # 3 ceramic band-heater thermal jackets & junction boxes
    for hy in (1.02, 1.35, 1.68):
        add_cyl_between(bm, (rx, hy - 0.085, rz), (rx, hy + 0.085, rz), 0.522, 0.522, 24, m["stainless"], UV_AL_ANODIZED, True, True)
        add_box(bm, (rx, hy, rz + 0.54), (0.14, 0.12, 0.08), m["gunmetal"], UV_GUN_FRAME, bevel=0.008)
    # Top catalyst loading port & flanged relief bonnet
    add_cyl_between(bm, (rx, 2.24, rz), (rx, 2.46, rz), 0.15, 0.15, 16, m["stainless"], UV_SS_BRUSHED, True, True)
    add_ring_flange(bm, (rx, 2.46, rz), (0, 1, 0), 0.21, 0.045, 8, 0.18, m["stainless"], UV_SS_BRUSHED, m["gunmetal"], UV_GUN_FRAME, 16)
    # Side vertical level sight-glass tube + 2 isolation bosses on front (+Z) face
    add_cyl_between(bm, (rx + 0.34, 0.94, rz + 0.44), (rx + 0.34, 1.82, rz + 0.44), 0.024, 0.024, 10, m["stainless"], UV_SS_BRUSHED)
    add_cyl_between(bm, (rx + 0.22, 0.98, rz + 0.34), (rx + 0.36, 0.98, rz + 0.46), 0.032, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (rx + 0.22, 1.78, rz + 0.34), (rx + 0.36, 1.78, rz + 0.46), 0.032, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)

    # Overhead curved reactor process loop connecting to SOEC stack & West Radiator Headers
    add_pipe_path(bm, [(rx, 2.38, rz), (rx, 2.54, rz), (-0.15, 2.54, rz), (-0.15, 2.20, rz)], 0.056, 12, m["stainless"], UV_SS_BRUSHED)
    # West Radiator Supply & Return Stubs (EXACT match to mars_surface_infra_builder.gd L811-812: x=-2.15, y=2.15 & 1.25, z=0!)
    add_pipe_path(bm, [(rx - 0.46, 2.15, rz), (-1.92, 2.15, 0.0), (-2.30, 2.15, 0.0)], 0.062, 12, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (-2.28, 2.15, 0.0), (1, 0, 0), 0.115, 0.036, 6, 0.092, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    add_pipe_path(bm, [(rx - 0.46, 1.25, rz), (-1.92, 1.25, 0.0), (-2.30, 1.25, 0.0)], 0.062, 12, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (-2.28, 1.25, 0.0), (1, 0, 0), 0.115, 0.036, 6, 0.092, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    # West-North Micro-Rodwell H2O Intake Flange (x = -2.28, y = 0.65, z = +0.75)
    add_pipe_path(bm, [(rx, 0.65, rz + 0.42), (-1.75, 0.65, +0.75), (-2.30, 0.65, +0.75)], 0.048, 10, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (-2.28, 0.65, +0.75), (1, 0, 0), 0.095, 0.034, 6, 0.074, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED, 12)

    finalize_mesh_obj("Sabatier_Reactor_Column", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 1C. SOEC_Electrolyzer_Vessel (Center Bay: Plate-Frame SOEC Stack + Silver-MLI H2O/O2 Drum!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Front-Center: Plate-Frame SOEC Solid-Oxide CO2 Electrolyzer Stack (exact Stage 2 Panel 02 silhouette!)
    sx_c, sz_c = -0.02, +0.34
    # Heavy dark-titanium base cradle & top/bottom compression end-plates
    add_box(bm, (sx_c, 0.36, sz_c), (0.94, 0.10, 0.78), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
    add_box(bm, (sx_c, 0.48, sz_c), (0.86, 0.09, 0.72), m["gunmetal"], UV_GUN_FRAME, bevel=0.012)
    add_box(bm, (sx_c, 1.66, sz_c), (0.86, 0.09, 0.72), m["gunmetal"], UV_GUN_FRAME, bevel=0.012)
    # 16 alternating ribbed stainless / anodized-Al SOEC bipolar cell plates
    for ci in range(16):
        cy = 0.56 + ci * 0.068
        mat_p = m["stainless"] if (ci % 2 == 0) else m["gunmetal"]
        uv_p = UV_AL_ANODIZED if (ci % 2 == 0) else UV_GUN_FRAME
        w_p = 0.78 if (ci % 2 == 0) else 0.72
        d_p = 0.64 if (ci % 2 == 0) else 0.58
        add_box(bm, (sx_c, cy, sz_c), (w_p, 0.042, d_p), mat_p, uv_p, bevel=0.005)
    # 8 vertical stainless compression tie-rods with hex nuts
    for tx in (-0.38, -0.14, +0.14, +0.38):
        for tz in (-0.31, +0.31):
            add_cyl_between(bm, (sx_c + tx, 0.42, sz_c + tz), (sx_c + tx, 1.76, sz_c + tz), 0.016, 0.016, 8, m["stainless"], UV_SS_BRUSHED)
            add_cyl_between(bm, (sx_c + tx, 1.71, sz_c + tz), (sx_c + tx, 1.76, sz_c + tz), 0.028, 0.028, 6, m["stainless"], UV_SS_BRUSHED, True, False)
    # Heavy safety-ochre HVDC 500V DC busbar terminals on top of SOEC stack
    add_box(bm, (sx_c - 0.24, 1.78, sz_c + 0.16), (0.14, 0.14, 0.14), m["ochre"], UV_OCHRE_CLEAN, bevel=0.008)
    add_box(bm, (sx_c + 0.24, 1.78, sz_c + 0.16), (0.14, 0.14, 0.14), m["ochre"], UV_OCHRE_CLEAN, bevel=0.008)

    # Rear-Center: Quilted Silver-MLI Insulated H2O Electrolyzer / O2 Separator Vessel (Stage 1 §3.3)
    vx, vz = +0.02, -0.68
    add_cyl_between(bm, (vx, 0.30, vz), (vx, 0.56, vz), 0.32, 0.36, 16, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (vx, 0.56, vz), (vx, 1.88, vz), 0.42, 0.42, 22, m["silver_mli"], UV_SILVER_GORE, True, True)
    res_sd = bmesh.ops.create_uvsphere(
        bm, u_segments=20, v_segments=10, radius=0.42,
        matrix=Matrix.Translation(gvec(vx, 1.88, vz)) @ Matrix.Diagonal((1.0, 1.0, 0.52, 1.0)),
    )
    vset = set(res_sd["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = m["silver_mli"]
        f.smooth = True
    _uv_box_project(bm, faces, UV_SILVER_CLEAN)
    # 3 brushed aluminum retention straps around Silver-MLI vessel
    for sy in (0.78, 1.24, 1.68):
        add_cyl_between(bm, (vx, sy - 0.028, vz), (vx, sy + 0.028, vz), 0.434, 0.434, 22, m["stainless"], UV_AL_ANODIZED)
    # Braided stainless flex jumpers connecting SOEC stack <-> Silver-MLI separator <-> Reactor
    add_pipe_path(bm, [(sx_c - 0.32, 1.54, sz_c - 0.28), (-0.42, 1.62, -0.32), (vx - 0.34, 1.52, vz + 0.12)], 0.036, 10, m["stainless"], UV_SS_BRAID)
    add_pipe_path(bm, [(sx_c + 0.32, 1.54, sz_c - 0.28), (+0.44, 1.66, -0.26), (vx + 0.34, 1.56, vz + 0.14)], 0.036, 10, m["stainless"], UV_SS_BRAID)
    add_pipe_path(bm, [(sx_c - 0.40, 1.02, sz_c + 0.14), (-0.76, 1.02, +0.34), (-0.90, 1.15, -0.02)], 0.040, 10, m["stainless"], UV_SS_BRAID)

    finalize_mesh_obj("SOEC_Electrolyzer_Vessel", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 1D. CO2_Intake_CryoFreezer + Articulated IntakeLouvers_Anim (Right-Upper Bay!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    cx_f, cy_f, cz_f = +1.36, 1.94, -0.18
    # Main anodized aluminum CO2 cryo-freezer & HEPA dust-filter housing
    add_box(bm, (cx_f, cy_f, cz_f), (1.22, 1.02, 1.52), m["stainless"], UV_AL_ANODIZED, bevel=0.018)
    # Recessed dark filter plenum cavities on Front (+Z) and East (+X) faces
    add_box(bm, (cx_f, cy_f, cz_f + 0.745), (0.96, 0.78, 0.06), m["gunmetal"], UV_GUN_FRAME)
    add_box(bm, (cx_f + 0.595, cy_f, cz_f), (0.06, 0.78, 1.18), m["gunmetal"], UV_GUN_FRAME)
    # Front-face fixed dust-shedding intake louver slats (visible cleanly in Panel 02 front elevation!)
    for li in range(7):
        ly = (cy_f - 0.32) + li * 0.106
        add_box(bm, (cx_f, ly, cz_f + 0.780), (0.92, 0.026, 0.095), m["gunmetal"], UV_GUN_FRAME, rot_euler_b=Euler((math.radians(-28.0), 0.0, 0.0), "XYZ"))
    # Support frame brackets tying cryo-freezer into upper skid frame
    for dz_b in (-0.64, +0.64):
        add_box(bm, (cx_f, 1.38, cz_f + dz_b), (1.24, 0.08, 0.09), m["gunmetal"], UV_GUN_FRAME)
        add_cyl_between(bm, (cx_f - 0.52, 0.30, cz_f + dz_b), (cx_f - 0.52, 1.42, cz_f + dz_b), 0.036, 0.036, 8, m["gunmetal"], UV_GUN_FRAME)
        add_cyl_between(bm, (cx_f + 0.52, 0.30, cz_f + dz_b), (cx_f + 0.52, 1.42, cz_f + dz_b), 0.036, 0.036, 8, m["gunmetal"], UV_GUN_FRAME)

    co2_obj = finalize_mesh_obj("CO2_Intake_CryoFreezer", bm, mat_list, root)

    # Articulated Child Node: IntakeLouvers_Anim (East +X dust-storm closure louver bank!)
    bm_lv = bmesh.new()
    # Local origin at (+1.98, 1.94, -0.18)
    # Outer bezel frame
    add_box(bm_lv, (0.0, +0.40, 0.0), (0.06, 0.05, 1.24), m["gunmetal"], UV_GUN_FRAME)
    add_box(bm_lv, (0.0, -0.40, 0.0), (0.06, 0.05, 1.24), m["gunmetal"], UV_GUN_FRAME)
    add_box(bm_lv, (0.0, 0.0, +0.60), (0.06, 0.82, 0.05), m["gunmetal"], UV_GUN_FRAME)
    add_box(bm_lv, (0.0, 0.0, -0.60), (0.06, 0.82, 0.05), m["gunmetal"], UV_GUN_FRAME)
    # 6 angled dust-shedding titanium intake vanes + vertical actuator linkage bar
    for li in range(6):
        ly = -0.30 + li * 0.120
        add_box(bm_lv, (0.015, ly, 0.0), (0.095, 0.022, 1.14), m["gunmetal"], UV_GUN_FRAME, rot_euler_b=Euler((0.0, math.radians(-26.0), 0.0), "XYZ"))
    add_cyl_between(bm_lv, (0.052, -0.34, +0.52), (0.052, +0.34, +0.52), 0.014, 0.014, 8, m["ochre"], UV_OCHRE_CLEAN)
    finalize_mesh_obj("IntakeLouvers_Anim", bm_lv, mat_list, co2_obj, (+1.98, 1.94, -0.18))

    # -----------------------------------------------------------------------
    # 1E. ScrollCompressor_Module (Horizontal Safety-Ochre Finned Compressor + Gauges + CO Vent Stack!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Horizontal multi-stage scroll compressor (right-lower front bay, x = +1.18, y = 0.72, z = +0.42)
    kx, ky, kz = +1.18, 0.72, +0.42
    # Vibration-isolated mounting cradles
    for dx_m in (-0.36, +0.36):
        add_box(bm, (kx + dx_m, 0.44, kz), (0.14, 0.28, 0.56), m["gunmetal"], UV_GUN_FRAME, bevel=0.010)
    # Safety-ochre ribbed compressor barrel (x = kx-0.48 .. kx+0.34)
    add_cyl_between(bm, (kx - 0.48, ky, kz), (kx + 0.34, ky, kz), 0.28, 0.28, 20, m["ochre"], UV_OCHRE_CLEAN, True, True)
    # 9 radial dark-titanium heat-dissipation cooling fins around compressor barrel
    for fi in range(9):
        fx = (kx - 0.38) + fi * 0.082
        add_cyl_between(bm, (fx - 0.010, ky, kz), (fx + 0.010, ky, kz), 0.325, 0.325, 20, m["gunmetal"], UV_GUN_FRAME)
    # Brushed stainless brushless drive motor end-bell & terminal box
    add_cyl_between(bm, (kx + 0.34, ky, kz), (kx + 0.68, ky, kz), 0.24, 0.22, 18, m["stainless"], UV_SS_BRUSHED, True, True)
    add_box(bm, (kx + 0.52, ky + 0.24, kz), (0.20, 0.12, 0.18), m["gunmetal"], UV_GUN_FRAME, bevel=0.008)
    # Vertical mini cryo buffer accumulator bottle beside compressor (x = +1.96, z = +0.86)
    add_cyl_between(bm, (+1.96, 0.38, +0.86), (+1.96, 1.18, +0.86), 0.17, 0.17, 16, m["stainless"], UV_SS_BRUSHED, True, True)
    add_cyl_between(bm, (+1.96, 1.18, +0.86), (+1.96, 1.28, +0.86), 0.17, 0.06, 16, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (+1.96, 0.80, +0.86), (0, 1, 0), 0.20, 0.032, 0, 0.0, m["gunmetal"], UV_GUN_FRAME, m["gunmetal"], UV_GUN_FRAME, 16)

    # Braided stainless flex hoses & rigid cryo lines connecting compressor -> cryo-freezer -> East manifold stubs
    add_pipe_path(bm, [(kx - 0.48, ky + 0.12, kz), (+0.52, 0.92, +0.42), (+0.40, 1.18, +0.34)], 0.038, 10, m["stainless"], UV_SS_BRAID)
    add_pipe_path(bm, [(kx, ky + 0.28, kz - 0.10), (kx, 1.24, kz - 0.25), (kx, 1.44, -0.18)], 0.044, 10, m["stainless"], UV_SS_BRAID)
    add_pipe_path(bm, [(+1.96, 1.28, +0.86), (+1.96, 1.38, +0.35), (+1.86, 1.05, -0.50), (+2.30, 0.58, -0.50)], 0.054, 12, m["stainless"], UV_SS_BRUSHED)
    # East Cryo Transfer Manifold Stubs (Lower liquid line @ y=0.58, Upper vapor return @ y=2.35, z=-0.50)
    add_ring_flange(bm, (+2.28, 0.58, -0.50), (1, 0, 0), 0.11, 0.036, 6, 0.088, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    add_spoked_handwheel(bm, (+2.14, 0.78, -0.50), (0, 1, 0), 0.125, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED)
    add_cyl_between(bm, (+2.14, 0.58, -0.50), (+2.14, 0.78, -0.50), 0.022, 0.022, 8, m["stainless"], UV_SS_BRUSHED)
    add_pipe_path(bm, [(+0.42, 2.15, -0.68), (+1.45, 2.35, -0.50), (+2.30, 2.35, -0.50)], 0.052, 12, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (+2.28, 2.35, -0.50), (1, 0, 0), 0.105, 0.036, 6, 0.084, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)

    # FRONT ANALOG BOURDON PRESSURE GAUGE MANIFOLD BAR (shifted East of x=+0.64 post -> 100% unobstructed!)
    add_cyl_between(bm, (+0.72, 1.18, +1.18), (+1.56, 1.18, +1.18), 0.032, 0.032, 10, m["stainless"], UV_SS_BRUSHED)
    add_box(bm, (+1.14, 1.18, +1.12), (0.92, 0.07, 0.08), m["gunmetal"], UV_GUN_FRAME)
    gauge_uvs = (UV_GAUGE_1, UV_GAUGE_2, UV_GAUGE_3, UV_GAUGE_4)
    for gi, gx_p in enumerate((+0.82, +1.03, +1.24, +1.45)):
        add_gauge_assembly(bm, (gx_p, 1.32, +1.21), 0.072, +1.0, m["gunmetal"], m["stainless"], gauge_uvs[gi])
    # 2 front isolation handwheel valves right beneath the pressure manifold
    for vx_p in (+0.92, +1.35):
        add_cyl_between(bm, (vx_p, 1.02, +1.18), (vx_p, 1.18, +1.18), 0.020, 0.020, 8, m["stainless"], UV_SS_BRUSHED)
        add_spoked_handwheel(bm, (vx_p, 1.02, +1.27), (0, 0, 1), 0.088, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED, 12, 4)

    # SLIM 3.8 m CO EXHAUST VENT STACK (x = -1.86, z = +0.96, rising to y = 4.200 m!)
    vx_s, vz_s = -1.86, +0.96
    add_cyl_between(bm, (vx_s, 0.30, vz_s), (vx_s, 3.96, vz_s), 0.115, 0.095, 14, m["stainless"], UV_SS_BRUSHED, True, True)
    add_ring_flange(bm, (vx_s, 1.48, vz_s), (0, 1, 0), 0.165, 0.042, 6, 0.142, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 14)
    add_ring_flange(bm, (vx_s, 2.72, vz_s), (0, 1, 0), 0.155, 0.042, 6, 0.132, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 14)
    # Bracing clamp arms tying vent stack to corner post
    add_cyl_between(bm, (vx_s, 2.68, vz_s), (-2.18, 2.68, +1.33), 0.028, 0.028, 8, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (vx_s, 1.50, vz_s), (-2.18, 1.50, +1.33), 0.028, 0.028, 8, m["gunmetal"], UV_GUN_FRAME)
    # Dark gunmetal flame-arrestor / conical diffuser tip (y = 3.96..4.200 m)
    add_cyl_between(bm, (vx_s, 3.96, vz_s), (vx_s, 4.18, vz_s), 0.095, 0.165, 14, m["gunmetal"], UV_GUN_FRAME, True, True)
    add_cyl_between(bm, (vx_s, 4.18, vz_s), (vx_s, 4.20, vz_s), 0.175, 0.175, 14, m["gunmetal"], UV_GUN_FRAME, True, True)
    # Feed pipe from Sabatier reactor dome into CO exhaust stack
    add_pipe_path(bm, [(-1.36, 1.85, +0.32), (-1.62, 1.85, +0.96), (vx_s, 1.85, vz_s)], 0.045, 10, m["stainless"], UV_SS_BRUSHED)

    finalize_mesh_obj("ScrollCompressor_Module", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 1F. SCADA_StatusPanel (Bolted NEMA Telemetry Box + Crisp Screen + Toggleable LEDs!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Mounted cleanly on Front-Left-Upper frame bay (x = -1.78, y = 1.66, z = +1.28) facing +Z!
    sx_p, sy_p, sz_p = -1.78, 1.66, +1.28
    add_box(bm, (sx_p, sy_p, sz_p - 0.14), (0.58, 0.72, 0.28), m["gunmetal"], UV_GUN_FRAME, bevel=0.014)
    # Weather-hood eyebrow above SCADA display
    add_box(bm, (sx_p, sy_p + 0.37, sz_p + 0.03), (0.60, 0.035, 0.12), m["gunmetal"], UV_GUN_FRAME, bevel=0.005)
    # Crisp 4K SCADA front fascia quad
    fz_s = sz_p + 0.005
    add_uv_quad(bm, (sx_p - 0.27, sy_p - 0.34, fz_s), (sx_p + 0.27, sy_p - 0.34, fz_s), (sx_p + 0.27, sy_p + 0.34, fz_s), (sx_p - 0.27, sy_p + 0.34, fz_s), m["gunmetal"], UV_SCADA_DOOR)
    # Subtle recessed backlit telemetry screen overlay (very subtle emissive strip on upper bar)
    add_box(bm, (sx_p, sy_p + 0.30, sz_p + 0.012), (0.44, 0.016, 0.012), m["scada_em"], UV_LED_SCREEN)
    # 3 Distinct Toggleable Status LEDs mounted atop bezel (GREEN PRODUCTION, AMBER ZBO, RED VENT)
    led_specs = ((-0.16, UV_LED_GREEN), (0.0, UV_LED_AMBER), (+0.16, UV_LED_RED))
    for lx_off, l_uv in led_specs:
        add_cyl_between(bm, (sx_p + lx_off, sy_p + 0.40, sz_p - 0.08), (sx_p + lx_off, sy_p + 0.43, sz_p - 0.08), 0.034, 0.034, 10, m["gunmetal"], UV_GUN_FRAME)
        add_cyl_between(bm, (sx_p + lx_off, sy_p + 0.43, sz_p - 0.08), (sx_p + lx_off, sy_p + 0.49, sz_p - 0.08), 0.026, 0.022, 10, m["scada_em"], l_uv)

    finalize_mesh_obj("SCADA_StatusPanel", bm, mat_list, root)

    sockets = {
        "Radiator_Supply_West": [-2.30, 2.15, 0.00],
        "Radiator_Return_West": [-2.30, 1.25, 0.00],
        "MicroRodwell_H2O_In": [-2.30, 0.65, 0.75],
        "Cryo_Transfer_East_Low": [2.30, 0.58, -0.50],
        "Cryo_Transfer_East_High": [2.30, 2.35, -0.50],
        "CO_Vent_Exhaust_Top": [-1.86, 4.20, 0.96],
        "IntakeLouvers_Anim_Pivot": [1.98, 1.94, -0.18],
    }
    return audit_and_export_glb("ISRU-SAB-01", OUT_SKID, 28000, sockets)


# ===========================================================================
# MODULE 2: isru_lox_sphere.glb (<= 14,000 tris — instanced 2x for LOX-01 & LOX-02!)
#   Dia 2.60 m spherical quilted gold-Kapton MLI LOX tank @ y_center = 2.150 m
#   Domed white Z-93 sunshield umbrella cap + CFRP/Ti thermal-break quad legs + CryoVent_Socket
# ===========================================================================
def build_lox_sphere(mat_list: list, m: dict) -> dict:
    clear_scene_objects()
    root = make_empty("ISRU_LOX_01_Root", None, (0.0, 0.0, 0.0))

    cy = 2.150
    r_sp = 1.300

    # -----------------------------------------------------------------------
    # 2A. GoldMLI_CryoSphere (Crinkled Gold-Kapton MLI + Gore Tape + Equatorial Band + Sunshield Umbrella!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Main Ø 2.60 m crinkled quilted gold-Kapton MLI sphere (36 x 22 -> ~1,584 quads = ~3,168 tris!)
    add_crinkled_mli_sphere(bm, (0.0, cy, 0.0), r_sp, 36, 22, m["gold_mli"], UV_GOLD_GORE, crinkle_amp=0.019, n_gores=12, seed=21)

    # Sleek Equatorial Structural Aluminum/Z-93 Tension Girth Belt (bolted splice seams, ZERO colliding text!)
    add_curved_cyl_band(bm, (0.0, cy, 0.0), r_sp + 0.032, cy - 0.105, cy + 0.105, 32, m["gold_mli"], UV_GOLD_BAND, u_repeats=4, thickness=0.034)

    # Four crisp curved "LOX-01" Tank Badge Placards centered squarely in the clear bays between the 4 legs
    # (0 deg +Z, 90 deg +X, 180 deg -Z, 270 deg -X -> NEVER blocked by a 45/135/225/315 deg leg clevis!)
    u0_b, v0_b, u1_b, v1_b = UV_GOLD_BADGE
    uv_layer = bm.loops.layers.uv.verify()
    for base_ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        segs_p = 6
        ang_half = math.radians(21.0)
        y0_p, y1_p = cy + 0.16, cy + 0.58
        prev_bot = prev_top = None
        for i in range(segs_p + 1):
            t = i / segs_p
            ang = base_ang - ang_half + t * 2.0 * ang_half
            r_b = math.sqrt(max(0.1, (r_sp + 0.030) ** 2 - (y0_p - cy) ** 2))
            r_t = math.sqrt(max(0.1, (r_sp + 0.030) ** 2 - (y1_p - cy) ** 2))
            vb = bm.verts.new(gvec(r_b * math.sin(ang), y0_p, r_b * math.cos(ang)))
            vt = bm.verts.new(gvec(r_t * math.sin(ang), y1_p, r_t * math.cos(ang)))
            if prev_bot is not None:
                f = bm.faces.new((prev_bot, vb, vt, prev_top))
                f.material_index = m["gold_mli"]
                f.smooth = True
                ua = u0_b + ((i - 1) / segs_p) * (u1_b - u0_b)
                ub = u0_b + (i / segs_p) * (u1_b - u0_b)
                for lp, uv in zip(f.loops, ((ua, v0_b), (ub, v0_b), (ub, v1_b), (ua, v1_b))):
                    lp[uv_layer].uv = uv
            prev_bot, prev_top = vb, vt
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    # DOMED MATTE-WHITE Z-93 SUNSHIELD UMBRELLA CAP (exact Stage 2 Turnaround Panel 03 hero feature!)
    add_curved_spherical_cap(
        bm, (0.0, cy, 0.0), r_outer=1.28, r_inner_hole=0.20,
        y_rim=3.60, y_crown=3.94, thickness=0.044,
        u_segs=32, r_rings=6, mat_idx=m["z93_rad"], uv_rect=UV_Z93_CLEAN,
    )
    # Crisp dark-titanium perimeter rim trim around umbrella outer lip (sharp silhouette contrast against Mars sky!)
    rim_segs = 32
    for ri in range(rim_segs):
        a0 = 2.0 * math.pi * ri / rim_segs
        a1 = 2.0 * math.pi * (ri + 1) / rim_segs
        add_cyl_between(bm, (1.285 * math.cos(a0), 3.58, 1.285 * math.sin(a0)), (1.285 * math.cos(a1), 3.58, 1.285 * math.sin(a1)), 0.024, 0.024, 6, m["gunmetal"], UV_GUN_FRAME, False, True)
    # Central stainless collar bezel + 8 radial titanium standoff struts supporting umbrella cap
    add_cyl_between(bm, (0.0, 3.87, 0.0), (0.0, 3.98, 0.0), 0.22, 0.21, 16, m["stainless"], UV_SS_BRUSHED)
    for si in range(8):
        ang = si * math.pi * 0.25 + math.pi * 0.125
        ca, sa = math.cos(ang), math.sin(ang)
        # Standoff from upper sphere (r=0.82, y=3.14) to umbrella underside (r=1.06, y=3.66)
        add_cyl_between(bm, (0.76 * ca, 3.16, 0.76 * sa), (1.06 * ca, 3.66, 1.06 * sa), 0.024, 0.024, 8, m["gunmetal"], UV_GUN_FRAME)
        add_cyl_between(bm, (0.72 * ca, 3.12, 0.72 * sa), (0.80 * ca, 3.20, 0.80 * sa), 0.052, 0.046, 8, m["stainless"], UV_SS_BRUSHED)
        # Underside radial stiffening rib
        add_cyl_between(bm, (0.22 * ca, 3.89, 0.22 * sa), (1.22 * ca, 3.59, 1.22 * sa), 0.018, 0.018, 6, m["gunmetal"], UV_GUN_FRAME)

    finalize_mesh_obj("GoldMLI_CryoSphere", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 2B. QuadLegs_ThermalBreak (4 splayed CFRP/Ti thermal-break struts + G10 isolators + sand-pads!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    leg_angles = [math.pi * 0.25 + i * math.pi * 0.5 for i in range(4)]
    tie_pts = []
    for ang in leg_angles:
        ca, sa = math.cos(ang), math.sin(ang)
        # Upper heavy bolted clevis lug on equatorial girth ring
        p_clev = (1.30 * ca, 1.98, 1.30 * sa)
        add_box(
            bm, p_clev, (0.20, 0.26, 0.20), m["gunmetal"], UV_GUN_FRAME,
            rot_euler_b=Euler((0.0, 0.0, -ang), "XYZ"), bevel=0.012,
        )
        # Ground footing sand-pad at r = 1.48 m (outer stance 3.30 x 3.30 m), STRICT y_min = 0.0000 m!
        fx, fz = 1.48 * ca, 1.48 * sa
        add_sand_pad(bm, fx, fz, 0.28, 0.072, m["gunmetal"], UV_GUN_DUSTPAD, m["stainless"], UV_SS_BRUSHED, segs=16)
        # Ankle clevis bracket atop sand-pad
        add_cyl_between(bm, (fx, 0.068, fz), (fx, 0.165, fz), 0.105, 0.088, 12, m["gunmetal"], UV_GUN_FRAME)

        # Splayed low-conductance woven dark CFRP tubular leg (p_top -> p_bot)
        p_top = Vector((1.24 * ca, 1.92, 1.24 * sa))
        p_bot = Vector((fx, 0.13, fz))
        add_cyl_between(bm, tuple(p_top), tuple(p_bot), 0.064, 0.064, 14, m["cfrp"], UV_CFRP_TWILL, True, True)

        # Twin machined G10/FR4 cryogenic thermal-break isolator sleeves + titanium lock collars!
        for frac in (0.18, 0.80):
            pm = p_top.lerp(p_bot, frac)
            d_u = (p_bot - p_top).normalized()
            add_cyl_between(bm, tuple(pm - d_u * 0.11), tuple(pm + d_u * 0.11), 0.082, 0.082, 14, m["cfrp"], UV_G10_ISO, True, True)
            add_cyl_between(bm, tuple(pm - d_u * 0.135), tuple(pm - d_u * 0.105), 0.088, 0.088, 14, m["stainless"], UV_SS_BRUSHED)
            add_cyl_between(bm, tuple(pm + d_u * 0.105), tuple(pm + d_u * 0.135), 0.088, 0.088, 14, m["stainless"], UV_SS_BRUSHED)

        # Point on leg at y = 0.62 m for perimeter stainless tension tie-ring!
        t_tie = (1.92 - 0.62) / (1.92 - 0.13)
        pt_tie = p_top.lerp(p_bot, t_tie)
        tie_pts.append(pt_tie)
        add_cyl_between(bm, tuple(pt_tie - Vector((0, 0.04, 0))), tuple(pt_tie + Vector((0, 0.04, 0))), 0.088, 0.088, 12, m["gunmetal"], UV_GUN_FRAME)

    # Perimeter horizontal stainless cross-tie struts between the 4 legs at y = 0.62 m!
    for i in range(4):
        p0 = tie_pts[i]
        p1 = tie_pts[(i + 1) % 4]
        add_cyl_between(bm, tuple(p0), tuple(p1), 0.032, 0.032, 10, m["stainless"], UV_SS_BRUSHED)

    finalize_mesh_obj("QuadLegs_ThermalBreak", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 2C. PolarManifold_TopBot (Top Pressure-Relief Vent Stack + Lower Insulated Transfer Stub!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Top polar stainless cryo dome & pressure-relief vent stack piercing umbrella cap!
    add_cyl_between(bm, (0.0, 3.36, 0.0), (0.0, 3.68, 0.0), 0.34, 0.22, 16, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (0.0, 3.66, 0.0), (0, 1, 0), 0.26, 0.045, 8, 0.225, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 16)
    add_cyl_between(bm, (0.0, 3.68, 0.0), (0.0, 4.28, 0.0), 0.082, 0.072, 14, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (0.0, 4.06, 0.0), (0, 1, 0), 0.135, 0.038, 6, 0.112, m["stainless"], UV_SS_BRUSHED, m["gunmetal"], UV_GUN_FRAME, 12)
    # Dual safety-ochre spring-loaded pressure-relief valve bonnets & vent cowl
    add_cyl_between(bm, (0.0, 4.24, 0.0), (0.0, 4.30, 0.0), 0.105, 0.088, 14, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (0.06, 4.08, 0.0), (0.24, 4.18, 0.0), 0.042, 0.036, 10, m["ochre"], UV_OCHRE_CLEAN)
    add_cyl_between(bm, (-0.06, 4.08, 0.0), (-0.24, 4.18, 0.0), 0.042, 0.036, 10, m["ochre"], UV_OCHRE_CLEAN)

    # Lower polar sump dome + vacuum-jacketed horizontal cryo transfer stub (-X toward Sabatier skid!)
    add_cyl_between(bm, (0.0, 0.62, 0.0), (0.0, 0.92, 0.0), 0.22, 0.34, 16, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (0.0, 0.64, 0.0), (0, 1, 0), 0.26, 0.045, 8, 0.225, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 16)
    add_pipe_path(bm, [(0.0, 0.64, 0.0), (0.0, 0.36, 0.0), (-1.62, 0.36, 0.0)], 0.072, 12, m["stainless"], UV_SS_BRUSHED)
    # Braided flex bellows section on lower transfer stub
    add_cyl_between(bm, (-0.52, 0.36, 0.0), (-0.86, 0.36, 0.0), 0.088, 0.088, 12, m["stainless"], UV_SS_BRAID)
    # Bolted end flange & safety-ochre isolation valve on stub
    add_ring_flange(bm, (-1.60, 0.36, 0.0), (1, 0, 0), 0.135, 0.040, 6, 0.110, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    add_cyl_between(bm, (-1.18, 0.36, 0.0), (-1.18, 0.60, 0.0), 0.028, 0.028, 8, m["stainless"], UV_SS_BRUSHED)
    add_spoked_handwheel(bm, (-1.18, 0.62, 0.0), (0, 1, 0), 0.135, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED, 14, 4)
    # Grounded pipe-support saddle under transfer stub (STRICT y_min = 0.0000 m!)
    add_box(bm, (-1.38, 0.028, 0.0), (0.28, 0.056, 0.34), m["gunmetal"], UV_GUN_DUSTPAD, bevel=0.008)
    add_box(bm, (-1.38, 0.18, 0.0), (0.10, 0.26, 0.16), m["gunmetal"], UV_GUN_FRAME)

    pm_obj = finalize_mesh_obj("PolarManifold_TopBot", bm, mat_list, root)
    make_empty("CryoVent_Socket", pm_obj, (0.0, 4.300, 0.0))

    sockets = {
        "CryoVent_Socket": [0.0, 4.300, 0.0],
        "Lower_Transfer_Stub_West": [-1.62, 0.36, 0.0],
        "Sphere_Center": [0.0, 2.150, 0.0],
    }
    return audit_and_export_glb("ISRU-LOX-01", OUT_LOX, 14000, sockets)


# ===========================================================================
# MODULE 3: isru_ch4_tank.glb (<= 12,000 tris — LCH4-01!)
#   Exact Stage 1 spec: 4.40 m (X) x Dia 2.60 m (y_center = 2.020 m) quilted silver-Mylar MLI bullet tank
#   + curved Z-93 sunshield canopy cap + twin Z-93 saddle bands + 4 splayed CFRP thermal-break legs
#   + crisp "LCH4-01 // FLAMMABLE CRYO" stencil + lower transfer manifold + CryoVent_Socket!
# ===========================================================================
def build_ch4_tank(mat_list: list, m: dict) -> dict:
    clear_scene_objects()
    root = make_empty("ISRU_CH4_01_Root", None, (0.0, 0.0, 0.0))

    cy = 2.020
    r_tk = 1.300
    half_cyl = 1.000  # barrel x in [-1.00, +1.00], twin 1.20 m ellipsoidal domes -> exact 4.400 m overall X!
    dome_len = 1.200

    # -----------------------------------------------------------------------
    # 3A. SilverMLI_LCH4_Vessel (Crinkled Quilted Silver-MLI Bullet + Z-93 Saddle Bands + Sunshield Canopy!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rng = np.random.default_rng(303)

    # Watertight unified bullet mesh (left dome -> barrel -> right dome) with subtle foil crinkle!
    # Profile stations along X: 7 left dome rings + 8 barrel rings + 7 right dome rings = 22 rings x 28 radial segs!
    u_segs = 28
    stations = []
    # Left ellipsoidal dome (x = -2.20 -> -1.00)
    for i in range(7):
        phi = math.pi * 0.5 * (i / 6.0)  # 0 at tip -> pi/2 at seam
        x = -half_cyl - dome_len * math.cos(phi)
        r = r_tk * math.sin(phi)
        stations.append((x, r, i / 20.0, 0.5 + 0.5 * math.sin(phi)))
    # Cylindrical barrel (x = -1.00 -> +1.00)
    for i in range(1, 8):
        x = -half_cyl + 2.0 * half_cyl * (i / 8.0)
        stations.append((x, r_tk, (6 + i) / 20.0, 1.0))
    # Right ellipsoidal dome (x = +1.00 -> +2.20)
    for i in range(7):
        phi = math.pi * 0.5 * (1.0 - i / 6.0)
        x = +half_cyl + dome_len * math.cos(phi)
        r = r_tk * math.sin(phi)
        stations.append((x, r, (14 + i) / 20.0, 0.5 + 0.5 * math.sin(phi)))

    u0_s, v0_s, u1_s, v1_s = UV_SILVER_CLEAN
    du_s, dv_s = u1_s - u0_s, v1_s - v0_s

    grid = []
    for idx_s, (x, r, s_u, amp_f) in enumerate(stations):
        ring = []
        # Pinch crinkle slightly near Z-93 saddle rings at x = +-0.95 m
        sad_pinch = min(1.0, min(abs(x - 0.95), abs(x + 0.95)) / 0.18)
        amp = 0.017 * amp_f * (0.25 + 0.75 * sad_pinch) if r > 0.05 else 0.0
        drs = [float(rng.uniform(-1.0, 1.0)) * amp * 0.55 + math.sin(i * 1.3 + idx_s * 1.1) * amp * 0.45 for i in range(u_segs)]
        drs.append(drs[0])
        for iu in range(u_segs + 1):
            ang = 2.0 * math.pi * (iu % u_segs) / u_segs
            rr = max(0.0, r + drs[iu])
            gy = cy + rr * math.cos(ang)
            gz = rr * math.sin(ang)
            ring.append(bm.verts.new(gvec(x, gy, gz)))
        grid.append(ring)

    for ir in range(len(stations) - 1):
        ua = u0_s + (ir / (len(stations) - 1)) * du_s
        ub = u0_s + ((ir + 1) / (len(stations) - 1)) * du_s
        for iu in range(u_segs):
            va = v0_s + (iu / u_segs) * dv_s
            vb = v0_s + ((iu + 1) / u_segs) * dv_s
            v00 = grid[ir][iu]
            v10 = grid[ir + 1][iu]
            v11 = grid[ir + 1][iu + 1]
            v01 = grid[ir][iu + 1]
            try:
                f = bm.faces.new((v00, v10, v11, v01))
            except ValueError:
                continue
            f.material_index = m["silver_mli"]
            f.smooth = True
            for lp, uv in zip(f.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    # Twin Clean Matte-White Z-93 Thermal Saddle Bands at x = +-0.950 m (ZERO text distortion!) + thin gold-Kapton seam straps!
    for sx in (-0.950, +0.950):
        add_cyl_between(bm, (sx - 0.12, cy, 0.0), (sx + 0.12, cy, 0.0), r_tk + 0.036, r_tk + 0.036, 28, m["z93_rad"], UV_Z93_CLEAN, True, True)
        add_cyl_between(bm, (sx - 0.132, cy, 0.0), (sx - 0.118, cy, 0.0), r_tk + 0.042, r_tk + 0.042, 28, m["gunmetal"], UV_GUN_FRAME, True, True)
        add_cyl_between(bm, (sx + 0.118, cy, 0.0), (sx + 0.132, cy, 0.0), r_tk + 0.042, r_tk + 0.042, 28, m["gunmetal"], UV_GUN_FRAME, True, True)
    # Subtle brushed stainless/gold-Kapton retention bands near dome-to-barrel girth transitions
    for gx_b in (-1.52, +1.52):
        r_dom = r_tk * math.sqrt(max(0.05, 1.0 - ((abs(gx_b) - half_cyl) / dome_len) ** 2))
        add_cyl_between(bm, (gx_b - 0.022, cy, 0.0), (gx_b + 0.022, cy, 0.0), r_dom + 0.018, r_dom + 0.018, 24, m["stainless"], UV_SS_BRUSHED, True, True)

    # CRISP BALANCED CURVED "LCH4-01 // FLAMMABLE CRYO" PLACARDS on BOTH +Z and -Z barrel flanks!
    u0_p, v0_p, u1_p, v1_p = UV_SILVER_PLACARD
    for sgn in (+1.0, -1.0):
        segs_v = 6
        ang_bot = math.radians(-18.0)
        ang_top = math.radians(+18.0)
        x_l, x_r = (-0.80, +0.80) if sgn > 0 else (+0.80, -0.80)
        prev_l = prev_r = None
        for iv in range(segs_v + 1):
            t = iv / segs_v
            ang = ang_bot + t * (ang_top - ang_bot)
            r_p = r_tk + 0.028
            py = cy + r_p * math.sin(ang)
            pz = sgn * r_p * math.cos(ang)
            vl = bm.verts.new(gvec(x_l, py, pz))
            vr = bm.verts.new(gvec(x_r, py, pz))
            if prev_l is not None:
                f = bm.faces.new((prev_l, prev_r, vr, vl))
                f.material_index = m["silver_mli"]
                f.smooth = True
                va = v0_p + ((iv - 1) / segs_v) * (v1_p - v0_p)
                vb = v0_p + (iv / segs_v) * (v1_p - v0_p)
                for lp, uv in zip(f.loops, ((u0_p, va), (u1_p, va), (u1_p, vb), (u0_p, vb))):
                    lp[uv_layer].uv = uv
            prev_l, prev_r = vl, vr
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    # CURVED MATTE-WHITE Z-93 SUNSHIELD BARREL CANOPY CAP + STRUCTURAL TITANIUM EDGE TRIM & ARCH RIBS!
    u_can, z_can = 10, 12
    r_can_out = 1.60
    r_can_in = 1.555
    ang_max = math.radians(52.0)
    top_c, bot_c = [], []
    for ix in range(u_can + 1):
        xc = -1.84 + 3.68 * (ix / u_can)
        end_tuck = 1.0 - 0.14 * ((abs(xc) / 1.84) ** 3)
        rt_r, rb_r = [], []
        for iz in range(z_can + 1):
            a = -ang_max + 2.0 * ang_max * (iz / z_can)
            rt_r.append(bm.verts.new(gvec(xc, cy + r_can_out * math.cos(a) * end_tuck, r_can_out * math.sin(a))))
            rb_r.append(bm.verts.new(gvec(xc, cy + r_can_in * math.cos(a) * end_tuck, r_can_in * math.sin(a))))
        top_c.append(rt_r)
        bot_c.append(rb_r)

    u0_z, v0_z, u1_z, v1_z = UV_Z93_CLEAN
    for ix in range(u_can):
        for iz in range(z_can):
            ft = bm.faces.new((top_c[ix][iz], top_c[ix + 1][iz], top_c[ix + 1][iz + 1], top_c[ix][iz + 1]))
            fb = bm.faces.new((bot_c[ix][iz + 1], bot_c[ix + 1][iz + 1], bot_c[ix + 1][iz], bot_c[ix][iz]))
            for f in (ft, fb):
                f.material_index = m["z93_rad"]
                f.smooth = True
                for lp in f.loops:
                    lp[uv_layer].uv = (u0_z + (ix / u_can) * (u1_z - u0_z), v0_z + (iz / z_can) * (v1_z - v0_z))
    for ix in range(u_can):
        for idx_e in (0, -1):
            fe = bm.faces.new((top_c[ix][idx_e], top_c[ix + 1][idx_e], bot_c[ix + 1][idx_e], bot_c[ix][idx_e]))
            fe.material_index = m["gunmetal"]
            for lp in fe.loops:
                lp[uv_layer].uv = (0.25, 0.75)
    for iz in range(z_can):
        for idx_x in (0, -1):
            fe = bm.faces.new((top_c[idx_x][iz], top_c[idx_x][iz + 1], bot_c[idx_x][iz + 1], bot_c[idx_x][iz]))
            fe.material_index = m["gunmetal"]
            for lp in fe.loops:
                lp[uv_layer].uv = (0.25, 0.75)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    # Longitudinal titanium side rails & 3 transverse underside arch ribs on sunshield canopy
    for sgn_z in (-1.0, +1.0):
        a_e = sgn_z * ang_max
        pts_rail = [(-1.84 + 3.68 * (k / 6.0), cy + 1.58 * math.cos(a_e) * (1.0 - 0.14 * ((abs(-1.84 + 3.68 * (k / 6.0)) / 1.84) ** 3)), 1.58 * math.sin(a_e)) for k in range(7)]
        add_pipe_path(bm, pts_rail, 0.026, 6, m["gunmetal"], UV_GUN_FRAME, elbow_balls=False)
    for rx_arch in (-1.82, -0.95, +0.95, +1.82):
        et = 1.0 - 0.14 * ((abs(rx_arch) / 1.84) ** 3)
        pts_a = [(rx_arch, cy + 1.54 * math.cos(-ang_max + 2.0 * ang_max * (k / 8.0)) * et, 1.54 * math.sin(-ang_max + 2.0 * ang_max * (k / 8.0))) for k in range(9)]
        add_pipe_path(bm, pts_a, 0.022, 6, m["gunmetal"], UV_GUN_FRAME, elbow_balls=False)

    # 8 titanium standoff struts holding sunshield canopy over the two Z-93 saddle rings
    for sx in (-0.950, +0.950):
        for a_deg in (-42.0, -16.0, +16.0, +42.0):
            ar = math.radians(a_deg)
            p0 = (sx, cy + (r_tk + 0.02) * math.cos(ar), (r_tk + 0.02) * math.sin(ar))
            p1 = (sx, cy + (r_can_in + 0.01) * math.cos(ar) * 0.98, (r_can_in + 0.01) * math.sin(ar))
            add_cyl_between(bm, p0, p1, 0.026, 0.026, 8, m["gunmetal"], UV_GUN_FRAME)

    finalize_mesh_obj("SilverMLI_LCH4_Vessel", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 3B. CryoSaddles_Dual (SMOOTH Extruded Aerospace Cryo Cradles + 4 Splayed CFRP Quad Legs!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    for sx in (-0.950, +0.950):
        # Smooth watertight extruded curved cryo-saddle cradle hugging the Z-93 saddle band cleanly!
        # Cross-section in (Y, Z): smooth concave top arc (-48..+48 deg at r_in=1.334) + flat horizontal base y=0.58!
        n_arc = 14
        ang_c = math.radians(48.0)
        r_in = r_tk + 0.032
        y_base = 0.580
        z_outer = r_in * math.sin(ang_c) + 0.12
        # Build front (sx - 0.17) and back (sx + 0.17) vertex loops
        prof_yz = []
        for i in range(n_arc + 1):
            a = -ang_c + 2.0 * ang_c * (i / n_arc)
            prof_yz.append((cy - r_in * math.cos(a), r_in * math.sin(a)))
        prof_yz.append((cy - r_in * math.cos(ang_c), +z_outer))
        prof_yz.append((y_base, +z_outer))
        prof_yz.append((y_base, -z_outer))
        prof_yz.append((cy - r_in * math.cos(ang_c), -z_outer))

        before_s = set(bm.faces)
        n_p = len(prof_yz)
        v_left = [bm.verts.new(gvec(sx - 0.17, py, pz)) for (py, pz) in prof_yz]
        v_right = [bm.verts.new(gvec(sx + 0.17, py, pz)) for (py, pz) in prof_yz]
        # Side end-caps (triangulated cleanly from bottom-center midpoint to guarantee convex faces!)
        vm_l = bm.verts.new(gvec(sx - 0.17, 0.68, 0.0))
        vm_r = bm.verts.new(gvec(sx + 0.17, 0.68, 0.0))
        for i in range(n_p):
            inext = (i + 1) % n_p
            # Perimeter quad wall
            bm.faces.new((v_left[i], v_right[i], v_right[inext], v_left[inext]))
            # Side cap triangles
            bm.faces.new((vm_l, v_left[inext], v_left[i]))
            bm.faces.new((vm_r, v_right[i], v_right[inext]))
        sad_faces = [f for f in bm.faces if f not in before_s]
        for f in sad_faces:
            f.material_index = m["gunmetal"]
            f.smooth = False
        bmesh.ops.recalc_face_normals(bm, faces=sad_faces)
        _uv_box_project(bm, sad_faces, UV_GUN_FRAME)
        # Flanged bottom baseplate lip & bolted stiffener webs on each cryo saddle
        add_box(bm, (sx, y_base - 0.02, 0.0), (0.44, 0.055, z_outer * 2.04), m["gunmetal"], UV_GUN_FRAME, bevel=0.008)
        for sz_w in (-0.65, 0.0, +0.65):
            add_box(bm, (sx, 0.72, sz_w), (0.42, 0.24, 0.045), m["gunmetal"], UV_GUN_FRAME)

        # Pair of splayed CFRP/Ti thermal-break legs per saddle (4 quad legs total!)
        for sz_s in (-1.0, +1.0):
            p_top = Vector((sx, 1.38, sz_s * 1.10))
            fx = sx + (0.14 if sx > 0 else -0.14)
            fz = sz_s * 1.36
            p_bot = Vector((fx, 0.12, fz))
            add_sand_pad(bm, fx, fz, 0.27, 0.070, m["gunmetal"], UV_GUN_DUSTPAD, m["stainless"], UV_SS_BRUSHED, segs=14)
            add_cyl_between(bm, (fx, 0.068, fz), (fx, 0.155, fz), 0.10, 0.084, 10, m["gunmetal"], UV_GUN_FRAME)
            add_cyl_between(bm, tuple(p_top), tuple(p_bot), 0.064, 0.064, 12, m["cfrp"], UV_CFRP_TWILL)
            # Machined G10/Ti thermal-break isolator sleeves
            for frac in (0.22, 0.76):
                pm = p_top.lerp(p_bot, frac)
                du_v = (p_bot - p_top).normalized()
                add_cyl_between(bm, tuple(pm - du_v * 0.10), tuple(pm + du_v * 0.10), 0.082, 0.082, 12, m["cfrp"], UV_G10_ISO)
                add_cyl_between(bm, tuple(pm - du_v * 0.125), tuple(pm - du_v * 0.098), 0.088, 0.088, 12, m["stainless"], UV_SS_BRUSHED)
                add_cyl_between(bm, tuple(pm + du_v * 0.098), tuple(pm + du_v * 0.125), 0.088, 0.088, 12, m["stainless"], UV_SS_BRUSHED)

        # Transverse stainless cross-tie brace between front/rear legs of this saddle
        add_cyl_between(bm, (sx * 1.06, 0.42, -1.28), (sx * 1.06, 0.42, +1.28), 0.032, 0.032, 10, m["stainless"], UV_SS_BRUSHED)

    # Longitudinal stainless tie-bars connecting left & right saddles
    for sz_t in (-1.28, +1.28):
        add_cyl_between(bm, (-1.01, 0.42, sz_t), (+1.01, 0.42, sz_t), 0.030, 0.030, 10, m["stainless"], UV_SS_BRUSHED)

    finalize_mesh_obj("CryoSaddles_Dual", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 3C. Overhead_ReliefTree + Lower Insulated Transfer Manifold!
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Overhead stainless pressure-relief manifold tree piercing sunshield cap (exact Stage 1 §3.2!)
    add_cyl_between(bm, (0.0, 3.28, 0.0), (0.0, 3.94, 0.0), 0.085, 0.075, 14, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (0.0, 3.68, 0.0), (0, 1, 0), 0.175, 0.044, 6, 0.145, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 14)
    # 2.40 m horizontal stainless overhead balance header (matching mars_surface_infra_builder.gd L768!)
    add_cyl_between(bm, (-1.20, 3.84, 0.0), (+1.20, 3.84, 0.0), 0.062, 0.062, 12, m["stainless"], UV_SS_BRUSHED)
    for hx in (-1.20, +1.20):
        add_ring_flange(bm, (hx, 3.84, 0.0), (1, 0, 0), 0.105, 0.036, 6, 0.085, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    # Spoked safety-ochre overhead relief valve handwheel + relief bonnet
    add_spoked_handwheel(bm, (+0.42, 3.98, 0.0), (0, 1, 0), 0.140, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED, 14, 4)
    add_cyl_between(bm, (+0.42, 3.84, 0.0), (+0.42, 3.98, 0.0), 0.025, 0.025, 8, m["stainless"], UV_SS_BRUSHED)
    add_cyl_between(bm, (0.0, 3.92, 0.0), (0.0, 4.00, 0.0), 0.095, 0.075, 12, m["ochre"], UV_OCHRE_CLEAN)

    # Lower insulated LCH4 transfer manifold extending toward -Z (facing Sabatier skid!)
    add_cyl_between(bm, (0.0, 0.56, 0.0), (0.0, 0.80, 0.0), 0.18, 0.28, 14, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (0.0, 0.58, 0.0), (0, 1, 0), 0.22, 0.040, 6, 0.188, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 14)
    add_pipe_path(bm, [(0.0, 0.58, 0.0), (0.0, 0.34, 0.0), (0.0, 0.34, -1.60)], 0.072, 12, m["stainless"], UV_SS_BRUSHED)
    add_cyl_between(bm, (0.0, 0.34, -0.54), (0.0, 0.34, -0.88), 0.088, 0.088, 12, m["stainless"], UV_SS_BRAID)
    add_ring_flange(bm, (0.0, 0.34, -1.58), (0, 0, 1), 0.135, 0.040, 6, 0.110, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    add_cyl_between(bm, (0.0, 0.34, -1.16), (0.0, 0.58, -1.16), 0.026, 0.026, 8, m["stainless"], UV_SS_BRUSHED)
    add_spoked_handwheel(bm, (0.0, 0.60, -1.16), (0, 1, 0), 0.135, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED, 14, 4)
    # Grounded pipe saddle under lower manifold (STRICT y_min = 0.0000 m!)
    add_box(bm, (0.0, 0.028, -1.36), (0.34, 0.056, 0.28), m["gunmetal"], UV_GUN_DUSTPAD, bevel=0.008)
    add_box(bm, (0.0, 0.17, -1.36), (0.16, 0.24, 0.10), m["gunmetal"], UV_GUN_FRAME)

    rt_obj = finalize_mesh_obj("Overhead_ReliefTree", bm, mat_list, root)
    make_empty("CryoVent_Socket", rt_obj, (0.0, 4.020, 0.0))

    sockets = {
        "CryoVent_Socket": [0.0, 4.020, 0.0],
        "Overhead_Header_West": [-1.20, 3.84, 0.0],
        "Overhead_Header_East": [1.20, 3.84, 0.0],
        "Lower_Transfer_Stub_North": [0.0, 0.34, -1.60],
    }
    return audit_and_export_glb("ISRU-CH4-01", OUT_CH4, 12000, sockets)


# ===========================================================================
# MODULE 4: isru_radiator_26m2.glb (<= 6,500 tris — ISRU-DEP-01 26 m^2 Process Radiator!)
#   Exact Stage 1 spec: 8.50 m (Z) x 3.00 m (Y: 0.85..3.85 m), oriented strictly N-S along Z!
#   4 modular double-sided ribbed Z-93 heat-pipe cassettes + 5x A-frame stanchions on sand-pads
#   + basal stainless glycol header w/ 3 flanged spoked handwheel isolation valves!
# ===========================================================================
def build_radiator_26m2(mat_list: list, m: dict) -> dict:
    clear_scene_objects()
    root = make_empty("ISRU_RAD_26M2_Root", None, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 4A. Stanchions_5x (5 grounded titanium A-frame stanchions @ z = -4, -2, 0, +2, +4 m!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    for pz in (-4.00, -2.00, 0.00, +2.00, +4.00):
        # Wide basalt-dusted beveled sand-pad resting STRICTLY flush at y_min = 0.0000 m!
        add_box(bm, (0.0, 0.032, pz), (1.16, 0.064, 0.44), m["gunmetal"], UV_GUN_DUSTPAD, bevel=0.010)
        # Central vertical titanium stanchion mast (y = 0.06..3.94 m)
        add_cyl_between(bm, (0.0, 0.06, pz), (0.0, 3.94, pz), 0.066, 0.060, 10, m["gunmetal"], UV_GUN_FRAME, True, True)
        # Dual splayed A-frame side wind-braces (matching Stage 2 Turnaround Panel 04!)
        for sx in (-1.0, +1.0):
            add_cyl_between(bm, (sx * 0.44, 0.06, pz), (sx * 0.05, 1.56, pz), 0.038, 0.036, 8, m["gunmetal"], UV_GUN_FRAME)
            # Anchor bolt boss on sand-pad
            add_cyl_between(bm, (sx * 0.44, 0.05, pz), (sx * 0.44, 0.11, pz), 0.058, 0.052, 6, m["stainless"], UV_SS_BRUSHED)
        # Panel clamping brackets along mast
        for cy_cl in (0.85, 2.35, 3.85):
            add_box(bm, (0.0, cy_cl, pz), (0.19, 0.12, 0.16), m["gunmetal"], UV_GUN_FRAME)

    finalize_mesh_obj("Stanchions_5x", bm, mat_list, root)

    # -----------------------------------------------------------------------
    # 4B. Z93_ProcessWing_4Cassettes (8.50 x 3.00 m Ribbed Z-93 Panels + Basal Glycol Valve Manifold!)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    # Top & bottom horizontal structural collector headers (z in [-4.30, +4.30 m])
    add_box(bm, (0.0, 0.805, 0.0), (0.165, 0.115, 8.64), m["gunmetal"], UV_GUN_FRAME, bevel=0.008)
    add_box(bm, (0.0, 3.905, 0.0), (0.165, 0.115, 8.64), m["gunmetal"], UV_GUN_FRAME, bevel=0.008)
    # Outer N/S vertical titanium frame end-rails (z = +-4.28 m)
    for ez in (-4.28, +4.28):
        add_box(bm, (0.0, 2.355, ez), (0.155, 3.21, 0.095), m["gunmetal"], UV_GUN_FRAME)

    # 4 Modular Double-Sided Matte-White Z-93 Heat-Pipe Radiator Cassettes!
    # Span z in [-4.22..-2.12], [-2.08..-0.04], [+0.04..+2.08], [+2.12..+4.22] -> 8.50 m active width x 3.00 m H = 25.5-26.0 m^2!
    cassettes = [(-4.21, -2.08), (-1.92, -0.08), (+0.08, +1.92), (+2.08, +4.21)]
    for z0, z1 in cassettes:
        zc = 0.5 * (z0 + z1)
        zw = z1 - z0
        # Core Z-93 radiator cassette panel (thickness 0.072 m)
        add_box(bm, (0.0, 2.355, zc), (0.072, 2.98, zw), m["z93_rad"], UV_Z93_CASSETTE)
        # Crisp oriented stencil faces on BOTH +X (East) and -X (West) sides so text reads L-to-R cleanly!
        add_uv_quad(bm, (+0.039, 0.87, z1 - 0.02), (+0.039, 0.87, z0 + 0.02), (+0.039, 3.84, z0 + 0.02), (+0.039, 3.84, z1 - 0.02), m["z93_rad"], UV_Z93_CASSETTE)
        add_uv_quad(bm, (-0.039, 0.87, z0 + 0.02), (-0.039, 0.87, z1 - 0.02), (-0.039, 3.84, z1 - 0.02), (-0.039, 3.84, z0 + 0.02), m["z93_rad"], UV_Z93_CASSETTE)
        # Real 3D extruded vertical heat-pipe ribs (7 per face, stopped strictly inside y=1.18..3.46 m so top & bottom stencils read 100% RAZOR-SHARP!)
        n_ribs = 7
        for ri in range(n_ribs):
            rz = z0 + zw * (ri + 0.5) / n_ribs
            add_box(bm, (+0.048, 2.320, rz), (0.022, 2.24, 0.032), m["z93_rad"], UV_Z93_CLEAN)
            add_box(bm, (-0.048, 2.320, rz), (0.022, 2.24, 0.032), m["z93_rad"], UV_Z93_CLEAN)

    # BASAL STAINLESS GLYCOL SUPPLY & RETURN HEADERS (East +X flank, y = 0.28 & 0.48 m!)
    add_cyl_between(bm, (+0.26, 0.48, -4.18), (+0.26, 0.48, +4.18), 0.056, 0.056, 10, m["stainless"], UV_SS_BRUSHED)
    add_cyl_between(bm, (+0.48, 0.28, -4.18), (+0.48, 0.28, +4.18), 0.056, 0.056, 10, m["stainless"], UV_SS_BRUSHED)
    # End-caps on headers
    for ez in (-4.18, +4.18):
        add_ring_flange(bm, (+0.26, 0.48, ez), (0, 0, 1), 0.092, 0.030, 0, 0.0, m["gunmetal"], UV_GUN_FRAME, m["gunmetal"], UV_GUN_FRAME, 10)
        add_ring_flange(bm, (+0.48, 0.28, ez), (0, 0, 1), 0.092, 0.030, 0, 0.0, m["gunmetal"], UV_GUN_FRAME, m["gunmetal"], UV_GUN_FRAME, 10)
    # 4 Clean 90-deg vertical-elbow feeder taps entering DEAD-CENTER (x=0.0) into bottom of collector header!
    for zc_r in (-3.15, -1.00, +1.00, +3.15):
        add_cyl_between(bm, (+0.26, 0.48, zc_r), (-0.032, 0.48, zc_r), 0.036, 0.036, 8, m["stainless"], UV_SS_BRUSHED)
        add_cyl_between(bm, (0.0, 0.448, zc_r), (0.0, 0.77, zc_r), 0.036, 0.036, 8, m["stainless"], UV_SS_BRUSHED)
        add_ring_flange(bm, (0.0, 0.72, zc_r), (0, 1, 0), 0.068, 0.024, 0, 0.0, m["gunmetal"], UV_GUN_FRAME, m["gunmetal"], UV_GUN_FRAME, 8)
        add_cyl_between(bm, (+0.48, 0.28, zc_r + 0.18), (-0.030, 0.28, zc_r + 0.18), 0.034, 0.034, 8, m["stainless"], UV_SS_BRUSHED)
        add_cyl_between(bm, (0.0, 0.250, zc_r + 0.18), (0.0, 0.77, zc_r + 0.18), 0.034, 0.034, 8, m["stainless"], UV_SS_BRUSHED)
        add_ring_flange(bm, (0.0, 0.72, zc_r + 0.18), (0, 1, 0), 0.064, 0.024, 0, 0.0, m["gunmetal"], UV_GUN_FRAME, m["gunmetal"], UV_GUN_FRAME, 8)

    # HERO BASAL FLANGED HANDWHEEL GLYCOL ISOLATION VALVE MANIFOLD (Panel 04 showstopper!)
    # Twin stub manifolds turn East (+X) from basal headers through 3 clearly staggered bolted-flange gate valves!
    val_z_supply = -1.24
    val_z_return = -0.56
    add_pipe_path(bm, [(+0.26, 0.48, val_z_supply), (+0.26, 0.34, val_z_supply), (+1.56, 0.34, val_z_supply)], 0.058, 10, m["stainless"], UV_SS_BRUSHED, elbow_balls=False)
    add_pipe_path(bm, [(+0.48, 0.28, val_z_return), (+1.56, 0.28, val_z_return)], 0.058, 10, m["stainless"], UV_SS_BRUSHED, elbow_balls=False)
    # Cross-bypass bridge between supply & return with 3rd isolation valve (staggered clearly at x=+1.06!)
    add_pipe_path(bm, [(+1.06, 0.34, val_z_supply), (+1.06, 0.31, val_z_return)], 0.048, 8, m["stainless"], UV_SS_BRUSHED, elbow_balls=False)

    # Grounded bolted pipe-support saddles under valve manifold (STRICT y_min = 0.0000 m!)
    for sx_p in (+0.66, +1.36):
        add_box(bm, (sx_p, 0.026, -0.90), (0.26, 0.052, 1.04), m["gunmetal"], UV_GUN_DUSTPAD, bevel=0.006)
        add_box(bm, (sx_p, 0.16, val_z_supply), (0.10, 0.24, 0.16), m["gunmetal"], UV_GUN_FRAME)
        add_box(bm, (sx_p, 0.14, val_z_return), (0.10, 0.20, 0.16), m["gunmetal"], UV_GUN_FRAME)

    # 3 Distinct Clearly-Staggered Bolted-Flange Gate Isolation Valves + Spoked Safety-Ochre Handwheels!
    valve_locs = [
        ((+0.84, 0.34, val_z_supply), (1, 0, 0), 0.72),  # V-101 Supply
        ((+1.06, 0.31, -0.90),        (0, 0, 1), 0.66),  # V-102 Bypass (clear center!)
        ((+1.26, 0.28, val_z_return), (1, 0, 0), 0.68),  # V-103 Return
    ]
    for (vx, vy, vz), ax_v, wh_y in valve_locs:
        add_cyl_between(bm, (vx, vy - 0.09, vz), (vx, vy + 0.14, vz), 0.070, 0.060, 10, m["stainless"], UV_SS_BRUSHED)
        ax_vec = Vector(ax_v)
        for sign_f in (-1.0, +1.0):
            fc = Vector((vx, vy, vz)) + ax_vec * (sign_f * 0.115)
            add_ring_flange(bm, tuple(fc), ax_v, 0.110, 0.032, 6, 0.088, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 10)
        add_cyl_between(bm, (vx, vy + 0.14, vz), (vx, vy + 0.22, vz), 0.048, 0.032, 8, m["gunmetal"], UV_GUN_FRAME)
        add_cyl_between(bm, (vx, vy + 0.22, vz), (vx, wh_y, vz), 0.018, 0.018, 6, m["stainless"], UV_SS_BRUSHED)
        add_spoked_handwheel(bm, (vx, wh_y, vz), (0, 1, 0), 0.145, m["ochre"], UV_OCHRE_CLEAN, m["stainless"], UV_SS_BRUSHED, 11, 4)

    # Detailed Cylindrical Aerospace Motorized Bypass Actuator + Glycol Bourdon Gauge + Tag Plate!
    add_cyl_between(bm, (+1.32, 0.34, val_z_supply), (+1.32, 0.56, val_z_supply), 0.034, 0.034, 8, m["stainless"], UV_SS_BRUSHED)
    add_cyl_between(bm, (+1.22, 0.56, val_z_supply), (+1.42, 0.56, val_z_supply), 0.078, 0.078, 12, m["gunmetal"], UV_GUN_FRAME)
    add_cyl_between(bm, (+1.26, 0.56, val_z_supply), (+1.28, 0.56, val_z_supply), 0.094, 0.094, 12, m["stainless"], UV_AL_ANODIZED)
    add_cyl_between(bm, (+1.36, 0.56, val_z_supply), (+1.38, 0.56, val_z_supply), 0.094, 0.094, 12, m["stainless"], UV_AL_ANODIZED)
    add_box(bm, (+1.32, 0.65, val_z_supply), (0.08, 0.05, 0.08), m["ochre"], UV_OCHRE_CLEAN)
    # Bourdon Glycol Pressure Gauge mounted directly on return header beside V-103!
    add_gauge_assembly(bm, (+0.82, 0.52, val_z_return), 0.068, +1.0, m["gunmetal"], m["stainless"], UV_GAUGE_4)
    # Crisp Valve Manifold Identification Tag Plate
    add_box(bm, (+0.98, 0.15, -0.34), (0.52, 0.18, 0.028), m["gunmetal"], UV_GUN_FRAME)
    add_uv_quad(bm, (+0.73, 0.07, -0.322), (+1.23, 0.07, -0.322), (+1.23, 0.23, -0.322), (+0.73, 0.23, -0.322), m["gunmetal"], UV_VALVE_TAG)

    # East Header Connection Flanges (terminal stubs at x = +1.56 m + high-header flange @ y = 3.55, z = -0.90!)
    add_ring_flange(bm, (+1.56, 0.34, val_z_supply), (1, 0, 0), 0.115, 0.036, 6, 0.092, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    add_ring_flange(bm, (+1.56, 0.28, val_z_return), (1, 0, 0), 0.115, 0.036, 6, 0.092, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)
    # Upper-header East tap stub matching mars_surface_infra_builder.gd L811 (y = 3.55, z = -0.90)
    add_pipe_path(bm, [(0.0, 3.85, -0.90), (+0.26, 3.55, -0.90), (+0.44, 3.55, -0.90)], 0.056, 10, m["stainless"], UV_SS_BRUSHED)
    add_ring_flange(bm, (+0.44, 3.55, -0.90), (1, 0, 0), 0.105, 0.034, 6, 0.084, m["gunmetal"], UV_GUN_FRAME, m["stainless"], UV_SS_BRUSHED, 12)

    finalize_mesh_obj("Z93_ProcessWing_4Cassettes", bm, mat_list, root)

    sockets = {
        "Glycol_Supply_Stub_East": [1.56, 0.34, -1.24],
        "Glycol_Return_Stub_East": [1.56, 0.28, -0.56],
        "Upper_Header_Stub_East": [0.44, 3.55, -0.90],
    }
    return audit_and_export_glb("ISRU-DEP-01-RAD26", OUT_RAD, 6500, sockets)


# ===========================================================================
# MAIN ENTRYPOINT
# ===========================================================================
def main() -> None:
    print("=" * 80)
    print("BUILDING STAGE 3 PURE-GEMINI-NEON SABATIER METHALOX PROPELLANT FARM (4 GLBs)")
    print("=" * 80)

    # Clean default startup scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Synthesize & pack the 8 shared PBR materials once
    tex = build_shared_pbr_suite()
    mat_dict = create_shared_materials(tex)
    mat_keys = ["gold_mli", "silver_mli", "z93_rad", "stainless", "gunmetal", "cfrp", "ochre", "scada_em"]
    mat_list = [mat_dict[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    # Build & export all 4 terrain-snapped modular GLBs
    rep_skid = build_sabatier_skid(mat_list, m_idx)
    rep_lox = build_lox_sphere(mat_list, m_idx)
    rep_ch4 = build_ch4_tank(mat_list, m_idx)
    rep_rad = build_radiator_26m2(mat_list, m_idx)

    # Aggregate unique shared materials across all 4 GLBs
    all_mats = sorted(set(rep_skid["materials"]) | set(rep_lox["materials"]) | set(rep_ch4["materials"]) | set(rep_rad["materials"]))
    combined_5_inst_tris = rep_skid["tris"] + 2 * rep_lox["tris"] + rep_ch4["tris"] + rep_rad["tris"]

    manifest = {
        "cluster_id": "ISRU-SAB-01 + ISRU-LOX-01 + ISRU-CH4-01 + ISRU-DEP-01",
        "site_root_world_xz": [100.0, 310.0],
        "shared_material_count": len(all_mats),
        "shared_material_budget": 8,
        "shared_materials": all_mats,
        "combined_5_instance_tris": combined_5_inst_tris,
        "combined_5_instance_budget": 74500,
        "all_y_min_exact_zero": all(abs(r["y_min_m"]) < 0.0005 for r in (rep_skid, rep_lox, rep_ch4, rep_rad)),
        "live_yard_offsets_from_100_310": {
            "isru_sabatier_skid": {"offset_xz": [-4.20, -2.50], "world_xz": [95.80, 307.50]},
            "isru_lox_sphere_01": {"offset_xz": [1.40, -3.40], "world_xz": [101.40, 306.60]},
            "isru_lox_sphere_02": {"offset_xz": [1.40, 0.60], "world_xz": [101.40, 310.60]},
            "isru_ch4_tank": {"offset_xz": [-2.60, 3.60], "world_xz": [97.40, 313.60]},
            "isru_radiator_26m2": {"offset_xz": [-10.20, -1.60], "world_xz": [89.80, 308.40]},
        },
        "modules": {
            "isru_sabatier_skid": rep_skid,
            "isru_lox_sphere": rep_lox,
            "isru_ch4_tank": rep_ch4,
            "isru_radiator_26m2": rep_rad,
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 80)
    print(f"[FARM SUMMARY] SHARED MATERIALS : {len(all_mats)} / 8 : {all_mats}")
    print(f"[FARM SUMMARY] COMBINED 5-INST  : {combined_5_inst_tris:,} / 74,500 tris")
    print(f"[FARM SUMMARY] ALL y_min==0.000 : {manifest['all_y_min_exact_zero']}")
    print(f"[FARM SUMMARY] MANIFEST SAVED   : {MANIFEST_JSON}")
    print("=" * 80)


if __name__ == "__main__":
    main()
