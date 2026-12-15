"""
WTR-ROD-01 (Primary 5.8 m Subsurface Glacial Ice Rodwell Drill Rig)
+ WTR-MROD-01 (Pad-Side 3.5 m Micro-Rodwell Sister Variant).

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).
ZERO AI image generation. All geometry, UVs, 4K/2K PBR maps, CC0 Arcadia basalt regolith dust
weathering, quilted gold-Kapton MLI crinkle, crystalline hoarfrost, and crisp GDI+ vector
stencils & Bourdon pressure gauges are synthesized procedurally.

Exact Engineering & Grounding Contracts (Godot 4.8 Forward+, glTF export_yup=True):
  - ALL assets strictly flush at y_min = 0.0000 m (sand-pads, wellhead collar base, drill stem toe).
  - <= 8 shared PBR materials across BOTH wtr_rod_01.glb and wtr_mrod_01.glb.
  - wtr_rod_01.glb  : <= 32,000 tris, 5.800 m exact height, East flange at (+1.850, +0.680, -0.450).
  - wtr_mrod_01.glb : <= 14,000 tris, 3.500 m exact height, East flange at (+1.150, +0.620, -0.350).
  - Godot (gx, gy, gz) [+X East, +Y Up, +Z North] <-> Blender (bx, by, bz) = (gx, -gz, gy).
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
# PATHS (Strictly isolated inside scratch/infra_stage3/rodwell/)
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\rodwell"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_PRIMARY_GLB = os.path.join(BASE_DIR, "wtr_rod_01.glb")
OUT_MICRO_GLB = os.path.join(BASE_DIR, "wtr_mrod_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")
REPO_TERRAIN_PBR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\terrain\pbr"

os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    return Euler((math.radians(pitch_x_deg), math.radians(-roll_z_deg), math.radians(yaw_y_deg)), "YXZ")


# ---------------------------------------------------------------------------
# PROCEDURAL 4K/2K PBR TEXTURE SUITE (EXACTLY 8 SHARED MATERIALS)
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


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.4) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1).astype(np.float32)


def _alpha_over(base_rgb: np.ndarray, overlay_rgba: np.ndarray) -> np.ndarray:
    a = overlay_rgba[:, :, 3:4]
    return base_rgb * (1.0 - a) + overlay_rgba[:, :, :3] * a


def _ensure_stencils() -> None:
    req = [
        "stencil_gunmetal_4k.png",
        "height_gunmetal_4k.png",
        "stencil_kapton_4k.png",
        "stencil_ochre_2k.png",
        "height_ochre_2k.png",
        "stencil_z93_2k.png",
        "height_z93_2k.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)


def build_pbr_texture_suite() -> dict:
    """Synthesizes & packs exactly 8 shared PBR material suites for WTR-ROD-01 & WTR-MROD-01."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.52, 0.29, 0.19], dtype=np.float32)
    cc0_reg = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_albedo.jpg"), 1024, 1024)

    # -----------------------------------------------------------------------
    # 1. Mat_Gunmetal_Skid_4K (4096 x 4096 — Dark Ti/Gunmetal + Gauges + Stencils + CC0 Dust)
    # -----------------------------------------------------------------------
    print("[PBR 1/8] Synthesizing Mat_Gunmetal_Skid_4K (4096x4096)...")
    sz = 4096
    n_m = np.repeat(np.repeat(_fbm_2d(1024, 1024, 8, 4, seed=101), 4, axis=0), 4, axis=1)
    streak = np.repeat(np.repeat(_tile_noise_2d(1024, 256, 256, 16, seed=102), 4, axis=0), 16, axis=1)
    grain = (n_m * 0.65 + streak * 0.35 - 0.5) * 0.08

    base_g = np.array([0.205, 0.222, 0.248], dtype=np.float32)[None, None, :] + grain[:, :, None]
    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_gunmetal_4k.png"), sz, sz)
    alb_g = _alpha_over(base_g, st_g) if st_g is not None else base_g
    paint_a = st_g[:, :, 3] if st_g is not None else np.zeros((sz, sz), dtype=np.float32)

    u_g = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    v_g = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    # Heavy Arcadia basalt dust on Band 4 (V < 0.25: sand-pads & bottom skid runners!)
    low_band = np.clip((0.25 - v_g) / 0.16, 0.0, 1.0)
    if cc0_reg is not None:
        reg_4k = np.repeat(np.repeat(cc0_reg[:, :, :3], 4, axis=0), 4, axis=1) * 0.92
    else:
        reg_4k = np.broadcast_to(mars_dust[None, None, :], (sz, sz, 3))
    dust_w = np.clip(low_band * (0.50 + n_m * 0.72) * 0.80, 0.0, 0.84)
    # Keep instrument panel & gauges (U<0.5, V 0.56..0.81) crystal clean
    is_gauge_band = ((u_g < 0.50) & (v_g >= 0.56) & (v_g <= 0.82)).astype(np.float32)
    subtle_dust = (v_g >= 0.25).astype(np.float32) * (1.0 - is_gauge_band) * np.clip((n_m - 0.58) * 0.36, 0.0, 0.12) * (1.0 - paint_a * 0.75)

    alb_g = alb_g * (1.0 - dust_w[:, :, None]) + reg_4k * dust_w[:, :, None]
    alb_g = alb_g * (1.0 - subtle_dust[:, :, None]) + mars_dust * subtle_dust[:, :, None]

    h_g = (ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + grain * 0.40 + dust_w * 0.24
    nrm_g = _height_to_normal_gl(h_g, strength=3.4)
    ao_g = np.clip(0.92 + (h_g - 0.5) * 0.34 - dust_w * 0.14, 0.52, 1.0)
    rgh_g = np.clip(0.46 + grain * 1.2 + paint_a * 0.14 + dust_w * 0.46 - is_gauge_band * 0.20, 0.20, 0.96)
    met_g = np.clip(0.64 - paint_a * 0.54 - dust_w * 0.62 - is_gauge_band * 0.56, 0.02, 0.86)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["gunmetal"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_m, streak, grain

    # -----------------------------------------------------------------------
    # 2. Mat_Quilted_Gold_MLI_4K (4096 x 4096 — Crinkled Quilted Gold Kapton + Silver Pipe MLI + Crisp Stencils!)
    #    V 0.22..1.00: Faceted quilted gold-Kapton MLI (w/ stitched diamond quilt seams & printed stencils V 0.56..0.84)
    #    V 0.00..0.22: Crinkled silver-Mylar MLI heat-traced pipe wrap (w/ -> TO HAB 1 -> & -> TO SABATIER ->!)
    # -----------------------------------------------------------------------
    print("[PBR 2/8] Synthesizing Mat_Quilted_Gold_MLI_4K (4096x4096)...")
    sz = 4096
    yy, xx = np.mgrid[0:sz, 0:sz]
    u_k = (xx / float(sz)).astype(np.float32)
    v_k = (yy / float(sz)).astype(np.float32)
    w1 = np.repeat(np.repeat(_tile_noise_2d(512, 512, 12, 12, seed=201), 8, axis=0), 8, axis=1) * 0.14
    w2 = np.repeat(np.repeat(_tile_noise_2d(512, 512, 24, 24, seed=202), 8, axis=0), 8, axis=1) * 0.08
    w3 = np.repeat(np.repeat(_fbm_2d(512, 512, 16, 3, seed=203), 8, axis=0), 8, axis=1)

    # Multi-scale faceted crinkle foil planes
    f1 = np.abs(((u_k * 16.0 + v_k * 14.0 + w1 * 7.5) % 1.0) * 2.0 - 1.0)
    f2 = np.abs(((u_k * 19.0 - v_k * 15.0 + w2 * 8.5) % 1.0) * 2.0 - 1.0)
    f3 = np.abs(((u_k * 37.0 + v_k * 31.0 + w1 * 11.0) % 1.0) * 2.0 - 1.0)
    f4 = np.abs(((u_k * 53.0 - v_k * 47.0 + w2 * 10.0) % 1.0) * 2.0 - 1.0)
    crinkle = np.minimum(f1, f2) * 0.46 + np.maximum(f1, f2) * 0.24 + f3 * 0.18 + f4 * 0.12

    # Subtle quilted diamond stitching & horizontal/vertical Kapton gore tape laps
    qd1 = np.abs(((u_k * 12.0 + v_k * 12.0) % 1.0) - 0.5) * 2.0
    qd2 = np.abs(((u_k * 12.0 - v_k * 12.0) % 1.0) - 0.5) * 2.0
    quilt_pillow = np.sqrt(np.clip(np.minimum(qd1, qd2), 0.0, 1.0)) * 0.22
    quilt_seam = ((qd1 < 0.032) | (qd2 < 0.032)).astype(np.float32) * (v_k >= 0.22).astype(np.float32)
    tape_lap = (((xx % 1024) < 18) | ((yy % 1024) < 18)).astype(np.float32)

    h_k = (crinkle * 0.78 + quilt_pillow) * (1.0 - tape_lap * 0.55) + tape_lap * 0.56 - quilt_seam * 0.26

    # Warm spacecraft Gold Kapton (#C49434) vs Silver Mylar (#CFD4DC)
    gold_c = np.array([0.85, 0.63, 0.21], dtype=np.float32)[None, None, :] * (0.72 + 0.46 * crinkle[:, :, None])
    gold_c *= (1.0 - quilt_seam[:, :, None] * 0.22)
    silv_c = np.array([0.78, 0.80, 0.84], dtype=np.float32)[None, None, :] * (0.74 + 0.44 * crinkle[:, :, None])
    is_silv = (v_k < 0.22).astype(np.float32)[:, :, None]
    foil_base = gold_c * (1.0 - is_silv) + silv_c * is_silv

    # Dust trapped in deep foil valleys & subtle band near bottom of gold drum
    low_tank_dust = np.clip((0.36 - v_k) / 0.14, 0.0, 1.0) * (v_k >= 0.22).astype(np.float32) * 0.34
    dust_k = np.clip((0.23 - crinkle) * 0.95 + low_tank_dust * (0.5 + w3 * 0.6), 0.0, 0.42)
    alb_k = foil_base * (1.0 - dust_k[:, :, None]) + mars_dust * dust_k[:, :, None]

    # Alpha-composite crisp 4K foil-printed vector stencils (keeps gold crinkle visible under & around text!)
    st_k = _load_img_rgba(os.path.join(TEX_DIR, "stencil_kapton_4k.png"), sz, sz)
    ink_a = st_k[:, :, 3] if st_k is not None else np.zeros((sz, sz), dtype=np.float32)
    if st_k is not None:
        # Modulate stencil slightly by crinkle so text feels screen-printed onto real crinkled Kapton!
        ink_mod = np.clip(0.84 + 0.22 * crinkle[:, :, None], 0.72, 1.0)
        st_rgb = st_k[:, :, :3] * ink_mod
        alb_k = alb_k * (1.0 - ink_a[:, :, None]) + st_rgb * ink_a[:, :, None]

    nrm_k = _height_to_normal_gl(h_k, strength=6.8)
    ao_k = np.clip(0.76 + crinkle * 0.24 - quilt_seam * 0.18, 0.52, 1.0)
    rgh_k = np.clip(0.25 + (1.0 - crinkle) * 0.14 + dust_k * 0.48 + ink_a * 0.36, 0.16, 0.90)
    met_k = np.clip(0.88 - dust_k * 0.76 - ink_a * 0.78, 0.06, 0.94)
    orm_k = np.stack((ao_k, rgh_k, met_k), axis=-1)

    # Save 4K crisp albedo + 2K ORM/Normal for lean ~18 MB GLB & 144 Hz VRAM efficiency
    orm_k_2k = orm_k[::2, ::2, :]
    nrm_k_2k = nrm_k[::2, ::2, :]
    mats["kapton"] = (
        _save_rgba_png(alb_k, os.path.join(TEX_DIR, "pbr_kapton_alb.png"), "sRGB"),
        _save_rgba_png(orm_k_2k, os.path.join(TEX_DIR, "pbr_kapton_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_k_2k, os.path.join(TEX_DIR, "pbr_kapton_nrm.png"), "Non-Color"),
    )
    del alb_k, orm_k, nrm_k, st_k, f1, f2, f3, f4, w1, w2, w3, crinkle, qd1, qd2

    # -----------------------------------------------------------------------
    # 3. Mat_Al7075_Derrick_2K (2048 x 2048 — Anodized 7075-T6 Aluminum + Dusty Lower Band)
    # -----------------------------------------------------------------------
    print("[PBR 3/8] Synthesizing Mat_Al7075_Derrick_2K...")
    sz = 2048
    n_al = np.repeat(np.repeat(_fbm_2d(512, 512, 12, 4, seed=301), 4, axis=0), 4, axis=1)
    mill = np.repeat(np.repeat(_tile_noise_2d(512, 128, 256, 12, seed=302), 4, axis=0), 16, axis=1)
    alb_al = np.array([0.69, 0.72, 0.75], dtype=np.float32)[None, None, :] + (n_al[:, :, None] - 0.5) * 0.08 + (mill[:, :, None] - 0.5) * 0.035
    v_al = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    m_dust_al = np.clip((0.25 - v_al) / 0.16, 0.0, 1.0) * (0.48 + n_al * 0.70) * 0.72
    alb_al = alb_al * (1.0 - m_dust_al[:, :, None]) + mars_dust * m_dust_al[:, :, None]

    h_al = 0.5 + (n_al - 0.5) * 0.22 + (mill - 0.5) * 0.16 + m_dust_al * 0.25
    nrm_al = _height_to_normal_gl(h_al, strength=2.2)
    ao_al = np.clip(0.93 + (n_al - 0.5) * 0.14 - m_dust_al * 0.12, 0.65, 1.0)
    rgh_al = np.clip(0.36 + (n_al - 0.5) * 0.10 + m_dust_al * 0.52, 0.24, 0.94)
    met_al = np.clip(0.78 - m_dust_al * 0.72, 0.05, 0.86)
    orm_al = np.stack((ao_al, rgh_al, met_al), axis=-1)

    mats["al7075"] = (
        _save_rgba_png(alb_al, os.path.join(TEX_DIR, "pbr_al7075_alb.png"), "sRGB"),
        _save_rgba_png(orm_al, os.path.join(TEX_DIR, "pbr_al7075_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_al, os.path.join(TEX_DIR, "pbr_al7075_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 4. Mat_CFRP_Hoses_2K (2048 x 2048 — 3 Functional Dark Aerospace Bands):
    #    V 0.56..1.00: 2x2 Twill Matte Dark CFRP (derrick diagonal cross-braces!)
    #    V 0.24..0.56: Braided Armored Umbilical Cable & Pleated PTFE Dust Bellows
    #                  (U 0.00..0.50: Dark ribbed PTFE bellows & black braided glycol hose;
    #                   U 0.50..1.00: Armored umbilical cable w/ subtle copper/ochre trace wrap!)
    #    V 0.00..0.24: Deep dark borehole cavity shadow liner & basalt-dusted rubber mounts
    # -----------------------------------------------------------------------
    print("[PBR 4/8] Synthesizing Mat_CFRP_Hoses_2K...")
    sz = 2048
    yy, xx = np.mgrid[0:sz, 0:sz]
    u = (xx / float(sz)).astype(np.float32)
    v = (yy / float(sz)).astype(np.float32)
    n_cf = np.repeat(np.repeat(_fbm_2d(512, 512, 12, 3, seed=401), 4, axis=0), 4, axis=1)

    # Band 1: 2x2 Twill CFRP
    cell = 10
    cx = (xx // cell) % 4
    cy = (yy // cell) % 4
    twill = (((cx + cy) % 4) < 2).astype(np.float32)
    fx = (xx % cell) / float(cell)
    fy = (yy % cell) / float(cell)
    weave_h = twill * (0.5 + 0.5 * np.sin(fx * math.pi)) + (1.0 - twill) * (0.5 + 0.5 * np.sin(fy * math.pi))
    col_cfrp = np.array([0.135, 0.145, 0.165], dtype=np.float32)[None, None, :] + (weave_h[:, :, None] - 0.5) * 0.055
    dust_cf = np.clip((n_cf - 0.62) * 0.45, 0.0, 0.15)
    col_cfrp = col_cfrp * (1.0 - dust_cf[:, :, None]) + mars_dust * dust_cf[:, :, None]

    # Band 2: Pleated PTFE bellows & braided armored hoses
    pleat = 0.5 + 0.5 * np.sin(v * 110.0 * math.tau)
    braid = 0.5 + 0.25 * np.sin((u * 48.0 + v * 48.0) * math.tau) + 0.25 * np.sin((u * 48.0 - v * 48.0) * math.tau)
    is_umb = (u >= 0.50).astype(np.float32)
    # Subtle copper/amber helical heater tracer band on armored umbilical cable
    tracer = (np.sin((u * 14.0 + v * 42.0) * math.tau) > 0.78).astype(np.float32) * is_umb
    col_ptfe = np.array([0.17, 0.18, 0.20], dtype=np.float32)[None, None, :] * (0.76 + 0.34 * pleat[:, :, None])
    col_umb = np.array([0.15, 0.16, 0.18], dtype=np.float32)[None, None, :] * (0.78 + 0.34 * braid[:, :, None])
    col_umb = col_umb * (1.0 - tracer[:, :, None] * 0.65) + np.array([0.62, 0.38, 0.16], dtype=np.float32) * (tracer[:, :, None] * 0.65)
    col_mid = col_ptfe * (1.0 - is_umb[:, :, None]) + col_umb * is_umb[:, :, None]
    mid_dust = np.clip((1.0 - pleat) * 0.24 * n_cf, 0.0, 0.20)
    col_mid = col_mid * (1.0 - mid_dust[:, :, None]) + mars_dust * mid_dust[:, :, None]

    # Band 3: Deep borehole shadow & dusty rubber mounts
    col_bore = np.array([0.075, 0.068, 0.066], dtype=np.float32)[None, None, :] + (n_cf[:, :, None] - 0.5) * 0.03

    m_top = (v >= 0.56).astype(np.float32)
    m_mid = ((v >= 0.24) & (v < 0.56)).astype(np.float32)
    m_bot = (v < 0.24).astype(np.float32)

    alb_cf = col_cfrp * m_top[:, :, None] + col_mid * m_mid[:, :, None] + col_bore * m_bot[:, :, None]
    h_cf = (weave_h * 0.5 + n_cf * 0.1) * m_top + (pleat * (1.0 - is_umb) + braid * is_umb) * m_mid + (n_cf * 0.4) * m_bot
    nrm_cf = _height_to_normal_gl(h_cf, strength=3.2)
    ao_cf = np.clip(0.80 + h_cf * 0.20 - m_bot * 0.25, 0.45, 1.0)
    rgh_cf = np.clip((0.44 + (1.0 - twill) * 0.08) * m_top + (0.64 - tracer * 0.25) * m_mid + 0.94 * m_bot, 0.26, 0.96)
    met_cf = np.clip(0.12 * m_top + (0.10 + tracer * 0.62) * m_mid + 0.02 * m_bot, 0.0, 0.85)
    orm_cf = np.stack((ao_cf, rgh_cf, met_cf), axis=-1)

    mats["cfrp_hose"] = (
        _save_rgba_png(alb_cf, os.path.join(TEX_DIR, "pbr_cfrp_hose_alb.png"), "sRGB"),
        _save_rgba_png(orm_cf, os.path.join(TEX_DIR, "pbr_cfrp_hose_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_cf, os.path.join(TEX_DIR, "pbr_cfrp_hose_nrm.png"), "Non-Color"),
    )
    del alb_cf, orm_cf, nrm_cf, n_cf, pleat, braid, weave_h

    # -----------------------------------------------------------------------
    # 5. Mat_Stainless_Wellhead_2K (2048 x 2048 — Brushed 316L Stainless + Brass Fittings Strip)
    #    V 0.22..1.00: Cold-rolled brushed 316L stainless steel (thermal lance, rails, HX plates, ANSI flange)
    #    V 0.00..0.22: Machined aerospace brass/bronze pressure fittings & unions
    # -----------------------------------------------------------------------
    print("[PBR 5/8] Synthesizing Mat_Stainless_Wellhead_2K...")
    sz = 2048
    n_ss = np.repeat(np.repeat(_fbm_2d(512, 512, 10, 4, seed=501), 4, axis=0), 4, axis=1)
    lathe = np.repeat(np.repeat(_tile_noise_2d(512, 128, 256, 8, seed=502), 4, axis=0), 16, axis=1)
    v_ss = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    is_brass = (v_ss < 0.22).astype(np.float32)[:, :, None]

    ss_c = np.array([0.81, 0.83, 0.86], dtype=np.float32)[None, None, :] + (n_ss[:, :, None] - 0.5) * 0.065 + (lathe[:, :, None] - 0.5) * 0.04
    br_c = np.array([0.74, 0.55, 0.26], dtype=np.float32)[None, None, :] + (n_ss[:, :, None] - 0.5) * 0.07
    alb_ss = ss_c * (1.0 - is_brass) + br_c * is_brass
    h_ss = 0.5 + (lathe - 0.5) * 0.24 + (n_ss - 0.5) * 0.12
    nrm_ss = _height_to_normal_gl(h_ss, strength=1.8)
    ao_ss = np.clip(0.92 + (n_ss - 0.5) * 0.14, 0.72, 1.0)
    rgh_ss = np.clip(0.24 + (n_ss - 0.5) * 0.09 + is_brass[:, :, 0] * 0.06, 0.16, 0.48)
    met_ss = np.full((sz, sz), 0.90, dtype=np.float32)
    orm_ss = np.stack((ao_ss, rgh_ss, met_ss), axis=-1)

    mats["stainless"] = (
        _save_rgba_png(alb_ss, os.path.join(TEX_DIR, "pbr_stainless_alb.png"), "sRGB"),
        _save_rgba_png(orm_ss, os.path.join(TEX_DIR, "pbr_stainless_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_ss, os.path.join(TEX_DIR, "pbr_stainless_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 6. Mat_SafetyOchre_2K (2048 x 2048 — Muted Meridian #BD7D26 + HOT GLYCOL & TOP-DRIVE Stencils)
    # -----------------------------------------------------------------------
    print("[PBR 6/8] Synthesizing Mat_SafetyOchre_2K...")
    sz = 2048
    n_o = np.repeat(np.repeat(_fbm_2d(512, 512, 8, 4, seed=601), 4, axis=0), 4, axis=1)
    base_o = np.array([0.741, 0.490, 0.149], dtype=np.float32)[None, None, :] + (n_o[:, :, None] - 0.5) * 0.08
    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_2k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_2k.png"), sz, sz)
    alb_o = _alpha_over(base_o, st_o) if st_o is not None else base_o

    v_o = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    chip = ((n_o > 0.78) & ((v_o < 0.04) | (v_o > 0.96) | ((v_o > 0.42) & (v_o < 0.46)))).astype(np.float32) * 0.68
    dust_o = np.clip((0.16 - v_o) / 0.16, 0.0, 1.0) * (0.42 + n_o * 0.72) * 0.48
    alb_o = alb_o * (1.0 - chip[:, :, None]) + np.array([0.62, 0.65, 0.68], dtype=np.float32) * chip[:, :, None]
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust * dust_o[:, :, None]

    h_o = (ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_o - 0.5) * 0.06 - chip * 0.06
    nrm_o = _height_to_normal_gl(h_o, strength=2.6)
    ao_o = np.clip(0.94 + (h_o - 0.5) * 0.30, 0.62, 1.0)
    rgh_o = np.clip(0.52 + (n_o - 0.5) * 0.12 - chip * 0.22 + dust_o * 0.38, 0.24, 0.94)
    met_o = np.clip(0.14 + chip * 0.62 - dust_o * 0.14, 0.0, 0.84)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    mats["ochre"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_ochre_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 7. Mat_White_Z93_Frost_2K (2048 x 2048 — Crystalline Ice Hoarfrost + Matte Z-93 Cover)
    #    V 0.50..1.00: Faceted Crystalline Wellhead Hoarfrost (w/ bottom soil dust V 0.50..0.59)
    #    V 0.00..0.50: Matte Weathered Z-93 White Thermal Lid (w/ crisp stencil!)
    # -----------------------------------------------------------------------
    print("[PBR 7/8] Synthesizing Mat_White_Z93_Frost_2K...")
    sz = 2048
    n_z = np.repeat(np.repeat(_fbm_2d(512, 512, 10, 4, seed=701), 4, axis=0), 4, axis=1)
    n_f1 = np.repeat(np.repeat(_fbm_2d(512, 512, 24, 4, seed=702), 4, axis=0), 4, axis=1)
    n_f2 = np.repeat(np.repeat(_tile_noise_2d(512, 512, 96, 96, seed=703), 4, axis=0), 4, axis=1)
    v_z = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    m_frost = (v_z >= 0.50).astype(np.float32)

    # Top half: pale Martian ice hoarfrost crystals with crisp glacial-blue crevices & soil-dusted base rim
    frost_hi = np.array([0.86, 0.90, 0.94], dtype=np.float32)[None, None, :]
    frost_lo = np.array([0.55, 0.64, 0.74], dtype=np.float32)[None, None, :]
    frost_c = frost_lo + (frost_hi - frost_lo) * np.clip(n_f1 * 0.68 + n_f2 * 0.36, 0.0, 1.0)[:, :, None]
    frost_soil = np.clip((0.62 - v_z) / 0.12, 0.0, 1.0) * m_frost * (0.50 + n_z * 0.72) * 0.82
    frost_c = frost_c * (1.0 - frost_soil[:, :, None]) + mars_dust * frost_soil[:, :, None]

    # Bottom half: matte weathered NASA Z-93 white thermal cover
    base_z = np.array([0.87, 0.86, 0.835], dtype=np.float32)[None, None, :] + (n_z[:, :, None] - 0.5) * 0.036
    st_z = _load_img_rgba(os.path.join(TEX_DIR, "stencil_z93_2k.png"), sz, sz)
    ht_z = _load_img_rgba(os.path.join(TEX_DIR, "height_z93_2k.png"), sz, sz)
    z93_c = _alpha_over(base_z, st_z) if st_z is not None else base_z

    alb_z = frost_c * m_frost[:, :, None] + z93_c * (1.0 - m_frost[:, :, None])
    h_frost = 0.35 + n_f1 * 0.45 + n_f2 * 0.25 - frost_soil * 0.18
    h_z93 = (ht_z[:, :, 0] if ht_z is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_z - 0.5) * 0.04
    h_z = h_frost * m_frost + h_z93 * (1.0 - m_frost)
    nrm_z = _height_to_normal_gl(h_z, strength=3.6)
    ao_z = np.clip(0.86 + (h_z - 0.5) * 0.30, 0.58, 1.0)
    rgh_z = np.clip((0.76 + (1.0 - n_f2) * 0.14 + frost_soil * 0.14) * m_frost + (0.78 + (n_z - 0.5) * 0.08) * (1.0 - m_frost), 0.55, 0.96)
    met_z = np.full((sz, sz), 0.02, dtype=np.float32)
    orm_z = np.stack((ao_z, rgh_z, met_z), axis=-1)

    mats["z93_frost"] = (
        _save_rgba_png(alb_z, os.path.join(TEX_DIR, "pbr_z93_frost_alb.png"), "sRGB"),
        _save_rgba_png(orm_z, os.path.join(TEX_DIR, "pbr_z93_frost_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_z, os.path.join(TEX_DIR, "pbr_z93_frost_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 8. Mat_Telemetry_LED (512 x 256 — Warm Aviation Amber [left] + SCADA Green [right])
    # -----------------------------------------------------------------------
    print("[PBR 8/8] Synthesizing Mat_Telemetry_LED (dual-zone emissive atlas)...")
    ew, eh = 512, 256
    led_arr = np.zeros((eh, ew, 3), dtype=np.float32)
    led_arr[:, : ew // 2, :] = np.array([1.00, 0.56, 0.08], dtype=np.float32)
    led_arr[:, ew // 2 :, :] = np.array([0.18, 0.92, 0.42], dtype=np.float32)
    mats["led_img"] = _save_rgba_png(led_arr, os.path.join(TEX_DIR, "pbr_telemetry_led.png"), "sRGB")

    return mats


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> dict:
    """Creates EXACTLY 8 glTF-clean shared PBR materials (<= 8 budget!)."""
    ao_grp_tree = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, key: str, normal_str: float = 0.85, double_sided: bool = False):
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

    mats = {
        "gunmetal": make_pbr("Mat_Gunmetal_Skid_4K", "gunmetal", normal_str=0.88),
        "kapton": make_pbr("Mat_Quilted_Gold_MLI_4K", "kapton", normal_str=1.08),
        "al7075": make_pbr("Mat_Al7075_Derrick_2K", "al7075", normal_str=0.62),
        "cfrp_hose": make_pbr("Mat_CFRP_Hoses_2K", "cfrp_hose", normal_str=0.82),
        "stainless": make_pbr("Mat_Stainless_Wellhead_2K", "stainless", normal_str=0.55),
        "ochre": make_pbr("Mat_SafetyOchre_2K", "ochre", normal_str=0.80),
        "z93_frost": make_pbr("Mat_White_Z93_Frost_2K", "z93_frost", normal_str=1.00),
    }

    # 8th Material: Dual-Zone Emissive Telemetry & Aviation Obstruction Beacon
    m_led = bpy.data.materials.new(name="Mat_Telemetry_LED")
    m_led.use_nodes = True
    nt = m_led.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Emission Strength"].default_value = 2.4
    n_tex = nt.nodes.new("ShaderNodeTexImage")
    n_tex.image = tex_suite["led_img"]
    n_tex.location = (-280, 100)
    nt.links.new(n_tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n_tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["led"] = m_led

    return mats


# ---------------------------------------------------------------------------
# UV ATLAS REGIONS (100% SYNCED TO generate_stencils.ps1!)
# ---------------------------------------------------------------------------
# Mat_Gunmetal_Skid_4K
UV_GUN_ROD_BANNER = (0.005, 0.817, 0.495, 0.995)
UV_GUN_MROD_BANNER = (0.505, 0.817, 0.995, 0.995)
UV_GUN_PANEL = (0.005, 0.567, 0.495, 0.808)
UV_GUN_GAUGE_P = (0.036, 0.614, 0.214, 0.792)
UV_GUN_GAUGE_T = (0.286, 0.614, 0.464, 0.792)
UV_GUN_TO_HAB = (0.505, 0.692, 0.995, 0.808)
UV_GUN_WARN = (0.505, 0.567, 0.995, 0.684)
UV_GUN_CLEAN = (0.02, 0.27, 0.98, 0.54)
UV_GUN_DUSTY = (0.02, 0.02, 0.98, 0.22)

# Mat_Quilted_Gold_MLI_4K
UV_KAP_GOLD_CLEAN = (0.02, 0.25, 0.98, 0.54)
UV_KAP_GOLD_ROD = (0.025, 0.574, 0.475, 0.826)
UV_KAP_GOLD_MROD = (0.525, 0.574, 0.975, 0.826)
UV_KAP_SILV_HAB = (0.02, 0.04, 0.48, 0.185)
UV_KAP_SILV_SAB = (0.52, 0.04, 0.98, 0.185)
UV_KAP_SILV_CLEAN = (0.02, 0.004, 0.48, 0.032)

# Mat_Al7075_Derrick_2K
UV_AL_CLEAN = (0.04, 0.30, 0.96, 0.96)
UV_AL_DUSTY = (0.04, 0.02, 0.96, 0.22)

# Mat_CFRP_Hoses_2K
UV_CFRP = (0.04, 0.60, 0.96, 0.96)
UV_PTFE = (0.02, 0.27, 0.48, 0.53)
UV_UMB_HOSE = (0.52, 0.27, 0.98, 0.53)
UV_BORE_DARK = (0.04, 0.04, 0.96, 0.20)

# Mat_Stainless_Wellhead_2K
UV_SS_CLEAN = (0.04, 0.26, 0.96, 0.96)
UV_BRASS = (0.04, 0.02, 0.96, 0.20)

# Mat_SafetyOchre_2K
UV_OCH_HAZ = (0.02, 0.76, 0.98, 0.98)
UV_OCH_GLYCOL = (0.012, 0.448, 0.488, 0.738)
UV_OCH_TOPDRIVE = (0.512, 0.448, 0.988, 0.738)
UV_OCH_CLEAN = (0.02, 0.04, 0.98, 0.42)

# Mat_White_Z93_Frost_2K
UV_FROST = (0.04, 0.52, 0.96, 0.98)
UV_FROST_TOP = (0.04, 0.66, 0.96, 0.98)
UV_Z93_LID = (0.02, 0.02, 0.98, 0.48)
UV_Z93_CLEAN = (0.05, 0.03, 0.95, 0.09)

# Mat_Telemetry_LED
UV_LED_AMBER = (0.05, 0.05, 0.45, 0.95)
UV_LED_GREEN = (0.55, 0.05, 0.95, 0.95)


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE AEROSPACE PRIMITIVES
# ---------------------------------------------------------------------------
def _set_uv_rect(bm: bmesh.types.BMesh, faces, uv_box: tuple[float, float, float, float]):
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    du, dv = u1 - u0, v1 - v0
    if not faces:
        return
    xs = [v.co.x for f in faces for v in f.verts]
    ys = [v.co.y for f in faces for v in f.verts]
    zs = [v.co.z for f in faces for v in f.verts]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    minz, maxz = min(zs), max(zs)
    rx = max(maxx - minx, 1e-4)
    ry = max(maxy - miny, 1e-4)
    rz = max(maxz - minz, 1e-4)
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if ax >= ay and ax >= az:
                lu, lv = (co.y - miny) / ry, (co.z - minz) / rz
            elif ay >= ax and ay >= az:
                lu, lv = (co.x - minx) / rx, (co.z - minz) / rz
            else:
                lu, lv = (co.x - minx) / rx, (co.y - miny) / ry
            loop[uv_layer].uv = (u0 + lu * du, v0 + lv * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    bevel: float = 0.0,
    rot_m: Matrix | None = None,
):
    before_faces = set(bm.faces)
    mat = Matrix.Translation(gvec(*center_g))
    if rot_m is not None:
        mat = mat @ rot_m
    scale_m = Matrix.Diagonal((size_g[0], size_g[2], size_g[1], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ scale_m)
    faces = [f for f in bm.faces if f not in before_faces]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        faces = [f for f in bm.faces if f not in before_faces]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    _set_uv_rect(bm, faces, uv_box)
    return faces


def add_stencil_quad(
    bm: bmesh.types.BMesh,
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
):
    """Crisp non-mirrored planar stencil quad with exact UV corners (BL, BR, TR, TL)."""
    uv_layer = bm.loops.layers.uv.verify()
    v0 = bm.verts.new(gvec(*p_bl))
    v1 = bm.verts.new(gvec(*p_br))
    v2 = bm.verts.new(gvec(*p_tr))
    v3 = bm.verts.new(gvec(*p_tl))
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = mat_idx
    f.smooth = False
    u0, v_0, u1, v_1 = uv_box
    for loop, uv in zip(f.loops, [(u0, v_0), (u1, v_0), (u1, v_1), (u0, v_1)]):
        loop[uv_layer].uv = uv
    return f


def add_curved_cyl_stencil(
    bm: bmesh.types.BMesh,
    center_xz: tuple[float, float],
    y0: float,
    y1: float,
    radius: float,
    center_ang_deg: float,
    arc_deg: float,
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
):
    """Wraps a non-mirrored curved stencil arc seamlessly around a vertical cylinder!
    Decreasing angle (center + arc/2 -> center - arc/2) sweeps left-to-right from outside viewer!
    """
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    cx, cz = center_xz
    a_start = math.radians(center_ang_deg + arc_deg * 0.5)
    a_end = math.radians(center_ang_deg - arc_deg * 0.5)
    bot_verts = []
    top_verts = []
    for i in range(segs + 1):
        t = i / float(segs)
        ang = a_start + (a_end - a_start) * t
        px = cx + math.cos(ang) * radius
        pz = cz + math.sin(ang) * radius
        bot_verts.append(bm.verts.new(gvec(px, y0, pz)))
        top_verts.append(bm.verts.new(gvec(px, y1, pz)))
    for i in range(segs):
        t0 = i / float(segs)
        t1 = (i + 1) / float(segs)
        f = bm.faces.new((bot_verts[i], bot_verts[i + 1], top_verts[i + 1], top_verts[i]))
        f.material_index = mat_idx
        f.smooth = True
        ua = u0 + (u1 - u0) * t0
        ub = u0 + (u1 - u0) * t1
        for loop, uv in zip(f.loops, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)]):
            loop[uv_layer].uv = uv


def add_cyl_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    cap: bool = True,
    smooth: bool = True,
):
    a = gvec(*p0_g)
    b = gvec(*p1_g)
    vec = b - a
    length = vec.length
    if length < 1e-5:
        return []
    mid = (a + b) * 0.5
    z_axis = vec.normalized()
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(z_axis)
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat,
    )
    vset = set(ret["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    du, dv = u1 - u0, v1 - v0
    inv_m = mat.inverted()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
        for loop in f.loops:
            lco = inv_m @ loop.vert.co
            ang = (math.atan2(lco.y, lco.x) / math.tau) + 0.5
            t = (lco.z / length) + 0.5
            loop[uv_layer].uv = (u0 + ang * du, v0 + float(np.clip(t, 0.0, 1.0)) * dv)
    return faces


def add_sphere_node(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radius: float,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    u_segs: int = 8,
    v_rings: int = 6,
    scale_g: tuple[float, float, float] = (1.0, 1.0, 1.0),
):
    mat = Matrix.Translation(gvec(*center_g)) @ Matrix.Diagonal((scale_g[0], scale_g[2], scale_g[1], 1.0))
    ret = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_rings, radius=radius, matrix=mat)
    vset = set(ret["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True
    _set_uv_rect(bm, faces, uv_box)
    return faces


def add_torus_ring(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    axis_g: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    major_segs: int,
    minor_segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
):
    """Builds a clean procedural torus ring aligned around axis_g (e.g. hose coil, valve wheel, pulley rim)."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    ax = Vector(axis_g).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(ax.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u_dir = ax.cross(ref).normalized()
    v_dir = ax.cross(u_dir).normalized()
    c = Vector(center_g)

    rings = []
    for i in range(major_segs):
        theta = (i / float(major_segs)) * math.tau
        rad_dir = u_dir * math.cos(theta) + v_dir * math.sin(theta)
        ring_center = c + rad_dir * major_r
        ring_verts = []
        for j in range(minor_segs):
            phi = (j / float(minor_segs)) * math.tau
            p_g = ring_center + (rad_dir * math.cos(phi) + ax * math.sin(phi)) * minor_r
            ring_verts.append(bm.verts.new(gvec(p_g.x, p_g.y, p_g.z)))
        rings.append(ring_verts)

    for i in range(major_segs):
        ni = (i + 1) % major_segs
        ua = u0 + (u1 - u0) * (i / float(major_segs))
        ub = u0 + (u1 - u0) * ((i + 1) / float(major_segs))
        for j in range(minor_segs):
            nj = (j + 1) % minor_segs
            va = v0 + (v1 - v0) * (j / float(minor_segs))
            vb = v0 + (v1 - v0) * ((j + 1) / float(minor_segs))
            f = bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                loop[uv_layer].uv = uv


def add_tube_path(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    cap_ends: bool = True,
):
    """Sweeps a smooth continuous circular tube along a 3D Godot polyline (zero elbow cracks!)."""
    if len(pts_g) < 2:
        return
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    vecs = [Vector(p) for p in pts_g]
    n = len(vecs)
    rings = []
    prev_u = None
    total_len = sum((vecs[i + 1] - vecs[i]).length for i in range(n - 1))
    cum_len = 0.0
    ts = [0.0]

    for i in range(n):
        if i == 0:
            tang = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            tang = (vecs[-1] - vecs[-2]).normalized()
        else:
            t_in = (vecs[i] - vecs[i - 1]).normalized()
            t_out = (vecs[i + 1] - vecs[i]).normalized()
            tang = (t_in + t_out)
            tang = tang.normalized() if tang.length > 1e-5 else t_in
            cum_len += (vecs[i] - vecs[i - 1]).length
            ts.append(cum_len / max(total_len, 1e-5))
        if i == n - 1 and n > 1:
            cum_len += (vecs[-1] - vecs[-2]).length
            ts.append(1.0)

        if prev_u is None:
            ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            u_ax = tang.cross(ref).normalized()
        else:
            u_ax = prev_u - tang * prev_u.dot(tang)
            if u_ax.length < 1e-5:
                ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.9 else Vector((1.0, 0.0, 0.0))
                u_ax = tang.cross(ref)
            u_ax.normalize()
        v_ax = tang.cross(u_ax).normalized()
        prev_u = u_ax

        ring = []
        for j in range(segs):
            phi = (j / float(segs)) * math.tau
            p = vecs[i] + (u_ax * math.cos(phi) + v_ax * math.sin(phi)) * radius
            ring.append(bm.verts.new(gvec(p.x, p.y, p.z)))
        rings.append(ring)

    for i in range(n - 1):
        va = v0 + (v1 - v0) * ts[i]
        vb = v0 + (v1 - v0) * ts[i + 1]
        for j in range(segs):
            nj = (j + 1) % segs
            ua = u0 + (u1 - u0) * (j / float(segs))
            ub = u0 + (u1 - u0) * ((j + 1) / float(segs))
            f = bm.faces.new((rings[i][j], rings[i][nj], rings[i + 1][nj], rings[i + 1][j]))
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                loop[uv_layer].uv = uv

    if cap_ends:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx


def _bezier_pts(p0, p1, p2, p3, steps: int = 10) -> list[tuple[float, float, float]]:
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        omt = 1.0 - t
        p = (omt ** 3) * v0 + 3.0 * (omt ** 2) * t * v1 + 3.0 * omt * (t ** 2) * v2 + (t ** 3) * v3
        pts.append((p.x, p.y, p.z))
    return pts


def add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos_g: tuple[float, float, float],
    axis_g: tuple[float, float, float],
    radius: float,
    height: float,
    mat_idx: int,
    uv_box: tuple[float, float, float, float] = UV_SS_CLEAN,
):
    ax = Vector(axis_g).normalized()
    p1 = (pos_g[0] + ax.x * height, pos_g[1] + ax.y * height, pos_g[2] + ax.z * height)
    add_cyl_between(bm, pos_g, p1, radius, radius, 6, mat_idx, uv_box, cap=True, smooth=False)


def add_disc_dial(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    up_g: tuple[float, float, float],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
):
    """Creates a crisp circular gauge dial disc with exact upright planar UV mapping."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    ur, vr = (u1 - u0) * 0.5, (v1 - v0) * 0.5
    nrm = Vector(normal_g).normalized()
    up = Vector(up_g).normalized()
    # Viewer looks along -nrm, so viewer's right = (-nrm) x up = up x nrm
    right = up.cross(nrm).normalized()
    up = nrm.cross(right).normalized()
    c = Vector(center_g)
    vc_vert = bm.verts.new(gvec(c.x, c.y, c.z))
    rim = []
    uvs = []
    for i in range(segs):
        ang = (i / float(segs)) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        p = c + (right * ca + up * sa) * radius
        rim.append(bm.verts.new(gvec(p.x, p.y, p.z)))
        uvs.append((uc + ca * ur, vc + sa * vr))
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((vc_vert, rim[i], rim[ni]))
        f.material_index = mat_idx
        f.smooth = False
        for loop, uv in zip(f.loops, [(uc, vc), uvs[i], uvs[ni]]):
            loop[uv_layer].uv = uv


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_e: Euler | None = None,
) -> bpy.types.Object:
    closed_faces = [f for f in bm.faces if all(len(e.link_faces) >= 2 for e in f.edges)]
    if closed_faces:
        bmesh.ops.recalc_face_normals(bm, faces=closed_faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = gvec(*loc_g)
    obj.rotation_mode = "YXZ"
    if rot_e is not None:
        obj.rotation_euler = rot_e
    return obj


def make_empty(
    name: str,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_e: Euler | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.20
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = gvec(*loc_g)
    obj.rotation_mode = "YXZ"
    if rot_e is not None:
        obj.rotation_euler = rot_e
    return obj


# ---------------------------------------------------------------------------
# PARAMETRIC HIGH-CRAFT RODWELL SUB-ASSEMBLIES (Drives BOTH Primary & Micro!)
# ---------------------------------------------------------------------------
def build_leveling_out_rigger(
    name: str,
    parent: bpy.types.Object,
    skid_upper_g: tuple[float, float, float],
    skid_deck_g: tuple[float, float, float],
    pad_center_g: tuple[float, float, float],
    pad_r: float,
    scale: float,
    mat_list: list,
    m_idx: dict,
    is_micro: bool = False,
):
    """Splayed telescoping titanium leveling outrigger + pleated PTFE dust boot + wide circular basalt-dusted sand-pad (y_min = 0.0000 m exact!)."""
    bm = bmesh.new()
    s = scale
    p_top = Vector(skid_upper_g)
    p_deck = Vector(skid_deck_g)
    p_pad = Vector(pad_center_g)  # y = 0.0000!

    # Ankle ball-joint sits right above the ribbed sand-pad dish
    pad_h = 0.062 * s
    p_ankle = Vector((p_pad.x, pad_h + 0.036 * s, p_pad.z))
    leg_dir = (p_ankle - p_top).normalized()
    leg_len = (p_ankle - p_top).length

    # 1. Wide Circular Basalt-Dusted Articulated Sand-Pad (bottom strictly at y = 0.0000 m!)
    pad_segs = 18 if not is_micro else 12
    add_cyl_between(bm, (p_pad.x, 0.0000, p_pad.z), (p_pad.x, pad_h * 0.55, p_pad.z), pad_r, pad_r * 0.96, pad_segs, m_idx["gunmetal"], UV_GUN_DUSTY)
    add_cyl_between(bm, (p_pad.x, pad_h * 0.55, p_pad.z), (p_pad.x, pad_h, p_pad.z), pad_r * 0.96, pad_r * 0.44, pad_segs, m_idx["al7075"], UV_AL_DUSTY)
    # 6 radial structural stiffening ribs on top of circular sand-pad
    n_ribs = 6 if not is_micro else 4
    for ri in range(n_ribs):
        ang = (ri / float(n_ribs)) * math.tau + 0.3
        r_in_p = Vector((p_pad.x + math.cos(ang) * pad_r * 0.25, pad_h * 0.95, p_pad.z + math.sin(ang) * pad_r * 0.25))
        r_out_p = Vector((p_pad.x + math.cos(ang) * pad_r * 0.90, pad_h * 0.52, p_pad.z + math.sin(ang) * pad_r * 0.90))
        add_cyl_between(bm, tuple(r_in_p), tuple(r_out_p), 0.016 * s, 0.012 * s, 5, m_idx["gunmetal"], UV_GUN_DUSTY, smooth=False)
    # Ankle clevis & spherical gimbal knuckle
    add_cyl_between(bm, (p_pad.x, pad_h * 0.85, p_pad.z), (p_pad.x, p_ankle.y + 0.015 * s, p_pad.z), 0.068 * s, 0.056 * s, 8 if is_micro else 10, m_idx["gunmetal"], UV_GUN_DUSTY)
    add_sphere_node(bm, tuple(p_ankle), 0.044 * s, m_idx["stainless"], UV_SS_CLEAN, u_segs=6 if is_micro else 8, v_rings=4 if is_micro else 6)

    # 2. Telescoping Splayed Titanium Outrigger Barrel + Safety-Ochre Collar + Pleated PTFE Bellows + Stainless Rod
    p_mid1 = p_top + leg_dir * (leg_len * 0.50)
    p_mid2 = p_top + leg_dir * (leg_len * 0.72)
    segs_t = 12 if not is_micro else 8
    # Upper anodized titanium outer barrel
    add_cyl_between(bm, tuple(p_top), tuple(p_mid1), 0.054 * s, 0.050 * s, segs_t, m_idx["al7075"], UV_AL_CLEAN)
    # Safety-ochre locking collar & chevron ring
    p_col0 = p_top + leg_dir * (leg_len * 0.43)
    p_col1 = p_top + leg_dir * (leg_len * 0.53)
    add_cyl_between(bm, tuple(p_col0), tuple(p_col1), 0.062 * s, 0.062 * s, segs_t, m_idx["ochre"], UV_OCH_CLEAN)
    # Pleated dark PTFE dust bellows (stacked corrugated rings!)
    n_pleats = 5 if not is_micro else 3
    p_segs = 10 if not is_micro else 7
    for pi in range(n_pleats):
        t0 = 0.53 + (0.20 * pi / n_pleats)
        t1 = 0.53 + (0.20 * (pi + 0.5) / n_pleats)
        t2 = 0.53 + (0.20 * (pi + 1.0) / n_pleats)
        add_cyl_between(bm, tuple(p_top + leg_dir * (leg_len * t0)), tuple(p_top + leg_dir * (leg_len * t1)), 0.046 * s, 0.058 * s, p_segs, m_idx["cfrp_hose"], UV_PTFE, cap=False)
        add_cyl_between(bm, tuple(p_top + leg_dir * (leg_len * t1)), tuple(p_top + leg_dir * (leg_len * t2)), 0.058 * s, 0.046 * s, p_segs, m_idx["cfrp_hose"], UV_PTFE, cap=False)
    # Lower polished stainless piston rod into spherical ankle
    add_cyl_between(bm, tuple(p_mid2), tuple(p_ankle), 0.032 * s, 0.030 * s, 8 if is_micro else 10, m_idx["stainless"], UV_SS_CLEAN)

    # 3. Skid-Corner A-Frame Mounting Post & Machined Hinge Clevis Yoke (ZERO sphere-tube z-fighting!)
    p_post_bot = Vector((p_top.x, p_deck.y - 0.04 * s, p_top.z))
    add_cyl_between(bm, tuple(p_post_bot), tuple(p_top), 0.044 * s, 0.042 * s, 8 if not is_micro else 6, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Clean beveled machined clevis yoke block enveloping top of barrel cleanly
    add_box(bm, tuple(p_top), (0.125 * s, 0.125 * s, 0.125 * s), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012 * s)
    add_cyl_between(bm, (p_top.x - 0.075 * s, p_top.y, p_top.z), (p_top.x + 0.075 * s, p_top.y, p_top.z), 0.020 * s, 0.020 * s, 8, m_idx["stainless"], UV_SS_CLEAN)
    # Lower triangulated brace strut from skid deck knuckle to mid-barrel collar
    p_brace_mid = p_top + leg_dir * (leg_len * 0.48)
    add_cyl_between(bm, tuple(p_deck), tuple(p_brace_mid), 0.028 * s, 0.026 * s, 6 if is_micro else 8, m_idx["al7075"], UV_AL_DUSTY)
    add_box(bm, tuple(p_deck), (0.095 * s, 0.085 * s, 0.095 * s), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008 * s)

    return finalize_mesh_obj(name, bm, mat_list, parent, (0.0, 0.0, 0.0))


def build_wellhead_frost_collar(
    parent: bpy.types.Object,
    pos_xz: tuple[float, float],
    r_outer: float,
    r_inner: float,
    height: float,
    mat_list: list,
    m_idx: dict,
    is_micro: bool = False,
):
    """Frosted, insulated cylindrical wellhead casing collar strictly flush at y_min = 0.0000 m!"""
    bm = bmesh.new()
    cx, cz = pos_xz
    segs = 28 if not is_micro else 20

    # 1. Ground-level basalt-dusted collar skirt (strictly flush y = 0.0000..0.042 m!)
    add_cyl_between(bm, (cx, 0.0000, cz), (cx, 0.038, cz), r_outer * 1.15, r_outer * 1.03, segs, m_idx["gunmetal"], UV_GUN_DUSTY, cap=True, smooth=True)

    # 2. Hollow Thick Sculpted Frosted Insulated Collar Ring (y = 0.0000 .. height)
    # Build custom multi-ring annular mesh with subtle organic frost-crystal contour & top bevel!
    uv_layer = bm.loops.layers.uv.verify()
    prof = [
        (r_outer * 1.02, 0.0000, 0.51),
        (r_outer * 1.04, height * 0.25, 0.58),
        (r_outer * 1.01, height * 0.78, 0.72),
        (r_outer * 0.94, height * 0.98, 0.80),
        ((r_outer + r_inner) * 0.52, height * 1.00, 0.86),
        (r_inner * 1.04, height * 0.96, 0.90),
        (r_inner * 1.00, height * 0.78, 0.94),
        (r_inner * 1.00, 0.012, 0.98),
    ]
    rings = []
    for ri, (rad_base, yy, vv) in enumerate(prof):
        ring_v = []
        for i in range(segs):
            ang = (i / float(segs)) * math.tau
            # Subtle crystalline frost faceting on outer/top rim (zero effect on y=0.0000 base!)
            bump = 0.0
            if 1 <= ri <= 5:
                bump = (0.009 * math.sin(ang * 7.0 + ri * 1.3) + 0.006 * math.cos(ang * 11.0 - ri)) * (r_outer / 0.31)
            r_cur = rad_base + bump
            y_cur = yy + (0.004 * math.sin(ang * 9.0) if ri in (3, 4, 5) else 0.0)
            y_cur = max(0.0000, y_cur)
            ring_v.append((bm.verts.new(gvec(cx + math.cos(ang) * r_cur, y_cur, cz + math.sin(ang) * r_cur)), vv))
        rings.append(ring_v)

    for ri in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            v00, vv0 = rings[ri][i]
            v10, _ = rings[ri][ni]
            v11, vv1 = rings[ri + 1][ni]
            v01, _ = rings[ri + 1][i]
            f = bm.faces.new((v00, v10, v11, v01))
            f.material_index = m_idx["z93_frost"]
            f.smooth = True
            ua = 0.04 + 0.92 * (i / float(segs))
            ub = 0.04 + 0.92 * ((i + 1) / float(segs))
            for loop, uv in zip(f.loops, [(ua, vv0), (ub, vv0), (ub, vv1), (ua, vv1)]):
                loop[uv_layer].uv = uv

    # 3. Recessed Brushed 316L Stainless Borehole Casing Sleeve + Bolted Inner Flange Ring
    add_cyl_between(bm, (cx, 0.006, cz), (cx, height * 0.88, cz), r_inner * 0.99, r_inner * 0.99, segs, m_idx["stainless"], UV_SS_CLEAN, cap=False, smooth=True)
    add_torus_ring(bm, (cx, height * 0.86, cz), (0.0, 1.0, 0.0), r_inner * 0.96, 0.013 * (r_outer / 0.31), segs, 6, m_idx["stainless"], UV_SS_CLEAN)
    # 8 recessed hex bolts around stainless casing collar rim
    n_bolts = 8 if not is_micro else 6
    for bi in range(n_bolts):
        ang = (bi / float(n_bolts)) * math.tau
        bx = cx + math.cos(ang) * (r_inner * 1.06)
        bz = cz + math.sin(ang) * (r_inner * 1.06)
        add_hex_bolt(bm, (bx, height * 0.92, bz), (0.0, 1.0, 0.0), 0.011, 0.014, m_idx["stainless"], UV_SS_CLEAN)

    # 4. Dark Shadowed Borehole Cavity Floor Plate (strictly at y = 0.002 m — ZERO negative y!)
    add_cyl_between(bm, (cx, 0.002, cz), (cx, 0.010, cz), r_inner * 0.98, r_inner * 0.98, segs, m_idx["cfrp_hose"], UV_BORE_DARK, cap=True, smooth=False)

    # 5. Compact Stainless Vapor Relief Bonnet & Telemetry Sensor Boss on Rear Rim (+X/-Z)
    vx = cx + r_outer * 0.82
    vz = cz - r_outer * 0.48
    add_cyl_between(bm, (vx, height * 0.55, vz), (vx, height + 0.11, vz), 0.026, 0.022, 8, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm, (vx, height + 0.11, vz), (vx, height + 0.15, vz), 0.034, 0.028, 8, m_idx["stainless"], UV_BRASS)

    return finalize_mesh_obj("Wellhead_Casing_Frost", bm, mat_list, parent, (0.0, 0.0, 0.0))


def build_buffer_tank_gold_mli(
    name: str,
    parent: bpy.types.Object,
    center_xz: tuple[float, float],
    deck_y: float,
    radius: float,
    barrel_h: float,
    dome_h: float,
    is_micro: bool,
    mat_list: list,
    m_idx: dict,
):
    """Quilted Gold-Kapton MLI vertical meltwater buffer tank with procedural crinkle relief, Al straps, top fittings & crisp 4K foil stencils."""
    bm = bmesh.new()
    cx, cz = center_xz
    y_bot_dome = deck_y + 0.08
    y_cyl0 = y_bot_dome + dome_h * 0.65
    y_cyl1 = y_cyl0 + barrel_h
    y_top_dome = y_cyl1 + dome_h

    # 1. Heavy Dark Gunmetal 4-Legged Tank Cradle Ring cleanly OUTSIDE lower dome shoulder (ZERO dome clipping!)
    cradle_y = y_cyl0 - dome_h * 0.14
    cradle_r = radius * 0.99
    ring_segs = 24 if not is_micro else 18
    add_torus_ring(bm, (cx, cradle_y, cz), (0.0, 1.0, 0.0), cradle_r, 0.028 if not is_micro else 0.020, ring_segs, 6, m_idx["gunmetal"], UV_GUN_CLEAN)
    for li in range(4):
        ang = math.radians(45.0 + li * 90.0)
        px = cx + math.cos(ang) * cradle_r
        pz = cz + math.sin(ang) * cradle_r
        add_cyl_between(bm, (px, deck_y, pz), (px, cradle_y + 0.01, pz), 0.036 if not is_micro else 0.026, 0.032 if not is_micro else 0.024, 8, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_box(bm, (px, deck_y + 0.015, pz), (0.11, 0.03, 0.11) if not is_micro else (0.08, 0.025, 0.08), m_idx["gunmetal"], UV_GUN_CLEAN)

    # 2. Procedurally Crinkled Quilted Gold-Kapton MLI Tank Shell (Cylindrical Barrel + Torispherical Top/Bottom Domes)
    uv_layer = bm.loops.layers.uv.verify()
    r_segs = 32 if not is_micro else 20
    # Build vertical profile (r, y, v_uv) from bottom pole to top pole
    profile = []
    # Bottom dome (4 steps)
    for k in range(5):
        a = -math.pi * 0.5 + (k / 4.0) * (math.pi * 0.5)
        r_p = max(0.015, math.cos(a) * radius)
        y_p = y_cyl0 + math.sin(a) * (dome_h * 0.65)
        profile.append((r_p, y_p, 0.25 + 0.06 * (k / 4.0), False))
    # Main cylindrical barrel (12 steps with gentle organic MLI foil pillowing!)
    n_b = 12 if not is_micro else 6
    for k in range(1, n_b):
        t = k / float(n_b)
        y_p = y_cyl0 + barrel_h * t
        profile.append((radius, y_p, 0.31 + 0.18 * t, True))
    # Top dome (5 steps)
    for k in range(6):
        a = (k / 5.0) * (math.pi * 0.5)
        r_p = max(0.015, math.cos(a) * radius)
        y_p = y_cyl1 + math.sin(a) * dome_h
        profile.append((r_p, y_p, 0.49 + 0.05 * (k / 5.0), False))

    rings = []
    for ri, (r_base, yy, vv, allow_crinkle) in enumerate(profile):
        ring_v = []
        for i in range(r_segs):
            ang = (i / float(r_segs)) * math.tau
            # Subtle geometric MLI pillow & seam crinkle (kept <= 0.0075 m so stencil wrap sits cleanly proud!)
            dr = 0.0
            if allow_crinkle:
                dr = (0.0055 * math.sin(ang * 6.0 + ri * 1.15) + 0.0035 * math.cos(ang * 10.0 - ri * 0.9)) * (radius / 0.62)
            r_cur = r_base + dr
            ring_v.append((bm.verts.new(gvec(cx + math.cos(ang) * r_cur, yy, cz + math.sin(ang) * r_cur)), vv))
        rings.append(ring_v)

    for ri in range(len(rings) - 1):
        for i in range(r_segs):
            ni = (i + 1) % r_segs
            v00, vv0 = rings[ri][i]
            v10, _ = rings[ri][ni]
            v11, vv1 = rings[ri + 1][ni]
            v01, _ = rings[ri + 1][i]
            f = bm.faces.new((v00, v10, v11, v01))
            f.material_index = m_idx["kapton"]
            f.smooth = True
            ua = 0.02 + 0.96 * (i / float(r_segs))
            ub = 0.02 + 0.96 * ((i + 1) / float(r_segs))
            for loop, uv in zip(f.loops, [(ua, vv0), (ub, vv0), (ub, vv1), (ua, vv1)]):
                loop[uv_layer].uv = uv

    # 3. Brushed Anodized-Aluminum Retention Band Straps (Upper & Lower shoulders — zero stencil overlap!)
    strap_fracs = (0.10, 0.90) if not is_micro else (0.12, 0.88)
    for sf in strap_fracs:
        sy = y_cyl0 + barrel_h * sf
        sh = 0.046 if not is_micro else 0.034
        add_cyl_between(bm, (cx, sy - sh * 0.5, cz), (cx, sy + sh * 0.5, cz), radius + 0.018, radius + 0.018, r_segs, m_idx["al7075"], UV_AL_CLEAN, cap=False, smooth=True)
        # Tension buckle blocks on -Z and +Z sides
        for bang_deg in (-90.0, 90.0):
            ba = math.radians(bang_deg)
            bx = cx + math.cos(ba) * (radius + 0.026)
            bz = cz + math.sin(ba) * (radius + 0.026)
            add_box(bm, (bx, sy, bz), (0.09, sh * 1.25, 0.036), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.005)

    # 4. Crisp Curved 4K Foil-Printed Stencils (MERIDIAN // WTR-ROD-01 · 1500 L H2O / WTR-MROD-01 · 500 L H2O)
    #    Positioned strictly between upper & lower straps at radius + 0.015 (zero z-fighting or crinkle poke!)
    st_uv = UV_KAP_GOLD_MROD if is_micro else UV_KAP_GOLD_ROD
    st_y0 = y_cyl0 + barrel_h * 0.20
    st_y1 = y_cyl0 + barrel_h * 0.80
    for center_deg in (-105.0, 45.0):
        add_curved_cyl_stencil(bm, (cx, cz), st_y0, st_y1, radius + 0.015, center_deg, 88.0, 14, m_idx["kapton"], st_uv)

    # 5. Top Polar Stainless Manway Collar, Pressure-Relief Valve & Level Sensor Stalk
    add_cyl_between(bm, (cx, y_top_dome - 0.03, cz), (cx, y_top_dome + 0.05, cz), radius * 0.28, radius * 0.26, 14, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm, (cx, y_top_dome + 0.05, cz), (cx, y_top_dome + 0.14, cz), radius * 0.12, radius * 0.10, 10, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm, (cx + radius * 0.16, y_top_dome - 0.01, cz - radius * 0.08), (cx + radius * 0.16, y_top_dome + 0.18, cz - radius * 0.08), 0.024, 0.020, 8, m_idx["stainless"], UV_BRASS)
    add_cyl_between(bm, (cx - radius * 0.15, y_top_dome - 0.01, cz + radius * 0.09), (cx - radius * 0.15, y_top_dome + 0.12, cz + radius * 0.09), 0.030, 0.030, 8, m_idx["ochre"], UV_OCH_CLEAN)
    for bi in range(6):
        ang = (bi / 6.0) * math.tau
        add_hex_bolt(bm, (cx + math.cos(ang) * radius * 0.22, y_top_dome + 0.05, cz + math.sin(ang) * radius * 0.22), (0.0, 1.0, 0.0), 0.010, 0.014, m_idx["stainless"], UV_SS_CLEAN)

    return finalize_mesh_obj(name, bm, mat_list, parent, (0.0, 0.0, 0.0)), (cx, y_top_dome + 0.10, cz)


def build_glycol_heater_box(
    parent: bpy.types.Object,
    center_xz: tuple[float, float],
    deck_y: float,
    size_xyz: tuple[float, float, float],
    wellhead_xz: tuple[float, float],
    tank_xz: tuple[float, float],
    tank_r: float,
    is_micro: bool,
    mat_list: list,
    m_idx: dict,
):
    """Closed-loop Hot Glycol Circulation Heater/Pump Box matching Panel 3 of Stage 2 turnaround:
    dark gunmetal frame, safety-ochre cowl (HOT GLYCOL // GLACIAL RODWELL), Z-93 thermal cover,
    dual analog Bourdon pressure/temp gauges, 3D stacked brazed stainless plate heat exchanger,
    vertical stainless expansion accumulator, pressure regulator valve & braided glycol hoses!
    """
    bm = bmesh.new()
    cx, cz = center_xz
    wx, wy, wz = size_xyz
    y0 = deck_y + 0.03
    yc = y0 + wy * 0.5
    y1 = y0 + wy
    hx, hz = wx * 0.5, wz * 0.5

    # 1. Four Vibration-Isolation Feet bolted to Skid Deck
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_cyl_between(bm, (cx + sx * (hx - 0.06), deck_y, cz + sz * (hz - 0.06)), (cx + sx * (hx - 0.06), y0 + 0.01, cz + sz * (hz - 0.06)), 0.032, 0.028, 8, m_idx["cfrp_hose"], UV_BORE_DARK)

    # 2. Rugged Beveled Dark Gunmetal Main Chassis + Safety-Ochre Side/End Cowl Panels
    add_box(bm, (cx, yc, cz), (wx, wy, wz), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.024)
    # Recessed dark front (-Z) instrument & HX service bay frame
    add_box(bm, (cx, yc, cz - hz + 0.012), (wx - 0.07, wy - 0.07, 0.032), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
    # Safety-ochre wrap cowl panels on -X (wellhead side) & +X (tank side) + rear
    add_box(bm, (cx - hx - 0.006, yc, cz), (0.020, wy - 0.06, wz - 0.06), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.006)
    add_box(bm, (cx + hx + 0.006, yc, cz), (0.020, wy - 0.06, wz - 0.06), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.006)

    # Crisp HOT GLYCOL // GLACIAL RODWELL stencils on BOTH -X and +X safety-ochre side panels!
    py0, py1 = y0 + 0.08, y1 - 0.08
    pz0, pz1 = cz - hz + 0.06, cz + hz - 0.06
    # -X face (outward -X: BL=(x, y0, z0), BR=(x, y0, z1), TR=(x, y1, z1), TL=(x, y1, z0))
    add_stencil_quad(bm, (cx - hx - 0.018, py0, pz0), (cx - hx - 0.018, py0, pz1), (cx - hx - 0.018, py1, pz1), (cx - hx - 0.018, py1, pz0), m_idx["ochre"], UV_OCH_GLYCOL)
    # +X face (outward +X: BL=(x, y0, z1), BR=(x, y0, z0), TR=(x, y1, z0), TL=(x, y1, z1))
    add_stencil_quad(bm, (cx + hx + 0.018, py0, pz1), (cx + hx + 0.018, py0, pz0), (cx + hx + 0.018, py1, pz0), (cx + hx + 0.018, py1, pz1), m_idx["ochre"], UV_OCH_GLYCOL)
    # Top Matte-White Z-93 Thermal Cover Lid + Stencil
    add_box(bm, (cx, y1 + 0.016, cz), (wx - 0.04, 0.032, wz - 0.04), m_idx["z93_frost"], UV_Z93_CLEAN, bevel=0.008)
    # Top upward (+Y) stencil quad facing +Y (looking down from -Z: left=-X, right=+X, top=+Z)
    # Check cross product in Blender: (v1-v0)=(+X), (v3-v0)=(-Y_b = +Z_g) -> (+X) x (-Y_b) = -Z_b = -Y_g!
    # So for +Y upward normal: BL=(-X, y, +Z), BR=(+X, y, +Z), TR=(+X, y, -Z), TL=(-X, y, -Z) -> (+X) x (+Y_b) = +Z_b = +Y_g!
    ty = y1 + 0.034
    add_stencil_quad(bm, (cx - hx + 0.04, ty, cz + hz - 0.04), (cx + hx - 0.04, ty, cz + hz - 0.04), (cx + hx - 0.04, ty, cz - hz + 0.04), (cx - hx + 0.04, ty, cz - hz + 0.04), m_idx["z93_frost"], UV_Z93_LID)

    # 3. Front (-Z) Hero Instrumentation Bay: Dual Analog Bourdon Gauges + Brazed Plate Heat Exchanger + Accumulator + Valve!
    fz = cz - hz - 0.005
    # Upper front instrument faceplate (-Z outward: BL=(+X, y0, fz), BR=(-X, y0, fz)...)
    # Let's place crisp CAUTION // HOT GLYCOL brow strip at top of front face
    add_stencil_quad(
        bm,
        (cx + hx - 0.05, y1 - 0.105, fz - 0.004),
        (cx - hx + 0.05, y1 - 0.105, fz - 0.004),
        (cx - hx + 0.05, y1 - 0.025, fz - 0.004),
        (cx + hx - 0.05, y1 - 0.025, fz - 0.004),
        m_idx["gunmetal"],
        UV_GUN_WARN,
    )

    # Analog Bourdon Pressure & Temperature Gauges (physical 3D stainless bezel cylinders + crisp 4K dial faces!)
    g_r = 0.068 if not is_micro else 0.052
    g_y = y0 + wy * 0.64
    gauge_specs = [
        (cx - wx * 0.08, UV_GUN_GAUGE_P),
        (cx + wx * 0.16, UV_GUN_GAUGE_T),
    ] if not is_micro else [(cx + wx * 0.05, UV_GUN_GAUGE_P)]
    for gx_g, guv in gauge_specs:
        add_cyl_between(bm, (gx_g, g_y, fz + 0.01), (gx_g, g_y, fz - 0.034), g_r * 1.10, g_r * 1.06, 16, m_idx["stainless"], UV_SS_CLEAN)
        add_disc_dial(bm, (gx_g, g_y, fz - 0.036), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0), g_r * 0.96, 16, m_idx["gunmetal"], guv)

    # Tiny green SCADA ONLINE status LED right beside the gauges
    add_cyl_between(bm, (cx + hx - 0.09, g_y + 0.03, fz + 0.005), (cx + hx - 0.09, g_y + 0.03, fz - 0.018), 0.014, 0.012, 8, m_idx["led"], UV_LED_GREEN)

    # Vertical Brushed Stainless Cylindrical Glycol Accumulator / Expansion Vessel (Front-Left of box)
    acc_x = cx - hx + 0.10
    acc_z = fz - 0.048
    acc_r = 0.052 if not is_micro else 0.038
    add_cyl_between(bm, (acc_x, y0 + 0.08, acc_z), (acc_x, y1 - 0.14, acc_z), acc_r, acc_r, 14, m_idx["stainless"], UV_SS_CLEAN)
    add_sphere_node(bm, (acc_x, y1 - 0.14, acc_z), acc_r, m_idx["stainless"], UV_SS_CLEAN, u_segs=10, v_rings=6, scale_g=(1.0, 0.55, 1.0))
    add_sphere_node(bm, (acc_x, y0 + 0.08, acc_z), acc_r, m_idx["stainless"], UV_SS_CLEAN, u_segs=10, v_rings=6, scale_g=(1.0, 0.55, 1.0))
    # Dual clamp straps securing accumulator to pump box
    for cy_s in (y0 + 0.16, y1 - 0.22):
        add_box(bm, (acc_x, cy_s, acc_z + 0.025), (acc_r * 2.25, 0.026, acc_r * 1.45), m_idx["gunmetal"], UV_GUN_CLEAN)

    # 3D Stacked Brazed Stainless Plate Heat Exchanger (alternating bright SS fins + recessed dark thermal gaskets!)
    hx_x = cx + 0.02
    hx_y = y0 + 0.16
    hx_z = fz - 0.055
    hx_w = 0.24 if not is_micro else 0.16
    hx_h = 0.17 if not is_micro else 0.13
    n_plates = 9 if not is_micro else 6
    # Dark recessed core block behind the fin stack for high-contrast shadow depth
    add_box(bm, (hx_x, hx_y, hx_z), (hx_w * 0.90, hx_h * 0.90, 0.072), m_idx["gunmetal"], UV_GUN_CLEAN)
    for pi in range(n_plates):
        pz_p = hx_z + 0.042 - (0.084 * pi / max(1, n_plates - 1))
        thick = 0.010 if (pi == 0 or pi == n_plates - 1) else 0.0042
        add_box(bm, (hx_x, hx_y, pz_p), (hx_w, hx_h, thick), m_idx["stainless"], UV_SS_CLEAN)
    # 4 corner threaded tie-rods & brass manifold unions
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_cyl_between(bm, (hx_x + sx * (hx_w * 0.44), hx_y + sy * (hx_h * 0.42), hx_z + 0.054), (hx_x + sx * (hx_w * 0.44), hx_y + sy * (hx_h * 0.42), hx_z - 0.056), 0.008, 0.008, 6, m_idx["stainless"], UV_BRASS)
    # Manifold pipes linking Accumulator -> Plate HX -> Pressure Regulator Valve
    add_cyl_between(bm, (acc_x, y0 + 0.12, acc_z), (hx_x - hx_w * 0.45, y0 + 0.12, hx_z), 0.018, 0.018, 8, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm, (acc_x, y0 + 0.21, acc_z), (hx_x - hx_w * 0.45, y0 + 0.21, hx_z), 0.016, 0.016, 8, m_idx["stainless"], UV_BRASS)

    # Pressure Regulator Valve & Spoked Safety-Ochre Handwheel (Lower-Right Front)
    vx = cx + hx - 0.11
    vy = y0 + 0.17
    vz = fz - 0.045
    add_cyl_between(bm, (hx_x + hx_w * 0.45, vy, hx_z), (vx, vy, vz), 0.020, 0.020, 8, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm, (vx, vy, vz + 0.03), (vx, vy, vz - 0.045), 0.024, 0.020, 8, m_idx["stainless"], UV_BRASS)
    add_torus_ring(bm, (vx, vy, vz - 0.048), (0.0, 0.0, 1.0), 0.050 if not is_micro else 0.038, 0.009, 12, 6, m_idx["ochre"], UV_OCH_CLEAN)
    for sp in range(3):
        sa = (sp / 3.0) * math.tau
        p_s0 = (vx - math.cos(sa) * 0.045, vy - math.sin(sa) * 0.045, vz - 0.048)
        p_s1 = (vx + math.cos(sa) * 0.045, vy + math.sin(sa) * 0.045, vz - 0.048)
        add_cyl_between(bm, p_s0, p_s1, 0.006, 0.006, 6, m_idx["ochre"], UV_OCH_CLEAN)

    # 4. Real Sweeping Armored Braided Glycol Hoses routed LOW along deck edge (100% clear of HOT GLYCOL stencil!)
    whx, whz = wellhead_xz
    h_segs = 8 if not is_micro else 6
    # Supply hose: exits lower-left stainless accumulator port -> sweeps low along skid deck -> wellhead coaxial lance!
    pts_sup = _bezier_pts(
        (acc_x - acc_r * 0.85, y0 + 0.14, acc_z),
        (acc_x - 0.34, deck_y + 0.06, acc_z - 0.04),
        (whx + 0.32, 0.16, whz - 0.42),
        (whx + 0.07, 0.40 if not is_micro else 0.30, whz - 0.08),
        steps=10 if not is_micro else 7,
    )
    add_tube_path(bm, pts_sup, 0.021 if not is_micro else 0.015, h_segs, m_idx["cfrp_hose"], UV_UMB_HOSE)
    # Return hose: parallel lower braided return line exiting accumulator base
    pts_ret = _bezier_pts(
        (acc_x - acc_r * 0.60, y0 + 0.06, acc_z + 0.02),
        (acc_x - 0.38, deck_y - 0.02, acc_z + 0.08),
        (whx + 0.28, 0.09, whz - 0.32),
        (whx + 0.02, 0.23 if not is_micro else 0.19, whz - 0.11),
        steps=10 if not is_micro else 7,
    )
    add_tube_path(bm, pts_ret, 0.019 if not is_micro else 0.014, h_segs, m_idx["cfrp_hose"], UV_PTFE)
    # Heated Glycol Loop Jumper into Gold-MLI Buffer Tank Lower Heat-Exchange Port
    tx, tz = tank_xz
    pts_tk = _bezier_pts(
        (cx + hx, y0 + 0.24, cz + 0.08),
        (cx + hx + 0.14, y0 + 0.28, cz + 0.14),
        (tx - tank_r - 0.06, y0 + 0.34, tz - 0.10),
        (tx - tank_r * 0.94, y0 + 0.34, tz - 0.14),
        steps=6,
    )
    add_tube_path(bm, pts_tk, 0.021 if not is_micro else 0.015, 8, m_idx["stainless"], UV_SS_CLEAN)

    return finalize_mesh_obj("GlycolHeater_PumpSkid", bm, mat_list, parent, (0.0, 0.0, 0.0))


def build_umbilical_reel(
    parent: bpy.types.Object,
    pivot_g: tuple[float, float, float],
    deck_y: float,
    drum_r: float,
    drum_w: float,
    wellhead_xz: tuple[float, float],
    is_micro: bool,
    mat_list: list,
    m_idx: dict,
):
    """Motorized downhole umbilical hose reel: fixed A-frame stanchions + motor on SkidBase_Frame,
    plus articulated rotating UmbilicalReel_Drum (rotates Z!) with physical multi-turn armored cable coils!
    """
    px, py, pz = pivot_g
    hw = drum_w * 0.5

    # 1. Stationary Stanchions, Drive Motor & Payout Fairlead Guide (child of SkidBase_Frame)
    bm_st = bmesh.new()
    for sz in (-1.0, 1.0):
        fz = pz + sz * (hw + 0.045)
        # Welded A-frame pillow-block stanchion legs resting cleanly on deck_y
        add_cyl_between(bm_st, (px - drum_r * 0.72, deck_y, fz), (px, py, fz), 0.028 if not is_micro else 0.020, 0.024 if not is_micro else 0.018, 8, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_cyl_between(bm_st, (px + drum_r * 0.72, deck_y, fz), (px, py, fz), 0.028 if not is_micro else 0.020, 0.024 if not is_micro else 0.018, 8, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_box(bm_st, (px, deck_y + 0.02, fz), (drum_r * 1.65, 0.04, 0.08), m_idx["gunmetal"], UV_GUN_CLEAN)
        add_cyl_between(bm_st, (px, py, fz - 0.03), (px, py, fz + 0.03), 0.068 if not is_micro else 0.048, 0.068 if not is_micro else 0.048, 12, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Side-mounted Safety-Ochre Electric Drive Gearmotor on +Z Stanchion
    mz0 = pz + hw + 0.075
    add_cyl_between(bm_st, (px, py, mz0), (px, py, mz0 + (0.18 if not is_micro else 0.13)), 0.085 if not is_micro else 0.062, 0.078 if not is_micro else 0.058, 12, m_idx["ochre"], UV_OCH_CLEAN)
    add_cyl_between(bm_st, (px, py, mz0 + (0.18 if not is_micro else 0.13)), (px, py, mz0 + (0.24 if not is_micro else 0.17)), 0.068 if not is_micro else 0.048, 0.062 if not is_micro else 0.045, 10, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Fairlead guide roller & sweeping payout umbilical cable -> frosted wellhead collar!
    fx = px - drum_r - 0.14
    fy = deck_y + 0.18
    add_box(bm_st, (fx, fy - 0.09, pz), (0.08, 0.18, 0.14), m_idx["gunmetal"], UV_GUN_CLEAN)
    add_cyl_between(bm_st, (fx, fy, pz - 0.06), (fx, fy, pz + 0.06), 0.026, 0.026, 10, m_idx["stainless"], UV_SS_CLEAN)
    whx, whz = wellhead_xz
    pts_pay = _bezier_pts(
        (px - drum_r * 0.60, py - drum_r * 0.58, pz),
        (fx - 0.08, fy + 0.04, pz - 0.06),
        (whx + 0.34, 0.36, whz + 0.36),
        (whx + 0.04, 0.24, whz + 0.10),
        steps=10,
    )
    add_tube_path(bm_st, pts_pay, 0.025 if not is_micro else 0.018, 8 if not is_micro else 6, m_idx["cfrp_hose"], UV_UMB_HOSE)
    finalize_mesh_obj("UmbilicalReel_Frame", bm_st, mat_list, parent, (0.0, 0.0, 0.0))

    # 2. Articulated Rotating UmbilicalReel_Drum (local origin at pivot_g, rotates cleanly around Z!)
    bm_d = bmesh.new()
    flange_segs = 24 if not is_micro else 14
    core_r = drum_r * 0.54
    # Center steel axle & hollow core drum
    add_cyl_between(bm_d, (0.0, 0.0, -hw - 0.06), (0.0, 0.0, hw + 0.06), 0.036 if not is_micro else 0.026, 0.036 if not is_micro else 0.026, 8 if is_micro else 10, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm_d, (0.0, 0.0, -hw), (0.0, 0.0, hw), core_r, core_r, 12 if is_micro else 16, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Twin Stamped Ribbed Circular End Flanges (+Z and -Z)
    n_fl_ribs = 6 if not is_micro else 4
    for sz in (-1.0, 1.0):
        fz = sz * hw
        add_cyl_between(bm_d, (0.0, 0.0, fz - 0.011), (0.0, 0.0, fz + 0.011), drum_r, drum_r, flange_segs, m_idx["al7075"], UV_AL_CLEAN)
        add_torus_ring(bm_d, (0.0, 0.0, fz), (0.0, 0.0, 1.0), drum_r * 0.96, 0.018 if not is_micro else 0.013, flange_segs, 5 if is_micro else 6, m_idx["gunmetal"], UV_GUN_CLEAN)
        # Radial structural stiffening ribs on outer flange face
        for ri in range(n_fl_ribs):
            ang = (ri / float(n_fl_ribs)) * math.tau
            p0 = (math.cos(ang) * core_r * 0.55, math.sin(ang) * core_r * 0.55, fz + sz * 0.014)
            p1 = (math.cos(ang) * drum_r * 0.90, math.sin(ang) * drum_r * 0.90, fz + sz * 0.014)
            add_cyl_between(bm_d, p0, p1, 0.012 if not is_micro else 0.009, 0.010 if not is_micro else 0.008, 5 if is_micro else 6, m_idx["gunmetal"], UV_GUN_CLEAN, smooth=False)

    # Multi-Turn Coiled Armored Umbilical Cable Wraps wound neatly across the drum!
    n_turns = 9 if not is_micro else 6
    coil_tube_r = (drum_w - 0.06) / (2.0 * n_turns)
    coil_tube_r = min(coil_tube_r, 0.028 if not is_micro else 0.022)
    outer_coil_r = drum_r - coil_tube_r * 2.1
    inner_coil_r = outer_coil_r - coil_tube_r * 1.7
    # Inner visible layer + outer packed cable layer on primary; crisp full outer layer on micro
    coil_layers = ((inner_coil_r, 2), (outer_coil_r, 1)) if not is_micro else ((outer_coil_r, 1),)
    for layer_r, step_skip in coil_layers:
        for ti in range(0, n_turns, step_skip):
            tz = -hw + 0.03 + coil_tube_r + ti * ((drum_w - 0.06 - 2.0 * coil_tube_r) / max(1, n_turns - 1))
            add_torus_ring(
                bm_d,
                (0.0, 0.0, tz),
                (0.0, 0.0, 1.0),
                layer_r,
                coil_tube_r * 0.96,
                20 if not is_micro else 12,
                6 if not is_micro else 5,
                m_idx["cfrp_hose"],
                UV_UMB_HOSE,
            )

    return finalize_mesh_obj("UmbilicalReel_Drum", bm_d, mat_list, parent, pivot_g)


def build_east_outlet_flange(
    parent: bpy.types.Object,
    flange_pos_g: tuple[float, float, float],
    tank_xz: tuple[float, float],
    tank_r: float,
    deck_y: float,
    foil_r: float,
    is_micro: bool,
    mat_list: list,
    m_idx: dict,
):
    """Exact 50 mm Foil-Wrapped Heat-Traced East Outlet Flange (TO HAB 1 / TO SABATIER).
    Terminates strictly at flange_pos_g = (+1.850, 0.680, -0.450) [primary] or (+1.150, 0.620, -0.350) [micro]!
    """
    fx, fy, fz = flange_pos_g
    tx, tz = tank_xz
    bm = bmesh.new()

    # 1. Insulated Inline Trace-Heater & Flow-Meter Valve Box mounted cleanly OUTSIDE Tank East Shoulder!
    box_w = 0.20 if not is_micro else 0.15
    box_h = 0.34 if not is_micro else 0.26
    box_d = 0.30 if not is_micro else 0.22
    flange_thick = 0.028 if not is_micro else 0.024
    # Place valve box right against the tank East tangent (tank_edge_x) so the foil pipe stub projects cleanly East!
    tank_edge_x = tx + math.sqrt(max(0.04, tank_r * tank_r - (fz - tz) ** 2))
    box_cx = tank_edge_x + box_w * 0.36
    pipe_x0 = box_cx + box_w * 0.46
    pipe_x1 = fx - flange_thick
    # Make sure feeder sleeve penetrates cleanly into tank shell
    add_cyl_between(bm, (tank_edge_x - 0.10, fy, fz), (box_cx, fy, fz), foil_r * 0.85, foil_r * 0.85, 12, m_idx["stainless"], UV_SS_CLEAN)

    # Inline valve/flow-meter housing supported cleanly down to deck_y
    add_box(bm, (box_cx, fy + 0.02, fz), (box_w, box_h, box_d), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012)
    add_box(bm, (box_cx, (deck_y + fy - box_h * 0.5) * 0.5, fz), (box_w * 0.72, max(0.06, fy - box_h * 0.5 - deck_y + 0.02), box_d * 0.72), m_idx["gunmetal"], UV_GUN_CLEAN)
    # Crisp aspect-matched TO HAB 1 manifold banner strips on +Z and -Z faces of inline valve box (~3.5:1)
    bz0, bz1 = fz - box_d * 0.5 - 0.004, fz + box_d * 0.5 + 0.004
    by0, by1 = fy + 0.04, fy + 0.11 if not is_micro else fy + 0.095
    bx0, bx1 = box_cx - box_w * 0.46, box_cx + box_w * 0.46
    add_stencil_quad(bm, (bx0, by0, bz1), (bx1, by0, bz1), (bx1, by1, bz1), (bx0, by1, bz1), m_idx["gunmetal"], UV_GUN_TO_HAB)
    add_stencil_quad(bm, (bx1, by0, bz0), (bx0, by0, bz0), (bx0, by1, bz0), (bx1, by1, bz0), m_idx["gunmetal"], UV_GUN_TO_HAB)
    # Top safety-ochre isolation ball-valve handle & trace-heater junction gland
    add_cyl_between(bm, (box_cx, fy + box_h * 0.5, fz), (box_cx, fy + box_h * 0.5 + 0.08, fz), 0.024, 0.022, 8, m_idx["stainless"], UV_BRASS)
    add_box(bm, (box_cx + 0.04, fy + box_h * 0.5 + 0.085, fz), (0.14 if not is_micro else 0.10, 0.024, 0.028), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.004)

    # 2. Foil-Wrapped 50 mm Heat-Traced Meltwater Outlet Pipe Stub (Crinkled Silver-MLI + crisp -> TO HAB 1 -> band!)
    pipe_uv = UV_KAP_SILV_SAB if is_micro else UV_KAP_SILV_HAB
    p_segs = 18 if not is_micro else 14
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = pipe_uv
    ring0, ring1 = [], []
    for i in range(p_segs):
        ang = (i / float(p_segs)) * math.tau
        cy = fy + math.cos(ang) * foil_r
        cz = fz + math.sin(ang) * foil_r
        ring0.append(bm.verts.new(gvec(pipe_x0, cy, cz)))
        ring1.append(bm.verts.new(gvec(pipe_x1, cy, cz)))
    for i in range(p_segs):
        ni = (i + 1) % p_segs
        f = bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
        f.material_index = m_idx["kapton"]
        f.smooth = True
        va = v0 + (v1 - v0) * (i / float(p_segs))
        vb = v0 + (v1 - v0) * ((i + 1) / float(p_segs))
        for loop, uv in zip(f.loops, [(u0, va), (u0, vb), (u1, vb), (u1, va)]):
            loop[uv_layer].uv = uv

    # Twin black Kapton cinch retention straps around the foil-wrapped pipe stub
    for sx_f in (pipe_x0 + 0.032, pipe_x1 - 0.032):
        add_cyl_between(bm, (sx_f - 0.010, fy, fz), (sx_f + 0.010, fy, fz), foil_r + 0.006, foil_r + 0.006, p_segs, m_idx["cfrp_hose"], UV_BORE_DARK, cap=False)

    # 3. Heavy Machined Brushed-Stainless ANSI 8-Bolt Mating Flange STRICTLY flush at x = fx (+1.850 / +1.150)!
    #    Flat-shaded machined ring + recessed stepped gasket face + proud hex bolts (ZERO smooth-cap ballooning!)
    fl_r = foil_r * 1.56
    n_fbolts = 8 if not is_micro else 6
    fl_segs = 18 if not is_micro else 14
    add_cyl_between(bm, (pipe_x1, fy, fz), (fx - 0.005, fy, fz), fl_r, fl_r, fl_segs, m_idx["stainless"], UV_SS_CLEAN, cap=True, smooth=False)
    # Raised machined gasket seating face (1 mm stepped back from bore cap — ZERO coplanar z-fighting!)
    add_cyl_between(bm, (fx - 0.005, fy, fz), (fx - 0.001, fy, fz), fl_r * 0.62, fl_r * 0.62, fl_segs, m_idx["al7075"], UV_AL_CLEAN, cap=True, smooth=False)
    # Dark 50 mm inner pipe bore cap cleanly seated flush at x = fx!
    add_cyl_between(bm, (fx - 0.003, fy, fz), (fx, fy, fz), 0.032 if not is_micro else 0.025, 0.032 if not is_micro else 0.025, 14, m_idx["cfrp_hose"], UV_BORE_DARK, cap=True, smooth=False)
    # Proud 8-bolt circle hex heads on BOTH sides of flange (front heads sit strictly at x <= fx!)
    for bi in range(n_fbolts):
        ang = (bi / float(n_fbolts)) * math.tau
        by = fy + math.cos(ang) * (fl_r * 0.80)
        bz = fz + math.sin(ang) * (fl_r * 0.80)
        add_hex_bolt(bm, (pipe_x1 - 0.016, by, bz), (1.0, 0.0, 0.0), 0.011, flange_thick + 0.015, m_idx["gunmetal"], UV_GUN_CLEAN)

    # Export node positioned at exact flange mate coordinate (with local geometry offset back cleanly!)
    # Shift all vertices into local space of EastOutlet_Flange so node's world position == exact mate coordinate!
    off_b = gvec(fx, fy, fz)
    for v in bm.verts:
        v.co -= off_b
    return finalize_mesh_obj("EastOutlet_Flange", bm, mat_list, parent, flange_pos_g)


def build_derrick_and_drill_assembly(
    root_obj: bpy.types.Object,
    fold_pivot_g: tuple[float, float, float],
    mast_center_x: float,
    wellhead_x: float,
    deck_y: float,
    base_half: float,
    top_half: float,
    crown_y: float,
    peak_y: float,
    n_bays: int,
    carriage_y: float,
    tank_top_inlet_g: tuple[float, float, float],
    is_micro: bool,
    mat_list: list,
    m_idx: dict,
):
    """Articulated Collapsible Lattice Drill Derrick Mast (DerrickMast_FoldPivot)
    + Twin Stainless Guide Rails + Crown Sheaves + StatusBeacon_Top (peaking strictly at peak_y = 5.800 / 3.500 m!)
    + Top-Drive DrillHead_Carriage + Rotating RotaryDrill_Spindle (descending strictly to y = 0.0000 m!).
    """
    piv_x, piv_y, piv_z = fold_pivot_g
    fold_pivot = make_empty("DerrickMast_FoldPivot", root_obj, fold_pivot_g)

    def to_loc(gx: float, gy: float, gz: float) -> tuple[float, float, float]:
        return (gx - piv_x, gy - piv_y, gz - piv_z)

    # -----------------------------------------------------------------------
    # 1. DerrickTruss_AlCFRP (Triangulated 7075-Al Chords + Matte Dark CFRP Cross-Braces + Rails + Crown)
    # -----------------------------------------------------------------------
    bm_m = bmesh.new()
    s = 0.72 if is_micro else 1.0
    corners = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    r_chord = 0.036 * s
    r_horiz = 0.022 * s
    r_diag = 0.017 * s
    c_segs = 10 if not is_micro else 8
    b_segs = 6

    # 4 tapered 7075-Al corner chords + machined base mounting feet
    for cx_s, cz_s in corners:
        p0 = to_loc(mast_center_x + cx_s * base_half, deck_y, cz_s * base_half)
        p1 = to_loc(mast_center_x + cx_s * top_half, crown_y, cz_s * top_half)
        add_cyl_between(bm_m, p0, p1, r_chord, r_chord * 0.90, c_segs, m_idx["al7075"], UV_AL_CLEAN)
        # Base foot gusset collar
        add_box(bm_m, (p0[0], p0[1] + 0.03, p0[2]), (0.11 * s, 0.06 * s, 0.11 * s), m_idx["gunmetal"], UV_GUN_CLEAN)

    # Horizontal anodized-Al rungs + alternating matte dark CFRP X/K diagonal cross-braces
    for bi in range(n_bays):
        t0 = bi / float(n_bays)
        t1 = (bi + 1) / float(n_bays)
        y0 = deck_y + (crown_y - deck_y) * t0
        y1 = deck_y + (crown_y - deck_y) * t1
        h0 = base_half + (top_half - base_half) * t0
        h1 = base_half + (top_half - base_half) * t1

        for ci in range(4):
            ca = corners[ci]
            cb = corners[(ci + 1) % 4]
            a0 = to_loc(mast_center_x + ca[0] * h0, y0, ca[1] * h0)
            b0 = to_loc(mast_center_x + cb[0] * h0, y0, cb[1] * h0)
            a1 = to_loc(mast_center_x + ca[0] * h1, y1, ca[1] * h1)
            b1 = to_loc(mast_center_x + cb[0] * h1, y1, cb[1] * h1)
            # Horizontal 7075-Al tie bar at top of bay
            add_cyl_between(bm_m, a1, b1, r_horiz, r_horiz, b_segs, m_idx["al7075"], UV_AL_CLEAN)
            # Collar boss at chord node
            add_sphere_node(bm_m, a1, r_chord * 1.25, m_idx["gunmetal"], UV_GUN_CLEAN, u_segs=6, v_rings=4)
            # Matte dark CFRP diagonal cross-bracing (X-brace on primary, crisp alternating Pratt/Warren on micro!)
            if (bi + ci) % 2 == 0:
                add_cyl_between(bm_m, a0, b1, r_diag, r_diag, b_segs, m_idx["cfrp_hose"], UV_CFRP)
            else:
                add_cyl_between(bm_m, b0, a1, r_diag, r_diag, b_segs, m_idx["cfrp_hose"], UV_CFRP)
            if not is_micro and bi in (0, 2, 4):
                # Extra opposing diagonal in lower/mid bays for dense aerospace triangulation!
                if (bi + ci) % 2 == 0:
                    add_cyl_between(bm_m, b0, a1, r_diag * 0.86, r_diag * 0.86, b_segs, m_idx["cfrp_hose"], UV_CFRP)
                else:
                    add_cyl_between(bm_m, a0, b1, r_diag * 0.86, r_diag * 0.86, b_segs, m_idx["cfrp_hose"], UV_CFRP)

    # Twin Precision Brushed-Stainless Vertical Guide Rails on Front (-X) Face of Mast!
    rail_x = wellhead_x + (0.19 if not is_micro else 0.14)
    rail_z_off = 0.16 if not is_micro else 0.115
    rail_r = 0.022 * s
    for sz in (-1.0, 1.0):
        add_cyl_between(bm_m, to_loc(rail_x, deck_y + 0.14, sz * rail_z_off), to_loc(rail_x, crown_y - 0.02, sz * rail_z_off), rail_r, rail_r, 10, m_idx["stainless"], UV_SS_CLEAN)
        # Heavy cantilevered standoff brackets tying guide rails into every derrick bay tier
        for bi in range(n_bays + 1):
            t = bi / float(n_bays)
            yy = deck_y + (crown_y - deck_y) * t
            if bi == 0:
                yy = deck_y + 0.20
            hh = base_half + (top_half - base_half) * t
            mast_front_x = mast_center_x - hh
            add_cyl_between(bm_m, to_loc(mast_front_x, yy, sz * hh), to_loc(rail_x, yy, sz * rail_z_off), 0.018 * s, 0.016 * s, 6, m_idx["gunmetal"], UV_GUN_CLEAN)
            add_box(bm_m, to_loc(rail_x + 0.03, yy, sz * rail_z_off), (0.07 * s, 0.045 * s, 0.055 * s), m_idx["gunmetal"], UV_GUN_CLEAN)

    # Crown Sheave Block Assembly + Cantilever Hoist Head + Twin Pulleys + Obstruction Beacon (peaking at exact peak_y!)
    crown_h = 0.07 * s
    add_box(bm_m, to_loc(mast_center_x, crown_y + crown_h * 0.5, 0.0), (top_half * 2.15, crown_h, top_half * 2.15), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
    # Front cantilevered hoist yoke extending over wellhead_x
    cant_cx = (mast_center_x + wellhead_x) * 0.5 - 0.06
    cant_len = abs(mast_center_x - wellhead_x) + top_half * 1.4
    for sz in (-1.0, 1.0):
        add_box(bm_m, to_loc(cant_cx, crown_y + crown_h + 0.045 * s, sz * 0.085 * s), (cant_len, 0.11 * s, 0.024 * s), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.005)
    # Front & Rear Grooved Hoist Sheave Pulleys
    sheave_r = 0.135 * s
    sheave_y = crown_y + crown_h + 0.095 * s
    for sh_x in (wellhead_x, mast_center_x + top_half * 0.45):
        add_cyl_between(bm_m, to_loc(sh_x, sheave_y, -0.028 * s), to_loc(sh_x, sheave_y, 0.028 * s), sheave_r, sheave_r, 16, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_torus_ring(bm_m, to_loc(sh_x, sheave_y, 0.0), (0.0, 0.0, 1.0), sheave_r * 0.94, 0.018 * s, 16, 6, m_idx["al7075"], UV_AL_CLEAN)
        add_cyl_between(bm_m, to_loc(sh_x, sheave_y, -0.11 * s), to_loc(sh_x, sheave_y, 0.11 * s), 0.022 * s, 0.022 * s, 8, m_idx["stainless"], UV_SS_CLEAN)

    # Taut Braided Hoist Wire Rope: Crown Front Sheave -> Carriage Bail, Top Bridge -> Rear Sheave -> Deck Hoist Winch
    rope_r = 0.009 * s
    add_cyl_between(bm_m, to_loc(wellhead_x, sheave_y + sheave_r * 0.88, 0.0), to_loc(mast_center_x + top_half * 0.45, sheave_y + sheave_r * 0.88, 0.0), rope_r, rope_r, 6, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm_m, to_loc(wellhead_x, sheave_y, 0.0), to_loc(wellhead_x, carriage_y + 0.46 * s, 0.0), rope_r, rope_r, 6, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm_m, to_loc(mast_center_x + top_half * 0.45, sheave_y, 0.0), to_loc(mast_center_x + top_half * 0.45, deck_y + 0.24, 0.0), rope_r, rope_r, 6, m_idx["stainless"], UV_SS_CLEAN)
    # Compact Electric Draw-Works Hoist Winch inside Mast Base
    add_cyl_between(bm_m, to_loc(mast_center_x + 0.08, deck_y + 0.22, -0.18 * s), to_loc(mast_center_x + 0.08, deck_y + 0.22, 0.18 * s), 0.12 * s, 0.12 * s, 12, m_idx["gunmetal"], UV_GUN_CLEAN)
    add_cyl_between(bm_m, to_loc(mast_center_x + 0.08, deck_y + 0.22, 0.18 * s), to_loc(mast_center_x + 0.08, deck_y + 0.22, 0.30 * s), 0.075 * s, 0.070 * s, 10, m_idx["ochre"], UV_OCH_CLEAN)

    # Masthead Aviation Obstruction Beacon (StatusBeacon_Top — top vertex strictly at peak_y = 5.8000 / 3.5000 m!)
    bcn_x = mast_center_x
    bcn_bot = crown_y + crown_h
    bcn_dome_h = 0.072 * s
    bcn_dome_y0 = peak_y - bcn_dome_h
    add_cyl_between(bm_m, to_loc(bcn_x, bcn_bot, 0.0), to_loc(bcn_x, bcn_dome_y0, 0.0), 0.036 * s, 0.028 * s, 10, m_idx["gunmetal"], UV_GUN_CLEAN)
    add_cyl_between(bm_m, to_loc(bcn_x, bcn_dome_y0, 0.0), to_loc(bcn_x, peak_y - 0.015 * s, 0.0), 0.044 * s, 0.042 * s, 12, m_idx["led"], UV_LED_AMBER)
    add_cyl_between(bm_m, to_loc(bcn_x, peak_y - 0.015 * s, 0.0), to_loc(bcn_x, peak_y, 0.0), 0.042 * s, 0.022 * s, 12, m_idx["led"], UV_LED_AMBER)

    # Overhead Insulated Meltwater Return Bridge Pipe: routes cleanly up rear (+X) derrick chord -> horizontal bridge into tank top!
    tx_in, ty_in, tz_in = tank_top_inlet_g
    mast_east_x = mast_center_x + base_half * 0.88
    pts_ovh = [
        to_loc(mast_east_x, deck_y + 0.25, -0.22 * s),
        to_loc(mast_east_x, ty_in + 0.06, -0.26 * s),
        to_loc(mast_east_x + 0.14, ty_in + 0.16, tz_in),
        to_loc(tx_in - 0.14, ty_in + 0.16, tz_in),
        to_loc(tx_in, ty_in, tz_in),
    ]
    add_tube_path(bm_m, pts_ovh, 0.028 * s, 8, m_idx["kapton"], UV_KAP_SILV_CLEAN)

    finalize_mesh_obj("DerrickTruss_AlCFRP", bm_m, mat_list, fold_pivot, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 2. DrillHead_Carriage (Child of DerrickMast_FoldPivot — slides smoothly along twin vertical rails!)
    # -----------------------------------------------------------------------
    carr_loc = to_loc(wellhead_x, carriage_y, 0.0)
    bm_c = bmesh.new()
    # Guide sled sits cleanly behind gearbox wrapping twin stainless vertical guide rails (ZERO overlap with TOP-DRIVE stencil!)
    dx_rail = rail_x - wellhead_x
    add_box(bm_c, (dx_rail, 0.0, 0.0), (0.09 * s, 0.42 * s, rail_z_off * 2.0 + 0.10 * s), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
    # Twin side tie-arms connecting rail sled to gearbox rear face
    for sz in (-1.0, 1.0):
        add_box(bm_c, (dx_rail * 0.55, -0.02 * s, sz * 0.11 * s), (abs(dx_rail) * 0.85, 0.18 * s, 0.04 * s), m_idx["gunmetal"], UV_GUN_CLEAN)
        for sy in (-0.17 * s, 0.17 * s):
            add_cyl_between(bm_c, (dx_rail, sy - 0.045 * s, sz * rail_z_off), (dx_rail, sy + 0.045 * s, sz * rail_z_off), rail_r * 1.95, rail_r * 1.95, 10, m_idx["ochre"], UV_OCH_CLEAN)

    # Rugged Safety-Ochre Planetary Rotary Gearbox Housing + Stencils
    gb_w, gb_h, gb_d = 0.34 * s, 0.32 * s, 0.34 * s
    add_box(bm_c, (0.0, -0.02 * s, 0.0), (gb_w, gb_h, gb_d), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.018 * s)
    # Crisp TOP-DRIVE // ROTARY / LANCE stencils on -Z and +Z gearbox flanks
    add_stencil_quad(bm_c, (gb_w * 0.44, -gb_h * 0.44 - 0.02 * s, -gb_d * 0.5 - 0.004), (-gb_w * 0.44, -gb_h * 0.44 - 0.02 * s, -gb_d * 0.5 - 0.004), (-gb_w * 0.44, gb_h * 0.40 - 0.02 * s, -gb_d * 0.5 - 0.004), (gb_w * 0.44, gb_h * 0.40 - 0.02 * s, -gb_d * 0.5 - 0.004), m_idx["ochre"], UV_OCH_TOPDRIVE)
    add_stencil_quad(bm_c, (-gb_w * 0.44, -gb_h * 0.44 - 0.02 * s, gb_d * 0.5 + 0.004), (gb_w * 0.44, -gb_h * 0.44 - 0.02 * s, gb_d * 0.5 + 0.004), (gb_w * 0.44, gb_h * 0.40 - 0.02 * s, gb_d * 0.5 + 0.004), (-gb_w * 0.44, gb_h * 0.40 - 0.02 * s, gb_d * 0.5 + 0.004), m_idx["ochre"], UV_OCH_TOPDRIVE)

    # Vertical Finned Brushless 500V DC Electric Drive Motor atop Gearbox
    mot_r = 0.135 * s
    add_cyl_between(bm_c, (0.0, 0.14 * s, 0.0), (0.0, 0.52 * s, 0.0), mot_r, mot_r * 0.96, 16, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Radial motor cooling fins
    n_fins = 10 if not is_micro else 6
    for fi in range(n_fins):
        ang = (fi / float(n_fins)) * math.tau
        fx_m = math.cos(ang) * (mot_r + 0.012 * s)
        fz_m = math.sin(ang) * (mot_r + 0.012 * s)
        add_cyl_between(bm_c, (fx_m, 0.17 * s, fz_m), (fx_m, 0.48 * s, fz_m), 0.011 * s, 0.011 * s, 4, m_idx["al7075"], UV_AL_CLEAN, smooth=False)
    # Top encoder cap + hoist bail shackle hooked onto crown wire rope
    add_cyl_between(bm_c, (0.0, 0.52 * s, 0.0), (0.0, 0.59 * s, 0.0), mot_r * 0.72, mot_r * 0.56, 12, m_idx["al7075"], UV_AL_CLEAN)
    add_torus_ring(bm_c, (0.0, 0.62 * s, 0.0), (0.0, 0.0, 1.0), 0.058 * s, 0.014 * s, 10, 6, m_idx["stainless"], UV_SS_CLEAN)

    # Side Stainless Rotary Fluid Swivel Union + Sweeping Armored Umbilical Whip
    add_cyl_between(bm_c, (0.0, -0.22 * s, 0.0), (0.0, -0.14 * s, 0.0), 0.11 * s, 0.12 * s, 14, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm_c, (0.0, -0.18 * s, 0.0), (0.0, -0.18 * s, 0.22 * s), 0.030 * s, 0.026 * s, 8, m_idx["stainless"], UV_BRASS)
    pts_whip = _bezier_pts(
        (0.0, -0.18 * s, 0.22 * s),
        (0.18 * s, -0.45 * s, 0.34 * s),
        (0.42 * s, -0.88 * s, 0.26 * s),
        (0.46 * s, -1.25 * s, 0.16 * s),
        steps=8,
    )
    add_tube_path(bm_c, pts_whip, 0.019 * s, 6, m_idx["cfrp_hose"], UV_UMB_HOSE)

    carriage_obj = finalize_mesh_obj("DrillHead_Carriage", bm_c, mat_list, fold_pivot, carr_loc)

    # -----------------------------------------------------------------------
    # 3. RotaryDrill_Spindle (Child of DrillHead_Carriage — spins continuously about Y, toe strictly at world y = 0.0000 m!)
    # -----------------------------------------------------------------------
    bm_s = bmesh.new()
    stem_top_loc_y = -0.20 * s
    stem_bot_loc_y = -carriage_y + 0.0005  # strictly >= 0.0000 world y (sand-pads & wellhead define exact 0.0000)!
    stem_r = 0.046 * s

    # Drive chuck & stepped hexagonal collar
    add_cyl_between(bm_s, (0.0, stem_top_loc_y, 0.0), (0.0, stem_top_loc_y - 0.16 * s, 0.0), 0.078 * s, 0.064 * s, 12, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Main brushed 316L stainless rotary drill stem / thermal lance descending dead-plumb into frosted wellhead!
    add_cyl_between(bm_s, (0.0, stem_top_loc_y - 0.15 * s, 0.0), (0.0, stem_bot_loc_y, 0.0), stem_r, stem_r, 14 if not is_micro else 10, m_idx["stainless"], UV_SS_CLEAN)
    # Stepped machined tool-joint couplers (including exact tapered thermal-lance insert sleeve right above wellhead!)
    joint_world_ys = (2.60, 1.75, 0.96, 0.34) if not is_micro else (1.50, 0.85, 0.28)
    for wy_j in joint_world_ys:
        ly_j = wy_j - carriage_y
        if stem_bot_loc_y + 0.08 < ly_j < stem_top_loc_y - 0.20:
            add_cyl_between(bm_s, (0.0, ly_j - 0.09 * s, 0.0), (0.0, ly_j + 0.09 * s, 0.0), stem_r * 1.32, stem_r * 1.32, 12, m_idx["stainless"], UV_SS_CLEAN)
            add_cyl_between(bm_s, (0.0, ly_j + 0.09 * s, 0.0), (0.0, ly_j + 0.13 * s, 0.0), stem_r * 1.32, stem_r * 1.02, 12, m_idx["stainless"], UV_SS_CLEAN)
            add_cyl_between(bm_s, (0.0, ly_j - 0.13 * s, 0.0), (0.0, ly_j - 0.09 * s, 0.0), stem_r * 1.02, stem_r * 1.32, 12, m_idx["stainless"], UV_SS_CLEAN)

    # Companion Parallel Coaxial Stainless Hot-Glycol Thermal Lance Feed Pipe entering wellhead right beside main stem!
    gx_off = 0.075 * s
    gz_off = -0.075 * s
    g_top_ly = (0.62 if not is_micro else 0.44) - carriage_y
    add_cyl_between(bm_s, (gx_off, g_top_ly, gz_off), (gx_off, stem_bot_loc_y, gz_off), 0.022 * s, 0.022 * s, 10, m_idx["stainless"], UV_SS_CLEAN)
    add_cyl_between(bm_s, (gx_off, (0.36 if not is_micro else 0.26) - carriage_y, gz_off), (gx_off, (0.44 if not is_micro else 0.33) - carriage_y, gz_off), 0.032 * s, 0.032 * s, 8, m_idx["stainless"], UV_BRASS)

    finalize_mesh_obj("RotaryDrill_Spindle", bm_s, mat_list, carriage_obj, (0.0, 0.0, 0.0))
    return fold_pivot


# ---------------------------------------------------------------------------
# RIG BUILDER (Parameterized cleanly for BOTH WTR-ROD-01 & WTR-MROD-01!)
# ---------------------------------------------------------------------------
def build_rodwell_variant(cfg: dict, mat_list: list, m_idx: dict) -> dict:
    """Constructs either WTR-ROD-01 (primary 5.8 m) or WTR-MROD-01 (micro 3.5 m) and exports GLB."""
    # Clear existing scene objects/meshes while preserving shared PBR materials & packed images
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)

    is_micro = cfg["is_micro"]
    s = 0.72 if is_micro else 1.0
    deck_y = cfg["deck_y"]
    x0, x1 = cfg["skid_x"]
    z0, z1 = cfg["skid_z"]
    skid_cx = (x0 + x1) * 0.5
    skid_w = x1 - x0
    skid_d = z1 - z0

    root_obj = make_empty(cfg["root_name"], None, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 1. SkidBase_Frame (Open-Beam Aerospace Titanium/Gunmetal Sled + Upturned Runners + SCADA Box)
    # -----------------------------------------------------------------------
    bm_sk = bmesh.new()
    beam_h = 0.15 * s
    beam_y = deck_y - beam_h * 0.5
    beam_t = 0.09 * s

    # Main perimeter I-beam longitudinal & transverse rails
    for sz in (z0 + beam_t * 0.5, z1 - beam_t * 0.5):
        add_box(bm_sk, (skid_cx, beam_y, sz), (skid_w, beam_h, beam_t), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
        # Flanged top & bottom I-beam lips
        add_box(bm_sk, (skid_cx, deck_y - 0.012, sz), (skid_w + 0.02, 0.024, beam_t + 0.036), m_idx["gunmetal"], UV_GUN_CLEAN)
        add_box(bm_sk, (skid_cx, deck_y - beam_h + 0.012, sz), (skid_w + 0.02, 0.024, beam_t + 0.036), m_idx["gunmetal"], UV_GUN_DUSTY)
    for sx in (x0 + beam_t * 0.5, x1 - beam_t * 0.5):
        add_box(bm_sk, (sx, beam_y, 0.0), (beam_t, beam_h, skid_d), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)

    # Interior structural cross-ribs & slatted aerospace deck grating
    n_cross = 6 if not is_micro else 4
    for ci in range(1, n_cross):
        cx_rib = x0 + (skid_w * ci / float(n_cross))
        add_box(bm_sk, (cx_rib, beam_y + 0.01, 0.0), (0.065 * s, beam_h * 0.78, skid_d - beam_t * 1.8), m_idx["gunmetal"], UV_GUN_CLEAN)
    n_slats = 7 if not is_micro else 5
    for si in range(n_slats):
        sz_sl = z0 + 0.16 + ((skid_d - 0.32) * si / max(1, n_slats - 1))
        add_box(bm_sk, (skid_cx, deck_y - 0.014, sz_sl), (skid_w - 0.12, 0.028, 0.14 * s), m_idx["gunmetal"], UV_GUN_CLEAN)

    # Twin Upturned Tubular Aerospace Sled Runners tucked cleanly INSIDE perimeter I-beam ends (zero corner nub poke!)
    run_y = 0.14 if not is_micro else 0.11
    run_r = 0.036 * s
    for sz_r in (z0 + 0.24 * s, z1 - 0.24 * s):
        pts_run = [
            (x0 + 0.07, deck_y - beam_h + 0.02, sz_r),
            (x0 + 0.24, run_y, sz_r),
            (x1 - 0.24, run_y, sz_r),
            (x1 - 0.07, deck_y - beam_h + 0.02, sz_r),
        ]
        add_tube_path(bm_sk, pts_run, run_r, 8, m_idx["al7075"], UV_AL_DUSTY, cap_ends=True)
        for px_st in (x0 + 0.34, skid_cx, x1 - 0.34):
            add_cyl_between(bm_sk, (px_st, run_y, sz_r), (px_st, deck_y - beam_h, sz_r), 0.026 * s, 0.026 * s, 6, m_idx["gunmetal"], UV_GUN_DUSTY)

    # Corner safety-ochre hazard chevron bumpers
    for sx in (x0, x1):
        for sz in (z0, z1):
            add_box(bm_sk, (sx, beam_y, sz), (0.14 * s, beam_h * 0.92, 0.14 * s), m_idx["ochre"], UV_OCH_HAZ, bevel=0.008)

    # Crisp Skid Side Banner Placards (MERIDIAN // WTR-ROD-01 or WTR-MROD-01) on -Z and +Z side beams!
    ban_uv = UV_GUN_MROD_BANNER if is_micro else UV_GUN_ROD_BANNER
    bx_l, bx_r = skid_cx - 0.42 * s, skid_cx + 0.42 * s
    by_b, by_t = deck_y - beam_h + 0.018, deck_y - 0.018
    add_stencil_quad(bm_sk, (bx_r, by_b, z0 - 0.024), (bx_l, by_b, z0 - 0.024), (bx_l, by_t, z0 - 0.024), (bx_r, by_t, z0 - 0.024), m_idx["gunmetal"], ban_uv)
    add_stencil_quad(bm_sk, (bx_l, by_b, z1 + 0.024), (bx_r, by_b, z1 + 0.024), (bx_r, by_t, z1 + 0.024), (bx_l, by_t, z1 + 0.024), m_idx["gunmetal"], ban_uv)

    # Heavy Derrick Fold-Hinge Clevis Brackets on Deck
    fp_x, fp_y, _ = cfg["fold_pivot"]
    bh_m = cfg["mast_base_half"]
    for sz in (-bh_m, bh_m):
        add_box(bm_sk, (fp_x, deck_y + 0.055 * s, sz), (0.14 * s, 0.11 * s, 0.10 * s), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
        add_cyl_between(bm_sk, (fp_x, deck_y + 0.075 * s, sz - 0.07 * s), (fp_x, deck_y + 0.075 * s, sz + 0.07 * s), 0.026 * s, 0.026 * s, 8, m_idx["stainless"], UV_SS_CLEAN)

    # Compact NEMA 500V DC SCADA & Power Junction Cabinet (East-North Corner of Skid)
    sc_x, sc_z = cfg["scada_xz"]
    sc_w, sc_h, sc_d = cfg["scada_size"]
    sc_yc = deck_y + sc_h * 0.5
    add_box(bm_sk, (sc_x, sc_yc, sc_z), (sc_w, sc_h, sc_d), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.014)
    add_box(bm_sk, (sc_x, deck_y + sc_h + 0.012, sc_z), (sc_w + 0.03, 0.024, sc_d + 0.03), m_idx["al7075"], UV_AL_CLEAN, bevel=0.005)
    # Crisp SCADA banner on +Z and +X faces
    add_stencil_quad(bm_sk, (sc_x - sc_w * 0.44, deck_y + sc_h * 0.36, sc_z + sc_d * 0.5 + 0.004), (sc_x + sc_w * 0.44, deck_y + sc_h * 0.36, sc_z + sc_d * 0.5 + 0.004), (sc_x + sc_w * 0.44, deck_y + sc_h * 0.86, sc_z + sc_d * 0.5 + 0.004), (sc_x - sc_w * 0.44, deck_y + sc_h * 0.86, sc_z + sc_d * 0.5 + 0.004), m_idx["gunmetal"], ban_uv)
    add_stencil_quad(bm_sk, (sc_x + sc_w * 0.5 + 0.004, deck_y + sc_h * 0.36, sc_z + sc_d * 0.44), (sc_x + sc_w * 0.5 + 0.004, deck_y + sc_h * 0.36, sc_z - sc_d * 0.44), (sc_x + sc_w * 0.5 + 0.004, deck_y + sc_h * 0.86, sc_z - sc_d * 0.44), (sc_x + sc_w * 0.5 + 0.004, deck_y + sc_h * 0.86, sc_z + sc_d * 0.44), m_idx["gunmetal"], ban_uv)
    # Tiny green SCADA ONLINE status LED + HVDC input gland
    add_cyl_between(bm_sk, (sc_x + sc_w * 0.5, deck_y + sc_h * 0.22, sc_z + sc_d * 0.26), (sc_x + sc_w * 0.5 + 0.018, deck_y + sc_h * 0.22, sc_z + sc_d * 0.26), 0.015, 0.013, 8, m_idx["led"], UV_LED_GREEN)
    add_cyl_between(bm_sk, (sc_x + sc_w * 0.5, deck_y + sc_h * 0.20, sc_z - sc_d * 0.20), (sc_x + sc_w * 0.5 + 0.065, deck_y + sc_h * 0.20, sc_z - sc_d * 0.20), 0.028, 0.024, 8, m_idx["stainless"], UV_BRASS)

    skid_obj = finalize_mesh_obj("SkidBase_Frame", bm_sk, mat_list, root_obj, (0.0, 0.0, 0.0))

    # -----------------------------------------------------------------------
    # 2. 4 Splayed Telescoping Titanium Outriggers on Wide Circular Sand-Pads (y_min = 0.0000 m!)
    # -----------------------------------------------------------------------
    for jname, up_g, dk_g, pad_g in cfg["outriggers"]:
        build_leveling_out_rigger(jname, skid_obj, up_g, dk_g, pad_g, cfg["pad_r"], s, mat_list, m_idx, is_micro=is_micro)

    # -----------------------------------------------------------------------
    # 3. Frosted Insulated Cylindrical Wellhead Casing Collar (flush at y_min = 0.0000 m!)
    # -----------------------------------------------------------------------
    build_wellhead_frost_collar(skid_obj, (cfg["wellhead_x"], 0.0), cfg["wh_r_out"], cfg["wh_r_in"], cfg["wh_h"], mat_list, m_idx, is_micro=is_micro)

    # -----------------------------------------------------------------------
    # 4. Quilted Gold-Kapton MLI Buffer Tank (1,500 L / 500 L)
    # -----------------------------------------------------------------------
    _, tank_top_inlet = build_buffer_tank_gold_mli(
        cfg["tank_node"],
        skid_obj,
        cfg["tank_xz"],
        deck_y,
        cfg["tank_r"],
        cfg["tank_barrel_h"],
        cfg["tank_dome_h"],
        is_micro,
        mat_list,
        m_idx,
    )

    # -----------------------------------------------------------------------
    # 5. Closed-Loop Hot Glycol Circulation Heater / Pump Box
    # -----------------------------------------------------------------------
    build_glycol_heater_box(
        skid_obj,
        cfg["glycol_xz"],
        deck_y,
        cfg["glycol_size"],
        (cfg["wellhead_x"], 0.0),
        cfg["tank_xz"],
        cfg["tank_r"],
        is_micro,
        mat_list,
        m_idx,
    )

    # -----------------------------------------------------------------------
    # 6. Motorized Downhole Umbilical Hose Reel (UmbilicalReel_Drum)
    # -----------------------------------------------------------------------
    build_umbilical_reel(
        skid_obj,
        cfg["reel_pivot"],
        deck_y,
        cfg["reel_r"],
        cfg["reel_w"],
        (cfg["wellhead_x"], 0.0),
        is_micro,
        mat_list,
        m_idx,
    )

    # -----------------------------------------------------------------------
    # 7. Exact 50 mm Foil-Wrapped Heat-Traced East Outlet Flange
    # -----------------------------------------------------------------------
    build_east_outlet_flange(
        skid_obj,
        cfg["east_flange"],
        cfg["tank_xz"],
        cfg["tank_r"],
        deck_y,
        cfg["foil_r"],
        is_micro,
        mat_list,
        m_idx,
    )

    # -----------------------------------------------------------------------
    # 8. Articulated Lattice Drill Derrick Mast + Top-Drive Carriage + Rotating Thermal Lance
    # -----------------------------------------------------------------------
    build_derrick_and_drill_assembly(
        root_obj,
        cfg["fold_pivot"],
        cfg["mast_x"],
        cfg["wellhead_x"],
        deck_y,
        cfg["mast_base_half"],
        cfg["mast_top_half"],
        cfg["mast_crown_y"],
        cfg["peak_y"],
        cfg["n_bays"],
        cfg["carriage_y"],
        tank_top_inlet,
        is_micro,
        mat_list,
        m_idx,
    )

    # -----------------------------------------------------------------------
    # VERIFY METRICS (TRIS, MATERIALS, EXACT WORLD AABB, y_min == 0.0000!)
    # -----------------------------------------------------------------------
    bpy.context.view_layer.update()
    total_tris = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    used_mats = set()
    per_obj_stats = {}

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        nt = len(mesh.loop_triangles)
        total_tris += nt
        om_min = [1e9, 1e9, 1e9]
        om_max = [-1e9, -1e9, -1e9]
        for m in mesh.materials:
            if m:
                used_mats.add(m.name)
        mw = obj.matrix_world
        for v in mesh.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            for k, val in enumerate((gx, gy, gz)):
                g_min[k] = min(g_min[k], val)
                g_max[k] = max(g_max[k], val)
                om_min[k] = min(om_min[k], val)
                om_max[k] = max(om_max[k], val)
        per_obj_stats[obj.name] = {
            "tris": nt,
            "min": [round(v, 4) for v in om_min],
            "max": [round(v, 4) for v in om_max],
        }

    # Export Self-Contained GLB
    out_glb = cfg["out_glb"]
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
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
    glb_mb = round(os.path.getsize(out_glb) / (1024.0 * 1024.0), 2)

    stats = {
        "asset_id": cfg["asset_id"],
        "glb_path": out_glb,
        "glb_size_mb": glb_mb,
        "total_tris": total_tris,
        "tri_budget": cfg["tri_budget"],
        "material_count": len(used_mats),
        "material_budget": 8,
        "materials": sorted(used_mats),
        "east_outlet_flange_godot": list(cfg["east_flange"]),
        "world_bounds_godot": {
            "min": [0.0 if abs(v) < 1e-6 else round(v, 4) for v in g_min],
            "max": [0.0 if abs(v) < 1e-6 else round(v, 4) for v in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "articulation": {
            "DerrickMast_FoldPivot": {
                "world_pivot": list(cfg["fold_pivot"]),
                "axis": "Z",
                "range_deg": [0.0, 90.0],
                "note": "0 deg deployed upright <-> +90 deg folded flat over skid for Starship delivery",
            },
            "DrillHead_Carriage": {
                "world_default": [cfg["wellhead_x"], cfg["carriage_y"], 0.0],
                "axis": "Y",
                "range_m": [1.05 if not is_micro else 0.72, cfg["mast_crown_y"] - 0.55],
            },
            "RotaryDrill_Spindle": {
                "axis": "Y",
                "mode": "continuous_spin",
            },
            "UmbilicalReel_Drum": {
                "world_pivot": list(cfg["reel_pivot"]),
                "axis": "Z",
                "mode": "spool_in_out",
            },
            "LevelingJack_FL_FR_RL_RR": {
                "pads_y_min": 0.0,
                "note": "4 splayed telescoping titanium outriggers resting on basalt-dusted circular sand-pads",
            },
            "EastOutlet_Flange": {
                "world_mate": list(cfg["east_flange"]),
                "direction": "+X East",
            },
        },
        "components": per_obj_stats,
    }

    print("=" * 78)
    print(f"[{cfg['asset_id']}] TOTAL TRIS  : {total_tris:,}  (budget <= {cfg['tri_budget']:,})")
    print(f"[{cfg['asset_id']}] MATERIALS   : {len(used_mats)}  (budget <= 8): {sorted(used_mats)}")
    print(f"[{cfg['asset_id']}] WORLD MIN   : {stats['world_bounds_godot']['min']}  (y_min MUST be 0.0000)")
    print(f"[{cfg['asset_id']}] WORLD MAX   : {stats['world_bounds_godot']['max']}  (y_max target {cfg['peak_y']:.4f})")
    print(f"[{cfg['asset_id']}] WORLD SIZE  : {stats['world_bounds_godot']['size']}")
    print(f"[{cfg['asset_id']}] EAST FLANGE : {cfg['east_flange']}")
    print(f"[{cfg['asset_id']}] GLB SIZE    : {glb_mb:.2f} MB -> {out_glb}")
    for cname, cst in per_obj_stats.items():
        print(f"  - {cname:<26s} tris={cst['tris']:5d}  y=[{cst['min'][1]:.4f}, {cst['max'][1]:.4f}]")
    print("=" * 78)
    return stats


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex_suite = build_pbr_texture_suite()
    mats = create_materials(tex_suite)
    mat_order = ["gunmetal", "kapton", "al7075", "cfrp_hose", "stainless", "ochre", "z93_frost", "led"]
    mat_list = [mats[k] for k in mat_order]
    m_idx = {k: i for i, k in enumerate(mat_order)}

    # -----------------------------------------------------------------------
    # 1. PRIMARY RIG: WTR-ROD-01 (5.800 m Derrick, 1,500 L Gold-MLI Tank, East Flange (+1.85, 0.68, -0.45))
    # -----------------------------------------------------------------------
    cfg_primary = {
        "asset_id": "WTR-ROD-01",
        "root_name": "WTR_ROD_01_Root",
        "out_glb": OUT_PRIMARY_GLB,
        "tri_budget": 32000,
        "is_micro": False,
        "deck_y": 0.42,
        "skid_x": (-1.24, 1.72),
        "skid_z": (-1.06, 1.06),
        "pad_r": 0.27,
        "outriggers": [
            ("LevelingJack_FL", (-1.16, 0.96, -0.82), (-1.20, 0.38, -1.04), (-1.95, 0.0000, -1.45)),
            ("LevelingJack_FR", (-1.16, 0.96, +0.82), (-1.20, 0.38, +1.04), (-1.95, 0.0000, +1.45)),
            ("LevelingJack_RL", (+1.54, 0.96, -0.82), (+1.68, 0.38, -1.04), (+1.95, 0.0000, -1.45)),
            ("LevelingJack_RR", (+1.54, 0.96, +0.82), (+1.68, 0.38, +1.04), (+1.95, 0.0000, +1.45)),
        ],
        "wellhead_x": -1.52,
        "wh_r_out": 0.315,
        "wh_r_in": 0.205,
        "wh_h": 0.245,
        "fold_pivot": (-0.46, 0.42, 0.00),
        "mast_x": -0.88,
        "mast_base_half": 0.42,
        "mast_top_half": 0.30,
        "mast_crown_y": 5.44,
        "peak_y": 5.8000,
        "n_bays": 6,
        "carriage_y": 3.55,
        "tank_node": "BufferTank_1500L_GoldMLI",
        "tank_xz": (0.86, -0.34),
        "tank_r": 0.60,
        "tank_barrel_h": 1.44,
        "tank_dome_h": 0.30,
        "glycol_xz": (-0.20, -0.78),
        "glycol_size": (0.78, 0.58, 0.54),
        "reel_pivot": (-0.02, 0.88, 0.72),
        "reel_r": 0.36,
        "reel_w": 0.52,
        "scada_xz": (1.16, 0.68),
        "scada_size": (0.50, 0.60, 0.44),
        "east_flange": (1.850, 0.680, -0.450),
        "foil_r": 0.074,
    }

    # -----------------------------------------------------------------------
    # 2. PAD-SIDE MICRO-RODWELL: WTR-MROD-01 (3.500 m Mast, 500 L Gold-MLI Tank, East Flange (+1.15, 0.62, -0.35))
    # -----------------------------------------------------------------------
    cfg_micro = {
        "asset_id": "WTR-MROD-01",
        "root_name": "WTR_MROD_01_Root",
        "out_glb": OUT_MICRO_GLB,
        "tri_budget": 14000,
        "is_micro": True,
        "deck_y": 0.34,
        "skid_x": (-0.82, 1.04),
        "skid_z": (-0.74, 0.74),
        "pad_r": 0.19,
        "outriggers": [
            ("LevelingJack_FL", (-0.76, 0.72, -0.58), (-0.79, 0.31, -0.72), (-1.15, 0.0000, -0.95)),
            ("LevelingJack_FR", (-0.76, 0.72, +0.58), (-0.79, 0.31, +0.72), (-1.15, 0.0000, +0.95)),
            ("LevelingJack_RL", (+0.92, 0.72, -0.58), (+1.01, 0.31, -0.72), (+1.15, 0.0000, -0.95)),
            ("LevelingJack_RR", (+0.92, 0.72, +0.58), (+1.01, 0.31, +0.72), (+1.15, 0.0000, +0.95)),
        ],
        "wellhead_x": -1.00,
        "wh_r_out": 0.22,
        "wh_r_in": 0.145,
        "wh_h": 0.19,
        "fold_pivot": (-0.25, 0.34, 0.00),
        "mast_x": -0.54,
        "mast_base_half": 0.29,
        "mast_top_half": 0.22,
        "mast_crown_y": 3.22,
        "peak_y": 3.5000,
        "n_bays": 4,
        "carriage_y": 2.15,
        "tank_node": "BufferTank_500L_GoldMLI",
        "tank_xz": (0.44, -0.24),
        "tank_r": 0.42,
        "tank_barrel_h": 0.96,
        "tank_dome_h": 0.22,
        "glycol_xz": (-0.22, -0.56),
        "glycol_size": (0.46, 0.42, 0.36),
        "reel_pivot": (-0.02, 0.64, 0.48),
        "reel_r": 0.24,
        "reel_w": 0.34,
        "scada_xz": (0.68, 0.46),
        "scada_size": (0.36, 0.44, 0.34),
        "east_flange": (1.150, 0.620, -0.350),
        "foil_r": 0.060,
    }

    st_primary = build_rodwell_variant(cfg_primary, mat_list, m_idx)
    st_micro = build_rodwell_variant(cfg_micro, mat_list, m_idx)

    manifest = {
        "pipeline": "Stage 3 Pure-Gemini-Neon Blender 5.3.1",
        "shared_materials_count": len(mat_list),
        "shared_materials": [m.name for m in mat_list],
        "assets": {
            "wtr_rod_01": st_primary,
            "wtr_mrod_01": st_micro,
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[MANIFEST] Wrote {MANIFEST_JSON}")


if __name__ == "__main__":
    main()
