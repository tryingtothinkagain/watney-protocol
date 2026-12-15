"""
CON-ROOF-01 — NASA Langley LSMS Folding Articulated Truss Crane
Stage 3 High-Craft Blender 5.3.1 Procedural Modeler & 4K PBR Exporter (100% Pure Gemini Neon).

Produces:
  - con_roof_01.glb (self-contained GLB, <= 35,000 tris, 8 materials, packed 4K/2K PBR + crisp vector stencils)
  - pivot_manifest.json (exact Deployed & Stowed pivot poses for Godot 4.8 GDScript animation)

Coordinate system (strictly verified for Godot 4.8 Forward+ via glTF export_yup=True):
  - Origin (0, 0, 0) flush on ground (y_min = 0.000 m), +Z forward toward Hab, +Y up, +X right.
  - Default exported rest pose = Mode B (Deployed Hoist Mode):
      * 4.20 x 4.20 m outrigger stance w/ articulated sand-pads (y=0.000) & helical ground augers
      * 4x NASA Glenn open-weave titanium spring-mesh tow wheels (outer width 2.70 m, y=0.000)
      * Waist slew pivot LSMS_Waist_Yaw at (0.00, 0.72, 0.00)
      * Low ground-level ISRU_BallastTray_Low at local (0.00, -0.07, -2.60) -> world y=0.65 m, z=-2.60 m,
        visibly packed with sculpted dusty Arcadia basalt cobbles & woven off-white regolith ballast bags!
      * Dual base-mounted brushless winches under white Z-93 thermal covers + anodized EVA manual hand-crank
      * Open triangular CFRP-tube + 7075-Al clevis space-truss articulated boom (4.80 m shoulder + forearm)
        reaching Z = 9.00 m, apex Y = 8.40 m, max hook Y = 7.60 m, suspending 4.40 m twin-lug spreader bar!
  - Clean articulated hierarchy folds seamlessly into Mode A (Stowed Transit Mode: 4.60 x 2.70 x 1.44 m)
    with ZERO clipping!
"""

import json
import math
import os
import subprocess
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
BASE_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\vehicles_stage3\con_roof_01"
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_GLB = os.path.join(BASE_DIR, "con_roof_01.glb")
MANIFEST_JSON = os.path.join(BASE_DIR, "pivot_manifest.json")
STENCIL_PS1 = os.path.join(BASE_DIR, "generate_stencils.ps1")

REPO_TERRAIN_PBR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\game\assets\terrain\pbr"
PBR_CACHE_DIR = os.path.join(os.environ.get("TEMP", r"C:\Temp"), "wp_pbr_cache")

os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X right, +Y up, +Z forward toward Hab]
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
# FAST NUMPY PBR TEXTURE GENERATOR (4K/2K + CC0 REAL MAPS + VECTOR STENCILS)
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
        # Fast bilinear resize in NumPy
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
        "stencil_bag_1k.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)


def build_pbr_texture_suite() -> dict:
    """Generates and packs all 7 PBR texture suites (Albedo, ORM, OpenGL Normal) into Blender images."""
    _ensure_stencils()
    mats = {}
    mars_dust = np.array([0.52, 0.29, 0.19], dtype=np.float32)

    # -----------------------------------------------------------------------
    # 1. Mat_Sled_Gunmetal_4K (4096 x 4096)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Sled_Gunmetal_4K (4096x4096)...")
    sz = 4096
    # Generate 1024 macro noise + upsample fast for clean brushed anodized aluminum grain
    n_macro = _fbm_2d(1024, 1024, 8, 4, seed=101)
    n_macro = np.repeat(np.repeat(n_macro, 4, axis=0), 4, axis=1)
    # Directional brushed streaks
    streak = _tile_noise_2d(1024, 256, 256, 16, seed=102)
    streak = np.repeat(np.repeat(streak, 4, axis=0), 16, axis=1)
    grain = (n_macro * 0.65 + streak * 0.35 - 0.5) * 0.08

    base_col = np.array([0.275, 0.30, 0.335], dtype=np.float32)[None, None, :] + grain[:, :, None]
    # Add subtle dry Mars dust along bottom edge of Band 1 (sled rail skirt V in 0.81..0.86) and Band 3 bottom
    v_grid = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    tl_dust = np.clip((0.865 - v_grid) / 0.055, 0.0, 1.0) * (v_grid >= 0.812).astype(np.float32)
    bl_dust = np.clip((0.14 - v_grid) / 0.14, 0.0, 1.0) * (v_grid < 0.50).astype(np.float32)
    dust_w = np.clip((tl_dust * 0.42 + bl_dust * 0.34) * (0.45 + n_macro * 0.9), 0.0, 0.58)

    st_g = _load_img_rgba(os.path.join(TEX_DIR, "stencil_gunmetal_4k.png"), sz, sz)
    ht_g = _load_img_rgba(os.path.join(TEX_DIR, "height_gunmetal_4k.png"), sz, sz)
    alb_g = _alpha_over(base_col, st_g) if st_g is not None else base_col
    # Dust slightly over paint edges (keeps text crisp!)
    paint_a = st_g[:, :, 3] if st_g is not None else np.zeros((sz, sz), dtype=np.float32)
    dust_final = dust_w * (1.0 - paint_a * 0.55)
    alb_g = alb_g * (1.0 - dust_final[:, :, None]) + mars_dust[None, None, :] * dust_final[:, :, None]

    h_g = (ht_g[:, :, 0] if ht_g is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + grain * 0.45
    nrm_g = _height_to_normal_gl(h_g, strength=3.2)

    ao_g = np.clip(0.92 + (h_g - 0.5) * 0.35 - dust_final * 0.15, 0.55, 1.0)
    rgh_g = np.clip(0.47 + grain * 1.4 + paint_a * 0.14 + dust_final * 0.44, 0.28, 0.95)
    met_g = np.clip(0.64 - paint_a * 0.52 - dust_final * 0.60, 0.02, 0.85)
    orm_g = np.stack((ao_g, rgh_g, met_g), axis=-1)

    mats["gunmetal"] = (
        _save_rgba_png(alb_g, os.path.join(TEX_DIR, "pbr_gunmetal_alb.png"), "sRGB"),
        _save_rgba_png(orm_g, os.path.join(TEX_DIR, "pbr_gunmetal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_g, os.path.join(TEX_DIR, "pbr_gunmetal_nrm.png"), "Non-Color"),
    )
    del alb_g, orm_g, nrm_g, st_g, ht_g, n_macro, streak

    # -----------------------------------------------------------------------
    # 2. Mat_SafetyOchre_4K (2048 x 2048 — weathered muted Meridian #BD7D26)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_SafetyOchre_2K...")
    sz = 2048
    n_o = _fbm_2d(512, 512, 8, 4, seed=201)
    n_o = np.repeat(np.repeat(n_o, 4, axis=0), 4, axis=1)
    base_o = np.array([0.74, 0.49, 0.15], dtype=np.float32)[None, None, :] + (n_o[:, :, None] - 0.5) * 0.09
    st_o = _load_img_rgba(os.path.join(TEX_DIR, "stencil_ochre_2k.png"), sz, sz)
    ht_o = _load_img_rgba(os.path.join(TEX_DIR, "height_ochre_2k.png"), sz, sz)
    alb_o = _alpha_over(base_o, st_o) if st_o is not None else base_o

    # Subtle bare-metal edge chipping + lower outrigger dust (strictly on Zone 1 tip V >= 0.72, keeping Zone 3 solid clean!)
    u_g = np.linspace(0.0, 1.0, sz, dtype=np.float32)[None, :]
    v_g = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    chip = ((n_o > 0.79) & ((v_g > 0.96) | ((v_g > 0.71) & (v_g < 0.74)))).astype(np.float32) * 0.72
    dust_o = np.clip((u_g - 0.72) / 0.28, 0.0, 1.0) * (v_g >= 0.72).astype(np.float32) * (0.35 + n_o * 0.6) * 0.46
    alb_o = alb_o * (1.0 - chip[:, :, None]) + np.array([0.62, 0.65, 0.68], dtype=np.float32) * chip[:, :, None]
    alb_o = alb_o * (1.0 - dust_o[:, :, None]) + mars_dust * dust_o[:, :, None]

    h_o = (ht_o[:, :, 0] if ht_o is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_o - 0.5) * 0.06 - chip * 0.06
    nrm_o = _height_to_normal_gl(h_o, strength=2.6)
    ao_o = np.clip(0.94 + (h_o - 0.5) * 0.30, 0.60, 1.0)
    rgh_o = np.clip(0.52 + (n_o - 0.5) * 0.14 - chip * 0.20 + dust_o * 0.40, 0.25, 0.95)
    met_o = np.clip(0.14 + chip * 0.62 - dust_o * 0.14, 0.0, 0.85)
    orm_o = np.stack((ao_o, rgh_o, met_o), axis=-1)

    mats["ochre"] = (
        _save_rgba_png(alb_o, os.path.join(TEX_DIR, "pbr_ochre_alb.png"), "sRGB"),
        _save_rgba_png(orm_o, os.path.join(TEX_DIR, "pbr_ochre_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_o, os.path.join(TEX_DIR, "pbr_ochre_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 3. Mat_CFRP_Lattice_2K (1024 x 1024 — fine 2x2 diagonal twill carbon fiber)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_CFRP_Lattice...")
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    cell = 8
    cx = (xx // cell) % 4
    cy = (yy // cell) % 4
    twill = (((cx + cy) % 4) < 2).astype(np.float32)
    fx = (xx % cell) / float(cell)
    fy = (yy % cell) / float(cell)
    dome_x = np.sin(fx * math.pi)
    dome_y = np.sin(fy * math.pi)
    weave_h = twill * (0.5 + 0.5 * dome_x) + (1.0 - twill) * (0.5 + 0.5 * dome_y)
    n_cf = _fbm_2d(sz, sz, 12, 3, seed=301)

    alb_cf = np.array([0.13, 0.14, 0.16], dtype=np.float32)[None, None, :] + (weave_h[:, :, None] - 0.5) * 0.055
    # Very subtle dusty trace on CFRP
    dust_cf = np.clip((n_cf - 0.62) * 0.55, 0.0, 0.18)
    alb_cf = alb_cf * (1.0 - dust_cf[:, :, None]) + mars_dust * dust_cf[:, :, None]
    nrm_cf = _height_to_normal_gl(weave_h * 0.5 + n_cf * 0.08, strength=1.8)
    ao_cf = np.clip(0.84 + weave_h * 0.16, 0.70, 1.0)
    rgh_cf = np.clip(0.42 + (1.0 - twill) * 0.08 + dust_cf * 0.45, 0.30, 0.90)
    met_cf = np.full((sz, sz), 0.12, dtype=np.float32) * (1.0 - dust_cf)
    orm_cf = np.stack((ao_cf, rgh_cf, met_cf), axis=-1)

    mats["cfrp"] = (
        _save_rgba_png(alb_cf, os.path.join(TEX_DIR, "pbr_cfrp_alb.png"), "sRGB"),
        _save_rgba_png(orm_cf, os.path.join(TEX_DIR, "pbr_cfrp_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_cf, os.path.join(TEX_DIR, "pbr_cfrp_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 4. Mat_Al7075_Hardware_2K (1024 x 1024 — bead-blasted machined 7075-T6 Al)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Al7075_Hardware...")
    sz = 1024
    n_al = _fbm_2d(sz, sz, 16, 4, seed=401)
    mill = _tile_noise_2d(sz, sz, 256, 8, seed=402)
    alb_al = np.array([0.64, 0.66, 0.69], dtype=np.float32)[None, None, :] + (n_al[:, :, None] - 0.5) * 0.08 + (mill[:, :, None] - 0.5) * 0.035
    # Bottom UV band (V < 0.25) = Arcadia dusty aluminum for sand-pads & lower clevises!
    v_al = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    dust_al = np.clip((0.26 - v_al) / 0.22, 0.0, 1.0) * (0.45 + n_al * 0.75) * 0.62
    alb_al = alb_al * (1.0 - dust_al[:, :, None]) + mars_dust * dust_al[:, :, None]
    nrm_al = _height_to_normal_gl(n_al * 0.3 + mill * 0.25, strength=1.5)
    ao_al = np.clip(0.92 + (n_al - 0.5) * 0.14, 0.75, 1.0)
    rgh_al = np.clip(0.36 + (n_al - 0.5) * 0.10 + dust_al * 0.52, 0.24, 0.94)
    met_al = np.clip(0.80 - dust_al * 0.74, 0.04, 0.88)
    orm_al = np.stack((ao_al, rgh_al, met_al), axis=-1)

    mats["al7075"] = (
        _save_rgba_png(alb_al, os.path.join(TEX_DIR, "pbr_al7075_alb.png"), "sRGB"),
        _save_rgba_png(orm_al, os.path.join(TEX_DIR, "pbr_al7075_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_al, os.path.join(TEX_DIR, "pbr_al7075_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 5. Mat_White_Z93_Thermal_2K (2048 x 2048 — NASA Z-93 white winch shrouds)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_White_Z93_Thermal_2K...")
    sz = 2048
    n_z = _fbm_2d(512, 512, 10, 4, seed=501)
    n_z = np.repeat(np.repeat(n_z, 4, axis=0), 4, axis=1)
    base_z = np.array([0.87, 0.86, 0.83], dtype=np.float32)[None, None, :] + (n_z[:, :, None] - 0.5) * 0.04
    st_z = _load_img_rgba(os.path.join(TEX_DIR, "stencil_z93_2k.png"), sz, sz)
    ht_z = _load_img_rgba(os.path.join(TEX_DIR, "height_z93_2k.png"), sz, sz)
    alb_z = _alpha_over(base_z, st_z) if st_z is not None else base_z
    # Light Mars dust near bottom seam of each half
    v_z = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    dust_z = (np.clip((0.08 - v_z) / 0.08, 0.0, 1.0) + np.clip((0.58 - v_z) / 0.08, 0.0, 1.0) * (v_z >= 0.5).astype(np.float32)) * 0.24 * (0.5 + n_z)
    alb_z = alb_z * (1.0 - dust_z[:, :, None]) + mars_dust * dust_z[:, :, None]
    h_z = (ht_z[:, :, 0] if ht_z is not None else np.full((sz, sz), 0.5, dtype=np.float32)) + (n_z - 0.5) * 0.04
    nrm_z = _height_to_normal_gl(h_z, strength=2.4)
    ao_z = np.clip(0.95 + (h_z - 0.5) * 0.30, 0.65, 1.0)
    rgh_z = np.clip(0.76 + (n_z - 0.5) * 0.08 + dust_z * 0.18, 0.55, 0.96)
    met_z = np.full((sz, sz), 0.02, dtype=np.float32)
    orm_z = np.stack((ao_z, rgh_z, met_z), axis=-1)

    mats["z93"] = (
        _save_rgba_png(alb_z, os.path.join(TEX_DIR, "pbr_z93_alb.png"), "sRGB"),
        _save_rgba_png(orm_z, os.path.join(TEX_DIR, "pbr_z93_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_z, os.path.join(TEX_DIR, "pbr_z93_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 6. Mat_Ti_Mesh_Cables_2K (1024 x 1024 — 3 UV bands:
    #      V 0.00..0.36: Clean braided stainless cable / inner Ti hub
    #      V 0.36..0.72: Dusty Arcadia Ti spring-mesh wheel crown & ground auger
    #      V 0.72..1.00: Pleated dark-grey PTFE dust bellows)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Ti_Mesh_Cables...")
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    u = xx / float(sz)
    v = yy / float(sz)
    n_ti = _fbm_2d(sz, sz, 14, 4, seed=601)

    # Helical wire braid pattern
    braid = 0.5 + 0.5 * np.sin((u * 42.0 + v * 28.0) * math.tau)
    braid2 = 0.5 + 0.5 * np.sin((u * 42.0 - v * 28.0) * math.tau)
    wire_h = braid * 0.65 + braid2 * 0.35
    # Pleated accordion bellows pattern (V in 0.72..1.00)
    pleat_h = 0.5 + 0.5 * np.sin(v * 90.0 * math.tau)

    m_cable = (v < 0.36).astype(np.float32)
    m_dusty = ((v >= 0.36) & (v < 0.72)).astype(np.float32)
    m_ptfe = (v >= 0.72).astype(np.float32)

    col_cable = np.array([0.46, 0.49, 0.53], dtype=np.float32)[None, None, :] * (0.78 + 0.36 * wire_h[:, :, None])
    dust_band = np.clip(0.48 + n_ti * 0.48 - wire_h * 0.25, 0.15, 0.85)
    col_dusty = col_cable * (1.0 - dust_band[:, :, None]) + mars_dust * dust_band[:, :, None]
    col_ptfe = np.array([0.22, 0.23, 0.25], dtype=np.float32)[None, None, :] * (0.82 + 0.28 * pleat_h[:, :, None])

    alb_ti = col_cable * m_cable[:, :, None] + col_dusty * m_dusty[:, :, None] + col_ptfe * m_ptfe[:, :, None]
    h_ti = wire_h * (m_cable + m_dusty) + pleat_h * m_ptfe
    nrm_ti = _height_to_normal_gl(h_ti, strength=3.4)
    ao_ti = np.clip(0.74 + h_ti * 0.26, 0.55, 1.0)
    rgh_ti = (0.38 * m_cable) + ((0.42 + dust_band * 0.48) * m_dusty) + (0.78 * m_ptfe)
    met_ti = (0.84 * m_cable) + ((0.76 * (1.0 - dust_band * 0.85)) * m_dusty) + (0.04 * m_ptfe)
    orm_ti = np.stack((ao_ti, rgh_ti, met_ti), axis=-1)

    mats["ti_cable"] = (
        _save_rgba_png(alb_ti, os.path.join(TEX_DIR, "pbr_ti_cable_alb.png"), "sRGB"),
        _save_rgba_png(orm_ti, os.path.join(TEX_DIR, "pbr_ti_cable_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_ti, os.path.join(TEX_DIR, "pbr_ti_cable_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 7. Mat_ISRU_Basalt_Bags_2K (2048 x 1024 split U:
    #      U 0.0..0.5: Real CC0 Scanned Martian Basalt Rock + Arcadia dust
    #      U 0.5..1.0: Real CC0 AmbientCG Fabric030 Woven Off-White Ballast Bag + Stencil + Mars dust)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_ISRU_Basalt_Bags (CC0 Scanned Basalt + CC0 Fabric030)...")
    half = 1024
    # Left half: Basalt rock from game/assets/terrain/pbr
    b_alb = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_albedo.jpg"), half, half)
    b_nrm = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_normal.png"), half, half)
    b_rah = _load_img_rgba(os.path.join(REPO_TERRAIN_PBR, "basalt_rock_rough_ao_height.png"), half, half)
    n_rock = _fbm_2d(half, half, 10, 4, seed=701)
    if b_alb is not None:
        r_alb = b_alb[:, :, :3] * 0.85
        r_nrm = b_nrm[:, :, :3] if b_nrm is not None else _height_to_normal_gl(n_rock, 2.5)
        r_rgh = b_rah[:, :, 0] if b_rah is not None else np.full((half, half), 0.90, dtype=np.float32)
        r_ao = b_rah[:, :, 1] if b_rah is not None else np.full((half, half), 0.85, dtype=np.float32)
    else:
        r_alb = np.array([0.30, 0.25, 0.22], dtype=np.float32)[None, None, :] + (n_rock[:, :, None] - 0.5) * 0.14
        r_nrm = _height_to_normal_gl(n_rock, 2.8)
        r_rgh = np.full((half, half), 0.92, dtype=np.float32)
        r_ao = np.clip(0.75 + n_rock * 0.25, 0.55, 1.0)
    # Authentic Arcadia iron-oxide dust settled into rock cavities & upper faces
    rock_dust = np.clip(0.32 + (1.0 - r_ao) * 0.55 + (n_rock - 0.5) * 0.30, 0.15, 0.68)
    r_alb = r_alb * (1.0 - rock_dust[:, :, None]) + mars_dust * rock_dust[:, :, None]
    r_orm = np.stack((r_ao, np.clip(r_rgh * 0.95 + 0.05, 0.72, 0.98), np.full((half, half), 0.03, dtype=np.float32)), axis=-1)

    # Right half: Woven canvas ballast bags from AmbientCG Fabric030 CC0
    fab_dir = os.path.join(PBR_CACHE_DIR, "Fabric030")
    f_alb = _load_img_rgba(os.path.join(fab_dir, "Fabric030_1K-JPG_Color.jpg"), half, half)
    f_nrm = _load_img_rgba(os.path.join(fab_dir, "Fabric030_1K-JPG_NormalGL.jpg"), half, half)
    f_rgh = _load_img_rgba(os.path.join(fab_dir, "Fabric030_1K-JPG_Roughness.jpg"), half, half)
    f_ao = _load_img_rgba(os.path.join(fab_dir, "Fabric030_1K-JPG_AmbientOcclusion.jpg"), half, half)
    n_bag = _fbm_2d(half, half, 8, 4, seed=702)
    if f_alb is not None:
        # Neutralize & shift to woven off-white Kevlar/polypropylene ISRU sack tone
        lum = np.mean(f_alb[:, :, :3], axis=-1, keepdims=True)
        bag_alb = (0.35 + 0.65 * lum) * np.array([0.82, 0.78, 0.71], dtype=np.float32)[None, None, :]
        bag_nrm = f_nrm[:, :, :3] if f_nrm is not None else _height_to_normal_gl(n_bag, 1.8)
        bag_rgh = np.clip(f_rgh[:, :, 0] * 0.5 + 0.45, 0.72, 0.96) if f_rgh is not None else np.full((half, half), 0.88, dtype=np.float32)
        bag_ao = f_ao[:, :, 0] if f_ao is not None else np.full((half, half), 0.90, dtype=np.float32)
    else:
        bag_alb = np.array([0.76, 0.72, 0.65], dtype=np.float32)[None, None, :] + (n_bag[:, :, None] - 0.5) * 0.08
        bag_nrm = _height_to_normal_gl(n_bag, 1.8)
        bag_rgh = np.full((half, half), 0.88, dtype=np.float32)
        bag_ao = np.full((half, half), 0.90, dtype=np.float32)

    st_b = _load_img_rgba(os.path.join(TEX_DIR, "stencil_bag_1k.png"), half, half)
    if st_b is not None:
        bag_alb = _alpha_over(bag_alb, st_b)
    # Heavy Mars basalt dust around bottom half of bags
    v_b = np.linspace(0.0, 1.0, half, dtype=np.float32)[:, None]
    bag_dust = np.clip((0.46 - v_b) / 0.46, 0.0, 1.0) * (0.40 + n_bag * 0.75) * 0.68 + 0.10 * n_bag
    bag_alb = bag_alb * (1.0 - bag_dust[:, :, None]) + mars_dust * bag_dust[:, :, None]
    bag_orm = np.stack((bag_ao, np.clip(bag_rgh + bag_dust * 0.12, 0.75, 0.98), np.zeros((half, half), dtype=np.float32)), axis=-1)

    combo_alb = np.concatenate((r_alb, bag_alb), axis=1)
    combo_orm = np.concatenate((r_orm, bag_orm), axis=1)
    combo_nrm = np.concatenate((r_nrm, bag_nrm), axis=1)
    mats["ballast"] = (
        _save_rgba_png(combo_alb, os.path.join(TEX_DIR, "pbr_ballast_alb.png"), "sRGB"),
        _save_rgba_png(combo_orm, os.path.join(TEX_DIR, "pbr_ballast_orm.png"), "Non-Color"),
        _save_rgba_png(combo_nrm, os.path.join(TEX_DIR, "pbr_ballast_nrm.png"), "Non-Color"),
    )

    # -----------------------------------------------------------------------
    # 8. Mat_Ti_SpringWheel_2K (2048 x 2048 — EXACT Standardized CON-HAUL-01 Wheel Recipe!)
    #    Left half (U 0..0.5): Woven helical titanium spring-mesh wire pattern + dust trapped in weave
    #    Right half (U 0.5..1.0): Outer tire tread & grouser chevrons (polished Ti crests + heavy Mars dust!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Ti_SpringWheel_2K (2048x2048 — Standardized CON-HAUL-01 Fleet Wheel)...")
    sz = 2048
    mars_dust_wh = np.array([0.49, 0.27, 0.17], dtype=np.float32)
    n_w = _fbm_2d(512, 512, 10, 4, seed=311)
    n_w = np.repeat(np.repeat(n_w, 4, axis=0), 4, axis=1)
    yy_w, xx_w = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    diag1 = np.abs(np.sin((xx_w * 42.0 + yy_w * 42.0) * math.pi))
    diag2 = np.abs(np.sin((xx_w * 42.0 - yy_w * 42.0) * math.pi))
    wire_hw = np.maximum(np.power(diag1, 0.45), np.power(diag2, 0.45))

    u_r = (xx_w - 0.5) * 2.0
    chev = np.sin((yy_w * 28.0 + np.abs(u_r - 0.5) * 6.0) * 2.0 * math.pi)
    tread_hw = np.clip(0.5 + 0.5 * chev, 0.0, 1.0)
    tread_hw = np.clip(tread_hw * 0.72 + wire_hw * 0.28, 0.0, 1.0)

    is_right = (xx_w >= 0.5).astype(np.float32)
    h_w = np.clip(wire_hw * (1.0 - is_right) + tread_hw * is_right + (n_w - 0.5) * 0.14, 0.0, 1.0)

    ti_wire = np.array([0.38, 0.40, 0.44], dtype=np.float32)[None, None, :]
    ti_bright = np.array([0.62, 0.64, 0.67], dtype=np.float32)[None, None, :]
    dust_w = np.clip((1.0 - h_w) * 0.86 + 0.32 * is_right + (n_w - 0.5) * 0.24, 0.18, 0.92)
    crest_wear = np.clip((h_w - 0.76) * 3.4, 0.0, 1.0)
    alb_w = ti_wire * (1.0 - crest_wear[:, :, None]) + ti_bright * crest_wear[:, :, None]
    alb_w = alb_w * (1.0 - dust_w[:, :, None]) + mars_dust_wh[None, None, :] * dust_w[:, :, None]

    nrm_w = _height_to_normal_gl(h_w, strength=3.6)
    ao_w = np.clip(0.42 + h_w * 0.58, 0.38, 1.0)
    rgh_w = np.clip(0.46 + dust_w * 0.50 - crest_wear * 0.08, 0.38, 0.96)
    met_w = np.clip(0.76 * (1.0 - dust_w * 0.92) + crest_wear * 0.12, 0.03, 0.84)
    orm_w = np.stack((ao_w, rgh_w, met_w), axis=-1)

    mats["spring_wheel"] = (
        _save_rgba_png(alb_w, os.path.join(TEX_DIR, "pbr_spring_wheel_alb.png"), "sRGB"),
        _save_rgba_png(orm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_w, os.path.join(TEX_DIR, "pbr_spring_wheel_nrm.png"), "Non-Color"),
    )
    del alb_w, orm_w, nrm_w, n_w, yy_w, xx_w

    return mats


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> dict:
    """Creates exactly 9 glTF-clean PBR materials (<= 10 budget)."""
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
        "gunmetal": make_pbr("Mat_Sled_Gunmetal_4K", "gunmetal", normal_str=0.85),
        "ochre": make_pbr("Mat_SafetyOchre_4K", "ochre", normal_str=0.80),
        "cfrp": make_pbr("Mat_CFRP_Lattice_2K", "cfrp", normal_str=0.65),
        "al7075": make_pbr("Mat_Al7075_Hardware_2K", "al7075", normal_str=0.55),
        "z93": make_pbr("Mat_White_Z93_Thermal_2K", "z93", normal_str=0.75),
        "ti_cable": make_pbr("Mat_Ti_Mesh_Cables_2K", "ti_cable", normal_str=0.95),
        "ballast": make_pbr("Mat_ISRU_Basalt_Bags_2K", "ballast", normal_str=0.95),
        "spring_wheel": make_pbr("Mat_Ti_SpringWheel_2K", "spring_wheel", normal_str=1.15),
    }

    # 8th material: Subtle amber aerospace aviation warning strobe (ZERO neon glow!)
    m_bcn = bpy.data.materials.new(name="Mat_Beacon_Amber")
    m_bcn.use_nodes = True
    bsdf = m_bcn.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.58, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.06, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.6
    mats["beacon"] = m_bcn

    return mats


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE AEROSPACE PRIMITIVES WITH EXPLICIT CLEAN UVs
# ---------------------------------------------------------------------------
def _set_uv_rect(bm: bmesh.types.BMesh, faces, uv_box: tuple[float, float, float, float]):
    """Assigns clean box-projected UVs mapped strictly into (u0, v0, u1, v1)."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    du, dv = u1 - u0, v1 - v0
    if not faces:
        return
    # Compute local bounds of this primitive
    xs, ys, zs = [], [], []
    for f in faces:
        for v in f.verts:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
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
                lu = (co.y - miny) / ry
                lv = (co.z - minz) / rz
            elif ay >= ax and ay >= az:
                lu = (co.x - minx) / rx
                lv = (co.z - minz) / rz
            else:
                lu = (co.x - minx) / rx
                lv = (co.y - miny) / ry
            loop[uv_layer].uv = (u0 + lu * du, v0 + lv * dv)


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_box: tuple[float, float, float, float] = (0.52, 0.02, 0.98, 0.48),
    bevel: float = 0.0,
    rot_m: Matrix | None = None,
):
    """Adds an optionally beveled aerospace structural box in Godot coordinates."""
    mat = Matrix.Translation(gvec(*center_g))
    if rot_m is not None:
        mat = mat @ rot_m
    scale_m = Matrix.Diagonal((size_g[0], size_g[2], size_g[1], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ scale_m)
    verts = ret["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    if bevel > 0.0:
        edges = list({e for f in faces for e in f.edges})
        b_ret = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        b_faces = list(set(faces) | set(b_ret.get("faces", [])))
        faces = [f for f in b_faces if f.is_valid]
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
    """Adds a crisp planar decal/plate quad with exact non-mirrored UV corners (BL, BR, TR, TL)."""
    uv_layer = bm.loops.layers.uv.verify()
    v0 = bm.verts.new(gvec(*p_bl))
    v1 = bm.verts.new(gvec(*p_br))
    v2 = bm.verts.new(gvec(*p_tr))
    v3 = bm.verts.new(gvec(*p_tl))
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = mat_idx
    f.smooth = False
    u0, v_0, u1, v_1 = uv_box
    uvs = [(u0, v_0), (u1, v_0), (u1, v_1), (u0, v_1)]
    for loop, uv in zip(f.loops, uvs):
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
    uv_box: tuple[float, float, float, float] = (0.02, 0.02, 0.98, 0.98),
    cap: bool = True,
    smooth: bool = True,
):
    """Adds a cylinder/tube strictly connecting two Godot 3D points with clean cylindrical UVs."""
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
    verts = ret["verts"]
    vset = set(verts)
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
            loop[uv_layer].uv = (u0 + ang * du, v0 + np.clip(t, 0.0, 1.0) * dv)
    return faces


def add_hex_bolt(
    bm: bmesh.types.BMesh,
    pos_g: tuple[float, float, float],
    axis_g: tuple[float, float, float],
    radius: float,
    height: float,
    mat_idx: int,
):
    ax = Vector(axis_g).normalized()
    p1 = (pos_g[0] + ax.x * height, pos_g[1] + ax.y * height, pos_g[2] + ax.z * height)
    add_cyl_between(bm, pos_g, p1, radius, radius, 6, mat_idx, (0.05, 0.55, 0.45, 0.95), cap=True, smooth=False)


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
    loc_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_e: Euler | None = None,
) -> bpy.types.Object:
    # Only recalc normals on closed-shell faces so explicitly wound decal quads are never flipped!
    closed_faces = [f for f in bm.faces if all(len(e.link_faces) >= 2 for e in f.edges)]
    if closed_faces:
        bmesh.ops.recalc_face_normals(bm, faces=closed_faces)
    # Triangulate cleanly so glTF 2.0 exports exact MikkTSpace tangents for crisp Forward+ normals!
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
# 1. STANDARDIZED MERIDIAN FLEET NASA GLENN TITANIUM SPRING-MESH WHEEL
#    Exact CON-HAUL-01 closed-tread chevron-grouser wheel design scaled accurately
#    to CON-ROOF-01's 0.700 m OD x 0.280 m W (bottom strictly flush at y = 0.000 m!)
# ---------------------------------------------------------------------------
def build_ti_spring_wheel(
    name: str,
    parent: bpy.types.Object,
    loc_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
    side_sign: float = 1.0,
):
    bm = bmesh.new()
    # Exact scale factors from CON-HAUL-01 (0.840 m OD x 0.340 m W) -> CON-ROOF-01 (0.700 m OD x 0.280 m W)
    s_r = 0.700 / 0.840   # 0.833333 radial scale -> r_outer_tread = 0.3500 m EXACT!
    s_w = 0.280 / 0.340   # 0.823529 axial scale  -> w_half        = 0.1400 m EXACT!

    uv_al = (0.05, 0.45, 0.95, 0.95)       # Bead-blasted brushed bare 7075-Al/Ti hub & bead rings
    uv_gun = (0.52, 0.02, 0.98, 0.48)      # Dark gunmetal recessed hub motor flange
    uv_mesh = (0.02, 0.02, 0.48, 0.98)     # Woven titanium spring-mesh (Mat_Ti_SpringWheel_2K left half)
    uv_tread = (0.52, 0.02, 0.98, 0.98)    # Dust-caked chevron tire tread (Mat_Ti_SpringWheel_2K right half)

    r_outer_tread = 0.3500                 # EXACT 0.700 m OD -> centered at y=0.350 touches y=0.000 m!
    r_carcass_out = 0.406 * s_r            # 0.3383 m
    r_carcass_in  = 0.376 * s_r            # 0.3133 m
    r_hub_rim     = 0.205 * s_r            # 0.1708 m
    w_half        = 0.1400                 # EXACT 0.280 m width!

    # 1. Central machined aluminum/titanium wheel hub drum + bolted outboard hubcap
    add_cyl_between(bm, (-0.135 * s_w, 0.0, 0.0), (+0.135 * s_w, 0.0, 0.0), 0.185 * s_r, 0.185 * s_r, 20, m_idx["al7075"], uv_al)
    # Recessed dark hub motor flange ring, center cap & 8 hex lug bolts on outboard face
    ob_x = side_sign * (0.138 * s_w)
    add_cyl_between(bm, (side_sign * (0.115 * s_w), 0.0, 0.0), (side_sign * (0.152 * s_w), 0.0, 0.0), 0.125 * s_r, 0.105 * s_r, 18, m_idx["gunmetal"], uv_gun)
    add_cyl_between(bm, (side_sign * (0.148 * s_w), 0.0, 0.0), (side_sign * (0.166 * s_w), 0.0, 0.0), 0.068 * s_r, 0.056 * s_r, 14, m_idx["al7075"], uv_al)
    for k in range(8):
        ang = k * (math.tau / 8.0)
        by = math.cos(ang) * (0.148 * s_r)
        bz = math.sin(ang) * (0.148 * s_r)
        add_cyl_between(bm, (ob_x, by, bz), (ob_x + side_sign * 0.013, by, bz), 0.010, 0.010, 6, m_idx["al7075"], uv_al, smooth=False)

    # 2. Inner & Outer spring-retaining titanium bead rings on BOTH sidewalls
    n_seg = 18
    for sx in (-0.148 * s_w, +0.148 * s_w):
        for i in range(n_seg):
            a0 = i * math.tau / n_seg
            a1 = (i + 1) * math.tau / n_seg
            p0 = (sx, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p1 = (sx, math.cos(a1) * r_hub_rim, math.sin(a1) * r_hub_rim)
            add_cyl_between(bm, p0, p1, 0.011, 0.011, 4, m_idx["al7075"], uv_al, cap=False)
            q0 = (sx * 1.05, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            q1 = (sx * 1.05, math.cos(a1) * r_carcass_in, math.sin(a1) * r_carcass_in)
            add_cyl_between(bm, q0, q1, 0.0095, 0.0095, 4, m_idx["al7075"], uv_al, cap=False)

    # 3. 10 radial structural hub spokes + 16x2 open-weave helical titanium wire criss-cross lattice across BOTH sidewalls
    n_spokes = 10
    for k in range(n_spokes):
        a0 = k * math.tau / n_spokes
        a_out = a0 + 0.16
        for sx in (-0.115 * s_w, +0.115 * s_w):
            p_in = (sx, math.cos(a0) * (0.180 * s_r), math.sin(a0) * (0.180 * s_r))
            p_mid = (sx * 1.18, math.cos(a_out) * (0.295 * s_r), math.sin(a_out) * (0.295 * s_r))
            p_rim = (sx * 1.24, math.cos(a0) * r_carcass_in, math.sin(a0) * r_carcass_in)
            add_cyl_between(bm, p_in, p_mid, 0.009, 0.0085, 4, m_idx["spring_wheel"], uv_mesh, cap=False)
            add_cyl_between(bm, p_mid, p_rim, 0.0085, 0.0085, 4, m_idx["spring_wheel"], uv_mesh, cap=False)

    n_weave = 16
    for sx_w in (-0.154 * s_w, +0.154 * s_w):
        for k in range(n_weave):
            a0 = k * math.tau / n_weave
            a_cw = a0 + 0.44
            a_ccw = a0 - 0.44
            p_in = (sx_w * 0.93, math.cos(a0) * r_hub_rim, math.sin(a0) * r_hub_rim)
            p_cw = (sx_w, math.cos(a_cw) * r_carcass_in, math.sin(a_cw) * r_carcass_in)
            p_ccw = (sx_w, math.cos(a_ccw) * r_carcass_in, math.sin(a_ccw) * r_carcass_in)
            add_cyl_between(bm, p_in, p_cw, 0.0055, 0.0055, 4, m_idx["spring_wheel"], uv_mesh, cap=False)
            add_cyl_between(bm, p_in, p_ccw, 0.0055, 0.0055, 4, m_idx["spring_wheel"], uv_mesh, cap=False)

    # 4. Closed crowned hollow woven titanium spring-mesh carcass band (R = 0.3133 .. 0.3383, W = 0.280 m)
    n_circ = 28
    uv_layer = bm.loops.layers.uv.verify()
    prof = [
        (-w_half, r_carcass_in),
        (-w_half, r_carcass_out - 0.0085),
        (-w_half + 0.023, r_carcass_out),
        (+w_half - 0.023, r_carcass_out),
        (+w_half, r_carcass_out - 0.0085),
        (+w_half, r_carcass_in),
    ]
    n_p = len(prof)
    ring_vs = []
    for i in range(n_circ):
        ang = i * math.tau / n_circ
        ca, sa = math.cos(ang), math.sin(ang)
        rv = []
        for px, pr in prof:
            rv.append(bm.verts.new(gvec(px, ca * pr, sa * pr)))
        ring_vs.append(rv)

    for i in range(n_circ):
        j = (i + 1) % n_circ
        vi, vj = ring_vs[i], ring_vs[j]
        v_uv0 = i / float(n_circ)
        v_uv1 = (i + 1) / float(n_circ)
        for p in range(n_p):
            q = (p + 1) % n_p
            f = bm.faces.new([vi[p], vi[q], vj[q], vj[p]])
            f.material_index = m_idx["spring_wheel"]
            f.smooth = (p in (1, 2, 3))
            if p in (1, 2, 3):
                u_a = 0.52 + ((p - 1) / 3.0) * 0.46
                u_b = 0.52 + (p / 3.0) * 0.46
            else:
                u_a = 0.04 + (p / float(n_p)) * 0.40
                u_b = 0.04 + ((p + 1) / float(n_p)) * 0.40
            for lp, uv in zip(f.loops, [(u_a, v_uv0), (u_b, v_uv0), (u_b, v_uv1), (u_a, v_uv1)]):
                lp[uv_layer].uv = uv

    # 5. 24 Alternating Chevron Titanium Grouser Cleats flush-tucked into tire shoulder, crest at EXACT R = 0.3500 m!
    #    (k=12 sits at ang=pi -> y=-0.3500 -> centered at y=0.3500 touches y=0.0000 m EXACT!)
    n_grousers = 24
    for k in range(n_grousers):
        ang = k * (math.tau / n_grousers)
        for half_s in (-1.0, 1.0):
            x_in = half_s * 0.010
            x_out = half_s * (w_half - 0.018)
            ang_in = ang
            ang_out = ang + 0.085
            r_in = r_outer_tread - 0.0067
            r_out = r_outer_tread - 0.0117
            p0 = (x_in, math.cos(ang_in) * r_in, math.sin(ang_in) * r_in)
            p1 = (x_out, math.cos(ang_out) * r_out, math.sin(ang_out) * r_out)
            add_cyl_between(bm, p0, p1, 0.0067, 0.0050, 4, m_idx["spring_wheel"], uv_tread, cap=True, smooth=False)

    return finalize_mesh_obj(name, bm, mat_list, parent, loc_g)


# ---------------------------------------------------------------------------
# 2. TELESCOPING SAFETY-OCHRE X-OUTRIGGER + SAND-PAD + HELICAL GROUND AUGER
# ---------------------------------------------------------------------------
def build_outrigger(
    name: str,
    parent: bpy.types.Object,
    pivot_g: tuple[float, float, float],
    pad_target_g: tuple[float, float, float],
    mat_list: list,
    m_idx: dict,
):
    """
    Builds one articulated X-outrigger with:
      - Outrigger_XX: pivoted at sled corner, aims along its local +Z toward sand-pad!
      - Outrigger_XX_Inner: telescopes along local +Z!
      - Outrigger_XX_Pad: articulated circular sand-pad kept strictly horizontal at y=0.000 + helical ground auger!
    """
    dx = pad_target_g[0] - pivot_g[0]
    dy = (pad_target_g[1] + 0.11) - pivot_g[1]  # ankle clevis sits at y = 0.11 m above ground
    dz = pad_target_g[2] - pivot_g[2]
    horiz = math.hypot(dx, dz)
    total_len = math.hypot(horiz, dy)

    # Godot YXZ Euler so local +Z points along (dx, dy, dz):
    # yaw around Y: atan2(dx, dz); pitch around X: -atan2(dy, horiz) (negative pitch tilts UP, positive tilts DOWN!)
    yaw_deg = math.degrees(math.atan2(dx, dz))
    pitch_deg = -math.degrees(math.atan2(dy, horiz))

    # --- Outer safety-ochre housing (length 0.86 m along local +Z) ---
    bm_out = bmesh.new()
    # Heavy machined Al clevis yoke at pivot (z=0)
    add_box(bm_out, (0.0, 0.0, 0.04), (0.19, 0.17, 0.14), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.012)
    add_cyl_between(bm_out, (-0.12, 0.0, 0.0), (0.12, 0.0, 0.0), 0.028, 0.028, 10, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
    # Chamfered safety-ochre outer rectangular beam (z = 0.08 .. 0.88) using clean solid weathered ochre on top/bottom
    add_box(bm_out, (0.0, 0.0, 0.48), (0.155, 0.155, 0.80), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), bevel=0.014)
    # Crisp 3.6:1 aspect-matched stencil plates on BOTH side faces of the ochre outrigger beam (Zone 1)!
    add_stencil_quad(bm_out, (-0.079, -0.064, 0.12), (-0.079, -0.064, 0.86), (-0.079, 0.064, 0.86), (-0.079, 0.064, 0.12), m_idx["ochre"], (0.02, 0.735, 0.98, 0.985))
    add_stencil_quad(bm_out, (0.079, -0.064, 0.86), (0.079, -0.064, 0.12), (0.079, 0.064, 0.12), (0.079, 0.064, 0.86), m_idx["ochre"], (0.02, 0.735, 0.98, 0.985))
    # Machined aluminum end wiper collar at z = 0.88
    add_box(bm_out, (0.0, 0.0, 0.89), (0.178, 0.178, 0.06), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
    # Top-mounted sealed electromechanical ball-screw actuator + pleated grey PTFE dust bellows!
    add_cyl_between(bm_out, (0.0, 0.125, 0.08), (0.0, 0.125, 0.42), 0.044, 0.044, 10, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))
    add_cyl_between(bm_out, (0.0, 0.125, 0.42), (0.0, 0.125, 0.86), 0.036, 0.036, 10, m_idx["ti_cable"], (0.05, 0.74, 0.95, 0.98))
    add_box(bm_out, (0.0, 0.095, 0.12), (0.08, 0.07, 0.08), m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))

    outer_obj = finalize_mesh_obj(name, bm_out, mat_list, parent, pivot_g, geuler_yxz(pitch_deg, yaw_deg, 0.0))

    # --- Telescoping Inner Beam (extends from z = 0.84 out to total_len) ---
    inner_len = total_len - 0.35
    bm_in = bmesh.new()
    # Bead-blasted 7075-Al inner telescoping square-chamfered beam
    add_box(bm_in, (0.0, 0.0, -inner_len * 0.5), (0.115, 0.115, inner_len), m_idx["al7075"], (0.05, 0.35, 0.95, 0.95), bevel=0.010)
    # Actuator clevis rod connecting ball-screw to inner ankle bracket
    add_cyl_between(bm_in, (0.0, 0.11, -inner_len + 0.25), (0.0, 0.075, -0.02), 0.018, 0.018, 8, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
    # Heavy ankle clevis fork at local z = 0.0 (clean solid ochre Zone 3!)
    add_box(bm_in, (0.0, -0.01, -0.03), (0.14, 0.12, 0.12), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), bevel=0.010)
    add_cyl_between(bm_in, (-0.09, 0.0, 0.0), (0.09, 0.0, 0.0), 0.022, 0.022, 8, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))

    inner_obj = finalize_mesh_obj(name + "_Inner", bm_in, mat_list, outer_obj, (0.0, 0.0, total_len), geuler_yxz(0.0, 0.0, 0.0))

    # --- Articulated Wide Sand-Pad + Helical Regolith Ground Auger (counter-pitched so flat on ground y=0.000!) ---
    bm_pad = bmesh.new()
    # Ankle pivot is at y_local = 0.0 (world y = 0.11 m) -> pad bottom strictly at y_local = -0.110 m (world y = 0.000 m!)
    # Wide circular/12-gon ribbed aluminum sand-pad (OD = 0.48 m)
    add_cyl_between(bm_pad, (0.0, -0.110, 0.0), (0.0, -0.068, 0.0), 0.240, 0.215, 12, m_idx["al7075"], (0.05, 0.02, 0.95, 0.24))
    # Dusty steel grouser rim around pad bottom
    add_cyl_between(bm_pad, (0.0, -0.110, 0.0), (0.0, -0.092, 0.0), 0.246, 0.242, 12, m_idx["ti_cable"], (0.05, 0.40, 0.95, 0.68))
    # 4 Radial stiffening gussets on top of sand-pad
    for gi in range(4):
        ang = gi * math.pi * 0.5 + math.pi * 0.25
        rm = Matrix.Rotation(ang, 4, "Z")
        add_box(bm_pad, (math.cos(ang) * 0.11, -0.048, math.sin(ang) * 0.11), (0.14, 0.042, 0.026), m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45), rot_m=rm)
    # Spherical ball-joint collar & vertical auger drive chuck tube
    add_cyl_between(bm_pad, (0.0, -0.068, 0.0), (0.0, 0.065, 0.0), 0.072, 0.064, 10, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))

    # HELICAL REGOLITH GROUND AUGER passing straight through pad center!
    # Vertical steel shaft from y_local = -0.110 (flush ground contact!) up to +0.26 (EVA hex drive head!)
    add_cyl_between(bm_pad, (0.0, -0.110, 0.0), (0.0, 0.24, 0.0), 0.016, 0.024, 8, m_idx["ti_cable"], (0.05, 0.40, 0.95, 0.68))
    # True 3D spiral helical auger flight wrapping from y=-0.095 to y=+0.17 (visible above & inside chuck collar!)
    n_helix = 22
    turns = 3.0
    prev_p = None
    for hi in range(n_helix + 1):
        t = hi / float(n_helix)
        ang = t * turns * math.tau
        hy = -0.098 + t * 0.255
        hr = 0.048 if hy > -0.065 else 0.028 + (hy + 0.098) * 0.60
        cur_p = (math.cos(ang) * hr, hy, math.sin(ang) * hr)
        if prev_p is not None:
            add_cyl_between(bm_pad, prev_p, cur_p, 0.009, 0.009, 4, m_idx["ti_cable"], (0.05, 0.40, 0.95, 0.68), cap=False)
        prev_p = cur_p
    # OCHRE-ANODIZED EVA Hex Socket Drive Cap on top of auger (clean solid ochre Zone 3!)
    add_cyl_between(bm_pad, (0.0, 0.22, 0.0), (0.0, 0.275, 0.0), 0.036, 0.036, 6, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), smooth=False)

    pad_obj = finalize_mesh_obj(name + "_Pad", bm_pad, mat_list, inner_obj, (0.0, 0.0, 0.0), geuler_yxz(-pitch_deg, 0.0, 0.0))

    return {
        "outer": outer_obj,
        "inner": inner_obj,
        "pad": pad_obj,
        "deployed_yaw_deg": yaw_deg,
        "deployed_pitch_deg": pitch_deg,
        "deployed_len": total_len,
    }


# ---------------------------------------------------------------------------
# 3. OPEN TRIANGULAR CFRP / 7075-Al SPACE-TRUSS SEGMENT BUILDER
# ---------------------------------------------------------------------------
def build_triangular_truss_section(
    bm: bmesh.types.BMesh,
    z_start: float,
    z_end: float,
    n_bays: int,
    half_w: float,
    y_bot: float,
    y_top: float,
    r_chord: float,
    r_diag: float,
    m_idx: dict,
    add_end_collars: bool = True,
):
    """
    Constructs an authentic NASA Langley LSMS open triangular CFRP-tube + 7075-Al clevis space-truss
    running along local +Z from z_start to z_end:
      - 2 bottom chords at (±half_w, y_bot)
      - 1 upper apex spine chord at (0, y_top)
      - Machined 7075-Al clevis cluster collars at every bay node
      - Zig-zag diagonal CFRP web struts on ALL THREE faces (left, right, bottom)!
    """
    uv_cf = (0.02, 0.02, 0.98, 0.98)
    uv_al = (0.05, 0.45, 0.95, 0.95)

    corners = [
        (-half_w, y_bot),
        (+half_w, y_bot),
        (0.0, y_top),
    ]

    # 3 Continuous longitudinal matte dark-charcoal CFRP main chord tubes
    for cx, cy in corners:
        add_cyl_between(bm, (cx, cy, z_start), (cx, cy, z_end), r_chord, r_chord, 8, m_idx["cfrp"], uv_cf)

    dz = (z_end - z_start) / float(n_bays)
    for bi in range(n_bays + 1):
        zb = z_start + bi * dz
        # Machined 7075-T6 aluminum clevis cluster sleeves at every node
        collar_r = r_chord * 1.48 if (bi in (0, n_bays) and add_end_collars) else r_chord * 1.32
        collar_l = 0.052 if (bi in (0, n_bays) and add_end_collars) else 0.036
        for cx, cy in corners:
            add_cyl_between(bm, (cx, cy, zb - collar_l), (cx, cy, zb + collar_l), collar_r, collar_r, 8, m_idx["al7075"], uv_al)
        # Triangular transverse bulkhead struts at every station
        for e0, e1 in ((0, 1), (1, 2), (2, 0)):
            x0, y0 = corners[e0]
            x1, y1 = corners[e1]
            r_tr = r_diag * (1.20 if bi in (0, n_bays) else 0.95)
            mat_tr = m_idx["al7075"] if bi in (0, n_bays) else m_idx["cfrp"]
            uv_tr = uv_al if bi in (0, n_bays) else uv_cf
            add_cyl_between(bm, (x0, y0, zb), (x1, y1, zb), r_tr, r_tr, 6, mat_tr, uv_tr)

        # Diagonal Warren zig-zag CFRP bracing on all 3 faces
        if bi < n_bays:
            z0 = zb
            z1 = zb + dz
            flip = (bi % 2 == 1)
            for e0, e1 in ((0, 1), (1, 2), (2, 0)):
                x0, y0 = corners[e0]
                x1, y1 = corners[e1]
                if not flip:
                    add_cyl_between(bm, (x0, y0, z0), (x1, y1, z1), r_diag, r_diag, 6, m_idx["cfrp"], uv_cf)
                else:
                    add_cyl_between(bm, (x1, y1, z0), (x0, y0, z1), r_diag, r_diag, 6, m_idx["cfrp"], uv_cf)


# ---------------------------------------------------------------------------
# 4. SCULPTED ARCADIA BASALT COBBLES & TIED WOVEN ISRU BALLAST BAGS
# ---------------------------------------------------------------------------
def _sculpt_basalt_cobble(bm: bmesh.types.BMesh, center_g: tuple[float, float, float], scale_g: tuple[float, float, float], seed: int, mat_idx: int):
    """Creates a sharp multi-plane fractured Martian Arcadia basalt cobble mapped to U in [0.02, 0.48]."""
    rng = np.random.default_rng(seed)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    verts = ret["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]

    # 7 random planar cleavage fracture planes + angular crags
    planes = rng.normal(size=(7, 3))
    planes /= np.linalg.norm(planes, axis=1, keepdims=True) + 1e-8
    offsets = rng.uniform(0.62, 0.88, size=7)
    phase = rng.uniform(0.0, 10.0, size=3)

    c_bl = gvec(*center_g)
    sx, sy, sz = scale_g[0], scale_g[2], scale_g[1]  # Blender axes

    for v in verts:
        p = np.array([v.co.x, v.co.y, v.co.z], dtype=np.float64)
        # Cleave along angular volcanic fracture planes
        for pn, po in zip(planes, offsets):
            d = float(np.dot(p, pn))
            if d > po:
                p -= pn * (d - po) * 0.82
        # Add craggy ridged displacement
        crag = 0.08 * math.sin(p[0] * 4.5 + phase[0]) * math.cos(p[1] * 4.2 + phase[1]) + 0.05 * math.sin(p[2] * 5.8 + phase[2])
        p *= (1.0 + crag)
        v.co = Vector((p[0] * sx + c_bl.x, p[1] * sy + c_bl.y, p[2] * sz + c_bl.z))

    uv_layer = bm.loops.layers.uv.verify()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False  # Crisp fractured rock facets!
        for loop in f.loops:
            rel = loop.vert.co - c_bl
            u_loc = (math.atan2(rel.y, rel.x) / math.tau) + 0.5
            v_loc = np.clip((rel.z / max(sz, 0.05)) * 0.5 + 0.5, 0.02, 0.98)
            loop[uv_layer].uv = (0.02 + u_loc * 0.45, float(v_loc))


def _sculpt_woven_ballast_bag(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radius: float,
    height: float,
    yaw_deg: float,
    seed: int,
    mat_idx: int,
):
    """
    Sculpts a realistic slumped, gravity-settled off-white woven ISRU regolith ballast bag
    with cinched pleated neck, dark cinch strap, and lifting loop — UV mapped to U in [0.52, 0.98]!
    """
    rng = np.random.default_rng(seed)
    n_seg = 12
    n_rings = 7
    c_bl = gvec(*center_g)
    rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")

    rings = []
    # Vertical profile: flat settled bottom -> bulging belly -> cinched neck -> flared tied ear top!
    profile = [
        (0.00, 0.82),
        (0.14, 1.05),
        (0.38, 1.12),
        (0.64, 0.98),
        (0.80, 0.42),  # cinched choke neck!
        (0.89, 0.34),
        (1.00, 0.52),  # flared cloth gather top!
    ]
    wrinkle_ph = rng.uniform(0.0, math.tau, size=4)
    for ri, (zt, r_fac) in enumerate(profile):
        ring_v = []
        for si in range(n_seg):
            ang = si * math.tau / n_seg
            # Organic fabric slump & neck pleats
            pleat = 0.09 * math.sin(ang * 5.0 + wrinkle_ph[0]) if ri >= 4 else 0.05 * math.sin(ang * 3.0 + wrinkle_ph[1])
            slump = 0.06 * math.cos(ang * 2.0 + wrinkle_ph[2])
            rr = radius * r_fac * (1.0 + pleat + slump)
            # Slightly flatten sides where bags pack tightly
            lx = math.cos(ang) * rr
            ly = math.sin(ang) * rr * 0.92
            lz = zt * height + (0.015 * math.sin(ang * 4.0 + wrinkle_ph[3]) if ri == n_rings - 1 else 0.0)
            p = rot @ Vector((lx, ly, lz)) + c_bl
            ring_v.append(bm.verts.new(p))
        rings.append(ring_v)

    uv_layer = bm.loops.layers.uv.verify()
    # Side quads with crisp stencil wrapping around belly
    for ri in range(n_rings - 1):
        v0 = profile[ri][0]
        v1 = profile[ri + 1][0]
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            f = bm.faces.new((rings[ri][si], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][si]))
            f.material_index = mat_idx
            f.smooth = True
            u0 = 0.52 + (si / float(n_seg)) * 0.46
            u1 = 0.52 + ((si + 1) / float(n_seg)) * 0.46
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    # Bottom & top caps
    f_bot = bm.faces.new(list(reversed(rings[0])))
    f_bot.material_index = mat_idx
    f_top = bm.faces.new(rings[-1])
    f_top.material_index = mat_idx
    for f_cap in (f_bot, f_top):
        for loop in f_cap.loops:
            loop[uv_layer].uv = (0.75, 0.12)

    # Dark cinch tie-strap around the bag neck (ri = 4..5)
    neck_y = center_g[1] + height * 0.84
    r_cinch = radius * 0.44
    for si in range(n_seg):
        a0 = si * math.tau / n_seg
        a1 = (si + 1) * math.tau / n_seg
        add_cyl_between(
            bm,
            (center_g[0] + math.cos(a0) * r_cinch, neck_y, center_g[2] + math.sin(a0) * r_cinch),
            (center_g[0] + math.cos(a1) * r_cinch, neck_y, center_g[2] + math.sin(a1) * r_cinch),
            0.014,
            0.014,
            4,
            mat_idx,  # will override dark strap below if desired
            (0.05, 0.05, 0.15, 0.15),  # dark basalt-charcoal corner for cinch rope
            cap=False,
        )


# ---------------------------------------------------------------------------
# 5. MAIN CON-ROOF-01 FULL ASSEMBLY
# ---------------------------------------------------------------------------
def build_con_roof_01():
    # Clean scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tex_suite = build_pbr_texture_suite()
    mat_dict = create_materials(tex_suite)
    mat_order = ["gunmetal", "ochre", "cfrp", "al7075", "z93", "ti_cable", "ballast", "spring_wheel", "beacon"]
    mat_list = [mat_dict[k] for k in mat_order]
    m_idx = {k: i for i, k in enumerate(mat_order)}

    # =========================================================================
    # ROOT: CON_ROOF_01_Root (Origin 0, 0, 0 strictly flush on ground!)
    # =========================================================================
    root = make_empty("CON_ROOF_01_Root", None, (0.0, 0.0, 0.0))

    # =========================================================================
    # SLED BASE CHASSIS (Low-slung 2.70 m wide towable sled, ground clear 0.34 m)
    # =========================================================================
    bm_sled = bmesh.new()
    # Twin longitudinal gunmetal box-section side rails (x = ±0.78, y = 0.34..0.56, z = -1.72..+1.72)
    for sx in (-0.78, 0.78):
        add_box(bm_sled, (sx, 0.45, 0.0), (0.20, 0.22, 3.44), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.016)
    # Front & rear chamfered cross-bumper beams + central structural deck plate
    for sz in (-1.64, 1.64):
        add_box(bm_sled, (0.0, 0.45, sz), (1.76, 0.20, 0.22), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.016)
    # Structural cross-members & central flatbed deck (y = 0.36..0.54)
    add_box(bm_sled, (0.0, 0.45, 0.0), (1.40, 0.16, 3.12), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.010)
    for cz in (-1.18, -0.58, 0.0, 0.58, 1.18):
        add_box(bm_sled, (0.0, 0.36, cz), (1.52, 0.08, 0.14), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))

    # Crisp 4K Aspect-Matched 5.3:1 Stencil Side Rail Plates (MERIDIAN // CON-ROOF-01 · 0.38G MAX WLL: 1200 KG)
    add_box(bm_sled, (-0.885, 0.45, 0.0), (0.02, 0.23, 1.54), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    add_box(bm_sled, (+0.885, 0.45, 0.0), (0.02, 0.23, 1.54), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    add_stencil_quad(
        bm_sled,
        (-0.897, 0.335, -0.76),
        (-0.897, 0.335, +0.76),
        (-0.897, 0.565, +0.76),
        (-0.897, 0.565, -0.76),
        m_idx["gunmetal"],
        (0.01, 0.818, 0.99, 0.992),
    )
    add_stencil_quad(
        bm_sled,
        (+0.897, 0.335, +0.76),
        (+0.897, 0.335, -0.76),
        (+0.897, 0.565, -0.76),
        (+0.897, 0.565, +0.76),
        m_idx["gunmetal"],
        (0.01, 0.818, 0.99, 0.992),
    )

    # 4x Heavy Machined Wheel Axle Spindles & Stub Bogie Brackets (wheels at x=±1.20, y=0.35, z=±1.18, W=0.28 m -> outer 2.68 m!)
    for sx in (-1.0, 1.0):
        for sz in (-1.18, 1.18):
            add_box(bm_sled, (sx * 0.90, 0.40, sz), (0.22, 0.16, 0.24), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.012)
            add_cyl_between(bm_sled, (sx * 0.84, 0.35, sz), (sx * 1.18, 0.35, sz), 0.068, 0.062, 12, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))

    # 4x Aerospace ISO Corner Twist-Lock Castings (underneath sled rails for piggybacking on CON-HAUL-01!)
    for sx in (-0.78, 0.78):
        for sz in (-1.50, 1.50):
            add_box(bm_sled, (sx, 0.31, sz), (0.18, 0.09, 0.18), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.010)
            add_cyl_between(bm_sled, (sx, 0.26, sz), (sx, 0.33, sz), 0.032, 0.032, 8, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))

    # 4x Heavy Machined 7075-Al Outrigger Corner Pivot Clevises at (±0.84, 0.50, ±1.46)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm_sled, (sx * 0.84, 0.50, sz * 1.46), (0.24, 0.22, 0.24), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.014)
            add_cyl_between(bm_sled, (sx * 0.84, 0.37, sz * 1.46), (sx * 0.84, 0.63, sz * 1.46), 0.032, 0.032, 10, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))

    # Front & Rear Tow Clevis Eyes (z = ±1.82, y = 0.44)
    for sz in (-1.0, 1.0):
        add_box(bm_sled, (0.0, 0.44, sz * 1.77), (0.26, 0.12, 0.10), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
        for ex in (-0.08, 0.08):
            add_box(bm_sled, (ex, 0.44, sz * 1.83), (0.035, 0.09, 0.10), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
        add_cyl_between(bm_sled, (-0.11, 0.44, sz * 1.85), (0.11, 0.44, sz * 1.85), 0.018, 0.018, 8, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))

    # Sealed 400V DC Winch Power / Umbilical PDU Box on front sled apron (z = +1.46, y = 0.56..0.72)
    add_box(bm_sled, (0.0, 0.60, 1.44), (0.64, 0.18, 0.34), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.012)
    # Crisp 400V DC Umbilical faceplate facing forward (+Z) -> Band 2 Left
    add_stencil_quad(
        bm_sled,
        (-0.30, 0.515, 1.612),
        (+0.30, 0.515, 1.612),
        (+0.30, 0.685, 1.612),
        (-0.30, 0.685, 1.612),
        m_idx["gunmetal"],
        (0.015, 0.51, 0.485, 0.80),
    )
    # Dry-mate HVDC connector socket + clean ochre dust cap on side of PDU
    add_cyl_between(bm_sled, (0.31, 0.60, 1.44), (0.37, 0.60, 1.44), 0.042, 0.038, 10, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))

    # Fixed Lower Crossed-Roller Slew Ring Pedestal on sled center (y = 0.53..0.68)
    add_cyl_between(bm_sled, (0.0, 0.53, 0.0), (0.0, 0.64, 0.0), 0.54, 0.50, 20, m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    add_cyl_between(bm_sled, (0.0, 0.64, 0.0), (0.0, 0.69, 0.0), 0.52, 0.52, 20, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    # 16 Machined hex flange bolts around the slew ring base
    for bi in range(16):
        ang = bi * math.tau / 16.0
        add_hex_bolt(bm_sled, (math.cos(ang) * 0.48, 0.64, math.sin(ang) * 0.48), (0, 1, 0), 0.016, 0.022, m_idx["al7075"])

    sled_obj = finalize_mesh_obj("Sled_Base_Chassis", bm_sled, mat_list, root, (0.0, 0.0, 0.0))

    # 4x Standardized Meridian Fleet NASA Glenn Titanium Spring-Mesh Tow Wheels (0.70 m OD x 0.28 m W, outer 2.68 m, y_min=0.000!)
    wheel_coords = [
        ("Wheel_FL", (-1.20, 0.35, +1.18), -1.0),
        ("Wheel_FR", (+1.20, 0.35, +1.18), +1.0),
        ("Wheel_RL", (-1.20, 0.35, -1.18), -1.0),
        ("Wheel_RR", (+1.20, 0.35, -1.18), +1.0),
    ]
    for w_name, w_pos, w_side in wheel_coords:
        build_ti_spring_wheel(w_name, sled_obj, w_pos, mat_list, m_idx, side_sign=w_side)

    # 4x Telescoping Safety-Ochre X-Outriggers (deployed exact 4.20 x 4.20 m stance, pads flush y=0.000!)
    outrigger_defs = [
        ("Outrigger_FL", (-0.84, 0.50, +1.46), (-2.10, 0.00, +2.10)),
        ("Outrigger_FR", (+0.84, 0.50, +1.46), (+2.10, 0.00, +2.10)),
        ("Outrigger_RL", (-0.84, 0.50, -1.46), (-2.10, 0.00, -2.10)),
        ("Outrigger_RR", (+0.84, 0.50, -1.46), (+2.10, 0.00, -2.10)),
    ]
    outrigger_meta = {}
    for o_name, o_piv, o_tgt in outrigger_defs:
        outrigger_meta[o_name] = build_outrigger(o_name, sled_obj, o_piv, o_tgt, mat_list, m_idx)

    # =========================================================================
    # LSMS_Waist_Yaw — Slewing Pedestal at EXACT (0.00, 0.72, 0.00)
    #   Carries:
    #     * Muted safety-ochre waist turret collar + rotating turntable deck (clears 0.70 m wheels!)
    #     * Milled 7075-Al central A-frame shoulder/kingpost cheek plates
    #     * Dual base-mounted brushless winches under matte-white Z-93 thermal covers
    #     * Exposed anodized EVA manual hand-crank at astronaut waist height (y ~ 0.94 m!)
    #     * Low ISRU_BallastTray_Low at local (0, -0.07, -2.60) -> world y=0.65 m!
    # =========================================================================
    bm_waist = bmesh.new()
    # Safety-ochre waist turret slew collar (clean solid ochre Zone 3!)
    add_cyl_between(bm_waist, (0.0, -0.03, 0.0), (0.0, 0.05, 0.0), 0.49, 0.47, 20, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))
    # Rotating gunmetal structural turntable platform w/ anti-slip ribbed walkway surface (left half of Band 3!)
    add_box(bm_waist, (0.0, 0.025, 0.0), (0.60, 0.05, 1.98), m_idx["gunmetal"], (0.04, 0.04, 0.46, 0.46), bevel=0.008)
    for sx in (-0.44, 0.44):
        add_box(bm_waist, (sx, 0.055, 0.0), (0.42, 0.06, 1.88), m_idx["gunmetal"], (0.04, 0.04, 0.46, 0.46), bevel=0.010)
        # Perimeter aluminum curb trim strips along turntable flanks
        add_box(bm_waist, (sx + (0.20 if sx > 0 else -0.20), 0.088, 0.0), (0.025, 0.022, 1.86), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    # Cross-beams tying side winch trays to central slew ring
    for cz in (-0.88, 0.0, 0.88):
        add_box(bm_waist, (0.0, 0.045, cz), (1.28, 0.05, 0.14), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))

    # Milled 7075-Al A-Frame Central Cheek Gusset Plates supporting Kingpost (0,0.20,-0.40) & Shoulder (0,0.25,+0.30)
    for sx in (-0.23, 0.23):
        # Main cheek gusset body
        add_box(bm_waist, (sx, 0.18, -0.05), (0.045, 0.28, 0.96), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
        # Raised shoulder boss around (0, 0.25, +0.30)
        add_cyl_between(bm_waist, (sx - 0.03, 0.25, 0.30), (sx + 0.03, 0.25, 0.30), 0.11, 0.11, 14, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
        # Raised kingpost boss around (0, 0.20, -0.40)
        add_cyl_between(bm_waist, (sx - 0.03, 0.20, -0.40), (sx + 0.03, 0.20, -0.40), 0.09, 0.09, 14, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
        # Gusset diagonal buttresses down to deck
        add_cyl_between(bm_waist, (sx, 0.06, 0.65), (sx, 0.25, 0.30), 0.026, 0.026, 6, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))
        add_cyl_between(bm_waist, (sx, 0.06, -0.75), (sx, 0.20, -0.40), 0.026, 0.026, 6, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))
    # Heavy stainless shoulder & kingpost pivot pins
    add_cyl_between(bm_waist, (-0.28, 0.25, 0.30), (+0.28, 0.25, 0.30), 0.036, 0.036, 12, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33))
    add_cyl_between(bm_waist, (-0.27, 0.20, -0.40), (+0.27, 0.20, -0.40), 0.030, 0.030, 12, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33))

    # --- DUAL BASE-MOUNTED BRUSHLESS HOIST WINCHES UNDER WHITE Z-93 THERMAL COVERS ---
    # Balanced diagonally on waist deck:
    #   Winch A (Hoist + EVA Manual Hand-Crank!): Starboard-Aft (+0.44, +0.08, -0.68)
    #   Winch B (Boom Luffing):                   Port-Fore     (-0.44, +0.08, +0.68)
    # Keeps central folding spine x in [-0.25, +0.25] 100% unobstructed for 1.44 m flat stow!
    def _add_winch(wx: float, wz: float, is_hoist_a: bool):
        wy = 0.085
        # Winch side stanchion plates
        for dx in (-0.17, 0.17):
            add_box(bm_waist, (wx + dx, wy + 0.13, wz), (0.035, 0.26, 0.34), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.006)
        # Grooved aluminum winch cable drum + wound braided stainless wire rope layer!
        add_cyl_between(bm_waist, (wx - 0.16, wy + 0.15, wz), (wx + 0.16, wy + 0.15, wz), 0.135, 0.135, 16, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
        add_cyl_between(bm_waist, (wx - 0.13, wy + 0.15, wz), (wx + 0.13, wy + 0.15, wz), 0.112, 0.112, 16, m_idx["ti_cable"], (0.02, 0.04, 0.98, 0.34))
        # Brushless planetary drive motor cylinder on inboard/outboard end
        m_side = -1.0 if wx > 0 else 1.0
        add_cyl_between(
            bm_waist,
            (wx + m_side * 0.18, wy + 0.15, wz),
            (wx + m_side * 0.30, wy + 0.15, wz),
            0.092,
            0.086,
            12,
            m_idx["gunmetal"],
            (0.55, 0.05, 0.95, 0.45),
        )
        # Sculpted CURVED ARCHED MATTE-WHITE Z-93 THERMAL RADIATOR SHROUD (matching Panels 02 & 04!)
        # Arched aerospace half-cylindrical cowl spanning over the grooved cable drum + flat legend crown
        add_cyl_between(bm_waist, (wx - 0.185, wy + 0.19, wz), (wx + 0.185, wy + 0.19, wz), 0.175, 0.175, 14, m_idx["z93"], (0.05, 0.02, 0.95, 0.23))
        add_box(bm_waist, (wx, wy + 0.285, wz), (0.37, 0.095, 0.31), m_idx["z93"], (0.05, 0.02, 0.95, 0.23), bevel=0.022)
        # Crisp aspect-matched Z-93 stencil plates on top crown & outboard flank!
        uv_z = (0.02, 0.635, 0.98, 0.985) if is_hoist_a else (0.02, 0.260, 0.98, 0.610)
        add_stencil_quad(
            bm_waist,
            (wx - 0.16, wy + 0.336, wz + 0.13),
            (wx + 0.16, wy + 0.336, wz + 0.13),
            (wx + 0.16, wy + 0.336, wz - 0.13),
            (wx - 0.16, wy + 0.336, wz - 0.13),
            m_idx["z93"],
            uv_z,
        )
        if wx > 0:
            add_stencil_quad(
                bm_waist,
                (wx + 0.188, wy + 0.215, wz + 0.145),
                (wx + 0.188, wy + 0.215, wz - 0.145),
                (wx + 0.188, wy + 0.325, wz - 0.145),
                (wx + 0.188, wy + 0.325, wz + 0.145),
                m_idx["z93"],
                uv_z,
            )
        else:
            add_stencil_quad(
                bm_waist,
                (wx - 0.188, wy + 0.215, wz - 0.145),
                (wx - 0.188, wy + 0.215, wz + 0.145),
                (wx - 0.188, wy + 0.325, wz + 0.145),
                (wx - 0.188, wy + 0.325, wz - 0.145),
                m_idx["z93"],
                uv_z,
            )
        # Fairlead stainless guide roller ahead of drum
        add_cyl_between(bm_waist, (wx - 0.12, wy + 0.10, wz + (0.23 if wz < 0 else -0.23)), (wx + 0.12, wy + 0.10, wz + (0.23 if wz < 0 else -0.23)), 0.024, 0.024, 8, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))

        # EXPOSED ANODIZED EVA MANUAL HAND-CRANK on Winch A (clean solid ochre Zone 3 — ZERO stray text!)
        if is_hoist_a:
            cx_hub = wx + 0.19
            cy_hub = wy + 0.15
            add_cyl_between(bm_waist, (cx_hub, cy_hub, wz), (cx_hub + 0.08, cy_hub, wz), 0.044, 0.036, 10, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))
            arm_tip = (cx_hub + 0.08, cy_hub + 0.22, wz - 0.12)
            add_cyl_between(bm_waist, (cx_hub + 0.07, cy_hub, wz), arm_tip, 0.018, 0.015, 8, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
            add_cyl_between(bm_waist, arm_tip, (arm_tip[0] + 0.16, arm_tip[1], arm_tip[2]), 0.024, 0.024, 10, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))
            add_cyl_between(bm_waist, (arm_tip[0] + 0.15, arm_tip[1], arm_tip[2]), (arm_tip[0] + 0.17, arm_tip[1], arm_tip[2]), 0.032, 0.032, 10, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))

    _add_winch(+0.44, -0.68, True)   # Winch A (Hoist + EVA Hand-Crank)
    _add_winch(-0.44, +0.68, False)  # Winch B (Boom Luffing)

    # Rear backstay tension anchor clevis + twin sweeping cantilever support rails for Ballast Tray
    add_box(bm_waist, (0.0, 0.10, -0.96), (0.22, 0.12, 0.12), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
    # Fixed guide rails under waist deck extending back to z = -1.65 (ballast tray slides along these!)
    for sx in (-0.54, 0.54):
        add_box(bm_waist, (sx, 0.05, -1.25), (0.085, 0.085, 0.85), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.006)
    # Subtle waist status amber indicator LED on starboard rail
    add_cyl_between(bm_waist, (0.64, 0.085, 0.18), (0.64, 0.145, 0.18), 0.024, 0.020, 8, m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))

    waist_obj = finalize_mesh_obj("LSMS_Waist_Yaw", bm_waist, mat_list, sled_obj, (0.0, 0.72, 0.0))
    make_empty("Anchor_WinchRear", waist_obj, (0.0, 0.14, -0.96))

    # =========================================================================
    # ISRU_BallastTray_Low — EXACT local (0.00, -0.07, -2.60) -> world y=0.65 m!
    #   Welded dark-steel wire-mesh crib packed with sculpted Arcadia basalt cobbles & woven bags!
    # =========================================================================
    bm_tray = bmesh.new()
    tw, td, th = 1.44, 0.88, 0.54  # bottom at y_local = 0.00 (world y = 0.65 m!), top rim at y_local = 0.54 (world 1.19 m)
    hw, hd = tw * 0.5, td * 0.5

    # Twin telescoping gunmetal cantilever support arms sweeping forward (+Z) from crib back into waist rails!
    # Cleared above y_world = 0.74 m over wheels (local y = +0.09..+0.13), dropping cleanly to crib base (local y=0.0)!
    for sx in (-0.54, 0.54):
        add_cyl_between(bm_tray, (sx, 0.04, +hd - 0.04), (sx, 0.12, +hd + 0.52), 0.044, 0.044, 8, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))
        add_box(bm_tray, (sx, 0.12, +hd + 0.82), (0.068, 0.068, 0.70), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.005)
        # Diagonal gusset under crib floor
        add_cyl_between(bm_tray, (sx, 0.02, -hd + 0.12), (sx, 0.12, +hd + 0.48), 0.026, 0.026, 6, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))

    # Hinged bottom dump trapdoor deck (y_local = 0.00..0.045 -> world 0.65..0.695 m)
    add_box(bm_tray, (0.0, 0.022, 0.0), (tw, 0.044, td), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48), bevel=0.006)
    # Trapdoor release latch handle in clean solid safety-ochre (Zone 3!) on starboard side
    add_box(bm_tray, (hw + 0.04, 0.04, 0.0), (0.06, 0.04, 0.22), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))

    # Welded dark-steel perimeter corner posts & top/bottom angle rails
    for sx in (-hw, hw):
        for sz in (-hd, hd):
            add_box(bm_tray, (sx, th * 0.5, sz), (0.048, th, 0.048), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    for ry in (0.06, th):
        add_box(bm_tray, (0.0, ry, -hd), (tw + 0.04, 0.042, 0.042), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
        add_box(bm_tray, (0.0, ry, +hd), (tw + 0.04, 0.042, 0.042), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
        add_box(bm_tray, (-hw, ry, 0.0), (0.042, 0.042, td + 0.04), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
        add_box(bm_tray, (+hw, ry, 0.0), (0.042, 0.042, td + 0.04), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))

    # TRUE 3D WELDED STEEL WIRE-MESH CRIB GRID (all 4 walls — cleanly see the basalt rocks & bags inside!)
    # Horizontal wires (3 rows) + vertical wires spaced ~0.16 m
    for wy in (0.18, 0.30, 0.42):
        add_cyl_between(bm_tray, (-hw, wy, -hd), (hw, wy, -hd), 0.008, 0.008, 4, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33), cap=False)
        add_cyl_between(bm_tray, (-hw, wy, +hd), (hw, wy, +hd), 0.008, 0.008, 4, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33), cap=False)
        add_cyl_between(bm_tray, (-hw, wy, -hd), (-hw, wy, +hd), 0.008, 0.008, 4, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33), cap=False)
        add_cyl_between(bm_tray, (+hw, wy, -hd), (+hw, wy, +hd), 0.008, 0.008, 4, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33), cap=False)
    for ix in range(1, 9):
        wx = -hw + tw * (ix / 9.0)
        for wz in (-hd, hd):
            add_cyl_between(bm_tray, (wx, 0.05, wz), (wx, th, wz), 0.008, 0.008, 4, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33), cap=False)
    for iz in range(1, 5):
        wz = -hd + td * (iz / 5.0)
        for wx in (-hw, hw):
            add_cyl_between(bm_tray, (wx, 0.05, wz), (wx, th, wz), 0.008, 0.008, 4, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33), cap=False)

    # CRISP RIVETED WARNING PLACARD on rear wall & left/right lower aprons (Band 2 Right: 1.6:1 aspect!):
    # "LOAD 1600 KG ISRU BALLAST LOW TRAY BEFORE UNFOLD"
    add_box(bm_tray, (0.0, 0.25, -hd - 0.025), (0.86, 0.36, 0.018), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    add_stencil_quad(
        bm_tray,
        (+0.42, 0.075, -hd - 0.036),
        (-0.42, 0.075, -hd - 0.036),
        (-0.42, 0.425, -hd - 0.036),
        (+0.42, 0.425, -hd - 0.036),
        m_idx["gunmetal"],
        (0.515, 0.51, 0.985, 0.80),
    )
    add_box(bm_tray, (-hw - 0.022, 0.17, 0.0), (0.016, 0.24, 0.56), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    add_stencil_quad(
        bm_tray,
        (-hw - 0.032, 0.055, -0.27),
        (-hw - 0.032, 0.055, +0.27),
        (-hw - 0.032, 0.285, +0.27),
        (-hw - 0.032, 0.285, -0.27),
        m_idx["gunmetal"],
        (0.515, 0.51, 0.985, 0.80),
    )
    add_box(bm_tray, (+hw + 0.022, 0.17, 0.0), (0.016, 0.24, 0.56), m_idx["gunmetal"], (0.52, 0.02, 0.98, 0.48))
    add_stencil_quad(
        bm_tray,
        (+hw + 0.032, 0.055, +0.27),
        (+hw + 0.032, 0.055, -0.27),
        (+hw + 0.032, 0.285, -0.27),
        (+hw + 0.032, 0.285, +0.27),
        m_idx["gunmetal"],
        (0.515, 0.51, 0.985, 0.80),
    )

    ballast_tray_obj = finalize_mesh_obj("ISRU_BallastTray_Low", bm_tray, mat_list, waist_obj, (0.0, -0.07, -2.60))

    # --- ISRU_Ballast_Fill (16 sculpted Arcadia basalt cobbles + 4 woven off-white ballast bags!) ---
    bm_fill = bmesh.new()
    _sculpt_basalt_cobble(bm_fill, (-0.34, 0.22, -0.10), (0.34, 0.20, 0.28), 801, m_idx["ballast"])
    _sculpt_basalt_cobble(bm_fill, (0.04, 0.20, -0.18), (0.30, 0.19, 0.25), 802, m_idx["ballast"])
    _sculpt_basalt_cobble(bm_fill, (0.38, 0.21, -0.12), (0.32, 0.19, 0.27), 803, m_idx["ballast"])
    _sculpt_basalt_cobble(bm_fill, (-0.42, 0.22, +0.18), (0.28, 0.19, 0.24), 804, m_idx["ballast"])
    _sculpt_basalt_cobble(bm_fill, (0.00, 0.21, +0.16), (0.32, 0.18, 0.26), 805, m_idx["ballast"])
    _sculpt_basalt_cobble(bm_fill, (0.40, 0.20, +0.18), (0.28, 0.19, 0.24), 806, m_idx["ballast"])
    upper_rocks = [
        ((-0.44, 0.44, -0.12), (0.26, 0.23, 0.24), 811),
        ((-0.34, 0.56, +0.14), (0.24, 0.21, 0.22), 812),
        ((-0.12, 0.48, -0.18), (0.23, 0.22, 0.21), 813),
        ((-0.52, 0.36, +0.16), (0.19, 0.18, 0.19), 814),
        ((-0.24, 0.68, -0.02), (0.18, 0.16, 0.17), 815),
        ((+0.02, 0.38, +0.24), (0.18, 0.15, 0.17), 816),
        ((-0.06, 0.58, +0.08), (0.17, 0.15, 0.16), 817),
        ((+0.48, 0.44, -0.22), (0.21, 0.19, 0.20), 818),
        ((+0.50, 0.52, +0.20), (0.20, 0.18, 0.18), 819),
        ((+0.26, 0.54, +0.26), (0.18, 0.17, 0.16), 820),
    ]
    for r_pos, r_sc, r_sd in upper_rocks:
        _sculpt_basalt_cobble(bm_fill, r_pos, r_sc, r_sd, m_idx["ballast"])

    # 4 Sculpted cinched woven off-white ISRU regolith ballast bags nestled solidly alongside the basalt cobbles!
    bags = [
        ((+0.34, 0.26, +0.12), 0.21, 0.54, 15.0, 901),
        ((+0.12, 0.28, -0.02), 0.22, 0.58, -22.0, 902),
        ((+0.44, 0.24, -0.14), 0.20, 0.50, 40.0, 903),
        ((-0.14, 0.30, +0.18), 0.19, 0.48, -10.0, 904),
    ]
    for b_pos, b_r, b_h, b_yaw, b_sd in bags:
        _sculpt_woven_ballast_bag(bm_fill, b_pos, b_r, b_h, b_yaw, b_sd, m_idx["ballast"])

    finalize_mesh_obj("ISRU_Ballast_Fill", bm_fill, mat_list, ballast_tray_obj, (0.0, 0.0, 0.0))

    # =========================================================================
    # Kingpost_Strut_Pitch — EXACT local (0.00, +0.20, -0.40) -> world (0, 0.92, -0.40)
    #   Twin-tube CFRP A-frame tension spreader leaning 42 deg aft when deployed (rot_x = -132 deg
    #   from +Z, i.e., pointing up-and-back along local +Z!).
    #   Wait: let local +Z be the kingpost strut length (L_kp = 1.38 m)!
    #   When rot_x = -130 deg: local +Z points at cos(130)=-0.643 (rear -Z), sin(130)=+0.766 (up +Y)!
    #   Tip world pos = (0, 0.92 + 1.38*0.766, -0.40 - 1.38*0.643) = (0, 1.98, -1.29) — matches Panel 02!
    #   When Stowed: rot_x = -180 deg -> lies flat rearward (z = -0.40 .. -1.78? Wait: -0.40 - 1.00 = -1.40 -> stops BEFORE stowed ballast tray!)
    #   Let's use L_kp = 1.02 m base + 0.48 m telescoping inner strut OR L_kp = 1.04 m (tip world y=1.72, z=-1.07) — wait:
    #   check Stowed ballast tray front wall! Stowed tray at z=-1.85, hd=0.44 -> front wall at z=-1.41 m!
    #   If L_kp = 1.00 m fixed (OR 1.48 m telescoping to 0.98 m!), let's make L_kp = 1.46 m with a clean
    #   retractable inner strut OR fold Kingpost FORWARD (rot_x = -2 deg -> z = -0.40 .. +0.98, nestled inside shoulder channel!).
    #   WAIT A SECOND! Check folding Kingpost REARWARD at rot_x = -178 deg with L_kp = 0.98 m vs 1.46 m:
    #   At L_kp = 1.46 m leaning back at 132 deg (42 deg behind vertical):
    #     World tip = (0, 0.92 + 1.46*0.743 = 2.005 m, -0.40 - 1.46*0.669 = -1.377 m) -> AWESOME LSMS lever arm!
    #   And in Stowed Mode, if Kingpost_Inner slides in by -0.48 m (length 0.98 m) AND rot_x = -180 deg:
    #     Tip sits at z = -0.40 - 0.98 = -1.38 m (3 cm clear in front of the stowed ballast crib wall at -1.41 m!),
    #     y = 0.88..0.98 m (10 cm clear BELOW the folded forearm at y = 1.08 m!) -> ZERO CLIPPING!
    # =========================================================================
    KP_DEPLOY_PITCH_DEG = -132.0  # tilts +Z up and aft (42 deg past vertical!)
    bm_kp = bmesh.new()
    # Twin CFRP outer A-frame legs (x = ±0.20 tapering to ±0.13 over z = 0.00..0.96)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_kp, (sx * 0.20, 0.0, 0.0), (sx * 0.14, 0.0, 0.96), 0.028, 0.025, 8, m_idx["cfrp"])
        add_cyl_between(bm_kp, (sx * 0.20, 0.0, -0.02), (sx * 0.20, 0.0, 0.09), 0.044, 0.040, 8, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
        add_cyl_between(bm_kp, (sx * 0.14, 0.0, 0.88), (sx * 0.14, 0.0, 0.98), 0.036, 0.036, 8, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    # Cross-bracing on kingpost A-frame
    add_cyl_between(bm_kp, (-0.17, 0.0, 0.48), (+0.17, 0.0, 0.48), 0.016, 0.016, 6, m_idx["cfrp"])
    add_cyl_between(bm_kp, (-0.19, 0.0, 0.10), (+0.16, 0.0, 0.48), 0.014, 0.014, 6, m_idx["cfrp"])
    add_cyl_between(bm_kp, (+0.19, 0.0, 0.10), (-0.16, 0.0, 0.48), 0.014, 0.014, 6, m_idx["cfrp"])
    add_cyl_between(bm_kp, (-0.14, 0.0, 0.93), (+0.14, 0.0, 0.93), 0.020, 0.020, 6, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))

    kingpost_obj = finalize_mesh_obj(
        "Kingpost_Strut_Pitch", bm_kp, mat_list, waist_obj, (0.0, 0.20, -0.40), geuler_yxz(KP_DEPLOY_PITCH_DEG, 0.0, 0.0)
    )

    # Telescoping Kingpost Upper Sheave Head (deployed z=+0.50 -> total 1.46 m; stowed z=0.00 -> 0.98 m!)
    bm_kph = bmesh.new()
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_kph, (sx * 0.14, 0.0, 0.42), (sx * 0.08, 0.0, 0.96), 0.019, 0.019, 8, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    # Machined 7075-Al dual-sheave tension head at z = 0.96 (world tip at z_kp = 1.46 m!)
    add_box(bm_kph, (0.0, 0.0, 0.96), (0.18, 0.14, 0.16), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.010)
    add_cyl_between(bm_kph, (-0.06, 0.0, 0.98), (0.06, 0.0, 0.98), 0.065, 0.065, 14, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.34))
    kp_head_obj = finalize_mesh_obj("Kingpost_Sheave_Head", bm_kph, mat_list, kingpost_obj, (0.0, 0.0, 0.50))
    make_empty("Anchor_KingpostTip", kp_head_obj, (0.0, 0.0, 0.98))

    # =========================================================================
    # LSMS_Shoulder_Pitch — EXACT local (0.00, +0.25, +0.30) -> world (0, 0.97, +0.30)
    #   Deployed Pitch: -58.0 deg (rises +58 deg above +Z!)
    #   Deployed Length to LSMS_Elbow_Pitch: EXACT 4.80 m!
    #   3-stage nested CFRP/Al triangular space-truss so it telescopes from 4.80 m -> 2.00 m in Stowed Mode!
    #   Cross-section sits at y_local in [-0.23, +0.07] (0.30 m deep) -> clears waist deck at rot_x=0!
    # =========================================================================
    SH_DEPLOY_PITCH_DEG = -58.0
    bm_sh_out = bmesh.new()
    # Heavy machined 7075-Al shoulder root clevis block (z = -0.04 .. +0.18)
    add_box(bm_sh_out, (0.0, -0.05, 0.06), (0.42, 0.24, 0.22), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.012)
    # Outer CFRP/7075-Al triangular space-truss: z = 0.14 .. 2.02 (3 crisp bays!)
    build_triangular_truss_section(
        bm_sh_out, 0.14, 2.02, n_bays=3, half_w=0.210, y_bot=-0.21, y_top=+0.05, r_chord=0.024, r_diag=0.013, m_idx=m_idx
    )
    # Machined aluminum telescoping guide collar & locking pin bosses at z = 2.00
    add_box(bm_sh_out, (0.0, -0.21, 2.00), (0.46, 0.07, 0.08), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.006)
    add_cyl_between(bm_sh_out, (0.0, 0.05, 1.95), (0.0, 0.05, 2.05), 0.040, 0.040, 8, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))

    shoulder_obj = finalize_mesh_obj(
        "LSMS_Shoulder_Pitch", bm_sh_out, mat_list, waist_obj, (0.0, 0.25, 0.30), geuler_yxz(SH_DEPLOY_PITCH_DEG, 0.0, 0.0)
    )

    # Telescoping Mid Stage (sibling of LSMS_Elbow_Pitch; deployed z=+1.35 -> spans 1.50..3.42; stowed z=+0.02!)
    bm_sh_mid = bmesh.new()
    build_triangular_truss_section(
        bm_sh_mid, 0.15, 2.07, n_bays=3, half_w=0.175, y_bot=-0.185, y_top=+0.025, r_chord=0.021, r_diag=0.0115, m_idx=m_idx
    )
    finalize_mesh_obj("LSMS_Shoulder_MidStage", bm_sh_mid, mat_list, shoulder_obj, (0.0, 0.0, 1.35))

    # Telescoping Inner Stage (deployed z=+2.76 -> spans 2.91..4.78; stowed z=+0.04!)
    bm_sh_in = bmesh.new()
    build_triangular_truss_section(
        bm_sh_in, 0.15, 2.02, n_bays=3, half_w=0.145, y_bot=-0.165, y_top=+0.005, r_chord=0.019, r_diag=0.0105, m_idx=m_idx
    )
    # Machined 7075-Al Elbow Clevis Fork at shoulder tip (local z = 2.04 -> shoulder z = 4.80 m!)
    for sx in (-0.165, 0.165):
        add_box(bm_sh_in, (sx, -0.04, 2.00), (0.042, 0.26, 0.18), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
    add_cyl_between(bm_sh_in, (-0.21, 0.08, 2.04), (+0.21, 0.08, 2.04), 0.032, 0.032, 12, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.33))
    finalize_mesh_obj("LSMS_Shoulder_InnerStage", bm_sh_in, mat_list, shoulder_obj, (0.0, 0.0, 2.76))

    # =========================================================================
    # LSMS_Elbow_Pitch — DIRECT child of LSMS_Shoulder_Pitch at (0.00, +0.08, +4.80)!
    #   Note: +0.08 upper knuckle axis lets a clean -180 deg rotation fold the forearm right ON TOP
    #   of the horizontal shoulder truss with exact 40 mm air gap & total height = 1.43 m <= 1.44 m!
    #   Deployed local pitch = +31.0 deg -> world pitch = -58 + 31 = -27.0 deg (+27 deg above horizontal!)
    #   Total deployed forearm length to HoistSheave_Tip = 6.80 m (4.05 m outer + 2.75 m inner telescoping!)
    #   -> Tip World Position: Z = 8.90 m (sheave axle 9.00 m REACH!), Y = 8.13 m (apex 8.40 m HEIGHT!)
    # =========================================================================
    EL_DEPLOY_PITCH_DEG = +31.0
    bm_el_out = bmesh.new()
    # Heavy machined 7075-Al elbow knuckle hub around local (0, 0, 0)
    add_box(bm_el_out, (0.0, -0.09, 0.06), (0.28, 0.24, 0.22), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.012)
    # Outer Forearm CFRP/Al open triangular space-truss: z = 0.14 .. 4.02 (6 crisp bays!)
    # Sits strictly at y_local in [-0.27, -0.02] -> flips to [+0.02, +0.27] above elbow pin when folded -180 deg!
    build_triangular_truss_section(
        bm_el_out, 0.14, 4.02, n_bays=6, half_w=0.175, y_bot=-0.26, y_top=-0.025, r_chord=0.021, r_diag=0.0115, m_idx=m_idx
    )
    # Machined aluminum telescoping guide collar at z = 4.00
    add_box(bm_el_out, (0.0, -0.26, 4.00), (0.39, 0.06, 0.07), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.005)
    add_cyl_between(bm_el_out, (0.0, -0.025, 3.96), (0.0, -0.025, 4.05), 0.036, 0.036, 8, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))

    elbow_obj = finalize_mesh_obj(
        "LSMS_Elbow_Pitch", bm_el_out, mat_list, shoulder_obj, (0.0, 0.08, 4.80), geuler_yxz(EL_DEPLOY_PITCH_DEG, 0.0, 0.0)
    )

    # Pivoting Elbow Spreader Horn (stands erect in Deployed Mode for tension cable lever arm, folds flat in Stowed Mode!)
    bm_horn = bmesh.new()
    # Twin CFRP/Al A-frame pylon rising +0.76 m along horn local +Y (or +Z: let's build along local +Y so rot_x=0 is erect, rot_x=+88 folds flat along forearm!)
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_horn, (sx * 0.13, 0.0, 0.0), (sx * 0.07, 0.74, 0.0), 0.022, 0.019, 8, m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    add_cyl_between(bm_horn, (-0.10, 0.36, 0.0), (+0.10, 0.36, 0.0), 0.014, 0.014, 6, m_idx["cfrp"])
    # Upper dual-sheave clevis head at y = 0.74
    add_box(bm_horn, (0.0, 0.74, 0.0), (0.16, 0.14, 0.16), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
    add_cyl_between(bm_horn, (-0.06, 0.75, 0.0), (0.06, 0.75, 0.0), 0.068, 0.068, 14, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.34))
    # Subtle aerospace amber LED apex warning beacon on elbow spreader crown (spec §3.3!)
    add_cyl_between(bm_horn, (0.0, 0.81, 0.0), (0.0, 0.86, 0.0), 0.030, 0.030, 10, m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45))
    add_cyl_between(bm_horn, (0.0, 0.86, 0.0), (0.0, 0.93, 0.0), 0.026, 0.022, 10, m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))

    horn_obj = finalize_mesh_obj("Elbow_Spreader_Horn", bm_horn, mat_list, elbow_obj, (0.0, 0.02, 0.08), geuler_yxz(-20.0, 0.0, 0.0))
    make_empty("Anchor_ElbowHorn", horn_obj, (0.0, 0.75, 0.0))

    # Telescoping Forearm Inner Truss Stage (deployed z=+2.82 -> spans 2.98..6.76; stowed z=+0.04 -> fits completely inside 4.02 m outer forearm!)
    bm_fa_in = bmesh.new()
    build_triangular_truss_section(
        bm_fa_in, 0.16, 3.94, n_bays=6, half_w=0.140, y_bot=-0.235, y_top=-0.045, r_chord=0.018, r_diag=0.010, m_idx=m_idx
    )
    finalize_mesh_obj("LSMS_Forearm_InnerStage", bm_fa_in, mat_list, elbow_obj, (0.0, 0.0, 2.82))

    # =========================================================================
    # HoistSheave_Tip — Child of LSMS_Elbow_Pitch at (0.00, -0.10, +6.80)
    #   Counter-rotated +27.0 deg in local X so world orientation is strictly LEVEL (+Y up, +Z forward)!
    #   Verify world coordinates:
    #     Elbow world: (0, 0.97 + 4.80*sin58 + 0.08*cos58, 0.30 + 4.80*cos58 - 0.08*sin58)
    #                = (0, 5.083 m, 2.776 m)
    #     Tip world:   (0, 5.083 + 6.80*sin27 - 0.10*cos27, 2.776 + 6.80*cos27 + 0.10*sin27)
    #                = (0, 8.081 m, 8.880 m)
    #     Forward twin sheave axle at local (0, +0.04, +0.12) -> EXACT Z = 9.000 m REACH!
    #     Top of sheave cage + tip strobe at local y = +0.32 -> EXACT Y = 8.401 m APEX!
    # =========================================================================
    TIP_COUNTER_PITCH_DEG = +27.0
    bm_tip = bmesh.new()
    # Heavy machined 7075-Al tip clevis & twin sheave cheek plates
    for sx in (-0.11, 0.11):
        add_box(bm_tip, (sx, 0.04, 0.06), (0.032, 0.30, 0.34), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.008)
    add_box(bm_tip, (0.0, 0.16, 0.02), (0.24, 0.06, 0.24), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.006)
    # Twin grooved stainless hoist pulleys at z = +0.12 (EXACT 9.00 m reach!)
    for sx in (-0.045, 0.045):
        add_cyl_between(bm_tip, (sx - 0.022, 0.04, 0.12), (sx + 0.022, 0.04, 0.12), 0.125, 0.125, 16, m_idx["ti_cable"], (0.05, 0.05, 0.95, 0.34))
    add_cyl_between(bm_tip, (-0.15, 0.04, 0.12), (+0.15, 0.04, 0.12), 0.024, 0.024, 10, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))
    # Upper tension-tendon lug + slim amber aviation tip strobe (top at local y = +0.32 -> world Y = 8.40 m!)
    add_box(bm_tip, (0.0, 0.23, -0.02), (0.10, 0.10, 0.10), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), bevel=0.006)
    add_cyl_between(bm_tip, (0.0, 0.27, 0.08), (0.0, 0.32, 0.08), 0.024, 0.020, 10, m_idx["beacon"], (0.1, 0.1, 0.9, 0.9))

    tip_obj = finalize_mesh_obj(
        "HoistSheave_Tip", bm_tip, mat_list, elbow_obj, (0.0, -0.10, 6.80), geuler_yxz(TIP_COUNTER_PITCH_DEG, 0.0, 0.0)
    )
    make_empty("Anchor_TipSheave", tip_obj, (0.0, 0.23, -0.02))

    # =========================================================================
    # HoistCable_Mesh — Scalable Twin Braided Stainless Hoist Wire Ropes
    #   Origin at (0, 0.04, 0.12) local to HoistSheave_Tip (exact 9.00 m reach!).
    #   Unit-friendly drop: built from y=0.0 down to y=-2.65 m (scales cleanly in Y when raising/lowering!)
    # =========================================================================
    HOIST_DROP = 2.65  # puts Hook Block at y = 8.12 - 2.65 = 5.47 m; max lift (drop=0.52) -> y = 7.60 m EXACT!
    bm_cable = bmesh.new()
    for sx in (-0.045, 0.045):
        add_cyl_between(bm_cable, (sx, 0.0, 0.0), (sx, -HOIST_DROP, 0.0), 0.011, 0.011, 8, m_idx["ti_cable"], (0.02, 0.02, 0.98, 0.34))
    finalize_mesh_obj("HoistCable_Mesh", bm_cable, mat_list, tip_obj, (0.0, 0.04, 0.12))

    # =========================================================================
    # HookSpreader — 4.40 m Twin-Lug Aluminum Spreader Bar + Separately Stowable HookBlock & BridleSlings!
    #   Origin of HookSpreader sits right at the Spreader Bar centerline (y = 0.04 - HOIST_DROP - 1.18),
    #   so in Stowed Transit Mode HookSpreader tucks flat at y=1.08 m (4.40 m along Z), BridleSlings hides,
    #   and HookBlock stows compactly at y <= 1.38 m -> EXACT <= 1.44 m STOWED HEIGHT!
    # =========================================================================
    spreader_drop_from_hook = 1.18
    bm_sp = bmesh.new()
    # --- 4.40 m Twin-Lug Aerospace Aluminum I-Beam Spreader Bar (x in [-2.20, +2.20] EXACT!) ---
    add_box(bm_sp, (0.0, +0.075, 0.0), (4.24, 0.028, 0.16), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.004)
    add_box(bm_sp, (0.0, -0.075, 0.0), (4.24, 0.028, 0.16), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.004)
    add_box(bm_sp, (0.0, 0.0, 0.0), (4.20, 0.13, 0.036), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    for rib_x in (-1.75, -1.30, -0.85, -0.42, 0.0, 0.42, 0.85, 1.30, 1.75):
        add_box(bm_sp, (rib_x, 0.0, 0.0), (0.022, 0.128, 0.145), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95))
    # Central spreader load-cell placard plate (Ochre Zone 2!)
    add_box(bm_sp, (0.0, 0.0, 0.0), (0.62, 0.11, 0.155), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), bevel=0.005)
    add_stencil_quad(bm_sp, (-0.30, -0.05, 0.079), (+0.30, -0.05, 0.079), (+0.30, +0.05, 0.079), (-0.30, +0.05, 0.079), m_idx["ochre"], (0.03, 0.315, 0.97, 0.71))
    add_stencil_quad(bm_sp, (+0.30, -0.05, -0.079), (-0.30, -0.05, -0.079), (-0.30, +0.05, -0.079), (+0.30, +0.05, -0.079), m_idx["ochre"], (0.03, 0.315, 0.97, 0.71))

    # Muted Safety-Ochre Heavy End Collars + Forged Twin Lifting Shackles at EXACT x = ±2.20 m!
    for sx in (-1.0, 1.0):
        add_box(bm_sp, (sx * 2.13, 0.0, 0.0), (0.24, 0.20, 0.20), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), bevel=0.012)
        add_box(bm_sp, (sx * 2.04, +0.12, 0.0), (0.08, 0.09, 0.04), m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
        for dz_s in (-0.045, 0.045):
            add_box(bm_sp, (sx * 2.20, -0.16, dz_s), (0.06, 0.16, 0.026), m_idx["gunmetal"], (0.55, 0.05, 0.95, 0.45), bevel=0.004)
        add_cyl_between(bm_sp, (sx * 2.20, -0.21, -0.075), (sx * 2.20, -0.21, +0.075), 0.018, 0.018, 8, m_idx["ochre"], (0.05, 0.04, 0.95, 0.24))

    spreader_obj = finalize_mesh_obj("HookSpreader", bm_sp, mat_list, tip_obj, (0.0, 0.04 - HOIST_DROP - spreader_drop_from_hook, 0.12))
    # Exact PayloadAttach_Socket centered beneath twin shackles!
    make_empty("PayloadAttach_Socket", spreader_obj, (0.0, -0.22, 0.0))

    # Separate BridleSlings_Mesh child (hides cleanly when coiled for Stowed Transit Mode!)
    bm_br = bmesh.new()
    for sx in (-1.0, 1.0):
        add_cyl_between(bm_br, (sx * 0.05, spreader_drop_from_hook - 0.35, 0.0), (sx * 2.04, +0.10, 0.0), 0.012, 0.012, 8, m_idx["ti_cable"], (0.02, 0.02, 0.98, 0.34))
        add_cyl_between(bm_br, (sx * 1.94, +0.14, 0.0), (sx * 2.06, +0.09, 0.0), 0.024, 0.024, 8, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
    finalize_mesh_obj("BridleSlings_Mesh", bm_br, mat_list, spreader_obj, (0.0, 0.0, 0.0))

    # Separate Double-Sheave HookBlock child (stows compactly beside tip sheave in Stowed Transit Mode!)
    bm_hb = bmesh.new()
    add_box(bm_hb, (0.0, -0.02, 0.0), (0.20, 0.32, 0.28), m_idx["ochre"], (0.05, 0.04, 0.95, 0.24), bevel=0.018)
    add_stencil_quad(bm_hb, (-0.09, -0.15, 0.142), (+0.09, -0.15, 0.142), (+0.09, 0.11, 0.142), (-0.09, 0.11, 0.142), m_idx["ochre"], (0.03, 0.315, 0.97, 0.71))
    add_stencil_quad(bm_hb, (+0.09, -0.15, -0.142), (-0.09, -0.15, -0.142), (-0.09, 0.11, -0.142), (+0.09, 0.11, -0.142), m_idx["ochre"], (0.03, 0.315, 0.97, 0.71))
    add_cyl_between(bm_hb, (-0.12, -0.02, 0.0), (+0.12, -0.02, 0.0), 0.028, 0.028, 10, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
    add_cyl_between(bm_hb, (0.0, -0.18, 0.0), (0.0, -0.32, 0.0), 0.032, 0.028, 10, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
    add_box(bm_hb, (0.0, -0.35, 0.0), (0.14, 0.10, 0.07), m_idx["al7075"], (0.05, 0.45, 0.95, 0.95), bevel=0.012)
    finalize_mesh_obj("HookBlock", bm_hb, mat_list, spreader_obj, (0.0, spreader_drop_from_hook, 0.0))

    # =========================================================================
    # DYNAMIC BRAIDED STAINLESS TENSION TENDONS (Winch->Kingpost->ElbowHorn->TipSheave)
    #   Built as clean unit-length (+Z = 1.0 m) dual-cable meshes oriented/scaled dynamically
    #   between the exact evaluated anchor world positions so ZERO floating or misaligned cables exist!
    # =========================================================================
    bpy.context.view_layer.update()

    def _world_to_waist_g(obj_name: str) -> Vector:
        """Evaluates an anchor's exact position in LSMS_Waist_Yaw local Godot space."""
        o = bpy.data.objects[obj_name]
        p_w = waist_obj.matrix_world.inverted() @ o.matrix_world.translation
        # Blender local -> Godot local: (bx, bz, -by)
        return Vector((p_w.x, p_w.z, -p_w.y))

    p_winch = _world_to_waist_g("Anchor_WinchRear")
    p_kp = _world_to_waist_g("Anchor_KingpostTip")
    p_horn = _world_to_waist_g("Anchor_ElbowHorn")
    p_tip = _world_to_waist_g("Anchor_TipSheave")

    def _build_tendon(name: str, p0: Vector, p1: Vector, spread_x: float = 0.036):
        diff = p1 - p0
        length = diff.length
        yaw_d = math.degrees(math.atan2(diff.x, diff.z))
        horiz = math.hypot(diff.x, diff.z)
        pitch_d = -math.degrees(math.atan2(diff.y, horiz))

        bm_t = bmesh.new()
        # Unit-Z dual braided stainless wire ropes (z = 0.0 -> 1.0) so Godot scales Z directly to length!
        for sx in (-spread_x, spread_x):
            add_cyl_between(bm_t, (sx, 0.0, 0.0), (sx, 0.0, 1.0), 0.0085, 0.0085, 6, m_idx["ti_cable"], (0.02, 0.02, 0.98, 0.34))
            # Swaged aluminum turnbuckle sleeves near ends
            add_cyl_between(bm_t, (sx, 0.0, 0.0), (sx, 0.0, 0.05), 0.015, 0.015, 6, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))
            add_cyl_between(bm_t, (sx, 0.0, 0.95), (sx, 0.0, 1.0), 0.015, 0.015, 6, m_idx["al7075"], (0.05, 0.5, 0.95, 0.95))

        t_obj = finalize_mesh_obj(name, bm_t, mat_list, waist_obj, (p0.x, p0.y, p0.z), geuler_yxz(pitch_d, yaw_d, 0.0))
        # Scale along local Godot Z (which is Blender Y!)
        t_obj.scale = Vector((1.0, length, 1.0))
        return t_obj

    _build_tendon("Tendon_Winch_To_Kingpost", p_winch, p_kp, spread_x=0.040)
    _build_tendon("Tendon_Kingpost_To_Elbow", p_kp, p_horn, spread_x=0.040)
    _build_tendon("Tendon_Elbow_To_Tip", p_horn, p_tip, spread_x=0.036)

    # =========================================================================
    # VERIFY EXACT METRICS (TRIS, MATERIALS, WORLD BOUNDING BOX, PIVOTS)
    # =========================================================================
    bpy.context.view_layer.update()
    total_tris = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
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

    tip_w = bpy.data.objects["HoistSheave_Tip"].matrix_world.translation
    sp_w = bpy.data.objects["HookSpreader"].matrix_world.translation
    sock_w = bpy.data.objects["PayloadAttach_Socket"].matrix_world.translation

    manifest = {
        "asset": "CON-ROOF-01",
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "deployed_bounds_godot": {
            "min": [round(x, 4) for x in g_min],
            "max": [round(x, 4) for x in g_max],
            "size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        },
        "key_world_positions_deployed": {
            "HoistSheave_Tip": [round(tip_w.x, 4), round(tip_w.z, 4), round(-tip_w.y, 4)],
            "HookSpreader": [round(sp_w.x, 4), round(sp_w.z, 4), round(-sp_w.y, 4)],
            "PayloadAttach_Socket": [round(sock_w.x, 4), round(sock_w.z, 4), round(-sock_w.y, 4)],
        },
        "outrigger_deployed": {
            k: {
                "yaw_deg": round(v["deployed_yaw_deg"], 2),
                "pitch_deg": round(v["deployed_pitch_deg"], 2),
                "len": round(v["deployed_len"], 4),
            }
            for k, v in outrigger_meta.items()
        },
        "stowed_pose_spec": {
            "description": "Mode A Stowed Transit (<= 4.60 x 2.70 x 1.44 m, zero clipping)",
            "ISRU_BallastTray_Low": {"pos": [0.0, -0.07, -1.78], "ballast_fill_visible": False},
            "Kingpost_Strut_Pitch": {"rot_x_deg": -180.0, "Kingpost_Sheave_Head_pos_z": 0.0},
            "LSMS_Shoulder_Pitch": {
                "rot_x_deg": 0.0,
                "LSMS_Shoulder_MidStage_pos_z": -0.06,
                "LSMS_Shoulder_InnerStage_pos_z": -0.10,
            },
            "LSMS_Elbow_Pitch": {
                "pos": [0.0, 0.08, 1.88],
                "rot_x_deg": -180.0,
                "Elbow_Spreader_Horn_rot_x_deg": 92.0,
                "LSMS_Forearm_InnerStage_pos_z": 0.02,
            },
            "HoistSheave_Tip": {"pos": [0.0, -0.05, 3.90], "rot_x_deg": 180.0},
            "HookSpreader": {
                "pos": [0.32, 0.03, 1.72],
                "rot_y_deg": 90.0,
                "BridleSlings_Mesh_visible": False,
                "HookBlock_pos": [-1.25, 0.14, 0.08],
                "HookBlock_rot_deg": [0.0, 0.0, 90.0],
            },
            "Outriggers": {
                "Outrigger_FL": {"yaw_deg": -174.0, "pitch_deg": -16.0, "inner_pos_z": 0.76},
                "Outrigger_FR": {"yaw_deg": 174.0, "pitch_deg": -16.0, "inner_pos_z": 0.76},
                "Outrigger_RL": {"yaw_deg": -6.0, "pitch_deg": -16.0, "inner_pos_z": 0.76},
                "Outrigger_RR": {"yaw_deg": 6.0, "pitch_deg": -16.0, "inner_pos_z": 0.76},
            },
        },
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print("=" * 72)
    print(f"[CON-ROOF-01] TOTAL TRIS: {total_tris:,} (budget <= 35,000)")
    print(f"[CON-ROOF-01] MATERIALS : {len(used_mats)} (budget <= 10): {sorted(used_mats)}")
    print(f"[CON-ROOF-01] DEPLOYED BOUNDS (Godot XYZ): min={manifest['deployed_bounds_godot']['min']} max={manifest['deployed_bounds_godot']['max']}")
    print(f"[CON-ROOF-01] TIP WORLD (Godot XYZ): {manifest['key_world_positions_deployed']['HoistSheave_Tip']}")
    print("=" * 72)

    # Export self-contained GLB (Y-up, normals, UVs, materials, full transform hierarchy!)
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_yup=True,
        export_apply=False,  # MUST keep articulated node pivots intact!
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_extras=True,
    )
    print(f"[CON-ROOF-01] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    build_con_roof_01()
