#!/usr/bin/env python3
"""
H3 B1 — Dr. Elena Reyes (Aerospace Human Factors & Behavioral Scientist)
AAA Pure-Gemini-Neon Bedroom Hero Prop Pack Builder (Blender 5.3.1 -> GLB)

Generates 6 bespoke, museum-grade hero props with 2K PIL crisp vector/graphic
artwork and procedural PBR ORM/Normal maps packed cleanly into:
    game/assets/props/berths/berth_h3_b1_elena_props.glb

Strictly adheres to budgets:
    - <= 12,000 triangles total across all 6 props
    - <= 6 PBR materials packed in the GLB
    - Zero extra lights, zero external image dependencies, zero AI image gen
    - Exact y_min = 0.0000 for all 4 resting props; back z = -0.020, front +Z
      for both wall-mounted art pieces.

Run via:
    blender --background --python tools/blender/berths/build_berth_h3_b1_elena.py
"""

from __future__ import annotations

import math
import os
import sys
import tempfile

# Make user Python 3.13 site-packages (Pillow) available inside Blender 5.3.1
_USER_SITE = os.path.expanduser(r"~\AppData\Roaming\Python\Python313\site-packages")
if os.path.isdir(_USER_SITE) and _USER_SITE not in sys.path:
    sys.path.append(_USER_SITE)

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_GLB = os.path.join(
    REPO_ROOT, "game", "assets", "props", "berths", "berth_h3_b1_elena_props.glb"
)
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)

TEX_TMP_DIR = os.environ.get(
    "ELENA_TEX_TMP_DIR",
    os.path.join(tempfile.gettempdir(), "watney_berth_h3_b1_elena_tex"),
)
os.makedirs(TEX_TMP_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE CONVERSION
#   Godot  (gx, gy, gz): +X right, +Y up, +Z front (toward viewer)
#   Blender(bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gmat(
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    pitch_deg: float = 0.0,
    roll_deg: float = 0.0,
) -> Matrix:
    """Transform matrix in Blender space corresponding to Godot YXZ Euler + translation."""
    rx = math.radians(pitch_deg)
    ry = math.radians(-roll_deg)
    rz = math.radians(yaw_deg)
    rot = Euler((rx, ry, rz), "YXZ").to_matrix().to_4x4()
    return Matrix.Translation(gvec(*pos)) @ rot


def pil_uv(
    x0: float, y0: float, x1: float, y1: float, w: float, h: float, pad: float = 1.5
) -> tuple[float, float, float, float]:
    """Map PIL top-down pixel rect (x0,y0,x1,y1) -> Blender UV (u0, v_bot, u1, v_top)."""
    u0 = (x0 + pad) / w
    u1 = (x1 - pad) / w
    v_top = 1.0 - (y0 + pad) / h
    v_bot = 1.0 - (y1 - pad) / h
    return (u0, v_bot, u1, v_top)


# ---------------------------------------------------------------------------
# FONT LOADER (Crisp Windows Typography with Graceful Fallback)
# ---------------------------------------------------------------------------
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def load_font(names: list[str], size: int):
    key = (names[0], size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    font_dirs = [r"C:\Windows\Fonts", "/usr/share/fonts/truetype"]
    for nm in names:
        for fd in font_dirs:
            p = os.path.join(fd, nm)
            if os.path.exists(p):
                try:
                    f = ImageFont.truetype(p, size)
                    _FONT_CACHE[key] = f
                    return f
                except Exception:
                    pass
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def font_sans_bold(sz: int):
    return load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], sz)


def font_sans(sz: int):
    return load_font(["segoeui.ttf", "bahnschrift.ttf", "arial.ttf"], sz)


def font_serif_bold(sz: int):
    return load_font(["georgiab.ttf", "cambriab.ttf", "arialbd.ttf"], sz)


def font_serif(sz: int):
    return load_font(["georgia.ttf", "cambria.ttc", "arial.ttf"], sz)


def font_hand(sz: int):
    return load_font(["segoeprb.ttf", "segoepr.ttf", "Inkfree.ttf", "segoeuii.ttf"], sz)


def font_mono(sz: int):
    return load_font(["consolab.ttf", "consola.ttf", "arial.ttf"], sz)


def draw_centered_text(
    draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5 - bbox[0], cy - th * 0.5 - bbox[1]), text, font=font, fill=fill)


# ---------------------------------------------------------------------------
# PROCEDURAL HEIGHT -> NORMAL & NOISE HELPERS (NUMPY)
# ---------------------------------------------------------------------------
def tile_noise(h: int, w: int, fy: int, fx: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((fy, fx), dtype=np.float32)
    ys = np.linspace(0.0, fy, h, endpoint=False)
    xs = np.linspace(0.0, fx, w, endpoint=False)
    y0 = np.floor(ys).astype(np.int32) % fy
    x0 = np.floor(xs).astype(np.int32) % fx
    y1 = (y0 + 1) % fy
    x1 = (x0 + 1) % fx
    wy = (ys - np.floor(ys)).astype(np.float32)
    wx = (xs - np.floor(xs)).astype(np.float32)
    wy = wy * wy * (3.0 - 2.0 * wy)
    wx = wx * wx * (3.0 - 2.0 * wx)
    top = grid[y0][:, x0] * (1.0 - wx[None, :]) + grid[y0][:, x1] * wx[None, :]
    bot = grid[y1][:, x0] * (1.0 - wx[None, :]) + grid[y1][:, x1] * wx[None, :]
    return top * (1.0 - wy[:, None]) + bot * wy[:, None]


def fbm_noise(h: int, w: int, base_f: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for i in range(octaves):
        f = base_f * (2 ** i)
        acc += amp * tile_noise(h, w, min(f, h // 2), min(f, w // 2), seed + i * 37)
        norm += amp
        amp *= 0.5
    return acc / max(norm, 1e-6)


def height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert [0..1] heightfield (H, W) -> OpenGL tangent-space RGB normal [0..255] uint8."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    # OpenGL tangent space (+Y up in UV -> -dy in top-down image)
    nx = -gx
    ny = gy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def load_packed_image(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.load(path, check_existing=False)
    img.name = name
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


# ---------------------------------------------------------------------------
# 2K ATLAS 1: WALL ART (8 POLAROIDS + LEADERBOARD + CIRCADIAN POSTER + CORK + SPINES)
# ---------------------------------------------------------------------------
def _draw_polaroid_frame(
    img: Image.Image,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    caption: str,
    photo_fn,
) -> None:
    draw = ImageDraw.Draw(img)
    w = x1 - x0
    h = y1 - y0
    # Warm off-white instant film paper border
    draw.rectangle([x0, y0, x1, y1], fill=(244, 240, 232))
    draw.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=(218, 210, 198), width=3)

    # Photo aperture (narrow top/sides, wider polaroid chin at bottom)
    mx = int(w * 0.068)
    mt = int(h * 0.062)
    mb = int(h * 0.205)
    px0, py0, px1, py1 = x0 + mx, y0 + mt, x1 - mx, y1 - mb

    sub = Image.new("RGB", (px1 - px0, py1 - py0), (35, 32, 34))
    photo_fn(sub, px1 - px0, py1 - py0)
    # Subtle warm vintage instant-film vignette & contrast tint
    arr = np.asarray(sub, dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0 : arr.shape[0], 0 : arr.shape[1]]
    ny = (yy / max(1, arr.shape[0] - 1)) * 2.0 - 1.0
    nx = (xx / max(1, arr.shape[1] - 1)) * 2.0 - 1.0
    vig = np.clip(1.0 - 0.20 * (nx * nx + ny * ny), 0.72, 1.0)
    arr = np.clip(arr * vig[:, :, None] * np.array([1.03, 1.00, 0.96])[None, None, :] + 0.015, 0.0, 1.0)
    sub = Image.fromarray((arr * 255.0).astype(np.uint8), "RGB")
    img.paste(sub, (px0, py0))

    # Thin inner aperture edge shadow
    draw.rectangle([px0, py0, px1, py1], outline=(165, 155, 145), width=2)
    # Handwritten marker caption on polaroid chin (centered cleanly in chin band)
    f_cap = font_hand(max(18, int(w * 0.062)))
    draw_centered_text(draw, (x0 + x1) * 0.5, py1 + (y1 - py1) * 0.50, caption, f_cap, (52, 46, 48))


def _paint_photo_dinner(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    # Warm Hab 2 mess wall gradient
    for y in range(h):
        t = y / max(1, h - 1)
        c = (
            int(58 + 52 * (1.0 - abs(t - 0.4))),
            int(44 + 34 * (1.0 - abs(t - 0.4))),
            int(40 + 22 * (1.0 - abs(t - 0.4))),
        )
        d.line([(0, y), (w, y)], fill=c)
    # Warm glowing overhead pendant cone
    for r in range(int(w * 0.52), 4, -8):
        a = 1.0 - r / (w * 0.52)
        col = (min(255, int(115 + 130 * a)), min(255, int(82 + 120 * a)), min(255, int(56 + 80 * a)))
        d.ellipse([w * 0.5 - r, -r * 0.45, w * 0.5 + r, r * 0.75], fill=col)
    d.line([(w * 0.5, 0), (w * 0.5, int(h * 0.14))], fill=(42, 38, 36), width=4)
    d.pieslice([w * 0.37, h * 0.08, w * 0.63, h * 0.28], 180, 360, fill=(62, 54, 48))
    d.ellipse([w * 0.41, h * 0.16, w * 0.59, h * 0.22], fill=(255, 232, 175))
    # Smiling crew silhouettes around table (warm candid group!)
    people = [
        (0.18, 0.49, (182, 98, 82), (218, 168, 134)),
        (0.39, 0.45, (64, 118, 114), (176, 122, 92)),
        (0.62, 0.46, (196, 146, 72), (228, 184, 152)),
        (0.83, 0.50, (82, 98, 136), (144, 96, 72)),
    ]
    for px, py, shirt, skin in people:
        cx, cy = int(w * px), int(h * py)
        d.ellipse([cx - w * 0.11, cy + h * 0.05, cx + w * 0.11, cy + h * 0.34], fill=shirt)
        d.ellipse([cx - w * 0.068, cy - h * 0.09, cx + w * 0.068, cy + h * 0.09], fill=skin)
        # Hair crown
        d.pieslice([cx - w * 0.072, cy - h * 0.105, cx + w * 0.072, cy + h * 0.04], 185, 355, fill=(46, 36, 34))
        # Warm smile arc
        d.arc([cx - w * 0.028, cy + h * 0.005, cx + w * 0.028, cy + h * 0.055], 15, 165, fill=(92, 48, 42), width=3)
    # Dining tabletop + bowls + glasses + warm steam curls
    d.polygon([(0, h * 0.69), (w, h * 0.69), (w, h), (0, h)], fill=(138, 92, 58))
    d.line([(0, h * 0.69), (w, h * 0.69)], fill=(176, 126, 84), width=5)
    for bx, col in [(0.24, (232, 224, 210)), (0.50, (196, 98, 72)), (0.76, (232, 224, 210))]:
        cx = int(w * bx)
        d.ellipse([cx - w * 0.09, h * 0.72, cx + w * 0.09, h * 0.84], fill=col, outline=(120, 96, 78), width=2)
        d.ellipse([cx - w * 0.068, h * 0.74, cx + w * 0.068, h * 0.81], fill=(184, 114, 54))
    # Center hydroponic salad dish
    d.ellipse([w * 0.38, h * 0.83, w * 0.62, h * 0.96], fill=(238, 232, 218), outline=(140, 124, 108), width=2)
    for gx, gy in [(0.45, 0.88), (0.52, 0.86), (0.56, 0.90), (0.48, 0.91)]:
        d.ellipse([w * gx - 14, h * gy - 9, w * gx + 14, h * gy + 9], fill=(86, 152, 82))


def _paint_photo_sunset(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    # Martian butterscotch -> dusty rose -> iconic cool slate-blue sunset halo!
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.62:
            k = t / 0.62
            r = int(162 * (1 - k) + 92 * k)
            g = int(102 * (1 - k) + 126 * k)
            b = int(78 * (1 - k) + 168 * k)
        else:
            r, g, b = 46, 26, 22
        d.line([(0, y), (w, y)], fill=(r, g, b))
    # Pale blue atmospheric Mie-scattering halo around small Martian sun
    sx, sy = int(w * 0.52), int(h * 0.56)
    for rad in range(int(w * 0.44), 6, -4):
        f = (1.0 - rad / (w * 0.44)) ** 1.7
        col = (
            min(255, int(98 + 148 * f)),
            min(255, int(138 + 110 * f)),
            min(255, int(182 + 72 * f)),
        )
        d.ellipse([sx - rad, sy - rad * 0.72, sx + rad, sy + rad * 0.72], fill=col)
    # Crisp tiny pale-white Martian sun disc
    sr = max(8, int(w * 0.042))
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(246, 250, 255))
    # Layered Arcadia Planitia ridges & silhouetted dunes
    pts1 = [(0, h * 0.62), (w * 0.24, h * 0.57), (w * 0.46, h * 0.61), (w * 0.72, h * 0.55), (w, h * 0.60), (w, h), (0, h)]
    d.polygon(pts1, fill=(72, 42, 34))
    pts2 = [(0, h * 0.72), (w * 0.30, h * 0.66), (w * 0.64, h * 0.73), (w * 0.88, h * 0.68), (w, h * 0.71), (w, h), (0, h)]
    d.polygon(pts2, fill=(44, 24, 20))
    # Distant Hab dome silhouette + warm tiny lit porthole on left horizon
    d.pieslice([w * 0.14, h * 0.59, w * 0.28, h * 0.71], 180, 360, fill=(36, 20, 18))
    d.rectangle([w * 0.19, h * 0.635, w * 0.22, h * 0.652], fill=(255, 204, 118))


def _paint_photo_starship(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    # Dusty salmon-amber Martian daytime sky
    for y in range(int(h * 0.68)):
        t = y / max(1, int(h * 0.68))
        d.line([(0, y), (w, y)], fill=(int(176 + 44 * t), int(124 + 34 * t), int(98 + 22 * t)))
    # Martian regolith plain
    for y in range(int(h * 0.68), h):
        t = (y - h * 0.68) / max(1, h * 0.32)
        d.line([(0, y), (w, y)], fill=(int(156 - 38 * t), int(86 - 24 * t), int(56 - 16 * t)))
    # Swirling sunlit dust plume around landing pad
    for cx, cy, rx, ry, col in [
        (0.50, 0.71, 0.34, 0.12, (214, 152, 112)),
        (0.32, 0.74, 0.22, 0.08, (226, 168, 128)),
        (0.68, 0.73, 0.24, 0.09, (222, 162, 122)),
    ]:
        d.ellipse([w * (cx - rx), h * (cy - ry), w * (cx + rx), h * (cy + ry)], fill=col)
    # Stainless-steel Starship fuselage + nosecone + flaps + sunlit highlight
    sx = w * 0.50
    bw = w * 0.095
    top_y = h * 0.12
    bot_y = h * 0.70
    # Aft & forward flaps
    d.polygon([(sx - bw, h * 0.54), (sx - bw * 1.9, h * 0.67), (sx - bw, h * 0.69)], fill=(62, 66, 74))
    d.polygon([(sx + bw, h * 0.54), (sx + bw * 1.9, h * 0.67), (sx + bw, h * 0.69)], fill=(48, 52, 60))
    d.polygon([(sx - bw * 0.7, h * 0.22), (sx - bw * 1.45, h * 0.30), (sx - bw * 0.9, h * 0.31)], fill=(62, 66, 74))
    d.polygon([(sx + bw * 0.7, h * 0.22), (sx + bw * 1.45, h * 0.30), (sx + bw * 0.9, h * 0.31)], fill=(48, 52, 60))
    # Main cylinder body + ogive nose
    d.rectangle([sx - bw, h * 0.28, sx + bw, bot_y], fill=(196, 202, 210))
    d.pieslice([sx - bw, top_y, sx + bw, h * 0.44], 180, 360, fill=(208, 214, 222))
    # Specular metallic sun streak + dark heatshield side
    d.rectangle([sx - bw * 0.68, h * 0.24, sx - bw * 0.24, bot_y], fill=(244, 246, 250))
    d.rectangle([sx + bw * 0.36, h * 0.26, sx + bw, bot_y], fill=(92, 96, 106))
    # Bright engine flare & pad rim
    d.ellipse([sx - bw * 0.85, bot_y - 6, sx + bw * 0.85, bot_y + 18], fill=(255, 228, 174))
    # Foreground solar panel edge
    d.polygon([(0, h * 0.86), (w * 0.28, h * 0.81), (w * 0.34, h), (0, h)], fill=(42, 58, 86))


def _paint_photo_mugs(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    # Warm walnut tabletop stripes
    d.rectangle([0, 0, w, h], fill=(122, 84, 56))
    for i in range(0, h, 26):
        d.line([(0, i), (w, i)], fill=(104, 68, 44), width=3)
    # Cream waffle cloth napkin diagonally across bottom-left
    d.polygon([(0, h * 0.48), (w * 0.44, h * 0.94), (0, h)], fill=(232, 224, 208))
    # 4 overhead crew coffee/tea mugs
    mugs = [
        (0.28, 0.30, (236, 228, 214), (112, 58, 28), 0),
        (0.70, 0.29, (194, 102, 82), (76, 44, 26), 1),
        (0.32, 0.70, (66, 128, 124), (146, 86, 36), 2),
        (0.72, 0.69, (214, 172, 92), (92, 50, 26), 3),
    ]
    r = int(min(w, h) * 0.165)
    for mx, my, body, liq, ang in mugs:
        cx, cy = int(w * mx), int(h * my)
        # Soft drop shadow
        d.ellipse([cx - r + 7, cy - r + 9, cx + r + 7, cy + r + 9], fill=(82, 54, 36))
        # Handle protrusion
        hx = int(cx + math.cos(ang * 1.4 + 0.4) * (r * 1.15))
        hy = int(cy + math.sin(ang * 1.4 + 0.4) * (r * 1.15))
        d.line([(cx, cy), (hx, hy)], fill=body, width=int(r * 0.32))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=body, outline=(182, 168, 152), width=3)
        ir = int(r * 0.78)
        d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=liq)
        # Latte/tea foam crescent highlight
        d.arc([cx - ir + 6, cy - ir + 6, cx + ir - 6, cy + ir - 6], 200, 320, fill=(228, 198, 154), width=4)


def _paint_photo_gamenight(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    d.rectangle([0, 0, w, h], fill=(116, 82, 56))
    # Colorful Catan/Euro hex cluster in center
    hex_cols = [
        (0.50, 0.50, (196, 104, 72)),
        (0.34, 0.40, (218, 174, 96)),
        (0.66, 0.40, (74, 134, 128)),
        (0.34, 0.62, (98, 146, 94)),
        (0.66, 0.62, (166, 124, 98)),
        (0.50, 0.28, (132, 156, 172)),
        (0.50, 0.72, (206, 132, 92)),
    ]
    hr = min(w, h) * 0.135
    for hx, hy, col in hex_cols:
        cx, cy = w * hx, h * hy
        pts = [
            (cx + hr * math.cos(math.radians(60 * k + 30)), cy + hr * math.sin(math.radians(60 * k + 30)))
            for k in range(6)
        ]
        d.polygon(pts, fill=col, outline=(242, 232, 214))
        d.ellipse([cx - hr * 0.26, cy - hr * 0.26, cx + hr * 0.26, cy + hr * 0.26], fill=(244, 236, 220))
    # Player cards & dice in corners
    for cx, cy, col in [(0.14, 0.22, (238, 230, 216)), (0.84, 0.78, (206, 108, 86))]:
        d.rectangle([w * cx - 22, h * cy - 30, w * cx + 22, h * cy + 30], fill=col, outline=(72, 56, 48), width=3)
    d.rectangle([w * 0.80, h * 0.18, w * 0.89, h * 0.27], fill=(240, 224, 190), outline=(72, 52, 38), width=2)
    d.ellipse([w * 0.835, h * 0.215, w * 0.855, h * 0.235], fill=(42, 34, 30))


def _paint_photo_hydro(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    d.rectangle([0, 0, w, h], fill=(54, 48, 66))
    # Warm pinkish-white full-spectrum LED grow light bars
    for row_y in [0.16, 0.54]:
        by = int(h * row_y)
        d.rectangle([w * 0.08, by, w * 0.92, by + 16], fill=(255, 224, 240))
        d.rectangle([w * 0.06, by + int(h * 0.19), w * 0.94, by + int(h * 0.27)], fill=(214, 216, 220))
        # Lush emerald lettuce rosettes
        for ix in range(5):
            lx = int(w * (0.16 + ix * 0.17))
            ly = by + int(h * 0.15)
            d.ellipse([lx - 26, ly - 16, lx + 26, ly + 18], fill=(64, 158, 76))
            d.ellipse([lx - 18, ly - 22, lx + 18, ly + 10], fill=(104, 194, 96))
            d.ellipse([lx - 9, ly - 14, lx + 9, ly + 4], fill=(148, 224, 124))


def _paint_photo_eva(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    for y in range(int(h * 0.54)):
        t = y / max(1, int(h * 0.54))
        d.line([(0, y), (w, y)], fill=(int(184 + 34 * t), int(124 + 28 * t), int(98 + 20 * t)))
    d.polygon([(0, h * 0.54), (w * 0.35, h * 0.46), (w * 0.78, h * 0.52), (w, h * 0.48), (w, h), (0, h)], fill=(154, 86, 56))
    d.polygon([(0, h * 0.66), (w * 0.55, h * 0.62), (w, h * 0.70), (w, h), (0, h)], fill=(122, 64, 42))
    # Two white EVA astronauts with coral stripes & golden helmet visors
    for ax, ay, sc in [(0.38, 0.64, 1.0), (0.64, 0.58, 0.82)]:
        cx, cy = int(w * ax), int(h * ay)
        r = int(20 * sc)
        # Backpack + torso + legs
        d.rectangle([cx - int(22 * sc), cy - int(24 * sc), cx + int(22 * sc), cy + int(24 * sc)], fill=(236, 232, 226))
        d.rectangle([cx - int(22 * sc), cy - int(2 * sc), cx + int(22 * sc), cy + int(7 * sc)], fill=(208, 92, 62))
        d.rectangle([cx - int(15 * sc), cy + int(24 * sc), cx - int(3 * sc), cy + int(62 * sc)], fill=(224, 220, 214))
        d.rectangle([cx + int(3 * sc), cy + int(24 * sc), cx + int(15 * sc), cy + int(62 * sc)], fill=(224, 220, 214))
        # Helmet + gold visor
        d.ellipse([cx - r, cy - int(48 * sc), cx + r, cy - int(48 * sc) + 2 * r], fill=(244, 242, 238))
        d.ellipse([cx - int(r * 0.72), cy - int(44 * sc), cx + int(r * 0.72), cy - int(44 * sc) + int(1.3 * r)], fill=(214, 162, 66))


def _paint_photo_dusk(sub: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(sub)
    for y in range(int(h * 0.62)):
        t = y / max(1, int(h * 0.62))
        d.line([(0, y), (w, y)], fill=(int(28 + 68 * t), int(34 + 44 * t), int(64 + 38 * t)))
    # Crisp stars & tiny Phobos
    for sx, sy in [(0.16, 0.14), (0.32, 0.22), (0.58, 0.12), (0.76, 0.20), (0.86, 0.11), (0.44, 0.09)]:
        d.ellipse([w * sx - 2, h * sy - 2, w * sx + 2, h * sy + 2], fill=(240, 244, 255))
    d.ellipse([w * 0.72, h * 0.26, w * 0.76, h * 0.30], fill=(224, 206, 186))
    d.rectangle([0, int(h * 0.62), w, h], fill=(56, 36, 32))
    # Three Hab domes H1, H2, H3 with warm glowing amber interior windows!
    for hx in [0.22, 0.50, 0.78]:
        cx = int(w * hx)
        d.pieslice([cx - w * 0.14, h * 0.50, cx + w * 0.14, h * 0.76], 180, 360, fill=(108, 82, 72))
        d.rectangle([cx - w * 0.07, h * 0.58, cx + w * 0.07, h * 0.625], fill=(255, 208, 128))
        # Warm window spill onto ground
        d.ellipse([cx - w * 0.10, h * 0.63, cx + w * 0.10, h * 0.71], fill=(104, 72, 52))


def _paint_leaderboard_card(img: Image.Image, x0: int, y0: int, x1: int, y1: int) -> None:
    d = ImageDraw.Draw(img)
    w, h = x1 - x0, y1 - y0
    # Warm archival ruled cream tally card
    d.rectangle([x0, y0, x1, y1], fill=(246, 239, 224))
    d.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(196, 112, 92), width=4)
    # Dusty coral header banner
    d.rectangle([x0 + 14, y0 + 16, x1 - 14, y0 + 104], fill=(186, 94, 78))
    draw_centered_text(d, (x0 + x1) * 0.5, y0 + 44, "ARCADIA GAME NIGHT", font_sans_bold(30), (250, 244, 234))
    draw_centered_text(d, (x0 + x1) * 0.5, y0 + 80, "LEADERBOARD · SOL 1-90", font_sans(21), (246, 226, 212))

    # Column labels
    y_hdr = y0 + 122
    f_col = font_sans_bold(20)
    d.text((x0 + 26, y_hdr), "CREW", font=f_col, fill=(92, 68, 62))
    d.text((x0 + 178, y_hdr), "WINS", font=f_col, fill=(92, 68, 62))
    d.text((x0 + 314, y_hdr), "PTS", font=f_col, fill=(92, 68, 62))
    d.line([(x0 + 22, y_hdr + 28), (x1 - 22, y_hdr + 28)], fill=(186, 168, 152), width=3)

    rows = [
        ("ELENA", 6, "142", (184, 78, 62)),
        ("OLLIE", 5, "138", (54, 108, 108)),
        ("MATEO", 5, "129", (58, 52, 54)),
        ("TESSA", 4, "116", (58, 52, 54)),
        ("KWAME", 3, "104", (58, 52, 54)),
        ("MEI-HUA", 2, "88", (58, 52, 54)),
    ]
    f_row = font_hand(25)
    for idx, (nm, wins, pts, ink) in enumerate(rows):
        ry = y0 + 162 + idx * 45
        d.line([(x0 + 22, ry + 36), (x1 - 22, ry + 36)], fill=(224, 214, 198), width=2)
        d.text((x0 + 26, ry), nm, font=f_row, fill=ink)
        # Hand-drawn tally marks (grouped in 5s with slash!)
        tx = x0 + 176
        for t_i in range(wins):
            grp = t_i // 5
            in_g = t_i % 5
            bx = tx + grp * 54
            if in_g < 4:
                d.line([(bx + in_g * 10, ry + 5), (bx + in_g * 10 - 2, ry + 29)], fill=ink, width=4)
            else:
                d.line([(bx - 4, ry + 25), (bx + 36, ry + 8)], fill=(186, 86, 68), width=4)
        d.text((x0 + 314, ry), pts, font=f_row, fill=ink)

    # Bottom handwritten reminder note
    d.rectangle([x0 + 22, y1 - 54, x1 - 22, y1 - 14], fill=(234, 222, 202))
    draw_centered_text(d, (x0 + x1) * 0.5, y1 - 34, "NEXT: RED FRONTIER · FRI 19:30", font_hand(20), (88, 60, 52))


def _paint_circadian_poster(img: Image.Image, x0: int, y0: int, x1: int, y1: int) -> None:
    d = ImageDraw.Draw(img)
    w, h = x1 - x0, y1 - y0
    # Warm cream archival print background
    cream = (244, 236, 224)
    coral = (204, 104, 84)
    coral_soft = (232, 168, 144)
    gold = (224, 166, 78)
    teal = (46, 112, 118)
    teal_soft = (128, 178, 180)
    ink = (40, 38, 42)
    muted = (118, 108, 102)

    d.rectangle([x0, y0, x1, y1], fill=cream)
    # Clean modernist thin double border
    d.rectangle([x0 + 22, y0 + 22, x1 - 22, y1 - 22], outline=ink, width=4)
    d.rectangle([x0 + 32, y0 + 32, x1 - 32, y1 - 32], outline=coral, width=2)

    # Top Title Banner
    d.rectangle([x0 + 54, y0 + 56, x0 + 68, y0 + 136], fill=coral)
    d.text((x0 + 88, y0 + 52), "SOL CYCLE · MELATONIN & LUX CURVE", font=font_sans_bold(52), fill=ink)
    d.text(
        (x0 + 90, y0 + 114),
        "24.66-HOUR MARTIAN CIRCADIAN RHYTHM WHEEL  ·  ARCADIA HAB 3 HUMAN FACTORS",
        font=font_sans(23),
        fill=muted,
    )
    d.line([(x0 + 54, y0 + 154), (x1 - 54, y0 + 154)], fill=(208, 196, 182), width=3)

    # HERO POLAR CIRCADIAN WHEEL (Left/Center, generous margin above footer!)
    cx = x0 + int(w * 0.340)
    cy = y0 + int(h * 0.535)
    R_max = int(min(w, h) * 0.292)
    R_in = int(R_max * 0.31)

    # Subtle radial background disc + concentric rings
    d.ellipse([cx - R_max, cy - R_max, cx + R_max, cy + R_max], fill=(238, 228, 214), outline=(194, 180, 166), width=2)
    for frac in [0.45, 0.64, 0.82, 1.0]:
        rr = int(R_max * frac)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(206, 194, 178), width=2)

    # Helper: hour h_val in [0, 24.66] -> angle (12:00 NOON at TOP = -90 deg, 00:00 MIDNIGHT at BOTTOM = +90 deg!)
    SOL_H = 24.66

    def sol_angle(hr: float) -> float:
        # 12:00 at top (-pi/2), clockwise progression
        return math.radians(-90.0 + (hr - 12.0) / SOL_H * 360.0)

    # Highlight the "+39m 35s SOL DRIFT" wedge between 24.00h and 24.66h!
    a0_deg = math.degrees(sol_angle(24.0))
    a1_deg = math.degrees(sol_angle(24.66))
    d.pieslice([cx - R_max - 12, cy - R_max - 12, cx + R_max + 12, cy + R_max + 12], a0_deg, a1_deg, fill=(224, 134, 112))

    # Polar Lux curve polygon (peaking 07:30 - 17:30, warm coral-gold)
    lux_pts = []
    mel_pts = []
    steps = 180
    for i in range(steps):
        hr = (i / steps) * SOL_H
        ang = sol_angle(hr)
        # Lux bell centered at 12:30 (width ~5h)
        dl = ((hr - 12.5 + SOL_H * 0.5) % SOL_H) - SOL_H * 0.5
        lux_v = math.exp(-0.5 * (dl / 3.6) ** 2)
        rl = R_in + (R_max * 0.94 - R_in) * (0.08 + 0.92 * lux_v)
        lux_pts.append((cx + math.cos(ang) * rl, cy + math.sin(ang) * rl))

        # Melatonin bell centered at 02:00 (night peak!)
        dm = ((hr - 2.0 + SOL_H * 0.5) % SOL_H) - SOL_H * 0.5
        mel_v = math.exp(-0.5 * (dm / 3.2) ** 2)
        rm = R_in + (R_max * 0.90 - R_in) * (0.06 + 0.94 * mel_v)
        mel_pts.append((cx + math.cos(ang) * rm, cy + math.sin(ang) * rm))

    d.polygon(lux_pts, fill=coral_soft, outline=coral)
    d.polygon(mel_pts, fill=teal_soft, outline=teal)
    # Crisp thicker outline strokes on curves
    d.line(lux_pts + [lux_pts[0]], fill=coral, width=6)
    d.line(mel_pts + [mel_pts[0]], fill=teal, width=6)

    # Outer solar-band arc (Daylight 480nm vs Night Sleep)
    d.arc([cx - R_max - 14, cy - R_max - 14, cx + R_max + 14, cy + R_max + 14], -162, -18, fill=gold, width=10)
    d.arc([cx - R_max - 14, cy - R_max - 14, cx + R_max + 14, cy + R_max + 14], 24, 158, fill=teal, width=10)

    # Radial hour ticks & labels every 2 hours (00..22 so 24 never collides with 00!)
    f_tick = font_mono(22)
    for hr in range(0, 24, 2):
        ang = sol_angle(float(hr))
        p_in = (cx + math.cos(ang) * R_in, cy + math.sin(ang) * R_in)
        p_out = (cx + math.cos(ang) * (R_max + 8), cy + math.sin(ang) * (R_max + 8))
        d.line([p_in, p_out], fill=(162, 150, 138), width=2)
        lx = cx + math.cos(ang) * (R_max + 34)
        ly = cy + math.sin(ang) * (R_max + 34)
        draw_centered_text(d, lx, ly, f"{hr:02d}", f_tick, ink)

    # Center hub disc
    d.ellipse([cx - R_in, cy - R_in, cx + R_in, cy + R_in], fill=cream, outline=ink, width=4)
    draw_centered_text(d, cx, cy - 16, "24.66 h", font_sans_bold(32), ink)
    draw_centered_text(d, cx, cy + 20, "1 MARTIAN SOL", font_sans_bold(16), coral)

    # Drift callout pill cleanly positioned right of the drift wedge with pointer line
    drift_mid = sol_angle(24.33)
    dx_p = cx + math.cos(drift_mid) * (R_max + 14)
    dy_p = cy + math.sin(drift_mid) * (R_max + 14)
    d.line([(dx_p, dy_p), (cx + 120, cy + R_max + 46)], fill=coral, width=3)
    d.rounded_rectangle([cx + 120, cy + R_max + 28, cx + 348, cy + R_max + 64], radius=8, fill=(238, 224, 212), outline=coral, width=2)
    draw_centered_text(d, cx + 234, cy + R_max + 46, "+39m 35s SOL DRIFT", font_sans_bold(19), coral)

    # RIGHT COLUMN: LEGEND + LINEAR DUAL-CURVE PLOT + HAB 3 LIGHTING PROTOCOL
    rx0 = x0 + int(w * 0.625)
    rx1 = x1 - 54

    # 1. Legend block
    ly = y0 + 188
    d.text((rx0, ly), "BIOMARKER & LIGHT CHANNELS", font=font_sans_bold(24), fill=ink)
    legend_items = [
        (coral, "HAB LED LUX CURVE (480nm / 3000K)"),
        (teal, "PLASMA MELATONIN (pg/mL)"),
        (gold, "DAYLIGHT ALERTNESS WINDOW"),
        ((224, 134, 112), "DAILY +39.6 MIN PHASE SHIFT"),
    ]
    for idx, (sw_c, txt) in enumerate(legend_items):
        iy = ly + 42 + idx * 36
        d.rounded_rectangle([rx0, iy + 3, rx0 + 26, iy + 23], radius=5, fill=sw_c, outline=ink, width=1)
        d.text((rx0 + 38, iy), txt, font=font_sans(21), fill=ink)

    # 2. Mini Dual-Curve Linear Plot (00h -> 24.66h) with clean title above box
    d.text((rx0, y0 + 382), "LUX vs. MELATONIN · 1 MARTIAN SOL", font=font_sans_bold(19), fill=muted)
    gy0 = y0 + 412
    gy1 = y0 + 616
    gw = rx1 - rx0
    gh = gy1 - gy0
    d.rectangle([rx0, gy0, rx1, gy1], fill=(238, 229, 215), outline=(176, 164, 150), width=2)
    # Grid lines
    for frac in [0.25, 0.5, 0.75]:
        yy = int(gy0 + gh * frac)
        d.line([(rx0, yy), (rx1, yy)], fill=(214, 204, 188), width=2)
    for hx in [6, 12, 18]:
        xx = int(rx0 + (hx / SOL_H) * gw)
        d.line([(xx, gy0), (xx, gy1)], fill=(214, 204, 188), width=2)
    # Plot Lux & Melatonin waves
    l_line, m_line = [], []
    for s in range(96):
        hr = (s / 95.0) * SOL_H
        px = rx0 + (s / 95.0) * gw
        dl = ((hr - 12.5 + SOL_H * 0.5) % SOL_H) - SOL_H * 0.5
        lv = math.exp(-0.5 * (dl / 3.6) ** 2)
        dm = ((hr - 2.0 + SOL_H * 0.5) % SOL_H) - SOL_H * 0.5
        mv = math.exp(-0.5 * (dm / 3.2) ** 2)
        l_line.append((px, gy1 - 16 - lv * (gh - 34)))
        m_line.append((px, gy1 - 16 - mv * (gh - 34)))
    d.line(l_line, fill=coral, width=6)
    d.line(m_line, fill=teal, width=6)
    for hr_lbl, frac in [("00h", 0.0), ("06h", 0.24), ("12h", 0.49), ("18h", 0.73), ("24.6h", 0.94)]:
        d.text((rx0 + int(gw * frac), gy1 + 6), hr_lbl, font=font_mono(18), fill=muted)

    # 3. Hab 3 Lighting Protocol Callout Card
    py0 = y0 + 664
    py1 = y0 + 876
    d.rounded_rectangle([rx0, py0, rx1, py1], radius=12, fill=(232, 224, 208), outline=teal, width=3)
    d.text((rx0 + 22, py0 + 16), "HAB 3 CIRCADIAN PROTOCOL", font=font_sans_bold(24), fill=teal)
    proto = [
        ("06:30 – 11:00", "500 lx · 5000K Blue-Enriched"),
        ("11:00 – 18:30", "350 lx · 4000K Daylight Nominal"),
        ("18:30 – 22:00", "160 lx · 3000K Warm Rose-Amber"),
        ("22:00 – 06:30", "  <5 lx · Sleep Band + Melatonin"),
    ]
    for i, (t_str, desc) in enumerate(proto):
        ry = py0 + 58 + i * 36
        d.text((rx0 + 22, ry), t_str, font=font_mono(20), fill=coral)
        d.text((rx0 + 186, ry), desc, font=font_sans(20), fill=ink)

    # Footer colophon
    d.text(
        (x0 + 54, y1 - 62),
        "DR. ELENA REYES · BEHAVIORAL SCIENCE · AEGIS SPACE RISK",
        font=font_mono(20),
        fill=muted,
    )
    d.text((x1 - 245, y1 - 62), "REV 4.2 · MTC", font=font_mono(20), fill=coral)


def generate_wallart_atlas() -> tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    W = H = 2048
    img = Image.new("RGB", (W, H), (220, 206, 188))

    # Row 1: 4 Polaroids (each 464 x 484)
    row1 = [
        (24, 16, 488, 500, "SOL 14 · MESS DINNER", _paint_photo_dinner),
        (520, 16, 984, 500, "BLUE SUNSET · SOL 38", _paint_photo_sunset),
        (1016, 16, 1480, 500, "STARSHIP TOUCHDOWN", _paint_photo_starship),
        (1512, 16, 1976, 500, "MUG CLUB · 06:30", _paint_photo_mugs),
    ]
    for x0, y0, x1, y1, cap, fn in row1:
        _draw_polaroid_frame(img, x0, y0, x1, y1, cap, fn)

    # Row 2: 4 Polaroids + Leaderboard Card
    row2 = [
        (16, 520, 400, 1004, "H3 GAME NIGHT", _paint_photo_gamenight),
        (416, 520, 800, 1004, "HYDROPONICS · SOL 62", _paint_photo_hydro),
        (816, 520, 1200, 1004, "EVA · ARCADIA RIDGE", _paint_photo_eva),
        (1216, 520, 1600, 1004, "BASE DUSK · H1-H3", _paint_photo_dusk),
    ]
    for x0, y0, x1, y1, cap, fn in row2:
        _draw_polaroid_frame(img, x0, y0, x1, y1, cap, fn)
    _paint_leaderboard_card(img, 1616, 520, 2032, 1004)

    # Row 3 Left: Circadian Rhythm Poster (1568 x 980 -> exact 1.60:1 for 0.64 x 0.40 m!)
    _paint_circadian_poster(img, 16, 1024, 1584, 2004)

    # Row 3 Right-Top: Warm Speckled Corkboard (1600..2032, 1024..1440)
    cw, ch = 432, 416
    c_n1 = fbm_noise(ch, cw, 16, 4, seed=101)
    c_n2 = tile_noise(ch, cw, 64, 64, seed=202)
    c_pores = (tile_noise(ch, cw, 96, 96, seed=303) < 0.14).astype(np.float32)
    cork_r = np.clip(0.68 + 0.16 * (c_n1 - 0.5) + 0.08 * (c_n2 - 0.5) - 0.22 * c_pores, 0.28, 0.86)
    cork_g = np.clip(0.51 + 0.14 * (c_n1 - 0.5) + 0.06 * (c_n2 - 0.5) - 0.19 * c_pores, 0.20, 0.72)
    cork_b = np.clip(0.35 + 0.11 * (c_n1 - 0.5) + 0.04 * (c_n2 - 0.5) - 0.14 * c_pores, 0.12, 0.55)
    cork_rgb = (np.stack([cork_r, cork_g, cork_b], axis=-1) * 255.0).astype(np.uint8)
    img.paste(Image.fromarray(cork_rgb, "RGB"), (1600, 1024))

    # Row 3 Right-Mid: 3 Behavioral Psychology Monograph Book Spines (1600..2032, 1456..1756)
    d = ImageDraw.Draw(img)
    spines = [
        (1456, 1550, (54, 96, 104), (236, 212, 156), "ISOLATION & COHESION", "LONG-DURATION HABITATS"),
        (1558, 1652, (162, 86, 76), (246, 236, 220), "CIRCADIAN HUMAN FACTORS", "REYES · LINDHOLM"),
        (1660, 1754, (216, 206, 188), (58, 52, 54), "BEHAVIORAL METRICS", "EXTREME ENVIRONMENTS"),
    ]
    for sy0, sy1, bg, fg, title, sub_t in spines:
        d.rectangle([1600, sy0, 2032, sy1], fill=bg)
        # Decorative cloth spine bands
        d.rectangle([1620, sy0 + 6, 1632, sy1 - 6], fill=fg)
        d.rectangle([2000, sy0 + 6, 2012, sy1 - 6], fill=fg)
        draw_centered_text(d, 1816, sy0 + 32, title, font_serif_bold(20), fg)
        draw_centered_text(d, 1816, sy0 + 66, sub_t, font_sans(16), fg)

    # Row 3 Right-Bottom: Travel Tote Woven Patch ("GAME NIGHT KIT · H3") (1600..2032, 1772..2020)
    d.rectangle([1600, 1772, 2032, 2020], fill=(242, 234, 218))
    d.rounded_rectangle([1614, 1786, 2018, 2006], radius=16, fill=(246, 239, 224), outline=(176, 88, 74), width=6)
    # Dashed stitch border
    for sx in range(1628, 2004, 18):
        d.line([(sx, 1796), (sx + 10, 1796)], fill=(192, 152, 130), width=2)
        d.line([(sx, 1996), (sx + 10, 1996)], fill=(192, 152, 130), width=2)
    draw_centered_text(d, 1816, 1852, "GAME NIGHT KIT", font_sans_bold(42), (48, 44, 46))
    d.line([(1660, 1894), (1972, 1894)], fill=(186, 92, 76), width=4)
    draw_centered_text(d, 1816, 1938, "HAB 3  ·  DR. E. REYES", font_mono(26), (176, 88, 74))

    # Build matching ORM (R=AO, G=Roughness, B=Metallic) & subtle paper/cork Normal
    orm = np.zeros((H, W, 3), dtype=np.uint8)
    orm[:, :, 0] = 250  # AO
    orm[:, :, 1] = 216  # ~0.85 archival matte cotton-rag paper (zero glare under 3000K pendant!)
    orm[:, :, 2] = 0    # dielectric
    # Gentle semi-matte satin sheen on polaroid photo apertures (~0.58 — zero specular blowout!)
    for x0, y0, x1, y1, _, _ in row1 + row2:
        mx = int((x1 - x0) * 0.068)
        mt = int((y1 - y0) * 0.062)
        mb = int((y1 - y0) * 0.205)
        orm[y0 + mt : y1 - mb, x0 + mx : x1 - mx, 1] = 148
    # Matte tactile cork (roughness 0.93, pore AO)
    orm[1024 : 1024 + ch, 1600 : 1600 + cw, 1] = 238
    orm[1024 : 1024 + ch, 1600 : 1600 + cw, 0] = np.clip((1.0 - 0.35 * c_pores) * 255.0, 120, 255).astype(np.uint8)
    # Matte cloth book spines & woven patch (roughness 0.88)
    orm[1456:2020, 1600:2032, 1] = 224

    height = fbm_noise(H, W, 32, 3, seed=55) * 0.08
    height[1024 : 1024 + ch, 1600 : 1600 + cw] = 0.5 + 0.35 * c_n1 - 0.55 * c_pores
    nrm = height_to_normal(height, strength=2.6)

    p_alb = os.path.join(TEX_TMP_DIR, "elena_wallart_albedo.png")
    p_orm = os.path.join(TEX_TMP_DIR, "elena_wallart_orm.png")
    p_nrm = os.path.join(TEX_TMP_DIR, "elena_wallart_nrm.png")
    img.save(p_alb)
    Image.fromarray(orm, "RGB").save(p_orm)
    Image.fromarray(nrm, "RGB").save(p_nrm)
    return (
        load_packed_image(p_alb, "sRGB"),
        load_packed_image(p_orm, "Non-Color"),
        load_packed_image(p_nrm, "Non-Color"),
    )


# ---------------------------------------------------------------------------
# 2K ATLAS 2: EURO BOARD GAMES (3 BOX COVERS + SPINES + DICE + MEEPLES)
# ---------------------------------------------------------------------------
def _paint_game_red_frontier(img: Image.Image, x0: int, y0: int, x1: int, y1: int) -> None:
    d = ImageDraw.Draw(img)
    w, h = x1 - x0, y1 - y0
    # Rich Martian sunset-terracotta sky to ochre mesa landscape
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(162 * (1 - t) + 116 * t)
        g = int(66 * (1 - t) + 46 * t)
        b = int(48 * (1 - t) + 34 * t)
        d.line([(x0, y0 + y), (x1, y0 + y)], fill=(r, g, b))
    # Layered canyon mesa silhouettes
    d.polygon(
        [(x0, y0 + h * 0.62), (x0 + w * 0.22, y0 + h * 0.46), (x0 + w * 0.45, y0 + h * 0.50),
         (x0 + w * 0.72, y0 + h * 0.42), (x1, y0 + h * 0.56), (x1, y1), (x0, y1)],
        fill=(136, 56, 38),
    )
    d.polygon(
        [(x0, y0 + h * 0.76), (x0 + w * 0.35, y0 + h * 0.66), (x0 + w * 0.68, y0 + h * 0.72),
         (x1, y0 + h * 0.64), (x1, y1), (x0, y1)],
        fill=(84, 36, 28),
    )
    # Center Euro strategy 7-hex honeycomb cluster (exact flat-top spacing!)
    cx, cy = x0 + w * 0.50, y0 + h * 0.59
    hr = w * 0.078
    s3 = math.sqrt(3.0)
    hexes = [
        (0.0, -s3, (148, 172, 192)),
        (-1.5, -s3 * 0.5, (186, 86, 58)),
        (1.5, -s3 * 0.5, (76, 134, 136)),
        (-1.5, s3 * 0.5, (112, 148, 94)),
        (1.5, s3 * 0.5, (212, 128, 82)),
        (0.0, s3, (176, 114, 78)),
        (0.0, 0.0, (226, 166, 84)),  # center hero hex drawn last
    ]
    for dx, dy, col in hexes:
        hx, hy = cx + dx * hr * 1.03, cy + dy * hr * 1.03
        pts = [
            (hx + hr * math.cos(math.radians(60 * k)), hy + hr * math.sin(math.radians(60 * k)))
            for k in range(6)
        ]
        d.polygon(pts, fill=col, outline=(246, 232, 204))
    # White pressurized dome icon inside center hex
    d.pieslice([cx - 34, cy - 22, cx + 34, cy + 34], 180, 360, fill=(246, 238, 224), outline=(74, 42, 32), width=3)
    # Ornate framed Euro border
    d.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(238, 196, 118), width=6)
    d.rectangle([x0 + 30, y0 + 30, x1 - 30, y1 - 30], outline=(238, 196, 118), width=2)
    # Top title plaque
    d.rectangle([x0 + 70, y0 + 52, x1 - 70, y0 + 196], fill=(58, 26, 22), outline=(238, 196, 118), width=4)
    draw_centered_text(d, x0 + w * 0.5, y0 + 108, "RED FRONTIER", font_serif_bold(76), (248, 228, 176))
    draw_centered_text(d, x0 + w * 0.5, y0 + 168, "A STRATEGY GAME OF ARCADIA EXPANSION", font_sans_bold(24), (226, 166, 126))
    # Bottom badges
    draw_centered_text(d, x0 + w * 0.5, y1 - 54, "2–5 PLAYERS  ·  75 MIN  ·  HELIOS SPIELE", font_sans_bold(24), (244, 226, 196))


def _paint_game_solaris_trade(img: Image.Image, x0: int, y0: int, x1: int, y1: int) -> None:
    d = ImageDraw.Draw(img)
    w, h = x1 - x0, y1 - y0
    # Deep maritime teal-indigo cosmos
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(x0, y0 + y), (x1, y0 + y)], fill=(int(24 + 14 * t), int(58 + 26 * t), int(78 + 18 * t)))
    # Crisp gold Hohmann transfer orbit rings
    cx, cy = x0 + w * 0.50, y0 + h * 0.56
    for rx, ry, w_ln, col in [
        (w * 0.36, h * 0.26, 4, (222, 178, 86)),
        (w * 0.25, h * 0.18, 3, (124, 184, 186)),
        (w * 0.14, h * 0.10, 3, (222, 178, 86)),
    ]:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=col, width=w_ln)
    # Golden Sun center, pale-blue Earth, terracotta Mars nodes
    d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(242, 194, 88))
    d.ellipse([cx - w * 0.25 - 26, cy + 16 - 26, cx - w * 0.25 + 26, cy + 16 + 26], fill=(92, 166, 206), outline=(244, 238, 224), width=3)
    d.ellipse([cx + w * 0.34 - 30, cy - 22 - 30, cx + w * 0.34 + 30, cy - 22 + 30], fill=(208, 102, 74), outline=(244, 238, 224), width=3)
    # Resource commodity badges along bottom
    comms = [("H2O", (86, 168, 204)), ("CH4", (226, 168, 76)), ("Fe", (188, 92, 72)), ("BIO", (94, 166, 104))]
    for idx, (lbl, col) in enumerate(comms):
        bx = x0 + w * (0.23 + idx * 0.18)
        by = y1 - 118
        d.ellipse([bx - 30, by - 30, bx + 30, by + 30], fill=col, outline=(244, 236, 216), width=3)
        draw_centered_text(d, bx, by, lbl, font_sans_bold(22), (24, 34, 42))
    # Border & Title
    d.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(222, 178, 86), width=6)
    draw_centered_text(d, x0 + w * 0.5, y0 + 96, "SOLARIS TRADE", font_sans_bold(82), (242, 206, 118))
    d.line([(x0 + 120, y0 + 148), (x1 - 120, y0 + 148)], fill=(124, 184, 186), width=4)
    draw_centered_text(d, x0 + w * 0.5, y0 + 182, "ORBITAL LOGISTICS & INTERPLANETARY COMMODITIES", font_sans(23), (218, 232, 234))
    draw_centered_text(d, x0 + w * 0.5, y1 - 46, "2–4 PLAYERS  ·  60 MIN  ·  NORDIC EURO EDITION", font_sans_bold(23), (210, 224, 226))


def _paint_game_arcadia_rail(img: Image.Image, x0: int, y0: int, x1: int, y1: int) -> None:
    d = ImageDraw.Draw(img)
    w, h = x1 - x0, y1 - y0
    # Warm archival cream mid-century transit map background
    d.rectangle([x0, y0, x1, y1], fill=(242, 234, 218))
    # Subtle crater contour rings
    for cx_f, cy_f, rr in [(0.26, 0.56, 110), (0.74, 0.62, 130), (0.52, 0.44, 86)]:
        cx, cy = x0 + w * cx_f, y0 + h * cy_f
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(218, 206, 188), width=3)
        d.ellipse([cx - rr * 0.65, cy - rr * 0.65, cx + rr * 0.65, cy + rr * 0.65], outline=(224, 214, 198), width=2)
    # Bold multi-color transit route lines
    p_h1 = (x0 + w * 0.16, y0 + h * 0.64)
    p_h2 = (x0 + w * 0.46, y0 + h * 0.64)
    p_h3 = (x0 + w * 0.78, y0 + h * 0.64)
    p_ice = (x0 + w * 0.34, y0 + h * 0.42)
    p_pad = (x0 + w * 0.68, y0 + h * 0.42)
    p_rdg = (x0 + w * 0.54, y0 + h * 0.80)
    d.line([p_h1, p_h2, p_h3], fill=(198, 92, 74), width=14)
    d.line([p_h1, p_ice, p_pad, p_h3], fill=(46, 112, 116), width=12)
    d.line([p_ice, p_h2, p_rdg, p_h3], fill=(214, 158, 62), width=10)
    # Station circles
    for pt, nm in [(p_h1, "H1"), (p_h2, "H2"), (p_h3, "H3"), (p_ice, "ICE"), (p_pad, "PAD"), (p_rdg, "RDG")]:
        d.ellipse([pt[0] - 24, pt[1] - 24, pt[0] + 24, pt[1] + 24], fill=(248, 244, 236), outline=(44, 42, 46), width=5)
        draw_centered_text(d, pt[0], pt[1], nm, font_sans_bold(18), (44, 42, 46))
    # Frame + Classic Transit Banner
    d.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(46, 112, 116), width=6)
    d.rectangle([x0 + 54, y0 + 48, x1 - 54, y0 + 178], fill=(42, 92, 96))
    d.rectangle([x0 + 54, y0 + 178, x1 - 54, y0 + 190], fill=(198, 92, 74))
    draw_centered_text(d, x0 + w * 0.5, y0 + 102, "ARCADIA RAIL", font_sans_bold(76), (248, 242, 230))
    draw_centered_text(d, x0 + w * 0.5, y0 + 154, "MARTIAN TRANSIT NETWORK", font_sans_bold(24), (238, 206, 154))
    draw_centered_text(d, x0 + w * 0.5, y1 - 46, "3–5 PLAYERS  ·  45 MIN  ·  TRANS-MARS PRESS", font_sans_bold(23), (62, 58, 56))


def generate_boardgames_atlas() -> tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    W = H = 2048
    img = Image.new("RGB", (W, H), (224, 212, 194))
    d = ImageDraw.Draw(img)

    # 3 Full Illustrated Covers
    _paint_game_red_frontier(img, 20, 20, 980, 760)
    _paint_game_solaris_trade(img, 1020, 20, 1980, 760)
    _paint_game_arcadia_rail(img, 20, 790, 980, 1530)

    # 3 Crisp Box Side Spines (1020..1980, 790..1530)
    spine_specs = [
        (800, 1010, (124, 48, 36), (248, 224, 166), (206, 128, 72), "RED FRONTIER", "HELIOS SPIELE"),
        (1040, 1250, (28, 66, 84), (242, 206, 118), (112, 174, 178), "SOLARIS TRADE", "ORBITAL LOGISTICS"),
        (1280, 1490, (238, 230, 214), (42, 92, 96), (198, 92, 74), "ARCADIA RAIL", "TRANSIT NETWORK"),
    ]
    for sy0, sy1, bg, fg, acc, title, sub_t in spine_specs:
        d.rectangle([1020, sy0, 1980, sy1], fill=bg)
        d.rectangle([1020, sy0, 1080, sy1], fill=acc)
        d.rectangle([1920, sy0, 1980, sy1], fill=acc)
        d.rectangle([1028, sy0 + 10, 1972, sy1 - 10], outline=fg, width=3)
        draw_centered_text(d, 1500, sy0 + (sy1 - sy0) * 0.40, title, font_sans_bold(64), fg)
        draw_centered_text(d, 1500, sy0 + (sy1 - sy0) * 0.77, sub_t, font_sans_bold(24), fg)

    # Bottom Strip (y: 1560..2020): Wooden Dice (1..6 pips) + Painted Meeple Swatches + Twine
    # 6 Maple Wood Die Faces (each 180 x 180)
    pip_layouts = {
        1: [(0.5, 0.5)],
        2: [(0.28, 0.28), (0.72, 0.72)],
        3: [(0.26, 0.26), (0.5, 0.5), (0.74, 0.74)],
        4: [(0.28, 0.28), (0.72, 0.28), (0.28, 0.72), (0.72, 0.72)],
        5: [(0.26, 0.26), (0.74, 0.26), (0.5, 0.5), (0.26, 0.74), (0.74, 0.74)],
        6: [(0.28, 0.24), (0.72, 0.24), (0.28, 0.5), (0.72, 0.5), (0.28, 0.76), (0.72, 0.76)],
    }
    for face_idx in range(6):
        fx0 = 24 + face_idx * 194
        fy0 = 1580
        fsz = 180
        d.rectangle([fx0, fy0, fx0 + fsz, fy0 + fsz], fill=(226, 198, 154))
        for gy in range(fy0, fy0 + fsz, 8):
            d.line([(fx0, gy), (fx0 + fsz, gy)], fill=(214, 184, 140), width=2)
        d.rectangle([fx0 + 4, fy0 + 4, fx0 + fsz - 4, fy0 + fsz - 4], outline=(188, 154, 112), width=4)
        for px, py in pip_layouts[face_idx + 1]:
            cx, cy = fx0 + px * fsz, fy0 + py * fsz
            d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(48, 34, 26))

    # d20 Wooden Facet Swatch (1200..1460, 1580..1760)
    d.rectangle([1200, 1580, 1460, 1760], fill=(210, 168, 116))
    draw_centered_text(d, 1330, 1670, "20", font_serif_bold(76), (52, 34, 24))

    # 4 Painted Wooden Meeple Swatches + Hemp Twine (y: 1790..2020)
    swatches = [
        (24, 380, (194, 94, 78)),    # Terracotta rose meeple
        (400, 760, (54, 118, 122)),  # Teal meeple
        (780, 1140, (218, 164, 68)), # Mustard gold meeple
        (1160, 1520, (238, 228, 210)), # Warm cream meeple
        (1540, 2020, (186, 158, 118)), # Braided hemp twine
    ]
    for sx0, sx1, col in swatches:
        d.rectangle([sx0, 1790, sx1, 2024], fill=col)
        for gy in range(1796, 2020, 10):
            darker = tuple(max(0, c - 14) for c in col)
            d.line([(sx0, gy), (sx1, gy)], fill=darker, width=2)

    # ORM: Satin-laminated carton boxes (~0.38 roughness), matte-satin wooden pieces (~0.45), rough twine (~0.88)
    orm = np.zeros((H, W, 3), dtype=np.uint8)
    orm[:, :, 0] = 252
    orm[:, :, 1] = 102  # ~0.40 satin laminated board game boxes
    orm[:, :, 2] = 0
    orm[1560:2048, :, 1] = 124  # satin painted wood dice/meeples
    orm[1790:2048, 1540:2048, 1] = 228  # rough hemp twine

    # Subtle linen-finish carton normal map!
    n_linen = (np.sin(np.linspace(0, 640 * math.pi, W))[None, :] * np.sin(np.linspace(0, 640 * math.pi, H))[:, None]) * 0.08
    h_map = 0.5 + n_linen + fbm_noise(H, W, 24, 3, seed=77) * 0.06
    nrm = height_to_normal(h_map.astype(np.float32), strength=1.4)

    p_alb = os.path.join(TEX_TMP_DIR, "elena_boardgames_albedo.png")
    p_orm = os.path.join(TEX_TMP_DIR, "elena_boardgames_orm.png")
    p_nrm = os.path.join(TEX_TMP_DIR, "elena_boardgames_nrm.png")
    img.save(p_alb)
    Image.fromarray(orm, "RGB").save(p_orm)
    Image.fromarray(nrm, "RGB").save(p_nrm)
    return (
        load_packed_image(p_alb, "sRGB"),
        load_packed_image(p_orm, "Non-Color"),
        load_packed_image(p_nrm, "Non-Color"),
    )


# ---------------------------------------------------------------------------
# 1K ATLAS 3: TEXTILES (CREAM WAFFLE-KNIT + DUSTY ROSE NYLON + NATURAL LINEN)
# ---------------------------------------------------------------------------
def generate_textiles_atlas() -> tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    W = H = 1024
    alb = np.zeros((H, W, 3), dtype=np.float32)
    ao = np.ones((H, W), dtype=np.float32)
    rough = np.full((H, W), 0.88, dtype=np.float32)
    height = np.full((H, W), 0.5, dtype=np.float32)

    # LEFT HALF (x: 0..512, y: 0..1024): Sculpted Cream Waffle-Knit!
    yy, xx = np.mgrid[0:H, 0:512]
    # Crisp honeycomb/waffle cell grid (~14px per waffle square)
    px = (xx % 16) / 16.0
    py = (yy % 16) / 16.0
    ridge_x = np.abs(px - 0.5) * 2.0  # 0 at pocket center, 1 at ridge
    ridge_y = np.abs(py - 0.5) * 2.0
    waffle = np.maximum(ridge_x ** 2.2, ridge_y ** 2.2)
    yarn_micro = 0.5 + 0.5 * np.sin(xx * 1.9 + yy * 0.4) * np.sin(yy * 1.9 - xx * 0.4)
    w_noise = fbm_noise(H, 512, 16, 3, seed=31)
    w_h = 0.25 + 0.60 * waffle + 0.09 * yarn_micro + 0.06 * w_noise
    height[:, :512] = w_h
    ao[:, :512] = np.clip(0.64 + 0.36 * waffle, 0.58, 1.0)
    rough[:, :512] = 0.92
    # Warm cream waffle color (#EAE1D1) darkened softly in waffle pockets
    shade = 0.86 + 0.14 * waffle + 0.04 * (w_noise - 0.5)
    alb[:, :512, 0] = np.clip(0.92 * shade, 0.0, 1.0)
    alb[:, :512, 1] = np.clip(0.88 * shade, 0.0, 1.0)
    alb[:, :512, 2] = np.clip(0.81 * shade, 0.0, 1.0)

    # RIGHT-TOP (x: 512..1024, y: 0..512): Dusty Rose-Clay Ripstop Ballistic Nylon!
    yy2, xx2 = np.mgrid[0:512, 0:512]
    weave = 0.5 + 0.5 * np.sin(xx2 * 1.57) * np.sin(yy2 * 1.57)
    rip = ((xx2 % 16 == 0) | (yy2 % 16 == 0)).astype(np.float32)
    n2 = fbm_noise(512, 512, 12, 3, seed=42)
    height[:512, 512:] = 0.45 + 0.18 * weave + 0.16 * rip + 0.05 * n2
    ao[:512, 512:] = 0.92 + 0.08 * weave
    rough[:512, 512:] = 0.66 - 0.06 * rip
    s2 = 0.93 + 0.07 * weave + 0.04 * rip + 0.04 * (n2 - 0.5)
    alb[:512, 512:, 0] = np.clip(0.64 * s2, 0.0, 1.0)
    alb[:512, 512:, 1] = np.clip(0.36 * s2, 0.0, 1.0)
    alb[:512, 512:, 2] = np.clip(0.32 * s2, 0.0, 1.0)

    # RIGHT-BOTTOM (x: 512..1024, y: 512..1024): Natural Unbleached Linen + Charcoal Trim Band
    yy3, xx3 = np.mgrid[0:512, 0:512]
    slub_x = tile_noise(512, 512, 4, 128, seed=61)
    slub_y = tile_noise(512, 512, 128, 4, seed=62)
    linen_h = 0.40 + 0.26 * slub_x + 0.26 * slub_y
    height[512:, 512:] = linen_h
    ao[512:, 512:] = 0.88 + 0.12 * linen_h
    rough[512:, 512:] = 0.90
    s3 = 0.88 + 0.14 * (slub_x + slub_y) * 0.5
    # Upper 360px: Natural warm oatmeal linen; Lower 152px: Charcoal acoustic knit / zipper tape
    alb[512:872, 512:, 0] = np.clip(0.84 * s3[:360], 0.0, 1.0)
    alb[512:872, 512:, 1] = np.clip(0.79 * s3[:360], 0.0, 1.0)
    alb[512:872, 512:, 2] = np.clip(0.71 * s3[:360], 0.0, 1.0)

    alb[872:, 512:, 0] = np.clip(0.24 * s3[360:], 0.0, 1.0)
    alb[872:, 512:, 1] = np.clip(0.23 * s3[360:], 0.0, 1.0)
    alb[872:, 512:, 2] = np.clip(0.25 * s3[360:], 0.0, 1.0)

    orm = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
    nrm = height_to_normal(height, strength=3.4)

    p_alb = os.path.join(TEX_TMP_DIR, "elena_textiles_albedo.png")
    p_orm = os.path.join(TEX_TMP_DIR, "elena_textiles_orm.png")
    p_nrm = os.path.join(TEX_TMP_DIR, "elena_textiles_nrm.png")
    Image.fromarray(np.clip(alb * 255.0, 0, 255).astype(np.uint8), "RGB").save(p_alb)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(p_orm)
    Image.fromarray(nrm, "RGB").save(p_nrm)
    return (
        load_packed_image(p_alb, "sRGB"),
        load_packed_image(p_orm, "Non-Color"),
        load_packed_image(p_nrm, "Non-Color"),
    )


# ---------------------------------------------------------------------------
# 1K ATLAS 4: WOOD & LEATHER (HONEY WALNUT + EMBOSSED JOURNAL LEATHER + PAGES)
# ---------------------------------------------------------------------------
def generate_wood_leather_atlas() -> tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    W = H = 1024
    alb = np.zeros((H, W, 3), dtype=np.float32)
    ao = np.ones((H, W), dtype=np.float32)
    rough = np.full((H, W), 0.45, dtype=np.float32)
    height = np.full((H, W), 0.5, dtype=np.float32)

    # LEFT HALF (0..512, 0..1024): Warm Honey Walnut Grain
    yy, xx = np.mgrid[0:H, 0:512]
    warp = fbm_noise(H, 512, 6, 4, seed=11) * 2.8
    rings = 0.5 + 0.5 * np.sin((xx * 0.065 + warp) * math.pi)
    pores = tile_noise(H, 512, 16, 256, seed=12)
    grain = 0.65 * rings + 0.35 * pores
    height[:, :512] = 0.45 + 0.24 * grain
    rough[:, :512] = 0.36 + 0.14 * (1.0 - rings)
    alb[:, :512, 0] = np.clip(0.36 + 0.24 * grain, 0.0, 1.0)
    alb[:, :512, 1] = np.clip(0.23 + 0.17 * grain, 0.0, 1.0)
    alb[:, :512, 2] = np.clip(0.14 + 0.11 * grain, 0.0, 1.0)

    # RIGHT-TOP (512..1024, 0..512): Warm Cognac Pebbled Leather (Journal Cover!)
    pebble = fbm_noise(512, 512, 48, 3, seed=21)
    height[:512, 512:] = 0.42 + 0.32 * pebble
    rough[:512, 512:] = 0.48 + 0.12 * (1.0 - pebble)
    alb[:512, 512:, 0] = np.clip(0.42 + 0.10 * pebble, 0.0, 1.0)
    alb[:512, 512:, 1] = np.clip(0.22 + 0.07 * pebble, 0.0, 1.0)
    alb[:512, 512:, 2] = np.clip(0.16 + 0.05 * pebble, 0.0, 1.0)

    # RIGHT-BOTTOM (512..1024, 512..1024): Cream Stacked Page Edges + Espresso Strap
    yy_p = np.mgrid[0:340, 0:512][0]
    pages = 0.5 + 0.5 * np.sin(yy_p * 1.4)
    p_n = fbm_noise(340, 512, 16, 2, seed=29)
    height[512:852, 512:] = 0.45 + 0.20 * pages
    rough[512:852, 512:] = 0.86
    s_p = 0.88 + 0.10 * pages + 0.04 * (p_n - 0.5)
    alb[512:852, 512:, 0] = np.clip(0.95 * s_p, 0.0, 1.0)
    alb[512:852, 512:, 1] = np.clip(0.91 * s_p, 0.0, 1.0)
    alb[512:852, 512:, 2] = np.clip(0.83 * s_p, 0.0, 1.0)

    # Espresso leather elastic strap & dark trim (852..1024)
    alb[852:, 512:, 0] = 0.21
    alb[852:, 512:, 1] = 0.14
    alb[852:, 512:, 2] = 0.12
    rough[852:, 512:] = 0.58

    # Stamp gold-foil title & blind-tooled border onto Journal Leather (512..1024, 0..512)
    pil_alb = Image.fromarray(np.clip(alb * 255.0, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(pil_alb)
    d.rectangle([538, 26, 998, 486], outline=(92, 50, 36), width=5)
    d.rectangle([552, 40, 984, 472], outline=(214, 174, 98), width=3)
    draw_centered_text(d, 768, 138, "FIELD JOURNAL", font_serif_bold(42), (228, 192, 114))
    d.line([(610, 176), (926, 176)], fill=(214, 174, 98), width=3)
    draw_centered_text(d, 768, 224, "CREW MORALE &", font_sans_bold(26), (232, 206, 152))
    draw_centered_text(d, 768, 260, "HUMAN FACTORS", font_sans_bold(26), (232, 206, 152))
    draw_centered_text(d, 768, 396, "DR. ELENA REYES · HAB 3", font_mono(22), (214, 174, 98))

    orm = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
    nrm = height_to_normal(height, strength=2.2)

    p_alb = os.path.join(TEX_TMP_DIR, "elena_woodleather_albedo.png")
    p_orm = os.path.join(TEX_TMP_DIR, "elena_woodleather_orm.png")
    p_nrm = os.path.join(TEX_TMP_DIR, "elena_woodleather_nrm.png")
    pil_alb.save(p_alb)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(p_orm)
    Image.fromarray(nrm, "RGB").save(p_nrm)
    return (
        load_packed_image(p_alb, "sRGB"),
        load_packed_image(p_orm, "Non-Color"),
        load_packed_image(p_nrm, "Non-Color"),
    )


# ---------------------------------------------------------------------------
# 1K ATLAS 5: CERAMIC & METALS (SPECKLED STONEWARE + ALUMINUM + BRASS + TEA/SAND)
# ---------------------------------------------------------------------------
def generate_ceramic_metal_atlas() -> tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    W = H = 1024
    alb = np.zeros((H, W, 3), dtype=np.float32)
    ao = np.ones((H, W), dtype=np.float32)
    rough = np.full((H, W), 0.30, dtype=np.float32)
    metal = np.zeros((H, W), dtype=np.float32)
    height = np.full((H, W), 0.5, dtype=np.float32)

    # TL (0..512, 0..512): Warm Speckled Stoneware Ceramic w/ unglazed clay foot band!
    cer_n = fbm_noise(512, 512, 14, 3, seed=71)
    rng = np.random.default_rng(72)
    speck = (rng.random((512, 512)) < 0.012).astype(np.float32)
    # Soften speckles slightly into organic mineral flecks
    speck_img = Image.fromarray((speck * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=1.0))
    speck = np.asarray(speck_img, dtype=np.float32) / 255.0
    speck = np.clip(speck * 2.8, 0.0, 1.0)
    # Upper 410px: Warm speckled cream glaze; Lower 102px: Raw warm stoneware clay foot
    alb[:410, :512, 0] = np.clip(0.90 + 0.04 * (cer_n[:410] - 0.5) - 0.36 * speck[:410], 0.0, 1.0)
    alb[:410, :512, 1] = np.clip(0.86 + 0.04 * (cer_n[:410] - 0.5) - 0.40 * speck[:410], 0.0, 1.0)
    alb[:410, :512, 2] = np.clip(0.79 + 0.04 * (cer_n[:410] - 0.5) - 0.42 * speck[:410], 0.0, 1.0)
    rough[:410, :512] = 0.25 + 0.14 * speck[:410]

    alb[410:512, :512, 0] = np.clip(0.68 + 0.08 * (cer_n[410:] - 0.5) - 0.20 * speck[410:], 0.0, 1.0)
    alb[410:512, :512, 1] = np.clip(0.55 + 0.06 * (cer_n[410:] - 0.5) - 0.20 * speck[410:], 0.0, 1.0)
    alb[410:512, :512, 2] = np.clip(0.45 + 0.05 * (cer_n[410:] - 0.5) - 0.18 * speck[410:], 0.0, 1.0)
    rough[410:512, :512] = 0.80
    height[:512, :512] = 0.50 + 0.08 * cer_n - 0.15 * speck

    # TR (512..1024, 0..512): Brushed Anodized Aluminum + Acoustic Speaker Grille Micro-Dots
    brush = tile_noise(512, 512, 256, 8, seed=81)
    alb[:512, 512:, 0] = 0.77 + 0.06 * (brush - 0.5)
    alb[:512, 512:, 1] = 0.79 + 0.06 * (brush - 0.5)
    alb[:512, 512:, 2] = 0.82 + 0.06 * (brush - 0.5)
    metal[:512, 512:] = 0.90
    rough[:512, 512:] = 0.24 + 0.08 * brush
    height[:512, 512:] = 0.50 + 0.10 * brush
    # Acoustic speaker perforation matrix in lower sub-rect (y: 280..490, x: 540..996)
    yy_s, xx_s = np.mgrid[280:490, 540:996]
    dx_s = (xx_s % 12) - 6.0
    dy_s = (yy_s % 12) - 6.0
    holes = (dx_s * dx_s + dy_s * dy_s) < 9.5
    alb[280:490, 540:996][holes] = np.array([0.14, 0.15, 0.17])
    ao[280:490, 540:996][holes] = 0.25
    metal[280:490, 540:996][holes] = 0.15
    rough[280:490, 540:996][holes] = 0.82
    height[280:490, 540:996][holes] = 0.12

    # BL (0..512, 512..1024): Warm Satin Brushed Brass
    b_br = tile_noise(512, 512, 256, 8, seed=85)
    alb[512:, :512, 0] = 0.84 + 0.06 * (b_br - 0.5)
    alb[512:, :512, 1] = 0.68 + 0.06 * (b_br - 0.5)
    alb[512:, :512, 2] = 0.36 + 0.04 * (b_br - 0.5)
    metal[512:, :512] = 0.93
    rough[512:, :512] = 0.24 + 0.07 * b_br
    height[512:, :512] = 0.50 + 0.08 * b_br

    # BR (512..1024, 512..1024): 4 Special Sub-Swatches (256 x 256 each)
    # BR-TL (512..768, 512..768): Glossy Amber Herbal Tea Liquid
    alb[512:768, 512:768] = np.array([0.42, 0.18, 0.06])
    rough[512:768, 512:768] = 0.08
    # BR-TR (768..1024, 512..768): Burgundy Fountain Pen Resin
    alb[512:768, 768:1024] = np.array([0.38, 0.11, 0.14])
    rough[512:768, 768:1024] = 0.16
    # BR-BL (512..768, 768..1024): Martian-Ochre Hourglass Sand
    sn = tile_noise(256, 256, 128, 128, seed=91)
    alb[768:1024, 512:768, 0] = 0.78 + 0.14 * (sn - 0.5)
    alb[768:1024, 512:768, 1] = 0.47 + 0.12 * (sn - 0.5)
    alb[768:1024, 512:768, 2] = 0.26 + 0.08 * (sn - 0.5)
    rough[768:1024, 512:768] = 0.88
    height[768:1024, 512:768] = 0.35 + 0.35 * sn
    # BR-BR (768..1024, 768..1024): Soft Dusty-Rose Ceramic Glaze + Warm Indicator Strip
    alb[768:900, 768:1024] = np.array([0.74, 0.54, 0.48])
    rough[768:900, 768:1024] = 0.28
    alb[900:1024, 768:1024] = np.array([0.96, 0.72, 0.36])
    rough[900:1024, 768:1024] = 0.20

    orm = np.stack([ao, rough, metal], axis=-1)
    nrm = height_to_normal(height, strength=2.0)

    p_alb = os.path.join(TEX_TMP_DIR, "elena_ceramicmetal_albedo.png")
    p_orm = os.path.join(TEX_TMP_DIR, "elena_ceramicmetal_orm.png")
    p_nrm = os.path.join(TEX_TMP_DIR, "elena_ceramicmetal_nrm.png")
    Image.fromarray(np.clip(alb * 255.0, 0, 255).astype(np.uint8), "RGB").save(p_alb)
    Image.fromarray(np.clip(orm * 255.0, 0, 255).astype(np.uint8), "RGB").save(p_orm)
    Image.fromarray(nrm, "RGB").save(p_nrm)
    return (
        load_packed_image(p_alb, "sRGB"),
        load_packed_image(p_orm, "Non-Color"),
        load_packed_image(p_nrm, "Non-Color"),
    )


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 glTF-CLEAN 6-MATERIAL BUILDER (<= 6 BUDGET!)
# ---------------------------------------------------------------------------
def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def build_materials() -> dict[str, bpy.types.Material]:
    ao_grp = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, imgs: tuple, normal_str: float = 1.0, double_sided: bool = False):
        mat = bpy.data.materials.new(name=name)
        if mat.node_tree is None:
            mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (620, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        img_alb, img_orm, img_nrm = imgs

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
        gltf_ao.node_tree = ao_grp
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

    # 6th material: Clean transparent borosilicate glass for mindfulness hourglass bulb
    mat_glass = bpy.data.materials.new(name="Mat_Elena_Glass")
    if mat_glass.node_tree is None:
        mat_glass.use_nodes = True
    mat_glass.use_backface_culling = False
    if hasattr(mat_glass, "surface_render_method"):
        mat_glass.surface_render_method = "BLENDED"
    if hasattr(mat_glass, "blend_method"):
        mat_glass.blend_method = "BLEND"
    nt_g = mat_glass.node_tree
    bsdf_g = nt_g.nodes.get("Principled BSDF")
    bsdf_g.inputs["Base Color"].default_value = (0.90, 0.96, 0.98, 1.0)
    bsdf_g.inputs["Roughness"].default_value = 0.05
    bsdf_g.inputs["Metallic"].default_value = 0.0
    bsdf_g.inputs["Alpha"].default_value = 0.26
    bsdf_g.inputs["IOR"].default_value = 1.48

    return {
        "wallart": make_pbr("Mat_Elena_WallArt_2K", generate_wallart_atlas(), normal_str=0.85),
        "games": make_pbr("Mat_Elena_BoardGames_2K", generate_boardgames_atlas(), normal_str=0.65),
        "textiles": make_pbr("Mat_Elena_Textiles_2K", generate_textiles_atlas(), normal_str=1.15),
        "woodleather": make_pbr("Mat_Elena_WoodLeather_1K", generate_wood_leather_atlas(), normal_str=0.90),
        "cermetal": make_pbr("Mat_Elena_CeramicMetal_1K", generate_ceramic_metal_atlas(), normal_str=0.85),
        "glass": mat_glass,
    }


# ---------------------------------------------------------------------------
# BMESH SCULPTING & UV PRIMITIVE HELPERS
# ---------------------------------------------------------------------------
class PropBuilder:
    """Clean multi-material BMesh builder for one named Godot Node3D prop."""

    def __init__(self, name: str, mat_list: list[bpy.types.Material]):
        self.name = name
        self.mat_list = mat_list
        self.mat_idx = {m.name: i for i, m in enumerate(mat_list)}
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def _mi(self, mat: bpy.types.Material) -> int:
        return self.mat_idx[mat.name]

    def set_face_uv_rect(
        self, face: bmesh.types.BMFace, uv_rect: tuple[float, float, float, float]
    ) -> None:
        u0, v0, u1, v1 = uv_rect
        coords = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, c in zip(face.loops, coords):
            loop[self.uv].uv = c

    def _project_box_uv(
        self,
        faces: list[bmesh.types.BMFace],
        uv_rect: tuple[float, float, float, float],
        tile: float = 1.0,
    ) -> None:
        """Box-project UV onto a group of faces strictly clamped inside uv_rect."""
        u0, v0, u1, v1 = uv_rect
        du, dv = (u1 - u0), (v1 - v0)
        # Compute local bbox of these faces
        verts = {v for f in faces for v in f.verts}
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        min_x, span_x = min(xs), max(max(xs) - min(xs), 1e-5)
        min_y, span_y = min(ys), max(max(ys) - min(ys), 1e-5)
        min_z, span_z = min(zs), max(max(zs) - min(zs), 1e-5)

        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for l in f.loops:
                co = l.vert.co
                if az >= ax and az >= ay:
                    u = (co.x - min_x) / span_x
                    v = (co.y - min_y) / span_y
                elif ax >= ay:
                    u = (co.y - min_y) / span_y
                    v = (co.z - min_z) / span_z
                else:
                    u = (co.x - min_x) / span_x
                    v = (co.z - min_z) / span_z
                if tile != 1.0:
                    u = (u * tile) % 1.0
                    v = (v * tile) % 1.0
                l[self.uv].uv = (u0 + u * du, v0 + v * dv)

    def add_quad_godot(
        self,
        p_bl: tuple[float, float, float],
        p_br: tuple[float, float, float],
        p_tr: tuple[float, float, float],
        p_tl: tuple[float, float, float],
        mat: bpy.types.Material,
        uv_rect: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
        smooth: bool = False,
    ) -> bmesh.types.BMFace:
        vs = [
            self.bm.verts.new(xform @ gvec(*p_bl)),
            self.bm.verts.new(xform @ gvec(*p_br)),
            self.bm.verts.new(xform @ gvec(*p_tr)),
            self.bm.verts.new(xform @ gvec(*p_tl)),
        ]
        f = self.bm.faces.new(vs)
        f.material_index = self._mi(mat)
        f.smooth = smooth
        self.set_face_uv_rect(f, uv_rect)
        return f

    def add_box(
        self,
        size: tuple[float, float, float],
        mat: bpy.types.Material,
        uv_rect: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
        bevel: float = 0.0,
        bevel_segs: int = 1,
        smooth: bool = False,
        tile: float = 1.0,
    ) -> list[bmesh.types.BMFace]:
        sx, sy, sz = size
        before_v = set(self.bm.verts)
        before_f = set(self.bm.faces)
        # Build centered box in Blender coords (sx, sz, sy)
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        for v in verts:
            v.co.x *= sx
            v.co.y *= sz
            v.co.z *= sy
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(
                self.bm,
                geom=edges,
                offset=bevel,
                segments=bevel_segs,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
        verts = [v for v in self.bm.verts if v not in before_v]
        faces = [f for f in self.bm.faces if f not in before_f]
        mi = self._mi(mat)
        for f in faces:
            f.material_index = mi
            f.smooth = smooth
        self.bm.normal_update()
        self._project_box_uv(faces, uv_rect, tile=tile)
        bmesh.ops.transform(self.bm, matrix=xform, verts=verts)
        return faces

    def add_printed_box(
        self,
        size: tuple[float, float, float],
        mat: bpy.types.Material,
        uv_top: tuple[float, float, float, float],
        uv_side: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
    ) -> None:
        """Crisp UV-mapped rectangular box with exact oriented top cover & 4 readable side spines."""
        sx, sy, sz = size
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        # Top (+Y in Godot): viewer at +Z looking -Z -> BL=(-hx,+hz), BR=(+hx,+hz), TR=(+hx,-hz), TL=(-hx,-hz)
        self.add_quad_godot((-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz), mat, uv_top, xform)
        # Bottom (-Y)
        self.add_quad_godot((-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz), mat, uv_side, xform)
        # Front (+Z, facing room)
        self.add_quad_godot((-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz), mat, uv_side, xform)
        # Back (-Z)
        self.add_quad_godot((hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz), mat, uv_side, xform)
        # Right (+X)
        self.add_quad_godot((hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), mat, uv_side, xform)
        # Left (-X)
        self.add_quad_godot((-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz), mat, uv_side, xform)

    def add_lathe(
        self,
        profile_ry: list[tuple[float, float]],
        segs: int,
        mat: bpy.types.Material,
        uv_rect: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
        close_bottom: bool = True,
        close_top: bool = True,
        smooth: bool = True,
    ) -> list[bmesh.types.BMFace]:
        """Revolve a list of (radius, y_godot) points around Godot +Y axis (Blender +Z)."""
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        mi = self._mi(mat)
        rings: list[list[bmesh.types.BMVert]] = []
        y_vals = [p[1] for p in profile_ry]
        y_min, y_span = min(y_vals), max(max(y_vals) - min(y_vals), 1e-5)

        for r, y in profile_ry:
            ring = []
            for s in range(segs):
                a = (s / segs) * math.tau
                gx = math.cos(a) * r
                gz = math.sin(a) * r
                ring.append(self.bm.verts.new(xform @ gvec(gx, y, gz)))
            rings.append(ring)

        faces: list[bmesh.types.BMFace] = []
        for ri in range(len(rings) - 1):
            r_a = rings[ri]
            r_b = rings[ri + 1]
            va = v0 + ((profile_ry[ri][1] - y_min) / y_span) * dv
            vb = v0 + ((profile_ry[ri + 1][1] - y_min) / y_span) * dv
            for s in range(segs):
                sn = (s + 1) % segs
                ua = u0 + (s / segs) * du
                ub = u0 + ((s + 1) / segs) * du
                # Check outward winding around Blender +Z (Godot +Y)
                f = self.bm.faces.new([r_a[s], r_a[sn], r_b[sn], r_b[s]])
                f.material_index = mi
                f.smooth = smooth
                for loop, uv_c in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[self.uv].uv = uv_c
                faces.append(f)

        if close_bottom and profile_ry[0][0] > 1e-5:
            cb = self.bm.verts.new(xform @ gvec(0.0, profile_ry[0][1], 0.0))
            for s in range(segs):
                sn = (s + 1) % segs
                f = self.bm.faces.new([cb, rings[0][sn], rings[0][s]])
                f.material_index = mi
                f.smooth = False
                for loop in f.loops:
                    loop[self.uv].uv = ((u0 + u1) * 0.5, v0 + 0.05 * dv)
                faces.append(f)

        if close_top and profile_ry[-1][0] > 1e-5:
            ct = self.bm.verts.new(xform @ gvec(0.0, profile_ry[-1][1], 0.0))
            for s in range(segs):
                sn = (s + 1) % segs
                f = self.bm.faces.new([ct, rings[-1][s], rings[-1][sn]])
                f.material_index = mi
                f.smooth = False
                for loop in f.loops:
                    loop[self.uv].uv = ((u0 + u1) * 0.5, v1 - 0.05 * dv)
                faces.append(f)

        # Ensure outward normals on closed/revolved parts
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def add_tube(
        self,
        pts_godot: list[tuple[float, float, float]],
        radius: float,
        segs: int,
        mat: bpy.types.Material,
        uv_rect: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
        cap_ends: bool = True,
        smooth: bool = True,
    ) -> list[bmesh.types.BMFace]:
        """Sweep a circular cross-section along a 3D Godot polyline."""
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        mi = self._mi(mat)
        bpts = [xform @ gvec(*p) for p in pts_godot]
        rings: list[list[bmesh.types.BMVert]] = []

        for idx, pt in enumerate(bpts):
            if idx == 0:
                tang = (bpts[1] - bpts[0]).normalized()
            elif idx == len(bpts) - 1:
                tang = (bpts[-1] - bpts[-2]).normalized()
            else:
                tang = (bpts[idx + 1] - bpts[idx - 1]).normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            n1 = tang.cross(ref).normalized()
            n2 = tang.cross(n1).normalized()
            ring = []
            for s in range(segs):
                a = (s / segs) * math.tau
                v_co = pt + (n1 * math.cos(a) + n2 * math.sin(a)) * radius
                ring.append(self.bm.verts.new(v_co))
            rings.append(ring)

        faces: list[bmesh.types.BMFace] = []
        n_r = len(rings) - 1
        for ri in range(n_r):
            va = v0 + (ri / max(1, n_r)) * dv
            vb = v0 + ((ri + 1) / max(1, n_r)) * dv
            for s in range(segs):
                sn = (s + 1) % segs
                ua = u0 + (s / segs) * du
                ub = u0 + ((s + 1) / segs) * du
                f = self.bm.faces.new([rings[ri][s], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][s]])
                f.material_index = mi
                f.smooth = smooth
                for loop, c in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[self.uv].uv = c
                faces.append(f)

        if cap_ends:
            f0 = self.bm.faces.new(list(reversed(rings[0])))
            f0.material_index = mi
            for l in f0.loops:
                l[self.uv].uv = ((u0 + u1) * 0.5, v0)
            f1 = self.bm.faces.new(rings[-1])
            f1.material_index = mi
            for l in f1.loops:
                l[self.uv].uv = ((u0 + u1) * 0.5, v1)
            faces.extend([f0, f1])

        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def add_superellipsoid(
        self,
        radii: tuple[float, float, float],
        e1: float,
        e2: float,
        u_segs: int,
        v_segs: int,
        mat: bpy.types.Material,
        uv_rect: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
        deform_fn=None,
        smooth: bool = True,
    ) -> list[bmesh.types.BMFace]:
        """Organic rounded cushion/pebble/tote/blanket superellipsoid in Godot radii (rx, ry, rz)."""
        rx, ry, rz = radii
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        mi = self._mi(mat)

        def spow(val: float, exp: float) -> float:
            return math.copysign(abs(val) ** exp, val)

        grid: list[list[bmesh.types.BMVert]] = []
        for iv in range(v_segs + 1):
            phi = -math.pi * 0.5 + (iv / v_segs) * math.pi
            cp, sp = math.cos(phi), math.sin(phi)
            ring = []
            for iu in range(u_segs):
                th = (iu / u_segs) * math.tau
                ct, st = math.cos(th), math.sin(th)
                gx = rx * spow(cp, e1) * spow(ct, e2)
                gy = ry * spow(sp, e1)
                gz = rz * spow(cp, e1) * spow(st, e2)
                if deform_fn is not None:
                    gx, gy, gz = deform_fn(gx, gy, gz, iu / u_segs, iv / v_segs)
                ring.append(self.bm.verts.new(xform @ gvec(gx, gy, gz)))
            grid.append(ring)

        faces: list[bmesh.types.BMFace] = []
        for iv in range(v_segs):
            va = v0 + (iv / v_segs) * dv
            vb = v0 + ((iv + 1) / v_segs) * dv
            for iu in range(u_segs):
                iun = (iu + 1) % u_segs
                ua = u0 + (iu / u_segs) * du
                ub = u0 + ((iu + 1) / u_segs) * du
                v_a = grid[iv][iu]
                v_b = grid[iv][iun]
                v_c = grid[iv + 1][iun]
                v_d = grid[iv + 1][iu]
                if iv == 0:
                    verts = [v_a, v_c, v_d]
                    uvs = [(ua, va), (ub, vb), (ua, vb)]
                elif iv == v_segs - 1:
                    verts = [v_a, v_b, v_c]
                    uvs = [(ua, va), (ub, va), (ub, vb)]
                else:
                    verts = [v_a, v_b, v_c, v_d]
                    uvs = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
                try:
                    f = self.bm.faces.new(verts)
                    f.material_index = mi
                    f.smooth = smooth
                    for loop, c in zip(f.loops, uvs):
                        loop[self.uv].uv = c
                    faces.append(f)
                except ValueError:
                    pass
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def add_extruded_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        mat: bpy.types.Material,
        uv_rect: tuple[float, float, float, float],
        xform: Matrix = Matrix.Identity(4),
    ) -> None:
        """Extrude a 2D (gx, gy) silhouette along Godot Z in [-depth/2, +depth/2] (for Euro meeples!)."""
        u0, v0, u1, v1 = uv_rect
        cu, cv = (u0 + u1) * 0.5, (v0 + v1) * 0.5
        mi = self._mi(mat)
        hz = depth * 0.5
        front_vs = [self.bm.verts.new(xform @ gvec(x, y, hz)) for x, y in pts_2d]
        back_vs = [self.bm.verts.new(xform @ gvec(x, y, -hz)) for x, y in pts_2d]
        faces = []
        f_front = self.bm.faces.new(front_vs)
        f_back = self.bm.faces.new(list(reversed(back_vs)))
        faces.extend([f_front, f_back])
        n = len(pts_2d)
        for i in range(n):
            ni = (i + 1) % n
            fs = self.bm.faces.new([front_vs[i], back_vs[i], back_vs[ni], front_vs[ni]])
            faces.append(fs)
        for f in faces:
            f.material_index = mi
            f.smooth = False
            for l in f.loops:
                l[self.uv].uv = (cu, cv)
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)

    def snap_y_min_zero(self) -> float:
        """Shift all vertices along Godot +Y (Blender +Z) so exact y_min = 0.0000."""
        min_z = min(v.co.z for v in self.bm.verts)
        if abs(min_z) > 1e-7:
            for v in self.bm.verts:
                v.co.z -= min_z
        return min_z

    def build_object(self, snap_ground: bool = False) -> bpy.types.Object:
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        if snap_ground:
            self.snap_y_min_zero()
        # Triangulate cleanly so glTF exports crisp MikkTSpace tangents with ZERO warnings!
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])
        mesh = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.mat_list:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# UV RECT CONSTANTS (Matched 1:1 to our 2K/1K PIL Atlases!)
# ---------------------------------------------------------------------------
UV_WALNUT = pil_uv(8, 8, 504, 1016, 1024, 1024)
UV_JOURNAL_COVER = pil_uv(516, 4, 1020, 508, 1024, 1024)
UV_JOURNAL_LEATHER = pil_uv(520, 40, 560, 470, 1024, 1024)
UV_BOOK_PAGES = pil_uv(516, 516, 1020, 848, 1024, 1024)
UV_ESPRESSO = pil_uv(520, 860, 1016, 1016, 1024, 1024)

UV_WAFFLE = pil_uv(4, 4, 508, 1020, 1024, 1024)
UV_ROSE_NYLON = pil_uv(516, 4, 1020, 508, 1024, 1024)
UV_LINEN = pil_uv(516, 516, 1020, 868, 1024, 1024)
UV_CHARCOAL_KNIT = pil_uv(516, 878, 1020, 1020, 1024, 1024)

UV_CERAMIC_FULL = pil_uv(4, 4, 508, 508, 1024, 1024)
UV_CERAMIC_GLAZE = pil_uv(12, 12, 500, 396, 1024, 1024)
UV_ALUMINUM = pil_uv(518, 8, 1018, 268, 1024, 1024)
UV_SPEAKER_GRILLE = pil_uv(542, 282, 994, 488, 1024, 1024)
UV_BRASS = pil_uv(8, 518, 504, 1016, 1024, 1024)
UV_TEA_LIQUID = pil_uv(524, 524, 756, 756, 1024, 1024)
UV_PEN_RESIN = pil_uv(780, 524, 1012, 756, 1024, 1024)
UV_SAND = pil_uv(524, 780, 756, 1012, 1024, 1024)
UV_ROSE_CERAMIC = pil_uv(780, 780, 1012, 892, 1024, 1024)
UV_AMBER_LED = pil_uv(780, 912, 1012, 1012, 1024, 1024)

UV_CORK = pil_uv(1604, 1028, 2028, 1436, 2048, 2048)
UV_CIRCADIAN = pil_uv(16, 1024, 1584, 2004, 2048, 2048, pad=2.0)
UV_LEADERBOARD = pil_uv(1616, 520, 2032, 1004, 2048, 2048, pad=2.0)
UV_TOTE_PATCH = pil_uv(1604, 1776, 2028, 2016, 2048, 2048, pad=2.0)
UV_POLAROIDS = [
    pil_uv(24, 16, 488, 500, 2048, 2048, pad=2.0),
    pil_uv(520, 16, 984, 500, 2048, 2048, pad=2.0),
    pil_uv(1016, 16, 1480, 500, 2048, 2048, pad=2.0),
    pil_uv(1512, 16, 1976, 500, 2048, 2048, pad=2.0),
    pil_uv(16, 520, 400, 1004, 2048, 2048, pad=2.0),
    pil_uv(416, 520, 800, 1004, 2048, 2048, pad=2.0),
    pil_uv(816, 520, 1200, 1004, 2048, 2048, pad=2.0),
    pil_uv(1216, 520, 1600, 1004, 2048, 2048, pad=2.0),
]
UV_MONO_SPINES = [
    pil_uv(1602, 1458, 2030, 1548, 2048, 2048, pad=1.5),
    pil_uv(1602, 1560, 2030, 1650, 2048, 2048, pad=1.5),
    pil_uv(1602, 1662, 2030, 1752, 2048, 2048, pad=1.5),
]

UV_GAME_COVERS = [
    pil_uv(20, 20, 980, 760, 2048, 2048, pad=2.0),
    pil_uv(1020, 20, 1980, 760, 2048, 2048, pad=2.0),
    pil_uv(20, 790, 980, 1530, 2048, 2048, pad=2.0),
]
UV_GAME_SPINES = [
    pil_uv(1020, 800, 1980, 1010, 2048, 2048, pad=2.0),
    pil_uv(1020, 1040, 1980, 1250, 2048, 2048, pad=2.0),
    pil_uv(1020, 1280, 1980, 1490, 2048, 2048, pad=2.0),
]
UV_GAME_BASE_STRIPS = [
    pil_uv(1026, 816, 1074, 994, 2048, 2048, pad=2.0),
    pil_uv(1026, 1056, 1074, 1234, 2048, 2048, pad=2.0),
    pil_uv(1026, 1296, 1074, 1474, 2048, 2048, pad=2.0),
]
UV_DIE_FACES = [pil_uv(24 + i * 194, 1580, 24 + i * 194 + 180, 1760, 2048, 2048, pad=2.0) for i in range(6)]
UV_D20 = pil_uv(1206, 1586, 1454, 1754, 2048, 2048)
UV_MEEPLES = [
    pil_uv(32, 1798, 372, 2016, 2048, 2048),
    pil_uv(408, 1798, 752, 2016, 2048, 2048),
    pil_uv(788, 1798, 1132, 2016, 2048, 2048),
    pil_uv(1168, 1798, 1512, 2016, 2048, 2048),
]
UV_TWINE = pil_uv(1548, 1798, 2012, 2016, 2048, 2048)


# ---------------------------------------------------------------------------
# PROP 1: WallArt_South_PolaroidBoard (0.86 x 0.52 m, back z=-0.020, front +Z)
# ---------------------------------------------------------------------------
def build_wallart_polaroid_board(mats: dict) -> bpy.types.Object:
    pb = PropBuilder(
        "WallArt_South_PolaroidBoard",
        [mats["wallart"], mats["woodleather"], mats["cermetal"], mats["games"]],
    )
    W, H = 0.86, 0.52
    fw = 0.028  # honey-walnut frame border width
    fd = 0.026  # frame depth z in [-0.020, +0.006]
    zc = -0.007

    # 4 Warm Walnut Frame Rails (beveled!)
    pb.add_box((W, fw, fd), mats["woodleather"], UV_WALNUT, gmat((0.0, H * 0.5 - fw * 0.5, zc)), bevel=0.0025)
    pb.add_box((W, fw, fd), mats["woodleather"], UV_WALNUT, gmat((0.0, -H * 0.5 + fw * 0.5, zc)), bevel=0.0025)
    pb.add_box((fw, H - 2 * fw, fd), mats["woodleather"], UV_WALNUT, gmat((-W * 0.5 + fw * 0.5, 0.0, zc)), bevel=0.0025)
    pb.add_box((fw, H - 2 * fw, fd), mats["woodleather"], UV_WALNUT, gmat((W * 0.5 - fw * 0.5, 0.0, zc)), bevel=0.0025)

    # 4 Miniature Brass Corner Frame Pins
    for sx in (-1, 1):
        for sy in (-1, 1):
            pb.add_box(
                (0.007, 0.007, 0.004),
                mats["cermetal"],
                UV_BRASS,
                gmat((sx * (W * 0.5 - fw * 0.5), sy * (H * 0.5 - fw * 0.5), 0.007)),
            )

    # Recessed Natural Cork Backing Panel (front face at z = -0.004)
    iw, ih = W - 2 * fw + 0.004, H - 2 * fw + 0.004
    pb.add_box((iw, ih, 0.012), mats["wallart"], UV_CORK, gmat((0.0, 0.0, -0.010)))
    # Crisp front cork UV quad at z = -0.0038
    pb.add_quad_godot(
        (-iw * 0.5, -ih * 0.5, -0.0035),
        (iw * 0.5, -ih * 0.5, -0.0035),
        (iw * 0.5, ih * 0.5, -0.0035),
        (-iw * 0.5, ih * 0.5, -0.0035),
        mats["wallart"],
        UV_CORK,
    )

    # 2 Gently Sagging Catenary Hemp Twine Strings spanning Left section (x in [-0.395, +0.165])
    x_l, x_r = -0.398, 0.175
    twine_rows = [0.168, -0.042]
    for ty_base in twine_rows:
        pts = []
        n_seg = 14
        for i in range(n_seg + 1):
            t = i / n_seg
            tx = x_l + (x_r - x_l) * t
            sag = -0.018 * (4.0 * t * (1.0 - t))
            pts.append((tx, ty_base + sag, 0.0045))
        pb.add_tube(pts, 0.0017, 6, mats["games"], UV_TWINE, cap_ends=False)
        # Brass eyelet pegs at left and right ends of twine
        for ex in (x_l, x_r):
            pb.add_lathe(
                [(0.0035, 0.0), (0.0035, 0.008), (0.0018, 0.009)],
                8,
                mats["cermetal"],
                UV_BRASS,
                gmat((ex, ty_base, -0.003), pitch_deg=90.0),
            )

    # 8 Crisp Slightly-Angled 3D Instant Polaroid Prints (4 on top twine, 4 on bottom twine!)
    pol_w, pol_h = 0.118, 0.138
    pol_specs = [
        # (idx, x_center, twine_row_idx, roll_deg)
        (0, -0.320, 0, 4.5),
        (1, -0.178, 0, -3.2),
        (2, -0.036, 0, 2.8),
        (3, 0.102, 0, -5.0),
        (4, -0.314, 1, -4.0),
        (5, -0.172, 1, 3.6),
        (6, -0.030, 1, -2.5),
        (7, 0.106, 1, 4.2),
    ]
    for p_idx, px, r_idx, roll_d in pol_specs:
        t = (px - x_l) / (x_r - x_l)
        ty = twine_rows[r_idx] - 0.018 * (4.0 * t * (1.0 - t))
        cy = ty - pol_h * 0.48
        # Slight natural tilt forward at bottom (paper curl lift!)
        xf_p = gmat((px, cy, 0.0065), pitch_deg=-3.0, roll_deg=roll_d)
        # Thin white backing card (1.4mm) + crisp UV front print face
        pb.add_box((pol_w, pol_h, 0.0014), mats["wallart"], UV_POLAROIDS[p_idx], xf_p)
        pb.add_quad_godot(
            (-pol_w * 0.5, -pol_h * 0.5, 0.0009),
            (pol_w * 0.5, -pol_h * 0.5, 0.0009),
            (pol_w * 0.5, pol_h * 0.5, 0.0009),
            (-pol_w * 0.5, pol_h * 0.5, 0.0009),
            mats["wallart"],
            UV_POLAROIDS[p_idx],
            xf_p,
        )
        # Miniature Sculpted Brass Clip pinching top edge onto twine!
        xf_c = gmat((px, ty + 0.004, 0.0085), roll_deg=roll_d * 0.6)
        pb.add_box((0.011, 0.019, 0.0065), mats["cermetal"], UV_BRASS, xf_c, bevel=0.001)
        # Tiny top brass spring loop
        pb.add_box((0.007, 0.009, 0.003), mats["cermetal"], UV_BRASS, gmat((px, ty + 0.016, 0.009), roll_deg=roll_d * 0.6))

    # Pinned "ARCADIA GAME NIGHT LEADERBOARD" Tally Card on right side of corkboard!
    lb_w, lb_h = 0.200, 0.244
    lb_x, lb_y = 0.292, 0.015
    xf_lb = gmat((lb_x, lb_y, 0.0015), roll_deg=-2.2)
    pb.add_box((lb_w, lb_h, 0.0022), mats["wallart"], UV_LEADERBOARD, xf_lb)
    pb.add_quad_godot(
        (-lb_w * 0.5, -lb_h * 0.5, 0.0013),
        (lb_w * 0.5, -lb_h * 0.5, 0.0013),
        (lb_w * 0.5, lb_h * 0.5, 0.0013),
        (-lb_w * 0.5, lb_h * 0.5, 0.0013),
        mats["wallart"],
        UV_LEADERBOARD,
        xf_lb,
    )
    # 2 Brass Pushpins holding top corners of Leaderboard card
    for psx in (-0.072, 0.072):
        pin_pos = xf_lb @ gvec(psx, lb_h * 0.5 - 0.016, 0.002)
        pb.add_lathe(
            [(0.0014, 0.0), (0.0055, 0.004), (0.0042, 0.008), (0.0058, 0.011), (0.001, 0.012)],
            10,
            mats["cermetal"],
            UV_BRASS,
            Matrix.Translation(pin_pos) @ Euler((math.radians(90.0), 0.0, 0.0), "YXZ").to_matrix().to_4x4(),
        )

    return pb.build_object(snap_ground=False)


# ---------------------------------------------------------------------------
# PROP 2: WallArt_North_CircadianPoster (0.64 x 0.40 m, back z=-0.020, front +Z)
# ---------------------------------------------------------------------------
def build_wallart_circadian_poster(mats: dict) -> bpy.types.Object:
    pb = PropBuilder(
        "WallArt_North_CircadianPoster",
        [mats["wallart"], mats["woodleather"], mats["cermetal"]],
    )
    W, H = 0.64, 0.40
    fw = 0.022
    fd = 0.024  # z in [-0.020, +0.004]
    zc = -0.008

    # Sleek Honey-Walnut Gallery Frame
    pb.add_box((W, fw, fd), mats["woodleather"], UV_WALNUT, gmat((0.0, H * 0.5 - fw * 0.5, zc)), bevel=0.002)
    pb.add_box((W, fw, fd), mats["woodleather"], UV_WALNUT, gmat((0.0, -H * 0.5 + fw * 0.5, zc)), bevel=0.002)
    pb.add_box((fw, H - 2 * fw, fd), mats["woodleather"], UV_WALNUT, gmat((-W * 0.5 + fw * 0.5, 0.0, zc)), bevel=0.002)
    pb.add_box((fw, H - 2 * fw, fd), mats["woodleather"], UV_WALNUT, gmat((W * 0.5 - fw * 0.5, 0.0, zc)), bevel=0.002)

    # Solid Backing Board
    iw, ih = W - 2 * fw + 0.004, H - 2 * fw + 0.004
    pb.add_box((iw, ih, 0.010), mats["woodleather"], UV_WALNUT, gmat((0.0, 0.0, -0.013)))

    # Crisp 2K Graphic Print Quad ("SOL CYCLE · MELATONIN & LUX CURVE")
    pw, ph = W - 2 * fw, H - 2 * fw
    pb.add_quad_godot(
        (-pw * 0.5, -ph * 0.5, -0.002),
        (pw * 0.5, -ph * 0.5, -0.002),
        (pw * 0.5, ph * 0.5, -0.002),
        (-pw * 0.5, ph * 0.5, -0.002),
        mats["wallart"],
        UV_CIRCADIAN,
    )
    # Subtle miniature brass corner pins on gallery frame
    for sx in (-1, 1):
        for sy in (-1, 1):
            pb.add_box(
                (0.005, 0.005, 0.0025),
                mats["cermetal"],
                UV_BRASS,
                gmat((sx * (W * 0.5 - fw * 0.5), sy * (H * 0.5 - fw * 0.5), 0.0045)),
            )

    return pb.build_object(snap_ground=False)


# ---------------------------------------------------------------------------
# PROP 3: DeskProp_EuroBoardGames (y_min = 0.0000 EXACT)
# ---------------------------------------------------------------------------
def _meeple_profile(scale: float = 1.0) -> list[tuple[float, float]]:
    """Classic iconic Euro wooden meeple 2D silhouette (centered x, bottom y=0)."""
    pts = [
        (-0.0085, 0.000),
        (-0.0030, 0.000),
        (0.0000, 0.0045),
        (0.0030, 0.000),
        (0.0085, 0.000),
        (0.0058, 0.0085),
        (0.0102, 0.0112),
        (0.0096, 0.0142),
        (0.0038, 0.0148),
        (0.0046, 0.0185),
        (0.0026, 0.0212),
        (-0.0026, 0.0212),
        (-0.0046, 0.0185),
        (-0.0038, 0.0148),
        (-0.0096, 0.0142),
        (-0.0102, 0.0112),
        (-0.0058, 0.0085),
    ]
    return [(x * scale, y * scale) for x, y in pts]


def build_deskprop_euro_boardgames(mats: dict) -> bpy.types.Object:
    pb = PropBuilder(
        "DeskProp_EuroBoardGames",
        [mats["games"], mats["textiles"], mats["woodleather"]],
    )

    # 1. Angled Stack of 3 Illustrated Compact Euro Board-Game Boxes
    #    Each has a recessed base carton + slightly overhanging telescoping lid!
    boxes = [
        # (cover_idx, size_xyz, center_xz, y_bot, yaw_deg)
        (0, (0.244, 0.050, 0.186), (-0.065, -0.015), 0.000, 5.0),
        (1, (0.224, 0.044, 0.170), (-0.060, -0.010), 0.050, -6.5),
        (2, (0.202, 0.038, 0.152), (-0.055, -0.005), 0.094, 10.5),
    ]
    for idx, (bw, bh, bd), (bx, bz), y_bot, yaw in boxes:
        base_h = bh * 0.28
        lid_h = bh * 0.74
        # Base box (slightly inset by 3mm, clean solid-color accent strip — no double spine text!)
        pb.add_printed_box(
            (bw - 0.004, base_h, bd - 0.004),
            mats["games"],
            UV_GAME_BASE_STRIPS[idx],
            UV_GAME_BASE_STRIPS[idx],
            gmat((bx, y_bot + base_h * 0.5, bz), yaw_deg=yaw),
        )
        # Overhanging printed lid with full 2K illustrated cover + crisp side spines
        pb.add_printed_box(
            (bw, lid_h, bd),
            mats["games"],
            UV_GAME_COVERS[idx],
            UV_GAME_SPINES[idx],
            gmat((bx, y_bot + bh - lid_h * 0.5, bz), yaw_deg=yaw),
        )

    # 2. Drawstring Linen Meeple Pouch at (+0.118, 0.0, +0.015)
    pouch_x, pouch_z = 0.118, 0.015

    def pouch_deform(gx, gy, gz, u, v):
        # Flatten bottom to sit flush + organic cloth cinch waist + flared drawstring ruff!
        ang = u * math.tau
        pleat = 1.0 + 0.08 * math.sin(ang * 7.0) * max(0.0, (gy + 0.01) / 0.045)
        if gy < -0.022:
            gy = -0.028 + (gy + 0.022) * 0.35
        return (gx * pleat, gy, gz * pleat)

    # Organic stuffed belly
    pb.add_superellipsoid(
        (0.040, 0.031, 0.038),
        0.72,
        0.85,
        16,
        10,
        mats["textiles"],
        UV_LINEN,
        gmat((pouch_x, 0.028, pouch_z), yaw_deg=18.0),
        deform_fn=pouch_deform,
    )
    # Pleated drawstring collar/ruff flaring open slightly at top
    pb.add_lathe(
        [(0.020, 0.048), (0.016, 0.055), (0.024, 0.068), (0.021, 0.070), (0.013, 0.056)],
        14,
        mats["textiles"],
        UV_LINEN,
        gmat((pouch_x, 0.0, pouch_z), pitch_deg=4.0, roll_deg=-3.0),
        close_bottom=False,
        close_top=False,
    )
    # Braided twine cinch cord + trailing bow loop & wooden toggle beads
    cord_pts = [
        (pouch_x + math.cos(a) * 0.0185, 0.055, pouch_z + math.sin(a) * 0.0185)
        for a in [i / 14.0 * math.tau for i in range(15)]
    ]
    pb.add_tube(cord_pts, 0.0022, 6, mats["games"], UV_TWINE, cap_ends=False)
    tail1 = [(pouch_x + 0.016, 0.055, pouch_z + 0.008), (pouch_x + 0.034, 0.036, pouch_z + 0.024), (pouch_x + 0.046, 0.009, pouch_z + 0.036)]
    tail2 = [(pouch_x + 0.014, 0.054, pouch_z + 0.012), (pouch_x + 0.024, 0.032, pouch_z + 0.034), (pouch_x + 0.030, 0.008, pouch_z + 0.046)]
    pb.add_tube(tail1, 0.0018, 5, mats["games"], UV_TWINE)
    pb.add_tube(tail2, 0.0018, 5, mats["games"], UV_TWINE)
    for tx, ty, tz in [tail1[-1], tail2[-1]]:
        pb.add_superellipsoid((0.005, 0.005, 0.005), 0.9, 0.9, 8, 6, mats["woodleather"], UV_WALNUT, gmat((tx, ty, tz)))

    # 3. Pair of Wooden Polyhedral Dice (Rounded Pip d6 + Sculpted Icosahedral d20!)
    # d6 with distinct pip faces (1..6) at (+0.070, 0.0, +0.118)
    d6_s = 0.018
    xf_d6 = gmat((0.070, d6_s * 0.5, 0.118), yaw_deg=28.0)
    h6 = d6_s * 0.5
    pb.add_quad_godot((-h6, h6, h6), (h6, h6, h6), (h6, h6, -h6), (-h6, h6, -h6), mats["games"], UV_DIE_FACES[5], xf_d6)  # 6 on top
    pb.add_quad_godot((-h6, -h6, -h6), (h6, -h6, -h6), (h6, -h6, h6), (-h6, -h6, h6), mats["games"], UV_DIE_FACES[0], xf_d6)  # 1 bottom
    pb.add_quad_godot((-h6, -h6, h6), (h6, -h6, h6), (h6, h6, h6), (-h6, h6, h6), mats["games"], UV_DIE_FACES[4], xf_d6)  # 5 front
    pb.add_quad_godot((h6, -h6, -h6), (-h6, -h6, -h6), (-h6, h6, -h6), (h6, h6, -h6), mats["games"], UV_DIE_FACES[1], xf_d6)  # 2 back
    pb.add_quad_godot((h6, -h6, h6), (h6, -h6, -h6), (h6, h6, -h6), (h6, h6, h6), mats["games"], UV_DIE_FACES[2], xf_d6)  # 3 right
    pb.add_quad_godot((-h6, -h6, -h6), (-h6, -h6, h6), (-h6, h6, h6), (-h6, h6, -h6), mats["games"], UV_DIE_FACES[3], xf_d6)  # 4 left

    # Sculpted Wooden Icosahedral d20 at (+0.112, 0.011, +0.132)
    ico = bmesh.ops.create_icosphere(pb.bm, subdivisions=1, radius=0.0125)
    ico_verts = ico["verts"]
    ico_faces = list({f for v in ico_verts for f in v.link_faces})
    mi_g = pb._mi(mats["games"])
    u0, v0, u1, v1 = UV_D20
    for f in ico_faces:
        f.material_index = mi_g
        f.smooth = False
        tri_uvs = [(u0, v0), (u1, v0), ((u0 + u1) * 0.5, v1)]
        for l, c in zip(f.loops, tri_uvs):
            l[pb.uv].uv = c
    min_ico_z = min(v.co.z for v in ico_verts)
    bmesh.ops.transform(pb.bm, matrix=gmat((0.112, -min_ico_z, 0.132), yaw_deg=-16.0), verts=ico_verts)

    # 4. Four Tiny Painted Wooden Euro Meeples!
    mp = _meeple_profile(scale=1.18)
    meeple_placements = [
        # Standing terracotta meeple near dice
        (UV_MEEPLES[0], gmat((0.016, 0.0, 0.122), yaw_deg=24.0)),
        # Standing teal meeple beside it
        (UV_MEEPLES[1], gmat((-0.028, 0.0, 0.136), yaw_deg=-34.0)),
        # Playful mustard-gold meeple standing atop "ARCADIA RAIL" box lid (y = 0.132)
        (UV_MEEPLES[2], gmat((-0.014, 0.132, 0.018), yaw_deg=-18.0)),
        # Cream meeple lying casually on its back on the desk
        (UV_MEEPLES[3], gmat((0.044, 0.0055, 0.148), yaw_deg=42.0, pitch_deg=90.0)),
    ]
    for uv_m, xf_m in meeple_placements:
        pb.add_extruded_poly(mp, 0.010, mats["games"], uv_m, xf_m)

    return pb.build_object(snap_ground=True)


# ---------------------------------------------------------------------------
# PROP 4: DeskProp_TeaAndJournal (y_min = 0.0000 EXACT, 100% clear of existing desk items!)
# ---------------------------------------------------------------------------
def build_deskprop_tea_and_journal(mats: dict) -> bpy.types.Object:
    pb = PropBuilder(
        "DeskProp_TeaAndJournal",
        [mats["cermetal"], mats["textiles"], mats["woodleather"], mats["glass"], mats["wallart"]],
    )

    # 1. Cream Waffle Cloth Coaster + Warm Stoneware Speckled Ceramic Tea Mug
    #    Positioned at (+0.174, 0.0, +0.038): clears desk mat (+0.100), existing mug, and right desk edge (+0.240)!
    mx, mz = 0.174, 0.038
    # Softly rounded cream waffle-knit cloth coaster (0.092 x 0.0065 x 0.092 m)
    pb.add_superellipsoid(
        (0.046, 0.0034, 0.046),
        0.38,
        0.26,
        16,
        6,
        mats["textiles"],
        UV_WAFFLE,
        gmat((mx, 0.0034, mz), yaw_deg=6.0),
    )

    # Turned Speckled Stoneware Ceramic Mug resting flush on coaster top (y = 0.0068)
    mug_y0 = 0.0064
    mug_prof = [
        (0.031, 0.000),
        (0.034, 0.004),   # unglazed stoneware foot
        (0.039, 0.014),   # gentle belly swell
        (0.0405, 0.044),
        (0.0395, 0.074),
        (0.0385, 0.086),  # lip outer
        (0.0365, 0.088),  # rounded rim top
        (0.0342, 0.085),  # inner wall
        (0.0335, 0.068),
    ]
    pb.add_lathe(mug_prof, 20, mats["cermetal"], UV_CERAMIC_FULL, gmat((mx, mug_y0, mz)), close_bottom=True, close_top=False)

    # Curved Ceramic C-Loop Handle (angled front-right -42 deg, stays inside coaster/desk!)
    xf_h = gmat((mx, mug_y0, mz), yaw_deg=-42.0)
    h_pts = [
        (0.037, 0.071, 0.0),
        (0.052, 0.070, 0.0),
        (0.058, 0.057, 0.0),
        (0.057, 0.037, 0.0),
        (0.050, 0.023, 0.0),
        (0.037, 0.022, 0.0),
    ]
    pb.add_tube(h_pts, 0.0052, 8, mats["cermetal"], UV_CERAMIC_GLAZE, xf_h, cap_ends=False)

    # Glossy Amber Herbal Tea Liquid Surface inside mug
    pb.add_lathe(
        [(0.0342, 0.072), (0.0342, 0.0745)],
        18,
        mats["cermetal"],
        UV_TEA_LIQUID,
        gmat((mx, mug_y0, mz)),
        close_bottom=False,
        close_top=True,
    )
    # Steeped Tea-Bag String & Tiny Cream Paper Tag draped gracefully over rim!
    tb_pts = [
        (0.014, 0.074, 0.024),
        (0.026, 0.090, 0.027),
        (0.038, 0.084, 0.030),
        (0.043, 0.056, 0.034),
    ]
    pb.add_tube(tb_pts, 0.0009, 5, mats["textiles"], UV_LINEN, gmat((mx, mug_y0, mz)))
    pb.add_box(
        (0.015, 0.018, 0.0014),
        mats["wallart"],
        UV_LEADERBOARD,
        gmat((mx + 0.044, mug_y0 + 0.048, mz + 0.035), yaw_deg=35.0, roll_deg=-8.0),
    )

    # 2. Compact Walnut Analog Desk Timer / Mindfulness Hourglass at (+0.178, 0.0, -0.180)
    hx, hz = 0.178, -0.180
    hg_h = 0.122
    # Bottom turned walnut cap (y: 0.000 -> 0.012)
    pb.add_lathe(
        [(0.035, 0.000), (0.036, 0.004), (0.035, 0.010), (0.032, 0.012)],
        20,
        mats["woodleather"],
        UV_WALNUT,
        gmat((hx, 0.0, hz)),
    )
    # Top turned walnut cap (y: hg_h-0.012 -> hg_h)
    pb.add_lathe(
        [(0.032, hg_h - 0.012), (0.035, hg_h - 0.010), (0.036, hg_h - 0.004), (0.035, hg_h)],
        20,
        mats["woodleather"],
        UV_WALNUT,
        gmat((hx, 0.0, hz)),
    )
    # 3 Slim Satin Brass Structural Pillars connecting top & bottom caps
    for pi in range(3):
        pa = math.radians(pi * 120.0 + 30.0)
        px = hx + math.cos(pa) * 0.0275
        pz = hz + math.sin(pa) * 0.0275
        pb.add_lathe(
            [(0.0022, 0.010), (0.0022, hg_h - 0.010)],
            8,
            mats["cermetal"],
            UV_BRASS,
            gmat((px, 0.0, pz)),
        )
        # Tiny decorative brass collars
        for cy in (0.014, hg_h - 0.014):
            pb.add_lathe(
                [(0.0036, cy - 0.002), (0.0036, cy + 0.002)],
                8,
                mats["cermetal"],
                UV_BRASS,
                gmat((px, 0.0, pz)),
            )

    # Sculpted Martian-Ochre Sand Mounds inside the hourglass (bottom cone + upper half-full reserve + thin falling stream!)
    pb.add_lathe(
        [(0.0195, 0.013), (0.0205, 0.021), (0.014, 0.030), (0.004, 0.039), (0.0008, 0.041)],
        16,
        mats["cermetal"],
        UV_SAND,
        gmat((hx, 0.0, hz)),
    )
    pb.add_lathe(
        [(0.0012, 0.062), (0.009, 0.070), (0.0185, 0.079), (0.0195, 0.084)],
        16,
        mats["cermetal"],
        UV_SAND,
        gmat((hx, 0.0, hz)),
    )
    # Delicate falling sand stream from neck to lower apex
    pb.add_lathe(
        [(0.0009, 0.040), (0.0009, 0.062)],
        6,
        mats["cermetal"],
        UV_SAND,
        gmat((hx, 0.0, hz)),
        close_bottom=False,
        close_top=False,
    )
    # Waisted Borosilicate Glass Ampoule (Material #6: Mat_Elena_Glass)
    glass_prof = [
        (0.019, 0.011),
        (0.0225, 0.022),
        (0.0215, 0.036),
        (0.0125, 0.050),
        (0.0038, 0.061),  # hourglass pinch waist!
        (0.0125, 0.072),
        (0.0215, 0.086),
        (0.0225, 0.100),
        (0.019, 0.111),
    ]
    pb.add_lathe(
        glass_prof,
        20,
        mats["glass"],
        (0.1, 0.1, 0.9, 0.9),
        gmat((hx, 0.0, hz)),
        close_bottom=False,
        close_top=False,
    )

    # 3. Leather-Bound Qualitative Crew-Morale Field Journal + Fountain Pen at (+0.168, 0.0, +0.205)
    jx, jz = 0.168, 0.205
    jw, jh, jd = 0.118, 0.022, 0.178
    xf_j = gmat((jx, 0.0, jz), yaw_deg=-5.0)

    # Bottom leather board
    pb.add_box((jw, 0.0032, jd), mats["woodleather"], UV_JOURNAL_LEATHER, xf_j @ gmat((0.0, 0.0016, 0.0)), bevel=0.0008)
    # Recessed cream archival page block
    pb.add_box((jw - 0.008, jh - 0.0064, jd - 0.008), mats["woodleather"], UV_BOOK_PAGES, xf_j @ gmat((0.002, jh * 0.5, 0.0)))
    # Top leather board with gold-stamped "FIELD JOURNAL · CREW MORALE" cover!
    pb.add_box((jw, 0.0032, jd), mats["woodleather"], UV_JOURNAL_LEATHER, xf_j @ gmat((0.0, jh - 0.0016, 0.0)), bevel=0.0008)
    pb.add_quad_godot(
        (-jw * 0.48, jh + 0.0002, jd * 0.48),
        (jw * 0.48, jh + 0.0002, jd * 0.48),
        (jw * 0.48, jh + 0.0002, -jd * 0.48),
        (-jw * 0.48, jh + 0.0002, -jd * 0.48),
        mats["woodleather"],
        UV_JOURNAL_COVER,
        xf_j,
    )
    # Rounded leather spine on left (-X) edge
    pb.add_box((0.006, jh, jd), mats["woodleather"], UV_JOURNAL_LEATHER, xf_j @ gmat((-jw * 0.5 + 0.002, jh * 0.5, 0.0)), bevel=0.0025, smooth=True)
    # Espresso elastic closure band wrapped vertically near right edge
    pb.add_box((0.009, jh + 0.0024, jd + 0.0025), mats["woodleather"], UV_ESPRESSO, xf_j @ gmat((jw * 0.34, jh * 0.5, 0.0)))
    # Peeking dusty-rose satin ribbon bookmark at bottom edge
    pb.add_box((0.007, 0.0015, 0.036), mats["textiles"], UV_ROSE_NYLON, xf_j @ gmat((-0.010, 0.004, jd * 0.5 + 0.014), yaw_deg=14.0))

    # Sculpted Burgundy-Resin & Gold-Nib Fountain Pen resting cleanly along right margin of journal!
    xf_pen = xf_j @ gmat((0.036, jh + 0.0062, 0.014), yaw_deg=-9.0, pitch_deg=90.0)
    pen_prof = [
        (0.0012, -0.068),  # tail finial
        (0.0048, -0.060),
        (0.0058, -0.025),  # barrel
        (0.0060, 0.024),   # cap collar
        (0.0048, 0.042),   # grip section
        (0.0038, 0.050),
    ]
    pb.add_lathe(pen_prof, 12, mats["cermetal"], UV_PEN_RESIN, xf_pen)
    # Gold brass center band + sculpted tapered fountain pen nib!
    pb.add_lathe([(0.0063, 0.018), (0.0063, 0.024)], 12, mats["cermetal"], UV_BRASS, xf_pen)
    pb.add_lathe([(0.0036, 0.050), (0.0026, 0.059), (0.0005, 0.069)], 10, mats["cermetal"], UV_BRASS, xf_pen)
    # Sleek brass pocket clip along barrel
    pb.add_box((0.0022, 0.036, 0.0025), mats["cermetal"], UV_BRASS, xf_pen @ gmat((0.0, -0.032, 0.0065)))

    return pb.build_object(snap_ground=True)


# ---------------------------------------------------------------------------
# PROP 5: Caddy_ThrowBlanketAndTote (y_min = 0.0000 EXACT, South-wall bench only!)
# ---------------------------------------------------------------------------
def build_caddy_blanket_and_tote(mats: dict) -> bpy.types.Object:
    pb = PropBuilder(
        "Caddy_ThrowBlanketAndTote",
        [mats["textiles"], mats["cermetal"], mats["wallart"]],
    )

    # 1. Neatly Folded Sculpted Cream Waffle-Knit Spare Lap Blanket (left side x = -0.145)
    bx, bz = -0.145, 0.005
    layer_h = 0.040
    for li in range(3):
        ly = layer_h * 0.5 + li * (layer_h * 0.94)
        yaw_l = (li - 1) * 2.4
        rx_l = 0.162 - li * 0.004
        rz_l = 0.122 - li * 0.003

        def cloth_deform(gx, gy, gz, u, v, seed=li):
            # Soft gravity pillowing + subtle organic folds along fabric surface
            ripple = 0.0028 * math.sin(gx * 28.0 + seed * 1.7) * math.cos(gz * 24.0 - seed)
            if seed == 0 and gy < -0.014:
                gy = -0.019 + (gy + 0.014) * 0.25  # sit flat on bench
            return (gx, gy + ripple, gz)

        pb.add_superellipsoid(
            (rx_l, layer_h * 0.52, rz_l),
            0.46,
            0.34,
            20,
            10,
            mats["textiles"],
            UV_WAFFLE,
            gmat((bx, ly, bz), yaw_deg=yaw_l),
            deform_fn=cloth_deform,
        )

    # Sculpted Rounded Fold-Over U-Bends linking layers (right fold between L0->L1, left fold between L1->L2)
    pb.add_superellipsoid(
        (0.022, 0.036, 0.118),
        0.55,
        0.45,
        12,
        8,
        mats["textiles"],
        UV_WAFFLE,
        gmat((bx + 0.156, 0.038, bz), yaw_deg=1.0),
    )
    pb.add_superellipsoid(
        (0.021, 0.035, 0.114),
        0.55,
        0.45,
        12,
        8,
        mats["textiles"],
        UV_WAFFLE,
        gmat((bx - 0.152, 0.074, bz), yaw_deg=-1.5),
    )
    # Soft woven blanket binding trim / subtle tucked fringe knots along front edge of top fold
    for fi in range(7):
        fx = bx - 0.12 + fi * 0.040
        pb.add_tube(
            [(fx, 0.104, bz + 0.116), (fx + 0.004, 0.088, bz + 0.128), (fx + 0.002, 0.072, bz + 0.130)],
            0.0032,
            5,
            mats["textiles"],
            UV_LINEN,
        )

    # 2. Zippered Dusty Rose-Clay Ballistic Nylon Game-Night Travel Pouch (right side x = +0.185)
    tx, tz = 0.185, 0.010
    xf_t = gmat((tx, 0.0, tz), yaw_deg=-8.0)

    def tote_deform(gx, gy, gz, u, v):
        # Slightly wider base tapering subtly toward zippered top + flat base contact
        taper = 1.0 - 0.10 * max(0.0, (gy + 0.04) / 0.12)
        if gy < -0.056:
            gy = -0.066 + (gy + 0.056) * 0.25
        return (gx * taper, gy, gz * taper)

    pb.add_superellipsoid(
        (0.124, 0.068, 0.082),
        0.38,
        0.32,
        20,
        12,
        mats["textiles"],
        UV_ROSE_NYLON,
        xf_t @ gmat((0.0, 0.066, 0.0)),
        deform_fn=tote_deform,
    )
    # Charcoal zipper welt track running cleanly along top ridge
    pb.add_box((0.222, 0.008, 0.016), mats["textiles"], UV_CHARCOAL_KNIT, xf_t @ gmat((0.0, 0.133, 0.0)), bevel=0.002)
    # Twin Miniature Brass Zipper Pulls meeting near center-right
    for zx, ang in [(-0.010, -28.0), (0.016, 22.0)]:
        pb.add_box((0.009, 0.006, 0.009), mats["cermetal"], UV_BRASS, xf_t @ gmat((zx, 0.139, 0.0)))
        pb.add_box(
            (0.018, 0.003, 0.008),
            mats["cermetal"],
            UV_BRASS,
            xf_t @ gmat((zx + (0.010 if zx > 0 else -0.010), 0.137, 0.006), roll_deg=ang),
        )
    # Twin Cream Webbing Carry Straps arched cleanly on front & back faces
    for sz in (-0.056, 0.056):
        strap_pts = [
            (-0.058, 0.092, sz),
            (-0.056, 0.134, sz * 0.92),
            (-0.036, 0.166, sz * 0.72),
            (0.000, 0.176, sz * 0.64),
            (0.036, 0.166, sz * 0.72),
            (0.056, 0.134, sz * 0.92),
            (0.058, 0.092, sz),
        ]
        pb.add_tube(strap_pts, 0.0068, 6, mats["textiles"], UV_LINEN, xf_t)

    # Front Exterior Slip Pocket + Stitched "GAME NIGHT KIT · H3" Woven Patch!
    pb.add_box((0.168, 0.078, 0.012), mats["textiles"], UV_ROSE_NYLON, xf_t @ gmat((0.0, 0.054, 0.076)), bevel=0.004)
    pb.add_box((0.170, 0.006, 0.014), mats["textiles"], UV_CHARCOAL_KNIT, xf_t @ gmat((0.0, 0.093, 0.076)))
    # Crisp printed patch quad on front pocket
    pw, ph = 0.092, 0.052
    pb.add_quad_godot(
        (-pw * 0.5, 0.056 - ph * 0.5, 0.0835),
        (pw * 0.5, 0.056 - ph * 0.5, 0.0835),
        (pw * 0.5, 0.056 + ph * 0.5, 0.0835),
        (-pw * 0.5, 0.056 + ph * 0.5, 0.0835),
        mats["wallart"],
        UV_TOTE_PATCH,
        xf_t,
    )

    return pb.build_object(snap_ground=True)


# ---------------------------------------------------------------------------
# PROP 6: ShelfTop_SleepMaskAndAudio (y_min = 0.0000 EXACT, bookcase top!)
# ---------------------------------------------------------------------------
def build_shelftop_sleepmask_and_audio(mats: dict) -> bpy.types.Object:
    pb = PropBuilder(
        "ShelfTop_SleepMaskAndAudio",
        [mats["cermetal"], mats["textiles"], mats["woodleather"], mats["wallart"]],
    )

    # 1. Stack of 3 Hardcover Behavioral-Psychology Monographs (left side x = -0.195)
    #    Crisp 2K printed cloth spines face +Z (visible from the room!)
    books = [
        # (spine_idx, size_xyz, y_bot, yaw_deg, cloth_uv)
        (0, (0.236, 0.038, 0.168), 0.000, 3.0, UV_CHARCOAL_KNIT),
        (1, (0.222, 0.034, 0.158), 0.038, -4.5, UV_ROSE_NYLON),
        (2, (0.208, 0.030, 0.148), 0.072, 6.0, UV_LINEN),
    ]
    bx, bz = -0.195, 0.010
    for s_idx, (bw, bh, bd), y_b, yaw, cloth_uv in books:
        xf_b = gmat((bx, y_b, bz), yaw_deg=yaw)
        # Top & bottom hardcover boards
        pb.add_box((bw, 0.0038, bd), mats["textiles"], cloth_uv, xf_b @ gmat((0.0, 0.0019, 0.0)), bevel=0.0008)
        pb.add_box((bw, 0.0038, bd), mats["textiles"], cloth_uv, xf_b @ gmat((0.0, bh - 0.0019, 0.0)), bevel=0.0008)
        # Recessed cream paper page block
        pb.add_box((bw - 0.008, bh - 0.0076, bd - 0.008), mats["woodleather"], UV_BOOK_PAGES, xf_b @ gmat((0.0, bh * 0.5, -0.002)))
        # Spine strip facing +Z + crisp UV titled banner!
        pb.add_box((bw, bh, 0.006), mats["textiles"], cloth_uv, xf_b @ gmat((0.0, bh * 0.5, bd * 0.5 - 0.002)), bevel=0.002)
        pb.add_quad_godot(
            (-bw * 0.48, 0.002, bd * 0.5 + 0.0016),
            (bw * 0.48, 0.002, bd * 0.5 + 0.0016),
            (bw * 0.48, bh - 0.002, bd * 0.5 + 0.0016),
            (-bw * 0.48, bh - 0.002, bd * 0.5 + 0.0016),
            mats["wallart"],
            UV_MONO_SPINES[s_idx],
            xf_b,
        )

    # 2. Small Ceramic Pebble Sculpture (center-front x = +0.012, z = +0.045)
    #    Minimalist balanced zen stack of 3 speckled stoneware stones on walnut disc plinth!
    px, pz = 0.012, 0.045
    pb.add_lathe(
        [(0.056, 0.000), (0.057, 0.005), (0.054, 0.011)],
        20,
        mats["woodleather"],
        UV_WALNUT,
        gmat((px, 0.0, pz)),
    )
    # Bottom large warm speckled stoneware pebble
    pb.add_superellipsoid(
        (0.046, 0.022, 0.037),
        0.92,
        0.94,
        18,
        10,
        mats["cermetal"],
        UV_CERAMIC_GLAZE,
        gmat((px - 0.002, 0.031, pz), yaw_deg=14.0, roll_deg=-2.0),
    )
    # Middle dusty-rose glazed ceramic pebble
    pb.add_superellipsoid(
        (0.035, 0.018, 0.029),
        0.94,
        0.90,
        16,
        10,
        mats["cermetal"],
        UV_ROSE_CERAMIC,
        gmat((px + 0.005, 0.068, pz - 0.003), yaw_deg=-22.0, roll_deg=4.0),
    )
    # Top small speckled cream balancing pebble
    pb.add_superellipsoid(
        (0.023, 0.014, 0.019),
        0.95,
        0.95,
        14,
        8,
        mats["cermetal"],
        UV_CERAMIC_GLAZE,
        gmat((px - 0.003, 0.097, pz + 0.002), yaw_deg=32.0, roll_deg=-5.0),
    )

    # 3. Sleek Brushed-Aluminum White-Noise / Acoustic Sleep-Band Dock (right side x = +0.205)
    dx, dz = 0.205, 0.015
    xf_d = gmat((dx, 0.0, dz), yaw_deg=-10.0)
    # Dark elastomer non-slip base foot
    pb.add_box((0.208, 0.006, 0.118), mats["textiles"], UV_CHARCOAL_KNIT, xf_d @ gmat((0.0, 0.003, 0.0)), bevel=0.002)
    # Sleek chamfered brushed-aluminum acoustic body
    pb.add_box((0.214, 0.056, 0.122), mats["cermetal"], UV_ALUMINUM, xf_d @ gmat((0.0, 0.034, 0.0)), bevel=0.009, bevel_segs=2, smooth=True)
    # Curved anodized aluminum charging cradle arch rising from rear-center
    pb.add_superellipsoid(
        (0.088, 0.044, 0.036),
        0.58,
        0.44,
        18,
        10,
        mats["cermetal"],
        UV_ALUMINUM,
        xf_d @ gmat((0.0, 0.068, -0.012)),
    )
    # Micro-perforated acoustic speaker grille face on front (+Z) of dock
    gw, gh = 0.172, 0.034
    pb.add_quad_godot(
        (-gw * 0.5, 0.036 - gh * 0.5, 0.0622),
        (gw * 0.5, 0.036 - gh * 0.5, 0.0622),
        (gw * 0.5, 0.036 + gh * 0.5, 0.0622),
        (-gw * 0.5, 0.036 + gh * 0.5, 0.0622),
        mats["cermetal"],
        UV_SPEAKER_GRILLE,
        xf_d,
    )
    # Subtle warm-amber power/sleep status indicator strip + brushed brass volume dial
    pb.add_box((0.022, 0.0032, 0.002), mats["cermetal"], UV_AMBER_LED, xf_d @ gmat((0.0, 0.013, 0.0622)))
    pb.add_lathe(
        [(0.013, 0.062), (0.013, 0.072), (0.011, 0.074)],
        16,
        mats["cermetal"],
        UV_BRASS,
        xf_d @ gmat((0.076, 0.0, 0.034)),
    )

    # Sculpted Soft Acoustic Sleep-Mask / Headband Draped Cleanly Over the Cradle!
    band_pts = []
    n_b = 18
    for i in range(n_b + 1):
        a = math.radians(-15.0 + (i / n_b) * 210.0)
        bx_p = math.cos(a) * 0.094
        by_p = 0.066 + math.sin(a) * 0.056
        bz_p = -0.012 + math.sin(a * 2.0) * 0.006
        band_pts.append((bx_p, max(0.058, by_p), bz_p))
    pb.add_tube(band_pts, 0.013, 10, mats["textiles"], UV_ROSE_NYLON, xf_d)
    # Soft cushioned eye-mask front pad resting across front of headband arch
    pb.add_superellipsoid(
        (0.074, 0.024, 0.018),
        0.55,
        0.48,
        16,
        8,
        mats["textiles"],
        UV_CHARCOAL_KNIT,
        xf_d @ gmat((0.0, 0.118, 0.006), pitch_deg=-18.0),
    )

    return pb.build_object(snap_ground=True)


# ---------------------------------------------------------------------------
# MAIN BUILD, AUDIT & GLB EXPORT
# ---------------------------------------------------------------------------
def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    mats = build_materials()

    objs = [
        (build_wallart_polaroid_board(mats), False),
        (build_wallart_circadian_poster(mats), False),
        (build_deskprop_euro_boardgames(mats), True),
        (build_deskprop_tea_and_journal(mats), True),
        (build_caddy_blanket_and_tote(mats), True),
        (build_shelftop_sleepmask_and_audio(mats), True),
    ]

    # Audit exact triangle count, material budget, and Godot-space AABBs!
    total_tris = 0
    used_mats: set[str] = set()
    print("=" * 82)
    print("H3 B1 — DR. ELENA REYES HERO PROP PACK AUDIT")
    print("=" * 82)
    for obj, is_resting in objs:
        me = obj.data
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        total_tris += tris
        # Convert Blender vertex coords -> Godot coords (gx=bx, gy=bz, gz=-by)
        g_xs = [v.co.x for v in me.vertices]
        g_ys = [v.co.z for v in me.vertices]
        g_zs = [-v.co.y for v in me.vertices]
        bmin = (min(g_xs), min(g_ys), min(g_zs))
        bmax = (max(g_xs), max(g_ys), max(g_zs))
        size = (bmax[0] - bmin[0], bmax[1] - bmin[1], bmax[2] - bmin[2])
        obj_mats = set()
        for poly in me.polygons:
            if poly.material_index < len(me.materials) and me.materials[poly.material_index]:
                nm = me.materials[poly.material_index].name
                used_mats.add(nm)
                obj_mats.add(nm)
        print(
            f"  {obj.name:<30s} | {tris:>5,d} tris | size=({size[0]:.3f}, {size[1]:.3f}, {size[2]:.3f}) m "
            f"| y=[{bmin[1]:+.4f}, {bmax[1]:+.4f}] z=[{bmin[2]:+.4f}, {bmax[2]:+.4f}]"
        )
        if is_resting:
            assert abs(bmin[1]) < 1e-4, f"{obj.name} y_min={bmin[1]} != 0.0!"

    print("-" * 82)
    print(f"  TOTAL TRIS      : {total_tris:,d} / 12,000 budget")
    print(f"  USED MATERIALS  : {len(used_mats)} / 6 budget -> {sorted(used_mats)}")
    print("=" * 82)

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
    sz_mb = os.path.getsize(OUT_GLB) / (1024.0 * 1024.0)
    print(f"[H3_B1_ELENA] Exported GLB -> {OUT_GLB} ({sz_mb:.2f} MB)")


if __name__ == "__main__":
    main()
