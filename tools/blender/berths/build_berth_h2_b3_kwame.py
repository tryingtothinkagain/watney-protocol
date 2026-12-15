"""
H2 B3 — Dr. Kwame Mensah (Planetary Field Geologist & Igneous Petrologist, Tharsis Resources)
Museum-Grade Blender 5.3.1 Procedural Hero Prop Pack & 2K PBR Texture Pipeline
100% Pure Gemini Neon (PIL/NumPy 2K Cartography + Petrography + Blender 5.3.1 BMesh Sculpting)

Produces:
  game/assets/props/berths/berth_h2_b3_kwame_props.glb

Contains 6 named root objects (Godot Y-up, meters, <= 12,000 tris total, <= 6 packed PBR materials):
  1. WallArt_South_ArcadiaHiRISE      (0.88 x 0.52 m, wall back at z=-0.022, faces +Z, 3D pushpins)
  2. WallArt_North_StratigraphyChart  (0.64 x 0.40 m, wall back at z=-0.022, faces +Z)
  3. DeskProp_MagneticTravelChess     (0.26 x 0.26 m folding walnut/maple Sicilian Defense + captured)
  4. DeskProp_LoupeAndBasaltSamples   (10x fold-out brass loupe + lanyard + 3 tagged rocks + field book)
  5. Caddy_FieldHammerAndBoots        (forged Estwing rock pick + dusty canvas field sample satchel)
  6. ShelfTop_CoreSpecimenBox         (open walnut & ochre-felt core tray holding 4 drilled basalt cores)

Usage:
  blender --background --python tools/blender/berths/build_berth_h2_b3_kwame.py
  Optional: -- --tex-dir <path>
"""

import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np


# =============================================================================
# SHARED GEOMETRY / MAP PIN CONSTANTS (Exact alignment between 2K map & 3D pins)
# =============================================================================
# Normalized (u_pil, v_pil) in [0..1] from top-left of the 2048x1152 HiRISE map artwork
HIRISE_PINS = [
    # (id, label, sublabel, u_pil, v_pil, color_key)
    ("BASALT_RIDGE", "BASALT RIDGE A", "OLIVINE FLOW · -4,052 m", 0.275, 0.345, "red"),
    ("GYPSUM_VEIN",  "GYPSUM VEIN",    "ARC-029 · CaSO4·2H2O",    0.455, 0.635, "gold"),
    ("ICE_SCARP",    "ICE SCARP",      "SHARAD GLA · -4,095 m",   0.735, 0.295, "gold"),
    ("OUTPOST",      "H1–H3 OUTPOST",  "43.82°N 206.18°E",        0.545, 0.465, "red"),
    ("CORE_M04",     "CORE SITE M-04", "DRILL LOG 6.1 m",         0.685, 0.660, "red"),
]

# Chess Sicilian Defense (Najdorf / Classical mid-game, ~Move 14)
# Squares in algebraic notation: file a..h (0..7), rank 1..8 (0..7)
# Pieces: K=King, Q=Queen, R=Rook, B=Bishop, N=Knight, P=Pawn
CHESS_BOARD_PIECES = [
    # White (Ivory / Boxwood) — 12 pieces on board
    ("W", "K", "g1"), ("W", "Q", "d2"), ("W", "R", "d1"), ("W", "R", "f1"),
    ("W", "B", "e3"), ("W", "B", "e2"), ("W", "N", "b3"),
    ("W", "P", "a2"), ("W", "P", "b2"), ("W", "P", "c3"), ("W", "P", "f4"), ("W", "P", "g2"), ("W", "P", "h2"),
    # Black (Ebony) — 12 pieces on board
    ("B", "K", "g8"), ("B", "Q", "c7"), ("B", "R", "c8"), ("B", "R", "f8"),
    ("B", "B", "e7"), ("B", "B", "b7"), ("B", "N", "f6"),
    ("B", "P", "a6"), ("B", "P", "b5"), ("B", "P", "d6"), ("B", "P", "e6"), ("B", "P", "g7"), ("B", "P", "h7"),
]

# Captured pieces resting cleanly beside the board on the +X side (clear of desk edge)
CHESS_CAPTURED_PIECES = [
    # (side, kind, gx, gz, yaw_deg, tipped_deg)
    ("W", "N", +0.158, -0.082,  34.0,  0.0),
    ("W", "P", +0.178, -0.048,  15.0,  0.0),
    ("W", "P", +0.156, -0.022, 118.0, 90.0),  # playfully resting on its side!
    ("B", "N", +0.160, +0.052, -48.0,  0.0),
    ("B", "P", +0.180, +0.086,  62.0,  0.0),
    ("B", "P", +0.155, +0.108, -22.0, 90.0),  # resting on its side
]


# =============================================================================
# PART 1: 2K PIL + NUMPY TEXTURE GENERATOR (Runs via system `py` with PIL 13)
# =============================================================================
def _load_font(names: list[str], size: int):
    from PIL import ImageFont
    font_dir = r"C:\Windows\Fonts"
    for n in names:
        p = os.path.join(font_dir, n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fbm2d(xx: np.ndarray, yy: np.ndarray, seed: int = 11, octaves: int = 5) -> np.ndarray:
    """Fast vectorized 2D value-noise fBm in [0, 1]."""
    out = np.zeros_like(xx, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for o in range(octaves):
        x = xx * freq + o * 13.7 + seed * 3.1
        y = yy * freq + o * 29.3 + seed * 7.7
        xi = np.floor(x).astype(np.int32)
        yi = np.floor(y).astype(np.int32)
        xf = x - xi
        yf = y - yi
        u = xf * xf * (3.0 - 2.0 * xf)
        v = yf * yf * (3.0 - 2.0 * yf)

        def h(ix, iy):
            s = np.sin(ix.astype(np.float32) * 127.1 + iy.astype(np.float32) * 311.7 + (seed + o * 37) * 19.19) * 43758.5453
            return s - np.floor(s)

        c00 = h(xi, yi)
        c10 = h(xi + 1, yi)
        c01 = h(xi, yi + 1)
        c11 = h(xi + 1, yi + 1)
        nx0 = c00 + (c10 - c00) * u
        nx1 = c01 + (c11 - c01) * u
        out += amp * (nx0 + (nx1 - nx0) * v)
        norm += amp
        amp *= 0.5
        freq *= 2.07
    return out / max(norm, 1e-6)


def _height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert 2D float32 height [0..1] to OpenGL tangent normal RGB uint8."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    # Image Y increases downward; OpenGL normal +G points upward (top of image = -Y in PIL)
    nx = -dx
    ny = dy
    nz = np.ones_like(height, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm = np.stack([(nx * inv) * 0.5 + 0.5, (ny * inv) * 0.5 + 0.5, (nz * inv) * 0.5 + 0.5], axis=-1)
    return np.clip(nrm * 255.0, 0, 255).astype(np.uint8)


def _generate_hirise_map(tex_dir: str) -> None:
    """2048x1152 NASA MRO HiRISE Arcadia Planitia Topographic & Geologic Outcrop Map."""
    from PIL import Image, ImageDraw

    W, H = 2048, 1152
    img = Image.new("RGB", (W, H), (242, 235, 220))  # Warm archival cartography paper

    # Map viewport rectangle inside crisp archival border
    mx0, my0, mx1, my1 = 104, 138, W - 76, H - 122
    mw, mh = mx1 - mx0, my1 - my0

    # Synthesize realistic Arcadia Planitia topographic DTM
    xs = np.linspace(0.0, 1.0, mw, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, mh, dtype=np.float32)
    X, Y = np.meshgrid(xs, ys)

    # Regional gentle slope (west-southwest higher basalt flows sloping down toward NE ice plains)
    base = 0.56 - 0.16 * X + 0.08 * Y
    base += 0.24 * (_fbm2d(X * 4.2, Y * 2.6, seed=41, octaves=6) - 0.5)
    base += 0.09 * (_fbm2d(X * 14.0, Y * 8.5, seed=77, octaves=4) - 0.5)

    # Prominent Lobate Basalt Flow Ridge ("BASALT RIDGE A") winding through west/NW quadrant
    ridge_path_x = 0.23 + 0.06 * np.sin(Y * 6.5 + 0.8) + 0.025 * np.cos(Y * 14.0)
    d_ridge = np.abs(X - ridge_path_x)
    basalt_ridge = 0.24 * np.exp(-((d_ridge / 0.055) ** 2)) * np.clip(1.3 - Y * 0.9, 0.15, 1.0)
    # Stepped scarp terrace on east side of Basalt Ridge A
    basalt_ridge += 0.07 * (1.0 / (1.0 + np.exp((X - (ridge_path_x + 0.03)) * 55.0)))

    # Prominent Terraced Bullseye Impact Crater in SE-central quadrant (~(0.36, 0.52) relative to map)
    cx1, cy1 = 0.355, 0.495
    aspect = float(mw) / float(mh)
    r1 = np.sqrt(((X - cx1) * aspect) ** 2 + (Y - cy1) ** 2)
    crater_r = 0.155
    bowl = -0.30 * np.clip(1.0 - (r1 / crater_r) ** 2.4, 0.0, 1.0)
    rim = 0.14 * np.exp(-((r1 - crater_r * 1.04) / 0.032) ** 2)
    # Inner concentric bench / bullseye ring + subtle central peak
    ring_in = 0.055 * np.exp(-((r1 - crater_r * 0.56) / 0.018) ** 2)
    peak = 0.065 * np.exp(-((r1 / 0.024) ** 2))
    # Subtle radial ejecta rays
    ang1 = np.arctan2(Y - cy1, (X - cx1) * aspect)
    ejecta = 0.028 * np.exp(-((r1 - crater_r * 1.45) / 0.14) ** 2) * (0.5 + 0.5 * np.sin(ang1 * 11.0 + 0.7) * np.cos(ang1 * 5.0))
    crater1 = bowl + rim + ring_in + peak + np.where(r1 > crater_r, ejecta, 0.0)

    # Secondary smaller crater in far NE/E
    cx2, cy2 = 0.84, 0.62
    r2 = np.sqrt(((X - cx2) * aspect) ** 2 + (Y - cy2) ** 2)
    crater2 = -0.18 * np.clip(1.0 - (r2 / 0.072) ** 2.2, 0.0, 1.0) + 0.085 * np.exp(-((r2 - 0.076) / 0.018) ** 2)

    # Small tertiary crater near SW
    cx3, cy3 = 0.13, 0.78
    r3 = np.sqrt(((X - cx3) * aspect) ** 2 + (Y - cy3) ** 2)
    crater3 = -0.14 * np.clip(1.0 - (r3 / 0.052) ** 2.1, 0.0, 1.0) + 0.065 * np.exp(-((r3 - 0.055) / 0.015) ** 2)

    # Glacial Ice Scarp Lobate Debris Apron ("ICE SCARP") in NE quadrant
    scarp_y = 0.25 + 0.08 * np.sin(X * 8.0 - 1.2) + 0.03 * np.cos(X * 19.0)
    scarp_mask = 1.0 / (1.0 + np.exp((Y - scarp_y) * 32.0))
    scarp_x_mask = 1.0 / (1.0 + np.exp((0.56 - X) * 18.0))
    ice_scarp = 0.17 * scarp_mask * scarp_x_mask

    # Fine fracture / gypsum vein trough running SW-to-NE through (0.455, 0.635)
    vein_dist = np.abs((Y - 0.64) + 0.52 * (X - 0.45) + 0.025 * np.sin(X * 24.0))
    gypsum_band = np.exp(-((vein_dist / 0.011) ** 2)) * np.exp(-(((X - 0.455) / 0.14) ** 2))

    # Combine DTM
    dtm = base + basalt_ridge + crater1 + crater2 + crater3 + ice_scarp - 0.03 * gypsum_band
    dtm_norm = np.clip((dtm - np.percentile(dtm, 2)) / (np.percentile(dtm, 98) - np.percentile(dtm, 2) + 1e-6), 0.0, 1.0)

    # NW 315-deg crisp shaded relief
    gx = (np.roll(dtm_norm, -1, axis=1) - np.roll(dtm_norm, 1, axis=1)) * 42.0
    gy = (np.roll(dtm_norm, -1, axis=0) - np.roll(dtm_norm, 1, axis=0)) * 42.0
    lx, ly, lz = -0.62, -0.62, 0.48
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    shade = np.clip((-gx * lx - gy * ly + lz) * nz, 0.22, 1.18)
    # Micro-regolith dune ripples & HiRISE swath texture
    ripples = 0.035 * np.sin((X * 120.0 + Y * 42.0) + 2.5 * _fbm2d(X * 9.0, Y * 6.0, seed=91, octaves=3))
    shade = np.clip(shade + ripples, 0.22, 1.16)

    # Mars HiRISE Hypsometric Color Ramp (deep crater sienna -> rust ochre -> warm dusty sand -> high ridge amber)
    stops = np.array([0.00, 0.25, 0.50, 0.74, 1.00], dtype=np.float32)
    cols = np.array([
        [96,  52,  38],   # -4,120 m deep crater basin
        [148, 79,  50],   # -4,100 m dark basalt plain
        [188, 114, 72],   # -4,080 m Arcadia ochre regolith
        [214, 152, 102],  # -4,060 m dusty plateau
        [232, 186, 138],  # -4,040 m ridge crest / high rim
    ], dtype=np.float32)
    rgb = np.zeros((mh, mw, 3), dtype=np.float32)
    for c in range(3):
        rgb[:, :, c] = np.interp(dtm_norm, stops, cols[:, c])

    # Subtle icy pale dust-mantled tint on NE Ice Scarp & bright mineral streak on Gypsum Vein
    ice_tint = np.clip(scarp_mask * scarp_x_mask * 0.36, 0.0, 0.36)[:, :, None]
    rgb = rgb * (1.0 - ice_tint) + np.array([218, 224, 228], dtype=np.float32) * ice_tint
    gyp_tint = np.clip(gypsum_band * 0.72, 0.0, 0.72)[:, :, None]
    rgb = rgb * (1.0 - gyp_tint) + np.array([245, 238, 218], dtype=np.float32) * gyp_tint

    # Apply hillshade lighting
    rgb = np.clip(rgb * (0.48 + 0.68 * shade[:, :, None]), 0, 255)

    # Topographic elevation contour lines (major every 1/8, minor every 1/24)
    c_major = np.abs(((dtm_norm * 9.0) % 1.0) - 0.5) < 0.018
    c_minor = np.abs(((dtm_norm * 27.0) % 1.0) - 0.5) < 0.016
    rgb[c_minor] = rgb[c_minor] * 0.84 + np.array([72, 42, 26], dtype=np.float32) * 0.16
    rgb[c_major] = rgb[c_major] * 0.52 + np.array([48, 26, 16], dtype=np.float32) * 0.48

    # Subtle geological unit dashed boundary & basalt ridge hachures
    ridge_edge = (d_ridge > 0.048) & (d_ridge < 0.054) & (Y < 0.85)
    rgb[ridge_edge] = rgb[ridge_edge] * 0.4 + np.array([150, 36, 28], dtype=np.float32) * 0.6

    map_img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    img.paste(map_img, (mx0, my0))

    draw = ImageDraw.Draw(img, "RGBA")

    # Fonts
    f_title = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 34)
    f_sub   = _load_font(["consolab.ttf", "consola.ttf"], 19)
    f_small = _load_font(["consola.ttf", "arial.ttf"], 15)
    f_tag   = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 21)
    f_tag_s = _load_font(["consolab.ttf", "consola.ttf"], 14)
    f_grid  = _load_font(["consola.ttf"], 14)

    # Archival outer double-rule frame & header bar
    draw.rectangle([22, 22, W - 22, H - 22], outline=(58, 42, 32), width=4)
    draw.rectangle([32, 32, W - 32, H - 32], outline=(118, 92, 68), width=2)
    draw.rectangle([mx0 - 3, my0 - 3, mx1 + 3, my1 + 3], outline=(42, 30, 22), width=3)

    # Header Typography
    draw.text((104, 42), "NASA MRO / HiRISE  ·  ARCADIA PLANITIA QUADRANGLE (MC-02)", fill=(34, 24, 18), font=f_title)
    draw.text((104, 84), "TOPOGRAPHIC & IGNEOUS OUTCROP RECONNAISSANCE  ·  43.82° N, 206.18° E  ·  DATUM: -4,080 m MOLA", fill=(94, 58, 38), font=f_sub)
    # Right technical badge (cleanly clear of coordinate ticks!)
    draw.rectangle([W - 446, 38, W - 76, 104], fill=(42, 32, 26), outline=(182, 134, 52), width=2)
    draw.text((W - 428, 46), "THARSIS RESOURCES · PETROLOGY", fill=(236, 194, 102), font=f_sub)
    draw.text((W - 428, 74), "EXPEDITION SURVEY  |  LAB B-03", fill=(224, 214, 196), font=f_small)

    # Crisp Areographic Coordinate Graticule inside map
    lon_vals = ["206.10°E", "206.14°E", "206.18°E", "206.22°E", "206.26°E"]
    lat_vals = ["43.86°N", "43.84°N", "43.82°N", "43.80°N", "43.78°N"]
    for i, lbl in enumerate(lon_vals):
        gx_px = int(mx0 + (i + 0.5) * mw / len(lon_vals))
        draw.line([(gx_px, my0), (gx_px, my1)], fill=(45, 30, 20, 62), width=1)
        draw.line([(gx_px, my0 - 10), (gx_px, my0)], fill=(45, 30, 20, 220), width=2)
        draw.line([(gx_px, my1), (gx_px, my1 + 10)], fill=(45, 30, 20, 220), width=2)
        draw.text((gx_px - 32, my0 - 26), lbl, fill=(72, 52, 38), font=f_grid)
    for j, lbl in enumerate(lat_vals):
        gy_px = int(my0 + (j + 0.5) * mh / len(lat_vals))
        draw.line([(mx0, gy_px), (mx1, gy_px)], fill=(45, 30, 20, 62), width=1)
        draw.line([(mx0 - 10, gy_px), (mx0, gy_px)], fill=(45, 30, 20, 220), width=2)
        draw.line([(mx1, gy_px), (mx1 + 10, gy_px)], fill=(45, 30, 20, 220), width=2)
        draw.text((38, gy_px - 8), lbl, fill=(72, 52, 38), font=f_grid)

    # Outpost H1-H2-H3 tiny architectural footprints at OUTPOST pin location!
    out_u, out_v = HIRISE_PINS[3][3], HIRISE_PINS[3][4]
    ox_px, oy_px = int(out_u * W), int(out_v * H)
    # Dashed rover traverse routes connecting Outpost to Basalt Ridge, Gypsum Vein, Ice Scarp, Core M-04
    for idx in (0, 1, 2, 4):
        pu, pv = HIRISE_PINS[idx][3], HIRISE_PINS[idx][4]
        px, py = int(pu * W), int(pv * H)
        steps = 28
        for s in range(0, steps, 2):
            t0, t1 = s / steps, min(1.0, (s + 1.15) / steps)
            x_a = int(ox_px + (px - ox_px) * t0)
            y_a = int(oy_px + (py - oy_px) * t0)
            x_b = int(ox_px + (px - ox_px) * t1)
            y_b = int(oy_px + (py - oy_px) * t1)
            draw.line([(x_a, y_a), (x_b, y_b)], fill=(248, 226, 152, 185), width=3)

    # Draw crisp H1 / H2 / H3 compound rectangles
    for hi, dx_h in enumerate([-26, 0, 26]):
        draw.rectangle([ox_px + dx_h - 9, oy_px - 5, ox_px + dx_h + 9, oy_px + 5],
                       fill=(242, 236, 222, 240), outline=(36, 26, 22, 255), width=2)
    draw.line([(ox_px - 17, oy_px), (ox_px + 17, oy_px)], fill=(242, 236, 222, 230), width=3)

    # Bullseye crater elevation annotation
    b_x = int(mx0 + cx1 * mw)
    b_y = int(my0 + cy1 * mh)
    draw.ellipse([b_x - 7, b_y - 7, b_x + 7, b_y + 7], outline=(245, 230, 198, 200), width=2)
    draw.text((b_x - 84, b_y + 12), "CRATER BASIN -4,118 m", fill=(252, 238, 212, 235), font=f_tag_s)

    # Pushpin targets & crisp dark-parchment cartographic callout cards aligned to HIRISE_PINS!
    offsets = {
        "BASALT_RIDGE": (-170, -88),
        "GYPSUM_VEIN":  (-210, +42),
        "ICE_SCARP":    (+36,  -72),
        "OUTPOST":      (+40,  -80),
        "CORE_M04":     (+34,  +28),
    }
    for pid, title, sub, u_p, v_p, col_key in HIRISE_PINS:
        px = int(u_p * W)
        py = int(v_p * H)
        accent = (212, 52, 42, 255) if col_key == "red" else (228, 174, 52, 255)
        # Concentric target reticle underneath the 3D pushpin head
        draw.ellipse([px - 18, py - 18, px + 18, py + 18], outline=accent, width=3)
        draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(28, 20, 16, 200), outline=(255, 248, 235, 240), width=2)
        ox, oy = offsets[pid]
        bx, by = px + ox, py + oy
        bw, bh = 232, 56
        # Leader line
        lx_end = bx + (bw if ox < 0 else 0)
        ly_end = by + bh // 2
        draw.line([(px, py), (lx_end, ly_end)], fill=(252, 242, 220, 230), width=3)
        # Callout box with crisp ochre/red left bar
        draw.rectangle([bx, by, bx + bw, by + bh], fill=(28, 21, 18, 224), outline=(228, 212, 184, 210), width=2)
        draw.rectangle([bx, by, bx + 9, by + bh], fill=accent)
        draw.text((bx + 18, by + 7), title, fill=(250, 244, 230, 255), font=f_tag)
        draw.text((bx + 18, by + 33), sub, fill=(214, 190, 148, 255), font=f_tag_s)

    # Crisp North Arrow in top-right of map
    nx_c, ny_c = mx1 - 58, my0 + 68
    draw.ellipse([nx_c - 34, ny_c - 34, nx_c + 34, ny_c + 34], fill=(28, 20, 16, 195), outline=(230, 206, 158, 230), width=2)
    draw.polygon([(nx_c, ny_c - 26), (nx_c - 12, ny_c + 14), (nx_c, ny_c + 4)], fill=(224, 174, 62, 255))
    draw.polygon([(nx_c, ny_c - 26), (nx_c + 12, ny_c + 14), (nx_c, ny_c + 4)], fill=(246, 238, 222, 255))
    draw.text((nx_c - 7, ny_c + 14), "N", fill=(246, 238, 222, 255), font=f_tag_s)

    # Bottom Legend Strip: Hypsometric Ramp + Scale Bar + Lithologic Key
    ly = my1 + 26
    draw.text((76, ly), "ELEVATION (MOLA):", fill=(42, 30, 22), font=f_sub)
    rx0, rx1, ry0, ry1 = 290, 720, ly + 2, ly + 26
    for i in range(rx1 - rx0):
        t = i / float(rx1 - rx0 - 1)
        c = tuple(int(np.interp(t, stops, cols[:, k])) for k in range(3))
        draw.line([(rx0 + i, ry0), (rx0 + i, ry1)], fill=c)
    draw.rectangle([rx0, ry0, rx1, ry1], outline=(42, 30, 22), width=2)
    draw.text((rx0, ry1 + 6), "-4,120 m", fill=(58, 42, 32), font=f_small)
    draw.text(((rx0 + rx1) // 2 - 36, ry1 + 6), "-4,080 m", fill=(58, 42, 32), font=f_small)
    draw.text((rx1 - 68, ry1 + 6), "-4,040 m", fill=(58, 42, 32), font=f_small)

    # Scale Bar
    sx0 = 810
    draw.text((sx0, ly), "SCALE 1:12,500", fill=(42, 30, 22), font=f_sub)
    for bi in range(4):
        bx0 = sx0 + bi * 64
        fill_c = (42, 30, 22) if bi % 2 == 0 else (242, 235, 220)
        draw.rectangle([bx0, ly + 28, bx0 + 64, ly + 42], fill=fill_c, outline=(42, 30, 22), width=2)
    draw.text((sx0, ly + 46), "0", fill=(58, 42, 32), font=f_small)
    draw.text((sx0 + 114, ly + 46), "250 m", fill=(58, 42, 32), font=f_small)
    draw.text((sx0 + 236, ly + 46), "500 m", fill=(58, 42, 32), font=f_small)

    # Lithology Swatches
    swatches = [
        ((148, 79, 50),  "OLIVINE BASALT"),
        ((232, 222, 196), "GYPSUM VEIN"),
        ((196, 206, 212), "GLACIAL SCARP"),
        ((212, 52, 42),   "SAMPLE / CORE PIN"),
    ]
    kx = 1140
    for sc, slbl in swatches:
        draw.rectangle([kx, ly + 10, kx + 26, ly + 34], fill=sc, outline=(42, 30, 22), width=2)
        draw.text((kx + 34, ly + 13), slbl, fill=(42, 30, 22), font=f_small)
        kx += 210

    # Save Albedo + subtle satin paper ORM & Normal maps
    alb_path = os.path.join(tex_dir, "hirise_alb.png")
    img.save(alb_path, "PNG")

    # Subtle paper grain normal & satin ORM (AO=1.0, Roughness=0.46, Metallic=0.0)
    gx_n, gy_n = np.meshgrid(np.linspace(0, 64, 512, dtype=np.float32), np.linspace(0, 36, 288, dtype=np.float32))
    grain = _fbm2d(gx_n, gy_n, seed=19, octaves=3)
    orm = np.zeros((288, 512, 3), dtype=np.uint8)
    orm[:, :, 0] = 255
    orm[:, :, 1] = np.clip((0.46 + (grain - 0.5) * 0.08) * 255.0, 0, 255).astype(np.uint8)
    orm[:, :, 2] = 0
    Image.fromarray(orm, "RGB").save(os.path.join(tex_dir, "hirise_orm.png"), "PNG")
    Image.fromarray(_height_to_normal(grain, strength=0.35), "RGB").save(os.path.join(tex_dir, "hirise_nrm.png"), "PNG")


def _synthesize_xpl_thin_section(size: int, mode: str = "basalt", seed: int = 7) -> np.ndarray:
    """
    Synthesizes an authentic Cross-Polarized Light (XPL) Petrographic Thin-Section Micrograph!
    - 'basalt': Vivid 2nd-order birefringent olivine phenocrysts (magenta, turquoise, canary gold, emerald)
      + 1st-order albite-twinned plagioclase laths (grey/white zebra stripes) in dark basalt groundmass!
    - 'gypsum': Fibrous satin-spar gypsum vein (silky 1st-order cream, straw-yellow, pale lavender fibers)
      cutting through dark olivine-basalt wall rock!
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)

    if mode == "basalt":
        # Groundmass dark isotropic volcanic glass + fine microlites
        fb = _fbm2d(xx * 24.0, yy * 24.0, seed=seed + 3, octaves=4)
        img = np.zeros((size, size, 3), dtype=np.float32)
        img[:, :, 0] = 18 + 24 * fb
        img[:, :, 1] = 20 + 26 * fb
        img[:, :, 2] = 26 + 32 * fb

        # 1) Fine criss-crossing Plagioclase laths (1st-order grey/white with albite twin stripes!)
        n_laths = 75
        for _ in range(n_laths):
            cx = rng.uniform(0.06, 0.94)
            cy = rng.uniform(0.06, 0.94)
            ang = rng.uniform(0.0, math.pi)
            length = rng.uniform(0.07, 0.19)
            width = rng.uniform(0.011, 0.026)
            ca, sa = math.cos(ang), math.sin(ang)
            dx = xx - cx
            dy = yy - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            m = (np.abs(u) < length * 0.5) & (np.abs(v) < width * 0.5)
            # Albite lamellar twin stripes along width v
            freq = rng.uniform(180.0, 340.0)
            phase = rng.uniform(0.0, 6.28)
            stripe = (np.sin(v * freq + phase) > 0.0).astype(np.float32)
            base_g = rng.uniform(95.0, 175.0)
            alt_g = rng.uniform(195.0, 245.0)
            val = base_g * (1.0 - stripe) + alt_g * stripe
            tint = rng.uniform(0.92, 1.04, size=3)
            for c in range(3):
                img[:, :, c] = np.where(m, np.clip(val * tint[c], 0, 255), img[:, :, c])

        # 2) Voronoi-bounded Polygonal Olivine & Clinopyroxene Phenocrysts (vivid 2nd-order birefringence!)
        n_seeds = 46
        sx = rng.uniform(0.04, 0.96, size=n_seeds).astype(np.float32)
        sy = rng.uniform(0.04, 0.96, size=n_seeds).astype(np.float32)
        # Birefringence palette (authentic Michel-Levy 2nd-order olivine/augite interference hues)
        biref_palette = np.array([
            [232,  52, 152],  # 2nd-order vivid magenta-violet
            [ 34, 194, 224],  # 2nd-order electric turquoise-cyan
            [244, 198,  46],  # 2nd-order bright canary gold
            [ 48, 196, 118],  # 2nd-order emerald green
            [240, 108,  44],  # 2nd-order fiery tangerine
            [ 98, 118, 242],  # 2nd-order royal indigo-blue
            [188, 226,  62],  # 2nd-order chartreuse-olivine
            [228, 224, 212],  # 1st-order white/cream plagioclase phenocryst
            [ 44,  48,  58],  # near-extinction dark crystal
        ], dtype=np.float32)

        # Compute nearest & 2nd-nearest Voronoi seed for crisp crystal grain boundaries
        d1 = np.full((size, size), 1e9, dtype=np.float32)
        d2 = np.full((size, size), 1e9, dtype=np.float32)
        idx1 = np.zeros((size, size), dtype=np.int32)
        for i in range(n_seeds):
            dist = (xx - sx[i]) ** 2 + (yy - sy[i]) ** 2
            closer = dist < d1
            d2 = np.where(closer, d1, np.minimum(d2, dist))
            idx1 = np.where(closer, i, idx1)
            d1 = np.where(closer, dist, d1)

        # Keep ~58% of Voronoi cells as bold phenocrysts (leaving groundmass + laths visible between them!)
        cell_is_pheno = rng.random(n_seeds) < 0.62
        cell_col_idx = rng.integers(0, len(biref_palette), size=n_seeds)
        cell_twinned = rng.random(n_seeds) < 0.28
        cell_ang = rng.uniform(0.0, math.pi, size=n_seeds).astype(np.float32)

        edge_dist = np.sqrt(d2) - np.sqrt(d1)
        pheno_mask = cell_is_pheno[idx1] & (edge_dist > 0.008) & (np.sqrt(d1) < 0.13)
        rim_mask = cell_is_pheno[idx1] & (edge_dist <= 0.011) & (edge_dist > 0.004) & (np.sqrt(d1) < 0.13)

        # Internal undulose extinction & micro-fractures inside olivine grains
        crack_noise = np.abs(_fbm2d(xx * 18.0, yy * 18.0, seed=seed + 21, octaves=4) - 0.5)
        cracks = crack_noise < 0.016
        shimmer = 0.84 + 0.30 * _fbm2d(xx * 9.0, yy * 9.0, seed=seed + 9, octaves=3)

        p_cols = biref_palette[cell_col_idx[idx1]] * shimmer[:, :, None]
        # Subtle twinning bands on selected phenocrysts
        ang_map = cell_ang[idx1]
        twin_wave = 0.85 + 0.15 * np.sign(np.sin((xx * np.cos(ang_map) + yy * np.sin(ang_map)) * 180.0))
        p_cols = np.where((cell_twinned[idx1])[:, :, None], p_cols * twin_wave[:, :, None], p_cols)
        # Dark fracture veins inside olivine
        p_cols = np.where(cracks[:, :, None], p_cols * 0.28, p_cols)

        img = np.where(pheno_mask[:, :, None], np.clip(p_cols, 0, 255), img)
        img = np.where(rim_mask[:, :, None], img * 0.22, img)

    else:
        # 'gypsum': Diagonal luminous fibrous satin-spar gypsum vein across dark vesicular basalt host
        fb = _fbm2d(xx * 18.0, yy * 18.0, seed=seed + 5, octaves=4)
        img = np.zeros((size, size, 3), dtype=np.float32)
        img[:, :, 0] = 28 + 38 * fb
        img[:, :, 1] = 24 + 30 * fb
        img[:, :, 2] = 26 + 32 * fb

        # Diagonal vein coordinate
        v_axis = (yy - 0.5) * 0.82 + (xx - 0.5) * 0.57 + 0.035 * np.sin(xx * 14.0)
        u_axis = -(yy - 0.5) * 0.57 + (xx - 0.5) * 0.82
        vein_half = 0.18 + 0.025 * np.sin(u_axis * 16.0)
        in_vein = np.abs(v_axis) < vein_half
        # Fine parallel satin-spar fibers running perpendicular to vein walls (along v_axis!)
        fib1 = np.sin(u_axis * 260.0 + 1.8 * _fbm2d(xx * 12.0, yy * 12.0, seed=seed + 11, octaves=3))
        fib2 = np.sin(u_axis * 115.0 + 0.7)
        t = 0.5 + 0.35 * fib1 + 0.15 * fib2
        # 1st-order gypsum birefringence: silky pearl-white, pale straw-gold, faint blue-grey
        g_col = np.zeros((size, size, 3), dtype=np.float32)
        g_col[:, :, 0] = np.clip(175 + 78 * t, 0, 255)
        g_col[:, :, 1] = np.clip(168 + 72 * t, 0, 255)
        g_col[:, :, 2] = np.clip(145 + 88 * (1.0 - np.abs(fib2)), 0, 255)
        # Central suture seam inside gypsum vein
        suture = np.abs(v_axis + 0.015 * np.sin(u_axis * 28.0)) < 0.012
        g_col = np.where(suture[:, :, None], g_col * 0.45, g_col)
        img = np.where(in_vein[:, :, None], g_col, img)

    # Circular optical microscope ocular mask + soft optical vignette
    r = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2)
    vig = np.clip(1.08 - 0.65 * (r / 0.5) ** 2.4, 0.55, 1.0)
    img = np.clip(img * vig[:, :, None], 0, 255)

    # Alpha mask (circle radius 0.485)
    alpha = np.clip((0.488 - r) * size * 0.6, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[:, :, :3] = img.astype(np.uint8)
    rgba[:, :, 3] = (alpha * 255.0).astype(np.uint8)
    return rgba


def _generate_stratigraphy_chart(tex_dir: str) -> None:
    """2048x1280 Arcadia Igneous Stratigraphy Column & Cross-Polarized Thin-Section Plate."""
    from PIL import Image, ImageDraw

    W, H = 2048, 1280
    img = Image.new("RGB", (W, H), (244, 238, 224))
    draw = ImageDraw.Draw(img, "RGBA")

    f_title = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 36)
    f_sub   = _load_font(["consolab.ttf", "consola.ttf"], 20)
    f_head  = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 24)
    f_unit  = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 21)
    f_body  = _load_font(["consola.ttf", "arial.ttf"], 17)
    f_tiny  = _load_font(["consola.ttf"], 15)

    # Museum lithograph double border
    draw.rectangle([24, 24, W - 24, H - 24], outline=(44, 33, 26), width=5)
    draw.rectangle([36, 36, W - 36, H - 36], outline=(168, 128, 58), width=2)

    # Title banner
    draw.rectangle([54, 52, W - 54, 152], fill=(38, 29, 24), outline=(176, 134, 58), width=2)
    draw.text((80, 66), "ARCADIA PLANITIA  ·  IGNEOUS STRATIGRAPHY & POLARIZED THIN-SECTION PLATE", fill=(246, 238, 218), font=f_title)
    draw.text((80, 114), "DR. KWAME MENSAH · THARSIS RESOURCES PETROLOGY LAB B-03 · XPL (CROSSED NICOLS) · PLATE IV", fill=(224, 182, 92), font=f_sub)

    # --- LEFT PANEL: STRATIGRAPHIC COLUMN (x in [60..790], y in [180..1210]) ---
    draw.rectangle([58, 178, 792, 1218], fill=(250, 246, 236), outline=(112, 90, 68), width=2)
    draw.text((82, 194), "CORE BOREHOLE STRATIGRAPHY (0.0 – 8.0 m)", fill=(44, 32, 24), font=f_head)
    draw.line([(82, 228), (766, 228)], fill=(168, 128, 58), width=2)

    col_x0, col_x1 = 152, 342
    col_y0, col_y1 = 256, 1176
    col_h = col_y1 - col_y0

    units = [
        # (d0, d1, name, code, desc1, desc2, fill, pattern)
        (0.0, 1.1, "UNIT A1 · AEOLIAN REGOLITH", "M-01 (1.2m)", "Oxidized basaltic dust & lag", "Fe2O3-rich fines, loose clasts", (206, 148, 98), "dots"),
        (1.1, 3.6, "UNIT A2 · OLIVINE BASALT",   "ARC-014",     "Vesicular porphyritic flows",  "Olivine + twinned plagioclase",  (108, 96, 92),  "basalt"),
        (3.6, 5.1, "UNIT A3 · GYPSUM FRACTURE",  "ARC-029",     "Hydrothermal CaSO4·2H2O veins","Fibrous satin-spar infilling",   (228, 214, 182),"gypsum"),
        (5.1, 8.0, "UNIT A4 · GLACIAL ICE TABLE","SHARAD",      "Buried debris-covered ice",    "Low dielectric loss (ε ≈ 3.1)",  (148, 182, 206),"ice"),
    ]

    # Depth axis ticks
    for dm in range(9):
        ty = int(col_y0 + (dm / 8.0) * col_h)
        draw.line([(col_x0 - 16, ty), (col_x0, ty)], fill=(44, 32, 24), width=2)
        draw.text((80, ty - 9), f"-{dm}.0 m", fill=(58, 44, 34), font=f_body)

    rng = np.random.default_rng(104)
    for d0, d1, uname, ucode, desc1, desc2, ucol, pat in units:
        uy0 = int(col_y0 + (d0 / 8.0) * col_h)
        uy1 = int(col_y0 + (d1 / 8.0) * col_h)
        draw.rectangle([col_x0, uy0, col_x1, uy1], fill=ucol, outline=(36, 26, 20), width=3)

        # Crisp lithologic hatch patterns inside column
        if pat == "dots":
            for _ in range(180):
                px = int(rng.uniform(col_x0 + 8, col_x1 - 8))
                py = int(rng.uniform(uy0 + 8, uy1 - 8))
                r = int(rng.integers(1, 4))
                draw.ellipse([px - r, py - r, px + r, py + r], fill=(116, 62, 34, 190))
        elif pat == "basalt":
            # Classic igneous 'v' / '+' lithology symbols
            for py in range(uy0 + 18, uy1 - 12, 28):
                for px in range(col_x0 + 18, col_x1 - 14, 30):
                    ox = 12 if ((py // 28) % 2) else 0
                    cx = px + ox
                    if cx < col_x1 - 12:
                        draw.line([(cx - 6, py - 5), (cx, py + 5), (cx + 6, py - 5)], fill=(238, 228, 212, 205), width=2)
        elif pat == "gypsum":
            # Crisscrossing vein lines & fibrous chevrons
            for py in range(uy0 + 14, uy1 - 8, 22):
                draw.line([(col_x0 + 4, py), (col_x1 - 4, py + 12)], fill=(142, 114, 72, 180), width=2)
                draw.line([(col_x0 + 4, py + 14), (col_x1 - 4, py - 4)], fill=(255, 252, 244, 215), width=3)
        elif pat == "ice":
            for py in range(uy0 + 14, uy1 - 8, 20):
                draw.line([(col_x0 + 6, py), (col_x1 - 6, py)], fill=(236, 246, 255, 195), width=2)
            for px in range(col_x0 + 24, col_x1 - 12, 34):
                for py in range(uy0 + 24, uy1 - 14, 40):
                    draw.line([(px - 5, py - 5), (px + 5, py + 5)], fill=(72, 112, 146, 180), width=2)
                    draw.line([(px + 5, py - 5), (px - 5, py + 5)], fill=(72, 112, 146, 180), width=2)

        # Leader tick & crisp description block to the right of column
        ymid = (uy0 + uy1) // 2
        draw.line([(col_x1, ymid), (col_x1 + 20, ymid)], fill=(44, 32, 24), width=2)
        tx = col_x1 + 30
        draw.text((tx, ymid - 42), uname, fill=(36, 26, 20), font=f_unit)
        draw.rectangle([tx, ymid - 14, tx + 130, ymid + 10], fill=(42, 32, 26))
        draw.text((tx + 8, ymid - 11), ucode, fill=(234, 192, 98), font=f_tiny)
        draw.text((tx, ymid + 18), desc1, fill=(68, 52, 40), font=f_body)
        draw.text((tx, ymid + 40), desc2, fill=(92, 72, 56), font=f_tiny)

    # --- RIGHT PANEL: POLARIZED THIN-SECTION MICROGRAPHS & MICHEL-LEVY CHART ---
    draw.rectangle([820, 178, W - 58, 1218], fill=(28, 24, 22), outline=(176, 134, 58), width=3)
    draw.text((852, 196), "CROSS-POLARIZED PETROGRAPHIC THIN SECTIONS (XPL)", fill=(244, 232, 204), font=f_head)
    draw.text((852, 228), "30 μm STANDARD POLISHED SECTIONS  ·  HIGH-BIREFRINGENCE OLIVINE / PLAGIOCLASE / GYPSUM", fill=(196, 168, 118), font=f_tiny)

    # Primary Large Basalt Thin-Section (650x650 circle)
    ts1_sz = 640
    ts1_rgba = _synthesize_xpl_thin_section(ts1_sz, mode="basalt", seed=17)
    ts1_img = Image.fromarray(ts1_rgba, "RGBA")
    ts1_x, ts1_y = 858, 278
    img.paste(ts1_img, (ts1_x, ts1_y), ts1_img)

    # Crisp brass ocular ring + crosshair reticle + 500 um scale bar on Primary Thin Section
    cx_1, cy_1, r_1 = ts1_x + ts1_sz // 2, ts1_y + ts1_sz // 2, ts1_sz // 2 - 6
    draw.ellipse([cx_1 - r_1, cy_1 - r_1, cx_1 + r_1, cy_1 + r_1], outline=(212, 172, 86, 255), width=5)
    draw.line([(cx_1 - r_1 + 22, cy_1), (cx_1 + r_1 - 22, cy_1)], fill=(255, 255, 255, 85), width=1)
    draw.line([(cx_1, cy_1 - r_1 + 22), (cx_1, cy_1 + r_1 - 22)], fill=(255, 255, 255, 85), width=1)
    # 500 um scale bar
    draw.rectangle([ts1_x + 410, ts1_y + 564, ts1_x + 540, ts1_y + 574], fill=(255, 255, 255, 240), outline=(12, 12, 12, 255), width=1)
    draw.text((ts1_x + 436, ts1_y + 540), "500 μm", fill=(255, 255, 255, 245), font=f_sub)
    draw.text((ts1_x + 128, ts1_y + ts1_sz + 14), "FIG 1. ARC-014 OLIVINE-PHYRIC BASALT (XPL 40×)", fill=(242, 224, 178), font=f_unit)

    # Secondary Gypsum Vein Thin-Section (410x410 circle)
    ts2_sz = 410
    ts2_rgba = _synthesize_xpl_thin_section(ts2_sz, mode="gypsum", seed=29)
    ts2_img = Image.fromarray(ts2_rgba, "RGBA")
    ts2_x, ts2_y = 1544, 290
    img.paste(ts2_img, (ts2_x, ts2_y), ts2_img)
    cx_2, cy_2, r_2 = ts2_x + ts2_sz // 2, ts2_y + ts2_sz // 2, ts2_sz // 2 - 5
    draw.ellipse([cx_2 - r_2, cy_2 - r_2, cx_2 + r_2, cy_2 + r_2], outline=(212, 172, 86, 255), width=4)
    draw.rectangle([ts2_x + 250, ts2_y + 344, ts2_x + 344, ts2_y + 352], fill=(255, 255, 255, 240))
    draw.text((ts2_x + 262, ts2_y + 322), "200 μm", fill=(255, 255, 255, 240), font=f_tiny)
    draw.text((ts2_x + 26, ts2_y + ts2_sz + 14), "FIG 2. ARC-029 GYPSUM VEIN (100×)", fill=(242, 224, 178), font=f_sub)

    # Mineral Optical Key Box under Fig 2
    draw.rectangle([1544, 756, W - 86, 954], fill=(40, 34, 30), outline=(146, 114, 62), width=2)
    draw.text((1564, 770), "MODAL PETROGRAPHY (ARC-014)", fill=(232, 190, 98), font=f_sub)
    minerals = [
        ((232, 52, 152),  "Olivine (Fo78)  · 24% · δ=0.038"),
        ((216, 214, 206), "Plagioclase An62 · 41% · δ=0.009"),
        (( 34, 194, 224), "Clinopyroxene   · 22% · δ=0.026"),
        (( 68,  72,  82), "Fe-Ti Oxides/Glass · 13%"),
    ]
    my_k = 808
    for mc, mlbl in minerals:
        draw.rectangle([1566, my_k + 3, 1586, my_k + 21], fill=mc, outline=(240, 232, 214), width=1)
        draw.text((1598, my_k + 2), mlbl, fill=(234, 226, 210), font=f_body)
        my_k += 34

    # Bottom Michel-Levy Interference Color Bar (authentic optical mineralogy color chart!)
    ml_x0, ml_x1 = 858, W - 86
    ml_y0, ml_y1 = 1028, 1132
    draw.text((ml_x0, ml_y0 - 34), "MICHEL-LÉVY BIREFRINGENCE CHART (30 μm SECTION · Δn RETARDATION)", fill=(232, 192, 102), font=f_sub)
    ml_stops = np.array([0.00, 0.08, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.66, 0.76, 0.86, 1.00], dtype=np.float32)
    ml_cols = np.array([
        [ 16,  16,  20],  # 0.000 Black
        [118, 122, 130],  # 1st-order grey
        [242, 240, 232],  # 1st-order white (Plagioclase)
        [248, 224,  92],  # 1st-order yellow
        [232, 116,  42],  # 1st-order orange-red
        [178,  38, 126],  # 1st/2nd sensitive violet
        [ 44,  96, 228],  # 2nd-order royal blue
        [ 32, 198, 216],  # 2nd-order cyan (Augite)
        [ 56, 206, 108],  # 2nd-order emerald
        [244, 214,  58],  # 2nd-order bright yellow (Olivine)
        [232,  58, 148],  # 2nd-order magenta (Olivine)
        [124, 218, 198],  # 3rd-order pale teal
    ], dtype=np.float32)
    for px in range(ml_x1 - ml_x0):
        t = px / float(ml_x1 - ml_x0 - 1)
        c = tuple(int(np.interp(t, ml_stops, ml_cols[:, k])) for k in range(3))
        draw.line([(ml_x0 + px, ml_y0), (ml_x0 + px, ml_y1)], fill=c)
    draw.rectangle([ml_x0, ml_y0, ml_x1, ml_y1], outline=(232, 214, 178), width=2)
    # Retardation labels
    ticks = [(0.02, "0.000"), (0.18, "0.009 PLAG"), (0.38, "0.018 1st"), (0.58, "0.028 CPX"), (0.78, "0.038 OLIV"), (0.94, "0.055")]
    for tf, tlbl in ticks:
        tx = int(ml_x0 + tf * (ml_x1 - ml_x0))
        draw.line([(tx, ml_y1), (tx, ml_y1 + 10)], fill=(232, 214, 178), width=2)
        draw.text((tx - 24, ml_y1 + 16), tlbl, fill=(224, 212, 190), font=f_tiny)

    img.save(os.path.join(tex_dir, "strat_alb.png"), "PNG")
    # Crisp print satin ORM & subtle normal
    gx_n, gy_n = np.meshgrid(np.linspace(0, 48, 512, dtype=np.float32), np.linspace(0, 30, 320, dtype=np.float32))
    grain = _fbm2d(gx_n, gy_n, seed=31, octaves=3)
    orm = np.zeros((320, 512, 3), dtype=np.uint8)
    orm[:, :, 0] = 255
    orm[:, :, 1] = np.clip((0.42 + (grain - 0.5) * 0.07) * 255.0, 0, 255).astype(np.uint8)
    orm[:, :, 2] = 0
    Image.fromarray(orm, "RGB").save(os.path.join(tex_dir, "strat_orm.png"), "PNG")
    Image.fromarray(_height_to_normal(grain, strength=0.30), "RGB").save(os.path.join(tex_dir, "strat_nrm.png"), "PNG")


def _generate_wood_chess_atlas(tex_dir: str) -> None:
    """
    2048x2048 Multi-Region PBR Wood, Chessboard, Ivory/Ebony, Felt & Stacked Leather Atlas!
    Layout (PIL pixel coords, top-left origin):
      Top-Left     [0..1024,    0..1024]: 8x8 Inlaid Walnut & Curly Maple Chessboard w/ coords a-h, 1-8 & fold seam!
      Top-Right    [1024..2048, 0..1024]: Rich Dark American Walnut wood grain (frames, chess rim, specimen box)
      Bot-Left     [0..1024, 1024..1536]: Warm Cream Ivory / Boxwood grain (White chess pieces)
      Bot-Left-2   [0..1024, 1536..2048]: Deep Satin Ebony wood grain (Black chess pieces)
      Bot-Right-1  [1024..2048, 1024..1536]: Plush Ochre-Gold Woven Felt (Core specimen tray interior liner!)
      Bot-Right-2  [1024..2048, 1536..2048]: Stacked Tanned-Leather Washer Grip & Dark Saddle Leather Straps!
    """
    from PIL import Image, ImageDraw

    S = 2048
    alb = np.zeros((S, S, 3), dtype=np.float32)
    rgh = np.full((S, S), 0.50, dtype=np.float32)
    hgt = np.full((S, S), 0.50, dtype=np.float32)

    # Helper: procedural wood grain in a tile (H, W)
    def make_wood(th, tw, col_a, col_b, seed, freq_x=5.0, freq_y=42.0):
        yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
        xx /= float(tw)
        yy /= float(th)
        warp = _fbm2d(xx * freq_x, yy * (freq_x * 1.6), seed=seed, octaves=4)
        rings = 0.5 + 0.5 * np.sin((yy * freq_y + warp * 9.5) * math.pi)
        fine = _fbm2d(xx * 60.0, yy * 8.0, seed=seed + 13, octaves=3)
        t = np.clip(rings * 0.65 + fine * 0.35, 0.0, 1.0)
        rgb = np.array(col_a, dtype=np.float32) * (1.0 - t[:, :, None]) + np.array(col_b, dtype=np.float32) * t[:, :, None]
        return rgb, t

    # 1) TOP-RIGHT [0:1024, 1024:2048]: Rich Dark American Walnut
    walnut_rgb, walnut_t = make_wood(1024, 1024, (56, 35, 22), (104, 68, 42), seed=5, freq_x=4.0, freq_y=28.0)
    alb[0:1024, 1024:2048] = walnut_rgb
    rgh[0:1024, 1024:2048] = 0.36 + 0.14 * walnut_t
    hgt[0:1024, 1024:2048] = 0.45 + 0.14 * walnut_t

    # 2) TOP-LEFT [0:1024, 0:1024]: Crisp 8x8 Walnut & Curly Maple Folding Chessboard!
    maple_rgb, maple_t = make_wood(1024, 1024, (212, 184, 138), (236, 214, 174), seed=12, freq_x=6.0, freq_y=36.0)
    dark_sq_rgb, dark_sq_t = make_wood(1024, 1024, (68, 42, 26), (112, 72, 44), seed=18, freq_x=5.0, freq_y=32.0)

    # Outer walnut margin inside the 1024x1024 board face (64 px border around 896x896 grid = 112 px per square)
    alb[0:1024, 0:1024] = walnut_rgb * 0.92
    rgh[0:1024, 0:1024] = 0.34
    hgt[0:1024, 0:1024] = 0.54
    pad = 64
    sq = (1024 - 2 * pad) // 8  # 112 px exact!
    for r_idx in range(8):
        # PIL row 0 = rank 8 (top), row 7 = rank 1 (bottom)
        rank = 7 - r_idx  # 7..0
        for file_idx in range(8):
            x0, y0 = pad + file_idx * sq, pad + r_idx * sq
            x1, y1 = x0 + sq, y0 + sq
            # Standard chess: a1 (file=0, rank=0) is DARK! (file + rank) % 2 == 0 -> dark
            is_light = ((file_idx + rank) % 2) == 1
            if is_light:
                alb[y0:y1, x0:x1] = maple_rgb[y0:y1, x0:x1]
                rgh[y0:y1, x0:x1] = 0.30 + 0.08 * maple_t[y0:y1, x0:x1]
                hgt[y0:y1, x0:x1] = 0.52 + 0.04 * maple_t[y0:y1, x0:x1]
            else:
                alb[y0:y1, x0:x1] = dark_sq_rgb[y0:y1, x0:x1]
                rgh[y0:y1, x0:x1] = 0.33 + 0.10 * dark_sq_t[y0:y1, x0:x1]
                hgt[y0:y1, x0:x1] = 0.49 + 0.04 * dark_sq_t[y0:y1, x0:x1]
            # Crisp inlaid bevel seam around each square
            alb[y0:y0 + 2, x0:x1] *= 0.72
            alb[y0:y1, x0:x0 + 2] *= 0.72
            hgt[y0:y0 + 2, x0:x1] = 0.35
            hgt[y0:y1, x0:x0 + 2] = 0.35

    # Thin gold-maple inlay pinstripe surrounding the 8x8 playing field + center folding seam!
    alb[pad - 6:pad - 2, pad - 6:1024 - pad + 6] = (212, 178, 114)
    alb[1024 - pad + 2:1024 - pad + 6, pad - 6:1024 - pad + 6] = (212, 178, 114)
    alb[pad - 6:1024 - pad + 6, pad - 6:pad - 2] = (212, 178, 114)
    alb[pad - 6:1024 - pad + 6, 1024 - pad + 2:1024 - pad + 6] = (212, 178, 114)
    # Center folding hinge seam between ranks 4 and 5 (y = 512)
    alb[510:515, 0:1024] *= 0.35
    hgt[510:515, 0:1024] = 0.12

    # 3) BOT-LEFT-1 [1024:1536, 0:1024]: Warm Cream Ivory / Boxwood (White Chess Pieces)
    iv_rgb, iv_t = make_wood(512, 1024, (226, 210, 176), (246, 236, 212), seed=23, freq_x=5.0, freq_y=22.0)
    alb[1024:1536, 0:1024] = iv_rgb
    rgh[1024:1536, 0:1024] = 0.24 + 0.08 * iv_t
    hgt[1024:1536, 0:1024] = 0.50 + 0.05 * iv_t

    # 4) BOT-LEFT-2 [1536:2048, 0:1024]: Deep Satin Ebony (Black Chess Pieces)
    eb_rgb, eb_t = make_wood(512, 1024, (26, 22, 20), (50, 40, 34), seed=29, freq_x=4.0, freq_y=26.0)
    alb[1536:2048, 0:1024] = eb_rgb
    rgh[1536:2048, 0:1024] = 0.26 + 0.10 * eb_t
    hgt[1536:2048, 0:1024] = 0.50 + 0.06 * eb_t

    # 5) BOT-RIGHT-1 [1024:1536, 1024:2048]: Plush Warm Ochre-Gold Woven Felt (Specimen Box Liner!)
    fy, fx = np.mgrid[0:512, 0:1024].astype(np.float32) / 512.0
    felt_n = _fbm2d(fx * 55.0, fy * 55.0, seed=44, octaves=4)
    felt_micro = _fbm2d(fx * 160.0, fy * 160.0, seed=49, octaves=2)
    ft = np.clip(felt_n * 0.6 + felt_micro * 0.4, 0.0, 1.0)
    alb[1024:1536, 1024:2048] = (
        np.array([154, 106, 36], dtype=np.float32) * (1.0 - ft[:, :, None])
        + np.array([204, 148, 54], dtype=np.float32) * ft[:, :, None]
    )
    rgh[1024:1536, 1024:2048] = 0.88 + 0.08 * ft
    hgt[1024:1536, 1024:2048] = 0.40 + 0.25 * ft

    # 6) BOT-RIGHT-2 [1536:2048, 1024:2048]:
    #    Left half [1024:1536]: Stacked Tanned Leather Washer Grip (Estwing Hammer!)
    #    Right half [1536:2048]: Smooth Oiled Dark Saddle Leather (Satchel straps & tie!)
    ly, lx = np.mgrid[0:512, 0:512].astype(np.float32) / 512.0
    washer_wave = 0.5 + 0.5 * np.sin(ly * 16.0 * 2.0 * math.pi)
    washer_groove = np.clip(washer_wave ** 0.45, 0.0, 1.0)
    l_grain = _fbm2d(lx * 24.0, ly * 18.0, seed=63, octaves=4)
    band_idx = np.floor(ly * 16.0).astype(np.int32)
    band_var = 0.86 + 0.26 * ((band_idx * 37 % 7) / 6.0)
    l_col = (
        np.array([76, 38, 18], dtype=np.float32) * (1.0 - l_grain[:, :, None])
        + np.array([150, 84, 38], dtype=np.float32) * l_grain[:, :, None]
    ) * (0.48 + 0.52 * washer_groove[:, :, None]) * band_var[:, :, None]
    alb[1536:2048, 1024:1536] = np.clip(l_col, 0, 255)
    rgh[1536:2048, 1024:1536] = 0.44 + 0.22 * (1.0 - washer_groove)
    hgt[1536:2048, 1024:1536] = 0.25 + 0.55 * washer_groove

    # Smooth oiled dark saddle leather w/ subtle edge stitch sheen
    s_grain = _fbm2d(lx * 32.0, ly * 32.0, seed=67, octaves=4)
    s_col = (
        np.array([62, 32, 18], dtype=np.float32) * (1.0 - s_grain[:, :, None])
        + np.array([104, 58, 30], dtype=np.float32) * s_grain[:, :, None]
    )
    alb[1536:2048, 1536:2048] = np.clip(s_col, 0, 255)
    rgh[1536:2048, 1536:2048] = 0.48 + 0.14 * s_grain
    hgt[1536:2048, 1536:2048] = 0.46 + 0.12 * s_grain

    # Overlay crisp algebraic chess notation (a-h, 1-8) on the board border using PIL
    alb_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(alb_img)
    f_ch = _load_font(["georgia.ttf", "arialbd.ttf"], 26)
    for fi, ch in enumerate("abcdefgh"):
        cx = pad + fi * sq + sq // 2 - 7
        draw.text((cx, 1024 - pad + 18), ch, fill=(218, 188, 126), font=f_ch)
        draw.text((cx, 18), ch, fill=(218, 188, 126), font=f_ch)
    for ri in range(8):
        rk = str(8 - ri)
        cy = pad + ri * sq + sq // 2 - 14
        draw.text((22, cy), rk, fill=(218, 188, 126), font=f_ch)
        draw.text((1024 - pad + 24, cy), rk, fill=(218, 188, 126), font=f_ch)

    alb_img.save(os.path.join(tex_dir, "wood_chess_alb.png"), "PNG")
    orm = np.zeros((S, S, 3), dtype=np.uint8)
    orm[:, :, 0] = 255
    orm[:, :, 1] = np.clip(rgh * 255.0, 0, 255).astype(np.uint8)
    orm[:, :, 2] = 0
    Image.fromarray(orm, "RGB").save(os.path.join(tex_dir, "wood_chess_orm.png"), "PNG")
    Image.fromarray(_height_to_normal(hgt, strength=2.4), "RGB").save(os.path.join(tex_dir, "wood_chess_nrm.png"), "PNG")


def _generate_metal_brass_atlas(tex_dir: str) -> None:
    """
    1024x1024 Metallic PBR Atlas (Forged Steel, Burnished Antique Brass, Brass Plaque, Enamel Pins):
      Top-Left  [0..512,   0..512]: Forged Brushed Chrome-Vanadium Steel (Estwing hammer, chisel, pin shafts)
      Top-Right [512..1024,0..512]: Burnished Antique Brass (10x loupe, chess hinges, buckles, corner brackets)
      Bot-Left  [0..512,  512..1024]: Engraved Brass Specimen Box Nameplate ("ARCADIA PLANITIA · CORE LOG B-03")
      Bot-Right [512..1024,512..1024]: Quad swatch: Crimson Enamel (TL), Gold Enamel (TR), Dark Graphite/Steel (BL), Knurled Brass (BR)
    """
    from PIL import Image, ImageDraw

    S = 1024
    alb = np.zeros((S, S, 3), dtype=np.float32)
    rgh = np.full((S, S), 0.28, dtype=np.float32)
    met = np.full((S, S), 0.94, dtype=np.float32)
    hgt = np.full((S, S), 0.50, dtype=np.float32)

    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32) / 512.0

    # 1) Forged Brushed Chrome-Vanadium Steel (TL — satin sheen so it gleams cleanly in 3100K interior light!)
    brush_s = _fbm2d(xx * 6.0, yy * 88.0, seed=71, octaves=3)
    patina_s = _fbm2d(xx * 10.0, yy * 10.0, seed=73, octaves=4)
    st = np.clip(brush_s * 0.65 + patina_s * 0.35, 0.0, 1.0)
    alb[0:512, 0:512] = np.clip(np.array([196, 200, 208], dtype=np.float32) * (0.86 + 0.24 * st[:, :, None]), 0, 255)
    rgh[0:512, 0:512] = 0.26 + 0.14 * (1.0 - brush_s)
    met[0:512, 0:512] = 0.80
    hgt[0:512, 0:512] = 0.45 + 0.12 * brush_s

    # 2) Burnished Antique Brass (TR)
    brush_b = _fbm2d(xx * 72.0, yy * 8.0, seed=81, octaves=3)
    patina_b = _fbm2d(xx * 12.0, yy * 12.0, seed=83, octaves=4)
    bt = np.clip(brush_b * 0.55 + patina_b * 0.45, 0.0, 1.0)
    alb[0:512, 512:1024] = (
        np.array([176, 134, 58], dtype=np.float32) * (1.0 - bt[:, :, None])
        + np.array([232, 188, 96], dtype=np.float32) * bt[:, :, None]
    )
    rgh[0:512, 512:1024] = 0.20 + 0.18 * patina_b
    met[0:512, 512:1024] = 0.92
    hgt[0:512, 512:1024] = 0.46 + 0.10 * brush_b

    # 3) Engraved Brass Plaque (BL)
    alb[512:1024, 0:512] = alb[0:512, 512:1024] * 0.96
    rgh[512:1024, 0:512] = 0.24
    met[512:1024, 0:512] = 0.90

    # 4) Bot-Right 4 sub-swatches (256x256 each)
    # 4a Crimson Red Pushpin Enamel [512:768, 512:768]
    alb[512:768, 512:768] = (204, 34, 30)
    rgh[512:768, 512:768] = 0.18
    met[512:768, 512:768] = 0.06
    # 4b Ochre Gold Pushpin Enamel [512:768, 768:1024]
    alb[512:768, 768:1024] = (232, 174, 44)
    rgh[512:768, 768:1024] = 0.18
    met[512:768, 768:1024] = 0.15
    # 4c Dark Forged Gunmetal / Graphite [768:1024, 512:768]
    alb[768:1024, 512:768] = (54, 58, 64)
    rgh[768:1024, 512:768] = 0.36
    met[768:1024, 512:768] = 0.86
    # 4d Diamond-Knurled Brass Bezel [768:1024, 768:1024]
    ky, kx = np.mgrid[0:256, 0:256].astype(np.float32) / 256.0
    knurl = np.sin((kx + ky) * 48.0 * math.pi) * np.sin((kx - ky) * 48.0 * math.pi)
    kn = 0.5 + 0.5 * knurl
    alb[768:1024, 768:1024] = np.array([196, 152, 70], dtype=np.float32) * (0.72 + 0.34 * kn[:, :, None])
    rgh[768:1024, 768:1024] = 0.24 + 0.18 * (1.0 - kn)
    met[768:1024, 768:1024] = 0.92
    hgt[768:1024, 768:1024] = 0.20 + 0.65 * kn

    alb_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(alb_img)
    # Engrave crisp horizontal 4:1 specimen plaque text onto BL quadrant [12..500, 680..816] (matches 0.12 x 0.028 m!)
    draw.rectangle([14, 682, 498, 814], outline=(52, 36, 14), width=5)
    draw.rectangle([22, 690, 490, 806], outline=(84, 62, 24), width=2)
    for sx, sy in [(36, 704), (476, 704), (36, 792), (476, 792)]:
        draw.ellipse([sx - 7, sy - 7, sx + 7, sy + 7], fill=(120, 88, 36), outline=(54, 38, 16), width=2)
        draw.line([(sx - 5, sy - 3), (sx + 5, sy + 3)], fill=(42, 28, 12), width=2)
    f_pl1 = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 34)
    f_pl2 = _load_font(["consolab.ttf", "arialbd.ttf"], 22)
    draw.text((66, 700), "ARCADIA PLANITIA", fill=(36, 24, 10), font=f_pl1)
    draw.line([(60, 744), (452, 744)], fill=(68, 48, 20), width=2)
    draw.text((66, 754), "CORE LOG B-03 · DR. K. MENSAH", fill=(48, 34, 14), font=f_pl2)

    alb_img.save(os.path.join(tex_dir, "metal_brass_alb.png"), "PNG")
    orm = np.zeros((S, S, 3), dtype=np.uint8)
    orm[:, :, 0] = 255
    orm[:, :, 1] = np.clip(rgh * 255.0, 0, 255).astype(np.uint8)
    orm[:, :, 2] = np.clip(met * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(orm, "RGB").save(os.path.join(tex_dir, "metal_brass_orm.png"), "PNG")
    Image.fromarray(_height_to_normal(hgt, strength=2.6), "RGB").save(os.path.join(tex_dir, "metal_brass_nrm.png"), "PNG")


def _generate_geology_field_atlas(tex_dir: str) -> None:
    """
    2048x2048 Geology, Field Notebook, Archival Tags & Dusty Canvas Bag PBR Atlas!
    Layout (PIL pixel coords, top-left origin):
      Top-Left     [0..1024,    0..1024]: Dark Vesicular Martian Basalt (w/ rusty Arcadia dust in pores + drill rings!)
      Top-Right    [1024..2048, 0..1024]: Pale Fibrous Satin-Spar Martian Gypsum Crystal Matrix
      Bot-Left     [0..1024, 1024..2048]: Rugged Yellow Field Book Cover (TL), Cream Ruled Pages (TR), Archival Sample Tags (Bottom half!)
      Bot-Right    [1024..2048, 1024..2048]: Heavy Weathered Khaki-Ochre Waxed Canvas w/ Martian Rust Dust & Stitches!
    """
    from PIL import Image, ImageDraw

    S = 2048
    alb = np.zeros((S, S, 3), dtype=np.float32)
    rgh = np.full((S, S), 0.78, dtype=np.float32)
    hgt = np.full((S, S), 0.50, dtype=np.float32)

    yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32) / 1024.0

    # 1) TOP-LEFT [0:1024, 0:1024]: Dark Vesicular Martian Olivine-Basalt w/ Iron-Oxide Dust & Core Drill Rings
    b_coarse = _fbm2d(xx * 8.0, yy * 8.0, seed=101, octaves=5)
    b_fine   = _fbm2d(xx * 38.0, yy * 38.0, seed=107, octaves=4)
    # Vesicular gas pits
    pits = np.clip((_fbm2d(xx * 26.0, yy * 26.0, seed=113, octaves=3) - 0.62) * 4.5, 0.0, 1.0)
    # Subtle horizontal diamond-drill core striations (visible along cylindrical cores)
    rings = 0.04 * np.sin(yy * 210.0 * math.pi)
    # Natural jagged hydrothermal micro-vein across basalt (warped with multi-octave fBm!)
    v_warp = 0.14 * (_fbm2d(xx * 6.5, yy * 6.5, seed=119, octaves=4) - 0.5)
    vein = np.exp(-(((yy - 0.52 - v_warp) / 0.008) ** 2)) * (0.4 + 0.6 * _fbm2d(xx * 14.0, yy * 14.0, seed=123, octaves=3))
    bh = np.clip(0.55 + 0.25 * (b_coarse - 0.5) + 0.16 * (b_fine - 0.5) - 0.34 * pits + rings, 0.0, 1.0)
    # Dark charcoal-basalt base + warm Martian iron-oxide dust settled in low crevices/pits!
    dust_mask = np.clip((0.52 - bh) * 2.4 + pits * 0.75, 0.0, 0.85)
    bas_col = (
        np.array([46, 44, 46], dtype=np.float32) * (1.0 - b_fine[:, :, None])
        + np.array([78, 70, 68], dtype=np.float32) * b_fine[:, :, None]
    )
    rust_col = np.array([164, 92, 54], dtype=np.float32)
    bas_col = bas_col * (1.0 - dust_mask[:, :, None]) + rust_col * dust_mask[:, :, None]
    bas_col = bas_col * (1.0 - 0.65 * vein[:, :, None]) + np.array([228, 218, 198], dtype=np.float32) * (0.65 * vein[:, :, None])
    alb[0:1024, 0:1024] = np.clip(bas_col, 0, 255)
    rgh[0:1024, 0:1024] = 0.72 + 0.22 * dust_mask - 0.12 * vein
    hgt[0:1024, 0:1024] = bh

    # 2) TOP-RIGHT [0:1024, 1024:2048]: Pale Milky / Honey-Veined Satin-Spar Martian Gypsum
    g_fib = 0.5 + 0.5 * np.sin(xx * 95.0 * math.pi + 4.2 * _fbm2d(xx * 8.0, yy * 16.0, seed=127, octaves=4))
    g_cloud = _fbm2d(xx * 10.0, yy * 10.0, seed=131, octaves=4)
    gt = np.clip(g_fib * 0.45 + g_cloud * 0.55, 0.0, 1.0)
    g_col = (
        np.array([196, 178, 148], dtype=np.float32) * (1.0 - gt[:, :, None])
        + np.array([244, 240, 232], dtype=np.float32) * gt[:, :, None]
    )
    # Subtle dusty iron-oxide host rock streaks along edges
    g_dust = np.clip((_fbm2d(xx * 6.0, yy * 6.0, seed=139, octaves=3) - 0.66) * 3.2, 0.0, 0.55)
    g_col = g_col * (1.0 - g_dust[:, :, None]) + np.array([156, 98, 62], dtype=np.float32) * g_dust[:, :, None]
    alb[0:1024, 1024:2048] = np.clip(g_col, 0, 255)
    rgh[0:1024, 1024:2048] = 0.42 + 0.28 * g_dust + 0.14 * (1.0 - g_fib)
    hgt[0:1024, 1024:2048] = 0.44 + 0.26 * gt

    # 3) BOT-RIGHT [1024:2048, 1024:2048]: Weathered Khaki-Ochre Heavy Waxed Canvas w/ Martian Rust Dust!
    weave = 0.5 + 0.25 * np.sin(xx * 260.0 * math.pi) + 0.25 * np.sin(yy * 260.0 * math.pi)
    c_var = _fbm2d(xx * 7.0, yy * 7.0, seed=151, octaves=4)
    # Martian regolith dust stronger toward bottom of canvas texture (v near 0 / PIL y near 2048)
    dust_grad = np.clip((yy - 0.35) * 1.15 + (c_var - 0.45) * 0.65, 0.0, 0.72)
    canv = (
        np.array([124, 106, 74], dtype=np.float32) * (1.0 - c_var[:, :, None])
        + np.array([162, 140, 96], dtype=np.float32) * c_var[:, :, None]
    ) * (0.90 + 0.16 * weave[:, :, None])
    canv = canv * (1.0 - dust_grad[:, :, None]) + np.array([166, 94, 58], dtype=np.float32) * dust_grad[:, :, None]
    alb[1024:2048, 1024:2048] = np.clip(canv, 0, 255)
    rgh[1024:2048, 1024:2048] = 0.86 + 0.10 * dust_grad
    hgt[1024:2048, 1024:2048] = 0.42 + 0.20 * weave + 0.12 * c_var

    # 4) BOT-LEFT [1024:2048, 0:1024]: Field Book Cover (left half), Ruled Pages + Tags (right half)
    # 4a Yellow Waterproof Field Notebook Cover [x: 0..512, y: 1024..2048] (aspect 1:2 -> covers front/back cleanly!)
    nb_y, nb_x = np.mgrid[0:1024, 0:512].astype(np.float32) / 512.0
    buckram = 0.5 + 0.25 * np.sin(nb_x * 180.0 * math.pi) + 0.25 * np.sin(nb_y * 180.0 * math.pi)
    nb_wear = _fbm2d(nb_x * 6.0, nb_y * 6.0, seed=163, octaves=3)
    # Soft organic Martian dust weathering on bottom-right corner of yellow field book
    nb_corner = np.clip(((nb_x - 0.45) * 1.4 + (nb_y - 1.35) * 1.1) * (0.5 + nb_wear), 0.0, 0.55)
    nb_base = np.array([224, 174, 34], dtype=np.float32) * (0.90 + 0.14 * buckram[:, :, None] - 0.08 * nb_wear[:, :, None])
    nb_base = nb_base * (1.0 - nb_corner[:, :, None]) + np.array([164, 98, 52], dtype=np.float32) * nb_corner[:, :, None]
    alb[1024:2048, 0:512] = np.clip(nb_base, 0, 255)
    rgh[1024:2048, 0:512] = 0.56 + 0.14 * nb_wear
    hgt[1024:2048, 0:512] = 0.48 + 0.10 * buckram

    # 4b Cream Ruled Page Edges [x: 512..1024, y: 1024..1408]
    pg_y = np.arange(384, dtype=np.float32)[:, None]
    page_lines = 0.92 + 0.08 * np.sin(pg_y * 1.6)
    alb[1024:1408, 512:1024] = np.array([238, 230, 208], dtype=np.float32) * page_lines[:, :, None]
    rgh[1024:1408, 512:1024] = 0.78

    # 4c Crisp White Archival Specimen Tags Grid [x: 512..1024, y: 1408..2048]
    alb[1408:2048, 512:1024] = (245, 242, 234)
    rgh[1408:2048, 512:1024] = 0.68

    # Paint crisp PIL graphics onto Field Book Cover & Archival Specimen Tags!
    alb_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(alb_img)

    # Field Book Cover graphics [0..512, 1024..2048]
    # Black buckram cloth spine strip on the left edge
    draw.rectangle([0, 1024, 58, 2048], fill=(32, 30, 28))
    draw.line([(58, 1024), (58, 2048)], fill=(18, 16, 14), width=4)
    # Crisp printed field book frame & typography
    draw.rectangle([82, 1076, 480, 1996], outline=(34, 28, 20), width=5)
    draw.rectangle([94, 1088, 468, 1984], outline=(34, 28, 20), width=2)
    f_nb1 = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 50)
    f_nb2 = _load_font(["bahnschrift.ttf", "arialbd.ttf"], 28)
    f_nb3 = _load_font(["consolab.ttf", "consola.ttf"], 25)
    f_nb4 = _load_font(["consola.ttf"], 22)
    draw.text((120, 1146), "GEOLOGICAL", fill=(28, 24, 18), font=f_nb1)
    draw.text((120, 1208), "FIELD BOOK", fill=(28, 24, 18), font=f_nb1)
    draw.rectangle([120, 1284, 442, 1292], fill=(28, 24, 18))
    draw.text((120, 1320), "ALL-WEATHER TRANSIT", fill=(42, 34, 22), font=f_nb2)
    draw.text((120, 1364), "NO. 3  ·  SOLS 01–48", fill=(42, 34, 22), font=f_nb3)
    # Handwritten-style boxed metadata
    draw.rectangle([120, 1468, 442, 1690], fill=(238, 198, 72), outline=(34, 28, 20), width=3)
    draw.text((138, 1492), "SITE: ARCADIA MC-02", fill=(26, 22, 18), font=f_nb3)
    draw.text((138, 1540), "43.82°N  206.18°E", fill=(26, 22, 18), font=f_nb3)
    draw.text((138, 1590), "DR. K. MENSAH", fill=(26, 22, 18), font=f_nb3)
    draw.text((138, 1638), "THARSIS RESOURCES", fill=(46, 38, 26), font=f_nb4)
    # Subtle geologist hammer & compass emblem at bottom of cover
    cx_e, cy_e = 282, 1835
    draw.ellipse([cx_e - 64, cy_e - 64, cx_e + 64, cy_e + 64], outline=(34, 28, 20), width=4)
    draw.line([(cx_e - 44, cy_e), (cx_e + 44, cy_e)], fill=(34, 28, 20), width=3)
    draw.line([(cx_e, cy_e - 44), (cx_e, cy_e + 44)], fill=(34, 28, 20), width=3)
    draw.polygon([(cx_e, cy_e - 46), (cx_e - 12, cy_e + 6), (cx_e + 12, cy_e + 6)], fill=(34, 28, 20))

    # Crisp Archival Number Tags [512..1024, 1408..2048] -> 2 columns x 4 rows (each 256 x 160 px!)
    tag_specs = [
        # (col, row, code, sub)
        (0, 0, "ARC-014", "OLIVINE BASALT"),
        (1, 0, "ARC-029", "GYPSUM VEIN"),
        (0, 1, "ARC-037", "VESIC. BASALT"),
        (1, 1, "B-03 LAB", "THARSIS RES."),
        (0, 2, "M-01", "DEPTH 1.2 m"),
        (1, 2, "M-02", "DEPTH 2.8 m"),
        (0, 3, "M-03", "DEPTH 4.5 m"),
        (1, 3, "M-04", "DEPTH 6.1 m"),
    ]
    f_tg1 = _load_font(["consolab.ttf", "arialbd.ttf"], 42)
    f_tg2 = _load_font(["consolab.ttf", "consola.ttf"], 22)
    for tc, tr, code, sub in tag_specs:
        tx0 = 512 + tc * 256
        ty0 = 1408 + tr * 160
        draw.rectangle([tx0 + 8, ty0 + 8, tx0 + 248, ty0 + 152], fill=(248, 245, 236), outline=(36, 28, 24), width=4)
        draw.rectangle([tx0 + 12, ty0 + 12, tx0 + 244, ty0 + 30], fill=(176, 54, 38) if code.startswith("ARC") else (188, 134, 42))
        draw.text((tx0 + 28, ty0 + 44), code, fill=(22, 18, 16), font=f_tg1)
        draw.text((tx0 + 28, ty0 + 104), sub, fill=(72, 56, 44), font=f_tg2)

    alb_img.save(os.path.join(tex_dir, "geo_field_alb.png"), "PNG")
    orm = np.zeros((S, S, 3), dtype=np.uint8)
    orm[:, :, 0] = 255
    orm[:, :, 1] = np.clip(rgh * 255.0, 0, 255).astype(np.uint8)
    orm[:, :, 2] = 0
    Image.fromarray(orm, "RGB").save(os.path.join(tex_dir, "geo_field_orm.png"), "PNG")
    Image.fromarray(_height_to_normal(hgt, strength=2.8), "RGB").save(os.path.join(tex_dir, "geo_field_nrm.png"), "PNG")


def generate_all_textures(tex_dir: str) -> None:
    os.makedirs(tex_dir, exist_ok=True)
    print(f"[KWAME-TEX] Generating 2K PIL+NumPy textures into {tex_dir} ...")
    _generate_hirise_map(tex_dir)
    print("  [1/4] HiRISE Arcadia Planitia Topographic Map (2048x1152)")
    _generate_stratigraphy_chart(tex_dir)
    print("  [2/4] Arcadia Igneous Stratigraphy & XPL Thin-Section Plate (2048x1280)")
    _generate_wood_chess_atlas(tex_dir)
    print("  [3/4] Wood, Chessboard, Ivory/Ebony, Felt & Stacked Leather Atlas (2048x2048)")
    _generate_metal_brass_atlas(tex_dir)
    _generate_geology_field_atlas(tex_dir)
    print("  [4/4] Forged Steel/Brass (1024x1024) + Basalt/Gypsum/FieldBook/Canvas Atlas (2048x2048)")
    print("[KWAME-TEX] All 2K PBR textures generated successfully.")


# If invoked directly via system `py` with --generate-textures, run texture gen and exit!
if "--generate-textures" in sys.argv:
    idx = sys.argv.index("--generate-textures")
    out_dir = sys.argv[idx + 1]
    generate_all_textures(out_dir)
    sys.exit(0)


# =============================================================================
# PART 2: BLENDER 5.3.1 3D SCULPTING & GLB PACKING
# =============================================================================
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


# Godot (gx, gy, gz) -> Blender (bx, by, bz) = (gx, -gz, gy)
# Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def pil_rect_to_uv(x0: float, y0: float, x1: float, y1: float, w: float, h: float) -> tuple[float, float, float, float]:
    """Converts PIL pixel rect (top-left origin) to Blender/glTF UV rect (u0, v0_bot, u1, v1_top)."""
    return (x0 / w, 1.0 - y1 / h, x1 / w, 1.0 - y0 / h)


# Exact UV atlas regions
UV_FULL = (0.0, 0.0, 1.0, 1.0)
# Wood/Chess Atlas (2048x2048)
UV_CHESSBOARD = pil_rect_to_uv(0, 0, 1024, 1024, 2048, 2048)
UV_WALNUT     = pil_rect_to_uv(1040, 16, 2032, 1008, 2048, 2048)
UV_IVORY      = pil_rect_to_uv(16, 1040, 1008, 1520, 2048, 2048)
UV_EBONY      = pil_rect_to_uv(16, 1552, 1008, 2032, 2048, 2048)
UV_FELT_OCHRE = pil_rect_to_uv(1040, 1040, 2032, 1520, 2048, 2048)
UV_LEATHER    = pil_rect_to_uv(1040, 1552, 1520, 2032, 2048, 2048)
UV_SADDLE     = pil_rect_to_uv(1552, 1552, 2032, 2032, 2048, 2048)
# Metal/Brass Atlas (1024x1024)
UV_STEEL      = pil_rect_to_uv(16, 16, 496, 496, 1024, 1024)
UV_BRASS      = pil_rect_to_uv(528, 16, 1008, 496, 1024, 1024)
UV_PLAQUE     = pil_rect_to_uv(12, 680, 500, 816, 1024, 1024)
UV_PIN_RED    = pil_rect_to_uv(536, 536, 744, 744, 1024, 1024)
UV_PIN_GOLD   = pil_rect_to_uv(792, 536, 1000, 744, 1024, 1024)
UV_GUNMETAL   = pil_rect_to_uv(536, 792, 744, 1000, 1024, 1024)
UV_KNURL_BR   = pil_rect_to_uv(780, 780, 1012, 1012, 1024, 1024)
# Geology/Field Atlas (2048x2048)
UV_BASALT     = pil_rect_to_uv(16, 16, 1008, 1008, 2048, 2048)
UV_GYPSUM     = pil_rect_to_uv(1040, 16, 2032, 1008, 2048, 2048)
UV_FIELD_COV  = pil_rect_to_uv(4, 1028, 508, 2044, 2048, 2048)
UV_FIELD_SPN  = pil_rect_to_uv(4, 1040, 52, 2030, 2048, 2048)
UV_FIELD_YEL  = pil_rect_to_uv(110, 1040, 480, 1120, 2048, 2048)
UV_PAGES      = pil_rect_to_uv(528, 1040, 1008, 1392, 2048, 2048)
UV_CANVAS     = pil_rect_to_uv(1040, 1040, 2032, 2032, 2048, 2048)

def _tag_uv(col: int, row: int) -> tuple[float, float, float, float]:
    x0 = 512 + col * 256 + 6
    y0 = 1408 + row * 160 + 6
    return pil_rect_to_uv(x0, y0, x0 + 244, y0 + 148, 2048, 2048)

UV_TAG_ARC014 = _tag_uv(0, 0)
UV_TAG_ARC029 = _tag_uv(1, 0)
UV_TAG_ARC037 = _tag_uv(0, 1)
UV_TAG_M01    = _tag_uv(0, 2)
UV_TAG_M02    = _tag_uv(1, 2)
UV_TAG_M03    = _tag_uv(0, 3)
UV_TAG_M04    = _tag_uv(1, 3)


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 PBR MATERIAL SUITE (EXACTLY 6 MATERIALS <= 6 BUDGET!)
# ---------------------------------------------------------------------------
def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def _load_packed_img(path: str, colorspace: str) -> bpy.types.Image:
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def create_materials(tex_dir: str) -> list[bpy.types.Material]:
    ao_grp = _get_or_create_gltf_ao_group()

    def make_pbr(name: str, prefix: str, normal_str: float = 1.0, double_sided: bool = False):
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

        img_alb = _load_packed_img(os.path.join(tex_dir, f"{prefix}_alb.png"), "sRGB")
        img_orm = _load_packed_img(os.path.join(tex_dir, f"{prefix}_orm.png"), "Non-Color")
        img_nrm = _load_packed_img(os.path.join(tex_dir, f"{prefix}_nrm.png"), "Non-Color")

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
        gltf_ao.location = (260, -240)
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

    # 6th Material: Clear Optical Crown Glass for 10x Brass Geologist's Loupe Doublet Lens
    mat_glass = bpy.data.materials.new(name="Mat_Kwame_LoupeGlass")
    mat_glass.use_nodes = True
    mat_glass.use_backface_culling = False
    if hasattr(mat_glass, "blend_method"):
        mat_glass.blend_method = "BLEND"
    bsdf_g = mat_glass.node_tree.nodes.get("Principled BSDF")
    bsdf_g.inputs["Base Color"].default_value = (0.76, 0.90, 0.94, 1.0)
    bsdf_g.inputs["Metallic"].default_value = 0.08
    bsdf_g.inputs["Roughness"].default_value = 0.04
    bsdf_g.inputs["Alpha"].default_value = 0.34
    if "IOR" in bsdf_g.inputs:
        bsdf_g.inputs["IOR"].default_value = 1.52

    # Material index table (0..5):
    # 0: WallArt HiRISE
    # 1: WallArt Stratigraphy
    # 2: Wood / Chess / Ivory / Ebony / Ochre Felt / Stacked Leather
    # 3: Forged Steel / Antique Brass / Engraved Plaque / Enamel Pins
    # 4: Basalt / Gypsum / Field Book / Archival Tags / Dusty Canvas
    # 5: Loupe Optical Glass
    return [
        make_pbr("Mat_Kwame_WallArt_HiRISE",       "hirise",      normal_str=0.35),
        make_pbr("Mat_Kwame_WallArt_Stratigraphy", "strat",       normal_str=0.30),
        make_pbr("Mat_Kwame_Wood_Chess_Atlas",     "wood_chess",  normal_str=0.85),
        make_pbr("Mat_Kwame_ForgedMetal_Brass",    "metal_brass", normal_str=0.90),
        make_pbr("Mat_Kwame_Geology_FieldAtlas",   "geo_field",   normal_str=1.05),
        mat_glass,
    ]


MAT_HIRISE = 0
MAT_STRAT  = 1
MAT_WOOD   = 2
MAT_METAL  = 3
MAT_GEO    = 4
MAT_GLASS  = 5


# ---------------------------------------------------------------------------
# BMESH SCULPTING & UV PRIMITIVES (ALL IN GODOT COORDINATES!)
# ---------------------------------------------------------------------------
def _uv_box_project(bm: bmesh.types.BMesh, faces: list, uv_rect: tuple[float, float, float, float]) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    if not faces:
        return
    pts = [v.co for f in faces for v in f.verts]
    minx, maxx = min(p.x for p in pts), max(p.x for p in pts)
    miny, maxy = min(p.y for p in pts), max(p.y for p in pts)
    minz, maxz = min(p.z for p in pts), max(p.z for p in pts)
    rx = max(maxx - minx, 1e-5)
    ry = max(maxy - miny, 1e-5)
    rz = max(maxz - minz, 1e-5)
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                tu, tv = (c.x - minx) / rx, (c.y - miny) / ry
            elif ax >= ay and ax >= az:
                tu, tv = (c.y - miny) / ry, (c.z - minz) / rz
            else:
                tu, tv = (c.x - minx) / rx, (c.z - minz) / rz
            lp[uv_layer].uv = (u0 + tu * du, v0 + tv * dv)


def add_quad_uv(
    bm: bmesh.types.BMesh,
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    out_dir_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    smooth: bool = False,
) -> bmesh.types.BMFace:
    pts = [gvec(*p) for p in (p_bl, p_br, p_tr, p_tl)]
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if n.dot(gvec(*out_dir_g)) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = smooth
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def _rot_matrix_g(rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0) -> Matrix:
    """Rotation matrix in Blender space corresponding to Godot YXZ Euler (pitch X, yaw Y, roll Z)."""
    e = Euler((math.radians(rx_deg), math.radians(-rz_deg), math.radians(ry_deg)), "YXZ")
    return e.to_matrix().to_4x4()


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
    smooth: bool = False,
) -> list:
    sx, sy, sz = size_g
    # Scale in Blender axes (x=sx, y=sz, z=sy)
    mat_s = Matrix.Diagonal((sx, sz, sy, 1.0))
    mat_r = _rot_matrix_g(*rot_deg)
    mat_t = Matrix.Translation(gvec(*center_g))
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.transform(bm, matrix=mat_s, verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        verts = [v for v in (set(verts) | set(bev.get("verts", []))) if v.is_valid]
    bmesh.ops.transform(bm, matrix=mat_t @ mat_r, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_lathe_g(
    bm: bmesh.types.BMesh,
    profile_ry: list[tuple[float, float]],
    origin_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    segs: int = 12,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale_xz: tuple[float, float] = (1.0, 1.0),
    smooth: bool = True,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> list:
    """Revolves a (radius, local_gy) profile around local +Y axis in Godot space."""
    mat_r = _rot_matrix_g(*rot_deg)
    mat_t = Matrix.Translation(gvec(*origin_g))
    xform = mat_t @ mat_r
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    y_min = min(p[1] for p in profile_ry)
    y_max = max(p[1] for p in profile_ry)
    y_span = max(y_max - y_min, 1e-5)

    rings = []
    for r, ly in profile_ry:
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.tau
            gx = math.cos(a) * r * scale_xz[0]
            gz = math.sin(a) * r * scale_xz[1]
            p = xform @ gvec(gx, ly, gz)
            ring.append(bm.verts.new(p))
        rings.append((ring, (ly - y_min) / y_span))

    faces = []
    for ri in range(len(rings) - 1):
        r0, tv0 = rings[ri]
        r1, tv1 = rings[ri + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new([r0[s], r0[ns], r1[ns], r1[s]])
            f.material_index = mat_idx
            f.smooth = smooth
            # Ensure outward normal
            if f.normal.length > 0:
                pass
            tu0 = s / float(segs)
            tu1 = (s + 1) / float(segs)
            uvs = [(u0 + tu0 * du, v0 + tv0 * dv), (u0 + tu1 * du, v0 + tv0 * dv),
                   (u0 + tu1 * du, v0 + tv1 * dv), (u0 + tu0 * du, v0 + tv1 * dv)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
            faces.append(f)

    if cap_bottom and profile_ry[0][0] > 1e-5:
        f = bm.faces.new(list(reversed(rings[0][0])))
        f.material_index = mat_idx
        f.smooth = False
        _uv_box_project(bm, [f], uv_rect)
        faces.append(f)
    if cap_top and profile_ry[-1][0] > 1e-5:
        f = bm.faces.new(rings[-1][0])
        f.material_index = mat_idx
        f.smooth = False
        _uv_box_project(bm, [f], uv_rect)
        faces.append(f)

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_tube_along_points(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radius: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    segs: int = 8,
    closed: bool = False,
    smooth: bool = True,
) -> list:
    """Sweeps a smooth circular cross-section tube along a 3D polyline in Godot coords."""
    bpts = [gvec(*p) for p in pts_g]
    n = len(bpts)
    if n < 2:
        return []
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    rings = []
    up_hint = Vector((0.0, 0.0, 1.0))  # Blender +Z (Godot +Y)
    prev_n = None
    for i in range(n):
        if closed:
            t = (bpts[(i + 1) % n] - bpts[(i - 1) % n]).normalized()
        elif i == 0:
            t = (bpts[1] - bpts[0]).normalized()
        elif i == n - 1:
            t = (bpts[-1] - bpts[-2]).normalized()
        else:
            t = (bpts[i + 1] - bpts[i - 1]).normalized()
        if prev_n is None:
            ref = up_hint if abs(t.dot(up_hint)) < 0.92 else Vector((1.0, 0.0, 0.0))
            n_vec = t.cross(ref).normalized()
        else:
            # Parallel transport to prevent twist
            n_vec = (prev_n - t * prev_n.dot(t))
            n_vec = n_vec.normalized() if n_vec.length > 1e-5 else t.cross(up_hint).normalized()
        prev_n = n_vec
        b_vec = t.cross(n_vec).normalized()
        ring = []
        for s in range(segs):
            a = (s / float(segs)) * math.tau
            p = bpts[i] + (n_vec * math.cos(a) + b_vec * math.sin(a)) * radius
            ring.append(bm.verts.new(p))
        rings.append(ring)

    faces = []
    count = n if closed else n - 1
    for i in range(count):
        ni = (i + 1) % n
        tv0, tv1 = i / float(max(count, 1)), (i + 1) / float(max(count, 1))
        for s in range(segs):
            ns = (s + 1) % segs
            f = bm.faces.new([rings[i][s], rings[i][ns], rings[ni][ns], rings[ni][s]])
            f.material_index = mat_idx
            f.smooth = smooth
            tu0, tu1 = s / float(segs), (s + 1) / float(segs)
            for lp, uv in zip(f.loops, [(u0 + tu0 * du, v0 + tv0 * dv), (u0 + tu1 * du, v0 + tv0 * dv),
                                        (u0 + tu1 * du, v0 + tv1 * dv), (u0 + tu0 * du, v0 + tv1 * dv)]):
                lp[uv_layer].uv = uv
            faces.append(f)
    if not closed:
        for cap_verts in (list(reversed(rings[0])), rings[-1]):
            f = bm.faces.new(cap_verts)
            f.material_index = mat_idx
            f.smooth = False
            _uv_box_project(bm, [f], uv_rect)
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_sculpted_rock(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    radii_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    seed: int = 1,
    subdiv: int = 2,
    cleavage_planes: int = 7,
    flatten_bottom: bool = True,
) -> tuple[list, float]:
    """
    Sculpts an authentic angular cleaved Martian basalt / gypsum specimen resting flush at center_g[1]!
    Returns (faces, y_top_g).
    """
    rng = np.random.default_rng(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    verts = res["verts"]

    # Random cleavage planes + sharp conchoidal angularity
    planes = []
    for _ in range(cleavage_planes):
        d = rng.normal(size=3)
        d /= (np.linalg.norm(d) + 1e-8)
        off = rng.uniform(0.58, 0.88)
        planes.append((Vector((d[0], d[1], d[2])), off))

    sx, sy, sz = radii_g
    # Sculpt in unit sphere first, then scale into Godot radii and shift flush to y = center_g[1]
    pts_g = []
    for v in verts:
        p = v.co.copy()  # unit sphere
        # Smooth organic irregularity
        ang_n = (
            0.14 * math.sin(p.x * 3.7 + seed) * math.cos(p.y * 4.1 - seed)
            + 0.10 * math.cos(p.z * 5.3 + p.x * 2.9 + seed * 1.7)
            + 0.06 * math.sin((p.x + p.y + p.z) * 7.1 + seed)
        )
        p *= (1.0 + ang_n)
        # Apply crisp planar cleavage cuts
        for pn, poff in planes:
            dot = p.dot(pn)
            if dot > poff:
                p -= pn * (dot - poff) * 0.82
        gx = p.x * sx
        gy = p.z * sy
        gz = p.y * sz
        pts_g.append([gx, gy, gz])

    if flatten_bottom:
        min_gy = min(q[1] for q in pts_g)
        cut_y = min_gy + sy * 0.22
        for q in pts_g:
            if q[1] < cut_y:
                q[1] = cut_y + (q[1] - cut_y) * 0.10

    min_gy = min(q[1] for q in pts_g)
    max_gy = max(q[1] for q in pts_g)
    cx, cy, cz = center_g
    for v, q in zip(verts, pts_g):
        v.co = gvec(cx + q[0], cy + (q[1] - min_gy), cz + q[2])

    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False  # Crisp faceted rock cleavage catches 3100K specular highlights!
    _uv_box_project(bm, faces, uv_rect)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces, cy + (max_gy - min_gy)


def _finalize_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material]) -> bpy.types.Object:
    # Triangulate n-gon caps so glTF 2.0 computes crisp MikkTSpace tangents for all normal maps!
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# =============================================================================
# PROP 1: WallArt_South_ArcadiaHiRISE (0.88 x 0.52 m, flush z=-0.022, 3D pins!)
# =============================================================================
def build_wallart_south_hirise(mats: list) -> bpy.types.Object:
    bm = bmesh.new()
    W, H = 0.88, 0.52
    border = 0.026
    z_back = -0.022   # Dead flush against South wall (wall_s_z = in_z0 + 0.022)
    z_front = +0.012
    z_art = +0.003

    # Dark walnut mitered gallery frame (4 molded rails + subtle inner bevel lip + backing board)
    add_box(bm, (0.0, 0.0, (z_back + z_art) * 0.5), (W - 0.010, H - 0.010, z_art - z_back), MAT_WOOD, UV_WALNUT)
    # Top & Bottom walnut rails
    depth = z_front - z_back
    zc = (z_back + z_front) * 0.5
    add_box(bm, (0.0, +(H - border) * 0.5, zc), (W, border, depth), MAT_WOOD, UV_WALNUT, bevel=0.003)
    add_box(bm, (0.0, -(H - border) * 0.5, zc), (W, border, depth), MAT_WOOD, UV_WALNUT, bevel=0.003)
    # Left & Right walnut rails
    add_box(bm, (-(W - border) * 0.5, 0.0, zc), (border, H - border * 2.0, depth), MAT_WOOD, UV_WALNUT, bevel=0.003)
    add_box(bm, (+(W - border) * 0.5, 0.0, zc), (border, H - border * 2.0, depth), MAT_WOOD, UV_WALNUT, bevel=0.003)
    # Thin brass inner fillet trim accent around print edge
    iw, ih = W - border * 2.0, H - border * 2.0
    t_b = 0.0035
    add_box(bm, (0.0, +ih * 0.5 - t_b * 0.5, z_art + 0.002), (iw, t_b, 0.004), MAT_METAL, UV_BRASS)
    add_box(bm, (0.0, -ih * 0.5 + t_b * 0.5, z_art + 0.002), (iw, t_b, 0.004), MAT_METAL, UV_BRASS)
    add_box(bm, (-iw * 0.5 + t_b * 0.5, 0.0, z_art + 0.002), (t_b, ih, 0.004), MAT_METAL, UV_BRASS)
    add_box(bm, (+iw * 0.5 - t_b * 0.5, 0.0, z_art + 0.002), (t_b, ih, 0.004), MAT_METAL, UV_BRASS)

    # Recessed 2K NASA MRO HiRISE Map Print facing +Z
    aw, ah = iw - 0.005, ih - 0.005
    add_quad_uv(
        bm,
        (-aw * 0.5, -ah * 0.5, z_art + 0.0008),
        (+aw * 0.5, -ah * 0.5, z_art + 0.0008),
        (+aw * 0.5, +ah * 0.5, z_art + 0.0008),
        (-aw * 0.5, +ah * 0.5, z_art + 0.0008),
        (0.0, 0.0, 1.0),
        MAT_HIRISE,
        UV_FULL,
    )

    # 5 Sculpted 3D Physical Pushpins sticking into the exact map marker coordinates!
    pin_shaft = [(0.0007, 0.000), (0.0007, 0.0055)]
    pin_head = [
        (0.0042, 0.0052), (0.0046, 0.0072), (0.0026, 0.0102),
        (0.0044, 0.0142), (0.0024, 0.0164),
    ]
    for _pid, _lbl, _sub, u_p, v_p, col_key in HIRISE_PINS:
        px = (u_p - 0.5) * aw
        py = (0.5 - v_p) * ah
        uv_c = UV_PIN_RED if col_key == "red" else UV_PIN_GOLD
        add_lathe_g(bm, pin_shaft, (px, py, z_art + 0.0005), MAT_METAL, UV_STEEL, segs=6, rot_deg=(90.0, 0.0, 0.0))
        add_lathe_g(bm, pin_head,  (px, py, z_art + 0.0005), MAT_METAL, uv_c,     segs=8, rot_deg=(90.0, 0.0, 0.0))

    return _finalize_obj("WallArt_South_ArcadiaHiRISE", bm, mats)


# =============================================================================
# PROP 2: WallArt_North_StratigraphyChart (0.64 x 0.40 m, flush z=-0.022)
# =============================================================================
def build_wallart_north_stratigraphy(mats: list) -> bpy.types.Object:
    bm = bmesh.new()
    W, H = 0.64, 0.40
    border = 0.022
    z_back = -0.022
    z_front = +0.010
    z_art = +0.002
    depth = z_front - z_back
    zc = (z_back + z_front) * 0.5

    # Backing + mitered dark walnut gallery frame
    add_box(bm, (0.0, 0.0, (z_back + z_art) * 0.5), (W - 0.008, H - 0.008, z_art - z_back), MAT_WOOD, UV_WALNUT)
    add_box(bm, (0.0, +(H - border) * 0.5, zc), (W, border, depth), MAT_WOOD, UV_WALNUT, bevel=0.0025)
    add_box(bm, (0.0, -(H - border) * 0.5, zc), (W, border, depth), MAT_WOOD, UV_WALNUT, bevel=0.0025)
    add_box(bm, (-(W - border) * 0.5, 0.0, zc), (border, H - border * 2.0, depth), MAT_WOOD, UV_WALNUT, bevel=0.0025)
    add_box(bm, (+(W - border) * 0.5, 0.0, zc), (border, H - border * 2.0, depth), MAT_WOOD, UV_WALNUT, bevel=0.0025)

    # Subtle antique brass corner miter pins (4 corners)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_box(bm, (sx * (W * 0.5 - 0.011), sy * (H * 0.5 - 0.011), z_front + 0.0005),
                    (0.012, 0.012, 0.0018), MAT_METAL, UV_BRASS)

    # 2K Stratigraphy & Polarized Thin-Section Plate facing +Z
    aw, ah = W - border * 2.0, H - border * 2.0
    add_quad_uv(
        bm,
        (-aw * 0.5, -ah * 0.5, z_art + 0.0008),
        (+aw * 0.5, -ah * 0.5, z_art + 0.0008),
        (+aw * 0.5, +ah * 0.5, z_art + 0.0008),
        (-aw * 0.5, +ah * 0.5, z_art + 0.0008),
        (0.0, 0.0, 1.0),
        MAT_STRAT,
        UV_FULL,
    )
    return _finalize_obj("WallArt_North_StratigraphyChart", bm, mats)


# =============================================================================
# PROP 3: DeskProp_MagneticTravelChess (0.26 x 0.26 m Sicilian Defense!)
# =============================================================================
def _add_staunton_piece(
    bm: bmesh.types.BMesh,
    kind: str,
    side: str,
    pos_g: tuple[float, float, float],
    yaw_deg: float = 0.0,
    tipped_deg: float = 0.0,
) -> None:
    uv = UV_IVORY if side == "W" else UV_EBONY
    # Lathe profiles (radius, height) in meters (travel chess scale: King = 4.6 cm, Pawn = 2.7 cm)
    # Crisp Staunton silhouettes tuned for <= 12,000 total room budget with smooth normals!
    if kind == "P":
        prof = [
            (0.0086, 0.0000), (0.0086, 0.0032), (0.0064, 0.0054),
            (0.0036, 0.0162), (0.0054, 0.0180), (0.0034, 0.0196),
            (0.0056, 0.0230), (0.0034, 0.0262),
        ]
        segs = 8
    elif kind == "R":
        prof = [
            (0.0098, 0.0000), (0.0098, 0.0036), (0.0068, 0.0068),
            (0.0054, 0.0232), (0.0082, 0.0268), (0.0082, 0.0324), (0.0058, 0.0324),
        ]
        segs = 8
    elif kind == "B":
        prof = [
            (0.0098, 0.0000), (0.0098, 0.0036), (0.0066, 0.0070),
            (0.0042, 0.0226), (0.0064, 0.0246), (0.0046, 0.0264),
            (0.0070, 0.0314), (0.0024, 0.0384),
        ]
        segs = 8
    elif kind == "Q":
        prof = [
            (0.0106, 0.0000), (0.0106, 0.0038), (0.0072, 0.0080),
            (0.0046, 0.0266), (0.0072, 0.0290), (0.0054, 0.0310),
            (0.0082, 0.0380), (0.0034, 0.0414), (0.0018, 0.0440),
        ]
        segs = 10
    elif kind == "K":
        prof = [
            (0.0110, 0.0000), (0.0110, 0.0040), (0.0076, 0.0084),
            (0.0050, 0.0286), (0.0080, 0.0312), (0.0062, 0.0334),
            (0.0086, 0.0406), (0.0028, 0.0430),
        ]
        segs = 10
    else:  # Knight ("N") — turned Staunton pedestal + sculpted arched horse head!
        prof = [
            (0.0100, 0.0000), (0.0100, 0.0036), (0.0070, 0.0072),
            (0.0056, 0.0126), (0.0068, 0.0146), (0.0054, 0.0158),
        ]
        segs = 8

    # If tipped on its side (captured piece), lift center by its base radius so y_min = 0.000!
    px, py, pz = pos_g
    if abs(tipped_deg) > 1.0:
        r_base = prof[0][0]
        py = py + r_base * 0.96
    rot = (tipped_deg, yaw_deg, 0.0)
    add_lathe_g(bm, prof, (px, py, pz), MAT_WOOD, uv, segs=segs, rot_deg=rot)

    # Extra distinctive finials / sculpted Knight head
    if kind == "K" and abs(tipped_deg) < 1.0:
        # Classic Staunton cross finial atop King
        add_box(bm, (px, py + 0.0458, pz), (0.0022, 0.0062, 0.0022), MAT_WOOD, uv, rot_deg=(0.0, yaw_deg, 0.0))
        add_box(bm, (px, py + 0.0468, pz), (0.0058, 0.0020, 0.0022), MAT_WOOD, uv, rot_deg=(0.0, yaw_deg, 0.0))
    elif kind == "R" and abs(tipped_deg) < 1.0:
        # 4 crenellated turret merlons around top of Rook
        for mi in range(4):
            ang = math.radians(yaw_deg + mi * 90.0)
            mx = px + math.cos(ang) * 0.0066
            mz = pz + math.sin(ang) * 0.0066
            add_box(bm, (mx, py + 0.0338, mz), (0.0034, 0.0028, 0.0034), MAT_WOOD, uv, rot_deg=(0.0, yaw_deg + mi * 90.0, 0.0))
    elif kind == "N":
        # Sculpted stylized Staunton Knight: arched neck, forward-pointing snout, mane ridge & twin ears!
        facing = -1.0 if side == "W" else 1.0
        ca = math.cos(math.radians(yaw_deg))
        sa = math.sin(math.radians(yaw_deg))

        def kpt(lx, ly, lz):
            # Apply yaw around Y (facing forward along local Z * facing)
            lz_f = lz * facing
            rx = lx * ca + lz_f * sa
            rz = -lx * sa + lz_f * ca
            return (px + rx, py + ly, pz + rz)

        # Arched neck column
        add_box(bm, kpt(0.0, 0.0225, -0.0012), (0.0076, 0.0155, 0.0098), MAT_WOOD, uv,
                rot_deg=(-14.0 * facing, yaw_deg, 0.0), smooth=True)
        # Forward horse head & tapered muzzle
        add_box(bm, kpt(0.0, 0.0310, +0.0035), (0.0064, 0.0072, 0.0128), MAT_WOOD, uv,
                rot_deg=(+24.0 * facing, yaw_deg, 0.0), smooth=True)
        # Sculpted crest mane along back of neck
        add_box(bm, kpt(0.0, 0.0265, -0.0052), (0.0032, 0.0140, 0.0044), MAT_WOOD, uv,
                rot_deg=(-18.0 * facing, yaw_deg, 0.0), smooth=True)
        # Twin pricked ears
        for ex in (-0.0024, +0.0024):
            add_box(bm, kpt(ex, 0.0358, -0.0012), (0.0018, 0.0044, 0.0024), MAT_WOOD, uv,
                    rot_deg=(-10.0 * facing, yaw_deg, 0.0))


def build_deskprop_chess(mats: list) -> bpy.types.Object:
    bm = bmesh.new()
    B = 0.260  # 0.26 x 0.26 m board!
    H = 0.022  # Board thickness, y in [0.000, 0.022]

    # Folding walnut outer case (two halves separated by subtle hinge seam at z=0)
    add_box(bm, (0.0, H * 0.5, -B * 0.25 - 0.0004), (B, H, B * 0.5 - 0.0008), MAT_WOOD, UV_WALNUT, bevel=0.0025)
    add_box(bm, (0.0, H * 0.5, +B * 0.25 + 0.0004), (B, H, B * 0.5 - 0.0008), MAT_WOOD, UV_WALNUT, bevel=0.0025)

    # Top inlaid 8x8 Walnut & Curly Maple Chessboard surface (full 0.252 x 0.252 m flush inlay!)
    inlay = 0.252
    y_top = H + 0.0004
    add_quad_uv(
        bm,
        (-inlay * 0.5, y_top, +inlay * 0.5),  # BL (a1 side, near-left)
        (+inlay * 0.5, y_top, +inlay * 0.5),  # BR (h1 side, near-right)
        (+inlay * 0.5, y_top, -inlay * 0.5),  # TR (h8 side, far-right)
        (-inlay * 0.5, y_top, -inlay * 0.5),  # TL (a8 side, far-left)
        (0.0, 1.0, 0.0),
        MAT_WOOD,
        UV_CHESSBOARD,
    )

    # Twin gleaming antique brass folding hinges on -X and +X mid-edges (at z=0) + front brass clasp!
    for sx in (-1.0, 1.0):
        # Hinge barrel cylinder along Z
        add_lathe_g(bm, [(0.0032, -0.011), (0.0032, +0.011)], (sx * (B * 0.5 + 0.0024), H * 0.52, 0.0),
                    MAT_METAL, UV_BRASS, segs=10, rot_deg=(90.0, 0.0, 0.0))
        # Hinge brass leaf plates
        add_box(bm, (sx * (B * 0.5 + 0.0008), H * 0.52, 0.0), (0.0022, 0.010, 0.026), MAT_METAL, UV_BRASS)
    # Front antique brass sliding latch clasp on +Z rim
    add_box(bm, (0.0, H * 0.52, +B * 0.5 + 0.0018), (0.024, 0.009, 0.0032), MAT_METAL, UV_BRASS, bevel=0.0008)
    add_box(bm, (0.0, H * 0.52, +B * 0.5 + 0.0038), (0.008, 0.005, 0.0028), MAT_METAL, UV_BRASS)

    # Exact square geometry matching texture's pad=64/1024 -> 896/1024 playing field!
    play_span = inlay * (896.0 / 1024.0)  # 0.2205 m
    sq = play_span / 8.0                  # 0.02756 m per square!

    rng = np.random.default_rng(88)
    for side, kind, alg in CHESS_BOARD_PIECES:
        f_idx = ord(alg[0]) - ord("a")  # 0..7
        r_idx = int(alg[1]) - 1         # 0..7
        # Tiny realistic human micro-offset (+/- 1.5 mm) so board looks genuinely played!
        jx = float(rng.uniform(-0.0014, 0.0014))
        jz = float(rng.uniform(-0.0014, 0.0014))
        gx = (-3.5 + f_idx) * sq + jx
        gz = (+3.5 - r_idx) * sq + jz
        yaw = float(rng.uniform(-22.0, 22.0))
        _add_staunton_piece(bm, kind, side, (gx, y_top, gz), yaw_deg=yaw)

    # Captured pieces resting cleanly on desk surface (y = 0.000) beside the +X edge of the board!
    for side, kind, cgx, cgz, cyaw, ctip in CHESS_CAPTURED_PIECES:
        _add_staunton_piece(bm, kind, side, (cgx, 0.0, cgz), yaw_deg=cyaw, tipped_deg=ctip)

    return _finalize_obj("DeskProp_MagneticTravelChess", bm, mats)


# =============================================================================
# PROP 4: DeskProp_LoupeAndBasaltSamples (10x Brass Loupe + 3 Rocks + Notebook!)
# =============================================================================
def build_deskprop_loupe_and_samples(mats: list) -> bpy.types.Object:
    bm = bmesh.new()

    # --- 4A. RUGGED YELLOW GEOLOGICAL FIELD NOTEBOOK + DRAFTING PENCIL ---
    # Placed at (-0.166, 0.000, +0.125), yaw +6 deg -> 100% on bare wood, 100% off leather mat, clear of mug!
    nb_cx, nb_cz = -0.166, +0.125
    nb_yaw = 6.0
    nb_w, nb_h, nb_l = 0.112, 0.017, 0.168
    # Bottom hardboard cover + cream ruled page block + top cover + dark cloth spine
    add_box(bm, (nb_cx, 0.0018, nb_cz), (nb_w, 0.0036, nb_l), MAT_GEO, UV_FIELD_YEL, rot_deg=(0.0, nb_yaw, 0.0), bevel=0.0008)
    add_box(bm, (nb_cx + 0.002, 0.0085, nb_cz), (nb_w - 0.006, 0.0110, nb_l - 0.006), MAT_GEO, UV_PAGES, rot_deg=(0.0, nb_yaw, 0.0))
    add_box(bm, (nb_cx, nb_h - 0.0018, nb_cz), (nb_w, 0.0036, nb_l), MAT_GEO, UV_FIELD_YEL, rot_deg=(0.0, nb_yaw, 0.0), bevel=0.0008)
    # Crisp printed top cover graphic quad ("GEOLOGICAL FIELD BOOK · ARCADIA MC-02 · DR. K. MENSAH")
    ca, sa = math.cos(math.radians(nb_yaw)), math.sin(math.radians(nb_yaw))

    def nb_pt(lx, ly, lz):
        return (nb_cx + lx * ca + lz * sa, ly, nb_cz - lx * sa + lz * ca)

    add_quad_uv(
        bm,
        nb_pt(-nb_w * 0.49, nb_h + 0.0003, +nb_l * 0.49),
        nb_pt(+nb_w * 0.49, nb_h + 0.0003, +nb_l * 0.49),
        nb_pt(+nb_w * 0.49, nb_h + 0.0003, -nb_l * 0.49),
        nb_pt(-nb_w * 0.49, nb_h + 0.0003, -nb_l * 0.49),
        (0.0, 1.0, 0.0),
        MAT_GEO,
        UV_FIELD_COV,
    )
    # Black cloth spine wrap along left edge of notebook
    add_box(bm, nb_pt(-nb_w * 0.5 + 0.005, nb_h * 0.5, 0.0), (0.011, nb_h + 0.0008, nb_l + 0.001),
            MAT_GEO, UV_FIELD_SPN, rot_deg=(0.0, nb_yaw, 0.0), bevel=0.0012)
    # Yellow hexagonal geologist's pencil resting diagonally atop notebook cover (y = nb_h + r)
    pen_r = 0.0038
    pen_y = nb_h + pen_r
    pen_origin = nb_pt(+0.012, pen_y, +0.068)
    pen_yaw = nb_yaw + 24.0
    add_lathe_g(bm, [(pen_r, 0.0), (pen_r, 0.118), (0.0008, 0.136)], pen_origin, MAT_GEO, UV_FIELD_YEL,
                segs=6, rot_deg=(-90.0, pen_yaw, 0.0), smooth=False)
    # Brass ferrule + pink/red eraser at pencil butt
    add_lathe_g(bm, [(pen_r * 1.03, -0.012), (pen_r * 1.03, 0.001)], pen_origin, MAT_METAL, UV_BRASS,
                segs=8, rot_deg=(-90.0, pen_yaw, 0.0))
    add_lathe_g(bm, [(pen_r * 0.96, -0.020), (pen_r * 0.96, -0.012)], pen_origin, MAT_METAL, UV_PIN_RED,
                segs=8, rot_deg=(-90.0, pen_yaw, 0.0))

    # --- 4B. 3 FACETED RAW MARTIAN BASALT & PALE GYPSUM HAND SPECIMENS + ARCHIVAL TAGS ---
    # All 3 sit on 100% bare walnut wood between mug, mat edge, and monitor base!
    # Specimen 1: ARC-014 — Dark Angular Olivine-Basalt Hand Sample
    s1_pos = (+0.062, 0.000, -0.135)
    _, s1_top = add_sculpted_rock(bm, s1_pos, (0.036, 0.028, 0.030), MAT_GEO, UV_BASALT, seed=14, subdiv=2, cleavage_planes=8)
    # Crisp archival number tag ("ARC-014") resting on front-left of specimen 1 + small card tag
    add_box(bm, (+0.056, 0.0008, -0.095), (0.034, 0.0014, 0.021), MAT_GEO, UV_PAGES, rot_deg=(0.0, -14.0, 0.0))
    c1, s1 = math.cos(math.radians(-14.0)), math.sin(math.radians(-14.0))
    def t1p(lx, lz):
        return (+0.056 + lx * c1 + lz * s1, 0.0018, -0.095 - lx * s1 + lz * c1)
    add_quad_uv(bm, t1p(-0.016, +0.010), t1p(+0.016, +0.010), t1p(+0.016, -0.010), t1p(-0.016, -0.010),
                (0.0, 1.0, 0.0), MAT_GEO, UV_TAG_ARC014)

    # Specimen 2: ARC-029 — Pale Satin-Spar Martian Gypsum Crystal Vein on Dark Basalt Base
    s2_pos = (+0.158, 0.000, -0.162)
    add_sculpted_rock(bm, s2_pos, (0.032, 0.020, 0.025), MAT_GEO, UV_BASALT, seed=29, subdiv=2, cleavage_planes=7)
    # Protruding pale prismatic gypsum crystal cluster atop basalt matrix!
    add_sculpted_rock(bm, (+0.156, 0.018, -0.160), (0.026, 0.018, 0.019), MAT_GEO, UV_GYPSUM, seed=30, subdiv=2, cleavage_planes=9, flatten_bottom=False)
    add_box(bm, (+0.152, 0.036, -0.158), (0.012, 0.020, 0.009), MAT_GEO, UV_GYPSUM, rot_deg=(14.0, 22.0, -18.0))
    add_box(bm, (+0.166, 0.032, -0.168), (0.010, 0.018, 0.008), MAT_GEO, UV_GYPSUM, rot_deg=(-18.0, -35.0, 22.0))
    # Crisp archival tag ("ARC-029") right beside specimen 2
    add_box(bm, (+0.158, 0.0008, -0.125), (0.034, 0.0014, 0.021), MAT_GEO, UV_PAGES, rot_deg=(0.0, 12.0, 0.0))
    c2, s2 = math.cos(math.radians(12.0)), math.sin(math.radians(12.0))
    def t2p(lx, lz):
        return (+0.158 + lx * c2 + lz * s2, 0.0018, -0.125 - lx * s2 + lz * c2)
    add_quad_uv(bm, t2p(-0.016, +0.010), t2p(+0.016, +0.010), t2p(+0.016, -0.010), t2p(-0.016, -0.010),
                (0.0, 1.0, 0.0), MAT_GEO, UV_TAG_ARC029)

    # Specimen 3: ARC-037 — Vesicular Pitted Basalt Cobble
    s3_pos = (+0.146, 0.000, -0.078)
    add_sculpted_rock(bm, s3_pos, (0.026, 0.020, 0.022), MAT_GEO, UV_BASALT, seed=37, subdiv=2, cleavage_planes=7)
    # Tiny archival sticker pasted cleanly onto Specimen 3's upper front facet
    add_box(bm, (+0.130, 0.0008, -0.056), (0.028, 0.0014, 0.017), MAT_GEO, UV_PAGES, rot_deg=(0.0, -8.0, 0.0))
    c3, s3 = math.cos(math.radians(-8.0)), math.sin(math.radians(-8.0))
    def t3p(lx, lz):
        return (+0.130 + lx * c3 + lz * s3, 0.0018, -0.056 - lx * s3 + lz * c3)
    add_quad_uv(bm, t3p(-0.013, +0.008), t3p(+0.013, +0.008), t3p(+0.013, -0.008), t3p(-0.013, -0.008),
                (0.0, 1.0, 0.0), MAT_GEO, UV_TAG_ARC037)

    # --- 4C. SCULPTED FOLD-OUT 10x BRASS JEWELER'S HAND LENS (GEOLOGIST'S LOUPE) + LANYARD ---
    # Placed on bare wood at (+0.042, 0.000, -0.058), pivoted open 132 deg!
    lp_x, lp_z = +0.042, -0.058
    lp_h = 0.0155
    # Teardrop brass swing-out protective C-housing (top & bottom plates + curved back spine)
    h_yaw = -28.0
    add_box(bm, (lp_x, 0.0014, lp_z), (0.036, 0.0024, 0.024), MAT_METAL, UV_BRASS, rot_deg=(0.0, h_yaw, 0.0), bevel=0.0010)
    add_box(bm, (lp_x, lp_h - 0.0014, lp_z), (0.036, 0.0024, 0.024), MAT_METAL, UV_BRASS, rot_deg=(0.0, h_yaw, 0.0), bevel=0.0010)
    # Curved heel spine connecting top & bottom protective plates
    ch, sh = math.cos(math.radians(h_yaw)), math.sin(math.radians(h_yaw))
    def lpt(lx, ly, lz):
        return (lp_x + lx * ch + lz * sh, ly, lp_z - lx * sh + lz * ch)
    add_lathe_g(bm, [(0.012, 0.0002), (0.012, lp_h - 0.0002)], lpt(-0.015, 0.0, 0.0), MAT_METAL, UV_BRASS, segs=12)
    # Brass pivot rivet pin at nose end of housing
    piv = lpt(+0.014, 0.0, 0.0)
    add_lathe_g(bm, [(0.0032, 0.000), (0.0032, lp_h + 0.0018)], piv, MAT_METAL, UV_STEEL, segs=8)
    # Folded-out knurled brass lens barrel swung open 132 deg from pivot!
    lens_c = (piv[0] + 0.018, 0.0018, piv[2] + 0.011)
    add_lathe_g(
        bm,
        [(0.0118, 0.0), (0.0124, 0.0022), (0.0124, 0.0108), (0.0118, 0.0130), (0.0094, 0.0130), (0.0094, 0.0)],
        lens_c, MAT_METAL, UV_KNURL_BR, segs=18, cap_bottom=False, cap_top=False,
    )
    # Swing arm lug linking pivot to lens barrel
    add_box(bm, ((piv[0] + lens_c[0]) * 0.5, 0.0082, (piv[2] + lens_c[2]) * 0.5),
            (0.016, 0.0085, 0.0075), MAT_METAL, UV_BRASS, rot_deg=(0.0, -32.0, 0.0))
    # Clear convex optical glass doublet lens inside the knurled brass bezel (Mat_Kwame_LoupeGlass!)
    add_lathe_g(
        bm,
        [(0.0004, 0.0022), (0.0055, 0.0030), (0.0095, 0.0050), (0.0095, 0.0084), (0.0055, 0.0104), (0.0004, 0.0112)],
        lens_c, MAT_GLASS, UV_FULL, segs=16, smooth=True, cap_bottom=False, cap_top=False,
    )
    # Tiny brass lanyard bail ring at heel of loupe housing
    bail = lpt(-0.027, 0.0078, 0.0)
    bail_pts = [
        (bail[0] + math.cos(a) * 0.0046, bail[1], bail[2] + math.sin(a) * 0.0046)
        for a in [i * math.tau / 10.0 for i in range(10)]
    ]
    add_tube_along_points(bm, bail_pts, 0.0011, MAT_METAL, UV_BRASS, segs=6, closed=True)

    # Graceful coiled woven ochre-canvas lanyard curving around specimens on bare wood (y >= 0.0022, lz < -0.045!)
    lanyard_pts = [
        (bail[0] - 0.003, 0.0060, bail[2]),
        (bail[0] - 0.016, 0.0026, bail[2] - 0.016),
        (-0.006, 0.0024, -0.105),
        (+0.002, 0.0024, -0.168),
        (+0.048, 0.0024, -0.206),
        (+0.118, 0.0024, -0.214),
        (+0.188, 0.0024, -0.204),
        (+0.208, 0.0024, -0.165),
        (+0.198, 0.0024, -0.108),
        (+0.168, 0.0024, -0.052),
        (+0.106, 0.0024, -0.056),
        (bail[0] - 0.002, 0.0042, bail[2] - 0.006),
    ]
    add_tube_along_points(bm, lanyard_pts, 0.0023, MAT_GEO, UV_CANVAS, segs=7, closed=False)

    return _finalize_obj("DeskProp_LoupeAndBasaltSamples", bm, mats)


# =============================================================================
# PROP 5: Caddy_FieldHammerAndBoots (Estwing Rock Pick + Dusty Canvas Field Bag)
#   Safe envelope on low bench: lx in [-0.34, +0.34], ly in [0.00, 0.30], lz in [-0.15, +0.155]
# =============================================================================
def build_caddy_hammer_and_bag(mats: list) -> bpy.types.Object:
    bm = bmesh.new()

    # --- 5A. DUSTY KHAKI-OCHRE CANVAS GEOLOGIST'S FIELD SAMPLE SATCHEL ---
    # Left half of South-wall low bench: cx = -0.165, cz = -0.028, yaw = -8 deg, height 0.235 m (24 cm below shelf!)
    bg_x, bg_z = -0.165, -0.028
    bg_yaw = -8.0
    cb, sb = math.cos(math.radians(bg_yaw)), math.sin(math.radians(bg_yaw))

    def bpt(lx, ly, lz):
        return (bg_x + lx * cb + lz * sb, ly, bg_z - lx * sb + lz * cb)

    # Organic slouched pleated canvas bag body built from lofted rounded-rectangular cross sections!
    # Cross-section rings from bottom (y=0.000) to top shoulder (y=0.225):
    bag_sections = [
        # (y, half_w, half_d, bulge, z_shift)
        (0.000, 0.128, 0.068, 0.006, +0.004),
        (0.022, 0.142, 0.078, 0.010, +0.006),
        (0.078, 0.146, 0.080, 0.012, +0.003),
        (0.145, 0.138, 0.070, 0.009, -0.004),
        (0.205, 0.132, 0.056, 0.006, -0.010),
        (0.228, 0.122, 0.042, 0.004, -0.012),
    ]
    n_ring = 20
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = UV_CANVAS
    du, dv = u1 - u0, v1 - v0

    bag_rings = []
    for y_s, hw, hd, blg, zs in bag_sections:
        ring = []
        for s in range(n_ring):
            a = (s / float(n_ring)) * math.tau
            ca_s, sa_s = math.cos(a), math.sin(a)
            # Superellipse cross-section (soft rectangular canvas satchel!)
            sx_r = math.copysign(abs(ca_s) ** 0.55, ca_s) * hw
            sz_r = math.copysign(abs(sa_s) ** 0.55, sa_s) * hd
            # Organic fabric crease modulation
            crease = 1.0 + 0.03 * math.sin(a * 4.0 + y_s * 18.0)
            lx = sx_r * crease
            lz = sz_r * crease + zs + blg * math.cos(a * 2.0)
            ring.append(bm.verts.new(gvec(*bpt(lx, y_s, lz))))
        bag_rings.append((ring, y_s / 0.228))

    bag_faces = []
    for ri in range(len(bag_rings) - 1):
        r0, tv0 = bag_rings[ri]
        r1, tv1 = bag_rings[ri + 1]
        for s in range(n_ring):
            ns = (s + 1) % n_ring
            f = bm.faces.new([r0[s], r0[ns], r1[ns], r1[s]])
            f.material_index = MAT_GEO
            f.smooth = True
            tu0, tu1 = s / float(n_ring), (s + 1) / float(n_ring)
            # Keep canvas dust gradient at the bottom (v near v0 -> PIL bottom!)
            for lp, uv in zip(f.loops, [(u0 + tu0 * du, v0 + tv0 * dv), (u0 + tu1 * du, v0 + tv0 * dv),
                                        (u0 + tu1 * du, v0 + tv1 * dv), (u0 + tu0 * du, v0 + tv1 * dv)]):
                lp[uv_layer].uv = uv
            bag_faces.append(f)
    # Cap bottom & top of satchel body
    for cap_v in (list(reversed(bag_rings[0][0])), bag_rings[-1][0]):
        fc = bm.faces.new(cap_v)
        fc.material_index = MAT_GEO
        fc.smooth = False
        _uv_box_project(bm, [fc], UV_CANVAS)
        bag_faces.append(fc)
    bmesh.ops.recalc_face_normals(bm, faces=bag_faces)

    # Draped Top Fold-Over Canvas Flap (curving cleanly from back-top over front face!)
    flap_profile = [
        # (y, z_front_offset)
        (0.215, -0.056), (0.236, -0.022), (0.238, +0.026),
        (0.216, +0.068), (0.165, +0.088), (0.105, +0.092), (0.088, +0.089),
    ]
    flap_hw = 0.136
    flap_t = 0.008
    flap_segs_x = 6
    flap_top_grid = []
    flap_bot_grid = []
    for fi, (fy, fz) in enumerate(flap_profile):
        row_t, row_b = [], []
        for xi in range(flap_segs_x + 1):
            tx = -1.0 + 2.0 * (xi / float(flap_segs_x))
            lx = tx * flap_hw
            sag = -0.006 * (1.0 - tx * tx) if fi >= 4 else 0.0
            row_t.append(bm.verts.new(gvec(*bpt(lx, fy + flap_t + sag, fz + flap_t * 0.7))))
            row_b.append(bm.verts.new(gvec(*bpt(lx, fy + sag, fz))))
        flap_top_grid.append(row_t)
        flap_bot_grid.append(row_b)

    flap_faces = []
    for fi in range(len(flap_profile) - 1):
        for xi in range(flap_segs_x):
            f1 = bm.faces.new([flap_top_grid[fi][xi], flap_top_grid[fi][xi + 1],
                               flap_top_grid[fi + 1][xi + 1], flap_top_grid[fi + 1][xi]])
            f2 = bm.faces.new([flap_bot_grid[fi][xi + 1], flap_bot_grid[fi][xi],
                               flap_bot_grid[fi + 1][xi], flap_bot_grid[fi + 1][xi + 1]])
            for ff in (f1, f2):
                ff.material_index = MAT_GEO
                ff.smooth = True
                flap_faces.append(ff)
    # Stitch front lip & side edges of flap
    for xi in range(flap_segs_x):
        f_lip = bm.faces.new([flap_top_grid[-1][xi], flap_top_grid[-1][xi + 1],
                              flap_bot_grid[-1][xi + 1], flap_bot_grid[-1][xi]])
        f_lip.material_index = MAT_GEO
        flap_faces.append(f_lip)
    for fi in range(len(flap_profile) - 1):
        f_l = bm.faces.new([flap_bot_grid[fi][0], flap_top_grid[fi][0], flap_top_grid[fi + 1][0], flap_bot_grid[fi + 1][0]])
        f_r = bm.faces.new([flap_top_grid[fi][-1], flap_bot_grid[fi][-1], flap_bot_grid[fi + 1][-1], flap_top_grid[fi + 1][-1]])
        for ff in (f_l, f_r):
            ff.material_index = MAT_GEO
            flap_faces.append(ff)
    _uv_box_project(bm, flap_faces, UV_CANVAS)
    bmesh.ops.recalc_face_normals(bm, faces=flap_faces)

    # Twin Dark Leather Closing Straps + Gleaming Brass Roller Buckles on Front Flap!
    for sx in (-0.072, +0.072):
        add_box(bm, bpt(sx, 0.162, +0.095), (0.022, 0.125, 0.006), MAT_WOOD, UV_SADDLE, rot_deg=(-7.0, bg_yaw, 0.0), bevel=0.0012)
        add_box(bm, bpt(sx, 0.064, +0.090), (0.022, 0.056, 0.006), MAT_WOOD, UV_SADDLE, rot_deg=(+4.0, bg_yaw, 0.0), bevel=0.0012)
        # Brass rectangular roller buckle frame + tongue
        add_box(bm, bpt(sx, 0.094, +0.098), (0.028, 0.024, 0.005), MAT_METAL, UV_BRASS, rot_deg=(0.0, bg_yaw, 0.0), bevel=0.0010)
        add_box(bm, bpt(sx, 0.094, +0.100), (0.004, 0.020, 0.004), MAT_METAL, UV_BRASS, rot_deg=(0.0, bg_yaw, 0.0))

    # Pleated Right Side Sample Pouch + Tucked Brushed-Steel Rock Chisel peeking out!
    add_box(bm, bpt(+0.146, 0.078, +0.002), (0.026, 0.112, 0.088), MAT_GEO, UV_CANVAS, rot_deg=(0.0, bg_yaw, 0.0), bevel=0.006, smooth=True)
    # Brushed-steel geologist's cold chisel resting inside side pocket
    chisel_base = bpt(+0.148, 0.112, -0.012)
    add_lathe_g(bm, [(0.0075, 0.0), (0.0075, 0.088), (0.0085, 0.094), (0.0068, 0.098)],
                chisel_base, MAT_METAL, UV_STEEL, segs=8, rot_deg=(-8.0, bg_yaw, -12.0), smooth=False)

    # Coiled Canvas Shoulder Strap draping from bag's left brass D-ring onto bench (y >= 0.004)
    add_box(bm, bpt(-0.144, 0.165, 0.0), (0.008, 0.022, 0.022), MAT_METAL, UV_BRASS, rot_deg=(0.0, bg_yaw, 0.0))
    strap_pts = [
        bpt(-0.146, 0.158, +0.004),
        bpt(-0.166, 0.092, +0.038),
        bpt(-0.158, 0.016, +0.088),
        bpt(-0.112, 0.007, +0.114),
        bpt(-0.020, 0.007, +0.112),
        bpt(+0.055, 0.007, +0.104),
        bpt(+0.130, 0.014, +0.076),
        bpt(+0.152, 0.092, +0.032),
        bpt(+0.144, 0.158, +0.002),
    ]
    add_tube_along_points(bm, strap_pts, 0.0068, MAT_GEO, UV_CANVAS, segs=6, closed=False)

    # --- 5B. FORGED ONE-PIECE STEEL ESTWING-STYLE GEOLOGIST'S ROCK PICK HAMMER ---
    # Resting diagonally on the right half of the low bench: lx in [+0.02, +0.32], lz in [-0.12, +0.12], y_min = 0.000!
    hm_cx, hm_cz = +0.175, +0.002
    hm_yaw = -48.0  # Grip toward front-left, forged steel pick head toward back-right!
    chm, shm = math.cos(math.radians(hm_yaw)), math.sin(math.radians(hm_yaw))

    def hpt(lx, ly, lz):
        # Local X runs along hammer handle (butt=-0.165 -> head=+0.150); Y is up (resting on bench y_min=0); Z is head pick axis!
        return (hm_cx + lx * chm + lz * shm, ly, hm_cz - lx * shm + lz * chm)

    # Stacked tanned-leather oval washer grip (lx in [-0.160, -0.022], radius_y = 0.0155 -> centered at y = 0.0165!)
    grip_y = 0.0165
    grip_prof = []
    n_washers = 14
    grip_len = 0.136
    for wi in range(n_washers):
        t0 = wi / float(n_washers)
        t1 = (wi + 0.5) / float(n_washers)
        # Ergonomic swell in middle of Estwing leather grip!
        r_env0 = 0.0138 + 0.0032 * math.sin(t0 * math.pi)
        r_env1 = 0.0138 + 0.0032 * math.sin(t1 * math.pi)
        grip_prof.append((r_env0 * 0.90, t0 * grip_len))
        grip_prof.append((r_env1 * 1.03, t1 * grip_len))
    grip_prof.append((0.0135, grip_len))
    # Rotate lathe (+Y -> +X in hammer local coords via rz=-90, then yaw by hm_yaw!)
    add_lathe_g(
        bm, grip_prof, hpt(-0.158, grip_y, 0.0), MAT_WOOD, UV_LEATHER,
        segs=14, rot_deg=(0.0, hm_yaw, -90.0), scale_xz=(0.86, 1.15), smooth=True,
    )
    # Polished forged steel butt cap & bolster collar at ends of leather grip
    add_lathe_g(bm, [(0.0128, -0.008), (0.0144, 0.0)], hpt(-0.158, grip_y, 0.0), MAT_METAL, UV_STEEL,
                segs=12, rot_deg=(0.0, hm_yaw, -90.0), scale_xz=(0.86, 1.15))
    add_lathe_g(bm, [(0.0138, 0.0), (0.0110, 0.010)], hpt(-0.022, grip_y, 0.0), MAT_METAL, UV_STEEL,
                segs=12, rot_deg=(0.0, hm_yaw, -90.0), scale_xz=(0.84, 1.10))

    # One-Piece Forged Steel I-Beam Shank (lx in [-0.016, +0.136])
    add_box(bm, hpt(+0.060, grip_y, 0.0), (0.154, 0.010, 0.018), MAT_METAL, UV_STEEL, rot_deg=(0.0, hm_yaw, 0.0), bevel=0.0018)
    # Forged I-beam recessed web ridges (top & bottom flanges!)
    add_box(bm, hpt(+0.060, grip_y, +0.0075), (0.146, 0.013, 0.0045), MAT_METAL, UV_STEEL, rot_deg=(0.0, hm_yaw, 0.0), bevel=0.0008)
    add_box(bm, hpt(+0.060, grip_y, -0.0075), (0.146, 0.013, 0.0045), MAT_METAL, UV_STEEL, rot_deg=(0.0, hm_yaw, 0.0), bevel=0.0008)

    # Forged Steel Rock Pick Head (square striking poll on -Z side, long curved/tapered pointed pick on +Z side!)
    # Resting flat on bench so bottom of head touches y = 0.000!
    head_y = 0.0155
    # Central eye block
    add_box(bm, hpt(+0.136, head_y, 0.0), (0.030, 0.029, 0.034), MAT_METAL, UV_STEEL, rot_deg=(0.0, hm_yaw, 0.0), bevel=0.003)
    # Square striking poll (-Z side, length 4.8 cm)
    add_box(bm, hpt(+0.136, head_y, -0.036), (0.025, 0.025, 0.044), MAT_METAL, UV_STEEL, rot_deg=(0.0, hm_yaw, 0.0), bevel=0.0025)
    # Chamfered hardened striking face cap
    add_box(bm, hpt(+0.136, head_y, -0.060), (0.021, 0.021, 0.006), MAT_METAL, UV_GUNMETAL, rot_deg=(0.0, hm_yaw, 0.0), bevel=0.0015)

    # Tapered Square-Section Curved Geological Pick Point (+Z side, extending 11.2 cm to sharp tip!)
    pick_stations = [
        # (local_z, half_x, half_y, x_curve_drop)
        (+0.015, 0.0135, 0.0135,  0.0000),
        (+0.045, 0.0108, 0.0102, -0.0035),
        (+0.078, 0.0072, 0.0068, -0.0095),
        (+0.106, 0.0038, 0.0036, -0.0165),
        (+0.126, 0.0012, 0.0012, -0.0225),
    ]
    p_rings = []
    for pz_s, hx_s, hy_s, xdrop in pick_stations:
        ring = [
            bm.verts.new(gvec(*hpt(+0.136 + xdrop - hx_s, head_y - hy_s, pz_s))),
            bm.verts.new(gvec(*hpt(+0.136 + xdrop + hx_s, head_y - hy_s, pz_s))),
            bm.verts.new(gvec(*hpt(+0.136 + xdrop + hx_s, head_y + hy_s, pz_s))),
            bm.verts.new(gvec(*hpt(+0.136 + xdrop - hx_s, head_y + hy_s, pz_s))),
        ]
        p_rings.append(ring)
    pick_faces = []
    for ri in range(len(p_rings) - 1):
        for s in range(4):
            ns = (s + 1) % 4
            f = bm.faces.new([p_rings[ri][s], p_rings[ri][ns], p_rings[ri + 1][ns], p_rings[ri + 1][s]])
            f.material_index = MAT_METAL
            f.smooth = False
            pick_faces.append(f)
    ftip = bm.faces.new(p_rings[-1])
    ftip.material_index = MAT_METAL
    pick_faces.append(ftip)
    _uv_box_project(bm, pick_faces, UV_STEEL)
    bmesh.ops.recalc_face_normals(bm, faces=pick_faces)

    # Small dusty rolled canvas sample pouch tucked neatly near back-right of bench
    add_lathe_g(bm, [(0.024, 0.0), (0.026, 0.02), (0.026, 0.095), (0.023, 0.115)],
                (+0.225, 0.024, -0.095), MAT_GEO, UV_CANVAS, segs=12, rot_deg=(0.0, 18.0, -90.0))
    # Leather tie cord around canvas roll
    add_lathe_g(bm, [(0.0272, 0.052), (0.0272, 0.062)], (+0.225, 0.024, -0.095),
                MAT_WOOD, UV_SADDLE, segs=12, rot_deg=(0.0, 18.0, -90.0))

    return _finalize_obj("Caddy_FieldHammerAndBoots", bm, mats)


# =============================================================================
# PROP 6: ShelfTop_CoreSpecimenBox (Walnut + Ochre Felt Tray + 4 Basalt Cores!)
#   Rests flush y_min = 0.000 on desk-left bookcase top (ftop + 1.90)
#   Sloped open-front museum display cradle so all 4 cores shine clearly from eye level!
# =============================================================================
def build_shelftop_core_specimen_box(mats: list) -> bpy.types.Object:
    bm = bmesh.new()
    W = 0.440   # Width along X (fits comfortably on 0.80 m bookcase top)
    D = 0.230   # Depth along Z (fits cleanly on 0.35 m bookcase top)
    wall_t = 0.014
    h_back = 0.092
    h_front = 0.032

    # Base walnut floor slab (y in [0.000, 0.012])
    add_box(bm, (0.0, 0.006, 0.0), (W, 0.012, D), MAT_WOOD, UV_WALNUT, bevel=0.0015)
    # Back tall walnut wall (z = -D/2 + wall_t/2)
    add_box(bm, (0.0, h_back * 0.5, -D * 0.5 + wall_t * 0.5), (W, h_back, wall_t), MAT_WOOD, UV_WALNUT, bevel=0.0015)
    # Low front walnut retaining lip (z = +D/2 - wall_t/2)
    add_box(bm, (0.0, h_front * 0.5, +D * 0.5 - wall_t * 0.5), (W, h_front, wall_t), MAT_WOOD, UV_WALNUT, bevel=0.0015)

    # Sloped walnut left & right side cheeks (taper smoothly from h_back at -Z to h_front at +Z!)
    for sx in (-1.0, 1.0):
        x_out = sx * (W * 0.5)
        x_in  = sx * (W * 0.5 - wall_t)
        x0, x1 = min(x_out, x_in), max(x_out, x_in)
        z0, z1 = -D * 0.5 + wall_t, +D * 0.5 - wall_t
        pts = [
            (x0, 0.012, z0), (x1, 0.012, z0), (x1, 0.012, z1), (x0, 0.012, z1),
            (x0, h_back, z0), (x1, h_back, z0), (x1, h_front, z1), (x0, h_front, z1),
        ]
        vs = [bm.verts.new(gvec(*p)) for p in pts]
        side_fs = [
            bm.faces.new([vs[0], vs[3], vs[7], vs[4]]),  # -X
            bm.faces.new([vs[1], vs[5], vs[6], vs[2]]),  # +X
            bm.faces.new([vs[4], vs[7], vs[6], vs[5]]),  # Top sloped bevel
            bm.faces.new([vs[0], vs[4], vs[5], vs[1]]),  # Back seam
            bm.faces.new([vs[3], vs[2], vs[6], vs[7]]),  # Front seam
        ]
        for f in side_fs:
            f.material_index = MAT_WOOD
            f.smooth = False
        _uv_box_project(bm, side_fs, UV_WALNUT)
        bmesh.ops.recalc_face_normals(bm, faces=side_fs)

    # 4 Antique Brass Corner L-Brackets + Engraved Front Brass Nameplate ("ARCADIA PLANITIA · CORE LOG B-03")
    for sx in (-1.0, 1.0):
        # Front corners
        add_box(bm, (sx * (W * 0.5 + 0.001), h_front * 0.5, +D * 0.5 - 0.010), (0.0024, h_front - 0.006, 0.022), MAT_METAL, UV_BRASS)
        add_box(bm, (sx * (W * 0.5 - 0.010), h_front * 0.5, +D * 0.5 + 0.001), (0.022, h_front - 0.006, 0.0024), MAT_METAL, UV_BRASS)
        # Back corners
        add_box(bm, (sx * (W * 0.5 + 0.001), h_back * 0.5, -D * 0.5 + 0.010), (0.0024, h_back - 0.010, 0.022), MAT_METAL, UV_BRASS)
    # Front centered etched brass plaque (exact 4:1 aspect ratio matching UV_PLAQUE!)
    add_box(bm, (0.0, h_front * 0.50, +D * 0.5 + 0.0014), (0.126, 0.028, 0.0024), MAT_METAL, UV_BRASS)
    add_quad_uv(
        bm,
        (-0.061, h_front * 0.50 - 0.013, +D * 0.5 + 0.0029),
        (+0.061, h_front * 0.50 - 0.013, +D * 0.5 + 0.0029),
        (+0.061, h_front * 0.50 + 0.013, +D * 0.5 + 0.0029),
        (-0.061, h_front * 0.50 + 0.013, +D * 0.5 + 0.0029),
        (0.0, 0.0, 1.0),
        MAT_METAL,
        UV_PLAQUE,
    )

    # Interior Plush Ochre-Gold Felt-Lined Forward-Tilted Cradle Ramp (18 deg forward tilt!)
    tilt_deg = 18.0
    add_box(bm, (0.0, 0.042, -0.006), (W - wall_t * 2.0 - 0.002, 0.016, D - wall_t * 2.0 - 0.010),
            MAT_WOOD, UV_FELT_OCHRE, rot_deg=(tilt_deg, 0.0, 0.0))
    # Back felt cushion pad inside tray
    add_box(bm, (0.0, 0.052, -D * 0.5 + wall_t + 0.004), (W - wall_t * 2.0 - 0.004, 0.072, 0.006), MAT_WOOD, UV_FELT_OCHRE)

    # 3 Interior Ochre-Felt-Wrapped Divider Ribs creating 4 bespoke core slots!
    inner_w = W - wall_t * 2.0
    bay_w = inner_w / 4.0
    for di in range(1, 4):
        dx = -inner_w * 0.5 + di * bay_w
        add_box(bm, (dx, 0.056, -0.004), (0.010, 0.026, D - wall_t * 2.0 - 0.018),
                MAT_WOOD, UV_FELT_OCHRE, rot_deg=(tilt_deg, 0.0, 0.0), bevel=0.0018)

    # --- 4 CYLINDRICAL DRILLED MARTIAN BASALT CORE PLUGS ---
    # Each core rests snugly in its ochre-felt bay, angled 18 deg forward so circular rock faces shine proudly!
    core_specs = [
        # (bay_idx, length, radius, tag_uv, has_gypsum_band, seed)
        (0, 0.152, 0.0235, UV_TAG_M01, False, 201),
        (1, 0.166, 0.0235, UV_TAG_M02, True,  202),
        (2, 0.144, 0.0235, UV_TAG_M03, True,  203),
        (3, 0.160, 0.0235, UV_TAG_M04, False, 204),
    ]
    rad_t = math.radians(tilt_deg)
    ct, st = math.cos(rad_t), math.sin(rad_t)

    for bi, clen, crad, tuv, has_gyp, cseed in core_specs:
        cx = -inner_w * 0.5 + (bi + 0.5) * bay_w
        # Core axis runs along the tilted cradle (+Z forward, angled downward by 18 deg toward +Z)
        # Center of core sits right on top of the tilted felt ramp!
        # Let's build the core cylinder with subtle organic diamond-drill surface relief & fractured end face!
        rng = np.random.default_rng(cseed)
        segs_c = 18
        n_rings = 7
        uv_layer = bm.loops.layers.uv.verify()
        bu0, bv0, bu1, bv1 = UV_BASALT
        bdu, bdv = bu1 - bu0, bv1 - bv0
        gu0, gv0, gu1, gv1 = UV_GYPSUM
        gdu, gdv = gu1 - gu0, gv1 - gv0

        # Anchor back of core at z_back_c, extending forward along tilted axis (0, -st, +ct)
        z_start = -0.082
        y_start = 0.042 + 0.008 + crad + (-z_start) * math.tan(rad_t) * 0.92
        c_rings = []
        for ri in range(n_rings):
            t_ax = ri / float(n_rings - 1)
            dist = t_ax * clen
            ring = []
            for s in range(segs_c):
                a = (s / float(segs_c)) * math.tau
                # Subtle core diameter micro-grooves + fractured front edge irregularity
                r_mod = crad * (1.0 + 0.015 * math.sin(t_ax * 22.0) + float(rng.uniform(-0.012, 0.012)))
                end_jit = float(rng.uniform(-0.0045, 0.0045)) if ri in (0, n_rings - 1) else 0.0
                d_eff = dist + end_jit
                lx = cx + math.cos(a) * r_mod
                # Perpendicular to tilted axis in Y-Z plane: (0, +ct, +st)
                ly = y_start - d_eff * st + math.sin(a) * r_mod * ct
                lz = z_start + d_eff * ct + math.sin(a) * r_mod * st
                ring.append(bm.verts.new(gvec(lx, ly, lz)))
            c_rings.append((ring, t_ax))

        c_faces = []
        for ri in range(n_rings - 1):
            r0, tv0 = c_rings[ri]
            r1, tv1 = c_rings[ri + 1]
            # Give cores #2 and #3 an authentic pale Martian gypsum mineral band across one segment!
            use_gyp = has_gyp and (ri == 3)
            u_a, v_a, du_a, dv_a = (gu0, gv0, gdu, gdv) if use_gyp else (bu0, bv0, bdu, bdv)
            for s in range(segs_c):
                ns = (s + 1) % segs_c
                f = bm.faces.new([r0[s], r0[ns], r1[ns], r1[s]])
                f.material_index = MAT_GEO
                f.smooth = True
                tu0, tu1 = s / float(segs_c), (s + 1) / float(segs_c)
                for lp, uv in zip(f.loops, [(u_a + tu0 * du_a, v_a + tv0 * dv_a), (u_a + tu1 * du_a, v_a + tv0 * dv_a),
                                            (u_a + tu1 * du_a, v_a + tv1 * dv_a), (u_a + tu0 * du_a, v_a + tv1 * dv_a)]):
                    lp[uv_layer].uv = uv
                c_faces.append(f)

        # Organically fractured front & back core end-caps with seamless planar rock UVs (zero pie-slice seams!)
        for end_idx, rev in ((0, True), (-1, False)):
            ring_v = c_rings[end_idx][0]
            center_p = sum((v.co for v in ring_v), Vector((0.0, 0.0, 0.0))) / float(len(ring_v))
            out_b = gvec(0.0, -st, ct) if end_idx == -1 else gvec(0.0, st, -ct)
            v_ctr = bm.verts.new(center_p + out_b * float(rng.uniform(0.002, 0.0045)))
            cap_fs = []
            for s in range(segs_c):
                ns = (s + 1) % segs_c
                tri = [ring_v[s], ring_v[ns], v_ctr] if not rev else [ring_v[ns], ring_v[s], v_ctr]
                fc = bm.faces.new(tri)
                fc.material_index = MAT_GEO
                fc.smooth = False
                for lp in fc.loops:
                    d_v = lp.vert.co - center_p
                    pu = max(0.05, min(0.95, 0.5 + d_v.x / (crad * 2.2)))
                    pv = max(0.05, min(0.95, 0.5 + d_v.z / (crad * 2.2)))
                    lp[uv_layer].uv = (bu0 + pu * bdu * 0.35 + (bi * 0.14) * bdu, bv0 + pv * bdv * 0.35 + 0.12 * bdv)
                cap_fs.append(fc)
            c_faces.extend(cap_fs)
        bmesh.ops.recalc_face_normals(bm, faces=c_faces)

        # Crisp White Archival Depth Collar Band centered neatly across top of each core ("M-01".."M-04")!
        d_band0, d_band1 = clen * 0.60, clen * 0.84
        n_arc = 7
        tu0, tv0, tu1, tv1 = tuv
        arc_top, arc_bot = [], []
        for ai in range(n_arc + 1):
            frac = ai / float(n_arc)
            ang = math.radians(142.0 - frac * 104.0)  # centered symmetrically across top (+142 -> +38 deg)!
            r_lbl = crad + 0.0011
            for d_p, arr in ((d_band0, arc_top), (d_band1, arc_bot)):
                lx = cx + math.cos(ang) * r_lbl
                ly = y_start - d_p * st + math.sin(ang) * r_lbl * ct
                lz = z_start + d_p * ct + math.sin(ang) * r_lbl * st
                arr.append((bm.verts.new(gvec(lx, ly, lz)), frac))
        for ai in range(n_arc):
            v_bl, f0 = arc_bot[ai]
            v_br, f1 = arc_bot[ai + 1]
            v_tr, _  = arc_top[ai + 1]
            v_tl, _  = arc_top[ai]
            f = bm.faces.new([v_bl, v_br, v_tr, v_tl])
            f.material_index = MAT_GEO
            f.smooth = True
            for lp, uv in zip(f.loops, [
                (tu0 + f0 * (tu1 - tu0), tv0),
                (tu0 + f1 * (tu1 - tu0), tv0),
                (tu0 + f1 * (tu1 - tu0), tv1),
                (tu0 + f0 * (tu1 - tu0), tv1),
            ]):
                lp[uv_layer].uv = uv

    return _finalize_obj("ShelfTop_CoreSpecimenBox", bm, mats)


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def _parse_arg(flag: str, default: str | None = None) -> str | None:
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def _ensure_floor_flush(obj: bpy.types.Object) -> float:
    """Shifts mesh vertices strictly so Godot y_min (Blender z_min) == 0.0000 m."""
    mesh = obj.data
    z_min = min(v.co.z for v in mesh.vertices)
    if abs(z_min) > 1e-6:
        for v in mesh.vertices:
            v.co.z -= z_min
        mesh.update()
    return z_min


def build_all() -> None:
    script_path = os.path.abspath(__file__)
    repo_root = os.path.abspath(os.path.join(os.path.dirname(script_path), "..", "..", ".."))
    out_glb = os.path.join(repo_root, "game", "assets", "props", "berths", "berth_h2_b3_kwame_props.glb")
    os.makedirs(os.path.dirname(out_glb), exist_ok=True)

    tex_dir = _parse_arg("--tex-dir")
    cleanup_tex = False
    if not tex_dir:
        tex_dir = os.path.join(tempfile.gettempdir(), "wp_h2_b3_kwame_tex")
        cleanup_tex = False
    os.makedirs(tex_dir, exist_ok=True)

    # 1) Generate all 2K PIL + NumPy textures via system Python (`py` or `python`) unless --skip-tex
    if "--skip-tex" not in sys.argv:
        py_exe = shutil.which("py") or shutil.which("python")
        if not py_exe:
            raise RuntimeError("Could not find system Python (`py` or `python`) with PIL for 2K texture generation!")
        print(f"[KWAME-BUILD] Running 2K texture generator with: {py_exe}")
        subprocess.run([py_exe, script_path, "--generate-textures", tex_dir], check=True)

    # 2) Reset Blender scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 3) Create exact 6 PBR materials with packed 2K textures
    mats = create_materials(tex_dir)

    # 4) Sculpt all 6 named hero props
    objs = [
        build_wallart_south_hirise(mats),
        build_wallart_north_stratigraphy(mats),
        build_deskprop_chess(mats),
        build_deskprop_loupe_and_samples(mats),
        build_caddy_hammer_and_bag(mats),
        build_shelftop_core_specimen_box(mats),
    ]

    # Enforce exact flush y_min == 0.0000 m on all 4 tabletop/bench/shelf props!
    flush_names = {
        "DeskProp_MagneticTravelChess",
        "DeskProp_LoupeAndBasaltSamples",
        "Caddy_FieldHammerAndBoots",
        "ShelfTop_CoreSpecimenBox",
    }
    for obj in objs:
        if obj.name in flush_names:
            shift = _ensure_floor_flush(obj)
            if abs(shift) > 1e-5:
                print(f"  [FLUSH] Adjusted {obj.name} y_min by {-shift * 1000.0:+.2f} mm -> 0.000 mm")

    # 5) Audit Tri Count, Material Budget & Exact Godot Bounds!
    total_tris = 0
    used_mats = set()
    print("=" * 84)
    print("  H2 B3 — DR. KWAME MENSAH HERO PROP PACK AUDIT (GODOT Y-UP METERS)")
    print("=" * 84)
    for obj in objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        tris = len(mesh.loop_triangles)
        total_tris += tris
        for poly in mesh.polygons:
            if poly.material_index < len(mesh.materials) and mesh.materials[poly.material_index]:
                used_mats.add(mesh.materials[poly.material_index].name)
        g_pts = [(v.co.x, v.co.z, -v.co.y) for v in mesh.vertices]
        gmin = [min(p[i] for p in g_pts) for i in range(3)]
        gmax = [max(p[i] for p in g_pts) for i in range(3)]
        gsz  = [gmax[i] - gmin[i] for i in range(3)]
        print(
            f"  {obj.name:<34} | {tris:5,} tris | "
            f"size=({gsz[0]:.3f}, {gsz[1]:.3f}, {gsz[2]:.3f}) | "
            f"y=[{gmin[1]:+.4f}, {gmax[1]:+.4f}] z=[{gmin[2]:+.4f}, {gmax[2]:+.4f}]"
        )
    print("-" * 84)
    print(f"  TOTAL TRIS     : {total_tris:,} / 12,000 budget ({'PASS' if total_tris <= 12000 else 'OVER BUDGET!'})")
    print(f"  PBR MATERIALS  : {len(used_mats)} / 6 budget -> {sorted(used_mats)}")
    print("=" * 84)

    if total_tris > 12000:
        raise RuntimeError(f"Triangle budget exceeded: {total_tris} > 12000!")
    if len(used_mats) > 6:
        raise RuntimeError(f"Material budget exceeded: {len(used_mats)} > 6!")

    # 6) Export self-contained packed GLB (Godot Y-up, normals + tangents + PBR textures packed!)
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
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
    size_mb = os.path.getsize(out_glb) / (1024.0 * 1024.0)
    print(f"[KWAME-BUILD] Exported packed GLB -> {out_glb} ({size_mb:.2f} MB)")

    if cleanup_tex:
        shutil.rmtree(tex_dir, ignore_errors=True)


if __name__ == "__main__":
    build_all()
