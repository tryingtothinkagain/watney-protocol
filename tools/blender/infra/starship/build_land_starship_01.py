"""
LAND-STARSHIP-01 — SpaceX Mars Cargo/Crew Starship Lander ("MERIDIAN // SHIP-04" / VEH-SS-04)
                 + ICON Project Olympus 3D-Printed Lavacrete Blast-Deflector Baffles

Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).
ZERO AI image generation. ZERO Astra calls. Strictly isolated inside assigned scratch directory.

Produces:
  - land_starship_01.glb        (<= 48,000 tris, 7 PBR materials <= 8 budget, packed 4K/2K PBR + GDI+ vector stencils)
  - olympus_printed_baffles.glb (12 modular curved concave parabolic ICON 30mm-layered 3D-printed lavacrete baffles, 1 PBR mat)
  - pivot_manifest.json         (exact dimensions, y_min=0.0000 m, QD mate point, articulated node pivots & ranges)

Coordinate system (strictly verified for Godot 4.8 Forward+ via glTF export_yup=True):
  - Origin (0, 0, 0) flush on Olympus sintered pad deck (y_min = 0.0000 m exact!)
  - +Z = Leeward brushed 304L stainless steel face (facing Outpost Habs H1-H3)
  - -Z = Windward 180 deg matte charcoal-black hexagonal ceramic TPS heatshield
  - +Y = Up (50.000 m nosecap structural apex; 50.26 m incl. low-profile nose beacon)
  - -X = Port, +X = Starboard (matching SURFACE_INFRA_BATCH1_STAGE1_SPECS.md)

Exact Engineering Dimensions Enforced to the Millimeter:
  * Hull Cylinder:       OD 9.000 m (r = 4.500 m), y_skirt = 2.400 m .. y_ogive = 33.500 m
  * Tangent-Ogive Nose:  y in [33.500, 49.150], rho = 33.800 m, hemispherical cap -> y = 50.000 m exact
  * 6x Mars Landing Legs: 60 deg spacing (az = 30, 90, 150, 210, 270, 330 deg from +Z), foot r = 6.350 m,
                          circular sand-pad OD = 1.920 m -> 14.620 m outer stance, y_min = 0.0000 m exact!
                          Clear walkable archway directly on +Z (0 deg) under aft skirt & elevator drop path!
  * 6x Raptor Engines:   3x inner SL (r_ring=1.08, exit OD=1.30, y_lip=2.15, h=1.55) +
                         3x outer RVac (r_ring=2.74, exit OD=2.30, y_lip=1.65, h=2.25), hollow Rao Inconel bells
                         + turbopump volutes, cryo manifolds, & TVC actuators under thrust dome!
  * Aft Cryo QD Panel:   Exact live mate point (+1.150, 4.450, +4.460) w/ LOX (+0.894) & LCH4 (+1.406) ports
  * Openable Cargo Bay:  True recessed walkable interior cavity y in [24.400, 31.200], az in [-24, +24 deg],
                         anti-slip diamond-tread deck, 12x tie-down D-rings, ribbed stainless Z-stringers,
                         overhead gantry I-beam crane rail, stowed side pallets, & pressurized crew-hab bulkhead hatch!
  * Articulated Nodes:   PayloadDoor_Port/Stbd (exported open +-102 deg, 0 deg = flush closed),
                         WinchDavit_Arm + WinchCable_Scalable (unit 1.0 m cable for pin-to-pin scaling),
                         CrewElevator_Platform (yellow safety guardrails, anti-slip deck, travels y = 0.000..24.300 m),
                         AeroFlap_Aft_Port/Stbd & AeroFlap_Fwd_Port/Stbd, AviationBeacons_Group.
  * Olympus Baffles:     12x curved concave parabolic flame-redirecting 3D-printed lavacrete baffle segments
                         (r = 15.60..18.35 m, h = 2.15 m, clear +Z approach gap +-26 deg = 14.1 m opening,
                          30 mm horizontal extruded bead ribs + sinusoidal structural back buttresses + expansion slots).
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
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\infra_stage3\starship"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_STARSHIP_GLB = os.path.join(BASE_DIR, "land_starship_01.glb")
OUT_BAFFLES_GLB = os.path.join(BASE_DIR, "olympus_printed_baffles.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")

os.makedirs(TEX_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# CORE ENGINEERING CONSTANTS (METERS, GODOT COORDINATES)
# ---------------------------------------------------------------------------
HULL_R = 4.500
SKIRT_Y = 2.400
OGIVE_Y0 = 33.500
OGIVE_RHO = 33.800
NOSE_TOP_Y = 50.000

BAY_Y0 = 24.400
BAY_Y1 = 31.200
BAY_AZ_DEG = 24.0
BAY_H = BAY_Y1 - BAY_Y0
BAY_HINGE_X = HULL_R * math.sin(math.radians(BAY_AZ_DEG))  # 1.8303 m
BAY_HINGE_Z = HULL_R * math.cos(math.radians(BAY_AZ_DEG))  # 4.1109 m
BAY_MID_Y = 0.5 * (BAY_Y0 + BAY_Y1)  # 27.800 m

WINCH_PIVOT_Y = 30.550
WINCH_PIVOT_Z = 4.100
ELEV_Z = 6.100
CABLE_TOP_Y = 30.200
ELEV_HOOK_OFFSET_Y = 2.350
ELEV_DEFAULT_Y = 16.400  # Deployed mid-travel hero pose (translates 0.000 .. 24.300 m!)

LEG_FOOT_R = 6.350
LEG_PAD_R = 0.960  # OD = 1.920 m -> outer stance = 2*(6.350+0.960) = 14.620 m exact!
LEG_AZ_DEGS = [30.0, 90.0, 150.0, 210.0, 270.0, 330.0]

QD_X = 1.150
QD_Y = 4.450
QD_Z = 4.460
QD_LOX_X = 0.894
QD_CH4_X = 1.406

# Baffle ring constants — Continuous 360° Zero-Gap Counter-Slanted Herringbone Vertical Acoustic Baffle Array!
# Interior to the wider continuous outer regolith berm (r ≈ 25.5 m):
#   Inner Ring: 44 uniformly slanted (\, +34 deg) vertical 3D-printed lavacrete acoustic splitter vanes (r_mid=16.65 m, L=2.45 m, h=0.90 m)
#   Outer Ring: 44 uniformly opposite-slanted (/, -34 deg) staggered vanes (r_mid=19.35 m, L=2.55 m, h=1.06 m) -> 68 deg chevron flow turn!
BAFFLE_INNER_R0 = 15.425
BAFFLE_INNER_R1 = 17.875
BAFFLE_INNER_H = 0.900
BAFFLE_INNER_CANT_DEG = +34.0
BAFFLE_OUTER_R0 = 18.075
BAFFLE_OUTER_R1 = 20.625
BAFFLE_OUTER_H = 1.060
BAFFLE_OUTER_CANT_DEG = -34.0
BAFFLE_VANES_PER_RING = 44
BAFFLE_R_IN = 15.500
BAFFLE_R_OUT = 20.550
# Baffle Rover Access Corridor (matches MarsBermBuilder.STARSHIP_BREACH_ANG_DEG = +22.0 deg polar from +X in Godot XZ!)
BAFFLE_BREACH_POLAR_DEG = 22.0
BAFFLE_CORRIDOR_SKIP_HALF_W = 6.55  # Guarantees >= 11.1 m clear flat rover pass across BOTH staggered rings!


def ogive_radius(y: float) -> float:
    if y <= OGIVE_Y0:
        return HULL_R
    if y <= 49.15:
        h = y - OGIVE_Y0
        return max(0.55, math.sqrt(max(0.01, OGIVE_RHO * OGIVE_RHO - h * h)) + (HULL_R - OGIVE_RHO))
    # Smooth hemispherical nosecap from (r_cap0, 49.15) to (0.0, 50.00)
    r_cap0 = math.sqrt(max(0.01, OGIVE_RHO * OGIVE_RHO - (49.15 - OGIVE_Y0) ** 2)) + (HULL_R - OGIVE_RHO)
    r_cap0 = max(0.55, r_cap0)
    t = max(0.0, min(1.0, (y - 49.15) / (NOSE_TOP_Y - 49.15)))
    phi = t * math.pi * 0.5
    return max(0.012, r_cap0 * math.cos(phi))


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X Starboard, +Y Up, +Z Leeward Forward]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    rx = math.radians(pitch_x_deg)
    ry = math.radians(-roll_z_deg)
    rz = math.radians(yaw_y_deg)
    return Euler((rx, ry, rz), "YXZ")


def az_dir(az_deg: float) -> tuple[float, float]:
    """Azimuth measured from +Z: az=0 -> (0, +1), az=+90 -> (+1, 0)."""
    rad = math.radians(az_deg)
    return (math.sin(rad), math.cos(rad))


# ---------------------------------------------------------------------------
# NUMPY PBR TEXTURE SYNTHESIZER (4K/2K + CRISP VECTOR STENCILS + HEX TPS + LAVACRETE)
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


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
    """Bottom-to-top height array -> OpenGL (+Y green up) tangent-space normal RGB [0..1]."""
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1)


def _alpha_over(base_rgb: np.ndarray, over_rgba: np.ndarray) -> np.ndarray:
    a = over_rgba[:, :, 3:4]
    return base_rgb * (1.0 - a) + over_rgba[:, :, :3] * a


def generate_pbr_suite() -> dict:
    """Generates all 8 packed PBR texture sets (7 Starship + 1 Olympus Lavacrete)."""
    # Run GDI+ 4K vector stencil generator first if present
    if os.path.exists(STENCIL_PS1):
        print("[STENCILS] Invoking Windows GDI+ 4K vector stencil baker...")
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)

    mars_dust = np.array([0.49, 0.295, 0.205], dtype=np.float32)  # #7D4B34 Arcadia ferric basalt silt
    scorch_warm = np.array([0.36, 0.26, 0.19], dtype=np.float32)  # Reentry straw/amber plasma temper
    scorch_dark = np.array([0.14, 0.13, 0.14], dtype=np.float32)  # Aft exhaust/reentry soot
    tex_suite = {}

    # -----------------------------------------------------------------------
    # 1. Mat_304L_Stainless_4K (4096 x 4096)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_304L_Stainless_4K (4096x4096)...")
    sz = 4096
    n_macro = _fbm_2d(512, 512, 6, 4, seed=101)
    n_macro = np.repeat(np.repeat(n_macro, 8, axis=0), 8, axis=1)
    # Fine vertical cold-rolled 304L stainless grain + subtle circumferential rolling streaks
    brush_v = _tile_noise_2d(512, 1024, 12, 320, seed=102)
    brush_v = np.repeat(np.repeat(brush_v, 8, axis=0), 4, axis=1)
    brush_h = _tile_noise_2d(1024, 512, 260, 14, seed=103)
    brush_h = np.repeat(np.repeat(brush_h, 4, axis=0), 8, axis=1)

    v_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    u_lin = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]

    # Authentic SpaceX Starbase ring-to-ring subtle tone & roughness variation (26 rings over hull!)
    ring_idx = np.floor(v_lin * 26.44).astype(np.int32)
    rng_ring = np.random.default_rng(104)
    ring_tones = rng_ring.uniform(-0.042, 0.042, size=32).astype(np.float32)
    ring_rghs = rng_ring.uniform(-0.035, 0.040, size=32).astype(np.float32)
    ring_tone_map = ring_tones[np.clip(ring_idx, 0, 31)]
    ring_rgh_map = ring_rghs[np.clip(ring_idx, 0, 31)]

    # Subtle weld-heat temper band right along each 1.8m ring weld line
    ring_frac = (v_lin * 26.44) % 1.0
    weld_dist = np.minimum(ring_frac, 1.0 - ring_frac)
    weld_tint = np.exp(-np.square(weld_dist / 0.055)) * 0.24

    base_steel = np.array([0.785, 0.805, 0.835], dtype=np.float32)[None, None, :]  # #C8CDD5 cold-rolled 304L
    grain = (brush_v * 0.45 + brush_h * 0.35 + n_macro * 0.20 - 0.5) * 0.085
    alb = base_steel + grain[:, :, None] + ring_tone_map[:, :, None]
    # Apply subtle straw/amber weld-line heat tint on left half (main hull)
    is_left = (u_lin < 0.50).astype(np.float32)
    alb = alb * (1.0 - (weld_tint * is_left)[:, :, None]) + (base_steel * np.array([0.88, 0.83, 0.78], dtype=np.float32)) * (weld_tint * is_left)[:, :, None]

    rgh = np.full((sz, sz), 0.315, dtype=np.float32) + grain * 1.15 + ring_rgh_map * is_left + weld_tint * is_left * 0.08
    met = np.full((sz, sz), 0.88, dtype=np.float32) - weld_tint * is_left * 0.05

    # Subtle reentry thermal plasma scorch along left/right TPS boundary edges (U near 0.0 and 0.50 on left half!)
    tps_edge_dist = np.minimum(u_lin, np.abs(0.50 - u_lin))
    tps_scorch = np.clip((0.065 - tps_edge_dist) / 0.065, 0.0, 1.0) * is_left * (0.45 + n_macro * 0.90)
    # Lower aft skirt reentry thermal temper + basalt blast-dust gradient (V < 0.14 on left half)
    skirt_heat = np.clip((0.14 - v_lin) / 0.14, 0.0, 1.0) * is_left * (0.42 + n_macro * 0.85)
    skirt_dust = np.clip((0.08 - v_lin) / 0.08, 0.0, 1.0) * is_left * (0.50 + n_macro * 0.95)

    # Top-Right (Dedicated Lower Skirt Stencil Plate, U 0.5..1, V 0.5..1): subtle brushed stainless + bottom thermal/dust fade
    is_tr = ((u_lin >= 0.50) & (v_lin >= 0.50)).astype(np.float32)
    tr_dust = np.clip((0.63 - v_lin) / 0.13, 0.0, 1.0) * is_tr * (0.42 + n_macro * 0.88)
    tr_heat = np.clip((0.72 - v_lin) / 0.22, 0.0, 1.0) * is_tr * (0.28 + n_macro * 0.60)

    # Bot-Right Sub-Quadrants (U 0.5..1, V 0..0.5):
    # Note: row 0 = V=0, row 2048 = V=0.5!
    # C2 (U 0.75..1.0, V 0.25..0.50 -> rows 1024..2048, cols 3072..4096): Polished chrome/stainless hydraulic piston rod
    alb[1024:2048, 3072:4096] = np.array([0.86, 0.88, 0.91], dtype=np.float32) + grain[1024:2048, 3072:4096, None] * 0.5
    rgh[1024:2048, 3072:4096] = 0.15
    met[1024:2048, 3072:4096] = 0.95

    # C3 (U 0.50..0.75, V 0.00..0.25 -> rows 0..1024, cols 2048..3072): Anti-Slip Diamond-Tread Cargo Bay Deck Plate
    yy_c3, xx_c3 = np.mgrid[0:1024, 0:1024].astype(np.float32) / 1024.0
    d1 = np.abs(np.sin((xx_c3 * 46.0 + yy_c3 * 46.0) * math.pi))
    d2 = np.abs(np.sin((xx_c3 * 46.0 - yy_c3 * 46.0) * math.pi))
    tread = np.clip(np.power(np.maximum(d1, d2), 3.0), 0.0, 1.0)
    deck_dust = np.clip((1.0 - tread) * 0.36 * (0.5 + n_macro[0:1024, 2048:3072]), 0.0, 0.32)
    alb_c3 = np.array([0.36, 0.38, 0.41], dtype=np.float32)[None, None, :] + tread[:, :, None] * 0.14
    alb_c3 = alb_c3 * (1.0 - deck_dust[:, :, None]) + mars_dust[None, None, :] * deck_dust[:, :, None]
    alb[0:1024, 2048:3072] = alb_c3
    rgh[0:1024, 2048:3072] = np.clip(0.54 - tread * 0.14 + deck_dust * 0.34, 0.34, 0.90)
    met[0:1024, 2048:3072] = np.clip(0.66 - deck_dust * 0.55, 0.10, 0.72)

    # C4 (U 0.75..1.00, V 0.00..0.25 -> rows 0..1024, cols 3072..4096): Basalt-Dusted Landing Footpad Steel/Ti
    # Bottom edge (V near 0) heavily dusted with Arcadia regolith; upper rim transitions cleanly to weathered Ti-steel
    v_c4 = np.linspace(0.0, 1.0, 1024, dtype=np.float32)[:, None]
    pad_dust = np.clip((0.72 - v_c4 * 0.58) * (0.55 + n_macro[0:1024, 3072:4096] * 0.85), 0.18, 0.88)
    alb_c4 = np.array([0.56, 0.58, 0.62], dtype=np.float32)[None, None, :] + grain[0:1024, 3072:4096, None] * 1.1
    alb[0:1024, 3072:4096] = alb_c4 * (1.0 - pad_dust[:, :, None]) + mars_dust[None, None, :] * pad_dust[:, :, None]
    rgh[0:1024, 3072:4096] = np.clip(0.36 + pad_dust * 0.56, 0.34, 0.94)
    met[0:1024, 3072:4096] = np.clip(0.82 * (1.0 - pad_dust * 0.92), 0.04, 0.84)

    # Composite GDI+ 4K vector stencils (MERIDIAN // SHIP-04, warning triangles, QD plaque, Crew Hab hatch!)
    st_s = _load_img_rgba(os.path.join(TEX_DIR, "stencil_stainless_4k.png"), sz, sz)
    ht_s = _load_img_rgba(os.path.join(TEX_DIR, "height_stainless_4k.png"), sz, sz)
    if st_s is not None:
        alb = _alpha_over(alb, st_s)
        paint_m = st_s[:, :, 3]
    else:
        paint_m = np.zeros((sz, sz), dtype=np.float32)

    # Apply reentry plasma scorch & Mars dust weathering gently over hull & lower skirt (preserving crisp text!)
    scorch_amt = np.clip((tps_scorch * 0.36 + skirt_heat * 0.30 + tr_heat * 0.22) * (1.0 - paint_m * 0.72), 0.0, 0.45)
    dust_amt = np.clip((skirt_dust * 0.44 + tr_dust * 0.48) * (1.0 - paint_m * 0.65), 0.0, 0.56)
    alb = alb * (1.0 - scorch_amt[:, :, None]) + scorch_warm[None, None, :] * scorch_amt[:, :, None]
    alb = alb * (1.0 - dust_amt[:, :, None]) + mars_dust[None, None, :] * dust_amt[:, :, None]

    h_sb = ht_s[:, :, 0] if ht_s is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_s = h_sb + grain * 0.42
    h_s[0:1024, 2048:3072] = 0.5 + (tread - 0.5) * 0.48
    nrm_s = _height_to_normal_gl(h_s, strength=2.6)

    ao_s = np.clip(0.94 + (h_sb - 0.5) * 0.36 - dust_amt * 0.14, 0.52, 1.0)
    ao_s[0:1024, 2048:3072] = np.clip(0.76 + tread * 0.24, 0.65, 1.0)
    rgh = np.clip(rgh + paint_m * 0.46 + scorch_amt * 0.22 + dust_amt * 0.52, 0.14, 0.95)
    met = np.clip(met - paint_m * 0.86 - scorch_amt * 0.26 - dust_amt * 0.80, 0.02, 0.95)
    orm_s = np.stack((ao_s, rgh, met), axis=-1)

    tex_suite["stainless"] = (
        _save_rgba_png(alb, os.path.join(TEX_DIR, "pbr_304l_stainless_alb.png"), "sRGB"),
        _save_rgba_png(orm_s, os.path.join(TEX_DIR, "pbr_304l_stainless_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_s, os.path.join(TEX_DIR, "pbr_304l_stainless_nrm.png"), "Non-Color"),
    )
    del alb, orm_s, nrm_s, st_s, ht_s, brush_v, brush_h, n_macro, h_s, h_sb

    # -----------------------------------------------------------------------
    # 2. Mat_HexTPS_Ceramic_4K (4096 x 4096 — True Periodic Hexagonal Silica TPS Tiles!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_HexTPS_Ceramic_4K (4096x4096 periodic hex mosaic)...")
    sz = 4096
    # Tileable hexagonal lattice: nx = 14 columns, ny = 16 rows (sqrt(3) aspect ratio: 16 / 14 * sqrt(3)/2 ≈ 0.990!)
    # Exact periodic hex tiling on [0, 1) x [0, 1):
    # Horizontal period dx = 1/nx, vertical period dy = 1/ny; stagger odd rows by dx/2!
    nx_hex = 14
    ny_hex = 16
    # Evaluate on 2048x2048 then bilinear upsample or evaluate directly at 2048 -> 4096?
    # Let's evaluate directly at 2048x2048 (tile width ~146 px -> ultra-sharp!) and write 2048x2048 or 4096x4096!
    # Actually 2048x2048 is 146 px per hex tile and fast (~1.5s); let's do 4096x4096 directly in vectorized NumPy (~4s)!
    #Wait: keep peak RAM crisp — compute hex grid at 2048x2048 (super sharp!) or tile 2048x2048? 2048x2048 with 14x16 hexes tiled ~4x12 across the 50m hull gives ~580x1700 hex pixels per meter (146 px/tile = 2mm/px!!). Let's do 2048x2048 or 4096x4096; actually let's do 2048x2048 for 2x faster build + compact GLB while keeping razor-sharp 2mm/px tile grout!
    sz_t = 2048
    yy_t, xx_t = np.mgrid[0:sz_t, 0:sz_t].astype(np.float32) / float(sz_t)
    # Transform to hex lattice coordinates where hex radius = 1
    # Row spacing = 1/ny_hex, col spacing = 1/nx_hex
    # For each pixel, test nearest 4 candidate staggered grid centers!
    dx = 1.0 / float(nx_hex)
    dy = 1.0 / float(ny_hex)
    row_f = yy_t / dy
    row0 = np.floor(row_f).astype(np.int32)
    best_d = np.full((sz_t, sz_t), 1e9, dtype=np.float32)
    second_d = np.full((sz_t, sz_t), 1e9, dtype=np.float32)
    best_id = np.zeros((sz_t, sz_t), dtype=np.int32)

    for dr in (-1, 0, 1):
        rr = (row0 + dr) % ny_hex
        row_off = (rr & 1).astype(np.float32) * (0.5 * dx)
        col_f = (xx_t - row_off) / dx
        col0 = np.floor(col_f + 0.5).astype(np.int32)
        for dc in (-1, 0, 1):
            cc = (col0 + dc) % nx_hex
            cx = (cc.astype(np.float32) * dx + row_off) % 1.0
            cy = (rr.astype(np.float32) * dy + 0.5 * dy) % 1.0
            # Toroidal delta
            ddx = xx_t - cx
            ddx -= np.round(ddx)
            ddy = yy_t - cy
            ddy -= np.round(ddy)
            # Aspect-equalized distance in hex space
            dist = np.sqrt((ddx / dx) ** 2 + (ddy / (dy * 1.1547)) ** 2)
            cid = rr * nx_hex + cc
            better = dist < best_d
            second_d = np.where(better, best_d, np.minimum(second_d, dist))
            best_d = np.where(better, dist, best_d)
            best_id = np.where(better, cid, best_id)

    # Edge gap distance = (second_d - best_d) -> exact Voronoi hex tile borders!
    edge_dist = second_d - best_d
    # Crisp beveled ceramic tile surface + recessed dark grout channel
    grout_mask = np.clip((0.068 - edge_dist) / 0.042, 0.0, 1.0)
    bevel_h = np.clip((edge_dist - 0.035) / 0.075, 0.0, 1.0)

    # Per-tile deterministic matte tone & roughness variance + 3% slightly lighter spare replacement tiles
    rng_t = np.random.default_rng(202)
    n_tiles = nx_hex * ny_hex
    t_tone = rng_t.uniform(-0.022, 0.024, size=n_tiles).astype(np.float32)
    spare_idx = rng_t.choice(n_tiles, size=max(4, n_tiles // 28), replace=False)
    t_tone[spare_idx] += 0.045
    t_rgh = rng_t.uniform(-0.055, 0.065, size=n_tiles).astype(np.float32)
    t_height = rng_t.uniform(-0.06, 0.06, size=n_tiles).astype(np.float32)

    n_tps = _fbm_2d(512, 512, 10, 4, seed=203)
    n_tps = np.repeat(np.repeat(n_tps, 4, axis=0), 4, axis=1)

    tile_col = np.array([0.095, 0.102, 0.118], dtype=np.float32)[None, None, :]  # #181A1F matte charcoal ceramic
    grout_col = np.array([0.035, 0.038, 0.045], dtype=np.float32)[None, None, :]  # #090A0D recessed grout
    alb_t = tile_col + t_tone[best_id][:, :, None] + (n_tps[:, :, None] - 0.5) * 0.028
    # Light plasma oxidation streaks & subtle Mars basalt dust packed into recessed tile grout!
    grout_dust = grout_mask * (0.26 + n_tps * 0.34)
    alb_t = alb_t * (1.0 - grout_mask[:, :, None]) + grout_col * grout_mask[:, :, None]
    alb_t = alb_t * (1.0 - grout_dust[:, :, None] * 0.55) + (mars_dust * 0.65)[None, None, :] * (grout_dust[:, :, None] * 0.55)

    h_t = np.clip(0.18 + bevel_h * 0.72 + t_height[best_id] * bevel_h + (n_tps - 0.5) * 0.06, 0.0, 1.0)
    nrm_t = _height_to_normal_gl(h_t, strength=3.4)
    ao_t = np.clip(0.38 + bevel_h * 0.62, 0.32, 1.0)
    rgh_t = np.clip(0.52 + t_rgh[best_id] + grout_mask * 0.34 + (n_tps - 0.5) * 0.08, 0.38, 0.94)
    met_t = np.clip(0.09 * (1.0 - grout_mask * 0.85), 0.01, 0.14)
    orm_t = np.stack((ao_t, rgh_t, met_t), axis=-1)

    tex_suite["tps"] = (
        _save_rgba_png(alb_t, os.path.join(TEX_DIR, "pbr_hex_tps_alb.png"), "sRGB"),
        _save_rgba_png(orm_t, os.path.join(TEX_DIR, "pbr_hex_tps_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_t, os.path.join(TEX_DIR, "pbr_hex_tps_nrm.png"), "Non-Color"),
    )
    del alb_t, orm_t, nrm_t, h_t, n_tps, yy_t, xx_t, best_d, second_d, best_id

    # -----------------------------------------------------------------------
    # 3. Mat_Raptor_Inconel_2K (2048 x 2048)
    #    Left half (U < 0.5): Regeneratively-cooled fluted heat-blued Inconel bell exterior + soot lip!
    #    Right-Top (U >= 0.5, V >= 0.5): Carbonized inner chamber wall & dark thermal skirt liner
    #    Right-Bot (U >= 0.5, V < 0.5): Braided stainless/titanium cryo manifold flex wrap
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Raptor_Inconel_2K (2048x2048)...")
    sz = 2048
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    n_r = _fbm_2d(512, 512, 8, 4, seed=301)
    n_r = np.repeat(np.repeat(n_r, 4, axis=0), 4, axis=1)

    # Fine longitudinal regenerative cooling micro-channels along V (mapped vertically down nozzle bell!)
    flutes = 0.5 + 0.5 * np.sin(xx * 240.0 * 2.0 * math.pi)
    braid = 0.5 + 0.5 * np.sin((xx * 96.0 + yy * 96.0) * math.pi) * np.sin((xx * 96.0 - yy * 96.0) * math.pi)

    # Heat-blued Inconel temper gradient along V (V=0 is exit lip -> dark soot; V=0.45..0.85 -> straw/violet/blue temper!)
    inconel_base = np.array([0.24, 0.255, 0.305], dtype=np.float32)[None, None, :]  # #3C3F4D heat-blued Inconel
    violet_band = np.exp(-np.square((yy - 0.62) / 0.16))
    straw_band = np.exp(-np.square((yy - 0.36) / 0.14))
    soot_lip = np.clip((0.18 - yy) / 0.18, 0.0, 1.0) * (0.65 + n_r * 0.55)

    alb_r = inconel_base + (flutes[:, :, None] - 0.5) * 0.065 + (n_r[:, :, None] - 0.5) * 0.05
    alb_r += violet_band[:, :, None] * np.array([0.05, 0.02, 0.10], dtype=np.float32)
    alb_r += straw_band[:, :, None] * np.array([0.11, 0.07, -0.02], dtype=np.float32)
    alb_r = alb_r * (1.0 - soot_lip[:, :, None] * 0.72) + np.array([0.07, 0.07, 0.075], dtype=np.float32) * (soot_lip[:, :, None] * 0.72)

    rgh_r = np.clip(0.28 + (1.0 - flutes) * 0.10 + soot_lip * 0.48 + (n_r - 0.5) * 0.08, 0.18, 0.88)
    met_r = np.clip(0.88 - soot_lip * 0.58, 0.20, 0.92)
    h_r = 0.5 + (flutes - 0.5) * 0.52 + (n_r - 0.5) * 0.12

    # Right-Top (rows 1024..2048, cols 1024..2048): Soot-coated inner nozzle & thrust dome cavity
    alb_r[1024:2048, 1024:2048] = np.array([0.11, 0.115, 0.125], dtype=np.float32) + (n_r[1024:2048, 1024:2048, None] - 0.5) * 0.04
    rgh_r[1024:2048, 1024:2048] = 0.76 + (n_r[1024:2048, 1024:2048] - 0.5) * 0.12
    met_r[1024:2048, 1024:2048] = 0.28
    h_r[1024:2048, 1024:2048] = 0.5 + (n_r[1024:2048, 1024:2048] - 0.5) * 0.28

    # Right-Bot (rows 0..1024, cols 1024..2048): Braided stainless/Inconel cryo flex hoses
    alb_r[0:1024, 1024:2048] = np.array([0.52, 0.54, 0.58], dtype=np.float32) + (braid[0:1024, 1024:2048, None] - 0.5) * 0.14
    rgh_r[0:1024, 1024:2048] = 0.34 + (1.0 - braid[0:1024, 1024:2048]) * 0.18
    met_r[0:1024, 1024:2048] = 0.84
    h_r[0:1024, 1024:2048] = braid[0:1024, 1024:2048]

    nrm_r = _height_to_normal_gl(h_r, strength=3.0)
    ao_r = np.clip(0.74 + h_r * 0.26, 0.55, 1.0)
    orm_r = np.stack((ao_r, rgh_r, met_r), axis=-1)

    tex_suite["raptor"] = (
        _save_rgba_png(alb_r, os.path.join(TEX_DIR, "pbr_raptor_inconel_alb.png"), "sRGB"),
        _save_rgba_png(orm_r, os.path.join(TEX_DIR, "pbr_raptor_inconel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_r, os.path.join(TEX_DIR, "pbr_raptor_inconel_nrm.png"), "Non-Color"),
    )
    del alb_r, orm_r, nrm_r, h_r, n_r, flutes, braid

    # -----------------------------------------------------------------------
    # 4. Mat_Gunmetal_Hardware_2K (2048 x 2048)
    #    TL (U 0..0.5, V 0.5..1.0): Recessed QD bay backplate w/ LOX / LCH4 vector placard
    #    TR (U 0.5..1.0, V 0.5..1.0): Bead-blasted dark titanium/gunmetal (#32363C)
    #    BL (U 0..0.5, V 0..0.5): Brushed anodized Al-7075 (#A0A6AC) for clevises, latches, handwheels
    #    BR (U 0.5..1.0, V 0..0.5): Woven dark CFRP / steel hoist cable & gasket seals (#202328)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Gunmetal_Hardware_2K (2048x2048)...")
    sz = 2048
    n_g = _fbm_2d(512, 512, 8, 4, seed=401)
    n_g = np.repeat(np.repeat(n_g, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    alb_g = np.array([0.195, 0.212, 0.238], dtype=np.float32)[None, None, :] + (n_g[:, :, None] - 0.5) * 0.06
    rgh_g = np.full((sz, sz), 0.46, dtype=np.float32) + (n_g - 0.5) * 0.10
    met_g = np.full((sz, sz), 0.64, dtype=np.float32)

    # BL (rows 0..1024, cols 0..1024): Anodized 7075-T6 Aluminum
    alb_g[0:1024, 0:1024] = np.array([0.62, 0.65, 0.68], dtype=np.float32) + (n_g[0:1024, 0:1024, None] - 0.5) * 0.06
    rgh_g[0:1024, 0:1024] = 0.34 + (n_g[0:1024, 0:1024] - 0.5) * 0.08
    met_g[0:1024, 0:1024] = 0.82

    # BR (rows 0..1024, cols 1024..2048): Woven matte dark CFRP / rubber gaskets / dark cable
    twill = (np.floor(xx[0:1024, 1024:2048] * 140.0) + np.floor(yy[0:1024, 1024:2048] * 140.0)) % 4.0
    cfrp_h = np.where(twill < 2.0, 0.58, 0.42).astype(np.float32)
    alb_g[0:1024, 1024:2048] = np.array([0.125, 0.135, 0.150], dtype=np.float32) + (cfrp_h[:, :, None] - 0.5) * 0.06
    rgh_g[0:1024, 1024:2048] = 0.48
    met_g[0:1024, 1024:2048] = 0.16

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_2k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_gunmetal_2k.png"), sz, sz)
    if st_g is not None:
        alb_g = _alpha_over(alb_g, st_g)
        paint_g = st_g[:, :, 3]
    else:
        paint_g = np.zeros((sz, sz), dtype=np.float32)

    h_gb = ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    h_g = h_gb + (n_g - 0.5) * 0.18
    h_g[0:1024, 1024:2048] = cfrp_h
    nrm_g = _height_to_normal_gl(h_g, strength=2.4)
    ao_g = np.clip(0.92 + (h_gb - 0.5) * 0.36, 0.55, 1.0)
    rgh_g = np.clip(rgh_g + paint_g * 0.16, 0.22, 0.90)
    met_g = np.clip(met_g - paint_g * 0.52, 0.04, 0.88)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    tex_suite["gunmetal"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, h_g, h_gb, st_g, ht_g, n_g

    # -----------------------------------------------------------------------
    # 5. Mat_SafetyOchre_2K (2048 x 2048 — Muted Meridian Safety-Ochre #BD7D26 + Elevator/Gantry Stencils)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_SafetyOchre_2K (2048x2048)...")
    sz = 2048
    n_o = _fbm_2d(512, 512, 8, 4, seed=501)
    n_o = np.repeat(np.repeat(n_o, 4, axis=0), 4, axis=1)
    alb_o = np.array([0.74, 0.49, 0.15], dtype=np.float32)[None, None, :] + (n_o[:, :, None] - 0.5) * 0.06
    rgh_o = np.full((sz, sz), 0.54, dtype=np.float32) + (n_o - 0.5) * 0.12
    met_o = np.full((sz, sz), 0.14, dtype=np.float32)

    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_2k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_2k.png"), sz, sz)
    if st_o is not None:
        alb_o = _alpha_over(alb_o, st_o)
        paint_o = st_o[:, :, 3]
    else:
        paint_o = np.zeros((sz, sz), dtype=np.float32)

    dust_o = np.clip((n_o - 0.52) * 0.35, 0.0, 0.16) * (1.0 - paint_o * 0.6)
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust[None, None, :] * dust_o[:, :, None]
    h_ob = ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)
    nrm_o = _height_to_normal_gl(h_ob + (n_o - 0.5) * 0.14, strength=2.2)
    ao_o = np.clip(0.92 + (h_ob - 0.5) * 0.32, 0.60, 1.0)
    rgh_o = np.clip(rgh_o + dust_o * 0.32, 0.36, 0.88)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    tex_suite["ochre"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_safety_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_safety_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_safety_ochre_nrm.png"), "Non-Color"),
    )
    del alb_o, orm_o, nrm_o, h_ob, st_o, ht_o, n_o

    # -----------------------------------------------------------------------
    # 6. Mat_Cryo_MLI_2K (2048 x 2048 — Left: Quilted Gold Kapton MLI; Right: Quilted Silver Mylar MLI)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Cryo_MLI_2K (2048x2048)...")
    sz = 2048
    cr1 = _fbm_2d(512, 512, 16, 3, seed=601)
    cr2 = np.abs(_tile_noise_2d(512, 512, 38, 38, seed=602) - 0.5) * 2.0
    crinkle = np.clip(cr1 * 0.55 + (1.0 - cr2) * 0.45, 0.0, 1.0)
    crinkle = np.repeat(np.repeat(crinkle, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    # Diamond quilt seam channels
    q1 = np.abs(np.sin((xx * 10.0 + yy * 10.0) * math.pi))
    q2 = np.abs(np.sin((xx * 10.0 - yy * 10.0) * math.pi))
    quilt_seam = np.clip((0.055 - np.minimum(q1, q2)) / 0.055, 0.0, 1.0)

    is_silver = (xx >= 0.5).astype(np.float32)
    gold_col = np.array([0.78, 0.58, 0.19], dtype=np.float32)[None, None, :] + (crinkle[:, :, None] - 0.5) * 0.22
    silv_col = np.array([0.81, 0.835, 0.87], dtype=np.float32)[None, None, :] + (crinkle[:, :, None] - 0.5) * 0.18
    alb_m = gold_col * (1.0 - is_silver[:, :, None]) + silv_col * is_silver[:, :, None]
    alb_m *= (1.0 - quilt_seam[:, :, None] * 0.42)

    h_m = np.clip(crinkle * 0.85 - quilt_seam * 0.45, 0.0, 1.0)
    nrm_m = _height_to_normal_gl(h_m, strength=3.4)
    ao_m = np.clip(0.84 + crinkle * 0.16 - quilt_seam * 0.35, 0.42, 1.0)
    rgh_m = np.clip(0.28 + (1.0 - crinkle) * 0.16 + quilt_seam * 0.30, 0.20, 0.72)
    met_m = np.clip(0.87 - quilt_seam * 0.40, 0.35, 0.92)
    orm_m = np.stack((ao_m, rgh_m, met_m), axis=-1)

    tex_suite["mli"] = (
        _save_rgba_png(alb_m, os.path.join(TEX_DIR, "pbr_cryo_mli_alb.png"), "sRGB"),
        _save_rgba_png(orm_m, os.path.join(TEX_DIR, "pbr_cryo_mli_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_m, os.path.join(TEX_DIR, "pbr_cryo_mli_nrm.png"), "Non-Color"),
    )
    del alb_m, orm_m, nrm_m, h_m, crinkle, quilt_seam

    # -----------------------------------------------------------------------
    # 7. Mat_Aviation_Emissive (256 x 256 — Left: Aviation Red Strobe; Right: Warm 3600K Cargo Worklight!)
    # -----------------------------------------------------------------------
    sz_e = 256
    alb_e = np.zeros((sz_e, sz_e, 3), dtype=np.float32)
    alb_e[:, :128] = np.array([0.95, 0.16, 0.10], dtype=np.float32)   # Red aviation strobe
    alb_e[:, 128:] = np.array([1.00, 0.90, 0.72], dtype=np.float32)   # Warm-white cargo bay worklight
    tex_suite["emissive"] = _save_rgba_png(alb_e, os.path.join(TEX_DIR, "pbr_aviation_emissive.png"), "sRGB")

    # -----------------------------------------------------------------------
    # 8. Mat_Olympus_Lavacrete_4K (2048 x 2048 — ICON Project Olympus 30 mm-Layered 3D-Printed Lavacrete!)
    #    V in [0, 1] maps across the ~1.08 m vertical acoustic baffle height -> 36 exact horizontal 30 mm extruded bead courses!
    #    U in [0, 0.5]: Serrated vertical acoustic baffle flanks (horizontal 30 mm extruded beads + mild exhaust scour near leading prow!)
    #    U in [0.5, 1.0]: Top acoustic core regolith/gravel infill pocket & dusty base rim
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Olympus_Lavacrete_4K (2048x2048 — 36x 30 mm 3D-printed lavacrete bead courses)...")
    sz = 2048
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    n_l1 = _fbm_2d(512, 512, 8, 4, seed=801)
    n_l1 = np.repeat(np.repeat(n_l1, 4, axis=0), 4, axis=1)
    # Fine vesicular basalt aggregate grit
    n_grit = _fbm_2d(1024, 1024, 48, 3, seed=802)
    n_grit = np.repeat(np.repeat(n_grit, 2, axis=0), 2, axis=1)
    # Slight organic horizontal extrusion wobble along each 3D-printed bead pass!
    wobble = (_tile_noise_2d(512, 512, 48, 12, seed=803) - 0.5) * 0.0055
    wobble = np.repeat(np.repeat(wobble, 4, axis=0), 4, axis=1)

    # 36 exact horizontal extruded 30 mm lavacrete courses (1.08 m / 0.030 m = 36.0 layers!)
    n_layers = 36.0
    layer_phase = ((yy + wobble) * n_layers) % 1.0
    # Rounded semi-cylindrical bead profile: sqrt(1 - (2*p - 1)^2) gives unmistakable 30 mm extruded lavacrete bead ribs!
    bead_x = np.clip((layer_phase - 0.5) * 2.0, -0.995, 0.995)
    bead_h = np.sqrt(np.maximum(0.0, 1.0 - bead_x * bead_x))
    groove = np.power(1.0 - bead_h, 2.2)

    # Subtle hopper-reload batch tone drift across printed courses
    layer_id = np.floor((yy + wobble) * n_layers).astype(np.int32)
    rng_l = np.random.default_rng(804)
    l_tone = rng_l.uniform(-0.045, 0.045, size=64).astype(np.float32)
    batch_tone = l_tone[np.clip(layer_id, 0, 63)]

    # Base sintered Martian basaltic lavacrete (#5F4C42 warm volcanic grey-brown)
    lava_base = np.array([0.285, 0.222, 0.194], dtype=np.float32)[None, None, :]
    alb_l = lava_base + batch_tone[:, :, None] + (n_l1[:, :, None] - 0.5) * 0.08 + (n_grit[:, :, None] - 0.5) * 0.07
    alb_l *= (1.0 - groove[:, :, None] * 0.54)

    # Left half (U < 0.5): Vertical acoustic vane flanks (leading prow near U=0 gets subtle supersonic exhaust darkening!)
    is_wall = (xx < 0.50).astype(np.float32)
    prow_scour = is_wall * np.clip((0.18 - xx) / 0.18, 0.0, 1.0) * (0.35 + n_l1 * 0.65)
    alb_l = alb_l * (1.0 - prow_scour[:, :, None] * 0.42) + np.array([0.14, 0.12, 0.115], dtype=np.float32) * (prow_scour[:, :, None] * 0.42)

    # Right half (U >= 0.5): Porous sintered basalt-gravel acoustic damping core infill (top recessed pockets!)
    core_col = np.array([0.28, 0.20, 0.165], dtype=np.float32)[None, None, :] + (n_grit[:, :, None] - 0.5) * 0.18 + (n_l1[:, :, None] - 0.5) * 0.10
    alb_l = alb_l * is_wall[:, :, None] + core_col * (1.0 - is_wall[:, :, None])

    # Warm Arcadia reddish-ochre basalt dust grounding along base toe (V < 0.24), top crest lip (V > 0.88), and crevices!
    toe_dust = is_wall * np.clip((0.26 - yy) / 0.26, 0.0, 1.0) * (0.55 + n_l1 * 0.75)
    crest_dust = is_wall * np.clip((yy - 0.88) / 0.12, 0.0, 1.0) * (0.32 + n_l1 * 0.50)
    groove_dust = is_wall * groove * 0.28 * (0.5 + n_l1 * 0.5)
    core_dust = (1.0 - is_wall) * (0.35 + n_l1 * 0.40)
    dust_l = np.clip(toe_dust * 0.78 + crest_dust * 0.42 + groove_dust + core_dust * 0.50, 0.0, 0.85)
    alb_l = alb_l * (1.0 - dust_l[:, :, None]) + mars_dust[None, None, :] * dust_l[:, :, None]

    # Crisp normal map: strong 36-course 30 mm bead ribs on walls, coarse sintered basalt aggregate in core pockets!
    h_wall = np.clip(bead_h * 0.78 + (n_grit - 0.5) * 0.18 + (n_l1 - 0.5) * 0.10, 0.0, 1.0)
    h_core = np.clip(0.5 + (n_grit - 0.5) * 0.65 + (n_l1 - 0.5) * 0.30, 0.0, 1.0)
    h_l = h_wall * is_wall + h_core * (1.0 - is_wall)
    nrm_l = _height_to_normal_gl(h_l, strength=5.0)
    ao_l = np.clip((0.34 + bead_h * 0.64) * is_wall + (0.45 + n_grit * 0.50) * (1.0 - is_wall), 0.28, 1.0)
    rgh_l = np.clip(0.86 + dust_l * 0.10 - prow_scour * 0.06 + (n_grit - 0.5) * 0.08, 0.74, 0.97)
    met_l = np.full((sz, sz), 0.03, dtype=np.float32)
    orm_l = np.stack((ao_l, rgh_l, met_l), axis=-1)

    tex_suite["lavacrete"] = (
        _save_rgba_png(alb_l, os.path.join(TEX_DIR, "pbr_olympus_lavacrete_alb.png"), "sRGB"),
        _save_rgba_png(orm_l, os.path.join(TEX_DIR, "pbr_olympus_lavacrete_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_l, os.path.join(TEX_DIR, "pbr_olympus_lavacrete_nrm.png"), "Non-Color"),
    )
    del alb_l, orm_l, nrm_l, h_l, h_wall, h_core, n_l1, n_grit, wobble, bead_h, groove

    return tex_suite


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN PBR MATERIAL BUILDER (7 Starship + 1 Olympus = 8 TOTAL!)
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

    # 7. Mat_Aviation_Emissive (Red nose strobe + warm cargo bay ceiling worklights)
    mat_em = bpy.data.materials.new(name="Mat_Aviation_Emissive")
    mat_em.use_nodes = True
    nt_e = mat_em.node_tree
    nt_e.nodes.clear()
    out_e = nt_e.nodes.new("ShaderNodeOutputMaterial")
    bsdf_e = nt_e.nodes.new("ShaderNodeBsdfPrincipled")
    nt_e.links.new(bsdf_e.outputs["BSDF"], out_e.inputs["Surface"])
    n_em = nt_e.nodes.new("ShaderNodeTexImage")
    n_em.image = tex_suite["emissive"]
    nt_e.links.new(n_em.outputs["Color"], bsdf_e.inputs["Base Color"])
    nt_e.links.new(n_em.outputs["Color"], bsdf_e.inputs["Emission Color"])
    bsdf_e.inputs["Emission Strength"].default_value = 3.2
    bsdf_e.inputs["Roughness"].default_value = 0.22
    bsdf_e.inputs["Metallic"].default_value = 0.05

    return {
        "stainless": make_pbr("Mat_304L_Stainless_4K", "stainless", normal_str=1.0),
        "tps": make_pbr("Mat_HexTPS_Ceramic_4K", "tps", normal_str=1.15),
        "raptor": make_pbr("Mat_Raptor_Inconel_2K", "raptor", normal_str=1.10),
        "gunmetal": make_pbr("Mat_Gunmetal_Hardware_2K", "gunmetal", normal_str=1.0),
        "ochre": make_pbr("Mat_SafetyOchre_2K", "ochre", normal_str=0.95),
        "mli": make_pbr("Mat_Cryo_MLI_2K", "mli", normal_str=1.15),
        "emissive": mat_em,
        "lavacrete": make_pbr("Mat_Olympus_Lavacrete_4K", "lavacrete", normal_str=1.25),
    }


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (GODOT COORDINATES, AUTO-UV, CLEAN NORMALS)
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


def add_quad_face(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    uvs: list[tuple[float, float]],
    mat_idx: int,
    smooth: bool = False,
) -> bmesh.types.BMFace | None:
    uv_layer = bm.loops.layers.uv.verify()
    vs = [bm.verts.new(gvec(*p)) for p in pts_g]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    f.material_index = mat_idx
    f.smooth = smooth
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
    uv_rect: tuple[float, float, float, float] = (0.04, 0.04, 0.46, 0.46),
    cap_ends: bool = True,
    smooth: bool = True,
) -> list:
    v0 = gvec(*p0_g)
    v1 = gvec(*p1_g)
    axis = v1 - v0
    length = axis.length
    if length < 1e-5:
        return []
    z_dir = axis / length
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_dir = up_ref.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    uv_layer = bm.loops.layers.uv.verify()
    u0, v0_uv, u1, v1_uv = uv_rect
    du, dv = u1 - u0, v1_uv - v0_uv

    ring0 = []
    ring1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        off = x_dir * ca + y_dir * sa
        ring0.append(bm.verts.new(v0 + off * r0))
        ring1.append(bm.verts.new(v1 + off * r1))

    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = smooth
        ui = u0 + (i / segs) * du
        uj = u0 + ((i + 1) / segs) * du
        f.loops[0][uv_layer].uv = (ui, v0_uv)
        f.loops[1][uv_layer].uv = (uj, v0_uv)
        f.loops[2][uv_layer].uv = (uj, v1_uv)
        f.loops[3][uv_layer].uv = (ui, v1_uv)
        faces.append(f)

    if cap_ends:
        if r0 > 1e-4:
            f0 = bm.faces.new(list(reversed(ring0)))
            f0.material_index = mat_idx
            f0.smooth = False
            for k, lp in enumerate(f0.loops):
                a = 2.0 * math.pi * k / segs
                lp[uv_layer].uv = (u0 + (0.5 + 0.45 * math.cos(a)) * du, v0_uv + (0.5 + 0.45 * math.sin(a)) * dv)
            faces.append(f0)
        if r1 > 1e-4:
            f1 = bm.faces.new(ring1)
            f1.material_index = mat_idx
            f1.smooth = False
            for k, lp in enumerate(f1.loops):
                a = 2.0 * math.pi * k / segs
                lp[uv_layer].uv = (u0 + (0.5 + 0.45 * math.cos(a)) * du, v0_uv + (0.5 + 0.45 * math.sin(a)) * dv)
            faces.append(f1)
    return faces


def add_lathe_ring(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    segs: int,
    center_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    invert: bool = False,
    smooth: bool = True,
    az_start_deg: float = 0.0,
    az_end_deg: float = 360.0,
) -> list:
    """Revolves (radius, local_y) around vertical +Y axis at center_g."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0_uv, u1, v1_uv = uv_rect
    du, dv = u1 - u0, v1_uv - v0_uv
    cx, cy, cz = center_g
    full_circle = abs((az_end_deg - az_start_deg) - 360.0) < 1e-3
    n_cols = segs if full_circle else segs + 1

    # Compute cumulative vertical V along profile
    ys = [p[1] for p in profile_ry]
    y_min, y_max = min(ys), max(ys)
    y_span = max(y_max - y_min, 1e-4)

    rings = []
    for r, py in profile_ry:
        ring = []
        for ic in range(n_cols):
            t = ic / float(segs)
            az = az_start_deg + t * (az_end_deg - az_start_deg)
            sx, sz = az_dir(az)
            ring.append(bm.verts.new(gvec(cx + r * sx, cy + py, cz + r * sz)))
        rings.append(ring)

    faces = []
    for ir in range(len(profile_ry) - 1):
        va = v0_uv + ((profile_ry[ir][1] - y_min) / y_span) * dv
        vb = v0_uv + ((profile_ry[ir + 1][1] - y_min) / y_span) * dv
        for ic in range(segs):
            jc = (ic + 1) % segs if full_circle else (ic + 1)
            ua = u0 + (ic / float(segs)) * du
            ub = u0 + ((ic + 1) / float(segs)) * du
            # Outward normal check: az=0 (+Z) increasing toward +X (+90) moves +X; ir->ir+1 moves +Y.
            # Right-handed (+X) x (+Y) = +Z (OUTWARD!) -> (v_a0, v_a1, v_b1, v_b0)!
            v_a0, v_a1 = rings[ir][ic], rings[ir][jc]
            v_b0, v_b1 = rings[ir + 1][ic], rings[ir + 1][jc]
            if invert:
                verts_q = (v_a0, v_b0, v_b1, v_a1)
                uvs_q = ((ua, va), (ua, vb), (ub, vb), (ub, va))
            else:
                verts_q = (v_a0, v_a1, v_b1, v_b0)
                uvs_q = ((ua, va), (ub, va), (ub, vb), (ua, vb))
            try:
                f = bm.faces.new(verts_q)
            except ValueError:
                continue
            f.material_index = mat_idx
            f.smooth = smooth
            for lp, uv in zip(f.loops, uvs_q):
                lp[uv_layer].uv = uv
            faces.append(f)
    return faces


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
    pivot_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale_g: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bpy.types.Object:
    # Triangulate any n-gon caps (>4 verts) so Blender glTF exporter computes crisp MikkTSpace tangents with ZERO warnings!
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*pivot_g)
    if any(abs(a) > 1e-5 for a in rot_euler_g):
        obj.rotation_mode = "YXZ"
        obj.rotation_euler = geuler_yxz(*rot_euler_g)
    if any(abs(s - 1.0) > 1e-5 for s in scale_g):
        obj.scale = gsize(*scale_g)
    return obj


def make_empty(name: str, parent: bpy.types.Object | None, pos_g: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    emp.location = gvec(*pos_g)
    return emp


# ---------------------------------------------------------------------------
# UV RECT CONSTANTS (MATCHING generate_pbr_suite + generate_stencils.ps1!)
# ---------------------------------------------------------------------------
UV_SS_PLAIN = (0.02, 0.16, 0.22, 0.44)      # Clean brushed 304L stainless steel
UV_SS_DARK = (0.04, 0.02, 0.22, 0.12)       # Weathered lower 304L stainless
UV_SS_PISTON = (0.77, 0.27, 0.98, 0.48)     # Machined chrome hydraulic piston rod
UV_SS_DECK = (0.52, 0.02, 0.73, 0.23)       # Anti-slip diamond-tread cargo deck
UV_SS_PAD_DUST = (0.76, 0.01, 0.99, 0.24)   # Basalt-dusted landing footpad titanium-steel
UV_SS_CREW_HATCH = (0.505, 0.255, 0.745, 0.495)  # Pressurized Crew Hab Deck 2 Airlock placard!

UV_RAP_OUTER = (0.02, 0.02, 0.48, 0.98)     # Fluted heat-blued Inconel bell exterior
UV_RAP_INNER = (0.54, 0.54, 0.96, 0.96)     # Soot-darkened inner throat & thrust dome
UV_RAP_BRAID = (0.54, 0.04, 0.96, 0.46)     # Braided cryo propellant flex duct

UV_GUN_QD_PLATE = (0.01, 0.51, 0.49, 0.99)  # LOX 90K / LCH4 111K QD placard
UV_GUN_DARK = (0.54, 0.54, 0.96, 0.96)      # Bead-blasted dark gunmetal/titanium
UV_GUN_AL = (0.04, 0.04, 0.46, 0.46)        # Brushed anodized Al-7075
UV_GUN_CFRP = (0.54, 0.04, 0.96, 0.46)      # Dark woven CFRP / seals / hoist cable

UV_OCH_CLEAN = (0.05, 0.05, 0.95, 0.45)     # Clean weathered Meridian safety-ochre
UV_OCH_ELEV = (0.01, 0.73, 0.99, 0.99)      # "CREW / CARGO ELEVATOR // MAX 1,200 KG · 4 SUITED"
UV_OCH_GANTRY = (0.01, 0.51, 0.99, 0.71)    # "OVERHEAD GANTRY HOIST // SWL 5,000 KG · SHIP-04"
UV_OCH_HAZARD = (0.02, 0.94, 0.98, 0.995)   # Diagonal safety-ochre/charcoal hazard stripe

UV_MLI_GOLD = (0.04, 0.04, 0.46, 0.96)      # Quilted Gold Kapton MLI
UV_MLI_SILVER = (0.54, 0.04, 0.96, 0.96)    # Quilted Silver Mylar MLI

UV_EM_RED = (0.10, 0.10, 0.40, 0.90)        # Aviation red obstruction beacon
UV_EM_WORK = (0.60, 0.10, 0.90, 0.90)       # Warm-white cargo bay ceiling LED worklight


# ---------------------------------------------------------------------------
# PART 1: STARSHIP 50m HULL + WALKABLE OPEN CARGO BAY INTERIOR
# ---------------------------------------------------------------------------
def build_hull_and_cargo_bay(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> bpy.types.Object:
    print("[GEO] Building Hull_304L_Static (50.0 m hull + ogive + walkable cargo bay interior)...")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    # --- A. OUTER 50.0 m CYLINDER + TANGENT-OGIVE HULL WITH TRUE CARGO BAY CUTOUT ---
    # Vertical Y stations (carefully aligned to skirt stencil [2.8..7.8], cargo bay [24.4..31.2], ogive [33.5..50.0])
    y_stations = [
        SKIRT_Y, 2.80, 4.45, 6.10, 7.80,
        11.40, 15.80, 20.40,
        BAY_Y0, 26.10, 27.80, 29.50, BAY_Y1,
        OGIVE_Y0,
    ]
    # Smooth tangent-ogive stations 33.50 .. 49.15 (12 steps) + hemispherical nosecap 49.15 .. 50.00 (4 steps)
    for oi in range(1, 13):
        y_stations.append(OGIVE_Y0 + (49.15 - OGIVE_Y0) * (oi / 12.0))
    for ci in range(1, 5):
        y_stations.append(49.15 + (NOSE_TOP_Y - 49.15) * (ci / 4.0))

    n_seg = 60  # 6.0 deg per angular step -> exact hit on +-24 deg cargo bay & +-90 deg TPS seam!
    # Angular grid: k = 0..60 maps az = -180 + k*6 deg (so az=0 is +Z at k=30, az=-24 at k=26, az=+24 at k=34!)
    verts_grid = []
    for y in y_stations:
        r = ogive_radius(y)
        row = []
        for k in range(n_seg):
            az = -180.0 + k * (360.0 / n_seg)
            sx, sz = az_dir(az)
            row.append(bm.verts.new(gvec(r * sx, y, r * sz)))
        verts_grid.append(row)

    for iy in range(len(y_stations) - 1):
        y0, y1 = y_stations[iy], y_stations[iy + 1]
        y_mid = 0.5 * (y0 + y1)
        in_bay_y = (y_mid > BAY_Y0 + 1e-3) and (y_mid < BAY_Y1 - 1e-3)
        in_skirt_plate_y = (y_mid > 2.80 + 1e-3) and (y_mid < 7.80 - 1e-3)

        for k in range(n_seg):
            kn = (k + 1) % n_seg
            az0 = -180.0 + k * (360.0 / n_seg)
            az1 = az0 + (360.0 / n_seg)
            az_mid = 0.5 * (az0 + az1)

            # Skip outer wall inside openable Cargo Bay doorway (az in [-24, +24], y in [24.4, 31.2])!
            if in_bay_y and (-BAY_AZ_DEG + 0.1 < az_mid < BAY_AZ_DEG - 0.1):
                continue

            v00 = verts_grid[iy][k]
            v01 = verts_grid[iy][kn]
            v10 = verts_grid[iy + 1][k]
            v11 = verts_grid[iy + 1][kn]
            # Outward normal: v00->v01 goes +X (on +Z face), v00->v10 goes +Y => (+X)x(+Y) = +Z OUTWARD: (v00, v01, v11, v10)!
            f = bm.faces.new((v00, v01, v11, v10))
            f.material_index = m_idx["stainless"]
            f.smooth = True

            # UV assignment:
            # 1) Dedicated 4K Lower Skirt Stencil Plate (y in [2.80, 7.80], az in [-24, +24]) -> Top-Right quadrant!
            if in_skirt_plate_y and (-24.0 + 0.1 < az_mid < 24.0 - 0.1):
                # Map az in [-26, +26] -> U in [0.50, 1.00]; y in [2.80, 7.80] -> V in [0.50, 1.00]
                ua = 0.50 + 0.50 * ((az0 + 26.0) / 52.0)
                ub = 0.50 + 0.50 * ((az1 + 26.0) / 52.0)
                va = 0.50 + 0.50 * ((y0 - 2.80) / 5.00)
                vb = 0.50 + 0.50 * ((y1 - 2.80) / 5.00)
                f.loops[0][uv_layer].uv = (ua, va)
                f.loops[1][uv_layer].uv = (ub, va)
                f.loops[2][uv_layer].uv = (ub, vb)
                f.loops[3][uv_layer].uv = (ua, vb)
            else:
                # Main hull brushed 304L stainless left half (U in [0.00, 0.50], V in [0.00, 1.00])
                # Map leeward az in [-92, +92] cleanly onto [0.00, 0.50] so upper MERIDIAN // SHIP-04 sits centered at az=0!
                if -96.0 <= az_mid <= 96.0:
                    ua = max(0.002, min(0.498, 0.25 + (az0 / 184.0) * 0.50))
                    ub = max(0.002, min(0.498, 0.25 + (az1 / 184.0) * 0.50))
                else:
                    # Windward side (covered by TPS, clean fallback UVs)
                    ua = 0.04
                    ub = 0.12
                va = max(0.001, min(0.999, (y0 - SKIRT_Y) / (NOSE_TOP_Y - SKIRT_Y)))
                vb = max(0.001, min(0.999, (y1 - SKIRT_Y) / (NOSE_TOP_Y - SKIRT_Y)))
                f.loops[0][uv_layer].uv = (ua, va)
                f.loops[1][uv_layer].uv = (ub, va)
                f.loops[2][uv_layer].uv = (ub, vb)
                f.loops[3][uv_layer].uv = (ua, vb)

    # Close very top tiny nosecap hole at y = 50.000 m (normal +Y upward)
    top_ring = verts_grid[-1]
    f_cap = bm.faces.new(top_ring)
    f_cap.material_index = m_idx["stainless"]
    f_cap.smooth = False
    for lp in f_cap.loops:
        lp[uv_layer].uv = (0.25, 0.99)

    # Subtle physical circumferential stainless weld-stiffener collars (excluding doorway opening!)
    for wy in (2.52, 11.40, 20.60, 24.32, 33.50):
        add_lathe_ring(
            bm,
            [(HULL_R, wy - 0.045), (HULL_R + 0.030, wy - 0.025), (HULL_R + 0.030, wy + 0.025), (HULL_R, wy + 0.045)],
            48,
            (0.0, 0.0, 0.0),
            m_idx["stainless"],
            UV_SS_PLAIN,
            invert=False,
            smooth=True,
            az_start_deg=-92.0,
            az_end_deg=92.0,
        )

    # Twin leeward aero-shrouded external LOX/avionics raceway chines on flanks (az = +-68 deg, y = 4.2..33.2 m)
    for sgn in (-1.0, 1.0):
        sx, sz = az_dir(sgn * 68.0)
        add_box(
            bm,
            (sx * (HULL_R + 0.04), 18.70, sz * (HULL_R + 0.04)),
            (0.18, 28.80, 0.24),
            m_idx["stainless"],
            UV_SS_PLAIN,
            bevel=0.04,
            rot_euler_g=(0.0, sgn * 68.0, 0.0),
        )
        # Forward cold-gas RCS thruster cluster pod on upper ogive (y = 44.8 m, az = +-40 deg)
        r_rcs = ogive_radius(44.8)
        rx_d, rz_d = az_dir(sgn * 40.0)
        add_box(
            bm,
            (rx_d * (r_rcs + 0.06), 44.80, rz_d * (r_rcs + 0.06)),
            (0.42, 0.68, 0.24),
            m_idx["gunmetal"],
            UV_GUN_DARK,
            bevel=0.05,
            rot_euler_g=(-12.0, sgn * 40.0, 0.0),
        )

    # --- B. INNER AFT SKIRT LINER, BOTTOM LIP & ENGINE BAY THRUST DOME (y = 2.40..4.60 m) ---
    # Solid bottom skirt lip bridging outer r=4.50 to inner r=4.30 at y=2.40 m
    add_lathe_ring(
        bm,
        [(HULL_R - 0.20, SKIRT_Y), (HULL_R, SKIRT_Y)],
        48,
        (0.0, 0.0, 0.0),
        m_idx["stainless"],
        UV_SS_DARK,
        invert=False,
        smooth=False,
    )
    # Dark soot/thermal inner aft skirt wall + domed thrust-puck ceiling
    add_lathe_ring(
        bm,
        [(HULL_R - 0.20, SKIRT_Y), (HULL_R - 0.20, 4.25), (3.40, 4.42), (1.80, 4.55), (0.08, 4.62)],
        36,
        (0.0, 0.0, 0.0),
        m_idx["raptor"],
        UV_RAP_INNER,
        invert=True,
        smooth=True,
    )
    # 12 radial structural skirt ring-frame gussets visible when walking underneath!
    for gi in range(12):
        az = gi * 30.0
        sx, sz = az_dir(az)
        add_box(
            bm,
            (sx * 4.18, 3.35, sz * 4.18),
            (0.08, 1.82, 0.26),
            m_idx["gunmetal"],
            UV_GUN_DARK,
            bevel=0.015,
            rot_euler_g=(0.0, az, 0.0),
        )

    # --- C. WALKABLE MID-UPPER CARGO BAY INTERIOR (y = 24.40 .. 31.20 m) ---
    bay_r_in = 4.300
    # 1. Curved interior stainless cylinder skin (az from +24 deg around back -Z to +336 deg = -24 deg, inward-facing!)
    add_lathe_ring(
        bm,
        [(bay_r_in, BAY_Y0), (bay_r_in, 26.6), (bay_r_in, 28.9), (bay_r_in, BAY_Y1)],
        32,
        (0.0, 0.0, 0.0),
        m_idx["stainless"],
        UV_SS_PLAIN,
        invert=True,
        smooth=True,
        az_start_deg=BAY_AZ_DEG,
        az_end_deg=360.0 - BAY_AZ_DEG,
    )

    # 2. Structural doorway jamb surround bridging outer hull r=4.50 to inner bay r=4.30 (all 4 edges!)
    # Vertical port & stbd doorway jambs + exterior hinge knuckles
    for sgn in (-1.0, 1.0):
        az_e = sgn * BAY_AZ_DEG
        sx, sz = az_dir(az_e)
        # Beveled jamb post
        add_box(
            bm,
            (sx * 4.38, BAY_MID_Y, sz * 4.38),
            (0.18, BAY_H + 0.16, 0.34),
            m_idx["gunmetal"],
            UV_GUN_DARK,
            bevel=0.025,
            rot_euler_g=(0.0, az_e, 0.0),
        )
        # 4 heavy machined titanium hinge clevis knuckles on outer doorway edge
        for hy in (BAY_Y0 + 0.70, BAY_Y0 + 2.45, BAY_Y0 + 4.35, BAY_Y1 - 0.70):
            add_cyl_between(
                bm,
                (sgn * BAY_HINGE_X, hy - 0.16, BAY_HINGE_Z),
                (sgn * BAY_HINGE_X, hy + 0.16, BAY_HINGE_Z),
                0.085,
                0.085,
                10,
                m_idx["gunmetal"],
                UV_GUN_AL,
            )

    # Horizontal curved doorway threshold sill (bottom y=24.40) & top lintel header (y=31.20)
    # Build solid curved bridge strips closing outer r=4.50 to inner r=4.30
    add_lathe_ring(
        bm,
        [(HULL_R, BAY_Y0), (bay_r_in, BAY_Y0), (bay_r_in, BAY_Y0 - 0.18), (HULL_R, BAY_Y0 - 0.18)],
        12,
        (0.0, 0.0, 0.0),
        m_idx["gunmetal"],
        UV_GUN_DARK,
        invert=False,
        smooth=False,
        az_start_deg=-BAY_AZ_DEG,
        az_end_deg=BAY_AZ_DEG,
    )
    add_lathe_ring(
        bm,
        [(HULL_R, BAY_Y1 + 0.18), (bay_r_in, BAY_Y1 + 0.18), (bay_r_in, BAY_Y1), (HULL_R, BAY_Y1)],
        12,
        (0.0, 0.0, 0.0),
        m_idx["gunmetal"],
        UV_GUN_DARK,
        invert=False,
        smooth=False,
        az_start_deg=-BAY_AZ_DEG,
        az_end_deg=BAY_AZ_DEG,
    )
    # Safety-ochre threshold hazard lip at cargo bay deck edge (y = 24.40 m)
    add_box(bm, (0.0, BAY_Y0 + 0.025, 4.18), (3.54, 0.06, 0.24), m_idx["ochre"], UV_OCH_HAZARD, bevel=0.01)

    # 3. Walkable Anti-Slip Diamond-Tread Cargo Bay Deck Floor (y = 24.40 m, spanning doorway back to rear bulkhead!)
    # Solid thick deck slab from z = -2.75 to z = +4.22 (plus curved wing sides filling out to r = 4.30!)
    n_flr = 24
    flr_top = []
    flr_bot = []
    for i in range(n_flr + 1):
        # Arc from az = -140 deg to +140 deg (covers full walkable floor front of rear bulkhead!)
        az = -142.0 + 284.0 * (i / float(n_flr))
        sx, sz = az_dir(az)
        px = bay_r_in * sx
        pz = max(-2.72, min(4.16, bay_r_in * sz))
        flr_top.append(bm.verts.new(gvec(px, BAY_Y0, pz)))
        flr_bot.append(bm.verts.new(gvec(px, BAY_Y0 - 0.16, pz)))
    # Top walkable deck face (upward normal!)
    f_top = bm.faces.new(flr_top)
    f_top.material_index = m_idx["stainless"]
    f_top.smooth = False
    for lp in f_top.loops:
        c = lp.vert.co  # Blender (x, -z, y)
        u = 0.52 + ((c.x + 4.30) / 8.60) * 0.21
        v = 0.02 + ((-c.y + 2.80) / 7.20) * 0.21
        lp[uv_layer].uv = (max(0.51, min(0.74, u)), max(0.01, min(0.24, v)))
    # Bottom deck underside face
    f_bot = bm.faces.new(list(reversed(flr_bot)))
    f_bot.material_index = m_idx["gunmetal"]
    f_bot.smooth = False
    for lp in f_bot.loops:
        lp[uv_layer].uv = (0.65, 0.65)

    # 12x Recessed Heavy Gunmetal Cargo Tie-Down Floor D-Rings (3x4 grid across walkable deck!)
    for tx in (-1.35, 0.0, +1.35):
        for tz in (-1.75, -0.35, +1.05, +2.45):
            # Recessed pocket plate
            add_box(bm, (tx, BAY_Y0 + 0.012, tz), (0.24, 0.024, 0.24), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.006)
            # Raised forged D-ring staple bar
            add_cyl_between(bm, (tx - 0.06, BAY_Y0 + 0.036, tz), (tx + 0.06, BAY_Y0 + 0.036, tz), 0.018, 0.018, 6, m_idx["ochre"], UV_OCH_CLEAN)

    # 4. Ribbed Stainless Vertical Stringer Ribs & Circumferential Structural Ring Frames (Detail A authentic!)
    for az_rib in (-130.0, -110.0, -90.0, -70.0, -50.0, -32.0, 32.0, 50.0, 70.0, 90.0, 110.0, 130.0):
        sx, sz = az_dir(az_rib)
        add_box(
            bm,
            (sx * (bay_r_in - 0.08), BAY_MID_Y, sz * (bay_r_in - 0.08)),
            (0.09, BAY_H - 0.12, 0.16),
            m_idx["stainless"],
            UV_SS_PLAIN,
            bevel=0.015,
            rot_euler_g=(0.0, az_rib, 0.0),
        )
    # 3 Horizontal circumferential structural ring-frame ribs curving along interior walls
    for ry in (26.10, 27.80, 29.50):
        add_lathe_ring(
            bm,
            [
                (bay_r_in, ry - 0.07),
                (bay_r_in - 0.14, ry - 0.05),
                (bay_r_in - 0.14, ry + 0.05),
                (bay_r_in, ry + 0.07),
            ],
            22,
            (0.0, 0.0, 0.0),
            m_idx["stainless"],
            UV_SS_PLAIN,
            invert=True,
            smooth=False,
            az_start_deg=BAY_AZ_DEG + 1.0,
            az_end_deg=138.0,
        )
        add_lathe_ring(
            bm,
            [
                (bay_r_in, ry - 0.07),
                (bay_r_in - 0.14, ry - 0.05),
                (bay_r_in - 0.14, ry + 0.05),
                (bay_r_in, ry + 0.07),
            ],
            22,
            (0.0, 0.0, 0.0),
            m_idx["stainless"],
            UV_SS_PLAIN,
            invert=True,
            smooth=False,
            az_start_deg=222.0,
            az_end_deg=360.0 - BAY_AZ_DEG - 1.0,
        )

    # 5. Upper Pressurized Ceiling Bulkhead (y = 31.20 m) + Overhead Pressurized Transfer Hatch Collar
    ceil_ring = []
    for i in range(n_flr + 1):
        az = -142.0 + 284.0 * (i / float(n_flr))
        sx, sz = az_dir(az)
        px = bay_r_in * sx
        pz = max(-2.72, min(4.16, bay_r_in * sz))
        ceil_ring.append(bm.verts.new(gvec(px, BAY_Y1, pz)))
    f_ceil = bm.faces.new(list(reversed(ceil_ring)))
    f_ceil.material_index = m_idx["stainless"]
    f_ceil.smooth = False
    for lp in f_ceil.loops:
        lp[uv_layer].uv = (0.12, 0.30)

    # Overhead ceiling circular crew-hab transfer hatch ring (Ø 1.36 m at z = -1.35, y = 31.12 m)
    add_cyl_between(bm, (0.0, BAY_Y1 - 0.14, -1.35), (0.0, BAY_Y1, -1.35), 0.72, 0.76, 16, m_idx["gunmetal"], UV_GUN_DARK)
    add_cyl_between(bm, (0.0, BAY_Y1 - 0.18, -1.35), (0.0, BAY_Y1 - 0.12, -1.35), 0.56, 0.56, 16, m_idx["ochre"], UV_OCH_CLEAN)

    # Fixed Overhead Gantry Crane Support Rails bolted to cargo bay ceiling (y = 30.80..31.18 m)
    for rx_rail in (-0.42, +0.42):
        add_box(bm, (rx_rail, 30.86, +0.65), (0.14, 0.24, 6.40), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.015)
        for bz_br in (-2.20, -0.30, +1.60, +3.50):
            add_box(bm, (rx_rail, 31.06, bz_br), (0.22, 0.22, 0.22), m_idx["gunmetal"], UV_GUN_DARK)
    # Transverse gantry portal crossbeam right inside doorway header
    add_box(bm, (0.0, 30.92, +3.75), (3.55, 0.30, 0.26), m_idx["ochre"], UV_OCH_GANTRY, bevel=0.02)

    # 4 Warm-White Interior Cargo Bay Overhead Worklight LED Strips (illuminates dark interior in QA!)
    for lx_lt in (-1.45, +1.45):
        for lz_lt in (-0.95, +1.85):
            add_box(bm, (lx_lt, BAY_Y1 - 0.06, lz_lt), (0.22, 0.07, 1.45), m_idx["gunmetal"], UV_GUN_DARK)
            add_box(bm, (lx_lt, BAY_Y1 - 0.105, lz_lt), (0.14, 0.03, 1.32), m_idx["emissive"], UV_EM_WORK)

    # 6. Rear Pressurized Crew-Hab Bulkhead Wall & Walk-In Aerospace Pressure Hatch (z = -2.68 m)
    # Full vertical structural bulkhead wall spanning cargo bay rear
    add_box(bm, (0.0, BAY_MID_Y, -2.76), (6.90, BAY_H, 0.22), m_idx["stainless"], UV_SS_PLAIN, bevel=0.02)
    # Structural vertical stiffener pilasters flanking the crew hatch
    for px_p in (-1.20, +1.20, -2.55, +2.55):
        add_box(bm, (px_p, BAY_MID_Y, -2.60), (0.18, BAY_H - 0.10, 0.18), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.02)
    # Upper pressurized equipment mezzanine gallery & silver-MLI ECLSS duct header above hatch (y = 28.4..30.6 m)
    add_box(bm, (0.0, 29.40, -2.42), (5.20, 1.55, 0.45), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.04)
    add_cyl_between(bm, (-2.30, 29.85, -2.14), (+2.30, 29.85, -2.14), 0.18, 0.18, 12, m_idx["mli"], UV_MLI_SILVER)
    add_cyl_between(bm, (-2.30, 29.10, -2.14), (+2.30, 29.10, -2.14), 0.14, 0.14, 12, m_idx["mli"], UV_MLI_GOLD)

    # HERO PRESSURIZED CREW-HAB BULKHEAD HATCH (centered @ x=0, y=24.55..27.25, z=-2.62 -> visible right through open doors!)
    # Heavy bolted gunmetal pressure bezel frame
    add_box(bm, (0.0, 25.92, -2.58), (1.76, 2.66, 0.18), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.03)
    # Hatch door leaf mapped with crisp "PRESSURIZED CREW HAB / DECK 2 AIRLOCK" vector placard!
    # Build explicit front face so placard text is 100% upright and unmirrored when viewed from +Z!
    hx0, hx1 = -0.74, +0.74
    hy0, hy1 = 24.72, 27.12
    hz_f = -2.452
    add_box(bm, (0.0, 25.92, -2.52), (1.48, 2.40, 0.10), m_idx["stainless"], UV_SS_PLAIN, bevel=0.015)
    # Crisp placard front face slightly proud (z = -2.452) facing +Z!
    add_quad_face(
        bm,
        [(hx0, hy0, hz_f), (hx1, hy0, hz_f), (hx1, hy1, hz_f), (hx0, hy1, hz_f)],
        [(0.505, 0.255), (0.745, 0.255), (0.745, 0.495), (0.505, 0.495)],
        m_idx["stainless"],
        smooth=False,
    )
    # Recessed dark aerospace hatch viewport cleanly BELOW "DECK 2 AIRLOCK" placard & ABOVE dogging wheel!
    add_box(bm, (0.0, 26.00, -2.44), (0.48, 0.30, 0.05), m_idx["gunmetal"], UV_GUN_CFRP, bevel=0.015)
    # Dogging wheel hub + octagonal spoke wheel at y = 25.60 m
    add_cyl_between(bm, (0.0, 25.56, -2.47), (0.0, 25.56, -2.35), 0.065, 0.055, 10, m_idx["gunmetal"], UV_GUN_AL)
    for k in range(8):
        a0 = 2.0 * math.pi * k / 8.0
        a1 = 2.0 * math.pi * (k + 1) / 8.0
        r_wh = 0.24
        add_cyl_between(
            bm,
            (r_wh * math.cos(a0), 25.56 + r_wh * math.sin(a0), -2.36),
            (r_wh * math.cos(a1), 25.56 + r_wh * math.sin(a1), -2.36),
            0.024,
            0.024,
            6,
            m_idx["ochre"],
            UV_OCH_CLEAN,
        )
    for k in range(4):
        a = k * math.pi * 0.5 + math.pi * 0.25
        add_cyl_between(
            bm,
            (0.0, 25.56, -2.36),
            (0.24 * math.cos(a), 25.56 + 0.24 * math.sin(a), -2.36),
            0.018,
            0.018,
            6,
            m_idx["ochre"],
            UV_OCH_CLEAN,
        )
    # Vertical crew access ladder on port bulkhead climbing up to upper deck ceiling hatch (x = -1.65 m)
    for lx_lad in (-1.88, -1.42):
        add_cyl_between(bm, (lx_lad, BAY_Y0 + 0.05, -2.48), (lx_lad, BAY_Y1 - 0.15, -2.48), 0.024, 0.024, 6, m_idx["ochre"], UV_OCH_CLEAN)
    for rung_i in range(14):
        ry = BAY_Y0 + 0.45 + rung_i * 0.45
        add_cyl_between(bm, (-1.88, ry, -2.48), (-1.42, ry, -2.48), 0.016, 0.016, 6, m_idx["gunmetal"], UV_GUN_AL)

    # 7. Stowed Side Mars Cargo Pallets (tucked cleanly to Port & Stbd inner walls -> 3.6 m clear center walkway!)
    for sgn, mli_uv in ((-1.0, UV_MLI_GOLD), (+1.0, UV_MLI_SILVER)):
        px_c = sgn * 2.85
        # Aluminum skid frame + strapped quilted MLI flight cargo container
        add_box(bm, (px_c, BAY_Y0 + 0.08, +0.35), (1.18, 0.16, 1.85), m_idx["gunmetal"], UV_GUN_AL, bevel=0.015)
        add_box(bm, (px_c, BAY_Y0 + 0.72, +0.35), (1.06, 1.12, 1.68), m_idx["mli"], mli_uv, bevel=0.05)
        # Safety-ochre cargo tie-down straps wrapping pallet
        for sz_st in (-0.18, +0.88):
            add_box(bm, (px_c, BAY_Y0 + 0.72, sz_st), (1.10, 1.16, 0.07), m_idx["ochre"], UV_OCH_CLEAN)

    return finalize_mesh_obj("Hull_304L_Static", bm, mat_list, root_obj)


# ---------------------------------------------------------------------------
# PART 2: WINDWARD 180° HEXAGONAL CERAMIC TPS HEATSHIELD SHELL (-Z HALF)
# ---------------------------------------------------------------------------
def build_tps_heatshield(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> bpy.types.Object:
    print("[GEO] Building TPS_HeatShield_Static (180 deg windward black hex ceramic tiles)...")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    y_stations = [SKIRT_Y, 6.0, 12.0, 18.0, 24.4, 31.2, OGIVE_Y0]
    for oi in range(1, 13):
        y_stations.append(OGIVE_Y0 + (49.15 - OGIVE_Y0) * (oi / 12.0))
    for ci in range(1, 5):
        y_stations.append(49.15 + (49.94 - 49.15) * (ci / 4.0))

    # Exact windward half: az in [88.5 deg, 271.5 deg] (centered on 180 deg = -Z!)
    az_min = 88.5
    az_max = 271.5
    n_seg = 28
    tps_offset = 0.048
    tile_scale_m = 4.20  # 1 UV tile = 4.20 m x 4.20 m -> 14x16 hex tiles => ~0.30 m true hex pitch!

    grid_out = []
    grid_in = []
    for y in y_stations:
        r_base = ogive_radius(y)
        r_out = r_base + tps_offset
        r_in = r_base - 0.015
        row_o = []
        row_i = []
        for ic in range(n_seg + 1):
            az = az_min + (az_max - az_min) * (ic / float(n_seg))
            sx, sz = az_dir(az)
            row_o.append(bm.verts.new(gvec(r_out * sx, y, r_out * sz)))
            if ic in (0, n_seg):
                row_i.append(bm.verts.new(gvec(r_in * sx, y, r_in * sz)))
            else:
                row_i.append(None)
        grid_out.append(row_o)
        grid_in.append(row_i)

    for iy in range(len(y_stations) - 1):
        y0, y1 = y_stations[iy], y_stations[iy + 1]
        r0 = ogive_radius(y0) + tps_offset
        r1 = ogive_radius(y1) + tps_offset
        v0 = (y0 - SKIRT_Y) / tile_scale_m
        v1 = (y1 - SKIRT_Y) / tile_scale_m
        for ic in range(n_seg):
            az0 = az_min + (az_max - az_min) * (ic / float(n_seg))
            az1 = az_min + (az_max - az_min) * ((ic + 1) / float(n_seg))
            # Radius-aware arc length U keeps hex tiles isotropic even up the tangent-ogive!
            u00 = (math.radians(az0 - 180.0) * r0) / tile_scale_m
            u01 = (math.radians(az1 - 180.0) * r0) / tile_scale_m
            u10 = (math.radians(az0 - 180.0) * r1) / tile_scale_m
            u11 = (math.radians(az1 - 180.0) * r1) / tile_scale_m

            # Outward normal on -Z windward shell: ic->ic+1 goes -X, iy->iy+1 goes +Y => (-X)x(+Y) = -Z OUTWARD!
            f = bm.faces.new((grid_out[iy][ic], grid_out[iy][ic + 1], grid_out[iy + 1][ic + 1], grid_out[iy + 1][ic]))
            f.material_index = m_idx["tps"]
            f.smooth = True
            f.loops[0][uv_layer].uv = (u00, v0)
            f.loops[1][uv_layer].uv = (u01, v0)
            f.loops[2][uv_layer].uv = (u11, v1)
            f.loops[3][uv_layer].uv = (u10, v1)

        # Clean beveled side closure ribbons sealing TPS back to 304L stainless hull at az=88.5 & 271.5 deg!
        f_e0 = bm.faces.new((grid_in[iy][0], grid_out[iy][0], grid_out[iy + 1][0], grid_in[iy + 1][0]))
        f_e0.material_index = m_idx["tps"]
        f_e0.smooth = False
        for lp in f_e0.loops:
            lp[uv_layer].uv = (0.1, 0.1)

        f_e1 = bm.faces.new((grid_out[iy][n_seg], grid_in[iy][n_seg], grid_in[iy + 1][n_seg], grid_out[iy + 1][n_seg]))
        f_e1.material_index = m_idx["tps"]
        f_e1.smooth = False
        for lp in f_e1.loops:
            lp[uv_layer].uv = (0.1, 0.1)

    return finalize_mesh_obj("TPS_HeatShield_Static", bm, mat_list, root_obj)


# ---------------------------------------------------------------------------
# PART 3: AFT CRYO QD UMBILICAL PANEL (EXACT LIVE MATE POINT +1.15, 4.45, +4.46!)
# ---------------------------------------------------------------------------
def build_aft_cryo_qd_panel(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> bpy.types.Object:
    print("[GEO] Building Aft_Cryo_QD_Panel @ exact (+1.150, 4.450, +4.460)...")
    bm = bmesh.new()

    # Local origin sits right at exact mate point (+1.150, 4.450, +4.460)
    # Hull surface at x=+1.15 is z=4.351 (local z = -0.109), hull outward angle az = +14.81 deg!
    # Shift recessed housing slightly deeper so BOTH LOX (+0.894) & LCH4 (+1.406) male QD nozzles protrude proudly & evenly to z=+4.460!
    az_qd = math.degrees(math.atan2(QD_X, math.sqrt(HULL_R * HULL_R - QD_X * QD_X)))  # +14.805 deg
    z_hull_local = math.sqrt(HULL_R * HULL_R - QD_X * QD_X) - QD_Z - 0.065  # -0.174 m

    # Heavy bolted gunmetal armored QD housing frame nested cleanly into hull curve
    add_box(bm, (0.0, 0.0, z_hull_local - 0.03), (1.08, 1.34, 0.24), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.025, rot_euler_g=(0.0, az_qd, 0.0))
    # Outer stainless beveled flange collar framing the QD pocket
    for dy_bar in (-0.65, +0.65):
        add_box(bm, (0.0, dy_bar, z_hull_local + 0.07), (1.14, 0.08, 0.18), m_idx["stainless"], UV_SS_PLAIN, bevel=0.015, rot_euler_g=(0.0, az_qd, 0.0))
    for dx_bar in (-0.53, +0.53):
        rad = math.radians(az_qd)
        add_box(
            bm,
            (dx_bar * math.cos(rad), 0.0, z_hull_local + 0.07 - dx_bar * math.sin(rad)),
            (0.08, 1.36, 0.18),
            m_idx["stainless"],
            UV_SS_PLAIN,
            bevel=0.015,
            rot_euler_g=(0.0, az_qd, 0.0),
        )
    # Recessed placard backplate ("LOX 90K / LCH4 111K / PURGE N2 BEFORE DEMATE")
    rad = math.radians(az_qd)
    ca, sa = math.cos(rad), math.sin(rad)
    px_w, py_h = 0.45, 0.56
    pz_b = z_hull_local + 0.095
    p_bl = (-px_w * ca, -py_h, pz_b + px_w * sa)
    p_br = (+px_w * ca, -py_h, pz_b - px_w * sa)
    p_tr = (+px_w * ca, +py_h, pz_b - px_w * sa)
    p_tl = (-px_w * ca, +py_h, pz_b + px_w * sa)
    add_quad_face(bm, [p_bl, p_br, p_tr, p_tl], [(0.01, 0.51), (0.49, 0.51), (0.49, 0.99), (0.01, 0.99)], m_idx["gunmetal"])

    # Hinged protective blast-cover door swung open above the QD panel (+105 deg!)
    add_box(bm, (0.0, +0.77, z_hull_local + 0.38), (1.04, 0.08, 0.58), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.015, rot_euler_g=(-18.0, az_qd, 0.0))
    add_box(bm, (0.0, +0.77, z_hull_local + 0.66), (1.04, 0.08, 0.06), m_idx["ochre"], UV_OCH_HAZARD, rot_euler_g=(-18.0, az_qd, 0.0))

    # Twin Exact-Coordinate Cryogenic Quick-Disconnect Male Coupling Ports!
    #   LOX @ world (+0.894, 4.450, +4.460) -> local (-0.256, 0.000, 0.000)
    #   LCH4 @ world (+1.406, 4.450, +4.460) -> local (+0.256, 0.000, 0.000)
    for dx_port, mli_uv in ((QD_LOX_X - QD_X, UV_MLI_GOLD), (QD_CH4_X - QD_X, UV_MLI_SILVER)):
        z_plate_at_port = pz_b - dx_port * math.tan(rad)
        # Recessed bulkhead manifold flange -> protruding male QD poppet nozzle terminating EXACTLY at local z = +0.025!
        add_cyl_between(bm, (dx_port, 0.0, z_plate_at_port - 0.03), (dx_port, 0.0, -0.025), 0.140, 0.132, 14, m_idx["gunmetal"], UV_GUN_AL)
        add_cyl_between(bm, (dx_port, 0.0, -0.025), (dx_port, 0.0, +0.045), 0.106, 0.092, 14, m_idx["stainless"], UV_SS_PISTON)
        # Locking collar ring + quilted MLI flex jacket around lower manifold elbow
        add_cyl_between(bm, (dx_port, 0.0, -0.005), (dx_port, 0.0, +0.020), 0.125, 0.125, 12, m_idx["ochre"], UV_OCH_CLEAN)
        # Lower insulated braided cryo feed pipe looping down from QD port into lower aft skirt cavity (Detail B look!)
        add_cyl_between(bm, (dx_port, -0.04, +0.015), (dx_port * 0.92, -0.44, +0.08), 0.070, 0.066, 10, m_idx["mli"], mli_uv)
        add_cyl_between(bm, (dx_port * 0.92, -0.44, +0.08), (dx_port * 0.85, -0.84, -0.04), 0.066, 0.062, 10, m_idx["raptor"], UV_RAP_BRAID)
        add_cyl_between(bm, (dx_port * 0.85, -0.84, -0.04), (dx_port * 0.80, -1.20, -0.26), 0.062, 0.060, 10, m_idx["raptor"], UV_RAP_BRAID)
        # Upper pressure relief & N2 purge valve stub above each QD port
        add_cyl_between(bm, (dx_port, +0.34, z_plate_at_port - 0.02), (dx_port, +0.34, +0.04), 0.046, 0.040, 10, m_idx["gunmetal"], UV_GUN_AL)
        add_box(bm, (dx_port, +0.34, +0.05), (0.12, 0.04, 0.04), m_idx["ochre"], UV_OCH_CLEAN)

    return finalize_mesh_obj("Aft_Cryo_QD_Panel", bm, mat_list, root_obj, pivot_g=(QD_X, QD_Y, QD_Z))


# ---------------------------------------------------------------------------
# PART 4: 6x RAPTOR ENGINE CLUSTER (3 SL + 3 RVAC HOLLOW INCONEL BELLS + TURBOPUMPS)
# ---------------------------------------------------------------------------
def _add_raptor_engine(
    bm: bmesh.types.BMesh,
    center_xz: tuple[float, float],
    y_lip: float,
    height: float,
    r_exit: float,
    r_throat: float,
    segs: int,
    n_hoops: int,
    add_tvc: bool,
    m_idx: dict,
) -> None:
    cx, cz = center_xz
    wall_t = 0.045 if r_exit > 0.9 else 0.036

    # Rao parabolic nozzle outer & inner contours (8 smooth rings from lip up to throat!)
    outer_prof = []
    inner_prof = []
    n_steps = 8
    for i in range(n_steps + 1):
        t = i / float(n_steps)  # 0 = exit lip, 1 = throat
        # Authentic Rao bell curve: rapid flare near throat, gentle angle at exit lip
        r_o = r_throat + (r_exit - r_throat) * math.pow(1.0 - t, 0.62)
        y_p = y_lip + height * t
        outer_prof.append((r_o, y_p))
        inner_prof.append((max(0.06, r_o - wall_t), y_p))

    # Outer regeneratively-cooled fluted heat-blued Inconel shell
    add_lathe_ring(bm, outer_prof, segs, (cx, 0.0, cz), m_idx["raptor"], UV_RAP_OUTER, invert=False, smooth=True)
    # Inner soot-coated hollow chamber cavity (walk underneath & look right up into the bell!)
    add_lathe_ring(bm, inner_prof, segs, (cx, 0.0, cz), m_idx["raptor"], UV_RAP_INNER, invert=True, smooth=True)
    # Solid beveled exit lip connecting outer wall to inner cavity
    add_lathe_ring(
        bm,
        [(r_exit - wall_t, y_lip), (r_exit, y_lip)],
        segs,
        (cx, 0.0, cz),
        m_idx["raptor"],
        UV_RAP_OUTER,
        invert=False,
        smooth=False,
    )
    # Dark combustion chamber injector faceplate at throat top
    add_cyl_between(bm, (cx, y_lip + height - 0.04, cz), (cx, y_lip + height + 0.04, cz), r_throat, r_throat, 12, m_idx["gunmetal"], UV_GUN_DARK)

    # Regenerative-cooling manifold stiffening hoop rings around nozzle exterior
    for hi in range(n_hoops):
        th = 0.14 + (0.72 * hi / max(1, n_hoops - 1))
        r_h = r_throat + (r_exit - r_throat) * math.pow(1.0 - th, 0.62)
        y_h = y_lip + height * th
        add_lathe_ring(
            bm,
            [(r_h - 0.005, y_h - 0.032), (r_h + 0.032, y_h - 0.022), (r_h + 0.032, y_h + 0.022), (r_h - 0.005, y_h + 0.032)],
            segs,
            (cx, 0.0, cz),
            m_idx["gunmetal"],
            UV_GUN_AL,
            invert=False,
            smooth=True,
        )

    # Powerhead, Oxygen/Methane Turbopump Volute Housings & Braided Cryo Feed Downcomers (y = y_lip+h .. 4.55 m!)
    y_ph0 = y_lip + height
    y_ph1 = min(4.52, y_ph0 + 0.78)
    # Main combustion chamber & gimbal collar
    add_cyl_between(bm, (cx, y_ph0, cz), (cx, y_ph1, cz), r_throat * 1.18, r_throat * 1.30, 12, m_idx["stainless"], UV_SS_PLAIN)
    # Twin side turbopump volute housings (LOX + CH4 preburners) wrapped in thermal foil/Inconel
    r_tp = r_throat * 1.55
    for k in range(2):
        ang = k * math.pi + 0.45
        tx = cx + math.cos(ang) * r_tp
        tz = cz + math.sin(ang) * r_tp
        add_cyl_between(bm, (tx, y_ph0 + 0.08, tz), (tx, y_ph1 - 0.02, tz), 0.16, 0.19, 10, m_idx["gunmetal"], UV_GUN_DARK)
        # Curved braided cryo transfer duct from turbopump up into thrust dome
        add_cyl_between(bm, (tx, y_ph0 + 0.24, tz), (cx + math.cos(ang) * (r_tp * 1.35), y_ph1 + 0.06, cz + math.sin(ang) * (r_tp * 1.35)), 0.075, 0.075, 8, m_idx["raptor"], UV_RAP_BRAID)

    # Twin TVC hydraulic gimbal actuators on the 3 Sea-Level center engines!
    if add_tvc:
        for k in range(2):
            ang = k * math.pi * 0.5 + 0.35
            p_bell = (cx + math.cos(ang) * (r_throat * 1.45), y_ph0 - 0.25, cz + math.sin(ang) * (r_throat * 1.45))
            p_dome = (cx + math.cos(ang) * (r_throat * 2.40), 4.42, cz + math.sin(ang) * (r_throat * 2.40))
            p_mid = tuple(0.5 * (p_bell[j] + p_dome[j]) for j in range(3))
            add_cyl_between(bm, p_dome, p_mid, 0.055, 0.055, 8, m_idx["gunmetal"], UV_GUN_DARK)
            add_cyl_between(bm, p_mid, p_bell, 0.036, 0.036, 8, m_idx["stainless"], UV_SS_PISTON)


def build_raptor_cluster(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> bpy.types.Object:
    print("[GEO] Building Raptor_Engine_Cluster (3x SL + 3x RVac hollow Inconel bells + turbopumps)...")
    bm = bmesh.new()

    # 3 Center Sea-Level Raptors (az = 60, 180, 300 deg from +Z, r_ring = 1.08 m, exit OD = 1.30 m, y_lip = 2.15 m)
    for az in (60.0, 180.0, 300.0):
        sx, sz = az_dir(az)
        _add_raptor_engine(bm, (sx * 1.08, sz * 1.08), 2.15, 1.55, 0.65, 0.21, 18, 3, True, m_idx)

    # 3 Outer Raptor Vacuum (RVac) Engines (az = 0, 120, 240 deg from +Z, r_ring = 2.74 m, exit OD = 2.30 m, y_lip = 1.65 m)
    for az in (0.0, 120.0, 240.0):
        sx, sz = az_dir(az)
        _add_raptor_engine(bm, (sx * 2.74, sz * 2.74), 1.65, 2.25, 1.15, 0.27, 24, 5, False, m_idx)

    # Central thrust-puck cryo manifold collector ring (y = 4.18 m) tying engine bay together
    add_cyl_between(bm, (0.0, 4.10, 0.0), (0.0, 4.55, 0.0), 0.72, 0.85, 16, m_idx["mli"], UV_MLI_GOLD)

    return finalize_mesh_obj("Raptor_Engine_Cluster", bm, mat_list, root_obj)


# ---------------------------------------------------------------------------
# PART 5: 6x TELESCOPING HEAVY MARS LANDING LEGS (14.62 m STANCE, y_min = 0.0000 m!)
# ---------------------------------------------------------------------------
def build_landing_legs(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> bpy.types.Object:
    print("[GEO] Building LandingLegs_Group (6x telescoping legs, 14.62 m stance, y_min=0.0000 m exact)...")
    bm = bmesh.new()

    for az in LEG_AZ_DEGS:
        sx, sz = az_dir(az)
        # Tangent vector perpendicular to radial direction
        tx, tz = sz, -sx

        # 1. Sculpted Aerodynamic Upper Leg Fairing Housing bolted to aft skirt (y = 2.52 .. 4.78 m)
        # Note: stays strictly <= 4.78 m so aft flaps at y >= 5.05 m have +0.27 m clear gap!
        add_box(
            bm,
            (sx * 4.56, 3.60, sz * 4.56),
            (0.86, 2.10, 0.62),
            m_idx["stainless"],
            UV_SS_DARK,
            bevel=0.09,
            rot_euler_g=(0.0, az, 0.0),
        )
        # Tapered aerodynamic fairing nosecap crowning the housing (y = 4.55 .. 4.78 m)
        add_cyl_between(
            bm,
            (sx * 4.54, 4.52, sz * 4.54),
            (sx * 4.48, 4.78, sz * 4.48),
            0.34,
            0.14,
            10,
            m_idx["stainless"],
            UV_SS_PLAIN,
        )
        # Dark recessed leg hinge clevis pocket inside fairing
        add_box(
            bm,
            (sx * 4.70, 3.85, sz * 4.70),
            (0.56, 1.35, 0.36),
            m_idx["gunmetal"],
            UV_GUN_DARK,
            bevel=0.03,
            rot_euler_g=(0.0, az, 0.0),
        )

        # 2. Main 2-Stage Telescoping Oleo-Pneumatic Strut (hull top pivot -> circular footpad gimbal!)
        p_top = (sx * 4.62, 4.52, sz * 4.62)
        p_ankle = (sx * LEG_FOOT_R, 0.36, sz * LEG_FOOT_R)
        p_mid = tuple(p_top[i] + (p_ankle[i] - p_top[i]) * 0.54 for i in range(3))
        p_collar0 = tuple(p_top[i] + (p_ankle[i] - p_top[i]) * 0.49 for i in range(3))
        p_collar1 = tuple(p_top[i] + (p_ankle[i] - p_top[i]) * 0.56 for i in range(3))

        # Upper outer hydraulic barrel (brushed stainless/titanium)
        add_cyl_between(bm, p_top, p_mid, 0.225, 0.215, 14, m_idx["stainless"], UV_SS_PLAIN)
        # Muted safety-ochre crush-core stroke indicator collar & hydraulic gland seal!
        add_cyl_between(bm, p_collar0, p_collar1, 0.252, 0.252, 14, m_idx["ochre"], UV_OCH_CLEAN)
        add_cyl_between(bm, p_collar1, tuple(p_top[i] + (p_ankle[i] - p_top[i]) * 0.59 for i in range(3)), 0.235, 0.205, 14, m_idx["gunmetal"], UV_GUN_DARK)
        # Lower telescoping polished chrome/stainless piston rod
        add_cyl_between(bm, p_mid, p_ankle, 0.150, 0.145, 12, m_idx["stainless"], UV_SS_PISTON)

        # 3. Twin Diagonal A-Frame Lateral Drag Braces (aft skirt ring -> footpad ankle clevis!)
        for sgn in (-1.0, 1.0):
            az_anc = az + sgn * 11.2
            ax_d, az_d = az_dir(az_anc)
            p_anc = (ax_d * 4.46, 2.66, az_d * 4.46)
            p_ear = (sx * LEG_FOOT_R + tx * (sgn * 0.22), 0.34, sz * LEG_FOOT_R + tz * (sgn * 0.22))
            # Skirt attachment clevis boss
            add_box(bm, p_anc, (0.24, 0.28, 0.28), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.02, rot_euler_g=(0.0, az_anc, 0.0))
            # Brushed titanium A-frame drag tube
            add_cyl_between(bm, p_anc, p_ear, 0.088, 0.082, 10, m_idx["gunmetal"], UV_GUN_AL)
            # Lower end clevis collar
            p_clev = tuple(p_ear[i] + (p_anc[i] - p_ear[i]) * 0.10 for i in range(3))
            add_cyl_between(bm, p_ear, p_clev, 0.108, 0.102, 8, m_idx["gunmetal"], UV_GUN_DARK)

        # 4. Inner Compression Secondary Drag Link (inner skirt lip -> mid-strut yoke, Detail B/C authenticity!)
        p_in_anc = (sx * 4.30, 2.50, sz * 4.30)
        add_cyl_between(bm, p_in_anc, p_mid, 0.095, 0.095, 8, m_idx["gunmetal"], UV_GUN_DARK)
        add_cyl_between(bm, (sx * 4.30, 2.46, sz * 4.30), (sx * 4.30, 2.62, sz * 4.30), 0.14, 0.14, 8, m_idx["gunmetal"], UV_GUN_DARK)

        # 5. Wide Articulated Circular Basalt-Dusted Crush-Core Sand-Pad (Ø 1.920 m, y_min = 0.0000 m EXACT!)
        fx, fz = sx * LEG_FOOT_R, sz * LEG_FOOT_R
        # Stepped circular dish pad resting strictly flush at y = 0.0000 m!
        add_cyl_between(bm, (fx, 0.0000, fz), (fx, 0.075, fz), LEG_PAD_R, LEG_PAD_R, 20, m_idx["stainless"], UV_SS_PAD_DUST)
        add_cyl_between(bm, (fx, 0.075, fz), (fx, 0.220, fz), LEG_PAD_R, 0.720, 20, m_idx["stainless"], UV_SS_PAD_DUST)
        # Central spherical ankle ball-and-socket gimbal turret
        add_cyl_between(bm, (fx, 0.215, fz), (fx, 0.440, fz), 0.440, 0.340, 14, m_idx["gunmetal"], UV_GUN_DARK)
        add_cyl_between(bm, (fx, 0.320, fz), (fx, 0.480, fz), 0.240, 0.220, 12, m_idx["gunmetal"], UV_GUN_AL)
        # 6 radial structural reinforcement gusset ribs on top of the circular sand-pad!
        for ri in range(6):
            r_az = az + ri * 60.0
            rx_d, rz_d = az_dir(r_az)
            add_box(
                bm,
                (fx + rx_d * 0.56, 0.20, fz + rz_d * 0.56),
                (0.08, 0.12, 0.52),
                m_idx["gunmetal"],
                UV_GUN_DARK,
                bevel=0.015,
                rot_euler_g=(12.0, r_az, 0.0),
            )

    return finalize_mesh_obj("LandingLegs_Group", bm, mat_list, root_obj)


# ---------------------------------------------------------------------------
# PART 6: 4x ARTICULATED AERO FLAPS (2 AFT + 2 FORWARD CANARDS w/ TPS & HINGE PODS)
# ---------------------------------------------------------------------------
def _build_aero_flap(
    name: str,
    side: float,
    pivot_g: tuple[float, float, float],
    x_r0: float,
    x_r1: float,
    y_r0: float,
    y_r1: float,
    x_tip: float,
    y_t0: float,
    y_t1: float,
    t_root: float,
    t_tip: float,
    z_cant: float,
    pod_r: float,
    mat_list: list,
    m_idx: dict,
    root_obj: bpy.types.Object,
) -> bpy.types.Object:
    bm = bmesh.new()
    px, py, pz = pivot_g

    def to_loc(gx: float, gy: float, gz: float) -> tuple[float, float, float]:
        return (gx - px, gy - py, gz - pz)

    # 1. Sculpted Aerodynamic Hinge Pod Fairing along flap root (with tapered ogival top & bottom caps!)
    p_bot = to_loc(side * (x_r0 + 0.04), y_r0, 0.05)
    p_top = to_loc(side * (x_r1 + 0.04), y_r1, 0.05)
    p_cap_b = to_loc(side * (x_r0 - 0.02), y_r0 - pod_r * 1.4, 0.05)
    p_cap_t = to_loc(side * (x_r1 - 0.02), y_r1 + pod_r * 1.5, 0.05)
    add_cyl_between(bm, p_bot, p_top, pod_r, pod_r * 0.85, 14, m_idx["stainless"], UV_SS_PLAIN)
    add_cyl_between(bm, p_cap_b, p_bot, pod_r * 0.25, pod_r, 12, m_idx["stainless"], UV_SS_DARK)
    add_cyl_between(bm, p_top, p_cap_t, pod_r * 0.85, pod_r * 0.22, 12, m_idx["tps"], (0.0, 0.0, 0.4, 0.4))
    # Dark ceramic thermal hinge gap seal strip along windward root
    add_cyl_between(bm, to_loc(side * (x_r0 + 0.14), y_r0 + 0.1, -0.22), to_loc(side * (x_r1 + 0.14), y_r1 - 0.1, -0.22), pod_r * 0.55, pod_r * 0.48, 10, m_idx["gunmetal"], UV_GUN_CFRP)

    # 2. Cambered Beveled Airfoil Flap Blade (Leeward +Z = Brushed 304L Stainless; Windward -Z & Leading/Tip Edge = Hex TPS!)
    hr = t_root * 0.5
    ht = t_tip * 0.5
    # Root 4 corners & Tip 4 corners (local to pivot!)
    lr0 = to_loc(side * x_r0, y_r0, +hr)
    lr1 = to_loc(side * x_r1, y_r1, +hr)
    lt1 = to_loc(side * x_tip, y_t1, z_cant + ht)
    lt0 = to_loc(side * x_tip, y_t0, z_cant + ht)

    wr0 = to_loc(side * x_r0, y_r0, -hr)
    wr1 = to_loc(side * x_r1, y_r1, -hr)
    wt1 = to_loc(side * x_tip, y_t1, z_cant - ht)
    wt0 = to_loc(side * x_tip, y_t0, z_cant - ht)

    # Leading edge blackened TPS bevel lip (extends slightly proud on leading edge & outer tip!)
    le_r1 = to_loc(side * x_r1, y_r1 + 0.10, 0.0)
    le_t1 = to_loc(side * (x_tip + 0.08), y_t1 + 0.06, z_cant)
    tip_t0 = to_loc(side * (x_tip + 0.08), y_t0 - 0.04, z_cant)

    # Scale TPS UVs cleanly to match ~0.30 m hex tiles (4.20 m per UV tile)
    span_w = abs(x_tip - x_r0)
    chord_h = abs(y_r1 - y_r0)
    tu = span_w / 4.20
    tv = chord_h / 4.20

    # Check winding carefully!
    # In Godot, for +X wing (side > 0):
    #   +Z leeward face: outward normal is +Z. Looking from +Z: lr1 (left-top), lt1 (right-top), lt0 (right-bot), lr0 (left-bot) -> CCW is (lr0, lt0, lt1, lr1)!
    #   Wait: gvec maps (gx, gy, gz) -> Blender (gx, -gz, gy) which is a RIGHT-HANDED rotation (+90 deg around X)!
    #   Right-handed preserves orientation! So in Godot right-handed coords, CCW from outside = outward normal!
    if side > 0.0:
        # Leeward (+Z) brushed 304L stainless face
        add_quad_face(bm, [lr0, lt0, lt1, lr1], [(0.04, 0.14), (0.34, 0.14), (0.34, 0.56), (0.04, 0.56)], m_idx["stainless"])
        # Windward (-Z) matte black hex ceramic TPS face
        add_quad_face(bm, [wt0, wr0, wr1, wt1], [(0.0, 0.0), (tu, 0.0), (tu, tv), (0.0, tv)], m_idx["tps"])
        # Beveled Blackened TPS Swept Leading Edge (2 facets forming crisp airfoil prow!)
        add_quad_face(bm, [lr1, lt1, le_t1, le_r1], [(0.0, 0.0), (tu, 0.0), (tu, 0.25), (0.0, 0.25)], m_idx["tps"])
        add_quad_face(bm, [le_r1, le_t1, wt1, wr1], [(0.0, 0.25), (tu, 0.25), (tu, 0.50), (0.0, 0.50)], m_idx["tps"])
        # Outer Tip Edge (Blackened TPS beveled edge)
        add_quad_face(bm, [lt0, tip_t0, le_t1, lt1], [(0.0, 0.0), (0.25, 0.0), (0.25, tv * 0.6), (0.0, tv * 0.6)], m_idx["tps"])
        add_quad_face(bm, [tip_t0, wt0, wt1, le_t1], [(0.25, 0.0), (0.50, 0.0), (0.50, tv * 0.6), (0.25, tv * 0.6)], m_idx["tps"])
        # Bottom Trailing Edge (stainless/gunmetal heat-tinted closeout)
        add_quad_face(bm, [wr0, wt0, lt0, lr0], [(0.54, 0.54), (0.94, 0.54), (0.94, 0.94), (0.54, 0.94)], m_idx["gunmetal"])
        # Root closeout cap (inside hinge pod)
        add_quad_face(bm, [wr0, lr0, lr1, wr1], [(0.54, 0.54), (0.94, 0.54), (0.94, 0.94), (0.54, 0.94)], m_idx["gunmetal"])
    else:
        # Mirror winding for -X (Port) flap so ALL normals point strictly outward!
        add_quad_face(bm, [lt0, lr0, lr1, lt1], [(0.04, 0.14), (0.34, 0.14), (0.34, 0.56), (0.04, 0.56)], m_idx["stainless"])
        add_quad_face(bm, [wr0, wt0, wt1, wr1], [(0.0, 0.0), (tu, 0.0), (tu, tv), (0.0, tv)], m_idx["tps"])
        add_quad_face(bm, [lt1, lr1, le_r1, le_t1], [(0.0, 0.0), (tu, 0.0), (tu, 0.25), (0.0, 0.25)], m_idx["tps"])
        add_quad_face(bm, [le_t1, le_r1, wr1, wt1], [(0.0, 0.25), (tu, 0.25), (tu, 0.50), (0.0, 0.50)], m_idx["tps"])
        add_quad_face(bm, [tip_t0, lt0, lt1, le_t1], [(0.0, 0.0), (0.25, 0.0), (0.25, tv * 0.6), (0.0, tv * 0.6)], m_idx["tps"])
        add_quad_face(bm, [wt0, tip_t0, le_t1, wt1], [(0.25, 0.0), (0.50, 0.0), (0.50, tv * 0.6), (0.25, tv * 0.6)], m_idx["tps"])
        add_quad_face(bm, [wt0, wr0, lr0, lt0], [(0.54, 0.54), (0.94, 0.54), (0.94, 0.94), (0.54, 0.94)], m_idx["gunmetal"])
        add_quad_face(bm, [lr0, wr0, wr1, lr1], [(0.54, 0.54), (0.94, 0.54), (0.94, 0.94), (0.54, 0.94)], m_idx["gunmetal"])

    # Subtle structural actuator rib ridge on leeward stainless side
    p_rib0 = to_loc(side * (x_r0 + 0.35), 0.5 * (y_r0 + y_r1), hr + 0.02)
    p_rib1 = to_loc(side * (x_tip - 0.45), 0.5 * (y_t0 + y_t1), z_cant + ht + 0.01)
    add_cyl_between(bm, p_rib0, p_rib1, 0.06, 0.03, 6, m_idx["stainless"], UV_SS_PLAIN)

    return finalize_mesh_obj(name, bm, mat_list, root_obj, pivot_g=pivot_g)


def build_all_aero_flaps(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> None:
    print("[GEO] Building 4x Articulated Aero Flaps (2 Aft + 2 Forward Canards w/ TPS leading edges)...")
    # Aft Flaps: y = 5.05..16.25 m (cleanly +0.27 m clear above +-X landing leg fairings!), span x = +-8.65 m
    _build_aero_flap("AeroFlap_Aft_Port", -1.0, (-4.48, 10.65, 0.05), 4.42, 4.42, 5.05, 16.25, 8.65, 4.95, 11.45, 0.62, 0.24, 0.72, 0.45, mat_list, m_idx, root_obj)
    _build_aero_flap("AeroFlap_Aft_Stbd", +1.0, (+4.48, 10.65, 0.05), 4.42, 4.42, 5.05, 16.25, 8.65, 4.95, 11.45, 0.62, 0.24, 0.72, 0.45, mat_list, m_idx, root_obj)

    # Forward Canard Flaps: y = 37.40..44.60 m following tangent-ogive taper out to x = +-6.55 m
    r_f0 = ogive_radius(37.40)
    r_f1 = ogive_radius(44.60)
    r_fm = 0.5 * (r_f0 + r_f1)
    _build_aero_flap("AeroFlap_Fwd_Port", -1.0, (-r_fm, 41.00, 0.04), r_f0 - 0.14, r_f1 - 0.14, 37.40, 44.60, 6.55, 38.00, 42.10, 0.42, 0.18, 0.58, 0.28, mat_list, m_idx, root_obj)
    _build_aero_flap("AeroFlap_Fwd_Stbd", +1.0, (+r_fm, 41.00, 0.04), r_f0 - 0.14, r_f1 - 0.14, 37.40, 44.60, 6.55, 38.00, 42.10, 0.42, 0.18, 0.58, 0.28, mat_list, m_idx, root_obj)


# ---------------------------------------------------------------------------
# PART 7: OPENABLE CLAMSHELL PAYLOAD DOORS, OVERHEAD WINCH DAVIT & CREW ELEVATOR
# ---------------------------------------------------------------------------
def build_payload_doors_and_elevator(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> None:
    print("[GEO] Building PayloadDoor_Port/Stbd, WinchDavit_Arm, WinchCable_Scalable & CrewElevator_Platform...")

    # --- A. CURVED DOUBLE-WALLED CLAMSHELL PAYLOAD DOORS (Port & Stbd) ---
    # Built in CLOSED local coords around exact hinge line (+-BAY_HINGE_X, BAY_MID_Y, BAY_HINGE_Z)
    # Exported swung open +-102 deg (setting rot_y = 0.0 in Godot closes them 100% flush into the 9.0m hull!)
    for name, sgn, open_yaw in (("PayloadDoor_Port", -1.0, -102.0), ("PayloadDoor_Stbd", +1.0, +102.0)):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.verify()
        px, py, pz = sgn * BAY_HINGE_X, BAY_MID_Y, BAY_HINGE_Z

        # Azimuth span for this door leaf: Port = [-24 deg .. -0.3 deg], Stbd = [+0.3 deg .. +24 deg]
        az_a = -BAY_AZ_DEG if sgn < 0 else 0.25
        az_b = -0.25 if sgn < 0 else BAY_AZ_DEG
        n_arc = 6
        r_out = HULL_R + 0.015
        r_in = HULL_R - 0.120
        y_lo = -BAY_H * 0.5 + 0.03
        y_hi = +BAY_H * 0.5 - 0.03

        # Outer & inner curved skin vertices
        o_bot, o_top, i_bot, i_top = [], [], [], []
        for ic in range(n_arc + 1):
            az = az_a + (az_b - az_a) * (ic / float(n_arc))
            sx, sz = az_dir(az)
            o_bot.append(bm.verts.new(gvec(r_out * sx - px, y_lo, r_out * sz - pz)))
            o_top.append(bm.verts.new(gvec(r_out * sx - px, y_hi, r_out * sz - pz)))
            i_bot.append(bm.verts.new(gvec(r_in * sx - px, y_lo, r_in * sz - pz)))
            i_top.append(bm.verts.new(gvec(r_in * sx - px, y_hi, r_in * sz - pz)))

        for ic in range(n_arc):
            u0 = 0.08 + 0.18 * (ic / float(n_arc))
            u1 = 0.08 + 0.18 * ((ic + 1) / float(n_arc))
            # Outer brushed 304L stainless skin (normal +Z outward!)
            fo = bm.faces.new((o_bot[ic], o_bot[ic + 1], o_top[ic + 1], o_top[ic]))
            fo.material_index = m_idx["stainless"]
            fo.smooth = True
            fo.loops[0][uv_layer].uv = (u0, 0.48)
            fo.loops[1][uv_layer].uv = (u1, 0.48)
            fo.loops[2][uv_layer].uv = (u1, 0.62)
            fo.loops[3][uv_layer].uv = (u0, 0.62)
            # Inner stainless backing skin (normal -Z inward, visible when doors swing open!)
            fi = bm.faces.new((i_bot[ic], i_top[ic], i_top[ic + 1], i_bot[ic + 1]))
            fi.material_index = m_idx["stainless"]
            fi.smooth = False
            fi.loops[0][uv_layer].uv = (u0, 0.18)
            fi.loops[1][uv_layer].uv = (u0, 0.38)
            fi.loops[2][uv_layer].uv = (u1, 0.38)
            fi.loops[3][uv_layer].uv = (u1, 0.18)
            # Top & bottom door edge caps (dark gunmetal seal flange)
            ft = bm.faces.new((o_top[ic], o_top[ic + 1], i_top[ic + 1], i_top[ic]))
            ft.material_index = m_idx["gunmetal"]
            for lp in ft.loops:
                lp[uv_layer].uv = (0.65, 0.65)
            fb = bm.faces.new((o_bot[ic], i_bot[ic], i_bot[ic + 1], o_bot[ic + 1]))
            fb.material_index = m_idx["gunmetal"]
            for lp in fb.loops:
                lp[uv_layer].uv = (0.65, 0.65)

        # Left & right vertical door edge caps (pressure gasket seals!)
        for f_side in (
            bm.faces.new((i_bot[0], o_bot[0], o_top[0], i_top[0])),
            bm.faces.new((o_bot[n_arc], i_bot[n_arc], i_top[n_arc], o_top[n_arc])),
        ):
            f_side.material_index = m_idx["gunmetal"]
            for lp in f_side.loops:
                lp[uv_layer].uv = (0.65, 0.65)

        # Authentic Interior Structural Waffle-Rib Stiffeners on Door Inside (matches Stage 2 Detail A!)
        for rib_f in (0.12, 0.38, 0.64, 0.88):
            az_r = az_a + (az_b - az_a) * rib_f
            sx, sz = az_dir(az_r)
            add_box(
                bm,
                ((r_in - 0.05) * sx - px, 0.0, (r_in - 0.05) * sz - pz),
                (0.08, BAY_H - 0.24, 0.11),
                m_idx["gunmetal"],
                UV_GUN_AL,
                bevel=0.01,
                rot_euler_g=(0.0, az_r, 0.0),
            )
        for ry_off in (-2.55, -1.28, 0.0, +1.28, +2.55):
            az_m = 0.5 * (az_a + az_b)
            sx, sz = az_dir(az_m)
            chord_w = 2.0 * r_in * math.sin(math.radians(0.5 * (az_b - az_a)))
            add_box(
                bm,
                ((r_in - 0.06) * sx - px, ry_off, (r_in - 0.06) * sz - pz),
                (chord_w - 0.14, 0.10, 0.11),
                m_idx["gunmetal"],
                UV_GUN_AL,
                bevel=0.01,
                rot_euler_g=(0.0, az_m, 0.0),
            )
        # 4 Hinge straps wrapping from door frame onto exact pivot axis (0, hy, 0)
        for hy in (-2.70, -0.95, +0.95, +2.70):
            add_cyl_between(bm, (0.0, hy - 0.18, 0.0), (0.0, hy + 0.18, 0.0), 0.065, 0.065, 8, m_idx["ochre"], UV_OCH_CLEAN)

        finalize_mesh_obj(name, bm, mat_list, root_obj, pivot_g=(px, py, pz), rot_euler_g=(0.0, open_yaw, 0.0))

    # --- B. WINCH DAVIT ARM (TELESCOPING OVERHEAD GANTRY BOOM + HOIST TROLLEY) ---
    # Pivot at (0.000, 30.550, +4.100); boom extends from z_local=-3.20 inside bay out to z_local=+2.28 (world z=+6.38 m!)
    bm_w = bmesh.new()
    # Twin safety-ochre structural I-beam boom rails + cross web
    for bx in (-0.24, +0.24):
        add_box(bm_w, (bx, 0.0, -0.45), (0.14, 0.36, 5.45), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.018)
    # Upright, non-mirrored "OVERHEAD GANTRY HOIST // SWL 5,000 KG" stencil plates on BOTH -X & +X beam sides!
    add_quad_face(
        bm_w,
        [(-0.315, -0.15, -1.60), (-0.315, -0.15, +2.05), (-0.315, +0.15, +2.05), (-0.315, +0.15, -1.60)],
        [(0.01, 0.51), (0.99, 0.51), (0.99, 0.71), (0.01, 0.71)],
        m_idx["ochre"],
    )
    add_quad_face(
        bm_w,
        [(+0.315, -0.15, +2.05), (+0.315, -0.15, -1.60), (+0.315, +0.15, -1.60), (+0.315, +0.15, +2.05)],
        [(0.01, 0.51), (0.99, 0.51), (0.99, 0.71), (0.01, 0.71)],
        m_idx["ochre"],
    )
    add_box(bm_w, (0.0, +0.16, -0.45), (0.64, 0.08, 5.45), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.01)
    # Diagonal upper gantry brace strut transferring cantilevered load into doorway header
    add_cyl_between(bm_w, (-0.22, +0.42, -0.35), (-0.22, +0.18, +2.05), 0.048, 0.048, 8, m_idx["gunmetal"], UV_GUN_AL)
    add_cyl_between(bm_w, (+0.22, +0.42, -0.35), (+0.22, +0.18, +2.05), 0.048, 0.048, 8, m_idx["gunmetal"], UV_GUN_AL)
    # Motorized Dual-Drum Electric Winch Hoist Trolley positioned right at z_local = +2.00 (world z = +6.10 m!)
    z_hoist = ELEV_Z - WINCH_PIVOT_Z  # +2.000 m
    add_box(bm_w, (0.0, -0.16, z_hoist), (1.32, 0.42, 0.72), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.03)
    # Winch motor housing & grooved twin cable drums (x = +-0.52 m, matching cable spacing!)
    add_cyl_between(bm_w, (-0.72, -0.22, z_hoist), (+0.72, -0.22, z_hoist), 0.16, 0.16, 12, m_idx["gunmetal"], UV_GUN_AL)
    for cx_sh in (-0.52, +0.52):
        add_cyl_between(bm_w, (cx_sh - 0.07, -0.34, z_hoist), (cx_sh + 0.07, -0.34, z_hoist), 0.14, 0.14, 12, m_idx["ochre"], UV_OCH_CLEAN)
    # Warning bumper cap on tip of gantry boom
    add_box(bm_w, (0.0, 0.0, +2.32), (0.68, 0.40, 0.12), m_idx["ochre"], UV_OCH_HAZARD, bevel=0.015)

    winch_obj = finalize_mesh_obj("WinchDavit_Arm", bm_w, mat_list, root_obj, pivot_g=(0.0, WINCH_PIVOT_Y, WINCH_PIVOT_Z))

    # --- C. SCALABLE TWIN STEEL WINCH CABLES (UNIT 1.000 m LENGTH FOR ZERO-GAP ANIMATION!) ---
    # Child of WinchDavit_Arm at local (0.0, -0.35, +2.00) -> world (0.0, 30.200, +6.100)
    # Mesh spans local y in [0.000, -1.000] -> setting scale.y = (30.200 - (elev_y + 2.350)) locks pin-to-pin at ANY height!
    bm_cab = bmesh.new()
    for cx_c in (-0.52, +0.52):
        add_cyl_between(bm_cab, (cx_c, 0.0, 0.0), (cx_c, -1.000, 0.0), 0.022, 0.022, 8, m_idx["gunmetal"], UV_GUN_CFRP, cap_ends=False)
    default_cable_len = CABLE_TOP_Y - (ELEV_DEFAULT_Y + ELEV_HOOK_OFFSET_Y)  # 30.20 - 18.75 = 11.450 m
    finalize_mesh_obj(
        "WinchCable_Scalable",
        bm_cab,
        mat_list,
        winch_obj,
        pivot_g=(0.0, CABLE_TOP_Y - WINCH_PIVOT_Y, z_hoist),
        scale_g=(1.0, default_cable_len, 1.0),
    )

    # --- D. CREW / CARGO ELEVATOR PLATFORM (WALKABLE ANTI-SLIP DECK + YELLOW GUARDRAILS!) ---
    # Pivot at (0.000, ELEV_DEFAULT_Y, +6.100). Local y_min = 0.000 m (skids flush on pad when position.y = 0.000!)
    # Deck top surface at local y = +0.100 m (flush with cargo bay floor y=24.400 when position.y = 24.300 m!)
    bm_el = bmesh.new()
    plat_w = 2.76
    plat_d = 2.04
    rail_h = 1.16

    # 1. Structural gunmetal under-deck chassis frame + 4 corner landing skid feet (y_local = 0.000..0.085 m!)
    for sx in (-1.22, +1.22):
        add_box(bm_el, (sx, 0.042, 0.0), (0.14, 0.084, plat_d - 0.12), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.01)
    for sz in (-0.90, 0.0, +0.90):
        add_box(bm_el, (0.0, 0.052, sz), (plat_w - 0.10, 0.072, 0.12), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.01)

    # 2. Walkable Textured Anti-Slip Diamond-Tread Steel Deck Floor (local y = 0.080..0.115 m)
    add_box(bm_el, (0.0, 0.098, 0.0), (plat_w, 0.036, plat_d), m_idx["stainless"], UV_SS_DECK, bevel=0.008)

    # 3. Safety-Ochre Bolted Toe-Kick Fascia Boards w/ Crisp Vector Stencil ("CREW / CARGO ELEVATOR // MAX 1,200 KG")!
    # Front (+Z) fascia banner mapped directly so text reads upright & sharp!
    add_box(bm_el, (0.0, 0.22, +plat_d * 0.5 - 0.02), (plat_w, 0.26, 0.05), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.008)
    add_quad_face(
        bm_el,
        [
            (-plat_w * 0.48, 0.10, plat_d * 0.5 + 0.008),
            (+plat_w * 0.48, 0.10, plat_d * 0.5 + 0.008),
            (+plat_w * 0.48, 0.34, plat_d * 0.5 + 0.008),
            (-plat_w * 0.48, 0.34, plat_d * 0.5 + 0.008),
        ],
        [(0.01, 0.73), (0.99, 0.73), (0.99, 0.99), (0.01, 0.99)],
        m_idx["ochre"],
    )
    # Side (-X, +X) toe-kickplates & rear (-Z) cargo-bay boarding threshold ramp lip!
    for sx in (-1.0, 1.0):
        add_box(bm_el, (sx * (plat_w * 0.5 - 0.02), 0.22, 0.0), (0.05, 0.26, plat_d), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.008)
    # Hinged cargo-bay boarding bridge lip on -Z side (mates smoothly to cargo bay floor!)
    add_box(bm_el, (0.0, 0.11, -plat_d * 0.5 - 0.12), (2.20, 0.04, 0.28), m_idx["ochre"], UV_OCH_HAZARD, bevel=0.008, rot_euler_g=(8.0, 0.0, 0.0))

    # 4. Yellow Safety-Ochre Tubular Guardrails (1.16 m tall corner stanchions + mid-posts + top & middle rails!)
    hx = plat_w * 0.5 - 0.04
    hz = plat_d * 0.5 - 0.04
    posts = [
        (-hx, -hz), (0.0, +hz), (+hx, -hz),
        (-hx, +hz), (+hx, +hz),
        (-hx, 0.0), (+hx, 0.0),
        (-0.88, -hz), (+0.88, -hz),  # Flanks the wide 1.76 m open cargo-bay boarding gate on -Z!
    ]
    for px_p, pz_p in posts:
        add_cyl_between(bm_el, (px_p, 0.10, pz_p), (px_p, rail_h, pz_p), 0.028, 0.028, 8, m_idx["ochre"], UV_OCH_CLEAN)
    for ry in (0.64, rail_h):
        # Front (+Z) full rail
        add_cyl_between(bm_el, (-hx, ry, +hz), (+hx, ry, +hz), 0.026, 0.026, 8, m_idx["ochre"], UV_OCH_CLEAN)
        # Left & Right side full rails
        add_cyl_between(bm_el, (-hx, ry, -hz), (-hx, ry, +hz), 0.026, 0.026, 8, m_idx["ochre"], UV_OCH_CLEAN)
        add_cyl_between(bm_el, (+hx, ry, -hz), (+hx, ry, +hz), 0.026, 0.026, 8, m_idx["ochre"], UV_OCH_CLEAN)
        # Rear (-Z) flank rails leaving wide 1.76 m walk-through boarding gate into cargo bay!
        add_cyl_between(bm_el, (-hx, ry, -hz), (-0.88, ry, -hz), 0.026, 0.026, 8, m_idx["ochre"], UV_OCH_CLEAN)
        add_cyl_between(bm_el, (+0.88, ry, -hz), (+hx, ry, -hz), 0.026, 0.026, 8, m_idx["ochre"], UV_OCH_CLEAN)
    # Swing-up boarding safety bar across the rear -Z gate
    add_cyl_between(bm_el, (-0.86, 1.02, -hz), (+0.86, 1.02, -hz), 0.022, 0.022, 6, m_idx["ochre"], UV_OCH_HAZARD)

    # 5. Overhead Hoist Spreader Beam (local y = 2.350 m) + 4 Corner Suspension Bridal Cables!
    add_box(bm_el, (0.0, ELEV_HOOK_OFFSET_Y, 0.0), (1.38, 0.16, 0.20), m_idx["ochre"], UV_OCH_CLEAN, bevel=0.02)
    for sx_h in (-0.52, +0.52):
        # Forged gunmetal cable shackle clevis locking exactly onto WinchCable_Scalable!
        add_cyl_between(bm_el, (sx_h, ELEV_HOOK_OFFSET_Y - 0.08, 0.0), (sx_h, ELEV_HOOK_OFFSET_Y + 0.14, 0.0), 0.055, 0.045, 8, m_idx["gunmetal"], UV_GUN_DARK)
    # 4 taut diagonal steel bridal suspension cables from 4 platform corner eyes up to spreader bar!
    for sx_c, sx_top in ((-hx, -0.56), (+hx, +0.56)):
        for sz_c in (-hz, +hz):
            add_cyl_between(bm_el, (sx_c, rail_h, sz_c), (sx_top, ELEV_HOOK_OFFSET_Y - 0.04, 0.0), 0.018, 0.018, 6, m_idx["gunmetal"], UV_GUN_CFRP)

    # Compact EVA control pedestal console on front-left corner + strapped Mars supply case on right side (Detail A!)
    add_box(bm_el, (-1.05, 0.96, +0.76), (0.28, 0.24, 0.22), m_idx["gunmetal"], UV_GUN_DARK, bevel=0.02, rot_euler_g=(-25.0, 0.0, 0.0))
    add_box(bm_el, (+0.74, 0.39, +0.20), (0.68, 0.56, 0.62), m_idx["gunmetal"], UV_GUN_AL, bevel=0.03)
    add_box(bm_el, (+0.74, 0.39, +0.20), (0.71, 0.10, 0.65), m_idx["ochre"], UV_OCH_CLEAN)

    finalize_mesh_obj("CrewElevator_Platform", bm_el, mat_list, root_obj, pivot_g=(0.0, ELEV_DEFAULT_Y, ELEV_Z))


# ---------------------------------------------------------------------------
# PART 8: AVIATION OBSTRUCTION BEACONS (NOSE APEX + CARGO BAY APPROACH MARKERS)
# ---------------------------------------------------------------------------
def build_aviation_beacons(mat_list: list, m_idx: dict, root_obj: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    # Low-profile nosecone apex obstruction strobe mast (y = 49.94 .. 50.26 m)
    add_cyl_between(bm, (0.0, 49.94, 0.0), (0.0, 50.14, 0.0), 0.12, 0.09, 10, m_idx["gunmetal"], UV_GUN_DARK)
    add_cyl_between(bm, (0.0, 50.14, 0.0), (0.0, 50.26, 0.0), 0.095, 0.075, 10, m_idx["emissive"], UV_EM_RED)
    # Twin compact aviation red marker lights flanking the cargo bay top lintel
    for sgn in (-1.0, 1.0):
        sx, sz = az_dir(sgn * 25.5)
        add_box(bm, (sx * 4.54, BAY_Y1 + 0.18, sz * 4.54), (0.14, 0.14, 0.12), m_idx["gunmetal"], UV_GUN_DARK, rot_euler_g=(0.0, sgn * 25.5, 0.0))
        add_box(bm, (sx * 4.60, BAY_Y1 + 0.18, sz * 4.60), (0.09, 0.09, 0.06), m_idx["emissive"], UV_EM_RED, rot_euler_g=(0.0, sgn * 25.5, 0.0))
    return finalize_mesh_obj("AviationBeacons_Group", bm, mat_list, root_obj)


# ---------------------------------------------------------------------------
# PART 9: ICON PROJECT OLYMPUS 360° CONTINUOUS LOW VERTICAL ACOUSTIC BAFFLES
#         (ZERO GAPS! Two staggered concentric rings of low ~0.88-1.08 m tall
#          vertically oriented serrated 3D-printed lavacrete acoustic splitter
#          vanes interior to the wider continuous 360° regolith blast berm!
#          Breaks up & absorbs plume + acoustic energy non-destructively!)
# ---------------------------------------------------------------------------
def _add_vertical_acoustic_vane(
    bm: bmesh.types.BMesh,
    az_deg: float,
    r_inner: float,
    r_outer: float,
    max_half_w: float,
    h_prow_in: float,
    h_crest: float,
    h_prow_out: float,
    yaw_cant_deg: float = 0.0,
) -> None:
    """Builds one vertically oriented, serrated diamond-splitter 3D-printed lavacrete acoustic baffle vane."""
    uv_layer = bm.loops.layers.uv.verify()
    sx, sz = az_dir(az_deg)
    # Tangential right vector perpendicular to radial outward vector (sx, sz)
    tx, tz = sz, -sx

    # Slight optional cant angle around vane center to swirl & trap acoustic waves between staggered vanes
    r_mid = 0.5 * (r_inner + r_outer)
    L_half = 0.5 * (r_outer - r_inner)
    cant_rad = math.radians(yaw_cant_deg)
    cc, sc = math.cos(cant_rad), math.sin(cant_rad)

    def local_to_world_xz(dr: float, dt: float) -> tuple[float, float]:
        # Rotate (dr, dt) around vane center (r_mid, 0) by yaw_cant_deg
        rr = r_mid + (dr * cc - dt * sc)
        tt = dr * sc + dt * cc
        return (rr * sx + tt * tx, rr * sz + tt * tz)

    # Planform 2D footprint of one vertically-oriented acoustic splitter fin:
    # 12 perimeter vertices (CCW from top) -> aerodynamic inner prow, 2 serrated vertical acoustic-absorption
    # ribs/teeth along each vertical flank (classic anechoic / jet-cell splitter baffle profile!), aerodynamic outer prow!
    # Tuple: (dr_frac in [-1..+1], dt_frac in [-1..+1], h_at_pt)
    # Note: dr_frac = -1 is inner leading prow facing Starship exhaust; +1 is outer trailing prow facing berm!
    plan = [
        (-1.00,  0.00, h_prow_in),            # 0: Inner knife-edge acoustic splitter prow
        (-0.56, +0.76, h_crest * 0.94),       # 1: Port serration tooth #1 peak
        (-0.34, +0.52, h_crest * 0.96),       # 2: Port acoustic trap valley #1
        ( 0.00, +1.00, h_crest),              # 3: Port central splitter tooth peak (max thickness)
        (+0.34, +0.56, h_crest * 0.96),       # 4: Port acoustic trap valley #2
        (+0.62, +0.80, h_crest * 0.93),       # 5: Port serration tooth #2 peak
        (+1.00,  0.00, h_prow_out),           # 6: Outer trailing splitter prow
        (+0.62, -0.80, h_crest * 0.93),       # 7: Stbd serration tooth #2 peak
        (+0.34, -0.56, h_crest * 0.96),       # 8: Stbd acoustic trap valley #2
        ( 0.00, -1.00, h_crest),              # 9: Stbd central splitter tooth peak
        (-0.34, -0.52, h_crest * 0.96),       # 10: Stbd acoustic trap valley #1
        (-0.56, -0.76, h_crest * 0.94),       # 11: Stbd serration tooth #1 peak
    ]
    n_p = len(plan)

    # 3 vertical elevation rings for crisp 3D-printed flared base apron + crisp vertical wall + rounded top bead rim:
    #   ring 0: y = 0.0000 m exact (flared sintered pad foot apron: 1.08x footprint!)
    #   ring 1: y = 0.10 m (transitions cleanly to crisp vertical acoustic baffle wall: 1.00x footprint!)
    #   ring 2: y = h_pt - 0.045 m (vertical wall top: 0.97x slight draft!)
    #   ring 3: y = h_pt (rounded ICON 3D-printed double-bead top rim: 0.88x!)
    #   ring 4: recessed acoustic gravel/basalt damping core pocket at y = h_pt - 0.055 m (0.66x!)
    ring_specs = [
        (0.0000, 1.08, True),   # Flared base flush at y=0.0000 exact!
        (0.1000, 1.00, True),   # Lower vertical wall transition
        (0.955,  0.97, False),  # Upper vertical wall (fraction of h_pt)
        (1.000,  0.88, False),  # Rounded 3D-printed top bead crest
        (0.940,  0.66, False),  # Recessed sintered basalt-gravel acoustic damping core pocket!
    ]

    rings = []
    ring_ys = []
    for y_spec, scale_xy, is_abs_y in ring_specs:
        r_verts = []
        r_y = []
        for dr_f, dt_f, h_pt in plan:
            y_cur = y_spec if is_abs_y else (h_pt * y_spec)
            px, pz = local_to_world_xz(dr_f * L_half * scale_xy, dt_f * max_half_w * scale_xy)
            r_verts.append(bm.verts.new(gvec(px, y_cur, pz)))
            r_y.append(y_cur)
        rings.append(r_verts)
        ring_ys.append(r_y)

    # Precompute perimeter cumulative distance for undistorted U mapping along the serrated vertical flanks!
    cum_u = [0.0]
    for i in range(n_p):
        j = (i + 1) % n_p
        d_r = (plan[j][0] - plan[i][0]) * L_half
        d_t = (plan[j][1] - plan[i][1]) * max_half_w
        cum_u.append(cum_u[-1] + math.hypot(d_r, d_t))
    perim_len = max(cum_u[-1], 1e-4)

    # Build exterior 3D-printed ribbed side walls (rings 0->1->2->3) + inner lip down into acoustic core pocket (ring 3->4)!
    for ir in range(len(ring_specs) - 1):
        is_pocket_lip = (ir == 3)
        for i in range(n_p):
            j = (i + 1) % n_p
            v00 = rings[ir][i]
            v01 = rings[ir][j]
            v11 = rings[ir + 1][j]
            v10 = rings[ir + 1][i]
            # Outward normal check: plan goes CCW from above around vane center; ir->ir+1 goes +Y ->
            # (v01 - v00) is CCW tangent; (+Y) x CCW_tangent points INWARD, so CCW_tangent x (+Y) = OUTWARD -> (v00, v01, v11, v10)!
            f = bm.faces.new((v00, v01, v11, v10))
            f.material_index = 0
            # Keep vertical acoustic serration ridges crisp & architectural (flat-shaded facets catch dramatic Mars sun!)
            f.smooth = False

            # Map U in [0.02, 0.48] so U=0.02 sits at inner leading prow (subtle exhaust scour!) and wraps symmetrically!
            # Use normalized radial distance from inner prow for leading-edge scorch alignment:
            u_a = 0.02 + 0.46 * (0.5 * (plan[i][0] + 1.0)) if not is_pocket_lip else 0.54
            u_b = 0.02 + 0.46 * (0.5 * (plan[j][0] + 1.0)) if not is_pocket_lip else 0.94
            # Exact physical height V = y / BAFFLE_OUTER_H -> 36 horizontal 30 mm extruded lavacrete bead courses dead-level!
            va0 = max(0.002, min(0.998, ring_ys[ir][i] / BAFFLE_OUTER_H))
            va1 = max(0.002, min(0.998, ring_ys[ir][j] / BAFFLE_OUTER_H))
            vb1 = max(0.002, min(0.998, ring_ys[ir + 1][j] / BAFFLE_OUTER_H))
            vb0 = max(0.002, min(0.998, ring_ys[ir + 1][i] / BAFFLE_OUTER_H))
            f.loops[0][uv_layer].uv = (u_a, va0)
            f.loops[1][uv_layer].uv = (u_b, va1)
            f.loops[2][uv_layer].uv = (u_b, vb1)
            f.loops[3][uv_layer].uv = (u_a, vb0)

    # Top recessed sintered basalt-gravel acoustic damping core pocket cap (ring 4, upward normal!)
    f_core = bm.faces.new(rings[4])
    f_core.material_index = 0
    f_core.smooth = False
    for k, lp in enumerate(f_core.loops):
        dr_f, dt_f, _ = plan[k]
        lp[uv_layer].uv = (0.54 + 0.42 * (0.5 * (dr_f + 1.0)), 0.12 + 0.76 * (0.5 * (dt_f + 1.0)))

    # Bottom flat base cap resting flush at y = 0.0000 m (downward normal!)
    f_bot = bm.faces.new(list(reversed(rings[0])))
    f_bot.material_index = 0
    f_bot.smooth = False
    for lp in f_bot.loops:
        lp[uv_layer].uv = (0.75, 0.10)


def build_olympus_printed_baffles(mat_lava: bpy.types.Material) -> dict:
    print("[GEO] Building Counter-Slanted ICON Project Olympus Acoustic Baffles w/ +22 deg ENE Rover Corridor...")

    baffle_root = make_empty("OLYMPUS_BAFFLES_Root", None, (0.0, 0.0, 0.0))
    mat_list = [mat_lava]

    breach_rad = math.radians(BAFFLE_BREACH_POLAR_DEG)
    bx, bz = math.cos(breach_rad), math.sin(breach_rad)  # Godot (X, Z) unit ray along +22 deg!

    def _in_rover_corridor(az_deg: float, r_mid: float) -> bool:
        sx, sz = az_dir(az_deg)
        cx, cz = r_mid * sx, r_mid * sz
        along = cx * bx + cz * bz
        if along <= 0.0:
            return False
        perp = abs(cx * (-bz) + cz * bx)
        return perp < BAFFLE_CORRIDOR_SKIP_HALF_W

    # --- RING 1: INNER UNIFORMLY SLANTED (\, +34 deg) ACOUSTIC SPLITTER ARRAY (w/ ENE Rover Pass!) ---
    bm_in = bmesh.new()
    step_deg = 360.0 / float(BAFFLE_VANES_PER_RING)
    r_mid_in = 0.5 * (BAFFLE_INNER_R0 + BAFFLE_INNER_R1)
    inner_kept = 0
    for vi in range(BAFFLE_VANES_PER_RING):
        az = vi * step_deg
        if _in_rover_corridor(az, r_mid_in):
            continue
        inner_kept += 1
        # Uniform +34 deg slant directs radial wall-jet sideways into annular shear channel!
        _add_vertical_acoustic_vane(
            bm_in,
            az_deg=az,
            r_inner=BAFFLE_INNER_R0,
            r_outer=BAFFLE_INNER_R1,
            max_half_w=0.23,
            h_prow_in=0.66,
            h_crest=BAFFLE_INNER_H,
            h_prow_out=0.82,
            yaw_cant_deg=BAFFLE_INNER_CANT_DEG,
        )
    bmesh.ops.recalc_face_normals(bm_in, faces=bm_in.faces)
    obj_in = finalize_mesh_obj("OlympusAcousticBaffles_InnerRing", bm_in, mat_list, baffle_root)

    # --- RING 2: OUTER STAGGERED OPPOSITE-SLANTED (/, -34 deg) ACOUSTIC SPLITTER ARRAY (w/ ENE Rover Pass!) ---
    bm_out = bmesh.new()
    r_mid_out = 0.5 * (BAFFLE_OUTER_R0 + BAFFLE_OUTER_R1)
    outer_kept = 0
    for vi in range(BAFFLE_VANES_PER_RING):
        az = (vi + 0.5) * step_deg  # Staggered half-pitch so deflected inner jet streams directly into outer chevron vanes!
        if _in_rover_corridor(az, r_mid_out):
            continue
        outer_kept += 1
        _add_vertical_acoustic_vane(
            bm_out,
            az_deg=az,
            r_inner=BAFFLE_OUTER_R0,
            r_outer=BAFFLE_OUTER_R1,
            max_half_w=0.25,
            h_prow_in=0.84,
            h_crest=BAFFLE_OUTER_H,
            h_prow_out=0.96,
            yaw_cant_deg=BAFFLE_OUTER_CANT_DEG,
        )
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    obj_out = finalize_mesh_obj("OlympusAcousticBaffles_OuterRing", bm_out, mat_list, baffle_root)

    baffle_objs = [obj_in, obj_out]
    total_baffle_tris = 0
    for obj in baffle_objs:
        obj.data.calc_loop_triangles()
        total_baffle_tris += len(obj.data.loop_triangles)

    # Verify exact bounds, y_min == 0.0000 m, and minimum clear rover corridor width along +22 deg!
    bpy.context.view_layer.update()
    b_min = [1e9, 1e9, 1e9]
    b_max = [-1e9, -1e9, -1e9]
    min_corridor_half_w = 1e9
    for obj in baffle_objs:
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            b_min[0] = min(b_min[0], gx)
            b_min[1] = min(b_min[1], gy)
            b_min[2] = min(b_min[2], gz)
            b_max[0] = max(b_max[0], gx)
            b_max[1] = max(b_max[1], gy)
            b_max[2] = max(b_max[2], gz)
            if (gx * bx + gz * bz) > 0.0:
                perp = abs(gx * (-bz) + gz * bx)
                min_corridor_half_w = min(min_corridor_half_w, perp)

    # Export ONLY the Olympus Baffles hierarchy to olympus_printed_baffles.glb!
    bpy.ops.object.select_all(action="DESELECT")
    baffle_root.select_set(True)
    for obj in baffle_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = baffle_root
    bpy.ops.export_scene.gltf(
        filepath=OUT_BAFFLES_GLB,
        use_selection=True,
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
    print(f"[OLYMPUS BAFFLES] Exported GLB -> {OUT_BAFFLES_GLB} ({os.path.getsize(OUT_BAFFLES_GLB) / (1024 * 1024):.2f} MB)")
    print(f"[OLYMPUS BAFFLES] TRIS={total_baffle_tris:,} (budget <= 12,000) | VANES={inner_kept}+{outer_kept}={inner_kept + outer_kept} | CLEAR CORRIDOR WIDTH={2.0 * min_corridor_half_w:.2f} m @ +{BAFFLE_BREACH_POLAR_DEG:.1f} deg")
    print(f"[OLYMPUS BAFFLES] BOUNDS min={[round(x, 4) for x in b_min]} max={[round(x, 4) for x in b_max]}")

    # Cleanly remove baffle objects from scene before exporting land_starship_01.glb so both GLBs are 100% pure!
    for obj in baffle_objs:
        mesh_data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh_data)
    bpy.data.objects.remove(baffle_root, do_unlink=True)

    return {
        "glb_file": os.path.basename(OUT_BAFFLES_GLB),
        "design_type": "Counter-Slanted Herringbone (\\ +34 deg inner -> / -34 deg outer) 3D-Printed Lavacrete Acoustic Splitter Baffles w/ +22 deg ENE Rover Corridor",
        "total_tris": total_baffle_tris,
        "tri_budget": 12000,
        "material_count": 1,
        "materials": [mat_lava.name],
        "draw_calls": 2,
        "ring_nodes": ["OlympusAcousticBaffles_InnerRing", "OlympusAcousticBaffles_OuterRing"],
        "total_vanes": inner_kept + outer_kept,
        "inner_ring_vanes": inner_kept,
        "outer_ring_vanes": outer_kept,
        "inner_ring_slant_deg": BAFFLE_INNER_CANT_DEG,
        "outer_ring_slant_deg": BAFFLE_OUTER_CANT_DEG,
        "inner_ring_r_m": [round(BAFFLE_R_IN, 3), 17.80],
        "inner_ring_height_m": BAFFLE_INNER_H,
        "outer_ring_r_m": [18.15, round(BAFFLE_R_OUT, 3)],
        "outer_ring_height_m": BAFFLE_OUTER_H,
        "rover_corridor_polar_deg": BAFFLE_BREACH_POLAR_DEG,
        "rover_corridor_clear_width_m": round(2.0 * min_corridor_half_w, 3),
        "recommended_outer_regolith_berm_r_m": [21.40, 26.55, 32.35],
        "bounds_godot": {
            "min": [round(x, 4) for x in b_min],
            "max": [round(x, 4) for x in b_max],
            "size": [round(b_max[i] - b_min[i], 4) for i in range(3)],
        },
    }


# ---------------------------------------------------------------------------
# MAIN BUILDER ENTRYPOINT
# ---------------------------------------------------------------------------
def build_land_starship_01() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = generate_pbr_suite()
    mats = create_materials(tex_suite)

    # First build & export companion modular ICON Project Olympus 3D-Printed Lavacrete Blast-Deflector Baffles GLB!
    baffle_stats = build_olympus_printed_baffles(mats["lavacrete"])

    # Now build LAND-STARSHIP-01 (VEH-SS-04 / MERIDIAN // SHIP-04) using strictly its 7 materials!
    mat_keys = ["stainless", "tps", "raptor", "gunmetal", "ochre", "mli", "emissive"]
    mat_list = [mats[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    root_obj = make_empty("LAND_STARSHIP_01_Root", None, (0.0, 0.0, 0.0))

    build_hull_and_cargo_bay(mat_list, m_idx, root_obj)
    build_tps_heatshield(mat_list, m_idx, root_obj)
    build_aft_cryo_qd_panel(mat_list, m_idx, root_obj)
    build_raptor_cluster(mat_list, m_idx, root_obj)
    build_landing_legs(mat_list, m_idx, root_obj)
    build_all_aero_flaps(mat_list, m_idx, root_obj)
    build_payload_doors_and_elevator(mat_list, m_idx, root_obj)
    build_aviation_beacons(mat_list, m_idx, root_obj)

    bpy.context.view_layer.update()

    # Exact Geometry, Material, Ground-Flush & Stance Audit
    total_tris = 0
    per_node_tris = {}
    used_mats = set()
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    hull_min = [1e9, 1e9, 1e9]
    hull_max = [-1e9, -1e9, -1e9]
    leg_min = [1e9, 1e9, 1e9]
    leg_max = [-1e9, -1e9, -1e9]

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        nt = len(mesh.loop_triangles)
        total_tris += nt
        per_node_tris[obj.name] = nt
        for p in mesh.polygons:
            if p.material_index < len(mesh.materials) and mesh.materials[p.material_index]:
                used_mats.add(mesh.materials[p.material_index].name)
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
            if obj.name == "Hull_304L_Static":
                hull_min[0] = min(hull_min[0], gx)
                hull_min[1] = min(hull_min[1], gy)
                hull_min[2] = min(hull_min[2], gz)
                hull_max[0] = max(hull_max[0], gx)
                hull_max[1] = max(hull_max[1], gy)
                hull_max[2] = max(hull_max[2], gz)
            if obj.name == "LandingLegs_Group":
                leg_min[0] = min(leg_min[0], gx)
                leg_min[1] = min(leg_min[1], gy)
                leg_min[2] = min(leg_min[2], gz)
                leg_max[0] = max(leg_max[0], gx)
                leg_max[1] = max(leg_max[1], gy)
                leg_max[2] = max(leg_max[2], gz)

    # Compute exact radial outer pad stance OD from LandingLegs_Group vertices
    leg_obj = bpy.data.objects["LandingLegs_Group"]
    mw_l = leg_obj.matrix_world
    max_leg_r = max(math.hypot((mw_l @ v.co).x, -(mw_l @ v.co).y) for v in leg_obj.data.vertices)
    outer_stance_od = 2.0 * max_leg_r

    # Export land_starship_01.glb
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=OUT_STARSHIP_GLB,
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

    manifest = {
        "asset": "LAND-STARSHIP-01",
        "sku": "VEH-SS-04",
        "display_name": "MERIDIAN // SHIP-04 — SpaceX Mars Cargo/Crew Starship V3 Lander",
        "glb_file": os.path.basename(OUT_STARSHIP_GLB),
        "total_tris": total_tris,
        "tri_budget": 48000,
        "material_count": len(used_mats),
        "material_budget": 8,
        "materials": sorted(used_mats),
        "per_node_tris": per_node_tris,
        "overall_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "hull_bounds_godot": {
            "min": [round(x, 4) for x in hull_min],
            "max": [round(x, 4) for x in hull_max],
            "size": [round(hull_max[i] - hull_min[i], 4) for i in range(3)],
        },
        "landing_legs_bounds_godot": {
            "min": [round(x, 4) for x in leg_min],
            "max": [round(x, 4) for x in leg_max],
            "outer_pad_stance_od_m": round(outer_stance_od, 4),
            "leg_azimuths_deg_from_plus_z": LEG_AZ_DEGS,
        },
        "aft_cryo_qd_mate_point_godot": {
            "panel_pivot": [QD_X, QD_Y, QD_Z],
            "lox_port": [QD_LOX_X, QD_Y, QD_Z],
            "lch4_port": [QD_CH4_X, QD_Y, QD_Z],
        },
        "articulation": {
            "PayloadDoor_Port": {
                "pivot_godot": [round(-BAY_HINGE_X, 4), BAY_MID_Y, round(BAY_HINGE_Z, 4)],
                "axis": "Y",
                "closed_deg": 0.0,
                "open_deg": -102.0,
                "exported_deg": -102.0,
            },
            "PayloadDoor_Stbd": {
                "pivot_godot": [round(+BAY_HINGE_X, 4), BAY_MID_Y, round(BAY_HINGE_Z, 4)],
                "axis": "Y",
                "closed_deg": 0.0,
                "open_deg": +102.0,
                "exported_deg": +102.0,
            },
            "WinchDavit_Arm": {
                "pivot_godot": [0.0, WINCH_PIVOT_Y, WINCH_PIVOT_Z],
                "stowed_z": WINCH_PIVOT_Z - 2.05,
                "deployed_z": WINCH_PIVOT_Z,
                "hoist_cable_world_anchor": [0.0, CABLE_TOP_Y, ELEV_Z],
            },
            "CrewElevator_Platform": {
                "pivot_godot_default": [0.0, ELEV_DEFAULT_Y, ELEV_Z],
                "travel_y_min_pad_flush": 0.000,
                "travel_y_max_cargo_deck_flush": round(BAY_Y0 - 0.100, 4),
                "cargo_bay_floor_y": BAY_Y0,
                "cable_scale_formula": f"WinchCable_Scalable.scale.y = {CABLE_TOP_Y:.3f} - (CrewElevator_Platform.position.y + {ELEV_HOOK_OFFSET_Y:.3f})",
            },
            "AeroFlap_Aft_Port": {"pivot_godot": [-4.48, 10.65, 0.05], "axis": "Y", "range_deg": [0.0, -65.0]},
            "AeroFlap_Aft_Stbd": {"pivot_godot": [+4.48, 10.65, 0.05], "axis": "Y", "range_deg": [0.0, +65.0]},
            "AeroFlap_Fwd_Port": {"pivot_godot": [round(-0.5 * (ogive_radius(37.4) + ogive_radius(44.6)), 4), 41.00, 0.04], "axis": "Y", "range_deg": [0.0, -65.0]},
            "AeroFlap_Fwd_Stbd": {"pivot_godot": [round(+0.5 * (ogive_radius(37.4) + ogive_radius(44.6)), 4), 41.00, 0.04], "axis": "Y", "range_deg": [0.0, +65.0]},
        },
        "olympus_printed_baffles": baffle_stats,
        "combined_tris_starship_plus_baffles": total_tris + baffle_stats["total_tris"],
        "combined_materials_starship_plus_baffles": len(used_mats) + baffle_stats["material_count"],
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 84)
    print(f"[LAND-STARSHIP-01] STARSHIP TRIS : {total_tris:,} (budget <= 48,000)")
    print(f"[LAND-STARSHIP-01] BAFFLES TRIS  : {baffle_stats['total_tris']:,} (combined = {total_tris + baffle_stats['total_tris']:,})")
    print(f"[LAND-STARSHIP-01] MATERIALS     : {len(used_mats)} starship + {baffle_stats['material_count']} baffles = {len(used_mats) + baffle_stats['material_count']} total (budget <= 8)")
    print(f"[LAND-STARSHIP-01] HULL BOUNDS   : min={manifest['hull_bounds_godot']['min']} max={manifest['hull_bounds_godot']['max']} size={manifest['hull_bounds_godot']['size']}")
    print(f"[LAND-STARSHIP-01] LEGS STANCE   : y_min={leg_min[1]:.4f} m | outer_OD={outer_stance_od:.4f} m (target 14.6200 m)")
    print(f"[LAND-STARSHIP-01] OVERALL BOUNDS: min={manifest['overall_bounds_godot']['min']} max={manifest['overall_bounds_godot']['max']}")
    print(f"[LAND-STARSHIP-01] Exported GLB -> {OUT_STARSHIP_GLB} ({os.path.getsize(OUT_STARSHIP_GLB) / (1024 * 1024):.2f} MB)")
    print("=" * 84)


def build_baffles_only() -> None:
    """Fast path: rebuild ONLY olympus_printed_baffles.glb + update pivot_manifest.json without touching land_starship_01.glb!"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mars_dust = np.array([0.49, 0.295, 0.205], dtype=np.float32)

    print("[PBR] Synthesizing Mat_Olympus_Lavacrete_4K (2048x2048 — 36x 30 mm 3D-printed lavacrete bead courses)...")
    sz = 2048
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    n_l1 = _fbm_2d(512, 512, 8, 4, seed=801)
    n_l1 = np.repeat(np.repeat(n_l1, 4, axis=0), 4, axis=1)
    n_grit = _fbm_2d(1024, 1024, 48, 3, seed=802)
    n_grit = np.repeat(np.repeat(n_grit, 2, axis=0), 2, axis=1)
    wobble = (_tile_noise_2d(512, 512, 48, 12, seed=803) - 0.5) * 0.0055
    wobble = np.repeat(np.repeat(wobble, 4, axis=0), 4, axis=1)

    n_layers = 36.0
    layer_phase = ((yy + wobble) * n_layers) % 1.0
    bead_x = np.clip((layer_phase - 0.5) * 2.0, -0.995, 0.995)
    bead_h = np.sqrt(np.maximum(0.0, 1.0 - bead_x * bead_x))
    groove = np.power(1.0 - bead_h, 2.2)

    layer_id = np.floor((yy + wobble) * n_layers).astype(np.int32)
    rng_l = np.random.default_rng(804)
    l_tone = rng_l.uniform(-0.045, 0.045, size=64).astype(np.float32)
    batch_tone = l_tone[np.clip(layer_id, 0, 63)]

    lava_base = np.array([0.285, 0.222, 0.194], dtype=np.float32)[None, None, :]
    alb_l = lava_base + batch_tone[:, :, None] + (n_l1[:, :, None] - 0.5) * 0.08 + (n_grit[:, :, None] - 0.5) * 0.07
    alb_l *= (1.0 - groove[:, :, None] * 0.54)

    is_wall = (xx < 0.50).astype(np.float32)
    prow_scour = is_wall * np.clip((0.18 - xx) / 0.18, 0.0, 1.0) * (0.35 + n_l1 * 0.65)
    alb_l = alb_l * (1.0 - prow_scour[:, :, None] * 0.42) + np.array([0.14, 0.12, 0.115], dtype=np.float32) * (prow_scour[:, :, None] * 0.42)

    core_col = np.array([0.28, 0.20, 0.165], dtype=np.float32)[None, None, :] + (n_grit[:, :, None] - 0.5) * 0.18 + (n_l1[:, :, None] - 0.5) * 0.10
    alb_l = alb_l * is_wall[:, :, None] + core_col * (1.0 - is_wall[:, :, None])

    toe_dust = is_wall * np.clip((0.26 - yy) / 0.26, 0.0, 1.0) * (0.55 + n_l1 * 0.75)
    crest_dust = is_wall * np.clip((yy - 0.88) / 0.12, 0.0, 1.0) * (0.32 + n_l1 * 0.50)
    groove_dust = is_wall * groove * 0.28 * (0.5 + n_l1 * 0.5)
    core_dust = (1.0 - is_wall) * (0.35 + n_l1 * 0.40)
    dust_l = np.clip(toe_dust * 0.78 + crest_dust * 0.42 + groove_dust + core_dust * 0.50, 0.0, 0.85)
    alb_l = alb_l * (1.0 - dust_l[:, :, None]) + mars_dust[None, None, :] * dust_l[:, :, None]

    h_wall = np.clip(bead_h * 0.78 + (n_grit - 0.5) * 0.18 + (n_l1 - 0.5) * 0.10, 0.0, 1.0)
    h_core = np.clip(0.5 + (n_grit - 0.5) * 0.65 + (n_l1 - 0.5) * 0.30, 0.0, 1.0)
    h_l = h_wall * is_wall + h_core * (1.0 - is_wall)
    nrm_l = _height_to_normal_gl(h_l, strength=5.0)
    ao_l = np.clip((0.34 + bead_h * 0.64) * is_wall + (0.45 + n_grit * 0.50) * (1.0 - is_wall), 0.28, 1.0)
    rgh_l = np.clip(0.86 + dust_l * 0.10 - prow_scour * 0.06 + (n_grit - 0.5) * 0.08, 0.74, 0.97)
    met_l = np.full((sz, sz), 0.03, dtype=np.float32)
    orm_l = np.stack((ao_l, rgh_l, met_l), axis=-1)

    img_alb = _save_rgba_png(alb_l, os.path.join(TEX_DIR, "pbr_olympus_lavacrete_alb.png"), "sRGB")
    img_orm = _save_rgba_png(orm_l, os.path.join(TEX_DIR, "pbr_olympus_lavacrete_orm.png"), "Non-Color")
    img_nrm = _save_rgba_png(nrm_l, os.path.join(TEX_DIR, "pbr_olympus_lavacrete_nrm.png"), "Non-Color")

    ao_grp_tree = _get_or_create_gltf_ao_group()
    mat_lava = bpy.data.materials.new(name="Mat_Olympus_Lavacrete_4K")
    mat_lava.use_nodes = True
    mat_lava.use_backface_culling = True
    nt = mat_lava.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    n_alb = nt.nodes.new("ShaderNodeTexImage"); n_alb.image = img_alb
    nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])
    n_orm = nt.nodes.new("ShaderNodeTexImage"); n_orm.image = img_orm
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    gltf_ao = nt.nodes.new("ShaderNodeGroup"); gltf_ao.node_tree = ao_grp_tree
    nt.links.new(sep.outputs["Red"], gltf_ao.inputs["Occlusion"])
    n_nrm = nt.nodes.new("ShaderNodeTexImage"); n_nrm.image = img_nrm
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 1.25
    nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    baffle_stats = build_olympus_printed_baffles(mat_lava)

    # Update pivot_manifest.json cleanly while keeping land_starship_01.glb untouched!
    if os.path.exists(MANIFEST_JSON):
        with open(MANIFEST_JSON, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        manifest["olympus_printed_baffles"] = baffle_stats
        manifest["combined_tris_starship_plus_baffles"] = manifest.get("total_tris", 32433) + baffle_stats["total_tris"]
        manifest["combined_materials_starship_plus_baffles"] = manifest.get("material_count", 7) + baffle_stats["material_count"]
        with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        print(f"[MANIFEST] Updated {MANIFEST_JSON} (land_starship_01.glb left untouched!)")


if __name__ == "__main__":
    import sys
    if "--baffles-only" in sys.argv:
        build_baffles_only()
    else:
        build_land_starship_01()
