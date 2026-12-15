"""
CON-HAUL-01 (Rev 2.1) — Meridian Modular EV Skateboard Carrier
  + Full-Width 6,000 kg (4.07 m^3) Faceted Mars Basalt Skip
  + Close-to-Axis Single-Stage Twin Planetary Roller-Screw Actuators (d_act = 0.45 m)

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).

Produces:
  - con_haul_01.glb (self-contained GLB, <= 30,000 tris, 6 PBR materials <= 8 budget, packed 4K/2K PBR + vector stencils)
  - pivot_manifest.json (exact dimensions, clearance verification, and 0..52 deg Godot 4.8 GDScript dump pose math)

Coordinate system (strictly verified for Godot 4.8 Forward+ via glTF export_yup=True):
  - Origin (0, 0, 0) flush on Mars ground (y_min = 0.000 m), +Z Forward, +Y Up, +X Port (Left).
  - Exact Rev 2.1 Engineering Dimensions Enforced to the Millimeter:
      * EV Skateboard Slab: 3.400 m L (z in [-1.70, +1.70]) x 1.640 m central slab (y in [0.360, 0.620], 0.260 m thick)
      * 4x NASA Glenn Titanium Spring-Mesh Wheels: OD 0.840 m x W 0.340 m @ x=+-0.950, z=+-1.220 (outer edge 2.240 m, y_min=0.000 m)
      * Full-Width Faceted Basalt Skip: 2.340 m W (x in [-1.170, +1.170] — 50 mm proud of outer tires each side!)
        x 3.240 m L (z in [-1.740, +1.500]) x 1.340 m rim height (y = 1.340 m), belly drop to y = 0.680 m (1.440 m W),
        45-deg flare above y = 0.960 m (>= 128 mm radial clearance over all 4 wheels!)
      * Rear DumpBed_Pivot Hinge: (0.000, 0.720, -1.260 m) (40 mm aft of rear axle -1.22 m — zero wheelie at 52 deg!)
      * Close-to-Axis Twin Single-Stage Planetary Roller Screws (d_act = 0.450 m):
          - Lower clevis pin inside recessed armored battery pockets: (x=+-0.560, y=0.400, z=-0.250 m)
          - Upper clevis pin on skip underside:                      (x=+-0.560, y=0.700, z=-0.810 m)
          - Stowed L0 = 0.6353 m (alpha0 = 28.2 deg) -> 52 deg extended L52 = 0.9762 m (single-stage stroke 0.3409 m!)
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
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_haul_01"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "con_haul_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")

REPO_TERRAIN_PBR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\terrain\pbr"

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
# NUMPY PBR TEXTURE SYNTHESIZER (4K/2K + REAL CC0 MARS BASALT + VECTOR STENCILS)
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
    req = [
        "stencil_skip_ochre_4k.png",
        "height_skip_ochre_4k.png",
        "stencil_skateboard_4k.png",
        "height_skateboard_4k.png",
        "stencil_actuator_2k.png",
        "height_actuator_2k.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)


def build_pbr_texture_suite() -> dict:
    """Synthesizes and packs all 5 image-driven PBR texture suites (+ 1 emissive material = 6 total <= 8 budget)."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.49, 0.27, 0.17], dtype=np.float32)
    bare_steel = np.array([0.60, 0.62, 0.65], dtype=np.float32)

    # -----------------------------------------------------------------------
    # 1. Mat_Skip_Ochre_4K (4096 x 4096)
    #    TL (U 0..0.5, V 0.5..1): Weathered Meridian Safety-Ochre #BD7D26 + MERIDIAN // HAUL-01 Stencil
    #    TR (U 0.5..1, V 0.5..1): Weathered Ochre Folded Plates, Weld Seams & Scratched Lip
    #    BL (U 0..0.5, V 0..0.5): Dusty Dark Matte Basalt-Scoured Skip Interior (#483329)
    #    BR (U 0.5..1, V 0..0.5): Rear Scow Caution Chute + Scoured Metallic Slide Bed
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Skip_Ochre_4K (4096x4096)...")
    sz = 4096
    n_mac = _fbm_2d(1024, 1024, 8, 4, seed=111)
    n_mac = np.repeat(np.repeat(n_mac, 4, axis=0), 4, axis=1)
    # Vertical rain/dust/slide streaks (along V)
    v_str = _tile_noise_2d(256, 1024, 14, 180, seed=112)
    v_str = np.repeat(np.repeat(v_str, 16, axis=0), 4, axis=1)
    # Fine brushed metal / paint orange-peel grain
    h_str = _tile_noise_2d(1024, 256, 190, 14, seed=113)
    h_str = np.repeat(np.repeat(h_str, 4, axis=0), 16, axis=1)

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    top_mask = (v_lin >= 0.50).astype(np.float32)
    bl_mask = ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    br_mask = ((v_lin < 0.50) & (u_lin >= 0.50)).astype(np.float32)

    # Base Meridian weathered muted safety-ochre (#BD7D26 -> 0.74, 0.49, 0.15)
    ochre_col = np.array([0.72, 0.46, 0.14], dtype=np.float32)[None, None, :]
    ochre_col = ochre_col + (n_mac[:, :, None] - 0.5) * 0.11 + (v_str[:, :, None] - 0.5) * 0.05

    # Matte dark basalt-scoured skip interior (#473228) w/ bright bare-metal abrasion scratches from basalt slide!
    int_col = np.array([0.27, 0.19, 0.15], dtype=np.float32)[None, None, :] + (n_mac[:, :, None] - 0.5) * 0.09
    scour_mask = np.clip((v_str * 0.65 + n_mac * 0.35 - 0.66) * 4.5, 0.0, 0.72) * bl_mask
    int_col = int_col * (1.0 - scour_mask[:, :, None]) + bare_steel[None, None, :] * 0.65 * scour_mask[:, :, None]

    # Combine base quadrants
    base_s = ochre_col * (top_mask + br_mask)[:, :, None] + int_col * bl_mask[:, :, None]

    # Bare scratched upper rim metallic wear along V in [0.95..1.00] on TR
    lip_wear = np.clip((v_lin - 0.945) / 0.055, 0.0, 1.0) * (u_lin >= 0.50).astype(np.float32)
    lip_wear = np.clip(lip_wear * (0.45 + n_mac * 0.95), 0.0, 0.85)
    base_s = base_s * (1.0 - lip_wear[:, :, None]) + bare_steel[None, None, :] * lip_wear[:, :, None]

    # Overlay razor-sharp 4K vector stencils
    st_s = _load_img_rgba(os.path.join(TEX_DIR, "stencil_skip_ochre_4k.png"), sz, sz)
    ht_s = _load_img_rgba(os.path.join(TEX_DIR, "height_skip_ochre_4k.png"), sz, sz)
    alb_s = _alpha_over(base_s, st_s) if st_s is not None else base_s
    paint_a = st_s[:, :, 3] if st_s is not None else np.zeros((sz, sz), dtype=np.float32)

    # Subtle lower Arcadia red-ochre dust splash on lower edge of TL/TR/BR (keeps MERIDIAN text super crisp!)
    lower_top_dust = np.clip((0.66 - v_lin) / 0.16, 0.0, 1.0) * top_mask
    lower_br_dust = np.clip((0.16 - v_lin) / 0.16, 0.0, 1.0) * br_mask
    dust_s = np.clip((lower_top_dust * 0.44 + lower_br_dust * 0.48) * (0.45 + n_mac * 0.95) * (1.0 - paint_a * 0.62), 0.0, 0.60)
    # Interior dust settles heavily in BL
    dust_s = np.clip(dust_s + bl_mask * (0.28 + n_mac * 0.28) * (1.0 - scour_mask), 0.0, 0.72)
    alb_s = alb_s * (1.0 - dust_s[:, :, None]) + mars_dust[None, None, :] * dust_s[:, :, None]

    # Height -> OpenGL Normal
    h_base = ht_s[:, :, 0] if ht_s is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_s = h_base + (n_mac - 0.5) * 0.08 + (v_str - 0.5) * (0.04 + 0.10 * bl_mask) + (h_str - 0.5) * 0.03
    nrm_s = _height_to_normal_gl(h_s, strength=3.4)

    # ORM (R=AO, G=Roughness, B=Metallic)
    ao_s = np.clip(0.92 + (h_base - 0.5) * 0.45 - dust_s * 0.14 - bl_mask * 0.08, 0.48, 1.0)
    rgh_s = np.clip(
        0.52 * (top_mask + br_mask) + 0.88 * bl_mask
        + (n_mac - 0.5) * 0.16 + dust_s * 0.36 - lip_wear * 0.24 - scour_mask * 0.42 + paint_a * 0.12,
        0.24, 0.96,
    )
    met_s = np.clip(
        0.16 * (top_mask + br_mask) + 0.08 * bl_mask
        + lip_wear * 0.72 + scour_mask * 0.68 - paint_a * 0.14 - dust_s * 0.14,
        0.02, 0.90,
    )
    orm_s = np.stack((ao_s, rgh_s, met_s), axis=-1)

    mats["skip_ochre"] = (
        _save_rgba_png(alb_s, os.path.join(TEX_DIR, "pbr_skip_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_s, os.path.join(TEX_DIR, "pbr_skip_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_s, os.path.join(TEX_DIR, "pbr_skip_ochre_nrm.png"), "Non-Color"),
    )
    del alb_s, orm_s, nrm_s, st_s, ht_s, base_s, ochre_col, int_col, n_mac, v_str, h_str

    # -----------------------------------------------------------------------
    # 2. Mat_Skateboard_Gunmetal_4K (4096 x 4096)
    #    TL (U 0..0.5, V 0.5..1): Side Structural Rail (400V STRUCTURAL PACK — NO STEP)
    #    TR (U 0.5..1, V 0.5..1): Top Deck Grid + ISO Callouts
    #    BL (U 0..0.5, V 0..0.5): General Dark Gunmetal Titanium (#30343A)
    #    BR (U 0.5..1, V 0..0.5): Multi-Trim Sub-Atlas:
    #       BR-TL (U 0.50..0.75, V 0.25..0.50): Brushed Bare Al/Ti (#9EA4AC) — bumper rails, ISO twist-locks, shafts
    #       BR-TR (U 0.75..1.00, V 0.25..0.50): Matte White Z-93 Thermal Coating (#DCDAD4) — radiator strips, NavCam
    #       BR-BL (U 0.50..0.75, V 0.00..0.25): Brushed Copper 500V DC Contacts + Gold Kapton MLI (#C4843C)
    #       BR-BR (U 0.75..1.00, V 0.00..0.25): Glossy Dark mm-Wave Radar Panels & HazCam/LiDAR Optics (#16181C)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Skateboard_Gunmetal_4K (4096x4096)...")
    sz = 4096
    n_g = _fbm_2d(1024, 1024, 8, 4, seed=211)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    br_str = _tile_noise_2d(1024, 256, 220, 14, seed=212)
    br_str = np.repeat(np.repeat(br_str, 4, axis=0), 16, axis=1)
    crinkle = _fbm_2d(512, 512, 24, 3, seed=213)
    crinkle = np.repeat(np.repeat(crinkle, 8, axis=0), 8, axis=1)
    grain_g = (n_g * 0.60 + br_str * 0.40 - 0.5) * 0.08

    # Default gunmetal dark anodized titanium (#30343A -> 0.19, 0.205, 0.23)
    alb_g = np.array([0.19, 0.205, 0.23], dtype=np.float32)[None, None, :] + grain_g[:, :, None]
    rgh_g = np.full((sz, sz), 0.46, dtype=np.float32) + grain_g * 1.3
    met_g = np.full((sz, sz), 0.66, dtype=np.float32)

    # Trim sub-quadrants inside BR (U >= 0.5, V < 0.5 -> pixel cols [2048..4096], rows [0..2048] bottom-up!)
    # Note: In Blender bottom-up array:
    #   V in [0.25, 0.50] -> rows [1024:2048]
    #   V in [0.00, 0.25] -> rows [0:1024]
    #   U in [0.50, 0.75] -> cols [2048:3072]
    #   U in [0.75, 1.00] -> cols [3072:4096]
    # BR-TL: Brushed Bare Aluminum / Titanium (#9EA4AC)
    alb_g[1024:2048, 2048:3072] = np.array([0.62, 0.645, 0.675], dtype=np.float32) + grain_g[1024:2048, 2048:3072, None] * 1.4
    rgh_g[1024:2048, 2048:3072] = 0.29 + grain_g[1024:2048, 2048:3072] * 1.1
    met_g[1024:2048, 2048:3072] = 0.88

    # BR-TR: Matte White Z-93 Thermal Radiator Coating (#DCDAD4)
    alb_g[1024:2048, 3072:4096] = np.array([0.85, 0.84, 0.81], dtype=np.float32) + (n_g[1024:2048, 3072:4096, None] - 0.5) * 0.05
    rgh_g[1024:2048, 3072:4096] = 0.78 + (n_g[1024:2048, 3072:4096] - 0.5) * 0.08
    met_g[1024:2048, 3072:4096] = 0.03

    # BR-BL: Brushed Copper 500V DC Charging Contacts & Crinkled Gold Kapton MLI (#C48238)
    alb_g[0:1024, 2048:3072] = np.array([0.78, 0.50, 0.22], dtype=np.float32) + (crinkle[0:1024, 2048:3072, None] - 0.5) * 0.14
    rgh_g[0:1024, 2048:3072] = 0.30 + (crinkle[0:1024, 2048:3072] - 0.5) * 0.16
    met_g[0:1024, 2048:3072] = 0.88

    # BR-BR: Dark Matte/Glossy mm-Wave Radar Dielectric Panel & HazCam / LiDAR Optics (#14171B)
    alb_g[0:1024, 3072:4096] = np.array([0.08, 0.095, 0.115], dtype=np.float32) + (n_g[0:1024, 3072:4096, None] - 0.5) * 0.03
    rgh_g[0:1024, 3072:4096] = 0.22
    met_g[0:1024, 3072:4096] = 0.18

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_skateboard_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_skateboard_4k.png"), sz, sz)
    if st_g is not None:
        alb_g = _alpha_over(alb_g, st_g)
        paint_g = st_g[:, :, 3]
    else:
        paint_g = np.zeros((sz, sz), dtype=np.float32)

    # Realistic Arcadia lower chassis Mars dust along bottom edge of TL (side rail skirt) & BL (under-frame)
    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    tl_d = np.clip((0.63 - v_lin) / 0.13, 0.0, 1.0) * ((v_lin >= 0.50) & (u_lin < 0.50)).astype(np.float32)
    bl_d = np.clip((0.20 - v_lin) / 0.20, 0.0, 1.0) * ((v_lin < 0.50) & (u_lin < 0.50)).astype(np.float32)
    dust_g = np.clip((tl_d * 0.44 + bl_d * 0.36) * (0.45 + n_g * 0.90) * (1.0 - paint_g * 0.65), 0.0, 0.56)
    alb_g = alb_g * (1.0 - dust_g[:, :, None]) + mars_dust[None, None, :] * dust_g[:, :, None]

    h_gb = ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_g = h_gb + grain_g * 0.45
    # Add crinkled foil normal relief inside Kapton/Copper quadrant (BR-BL)
    h_g[0:1024, 2048:3072] += (crinkle[0:1024, 2048:3072] - 0.5) * 0.28
    nrm_g = _height_to_normal_gl(h_g, strength=3.0)

    ao_g = np.clip(0.93 + (h_gb - 0.5) * 0.40 - dust_g * 0.14, 0.52, 1.0)
    rgh_g = np.clip(rgh_g + paint_g * 0.16 + dust_g * 0.44, 0.16, 0.95)
    met_g = np.clip(met_g - paint_g * 0.52 - dust_g * 0.58, 0.02, 0.92)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["skateboard"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_skateboard_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_skateboard_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_skateboard_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_g, br_str, crinkle

    # -----------------------------------------------------------------------
    # 3. Mat_Ti_SpringWheel_2K (2048 x 2048)
    #    NASA Glenn / Goodyear Open-Weave Titanium Spring-Mesh Tire + Dust-Caked Chevron Grousers
    #    Left half (U 0..0.5): Woven helical titanium spring-mesh wire pattern + dust trapped in weave
    #    Right half (U 0.5..1.0): Outer tire tread & grouser chevrons (polished Ti crests + heavy Mars dust!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Ti_SpringWheel_2K (2048x2048)...")
    sz = 2048
    n_w = _fbm_2d(512, 512, 10, 4, seed=311)
    n_w = np.repeat(np.repeat(n_w, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    # Woven spring wire pattern on left half (U < 0.5)
    diag1 = np.abs(np.sin((xx * 42.0 + yy * 42.0) * math.pi))
    diag2 = np.abs(np.sin((xx * 42.0 - yy * 42.0) * math.pi))
    wire_h = np.maximum(np.power(diag1, 0.45), np.power(diag2, 0.45))

    # Chevron tread pattern on right half (U >= 0.5)
    u_r = (xx - 0.5) * 2.0
    chev = np.sin((yy * 28.0 + np.abs(u_r - 0.5) * 6.0) * 2.0 * math.pi)
    tread_h = np.clip(0.5 + 0.5 * chev, 0.0, 1.0)
    # Blend helical micro-mesh underneath tread
    tread_h = np.clip(tread_h * 0.72 + wire_h * 0.28, 0.0, 1.0)

    is_right = (xx >= 0.5).astype(np.float32)
    h_w = wire_h * (1.0 - is_right) + tread_h * is_right
    h_w = np.clip(h_w + (n_w - 0.5) * 0.14, 0.0, 1.0)

    ti_wire = np.array([0.38, 0.40, 0.44], dtype=np.float32)[None, None, :]
    ti_bright = np.array([0.62, 0.64, 0.67], dtype=np.float32)[None, None, :]
    # Heavy Arcadia reddish-brown basalt dust caked into tire treads & spring valleys!
    dust_w = np.clip((1.0 - h_w) * 0.86 + 0.32 * is_right + (n_w - 0.5) * 0.24, 0.18, 0.92)
    crest_wear = np.clip((h_w - 0.76) * 3.4, 0.0, 1.0)
    alb_w = ti_wire * (1.0 - crest_wear[:, :, None]) + ti_bright * crest_wear[:, :, None]
    alb_w = alb_w * (1.0 - dust_w[:, :, None]) + mars_dust[None, None, :] * dust_w[:, :, None]

    nrm_w = _height_to_normal_gl(h_w, strength=3.6)
    ao_w = np.clip(0.42 + h_w * 0.58, 0.38, 1.0)
    # Matte dusty tread valleys (0.94) + satin brushed Ti wire crests (0.44) — zero wet-gloss highlight!
    rgh_w = np.clip(0.46 + dust_w * 0.50 - crest_wear * 0.08, 0.38, 0.96)
    met_w = np.clip(0.76 * (1.0 - dust_w * 0.92) + crest_wear * 0.12, 0.03, 0.84)
    orm_w = np.stack((ao_w, rgh_w, met_w), axis=-1)

    mats["spring_wheel"] = (
        _save_rgba_png(alb_w, os.path.join(TEX_DIR, "pbr_spring_wheel_alb.png"), "sRGB"),
        _save_rgba_png(orm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_nrm.png"), "Non-Color"),
    )
    del alb_w, orm_w, nrm_w, n_w, yy, xx

    # -----------------------------------------------------------------------
    # 4. Mat_Actuator_Bellows_CFRP_2K (2048 x 2048)
    #    Left half (U 0..0.5): Dark-Grey Pleated PTFE Accordion Dust Bellows (#3A3D42)
    #    Top-Right (U 0.5..1.0, V 0.5..1.0): Anodized Planetary Roller-Screw Barrel + Spec Band
    #    Bot-Right (U 0.5..1.0, V 0.0..0.5): Woven Matte Charcoal CFRP Twill (#22252A) for Sensor Mast
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Actuator_Bellows_CFRP_2K (2048x2048)...")
    sz = 2048
    n_a = _fbm_2d(512, 512, 8, 4, seed=411)
    n_a = np.repeat(np.repeat(n_a, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    # Pleated PTFE ridges along V on left half
    pleat = 0.5 + 0.5 * np.sin(yy * 24.0 * 2.0 * math.pi)
    # CFRP 2x2 twill weave on bottom-right
    twill_phase = (np.floor(xx * 180.0) + np.floor(yy * 180.0)) % 4.0
    cfrp_h = np.where(twill_phase < 2.0, 0.58 + 0.14 * np.sin(xx * 180.0 * math.pi), 0.42 + 0.14 * np.sin(yy * 180.0 * math.pi))

    alb_a = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_a = np.zeros((sz, sz), dtype=np.float32)
    met_a = np.zeros((sz, sz), dtype=np.float32)
    h_a = np.full((sz, sz), 0.5, dtype=np.float32)

    # Left half: PTFE bellows (cols 0:1024)
    dust_p = np.clip((1.0 - pleat[:, :1024]) * 0.45 * (0.5 + n_a[:, :1024]), 0.0, 0.42)
    ptfe_col = np.array([0.23, 0.245, 0.265], dtype=np.float32)[None, None, :] + (pleat[:, :1024, None] - 0.5) * 0.06
    alb_a[:, :1024] = ptfe_col * (1.0 - dust_p[:, :, None]) + mars_dust[None, None, :] * dust_p[:, :, None]
    rgh_a[:, :1024] = 0.62 + dust_p * 0.30
    met_a[:, :1024] = 0.04
    h_a[:, :1024] = pleat[:, :1024] * 0.8 + n_a[:, :1024] * 0.1

    # Top-Right: Anodized Roller-Screw Barrel (rows 1024:2048, cols 1024:2048)
    alb_a[1024:2048, 1024:2048] = np.array([0.27, 0.295, 0.33], dtype=np.float32) + (n_a[1024:2048, 1024:2048, None] - 0.5) * 0.06
    rgh_a[1024:2048, 1024:2048] = 0.36 + (n_a[1024:2048, 1024:2048] - 0.5) * 0.08
    met_a[1024:2048, 1024:2048] = 0.76
    h_a[1024:2048, 1024:2048] = 0.5 + (n_a[1024:2048, 1024:2048] - 0.5) * 0.08

    # Bottom-Right: Woven Matte CFRP (rows 0:1024, cols 1024:2048)
    alb_a[0:1024, 1024:2048] = np.array([0.13, 0.14, 0.16], dtype=np.float32) + (cfrp_h[0:1024, 1024:2048, None] - 0.5) * 0.09
    rgh_a[0:1024, 1024:2048] = 0.42 + (cfrp_h[0:1024, 1024:2048] - 0.5) * 0.12
    met_a[0:1024, 1024:2048] = 0.14
    h_a[0:1024, 1024:2048] = cfrp_h[0:1024, 1024:2048]

    st_a = _load_img_rgba(os.path.join(TEX_DIR, "stencil_actuator_2k.png"), sz, sz)
    ht_a = _load_img_rgba(os.path.join(TEX_DIR, "height_actuator_2k.png"), sz, sz)
    if st_a is not None:
        alb_a = _alpha_over(alb_a, st_a)
        pa = st_a[:, :, 3]
        rgh_a = np.clip(rgh_a + pa * 0.15, 0.20, 0.95)
        met_a = np.clip(met_a * (1.0 - pa * 0.75), 0.02, 0.85)
    if ht_a is not None:
        h_a[1024:2048, 1024:2048] = ht_a[1024:2048, 1024:2048, 0]

    nrm_a = _height_to_normal_gl(h_a, strength=3.2)
    ao_a = np.clip(0.68 + h_a * 0.32, 0.45, 1.0)
    orm_a = np.stack((ao_a, np.clip(rgh_a, 0.18, 0.96), np.clip(met_a, 0.02, 0.90)), axis=-1)

    mats["actuator_cfrp"] = (
        _save_rgba_png(alb_a, os.path.join(TEX_DIR, "pbr_actuator_alb.png"), "sRGB"),
        _save_rgba_png(orm_a, os.path.join(TEX_DIR, "pbr_actuator_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_a, os.path.join(TEX_DIR, "pbr_actuator_nrm.png"), "Non-Color"),
    )
    del alb_a, orm_a, nrm_a, st_a, ht_a, n_a, yy, xx

    # -----------------------------------------------------------------------
    # 5. Mat_BasaltLoad_2K (2048 x 2048 — Real CC0 Scanned Mars Basalt + Gravel Regolith!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_BasaltLoad_2K (CC0 Mars Basalt + Gravel Regolith)...")
    sz = 2048
    b_alb = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_albedo.jpg"), sz, sz)
    b_nrm = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_normal.png"), sz, sz)
    b_rah = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_rough_ao_height.png"), sz, sz)
    g_alb = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_albedo.jpg"), sz, sz)
    g_nrm = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_normal.png"), sz, sz)
    g_rah = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_rough_ao_height.png"), sz, sz)

    n_b = _fbm_2d(512, 512, 10, 4, seed=511)
    n_b = np.repeat(np.repeat(n_b, 4, axis=0), 4, axis=1)

    if b_alb is not None and g_alb is not None:
        mix_w = np.clip((n_b - 0.25) * 1.8, 0.15, 0.85)[:, :, None]
        # Dark freshly-excavated Arcadia basalt gravel & cobbles (slightly darker than oxidized surface sand!)
        alb_b = (b_alb[:, :, :3] * mix_w + g_alb[:, :, :3] * (1.0 - mix_w)) * np.array([0.74, 0.64, 0.58], dtype=np.float32)
        nrm_b = (b_nrm[:, :, :3] * mix_w + g_nrm[:, :, :3] * (1.0 - mix_w)) if (b_nrm is not None and g_nrm is not None) else _height_to_normal_gl(n_b, 3.0)
        rgh_b = (b_rah[:, :, 0] * mix_w[:, :, 0] + g_rah[:, :, 0] * (1.0 - mix_w[:, :, 0])) if (b_rah is not None and g_rah is not None) else np.full((sz, sz), 0.92, dtype=np.float32)
        ao_b = (b_rah[:, :, 1] * mix_w[:, :, 0] + g_rah[:, :, 1] * (1.0 - mix_w[:, :, 0])) if (b_rah is not None and g_rah is not None) else np.full((sz, sz), 0.82, dtype=np.float32)
    else:
        alb_b = np.array([0.28, 0.21, 0.17], dtype=np.float32)[None, None, :] + (n_b[:, :, None] - 0.5) * 0.16
        nrm_b = _height_to_normal_gl(n_b, 3.2)
        rgh_b = np.full((sz, sz), 0.93, dtype=np.float32)
        ao_b = np.clip(0.65 + n_b * 0.35, 0.45, 1.0)

    # Fine iron-oxide dust pockets in basalt crevices
    dust_b = np.clip((1.0 - ao_b) * 0.65 + (n_b - 0.45) * 0.25, 0.08, 0.52)
    alb_b = alb_b * (1.0 - dust_b[:, :, None]) + mars_dust[None, None, :] * dust_b[:, :, None]
    orm_b = np.stack((np.clip(ao_b, 0.38, 1.0), np.clip(rgh_b * 0.92 + 0.08, 0.78, 0.98), np.full((sz, sz), 0.03, dtype=np.float32)), axis=-1)

    mats["basalt_load"] = (
        _save_rgba_png(alb_b, os.path.join(TEX_DIR, "pbr_basalt_load_alb.png"), "sRGB"),
        _save_rgba_png(orm_b, os.path.join(TEX_DIR, "pbr_basalt_load_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_b, os.path.join(TEX_DIR, "pbr_basalt_load_nrm.png"), "Non-Color"),
    )
    del alb_b, orm_b, nrm_b, n_b

    return mats


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN PBR MATERIAL BUILDER (6 MATERIALS <= 8 BUDGET!)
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

    # Subtle non-neon industrial aerospace amber LED beacon / corner clearance light material
    mat_emiss = bpy.data.materials.new(name="Mat_Amber_Beacon")
    mat_emiss.use_nodes = True
    nt = mat_emiss.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.58, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.10, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.6

    return {
        "skip_ochre": make_pbr("Mat_Skip_Ochre_4K", "skip_ochre", normal_str=1.05),
        "skateboard": make_pbr("Mat_Skateboard_Gunmetal_4K", "skateboard", normal_str=1.0),
        "spring_wheel": make_pbr("Mat_Ti_SpringWheel_2K", "spring_wheel", normal_str=1.15),
        "actuator_cfrp": make_pbr("Mat_Actuator_Bellows_CFRP_2K", "actuator_cfrp", normal_str=1.1),
        "basalt_load": make_pbr("Mat_BasaltLoad_2K", "basalt_load", normal_str=1.2),
        "beacon": mat_emiss,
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
    # Compute local bounds of this primitive for clean normalized box UV projection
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

    # Clean cylindrical UV mapping along axis (U=circumference, V=length)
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
            vt = np.clip((loc.z / length) + 0.5, 0.0, 1.0)
            lp[uv_layer].uv = (u0 + ang * du, v0_uv + float(vt) * dv)
    return faces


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


def add_lofted_prism(
    bm: bmesh.types.BMesh,
    rings_g: list[list[tuple[float, float, float]]],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_bottom: bool = False,
    cap_top: bool = False,
    flip_normals: bool = False,
) -> list:
    """Lofts a sequence of closed 4-or-N-vertex horizontal rings into a faceted aerospace shell."""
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
            f.smooth = False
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
    # Triangulate cleanly before export so glTF computes 100% clean MikkTSpace tangents with ZERO warnings!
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
    obj.empty_display_size = 0.12
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    if rot_eul is not None:
        obj.rotation_mode = "YXZ"
        obj.rotation_euler = rot_eul
    return obj


# ---------------------------------------------------------------------------
# NASA GLENN OPEN-WEAVE TITANIUM SPRING-MESH WHEEL BUILDER
#   OD = 0.840 m (R = 0.420 m exact!), W = 0.340 m, bottom flush y = 0.000 m!
# ---------------------------------------------------------------------------
def build_spring_wheel_mesh(bm: bmesh.types.BMesh, m_idx: dict, side_sign: float) -> None:
    """Builds a crisp, authentic NASA Glenn non-pneumatic Ti spring-mesh wheel centered at (0,0,0), rolling around X."""
    uv_al = (0.52, 0.27, 0.73, 0.48)       # Brushed bare Ti/Al in skateboard trim atlas
    uv_gun = (0.04, 0.04, 0.46, 0.46)      # Dark gunmetal
    uv_mesh = (0.02, 0.02, 0.48, 0.98)     # Woven titanium spring-mesh
    uv_tread = (0.52, 0.02, 0.98, 0.98)    # Dust-caked chevron tire tread

    r_outer_tread = 0.420   # EXACT 0.840 m OD -> centered at y=0.420 touches y=0.000 m!
    r_carcass_out = 0.406
    r_carcass_in = 0.376
    r_hub_rim = 0.205
    w_half = 0.170          # EXACT 0.340 m width!

    # 1. Central machined aluminum/titanium wheel hub drum + bolted outboard hubcap
    add_cyl_between(bm, (-0.135, 0.0, 0.0), (+0.135, 0.0, 0.0), 0.185, 0.185, 24, m_idx["skateboard"], uv_al)
    # Recessed dark hub motor flange ring & 8 hex lug bolts on outboard face
    ob_x = side_sign * 0.138
    add_cyl_between(bm, (side_sign * 0.115, 0.0, 0.0), (side_sign * 0.152, 0.0, 0.0), 0.125, 0.105, 20, m_idx["skateboard"], uv_gun)
    add_cyl_between(bm, (side_sign * 0.148, 0.0, 0.0), (side_sign * 0.166, 0.0, 0.0), 0.068, 0.056, 16, m_idx["skateboard"], uv_al)
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        by = math.cos(ang) * 0.148
        bz = math.sin(ang) * 0.148
        add_cyl_between(bm, (ob_x, by, bz), (ob_x + side_sign * 0.016, by, bz), 0.012, 0.012, 6, m_idx["skateboard"], uv_al)

    # 2. Inner & Outer spring-retaining titanium bead rings (R = 0.205 m AND R = 0.376 m on both sidewalls!)
    for sx in (-0.148, +0.148):
        n_seg = 22
        for i in range(n_seg):
            a0 = i * 2.0 * math.pi / n_seg
            a1 = (i + 1) * 2.0 * math.pi / n_seg
            p0 = (sx, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p1 = (sx, math.cos(a1) * r_hub_rim, math.sin(a1) * r_hub_rim)
            add_cyl_between(bm, p0, p1, 0.013, 0.013, 5, m_idx["skateboard"], uv_al, cap_ends=False)
            q0 = (sx * 1.05, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            q1 = (sx * 1.05, math.cos(a1) * r_carcass_in, math.sin(a1) * r_carcass_in)
            add_cyl_between(bm, q0, q1, 0.011, 0.011, 5, m_idx["skateboard"], uv_al, cap_ends=False)

    # 3. 10 radial structural hub spokes + REAL 3D NASA Glenn criss-cross open-weave titanium spring mesh!
    n_spokes = 10
    for k in range(n_spokes):
        a0 = k * 2.0 * math.pi / n_spokes
        a_out = a0 + 0.16
        for sx in (-0.115, +0.115):
            p_in = (sx, math.cos(a0) * 0.180, math.sin(a0) * 0.180)
            p_mid = (sx * 1.18, math.cos(a_out) * 0.295, math.sin(a_out) * 0.295)
            p_rim = (sx * 1.24, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            add_cyl_between(bm, p_in, p_mid, 0.011, 0.010, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)
            add_cyl_between(bm, p_mid, p_rim, 0.010, 0.010, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)

    # Open-weave helical titanium wire criss-cross lattice across BOTH sidewalls (unmistakable NASA Glenn silhouette!)
    n_weave = 18
    for sx_w in (-0.154, +0.154):
        for k in range(n_weave):
            a0 = k * 2.0 * math.pi / n_weave
            a_cw = a0 + 0.44
            a_ccw = a0 - 0.44
            p_in = (sx_w * 0.93, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p_cw = (sx_w, math.cos(a_cw) * r_carcass_in, math.sin(a_cw) * r_carcass_in)
            p_ccw = (sx_w, math.cos(a_ccw) * r_carcass_in, math.sin(a_ccw) * r_carcass_in)
            add_cyl_between(bm, p_in, p_cw, 0.0065, 0.0065, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)
            add_cyl_between(bm, p_in, p_ccw, 0.0065, 0.0065, 4, m_idx["spring_wheel"], uv_mesh, cap_ends=False)

    # 4. Outer woven titanium spring-mesh carcass ring (hollow torus band R = 0.376 .. 0.406, W = 0.340 m)
    n_circ = 32
    uv_layer = bm.loops.layers.uv.verify()
    # Cross-section profile of tire carcass around circumference (6-point crowned aerospace tire band)
    prof = [
        (-w_half, r_carcass_in),
        (-w_half, r_carcass_out - 0.010),
        (-w_half + 0.028, r_carcass_out),
        (+w_half - 0.028, r_carcass_out),
        (+w_half, r_carcass_out - 0.010),
        (+w_half, r_carcass_in),
    ]
    n_p = len(prof)
    ring_vs = []
    for i in range(n_circ):
        ang = i * 2.0 * math.pi / n_circ
        ca, sa = math.cos(ang), math.sin(ang)
        rv = []
        for px, pr in prof:
            rv.append(bm.verts.new(gvec(px, ca * pr, sa * pr)))
        ring_vs.append(rv)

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
            # Outer crown uses tread half (0.52..0.98), sidewalls/inner use wire mesh half (0.02..0.48)
            if p in (1, 2, 3):
                u_a = 0.52 + ((p - 1) / 3.0) * 0.46
                u_b = 0.52 + ((p) / 3.0) * 0.46
            else:
                u_a = 0.04 + (p / n_p) * 0.40
                u_b = 0.04 + ((p + 1) / n_p) * 0.40
            uvs = [(u_a, v_uv0), (u_b, v_uv0), (u_b, v_uv1), (u_a, v_uv1)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv

    # 5. 24 Alternating Chevron Titanium Grouser Cleats cleanly flush into tire shoulder, reaching EXACT R = 0.420 m!
    #    (Cleats sit strictly at theta=k*pi/12 so k=12 is at theta=pi -> y=-0.420 -> world y=0.000 m!)
    n_grousers = 24
    for k in range(n_grousers):
        ang = k * (2.0 * math.pi / n_grousers)
        for half_s in (-1.0, 1.0):
            x_in = half_s * 0.012
            x_out = half_s * (w_half - 0.022)  # tucked cleanly flush inside tire shoulder bevel!
            ang_in = ang
            ang_out = ang + 0.085
            r_in = r_outer_tread - 0.008       # crest EXACT 0.420 m!
            r_out = r_outer_tread - 0.014      # tapers smoothly into shoulder bevel -> ZERO pokey ends!
            p0 = (x_in, math.cos(ang_in) * r_in, math.sin(ang_in) * r_in)
            p1 = (x_out, math.cos(ang_out) * r_out, math.sin(ang_out) * r_out)
            add_cyl_between(bm, p0, p1, 0.008, 0.006, 4, m_idx["spring_wheel"], uv_tread, cap_ends=True, smooth=False)


# ---------------------------------------------------------------------------
# MAIN BUILDER: CON-HAUL-01 (Rev 2.1)
# ---------------------------------------------------------------------------
def build_con_haul_01() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = build_pbr_texture_suite()
    mats = create_materials(tex_suite)
    mat_keys = ["skip_ochre", "skateboard", "spring_wheel", "actuator_cfrp", "basalt_load", "beacon"]
    mat_list = [mats[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    # UV atlas shorthand rects (u0, v0, u1, v1)
    UV_SKIP_STENCIL = (0.01, 0.51, 0.49, 0.99)
    UV_SKIP_PLATE   = (0.52, 0.52, 0.98, 0.94)
    UV_SKIP_LIP     = (0.52, 0.94, 0.98, 0.995)  # Scratched bare-metal top rim lip!
    UV_SKIP_INT     = (0.02, 0.02, 0.48, 0.48)   # Matte dark basalt-scoured interior
    UV_SKIP_REAR    = (0.51, 0.01, 0.99, 0.49)   # Rear scow caution band

    UV_SKATE_SIDE   = (0.01, 0.51, 0.49, 0.99)   # 400V STRUCTURAL PACK — NO STEP
    UV_SKATE_TOP    = (0.52, 0.52, 0.98, 0.98)   # Top structural deck
    UV_SKATE_GUN    = (0.03, 0.03, 0.47, 0.47)   # General dark gunmetal titanium
    UV_TRIM_AL      = (0.52, 0.27, 0.73, 0.48)   # Brushed bare aerospace Al/Ti
    UV_TRIM_Z93     = (0.77, 0.27, 0.98, 0.48)   # Matte-white Z-93 thermal coating
    UV_TRIM_COPPER  = (0.52, 0.02, 0.73, 0.23)   # Copper 500V DC charge dock & Gold Kapton MLI
    UV_TRIM_RADAR   = (0.77, 0.02, 0.98, 0.23)   # Dark mm-wave radar & HazCam/LiDAR optics

    UV_ACT_BELLOWS  = (0.02, 0.02, 0.48, 0.98)   # Pleated dark-grey PTFE bellows
    UV_ACT_BARREL   = (0.52, 0.52, 0.98, 0.98)   # Anodized roller-screw barrel + spec band
    UV_ACT_CFRP     = (0.52, 0.02, 0.98, 0.48)   # Woven matte charcoal CFRP mast

    # =========================================================================
    # ROOT NODE: CON_HAUL_01_Root (0, 0, 0 ground flush, +Z forward, +Y up)
    # =========================================================================
    root_obj = make_empty("CON_HAUL_01_Root", None, (0.0, 0.0, 0.0))

    # =========================================================================
    # 1. EV_Skateboard_Slab (Razor-thin 0.26 m structural Li-ion battery slab)
    #    y in [0.360, 0.620 m], L = 3.400 m (z in [-1.70, +1.70 m])
    #    Includes recessed twin armored actuator pockets @ x=+-0.56, z in [-0.72, -0.10]!
    # =========================================================================
    print("[GEO] Building EV_Skateboard_Slab (structural pack, actuator pockets, ISO twist-locks, wishbones)...")
    bm_sk = bmesh.new()

    # --- 1A. Sculpted Central Battery Slab AROUND Twin Recessed Actuator Pockets ---
    # Central battery core (x in [-0.46, +0.46], z in [-0.72, +0.72], y in [0.36, 0.62])
    add_box(bm_sk, (0.0, 0.49, 0.0), (0.92, 0.26, 1.44), m_idx["skateboard"], UV_SKATE_TOP, bevel=0.016)
    # Front-side wide battery wings ahead of pockets (z in [-0.10, +0.72], x in [+-0.46, +-0.82])
    for sx in (-1.0, 1.0):
        add_box(bm_sk, (sx * 0.64, 0.49, +0.31), (0.36, 0.26, 0.82), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.016)
        # Outer armored side rail walls flanking actuator pockets (z in [-0.72, -0.10], x in [+-0.66, +-0.82])
        add_box(bm_sk, (sx * 0.74, 0.49, -0.41), (0.16, 0.26, 0.62), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.014)
        # Armored recessed actuator pocket floor (y in [0.352, 0.366], z in [-0.74, -0.10], x in [+-0.46, +-0.66])
        add_box(bm_sk, (sx * 0.56, 0.359, -0.42), (0.21, 0.016, 0.64), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.003)
        # Pocket interior side cheek stiffeners
        add_box(bm_sk, (sx * 0.465, 0.49, -0.41), (0.018, 0.24, 0.62), m_idx["skateboard"], UV_TRIM_AL, bevel=0.002)
        add_box(bm_sk, (sx * 0.655, 0.49, -0.41), (0.018, 0.24, 0.62), m_idx["skateboard"], UV_TRIM_AL, bevel=0.002)
        # Forged Lower Double-Shear Actuator Clevis Ears at EXACT (sx*0.560, 0.400, -0.250)!
        for dx_ear in (-0.044, +0.044):
            add_box(bm_sk, (sx * 0.56 + dx_ear, 0.402, -0.250), (0.022, 0.072, 0.082), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
        # Stainless Ø 42 mm lower clevis pin
        add_cyl_between(bm_sk, (sx * 0.56 - 0.064, 0.400, -0.250), (sx * 0.56 + 0.064, 0.400, -0.250), 0.021, 0.021, 14, m_idx["skateboard"], UV_TRIM_AL)

        # Brushed aluminum upper & lower side crash rails spanning z in [-0.70, +0.70] at x = +-0.82 m
        add_box(bm_sk, (sx * 0.815, 0.605, 0.0), (0.036, 0.028, 1.40), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)
        add_box(bm_sk, (sx * 0.815, 0.375, 0.0), (0.036, 0.028, 1.40), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)

        # Crisp Side Structural Rail Stencil Panel ("400V STRUCTURAL PACK — NO STEP") on BOTH flanks!
        # Port (+X): viewer looking from +X sees +Z on LEFT, -Z on RIGHT!
        # Stbd (-X): viewer looking from -X sees -Z on LEFT, +Z on RIGHT!
        x_st = sx * 0.822
        if sx > 0:
            add_stencil_quad(bm_sk, (x_st, 0.392, +0.66), (x_st, 0.392, -0.66), (x_st, 0.588, -0.66), (x_st, 0.588, +0.66), (1, 0, 0), m_idx["skateboard"], UV_SKATE_SIDE)
        else:
            add_stencil_quad(bm_sk, (x_st, 0.392, -0.66), (x_st, 0.392, +0.66), (x_st, 0.588, +0.66), (x_st, 0.588, -0.66), (-1, 0, 0), m_idx["skateboard"], UV_SKATE_SIDE)

        # Flush Side Dry-Mate 500V DC Auto-Charging Contact Dock tucked cleanly in LOWER center bay
        # (y in [0.408, 0.478], z in [-0.115, +0.115]) -> 100% BELOW "400V STRUCTURAL PACK — NO STEP" text!
        add_box(bm_sk, (sx * 0.824, 0.443, 0.0), (0.012, 0.068, 0.220), m_idx["skateboard"], UV_TRIM_RADAR, bevel=0.003)
        for dz_c in (-0.050, +0.050):
            add_box(bm_sk, (sx * 0.830, 0.443, dz_c), (0.008, 0.044, 0.074), m_idx["skateboard"], UV_TRIM_COPPER, bevel=0.002)
        for dz_p in (-0.095, +0.095):
            add_cyl_between(bm_sk, (sx * 0.822, 0.443, dz_p), (sx * 0.836, 0.443, dz_p), 0.007, 0.005, 8, m_idx["skateboard"], UV_TRIM_AL)

        # Thin Matte-White Z-93 Thermal Radiator Perimeter Strips flush on top deck (mid & front bay!)
        add_box(bm_sk, (sx * 0.74, 0.621, +0.32), (0.09, 0.006, 0.68), m_idx["skateboard"], UV_TRIM_Z93)
        add_box(bm_sk, (sx * 0.36, 0.621, 0.0), (0.12, 0.006, 1.32), m_idx["skateboard"], UV_TRIM_Z93)
        add_box(bm_sk, (sx * 0.32, 0.612, +1.18), (0.18, 0.008, 0.52), m_idx["skateboard"], UV_TRIM_Z93, bevel=0.002)

    # Front Deck Aerospace Avionics Coldplate Access Hatch + Tie-Down T-Slot Rails (z in [+0.86, +1.48])
    add_box(bm_sk, (0.0, 0.614, +1.18), (0.34, 0.012, 0.44), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
    add_box(bm_sk, (0.0, 0.618, +1.18), (0.28, 0.008, 0.36), m_idx["skateboard"], UV_TRIM_AL, bevel=0.002)
    for sx_t in (-0.48, +0.48):
        add_box(bm_sk, (sx_t, 0.614, +1.15), (0.036, 0.012, 0.72), m_idx["skateboard"], UV_TRIM_AL, bevel=0.002)

    # Gold Kapton MLI belly thermal shield + perforated titanium skid bars underneath (y = 0.358 m)
    add_box(bm_sk, (0.0, 0.362, 0.0), (0.86, 0.010, 1.38), m_idx["skateboard"], UV_TRIM_COPPER)
    for sk_x in (-0.36, 0.0, +0.36):
        add_box(bm_sk, (sk_x, 0.354, 0.0), (0.045, 0.012, 1.44), m_idx["skateboard"], UV_TRIM_AL, bevel=0.003)

    # --- 1B. Narrowed Front & Rear Wheel-Bay Necks + Chamfered Crash Bumpers (z = +-1.70 m EXACT!) ---
    # Front neck: z in [+0.72, +1.58], x in [-0.54, +0.54] (leaves 240 mm inboard of +-0.78 tires!)
    add_box(bm_sk, (0.0, 0.49, +1.15), (1.08, 0.24, 0.86), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.018)
    # Rear neck: z in [-0.88, -0.72] narrow x in [-0.46, +0.46] to give actuator pockets open aft clearance,
    # then z in [-1.58, -0.86] x in [-0.54, +0.54] supporting rear suspension & hinge pedestals!
    add_box(bm_sk, (0.0, 0.49, -0.80), (0.90, 0.24, 0.20), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.014)
    add_box(bm_sk, (0.0, 0.49, -1.22), (1.08, 0.24, 0.72), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.018)

    # 45-deg structural corner transition gussets from central slab (+-0.82) to wheel-bay necks (+-0.54)
    for sz_end in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            add_box(bm_sk, (sx * 0.64, 0.49, sz_end * 0.76), (0.28, 0.23, 0.18), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.012, rot_euler_g=(0.0, sx * sz_end * -35.0, 0.0))

    # Front & Rear Chamfered Bumper Assemblies (z in [+-1.56, +-1.70], x in [-0.62, +0.62])
    for sz_end in (-1.0, 1.0):
        # Main bumper housing
        add_box(bm_sk, (0.0, 0.49, sz_end * 1.62), (1.20, 0.22, 0.14), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.016)
        # Brushed bare aluminum upper & lower chamfered bumper crash rails reaching EXACT z = +-1.700 m!
        add_box(bm_sk, (0.0, 0.585, sz_end * 1.65), (1.22, 0.032, 0.098), m_idx["skateboard"], UV_TRIM_AL, bevel=0.008)
        add_box(bm_sk, (0.0, 0.395, sz_end * 1.65), (1.22, 0.032, 0.098), m_idx["skateboard"], UV_TRIM_AL, bevel=0.008)
        # Central Flush Black mm-Wave Radar Bumper Plate
        add_box(bm_sk, (0.0, 0.490, sz_end * 1.692), (0.48, 0.115, 0.014), m_idx["skateboard"], UV_TRIM_RADAR, bevel=0.003)
        add_box(bm_sk, (0.0, 0.490, sz_end * 1.686), (0.51, 0.132, 0.012), m_idx["skateboard"], UV_TRIM_AL, bevel=0.002)

        # 2x Flush Recessed Corner HazCams + Low-Profile Amber Corner LED Strips per end (4x total!)
        for sx in (-1.0, 1.0):
            # Angled corner bumper cap housing HazCam
            add_box(bm_sk, (sx * 0.57, 0.490, sz_end * 1.62), (0.12, 0.19, 0.12), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.014, rot_euler_g=(0.0, sx * sz_end * 32.0, 0.0))
            # Recessed HazCam dark bezel & glossy optical lens (angled slightly downward for rock/trench view)
            add_box(bm_sk, (sx * 0.46, 0.490, sz_end * 1.690), (0.11, 0.082, 0.016), m_idx["skateboard"], UV_TRIM_RADAR, bevel=0.003)
            add_cyl_between(bm_sk, (sx * 0.46, 0.490, sz_end * 1.685), (sx * 0.46, 0.482, sz_end * 1.701), 0.024, 0.020, 12, m_idx["skateboard"], UV_TRIM_RADAR)
            add_cyl_between(bm_sk, (sx * 0.46, 0.490, sz_end * 1.684), (sx * 0.46, 0.485, sz_end * 1.696), 0.030, 0.030, 12, m_idx["skateboard"], UV_TRIM_AL)
            # Flush Amber LED marker strip next to HazCam
            add_box(bm_sk, (sx * 0.34, 0.490, sz_end * 1.693), (0.085, 0.030, 0.010), m_idx["beacon"], (0.1, 0.1, 0.9, 0.9), bevel=0.002)
            # Tow / tie-down shackle ring under bumper
            add_box(bm_sk, (sx * 0.44, 0.370, sz_end * 1.61), (0.032, 0.055, 0.075), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)

    # --- 1C. 4x EXPOSED FORGED TITANIUM ISO CORNER TWIST-LOCK CASTINGS (+-0.76, 0.62, +-0.66 m!) ---
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            cx, cz = sx * 0.76, sz * 0.66
            # Heavy forged ISO corner casting block bolted to skateboard deck corner
            add_box(bm_sk, (cx, 0.618, cz), (0.125, 0.058, 0.125), m_idx["skateboard"], UV_TRIM_AL, bevel=0.008)
            # Chamfered upper ISO twist-lock alignment cone engaging SkipFrame_Base
            add_cyl_between(bm_sk, (cx, 0.640, cz), (cx, 0.688, cz), 0.032, 0.018, 10, m_idx["skateboard"], UV_TRIM_AL)
            # Exposed outboard manual/motorized twist-lock cam lever (ochre safety tip!)
            add_cyl_between(bm_sk, (cx, 0.618, cz), (cx + sx * 0.088, 0.618, cz), 0.011, 0.011, 8, m_idx["skateboard"], UV_TRIM_AL)
            add_box(bm_sk, (cx + sx * 0.092, 0.618, cz), (0.024, 0.028, 0.044), m_idx["skip_ochre"], UV_SKIP_PLATE, bevel=0.004)
            # 4 corner retention bolts on casting flange
            for bx in (-0.044, +0.044):
                for bz in (-0.044, +0.044):
                    add_cyl_between(bm_sk, (cx + bx, 0.642, cz + bz), (cx + bx, 0.654, cz + bz), 0.007, 0.007, 6, m_idx["skateboard"], UV_SKATE_GUN)

    # Secondary front/rear deck alignment shear-pads (x=+-0.48, z=+-1.46)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm_sk, (sx * 0.46, 0.616, sz * 1.46), (0.095, 0.024, 0.110), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)

    # --- 1D. 4x INDEPENDENT DOUBLE-WISHBONE SUSPENSION ARMS & LEVELING STRUTS ---
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            wz = sz * 1.22
            # Chassis mounting clevis ears at x = sx * 0.54
            for dy_c in (0.565, 0.395):
                for dz_c in (-0.17, +0.17):
                    add_box(bm_sk, (sx * 0.545, dy_c, wz + dz_c), (0.045, 0.042, 0.036), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
            # Upper & Lower A-Arm titanium wishbone tubes reaching knuckle (x = sx * 0.805)
            p_kn_up = (sx * 0.805, 0.560, wz)
            p_kn_lo = (sx * 0.805, 0.385, wz)
            for dz_a in (-0.165, +0.165):
                add_cyl_between(bm_sk, (sx * 0.54, 0.565, wz + dz_a), p_kn_up, 0.017, 0.015, 8, m_idx["skateboard"], UV_SKATE_GUN)
                add_cyl_between(bm_sk, (sx * 0.54, 0.395, wz + dz_a), p_kn_lo, 0.019, 0.016, 8, m_idx["skateboard"], UV_SKATE_GUN)
            # Angled active ride-leveling damper strut + pleated boot between upper chassis & lower A-arm
            p_st_top = (sx * 0.55, 0.595, wz)
            p_st_bot = (sx * 0.74, 0.400, wz)
            add_cyl_between(bm_sk, p_st_top, ((p_st_top[0] + p_st_bot[0]) * 0.5, (p_st_top[1] + p_st_bot[1]) * 0.5, wz), 0.032, 0.032, 10, m_idx["actuator_cfrp"], UV_ACT_BARREL)
            add_cyl_between(bm_sk, ((p_st_top[0] + p_st_bot[0]) * 0.5, (p_st_top[1] + p_st_bot[1]) * 0.5, wz), p_st_bot, 0.024, 0.024, 10, m_idx["actuator_cfrp"], UV_ACT_BELLOWS)
            # Armored HV flex conduit to in-wheel hub motor
            add_cyl_between(bm_sk, (sx * 0.54, 0.48, wz - sz * 0.07), (sx * 0.79, 0.44, wz - sz * 0.04), 0.012, 0.012, 6, m_idx["actuator_cfrp"], UV_ACT_BELLOWS)

    skateboard_obj = finalize_mesh_obj("EV_Skateboard_Slab", bm_sk, mat_list, root_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 2. 4x STEERED SPRING-MESH WHEELS (WheelSteer_FL/FR/RL/RR -> SpringWheel_*)
    #    Centered EXACTLY at (x=+-0.950, y=0.420, z=+-1.220) -> bottom y = 0.000 m!
    # =========================================================================
    print("[GEO] Building 4x Steered NASA Glenn Titanium Spring-Mesh Wheels (OD 0.84 m x W 0.34 m)...")
    wheel_specs = [
        ("FL", +0.950, +1.220, +1.0),
        ("FR", -0.950, +1.220, -1.0),
        ("RL", +0.950, -1.220, +1.0),
        ("RR", -0.950, -1.220, -1.0),
    ]
    for code, wx, wz, side_s in wheel_specs:
        # WheelSteer_* knuckle + sealed harmonic steering drive + in-wheel traction motor housing
        bm_kn = bmesh.new()
        inb_x = -side_s * 0.145  # inboard relative to wheel center (+-0.95 -> +-0.805)
        # Vertical kingpin steering upright yoke
        add_box(bm_kn, (inb_x, +0.055, 0.0), (0.068, 0.215, 0.088), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.008)
        # Top sealed harmonic steering drive actuator cap
        add_cyl_between(bm_kn, (inb_x, +0.145, 0.0), (inb_x, +0.215, 0.0), 0.046, 0.042, 14, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_kn, (inb_x, +0.215, 0.0), (inb_x, +0.232, 0.0), 0.036, 0.032, 12, m_idx["skip_ochre"], UV_SKIP_PLATE)
        # Lower ball-joint clevis
        add_cyl_between(bm_kn, (inb_x, -0.055, 0.0), (inb_x, -0.015, 0.0), 0.032, 0.036, 10, m_idx["skateboard"], UV_TRIM_AL)
        # Horizontal spindle axle housing into sealed in-wheel hub motor
        add_cyl_between(bm_kn, (inb_x, 0.0, 0.0), (-side_s * 0.05, 0.0, 0.0), 0.082, 0.115, 16, m_idx["skateboard"], UV_SKATE_GUN)
        steer_obj = finalize_mesh_obj(f"WheelSteer_{code}", bm_kn, mat_list, skateboard_obj, (wx, 0.420, wz))

        # SpringWheel_* child rotating around X
        bm_wh = bmesh.new()
        build_spring_wheel_mesh(bm_wh, m_idx, side_s)
        finalize_mesh_obj(f"SpringWheel_{code}", bm_wh, mat_list, steer_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 3. SensorMast_Folding (Pivot: +0.540, 0.620, +1.630 m -> 130 mm clear ahead of skip nose!)
    # =========================================================================
    print("[GEO] Building SensorMast_Folding (CFRP stalk + Z-93 Stereo NavCam + LiDAR puck + strobe)...")
    bm_ms = bmesh.new()
    # Folding hinge clevis bracket mounted on front-port bumper deck corner
    add_box(bm_ms, (0.0, 0.022, 0.0), (0.072, 0.044, 0.072), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
    add_cyl_between(bm_ms, (-0.044, 0.032, 0.0), (+0.044, 0.032, 0.0), 0.011, 0.011, 10, m_idx["skateboard"], UV_TRIM_AL)
    # Slender woven matte CFRP cylindrical mast stalk (y_local = 0.04 .. 1.02 -> world y = 0.66 .. 1.64 m!)
    add_cyl_between(bm_ms, (0.0, 0.035, 0.0), (0.0, 1.010, 0.0), 0.019, 0.016, 12, m_idx["actuator_cfrp"], UV_ACT_CFRP)
    # Machined aluminum collar bands & telemetry micro-cable along mast
    for my in (0.28, 0.62, 0.94):
        add_cyl_between(bm_ms, (0.0, my - 0.014, 0.0), (0.0, my + 0.014, 0.0), 0.022, 0.022, 12, m_idx["skateboard"], UV_TRIM_AL)
    add_cyl_between(bm_ms, (0.0, 0.04, -0.022), (0.0, 0.99, -0.020), 0.0045, 0.0045, 6, m_idx["actuator_cfrp"], UV_ACT_BELLOWS)
    # Compact Matte-White Z-93 Stereo NavCam optical bar (y_local = 1.015 -> world y = 1.635 m)
    add_box(bm_ms, (0.0, 1.025, +0.012), (0.168, 0.054, 0.068), m_idx["skateboard"], UV_TRIM_Z93, bevel=0.008)
    for dx_cam in (-0.052, +0.052):
        add_cyl_between(bm_ms, (dx_cam, 1.025, +0.040), (dx_cam, 1.025, +0.054), 0.016, 0.014, 12, m_idx["skateboard"], UV_TRIM_RADAR)
        add_cyl_between(bm_ms, (dx_cam, 1.025, +0.038), (dx_cam, 1.025, +0.048), 0.020, 0.020, 12, m_idx["skateboard"], UV_TRIM_AL)
    # Compact 360-deg Solid-State LiDAR Puck (y_local = 1.055 .. 1.125 -> world y = 1.675 .. 1.745 m)
    add_cyl_between(bm_ms, (0.0, 1.052, 0.0), (0.0, 1.068, 0.0), 0.044, 0.046, 18, m_idx["skateboard"], UV_TRIM_AL)
    add_cyl_between(bm_ms, (0.0, 1.068, 0.0), (0.0, 1.112, 0.0), 0.046, 0.046, 18, m_idx["skateboard"], UV_TRIM_RADAR)
    add_cyl_between(bm_ms, (0.0, 1.112, 0.0), (0.0, 1.126, 0.0), 0.046, 0.040, 18, m_idx["skateboard"], UV_TRIM_Z93)
    # Subtle Amber LED Strobe Dome on crown (y_local = 1.126 .. 1.160 -> world y = 1.780 m!)
    add_cyl_between(bm_ms, (0.0, 1.126, 0.0), (0.0, 1.154, 0.0), 0.020, 0.014, 12, m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))
    finalize_mesh_obj("SensorMast_Folding", bm_ms, mat_list, skateboard_obj, (+0.540, 0.620, +1.630))

    # =========================================================================
    # 4. BasaltSkip_Module (Quick-Lock Swappable Payload)
    # =========================================================================
    skip_mod_obj = make_empty("BasaltSkip_Module", skateboard_obj, (0.0, 0.0, 0.0))

    # --- 4A. SkipFrame_Base (Latched onto 4x ISO Twist-Locks + Rear Hinge Pedestals @ z=-1.26!) ---
    print("[GEO] Building SkipFrame_Base (ISO twist-lock clamp subframe + rear hinge clevis pedestals)...")
    bm_sf = bmesh.new()

    # Front subframe section (z in [-0.08, +0.92]) — twin longitudinal rails + front rest crossbeam
    for sx in (-1.0, 1.0):
        # Front longitudinal subframe rail ahead of actuator pockets
        add_box(bm_sf, (sx * 0.56, 0.642, +0.42), (0.095, 0.044, 0.94), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005)
        # Outer rail bridging outside actuator pockets (x = +-0.74, z in [-0.74, +0.72])
        add_box(bm_sf, (sx * 0.74, 0.646, -0.01), (0.075, 0.048, 1.46), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005)
        # Rear longitudinal tie rail inboard/aft of actuator path leading into rear hinge pedestals!
        add_box(bm_sf, (sx * 0.44, 0.642, -0.96), (0.080, 0.044, 0.84), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005)
        # Elastomeric / Ti front dump-bed rest bumper pad (y = 0.665..0.680 supporting skip floor!)
        add_box(bm_sf, (sx * 0.56, 0.671, +0.62), (0.115, 0.018, 0.160), m_idx["actuator_cfrp"], UV_ACT_CFRP, bevel=0.003)

        # 4x Forged Titanium Outrigger Twist-Lock Clamps locking straight onto Skateboard ISO Castings (+-0.76, 0.62, +-0.66)!
        for sz in (-1.0, 1.0):
            add_box(bm_sf, (sx * 0.75, 0.654, sz * 0.66), (0.135, 0.044, 0.135), m_idx["skateboard"], UV_TRIM_AL, bevel=0.006)
            # Transverse tie gusset linking ISO clamp cleanly into subframe spine
            if sz > 0:
                add_box(bm_sf, (sx * 0.65, 0.644, +0.66), (0.18, 0.040, 0.088), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
            else:
                add_box(bm_sf, (sx * 0.62, 0.644, -0.66), (0.20, 0.036, 0.082), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)

        # HEAVY FORGED REAR HINGE CLEVIS PEDESTALS @ EXACT (x=+-0.560, y=0.720, z=-1.260 m)!
        # Base flange bolted onto rear skateboard deck (y = 0.620..0.648)
        add_box(bm_sf, (sx * 0.50, 0.634, -1.260), (0.240, 0.028, 0.240), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
        # Double-shear vertical hinge ears cradling DumpBed_Pivot hinge lug at x = sx * 0.560
        for dx_h in (-0.056, +0.056):
            add_box(bm_sf, (sx * 0.560 + dx_h, 0.690, -1.260), (0.026, 0.118, 0.125), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
        # Forged rear hinge Ø 52 mm 17-4PH stainless steel pin + retaining snap-rings
        add_cyl_between(bm_sf, (sx * 0.560 - 0.086, 0.720, -1.260), (sx * 0.560 + 0.086, 0.720, -1.260), 0.026, 0.026, 16, m_idx["skateboard"], UV_TRIM_AL)

    # Transverse structural crossmembers (front @ z=+0.66, mid @ z=-0.04, rear hinge tie-beam @ z=-1.26)
    add_box(bm_sf, (0.0, 0.642, +0.66), (1.16, 0.044, 0.090), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
    add_box(bm_sf, (0.0, 0.642, -0.04), (1.16, 0.044, 0.090), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
    add_box(bm_sf, (0.0, 0.644, -1.260), (1.12, 0.048, 0.140), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005)

    finalize_mesh_obj("SkipFrame_Base", bm_sf, mat_list, skip_mod_obj, (0.0, 0.0, 0.0))

    # --- 4B. DumpBed_Pivot (EXACT Rear Hinge Pivot: (0.000, 0.720, -1.260 m)!) ---
    #     All geometry inside DumpBed_Pivot is written in local coords (gx, gy - 0.720, gz - (-1.260))!
    print("[GEO] Building DumpBed_Pivot (FULL-WIDTH 2.34 m x 3.24 m x 1.34 m Faceted Basalt Skip)...")
    HY, HZ = 0.720, -1.260

    def to_bed(x: float, y: float, z: float) -> tuple[float, float, float]:
        return (x, y - HY, z - HZ)

    bm_bed = bmesh.new()

    # Exact verified 4-tier faceted skip outer profile:
    #   Tier 0 (belly floor): y=0.680 m, W=1.440 m (hx=0.720), z in [-0.620, +0.760]
    #   Tier 1 (flare knee):  y=0.960 m, W=2.040 m (hx=1.020), z in [-0.960, +0.960] -> 45-deg flare ABOVE y=0.96!
    #   Tier 2 (upper flank): y=1.280 m, W=2.290 m (hx=1.145), z in [-1.660, +1.440] -> crisp bold stencil wall!
    #   Tier 3 (top rim):     y=1.340 m, W=2.340 m (hx=1.170 — 50mm proud of +-1.12m tires!), z in [-1.740, +1.500] (L=3.240 m!)
    outer_tiers = [
        (0.680, 0.720, -0.620, +0.760),
        (0.960, 1.020, -0.960, +0.960),
        (1.280, 1.145, -1.660, +1.440),
        (1.340, 1.170, -1.740, +1.500),
    ]
    wall_t = 0.036

    # Build 8-corner gently chamfered rings for crisp hard-surface industrial folded-plate silhouette!
    def make_ring_8(y: float, hx: float, zr: float, zf: float, ch: float = 0.045) -> list[tuple[float, float, float]]:
        return [
            to_bed(+hx - ch, y, zf),      # 0: Front-Port chamfer
            to_bed(+hx,      y, zf - ch), # 1: Port-Front
            to_bed(+hx,      y, zr + ch), # 2: Port-Rear
            to_bed(+hx - ch, y, zr),      # 3: Rear-Port chamfer
            to_bed(-hx + ch, y, zr),      # 4: Rear-Stbd chamfer
            to_bed(-hx,      y, zr + ch), # 5: Stbd-Rear
            to_bed(-hx,      y, zf - ch), # 6: Stbd-Front
            to_bed(-hx + ch, y, zf),      # 7: Front-Stbd chamfer
        ]

    # Outer safety-ochre shell (closed belly floor, open top)
    outer_rings = [make_ring_8(y, hx, zr, zf, ch=0.040) for (y, hx, zr, zf) in outer_tiers]
    add_lofted_prism(bm_bed, outer_rings, m_idx["skip_ochre"], UV_SKIP_PLATE, cap_bottom=True, cap_top=False, flip_normals=False)

    # Inner basalt-scoured dark matte hopper cavity (true 3D wall thickness!)
    inner_tiers = [
        (0.716, 0.720 - wall_t, -0.620 + wall_t, +0.760 - wall_t),
        (0.960, 1.020 - wall_t, -0.960 + wall_t, +0.960 - wall_t),
        (1.280, 1.145 - wall_t, -1.660 + wall_t, +1.440 - wall_t),
        (1.340, 1.170 - 0.048,  -1.740 + 0.048,  +1.500 - 0.048),
    ]
    inner_rings = [make_ring_8(y, hx, zr, zf, ch=0.036) for (y, hx, zr, zf) in inner_tiers]
    add_lofted_prism(bm_bed, inner_rings, m_idx["skip_ochre"], UV_SKIP_INT, cap_bottom=True, cap_top=False, flip_normals=True)

    # Top Rolled Box-Beam Rim Cap connecting Outer Tier 3 to Inner Tier 3 (bare wear-scratched upper lip!)
    rim_out = outer_rings[-1]
    rim_in = inner_rings[-1]
    add_lofted_prism(bm_bed, [rim_out, rim_in], m_idx["skip_ochre"], UV_SKIP_LIP, cap_bottom=False, cap_top=False, flip_normals=False)

    # Heavy Rolled Structural Perimeter Top Box-Rail Cuff (y = 1.285 .. 1.340 m, proud at +-1.170 m!)
    # Gives that unmistakable heavy industrial folded rim lip from the Stage 2 turnaround!
    for sx in (-1.0, 1.0):
        # Port & Starboard top box rails (exact outer face x = +-1.170 m, y_top = 1.340 m!)
        add_box(bm_bed, to_bed(sx * 1.145, 1.312, -0.120), (0.050, 0.056, 3.160), m_idx["skip_ochre"], UV_SKIP_LIP, bevel=0.008)
    # Front top box rail (z_front = +1.500 m exact!)
    add_box(bm_bed, to_bed(0.0, 1.312, +1.474), (2.300, 0.056, 0.052), m_idx["skip_ochre"], UV_SKIP_LIP, bevel=0.008)
    # Rear scow discharge lip reinforcement rail (z_rear = -1.740 m exact, beveled wear edge!)
    add_box(bm_bed, to_bed(0.0, 1.314, -1.714), (2.300, 0.052, 0.052), m_idx["skip_ochre"], UV_SKIP_LIP, bevel=0.008)

    # --- CRISP STENCIL PLATES ON BOTH SIDE FLANKS (MERIDIAN // HAUL-01 + 6000 KG MARS CAP · 0.38G) ---
    # Placed flush (+3 mm proud) on the steep upper side flank (Tier 1 -> Tier 2: y=0.96..1.28, x=1.020..1.145)
    # Spanning clean central bay z in [-0.66, +0.66] (between the external structural vertical ribs!)
    def side_x_at_y(y_val: float) -> float:
        t = (y_val - 0.960) / (1.280 - 0.960)
        return 1.020 + t * (1.145 - 1.020)

    y_st_lo, y_st_hi = 0.975, 1.272
    x_st_lo = side_x_at_y(y_st_lo) + 0.004
    x_st_hi = side_x_at_y(y_st_hi) + 0.004
    # Port (+X) side: looking from +X, +Z is LEFT, -Z is RIGHT!
    add_stencil_quad(
        bm_bed,
        to_bed(+x_st_lo, y_st_lo, +0.64),
        to_bed(+x_st_lo, y_st_lo, -0.64),
        to_bed(+x_st_hi, y_st_hi, -0.64),
        to_bed(+x_st_hi, y_st_hi, +0.64),
        (+1.0, -0.35, 0.0),
        m_idx["skip_ochre"],
        UV_SKIP_STENCIL,
    )
    # Starboard (-X) side: looking from -X, -Z is LEFT, +Z is RIGHT (zero mirrored text!!)!
    add_stencil_quad(
        bm_bed,
        to_bed(-x_st_lo, y_st_lo, -0.64),
        to_bed(-x_st_lo, y_st_lo, +0.64),
        to_bed(-x_st_hi, y_st_hi, +0.64),
        to_bed(-x_st_hi, y_st_hi, -0.64),
        (-1.0, -0.35, 0.0),
        m_idx["skip_ochre"],
        UV_SKIP_STENCIL,
    )

    # Rear Scow Caution Band Plate neatly framed inside the unobstructed central bay (x in [-0.47, +0.47])
    # strictly between the twin hinge gussets (x=+-0.56) and outboard rear ribs (x=+-0.74) -> 100% unobstructed!
    def rear_z_at_y(y_val: float) -> float:
        t = (y_val - 0.960) / (1.280 - 0.960)
        return -0.960 + t * (-1.660 - (-0.960))

    y_r_lo, y_r_hi = 1.04, 1.27
    z_r_lo = rear_z_at_y(y_r_lo) - 0.005
    z_r_hi = rear_z_at_y(y_r_hi) - 0.005
    # Looking from -Z toward +Z: +X is LEFT, -X is RIGHT!
    add_stencil_quad(
        bm_bed,
        to_bed(+0.47, y_r_lo, z_r_lo),
        to_bed(-0.47, y_r_lo, z_r_lo),
        to_bed(-0.47, y_r_hi, z_r_hi),
        to_bed(+0.47, y_r_hi, z_r_hi),
        (0.0, -0.60, -0.80),
        m_idx["skip_ochre"],
        UV_SKIP_REAR,
    )

    # --- REINFORCED EXTERNAL VERTICAL STRUCTURAL RIBS (True Welded Folded Box-Channel Ribs!) ---
    # Helper builds a crisp closed trapezoidal box-channel rib extruded cleanly outward along normal from hull!
    def add_box_rib(p_bot_w: tuple[float, float, float], p_top_w: tuple[float, float, float], out_vec: tuple[float, float, float], half_w_z: float, depth: float, is_side: bool = True) -> None:
        ox, oy, oz = out_vec
        ol = math.sqrt(ox * ox + oy * oy + oz * oz)
        ox, oy, oz = ox / ol * depth, oy / ol * depth, oz / ol * depth
        # Tapered width slightly narrower on outer face for authentic stamped/welded rib bevel!
        hw_in = half_w_z
        hw_out = half_w_z * 0.72
        if is_side:
            # Extrude along Z for rib width
            r0 = [
                to_bed(p_bot_w[0] - ox * 0.15, p_bot_w[1] - oy * 0.15, p_bot_w[2] - hw_in),
                to_bed(p_bot_w[0] + ox,        p_bot_w[1] + oy,        p_bot_w[2] - hw_out),
                to_bed(p_bot_w[0] + ox,        p_bot_w[1] + oy,        p_bot_w[2] + hw_out),
                to_bed(p_bot_w[0] - ox * 0.15, p_bot_w[1] - oy * 0.15, p_bot_w[2] + hw_in),
            ]
            r1 = [
                to_bed(p_top_w[0] - ox * 0.15, p_top_w[1] - oy * 0.15, p_top_w[2] - hw_in),
                to_bed(p_top_w[0] + ox,        p_top_w[1] + oy,        p_top_w[2] - hw_out),
                to_bed(p_top_w[0] + ox,        p_top_w[1] + oy,        p_top_w[2] + hw_out),
                to_bed(p_top_w[0] - ox * 0.15, p_top_w[1] - oy * 0.15, p_top_w[2] + hw_in),
            ]
        else:
            # Front/Rear wall rib: rib width runs along X!
            r0 = [
                to_bed(p_bot_w[0] - hw_in,  p_bot_w[1] - oy * 0.15, p_bot_w[2] - oz * 0.15),
                to_bed(p_bot_w[0] - hw_out, p_bot_w[1] + oy,        p_bot_w[2] + oz),
                to_bed(p_bot_w[0] + hw_out, p_bot_w[1] + oy,        p_bot_w[2] + oz),
                to_bed(p_bot_w[0] + hw_in,  p_bot_w[1] - oy * 0.15, p_bot_w[2] - oz * 0.15),
            ]
            r1 = [
                to_bed(p_top_w[0] - hw_in,  p_top_w[1] - oy * 0.15, p_top_w[2] - oz * 0.15),
                to_bed(p_top_w[0] - hw_out, p_top_w[1] + oy,        p_top_w[2] + oz),
                to_bed(p_top_w[0] + hw_out, p_top_w[1] + oy,        p_top_w[2] + oz),
                to_bed(p_top_w[0] + hw_in,  p_top_w[1] - oy * 0.15, p_top_w[2] - oz * 0.15),
            ]
        # Build clean outward-wound prism with top & bottom end caps!
        vs0 = [bm_bed.verts.new(gvec(*p)) for p in r0]
        vs1 = [bm_bed.verts.new(gvec(*p)) for p in r1]
        rib_faces = []
        for i in range(4):
            j = (i + 1) % 4
            f = bm_bed.faces.new([vs0[i], vs0[j], vs1[j], vs1[i]])
            f.material_index = m_idx["skip_ochre"]
            f.smooth = False
            rib_faces.append(f)
        fb = bm_bed.faces.new(list(reversed(vs0)))
        ft = bm_bed.faces.new(vs1)
        for f in (fb, ft):
            f.material_index = m_idx["skip_ochre"]
            f.smooth = False
            rib_faces.append(f)
        bmesh.ops.recalc_face_normals(bm_bed, faces=rib_faces)
        _uv_box_project(bm_bed, rib_faces, UV_SKIP_PLATE)

    # 4 crisp vertical external box ribs per side: z = -1.10, -0.70, +0.70, +1.04 (framing MERIDIAN stencil bay!)
    for sx in (-1.0, 1.0):
        # Full-height folded ribs at z = -0.70 and +0.70 (upper steep flank + lower 45-deg belly gusset!)
        for rz in (-0.70, +0.70):
            rz_b = -0.58 if rz < 0 else +0.70
            # Lower 45-deg belly gusset rib (y = 0.69 -> 0.96)
            add_box_rib((sx * 0.720, 0.690, rz_b), (sx * 1.020, 0.960, rz), (sx * 0.70, -0.71, 0.0), half_w_z=0.030, depth=0.034, is_side=True)
            # Upper steep flank vertical rib (y = 0.96 -> 1.29, staying strictly inside x = +-1.170!)
            add_box_rib((sx * 1.020, 0.960, rz), (sx * 1.142, 1.288, rz), (sx * 0.93, -0.36, 0.0), half_w_z=0.032, depth=0.026, is_side=True)
        # Outboard upper wing stiffener ribs near front (+1.04) and rear (-1.12) overhangs
        for rz, y_s in ((-1.12, 1.05), (+1.04, 1.03)):
            x_s = side_x_at_y(y_s)
            add_box_rib((sx * x_s, y_s, rz), (sx * 1.142, 1.288, rz), (sx * 0.93, -0.36, 0.0), half_w_z=0.028, depth=0.024, is_side=True)

        # Clean horizontal waist stiffener belt running strictly along the y = 0.96 m flare knee
        add_box(bm_bed, to_bed(sx * 1.016, 0.960, 0.0), (0.026, 0.034, 1.88), m_idx["skip_ochre"], UV_SKIP_PLATE, bevel=0.004)

        # Front Nose & Rear Scow Crisp Folded Box-Channel Ribs (front x=+-0.46 m; rear x=+-0.74 m framing caution bay!)
        add_box_rib((sx * 0.46, 0.690, +0.760), (sx * 0.46, 0.960, +0.960), (0.0, -0.58, +0.81), half_w_z=0.030, depth=0.030, is_side=False)
        add_box_rib((sx * 0.46, 0.960, +0.960), (sx * 0.46, 1.288, +1.440), (0.0, -0.83, +0.55), half_w_z=0.032, depth=0.032, is_side=False)
        add_box_rib((sx * 0.74, 0.960, -0.960), (sx * 0.74, 1.288, -1.660), (0.0, -0.90, -0.44), half_w_z=0.032, depth=0.032, is_side=False)

        # 4x Flush Aerospace Crane-Lift Padeyes tucked strictly inside x = +-1.170 m (EXACT 2.340 m skip width!)
        for lz in (-1.42, +1.22):
            add_box(bm_bed, to_bed(sx * 1.140, 1.268, lz), (0.044, 0.048, 0.068), m_idx["skateboard"], UV_TRIM_AL, bevel=0.004)
            add_cyl_between(bm_bed, to_bed(sx * 1.158, 1.268, lz - 0.018), to_bed(sx * 1.158, 1.268, lz + 0.018), 0.010, 0.010, 8, m_idx["skateboard"], UV_SKATE_GUN)

    # --- SKIP UNDER-FRAME FORGED SPINE BEAMS, UPPER ACTUATOR CLEVISES & ARMORED REAR HINGE BULKHEAD ---
    for sx in (-1.0, 1.0):
        # Longitudinal heavy gunmetal belly spine rail running under floor (z in [-0.62, +0.74], y = 0.656..0.684)
        add_box(bm_bed, to_bed(sx * 0.56, 0.668, +0.06), (0.095, 0.044, 1.34), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
        # Sloped rear spine beam running cleanly under rear scow from (-0.62, 0.68) -> (-0.96, 0.96) -> (-1.52, 1.22)
        add_cyl_between(bm_bed, to_bed(sx * 0.56, 0.675, -0.60), to_bed(sx * 0.56, 0.955, -0.96), 0.038, 0.038, 4, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_bed, to_bed(sx * 0.56, 0.955, -0.96), to_bed(sx * 0.56, 1.220, -1.52), 0.036, 0.032, 4, m_idx["skateboard"], UV_SKATE_GUN)

        # FORGED UPPER ACTUATOR DOUBLE-SHEAR CLEVIS EARS @ EXACT (sx*0.560, 0.700, -0.810 m)!
        for dx_u in (-0.042, +0.042):
            add_box(bm_bed, to_bed(sx * 0.560 + dx_u, 0.758, -0.810), (0.022, 0.168, 0.096), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
        add_box(bm_bed, to_bed(sx * 0.560, 0.768, -0.745), (0.064, 0.096, 0.084), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.004)
        add_cyl_between(bm_bed, to_bed(sx * 0.560 - 0.066, 0.700, -0.810), to_bed(sx * 0.560 + 0.066, 0.700, -0.810), 0.021, 0.021, 14, m_idx["skateboard"], UV_TRIM_AL)

        # BEEFY FORGED ARMORED REAR HINGE BULKHEAD GUSSET @ (sx*0.560, 0.720, -1.260 m)!
        # Sculpted triangular forged side-plate gusset bridging hinge boss cleanly into rear scow underside (-0.96..-1.52)!
        g_pts = [
            to_bed(sx * 0.560, 0.720, -1.320),
            to_bed(sx * 0.560, 0.720, -1.200),
            to_bed(sx * 0.560, 0.960, -0.970),
            to_bed(sx * 0.560, 1.140, -1.360),
            to_bed(sx * 0.560, 1.215, -1.520),
        ]
        # Extrude thick 74 mm forged gusset web (fits cleanly inside SkipFrame_Base double-shear ears!)
        for dx_w in (-0.036, +0.036):
            pass
        v_l = [bm_bed.verts.new(gvec(p[0] - 0.036, p[1], p[2])) for p in g_pts]
        v_r = [bm_bed.verts.new(gvec(p[0] + 0.036, p[1], p[2])) for p in g_pts]
        g_faces = [bm_bed.faces.new(v_l), bm_bed.faces.new(list(reversed(v_r)))]
        for i in range(len(g_pts)):
            j = (i + 1) % len(g_pts)
            g_faces.append(bm_bed.faces.new([v_l[i], v_r[i], v_r[j], v_l[j]]))
        for f in g_faces:
            f.material_index = m_idx["skateboard"]
            f.smooth = False
        bmesh.ops.recalc_face_normals(bm_bed, faces=g_faces)
        _uv_box_project(bm_bed, g_faces, UV_SKATE_GUN)

        # Machined titanium hinge bushing boss right on (sx*0.560, 0.720, -1.260)
        add_cyl_between(bm_bed, to_bed(sx * 0.560 - 0.040, 0.720, -1.260), to_bed(sx * 0.560 + 0.040, 0.720, -1.260), 0.056, 0.056, 18, m_idx["skateboard"], UV_TRIM_AL)

    # Full-width Rear Hinge Structural Torque Tube + Transverse Shear Bulkhead Plate tying left/right hinge gussets!
    add_cyl_between(bm_bed, to_bed(-0.52, 0.720, -1.260), to_bed(+0.52, 0.720, -1.260), 0.046, 0.046, 16, m_idx["skateboard"], UV_SKATE_GUN)
    add_box(bm_bed, to_bed(0.0, 0.900, -1.240), (1.06, 0.240, 0.046), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.005)
    # Cross-beams under belly tying left & right spine rails
    for cz_b in (-0.52, 0.0, +0.58):
        add_box(bm_bed, to_bed(0.0, 0.668, cz_b), (1.10, 0.036, 0.075), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.003)

    dump_bed_obj = finalize_mesh_obj("DumpBed_Pivot", bm_bed, mat_list, skip_mod_obj, (0.000, HY, HZ))

    # Exact UpperPin Anchors (children of DumpBed_Pivot so Godot 4.8 GDScript reads their live world pos at ANY dump angle!)
    make_empty("UpperPin_Port", dump_bed_obj, to_bed(+0.560, 0.700, -0.810))
    make_empty("UpperPin_Stbd", dump_bed_obj, to_bed(-0.560, 0.700, -0.810))

    # --- 4C. BasaltLoad_Mesh (Heaped ~4.07 m^3 Arcadia Basalt Mound + Sculpted Cobbles!) ---
    print("[GEO] Sculpting BasaltLoad_Mesh (heaped 4.07 m^3 Arcadia basalt gravel & angular cobbles)...")
    bm_bl = bmesh.new()
    rng = np.random.default_rng(2036)

    # Sculpted heaped regolith surface grid filling inner aperture (x in [-1.11, +1.11], z in [-1.66, +1.42])
    # Natural ~24 deg angle-of-repose irregular ridge peaking at y ~ 1.78 m!
    nx_g, nz_g = 22, 28
    u_arr = np.linspace(-1.0, 1.0, nx_g)
    v_arr = np.linspace(-1.0, 1.0, nz_g)
    grid_vs = []
    uv_layer_bl = bm_bl.loops.layers.uv.verify()

    for iz, vz in enumerate(v_arr):
        row = []
        # Map vz in [-1, 1] -> z in [-1.67, +1.43] (slightly inset inside inner skip lip!)
        gz = -0.12 + vz * 1.55
        # Local half-width at gz tapers slightly at front/rear chamfers
        hx_lim = 1.115 - 0.045 * (abs(vz) ** 3)
        for ix, ux in enumerate(u_arr):
            gx = ux * hx_lim
            # Edge drop-off parameter (0 at perimeter rim, 1 in center)
            edge_x = max(0.0, 1.0 - ux * ux)
            edge_z = max(0.0, 1.0 - vz * vz)
            # Soft rectangular repose crown (higher ridge in center, tapering gracefully to y=1.24 just inside rim!)
            crown = (edge_x ** 0.72) * (edge_z ** 0.65)
            # Multi-frequency organic basalt pile irregularity (clumps & dump-pour lobes from CON-EXC-01!)
            lobe1 = 0.055 * math.sin(gx * 2.4 + 0.5) * math.cos(gz * 1.8 - 0.3)
            lobe2 = 0.032 * math.sin(gx * 5.2 - gz * 4.1)
            lobe3 = 0.018 * math.cos(gx * 9.5 + gz * 8.3)
            jitter = float(rng.uniform(-0.018, 0.018)) * (0.25 + 0.75 * crown)
            # Perimeter edge tucks cleanly INSIDE skip cavity at y = 1.24 m (zero overhang clipping outside rim!)
            gy = 1.235 + crown * 0.515 + (lobe1 + lobe2 + lobe3 + jitter) * (0.15 + 0.85 * crown)
            v = bm_bl.verts.new(gvec(*to_bed(gx, gy, gz)))
            row.append(v)
        grid_vs.append(row)

    for iz in range(nz_g - 1):
        for ix in range(nx_g - 1):
            v00 = grid_vs[iz][ix]
            v10 = grid_vs[iz][ix + 1]
            v11 = grid_vs[iz + 1][ix + 1]
            v01 = grid_vs[iz + 1][ix]
            f = bm_bl.faces.new([v00, v01, v11, v10])
            f.material_index = m_idx["basalt_load"]
            f.smooth = True
            # Seamless single-tile UV in [0.02, 0.98] -> ZERO texture wrap seam line across the mound!
            u0 = 0.02 + (ix / (nx_g - 1)) * 0.96
            u1 = 0.02 + ((ix + 1) / (nx_g - 1)) * 0.96
            v0 = 0.02 + (iz / (nz_g - 1)) * 0.96
            v1 = 0.02 + ((iz + 1) / (nz_g - 1)) * 0.96
            for lp, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                lp[uv_layer_bl].uv = uv

    # Ensure normals point cleanly UPWARD (+Y Godot = +Z Blender!)
    bmesh.ops.recalc_face_normals(bm_bl, faces=bm_bl.faces[:])
    avg_nz = sum(f.normal.z for f in bm_bl.faces) / max(len(bm_bl.faces), 1)
    if avg_nz < 0.0:
        bmesh.ops.reverse_faces(bm_bl, faces=bm_bl.faces[:])

    # Add 20 Naturally-Embedded Angular Vesicular Arcadia Basalt Cobbles across the mound!
    for ic in range(20):
        ux = float(rng.uniform(-0.74, 0.74))
        vz = float(rng.uniform(-0.76, 0.76))
        gz = -0.12 + vz * 1.55
        gx = ux * 1.05
        crown = max(0.0, 1.0 - ux * ux) ** 0.72 * max(0.0, 1.0 - vz * vz) ** 0.65
        gy = 1.242 + crown * 0.502 - 0.042  # Nestled deeply into regolith bed (natural embedded clasts!)
        rad = float(rng.uniform(0.055, 0.105))
        ret = bmesh.ops.create_icosphere(bm_bl, subdivisions=1, radius=rad)
        cverts = ret["verts"]
        sx_r = float(rng.uniform(0.85, 1.42))
        sy_r = float(rng.uniform(0.45, 0.78))
        sz_r = float(rng.uniform(0.85, 1.38))
        rot_c = Euler((float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28))), "XYZ").to_matrix().to_4x4()
        for v in cverts:
            d = float(rng.uniform(0.84, 1.16))
            v.co = Vector((v.co.x * sx_r * d, v.co.y * sz_r * d, v.co.z * sy_r * d))
        bmesh.ops.transform(bm_bl, matrix=rot_c, verts=cverts)
        bmesh.ops.translate(bm_bl, vec=gvec(*to_bed(gx, gy, gz)), verts=cverts)
        cfaces = list({f for v in cverts for f in v.link_faces})
        for f in cfaces:
            f.material_index = m_idx["basalt_load"]
            f.smooth = False
        _uv_box_project(bm_bl, cfaces, (0.05, 0.05, 0.95, 0.95))

    finalize_mesh_obj("BasaltLoad_Mesh", bm_bl, mat_list, dump_bed_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # 5. LiftActuator_Port & LiftActuator_Stbd
    #    EXACT Close-to-Axis Single-Stage Planetary Roller-Screw Cylinders (d_act = 0.45 m!)
    #    - Lower clevis pin pivot: (x=+-0.560, y=0.400, z=-0.250 m) inside armored slab pocket
    #    - Upper clevis pin anchor: (x=+-0.560, y=0.700, z=-0.810 m) on skip underside
    #    - Stowed pin-to-pin length L0 = 0.6353 m (alpha0 = 28.18 deg up-and-rearward!)
    #    - Extended at 52 deg dump: L52 = 0.9762 m (single-stage stroke delta_L = 0.3409 m!)
    # =========================================================================
    print("[GEO] Building Twin Close-to-Axis Single-Stage Planetary Roller Screws (L0=0.635 m -> L52=0.976 m)...")
    LP_Y, LP_Z = 0.400, -0.250
    UP_Y, UP_Z = 0.700, -0.810
    diff_yz = Vector((0.0, UP_Y - LP_Y, UP_Z - LP_Z))  # (0, +0.30, -0.56) in Godot!
    L0_ACT = diff_yz.length  # 0.635295 m exact!
    # In Godot, local +Z of LiftActuator points along diff_yz = (0, +0.30, -0.56)
    # Yaw = 180 deg turns +Z to -Z; Pitch = +alpha0? Check:
    # Let's verify exact Euler in Godot YXZ:
    # First rotate yaw=180 deg around Y: local +Z -> (0, 0, -1), local +Y -> (0, 1, 0), local +X -> (-1, 0, 0).
    # Then rotate local pitch around new local +X = (-1, 0, 0):
    # Right-hand rule around (-1, 0, 0): +pitch rotates (0, 1, 0) toward (0, 0, -1), so local +Z=(0,0,-1) goes DOWN (-Y)!
    # Thus pitch = -alpha0 rotates local +Z=(0, 0, -1) UPWARD (+Y) -> (0, +sin(alpha0), -cos(alpha0))!
    # CHECK: diff_yz / L0 = (0, +0.30/0.6353, -0.56/0.6353) = (0, +sin(28.18 deg), -cos(28.18 deg))! EXACT!!
    ALPHA0_DEG = math.degrees(math.atan2(UP_Y - LP_Y, LP_Z - UP_Z))  # +28.1786 deg
    BARREL_LEN = 0.460
    BELLOWS_REST_LEN = L0_ACT - BARREL_LEN - 0.055  # 0.1203 m compressed bellows at rest!

    for name_s, sx in (("Port", +1.0), ("Stbd", -1.0)):
        act_eul = geuler_yxz(pitch_x_deg=-ALPHA0_DEG, yaw_y_deg=180.0, roll_z_deg=0.0)

        # --- 5A. Lower Roller-Screw Barrel + Parallel 3.5 kW Brushless Servo Motor Pack ---
        bm_bar = bmesh.new()
        # Forged lower clevis eye centered on local (0, 0, 0) -> world (sx*0.56, 0.40, -0.25)
        add_cyl_between(bm_bar, (-0.032, 0.0, 0.0), (+0.032, 0.0, 0.0), 0.036, 0.036, 16, m_idx["skateboard"], UV_TRIM_AL)
        # Transition neck from lower clevis to barrel rear end-cap (z_local = 0.03..0.075)
        add_cyl_between(bm_bar, (0.0, 0.0, 0.025), (0.0, 0.0, 0.078), 0.034, 0.058, 18, m_idx["skateboard"], UV_TRIM_AL)
        # Compact Ø 115 mm (R = 0.0575 m) Anodized Planetary Roller-Screw Cylinder Barrel (z_local = 0.078 .. 0.460 m)
        add_cyl_between(bm_bar, (0.0, 0.0, 0.078), (0.0, 0.0, BARREL_LEN), 0.0575, 0.0575, 22, m_idx["actuator_cfrp"], UV_ACT_BARREL)
        # Machined bolted front wiper seal flange & rear end-cap collar rings
        add_cyl_between(bm_bar, (0.0, 0.0, 0.075), (0.0, 0.0, 0.102), 0.063, 0.063, 20, m_idx["skateboard"], UV_TRIM_AL)
        add_cyl_between(bm_bar, (0.0, 0.0, BARREL_LEN - 0.032), (0.0, 0.0, BARREL_LEN + 0.004), 0.063, 0.060, 20, m_idx["skateboard"], UV_TRIM_AL)

        # Parallel-folded 3.5 kW Brushless Servo Motor Side-Pack mounted cleanly on INBOARD side of barrel!
        # Note: Because yaw_y = 180 deg, local +X points toward world -X!
        # So inboard direction (toward x=0): for Port (sx=+1), world -X = local +X (+1); for Stbd (sx=-1), world +X = local -X (-1)!
        inb_local_x = sx * 0.078
        # Transfer gearbox bridge housing at base of cylinder (z_local = 0.08..0.15)
        add_box(bm_bar, (inb_local_x * 0.52, -0.008, 0.115), (0.105, 0.076, 0.068), m_idx["skateboard"], UV_SKATE_GUN, bevel=0.008)
        # Compact brushless motor housing (Ø 70 mm x 0.22 m) tucked parallel along inboard flank of barrel!
        add_cyl_between(bm_bar, (inb_local_x, -0.008, 0.140), (inb_local_x, -0.008, 0.355), 0.035, 0.035, 14, m_idx["skateboard"], UV_SKATE_GUN)
        add_cyl_between(bm_bar, (inb_local_x, -0.008, 0.355), (inb_local_x, -0.008, 0.382), 0.033, 0.026, 14, m_idx["skateboard"], UV_TRIM_AL)

        act_obj = finalize_mesh_obj(f"LiftActuator_{name_s}", bm_bar, mat_list, skip_mod_obj, (sx * 0.560, LP_Y, LP_Z), act_eul)

        # --- 5B. Dark-Grey 14-Pleat PTFE Accordion Dust Bellows (crisp aerospace pleats at 0 deg AND 52 deg!) ---
        bm_bel = bmesh.new()
        n_pleats = 14
        seg_b = 14
        for ip in range(n_pleats):
            z0 = (ip / n_pleats) * BELLOWS_REST_LEN
            zm = ((ip + 0.5) / n_pleats) * BELLOWS_REST_LEN
            z1 = ((ip + 1.0) / n_pleats) * BELLOWS_REST_LEN
            # Tight crisp accordion ridge: valley R=0.039 -> crest R=0.055 -> valley R=0.039
            add_cyl_between(bm_bel, (0.0, 0.0, z0), (0.0, 0.0, zm), 0.039, 0.055, seg_b, m_idx["actuator_cfrp"], UV_ACT_BELLOWS, cap_ends=False, smooth=False)
            add_cyl_between(bm_bel, (0.0, 0.0, zm), (0.0, 0.0, z1), 0.055, 0.039, seg_b, m_idx["actuator_cfrp"], UV_ACT_BELLOWS, cap_ends=False, smooth=False)
        finalize_mesh_obj(f"ActuatorBellows_{name_s}", bm_bel, mat_list, act_obj, (0.0, 0.0, BARREL_LEN))

        # --- 5C. Hardened Ø 50 mm Alloy Screw Shaft + Upper Forged Clevis Eye (anchored at local z = L0_ACT!) ---
        bm_rod = bmesh.new()
        # Gleaming Ø 50 mm (R = 0.025 m) hardened 4340 alloy screw shaft extending BACKWARD from clevis (-0.42..0.0)
        # so even at full 0.341 m stroke it stays cleanly engaged deep inside barrel & bellows!
        add_cyl_between(bm_rod, (0.0, 0.0, -0.440), (0.0, 0.0, -0.028), 0.025, 0.025, 16, m_idx["skateboard"], UV_TRIM_AL)
        # Bellows upper clamping collar at z_local = -0.055
        add_cyl_between(bm_rod, (0.0, 0.0, -0.062), (0.0, 0.0, -0.042), 0.044, 0.040, 16, m_idx["skateboard"], UV_SKATE_GUN)
        # Upper forged spherical clevis eye centered EXACTLY at local (0, 0, 0) -> UpperPin_Port/Stbd!
        add_cyl_between(bm_rod, (-0.030, 0.0, 0.0), (+0.030, 0.0, 0.0), 0.036, 0.036, 16, m_idx["skateboard"], UV_TRIM_AL)
        add_box(bm_rod, (0.0, 0.0, -0.026), (0.056, 0.058, 0.038), m_idx["skateboard"], UV_TRIM_AL, bevel=0.005)
        finalize_mesh_obj(f"ActuatorRod_{name_s}", bm_rod, mat_list, act_obj, (0.0, 0.0, L0_ACT))

    # =========================================================================
    # VERIFY EXACT METRICS, GROUND FLUSHNESS, PIN ALIGNMENT, & EXPORT GLB!
    # =========================================================================
    bpy.context.view_layer.update()

    # Check exact world alignment of ActuatorRod vs UpperPin!
    for side_n in ("Port", "Stbd"):
        up_w = bpy.data.objects[f"UpperPin_{side_n}"].matrix_world.translation
        rod_w = bpy.data.objects[f"ActuatorRod_{side_n}"].matrix_world.translation
        err_mm = (up_w - rod_w).length * 1000.0
        print(f"[CHECK] ActuatorRod_{side_n} <-> UpperPin_{side_n} alignment error: {err_mm:.3f} mm")

    total_tris = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    skip_min = [1e9, 1e9, 1e9]
    skip_max = [-1e9, -1e9, -1e9]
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
            if obj.name == "DumpBed_Pivot":
                skip_min[0] = min(skip_min[0], gx)
                skip_min[1] = min(skip_min[1], gy)
                skip_min[2] = min(skip_min[2], gz)
                skip_max[0] = max(skip_max[0], gx)
                skip_max[1] = max(skip_max[1], gy)
                skip_max[2] = max(skip_max[2], gz)
            if obj.name.startswith("SpringWheel_"):
                wheel_min[0] = min(wheel_min[0], gx)
                wheel_min[1] = min(wheel_min[1], gy)
                wheel_min[2] = min(wheel_min[2], gz)
                wheel_max[0] = max(wheel_max[0], gx)
                wheel_max[1] = max(wheel_max[1], gy)
                wheel_max[2] = max(wheel_max[2], gz)

    manifest = {
        "asset": "CON-HAUL-01",
        "revision": "Rev 2.1",
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "overall_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "skip_bounds_godot": {
            "min": [round(x, 4) for x in skip_min],
            "max": [round(x, 4) for x in skip_max],
            "size": [round(skip_max[i] - skip_min[i], 4) for i in range(3)],
        },
        "wheel_bounds_godot": {
            "min": [round(x, 4) for x in wheel_min],
            "max": [round(x, 4) for x in wheel_max],
            "size": [round(wheel_max[i] - wheel_min[i], 4) for i in range(3)],
        },
        "skip_proud_of_tires_per_side_mm": round((skip_max[0] - wheel_max[0]) * 1000.0, 2),
        "kinematics": {
            "dump_hinge_world": [0.0, HY, HZ],
            "actuator_lower_pin_port": [+0.560, LP_Y, LP_Z],
            "actuator_upper_pin_port_stowed": [+0.560, UP_Y, UP_Z],
            "d_act_m": round(UP_Z - HZ, 4),
            "stowed_L0_m": round(L0_ACT, 4),
            "stowed_alpha0_deg": round(ALPHA0_DEG, 2),
            "barrel_len_m": BARREL_LEN,
            "bellows_rest_len_m": round(BELLOWS_REST_LEN, 4),
            "dump_max_deg": 52.0,
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 76)
    print(f"[CON-HAUL-01] TOTAL TRIS     : {total_tris:,} (budget <= 30,000)")
    print(f"[CON-HAUL-01] MATERIALS      : {len(used_mats)} (budget <= 8): {sorted(used_mats)}")
    print(f"[CON-HAUL-01] OVERALL BOUNDS : min={manifest['overall_bounds_godot']['min']} max={manifest['overall_bounds_godot']['max']} size={manifest['overall_bounds_godot']['size']}")
    print(f"[CON-HAUL-01] SKIP BOUNDS    : min={manifest['skip_bounds_godot']['min']} max={manifest['skip_bounds_godot']['max']} size={manifest['skip_bounds_godot']['size']}")
    print(f"[CON-HAUL-01] WHEEL BOUNDS   : min={manifest['wheel_bounds_godot']['min']} max={manifest['wheel_bounds_godot']['max']} size={manifest['wheel_bounds_godot']['size']}")
    print(f"[CON-HAUL-01] SKIP PROUD/SIDE: +{manifest['skip_proud_of_tires_per_side_mm']} mm proud of outer tires!")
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
    print(f"[CON-HAUL-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_con_haul_01()
