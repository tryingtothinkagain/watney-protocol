"""
PWR-FSP-01 (NASA 40 kWe Fission Surface Power Reactor Unit)
+ PWR-PMAD-01 (500 V DC Paschen-Safe 1 bar N2 Transformer/Rectifier Skid)

Stage 3 High-Craft Pure-Gemini-Neon Blender 5.3.1 Procedural Modeler & 4K PBR Exporter.
100% procedural bpy + Windows GDI+ 4K vector stencils + NumPy PBR. ZERO AI image generation.

Produces (strictly inside scratch/infra_stage3/fsp/):
  - pwr_fsp_01_reactor.glb  (<= 28,000 tris, 7 shared PBR materials, y_min = 0.0000 m, H = 7.1000 m, umbrella OD = 7.5000 m)
  - pwr_pmad_01.glb         (<= 7,500 tris, same 7 shared PBR materials, y_min = 0.0000 m, exact 2.40 x 1.54 x 1.65 m)
  - pivot_manifest.json     (verified bounds, pit clearance r <= 1.62 m < 1.66 m, crest pads r = 3.35 m y = 2.55 m, pivots)

Coordinate contract (Godot 4.8 Forward+ via glTF export_yup=True):
  - Godot (gx, gy, gz) -> Blender (bx, by, bz) = (gx, -gz, gy)
  - Under export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)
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
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\fsp"
TEX_DIR = os.path.join(BASE_DIR, "textures")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")
OUT_REACTOR_GLB = os.path.join(BASE_DIR, "pwr_fsp_01_reactor.glb")
OUT_PMAD_GLB = os.path.join(BASE_DIR, "pwr_pmad_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")

os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    """Godot YXZ Euler -> Blender YXZ Euler (exact rigid mapping)."""
    rx = math.radians(pitch_x_deg)
    ry = math.radians(-roll_z_deg)
    rz = math.radians(yaw_y_deg)
    return Euler((rx, ry, rz), "YXZ")


# ---------------------------------------------------------------------------
# NUMPY PBR TEXTURE SYNTHESIZER (7 SHARED MATERIALS ACROSS BOTH GLBs!)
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


def _voronoi_crinkle_2d(sz: int, cells: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Tileable cellular Voronoi crinkle height + sharp fold ridges for realistic gold-Kapton MLI foil!"""
    rng = np.random.default_rng(seed)
    pts_y = rng.random((cells, cells), dtype=np.float32)
    pts_x = rng.random((cells, cells), dtype=np.float32)
    ys = np.linspace(0.0, float(cells), sz, endpoint=False, dtype=np.float32)
    xs = np.linspace(0.0, float(cells), sz, endpoint=False, dtype=np.float32)
    cy = np.floor(ys).astype(np.int32)
    cx = np.floor(xs).astype(np.int32)
    fy = ys - cy
    fx = xs - cx

    d1 = np.full((sz, sz), 1e9, dtype=np.float32)
    d2 = np.full((sz, sz), 1e9, dtype=np.float32)
    cell_tilt = np.zeros((sz, sz), dtype=np.float32)
    tilts = rng.uniform(-1.0, 1.0, (cells, cells)).astype(np.float32)

    for dy in (-1, 0, 1):
        ny = (cy + dy) % cells
        for dx in (-1, 0, 1):
            nx = (cx + dx) % cells
            px = dx + pts_x[ny][:, nx] - fx[None, :]
            py = dy + pts_y[ny][:, nx] - fy[:, None]
            dist = np.sqrt(px * px + py * py + 1e-6)
            mask1 = dist < d1
            d2 = np.where(mask1, d1, np.minimum(d2, dist))
            # Planar facet slope inside nearest cell creates genuine crumpled foil glint!
            slope = (px * 0.65 + py * 0.55) * tilts[ny][:, nx]
            cell_tilt = np.where(mask1, slope, cell_tilt)
            d1 = np.where(mask1, dist, d1)

    edge = np.clip((d2 - d1) * 2.4, 0.0, 1.0)
    h = np.clip(0.50 + cell_tilt * 0.42 + (1.0 - edge) * 0.28 - d1 * 0.20, 0.0, 1.0)
    return h, edge


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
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


def build_pbr_texture_suite() -> dict:
    """Synthesizes & packs 7 shared PBR materials across both reactor & PMAD GLBs!"""
    _ensure_stencils()
    tex = {}
    # Arcadia Planitia ferric basalt dust (MGS-1 #7D4B34 linear-calibrated for ACES Mars sun)
    mars_dust = np.array([0.49, 0.275, 0.165], dtype=np.float32)

    # -----------------------------------------------------------------------
    # 1. Mat_Z93_Radiator_4K (4096 x 4096)
    #    Matte Weathered Z-93 White (#DFDDD7) + 16 micro-ribbed heat-pipe channels
    #    + subtle terracotta-red & crisp white thermal expansion seams!
    # -----------------------------------------------------------------------
    print("[PBR] 1/7 Synthesizing Mat_Z93_Radiator_4K (4096x4096)...")
    sz = 4096
    n_z = _fbm_2d(1024, 1024, 10, 4, seed=101)
    n_z = np.repeat(np.repeat(n_z, 4, axis=0), 4, axis=1)
    n_micro = _tile_noise_2d(1024, 1024, 96, 96, seed=102)
    n_micro = np.repeat(np.repeat(n_micro, 4, axis=0), 4, axis=1)

    # Fine ceramic matte Z-93 base (#DFDDD7 calibrated so Mars sun reads crisp & matte, ZERO glare!)
    alb_z = np.array([0.815, 0.804, 0.778], dtype=np.float32)[None, None, :]
    alb_z = alb_z + (n_z[:, :, None] - 0.5) * 0.065 + (n_micro[:, :, None] - 0.5) * 0.025

    # Subtle heat-pipe tonal ribbing across Left Half (petal face U 0..0.5)
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    is_petal = (u_lin < 0.5).astype(np.float32)
    rib_wave = 0.5 + 0.5 * np.cos(u_lin * 2.0 * 16.0 * 2.0 * math.pi)
    alb_z = alb_z - (1.0 - rib_wave[:, :, None]) * 0.028 * is_petal[:, :, None]

    st_z = _load_img_rgba(os.path.join(TEX_DIR, "stencil_z93_rad_4k.png"), sz, sz)
    ht_z = _load_img_rgba(os.path.join(TEX_DIR, "height_z93_rad_4k.png"), sz, sz)
    if st_z is not None:
        alb_z = _alpha_over(alb_z, st_z)
        paint_z = st_z[:, :, 3]
    else:
        paint_z = np.zeros((sz, sz), dtype=np.float32)

    # Very light Martian wind-blown dust patina near inner hub & header edges (keeps panels high-contrast!)
    dust_z = np.clip((0.18 - v_lin) * 0.55 * is_petal + (n_z - 0.55) * 0.14, 0.0, 0.14) * (1.0 - paint_z * 0.6)
    alb_z = alb_z * (1.0 - dust_z[:, :, None]) + mars_dust[None, None, :] * dust_z[:, :, None]

    h_zb = ht_z[:, :, 0] if ht_z is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_z = h_zb + (rib_wave - 0.5) * 0.16 * is_petal + (n_micro - 0.5) * 0.045
    nrm_z = _height_to_normal_gl(h_z, strength=3.0)

    ao_z = np.clip(0.95 + (h_zb - 0.5) * 0.36 - (1.0 - rib_wave) * 0.06 * is_petal, 0.58, 1.0)
    rgh_z = np.clip(0.73 + (n_z - 0.5) * 0.10 + dust_z * 0.25 - paint_z * 0.05, 0.55, 0.92)
    met_z = np.clip(0.03 + paint_z * 0.04 - dust_z * 0.02, 0.01, 0.10)
    orm_z = np.stack((ao_z, rgh_z, met_z), axis=-1)

    tex["z93_rad"] = (
        _save_rgba_png(alb_z, os.path.join(TEX_DIR, "pbr_z93_rad_alb.png"), "sRGB"),
        _save_rgba_png(orm_z, os.path.join(TEX_DIR, "pbr_z93_rad_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_z, os.path.join(TEX_DIR, "pbr_z93_rad_nrm.png"), "Non-Color"),
    )
    del alb_z, orm_z, nrm_z, st_z, ht_z, n_z, n_micro, rib_wave

    # -----------------------------------------------------------------------
    # 2. Mat_Titanium_Mast_2K (2048 x 2048)
    #    Left Half (U 0..0.5): Bead-Blasted Anodized Ti-6Al-4V / Al-7075 (#A0A6AC) + ring weld seams
    #    TR (U 0.5..1.0, V 0.5..1.0): Cold-Rolled 316L Brushed Stainless Steel (#CED3DA) w/ subtle heat temper
    #    BR-L (U 0.5..0.75, V 0..0.5): Aerospace Copper HVDC Bus Conductors (#B86B43)
    #    BR-R (U 0.75..1.0, V 0..0.5): Corrugated Stainless Heat-Pipe Expansion Bellows!
    # -----------------------------------------------------------------------
    print("[PBR] 2/7 Synthesizing Mat_Titanium_Mast_2K (2048x2048)...")
    sz = 2048
    n_t = _fbm_2d(512, 512, 8, 4, seed=201)
    n_t = np.repeat(np.repeat(n_t, 4, axis=0), 4, axis=1)
    br_h = _tile_noise_2d(512, 128, 180, 12, seed=202)
    br_h = np.repeat(np.repeat(br_h, 4, axis=0), 16, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    grain = (n_t * 0.55 + br_h * 0.45 - 0.5) * 0.085
    alb_t = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_t = np.zeros((sz, sz), dtype=np.float32)
    met_t = np.zeros((sz, sz), dtype=np.float32)
    h_t = np.full((sz, sz), 0.5, dtype=np.float32)

    # Left Half: Anodized Bead-Blasted Titanium / Brushed 7075-T6 Aluminum
    weld_bands = np.exp(-np.square(((yy * 6.0) % 1.0 - 0.5) / 0.025)) * 0.09
    alb_t[:, :1024] = np.array([0.62, 0.645, 0.675], dtype=np.float32)[None, None, :] + grain[:, :1024, None] - weld_bands[:, :1024, None] * 0.6
    rgh_t[:, :1024] = 0.36 + grain[:, :1024] * 1.1 + weld_bands[:, :1024] * 0.25
    met_t[:, :1024] = 0.82
    h_t[:, :1024] = 0.5 + grain[:, :1024] * 0.5 + weld_bands[:, :1024] * 0.4

    # TR: Cold-Rolled 316L Stainless Steel (Vessel, Heat-Pipe Manifolds, Cable Glands, Breaker Canisters)
    temper = np.clip((yy[1024:, 1024:] - 0.85) * 4.5, 0.0, 0.35)
    straw = np.array([0.74, 0.67, 0.56], dtype=np.float32)[None, None, :]
    ss_base = np.array([0.76, 0.78, 0.81], dtype=np.float32)[None, None, :] + grain[1024:, 1024:, None] * 1.1
    alb_t[1024:, 1024:] = ss_base * (1.0 - temper[:, :, None]) + straw * temper[:, :, None]
    rgh_t[1024:, 1024:] = 0.31 + grain[1024:, 1024:] * 1.0
    met_t[1024:, 1024:] = 0.88
    h_t[1024:, 1024:] = 0.5 + grain[1024:, 1024:] * 0.45

    # BR-L: Brushed Aerospace Copper HVDC Bus
    alb_t[:1024, 1024:1536] = np.array([0.75, 0.43, 0.25], dtype=np.float32)[None, None, :] + grain[:1024, 1024:1536, None] * 0.9
    rgh_t[:1024, 1024:1536] = 0.28 + grain[:1024, 1024:1536] * 0.8
    met_t[:1024, 1024:1536] = 0.92
    h_t[:1024, 1024:1536] = 0.5 + grain[:1024, 1024:1536] * 0.4

    # BR-R: Corrugated Stainless Heat-Pipe Expansion Bellows (sharp high-contrast accordion flutes!)
    bel = 0.5 + 0.5 * np.sin(yy[:1024, 1536:] * 28.0 * 2.0 * math.pi)
    alb_t[:1024, 1536:] = np.array([0.58, 0.60, 0.63], dtype=np.float32)[None, None, :] + (bel[:, :, None] - 0.5) * 0.24
    rgh_t[:1024, 1536:] = 0.24 + (1.0 - bel) * 0.34
    met_t[:1024, 1536:] = 0.88 - (1.0 - bel) * 0.20
    h_t[:1024, 1536:] = 0.15 + bel * 0.78

    # Subtle bottom Arcadia dust on lower edge of titanium/stainless
    dust_t = np.clip((0.10 - yy) / 0.10, 0.0, 1.0) * (xx < 0.5).astype(np.float32) * (0.45 + n_t * 0.6) * 0.34
    alb_t = alb_t * (1.0 - dust_t[:, :, None]) + mars_dust[None, None, :] * dust_t[:, :, None]
    rgh_t = np.clip(rgh_t + dust_t * 0.55, 0.18, 0.95)
    met_t = np.clip(met_t - dust_t * 0.72, 0.04, 0.94)

    nrm_t = _height_to_normal_gl(h_t, strength=3.2)
    ao_t = np.clip(0.92 + (h_t - 0.5) * 0.45 - dust_t * 0.12, 0.48, 1.0)
    orm_t = np.stack((ao_t, rgh_t, met_t), axis=-1)

    tex["titanium"] = (
        _save_rgba_png(alb_t, os.path.join(TEX_DIR, "pbr_titanium_alb.png"), "sRGB"),
        _save_rgba_png(orm_t, os.path.join(TEX_DIR, "pbr_titanium_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_t, os.path.join(TEX_DIR, "pbr_titanium_nrm.png"), "Non-Color"),
    )
    del alb_t, orm_t, nrm_t, n_t, br_h, yy, xx

    # -----------------------------------------------------------------------
    # 3. Mat_Quilted_Gold_MLI_2K (2048 x 2048)
    #    Ultra-Realistic Crinkled Quilted Gold-Kapton MLI Thermal Blanket (#C49434)
    #    Multi-scale cellular Voronoi foil facets + diamond/rectangular quilt seams + subtle lower dust!
    # -----------------------------------------------------------------------
    print("[PBR] 3/7 Synthesizing Mat_Quilted_Gold_MLI_2K (2048x2048)...")
    sz = 2048
    h_vor1, e_vor1 = _voronoi_crinkle_2d(512, 18, seed=301)
    h_vor2, e_vor2 = _voronoi_crinkle_2d(512, 38, seed=302)
    h_vor = np.clip(h_vor1 * 0.62 + h_vor2 * 0.38, 0.0, 1.0)
    e_vor = np.clip(e_vor1 * 0.55 + e_vor2 * 0.45, 0.0, 1.0)
    h_vor = np.repeat(np.repeat(h_vor, 4, axis=0), 4, axis=1)
    e_vor = np.repeat(np.repeat(e_vor, 4, axis=0), 4, axis=1)
    n_k = _fbm_2d(512, 512, 12, 3, seed=303)
    n_k = np.repeat(np.repeat(n_k, 4, axis=0), 4, axis=1)

    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    # Diamond + vertical gore quilt stitch pattern (pinches the foil cleanly!)
    d_q1 = np.abs(((xx * 6.0 + yy * 6.0) % 1.0) - 0.5) * 2.0
    d_q2 = np.abs(((xx * 6.0 - yy * 6.0) % 1.0) - 0.5) * 2.0
    stitch_trench = np.clip(1.0 - np.minimum(d_q1, d_q2) / 0.055, 0.0, 1.0)
    pillow = np.power(np.minimum(d_q1, d_q2), 0.32)
    # Vertical seam tapes every 0.25 U
    v_seam = np.exp(-np.square(((xx * 4.0) % 1.0 - 0.5) / 0.012))

    h_mli = np.clip(h_vor * 0.68 + pillow * 0.24 - stitch_trench * 0.34 - v_seam * 0.16, 0.0, 1.0)

    # Rich NASA aluminized gold Kapton polyimide tone (#C89432 -> warm burnished gold creases!)
    gold_hi = np.array([0.90, 0.68, 0.22], dtype=np.float32)[None, None, :]
    gold_lo = np.array([0.62, 0.41, 0.11], dtype=np.float32)[None, None, :]
    alb_m = gold_lo * (1.0 - h_mli[:, :, None]) + gold_hi * h_mli[:, :, None]
    # Dark pinched stitch thread & seam tape accent
    thread_col = np.array([0.28, 0.20, 0.10], dtype=np.float32)[None, None, :]
    alb_m = alb_m * (1.0 - stitch_trench[:, :, None] * 0.55) + thread_col * (stitch_trench[:, :, None] * 0.55)
    # Subtle Arcadia basalt dust settled in lower skirt rim (V < 0.22) and deep foil creases
    skirt_dust = np.clip((0.20 - yy) / 0.20, 0.0, 1.0) * (0.45 + n_k * 0.70) * 0.42
    crease_dust = np.clip((0.36 - h_mli) * 0.65, 0.0, 0.20)
    dust_m = np.clip(skirt_dust + crease_dust, 0.0, 0.50)
    alb_m = alb_m * (1.0 - dust_m[:, :, None]) + mars_dust[None, None, :] * dust_m[:, :, None]

    nrm_m = _height_to_normal_gl(h_mli, strength=4.2)
    ao_m = np.clip(0.62 + h_mli * 0.38 - stitch_trench * 0.22, 0.36, 1.0)
    rgh_m = np.clip(0.24 + (1.0 - h_mli) * 0.22 + (1.0 - e_vor) * 0.10 + dust_m * 0.45 + stitch_trench * 0.30, 0.18, 0.92)
    met_m = np.clip(0.88 - dust_m * 0.68 - stitch_trench * 0.55, 0.08, 0.94)
    orm_m = np.stack((ao_m, rgh_m, met_m), axis=-1)

    tex["gold_mli"] = (
        _save_rgba_png(alb_m, os.path.join(TEX_DIR, "pbr_gold_mli_alb.png"), "sRGB"),
        _save_rgba_png(orm_m, os.path.join(TEX_DIR, "pbr_gold_mli_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_m, os.path.join(TEX_DIR, "pbr_gold_mli_nrm.png"), "Non-Color"),
    )
    del alb_m, orm_m, nrm_m, h_vor, e_vor, h_mli, n_k, yy, xx

    # -----------------------------------------------------------------------
    # 4. Mat_Gunmetal_Shield_4K (4096 x 4096)
    #    TL: PMAD Long Side Pressure Door ("500V DC · PWR-FSP-01 // 40 kWe" + Trefoil + HV Triangle!)
    #    TR: PMAD West Bulkhead ("1 BAR N2 // PASCHEN-SAFE")
    #    BL: General Dark Bead-Blasted Tungsten/Titanium Gunmetal (#32363C)
    #    BR: Ground-Contact Heavy Arcadia Basalt-Dusted Gunmetal (Pit collar, plinth, berm pads!)
    # -----------------------------------------------------------------------
    print("[PBR] 4/7 Synthesizing Mat_Gunmetal_Shield_4K (4096x4096)...")
    sz = 4096
    n_g = _fbm_2d(1024, 1024, 10, 4, seed=401)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    br_g = _tile_noise_2d(1024, 256, 200, 14, seed=402)
    br_g = np.repeat(np.repeat(br_g, 4, axis=0), 16, axis=1)
    grain_g = (n_g * 0.62 + br_g * 0.38 - 0.5) * 0.075

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    tl_m = ((v_lin >= 0.50) & (u_lin < 0.50)).astype(np.float32)
    tr_m = ((v_lin >= 0.50) & (u_lin >= 0.50)).astype(np.float32)
    bl_m = ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    br_m = ((v_lin < 0.50) & (u_lin >= 0.50)).astype(np.float32)

    # Dark aerospace bead-blasted gunmetal (#32363C)
    alb_g = np.array([0.195, 0.212, 0.238], dtype=np.float32)[None, None, :] + grain_g[:, :, None]
    rgh_g = np.full((sz, sz), 0.46, dtype=np.float32) + grain_g * 1.25
    met_g = np.full((sz, sz), 0.62, dtype=np.float32)

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_gunmetal_4k.png"), sz, sz)
    if st_g is not None:
        alb_g = _alpha_over(alb_g, st_g)
        paint_g = st_g[:, :, 3]
    else:
        paint_g = np.zeros((sz, sz), dtype=np.float32)

    # Subtle lower dust on PMAD doors (bottom 15% of TL), clean TR above cable glands,
    # and rich authentic Arcadia basalt grounding dust on BR (pit collar / plinth / berm crest pads!)
    tl_dust = np.clip((0.57 - v_lin) / 0.07, 0.0, 1.0) * tl_m * 0.24
    bl_dust = np.clip((0.12 - v_lin) / 0.12, 0.0, 1.0) * bl_m * 0.28
    br_grad = np.clip(0.32 + (0.48 - v_lin) * 0.95, 0.18, 0.85) * br_m
    dust_g = np.clip((tl_dust + bl_dust + br_grad * 0.72) * (0.48 + n_g * 0.85) * (1.0 - paint_g * 0.78), 0.0, 0.72)

    alb_g = alb_g * (1.0 - dust_g[:, :, None]) + mars_dust[None, None, :] * dust_g[:, :, None]

    h_gb = ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_g = h_gb + grain_g * 0.45 + dust_g * (n_g - 0.5) * 0.22
    nrm_g = _height_to_normal_gl(h_g, strength=3.1)

    ao_g = np.clip(0.93 + (h_gb - 0.5) * 0.42 - dust_g * 0.14, 0.48, 1.0)
    rgh_g = np.clip(rgh_g + paint_g * 0.12 + dust_g * 0.46, 0.22, 0.95)
    met_g = np.clip(met_g - paint_g * 0.48 - dust_g * 0.58, 0.02, 0.82)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    tex["gunmetal"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_g, br_g

    # -----------------------------------------------------------------------
    # 5. Mat_CFRP_Spars_2K (2048 x 2048)
    #    Woven Matte Dark Charcoal CFRP Twill (#24272B) for radial umbrella spars & cable boots
    # -----------------------------------------------------------------------
    print("[PBR] 5/7 Synthesizing Mat_CFRP_Spars_2K (2048x2048)...")
    sz = 2048
    n_c = _fbm_2d(512, 512, 8, 3, seed=501)
    n_c = np.repeat(np.repeat(n_c, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    twill = (np.floor(xx * 160.0) + np.floor(yy * 160.0)) % 4.0
    cfrp_h = np.where(twill < 2.0, 0.58 + 0.14 * np.sin(xx * 160.0 * math.pi), 0.42 + 0.14 * np.sin(yy * 160.0 * math.pi))
    alb_c = np.array([0.135, 0.148, 0.165], dtype=np.float32)[None, None, :] + (cfrp_h[:, :, None] - 0.5) * 0.085 + (n_c[:, :, None] - 0.5) * 0.03
    rgh_c = np.clip(0.44 + (0.5 - cfrp_h) * 0.14 + (n_c - 0.5) * 0.08, 0.28, 0.68)
    met_c = np.full((sz, sz), 0.14, dtype=np.float32)
    ao_c = np.clip(0.76 + cfrp_h * 0.24, 0.55, 1.0)
    nrm_c = _height_to_normal_gl(cfrp_h, strength=2.6)
    orm_c = np.stack((ao_c, rgh_c, met_c), axis=-1)

    tex["cfrp"] = (
        _save_rgba_png(alb_c, os.path.join(TEX_DIR, "pbr_cfrp_alb.png"), "sRGB"),
        _save_rgba_png(orm_c, os.path.join(TEX_DIR, "pbr_cfrp_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_c, os.path.join(TEX_DIR, "pbr_cfrp_nrm.png"), "Non-Color"),
    )
    del alb_c, orm_c, nrm_c, n_c, yy, xx

    # -----------------------------------------------------------------------
    # 6. Mat_SafetyOchre_Hazard_2K (2048 x 2048)
    #    TL: Mast Radiation Hazard Placard | BL-L: 1.0 BAR N2 Gauge Dial | BL-R: Hazard Stripes
    #    TR: Muted Meridian Safety-Ochre (#BD7D26) | BR: Glazed Ivory Ceramic HVDC Bushings
    # -----------------------------------------------------------------------
    print("[PBR] 6/7 Synthesizing Mat_SafetyOchre_Hazard_2K (2048x2048)...")
    sz = 2048
    n_h = _fbm_2d(512, 512, 10, 3, seed=601)
    n_h = np.repeat(np.repeat(n_h, 4, axis=0), 4, axis=1)
    v_h = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_h = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    is_cer = ((v_h < 0.50) & (u_h >= 0.50)).astype(np.float32)
    is_dial = ((v_h >= 0.25) & (v_h < 0.50) & (u_h < 0.25)).astype(np.float32)

    base_h = np.array([0.74, 0.49, 0.15], dtype=np.float32)[None, None, :] + (n_h[:, :, None] - 0.5) * 0.04
    st_h = _load_img_rgba(os.path.join(TEX_DIR, "stencil_hazard_2k.png"), sz, sz)
    ht_h = _load_img_rgba(os.path.join(TEX_DIR, "height_hazard_2k.png"), sz, sz)
    alb_h = _alpha_over(base_h, st_h) if st_h is not None else base_h
    alb_h = alb_h + (n_h[:, :, None] - 0.5) * 0.03

    h_hb = ht_h[:, :, 0] if ht_h is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    nrm_h = _height_to_normal_gl(h_hb + (n_h - 0.5) * 0.04, strength=2.6)
    ao_h = np.clip(0.94 + (h_hb - 0.5) * 0.34, 0.56, 1.0)
    rgh_h = np.clip(0.52 * (1.0 - is_cer - is_dial) + 0.24 * is_cer + 0.16 * is_dial + (n_h - 0.5) * 0.08, 0.12, 0.78)
    met_h = np.clip(0.12 * (1.0 - is_cer - is_dial) + 0.03 * is_cer + 0.05 * is_dial, 0.02, 0.18)
    orm_h = np.stack((ao_h, rgh_h, met_h), axis=-1)

    tex["hazard"] = (
        _save_rgba_png(alb_h, os.path.join(TEX_DIR, "pbr_hazard_alb.png"), "sRGB"),
        _save_rgba_png(orm_h, os.path.join(TEX_DIR, "pbr_hazard_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_h, os.path.join(TEX_DIR, "pbr_hazard_nrm.png"), "Non-Color"),
    )
    del alb_h, orm_h, nrm_h, st_h, ht_h, n_h

    # -----------------------------------------------------------------------
    # 7. Mat_Telemetry_LED (128 x 64 dual-zone emissive strip: Left = Warm Amber Beacon, Right = Green SCADA LED)
    #    ZERO cartoon green nuclear glow on the reactor! Amber aviation beacon + tiny PMAD SCADA dots only!
    # -----------------------------------------------------------------------
    print("[PBR] 7/7 Synthesizing Mat_Telemetry_LED (128x64 industrial amber/green SCADA strip)...")
    led_arr = np.zeros((64, 128, 3), dtype=np.float32)
    led_arr[:, :64] = np.array([0.98, 0.64, 0.18], dtype=np.float32)  # Warm amber aviation obstruction beacon
    led_arr[:, 64:] = np.array([0.22, 0.88, 0.40], dtype=np.float32)  # Subtle green SCADA ONLINE micro-LED
    tex["led_img"] = _save_rgba_png(led_arr, os.path.join(TEX_DIR, "pbr_telemetry_led.png"), "sRGB")

    return tex


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_shared_materials(tex_suite: dict) -> dict:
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

    # 7. Industrial Telemetry LED / Aviation Beacon Material
    mat_led = bpy.data.materials.new(name="Mat_Telemetry_LED")
    mat_led.use_nodes = True
    nt_l = mat_led.node_tree
    nt_l.nodes.clear()
    out_l = nt_l.nodes.new("ShaderNodeOutputMaterial")
    out_l.location = (480, 0)
    bsdf_l = nt_l.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_l.location = (180, 0)
    bsdf_l.inputs["Roughness"].default_value = 0.22
    bsdf_l.inputs["Metallic"].default_value = 0.05
    bsdf_l.inputs["Emission Strength"].default_value = 2.6
    nt_l.links.new(bsdf_l.outputs["BSDF"], out_l.inputs["Surface"])
    n_led = nt_l.nodes.new("ShaderNodeTexImage")
    n_led.image = tex_suite["led_img"]
    n_led.interpolation = "Closest"
    n_led.location = (-220, 80)
    nt_l.links.new(n_led.outputs["Color"], bsdf_l.inputs["Base Color"])
    nt_l.links.new(n_led.outputs["Color"], bsdf_l.inputs["Emission Color"])

    return {
        "z93_rad": make_pbr("Mat_Z93_Radiator_4K", "z93_rad", normal_str=1.05),
        "titanium": make_pbr("Mat_Titanium_Mast_2K", "titanium", normal_str=1.05),
        "gold_mli": make_pbr("Mat_Quilted_Gold_MLI_2K", "gold_mli", normal_str=1.22),
        "gunmetal": make_pbr("Mat_Gunmetal_Shield_4K", "gunmetal", normal_str=1.05),
        "cfrp": make_pbr("Mat_CFRP_Spars_2K", "cfrp", normal_str=1.00),
        "hazard": make_pbr("Mat_SafetyOchre_Hazard_2K", "hazard", normal_str=1.00),
        "led": mat_led,
    }


# ---------------------------------------------------------------------------
# UV ATLAS REGIONS (CLEAN CONSTANTS)
# ---------------------------------------------------------------------------
UV_Z93_PETAL    = (0.004, 0.004, 0.496, 0.996)
UV_Z93_CLEAN    = (0.540, 0.040, 0.960, 0.460)
UV_Z93_STAMP    = (0.540, 0.540, 0.960, 0.960)

UV_TI_MAST      = (0.030, 0.040, 0.470, 0.960)
UV_TI_CLEAN     = (0.040, 0.250, 0.460, 0.940)
UV_SS_316L      = (0.530, 0.530, 0.970, 0.970)
UV_COPPER       = (0.530, 0.040, 0.720, 0.460)
UV_BELLOWS      = (0.770, 0.020, 0.980, 0.480)

UV_GOLD_FULL    = (0.020, 0.020, 0.980, 0.980)
UV_GOLD_CLEAN   = (0.020, 0.260, 0.980, 0.980)

UV_GUN_PMAD_SIDE = (0.012, 0.512, 0.488, 0.988)
UV_GUN_PMAD_WEST = (0.512, 0.512, 0.988, 0.988)
UV_GUN_STD      = (0.040, 0.040, 0.460, 0.460)
UV_GUN_DUSTY    = (0.540, 0.040, 0.960, 0.460)

UV_CFRP_STD     = (0.040, 0.040, 0.960, 0.960)

UV_HAZ_PLACARD  = (0.006, 0.506, 0.494, 0.994)
UV_HAZ_DIAL     = (0.008, 0.258, 0.242, 0.492)
UV_HAZ_STRIPE   = (0.260, 0.040, 0.480, 0.460)
UV_HAZ_OCHRE    = (0.540, 0.540, 0.960, 0.960)
UV_HAZ_CERAMIC  = (0.540, 0.040, 0.960, 0.460)

UV_LED_AMBER    = (0.100, 0.150, 0.400, 0.850)
UV_LED_GREEN    = (0.600, 0.150, 0.900, 0.850)


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (ALL IN GODOT COORDS, AUTO-UV, CLEAN NORMALS!)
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


def add_uv_quad(
    bm: bmesh.types.BMesh,
    bl_g: tuple[float, float, float],
    br_g: tuple[float, float, float],
    tr_g: tuple[float, float, float],
    tl_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> bmesh.types.BMFace:
    """Creates a single outward-facing quad (CCW as seen from outside) with exact upright UVs!"""
    uv_layer = bm.loops.layers.uv.verify()
    v0 = bm.verts.new(gvec(*bl_g))
    v1 = bm.verts.new(gvec(*br_g))
    v2 = bm.verts.new(gvec(*tr_g))
    v3 = bm.verts.new(gvec(*tl_g))
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = mat_idx
    f.smooth = False
    u0, v_0, u1, v_1 = uv_rect
    uvs = ((u0, v_0), (u1, v_0), (u1, v_1), (u0, v_1))
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = UV_GUN_STD,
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


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float] = UV_TI_CLEAN,
    cap_ends: bool = True,
    smooth: bool = True,
) -> list:
    v0 = gvec(*p0_g)
    v1 = gvec(*p1_g)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return []
    z_axis = diff.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_axis.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_axis = ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    uv_layer = bm.loops.layers.uv.verify()
    u0, vv0, u1, vv1 = uv_rect
    du, dv = u1 - u0, vv1 - vv0

    ring0 = []
    ring1 = []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        dir_r = x_axis * ca + y_axis * sa
        ring0.append(bm.verts.new(v0 + dir_r * r0))
        ring1.append(bm.verts.new(v1 + dir_r * r1))

    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = smooth
        ta = i / segs
        tb = (i + 1) / segs
        uvs = ((u0 + ta * du, vv0), (u0 + tb * du, vv0), (u0 + tb * du, vv1), (u0 + ta * du, vv1))
        for lp, uv in zip(f.loops, uvs):
            lp[uv_layer].uv = uv
        faces.append(f)

    if cap_ends:
        if r0 > 1e-5:
            f0 = bm.faces.new(list(reversed(ring0)))
            f0.material_index = mat_idx
            f0.smooth = False
            for lp in f0.loops:
                lp[uv_layer].uv = ((u0 + u1) * 0.5, vv0 + 0.1 * dv)
            faces.append(f0)
        if r1 > 1e-5:
            f1 = bm.faces.new(ring1)
            f1.material_index = mat_idx
            f1.smooth = False
            for lp in f1.loops:
                lp[uv_layer].uv = ((u0 + u1) * 0.5, vv1 - 0.1 * dv)
            faces.append(f1)
    return faces


def add_lathe(
    bm: bmesh.types.BMesh,
    center_xz_g: tuple[float, float],
    profile_ry: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    smooth: bool = True,
    cap_bottom: bool = False,
    cap_top: bool = False,
    crinkle_amp: float = 0.0,
    crinkle_seed: int = 0,
) -> list:
    """Revolves a (radius, y_godot) profile around vertical axis at (cx, cz), with optional 3D foil crinkle!"""
    cx, cz = center_xz_g
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n_rings = len(profile_ry)
    rings = []
    rng = np.random.default_rng(crinkle_seed) if crinkle_amp > 0.0 else None

    for ri, (rad, yg) in enumerate(profile_ry):
        ring = []
        for i in range(segs):
            ang = (2.0 * math.pi * i) / segs
            dr = 0.0
            if crinkle_amp > 0.0 and 0 < ri < (n_rings - 1) and rad > 0.05:
                # Subtle organic crinkled Kapton facet perturbation!
                dr = float(rng.uniform(-crinkle_amp, crinkle_amp))
            r_eff = max(rad + dr, 0.001)
            ring.append(bm.verts.new(gvec(cx + math.cos(ang) * r_eff, yg, cz + math.sin(ang) * r_eff)))
        rings.append(ring)

    faces = []
    for ri in range(n_rings - 1):
        va = ri / max(n_rings - 1, 1)
        vb = (ri + 1) / max(n_rings - 1, 1)
        r_a = rings[ri]
        r_b = rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            # Outward normal check: in Godot (cos a, y, sin a), increasing ang goes CW from +Y,
            # so (r_a[j], r_a[i], r_b[i], r_b[j]) faces outward!
            f = bm.faces.new((r_a[j], r_a[i], r_b[i], r_b[j]))
            f.material_index = mat_idx
            f.smooth = smooth
            ta = i / segs
            tb = (i + 1) / segs
            uvs = ((u0 + tb * du, v0 + va * dv), (u0 + ta * du, v0 + va * dv),
                   (u0 + ta * du, v0 + vb * dv), (u0 + tb * du, v0 + vb * dv))
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
            faces.append(f)

    if cap_bottom and profile_ry[0][0] > 1e-4:
        fb = bm.faces.new(rings[0])
        fb.material_index = mat_idx
        fb.smooth = False
        for lp in fb.loops:
            lp[uv_layer].uv = ((u0 + u1) * 0.5, v0 + 0.05 * dv)
        faces.append(fb)
    if cap_top and profile_ry[-1][0] > 1e-4:
        ft = bm.faces.new(list(reversed(rings[-1])))
        ft.material_index = mat_idx
        ft.smooth = False
        for lp in ft.loops:
            lp[uv_layer].uv = ((u0 + u1) * 0.5, v1 - 0.05 * dv)
        faces.append(ft)

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_bent_pipe(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    bellows_at: list[int] | None = None,
) -> list:
    """Sweeps a clean smooth cylindrical heat-pipe through 3D Godot waypoints, with optional 3D bellows rings!"""
    if len(pts_g) < 2:
        return []
    b_pts = [gvec(*p) for p in pts_g]
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    rings = []
    n_p = len(b_pts)
    prev_x = None
    for idx, p in enumerate(b_pts):
        if idx == 0:
            tang = (b_pts[1] - b_pts[0]).normalized()
        elif idx == n_p - 1:
            tang = (b_pts[-1] - b_pts[-2]).normalized()
        else:
            t1 = (b_pts[idx] - b_pts[idx - 1]).normalized()
            t2 = (b_pts[idx + 1] - b_pts[idx]).normalized()
            tang = (t1 + t2)
            tang = tang.normalized() if tang.length > 1e-5 else t2

        if prev_x is None:
            ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
            x_ax = ref.cross(tang).normalized()
        else:
            # Parallel transport frame to prevent twist!
            x_ax = (prev_x - tang * prev_x.dot(tang))
            if x_ax.length < 1e-5:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((1.0, 0.0, 0.0))
                x_ax = ref.cross(tang).normalized()
            else:
                x_ax.normalize()
        y_ax = tang.cross(x_ax).normalized()
        prev_x = x_ax

        r_here = radius
        ring = []
        for s in range(segs):
            a = (2.0 * math.pi * s) / segs
            ring.append(bm.verts.new(p + (x_ax * math.cos(a) + y_ax * math.sin(a)) * r_here))
        rings.append(ring)

    faces = []
    for k in range(n_p - 1):
        va = k / max(n_p - 1, 1)
        vb = (k + 1) / max(n_p - 1, 1)
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[k][s], rings[k][sn], rings[k + 1][sn], rings[k + 1][s]))
            f.material_index = mat_idx
            f.smooth = True
            ta = s / segs
            tb = (s + 1) / segs
            for lp, uv in zip(f.loops, ((u0 + ta * du, v0 + va * dv), (u0 + tb * du, v0 + va * dv),
                                        (u0 + tb * du, v0 + vb * dv), (u0 + ta * du, v0 + vb * dv))):
                lp[uv_layer].uv = uv
            faces.append(f)

    # Optional 3D corrugated expansion bellows collars at specific segment indices
    if bellows_at:
        for seg_i in bellows_at:
            if 0 <= seg_i < n_p - 1:
                pA = Vector(pts_g[seg_i])
                pB = Vector(pts_g[seg_i + 1])
                for b_step in range(3):
                    t0 = 0.20 + b_step * 0.22
                    t1 = t0 + 0.14
                    c0 = tuple(pA.lerp(pB, t0))
                    c1 = tuple(pA.lerp(pB, t1))
                    add_cyl_between(bm, c0, c1, radius * 1.28, radius * 1.28, max(8, segs), mat_idx, UV_BELLOWS, cap_ends=True)

    return faces


def make_empty(name: str, parent, loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_g: tuple[float, float, float] = (0.0, 0.0, 0.0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = gvec(*loc_g)
    obj.rotation_mode = "YXZ"
    obj.rotation_euler = geuler_yxz(*rot_g)
    return obj


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    # Triangulate any >4-gon end caps so glTF exports 100% clean MikkTSpace tangents for Godot 4.8 normal maps!
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = gvec(*loc_g)
    obj.rotation_mode = "YXZ"
    obj.rotation_euler = geuler_yxz(*rot_g)
    return obj


def clear_scene_objects_only() -> None:
    """Clears all scene objects and orphan meshes while keeping the 7 shared materials & packed textures!"""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)


def measure_scene_metrics(filter_prefix: str = "") -> dict:
    bpy.context.view_layer.update()
    total_tris = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    used_mats = set()
    per_obj = {}

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if filter_prefix and not obj.name.startswith(filter_prefix):
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        total_tris += tris
        per_obj[obj.name] = tris
        # Track ONLY materials actually assigned to at least one face!
        assigned_idx = {p.material_index for p in mesh.polygons}
        for idx in assigned_idx:
            if 0 <= idx < len(mesh.materials) and mesh.materials[idx]:
                used_mats.add(mesh.materials[idx].name)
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

    return {
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "per_object_tris": per_obj,
    }


# ===========================================================================
# ASSET 1: pwr_fsp_01_reactor.glb (NASA 40 kWe FSP Reactor Unit)
# ===========================================================================
def build_reactor_glb(mat_dict: dict) -> dict:
    clear_scene_objects_only()
    mat_keys = ["z93_rad", "titanium", "gold_mli", "gunmetal", "cfrp", "hazard", "led"]
    mat_list = [mat_dict[k] for k in mat_keys]
    m = {k: i for i, k in enumerate(mat_keys)}

    root = make_empty("PWR_FSP_01_Reactor_Root", None, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 1. ReactorVessel_PitAssembly (y = 0.0000 .. 2.02 m, STRICT r_outer <= 1.60 m < 1.66 m!)
    # -----------------------------------------------------------------------
    print("[FSP] Building ReactorVessel_PitAssembly (y_min=0.0000 m, r_outer=1.60 m < 1.66 m pit!)...")
    bm_pit = bmesh.new()

    # Pit liner base floor plate & stepped dark gunmetal outer interface collar (EXACT y_min = 0.0000 m!)
    add_lathe(
        bm_pit, (0.0, 0.0),
        [
            (1.600, 0.000),
            (1.600, 0.140),
            (1.540, 0.240),
            (1.320, 0.240),
            (1.260, 0.100),
            (0.760, 0.100),
        ],
        segs=32, mat_idx=m["gunmetal"], uv_rect=UV_GUN_DUSTY, smooth=False, cap_bottom=True, cap_top=True
    )
    # 12 radial structural stiffening gusset ribs + hex anchor bolt bosses around pit collar
    for i in range(12):
        ang = i * (2.0 * math.pi / 12.0)
        ca, sa = math.cos(ang), math.sin(ang)
        yaw_deg = -math.degrees(ang)
        # Gusset rib tying vessel pedestal to pit liner collar
        add_box(bm_pit, (ca * 1.12, 0.19, sa * 1.12), (0.64, 0.18, 0.065), m["gunmetal"], UV_GUN_DUSTY, bevel=0.008, rot_euler_g=(0.0, yaw_deg, 0.0))
        # Anchor bolt boss on outer lip (r = 1.44 m <= 1.60 m!)
        add_cyl_between(bm_pit, (ca * 1.44, 0.23, sa * 1.44), (ca * 1.44, 0.30, sa * 1.44), 0.042, 0.036, 6, m["titanium"], UV_SS_316L)

    # Compact cylindrical 316L stainless/titanium reactor pressure vessel (y = 0.08 .. 1.46 m, OD 1.38 m)
    add_lathe(
        bm_pit, (0.0, 0.0),
        [
            (0.760, 0.080),
            (0.760, 0.220),
            (0.690, 0.260),
            (0.690, 1.320),
            (0.740, 1.380),
            (0.740, 1.460),
        ],
        segs=28, mat_idx=m["titanium"], uv_rect=UV_SS_316L, smooth=True, cap_bottom=False, cap_top=True
    )
    # Circumferential vessel weld stiffening collars
    for vy in (0.48, 0.86, 1.24):
        add_cyl_between(bm_pit, (0.0, vy - 0.028, 0.0), (0.0, vy + 0.028, 0.0), 0.725, 0.725, 24, m["gunmetal"], UV_GUN_STD, smooth=True)
    # 8 vertical control-drum drive housings & thermal stiffening fins around pressure vessel
    for i in range(8):
        ang = i * (2.0 * math.pi / 8.0) + math.pi / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        yaw_deg = -math.degrees(ang)
        add_cyl_between(bm_pit, (ca * 0.74, 0.22, sa * 0.74), (ca * 0.74, 1.38, sa * 0.74), 0.072, 0.068, 10, m["titanium"], UV_TI_CLEAN)
        add_cyl_between(bm_pit, (ca * 0.74, 1.38, sa * 0.74), (ca * 0.74, 1.50, sa * 0.74), 0.084, 0.078, 8, m["gunmetal"], UV_GUN_STD)
        # Heavy radial mounting cradle lug to pit floor
        add_box(bm_pit, (ca * 0.84, 0.22, sa * 0.84), (0.24, 0.26, 0.10), m["gunmetal"], UV_GUN_DUSTY, bevel=0.012, rot_euler_g=(0.0, yaw_deg, 0.0))

    # Boron-Tungsten (W / B4C) Biological Shadow Shield + Heavy Bolted Transition Flange (y = 1.44 .. 2.02 m)
    add_lathe(
        bm_pit, (0.0, 0.0),
        [
            (0.840, 1.440),
            (0.960, 1.500),
            (0.960, 1.780),
            (0.920, 1.860),
            (0.990, 1.880),
            (0.990, 1.980),
            (0.860, 2.020),
        ],
        segs=28, mat_idx=m["gunmetal"], uv_rect=UV_GUN_STD, smooth=False, cap_bottom=True, cap_top=True
    )
    # Machined titanium upper shield clamping ring & 16 hex flange bolts
    add_cyl_between(bm_pit, (0.0, 1.97, 0.0), (0.0, 2.06, 0.0), 0.88, 0.85, 24, m["titanium"], UV_TI_CLEAN)
    for i in range(16):
        ang = i * (2.0 * math.pi / 16.0)
        ca, sa = math.cos(ang), math.sin(ang)
        add_cyl_between(bm_pit, (ca * 0.92, 1.97, sa * 0.92), (ca * 0.92, 2.05, sa * 0.92), 0.028, 0.024, 6, m["titanium"], UV_SS_316L)

    finalize_mesh_obj("ReactorVessel_PitAssembly", bm_pit, mat_list, root)

    # -----------------------------------------------------------------------
    # 2. GoldMLI_DustThermal_Baffle (y = 1.14 .. 1.90 m, conical quilted gold-Kapton skirt!)
    #    High-density faceted crinkle rings + 3 dark Ti cinch straps + 4 vertical gore seam tabs!
    # -----------------------------------------------------------------------
    print("[FSP] Building GoldMLI_DustThermal_Baffle (high-detail crinkled quilted gold-Kapton skirt)...")
    bm_baf = bmesh.new()
    baf_prof = []
    for ri in range(10):
        t = ri / 9.0
        ry = 1.140 + t * (1.900 - 1.140)
        rr = 1.180 * (1.0 - t) + 0.945 * t
        # Subtle quilted pillow undulation between retention straps
        pillow = 0.008 * math.sin(t * 3.0 * math.pi)
        baf_prof.append((rr + pillow, ry))
    add_lathe(
        bm_baf, (0.0, 0.0), baf_prof,
        segs=32, mat_idx=m["gold_mli"], uv_rect=UV_GOLD_FULL, smooth=False,
        cap_bottom=False, cap_top=False, crinkle_amp=0.013, crinkle_seed=711
    )
    # Inner dark thermal-foil hem backing so skirt looks thick & solid from underneath
    add_lathe(
        bm_baf, (0.0, 0.0),
        [(1.145, 1.140), (1.180, 1.140)],
        segs=32, mat_idx=m["cfrp"], uv_rect=UV_CFRP_STD, smooth=False
    )
    # 3 dark titanium cinch retention straps around gold-MLI dust baffle skirt
    for sy, sr in ((1.20, 1.174), (1.52, 1.078), (1.84, 0.985)):
        add_cyl_between(bm_baf, (0.0, sy - 0.018, 0.0), (0.0, sy + 0.018, 0.0), sr, sr, 32, m["gunmetal"], UV_GUN_STD, cap_ends=False)
    # 4 vertical gore overlap buckle clasps around the baffle skirt
    for bi in range(4):
        bang = bi * (math.pi * 0.5)
        ca, sa = math.cos(bang), math.sin(bang)
        add_cyl_between(bm_baf, (ca * 1.18, 1.18, sa * 1.18), (ca * 0.98, 1.86, sa * 0.98), 0.018, 0.016, 6, m["gunmetal"], UV_GUN_STD)

    finalize_mesh_obj("GoldMLI_DustThermal_Baffle", bm_baf, mat_list, root)

    # -----------------------------------------------------------------------
    # 3. Stirling_Conversion_Mast + FPSE_Convertor_01..04 + HazardPlacards_Mast
    #    - Central tapered anodized titanium mast (y = 2.00 .. 6.18 m)
    #    - Clustered gold-Kapton-MLI-wrapped Free-Piston Stirling Convertors (y = 2.42 .. 3.76 m)
    #    - Corrugated stainless heat-pipe manifolds rising from shield -> Stirling -> umbrella hub!
    #    - 4 diagonal berm-crest guy-struts anchored to exact r = 3.35 m, y = 2.55 m crest pads!
    # -----------------------------------------------------------------------
    print("[FSP] Building Stirling_Conversion_Mast, 4x FPSE Convertors, Heat-Pipe Manifolds & Berm Guy-Struts...")
    bm_mast = bmesh.new()

    # Central tapered bead-blasted titanium conversion mast (y = 2.02 .. 6.18 m)
    add_lathe(
        bm_mast, (0.0, 0.0),
        [
            (0.460, 2.020),
            (0.360, 2.220),
            (0.330, 3.850),
            (0.300, 4.900),
            (0.280, 5.980),
            (0.380, 6.180),
        ],
        segs=24, mat_idx=m["titanium"], uv_rect=UV_TI_MAST, smooth=True, cap_bottom=True, cap_top=True
    )
    # Machined structural stiffener collar rings along central mast
    for ry, rr, rh in (
        (2.26, 0.42, 0.09),
        (3.86, 0.42, 0.11),
        (4.55, 0.37, 0.08),
        (4.95, 0.44, 0.14),   # Umbrella underside truss brace collar!
        (5.25, 0.46, 0.14),   # Berm guy-strut clevis collar!
        (5.88, 0.36, 0.09),
    ):
        add_cyl_between(bm_mast, (0.0, ry - rh * 0.5, 0.0), (0.0, ry + rh * 0.5, 0.0), rr, rr, 24, m["gunmetal"], UV_GUN_STD, smooth=True)

    # Lower Stirling support manifold deck ring (y = 2.38 m) & upper collector manifold ring (y = 3.78 m)
    add_cyl_between(bm_mast, (0.0, 2.34, 0.0), (0.0, 2.44, 0.0), 0.78, 0.78, 24, m["gunmetal"], UV_GUN_STD, smooth=True)
    add_cyl_between(bm_mast, (0.0, 3.74, 0.0), (0.0, 3.86, 0.0), 0.74, 0.74, 24, m["gunmetal"], UV_GUN_STD, smooth=True)

    # 4 Auxiliary Gold-MLI Regenerator / Heat-Exchanger Pods at 0, 90, 180, 270 deg (completes lush Stage 2 cluster!)
    for i in range(4):
        ang = i * (math.pi * 0.5)
        ca, sa = math.cos(ang), math.sin(ang)
        px, pz = ca * 0.54, sa * 0.54
        # Faceted crinkled gold-Kapton MLI cylinder
        add_lathe(
            bm_mast, (px, pz),
            [
                (0.148, 2.54),
                (0.162, 2.74),
                (0.158, 3.06),
                (0.164, 3.38),
                (0.148, 3.60),
            ],
            segs=12, mat_idx=m["gold_mli"], uv_rect=UV_GOLD_CLEAN, smooth=False,
            cap_bottom=True, cap_top=True, crinkle_amp=0.008, crinkle_seed=820 + i
        )
        # Machined Ti caps & cinch band
        add_cyl_between(bm_mast, (px, 2.44, pz), (px, 2.55, pz), 0.165, 0.165, 12, m["titanium"], UV_TI_CLEAN)
        add_cyl_between(bm_mast, (px, 3.59, pz), (px, 3.72, pz), 0.165, 0.165, 12, m["titanium"], UV_TI_CLEAN)
        add_cyl_between(bm_mast, (px, 3.04, pz), (px, 3.09, pz), 0.169, 0.169, 12, m["gunmetal"], UV_GUN_STD)
        # Lower S-curved stainless heat-pipe feed from shadow shield head into regenerator pod
        add_bent_pipe(
            bm_mast,
            [
                (ca * 0.62, 1.98, sa * 0.62),
                (ca * 0.76, 2.12, sa * 0.76),
                (ca * 0.74, 2.34, sa * 0.74),
                (ca * 0.56, 2.48, sa * 0.56),
            ],
            radius=0.044, segs=10, mat_idx=m["titanium"], uv_rect=UV_SS_316L, bellows_at=[1]
        )
        # Primary vertical corrugated stainless heat-pipe riser trunk ascending mast to umbrella hub (y=3.70..6.12)
        add_bent_pipe(
            bm_mast,
            [
                (ca * 0.54, 3.70, sa * 0.54),
                (ca * 0.45, 3.92, sa * 0.45),
                (ca * 0.37, 4.18, sa * 0.37),
                (ca * 0.37, 5.72, sa * 0.37),
                (ca * 0.48, 6.08, sa * 0.48),
            ],
            radius=0.056, segs=10, mat_idx=m["titanium"], uv_rect=UV_SS_316L, bellows_at=[2]
        )
        # Dedicated 3D corrugated expansion bellows sleeve mid-riser
        for by in (4.35, 5.50):
            add_cyl_between(bm_mast, (ca * 0.37, by - 0.11, sa * 0.37), (ca * 0.37, by + 0.11, sa * 0.37), 0.072, 0.072, 12, m["titanium"], UV_BELLOWS)
        # Machined riser clamp brackets tying risers to central mast
        for cy in (4.55, 5.25, 5.88):
            add_box(bm_mast, (ca * 0.35, cy, sa * 0.35), (0.16, 0.07, 0.16), m["gunmetal"], UV_GUN_STD, bevel=0.008, rot_euler_g=(0.0, -math.degrees(ang), 0.0))

    # 4 Diagonal Anodized Titanium Berm-Crest Guy-Struts + Heavy Anchor Pads @ EXACT r = 3.35 m, y = 2.55 m!
    guy_pad_coords = []
    for gi in range(4):
        gang = gi * (math.pi * 0.5) + math.pi * 0.25
        ca, sa = math.cos(gang), math.sin(gang)
        yaw_deg = -math.degrees(gang)
        p_top = (ca * 0.460, 5.250, sa * 0.460)
        p_berm = (ca * 3.350, 2.550, sa * 3.350)
        guy_pad_coords.append([round(p_berm[0], 4), round(p_berm[1], 4), round(p_berm[2], 4)])

        # Top clevis lug on mast collar
        add_box(bm_mast, (ca * 0.47, 5.25, sa * 0.47), (0.18, 0.14, 0.12), m["gunmetal"], UV_GUN_STD, bevel=0.010, rot_euler_g=(0.0, yaw_deg, 0.0))
        # Main tapered titanium tubular guy-strut
        add_cyl_between(bm_mast, p_top, p_berm, 0.052, 0.058, 12, m["titanium"], UV_TI_CLEAN)
        # Mid-span machined stainless turnbuckle tensioner barrel
        v_top = Vector(p_top)
        v_berm = Vector(p_berm)
        tb_a = tuple(v_top.lerp(v_berm, 0.44))
        tb_b = tuple(v_top.lerp(v_berm, 0.56))
        add_cyl_between(bm_mast, tb_a, tb_b, 0.074, 0.074, 8, m["titanium"], UV_SS_316L)
        # Bottom clevis bracket on berm crest pad
        add_box(bm_mast, (ca * 3.32, 2.63, sa * 3.32), (0.20, 0.16, 0.16), m["gunmetal"], UV_GUN_STD, bevel=0.012, rot_euler_g=(0.0, yaw_deg, 0.0))
        # Heavy beveled dark gunmetal/dusty crest anchor pad centered at r = 3.35 m, y = 2.55 m!
        add_box(bm_mast, (ca * 3.35, 2.49, sa * 3.35), (0.52, 0.22, 0.52), m["gunmetal"], UV_GUN_DUSTY, bevel=0.022, rot_euler_g=(0.0, yaw_deg, 0.0))
        # 4 corner anchor bolts on berm crest pad
        for ox in (-0.18, +0.18):
            for oz in (-0.18, +0.18):
                bx = ca * 3.35 + ca * ox - sa * oz
                bz = sa * 3.35 + sa * ox + ca * oz
                add_cyl_between(bm_mast, (bx, 2.59, bz), (bx, 2.64, bz), 0.024, 0.020, 6, m["titanium"], UV_SS_316L)

    mast_obj = finalize_mesh_obj("Stirling_Conversion_Mast", bm_mast, mat_list, root)

    # 4 Opposing Primary Free-Piston Stirling Power Convertor Modules (FPSE_Convertor_01..04)
    # Clustered around mast @ 45, 135, 225, 315 deg, r = 0.62 m, y = 2.44 .. 3.78 m — wrapped in crinkled Gold-Kapton MLI!
    for si in range(4):
        sang = si * (math.pi * 0.5) + math.pi * 0.25
        ca, sa = math.cos(sang), math.sin(sang)
        cx, cz = ca * 0.640, sa * 0.640
        bm_fpse = bmesh.new()

        # Lower hot-end brushed titanium flange & bolted heater head (local y = 0.00 .. 0.18 -> world y = 2.42 .. 2.60)
        add_lathe(
            bm_fpse, (0.0, 0.0),
            [(0.205, 0.00), (0.242, 0.04), (0.242, 0.14), (0.220, 0.18)],
            segs=16, mat_idx=m["titanium"], uv_rect=UV_TI_CLEAN, smooth=True, cap_bottom=True, cap_top=True
        )
        # Main Crinkled Quilted Gold-Kapton MLI Thermal Blanket Cylinder (local y = 0.16 .. 1.14, 16-seg faceted foil!)
        add_lathe(
            bm_fpse, (0.0, 0.0),
            [
                (0.224, 0.16),
                (0.246, 0.26),
                (0.238, 0.42),
                (0.248, 0.56),
                (0.234, 0.68),
                (0.248, 0.84),
                (0.240, 1.00),
                (0.222, 1.14),
            ],
            segs=16, mat_idx=m["gold_mli"], uv_rect=UV_GOLD_FULL, smooth=False,
            cap_bottom=False, cap_top=False, crinkle_amp=0.013, crinkle_seed=910 + si * 17
        )
        # 3 dark titanium cinch retention straps with tension clasp blocks around MLI blanket
        for cy_s in (0.30, 0.65, 1.00):
            add_cyl_between(bm_fpse, (0.0, cy_s - 0.020, 0.0), (0.0, cy_s + 0.020, 0.0), 0.252, 0.252, 16, m["gunmetal"], UV_GUN_STD, cap_ends=False)
            add_box(bm_fpse, (ca * 0.255, cy_s, sa * 0.255), (0.045, 0.055, 0.075), m["titanium"], UV_SS_316L, bevel=0.005, rot_euler_g=(0.0, -math.degrees(sang), 0.0))

        # Upper cold-end linear alternator dome & radial fin collar (local y = 1.13 .. 1.38 -> world y = 3.55 .. 3.80)
        add_lathe(
            bm_fpse, (0.0, 0.0),
            [(0.238, 1.13), (0.252, 1.16), (0.236, 1.19), (0.252, 1.22), (0.236, 1.25), (0.248, 1.29), (0.210, 1.34), (0.145, 1.38)],
            segs=16, mat_idx=m["titanium"], uv_rect=UV_TI_CLEAN, smooth=True, cap_bottom=True, cap_top=True
        )
        # 6 perimeter alternator head bolts
        for bi in range(6):
            ba = bi * (2.0 * math.pi / 6.0)
            add_cyl_between(bm_fpse, (math.cos(ba) * 0.19, 1.30, math.sin(ba) * 0.19), (math.cos(ba) * 0.19, 1.36, math.sin(ba) * 0.19), 0.016, 0.014, 6, m["gunmetal"], UV_GUN_STD)

        # Curved corrugated stainless hot-end supply pipe (from shield flange into Stirling base!)
        add_bent_pipe(
            bm_fpse,
            [
                (-ca * 0.14, -0.44, -sa * 0.14),
                (+ca * 0.08, -0.30, +sa * 0.08),
                (+ca * 0.12, -0.10, +sa * 0.12),
                (0.0, 0.04, 0.0),
            ],
            radius=0.046, segs=10, mat_idx=m["titanium"], uv_rect=UV_SS_316L, bellows_at=[1]
        )
        # Curved stainless cold-end discharge elbow (from Stirling top into central mast collector ring!)
        add_bent_pipe(
            bm_fpse,
            [
                (0.0, 1.36, 0.0),
                (-ca * 0.04, 1.50, -sa * 0.04),
                (-ca * 0.24, 1.56, -sa * 0.24),
                (-ca * 0.42, 1.48, -sa * 0.42),
            ],
            radius=0.048, segs=10, mat_idx=m["titanium"], uv_rect=UV_SS_316L, bellows_at=[1]
        )

        finalize_mesh_obj(f"FPSE_Convertor_{si + 1:02d}", bm_fpse, mat_list, mast_obj, (cx, 2.420, cz))

    # HazardPlacards_Mast (4 crisp safety-ochre trefoil radiation hazard placards mounted cleanly at y = 4.24 m, zero riser clip!)
    bm_pl = bmesh.new()
    pw_h, ph_h = 0.165, 0.115  # 0.33 m W x 0.23 m H (aspect 1.435 matches generate_stencils.ps1 scaleX=0.69, clears risers cleanly!)
    py_c = 4.24
    r_pl = 0.385
    for pi in range(4):
        ang = pi * (math.pi * 0.5) + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        rx, rz = sa, -ca
        cx, cz = ca * r_pl, sa * r_pl
        # Thin dark gunmetal backing bracket + standoff seated cleanly between vertical risers
        add_box(bm_pl, (ca * (r_pl - 0.022), py_c, sa * (r_pl - 0.022)), (0.030, ph_h * 2.08, pw_h * 2.08), m["gunmetal"], UV_GUN_STD, bevel=0.004, rot_euler_g=(0.0, -math.degrees(ang), 0.0))
        add_cyl_between(bm_pl, (ca * 0.29, py_c, sa * 0.29), (ca * (r_pl - 0.022), py_c, sa * (r_pl - 0.022)), 0.024, 0.024, 8, m["gunmetal"], UV_GUN_STD)
        # Exact outward-facing UV quad for crisp CAUTION — RADIATION trefoil placard!
        bl = (cx - rx * pw_h, py_c - ph_h, cz - rz * pw_h)
        br = (cx + rx * pw_h, py_c - ph_h, cz + rz * pw_h)
        tr = (cx + rx * pw_h, py_c + ph_h, cz + rz * pw_h)
        tl = (cx - rx * pw_h, py_c + ph_h, cz - rz * pw_h)
        add_uv_quad(bm_pl, bl, br, tr, tl, m["hazard"], UV_HAZ_PLACARD)

    finalize_mesh_obj("HazardPlacards_Mast", bm_pl, mat_list, mast_obj)

    # -----------------------------------------------------------------------
    # 4. RadiatorUmbrella_Hub (Pivot: 0.000, 6.180, 0.000)
    #    + 16 Deployable Z-93 Radiator Petals (RadiatorPetal_01..16, OD 7.5000 m, 15 deg cant, y_max = 7.1000 m!)
    #    + Triangulated Titanium Underside Space-Truss Spars
    #    + StatusBeacon_Top (Warm amber aviation obstruction beacon @ y = 6.95 m — ZERO nuclear green glow!)
    # -----------------------------------------------------------------------
    print("[FSP] Building RadiatorUmbrella_Hub, Triangulated Titanium Truss, 16x Z-93 Petals (OD 7.50 m) & StatusBeacon_Top...")
    HUB_Y = 6.180
    bm_hub = bmesh.new()

    # Central machined titanium liquid-metal coolant manifold drum (local y = -0.20 .. +0.26 -> world y = 5.98 .. 6.44)
    add_lathe(
        bm_hub, (0.0, 0.0),
        [
            (0.460, -0.220),
            (0.680, -0.140),
            (0.680, +0.220),
            (0.640, +0.260),
        ],
        segs=32, mat_idx=m["titanium"], uv_rect=UV_TI_CLEAN, smooth=True, cap_bottom=True, cap_top=True
    )
    # Dark gunmetal rotary hinge ring belt around hub perimeter
    add_cyl_between(bm_hub, (0.0, 0.03, 0.0), (0.0, 0.13, 0.0), 0.705, 0.705, 32, m["gunmetal"], UV_GUN_STD)
    # Matte-white Z-93 conical/domed apex fairing cap (local y = +0.25 .. +0.58 -> world y = 6.43 .. 6.76)
    add_lathe(
        bm_hub, (0.0, 0.0),
        [
            (0.650, +0.250),
            (0.560, +0.420),
            (0.360, +0.540),
            (0.160, +0.580),
        ],
        segs=24, mat_idx=m["z93_rad"], uv_rect=UV_Z93_CLEAN, smooth=True, cap_bottom=False, cap_top=True
    )

    # 16 radial rotary hinge clevises + stainless coolant feeder elbows + 8 heavy triangulated titanium underside truss bays!
    R_IN = 0.680
    R_OUT = 3.750
    CANT_RAD = math.radians(15.0)
    TAN_CANT = math.tan(CANT_RAD)
    HINGE_LOCAL_Y = 0.080  # world y = 6.260 m

    for pi in range(16):
        ang = pi * (2.0 * math.pi / 16.0)
        ca, sa = math.cos(ang), math.sin(ang)
        yaw_deg = -math.degrees(ang)
        # Hinge clevis ear on hub perimeter
        add_box(bm_hub, (ca * 0.69, HINGE_LOCAL_Y, sa * 0.69), (0.12, 0.09, 0.09), m["gunmetal"], UV_GUN_STD, bevel=0.008, rot_euler_g=(0.0, yaw_deg, 0.0))
        # Coolant distribution feeder pipe stub into petal root
        add_cyl_between(bm_hub, (ca * 0.56, -0.02, sa * 0.56), (ca * 0.76, HINGE_LOCAL_Y - 0.02, sa * 0.76), 0.028, 0.026, 8, m["titanium"], UV_SS_316L)

        # Triangulated lightweight titanium underside space-truss frames (matching Stage 2 Side Elevation!)
        if pi % 2 == 0:
            # Mast collar anchor at world y = 4.95 -> hub local y = 4.95 - 6.18 = -1.230 m!
            p_mast = (ca * 0.44, -1.230, sa * 0.44)
            # Mid-span truss node beneath petal at r = 1.85 m
            y_mid_panel = HINGE_LOCAL_Y + (1.85 - R_IN) * TAN_CANT - 0.04
            p_mid_top = (ca * 1.85, y_mid_panel, sa * 1.85)
            p_mid_bot = (ca * 1.68, -0.32, sa * 1.68)
            # Outer-span truss node beneath petal at r = 3.38 m
            y_out_panel = HINGE_LOCAL_Y + (3.38 - R_IN) * TAN_CANT - 0.04
            p_out_top = (ca * 3.38, y_out_panel, sa * 3.38)
            p_hub_bot = (ca * 0.62, -0.18, sa * 0.62)

            # Lower main tension chord (mast collar -> mid lower node -> outer petal rim!)
            add_cyl_between(bm_hub, p_mast, p_mid_bot, 0.032, 0.030, 8, m["titanium"], UV_TI_CLEAN)
            add_cyl_between(bm_hub, p_mid_bot, p_out_top, 0.028, 0.024, 8, m["titanium"], UV_TI_CLEAN)
            # Triangulated V-web diagonal struts connecting lower chord to hub & mid-petal!
            add_cyl_between(bm_hub, p_hub_bot, p_mid_bot, 0.022, 0.022, 8, m["titanium"], UV_TI_CLEAN)
            add_cyl_between(bm_hub, p_mid_bot, p_mid_top, 0.024, 0.024, 8, m["titanium"], UV_TI_CLEAN)
            add_cyl_between(bm_hub, p_mast, p_mid_top, 0.024, 0.022, 8, m["titanium"], UV_TI_CLEAN)
            # Small machined clevis node spheres/collars at truss joints
            add_cyl_between(bm_hub, (ca * 1.68, -0.36, sa * 1.68), (ca * 1.68, -0.28, sa * 1.68), 0.048, 0.048, 8, m["gunmetal"], UV_GUN_STD)

            # Concentric circumferential ring tie-rod connecting adjacent lower truss nodes (r = 1.68 m)
            ang_next = ((pi + 2) % 16) * (2.0 * math.pi / 16.0)
            p_next_bot = (math.cos(ang_next) * 1.68, -0.32, math.sin(ang_next) * 1.68)
            add_cyl_between(bm_hub, p_mid_bot, p_next_bot, 0.020, 0.020, 8, m["titanium"], UV_TI_CLEAN)
        else:
            # Secondary alternating radial diagonal brace to mid-panel for rock-solid 16-petal symmetry
            p_mast = (ca * 0.44, -1.230, sa * 0.44)
            y_mid2 = HINGE_LOCAL_Y + (2.25 - R_IN) * TAN_CANT - 0.04
            p_mid2 = (ca * 2.25, y_mid2, sa * 2.25)
            add_cyl_between(bm_hub, p_mast, p_mid2, 0.022, 0.020, 8, m["titanium"], UV_TI_CLEAN)

    hub_obj = finalize_mesh_obj("RadiatorUmbrella_Hub", bm_hub, mat_list, root, (0.0, HUB_Y, 0.0))

    # StatusBeacon_Top (Pivot: world 0.000, 6.950, 0.000 -> local 0.000, +0.770, 0.000 on hub!)
    # Subtle warm-amber aviation obstruction strobe — ZERO green nuclear glow!
    bm_bcn = bmesh.new()
    # Slender titanium mounting mast rising from apex dome (local y = -0.20 .. 0.00 -> world y = 6.75 .. 6.95)
    add_cyl_between(bm_bcn, (0.0, -0.200, 0.0), (0.0, -0.015, 0.0), 0.048, 0.036, 12, m["titanium"], UV_TI_CLEAN)
    add_cyl_between(bm_bcn, (0.0, -0.020, 0.0), (0.0, +0.015, 0.0), 0.068, 0.068, 12, m["gunmetal"], UV_GUN_STD)
    # Warm-amber aviation beacon lens (local y = +0.015 .. +0.105 -> world y = 6.965 .. 7.055 <= 7.1000 m!)
    add_cyl_between(bm_bcn, (0.0, +0.015, 0.0), (0.0, +0.100, 0.0), 0.054, 0.046, 14, m["led"], UV_LED_AMBER)
    # Protective dark top cap over beacon lens
    add_cyl_between(bm_bcn, (0.0, +0.098, 0.0), (0.0, +0.118, 0.0), 0.058, 0.034, 12, m["gunmetal"], UV_GUN_STD)
    finalize_mesh_obj("StatusBeacon_Top", bm_bcn, mat_list, hub_obj, (0.0, 0.770, 0.0))

    # 16 Articulated Deployable Z-93 Thermal-Control Radiator Petals (RadiatorPetal_01 .. RadiatorPetal_16)
    # Each petal pivots cleanly at inner hinge (r = 0.680 m, y_world = 6.260 m), local +X outward, local Z tangent hinge!
    HALF_ANG = math.pi / 16.0  # 11.25 deg
    GAP_Z = 0.010              # 20 mm crisp physical thermal expansion gap between adjacent petals!
    PANEL_HALF_T = 0.0174      # Top rim @ r=3.750 m -> world y = 6.260 + 3.070*tan(15 deg) + 0.0174 = 7.1000 m EXACT!

    for pi in range(16):
        ang = pi * (2.0 * math.pi / 16.0)
        ca, sa = math.cos(ang), math.sin(ang)
        yaw_deg = -math.degrees(ang)
        bm_p = bmesh.new()

        # Build 2-strip circular-arc trapezoidal petal panel (local x = 0 at r=0.68 -> x = 3.07 at r=3.75!)
        # 3 angular samples across petal width: -half_ang (left edge), 0 (center), +half_ang (right edge)
        # 4 radial stations: r = 0.680, 1.750, 2.820, 3.750 m
        r_stations = [R_IN, 1.750, 2.820, R_OUT]
        ang_fracs = [-1.0, 0.0, +1.0]
        u0_p, v0_p, u1_p, v1_p = UV_Z93_PETAL
        uv_layer = bm_p.loops.layers.uv.verify()

        top_grid = []
        bot_grid = []
        for ri, r_val in enumerate(r_stations):
            row_t = []
            row_b = []
            for af in ang_fracs:
                a_loc = af * HALF_ANG
                # Exact circular arc position in petal local space (origin at r = R_IN along +X)
                lx = r_val * math.cos(a_loc) - R_IN
                lz = r_val * math.sin(a_loc)
                if af < 0:
                    lz += GAP_Z
                elif af > 0:
                    lz -= GAP_Z
                ly_mid = (r_val - R_IN) * TAN_CANT
                row_t.append(bm_p.verts.new(gvec(lx, ly_mid + PANEL_HALF_T, lz)))
                row_b.append(bm_p.verts.new(gvec(lx, ly_mid - PANEL_HALF_T, lz)))
            top_grid.append(row_t)
            bot_grid.append(row_b)

        # Top & Bottom Z-93 ribbed thermal radiator faces with exact radial UV mapping!
        for ri in range(len(r_stations) - 1):
            va = v0_p + ((r_stations[ri] - R_IN) / (R_OUT - R_IN)) * (v1_p - v0_p)
            vb = v0_p + ((r_stations[ri + 1] - R_IN) / (R_OUT - R_IN)) * (v1_p - v0_p)
            for ci in range(2):
                ua = u0_p + (ci * 0.5) * (u1_p - u0_p)
                ub = u0_p + ((ci + 1) * 0.5) * (u1_p - u0_p)
                # Top face (+Y normal): in Godot (+X outward, +Z right), (t[ri][ci], t[ri][ci+1], t[ri+1][ci+1], t[ri+1][ci])
                # Wait: (t[ri][ci+1] - t[ri][ci]) = +Z; (t[ri+1][ci] - t[ri][ci]) = +X; (+Z) x (+X) = +Y (UP)!
                ft = bm_p.faces.new((top_grid[ri][ci], top_grid[ri][ci + 1], top_grid[ri + 1][ci + 1], top_grid[ri + 1][ci]))
                ft.material_index = m["z93_rad"]
                ft.smooth = False
                for lp, uv in zip(ft.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
                    lp[uv_layer].uv = uv
                # Bottom face (-Y normal): reversed winding
                fb = bm_p.faces.new((bot_grid[ri][ci], bot_grid[ri + 1][ci], bot_grid[ri + 1][ci + 1], bot_grid[ri][ci + 1]))
                fb.material_index = m["z93_rad"]
                fb.smooth = False
                for lp, uv in zip(fb.loops, ((ua, va), (ua, vb), (ub, vb), (ub, va))):
                    lp[uv_layer].uv = uv

        # Side closure walls around petal perimeter (clean closed manifold solid!)
        for ri in range(len(r_stations) - 1):
            # Left edge (ci=0, -Z facing)
            fl = bm_p.faces.new((bot_grid[ri][0], top_grid[ri][0], top_grid[ri + 1][0], bot_grid[ri + 1][0]))
            fl.material_index = m["cfrp"]
            for lp in fl.loops:
                lp[uv_layer].uv = (0.5, 0.5)
            # Right edge (ci=2, +Z facing)
            fr = bm_p.faces.new((bot_grid[ri][2], bot_grid[ri + 1][2], top_grid[ri + 1][2], top_grid[ri][2]))
            fr.material_index = m["cfrp"]
            for lp in fr.loops:
                lp[uv_layer].uv = (0.5, 0.5)
        for ci in range(2):
            # Outer rim edge (ri=3, +X facing)
            fo = bm_p.faces.new((bot_grid[3][ci], bot_grid[3][ci + 1], top_grid[3][ci + 1], top_grid[3][ci]))
            fo.material_index = m["titanium"]
            for lp in fo.loops:
                lp[uv_layer].uv = (0.25, 0.5)
            # Inner root edge (ri=0, -X facing)
            fi = bm_p.faces.new((bot_grid[0][ci], top_grid[0][ci], top_grid[0][ci + 1], bot_grid[0][ci + 1]))
            fi.material_index = m["gunmetal"]
            for lp in fi.loops:
                lp[uv_layer].uv = (0.25, 0.25)

        bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))

        # 2 Dark Matte CFRP Radial Edge Truss Spars framing both sides of the petal (tucked strictly inside R_OUT=3.750 m!)
        for af in (-1.0, +1.0):
            a_loc = af * HALF_ANG
            r_sp_out = R_OUT - 0.024
            p_in = (R_IN * math.cos(a_loc) - R_IN, -0.008, R_IN * math.sin(a_loc) - af * (GAP_Z + 0.014))
            p_out = (r_sp_out * math.cos(a_loc) - R_IN, (r_sp_out - R_IN) * TAN_CANT - 0.008, r_sp_out * math.sin(a_loc) - af * (GAP_Z + 0.014))
            add_cyl_between(bm_p, p_in, p_out, 0.020, 0.018, 6, m["cfrp"], UV_CFRP_STD)

        # Central raised titanium radial heat-pipe spine rib (both top & bottom profile, strictly inside y_max=7.100 m!)
        add_cyl_between(bm_p, (0.02, +0.018, 0.0), (R_OUT - R_IN - 0.05, (R_OUT - R_IN - 0.05) * TAN_CANT + 0.014, 0.0), 0.014, 0.012, 6, m["titanium"], UV_SS_316L)
        add_cyl_between(bm_p, (0.04, -0.026, 0.0), (R_OUT - R_IN - 0.05, (R_OUT - R_IN - 0.05) * TAN_CANT - 0.026, 0.0), 0.020, 0.016, 6, m["titanium"], UV_TI_CLEAN)

        # 2 Transverse Raised Heat-Pipe Header Bars (r = 1.75 m and r = 2.82 m) + Outer Perimeter Rim Chord (r = 3.70 m)!
        for r_hdr, rad_bar, mat_bar, uv_bar in (
            (1.750, 0.016, m["titanium"], UV_SS_316L),
            (2.820, 0.015, m["titanium"], UV_SS_316L),
            (3.700, 0.020, m["gunmetal"], UV_GUN_STD),
        ):
            ly_h = (r_hdr - R_IN) * TAN_CANT - 0.006
            hx = r_hdr * math.cos(HALF_ANG) - R_IN
            hz = r_hdr * math.sin(HALF_ANG) - GAP_Z - 0.008
            add_cyl_between(bm_p, (hx, ly_h, -hz), (r_hdr - R_IN, ly_h, 0.0), rad_bar, rad_bar, 6, mat_bar, uv_bar)
            add_cyl_between(bm_p, (r_hdr - R_IN, ly_h, 0.0), (hx, ly_h, +hz), rad_bar, rad_bar, 6, mat_bar, uv_bar)

        finalize_mesh_obj(
            f"RadiatorPetal_{pi + 1:02d}",
            bm_p, mat_list, hub_obj,
            (ca * R_IN, HINGE_LOCAL_Y, sa * R_IN),
            (0.0, yaw_deg, 0.0),
        )

    # Verify exact metrics & pit clearance (r_outer <= 1.62 m for y < 2.25 m!)
    metrics = measure_scene_metrics()
    max_pit_r = 0.0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            if gy < 2.25:
                max_pit_r = max(max_pit_r, math.hypot(gx, gz))

    metrics["pit_assembly_max_radius_m"] = round(max_pit_r, 4)
    metrics["berm_inner_toe_m"] = 1.660
    metrics["pit_clearance_gap_mm"] = round((1.660 - max_pit_r) * 1000.0, 1)
    metrics["guy_strut_crest_pads_godot"] = guy_pad_coords
    metrics["umbrella_hub_pivot_godot"] = [0.0, HUB_Y, 0.0]
    metrics["status_beacon_pivot_godot"] = [0.0, 6.950, 0.0]
    metrics["petal_count"] = 16
    metrics["petal_cant_deg"] = 15.0
    metrics["petal_stow_rot_z_deg"] = -75.0

    print("=" * 78)
    print(f"[PWR-FSP-01 REACTOR] TOTAL TRIS     : {metrics['total_tris']:,} (budget <= 28,000)")
    print(f"[PWR-FSP-01 REACTOR] MATERIALS      : {metrics['material_count']} (budget <= 7): {metrics['materials']}")
    print(f"[PWR-FSP-01 REACTOR] BOUNDS (Godot) : min={metrics['bounds_godot']['min']} max={metrics['bounds_godot']['max']} size={metrics['bounds_godot']['size']}")
    print(f"[PWR-FSP-01 REACTOR] PIT MAX RADIUS : {max_pit_r:.4f} m (limit <= 1.620 m, berm toe 1.660 m -> gap +{metrics['pit_clearance_gap_mm']} mm)")
    print("=" * 78)

    bpy.ops.export_scene.gltf(
        filepath=OUT_REACTOR_GLB,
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
    metrics["glb_path"] = OUT_REACTOR_GLB
    metrics["glb_size_mb"] = round(os.path.getsize(OUT_REACTOR_GLB) / (1024 * 1024), 2)
    print(f"[PWR-FSP-01 REACTOR] Exported GLB -> {OUT_REACTOR_GLB} ({metrics['glb_size_mb']} MB)")
    return metrics


# ===========================================================================
# ASSET 2: pwr_pmad_01.glb (500 V DC Paschen-Safe 1 bar N2 Transformer/Rectifier Skid)
# Exact target overall bounds: 2.400 m (X) x 1.540 m (Y) x 1.650 m (Z), y_min = 0.0000 m!
# ===========================================================================
def build_pmad_glb(mat_dict: dict) -> dict:
    clear_scene_objects_only()
    mat_keys = ["z93_rad", "titanium", "gold_mli", "gunmetal", "cfrp", "hazard", "led"]
    mat_list = [mat_dict[k] for k in mat_keys]
    m = {k: i for i, k in enumerate(mat_keys)}

    root = make_empty("PWR_PMAD_01_Skid_Root", None, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 1. GroundPlinth_Skirt (EXACT footprint 2.400 x 1.650 m, y = 0.0000 .. 0.145 m!)
    # -----------------------------------------------------------------------
    print("[PMAD] Building GroundPlinth_Skirt (2.400 x 1.650 m, y_min = 0.0000 m exact)...")
    bm_pl = bmesh.new()

    # Main heavy steel skid base deck (y = 0.000 .. 0.140 m, exact X in [-1.200, +1.200], Z in [-0.825, +0.825])
    # Perimeter longitudinal I-beam skids (outer face +-0.823 so stripe quads sit flush at exact +-0.825!)
    add_box(bm_pl, (0.0, 0.070, +0.753), (2.400, 0.140, 0.140), m["gunmetal"], UV_GUN_DUSTY, bevel=0.012)
    add_box(bm_pl, (0.0, 0.070, -0.753), (2.400, 0.140, 0.140), m["gunmetal"], UV_GUN_DUSTY, bevel=0.012)
    add_box(bm_pl, (+1.130, 0.070, 0.0), (0.140, 0.140, 1.380), m["gunmetal"], UV_GUN_DUSTY, bevel=0.012)
    add_box(bm_pl, (-1.130, 0.070, 0.0), (0.140, 0.140, 1.380), m["gunmetal"], UV_GUN_DUSTY, bevel=0.012)
    # Recessed structural belly deck plate + 3 cross-members (leaves authentic forklift/tie-down pockets along base!)
    add_box(bm_pl, (0.0, 0.112, 0.0), (2.220, 0.064, 1.480), m["gunmetal"], UV_GUN_DUSTY, bevel=0.006)
    for cx in (-0.52, 0.0, +0.52):
        add_box(bm_pl, (cx, 0.050, 0.0), (0.110, 0.100, 1.540), m["gunmetal"], UV_GUN_DUSTY, bevel=0.008)
    # 6 heavy leveling/tie-down corner & mid anchor bolt flanges flush at y = 0.000 m
    for fx in (-1.08, 0.0, +1.08):
        for fz in (-0.755, +0.755):
            add_cyl_between(bm_pl, (fx, 0.138, fz), (fx, 0.172, fz), 0.026, 0.022, 6, m["titanium"], UV_SS_316L)
    # Subtle safety-ochre hazard trim strips along base rail corners (exact Z = +-0.8250 m!)
    for fz in (-0.825, +0.825):
        sign_z = 1.0 if fz > 0 else -1.0
        for fx in (-0.88, +0.88):
            if sign_z > 0:
                add_uv_quad(bm_pl, (fx - 0.22, 0.035, +0.825), (fx + 0.22, 0.035, +0.825), (fx + 0.22, 0.105, +0.825), (fx - 0.22, 0.105, +0.825), m["hazard"], UV_HAZ_STRIPE)
            else:
                add_uv_quad(bm_pl, (fx + 0.22, 0.035, -0.825), (fx - 0.22, 0.035, -0.825), (fx - 0.22, 0.105, -0.825), (fx + 0.22, 0.105, -0.825), m["hazard"], UV_HAZ_STRIPE)

    finalize_mesh_obj("GroundPlinth_Skirt", bm_pl, mat_list, root)

    # -----------------------------------------------------------------------
    # 2. Pressurized_N2_Cabinet (Sealed Dark Gunmetal 1-bar N2 Enclosure, y = 0.140 .. 1.540 m!)
    #    - 4x Brushed Aluminum External Cooling Fin Banks (left & right bays on +Z and -Z faces!)
    #    - Razor-sharp 4K vector stencils on +Z/-Z ("500V DC · PWR-FSP-01 // 40 kWe" + Trefoil + HV!)
    #      and on -X West reactor face ("1 BAR N2 // PASCHEN-SAFE") above twin bolted SS cable glands!
    #    - Bolted top pressure lid + 4 forged lifting lugs reaching exact y_max = 1.5400 m!
    # -----------------------------------------------------------------------
    print("[PMAD] Building Pressurized_N2_Cabinet (sealed dark gunmetal + Al cooling fins + 4K stencils + lifting lugs)...")
    bm_cab = bmesh.new()

    # Main hermetically sealed dark gunmetal pressure hull (2.14 x 1.24 x 1.44 m, y = 0.14 .. 1.38 m)
    add_box(bm_cab, (0.0, 0.760, 0.0), (2.140, 1.240, 1.440), m["gunmetal"], UV_GUN_STD, bevel=0.028)

    # Heavy corner structural reinforcement posts & perimeter NEMA pressure gasket flange frames
    for sx in (-1.055, +1.055):
        for sz in (-0.705, +0.705):
            add_box(bm_cab, (sx, 0.760, sz), (0.095, 1.240, 0.095), m["gunmetal"], UV_GUN_STD, bevel=0.012)
    # Recessed dark gasket belt around lower & upper cabinet seam
    add_box(bm_cab, (0.0, 0.165, 0.0), (2.180, 0.050, 1.480), m["cfrp"], UV_CFRP_STD, bevel=0.006)
    add_box(bm_cab, (0.0, 1.365, 0.0), (2.180, 0.042, 1.480), m["cfrp"], UV_CFRP_STD, bevel=0.006)

    # Heavy bolted top pressure lid flange (y = 1.380 .. 1.456 m, 2.22 x 1.52 m)
    add_box(bm_cab, (0.0, 1.418, 0.0), (2.220, 0.076, 1.520), m["gunmetal"], UV_GUN_STD, bevel=0.018)
    # Top stiffening ribs across lid
    for rx in (-0.68, 0.0, +0.68):
        add_box(bm_cab, (rx, 1.466, 0.0), (0.075, 0.024, 1.420), m["gunmetal"], UV_GUN_STD, bevel=0.006)
    # Perimeter pressure lid hex bolts (24x brushed stainless)
    for ix in range(7):
        bx = -1.00 + ix * (2.00 / 6.0)
        for bz in (-0.71, +0.71):
            add_cyl_between(bm_cab, (bx, 1.452, bz), (bx, 1.474, bz), 0.016, 0.014, 6, m["titanium"], UV_SS_316L)
    for iz in range(3):
        bz = -0.36 + iz * 0.36
        for bx in (-1.05, +1.05):
            add_cyl_between(bm_cab, (bx, 1.452, bz), (bx, 1.474, bz), 0.016, 0.014, 6, m["titanium"], UV_SS_316L)

    # 4 Forged Aerospace Lifting Lugs on top corners -> EXACT y_max = 1.5400 m!
    for sx in (-0.98, +0.98):
        for sz in (-0.64, +0.64):
            # Base pad + arched shackle ear (thickened block with side pin boss, top exactly y = 1.5400 m!)
            add_box(bm_cab, (sx, 1.468, sz), (0.14, 0.028, 0.11), m["gunmetal"], UV_GUN_STD, bevel=0.005)
            add_box(bm_cab, (sx, 1.508, sz), (0.105, 0.064, 0.036), m["gunmetal"], UV_GUN_STD, bevel=0.012)
            # Safety-ochre shackle pin through lifting eye
            add_cyl_between(bm_cab, (sx, 1.508, sz - 0.032), (sx, 1.508, sz + 0.032), 0.016, 0.016, 8, m["hazard"], UV_HAZ_OCHRE)

    # Top dry-N2 pressure relief & purge valve manifold dome
    add_cyl_between(bm_cab, (-0.36, 1.455, -0.22), (-0.36, 1.522, -0.22), 0.062, 0.056, 12, m["titanium"], UV_SS_316L)
    add_cyl_between(bm_cab, (-0.36, 1.515, -0.22), (-0.36, 1.535, -0.22), 0.042, 0.038, 10, m["hazard"], UV_HAZ_OCHRE)

    # --- FRONT (+Z) & REAR (-Z) LONG FACES:
    #     Left Brushed Aluminum Cooling Fin Bank | Center 4K Stenciled Pressure Door | Right Brushed Aluminum Cooling Fin Bank ---
    for sign_z in (+1.0, -1.0):
        z_wall = sign_z * 0.720
        # Recessed center bolted pressure door frame (W = 1.04 m x H = 0.96 m, x in [-0.52, +0.52], y in [0.28, 1.24])
        add_box(bm_cab, (0.0, 0.760, sign_z * 0.728), (1.080, 1.000, 0.024), m["gunmetal"], UV_GUN_STD, bevel=0.008)
        z_face = sign_z * 0.742
        if sign_z > 0:
            # Front +Z outward: left=-X, right=+X
            add_uv_quad(bm_cab, (-0.520, 0.280, z_face), (+0.520, 0.280, z_face), (+0.520, 1.240, z_face), (-0.520, 1.240, z_face), m["gunmetal"], UV_GUN_PMAD_SIDE)
        else:
            # Rear -Z outward: left=+X, right=-X
            add_uv_quad(bm_cab, (+0.520, 0.280, z_face), (-0.520, 0.280, z_face), (-0.520, 1.240, z_face), (+0.520, 1.240, z_face), m["gunmetal"], UV_GUN_PMAD_SIDE)

        # Left & Right Brushed Aluminum External Cooling Fin Banks (2 banks per face = 4 banks total!)
        for bank_cx in (-0.790, +0.790):
            # Mounting manifold baseplate & top/bottom brushed-Al shrouds
            add_box(bm_cab, (bank_cx, 0.760, sign_z * 0.735), (0.390, 0.980, 0.026), m["titanium"], UV_TI_CLEAN, bevel=0.005)
            add_box(bm_cab, (bank_cx, 1.245, sign_z * 0.768), (0.390, 0.026, 0.088), m["gunmetal"], UV_GUN_STD, bevel=0.004)
            add_box(bm_cab, (bank_cx, 0.275, sign_z * 0.768), (0.390, 0.026, 0.088), m["gunmetal"], UV_GUN_STD, bevel=0.004)
            # 7 crisp vertical brushed-aluminum heat-sink cooling fins protruding to z = +-0.812 (within +-0.825 plinth!)
            for fi in range(7):
                fx = bank_cx - 0.165 + fi * (0.330 / 6.0)
                add_box(bm_cab, (fx, 0.760, sign_z * 0.774), (0.018, 0.940, 0.076), m["titanium"], UV_TI_CLEAN, bevel=0.003)

    # --- WEST END (-X, REACTOR-FACING FACE — Matches Stage 2 Turnaround Left Face!) ---
    # Upper Stenciled Bolted Plate: "1 BAR N2" / "PASCHEN-SAFE" (W = 1.24 m x H = 0.58 m -> z in [-0.62, +0.62], y in [0.71, 1.29])
    add_box(bm_cab, (-1.078, 1.000, 0.0), (0.024, 0.620, 1.280), m["gunmetal"], UV_GUN_STD, bevel=0.008)
    # Outward normal = -X: left=-Z, right=+Z!
    add_uv_quad(
        bm_cab,
        (-1.092, 0.710, -0.620),
        (-1.092, 0.710, +0.620),
        (-1.092, 1.290, +0.620),
        (-1.092, 1.290, -0.620),
        m["gunmetal"], UV_GUN_PMAD_WEST
    )

    # Lower Twin Heavy Bolted Stainless Steel HVDC Cable Glands (z = +-0.26 m, y = 0.43 m, extending to x = -1.200 m EXACT!)
    add_box(bm_cab, (-1.084, 0.430, 0.0), (0.032, 0.360, 0.940), m["gunmetal"], UV_GUN_STD, bevel=0.008)
    for gz in (-0.255, +0.255):
        # Square bolted gland mounting flange
        add_box(bm_cab, (-1.106, 0.430, gz), (0.028, 0.250, 0.250), m["titanium"], UV_SS_316L, bevel=0.008)
        # 4 corner flange bolts
        for by_o in (-0.095, +0.095):
            for bz_o in (-0.095, +0.095):
                add_cyl_between(bm_cab, (-1.118, 0.430 + by_o, gz + bz_o), (-1.132, 0.430 + by_o, gz + bz_o), 0.014, 0.012, 6, m["gunmetal"], UV_GUN_STD)
        # Heavy machined stainless compression gland barrel + hex locknut + armored boot collar (ends @ x = -1.200 m!)
        add_cyl_between(bm_cab, (-1.115, 0.430, gz), (-1.158, 0.430, gz), 0.088, 0.084, 16, m["titanium"], UV_SS_316L)
        add_cyl_between(bm_cab, (-1.152, 0.430, gz), (-1.182, 0.430, gz), 0.096, 0.096, 6, m["titanium"], UV_TI_CLEAN)
        add_cyl_between(bm_cab, (-1.180, 0.430, gz), (-1.200, 0.430, gz), 0.064, 0.056, 12, m["cfrp"], UV_CFRP_STD)

    finalize_mesh_obj("Pressurized_N2_Cabinet", bm_cab, mat_list, root)

    # -----------------------------------------------------------------------
    # 3. Paschen_BreakerCanisters_01..02 (East +X Bay: Twin 1-bar N2 Arc-Sealed Stainless Breaker Pods!)
    #    Keep strictly inside X <= +1.195 m, Z in [-0.66, +0.66] so overall envelope stays 2.400 x 1.540 x 1.650 m!
    # -----------------------------------------------------------------------
    print("[PMAD] Building Paschen_BreakerCanisters_01..02 & HVDC_Bushings_East & PMAD_StatusPanel...")
    for bi, bz in enumerate((-0.440, +0.440)):
        bm_brk = bmesh.new()
        # Vertical brushed-stainless pressurized breaker canister (OD 0.19 m, y = 0.24 .. 0.96 m, x = +1.095 m)
        add_cyl_between(bm_brk, (0.0, 0.00, 0.0), (0.0, 0.68, 0.0), 0.092, 0.092, 16, m["titanium"], UV_SS_316L)
        add_cyl_between(bm_brk, (0.0, 0.68, 0.0), (0.0, 0.74, 0.0), 0.098, 0.082, 16, m["gunmetal"], UV_GUN_STD)
        add_cyl_between(bm_brk, (0.0, -0.04, 0.0), (0.0, 0.02, 0.0), 0.098, 0.098, 16, m["gunmetal"], UV_GUN_STD)
        # Dual dark gunmetal mounting clamp bands tying canister to East wall
        for cy in (0.16, 0.52):
            add_cyl_between(bm_brk, (0.0, cy - 0.022, 0.0), (0.0, cy + 0.022, 0.0), 0.100, 0.100, 14, m["gunmetal"], UV_GUN_STD)
            add_box(bm_brk, (-0.06, cy, 0.0), (0.12, 0.05, 0.14), m["gunmetal"], UV_GUN_STD, bevel=0.005)
        # Bourdon 1.0 BAR N2 pressure sight-gauge bezel on outer East (+X) side of canister!
        add_cyl_between(bm_brk, (+0.075, 0.56, 0.0), (+0.102, 0.56, 0.0), 0.046, 0.046, 14, m["gunmetal"], UV_GUN_STD)
        # Outward +X face: left=+Z, right=-Z!
        add_uv_quad(
            bm_brk,
            (+0.104, 0.522, +0.038),
            (+0.104, 0.522, -0.038),
            (+0.104, 0.598, -0.038),
            (+0.104, 0.598, +0.038),
            m["hazard"], UV_HAZ_DIAL
        )
        finalize_mesh_obj(f"Paschen_BreakerCanisters_{bi + 1:02d}", bm_brk, mat_list, root, (+1.095, 0.260, bz))

    # -----------------------------------------------------------------------
    # 4. HVDC_Bushings_East (Center East +X Face: Twin 500V DC Ribbed Ceramic + Copper Output Bushings!)
    # -----------------------------------------------------------------------
    bm_bsh = bmesh.new()
    # Mounting shroud plate on East (+X) face (x = +1.070 .. +1.095)
    add_box(bm_bsh, (+1.082, 0.820, 0.0), (0.032, 0.420, 0.520), m["gunmetal"], UV_GUN_STD, bevel=0.008)
    for bz in (-0.135, +0.135):
        # Bolted stainless base flange
        add_cyl_between(bm_bsh, (+1.088, 0.820, bz), (+1.112, 0.820, bz), 0.074, 0.074, 14, m["titanium"], UV_SS_316L)
        # 3 glazed ivory ceramic HVDC insulator shed ribs
        for si in range(3):
            sx0 = 1.112 + si * 0.022
            add_cyl_between(bm_bsh, (sx0, 0.820, bz), (sx0 + 0.014, 0.820, bz), 0.064, 0.064, 14, m["hazard"], UV_HAZ_CERAMIC)
            add_cyl_between(bm_bsh, (sx0 + 0.014, 0.820, bz), (sx0 + 0.022, 0.820, bz), 0.044, 0.044, 12, m["hazard"], UV_HAZ_CERAMIC)
        # Brushed copper 500V DC output terminal lug reaching exact x = +1.200 m!
        add_cyl_between(bm_bsh, (+1.178, 0.820, bz), (+1.200, 0.820, bz), 0.030, 0.026, 12, m["titanium"], UV_COPPER)
    finalize_mesh_obj("HVDC_Bushings_East", bm_bsh, mat_list, root)

    # -----------------------------------------------------------------------
    # 5. PMAD_StatusPanel (Upper East +X SCADA Indicator Bezel w/ Green ONLINE & Amber STANDBY Micro-LEDs)
    # -----------------------------------------------------------------------
    bm_st = bmesh.new()
    # Compact recessed anodized SCADA box on upper East face (y = 1.18 m, z = 0.0)
    add_box(bm_st, (+1.084, 1.180, 0.0), (0.034, 0.160, 0.440), m["gunmetal"], UV_GUN_STD, bevel=0.008)
    # Protective upper rain/dust brow hood
    add_box(bm_st, (+1.106, 1.255, 0.0), (0.062, 0.018, 0.440), m["gunmetal"], UV_GUN_STD, bevel=0.004)
    # Subtle SCADA status micro-LEDs (Green ONLINE @ z=+0.12, Warm Amber STANDBY @ z=+0.02)
    add_box(bm_st, (+1.102, 1.180, +0.125), (0.012, 0.038, 0.038), m["led"], UV_LED_GREEN, bevel=0.003)
    add_box(bm_st, (+1.102, 1.180, +0.025), (0.012, 0.038, 0.038), m["led"], UV_LED_AMBER, bevel=0.003)
    # Master pressure readout dial next to LEDs (z = -0.11)
    add_cyl_between(bm_st, (+1.095, 1.180, -0.115), (+1.112, 1.180, -0.115), 0.048, 0.048, 14, m["titanium"], UV_TI_CLEAN)
    add_uv_quad(
        bm_st,
        (+1.114, 1.140, -0.075),
        (+1.114, 1.140, -0.155),
        (+1.114, 1.220, -0.155),
        (+1.114, 1.220, -0.075),
        m["hazard"], UV_HAZ_DIAL
    )
    finalize_mesh_obj("PMAD_StatusPanel", bm_st, mat_list, root)

    metrics = measure_scene_metrics()
    print("=" * 78)
    print(f"[PWR-PMAD-01 SKID] TOTAL TRIS     : {metrics['total_tris']:,} (budget <= 7,500)")
    print(f"[PWR-PMAD-01 SKID] MATERIALS      : {metrics['material_count']} (budget <= 7): {metrics['materials']}")
    print(f"[PWR-PMAD-01 SKID] BOUNDS (Godot) : min={metrics['bounds_godot']['min']} max={metrics['bounds_godot']['max']} size={metrics['bounds_godot']['size']}")
    print("=" * 78)

    bpy.ops.export_scene.gltf(
        filepath=OUT_PMAD_GLB,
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
    metrics["glb_path"] = OUT_PMAD_GLB
    metrics["glb_size_mb"] = round(os.path.getsize(OUT_PMAD_GLB) / (1024 * 1024), 2)
    print(f"[PWR-PMAD-01 SKID] Exported GLB -> {OUT_PMAD_GLB} ({metrics['glb_size_mb']} MB)")
    return metrics


# ===========================================================================
# MAIN ENTRYPOINT
# ===========================================================================
def main() -> None:
    # Start from a completely clean Blender scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Synthesize & pack the 7 unified shared PBR materials ONCE for BOTH GLBs!
    tex_suite = build_pbr_texture_suite()
    shared_mats = create_shared_materials(tex_suite)

    reactor_metrics = build_reactor_glb(shared_mats)
    pmad_metrics = build_pmad_glb(shared_mats)

    union_mats = sorted(set(reactor_metrics["materials"]) | set(pmad_metrics["materials"]))
    manifest = {
        "asset_pair": "PWR-FSP-01 + PWR-PMAD-01",
        "display_name": "NASA 40 kWe Fission Surface Power Reactor Unit + 500 V DC Paschen-Safe PMAD Skid",
        "shared_material_count": len(union_mats),
        "shared_material_budget": 7,
        "shared_materials": union_mats,
        "combined_tris_per_site": reactor_metrics["total_tris"] + pmad_metrics["total_tris"],
        "reactor": reactor_metrics,
        "pmad": pmad_metrics,
        "live_world_placement": {
            "reactor_centers_xz": [[-147.0, -30.0], [-147.0, -10.0], [-147.0, +10.0]],
            "pmad_local_offset_xz": [+6.80, +1.60],
            "pmad_centers_xz": [[-140.2, -28.4], [-140.2, -8.4], [-140.2, +11.6]],
            "hvdc_east_bushings_local_x": +1.200,
            "berm_inner_toe_r": 1.660,
            "berm_crest_r_range": [2.94, 3.70],
            "berm_crest_h_m": 2.68,
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 78)
    print(f"[UNIFIED SUMMARY] SHARED MATERIALS : {len(union_mats)} / 7 -> {union_mats}")
    print(f"[UNIFIED SUMMARY] COMBINED TRIS    : {manifest['combined_tris_per_site']:,} (reactor {reactor_metrics['total_tris']:,} + pmad {pmad_metrics['total_tris']:,})")
    print(f"[UNIFIED SUMMARY] MANIFEST SAVED   : {MANIFEST_JSON}")
    print("=" * 78)


if __name__ == "__main__":
    main()
