"""
H1 B1 — Nadya Koroleva (Lead Structural Builder & Acting Station Superintendent)
Bespoke Museum-Grade Blender 5.3.1 Procedural Prop Pack & 2K PBR Exporter (100% Pure Gemini Neon).

Produces:
  - game/assets/props/berths/berth_h1_b1_nadya_props.glb
      <= 12,000 tris total, 6 packed PBR materials (Albedo + ORM + OpenGL Normal), ZERO extra lights.

Named Root Objects (Godot 4.8 Forward+ coords via export_yup=True: +X right, +Y up, +Z forward):
  1. WallArt_South_CyrillicBlueprint  (0.96 x 0.54 m, backplane z=0.0 facing +Z)
  2. WallArt_North_SiberianBridge     (0.58 x 0.40 m, backplane z=0.0 facing +Z, taped brass "ОБЬ · 2029")
  3. DeskProp_PlumbBobTray            (y_min=0.0, riveted lander-Al tray, solid-brass plumb-bob, twine spool, protractor, red grease-pencil)
  4. DeskProp_CalipersAndBinders      (y_min=0.0, stainless vernier calipers + 3 Meridian lease ring-binders + yellow sticky note)
  5. Caddy_WorkGlovesAndHardhat       (y_min=0.0, weathered slate hard-hat + pair of sculpted tan leather work gloves)
  6. DoorWall_CoatRack_Jacket         (backplane z=0.0 facing +Z, brushed-Al 2-peg rail + sculpted hanging quilted canvas shop jacket)
  7. ShelfTop_RolledPlans             (y_min=0.0, leather-strapped bundle of 5 rolled structural blueprints + steel tape measure)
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
REPO_ROOT = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol"
OUT_GLB = os.path.join(REPO_ROOT, r"game\assets\props\berths\berth_h1_b1_nadya_props.glb")
QA_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\berths_qa\h1_b1_nadya"
TEX_DIR = os.path.join(QA_DIR, "textures")
STENCIL_PS1 = os.path.join(TEX_DIR, "gen_nadya_textures.ps1")
STATS_JSON = os.path.join(QA_DIR, "prop_pack_stats.json")

os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS
#   Godot (gx, gy, gz) [+X right, +Y up, +Z forward]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def grot(x: float, y: float, z: float, yaw_deg: float = 0.0, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> tuple[float, float, float]:
    """Rotate a point (x, y, z) in Godot coordinates by YXZ Euler (degrees)."""
    v = Vector((x, y, z))
    # Apply roll (Z), pitch (X), yaw (Y)
    m = Matrix.Rotation(math.radians(yaw_deg), 3, "Y") @ Matrix.Rotation(math.radians(pitch_deg), 3, "X") @ Matrix.Rotation(math.radians(roll_deg), 3, "Z")
    r = m @ v
    return (r.x, r.y, r.z)


def px_uv(x0: float, y0: float, x1: float, y1: float, w: float = 2048.0, h: float = 2048.0) -> tuple[float, float, float, float]:
    """GDI+ pixel box (x0, y0_top, x1, y1_bot) -> Blender UV box (u0, v_bot, u1, v_top)."""
    return (x0 / w, 1.0 - y1 / h, x1 / w, 1.0 - y0 / h)


# ---------------------------------------------------------------------------
# FAST NUMPY PBR TEXTURE GENERATOR (2K GDI+ ART + PROCEDURAL PBR MAPS)
# ---------------------------------------------------------------------------
def _load_img_rgba(path: str, target_w: int = 0, target_h: int = 0) -> np.ndarray:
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


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Bottom-to-top height map -> OpenGL (+Y green up) tangent-space normal RGB [0..1]."""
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


def _ensure_gdi_textures() -> None:
    req = [
        "nadya_blueprint_2k.png",
        "nadya_bridge_2k.png",
        "nadya_metal_stencils_2k.png",
        "nadya_metal_height_2k.png",
        "nadya_binders_print_2k.png",
        "nadya_safety_shell_1k.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(STENCIL_PS1):
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", STENCIL_PS1], check=True)
    else:
        raise FileNotFoundError(f"Missing GDI+ stencil script at {STENCIL_PS1}")


def build_pbr_texture_suite() -> dict:
    """Synthesizes & packs EXACTLY 6 PBR texture suites (Albedo, ORM, OpenGL Normal)."""
    _ensure_gdi_textures()
    suite = {}
    mars_dust = np.array([0.52, 0.30, 0.20], dtype=np.float32)

    # -----------------------------------------------------------------------
    # 1. Mat_Nadya_Blueprint_2K (2048 x 1152 — Russian GOST Structural Blueprint)
    # -----------------------------------------------------------------------
    print("[PBR] 1/6 Mat_Nadya_Blueprint_2K...")
    bp_rgba = _load_img_rgba(os.path.join(TEX_DIR, "nadya_blueprint_2k.png"))
    h, w = bp_rgba.shape[0], bp_rgba.shape[1]
    paper_grain = _fbm_2d(h // 2, w // 2, 16, 4, seed=101)
    paper_grain = np.repeat(np.repeat(paper_grain, 2, axis=0), 2, axis=1)
    # Subtle fold crease height ridges at x=540, 1044, 1548 and y=576
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fold_h = np.zeros((h, w), dtype=np.float32)
    for fx in (540.0, 1044.0, 1548.0):
        fold_h += 0.25 * np.exp(-((xx - fx) / 7.0) ** 2)
    fold_h += 0.22 * np.exp(-((yy - (h - 576.0)) / 7.0) ** 2)
    h_bp = np.clip(0.5 + (paper_grain - 0.5) * 0.28 + fold_h * 0.55, 0.0, 1.0)
    alb_bp = np.clip(bp_rgba[:, :, :3] * (0.95 + 0.10 * paper_grain[:, :, None]), 0.0, 1.0)
    # Red grease pencil marks are slightly glossier wax (lower roughness ~0.46 vs matte paper 0.84)
    is_red_wax = ((alb_bp[:, :, 0] > 0.65) & (alb_bp[:, :, 1] < 0.38) & (alb_bp[:, :, 2] < 0.34)).astype(np.float32)
    ao_bp = np.clip(0.92 + 0.08 * paper_grain - fold_h * 0.12, 0.78, 1.0)
    rgh_bp = np.clip(0.84 - is_red_wax * 0.36 + (paper_grain - 0.5) * 0.08, 0.42, 0.94)
    met_bp = np.zeros((h, w), dtype=np.float32)
    orm_bp = np.stack((ao_bp, rgh_bp, met_bp), axis=-1)
    nrm_bp = _height_to_normal_gl(h_bp, strength=1.4)
    suite["blueprint"] = (
        _save_rgba_png(alb_bp, os.path.join(TEX_DIR, "pbr_blueprint_alb.png"), "sRGB"),
        _save_rgba_png(orm_bp, os.path.join(TEX_DIR, "pbr_blueprint_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_bp, os.path.join(TEX_DIR, "pbr_blueprint_nrm.png"), "Non-Color"),
    )
    del bp_rgba, paper_grain, fold_h, h_bp, alb_bp, orm_bp, nrm_bp, yy, xx

    # -----------------------------------------------------------------------
    # 2. Mat_Nadya_BridgeArt_2K (2048 x 1408 — Siberian Ob River Winter Bridge Print)
    # -----------------------------------------------------------------------
    print("[PBR] 2/6 Mat_Nadya_BridgeArt_2K...")
    br_rgba = _load_img_rgba(os.path.join(TEX_DIR, "nadya_bridge_2k.png"))
    h, w = br_rgba.shape[0], br_rgba.shape[1]
    rng_f = np.random.default_rng(2029)
    # Fine archival canvas/photo weave + subtle organic film grain
    grain_lo = _fbm_2d(h // 4, w // 4, 12, 4, seed=209)
    grain_lo = np.repeat(np.repeat(grain_lo, 4, axis=0), 4, axis=1)
    film_g = (rng_f.random((h // 2, w // 2), dtype=np.float32) - 0.5) * 0.038
    film_g = np.repeat(np.repeat(film_g, 2, axis=0), 2, axis=1)
    alb_br = np.clip(br_rgba[:, :, :3] * (0.96 + 0.08 * grain_lo[:, :, None]) + film_g[:, :, None], 0.0, 1.0)
    # Archival fine-art matte photo paper finish (roughness ~0.58 avoids harsh overhead specular glare!)
    ao_br = np.ones((h, w), dtype=np.float32)
    rgh_br = np.clip(0.58 + (grain_lo - 0.5) * 0.08, 0.48, 0.68)
    met_br = np.zeros((h, w), dtype=np.float32)
    orm_br = np.stack((ao_br, rgh_br, met_br), axis=-1)
    nrm_br = _height_to_normal_gl(grain_lo * 0.35 + 0.5, strength=0.65)
    suite["bridge"] = (
        _save_rgba_png(alb_br, os.path.join(TEX_DIR, "pbr_bridge_alb.png"), "sRGB"),
        _save_rgba_png(orm_br, os.path.join(TEX_DIR, "pbr_bridge_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_br, os.path.join(TEX_DIR, "pbr_bridge_nrm.png"), "Non-Color"),
    )
    del br_rgba, grain_lo, film_g, alb_br, orm_br, nrm_br

    # -----------------------------------------------------------------------
    # 3. Mat_Nadya_MachinedMetal_2K (2048 x 2048 4-Quadrant Precision Metal Atlas)
    #    TL (U 0..0.5, V 0.5..1.0): Brushed & hammered salvaged lander-aluminum
    #    TR (U 0.5..1.0, V 0.5..1.0): Solid heirloom machined brass + "ОБЬ · 2029" + knurling
    #    BL (U 0..0.5, V 0..0.5): Brushed stainless steel + etched caliper & protractor scales
    #    BR (U 0.5..1.0, V 0..0.5): Dark gunmetal anodized steel & chrome magnets
    # -----------------------------------------------------------------------
    print("[PBR] 3/6 Mat_Nadya_MachinedMetal_2K...")
    sz = 2048
    m_st = _load_img_rgba(os.path.join(TEX_DIR, "nadya_metal_stencils_2k.png"), sz, sz)
    m_ht = _load_img_rgba(os.path.join(TEX_DIR, "nadya_metal_height_2k.png"), sz, sz)[:, :, 0]
    n_lo = _fbm_2d(512, 512, 10, 4, seed=303)
    n_lo = np.repeat(np.repeat(n_lo, 4, axis=0), 4, axis=1)
    # Anisotropic horizontal brushed metal micro-streaks
    brush_x = _tile_noise_2d(sz // 2, 128, 256, 8, seed=307)
    brush_x = np.repeat(np.repeat(brush_x, 2, axis=0), 16, axis=1)

    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
    # Note: row 0 = V=0 (BOTTOM: BL/BR), row sz-1 = V=1 (TOP: TL/TR)!
    is_top = (yy >= 0.5).astype(np.float32)
    is_right = (xx >= 0.5).astype(np.float32)
    w_tl = is_top * (1.0 - is_right)       # Hammered/brushed Al
    w_tr = is_top * is_right               # Solid heirloom brass
    w_bl = (1.0 - is_top) * (1.0 - is_right)  # Brushed stainless steel
    w_br = (1.0 - is_top) * is_right       # Gunmetal / chrome

    # Base metal albedos
    al_c = np.array([0.74, 0.76, 0.79], dtype=np.float32)[None, None, :] * (0.90 + 0.16 * brush_x[:, :, None])
    br_c = np.array([0.84, 0.67, 0.30], dtype=np.float32)[None, None, :] * (0.88 + 0.18 * n_lo[:, :, None])
    ss_c = np.array([0.78, 0.80, 0.82], dtype=np.float32)[None, None, :] * (0.92 + 0.12 * brush_x[:, :, None])
    # BR split: upper half chrome (V 0.25..0.50), lower half dark gunmetal (V 0.0..0.25)
    is_chrome = ((yy >= 0.25) & (yy < 0.50) & (xx >= 0.50)).astype(np.float32)
    gm_c = (
        np.array([0.22, 0.24, 0.27], dtype=np.float32)[None, None, :] * (1.0 - is_chrome[:, :, None])
        + np.array([0.86, 0.88, 0.91], dtype=np.float32)[None, None, :] * is_chrome[:, :, None]
    ) * (0.92 + 0.12 * n_lo[:, :, None])

    alb_m = (
        al_c * w_tl[:, :, None]
        + br_c * w_tr[:, :, None]
        + ss_c * w_bl[:, :, None]
        + gm_c * w_br[:, :, None]
    )
    alb_m = _alpha_over(alb_m, m_st)

    # Etched/oxidized ink drops metallic and raises roughness
    etch_a = m_st[:, :, 3]
    h_m = np.clip(m_ht * 0.78 + brush_x * 0.14 + n_lo * 0.08, 0.0, 1.0)
    ao_m = np.clip(0.76 + 0.24 * m_ht - etch_a * 0.18, 0.45, 1.0)
    rgh_base = (
        0.34 * w_tl + 0.26 * w_tr + 0.28 * w_bl
        + (0.38 * (1.0 - is_chrome) + 0.14 * is_chrome) * w_br
        + (n_lo - 0.5) * 0.10
    )
    rgh_m = np.clip(rgh_base * (1.0 - etch_a * 0.4) + 0.72 * etch_a, 0.12, 0.88)
    met_base = 0.88 * w_tl + 0.92 * w_tr + 0.90 * w_bl + (0.78 * (1.0 - is_chrome) + 0.96 * is_chrome) * w_br
    met_m = np.clip(met_base * (1.0 - etch_a * 0.82), 0.08, 0.96)
    orm_m = np.stack((ao_m, rgh_m, met_m), axis=-1)
    nrm_m = _height_to_normal_gl(h_m, strength=2.6)
    suite["metal"] = (
        _save_rgba_png(alb_m, os.path.join(TEX_DIR, "pbr_metal_alb.png"), "sRGB"),
        _save_rgba_png(orm_m, os.path.join(TEX_DIR, "pbr_metal_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_m, os.path.join(TEX_DIR, "pbr_metal_nrm.png"), "Non-Color"),
    )
    del m_st, m_ht, n_lo, brush_x, alb_m, orm_m, nrm_m, h_m

    # -----------------------------------------------------------------------
    # 4. Mat_Nadya_CanvasLeather_2K (2048 x 2048 4-Quadrant Organic Craft Atlas)
    #    TL (U 0..0.5, V 0.5..1.0): Waxed slate-olive diamond-quilted shop canvas
    #    TR (U 0.5..1.0, V 0.5..1.0): Scuffed tan full-grain work-glove leather
    #    BL (U 0..0.5, V 0..0.5): Espresso bridle leather (left) + braided twine (right)
    #    BR (U 0.5..1.0, V 0..0.5): Satin dark walnut wood grain (bridge frame!)
    # -----------------------------------------------------------------------
    print("[PBR] 4/6 Mat_Nadya_CanvasLeather_2K...")
    n_c = _fbm_2d(512, 512, 12, 4, seed=401)
    n_c = np.repeat(np.repeat(n_c, 4, axis=0), 4, axis=1)
    n_fine = _fbm_2d(512, 512, 32, 3, seed=409)
    n_fine = np.repeat(np.repeat(n_fine, 4, axis=0), 4, axis=1)

    # TL: Diamond-quilted waxed canvas (charcoal-olive Russian builder's vest!)
    q1 = np.abs(np.sin((xx * 24.0 + yy * 24.0) * math.pi))
    q2 = np.abs(np.sin((xx * 24.0 - yy * 24.0) * math.pi))
    quilt_puff = np.minimum(np.power(q1, 0.32), np.power(q2, 0.32))
    weave = 0.5 + 0.25 * np.sin(xx * 420.0 * math.pi) + 0.25 * np.sin(yy * 420.0 * math.pi)
    h_tl = np.clip(quilt_puff * 0.72 + weave * 0.14 + n_c * 0.14, 0.0, 1.0)
    canvas_base = np.array([0.21, 0.24, 0.22], dtype=np.float32)[None, None, :]
    canvas_hi = np.array([0.28, 0.31, 0.28], dtype=np.float32)[None, None, :]
    alb_tl = canvas_base * (1.0 - quilt_puff[:, :, None] * 0.45) + canvas_hi * (quilt_puff[:, :, None] * 0.45)
    # Subtle Mars dust patina in folds
    dust_tl = np.clip((1.0 - quilt_puff) * 0.32 + (n_c - 0.5) * 0.18, 0.0, 0.35)
    alb_tl = alb_tl * (1.0 - dust_tl[:, :, None]) + mars_dust[None, None, :] * dust_tl[:, :, None]

    # TR: Scuffed molded tan work-glove leather
    h_tr = np.clip(0.55 + (n_fine - 0.5) * 0.42 + (n_c - 0.5) * 0.28, 0.0, 1.0)
    tan_lo = np.array([0.46, 0.30, 0.16], dtype=np.float32)[None, None, :]
    tan_hi = np.array([0.68, 0.48, 0.27], dtype=np.float32)[None, None, :]
    scuff = np.clip((n_c - 0.42) * 1.8, 0.0, 1.0)
    alb_tr = tan_lo * (1.0 - scuff[:, :, None]) + tan_hi * scuff[:, :, None]
    alb_tr = alb_tr * (0.90 + 0.18 * n_fine[:, :, None])

    # BL: Espresso stitched bridle leather (U 0..0.25) + braided hemp/cotton plumb-line twine (U 0.25..0.50)
    is_twine = ((yy < 0.5) & (xx >= 0.25) & (xx < 0.50)).astype(np.float32)
    tw_strand = 0.5 + 0.5 * np.sin((yy * 130.0 + xx * 48.0) * math.pi)
    tw_wrap = 0.5 + 0.5 * np.sin(yy * 180.0 * math.pi)
    h_bl_leath = np.clip(0.5 + (n_fine - 0.5) * 0.30, 0.0, 1.0)
    h_bl_twine = np.clip(0.35 + tw_wrap * 0.45 + tw_strand * 0.20, 0.0, 1.0)
    h_bl = h_bl_leath * (1.0 - is_twine) + h_bl_twine * is_twine
    alb_leath = np.array([0.19, 0.12, 0.08], dtype=np.float32)[None, None, :] * (0.86 + 0.26 * n_c[:, :, None])
    alb_twine = np.array([0.66, 0.57, 0.42], dtype=np.float32)[None, None, :] * (0.78 + 0.32 * tw_wrap[:, :, None])
    alb_bl = alb_leath * (1.0 - is_twine[:, :, None]) + alb_twine * is_twine[:, :, None]

    # BR: Rich satin dark-walnut wood grain (Siberian bridge gallery frame!)
    wood_ring = np.sin((yy * 38.0 + n_c * 4.5 + np.sin(xx * 8.0) * 0.6) * math.pi)
    wood_t = np.clip(0.5 + 0.5 * wood_ring, 0.0, 1.0)
    h_br = np.clip(0.5 + (wood_t - 0.5) * 0.22 + (n_fine - 0.5) * 0.12, 0.0, 1.0)
    wal_dk = np.array([0.14, 0.085, 0.055], dtype=np.float32)[None, None, :]
    wal_lt = np.array([0.30, 0.185, 0.115], dtype=np.float32)[None, None, :]
    alb_br = wal_dk * (1.0 - wood_t[:, :, None]) + wal_lt * wood_t[:, :, None]

    alb_cl = (
        alb_tl * w_tl[:, :, None]
        + alb_tr * w_tr[:, :, None]
        + alb_bl * w_bl[:, :, None]
        + alb_br * w_br[:, :, None]
    )
    h_cl = h_tl * w_tl + h_tr * w_tr + h_bl * w_bl + h_br * w_br
    ao_cl = np.clip(0.68 + 0.32 * h_cl, 0.52, 1.0)
    rgh_cl = np.clip(
        0.84 * w_tl + 0.68 * w_tr
        + (0.56 * (1.0 - is_twine) + 0.90 * is_twine) * w_bl
        + 0.38 * w_br + (n_c - 0.5) * 0.10,
        0.28, 0.96,
    )
    met_cl = np.zeros((sz, sz), dtype=np.float32)
    orm_cl = np.stack((ao_cl, rgh_cl, met_cl), axis=-1)
    nrm_cl = _height_to_normal_gl(h_cl, strength=2.8)
    suite["canvas_leather"] = (
        _save_rgba_png(alb_cl, os.path.join(TEX_DIR, "pbr_canvas_leather_alb.png"), "sRGB"),
        _save_rgba_png(orm_cl, os.path.join(TEX_DIR, "pbr_canvas_leather_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_cl, os.path.join(TEX_DIR, "pbr_canvas_leather_nrm.png"), "Non-Color"),
    )
    del alb_cl, orm_cl, nrm_cl, h_cl, n_c, n_fine

    # -----------------------------------------------------------------------
    # 5. Mat_Nadya_BindersPrint_2K (2048 x 2048 — Binders, Sticky Note, Rolled Plans, Tape Blade, Grease Pencil)
    # -----------------------------------------------------------------------
    print("[PBR] 5/6 Mat_Nadya_BindersPrint_2K...")
    bp2_rgba = _load_img_rgba(os.path.join(TEX_DIR, "nadya_binders_print_2k.png"), sz, sz)
    n_p = _fbm_2d(512, 512, 24, 3, seed=501)
    n_p = np.repeat(np.repeat(n_p, 4, axis=0), 4, axis=1)
    alb_bp2 = np.clip(bp2_rgba[:, :, :3] * (0.96 + 0.08 * n_p[:, :, None]), 0.0, 1.0)
    # BR upper (V 0.278..0.50, U 0.5..1.0) is painted yellow steel tape blade (semi-metallic & glossy!)
    is_blade = ((yy >= 0.277) & (yy < 0.50) & (xx >= 0.50)).astype(np.float32)
    # TL (V 0.5..1.0, U 0..0.5) is textured buckram binder vinyl/cloth (roughness ~0.62)
    # TR (V 0.5..1.0, U 0.5..1.0) is matte sticky note paper (roughness ~0.88)
    rgh_bp2 = np.clip(
        0.64 * w_tl + 0.88 * w_tr + 0.84 * w_bl
        + (0.34 * is_blade + 0.54 * (1.0 - is_blade)) * w_br
        + (n_p - 0.5) * 0.08,
        0.26, 0.94,
    )
    met_bp2 = np.clip(0.35 * is_blade, 0.0, 0.40)
    ao_bp2 = np.clip(0.92 + 0.08 * n_p, 0.84, 1.0)
    orm_bp2 = np.stack((ao_bp2, rgh_bp2, met_bp2), axis=-1)
    nrm_bp2 = _height_to_normal_gl(0.5 + (n_p - 0.5) * (0.45 * w_tl + 0.16 * (1.0 - w_tl)), strength=1.4)
    suite["binders_print"] = (
        _save_rgba_png(alb_bp2, os.path.join(TEX_DIR, "pbr_binders_print_alb.png"), "sRGB"),
        _save_rgba_png(orm_bp2, os.path.join(TEX_DIR, "pbr_binders_print_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_bp2, os.path.join(TEX_DIR, "pbr_binders_print_nrm.png"), "Non-Color"),
    )
    del bp2_rgba, alb_bp2, orm_bp2, nrm_bp2, n_p

    # -----------------------------------------------------------------------
    # 6. Mat_Nadya_SafetyShell_1K (1024 x 1024 — Weathered Hard-Hat + Surveyor Tape Casing)
    # -----------------------------------------------------------------------
    print("[PBR] 6/6 Mat_Nadya_SafetyShell_1K...")
    s1 = 1024
    sh_rgba = _load_img_rgba(os.path.join(TEX_DIR, "nadya_safety_shell_1k.png"), s1, s1)
    n_s = _fbm_2d(256, 256, 10, 4, seed=607)
    n_s = np.repeat(np.repeat(n_s, 4, axis=0), 4, axis=1)
    # Scuff streaks across hard-hat dome & tape measure shell
    scuff_s = np.clip((_tile_noise_2d(s1, s1, 48, 8, seed=613) - 0.78) * 4.5, 0.0, 1.0)
    yy1, xx1 = np.mgrid[0:s1, 0:s1].astype(np.float32) / float(s1)
    is_hat = (xx1 < 0.5).astype(np.float32)
    is_rubber = ((xx1 >= 0.5) & (yy1 < 0.47)).astype(np.float32)  # bottom half of right side is dark rubber grip!
    # Protect crisp badge areas from heavy scuffs
    in_badge = (
        ((xx1 > 0.10) & (xx1 < 0.40) & (yy1 > 0.57) & (yy1 < 0.84))
        | ((xx1 > 0.60) & (xx1 < 0.90) & (yy1 > 0.58) & (yy1 < 0.88))
    ).astype(np.float32)
    dust_s = np.clip((n_s - 0.48) * 0.72 * is_hat * (1.0 - in_badge), 0.0, 0.34)
    alb_s = sh_rgba[:, :, :3] * (0.94 + 0.10 * n_s[:, :, None])
    alb_s = alb_s * (1.0 - dust_s[:, :, None]) + mars_dust[None, None, :] * dust_s[:, :, None]
    alb_s = np.clip(alb_s + scuff_s[:, :, None] * 0.11 * (1.0 - in_badge[:, :, None]), 0.0, 1.0)
    rgh_s = np.clip(
        (0.42 * (1.0 - is_rubber) + 0.86 * is_rubber) + dust_s * 0.44 + scuff_s * 0.20,
        0.30, 0.94,
    )
    met_s = np.zeros((s1, s1), dtype=np.float32)
    ao_s = np.clip(0.90 + 0.10 * n_s, 0.80, 1.0)
    orm_s = np.stack((ao_s, rgh_s, met_s), axis=-1)
    nrm_s = _height_to_normal_gl(0.5 + (n_s - 0.5) * 0.25 - scuff_s * 0.28, strength=1.8)
    suite["safety_shell"] = (
        _save_rgba_png(alb_s, os.path.join(TEX_DIR, "pbr_safety_shell_alb.png"), "sRGB"),
        _save_rgba_png(orm_s, os.path.join(TEX_DIR, "pbr_safety_shell_orm.png"), "Non-Color"),
        _save_rgba_png(nrm_s, os.path.join(TEX_DIR, "pbr_safety_shell_nrm.png"), "Non-Color"),
    )
    return suite


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials(tex_suite: dict) -> tuple[list, dict]:
    """Creates EXACTLY 6 glTF-clean PBR materials (strictly <= 6 budget)."""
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

    mat_dict = {
        "blueprint": make_pbr("Mat_Nadya_Blueprint_2K", "blueprint", normal_str=0.65),
        "bridge": make_pbr("Mat_Nadya_BridgeArt_2K", "bridge", normal_str=0.35),
        "metal": make_pbr("Mat_Nadya_MachinedMetal_2K", "metal", normal_str=0.85),
        "canvas_leather": make_pbr("Mat_Nadya_CanvasLeather_2K", "canvas_leather", normal_str=0.95, double_sided=True),
        "binders_print": make_pbr("Mat_Nadya_BindersPrint_2K", "binders_print", normal_str=0.55, double_sided=True),
        "safety_shell": make_pbr("Mat_Nadya_SafetyShell_1K", "safety_shell", normal_str=0.75, double_sided=True),
    }
    keys = list(mat_dict.keys())
    mat_list = [mat_dict[k] for k in keys]
    m_idx = {k: i for i, k in enumerate(keys)}
    return mat_list, m_idx


# ---------------------------------------------------------------------------
# CLEAN BMESH GEOMETRY PRIMITIVES (ALL IN GODOT COORDS VIA gvec!)
# ---------------------------------------------------------------------------
def add_quad(bm, pts_g, uvs, mat_idx: int, smooth: bool = False):
    uv_layer = bm.loops.layers.uv.verify()
    vs = [bm.verts.new(gvec(*p)) for p in pts_g]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = smooth
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def add_box(
    bm,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    rot_yxz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
    face_uvs: dict | None = None,
    smooth: bool = False,
):
    """Box in Godot space (sx, sy, sz) with optional per-face UVs ('+z','-z','+y','-y','+x','-x') and bevel."""
    cx, cy, cz = center_g
    hx, hy, hz = size_g[0] * 0.5, size_g[1] * 0.5, size_g[2] * 0.5
    yaw, pitch, roll = rot_yxz_deg
    uv_layer = bm.loops.layers.uv.verify()

    def xf(lx, ly, lz):
        rx, ry, rz = grot(lx, ly, lz, yaw, pitch, roll)
        return gvec(cx + rx, cy + ry, cz + rz)

    # 8 corners
    c = {
        "lbf": bm.verts.new(xf(-hx, -hy, +hz)),
        "rbf": bm.verts.new(xf(+hx, -hy, +hz)),
        "rtf": bm.verts.new(xf(+hx, +hy, +hz)),
        "ltf": bm.verts.new(xf(-hx, +hy, +hz)),
        "lbb": bm.verts.new(xf(-hx, -hy, -hz)),
        "rbb": bm.verts.new(xf(+hx, -hy, -hz)),
        "rtb": bm.verts.new(xf(+hx, +hy, -hz)),
        "ltb": bm.verts.new(xf(-hx, +hy, -hz)),
    }
    # Winding verified so all face normals point strictly OUTWARD in Blender & Godot!
    faces_spec = [
        ("+z", (c["lbf"], c["rbf"], c["rtf"], c["ltf"])),
        ("-z", (c["rbb"], c["lbb"], c["ltb"], c["rtb"])),
        ("+y", (c["ltf"], c["rtf"], c["rtb"], c["ltb"])),
        ("-y", (c["lbb"], c["rbb"], c["rbf"], c["lbf"])),
        ("+x", (c["rbf"], c["rbb"], c["rtb"], c["rtf"])),
        ("-x", (c["lbb"], c["lbf"], c["ltf"], c["ltb"])),
    ]
    created_faces = []
    for key, vs in faces_spec:
        u0, v0, u1, v1 = (face_uvs[key] if (face_uvs and key in face_uvs) else uv_box)
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        f.smooth = smooth
        for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
            lp[uv_layer].uv = uv
        created_faces.append(f)

    if bevel > 0.0:
        edges = list({e for f in created_faces for e in f.edges})
        res = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        # Fix Blender bevel default UV=(0,0) & material_index=0 on newly generated bevel faces!
        u0, v0, u1, v1 = uv_box
        uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
        du, dv = (u1 - u0) * 0.04, (v1 - v0) * 0.04
        for bf in res.get("faces", []):
            bf.material_index = mat_idx
            bf.smooth = smooth
            for li, lp in enumerate(bf.loops):
                sx = -1.0 if (li % 4) in (0, 3) else 1.0
                sy = -1.0 if (li % 4) in (0, 1) else 1.0
                lp[uv_layer].uv = (uc + sx * du, vc + sy * dv)
    return created_faces


def add_lathe_y(
    bm,
    origin_g: tuple[float, float, float],
    profile_yr: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    rot_yxz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    cap_bottom: bool = True,
    cap_top: bool = True,
    smooth: bool = True,
    ring_uv_boxes: dict | None = None,
):
    """Revolves a (y, r) profile around local +Y axis in Godot space, then rotates & translates."""
    ox, oy, oz = origin_g
    yaw, pitch, roll = rot_yxz_deg
    uv_layer = bm.loops.layers.uv.verify()

    def xf(lx, ly, lz):
        rx, ry, rz = grot(lx, ly, lz, yaw, pitch, roll)
        return gvec(ox + rx, oy + ry, oz + rz)

    rings = []
    for y_val, r_val in profile_yr:
        ring = []
        r = max(r_val, 1e-5)
        for i in range(segs):
            ang = (i / float(segs)) * 2.0 * math.pi
            ring.append(bm.verts.new(xf(math.cos(ang) * r, y_val, math.sin(ang) * r)))
        rings.append(ring)

    n_rings = len(rings)
    for ri in range(n_rings - 1):
        ub = ring_uv_boxes[ri] if (ring_uv_boxes and ri in ring_uv_boxes) else uv_box
        u0, v0, u1, v1 = ub
        tv0 = v0 + (v1 - v0) * (ri / float(n_rings - 1)) if not (ring_uv_boxes and ri in ring_uv_boxes) else v0
        tv1 = v0 + (v1 - v0) * ((ri + 1) / float(n_rings - 1)) if not (ring_uv_boxes and ri in ring_uv_boxes) else v1
        for i in range(segs):
            ni = (i + 1) % segs
            tu0 = u0 + (u1 - u0) * (i / float(segs))
            tu1 = u0 + (u1 - u0) * ((i + 1) / float(segs))
            # Check normal outward:
            # At ang=0 (+X), next is +Z. In Blender gvec(x,y,z)=(x,-z,y):
            # v(i)->v(ni) is (0, -dz, 0); v(i)->v_up is (0, 0, +dy).
            # Cross(next_ring, next_ang) = (0,0,+dy) x (0,-dz,0) = (+dy*dz, 0, 0) = +X OUTWARD!
            # So face order (r0[i], r1[i], r1[ni], r0[ni]) has outward normal!
            f = bm.faces.new((rings[ri][i], rings[ri + 1][i], rings[ri + 1][ni], rings[ri][ni]))
            f.material_index = mat_idx
            f.smooth = smooth
            for lp, uv in zip(f.loops, ((tu0, tv0), (tu0, tv1), (tu1, tv1), (tu1, tv0))):
                lp[uv_layer].uv = uv

    u0, v0, u1, v1 = uv_box
    uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    ur, vr = (u1 - u0) * 0.42, (v1 - v0) * 0.42
    if cap_bottom and profile_yr[0][1] > 1e-4:
        vs = rings[0][:]  # normal -Y downward
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        f.smooth = False
        for i, lp in enumerate(f.loops):
            ang = (i / float(segs)) * 2.0 * math.pi
            lp[uv_layer].uv = (uc + math.cos(ang) * ur, vc + math.sin(ang) * vr)
    if cap_top and profile_yr[-1][1] > 1e-4:
        vs = list(reversed(rings[-1]))  # normal +Y upward
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        f.smooth = False
        for i, lp in enumerate(f.loops):
            ang = (i / float(segs)) * 2.0 * math.pi
            lp[uv_layer].uv = (uc + math.cos(ang) * ur, vc + math.sin(ang) * vr)


def add_tube(
    bm,
    pts_g: list[tuple[float, float, float]],
    radii: list[float] | float,
    segs: int,
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    cap_start: bool = True,
    cap_end: bool = True,
    smooth: bool = True,
):
    """Sweeps a smooth circular tube along a 3D Godot polyline."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    n = len(pts_g)
    r_list = [radii] * n if isinstance(radii, (int, float)) else radii
    pvecs = [gvec(*p) for p in pts_g]

    rings = []
    prev_n = None
    for i in range(n):
        if i == 0:
            tang = (pvecs[1] - pvecs[0]).normalized()
        elif i == n - 1:
            tang = (pvecs[-1] - pvecs[-2]).normalized()
        else:
            tang = (pvecs[i + 1] - pvecs[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        if prev_n is None:
            up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
            nrm = tang.cross(up_ref).normalized()
        else:
            nrm = prev_n - tang * prev_n.dot(tang)
            if nrm.length < 1e-6:
                up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
                nrm = tang.cross(up_ref).normalized()
            else:
                nrm.normalize()
        binrm = tang.cross(nrm).normalized()
        prev_n = nrm
        r = r_list[i]
        ring = []
        for s in range(segs):
            ang = (s / float(segs)) * 2.0 * math.pi
            pt = pvecs[i] + (nrm * math.cos(ang) + binrm * math.sin(ang)) * r
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(n - 1):
        tv0 = v0 + (v1 - v0) * (i / float(n - 1))
        tv1 = v0 + (v1 - v0) * ((i + 1) / float(n - 1))
        for s in range(segs):
            ns = (s + 1) % segs
            tu0 = u0 + (u1 - u0) * (s / float(segs))
            tu1 = u0 + (u1 - u0) * ((s + 1) / float(segs))
            # tang x nrm = binrm -> increasing ang goes nrm->binrm; edge_ang x edge_tang = outward!
            f = bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
            f.material_index = mat_idx
            f.smooth = smooth
            for lp, uv in zip(f.loops, ((tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1))):
                lp[uv_layer].uv = uv

    uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    if cap_start:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        for lp in f.loops:
            lp[uv_layer].uv = (uc, vc)
    if cap_end:
        f = bm.faces.new(rings[-1][:])
        f.material_index = mat_idx
        for lp in f.loops:
            lp[uv_layer].uv = (uc, vc)


def add_loft(
    bm,
    rings_g: list[list[tuple[float, float, float]]],
    mat_idx: int,
    uv_box: tuple[float, float, float, float],
    closed_ring: bool = True,
    cap_start: bool = False,
    cap_end: bool = False,
    flip: bool = False,
    smooth: bool = True,
):
    """Lofts a sequence of equal-length Godot point rings with clean UVs."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    n_r = len(rings_g)
    n_s = len(rings_g[0])
    v_rings = [[bm.verts.new(gvec(*p)) for p in ring] for ring in rings_g]
    step_count = n_s if closed_ring else (n_s - 1)
    for ri in range(n_r - 1):
        tv0 = v0 + (v1 - v0) * (ri / float(n_r - 1))
        tv1 = v0 + (v1 - v0) * ((ri + 1) / float(n_r - 1))
        for si in range(step_count):
            nsi = (si + 1) % n_s
            tu0 = u0 + (u1 - u0) * (si / float(step_count))
            tu1 = u0 + (u1 - u0) * ((si + 1) / float(step_count))
            if not flip:
                vs = (v_rings[ri][si], v_rings[ri + 1][si], v_rings[ri + 1][nsi], v_rings[ri][nsi])
                uvs = ((tu0, tv0), (tu0, tv1), (tu1, tv1), (tu1, tv0))
            else:
                vs = (v_rings[ri][nsi], v_rings[ri + 1][nsi], v_rings[ri + 1][si], v_rings[ri][si])
                uvs = ((tu1, tv0), (tu1, tv1), (tu0, tv1), (tu0, tv0))
            f = bm.faces.new(vs)
            f.material_index = mat_idx
            f.smooth = smooth
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
    uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    if cap_start:
        vs = v_rings[0][:] if not flip else list(reversed(v_rings[0]))
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        for lp in f.loops:
            lp[uv_layer].uv = (uc, vc)
    if cap_end:
        vs = list(reversed(v_rings[-1])) if not flip else v_rings[-1][:]
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        for lp in f.loops:
            lp[uv_layer].uv = (uc, vc)


def finalize_prop_obj(name: str, bm: bmesh.types.BMesh, mat_list: list, snap_y_min: bool = False, snap_z_min: bool = False) -> bpy.types.Object:
    """Triangulates, optionally snaps exact y_min=0 or z_min=0 in Godot coords, strips unused mats."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]) if False else None
    bm.verts.ensure_lookup_table()
    if snap_y_min and len(bm.verts) > 0:
        # Godot Y == Blender Z!
        min_bz = min(v.co.z for v in bm.verts)
        if abs(min_bz) > 1e-6:
            for v in bm.verts:
                v.co.z -= min_bz
    if snap_z_min and len(bm.verts) > 0:
        # Godot Z == -Blender Y -> min Godot Z == -max Blender Y!
        max_by = max(v.co.y for v in bm.verts)
        if abs(max_by) > 1e-6:
            for v in bm.verts:
                v.co.y -= max_by

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    used_indices = sorted({p.material_index for p in mesh.polygons})
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for oi in used_indices:
        mesh.materials.append(mat_list[oi])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    return obj


# ---------------------------------------------------------------------------
# UV SHORTCUTS FOR OUR 6 ATLAS MATERIALS
# ---------------------------------------------------------------------------
# Mat_Nadya_MachinedMetal_2K (2048x2048):
UV_AL_CLEAN   = (0.02, 0.52, 0.48, 0.98)                       # TL hammered/brushed Al
UV_BRASS_RAW  = px_uv(1080, 430, 1980, 500, 2048, 2048)        # TR smooth turned brass strip
UV_BRASS_KNRL = px_uv(1040, 530, 2020, 1004, 2048, 2048)       # TR diamond knurling brass
UV_BRASS_OB   = px_uv(1060, 68, 2012, 412, 2048, 2048)         # TR engraved "ОБЬ · 2029" nameplate
UV_STEEL_RAW  = px_uv(560, 1180, 990, 1270, 2048, 2048)        # BL clean brushed stainless
UV_CALIPER_SC = px_uv(44, 1066, 960, 1252, 2048, 2048)         # BL etched caliper mm beam scale
UV_CALIPER_VN = px_uv(72, 1300, 860, 1420, 2048, 2048)         # BL vernier carriage sub-scale
UV_PROTRACTOR = px_uv(46, 1510, 978, 2000, 2048, 2048)         # BL semicircular protractor
UV_CHROME     = (0.54, 0.28, 0.96, 0.46)                       # BR upper chrome neodymium magnets
UV_GUNMETAL   = (0.54, 0.04, 0.96, 0.22)                       # BR lower dark anodized steel

# Mat_Nadya_CanvasLeather_2K (2048x2048):
UV_QUILT_CANV = (0.02, 0.52, 0.48, 0.98)                       # TL waxed quilted canvas
UV_TAN_LEATH  = (0.52, 0.52, 0.98, 0.98)                       # TR scuffed tan glove leather
UV_DARK_LEATH = (0.02, 0.02, 0.23, 0.48)                       # BL left espresso bridle leather
UV_TWINE      = (0.27, 0.02, 0.48, 0.48)                       # BL right braided twine
UV_WALNUT     = (0.52, 0.02, 0.98, 0.48)                       # BR dark walnut wood grain

# Mat_Nadya_BindersPrint_2K (2048x2048):
UV_BIND0_SPINE = px_uv(8, 12, 502, 330, 2048, 2048)            # Navy "MERIDIAN HQ — LEASES" spine
UV_BIND0_COVER = px_uv(520, 12, 1012, 330, 2048, 2048)         # Navy front cover
UV_BIND0_PLAIN = px_uv(12, 12, 32, 64, 2048, 2048)             # Navy solid buckram
UV_BIND1_SPINE = px_uv(8, 352, 502, 670, 2048, 2048)           # Charcoal "MERIDIAN HQ — PERMITS" spine
UV_BIND1_COVER = px_uv(520, 352, 1012, 670, 2048, 2048)        # Charcoal front cover
UV_BIND1_PLAIN = px_uv(12, 352, 32, 404, 2048, 2048)           # Charcoal solid buckram
UV_BIND2_SPINE = px_uv(8, 692, 502, 1010, 2048, 2048)          # Rust "ARCADIA OPS — STRUCTURAL" spine
UV_BIND2_COVER = px_uv(520, 692, 1012, 1010, 2048, 2048)       # Rust front cover
UV_BIND2_PLAIN = px_uv(12, 692, 32, 744, 2048, 2048)           # Rust solid buckram
UV_STICKY_NOTE = px_uv(1040, 16, 2032, 1008, 2048, 2048)       # TR "HQ WANTS 14 FORMS FOR ONE GASKET!!"
UV_ROLL_CREAM  = px_uv(16, 1040, 684, 1520, 2048, 2048)        # BL upper cream rolled plan
UV_ROLL_BLUE   = px_uv(16, 1552, 684, 2032, 2048, 2048)        # BL lower cyanotype rolled plan
UV_PAGES       = px_uv(716, 1040, 1008, 2032, 2048, 2048)      # BL right white stacked page edges
UV_TAPE_BLADE  = px_uv(1034, 1030, 2036, 1474, 2048, 2048)     # BR upper yellow steel tape blade
UV_PENCIL_BODY = px_uv(1040, 1500, 1628, 2030, 2048, 2048)     # BR lower red grease pencil wrap
UV_PENCIL_WOOD = px_uv(1660, 1520, 1828, 2020, 2048, 2048)     # BR lower cedar cone
UV_PENCIL_WAX  = px_uv(1860, 1520, 2030, 2020, 2048, 2048)     # BR lower red wax tip

# Mat_Nadya_SafetyShell_1K (1024x1024):
UV_HAT_SLATE   = px_uv(16, 16, 100, 740, 1024, 1024)           # Weathered dark-slate HDPE
UV_HAT_STRIPE  = px_uv(16, 788, 496, 846, 1024, 1024)          # Reflective safety-orange band
UV_HAT_BADGE   = px_uv(112, 174, 400, 424, 1024, 1024)         # Front superintendent emblem shield
UV_TAPE_ORANGE = px_uv(528, 16, 624, 520, 1024, 1024)          # Burnt-orange rugged tape housing
UV_TAPE_BADGE  = px_uv(630, 132, 906, 408, 1024, 1024)         # "5м × 19мм · ГОСТ 7502" badge
UV_TAPE_RUBBER = px_uv(528, 556, 1008, 1008, 1024, 1024)       # Dark knurled rubber bumper


# ---------------------------------------------------------------------------
# PROP 1: WallArt_South_CyrillicBlueprint (0.96 x 0.54 m, z_min=0.0 facing +Z)
# ---------------------------------------------------------------------------
def build_wall_art_blueprint(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_bp = m_idx["blueprint"]
    m_mt = m_idx["metal"]

    W, H = 0.960, 0.540
    # Brushed-aluminum magnetic drafting backing board (z: 0.000..0.009)
    add_box(bm, (0.0, 0.0, 0.0045), (W + 0.026, H + 0.022, 0.009), m_mt, UV_AL_CLEAN, bevel=0.0018)

    # Top & bottom extruded brushed-aluminum pin-bar clamping rails (z: 0.000..0.021)
    for sy in (-1.0, 1.0):
        ry = sy * (H * 0.5 + 0.011)
        add_box(bm, (0.0, ry, 0.0105), (W + 0.044, 0.022, 0.021), m_mt, UV_AL_CLEAN, bevel=0.0025)
        # 4 machined hex thumb-clamp bolts along each pin-bar!
        for bx in (-0.42, -0.14, 0.14, 0.42):
            add_lathe_y(
                bm, (bx, ry, 0.021),
                [(0.0, 0.0065), (0.005, 0.0065), (0.0065, 0.0048)],
                6, m_mt, UV_GUNMETAL, rot_yxz_deg=(0.0, 90.0, 0.0), smooth=False,
            )

    # Slim brushed-aluminum side edge guards
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (W * 0.5 + 0.010), 0.0, 0.008), (0.014, H + 0.004, 0.016), m_mt, UV_AL_CLEAN, bevel=0.0015)

    # Gently pinned 8x4 blueprint sheet mesh (subtle 1.6 mm realistic pinned-paper billow!)
    nx, ny = 8, 4
    grid_pts = []
    for iy in range(ny + 1):
        v = iy / float(ny)
        py = -H * 0.5 + v * H
        row = []
        for ix in range(nx + 1):
            u = ix / float(nx)
            px = -W * 0.5 + u * W
            # Pinned flat at edges, slight natural drafting-paper wave across center
            wave = 0.0016 * math.sin(u * math.pi) * math.sin(v * math.pi) * (0.75 + 0.25 * math.cos(u * 3.0 * math.pi))
            row.append((px, py, 0.0105 + wave))
        grid_pts.append(row)

    for iy in range(ny):
        for ix in range(nx):
            u0, u1 = ix / float(nx), (ix + 1) / float(nx)
            v0, v1 = iy / float(ny), (iy + 1) / float(ny)
            add_quad(
                bm,
                (grid_pts[iy][ix], grid_pts[iy][ix + 1], grid_pts[iy + 1][ix + 1], grid_pts[iy + 1][ix]),
                ((u0, v0), (u1, v0), (u1, v1), (u0, v1)),
                m_bp,
                smooth=True,
            )

    # 4 chrome neodymium corner magnets + 2 upper-mid retaining magnets!
    mag_coords = [
        (-W * 0.5 + 0.022, +H * 0.5 - 0.020),
        (+W * 0.5 - 0.022, +H * 0.5 - 0.020),
        (-W * 0.5 + 0.022, -H * 0.5 + 0.020),
        (+W * 0.5 - 0.022, -H * 0.5 + 0.020),
        (-0.16, +H * 0.5 - 0.018),
        (+0.16, +H * 0.5 - 0.018),
    ]
    for mx, my in mag_coords:
        add_lathe_y(
            bm, (mx, my, 0.011),
            [(0.0, 0.0085), (0.0065, 0.0085), (0.0080, 0.0065), (0.0082, 0.001)],
            12, m_mt, UV_CHROME, rot_yxz_deg=(0.0, 90.0, 0.0), smooth=True,
        )

    return finalize_prop_obj("WallArt_South_CyrillicBlueprint", bm, mat_list, snap_z_min=True)


# ---------------------------------------------------------------------------
# PROP 2: WallArt_North_SiberianBridge (0.58 x 0.40 m, z_min=0.0 facing +Z)
# ---------------------------------------------------------------------------
def build_wall_art_bridge(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_br = m_idx["bridge"]
    m_cl = m_idx["canvas_leather"]
    m_mt = m_idx["metal"]
    m_bp = m_idx["binders_print"]

    W, H = 0.580, 0.400
    fw = 0.032  # Walnut frame molding width
    fd = 0.028  # Walnut frame depth (z: 0.000..0.028)

    # Backing board flush at z=0.000..0.008
    add_box(bm, (0.0, 0.0, 0.004), (W - 0.012, H - 0.012, 0.008), m_cl, UV_DARK_LEATH)

    # 4 mitered-look dark walnut gallery frame rails (beveled step profile!)
    # Top & bottom horizontal rails
    for sy in (-1.0, 1.0):
        add_box(bm, (0.0, sy * (H * 0.5 - fw * 0.5), fd * 0.5), (W, fw, fd), m_cl, UV_WALNUT, bevel=0.003)
    # Left & right vertical rails
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (W * 0.5 - fw * 0.5), 0.0, fd * 0.5), (fw, H - fw * 2.0, fd), m_cl, UV_WALNUT, bevel=0.003)

    # Archival cream mat-board surround (4 strips framing the recessed print!)
    mat_w = 0.026
    in_w = W - fw * 2.0
    in_h = H - fw * 2.0
    art_w = in_w - mat_w * 2.0
    art_h = in_h - mat_w * 2.0
    uv_cream_mat = px_uv(730, 1050, 990, 1100, 2048, 2048)  # subtle warm archival off-white
    for sy in (-1.0, 1.0):
        add_box(bm, (0.0, sy * (in_h * 0.5 - mat_w * 0.5), 0.0135), (in_w, mat_w, 0.003), m_bp, uv_cream_mat)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (in_w * 0.5 - mat_w * 0.5), 0.0, 0.0135), (mat_w, art_h, 0.003), m_bp, uv_cream_mat)

    # Hero Siberian Winter Bridge print recessed cleanly inside the mat window (z = 0.0125)
    # Crop outer 3% so no vignette ellipse corner artifacts ever appear!
    add_quad(
        bm,
        ((-art_w * 0.5, -art_h * 0.5, 0.0125), (+art_w * 0.5, -art_h * 0.5, 0.0125),
         (+art_w * 0.5, +art_h * 0.5, 0.0125), (-art_w * 0.5, +art_h * 0.5, 0.0125)),
        ((0.035, 0.035), (0.965, 0.035), (0.965, 0.965), (0.035, 0.965)),
        m_br,
        smooth=False,
    )

    # Small taped Cyrillic engraved brass nameplate "ОБЬ · 2029" on lower-right walnut frame rail!
    np_x, np_y, np_z = +0.160, -(H * 0.5 - fw * 0.5), fd + 0.0018
    add_box(
        bm, (np_x, np_y, np_z), (0.114, 0.034, 0.0032),
        m_mt, UV_BRASS_RAW, rot_yxz_deg=(0.0, 0.0, -1.4),
        face_uvs={"+z": UV_BRASS_OB}, bevel=0.0005,
    )
    # Two subtle muted-cream drafting-tape strips gripping ONLY the outer ends so "ОБЬ · 2029" is 100% legible!
    uv_tape = px_uv(740, 1060, 960, 1110, 2048, 2048)  # authentic off-white matte drafting tape (NOT yellow!)
    add_box(bm, (np_x - 0.058, np_y + 0.003, np_z + 0.0016), (0.013, 0.036, 0.0009), m_bp, uv_tape, rot_yxz_deg=(0.0, 0.0, 22.0))
    add_box(bm, (np_x + 0.058, np_y - 0.002, np_z + 0.0016), (0.013, 0.036, 0.0009), m_bp, uv_tape, rot_yxz_deg=(0.0, 0.0, -24.0))

    return finalize_prop_obj("WallArt_North_SiberianBridge", bm, mat_list, snap_z_min=True)


# ---------------------------------------------------------------------------
# PROP 3: DeskProp_PlumbBobTray (y_min = 0.0)
#   Hammered/riveted lander-Al valet tray + solid-brass plumb-bob + twine spool + steel protractor + red grease-pencil
# ---------------------------------------------------------------------------
def build_desk_plumb_bob_tray(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_mt = m_idx["metal"]
    m_cl = m_idx["canvas_leather"]
    m_bp = m_idx["binders_print"]

    # --- A. Hammered / Riveted Salvaged Lander-Aluminum Valet Tray (0.236 x 0.168 x 0.017 m) ---
    tw, td = 0.236, 0.168
    base_t = 0.0045
    wall_h = 0.0155
    wall_t = 0.0045
    # Tray bottom slab
    add_box(bm, (0.0, base_t * 0.5, 0.0), (tw - 0.008, base_t, td - 0.008), m_mt, UV_AL_CLEAN)
    # 4 slightly flared rim walls with rolled beveled top edge
    for sz in (-1.0, 1.0):
        add_box(bm, (0.0, wall_h * 0.5 + 0.001, sz * (td * 0.5 - wall_t * 0.5)), (tw, wall_h, wall_t), m_mt, UV_AL_CLEAN, rot_yxz_deg=(0.0, sz * -10.0, 0.0), bevel=0.0012)
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (tw * 0.5 - wall_t * 0.5), wall_h * 0.5 + 0.001, 0.0), (wall_t, wall_h, td - wall_t * 1.4), m_mt, UV_AL_CLEAN, rot_yxz_deg=(0.0, 0.0, sx * 10.0), bevel=0.0012)
    # 4 salvaged riveted corner angle-brackets + 12 domed flush rivets around floor perimeter!
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm, (sx * (tw * 0.5 - 0.011), 0.0095, sz * (td * 0.5 - 0.011)), (0.016, 0.015, 0.016), m_mt, UV_GUNMETAL, bevel=0.0015)
    for rx in (-0.092, -0.032, 0.032, 0.092):
        for rz in (-0.064, +0.064):
            add_lathe_y(bm, (rx, base_t, rz), [(0.0, 0.0028), (0.0014, 0.0024), (0.0020, 0.0005)], 8, m_mt, UV_CHROME, cap_bottom=False)

    # --- B. Heirloom Solid-Brass Surveyor's Plumb-Bob (lying diagonally inside left-front of tray!) ---
    # Lathe axis is local +Y (point at y=0 -> knurled cap at y=0.088), rotated flat onto tray bed!
    # Max radius = 0.0165 -> center y = base_t + 0.0168 = 0.0213
    pb_profile = [
        (0.000, 0.0004),  # razor machined steel conical tip
        (0.014, 0.0046),  # tapered hardened tip collar
        (0.015, 0.0056),  # tip shoulder step
        (0.034, 0.0135),  # lower brass taper
        (0.050, 0.0165),  # widest plumb-bob belly
        (0.058, 0.0158),  # upper shoulder chamfer
        (0.062, 0.0122),  # lathe groove 1
        (0.065, 0.0142),  # brass collar ring
        (0.069, 0.0095),  # tapered neck
        (0.072, 0.0112),  # knurled screw cap base
        (0.084, 0.0112),  # knurled cap body
        (0.087, 0.0082),  # cap top bevel
        (0.089, 0.0025),  # cap finial nipple
    ]
    pb_ring_uvs = {
        0: UV_STEEL_RAW,
        1: UV_STEEL_RAW,
        9: UV_BRASS_KNRL,
        10: UV_BRASS_KNRL,
    }
    # Place plumb-bob with point toward front-right, cap toward rear-left (yaw=-26 deg, pitch=90 deg so +Y lies horizontal!)
    pb_orig = (-0.022, base_t + 0.0162, +0.044)
    # Wait: with pitch=+90 deg, local +Y -> +Z; with pitch=-90 deg, local +Y -> -Z!
    # We want cap (+Y) pointing toward (-X, -Z) (rear-left toward the twine spool!), point at front-center-left:
    add_lathe_y(
        bm, pb_orig, pb_profile, 18, m_mt, UV_BRASS_RAW,
        rot_yxz_deg=(-38.0, -90.0, 0.0), smooth=True, ring_uv_boxes=pb_ring_uvs,
    )
    # Tiny brass lanyard eye-ring on plumb-bob cap
    cap_end = (
        pb_orig[0] + math.sin(math.radians(-38.0)) * (-0.090),
        pb_orig[1],
        pb_orig[2] + math.cos(math.radians(-38.0)) * (-0.090),
    )
    add_lathe_y(bm, cap_end, [(0.0, 0.0042), (0.0024, 0.0042)], 10, m_mt, UV_BRASS_RAW, rot_yxz_deg=(0.0, 0.0, 0.0))

    # --- C. Braided Twine Spool + Curved Plumb-Line Cord (rear-left of tray!) ---
    sp_orig = (-0.068, base_t + 0.0155, -0.042)
    # Brass spool end flanges + wound twine center!
    add_lathe_y(bm, sp_orig, [(-0.018, 0.015), (-0.015, 0.015), (-0.015, 0.008), (0.015, 0.008), (0.015, 0.015), (0.018, 0.015)],
                14, m_mt, UV_BRASS_RAW, rot_yxz_deg=(18.0, 0.0, 90.0), smooth=True)
    # Ribbed braided cotton twine wound cleanly between the flanges!
    add_lathe_y(
        bm, sp_orig,
        [(-0.0145, 0.0125), (-0.010, 0.0138), (-0.004, 0.0142), (0.002, 0.0140), (0.008, 0.0136), (0.0145, 0.0124)],
        14, m_cl, UV_TWINE, rot_yxz_deg=(18.0, 0.0, 90.0), cap_bottom=False, cap_top=False, smooth=True,
    )
    # Organic curved braided twine cord running from spool to plumb-bob cap!
    cord_pts = [
        (sp_orig[0] + 0.006, base_t + 0.010, sp_orig[2] + 0.012),
        (-0.056, base_t + 0.004, -0.015),
        (-0.040, base_t + 0.003, +0.002),
        (-0.005, base_t + 0.008, -0.018),
        (cap_end[0], cap_end[1] - 0.002, cap_end[2]),
    ]
    add_tube(bm, cord_pts, 0.0017, 6, m_cl, UV_TWINE, smooth=True)

    # --- D. Machined Steel Semicircular Protractor (right half of tray bed, y = base_t + 0.001..0.004) ---
    pr_cx, pr_cz = +0.048, +0.012
    pr_yaw = -14.0
    r_out, r_in = 0.052, 0.032
    y_bot, y_top = base_t + 0.0006, base_t + 0.0034
    n_arc = 16
    u0, v0, u1, v1 = UV_PROTRACTOR
    uc_p, vc_p = (u0 + u1) * 0.5, v0 + (v1 - v0) * 0.04
    ur_p, vr_p = (u1 - u0) * 0.48, (v1 - v0) * 0.94

    def pr_pt(lx, ly, lz):
        rx, ry, rz = grot(lx, 0.0, lz, pr_yaw, 0.0, 0.0)
        return (pr_cx + rx, ly, pr_cz + rz)

    # Semicircular arc band (16 segments, top + bottom + outer/inner rim walls!)
    for i in range(n_arc):
        a0 = math.pi * (1.0 - i / float(n_arc))
        a1 = math.pi * (1.0 - (i + 1) / float(n_arc))
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        # In Godot space on desk, -Z is "up" on the protractor graphic (v -> v1)
        p_o0t = pr_pt(c0 * r_out, y_top, -s0 * r_out)
        p_o1t = pr_pt(c1 * r_out, y_top, -s1 * r_out)
        p_i1t = pr_pt(c1 * r_in,  y_top, -s1 * r_in)
        p_i0t = pr_pt(c0 * r_in,  y_top, -s0 * r_in)

        p_o0b = pr_pt(c0 * r_out, y_bot, -s0 * r_out)
        p_o1b = pr_pt(c1 * r_out, y_bot, -s1 * r_out)
        p_i1b = pr_pt(c1 * r_in,  y_bot, -s1 * r_in)
        p_i0b = pr_pt(c0 * r_in,  y_bot, -s0 * r_in)

        # Top face (+Y normal): (p_i0t, p_i1t, p_o1t, p_o0t) -> check winding: i0->i1 (+X), i0->o0 (-Z) -> (+X)x(-Z)=+Y!
        # Wait: in Blender gvec(+X)=(+1,0,0), gvec(-Z)=(0,+1,0) -> (+X)x(-Z)=(0,0,+1)_b = +Y_g UP!
        uv_i0 = (uc_p + c0 * (r_in / r_out) * ur_p, vc_p + s0 * (r_in / r_out) * vr_p)
        uv_i1 = (uc_p + c1 * (r_in / r_out) * ur_p, vc_p + s1 * (r_in / r_out) * vr_p)
        uv_o1 = (uc_p + c1 * ur_p, vc_p + s1 * vr_p)
        uv_o0 = (uc_p + c0 * ur_p, vc_p + s0 * vr_p)
        add_quad(bm, (p_i0t, p_i1t, p_o1t, p_o0t), (uv_i0, uv_i1, uv_o1, uv_o0), m_mt)
        add_quad(bm, (p_o0b, p_o1b, p_i1b, p_i0b), (uv_o0, uv_o1, uv_i1, uv_i0), m_mt)
        # Outer rim & inner rim
        add_quad(bm, (p_o0b, p_o0t, p_o1t, p_o1b), (UV_STEEL_RAW[0:2], (UV_STEEL_RAW[0], UV_STEEL_RAW[3]), UV_STEEL_RAW[2:4], (UV_STEEL_RAW[2], UV_STEEL_RAW[1])), m_mt)
        add_quad(bm, (p_i1b, p_i1t, p_i0t, p_i0b), (UV_STEEL_RAW[0:2], (UV_STEEL_RAW[0], UV_STEEL_RAW[3]), UV_STEEL_RAW[2:4], (UV_STEEL_RAW[2], UV_STEEL_RAW[1])), m_mt)
    # Straight protractor baseline ruler bar closing the semicircle at bottom!
    add_box(bm, pr_pt(0.0, (y_bot + y_top) * 0.5, +0.005), (r_out * 2.0, y_top - y_bot, 0.011), m_mt, UV_STEEL_RAW, rot_yxz_deg=(pr_yaw, 0.0, 0.0))

    # --- E. Hexagonal Red Grease-Pencil ("СТЕКЛОГРАФ · КРАСНЫЙ") resting along front-right edge! ---
    # 6-sided waxed body + sharpened cedar cone + crimson wax crayon tip
    gp_profile = [
        (-0.074, 0.0042),  # flat rear end
        (+0.056, 0.0042),  # end of red wrapper
        (+0.070, 0.0018),  # sharpened cedar wood cone
        (+0.079, 0.0005),  # red wax crayon tip
    ]
    gp_ring_uvs = {
        0: UV_PENCIL_BODY,
        1: UV_PENCIL_WOOD,
        2: UV_PENCIL_WAX,
    }
    # Resting gently inclined on right tray rim (slight 3.5 deg pitch resting tip slightly up on rim lip!)
    add_lathe_y(
        bm, (+0.048, base_t + 0.0085, +0.056),
        gp_profile, 6, m_bp, UV_PENCIL_BODY,
        rot_yxz_deg=(-82.0, -86.0, 0.0), smooth=False, ring_uv_boxes=gp_ring_uvs,
    )

    return finalize_prop_obj("DeskProp_PlumbBobTray", bm, mat_list, snap_y_min=True)


# ---------------------------------------------------------------------------
# PROP 4: DeskProp_CalipersAndBinders (y_min = 0.0)
#   Brushed-stainless vernier calipers + tidy angled stack of 3 Meridian lease binders + yellow sticky note
# ---------------------------------------------------------------------------
def build_desk_calipers_and_binders(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_mt = m_idx["metal"]
    m_bp = m_idx["binders_print"]

    # --- A. Sculpted Brushed-Stainless Vernier Calipers (left side: x ~ -0.076, oriented along Z!) ---
    # Length 0.195 m along Z (yaw = -11 deg), lying flat y = 0.000..0.009!
    cyaw = -11.0
    cx0, cz0 = -0.074, -0.004

    def cal_box(lx, ly, lz, sx, sy, sz, uv, face_uvs=None, bev=0.0005):
        rx, ry, rz = grot(lx, ly, lz, cyaw, 0.0, 0.0)
        add_box(bm, (cx0 + rx, ry, cz0 + rz), (sx, sy, sz), m_mt, uv, rot_yxz_deg=(cyaw, 0.0, 0.0), bevel=bev, face_uvs=face_uvs)

    # Main graduated steel beam (0.015 W x 0.0038 H x 0.175 L, top face etched with mm scale!)
    # Rotate UV 90 deg for top face along Z? Let's build custom top quad on beam so scale runs crisp along Z!
    cal_box(0.0, 0.0020, 0.002, 0.0155, 0.0036, 0.174, UV_STEEL_RAW, bev=0.0004)
    # Crisp etched mm scale strip flush on top of beam (y = 0.0040, running from z=-0.080 to z=+0.084)
    u0, v0, u1, v1 = UV_CALIPER_SC
    p_sc = [
        grot(-0.0072, 0.0040, -0.080, cyaw),
        grot(+0.0072, 0.0040, -0.080, cyaw),
        grot(+0.0072, 0.0040, +0.084, cyaw),
        grot(-0.0072, 0.0040, +0.084, cyaw),
    ]
    p_sc = [(cx0 + p[0], p[1], cz0 + p[2]) for p in p_sc]
    # Top face (+Y normal): p0=(-x,-z), p1=(-x,+z), p2=(+x,+z), p3=(+x,-z) -> check:
    # (-x,-z)->(-x,+z) is +Z (gvec=(0,-dz,0)); (-x,-z)->(+x,-z) is +X (gvec=(+dx,0,0));
    # (+Z)x(+X) = (0,-1,0)x(1,0,0) = (0,0,+1)_b = +Y_g UP!!
    # Map u0->u1 along Z (-0.080 -> +0.084) and v1->v0 across X so tick marks run cleanly along the beam!
    add_quad(bm, (p_sc[0], p_sc[3], p_sc[2], p_sc[1]), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), m_mt)

    # Fixed Jaw Pair at z = -0.082 (outer jaw extending -X, inner knife-jaw extending +X!)
    cal_box(-0.021, 0.0021, -0.080, 0.036, 0.0040, 0.012, UV_STEEL_RAW, bev=0.0005)
    # Tapered jaw beak tip (-X)
    cal_box(-0.037, 0.0020, -0.082, 0.012, 0.0036, 0.006, UV_STEEL_RAW, bev=0.0004)
    # Inside measuring jaw (+X)
    cal_box(+0.014, 0.0020, -0.081, 0.018, 0.0036, 0.007, UV_STEEL_RAW, bev=0.0004)

    # Sliding Vernier Carriage opened to realistic 32 mm gap (z = -0.044)!
    cal_box(0.0, 0.0030, -0.030, 0.020, 0.0060, 0.034, UV_STEEL_RAW, bev=0.0006)
    # Vernier scale beveled reading face on carriage top
    vu0, vv0, vu1, vv1 = UV_CALIPER_VN
    p_vn = [
        grot(-0.0090, 0.0062, -0.045, cyaw),
        grot(+0.0090, 0.0062, -0.045, cyaw),
        grot(+0.0090, 0.0062, -0.015, cyaw),
        grot(-0.0090, 0.0062, -0.015, cyaw),
    ]
    p_vn = [(cx0 + p[0], p[1], cz0 + p[2]) for p in p_vn]
    add_quad(bm, (p_vn[0], p_vn[3], p_vn[2], p_vn[1]), ((vu0, vv1), (vu1, vv1), (vu1, vv0), (vu0, vv0)), m_mt)

    # Sliding outer jaw (-X) & inner jaw (+X)
    cal_box(-0.021, 0.0021, -0.044, 0.036, 0.0040, 0.011, UV_STEEL_RAW, bev=0.0005)
    cal_box(-0.037, 0.0020, -0.046, 0.012, 0.0036, 0.006, UV_STEEL_RAW, bev=0.0004)
    cal_box(+0.014, 0.0020, -0.045, 0.018, 0.0036, 0.007, UV_STEEL_RAW, bev=0.0004)

    # Knurled thumb-roller wheel + top locking thumbscrew + extending tail depth-rod!
    tr_p = grot(-0.012, 0.0040, -0.015, cyaw)
    add_lathe_y(bm, (cx0 + tr_p[0], tr_p[1], cz0 + tr_p[2]), [(-0.0025, 0.0052), (0.0025, 0.0052)], 12, m_mt, UV_CHROME)
    lk_p = grot(+0.011, 0.0040, -0.026, cyaw)
    add_lathe_y(bm, (cx0 + lk_p[0], lk_p[1], cz0 + lk_p[2]), [(0.0, 0.0030), (0.0075, 0.0030), (0.0085, 0.0046), (0.011, 0.0046)],
                10, m_mt, UV_CHROME, rot_yxz_deg=(cyaw, 0.0, -90.0))
    # Thin stainless depth rod projecting past +Z tail
    cal_box(0.0, 0.0018, +0.098, 0.0028, 0.0018, 0.030, UV_CHROME, bev=0.0)

    # --- B. Tidy Angled Stack of 3 Meridian Tenant Lease Ring-Binders (right side: x ~ +0.058) ---
    # Each binder: W=0.162 m, D=0.214 m, H=0.027 m; rounded spine facing +Z toward viewer!
    bw, bd, bh = 0.162, 0.214, 0.0265
    board_t = 0.0032
    binders = [
        # (y_base, x_off, z_off, yaw_deg, spine_uv, cover_uv, plain_uv)
        (0.000, +0.060, +0.002, +3.8, UV_BIND2_SPINE, UV_BIND2_COVER, UV_BIND2_PLAIN),   # Bottom: Burnt-Rust
        (0.027, +0.056, -0.002, -4.4, UV_BIND1_SPINE, UV_BIND1_COVER, UV_BIND1_PLAIN),   # Middle: Charcoal
        (0.054, +0.060, +0.001, +1.8, UV_BIND0_SPINE, UV_BIND0_COVER, UV_BIND0_PLAIN),   # Top: Slate-Navy ("MERIDIAN HQ — LEASES")
    ]
    for y0, bx, bz, byaw, uv_sp, uv_cv, uv_pl in binders:
        # Bottom hardcover board
        add_box(bm, (bx, y0 + board_t * 0.5, bz), (bw, board_t, bd), m_bp, uv_pl, rot_yxz_deg=(byaw, 0.0, 0.0), bevel=0.0006)
        # Top hardcover board (with debossed Meridian cover title!)
        add_box(bm, (bx, y0 + bh - board_t * 0.5, bz), (bw, board_t, bd), m_bp, uv_pl, rot_yxz_deg=(byaw, 0.0, 0.0),
                face_uvs={"+y": uv_cv}, bevel=0.0006)
        # Recessed white paper page block inside boards!
        add_box(bm, (bx, y0 + bh * 0.5, bz - 0.003), (bw - 0.009, bh - board_t * 2.0 - 0.0008, bd - 0.011),
                m_bp, UV_PAGES, rot_yxz_deg=(byaw, 0.0, 0.0))
        # Curved spine wall facing +Z with crisp white spine label ("MERIDIAN HQ — LEASES")!
        sp_off = grot(0.0, 0.0, bd * 0.5 - 0.001, byaw)
        add_box(bm, (bx + sp_off[0], y0 + bh * 0.5, bz + sp_off[2]), (bw, bh, 0.0065),
                m_bp, uv_pl, rot_yxz_deg=(byaw, 0.0, 0.0), face_uvs={"+z": uv_sp}, bevel=0.0016)
        # Tiny brushed-steel spine pull grommet ring on left of spine!
        gr_off = grot(-bw * 0.39, 0.0, bd * 0.5 + 0.0028, byaw)
        add_lathe_y(bm, (bx + gr_off[0], y0 + bh * 0.5, bz + gr_off[2]), [(0.0, 0.0052), (0.0014, 0.0052)],
                    10, m_mt, UV_CHROME, rot_yxz_deg=(byaw, 90.0, 0.0))

    # --- C. Hero 3D Yellow Sticky Note ("HQ WANTS 14 FORMS FOR ONE GASKET!!") on top binder cover! ---
    # 0.092 x 0.092 m square sticky note, gently curled up at the bottom-right (+X, +Z) corner!
    sn_cx, sn_cy, sn_cz = +0.056, 0.0810, +0.014
    sn_yaw = -6.5
    sn_sz = 0.094
    nu0, nv0, nu1, nv1 = UV_STICKY_NOTE
    nx_s, nz_s = 4, 4
    s_grid = []
    for iz in range(nz_s + 1):
        fz = iz / float(nz_s)  # 0 = top (-Z, adhesive edge flat), 1 = bottom (+Z, curls gently up!)
        lz = -sn_sz * 0.5 + fz * sn_sz
        row = []
        for ix in range(nx_s + 1):
            fx = ix / float(nx_s)  # 0 = left (-X), 1 = right (+X)
            lx = -sn_sz * 0.5 + fx * sn_sz
            # Realistic Post-it paper curl rising smoothly toward bottom-right corner (+5.5 mm lift!)
            curl = 0.0055 * (fz ** 2.2) * (0.45 + 0.55 * (fx ** 1.4))
            rx, ry, rz = grot(lx, curl, lz, sn_yaw, 0.0, 0.0)
            row.append((sn_cx + rx, sn_cy + ry, sn_cz + rz))
        s_grid.append(row)

    for iz in range(nz_s):
        for ix in range(nx_s):
            # fz=0 is -Z (TOP of note -> nv1), fz=1 is +Z (BOTTOM of note -> nv0)!
            tu0 = nu0 + (nu1 - nu0) * (ix / float(nx_s))
            tu1 = nu0 + (nu1 - nu0) * ((ix + 1) / float(nx_s))
            tv_top = nv1 - (nv1 - nv0) * (iz / float(nz_s))
            tv_bot = nv1 - (nv1 - nv0) * ((iz + 1) / float(nz_s))
            # Quad corners for +Y UP normal:
            # p_bl=(iz+1, ix), p_br=(iz+1, ix+1), p_tr=(iz, ix+1), p_tl=(iz, ix)
            add_quad(
                bm,
                (s_grid[iz + 1][ix], s_grid[iz + 1][ix + 1], s_grid[iz][ix + 1], s_grid[iz][ix]),
                ((tu0, tv_bot), (tu1, tv_bot), (tu1, tv_top), (tu0, tv_top)),
                m_bp,
                smooth=True,
            )

    return finalize_prop_obj("DeskProp_CalipersAndBinders", bm, mat_list, snap_y_min=True)


# ---------------------------------------------------------------------------
# PROP 5: Caddy_WorkGlovesAndHardhat (y_min = 0.0)
#   Weathered dark-slate construction hard-hat + pair of sculpted tan leather work gloves
# ---------------------------------------------------------------------------
def build_caddy_gloves_and_hardhat(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_sh = m_idx["safety_shell"]
    m_cl = m_idx["canvas_leather"]

    # --- A. Weathered Dark-Slate Construction Hard-Hat (left side: x = -0.145, yaw = +22 deg) ---
    hx0, hz0, hyaw = -0.145, 0.002, +22.0
    n_u = 28  # smooth curved circumference
    n_v = 11  # smooth brim -> dome crown

    def hat_pt(ang: float, t_v: float, inner: bool = False) -> tuple[float, float, float]:
        # ang=0 is +Z (FRONT visor!), ang=pi is -Z (rear)
        ca, sa = math.cos(ang), math.sin(ang)
        # Dome profile: t_v=0 is outer brim lip (y=0.002), t_v=1 is crown apex (y=0.144)
        # Front visor protrusion around ang=0 (+Z):
        visor = max(0.0, ca) ** 2.4 * 0.044
        # Slight side rain-gutter flare around t_v=0..0.14
        brim_flare = max(0.0, 1.0 - t_v / 0.16)
        rx_base = 0.105
        rz_base = 0.126
        # Smooth ellipsoid dome for t_v >= 0.12
        dome_t = max(0.0, (t_v - 0.12) / 0.88)
        rad_scale = math.cos(dome_t * math.pi * 0.495)
        r_x = rx_base * rad_scale + brim_flare * 0.015
        r_z = rz_base * rad_scale + brim_flare * (0.014 + visor)
        y = 0.004 + math.sin(dome_t * math.pi * 0.5) * 0.134
        # Iconic raised longitudinal structural crown ridge along centerline (x ~ 0)!
        ridge_mask = math.exp(-((sa * 3.8) ** 2)) * math.sin(dome_t * math.pi)
        y += ridge_mask * 0.012
        # Slight downward sweep at front visor tip
        y -= brim_flare * max(0.0, ca) ** 2.0 * 0.004
        if inner:
            r_x = max(0.005, r_x - 0.005)
            r_z = max(0.005, r_z - 0.005)
            y = max(0.005, y - 0.004)
        lx = sa * r_x
        lz = ca * r_z
        gx, gy, gz = grot(lx, y, lz, hyaw, 0.0, 0.0)
        return (hx0 + gx, gy, hz0 + gz)

    outer_rings = []
    for iv in range(n_v):
        tv = iv / float(n_v - 1)
        ring = [hat_pt((iu / float(n_u)) * 2.0 * math.pi, tv, False) for iu in range(n_u)]
        outer_rings.append(ring)
    # Note: ang=0 is +Z, ang=pi/2 is +X -> increasing ang moves +Z -> +X.
    # In add_loft: ring[si]->ring[nsi] is +X; ring[ri]->ring[ri+1] is +Y (up).
    # In Blender: e1=(0,0,+dy), e2=(+dx,0,0) -> e1 x e2 = (0,+dy*dx,0)_b = -Z_g INWARD! So flip=True makes outer shell point OUTWARD!
    add_loft(bm, outer_rings, m_sh, UV_HAT_SLATE, closed_ring=True, cap_end=True, flip=True, smooth=True)

    # Reflective safety-orange stripe band hugging lower dome (t_v in [0.16, 0.25])
    stripe_rings = []
    for tv in (0.16, 0.25):
        ring = []
        for iu in range(n_u):
            p = hat_pt((iu / float(n_u)) * 2.0 * math.pi, tv, False)
            # Offset outward 1.5 mm from dome center
            dx, dz = p[0] - hx0, p[2] - hz0
            d = max(1e-4, math.hypot(dx, dz))
            ring.append((p[0] + dx / d * 0.0018, p[1], p[2] + dz / d * 0.0018))
        stripe_rings.append(ring)
    add_loft(bm, stripe_rings, m_sh, UV_HAT_STRIPE, closed_ring=True, flip=True, smooth=True)

    # Front curved Superintendent Badge Shield ("МЕРИДИАН / ГЛ. СТРОИТЕЛЬ / SUPT · H1 · N.K.") on forehead (+Z)!
    b_rows = []
    for bv in (0.30, 0.44, 0.58):
        row = []
        for bu in (-0.34, -0.17, 0.0, 0.17, 0.34):
            p = hat_pt(bu, bv, False)
            dx, dz = p[0] - hx0, p[2] - hz0
            d = max(1e-4, math.hypot(dx, dz))
            row.append((p[0] + dx / d * 0.0022, p[1] + 0.001, p[2] + dz / d * 0.0022))
        b_rows.append(row)
    bu0, bv0, bu1, bv1 = UV_HAT_BADGE
    for r in range(len(b_rows) - 1):
        for c in range(len(b_rows[0]) - 1):
            tu0 = bu0 + (bu1 - bu0) * (c / float(len(b_rows[0]) - 1))
            tu1 = bu0 + (bu1 - bu0) * ((c + 1) / float(len(b_rows[0]) - 1))
            tv0 = bv0 + (bv1 - bv0) * (r / float(len(b_rows) - 1))
            tv1 = bv0 + (bv1 - bv0) * ((r + 1) / float(len(b_rows) - 1))
            # bu goes -X -> +X, bv goes bottom -> top -> outward +Z!
            add_quad(
                bm,
                (b_rows[r][c], b_rows[r][c + 1], b_rows[r + 1][c + 1], b_rows[r + 1][c]),
                ((tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1)),
                m_sh,
                smooth=True,
            )

    # Dark inner suspension rim & headband ring tucked cleanly inside bottom of helmet!
    add_lathe_y(bm, (hx0, 0.005, hz0), [(0.0, 0.096), (0.022, 0.092)], 16, m_sh, UV_TAPE_RUBBER, cap_bottom=False, cap_top=False)

    # --- B. Pair of Sculpted Molded Tan Leather Work Gloves (right side: x ~ +0.135) ---
    def add_work_glove(gx0: float, gy0: float, gz0: float, gyaw: float, mirror_x: float = 1.0, tilt_deg: float = 0.0):
        """Sculpts a natural lived-in leather work glove with flared cuff, contoured palm, 4 curled fingers & thumb."""
        # Cuff -> wrist -> palm -> knuckle ridge (5 elliptical lofted rings along local Z from -0.095 cuff to +0.032 knuckles!)
        # (z_loc, half_w, half_h, y_center)
        palm_spec = [
            (-0.098, 0.044, 0.015, 0.016),  # flared open leather cuff lip
            (-0.068, 0.038, 0.012, 0.013),  # cinched elastic wrist
            (-0.032, 0.045, 0.015, 0.016),  # lower palm & heel pad
            (+0.005, 0.048, 0.015, 0.016),  # mid palm
            (+0.032, 0.045, 0.013, 0.014),  # knuckle line
        ]
        n_ring = 10
        g_rings = []
        for zl, hw, hh, yc in palm_spec:
            ring = []
            for k in range(n_ring):
                ang = (k / float(n_ring)) * 2.0 * math.pi
                lx = math.cos(ang) * hw * mirror_x
                # Slightly flattened bottom palm resting naturally on bench!
                sy = math.sin(ang)
                ly = yc + (sy * hh if sy >= 0 else sy * hh * 0.72)
                rx, ry, rz = grot(lx, ly, zl, gyaw, tilt_deg, 0.0)
                ring.append((gx0 + rx, gy0 + ry, gz0 + rz))
            g_rings.append(ring)
        # Note: if mirror_x < 0, flip winding so normals stay outward!
        add_loft(bm, g_rings, m_cl, UV_TAN_LEATH, closed_ring=True, cap_start=False, cap_end=True, flip=(mirror_x > 0), smooth=True)

        # Dark stitched leather wrist cuff trim band hugging the cuff cleanly (zero floating gap!)
        cuff_rings = []
        for zl in (-0.098, -0.086):
            ring = []
            for k in range(n_ring):
                ang = (k / float(n_ring)) * 2.0 * math.pi
                lx = math.cos(ang) * 0.0445 * mirror_x
                sy = math.sin(ang)
                ly = 0.016 + (sy * 0.0155 if sy >= 0 else sy * 0.0112)
                rx, ry, rz = grot(lx, ly, zl, gyaw, tilt_deg, 0.0)
                ring.append((gx0 + rx, gy0 + ry, gz0 + rz))
            cuff_rings.append(ring)
        add_loft(bm, cuff_rings, m_cl, UV_DARK_LEATH, closed_ring=True, flip=(mirror_x > 0), smooth=True)

        # 4 Individually Sculpted Curled Fingers (Index, Middle, Ring, Pinky)!
        fingers = [
            (-0.032, 0.068, 0.0096, +0.008),  # Index
            (-0.011, 0.076, 0.0098, +0.005),  # Middle
            (+0.011, 0.071, 0.0094, +0.002),  # Ring
            (+0.031, 0.056, 0.0084, -0.004),  # Pinky
        ]
        for fx_off, flen, frad, splay in fingers:
            pts_f = []
            rads_f = []
            for step in range(4):
                t = step / 3.0
                lx = (fx_off + splay * t) * mirror_x
                lz = 0.028 + flen * t
                # Gentle relaxed natural finger curl arching slightly then dipping at fingertip!
                ly = 0.013 + math.sin(t * math.pi) * 0.007 - (t ** 2) * 0.004
                rx, ry, rz = grot(lx, ly, lz, gyaw, tilt_deg, 0.0)
                pts_f.append((gx0 + rx, gy0 + ry, gz0 + rz))
                rads_f.append(frad * (1.0 - 0.28 * (t ** 1.6)))
            add_tube(bm, pts_f, rads_f, 7, m_cl, UV_TAN_LEATH, cap_start=True, cap_end=True, smooth=True)

        # Sculpted Opposing Thumb!
        pts_th = []
        rads_th = []
        for step in range(4):
            t = step / 3.0
            lx = (-0.042 - 0.030 * t) * mirror_x
            lz = -0.018 + 0.050 * t
            ly = 0.014 + math.sin(t * math.pi) * 0.005 - t * 0.003
            rx, ry, rz = grot(lx, ly, lz, gyaw, tilt_deg, 0.0)
            pts_th.append((gx0 + rx, gy0 + ry, gz0 + rz))
            rads_th.append(0.0112 * (1.0 - 0.25 * t))
        add_tube(bm, pts_th, rads_th, 7, m_cl, UV_TAN_LEATH, cap_start=True, cap_end=True, smooth=True)

    # Glove 1 (left hand) resting flat on bench, fingers angled slightly toward room
    add_work_glove(+0.105, 0.000, +0.018, gyaw=-18.0, mirror_x=+1.0, tilt_deg=0.0)
    # Glove 2 (right hand) resting cleanly beside Glove 1 (zero awkward floating cuff!)
    add_work_glove(+0.215, 0.000, -0.008, gyaw=+22.0, mirror_x=-1.0, tilt_deg=0.0)

    return finalize_prop_obj("Caddy_WorkGlovesAndHardhat", bm, mat_list, snap_y_min=True)


# ---------------------------------------------------------------------------
# PROP 6: DoorWall_CoatRack_Jacket (z_min = 0.0 backplane facing +Z)
#   Brushed-Al 2-peg coat rail + sculpted hanging quilted canvas utility work-vest / shop jacket
# ---------------------------------------------------------------------------
def build_door_wall_coat_rack_jacket(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_mt = m_idx["metal"]
    m_cl = m_idx["canvas_leather"]

    # --- A. Brushed-Aluminum 2-Peg Wall Rail (mounted at y = 0.0, backplane z = 0.0) ---
    add_box(bm, (0.0, 0.0, 0.006), (0.340, 0.056, 0.012), m_mt, UV_AL_CLEAN, bevel=0.002)
    # 2 dark wall-anchor socket bolts
    for sx in (-0.145, +0.145):
        add_lathe_y(bm, (sx, 0.0, 0.012), [(0.0, 0.0065), (0.0035, 0.0065)], 8, m_mt, UV_GUNMETAL, rot_yxz_deg=(0.0, 90.0, 0.0))
    # 2 sturdy curved stainless J-hooks (left hook empty for visual read, right hook holds Nadya's vest!)
    for hx in (-0.095, +0.045):
        # Wall flange boss
        add_lathe_y(bm, (hx, 0.0, 0.012), [(0.0, 0.011), (0.006, 0.009)], 10, m_mt, UV_STEEL_RAW, rot_yxz_deg=(0.0, 90.0, 0.0))
        # Curved upturned hook arm
        hook_pts = [
            (hx, 0.000, 0.015),
            (hx, -0.004, 0.042),
            (hx, +0.004, 0.064),
            (hx, +0.022, 0.072),
        ]
        add_tube(bm, hook_pts, [0.0052, 0.0050, 0.0048, 0.0062], 8, m_mt, UV_STEEL_RAW, smooth=True)

    # --- B. Sculpted Hanging Quilted Canvas Shop Utility Work-Vest / Jacket ---
    # Suspended from right hook at x_j = +0.045, y = +0.014 -> hanging naturally down to y = -0.64 m!
    # Protrusion z in [0.020, 0.155], width x in [-0.14, +0.23] (totally clear of wall & switches!)
    jx = +0.045
    # Woven espresso leather hanger loop hooked cleanly around the peg!
    loop_pts = [
        (jx - 0.016, -0.030, 0.062),
        (jx - 0.014, +0.010, 0.064),
        (jx + 0.000, +0.024, 0.067),
        (jx + 0.014, +0.010, 0.064),
        (jx + 0.016, -0.030, 0.062),
    ]
    add_tube(bm, loop_pts, 0.0042, 6, m_cl, UV_DARK_LEATH, smooth=True)

    # Sculpted 8-tier gravity-draped quilted canvas shop utility jacket torso with deep organic cloth folds!
    # Each tier: (y_val, half_w_x, half_d_z, z_center, fold_amp)
    vest_tiers = [
        (-0.022, 0.042, 0.024, 0.062, 0.004),  # pinched neck gathered tightly on hook!
        (-0.068, 0.116, 0.044, 0.072, 0.011),  # drooping jacket shoulders
        (-0.145, 0.142, 0.056, 0.082, 0.016),  # upper chest
        (-0.250, 0.150, 0.060, 0.086, 0.020),  # mid chest
        (-0.375, 0.156, 0.060, 0.085, 0.024),  # waist / utility pockets
        (-0.505, 0.164, 0.058, 0.082, 0.028),  # lower hip drape
        (-0.625, 0.172, 0.052, 0.078, 0.032),  # undulating wavy bottom hem
        (-0.635, 0.158, 0.040, 0.076, 0.020),  # hem turn-in thickness
    ]
    n_seg = 22
    v_rings = []
    for ti, (yv, hwx, hdz, zc, famp) in enumerate(vest_tiers):
        ring = []
        for s in range(n_seg):
            ang = (s / float(n_seg)) * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            # Deeper realistic gravity pleats & asymmetrical drape!
            fold = famp * (0.52 * math.sin(ang * 3.0 + 0.55) + 0.32 * math.cos(ang * 5.0 - 0.8) + 0.16 * math.sin(ang * 2.0))
            lx = jx + ca * (hwx + fold * 0.70)
            lz = max(0.018, zc + sa * (hdz + fold))
            ly = yv - (0.014 * abs(ca) + 0.006 * math.sin(ang * 3.0) if ti >= 5 else 0.0)
            ring.append((lx, ly, lz))
        v_rings.append(ring)

    add_loft(bm, v_rings, m_cl, UV_QUILT_CANV, closed_ring=True, cap_start=True, cap_end=False, flip=True, smooth=True)

    # Two natural gravity-draped canvas shop-jacket sleeves hanging organically down left & right flanks!
    for sgn, z_bias, bend in ((-1.0, +0.016, +0.012), (+1.0, -0.008, -0.010)):
        sl_pts = [
            (jx + sgn * 0.102, -0.078, 0.078 + z_bias * 0.2),
            (jx + sgn * 0.148, -0.175, 0.086 + z_bias * 0.6),
            (jx + sgn * 0.168 + bend, -0.320, 0.094 + z_bias),
            (jx + sgn * 0.172 + bend * 1.4, -0.470, 0.096 + z_bias * 0.9),
            (jx + sgn * 0.162 + bend * 1.6, -0.575, 0.092 + z_bias * 0.6),
        ]
        sl_rads = [0.044, 0.046, 0.043, 0.039, 0.036]
        add_tube(bm, sl_pts, sl_rads, 10, m_cl, UV_QUILT_CANV, cap_start=True, cap_end=False, smooth=True)
        # Espresso reinforced cuff band at each sleeve wrist!
        cuff_pts = [
            (jx + sgn * 0.164 + bend * 1.55, -0.560, 0.093 + z_bias * 0.65),
            (jx + sgn * 0.160 + bend * 1.65, -0.602, 0.091 + z_bias * 0.55),
        ]
        add_tube(bm, cuff_pts, [0.037, 0.034], 10, m_cl, UV_DARK_LEATH, cap_start=False, cap_end=True, smooth=True)

    # Stand-up dark-espresso corduroy/leather lined turned-down collar hugging top of jacket!
    col_rings = []
    for yv, rx_c, rz_c in ((-0.008, 0.048, 0.030), (-0.048, 0.068, 0.042)):
        ring = []
        for s in range(14):
            ang = (s / float(14)) * 2.0 * math.pi
            lx = jx + math.cos(ang) * rx_c
            lz = max(0.022, 0.066 + math.sin(ang) * rz_c)
            ring.append((lx, yv, lz))
        col_rings.append(ring)
    add_loft(bm, col_rings, m_cl, UV_DARK_LEATH, closed_ring=True, flip=True, smooth=True)

    # Heavy brass center-front utility zipper placket running down front (+Z face)!
    add_box(bm, (jx, -0.325, 0.146), (0.014, 0.545, 0.009), m_cl, UV_DARK_LEATH, bevel=0.0018)
    add_box(bm, (jx, -0.325, 0.150), (0.0055, 0.530, 0.004), m_mt, UV_BRASS_KNRL)
    add_box(bm, (jx, -0.108, 0.155), (0.009, 0.024, 0.004), m_mt, UV_BRASS_RAW, rot_yxz_deg=(0.0, 12.0, 0.0))

    # Twin 3D buttoned bellows chest utility pockets + lower hand-warmer pockets + brass snaps!
    for sx in (-1.0, 1.0):
        px = jx + sx * 0.066
        add_box(bm, (px, -0.245, 0.138), (0.076, 0.094, 0.016), m_cl, UV_QUILT_CANV, rot_yxz_deg=(sx * 18.0, 0.0, 0.0), bevel=0.0025)
        add_box(bm, (px, -0.202, 0.144), (0.080, 0.026, 0.012), m_cl, UV_DARK_LEATH, rot_yxz_deg=(sx * 18.0, 0.0, 0.0), bevel=0.0018)
        add_lathe_y(bm, (px, -0.205, 0.151), [(0.0, 0.0045), (0.0025, 0.0040)], 8, m_mt, UV_BRASS_RAW, rot_yxz_deg=(sx * 18.0, 90.0, 0.0))
        add_box(bm, (jx + sx * 0.078, -0.455, 0.134), (0.084, 0.114, 0.018), m_cl, UV_QUILT_CANV, rot_yxz_deg=(sx * 22.0, 0.0, 0.0), bevel=0.0025)
        add_box(bm, (jx + sx * 0.078, -0.404, 0.141), (0.087, 0.022, 0.011), m_cl, UV_DARK_LEATH, rot_yxz_deg=(sx * 22.0, 0.0, 0.0), bevel=0.0018)

    return finalize_prop_obj("DoorWall_CoatRack_Jacket", bm, mat_list, snap_z_min=True)


# ---------------------------------------------------------------------------
# PROP 7: ShelfTop_RolledPlans (y_min = 0.0)
#   Leather-strapped pyramidal bundle of 5 rolled structural blueprints + heavy-duty steel measuring tape
# ---------------------------------------------------------------------------
def build_shelf_rolled_plans(mat_list: list, m_idx: dict) -> bpy.types.Object:
    bm = bmesh.new()
    m_bp = m_idx["binders_print"]
    m_cl = m_idx["canvas_leather"]
    m_mt = m_idx["metal"]
    m_sh = m_idx["safety_shell"]

    # --- A. Pyramidal Bundle of 5 Hollow Rolled Structural Blueprints (left/center: x in [-0.29, +0.16]) ---
    # (cx, cy, cz, length_x, radius, outer_uv, inner_uv)
    rolls = [
        (-0.065, 0.028, -0.056, 0.450, 0.028, UV_ROLL_BLUE,  UV_ROLL_CREAM),  # Bottom rear
        (-0.055, 0.029, +0.002, 0.475, 0.029, UV_ROLL_CREAM, UV_ROLL_BLUE),   # Bottom mid
        (-0.072, 0.027, +0.058, 0.435, 0.027, UV_ROLL_BLUE,  UV_ROLL_CREAM),  # Bottom front
        (-0.060, 0.076, -0.026, 0.465, 0.026, UV_ROLL_CREAM, UV_ROLL_BLUE),   # Upper rear
        (-0.050, 0.075, +0.030, 0.445, 0.025, UV_ROLL_BLUE,  UV_ROLL_CREAM),  # Upper front
    ]
    for cx, cy, cz, length, rad, uv_out, uv_in in rolls:
        # True hollow rolled cylinder: outer wall + bevel paper lip + deep inner hollow spiral!
        hl = length * 0.5
        r_in = rad * 0.66
        # Profile along +Y (then rotated 90 deg around Z so axis lies along X!)
        # Outer cylinder (-hl -> +hl) -> end lip -> recessed inner cavity -> other end lip!
        prof_out = [(-hl, rad), (+hl, rad)]
        add_lathe_y(bm, (cx, cy, cz), prof_out, 14, m_bp, uv_out, rot_yxz_deg=(0.0, 0.0, 90.0), cap_bottom=False, cap_top=False, smooth=True)
        # Curled paper spiral end-rings at BOTH ends so they look authentically hollow & rolled!
        for sgn in (-1.0, 1.0):
            x_end = cx + sgn * hl
            # End-cap ring + inner hollow tube (recessed 3.5 cm inward!)
            n_s = 14
            r_outer = []
            r_inner = []
            r_deep = []
            for k in range(n_s):
                ang = (k / float(n_s)) * 2.0 * math.pi
                # Spiral offset makes the paper roll edge visibly stepped!
                sp = (k / float(n_s)) * 0.003
                ca, sa = math.cos(ang), math.sin(ang)
                r_outer.append((x_end, cy + sa * (rad + sp), cz + ca * (rad + sp)))
                r_inner.append((x_end, cy + sa * r_in, cz + ca * r_in))
                r_deep.append((x_end - sgn * 0.038, cy + sa * (r_in * 0.92), cz + ca * (r_in * 0.92)))
            # Connect outer -> inner rim -> deep cavity
            add_loft(bm, [r_outer, r_inner, r_deep], m_bp, uv_in, closed_ring=True, cap_end=True, flip=(sgn < 0), smooth=True)

    # --- B. Two Espresso Bridle-Leather Cinch Straps + Brass Roller Buckles wrapping the bundle! ---
    # Contoured strap path wrapping snugly around the 5-roll pyramid cross-section (in Y-Z plane!)
    strap_yz = [
        (0.002, -0.062),
        (0.002, +0.062),
        (0.028, +0.087),
        (0.078, +0.057),
        (0.103, +0.026),
        (0.104, -0.026),
        (0.080, -0.055),
        (0.028, -0.086),
    ]
    for sx in (-0.175, +0.055):
        sw = 0.022  # 22 mm wide leather strap
        st = 0.0045
        rings_s = []
        for dx_off in (-sw * 0.5, +sw * 0.5):
            r_out_s = []
            for py, pz in strap_yz:
                r_out_s.append((sx + dx_off, py, pz))
            rings_s.append(r_out_s)
        # Outer leather surface + thick raised band
        add_loft(bm, rings_s, m_cl, UV_DARK_LEATH, closed_ring=True, flip=False, smooth=False)
        # Inner strap thickness loop + side walls via slim swept strap segments
        for i in range(len(strap_yz)):
            y0, z0 = strap_yz[i]
            y1, z1 = strap_yz[(i + 1) % len(strap_yz)]
            my, mz = (y0 + y1) * 0.5, (z0 + z1) * 0.5
            seg_len = math.hypot(y1 - y0, z1 - z0) + 0.003
            ang_deg = math.degrees(math.atan2(y1 - y0, z1 - z0))
            add_box(bm, (sx, my, mz), (sw, st, seg_len), m_cl, UV_DARK_LEATH, rot_yxz_deg=(0.0, -ang_deg, 0.0))
        # Machined brass roller buckle on top crown of each strap!
        add_box(bm, (sx, 0.108, 0.000), (sw + 0.007, 0.007, 0.028), m_mt, UV_BRASS_RAW, bevel=0.0012)
        add_box(bm, (sx, 0.109, 0.000), (sw - 0.004, 0.004, 0.016), m_cl, UV_DARK_LEATH)  # leather tongue passing through buckle
        add_lathe_y(bm, (sx, 0.111, +0.002), [(-0.012, 0.0022), (+0.012, 0.0022)], 8, m_mt, UV_BRASS_RAW, rot_yxz_deg=(0.0, 0.0, 90.0))

    # --- C. Heavy-Duty Surveyor's Steel Measuring Tape resting beside the rolled plans (right: x = +0.235) ---
    tx, tz, tyaw = +0.235, +0.022, -26.0
    # Rounded-square orange housing + black rubber perimeter bumper!
    add_box(bm, (tx, 0.037, tz), (0.074, 0.072, 0.032), m_sh, UV_TAPE_ORANGE, rot_yxz_deg=(tyaw, 0.0, 0.0),
            face_uvs={"+z": UV_TAPE_BADGE, "-z": UV_TAPE_BADGE}, bevel=0.011)
    # Dark elastomer rubber wrap grip on top & rear corners
    add_box(bm, (tx, 0.038, tz), (0.077, 0.075, 0.020), m_sh, UV_TAPE_RUBBER, rot_yxz_deg=(tyaw, 0.0, 0.0), bevel=0.012)
    # Top thumb blade-lock slider button
    sl_off = grot(-0.026, 0.056, 0.0, tyaw)
    add_box(bm, (tx + sl_off[0], sl_off[1], tz + sl_off[2]), (0.016, 0.022, 0.014), m_sh, UV_TAPE_RUBBER, rot_yxz_deg=(tyaw, 0.0, 32.0), bevel=0.002)
    # Brushed steel belt clip on rear side (-Z)
    cl_off = grot(0.0, 0.038, -0.019, tyaw)
    add_box(bm, (tx + cl_off[0], cl_off[1], tz + cl_off[2]), (0.020, 0.048, 0.004), m_mt, UV_STEEL_RAW, rot_yxz_deg=(tyaw, 0.0, 0.0), bevel=0.0008)
    # Extended 8.2 cm yellow metric steel tape blade sticking out cleanly along -X (toward rolled plans)!
    bl_len = 0.082
    bl_off = grot(-0.037 - bl_len * 0.5, 0.0045, 0.0, tyaw)
    add_box(bm, (tx + bl_off[0], bl_off[1], tz + bl_off[2]), (bl_len, 0.0018, 0.019), m_bp, UV_TAPE_BLADE,
            rot_yxz_deg=(tyaw, 0.0, 0.0), face_uvs={"+y": UV_TAPE_BLADE})
    # Bent stainless steel measuring end-hook at tip of blade!
    hk_off = grot(-0.037 - bl_len - 0.001, 0.007, 0.0, tyaw)
    add_box(bm, (tx + hk_off[0], hk_off[1], tz + hk_off[2]), (0.003, 0.012, 0.020), m_mt, UV_STEEL_RAW, rot_yxz_deg=(tyaw, 0.0, 0.0))

    return finalize_prop_obj("ShelfTop_RolledPlans", bm, mat_list, snap_y_min=True)


# ---------------------------------------------------------------------------
# MAIN BUILDER & GLB EXPORTER
# ---------------------------------------------------------------------------
def build_all() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex_suite = build_pbr_texture_suite()
    mat_list, m_idx = create_materials(tex_suite)

    props = [
        build_wall_art_blueprint(mat_list, m_idx),
        build_wall_art_bridge(mat_list, m_idx),
        build_desk_plumb_bob_tray(mat_list, m_idx),
        build_desk_calipers_and_binders(mat_list, m_idx),
        build_caddy_gloves_and_hardhat(mat_list, m_idx),
        build_door_wall_coat_rack_jacket(mat_list, m_idx),
        build_shelf_rolled_plans(mat_list, m_idx),
    ]

    # Audit tris, materials, and Godot-space AABB for every prop!
    total_tris = 0
    used_mats = set()
    per_obj = {}
    for obj in props:
        me = obj.data
        tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
        total_tris += tris
        for m in me.materials:
            if m is not None:
                used_mats.add(m.name)
        xs, ys, zs = [], [], []
        for v in me.vertices:
            # Blender (bx, by, bz) -> Godot (bx, bz, -by)
            xs.append(v.co.x)
            ys.append(v.co.z)
            zs.append(-v.co.y)
        per_obj[obj.name] = {
            "tris": tris,
            "godot_min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            "godot_max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
            "godot_size": [round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), round(max(zs) - min(zs), 4)],
        }

    stats = {
        "berth": "H1_B1_Nadya_Koroleva",
        "total_tris": total_tris,
        "tris_budget": 12000,
        "material_count": len(used_mats),
        "materials_budget": 6,
        "materials": sorted(used_mats),
        "props": per_obj,
    }
    with open(STATS_JSON, "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)

    print("=" * 78)
    print(f"[H1_B1_NADYA] TOTAL TRIS : {total_tris:,} / 12,000")
    print(f"[H1_B1_NADYA] MATERIALS  : {len(used_mats)} / 6 -> {sorted(used_mats)}")
    for name, info in per_obj.items():
        print(f"  {name:34s}: {info['tris']:5,d} tris | min={info['godot_min']} max={info['godot_max']} size={info['godot_size']}")
    print("=" * 78)

    assert total_tris <= 12000, f"Exceeded 12,000 tri budget: {total_tris}"
    assert len(used_mats) <= 6, f"Exceeded 6 material budget: {len(used_mats)}"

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
    print(f"[H1_B1_NADYA] Exported GLB -> {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    build_all()
