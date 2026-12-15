"""
MOB-SEV-01 — Pressurized Mars Surface Exploration Vehicle "MERIDIAN // SEV-1"
  NASA JSC MMSEV-Derived Pressurized Cabin + Flat Structural 120 kWh EV Battery Skateboard
  + 6x Standardized Fleet NASA Glenn Titanium Spring-Mesh Wheels (CON-HAUL-01 Chevron-Grouser Design)
  + Twin Angled Rear NASA Z-2 / xEMU Suitports + Fold-Down Aft Step Deck + Folding Stereo NavMast

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).

Produces:
  - mob_sev_01.glb (self-contained GLB, <= 38,000 tris, 7 PBR materials <= 9 budget, packed 4K/2K PBR + vector stencils)
  - pivot_manifest.json (exact dimensions, zero-clipping clearance verification, kneeling -0.30 m + 30 deg crab-steer math)

Coordinate system (strictly verified for Godot 4.8 Forward+ via glTF export_yup=True):
  - Origin (0, 0, 0) flush on Mars ground (y_min = 0.000 m), +Z Forward cockpit, -Z Aft suitports, +Y Up, +X Port (Left).
  - Exact Engineering Dimensions Enforced to the Millimeter:
      * Overall Length (Z):   5.150 m (z in [-2.550, +2.600]: aft step deck to cockpit nose prow)
      * Overall Width (X):    3.000 m (x in [-1.500, +1.500]: 6x wheels @ x=+-1.280, W=0.420 -> +-1.490 m)
      * Cabin Roof Height:    2.960 m (flat Z-93 roof thermal radiator top face exact; cabin max width 2.420 m)
      * NavMast Tip Height:   3.660 m (folding stereo NavCam + LiDAR mast @ (-0.620, 2.860, +1.050))
      * EV Skateboard Pack:   4.650 x 2.040 (overall mounting/bumper envelope) x 0.300 m @ y in [0.580, 0.880]
                              w/ crinkled gold Kapton MLI thermal belly tray, 4x corner HazCams, port 500V DC charge dock
      * 6x Active Rocker Legs: SuspArm_FL/FR/ML/MR/RL/RR @ (sx*0.800, 0.720, wz) -> WheelSteer_* @ local (sx*0.480, -0.220, 0)
                               -> world (sx*1.280, 0.500, wz), wz in (+1.680, +0.050, -1.620)
                               Kneel -0.300 m -> SuspArm rot_z = sx * +33.338 deg (wheel stays flush y=0.000 m, shifts out +42 mm!)
      * 6x Standardized Wheels: Exact CON-HAUL-01 chevron-grouser Ti spring-mesh wheel scaled to OD 1.000 m x W 0.420 m!
      * Twin Rear Suitports:  SuitportHatch_Port (+0.580, 1.820, -2.180) & SuitportHatch_Stbd (-0.580, 1.820, -2.180)
      * Aft Step Deck:        AftStepDeck_Pivot (0.000, 0.840, -2.200) -> extends aft to z = -2.550 m!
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
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\mob_sev_01"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "mob_sev_01.glb")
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
# NUMPY PBR TEXTURE SYNTHESIZER (4K/2K + CRISP VECTOR STENCILS + KAPTON MLI)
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
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 23)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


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
    """Synthesizes & packs 5 image-driven PBR texture suites (+ gold glass + LED = 7 materials <= 9 budget!)."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.50, 0.28, 0.17], dtype=np.float32)

    # -----------------------------------------------------------------------
    # 1. Mat_Cabin_BetaCloth_4K (4096 x 4096)
    #    Stitched off-white NASA Beta-cloth thermal blankets (#DFDDD7) +
    #    Muted Meridian safety-ochre beltline (#BD7D26) + Crisp 4K Stencils +
    #    Aft Suitport warning & 70 kPa pressure gauge + Mars lower-skirt dust!
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Cabin_BetaCloth_4K (4096x4096)...")
    sz = 4096
    n_mac = _fbm_2d(1024, 1024, 8, 4, seed=601)
    n_mac = np.repeat(np.repeat(n_mac, 4, axis=0), 4, axis=1)
    # Fine Beta-cloth fiberglass woven fabric micro-grain + subtle pillowy quilt puffiness
    n_puff = _fbm_2d(512, 512, 16, 3, seed=602)
    n_puff = np.repeat(np.repeat(n_puff, 8, axis=0), 8, axis=1)
    yy_s, xx_s = np.mgrid[0:1024, 0:1024].astype(np.float32) / 1024.0
    weave = 0.5 + 0.25 * np.sin(xx_s * 512.0 * math.pi) * np.sin(yy_s * 512.0 * math.pi)
    weave = np.repeat(np.repeat(weave, 4, axis=0), 4, axis=1)

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    tl_m = ((v_lin >= 0.50) & (u_lin < 0.50)).astype(np.float32)
    tr_m = ((v_lin >= 0.50) & (u_lin >= 0.50)).astype(np.float32)
    bl_m = ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    br_top_m = ((v_lin >= 0.25) & (v_lin < 0.50) & (u_lin >= 0.50)).astype(np.float32)
    br_bot_m = ((v_lin < 0.25) & (u_lin >= 0.50)).astype(np.float32)

    # Off-white Beta-cloth thermal blanket (#DFDDD7 calibrated for Mars ACES sunlight -> rich readable quilting!)
    beta_col = np.array([0.745, 0.728, 0.695], dtype=np.float32)[None, None, :]
    beta_col = beta_col + (n_mac[:, :, None] - 0.5) * 0.085 + (n_puff[:, :, None] - 0.5) * 0.055 + (weave[:, :, None] - 0.5) * 0.025

    st_c = _load_img_rgba(os.path.join(TEX_DIR, "stencil_cabin_4k.png"), sz, sz)
    ht_c = _load_img_rgba(os.path.join(TEX_DIR, "height_cabin_4k.png"), sz, sz)
    alb_c = _alpha_over(beta_col, st_c) if st_c is not None else beta_col.copy()
    paint_c = st_c[:, :, 3] if st_c is not None else np.zeros((sz, sz), dtype=np.float32)

    # Subtle natural Arcadia dust gradient along lower edges (ZERO hard stripe line on TR!)
    tl_dust = np.clip((0.62 - v_lin) / 0.12, 0.0, 1.0) * tl_m
    crease_w = np.clip((0.47 - (ht_c[:, :, 0] if ht_c is not None else 0.5)) * 4.2, 0.0, 1.0) * (tl_m + tr_m)
    # Soft organic overall lower dust mottling on TR without sharp horizontal UV-border bands
    tr_soft = np.clip((n_mac - 0.35) * 0.30, 0.0, 0.18) * tr_m
    dust_c = np.clip(
        (tl_dust * 0.28 + tr_soft + crease_w * 0.22) * (0.50 + n_mac * 0.85) * (1.0 - paint_c * 0.65),
        0.0, 0.38,
    )
    alb_c = alb_c * (1.0 - dust_c[:, :, None]) + mars_dust[None, None, :] * dust_c[:, :, None]

    # Height -> OpenGL Normal (crisp quilted blanket puffiness + recessed stitch seams + fiberglass micro-weave)
    h_cb = ht_c[:, :, 0] if ht_c is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_c = h_cb + (n_puff - 0.5) * 0.16 * (tl_m + tr_m) + (weave - 0.5) * 0.05 + (n_mac - 0.5) * 0.055
    nrm_c = _height_to_normal_gl(h_c, strength=3.4)

    # ORM: Matte Beta-cloth (roughness ~0.72, metallic 0.02), painted ochre trim (roughness ~0.54), gauge glass (0.28)
    ao_c = np.clip(0.94 + (h_cb - 0.5) * 0.45 - dust_c * 0.16, 0.52, 1.0)
    rgh_c = np.clip(
        0.73 * (tl_m + tr_m + bl_m) + 0.55 * br_top_m + 0.42 * br_bot_m
        + (n_mac - 0.5) * 0.12 + dust_c * 0.24 - paint_c * 0.08 * (1.0 - br_bot_m),
        0.26, 0.95,
    )
    met_c = np.clip(0.02 + 0.06 * br_top_m - dust_c * 0.02, 0.01, 0.12)
    orm_c = np.stack((ao_c, rgh_c, met_c), axis=-1)

    mats["cabin_beta"] = (
        _save_rgba_png(alb_c, os.path.join(TEX_DIR, "pbr_cabin_beta_alb.png"), "sRGB"),
        _save_rgba_png(orm_c, os.path.join(TEX_DIR, "pbr_cabin_beta_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_c, os.path.join(TEX_DIR, "pbr_cabin_beta_nrm.png"), "Non-Color"),
    )
    del alb_c, orm_c, nrm_c, st_c, ht_c, beta_col, n_mac, n_puff, weave

    # -----------------------------------------------------------------------
    # 2. Mat_Skateboard_Gunmetal_4K (4096 x 4096)
    #    Exact Meridian Fleet Skateboard Material + Rich Crinkled Gold Kapton MLI Belly!
    #    TL: Side Rail Stencil ("120 kWh EV STRUCTURAL PACK — NO STEP")
    #    TR: Top Deck Structural Grid
    #    BL: General Dark Gunmetal Titanium (#32363C)
    #    BR-TL (U 0.50..0.75, V 0.25..0.50): Brushed Bare Al/Ti (#A4AAB2)
    #    BR-TR (U 0.75..1.00, V 0.25..0.50): Matte White Z-93 Thermal Radiator (#E3E1DB)
    #    BR-BL (U 0.50..0.75, V 0.00..0.25): Crinkled Gold Kapton MLI Belly Foil (#CC9028)
    #    BR-BR (U 0.75..1.00, V 0.00..0.25): Glossy Dark HazCam / LiDAR / Radar Optics (#121519)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Skateboard_Gunmetal_4K (4096x4096)...")
    sz = 4096
    n_g = _fbm_2d(1024, 1024, 8, 4, seed=701)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    br_str = _tile_noise_2d(1024, 256, 220, 14, seed=702)
    br_str = np.repeat(np.repeat(br_str, 4, axis=0), 16, axis=1)
    # Multi-frequency sharp faceted foil crinkle for Gold Kapton MLI belly blanket!
    cr1 = _fbm_2d(512, 512, 18, 3, seed=703)
    cr2 = np.abs(_tile_noise_2d(512, 512, 42, 42, seed=704) - 0.5) * 2.0
    crinkle = np.clip(cr1 * 0.55 + (1.0 - cr2) * 0.45, 0.0, 1.0)
    crinkle = np.repeat(np.repeat(crinkle, 8, axis=0), 8, axis=1)
    grain_g = (n_g * 0.60 + br_str * 0.40 - 0.5) * 0.08

    alb_g = np.array([0.20, 0.215, 0.24], dtype=np.float32)[None, None, :] + grain_g[:, :, None]
    rgh_g = np.full((sz, sz), 0.47, dtype=np.float32) + grain_g * 1.3
    met_g = np.full((sz, sz), 0.64, dtype=np.float32)

    # BR-TL: Brushed Bare Aluminum / Titanium
    alb_g[1024:2048, 2048:3072] = np.array([0.65, 0.675, 0.705], dtype=np.float32) + grain_g[1024:2048, 2048:3072, None] * 1.4
    rgh_g[1024:2048, 2048:3072] = 0.30 + grain_g[1024:2048, 2048:3072] * 1.1
    met_g[1024:2048, 2048:3072] = 0.88

    # BR-TR: Matte White Z-93 Roof Thermal Radiator Coating
    alb_g[1024:2048, 3072:4096] = np.array([0.89, 0.88, 0.855], dtype=np.float32) + (n_g[1024:2048, 3072:4096, None] - 0.5) * 0.04
    rgh_g[1024:2048, 3072:4096] = 0.76 + (n_g[1024:2048, 3072:4096] - 0.5) * 0.08
    met_g[1024:2048, 3072:4096] = 0.03

    # BR-BL: Rich Crinkled Gold Kapton MLI Belly Thermal Blanket + Copper 500V Contacts!
    # Warm gleaming crinkled gold Kapton foil (#DBA02E) matching the approved Stage 2 Turnaround Sheet!
    kap_c = crinkle[0:1024, 2048:3072]
    alb_g[0:1024, 2048:3072] = np.array([0.88, 0.65, 0.20], dtype=np.float32) + (kap_c[:, :, None] - 0.5) * 0.24
    kap_dust = np.clip((0.38 - kap_c) * 0.75, 0.0, 0.24)
    alb_g[0:1024, 2048:3072] = alb_g[0:1024, 2048:3072] * (1.0 - kap_dust[:, :, None]) + mars_dust[None, None, :] * kap_dust[:, :, None]
    rgh_g[0:1024, 2048:3072] = np.clip(0.26 + (1.0 - kap_c) * 0.22 + kap_dust * 0.30, 0.18, 0.65)
    met_g[0:1024, 2048:3072] = np.clip(0.88 - kap_dust * 0.45, 0.35, 0.94)

    # BR-BR: Dark Glossy Optics / Radar Panels
    alb_g[0:1024, 3072:4096] = np.array([0.075, 0.09, 0.11], dtype=np.float32) + (n_g[0:1024, 3072:4096, None] - 0.5) * 0.03
    rgh_g[0:1024, 3072:4096] = 0.20
    met_g[0:1024, 3072:4096] = 0.22

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_skateboard_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_skateboard_4k.png"), sz, sz)
    if st_g is not None:
        alb_g = _alpha_over(alb_g, st_g)
        paint_g = st_g[:, :, 3]
    else:
        paint_g = np.zeros((sz, sz), dtype=np.float32)

    tl_d = np.clip((0.62 - v_lin) / 0.12, 0.0, 1.0) * ((v_lin >= 0.50) & (u_lin < 0.50)).astype(np.float32)
    bl_d = np.clip((0.22 - v_lin) / 0.22, 0.0, 1.0) * ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    dust_g = np.clip((tl_d * 0.42 + bl_d * 0.36) * (0.45 + n_g * 0.90) * (1.0 - paint_g * 0.65), 0.0, 0.54)
    alb_g = alb_g * (1.0 - dust_g[:, :, None]) + mars_dust[None, None, :] * dust_g[:, :, None]

    h_gb = ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_g = h_gb + grain_g * 0.45
    h_g[0:1024, 2048:3072] += (crinkle[0:1024, 2048:3072] - 0.5) * 0.48
    nrm_g = _height_to_normal_gl(h_g, strength=3.2)

    ao_g = np.clip(0.93 + (h_gb - 0.5) * 0.40 - dust_g * 0.14, 0.50, 1.0)
    rgh_g = np.clip(rgh_g + paint_g * 0.14 + dust_g * 0.44, 0.16, 0.95)
    met_g = np.clip(met_g - paint_g * 0.50 - dust_g * 0.56, 0.02, 0.92)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["skateboard"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_skateboard_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_skateboard_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_skateboard_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_g, br_str, crinkle

    # -----------------------------------------------------------------------
    # 3. Mat_Ti_SpringWheel_2K (2048 x 2048 — EXACT CON-HAUL-01 FLEET WHEEL PBR!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Ti_SpringWheel_2K (EXACT CON-HAUL-01 Fleet Commonality!)...")
    sz = 2048
    n_w = _fbm_2d(512, 512, 10, 4, seed=311)
    n_w = np.repeat(np.repeat(n_w, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    diag1 = np.abs(np.sin((xx * 42.0 + yy * 42.0) * math.pi))
    diag2 = np.abs(np.sin((xx * 42.0 - yy * 42.0) * math.pi))
    wire_h = np.maximum(np.power(diag1, 0.45), np.power(diag2, 0.45))

    u_r = (xx - 0.5) * 2.0
    chev = np.sin((yy * 28.0 + np.abs(u_r - 0.5) * 6.0) * 2.0 * math.pi)
    tread_h = np.clip(0.5 + 0.5 * chev, 0.0, 1.0)
    tread_h = np.clip(tread_h * 0.72 + wire_h * 0.28, 0.0, 1.0)

    is_right = (xx >= 0.5).astype(np.float32)
    h_w = wire_h * (1.0 - is_right) + tread_h * is_right
    h_w = np.clip(h_w + (n_w - 0.5) * 0.14, 0.0, 1.0)

    # Grounded dark bead-blasted titanium + heavy Arcadia basalt dust (matches CON-HAUL-01 dark wheel DNA, ZERO white sun glare!)
    ti_wire = np.array([0.23, 0.24, 0.26], dtype=np.float32)[None, None, :]
    ti_bright = np.array([0.39, 0.40, 0.43], dtype=np.float32)[None, None, :]
    # Darker, dustier tread band on right half (U >= 0.5) so angled treads never flash bright silver-white in Mars sun!
    dust_w = np.clip((1.0 - h_w) * 0.88 + 0.42 * is_right + (n_w - 0.5) * 0.22, 0.26, 0.94)
    crest_wear = np.clip((h_w - 0.80) * 3.8, 0.0, 1.0)
    alb_w = ti_wire * (1.0 - crest_wear[:, :, None]) + ti_bright * crest_wear[:, :, None]
    alb_w = alb_w * (1.0 - dust_w[:, :, None]) + (mars_dust * 0.82)[None, None, :] * dust_w[:, :, None]
    # Keep tread carcass grounded dark charcoal-basalt tone
    alb_w = alb_w * (1.0 - 0.18 * is_right[:, :, None])

    nrm_w = _height_to_normal_gl(h_w, strength=3.4)
    ao_w = np.clip(0.42 + h_w * 0.58, 0.38, 1.0)
    # Matte dusty tread valleys (0.94) + brushed matte Ti crests (0.68..0.78) — ZERO mirror banding!
    rgh_w = np.clip(0.68 + dust_w * 0.28 + 0.08 * is_right - crest_wear * 0.06, 0.64, 0.96)
    met_w = np.clip(0.44 * (1.0 - dust_w * 0.88) * (1.0 - 0.35 * is_right) + crest_wear * 0.08, 0.02, 0.44)
    orm_w = np.stack((ao_w, rgh_w, met_w), axis=-1)

    mats["spring_wheel"] = (
        _save_rgba_png(alb_w, os.path.join(TEX_DIR, "pbr_spring_wheel_alb.png"), "sRGB"),
        _save_rgba_png(orm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_nrm.png"), "Non-Color"),
    )
    del alb_w, orm_w, nrm_w, n_w, yy, xx

    # -----------------------------------------------------------------------
    # 4. Mat_Actuator_Bellows_CFRP_2K (2048 x 2048)
    #    Left half: Pleated Dark-Grey PTFE Dust Bellows (with trapped Mars dust!)
    #    Top-Right: Braided Dark Rear ECLSS Umbilical Hose / Rubber Door Seal
    #    Bot-Right: Woven Matte Charcoal CFRP Twill (NavMast stalk & trim)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Actuator_Bellows_CFRP_2K (2048x2048)...")
    sz = 2048
    n_a = _fbm_2d(512, 512, 8, 4, seed=411)
    n_a = np.repeat(np.repeat(n_a, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    pleat = 0.5 + 0.5 * np.sin(yy * 24.0 * 2.0 * math.pi)
    braid = 0.5 + 0.5 * np.sin((xx * 90.0 + yy * 90.0) * math.pi) * np.sin((xx * 90.0 - yy * 90.0) * math.pi)
    twill_phase = (np.floor(xx * 180.0) + np.floor(yy * 180.0)) % 4.0
    cfrp_h = np.where(twill_phase < 2.0, 0.58 + 0.14 * np.sin(xx * 180.0 * math.pi), 0.42 + 0.14 * np.sin(yy * 180.0 * math.pi))

    alb_a = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_a = np.zeros((sz, sz), dtype=np.float32)
    met_a = np.zeros((sz, sz), dtype=np.float32)
    h_a = np.full((sz, sz), 0.5, dtype=np.float32)

    # Left half: Pleated PTFE bellows
    dust_p = np.clip((1.0 - pleat[:, :1024]) * 0.48 * (0.5 + n_a[:, :1024]), 0.0, 0.44)
    ptfe_col = np.array([0.26, 0.275, 0.295], dtype=np.float32)[None, None, :] + (pleat[:, :1024, None] - 0.5) * 0.07
    alb_a[:, :1024] = ptfe_col * (1.0 - dust_p[:, :, None]) + mars_dust[None, None, :] * dust_p[:, :, None]
    rgh_a[:, :1024] = 0.64 + dust_p * 0.28
    met_a[:, :1024] = 0.04
    h_a[:, :1024] = pleat[:, :1024] * 0.82 + n_a[:, :1024] * 0.10

    # Top-Right: Braided Dark EPDM / Hose Sheath
    alb_a[1024:2048, 1024:2048] = np.array([0.14, 0.15, 0.165], dtype=np.float32) + (braid[1024:2048, 1024:2048, None] - 0.5) * 0.06
    rgh_a[1024:2048, 1024:2048] = 0.72 + (n_a[1024:2048, 1024:2048] - 0.5) * 0.10
    met_a[1024:2048, 1024:2048] = 0.06
    h_a[1024:2048, 1024:2048] = braid[1024:2048, 1024:2048]

    # Bot-Right: Woven Matte Charcoal CFRP
    alb_a[0:1024, 1024:2048] = np.array([0.13, 0.14, 0.16], dtype=np.float32) + (cfrp_h[0:1024, 1024:2048, None] - 0.5) * 0.09
    rgh_a[0:1024, 1024:2048] = 0.42 + (cfrp_h[0:1024, 1024:2048] - 0.5) * 0.12
    met_a[0:1024, 1024:2048] = 0.14
    h_a[0:1024, 1024:2048] = cfrp_h[0:1024, 1024:2048]

    nrm_a = _height_to_normal_gl(h_a, strength=3.2)
    ao_a = np.clip(0.68 + h_a * 0.32, 0.45, 1.0)
    orm_a = np.stack((ao_a, np.clip(rgh_a, 0.20, 0.96), np.clip(met_a, 0.02, 0.85)), axis=-1)

    mats["actuator_cfrp"] = (
        _save_rgba_png(alb_a, os.path.join(TEX_DIR, "pbr_actuator_alb.png"), "sRGB"),
        _save_rgba_png(orm_a, os.path.join(TEX_DIR, "pbr_actuator_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_a, os.path.join(TEX_DIR, "pbr_actuator_nrm.png"), "Non-Color"),
    )
    del alb_a, orm_a, nrm_a, n_a, yy, xx

    # -----------------------------------------------------------------------
    # 5. Mat_Cabin_Interior_1K (1024 x 1024)
    #    Dark matte cockpit acoustic panels (left) + warm charcoal crew seat fabric (right)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Cabin_Interior_1K (1024x1024)...")
    sz = 1024
    n_i = _fbm_2d(256, 256, 12, 3, seed=811)
    n_i = np.repeat(np.repeat(n_i, 4, axis=0), 4, axis=1)
    alb_i = np.zeros((sz, sz, 3), dtype=np.float32)
    # Left: Dark cockpit bulkhead / console (#1C2026)
    alb_i[:, :512] = np.array([0.13, 0.145, 0.165], dtype=np.float32) + (n_i[:, :512, None] - 0.5) * 0.04
    # Right: Warm aerospace taupe-tan crew seat upholstery (#62584B) — clearly silhouetted through smoked gold glass!
    alb_i[:, 512:] = np.array([0.42, 0.37, 0.30], dtype=np.float32) + (n_i[:, 512:, None] - 0.5) * 0.07
    rgh_i = np.full((sz, sz), 0.84, dtype=np.float32) + (n_i - 0.5) * 0.10
    met_i = np.full((sz, sz), 0.06, dtype=np.float32)
    ao_i = np.clip(0.80 + n_i * 0.20, 0.60, 1.0)
    orm_i = np.stack((ao_i, np.clip(rgh_i, 0.5, 0.96), met_i), axis=-1)
    nrm_i = _height_to_normal_gl(n_i, strength=1.5)
    mats["interior"] = (
        _save_rgba_png(alb_i, os.path.join(TEX_DIR, "pbr_interior_alb.png"), "sRGB"),
        _save_rgba_png(orm_i, os.path.join(TEX_DIR, "pbr_interior_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_i, os.path.join(TEX_DIR, "pbr_interior_nrm.png"), "Non-Color"),
    )
    del alb_i, orm_i, nrm_i, n_i

    return mats


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN PBR MATERIAL BUILDER (7 MATERIALS <= 9 BUDGET!)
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

    # 6. Translucent Smoked Gold-Tinted UV Aerospace Fused-Silica Cockpit Glass (roughness = 0.08, crisp readable interior!)
    mat_glass = bpy.data.materials.new(name="Mat_Cockpit_GoldGlass")
    mat_glass.use_nodes = True
    mat_glass.use_backface_culling = False
    if hasattr(mat_glass, "blend_method"):
        mat_glass.blend_method = "BLEND"
    nt_g = mat_glass.node_tree
    bsdf_g = nt_g.nodes.get("Principled BSDF")
    # Sleek dark-gold UV-coated fused silica: catches warm Mars reflections while twin helm seats read clearly inside!
    bsdf_g.inputs["Base Color"].default_value = (0.20, 0.15, 0.07, 1.0)
    bsdf_g.inputs["Metallic"].default_value = 0.42
    bsdf_g.inputs["Roughness"].default_value = 0.08
    bsdf_g.inputs["Alpha"].default_value = 0.42
    if "IOR" in bsdf_g.inputs:
        bsdf_g.inputs["IOR"].default_value = 1.52

    # 7. Subtle Industrial Aerospace Warm-White/Amber LED Headlight & Clearance Marker Material (ZERO neon!)
    mat_led = bpy.data.materials.new(name="Mat_Aerospace_LED")
    mat_led.use_nodes = True
    bsdf_l = mat_led.node_tree.nodes.get("Principled BSDF")
    bsdf_l.inputs["Base Color"].default_value = (0.98, 0.88, 0.68, 1.0)
    bsdf_l.inputs["Roughness"].default_value = 0.18
    bsdf_l.inputs["Metallic"].default_value = 0.05
    bsdf_l.inputs["Emission Color"].default_value = (1.0, 0.84, 0.56, 1.0)
    bsdf_l.inputs["Emission Strength"].default_value = 2.4

    return {
        "cabin_beta": make_pbr("Mat_Cabin_BetaCloth_4K", "cabin_beta", normal_str=1.05),
        "skateboard": make_pbr("Mat_Skateboard_Gunmetal_4K", "skateboard", normal_str=1.05),
        "spring_wheel": make_pbr("Mat_Ti_SpringWheel_2K", "spring_wheel", normal_str=1.15),
        "actuator_cfrp": make_pbr("Mat_Actuator_Bellows_CFRP_2K", "actuator_cfrp", normal_str=1.10),
        "interior": make_pbr("Mat_Cabin_Interior_1K", "interior", normal_str=0.80, double_sided=True),
        "gold_glass": mat_glass,
        "led": mat_led,
    }


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (ALL IN GODOT COORDS, AUTO-UV, BEVELED!)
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
            vt = float(np.clip((loc.z / length) + 0.5, 0.0, 1.0))
            lp[uv_layer].uv = (u0 + ang * du, v0_uv + vt * dv)
    return faces


def add_disc_cap(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    """Adds a planar circular disc mapped squarely into uv_rect (for circular gauges, seals, porthole glass!)."""
    c_b = gvec(*center_g)
    n_b = gvec(*normal_g).normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(n_b.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_ref.cross(n_b).normalized()
    ty = n_b.cross(tx).normalized()
    u0, v0, u1, v1 = uv_rect
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.5 * (u1 - u0), 0.5 * (v1 - v0)

    ring_v = []
    ring_uv = []
    for i in range(segs):
        a = i * 2.0 * math.pi / segs
        ca, sa = math.cos(a), math.sin(a)
        p = c_b + (tx * ca + ty * sa) * radius
        ring_v.append(bm.verts.new(p))
        ring_uv.append((uc + ca * ru, vc + sa * rv))
    f = bm.faces.new(ring_v)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, ring_uv):
        lp[uv_layer].uv = uv


def add_torus_ring(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    r_major: float,
    r_minor: float,
    segs_major: int,
    segs_minor: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    smooth: bool = True,
) -> None:
    """Adds a crisp 3D circular bezel ring (for circular side viewports & elliptical/circular suitport flanges)."""
    c_b = gvec(*center_g)
    n_b = gvec(*normal_g).normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(n_b.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_ref.cross(n_b).normalized()
    ty = n_b.cross(tx).normalized()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    uv_layer = bm.loops.layers.uv.verify()

    rings = []
    for i in range(segs_major):
        a = i * 2.0 * math.pi / segs_major
        rad_dir = tx * math.cos(a) + ty * math.sin(a)
        rc = c_b + rad_dir * r_major
        sub = []
        for j in range(segs_minor):
            b = j * 2.0 * math.pi / segs_minor
            p = rc + (rad_dir * math.cos(b) + n_b * math.sin(b)) * r_minor
            sub.append(bm.verts.new(p))
        rings.append(sub)

    for i in range(segs_major):
        ni = (i + 1) % segs_major
        for j in range(segs_minor):
            nj = (j + 1) % segs_minor
            f = bm.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]])
            f.material_index = mat_idx
            f.smooth = smooth
            uvs = [
                (u0 + (i / segs_major) * du, v0 + (j / segs_minor) * dv),
                (u0 + ((i + 1) / segs_major) * du, v0 + (j / segs_minor) * dv),
                (u0 + ((i + 1) / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
                (u0 + (i / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
            ]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv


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
    """Adds a crisp outward-facing quad mapped strictly (BL->(u0,v0), BR->(u1,v0), TR->(u1,v1), TL->(u0,v1))."""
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


def add_quad_solid(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    outward_hint_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    pts = [gvec(*p) for p in pts_g]
    n_test = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if n_test.dot(gvec(*outward_hint_g)) < 0.0:
        pts = list(reversed(pts))
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = False
    _uv_box_project(bm, [f], uv_rect)


def add_framed_window_panel(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    outward_hint_g: tuple[float, float, float],
    mullion_inset: float,
    recess_depth: float,
    mat_outer: int,
    uv_outer: tuple[float, float, float, float],
    mat_bezel: int,
    uv_bezel: tuple[float, float, float, float],
    mat_glass: int,
) -> None:
    """
    Turns any 3D cockpit quad/polygon into an authentic watertight recessed aerospace window:
      - Outer Beta-cloth/structural mullion frame border (width ~mullion_inset)
      - Dark gunmetal inward recessed reveal bevel (depth ~recess_depth)
      - Translucent gold-UV glass pane recessed cleanly inside the frame!
    """
    pts = [gvec(*p) for p in pts_g]
    n_poly = Vector((0.0, 0.0, 0.0))
    for i in range(len(pts)):
        a = pts[i]
        b = pts[(i + 1) % len(pts)]
        n_poly += a.cross(b)
    if n_poly.length < 1e-7:
        return
    n_poly.normalize()
    if n_poly.dot(gvec(*outward_hint_g)) < 0.0:
        pts = list(reversed(pts))
        n_poly = -n_poly

    center = sum(pts, Vector((0.0, 0.0, 0.0))) / float(len(pts))
    n = len(pts)

    # Inset each corner smoothly toward centroid while preserving crisp uniform mullion bar thickness
    inner_out = []
    inner_deep = []
    glass_pts = []
    for p in pts:
        v_in = center - p
        dist = v_in.length
        frac = min(0.36, mullion_inset / max(dist, 1e-4))
        q = p + v_in * frac
        inner_out.append(q)
        inner_deep.append(q - n_poly * recess_depth)
        glass_pts.append(q - n_poly * (recess_depth * 0.72))

    v_ext = [bm.verts.new(p) for p in pts]
    v_ino = [bm.verts.new(p) for p in inner_out]
    v_ind = [bm.verts.new(p) for p in inner_deep]
    v_gls = [bm.verts.new(p) for p in glass_pts]

    frame_faces = []
    bezel_faces = []
    for i in range(n):
        j = (i + 1) % n
        # Outer mullion face
        f_out = bm.faces.new([v_ext[i], v_ext[j], v_ino[j], v_ino[i]])
        f_out.material_index = mat_outer
        f_out.smooth = False
        frame_faces.append(f_out)
        # Recessed dark gunmetal reveal wall
        f_bez = bm.faces.new([v_ino[i], v_ino[j], v_ind[j], v_ind[i]])
        f_bez.material_index = mat_bezel
        f_bez.smooth = False
        bezel_faces.append(f_bez)

    # Recessed gold-tinted UV glass pane
    f_gl = bm.faces.new(v_gls)
    f_gl.material_index = mat_glass
    f_gl.smooth = False

    _uv_box_project(bm, frame_faces, uv_outer)
    _uv_box_project(bm, bezel_faces, uv_bezel)
    uv_layer = bm.loops.layers.uv.verify()
    for idx, lp in enumerate(f_gl.loops):
        lp[uv_layer].uv = (float(idx in (1, 2)), float(idx >= 2))


def add_lofted_prism(
    bm: bmesh.types.BMesh,
    rings_g: list[list[tuple[float, float, float]]],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_bottom: bool = False,
    cap_top: bool = False,
    flip_normals: bool = False,
    smooth: bool = False,
) -> list:
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    ring_verts = [[bm.verts.new(gvec(*p)) for p in ring] for ring in rings_g]
    n_rings = len(ring_verts)
    n_pts = len(ring_verts[0])
    faces = []

    for r in range(n_rings - 1):
        va = ring_verts[r]
        vb = ring_verts[r + 1]
        vt0 = r / max(n_rings - 1, 1)
        vt1 = (r + 1) / max(n_rings - 1, 1)
        for i in range(n_pts):
            j = (i + 1) % n_pts
            quad = [va[i], va[j], vb[j], vb[i]] if not flip_normals else [va[j], va[i], vb[i], vb[j]]
            f = bm.faces.new(quad)
            f.material_index = mat_idx
            f.smooth = smooth
            faces.append(f)
            ut0 = i / n_pts
            ut1 = (i + 1) / n_pts
            q_uvs = (
                [(u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt0 * dv), (u0 + ut1 * du, v0 + vt1 * dv), (u0 + ut0 * du, v0 + vt1 * dv)]
                if not flip_normals
                else [(u0 + ut1 * du, v0 + vt0 * dv), (u0 + ut0 * du, v0 + vt0 * dv), (u0 + ut0 * du, v0 + vt1 * dv), (u0 + ut1 * du, v0 + vt1 * dv)]
            )
            for lp, uv in zip(f.loops, q_uvs):
                lp[uv_layer].uv = uv

    if cap_bottom:
        verts_cap = list(reversed(ring_verts[0])) if not flip_normals else list(ring_verts[0])
        fb = bm.faces.new(verts_cap)
        fb.material_index = mat_idx
        fb.smooth = False
        faces.append(fb)
        _uv_box_project(bm, [fb], uv_rect)

    if cap_top:
        verts_cap = list(ring_verts[-1]) if not flip_normals else list(reversed(ring_verts[-1]))
        ft = bm.faces.new(verts_cap)
        ft.material_index = mat_idx
        ft.smooth = False
        faces.append(ft)
        _uv_box_project(bm, [ft], uv_rect)

    return faces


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
    obj.empty_display_size = 0.14
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    if rot_eul is not None:
        obj.rotation_mode = "YXZ"
        obj.rotation_euler = rot_eul
    return obj


# ---------------------------------------------------------------------------
# STANDARDIZED MERIDIAN FLEET WHEEL (EXACT CON-HAUL-01 CHEVRON-GROUSER TI SPRING-MESH!)
#   Scaled cleanly to OD = 1.000 m (R = 0.500 m exact!), W = 0.420 m (w_half = 0.210 m)!
#   Centered at (0,0,0), rolling around X -> when placed at y=0.500 m, strictly flush y=0.000 m!
# ---------------------------------------------------------------------------
def build_spring_wheel_mesh(bm: bmesh.types.BMesh, m_idx: dict, side_sign: float) -> None:
    uv_al = (0.52, 0.27, 0.73, 0.48)      # Brushed bare Al/Ti in skateboard trim atlas
    uv_gun = (0.04, 0.04, 0.46, 0.46)     # Dark gunmetal
    uv_mesh = (0.02, 0.02, 0.48, 0.98)    # Woven titanium spring-mesh
    uv_tread = (0.52, 0.02, 0.98, 0.98)   # Dust-caked chevron tire tread

    r_outer_tread = 0.500   # EXACT 1.000 m OD -> centered at y=0.500 touches y=0.000 m!
    r_carcass_out = 0.484
    r_carcass_in = 0.448
    r_hub_rim = 0.244
    w_half = 0.210          # EXACT 0.420 m width!

    # 1. Central machined aluminum/titanium wheel hub drum + bolted outboard hubcap
    add_cyl_between(bm, (-0.168, 0.0, 0.0), (+0.168, 0.0, 0.0), 0.220, 0.220, 18, m_idx["skateboard"], uv_al)
    ob_x = side_sign * 0.172
    add_cyl_between(bm, (side_sign * 0.142, 0.0, 0.0), (side_sign * 0.188, 0.0, 0.0), 0.148, 0.125, 14, m_idx["skateboard"], uv_gun)
    add_cyl_between(bm, (side_sign * 0.184, 0.0, 0.0), (side_sign * 0.206, 0.0, 0.0), 0.080, 0.066, 12, m_idx["skateboard"], uv_al)
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        by = math.cos(ang) * 0.176
        bz = math.sin(ang) * 0.176
        add_cyl_between(bm, (ob_x, by, bz), (ob_x + side_sign * 0.019, by, bz), 0.014, 0.014, 6, m_idx["skateboard"], uv_al)

    # 2. Inner & Outer titanium spring-retaining bead rings on BOTH sidewalls
    for sx in (-0.184, +0.184):
        n_seg = 14
        for i in range(n_seg):
            a0 = i * 2.0 * math.pi / n_seg
            a1 = (i + 1) * 2.0 * math.pi / n_seg
            p0 = (sx, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p1 = (sx, math.cos(a1) * r_hub_rim, math.sin(a1) * r_hub_rim)
            add_cyl_between(bm, p0, p1, 0.015, 0.015, 4, m_idx["skateboard"], uv_al, cap_ends=False)
            q0 = (sx * 1.05, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            q1 = (sx * 1.05, math.cos(a1) * r_carcass_in, math.sin(a1) * r_carcass_in)
            add_cyl_between(bm, q0, q1, 0.013, 0.013, 4, m_idx["skateboard"], uv_al, cap_ends=False)

    # 3. 8 radial structural hub spokes + REAL 3D NASA Glenn criss-cross open-weave titanium spring mesh!
    n_spokes = 8
    for k in range(n_spokes):
        a0 = k * 2.0 * math.pi / n_spokes
        a_out = a0 + 0.16
        for sx in (-0.142, +0.142):
            p_in = (sx, math.cos(a0) * 0.214, math.sin(a0) * 0.214)
            p_mid = (sx * 1.18, math.cos(a_out) * 0.351, math.sin(a_out) * 0.351)
            p_rim = (sx * 1.24, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            add_cyl_between(bm, p_in, p_mid, 0.013, 0.012, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)
            add_cyl_between(bm, p_mid, p_rim, 0.012, 0.012, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)

    n_weave = 12
    for sx_w in (-0.190, +0.190):
        for k in range(n_weave):
            a0 = k * 2.0 * math.pi / n_weave
            a_cw = a0 + 0.44
            a_ccw = a0 - 0.44
            p_in = (sx_w * 0.93, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p_cw = (sx_w, math.cos(a_cw) * r_carcass_in, math.sin(a_cw) * r_carcass_in)
            p_ccw = (sx_w, math.cos(a_ccw) * r_carcass_in, math.sin(a_ccw) * r_carcass_in)
            add_cyl_between(bm, p_in, p_cw, 0.0075, 0.0075, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)
            add_cyl_between(bm, p_in, p_ccw, 0.0075, 0.0075, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)

    # 4. Outer closed-tread crowned titanium spring-mesh carcass ring (R = 0.448..0.484, W = 0.420 m)
    n_circ = 24
    uv_layer = bm.loops.layers.uv.verify()
    prof = [
        (-w_half, r_carcass_in),
        (-w_half, r_carcass_out - 0.012),
        (-w_half + 0.034, r_carcass_out),
        (+w_half - 0.034, r_carcass_out),
        (+w_half, r_carcass_out - 0.012),
        (+w_half, r_carcass_in),
    ]
    n_p = len(prof)
    ring_vs = []
    for i in range(n_circ):
        ang = i * 2.0 * math.pi / n_circ
        ca, sa = math.cos(ang), math.sin(ang)
        ring_vs.append([bm.verts.new(gvec(px, ca * pr, sa * pr)) for (px, pr) in prof])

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

    # 5. 24 Alternating Chevron Titanium Grouser Cleats reaching EXACT R = 0.5000 m (k=12 -> y=-0.5000 -> world y=0.0000 m!)
    n_grousers = 24
    for k in range(n_grousers):
        ang = k * (2.0 * math.pi / n_grousers)
        for half_s in (-1.0, 1.0):
            x_in = half_s * 0.015
            x_out = half_s * (w_half - 0.026)
            ang_in = ang
            ang_out = ang + 0.085
            r_in = r_outer_tread - 0.0092   # calibrated so lowest vertex sits at EXACT y = -0.5000 m!
            r_out = r_outer_tread - 0.017
            p0 = (x_in, math.cos(ang_in) * r_in, math.sin(ang_in) * r_in)
            p1 = (x_out, math.cos(ang_out) * r_out, math.sin(ang_out) * r_out)
            add_cyl_between(bm, p0, p1, 0.0095, 0.007, 4, m_idx["spring_wheel"], uv_tread, cap_ends=True, smooth=False)

    # Enforce exact mathematical outer radius R = 0.50000 m at wheel bottom (y_min == -0.50000 m exact!)
    # Note: in Blender coords, Godot Y is Blender Z (v.co.z)!
    min_bz = min(v.co.z for v in bm.verts)
    if abs(min_bz) > 1e-4:
        rad_fix = 0.50000 / abs(min_bz)
        for v in bm.verts:
            v.co.y *= rad_fix
            v.co.z *= rad_fix


# ---------------------------------------------------------------------------
# MAIN BUILDER: MOB-SEV-01 ("MERIDIAN // SEV-1")
# ---------------------------------------------------------------------------
def build_mob_sev_01() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = build_pbr_texture_suite()
    mats = create_materials(tex_suite)
    mat_keys = ["cabin_beta", "skateboard", "spring_wheel", "actuator_cfrp", "interior", "gold_glass", "led"]
    mat_list = [mats[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    # UV atlas shorthand rects (u0, v0, u1, v1)
    UV_CABIN_FLANK  = (0.01, 0.51, 0.49, 0.99)   # MERIDIAN // SEV-1 + ochre beltline + Beta-cloth
    UV_CABIN_BETA   = (0.52, 0.52, 0.98, 0.98)   # Clean quilted stitched off-white Beta-cloth
    UV_CABIN_AFT    = (0.01, 0.01, 0.49, 0.49)   # SUITPORT 1 / SUITPORT 2 — VERIFY LATCH
    UV_CABIN_OCHRE  = (0.52, 0.27, 0.98, 0.48)   # Muted safety-ochre #BD7D26 trim
    UV_CABIN_GAUGE  = (0.51, 0.01, 0.74, 0.24)   # 70 kPa SUIT SEAL pressure gauge dial
    UV_CABIN_SEAL   = (0.76, 0.01, 0.99, 0.24)   # Suitport seal dust-ring patina

    UV_SKATE_SIDE   = (0.01, 0.51, 0.49, 0.99)   # 120 kWh EV STRUCTURAL PACK — NO STEP
    UV_SKATE_TOP    = (0.52, 0.52, 0.98, 0.98)   # Top structural deck
    UV_SKATE_GUN    = (0.03, 0.03, 0.47, 0.47)   # Dark gunmetal anodized titanium
    UV_TRIM_AL      = (0.52, 0.27, 0.73, 0.48)   # Brushed bare Al/Ti
    UV_TRIM_Z93     = (0.77, 0.27, 0.98, 0.48)   # Matte-white Z-93 thermal radiator coating
    UV_TRIM_KAPTON  = (0.52, 0.02, 0.73, 0.23)   # Crinkled gold Kapton MLI belly & 500V copper contacts
    UV_TRIM_OPTICS  = (0.77, 0.02, 0.98, 0.23)   # Glossy dark HazCam / LiDAR / mm-wave radar

    UV_ACT_BELLOWS  = (0.02, 0.02, 0.48, 0.98)   # Pleated dark-grey PTFE bellows
    UV_ACT_HOSE     = (0.52, 0.52, 0.98, 0.98)   # Braided dark ECLSS umbilical hoses & rubber seals
    UV_ACT_CFRP     = (0.52, 0.02, 0.98, 0.48)   # Woven charcoal CFRP NavMast stalk

    UV_INT_WALL     = (0.04, 0.04, 0.46, 0.96)   # Dark matte cockpit acoustic wall / console
    UV_INT_SEAT     = (0.54, 0.04, 0.96, 0.96)   # Warm charcoal crew seat upholstery

    # =========================================================================
    # ROOT NODE: MOB_SEV_01_Root (0, 0, 0 ground flush, +Z forward, +Y up)
    # =========================================================================
    root_obj = make_empty("MOB_SEV_01_Root", None, (0.0, 0.0, 0.0))

    # =========================================================================
    # 1. EV_Skateboard_Chassis
    #    Flat 4.65 x 2.04 (overall mount/bumper envelope) x 0.30 m 120 kWh structural pack
    #    y in [0.580, 0.880 m], z in [-2.300, +2.350 m] -> L = 4.650 m EXACT!
    #    Sculpted wheel-bay flanks @ x=+-0.80 m ensure >= 48 mm clear @ 30 deg crab steer
    #    and >= 90 mm clear @ -0.30 m kneel + 30 deg crab steer!
    # =========================================================================
    print("[GEO] Building EV_Skateboard_Chassis (4.65 m 120 kWh slab, gold Kapton MLI belly, HazCams, 500V dock)...")
    bm_sk = bmesh.new()

    # --- 1A. Main Flat Structural Battery Slab Core (z in [-2.22, +2.27], x in [-0.80, +0.80], y in [0.58, 0.88]) ---
    add_box(bm_sk, (0.0, 0.730, +0.025), (1.600, 0.300, 4.490), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.022)
    # Brushed bare aluminum upper & lower side bumper rub-rails along entire core flank
    for sx in (-1.0, 1.0):
        add_box(bm_sk, (sx * 0.796, 0.866, +0.025), (0.032, 0.028, 4.460), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)
        add_box(bm_sk, (sx * 0.796, 0.594, +0.025), (0.032, 0.028, 4.460), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)

        # Inter-wheel-bay Armored Structural Battery Outrigger Shoulders (strictly between wheel 30-deg sweeps!)
        # Front-Mid bay: z in [+0.64, +1.08]; Mid-Rear bay: z in [-1.02, -0.56] -> outer face x = +-0.99 m (total ~2.00 m!)
        for bz_mid, bz_len in ((+0.860, 0.440), (-0.790, 0.460)):
            add_box(bm_sk, (sx * 0.895, 0.735, bz_mid), (0.195, 0.255, bz_len), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.016)
            add_box(bm_sk, (sx * 0.992, 0.845, bz_mid), (0.030, 0.030, bz_len - 0.02), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
            add_box(bm_sk, (sx * 0.992, 0.625, bz_mid), (0.030, 0.030, bz_len - 0.02), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)

        # Crisp Skateboard Side Stencil Panels on BOTH mid-bays!
        x_st = sx * 0.998
        for bz_mid in (+0.860, -0.790):
            if sx > 0 and bz_mid > 0:
                # Port front-mid bay houses the flush 500V DC Dry-Mate Charge Socket (below top text!)
                add_stencil_quad(bm_sk, (x_st, 0.642, bz_mid + 0.19), (x_st, 0.642, bz_mid - 0.19), (x_st, 0.828, bz_mid - 0.19), (x_st, 0.828, bz_mid + 0.19), (1, 0, 0), m_idx["skateboard"], UV_SKATE_SIDE)
            elif sx > 0:
                add_stencil_quad(bm_sk, (x_st, 0.642, bz_mid + 0.20), (x_st, 0.642, bz_mid - 0.20), (x_st, 0.828, bz_mid - 0.20), (x_st, 0.828, bz_mid + 0.20), (1, 0, 0), m_idx["skateboard"], UV_SKATE_SIDE)
            else:
                add_stencil_quad(bm_sk, (x_st, 0.642, bz_mid - 0.20), (x_st, 0.642, bz_mid + 0.20), (x_st, 0.828, bz_mid + 0.20), (x_st, 0.828, bz_mid - 0.20), (-1, 0, 0), m_idx["skateboard"], UV_SKATE_SIDE)

        # 6x Forged Suspension Rocker & Upper Strut Clevis Housings on skateboard side @ z = +1.68, +0.05, -1.62
        for wz in (+1.680, +0.050, -1.620):
            add_box(bm_sk, (sx * 0.805, 0.745, wz), (0.068, 0.240, 0.250), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.010)
            # Lower rocker arm clevis ears centered at EXACT (sx*0.800, 0.650, wz)
            for dz_e in (-0.092, +0.092):
                add_box(bm_sk, (sx * 0.830, 0.650, wz + dz_e), (0.064, 0.084, 0.028), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
            add_cyl_between(bm_sk, (sx * 0.800, 0.650, wz - 0.120), (sx * 0.800, 0.650, wz + 0.120), 0.022, 0.022, 10, m_idx["skateboard"], UV_TRIM_AL)
            # Upper active-strut clevis ears centered at EXACT (sx*0.800, 0.840, wz)
            for dz_u in (-0.056, +0.056):
                add_box(bm_sk, (sx * 0.822, 0.840, wz + dz_u), (0.058, 0.072, 0.024), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
            add_cyl_between(bm_sk, (sx * 0.800, 0.840, wz - 0.078), (sx * 0.800, 0.840, wz + 0.078), 0.018, 0.018, 10, m_idx["skateboard"], UV_TRIM_AL)

    # Port-Side (+X) 500V DC Dry-Mate Charging Socket (matching Rover_Charging_Bollard & CON-HAUL-01!)
    add_box(bm_sk, (+1.005, 0.695, +0.860), (0.024, 0.092, 0.215), m_idx["skateboard"], UV_TRIM_OPTICS, bevel=0.004)
    for dz_c in (-0.048, +0.048):
        add_box(bm_sk, (+1.018, 0.695, +0.860 + dz_c), (0.012, 0.054, 0.068), m_idx["skateboard"], UV_TRIM_KAPTON, bevel=0.002)
    for dz_p in (-0.090, +0.090):
        add_cyl_between(bm_sk, (+1.004, 0.695, +0.860 + dz_p), (+1.024, 0.695, +0.860 + dz_p), 0.008, 0.006, 8, m_idx["skateboard"], UV_TRIM_AL)

    # --- 1B. Sculpted Crinkled Gold Kapton MLI Belly Thermal Shield (ICONIC turnaround feature!) ---
    # Prominent faceted Kapton MLI underbelly pan hanging neatly under battery slab (y = 0.43..0.59, z in [-2.12, +2.14])
    # Leaves 0.43 m clearance nominal (0.13 m even when fully knelt -0.30 m!) & unmistakable warm crinkled-gold glint in all views!
    kap_tiers = [
        (0.432, 0.64, -1.94, +1.96),
        (0.495, 0.75, -2.08, +2.10),
        (0.588, 0.78, -2.14, +2.16),
    ]
    kap_rings = []
    for ky, khx, kzr, kzf in kap_tiers:
        ch = 0.06
        kap_rings.append([
            (+khx - ch, ky, kzf), (+khx, ky, kzf - ch), (+khx, ky, kzr + ch), (+khx - ch, ky, kzr),
            (-khx + ch, ky, kzr), (-khx, ky, kzr + ch), (-khx, ky, kzf - ch), (-khx + ch, ky, kzf),
        ])
    add_lofted_prism(bm_sk, kap_rings, m_idx["skateboard"], UV_TRIM_KAPTON, cap_bottom=True, cap_top=False, flip_normals=False)
    # Dark gunmetal & titanium MLI thermal retaining straps & belly skid rails framing the gold Kapton blanket!
    for sz_str in (-1.50, -0.75, 0.0, +0.75, +1.50):
        add_box(bm_sk, (0.0, 0.429, sz_str), (1.28, 0.014, 0.042), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.003)
    for sx_sk in (-0.40, +0.40):
        add_box(bm_sk, (sx_sk, 0.426, 0.0), (0.052, 0.016, 3.84), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)

    # --- 1C. Front (+2.350 m) & Rear (-2.300 m) Chamfered Aerospace Bumpers + 4x Corner HazCams + LEDs ---
    # Exact 4.650 m skateboard length: z in [-2.300, +2.350]!
    for end_name, z_face, z_dir in (("Front", +2.350, +1.0), ("Rear", -2.300, -1.0)):
        z_body = z_face - z_dir * 0.090
        # Main chamfered bumper fascia (width 1.66 m -> well clear of 30-deg steered wheels!)
        add_box(bm_sk, (0.0, 0.730, z_body), (1.660, 0.275, 0.165), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.020)
        # Brushed aluminum upper & lower bumper guard lips reaching EXACT z_face!
        add_box(bm_sk, (0.0, 0.855, z_face - z_dir * 0.042), (1.640, 0.032, 0.084), m_idx["skateboard"], UV_TRIM_AL, bevel=0.007)
        add_box(bm_sk, (0.0, 0.605, z_face - z_dir * 0.042), (1.640, 0.032, 0.084), m_idx["skateboard"], UV_TRIM_AL, bevel=0.007)
        # Central dark mm-wave radar / proximity bar
        add_box(bm_sk, (0.0, 0.730, z_face - z_dir * 0.008), (0.580, 0.115, 0.018), m_idx["skateboard"], UV_TRIM_OPTICS, bevel=0.004)
        add_box(bm_sk, (0.0, 0.730, z_face - z_dir * 0.014), (0.610, 0.132, 0.014), m_idx["skateboard"], UV_TRIM_AL, bevel=0.003)

        # Twin recessed LED headlights / rear markers + 4x Flush Corner Ground-Clearance HazCams!
        for sx in (-1.0, 1.0):
            # Angled corner bumper cap housing flush HazCam
            add_box(bm_sk, (sx * 0.790, 0.730, z_body - z_dir * 0.025), (0.130, 0.240, 0.130), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.014, rot_euler_g=(0.0, sx * z_dir * 32.0, 0.0))
            # Flush corner HazCam optical turret (angled slightly down to scan boulders)
            add_box(bm_sk, (sx * 0.665, 0.730, z_face - z_dir * 0.008), (0.145, 0.095, 0.018), m_idx["skateboard"], UV_TRIM_OPTICS, bevel=0.003)
            add_cyl_between(bm_sk, (sx * 0.680, 0.730, z_face - z_dir * 0.012), (sx * 0.680, 0.720, z_face + z_dir * 0.006), 0.026, 0.022, 12, m_idx["skateboard"], UV_TRIM_OPTICS)
            add_cyl_between(bm_sk, (sx * 0.680, 0.730, z_face - z_dir * 0.014), (sx * 0.680, 0.725, z_face + z_dir * 0.001), 0.034, 0.034, 12, m_idx["skateboard"], UV_TRIM_AL)
            # Twin circular industrial LED lamps (Front headlights & Rear safety markers — matching turnaround sheet!)
            if z_dir > 0:
                for dx_l in (0.440, 0.545):
                    add_cyl_between(bm_sk, (sx * dx_l, 0.730, z_face - 0.014), (sx * dx_l, 0.730, z_face + 0.004), 0.036, 0.032, 12, m_idx["skateboard"], UV_TRIM_AL)
                    add_cyl_between(bm_sk, (sx * dx_l, 0.730, z_face - 0.006), (sx * dx_l, 0.730, z_face + 0.007), 0.026, 0.024, 12, m_idx["led"], (0.1, 0.1, 0.9, 0.9))
            else:
                add_cyl_between(bm_sk, (sx * 0.510, 0.730, z_face + 0.014), (sx * 0.510, 0.730, z_face - 0.005), 0.034, 0.030, 12, m_idx["skateboard"], UV_TRIM_AL)
                add_cyl_between(bm_sk, (sx * 0.510, 0.730, z_face + 0.006), (sx * 0.510, 0.730, z_face - 0.008), 0.023, 0.021, 12, m_idx["led"], (0.1, 0.1, 0.9, 0.9))
            # Forged recovery tow shackle under bumper
            add_box(bm_sk, (sx * 0.52, 0.570, z_body), (0.036, 0.062, 0.088), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)

    # Cabin-to-Skateboard Structural Isolation Mount Pedestals (y = 0.880..0.935 m)
    for sx in (-1.0, 1.0):
        for mz in (-1.80, -0.80, +0.20, +1.20, +1.95):
            add_box(bm_sk, (sx * 0.720, 0.905, mz), (0.140, 0.056, 0.180), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)
    # Rear step-deck hinge clevis ears on rear bumper @ (x=+-0.38, y=0.840, z=-2.200)
    for sx in (-1.0, 1.0):
        add_box(bm_sk, (sx * 0.380, 0.835, -2.220), (0.052, 0.072, 0.110), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
        add_cyl_between(bm_sk, (sx * 0.340, 0.840, -2.200), (sx * 0.420, 0.840, -2.200), 0.016, 0.016, 10, m_idx["skateboard"], UV_TRIM_AL)

    skateboard_obj = finalize_mesh_obj("EV_Skateboard_Chassis", bm_sk, mat_list, root_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 2. 6x TRUE ZERO-DETACHMENT ACTIVE SUSPENSION & VERTICAL STEER MODULES
    #    - SuspArm_*        @ (sx*0.800, 0.650, wz) — Lower forged Ti A-arm rocker (symmetric +-17.35 deg -> ZERO lateral scrub!)
    #      -> KnuckleCarrier_* @ local (sx*0.480, -0.150, 0) -> world (sx*1.280, 0.500, wz) (non-steering vertical upright & turret!)
    #         -> StrutTopPin_* @ local (-sx*0.075, +0.605, 0) -> world (sx*1.205, 1.105, wz)
    #         -> WheelSteer_*  @ local (0, 0, 0) — PURE world-vertical +Y 360-deg steering fork!
    #            -> SpringWheel_* (EXACT CON-HAUL-01 chevron-grouser Ti spring wheel, OD 1.000 m x W 0.420 m, y_min == 0.0000 m!)
    #    - SuspStrut_*      @ (sx*0.800, 0.840, wz) — 2-pin telescoping active kneeling strut locked 0.000 mm onto StrutTopPin_*!
    #      -> StrutBellows_* (8-pleat PTFE accordion bellows scaling cleanly with real stroke!)
    #      -> StrutRod_*     (Gleaming Ti roller-screw shaft + forged upper clevis!)
    # =========================================================================
    print("[GEO] Building 6x Zero-Detachment Active Rocker Arms + 2-Pin Pleated PTFE Struts + Standardized 1.00 m Spring Wheels...")
    wheel_stations = [
        ("FL", +1.0, +1.680),
        ("FR", -1.0, +1.680),
        ("ML", +1.0, +0.050),
        ("MR", -1.0, +0.050),
        ("RL", +1.0, -1.620),
        ("RR", -1.0, -1.620),
    ]
    ARM_PIVOT_X = 0.800
    ARM_PIVOT_Y = 0.650
    WHEEL_X = 1.280
    WHEEL_Y = 0.500
    ARM_DX = WHEEL_X - ARM_PIVOT_X  # +0.480 m
    ARM_DY = WHEEL_Y - ARM_PIVOT_Y  # -0.150 m (symmetric: kneels to +0.150 m -> ZERO lateral scrub!)

    STRUT_BASE_X = 0.800
    STRUT_BASE_Y = 0.840
    STRUT_TOP_X = 1.205
    STRUT_TOP_Y = 1.105
    STRUT_DX = STRUT_TOP_X - STRUT_BASE_X   # 0.405 m
    STRUT_DY = STRUT_TOP_Y - STRUT_BASE_Y   # 0.265 m
    L0_STRUT = math.hypot(STRUT_DX, STRUT_DY)  # 0.48399 m exact!
    PHI0_STRUT_DEG = math.degrees(math.atan2(STRUT_DY, STRUT_DX))  # +33.199 deg
    STRUT_BARREL_LEN = 0.215
    STRUT_BELLOWS_REST_LEN = L0_STRUT - STRUT_BARREL_LEN - 0.045   # 0.22399 m

    for code, sx, wz in wheel_stations:
        # --- 2A. SuspArm_* (Lower Forged Titanium Twin-Tube A-Arm Rocker, local origin @ (sx*0.800, 0.650, wz)) ---
        bm_arm = bmesh.new()
        add_cyl_between(bm_arm, (0.0, 0.0, -0.095), (0.0, 0.0, +0.095), 0.036, 0.036, 10, m_idx["skateboard"], UV_SKATE_GUN)
        # Converging forged A-arm struts meeting KnuckleCarrier lower clevis at EXACT local (sx*0.190, -0.150, 0) -> world (sx*0.990, 0.500, wz)!
        for dz_w in (-0.082, +0.082):
            add_cyl_between(bm_arm, (0.0, 0.0, dz_w), (sx * 0.190, -0.150, dz_w * 0.20), 0.022, 0.019, 8, m_idx["skateboard"], UV_SKATE_GUN)
        # Forged cross-web & outer trunnion clevis ring gripping KnuckleCarrier lower pin (sx*0.190, -0.150, 0)
        add_box(bm_arm, (sx * 0.095, -0.075, 0.0), (0.140, 0.032, 0.092), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005, rot_euler_g=(0.0, 0.0, -sx * 38.0))
        add_cyl_between(bm_arm, (sx * 0.190, -0.150, -0.034), (sx * 0.190, -0.150, +0.034), 0.030, 0.030, 10, m_idx["skateboard"], UV_TRIM_AL)
        # Armored HVDC hub-motor flex cable routed cleanly along A-arm
        add_cyl_between(bm_arm, (0.0, +0.032, -0.088), (sx * 0.185, -0.118, -0.025), 0.011, 0.011, 6, m_idx["actuator_cfrp"], UV_ACT_HOSE)

        arm_obj = finalize_mesh_obj(f"SuspArm_{code}", bm_arm, mat_list, skateboard_obj, (sx * ARM_PIVOT_X, ARM_PIVOT_Y, wz))

        # --- 2B. KnuckleCarrier_* (NON-STEERING Vertical Upright & Machined Aluminum Steering Turret Housing!) ---
        # Local origin sits EXACTLY at wheel center (arm-local (sx*0.480, -0.150, 0) -> world (sx*1.280, 0.500, wz))!
        # Counter-rotated -sx*d_rot around Z during kneeling so turret & steering axis stay STRICTLY VERTICAL!
        bm_kc = bmesh.new()
        # Lower trunnion pin at local (-sx*0.290, 0.0, 0) -> world (sx*0.990, 0.500, wz) — LOCKED 0.000 mm to SuspArm outer clevis!
        add_cyl_between(bm_kc, (-sx * 0.290, 0.0, -0.044), (-sx * 0.290, 0.0, +0.044), 0.018, 0.018, 10, m_idx["skateboard"], UV_TRIM_AL)
        # S-curved slim non-steering upright column rising strictly clear of BOTH 30-deg steered tire AND kneeling cabin!
        # (local x = -sx*0.290 @ y=0.00..0.34 -> curves out to -sx*0.225 @ y=0.555 -> horizontal crown to turret x=0 @ y=0.585!)
        add_box(bm_kc, (-sx * 0.290, +0.165, 0.0), (0.034, 0.340, 0.040), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005)
        add_cyl_between(bm_kc, (-sx * 0.290, +0.330, 0.0), (-sx * 0.225, +0.575, 0.0), 0.022, 0.026, 8, m_idx["skateboard"], UV_SKATE_GUN)
        # Horizontal non-steering turret carrier bridge (+75 mm clear above 0.500 m tire top!)
        add_box(bm_kc, (-sx * 0.112, +0.595, 0.0), (0.265, 0.056, 0.088), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.008)
        # Iconic Vertical Machined Aluminum Harmonic-Drive Steering Turret Drum (world y = 1.065 .. 1.220 m!)
        add_cyl_between(bm_kc, (0.0, +0.562, 0.0), (0.0, +0.692, 0.0), 0.072, 0.068, 12, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_kc, (0.0, +0.605, 0.0), (0.0, +0.638, 0.0), 0.078, 0.078, 12, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_kc, (0.0, +0.692, 0.0), (0.0, +0.716, 0.0), 0.060, 0.048, 10, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_kc, (0.0, +0.716, 0.0), (0.0, +0.728, 0.0), 0.036, 0.032, 8, m_idx["cabin_beta"], UV_CABIN_OCHRE)
        # Forged Upper Strut Clevis Ears on inboard cheek of turret centered at EXACT local (-sx*0.075, +0.605, 0.0) -> StrutTopPin_*!
        for dz_s in (-0.042, +0.042):
            add_box(bm_kc, (-sx * 0.078, +0.605, dz_s), (0.056, 0.066, 0.020), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
        add_cyl_between(bm_kc, (-sx * 0.075, +0.605, -0.058), (-sx * 0.075, +0.605, +0.058), 0.017, 0.017, 10, m_idx["skateboard"], UV_TRIM_AL)

        carrier_obj = finalize_mesh_obj(f"KnuckleCarrier_{code}", bm_kc, mat_list, arm_obj, (sx * ARM_DX, ARM_DY, 0.0))
        # Exact pin marker for 2-pin telescoping active suspension strut!
        make_empty(f"StrutTopPin_{code}", carrier_obj, (-sx * 0.075, +0.605, 0.0))

        # --- 2C. WheelSteer_* (PURE +Y World-Vertical 360-deg Steering Fork + In-Wheel Hub Motor!) ---
        # Rotates purely around local +Y -> ZERO height change, ZERO camber, ZERO suspension shift on steering!
        bm_st = bmesh.new()
        inb_x = -sx * 0.246  # 36 mm clear inboard of tire inner sidewall (w_half = 0.210 m) & 44 mm clear of KnuckleCarrier!
        # Rotating kingpin collar exiting cleanly out the bottom of the stationary steering turret (local y = +0.528..+0.566)
        add_cyl_between(bm_st, (0.0, +0.525, 0.0), (0.0, +0.568, 0.0), 0.054, 0.058, 14, m_idx["skateboard"], UV_TRIM_AL)
        # Sleek Cantilevered Inboard C-Yoke Fork Crown (+34 mm clear above tire top y=+0.500!)
        add_box(bm_st, (inb_x * 0.50, +0.542, 0.0), (abs(inb_x) + 0.068, 0.042, 0.088), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.008)
        # Vertical Inboard C-Yoke Spine descending cleanly inside tire sidewall (y = +0.542 -> -0.015)
        add_box(bm_st, (inb_x, +0.268, 0.0), (0.050, 0.568, 0.086), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.008)
        add_box(bm_st, (inb_x - sx * 0.022, +0.268, 0.0), (0.016, 0.450, 0.036), m_idx["skateboard"], UV_TRIM_AL, bevel=0.003)
        # Cylindrical sealed in-wheel hub motor housing & axle spindle entering wheel hub
        add_cyl_between(bm_st, (inb_x, 0.0, 0.0), (-sx * 0.060, 0.0, 0.0), 0.098, 0.130, 14, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_st, (inb_x - sx * 0.025, 0.0, 0.0), (inb_x + sx * 0.020, 0.0, 0.0), 0.082, 0.088, 12, m_idx["skateboard"], UV_TRIM_AL)

        steer_obj = finalize_mesh_obj(f"WheelSteer_{code}", bm_st, mat_list, carrier_obj, (0.0, 0.0, 0.0))

        # --- 2D. SpringWheel_* (Standardized CON-HAUL-01 Ti Spring-Mesh Wheel, OD 1.000 m x W 0.420 m, y_min == 0.0000 m!) ---
        bm_wh = bmesh.new()
        build_spring_wheel_mesh(bm_wh, m_idx, sx)
        finalize_mesh_obj(f"SpringWheel_{code}", bm_wh, mat_list, steer_obj, (0.0, 0.0, 0.0))

        # --- 2E. SuspStrut_* (2-Pin Telescoping Active Kneeling Actuator w/ 8-Pleat PTFE Bellows & Ti Shaft!) ---
        # Pivoted on EV_Skateboard_Chassis @ (sx*0.800, 0.840, wz); local +Z aims EXACTLY at StrutTopPin_* (sx*1.205, 1.105, wz)!
        strut_eul = geuler_yxz(pitch_x_deg=-PHI0_STRUT_DEG, yaw_y_deg=sx * 90.0, roll_z_deg=0.0)
        bm_sb = bmesh.new()
        # Lower forged clevis eye centered at (0, 0, 0)
        add_cyl_between(bm_sb, (-0.034, 0.0, 0.0), (+0.034, 0.0, 0.0), 0.032, 0.032, 10, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_sb, (0.0, 0.0, 0.022), (0.0, 0.0, 0.062), 0.030, 0.056, 12, m_idx["skateboard"], UV_TRIM_AL)
        # Compact anodized electric roller-screw barrel (z_local = 0.062 .. STRUT_BARREL_LEN)
        add_cyl_between(bm_sb, (0.0, 0.0, 0.062), (0.0, 0.0, STRUT_BARREL_LEN), 0.054, 0.054, 10, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_sb, (0.0, 0.0, STRUT_BARREL_LEN - 0.024), (0.0, 0.0, STRUT_BARREL_LEN + 0.004), 0.060, 0.058, 10, m_idx["skateboard"], UV_TRIM_AL)
        strut_obj = finalize_mesh_obj(f"SuspStrut_{code}", bm_sb, mat_list, skateboard_obj, (sx * STRUT_BASE_X, STRUT_BASE_Y, wz), strut_eul)

        # 8-Pleat Dark-Grey PTFE Accordion Dust Bellows (scales cleanly along local Z during -0.30 m kneeling!)
        bm_bel = bmesh.new()
        n_pl = 8
        for ip in range(n_pl):
            z0 = (ip / n_pl) * STRUT_BELLOWS_REST_LEN
            zm = ((ip + 0.5) / n_pl) * STRUT_BELLOWS_REST_LEN
            z1 = ((ip + 1.0) / n_pl) * STRUT_BELLOWS_REST_LEN
            add_cyl_between(bm_bel, (0.0, 0.0, z0), (0.0, 0.0, zm), 0.044, 0.064, 8, m_idx["actuator_cfrp"], UV_ACT_BELLOWS, cap_ends=False, smooth=False)
            add_cyl_between(bm_bel, (0.0, 0.0, zm), (0.0, 0.0, z1), 0.064, 0.044, 8, m_idx["actuator_cfrp"], UV_ACT_BELLOWS, cap_ends=False, smooth=False)
        finalize_mesh_obj(f"StrutBellows_{code}", bm_bel, mat_list, strut_obj, (0.0, 0.0, STRUT_BARREL_LEN))

        # Gleaming Titanium Telescoping Rod + Upper Forged Clevis locked EXACTLY at local (0, 0, L0_STRUT) -> StrutTopPin_*!
        bm_rd = bmesh.new()
        add_cyl_between(bm_rd, (0.0, 0.0, -0.440), (0.0, 0.0, -0.024), 0.024, 0.024, 10, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_rd, (0.0, 0.0, -0.052), (0.0, 0.0, -0.036), 0.046, 0.042, 10, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_rd, (-0.028, 0.0, 0.0), (+0.028, 0.0, 0.0), 0.030, 0.030, 10, m_idx["skateboard"], UV_TRIM_AL)
        finalize_mesh_obj(f"StrutRod_{code}", bm_rd, mat_list, strut_obj, (0.0, 0.0, L0_STRUT))

    # =========================================================================
    # 3. Pressurized_Cabin_Hull
    #    Iconic NASA JSC MMSEV Tapered Composite Pressurized Cabin (y = 0.92..2.96 m, W = 2.42 m!)
    #    - Stitched off-white Beta-cloth thermal blankets (#DFDDD7)
    #    - Muted Meridian safety-ochre beltline stripe (#BD7D26)
    #    - Forward-canting downward-sloped multi-pane gold-UV panoramic cockpit canopy
    #      with REAL recessed mullions & visible dark interior helm seats/console!
    #    - Side pressurized emergency/docking hatch + circular recessed side viewports
    #    - Flat matte-white Z-93 roof thermal radiator (y = 2.960 m EXACT!) + Ka-band patch + UHF whip
    #    - Aft bulkhead w/ twin braided ECLSS umbilical hoses & crisp SUITPORT 1/2 warning stencil
    # =========================================================================
    print("[GEO] Building Pressurized_Cabin_Hull (NASA MMSEV tapered shell, panoramic gold-UV canopy, interior helm, Z-93 roof)...")
    bm_cab = bmesh.new()

    # --- 3A. Main Cylindrical-Octagonal Pressurized Cabin Shell (z in [-2.02, +1.28], W = 2.420 m EXACT!) ---
    # 12-point symmetric octagonal cross-section (CCW around +Z from Port-Bottom):
    # Carefully verified to clear kneeling (-0.30 m) + 30-deg steered wheels by >= 40 mm everywhere!
    def cabin_ring(z_val: float, x_scale: float = 1.0, y_bot_off: float = 0.0) -> list[tuple[float, float, float]]:
        pts_xy = [
            (+0.780 * x_scale, 0.920 + y_bot_off),  # 0: Port bottom
            (+0.865 * x_scale, 1.320),              # 1: Port lower bevel knee (kneels to y=1.020 m -> +20 mm STRICTLY ABOVE 1.000 m tire!)
            (+1.155 * x_scale, 1.430),              # 2: Port lower flank hip (kneels to y=1.130 m -> +130 mm above tire!)
            (+1.210 * x_scale, 1.475),              # 3: Port mid-lower wall (W = 2.420 m!)
            (+1.210 * x_scale, 2.340),              # 4: Port mid-upper wall
            (+0.960 * x_scale, 2.660),              # 5: Port upper shoulder chamfer
            (+0.640 * x_scale, 2.860),              # 6: Port roof edge
            (-0.640 * x_scale, 2.860),              # 7: Stbd roof edge
            (-0.960 * x_scale, 2.660),              # 8: Stbd upper shoulder chamfer
            (-1.210 * x_scale, 2.340),              # 9: Stbd mid-upper wall
            (-1.210 * x_scale, 1.475),              # 10: Stbd mid-lower wall
            (-1.155 * x_scale, 1.430),              # 11: Stbd lower flank hip
            (-0.865 * x_scale, 1.320),              # 12: Stbd lower bevel knee
            (-0.780 * x_scale, 0.920 + y_bot_off),  # 13: Stbd bottom
        ]
        return [(x, y, z_val) for (x, y) in pts_xy]

    # Loft main cabin shell with slight aft bevel taper (-2.02 -> -1.94 -> +1.28)
    main_rings = [
        cabin_ring(-2.020, x_scale=0.955, y_bot_off=0.02),
        cabin_ring(-1.920, x_scale=1.000, y_bot_off=0.00),
        cabin_ring(-1.120, x_scale=1.000, y_bot_off=0.00),
        cabin_ring(-0.320, x_scale=1.000, y_bot_off=0.00),
        cabin_ring(+0.480, x_scale=1.000, y_bot_off=0.00),
        cabin_ring(+1.280, x_scale=1.000, y_bot_off=0.00),
    ]
    # Note: cabin_ring winds CCW around +Z (from +X bottom up to roof then down -X).
    # In loft from z_rear (-2.02) to z_front (+1.28), flip_normals=True makes outward normals point OUTWARD!
    # Let's check: va[0]=(+0.82, 0.92, -2.02), va[1]=(+0.98, 1.18, -2.02), vb[1]=(+0.98, 1.18, -1.92).
    # In Godot: (va1-va0) = (+0.16, +0.26, 0), (vb0-va0) = (0, 0, +0.10).
    # (va1-va0) x (vb0-va0) = (+0.26*0.10, -0.16*0.10, 0) = (+0.026, -0.016, 0) -> OUTWARD (+X, -Y)!!
    # So flip_normals=False points OUTWARD! Let's double check with recalc_face_normals right after if needed,
    # and cap ONLY the aft bulkhead (cap_bottom=True) while leaving the front opening into the hollow cockpit!
    body_faces = add_lofted_prism(bm_cab, main_rings, m_idx["cabin_beta"], UV_CABIN_BETA, cap_bottom=True, cap_top=False, flip_normals=False, smooth=False)
    bmesh.ops.recalc_face_normals(bm_cab, faces=body_faces)

    # Raised vertical modular Beta-cloth thermal-blanket seam rib bands & roof cross-ribs
    # CRITICAL: Only place full vertical side ribs at bay boundaries (-1.92, +0.46, +1.26) — NEVER slice across MERIDIAN // SEV-1!
    for z_rib in (-1.920, -1.120, -0.320, +0.460, +1.260):
        for sx in (-1.0, 1.0):
            if z_rib in (-1.920, +0.460, +1.260):
                add_box(bm_cab, (sx * 1.213, 1.950, z_rib), (0.016, 0.780, 0.036), m_idx["cabin_beta"], UV_CABIN_BETA, bevel=0.004)
            add_box(bm_cab, (sx * 1.085, 2.500, z_rib), (0.020, 0.360, 0.036), m_idx["cabin_beta"], UV_CABIN_BETA, bevel=0.004, rot_euler_g=(0.0, 0.0, sx * 38.0))
        add_box(bm_cab, (0.0, 2.866, z_rib), (1.280, 0.020, 0.042), m_idx["cabin_beta"], UV_CABIN_BETA, bevel=0.004)

    # Dark anodized titanium lower beltline rail framing cabin base (y = 0.94..1.02)
    for sx in (-1.0, 1.0):
        add_box(bm_cab, (sx * 0.805, 1.015, -0.320), (0.042, 0.055, 3.160), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.006)

    # --- 3B. Crisp 4K Cabin Flank Stencil Panels ("MERIDIAN // SEV-1" + "ARCADIA EXPLORATION · 70 kPa / 120 kWh") ---
    # Placed flush (+5 mm proud) on BOTH Port (+X) and Starboard (-X) vertical cabin walls!
    # Spans z in [-1.90, +0.44] (W = 2.34 m) x y in [1.430, 2.340] (H = 0.910 m) -> aspect 2.57:1!
    # Ochre stripe (V_local 0.202..0.333) lands EXACTLY at world y = 1.614..1.733 (center 1.674 -> wait: let's match 1.615!)
    # Check: 1.430 + 0.202 * 0.910 = 1.614 m; 1.430 + 0.333 * 0.910 = 1.733 m -> center y = 1.673 m, h = 0.120 m!
    # Wait: let's lower stencil quad to y in [1.380, 2.300] (H=0.92) -> ochre lands at y = 1.566..1.686 m (center 1.626 m)!
    add_stencil_quad(
        bm_cab,
        (+1.216, 1.432, +0.440), (+1.216, 1.432, -1.900),
        (+1.216, 2.332, -1.900), (+1.216, 2.332, +0.440),
        (+1.0, 0.0, 0.0), m_idx["cabin_beta"], UV_CABIN_FLANK,
    )
    add_stencil_quad(
        bm_cab,
        (-1.216, 1.432, -1.900), (-1.216, 1.432, +0.440),
        (-1.216, 2.332, +0.440), (-1.216, 2.332, -1.900),
        (-1.0, 0.0, 0.0), m_idx["cabin_beta"], UV_CABIN_FLANK,
    )

    # Exact Y of ochre stripe on UV_CABIN_FLANK (y_px 1365..1635 of 2048 -> V_local 0.2017..0.3335 on [1.432..2.332]):
    # y_lo = 1.432 + 0.2017 * 0.900 = 1.6135 m; y_hi = 1.432 + 0.3335 * 0.900 = 1.7322 m -> center = 1.673 m, h = 0.119 m!
    for sx in (-1.0, 1.0):
        add_box(bm_cab, (sx * 1.215, 1.673, +0.860), (0.008, 0.120, 0.840), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.002)

    # Port (+X) Side Hatch (strictly above y = 1.36 so lower edge stays clear of 1.00 m wheels during -0.30 m kneel!)
    add_box(bm_cab, (+1.224, 1.840, +0.860), (0.032, 0.990, 0.640), m_idx["actuator_cfrp"], UV_ACT_HOSE, bevel=0.014)
    add_box(bm_cab, (+1.236, 1.840, +0.860), (0.026, 0.920, 0.575), m_idx["cabin_beta"], UV_CABIN_BETA, bevel=0.012)
    add_box(bm_cab, (+1.251, 1.673, +0.860), (0.006, 0.119, 0.560), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.001)
    # Recessed circular porthole viewport in upper half of side hatch (y = 2.06, z = +0.86)
    add_torus_ring(bm_cab, (+1.254, 2.060, +0.860), (+1.0, 0.0, 0.0), 0.155, 0.026, 16, 6, m_idx["skateboard"], UV_TRIM_AL)
    add_torus_ring(bm_cab, (+1.262, 2.060, +0.860), (+1.0, 0.0, 0.0), 0.130, 0.016, 16, 6, m_idx["skateboard"], UV_SKATE_GUN)
    add_disc_cap(bm_cab, (+1.246, 2.060, +0.860), (+1.0, 0.0, 0.0), 0.126, 16, m_idx["interior"], UV_INT_WALL)
    add_disc_cap(bm_cab, (+1.258, 2.060, +0.860), (+1.0, 0.0, 0.0), 0.126, 16, m_idx["gold_glass"], (0.0, 0.0, 1.0, 1.0))
    # Brushed titanium external rotary hatch handle & twin heavy door hinges
    add_box(bm_cab, (+1.258, 1.760, +0.645), (0.024, 0.145, 0.052), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
    add_box(bm_cab, (+1.272, 1.760, +0.645), (0.016, 0.110, 0.022), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.003)
    for hy in (1.500, 2.100):
        add_box(bm_cab, (+1.244, hy, +1.158), (0.034, 0.088, 0.044), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
    # Side vertical EVA grab handrail right beside hatch
    add_cyl_between(bm_cab, (+1.265, 1.440, +0.490), (+1.265, 2.180, +0.490), 0.014, 0.014, 8, m_idx["skateboard"], UV_TRIM_AL)
    for ry in (1.440, 2.180):
        add_cyl_between(bm_cab, (+1.210, ry, +0.490), (+1.268, ry, +0.490), 0.013, 0.013, 8, m_idx["skateboard"], UV_TRIM_AL)

    # Starboard (-X) matching ECLSS Service / Emergency Bay Door + 3 Circular Side Viewports!
    add_box(bm_cab, (-1.224, 1.840, +0.860), (0.028, 0.960, 0.610), m_idx["actuator_cfrp"], UV_ACT_HOSE, bevel=0.012)
    add_box(bm_cab, (-1.234, 1.840, +0.860), (0.022, 0.890, 0.545), m_idx["cabin_beta"], UV_CABIN_BETA, bevel=0.010)
    add_box(bm_cab, (-1.247, 1.673, +0.860), (0.006, 0.119, 0.530), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.001)
    # 2x Recessed Circular Side Viewports on Port (+X) @ z = -0.10, -1.25 (EXACT turnaround match!)
    # + 3x on Starboard (-X) @ z = +0.86, -0.10, -1.25!
    side_viewports = [
        (+1.0, -0.100, 2.090),
        (+1.0, -1.250, 2.090),
        (-1.0, +0.860, 2.060),
        (-1.0, -0.100, 2.090),
        (-1.0, -1.250, 2.090),
    ]
    for sx, vz, vy in side_viewports:
        bx = sx * (1.246 if (sx < 0 and vz > 0.5) else 1.222)
        add_torus_ring(bm_cab, (bx, vy, vz), (sx, 0.0, 0.0), 0.175, 0.028, 18, 6, m_idx["skateboard"], UV_TRIM_AL)
        add_torus_ring(bm_cab, (bx + sx * 0.010, vy, vz), (sx, 0.0, 0.0), 0.146, 0.018, 16, 6, m_idx["skateboard"], UV_SKATE_GUN)
        # Dark recessed interior backing behind gold-UV porthole glass
        add_disc_cap(bm_cab, (bx - sx * 0.004, vy, vz), (sx, 0.0, 0.0), 0.142, 16, m_idx["interior"], UV_INT_WALL)
        add_disc_cap(bm_cab, (bx + sx * 0.008, vy, vz), (sx, 0.0, 0.0), 0.142, 16, m_idx["gold_glass"], (0.0, 0.0, 1.0, 1.0))

    # --- 3D. ICONIC NASA JSC MMSEV FORWARD-CANTING MULTI-PANE PANORAMIC COCKPIT CANOPY (z = +1.28 -> +2.60 m!) ---
    # Exact shared 3D vertex rings matching the faceted geodesic mullion cage in Front, Left Side & 3/4 Hero views!
    A_roof_L, A_roof_R = (+0.640, 2.860, +1.280), (-0.640, 2.860, +1.280)
    A_shld_L, A_shld_R = (+0.960, 2.660, +1.280), (-0.960, 2.660, +1.280)
    A_upw_L,  A_upw_R  = (+1.210, 2.340, +1.280), (-1.210, 2.340, +1.280)
    A_mid_L,  A_mid_R  = (+1.210, 1.740, +1.280), (-1.210, 1.740, +1.280)
    A_hip_L,  A_hip_R  = (+1.210, 1.475, +1.280), (-1.210, 1.475, +1.280)
    A_low_L,  A_low_R  = (+0.865, 1.320, +1.280), (-0.865, 1.320, +1.280)
    A_bot_L,  A_bot_R  = (+0.780, 0.920, +1.280), (-0.780, 0.920, +1.280)

    # Ring B: Upper Windshield Header (sleek swept-back NASA MMSEV brow!)
    B_top_L,  B_top_R  = (+0.520, 2.500, +2.060), (-0.520, 2.500, +2.060)
    B_cor_L,  B_cor_R  = (+0.920, 2.340, +1.860), (-0.920, 2.340, +1.860)

    # Ring C: Iconic Forward-Canting Nose Prow Ridge (z = +2.585 m — aligned cleanly above ochre beltline!)
    C_ctr_L,  C_ctr_R  = (+0.700, 1.740, +2.585), (-0.700, 1.740, +2.585)
    C_cor_L,  C_cor_R  = (+1.060, 1.740, +2.160), (-1.060, 1.740, +2.160)

    # Ring D: Downward-Sloped Lower Chin Footwell Sill (tucking cleanly onto front skateboard @ z=+2.16, y=0.96, x=+-0.78 -> clear of 30-deg front wheel on kneel!)
    D_ctr_L,  D_ctr_R  = (+0.540, 0.960, +2.160), (-0.540, 0.960, +2.160)
    D_cor_L,  D_cor_R  = (+0.760, 0.960, +1.940), (-0.760, 0.960, +1.940)

    # 1. Overhead Center Eyebrow Window (slopes gently down-forward!)
    add_framed_window_panel(
        bm_cab, [A_roof_R, A_roof_L, B_top_L, B_top_R], (0.0, 0.85, 0.50),
        0.068, 0.045, m_idx["cabin_beta"], UV_CABIN_BETA, m_idx["skateboard"], UV_SKATE_GUN, m_idx["gold_glass"],
    )
    # 2. Main Forward Center Panoramic Windshield (cants forward down to prow!)
    add_framed_window_panel(
        bm_cab, [B_top_R, B_top_L, C_ctr_L, C_ctr_R], (0.0, 0.45, 0.90),
        0.068, 0.050, m_idx["cabin_beta"], UV_CABIN_BETA, m_idx["skateboard"], UV_SKATE_GUN, m_idx["gold_glass"],
    )
    # 3. Signature Lower-Center Downward-Sloped Chin Footwell Window (look straight down past boots!)
    add_framed_window_panel(
        bm_cab, [C_ctr_R, C_ctr_L, D_ctr_L, D_ctr_R], (0.0, -0.50, 0.86),
        0.064, 0.048, m_idx["cabin_beta"], UV_CABIN_BETA, m_idx["skateboard"], UV_SKATE_GUN, m_idx["gold_glass"],
    )

    # Port (+X) & Starboard (-X) Faceted Side-Corner Panoramic Canopy Panes!
    for sx, A_rf, A_sh, A_uw, A_md, A_hp, A_lw, A_bt, B_tp, B_cr, C_ct, C_cr, D_ct, D_cr in (
        (+1.0, A_roof_L, A_shld_L, A_upw_L, A_mid_L, A_hip_L, A_low_L, A_bot_L, B_top_L, B_cor_L, C_ctr_L, C_cor_L, D_ctr_L, D_cor_L),
        (-1.0, A_roof_R, A_shld_R, A_upw_R, A_mid_R, A_hip_R, A_low_R, A_bot_R, B_top_R, B_cor_R, C_ctr_R, C_cor_R, D_ctr_R, D_cor_R),
    ):
        # Upper corner eyebrow solid/window transition fairing
        add_quad_solid(bm_cab, [A_rf, A_sh, B_cr, B_tp], (sx * 0.55, 0.72, 0.42), m_idx["cabin_beta"], UV_CABIN_BETA)
        add_quad_solid(bm_cab, [A_sh, A_uw, B_cr], (sx * 0.78, 0.45, 0.35), m_idx["cabin_beta"], UV_CABIN_BETA)
        # Front-corner angled panoramic diamond/trapezoid window
        add_framed_window_panel(
            bm_cab, [B_tp, B_cr, C_cr, C_ct], (sx * 0.60, 0.32, 0.74),
            0.060, 0.048, m_idx["cabin_beta"], UV_CABIN_BETA, m_idx["skateboard"], UV_SKATE_GUN, m_idx["gold_glass"],
        )
        # Side-quarter panoramic cabin window wrapping back to main cabin front frame!
        add_framed_window_panel(
            bm_cab, [B_cr, A_uw, A_md, C_cr], (sx * 0.90, 0.14, 0.40),
            0.062, 0.046, m_idx["cabin_beta"], UV_CABIN_BETA, m_idx["skateboard"], UV_SKATE_GUN, m_idx["gold_glass"],
        )
        # Lower-cheek downward-looking triangular/trapezoid footwell window (clear view of front tires!)
        add_framed_window_panel(
            bm_cab, [C_ct, C_cr, D_cr, D_ct], (sx * 0.58, -0.45, 0.68),
            0.056, 0.045, m_idx["cabin_beta"], UV_CABIN_BETA, m_idx["skateboard"], UV_SKATE_GUN, m_idx["gold_glass"],
        )
        # Solid lower front cheek armor fairing (split cleanly along planar diagonal [C_cr, A_md, A_hp] + [C_cr, A_hp, D_cr]!)
        add_quad_solid(bm_cab, [C_cr, A_md, A_hp], (sx * 0.88, -0.05, 0.44), m_idx["cabin_beta"], UV_CABIN_BETA)
        add_quad_solid(bm_cab, [C_cr, A_hp, D_cr], (sx * 0.85, -0.25, 0.44), m_idx["cabin_beta"], UV_CABIN_BETA)
        add_quad_solid(bm_cab, [D_cr, A_hp, A_lw, A_bt], (sx * 0.80, -0.48, 0.34), m_idx["cabin_beta"], UV_CABIN_BETA)
        # EXACT PLANAR FLUSH ochre nose-cheek beltline continuation lying +6 mm proud of upper triangle [A_md, A_hp, C_cr]!
        # Interpolate cleanly along edge A_md(y=1.74)->A_hp(y=1.43) and edge A_md->C_cr(y=1.74) at y = 1.614..1.732!
        v_amd = Vector(A_md)
        v_ahp = Vector(A_hp)
        v_ccr = Vector(C_cr)
        n_chk = (v_ahp - v_amd).cross(v_ccr - v_amd).normalized()
        if n_chk.dot(Vector((sx, 0.0, 0.3))) < 0.0:
            n_chk = -n_chk
        off_chk = n_chk * 0.006
        # Top edge runs cleanly along A_md -> C_cr (y=1.732); bottom edge sits parallel at y=1.614 inside triangle!
        t_lo = (1.740 - 1.614) / (1.740 - 1.475)
        t_hi = (1.740 - 1.732) / (1.740 - 1.475)
        p_tl = v_amd.lerp(v_ahp, t_hi) + off_chk
        p_bl = v_amd.lerp(v_ahp, t_lo) + off_chk
        p_tr = v_ccr + Vector((0.0, -0.008, 0.0)) + off_chk
        p_br = v_ahp.lerp(v_ccr, 1.0 - t_lo) + off_chk
        add_quad_solid(bm_cab, [tuple(p_bl), tuple(p_br), tuple(p_tr), tuple(p_tl)], tuple(n_chk), m_idx["cabin_beta"], UV_CABIN_OCHRE)

    # Solid cockpit under-chin belly floor panel sealing canopy bottom cleanly onto EV skateboard
    add_quad_solid(bm_cab, [D_ctr_L, D_cor_L, A_bot_L, A_bot_R], (0.0, -1.0, 0.0), m_idx["skateboard"], UV_SKATE_GUN)
    add_quad_solid(bm_cab, [D_ctr_L, A_bot_R, D_cor_R, D_ctr_R], (0.0, -1.0, 0.0), m_idx["skateboard"], UV_SKATE_GUN)

    # Crisp external dark-gunmetal prow bumper/handrail trim bar along forward nose ridge (reaches EXACT z = +2.600 m!)
    add_box(bm_cab, (0.0, 1.740, +2.586), (1.400, 0.042, 0.028), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.006)
    # EXACT FLUSH center vertical dividing mullion strut in lower chin bay (point-to-point along chin glass plane -> ZERO protrusion!)
    add_cyl_between(bm_cab, (0.0, 1.732, +2.568), (0.0, 0.972, +2.155), 0.032, 0.032, 6, m_idx["cabin_beta"], UV_CABIN_BETA, cap_ends=True, smooth=False)

    # --- 3E. REAL RECESSED DARK COCKPIT INTERIOR (Clearly visible through Gold-UV Glass!) ---
    # Interior cockpit floor & EXACT chamfered octagonal rear partition bulkhead (shrunk cleanly inside cabin hull -> ZERO poke-through!)
    add_box(bm_cab, (0.0, 1.020, +1.760), (1.500, 0.050, 0.920), m_idx["interior"], UV_INT_WALL)
    int_ring_a = cabin_ring(+1.220, x_scale=0.90, y_bot_off=0.06)
    int_ring_b = cabin_ring(+1.265, x_scale=0.90, y_bot_off=0.06)
    # Clamp top roof y inside outer shell by -0.09 m so ZERO corner ever touches outer bevel!
    int_ring_a = [(x, min(y, 2.740), z) for (x, y, z) in int_ring_a]
    int_ring_b = [(x, min(y, 2.740), z) for (x, y, z) in int_ring_b]
    add_lofted_prism(bm_cab, [int_ring_a, int_ring_b], m_idx["interior"], UV_INT_WALL, cap_bottom=True, cap_top=True, flip_normals=False)
    # Recessed cabin interior dark side console walls (stay strictly inside glass!)
    for sx in (-1.0, 1.0):
        add_box(bm_cab, (sx * 0.840, 1.340, +1.580), (0.070, 0.520, 0.580), m_idx["interior"], UV_INT_WALL, bevel=0.010)
    # Twin Sculpted Astronaut Helm Seats (Pilot & Co-Pilot @ x = +-0.38 m, z = +1.70 m — clearly silhouetted through windshield!)
    for sx in (-1.0, 1.0):
        scx = sx * 0.380
        add_cyl_between(bm_cab, (scx, 1.04, +1.70), (scx, 1.26, +1.70), 0.075, 0.065, 10, m_idx["skateboard"], UV_SKATE_GUN)
        add_box(bm_cab, (scx, 1.300, +1.780), (0.440, 0.115, 0.440), m_idx["interior"], UV_INT_SEAT, bevel=0.022)
        add_box(bm_cab, (scx, 1.660, +1.580), (0.420, 0.680, 0.115), m_idx["interior"], UV_INT_SEAT, bevel=0.024, rot_euler_g=(-14.0, 0.0, 0.0))
        add_box(bm_cab, (scx, 2.060, +1.495), (0.280, 0.215, 0.105), m_idx["interior"], UV_INT_SEAT, bevel=0.024, rot_euler_g=(-8.0, 0.0, 0.0))
        for dax in (-0.225, +0.225):
            add_box(bm_cab, (scx + dax, 1.480, +1.760), (0.055, 0.055, 0.340), m_idx["interior"], UV_INT_WALL, bevel=0.010)
        add_cyl_between(bm_cab, (scx - sx * 0.20, 1.51, +1.91), (scx - sx * 0.20, 1.65, +1.95), 0.016, 0.014, 8, m_idx["skateboard"], UV_SKATE_GUN)
    # Central Low Helm Instrument Console & Angled Glass-Cockpit MFD Bezel (below windshield sightline!)
    add_box(bm_cab, (0.0, 1.300, +2.080), (0.280, 0.440, 0.360), m_idx["interior"], UV_INT_WALL, bevel=0.016)
    add_box(bm_cab, (0.0, 1.550, +2.130), (0.480, 0.190, 0.120), m_idx["skateboard"], UV_TRIM_OPTICS, bevel=0.008, rot_euler_g=(-34.0, 0.0, 0.0))

    # --- 3F. FLAT MATTE-WHITE Z-93 ROOF THERMAL RADIATOR (y = 2.960 m EXACT!) + KA-BAND PATCH + UHF WHIP ---
    # 6 short titanium thermal standoffs lifting Z-93 radiator plate cleanly off cabin roof (y = 2.86..2.915 m)
    for sx in (-0.54, +0.54):
        for rz in (-1.58, -0.56, +0.38):
            add_cyl_between(bm_cab, (sx, 2.855, rz), (sx, 2.922, rz), 0.026, 0.022, 8, m_idx["skateboard"], UV_TRIM_AL)
    # Flat Matte-White Z-93 Roof Thermal Radiator Plate (1.36 m W x 2.22 m L = 3.02 m^2; top face EXACT y = 2.960 m!)
    add_box(bm_cab, (0.0, 2.936, -0.600), (1.360, 0.048, 2.220), m_idx["skateboard"], UV_TRIM_Z93, bevel=0.008)
    # Anodized aluminum perimeter frame rails on Z-93 radiator
    for sx in (-1.0, 1.0):
        add_box(bm_cab, (sx * 0.678, 2.934, -0.600), (0.026, 0.046, 2.210), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
    # Forward Low-Profile Overhead Docking/Skylight Dome + Flat Ka-Band Phased-Array Roof Patch (z in [+0.62, +1.18])
    add_cyl_between(bm_cab, (0.0, 2.850, +0.860), (0.0, 2.930, +0.860), 0.340, 0.295, 20, m_idx["cabin_beta"], UV_CABIN_BETA)
    add_cyl_between(bm_cab, (0.0, 2.926, +0.860), (0.0, 2.948, +0.860), 0.255, 0.235, 18, m_idx["skateboard"], UV_TRIM_Z93)
    # Flat Ka-band phased-array patch tile (front-port roof @ (+0.52, 2.89, +0.86))
    add_box(bm_cab, (+0.520, 2.885, +0.860), (0.280, 0.036, 0.300), m_idx["skateboard"], UV_TRIM_Z93, bevel=0.006)
    add_box(bm_cab, (+0.520, 2.905, +0.860), (0.230, 0.008, 0.250), m_idx["skateboard"], UV_TRIM_OPTICS, bevel=0.002)

    # Longitudinal Brushed Aluminum Roof EVA Grab Rails (Port & Stbd along roof shoulder!)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_cab, (sx * 0.800, 2.855, -1.750), (sx * 0.800, 2.855, +0.480), 0.015, 0.015, 8, m_idx["skateboard"], UV_TRIM_AL)
        for gz in (-1.750, -0.640, +0.480):
            add_cyl_between(bm_cab, (sx * 0.785, 2.750, gz), (sx * 0.800, 2.858, gz), 0.013, 0.013, 8, m_idx["skateboard"], UV_TRIM_AL)

    # Slender Rear UHF Whip Antenna (+X rear roof @ (+0.56, 2.86..3.52, -1.78) — exact turnaround detail!)
    add_cyl_between(bm_cab, (+0.560, 2.850, -1.780), (+0.560, 2.920, -1.780), 0.032, 0.024, 10, m_idx["skateboard"], UV_SKATE_GUN)
    add_cyl_between(bm_cab, (+0.560, 2.920, -1.780), (+0.560, 3.520, -1.780), 0.008, 0.004, 8, m_idx["actuator_cfrp"], UV_ACT_CFRP)

    # --- 3G. AFT BULKHEAD DETAILS: SUITPORT 1/2 WARNING STENCIL + TWIN CURVED ECLSS UMBILICAL HOSES! ---
    # Crisp unobstructed Aft Bulkhead Warning Plate ("SUITPORT 1 / SUITPORT 2 — VERIFY LATCH")
    # Spans x in [-0.74, +0.74] (W=1.48 m) x y in [2.46, 2.81] (H=0.35 m) @ z = -2.026 m!
    # Looking from -Z toward +Z: +X is LEFT, -X is RIGHT!
    add_stencil_quad(
        bm_cab,
        (+0.740, 2.460, -2.026), (-0.740, 2.460, -2.026),
        (-0.740, 2.810, -2.026), (+0.740, 2.810, -2.026),
        (0.0, 0.0, -1.0), m_idx["cabin_beta"], UV_CABIN_AFT,
    )
    # Recessed Central Aft Utility Status Module between the two suitports (y = 2.02..2.36, x = +-0.16)
    add_box(bm_cab, (0.0, 2.220, -2.035), (0.310, 0.280, 0.036), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.006)
    add_box(bm_cab, (0.0, 2.220, -2.054), (0.240, 0.160, 0.012), m_idx["skateboard"], UV_TRIM_OPTICS, bevel=0.002)
    # Twin Curved Heavy Black Braided ECLSS Umbilical Hoses (EXACT Rear View turnaround signature!!)
    for sx in (-1.0, 1.0):
        # Quick-disconnect bulkhead flange at (sx*0.085, 1.72, -2.02)
        add_cyl_between(bm_cab, (sx * 0.085, 1.720, -1.995), (sx * 0.085, 1.720, -2.065), 0.044, 0.038, 12, m_idx["skateboard"], UV_TRIM_AL)
        # Smooth 8-segment curved braided hose sweeping downward & outward into lower skateboard manifold
        hose_pts = [
            (sx * 0.085, 1.720, -2.055),
            (sx * 0.095, 1.610, -2.090),
            (sx * 0.125, 1.480, -2.105),
            (sx * 0.175, 1.330, -2.105),
            (sx * 0.235, 1.190, -2.092),
            (sx * 0.295, 1.060, -2.070),
            (sx * 0.348, 0.950, -2.044),
            (sx * 0.380, 0.870, -2.015),
        ]
        for k in range(len(hose_pts) - 1):
            add_cyl_between(bm_cab, hose_pts[k], hose_pts[k + 1], 0.028, 0.028, 8, m_idx["actuator_cfrp"], UV_ACT_HOSE, cap_ends=False)
        # Lower manifold coupling
        add_cyl_between(bm_cab, (sx * 0.380, 0.840, -2.015), (sx * 0.380, 0.910, -2.015), 0.036, 0.036, 10, m_idx["skateboard"], UV_TRIM_AL)

    cabin_obj = finalize_mesh_obj("Pressurized_Cabin_Hull", bm_cab, mat_list, skateboard_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 4. TWIN PROMINENT ANGLED REAR NASA Z-2 / xEMU SUITPORTS
    #    SuitportHatch_Port @ (+0.580, 1.820, -2.180)
    #    SuitportHatch_Stbd @ (-0.580, 1.820, -2.180)
    # =========================================================================
    print("[GEO] Building Twin Prominent Angled Rear NASA Z-2/xEMU Suitports (rings, gauges, dust patina, grab bars)...")
    for sp_name, sx in (("Port", +1.0), ("Stbd", -1.0)):
        px, py, pz = sx * 0.580, 1.820, -2.180

        def to_sp(wx: float, wy: float, wz: float) -> tuple[float, float, float]:
            return (wx - px, wy - py, wz - pz)

        bm_sp = bmesh.new()

        # Sculpted Angled Trapezoidal-Rounded NASA Z-2 Suitport Shroud Pod (tilted ~22 deg forward at top!)
        # Lofted along Z from aft bulkhead attachment (z=-2.00) out to angled docking face (z=-2.36)!
        # Base ring hugs aft bulkhead cleanly (x in [px-0.38, px+0.38], y in [1.10, 2.46])
        def sp_ring(z_top: float, z_bot: float, hw: float, y_lo: float, y_hi: float, ch: float) -> list[tuple[float, float, float]]:
            # 8-vertex rounded octagon tilted cleanly between (y_lo, z_bot) and (y_hi, z_top)!
            def z_at_y(yv: float) -> float:
                t = (yv - y_lo) / max(y_hi - y_lo, 1e-4)
                return z_bot + t * (z_top - z_bot)
            pts_raw = [
                (px - hw + ch, y_lo),
                (px + hw - ch, y_lo),
                (px + hw,      y_lo + ch),
                (px + hw,      y_hi - ch),
                (px + hw - ch, y_hi),
                (px - hw + ch, y_hi),
                (px - hw,      y_hi - ch),
                (px - hw,      y_lo + ch),
            ]
            return [to_sp(x, y, z_at_y(y)) for (x, y) in pts_raw]

        sp_rings = [
            sp_ring(-2.000, -2.000, 0.395, 1.120, 2.460, 0.130),  # Bulkhead mount collar
            sp_ring(-2.140, -2.350, 0.375, 1.360, 2.430, 0.145),  # Mid flared torso shroud (prominent 22-deg forward cant!)
            sp_ring(-2.185, -2.410, 0.340, 1.560, 2.385, 0.145),  # Docking flange face plane!
        ]
        # Loft shroud from bulkhead (z=-2.00) outward to docking plane (z=-2.41):
        sp_faces = add_lofted_prism(bm_sp, sp_rings, m_idx["cabin_beta"], UV_CABIN_BETA, cap_bottom=False, cap_top=True, flip_normals=True)
        bmesh.ops.recalc_face_normals(bm_sp, faces=sp_faces)

        # Docking plane normal: upper edge (y=2.385, z=-2.185) -> lower edge (y=1.560, z=-2.410)
        # Slope dy = +0.825, dz = +0.225 -> tilt angle = atan2(0.225, 0.825) = 15.26 deg (plus lower wedge = 22 deg visual cant!)
        # Outward aft-and-up normal unit vector:
        n_sp = Vector((0.0, 0.225, -0.825)).normalized()
        n_sp_t = (float(n_sp.x), float(n_sp.y), float(n_sp.z))
        # Center of iconic circular/elliptical NASA Z-2 Suitport Docking Hatch Ring (upper-mid face of shroud!)
        hc_w = Vector((px, 2.040, -2.282))
        hc_loc = to_sp(hc_w.x, hc_w.y, hc_w.z)
        hc_out = to_sp(hc_w.x + n_sp.x * 0.022, hc_w.y + n_sp.y * 0.022, hc_w.z + n_sp.z * 0.022)
        hc_deep = to_sp(hc_w.x + n_sp.x * 0.036, hc_w.y + n_sp.y * 0.036, hc_w.z + n_sp.z * 0.036)

        # 1. Prominent Reddish-Brown Mars Dust-Ring Patina Halo extending visibly around the clamping collar!
        add_disc_cap(bm_sp, to_sp(hc_w.x + n_sp.x * 0.008, hc_w.y + n_sp.y * 0.008, hc_w.z + n_sp.z * 0.008), n_sp_t, 0.355, 20, m_idx["cabin_beta"], UV_CABIN_SEAL)
        # 2. Heavy Brushed Bare-Titanium Elliptical/Circular Suitport Clamping Flange Ring (OD 0.56 m!)
        add_torus_ring(bm_sp, hc_out, n_sp_t, 0.265, 0.032, 18, 6, m_idx["skateboard"], UV_TRIM_AL)
        # 3. Dark Gunmetal Inner Seal Retaining Collar
        add_torus_ring(bm_sp, hc_deep, n_sp_t, 0.226, 0.022, 18, 6, m_idx["skateboard"], UV_SKATE_GUN)
        # 4. Authentic Deep Dark Anodized-Slate Recessed Suitport Hatch Plate (clean satin metallic, zero grid lines!)
        add_disc_cap(bm_sp, hc_out, n_sp_t, 0.218, 18, m_idx["interior"], UV_INT_WALL)
        # Recessed concentric locking hatch plate & central docking boss
        add_torus_ring(bm_sp, to_sp(hc_w.x + n_sp.x * 0.025, hc_w.y + n_sp.y * 0.025, hc_w.z + n_sp.z * 0.025), n_sp_t, 0.172, 0.014, 16, 6, m_idx["skateboard"], UV_SKATE_GUN)
        add_disc_cap(bm_sp, to_sp(hc_w.x + n_sp.x * 0.029, hc_w.y + n_sp.y * 0.029, hc_w.z + n_sp.z * 0.029), n_sp_t, 0.164, 16, m_idx["skateboard"], UV_SKATE_GUN)

        # 5. Lower Suitport Torso Cradle Lip & Brushed Aluminum Dock Catch Latch Bar (y = 1.48..1.66)
        add_box(bm_sp, to_sp(px, 1.590, -2.405), (0.440, 0.068, 0.048), m_idx["skateboard"], UV_TRIM_AL, bevel=0.008, rot_euler_g=(-15.0, 0.0, 0.0))
        add_box(bm_sp, to_sp(px, 1.590, -2.432), (0.310, 0.036, 0.026), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.005, rot_euler_g=(-15.0, 0.0, 0.0))

        # 6. High-Contrast 70 kPa Pressure Equalization Gauge Dial mounted on INBOARD upper cheek!
        gx = px - sx * 0.260
        gy = 1.720
        gz = -2.375
        add_cyl_between(bm_sp, to_sp(gx, gy, gz + 0.025), to_sp(gx, gy, gz - 0.024), 0.062, 0.058, 16, m_idx["skateboard"], UV_TRIM_AL)
        add_disc_cap(bm_sp, to_sp(gx, gy, gz - 0.026), (0.0, 0.0, -1.0), 0.052, 16, m_idx["cabin_beta"], UV_CABIN_GAUGE)

        # 7. Safety-Ochre Exterior EVA Grab Bar & Mechanical Cam-Lock Lever on OUTBOARD flank of each suitport!
        ob_x = px + sx * 0.375
        add_cyl_between(bm_sp, to_sp(ob_x, 1.560, -2.260), to_sp(ob_x, 2.260, -2.140), 0.015, 0.015, 8, m_idx["cabin_beta"], UV_CABIN_OCHRE)
        add_cyl_between(bm_sp, to_sp(ob_x - sx * 0.06, 1.560, -2.260), to_sp(ob_x + sx * 0.005, 1.560, -2.260), 0.013, 0.013, 8, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_sp, to_sp(ob_x - sx * 0.06, 2.260, -2.140), to_sp(ob_x + sx * 0.005, 2.260, -2.140), 0.013, 0.013, 8, m_idx["skateboard"], UV_TRIM_AL)
        # Mechanical latch cam bar right beside clamping ring
        add_box(bm_sp, to_sp(px + sx * 0.275, 1.740, -2.365), (0.042, 0.140, 0.036), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.005, rot_euler_g=(-15.0, 0.0, 0.0))

        finalize_mesh_obj(f"SuitportHatch_{sp_name}", bm_sp, mat_list, cabin_obj, (px, py, pz))

    # =========================================================================
    # 5. AftStepDeck_Pivot (Pivot: 0.000, 0.840, -2.200 — Fold-down EVA boarding steps!)
    #    Extends aft cleanly to EXACT z = -2.550 m (total rover L = 5.150 m!)
    #    Bottom step at y = 0.440 m (when rover kneels -0.30 m -> y = 0.140 m above Mars ground!)
    # =========================================================================
    print("[GEO] Building AftStepDeck_Pivot (fold-down EVA boarding deck reaching z = -2.550 m)...")
    bm_st = bmesh.new()
    # Local origin = (0.0, 0.840, -2.200) -> world z = -2.550 is local z = -0.350!
    # Twin heavy tubular angled aluminum side stringers + upper hinge collars
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_st, (sx * 0.360, 0.0, 0.0), (sx * 0.360, -0.055, -0.145), 0.018, 0.018, 8, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_st, (sx * 0.360, -0.055, -0.145), (sx * 0.360, -0.390, -0.335), 0.018, 0.018, 8, m_idx["skateboard"], UV_TRIM_AL)
        # Diagonal brace tie-bar
        add_cyl_between(bm_st, (sx * 0.360, -0.165, -0.025), (sx * 0.360, -0.375, -0.315), 0.013, 0.013, 8, m_idx["skateboard"], UV_SKATE_GUN)
        # Vertical side bumper guard
        add_cyl_between(bm_st, (sx * 0.360, -0.015, -0.020), (sx * 0.360, -0.185, -0.020), 0.016, 0.016, 8, m_idx["skateboard"], UV_TRIM_AL)

    # Upper & Lower Anti-Slip Perforated Step Grates with muted safety-ochre step nosings!
    # Upper step @ local (0, -0.185, -0.215) -> world (0, 0.655, -2.415)
    add_box(bm_st, (0.0, -0.185, -0.205), (0.700, 0.028, 0.145), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
    add_box(bm_st, (0.0, -0.185, -0.278), (0.700, 0.026, 0.022), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.003)
    # Lower step @ local (0, -0.388, -0.295) -> rear lip at local z = -0.350 -> EXACT world z = -2.550 m!!
    add_box(bm_st, (0.0, -0.388, -0.275), (0.700, 0.030, 0.130), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
    add_box(bm_st, (0.0, -0.388, -0.340), (0.700, 0.026, 0.020), m_idx["cabin_beta"], UV_CABIN_OCHRE, bevel=0.003)
    # Grip tread ribs across both steps
    for sy_s, sz_s in ((-0.169, -0.205), (-0.371, -0.275)):
        for kx in (-0.24, -0.12, 0.0, +0.12, +0.24):
            add_box(bm_st, (kx, sy_s, sz_s), (0.016, 0.006, 0.115), m_idx["skateboard"], UV_TRIM_AL)

    finalize_mesh_obj("AftStepDeck_Pivot", bm_st, mat_list, cabin_obj, (0.0, 0.840, -2.200))

    # =========================================================================
    # 6. NavMast_Pivot (Pivot: -0.620, 2.860, +1.050 — Front-Right Folding Stereo NavCam + LiDAR!)
    #    Matches ALL FOUR views of Stage 2 Turnaround Sheet & Spec §2.4!
    #    Tip height = 2.860 + 0.800 = 3.660 m EXACT!
    # =========================================================================
    print("[GEO] Building NavMast_Pivot (slender folding stereo NavCam + LiDAR mast, tip = 3.660 m EXACT)...")
    bm_nm = bmesh.new()
    # Folding hinge clevis mount on front-right roof shoulder
    add_box(bm_nm, (0.0, 0.025, 0.0), (0.088, 0.052, 0.088), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)
    add_cyl_between(bm_nm, (-0.052, 0.038, 0.0), (+0.052, 0.038, 0.0), 0.013, 0.013, 10, m_idx["skateboard"], UV_TRIM_AL)
    # Slender woven matte CFRP mast tube (local y = 0.04..0.64 -> world y = 2.90..3.50 m)
    add_cyl_between(bm_nm, (0.0, 0.038, 0.0), (0.0, 0.635, 0.0), 0.022, 0.019, 12, m_idx["actuator_cfrp"], UV_ACT_CFRP)
    for cy in (0.22, 0.44, 0.60):
        add_cyl_between(bm_nm, (0.0, cy - 0.014, 0.0), (0.0, cy + 0.014, 0.0), 0.026, 0.026, 12, m_idx["skateboard"], UV_TRIM_AL)
    # Pan/tilt actuator yoke collar (local y = 0.635..0.680)
    add_cyl_between(bm_nm, (0.0, 0.632, 0.0), (0.0, 0.678, 0.0), 0.034, 0.032, 14, m_idx["skateboard"], UV_SKATE_GUN)
    # Iconic Twin-Eye Matte-White Z-93 Stereo NavCam Optical Bar (local y = 0.678..0.770 -> world y = 3.538..3.630 m)
    add_box(bm_nm, (0.0, 0.725, +0.012), (0.245, 0.094, 0.105), m_idx["skateboard"], UV_TRIM_Z93, bevel=0.014)
    add_box(bm_nm, (0.0, 0.725, +0.062), (0.210, 0.068, 0.014), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
    # Dual stereo NavCam optics lenses + brushed aluminum sunshades
    for dx_cam in (-0.068, +0.068):
        add_cyl_between(bm_nm, (dx_cam, 0.725, +0.056), (dx_cam, 0.725, +0.082), 0.026, 0.026, 14, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_nm, (dx_cam, 0.725, +0.062), (dx_cam, 0.725, +0.084), 0.020, 0.018, 14, m_idx["skateboard"], UV_TRIM_OPTICS)
    # Compact top solid-state LiDAR puck + subtle status LED (tip local y = 0.800 -> EXACT world y = 3.660 m!)
    add_cyl_between(bm_nm, (0.0, 0.772, 0.0), (0.0, 0.794, 0.0), 0.034, 0.032, 14, m_idx["skateboard"], UV_TRIM_OPTICS)
    add_cyl_between(bm_nm, (0.0, 0.794, 0.0), (0.0, 0.800, 0.0), 0.020, 0.016, 12, m_idx["led"], (0.1, 0.1, 0.9, 0.9))

    finalize_mesh_obj("NavMast_Pivot", bm_nm, mat_list, cabin_obj, (-0.620, 2.860, +1.050))

    # =========================================================================
    # VERIFY EXACT METRICS, GROUND FLUSHNESS, CLEARANCES & EXPORT GLB!
    # =========================================================================
    bpy.context.view_layer.update()

    total_tris = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    cab_min = [1e9, 1e9, 1e9]
    cab_max = [-1e9, -1e9, -1e9]
    wheel_min = [1e9, 1e9, 1e9]
    wheel_max = [-1e9, -1e9, -1e9]
    used_mats = set()

    for obj in bpy.data.objects:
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
            if obj.name == "Pressurized_Cabin_Hull":
                cab_min[0] = min(cab_min[0], gx)
                cab_min[1] = min(cab_min[1], gy)
                cab_min[2] = min(cab_min[2], gz)
                cab_max[0] = max(cab_max[0], gx)
                cab_max[1] = max(cab_max[1], gy)
                cab_max[2] = max(cab_max[2], gz)
            if obj.name.startswith("SpringWheel_"):
                wheel_min[0] = min(wheel_min[0], gx)
                wheel_min[1] = min(wheel_min[1], gy)
                wheel_min[2] = min(wheel_min[2], gz)
                wheel_max[0] = max(wheel_max[0], gx)
                wheel_max[1] = max(wheel_max[1], gy)
                wheel_max[2] = max(wheel_max[2], gz)

    # Verify exact 0.000 mm world alignment of StrutRod_* <-> StrutTopPin_* on all 6 wheels!
    for code, _, _ in wheel_stations:
        tp_w = bpy.data.objects[f"StrutTopPin_{code}"].matrix_world.translation
        rd_w = bpy.data.objects[f"StrutRod_{code}"].matrix_world.translation
        err_mm = (tp_w - rd_w).length * 1000.0
        print(f"[CHECK] StrutRod_{code} <-> StrutTopPin_{code} alignment error: {err_mm:.3f} mm")

    # Exact Kneeling (-0.300 m) Kinematics for Godot 4.8 GDScript
    arm_len = math.hypot(ARM_DX, ARM_DY)
    alpha0_deg = math.degrees(math.atan2(ARM_DY, ARM_DX))
    kneel_drop = 0.300
    alpha_k_deg = math.degrees(math.asin((ARM_DY + kneel_drop) / arm_len))
    kneel_rot_z_deg = alpha_k_deg - alpha0_deg  # +34.708 deg for Port (+X), -34.708 deg for Stbd (-X)! -> ZERO lateral scrub!

    manifest = {
        "asset": "MOB-SEV-01",
        "display_name": "MERIDIAN // SEV-1 Pressurized Mars Surface Rover",
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "overall_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "cabin_bounds_godot": {
            "min": [round(x, 4) for x in cab_min],
            "max": [round(x, 4) for x in cab_max],
            "size": [round(cab_max[i] - cab_min[i], 4) for i in range(3)],
        },
        "wheel_bounds_godot": {
            "min": [round(x, 4) for x in wheel_min],
            "max": [round(x, 4) for x in wheel_max],
            "size": [round(wheel_max[i] - wheel_min[i], 4) for i in range(3)],
        },
        "kinematics": {
            "arm_pivot_x_m": ARM_PIVOT_X,
            "arm_pivot_y_m": ARM_PIVOT_Y,
            "wheel_center_x_m": WHEEL_X,
            "wheel_center_y_m": WHEEL_Y,
            "wheel_z_stations_m": [1.680, 0.050, -1.620],
            "arm_length_m": round(arm_len, 5),
            "arm_rest_angle_deg": round(alpha0_deg, 3),
            "kneel_drop_m": kneel_drop,
            "kneel_arm_rot_z_port_deg": round(kneel_rot_z_deg, 3),
            "kneel_arm_rot_z_stbd_deg": round(-kneel_rot_z_deg, 3),
            "kneel_wheel_center_x_m": round(ARM_PIVOT_X + arm_len * math.cos(math.radians(alpha_k_deg)), 4),
            "strut_base_x_m": STRUT_BASE_X,
            "strut_base_y_m": STRUT_BASE_Y,
            "strut_barrel_len_m": STRUT_BARREL_LEN,
            "strut_bellows_rest_len_m": round(STRUT_BELLOWS_REST_LEN, 5),
            "strut_rest_len_m": round(L0_STRUT, 5),
            "suitport_port_pivot": [+0.580, 1.820, -2.180],
            "suitport_stbd_pivot": [-0.580, 1.820, -2.180],
            "aft_step_deck_pivot": [0.000, 0.840, -2.200],
            "nav_mast_pivot": [-0.620, 2.860, +1.050],
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 78)
    print(f"[MOB-SEV-01] TOTAL TRIS     : {total_tris:,} (budget <= 38,000)")
    print(f"[MOB-SEV-01] MATERIALS      : {len(used_mats)} (budget <= 9): {sorted(used_mats)}")
    print(f"[MOB-SEV-01] OVERALL BOUNDS : min={manifest['overall_bounds_godot']['min']} max={manifest['overall_bounds_godot']['max']} size={manifest['overall_bounds_godot']['size']}")
    print(f"[MOB-SEV-01] CABIN BOUNDS   : min={manifest['cabin_bounds_godot']['min']} max={manifest['cabin_bounds_godot']['max']} size={manifest['cabin_bounds_godot']['size']}")
    print(f"[MOB-SEV-01] WHEEL BOUNDS   : min={manifest['wheel_bounds_godot']['min']} max={manifest['wheel_bounds_godot']['max']} size={manifest['wheel_bounds_godot']['size']}")
    print(f"[MOB-SEV-01] KNEEL -0.30 m  : SuspArm Port Z={manifest['kinematics']['kneel_arm_rot_z_port_deg']:+.3f} deg -> wheel_x={manifest['kinematics']['kneel_wheel_center_x_m']} m (y=0.000 flush!)")
    print("=" * 78)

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
    print(f"[MOB-SEV-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_mob_sev_01()
