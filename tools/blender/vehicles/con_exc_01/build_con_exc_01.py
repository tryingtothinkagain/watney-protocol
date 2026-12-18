"""
CON-EXC-01 (Rev 2.1 + NASA KSC IPEx Flight Drums) — Symmetrical Dual-End Regolith Excavator
Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).

Produces:
  - con_exc_01.glb (self-contained GLB, <= 35,000 tris, 8 PBR materials, packed 4K/2K textures + stencils)
  - pivot_manifest.json (exact Neutral, Deep Dig -32 deg, High Pour +68 deg, & LANCE Grading poses for Godot 4.8)

Key Engineering Features:
  - Exact NASA KSC IPEx 6-Slice Phase-Staggered Dual-Spiral Volute Hollow Bucket Drums:
      * 2.24 m total width (6 continuous bolted 0.3733 m axial slices, ZERO longitudinal gaps), 0.86 m OD
      * 2-lobe (180-deg symmetric) Archimedean spiral volute cross-section (r_min=0.34 m -> r_max=0.43 m)
        with real 90 mm deep hollow curved intake scoop mouths & internal coiling spiral baffle walls!
      * 30-deg angular phase stagger between adjacent slices -> 100% continuous full-width cut, iconic stepped profile!
      * Wear-polished beveled tungsten-carbide cutting lips with subtle machined edge serrations & Arcadia basalt dust inside mouths!
      * Flat outer end-caps featuring iconic bolted/etched double-spiral baffle seam + perimeter fasteners + outboard drive hub!
      * Opposing counter-rotation: Front (+Z) scoops bottom-rearward; Rear (-Z) mirrored 180 deg to scoop bottom-forward!
  - One-piece RIGID 1.15 m welded 7075-Al open-truss arms (ZERO mid-arm elbow/flex joint, ZERO wheel clipping across -32..+68 deg!)
  - Razor-flat 0.42 m structural Li-ion battery slab (2.00 x 1.64 x 0.42 m @ y=0.36..0.78 m), matte-white Z-93 top radiator deck,
    crinkled gold Kapton MLI belly behind perforated skid guards, 4 flush corner HazCams, flush 500V DC dry-mate charge dock,
    collapsible 1.85 m CFRP NavCam/LiDAR stalk, 4x NASA Glenn open-weave Ti spring-mesh wheels (OD 0.92 m, W 0.38 m, flush y=0.000 m),
    and toggleable quick-attach 2.40 x 0.55 m curved titanium LANCE_LevelingBlade under DrumArm_Front!

Coordinate System (verified for Godot 4.8 Forward+ via glTF export_yup=True):
  - Origin (0, 0, 0) flush on ground (y_min = 0.000 m), +Z forward, +Y up, +X right.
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
# PATHS
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_exc_01"
TEX_DIR = os.path.join(BASE_DIR, "textures")
REPO_GLB = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\vehicles\con_exc_01.glb"
OUT_GLB = REPO_GLB
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generate_stencils.ps1")
if not os.path.exists(STENCIL_PS1):
    STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")
REPO_TERRAIN_PBR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\terrain\pbr"

os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X right, +Y up, +Z forward]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    """Godot YXZ Euler -> Blender YXZ Euler preserving exact axis rotations under export_yup=True."""
    rx = math.radians(pitch_x_deg)
    ry = math.radians(-roll_z_deg)
    rz = math.radians(yaw_y_deg)
    return Euler((rx, ry, rz), "YXZ")


# ---------------------------------------------------------------------------
# FAST NUMPY PBR TEXTURE GENERATOR (4K/2K + CC0 MARS REGOLITH + VECTOR STENCILS)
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
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 17)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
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
        "stencil_gunmetal_4k.png",
        "height_gunmetal_4k.png",
        "stencil_ochre_2k.png",
        "height_ochre_2k.png",
        "stencil_z93_2k.png",
        "height_z93_2k.png",
        "stencil_drum_endcap_1k.png",
        "height_drum_endcap_1k.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)


def build_pbr_texture_suite() -> dict:
    """Synthesizes & packs all 7 PBR texture suites (Albedo, ORM, OpenGL Normal) into Blender images."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.49, 0.29, 0.20], dtype=np.float32)  # Arcadia #7D4B34

    # Real CC0 Mars regolith texture for blending authentic dust grit inside drums & wheels!
    cc0_reg_alb = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_albedo.jpg"), 1024, 1024)
    cc0_reg_nrm = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "gravel_regolith_normal.png"), 1024, 1024)

    # -----------------------------------------------------------------------
    # 1. Mat_Chassis_Gunmetal_4K (4096 x 4096)
    #    TL (U 0.0..0.5, V 0.5..1.0): Side skirt MERIDIAN // CON-EXC-01
    #    TR (U 0.5..1.0, V 0.5..1.0): 500V DC Dry-Mate Charge Dock Placard
    #    BL (U 0.0..0.5, V 0.0..0.5): General Structural Gunmetal Panel + Rivets
    #    BR (U 0.5..1.0, V 0.0..0.5): Special Aerospace Trim Sub-Tiles:
    #        BR-TL (U 0.50..0.75, V 0.25..0.50): 2x2 CFRP Carbon-Fiber Weave (NavCam stalk!)
    #        BR-TR (U 0.75..1.00, V 0.25..0.50): Dark Coated Optical Glass (HazCams / NavCams / LiDAR!)
    #        BR-BL (U 0.50..0.75, V 0.00..0.25): Bare Copper/Silver Dry-Mate Contact Pads!
    #        BR-BR (U 0.75..1.00, V 0.00..0.25): Dark Matte UHF Patch / Rubber Gasket Trim!
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Chassis_Gunmetal_4K (4096x4096)...")
    sz = 4096
    n_macro = _fbm_2d(1024, 1024, 8, 4, seed=101)
    n_macro = np.repeat(np.repeat(n_macro, 4, axis=0), 4, axis=1)
    streak = _tile_noise_2d(1024, 256, 256, 16, seed=102)
    streak = np.repeat(np.repeat(streak, 4, axis=0), 16, axis=1)
    grain = (n_macro * 0.65 + streak * 0.35 - 0.5) * 0.075

    # Dark anodized gunmetal titanium #363B42 -> linear/sRGB approx (0.212, 0.231, 0.259)
    base_col = np.array([0.215, 0.235, 0.262], dtype=np.float32)[None, None, :] + grain[:, :, None]

    # Lower skirt subtle Arcadia Mars dust gradient
    v_grid = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    tl_dust = np.clip((0.62 - v_grid) / 0.12, 0.0, 1.0) * (v_grid >= 0.50).astype(np.float32)
    bl_dust = np.clip((0.14 - v_grid) / 0.14, 0.0, 1.0) * (v_grid < 0.50).astype(np.float32)
    dust_w = np.clip((tl_dust * 0.38 + bl_dust * 0.28) * (0.45 + n_macro * 0.9), 0.0, 0.52)

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_gunmetal_4k.png"), sz, sz)
    alb_g = _alpha_over(base_col, st_g) if st_g is not None else base_col
    paint_a = st_g[:, :, 3] if st_g is not None else np.zeros((sz, sz), dtype=np.float32)
    dust_final = dust_w * (1.0 - paint_a * 0.60)
    alb_g = alb_g * (1.0 - dust_final[:, :, None]) + mars_dust[None, None, :] * dust_final[:, :, None]

    h_g = (ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + grain * 0.40
    ao_g = np.clip(0.93 + (h_g - 0.5) * 0.35 - dust_final * 0.14, 0.58, 1.0)
    rgh_g = np.clip(0.47 + grain * 1.4 + paint_a * 0.15 + dust_final * 0.44, 0.28, 0.95)
    met_g = np.clip(0.62 - paint_a * 0.50 - dust_final * 0.58, 0.02, 0.85)

    # Stamp BR special sub-tiles (in Blender bottom-up array coords: row 0 = V=0.0, row 2048 = V=0.5!)
    q = 1024
    # 1a. CFRP 2x2 Twill Carbon Fiber (rows 1024..2048 [V 0.25..0.50], cols 2048..3072 [U 0.50..0.75])
    yy, xx = np.mgrid[0:q, 0:q]
    cell = 8
    twill = ((((xx // cell) % 4 + (yy // cell) % 4) % 4) < 2).astype(np.float32)
    dome_x = np.sin(((xx % cell) / float(cell)) * math.pi)
    dome_y = np.sin(((yy % cell) / float(cell)) * math.pi)
    weave_h = twill * (0.5 + 0.5 * dome_x) + (1.0 - twill) * (0.5 + 0.5 * dome_y)
    alb_g[q:2*q, 2*q:3*q, :] = np.array([0.13, 0.14, 0.16], dtype=np.float32)[None, None, :] + (weave_h[:, :, None] - 0.5) * 0.055
    h_g[q:2*q, 2*q:3*q] = 0.5 + (weave_h - 0.5) * 0.26
    ao_g[q:2*q, 2*q:3*q] = 0.86 + weave_h * 0.14
    rgh_g[q:2*q, 2*q:3*q] = 0.40 + (1.0 - twill) * 0.09
    met_g[q:2*q, 2*q:3*q] = 0.14

    # 1b. Coated Optical Glass (rows 1024..2048 [V 0.25..0.50], cols 3072..4096 [U 0.75..1.00])
    # Subtle concentric blue-teal anti-reflective optical lens sheen!
    rc = np.hypot((xx - q * 0.5) / (q * 0.5), (yy - q * 0.5) / (q * 0.5))
    lens_col = np.stack((
        np.clip(0.03 + 0.04 * (1.0 - rc), 0.02, 0.08),
        np.clip(0.06 + 0.08 * (1.0 - rc), 0.04, 0.15),
        np.clip(0.11 + 0.12 * (1.0 - rc), 0.07, 0.24),
    ), axis=-1).astype(np.float32)
    alb_g[q:2*q, 3*q:4*q, :] = lens_col
    h_g[q:2*q, 3*q:4*q] = 0.5
    ao_g[q:2*q, 3*q:4*q] = 1.0
    rgh_g[q:2*q, 3*q:4*q] = 0.07
    met_g[q:2*q, 3*q:4*q] = 0.18

    # 1c. Bare Copper/Silver Dry-Mate 500V DC Contact Pads (rows 0..1024 [V 0.00..0.25], cols 2048..3072 [U 0.50..0.75])
    cu_n = _fbm_2d(q, q, 12, 3, seed=109)
    alb_g[0:q, 2*q:3*q, :] = np.array([0.82, 0.46, 0.26], dtype=np.float32)[None, None, :] + (cu_n[:, :, None] - 0.5) * 0.06
    h_g[0:q, 2*q:3*q] = 0.5 + (cu_n - 0.5) * 0.06
    ao_g[0:q, 2*q:3*q] = 0.94
    rgh_g[0:q, 2*q:3*q] = 0.26 + cu_n * 0.08
    met_g[0:q, 2*q:3*q] = 0.94

    # 1d. Dark Matte UHF Patch / Rubber Seal Trim (rows 0..1024 [V 0.00..0.25], cols 3072..4096 [U 0.75..1.00])
    alb_g[0:q, 3*q:4*q, :] = np.array([0.16, 0.17, 0.19], dtype=np.float32)[None, None, :] + (cu_n[:, :, None] - 0.5) * 0.03
    h_g[0:q, 3*q:4*q] = 0.5 + (cu_n - 0.5) * 0.08
    ao_g[0:q, 3*q:4*q] = 0.90
    rgh_g[0:q, 3*q:4*q] = 0.76
    met_g[0:q, 3*q:4*q] = 0.06

    nrm_g = _height_to_normal_gl(h_g, strength=3.0)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["gunmetal"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_macro, streak

    # -----------------------------------------------------------------------
    # 2. Mat_Arm_SafetyOchre_2K (2048 x 2048 — weathered muted #B87822)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Arm_SafetyOchre_2K...")
    sz = 2048
    n_o = _fbm_2d(512, 512, 8, 4, seed=201)
    n_o = np.repeat(np.repeat(n_o, 4, axis=0), 4, axis=1)
    # #B87822 = (0.722, 0.471, 0.133)
    base_o = np.array([0.722, 0.471, 0.135], dtype=np.float32)[None, None, :] + (n_o[:, :, None] - 0.5) * 0.085
    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_2k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_2k.png"), sz, sz)
    alb_o = _alpha_over(base_o, st_o) if st_o is not None else base_o

    v_o = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    chip = ((n_o > 0.77) & ((v_o < 0.05) | (v_o > 0.95) | ((v_o > 0.48) & (v_o < 0.53)))).astype(np.float32) * 0.72
    dust_o = np.clip((0.12 - v_o) / 0.12, 0.0, 1.0) * (0.45 + n_o * 0.7) * 0.45
    alb_o = alb_o * (1.0 - chip[:, :, None]) + np.array([0.62, 0.65, 0.68], dtype=np.float32) * chip[:, :, None]
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust * dust_o[:, :, None]

    h_o = (ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_o - 0.5) * 0.06 - chip * 0.06
    nrm_o = _height_to_normal_gl(h_o, strength=2.6)
    ao_o = np.clip(0.94 + (h_o - 0.5) * 0.30, 0.62, 1.0)
    rgh_o = np.clip(0.54 + (n_o - 0.5) * 0.12 - chip * 0.22 + dust_o * 0.38, 0.25, 0.95)
    met_o = np.clip(0.14 + chip * 0.62 - dust_o * 0.14, 0.0, 0.85)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    mats["ochre"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_ochre_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 3. Mat_Z93_Radiator_2K (2048 x 2048 — matte white #DCDAD4 thermal deck)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Z93_Radiator_2K...")
    sz = 2048
    n_z = _fbm_2d(512, 512, 10, 4, seed=301)
    n_z = np.repeat(np.repeat(n_z, 4, axis=0), 4, axis=1)
    base_z = np.array([0.863, 0.855, 0.831], dtype=np.float32)[None, None, :] + (n_z[:, :, None] - 0.5) * 0.038
    st_z = _load_img_rgba(os.path.join(TEX_DIR, "stencil_z93_2k.png"), sz, sz)
    ht_z = _load_img_rgba(os.path.join(TEX_DIR, "height_z93_2k.png"), sz, sz)
    alb_z = _alpha_over(base_z, st_z) if st_z is not None else base_z

    # Subtle wind-blown Mars dust settling along perimeter edges of radiator deck
    u_z = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    v_z = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    edge_d = np.maximum(np.maximum(np.clip((0.06 - u_z) / 0.06, 0.0, 1.0), np.clip((u_z - 0.94) / 0.06, 0.0, 1.0)),
                        np.maximum(np.clip((0.06 - v_z) / 0.06, 0.0, 1.0), np.clip((v_z - 0.94) / 0.06, 0.0, 1.0)))
    dust_z = edge_d * 0.28 * (0.4 + n_z * 0.85)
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
    # 4. Mat_Kapton_MLI_2K (1024 x 1024 — sharp angular faceted crinkled gold Kapton MLI!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Kapton_MLI_2K (faceted aerospace Kapton foil)...")
    sz = 1024
    # Sharp triangular/diamond facet folds via multi-angle triangle-wave interference + noise warp!
    yy, xx = np.mgrid[0:sz, 0:sz]
    u_k = xx / float(sz)
    v_k = yy / float(sz)
    warp1 = _tile_noise_2d(sz, sz, 12, 12, seed=401) * 0.14
    warp2 = _tile_noise_2d(sz, sz, 24, 24, seed=402) * 0.08
    # Sharp diamond-crease folds (|frac - 0.5| produces crisp planar specular foil facets!)
    f1 = np.abs(((u_k * 11.0 + v_k * 9.0 + warp1 * 8.0) % 1.0) * 2.0 - 1.0)
    f2 = np.abs(((u_k * 13.0 - v_k * 11.0 + warp2 * 9.0) % 1.0) * 2.0 - 1.0)
    f3 = np.abs(((u_k * 27.0 + v_k * 23.0 + warp1 * 12.0) % 1.0) * 2.0 - 1.0)
    crinkle = np.minimum(f1, f2) * 0.58 + np.maximum(f1, f2) * 0.24 + f3 * 0.18
    tape = ((xx % 512 < 10) | (yy % 512 < 10)).astype(np.float32)
    h_k = crinkle * (1.0 - tape * 0.65) + tape * 0.58

    # Bright authentic spacecraft gold Kapton foil (#D49F34) catching warm Mars sky glints!
    gold_base = np.array([0.85, 0.64, 0.20], dtype=np.float32)[None, None, :] * (0.76 + 0.42 * crinkle[:, :, None])
    dust_k = np.clip((0.26 - crinkle) * 1.10, 0.0, 0.24)
    alb_k = gold_base * (1.0 - dust_k[:, :, None]) + mars_dust * dust_k[:, :, None]
    nrm_k = _height_to_normal_gl(h_k, strength=6.8)
    ao_k = np.clip(0.78 + crinkle * 0.22, 0.60, 1.0)
    rgh_k = np.clip(0.27 + (1.0 - crinkle) * 0.14 + dust_k * 0.45, 0.18, 0.90)
    met_k = np.clip(0.88 - dust_k * 0.75, 0.12, 0.94)
    orm_k = np.stack((ao_k, rgh_k, met_k), axis=-1)

    mats["kapton"] = (
        _save_rgba_png(alb_k, os.path.join(TEX_DIR, "pbr_kapton_alb.png"), "sRGB"),
        _save_rgba_png(orm_k, os.path.join(TEX_DIR, "pbr_kapton_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_k, os.path.join(TEX_DIR, "pbr_kapton_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 5. Mat_IPEx_Drum_4K (2048 x 2048 — Dedicated 4-Quadrant NASA KSC IPEx Drum Atlas!)
    #    BL (U 0.0..0.5, V 0.0..0.5): Outer spiral titanium-steel shell w/ circumferential basalt wear scratches
    #    TL (U 0.0..0.5, V 0.5..1.0): Heavy Arcadia red-brown basalt dust caked inside scoop mouths & internal spiral baffles!
    #    BR (U 0.5..1.0, V 0.0..0.5): Bright wear-polished tungsten-carbide beveled cutting lips!
    #    TR (U 0.5..1.0, V 0.5..1.0): Outer End-Cap w/ iconic bolted/etched double-spiral baffle seam + rivets!
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_IPEx_Drum_4K (2048x2048 w/ CC0 Mars Basalt Dust + Double-Spiral Endcap)...")
    sz = 2048
    half = 1024
    n_d = _fbm_2d(half, half, 12, 4, seed=501)
    scratches = _tile_noise_2d(half, half, 192, 12, seed=502)
    fine_sc = _tile_noise_2d(half, half, 320, 24, seed=503)

    # BL: Brighter flight bead-blasted titanium-steel shell (#545A63) + bolted axial slice seam stripes + subtle edge dust
    u_h = np.linspace(0.0, 1.0, half, dtype=np.float32)[None, :]
    v_h = np.linspace(0.0, 1.0, half, dtype=np.float32)[:, None]
    shell_col = np.array([0.38, 0.41, 0.45], dtype=np.float32)[None, None, :] + (n_d[:, :, None] - 0.5) * 0.075 + (scratches[:, :, None] - 0.5) * 0.085
    # Crisp machined bolted-flange groove lines near slice bulkhead edges (v ~ 0.08 and v ~ 0.92)
    seam_line = ((np.abs(v_h - 0.08) < 0.009) | (np.abs(v_h - 0.92) < 0.009)).astype(np.float32)
    shell_col = shell_col * (1.0 - seam_line[:, :, None] * 0.42)
    edge_dust = (np.clip((0.14 - v_h) / 0.14, 0.0, 1.0) + np.clip((v_h - 0.86) / 0.14, 0.0, 1.0)) * (0.35 + n_d * 0.72) * 0.48
    trail_dust = np.clip((u_h - 0.74) / 0.26, 0.0, 1.0) * (0.30 + n_d * 0.60) * 0.36
    sh_dust = np.clip(edge_dust + trail_dust, 0.0, 0.64)
    bl_alb = shell_col * (1.0 - sh_dust[:, :, None]) + mars_dust * sh_dust[:, :, None]
    bl_h = 0.5 + (scratches - 0.5) * 0.16 + (fine_sc - 0.5) * 0.10 + (n_d - 0.5) * 0.10 - seam_line * 0.28
    bl_ao = np.clip(0.90 + (n_d - 0.5) * 0.14 - sh_dust * 0.14 - seam_line * 0.22, 0.52, 1.0)
    bl_rgh = np.clip(0.40 + (n_d - 0.5) * 0.12 - scratches * 0.08 + sh_dust * 0.50, 0.24, 0.96)
    bl_met = np.clip(0.78 - sh_dust * 0.72, 0.04, 0.88)

    # TL: Dusty inner spiral chamber & scoop mouth interior (Real CC0 Mars gravel/regolith blended over dark steel!)
    if cc0_reg_alb is not None:
        reg_rgb = cc0_reg_alb[:, :, :3] * np.array([0.96, 0.68, 0.50], dtype=np.float32)[None, None, :]
    else:
        reg_rgb = mars_dust[None, None, :] * (0.80 + 0.42 * n_d[:, :, None])
    dust_cov = np.clip(0.74 + n_d * 0.30, 0.50, 0.96)
    dark_steel = np.array([0.22, 0.23, 0.26], dtype=np.float32)[None, None, :]
    tl_alb = dark_steel * (1.0 - dust_cov[:, :, None]) + reg_rgb * dust_cov[:, :, None]
    tl_h = 0.5 + (n_d - 0.5) * 0.35 + (fine_sc - 0.5) * 0.12
    tl_ao = np.clip(0.74 + n_d * 0.24, 0.50, 0.96)
    tl_rgh = np.clip(0.88 + n_d * 0.10, 0.75, 0.98)
    tl_met = np.clip(0.16 * (1.0 - dust_cov), 0.01, 0.22)

    # BR: Bright wear-polished tungsten-carbide beveled cutting lips (#A6ACB4, bright metallic wear!)
    carb_base = np.array([0.68, 0.71, 0.75], dtype=np.float32)[None, None, :] + (scratches[:, :, None] - 0.5) * 0.09 + (fine_sc[:, :, None] - 0.5) * 0.06
    lip_dust = np.clip((0.20 - v_h) / 0.20, 0.0, 1.0) * (0.35 + n_d * 0.65) * 0.44
    br_alb = carb_base * (1.0 - lip_dust[:, :, None]) + mars_dust * lip_dust[:, :, None]
    br_h = 0.5 + (scratches - 0.5) * 0.20 + (fine_sc - 0.5) * 0.12
    br_ao = np.clip(0.95 - lip_dust * 0.10, 0.72, 1.0)
    br_rgh = np.clip(0.22 + (n_d - 0.5) * 0.07 + lip_dust * 0.62, 0.16, 0.92)
    br_met = np.clip(0.92 - lip_dust * 0.85, 0.05, 0.96)

    # TR: Outer End-Cap w/ Iconic NASA IPEx Bolted/Etched Double-Spiral Baffle Seam!
    st_d = _load_img_rgba(os.path.join(TEX_DIR, "stencil_drum_endcap_1k.png"), half, half)
    ht_d = _load_img_rgba(os.path.join(TEX_DIR, "height_drum_endcap_1k.png"), half, half)
    end_base = np.array([0.39, 0.42, 0.46], dtype=np.float32)[None, None, :] + (n_d[:, :, None] - 0.5) * 0.06
    yy_h, xx_h = np.mgrid[0:half, 0:half]
    rad_h = np.hypot((xx_h - half * 0.5) / (half * 0.5), (yy_h - half * 0.5) / (half * 0.5))
    rim_dust = np.clip((rad_h - 0.72) / 0.28, 0.0, 1.0) * (0.35 + n_d * 0.65) * 0.42
    tr_alb = _alpha_over(end_base, st_d) if st_d is not None else end_base
    tr_alb = tr_alb * (1.0 - rim_dust[:, :, None]) + mars_dust * rim_dust[:, :, None]
    tr_h = (ht_d[:, :, 0] if ht_d is not None else np.full((half, half), 0.5, dtype=np.float32)) + (n_d - 0.5) * 0.07
    tr_ao = np.clip(0.90 + (tr_h - 0.5) * 0.42 - rim_dust * 0.14, 0.52, 1.0)
    tr_rgh = np.clip(0.42 + (n_d - 0.5) * 0.10 + rim_dust * 0.45, 0.26, 0.95)
    tr_met = np.clip(0.75 - rim_dust * 0.68, 0.04, 0.86)

    # Assemble 2048x2048 (Blender bottom-up: row 0..1024 = V 0..0.5 [BL, BR], row 1024..2048 = V 0.5..1.0 [TL, TR])
    bot_alb = np.concatenate((bl_alb, br_alb), axis=1)
    top_alb = np.concatenate((tl_alb, tr_alb), axis=1)
    drum_alb = np.concatenate((bot_alb, top_alb), axis=0)

    bot_h = np.concatenate((bl_h, br_h), axis=1)
    top_h = np.concatenate((tl_h, tr_h), axis=1)
    drum_h = np.concatenate((bot_h, top_h), axis=0)
    drum_nrm = _height_to_normal_gl(drum_h, strength=3.4)
    # Blend real CC0 regolith normal detail into TL (dusty scoop interior!)
    if cc0_reg_nrm is not None:
        drum_nrm[half:sz, 0:half, :] = np.clip(drum_nrm[half:sz, 0:half, :] * 0.35 + cc0_reg_nrm[:, :, :3] * 0.65, 0.0, 1.0)

    drum_ao = np.concatenate((np.concatenate((bl_ao, br_ao), axis=1), np.concatenate((tl_ao, tr_ao), axis=1)), axis=0)
    drum_rgh = np.concatenate((np.concatenate((bl_rgh, br_rgh), axis=1), np.concatenate((tl_rgh, tr_rgh), axis=1)), axis=0)
    drum_met = np.concatenate((np.concatenate((bl_met, br_met), axis=1), np.concatenate((tl_met, tr_met), axis=1)), axis=0)
    drum_orm = np.stack((drum_ao, drum_rgh, drum_met), axis=-1)

    mats["ipex_drum"] = (
        _save_rgba_png(drum_alb, os.path.join(TEX_DIR, "pbr_ipex_drum_alb.png"), "sRGB"),
        _save_rgba_png(drum_orm, os.path.join(TEX_DIR, "pbr_ipex_drum_orm.png"), "Non-Color"),
        _save_rgba_png(drum_nrm, os.path.join(TEX_DIR, "pbr_ipex_drum_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 6. Mat_Al7075_Machined_2K (1024 x 1024 — bead-blasted 7075-T6 aluminum + dusty lower band)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Al7075_Machined_2K...")
    sz = 1024
    n_al = _fbm_2d(sz, sz, 16, 4, seed=601)
    mill = _tile_noise_2d(sz, sz, 256, 8, seed=602)
    alb_al = np.array([0.62, 0.65, 0.69], dtype=np.float32)[None, None, :] + (n_al[:, :, None] - 0.5) * 0.08 + (mill[:, :, None] - 0.5) * 0.035
    v_al = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    dust_al = np.clip((0.30 - v_al) / 0.28, 0.0, 1.0) * (0.45 + n_al * 0.75) * 0.65
    alb_al = alb_al * (1.0 - dust_al[:, :, None]) + mars_dust * dust_al[:, :, None]
    nrm_al = _height_to_normal_gl(n_al * 0.30 + mill * 0.25, strength=1.6)
    ao_al = np.clip(0.92 + (n_al - 0.5) * 0.14, 0.74, 1.0)
    rgh_al = np.clip(0.36 + (n_al - 0.5) * 0.10 + dust_al * 0.54, 0.22, 0.94)
    met_al = np.clip(0.80 - dust_al * 0.74, 0.04, 0.88)
    orm_al = np.stack((ao_al, rgh_al, met_al), axis=-1)

    mats["al7075"] = (
        _save_rgba_png(alb_al, os.path.join(TEX_DIR, "pbr_al7075_alb.png"), "sRGB"),
        _save_rgba_png(orm_al, os.path.join(TEX_DIR, "pbr_al7075_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_al, os.path.join(TEX_DIR, "pbr_al7075_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 7. Mat_Ti_SpringWheel_2K (2048 x 2048 — Standardized Meridian Fleet Wheel Texture!)
    #    Exact match to CON-HAUL-01:
    #      Left half  (U 0.0..0.5): Woven helical titanium spring-mesh wire + Arcadia dust trapped in weave
    #      Right half (U 0.5..1.0): Outer tire carcass & chevron grousers (polished Ti crests + heavy Mars dust!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Ti_SpringWheel_2K (2048x2048, standardized w/ CON-HAUL-01)...")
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
    tread_h = np.clip(tread_h * 0.72 + wire_h * 0.28, 0.0, 1.0)

    is_right = (xx >= 0.5).astype(np.float32)
    h_w = wire_h * (1.0 - is_right) + tread_h * is_right
    h_w = np.clip(h_w + (n_w - 0.5) * 0.14, 0.0, 1.0)

    ti_wire = np.array([0.38, 0.40, 0.44], dtype=np.float32)[None, None, :]
    ti_bright = np.array([0.62, 0.64, 0.67], dtype=np.float32)[None, None, :]
    dust_w = np.clip((1.0 - h_w) * 0.86 + 0.32 * is_right + (n_w - 0.5) * 0.24, 0.18, 0.92)
    crest_wear = np.clip((h_w - 0.76) * 3.4, 0.0, 1.0)
    alb_w = ti_wire * (1.0 - crest_wear[:, :, None]) + ti_bright * crest_wear[:, :, None]
    alb_w = alb_w * (1.0 - dust_w[:, :, None]) + mars_dust[None, None, :] * dust_w[:, :, None]

    nrm_w = _height_to_normal_gl(h_w, strength=3.6)
    ao_w = np.clip(0.42 + h_w * 0.58, 0.38, 1.0)
    rgh_w = np.clip(0.46 + dust_w * 0.50 - crest_wear * 0.08, 0.38, 0.96)
    met_w = np.clip(0.76 * (1.0 - dust_w * 0.92) + crest_wear * 0.12, 0.03, 0.84)
    orm_w = np.stack((ao_w, rgh_w, met_w), axis=-1)

    mats["ti_mesh"] = (
        _save_rgba_png(alb_w, os.path.join(TEX_DIR, "pbr_spring_wheel_alb.png"), "sRGB"),
        _save_rgba_png(orm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_nrm.png"), "Non-Color"),
    )
    del alb_w, orm_w, nrm_w, n_w, yy, xx

    return mats


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> dict:
    """Creates exactly 8 glTF-clean PBR materials (strictly <= 10 budget)."""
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

    mats = {
        "gunmetal": make_pbr("Mat_Chassis_Gunmetal_4K", "gunmetal", normal_str=0.85),
        "ochre": make_pbr("Mat_Arm_SafetyOchre_2K", "ochre", normal_str=0.80),
        "z93": make_pbr("Mat_Z93_Radiator_2K", "z93", normal_str=0.72),
        "kapton": make_pbr("Mat_Kapton_MLI_2K", "kapton", normal_str=1.05),
        "ipex_drum": make_pbr("Mat_IPEx_Drum_4K", "ipex_drum", normal_str=0.92),
        "al7075": make_pbr("Mat_Al7075_Machined_2K", "al7075", normal_str=0.60),
        "ti_mesh": make_pbr("Mat_Ti_SpringWheel_2K", "ti_mesh", normal_str=1.15),
    }

    # 8th material: Subtle low-profile amber aerospace safety strobe
    m_bcn = bpy.data.materials.new(name="Mat_Amber_Strobe")
    m_bcn.use_nodes = True
    bsdf = m_bcn.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.56, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.52, 0.06, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.2
    mats["beacon"] = m_bcn

    return mats


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVE HELPERS WITH CLEAN EXPLICIT UVs
# ---------------------------------------------------------------------------
def _set_uv_rect(bm: bmesh.types.BMesh, faces, uv_box: tuple[float, float, float, float]):
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    du, dv = u1 - u0, v1 - v0
    if not faces:
        return
    xs, ys, zs = [], [], []
    for f in faces:
        for v in f.verts:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    z0, z1 = min(zs), max(zs)
    rx = max(x1 - x0, 1e-5)
    ry = max(y1 - y0, 1e-5)
    rz = max(z1 - z0, 1e-5)

    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                tu = (co.x - x0) / rx
                tv = (co.y - y0) / ry
            elif ax >= ay:
                tu = (co.y - y0) / ry
                tv = (co.z - z0) / rz
            else:
                tu = (co.x - x0) / rx
                tv = (co.z - z0) / rz
            lp[uv_layer].uv = (u0 + tu * du, v0 + tv * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    bevel: float = 0.0,
    rot_m: Matrix | None = None,
    smooth: bool = False,
):
    c = gvec(*center_g)
    s = gsize(*size_g)
    m = Matrix.Translation(c)
    if rot_m is not None:
        m = m @ rot_m
    ms = Matrix.Diagonal((s.x, s.y, s.z, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ ms)
    verts = res["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bev = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        faces = [f for f in (set(faces) | set(bev.get("faces", []))) if f.is_valid]
    else:
        faces = [f for f in faces if f.is_valid]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _set_uv_rect(bm, faces, uv_box)
    return faces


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
    diff = b - a
    length = diff.length
    if length < 1e-6:
        return []
    mid = (a + b) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat,
    )
    verts = res["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _set_uv_rect(bm, faces, uv_box)
    return faces


def add_beam_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    w_lat: float,
    h_vert: float,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    bevel: float = 0.0,
    pad_end: float = 0.0,
    smooth: bool = False,
):
    """Creates a crisp aerospace rectangular/chamfered structural box-section beam between p0_g and p1_g."""
    a = gvec(*p0_g)
    b = gvec(*p1_g)
    diff = b - a
    length = diff.length
    if length < 1e-6:
        return []
    e_z = diff / length
    if abs(e_z.z) < 0.95:
        ref = Vector((0.0, 0.0, 1.0))  # Godot +Y up -> e_x is horizontal lateral, e_y is vertical
        e_x = ref.cross(e_z).normalized()
        e_y = e_z.cross(e_x).normalized()
    else:
        # Vertical post: e_x along +X (lateral width), e_y along fore-aft
        ref = Vector((0.0, 1.0, 0.0))
        e_x = ref.cross(e_z).normalized()
        e_y = e_z.cross(e_x).normalized()
    mid = (a + b) * 0.5
    rot = Matrix((
        (e_x.x, e_y.x, e_z.x, 0.0),
        (e_x.y, e_y.y, e_z.y, 0.0),
        (e_x.z, e_y.z, e_z.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    ms = Matrix.Diagonal((float(w_lat), float(h_vert), float(length + 2.0 * pad_end), 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(mid) @ rot @ ms)
    verts = res["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bev = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        faces = [f for f in (set(faces) | set(bev.get("faces", []))) if f.is_valid]
    else:
        faces = [f for f in faces if f.is_valid]
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _set_uv_rect(bm, faces, uv_box)
    return faces


def add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos_g: tuple[float, float, float],
    dir_g: tuple[float, float, float],
    radius: float,
    height: float,
    mat_idx: int,
    uv_box: tuple[float, float, float, float] = (0.1, 0.55, 0.9, 0.95),
):
    d = Vector(dir_g).normalized()
    p1 = (pos_g[0] + d.x * height, pos_g[1] + d.y * height, pos_g[2] + d.z * height)
    return add_cyl_between(bm, pos_g, p1, radius, radius, 6, mat_idx, uv_box, cap=True, smooth=False)


def add_stencil_quad(
    bm: bmesh.types.BMesh,
    p_bl_g: tuple[float, float, float],
    p_br_g: tuple[float, float, float],
    p_tr_g: tuple[float, float, float],
    p_tl_g: tuple[float, float, float],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    expected_normal_g: tuple[float, float, float] | None = None,
):
    """Creates a clean outward-facing quad mapped strictly (bl->br->tr->tl) to (u0,v0)->(u1,v1)."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    pts = [p_bl_g, p_br_g, p_tr_g, p_tl_g]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if expected_normal_g is not None:
        v0b, v1b, v2b = gvec(*pts[0]), gvec(*pts[1]), gvec(*pts[2])
        nb = (v1b - v0b).cross(v2b - v0b)
        exp_b = gvec(*expected_normal_g)
        if nb.dot(exp_b) < 0.0:
            # Flip winding while preserving exact vertex-to-UV correspondence!
            pts = list(reversed(pts))
            uvs = list(reversed(uvs))
    verts = [bm.verts.new(gvec(*p)) for p in pts]
    f = bm.faces.new(verts)
    f.material_index = mat_idx
    f.smooth = False
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def add_quad_uv(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    uvs: list[tuple[float, float]],
    mat_idx: int,
    smooth: bool = False,
):
    uv_layer = bm.loops.layers.uv.verify()
    vs = [bm.verts.new(gvec(*p)) for p in pts_g]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = smooth
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def add_quad_strip(
    bm: bmesh.types.BMesh,
    ring_a_g: list[tuple[float, float, float]],
    ring_b_g: list[tuple[float, float, float]],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    flip: bool = False,
    smooth: bool = True,
):
    """Connects two equal-length point sequences with clean UV-mapped quads."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    n = len(ring_a_g)
    va = [bm.verts.new(gvec(*p)) for p in ring_a_g]
    vb = [bm.verts.new(gvec(*p)) for p in ring_b_g]
    faces = []
    for i in range(n - 1):
        tu0 = u0 + (u1 - u0) * (i / float(n - 1))
        tu1 = u0 + (u1 - u0) * ((i + 1) / float(n - 1))
        if not flip:
            verts = (va[i], va[i + 1], vb[i + 1], vb[i])
            uvs = ((tu0, v0), (tu1, v0), (tu1, v1), (tu0, v1))
        else:
            verts = (va[i + 1], va[i], vb[i], vb[i + 1])
            uvs = ((tu1, v0), (tu0, v0), (tu0, v1), (tu1, v1))
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.smooth = smooth
        for lp, uv in zip(f.loops, uvs):
            lp[uv_layer].uv = uv
        faces.append(f)
    return faces


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_e: Euler | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    # Triangulate cleanly before exporting so Blender glTF computes 100% crisp MikkTSpace tangents!
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    # Keep only actually referenced material slots so draw calls per mesh stay minimal!
    used_indices = sorted({p.material_index for p in mesh.polygons})
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for oi in used_indices:
        mesh.materials.append(mat_list[oi])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = gvec(*loc_g)
    obj.rotation_mode = "YXZ"
    if rot_e is not None:
        obj.rotation_euler = rot_e
    return obj


# ---------------------------------------------------------------------------
# 1. REAL NASA KSC IPEx 6-SLICE PHASE-STAGGERED DUAL-SPIRAL VOLUTE DRUM!
# ---------------------------------------------------------------------------
def build_ipex_spiral_drum(
    name: str,
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    dir_sign: int,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Constructs an authentic NASA KSC Swamp Works IPEx flight bucket drum:
      - Total width W = 2.240 m (x in [-1.120, +1.120]), OD = 0.860 m (r_max = 0.430 m), r_min = 0.340 m.
      - 6 continuous bolted axial spiral-volute slices (w_slice = 0.3733 m each, ZERO longitudinal gaps!).
      - Every slice has a TRUE 2-lobe (180-deg symmetric) Archimedean spiral volute shell:
          * Outer curved shell spirals from r_max=0.426 m down to r_min=0.340 m over 180 deg,
            with a crisp 90 mm radial full-width curved intake scoop mouth + beveled tungsten-carbide
            cutting lip reaching r=0.430 m with subtle machined edge serrations!
          * Internal curved spiral baffle walls visibly coil inward from r_min=0.340 m down to r_core=0.148 m,
            creating real hollow dusty nautilus scroll chambers inside EVERY scoop mouth!
          * Adjacent slices rotated by 30 deg -> 12 mouths spaced every 30 deg across 360 deg,
            100% continuous full-width excavation coverage & iconic stepped spiral-drum silhouette!
      - Flat outer end-caps display iconic bolted/etched double-spiral baffle seam + 3D spiral weld ribs +
        perimeter bolts + machined central outboard drive hub flange!
      - dir_sign = +1 for Front (+Z, scoops bottom-rearward); dir_sign = -1 for Rear (-Z, mirrored 180 deg!).
    """
    bm = bmesh.new()
    m_drum = m_idx["ipex_drum"]

    # UV atlas quadrants of Mat_IPEx_Drum_4K:
    uv_shell = (0.02, 0.02, 0.48, 0.48)      # BL: dark metallic titanium-steel outer shell w/ basalt scratches
    uv_dust_in = (0.02, 0.52, 0.48, 0.98)    # TL: Arcadia red-brown basalt dust inside mouths & internal baffles!
    uv_carbide = (0.52, 0.02, 0.98, 0.48)    # BR: wear-polished beveled tungsten-carbide cutting lip!
    uv_endcap = (0.50, 0.50, 1.00, 1.00)     # TR: iconic double-spiral end-cap seam & rivets!

    W_total = 2.240
    n_slices = 6
    w_slice = W_total / float(n_slices)  # 0.37333 m
    r_core = 0.145
    r_min = 0.340
    r_lip_shell = 0.422   # outer shell lip base; beveled carbide blade reaches exact r_max = 0.430 m!
    r_max = 0.430
    wall_t = 0.011        # 11 mm solid titanium-steel volute wall thickness
    baffle_t = 0.009      # 9 mm internal spiral baffle thickness
    n_outer = 14          # 14 smooth arc segments per 180-deg lobe = 28 segs full circumference
    n_inner = 10          # 10 smooth spiral baffle segments coiling inward to core

    # Continuous hollow structural center core tube tying all 6 slices & outboard hubs together
    add_cyl_between(bm, (-W_total * 0.5, 0.0, 0.0), (W_total * 0.5, 0.0, 0.0), r_core, r_core, 16, m_drum, uv_dust_in, cap=False)

    # Helper to compute exact (y, z) from polar angle phi: z = r*cos(phi), y = r*sin(phi)
    def pz(r: float, phi: float) -> tuple[float, float]:
        return (r * math.sin(phi), r * math.cos(phi))  # returns (y, z)

    for si in range(n_slices):
        x_left = -W_total * 0.5 + si * w_slice
        x_right = x_left + w_slice
        # Tiny 1.5 mm machined seam relief between slices (backed by interior r=0.336 bulkhead seal ring!)
        xa = x_left + (0.000 if si == 0 else 0.0015)
        xb = x_right - (0.000 if si == n_slices - 1 else 0.0015)
        # Inner cavity wall planes (6 mm thick slice bulkhead side cheeks)
        xa_in = xa + 0.006
        xb_in = xb - 0.006

        # Angular phase stagger: 30 deg per slice (0, 30, 60, 90, 120, 150 deg)!
        # Offset by +34 deg so 4-5 wide open dusty spiral scoop mouths march diagonally across top/front!
        phase = math.radians(34.0 + si * 30.0) * dir_sign

        # Solid thin bulkhead seal ring between adjacent slices (at r=0.335 so zero gaps ever visible!)
        if si > 0:
            add_cyl_between(
                bm,
                (x_left - 0.0025, 0.0, 0.0),
                (x_left + 0.0025, 0.0, 0.0),
                r_min - 0.004,
                r_min - 0.004,
                24,
                m_drum,
                uv_shell,
                cap=False,
                smooth=True,
            )

        # Build BOTH 180-deg symmetric spiral lobes for this slice
        for lobe in range(2):
            phi0 = phase + lobe * math.pi

            # --- A. OUTER CURVED SPIRAL VOLUTE SHELL (t: 0 -> 1, sweeping 180 deg trailing!) ---
            pts_out_a, pts_out_b = [], []
            pts_in_a, pts_in_b = [], []
            for k in range(n_outer + 1):
                t = k / float(n_outer)
                phi = phi0 + dir_sign * (math.pi * t)
                # Smooth Archimedean/slightly-flared volute spiral from r_lip_shell (0.422) -> r_min (0.340)
                r_o = r_lip_shell - (r_lip_shell - r_min) * (t ** 0.90)
                r_i = r_o - wall_t
                yo, zo = pz(r_o, phi)
                yi, zi = pz(r_i, phi)
                pts_out_a.append((xa, yo, zo))
                pts_out_b.append((xb, yo, zo))
                pts_in_a.append((xa_in, yi, zi))
                pts_in_b.append((xb_in, yi, zi))

            # Flip winding automatically for dir_sign so ALL normals point strictly outward!
            # Check: when dir_sign=+1, phi increases (Y->-Z->-Y->+Z? Wait: z=cos, y=sin -> phi=0 is +Z, phi=pi/2 is +Y:
            # increasing phi moves +Z -> +Y! Cross product (a->b along +X) x (tangent along +phi):
            # at phi=0 (+Z), tangent is +Y; (+X) x (+Y) = +Z (OUTWARD!).
            # In add_quad_strip(va, vb, flip=False): quad is (va[i], va[i+1], vb[i+1], vb[i]):
            # edge1 = va[i+1]-va[i] (+phi = +Y), edge2 = vb[i]-va[i] (+X).
            # In Blender coords gvec(x, y, z) = (x, -z, y):
            # edge1 (+Y_g) = (0, 0, +1)_b; edge2 (+X_g) = (+1, 0, 0)_b -> edge1 x edge2 = (0, +1, 0)_b = (0, 0, -1)_g (-Z INWARD!).
            # Therefore flip=True points OUTWARD when dir_sign=+1, and flip=False points OUTWARD when dir_sign=-1!
            outer_flip = (dir_sign > 0)
            add_quad_strip(bm, pts_out_a, pts_out_b, m_drum, uv_shell, flip=outer_flip, smooth=True)
            # Inner dusty concave roof of the scoop channel!
            add_quad_strip(bm, pts_in_a, pts_in_b, m_drum, uv_dust_in, flip=(not outer_flip), smooth=True)

            # Close front & rear wall-thickness rim at the trailing heel (k = n_outer)
            # (Leading edge k = 0 transitions cleanly into the beveled carbide cutting blade below!)

            # --- B. SOLID CNC BEVELED TUNGSTEN-CARBIDE CUTTING LIP + SUBTLE MACHINED SERRATIONS (at t = 0!) ---
            # Flush-tangent chamfered carbide cutting edge integrated cleanly onto the spiral lip (r_max = 0.430 m),
            # spanning slice width [xa + 0.002 .. xb - 0.002] with 7 subtle 3.5 mm machined bevel scallops — ZERO dog-ear tabs!
            n_serr = 7
            rad_y, rad_z = math.sin(phi0), math.cos(phi0)
            cut_y = -dir_sign * math.cos(phi0)
            cut_z = +dir_sign * math.sin(phi0)

            base_out_y, base_out_z = pz(r_lip_shell, phi0)
            base_in_y, base_in_z = pz(r_lip_shell - wall_t, phi0)
            # Midpoint anchor just inside wall thickness so lip forms a solid wedge tapering smoothly into the shell!
            mid_r = r_lip_shell - wall_t * 0.42
            mid_y, mid_z = pz(mid_r, phi0)

            blade_top_pts = []
            blade_tip_pts = []
            blade_bot_pts = []
            n_bx = n_serr * 2
            x_lip_a = xa + 0.001
            x_lip_b = xb - 0.001
            for bx_i in range(n_bx + 1):
                fx = bx_i / float(n_bx)
                xx = x_lip_a + (x_lip_b - x_lip_a) * fx
                # Taper serration smoothly at exact slice corners (bx_i == 0 or n_bx) so slice edges look CNC flush!
                is_edge = (bx_i == 0 or bx_i == n_bx)
                scallop = (1.0 if (bx_i % 2 == 1) else 0.0) if not is_edge else 0.0
                tip_fwd = 0.009 + scallop * 0.0042      # crisp 9..13.2 mm flush-tangent carbide bevel edge!
                tip_rad = 0.0045 + scallop * 0.0022
                ty = mid_y + rad_y * tip_rad + cut_y * tip_fwd
                tz = mid_z + rad_z * tip_rad + cut_z * tip_fwd
                cur_r = math.hypot(ty, tz)
                if cur_r > r_max:
                    sc = r_max / cur_r
                    ty *= sc
                    tz *= sc
                blade_top_pts.append((xx, base_out_y, base_out_z))
                blade_tip_pts.append((xx, ty, tz))
                blade_bot_pts.append((xx, base_in_y, base_in_z))

            # Top & bottom beveled carbide facets + solid closed triangular side cheeks
            add_quad_strip(bm, blade_top_pts, blade_tip_pts, m_drum, uv_carbide, flip=(not outer_flip), smooth=False)
            add_quad_strip(bm, blade_tip_pts, blade_bot_pts, m_drum, uv_carbide, flip=(not outer_flip), smooth=False)
            for idx_end, want_pos in ((0, False), (-1, True)):
                tri_pts = [blade_top_pts[idx_end], blade_tip_pts[idx_end], blade_bot_pts[idx_end]]
                v0b, v1b, v2b = gvec(*tri_pts[0]), gvec(*tri_pts[1]), gvec(*tri_pts[2])
                nb = (v1b - v0b).cross(v2b - v0b)
                if (want_pos and nb.x < 0.0) or ((not want_pos) and nb.x > 0.0):
                    tri_pts = list(reversed(tri_pts))
                add_quad_uv(bm, tri_pts, [(0.60, 0.10), (0.90, 0.35), (0.60, 0.35)], m_drum, smooth=False)

            # --- C. INTERNAL COILING SPIRAL BAFFLE WALL (visible inside EVERY open scoop mouth!) ---
            # Starts smoothly at the trailing heel (phi = phi0 + dir_sign*pi, r = r_min = 0.340 m)
            # and coils INWARD another 215 deg down to r_core = 0.145 m!
            baf_out_a, baf_out_b = [], []
            baf_in_a, baf_in_b = [], []
            for k in range(n_inner + 1):
                s = k / float(n_inner)
                phi = phi0 + dir_sign * (math.pi + 1.18 * math.pi * s)
                r_bo = r_min - (r_min - (r_core + baffle_t)) * s
                r_bi = r_bo - baffle_t
                yo, zo = pz(r_bo, phi)
                yi, zi = pz(r_bi, phi)
                baf_out_a.append((xa_in, yo, zo))
                baf_out_b.append((xb_in, yo, zo))
                baf_in_a.append((xa_in, yi, zi))
                baf_in_b.append((xb_in, yi, zi))

            # Both faces of internal spiral baffle coated in dusty Arcadia Mars regolith!
            add_quad_strip(bm, baf_out_a, baf_out_b, m_drum, uv_dust_in, flip=outer_flip, smooth=True)
            add_quad_strip(bm, baf_in_a, baf_in_b, m_drum, uv_dust_in, flip=(not outer_flip), smooth=True)

            # --- D. SOLID ANNULAR VOLUTE BULKHEAD SIDE-WALLS CLOSING THIS SLICE AT xa & xb! ---
            # For each segment k along this lobe's outer shell (0..n_outer), connect r_core -> r_out(k)
            # on BOTH left (xa) and right (xb) faces! This creates watertight stepped volute faces between
            # adjacent 30-deg staggered slices AND forms the flat outer end-caps at slice 0 & slice 5!
            for side_idx, x_plane in enumerate((xa, xb)):
                is_outer_endcap = (si == 0 and side_idx == 0) or (si == n_slices - 1 and side_idx == 1)
                face_is_pos_x = (side_idx == 1)
                uv_layer = bm.loops.layers.uv.verify()

                for k in range(n_outer):
                    t0 = k / float(n_outer)
                    t1 = (k + 1) / float(n_outer)
                    p_a = phi0 + dir_sign * (math.pi * t0)
                    p_b = phi0 + dir_sign * (math.pi * t1)
                    ro_a = r_lip_shell - (r_lip_shell - r_min) * (t0 ** 0.90)
                    ro_b = r_lip_shell - (r_lip_shell - r_min) * (t1 ** 0.90)

                    y_oa, z_oa = pz(ro_a, p_a)
                    y_ob, z_ob = pz(ro_b, p_b)
                    y_ia, z_ia = pz(r_core, p_a)
                    y_ib, z_ib = pz(r_core, p_b)

                    # Winding order so normal points strictly -X on left face, +X on right face
                    # In YZ plane, increasing phi goes +Z -> +Y (CCW when looking from -X, CW when looking from +X).
                    # Wait: check in Blender coords! Let's compute outward normal explicitly via cross product!
                    q_pts = [
                        (x_plane, y_ia, z_ia),
                        (x_plane, y_oa, z_oa),
                        (x_plane, y_ob, z_ob),
                        (x_plane, y_ib, z_ib),
                    ]
                    v0b, v1b, v2b = gvec(*q_pts[0]), gvec(*q_pts[1]), gvec(*q_pts[2])
                    n_b = (v1b - v0b).cross(v2b - v0b)
                    want_pos_x = face_is_pos_x
                    if (want_pos_x and n_b.x < 0.0) or ((not want_pos_x) and n_b.x > 0.0):
                        q_pts = list(reversed(q_pts))

                    # UVs: outer end-caps map planar polar coordinates straight onto TR double-spiral quadrant!
                    # Interior stepped slice bulkheads map cleanly onto dusty titanium shell BL quadrant!
                    q_uvs = []
                    for qp in q_pts:
                        if is_outer_endcap:
                            # Align 2D double-spiral texture 1:1 with the 3D spiral baffle rib!
                            # 3D baffle starts at (phase + pi) and sweeps dir_sign * (+1.18*pi);
                            # GDI+ image (Y-down -> Blender V-up) drew spiral from baseAng=0 sweeping -1.22*pi in Blender UV!
                            # Therefore ang_tex = -(atan2(y, z) - (phase + pi)) * dir_sign aligns 2D groove & 3D rib dead-center!
                            rel_ang = math.atan2(qp[1], qp[2]) - (phase + math.pi)
                            rel_r = math.hypot(qp[1], qp[2]) / r_max
                            ang_tex = -rel_ang * dir_sign
                            u_t = 0.75 + 0.242 * rel_r * math.cos(ang_tex)
                            v_t = 0.75 + 0.242 * rel_r * math.sin(ang_tex)
                            q_uvs.append((u_t, v_t))
                        else:
                            # Radial step bulkhead between slices: dark dusty titanium steel
                            u_t = 0.25 + 0.20 * (qp[2] / r_max)
                            v_t = 0.25 + 0.20 * (qp[1] / r_max)
                            q_uvs.append((u_t, v_t))
                    add_quad_uv(bm, q_pts, q_uvs, m_drum, smooth=False)

                # Inner bulkhead cheek (inside cavity at xa_in / xb_in) — visible inside open scoop mouths!
                x_cav = xa_in if side_idx == 0 else xb_in
                for k in range(n_outer):
                    t0 = k / float(n_outer)
                    t1 = (k + 1) / float(n_outer)
                    p_a = phi0 + dir_sign * (math.pi * t0)
                    p_b = phi0 + dir_sign * (math.pi * t1)
                    ri_a = (r_lip_shell - (r_lip_shell - r_min) * (t0 ** 0.90)) - wall_t
                    ri_b = (r_lip_shell - (r_lip_shell - r_min) * (t1 ** 0.90)) - wall_t
                    # Only span down to r_min - 0.14 inside the scoop cavity
                    r_bot_c = r_core + 0.01
                    y_oa, z_oa = pz(ri_a, p_a)
                    y_ob, z_ob = pz(ri_b, p_b)
                    y_ia, z_ia = pz(r_bot_c, p_a)
                    y_ib, z_ib = pz(r_bot_c, p_b)
                    q_pts = [(x_cav, y_ia, z_ia), (x_cav, y_oa, z_oa), (x_cav, y_ob, z_ob), (x_cav, y_ib, z_ib)]
                    v0b, v1b, v2b = gvec(*q_pts[0]), gvec(*q_pts[1]), gvec(*q_pts[2])
                    n_b = (v1b - v0b).cross(v2b - v0b)
                    # Cavity interior cheek faces INWARD (+X on left cheek, -X on right cheek!)
                    want_pos_x = (side_idx == 0)
                    if (want_pos_x and n_b.x < 0.0) or ((not want_pos_x) and n_b.x > 0.0):
                        q_pts = list(reversed(q_pts))
                    q_uvs = [(0.25 + 0.20 * (p[2] / r_max), 0.75 + 0.20 * (p[1] / r_max)) for p in q_pts]
                    add_quad_uv(bm, q_pts, q_uvs, m_drum, smooth=False)

    # --- E. ICONIC NASA IPEx OUTER END-CAP HARDWARE (Perimeter Bolts + Hub Flange + Protruding Coaxial Axle Spindles!) ---
    # (Iconic NASA IPEx double-spiral baffle seam + countersunk rivets are razor-sharp etched & normal-mapped on the flat endplate!)
    uv_al_spindle = (0.08, 0.50, 0.92, 0.94)
    uv_gun_seal = (0.04, 0.04, 0.46, 0.46)
    for end_sign, end_si in ((-1.0, 0), (+1.0, n_slices - 1)):
        x_cap = end_sign * (W_total * 0.5)  # ±1.120 m exact drum endcap face

        # Perimeter structural hex bolts (12 around outer endplate, protruding +8 mm -> ±1.128 m)
        for bi in range(12):
            ang = bi * math.tau / 12.0
            by, bz = pz(0.305, ang)
            add_hex_bolt(bm, (x_cap, by, bz), (end_sign, 0.0, 0.0), 0.009, 0.008, m_drum, uv_carbide)

        # 1. Bolted central outboard drive hub flange on drum endcap (|x| = 1.120 -> 1.136 m)
        add_cyl_between(
            bm,
            (x_cap, 0.0, 0.0),
            (x_cap + end_sign * 0.016, 0.0, 0.0),
            0.142,
            0.132,
            16,
            m_drum,
            uv_shell,
            cap=True,
            smooth=True,
        )
        # 8 Outboard drive hub lug bolts
        for bi in range(8):
            ang = bi * math.tau / 8.0
            by, bz = pz(0.108, ang)
            add_hex_bolt(bm, (x_cap + end_sign * 0.015, by, bz), (end_sign, 0.0, 0.0), 0.010, 0.008, m_drum, uv_carbide)

        # 2. Stepped machined bearing shoulder collar (|x| = 1.135 -> 1.147 m)
        add_cyl_between(
            bm,
            (x_cap + end_sign * 0.015, 0.0, 0.0),
            (x_cap + end_sign * 0.027, 0.0, 0.0),
            0.086,
            0.078,
            16,
            m_idx["al7075"],
            uv_al_spindle,
            cap=True,
            smooth=True,
        )

        # 3. Exposed bright machined coaxial drum axle spindle bridging cleanly across the +55 mm air gap
        #    (|x| = 1.145 -> 1.200 m, seating 25 mm deep inside the outboard pillow-block bearing housing at |x| = 1.175 m!)
        add_cyl_between(
            bm,
            (x_cap + end_sign * 0.025, 0.0, 0.0),
            (x_cap + end_sign * 0.080, 0.0, 0.0),
            0.064,
            0.064,
            16,
            m_idx["al7075"],
            uv_al_spindle,
            cap=True,
            smooth=True,
        )
        # Crisp dark labyrinth dust-seal ring seated right at the bearing housing bore entrance (|x| = 1.167 -> 1.176 m)
        add_cyl_between(
            bm,
            (x_cap + end_sign * 0.047, 0.0, 0.0),
            (x_cap + end_sign * 0.056, 0.0, 0.0),
            0.074,
            0.074,
            14,
            m_idx["gunmetal"],
            uv_gun_seal,
            cap=True,
            smooth=True,
        )

    return finalize_mesh_obj(name, bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 2. STANDARDIZED MERIDIAN FLEET NASA GLENN TITANIUM SPRING-MESH WHEEL (OD = 0.92 m, W = 0.38 m)
#    Exact port of CON-HAUL-01's closed-tread chevron-grouser spring-mesh wheel design,
#    proportionally scaled from 0.84x0.34 m -> CON-EXC-01's 0.920 m OD x 0.380 m W!
# ---------------------------------------------------------------------------
def build_ti_spring_wheel(
    name: str,
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    side_sign: float,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Standardized Meridian fleet NASA Glenn non-pneumatic Ti spring-mesh wheel (matching CON-HAUL-01):
      - OD = 0.920 m (R_outer_tread = 0.460 m -> axle at y=0.460 sits wheel flush at y=0.000 m!)
      - Width = 0.380 m (w_half = 0.190 m)
      - Central machined Ti/Al hub drum + bolted recessed dark outboard hubcap & 8 hex lug bolts
      - Twin inner & outer spring-retaining titanium bead rings on both sidewalls
      - 10 radial structural spokes + 18 criss-crossing helical open-weave titanium wire lattice strands
      - 6-point crowned woven titanium carcass band + 24 alternating dusty chevron titanium grouser cleats!
    """
    bm = bmesh.new()
    uv_al = (0.08, 0.45, 0.92, 0.95)
    uv_gun = (0.04, 0.04, 0.46, 0.46)
    uv_mesh = (0.02, 0.02, 0.48, 0.98)     # Left half of Mat_Ti_SpringWheel_2K (woven Ti wire)
    uv_tread = (0.52, 0.02, 0.98, 0.98)    # Right half of Mat_Ti_SpringWheel_2K (chevron tread + Mars dust)

    # Exact radial scale = 0.460 / 0.420 (1.09524), axial scale = 0.190 / 0.170 (1.11765)
    r_outer_tread = 0.4600  # EXACT 0.920 m OD!
    r_carcass_out = 0.4447
    r_carcass_in = 0.4118
    r_hub_rim = 0.2245
    w_half = 0.1900         # EXACT 0.380 m width!

    # 1. Central machined aluminum/titanium wheel hub drum + bolted recessed outboard hubcap
    add_cyl_between(bm, (-0.151, 0.0, 0.0), (+0.151, 0.0, 0.0), 0.202, 0.202, 24, m_idx["al7075"], uv_al)
    ob_x = side_sign * 0.154
    add_cyl_between(bm, (side_sign * 0.128, 0.0, 0.0), (side_sign * 0.170, 0.0, 0.0), 0.137, 0.115, 20, m_idx["gunmetal"], uv_gun)
    add_cyl_between(bm, (side_sign * 0.165, 0.0, 0.0), (side_sign * 0.186, 0.0, 0.0), 0.074, 0.061, 16, m_idx["al7075"], uv_al)
    for k in range(8):
        ang = k * (2.0 * math.pi / 8.0)
        by = math.cos(ang) * 0.162
        bz = math.sin(ang) * 0.162
        add_cyl_between(bm, (ob_x, by, bz), (ob_x + side_sign * 0.018, by, bz), 0.013, 0.013, 6, m_idx["al7075"], uv_al, smooth=False)

    # 2. Inner & Outer spring-retaining titanium bead rings (R = 0.2245 m & R = 0.4118 m on both sidewalls!)
    for sx in (-0.165, +0.165):
        n_seg = 22
        for i in range(n_seg):
            a0 = i * 2.0 * math.pi / n_seg
            a1 = (i + 1) * 2.0 * math.pi / n_seg
            p0 = (sx, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p1 = (sx, math.cos(a1) * r_hub_rim, math.sin(a1) * r_hub_rim)
            add_cyl_between(bm, p0, p1, 0.014, 0.014, 5, m_idx["al7075"], uv_al, cap=False)
            q0 = (sx * 1.05, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            q1 = (sx * 1.05, math.cos(a1) * r_carcass_in, math.sin(a1) * r_carcass_in)
            add_cyl_between(bm, q0, q1, 0.012, 0.012, 5, m_idx["al7075"], uv_al, cap=False)

    # 3. 10 radial structural hub spokes + REAL 3D NASA Glenn criss-cross open-weave titanium spring mesh!
    n_spokes = 10
    for k in range(n_spokes):
        a0 = k * 2.0 * math.pi / n_spokes
        a_out = a0 + 0.16
        for sx in (-0.128, +0.128):
            p_in = (sx, math.cos(a0) * 0.197, math.sin(a0) * 0.197)
            p_mid = (sx * 1.18, math.cos(a_out) * 0.323, math.sin(a_out) * 0.323)
            p_rim = (sx * 1.24, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            add_cyl_between(bm, p_in, p_mid, 0.012, 0.011, 4, m_idx["ti_mesh"], uv_mesh, cap=False)
            add_cyl_between(bm, p_mid, p_rim, 0.011, 0.011, 4, m_idx["ti_mesh"], uv_mesh, cap=False)

    # Open-weave helical titanium wire criss-cross lattice across BOTH sidewalls!
    n_weave = 18
    for sx_w in (-0.172, +0.172):
        for k in range(n_weave):
            a0 = k * 2.0 * math.pi / n_weave
            a_cw = a0 + 0.44
            a_ccw = a0 - 0.44
            p_in = (sx_w * 0.93, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p_cw = (sx_w, math.cos(a_cw) * r_carcass_in, math.sin(a_cw) * r_carcass_in)
            p_ccw = (sx_w, math.cos(a_ccw) * r_carcass_in, math.sin(a_ccw) * r_carcass_in)
            add_cyl_between(bm, p_in, p_cw, 0.0072, 0.0072, 4, m_idx["ti_mesh"], uv_mesh, cap=False)
            add_cyl_between(bm, p_in, p_ccw, 0.0072, 0.0072, 4, m_idx["ti_mesh"], uv_mesh, cap=False)

    # 4. Outer woven titanium spring-mesh carcass ring (hollow torus band R = 0.4118 .. 0.4447, W = 0.380 m)
    n_circ = 32
    uv_layer = bm.loops.layers.uv.verify()
    prof = [
        (-w_half, r_carcass_in),
        (-w_half, r_carcass_out - 0.011),
        (-w_half + 0.031, r_carcass_out),
        (+w_half - 0.031, r_carcass_out),
        (+w_half, r_carcass_out - 0.011),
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

    carcass_faces = []
    for i in range(n_circ):
        j = (i + 1) % n_circ
        vi, vj = ring_vs[i], ring_vs[j]
        v_uv0 = i / n_circ
        v_uv1 = (i + 1) / n_circ
        for p in range(n_p):
            q = (p + 1) % n_p
            f = bm.faces.new([vi[p], vi[q], vj[q], vj[p]])
            f.material_index = m_idx["ti_mesh"]
            f.smooth = (p in (1, 2, 3))
            if p in (1, 2, 3):
                u_a = 0.52 + ((p - 1) / 3.0) * 0.46
                u_b = 0.52 + (p / 3.0) * 0.46
            else:
                u_a = 0.04 + (p / n_p) * 0.40
                u_b = 0.04 + ((p + 1) / n_p) * 0.40
            uvs = [(u_a, v_uv0), (u_b, v_uv0), (u_b, v_uv1), (u_a, v_uv1)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
            carcass_faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=carcass_faces)

    # 5. 24 Alternating Chevron Titanium Grouser Cleats cleanly flush into tire shoulder, reaching EXACT R = 0.460 m!
    #    (Cleats sit strictly at theta=k*pi/12 so k=12 is at theta=pi -> y=-0.460 -> world y=0.000 m!)
    n_grousers = 24
    for k in range(n_grousers):
        ang = k * (2.0 * math.pi / n_grousers)
        for half_s in (-1.0, 1.0):
            x_in = half_s * 0.013
            x_out = half_s * (w_half - 0.024)
            ang_in = ang
            ang_out = ang + 0.085
            r_in = r_outer_tread - 0.0088
            r_out = r_outer_tread - 0.0155
            p0 = (x_in, math.cos(ang_in) * r_in, math.sin(ang_in) * r_in)
            p1 = (x_out, math.cos(ang_out) * r_out, math.sin(ang_out) * r_out)
            add_cyl_between(bm, p0, p1, 0.0088, 0.0066, 4, m_idx["ti_mesh"], uv_tread, cap=True, smooth=False)

    return finalize_mesh_obj(name, bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 3. SINGLE-PIECE RIGID 1.15m OUTBOARD FLARED CLEVIS/FORK TRUSS ARM (NASA RASSOR / IPEx!)
# ---------------------------------------------------------------------------
def build_rigid_drum_arm(
    name: str,
    parent: bpy.types.Object,
    pivot_g: tuple[float, float, float],
    z_dir: float,
    neutral_pitch_deg: float,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    ONE-PIECE RIGID welded 7075-Al outboard flared clevis/fork truss arm (L = 1.150 m, ZERO drum clipping!):
      - Pivots strictly on ONE sealed harmonic shoulder drive at (0, 0.620, ±0.860).
      - Inboard straight truss boom (s = 0.000 -> 0.450 m, |x| = 0.755 m):
          * Runs strictly inboard of the 0.92 m wheels (|x| >= 0.880 m) with >= 95 mm lateral clearance!
          * Tied across left & right knees by a heavy machined torque cross-beam at s = 0.450 m
            (>= 204 mm radial clearance from the spinning 0.86 m OD drum sweep, >= 189 mm above chassis deck at -68 deg!).
      - Swept-forward flared outboard truss yoke (s = 0.450 -> 0.625 m, |x| = 0.755 -> 1.202 m):
          * Clears front wheels ahead of s = 0.46 m across all pitch angles (-68 .. +32 deg) AND reaches full
            outboard fork width (inner spar face |x| >= 1.178 m = +58 mm outside the 1.120 m drum endcap!)
            strictly BEFORE reaching the drum's swept envelope + 50 mm margin (s = 1.150 - 0.480 = 0.670 m)!
      - Straight parallel outboard fork truss (s = 0.625 -> 1.150 m, |x_center| = 1.202 m):
          * Inner face of all truss spars/posts/webs stays strictly >= 1.178 m (+58 mm outside drum endcaps,
            +50 mm outside endcap bolts!) all the way to the drum axle!
          * Terminates in machined outboard pillow-block / harmonic-drive bearing housings (|x| = 1.170 .. 1.255 m,
            +50 mm clear of drum endcaps, within 2.520 m vehicle width!) clamping cleanly onto the drum's
            protruding coaxial axle spindles!
    """
    bm = bmesh.new()
    L_arm = 1.150
    uv_al = (0.08, 0.45, 0.92, 0.95)
    uv_gun = (0.04, 0.04, 0.46, 0.46)
    uv_och_solid = (0.06, 0.03, 0.94, 0.21)      # Band C: 100% CLEAN solid weathered ochre (ZERO text bleed!)
    uv_och_haz = (0.81, 0.64, 0.97, 0.97)        # Band A right: crisp hazard chevrons!
    uv_och_stencil = (0.03, 0.63, 0.77, 0.97)    # Band A left: MERIDIAN // CON-EXC-01 arm stencil!

    # Key structural corner stations: (s, x_abs, half_height)
    #   3 monolithic continuous chord runs (ZERO coplanar Z-fighting at intermediate posts!):
    #     Run A — Inboard straight boom:   s = 0.000 -> 0.450  at |x| = 0.796 m (+16 mm clear of chassis, +54 mm clear of wheels!)
    #     Run B — Swept flared truss yoke: s = 0.450 -> 0.625  flaring |x| = 0.796 -> 1.206 m (clear of wheels & drum sweep!)
    #     Run C — Outboard parallel fork:  s = 0.625 -> 1.095  at |x| = 1.206 m (inner face |x|=1.185 m = +65 mm outside drum!)
    x_in_c = 0.796
    x_out_c = 1.206
    x_mid_c = 0.5 * (x_in_c + x_out_c)  # 1.001

    chord_runs = [
        ((0.000, x_in_c, 0.104), (0.450, x_in_c, 0.096), 0.040),
        ((0.450, x_in_c, 0.096), (0.625, x_out_c, 0.090), 0.042),
        ((0.625, x_out_c, 0.090), (1.095, x_out_c, 0.076), 0.042),
    ]
    truss_nodes = [
        (0.000, x_in_c, 0.104),   # 0: Shoulder harmonic pivot root
        (0.225, x_in_c, 0.100),   # 1: Inboard truss mid-post
        (0.450, x_in_c, 0.096),   # 2: Inner knee / torque crossbar junction
        (0.538, x_mid_c, 0.093),  # 3: Flared yoke mid-post
        (0.625, x_out_c, 0.090),  # 4: Outer elbow knuckle (full outboard BEFORE s=0.670 drum margin!)
        (0.785, x_out_c, 0.085),  # 5: Outboard fork bay 1 post
        (0.945, x_out_c, 0.080),  # 6: Outboard fork bay 2 post
        (1.095, x_out_c, 0.076),  # 7: Terminal pillow-block saddle transition
    ]

    for side in (-1.0, 1.0):
        # ------------------------------------------------------------------
        # 1. FORGED 7075-Al SHOULDER HARMONIC ROOT COLLAR (s = 0.000, x = side * 0.796)
        # ------------------------------------------------------------------
        x0 = side * x_in_c
        add_cyl_between(bm, (x0 - side * 0.026, 0.0, 0.0), (x0 + side * 0.026, 0.0, 0.0), 0.110, 0.110, 14, m_idx["al7075"], uv_al)
        add_cyl_between(bm, (x0 + side * 0.024, 0.0, 0.0), (x0 + side * 0.036, 0.0, 0.0), 0.078, 0.070, 12, m_idx["ochre"], uv_och_solid)
        for bi in range(6):
            ang = bi * math.tau / 6.0
            add_hex_bolt(
                bm,
                (x0 + side * 0.034, math.sin(ang) * 0.054, math.cos(ang) * 0.054),
                (side, 0.0, 0.0),
                0.008,
                0.007,
                m_idx["al7075"],
                uv_al,
            )

        # ------------------------------------------------------------------
        # 2A. MONOLITHIC CONTINUOUS BOX-SECTION CHORDS & OUTER OCHRE RAILS
        #     (3 unbroken runs -> ZERO coplanar Z-fighting & sleek low tri count!)
        # ------------------------------------------------------------------
        for run_i, (n_a, n_b, chord_w) in enumerate(chord_runs):
            s0, x0_a, h0 = n_a
            s1, x1_a, h1 = n_b
            xa, xb = side * x0_a, side * x1_a
            za, zb = z_dir * s0, z_dir * s1

            dx_seg = xb - xa
            dz_seg = zb - za
            seg_len = math.hypot(dx_seg, dz_seg)
            # Perpendicular in XZ pointing strictly AWAY from drum & chassis (+side, -z_dir)
            nx_out = side * (abs(dz_seg) / max(seg_len, 1e-6))
            nz_out = -z_dir * (abs(dx_seg) / max(seg_len, 1e-6))

            for y_sgn in (-1.0, 1.0):
                add_beam_between(
                    bm, (xa, y_sgn * h0, za), (xb, y_sgn * h1, zb),
                    chord_w, 0.036, m_idx["al7075"], uv_al, bevel=0.003, pad_end=0.008, smooth=False
                )
                # Continuous unbroken safety-ochre outer accent rail flush on outer flank (zero overlap!)
                off_o = chord_w * 0.5 + 0.0055
                trim_a = 0.018 if run_i > 0 else 0.025
                trim_b = 0.018 if run_i < 2 else 0.010
                ux = dx_seg / max(seg_len, 1e-6)
                uz = dz_seg / max(seg_len, 1e-6)
                p_ao = (xa + ux * trim_a + nx_out * off_o, y_sgn * (h0 + (h1 - h0) * (trim_a / seg_len)), za + uz * trim_a + nz_out * off_o)
                p_bo = (xb - ux * trim_b + nx_out * off_o, y_sgn * (h1 - (h1 - h0) * (trim_b / seg_len)), zb - uz * trim_b + nz_out * off_o)
                add_beam_between(
                    bm, p_ao, p_bo, 0.010, 0.022, m_idx["ochre"], uv_och_solid, bevel=0.0, pad_end=0.0, smooth=False
                )

        # ------------------------------------------------------------------
        # 2B. VERTICAL TRUSS POSTS & WARREN DIAGONAL WEBS
        # ------------------------------------------------------------------
        for k in range(len(truss_nodes) - 1):
            s0, x0_a, h0 = truss_nodes[k]
            s1, x1_a, h1 = truss_nodes[k + 1]
            xa, xb = side * x0_a, side * x1_a
            za, zb = z_dir * s0, z_dir * s1

            # Vertical post at intermediate & terminal stations (recessed cleanly inside chord width!)
            if k + 1 not in (2, 4):  # stations 2 & 4 have forged machined gusset knee/elbow blocks!
                add_beam_between(bm, (xb, -(h1 - 0.014), zb), (xb, +(h1 - 0.014), zb), 0.032, 0.030, m_idx["al7075"], uv_al, bevel=0.0)

            # Bold Open Warren-Truss Diagonal Web Strut across bay k -> k+1
            diag_up = (k % 2 == 0)
            if diag_up:
                add_beam_between(bm, (xa, -(h0 - 0.014), za), (xb, +(h1 - 0.014), zb), 0.024, 0.024, m_idx["gunmetal"], uv_gun, bevel=0.0)
            else:
                add_beam_between(bm, (xa, +(h0 - 0.014), za), (xb, -(h1 - 0.014), zb), 0.024, 0.024, m_idx["gunmetal"], uv_gun, bevel=0.0)

        # Forged Machined Gusset Blocks at the 2 critical structural bends:
        #  - Inner knee (s = 0.450, |x| = 0.796) tying inboard boom + torque beam + flared yoke
        #  - Outer elbow (s = 0.625, |x| = 1.206) tying flared yoke + straight outboard fork (inner face |x|=1.179 >= +59 mm!)
        add_box(bm, (side * x_in_c, 0.0, z_dir * 0.450), (0.064, 0.226, 0.068), m_idx["gunmetal"], uv_gun, bevel=0.005)
        add_box(bm, (side * x_out_c, 0.0, z_dir * 0.625), (0.054, 0.212, 0.062), m_idx["gunmetal"], uv_gun, bevel=0.005)
        # Machined aluminum outer corner bolt strap on the outer elbow knuckle
        add_box(bm, (side * (x_out_c + 0.031), 0.0, z_dir * 0.625), (0.009, 0.168, 0.044), m_idx["al7075"], uv_al, bevel=0.0)
        for by_e in (-0.060, +0.060):
            add_hex_bolt(bm, (side * (x_out_c + 0.035), by_e, z_dir * 0.625), (side, 0.0, 0.0), 0.008, 0.007, m_idx["gunmetal"], uv_gun)

        # Clean outer stencil fairing plate over inboard root bay (s = 0.13 .. 0.41, strictly inboard of wheel!)
        xf = side * (x_in_c + 0.022)
        z_a, z_b = z_dir * 0.13, z_dir * 0.41
        if side > 0:
            p_bl, p_br, p_tr, p_tl = (xf, -0.062, z_b), (xf, -0.062, z_a), (xf, 0.062, z_a), (xf, 0.062, z_b)
        else:
            p_bl, p_br, p_tr, p_tl = (xf, -0.062, z_a), (xf, -0.062, z_b), (xf, 0.062, z_b), (xf, 0.062, z_a)
        if z_dir < 0:
            p_bl, p_br, p_tr, p_tl = p_br, p_bl, p_tl, p_tr
        add_stencil_quad(bm, p_bl, p_br, p_tr, p_tl, m_idx["ochre"], uv_och_stencil, expected_normal_g=(side, 0.0, 0.0))

        # ------------------------------------------------------------------
        # 3. MACHINED OUTBOARD PILLOW-BLOCK / HARMONIC-DRIVE BEARING HOUSING
        #    Centered on drum axle (x = ±1.215, y = 0.0, z = z_dir * 1.150).
        #    Inner face STRICTLY at |x| = 1.175 m (+55 mm outside 1.120 m drum endcap!)
        #    Outer face at |x| = 1.258 m (strictly within ±1.260 m vehicle width!)
        #    Clamps cleanly onto the protruding coaxial drum axle spindle!
        # ------------------------------------------------------------------
        z_d = z_dir * L_arm
        x_in = side * 1.175
        x_mid = side * 1.236
        x_cap = side * 1.252

        # Twin forged saddle struts tapering from terminal truss station (s=1.095) into bearing housing top/bottom lugs
        for y_sgn in (-1.0, 1.0):
            add_beam_between(
                bm,
                (side * x_out_c, y_sgn * 0.076, z_dir * 1.088),
                (side * x_out_c, y_sgn * 0.104, z_d),
                0.044,
                0.034,
                m_idx["al7075"],
                uv_al,
                bevel=0.0,
                pad_end=0.008,
            )
            # Split pillow-block clamping flange ears + vertical clamp bolts at top/bottom of housing
            add_box(bm, (side * 1.206, y_sgn * 0.126, z_d), (0.052, 0.030, 0.068), m_idx["gunmetal"], uv_gun, bevel=0.0)
            add_hex_bolt(bm, (side * 1.206, y_sgn * 0.141, z_d - z_dir * 0.017), (0.0, y_sgn, 0.0), 0.008, 0.009, m_idx["al7075"], uv_al)
            add_hex_bolt(bm, (side * 1.206, y_sgn * 0.141, z_d + z_dir * 0.017), (0.0, y_sgn, 0.0), 0.008, 0.009, m_idx["al7075"], uv_al)

        # Inner machined aluminum bearing-seal face collar (|x| = 1.175 -> 1.187 m, cleanly receiving axle spindle!)
        add_cyl_between(bm, (x_in, 0.0, z_d), (x_in + side * 0.012, 0.0, z_d), 0.112, 0.122, 16, m_idx["al7075"], uv_al)
        # Main dark gunmetal sealed harmonic-drive stator & pillow-block barrel (|x| = 1.186 -> 1.236 m)
        add_cyl_between(bm, (x_in + side * 0.011, 0.0, z_d), (x_mid, 0.0, z_d), 0.126, 0.124, 16, m_idx["gunmetal"], uv_gun)
        # Muted safety-ochre outer harmonic motor guard bezel (|x| = 1.228 -> 1.246 m)
        add_cyl_between(bm, (x_mid - side * 0.008, 0.0, z_d), (x_cap - side * 0.006, 0.0, z_d), 0.130, 0.115, 16, m_idx["ochre"], uv_och_solid)
        # Machined aluminum outboard bearing inspection cover + 8 perimeter hex lug bolts (outermost |x| = 1.258 m)
        add_cyl_between(bm, (x_cap - side * 0.008, 0.0, z_d), (x_cap, 0.0, z_d), 0.086, 0.080, 14, m_idx["al7075"], uv_al)
        for bi in range(8):
            ang = bi * math.tau / 8.0
            add_hex_bolt(
                bm,
                (x_cap - side * 0.002, math.sin(ang) * 0.062, z_d + math.cos(ang) * 0.062),
                (side, 0.0, 0.0),
                0.008,
                0.008,
                m_idx["al7075"],
                uv_al,
            )

        # Sleek forged quick-pin clevis boss seamlessly integrated on FRONT arm bearing pod ONLY (for LANCE mount!)
        if z_dir > 0.0:
            add_box(bm, (side * 1.208, 0.0, z_d + 0.128), (0.054, 0.072, 0.066), m_idx["gunmetal"], uv_gun, bevel=0.005)
            add_cyl_between(bm, (side * 1.175, 0.0, z_d + 0.142), (side * 1.242, 0.0, z_d + 0.142), 0.015, 0.015, 8, m_idx["ochre"], uv_och_solid)

    # ------------------------------------------------------------------
    # 4. HEAVY RIGID TRANSVERSE TORQUE CROSS-BEAM AT s = 0.450 m!
    #    Strictly inboard of drum sweep radius (radial clearance >= +204 mm from R_sweep=0.430!)
    #    Clears chassis top deck & nose by >= +189 mm across ALL pitch angles (-68 deg .. +32 deg)!
    # ------------------------------------------------------------------
    z_cb = z_dir * 0.450
    add_cyl_between(bm, (-x_in_c, 0.0, z_cb), (+x_in_c, 0.0, z_cb), 0.050, 0.050, 14, m_idx["gunmetal"], uv_gun)
    # Center hazard warning collar on torque tube
    add_cyl_between(bm, (-0.260, 0.0, z_cb), (+0.260, 0.0, z_cb), 0.055, 0.055, 14, m_idx["ochre"], uv_och_haz)
    # Machined clamping collars + corner tension knee-braces tying torque beam into flared yoke mid-posts (s <= 0.54 m!)
    for side in (-1.0, 1.0):
        add_cyl_between(bm, (side * 0.710, 0.0, z_cb), (side * 0.774, 0.0, z_cb), 0.066, 0.066, 12, m_idx["al7075"], uv_al)
        add_beam_between(
            bm,
            (side * 0.540, 0.0, z_cb),
            (side * x_mid_c, 0.0, z_dir * 0.538),
            0.034,
            0.034,
            m_idx["al7075"],
            uv_al,
            bevel=0.0,
            pad_end=0.008,
        )

    return finalize_mesh_obj(name, bm, mat_list, parent, pivot_g, geuler_yxz(neutral_pitch_deg, 0.0, 0.0))


# ---------------------------------------------------------------------------
# 4. QUICK-ATTACH CURVED TITANIUM LANCE LEVELING BLADE (2.40 m W x 0.55 m H)
# ---------------------------------------------------------------------------
def build_lance_leveling_blade(
    name: str,
    parent: bpy.types.Object,
    mat_list: list,
    m_idx: dict,
) -> bpy.types.Object:
    """
    Optional quick-attach NASA KSC LANCE-class curved titanium leveling/grading blade (2.40 m W x 0.55 m H):
      - Cleanly toggleable child under DrumArm_Front (show for Grading Mode, hide for Digging Mode!).
      - Concave curved 4 mm Ti-6Al-4V moldboard clearing Front Drum (r=0.430 @ z=1.15 -> max z=1.580)
        by +60 mm (blade heel at z_local = +1.640 m)!
      - Lower tungsten-carbide replaceable bolted cutting edge sits cleanly at y_world = +0.008 m in neutral pose!
      - Twin outboard quick-pin push-arms at x = ±1.180 m (100% OUTSIDE the 2.24 m drum!) latch directly
        onto the machined quick-pin clevis lugs on DrumArm_Front's outboard drum-drive pods!
    """
    bm = bmesh.new()
    W = 2.400
    hw = W * 0.5  # ±1.200 m
    uv_al = (0.06, 0.36, 0.94, 0.94)
    uv_al_blade = (0.06, 0.04, 0.94, 0.92)       # Full brushed titanium -> dusty lower third gradient!
    uv_carb = (0.54, 0.06, 0.96, 0.44)
    uv_och_lance = (0.03, 0.28, 0.97, 0.59)      # Band B: LANCE GRADING BLADE stencil!
    uv_och_solid = (0.06, 0.03, 0.94, 0.21)      # Band C: 100% CLEAN solid ochre!
    uv_gun = (0.04, 0.04, 0.46, 0.46)

    # Concave circular-arc curved blade profile in local (y, z) of DrumArm_Front (neutral pitch +9.2 deg):
    # Lifted +20 mm so bottom cutting edge at (y = -0.320, z = +1.740) sits cleanly at y_world = +0.008 m (ZERO ground clip!)
    n_arc = 10
    prof_front = []
    prof_back = []
    thick = 0.016
    for k in range(n_arc + 1):
        t = k / float(n_arc)  # 0 = bottom cutting edge, 1 = top roll lip
        yl = -0.320 + 0.545 * t
        bulge = math.sin(t * math.pi)
        zl = 1.745 - 0.100 * bulge - 0.010 * t
        prof_front.append((yl, zl))
        prof_back.append((yl, zl - thick))

    ring_f_l = [(-hw, y, z) for (y, z) in prof_front]
    ring_f_r = [(+hw, y, z) for (y, z) in prof_front]
    ring_b_l = [(-hw, y, z) for (y, z) in prof_back]
    ring_b_r = [(+hw, y, z) for (y, z) in prof_back]

    # Front concave dusty brushed titanium face (+Z outward) & rear structural face (-Z outward)
    add_quad_strip(bm, ring_f_l, ring_f_r, m_idx["al7075"], uv_al_blade, flip=True, smooth=True)
    add_quad_strip(bm, ring_b_l, ring_b_r, m_idx["gunmetal"], uv_gun, flip=False, smooth=True)
    # Top lip & bottom edge closures
    add_quad_uv(bm, [ring_b_l[-1], ring_f_l[-1], ring_f_r[-1], ring_b_r[-1]], [(0.1, 0.05), (0.9, 0.05), (0.9, 0.20), (0.1, 0.20)], m_idx["ochre"])
    add_quad_uv(bm, [ring_f_l[0], ring_b_l[0], ring_b_r[0], ring_f_r[0]], [(0.55, 0.08), (0.95, 0.08), (0.95, 0.42), (0.55, 0.42)], m_idx["ipex_drum"])

    # Bolted Replaceable Tungsten-Carbide Lower Cutting Edge Strip (sits cleanly at y_world >= +0.005 m!)
    add_box(bm, (0.0, -0.292, 1.744), (W + 0.008, 0.068, 0.022), m_idx["ipex_drum"], uv_carb, bevel=0.004)
    for bi in range(11):
        bx = -1.08 + bi * (2.16 / 10.0)
        add_hex_bolt(bm, (bx, -0.288, 1.755), (0.0, 0.0, 1.0), 0.010, 0.009, m_idx["al7075"], uv_al)

    # Top safety-ochre header trim bar with crisp non-clipping LANCE GRADING BLADE stencil on front upper crest!
    add_box(bm, (0.0, 0.210, 1.716), (W, 0.092, 0.040), m_idx["ochre"], uv_och_solid, bevel=0.004)
    add_stencil_quad(
        bm,
        (-0.88, 0.168, 1.741),
        (+0.88, 0.168, 1.741),
        (+0.88, 0.252, 1.741),
        (-0.88, 0.252, 1.741),
        m_idx["ochre"],
        uv_och_lance,
        expected_normal_g=(0.0, 0.0, 1.0),
    )

    # Flared Side Spill End-Cheeks at x = ±1.200 m (curbs regolith flow cleanly!)
    for side in (-1.0, 1.0):
        add_box(bm, (side * hw, -0.050, 1.715), (0.020, 0.540, 0.165), m_idx["gunmetal"], uv_gun, bevel=0.005)
        add_box(bm, (side * (hw + 0.008), -0.285, 1.740), (0.016, 0.085, 0.155), m_idx["ochre"], uv_och_solid, bevel=0.004)

    # Heavy Horizontal Rear Structural Box Push-Beam + 5 Welded Vertical Stiffening Gussets (strictly >= +23 mm ahead of drum sweep!)
    add_box(bm, (0.0, -0.045, 1.630), (W + 0.02, 0.110, 0.054), m_idx["gunmetal"], uv_gun, bevel=0.006)
    for gx in (-1.02, -0.52, 0.0, +0.52, +1.02):
        add_box(bm, (gx, -0.050, 1.642), (0.028, 0.440, 0.070), m_idx["al7075"], uv_al, bevel=0.003)

    # Twin Outboard Quick-Pin Push-Arms at x = ±1.208 m (100% OUTSIDE the 2.24 m drum, centered on outboard bearing pod!)
    for side in (-1.0, 1.0):
        xp = side * 1.208
        add_cyl_between(bm, (xp, 0.00, 1.292), (xp, -0.035, 1.628), 0.028, 0.028, 8, m_idx["al7075"], uv_al)
        add_cyl_between(bm, (xp, -0.02, 1.292), (xp, -0.200, 1.648), 0.022, 0.022, 8, m_idx["gunmetal"], uv_gun)
        add_cyl_between(bm, (xp, +0.02, 1.292), (xp, +0.150, 1.662), 0.020, 0.020, 8, m_idx["gunmetal"], uv_gun)
        add_box(bm, (xp, 0.0, 1.296), (0.082, 0.100, 0.088), m_idx["ochre"], uv_och_solid, bevel=0.005)
        add_cyl_between(bm, (xp - 0.050, 0.0, 1.292), (xp + 0.050, 0.0, 1.292), 0.015, 0.015, 8, m_idx["al7075"], uv_al)

    return finalize_mesh_obj(name, bm, mat_list, parent, (0.0, 0.0, 0.0))


# ---------------------------------------------------------------------------
# 5. MAIN CON-EXC-01 ASSEMBLY BUILDER
# ---------------------------------------------------------------------------
def build_con_exc_01():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex_suite = build_pbr_texture_suite()
    mats = create_materials(tex_suite)

    mat_keys = ["gunmetal", "ochre", "z93", "kapton", "ipex_drum", "al7075", "ti_mesh", "beacon"]
    mat_list = [mats[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    # Shared UV boxes
    uv_gun_gen = (0.02, 0.02, 0.48, 0.48)      # BL: general riveted gunmetal
    uv_gun_side = (0.02, 0.52, 0.48, 0.98)     # TL: MERIDIAN // CON-EXC-01 side stencil
    uv_gun_dock = (0.52, 0.52, 0.98, 0.98)     # TR: 500V DC Dry-Mate charge dock placard
    uv_cfrp = (0.52, 0.27, 0.73, 0.48)         # BR-TL: 2x2 CFRP twill carbon fiber
    uv_optics = (0.77, 0.27, 0.98, 0.48)       # BR-TR: dark coated optical glass
    uv_copper = (0.52, 0.02, 0.73, 0.23)       # BR-BL: bare copper dry-mate pads
    uv_rubber = (0.77, 0.02, 0.98, 0.23)       # BR-BR: matte dark UHF/rubber trim
    uv_och_solid = (0.06, 0.03, 0.94, 0.21)    # Band C: 100% CLEAN solid weathered ochre!
    uv_och_haz = (0.81, 0.64, 0.97, 0.97)      # Band A right: crisp hazard chevrons!
    uv_z93_full = (0.02, 0.02, 0.98, 0.98)
    uv_z93_clean = (0.08, 0.08, 0.42, 0.30)
    uv_kapton = (0.02, 0.02, 0.98, 0.98)
    uv_al = (0.06, 0.40, 0.94, 0.95)

    # =========================================================================
    # ROOT NODE: CON_EXC_01_Root (Origin 0, 0, 0 — ground plane center!)
    # =========================================================================
    root = bpy.data.objects.new("CON_EXC_01_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.5
    bpy.context.collection.objects.link(root)

    # =========================================================================
    # 1. CENTRAL RAZOR-FLAT 0.42 m STRUCTURAL BATTERY SLAB (y = 0.36..0.78 m)
    #    Dimensions: L = 2.00 m (z in [-1.00, +1.00]), W = 1.54 m core (1.64 m over rails/shoulders)
    # =========================================================================
    bm_ch = bmesh.new()

    # Main armored structural Li-ion battery slab core (y = 0.472 .. 0.760 m -> exposes 95 mm gold Kapton MLI belly!)
    add_box(bm_ch, (0.0, 0.616, 0.0), (1.520, 0.288, 1.980), m_idx["gunmetal"], uv_gun_gen, bevel=0.022)
    # Upper chamfered deck bezel perimeter rails (reaching y = 0.774 m)
    add_box(bm_ch, (0.0, 0.756, 0.0), (1.460, 0.034, 1.920), m_idx["gunmetal"], uv_gun_gen, bevel=0.012)
    # Side horizontal rub-rails / recessed structural armor channels (out to x = ±0.786 m)
    for side in (-1.0, 1.0):
        add_box(bm_ch, (side * 0.768, 0.732, 0.0), (0.042, 0.038, 1.680), m_idx["gunmetal"], uv_gun_gen, bevel=0.007)
        add_box(bm_ch, (side * 0.768, 0.486, 0.0), (0.042, 0.034, 1.680), m_idx["gunmetal"], uv_gun_gen, bevel=0.007)
        # Clean muted safety-ochre upper side accent strip (ZERO text!)
        add_box(bm_ch, (side * 0.786, 0.736, 0.0), (0.012, 0.016, 1.380), m_idx["ochre"], uv_och_solid, bevel=0.003)

    # Crisp non-mirrored 4K vector stencil plates centered in the 100% UNOBSTRUCTED mid-chassis bay (z in [-0.34..+0.34])!
    # Port (+X) side: full clean MERIDIAN // CON-EXC-01 plate cleanly framed between the front & rear spring wheels!
    add_stencil_quad(
        bm_ch,
        (+0.764, 0.526, +0.34),
        (+0.764, 0.526, -0.34),
        (+0.764, 0.714, -0.34),
        (+0.764, 0.714, +0.34),
        m_idx["gunmetal"],
        uv_gun_side,
        expected_normal_g=(+1.0, 0.0, 0.0),
    )
    # Starboard (-X) side: MERIDIAN // CON-EXC-01 upper-mid + Flush 500V DC Dry-Mate Auto-Charge Dock right between wheels!
    add_stencil_quad(
        bm_ch,
        (-0.764, 0.598, -0.34),
        (-0.764, 0.598, +0.34),
        (-0.764, 0.714, +0.34),
        (-0.764, 0.714, -0.34),
        m_idx["gunmetal"],
        uv_gun_side,
        expected_normal_g=(-1.0, 0.0, 0.0),
    )
    # Flush Side 500V DC Dry-Mate Auto-Charge Dock on Starboard lower-mid flank (-X, z in [-0.22..+0.22], 100% unobstructed!)
    add_box(bm_ch, (-0.766, 0.542, 0.0), (0.038, 0.115, 0.420), m_idx["gunmetal"], uv_gun_gen, bevel=0.008)
    add_stencil_quad(
        bm_ch,
        (-0.788, 0.494, -0.195),
        (-0.788, 0.494, +0.195),
        (-0.788, 0.588, +0.195),
        (-0.788, 0.588, -0.195),
        m_idx["gunmetal"],
        uv_gun_dock,
        expected_normal_g=(-1.0, 0.0, 0.0),
    )
    # Recessed twin bare-copper/silver high-current 500V DC dry-mate contact busbars & alignment guide pins!
    for cz in (-0.085, +0.085):
        add_box(bm_ch, (-0.790, 0.540, cz), (0.014, 0.056, 0.044), m_idx["gunmetal"], uv_copper, bevel=0.003)
    for gy in (0.506, 0.574):
        add_cyl_between(bm_ch, (-0.782, gy, 0.0), (-0.806, gy, 0.0), 0.010, 0.006, 8, m_idx["al7075"], uv_al)

    # --- ZENITH MATTE-WHITE Z-93 THERMAL RADIATOR TOP DECK (y = 0.766 .. 0.784 m, +Y OUTWARD NORMAL!) ---
    add_box(bm_ch, (0.0, 0.774, 0.0), (1.380, 0.016, 1.800), m_idx["z93"], uv_z93_clean, bevel=0.006)
    # Dedicated top quad verified strictly pointing +Y UPWARD so matte-white Z-93 radiator gleams crisply in Mars sunlight!
    add_stencil_quad(
        bm_ch,
        (-0.680, 0.784, +0.890),
        (+0.680, 0.784, +0.890),
        (+0.680, 0.784, -0.890),
        (-0.680, 0.784, -0.890),
        m_idx["z93"],
        uv_z93_full,
        expected_normal_g=(0.0, +1.0, 0.0),
    )
    # Flush S-Band / UHF communications patch antenna tile on rear-starboard corner of top deck
    add_box(bm_ch, (-0.440, 0.788, -0.560), (0.220, 0.014, 0.220), m_idx["gunmetal"], uv_rubber, bevel=0.004)
    add_box(bm_ch, (-0.440, 0.795, -0.560), (0.165, 0.006, 0.165), m_idx["al7075"], uv_al, bevel=0.002)

    # 4× Muted safety-ochre corner aerospace tie-down / crane lifting eyes on top corners
    for sx in (-0.68, +0.68):
        for sz in (-0.90, +0.90):
            add_box(bm_ch, (sx, 0.778, sz), (0.055, 0.036, 0.070), m_idx["ochre"], uv_och_solid, bevel=0.005)
            add_cyl_between(bm_ch, (sx - 0.032, 0.784, sz), (sx + 0.032, 0.784, sz), 0.010, 0.010, 6, m_idx["al7075"], uv_al)

    # 2× Low-profile flush amber aerospace safety LED strobes (diagonally on front-starboard & rear-port corners!)
    for sx, sz in ((-0.62, +0.94), (+0.62, -0.94)):
        add_box(bm_ch, (sx, 0.786, sz), (0.054, 0.022, 0.054), m_idx["gunmetal"], uv_gun_gen, bevel=0.004)
        add_cyl_between(bm_ch, (sx, 0.794, sz), (sx, 0.816, sz), 0.020, 0.016, 10, m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))

    # --- PROMINENT SLOPED CRINKLED GOLD KAPTON MLI BELLY WRAP BEHIND PERFORATED ROCK-SKID GUARDS! ---
    # Tapered faceted Kapton MLI belly tub (y = 0.372..0.480 m, W = 1.46 m top -> 1.18 m bottom, L = 1.66 m -> 1.32 m)
    # Clearly gleams golden underneath the dark gunmetal battery slab from Side Profile, Front, Rear & 3/4 views!
    kap_top = [(-0.73, 0.476, -0.82), (+0.73, 0.476, -0.82), (+0.73, 0.476, +0.82), (-0.73, 0.476, +0.82), (-0.73, 0.476, -0.82)]
    kap_bot = [(-0.58, 0.376, -0.66), (+0.58, 0.376, -0.66), (+0.58, 0.376, +0.66), (-0.58, 0.376, +0.66), (-0.58, 0.376, -0.66)]
    add_quad_strip(bm_ch, kap_top, kap_bot, m_idx["kapton"], uv_kapton, flip=False, smooth=False)
    # Flat bottom Kapton MLI keel face (normal -Y downward)
    add_stencil_quad(bm_ch, (-0.58, 0.376, -0.66), (+0.58, 0.376, -0.66), (+0.58, 0.376, +0.66), (-0.58, 0.376, +0.66), m_idx["kapton"], uv_kapton, expected_normal_g=(0.0, -1.0, 0.0))

    # Sleek dark-gunmetal aluminum perforated rock-skid guard rails cradling the MLI belly at y = 0.360 m!
    for gx in (-0.54, 0.0, +0.54):
        add_box(bm_ch, (gx, 0.367, 0.0), (0.044, 0.015, 1.480), m_idx["gunmetal"], uv_gun_gen, bevel=0.004)
        for end_z in (-1.0, 1.0):
            add_cyl_between(
                bm_ch,
                (gx, 0.367, end_z * 0.72),
                (gx, 0.476, end_z * 0.94),
                0.016,
                0.016,
                6,
                m_idx["gunmetal"],
                uv_gun_gen,
            )
    # Slim transverse skid slats with wide open gaps showing crinkled gold Kapton MLI behind!
    for gz in (-0.56, -0.18, +0.18, +0.56):
        add_box(bm_ch, (0.0, 0.364, gz), (1.160, 0.010, 0.036), m_idx["gunmetal"], uv_gun_gen, bevel=0.003)

    # --- 4× FLUSH RECESSED CORNER GROUND-CLEARANCE HAZCAMS (z = ±0.995 m, x = ±0.56 m!) ---
    for z_end in (-1.0, 1.0):
        # Armored front/rear end bumper bar
        add_box(bm_ch, (0.0, 0.595, z_end * 0.995), (1.380, 0.240, 0.036), m_idx["gunmetal"], uv_gun_gen, bevel=0.010)
        # Subtle ochre bumper trim stripe
        add_box(bm_ch, (0.0, 0.708, z_end * 1.005), (0.740, 0.020, 0.016), m_idx["ochre"], uv_och_haz, bevel=0.003)
        for x_side in (-1.0, 1.0):
            cx = x_side * 0.540
            cz = z_end * 1.004
            # Machined dark camera recess pocket bezel
            add_box(bm_ch, (cx, 0.595, cz), (0.145, 0.105, 0.032), m_idx["gunmetal"], uv_rubber, bevel=0.006)
            # Machined aluminum lens barrel ring + coated dark optical glass lens!
            add_cyl_between(bm_ch, (cx, 0.595, cz), (cx, 0.595, cz + z_end * 0.022), 0.036, 0.034, 14, m_idx["al7075"], uv_al)
            add_cyl_between(bm_ch, (cx, 0.595, cz + z_end * 0.018), (cx, 0.595, cz + z_end * 0.025), 0.028, 0.026, 14, m_idx["gunmetal"], uv_optics)
            # Flanking miniature ground-illumination LED dots
            for dx_l in (-0.052, +0.052):
                add_cyl_between(bm_ch, (cx + dx_l, 0.595, cz), (cx + dx_l, 0.595, cz + z_end * 0.018), 0.008, 0.008, 8, m_idx["z93"], uv_z93_clean)

    # --- SEALED HARMONIC SHOULDER DRIVE HOUSINGS ON CHASSIS CORNERS (y = 0.620, z = ±0.860!) ---
    # Sits flush on chassis side cheeks (x = ±0.64..±0.778), feeding cleanly into rigid arm roots at x = ±0.796!
    for z_end in (-1.0, 1.0):
        for x_side in (-1.0, 1.0):
            add_cyl_between(
                bm_ch,
                (x_side * 0.640, 0.620, z_end * 0.860),
                (x_side * 0.778, 0.620, z_end * 0.860),
                0.114,
                0.104,
                16,
                m_idx["gunmetal"],
                uv_gun_gen,
            )
            # Machined reinforcement flange fillet tying shoulder pod to chassis slab
            add_box(bm_ch, (x_side * 0.720, 0.620, z_end * 0.860), (0.075, 0.245, 0.245), m_idx["gunmetal"], uv_gun_gen, bevel=0.016)

    # --- 4× FIXED LOWER TRANSVERSE WHEEL SUSPENSION AXLE BEAMS (y = 0.460, z = ±0.720!) ---
    # Emerge cleanly from lower chassis bulkhead (y=0.460, well below shoulder drive y=0.620!) out to steering turrets!
    for z_end in (-1.0, 1.0):
        for x_side in (-1.0, 1.0):
            # Twin rugged upper/lower machined 7075-Al wishbone/axle arms reaching x = ±0.855
            add_cyl_between(bm_ch, (x_side * 0.720, 0.495, z_end * 0.720), (x_side * 0.855, 0.495, z_end * 0.720), 0.036, 0.032, 10, m_idx["al7075"], uv_al)
            add_cyl_between(bm_ch, (x_side * 0.720, 0.425, z_end * 0.720), (x_side * 0.855, 0.425, z_end * 0.720), 0.032, 0.028, 10, m_idx["gunmetal"], uv_gun_gen)
            # Diagonal fore-aft brace back into chassis center tub
            add_cyl_between(bm_ch, (x_side * 0.735, 0.460, z_end * 0.500), (x_side * 0.850, 0.460, z_end * 0.710), 0.024, 0.022, 8, m_idx["gunmetal"], uv_gun_gen)
            # Vertical sealed steering harmonic actuator housing at x = ±0.855 (just inboard of wheel x=±0.880!)
            add_cyl_between(bm_ch, (x_side * 0.855, 0.395, z_end * 0.720), (x_side * 0.855, 0.565, z_end * 0.720), 0.056, 0.052, 12, m_idx["gunmetal"], uv_gun_gen)
            add_cyl_between(bm_ch, (x_side * 0.855, 0.562, z_end * 0.720), (x_side * 0.855, 0.595, z_end * 0.720), 0.048, 0.044, 12, m_idx["ochre"], uv_och_solid)

    chassis_obj = finalize_mesh_obj("StructuralBattery_Chassis", bm_ch, mat_list, root, (0.0, 0.0, 0.0))

    # =========================================================================
    # 2. 4× INDEPENDENT STEERED BOGIE KNUCKLES + TITANIUM SPRING-MESH WHEELS!
    #    Wheel centers: x = ±1.070 m, y = 0.460 m, z = ±0.720 m
    #    OD = 0.920 m (flush y = 0.000 m!), W = 0.380 m -> overall width 2.520 m!
    # =========================================================================
    wheel_specs = [
        ("FL", +1.0, +1.0),
        ("FR", -1.0, +1.0),
        ("RL", +1.0, -1.0),
        ("RR", -1.0, -1.0),
    ]
    for tag, sx, sz in wheel_specs:
        # Exact ground-flush wheel center (OD = 0.920 m -> R = 0.460 m, verified y_min = 0.000 m!)
        steer_pivot = (sx * 1.070, 0.4600, sz * 0.720)
        bm_st = bmesh.new()
        # Steered L-yoke spindle connecting inboard steering kingpin (local x = -sx*0.215) into wheel hub (0, 0, 0)!
        add_cyl_between(bm_st, (-sx * 0.215, 0.0, 0.0), (-sx * 0.140, 0.0, 0.0), 0.046, 0.046, 12, m_idx["al7075"], uv_al)
        add_box(bm_st, (-sx * 0.195, 0.0, 0.0), (0.060, 0.110, 0.105), m_idx["gunmetal"], uv_gun_gen, bevel=0.008)
        steer_obj = finalize_mesh_obj(f"WheelSteer_{tag}", bm_st, mat_list, chassis_obj, steer_pivot)
        build_ti_spring_wheel(f"SpringWheel_{tag}", steer_obj, (0.0, 0.0, 0.0), sx, mat_list, m_idx)

    # =========================================================================
    # 3. SYMMETRICAL FRONT & REAR ONE-PIECE RIGID ARMS + NASA KSC IPEx SPIRAL DRUMS!
    #    Pivots: (0.0, 0.620, ±0.860), L_arm = 1.150 m
    #    Neutral rest pitch: Front rot_x = +9.2 deg, Rear rot_x = -9.2 deg (drums hover +6 mm above ground!)
    #    High Pour (+68 deg up): Front rot_x = -68.0 deg -> Drum center y=1.686 m, pour slot y=1.39 m!
    #    Deep Dig (-32 deg down): Front rot_x = +32.0 deg -> Drum bottom y=-0.42 m!
    # =========================================================================
    neutral_pitch = 9.2
    arm_front = build_rigid_drum_arm("DrumArm_Front", chassis_obj, (0.0, 0.620, +0.860), +1.0, +neutral_pitch, mat_list, m_idx)
    build_ipex_spiral_drum("BucketDrum_Front", arm_front, (0.0, 0.0, +1.150), dir_sign=+1, mat_list=mat_list, m_idx=m_idx)
    # Toggleable Quick-Attach Curved Titanium LANCE Leveling Blade (2.40 m x 0.55 m) under DrumArm_Front!
    build_lance_leveling_blade("LANCE_LevelingBlade", arm_front, mat_list, m_idx)

    arm_rear = build_rigid_drum_arm("DrumArm_Rear", chassis_obj, (0.0, 0.620, -0.860), -1.0, -neutral_pitch, mat_list, m_idx)
    build_ipex_spiral_drum("BucketDrum_Rear", arm_rear, (0.0, 0.0, -1.150), dir_sign=-1, mat_list=mat_list, m_idx=m_idx)

    # =========================================================================
    # 4. COLLAPSIBLE CARBON-FIBER STEREO NAVCAM / LIDAR SENSOR STALK (Top y = 1.850 m!)
    #    Pivot at (+0.54, 0.78, +0.26) on port-mid edge of top deck!
    # =========================================================================
    bm_stlk = bmesh.new()
    # Machined folding base clevis pedestal & spring lock latch
    add_box(bm_stlk, (0.0, 0.032, 0.0), (0.125, 0.068, 0.125), m_idx["gunmetal"], uv_gun_gen, bevel=0.008)
    add_box(bm_stlk, (0.0, 0.088, 0.0), (0.086, 0.072, 0.095), m_idx["al7075"], uv_al, bevel=0.008)
    add_cyl_between(bm_stlk, (-0.058, 0.088, 0.0), (+0.058, 0.088, 0.0), 0.018, 0.018, 10, m_idx["ochre"], uv_och_solid)
    # Slender 46 mm OD woven dark carbon-fiber (CFRP) mast tube (y_local = 0.09 .. 0.92 m -> world 0.87..1.70 m)
    add_cyl_between(bm_stlk, (0.0, 0.090, 0.0), (0.0, 0.915, 0.0), 0.024, 0.022, 12, m_idx["gunmetal"], uv_cfrp)
    # 2 Machined aluminum stiffening clamp collars + thin data/power umbilical cable clipped down mast rear
    for cy in (0.36, 0.68):
        add_cyl_between(bm_stlk, (0.0, cy - 0.022, 0.0), (0.0, cy + 0.022, 0.0), 0.030, 0.030, 12, m_idx["al7075"], uv_al)
    add_cyl_between(bm_stlk, (0.0, 0.095, -0.028), (0.0, 0.895, -0.026), 0.006, 0.006, 6, m_idx["gunmetal"], uv_rubber)
    # Top pan/yaw actuator turret collar at y_local = 0.915 (world 1.695 m)
    add_cyl_between(bm_stlk, (0.0, 0.895, 0.0), (0.0, 0.942, 0.0), 0.038, 0.034, 12, m_idx["gunmetal"], uv_gun_gen)

    stalk_obj = finalize_mesh_obj("SensorStalk_Pivot", bm_stlk, mat_list, chassis_obj, (+0.540, 0.780, +0.260))

    # NavCam_Head_Yaw (at local y = 0.960 -> world y = 1.740 m!)
    bm_nav = bmesh.new()
    # Compact chamfered matte-white Z-93 aerospace stereo camera housing (0.24 W x 0.090 H x 0.115 D)
    add_box(bm_nav, (0.0, 0.005, 0.005), (0.242, 0.088, 0.112), m_idx["z93"], uv_z93_clean, bevel=0.012)
    # Dark gunmetal front optical visor faceplate
    add_box(bm_nav, (0.0, 0.005, 0.056), (0.214, 0.064, 0.016), m_idx["gunmetal"], uv_rubber, bevel=0.004)
    # Twin stereo NavCam optical lenses + machined aluminum lens hoods!
    for lx in (-0.068, +0.068):
        add_cyl_between(bm_nav, (lx, 0.005, 0.058), (lx, 0.005, 0.080), 0.026, 0.024, 14, m_idx["al7075"], uv_al)
        add_cyl_between(bm_nav, (lx, 0.005, 0.075), (lx, 0.005, 0.083), 0.020, 0.018, 14, m_idx["gunmetal"], uv_optics)
    # Subtle safety-ochre side accent stripes + tiny center telemetry LED
    for sx in (-0.122, +0.122):
        add_box(bm_nav, (sx, 0.005, 0.005), (0.008, 0.052, 0.072), m_idx["ochre"], uv_och_solid, bevel=0.002)
    # Rear heatsink cooling fin ribs
    for ri in range(4):
        add_box(bm_nav, (-0.06 + ri * 0.04, 0.005, -0.055), (0.010, 0.064, 0.016), m_idx["al7075"], uv_al)

    finalize_mesh_obj("NavCam_Head_Yaw", bm_nav, mat_list, stalk_obj, (0.0, 0.960, 0.0))

    # LiDAR_Puck (at local y = 1.042 -> world y = 1.822 m, top strictly at y = 1.850 m!)
    bm_lid = bmesh.new()
    # Base riser collar joining NavCam top (local y = 1.004) to LiDAR puck
    add_cyl_between(bm_lid, (0.0, -0.042, 0.0), (0.0, -0.018, 0.0), 0.042, 0.044, 14, m_idx["al7075"], uv_al)
    # 360-deg dark solid-state optical window ring (OD = 0.094 m)
    add_cyl_between(bm_lid, (0.0, -0.018, 0.0), (0.0, +0.016, 0.0), 0.047, 0.047, 18, m_idx["gunmetal"], uv_optics)
    # Machined matte-white Z-93 thermal top cap (top exact y = 1.042 + 0.028 = 1.070 -> world y = 1.850 m!)
    add_cyl_between(bm_lid, (0.0, +0.016, 0.0), (0.0, +0.028, 0.0), 0.048, 0.042, 18, m_idx["z93"], uv_z93_clean)
    finalize_mesh_obj("LiDAR_Puck", bm_lid, mat_list, stalk_obj, (0.0, 1.042, 0.0))

    # =========================================================================
    # MATHEMATICAL DRUM-SWEPT-CYLINDER CLEARANCE AUDIT (ZERO INTERSECTION!)
    #   Swept drum cylinder in arm-local coords: |X| <= 1.120 m, r_axis <= 0.430 m
    #   (centered at y=0, z=±1.150 m). Signed distance to cylinder must be >= +0.035 m!
    # =========================================================================
    drum_half_w = 1.120
    r_sweep = 0.430
    clearance_report = {}
    for arm_name, z_sgn in (("DrumArm_Front", +1.0), ("DrumArm_Rear", -1.0)):
        arm_obj = bpy.data.objects[arm_name]
        min_clear_cyl = 1e9
        min_lat_in_sweep = 1e9
        min_rad_in_width = 1e9
        worst_v = None
        for v in arm_obj.data.vertices:
            # Blender local (bx, by, bz) -> Godot local (gx, gy, gz) = (bx, bz, -by)
            gx, gy, gz = v.co.x, v.co.z, -v.co.y
            ax = abs(gx)
            r_ax = math.hypot(gy, gz - z_sgn * 1.150)
            dx_out = max(0.0, ax - drum_half_w)
            dr_out = max(0.0, r_ax - r_sweep)
            if dx_out > 0.0 or dr_out > 0.0:
                d_cyl = math.hypot(dx_out, dr_out)
            else:
                d_cyl = -min(drum_half_w - ax, r_sweep - r_ax)
            if d_cyl < min_clear_cyl:
                min_clear_cyl = d_cyl
                worst_v = (round(gx, 4), round(gy, 4), round(gz, 4))
            if r_ax <= (r_sweep + 0.050):
                min_lat_in_sweep = min(min_lat_in_sweep, ax - drum_half_w)
            if ax <= (drum_half_w + 0.040):
                min_rad_in_width = min(min_rad_in_width, r_ax - r_sweep)
        clearance_report[arm_name] = {
            "min_3d_clearance_to_drum_cylinder_mm": round(min_clear_cyl * 1000.0, 2),
            "min_lateral_outside_endcap_within_Rsweep_plus50mm_mm": round(min_lat_in_sweep * 1000.0, 2),
            "min_radial_outside_Rsweep_inboard_of_endcap_mm": round(min_rad_in_width * 1000.0, 2),
            "closest_arm_vertex_godot": worst_v,
        }
        print(
            f"[CLEARANCE] {arm_name}: 3D_min={min_clear_cyl*1000:.2f} mm, "
            f"lateral_at_drum={min_lat_in_sweep*1000:.2f} mm, radial_inboard={min_rad_in_width*1000:.2f} mm, "
            f"closest_v={worst_v}"
        )
        assert min_clear_cyl >= 0.035, f"FAIL {arm_name}: clearance {min_clear_cyl*1000:.2f} mm < 35 mm!"
        assert min_lat_in_sweep >= 0.045, f"FAIL {arm_name}: lateral clearance {min_lat_in_sweep*1000:.2f} mm < 45 mm!"
        assert min_rad_in_width >= 0.060, f"FAIL {arm_name}: inboard radial clearance {min_rad_in_width*1000:.2f} mm < 60 mm!"

    # =========================================================================
    # VERIFY METRICS, BOUNDS, TRIANGLE COUNT, MATERIALS & EXPORT GLB!
    # =========================================================================
    bpy.context.view_layer.update()
    total_tris = 0
    per_obj_tris = {}
    used_mats = set()
    g_min_all = [1e9, 1e9, 1e9]
    g_max_all = [-1e9, -1e9, -1e9]
    g_min_nolance = [1e9, 1e9, 1e9]
    g_max_nolance = [-1e9, -1e9, -1e9]

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        nt = len(mesh.loop_triangles)
        total_tris += nt
        per_obj_tris[obj.name] = nt
        for m in mesh.materials:
            if m:
                used_mats.add(m.name)
        mw = obj.matrix_world
        for v in mesh.vertices:
            wp = mw @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            g_min_all[0] = min(g_min_all[0], gx)
            g_min_all[1] = min(g_min_all[1], gy)
            g_min_all[2] = min(g_min_all[2], gz)
            g_max_all[0] = max(g_max_all[0], gx)
            g_max_all[1] = max(g_max_all[1], gy)
            g_max_all[2] = max(g_max_all[2], gz)
            if obj.name != "LANCE_LevelingBlade":
                g_min_nolance[0] = min(g_min_nolance[0], gx)
                g_min_nolance[1] = min(g_min_nolance[1], gy)
                g_min_nolance[2] = min(g_min_nolance[2], gz)
                g_max_nolance[0] = max(g_max_nolance[0], gx)
                g_max_nolance[1] = max(g_max_nolance[1], gy)
                g_max_nolance[2] = max(g_max_nolance[2], gz)

    # World centers of drums in neutral pose
    df_w = bpy.data.objects["BucketDrum_Front"].matrix_world.translation
    dr_w = bpy.data.objects["BucketDrum_Rear"].matrix_world.translation

    manifest = {
        "asset": "CON-EXC-01",
        "drum_architecture": "NASA KSC IPEx 6-Slice 30-deg Phase-Staggered Dual-Spiral Volute Hollow Drums (2.24 m W x 0.86 m OD)",
        "total_tris": total_tris,
        "tris_budget": 35000,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "per_object_tris": per_obj_tris,
        "bounds_excavator_only_godot": {
            "min": [round(x, 4) for x in g_min_nolance],
            "max": [round(x, 4) for x in g_max_nolance],
            "size": [round(g_max_nolance[i] - g_min_nolance[i], 4) for i in range(3)],
        },
        "bounds_with_lance_blade_godot": {
            "min": [round(x, 4) for x in g_min_all],
            "max": [round(x, 4) for x in g_max_all],
            "size": [round(g_max_all[i] - g_min_all[i], 4) for i in range(3)],
        },
        "neutral_drum_centers_godot": {
            "BucketDrum_Front": [round(df_w.x, 4), round(df_w.z, 4), round(-df_w.y, 4)],
            "BucketDrum_Rear": [round(dr_w.x, 4), round(dr_w.z, 4), round(-dr_w.y, 4)],
        },
        "godot_pose_specs": {
            "neutral_dig_ready": {
                "DrumArm_Front_rot_x_deg": +9.2,
                "DrumArm_Rear_rot_x_deg": -9.2,
                "LANCE_LevelingBlade_visible": False,
            },
            "grading_mode_lance": {
                "DrumArm_Front_rot_x_deg": +9.2,
                "DrumArm_Rear_rot_x_deg": -9.2,
                "LANCE_LevelingBlade_visible": True,
            },
            "deep_trench_dig_minus32deg": {
                "DrumArm_Front_rot_x_deg": +32.0,
                "DrumArm_Rear_rot_x_deg": -32.0,
                "expected_drum_bottom_y": -0.419,
            },
            "high_pour_plus68deg": {
                "DrumArm_Front_rot_x_deg": -68.0,
                "DrumArm_Rear_rot_x_deg": -9.2,
                "expected_front_drum_center_y": +1.686,
                "expected_pour_slot_y": +1.39,
                "clears_con_haul_01_rim_1_34m": True,
            },
            "counter_rotation_dig_spin": {
                "BucketDrum_Front_rot_x_sign": "+1 (bottom moves -Z rearward)",
                "BucketDrum_Rear_rot_x_sign": "-1 (bottom moves +Z forward)",
            },
        },
    }

    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 76)
    print(f"[CON-EXC-01] TOTAL TRIS      : {total_tris:,} (budget <= 35,000)")
    print(f"[CON-EXC-01] MATERIALS       : {len(used_mats)} (budget <= 10): {sorted(used_mats)}")
    print(f"[CON-EXC-01] BOUNDS (NO BLADE): min={manifest['bounds_excavator_only_godot']['min']} max={manifest['bounds_excavator_only_godot']['max']} size={manifest['bounds_excavator_only_godot']['size']}")
    print(f"[CON-EXC-01] BOUNDS (+LANCE) : min={manifest['bounds_with_lance_blade_godot']['min']} max={manifest['bounds_with_lance_blade_godot']['max']} size={manifest['bounds_with_lance_blade_godot']['size']}")
    print(f"[CON-EXC-01] DRUM CENTERS    : Front={manifest['neutral_drum_centers_godot']['BucketDrum_Front']} Rear={manifest['neutral_drum_centers_godot']['BucketDrum_Rear']}")
    print("[CON-EXC-01] PER-OBJECT TRIS:")
    for k, v in sorted(per_obj_tris.items()):
        print(f"    {k:28s}: {v:,}")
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
    print(f"[CON-EXC-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_con_exc_01()
