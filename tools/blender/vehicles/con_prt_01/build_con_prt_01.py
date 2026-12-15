"""
CON-PRT-01 + CON-SINT-01 — Self-Propelled Crawler-Track Martian Lavacrete 3D-Printer Gantry
& Swappable 2.45 GHz Microwave Basalt-Sintering Head.

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).
ZERO AI image generation. All geometry, UVs, 4K/2K PBR maps, CC0 Arcadia regolith dust weathering,
and crisp GDI+ vector industrial stencils built procedurally.

Director Samuel Stage 2 -> Stage 3 Mechanical Upgrades Implemented:
  1. ZERO GROUND RAILS — 4 compact, low-ground-pressure articulated titanium open-cleat crawler-track
     pods (2 on CrawlerLeg_South @ z=-7.70 m, 2 on CrawlerLeg_North @ z=+8.80 m; wheelbase 3.50 m
     along +X travel axis, 16.50 m track center-to-center gauge, strictly flush at y_min = 0.000 m!)
     with sealed harmonic hub drives, optical/laser ground-index pods, and hydraulic-free
     electromechanical ball-screw leveling jacks in pleated PTFE dust bellows.
  2. SIDE-STRAPPED MIXER SILO — Ø 1.65 x 4.20 m crinkled gold-MLI heated basalt-binder mixer silo
     (MixerSilo_Attached @ z=-9.60 m, y=0.68..4.88 m) bolted directly onto an integrated heavy-truss
     cantilever carrier cradle on the outer South flank of CrawlerLeg_South (riding cleanly off the
     ground WITH the gantry!), with low y=1.15 m grizzly intake grate, inclined auger, 500 V DC
     dry-mate auto-dock charging cradle for CON-HAUL-01, and trace-heated slurry transfer pipe
     routed up the A-frame leg into the overhead festoon rail.

Coordinate System (Godot 4.8 Forward+, glTF export_yup=True):
  - Origin (0, 0, 0) flush on ground (y_min = 0.000 m)
  - +X = East travel direction (H4 -> H5 -> H6)
  - +Y = Up (5.40 m clear portal headroom, 6.20 m truss crown)
  - +Z = North portal span (z_s = -7.70 m South leg .. z_n = +8.80 m North leg)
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
# PATHS (Strictly isolated inside scratch/vehicles_stage3/con_prt_01/)
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_prt_01"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "con_prt_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")
REPO_TERRAIN_PBR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\terrain\pbr"

os.makedirs(TEX_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# EXACT ENGINEERING CONSTANTS (Godot XYZ meters)
# ---------------------------------------------------------------------------
Z_SOUTH = -7.70          # South A-frame crawler leg centerline
Z_NORTH = 8.80           # North A-frame crawler leg centerline
Z_MID = 0.55             # Portal bridge midpoint
POD_X = 1.75             # Track pods at x = -1.75, +1.75 (3.50 m wheelbase)
PORTAL_CLEAR_Y = 5.40    # Strict clear headroom underside
TRUSS_BOT_Y = 5.49       # Lower truss chord center (r=0.055 -> bottom 5.435 m, rail bottom 5.405 m!)
TRUSS_TOP_Y = 6.15       # Upper truss chord center (r=0.050 -> crown 6.200 m!)
TRUSS_BOT_HX = 0.48      # Lower chord half-width X
TRUSS_TOP_HX = 0.36      # Upper chord half-width X
SILO_LOCAL_Z = -1.90     # Child of CrawlerLeg_South (-7.70) -> world z = -9.60 m


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X East, +Y Up, +Z North]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   glTF export_yup=True maps Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    return Euler((math.radians(pitch_x_deg), math.radians(-roll_z_deg), math.radians(yaw_y_deg)), "YXZ")


# ---------------------------------------------------------------------------
# PROCEDURAL 4K/2K PBR TEXTURE SUITE + CC0 ARCADIA DUST + VECTOR STENCILS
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


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.2) -> np.ndarray:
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
        "stencil_gunmetal_4k.png",
        "height_gunmetal_4k.png",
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
    """Synthesizes & packs 8 PBR texture suites (+ 1 emissive beacon = 9 materials total)."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.52, 0.29, 0.19], dtype=np.float32)
    dried_mortar = np.array([0.46, 0.34, 0.27], dtype=np.float32)

    # Load real CC0 Arcadia gravel regolith texture for authentic soil-dusted track treads
    cc0_reg = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_albedo.jpg"), 1024, 1024)
    cc0_bas = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_albedo.jpg"), 1024, 1024)

    # -----------------------------------------------------------------------
    # 1. Mat_Gunmetal_Chassis_4K (4096 x 4096)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Gunmetal_Chassis_4K (4096x4096)...")
    sz = 4096
    n_m = _fbm_2d(1024, 1024, 8, 4, seed=111)
    n_m = np.repeat(np.repeat(n_m, 4, axis=0), 4, axis=1)
    streak = _tile_noise_2d(1024, 256, 256, 16, seed=112)
    streak = np.repeat(np.repeat(streak, 4, axis=0), 16, axis=1)
    grain = (n_m * 0.65 + streak * 0.35 - 0.5) * 0.085

    base_g = np.array([0.23, 0.25, 0.28], dtype=np.float32)[None, None, :] + grain[:, :, None]
    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_gunmetal_4k.png"), sz, sz)
    alb_g = _alpha_over(base_g, st_g) if st_g is not None else base_g
    paint_a = st_g[:, :, 3] if st_g is not None else np.zeros((sz, sz), dtype=np.float32)

    # Band 5 (V < 0.21875): Heavy Arcadia Mars dust + dried basalt-lavacrete splatter!
    v_g = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    low_band = np.clip((0.22 - v_g) / 0.16, 0.0, 1.0)
    splat_n = _fbm_2d(1024, 1024, 24, 4, seed=113)
    splat_n = np.repeat(np.repeat(splat_n, 4, axis=0), 4, axis=1)
    dust_w = np.clip(low_band * (0.45 + n_m * 0.78) * 0.68, 0.0, 0.78)
    mortar_w = np.clip(low_band * np.clip((splat_n - 0.52) * 3.4, 0.0, 1.0) * 0.65, 0.0, 0.72)
    # Very subtle dust edge on placard bands (keeps typography razor-sharp!)
    subtle_dust = (v_g >= 0.22).astype(np.float32) * np.clip((n_m - 0.58) * 0.40, 0.0, 0.14) * (1.0 - paint_a * 0.75)

    alb_g = alb_g * (1.0 - dust_w[:, :, None]) + mars_dust * dust_w[:, :, None]
    alb_g = alb_g * (1.0 - mortar_w[:, :, None]) + dried_mortar * mortar_w[:, :, None]
    alb_g = alb_g * (1.0 - subtle_dust[:, :, None]) + mars_dust * subtle_dust[:, :, None]

    h_g = (ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + grain * 0.45 + mortar_w * 0.28
    nrm_g = _height_to_normal_gl(h_g, strength=3.4)
    ao_g = np.clip(0.92 + (h_g - 0.5) * 0.35 - dust_w * 0.14, 0.52, 1.0)
    rgh_g = np.clip(0.46 + grain * 1.3 + paint_a * 0.15 + dust_w * 0.44 + mortar_w * 0.46, 0.28, 0.96)
    met_g = np.clip(0.64 - paint_a * 0.52 - dust_w * 0.60 - mortar_w * 0.60, 0.02, 0.86)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["gunmetal"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_m, streak, splat_n

    # -----------------------------------------------------------------------
    # 2. Mat_Al7075_Truss_2K (2048 x 2048 — Bead-blasted anodized 7075-T6 Al)
    #    V 0.45..1.00: Crisp machined aerospace 7075-Al
    #    V 0.22..0.45: Dried basalt-lavacrete mortar splatter (silo cone / nozzle / trowels!)
    #    V 0.00..0.22: Arcadia red-brown dusty aluminum (lower crawler hardware!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Al7075_Truss_2K...")
    sz = 2048
    n_al = _fbm_2d(512, 512, 12, 4, seed=211)
    n_al = np.repeat(np.repeat(n_al, 4, axis=0), 4, axis=1)
    mill = _tile_noise_2d(512, 128, 256, 12, seed=212)
    mill = np.repeat(np.repeat(mill, 4, axis=0), 16, axis=1)
    sp_al = _fbm_2d(512, 512, 22, 4, seed=213)
    sp_al = np.repeat(np.repeat(sp_al, 4, axis=0), 4, axis=1)

    alb_al = np.array([0.72, 0.74, 0.77], dtype=np.float32)[None, None, :] + (n_al[:, :, None] - 0.5) * 0.08 + (mill[:, :, None] - 0.5) * 0.035
    v_al = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    m_dust_al = np.clip((0.23 - v_al) / 0.14, 0.0, 1.0) * (0.45 + n_al * 0.72) * 0.66
    m_mort_al = ((v_al >= 0.22) & (v_al < 0.45)).astype(np.float32) * np.clip((sp_al - 0.34) * 2.5, 0.0, 1.0) * 0.78
    alb_al = alb_al * (1.0 - m_dust_al[:, :, None]) + mars_dust * m_dust_al[:, :, None]
    alb_al = alb_al * (1.0 - m_mort_al[:, :, None]) + dried_mortar * m_mort_al[:, :, None]

    h_al = 0.5 + (n_al - 0.5) * 0.22 + (mill - 0.5) * 0.16 + m_mort_al * 0.34
    nrm_al = _height_to_normal_gl(h_al, strength=2.2)
    ao_al = np.clip(0.93 + (n_al - 0.5) * 0.14 - m_mort_al * 0.14, 0.65, 1.0)
    rgh_al = np.clip(0.42 + (n_al - 0.5) * 0.10 + m_dust_al * 0.48 + m_mort_al * 0.52, 0.26, 0.96)
    met_al = np.clip(0.54 - m_dust_al * 0.50 - m_mort_al * 0.50, 0.04, 0.66)
    orm_al = np.stack((ao_al, rgh_al, met_al), axis=-1)

    mats["al7075"] = (
        _save_rgba_png(alb_al, os.path.join(TEX_DIR, "pbr_al7075_alb.png"), "sRGB"),
        _save_rgba_png(orm_al, os.path.join(TEX_DIR, "pbr_al7075_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_al, os.path.join(TEX_DIR, "pbr_al7075_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 3. Mat_CFRP_Struts_2K (1024 x 1024 — matching CON-ROOF-01 2x2 twill CFRP!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_CFRP_Struts_2K...")
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    cell = 8
    cx = (xx // cell) % 4
    cy = (yy // cell) % 4
    twill = (((cx + cy) % 4) < 2).astype(np.float32)
    fx = (xx % cell) / float(cell)
    fy = (yy % cell) / float(cell)
    weave_h = twill * (0.5 + 0.5 * np.sin(fx * math.pi)) + (1.0 - twill) * (0.5 + 0.5 * np.sin(fy * math.pi))
    n_cf = _fbm_2d(sz, sz, 12, 3, seed=311)

    alb_cf = np.array([0.135, 0.145, 0.165], dtype=np.float32)[None, None, :] + (weave_h[:, :, None] - 0.5) * 0.055
    dust_cf = np.clip((n_cf - 0.62) * 0.55, 0.0, 0.18)
    alb_cf = alb_cf * (1.0 - dust_cf[:, :, None]) + mars_dust * dust_cf[:, :, None]
    nrm_cf = _height_to_normal_gl(weave_h * 0.5 + n_cf * 0.08, strength=1.8)
    ao_cf = np.clip(0.84 + weave_h * 0.16, 0.70, 1.0)
    rgh_cf = np.clip(0.44 + (1.0 - twill) * 0.08 + dust_cf * 0.44, 0.30, 0.90)
    met_cf = np.full((sz, sz), 0.12, dtype=np.float32) * (1.0 - dust_cf)
    orm_cf = np.stack((ao_cf, rgh_cf, met_cf), axis=-1)

    mats["cfrp"] = (
        _save_rgba_png(alb_cf, os.path.join(TEX_DIR, "pbr_cfrp_alb.png"), "sRGB"),
        _save_rgba_png(orm_cf, os.path.join(TEX_DIR, "pbr_cfrp_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_cf, os.path.join(TEX_DIR, "pbr_cfrp_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 4. Mat_SafetyOchre_2K (2048 x 2048 — weathered muted Meridian #BD7D26)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_SafetyOchre_2K...")
    sz = 2048
    n_o = _fbm_2d(512, 512, 8, 4, seed=411)
    n_o = np.repeat(np.repeat(n_o, 4, axis=0), 4, axis=1)
    base_o = np.array([0.741, 0.490, 0.149], dtype=np.float32)[None, None, :] + (n_o[:, :, None] - 0.5) * 0.085
    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_2k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_2k.png"), sz, sz)
    alb_o = _alpha_over(base_o, st_o) if st_o is not None else base_o

    v_o = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    chip = ((n_o > 0.77) & ((v_o < 0.04) | (v_o > 0.96) | ((v_o > 0.48) & (v_o < 0.52)))).astype(np.float32) * 0.72
    dust_o = np.clip((0.18 - v_o) / 0.18, 0.0, 1.0) * (0.42 + n_o * 0.72) * 0.52
    alb_o = alb_o * (1.0 - chip[:, :, None]) + np.array([0.62, 0.65, 0.68], dtype=np.float32) * chip[:, :, None]
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust * dust_o[:, :, None]

    h_o = (ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_o - 0.5) * 0.06 - chip * 0.06
    nrm_o = _height_to_normal_gl(h_o, strength=2.6)
    ao_o = np.clip(0.94 + (h_o - 0.5) * 0.30, 0.60, 1.0)
    rgh_o = np.clip(0.54 + (n_o - 0.5) * 0.12 - chip * 0.22 + dust_o * 0.38, 0.26, 0.95)
    met_o = np.clip(0.14 + chip * 0.62 - dust_o * 0.14, 0.0, 0.85)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    mats["ochre"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_ochre_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 5. Mat_Kapton_MLI_2K (2048 x 2048 — Faceted crinkled spacecraft gold Kapton MLI!)
    #    V 0.20..1.00: Warm faceted gold Kapton MLI silo blanket w/ Kapton tape seams
    #    V 0.00..0.20: Crinkled aluminized silver MLI thermal wrap (slurry pipe joints!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Kapton_MLI_2K (faceted gold/silver Kapton foil)...")
    sz = 2048
    yy, xx = np.mgrid[0:sz, 0:sz]
    u_k = xx / float(sz)
    v_k = yy / float(sz)
    w1 = _tile_noise_2d(512, 512, 12, 12, seed=511)
    w1 = np.repeat(np.repeat(w1, 4, axis=0), 4, axis=1) * 0.14
    w2 = _tile_noise_2d(512, 512, 24, 24, seed=512)
    w2 = np.repeat(np.repeat(w2, 4, axis=0), 4, axis=1) * 0.08

    f1 = np.abs(((u_k * 12.0 + v_k * 10.0 + w1 * 8.0) % 1.0) * 2.0 - 1.0)
    f2 = np.abs(((u_k * 15.0 - v_k * 11.0 + w2 * 9.0) % 1.0) * 2.0 - 1.0)
    f3 = np.abs(((u_k * 29.0 + v_k * 25.0 + w1 * 12.0) % 1.0) * 2.0 - 1.0)
    crinkle = np.minimum(f1, f2) * 0.56 + np.maximum(f1, f2) * 0.25 + f3 * 0.19
    tape = ((xx % 512 < 12) | (yy % 512 < 12)).astype(np.float32)
    h_k = crinkle * (1.0 - tape * 0.65) + tape * 0.58

    gold_c = np.array([0.84, 0.62, 0.20], dtype=np.float32)[None, None, :] * (0.74 + 0.44 * crinkle[:, :, None])
    silv_c = np.array([0.74, 0.76, 0.79], dtype=np.float32)[None, None, :] * (0.76 + 0.42 * crinkle[:, :, None])
    is_silv = (v_k < 0.20).astype(np.float32)[:, :, None]
    foil_base = gold_c * (1.0 - is_silv) + silv_c * is_silv

    # Dust trapped in deep foil valleys + heavier near bottom seam of silo
    low_silo_dust = np.clip((0.36 - v_k) / 0.18, 0.0, 1.0) * (v_k >= 0.20).astype(np.float32) * 0.36
    dust_k = np.clip((0.25 - crinkle) * 1.05 + low_silo_dust, 0.0, 0.45)
    alb_k = foil_base * (1.0 - dust_k[:, :, None]) + mars_dust * dust_k[:, :, None]
    nrm_k = _height_to_normal_gl(h_k, strength=7.2)
    ao_k = np.clip(0.76 + crinkle * 0.24, 0.56, 1.0)
    rgh_k = np.clip(0.26 + (1.0 - crinkle) * 0.15 + dust_k * 0.48, 0.17, 0.90)
    met_k = np.clip(0.89 - dust_k * 0.78, 0.10, 0.95)
    orm_k = np.stack((ao_k, rgh_k, met_k), axis=-1)

    mats["kapton"] = (
        _save_rgba_png(alb_k, os.path.join(TEX_DIR, "pbr_kapton_alb.png"), "sRGB"),
        _save_rgba_png(orm_k, os.path.join(TEX_DIR, "pbr_kapton_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_k, os.path.join(TEX_DIR, "pbr_kapton_nrm.png"), "Non-Color"),
    )
    del alb_k, orm_k, nrm_k, f1, f2, f3, w1, w2

    # -----------------------------------------------------------------------
    # 6. Mat_White_Z93_2K (2048 x 2048 — Matte-white NASA Z-93 thermal radiators)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_White_Z93_2K...")
    sz = 2048
    n_z = _fbm_2d(512, 512, 10, 4, seed=611)
    n_z = np.repeat(np.repeat(n_z, 4, axis=0), 4, axis=1)
    base_z = np.array([0.87, 0.86, 0.835], dtype=np.float32)[None, None, :] + (n_z[:, :, None] - 0.5) * 0.036
    st_z = _load_img_rgba(os.path.join(TEX_DIR, "stencil_z93_2k.png"), sz, sz)
    ht_z = _load_img_rgba(os.path.join(TEX_DIR, "height_z93_2k.png"), sz, sz)
    alb_z = _alpha_over(base_z, st_z) if st_z is not None else base_z

    u_z = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    v_z = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    edge_d = np.maximum(
        np.maximum(np.clip((0.06 - u_z) / 0.06, 0.0, 1.0), np.clip((u_z - 0.94) / 0.06, 0.0, 1.0)),
        np.maximum(np.clip((0.05 - v_z) / 0.05, 0.0, 1.0), np.clip((v_z - 0.95) / 0.05, 0.0, 1.0)),
    )
    dust_z = edge_d * 0.28 * (0.45 + n_z * 0.80)
    alb_z = alb_z * (1.0 - dust_z[:, :, None]) + mars_dust * dust_z[:, :, None]

    h_z = (ht_z[:, :, 0] if ht_z is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_z - 0.5) * 0.04
    nrm_z = _height_to_normal_gl(h_z, strength=2.4)
    ao_z = np.clip(0.95 + (h_z - 0.5) * 0.30, 0.65, 1.0)
    rgh_z = np.clip(0.78 + (n_z - 0.5) * 0.08 + dust_z * 0.16, 0.60, 0.96)
    met_z = np.full((sz, sz), 0.02, dtype=np.float32)
    orm_z = np.stack((ao_z, rgh_z, met_z), axis=-1)

    mats["z93"] = (
        _save_rgba_png(alb_z, os.path.join(TEX_DIR, "pbr_z93_alb.png"), "sRGB"),
        _save_rgba_png(orm_z, os.path.join(TEX_DIR, "pbr_z93_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_z, os.path.join(TEX_DIR, "pbr_z93_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 7. Mat_Ti_Tracks_PTFE_2K (1024 x 1024 — 3 Specialized Weathering Bands):
    #    V 0.00..0.38: Dusty wear-polished titanium crawler track cleats & belt (real CC0 regolith dust!)
    #    V 0.38..0.68: Pleated dark-grey PTFE dust bellows & trace-heated corrugated slurry conduit
    #    V 0.68..1.00: Dark sintered refractory ceramic RF choke skirt + dried lavacrete nozzle crust
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Ti_Tracks_PTFE_2K...")
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    u = xx / float(sz)
    v = yy / float(sz)
    n_t = _fbm_2d(sz, sz, 14, 4, seed=711)
    rib_x = 0.5 + 0.5 * np.sin(u * 28.0 * math.tau)
    pleat = 0.5 + 0.5 * np.sin(v * 95.0 * math.tau)
    cer_n = _fbm_2d(sz, sz, 32, 4, seed=712)

    m_trk = (v < 0.38).astype(np.float32)
    m_ptfe = ((v >= 0.38) & (v < 0.68)).astype(np.float32)
    m_cer = (v >= 0.68).astype(np.float32)

    # Band 1: Titanium track cleats heavily packed in Arcadia Mars soil on grooves, scuffed Ti on crests!
    ti_metal = np.array([0.42, 0.44, 0.47], dtype=np.float32)[None, None, :] * (0.82 + 0.28 * rib_x[:, :, None])
    soil_col = cc0_reg[:, :, :3] * 0.95 if cc0_reg is not None else mars_dust[None, None, :]
    trk_dust = np.clip(0.55 + (n_t - 0.5) * 0.55 - rib_x * 0.30, 0.14, 0.88)
    col_trk = ti_metal * (1.0 - trk_dust[:, :, None]) + soil_col * trk_dust[:, :, None]

    # Band 2: Pleated dark PTFE bellows & trace-heated slurry hose
    col_ptfe = np.array([0.19, 0.20, 0.22], dtype=np.float32)[None, None, :] * (0.76 + 0.34 * pleat[:, :, None])
    ptfe_dust = np.clip((1.0 - pleat) * 0.32 * n_t, 0.0, 0.25)
    col_ptfe = col_ptfe * (1.0 - ptfe_dust[:, :, None]) + mars_dust * ptfe_dust[:, :, None]

    # Band 3: Dark sintered refractory ceramic RF choke skirt (left U<0.55) / dried basalt mortar crust (U>=0.55)
    cer_base = np.array([0.15, 0.15, 0.16], dtype=np.float32)[None, None, :] + (cer_n[:, :, None] - 0.5) * 0.06
    mort_base = (cc0_bas[:, :, :3] * 0.55 + dried_mortar * 0.55) if cc0_bas is not None else dried_mortar[None, None, :]
    is_mort = (u >= 0.55).astype(np.float32)[:, :, None]
    col_cer = cer_base * (1.0 - is_mort) + mort_base * is_mort

    alb_t = col_trk * m_trk[:, :, None] + col_ptfe * m_ptfe[:, :, None] + col_cer * m_cer[:, :, None]
    h_t = (rib_x * 0.5 + n_t * 0.4) * m_trk + pleat * m_ptfe + (cer_n * 0.7) * m_cer
    nrm_t = _height_to_normal_gl(h_t, strength=3.6)
    ao_t = np.clip(0.74 + h_t * 0.26, 0.52, 1.0)
    rgh_t = ((0.38 + trk_dust * 0.54) * m_trk) + (0.78 * m_ptfe) + ((0.84 + is_mort[:, :, 0] * 0.12) * m_cer)
    met_t = ((0.76 * (1.0 - trk_dust * 0.88)) * m_trk) + (0.04 * m_ptfe) + (0.05 * m_cer)
    orm_t = np.stack((ao_t, rgh_t, met_t), axis=-1)

    mats["tracks_ptfe"] = (
        _save_rgba_png(alb_t, os.path.join(TEX_DIR, "pbr_tracks_ptfe_alb.png"), "sRGB"),
        _save_rgba_png(orm_t, os.path.join(TEX_DIR, "pbr_tracks_ptfe_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_t, os.path.join(TEX_DIR, "pbr_tracks_ptfe_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 8. Mat_Copper_Waveguide_1K (512 x 512 — Brass/gold waveguide horns, 500V pads, nozzle heater)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Copper_Waveguide_1K...")
    sz = 512
    n_c = _fbm_2d(sz, sz, 10, 3, seed=811)
    mill_c = _tile_noise_2d(sz, sz, 128, 8, seed=812)
    alb_c = np.array([0.78, 0.56, 0.26], dtype=np.float32)[None, None, :] + (n_c[:, :, None] - 0.5) * 0.08
    nrm_c = _height_to_normal_gl(n_c * 0.3 + mill_c * 0.25, strength=1.5)
    orm_c = np.stack((
        np.clip(0.90 + (n_c - 0.5) * 0.14, 0.72, 1.0),
        np.clip(0.30 + (n_c - 0.5) * 0.12, 0.18, 0.55),
        np.full((sz, sz), 0.88, dtype=np.float32),
    ), axis=-1)
    mats["copper"] = (
        _save_rgba_png(alb_c, os.path.join(TEX_DIR, "pbr_copper_alb.png"), "sRGB"),
        _save_rgba_png(orm_c, os.path.join(TEX_DIR, "pbr_copper_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_c, os.path.join(TEX_DIR, "pbr_copper_nrm.png"), "Non-Color"),
    )

    return mats


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> dict:
    """Creates exactly 9 glTF-clean PBR materials (<= 9 budget)."""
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
        "gunmetal": make_pbr("Mat_Gunmetal_Chassis_4K", "gunmetal", normal_str=0.85),
        "al7075": make_pbr("Mat_Al7075_Truss_2K", "al7075", normal_str=0.60),
        "cfrp": make_pbr("Mat_CFRP_Struts_2K", "cfrp", normal_str=0.65),
        "ochre": make_pbr("Mat_SafetyOchre_2K", "ochre", normal_str=0.80),
        "kapton": make_pbr("Mat_Kapton_MLI_2K", "kapton", normal_str=1.05),
        "z93": make_pbr("Mat_White_Z93_2K", "z93", normal_str=0.75),
        "tracks_ptfe": make_pbr("Mat_Ti_Tracks_PTFE_2K", "tracks_ptfe", normal_str=0.95),
        "copper": make_pbr("Mat_Copper_Waveguide_1K", "copper", normal_str=0.55),
    }

    m_bcn = bpy.data.materials.new(name="Mat_Beacon_Amber")
    m_bcn.use_nodes = True
    bsdf = m_bcn.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.58, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.08, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.4
    mats["beacon"] = m_bcn

    return mats


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE AEROSPACE PRIMITIVES WITH EXPLICIT CLEAN UVs
# ---------------------------------------------------------------------------
UV_GUN_CLEAN = (0.02, 0.24, 0.98, 0.43)
UV_GUN_DUSTY = (0.02, 0.02, 0.98, 0.20)
UV_GUN_BANNER = (0.004, 0.846, 0.996, 0.996)
UV_GUN_RF = (0.006, 0.584, 0.494, 0.840)
UV_GUN_SILO = (0.506, 0.584, 0.994, 0.840)
UV_GUN_DOCK = (0.006, 0.452, 0.494, 0.576)
UV_GUN_DRIVE = (0.506, 0.452, 0.994, 0.576)

UV_AL_CLEAN = (0.04, 0.48, 0.96, 0.96)
UV_AL_MORTAR = (0.04, 0.24, 0.96, 0.43)
UV_AL_DUSTY = (0.04, 0.02, 0.96, 0.20)

UV_OCH_CLEAN = (0.02, 0.04, 0.98, 0.48)
UV_OCH_WARN = (0.01, 0.51, 0.99, 0.74)
UV_OCH_HAZ = (0.02, 0.76, 0.98, 0.98)

UV_KAP_GOLD = (0.02, 0.24, 0.98, 0.98)
UV_KAP_SILV = (0.02, 0.02, 0.98, 0.18)

UV_Z93_SINT = (0.02, 0.58, 0.98, 0.98)
UV_Z93_PWR = (0.02, 0.16, 0.98, 0.56)
UV_Z93_CLEAN = (0.10, 0.06, 0.90, 0.13)

UV_TRK_TREAD = (0.02, 0.02, 0.98, 0.36)
UV_TRK_PTFE = (0.02, 0.40, 0.98, 0.66)
UV_TRK_CER = (0.02, 0.70, 0.52, 0.98)
UV_TRK_MORT = (0.57, 0.70, 0.98, 0.98)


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
    """Adds a crisp non-mirrored planar stencil quad with exact UV corners (BL, BR, TR, TL)."""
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
    u_segs: int = 6,
    v_rings: int = 4,
):
    mat = Matrix.Translation(gvec(*center_g))
    ret = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_rings, radius=radius, matrix=mat)
    vset = set(ret["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True
    _set_uv_rect(bm, faces, uv_box)
    return faces


def add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos_g: tuple[float, float, float],
    axis_g: tuple[float, float, float],
    radius: float,
    height: float,
    mat_idx: int,
    uv_box: tuple[float, float, float, float] = UV_AL_CLEAN,
):
    ax = Vector(axis_g).normalized()
    p1 = (pos_g[0] + ax.x * height, pos_g[1] + ax.y * height, pos_g[2] + ax.z * height)
    add_cyl_between(bm, pos_g, p1, radius, radius, 6, mat_idx, uv_box, cap=True, smooth=False)


def add_poly_pipe(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    joint_mat_idx: int | None = None,
    joint_uv: tuple[float, float, float, float] | None = None,
):
    """Connects a multi-waypoint pipe/hose cleanly with mitered spherical elbow joints."""
    for i in range(len(pts_g) - 1):
        add_cyl_between(bm, pts_g[i], pts_g[i + 1], radius, radius, segs, mat_idx, uv_box, cap=(i == 0 or i == len(pts_g) - 2))
        if i < len(pts_g) - 2:
            jm = joint_mat_idx if joint_mat_idx is not None else mat_idx
            juv = joint_uv if joint_uv is not None else uv_box
            add_sphere_node(bm, pts_g[i + 1], radius * 1.12, jm, juv, u_segs=8, v_rings=6)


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
    obj.empty_display_size = 0.25
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = gvec(*loc_g)
    obj.rotation_mode = "YXZ"
    if rot_e is not None:
        obj.rotation_euler = rot_e
    return obj


# ---------------------------------------------------------------------------
# 1. ARTICULATED TITANIUM CRAWLER-TRACK POD (ZERO RAILS! y_min = 0.000 m!)
# ---------------------------------------------------------------------------
def build_crawler_pod(
    name: str,
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    outboard_z_sign: float,
    mat_list: list,
    m_idx: dict,
):
    """
    Wide low-ground-pressure articulated titanium open-cleat crawler-track pod (1.70 m L x 0.72 m W).
    Includes:
      - Continuous track belt + 22 wide titanium open-cleat grousers (bottom flush y = 0.000 m!)
      - Sealed harmonic-drive sprocket (+X) & tensioner idler (-X) + 3 road rollers + 1 carrier roller
      - Armored gunmetal track side-frames + muted safety-ochre rock-deflector end bumpers
      - Hydraulic-free electromechanical ball-screw leveling jack in pleated PTFE dust bellows
      - Optical / laser ground-index odometry pod mounted on outboard leading flank!
    """
    bm = bmesh.new()

    x_s = 0.62        # Sprocket (+X) / Idler (-X) axle offset
    y_c = 0.230       # Axle height: R_belt(0.206) + cleat(0.024) = 0.230 -> bottom flush y=0.000!
    r_belt = 0.206
    t_belt = 0.026
    h_cleat = 0.024
    track_w = 0.72    # Wide low-ground-pressure stance (~13.7 kPa!)
    half_w = track_w * 0.5

    # Build obround track perimeter path points (x, y) & outward normals (nx, ny)
    def sample_obround(n_arc: int = 8):
        pts = []
        # Bottom straight (-x_s -> +x_s at y = y_c - r_belt)
        for i in range(5):
            t = i / 5.0
            pts.append((-x_s + t * (2.0 * x_s), y_c - r_belt, 0.0, -1.0))
        # Front semicircle (+x_s, y_c), angle -pi/2 -> +pi/2
        for i in range(n_arc):
            a = -math.pi * 0.5 + (i / n_arc) * math.pi
            pts.append((x_s + math.cos(a) * r_belt, y_c + math.sin(a) * r_belt, math.cos(a), math.sin(a)))
        # Top straight (+x_s -> -x_s at y = y_c + r_belt)
        for i in range(5):
            t = i / 5.0
            pts.append((x_s - t * (2.0 * x_s), y_c + r_belt, 0.0, 1.0))
        # Rear semicircle (-x_s, y_c), angle +pi/2 -> 3*pi/2
        for i in range(n_arc):
            a = math.pi * 0.5 + (i / n_arc) * math.pi
            pts.append((-x_s + math.cos(a) * r_belt, y_c + math.sin(a) * r_belt, math.cos(a), math.sin(a)))
        return pts

    ob_pts = sample_obround(6)
    n_ob = len(ob_pts)
    # Continuous track belt loop (extruded thick ring along Z in [-half_w, +half_w])
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = UV_TRK_TREAD
    ring_out_l, ring_out_r, ring_in_l, ring_in_r = [], [], [], []
    for x, y, nx, ny in ob_pts:
        xi, yi = x - nx * t_belt, y - ny * t_belt
        ring_out_l.append(bm.verts.new(gvec(x, y, -half_w)))
        ring_out_r.append(bm.verts.new(gvec(x, y, +half_w)))
        ring_in_l.append(bm.verts.new(gvec(xi, yi, -half_w)))
        ring_in_r.append(bm.verts.new(gvec(xi, yi, +half_w)))

    belt_faces = []
    for i in range(n_ob):
        j = (i + 1) % n_ob
        # Outer tread face, inner face, and both side rims
        f_out = bm.faces.new((ring_out_l[i], ring_out_l[j], ring_out_r[j], ring_out_r[i]))
        f_in = bm.faces.new((ring_in_r[i], ring_in_r[j], ring_in_l[j], ring_in_l[i]))
        f_sl = bm.faces.new((ring_in_l[i], ring_in_l[j], ring_out_l[j], ring_out_l[i]))
        f_sr = bm.faces.new((ring_out_r[i], ring_out_r[j], ring_in_r[j], ring_in_r[i]))
        for f in (f_out, f_in, f_sl, f_sr):
            f.material_index = m_idx["tracks_ptfe"]
            f.smooth = False
            belt_faces.append(f)
    _set_uv_rect(bm, belt_faces, UV_TRK_TREAD)

    # 22 Wide Titanium Open-Cleat Grousers evenly distributed around obround!
    # Compute cumulative perimeter arclength
    arc_s = [0.0]
    for i in range(n_ob):
        x0, y0 = ob_pts[i][0], ob_pts[i][1]
        x1, y1 = ob_pts[(i + 1) % n_ob][0], ob_pts[(i + 1) % n_ob][1]
        arc_s.append(arc_s[-1] + math.hypot(x1 - x0, y1 - y0))
    total_perim = arc_s[-1]
    n_cleats = 20
    for ci in range(n_cleats):
        s_tgt = (ci + 0.5) * (total_perim / n_cleats)
        # Find segment
        seg = 0
        while seg < n_ob - 1 and arc_s[seg + 1] < s_tgt:
            seg += 1
        seg_len = max(arc_s[seg + 1] - arc_s[seg], 1e-6)
        frac = (s_tgt - arc_s[seg]) / seg_len
        p0 = ob_pts[seg]
        p1 = ob_pts[(seg + 1) % n_ob]
        px = p0[0] + (p1[0] - p0[0]) * frac
        py = p0[1] + (p1[1] - p0[1]) * frac
        nx = p0[2] + (p1[2] - p0[2]) * frac
        ny = p0[3] + (p1[3] - p0[3]) * frac
        nlen = math.hypot(nx, ny)
        nx, ny = nx / max(nlen, 1e-6), ny / max(nlen, 1e-6)
        # Ensure flat-bottom cleats sit strictly at y = 0.000 (center y = h_cleat * 0.5)
        if ny < -0.95:
            cx, cy = px, h_cleat * 0.5
            ang_z = 0.0
        else:
            cx, cy = px + nx * (h_cleat * 0.5), py + ny * (h_cleat * 0.5)
            # Tangent angle in Godot XY plane -> rotation around Godot Z (Blender -Y)
            ang_z = math.atan2(ny, nx) - math.pi * 0.5
        rot_m = Matrix.Rotation(-ang_z, 4, "Y")
        # Split open-cleat titanium grouser (left & right wide paddles w/ center soil-relief slot!)
        for z_off in (-0.195, 0.195):
            add_box(bm, (cx, cy, z_off), (0.048, h_cleat, 0.32), m_idx["tracks_ptfe"], UV_TRK_TREAD, rot_m=rot_m)
        # Low center tie rib
        add_box(bm, (cx - nx * 0.004, cy - ny * 0.004, 0.0), (0.036, h_cleat * 0.65, 0.08), m_idx["al7075"], UV_AL_DUSTY, rot_m=rot_m)

    # Drive Sprocket (+X) & Tensioner Idler (-X) + Sealed Harmonic-Drive Hub Caps
    for sx, is_drive in ((x_s, True), (-x_s, False)):
        # Inner drum
        add_cyl_between(bm, (sx, y_c, -half_w * 0.90), (sx, y_c, +half_w * 0.90), 0.172, 0.172, 10, m_idx["gunmetal"], UV_GUN_DUSTY)
        # Twin toothed sprocket flange rings
        for zf in (-0.24, 0.24):
            add_cyl_between(bm, (sx, y_c, zf - 0.03), (sx, y_c, zf + 0.03), 0.192, 0.192, 10, m_idx["al7075"], UV_AL_DUSTY)
        # Protruding sealed harmonic-drive motor housing cap on both flanks
        cap_r = 0.125 if is_drive else 0.095
        cap_out = half_w + (0.095 if is_drive else 0.055)
        add_cyl_between(bm, (sx, y_c, -cap_out), (sx, y_c, cap_out), cap_r, cap_r, 10, m_idx["gunmetal"], UV_GUN_CLEAN)
        for zs in (-1.0, 1.0):
            add_cyl_between(
                bm,
                (sx, y_c, zs * cap_out),
                (sx, y_c, zs * (cap_out + 0.025)),
                cap_r * 0.80,
                cap_r * 0.70,
                8,
                m_idx["al7075"],
                UV_AL_CLEAN,
            )
            for bi in range(6):
                ba = bi * math.tau / 6.0
                add_hex_bolt(
                    bm,
                    (sx + math.cos(ba) * cap_r * 0.68, y_c + math.sin(ba) * cap_r * 0.68, zs * (cap_out + 0.022)),
                    (0.0, 0.0, zs),
                    0.011,
                    0.012,
                    m_idx["al7075"],
                )

    # 3 Lower Bogie Road Rollers + 1 Upper Carrier Roller
    for rx in (-0.31, 0.0, 0.31):
        add_cyl_between(bm, (rx, 0.142, -half_w * 0.86), (rx, 0.142, half_w * 0.86), 0.088, 0.088, 8, m_idx["gunmetal"], UV_GUN_DUSTY)
        add_cyl_between(bm, (rx, 0.142, -half_w - 0.045), (rx, 0.142, half_w + 0.045), 0.042, 0.042, 6, m_idx["al7075"], UV_AL_DUSTY)
    add_cyl_between(bm, (0.0, 0.352, -half_w * 0.84), (0.0, 0.352, half_w * 0.84), 0.056, 0.056, 6, m_idx["gunmetal"], UV_GUN_CLEAN)

    # Armored Gunmetal Bogie Side-Frames (strictly outside track belt width z = ±0.39 m)
    for zs in (-1.0, 1.0):
        zf = zs * (half_w + 0.032)
        add_box(bm, (0.0, 0.255, zf), (1.36, 0.17, 0.055), m_idx["gunmetal"], UV_GUN_DUSTY, bevel=0.012)
        # Side warning plate strip (safety-ochre caution!)
        q_z = zf + zs * 0.029
        if zs > 0:
            add_stencil_quad(bm, (-0.34, 0.20, q_z), (0.34, 0.20, q_z), (0.34, 0.31, q_z), (-0.34, 0.31, q_z), m_idx["ochre"], UV_OCH_WARN)
        else:
            add_stencil_quad(bm, (0.34, 0.20, q_z), (-0.34, 0.20, q_z), (-0.34, 0.31, q_z), (0.34, 0.31, q_z), m_idx["ochre"], UV_OCH_WARN)

    # Muted Safety-Ochre Rock-Deflector End Bumpers (x = ±0.885 m, clear of 0.850 m cleat sweep!)
    for xs in (-1.0, 1.0):
        # Twin side mounting brackets reaching from bogie frame out to end bumper
        for zs in (-1.0, 1.0):
            add_box(bm, (xs * 0.77, 0.31, zs * (half_w + 0.032)), (0.24, 0.075, 0.045), m_idx["gunmetal"], UV_GUN_CLEAN)
        # Chamfered ochre hazard bumper bar across full track width
        add_box(bm, (xs * 0.90, 0.32, 0.0), (0.075, 0.11, track_w + 0.12), m_idx["ochre"], UV_OCH_HAZ, bevel=0.014)

    # Articulated Rocker Yoke Arch (straddles OVER top track belt at y=0.51..0.57 m -> ZERO clip w/ y=0.460 cleats!)
    for zs in (-1.0, 1.0):
        zf = zs * (half_w + 0.052)
        # Vertical trunnion cheek plates rising from bogie center pivot
        add_box(bm, (0.0, 0.39, zf), (0.28, 0.32, 0.06), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012)
        add_cyl_between(bm, (0.0, 0.26, zf - 0.045), (0.0, 0.26, zf + 0.045), 0.068, 0.068, 10, m_idx["al7075"], UV_AL_CLEAN)
    # Overhead yoke crown beam
    add_box(bm, (0.0, 0.535, 0.0), (0.36, 0.085, track_w + 0.17), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.015)

    # Hydraulic-Free Electromechanical Leveling Jack Column (y = 0.57..0.94 m -> bolts into A-frame tie-beam!)
    # Central pleated PTFE dust bellows protecting sealed planetary ball-screw
    add_cyl_between(bm, (0.0, 0.57, 0.0), (0.0, 0.87, 0.0), 0.112, 0.112, 14, m_idx["tracks_ptfe"], UV_TRK_PTFE)
    # Base & top machined 7075-Al mounting flanges
    add_cyl_between(bm, (0.0, 0.56, 0.0), (0.0, 0.60, 0.0), 0.155, 0.145, 12, m_idx["al7075"], UV_AL_CLEAN)
    add_cyl_between(bm, (0.0, 0.86, 0.0), (0.0, 0.94, 0.0), 0.165, 0.175, 12, m_idx["al7075"], UV_AL_CLEAN)
    # Twin external guide rods (anti-rotation linear shafts)
    for gx in (-0.155, 0.155):
        add_cyl_between(bm, (gx, 0.56, 0.0), (gx, 0.94, 0.0), 0.028, 0.028, 8, m_idx["al7075"], UV_AL_CLEAN)
    # Top square bolt plate flush against A-frame lower beam underside (y = 0.92 m)
    add_box(bm, (0.0, 0.915, 0.0), (0.44, 0.055, 0.44), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
    for bx in (-0.17, 0.17):
        for bz in (-0.17, 0.17):
            add_hex_bolt(bm, (bx, 0.89, bz), (0.0, -1.0, 0.0), 0.016, 0.022, m_idx["al7075"])

    # Optical / Laser Ground-Index Odometry Pod (precision ±1 mm rail-free positioning!)
    oz = outboard_z_sign * (half_w + 0.135)
    add_box(bm, (0.40, 0.46, oz * 0.88), (0.14, 0.05, 0.14), m_idx["al7075"], UV_AL_CLEAN)  # Bracket arm
    add_box(bm, (0.42, 0.45, oz), (0.24, 0.14, 0.15), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012)
    add_box(bm, (0.42, 0.525, oz), (0.22, 0.025, 0.13), m_idx["ochre"], UV_OCH_CLEAN)
    # Downward-angled laser-odometry optical barrel
    add_cyl_between(bm, (0.44, 0.40, oz), (0.48, 0.30, oz + outboard_z_sign * 0.03), 0.044, 0.050, 10, m_idx["tracks_ptfe"], UV_TRK_CER)
    add_cyl_between(bm, (0.48, 0.30, oz + outboard_z_sign * 0.03), (0.485, 0.292, oz + outboard_z_sign * 0.032), 0.036, 0.036, 10, m_idx["copper"], (0.1, 0.1, 0.9, 0.9))
    # Tiny amber active-index LED
    add_box(bm, (0.542, 0.46, oz), (0.015, 0.028, 0.038), m_idx["beacon"], (0.0, 0.0, 1.0, 1.0))
    # Shielded sensor flex conduit into jack column
    add_poly_pipe(
        bm,
        [(0.31, 0.46, oz), (0.18, 0.58, oz * 0.72), (0.09, 0.76, outboard_z_sign * 0.12)],
        0.018,
        6,
        m_idx["tracks_ptfe"],
        UV_TRK_PTFE,
    )

    return finalize_mesh_obj(name, bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 2. A-FRAME OPEN AL/CFRP PORTAL LEG (South @ z=-7.70, North @ z=+8.80)
# ---------------------------------------------------------------------------
def build_aframe_leg(
    name: str,
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    outboard_z_sign: float,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Open 7075-Al + CFRP aerospace A-frame portal leg bridging the 2 crawler-track pods (x=±1.75 m)
    up to the PortalTruss_Main saddle cap (y=5.46..6.18 m).
    """
    bm = bmesh.new()

    # --- Lower Horizontal Structural Tie-Beam (y = 0.94..1.16 m, x in [-2.02, +2.02]) ---
    for zc in (-0.34, 0.34):
        add_box(bm, (0.0, 1.04, zc), (4.04, 0.20, 0.14), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.014)
        # Safety-ochre end bumpers on lower tie-beam
        for xs in (-1.0, 1.0):
            add_box(bm, (xs * 2.04, 1.04, zc), (0.09, 0.21, 0.155), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.010)
    # Cross-bracing plates over the 2 crawler jack saddles (x=±1.75) and center
    for cx in (-1.75, -0.88, 0.0, 0.88, 1.75):
        add_box(bm, (cx, 1.04, 0.0), (0.36 if abs(cx) > 1.5 else 0.16, 0.18, 0.68), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
    # Side badge placard on outboard tie-beam face (0.95 x 0.25 m = 3.80:1!)
    qz = outboard_z_sign * 0.415
    if outboard_z_sign > 0:
        add_stencil_quad(bm, (-0.48, 0.92, qz), (0.48, 0.92, qz), (0.48, 1.17, qz), (-0.48, 1.17, qz), m_idx["gunmetal"], UV_GUN_DRIVE)
    else:
        add_stencil_quad(bm, (0.48, 0.92, qz), (-0.48, 0.92, qz), (-0.48, 1.17, qz), (0.48, 1.17, qz), m_idx["gunmetal"], UV_GUN_DRIVE)

    # --- Splayed Open 7075-Al + CFRP A-Frame Tower (y = 1.14 -> 5.49 m, 5 bays) ---
    y_levels = [1.14, 2.01, 2.88, 3.75, 4.62, TRUSS_BOT_Y]
    z_half = 0.34

    def leg_x(y: float) -> float:
        t = (y - y_levels[0]) / (y_levels[-1] - y_levels[0])
        return POD_X * (1.0 - t) + TRUSS_BOT_HX * t

    # 4 Main Inclined 7075-Al Tubular Chords
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            p_bot = (sx * POD_X, y_levels[0], sz * z_half)
            p_top = (sx * TRUSS_BOT_HX, y_levels[-1], sz * z_half)
            add_cyl_between(bm, p_bot, p_top, 0.062, 0.056, 8, m_idx["al7075"], UV_AL_CLEAN)
            # Lower clevis anchor foot bolted onto tie-beam
            add_box(bm, (sx * POD_X, 1.16, sz * z_half), (0.20, 0.14, 0.18), m_idx["al7075"], UV_AL_CLEAN, bevel=0.010)
            add_cyl_between(bm, (sx * POD_X, 1.18, sz * z_half - 0.11), (sx * POD_X, 1.18, sz * z_half + 0.11), 0.032, 0.032, 8, m_idx["gunmetal"], UV_GUN_CLEAN)

    # Node sockets, horizontal rungs, and matte dark CFRP Warren diagonal bracing!
    for bi in range(len(y_levels)):
        y = y_levels[bi]
        lx = leg_x(y)
        # 4 machined 7075-Al ball/clevis node sockets at each level
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                add_sphere_node(bm, (sx * lx, y, sz * z_half), 0.074, m_idx["al7075"], UV_AL_CLEAN)
        # Horizontal Z-rungs connecting front & back chords on each leg flank
        if bi > 0:
            for sx in (-1.0, 1.0):
                add_cyl_between(bm, (sx * lx, y, -z_half), (sx * lx, y, +z_half), 0.034, 0.034, 6, m_idx["al7075"], UV_AL_CLEAN)
        # Cross X-tie beams connecting West & East legs (upper 3 levels leave lower center open like reference A-frame!)
        if bi >= 2:
            for sz in (-1.0, 1.0):
                add_cyl_between(bm, (-lx, y, sz * z_half), (lx, y, sz * z_half), 0.036, 0.036, 6, m_idx["al7075"], UV_AL_CLEAN)

        # Bay diagonals between y_levels[bi] and y_levels[bi + 1]
        if bi < len(y_levels) - 1:
            y_nxt = y_levels[bi + 1]
            lx_nxt = leg_x(y_nxt)
            # Side-face CFRP zigzag bracing on BOTH legs (connecting z=-0.34 and z=+0.34)
            for sx in (-1.0, 1.0):
                if bi % 2 == 0:
                    add_cyl_between(bm, (sx * lx, y, -z_half), (sx * lx_nxt, y_nxt, +z_half), 0.028, 0.028, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
                else:
                    add_cyl_between(bm, (sx * lx, y, +z_half), (sx * lx_nxt, y_nxt, -z_half), 0.028, 0.028, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
            # Front/Back A-frame inner CFRP X-braces on upper 3 bays
            if bi >= 2:
                for sz in (-1.0, 1.0):
                    add_cyl_between(bm, (-lx, y, sz * z_half), (lx_nxt, y_nxt, sz * z_half), 0.028, 0.028, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
                    add_cyl_between(bm, (lx, y, sz * z_half), (-lx_nxt, y_nxt, sz * z_half), 0.028, 0.028, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
            else:
                # Knee corner diagonal gussets from lower tie-beam up to the splayed legs
                for sx in (-1.0, 1.0):
                    for sz in (-1.0, 1.0):
                        if bi == 0:
                            add_cyl_between(bm, (sx * 0.92, y_levels[0], sz * z_half), (sx * lx_nxt, y_nxt, sz * z_half), 0.032, 0.032, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))

    # --- Upper Portal Saddle Head Frame (y = 5.46..6.18 m, cradles PortalTruss_Main cleanly!) ---
    for sx in (-1.0, 1.0):
        # Vertical saddle stanchions linking lower chord (y=5.46) to upper chord (y=6.14)
        for sz in (-1.0, 1.0):
            add_cyl_between(bm, (sx * TRUSS_BOT_HX, TRUSS_BOT_Y, sz * z_half), (sx * TRUSS_TOP_HX, TRUSS_TOP_Y, sz * z_half), 0.052, 0.048, 8, m_idx["al7075"], UV_AL_CLEAN)
            add_sphere_node(bm, (sx * TRUSS_TOP_HX, TRUSS_TOP_Y, sz * z_half), 0.072, m_idx["al7075"], UV_AL_CLEAN)
        # Side corner gusset plate with ochre trim
        add_box(bm, (sx * 0.45, 5.76, 0.0), (0.055, 0.56, 0.82), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
        add_box(bm, (sx * 0.482, 5.56, 0.0), (0.018, 0.12, 0.78), m_idx["ochre"], UV_OCH_HAZ)
    # Top cross-bars + amber aerospace aviation strobe beacon on portal crown (y = 6.24 m)
    for sz in (-1.0, 1.0):
        add_cyl_between(bm, (-TRUSS_TOP_HX, TRUSS_TOP_Y, sz * z_half), (TRUSS_TOP_HX, TRUSS_TOP_Y, sz * z_half), 0.042, 0.042, 8, m_idx["al7075"], UV_AL_CLEAN)
    add_box(bm, (0.0, 6.18, 0.0), (0.24, 0.08, 0.24), m_idx["gunmetal"], UV_GUN_CLEAN)
    add_cyl_between(bm, (0.0, 6.22, 0.0), (0.0, 6.32, 0.0), 0.055, 0.042, 10, m_idx["beacon"], (0.0, 0.0, 1.0, 1.0))

    return finalize_mesh_obj(name, bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 3. SIDE-STRAPPED CANTILEVERED MIXER SILO (MixerSilo_Attached @ world z=-9.60)
# ---------------------------------------------------------------------------
def build_attached_mixer_silo(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Director Change #2:
    Ø 1.65 m x 4.20 m crinkled gold-MLI heated basalt-binder mixer silo (y = 0.68..4.88 m)
    mounted directly on an integrated cantilevered heavy-truss carrier cradle bolted onto
    CrawlerLeg_South's outboard flank (local z = +1.56..+1.90 m)!
      - ZERO ground legs under silo (clears soil by 0.68 m so it crawls effortlessly!)
      - Low side-facing grizzly intake grate (y = 1.15 m, sized for CON-HAUL-01 6,000 kg skip!)
      - Inclined enclosed screw-auger elevator feeding top of silo
      - Integrated 500 V DC dry-mate auto-dock charging cradle
      - Continuous trace-heated slurry transfer pipe routed up CrawlerLeg_South to PortalTruss_Main!
    """
    bm = bmesh.new()
    R_silo = 0.825    # Ø 1.65 m exact!
    z_leg_out = 1.56  # CrawlerLeg_South outer face in silo-local Z (-7.70 - 0.34 - (-9.60) = +1.56)
    z_leg_mid = 1.90  # CrawlerLeg_South centerline in silo-local Z

    # --- A. CANTILEVERED HEAVY-TRUSS CARRIER CRADLE (Bolted directly into CrawlerLeg_South!) ---
    # 2 Heavy Primary Box-Girder Cantilever Arms extending seamlessly out of CrawlerLeg_South tie-beam (y=0.94..1.14)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.92, 1.04, 0.48), (0.18, 0.20, 2.86), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.014)
        # Bolted gusset flange clasping CrawlerLeg_South tie-beam
        add_box(bm, (sx * 0.92, 1.04, z_leg_mid), (0.26, 0.24, 0.84), m_idx["al7075"], UV_AL_CLEAN, bevel=0.010)
        # Safety-ochre corner bumper caps on outboard cradle tip (z = -0.96)
        add_box(bm, (sx * 0.92, 1.04, -0.98), (0.20, 0.21, 0.09), m_idx["ochre"], UV_OCH_HAZ, bevel=0.010)
    # Cross-beams forming rigid horizontal ring platform around silo base (y = 1.04)
    for cz in (-0.90, 0.0, 0.90):
        add_box(bm, (0.0, 1.04, cz), (1.96, 0.16, 0.16), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)

    # 8 Vertical/Angled Cradle Bolster Struts supporting silo hopper ring at y = 1.98 m
    for i in range(8):
        ang = (i + 0.5) * math.tau / 8.0
        px = math.cos(ang) * (R_silo + 0.05)
        pz = math.sin(ang) * (R_silo + 0.05)
        # Foot sits on cradle deck perimeter (clamped to cradle X/Z)
        fx = float(np.clip(px * 1.08, -0.94, 0.94))
        fz = float(np.clip(pz * 1.08, -0.92, 0.92))
        add_cyl_between(bm, (fx, 1.12, fz), (px, 1.98, pz), 0.044, 0.040, 6, m_idx["al7075"], UV_AL_CLEAN)
    # Structural machined 7075-Al silo waist cradle collar ring (y = 1.98 m, 16 segs)
    n_r = 16
    for i in range(n_r):
        a0 = i * math.tau / n_r
        a1 = (i + 1) * math.tau / n_r
        add_cyl_between(
            bm,
            (math.cos(a0) * (R_silo + 0.045), 1.98, math.sin(a0) * (R_silo + 0.045)),
            (math.cos(a1) * (R_silo + 0.045), 1.98, math.sin(a1) * (R_silo + 0.045)),
            0.048,
            0.048,
            6,
            m_idx["gunmetal"],
            UV_GUN_CLEAN,
            cap=False,
        )

    # Triangulated Cantilever Compression & Upper Tension Stay Truss anchoring into CrawlerLeg_South!
    # Check CrawlerLeg_South chord X at y=2.00 (1.50), y=2.86 (1.24), y=3.72 (0.99), y=4.58 (0.73)
    for sx in (-1.0, 1.0):
        # Mid horizontal compression struts from A-frame y=2.00 node to silo waist ring
        add_cyl_between(bm, (sx * 1.50, 2.00, z_leg_out), (sx * 0.86, 1.98, 0.42), 0.046, 0.044, 6, m_idx["al7075"], UV_AL_CLEAN)
        add_cyl_between(bm, (sx * 1.24, 2.86, z_leg_out), (sx * 0.86, 2.88, 0.30), 0.042, 0.040, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
        # Diagonal knee brace from A-frame y=2.86 down to outer cradle deck
        add_cyl_between(bm, (sx * 1.24, 2.86, z_leg_out), (sx * 0.92, 1.12, -0.58), 0.044, 0.044, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
        # Heavy Upper Tension Stay Struts from A-frame shoulder (y=4.58) to silo upper structural ring (y=3.62) & outer collar!
        add_cyl_between(bm, (sx * 0.73, 4.58, z_leg_out), (sx * 0.86, 3.62, 0.25), 0.046, 0.044, 8, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
        add_cyl_between(bm, (sx * 0.99, 3.72, z_leg_out), (sx * 0.86, 3.62, -0.30), 0.040, 0.038, 6, m_idx["al7075"], UV_AL_CLEAN)
        # Machined clevis anchor sockets on A-frame side
        for ny, nx in ((2.00, 1.50), (2.86, 1.24), (3.72, 0.99), (4.58, 0.73)):
            add_sphere_node(bm, (sx * nx, ny, z_leg_out), 0.068, m_idx["al7075"], UV_AL_CLEAN)

    # --- B. Ø 1.65 x 4.20 m GOLD-MLI HEATED BASALT-BINDER MIXER SILO (y = 0.68..4.88 m!) ---
    # 1. Progressive-Cavity Slurry Pump & Heated Discharge Skid (y = 0.68..1.05 m — 0.68 m off Mars soil!)
    add_cyl_between(bm, (0.0, 0.88, 0.0), (0.0, 1.06, 0.0), 0.25, 0.26, 14, m_idx["gunmetal"], UV_GUN_DUSTY)
    add_box(bm, (0.0, 0.78, 0.0), (0.58, 0.20, 0.54), m_idx["gunmetal"], UV_GUN_DUSTY, bevel=0.015)
    # Sealed horizontal electric helical-pump drive motor on +X side of pump skid
    add_cyl_between(bm, (0.28, 0.78, 0.0), (0.64, 0.78, 0.0), 0.125, 0.115, 12, m_idx["al7075"], UV_AL_MORTAR)
    add_cyl_between(bm, (0.64, 0.78, 0.0), (0.72, 0.78, 0.0), 0.10, 0.08, 10, m_idx["ochre"], UV_OCH_CLEAN)

    # 2. Lower Conical Auger Hopper (y = 1.05..1.98 m, R = 0.25 -> 0.825 m, dried basalt-lavacrete crust!)
    add_cyl_between(bm, (0.0, 1.05, 0.0), (0.0, 1.98, 0.0), 0.25, R_silo, 24, m_idx["al7075"], UV_AL_MORTAR)

    # 3. Crinkled Gold Kapton MLI Main Cylindrical Barrel (y = 1.98..4.48 m — isotropic 1:1 faceted Kapton!)
    n_seg_s = 24
    n_rows_s = 6
    uv_layer_s = bm.loops.layers.uv.verify()
    rng_s = np.random.default_rng(777)
    silo_verts = []
    for ri in range(n_rows_s + 1):
        tv = ri / float(n_rows_s)
        sy = 1.98 + tv * (4.48 - 1.98)
        row = []
        for si in range(n_seg_s):
            a = si * math.tau / n_seg_s
            # Subtle organic 3D Kapton blanket crinkle facets (clamped at strap heights)
            jitter = 0.0 if (ri == 0 or ri == n_rows_s) else float(rng_s.uniform(-0.012, 0.014))
            rr = R_silo + jitter
            row.append(bm.verts.new(gvec(math.cos(a) * rr, sy, math.sin(a) * rr)))
        silo_verts.append(row)
    ku0, kv0, ku1, kv1 = UV_KAP_GOLD
    for ri in range(n_rows_s):
        v_a = kv0 + (ri / float(n_rows_s)) * (kv1 - kv0)
        v_b = kv0 + ((ri + 1) / float(n_rows_s)) * (kv1 - kv0)
        for si in range(n_seg_s):
            sj = (si + 1) % n_seg_s
            # Tile U 2x around 5.18 m circumference so 2.59 m U matches 2.50 m V -> exact 1:1 diamond foil!
            # Winding (ri, sj) -> (ri, si) -> (ri+1, si) -> (ri+1, sj) points strictly OUTWARD in Blender right-handed space!
            u_a = ku0 + ((si * 2.0) / float(n_seg_s)) * (ku1 - ku0)
            u_b = ku0 + (((si + 1) * 2.0) / float(n_seg_s)) * (ku1 - ku0)
            f = bm.faces.new((silo_verts[ri][sj], silo_verts[ri][si], silo_verts[ri + 1][si], silo_verts[ri + 1][sj]))
            f.material_index = m_idx["kapton"]
            f.smooth = False
            for loop, uv in zip(f.loops, [(u_b, v_a), (u_a, v_a), (u_a, v_b), (u_b, v_b)]):
                loop[uv_layer_s].uv = uv
    # Cap bottom & top of silo barrel cleanly so mesh is 100% solid watertight manifold
    f_bot = bm.faces.new(silo_verts[0])
    f_bot.material_index = m_idx["al7075"]
    f_top = bm.faces.new(list(reversed(silo_verts[-1])))
    f_top.material_index = m_idx["al7075"]
    _set_uv_rect(bm, [f_bot, f_top], UV_AL_CLEAN)

    # 4 Anodized 7075-Al Circumferential Tension Retaining Straps + Buckle Clamps
    for by in (2.15, 2.88, 3.62, 4.34):
        add_cyl_between(bm, (0.0, by - 0.032, 0.0), (0.0, by + 0.032, 0.0), R_silo + 0.026, R_silo + 0.026, 24, m_idx["al7075"], UV_AL_CLEAN, cap=False)
        for ang_deg in (-135.0, -45.0, 45.0, 135.0):
            a = math.radians(ang_deg)
            add_box(
                bm,
                (math.cos(a) * (R_silo + 0.040), by, math.sin(a) * (R_silo + 0.040)),
                (0.06, 0.085, 0.06),
                m_idx["gunmetal"],
                UV_GUN_CLEAN,
                rot_m=Matrix.Rotation(a, 4, "Z"),
            )

    # Bolted Tailor-Fitted Mixer Silo Placards (0.78 x 0.41 m = 1.90:1 exact!) w/ standoffs on South (-Z) & East (+X)!
    # South placard facing -Z
    add_box(bm, (0.0, 3.25, -(R_silo + 0.048)), (0.80, 0.43, 0.026), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.006)
    for px_s in (-0.30, 0.30):
        for py_s in (2.94, 3.56):
            add_cyl_between(bm, (px_s, py_s, -(R_silo - 0.04)), (px_s, py_s, -(R_silo + 0.048)), 0.016, 0.016, 6, m_idx["al7075"], UV_AL_CLEAN)
    add_stencil_quad(
        bm,
        (0.39, 3.045, -(R_silo + 0.065)),
        (-0.39, 3.045, -(R_silo + 0.065)),
        (-0.39, 3.455, -(R_silo + 0.065)),
        (0.39, 3.455, -(R_silo + 0.065)),
        m_idx["gunmetal"],
        UV_GUN_SILO,
    )
    # East placard facing +X
    add_box(bm, (R_silo + 0.048, 3.25, 0.0), (0.026, 0.43, 0.80), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.006)
    for pz_s in (-0.30, 0.30):
        for py_s in (2.94, 3.56):
            add_cyl_between(bm, (R_silo - 0.04, py_s, pz_s), (R_silo + 0.048, py_s, pz_s), 0.016, 0.016, 6, m_idx["al7075"], UV_AL_CLEAN)
    add_stencil_quad(
        bm,
        (R_silo + 0.065, 3.045, 0.39),
        (R_silo + 0.065, 3.045, -0.39),
        (R_silo + 0.065, 3.455, -0.39),
        (R_silo + 0.065, 3.455, 0.39),
        m_idx["gunmetal"],
        UV_GUN_SILO,
    )

    # 4. Top Domed Aluminum Pressure Cap & Planetary Mixer Agitator Drive (y = 4.48..4.88 m!)
    add_cyl_between(bm, (0.0, 4.48, 0.0), (0.0, 4.64, 0.0), R_silo + 0.01, R_silo * 0.72, 24, m_idx["al7075"], UV_AL_CLEAN)
    add_cyl_between(bm, (0.0, 4.64, 0.0), (0.0, 4.74, 0.0), R_silo * 0.72, R_silo * 0.36, 20, m_idx["al7075"], UV_AL_CLEAN)
    # Central mixer drive motor dome + lifting eye + breather stack (top = 4.88 m!)
    add_cyl_between(bm, (0.0, 4.72, 0.0), (0.0, 4.88, 0.0), 0.22, 0.19, 12, m_idx["gunmetal"], UV_GUN_CLEAN)
    add_cyl_between(bm, (0.0, 4.47, 0.0), (0.0, 4.53, 0.0), R_silo + 0.03, R_silo + 0.03, 24, m_idx["ochre"], UV_OCH_CLEAN, cap=False)
    # Breather filter vent on +X dome flank
    add_cyl_between(bm, (0.42, 4.60, 0.0), (0.42, 4.84, 0.0), 0.055, 0.065, 8, m_idx["al7075"], UV_AL_CLEAN)

    # --- C. LOW SIDE-FACING GRIZZLY INTAKE GRATE (y = 1.15 m, sized for CON-HAUL-01 skip!) ---
    # Cantilevered outboard on the South (-Z) side of the silo cradle (z in [-1.62, -0.82], x in [-0.72, +0.44])
    ix_c = -0.14
    # Tapered hopper bin walls (top rim strictly at y = 1.15 m, bottom at y = 0.76 m)
    add_box(bm, (ix_c, 0.96, -1.56), (1.22, 0.38, 0.07), m_idx["gunmetal"], UV_GUN_DUSTY, bevel=0.010)  # South front lip
    add_box(bm, (ix_c, 0.96, -0.86), (1.22, 0.38, 0.07), m_idx["gunmetal"], UV_GUN_DUSTY, bevel=0.010)  # Back wall
    for sx in (-1.0, 1.0):
        # Side flared splash guards in muted safety-ochre
        add_box(bm, (ix_c + sx * 0.62, 1.06, -1.21), (0.06, 0.44, 0.76), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.010)
    # Hopper bottom floor & basalt dust bed inside grate
    add_box(bm, (ix_c, 0.79, -1.21), (1.18, 0.08, 0.68), m_idx["gunmetal"], UV_GUN_DUSTY)
    add_box(bm, (ix_c, 0.87, -1.21), (1.10, 0.12, 0.60), m_idx["tracks_ptfe"], UV_TRK_MORT)
    # 11 Heavy Parallel Angled Steel Grizzly Screen Bars across the y = 1.15 m intake opening!
    for gi in range(11):
        gx = (ix_c - 0.52) + gi * (1.04 / 10.0)
        add_box(bm, (gx, 1.145, -1.21), (0.030, 0.044, 0.68), m_idx["al7075"], UV_AL_CLEAN)
    # Safety-ochre front bumper lip along grizzly rim
    add_box(bm, (ix_c, 1.15, -1.59), (1.24, 0.06, 0.05), m_idx["ochre"], UV_OCH_HAZ, bevel=0.008)
    # 2 Cross-ties stiffening grizzly bars
    for gz in (-1.38, -1.04):
        add_box(bm, (ix_c, 1.12, gz), (1.14, 0.026, 0.032), m_idx["gunmetal"], UV_GUN_DUSTY)
    # Support struts tying grizzly intake back to cradle beams
    for sx in (-1.0, 1.0):
        add_cyl_between(bm, (ix_c + sx * 0.54, 0.78, -1.52), (sx * 0.92, 1.00, -0.82), 0.036, 0.036, 6, m_idx["gunmetal"], UV_GUN_DUSTY)

    # Enclosed Inclined Screw-Auger Elevator Tube feeding grizzly hopper (-0.68, 0.88, -1.16) -> top silo (-0.62, 4.38, -0.58)
    add_cyl_between(bm, (-0.70, 0.86, -1.18), (-0.74, 4.42, -0.54), 0.125, 0.125, 12, m_idx["al7075"], UV_AL_MORTAR)
    # Top discharge chute elbow into silo dome
    add_cyl_between(bm, (-0.74, 4.42, -0.54), (-0.42, 4.52, -0.32), 0.115, 0.105, 10, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Auger drive motor cap & mounting collars to silo bands
    add_cyl_between(bm, (-0.74, 4.42, -0.54), (-0.76, 4.66, -0.50), 0.11, 0.095, 10, m_idx["gunmetal"], UV_GUN_CLEAN)
    for ay, az in ((2.15, -0.95), (2.88, -0.82), (3.62, -0.68)):
        add_box(bm, (-0.73, ay, az + 0.12), (0.14, 0.08, 0.28), m_idx["al7075"], UV_AL_CLEAN)

    # --- D. INTEGRATED 500 V DC DRY-MATE AUTO-DOCK CHARGING CRADLE (East flank @ x=+0.88, z=-1.14) ---
    dx, dy, dz = 0.88, 1.18, -1.14
    add_box(bm, (dx, dy, dz), (0.70, 0.56, 0.36), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.014)
    # Self-aligning beveled funnel collar facing -Z South (CON-HAUL-01 approach!)
    add_box(bm, (dx, dy - 0.08, dz - 0.19), (0.50, 0.26, 0.075), m_idx["ochre"], UV_OCH_HAZ, bevel=0.012)
    add_box(bm, (dx, dy - 0.08, dz - 0.20), (0.38, 0.17, 0.055), m_idx["gunmetal"], UV_GUN_CLEAN)
    # Twin recessed bright copper/gold 500V DC dry-mate contact pads + alignment guide pins
    for px_off in (-0.10, 0.10):
        add_box(bm, (dx + px_off, dy - 0.08, dz - 0.232), (0.11, 0.09, 0.025), m_idx["copper"], (0.1, 0.1, 0.9, 0.9), bevel=0.004)
    for gx_off in (-0.21, 0.21):
        add_cyl_between(bm, (dx + gx_off, dy - 0.08, dz - 0.17), (dx + gx_off, dy - 0.08, dz - 0.28), 0.022, 0.014, 8, m_idx["al7075"], UV_AL_CLEAN)
    # Crisp 500V DC AUTO-DOCK faceplate strictly recessed inside upper housing bezel (0.64 x 0.17 m = 3.76:1 exact!)
    add_stencil_quad(
        bm,
        (dx + 0.32, dy + 0.075, dz - 0.184),
        (dx - 0.32, dy + 0.075, dz - 0.184),
        (dx - 0.32, dy + 0.245, dz - 0.184),
        (dx + 0.32, dy + 0.245, dz - 0.184),
        m_idx["gunmetal"],
        UV_GUN_DOCK,
    )
    # Amber ready/docking status beacon cleanly atop housing (y = 1.46..1.54)
    add_cyl_between(bm, (dx + 0.26, dy + 0.28, dz), (dx + 0.26, dy + 0.36, dz), 0.028, 0.024, 8, m_idx["beacon"], (0.0, 0.0, 1.0, 1.0))

    # --- E. CONTINUOUS TRACE-HEATED SLURRY TRANSFER PIPE (Pump -> Up South A-Frame -> Top-East Festoon!) ---
    slurry_pts = [
        (0.18, 0.80, 0.24),
        (0.32, 0.86, 0.95),
        (0.54, 1.02, z_leg_out - 0.08),
        (0.56, 1.24, z_leg_out - 0.04),
        (0.54, 2.01, z_leg_out + 0.04),
        (0.52, 2.88, z_leg_out + 0.10),
        (0.50, 3.75, z_leg_out + 0.16),
        (0.48, 4.62, z_leg_out + 0.22),
        (0.46, 5.55, z_leg_mid + 0.02),
        (0.44, 6.20, z_leg_mid + 0.18),
    ]
    add_poly_pipe(bm, slurry_pts, 0.056, 10, m_idx["tracks_ptfe"], UV_TRK_PTFE, m_idx["kapton"], UV_KAP_SILV)
    # Silver-MLI thermal joint sleeves & anodized bracket clamps along the vertical A-frame leg rise!
    for i in range(3, len(slurry_pts) - 1):
        p = slurry_pts[i]
        add_cyl_between(bm, (p[0], p[1] - 0.12, p[2]), (p[0], p[1] + 0.12, p[2]), 0.068, 0.068, 10, m_idx["kapton"], UV_KAP_SILV)
        add_box(bm, (p[0] + 0.14, p[1], p[2] + 0.06), (0.30, 0.055, 0.065), m_idx["al7075"], UV_AL_CLEAN)

    # --- F. HEAVY WELDED OUTRIGGER YOKE & COMPLIANCE FORK FOR PASSIVE HOPPER SUPPORT WHEEL ---
    # Centered at local (0.00, 0.340, -1.02) -> world (0.00, 0.340, -10.62), directly beneath outboard cradle & grizzly hopper!
    wy_ax = 0.340
    wz_c = -1.02
    # Heavy welded box-section yoke crown beam tied directly into cradle cross-beam (z=-0.90) & hopper underside (y=0.75)
    add_box(bm, (0.0, 0.86, wz_c + 0.08), (0.64, 0.22, 0.72), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012)
    # Triangulated gusset struts tying yoke crown out to BOTH main cradle box-girders (x=±0.92, y=1.00, z=-0.90)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm, (sx * 0.28, 0.78, wz_c + 0.08), (sx * 0.90, 0.98, -0.88), 0.044, 0.044, 6, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_cyl_between(bm, (sx * 0.26, 0.76, wz_c - 0.14), (sx * 0.88, 0.98, -0.94), 0.036, 0.036, 6, m_idx["al7075"], UV_AL_CLEAN)
        # Welded vertical gusset webs under cradle beam
        add_box(bm, (sx * 0.56, 0.90, -0.90), (0.52, 0.12, 0.06), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.006)

    # Twin Outboard (z=-1.33) & Inboard (z=-0.71) Heavy Box-Section Fork Legs + PTFE Compliance Collars + Pillow Blocks
    for sz in (-1.0, 1.0):
        zf = wz_c + sz * 0.315
        # Upper welded fork shoulder plate bolted into yoke crown
        add_box(bm, (0.0, 0.75, zf), (0.34, 0.11, 0.12), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
        # Passive spring/damper compliance stanchion wrapped in pleated dark-grey PTFE dust bellows (y = 0.48..0.72)
        add_cyl_between(bm, (0.0, 0.47, zf), (0.0, 0.72, zf), 0.072, 0.072, 12, m_idx["tracks_ptfe"], UV_TRK_PTFE)
        # Twin flanking machined 7075-Al guide cheeks (anti-rotation fork straps)
        for gx in (-0.115, 0.115):
            add_box(bm, (gx, 0.59, zf), (0.045, 0.28, 0.085), m_idx["al7075"], UV_AL_CLEAN, bevel=0.006)
        # Heavy Bolted 7075-Al Bearing Pillow Block Housing around wheel axle (y = 0.340)
        add_box(bm, (0.0, wy_ax + 0.02, zf), (0.28, 0.22, 0.115), m_idx["gunmetal"], UV_GUN_DUSTY, bevel=0.012)
        add_cyl_between(bm, (0.0, wy_ax, zf - 0.065), (0.0, wy_ax, zf + 0.065), 0.082, 0.082, 12, m_idx["al7075"], UV_AL_CLEAN)
        # Lower bolted bearing cap & 4 hex bolts + safety-ochre end-guard strip
        add_box(bm, (0.0, wy_ax - 0.10, zf), (0.24, 0.05, 0.105), m_idx["al7075"], UV_AL_DUSTY, bevel=0.006)
        for bx in (-0.095, 0.095):
            add_hex_bolt(bm, (bx, wy_ax - 0.12, zf), (0.0, -1.0, 0.0), 0.015, 0.018, m_idx["al7075"])
            add_hex_bolt(bm, (bx, wy_ax + 0.06, zf + sz * 0.055), (0.0, 0.0, sz), 0.014, 0.016, m_idx["al7075"])
        # Safety-ochre pinch-guard bumper bar on outer fork flank
        add_box(bm, (0.0, 0.56, zf + sz * 0.056), (0.28, 0.075, 0.024), m_idx["ochre"], UV_OCH_HAZ)

    # Curved Regolith Mud-Scraper & Dust Fender Bars flanking upper wheel quadrant (strictly clear of R=0.340 wheel & y=0.75 floor!)
    for sx in (-1.0, 1.0):
        # Angled scraper blade arms on ±X sides of wheel crown (x = ±0.375, y = 0.44..0.64)
        add_box(bm, (sx * 0.375, 0.52, wz_c), (0.032, 0.12, 0.56), m_idx["ochre"], UV_OCH_HAZ, bevel=0.005, rot_m=Matrix.Rotation(math.radians(-sx * 24.0), 4, "Y"))
        for sz in (-1.0, 1.0):
            add_cyl_between(bm, (sx * 0.35, 0.55, wz_c + sz * 0.25), (sx * 0.14, 0.72, wz_c + sz * 0.31), 0.020, 0.020, 6, m_idx["gunmetal"], UV_GUN_CLEAN)

    return finalize_mesh_obj("MixerSilo_Attached", bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 3B. FAT PASSIVE HOPPER SUPPORT WHEEL (Hopper_SupportWheel_Roll, y_min = 0.0000 m!)
# ---------------------------------------------------------------------------
def build_hopper_support_wheel(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Director Samuel's Mechanical Addition:
    Heavy-duty fat passive Mars sand-roller / titanium spring-mesh support wheel directly underneath
    the cantilevered mixer silo & grizzly intake hopper (local (0.0, 0.340, -1.02) -> world (0.0, 0.340, -10.62)):
      - OD = 0.680 m (R_outer = 0.3400 m -> strictly flush at y_min = 0.0000 m!)
      - Width = 0.520 m fat low-ground-pressure drum w/ 18 closed chevron-grouser traction bars
      - Open-weave internal titanium spring-mesh spokes & machined hub caps matching Meridian fleet DNA
      - Axle aligned along Z so rotating around -Z rolls passively along the gantry's +X crawl travel!
    """
    bm = bmesh.new()
    R_outer = 0.3400      # Exact outer contact radius -> axle at y=0.3400 puts bottom flush on y=0.0000!
    h_cleat = 0.0220      # Closed chevron-grouser height
    R_drum = R_outer - h_cleat  # 0.3180 m main drum outer radius
    R_inner = 0.2780      # Hollow drum inner wall (shows off open spring-mesh spokes!)
    R_rim = 0.2150        # Inner compliance ring radius
    R_hub = 0.0980        # Sealed axle hub radius
    half_w = 0.2600       # 0.520 m fat low-ground-pressure drum width!
    n_seg = 20

    # 1. Sealed Stainless/Gunmetal Central Axle Drum & Bolted End Caps (spans between pillow blocks z = ±0.315)
    add_cyl_between(bm, (0.0, 0.0, -0.355), (0.0, 0.0, 0.355), 0.056, 0.056, 10, m_idx["al7075"], UV_AL_CLEAN)
    add_cyl_between(bm, (0.0, 0.0, -half_w * 0.92), (0.0, 0.0, half_w * 0.92), R_hub, R_hub, 12, m_idx["gunmetal"], UV_GUN_DUSTY)
    for zs in (-1.0, 1.0):
        # Dust-sealed outboard/inboard bearing flange & 6 hex hub bolts
        add_cyl_between(bm, (0.0, 0.0, zs * half_w * 0.88), (0.0, 0.0, zs * (half_w + 0.035)), R_hub * 0.88, R_hub * 0.72, 10, m_idx["al7075"], UV_AL_CLEAN)
        for bi in range(6):
            ba = bi * math.tau / 6.0
            add_hex_bolt(bm, (math.cos(ba) * 0.064, math.sin(ba) * 0.064, zs * (half_w + 0.032)), (0.0, 0.0, zs), 0.011, 0.012, m_idx["al7075"])

    # 2. Meridian Fleet Signature Open-Weave Titanium Spring-Mesh Spokes (dual 8-spoke crossed compliance trusses!)
    n_sp = 8
    for zs in (-1.0, 1.0):
        z_sp = zs * (half_w * 0.76)
        # Inner titanium compliance ring (12 segs)
        for i in range(12):
            a0 = i * math.tau / 12.0
            a1 = (i + 1) * math.tau / 12.0
            add_cyl_between(
                bm,
                (math.cos(a0) * R_rim, math.sin(a0) * R_rim, z_sp),
                (math.cos(a1) * R_rim, math.sin(a1) * R_rim, z_sp),
                0.014,
                0.014,
                5,
                m_idx["gunmetal"],
                UV_GUN_DUSTY,
                cap=False,
            )
        # 8 Criss-crossed angled titanium spring spokes (hub -> rim -> outer drum wall!)
        for si in range(n_sp):
            a0 = si * math.tau / n_sp
            a_fwd = a0 + 0.32
            a_bwd = a0 - 0.32
            # Hub to inner rim
            add_cyl_between(
                bm,
                (math.cos(a0) * (R_hub * 0.92), math.sin(a0) * (R_hub * 0.92), z_sp * 0.78),
                (math.cos(a_fwd) * R_rim, math.sin(a_fwd) * R_rim, z_sp),
                0.015,
                0.014,
                5,
                m_idx["al7075"],
                UV_AL_DUSTY,
            )
            # Crossed diagonal spring-mesh strut from inner rim out to roller drum shell!
            add_cyl_between(
                bm,
                (math.cos(a_fwd) * R_rim, math.sin(a_fwd) * R_rim, z_sp),
                (math.cos(a0) * R_inner, math.sin(a0) * R_inner, z_sp),
                0.014,
                0.014,
                5,
                m_idx["tracks_ptfe"],
                UV_TRK_TREAD,
            )
            add_cyl_between(
                bm,
                (math.cos(a_bwd) * R_rim, math.sin(a_bwd) * R_rim, z_sp),
                (math.cos(a0) * R_inner, math.sin(a0) * R_inner, z_sp),
                0.014,
                0.014,
                5,
                m_idx["tracks_ptfe"],
                UV_TRK_TREAD,
            )
    # Central structural baffle spider tying drum to hub at z=0
    for si in range(6):
        a = si * math.tau / 6.0
        add_cyl_between(bm, (math.cos(a) * R_hub, math.sin(a) * R_hub, 0.0), (math.cos(a) * R_inner, math.sin(a) * R_inner, 0.0), 0.022, 0.020, 6, m_idx["gunmetal"], UV_GUN_DUSTY)

    # 3. Fat Low-Ground-Pressure Sand-Roller Hollow Drum Shell (24 segments, R_inner..R_drum, W = 0.520 m)
    uv_layer = bm.loops.layers.uv.verify()
    v_ol, v_or, v_il, v_ir = [], [], [], []
    for i in range(n_seg):
        a = -math.pi * 0.5 + i * math.tau / n_seg
        cx, cy = math.cos(a), math.sin(a)
        v_ol.append(bm.verts.new(gvec(cx * R_drum, cy * R_drum, -half_w)))
        v_or.append(bm.verts.new(gvec(cx * R_drum, cy * R_drum, +half_w)))
        v_il.append(bm.verts.new(gvec(cx * R_inner, cy * R_inner, -half_w)))
        v_ir.append(bm.verts.new(gvec(cx * R_inner, cy * R_inner, +half_w)))
    drum_faces = []
    for i in range(n_seg):
        j = (i + 1) % n_seg
        f_out = bm.faces.new((v_ol[i], v_ol[j], v_or[j], v_or[i]))
        f_in = bm.faces.new((v_ir[i], v_ir[j], v_il[j], v_il[i]))
        f_sl = bm.faces.new((v_il[i], v_il[j], v_ol[j], v_ol[i]))
        f_sr = bm.faces.new((v_or[i], v_or[j], v_ir[j], v_ir[i]))
        for f in (f_out, f_in, f_sl, f_sr):
            f.material_index = m_idx["tracks_ptfe"]
            f.smooth = (f is f_out or f is f_in)
            drum_faces.append(f)
    _set_uv_rect(bm, drum_faces, UV_TRK_TREAD)

    # Twin machined side rim-bead accent rings (safety-ochre wear rings recessed inside R_drum)
    for zs in (-1.0, 1.0):
        add_cyl_between(bm, (0.0, 0.0, zs * (half_w - 0.018)), (0.0, 0.0, zs * (half_w + 0.006)), R_drum - 0.008, R_drum - 0.008, 20, m_idx["ochre"], UV_OCH_CLEAN, cap=False)

    # 4. 16 Heavy Closed Chevron-Grouser Traction Bars (radially clamped strictly to R_outer = 0.3400 m -> y_min = 0.0000 m at ANY roll angle!)
    n_bars = 16
    t_bar = 0.038
    for bi in range(n_bars):
        ang = -math.pi * 0.5 + bi * math.tau / n_bars
        rot_wheel = Matrix.Rotation(-(ang + math.pi * 0.5), 4, "Y")
        rc = R_outer - h_cleat * 0.5
        cx, cy = math.cos(ang) * rc, math.sin(ang) * rc
        for sz in (-1.0, 1.0):
            chev_rot = rot_wheel @ Matrix.Rotation(math.radians(sz * 15.0), 4, "Z")
            tx = -math.sin(ang) * (-0.018)
            ty = math.cos(ang) * (-0.018)
            add_box(bm, (cx + tx, cy + ty, sz * 0.128), (t_bar, h_cleat, 0.255), m_idx["tracks_ptfe"], UV_TRK_TREAD, rot_m=chev_rot)

    # Exact radial envelope clamp in Blender XZ plane (= Godot XY wheel cross-section) to guarantee y_min == 0.0000 m
    # strictly at rest AND through full 360-degree passive rolling!
    for v in bm.verts:
        r_xy = math.hypot(v.co.x, v.co.z)
        if r_xy > R_outer:
            s = R_outer / r_xy
            v.co.x *= s
            v.co.z *= s

    return finalize_mesh_obj("Hopper_SupportWheel_Roll", bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 4. NORTH LEG POWER / SiC INVERTER & ZENITH Z-93 RADIATOR MODULE
# ---------------------------------------------------------------------------
def build_north_power_radiator(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Outboard power bay mounted cleanly on CrawlerLeg_North tie-beam (world z = +9.45 m, y = 0.96..2.02 m):
      - 500V DC SiC Traction/Print Inverter Cabinet
      - HVDC Festoon Power Reel Drum
      - Unobstructed Zenith-Facing Matte-White Z-93 Thermal Radiator Deck!
    """
    bm = bmesh.new()
    # Cantilever support deck bolted to CrawlerLeg_North tie-beam (local z = -0.65)
    for sx in (-0.82, 0.82):
        add_box(bm, (sx, 1.04, -0.18), (0.14, 0.16, 1.15), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
    add_box(bm, (0.0, 1.14, 0.05), (1.96, 0.08, 0.96), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)

    # 500V DC SiC Inverter Enclosure
    add_box(bm, (0.14, 1.50, 0.05), (1.46, 0.66, 0.84), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.016)
    # Recessed louver ribs on outboard +Z cabinet face
    for rx in (-0.38, -0.12, 0.14, 0.40, 0.66):
        add_box(bm, (rx, 1.50, 0.478), (0.16, 0.44, 0.025), m_idx["al7075"], UV_AL_CLEAN)
    # Safety-ochre high-voltage trim band
    add_box(bm, (0.14, 1.22, 0.476), (1.40, 0.06, 0.02), m_idx["ochre"], UV_OCH_HAZ)

    # HVDC Festoon Power Cable Drum on West (-X) wing of power bay
    add_cyl_between(bm, (-0.98, 1.52, 0.05), (-0.64, 1.52, 0.05), 0.30, 0.30, 16, m_idx["tracks_ptfe"], UV_TRK_PTFE)
    for fx in (-0.99, -0.63):
        add_cyl_between(bm, (fx - 0.015, 1.52, 0.05), (fx + 0.015, 1.52, 0.05), 0.36, 0.36, 16, m_idx["ochre"], UV_OCH_CLEAN)
    add_cyl_between(bm, (-1.04, 1.52, 0.05), (-0.58, 1.52, 0.05), 0.06, 0.06, 8, m_idx["al7075"], UV_AL_CLEAN)

    # Zenith-Facing Matte-White Z-93 Thermal Radiator Deck (1.90 x 0.08 x 1.06 m @ y = 1.92 m, sky-facing!)
    rot_tilt = Matrix.Rotation(math.radians(-5.0), 4, "X")  # Gentle 5 deg North dust-shed tilt
    add_box(bm, (0.04, 1.90, 0.06), (1.92, 0.075, 1.04), m_idx["al7075"], UV_AL_CLEAN, bevel=0.010, rot_m=rot_tilt)
    # Top crisp matte-white Z-93 radiator face with stencil!
    y_s = 1.945 + 0.045
    y_n = 1.945 - 0.045
    add_stencil_quad(
        bm,
        (-0.88, y_n, 0.54),
        (0.96, y_n, 0.54),
        (0.96, y_s, -0.42),
        (-0.88, y_s, -0.42),
        m_idx["z93"],
        UV_Z93_PWR,
    )
    # Support struts under Z-93 deck
    for sx in (-0.75, 0.80):
        for sz in (-0.34, 0.42):
            add_cyl_between(bm, (sx, 1.82, sz), (sx, 1.90, sz), 0.025, 0.025, 6, m_idx["al7075"], UV_AL_CLEAN)

    # Armored 500V DC power riser conduit climbing up North A-frame leg into overhead bridge bus
    add_poly_pipe(
        bm,
        [(0.42, 1.72, -0.32), (0.46, 2.00, -0.42), (0.48, 3.72, -0.48), (0.48, 5.48, -0.58)],
        0.036,
        8,
        m_idx["tracks_ptfe"],
        UV_TRK_PTFE,
        m_idx["al7075"],
        UV_AL_CLEAN,
    )

    return finalize_mesh_obj("PowerRadiator_North", bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 5. PORTALTRUSS_MAIN (17.60 m Pinned 7075-Al + CFRP Open Space-Frame Bridge)
# ---------------------------------------------------------------------------
def build_portal_truss(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Ultra-lightweight pinned 7075-T6 Al + matte dark 2x2-twill CFRP open space-frame portal bridge
    matching CON-ROOF-01's exact aerospace truss aesthetic!
      - Local origin at (0.0, 5.40, +0.55)
      - Spans z_loc in [-8.80, +8.80 m] (17.60 m overall -> world z in [-8.25, +9.35 m])
      - Lower chords at y_loc = +0.06 (world 5.46 m, bottom 5.405 m > 5.40 m clear headroom!)
      - Upper chords at y_loc = +0.74 (world 6.14 m, crown 6.20 m!)
      - Dual precision linear guide rails + mid-span modular splice pins + 4x crisp 4K banners!
    """
    bm = bmesh.new()
    n_bays = 16
    span_z = 17.60
    z0 = -span_z * 0.5
    dz = span_z / n_bays
    y_bot = TRUSS_BOT_Y - PORTAL_CLEAR_Y  # +0.09 -> world 5.49 m (underside 5.435 m!)
    y_top = TRUSS_TOP_Y - PORTAL_CLEAR_Y  # +0.75 -> world 6.15 m (crown 6.200 m!)

    # 4 Continuous Main Longitudinal 7075-Al Tubular Chords
    for sx in (-1.0, 1.0):
        add_cyl_between(bm, (sx * TRUSS_BOT_HX, y_bot, z0), (sx * TRUSS_BOT_HX, y_bot, -z0), 0.055, 0.055, 8, m_idx["al7075"], UV_AL_CLEAN)
        add_cyl_between(bm, (sx * TRUSS_TOP_HX, y_top, z0), (sx * TRUSS_TOP_HX, y_top, -z0), 0.050, 0.050, 8, m_idx["al7075"], UV_AL_CLEAN)
        # Precision linear roller guide rail & geared Z-rack strip mounted under each lower chord (bottom y_loc=+0.005 -> world 5.405 m!)
        add_box(bm, (sx * TRUSS_BOT_HX, 0.026, 0.0), (0.062, 0.042, span_z - 0.60), m_idx["gunmetal"], UV_GUN_CLEAN)

    # 17 Cross-Frames, Machined 7075-Al Clevis Nodes & Matte Dark CFRP Warren Diagonals!
    for bi in range(n_bays + 1):
        zc = z0 + bi * dz
        is_splice = (bi == n_bays // 2)  # Center modular field-splice joint!
        nr = 0.082 if is_splice else 0.066

        # 4 machined node sockets at station zc
        for sx in (-1.0, 1.0):
            add_sphere_node(bm, (sx * TRUSS_BOT_HX, y_bot, zc), nr, m_idx["al7075"], UV_AL_CLEAN)
            add_sphere_node(bm, (sx * TRUSS_TOP_HX, y_top, zc), nr * 0.94, m_idx["al7075"], UV_AL_CLEAN)
            # Side inclined upright struts (Al7075)
            add_cyl_between(bm, (sx * TRUSS_BOT_HX, y_bot, zc), (sx * TRUSS_TOP_HX, y_top, zc), 0.030, 0.028, 6, m_idx["al7075"], UV_AL_CLEAN)
        # Upper horizontal cross-strut (leaves bottom open for telescoping mast & trolley travel!)
        add_cyl_between(bm, (-TRUSS_TOP_HX, y_top, zc), (TRUSS_TOP_HX, y_top, zc), 0.032, 0.032, 6, m_idx["al7075"], UV_AL_CLEAN)
        # End-cap & leg-saddle lower cross-struts (only strictly outside Z trolley travel [-5.1, +5.1]!)
        if abs(zc) > 6.2:
            add_cyl_between(bm, (-TRUSS_BOT_HX, y_bot, zc), (TRUSS_BOT_HX, y_bot, zc), 0.036, 0.036, 6, m_idx["al7075"], UV_AL_CLEAN)

        # Mid-span modular pinned field-splice couplings (honoring 2x 10.2 m modular stowable truss!)
        if is_splice:
            for sx in (-1.0, 1.0):
                add_box(bm, (sx * TRUSS_BOT_HX, y_bot, zc), (0.14, 0.14, 0.24), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
                add_box(bm, (sx * TRUSS_TOP_HX, y_top, zc), (0.13, 0.13, 0.24), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
                add_cyl_between(bm, (sx * TRUSS_BOT_HX - 0.09, y_bot, zc), (sx * TRUSS_BOT_HX + 0.09, y_bot, zc), 0.026, 0.026, 8, m_idx["ochre"], UV_OCH_CLEAN)

        # Bay CFRP Warren diagonal struts (alternating direction for classic aerospace lattice!)
        if bi < n_bays:
            zn = zc + dz
            for sx in (-1.0, 1.0):
                if bi % 2 == 0:
                    add_cyl_between(bm, (sx * TRUSS_BOT_HX, y_bot, zc), (sx * TRUSS_TOP_HX, y_top, zn), 0.026, 0.026, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
                else:
                    add_cyl_between(bm, (sx * TRUSS_TOP_HX, y_top, zc), (sx * TRUSS_BOT_HX, y_bot, zn), 0.026, 0.026, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
            # Top horizontal roof CFRP diagonal zigzag
            if bi % 2 == 0:
                add_cyl_between(bm, (-TRUSS_TOP_HX, y_top, zc), (TRUSS_TOP_HX, y_top, zn), 0.024, 0.024, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))
            else:
                add_cyl_between(bm, (TRUSS_TOP_HX, y_top, zc), (-TRUSS_TOP_HX, y_top, zn), 0.024, 0.024, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 4.0))

    # --- Overhead Trace-Heated Slurry Festoon Carrier Rail & Draped Hose on TOP-EAST SHOULDER (ZERO banner occlusion!) ---
    # Runs along top shoulder (x=+0.44, y_loc=+0.80 -> world y=6.20) from South riser to centered TrolleyCarriage_Z!
    add_box(bm, (0.45, 0.80, -0.30), (0.042, 0.045, 16.0), m_idx["al7075"], UV_AL_CLEAN)
    for fz in (-7.7, -5.5, -3.3, -1.1, 1.1, 3.3, 5.5, 7.7):
        add_box(bm, (0.40, 0.77, fz), (0.12, 0.04, 0.04), m_idx["gunmetal"], UV_GUN_CLEAN)
    fest_pts = [
        (0.44, 0.80, -8.07),
        (0.45, 0.80, -6.00),
        (0.45, 0.80, -3.60),
        (0.45, 0.80, -1.20),
        (0.40, 0.72, -0.62),
        (0.28, 0.24, -0.55),
    ]
    add_poly_pipe(bm, fest_pts, 0.046, 8, m_idx["tracks_ptfe"], UV_TRK_PTFE, m_idx["kapton"], UV_KAP_SILV)
    for cz in (-7.2, -5.6, -4.0, -2.4, -1.2):
        add_cyl_between(bm, (0.45, 0.80, cz - 0.06), (0.45, 0.80, cz + 0.06), 0.060, 0.060, 8, m_idx["al7075"], UV_AL_CLEAN)

    # --- 4x Crisp Riveted Gantry ID Banners ("MERIDIAN // CON-PRT-01 · CRAWLER LAVACRETE GANTRY") ---
    # Mounted cleanly PROUD on machined standoffs at x = ±0.545 m (strictly outside 0.535 m lower chord -> ZERO strut clip!)
    for z_start, z_end in ((-6.10, -1.94), (1.94, 6.10)):
        zc_b = (z_start + z_end) * 0.5
        for sx in (-1.0, 1.0):
            add_box(bm, (sx * 0.545, 0.42, zc_b), (0.026, 0.67, 4.20), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.005)
            # Standoff mounting brackets anchoring banner back to truss chords
            for zb_off in (-1.85, 0.0, 1.85):
                add_box(bm, (sx * 0.47, 0.14, zc_b + zb_off), (0.14, 0.05, 0.06), m_idx["al7075"], UV_AL_CLEAN)
                add_box(bm, (sx * 0.45, 0.70, zc_b + zb_off), (0.18, 0.05, 0.06), m_idx["al7075"], UV_AL_CLEAN)
        # East (+X) facing stencil quad (x = +0.562 m — 100% unobstructed, zero Z-fight!)
        add_stencil_quad(
            bm,
            (0.562, 0.095, z_end),
            (0.562, 0.095, z_start),
            (0.562, 0.745, z_start),
            (0.562, 0.745, z_end),
            m_idx["gunmetal"],
            UV_GUN_BANNER,
        )
        # West (-X) facing stencil quad (x = -0.562 m)
        add_stencil_quad(
            bm,
            (-0.562, 0.095, z_start),
            (-0.562, 0.095, z_end),
            (-0.562, 0.745, z_end),
            (-0.562, 0.745, z_start),
            m_idx["gunmetal"],
            UV_GUN_BANNER,
        )

    return finalize_mesh_obj("PortalTruss_Main", bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 6. TROLLEY CARRIAGE Z + TELESCOPING MAST Y + ISO TOOL COUPLER
# ---------------------------------------------------------------------------
def build_trolley_carriage(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """Rolling Z-carriage straddling lower bridge chords + upper outer telescoping mast guide cage."""
    bm = bmesh.new()

    # Main CNC-machined dark gunmetal saddle frame (1.22 W x 0.42 H x 1.16 L)
    add_box(bm, (0.0, 0.04, 0.0), (1.18, 0.24, 1.08), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.016)
    # 4 Side roller bogie cheek plates wrapping lower chords at x = ±0.48 m
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 0.58, 0.08, 0.0), (0.09, 0.34, 1.14), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012)
        add_box(bm, (sx * 0.635, 0.14, 0.0), (0.025, 0.10, 1.04), m_idx["ochre"], UV_OCH_HAZ)
        # 4 visible machined 7075-Al guide rollers engaging lower truss rails per side
        for rz in (-0.42, -0.16, 0.16, 0.42):
            add_cyl_between(bm, (sx * 0.43, 0.085, rz), (sx * 0.55, 0.085, rz), 0.068, 0.068, 10, m_idx["al7075"], UV_AL_CLEAN)
            add_hex_bolt(bm, (sx * 0.62, 0.085, rz), (sx, 0.0, 0.0), 0.022, 0.018, m_idx["al7075"])
        # Dual sealed Z-axis harmonic drive motors on top of carriage
        add_cyl_between(bm, (sx * 0.34, 0.24, -0.34), (sx * 0.34, 0.24, 0.18), 0.105, 0.105, 10, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_cyl_between(bm, (sx * 0.34, 0.24, 0.18), (sx * 0.34, 0.24, 0.28), 0.095, 0.082, 10, m_idx["al7075"], UV_AL_CLEAN)

    # Top slurry swivel manifold & ball-screw mast hoist servo housing
    add_box(bm, (0.0, 0.32, 0.0), (0.42, 0.34, 0.42), m_idx["al7075"], UV_AL_CLEAN, bevel=0.014)
    add_box(bm, (0.0, 0.50, 0.0), (0.46, 0.05, 0.46), m_idx["z93"], UV_Z93_PWR, bevel=0.008)
    # Swivel elbow receiving festoon slurry pipe (+X, y_loc=+0.24)
    add_poly_pipe(bm, [(0.28, 0.24, 0.0), (0.28, -0.10, 0.0)], 0.048, 8, m_idx["tracks_ptfe"], UV_TRK_PTFE, m_idx["kapton"], UV_KAP_SILV)

    # Fixed Upper Outer Telescoping Mast Guide Cage (y_loc = -0.08 -> -1.78 m, world y = 5.32..3.62 m)
    cage_r = 0.24
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_cyl_between(bm, (sx * cage_r, -0.08, sz * cage_r), (sx * cage_r, -1.78, sz * cage_r), 0.032, 0.032, 6, m_idx["al7075"], UV_AL_CLEAN)
    # 3 Machined collar rings & diagonal CFRP stiffening braces on outer cage
    cage_ys = [-0.14, -0.68, -1.22, -1.76]
    for ci, cy in enumerate(cage_ys):
        add_box(bm, (0.0, cy, 0.0), (0.56, 0.075, 0.56), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
        if ci < len(cage_ys) - 1:
            yn = cage_ys[ci + 1]
            for s in (-1.0, 1.0):
                add_cyl_between(bm, (s * cage_r, cy, -cage_r), (s * cage_r, yn, cage_r), 0.018, 0.018, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 3.0))
                add_cyl_between(bm, (-cage_r, cy, s * cage_r), (cage_r, yn, s * cage_r), 0.018, 0.018, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 3.0))
    # Lower pleated PTFE dust wiper boot at cage exit (y = -1.80..-1.92)
    add_cyl_between(bm, (0.0, -1.78, 0.0), (0.0, -1.94, 0.0), 0.21, 0.165, 14, m_idx["tracks_ptfe"], UV_TRK_PTFE)

    return finalize_mesh_obj("TrolleyCarriage_Z", bm, mat_list, parent, loc_g)


def build_telescoping_mast(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Inner nested telescoping vertical print mast (translates Y!).
    Extends upward cleanly inside TrolleyCarriage_Z's outer guide cage (+0.32..+2.15 m local)
    and transitions downward via Panel-03's aerospace 4-tube mini-truss neck into ToolCoupler_ISO (y=-0.35 m)!
    """
    bm = bmesh.new()

    # Main telescoping bead-blasted 7075-Al column (deeply seated into outer guide cage -> ZERO gap!)
    add_cyl_between(bm, (0.0, 0.28, 0.0), (0.0, 2.20, 0.0), 0.132, 0.132, 16, m_idx["al7075"], UV_AL_CLEAN)
    # Twin external stainless precision guide rails flanking column
    for sx in (-0.155, 0.155):
        add_cyl_between(bm, (sx, 0.26, 0.0), (sx, 2.15, 0.0), 0.024, 0.024, 8, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Intermediate collar rings along column
    for cy in (0.30, 0.95, 1.60):
        add_cyl_between(bm, (0.0, cy - 0.04, 0.0), (0.0, cy + 0.04, 0.0), 0.168, 0.168, 14, m_idx["gunmetal"], UV_GUN_CLEAN)

    # Signature Panel-03 Aerospace Tubular Space-Frame Neck (y_loc = +0.28 -> -0.32 m into ISO flange!)
    nr = 0.145
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_cyl_between(bm, (sx * nr, 0.28, sz * nr), (sx * nr, -0.32, sz * nr), 0.022, 0.022, 6, m_idx["al7075"], UV_AL_CLEAN)
    # Diagonal mini-truss X-braces inside mast neck
    for s in (-1.0, 1.0):
        add_cyl_between(bm, (s * nr, 0.26, -nr), (s * nr, -0.30, nr), 0.015, 0.015, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 2.0))
        add_cyl_between(bm, (s * nr, 0.26, nr), (s * nr, -0.30, -nr), 0.015, 0.015, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 2.0))
        add_cyl_between(bm, (-nr, 0.26, s * nr), (nr, -0.30, s * nr), 0.015, 0.015, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 2.0))
        add_cyl_between(bm, (nr, 0.26, s * nr), (-nr, -0.30, s * nr), 0.015, 0.015, 6, m_idx["cfrp"], (0.0, 0.0, 1.0, 2.0))
    # Central core transfer pipe inside mini-truss neck
    add_cyl_between(bm, (0.0, 0.28, 0.0), (0.0, -0.34, 0.0), 0.068, 0.068, 12, m_idx["gunmetal"], UV_GUN_CLEAN)

    # Parallel Trace-Heated Flexible Insulated Slurry Drop Hose (+X flank) & 500V HVDC Conduit (-X flank)
    add_poly_pipe(
        bm,
        [(0.28, 2.30, 0.0), (0.24, 1.40, 0.04), (0.22, 0.40, 0.06), (0.24, -0.10, 0.04), (0.22, -0.34, 0.0)],
        0.042,
        8,
        m_idx["tracks_ptfe"],
        UV_TRK_PTFE,
        m_idx["kapton"],
        UV_KAP_SILV,
    )
    add_poly_pipe(
        bm,
        [(-0.24, 2.25, 0.0), (-0.22, 1.10, -0.02), (-0.22, 0.15, -0.02), (-0.21, -0.34, 0.0)],
        0.024,
        6,
        m_idx["ochre"],
        UV_OCH_CLEAN,
    )
    # Hose standoff clamp clips
    for hy in (0.30, 0.95, 1.60):
        add_box(bm, (0.20, hy, 0.02), (0.14, 0.045, 0.09), m_idx["al7075"], UV_AL_CLEAN)
        add_box(bm, (-0.19, hy, -0.01), (0.11, 0.04, 0.07), m_idx["al7075"], UV_AL_CLEAN)

    return finalize_mesh_obj("TelescopingMast_Y", bm, mat_list, parent, loc_g)


def build_tool_coupler_iso(
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Standard Aerospace ISO 3-Point Quick-Disconnect Interface Plate (exact match to Panel 03!).
    Origin sits at the exact mating plane y_loc = 0.00 (plate spans y = -0.032..+0.038 m).
    """
    bm = bmesh.new()

    # Main beveled square machined 7075-Al aerospace interface flange (0.56 x 0.065 x 0.56 m)
    add_box(bm, (0.0, 0.004, 0.0), (0.56, 0.064, 0.56), m_idx["al7075"], UV_AL_CLEAN, bevel=0.022)
    # Upper circular bolted hub collar connecting cleanly to TelescopingMast_Y mini-truss neck
    add_cyl_between(bm, (0.0, 0.032, 0.0), (0.0, 0.088, 0.0), 0.205, 0.185, 16, m_idx["al7075"], UV_AL_CLEAN)
    add_cyl_between(bm, (0.0, 0.028, 0.0), (0.0, 0.044, 0.0), 0.245, 0.245, 16, m_idx["gunmetal"], UV_GUN_CLEAN)
    # 8 perimeter hex socket bolts on circular hub flange
    for bi in range(8):
        a = bi * math.tau / 8.0
        add_hex_bolt(bm, (math.cos(a) * 0.215, 0.042, math.sin(a) * 0.215), (0.0, 1.0, 0.0), 0.013, 0.018, m_idx["al7075"])

    # 4 Corner Titanium Quick-Lock Clevis Bosses & Hex Cap Bolts
    for sx in (-0.22, 0.22):
        for sz in (-0.22, 0.22):
            add_cyl_between(bm, (sx, -0.038, sz), (sx, 0.052, sz), 0.032, 0.032, 8, m_idx["gunmetal"], UV_GUN_CLEAN)
            add_hex_bolt(bm, (sx, 0.050, sz), (0.0, 1.0, 0.0), 0.020, 0.020, m_idx["al7075"])

    # Side Quick-Disconnect Slurry Dry-Break Coupling (+X w/ machined hex collar!) & 500V DC Blind-Mate HVDC Plug (-X)
    add_cyl_between(bm, (0.235, -0.048, 0.0), (0.235, 0.075, 0.0), 0.048, 0.048, 10, m_idx["copper"], (0.1, 0.1, 0.9, 0.9))
    add_cyl_between(bm, (0.235, -0.056, 0.0), (0.235, -0.024, 0.0), 0.062, 0.062, 6, m_idx["al7075"], UV_AL_CLEAN, smooth=False)
    add_box(bm, (-0.21, 0.01, 0.0), (0.09, 0.11, 0.12), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.008)

    return finalize_mesh_obj("ToolCoupler_ISO", bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 7. TOGGLEABLE TOOL HEAD A — PRINTNOZZLE_HEAD (CON-PRT-01 Close-Up Hero!)
# ---------------------------------------------------------------------------
def build_print_nozzle_head(
    parent: bpy.types.Object,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Exact match to Panel 03 Left ("EXTRUSION NOZZLE (CON-PRT-01)"):
      - Upper ISO mating flange flush against ToolCoupler_ISO (y = -0.028..-0.078 m)
      - Heated progressive-cavity extrusion barrel + Kapton thermal jacket + Feed Manifold elbow
      - Swivel turret carrying Dual Articulated Bead-Shaping Trowels
      - Compact Optical Laser Profilometer Scanner tilted down at the bead exit
      - Heated 30 mm hardened extrusion nozzle cone weathered w/ dried lavacrete mortar splatter!
    """
    bm = bmesh.new()

    # 1. Upper Mating Flange & Rotary Turret Collar (flush against ToolCoupler_ISO @ y = -0.028 m)
    add_box(bm, (0.0, -0.052, 0.0), (0.52, 0.048, 0.52), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.018)
    add_cyl_between(bm, (0.0, -0.074, 0.0), (0.0, -0.16, 0.0), 0.175, 0.155, 16, m_idx["al7075"], UV_AL_CLEAN)

    # 2. Heated Extrusion Barrel w/ Crinkled Gold-Kapton Thermal Jacket & Copper Heater Rings (y = -0.16..-0.56 m)
    add_cyl_between(bm, (0.0, -0.16, 0.0), (0.0, -0.54, 0.0), 0.138, 0.132, 18, m_idx["al7075"], UV_AL_CLEAN)
    # Gold Kapton thermal insulation wrap band around heated dosing chamber
    add_cyl_between(bm, (0.0, -0.22, 0.0), (0.0, -0.44, 0.0), 0.148, 0.148, 18, m_idx["kapton"], UV_KAP_GOLD, smooth=False)
    for hy in (-0.21, -0.33, -0.45):
        add_cyl_between(bm, (0.0, hy - 0.016, 0.0), (0.0, hy + 0.016, 0.0), 0.156, 0.156, 16, m_idx["copper"], (0.1, 0.1, 0.9, 0.9))

    # Side Feed Manifold Elbow (+X connecting cleanly up into ToolCoupler_ISO dry-break port!)
    add_poly_pipe(
        bm,
        [(0.235, -0.052, 0.0), (0.245, -0.22, 0.0), (0.14, -0.28, 0.0)],
        0.042,
        10,
        m_idx["gunmetal"],
        UV_GUN_CLEAN,
        m_idx["copper"],
        (0.1, 0.1, 0.9, 0.9),
    )
    # Pressure transducer boss on -X side of barrel
    add_cyl_between(bm, (-0.13, -0.30, 0.0), (-0.23, -0.30, 0.0), 0.036, 0.028, 8, m_idx["al7075"], UV_AL_CLEAN)
    add_cyl_between(bm, (-0.23, -0.30, 0.0), (-0.26, -0.30, 0.0), 0.024, 0.024, 8, m_idx["ochre"], UV_OCH_CLEAN)

    # 3. Swivel Turret Collar & Dual Articulated Bead-Shaping Trowels (y = -0.54..-1.05 m)
    add_cyl_between(bm, (0.0, -0.54, 0.0), (0.0, -0.66, 0.0), 0.162, 0.152, 16, m_idx["gunmetal"], UV_GUN_CLEAN)
    for sz in (-1.0, 1.0):
        # Rotary servo mount boss on turret flank
        add_cyl_between(bm, (0.0, -0.60, sz * 0.15), (0.0, -0.60, sz * 0.24), 0.048, 0.044, 10, m_idx["al7075"], UV_AL_CLEAN)
        add_cyl_between(bm, (0.0, -0.60, sz * 0.24), (0.0, -0.60, sz * 0.27), 0.034, 0.034, 8, m_idx["ochre"], UV_OCH_CLEAN)
        # Articulated upper & lower linkage arms sweeping cleanly around the nozzle exit
        add_cyl_between(bm, (0.0, -0.60, sz * 0.21), (0.0, -0.78, sz * 0.22), 0.020, 0.018, 6, m_idx["al7075"], UV_AL_CLEAN)
        add_sphere_node(bm, (0.0, -0.78, sz * 0.22), 0.028, m_idx["gunmetal"], UV_GUN_CLEAN)
        add_cyl_between(bm, (0.0, -0.78, sz * 0.22), (0.0, -0.94, sz * 0.125), 0.018, 0.016, 6, m_idx["al7075"], UV_AL_MORTAR)
        # Smooth angled stainless bead-shaping trowel blade flanking the 30 mm lavacrete bead!
        trowel_rot = Matrix.Rotation(math.radians(sz * 16.0), 4, "X")
        add_box(bm, (0.0, -0.97, sz * 0.105), (0.145, 0.14, 0.016), m_idx["al7075"], UV_AL_MORTAR, bevel=0.004, rot_m=trowel_rot)

    # 4. Compact Optical Laser Profilometer Scanner (+X flank, tilted 32 deg downward at bead zone!)
    add_cyl_between(bm, (0.14, -0.58, 0.0), (0.28, -0.62, 0.0), 0.024, 0.024, 6, m_idx["al7075"], UV_AL_CLEAN)
    rot_scan = Matrix.Rotation(math.radians(-32.0), 4, "Y")  # Tilts scanner face inward-down toward bead!
    add_box(bm, (0.29, -0.70, 0.0), (0.11, 0.19, 0.15), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012, rot_m=rot_scan)
    # Recessed dark optical window bezel & subtle calibration stripe
    add_box(bm, (0.245, -0.73, 0.0), (0.04, 0.12, 0.11), m_idx["tracks_ptfe"], UV_TRK_CER, rot_m=rot_scan)
    add_box(bm, (0.34, -0.67, 0.0), (0.02, 0.04, 0.13), m_idx["ochre"], UV_OCH_CLEAN, rot_m=rot_scan)
    # Shielded profilometer cable looping cleanly up to ISO coupler
    add_poly_pipe(bm, [(0.29, -0.60, 0.04), (0.30, -0.34, 0.08), (0.22, -0.08, 0.10)], 0.013, 6, m_idx["tracks_ptfe"], UV_TRK_PTFE)

    # 5. Heated 30 mm Basalt-Lavacrete Extrusion Nozzle Cone (conformal tapered thermal bands + dried mortar crust!)
    add_cyl_between(bm, (0.0, -0.66, 0.0), (0.0, -0.84, 0.0), 0.118, 0.086, 16, m_idx["gunmetal"], UV_GUN_CLEAN)
    def _cone_r(y_val: float) -> float:
        return 0.118 + ((-0.66 - y_val) / 0.18) * (0.086 - 0.118)
    for y_hi, y_lo in ((-0.688, -0.716), (-0.746, -0.774), (-0.804, -0.832)):
        add_cyl_between(bm, (0.0, y_hi, 0.0), (0.0, y_lo, 0.0), _cone_r(y_hi) + 0.009, _cone_r(y_lo) + 0.009, 16, m_idx["al7075"], UV_AL_CLEAN)
    add_cyl_between(bm, (0.0, -0.84, 0.0), (0.0, -0.97, 0.0), 0.082, 0.044, 14, m_idx["al7075"], UV_AL_MORTAR)
    # Hardened steel 30 mm extrusion tip + textured dried lavacrete mortar buildup collar (tip @ y = -1.06 m!)
    add_cyl_between(bm, (0.0, -0.97, 0.0), (0.0, -1.06, 0.0), 0.040, 0.028, 12, m_idx["tracks_ptfe"], UV_TRK_MORT)
    add_cyl_between(bm, (0.0, -0.93, 0.0), (0.0, -0.985, 0.0), 0.060, 0.048, 10, m_idx["tracks_ptfe"], UV_TRK_MORT, smooth=False)

    obj = finalize_mesh_obj("PrintNozzle_Head", bm, mat_list, parent, (0.0, 0.0, 0.0))
    obj["default_visible"] = True
    return obj


# ---------------------------------------------------------------------------
# 8. TOGGLEABLE TOOL HEAD B — MICROWAVESINTER_HEAD (CON-SINT-01 Close-Up Hero!)
# ---------------------------------------------------------------------------
def build_microwave_sinter_head(
    parent: bpy.types.Object,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Exact match to Panel 03 Right ("MICROWAVE SINTERING HEAD (CON-SINT-01)"):
      - Upper ISO mating flange + machined rotary adapter pedestal (flush against ToolCoupler_ISO!)
      - Flat Matte-White Z-93 Zenith Thermal Cooling Radiator Top Lid (1.52 x 0.10 x 1.38 m)
      - Rectangular 2.45 GHz Solid-State Waveguide Housing (1.44 x 0.44 x 1.30 m)
      - Crisp bolted "RF HAZARD 2.45 GHz — 35 kW" placards on BOTH East/West & North/South flanks!
      - Dark Refractory Ceramic RF Choke Skirt enclosing dull gold/brass waveguide horn array (ZERO red lasers!)
    """
    bm = bmesh.new()

    # 1. Top ISO Mating Flange & Heavy Square Adapter Pedestal (y = -0.028..-0.26 m)
    add_box(bm, (0.0, -0.052, 0.0), (0.52, 0.048, 0.52), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.018)
    add_box(bm, (0.0, -0.165, 0.0), (0.38, 0.18, 0.38), m_idx["al7075"], UV_AL_CLEAN, bevel=0.016)
    # 4 corner stiffening gusset struts + HVDC bus power conduit gland into waveguide box
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_cyl_between(bm, (sx * 0.18, -0.07, sz * 0.18), (sx * 0.24, -0.26, sz * 0.24), 0.022, 0.022, 6, m_idx["gunmetal"], UV_GUN_CLEAN)
    add_cyl_between(bm, (-0.21, -0.05, 0.0), (-0.21, -0.26, 0.0), 0.036, 0.036, 8, m_idx["ochre"], UV_OCH_CLEAN)

    # 2. Flat Matte-White Z-93 Thermal Radiator Top Lid (1.52 x 0.095 x 1.38 m @ y = -0.26..-0.355 m!)
    add_box(bm, (0.0, -0.308, 0.0), (1.52, 0.095, 1.38), m_idx["z93"], UV_Z93_CLEAN, bevel=0.016)
    # Crisp non-mirrored Z-93 zenith stencil panel on top surface (y = -0.258 m)
    add_stencil_quad(
        bm,
        (-0.71, -0.258, 0.64),
        (0.71, -0.258, 0.64),
        (0.71, -0.258, -0.64),
        (-0.71, -0.258, -0.64),
        m_idx["z93"],
        UV_Z93_SINT,
    )
    # Perimeter hex tie-down bolts around Z-93 radiator lid
    for bx in (-0.68, -0.24, 0.24, 0.68):
        for bz in (-0.61, 0.61):
            add_hex_bolt(bm, (bx, -0.262, bz), (0.0, 1.0, 0.0), 0.016, 0.015, m_idx["al7075"])

    # 3. Rectangular 2.45 GHz Solid-State Waveguide Housing (1.44 x 0.44 x 1.30 m @ y = -0.355..-0.795 m)
    add_box(bm, (0.0, -0.575, 0.0), (1.44, 0.44, 1.30), m_idx["al7075"], UV_AL_CLEAN, bevel=0.022)
    # Armored gunmetal lower skirt frame & corner bumper guards
    add_box(bm, (0.0, -0.78, 0.0), (1.48, 0.07, 1.34), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.012)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm, (sx * 0.725, -0.575, sz * 0.655), (0.055, 0.42, 0.055), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.010)
            # Ochre corner hazard corner accents
            add_box(bm, (sx * 0.742, -0.76, sz * 0.672), (0.045, 0.09, 0.045), m_idx["ochre"], UV_OCH_HAZ)

    # Recessed side diagnostic/waveguide-tuner ports on ±Z faces (matching Panel 03!)
    for sz in (-1.0, 1.0):
        add_box(bm, (0.44, -0.56, sz * 0.658), (0.34, 0.22, 0.04), m_idx["gunmetal"], UV_GUN_CLEAN, bevel=0.008)
        add_box(bm, (0.44, -0.56, sz * 0.674), (0.26, 0.15, 0.02), m_idx["tracks_ptfe"], UV_TRK_CER)
        # Crisp bolted "RF HAZARD 2.45 GHz — 35 kW" placard (0.76 x 0.40 m = 1.90:1 exact!) on ±Z faces
        qz = sz * 0.665
        if sz > 0:
            add_stencil_quad(bm, (-0.56, -0.76, qz), (0.20, -0.76, qz), (0.20, -0.36, qz), (-0.56, -0.36, qz), m_idx["gunmetal"], UV_GUN_RF)
        else:
            add_stencil_quad(bm, (0.20, -0.76, qz), (-0.56, -0.76, qz), (-0.56, -0.36, qz), (0.20, -0.36, qz), m_idx["gunmetal"], UV_GUN_RF)

    # Crisp bolted "RF HAZARD 2.45 GHz — 35 kW" placards (0.76 x 0.40 m = 1.90:1 exact!) on BOTH +X and -X faces too!
    add_stencil_quad(bm, (0.728, -0.76, 0.38), (0.728, -0.76, -0.38), (0.728, -0.36, -0.38), (0.728, -0.36, 0.38), m_idx["gunmetal"], UV_GUN_RF)
    add_stencil_quad(bm, (-0.728, -0.76, -0.38), (-0.728, -0.76, 0.38), (-0.728, -0.36, 0.38), (-0.728, -0.36, -0.38), m_idx["gunmetal"], UV_GUN_RF)

    # 4. Dark Refractory Sintered-Ceramic RF Choke Skirt (y = -0.80..-1.12 m) + Recessed Gold Waveguide Horn Array!
    # Neck transition ring
    add_cyl_between(bm, (0.0, -0.79, 0.0), (0.0, -0.88, 0.0), 0.44, 0.48, 20, m_idx["gunmetal"], UV_GUN_CLEAN)
    # Flared dark ceramic RF choke bell (matches Panel 03 dark flared refractory skirt!)
    add_cyl_between(bm, (0.0, -0.88, 0.0), (0.0, -1.07, 0.0), 0.48, 0.62, 24, m_idx["tracks_ptfe"], UV_TRK_CER)
    # Stepped quarter-wave RF choke labyrinth rim lip (y = -1.07..-1.12 m, bottom dust-weathered!)
    add_cyl_between(bm, (0.0, -1.065, 0.0), (0.0, -1.115, 0.0), 0.645, 0.635, 24, m_idx["tracks_ptfe"], UV_TRK_CER)
    # Subtle recessed dull gold/brass 2.45 GHz waveguide horn cluster visible from underneath (ZERO glowing lasers!)
    for hx in (-0.20, 0.20):
        for hz in (-0.18, 0.18):
            add_cyl_between(bm, (hx, -0.86, hz), (hx, -1.06, hz), 0.08, 0.13, 8, m_idx["copper"], (0.1, 0.1, 0.9, 0.9))

    obj = finalize_mesh_obj("MicrowaveSinter_Head", bm, mat_list, parent, (0.0, 0.0, 0.0))
    obj["default_visible"] = False
    return obj


# ---------------------------------------------------------------------------
# MAIN BUILD PIPELINE & EXPORT
# ---------------------------------------------------------------------------
def build_con_prt_01():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = build_pbr_texture_suite()
    mats = create_materials(tex_suite)
    mat_order = ["gunmetal", "al7075", "cfrp", "ochre", "kapton", "z93", "tracks_ptfe", "copper", "beacon"]
    mat_list = [mats[k] for k in mat_order]
    m_idx = {k: i for i, k in enumerate(mat_order)}

    # Articulated Node Tree (Exact Required Node Names!)
    root_obj = make_empty("CON_PRT_01_Root", None, (0.0, 0.0, 0.0))
    bridge_x = make_empty("GantryBridge_X", root_obj, (0.0, 0.0, 0.0))

    # 1. South Crawler Leg (z = -7.70) + 2 Crawler Pods + Side-Strapped Cantilevered Gold-MLI Mixer Silo + Fat Passive Support Wheel!
    leg_south = build_aframe_leg("CrawlerLeg_South", bridge_x, (0.0, 0.0, Z_SOUTH), -1.0, mat_list, m_idx)
    build_crawler_pod("CrawlerPod_SW", leg_south, (-POD_X, 0.0, 0.0), -1.0, mat_list, m_idx)
    build_crawler_pod("CrawlerPod_SE", leg_south, (+POD_X, 0.0, 0.0), -1.0, mat_list, m_idx)
    silo_obj = build_attached_mixer_silo(leg_south, (0.0, 0.0, SILO_LOCAL_Z), mat_list, m_idx)
    build_hopper_support_wheel(silo_obj, (0.0, 0.3400, -1.02), mat_list, m_idx)

    # 2. North Crawler Leg (z = +8.80) + 2 Crawler Pods + Zenith Z-93 Power/Inverter Radiator Module!
    leg_north = build_aframe_leg("CrawlerLeg_North", bridge_x, (0.0, 0.0, Z_NORTH), +1.0, mat_list, m_idx)
    build_crawler_pod("CrawlerPod_NW", leg_north, (-POD_X, 0.0, 0.0), +1.0, mat_list, m_idx)
    build_crawler_pod("CrawlerPod_NE", leg_north, (+POD_X, 0.0, 0.0), +1.0, mat_list, m_idx)
    build_north_power_radiator(leg_north, (0.0, 0.0, 0.65), mat_list, m_idx)

    # 3. Overhead 17.60 m Pinned 7075-Al + CFRP Open Space-Frame Portal Bridge
    build_portal_truss(bridge_x, (0.0, PORTAL_CLEAR_Y, Z_MID), mat_list, m_idx)

    # 4. Rolling Z-Carriage -> Telescoping Vertical Mast -> ISO Quick-Coupler -> Toggleable Tool Heads!
    trolley_z = build_trolley_carriage(bridge_x, (0.0, PORTAL_CLEAR_Y, 0.0), mat_list, m_idx)
    mast_y = build_telescoping_mast(trolley_z, (0.0, -2.40, 0.0), mat_list, m_idx)
    coupler_iso = build_tool_coupler_iso(mast_y, (0.0, -0.35, 0.0), mat_list, m_idx)
    build_print_nozzle_head(coupler_iso, mat_list, m_idx)
    build_microwave_sinter_head(coupler_iso, mat_list, m_idx)

    # -----------------------------------------------------------------------
    # VERIFY METRICS (TRIS, DRAW CALLS / MATERIALS, EXACT WORLD AABB)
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

    manifest = {
        "asset": "CON-PRT-01 + CON-SINT-01",
        "total_tris": total_tris,
        "tri_budget": 39500,
        "material_count": len(used_mats),
        "material_budget": 9,
        "materials": sorted(used_mats),
        "world_bounds_godot": {
            "min": [round(v, 4) for v in g_min],
            "max": [round(v, 4) for v in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "articulation": {
            "GantryBridge_X": "Translates X along graded Arcadia regolith (H4 -> H5 -> H6, ZERO rails!)",
            "Hopper_SupportWheel_Roll": {
                "world_pivot": [0.0, 0.34, -10.62],
                "outer_radius_m": 0.34,
                "width_m": 0.52,
                "roll_axis": "Z",
                "roll_formula": "rotation.z = -gantry_x / 0.340 (passive roll synced to GantryBridge_X travel!)",
            },
            "TrolleyCarriage_Z": "Translates Z in [-5.10, +5.10 m] along PortalTruss_Main",
            "TelescopingMast_Y": "Translates Y vertically (active wall_h + nozzle offset)",
            "ToolCoupler_ISO": "ISO 3-point quick-disconnect flange at world y = 2.65 m in default pose",
            "PrintNozzle_Head": {"default_visible": True, "mode": "Phase 2 Lavacrete 30 mm Wall Extrusion"},
            "MicrowaveSinter_Head": {"default_visible": False, "mode": "CON-SINT-01 2.45 GHz 35 kW Basalt Sintering"},
        },
        "components": per_obj_stats,
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 76)
    print(f"[CON-PRT-01] TOTAL TRIS : {total_tris:,}  (budget <= 39,500)")
    print(f"[CON-PRT-01] MATERIALS  : {len(used_mats)}  (budget <= 9): {sorted(used_mats)}")
    print(f"[CON-PRT-01] WORLD MIN  : {manifest['world_bounds_godot']['min']}  (y_min MUST be 0.0000)")
    print(f"[CON-PRT-01] WORLD MAX  : {manifest['world_bounds_godot']['max']}")
    print(f"[CON-PRT-01] WORLD SIZE : {manifest['world_bounds_godot']['size']}")
    for cname, cst in per_obj_stats.items():
        print(f"  - {cname:<24s} tris={cst['tris']:5d}  y=[{cst['min'][1]:.3f}, {cst['max'][1]:.3f}]  z=[{cst['min'][2]:.2f}, {cst['max'][2]:.2f}]")
    print("=" * 76)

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
    print(f"[CON-PRT-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_con_prt_01()
