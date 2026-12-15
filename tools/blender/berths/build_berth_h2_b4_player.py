"""
Pure-Gemini-Neon AAA Bedroom Hero Prop Pack Builder for H2 B4 (THE PLAYER'S QUARTERS).
TIST Controlled-Environment Agronomist (Hab 2, Berth 4, East Berth, in_dir = -1.0).

Zero AI image generation — 100% procedural 2K PIL + NumPy PBR textures + Blender 5.3.1
sculpted geometry, exported as a tight single-pack glTF binary (.glb):
  - Output GLB: game/assets/props/berths/berth_h2_b4_player_props.glb
  - Budget: <= 12,000 tris total, <= 6 PBR materials, 0 extra shadow-casting lights.

Hero Props (exact node names):
  1. WallArt_South_HarlanSOPCard   (0.84 x 0.48 m, front face +Z_gd / -Y_bl, origin centered)
  2. WallArt_North_BotanicalPress  (0.60 x 0.42 m, front face +Z_gd / -Y_bl, origin centered)
  3. DeskProp_TISTMugAndLogbook    (resting flush y_min = 0.0)
  4. DeskProp_SeedTinAndMagnifier  (resting flush y_min = 0.0)
  5. Caddy_FlightKitAndSlippers    (resting flush y_min = 0.0)
  6. ShelfTop_HydroManualsAndGlobe (resting flush y_min = 0.0)

Usage:
  blender --background --python tools/blender/berths/build_berth_h2_b4_player.py
  (Automatically invokes system `py` with `--gen-textures-only` if PIL is not bundled in Blender.)
"""

import math
import os
import subprocess
import sys

SCRIPT_PATH = os.path.abspath(__file__)
SCRIPT_DIR = os.path.dirname(SCRIPT_PATH)
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_GLB = os.path.join(
    REPO_ROOT, "game", "assets", "props", "berths", "berth_h2_b4_player_props.glb"
)
DEFAULT_TEX_DIR = (
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6"
    r"\scratch\berths_qa\h2_b4_player\textures"
)

# ---------------------------------------------------------------------------
# ATLAS LAYOUT CONSTANTS (2048 x 2048, pixel coords top-left origin)
# ---------------------------------------------------------------------------
ATLAS_SZ = 2048
UV_RECTS = {
    "harlan_sop":     (16,   16,   1088, 764),   # 1072 x 748
    "botanical":      (16,   784,  1088, 1484),  # 1072 x 700
    "mars_globe":     (16,   1504, 1088, 2032),  # 1072 x 528 (2.03:1 equirect)
    "boarding_pass":  (1108, 16,   2032, 436),   # 924 x 420
    "tist_seal":      (1108, 456,  1508, 856),   # 400 x 400
    "flight_tag":     (1528, 456,  2032, 656),   # 504 x 200
    "sticky_note":    (1528, 676,  1770, 856),   # 242 x 180
    "regolith_label": (1786, 676,  2032, 856),   # 246 x 180
    "open_notebook":  (1108, 876,  2032, 1396),  # 924 x 520
    "seed_tin_lid":   (1108, 1416, 1620, 1720),  # 512 x 304
    "mug_wrap":       (1108, 1740, 1620, 2032),  # 512 x 292
    "book1_spine":    (1640, 1416, 1760, 2032),  # 120 x 616
    "book2_spine":    (1776, 1416, 1896, 2032),  # 120 x 616
    "book3_spine":    (1912, 1416, 2032, 1780),  # 120 x 364
    "vial_lettuce":   (1912, 1800, 2032, 1872),  # 120 x 72
    "vial_tomato":    (1912, 1880, 2032, 1952),  # 120 x 72
    "vial_potato":    (1912, 1960, 2032, 2032),  # 120 x 72
}


# ===========================================================================
# PART 1: PURE-PYTHON 2K PIL + NUMPY PBR TEXTURE GENERATOR
# ===========================================================================

def _load_font(name: str, size: int):
    from PIL import ImageFont
    fonts_dir = r"C:\Windows\Fonts"
    candidates = [
        os.path.join(fonts_dir, name),
        os.path.join(fonts_dir, "arialbd.ttf"),
        os.path.join(fonts_dir, "arial.ttf"),
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _height_to_normal(h: "np.ndarray", strength: float = 2.0) -> "np.ndarray":
    """Convert float32 heightmap [0..1] to OpenGL tangent-space RGB normal map uint8."""
    import numpy as np
    gx = np.zeros_like(h)
    gy = np.zeros_like(h)
    gx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) * 0.5 * strength
    gy[1:-1, :] = (h[2:, :] - h[:-2, :]) * 0.5 * strength
    # OpenGL normal: +X right, +Y up (top-down image dy inverted -> +gy)
    nx = -gx
    ny = gy
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    out = np.empty((h.shape[0], h.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def _fbm2d(h_sz: int, w_sz: int, seed: int = 42, octaves: int = 4, base_grid: int = 8):
    """Fast deterministic tileable-ish 2D fractional Brownian motion in numpy."""
    import numpy as np
    rng = np.random.default_rng(seed)
    acc = np.zeros((h_sz, w_sz), dtype=np.float32)
    amp = 0.5
    tot = 0.0
    for o in range(octaves):
        gy = max(2, base_grid * (2 ** o))
        gx = max(2, int(round(gy * (w_sz / float(h_sz)))))
        grid = rng.random((gy + 1, gx + 1), dtype=np.float32)
        grid[-1, :] = grid[0, :]
        grid[:, -1] = grid[:, 0]
        ys = np.linspace(0, gy - 1e-4, h_sz, dtype=np.float32)
        xs = np.linspace(0, gx - 1e-4, w_sz, dtype=np.float32)
        iy = ys.astype(np.int32)
        ix = xs.astype(np.int32)
        fy = ys - iy
        fx = xs - ix
        uy = fy * fy * (3.0 - 2.0 * fy)
        ux = fx * fx * (3.0 - 2.0 * fx)
        v00 = grid[iy[:, None], ix[None, :]]
        v10 = grid[iy[:, None], ix[None, :] + 1]
        v01 = grid[iy[:, None] + 1, ix[None, :]]
        v11 = grid[iy[:, None] + 1, ix[None, :] + 1]
        vx0 = v00 + (v10 - v00) * ux[None, :]
        vx1 = v01 + (v11 - v01) * ux[None, :]
        acc += (vx0 + (vx1 - vx0) * uy[:, None]) * amp
        tot += amp
        amp *= 0.5
    return acc / max(tot, 1e-6)


def _draw_oak_leaf(draw, cx, cy, scale, angle_deg, fill_rgb, vein_rgb, edge_rgb):
    """Draw a delicate botanical pressed white-oak (Quercus alba) leaf with lobed outline & veins."""
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def xform(lx, ly):
        return (cx + (lx * ca - ly * sa) * scale, cy + (lx * sa + ly * ca) * scale)

    # Lobed oak silhouette in local coords: petiole at (0, +1.05), apex at (0, -1.0)
    right_profile = [
        (0.015, 0.96), (0.04, 0.72), (0.14, 0.62), (0.28, 0.56), (0.20, 0.44),
        (0.46, 0.34), (0.50, 0.22), (0.28, 0.14), (0.58, -0.02), (0.56, -0.16),
        (0.30, -0.22), (0.50, -0.40), (0.44, -0.54), (0.22, -0.58),
        (0.32, -0.74), (0.22, -0.86), (0.09, -0.84), (0.04, -0.96), (0.0, -1.02),
    ]
    left_profile = [(-x, y) for (x, y) in reversed(right_profile[:-1])]
    # Smooth subdivision via Chaikin corner-cutting (2 passes)
    pts = right_profile + left_profile
    for _ in range(2):
        npts = []
        n = len(pts)
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            npts.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            npts.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        pts = npts

    poly = [xform(x, y) for (x, y) in pts]
    # Soft drop shadow on herbarium paper
    sh_poly = [(px + 4, py + 5) for (px, py) in poly]
    draw.polygon(sh_poly, fill=(214, 206, 190))
    draw.polygon(poly, fill=fill_rgb, outline=edge_rgb)

    # Petiole stem + primary midrib
    stem = [xform(0.0, 1.24), xform(0.01, 0.90), xform(0.0, 0.20), xform(0.0, -0.94)]
    draw.line(stem, fill=vein_rgb, width=max(2, int(scale * 0.022)))

    # Lateral veins reaching into every oak lobe
    vein_targets = [
        (0.0, 0.62, 0.24, 0.54), (0.0, 0.62, -0.24, 0.54),
        (0.0, 0.34, 0.44, 0.26), (0.0, 0.34, -0.44, 0.26),
        (0.0, 0.04, 0.52, -0.09), (0.0, 0.04, -0.52, -0.09),
        (0.0, -0.28, 0.44, -0.46), (0.0, -0.28, -0.44, -0.46),
        (0.0, -0.60, 0.26, -0.78), (0.0, -0.60, -0.26, -0.78),
    ]
    for x0, y0, x1, y1 in vein_targets:
        mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5 + 0.03
        draw.line([xform(x0, y0), xform(mx, my), xform(x1, y1)], fill=vein_rgb, width=max(1, int(scale * 0.011)))


def _draw_buttercrunch_leaf(draw, cx, cy, scale, angle_deg):
    """Draw a pressed Buttercrunch lettuce (Lactuca sativa) leaf with ruffled margin & pale branching veins."""
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def xform(lx, ly):
        return (cx + (lx * ca - ly * sa) * scale, cy + (lx * sa + ly * ca) * scale)

    pts = []
    n = 72
    for i in range(n):
        t = (i / float(n)) * 2.0 * math.pi
        # Broad obovate butterhead lettuce silhouette with gentle ruffled margin
        ct = math.cos(t)
        st = math.sin(t)
        # Wider near upper third (-Y), tapered toward petiole (+Y)
        base_r = 0.68 - 0.22 * st
        if st > 0.4:
            base_r *= max(0.22, 1.0 - (st - 0.4) * 1.05)
        ruffle = 0.055 * math.sin(11.0 * t + 0.4) + 0.028 * math.cos(19.0 * t)
        rx = (base_r + ruffle) * ct * 0.86
        ry = st * 0.96 + ruffle * 0.35 * st
        pts.append((rx, ry))

    poly = [xform(x, y) for (x, y) in pts]
    sh_poly = [(px + 4, py + 5) for (px, py) in poly]
    draw.polygon(sh_poly, fill=(214, 206, 190))
    draw.polygon(poly, fill=(76, 118, 64), outline=(44, 76, 38))

    # Inner lighter chlorophyll lamina highlight
    inner = [xform(x * 0.78, y * 0.78 + 0.06) for (x, y) in pts]
    draw.polygon(inner, fill=(96, 138, 76))

    # Crisp pale-cream lettuce midrib (signature of Buttercrunch!)
    for w_frac, col in [(0.048, (186, 198, 146)), (0.026, (214, 222, 182))]:
        rib = [xform(0.0, 0.98), xform(-0.01, 0.35), xform(0.01, -0.30), xform(0.0, -0.78)]
        draw.line(rib, fill=col, width=max(2, int(scale * w_frac)))

    # Reticulate lateral veins
    for side in (-1.0, 1.0):
        for y0, y1, xr in [
            (0.62, 0.28, 0.38), (0.36, -0.02, 0.50), (0.10, -0.32, 0.54),
            (-0.18, -0.58, 0.44), (-0.44, -0.76, 0.26),
        ]:
            p0 = xform(0.0, y0)
            pm = xform(side * xr * 0.58, (y0 + y1) * 0.52)
            p1 = xform(side * xr, y1)
            draw.line([p0, pm, p1], fill=(176, 194, 138), width=max(1, int(scale * 0.012)))
            p2 = xform(side * xr * 0.88, y1 - 0.10)
            draw.line([pm, p2], fill=(154, 176, 118), width=1)


def generate_all_textures(tex_dir: str) -> dict:
    """Generate all 4 high-resolution PBR texture sets via PIL + NumPy."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    os.makedirs(tex_dir, exist_ok=True)
    paths = {}

    # -----------------------------------------------------------------------
    # 1. HERO PRINT ATLAS (2048 x 2048) — Albedo + ORM + Normal
    # Calibrated PBR paper albedo (~218-226 sRGB) so typography stays razor-sharp under Forward+ ACES!
    # -----------------------------------------------------------------------
    alb = Image.new("RGB", (ATLAS_SZ, ATLAS_SZ), (214, 208, 194))
    draw = ImageDraw.Draw(alb)
    # ORM arrays: R=AO, G=Roughness, B=Metallic
    ao_arr = np.full((ATLAS_SZ, ATLAS_SZ), 255, dtype=np.uint8)
    rough_arr = np.full((ATLAS_SZ, ATLAS_SZ), 196, dtype=np.uint8)  # default 0.77 matte paper
    metal_arr = np.zeros((ATLAS_SZ, ATLAS_SZ), dtype=np.uint8)
    h_arr = np.full((ATLAS_SZ, ATLAS_SZ), 0.5, dtype=np.float32)

    # Subtle archival paper micro-grain across base height
    grain = _fbm2d(ATLAS_SZ, ATLAS_SZ, seed=101, octaves=3, base_grid=64)
    h_arr += (grain - 0.5) * 0.04

    # Fonts
    f_bahn_b = lambda s: _load_font("bahnschrift.ttf", s)
    f_cons_b = lambda s: _load_font("consolab.ttf", s)
    f_cons   = lambda s: _load_font("consola.ttf", s)
    f_geo_b  = lambda s: _load_font("georgiab.ttf", s)
    f_geo_i  = lambda s: _load_font("georgiai.ttf", s)
    f_geo    = lambda s: _load_font("georgia.ttf", s)
    f_hand   = lambda s: _load_font("segoeprb.ttf", s)
    f_arialb = lambda s: _load_font("arialbd.ttf", s)

    # === SLOT 1: DR. HARLAN REEVES' LAMINATED TIST SOP CARD ===
    x0, y0, x1, y1 = UV_RECTS["harlan_sop"]
    w, h = x1 - x0, y1 - y0
    # Clear glossy laminate outer rim + PBR-calibrated archival cream stock
    draw.rectangle([x0, y0, x1, y1], fill=(198, 206, 208))
    m = 22
    draw.rounded_rectangle([x0 + m, y0 + m, x1 - m, y1 - m], radius=16, fill=(224, 218, 204), outline=(32, 62, 44), width=5)
    # Subtle engineering grid inside card
    for gx in range(x0 + m + 28, x1 - m - 10, 36):
        draw.line([(gx, y0 + 140), (gx, y1 - m - 14)], fill=(210, 204, 190), width=1)
    for gy in range(y0 + 150, y1 - m - 10, 36):
        draw.line([(x0 + m + 12, gy), (x1 - m - 12, gy)], fill=(210, 204, 190), width=1)
    # Forest green TIST header bar
    draw.rectangle([x0 + m + 2, y0 + m + 2, x1 - m - 2, y0 + 132], fill=(18, 54, 36))
    draw.rectangle([x0 + m + 2, y0 + 132, x1 - m - 2, y0 + 142], fill=(194, 152, 62))
    draw.text((x0 + 52, y0 + 44), "DR. HARLAN REEVES · TIST CEA BAY", font=f_bahn_b(44), fill=(232, 228, 216))
    draw.text((x0 + 52, y0 + 96), "TEXAS INST. SCI. & TECH.  //  HYDROPONIC QUICK-REFERENCE CARD", font=f_cons(21), fill=(188, 212, 192))
    # Hero Parameter Banner
    draw.rounded_rectangle([x0 + 48, y0 + 168, x1 - 48, y0 + 278], radius=10, fill=(208, 220, 208), outline=(24, 74, 44), width=4)
    draw.text((x0 + 70, y0 + 186), "NFT pH: 5.8 - 6.2   |   EC: 1.4 - 2.2 mS/cm", font=f_bahn_b(43), fill=(12, 42, 26))
    draw.text((x0 + 72, y0 + 240), "TARGET OPTIMUM: pH 6.0 · EC 1.6 (BUTTERCRUNCH) · EC 2.1 (RED ROBIN)", font=f_cons_b(21), fill=(32, 68, 46))
    # Spec Table Rows
    specs = [
        ("DISSOLVED O2:",  "> 6.5 mg/L",           "ROOT ZONE TEMP:", "19.0 - 21.0 °C"),
        ("PHOTOPERIOD:",   "16h ON / 8h OFF",      "CANOPY PPFD:",    "210 - 240 µmol/m²/s"),
        ("SEEDLING EC:",   "0.8 - 1.1 mS/cm",      "TANK TOP-OFF:",   "RO WATER BEFORE DOSE"),
    ]
    ry = y0 + 302
    for l1, v1, l2, v2 in specs:
        draw.line([(x0 + 52, ry + 42), (x1 - 52, ry + 42)], fill=(176, 170, 156), width=2)
        draw.text((x0 + 56, ry + 8), l1, font=f_cons_b(22), fill=(52, 58, 52))
        draw.text((x0 + 248, ry + 8), v1, font=f_cons_b(24), fill=(16, 28, 20))
        draw.text((x0 + 530, ry + 8), l2, font=f_cons_b(22), fill=(52, 58, 52))
        draw.text((x0 + 748, ry + 8), v2, font=f_cons_b(24), fill=(16, 28, 20))
        ry += 50
    # High-visibility Crimson/Amber Gypsum Caution Box!
    cy0, cy1 = y0 + 472, y0 + 602
    draw.rounded_rectangle([x0 + 48, cy0, x1 - 48, cy1], radius=10, fill=(236, 214, 208), outline=(164, 24, 20), width=6)
    # Hazard left bar
    draw.rectangle([x0 + 48, cy0, x0 + 82, cy1], fill=(168, 28, 22))
    for sy in range(cy0 + 8, cy1 - 8, 22):
        draw.polygon([(x0 + 48, sy), (x0 + 82, sy - 10), (x0 + 82, sy), (x0 + 48, sy + 10)], fill=(224, 170, 34))
    draw.text((x0 + 102, cy0 + 20), "NEVER MIX A + B UNDILUTED — GYPSUM!", font=f_bahn_b(42), fill=(144, 16, 14))
    draw.text((x0 + 104, cy0 + 76), "Ca(NO3)2 + SO4/PO4 precipitates CaSO4 instantly. Always dilute Part A first!", font=f_cons_b(20), fill=(76, 24, 20))
    # Handwritten warm mentor sign-off at bottom!
    draw.text((x0 + 58, y0 + 640), "Bay 4 — Trust the probes, log every drift.", font=f_geo_i(22), fill=(54, 58, 52))
    draw.text((x0 + 628, y0 + 616), "STAY CURIOUS.", font=f_hand(44), fill=(14, 48, 92))
    draw.text((x0 + 852, y0 + 672), "— H.R.", font=f_hand(27), fill=(14, 48, 92))
    # Satin-glossy laminate ORM (subtle sheen without mirror glare washout)
    rough_arr[y0:y1, x0:x1] = 84   # 0.33 readable laminated satin sheen!
    # Slight raised inner edge in normal map for laminate heat-seal margin
    h_arr[y0 + m:y1 - m, x0 + m:x1 - m] += 0.03

    # === SLOT 2: SHIP 4 BOARDING PASS ===
    x0, y0, x1, y1 = UV_RECTS["boarding_pass"]
    draw.rectangle([x0, y0, x1, y1], fill=(224, 218, 206))
    # Meridian terracotta top band
    draw.rectangle([x0, y0, x1, y0 + 92], fill=(182, 64, 28))
    draw.rectangle([x0, y0 + 92, x1, y0 + 104], fill=(24, 32, 42))
    draw.text((x0 + 34, y0 + 22), "MERIDIAN // SHIP-04", font=f_bahn_b(46), fill=(238, 232, 222))
    draw.text((x0 + 520, y0 + 32), "BOARDING PASS · WAVE 2", font=f_cons_b(26), fill=(238, 216, 196))
    # Perforation line at x_stub
    x_stub = x0 + 658
    for py in range(y0 + 114, y1 - 12, 18):
        draw.line([(x_stub, py), (x_stub, min(py + 9, y1 - 12))], fill=(120, 116, 108), width=3)
    # Main pass body
    draw.text((x0 + 34, y0 + 124), "DEPARTURE: EARTH LEO (STARSHIP-04)", font=f_cons_b(22), fill=(66, 72, 78))
    draw.text((x0 + 34, y0 + 158), "DEST: ARCADIA PLANITIA", font=f_bahn_b(44), fill=(18, 26, 36))
    # Seat & Deck boxes
    draw.rounded_rectangle([x0 + 34, y0 + 224, x0 + 244, y0 + 324], radius=8, fill=(24, 32, 42))
    draw.text((x0 + 52, y0 + 234), "SEAT", font=f_cons(18), fill=(176, 188, 200))
    draw.text((x0 + 52, y0 + 258), "4B", font=f_bahn_b(54), fill=(242, 190, 76))
    draw.rounded_rectangle([x0 + 262, y0 + 224, x0 + 448, y0 + 324], radius=8, fill=(208, 202, 190), outline=(136, 130, 118), width=2)
    draw.text((x0 + 278, y0 + 234), "ASSIGNMENT", font=f_cons(18), fill=(64, 70, 76))
    draw.text((x0 + 278, y0 + 266), "HAB 2 · B4", font=f_bahn_b(34), fill=(18, 48, 32))
    draw.rounded_rectangle([x0 + 466, y0 + 224, x0 + 636, y0 + 324], radius=8, fill=(208, 202, 190), outline=(136, 130, 118), width=2)
    draw.text((x0 + 482, y0 + 234), "LAUNCH", font=f_cons(18), fill=(64, 70, 76))
    draw.text((x0 + 482, y0 + 266), "2037.04", font=f_bahn_b(34), fill=(22, 30, 40))
    draw.text((x0 + 34, y0 + 348), "PAX: TIST CEA AGRONOMIST   ·   KIT: 40 KG   ·   GATE: LEO-04", font=f_cons_b(19), fill=(52, 56, 60))
    # Stub right side + barcode
    draw.text((x_stub + 26, y0 + 122), "SHIP-04", font=f_bahn_b(32), fill=(196, 76, 36))
    draw.text((x_stub + 26, y0 + 162), "SEAT 4B", font=f_bahn_b(44), fill=(24, 32, 42))
    draw.text((x_stub + 26, y0 + 216), "ARCADIA", font=f_cons_b(24), fill=(52, 62, 72))
    # Crisp deterministic Code-128 style barcode
    rng_bc = np.random.default_rng(404)
    bx = x_stub + 26
    while bx < x1 - 28:
        bw = int(rng_bc.choice([3, 5, 8]))
        if bx + bw < x1 - 28:
            draw.rectangle([bx, y0 + 264, bx + bw, y0 + 372], fill=(22, 26, 30))
        bx += bw + int(rng_bc.choice([3, 5, 7]))
    rough_arr[y0:y1, x0:x1] = 200  # matte cardstock

    # === SLOT 3: TIST UNIVERSITY SEAL PATCH ===
    x0, y0, x1, y1 = UV_RECTS["tist_seal"]
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    r_out = 192
    draw.rectangle([x0, y0, x1, y1], fill=(22, 56, 38))
    # Outer merrowed gold border
    draw.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(204, 162, 64), outline=(146, 112, 36), width=5)
    draw.ellipse([cx - 174, cy - 174, cx + 174, cy + 174], fill=(22, 58, 38), outline=(232, 198, 108), width=4)
    draw.ellipse([cx - 118, cy - 118, cx + 118, cy + 118], fill=(242, 234, 210), outline=(204, 162, 64), width=5)
    # Stylized orbital ellipse + botanical sprout inside central emblem
    draw.arc([cx - 96, cy - 42, cx + 96, cy + 42], start=195, end=345, fill=(190, 74, 38), width=7)
    draw.arc([cx - 96, cy - 42, cx + 96, cy + 42], start=15, end=165, fill=(190, 74, 38), width=7)
    # Sprout stem + twin leaves
    draw.line([(cx, cy + 72), (cx, cy - 52)], fill=(26, 86, 48), width=9)
    draw.polygon([(cx, cy + 14), (cx - 56, cy - 28), (cx - 18, cy - 58), (cx, cy - 8)], fill=(36, 112, 62), outline=(20, 62, 34))
    draw.polygon([(cx, cy + 6), (cx + 58, cy - 34), (cx + 22, cy - 62), (cx, cy - 14)], fill=(48, 132, 74), outline=(20, 62, 34))
    # Gold 4-point star at top
    draw.polygon([(cx, cy - 90), (cx + 9, cy - 68), (cx + 30, cy - 60), (cx + 9, cy - 52),
                  (cx, cy - 30), (cx - 9, cy - 52), (cx - 30, cy - 60), (cx - 9, cy - 68)], fill=(204, 158, 52))
    # Ring text (centered cleanly inside the deep forest green ring!)
    draw.text((cx - 82, cy - 154), "TEXAS INST.", font=f_bahn_b(27), fill=(246, 236, 206))
    draw.text((cx - 80, cy + 126), "SCI. & TECH.", font=f_bahn_b(26), fill=(246, 236, 206))
    draw.text((cx - 164, cy - 13), "TIST", font=f_bahn_b(22), fill=(238, 198, 96))
    draw.text((cx + 121, cy - 13), "2037", font=f_bahn_b(22), fill=(238, 198, 96))
    # Stitched radial embroidery texture in normal map
    yy, xx = np.mgrid[y0:y1, x0:x1]
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    ang = np.arctan2(yy - cy, xx - cx)
    stitch = np.sin(ang * 90.0) * 0.5 + 0.5
    border_mask = (rr >= 170) & (rr <= 194)
    h_arr[y0:y1, x0:x1] += np.where(border_mask, stitch * 0.14 + 0.08, np.sin(xx * 0.9) * 0.03)
    rough_arr[y0:y1, x0:x1] = 224
    metal_arr[y0:y1, x0:x1] = np.where(border_mask, 70, 0).astype(np.uint8)

    # === SLOT 4: FLIGHT KIT EMBROIDERED MISSION TAG ===
    x0, y0, x1, y1 = UV_RECTS["flight_tag"]
    draw.rectangle([x0, y0, x1, y1], fill=(44, 52, 36))
    draw.rounded_rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], radius=14, fill=(38, 46, 32), outline=(208, 168, 72), width=6)
    draw.line([(x0 + 24, y0 + 114), (x1 - 24, y0 + 114)], fill=(208, 168, 72), width=3)
    draw.text((x0 + 36, y0 + 30), "TIST · SHIP-04 · 4B", font=f_bahn_b(50), fill=(242, 232, 198))
    draw.text((x0 + 38, y0 + 128), "PERSONAL FLIGHT KIT · ARCADIA", font=f_cons_b(25), fill=(208, 178, 102))
    rough_arr[y0:y1, x0:x1] = 228

    # === SLOT 5: PINBOARD STICKY NOTE ===
    x0, y0, x1, y1 = UV_RECTS["sticky_note"]
    draw.rectangle([x0, y0, x1, y1], fill=(248, 232, 146))
    draw.rectangle([x0, y0, x1, y0 + 24], fill=(238, 218, 122))
    draw.text((x0 + 18, y0 + 34), "CHECK RES-A", font=f_hand(26), fill=(36, 46, 62))
    draw.text((x0 + 18, y0 + 76), "pH @ 07:00!", font=f_hand(26), fill=(142, 34, 30))
    draw.text((x0 + 18, y0 + 124), "Ask Tessa re Ca2+", font=f_hand(20), fill=(42, 54, 70))
    rough_arr[y0:y1, x0:x1] = 212

    # === SLOT 6: REGOLITH JAR LABEL ===
    x0, y0, x1, y1 = UV_RECTS["regolith_label"]
    draw.rectangle([x0, y0, x1, y1], fill=(220, 206, 178))
    draw.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(126, 46, 24), width=5)
    draw.rectangle([x0 + 6, y0 + 6, x1 - 6, y0 + 48], fill=(126, 46, 24))
    draw.text((x0 + 18, y0 + 16), "ARCADIA SAMPLE #01", font=f_bahn_b(19), fill=(242, 234, 218))
    draw.text((x0 + 20, y0 + 62), "SOL 1 — FOOT OF", font=f_cons_b(22), fill=(28, 20, 16))
    draw.text((x0 + 54, y0 + 94), "SHIP 4", font=f_bahn_b(38), fill=(116, 36, 18))
    draw.text((x0 + 26, y0 + 144), "46.7°N 188.0°E", font=f_cons_b(18), fill=(62, 50, 42))
    rough_arr[y0:y1, x0:x1] = 216

    # === SLOT 7: BOTANICAL PRESS HERBARIUM PLATE ===
    x0, y0, x1, y1 = UV_RECTS["botanical"]
    # Archival warm cotton-rag museum paper (PBR-calibrated tone so fine ink reads crisp!)
    draw.rectangle([x0, y0, x1, y1], fill=(224, 216, 198))
    # Subtle vintage botanical double rule border
    draw.rectangle([x0 + 22, y0 + 22, x1 - 22, y1 - 22], outline=(136, 124, 102), width=3)
    draw.rectangle([x0 + 30, y0 + 30, x1 - 30, y1 - 30], outline=(168, 156, 136), width=1)
    # Herbarium top header
    draw.text((x0 + 54, y0 + 44), "HERBARIUM · TEXAS INSTITUTE OF SCIENCE & TECHNOLOGY", font=f_geo_b(21), fill=(76, 68, 56))
    draw.text((x1 - 246, y0 + 44), "PLATE IV · EARTH", font=f_geo_b(20), fill=(90, 80, 66))
    draw.line([(x0 + 54, y0 + 78), (x1 - 54, y0 + 78)], fill=(156, 146, 126), width=2)
    # Pressed Earth Oak Leaf (left specimen, warm autumn russet-sienna)
    _draw_oak_leaf(draw, x0 + 310, y0 + 375, scale=215, angle_deg=-11,
                   fill_rgb=(142, 82, 38), vein_rgb=(88, 48, 22), edge_rgb=(82, 42, 18))
    # Archival linen mounting strips taping the oak petiole
    draw.polygon([(x0 + 310, y0 + 570), (x0 + 394, y0 + 556), (x0 + 398, y0 + 576), (x0 + 314, y0 + 590)],
                 fill=(212, 202, 178), outline=(164, 152, 130))
    # Pressed Buttercrunch Lettuce Leaf (right specimen, botanical emerald-olive)
    _draw_buttercrunch_leaf(draw, x0 + 745, y0 + 325, scale=190, angle_deg=14)
    draw.polygon([(x0 + 670, y0 + 492), (x0 + 754, y0 + 510), (x0 + 748, y0 + 530), (x0 + 664, y0 + 512)],
                 fill=(212, 202, 178), outline=(164, 152, 130))
    # Small pressed botanical scale bar (bottom left)
    sb_y = y1 - 76
    draw.line([(x0 + 58, sb_y), (x0 + 218, sb_y)], fill=(66, 58, 48), width=3)
    for si in range(5):
        sx = x0 + 58 + si * 40
        draw.line([(sx, sb_y - 8), (sx, sb_y + 8)], fill=(66, 58, 48), width=2)
    draw.text((x0 + 58, sb_y + 12), "0          2          4 cm", font=f_geo_b(17), fill=(74, 66, 54))
    # Crisp Classic Museum Herbarium Taxonomy Card (bottom right)
    lx0, ly0, lx1, ly1 = x0 + 536, y0 + 528, x1 - 46, y1 - 42
    draw.rectangle([lx0, ly0, lx1, ly1], fill=(232, 224, 208), outline=(82, 72, 58), width=3)
    draw.rectangle([lx0 + 6, ly0 + 6, lx1 - 6, ly1 - 6], outline=(146, 136, 118), width=1)
    draw.text((lx0 + 20, ly0 + 16), "Lactuca sativa · TIST Spring 2037", font=f_geo_i(27), fill=(20, 34, 22))
    draw.text((lx0 + 20, ly0 + 56), "cv. Buttercrunch  &  Quercus alba (Campus)", font=f_geo(19), fill=(52, 46, 38))
    draw.text((lx0 + 20, ly0 + 88), "Coll. Bay 4 CEA · Pressed Specimen #04", font=f_cons_b(17), fill=(76, 68, 56))
    # Subtle matte-museum glass sheen (zero washout glare)
    rough_arr[y0:y1, x0:x1] = 112

    # === SLOT 8: OPEN TIST LAB SOP FIELD NOTEBOOK ===
    x0, y0, x1, y1 = UV_RECTS["open_notebook"]
    mid_x = (x0 + x1) // 2
    draw.rectangle([x0, y0, x1, y1], fill=(224, 218, 204))
    # Light cyan-sage lab graph-paper grid on both pages
    for gx in range(x0 + 24, x1 - 18, 28):
        if abs(gx - mid_x) > 14:
            draw.line([(gx, y0 + 24), (gx, y1 - 24)], fill=(220, 230, 224), width=1)
    for gy in range(y0 + 24, y1 - 24, 28):
        draw.line([(x0 + 20, gy), (x1 - 20, gy)], fill=(220, 230, 224), width=1)
    # Center spiral binding gutter shadow
    for dx in range(-22, 23):
        shade = int(247 - 78 * math.exp(-(dx / 10.0) ** 2))
        draw.line([(mid_x + dx, y0), (mid_x + dx, y1)], fill=(shade, shade - 4, shade - 10), width=1)
    # Spiral punch holes along gutter
    for py in range(y0 + 36, y1 - 24, 38):
        draw.ellipse([mid_x - 24, py - 6, mid_x - 12, py + 6], fill=(56, 58, 60))
        draw.ellipse([mid_x + 12, py - 6, mid_x + 24, py + 6], fill=(56, 58, 60))
    # Left Page: SOP-101 / RUN 01 + pH telemetry sketch
    draw.rectangle([x0 + 24, y0 + 22, mid_x - 32, y0 + 78], fill=(26, 68, 46))
    draw.text((x0 + 38, y0 + 34), "SOP-101 / RUN 01", font=f_bahn_b(34), fill=(248, 245, 236))
    draw.text((x0 + 30, y0 + 92), "CROP: Buttercrunch NFT · Bay 4", font=f_cons_b(20), fill=(36, 44, 40))
    draw.text((x0 + 30, y0 + 122), "RES-A START: pH 5.95 | EC 1.55", font=f_cons(19), fill=(48, 56, 52))
    # Mini plotted pH stability chart
    gx0, gy0, gx1, gy1 = x0 + 44, y0 + 174, mid_x - 46, y0 + 344
    draw.rectangle([gx0, gy0, gx1, gy1], fill=(252, 250, 244), outline=(92, 102, 96), width=2)
    # Optimum green band
    draw.rectangle([gx0 + 2, gy0 + 48, gx1 - 2, gy0 + 114], fill=(224, 242, 228))
    draw.text((gx0 + 8, gy0 + 6), "pH DRIFT (SOL 1-4)", font=f_cons_b(16), fill=(44, 68, 52))
    curve = [(gx0 + 20, gy0 + 96), (gx0 + 85, gy0 + 86), (gx0 + 150, gy0 + 74),
             (gx0 + 215, gy0 + 92), (gx0 + 285, gy0 + 80), (gx0 + 345, gy0 + 76)]
    draw.line(curve, fill=(28, 92, 146), width=4)
    for px, py in curve:
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(186, 46, 38))
    draw.text((x0 + 34, y0 + 366), "Note: Calibrate probe before", font=f_hand(23), fill=(26, 58, 96))
    draw.text((x0 + 34, y0 + 404), "adding Part B stock!", font=f_hand(23), fill=(154, 34, 30))
    # Right Page: Startup Checklist
    rx0 = mid_x + 36
    draw.text((rx0, y0 + 28), "SOL 1 LAB LOG", font=f_bahn_b(32), fill=(32, 48, 38))
    draw.line([(rx0, y0 + 68), (x1 - 26, y0 + 68)], fill=(42, 76, 54), width=3)
    notes_r = [
        "[x] Autoclave trays (121 C)",
        "[x] Check pump flow 1.5 L/m",
        "[x] Dose Part A -> wait 10m",
        "[x] Dose Part B (no gypsum!)",
        "[ ] Log Keiko compost yield",
        "[ ] Test Mei rockwool #3",
    ]
    ny = y0 + 88
    for line in notes_r:
        col = (28, 68, 44) if line.startswith("[x]") else (76, 52, 34)
        draw.text((rx0, ny), line, font=f_cons_b(20), fill=col)
        ny += 48
    draw.text((rx0 + 12, y0 + 394), "First greens by Sol 28!", font=f_hand(26), fill=(24, 86, 50))
    rough_arr[y0:y1, x0:x1] = 208

    # === SLOT 9: BRUSHED-STEEL MARS TOPOGRAPHIC GLOBE (EQUIRECTANGULAR) ===
    x0, y0, x1, y1 = UV_RECTS["mars_globe"]
    gw, gh = x1 - x0, y1 - y0
    lons = np.linspace(-180.0, 180.0, gw, endpoint=False, dtype=np.float32)
    lats = np.linspace(90.0, -90.0, gh, dtype=np.float32)  # top=North Pole, bottom=South Pole
    LON, LAT = np.meshgrid(lons, lats)

    # Multi-scale planetary topography (MOLA-inspired Mars relief)
    noise_hi = _fbm2d(gh, gw, seed=777, octaves=5, base_grid=10)
    noise_md = _fbm2d(gh, gw, seed=779, octaves=3, base_grid=5)
    # Dichotomy: Northern lowlands smooth & lower, Southern highlands heavily cratered & higher
    dichotomy = 0.5 - 0.36 * np.tanh((LAT - 8.0 + 14.0 * np.sin(np.radians(LON * 1.4))) / 18.0)
    elev = dichotomy + (noise_hi - 0.5) * 0.42 + (noise_md - 0.5) * 0.22

    # Iconic Mars geographic landmarks (Note: we center Arcadia Planitia at lon = 0° in globe map
    # so Arcadia sits cleanly on the front face of the globe! Offset = real_lon - 188°E)
    def dlon(target_deg):
        d = ((LON - target_deg + 180.0) % 360.0) - 180.0
        return d

    # Arcadia Planitia (lon_map = 0°, lat = +46.7°N): smooth dust basin
    d_arc = np.sqrt((dlon(0.0) * 0.72) ** 2 + (LAT - 46.7) ** 2)
    elev -= 0.14 * np.exp(-(d_arc / 22.0) ** 2)
    # Olympus Mons (+38° east of Arcadia, +18.6°N)
    d_oly = np.sqrt(dlon(38.0) ** 2 + (LAT - 18.6) ** 2)
    elev += 0.52 * np.exp(-(d_oly / 9.0) ** 2) - 0.14 * np.exp(-(d_oly / 2.6) ** 2)
    # Tharsis Montes (+55°..+72° east)
    for tlon, tlat in [(54.0, 11.0), (62.0, 1.0), (70.0, -9.0)]:
        dt = np.sqrt(dlon(tlon) ** 2 + (LAT - tlat) ** 2)
        elev += 0.38 * np.exp(-(dt / 7.5) ** 2)
    # Alba Mons (+62° east, +40.5°N)
    d_alb = np.sqrt(dlon(62.0) ** 2 + (LAT - 40.5) ** 2)
    elev += 0.24 * np.exp(-(d_alb / 15.0) ** 2)
    # Elysium Mons (-41° west of Arcadia, +25°N)
    d_ely = np.sqrt(dlon(-41.0) ** 2 + (LAT - 25.0) ** 2)
    elev += 0.34 * np.exp(-(d_ely / 10.0) ** 2)
    # Valles Marineris (+95°..+135° east, -13°S): deep canyon gash
    vm_x = np.clip((dlon(114.0) + 24.0) / 48.0, 0.0, 1.0)
    vm_mask = np.exp(-((LAT - (-12.0 - 4.0 * vm_x)) / 3.2) ** 2) * np.exp(-((dlon(114.0)) / 24.0) ** 2)
    elev -= 0.42 * vm_mask
    # Hellas Impact Basin (-118° west, -42°S)
    d_hel = np.sqrt((dlon(-118.0) * 0.78) ** 2 + (LAT + 42.0) ** 2)
    elev -= 0.45 * np.exp(-(d_hel / 22.0) ** 2)

    elev = np.clip(elev, 0.0, 1.0)
    # Styled brushed-steel + anodized Mars terracotta topographic palette with bold planetary contrast!
    # Lowlands / dark basalt maria: rich gunmetal-sienna; Mid plains: Martian rust-ochre; Highlands/Tharsis: burnished copper-gold
    dark_basalt = np.array([76.0, 48.0, 38.0], dtype=np.float32)
    mid_ochre   = np.array([172.0, 94.0, 56.0], dtype=np.float32)
    high_brass  = np.array([224.0, 158.0, 102.0], dtype=np.float32)
    # Enhance topographic contrast S-curve
    ec = np.clip((elev - 0.5) * 1.45 + 0.5, 0.0, 1.0)
    t1 = np.clip(ec * 2.0, 0.0, 1.0)[:, :, None]
    t2 = np.clip((ec - 0.5) * 2.0, 0.0, 1.0)[:, :, None]
    col = dark_basalt * (1.0 - t1) + mid_ochre * t1
    col = col * (1.0 - t2) + high_brass * t2
    # Add dark albedo equatorial basalt belt (Mare Sirenum / Acidalia / Syrtis Major contrast)
    maria = np.clip(np.sin(np.radians(LON * 1.8 + 45.0)) * np.cos(np.radians((LAT + 18.0) * 2.1)), 0.0, 1.0)
    col *= (1.0 - 0.34 * maria[:, :, None] * noise_hi[:, :, None])
    # Subtle brushed steel horizontal lathe streak
    streak = _fbm2d(gh, 16, seed=811, octaves=2, base_grid=32)
    streak = np.repeat(streak, gw // 16 + 1, axis=1)[:, :gw]
    col = col * (0.94 + 0.12 * streak[:, :, None])
    # Crisp bright icy North & South Polar Caps
    polar = np.clip((np.abs(LAT) - 74.0) / 5.0, 0.0, 1.0)[:, :, None]
    col = col * (1.0 - polar) + np.array([236.0, 234.0, 228.0], dtype=np.float32) * polar
    # Etched brushed-steel lat/lon graticule lines every 30°
    grat_lat = (np.abs(((LAT + 90.0) % 30.0) - 15.0) > 14.35)
    grat_lon = (np.abs(((LON + 180.0) % 30.0) - 15.0) > 14.45) & (np.abs(LAT) < 78.0)
    grat = grat_lat | grat_lon
    col[grat] = col[grat] * 0.62 + np.array([224.0, 212.0, 192.0]) * 0.38
    # Subtle Arcadia Planitia target crosshair ring at (lon_map = 0°, lat = +46.7°N)
    ring_d = np.sqrt((dlon(0.0) * math.cos(math.radians(46.7))) ** 2 + (LAT - 46.7) ** 2)
    arc_ring = (np.abs(ring_d - 6.5) < 0.75) | (ring_d < 1.8)
    col[arc_ring] = np.array([76.0, 210.0, 118.0], dtype=np.float32)

    globe_img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), mode="RGB")
    gdraw = ImageDraw.Draw(globe_img)
    # Crisp etched map label just below Arcadia target
    arc_px = int(gw * 0.50)
    arc_py = int((90.0 - 46.7) / 180.0 * gh)
    gdraw.text((arc_px - 74, arc_py + 22), "ARCADIA PLANITIA", font=f_cons_b(17), fill=(246, 244, 232))
    gdraw.text((arc_px + 72, int((90.0 - 18.6) / 180.0 * gh) + 18), "OLYMPUS", font=f_cons(14), fill=(238, 226, 206))
    alb.paste(globe_img, (x0, y0))
    # Brushed-steel metallic satin ORM + crisp topographic relief normal!
    rough_arr[y0:y1, x0:x1] = 88   # 0.34 satin brushed metal
    metal_arr[y0:y1, x0:x1] = 178  # 0.70 brushed anodized steel globe!
    h_arr[y0:y1, x0:x1] = 0.5 + (elev - 0.5) * 0.28 - np.where(grat, 0.08, 0.0)

    # === SLOT 10: TIST SEED SAMPLE TIN LID LABEL ===
    x0, y0, x1, y1 = UV_RECTS["seed_tin_lid"]
    draw.rectangle([x0, y0, x1, y1], fill=(222, 214, 198))
    draw.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=(18, 56, 36), width=5)
    draw.rectangle([x0 + 18, y0 + 18, x1 - 18, y1 - 18], outline=(182, 142, 54), width=2)
    draw.rectangle([x0 + 18, y0 + 18, x1 - 18, y0 + 86], fill=(18, 56, 36))
    draw.text((x0 + 36, y0 + 32), "TIST SEED SAMPLE TIN", font=f_bahn_b(36), fill=(236, 230, 214))
    draw.text((x0 + 36, y0 + 102), "HERMETIC ARCHIVE · ARCADIA BAY 4", font=f_cons_b(19), fill=(52, 60, 52))
    draw.line([(x0 + 34, y0 + 132), (x1 - 34, y0 + 132)], fill=(182, 142, 54), width=3)
    # 3 crisp cultivar rows with color dots
    cultivars = [
        ((42, 118, 54),  "BUTTERCRUNCH", "L. sativa · Lot #B-04"),
        ((168, 34, 28),  "RED ROBIN",    "S. lycopersicum · #R-09"),
        ((156, 100, 42), "NORLAND",      "S. tuberosum · #N-12"),
    ]
    cy_row = y0 + 146
    for dot_col, cname, csub in cultivars:
        draw.ellipse([x0 + 34, cy_row + 6, x0 + 56, cy_row + 28], fill=dot_col, outline=(28, 28, 28), width=2)
        draw.text((x0 + 68, cy_row + 4), cname, font=f_bahn_b(22), fill=(18, 28, 22))
        draw.text((x0 + 252, cy_row + 8), csub, font=f_cons_b(15), fill=(62, 58, 52))
        cy_row += 44
    rough_arr[y0:y1, x0:x1] = 196

    # === SLOT 11: ICONIC TIST UNIVERSITY CERAMIC MUG WRAP ===
    x0, y0, x1, y1 = UV_RECTS["mug_wrap"]
    mw, mh = x1 - x0, y1 - y0
    # Warm glazed cream stoneware lower/rim + rich TIST forest-green glaze main body
    draw.rectangle([x0, y0, x1, y1], fill=(238, 232, 214))
    draw.rectangle([x0, y0 + 28, x1, y1 - 54], fill=(24, 68, 44))
    # Twin cream-gold pinstripe bands
    draw.rectangle([x0, y0 + 36, x1, y0 + 44], fill=(216, 182, 98))
    draw.rectangle([x0, y1 - 66, x1, y1 - 58], fill=(216, 182, 98))
    # Centered crisp TIST crest + typography (around u = 0.5, facing room!)
    mcx = x0 + mw // 2
    draw.ellipse([mcx - 36, y0 + 58, mcx + 36, y0 + 130], fill=(240, 234, 214), outline=(216, 182, 98), width=4)
    draw.text((mcx - 27, y0 + 78), "TIST", font=f_bahn_b(28), fill=(22, 64, 42))
    draw.text((mcx - 178, y0 + 144), "TEXAS INST. SCI. & TECH.", font=f_bahn_b(31), fill=(246, 240, 222))
    draw.text((mcx - 118, y0 + 184), "CONTROLLED-ENV AGRONOMY", font=f_cons_b(16), fill=(212, 224, 206))
    # Authentic small ceramic glaze chip near upper-right rim (raw unglazed stoneware clay!)
    chip_pts = [(x0 + 392, y0 + 2), (x0 + 422, y0 + 2), (x0 + 426, y0 + 22),
                (x0 + 412, y0 + 34), (x0 + 396, y0 + 28), (x0 + 388, y0 + 14)]
    draw.polygon(chip_pts, fill=(196, 166, 134), outline=(142, 114, 88))
    # Glossy glazed ceramic ORM EXCEPT matte stoneware clay at chip & raw unglazed bottom foot
    rough_arr[y0:y1, x0:x1] = 52   # 0.20 glossy ceramic glaze
    rough_arr[y1 - 24:y1, x0:x1] = 210  # unglazed stoneware foot ring
    rough_arr[y0:y0 + 36, x0 + 386:x0 + 430] = 220  # matte chipped stoneware!
    h_arr[y0:y0 + 34, x0 + 388:x0 + 426] -= 0.14    # physical chip indentation normal

    # === SLOT 12: HARDCOVER AGRONOMY BOOK SPINES & SEED VIAL LABELS ===
    # Book 1 Spine: "HOAGLAND & ARNON" (forest green cloth + gold foil bands)
    x0, y0, x1, y1 = UV_RECTS["book1_spine"]
    draw.rectangle([x0, y0, x1, y1], fill=(28, 66, 44))
    for by in [y0 + 28, y0 + 44, y0 + 110, y1 - 116, y1 - 54, y1 - 38]:
        draw.rectangle([x0 + 6, by, x1 - 6, by + 8], fill=(214, 174, 78))
    # Vertical spine text (rotated 90° clockwise so it reads cleanly top-to-bottom with crisp margins!)
    sp1 = Image.new("RGBA", (356, 108), (0, 0, 0, 0))
    sd1 = ImageDraw.Draw(sp1)
    sd1.text((16, 14), "HOAGLAND & ARNON", font=f_geo_b(28), fill=(238, 206, 116, 255))
    sd1.text((48, 56), "WATER-CULTURE METHOD", font=f_bahn_b(20), fill=(224, 214, 186, 255))
    sp1_rot = sp1.rotate(-90, expand=True)
    alb.paste(sp1_rot, (x0 + 6, y0 + 130), sp1_rot)
    draw.text((x0 + 26, y1 - 96), "TIST", font=f_bahn_b(28), fill=(232, 198, 108))
    rough_arr[y0:y1, x0:x1] = 204
    # Gold foil metallic strips
    for by in [y0 + 28, y0 + 44, y0 + 110, y1 - 116, y1 - 54, y1 - 38]:
        metal_arr[by:by + 8, x0 + 6:x1 - 6] = 210
        rough_arr[by:by + 8, x0 + 6:x1 - 6] = 72

    # Book 2 Spine: "CEA HYDROPONICS" (deep slate-navy buckram + warm copper-gold foil)
    x0, y0, x1, y1 = UV_RECTS["book2_spine"]
    draw.rectangle([x0, y0, x1, y1], fill=(32, 46, 68))
    draw.rectangle([x0 + 6, y0 + 96, x1 - 6, y1 - 122], fill=(24, 36, 54), outline=(212, 146, 78), width=3)
    for by in [y0 + 32, y0 + 48, y1 - 64, y1 - 48]:
        draw.rectangle([x0 + 6, by, x1 - 6, by + 7], fill=(214, 152, 84))
    sp2 = Image.new("RGBA", (380, 108), (0, 0, 0, 0))
    sd2 = ImageDraw.Draw(sp2)
    sd2.text((16, 12), "CEA HYDROPONICS", font=f_bahn_b(38), fill=(244, 224, 188, 255))
    sd2.text((40, 58), "NFT & DWC HANDBOOK", font=f_cons_b(20), fill=(214, 168, 106, 255))
    sp2_rot = sp2.rotate(-90, expand=True)
    alb.paste(sp2_rot, (x0 + 6, y0 + 120), sp2_rot)
    draw.text((x0 + 22, y1 - 104), "4TH", font=f_bahn_b(28), fill=(232, 182, 118))
    rough_arr[y0:y1, x0:x1] = 200
    for by in [y0 + 32, y0 + 48, y1 - 64, y1 - 48]:
        metal_arr[by:by + 7, x0 + 6:x1 - 6] = 210
        rough_arr[by:by + 7, x0 + 6:x1 - 6] = 74

    # Book 3 Spine: Slim terracotta TIST Agronomy Field Manual
    x0, y0, x1, y1 = UV_RECTS["book3_spine"]
    draw.rectangle([x0, y0, x1, y1], fill=(138, 62, 42))
    draw.rectangle([x0 + 8, y0 + 22, x1 - 8, y0 + 30], fill=(234, 212, 154))
    draw.rectangle([x0 + 8, y1 - 30, x1 - 8, y1 - 22], fill=(234, 212, 154))
    sp3 = Image.new("RGBA", (290, 100), (0, 0, 0, 0))
    sd3 = ImageDraw.Draw(sp3)
    sd3.text((18, 26), "TIST SOP-101", font=f_bahn_b(34), fill=(248, 240, 222, 255))
    sp3_rot = sp3.rotate(-90, expand=True)
    alb.paste(sp3_rot, (x0 + 10, y0 + 42), sp3_rot)
    rough_arr[y0:y1, x0:x1] = 206

    # Miniature Seed Vial Labels
    for key, stripe, title, sub in [
        ("vial_lettuce", (44, 128, 58),  "BUTTERCRUNCH", "L. sativa"),
        ("vial_tomato",  (184, 42, 34),  "RED ROBIN",    "S. lycop."),
        ("vial_potato",  (172, 114, 48), "NORLAND",      "S. tuber."),
    ]:
        x0, y0, x1, y1 = UV_RECTS[key]
        draw.rectangle([x0, y0, x1, y1], fill=(246, 242, 230))
        draw.rectangle([x0, y0, x1, y0 + 16], fill=stripe)
        draw.text((x0 + 5, y0 + 21), title, font=f_bahn_b(14), fill=(24, 28, 26))
        draw.text((x0 + 8, y0 + 44), sub, font=f_geo_i(14), fill=(76, 72, 64))

    # Save Hero Print Atlas maps
    orm_img = Image.fromarray(np.stack([ao_arr, rough_arr, metal_arr], axis=-1), mode="RGB")
    nrm_img = Image.fromarray(_height_to_normal(h_arr, strength=2.6), mode="RGB")
    p_alb = os.path.join(tex_dir, "hero_print_atlas_albedo.png")
    p_orm = os.path.join(tex_dir, "hero_print_atlas_orm.png")
    p_nrm = os.path.join(tex_dir, "hero_print_atlas_normal.png")
    alb.save(p_alb, optimize=True)
    orm_img.save(p_orm, optimize=True)
    nrm_img.save(p_nrm, optimize=True)
    paths["atlas"] = (p_alb, p_orm, p_nrm)

    # -----------------------------------------------------------------------
    # 2. METALS SWATCH PALETTE (512 x 512) — Brushed Al, SS, Brass, Chrome/Dark
    # -----------------------------------------------------------------------
    msz = 512
    m_alb = np.zeros((msz, msz, 3), dtype=np.float32)
    m_rgh = np.zeros((msz, msz), dtype=np.float32)
    m_met = np.zeros((msz, msz), dtype=np.float32)
    # Fine horizontal brushed grain
    brush = _fbm2d(msz, 32, seed=202, octaves=3, base_grid=16)
    brush = np.repeat(brush, msz // 32, axis=1)
    # Band 0 (y=0..128): Brushed Aluminum
    m_alb[0:128] = np.array([202, 207, 212]) * (0.92 + 0.16 * brush[0:128, :, None])
    m_rgh[0:128] = 0.28 + 0.08 * brush[0:128]
    m_met[0:128] = 0.90
    # Band 1 (y=128..256): Brushed Stainless Steel
    m_alb[128:256] = np.array([178, 184, 190]) * (0.90 + 0.18 * brush[128:256, :, None])
    m_rgh[128:256] = 0.24 + 0.08 * brush[128:256]
    m_met[128:256] = 0.92
    # Band 2 (y=256..384): Satin Warm Brass
    m_alb[256:384] = np.array([208, 168, 82]) * (0.91 + 0.16 * brush[256:384, :, None])
    m_rgh[256:384] = 0.22 + 0.08 * brush[256:384]
    m_met[256:384] = 0.94
    # Band 3 (y=384..512): Left half Polished Chrome, Right half Dark Anodized Gunmetal
    m_alb[384:512, 0:256] = np.array([224, 228, 232]) * (0.96 + 0.06 * brush[384:512, 0:256, None])
    m_rgh[384:512, 0:256] = 0.10 + 0.04 * brush[384:512, 0:256]
    m_met[384:512, 0:256] = 0.98
    m_alb[384:512, 256:512] = np.array([44, 49, 56]) * (0.90 + 0.16 * brush[384:512, 256:512, None])
    m_rgh[384:512, 256:512] = 0.34 + 0.08 * brush[384:512, 256:512]
    m_met[384:512, 256:512] = 0.80

    p_m_alb = os.path.join(tex_dir, "metals_albedo.png")
    p_m_orm = os.path.join(tex_dir, "metals_orm.png")
    p_m_nrm = os.path.join(tex_dir, "metals_normal.png")
    Image.fromarray(np.clip(m_alb, 0, 255).astype(np.uint8)).save(p_m_alb, optimize=True)
    m_orm = np.stack([
        np.full((msz, msz), 255, dtype=np.uint8),
        np.clip(m_rgh * 255.0, 0, 255).astype(np.uint8),
        np.clip(m_met * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(m_orm).save(p_m_orm, optimize=True)
    Image.fromarray(_height_to_normal(brush * 0.25, strength=1.4)).save(p_m_nrm, optimize=True)
    paths["metals"] = (p_m_alb, p_m_orm, p_m_nrm)

    # -----------------------------------------------------------------------
    # 3. WOOD, CORK, REGOLITH & ACCENTS (1024 x 1024)
    # -----------------------------------------------------------------------
    wsz = 1024
    w_alb = np.zeros((wsz, wsz, 3), dtype=np.float32)
    w_rgh = np.full((wsz, wsz), 0.65, dtype=np.float32)
    w_met = np.zeros((wsz, wsz), dtype=np.float32)
    w_hgt = np.full((wsz, wsz), 0.5, dtype=np.float32)

    # TL (0..512, 0..512): Oiled American Walnut Wood
    wy, wx = np.mgrid[0:512, 0:512].astype(np.float32)
    wn = _fbm2d(512, 512, seed=301, octaves=4, base_grid=6)
    rings = np.sin((wy * 0.14 + wn * 14.0) * 1.4) * 0.5 + 0.5
    fine_grain = _fbm2d(512, 64, seed=302, octaves=3, base_grid=16)
    fine_grain = np.repeat(fine_grain, 8, axis=1)
    walnut_t = np.clip(rings * 0.65 + fine_grain * 0.35, 0.0, 1.0)
    w_alb[0:512, 0:512] = np.array([62, 38, 22]) * (1.0 - walnut_t[:, :, None]) + np.array([116, 76, 46]) * walnut_t[:, :, None]
    w_rgh[0:512, 0:512] = 0.38 + 0.12 * (1.0 - walnut_t)
    w_hgt[0:512, 0:512] = 0.5 + (walnut_t - 0.5) * 0.18

    # TR (0..512, 512..1024): Natural Speckled Cork
    cn1 = _fbm2d(512, 512, seed=305, octaves=4, base_grid=24)
    cn2 = _fbm2d(512, 512, seed=306, octaves=2, base_grid=64)
    cork_t = np.clip(cn1 * 0.7 + cn2 * 0.3, 0.0, 1.0)
    dark_pits = (cn2 < 0.28).astype(np.float32)
    w_alb[0:512, 512:1024] = (
        np.array([148, 106, 66]) * (1.0 - cork_t[:, :, None])
        + np.array([196, 152, 102]) * cork_t[:, :, None]
    ) * (1.0 - 0.32 * dark_pits[:, :, None])
    w_rgh[0:512, 512:1024] = 0.86
    w_hgt[0:512, 512:1024] = 0.5 + (cork_t - 0.5) * 0.25 - dark_pits * 0.22

    # BL (512..1024, 0..512): Arcadia Planitia Martian Regolith (deep rusty iron-oxide silt + dark basalt grit)
    rn1 = _fbm2d(512, 512, seed=309, octaves=5, base_grid=20)
    rn2 = _fbm2d(512, 512, seed=310, octaves=3, base_grid=72)
    pebbles = (rn2 > 0.70).astype(np.float32)
    w_alb[512:1024, 0:512] = (
        np.array([98, 38, 20]) * (1.0 - rn1[:, :, None])
        + np.array([152, 66, 34]) * rn1[:, :, None]
    ) * (1.0 - 0.52 * pebbles[:, :, None]) + np.array([42, 30, 24]) * (0.52 * pebbles[:, :, None])
    w_rgh[512:1024, 0:512] = 0.92
    w_hgt[512:1024, 0:512] = 0.5 + (rn1 - 0.5) * 0.35 + pebbles * 0.25

    # BR (512..1024, 512..1024): 4x2 Utility Swatch Grid (each 128 x 256)
    swatches = [
        # (y_off, x_off, rgb, rough)
        (512, 512, (34, 38, 44),    0.82),  # 0: charcoal vulcanized rubber (slipper sole)
        (512, 768, (26, 156, 74),   0.22),  # 1: emerald green pin head (Arcadia pin!)
        (640, 512, (186, 40, 34),   0.24),  # 2: crimson pushpin / tomato vial stopper
        (640, 768, (30, 16, 10),    0.10),  # 3: glossy dark coffee inside mug
        (768, 512, (24, 68, 44),    0.20),  # 4: TIST forest green ceramic glaze / book cover
        (768, 768, (238, 232, 214), 0.22),  # 5: warm cream stoneware mug interior & handle
        (896, 512, (32, 46, 68),    0.78),  # 6: navy book cloth cover
        (896, 768, (214, 158, 52),  0.48),  # 7: drafting pencil ochre / seed amber
    ]
    for sy, sx, rgb, rval in swatches:
        w_alb[sy:sy + 128, sx:sx + 256] = np.array(rgb, dtype=np.float32)
        w_rgh[sy:sy + 128, sx:sx + 256] = rval

    p_w_alb = os.path.join(tex_dir, "wood_cork_organic_albedo.png")
    p_w_orm = os.path.join(tex_dir, "wood_cork_organic_orm.png")
    p_w_nrm = os.path.join(tex_dir, "wood_cork_organic_normal.png")
    Image.fromarray(np.clip(w_alb, 0, 255).astype(np.uint8)).save(p_w_alb, optimize=True)
    w_orm = np.stack([
        np.full((wsz, wsz), 255, dtype=np.uint8),
        np.clip(w_rgh * 255.0, 0, 255).astype(np.uint8),
        np.clip(w_met * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(w_orm).save(p_w_orm, optimize=True)
    Image.fromarray(_height_to_normal(w_hgt, strength=2.4)).save(p_w_nrm, optimize=True)
    paths["organic"] = (p_w_alb, p_w_orm, p_w_nrm)

    # -----------------------------------------------------------------------
    # 4. SOFT TEXTILES & PAPER BLOCKS (1024 x 1024)
    # -----------------------------------------------------------------------
    tsz = 1024
    t_alb = np.zeros((tsz, tsz, 3), dtype=np.float32)
    t_rgh = np.full((tsz, tsz), 0.88, dtype=np.float32)
    t_hgt = np.full((tsz, tsz), 0.5, dtype=np.float32)

    ty, tx = np.mgrid[0:512, 0:512].astype(np.float32)
    tn = _fbm2d(512, 512, seed=401, octaves=3, base_grid=12)

    # TL (0..512, 0..512): Olive-Drab Ballistic Canvas (duffel body)
    weave = (np.sin(tx * 1.6) * np.sin(ty * 1.6)) * 0.5 + 0.5
    ripstop = (((tx.astype(np.int32) % 24) == 0) | ((ty.astype(np.int32) % 24) == 0)).astype(np.float32)
    t_alb[0:512, 0:512] = np.array([78, 86, 59]) * (0.88 + 0.14 * tn[:, :, None] + 0.06 * weave[:, :, None] + 0.05 * ripstop[:, :, None])
    t_rgh[0:512, 0:512] = 0.88
    t_hgt[0:512, 0:512] = 0.5 + weave * 0.10 + ripstop * 0.12

    # TR (0..512, 512..1024): Dark Olive Heavy Webbing Straps (herringbone ribs)
    rib = np.sin(ty * 0.9 + np.abs((tx % 32.0) - 16.0) * 0.45) * 0.5 + 0.5
    t_alb[0:512, 512:1024] = np.array([48, 55, 38]) * (0.86 + 0.20 * rib[:, :, None])
    t_rgh[0:512, 512:1024] = 0.82
    t_hgt[0:512, 512:1024] = 0.5 + rib * 0.22

    # BL (512..1024, 0..512): Dark-Slate Diamond-Quilted Ripstop (camp slippers!)
    u_q = ((tx + ty) % 64.0) / 64.0
    v_q = ((tx - ty) % 64.0) / 64.0
    puff = np.sin(u_q * math.pi) * np.sin(v_q * math.pi)
    seam_q = ((np.abs(u_q - 0.5) > 0.46) | (np.abs(v_q - 0.5) > 0.46)).astype(np.float32)
    t_alb[512:1024, 0:512] = np.array([54, 62, 74]) * (0.86 + 0.22 * puff[:, :, None] - 0.18 * seam_q[:, :, None])
    t_rgh[512:1024, 0:512] = 0.80 + 0.10 * seam_q
    t_hgt[512:1024, 0:512] = 0.35 + puff * 0.42 - seam_q * 0.18

    # BR (512..1024, 512..1024): Top half Cream Shearling Fleece, Bottom half Striated Paper Pages
    fl = _fbm2d(256, 512, seed=409, octaves=4, base_grid=32)
    t_alb[512:768, 512:1024] = np.array([232, 224, 202]) * (0.86 + 0.20 * fl[:, :, None])
    t_rgh[512:768, 512:1024] = 0.96
    t_hgt[512:768, 512:1024] = 0.5 + (fl - 0.5) * 0.36

    py_p = np.arange(256, dtype=np.float32)[:, None]
    pages = np.sin(py_p * 1.8) * 0.5 + 0.5
    t_alb[768:1024, 512:1024] = np.array([238, 230, 212]) * (0.90 + 0.12 * pages[:, :, None])
    t_rgh[768:1024, 512:1024] = 0.84
    t_hgt[768:1024, 512:1024] = 0.5 + (pages - 0.5) * 0.24

    p_t_alb = os.path.join(tex_dir, "textiles_soft_albedo.png")
    p_t_orm = os.path.join(tex_dir, "textiles_soft_orm.png")
    p_t_nrm = os.path.join(tex_dir, "textiles_soft_normal.png")
    Image.fromarray(np.clip(t_alb, 0, 255).astype(np.uint8)).save(p_t_alb, optimize=True)
    t_orm = np.stack([
        np.full((tsz, tsz), 255, dtype=np.uint8),
        np.clip(t_rgh * 255.0, 0, 255).astype(np.uint8),
        np.zeros((tsz, tsz), dtype=np.uint8),
    ], axis=-1)
    Image.fromarray(t_orm).save(p_t_orm, optimize=True)
    Image.fromarray(_height_to_normal(t_hgt, strength=2.6)).save(p_t_nrm, optimize=True)
    paths["textiles"] = (p_t_alb, p_t_orm, p_t_nrm)

    print(f"[H2_B4_TEX] Generated all 4 crisp 2K/1K PBR texture sets in: {tex_dir}")
    return paths


# ===========================================================================
# PART 2: BLENDER 5.3.1 HERO PROP GEOMETRY & GLB EXPORT
# ===========================================================================

def _ensure_textures(tex_dir: str) -> dict:
    """Ensure all textures exist; invoke system `py` if PIL is absent inside Blender."""
    expected = {
        "atlas": (
            os.path.join(tex_dir, "hero_print_atlas_albedo.png"),
            os.path.join(tex_dir, "hero_print_atlas_orm.png"),
            os.path.join(tex_dir, "hero_print_atlas_normal.png"),
        ),
        "metals": (
            os.path.join(tex_dir, "metals_albedo.png"),
            os.path.join(tex_dir, "metals_orm.png"),
            os.path.join(tex_dir, "metals_normal.png"),
        ),
        "organic": (
            os.path.join(tex_dir, "wood_cork_organic_albedo.png"),
            os.path.join(tex_dir, "wood_cork_organic_orm.png"),
            os.path.join(tex_dir, "wood_cork_organic_normal.png"),
        ),
        "textiles": (
            os.path.join(tex_dir, "textiles_soft_albedo.png"),
            os.path.join(tex_dir, "textiles_soft_orm.png"),
            os.path.join(tex_dir, "textiles_soft_normal.png"),
        ),
    }
    try:
        import PIL  # noqa: F401
        generate_all_textures(tex_dir)
    except ImportError:
        cmd = ["py", SCRIPT_PATH, "--gen-textures-only", tex_dir]
        print(f"[H2_B4] Invoking system Python for 2K PIL textures: {' '.join(cmd)}")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.stdout:
            print(res.stdout.strip())
        if res.returncode != 0:
            if res.stderr:
                print(res.stderr.strip())
            raise RuntimeError(f"Texture generation failed with code {res.returncode}")
    for k, triple in expected.items():
        for p in triple:
            if not os.path.exists(p):
                raise FileNotFoundError(f"Missing generated texture: {p}")
    return expected


def _build_pbr_materials(tex_paths: dict) -> dict:
    """Create exactly 5 clean glTF-ready Principled BSDF materials (budget <= 6)."""
    import bpy

    def make_textured_mat(name: str, alb_p: str, orm_p: str, nrm_p: str, nrm_str: float = 0.75):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        # Albedo (sRGB)
        t_alb = nt.nodes.new("ShaderNodeTexImage")
        img_a = bpy.data.images.load(alb_p, check_existing=True)
        img_a.pack()
        t_alb.image = img_a
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

        # ORM (Non-Color: R=AO, G=Roughness, B=Metallic)
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        img_o = bpy.data.images.load(orm_p, check_existing=True)
        img_o.colorspace_settings.name = "Non-Color"
        img_o.pack()
        t_orm.image = img_o
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        # glTF Occlusion group node hook (optional, clean AO support)
        # Normal Map (Non-Color)
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        img_n = bpy.data.images.load(nrm_p, check_existing=True)
        img_n.colorspace_settings.name = "Non-Color"
        img_n.pack()
        t_nrm.image = img_n
        nrm_node = nt.nodes.new("ShaderNodeNormalMap")
        nrm_node.inputs["Strength"].default_value = nrm_str
        nt.links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
        nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    mats = {}
    mats["atlas"] = make_textured_mat("Mat_HeroPrintAtlas_2K", *tex_paths["atlas"], nrm_str=0.65)
    mats["metals"] = make_textured_mat("Mat_Metals_PBR", *tex_paths["metals"], nrm_str=0.55)
    mats["organic"] = make_textured_mat("Mat_WoodCorkOrganic_PBR", *tex_paths["organic"], nrm_str=0.80)
    mats["textiles"] = make_textured_mat("Mat_TextilesSoft_PBR", *tex_paths["textiles"], nrm_str=0.85)

    # 5th material: Crystal-clear borosilicate optical glass (crisp specular, zero milky washout!)
    gmat = bpy.data.materials.new(name="Mat_OpticalGlass_PBR")
    gmat.use_nodes = True
    nt = gmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.72, 0.86, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.50
    bsdf.inputs["Alpha"].default_value = 0.16
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(gmat, "blend_method"):
        gmat.blend_method = "BLEND"
    gmat.use_backface_culling = True
    mats["glass"] = gmat
    return mats


# ---------------------------------------------------------------------------
# BMESH GEOMETRY & UV HELPERS (ALL COORDS IN BLENDER Z-UP: +X_gd=+X, +Y_gd=+Z, +Z_gd=-Y)
# ---------------------------------------------------------------------------

MAT_ORDER = ["atlas", "metals", "organic", "textiles", "glass"]
MAT_IDX = {k: i for i, k in enumerate(MAT_ORDER)}


def _uv_rect(key: str, pad_px: float = 2.0):
    """Return (u0, v0_bottom, u1, v1_top) in Blender UV [0..1] for an atlas key."""
    x0, y0, x1, y1 = UV_RECTS[key]
    u0 = (x0 + pad_px) / float(ATLAS_SZ)
    u1 = (x1 - pad_px) / float(ATLAS_SZ)
    v1 = 1.0 - (y0 + pad_px) / float(ATLAS_SZ)  # top of image -> high V
    v0 = 1.0 - (y1 - pad_px) / float(ATLAS_SZ)  # bottom of image -> low V
    return (u0, v0, u1, v1)


def _swatch_uv(u0: float, v0: float, u1: float, v1: float):
    """Map [0..1] top-down texture fraction into Blender UV (u0, v0_bottom, u1, v1_top)."""
    return (u0, 1.0 - v1, u1, 1.0 - v0)


# Convenient swatch UV boxes for our non-atlas PBR textures
SW_ALUM     = _swatch_uv(0.04, 0.04, 0.96, 0.22)
SW_STEEL    = _swatch_uv(0.04, 0.28, 0.96, 0.46)
SW_BRASS    = _swatch_uv(0.04, 0.54, 0.96, 0.72)
SW_CHROME   = _swatch_uv(0.04, 0.78, 0.46, 0.96)
SW_GUNMETAL = _swatch_uv(0.54, 0.78, 0.96, 0.96)

SW_WALNUT   = _swatch_uv(0.02, 0.02, 0.48, 0.48)
SW_CORK     = _swatch_uv(0.52, 0.02, 0.98, 0.48)
SW_REGOLITH = _swatch_uv(0.02, 0.52, 0.48, 0.98)
SW_RUBBER   = _swatch_uv(0.52, 0.52, 0.73, 0.61)
SW_EMERALD  = _swatch_uv(0.77, 0.52, 0.98, 0.61)
SW_CRIMSON  = _swatch_uv(0.52, 0.64, 0.73, 0.73)
SW_COFFEE   = _swatch_uv(0.77, 0.64, 0.98, 0.73)
SW_GREEN_GL = _swatch_uv(0.52, 0.77, 0.73, 0.86)
SW_CREAM_GL = _swatch_uv(0.77, 0.77, 0.98, 0.86)
SW_NAVY_CL  = _swatch_uv(0.52, 0.89, 0.73, 0.98)
SW_OCHRE_PN = _swatch_uv(0.77, 0.89, 0.98, 0.98)

SW_OLIVE_CN = _swatch_uv(0.02, 0.02, 0.48, 0.48)
SW_WEBBING  = _swatch_uv(0.52, 0.02, 0.98, 0.48)
SW_QUILTED  = _swatch_uv(0.02, 0.52, 0.48, 0.98)
SW_FLEECE   = _swatch_uv(0.52, 0.52, 0.98, 0.73)
SW_PAGES    = _swatch_uv(0.52, 0.77, 0.98, 0.98)


def _apply_box_uv(bm, faces, uv_box, mat_key: str, smooth: bool = False):
    """Assign material index & clean triplanar-projected UVs into `uv_box` for given faces."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    mi = MAT_IDX[mat_key]
    if not faces:
        return
    # Compute local bbox of these faces for normalized UV mapping
    xs = [v.co.x for f in faces for v in f.verts]
    ys = [v.co.y for f in faces for v in f.verts]
    zs = [v.co.z for f in faces for v in f.verts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    z0, z1 = min(zs), max(zs)
    dx = max(x1 - x0, 1e-5)
    dy = max(y1 - y0, 1e-5)
    dz = max(z1 - z0, 1e-5)

    for f in faces:
        f.material_index = mi
        f.smooth = smooth
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                lu = (co.x - x0) / dx
                lv = (co.y - y0) / dy
            elif ay >= ax:
                lu = (co.x - x0) / dx
                lv = (co.z - z0) / dz
            else:
                lu = (co.y - y0) / dy
                lv = (co.z - z0) / dz
            loop[uv_layer].uv = (u0 + lu * (u1 - u0), v0 + lv * (v1 - v0))


def _add_box(bm, size, center, mat_key, uv_box, rot_euler=(0, 0, 0), bevel=0.0, bevel_segs=1, smooth=False):
    import bmesh
    from mathutils import Euler, Matrix, Vector
    sx, sy, sz = size
    # Build in temporary bmesh so bevel is cleanly isolated
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector((sx, sy, sz)), verts=tmp.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel,
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    xform = Matrix.Translation(Vector(center)) @ rot_m
    bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts)
    tmp.normal_update()
    _apply_box_uv(tmp, list(tmp.faces), uv_box, mat_key, smooth=smooth)
    _merge_bmesh(bm, tmp)
    tmp.free()


def _add_front_card(bm, width, height, thickness, center, uv_rect, rot_euler=(0, 0, 0), edge_mat="atlas", edge_uv=None):
    """
    Create a crisp thin 3D rectangular card/plate whose FRONT face (-Y_bl -> +Z_gd)
    maps exactly [u0..u1, v0..v1] left-to-right, bottom-to-top!
    """
    import bmesh
    from mathutils import Euler, Matrix, Vector
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector((width, thickness, height)), verts=tmp.verts)
    tmp.normal_update()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    eu0, ev0, eu1, ev1 = edge_uv if edge_uv else (u0 + 0.002, v0 + 0.002, u0 + 0.012, v0 + 0.012)
    for f in tmp.faces:
        f.smooth = False
        if f.normal.y < -0.5:
            # Front face facing -Y_bl (+Z_gd)! Left is -X, Right is +X, Bottom is -Z, Top is +Z
            f.material_index = MAT_IDX["atlas"]
            for loop in f.loops:
                co = loop.vert.co
                lu = (co.x / width) + 0.5
                lv = (co.z / height) + 0.5
                loop[uv_layer].uv = (u0 + lu * (u1 - u0), v0 + lv * (v1 - v0))
        else:
            f.material_index = MAT_IDX[edge_mat]
            for loop in f.loops:
                loop[uv_layer].uv = (eu0, ev0)
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=tmp.verts)
    _merge_bmesh(bm, tmp)
    tmp.free()


def _add_top_plate(bm, width_x, depth_y, thickness_z, center, uv_rect, rot_euler=(0, 0, 0), edge_mat="atlas", edge_uv=None):
    """
    Create a horizontal 3D plate whose TOP face (+Z_bl -> +Y_gd) maps cleanly
    for a viewer looking down toward the South wall (+Y_bl = top of graphic, +X_bl = right)!
    """
    import bmesh
    from mathutils import Euler, Matrix, Vector
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=Vector((width_x, depth_y, thickness_z)), verts=tmp.verts)
    tmp.normal_update()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    eu0, ev0, eu1, ev1 = edge_uv if edge_uv else (u0 + 0.002, v0 + 0.002, u0 + 0.012, v0 + 0.012)
    for f in tmp.faces:
        f.smooth = False
        if f.normal.z > 0.5:
            f.material_index = MAT_IDX["atlas"]
            for loop in f.loops:
                co = loop.vert.co
                lu = (co.x / width_x) + 0.5
                lv = (co.y / depth_y) + 0.5  # +Y_bl (-Z_gd, far edge) -> top of graphic (v1)!
                loop[uv_layer].uv = (u0 + lu * (u1 - u0), v0 + lv * (v1 - v0))
        else:
            f.material_index = MAT_IDX[edge_mat]
            for loop in f.loops:
                loop[uv_layer].uv = (eu0, ev0)
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=tmp.verts)
    _merge_bmesh(bm, tmp)
    tmp.free()


def _add_cylinder(bm, r1, r2, depth, segs, center, mat_key, uv_box, rot_euler=(0, 0, 0), smooth=True, cap=True):
    import bmesh
    from mathutils import Euler, Matrix, Vector
    tmp = bmesh.new()
    bmesh.ops.create_cone(
        tmp,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=r1,
        radius2=r2,
        depth=depth,
    )
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=tmp.verts)
    tmp.normal_update()
    _apply_box_uv(tmp, list(tmp.faces), uv_box, mat_key, smooth=smooth)
    _merge_bmesh(bm, tmp)
    tmp.free()


def _add_lathe(bm, profile_rz, segs, center, mat_key, uv_box, rot_euler=(0, 0, 0),
               cyl_uv_wrap=False, wrap_angle_offset=0.0, smooth=True, close_caps=False):
    """
    Revolve a 2D (radius, z) profile cleanly around Z axis.
    If cyl_uv_wrap=True, maps circumference cleanly onto uv_box (with u=0.5 facing -Y_bl / +Z_gd!).
    """
    import bmesh
    from mathutils import Euler, Matrix, Vector
    tmp = bmesh.new()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    mi = MAT_IDX[mat_key]

    rings = []
    n_p = len(profile_rz)
    zs = [p[1] for p in profile_rz]
    z_min, z_max = min(zs), max(zs)
    dz = max(z_max - z_min, 1e-5)

    for r, z in profile_rz:
        ring = []
        for s in range(segs):
            # Angle so s = segs/2 sits at -Y_bl (+Z_gd, facing room!), u goes left-to-right across front!
            ang = (s / float(segs)) * 2.0 * math.pi + math.pi * 0.5 + wrap_angle_offset
            ring.append(tmp.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)

    tmp.verts.ensure_lookup_table()
    for pi in range(n_p - 1):
        rA = rings[pi]
        rB = rings[pi + 1]
        vA = (profile_rz[pi][1] - z_min) / dz
        vB = (profile_rz[pi + 1][1] - z_min) / dz
        for s in range(segs):
            sn = (s + 1) % segs
            uA = s / float(segs)
            uB = (s + 1) / float(segs)
            try:
                f = tmp.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
            except ValueError:
                continue
            f.material_index = mi
            f.smooth = smooth
            if cyl_uv_wrap:
                uvs = [
                    (u0 + uA * (u1 - u0), v0 + vA * (v1 - v0)),
                    (u0 + uB * (u1 - u0), v0 + vA * (v1 - v0)),
                    (u0 + uB * (u1 - u0), v0 + vB * (v1 - v0)),
                    (u0 + uA * (u1 - u0), v0 + vB * (v1 - v0)),
                ]
            else:
                uvs = [
                    (u0 + (uA % 1.0) * (u1 - u0), v0 + vA * (v1 - v0)),
                    (u0 + (uB % 1.0) * (u1 - u0), v0 + vA * (v1 - v0)),
                    (u0 + (uB % 1.0) * (u1 - u0), v0 + vB * (v1 - v0)),
                    (u0 + (uA % 1.0) * (u1 - u0), v0 + vB * (v1 - v0)),
                ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    if close_caps and len(rings) >= 2:
        for end_ring, flip in [(rings[0], True), (rings[-1], False)]:
            verts_cap = list(reversed(end_ring)) if flip else list(end_ring)
            try:
                fc = tmp.faces.new(verts_cap)
                fc.material_index = mi
                fc.smooth = False
                for loop in fc.loops:
                    loop[uv_layer].uv = ((u0 + u1) * 0.5, (v0 + v1) * 0.5)
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=tmp.verts)
    _merge_bmesh(bm, tmp)
    tmp.free()


def _add_tube_path(bm, pts, radii, segs, mat_key, uv_box, closed_loop=False, cap_ends=True, smooth=True):
    """Sweep a circular cross-section along an arbitrary 3D polyline (for handles, meridian arc, wire rings)."""
    import bmesh
    from mathutils import Vector
    tmp = bmesh.new()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_box
    mi = MAT_IDX[mat_key]

    vecs = [Vector(p) for p in pts]
    n = len(vecs)
    rings = []
    prev_nrm = None

    for i in range(n):
        if closed_loop:
            tang = (vecs[(i + 1) % n] - vecs[(i - 1) % n]).normalized()
        elif i == 0:
            tang = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            tang = (vecs[-1] - vecs[-2]).normalized()
        else:
            tang = (vecs[i + 1] - vecs[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, 1))
        if prev_nrm is None:
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            nrm = tang.cross(ref).normalized()
        else:
            nrm = (prev_nrm - tang * prev_nrm.dot(tang))
            if nrm.length < 1e-6:
                ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
                nrm = tang.cross(ref).normalized()
            else:
                nrm.normalize()
        prev_nrm = nrm
        binrm = tang.cross(nrm).normalized()
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * 2.0 * math.pi
            p = vecs[i] + (nrm * math.cos(a) + binrm * math.sin(a)) * r
            ring.append(tmp.verts.new(p))
        rings.append(ring)

    span = n if closed_loop else n - 1
    for i in range(span):
        rA = rings[i]
        rB = rings[(i + 1) % n]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                f = tmp.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
            except ValueError:
                continue
            f.material_index = mi
            f.smooth = smooth
            for loop in f.loops:
                loop[uv_layer].uv = (
                    u0 + (s / float(segs)) * (u1 - u0),
                    v0 + (i / float(max(span, 1))) * (v1 - v0),
                )

    if cap_ends and not closed_loop:
        for ring, flip in [(rings[0], True), (rings[-1], False)]:
            vs = list(reversed(ring)) if flip else list(ring)
            try:
                fc = tmp.faces.new(vs)
                fc.material_index = mi
                fc.smooth = False
                for loop in fc.loops:
                    loop[uv_layer].uv = ((u0 + u1) * 0.5, (v0 + v1) * 0.5)
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    _merge_bmesh(bm, tmp)
    tmp.free()


def _merge_bmesh(dst, src):
    """Copy all geometry, material indices, smooth flags, and UVs from `src` into `dst`."""
    src.verts.index_update()
    dst_uv = dst.loops.layers.uv.verify()
    src_uv = src.loops.layers.uv.verify()
    vmap = {}
    for v in src.verts:
        vmap[v.index] = dst.verts.new(v.co)
    for f in src.faces:
        new_vs = [vmap[v.index] for v in f.verts]
        try:
            nf = dst.faces.new(new_vs)
        except ValueError:
            continue
        nf.material_index = f.material_index
        nf.smooth = f.smooth
        for dl, sl in zip(nf.loops, f.loops):
            dl[dst_uv].uv = sl[src_uv].uv.copy()


def _finalize_object(name: str, bm, mats: dict, ground_flush: bool = False):
    """Convert bmesh into a clean Blender Mesh Object with 5 material slots & optional z_min=0."""
    import bpy
    import bmesh
    from mathutils import Vector

    bm.normal_update()
    if ground_flush and len(bm.verts) > 0:
        min_z = min(v.co.z for v in bm.verts)
        if abs(min_z) > 1e-6:
            bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, -min_z)), verts=bm.verts)

    # Triangulate all faces so glTF exports clean MikkTSpace tangents with ZERO warnings!
    bmesh.ops.triangulate(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for k in MAT_ORDER:
        mesh.materials.append(mats[k])

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector((0.0, 0.0, 0.0))
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = Vector((1.0, 1.0, 1.0))
    return obj


# ===========================================================================
# HERO PROP 1: WallArt_South_HarlanSOPCard (0.84 x 0.48 m)
# ===========================================================================
def build_wallart_south_harlan_sop(mats: dict):
    import bmesh
    bm = bmesh.new()

    W, H = 0.84, 0.48
    frame_d = 0.020   # frame sits y_bl in [0.0, +0.020] (back at +0.020 kisses South wall!)
    rail_w = 0.024

    # 1. Brushed aluminum perimeter frame rails (4 clean beveled bars)
    # Top & bottom rails
    _add_box(bm, (W, frame_d, rail_w), (0.0, 0.010, H * 0.5 - rail_w * 0.5),
             "metals", SW_ALUM, bevel=0.0025, bevel_segs=2)
    _add_box(bm, (W, frame_d, rail_w), (0.0, 0.010, -H * 0.5 + rail_w * 0.5),
             "metals", SW_ALUM, bevel=0.0025, bevel_segs=2)
    # Left & right rails
    _add_box(bm, (rail_w, frame_d, H - rail_w * 2.0), (-W * 0.5 + rail_w * 0.5, 0.010, 0.0),
             "metals", SW_ALUM, bevel=0.0025, bevel_segs=2)
    _add_box(bm, (rail_w, frame_d, H - rail_w * 2.0), (W * 0.5 - rail_w * 0.5, 0.010, 0.0),
             "metals", SW_ALUM, bevel=0.0025, bevel_segs=2)

    # 2. Recessed warm cork pinboard backing panel (front surface at y_bl = +0.006)
    _add_box(bm, (W - rail_w * 1.9, 0.012, H - rail_w * 1.9), (0.0, 0.012, 0.0),
             "organic", SW_CORK)

    # 3. Four brushed-steel corner mounting standoffs on the aluminum rails
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            _add_cylinder(
                bm, 0.007, 0.007, 0.006, 12,
                (sx * (W * 0.5 - 0.012), -0.002, sz * (H * 0.5 - 0.012)),
                "metals", SW_STEEL, rot_euler=(math.pi * 0.5, 0.0, 0.0),
            )

    # 4. Dr. Harlan Reeves' Laminated TIST Quick-Reference Card (left-center, proud of cork!)
    # Front face at y_bl = 0.0005, slight authentic hand-pinned tilt (-1.3 deg around Y_bl)
    sop_cx, sop_cz = -0.155, -0.004
    sop_w, sop_h = 0.455, 0.320
    _add_front_card(
        bm, sop_w, sop_h, 0.0035, (sop_cx, 0.0025, sop_cz),
        _uv_rect("harlan_sop"), rot_euler=(0.0, math.radians(-1.3), 0.0),
        edge_mat="organic", edge_uv=SW_CREAM_GL,
    )

    # 5. Ship 4 Boarding Pass (top-right, proud at y_bl = 0.002, tilt +2.4 deg)
    bp_cx, bp_cz = 0.232, 0.098
    bp_w, bp_h = 0.285, 0.130
    _add_front_card(
        bm, bp_w, bp_h, 0.003, (bp_cx, 0.0022, bp_cz),
        _uv_rect("boarding_pass"), rot_euler=(0.0, math.radians(2.4), 0.0),
        edge_mat="organic", edge_uv=SW_CREAM_GL,
    )

    # 6. Small cream-yellow handwritten sticky note tucked below boarding pass left
    sn_cx, sn_cz = 0.155, -0.088
    _add_front_card(
        bm, 0.108, 0.086, 0.0025, (sn_cx, 0.0028, sn_cz),
        _uv_rect("sticky_note"), rot_euler=(0.0, math.radians(-4.2), 0.0),
        edge_mat="organic", edge_uv=SW_OCHRE_PN,
    )

    # 7. Circular 3D Embroidered TIST University Seal Patch (bottom-right, 4 mm thick disc!)
    patch_cx, patch_cz = 0.305, -0.096
    patch_r = 0.066
    tmp = bmesh.new()
    segs = 28
    # Front disc facing -Y_bl (+Z_gd), back rim at cork
    f_verts = []
    b_verts = []
    for s in range(segs):
        a = (s / float(segs)) * 2.0 * math.pi
        px = patch_cx + patch_r * math.cos(a)
        pz = patch_cz + patch_r * math.sin(a)
        f_verts.append(tmp.verts.new((px, 0.0005, pz)))
        b_verts.append(tmp.verts.new((px, 0.0055, pz)))
    # Center front vertex for clean radial fan
    vc = tmp.verts.new((patch_cx, -0.0004, patch_cz))
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = _uv_rect("tist_seal")
    uc, vc_uv = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    ur, vr = (u1 - u0) * 0.49, (v1 - v0) * 0.49
    # Back center vertex so circular patch is a 100% closed manifold (clean outward normals!)
    vcb = tmp.verts.new((patch_cx, 0.0055, patch_cz))
    for s in range(segs):
        sn = (s + 1) % segs
        a0 = (s / float(segs)) * 2.0 * math.pi
        a1 = (sn / float(segs)) * 2.0 * math.pi
        # Front face normal pointing -Y_bl (+Z_gd): (vc, f_verts[s], f_verts[sn])
        ft = tmp.faces.new((vc, f_verts[s], f_verts[sn]))
        ft.material_index = MAT_IDX["atlas"]
        ft.smooth = True
        ft.loops[0][uv_layer].uv = (uc, vc_uv)
        ft.loops[1][uv_layer].uv = (uc + ur * math.cos(a0), vc_uv + vr * math.sin(a0))
        ft.loops[2][uv_layer].uv = (uc + ur * math.cos(a1), vc_uv + vr * math.sin(a1))
        # Back face cap
        fb = tmp.faces.new((vcb, b_verts[sn], b_verts[s]))
        fb.material_index = MAT_IDX["metals"]
        for loop in fb.loops:
            loop[uv_layer].uv = ((SW_BRASS[0] + SW_BRASS[2]) * 0.5, (SW_BRASS[1] + SW_BRASS[3]) * 0.5)
        # Merrowed rim band
        fs = tmp.faces.new((f_verts[s], b_verts[s], b_verts[sn], f_verts[sn]))
        fs.material_index = MAT_IDX["metals"]
        fs.smooth = True
        for loop in fs.loops:
            loop[uv_layer].uv = ((SW_BRASS[0] + SW_BRASS[2]) * 0.5, (SW_BRASS[1] + SW_BRASS[3]) * 0.5)
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    _merge_bmesh(bm, tmp)
    tmp.free()

    # 8. Sculpted 3D Dome Pushpins holding the cards
    pins = [
        (sop_cx - 0.195, sop_cz + 0.140, "organic", SW_CRIMSON),
        (sop_cx + 0.195, sop_cz + 0.132, "organic", SW_CRIMSON),
        (bp_cx - 0.115,  bp_cz + 0.044,  "metals",  SW_BRASS),
        (bp_cx + 0.118,  bp_cz + 0.052,  "metals",  SW_BRASS),
        (sn_cx + 0.004,  sn_cz + 0.032,  "metals",  SW_STEEL),
    ]
    for px, pz, pmat, puv in pins:
        # Stem + rounded dome head protruding toward -Y_bl
        _add_cylinder(bm, 0.0022, 0.0022, 0.007, 8, (px, -0.001, pz), "metals", SW_STEEL, rot_euler=(math.pi * 0.5, 0, 0))
        _add_cylinder(bm, 0.0068, 0.0052, 0.005, 12, (px, -0.0065, pz), pmat, puv, rot_euler=(math.pi * 0.5, 0, 0))

    return _finalize_object("WallArt_South_HarlanSOPCard", bm, mats, ground_flush=False)


# ===========================================================================
# HERO PROP 2: WallArt_North_BotanicalPress (0.60 x 0.42 m)
# ===========================================================================
def build_wallart_north_botanical_press(mats: dict):
    import bmesh
    bm = bmesh.new()

    W, H = 0.60, 0.42
    frame_d = 0.026   # back at y_bl = +0.020, front face of walnut molding at y_bl = -0.006
    rail_w = 0.028

    # 1. Slim oiled-walnut shadowbox perimeter frame (4 crisp beveled rails)
    _add_box(bm, (W, frame_d, rail_w), (0.0, 0.007, H * 0.5 - rail_w * 0.5),
             "organic", SW_WALNUT, bevel=0.003, bevel_segs=2)
    _add_box(bm, (W, frame_d, rail_w), (0.0, 0.007, -H * 0.5 + rail_w * 0.5),
             "organic", SW_WALNUT, bevel=0.003, bevel_segs=2)
    _add_box(bm, (rail_w, frame_d, H - rail_w * 2.0), (-W * 0.5 + rail_w * 0.5, 0.007, 0.0),
             "organic", SW_WALNUT, bevel=0.003, bevel_segs=2)
    _add_box(bm, (rail_w, frame_d, H - rail_w * 2.0), (W * 0.5 - rail_w * 0.5, 0.007, 0.0),
             "organic", SW_WALNUT, bevel=0.003, bevel_segs=2)

    # 2. Inner stepped warm brass rabbet accent trim around mat opening
    inner_w = W - rail_w * 2.0
    inner_h = H - rail_w * 2.0
    # Archival cream cotton-rag museum mat strips (4 strips framing the recessed herbarium window)
    mat_t = 0.036
    _add_box(bm, (inner_w, 0.008, mat_t), (0.0, 0.006, inner_h * 0.5 - mat_t * 0.5),
             "organic", SW_CREAM_GL, bevel=0.0015, bevel_segs=1)
    _add_box(bm, (inner_w, 0.008, mat_t), (0.0, 0.006, -inner_h * 0.5 + mat_t * 0.5),
             "organic", SW_CREAM_GL, bevel=0.0015, bevel_segs=1)
    _add_box(bm, (mat_t, 0.008, inner_h - mat_t * 2.0), (-inner_w * 0.5 + mat_t * 0.5, 0.006, 0.0),
             "organic", SW_CREAM_GL, bevel=0.0015, bevel_segs=1)
    _add_box(bm, (mat_t, 0.008, inner_h - mat_t * 2.0), (inner_w * 0.5 - mat_t * 0.5, 0.006, 0.0),
             "organic", SW_CREAM_GL, bevel=0.0015, bevel_segs=1)

    # 3. Recessed 2K Botanical Herbarium Plate (pressed oak leaf + Buttercrunch lettuce + Latin label!)
    plate_w = inner_w - mat_t * 1.92
    plate_h = inner_h - mat_t * 1.92
    _add_front_card(
        bm, plate_w, plate_h, 0.006, (0.0, 0.012, 0.0),
        _uv_rect("botanical"), edge_mat="organic", edge_uv=SW_CREAM_GL,
    )

    # 4. Solid back dust-cover board (so frame is sealed from every viewing angle)
    _add_box(bm, (W - 0.016, 0.005, H - 0.016), (0.0, 0.0175, 0.0), "organic", SW_WALNUT)

    # 5. Subtle brass corner splines on the walnut miter joints (fine woodworking craft!)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            _add_box(
                bm, (0.014, 0.002, 0.003),
                (sx * (W * 0.5 - 0.014), -0.0062, sz * (H * 0.5 - 0.014)),
                "metals", SW_BRASS, rot_euler=(0.0, sx * sz * math.pi * 0.25, 0.0),
            )

    return _finalize_object("WallArt_North_BotanicalPress", bm, mats, ground_flush=False)


# ===========================================================================
# HERO PROP 3: DeskProp_TISTMugAndLogbook (resting flush y_min = 0.0)
# ===========================================================================
def build_deskprop_tist_mug_and_logbook(mats: dict):
    import bmesh
    bm = bmesh.new()

    # Anchor world pos in H2 B4 (in_dir = -1.0): (desk_cx - 0.48, desk_top_y, in_z0 + 0.30) = (6.60, 0.961, -2.025)
    # Remember Blender +X = Godot +X, Blender +Y = Godot -Z (toward wall), Blender -Y = Godot +Z (toward player)!
    # Mug & Coaster at local (-0.06, +0.08) -> world (6.54, in_z0 + 0.22): clear of monitor, mouse & desk mat!
    # Open Notebook + Pencil at local (-0.09, -0.14) -> world (6.51, in_z0 + 0.44): generous room beside mouse!

    mx, my = -0.06, 0.08

    # 1. Beveled natural cork coaster (r = 0.050 m, h = 0.007 m, flush at z = 0.0)
    coaster_prof = [
        (0.048, 0.000), (0.050, 0.0015), (0.050, 0.0055),
        (0.047, 0.007), (0.001, 0.007),
    ]
    _add_lathe(bm, coaster_prof, 24, (mx, my, 0.0), "organic", SW_CORK, smooth=True, close_caps=True)

    # 2. Iconic TIST University Ceramic Coffee Mug (sitting cleanly on cork coaster z = 0.007!)
    mug_z0 = 0.007
    # Outer glazed stoneware body with subtle ceramic taper, rounded foot & rim lip (maps atlas mug_wrap!)
    outer_prof = [
        (0.036, 0.000), (0.039, 0.004), (0.041, 0.018), (0.0415, 0.050),
        (0.042, 0.084), (0.043, 0.093), (0.041, 0.096),
    ]
    # Rotate wrap gently (+0.06 rad) so full "TEXAS INST. SCI. & TECH." crest faces right at the player!
    _add_lathe(
        bm, outer_prof, 28, (mx, my, mug_z0), "atlas", _uv_rect("mug_wrap", pad_px=4.0),
        cyl_uv_wrap=True, wrap_angle_offset=0.06, smooth=True, close_caps=False,
    )
    # Glazed cream interior cavity wall + recessed bottom
    inner_prof = [
        (0.041, 0.096), (0.038, 0.096), (0.0365, 0.092),
        (0.0355, 0.072), (0.034, 0.012), (0.001, 0.010),
    ]
    _add_lathe(bm, inner_prof, 24, (mx, my, mug_z0), "organic", SW_CREAM_GL, smooth=True, close_caps=False)
    # Flat bottom ceramic disc
    _add_cylinder(bm, 0.036, 0.036, 0.003, 20, (mx, my, mug_z0 + 0.0015), "organic", SW_CREAM_GL)
    # Glossy dark-roast coffee meniscus inside mug (75% full!)
    _add_cylinder(bm, 0.0355, 0.0355, 0.003, 22, (mx, my, mug_z0 + 0.074), "organic", SW_COFFEE)

    # Curved organic ceramic C-handle (swept tube on the -X / left side of mug, angled slightly toward player)
    h_ang = math.radians(205.0)
    ca, sa = math.cos(h_ang), math.sin(h_ang)
    handle_pts = []
    for t_i in range(11):
        t = t_i / 10.0  # 0 (top attachment) -> 1 (bottom attachment)
        z_h = mug_z0 + 0.078 - t * 0.056
        out_r = 0.039 + 0.025 * math.sin(t * math.pi) ** 0.72
        handle_pts.append((mx + ca * out_r, my + sa * out_r, z_h))
    _add_tube_path(bm, handle_pts, 0.0058, 10, "organic", SW_CREAM_GL, cap_ends=True, smooth=True)

    # 3. Open Spiral TIST Lab SOP Field Notebook ("SOP-101 / RUN 01")
    # Compact pocket field notebook open spread: 0.178 m W x 0.130 m D, thick 7 mm rigid hardcover
    # base clears the 6 mm leather desk-mat edge with ZERO bleed-through!
    nx, ny = -0.106, -0.138
    nyaw = math.radians(8.0)  # natural relaxed desk angle
    # Sturdy forest-green hardcover back board (0.0075 m thick so pages sit cleanly above 6 mm desk mat!)
    _add_box(bm, (0.186, 0.138, 0.0075), (nx, ny, 0.00375),
             "organic", SW_GREEN_GL, rot_euler=(0.0, 0.0, nyaw), bevel=0.0012, bevel_segs=1)
    # Striated ivory page block underneath open spread (z in [0.0075 .. 0.0165])
    _add_box(bm, (0.176, 0.128, 0.009), (nx, ny, 0.0120),
             "textiles", SW_PAGES, rot_euler=(0.0, 0.0, nyaw))
    # Sculpted curved twin-page top surface with gentle organic center gutter dip!
    import bmesh as _bm
    from mathutils import Euler, Matrix, Vector
    tmp = _bm.new()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = _uv_rect("open_notebook", pad_px=2.0)
    cols = 14
    rows = 4
    pw, pd = 0.176, 0.128
    grid = []
    for r in range(rows + 1):
        row_v = []
        fv = r / float(rows)
        ly = (fv - 0.5) * pd
        for c in range(cols + 1):
            fu = c / float(cols)
            lx = (fu - 0.5) * pw
            # Realistic twin open-page arch (dips gently into spiral binding gutter at fu=0.5)
            side_t = abs(fu - 0.5) * 2.0  # 0 at gutter, 1 at outer page edge
            arch_z = 0.0168 + 0.0042 * math.sin(side_t * math.pi) - 0.0022 * math.exp(-((fu - 0.5) / 0.06) ** 2)
            row_v.append(tmp.verts.new((lx, ly, arch_z)))
        grid.append(row_v)
    for r in range(rows):
        for c in range(cols):
            f = tmp.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            f.material_index = MAT_IDX["atlas"]
            f.smooth = True
            uvs = [
                (u0 + (c / float(cols)) * (u1 - u0), v0 + (r / float(rows)) * (v1 - v0)),
                (u0 + ((c + 1) / float(cols)) * (u1 - u0), v0 + (r / float(rows)) * (v1 - v0)),
                (u0 + ((c + 1) / float(cols)) * (u1 - u0), v0 + ((r + 1) / float(rows)) * (v1 - v0)),
                (u0 + (c / float(cols)) * (u1 - u0), v0 + ((r + 1) / float(rows)) * (v1 - v0)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    rot_m = Euler((0.0, 0.0, nyaw), "XYZ").to_matrix().to_4x4()
    _bm.ops.transform(tmp, matrix=Matrix.Translation(Vector((nx, ny, 0.0))) @ rot_m, verts=tmp.verts)
    tmp.normal_update()
    _merge_bmesh(bm, tmp)
    tmp.free()

    # 11 crisp metallic spiral wire binding rings along the center spine
    cn, sn = math.cos(nyaw), math.sin(nyaw)
    for wi in range(11):
        ly = -0.052 + wi * 0.0104
        ring_pts = []
        for si in range(9):
            a = -0.35 + (si / 8.0) * (math.pi + 0.70)
            lx = 0.0085 * math.cos(a)
            lz = 0.0155 + 0.0085 * math.sin(a)
            wx = nx + lx * cn - ly * sn
            wy = ny + lx * sn + ly * cn
            ring_pts.append((wx, wy, lz))
        _add_tube_path(bm, ring_pts, 0.0011, 6, "metals", SW_STEEL, cap_ends=False, smooth=True)

    # 4. Precision Mechanical Drafting Pencil resting diagonally across the right page!
    px, py, pz = nx + 0.044, ny - 0.006, 0.0242
    pyaw = nyaw - math.radians(24.0)
    # Pencil axis lies along local Y (rotated around X by 90 deg, then Z by pyaw)
    cp, sp = math.cos(pyaw), math.sin(pyaw)

    def pencil_pt(s_along):
        return (px - sp * s_along, py + cp * s_along, pz)

    # Gunmetal hexagonal body + brass knurled grip + chrome tapered tip + clip + click cap
    _add_cylinder(bm, 0.0042, 0.0042, 0.102, 6, pencil_pt(0.0), "metals", SW_GUNMETAL,
                  rot_euler=(math.pi * 0.5, 0.0, pyaw), smooth=False)
    _add_cylinder(bm, 0.0044, 0.0044, 0.028, 12, pencil_pt(0.052), "metals", SW_BRASS,
                  rot_euler=(math.pi * 0.5, 0.0, pyaw), smooth=True)
    _add_cylinder(bm, 0.0042, 0.0008, 0.018, 10, pencil_pt(0.075), "metals", SW_CHROME,
                  rot_euler=(math.pi * 0.5, 0.0, pyaw), smooth=True)
    _add_cylinder(bm, 0.0036, 0.0036, 0.014, 10, pencil_pt(-0.058), "metals", SW_CHROME,
                  rot_euler=(math.pi * 0.5, 0.0, pyaw), smooth=True)
    # Slim pocket clip on top of pencil barrel
    clip_c = (px - sp * (-0.032), py + cp * (-0.032), pz + 0.0056)
    _add_box(bm, (0.0022, 0.036, 0.0015), clip_c, "metals", SW_CHROME, rot_euler=(0.0, 0.0, pyaw))

    return _finalize_object("DeskProp_TISTMugAndLogbook", bm, mats, ground_flush=True)


# ===========================================================================
# HERO PROP 4: DeskProp_SeedTinAndMagnifier (resting flush y_min = 0.0)
# ===========================================================================
def build_deskprop_seed_tin_and_magnifier(mats: dict):
    import bmesh
    bm = bmesh.new()

    # Anchor world pos in H2 B4 (in_dir = -1.0): (desk_cx + 0.46, desk_top_y, in_z0 + 0.42) = (7.54, 0.961, -1.905)
    # Open right-side desk stage under warm desk lamp! Local span roughly X in [-0.15..+0.17], Y in [-0.13..+0.14].

    # 1. Brushed Stainless Airtight TIST Seed Sample Tin (back-left of vignette)
    tx, ty = -0.042, 0.036
    tyaw = math.radians(-11.0)
    tw, td, th = 0.165, 0.106, 0.048
    # Lower tin body (beveled brushed stainless)
    _add_box(bm, (tw, td, th), (tx, ty, th * 0.5),
             "metals", SW_STEEL, rot_euler=(0.0, 0.0, tyaw), bevel=0.004, bevel_segs=2)
    # Rolled airtight sealing collar lip + front latch clasp
    ct, st = math.cos(tyaw), math.sin(tyaw)
    _add_box(bm, (tw + 0.006, td + 0.006, 0.006), (tx, ty, th - 0.004),
             "metals", SW_ALUM, rot_euler=(0.0, 0.0, tyaw), bevel=0.0015, bevel_segs=1)
    # Front stainless toggle clasp facing -Y_bl (+Z_gd)
    clasp_x = tx + st * (td * 0.5 + 0.004)
    clasp_y = ty - ct * (td * 0.5 + 0.004)
    _add_box(bm, (0.022, 0.007, 0.022), (clasp_x, clasp_y, th * 0.55),
             "metals", SW_GUNMETAL, rot_euler=(0.0, 0.0, tyaw), bevel=0.0015, bevel_segs=1)
    # Hinged top lid (slightly cracked open 7 deg? Or seated cleanly flush with crisp readable top label!)
    # Seated neatly closed with raised embossed rim + crisp 2K top label plate so text reads razor-sharp!
    _add_box(bm, (tw + 0.005, td + 0.005, 0.010), (tx, ty, th + 0.004),
             "metals", SW_STEEL, rot_euler=(0.0, 0.0, tyaw), bevel=0.0025, bevel_segs=2)
    _add_top_plate(
        bm, tw - 0.016, td - 0.016, 0.002, (tx, ty, th + 0.0096),
        _uv_rect("seed_tin_lid", pad_px=2.0), rot_euler=(0.0, 0.0, tyaw),
        edge_mat="organic", edge_uv=SW_CREAM_GL,
    )
    # Twin rear stainless hinges along back (+Y) edge
    for hx_loc in (-0.048, 0.048):
        hx = tx + ct * hx_loc - st * (td * 0.5 + 0.003)
        hy = ty + st * hx_loc + ct * (td * 0.5 + 0.003)
        _add_cylinder(bm, 0.0038, 0.0038, 0.018, 8, (hx, hy, th), "metals", SW_ALUM,
                      rot_euler=(0.0, math.pi * 0.5, tyaw))

    # 2. Three Tiny Labeled Glass Seed Vials clustered right in front of the seed tin!
    vials = [
        (-0.088, -0.068, "vial_lettuce", SW_EMERALD,  SW_OCHRE_PN),  # Buttercrunch
        (-0.054, -0.076, "vial_tomato",  SW_CRIMSON,  SW_OCHRE_PN),  # Red Robin
        (-0.022, -0.062, "vial_potato",  SW_WALNUT,   SW_CORK),      # Norland
    ]
    for vx, vy, v_lbl, cap_uv, seed_uv in vials:
        # Inner seed fill at bottom half of vial
        _add_cylinder(bm, 0.0085, 0.0085, 0.020, 12, (vx, vy, 0.012), "organic", seed_uv)
        # Borosilicate glass vial body
        _add_cylinder(bm, 0.0105, 0.0105, 0.044, 14, (vx, vy, 0.022), "glass", SW_CHROME)
        # Wrap-around cultivar label on upper-mid vial
        _add_lathe(
            bm, [(0.0108, 0.016), (0.0108, 0.034)], 14, (vx, vy, 0.0),
            "atlas", _uv_rect(v_lbl, pad_px=1.0), cyl_uv_wrap=True, smooth=True,
        )
        # Color-coded tapered stopper cap
        _add_cylinder(bm, 0.0082, 0.0098, 0.011, 12, (vx, vy, 0.046), "organic", cap_uv)

    # 3. Chrome Folding 10x Botanical Loupe (unfolded on desk front-center!)
    lx, ly = 0.048, -0.074
    lyaw = math.radians(28.0)
    cl, sl = math.cos(lyaw), math.sin(lyaw)
    # Teardrop swing-out protective chrome shell (angled 58 deg away from lens barrel)
    shell_yaw = lyaw + math.radians(58.0)
    cs, ss = math.cos(shell_yaw), math.sin(shell_yaw)
    _add_box(bm, (0.042, 0.026, 0.016), (lx + cs * 0.018, ly + ss * 0.018, 0.009),
             "metals", SW_CHROME, rot_euler=(0.0, 0.0, shell_yaw), bevel=0.004, bevel_segs=2)
    # Pivot rivet pin
    _add_cylinder(bm, 0.0035, 0.0035, 0.020, 10, (lx, ly, 0.010), "metals", SW_GUNMETAL)
    # Swung-out machined chrome lens bezel housing + optical glass triplet lens
    lens_cx = lx - cl * 0.020
    lens_cy = ly - sl * 0.020
    _add_lathe(
        bm,
        [(0.0155, 0.001), (0.0165, 0.003), (0.0165, 0.015), (0.0150, 0.017), (0.0125, 0.017), (0.0125, 0.002)],
        20, (lens_cx, lens_cy, 0.0), "metals", SW_CHROME, smooth=True,
    )
    # Dark anodized optical inner baffle + convex crystal glass lens
    _add_cylinder(bm, 0.0124, 0.0124, 0.004, 18, (lens_cx, lens_cy, 0.009), "glass", SW_CHROME)
    # Brass lanyard loop ring on tip of chrome shell
    bail_x = lx + cs * 0.040
    bail_y = ly + ss * 0.040
    _add_cylinder(bm, 0.0045, 0.0045, 0.003, 10, (bail_x, bail_y, 0.009), "metals", SW_BRASS)

    # 4. Sealed Borosilicate Glass Jar of Reddish Arcadia Regolith ("SOL 1 — FOOT OF SHIP 4")
    jx, jy = 0.112, 0.032
    # Sculpted granular Martian regolith fill inside lower 65% of jar (rich iron-oxide mound clearly visible!)
    reg_prof = [
        (0.0325, 0.003), (0.0342, 0.009), (0.0342, 0.052),
        (0.030, 0.060), (0.017, 0.064), (0.001, 0.062),
    ]
    _add_lathe(bm, reg_prof, 20, (jx, jy, 0.0), "organic", SW_REGOLITH, smooth=True, close_caps=True)
    # Outer sealed glass jar with shoulder taper & screw neck
    jar_prof = [
        (0.0335, 0.000), (0.0365, 0.005), (0.0368, 0.068),
        (0.032, 0.080), (0.025, 0.086), (0.025, 0.095),
    ]
    _add_lathe(bm, jar_prof, 24, (jx, jy, 0.0), "glass", SW_CHROME, smooth=True, close_caps=True)
    # Brushed gunmetal airtight screw-cap lid + brass seal ring
    _add_cylinder(bm, 0.0275, 0.0275, 0.015, 20, (jx, jy, 0.096), "metals", SW_GUNMETAL)
    _add_cylinder(bm, 0.028, 0.028, 0.003, 20, (jx, jy, 0.088), "metals", SW_BRASS)
    # Crisp wrap-around paper specimen label ("SOL 1 — FOOT OF SHIP 4") proud outside glass wall facing room!
    import bmesh as _bm
    tmp = _bm.new()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = _uv_rect("regolith_label", pad_px=2.0)
    lbl_segs = 14
    lbl_r = 0.0382
    z_bot, z_top = 0.018, 0.060
    a_start = -math.pi * 0.5 - math.radians(68.0)
    a_end   = -math.pi * 0.5 + math.radians(68.0)
    bot_vs, top_vs = [], []
    for i in range(lbl_segs + 1):
        t = i / float(lbl_segs)
        ang = a_start + t * (a_end - a_start)
        cx_l = jx + lbl_r * math.cos(ang)
        cy_l = jy + lbl_r * math.sin(ang)
        bot_vs.append(tmp.verts.new((cx_l, cy_l, z_bot)))
        top_vs.append(tmp.verts.new((cx_l, cy_l, z_top)))
    for i in range(lbl_segs):
        t0 = i / float(lbl_segs)
        t1 = (i + 1) / float(lbl_segs)
        f = tmp.faces.new((bot_vs[i], bot_vs[i + 1], top_vs[i + 1], top_vs[i]))
        f.material_index = MAT_IDX["atlas"]
        f.smooth = True
        uvs = [
            (u0 + t0 * (u1 - u0), v0),
            (u0 + t1 * (u1 - u0), v0),
            (u0 + t1 * (u1 - u0), v1),
            (u0 + t0 * (u1 - u0), v1),
        ]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
    tmp.normal_update()
    _merge_bmesh(bm, tmp)
    tmp.free()

    return _finalize_object("DeskProp_SeedTinAndMagnifier", bm, mats, ground_flush=True)


# ===========================================================================
# HERO PROP 5: Caddy_FlightKitAndSlippers (resting flush y_min = 0.0)
# ===========================================================================
def build_caddy_flight_kit_and_slippers(mats: dict):
    import bmesh
    from mathutils import Euler, Matrix, Vector
    bm = bmesh.new()

    # Anchor world pos: (caddy_cx, caddy_top_y, in_z0 + 0.19) = (5.91, 0.662, -2.135)
    # Bench surface: 0.76 m wide (X in [-0.38..+0.38]) x 0.36 m deep (Y in [-0.18..+0.18]).
    # Vertical clearance below drop-tray shelf: 0.474 m!

    # --- A. COMPACT OLIVE-DRAB SOFT TIST SHIP 4 PERSONAL FLIGHT KIT DUFFEL ---
    dx, dy = -0.12, 0.005
    dyaw = math.radians(5.0)
    # Sculpted soft pillowed horizontal duffel body (0.34 m W x 0.20 m D x 0.165 m H)
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=3, radius=1.0)
    for v in tmp.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Superellipsoid soft-duffel shaping: flat resting base, gently puffed shoulders, subtle gravity sag
        sx = math.copysign(abs(x) ** 0.52, x) * 0.172
        sy = math.copysign(abs(y) ** 0.58, y) * 0.102
        sz = math.copysign(abs(z) ** 0.62, z) * 0.082 + 0.082
        # Soft flattening at bottom contact so bag rests heavy & grounded
        if sz < 0.012:
            sz *= 0.25
        # Subtle organic fabric wrinkle & center belly softness
        belly = 1.0 + 0.05 * math.cos(x * 2.4) * (1.0 - abs(z))
        wrinkle = 0.0025 * math.sin(x * 16.0 + y * 9.0) * (1.0 - abs(x))
        v.co = Vector((sx, sy * belly + wrinkle, sz + wrinkle * 0.5))
    rot_m = Euler((0.0, 0.0, dyaw), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector((dx, dy, 0.0))) @ rot_m, verts=tmp.verts)
    tmp.normal_update()
    _apply_box_uv(tmp, list(tmp.faces), SW_OLIVE_CN, "textiles", smooth=True)
    _merge_bmesh(bm, tmp)
    tmp.free()

    cd, sd = math.cos(dyaw), math.sin(dyaw)

    def d_xform(lx, ly, lz):
        return (dx + lx * cd - ly * sd, dy + lx * sd + ly * cd, lz)

    # Twin dark-olive ballistic webbing belly straps wrapping around the duffel!
    for sx_strap in (-0.082, 0.082):
        strap_pts = []
        for i in range(17):
            a = (i / 16.0) * 2.0 * math.pi
            ly = 0.106 * math.cos(a)
            lz = max(0.005, 0.082 + 0.084 * math.sin(a))
            strap_pts.append(d_xform(sx_strap, ly, lz))
        _add_tube_path(bm, strap_pts, 0.0068, 6, "textiles", SW_WEBBING, closed_loop=True, smooth=True)

    # Twin arched looped grab handles draping across top of duffel
    for side_y in (-0.044, 0.044):
        h_pts = []
        for i in range(11):
            t = i / 10.0
            lx = -0.082 + t * 0.164
            arch = math.sin(t * math.pi)
            lz = 0.158 + arch * 0.046
            ly = side_y * (1.0 - 0.38 * arch)
            h_pts.append(d_xform(lx, ly, lz))
        _add_tube_path(bm, h_pts, 0.0058, 6, "textiles", SW_WEBBING, cap_ends=True, smooth=True)

    # Contour-hugging brass YKK zipper track + gunmetal pull tab nestled flush along top duffel crown!
    zip_pts = []
    for i in range(13):
        t = -1.0 + (i / 12.0) * 2.0  # -1..+1
        lx = t * 0.132
        # Matches superellipsoid top crown curve seamlessly with zero protruding ends!
        lz = 0.082 + 0.082 * max(0.0, 1.0 - (abs(lx) / 0.172) ** 2.6) ** 0.42 + 0.001
        zip_pts.append(d_xform(lx, 0.0, lz))
    _add_tube_path(bm, zip_pts, 0.0038, 6, "metals", SW_BRASS, cap_ends=True, smooth=True)
    _add_box(bm, (0.016, 0.009, 0.004), d_xform(0.085, -0.010, 0.163), "metals", SW_GUNMETAL,
             rot_euler=(0.35, 0.0, dyaw + 0.25))

    # Raised Embroidered Ship 4 Mission Tag on front face (-Y_bl -> +Z_gd) of duffel!
    _add_front_card(
        bm, 0.115, 0.046, 0.005, d_xform(0.0, -0.104, 0.088),
        _uv_rect("flight_tag", pad_px=2.0), rot_euler=(math.radians(-6.0), 0.0, dyaw),
        edge_mat="textiles", edge_uv=SW_WEBBING,
    )

    # --- B. PAIR OF NEAT DARK-SLATE INDOOR CAMP SLIPPERS ---
    def add_slipper(cx_s, cy_s, yaw_s, mirror_x=1.0):
        """Build one sculpted quilted camp slipper (rubber sole + quilted upper + cream fleece collar)."""
        # Length along local Y: heel at +0.115 (toward wall), toe at -0.115 (facing room!)
        cs_y, ss_y = math.cos(yaw_s), math.sin(yaw_s)

        def s_xf(lx, ly, lz):
            lx *= mirror_x
            return (cx_s + lx * cs_y - ly * ss_y, cy_s + lx * ss_y + ly * cs_y, lz)

        # 1. Vulcanized dark charcoal non-slip rubber sole (contoured ergonomic footprint)
        sole_tmp = bmesh.new()
        bmesh.ops.create_cone(sole_tmp, cap_ends=True, cap_tris=False, segments=20, radius1=1.0, radius2=1.0, depth=1.0)
        for v in sole_tmp.verts:
            ang = math.atan2(v.co.y, v.co.x)
            r_raw = math.hypot(v.co.x, v.co.y)
            # Ergonomic foot outline: wider ball of foot at -Y (toe), narrower arch, rounded heel at +Y
            ly = math.sin(ang) * 0.120 * r_raw
            # Width profile along length
            t_len = (ly + 0.120) / 0.240  # 0=toe, 1=heel
            w_scale = 0.046 * (1.0 - 0.16 * math.sin(t_len * math.pi) - 0.18 * (t_len ** 1.6))
            # Subtle big-toe anatomical medial curve
            arch_shift = 0.005 * math.sin(t_len * math.pi)
            lx = (math.cos(ang) * w_scale * r_raw + arch_shift) * mirror_x
            lz = (v.co.z + 0.5) * 0.015  # 0.000 .. 0.015
            # Slight toe-spring lift at very tip
            if ly < -0.075:
                lz += ((-0.075 - ly) / 0.045) * 0.006
            v.co = Vector((cx_s + lx * cs_y - ly * ss_y, cy_s + lx * ss_y + ly * cs_y, lz))
        sole_tmp.normal_update()
        _apply_box_uv(sole_tmp, list(sole_tmp.faces), SW_RUBBER, "organic", smooth=True)
        _merge_bmesh(bm, sole_tmp)
        sole_tmp.free()

        # 2. Quilted dark-slate ripstop upper vamp + soft collapsible heel counter
        up_tmp = bmesh.new()
        bmesh.ops.create_icosphere(up_tmp, subdivisions=3, radius=1.0)
        for v in up_tmp.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            # Map upper shell over the sole
            ly = y * 0.116
            t_len = max(0.0, min(1.0, (ly + 0.116) / 0.232))
            w_s = 0.045 * (1.0 - 0.15 * math.sin(t_len * math.pi) - 0.17 * (t_len ** 1.6))
            arch_shift = 0.005 * math.sin(t_len * math.pi)
            lx = (x * w_s + arch_shift) * mirror_x
            if z < 0.0:
                lz = 0.012
            else:
                # Dome highest over instep (t_len ~ 0.42), dips cleanly into foot opening at heel (t_len > 0.56)
                instep_h = 0.068 * math.sin(max(0.0, min(1.0, (t_len + 0.06) * 1.15)) * math.pi)
                if t_len > 0.52 and abs(x) < 0.68:
                    # Recessed cozy foot cavity at rear half!
                    lz = 0.022 + 0.014 * (1.0 - z)
                else:
                    lz = 0.014 + (z ** 0.72) * max(0.036, instep_h)
            v.co = Vector((cx_s + lx * cs_y - ly * ss_y, cy_s + lx * ss_y + ly * cs_y, lz))
        up_tmp.normal_update()
        _apply_box_uv(up_tmp, list(up_tmp.faces), SW_QUILTED, "textiles", smooth=True)
        _merge_bmesh(bm, up_tmp)
        up_tmp.free()

        # 3. Warm cream shearling fleece collar rim encircling the foot opening!
        collar_pts = []
        for i in range(16):
            a = (i / 16.0) * 2.0 * math.pi
            lx = 0.031 * math.cos(a)
            ly = 0.048 + 0.058 * math.sin(a)
            # Slightly higher at instep front (-Y of collar), lower around ankle sides/heel
            lz = 0.050 + 0.014 * max(0.0, -math.sin(a))
            collar_pts.append(s_xf(lx, ly, lz))
        _add_tube_path(bm, collar_pts, 0.0105, 8, "textiles", SW_FLEECE, closed_loop=True, smooth=True)

        # Cream fleece footbed pad inside opening
        _add_cylinder(bm, 0.026, 0.024, 0.008, 12, s_xf(0.0, 0.046, 0.024), "textiles", SW_FLEECE)

    # Left & Right slippers resting neatly beside the duffel on the right half of the bench
    add_slipper(0.145, -0.005, math.radians(-5.0), mirror_x=1.0)
    add_slipper(0.252,  0.006, math.radians(8.0),  mirror_x=-1.0)

    return _finalize_object("Caddy_FlightKitAndSlippers", bm, mats, ground_flush=True)


# ===========================================================================
# HERO PROP 6: ShelfTop_HydroManualsAndGlobe (resting flush y_min = 0.0)
# ===========================================================================
def build_shelftop_hydro_manuals_and_globe(mats: dict):
    import bmesh
    from mathutils import Euler, Matrix, Vector
    bm = bmesh.new()

    # Anchor world pos: (shelf_cx, ftop + 1.90, in_z0 + 0.19) = (8.24, 2.09, -2.135)
    # Bookcase crown: 0.80 m W (X in [-0.40..+0.40]) x 0.35 m D (Y in [-0.17..+0.17]).

    # --- A. COMPACT BRUSHED-STEEL MARS TOPOGRAPHIC MINI-GLOBE (Ø 0.16 m) ---
    gx, gy = -0.145, -0.012
    globe_r = 0.080   # exact Ø 0.16 m!
    tilt = math.radians(25.19)  # Authentic Mars axial obliquity!
    globe_center = Vector((gx, gy, 0.148))

    # 1. Stepped turned dark-walnut circular base + brass collar + slim brass stem
    base_prof = [
        (0.062, 0.000), (0.062, 0.008), (0.056, 0.014),
        (0.052, 0.016), (0.044, 0.024), (0.022, 0.026),
    ]
    _add_lathe(bm, base_prof, 28, (gx, gy, 0.0), "organic", SW_WALNUT, smooth=True, close_caps=True)
    stem_prof = [
        (0.020, 0.025), (0.015, 0.032), (0.010, 0.038),
        (0.008, 0.056), (0.014, 0.060), (0.014, 0.066),
    ]
    _add_lathe(bm, stem_prof, 18, (gx, gy, 0.0), "metals", SW_BRASS, smooth=True, close_caps=True)

    # 2. Tilted Brushed-Brass C-Shaped Meridian Arc (tilted 25.19° in XZ plane!)
    arc_r = globe_r + 0.012
    # Tilt matrix rotates local Z-axis (Mars spin axis) toward +X by 25.19°
    tilt_m = Euler((0.0, tilt, 0.0), "XYZ").to_matrix()
    arc_pts = []
    for i in range(21):
        # Semi-circle from South Pole (-pi/2) around back-right (+X) to North Pole (+pi/2)
        a = -math.pi * 0.5 + (i / 20.0) * math.pi
        p_loc = Vector((arc_r * math.cos(a), 0.0, arc_r * math.sin(a)))
        p_w = globe_center + tilt_m @ p_loc
        arc_pts.append((p_w.x, p_w.y, p_w.z))
    _add_tube_path(bm, arc_pts, 0.0042, 8, "metals", SW_BRASS, cap_ends=True, smooth=True)

    # Connect meridian bottom cleanly to brass stem pedestal
    p_south_arc = globe_center + tilt_m @ Vector((0.0, 0.0, -arc_r))
    p_stem_top = Vector((gx, gy, 0.062))
    _add_tube_path(bm, [(p_stem_top.x, p_stem_top.y, p_stem_top.z),
                        (p_south_arc.x, p_south_arc.y, p_south_arc.z)],
                   0.0052, 8, "metals", SW_BRASS, cap_ends=True, smooth=True)

    # North & South brass polar axis pivot pins + decorative top finial
    for sign_p in (-1.0, 1.0):
        p0 = globe_center + tilt_m @ Vector((0.0, 0.0, sign_p * (globe_r - 0.002)))
        p1 = globe_center + tilt_m @ Vector((0.0, 0.0, sign_p * (arc_r + (0.010 if sign_p > 0 else 0.004))))
        _add_tube_path(bm, [(p0.x, p0.y, p0.z), (p1.x, p1.y, p1.z)], 0.0028, 8, "metals", SW_BRASS, smooth=True)

    # 3. Smooth UV-Mapped Mars Topographic Mini-Globe Sphere (Ø 0.16 m)
    # Build explicit lat/lon UV sphere so Arcadia Planitia (lon_map = 0°, lat = +46.7°N) faces right at -Y_bl (+Z_gd)!
    tmp = bmesh.new()
    uv_layer = tmp.loops.layers.uv.verify()
    u0, v0, u1, v1 = _uv_rect("mars_globe", pad_px=2.0)
    n_lon = 30
    n_lat = 16
    # Yaw spin so lon_map = 0° (u = 0.5) faces slightly front-left (-Y_bl, -12 deg) directly toward viewer!
    globe_spin = math.radians(-10.0)
    spin_m = tilt_m @ Euler((0.0, 0.0, globe_spin), "XYZ").to_matrix()

    rings = []
    for il in range(n_lat + 1):
        lat_rad = -math.pi * 0.5 + (il / float(n_lat)) * math.pi  # -90 -> +90
        ring = []
        for io in range(n_lon + 1):
            # lon_map in [-180°, +180°], with lon_map = 0° at -Y_bl (az = -pi/2)
            lon_rad = -math.pi + (io / float(n_lon)) * 2.0 * math.pi
            az = -math.pi * 0.5 + lon_rad
            cl = math.cos(lat_rad)
            p_loc = Vector((globe_r * cl * math.cos(az), globe_r * cl * math.sin(az), globe_r * math.sin(lat_rad)))
            p_w = globe_center + spin_m @ p_loc
            ring.append(tmp.verts.new(p_w))
        rings.append(ring)

    for il in range(n_lat):
        v_bot = il / float(n_lat)
        v_top = (il + 1) / float(n_lat)
        for io in range(n_lon):
            u_l = io / float(n_lon)
            u_r = (io + 1) / float(n_lon)
            v00 = rings[il][io]
            v10 = rings[il][io + 1]
            v11 = rings[il + 1][io + 1]
            v01 = rings[il + 1][io]
            try:
                f = tmp.faces.new((v00, v10, v11, v01))
            except ValueError:
                continue
            f.material_index = MAT_IDX["atlas"]
            f.smooth = True
            uvs = [
                (u0 + u_l * (u1 - u0), v0 + v_bot * (v1 - v0)),
                (u0 + u_r * (u1 - u0), v0 + v_bot * (v1 - v0)),
                (u0 + u_r * (u1 - u0), v0 + v_top * (v1 - v0)),
                (u0 + u_l * (u1 - u0), v0 + v_top * (v1 - v0)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    _merge_bmesh(bm, tmp)
    tmp.free()

    # 4. Tiny Bright Emerald-Green Pin planted EXACTLY at Arcadia Planitia (lon_map = 0°, lat = +46.7°N)!
    lat_arc = math.radians(46.7)
    az_arc = -math.pi * 0.5  # exact lon_map = 0°
    nrm_arc = (spin_m @ Vector((math.cos(lat_arc) * math.cos(az_arc),
                                math.cos(lat_arc) * math.sin(az_arc),
                                math.sin(lat_arc)))).normalized()
    p_pin_base = globe_center + nrm_arc * (globe_r - 0.002)
    p_pin_head = globe_center + nrm_arc * (globe_r + 0.012)
    _add_tube_path(bm, [(p_pin_base.x, p_pin_base.y, p_pin_base.z),
                        (p_pin_head.x, p_pin_head.y, p_pin_head.z)],
                   0.0012, 6, "metals", SW_BRASS, smooth=True)
    # Glossy emerald pinhead sphere
    pin_tmp = bmesh.new()
    bmesh.ops.create_icosphere(pin_tmp, subdivisions=2, radius=0.0052)
    bmesh.ops.translate(pin_tmp, vec=p_pin_head, verts=pin_tmp.verts)
    pin_tmp.normal_update()
    _apply_box_uv(pin_tmp, list(pin_tmp.faces), SW_EMERALD, "organic", smooth=True)
    _merge_bmesh(bm, pin_tmp)
    pin_tmp.free()

    # --- B. TWO HARDCOVER AGRONOMY HANDBOOKS + SLIM LEANING TIST MANUAL + STEEL BOOKEND ---
    def add_upright_book(bx, by, bw, bd, bh, cover_uv, spine_atlas_key, roll_y=0.0, yaw_z=0.0):
        """
        Upright hardcover book whose crisp 2K spine faces -Y_bl (+Z_gd, directly toward room!).
        bw = thickness along X, bd = depth along Y, bh = height along Z.
        """
        from mathutils import Euler, Matrix, Vector
        rot_m = Euler((0.0, roll_y, yaw_z), "XYZ").to_matrix().to_4x4()
        # Lift pivot cleanly when tilted so lowest bottom corner kisses z = 0.000 exactly!
        z_lift = abs(math.sin(roll_y)) * (bw * 0.5)
        piv = Matrix.Translation(Vector((bx, by, z_lift))) @ rot_m

        def place_box(sz, loc_c, mkey, uvb, bev=0.0):
            t = bmesh.new()
            bmesh.ops.create_cube(t, size=1.0)
            bmesh.ops.scale(t, vec=Vector(sz), verts=t.verts)
            if bev > 0:
                bmesh.ops.bevel(t, geom=list(t.edges), offset=bev, segments=1, affect="EDGES", clamp_overlap=True)
            bmesh.ops.transform(t, matrix=piv @ Matrix.Translation(Vector(loc_c)), verts=t.verts)
            t.normal_update()
            _apply_box_uv(t, list(t.faces), uvb, mkey, smooth=False)
            _merge_bmesh(bm, t)
            t.free()

        board_t = 0.0045
        # Left & right cloth cover boards
        place_box((board_t, bd, bh), (-bw * 0.5 + board_t * 0.5, 0.0, bh * 0.5), "organic", cover_uv, bev=0.001)
        place_box((board_t, bd, bh), ( bw * 0.5 - board_t * 0.5, 0.0, bh * 0.5), "organic", cover_uv, bev=0.001)
        # Recessed ivory page block
        place_box((bw - board_t * 2.1, bd - 0.010, bh - 0.010), (0.0, 0.002, bh * 0.5), "textiles", SW_PAGES)
        # Crisp curved front spine facing -Y_bl (+Z_gd) mapped to 2K gold-foiled spine graphic!
        stmp = bmesh.new()
        uv_l = stmp.loops.layers.uv.verify()
        u0s, v0s, u1s, v1s = _uv_rect(spine_atlas_key, pad_px=2.0)
        segs_s = 6
        v_bot, v_top = [], []
        for i in range(segs_s + 1):
            t_s = i / float(segs_s)
            lx = (t_s - 0.5) * bw
            # Subtle rounded hardcover spine bulge toward -Y_bl
            ly = -bd * 0.5 - 0.0045 * math.sin(t_s * math.pi)
            v_bot.append(stmp.verts.new((lx, ly, 0.0)))
            v_top.append(stmp.verts.new((lx, ly, bh)))
        for i in range(segs_s):
            t0 = i / float(segs_s)
            t1 = (i + 1) / float(segs_s)
            # Winding so normal points -Y_bl
            f = stmp.faces.new((v_bot[i], v_bot[i + 1], v_top[i + 1], v_top[i]))
            f.material_index = MAT_IDX["atlas"]
            f.smooth = True
            uvs = [
                (u0s + t0 * (u1s - u0s), v0s),
                (u0s + t1 * (u1s - u0s), v0s),
                (u0s + t1 * (u1s - u0s), v1s),
                (u0s + t0 * (u1s - u0s), v1s),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_l].uv = uv
        bmesh.ops.transform(stmp, matrix=piv, verts=stmp.verts)
        stmp.normal_update()
        _merge_bmesh(bm, stmp)
        stmp.free()

    # Slim bent brushed-steel L-bookend anchoring the left side of the manuals
    be_x = 0.058
    _add_box(bm, (0.005, 0.145, 0.155), (be_x, -0.01, 0.0775), "metals", SW_STEEL, bevel=0.001, bevel_segs=1)
    _add_box(bm, (0.095, 0.145, 0.004), (be_x + 0.048, -0.01, 0.002), "metals", SW_STEEL, bevel=0.001, bevel_segs=1)

    # Book 1: "HOAGLAND & ARNON" (forest green cloth + gold foil)
    add_upright_book(0.088, -0.012, bw=0.048, bd=0.176, bh=0.242,
                     cover_uv=SW_GREEN_GL, spine_atlas_key="book1_spine", roll_y=0.0, yaw_z=0.0)
    # Book 2: "CEA HYDROPONICS" (deep navy buckram + copper-gold foil)
    add_upright_book(0.140, -0.006, bw=0.050, bd=0.184, bh=0.256,
                     cover_uv=SW_NAVY_CL, spine_atlas_key="book2_spine", roll_y=0.0, yaw_z=0.02)
    # Book 3: Slim terracotta TIST SOP-101 Field Manual leaning cleanly against Book 2 with ZERO overlap!
    add_upright_book(0.228, -0.012, bw=0.028, bd=0.162, bh=0.214,
                     cover_uv=SW_WALNUT, spine_atlas_key="book3_spine", roll_y=math.radians(-12.5), yaw_z=-0.03)

    return _finalize_object("ShelfTop_HydroManualsAndGlobe", bm, mats, ground_flush=True)


# ===========================================================================
# MAIN BUILD & VERIFICATION PIPELINE
# ===========================================================================

def main_blender():
    import bpy
    from mathutils import Vector

    tex_paths = _ensure_textures(DEFAULT_TEX_DIR)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = _build_pbr_materials(tex_paths)

    objs = [
        build_wallart_south_harlan_sop(mats),
        build_wallart_north_botanical_press(mats),
        build_deskprop_tist_mug_and_logbook(mats),
        build_deskprop_seed_tin_and_magnifier(mats),
        build_caddy_flight_kit_and_slippers(mats),
        build_shelftop_hydro_manuals_and_globe(mats),
    ]

    # Audit triangle count, material slots, and Godot-space bounds!
    print("\n=== H2 B4 PLAYER'S QUARTERS — HERO PROP PACK AUDIT (Godot Y-up) ===")
    total_tris = 0
    used_mats = set()
    for obj in objs:
        # Compute exact triangulated count without mutating topology
        mesh = obj.data
        tris = sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)
        total_tris += tris
        for p in mesh.polygons:
            if 0 <= p.material_index < len(mesh.materials):
                used_mats.add(mesh.materials[p.material_index].name)
        bb = [Vector(c) for c in obj.bound_box]
        xs = [c.x for c in bb]
        ys = [c.y for c in bb]
        zs = [c.z for c in bb]
        # Blender -> Godot Y-up: X_gd = X_bl, Y_gd = Z_bl, Z_gd = -Y_bl
        gx_min, gx_max = min(xs), max(xs)
        gy_min, gy_max = min(zs), max(zs)
        gz_min, gz_max = -max(ys), -min(ys)
        print(
            f"  {obj.name:<32s} | tris={tris:<5d} | "
            f"size=({gx_max - gx_min:.3f}, {gy_max - gy_min:.3f}, {gz_max - gz_min:.3f}) m | "
            f"godot_y=[{gy_min:+.4f}..{gy_max:+.4f}]"
        )

    print(f"TOTAL TRIS: {total_tris} / 12000 | PBR MATERIALS USED: {len(used_mats)} / 6 ({sorted(used_mats)})")
    assert total_tris <= 12000, f"Triangle budget exceeded: {total_tris} > 12000"
    assert len(used_mats) <= 6, f"Material budget exceeded: {len(used_mats)} > 6"

    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    glb_kb = os.path.getsize(OUT_GLB) / 1024.0
    print(f"Exported H2 B4 Player Hero GLB: {OUT_GLB} ({glb_kb:.1f} KB)")


if __name__ == "__main__":
    if "--gen-textures-only" in sys.argv:
        idx = sys.argv.index("--gen-textures-only")
        tdir = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else DEFAULT_TEX_DIR
        generate_all_textures(tdir)
    else:
        main_blender()
