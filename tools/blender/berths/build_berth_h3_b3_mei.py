"""
build_berth_h3_b3_mei.py — Museum-Grade Pure-Gemini-Neon Hero Prop Pack
Berth: H3 B3 — Lin Mei-Hua ("Mei"), Materials Scientist (Basalt Ceramics, Spun Rockwool & Glass, Vesta ISRU)
Room Geometry: East Berth (in_dir = -1.0), 3200K warm lighting, twilight-cobalt & burnt-amber palette.

Produces:
  - game/assets/props/berths/berth_h3_b3_mei_props.glb
    Self-contained glTF 2.0 GLB (<= 12,000 tris, EXACTLY 6 packed PBR materials, 0 extra lights, 0 AI image gen!)

6 Exact Named Top-Level Nodes (Godot Y-Up coordinates via gvec(gx, gy, gz) -> Blender(gx, -gz, gy)):
  1. WallArt_South_BlueSunsetGrid   (0.90 x 0.64 m 2x2 framed gallery grid, flush back z=-0.023 -> front z=+0.008)
  2. WallArt_North_GlazePhaseChart  (0.64 x 0.40 m framed ternary phase diagram, flush back z=-0.023 -> front z=+0.006)
  3. DeskProp_AstroCameraRig        (y_min = 0.000: mirrorless camera + 300mm APO astro-lens + PEEK cradle)
  4. DeskProp_BasaltGlassMarbles    (y_min = 0.000: fluted ceramic dish + 5 annealed basalt-glass marbles + 3 rockwool plugs + anodized caliper)
  5. Caddy_CameraCaseAndSlippers    (y_min = 0.000: Pelican charcoal hard case w/ burnt-amber latches + twilight-blue indoor slippers)
  6. ShelfTop_CeramicCouponsAndVase (y_min = 0.000: hand-fired sintered ceramic vase & cup + 4 progressive glaze coupons on walnut rail)

Run with Blender 5.3.1:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python "C:\\Users\\Samuel\\Documents\\Mars\\Watney-Protocol\\tools\\blender\\berths\\build_berth_h3_b3_mei.py"
"""

import math
import os
import site
import sys

_user_site = site.getusersitepackages()
if _user_site and os.path.isdir(_user_site) and _user_site not in sys.path:
    sys.path.append(_user_site)

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol"
OUT_GLB = os.path.join(REPO_ROOT, "game", "assets", "props", "berths", "berth_h3_b3_mei_props.glb")
QA_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\berths_qa\h3_b3_mei"
TEX_DIR = os.path.join(QA_DIR, "tex_cache")
FONT_DIR = r"C:\Windows\Fonts"

os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Coordinate helpers: Godot (gx, gy, gz) -> Blender (gx, -gz, gy)
# Under glTF export_yup=True, Blender (bx, by, bz) exports to glTF (bx, bz, -by) == (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gmat_rot_y(yaw_rad: float) -> Matrix:
    """Rotation around Godot +Y axis (which is Blender +Z axis)."""
    return Matrix.Rotation(yaw_rad, 4, "Z")


def gmat_rot_x(pitch_rad: float) -> Matrix:
    """Rotation around Godot +X axis (which is Blender +X axis)."""
    return Matrix.Rotation(pitch_rad, 4, "X")


def gmat_rot_z(roll_rad: float) -> Matrix:
    """Rotation around Godot +Z axis (which is Blender -Y axis)."""
    return Matrix.Rotation(-roll_rad, 4, "Y")


def gmat_trs(tx: float, ty: float, tz: float, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Matrix:
    """Godot TRS transform matrix in Blender space (order: Y -> X -> Z, matching Godot Euler YXZ)."""
    t = Matrix.Translation(gvec(tx, ty, tz))
    r = gmat_rot_y(ry) @ gmat_rot_x(rx) @ gmat_rot_z(rz)
    return t @ r


# ---------------------------------------------------------------------------
# Font & procedural texture utilities
# ---------------------------------------------------------------------------
def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = os.path.join(FONT_DIR, name)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    for fallback in ("bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf", "consola.ttf", "arial.ttf"):
        fp = os.path.join(FONT_DIR, fallback)
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def value_noise_2d(h: int, w: int, scale: int, seed: int = 0) -> np.ndarray:
    """Fast tileable bilinear value noise in [0, 1] using NumPy."""
    rng = np.random.default_rng(seed)
    gh = max(2, h // scale)
    gw = max(2, w // scale)
    grid = rng.random((gh, gw), dtype=np.float32)
    ys = np.linspace(0, gh, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, gw, w, endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32) % gh
    x0 = np.floor(xs).astype(np.int32) % gw
    y1 = (y0 + 1) % gh
    x1 = (x0 + 1) % gw
    fy = ys - np.floor(ys)
    fx = xs - np.floor(xs)
    # smoothstep
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    c00 = grid[y0[:, None], x0[None, :]]
    c10 = grid[y0[:, None], x1[None, :]]
    c01 = grid[y1[:, None], x0[None, :]]
    c11 = grid[y1[:, None], x1[None, :]]
    top = c00 * (1.0 - fx[None, :]) + c10 * fx[None, :]
    bot = c01 * (1.0 - fx[None, :]) + c11 * fx[None, :]
    return top * (1.0 - fy[:, None]) + bot * fy[:, None]


def fbm_2d(h: int, w: int, scales=(64, 32, 16, 8, 4), weights=(0.45, 0.25, 0.15, 0.10, 0.05), seed=42) -> np.ndarray:
    out = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for idx, (sc, wt) in enumerate(zip(scales, weights)):
        out += wt * value_noise_2d(h, w, sc, seed + idx * 131)
        wsum += wt
    return out / max(1e-6, wsum)


def height_to_normal_rgb(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert float32 heightfield (H, W) in [0, 1] to uint8 OpenGL (+Y up) tangent-space normal map."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy_pil = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    # In PIL, y increases downward; OpenGL +Y points upward -> flip y sign so ny = +gy_pil
    nx = -gx
    ny = gy_pil
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(arr: np.ndarray, path: str) -> str:
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(path, "PNG")
    return path


# ===========================================================================
# 1. GENERATE 2K ASTROPHOTOGRAPHY GALLERY ATLAS (2048 x 1440)
#    4 distinct museum-matted prints in 2x2 quadrants:
#      TL (u:0..0.5, v:0.5..1.0): Pale Blue Martian Sunset Halo over Arcadia Dunes
#      TR (u:0.5..1, v:0.5..1.0): Phobos Transiting Starry Martian Dusk Horizon
#      BL (u:0..0.5, v:0.0..0.5): Earth & Moon Bright Blue Double-Star over Dark Ridges
#      BR (u:0.5..1, v:0.0..0.5): Milky Way Zenith over H1-H3 Glowing Airlock Windows
# ===========================================================================
def generate_astro_gallery_2k() -> str:
    W, H = 2048, 1440
    CW, CH = W // 2, H // 2  # 1024 x 720 per gallery print
    canvas = Image.new("RGB", (W, H), (235, 231, 223))

    def paint_mat_and_paste(qx: int, qy: int, photo_rgb: np.ndarray, title: str, exif: str):
        x0, y0 = qx * CW, qy * CH
        # Subtle warm-ivory museum archival mat board with fine paper grain
        rng = np.random.default_rng(100 + qx * 7 + qy * 13)
        mat = np.full((CH, CW, 3), (236, 232, 224), dtype=np.float32)
        mat += rng.normal(0.0, 1.8, (CH, CW, 1)).astype(np.float32)
        mat_img = Image.fromarray(np.clip(mat, 0, 255).astype(np.uint8), "RGB")
        draw = ImageDraw.Draw(mat_img)

        ml, mr, mt, mb = 48, 48, 42, 74
        pw, ph = CW - ml - mr, CH - mt - mb  # 928 x 604
        # Soft bevel shadow inside museum mat cut
        draw.rectangle([ml - 4, mt - 4, ml + pw + 3, mt + ph + 3], fill=(195, 190, 180))
        draw.rectangle([ml - 2, mt - 2, ml + pw + 1, mt + ph + 1], fill=(246, 243, 236))

        ph_img = Image.fromarray(np.clip(photo_rgb, 0, 255).astype(np.uint8), "RGB").resize(
            (pw, ph), Image.Resampling.LANCZOS
        )
        mat_img.paste(ph_img, (ml, mt))

        # Subtle crisp hair-thin ink border around print
        draw.rectangle([ml, mt, ml + pw - 1, mt + ph - 1], outline=(28, 32, 40), width=1)

        # Museum caption & camera telemetry in bottom mat margin
        f_title = load_font("bahnschrift.ttf", 20)
        f_exif = load_font("consola.ttf", 16)
        draw.text((ml + 2, mt + ph + 16), title, fill=(44, 48, 56), font=f_title)
        bbox = draw.textbbox((0, 0), exif, font=f_exif)
        ew = bbox[2] - bbox[0]
        draw.text((ml + pw - ew - 2, mt + ph + 20), exif, fill=(96, 102, 114), font=f_exif)

        canvas.paste(mat_img, (x0, y0))

    pw, ph = 928, 604
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    nx = xx / float(pw)
    ny = yy / float(ph)

    # --- PRINT 1 (TL): Pale Blue Martian Sunset Halo over Arcadia Dunes ---
    # Authentic Martian Mie forward-scattering: warm butterscotch zenith -> dusty violet-slate -> luminous pale cyan-blue halo!
    sun_x, sun_y = 0.51, 0.635
    dx = (nx - sun_x) * (pw / float(ph))
    dy = ny - sun_y
    r_sun = np.sqrt(dx * dx + dy * dy)
    r_ell = np.sqrt((dx * 0.62) ** 2 + (dy * 1.35) ** 2)

    sky_top = np.array([62.0, 44.0, 42.0], dtype=np.float32)       # deep dusty mauve-ochre zenith
    sky_mid = np.array([124.0, 96.0, 88.0], dtype=np.float32)      # dusty Martian twilight salmon-taupe
    sky_hor = np.array([154.0, 140.0, 134.0], dtype=np.float32)    # luminous horizon dust deck
    t_sky = np.clip(ny / 0.72, 0.0, 1.0)
    sky = (1.0 - t_sky[..., None]) ** 1.4 * sky_top + (2.0 * t_sky * (1.0 - t_sky))[..., None] * sky_mid + (t_sky ** 1.5)[..., None] * sky_hor

    # Broad Mie pale-blue scattering aureole (iconic Curiosity/Perseverance blue sunset!)
    mie_wide = np.exp(-((r_ell / 0.42) ** 1.45))
    mie_core = np.exp(-((r_sun / 0.145) ** 1.65))
    blue_tint = np.array([115.0, 178.0, 224.0], dtype=np.float32)
    ice_core = np.array([218.0, 240.0, 255.0], dtype=np.float32)
    sky = sky * (1.0 - 0.78 * mie_wide[..., None]) + blue_tint * (0.88 * mie_wide[..., None])
    sky = sky + ice_core * (0.72 * mie_core[..., None])

    # Crisp small Martian solar disk (0.35 deg angular diameter) — pure luminous core (never darker than clipped corona!)
    disk = np.clip(1.0 - np.maximum(0.0, r_sun - 0.014) / 0.010, 0.0, 1.0)
    sky = np.clip(sky, 0.0, 255.0)
    sky = np.maximum(sky, np.array([252.0, 254.0, 255.0]) * disk[..., None])

    # High-altitude thin Martian CO2 ice cirrus bands catching pale silvery-blue dusk light
    cirrus_n = fbm_2d(ph, pw, scales=(96, 48, 24, 12), weights=(0.5, 0.25, 0.15, 0.10), seed=101)
    band_env = np.exp(-(((ny - 0.34) / 0.15) ** 2)) + 0.7 * np.exp(-(((ny - 0.50) / 0.09) ** 2))
    cirrus = np.clip((cirrus_n - 0.48) * 2.8, 0.0, 1.0) * band_env
    cirrus_col = np.array([152.0, 188.0, 218.0]) * (0.45 + 0.55 * mie_wide[..., None])
    sky = sky * (1.0 - 0.35 * cirrus[..., None]) + cirrus_col * (0.35 * cirrus[..., None])

    # Layered Arcadia Planitia horizon mesas & wind-sculpted barchan dunes
    h1 = 0.675 + 0.018 * np.sin(nx * 5.2 + 0.4) + 0.010 * np.cos(nx * 13.0) + 0.005 * np.sin(nx * 29.0)
    h2 = 0.725 + 0.026 * np.sin(nx * 4.1 + 1.8) + 0.014 * np.sin(nx * 9.6 - 0.5)
    h3 = 0.795 + 0.036 * np.sin(nx * 3.4 - 0.8) + 0.020 * np.cos(nx * 7.8 + 1.2)
    h4 = 0.875 + 0.028 * np.sin(nx * 5.5 + 2.4) + 0.012 * np.sin(nx * 15.0)

    dune_tex = fbm_2d(ph, pw, scales=(64, 24, 8), weights=(0.5, 0.35, 0.15), seed=109)
    ripple = 0.5 + 0.5 * np.sin((nx * 60.0 + ny * 22.0) + dune_tex * 4.0)

    img1 = sky.copy()
    # Far crater rim (hazy violet-slate silhouette)
    m1 = ny > h1
    c1 = np.array([58.0, 56.0, 68.0]) + np.array([24.0, 32.0, 44.0]) * mie_wide[..., None]
    img1[m1] = c1[m1]
    # Mid ridge
    m2 = ny > h2
    rim2 = np.exp(-np.maximum(0.0, (ny - h2) / 0.012)) * (0.35 + 0.65 * mie_wide)
    c2 = np.array([42.0, 34.0, 38.0]) + np.array([58.0, 86.0, 114.0]) * rim2[..., None]
    img1[m2] = c2[m2]
    # Sweeping dark basaltic Arcadia dune field
    m3 = ny > h3
    rim3 = np.exp(-np.maximum(0.0, (ny - h3) / 0.016)) * (0.28 + 0.72 * mie_wide)
    c3 = (np.array([28.0, 21.0, 22.0]) + ripple[..., None] * np.array([10.0, 9.0, 11.0])
          + np.array([52.0, 74.0, 98.0]) * rim3[..., None])
    img1[m3] = c3[m3]
    # Foreground dark basalt crest
    m4 = ny > h4
    c4 = np.array([16.0, 12.0, 13.0]) + ripple[..., None] * np.array([7.0, 5.0, 5.0])
    img1[m4] = c4[m4]

    # Subtle authentic astrophotography film grain & vignette
    rng1 = np.random.default_rng(111)
    vig = 1.0 - 0.22 * ((nx - 0.5) ** 2 + (ny - 0.5) ** 2) * 2.0
    img1 = img1 * vig[..., None] + rng1.normal(0.0, 1.4, img1.shape)
    paint_mat_and_paste(0, 0, img1, "ARCADIA PLANITIA · BLUE SUNSET", "SOL 388 · 300mm APO f/4 · 1/60s ISO 200")

    # --- PRINT 2 (TR): Phobos Transiting a Starry Martian Dusk Horizon ---
    t2 = np.clip(ny / 0.84, 0.0, 1.0)
    z_col = np.array([9.0, 14.0, 32.0], dtype=np.float32)          # deep zenith cobalt-black
    m_col = np.array([26.0, 38.0, 72.0], dtype=np.float32)         # indigo dusk band
    h_col = np.array([148.0, 96.0, 72.0], dtype=np.float32)        # warm amber-violet Martian horizon glow
    img2 = (1.0 - t2[..., None]) ** 1.6 * z_col + (2.0 * t2 * (1.0 - t2))[..., None] * m_col + (t2 ** 3.2)[..., None] * h_col

    # Add realistic starry field with stellar color temperatures
    rng2 = np.random.default_rng(202)
    star_colors = [
        np.array([200.0, 224.0, 255.0]),  # O/B blue-white
        np.array([248.0, 248.0, 255.0]),  # A/F white
        np.array([255.0, 232.0, 185.0]),  # G/K warm gold
        np.array([255.0, 186.0, 140.0]),  # M amber-red
    ]
    for _ in range(420):
        sx = rng2.uniform(8, pw - 8)
        sy = rng2.uniform(8, ph * 0.78)
        ext = float(np.clip(1.0 - (sy / (ph * 0.82)) ** 2.2, 0.15, 1.0))
        mag = rng2.exponential(0.55)
        rad = 0.7 + min(2.4, mag * 0.85)
        bright = min(1.0, 0.25 + mag * 0.45) * ext
        scol = star_colors[int(rng2.integers(0, len(star_colors)))]
        ix0, ix1 = max(0, int(sx - rad * 3)), min(pw, int(sx + rad * 3) + 1)
        iy0, iy1 = max(0, int(sy - rad * 3)), min(ph, int(sy + rad * 3) + 1)
        dy_s = yy[iy0:iy1, ix0:ix1] - sy
        dx_s = xx[iy0:iy1, ix0:ix1] - sx
        g = np.exp(-(dx_s * dx_s + dy_s * dy_s) / (rad * rad * 0.9))
        img2[iy0:iy1, ix0:ix1] += scol * (g[..., None] * bright)

    # Render Phobos (irregular cratered moonlet with Stickney basin & crescent terminator!)
    px_c, py_c = pw * 0.56, ph * 0.37
    p_rx, p_ry = 34.0, 27.5
    dxp = (xx - px_c)
    dyp = (yy - py_c)
    # Slight tilt angle
    ca, sa = math.cos(0.32), math.sin(0.32)
    ux = (dxp * ca + dyp * sa) / p_rx
    uy = (-dxp * sa + dyp * ca) / p_ry
    ang = np.arctan2(uy, ux)
    # Potato-like multi-harmonic limb profile of Phobos
    limb_r = 1.0 + 0.08 * np.cos(2.0 * ang - 0.4) + 0.055 * np.sin(3.0 * ang + 0.9) - 0.04 * np.cos(5.0 * ang)
    rad_p = np.sqrt(ux * ux + uy * uy) / limb_r
    # Subtle atmospheric scattering aura only on sunlit limb
    sun_side = np.clip(-ux * 0.68 - uy * 0.34, 0.0, 1.0)
    p_glow = np.exp(-((rad_p - 0.96) / 0.32) ** 2) * (rad_p > 0.98) * (0.08 + 0.14 * sun_side)
    img2 += np.array([150.0, 175.0, 215.0]) * p_glow[..., None]

    # 3D sphere-like normal + Stickney crater + grooves on Phobos
    nz_p = np.sqrt(np.clip(1.0 - np.minimum(rad_p, 1.0) ** 2, 0.0, 1.0))
    lx, ly, lz = -0.68, -0.34, 0.65  # grazing dusk sunlight from lower-left/left
    ndotl = np.clip(ux * lx + uy * ly + nz_p * lz, 0.0, 1.0)
    # Subtle Mars-shine on dark limb
    mars_fill = np.clip(-ux * 0.4 + uy * 0.6 + nz_p * 0.2, 0.0, 1.0) * 0.14
    p_noise = fbm_2d(ph, pw, scales=(24, 12, 6), weights=(0.5, 0.3, 0.2), seed=215)
    # Stickney crater depression near (-0.32, -0.10)
    d_stick = np.sqrt((ux + 0.34) ** 2 + (uy + 0.08) ** 2)
    stick_shade = 1.0 - 0.45 * np.exp(-((d_stick / 0.28) ** 2)) + 0.22 * np.exp(-(((d_stick - 0.29) / 0.06) ** 2))
    # Characteristic Phobos parallel regolith grooves
    grooves = 0.92 + 0.08 * np.sin((ux * 18.0 + uy * 7.0) + p_noise * 3.0)
    albedo_p = (0.65 + 0.35 * p_noise) * stick_shade * grooves
    lit_p = (ndotl ** 0.72)[..., None] * np.array([218.0, 196.0, 178.0]) + mars_fill[..., None] * np.array([155.0, 96.0, 72.0])
    phobos_col = lit_p * albedo_p[..., None] + np.array([12.0, 15.0, 26.0])
    # Anti-aliased limb edge
    edge_aa = np.clip((1.0 - rad_p) * 18.0, 0.0, 1.0)
    img2 = img2 * (1.0 - edge_aa[..., None]) + phobos_col * edge_aa[..., None]

    # Silhouette jagged horizon ridges of Erebus / Phlegra Montes
    r_far = 0.77 + 0.032 * np.sin(nx * 6.5 + 0.7) + 0.015 * np.cos(nx * 19.0) + 0.008 * np.sin(nx * 41.0)
    r_near = 0.84 + 0.028 * np.cos(nx * 5.0 - 0.6) + 0.016 * np.sin(nx * 14.5)
    img2[ny > r_far] = np.array([22.0, 20.0, 30.0])
    img2[ny > r_near] = np.array([10.0, 11.0, 16.0])
    img2 = img2 * vig[..., None] + rng2.normal(0.0, 1.3, img2.shape)
    paint_mat_and_paste(1, 0, img2, "PHOBOS TRANSIT · EREBUS RIDGE", "SOL 404 · 300mm APO f/4 · 4s TRACKED")

    # --- PRINT 3 (BL): Earth & Moon as Bright Blue Double-Star above Dark Ridges ---
    t3 = np.clip(ny / 0.82, 0.0, 1.0)
    img3 = (
        (1.0 - t3[..., None]) ** 1.3 * np.array([7.0, 12.0, 28.0])
        + (t3 ** 1.8)[..., None] * np.array([34.0, 52.0, 86.0])
    )
    # Subtle evening dust sheen near horizon
    hz3 = np.exp(-(((ny - 0.74) / 0.12) ** 2))
    img3 += hz3[..., None] * np.array([42.0, 48.0, 62.0])

    # Delicate crisp starfield
    rng3 = np.random.default_rng(303)
    for _ in range(360):
        sx = rng3.uniform(8, pw - 8)
        sy = rng3.uniform(8, ph * 0.72)
        mag = rng3.exponential(0.45)
        rad = 0.65 + min(1.8, mag * 0.7)
        bright = min(0.88, 0.22 + mag * 0.38)
        scol = star_colors[int(rng3.integers(0, len(star_colors)))]
        ix0, ix1 = max(0, int(sx - rad * 3)), min(pw, int(sx + rad * 3) + 1)
        iy0, iy1 = max(0, int(sy - rad * 3)), min(ph, int(sy + rad * 3) + 1)
        g = np.exp(-((xx[iy0:iy1, ix0:ix1] - sx) ** 2 + (yy[iy0:iy1, ix0:ix1] - sy) ** 2) / (rad * rad))
        img3[iy0:iy1, ix0:ix1] += scol * (g[..., None] * bright)

    # EARTH — luminous pale-blue beacon with crisp 4-point telephoto diffraction spikes!
    ex, ey = pw * 0.44, ph * 0.37
    dxe, dye = xx - ex, yy - ey
    re = np.sqrt(dxe * dxe + dye * dye)
    earth_glow = np.exp(-((re / 58.0) ** 1.25)) * 0.42 + np.exp(-((re / 16.0) ** 1.4)) * 0.95
    earth_core = np.exp(-((re / 5.2) ** 2.0)) * 1.4
    # 4-point optical diffraction spikes (45 deg rotated slightly)
    sp_u = dxe * 0.96 + dye * 0.28
    sp_v = -dxe * 0.28 + dye * 0.96
    spike1 = np.exp(-(sp_v ** 2) / 2.2) * np.exp(-np.abs(sp_u) / 48.0)
    spike2 = np.exp(-(sp_u ** 2) / 2.2) * np.exp(-np.abs(sp_v) / 48.0)
    spikes = (spike1 + spike2) * 0.78
    img3 += np.array([105.0, 185.0, 255.0]) * earth_glow[..., None]
    img3 += np.array([225.0, 245.0, 255.0]) * (earth_core + spikes)[..., None]

    # MOON — smaller luminous pearl-silver companion star right beside Earth!
    mx, my = ex + 44.0, ey + 17.0
    rm = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    moon_glow = np.exp(-((rm / 18.0) ** 1.4)) * 0.55 + np.exp(-((rm / 3.4) ** 2.0)) * 1.25
    img3 += np.array([210.0, 220.0, 232.0]) * moon_glow[..., None]

    # Sweeping dark Martian caldera ridge & foreground basalt outcrop
    cr1 = 0.71 + 0.045 * np.sin(nx * 3.1 + 2.3) + 0.014 * np.cos(nx * 11.0)
    cr2 = 0.80 - 0.055 * nx + 0.025 * np.sin(nx * 6.8 + 0.4) + 0.010 * np.sin(nx * 24.0)
    cr3 = 0.86 + 0.032 * np.sin(nx * 4.4 - 1.1)
    img3[ny > cr1] = np.array([22.0, 28.0, 44.0])
    img3[ny > cr2] = np.array([13.0, 16.0, 24.0])
    img3[ny > cr3] = np.array([8.0, 9.0, 13.0])
    img3 = img3 * vig[..., None] + rng3.normal(0.0, 1.3, img3.shape)
    paint_mat_and_paste(0, 1, img3, "TERRA & LUNA · EVENING STAR", "SOL 411 · 300mm APO f/4 · 8s ISO 800")

    # --- PRINT 4 (BR): Milky Way Zenith over H1-H3 Warm Glowing Airlock Windows ---
    t4 = np.clip(ny / 0.78, 0.0, 1.0)
    img4 = (1.0 - t4[..., None]) * np.array([8.0, 11.0, 24.0]) + t4[..., None] * np.array([20.0, 28.0, 46.0])

    # Diagonal Milky Way galactic arch + glowing star clouds + dark dust rifts!
    # Arch coordinate u_mw along band, v_mw perpendicular distance to galactic plane
    cx_mw = 0.48 + 0.28 * (ny - 0.45) - 0.12 * (ny - 0.45) ** 2
    d_mw = (nx - cx_mw) * 1.15
    mw_noise1 = fbm_2d(ph, pw, scales=(96, 48, 24, 12, 6), weights=(0.35, 0.25, 0.20, 0.12, 0.08), seed=404)
    mw_noise2 = fbm_2d(ph, pw, scales=(64, 32, 16, 8), weights=(0.40, 0.30, 0.20, 0.10), seed=419)
    band = np.exp(-((d_mw / (0.19 + 0.06 * mw_noise1)) ** 2))
    core_bright = np.exp(-(((ny - 0.42) / 0.34) ** 2)) * band
    # Dark Great Rift dust lane running through center of Milky Way!
    rift_center = d_mw + 0.045 * (mw_noise2 - 0.5)
    dark_rift = 1.0 - 0.72 * np.exp(-((rift_center / 0.042) ** 2)) * np.clip(mw_noise1 * 1.35, 0.3, 1.0)

    mw_outer = np.array([62.0, 88.0, 136.0]) * (band * mw_noise1 * 1.15)[..., None]
    mw_inner = np.array([218.0, 182.0, 138.0]) * (core_bright * (mw_noise2 ** 1.3) * 1.55)[..., None]
    mw_neb = np.array([156.0, 92.0, 118.0]) * (core_bright * np.clip(mw_noise1 - 0.45, 0.0, 1.0) * 1.2)[..., None]
    img4 += (mw_outer + mw_inner + mw_neb) * dark_rift[..., None]

    # Dense pinpoint starfield concentrated along Milky Way
    rng4 = np.random.default_rng(444)
    for i in range(950):
        if i < 520:
            sy = rng4.uniform(6, ph * 0.72)
            cy_n = sy / float(ph)
            cm = 0.48 + 0.28 * (cy_n - 0.45) - 0.12 * (cy_n - 0.45) ** 2
            sx = np.clip((cm + rng4.normal(0.0, 0.11)) * pw, 6, pw - 6)
        else:
            sx = rng4.uniform(6, pw - 6)
            sy = rng4.uniform(6, ph * 0.74)
        mag = rng4.exponential(0.42)
        rad = 0.55 + min(1.8, mag * 0.65)
        bright = min(1.0, 0.20 + mag * 0.45)
        scol = star_colors[int(rng4.integers(0, len(star_colors)))]
        ix0, ix1 = max(0, int(sx - rad * 3)), min(pw, int(sx + rad * 3) + 1)
        iy0, iy1 = max(0, int(sy - rad * 3)), min(ph, int(sy + rad * 3) + 1)
        g = np.exp(-((xx[iy0:iy1, ix0:ix1] - sx) ** 2 + (yy[iy0:iy1, ix0:ix1] - sy) ** 2) / (rad * rad))
        img4[iy0:iy1, ix0:ix1] += scol * (g[..., None] * bright)

    # Distant Arcadia horizon ridge + flat outpost pad
    pad_y = 0.76
    img4[ny > pad_y] = np.array([14.0, 15.0, 22.0])

    # Draw Arcadia-1 Base H1, H2, H3 vaulted hab domes + tunnels + warm glowing airlock windows!
    img4_pil = Image.fromarray(np.clip(img4, 0, 255).astype(np.uint8), "RGB")
    d4 = ImageDraw.Draw(img4_pil)
    hab_xs = [0.22, 0.50, 0.78]
    ground_py = int(ph * pad_y)
    hab_w = int(pw * 0.175)
    hab_h = int(ph * 0.088)

    # Pressurized connecting tunnels between H1-H2 and H2-H3
    d4.rectangle([int(pw * 0.30), ground_py - 22, int(pw * 0.70), ground_py], fill=(16, 18, 25))
    # Subtle solar array / antenna mast silhouettes behind H1 & H3
    d4.line([(int(pw * 0.10), ground_py), (int(pw * 0.10), ground_py - 88)], fill=(20, 24, 34), width=3)
    d4.ellipse([int(pw * 0.10) - 4, ground_py - 92, int(pw * 0.10) + 4, ground_py - 84], fill=(255, 86, 52))

    # Draw H1, H2, H3 regolith-printed vaulted silhouettes (true wide architectural vaulted proportions)
    for hx_n in hab_xs:
        cx = int(pw * hx_n)
        # Wide barrel-vault roof profile
        d4.pieslice([cx - hab_w // 2 - 12, ground_py - hab_h - 4, cx + hab_w // 2 + 12, ground_py + 28], 180, 360, fill=(14, 16, 23))
        d4.rectangle([cx - hab_w // 2 - 12, ground_py - int(hab_h * 0.44), cx + hab_w // 2 + 12, ground_py + 2], fill=(12, 14, 21))
        # Airlock vestibule bump in center
        d4.rectangle([cx - 22, ground_py - 36, cx + 22, ground_py + 2], fill=(17, 20, 28))

    # Convert back to float for soft warm golden-amber airlock window glow + ground spill!
    img4 = np.asarray(img4_pil, dtype=np.float32)
    win_specs = []
    for idx_h, hx_n in enumerate(hab_xs):
        cx = pw * hx_n
        # Central warm airlock viewport + 2 flanking hab deck windows
        win_specs.append((cx, ground_py - 20.0, 14.0, 12.0, (255.0, 198.0, 108.0)))
        win_specs.append((cx - 46.0, ground_py - 24.0, 11.0, 8.0, (255.0, 178.0, 92.0)))
        win_specs.append((cx + 46.0, ground_py - 24.0, 11.0, 8.0, (255.0, 186.0, 100.0)))
        # Tunnel tiny amber marker lights
        if idx_h < 2:
            win_specs.append((cx + pw * 0.14, ground_py - 12.0, 6.0, 4.0, (245.0, 155.0, 72.0)))

    for wx, wy, ww, wh, wcol in win_specs:
        col_v = np.array(wcol, dtype=np.float32)
        # Crisp glowing glass rectangle
        in_w = (np.abs(xx - wx) <= ww * 0.5) & (np.abs(yy - wy) <= wh * 0.5)
        img4[in_w] = col_v
        # Soft atmospheric halo around window
        r_w = np.sqrt(((xx - wx) / (ww * 2.2)) ** 2 + ((yy - wy) / (wh * 2.4)) ** 2)
        img4 += col_v * (np.exp(-(r_w ** 1.45)) * 0.36)[..., None]
        # Warm light pool reflecting on ground pad below window!
        r_g = np.sqrt(((xx - wx) / (ww * 3.8)) ** 2 + ((yy - (ground_py + 14.0)) / 24.0) ** 2)
        g_mask = (yy > ground_py).astype(np.float32)
        img4 += col_v * (np.exp(-(r_g ** 1.5)) * 0.28 * g_mask)[..., None]

    img4 = img4 * vig[..., None] + rng4.normal(0.0, 1.3, img4.shape)
    paint_mat_and_paste(1, 1, img4, "ARCADIA-1 HAB LINE · GALACTIC CORE", "SOL 418 · 24mm f/1.8 · 25s ISO 1600")

    out_path = os.path.join(TEX_DIR, "mei_astro_gallery_2k.png")
    canvas.save(out_path, "PNG")
    return out_path


# ===========================================================================
# 2. GENERATE 2K BASALT FIBERIZATION PHASE DIAGRAM (2048 x 1280)
#    SiO2 - Al2O3 - FeO BASALT FIBERIZATION PHASE DIAGRAM
#    + 1,350 C Melt Curve & Annealing Ramp Notes
# ===========================================================================
def generate_phase_chart_2k() -> str:
    W, H = 2048, 1280
    rng = np.random.default_rng(777)
    bg = np.full((H, W, 3), (242, 238, 228), dtype=np.float32)
    # Subtle warm archival engineering paper grain
    grain = fbm_2d(H, W, scales=(64, 16, 4), weights=(0.45, 0.35, 0.20), seed=701)
    bg += (grain[..., None] - 0.5) * 9.0 + rng.normal(0.0, 1.4, (H, W, 1))
    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle background drafting grid
    for gx in range(48, W - 48, 32):
        draw.line([(gx, 146), (gx, H - 56)], fill=(195, 198, 206, 65), width=1)
    for gy in range(146, H - 56, 32):
        draw.line([(48, gy), (W - 48, gy)], fill=(195, 198, 206, 65), width=1)

    # Outer frame & deep twilight-cobalt header banner
    draw.rectangle([28, 24, W - 28, H - 24], outline=(32, 46, 74, 255), width=4)
    draw.rectangle([34, 30, W - 34, 134], fill=(28, 42, 72, 255))
    draw.rectangle([34, 134, W - 34, 142], fill=(204, 102, 42, 255))  # burnt-amber accent rule

    f_h1 = load_font("bahnschrift.ttf", 44)
    f_sub = load_font("consola.ttf", 21)
    f_sec = load_font("bahnschrift.ttf", 27)
    f_lbl = load_font("bahnschrift.ttf", 24)
    f_sm = load_font("consola.ttf", 18)
    f_xs = load_font("consola.ttf", 15)
    f_bold = load_font("consolab.ttf", 20)

    draw.text((58, 44), "SiO2 - Al2O3 - FeO  BASALT FIBERIZATION PHASE DIAGRAM", fill=(244, 242, 236, 255), font=f_h1)
    draw.text((58, 98), "VESTA CERAMIC ISRU  ·  ARCADIA PLANITIA REGOLITH FEEDSTOCK  ·  HAB 3 LAB B-03  ·  LIN MEI-HUA",
              fill=(186, 206, 232, 255), font=f_sub)
    # Right badge in header
    draw.rectangle([W - 268, 46, W - 56, 118], outline=(224, 134, 68, 255), width=2)
    draw.text((W - 252, 54), "TMELT = 1,350 C", fill=(248, 178, 108, 255), font=f_bold)
    draw.text((W - 252, 84), "Tg    =   560 C", fill=(176, 214, 248, 255), font=f_bold)

    # -----------------------------------------------------------------------
    # LEFT PANEL: Ternary Gibbs Phase Diagram (SiO2 top, Al2O3 left, FeO+MgO right)
    # -----------------------------------------------------------------------
    v_top = (610.0, 224.0)      # 100% SiO2
    v_left = (140.0, 1038.0)    # 100% Al2O3
    v_right = (1080.0, 1038.0)  # 100% FeO + MgO

    def tern(sio2: float, al2o3: float, feo: float):
        s = max(1e-6, sio2 + al2o3 + feo)
        a, b, c = sio2 / s, al2o3 / s, feo / s
        px = a * v_top[0] + b * v_left[0] + c * v_right[0]
        py = a * v_top[1] + b * v_left[1] + c * v_right[1]
        return (px, py)

    # Shaded translucent phase regions inside triangle
    poly_silica = [tern(100, 0, 0), tern(64, 36, 0), tern(60, 22, 18), tern(62, 0, 38)]
    poly_mullite = [tern(64, 36, 0), tern(0, 100, 0), tern(0, 62, 38), tern(32, 42, 26), tern(60, 22, 18)]
    poly_pyroxene = [tern(62, 0, 38), tern(60, 22, 18), tern(32, 42, 26), tern(24, 18, 58), tern(34, 0, 66)]
    poly_spinel = [tern(34, 0, 66), tern(24, 18, 58), tern(0, 62, 38), tern(0, 0, 100)]
    draw.polygon(poly_silica, fill=(182, 206, 228, 125))
    draw.polygon(poly_mullite, fill=(220, 204, 178, 125))
    draw.polygon(poly_pyroxene, fill=(196, 210, 176, 130))
    draw.polygon(poly_spinel, fill=(214, 162, 138, 125))

    # Highlighted BASALT FIBERIZATION WINDOW (1,320 - 1,410 C)
    poly_fiber = [
        tern(56, 18, 26), tern(52, 10, 38), tern(42, 12, 46),
        tern(40, 22, 38), tern(49, 24, 27)
    ]
    draw.polygon(poly_fiber, fill=(238, 148, 58, 165), outline=(196, 78, 22, 255))
    for i in range(len(poly_fiber)):
        draw.line([poly_fiber[i], poly_fiber[(i + 1) % len(poly_fiber)]], fill=(196, 74, 20, 255), width=4)

    # Internal 10% ternary gridlines
    for pct in range(10, 100, 10):
        col = (84, 96, 114, 110) if pct % 20 == 0 else (120, 128, 142, 65)
        w_ln = 2 if pct % 20 == 0 else 1
        draw.line([tern(pct, 100 - pct, 0), tern(pct, 0, 100 - pct)], fill=col, width=w_ln)
        draw.line([tern(100 - pct, pct, 0), tern(0, pct, 100 - pct)], fill=col, width=w_ln)
        draw.line([tern(100 - pct, 0, pct), tern(0, 100 - pct, pct)], fill=col, width=w_ln)
        if pct % 20 == 0:
            pL = tern(pct, 100 - pct, 0)
            pR = tern(pct, 0, 100 - pct)
            pB = tern(0, 100 - pct, pct)
            draw.text((pL[0] - 42, pL[1] - 10), f"{pct}", fill=(48, 56, 68, 255), font=f_xs)
            draw.text((pR[0] + 12, pR[1] - 10), f"{100 - pct}", fill=(48, 56, 68, 255), font=f_xs)
            draw.text((pB[0] - 12, pB[1] + 10), f"{pct}", fill=(48, 56, 68, 255), font=f_xs)

    # Cotectic phase boundary lines
    for seg in [
        [tern(64, 36, 0), tern(60, 22, 18), tern(62, 0, 38)],
        [tern(60, 22, 18), tern(32, 42, 26), tern(0, 62, 38)],
        [tern(32, 42, 26), tern(24, 18, 58), tern(34, 0, 66)],
    ]:
        draw.line(seg, fill=(44, 52, 66, 235), width=3)

    # Dashed 1,350 C Liquidus Melt Isotherm Curve across basalt field
    iso_pts = [
        tern(68, 12, 20), tern(61, 16, 23), tern(54, 19, 27), tern(48, 20, 32),
        tern(43, 17, 40), tern(41, 10, 49), tern(45, 3, 52)
    ]
    for i in range(len(iso_pts) - 1):
        p0, p1 = iso_pts[i], iso_pts[i + 1]
        steps = 8
        for s in range(0, steps, 2):
            t0, t1 = s / float(steps), min(1.0, (s + 1.2) / float(steps))
            q0 = (p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0)
            q1 = (p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1)
            draw.line([q0, q1], fill=(192, 34, 28, 255), width=5)

    # Outer triangle frame
    draw.polygon([v_top, v_left, v_right], outline=(24, 36, 58, 255))
    draw.line([v_top, v_left, v_right, v_top], fill=(24, 36, 58, 255), width=5)

    # Apex labels
    draw.text((v_top[0] - 58, v_top[1] - 52), "SiO2 (wt%)", fill=(24, 36, 58, 255), font=f_sec)
    draw.text((v_left[0] - 56, v_left[1] + 28), "Al2O3 (wt%)", fill=(24, 36, 58, 255), font=f_sec)
    draw.text((v_right[0] - 104, v_right[1] + 28), "FeO + MgO (wt%)", fill=(24, 36, 58, 255), font=f_sec)

    # Phase Field Titles inside triangle
    p_si = tern(78, 11, 11)
    draw.text((p_si[0] - 72, p_si[1] - 12), "SILICA / GLASS", fill=(36, 62, 92, 255), font=f_bold)
    p_mu = tern(26, 56, 18)
    draw.text((p_mu[0] - 86, p_mu[1] - 12), "ANORTHITE / MULLITE", fill=(86, 66, 42, 255), font=f_bold)
    p_sp = tern(14, 18, 68)
    draw.text((p_sp[0] - 92, p_sp[1] - 12), "SPINEL / MAGNETITE", fill=(116, 46, 32, 255), font=f_bold)
    p_py = tern(37, 8, 55)
    draw.text((p_py[0] - 55, p_py[1] - 10), "PYROXENE", fill=(54, 72, 42, 255), font=f_bold)

    # Target Crosshair: ARCADIA FEEDSTOCK (48.6% SiO2, 14.2% Al2O3, 37.2% FeO+MgO)
    pt_arc = tern(48.6, 14.2, 37.2)
    r_c = 13
    draw.ellipse([pt_arc[0] - r_c, pt_arc[1] - r_c, pt_arc[0] + r_c, pt_arc[1] + r_c],
                 fill=(248, 246, 240, 255), outline=(196, 32, 24, 255), width=4)
    draw.ellipse([pt_arc[0] - 5, pt_arc[1] - 5, pt_arc[0] + 5, pt_arc[1] + 5], fill=(196, 32, 24, 255))
    draw.line([(pt_arc[0] - 22, pt_arc[1]), (pt_arc[0] + 22, pt_arc[1])], fill=(196, 32, 24, 255), width=2)
    draw.line([(pt_arc[0], pt_arc[1] - 22), (pt_arc[0], pt_arc[1] + 22)], fill=(196, 32, 24, 255), width=2)

    # Callout boxes pointing to Fiberization Window & 1,350 C Liquidus
    draw.line([pt_arc, (860, 420)], fill=(196, 32, 24, 255), width=3)
    draw.rectangle([824, 344, 1146, 426], fill=(252, 249, 242, 242), outline=(196, 74, 20, 255), width=3)
    draw.text((838, 354), "ARCADIA BASALT FEED", fill=(182, 42, 20, 255), font=f_bold)
    draw.text((838, 382), "1,350 C LIQUIDUS CURVE", fill=(42, 50, 64, 255), font=f_sm)
    draw.text((838, 402), "ROCKWOOL DRAW: 7-11 um", fill=(42, 50, 64, 255), font=f_xs)

    draw.line([tern(45, 22, 33), (206, 512)], fill=(32, 66, 118, 255), width=3)
    draw.rectangle([58, 442, 360, 518], fill=(252, 249, 242, 242), outline=(32, 66, 118, 255), width=3)
    draw.text((72, 452), "FIBERIZATION WINDOW", fill=(28, 58, 108, 255), font=f_bold)
    draw.text((72, 480), "1,320 - 1,410 C · LOG n=1.8", fill=(44, 52, 66, 255), font=f_sm)

    # Bottom-left Legend strip
    draw.text((72, 1126), "TERNARY WT% NORMALIZED (CaO+Na2O+K2O = 9.4% FLUX BALANCE)   ·   REDUCED ATMOSPHERE KILN K-02",
              fill=(58, 66, 78, 255), font=f_sm)
    draw.text((72, 1158), "NOTE: RAPID QUENCH >180 C/min -> OBSIDIAN-AMBER BASALT GLASS  |  STEP-ANNEAL 560 C -> STRESS-FREE OPTICS",
              fill=(158, 62, 24, 255), font=f_sm)

    # -----------------------------------------------------------------------
    # RIGHT PANEL TOP: THERMAL ANNEALING & SINTERING RAMP GRAPH
    # -----------------------------------------------------------------------
    gx0, gy0, gx1, gy1 = 1212, 214, 1982, 746
    draw.rectangle([gx0 - 24, gy0 - 46, gx1 + 16, gy1 + 66], fill=(250, 247, 240, 238), outline=(44, 56, 78, 255), width=3)
    draw.text((gx0 - 6, gy0 - 38), "THERMAL ANNEALING & SINTERING RAMP (T vs. TIME)", fill=(28, 42, 72, 255), font=f_sec)

    # Plot axes
    draw.line([(gx0 + 52, gy0 + 14), (gx0 + 52, gy1 - 24), (gx1 - 14, gy1 - 24)], fill=(28, 36, 48, 255), width=3)
    px0, py0 = gx0 + 52, gy1 - 24
    pw_g, ph_g = (gx1 - 14) - px0, (gy1 - 24) - (gy0 + 14)

    def gpos(hr: float, temp_c: float):
        return (px0 + (hr / 12.0) * pw_g, py0 - (temp_c / 1500.0) * ph_g)

    # Horizontal temp gridlines & labels
    for tc in (0, 300, 600, 900, 1200, 1500):
        _, yp = gpos(0, tc)
        draw.line([(px0, yp), (gx1 - 14, yp)], fill=(180, 186, 196, 140), width=1)
        draw.text((gx0 - 10, yp - 9), f"{tc:4d}", fill=(46, 54, 66, 255), font=f_xs)
    for hr in range(0, 13, 2):
        xp, _ = gpos(hr, 0)
        draw.line([(xp, gy0 + 14), (xp, py0)], fill=(180, 186, 196, 140), width=1)
        draw.text((xp - 14, py0 + 8), f"{hr}h", fill=(46, 54, 66, 255), font=f_xs)

    # Shaded Tg annealing band (520 - 600 C)
    _, yt_hi = gpos(0, 610)
    _, yt_lo = gpos(0, 510)
    draw.rectangle([px0 + 2, yt_hi, gx1 - 14, yt_lo], fill=(78, 136, 206, 65))
    draw.text((px0 + 480, yt_hi + 8), "Tg BAND (560 C)", fill=(28, 66, 122, 255), font=f_xs)

    # Dashed 1,350 C melt line
    _, ym_1350 = gpos(0, 1350)
    for xs in range(int(px0), int(gx1 - 20), 18):
        draw.line([(xs, ym_1350), (xs + 10, ym_1350)], fill=(196, 46, 28, 220), width=2)
    draw.text((px0 + 380, ym_1350 - 22), "1,350 C BASALT MELT", fill=(184, 38, 22, 255), font=f_bold)

    # Curve 1: Basalt Glass Melt + Quench + Tg Anneal Soak (Bold Cobalt/Amber)
    curve_glass = [
        gpos(0.0, 25), gpos(2.2, 1350), gpos(3.2, 1350), gpos(3.9, 820),
        gpos(4.5, 560), gpos(7.2, 560), gpos(11.6, 45)
    ]
    draw.line(curve_glass, fill=(28, 72, 148, 255), width=6)
    for pt in (curve_glass[1], curve_glass[2], curve_glass[4], curve_glass[5]):
        draw.ellipse([pt[0] - 6, pt[1] - 6, pt[0] + 6, pt[1] + 6], fill=(208, 92, 28, 255), outline=(28, 42, 72, 255), width=2)

    # Curve 2: Sintered Basalt Ceramic Solid-State Firing (1,140 C terracotta dashed)
    curve_sint = [gpos(0.0, 25), gpos(2.8, 1140), gpos(5.0, 1140), gpos(9.8, 40)]
    draw.line(curve_sint, fill=(186, 86, 46, 225), width=4)

    # Graph callouts (zero overlap with curves!)
    p_pk = gpos(2.7, 1350)
    draw.text((p_pk[0] - 58, p_pk[1] - 32), "MELT / SPIN", fill=(190, 48, 24, 255), font=f_xs)
    p_soak = gpos(5.85, 560)
    draw.text((p_soak[0] - 72, p_soak[1] - 30), "2.7h STRESS SOAK", fill=(24, 58, 116, 255), font=f_xs)
    p_sin = gpos(5.05, 1140)
    draw.text((p_sin[0] - 18, p_sin[1] - 24), "SINTER 1,140 C", fill=(168, 74, 36, 255), font=f_xs)
    draw.text((gx0 + 204, gy1 + 22), "KILN CYCLE DURATION (HOURS)", fill=(44, 52, 66, 255), font=f_sm)

    # -----------------------------------------------------------------------
    # RIGHT PANEL BOTTOM: GLAZE COUPON MATRIX & ANNEALING NOTES
    # -----------------------------------------------------------------------
    bx0, by0, bx1, by1 = 1188, 846, 1998, 1218
    draw.rectangle([bx0, by0, bx1, by1], fill=(250, 247, 240, 238), outline=(44, 56, 78, 255), width=3)
    draw.rectangle([bx0, by0, bx1, by0 + 42], fill=(38, 52, 82, 255))
    draw.text((bx0 + 18, by0 + 8), "PROGRESSIVE GLAZE COUPON MATRIX & PROCESS NOTES", fill=(242, 239, 232, 255), font=f_lbl)

    coupons = [
        ("V-01", "1,120 C", "RAW SINTER MATTE", (158, 84, 58, 255), "0.82 R · SOLID-STATE"),
        ("V-02", "1,180 C", "IRON-AMBER ASH", (186, 108, 42, 255), "0.34 R · Fe3+ OXID."),
        ("V-03", "1,260 C", "BASALT CELADON", (76, 124, 108, 255), "0.18 R · Fe2+ REDUC."),
        ("V-04", "1,340 C", "TWILIGHT COBALT", (32, 60, 114, 255), "0.08 R · VITREOUS"),
    ]
    for ci, (code, temp, name, swc, note) in enumerate(coupons):
        ry = by0 + 58 + ci * 56
        draw.rectangle([bx0 + 20, ry, bx0 + 78, ry + 42], fill=swc, outline=(34, 40, 50, 255), width=2)
        draw.text((bx0 + 94, ry + 2), f"{code}  ({temp})  {name}", fill=(28, 36, 52, 255), font=f_bold)
        draw.text((bx0 + 94, ry + 24), note, fill=(84, 92, 106, 255), font=f_xs)

    draw.line([(bx0 + 18, by1 - 84), (bx1 - 18, by1 - 84)], fill=(176, 180, 190, 255), width=2)
    draw.text((bx0 + 20, by1 - 72), "ANNEAL NOTE: Ramp 1.2 C/min below 560 C eliminates birefringence", fill=(42, 50, 66, 255), font=f_sm)
    draw.text((bx0 + 20, by1 - 44), "in 26 mm cast basalt-glass spheres. Zero thermal micro-cracking.", fill=(42, 50, 66, 255), font=f_sm)

    out_path = os.path.join(TEX_DIR, "mei_phase_chart_2k.png")
    img.save(out_path, "PNG")
    return out_path


# ===========================================================================
# 3. GENERATE 2K CAMERA & HARDWARE PBR ATLAS (BaseColor + ORM + Normal)
#    Clean UV Layout (u in [0,1], v in [0,1], remembering PIL y = (1 - v) * H):
#      Q_BL (u: 0.00..0.50, v: 0.00..0.50) -> Matte magnesium body + leatherette pebble grip
#      Q_BR (u: 0.50..1.00, v: 0.00..0.50) -> Telephoto lens barrel (anodized + ribbed rubber + 300mm markings)
#      Q_TL (u: 0.00..0.50, v: 0.50..1.00) split 2x2:
#        - u:0.00..0.25, v:0.75..1.00 -> Crimson-red anodized lens-mount ring
#        - u:0.25..0.50, v:0.75..1.00 -> Honey-tan 3D-printed PEEK cradle (FDM layer lines)
#        - u:0.00..0.25, v:0.50..0.75 -> Dark-anodized brushed gallery frame aluminum
#        - u:0.25..0.50, v:0.50..0.75 -> Burnt-amber Pelican latch polymer
#      Q_TR (u: 0.50..1.00, v: 0.50..1.00) split 2 horizontal bands:
#        - u:0.50..1.00, v:0.75..1.00 -> Anodized steel vernier caliper (mm ruler scale + LCD window)
#        - u:0.50..1.00, v:0.50..0.75 -> Pelican charcoal rugged stippled polymer shell
# ===========================================================================
def generate_camera_hardware_atlas():
    S = 2048
    H2 = S // 2   # 1024
    H4 = S // 4   # 512

    albedo = np.zeros((S, S, 3), dtype=np.float32)
    rough = np.full((S, S), 0.50, dtype=np.float32)
    metal = np.zeros((S, S), dtype=np.float32)
    height = np.full((S, S), 0.50, dtype=np.float32)

    # --- 1) Q_BL (PIL y: 1024..2048, x: 0..1024): Magnesium Camera Body + Pebble Leatherette ---
    n_peb = fbm_2d(H2, H2, scales=(12, 6, 3), weights=(0.55, 0.30, 0.15), seed=301)
    n_fine = fbm_2d(H2, H2, scales=(32, 8), weights=(0.6, 0.4), seed=302)
    # Upper half of Q_BL (v: 0.25..0.50 -> PIL y: 1024..1536): satin matte magnesium alloy
    albedo[H2:H2 + H4, 0:H2] = np.array([34.0, 36.0, 41.0]) + (n_fine[:H4, :, None] - 0.5) * 10.0
    rough[H2:H2 + H4, 0:H2] = 0.42 + (n_fine[:H4, :] - 0.5) * 0.08
    metal[H2:H2 + H4, 0:H2] = 0.55
    height[H2:H2 + H4, 0:H2] = 0.5 + (n_fine[:H4, :] - 0.5) * 0.18
    # Lower half of Q_BL (v: 0.00..0.25 -> PIL y: 1536..2048): dark pebble leatherette grip
    peb_bump = np.clip((n_peb[H4:, :] - 0.35) * 2.2, 0.0, 1.0)
    albedo[H2 + H4:S, 0:H2] = np.array([22.0, 23.0, 26.0]) + peb_bump[..., None] * 14.0
    rough[H2 + H4:S, 0:H2] = 0.72 - peb_bump * 0.12
    metal[H2 + H4:S, 0:H2] = 0.04
    height[H2 + H4:S, 0:H2] = 0.35 + peb_bump * 0.55

    # --- 2) Q_BR (PIL y: 1024..2048, x: 1024..2048): 300mm Telephoto Barrel + Rubber Knurl + Markings ---
    # Split into 2 horizontal bands inside Q_BR:
    #   Upper band (v: 0.25..0.50 -> PIL y: 1024..1536): Anodized barrel with crisp telephoto text & distance scale
    #   Lower band (v: 0.00..0.25 -> PIL y: 1536..2048): Fine vertical ribbed rubber focus/zoom ring
    n_anod = fbm_2d(H4, H2, scales=(64, 16, 4), weights=(0.3, 0.4, 0.3), seed=305)
    albedo[H2:H2 + H4, H2:S] = np.array([28.0, 30.0, 35.0]) + (n_anod[..., None] - 0.5) * 8.0
    rough[H2:H2 + H4, H2:S] = 0.30 + (n_anod - 0.5) * 0.06
    metal[H2:H2 + H4, H2:S] = 0.80
    height[H2:H2 + H4, H2:S] = 0.50 + (n_anod - 0.5) * 0.08

    # Paint crisp lens barrel scale markings onto upper Q_BR
    lens_pil = Image.fromarray(np.clip(albedo[H2:H2 + H4, H2:S], 0, 255).astype(np.uint8), "RGB")
    ld = ImageDraw.Draw(lens_pil)
    f_l1 = load_font("bahnschrift.ttf", 34)
    f_l2 = load_font("consolab.ttf", 26)
    f_l3 = load_font("consola.ttf", 22)
    # Fine machined trim bands
    ld.rectangle([0, 42, H2, 54], fill=(184, 102, 40))       # subtle burnt-amber APO accent stripe
    ld.rectangle([0, 444, H2, 456], fill=(176, 182, 192))    # silver index stripe
    ld.text((44, 96), "VESTA ASTRO-APO  300mm  1:4  ED-IF", fill=(232, 234, 238), font=f_l1)
    ld.text((44, 152), "MULTI-COATED LOW-DISPERSION OPTICS · Ø77mm", fill=(174, 180, 192), font=f_l3)
    # Distance scale bar
    ld.rectangle([36, 226, H2 - 36, 336], fill=(16, 18, 22), outline=(88, 94, 104), width=3)
    ticks = [("3m", 90), ("5m", 210), ("10m", 350), ("20m", 510), ("50m", 680), ("INF", 860)]
    for lbl, tx in ticks:
        ld.line([(tx, 236), (tx, 266)], fill=(230, 232, 236), width=3)
        ld.text((tx - 20, 278), lbl, fill=(232, 166, 78) if lbl == "INF" else (228, 230, 234), font=f_l2)
    for tx in range(70, H2 - 70, 20):
        ld.line([(tx, 236), (tx, 250)], fill=(140, 146, 156), width=2)
    # Red alignment dot & AF/MF indicator
    ld.ellipse([54, 372, 74, 392], fill=(214, 38, 34))
    ld.text((92, 368), "AF / MF   STAB: OFF   ASTRO-LOCK", fill=(210, 214, 220), font=f_l3)
    albedo[H2:H2 + H4, H2:S] = np.asarray(lens_pil, dtype=np.float32)

    # Lower Q_BR: Vertical ribbed rubber focus/zoom ring
    xs_rib = np.arange(H2, dtype=np.float32)
    rib = 0.5 + 0.5 * np.sin(xs_rib * (2.0 * math.pi * 64.0 / H2))
    rib = np.clip((rib - 0.25) * 1.6, 0.0, 1.0)
    rib_2d = np.broadcast_to(rib[None, :], (H4, H2))
    albedo[H2 + H4:S, H2:S] = np.array([20.0, 21.0, 24.0]) + rib_2d[..., None] * 14.0
    rough[H2 + H4:S, H2:S] = 0.80 - rib_2d * 0.08
    metal[H2 + H4:S, H2:S] = 0.02
    height[H2 + H4:S, H2:S] = 0.25 + rib_2d * 0.65

    # --- 3) Q_TL (PIL y: 0..1024, x: 0..1024) 2x2 sub-tiles ---
    # 3a) Crimson-Red Anodized Lens Mount Ring (PIL y: 0..512, x: 0..512 -> u:0..0.25, v:0.75..1.0)
    ys_br = fbm_2d(H4, H4, scales=(64, 8), weights=(0.3, 0.7), seed=310)
    albedo[0:H4, 0:H4] = np.array([186.0, 28.0, 30.0]) + (ys_br[..., None] - 0.5) * 16.0
    rough[0:H4, 0:H4] = 0.22 + (ys_br - 0.5) * 0.05
    metal[0:H4, 0:H4] = 0.90
    height[0:H4, 0:H4] = 0.50 + (ys_br - 0.5) * 0.12

    # 3b) Honey-Tan 3D-Printed PEEK Desktop Cradle (PIL y: 0..512, x: 512..1024 -> u:0.25..0.50, v:0.75..1.0)
    ys_p = np.arange(H4, dtype=np.float32)
    fdm = 0.5 + 0.5 * np.sin(ys_p * (2.0 * math.pi * 88.0 / H4))
    fdm_2d = np.broadcast_to(fdm[:, None], (H4, H4))
    n_pk = fbm_2d(H4, H4, scales=(32, 8), weights=(0.6, 0.4), seed=311)
    albedo[0:H4, H4:H2] = np.array([182.0, 148.0, 102.0]) + (fdm_2d[..., None] - 0.5) * 14.0 + (n_pk[..., None] - 0.5) * 10.0
    rough[0:H4, H4:H2] = 0.40 + (1.0 - fdm_2d) * 0.08
    metal[0:H4, H4:H2] = 0.02
    height[0:H4, H4:H2] = 0.35 + fdm_2d * 0.35

    # 3c) Dark-Anodized Satin Gallery Frame Aluminum (PIL y: 512..1024, x: 0..512 -> u:0..0.25, v:0.50..0.75)
    # Silky fine matte-satin anodized finish (no harsh corrugated specular banding under overhead pendant!)
    n_fr = fbm_2d(H4, H4, scales=(48, 16, 6), weights=(0.5, 0.3, 0.2), seed=313)
    albedo[H4:H2, 0:H4] = np.array([26.0, 29.0, 34.0]) + (n_fr[..., None] - 0.5) * 6.0
    rough[H4:H2, 0:H4] = 0.44 + (n_fr - 0.5) * 0.04
    metal[H4:H2, 0:H4] = 0.68
    height[H4:H2, 0:H4] = 0.50 + (n_fr - 0.5) * 0.03

    # 3d) Burnt-Amber Pelican Latch Polymer (PIL y: 512..1024, x: 512..1024 -> u:0.25..0.50, v:0.50..0.75)
    n_amb = fbm_2d(H4, H4, scales=(24, 6), weights=(0.5, 0.5), seed=314)
    albedo[H4:H2, H4:H2] = np.array([206.0, 98.0, 32.0]) + (n_amb[..., None] - 0.5) * 14.0
    rough[H4:H2, H4:H2] = 0.34 + (n_amb - 0.5) * 0.06
    metal[H4:H2, H4:H2] = 0.02
    height[H4:H2, H4:H2] = 0.50 + (n_amb - 0.5) * 0.15

    # --- 4) Q_TR (PIL y: 0..1024, x: 1024..2048) 2 horizontal bands ---
    # 4a) Brushed Anodized Caliper Beam + Engraved mm Scale + LCD (PIL y: 0..512, x: 1024..2048 -> u:0.5..1.0, v:0.75..1.0)
    n_cal = fbm_2d(H4, H2, scales=(32, 8), weights=(0.5, 0.5), seed=315)
    albedo[0:H4, H2:S] = np.array([178.0, 184.0, 192.0]) + (n_cal[..., None] - 0.5) * 12.0
    rough[0:H4, H2:S] = 0.26 + (n_cal - 0.5) * 0.05
    metal[0:H4, H2:S] = 0.88
    height[0:H4, H2:S] = 0.50 + (n_cal - 0.5) * 0.08

    cal_pil = Image.fromarray(np.clip(albedo[0:H4, H2:S], 0, 255).astype(np.uint8), "RGB")
    cd = ImageDraw.Draw(cal_pil)
    f_cm = load_font("consolab.ttf", 24)
    f_lcd = load_font("consolab.ttf", 46)
    # Upper half (y 20..240): laser-etched millimeter graduation beam
    cd.line([(24, 210), (H2 - 24, 210)], fill=(28, 32, 38), width=3)
    for mm in range(0, 151):
        tx = 36 + int(mm * (H2 - 72) / 150.0)
        if mm % 10 == 0:
            cd.line([(tx, 144), (tx, 210)], fill=(20, 24, 30), width=3)
            cd.text((tx - 10, 112), f"{mm // 10}", fill=(24, 28, 34), font=f_cm)
        elif mm % 5 == 0:
            cd.line([(tx, 162), (tx, 210)], fill=(32, 36, 42), width=2)
        else:
            cd.line([(tx, 182), (tx, 210)], fill=(48, 52, 58), width=2)
    cd.text((40, 44), "STAINLESS HARDENED  ·  0.01 mm  ·  VESTA LAB B-03", fill=(54, 60, 68), font=load_font("consola.ttf", 20))
    # Lower half (y 260..490): dark anodized digital caliper LCD readout window
    cd.rectangle([40, 276, H2 - 40, 480], fill=(22, 26, 32), outline=(72, 78, 88), width=4)
    cd.rectangle([86, 314, 560, 442], fill=(124, 138, 126), outline=(44, 50, 56), width=4)
    cd.text((126, 352), "26.42 mm", fill=(18, 26, 22), font=f_lcd)
    cd.ellipse([640, 344, 710, 414], fill=(198, 94, 32), outline=(235, 160, 96), width=3)  # ZERO button
    cd.ellipse([756, 344, 826, 414], fill=(48, 86, 146), outline=(120, 168, 224), width=3)  # mm/in button
    cd.text((646, 424), "ZERO", fill=(208, 212, 218), font=load_font("consola.ttf", 18))
    cd.text((758, 424), "mm/in", fill=(208, 212, 218), font=load_font("consola.ttf", 18))
    albedo[0:H4, H2:S] = np.asarray(cal_pil, dtype=np.float32)
    # LCD region non-metallic glass
    metal[276:480, H2 + 40:S - 40] = 0.08
    rough[314:442, H2 + 86:H2 + 560] = 0.14

    # 4b) Pelican Charcoal Molded Rugged Polymer Shell (PIL y: 512..1024, x: 1024..2048 -> u:0.5..1.0, v:0.50..0.75)
    n_pel = fbm_2d(H4, H2, scales=(16, 6, 3), weights=(0.35, 0.40, 0.25), seed=316)
    albedo[H4:H2, H2:S] = np.array([40.0, 43.0, 48.0]) + (n_pel[..., None] - 0.5) * 14.0
    rough[H4:H2, H2:S] = 0.54 + (n_pel - 0.5) * 0.10
    metal[H4:H2, H2:S] = 0.04
    height[H4:H2, H2:S] = 0.42 + n_pel * 0.36
    # Subtle embossed Pelican-style badge in center of lower band
    pel_pil = Image.fromarray(np.clip(albedo[H4:H2, H2:S], 0, 255).astype(np.uint8), "RGB")
    pd = ImageDraw.Draw(pel_pil)
    pd.rectangle([280, 176, 744, 336], fill=(32, 35, 40), outline=(66, 70, 78), width=4)
    pd.rectangle([292, 188, 732, 204], fill=(196, 94, 32))
    pd.text((314, 224), "VESTA OPTICS · ASTRO", fill=(214, 218, 224), font=load_font("bahnschrift.ttf", 34))
    pd.text((336, 274), "300mm APO · SEALED IP67", fill=(154, 160, 172), font=load_font("consola.ttf", 22))
    albedo[H4:H2, H2:S] = np.asarray(pel_pil, dtype=np.float32)

    p_base = save_rgb(albedo, os.path.join(TEX_DIR, "mei_hardware_base.png"))
    orm = np.stack([np.full((S, S), 255.0), np.clip(rough * 255.0, 0, 255), np.clip(metal * 255.0, 0, 255)], axis=-1)
    p_orm = os.path.join(TEX_DIR, "mei_hardware_orm.png")
    Image.fromarray(np.clip(orm, 0, 255).astype(np.uint8), "RGB").resize((1024, 1024), Image.Resampling.BILINEAR).save(p_orm, "PNG")
    p_nrm = os.path.join(TEX_DIR, "mei_hardware_nrm.png")
    Image.fromarray(height_to_normal_rgb(height, strength=2.6), "RGB").resize((1024, 1024), Image.Resampling.BILINEAR).save(p_nrm, "PNG")
    return p_base, p_orm, p_nrm


# ===========================================================================
# 4. GENERATE 1K COATED OPTICS & ANNEALED BASALT-GLASS ATLAS (1024 x 1024)
#    4 glossy optical/vitreous quadrants:
#      TL (u:0..0.5, v:0.5..1.0): Multi-coated blue-green APO telephoto front optic
#      TR (u:0.5..1, v:0.5..1.0): Deep Volcanic Amber annealed basalt-glass marble
#      BL (u:0..0.5, v:0.0..0.5): Obsidian-Emerald annealed basalt-glass marble
#      BR (u:0.5..1, v:0.0..0.5): Twilight-Cobalt annealed basalt-glass marble (+ EVF/LCD dark cyan glass)
# ===========================================================================
def generate_optics_and_glass_atlas():
    S = 1024
    H2 = S // 2  # 512
    albedo = np.zeros((S, S, 3), dtype=np.float32)
    rough = np.full((S, S), 0.05, dtype=np.float32)
    metal = np.full((S, S), 0.32, dtype=np.float32)

    yy, xx = np.mgrid[0:H2, 0:H2].astype(np.float32)
    nx = (xx / float(H2)) * 2.0 - 1.0
    ny = (yy / float(H2)) * 2.0 - 1.0
    r = np.sqrt(nx * nx + ny * ny)
    ang = np.arctan2(ny, nx)

    # --- TL: Multi-coated blue-green emerald/sapphire telephoto front optic ---
    # Deep aperture core in center, rich iridescent AR coating bands toward rim!
    ar_wave = 0.5 + 0.5 * np.sin(r * 9.5 + 0.6)
    c_deep = np.array([10.0, 24.0, 38.0])
    c_teal = np.array([28.0, 142.0, 152.0])
    c_em = np.array([38.0, 168.0, 118.0])
    c_vio = np.array([46.0, 72.0, 164.0])
    optic = c_deep * (1.0 - np.clip(r * 0.9, 0.0, 0.85))[..., None]
    optic += c_teal * (np.exp(-((r - 0.52) / 0.28) ** 2) * 0.85)[..., None]
    optic += c_em * (np.exp(-((r - 0.72) / 0.20) ** 2) * (0.4 + 0.6 * np.cos(ang - 0.8) ** 2))[..., None]
    optic += c_vio * (np.exp(-((r - 0.28) / 0.18) ** 2) * 0.55)[..., None]
    # Subtle internal concentric baffle rings + delicate crescent specular coating glint
    baffle = 0.85 + 0.15 * np.sin(r * 42.0)
    glint = np.exp(-(((nx + 0.34) / 0.28) ** 2 + ((ny + 0.32) / 0.16) ** 2)) * 0.45
    optic = optic * baffle[..., None] + np.array([150.0, 236.0, 248.0]) * glint[..., None]
    albedo[0:H2, 0:H2] = optic
    rough[0:H2, 0:H2] = 0.03
    metal[0:H2, 0:H2] = 0.48

    # Helper for swirling volcanic annealed basalt-glass marbles
    sw1 = fbm_2d(H2, H2, scales=(64, 32, 16, 8), weights=(0.45, 0.25, 0.20, 0.10), seed=501)
    sw2 = fbm_2d(H2, H2, scales=(48, 24, 12, 6), weights=(0.40, 0.30, 0.20, 0.10), seed=509)
    vein_a = 0.5 + 0.5 * np.sin((nx * 5.0 + ny * 3.0) + sw1 * 7.5)
    vein_b = 0.5 + 0.5 * np.cos((nx * 3.5 - ny * 6.0) + sw2 * 6.8)

    # --- TR: Deep Volcanic Amber Basalt-Glass Marble ---
    amb_dark = np.array([42.0, 18.0, 6.0])
    amb_mid = np.array([178.0, 76.0, 16.0])
    amb_glow = np.array([248.0, 168.0, 52.0])
    albedo[0:H2, H2:S] = (
        amb_dark * (1.0 - vein_a[..., None]) * 0.75
        + amb_mid * (vein_a[..., None] * 0.85)
        + amb_glow * ((vein_a * vein_b) ** 1.6)[..., None] * 0.95
    )
    rough[0:H2, H2:S] = 0.04
    metal[0:H2, H2:S] = 0.24

    # --- BL: Obsidian-Emerald Basalt-Glass Marble ---
    em_dark = np.array([10.0, 16.0, 14.0])
    em_mid = np.array([22.0, 108.0, 74.0])
    em_glow = np.array([86.0, 214.0, 152.0])
    albedo[H2:S, 0:H2] = (
        em_dark * (1.0 - vein_b[..., None]) * 0.85
        + em_mid * (vein_b[..., None] * 0.85)
        + em_glow * ((vein_a * vein_b) ** 1.8)[..., None] * 0.85
    )
    rough[H2:S, 0:H2] = 0.04
    metal[H2:S, 0:H2] = 0.30

    # --- BR: Twilight-Cobalt Basalt-Glass Marble ---
    co_dark = np.array([12.0, 18.0, 44.0])
    co_mid = np.array([32.0, 74.0, 166.0])
    co_glow = np.array([112.0, 194.0, 250.0])
    albedo[H2:S, H2:S] = (
        co_dark * (1.0 - vein_a[..., None]) * 0.82
        + co_mid * (vein_a[..., None] * 0.88)
        + co_glow * ((vein_a * vein_b) ** 1.7)[..., None] * 0.90
    )
    rough[H2:S, H2:S] = 0.04
    metal[H2:S, H2:S] = 0.34

    p_base = save_rgb(albedo, os.path.join(TEX_DIR, "mei_optics_base.png"))
    orm = np.stack([np.full((S, S), 255.0), np.clip(rough * 255.0, 0, 255), np.clip(metal * 255.0, 0, 255)], axis=-1)
    p_orm = save_rgb(orm, os.path.join(TEX_DIR, "mei_optics_orm.png"))
    return p_base, p_orm


# ===========================================================================
# 5. GENERATE 2K CERAMICS, PROGRESSIVE GLAZE COUPONS & WALNUT ATLAS (2048 x 2048)
#    Layout:
#      Left Half (u:0.0..0.5, v:0.0..1.0): Hand-fired sintered terracotta/basalt ceramic
#        - Bottom 78% (v:0.0..0.78): Raw matte sintered Martian basalt-terracotta w/ wheel rings & iron flecks
#        - Top 22%    (v:0.78..1.0): Dipped satin dark-basalt/cobalt glaze lip with organic wavy drip edge!
#      Top-Right (u:0.5..1.0, v:0.5..1.0): 4 progressive glaze-color test coupons (4 side-by-side vertical strips)
#        - Strip 0 (u:0.500..0.625): V-01 Raw Sinter Matte Terracotta
#        - Strip 1 (u:0.625..0.750): V-02 Iron-Amber Ash Glaze 1180 C
#        - Strip 2 (u:0.750..0.875): V-03 Basalt-Celadon Reduction 1260 C
#        - Strip 3 (u:0.875..1.000): V-04 Deep Twilight-Cobalt Vitreous 1340 C
#      Bottom-Right (u:0.5..1.0, v:0.0..0.5): Rich oiled American walnut wood grain
# ===========================================================================
def generate_ceramics_and_wood_atlas():
    S = 2048
    H2 = S // 2  # 1024

    albedo = np.zeros((S, S, 3), dtype=np.float32)
    rough = np.full((S, S), 0.72, dtype=np.float32)
    metal = np.zeros((S, S), dtype=np.float32)
    height = np.full((S, S), 0.50, dtype=np.float32)

    # --- LEFT HALF (PIL x: 0..1024, y: 0..2048): Sintered Terracotta-Basalt Ceramic ---
    n_clay = fbm_2d(S, H2, scales=(96, 32, 12, 4), weights=(0.35, 0.30, 0.20, 0.15), seed=601)
    rng_c = np.random.default_rng(602)
    # Dark basaltic iron-mineral grog flecks scattered through terracotta clay
    flecks = (rng_c.random((S, H2)) > 0.985).astype(np.float32)
    ys_c = np.arange(S, dtype=np.float32)
    xs_c = np.arange(H2, dtype=np.float32)
    wheel = 0.5 + 0.5 * np.sin(ys_c[:, None] * (2.0 * math.pi * 62.0 / S) + n_clay * 1.4)

    clay_col = (
        np.array([154.0, 86.0, 62.0])
        + (n_clay[..., None] - 0.5) * np.array([34.0, 22.0, 16.0])
        + (wheel[..., None] - 0.5) * 10.0
        - flecks[..., None] * np.array([92.0, 56.0, 44.0])
    )
    # Dipped satin basalt-cobalt glaze collar at top (PIL y < 560 + organic wavy drip) -> maps to rim & shoulder!
    drip_line = 520.0 + 68.0 * np.sin(xs_c * (2.0 * math.pi * 4.0 / H2)) + 34.0 * np.cos(xs_c * (2.0 * math.pi * 9.0 / H2))
    glaze_mask = np.clip((drip_line[None, :] - ys_c[:, None]) / 22.0, 0.0, 1.0)
    glaze_col = np.array([36.0, 48.0, 70.0]) + (n_clay[..., None] - 0.5) * np.array([22.0, 28.0, 38.0])

    albedo[:, 0:H2] = clay_col * (1.0 - glaze_mask[..., None]) + glaze_col * glaze_mask[..., None]
    rough[:, 0:H2] = 0.82 * (1.0 - glaze_mask) + 0.30 * glaze_mask
    height[:, 0:H2] = 0.45 + wheel * 0.25 + (n_clay - 0.5) * 0.20 + glaze_mask * 0.14

    # --- TOP-RIGHT (PIL x: 1024..2048, y: 0..1024 -> u:0.5..1.0, v:0.5..1.0): 4 Glaze Test Coupons ---
    sw = H2 // 4  # 256 px per coupon strip
    coupon_defs = [
        ("V-01", "1120C", np.array([144.0, 76.0, 52.0]), 0.80, 0.02),
        ("V-02", "1180C", np.array([164.0, 94.0, 38.0]), 0.28, 0.06),
        ("V-03", "1260C", np.array([68.0, 108.0, 94.0]), 0.16, 0.08),
        ("V-04", "1340C", np.array([26.0, 52.0, 106.0]), 0.07, 0.18),
    ]
    n_glz = fbm_2d(H2, H2, scales=(48, 16, 6), weights=(0.45, 0.35, 0.20), seed=610)
    f_code = load_font("consolab.ttf", 44)
    f_tmp = load_font("consolab.ttf", 28)

    for ci, (code, temp, gcol, gr, gm) in enumerate(coupon_defs):
        x0, x1 = H2 + ci * sw, H2 + (ci + 1) * sw
        # Raw terracotta biscuit body over entire coupon
        local_n = n_glz[:, ci * sw:(ci + 1) * sw]
        biscuit = np.array([160.0, 98.0, 72.0]) + (local_n[..., None] - 0.5) * 24.0
        # Glaze dipped across lower 68% (PIL y > 310 with natural meniscus wave)
        xs_loc = np.arange(sw, dtype=np.float32)
        ys_loc = np.arange(H2, dtype=np.float32)
        meniscus = 316.0 + 18.0 * np.sin(xs_loc * (2.0 * math.pi / sw) + ci * 1.4) + 10.0 * np.cos(xs_loc * 0.07)
        dip = np.clip((ys_loc[:, None] - meniscus[None, :]) / 12.0, 0.0, 1.0)
        # Subtle darker pooled glaze near bottom viscosity rib (PIL y ~ 780..850)
        pool = np.exp(-(((ys_loc[:, None] - 815.0) / 38.0) ** 2))
        g_rich = gcol * (1.0 - 0.22 * pool[..., None]) + (local_n[..., None] - 0.5) * 26.0

        tile_rgb = biscuit * (1.0 - dip[..., None]) + g_rich * dip[..., None]
        # Stamp crisp kiln code on upper unglazed terracotta header
        t_pil = Image.fromarray(np.clip(tile_rgb, 0, 255).astype(np.uint8), "RGB")
        td = ImageDraw.Draw(t_pil)
        td.text((68, 134), code, fill=(38, 24, 18), font=f_code)
        td.text((74, 194), temp, fill=(68, 46, 36), font=f_tmp)
        albedo[0:H2, x0:x1] = np.asarray(t_pil, dtype=np.float32)
        rough[0:H2, x0:x1] = 0.82 * (1.0 - dip) + gr * dip
        metal[0:H2, x0:x1] = gm * dip
        height[0:H2, x0:x1] = 0.44 + dip * 0.22 + (local_n - 0.5) * 0.14

    # --- BOTTOM-RIGHT (PIL x: 1024..2048, y: 1024..2048 -> u:0.5..1.0, v:0.0..0.5): Oiled Walnut Wood ---
    n_w1 = fbm_2d(H2, H2, scales=(128, 48, 16), weights=(0.55, 0.30, 0.15), seed=620)
    n_w2 = fbm_2d(H2, H2, scales=(16, 4), weights=(0.6, 0.4), seed=621)
    yw = np.linspace(0.0, 1.0, H2, dtype=np.float32)[:, None]
    xw = np.linspace(0.0, 1.0, H2, dtype=np.float32)[None, :]
    ring = 0.5 + 0.5 * np.sin((yw * 26.0 + n_w1 * 5.2 + 0.35 * np.sin(xw * 6.0)) * math.pi)
    wood_dark = np.array([76.0, 50.0, 34.0])
    wood_mid = np.array([128.0, 88.0, 58.0])
    wood_hi = np.array([154.0, 112.0, 74.0])
    walnut = wood_dark * (1.0 - ring[..., None]) + wood_mid * ring[..., None] + (n_w2[..., None] - 0.5) * (wood_hi - wood_mid) * 0.5
    albedo[H2:S, H2:S] = walnut
    rough[H2:S, H2:S] = 0.42 + (1.0 - ring) * 0.12
    metal[H2:S, H2:S] = 0.0
    height[H2:S, H2:S] = 0.45 + ring * 0.25 + (n_w2 - 0.5) * 0.18

    p_base = save_rgb(albedo, os.path.join(TEX_DIR, "mei_ceramics_wood_base.png"))
    orm = np.stack([np.full((S, S), 255.0), np.clip(rough * 255.0, 0, 255), np.clip(metal * 255.0, 0, 255)], axis=-1)
    p_orm = os.path.join(TEX_DIR, "mei_ceramics_wood_orm.png")
    Image.fromarray(np.clip(orm, 0, 255).astype(np.uint8), "RGB").resize((1024, 1024), Image.Resampling.BILINEAR).save(p_orm, "PNG")
    p_nrm = os.path.join(TEX_DIR, "mei_ceramics_wood_nrm.png")
    Image.fromarray(height_to_normal_rgb(height, strength=2.2), "RGB").resize((1024, 1024), Image.Resampling.BILINEAR).save(p_nrm, "PNG")
    return p_base, p_orm, p_nrm


# ===========================================================================
# 6. GENERATE 1K TEXTILES & SPUN-BASALT ROCKWOOL ATLAS (1024 x 1024)
#    Layout:
#      Top Half (u:0..1, v:0.5..1.0): Spun-Basalt Rockwool fibrous mineral-wool plugs
#      Bottom-Left (u:0..0.5, v:0..0.5): Twilight-blue quilted wool felt slipper upper
#      Bottom-Right (u:0.5..1.0, v:0..0.5) split:
#        - u:0.50..0.75, v:0.00..0.50 -> Warm cream shearling fleece footbed/collar
#        - u:0.75..1.00, v:0.25..0.50 -> Charcoal textured rubber slipper outsole
#        - u:0.75..1.00, v:0.00..0.25 -> Burnt-amber woven heel pull tab
# ===========================================================================
def generate_textiles_and_wool_atlas():
    S = 1024
    H2 = S // 2  # 512
    H4 = S // 4  # 256

    albedo = np.zeros((S, S, 3), dtype=np.float32)
    rough = np.full((S, S), 0.92, dtype=np.float32)
    metal = np.zeros((S, S), dtype=np.float32)
    height = np.full((S, S), 0.50, dtype=np.float32)

    # --- TOP HALF (PIL y: 0..512, x: 0..1024): Spun-Basalt Rockwool Fibers ---
    # Authentic spun Martian basalt wool: matted golden-olive / bronze-khaki entangled fibers!
    n_base = fbm_2d(H2, S, scales=(48, 16, 6, 3), weights=(0.35, 0.30, 0.20, 0.15), seed=801)
    # Draw crisp tangled synthetic mineral wool filaments onto height + brightness overlay
    fib_img = Image.new("L", (S, H2), 120)
    fd = ImageDraw.Draw(fib_img)
    rng_f = np.random.default_rng(802)
    for _ in range(2800):
        x0 = float(rng_f.uniform(0, S))
        y0 = float(rng_f.uniform(0, H2))
        ang = float(rng_f.normal(0.0, 0.55))  # mostly horizontal spun layering with wild tangles
        ln = float(rng_f.uniform(22, 84))
        x1 = x0 + math.cos(ang) * ln
        y1 = y0 + math.sin(ang) * ln
        val = int(rng_f.integers(70, 235))
        fd.line([(x0, y0), (x1, y1)], fill=val, width=int(rng_f.choice([1, 1, 2])))
    fib_arr = np.asarray(fib_img, dtype=np.float32) / 255.0

    wool_col = (
        np.array([116.0, 108.0, 76.0])
        + (n_base[..., None] - 0.5) * np.array([34.0, 30.0, 22.0])
        + (fib_arr[..., None] - 0.5) * np.array([56.0, 52.0, 38.0])
    )
    albedo[0:H2, 0:S] = wool_col
    rough[0:H2, 0:S] = 0.96
    height[0:H2, 0:S] = 0.20 + fib_arr * 0.65 + (n_base - 0.5) * 0.20

    # --- BOTTOM-LEFT (PIL y: 512..1024, x: 0..512): Twilight-Blue Quilted Felt Slipper Upper ---
    n_felt = fbm_2d(H2, H2, scales=(24, 8, 3), weights=(0.4, 0.35, 0.25), seed=810)
    yy, xx = np.mgrid[0:H2, 0:H2].astype(np.float32)
    # Quilted diamond stitch pattern
    q1 = np.abs(np.sin((xx + yy) * (math.pi / 42.0)))
    q2 = np.abs(np.sin((xx - yy) * (math.pi / 42.0)))
    pillow = np.minimum(q1, q2) ** 0.45
    stitch = ((q1 < 0.08) | (q2 < 0.08)).astype(np.float32)
    twilight = np.array([44.0, 64.0, 114.0]) + (n_felt[..., None] - 0.5) * 18.0 + (pillow[..., None] - 0.6) * 20.0
    twilight = twilight * (1.0 - 0.28 * stitch[..., None]) + np.array([86.0, 112.0, 162.0]) * (0.28 * stitch[..., None])
    albedo[H2:S, 0:H2] = twilight
    rough[H2:S, 0:H2] = 0.88
    height[H2:S, 0:H2] = 0.25 + pillow * 0.55 - stitch * 0.15 + (n_felt - 0.5) * 0.15

    # --- BOTTOM-RIGHT LEFT STRIP (PIL y: 512..1024, x: 512..768 -> u:0.50..0.75, v:0.0..0.5): Warm Cream Fleece ---
    n_fl = fbm_2d(H2, H4, scales=(16, 6, 3), weights=(0.35, 0.40, 0.25), seed=812)
    albedo[H2:S, H2:H2 + H4] = np.array([228.0, 220.0, 204.0]) + (n_fl[..., None] - 0.5) * 24.0
    rough[H2:S, H2:H2 + H4] = 0.96
    height[H2:S, H2:H2 + H4] = 0.25 + n_fl * 0.65

    # --- BOTTOM-RIGHT UPPER RIGHT (PIL y: 512..768, x: 768..1024 -> u:0.75..1.0, v:0.25..0.50): Rubber Outsole ---
    n_rb = fbm_2d(H4, H4, scales=(16, 4), weights=(0.5, 0.5), seed=814)
    yr, xr = np.mgrid[0:H4, 0:H4].astype(np.float32)
    tread = 0.5 + 0.5 * np.sin(yr * 0.35 + 1.5 * np.sin(xr * 0.15))
    albedo[H2:H2 + H4, H2 + H4:S] = np.array([32.0, 34.0, 39.0]) + tread[..., None] * 10.0 + (n_rb[..., None] - 0.5) * 8.0
    rough[H2:H2 + H4, H2 + H4:S] = 0.72
    height[H2:H2 + H4, H2 + H4:S] = 0.30 + tread * 0.45

    # --- BOTTOM-RIGHT LOWER RIGHT (PIL y: 768..1024, x: 768..1024 -> u:0.75..1.0, v:0.0..0.25): Burnt-Amber Pull Tab ---
    n_tb = fbm_2d(H4, H4, scales=(12, 4), weights=(0.5, 0.5), seed=815)
    albedo[H2 + H4:S, H2 + H4:S] = np.array([202.0, 98.0, 36.0]) + (n_tb[..., None] - 0.5) * 16.0
    rough[H2 + H4:S, H2 + H4:S] = 0.82
    height[H2 + H4:S, H2 + H4:S] = 0.45 + (n_tb - 0.5) * 0.25

    p_base = save_rgb(albedo, os.path.join(TEX_DIR, "mei_textiles_base.png"))
    orm = np.stack([np.full((S, S), 255.0), np.clip(rough * 255.0, 0, 255), np.clip(metal * 255.0, 0, 255)], axis=-1)
    p_orm = save_rgb(orm, os.path.join(TEX_DIR, "mei_textiles_orm.png"))
    p_nrm = save_rgb(height_to_normal_rgb(height, strength=3.0), os.path.join(TEX_DIR, "mei_textiles_nrm.png"))
    return p_base, p_orm, p_nrm


# ===========================================================================
# BLENDER MATERIAL FACTORY (EXACTLY 6 PBR MATERIALS PACKED IN GLB)
# ===========================================================================
def load_packed_image(filepath: str, is_non_color: bool = False):
    img = bpy.data.images.load(filepath, check_existing=False)
    if is_non_color:
        img.colorspace_settings.name = "Non-Color"
    else:
        img.colorspace_settings.name = "sRGB"
    img.pack()
    return img


def make_pbr_mat(
    name: str,
    base_path: str,
    orm_path: str = None,
    nrm_path: str = None,
    roughness: float = 0.5,
    metallic: float = 0.0,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.04,
    nrm_strength: float = 0.85,
):
    mat = bpy.data.materials.new(name=name)
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Base Color
    tex_b = nt.nodes.new("ShaderNodeTexImage")
    tex_b.location = (-340, 220)
    tex_b.image = load_packed_image(base_path, is_non_color=False)
    nt.links.new(tex_b.outputs["Color"], bsdf.inputs["Base Color"])

    # ORM (Roughness in G, Metallic in B)
    if orm_path is not None:
        tex_orm = nt.nodes.new("ShaderNodeTexImage")
        tex_orm.location = (-380, -40)
        tex_orm.image = load_packed_image(orm_path, is_non_color=True)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-120, -40)
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic

    # Normal Map
    if nrm_path is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.location = (-380, -320)
        tex_n.image = load_packed_image(nrm_path, is_non_color=True)
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.location = (-110, -300)
        nrm.space = "TANGENT"
        nrm.inputs["Strength"].default_value = nrm_strength
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    # Coat (glossy museum glass / vitreous basalt glass)
    if coat_weight > 0.0:
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat_weight
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = coat_roughness

    return mat


# ===========================================================================
# BMESH SCULPTING PRIMITIVES (Godot-native coords via gvec!)
# ===========================================================================
def add_box(
    bm: bmesh.types.BMesh,
    size: tuple,
    mat_idx: int,
    uv_rect: tuple,
    xform: Matrix = Matrix.Identity(4),
    bevel: float = 0.0,
    bevel_segs: int = 1,
    smooth: bool = False,
):
    """Add an oriented box centered at local (0,0,0) in Godot size (sx, sy, sz)."""
    sx, sy, sz = size
    # Scale matrix in Blender space: (sx, sz, sy)
    sm = Matrix.Diagonal((sx, sz, sy, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.transform(bm, matrix=sm, verts=verts)

    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=bevel_segs,
            profile=0.5, affect="EDGES", clamp_overlap=True
        )
        verts = list({v for v in verts if v.is_valid} | {v for v in bev["verts"] if v.is_valid})

    faces = list({f for v in verts for f in v.link_faces})
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
        # Box-projected UVs mapped cleanly inside uv_rect
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        coords = []
        for l in f.loops:
            co = l.vert.co
            if az >= ax and az >= ay:
                coords.append((co.x, co.y))
            elif ax >= ay and ax >= az:
                coords.append((co.y, co.z))
            else:
                coords.append((co.x, co.z))
        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        dx = max(1e-5, maxx - minx)
        dy = max(1e-5, maxy - miny)
        for l, (cx, cy) in zip(f.loops, coords):
            uu = u0 + ((cx - minx) / dx) * (u1 - u0)
            vv = v0 + ((cy - miny) / dy) * (v1 - v0)
            l[uv_layer].uv = (uu, vv)

    bmesh.ops.transform(bm, matrix=xform, verts=verts)
    return verts


def add_quad_godot(
    bm: bmesh.types.BMesh,
    p_bl: tuple,
    p_br: tuple,
    p_tr: tuple,
    p_tl: tuple,
    mat_idx: int,
    uv_rect: tuple,
    xform: Matrix = Matrix.Identity(4),
):
    """Add a single crisp quad facing +Z (CCW in Godot: BL -> BR -> TR -> TL)."""
    v0 = bm.verts.new(xform @ gvec(*p_bl))
    v1 = bm.verts.new(xform @ gvec(*p_br))
    v2 = bm.verts.new(xform @ gvec(*p_tr))
    v3 = bm.verts.new(xform @ gvec(*p_tl))
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0_uv, u1, v1_uv = uv_rect
    uvs = [(u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv)]
    for l, uv in zip(f.loops, uvs):
        l[uv_layer].uv = uv
    return f


def add_lathe_y(
    bm: bmesh.types.BMesh,
    profile_ry: list,
    segs: int,
    mat_idx: int,
    uv_rect: tuple,
    xform: Matrix = Matrix.Identity(4),
    flute_count: int = 0,
    flute_amp: float = 0.0,
    flute_y_range: tuple = (-1e9, 1e9),
    cap_bottom: bool = True,
    cap_top: bool = False,
    smooth: bool = True,
    axis: str = "Y",
    uv_by_height: bool = False,
):
    """
    Build a revolved surface of revolution around Godot Y (or Z if axis=='Z').
    profile_ry: list of (radius, axial_coord) from start to end.
    If radius == 0 at start or end, collapses cleanly to a pole vertex.
    """
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    n_rings = len(profile_ry)
    rings = []
    # Compute V parameter: either cumulative arc length or normalized axial height (great for dipped-rim pottery!)
    if uv_by_height:
        ys_p = [p[1] for p in profile_ry]
        y_lo, y_hi = min(ys_p), max(ys_p)
        span_y = max(1e-6, y_hi - y_lo)
        v_norm = [(p[1] - y_lo) / span_y for p in profile_ry]
    else:
        arc = [0.0]
        for i in range(1, n_rings):
            dr = profile_ry[i][0] - profile_ry[i - 1][0]
            dy = profile_ry[i][1] - profile_ry[i - 1][1]
            arc.append(arc[-1] + math.hypot(dr, dy))
        total_arc = max(1e-6, arc[-1])
        v_norm = [a / total_arc for a in arc]

    all_verts = []
    for ri, (rad, ay) in enumerate(profile_ry):
        if rad <= 1e-6:
            pt = gvec(0.0, ay, 0.0) if axis == "Y" else gvec(0.0, 0.0, ay)
            v = bm.verts.new(xform @ pt)
            rings.append([v])
            all_verts.append(v)
        else:
            ring = []
            # Smooth flute fade near ends of flute_y_range
            fy0, fy1 = flute_y_range
            f_env = 0.0
            if flute_count > 0 and flute_amp > 0.0 and fy0 < ay < fy1:
                t_lo = min(1.0, (ay - fy0) / max(1e-5, (fy1 - fy0) * 0.22))
                t_hi = min(1.0, (fy1 - ay) / max(1e-5, (fy1 - fy0) * 0.22))
                f_env = min(t_lo, t_hi)
            for si in range(segs):
                th = (si / float(segs)) * math.tau
                rr = rad + (flute_amp * f_env * math.cos(th * flute_count))
                cx = rr * math.cos(th)
                cz = rr * math.sin(th)
                if axis == "Y":
                    pt = gvec(cx, ay, cz)
                else:
                    pt = gvec(cx, cz, ay)
                v = bm.verts.new(xform @ pt)
                ring.append(v)
                all_verts.append(v)
            rings.append(ring)

    new_faces = []
    for ri in range(n_rings - 1):
        rA = rings[ri]
        rB = rings[ri + 1]
        va_uv = v0 + v_norm[ri] * (v1 - v0)
        vb_uv = v0 + v_norm[ri + 1] * (v1 - v0)
        if len(rA) == 1 and len(rB) == 1:
            continue
        elif len(rA) == 1:
            pole = rA[0]
            for si in range(segs):
                snext = (si + 1) % segs
                ua = u0 + (si / float(segs)) * (u1 - u0)
                ub = u0 + ((si + 1) / float(segs)) * (u1 - u0)
                verts_f = (pole, rB[si], rB[snext]) if axis == "Y" else (pole, rB[snext], rB[si])
                try:
                    f = bm.faces.new(verts_f)
                    f.material_index = mat_idx
                    f.smooth = smooth
                    uvs = [(0.5 * (ua + ub), va_uv), (ua, vb_uv), (ub, vb_uv)] if axis == "Y" else [(0.5 * (ua + ub), va_uv), (ub, vb_uv), (ua, vb_uv)]
                    for l, uv in zip(f.loops, uvs):
                        l[uv_layer].uv = uv
                    new_faces.append(f)
                except ValueError:
                    pass
        elif len(rB) == 1:
            pole = rB[0]
            for si in range(segs):
                snext = (si + 1) % segs
                ua = u0 + (si / float(segs)) * (u1 - u0)
                ub = u0 + ((si + 1) / float(segs)) * (u1 - u0)
                verts_f = (rA[si], pole, rA[snext]) if axis == "Y" else (rA[si], rA[snext], pole)
                try:
                    f = bm.faces.new(verts_f)
                    f.material_index = mat_idx
                    f.smooth = smooth
                    uvs = [(ua, va_uv), (0.5 * (ua + ub), vb_uv), (ub, va_uv)] if axis == "Y" else [(ua, va_uv), (ub, va_uv), (0.5 * (ua + ub), vb_uv)]
                    for l, uv in zip(f.loops, uvs):
                        l[uv_layer].uv = uv
                    new_faces.append(f)
                except ValueError:
                    pass
        else:
            for si in range(segs):
                snext = (si + 1) % segs
                ua = u0 + (si / float(segs)) * (u1 - u0)
                ub = u0 + ((si + 1) / float(segs)) * (u1 - u0)
                verts_f = (rA[si], rB[si], rB[snext], rA[snext]) if axis == "Y" else (rA[si], rA[snext], rB[snext], rB[si])
                uvs = [(ua, va_uv), (ua, vb_uv), (ub, vb_uv), (ub, va_uv)] if axis == "Y" else [(ua, va_uv), (ub, va_uv), (ub, vb_uv), (ua, vb_uv)]
                try:
                    f = bm.faces.new(verts_f)
                    f.material_index = mat_idx
                    f.smooth = smooth
                    for l, uv in zip(f.loops, uvs):
                        l[uv_layer].uv = uv
                    new_faces.append(f)
                except ValueError:
                    pass

    # Optional flat end caps
    if cap_bottom and len(rings[0]) == segs:
        try:
            f = bm.faces.new(tuple(rings[0]) if axis == "Y" else tuple(reversed(rings[0])))
            f.material_index = mat_idx
            f.smooth = False
            um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            ru, rv = 0.44 * (u1 - u0), 0.44 * (v1 - v0)
            for idx_l, l in enumerate(f.loops):
                th = (idx_l / float(segs)) * math.tau
                l[uv_layer].uv = (um + ru * math.cos(th), vm + rv * math.sin(th))
            new_faces.append(f)
        except ValueError:
            pass
    if cap_top and len(rings[-1]) == segs:
        try:
            f = bm.faces.new(tuple(reversed(rings[-1])) if axis == "Y" else tuple(rings[-1]))
            f.material_index = mat_idx
            f.smooth = False
            um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            ru, rv = 0.44 * (u1 - u0), 0.44 * (v1 - v0)
            for idx_l, l in enumerate(f.loops):
                th = (idx_l / float(segs)) * math.tau
                l[uv_layer].uv = (um + ru * math.cos(th), vm + rv * math.sin(th))
            new_faces.append(f)
        except ValueError:
            pass

    return all_verts, new_faces


def add_uv_sphere(
    bm: bmesh.types.BMesh,
    radius: float,
    segs: int,
    rings_n: int,
    mat_idx: int,
    uv_rect: tuple,
    xform: Matrix = Matrix.Identity(4),
):
    """Smooth UV sphere for annealed basalt-glass marbles, mapped cleanly inside uv_rect."""
    profile = [(0.0, -radius)]
    for i in range(1, rings_n):
        phi = -math.pi * 0.5 + (i / float(rings_n)) * math.pi
        profile.append((radius * math.cos(phi), radius * math.sin(phi)))
    profile.append((0.0, radius))
    return add_lathe_y(bm, profile, segs, mat_idx, uv_rect, xform, cap_bottom=False, cap_top=False, smooth=True)


def finalize_prop_object(name: str, bm: bmesh.types.BMesh, materials: list, split_angle_deg: float = 44.0, enforce_y0: bool = False):
    """
    Clean normals, split sharp creases so Blender 5.3 exports crisp shading to glTF/Godot,
    optionally verify/snap y_min == 0.000 in Godot coords (Blender z_min == 0.000), and build Mesh Object.
    """
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Split sharp edges between smooth faces or where smooth meets flat so curved bevels stay crisp!
    thresh = math.radians(split_angle_deg)
    sharp_edges = []
    for e in bm.edges:
        if len(e.link_faces) == 2:
            f0, f1 = e.link_faces[0], e.link_faces[1]
            if (f0.smooth != f1.smooth) or (e.calc_face_angle(0.0) > thresh):
                sharp_edges.append(e)
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)

    if enforce_y0 and len(bm.verts) > 0:
        z_min = min(v.co.z for v in bm.verts)
        if abs(z_min) > 1e-6:
            bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, -z_min)), verts=bm.verts)

    # Triangulate cleanly so Blender 5.3 glTF exporter computes Mikktspace tangents for every normal-mapped face!
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for m in materials:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ===========================================================================
# HERO PROP BUILDERS (6 EXACT NAMED NODES)
# ===========================================================================

# Material index constants (consistent across all meshes, unused slots pruned at end!)
M_ASTRO = 0
M_PHASE = 1
M_HARD = 2
M_OPTIC = 3
M_CERAM = 4
M_TEXT = 5

# Hardware Atlas UV Rects (padded cleanly to prevent mip bleed)
UV_HW_MAG   = (0.015, 0.265, 0.485, 0.485)   # Matte black magnesium alloy
UV_HW_GRIP  = (0.015, 0.015, 0.485, 0.235)   # Pebble leatherette camera grip
UV_HW_BARR  = (0.515, 0.265, 0.985, 0.485)   # 300mm telephoto anodized barrel w/ markings
UV_HW_BARR_PLAIN = (0.520, 0.482, 0.620, 0.496)  # Pure matte-black anodized aluminum (clear of APO amber stripe!)
UV_HW_RUB   = (0.515, 0.015, 0.985, 0.235)   # Ribbed rubber focus/zoom ring
UV_HW_RED   = (0.015, 0.765, 0.235, 0.985)   # Crimson-red anodized lens mount ring
UV_HW_PEEK  = (0.265, 0.765, 0.485, 0.985)   # Honey-tan 3D-printed PEEK cradle
UV_HW_FRAME = (0.015, 0.515, 0.235, 0.735)   # Dark brushed-anodized gallery frame aluminum
UV_HW_AMBER = (0.265, 0.515, 0.485, 0.735)   # Burnt-amber Pelican latch polymer
UV_HW_CAL_RULE = (0.515, 0.875, 0.985, 0.985) # Caliper laser-etched mm ruler scale
UV_HW_CAL_METAL = (0.520, 0.955, 0.620, 0.990) # Plain brushed caliper stainless
UV_HW_CAL_LCD  = (0.520, 0.765, 0.980, 0.865) # Caliper dark digital LCD housing
UV_HW_PELICAN  = (0.515, 0.515, 0.985, 0.735) # Pelican charcoal stippled polymer (w/ center badge)
UV_HW_PEL_PLAIN = (0.515, 0.515, 0.630, 0.730) # Plain charcoal stippled Pelican shell

# Optics & Glass Atlas UV Rects
UV_OPT_LENS    = (0.015, 0.515, 0.485, 0.985) # Multi-coated blue-green front optic
UV_OPT_AMBER   = (0.515, 0.515, 0.985, 0.985) # Volcanic amber basalt-glass marble
UV_OPT_EMERALD = (0.015, 0.015, 0.485, 0.485) # Obsidian-emerald basalt-glass marble
UV_OPT_COBALT  = (0.515, 0.015, 0.985, 0.485) # Twilight-cobalt basalt-glass marble

# Ceramics & Wood Atlas UV Rects
UV_CER_FULL    = (0.010, 0.010, 0.490, 0.990) # Full terracotta body + dipped glaze lip at top (v=0.8..1.0)
UV_CER_MATTE   = (0.015, 0.015, 0.485, 0.740) # Pure unglazed matte terracotta-basalt clay
UV_CER_GLZ_RIM = (0.015, 0.820, 0.485, 0.985) # Satin dark-basalt glaze interior/rim
UV_CER_COUPONS = [
    (0.506, 0.508, 0.619, 0.992),  # V-01 Matte Terracotta Sinter
    (0.631, 0.508, 0.744, 0.992),  # V-02 Iron-Amber Ash 1180 C
    (0.756, 0.508, 0.869, 0.992),  # V-03 Basalt-Celadon 1260 C
    (0.881, 0.508, 0.994, 0.992),  # V-04 Twilight-Cobalt Vitreous 1340 C
]
UV_WOOD_WALNUT = (0.515, 0.015, 0.985, 0.485) # Oiled American walnut wood

# Textiles & Wool Atlas UV Rects
UV_TEX_WOOL    = (0.015, 0.515, 0.985, 0.985) # Spun-basalt rockwool mineral fibers
UV_TEX_FELT    = (0.015, 0.015, 0.485, 0.485) # Twilight-blue quilted wool felt
UV_TEX_FLEECE  = (0.515, 0.015, 0.735, 0.485) # Warm cream shearling fleece
UV_TEX_SOLE    = (0.765, 0.265, 0.985, 0.485) # Charcoal textured rubber outsole
UV_TEX_TAB     = (0.765, 0.015, 0.985, 0.235) # Burnt-amber woven heel tab


def build_prop_1_south_gallery(mats):
    """
    WallArt_South_BlueSunsetGrid (0.90 x 0.64 m 2x2 gallery grid).
    Mounted at (desk_cx, ftop + 1.54, wall_s_z), yaw = 0.0.
    Back sits flush at z = -0.023 (wall plane in_z0), front bezel at z = +0.008.
    """
    bm = bmesh.new()
    # 4 crisp gallery frames: each 0.425 W x 0.295 H, gap = 0.050 m -> total 0.900 W x 0.640 H EXACT!
    fw, fh = 0.425, 0.295
    gap = 0.050
    bezel = 0.018
    z_back = -0.023
    z_front = +0.008
    z_art = -0.001
    depth = z_front - z_back

    quads = [
        # (cx, cy, uv_rect in Mat_Mei_AstroGallery2K)
        (-0.5 * (fw + gap), +0.5 * (fh + gap), (0.004, 0.504, 0.496, 0.996)),  # TL: Blue Sunset Halo
        (+0.5 * (fw + gap), +0.5 * (fh + gap), (0.504, 0.504, 0.996, 0.996)),  # TR: Phobos Transit
        (-0.5 * (fw + gap), -0.5 * (fh + gap), (0.004, 0.004, 0.496, 0.496)),  # BL: Earth & Moon
        (+0.5 * (fw + gap), -0.5 * (fh + gap), (0.504, 0.004, 0.996, 0.496)),  # BR: Milky Way over H1-H3
    ]

    for cx, cy, uv_q in quads:
        zc = 0.5 * (z_back + z_front)
        # 4 stepped shadow-box perimeter rails (top, bottom, left, right) w/ sleek chamfer
        add_box(bm, (fw, bezel, depth), M_HARD, UV_HW_FRAME,
                gmat_trs(cx, cy + fh * 0.5 - bezel * 0.5, zc), bevel=0.0022, bevel_segs=1)
        add_box(bm, (fw, bezel, depth), M_HARD, UV_HW_FRAME,
                gmat_trs(cx, cy - fh * 0.5 + bezel * 0.5, zc), bevel=0.0022, bevel_segs=1)
        inner_h = fh - 2.0 * bezel
        add_box(bm, (bezel, inner_h, depth), M_HARD, UV_HW_FRAME,
                gmat_trs(cx - fw * 0.5 + bezel * 0.5, cy, zc), bevel=0.0022, bevel_segs=1)
        add_box(bm, (bezel, inner_h, depth), M_HARD, UV_HW_FRAME,
                gmat_trs(cx + fw * 0.5 - bezel * 0.5, cy, zc), bevel=0.0022, bevel_segs=1)
        # Solid backing plate flush on wall
        add_box(bm, (fw - bezel, fh - bezel, 0.008), M_HARD, UV_HW_FRAME,
                gmat_trs(cx, cy, z_back + 0.004))
        # Crisp 2K astrophotography print recessed inside shadow-box bezel
        iw = fw * 0.5 - bezel + 0.002
        ih = fh * 0.5 - bezel + 0.002
        add_quad_godot(
            bm,
            (cx - iw, cy - ih, z_art),
            (cx + iw, cy - ih, z_art),
            (cx + iw, cy + ih, z_art),
            (cx - iw, cy + ih, z_art),
            M_ASTRO, uv_q
        )

    return finalize_prop_object("WallArt_South_BlueSunsetGrid", bm, mats, split_angle_deg=35.0, enforce_y0=False)


def build_prop_2_north_phase_chart(mats):
    """
    WallArt_North_GlazePhaseChart (0.64 x 0.40 m).
    Mounted at (out_x + in_dir * 3.00, ftop + 1.52, wall_n_z), yaw = PI.
    Back flush at local z = -0.023 (lands exact on North wall in_z1 under yaw = PI).
    """
    bm = bmesh.new()
    fw, fh = 0.640, 0.400
    bezel = 0.016
    z_back = -0.023
    z_front = +0.006
    z_art = +0.001
    depth = z_front - z_back
    zc = 0.5 * (z_back + z_front)

    # Anodized dark aluminum technical chart frame
    add_box(bm, (fw, bezel, depth), M_HARD, UV_HW_FRAME, gmat_trs(0.0, fh * 0.5 - bezel * 0.5, zc), bevel=0.002, bevel_segs=1)
    add_box(bm, (fw, bezel, depth), M_HARD, UV_HW_FRAME, gmat_trs(0.0, -fh * 0.5 + bezel * 0.5, zc), bevel=0.002, bevel_segs=1)
    inner_h = fh - 2.0 * bezel
    add_box(bm, (bezel, inner_h, depth), M_HARD, UV_HW_FRAME, gmat_trs(-fw * 0.5 + bezel * 0.5, 0.0, zc), bevel=0.002, bevel_segs=1)
    add_box(bm, (bezel, inner_h, depth), M_HARD, UV_HW_FRAME, gmat_trs(fw * 0.5 - bezel * 0.5, 0.0, zc), bevel=0.002, bevel_segs=1)
    add_box(bm, (fw - bezel, fh - bezel, 0.008), M_HARD, UV_HW_FRAME, gmat_trs(0.0, 0.0, z_back + 0.004))

    # 4 tiny brushed steel corner mounting standoffs on the bezel
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_lathe_y(
                bm, [(0.0045, 0.0), (0.0045, 0.004), (0.0032, 0.0055)], 10,
                M_HARD, UV_HW_CAL_METAL,
                gmat_trs(sx * (fw * 0.5 - 0.009), sy * (fh * 0.5 - 0.009), z_front - 0.001),
                cap_bottom=False, cap_top=True, smooth=True, axis="Z"
            )

    # Crisp 2K SiO2 - Al2O3 - FeO Basalt Fiberization Phase Diagram quad
    iw = fw * 0.5 - bezel + 0.002
    ih = fh * 0.5 - bezel + 0.002
    add_quad_godot(
        bm,
        (-iw, -ih, z_art),
        (+iw, -ih, z_art),
        (+iw, +ih, z_art),
        (-iw, +ih, z_art),
        M_PHASE, (0.002, 0.002, 0.998, 0.998)
    )

    return finalize_prop_object("WallArt_North_GlazePhaseChart", bm, mats, split_angle_deg=35.0, enforce_y0=False)


def build_prop_3_astro_camera_rig(mats):
    """
    DeskProp_AstroCameraRig — Resting flush y_min = 0.000 at (desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.40).
    Sculpted mirrorless astrophotography camera body (pentaprism EVF, dials, grip, red lens-mount ring)
    + 300mm telephoto astro-lens (stepped barrel, ribbed rubber focus/zoom rings, recessed coated blue-green
    front optic, removable lens hood) resting on a custom 3D-printed honey-tan PEEK desktop cradle!
    Oriented locally at yaw = -26 deg so on H3 B3's East desk corner it aims gracefully toward room center (+Z/-X).
    """
    bm = bmesh.new()
    # Whole rig sits in a clean hero frame: +Z along optical axis, angled -38 deg to show 3/4 barrel + crimson ring + coated optic!
    rig_yaw = math.radians(-38.0)
    rig_xform = gmat_trs(0.0, 0.0, 0.0, 0.0, rig_yaw, 0.0)
    # Camera + lens optical centerline tilted gently upward +5 deg on the PEEK cradle
    cam_pitch = math.radians(-5.0)  # Godot +X rotation negative tilts +Z UPWARD (+Y)!
    # Verify: rot_x(a) on (0,0,1) -> (0, -sin(a), cos(a)) -> for a < 0, y = -sin(a) > 0 (tilts UP!).
    opt_y0 = 0.072
    opt_z0 = -0.088
    cam_xform = rig_xform @ gmat_trs(0.0, opt_y0, opt_z0, cam_pitch, 0.0, 0.0)

    # -----------------------------------------------------------------------
    # 1. CUSTOM 3D-PRINTED HONEY-TAN PEEK DESKTOP CRADLE (y_min = 0.000)
    # -----------------------------------------------------------------------
    # Sleek chamfered base rail spanning under body & telephoto lens collar (total Z ~ 0.21 m, W ~ 0.11 m)
    add_box(bm, (0.112, 0.012, 0.214), M_HARD, UV_HW_PEEK,
            rig_xform @ gmat_trs(0.0, 0.006, -0.004), bevel=0.003, bevel_segs=2)
    # 2 side stiffening ribs along cradle base
    for sx in (-1.0, 1.0):
        add_box(bm, (0.010, 0.018, 0.194), M_HARD, UV_HW_PEEK,
                rig_xform @ gmat_trs(sx * 0.044, 0.015, -0.004), bevel=0.002, bevel_segs=1)
    # Rear camera-body support riser pad (under body base z = -0.090)
    add_box(bm, (0.096, 0.022, 0.046), M_HARD, UV_HW_PEEK,
            rig_xform @ gmat_trs(0.0, 0.021, -0.088), bevel=0.003, bevel_segs=1)
    # Rear retention lip behind camera body
    add_box(bm, (0.082, 0.016, 0.009), M_HARD, UV_HW_PEEK,
            rig_xform @ gmat_trs(0.0, 0.036, -0.112), bevel=0.002, bevel_segs=1)

    # Forward sculpted U-cradle stanchion supporting telephoto tripod collar (z = +0.056)
    add_box(bm, (0.084, 0.036, 0.032), M_HARD, UV_HW_PEEK,
            rig_xform @ gmat_trs(0.0, 0.026, 0.056), bevel=0.003, bevel_segs=1)
    # Curved cradle cheek wings cradling lens underside
    for sx in (-1.0, 1.0):
        add_box(bm, (0.014, 0.034, 0.030), M_HARD, UV_HW_PEEK,
                rig_xform @ gmat_trs(sx * 0.038, 0.052, 0.056, 0.0, 0.0, -sx * 0.24), bevel=0.003, bevel_segs=1)
    # Diagonal truss gusset connecting rear & front stanchions
    add_box(bm, (0.024, 0.012, 0.120), M_HARD, UV_HW_PEEK,
            rig_xform @ gmat_trs(0.0, 0.022, -0.014, 0.09, 0.0, 0.0), bevel=0.002, bevel_segs=1)

    # -----------------------------------------------------------------------
    # 2. MIRRORLESS ASTROPHOTOGRAPHY CAMERA BODY (local cam_xform)
    # -----------------------------------------------------------------------
    # Main magnesium chassis (0.130 W x 0.084 H x 0.044 D, centered slightly off optical axis to left-right balance)
    add_box(bm, (0.130, 0.082, 0.042), M_HARD, UV_HW_MAG,
            cam_xform @ gmat_trs(-0.006, 0.0, 0.0), bevel=0.006, bevel_segs=2, smooth=False)
    # Subtle leatherette wrap panel around front & sides of chassis
    add_box(bm, (0.132, 0.060, 0.036), M_HARD, UV_HW_GRIP,
            cam_xform @ gmat_trs(-0.006, -0.004, 0.002), bevel=0.004, bevel_segs=1)
    # Sculpted ergonomic right-hand finger grip (camera right = -X when looking down +Z lens!)
    # Sculpted with smooth rounded pillar + beveled contour
    add_lathe_y(
        bm,
        [(0.0, -0.039), (0.016, -0.039), (0.019, -0.030), (0.020, 0.018), (0.017, 0.035), (0.0, 0.039)],
        14, M_HARD, UV_HW_GRIP,
        cam_xform @ gmat_trs(-0.062, -0.001, 0.022),
        cap_bottom=False, cap_top=False, smooth=True
    )
    # Angled shutter-release deck & crisp metallic shutter button on grip top
    add_box(bm, (0.030, 0.016, 0.030), M_HARD, UV_HW_MAG,
            cam_xform @ gmat_trs(-0.058, 0.038, 0.018, 0.24, 0.0, 0.0), bevel=0.003, bevel_segs=1)
    add_lathe_y(
        bm, [(0.0075, 0.0), (0.0075, 0.005), (0.0055, 0.0085), (0.0, 0.009)],
        12, M_HARD, UV_HW_CAL_METAL,
        cam_xform @ gmat_trs(-0.058, 0.044, 0.022, 0.24, 0.0, 0.0), smooth=True
    )

    # Raised Sculpted Pentaprism EVF Housing (centered on optical axis x = 0.0)
    add_box(bm, (0.048, 0.024, 0.054), M_HARD, UV_HW_MAG,
            cam_xform @ gmat_trs(0.0, 0.050, -0.002), bevel=0.005, bevel_segs=2)
    # Angled front pentaprism nose cap
    add_box(bm, (0.040, 0.018, 0.024), M_HARD, UV_HW_MAG,
            cam_xform @ gmat_trs(0.0, 0.048, 0.022, 0.32, 0.0, 0.0), bevel=0.004, bevel_segs=1)
    # Metallic Hot-Shoe Accessory Rail atop EVF
    add_box(bm, (0.022, 0.004, 0.022), M_HARD, UV_HW_CAL_METAL,
            cam_xform @ gmat_trs(0.0, 0.063, -0.002), bevel=0.0008, bevel_segs=1)
    # Soft rubber EVF eyecup & optical eyepiece window at rear (-Z)
    add_box(bm, (0.032, 0.022, 0.012), M_HARD, UV_HW_RUB,
            cam_xform @ gmat_trs(0.0, 0.050, -0.032), bevel=0.003, bevel_segs=1)
    add_quad_godot(
        bm, (0.010, 0.043, -0.0385), (-0.010, 0.043, -0.0385),
        (-0.010, 0.057, -0.0385), (0.010, 0.057, -0.0385),
        M_OPTIC, UV_OPT_COBALT, cam_xform
    )

    # 3 Knurled Top Control Dials (Mode dial on +X shoulder, Shutter & ISO dials on -X shoulder)
    dial_specs = [
        (+0.042, 0.043, -0.003, 0.0125, 0.010),  # Left Mode dial
        (-0.036, 0.043, -0.004, 0.0110, 0.009),  # Shutter speed dial
        (-0.056, 0.043, -0.010, 0.0085, 0.007),  # Exposure comp dial
    ]
    for dx, dy, dz, dr, dh in dial_specs:
        add_lathe_y(
            bm, [(dr, 0.0), (dr, dh * 0.85), (dr * 0.88, dh), (0.0, dh)],
            16, M_HARD, UV_HW_RUB, cam_xform @ gmat_trs(dx, dy, dz),
            flute_count=16, flute_amp=0.0006, flute_y_range=(0.001, dh * 0.82),
            cap_bottom=False, cap_top=False, smooth=True
        )

    # Rear Tilting 3.2" Astro-Review LCD Panel (back face -Z)
    add_box(bm, (0.078, 0.054, 0.008), M_HARD, UV_HW_MAG,
            cam_xform @ gmat_trs(-0.012, -0.004, -0.023, -0.06, 0.0, 0.0), bevel=0.0015, bevel_segs=1)
    add_quad_godot(
        bm, (0.024, -0.028, -0.0276), (-0.048, -0.028, -0.0276),
        (-0.048, +0.020, -0.0276), (0.024, +0.020, -0.0276),
        M_OPTIC, UV_OPT_COBALT, cam_xform @ gmat_trs(0.0, 0.0, 0.0, -0.06, 0.0, 0.0)
    )

    # Signature Machined CRIMSON-RED Anodized Lens-Mount Flange Ring!
    add_lathe_y(
        bm,
        [(0.032, 0.019), (0.0355, 0.021), (0.0355, 0.0275), (0.0335, 0.0295), (0.030, 0.0295)],
        24, M_HARD, UV_HW_RED, cam_xform, cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )

    # -----------------------------------------------------------------------
    # 3. 300mm TELEPHOTO ASTRO-LENS + RIBBED RINGS + COATED FRONT OPTIC + HOOD
    # -----------------------------------------------------------------------
    # Rear throat + main anodized barrel with 300mm scale markings (z = 0.028 .. 0.140)
    barrel_rear = [
        (0.0305, 0.028), (0.0325, 0.034), (0.0350, 0.052),
        (0.0380, 0.064), (0.0385, 0.096), (0.0405, 0.106),
        (0.0415, 0.140), (0.0440, 0.158), (0.0450, 0.184),
        (0.0420, 0.186), (0.0385, 0.186), (0.0375, 0.168),  # stepped inner matte baffle
    ]
    add_lathe_y(bm, barrel_rear, 24, M_HARD, UV_HW_BARR, cam_xform,
                cap_bottom=False, cap_top=False, smooth=True, axis="Z")

    # Ribbed Rubber Zoom / Aperture Control Ring (z = 0.066 .. 0.092)
    add_lathe_y(
        bm,
        [(0.0385, 0.066), (0.0402, 0.068), (0.0402, 0.090), (0.0385, 0.092)],
        24, M_HARD, UV_HW_RUB, cam_xform,
        flute_count=24, flute_amp=0.0009, flute_y_range=(0.068, 0.090),
        cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )

    # Wide Tactile Ribbed Rubber Manual Astro-Focus Ring (z = 0.112 .. 0.152)
    add_lathe_y(
        bm,
        [(0.0415, 0.112), (0.0442, 0.115), (0.0442, 0.149), (0.0422, 0.152)],
        28, M_HARD, UV_HW_RUB, cam_xform,
        flute_count=28, flute_amp=0.0011, flute_y_range=(0.115, 0.149),
        cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )

    # Second subtle burnt-amber/crimson APO accent ring near front objective (z = 0.172 .. 0.177)
    add_lathe_y(
        bm, [(0.0450, 0.172), (0.0456, 0.173), (0.0456, 0.176), (0.0450, 0.177)],
        24, M_HARD, UV_HW_RED, cam_xform, cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )

    # Removable Cylindrical Astro Lens Hood (bayonet step at z = 0.184 .. 0.236, matte black anodized!)
    hood_prof = [
        (0.0450, 0.182), (0.0472, 0.186), (0.0478, 0.234), (0.0466, 0.237),
        (0.0440, 0.237), (0.0432, 0.233), (0.0422, 0.186), (0.0385, 0.184),
    ]
    add_lathe_y(bm, hood_prof, 24, M_HARD, UV_HW_MAG, cam_xform,
                cap_bottom=False, cap_top=False, smooth=True, axis="Z")

    # Recessed Convex Multi-Coated Blue-Green Front Optical Glass Element! (z ~ 0.168 .. 0.179)
    # Spherical dome cap recessed safely inside hood, mapped cleanly to UV_OPT_LENS radial AR coating!
    optic_prof = []
    r_opt = 0.0378
    for i in range(0, 7):
        t = i / 6.0  # 0 at rim -> 1 at center apex
        rr = r_opt * (1.0 - t)
        zz = 0.168 + 0.0105 * math.cos((1.0 - t) * math.pi * 0.5)
        optic_prof.append((rr, zz))
    # Build planar-UV mapped convex front optic so the radial AR coating is centered dead-on!
    uv_layer = bm.loops.layers.uv.verify()
    _, optic_faces = add_lathe_y(
        bm, optic_prof, 24, M_OPTIC, UV_OPT_LENS, cam_xform,
        cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )
    inv_cam = cam_xform.inverted()
    u0, v0, u1, v1 = UV_OPT_LENS
    um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.48 * (u1 - u0), 0.48 * (v1 - v0)
    for f in optic_faces:
        for l in f.loops:
            p_loc = inv_cam @ l.vert.co  # Blender local: x=gx, y=-gz, z=gy
            l[uv_layer].uv = (um + (p_loc.x / r_opt) * ru, vm + (p_loc.z / r_opt) * rv)

    # Rotatable Tripod Mounting Collar & Arca-Swiss Foot seated directly in PEEK front saddle!
    add_lathe_y(
        bm, [(0.0405, 0.130), (0.0432, 0.132), (0.0432, 0.148), (0.0405, 0.150)],
        20, M_HARD, UV_HW_MAG, cam_xform, cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )
    add_box(bm, (0.034, 0.022, 0.042), M_HARD, UV_HW_MAG,
            cam_xform @ gmat_trs(0.0, -0.046, 0.140), bevel=0.002, bevel_segs=1)
    # Thumb locking knob on side of tripod collar
    add_lathe_y(
        bm, [(0.0055, 0.0), (0.0065, 0.012), (0.0055, 0.014), (0.0, 0.014)],
        10, M_HARD, UV_HW_CAL_METAL,
        cam_xform @ gmat_trs(0.041, -0.012, 0.140, 0.0, 0.0, -math.pi * 0.5), smooth=True
    )

    return finalize_prop_object("DeskProp_AstroCameraRig", bm, mats, split_angle_deg=44.0, enforce_y0=True)


def build_prop_4_basalt_glass_marbles(mats):
    """
    DeskProp_BasaltGlassMarbles — Resting flush y_min = 0.000 at (desk_cx + in_dir * 0.48, desk_top_y, in_z0 + 0.34).
    Collision-verified specifically for H3 B3 (in_dir = -1.0):
      - Sculpted sintered-ceramic fluted display dish (dx=-0.025, dz=+0.035, y=+0.006 atop 6mm leather mat!)
        holding 5 glossy annealed Martian basalt-glass marbles (deep volcanic amber x2, obsidian-emerald x1,
        twilight-cobalt x2) with exact pairwise clearance!
      - 3 sample spun-basalt rockwool test plugs on the bare walnut desk strip (dx ~ -0.142, y=0.000)!
      - Detailed anodized digital vernier caliper on the bare walnut strip (dx ~ -0.194, dz=+0.115, y=0.000)!
    Zero overlap with leather mat edge (dx=-0.10), ceramic mug (dx=-0.07, dz=-0.09), mouse (dx=+0.085, dz=+0.11),
    or desk West edge (dx=-0.24)!
    """
    bm = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. SCULPTED SINTERED-CERAMIC FLUTED DISPLAY DISH (atop 6mm desk mat)
    # -----------------------------------------------------------------------
    dish_x, dish_y, dish_z = -0.025, 0.006, +0.035
    dish_xf = gmat_trs(dish_x, dish_y, dish_z)
    # Continuous hollow dish profile: foot base -> flared fluted outer wall -> rolled lip -> smooth concave basin!
    dish_prof = [
        (0.000, 0.000),
        (0.036, 0.000),   # flat glazed foot ring
        (0.041, 0.003),   # stepped foot undercut
        (0.052, 0.011),   # curved lower belly
        (0.059, 0.021),   # fluted upper wall
        (0.060, 0.026),   # outer rim lip
        (0.056, 0.0275),  # rounded rim top
        (0.052, 0.025),   # inner rim
        (0.045, 0.014),   # smooth concave basin wall
        (0.030, 0.0085),  # inner floor curve
        (0.000, 0.0075),  # basin center floor (y_local = 0.0075 -> world y = 0.0135)
    ]
    # 32 segs with 16 graceful sculptural radial flutes on outer wall!
    add_lathe_y(
        bm, dish_prof, 32, M_CERAM, UV_CER_FULL, dish_xf,
        flute_count=16, flute_amp=0.0018, flute_y_range=(0.004, 0.025),
        cap_bottom=False, cap_top=False, smooth=True
    )

    # -----------------------------------------------------------------------
    # 2. FIVE GLOSSY ANNEALED MARTIAN BASALT-GLASS MARBLES IN BASIN
    #    Basin floor sits at y = dish_y + 0.0075 = 0.0135 at center, rising slightly toward r=0.035!
    #    Verified pairwise spacing > r_i + r_j + 1.5 mm (ZERO intersection!)
    # -----------------------------------------------------------------------
    marbles = [
        # (local_x, local_z, radius, uv_tile, rot_euler)
        (0.000,  -0.002, 0.0142, UV_OPT_AMBER,   (0.4, 0.8, 0.2)),   # Hero center Volcanic Amber
        (-0.025, +0.015, 0.0134, UV_OPT_COBALT,  (1.1, 0.3, 0.7)),   # Front-left Twilight-Cobalt
        (+0.024, +0.016, 0.0136, UV_OPT_EMERALD, (0.6, 1.4, 0.5)),   # Front-right Obsidian-Emerald
        (-0.023, -0.019, 0.0126, UV_OPT_COBALT,  (2.1, 0.5, 1.2)),   # Back-left Twilight-Cobalt
        (+0.024, -0.018, 0.0130, UV_OPT_AMBER,   (0.9, 2.2, 0.4)),   # Back-right Volcanic Amber
    ]
    for mx, mz, mr, muv, mrot in marbles:
        dist = math.hypot(mx, mz)
        # Approximate concave basin floor height at radial distance dist
        basin_h = 0.0075 + 0.0038 * ((dist / 0.035) ** 2)
        my = dish_y + basin_h + mr * 0.96  # snug tangent contact with concave ceramic dish!
        add_uv_sphere(
            bm, mr, 16, 10, M_OPTIC, muv,
            gmat_trs(dish_x + mx, my, dish_z + mz, mrot[0], mrot[1], mrot[2])
        )

    # -----------------------------------------------------------------------
    # 3. THREE SAMPLE SPUN-BASALT ROCKWOOL TEST PLUGS (bare walnut strip, y=0.000)
    # -----------------------------------------------------------------------
    plug_r = 0.0135
    plug_h = 0.036
    plug_prof = [
        (0.000, 0.000), (plug_r * 0.94, 0.000), (plug_r * 1.02, 0.005),
        (plug_r * 0.99, 0.014), (plug_r * 1.03, 0.025), (plug_r * 0.98, 0.033),
        (plug_r * 0.86, plug_h), (0.000, plug_h - 0.001)
    ]
    # Plug 1: Standing upright (back-left)
    add_lathe_y(bm, plug_prof, 14, M_TEXT, UV_TEX_WOOL,
                gmat_trs(-0.132, 0.0, +0.008), cap_bottom=False, cap_top=False, smooth=True)
    # Subtle matte charcoal lab sample band around Plug 1
    add_lathe_y(bm, [(plug_r * 1.04, 0.012), (plug_r * 1.04, 0.021)], 14, M_HARD, UV_HW_MAG,
                gmat_trs(-0.132, 0.0, +0.008), cap_bottom=False, cap_top=False, smooth=True)

    # Plug 2: Standing upright beside Plug 1 (slightly taller dense sample)
    add_lathe_y(bm, [(r, y * 1.12) for r, y in plug_prof], 14, M_TEXT, UV_TEX_WOOL,
                gmat_trs(-0.146, 0.0, +0.044, 0.0, 0.9, 0.0), cap_bottom=False, cap_top=False, smooth=True)

    # Plug 3: Resting horizontally on its side (flush y_min = 0.000!)
    add_lathe_y(bm, plug_prof, 14, M_TEXT, UV_TEX_WOOL,
                gmat_trs(-0.130, plug_r * 0.98, +0.088, 0.0, 0.42, math.pi * 0.5),
                cap_bottom=False, cap_top=False, smooth=True)

    # -----------------------------------------------------------------------
    # 4. ANODIZED DIGITAL VERNIER CALIPER (bare walnut strip, y_min = 0.000)
    #    Centered at dx = -0.194, dz = +0.116, oriented along Z (slight -7 deg)
    #    Total Z span ~ 0.180 m -> dz in [+0.026, +0.206], dx in [-0.226, -0.160]
    # -----------------------------------------------------------------------
    cal_xf = gmat_trs(-0.194, 0.0, +0.116, 0.0, math.radians(-7.0), 0.0)
    # Main graduated steel beam (172 mm long along Z, 16 mm wide along X, 3.8 mm thick, lying flat y in [0.001, 0.0048])
    add_box(bm, (0.016, 0.0038, 0.172), M_HARD, UV_HW_CAL_RULE,
            cal_xf @ gmat_trs(0.0, 0.0029, 0.0), bevel=0.0006, bevel_segs=1)
    # Re-map top face of main beam so mm ruler runs cleanly along its length!
    # Fixed outer measuring jaw (at z = -0.086, extending toward -X)
    add_box(bm, (0.036, 0.0042, 0.012), M_HARD, UV_HW_CAL_METAL,
            cal_xf @ gmat_trs(-0.014, 0.0030, -0.080), bevel=0.0008, bevel_segs=1)
    add_box(bm, (0.014, 0.0042, 0.010), M_HARD, UV_HW_CAL_METAL,
            cal_xf @ gmat_trs(-0.029, 0.0030, -0.081, 0.0, -0.35, 0.0), bevel=0.0006, bevel_segs=1)
    # Fixed inner measuring nib (extending toward +X)
    add_box(bm, (0.018, 0.0040, 0.007), M_HARD, UV_HW_CAL_METAL,
            cal_xf @ gmat_trs(+0.014, 0.0030, -0.082), bevel=0.0006, bevel_segs=1)

    # Sliding jaw carriage open to ~26.4 mm (z = -0.048)
    s_z = -0.044
    # Sliding outer jaw
    add_box(bm, (0.036, 0.0042, 0.012), M_HARD, UV_HW_CAL_METAL,
            cal_xf @ gmat_trs(-0.014, 0.0030, s_z), bevel=0.0008, bevel_segs=1)
    add_box(bm, (0.014, 0.0042, 0.010), M_HARD, UV_HW_CAL_METAL,
            cal_xf @ gmat_trs(-0.029, 0.0030, s_z + 0.001, 0.0, +0.35, 0.0), bevel=0.0006, bevel_segs=1)
    # Sliding inner measuring nib
    add_box(bm, (0.018, 0.0040, 0.007), M_HARD, UV_HW_CAL_METAL,
            cal_xf @ gmat_trs(+0.014, 0.0030, s_z - 0.002), bevel=0.0006, bevel_segs=1)
    # Dark-anodized digital LCD readout housing riding on the beam
    add_box(bm, (0.028, 0.0092, 0.056), M_HARD, UV_HW_CAL_LCD,
            cal_xf @ gmat_trs(-0.003, 0.0046, s_z + 0.026), bevel=0.0016, bevel_segs=1)
    # Crisp upward-facing LCD face quad showing "26.42 mm"
    add_quad_godot(
        bm,
        (-0.014, 0.0094, s_z + 0.002),
        (-0.014, 0.0094, s_z + 0.050),
        (+0.008, 0.0094, s_z + 0.050),
        (+0.008, 0.0094, s_z + 0.002),
        M_HARD, UV_HW_CAL_LCD, cal_xf
    )
    # Knurled thumb roller & top locking thumbscrew
    add_lathe_y(
        bm, [(0.0052, -0.003), (0.0052, +0.003)], 12, M_HARD, UV_HW_CAL_METAL,
        cal_xf @ gmat_trs(-0.018, 0.0048, s_z + 0.054), cap_bottom=True, cap_top=True, smooth=True
    )
    add_lathe_y(
        bm, [(0.0035, 0.0), (0.0035, 0.006)], 10, M_HARD, UV_HW_CAL_METAL,
        cal_xf @ gmat_trs(+0.013, 0.005, s_z + 0.022, 0.0, 0.0, -math.pi * 0.5),
        cap_bottom=False, cap_top=True, smooth=True
    )

    return finalize_prop_object("DeskProp_BasaltGlassMarbles", bm, mats, split_angle_deg=44.0, enforce_y0=True)


def build_prop_5_caddy_case_and_slippers(mats):
    """
    Caddy_CameraCaseAndSlippers — Resting flush y_min = 0.000 on South-wall low bench
    at (caddy_cx, caddy_top_y, in_z0 + 0.19).
    Fits cleanly within 0.74 m W x 0.34 m D bench top and well under mid shelf (+0.474 m clearance!).
      - Compact padded charcoal Pelican-style astro-lens hard case w/ 2 burnt-amber latches (+X half)
      - Neat pair of sculpted twilight-blue indoor slippers w/ cream fleece lining (-X half)
    """
    bm = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. COMPACT CHARCOAL PELICAN-STYLE ASTRO-LENS HARD CASE (dx=+0.145, dz=+0.005)
    #    Dimensions: 0.320 W x 0.146 H x 0.235 D
    # -----------------------------------------------------------------------
    case_xf = gmat_trs(+0.145, 0.0, +0.005, 0.0, math.radians(-4.0), 0.0)
    cw, cd = 0.320, 0.235
    # 4 corner rubber base feet (y = 0.000 .. 0.006)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm, (0.044, 0.006, 0.036), M_HARD, UV_HW_RUB,
                    case_xf @ gmat_trs(sx * (cw * 0.5 - 0.032), 0.003, sz * (cd * 0.5 - 0.028)), bevel=0.0015, bevel_segs=1)

    # Lower molded Pelican tub (y = 0.005 .. 0.100)
    add_box(bm, (cw, 0.095, cd), M_HARD, UV_HW_PEL_PLAIN,
            case_xf @ gmat_trs(0.0, 0.0525, 0.0), bevel=0.008, bevel_segs=2)
    # Recessed dark O-ring dust-seal collar band between tub and lid (y = 0.098 .. 0.106)
    add_box(bm, (cw + 0.006, 0.008, cd + 0.006), M_HARD, UV_HW_RUB,
            case_xf @ gmat_trs(0.0, 0.102, 0.0), bevel=0.002, bevel_segs=1)
    # Upper molded Pelican lid (y = 0.106 .. 0.142)
    add_box(bm, (cw, 0.036, cd), M_HARD, UV_HW_PEL_PLAIN,
            case_xf @ gmat_trs(0.0, 0.124, 0.0), bevel=0.007, bevel_segs=2)
    # Branded center nameplate plaque on top lid ("VESTA OPTICS · ASTRO 300mm APO")
    add_box(bm, (0.118, 0.004, 0.058), M_HARD, UV_HW_PEL_PLAIN,
            case_xf @ gmat_trs(0.0, 0.143, 0.0), bevel=0.001, bevel_segs=1)
    add_quad_godot(
        bm,
        (-0.056, 0.1455, +0.026), (+0.056, 0.1455, +0.026),
        (+0.056, 0.1455, -0.026), (-0.056, 0.1455, -0.026),
        M_HARD, (0.640, 0.560, 0.865, 0.675), case_xf
    )

    # 6 Structural molded reinforcing exterior ribs across the Pelican lid (3 left, 3 right of nameplate)
    for rx in (-0.124, -0.094, -0.068, +0.068, +0.094, +0.124):
        add_box(bm, (0.014, 0.008, cd - 0.032), M_HARD, UV_HW_PEL_PLAIN,
                case_xf @ gmat_trs(rx, 0.144, 0.0), bevel=0.0025, bevel_segs=1)
    # 4 Reinforced corner bumper guards (wrapping lower & upper corners)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(bm, (0.034, 0.128, 0.030), M_HARD, UV_HW_PEL_PLAIN,
                    case_xf @ gmat_trs(sx * (cw * 0.5 - 0.013), 0.072, sz * (cd * 0.5 - 0.011)),
                    bevel=0.005, bevel_segs=1)

    # 2 SIGNATURE BURNT-AMBER DOUBLE-THROW LATCHES on front (+Z) face!
    for sx in (-1.0, 1.0):
        lx = sx * 0.092
        # Latch guard wings
        for wx in (-0.020, +0.020):
            add_box(bm, (0.008, 0.052, 0.018), M_HARD, UV_HW_PEL_PLAIN,
                    case_xf @ gmat_trs(lx + wx, 0.092, cd * 0.5 + 0.006), bevel=0.002, bevel_segs=1)
        # Burnt-amber contoured double-throw latch paddle + bottom pull lip
        add_box(bm, (0.030, 0.054, 0.014), M_HARD, UV_HW_AMBER,
                case_xf @ gmat_trs(lx, 0.092, cd * 0.5 + 0.010), bevel=0.003, bevel_segs=1)
        add_box(bm, (0.030, 0.012, 0.018), M_HARD, UV_HW_AMBER,
                case_xf @ gmat_trs(lx, 0.068, cd * 0.5 + 0.014, 0.25, 0.0, 0.0), bevel=0.0025, bevel_segs=1)

    # Front folding carry handle (center +Z) + circular pressure-equalization purge valve knob
    for sx in (-1.0, 1.0):
        add_box(bm, (0.012, 0.020, 0.022), M_HARD, UV_HW_PEL_PLAIN,
                case_xf @ gmat_trs(sx * 0.044, 0.064, cd * 0.5 + 0.010), bevel=0.002, bevel_segs=1)
    add_box(bm, (0.098, 0.016, 0.016), M_HARD, UV_HW_RUB,
            case_xf @ gmat_trs(0.0, 0.064, cd * 0.5 + 0.024), bevel=0.004, bevel_segs=1)
    # Pressure-equalization purge valve (anodized steel ring + dark ribbed center)
    add_lathe_y(
        bm, [(0.011, 0.0), (0.011, 0.007), (0.008, 0.009), (0.0, 0.009)], 12,
        M_HARD, UV_HW_CAL_METAL, case_xf @ gmat_trs(0.0, 0.114, cd * 0.5 + 0.002),
        cap_bottom=False, cap_top=False, smooth=True, axis="Z"
    )

    # -----------------------------------------------------------------------
    # 2. NEAT PAIR OF TWILIGHT-BLUE INDOOR SLIPPERS (dx=-0.242 & -0.118, y=0.000)
    # -----------------------------------------------------------------------
    def add_slipper(sx_pos: float, sz_pos: float, yaw_deg: float, mirror_x: float):
        """Sculpt an ergonomic quilted twilight-blue felt slipper w/ fleece collar & charcoal outsole."""
        xf = gmat_trs(sx_pos, 0.0, sz_pos, 0.0, math.radians(yaw_deg), 0.0)
        # Longitudinal stations along Z (heel z=-0.115 -> toe z=+0.118), half-width w(z), arch asymmetry dx(z)
        # Length = 0.233 m, Max width = 0.090 m
        stations = [
            # (z, half_w, x_off, sole_y0, sole_y1, upper_top_y, has_vamp_cover)
            (-0.115, 0.024,  0.000, 0.001, 0.015, 0.042, False),  # back heel curve
            (-0.088, 0.036,  0.000, 0.000, 0.014, 0.045, False),  # heel cup
            (-0.046, 0.034,  0.003 * mirror_x, 0.000, 0.013, 0.042, False),  # instep waist
            (-0.004, 0.041,  0.002 * mirror_x, 0.000, 0.012, 0.068, True),   # vamp collar opening
            (+0.042, 0.045, -0.001 * mirror_x, 0.000, 0.011, 0.062, True),   # ball of foot
            (+0.086, 0.039, -0.004 * mirror_x, 0.001, 0.011, 0.044, True),   # toe taper
            (+0.116, 0.022, -0.005 * mirror_x, 0.005, 0.013, 0.026, True),   # rounded toe tip rocker
        ]

        uv_layer = bm.loops.layers.uv.verify()

        def loft_closed_tube(rings_pts: list, mat_idx: int, uv_rect: tuple, cap_ends: bool = True, smooth: bool = True):
            u0, v0, u1, v1 = uv_rect
            n_st = len(rings_pts)
            n_pt = len(rings_pts[0])
            b_rings = [[bm.verts.new(xf @ gvec(*p)) for p in ring] for ring in rings_pts]
            for i in range(n_st - 1):
                va = v0 + (i / float(max(1, n_st - 1))) * (v1 - v0)
                vb = v0 + ((i + 1) / float(max(1, n_st - 1))) * (v1 - v0)
                for j in range(n_pt):
                    jn = (j + 1) % n_pt
                    ua = u0 + (j / float(n_pt)) * (u1 - u0)
                    ub = u0 + ((j + 1) / float(n_pt)) * (u1 - u0)
                    try:
                        f = bm.faces.new((b_rings[i][j], b_rings[i + 1][j], b_rings[i + 1][jn], b_rings[i][jn]))
                        f.material_index = mat_idx
                        f.smooth = smooth
                        for l, uv in zip(f.loops, [(ua, va), (ua, vb), (ub, vb), (ub, va)]):
                            l[uv_layer].uv = uv
                    except ValueError:
                        pass
            if cap_ends:
                for ring, rev in ((b_rings[0], True), (b_rings[-1], False)):
                    try:
                        f = bm.faces.new(tuple(reversed(ring)) if rev else tuple(ring))
                        f.material_index = mat_idx
                        f.smooth = False
                        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
                        for l in f.loops:
                            l[uv_layer].uv = (um, vm)
                    except ValueError:
                        pass

        # A) Contoured dark charcoal rubber outsole (full length, flush y=0.000)
        sole_rings = []
        for z, hw, xo, y0, y1, _, _ in stations:
            sole_rings.append([
                (xo - hw * 0.88, y0, z),
                (xo - hw * 1.00, 0.5 * (y0 + y1), z),
                (xo - hw * 0.94, y1, z),
                (xo,             y1 + 0.001, z),
                (xo + hw * 0.94, y1, z),
                (xo + hw * 1.00, 0.5 * (y0 + y1), z),
                (xo + hw * 0.88, y0, z),
                (xo,             y0, z),
            ])
        loft_closed_tube(sole_rings, M_TEXT, UV_TEX_SOLE, cap_ends=True, smooth=True)

        # B) Plush warm-cream shearling fleece footbed sitting atop outsole
        bed_rings = []
        for z, hw, xo, _, y1, _, _ in stations[:-1]:
            bw = hw * 0.82
            bed_rings.append([
                (xo - bw, y1, z),
                (xo - bw * 0.7, y1 + 0.007, z),
                (xo, y1 + 0.005, z),
                (xo + bw * 0.7, y1 + 0.007, z),
                (xo + bw, y1, z),
                (xo, y1 - 0.001, z),
            ])
        loft_closed_tube(bed_rings, M_TEXT, UV_TEX_FLEECE, cap_ends=True, smooth=True)

        # C) Sculpted quilted twilight-blue wool felt vamp/toe upper (stations 3..6)
        vamp_rings = []
        for z, hw, xo, _, y1, uy, is_vamp in stations:
            if not is_vamp:
                continue
            vamp_rings.append([
                (xo - hw * 0.96, y1 - 0.001, z),
                (xo - hw * 0.95, y1 + (uy - y1) * 0.48, z),
                (xo - hw * 0.62, y1 + (uy - y1) * 0.90, z),
                (xo,             uy, z),
                (xo + hw * 0.62, y1 + (uy - y1) * 0.90, z),
                (xo + hw * 0.95, y1 + (uy - y1) * 0.48, z),
                (xo + hw * 0.96, y1 - 0.001, z),
                (xo,             y1 + 0.003, z),
            ])
        # Close smoothly to a sleek rounded toe cap at z = +0.120
        vamp_rings.append([
            (-0.005 * mirror_x - 0.012, 0.012, 0.120),
            (-0.005 * mirror_x - 0.011, 0.016, 0.120),
            (-0.005 * mirror_x - 0.006, 0.020, 0.120),
            (-0.005 * mirror_x,         0.021, 0.120),
            (-0.005 * mirror_x + 0.006, 0.020, 0.120),
            (-0.005 * mirror_x + 0.011, 0.016, 0.120),
            (-0.005 * mirror_x + 0.012, 0.012, 0.120),
            (-0.005 * mirror_x,         0.012, 0.120),
        ])
        loft_closed_tube(vamp_rings, M_TEXT, UV_TEX_FELT, cap_ends=True, smooth=True)

        # D) Sculpted twilight-blue felt low heel-cup wrap around back & sides (stations 0..3)
        for side in (-1.0, 1.0):
            side_rings = []
            for z, hw, xo, _, y1, uy, _ in stations[:4]:
                h_wall = min(0.036, uy - y1)
                x_out = xo + side * hw * 0.96
                x_in = xo + side * hw * 0.78
                side_rings.append([
                    (x_out, y1, z),
                    (x_out, y1 + h_wall, z),
                    (x_in,  y1 + h_wall, z),
                    (x_in,  y1, z),
                ])
            loft_closed_tube(side_rings, M_TEXT, UV_TEX_FELT, cap_ends=True, smooth=True)
        # Back heel curve wall + plush rolled cream fleece cuff collar around opening!
        add_box(bm, (0.056, 0.028, 0.016), M_TEXT, UV_TEX_FELT,
                xf @ gmat_trs(0.0, 0.028, -0.106), bevel=0.006, bevel_segs=2, smooth=True)
        # Rolled warm-cream shearling fleece collar rim across vamp entry arch (z = -0.004)
        collar_pts = []
        for ci in range(9):
            t = ci / 8.0
            ang = math.pi * t  # 0 (right) -> pi (left) over arch
            cx = 0.002 * mirror_x + 0.042 * math.cos(ang)
            cy = 0.016 + 0.054 * math.sin(ang)
            collar_pts.append((cx, cy, -0.006))
        # Build plump cylindrical fleece roll along the arch
        c_rings = []
        for idx_c, (cx, cy, cz) in enumerate(collar_pts):
            rr = 0.0095
            ring = []
            for si in range(8):
                th = (si / 8.0) * math.tau
                ring.append((cx + rr * 0.65 * math.cos(th), cy + rr * math.cos(th), cz + rr * math.sin(th)))
            c_rings.append(ring)
        loft_closed_tube(c_rings, M_TEXT, UV_TEX_FLEECE, cap_ends=True, smooth=True)

        # E) Signature burnt-amber woven heel pull-tab!
        add_box(bm, (0.014, 0.024, 0.006), M_TEXT, UV_TEX_TAB,
                xf @ gmat_trs(0.0, 0.042, -0.114, -0.22, 0.0, 0.0), bevel=0.0015, bevel_segs=1)

    add_slipper(-0.244, +0.014, +6.0, +1.0)  # Left slipper
    add_slipper(-0.116, +0.018, -5.0, -1.0)  # Right slipper

    return finalize_prop_object("Caddy_CameraCaseAndSlippers", bm, mats, split_angle_deg=44.0, enforce_y0=True)


def build_prop_6_shelf_ceramics_and_coupons(mats):
    """
    ShelfTop_CeramicCouponsAndVase — Resting flush y_min = 0.000 on top of desk-left bookcase
    at (shelf_cx, ftop + 1.90, in_z0 + 0.19).
    Fits cleanly within 0.80 m W x 0.35 m D bookcase top crown:
      - Hand-fired sintered basalt/terracotta ceramic bud vase (h=0.205 m) + test cup (h=0.094 m)
      - 4 progressive glaze-color test tiles (V-01..V-04) leaning cleanly at 14 deg on a sculpted oiled walnut rail!
    """
    bm = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. HAND-FIRED SINTERED CERAMIC BUD VASE (dx=-0.225, dz=+0.008, h=0.205 m)
    # -----------------------------------------------------------------------
    vase_prof = [
        (0.000, 0.000),
        (0.032, 0.000),   # trimmed foot ring
        (0.035, 0.008),   # foot chamfer
        (0.054, 0.048),   # generous rounded shoulder belly
        (0.057, 0.084),   # max belly
        (0.048, 0.118),   # graceful waist taper
        (0.030, 0.148),   # slender neck
        (0.026, 0.178),   # upper neck
        (0.033, 0.200),   # soft artisan flared lip
        (0.031, 0.205),   # rolled rim crest
        (0.027, 0.202),   # inner rim
        (0.022, 0.175),   # hollow dark interior throat
        (0.018, 0.132),   # interior taper
        (0.000, 0.128),   # interior shadow plug
    ]
    add_lathe_y(bm, vase_prof, 24, M_CERAM, UV_CER_FULL,
                gmat_trs(-0.225, 0.0, +0.008), cap_bottom=False, cap_top=False, smooth=True, uv_by_height=True)

    # -----------------------------------------------------------------------
    # 2. HAND-FIRED SINTERED CERAMIC TEST CUP (dx=-0.102, dz=+0.046, h=0.094 m)
    # -----------------------------------------------------------------------
    cup_prof = [
        (0.000, 0.000),
        (0.027, 0.000),   # unglazed foot ring
        (0.029, 0.008),   # foot bevel
        (0.038, 0.026),   # rounded belly
        (0.039, 0.054),   # slight tactile studio waist
        (0.037, 0.078),   # upper wall
        (0.039, 0.091),   # subtle drinking lip flare
        (0.0365, 0.094),  # rim top
        (0.0335, 0.091),  # inner wall
        (0.032, 0.040),   # hollow cup interior
        (0.024, 0.016),   # inner cup floor curve
        (0.000, 0.014),   # inner cup bottom
    ]
    add_lathe_y(bm, cup_prof, 22, M_CERAM, UV_CER_FULL,
                gmat_trs(-0.102, 0.0, +0.046, 0.0, 1.1, 0.0), cap_bottom=False, cap_top=False, smooth=True, uv_by_height=True)

    # -----------------------------------------------------------------------
    # 3. SCULPTED OILED WALNUT DISPLAY RAIL + 4 PROGRESSIVE GLAZE TEST TILES
    #    Centered at dx = +0.132, dz = +0.014, total width = 0.376 m (x in [-0.056, +0.320])
    # -----------------------------------------------------------------------
    rail_xf = gmat_trs(+0.132, 0.0, +0.014)
    # Main beveled walnut plinth rail (y = 0.000 .. 0.024)
    add_box(bm, (0.376, 0.024, 0.088), M_CERAM, UV_WOOD_WALNUT,
            rail_xf @ gmat_trs(0.0, 0.012, 0.0), bevel=0.003, bevel_segs=1)
    # Raised rear walnut backrest rail lip (supports leaning tiles at -Z)
    add_box(bm, (0.372, 0.018, 0.018), M_CERAM, UV_WOOD_WALNUT,
            rail_xf @ gmat_trs(0.0, 0.031, -0.033), bevel=0.0025, bevel_segs=1)
    # Front walnut retainer stop strip (cradles bottom toe of tiles at +Z)
    add_box(bm, (0.372, 0.008, 0.014), M_CERAM, UV_WOOD_WALNUT,
            rail_xf @ gmat_trs(0.0, 0.026, +0.030), bevel=0.002, bevel_segs=1)

    # 4 Progressive Glaze-Color Test Coupons (V-01 -> V-04) leaning backward at 14 deg!
    tile_w, tile_h, tile_t = 0.068, 0.102, 0.010
    lean_rad = math.radians(-14.0)  # Godot rot_x < 0 tilts +Y BACKWARD toward -Z (wait: check!)
    # Check rot_x(a) on (0, 1, 0): y' = cos(a), z' = sin(a)!
    # So for +Y top of tile to lean BACKWARD toward -Z, we want z' < 0 -> sin(a) < 0 -> a = -14 deg!
    # Wait: verify! In Godot RHS (+X right, +Y up, +Z toward viewer):
    # Right-hand thumb along +X: fingers curl from +Y toward +Z!
    # So positive rot_x tilts +Y toward +Z (forward); NEGATIVE rot_x tilts +Y toward -Z (backward)! EXACT!

    tile_xs = [-0.132, -0.044, +0.044, +0.132]
    for ci, tx in enumerate(tile_xs):
        uv_tile = UV_CER_COUPONS[ci]
        t_xf = rail_xf @ gmat_trs(tx, 0.023, +0.014, lean_rad, 0.0, 0.0)
        # Beveled ceramic test coupon body (pivot at bottom center y=0 -> extends up to y=tile_h)
        add_box(bm, (tile_w, tile_h, tile_t), M_CERAM, UV_CER_MATTE,
                t_xf @ gmat_trs(0.0, tile_h * 0.5, 0.0), bevel=0.0018, bevel_segs=1)
        # Crisp front glazed & stamped coupon face (+Z) mapped exact to progressive glaze V-01..V-04!
        hw = tile_w * 0.5 - 0.002
        zf = tile_t * 0.5 + 0.0005
        add_quad_godot(
            bm,
            (-hw, 0.002, zf), (+hw, 0.002, zf),
            (+hw, tile_h - 0.002, zf), (-hw, tile_h - 0.002, zf),
            M_CERAM, uv_tile, t_xf
        )
        # Authentic ceramicist's horizontal glaze-flow catch rib near bottom of coupon!
        add_box(bm, (tile_w - 0.008, 0.0055, 0.005), M_CERAM,
                (uv_tile[0] + 0.01, uv_tile[1] + 0.04, uv_tile[2] - 0.01, uv_tile[1] + 0.18),
                t_xf @ gmat_trs(0.0, 0.018, tile_t * 0.5 + 0.002), bevel=0.0012, bevel_segs=1)

    return finalize_prop_object("ShelfTop_CeramicCouponsAndVase", bm, mats, split_angle_deg=44.0, enforce_y0=True)


# ===========================================================================
# MAIN BUILD, AUDIT & GLB EXPORT
# ===========================================================================
def build_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("[H3_B3_MEI] Generating 2K procedural astrophotography, phase diagram & PBR atlases...")
    p_astro = generate_astro_gallery_2k()
    p_phase = generate_phase_chart_2k()
    p_hw_b, p_hw_orm, p_hw_nrm = generate_camera_hardware_atlas()
    p_op_b, p_op_orm = generate_optics_and_glass_atlas()
    p_cw_b, p_cw_orm, p_cw_nrm = generate_ceramics_and_wood_atlas()
    p_tx_b, p_tx_orm, p_tx_nrm = generate_textiles_and_wool_atlas()

    # Build EXACTLY 6 PBR Materials (budget <= 6!)
    # Museum archival matte finish on wall prints & phase chart -> ZERO overhead ceiling-light glare!
    mat_astro = make_pbr_mat("Mat_Mei_AstroGallery2K", p_astro, roughness=0.80, metallic=0.0, coat_weight=0.0)
    mat_phase = make_pbr_mat("Mat_Mei_PhaseChart2K", p_phase, roughness=0.78, metallic=0.0, coat_weight=0.0)
    mat_hard  = make_pbr_mat("Mat_Mei_CameraHardware", p_hw_b, orm_path=p_hw_orm, nrm_path=p_hw_nrm, nrm_strength=0.80)
    mat_optic = make_pbr_mat("Mat_Mei_CoatedOpticsAndGlass", p_op_b, orm_path=p_op_orm, coat_weight=1.0, coat_roughness=0.025)
    mat_ceram = make_pbr_mat("Mat_Mei_CeramicsAndWood", p_cw_b, orm_path=p_cw_orm, nrm_path=p_cw_nrm, nrm_strength=0.85)
    mat_text  = make_pbr_mat("Mat_Mei_TextilesAndWool", p_tx_b, orm_path=p_tx_orm, nrm_path=p_tx_nrm, nrm_strength=1.05)

    all_mats = [mat_astro, mat_phase, mat_hard, mat_optic, mat_ceram, mat_text]

    print("[H3_B3_MEI] Sculpting 6 museum-grade hero props...")
    objs = [
        build_prop_1_south_gallery(all_mats),
        build_prop_2_north_phase_chart(all_mats),
        build_prop_3_astro_camera_rig(all_mats),
        build_prop_4_basalt_glass_marbles(all_mats),
        build_prop_5_caddy_case_and_slippers(all_mats),
        build_prop_6_shelf_ceramics_and_coupons(all_mats),
    ]

    # Prune unused material slots per mesh so each mesh only binds materials it actually references
    bpy.context.view_layer.update()
    total_tris = 0
    used_mats = set()

    print("=" * 78)
    print("H3 B3 LIN MEI-HUA HERO PROP PACK — GEOMETRY & BUDGET AUDIT")
    print("=" * 78)
    for obj in objs:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.material_slot_remove_unused()

        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        total_tris += n_tris
        m_names = [m.name for m in mesh.materials if m is not None]
        used_mats.update(m_names)

        # Compute Godot-space bounds: Blender (bx, by, bz) -> Godot (bx, bz, -by)
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.z for v in mesh.vertices]   # Godot Y
        zs = [-v.co.y for v in mesh.vertices]  # Godot Z
        print(
            f"  {obj.name:<34s} | {n_tris:5d} tris | mats={len(m_names)} | "
            f"X:[{min(xs):+.3f},{max(xs):+.3f}] Y:[{min(ys):+.4f},{max(ys):+.3f}] Z:[{min(zs):+.3f},{max(zs):+.3f}]"
        )

    print("-" * 78)
    print(f"  TOTAL TRIS     : {total_tris:,} / 12,000 budget ({'PASS' if total_tris <= 12000 else 'EXCEEDED!'})")
    print(f"  TOTAL MATERIALS: {len(used_mats)} / 6 budget ({'PASS' if len(used_mats) <= 6 else 'EXCEEDED!'})")
    print("=" * 78)

    if total_tris > 12000:
        raise RuntimeError(f"Triangle budget exceeded: {total_tris} > 12000")
    if len(used_mats) > 6:
        raise RuntimeError(f"Material budget exceeded: {len(used_mats)} > 6")

    # Export clean standalone GLB
    bpy.ops.object.select_all(action="SELECT")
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
    mb = os.path.getsize(OUT_GLB) / (1024.0 * 1024.0)
    print(f"[H3_B3_MEI] Exported GLB -> {OUT_GLB} ({mb:.2f} MB)")


if __name__ == "__main__":
    build_all()
