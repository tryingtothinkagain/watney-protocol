#!/usr/bin/env python3
"""
H3 B4 — Owen "Ollie" Halvorsen Bespoke AAA Hero Prop Pack Builder
100% Pure Gemini Neon: Blender 5.3.1 + 2K Procedural PIL/NumPy Textures (ZERO AI image gen!)

Usage:
  Blender build & GLB export:
    blender --background --python tools/blender/berths/build_berth_h3_b4_ollie.py
  Standalone 2K texture atlas generation (called automatically by Blender via `py`):
    py tools/blender/berths/build_berth_h3_b4_ollie.py --gen-textures <out_dir>

Outputs:
  game/assets/props/berths/berth_h3_b4_ollie_props.glb

Budget guarantees (enforced before export):
  - <= 12,000 triangles total across all 7 hero props
  - <= 6 packed PBR materials
  - 0 lights
  - Every tabletop/surface prop strictly flush at y_min = 0.0 (Blender z_min = 0.0)
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_GLB = REPO_ROOT / "game" / "assets" / "props" / "berths" / "berth_h3_b4_ollie_props.glb"

MAX_TRIS = 12000
MAX_MATS = 6


# ==============================================================================
# PART 1: 2K PROCEDURAL VECTOR / PIL + NUMPY TEXTURE GENERATOR
# ==============================================================================

def _font(names: list[str], size: int):
    from PIL import ImageFont
    fonts_dir = Path(r"C:\Windows\Fonts")
    for n in names:
        p = fonts_dir / n
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_centered(draw, xy, text, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((xy[0] - tw / 2 - bbox[0], xy[1] - th / 2 - bbox[1]), text, font=font, fill=fill)


def _draw_maple_leaf(draw, cx: float, cy: float, r: float, fill, angle_deg: float = 0.0):
    """Draw a crisp iconic 11-point Canadian maple leaf polygon."""
    # Classic symmetric silhouette points in normalized [-1, 1] space (y down)
    raw = [
        (0.00, -1.00),
        (0.16, -0.62), (0.36, -0.72), (0.30, -0.34),
        (0.58, -0.44), (0.52, -0.22), (0.94, -0.18),
        (0.76,  0.04), (0.86,  0.22), (0.44,  0.20),
        (0.50,  0.42), (0.06,  0.34), (0.06,  0.88),
        (-0.06, 0.88), (-0.06, 0.34), (-0.50, 0.42),
        (-0.44, 0.20), (-0.86, 0.22), (-0.76, 0.04),
        (-0.94, -0.18), (-0.52, -0.22), (-0.58, -0.44),
        (-0.30, -0.34), (-0.36, -0.72), (-0.16, -0.62),
    ]
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for px, py in raw:
        rx = px * ca - py * sa
        ry = px * sa + py * ca
        pts.append((cx + rx * r, cy + ry * r))
    draw.polygon(pts, fill=fill)


def _generate_all_textures(out_dir: Path) -> None:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(47188)  # Arcadia Planitia 47N 188E seed

    # --------------------------------------------------------------------------
    # 1. MATTE PRINT ATLAS (2048x2048) + ROUGHNESS (1024x1024) + BUMP (1024x1024)
    # --------------------------------------------------------------------------
    W, H = 2048, 2048
    img = Image.new("RGB", (W, H), (225, 220, 210))
    d = ImageDraw.Draw(img)

    # Roughness canvas (grayscale: 0..255 -> 0..1) and Bump canvas (128 neutral)
    rough_img = Image.new("L", (1024, 1024), 192)
    dr = ImageDraw.Draw(rough_img)
    bump_img = Image.new("L", (1024, 1024), 128)
    db = ImageDraw.Draw(bump_img)

    # === REGION A: LEFT POSTER (16..992, 16..1228) ===
    # "VISIT ARCADIA PLANITIA — LOW GRAVITY, NO TRAFFIC"
    ax0, ay0, ax1, ay1 = 16, 16, 992, 1228
    aw, ah = ax1 - ax0, ay1 - ay0
    # Warm Tyvek cream border
    d.rectangle([ax0, ay0, ax1, ay1], fill=(238, 227, 202))
    m = 34
    ix0, iy0, ix1, iy1 = ax0 + m, ay0 + m, ax1 - m, ay1 - m
    iw, ih = ix1 - ix0, iy1 - iy0

    # Deep retro space-teal to burnt-sienna dusk gradient sky
    sky_h = int(ih * 0.62)
    for yy in range(sky_h):
        t = yy / max(1, sky_h - 1)
        if t < 0.55:
            u = t / 0.55
            c = (
                int(16 + u * (24 - 16)),
                int(52 + u * (92 - 52)),
                int(68 + u * (102 - 68)),
            )
        else:
            u = (t - 0.55) / 0.45
            c = (
                int(24 + u * (198 - 24)),
                int(92 + u * (112 - 92)),
                int(102 + u * (64 - 102)),
            )
        d.line([(ix0, iy0 + yy), (ix1, iy0 + yy)], fill=c)

    # Crisp geometric stars & 4-point retro starbursts in upper sky
    stars = [
        (0.12, 0.10, 14), (0.26, 0.06, 8), (0.82, 0.08, 16), (0.89, 0.16, 10),
        (0.18, 0.22, 9), (0.72, 0.20, 11), (0.38, 0.12, 6), (0.61, 0.09, 7),
        (0.08, 0.30, 7), (0.92, 0.28, 8), (0.48, 0.19, 6), (0.29, 0.26, 5),
    ]
    for sx_f, sy_f, sr in stars:
        sx = ix0 + sx_f * iw
        sy = iy0 + sy_f * ih
        if sr >= 10:
            # 4-point mid-century starburst
            pts = [
                (sx, sy - sr), (sx + sr * 0.22, sy - sr * 0.22),
                (sx + sr, sy), (sx + sr * 0.22, sy + sr * 0.22),
                (sx, sy + sr), (sx - sr * 0.22, sy + sr * 0.22),
                (sx - sr, sy), (sx - sr * 0.22, sy - sr * 0.22),
            ]
            d.polygon(pts, fill=(244, 232, 198))
        else:
            d.ellipse([sx - sr * 0.4, sy - sr * 0.4, sx + sr * 0.4, sy + sr * 0.4], fill=(238, 228, 196))

    # Giant retro cream-ochre Martian sun / concentric halo rings behind horizon
    sun_cx = ix0 + iw * 0.50
    sun_cy = iy0 + ih * 0.46
    for rad, col in [
        (255, (214, 134, 68)),
        (205, (230, 158, 78)),
        (158, (242, 194, 110)),
        (116, (248, 224, 166)),
    ]:
        d.ellipse([sun_cx - rad, sun_cy - rad, sun_cx + rad, sun_cy + rad], fill=col)

    # Subtle Phobos crescent in upper-left teal sky
    ph_x, ph_y = ix0 + iw * 0.20, iy0 + ih * 0.24
    d.ellipse([ph_x - 22, ph_y - 18, ph_x + 22, ph_y + 18], fill=(224, 192, 148))
    d.ellipse([ph_x - 12, ph_y - 22, ph_x + 28, ph_y + 16], fill=(21, 76, 88))

    # Layered mid-century Arcadia Planitia mesas & plains (far -> near)
    d.polygon([
        (ix0, iy0 + ih * 0.54), (ix0 + iw * 0.16, iy0 + ih * 0.44),
        (ix0 + iw * 0.34, iy0 + ih * 0.44), (ix0 + iw * 0.44, iy0 + ih * 0.52),
        (ix0 + iw * 0.62, iy0 + ih * 0.51), (ix0 + iw * 0.74, iy0 + ih * 0.42),
        (ix0 + iw * 0.90, iy0 + ih * 0.43), (ix1, iy0 + ih * 0.50),
        (ix1, iy1), (ix0, iy1),
    ], fill=(172, 74, 42))

    # Mid-ground ochre ridge
    d.polygon([
        (ix0, iy0 + ih * 0.59), (ix0 + iw * 0.28, iy0 + ih * 0.53),
        (ix0 + iw * 0.56, iy0 + ih * 0.57), (ix0 + iw * 0.84, iy0 + ih * 0.52),
        (ix1, iy0 + ih * 0.58), (ix1, iy1), (ix0, iy1),
    ], fill=(138, 52, 32))

    # Stylized vaulted Arcadia Hab domes + solar wing array on mid-plain
    hab_y = iy0 + ih * 0.585
    for hx_f, hw_d, hh_d in [(0.36, 118, 52), (0.51, 142, 62), (0.66, 118, 52)]:
        hx = ix0 + iw * hx_f
        d.pieslice([hx - hw_d / 2, hab_y - hh_d, hx + hw_d / 2, hab_y + hh_d], 180, 360, fill=(238, 224, 194))
        d.rectangle([hx - hw_d / 2, hab_y - 8, hx + hw_d / 2, hab_y + 12], fill=(218, 198, 166))
        # Warm glowing golden viewport slots
        for vx in (-0.24, 0.0, 0.24):
            d.rectangle([hx + vx * hw_d - 8, hab_y - 26, hx + vx * hw_d + 8, hab_y - 14], fill=(252, 198, 72))
    # Connecting low berm tunnels
    d.rectangle([ix0 + iw * 0.36, hab_y - 4, ix0 + iw * 0.66, hab_y + 10], fill=(186, 118, 74))

    # Foreground dark terracotta crater rim & retro-chevron roadway stripe
    d.polygon([
        (ix0, iy0 + ih * 0.65), (ix0 + iw * 0.22, iy0 + ih * 0.61),
        (ix0 + iw * 0.45, iy0 + ih * 0.68), (ix0 + iw * 0.78, iy0 + ih * 0.62),
        (ix1, iy0 + ih * 0.66), (ix1, iy1), (ix0, iy1),
    ], fill=(78, 30, 22))

    # Sweeping retro parabolic contrail arc + stylized space-age rocket ascending!
    trail_pts = []
    for i in range(40):
        t = i / 39.0
        tx = ix0 + iw * (0.14 + 0.60 * t)
        ty = iy0 + ih * (0.64 - 0.34 * t - 0.11 * math.sin(t * math.pi))
        trail_pts.append((tx, ty))
    for i in range(len(trail_pts) - 1):
        w_line = int(3 + (i / len(trail_pts)) * 10)
        d.line([trail_pts[i], trail_pts[i + 1]], fill=(244, 226, 186), width=w_line)

    # Stylized mid-century retro rocket at tip of arc (x=0.74, y=0.30)
    rx, ry = trail_pts[-1]
    ang = math.radians(-26)
    def rpt(lx, ly):
        return (rx + lx * math.cos(ang) - ly * math.sin(ang), ry + lx * math.sin(ang) + ly * math.cos(ang))
    # Rocket fins (red-orange)
    d.polygon([rpt(-38, -8), rpt(-56, -30), rpt(-12, -10)], fill=(214, 68, 38))
    d.polygon([rpt(-38, 8), rpt(-56, 30), rpt(-12, 10)], fill=(214, 68, 38))
    # Fuselage (cream)
    d.polygon([rpt(54, 0), rpt(18, -14), rpt(-34, -12), rpt(-42, 0), rpt(-34, 12), rpt(18, 14)], fill=(245, 236, 214))
    # Nose cone & stripe (teal & red)
    d.polygon([rpt(54, 0), rpt(24, -12), rpt(24, 12)], fill=(214, 68, 38))
    d.ellipse([rx - 6, ry - 6, rx + 6, ry + 6], fill=(22, 86, 102))

    # Bottom bold retro typography banner panel
    ban_y0 = iy0 + int(ih * 0.69)
    d.rectangle([ix0, ban_y0, ix1, iy1], fill=(22, 62, 74))
    # Retro double ochre/cream pin-stripes
    d.rectangle([ix0, ban_y0, ix1, ban_y0 + 10], fill=(228, 134, 52))
    d.rectangle([ix0, ban_y0 + 16, ix1, ban_y0 + 21], fill=(240, 224, 188))
    d.rectangle([ix0 + 22, ban_y0 + 206, ix1 - 22, ban_y0 + 212], fill=(228, 134, 52))

    f_visit = _font(["ARIALNB.TTF", "bahnschrift.ttf", "arialbd.ttf"], 54)
    f_arcadia = _font(["impact.ttf", "ARIALNB.TTF", "arialbd.ttf"], 114)
    f_sub = _font(["bahnschrift.ttf", "ARIALNB.TTF", "arialbd.ttf"], 46)
    f_micro = _font(["consolab.ttf", "arialbd.ttf"], 24)

    _draw_centered(d, (ix0 + iw * 0.5, iy0 + 68), "V I S I T", f_visit, (242, 228, 196))
    _draw_centered(d, (ix0 + iw * 0.5, ban_y0 + 82), "ARCADIA", f_arcadia, (244, 226, 186))
    _draw_centered(d, (ix0 + iw * 0.5, ban_y0 + 162), "PLANITIA", f_visit, (236, 148, 64))
    _draw_centered(d, (ix0 + iw * 0.5, ban_y0 + 256), "LOW GRAVITY · NO TRAFFIC", f_sub, (244, 232, 204))
    _draw_centered(d, (ix0 + iw * 0.5, ban_y0 + 308), "47°N 188°E  ·  0.38g  ·  MERIDIAN TRANSIT", f_micro, (154, 198, 202))

    # Crisp inner poster rule line
    d.rectangle([ix0, iy0, ix1, iy1], outline=(40, 28, 22), width=4)

    # === REGION B: RIGHT POSTER (1056..2032, 16..1228) ===
    # "ORBITAL MECHANICS & xEMU FIELD PINOUT" + tiny Canadian maple-leaf sticker on top-right corner!
    bx0, by0, bx1, by1 = 1056, 16, 2032, 1228
    bw, bh = bx1 - bx0, by1 - by0
    # Crisp Tyvek white margin + rich Prussian aerospace blueprint body
    d.rectangle([bx0, by0, bx1, by1], fill=(234, 232, 224))
    bm = 28
    px0, py0, px1, py1 = bx0 + bm, by0 + bm, bx1 - bm, by1 - bm
    pw, ph = px1 - px0, py1 - py0
    d.rectangle([px0, py0, px1, py1], fill=(18, 42, 68))

    # Fine blueprint engineering grid
    step = 40
    for gx in range(px0, px1, step):
        d.line([(gx, py0), (gx, py1)], fill=(28, 62, 96), width=1)
    for gy in range(py0, py1, step):
        d.line([(px0, gy), (px1, gy)], fill=(28, 62, 96), width=1)
    for gx in range(px0, px1, step * 4):
        d.line([(gx, py0), (gx, py1)], fill=(38, 82, 122), width=2)
    for gy in range(py0, py1, step * 4):
        d.line([(px0, gy), (px1, gy)], fill=(38, 82, 122), width=2)

    # Blueprint double technical border
    d.rectangle([px0 + 12, py0 + 12, px1 - 12, py1 - 12], outline=(212, 232, 246), width=3)
    d.rectangle([px0 + 20, py0 + 20, px1 - 20, py1 - 20], outline=(112, 166, 204), width=1)

    # Header block
    f_bp_h1 = _font(["bahnschrift.ttf", "ARIALNB.TTF"], 46)
    f_bp_h2 = _font(["consolab.ttf", "arialbd.ttf"], 26)
    f_bp_sm = _font(["consolab.ttf", "consola.ttf"], 20)
    f_bp_xs = _font(["consolab.ttf", "consola.ttf"], 17)

    d.rectangle([px0 + 20, py0 + 20, px1 - 20, py0 + 148], fill=(14, 32, 54), outline=(206, 228, 244), width=2)
    d.text((px0 + 42, py0 + 34), "ORBITAL MECHANICS &", font=f_bp_h1, fill=(238, 246, 252))
    d.text((px0 + 42, py0 + 86), "xEMU FIELD PINOUT", font=f_bp_h1, fill=(246, 184, 72))
    d.text((px0 + 530, py0 + 104), "DOC-WR04 // REV 2.4", font=f_bp_sm, fill=(138, 202, 236))

    # --- TOP HALF DIAGRAM: Hohmann Transfer Orbit ---
    ocx, ocy = px0 + pw * 0.34, py0 + 372
    # Sun at focus
    d.ellipse([ocx - 15, ocy - 15, ocx + 15, ocy + 15], fill=(248, 198, 72))
    # Earth orbit (r = 92) & Mars orbit (r = 156)
    d.ellipse([ocx - 92, ocy - 92, ocx + 92, ocy + 92], outline=(104, 198, 240), width=3)
    d.ellipse([ocx - 156, ocy - 156, ocx + 156, ocy + 156], outline=(232, 118, 74), width=3)
    # Hohmann transfer ellipse (perihelion left at -92, aphelion right at +156 -> center = +32, a = 124, b = 120)
    tcx = ocx + 32
    ta, tb = 124, 120
    for seg in range(0, 36, 2):
        a0 = math.radians(180 + seg * 5)
        a1 = math.radians(180 + (seg + 1.2) * 5)
        p0 = (tcx + ta * math.cos(a0), ocy + tb * math.sin(a0))
        p1 = (tcx + ta * math.cos(a1), ocy + tb * math.sin(a1))
        d.line([p0, p1], fill=(248, 214, 108), width=4)
    # Earth & Mars markers
    d.ellipse([ocx - 102, ocy - 10, ocx - 82, ocy + 10], fill=(86, 184, 246), outline=(255, 255, 255), width=2)
    d.ellipse([ocx + 146, ocy - 10, ocx + 166, ocy + 10], fill=(236, 98, 62), outline=(255, 255, 255), width=2)
    # Formula callout box on right (clean gap from Mars orbit!)
    d.rectangle([px0 + 575, py0 + 185, px1 - 32, py0 + 530], fill=(14, 34, 56), outline=(120, 178, 216), width=2)
    eq_lines = [
        ("HOHMANN TRANSFER", (246, 184, 72)),
        ("v² = μ(2/r - 1/a)", (234, 246, 255)),
        ("a = (r₁ + r₂)/2", (200, 226, 244)),
        ("T_tr = 258.9 d", (148, 224, 242)),
        ("Δv₁ = 2.94 km/s", (234, 246, 255)),
        ("Δv₂ = 2.65 km/s", (234, 246, 255)),
        ("SYNODIC = 780 d", (246, 184, 72)),
        ("MARS g = 3.71 m/s²", (166, 212, 232)),
        ("ARCADIA: 47°N 188°E", (166, 212, 232)),
    ]
    for idx, (txt, col) in enumerate(eq_lines):
        d.text((px0 + 592, py0 + 202 + idx * 35), txt, font=f_bp_sm if idx == 0 else f_bp_xs, fill=col)

    d.text((ocx - 160, ocy + 112), "EARTH 1.00 AU", font=f_bp_xs, fill=(132, 214, 250))
    d.text((ocx + 56, ocy + 166), "MARS 1.52 AU", font=f_bp_xs, fill=(244, 148, 108))
    d.text((ocx - 42, ocy - 180), "TRANSFER ARC", font=f_bp_xs, fill=(248, 214, 108))

    # Divider line
    d.line([(px0 + 28, py0 + 575), (px1 - 28, py0 + 575)], fill=(148, 200, 232), width=2)

    # --- BOTTOM HALF: xEMU 19-PIN UMBILICAL CONNECTOR PINOUT + SPEC TABLE ---
    d.text((px0 + 42, py0 + 592), "xEMU PLSS // SCU 19-PIN FIELD UMBILICAL PINOUT", font=f_bp_h2, fill=(246, 184, 72))
    ccx, ccy = px0 + 242, py0 + 855
    # Outer bayonet housing ring + keyway notch
    d.ellipse([ccx - 168, ccy - 168, ccx + 168, ccy + 168], outline=(218, 236, 248), width=4)
    d.ellipse([ccx - 146, ccy - 146, ccx + 146, ccy + 146], fill=(12, 28, 48), outline=(124, 182, 218), width=3)
    d.rectangle([ccx - 18, ccy - 174, ccx + 18, ccy - 142], fill=(246, 184, 72))
    # 19 circular pins: 1 center + 6 inner ring + 12 outer ring
    pin_cols = [
        (242, 92, 68), (242, 92, 68), (246, 188, 66), (246, 188, 66),
        (82, 214, 142), (82, 214, 142), (96, 194, 246),
    ]
    pins = [(ccx, ccy, 1, (246, 188, 66))]
    for i in range(6):
        a = math.radians(i * 60 - 90)
        pins.append((ccx + 56 * math.cos(a), ccy + 56 * math.sin(a), i + 2, pin_cols[i % len(pin_cols)]))
    for i in range(12):
        a = math.radians(i * 30 - 90)
        pins.append((ccx + 108 * math.cos(a), ccy + 108 * math.sin(a), i + 8, pin_cols[(i + 2) % len(pin_cols)]))
    for pxx, pyy, num, col in pins:
        d.ellipse([pxx - 14, pyy - 14, pxx + 14, pyy + 14], fill=col, outline=(240, 248, 255), width=2)
        _draw_centered(d, (pxx, pyy), str(num), f_bp_xs, (14, 24, 36))

    # Pinout table on bottom-right
    tx0, ty0 = px0 + 448, py0 + 654
    d.rectangle([tx0, ty0, px1 - 36, py1 - 42], fill=(14, 34, 56), outline=(146, 198, 232), width=2)
    rows = [
        ("PIN", "SIGNAL / BUS", "SPEC", (246, 184, 72)),
        ("01-02", "+28V DC MAIN", "18.0 A MAX", (242, 128, 108)),
        ("03-04", "28V RTN / GND", "CHASSIS", (220, 236, 248)),
        ("05-06", "CAN-FD HI/LO", "5 Mbps ISO", (118, 228, 166)),
        ("07-09", "O2 / CO2 SENS", "4-20 mA", (118, 206, 248)),
        ("10-12", "LCG PUMP PWM", "24 kHz", (246, 202, 106)),
        ("13-15", "UHF / AUDIO", "FULL DUP", (196, 224, 244)),
        ("16-18", "WRIST LOCK SW", "HALL 3.3V", (118, 228, 166)),
        ("19", "SHIELD DRAIN", "360° BOND", (174, 200, 220)),
        ("----", "WR-04 BEARING", "14.5 N·m", (246, 184, 72)),
        ("----", "SUIT ΔP NOM", "29.6 kPa", (246, 184, 72)),
    ]
    for ri, (c1, c2, c3, col) in enumerate(rows):
        ry_row = ty0 + 18 + ri * 39
        if ri == 1:
            d.line([(tx0 + 8, ry_row - 6), (px1 - 44, ry_row - 6)], fill=(120, 176, 212), width=2)
        d.text((tx0 + 16, ry_row), c1, font=f_bp_xs, fill=col)
        d.text((tx0 + 96, ry_row), c2, font=f_bp_xs, fill=(230, 242, 250) if ri > 0 else col)
        d.text((tx0 + 292, ry_row), c3, font=f_bp_xs, fill=col)

    # --- TINY CRISP RED CANADIAN MAPLE-LEAF STICKER ON TOP-RIGHT CORNER! ---
    st_cx, st_cy = px1 - 86, py0 + 84
    st_ang = math.radians(-7.0)
    cs, sn = math.cos(st_ang), math.sin(st_ang)
    shw, shh = 62, 54
    corners = [(-shw, -shh), (shw, -shh), (shw, shh), (-shw, shh)]
    poly = [(st_cx + x * cs - y * sn, st_cy + x * sn + y * cs) for x, y in corners]
    # Soft drop shadow under vinyl sticker
    poly_sh = [(x + 4, y + 5) for x, y in poly]
    d.polygon(poly_sh, fill=(8, 18, 30))
    d.polygon(poly, fill=(248, 246, 242), outline=(206, 202, 194))
    # Subtle red side bars (Canadian flag motif!)
    for sx0, sx1 in [(-shw + 5, -shw + 22), (shw - 22, shw - 5)]:
        bar_c = [(sx0, -shh + 5), (sx1, -shh + 5), (sx1, shh - 5), (sx0, shh - 5)]
        d.polygon([(st_cx + x * cs - y * sn, st_cy + x * sn + y * cs) for x, y in bar_c], fill=(214, 34, 34))
    _draw_maple_leaf(d, st_cx, st_cy - 2, 31.0, (214, 34, 34), angle_deg=-7.0)

    # === REGION C: ESD GREEN SOLDERING/BREADBOARD MAT (16..1016, 1264..1984) ===
    cx0, cy0, cx1, cy1 = 16, 1264, 1016, 1984
    cw, ch = cx1 - cx0, cy1 - cy0
    # Authentic matte emerald/teal ESD silicone mat color
    d.rectangle([cx0, cy0, cx1, cy1], fill=(38, 104, 82))
    d.rectangle([cx0 + 10, cy0 + 10, cx1 - 10, cy1 - 10], outline=(82, 152, 124), width=4)
    # Recessed screw organizer cells along top edge
    for ci in range(7):
        rx0 = cx0 + 28 + ci * 134
        d.rounded_rectangle([rx0, cy0 + 24, rx0 + 116, cy0 + 102], radius=12, fill=(30, 86, 68), outline=(74, 142, 116), width=3)
    # Technical millimeter grid in main work zone
    for gx in range(cx0 + 40, cx1 - 30, 40):
        d.line([(gx, cy0 + 124), (gx, cy1 - 78)], fill=(52, 124, 98), width=2)
    for gy in range(cy0 + 124, cy1 - 70, 40):
        d.line([(cx0 + 30, gy), (cx1 - 30, gy)], fill=(52, 124, 98), width=2)
    # Front centimeter ruler ticks (0..24 cm)
    d.line([(cx0 + 34, cy1 - 66), (cx1 - 34, cy1 - 66)], fill=(198, 232, 214), width=3)
    f_esd = _font(["consolab.ttf", "arialbd.ttf"], 34)
    f_esd_sm = _font(["consolab.ttf", "consola.ttf"], 22)
    for cm in range(25):
        tx = cx0 + 40 + cm * 38
        tick_h = 24 if cm % 5 == 0 else 13
        d.line([(tx, cy1 - 66), (tx, cy1 - 66 + tick_h)], fill=(208, 238, 222), width=2)
        if cm % 5 == 0:
            d.text((tx - 8, cy1 - 38), str(cm), font=f_esd_sm, fill=(208, 238, 222))
    # Crisp white silkscreen: "4-HEAD DOSER FW v2.1"
    d.text((cx0 + 42, cy1 - 148), "4-HEAD DOSER FW v2.1", font=f_esd, fill=(230, 246, 236))
    d.text((cx0 + 44, cy1 - 106), "ARCADIA HYDRO // ESD SAFE 10^6 OHM", font=f_esd_sm, fill=(162, 214, 192))
    # Roughness for ESD silicone mat (matte ~0.82 -> 210)
    dr.rectangle([cx0 // 2, cy0 // 2, cx1 // 2, cy1 // 2], fill=210)

    # === REGION D: SOLDERLESS BREADBOARD TOP (1040..1760, 1264..1548) ===
    dx0, dy0, dx1, dy1 = 1040, 1264, 1760, 1548
    d.rectangle([dx0, dy0, dx1, dy1], fill=(236, 234, 226))
    # Top & bottom red/blue power bus lines
    d.line([(dx0 + 22, dy0 + 18), (dx1 - 22, dy0 + 18)], fill=(214, 48, 44), width=5)
    d.line([(dx0 + 22, dy0 + 54), (dx1 - 22, dy0 + 54)], fill=(42, 98, 204), width=5)
    d.line([(dx0 + 22, dy1 - 54), (dx1 - 22, dy1 - 54)], fill=(214, 48, 44), width=5)
    d.line([(dx0 + 22, dy1 - 18), (dx1 - 22, dy1 - 18)], fill=(42, 98, 204), width=5)
    # Center DIP trough groove
    d.rectangle([dx0 + 8, dy0 + 132, dx1 - 8, dy0 + 152], fill=(204, 202, 194))
    # Tie-point grid holes (30 columns x 5+5 main rows + power rails)
    for col in range(30):
        hx = dx0 + 30 + col * 22.8
        # Power rails
        for ry_h in (dy0 + 30, dy0 + 44, dy1 - 44, dy1 - 30):
            if col % 6 != 5:
                d.rectangle([hx - 4, ry_h - 4, hx + 4, ry_h + 4], fill=(38, 40, 44))
        # Main terminal strips
        for r_idx in range(5):
            for base_y in (dy0 + 72, dy0 + 162):
                hy = base_y + r_idx * 12
                d.rectangle([hx - 4, hy - 4, hx + 4, hy + 4], fill=(34, 36, 40))
    dr.rectangle([dx0 // 2, dy0 // 2, dx1 // 2, dy1 // 2], fill=135)

    # === REGION E: SMD ORGANIZER INTERIOR COMPARTMENTS (1040..1760, 1572..2032) ===
    ex0, ey0, ex1, ey1 = 1040, 1572, 1760, 2032
    d.rectangle([ex0, ey0, ex1, ey1], fill=(42, 46, 52))
    ew, eh = ex1 - ex0, ey1 - ey0
    cols_n, rows_n = 4, 3
    cw_cell = ew / cols_n
    ch_cell = eh / rows_n
    cell_specs = [
        ("10kΩ SMD", (212, 168, 92), "res"),
        ("100nF MLCC", (184, 126, 72), "cap"),
        ("M3 Ti HEX", (188, 196, 206), "screw"),
        ("BRASS STDF", (218, 174, 72), "brass"),
        ("JST-XH 4P", (234, 232, 224), "jst"),
        ("LED GRN/AMB", (72, 198, 96), "led"),
        ("FUSE 5A", (214, 186, 134), "fuse"),
        ("HEATSHRINK", (206, 62, 48), "tube"),
        ("DUPONT PIN", (222, 184, 68), "pin"),
        ("O-RING VIT", (32, 34, 38), "oring"),
        ("TACT SW", (64, 148, 212), "sw"),
        ("CAN XCVR", (48, 52, 58), "ic"),
    ]
    f_smd = _font(["consolab.ttf", "arialbd.ttf"], 18)
    for idx, (lbl, col_part, kind) in enumerate(cell_specs):
        cc = idx % cols_n
        rr = idx // cols_n
        x0c = int(ex0 + cc * cw_cell + 8)
        y0c = int(ey0 + rr * ch_cell + 8)
        x1c = int(ex0 + (cc + 1) * cw_cell - 8)
        y1c = int(ey0 + (rr + 1) * ch_cell - 8)
        d.rectangle([x0c, y0c, x1c, y1c], fill=(82, 88, 98), outline=(34, 38, 44), width=3)
        # Bright crisp white paper compartment label strip along top
        d.rectangle([x0c + 8, y0c + 6, x1c - 8, y0c + 34], fill=(246, 244, 236))
        d.text((x0c + 14, y0c + 9), lbl, font=f_smd, fill=(22, 24, 28))
        # Scatter crisp miniature electronic parts inside compartment
        for pi in range(18):
            px = x0c + 18 + int(rng.uniform(0, max(10, (x1c - x0c) - 36)))
            py = y0c + 44 + int(rng.uniform(0, max(10, (y1c - y0c) - 58)))
            if kind in ("screw", "brass", "fuse", "tube"):
                d.rectangle([px - 10, py - 4, px + 10, py + 4], fill=col_part, outline=(24, 24, 24))
            elif kind == "oring":
                d.ellipse([px - 9, py - 9, px + 9, py + 9], outline=(20, 22, 26), width=4)
            elif kind == "led":
                c_l = (66, 212, 92) if pi % 2 == 0 else (242, 168, 42)
                d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=c_l, outline=(230, 230, 230))
            else:
                d.rectangle([px - 7, py - 5, px + 7, py + 5], fill=col_part, outline=(28, 30, 34))

    # === REGION F: UTILITY SWATCHES (1784..2032, 1264..2032) ===
    # F1: Dark Emerald PCB with copper traces & gold pads (1784..2032, 1264..1520)
    fx0, fy0, fx1, fy1 = 1784, 1264, 2032, 1520
    d.rectangle([fx0, fy0, fx1, fy1], fill=(18, 72, 46))
    for i in range(10):
        yy = fy0 + 20 + i * 22
        d.line([(fx0 + 16, yy), (fx1 - 16, yy)], fill=(34, 114, 72), width=3)
        d.ellipse([fx0 + 20, yy - 6, fx0 + 32, yy + 6], fill=(222, 186, 86))
        d.ellipse([fx1 - 32, yy - 6, fx1 - 20, yy + 6], fill=(222, 186, 86))
    # F2: Retro Cassette Tape Label "OLLIE'S ARCADIA MIX // 90" (1784..2032, 1540..1760)
    tx0, ty0, tx1, ty1 = 1784, 1540, 2032, 1760
    d.rectangle([tx0, ty0, tx1, ty1], fill=(238, 230, 210))
    d.rectangle([tx0, ty0 + 132, tx1, ty0 + 158], fill=(218, 92, 38))
    d.rectangle([tx0, ty0 + 158, tx1, ty0 + 180], fill=(234, 158, 48))
    d.rectangle([tx0, ty0 + 180, tx1, ty0 + 202], fill=(32, 108, 118))
    f_cas = _font(["consolab.ttf", "arialbd.ttf"], 21)
    _draw_centered(d, ((tx0 + tx1) / 2, ty0 + 36), "OLLIE'S ARCADIA MIX", f_cas, (28, 28, 32))
    _draw_centered(d, ((tx0 + tx1) / 2, ty0 + 70), "SIDE A // 90 MIN CrO2", _font(["consola.ttf", "arial.ttf"], 17), (78, 72, 66))
    # F3: Kapton amber tape + Charcoal gaffer tape (1784..2032, 1780..2032)
    d.rectangle([1784, 1780, 2032, 1900], fill=(196, 134, 42))  # Kapton tape
    d.rectangle([1784, 1904, 2032, 2032], fill=(48, 50, 54))    # Matte gaffer tape
    dr.rectangle([1784 // 2, 1780 // 2, 2032 // 2, 1900 // 2], fill=95)   # Glossy Kapton
    dr.rectangle([1784 // 2, 1904 // 2, 2032 // 2, 2032 // 2], fill=228)  # Matte gaffer

    # Subtle Tyvek paper fiber texture across posters + bump noise
    arr = np.array(img, dtype=np.float32)
    grain = rng.normal(0.0, 2.2, size=(H, W, 1)).astype(np.float32)
    arr = np.clip(arr + grain, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(out_dir / "ollie_atlas_matte.png", optimize=True)

    # Subtle paper & mat micro-bump
    barr = np.array(bump_img, dtype=np.float32)
    barr += rng.normal(0.0, 4.0, size=(1024, 1024)).astype(np.float32)
    Image.fromarray(np.clip(barr, 0, 255).astype(np.uint8)).save(out_dir / "ollie_atlas_matte_bump.png", optimize=True)
    rough_img.save(out_dir / "ollie_atlas_matte_rough.png", optimize=True)

    # --------------------------------------------------------------------------
    # 2. MACHINED METAL ATLAS (2048x1024) + ROUGHNESS (1024x512) + BUMP (1024x512)
    # --------------------------------------------------------------------------
    MW, MH = 2048, 1024
    mimg = Image.new("RGB", (MW, MH), (140, 146, 154))
    md = ImageDraw.Draw(mimg)
    mrough = Image.new("L", (1024, 512), 86)  # ~0.34 metallic roughness
    mdr = ImageDraw.Draw(mrough)
    mbump = Image.new("L", (1024, 512), 128)
    mdb = ImageDraw.Draw(mbump)

    # Region M1: North-Wall Perforated Dark Anodized Pegboard (16..1008, 16..636)
    px0, py0, px1, py1 = 16, 16, 1008, 636
    md.rectangle([px0, py0, px1, py1], fill=(42, 46, 52))
    mdr.rectangle([px0 // 2, py0 // 2, px1 // 2, py1 // 2], fill=118)
    md.rectangle([px0 + 14, py0 + 14, px1 - 14, py1 - 14], outline=(82, 88, 98), width=3)
    # Header stencil (clear of top-left mounting standoff!)
    f_peg = _font(["bahnschrift.ttf", "ARIALNB.TTF"], 29)
    f_peg_sm = _font(["consolab.ttf", "arialbd.ttf"], 18)
    md.text((px0 + 68, py0 + 24), "EVA FIELD BENCH // xEMU · OLLIE", font=f_peg, fill=(198, 206, 214))
    md.text((px1 - 268, py0 + 30), "TORQUE SPEC: ISO-M3", font=f_peg_sm, fill=(214, 152, 58))
    md.line([(px0 + 28, py0 + 66), (px1 - 28, py0 + 66)], fill=(122, 130, 140), width=2)
    # Perforated pegboard holes (22 x 10 grid — leaves clean bottom label strip!)
    for gy in range(10):
        for gx in range(22):
            hx = px0 + 46 + gx * 43
            hy = py0 + 96 + gy * 46
            md.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=(12, 14, 18), outline=(72, 78, 86), width=2)
            mdb.ellipse([(hx - 9) // 2, (hy - 9) // 2, (hx + 9) // 2, (hy + 9) // 2], fill=42)
    # Clean bottom anodized label bar
    md.rectangle([px0 + 22, py1 - 62, px1 - 22, py1 - 22], fill=(30, 34, 40), outline=(78, 86, 96), width=2)
    md.text((px0 + 58, py1 - 52), "HEX 1.5 - 4.0 mm", font=f_peg_sm, fill=(186, 196, 208))
    md.text((px0 + 322, py1 - 52), "PUMP ROTOR", font=f_peg_sm, fill=(228, 166, 62))
    md.text((px0 + 536, py1 - 52), "ESD STRAP", font=f_peg_sm, fill=(132, 190, 232))
    md.text((px0 + 755, py1 - 52), "PATCH HARNESS", font=f_peg_sm, fill=(186, 196, 208))

    # Region M2: 8 TB NVMe Media Server Front Faceplate (16..624, 660..1008)
    nx0, ny0, nx1, ny1 = 16, 660, 624, 1008
    md.rectangle([nx0, ny0, nx1, ny1], fill=(182, 188, 196))
    mdr.rectangle([nx0 // 2, ny0 // 2, nx1 // 2, ny1 // 2], fill=78)
    # Dark anodized nameplate header bar across top
    md.rectangle([nx0 + 22, ny0 + 18, nx1 - 22, ny0 + 114], fill=(28, 32, 38), outline=(120, 128, 138), width=2)
    f_nas1 = _font(["bahnschrift.ttf", "ARIALNB.TTF"], 36)
    f_nas2 = _font(["consolab.ttf", "arialbd.ttf"], 21)
    md.text((nx0 + 38, ny0 + 28), "ARCADIA-NAS // 8 TB", font=f_nas1, fill=(236, 240, 244))
    md.text((nx0 + 40, ny0 + 74), "MOVIES & TUNES · 4x NVMe RAID-Z1", font=f_nas2, fill=(238, 164, 54))
    # 4 bay micro-labels + machined cooling slot lines below
    for bi in range(4):
        bx = nx0 + 44 + bi * 138
        md.text((bx, ny0 + 134), f"NVMe 0{bi + 1}", font=f_nas2, fill=(38, 42, 48))
        md.rectangle([bx - 8, ny0 + 168, bx + 108, ny1 - 28], fill=(152, 158, 166), outline=(88, 94, 102), width=2)
        for sl in range(7):
            sy = ny0 + 184 + sl * 18
            md.line([(bx + 4, sy), (bx + 96, sy)], fill=(44, 48, 54), width=5)

    # Region M3: Retro Speaker Perforated Grille & Brushed Silver Face (644..1008, 660..1008)
    gx0, gy0, gx1, gy1 = 644, 660, 1008, 1008
    md.rectangle([gx0, gy0, gx1, gy1], fill=(54, 58, 64))
    mdr.rectangle([gx0 // 2, gy0 // 2, gx1 // 2, gy1 // 2], fill=104)
    for gy in range(gy0 + 8, gy1 - 8, 12):
        for gx in range(gx0 + 8, gx1 - 8, 12):
            off = 6 if ((gy - gy0) // 12) % 2 else 0
            md.ellipse([gx + off - 3, gy - 3, gx + off + 3, gy + 3], fill=(18, 20, 24))
            mdb.ellipse([(gx + off - 3) // 2, (gy - 3) // 2, (gx + off + 3) // 2, (gy + 3) // 2], fill=48)

    # Right Half (1040..2032, 16..1008): Crisp Brushed Metal Swatch Tiles
    # Swatch grid: 2 columns x 3 rows
    swatches = [
        (1040, 16,  1520, 336, (148, 152, 156), 118, "titanium"),    # Satin Bead-Blasted Aerospace Titanium (xEMU wrist ring)
        (1544, 16,  2032, 336, (176, 182, 190), 82, "aluminum"),    # Brushed Silver Aluminum (NAS / Speaker / Tweezers)
        (1040, 356, 1520, 676, (44, 48, 56),   106, "gunmetal"),    # Bead-blasted Dark Gunmetal (75% Keyboard / Stand)
        (1544, 356, 2032, 676, (206, 164, 76),  72, "brass"),       # Machined Satin Brass (Knob / Weight / Plaque)
        (1040, 696, 1520, 1008, (186, 36, 32),  84, "anod_red"),    # Anodized Signal Red (xEMU safety tab / driver)
        (1544, 696, 2032, 1008, (42, 104, 162), 84, "anod_blue"),   # Anodized Cobalt Blue (driver collar / accents)
    ]
    for sx0, sy0, sx1, sy1, col, rval, name in swatches:
        md.rectangle([sx0, sy0, sx1, sy1], fill=col)
        mdr.rectangle([sx0 // 2, sy0 // 2, sx1 // 2, sy1 // 2], fill=rval)
        if name == "brass":
            # Tiny plaque text near bottom of brass swatch (for xEMU trophy stand)
            f_pl = _font(["consolab.ttf", "arialbd.ttf"], 28)
            _draw_centered(md, ((sx0 + sx1) / 2, sy1 - 54), "xEMU-WR04 // FLIGHT SPARE", f_pl, (42, 32, 16))

    # Add directional horizontal brushed-metal micro-streaks across metal atlas
    marr = np.array(mimg, dtype=np.float32)
    streaks = rng.normal(0.0, 4.2, size=(MH, 1, 1)).astype(np.float32)
    fine = rng.normal(0.0, 2.0, size=(MH, MW, 1)).astype(np.float32)
    marr = np.clip(marr + streaks + fine, 0, 255).astype(np.uint8)
    Image.fromarray(marr).save(out_dir / "ollie_metal_atlas.png", optimize=True)
    mrough.save(out_dir / "ollie_metal_rough.png", optimize=True)

    mbarr = np.array(mbump, dtype=np.float32)
    mbarr += rng.normal(0.0, 6.0, size=(512, 1)).astype(np.float32)
    Image.fromarray(np.clip(mbarr, 0, 255).astype(np.uint8)).save(out_dir / "ollie_metal_bump.png", optimize=True)

    # --------------------------------------------------------------------------
    # 3. POLYMER & KEYCAP HARDWARE ATLAS (1024x1024) + ROUGHNESS (512x512)
    # --------------------------------------------------------------------------
    PW, PH = 1024, 1024
    pimg = Image.new("RGB", (PW, PH), (46, 48, 54))
    pd = ImageDraw.Draw(pimg)
    prough = Image.new("L", (512, 512), 140)
    pdr = ImageDraw.Draw(prough)

    # Top Half (16..1008, 16..464): 75% Keyboard Top Legend Atlas!
    # Mapped across keyboard grid: 16.0 units wide (x in [0, 16]), 6.0 rows tall (r in [0, 6])
    kx0, ky0, kx1, ky1 = 16, 16, 1008, 464
    kw, kh = kx1 - kx0, ky1 - ky0
    pd.rectangle([kx0, ky0, kx1, ky1], fill=(38, 40, 46))
    f_key = _font(["bahnschrift.ttf", "arialbd.ttf"], 22)
    f_key_sm = _font(["bahnschrift.ttf", "arialbd.ttf"], 16)

    # Color palette for authentic custom 75% PBT colorway
    COL_ALPHA = (58, 62, 70)      # Charcoal alphas
    COL_MOD = (40, 44, 50)        # Dark graphite modifiers
    COL_AMBER = (218, 126, 36)    # Retro-amber ESC, Enter & Spacebar accent!
    TXT_LIGHT = (232, 230, 222)
    TXT_DARK = (26, 22, 18)

    # Exact 75% exploded layout: list of (row_idx 0=top..5=bottom, x_u, w_u, label, color_kind)
    kb_rows = [
        # Row 0: F-row (ESC amber + F1..F12 + DEL; col 15 is rotary brass knob!)
        [(0.0, 1.0, "ESC", "amber"), (1.25, 1.0, "F1", "alpha"), (2.25, 1.0, "F2", "alpha"),
         (3.25, 1.0, "F3", "alpha"), (4.25, 1.0, "F4", "alpha"), (5.5, 1.0, "F5", "mod"),
         (6.5, 1.0, "F6", "mod"), (7.5, 1.0, "F7", "mod"), (8.5, 1.0, "F8", "mod"),
         (9.75, 1.0, "F9", "alpha"), (10.75, 1.0, "F10", "alpha"), (11.75, 1.0, "F11", "alpha"),
         (12.75, 1.0, "F12", "alpha"), (13.85, 1.0, "DEL", "mod")],
        # Row 1: Number row
        [(0.0, 1.0, "~", "mod"), (1.0, 1.0, "1", "alpha"), (2.0, 1.0, "2", "alpha"),
         (3.0, 1.0, "3", "alpha"), (4.0, 1.0, "4", "alpha"), (5.0, 1.0, "5", "alpha"),
         (6.0, 1.0, "6", "alpha"), (7.0, 1.0, "7", "alpha"), (8.0, 1.0, "8", "alpha"),
         (9.0, 1.0, "9", "alpha"), (10.0, 1.0, "0", "alpha"), (11.0, 1.0, "-", "alpha"),
         (12.0, 1.0, "=", "alpha"), (13.0, 2.0, "BKSP", "mod"), (15.0, 1.0, "HOME", "mod")],
        # Row 2: QWERTY
        [(0.0, 1.5, "TAB", "mod"), (1.5, 1.0, "Q", "alpha"), (2.5, 1.0, "W", "alpha"),
         (3.5, 1.0, "E", "alpha"), (4.5, 1.0, "R", "alpha"), (5.5, 1.0, "T", "alpha"),
         (6.5, 1.0, "Y", "alpha"), (7.5, 1.0, "U", "alpha"), (8.5, 1.0, "I", "alpha"),
         (9.5, 1.0, "O", "alpha"), (10.5, 1.0, "P", "alpha"), (11.5, 1.0, "[", "alpha"),
         (12.5, 1.0, "]", "alpha"), (13.5, 1.5, "\\", "mod"), (15.0, 1.0, "PGUP", "mod")],
        # Row 3: Home row (Retro-Amber ENTER!)
        [(0.0, 1.75, "CAPS", "mod"), (1.75, 1.0, "A", "alpha"), (2.75, 1.0, "S", "alpha"),
         (3.75, 1.0, "D", "alpha"), (4.75, 1.0, "F", "alpha"), (5.75, 1.0, "G", "alpha"),
         (6.75, 1.0, "H", "alpha"), (7.75, 1.0, "J", "alpha"), (8.75, 1.0, "K", "alpha"),
         (9.75, 1.0, "L", "alpha"), (10.75, 1.0, ";", "alpha"), (11.75, 1.0, "'", "alpha"),
         (12.75, 2.25, "ENTER", "amber"), (15.0, 1.0, "PGDN", "mod")],
        # Row 4: Shift row + Up arrow
        [(0.0, 2.25, "SHIFT", "mod"), (2.25, 1.0, "Z", "alpha"), (3.25, 1.0, "X", "alpha"),
         (4.25, 1.0, "C", "alpha"), (5.25, 1.0, "V", "alpha"), (6.25, 1.0, "B", "alpha"),
         (7.25, 1.0, "N", "alpha"), (8.25, 1.0, "M", "alpha"), (9.25, 1.0, ",", "alpha"),
         (10.25, 1.0, ".", "alpha"), (11.25, 1.0, "/", "alpha"), (12.25, 1.75, "SHIFT", "mod"),
         (14.0, 1.0, "^", "amber"), (15.0, 1.0, "END", "mod")],
        # Row 5: Bottom row + 6.25u Spacebar + Arrow cluster
        [(0.0, 1.25, "CTRL", "mod"), (1.25, 1.25, "OPT", "mod"), (2.5, 1.25, "ALT", "mod"),
         (3.75, 6.25, "ARCADIA // 75", "alpha"), (10.0, 1.0, "ALT", "mod"),
         (11.0, 1.0, "FN", "mod"), (12.0, 1.0, "CTRL", "mod"),
         (13.0, 1.0, "<", "amber"), (14.0, 1.0, "v", "amber"), (15.0, 1.0, ">", "amber")],
    ]
    for r_idx, row in enumerate(kb_rows):
        for xu, wu, lbl, kind in row:
            x0k = kx0 + (xu / 16.0) * kw
            x1k = kx0 + ((xu + wu) / 16.0) * kw
            y0k = ky0 + (r_idx / 6.0) * kh
            y1k = ky0 + ((r_idx + 1) / 6.0) * kh
            col = COL_AMBER if kind == "amber" else (COL_MOD if kind == "mod" else COL_ALPHA)
            txt_c = TXT_DARK if kind == "amber" else TXT_LIGHT
            pd.rectangle([x0k + 2, y0k + 2, x1k - 2, y1k - 2], fill=col, outline=(24, 26, 30), width=2)
            # Subtle inner dish highlight
            pd.rectangle([x0k + 6, y0k + 6, x1k - 6, y1k - 6], outline=(
                min(255, col[0] + 18), min(255, col[1] + 18), min(255, col[2] + 18)), width=1)
            f_use = f_key if len(lbl) <= 2 else f_key_sm
            _draw_centered(pd, ((x0k + x1k) / 2, (y0k + y1k) / 2), lbl, f_use, txt_c)

    # Bottom Half (16..1008, 496..1008): Polymer / Cable / Wood / Wire Swatches
    # 4 columns x 3 rows
    poly_swatches = [
        # Row 0 (y 496..656)
        (16,  496, 250, 656, (54, 58, 66),   155, "pbt_charcoal"),
        (266, 496, 500, 656, (36, 40, 46),   155, "pbt_dark"),
        (516, 496, 750, 656, (214, 122, 34), 140, "pbt_amber"),
        (766, 496, 1008, 656, (108, 68, 42), 148, "walnut"),        # Warm walnut speaker side cheeks
        # Row 1 (y 672..832)
        (16,  672, 250, 832, (204, 178, 128), 115, "peek_rotor"),   # PEEK tan peristaltic pump rotor
        (266, 672, 500, 832, (46, 50, 56),   132, "case_charcoal"), # SMD organizer dark charcoal PP shell
        (516, 672, 750, 832, (232, 132, 32), 108, "latch_amber"),   # SMD snap latches / amber jumper
        (766, 672, 1008, 832, (44, 108, 186), 135, "esd_blue"),     # ESD wrist strap & blue jumper/cable
        # Row 2 (y 848..1008) — Jumper wires & braided cable + black rubber/IC
        (16,  848, 170, 1008, (208, 46, 42),  122, "wire_red"),
        (182, 848, 336, 1008, (234, 186, 44), 122, "wire_yellow"),
        (348, 848, 502, 1008, (46, 168, 84),  122, "wire_green"),
        (514, 848, 668, 1008, (232, 230, 224), 122, "wire_white"),
        (680, 848, 834, 1008, (22, 24, 28),   178, "rubber_ic"),    # Matte black IC / Viton O-ring / feet
        (846, 848, 1008, 1008, (64, 58, 52),  162, "braid_cable"),  # Braided paracord aviator/Ethernet cable
    ]
    for sx0, sy0, sx1, sy1, col, rval, name in poly_swatches:
        pd.rectangle([sx0, sy0, sx1, sy1], fill=col)
        pdr.rectangle([sx0 // 2, sy0 // 2, sx1 // 2, sy1 // 2], fill=rval)
        if name == "walnut":
            # Procedural walnut wood grain stripes
            for gy in range(sy0, sy1, 4):
                wob = int(12 * math.sin(gy * 0.08))
                pd.line([(sx0, gy), (sx1, gy + wob)], fill=(86, 52, 32), width=2)
        elif name == "braid_cable":
            # Crisp diagonal braided paracord pattern strictly clipped to swatch bounds!
            bw_s, bh_s = sx1 - sx0, sy1 - sy0
            b_tile = Image.new("RGB", (bw_s, bh_s), col)
            bd = ImageDraw.Draw(b_tile)
            for k in range(-bh_s, bw_s + bh_s, 14):
                bd.line([(k, 0), (k + bh_s, bh_s)], fill=(198, 128, 46), width=3)
                bd.line([(k + bh_s, 0), (k, bh_s)], fill=(34, 36, 42), width=4)
            pimg.paste(b_tile, (sx0, sy0))

    pimg.save(out_dir / "ollie_polymer_atlas.png", optimize=True)
    prough.save(out_dir / "ollie_polymer_rough.png", optimize=True)

    # --------------------------------------------------------------------------
    # 4. EMISSIVE DISPLAYS & LED ATLAS (1024x512)
    # --------------------------------------------------------------------------
    EW, EH = 1024, 512
    eimg = Image.new("RGB", (EW, EH), (6, 8, 12))
    ed = ImageDraw.Draw(eimg)

    # Left: 0.96" Mini OLED Readout (16..496, 16..336) — high-contrast bold cyan telemetry on pure black
    ed.rectangle([16, 16, 496, 336], fill=(2, 5, 10), outline=(42, 178, 224), width=5)
    ed.rectangle([20, 20, 492, 88], fill=(12, 92, 128))
    f_ol1 = _font(["consolab.ttf", "arialbd.ttf"], 36)
    f_ol2 = _font(["consolab.ttf", "arialbd.ttf"], 34)
    f_ol3 = _font(["consolab.ttf", "arialbd.ttf"], 26)
    _draw_centered(ed, (256, 54), "DOSER FW v2.1", f_ol1, (226, 250, 255))
    ed.text((34, 104), "pH 6.02  EC 1.84", font=f_ol2, fill=(104, 236, 255))
    ed.text((34, 154), "P1:ON P2:OK P3:OK", font=f_ol3, fill=(62, 236, 142))
    ed.text((34, 192), "P4:CAL  PWM 64%", font=f_ol3, fill=(248, 192, 58))
    # Crisp PWM square-wave oscilloscope trace
    wpts = []
    for i in range(12):
        wx = 38 + i * 36
        hi = (i % 2 == 0)
        wy = 248 if hi else 308
        if wpts:
            wpts.append((wx, wpts[-1][1]))
        wpts.append((wx, wy))
    ed.line(wpts, fill=(84, 232, 255), width=6)

    # Right: Retro Cassette Bluetooth Speaker Warm-Amber Dial (528..1008, 16..260)
    ed.rectangle([528, 16, 1008, 260], fill=(38, 22, 8), outline=(232, 154, 48), width=4)
    # Warm amber backlight glow strip
    ed.rectangle([544, 34, 992, 242], fill=(92, 52, 14))
    ed.line([(562, 128), (974, 128)], fill=(252, 198, 92), width=4)
    f_rad = _font(["consolab.ttf", "arialbd.ttf"], 24)
    f_rad_sm = _font(["consolab.ttf", "arialbd.ttf"], 18)
    freqs = ["88", "92", "96", "100", "104", "108"]
    for i, fr in enumerate(freqs):
        fx = 574 + i * 76
        ed.line([(fx, 104), (fx, 148)], fill=(255, 224, 142), width=3)
        _draw_centered(ed, (fx, 80), fr, f_rad, (255, 216, 124))
    # Glowing red/orange tuning needle at ~98.5 MHz
    ed.line([(758, 42), (758, 228)], fill=(255, 76, 42), width=6)
    ed.text((562, 174), "FM / STEREO  ·  BT-LINK OK", font=f_rad, fill=(255, 206, 108))
    ed.text((562, 208), "ARCADIA LO-FI  ·  OLLIE", font=f_rad_sm, fill=(246, 168, 72))

    # Bottom Strip (16..1008, 360..496): Deep Saturated LED Swatches (stay vivid under ACES bloom!)
    ed.rectangle([16,  360, 248, 496], fill=(10, 224, 58))    # Saturated Emerald NAS Activity LED
    ed.rectangle([264, 360, 496, 496], fill=(248, 128, 10))   # Saturated Warm Amber NAS R/W LED
    ed.rectangle([512, 360, 744, 496], fill=(24, 182, 248))   # Saturated Cyan Power LED
    ed.rectangle([760, 360, 1008, 496], fill=(16, 20, 24))    # Dark Bezel / Off LED

    eimg.save(out_dir / "ollie_emissive_atlas.png", optimize=True)

    # --------------------------------------------------------------------------
    # 5. HEATHER-GRAY PULLOVER HOODIE KNIT TEXTILE (1024x1024 Albedo + Normal)
    # --------------------------------------------------------------------------
    TW, TH = 1024, 1024
    yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
    # Authentic interlocking cotton-fleece knit loops + heather melange speckles
    knit_u = np.sin(xx * (2.0 * math.pi / 7.5))
    knit_v = np.sin(yy * (2.0 * math.pi / 9.5) + 0.8 * knit_u)
    rib = 0.5 + 0.5 * (knit_u * knit_v)
    melange = rng.normal(0.0, 1.0, size=(TH, TW)).astype(np.float32)
    # Coarse heather blotches (multi-scale)
    coarse = Image.fromarray(np.clip(128 + rng.normal(0, 40, (128, 128)), 0, 255).astype(np.uint8)).resize((TW, TH), Image.BILINEAR)
    coarse_f = (np.array(coarse, dtype=np.float32) - 128.0) / 128.0

    # Base heather gray RGB ~ (136, 139, 143) with warm/cool fiber flecks
    base_v = 136.0 + coarse_f * 20.0 + (rib - 0.5) * 16.0 + melange * 9.0
    hr = np.clip(base_v - 1.5, 45, 225)
    hg = np.clip(base_v + 0.5, 45, 225)
    hb = np.clip(base_v + 3.5, 45, 230)
    h_arr = np.stack([hr, hg, hb], axis=-1).astype(np.uint8)
    h_img = Image.fromarray(h_arr)
    hd = ImageDraw.Draw(h_img)
    # Subtle ribbed cuffs/hem strip along bottom 12% of UV space
    for rx in range(0, TW, 10):
        hd.line([(rx, int(TH * 0.88)), (rx, TH)], fill=(96, 99, 104), width=3)
    # Subtle tiny red/white woven Canadian flag hem tag near corner (px 820..920, py 810..864)
    hd.rectangle([820, 810, 920, 864], fill=(238, 236, 232), outline=(88, 90, 94), width=2)
    hd.rectangle([822, 812, 846, 862], fill=(196, 36, 36))
    hd.rectangle([894, 812, 918, 862], fill=(196, 36, 36))
    _draw_maple_leaf(hd, 870, 837, 18.0, (196, 36, 36), 0.0)
    h_img.save(out_dir / "ollie_hoodie_albedo.png", optimize=True)

    # Tangent-space normal map from knit height field
    h_field = rib * 0.65 + coarse_f * 0.25 + melange * 0.12
    gx_n = np.roll(h_field, -1, axis=1) - np.roll(h_field, 1, axis=1)
    gy_n = np.roll(h_field, -1, axis=0) - np.roll(h_field, 1, axis=0)
    strength = 1.8
    nx = -gx_n * strength
    ny = -gy_n * strength
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    n_rgb = np.stack([
        np.clip((nx / nlen * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((ny / nlen * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz / nlen * 0.5 + 0.5) * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    Image.fromarray(n_rgb).save(out_dir / "ollie_hoodie_normal.png", optimize=True)

    print(f"[Ollie Textures] Generated 2K procedural atlases in {out_dir}")


# ==============================================================================
# PART 2: BLENDER 5.3.1 MUSEUM-GRADE GEOMETRY & GLB EXPORTER
# ==============================================================================

def _uv_rect(px0: float, py0: float, px1: float, py1: float, w: float, h: float):
    """Convert PIL pixel rectangle (y down) to Blender UV rect (u0, v0_bot, u1, v1_top)."""
    return (px0 / w, 1.0 - py1 / h, px1 / w, 1.0 - py0 / h)


def _build_in_blender() -> None:
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector

    # Generate crisp 2K textures via system Python (`py`) into a clean temp dir
    tex_dir = Path(tempfile.mkdtemp(prefix="ollie_berth_tex_"))
    res = subprocess.run(
        ["py", str(Path(__file__).resolve()), "--gen-textures", str(tex_dir)],
        capture_output=True, text=True, check=False
    )
    if res.returncode != 0:
        raise RuntimeError(f"Texture generation failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
    print(res.stdout.strip())

    # Fresh empty scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Helper to load and pack images cleanly
    def load_img(name: str, colorspace: str = "sRGB"):
        img = bpy.data.images.load(str(tex_dir / name))
        img.colorspace_settings.name = colorspace
        img.pack()
        return img

    # --------------------------------------------------------------------------
    # CREATE THE 6 PACKED PBR MATERIALS (STRICTLY <= 6!)
    # --------------------------------------------------------------------------
    def make_pbr_mat(
        name: str,
        albedo_file: str | None = None,
        rough_file: str | None = None,
        bump_file: str | None = None,
        normal_file: str | None = None,
        emissive_file: str | None = None,
        base_color=(0.8, 0.8, 0.8, 1.0),
        metallic: float = 0.0,
        roughness: float = 0.5,
        emission_strength: float = 0.0,
        alpha: float = 1.0,
        bump_dist: float = 0.002,
        normal_str: float = 0.65,
        sheen: float = 0.0,
    ):
        mat = bpy.data.materials.new(name=name)
        if not mat.node_tree:
            mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if alpha < 0.999:
            bsdf.inputs["Alpha"].default_value = alpha
            bsdf.inputs["IOR"].default_value = 1.50
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
        if sheen > 0.0 and "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = sheen
            bsdf.inputs["Sheen Roughness"].default_value = 0.65

        if albedo_file:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = load_img(albedo_file, "sRGB")
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if rough_file:
            tex_r = nt.nodes.new("ShaderNodeTexImage")
            tex_r.image = load_img(rough_file, "Non-Color")
            nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
        if normal_file:
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = load_img(normal_file, "Non-Color")
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_str
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        elif bump_file:
            tex_b = nt.nodes.new("ShaderNodeTexImage")
            tex_b.image = load_img(bump_file, "Non-Color")
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = 0.35
            bmp.inputs["Distance"].default_value = bump_dist
            nt.links.new(tex_b.outputs["Color"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        if emissive_file:
            tex_e = nt.nodes.new("ShaderNodeTexImage")
            tex_e.image = load_img(emissive_file, "sRGB")
            nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength

        return mat

    MAT_MATTE = make_pbr_mat(
        "Mat_Ollie_Atlas_Matte",
        albedo_file="ollie_atlas_matte.png",
        rough_file="ollie_atlas_matte_rough.png",
        bump_file="ollie_atlas_matte_bump.png",
        metallic=0.0,
        bump_dist=0.0012,
    )
    MAT_METAL = make_pbr_mat(
        "Mat_Ollie_Metal_Machined",
        albedo_file="ollie_metal_atlas.png",
        rough_file="ollie_metal_rough.png",
        bump_file="ollie_metal_bump.png",
        metallic=0.88,
        bump_dist=0.001,
    )
    MAT_POLY = make_pbr_mat(
        "Mat_Ollie_Polymer_Hardware",
        albedo_file="ollie_polymer_atlas.png",
        rough_file="ollie_polymer_rough.png",
        metallic=0.02,
    )
    MAT_EMISSIVE = make_pbr_mat(
        "Mat_Ollie_Emissive_Displays",
        emissive_file="ollie_emissive_atlas.png",
        metallic=0.05,
        roughness=0.14,
        emission_strength=1.55,
    )
    MAT_CLEAR = make_pbr_mat(
        "Mat_Ollie_Clear_Polycarb",
        base_color=(0.14, 0.18, 0.22, 1.0),
        metallic=0.04,
        roughness=0.06,
        alpha=0.18,
    )
    MAT_HOODIE = make_pbr_mat(
        "Mat_Ollie_Textile_Hoodie",
        albedo_file="ollie_hoodie_albedo.png",
        normal_file="ollie_hoodie_normal.png",
        metallic=0.0,
        roughness=0.92,
        normal_str=0.55,
        sheen=0.45,
    )

    ALL_MATS = [MAT_MATTE, MAT_METAL, MAT_POLY, MAT_EMISSIVE, MAT_CLEAR, MAT_HOODIE]
    MAT_IDX = {m.name: i for i, m in enumerate(ALL_MATS)}

    # UV Rect Shortcuts
    # Matte Atlas (2048x2048)
    UV_POSTER_L = _uv_rect(16, 16, 992, 1228, 2048, 2048)
    UV_POSTER_R = _uv_rect(1056, 16, 2032, 1228, 2048, 2048)
    UV_ESD_MAT  = _uv_rect(16, 1264, 1016, 1984, 2048, 2048)
    UV_BREADBD  = _uv_rect(1040, 1264, 1760, 1548, 2048, 2048)
    UV_SMD_TRAY = _uv_rect(1040, 1572, 1760, 2032, 2048, 2048)
    UV_PCB_GRN  = _uv_rect(1784, 1264, 2032, 1520, 2048, 2048)
    UV_CASS_LBL = _uv_rect(1784, 1540, 2032, 1760, 2048, 2048)
    UV_KAPTON   = _uv_rect(1796, 1796, 2020, 1888, 2048, 2048)
    UV_GAFFER   = _uv_rect(1796, 1916, 2020, 2020, 2048, 2048)
    UV_MAT_EDGE = _uv_rect(36, 1280, 96, 1340, 2048, 2048)
    UV_BB_SIDE  = _uv_rect(1048, 1272, 1070, 1294, 2048, 2048)

    # Metal Atlas (2048x1024)
    UV_PEGBOARD = _uv_rect(16, 16, 1008, 636, 2048, 1024)
    UV_NAS_FACE = _uv_rect(16, 660, 624, 1008, 2048, 1024)
    UV_SPK_GRIL = _uv_rect(644, 660, 1008, 1008, 2048, 1024)
    UV_TI       = _uv_rect(1060, 36, 1500, 316, 2048, 1024)
    UV_ALU      = _uv_rect(1564, 36, 2012, 316, 2048, 1024)
    UV_GUNMETAL = _uv_rect(1060, 376, 1500, 656, 2048, 1024)
    UV_BRASS    = _uv_rect(1564, 376, 2012, 560, 2048, 1024)
    UV_PLAQUE   = _uv_rect(1564, 575, 2012, 665, 2048, 1024)
    UV_ANOD_RED = _uv_rect(1060, 716, 1500, 988, 2048, 1024)
    UV_ANOD_BLU = _uv_rect(1564, 716, 2012, 988, 2048, 1024)

    # Polymer Atlas (1024x1024)
    UV_KB_FULL  = _uv_rect(16, 16, 1008, 464, 1024, 1024)
    UV_PBT_CHAR = _uv_rect(28, 508, 238, 644, 1024, 1024)
    UV_PBT_DARK = _uv_rect(278, 508, 488, 644, 1024, 1024)
    UV_PBT_AMB  = _uv_rect(528, 508, 738, 644, 1024, 1024)
    UV_WALNUT   = _uv_rect(774, 504, 1000, 648, 1024, 1024)
    UV_PEEK     = _uv_rect(28, 684, 238, 820, 1024, 1024)
    UV_CASE_DK  = _uv_rect(278, 684, 488, 820, 1024, 1024)
    UV_LATCH_AM = _uv_rect(528, 684, 738, 820, 1024, 1024)
    UV_ESD_BLU  = _uv_rect(778, 684, 996, 820, 1024, 1024)
    UV_WIRE_RED = _uv_rect(28, 860, 158, 996, 1024, 1024)
    UV_WIRE_YEL = _uv_rect(194, 860, 324, 996, 1024, 1024)
    UV_WIRE_GRN = _uv_rect(360, 860, 490, 996, 1024, 1024)
    UV_WIRE_WHT = _uv_rect(526, 860, 656, 996, 1024, 1024)
    UV_RUBBER   = _uv_rect(692, 860, 822, 996, 1024, 1024)
    UV_BRAID    = _uv_rect(854, 856, 1000, 1000, 1024, 1024)

    # Emissive Atlas (1024x512)
    UV_OLED     = _uv_rect(16, 16, 496, 336, 1024, 512)
    UV_RAD_DIAL = _uv_rect(528, 16, 1008, 260, 1024, 512)
    UV_LED_GRN  = _uv_rect(32, 376, 232, 480, 1024, 512)
    UV_LED_AMB  = _uv_rect(280, 376, 480, 480, 1024, 512)
    UV_LED_CYN  = _uv_rect(528, 376, 728, 480, 1024, 512)
    UV_LED_OFF  = _uv_rect(776, 376, 992, 480, 1024, 512)

    # --------------------------------------------------------------------------
    # BMESH GEOMETRY HELPERS (CLEAN UV MAPPING + LOW-POLY MUSEUM PRECISION)
    # --------------------------------------------------------------------------
    class PropBuilder:
        def __init__(self, name: str):
            self.name = name
            self.bm = bmesh.new()
            self.uv = self.bm.loops.layers.uv.new("UVMap")

        def _assign_faces(self, faces, mat_name: str, uv_rect, smooth: bool = False, uv_mode: str = "swatch"):
            mi = MAT_IDX[mat_name]
            u0, v0, u1, v1 = uv_rect
            uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
            for f in faces:
                f.material_index = mi
                f.smooth = smooth
                if uv_mode == "swatch":
                    for l in f.loops:
                        l[self.uv].uv = (uc, vc)
                elif uv_mode == "box":
                    n = f.normal
                    for l in f.loops:
                        co = l.vert.co
                        if abs(n.z) > 0.7:
                            a, b = co.x, co.y
                        elif abs(n.y) > 0.7:
                            a, b = co.x, co.z
                        else:
                            a, b = co.y, co.z
                        su = u0 + ((a * 3.0) % 1.0) * (u1 - u0)
                        sv = v0 + ((b * 3.0) % 1.0) * (v1 - v0)
                        l[self.uv].uv = (su, sv)

        def add_box(
            self,
            size,
            center=(0, 0, 0),
            rot=(0, 0, 0),
            mat="Mat_Ollie_Metal_Machined",
            uv=UV_ALU,
            bevel: float = 0.0,
            bevel_segs: int = 1,
            smooth: bool = False,
            uv_mode: str = "swatch",
            front_uv=None,
            top_uv=None,
            front_mat=None,
            top_mat=None,
        ):
            sx, sy, sz = size
            existing_faces = set(self.bm.faces)
            ret = bmesh.ops.create_cube(self.bm, size=1.0)
            verts = ret["verts"]
            for v in verts:
                v.co.x *= sx
                v.co.y *= sy
                v.co.z *= sz
            if bevel > 0.0:
                edges = list({e for v in verts for e in v.link_edges})
                bmesh.ops.bevel(
                    self.bm, geom=edges, offset=bevel, segments=bevel_segs,
                    profile=0.5, affect="EDGES", clamp_overlap=True
                )
            geom_faces = [f for f in self.bm.faces if f not in existing_faces]
            verts = list({v for f in geom_faces for v in f.verts})

            # Apply planar UV on front (-Y) or top (+Z) BEFORE transform!
            self._assign_faces(geom_faces, mat, uv, smooth=smooth, uv_mode=uv_mode)
            if front_uv is not None:
                u0, v0, u1, v1 = front_uv
                fmi = MAT_IDX[front_mat or mat]
                for f in geom_faces:
                    if f.normal.y < -0.85:
                        f.material_index = fmi
                        f.smooth = False
                        for l in f.loops:
                            tx = (l.vert.co.x / max(1e-6, sx)) + 0.5
                            tz = (l.vert.co.z / max(1e-6, sz)) + 0.5
                            l[self.uv].uv = (u0 + tx * (u1 - u0), v0 + tz * (v1 - v0))
            if top_uv is not None:
                u0, v0, u1, v1 = top_uv
                tmi = MAT_IDX[top_mat or mat]
                for f in geom_faces:
                    if f.normal.z > 0.85:
                        f.material_index = tmi
                        f.smooth = False
                        for l in f.loops:
                            tx = (l.vert.co.x / max(1e-6, sx)) + 0.5
                            ty = (l.vert.co.y / max(1e-6, sy)) + 0.5
                            l[self.uv].uv = (u0 + tx * (u1 - u0), v0 + ty * (v1 - v0))

            mat_x = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(self.bm, matrix=mat_x, verts=verts)
            return geom_faces

        def add_quad_front(self, w: float, h: float, center, rot=(0, 0, 0), mat="Mat_Ollie_Atlas_Matte", uv=UV_POSTER_L, double_sided: bool = False):
            """Quad facing -Y (Godot +Z) with upright left-to-right UV mapping."""
            hw, hh = w * 0.5, h * 0.5
            v0 = self.bm.verts.new((-hw, 0.0, -hh))
            v1 = self.bm.verts.new((hw, 0.0, -hh))
            v2 = self.bm.verts.new((hw, 0.0, hh))
            v3 = self.bm.verts.new((-hw, 0.0, hh))
            f = self.bm.faces.new((v0, v1, v2, v3))
            u0, vv0, u1, vv1 = uv
            uvs = [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)]
            f.material_index = MAT_IDX[mat]
            for l, uv_p in zip(f.loops, uvs):
                l[self.uv].uv = uv_p
            verts = [v0, v1, v2, v3]
            if double_sided:
                b0 = self.bm.verts.new((-hw, 0.001, -hh))
                b1 = self.bm.verts.new((-hw, 0.001, hh))
                b2 = self.bm.verts.new((hw, 0.001, hh))
                b3 = self.bm.verts.new((hw, 0.001, -hh))
                fb = self.bm.faces.new((b0, b1, b2, b3))
                fb.material_index = MAT_IDX[mat]
                for l in fb.loops:
                    l[self.uv].uv = (u0, vv0)
                verts.extend([b0, b1, b2, b3])
            mat_x = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(self.bm, matrix=mat_x, verts=verts)

        def add_cyl(
            self, r1: float, r2: float, depth: float, segs: int = 16,
            center=(0, 0, 0), rot=(0, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU,
            cap_ends: bool = True, smooth: bool = True, uv_mode: str = "swatch"
        ):
            ret = bmesh.ops.create_cone(
                self.bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
                radius1=r1, radius2=r2, depth=depth
            )
            verts = ret["verts"]
            faces = list({f for v in verts for f in v.link_faces})
            self._assign_faces(faces, mat, uv, smooth=smooth, uv_mode=uv_mode)
            mat_x = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(self.bm, matrix=mat_x, verts=verts)
            return faces

        def add_tube(self, pts: list[Vector], radius: float, segs: int = 7, mat="Mat_Ollie_Polymer_Hardware", uv=UV_WIRE_RED, cap_ends: bool = True):
            """Sweep a clean low-poly circular tube along 3D polyline points."""
            if len(pts) < 2:
                return
            rings = []
            prev_n = None
            for i, p in enumerate(pts):
                if i == 0:
                    t = (pts[1] - pts[0]).normalized()
                elif i == len(pts) - 1:
                    t = (pts[-1] - pts[-2]).normalized()
                else:
                    t = (pts[i + 1] - pts[i - 1]).normalized()
                if t.length < 1e-6:
                    t = Vector((0, 0, 1))
                if prev_n is None:
                    ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                    n = t.cross(ref).normalized()
                else:
                    # Parallel transport frame to prevent twist!
                    n = (prev_n - t * prev_n.dot(t))
                    if n.length < 1e-5:
                        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
                        n = t.cross(ref)
                    n.normalize()
                b = t.cross(n).normalized()
                prev_n = n
                ring = []
                for s in range(segs):
                    ang = (2.0 * math.pi * s) / segs
                    co = p + (n * math.cos(ang) + b * math.sin(ang)) * radius
                    ring.append(self.bm.verts.new(co))
                rings.append(ring)

            faces = []
            u0, v0, u1, v1 = uv
            for i in range(len(rings) - 1):
                rA, rB = rings[i], rings[i + 1]
                t0 = (i / max(1, len(rings) - 1)) * 4.0
                t1 = ((i + 1) / max(1, len(rings) - 1)) * 4.0
                for s in range(segs):
                    sn = (s + 1) % segs
                    f = self.bm.faces.new((rA[s], rA[sn], rB[sn], rB[s]))
                    f.material_index = MAT_IDX[mat]
                    f.smooth = True
                    su0 = u0 + (s / segs) * (u1 - u0)
                    su1 = u0 + ((s + 1) / segs) * (u1 - u0)
                    sv0 = v0 + (t0 % 1.0) * (v1 - v0)
                    sv1 = v0 + (t1 % 1.0) * (v1 - v0)
                    for l, uvp in zip(f.loops, [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)]):
                        l[self.uv].uv = uvp
                    faces.append(f)
            if cap_ends:
                f0 = self.bm.faces.new(list(reversed(rings[0])))
                f1 = self.bm.faces.new(rings[-1])
                self._assign_faces([f0, f1], mat, uv, smooth=False)

        def add_tapered_keycap(self, cx, cy, z_base, w, d, h, slope_rad, mat, top_uv, side_uv):
            """Authentic sculpted cherry/MT3-profile tapered keycap (12 tris, top-UV mapped to legend!)."""
            # Bottom rectangle (w x d) -> Top slightly inset dish (0.74*w x 0.74*d)
            bw, bd = w * 0.5, d * 0.5
            tw, td = w * 0.37, d * 0.37
            # Subtle sculpted tilt matching typing angle
            sh = math.sin(slope_rad)
            ch = math.cos(slope_rad)
            local_pts = [
                (-bw, -bd, 0.0), (bw, -bd, 0.0), (bw, bd, 0.0), (-bw, bd, 0.0),
                (-tw, -td - 0.0008, h), (tw, -td - 0.0008, h), (tw, td - 0.0008, h + 0.0012), (-tw, td - 0.0008, h + 0.0012),
            ]
            verts = []
            for lx, ly, lz in local_pts:
                # Rotate around X by -slope_rad (so +Y rear rises, -Y front dips)
                ry = ly * ch - lz * sh
                rz = ly * sh + lz * ch
                verts.append(self.bm.verts.new((cx + lx, cy + ry, z_base + rz)))

            mi = MAT_IDX[mat]
            # 4 sloped sides
            su0, sv0, su1, sv1 = side_uv
            suc, svc = (su0 + su1) * 0.5, (sv0 + sv1) * 0.5
            side_quads = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            for q in side_quads:
                f = self.bm.faces.new([verts[i] for i in q])
                f.material_index = mi
                f.smooth = False
                for l in f.loops:
                    l[self.uv].uv = (suc, svc)
            # Top face mapped to exact key legend UV!
            ft = self.bm.faces.new([verts[4], verts[5], verts[6], verts[7]])
            ft.material_index = mi
            ft.smooth = False
            tu0, tv0, tu1, tv1 = top_uv
            for l, uvp in zip(ft.loops, [(tu0, tv0), (tu1, tv0), (tu1, tv1), (tu0, tv1)]):
                l[self.uv].uv = uvp

        def finish(self, flush_z_min: bool = False):
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
            if flush_z_min and len(self.bm.verts) > 0:
                z_min = min(v.co.z for v in self.bm.verts)
                if abs(z_min) > 1e-6:
                    bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=Vector((0.0, 0.0, -z_min)))
            mesh = bpy.data.meshes.new(self.name + "_Mesh")
            self.bm.to_mesh(mesh)
            self.bm.free()
            for m in ALL_MATS:
                mesh.materials.append(m)
            obj = bpy.data.objects.new(self.name, mesh)
            scene.collection.objects.link(obj)
            # Tri count check
            tri_cnt = sum(len(p.vertices) - 2 for p in mesh.polygons)
            bounds_z = [v.co.z for v in mesh.vertices]
            print(f"  [{self.name:34s}] tris={tri_cnt:5d} | z=[{min(bounds_z):+.4f}, {max(bounds_z):+.4f}]")
            return obj, tri_cnt

    total_tris = 0

    # ==========================================================================
    # PROP 1: WallArt_South_RetroSciFiPosters (0.94 x 0.56 m paired Tyvek posters)
    # Mounted at (desk_cx, ftop + 1.54, wall_s_z), yaw = 0.0
    # wall_s_z = in_z0 + 0.022 -> Blender y = +0.022 touches inner wall face!
    # ==========================================================================
    p1 = PropBuilder("WallArt_South_RetroSciFiPosters")
    poster_w, poster_h = 0.448, 0.556
    # Left (-X) = Arcadia Planitia, Right (+X) = Orbital Mechanics & xEMU Pinout w/ Maple Leaf
    for side, cx_p, uv_p in [(-1, -0.246, UV_POSTER_L), (1, 0.246, UV_POSTER_R)]:
        u0, v0, u1, v1 = uv_p
        nx, nz = 6, 8
        grid = []
        for iz in range(nz + 1):
            row = []
            tz = iz / nz
            zz = (tz - 0.5) * poster_h
            for ix in range(nx + 1):
                tx = ix / nx
                xx = cx_p + (tx - 0.5) * poster_w
                # Subtle organic Tyvek tension ripple (sits ~1.0-1.4 cm off wall_s_z origin -> snug to in_z0!)
                ripple = 0.0022 * math.sin(tx * math.pi) * math.sin(tz * math.pi * 2.0 + side * 0.7)
                # Slight natural lower-corner forward curl where tape catches it
                curl = -0.0025 * (1.0 - tz) ** 3 * (abs(tx - 0.5) * 2.0) ** 2
                yy = 0.011 + ripple + curl
                row.append(p1.bm.verts.new((xx, yy, zz)))
            grid.append(row)
        for iz in range(nz):
            for ix in range(nx):
                f = p1.bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
                f.material_index = MAT_IDX["Mat_Ollie_Atlas_Matte"]
                f.smooth = True
                for l, (gx, gz) in zip(f.loops, [(ix, iz), (ix + 1, iz), (ix + 1, iz + 1), (ix, iz + 1)]):
                    l[p1.uv].uv = (u0 + (gx / nx) * (u1 - u0), v0 + (gz / nz) * (v1 - v0))
        # Subtle thin shadow backing strip behind poster perimeter so edges look substantial
        p1.add_box((poster_w - 0.01, 0.003, poster_h - 0.01), center=(cx_p, 0.0145, 0.0),
                   mat="Mat_Ollie_Atlas_Matte", uv=UV_GAFFER)

        # Twin brushed-steel binder clips on tiny magnetic wall pucks at top corners
        for sx in (-1, 1):
            clip_x = cx_p + sx * (poster_w * 0.36)
            clip_z = poster_h * 0.5 - 0.004
            # Magnetic wall puck kissing in_z0 (y = +0.022)
            p1.add_cyl(0.010, 0.010, 0.011, segs=12, center=(clip_x, 0.0165, clip_z + 0.006),
                       rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL)
            # Spring binder clip jaw clamping Tyvek top edge
            p1.add_box((0.022, 0.010, 0.014), center=(clip_x, 0.009, clip_z),
                       mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.001)
            # Twin brushed chrome wire clip handles folded upward
            p1.add_box((0.014, 0.0025, 0.018), center=(clip_x, 0.004, clip_z + 0.014),
                       mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)

        # Diagonal Kapton amber / matte gaffer tape strips securing bottom corners!
        for sx in (-1, 1):
            tx = cx_p + sx * (poster_w * 0.45)
            tz = -poster_h * 0.47
            tape_uv = UV_KAPTON if (side == -1) else UV_GAFFER
            ang_y = sx * 0.68
            p1.add_box((0.044, 0.002, 0.014), center=(tx, 0.0075, tz), rot=(0, ang_y, 0),
                       mat="Mat_Ollie_Atlas_Matte", uv=tape_uv)

    _, t1 = p1.finish(flush_z_min=False)
    total_tris += t1

    # ==========================================================================
    # PROP 2: WallArt_North_PinoutPegboard (0.68 x 0.42 m)
    # Mounted at (out_x + in_dir * 3.00, ftop + 1.52, wall_n_z), yaw = PI
    # Local -Y faces room (becomes -Z after yaw=PI); +Y = +0.022 touches wall!
    # ==========================================================================
    p2 = PropBuilder("WallArt_North_PinoutPegboard")
    pb_w, pb_h = 0.68, 0.42
    # 4 knurled aluminum standoffs reaching back to wall plane y = +0.022
    for sx in (-1, 1):
        for sz in (-1, 1):
            p2.add_cyl(0.009, 0.009, 0.020, segs=12,
                       center=(sx * (pb_w * 0.45), 0.012, sz * (pb_h * 0.43)),
                       rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
            # Front hex cap screw head
            p2.add_cyl(0.006, 0.006, 0.005, segs=6,
                       center=(sx * (pb_w * 0.45), -0.008, sz * (pb_h * 0.43)),
                       rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_TI)

    # Dark anodized perforated aluminum main plate (with crisp 2K hole & header texture!)
    p2.add_box((pb_w - 0.018, 0.008, pb_h - 0.018), center=(0, 0.0, 0),
               mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL,
               front_uv=UV_PEGBOARD, front_mat="Mat_Ollie_Metal_Machined")

    # Chamfered brushed aluminum perimeter rail frame
    rail_t = 0.013
    rail_d = 0.014
    p2.add_box((pb_w, rail_d, rail_t), center=(0, -0.002, pb_h * 0.5 - rail_t * 0.5), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.002)
    p2.add_box((pb_w, rail_d, rail_t), center=(0, -0.002, -pb_h * 0.5 + rail_t * 0.5), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.002)
    p2.add_box((rail_t, rail_d, pb_h - rail_t * 2), center=(-pb_w * 0.5 + rail_t * 0.5, -0.002, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.002)
    p2.add_box((rail_t, rail_d, pb_h - rail_t * 2), center=(pb_w * 0.5 - rail_t * 0.5, -0.002, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.002)

    # --- Tool Group 1 (Left): 4 Precision Graduated Hex Drivers in Rack ---
    rack_x = -0.225
    p2.add_box((0.165, 0.028, 0.014), center=(rack_x, -0.018, 0.072),
               mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.0015)
    driver_specs = [
        (-0.285, 0.140, UV_ANOD_RED,  "Mat_Ollie_Metal_Machined"),
        (-0.245, 0.155, UV_LATCH_AM,  "Mat_Ollie_Polymer_Hardware"),
        (-0.205, 0.172, UV_ANOD_BLU,  "Mat_Ollie_Metal_Machined"),
        (-0.165, 0.190, UV_WIRE_GRN,  "Mat_Ollie_Polymer_Hardware"),
    ]
    for dx, shank_l, col_uv, col_mat in driver_specs:
        # Handle grip (matte dark rubberized core + color-coded anodized spin cap & collar)
        p2.add_cyl(0.0095, 0.0075, 0.078, segs=10, center=(dx, -0.024, 0.092),
                   mat="Mat_Ollie_Polymer_Hardware", uv=UV_PBT_DARK)
        p2.add_cyl(0.0105, 0.0105, 0.014, segs=10, center=(dx, -0.024, 0.130),
                   mat=col_mat, uv=col_uv)
        p2.add_cyl(0.0088, 0.0088, 0.012, segs=10, center=(dx, -0.024, 0.056),
                   mat=col_mat, uv=col_uv)
        # Hardened steel hex shank extending downward
        p2.add_cyl(0.0024, 0.0022, shank_l, segs=6, center=(dx, -0.024, 0.052 - shank_l * 0.5),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_TI)

    # --- Tool Group 2 (Center-Left): Spare Machined 3-Roller Peristaltic Pump Rotor! ---
    rot_x, rot_z = -0.045, 0.015
    # Steel mounting dowel peg protruding from pegboard
    p2.add_cyl(0.006, 0.006, 0.046, segs=10, center=(rot_x, -0.026, rot_z),
               rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
    # PEEK polymer tri-lobe rotor carrier disk
    p2.add_cyl(0.048, 0.048, 0.010, segs=20, center=(rot_x, -0.022, rot_z),
               rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Polymer_Hardware", uv=UV_PEEK)
    # Front plate + aluminum central bore collar
    p2.add_cyl(0.016, 0.016, 0.024, segs=14, center=(rot_x, -0.027, rot_z),
               rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
    # 3 precision stainless steel peristaltic pinch rollers around perimeter (120 deg apart!)
    for ri in range(3):
        ang = math.radians(ri * 120 + 25)
        rx = rot_x + 0.036 * math.cos(ang)
        rz = rot_z + 0.036 * math.sin(ang)
        p2.add_cyl(0.0115, 0.0115, 0.022, segs=12, center=(rx, -0.030, rz),
                   rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_TI)
        p2.add_cyl(0.004, 0.004, 0.026, segs=8, center=(rx, -0.030, rz),
                   rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)

    # --- Tool Group 3 (Center-Right): Coiled Blue ESD Anti-Static Wrist Strap ---
    esd_x, esd_z = 0.115, 0.068
    p2.add_cyl(0.0045, 0.0045, 0.038, segs=8, center=(esd_x, -0.022, esd_z),
               rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
    # Blue elastic wrist cuff loop hanging over peg
    cuff_pts = []
    for i in range(13):
        t = (i / 12.0) * 2.0 * math.pi
        cx_c = esd_x + 0.030 * math.sin(t)
        cz_c = (esd_z - 0.026) + 0.032 * math.cos(t)
        cy_c = -0.024 - 0.004 * math.sin(t)
        cuff_pts.append(Vector((cx_c, cy_c, cz_c)))
    p2.add_tube(cuff_pts, radius=0.0075, segs=6, mat="Mat_Ollie_Polymer_Hardware", uv=UV_ESD_BLU, cap_ends=False)
    # Snap button housing on wrist strap
    p2.add_box((0.024, 0.012, 0.018), center=(esd_x, -0.032, esd_z - 0.056),
               mat="Mat_Ollie_Polymer_Hardware", uv=UV_ESD_BLU, bevel=0.002)
    # Coiled grounding cord hanging down to a banana plug / alligator clip!
    coil_pts = []
    for i in range(30):
        t = i / 29.0
        ang = t * 7.5 * 2.0 * math.pi
        cx_w = esd_x + 0.009 * math.cos(ang) + 0.006 * math.sin(t * math.pi)
        cy_w = -0.028 + 0.009 * math.sin(ang)
        cz_w = (esd_z - 0.066) - t * 0.135
        coil_pts.append(Vector((cx_w, cy_w, cz_w)))
    p2.add_tube(coil_pts, radius=0.0024, segs=4, mat="Mat_Ollie_Polymer_Hardware", uv=UV_ESD_BLU, cap_ends=True)
    # Metallic alligator clip at bottom
    p2.add_cyl(0.004, 0.0025, 0.028, segs=8, center=(esd_x + 0.005, -0.026, esd_z - 0.210),
               mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)

    # --- Tool Group 4 (Right): Twin Coiled Patch Cables on Hooks ---
    for ci, (cx_c, uv_c) in enumerate([(0.235, UV_LATCH_AM), (0.275, UV_WIRE_YEL)]):
        cz_hook = 0.088 - ci * 0.018
        p2.add_cyl(0.004, 0.004, 0.036, segs=8, center=(cx_c, -0.020, cz_hook),
                   rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
        # Hanging elongated figure-O coiled cable loop (2 wraps)
        for wrap in range(2):
            loop_pts = []
            off_y = -0.022 - wrap * 0.007
            for i in range(15):
                ang = (i / 14.0) * 2.0 * math.pi
                lx = cx_c + (0.024 + wrap * 0.004) * math.sin(ang)
                lz = (cz_hook - 0.082) + (0.086 + wrap * 0.004) * math.cos(ang)
                ly = off_y - 0.003 * math.sin(ang)
                loop_pts.append(Vector((lx, ly, lz)))
            p2.add_tube(loop_pts, radius=0.0032, segs=5, mat="Mat_Ollie_Polymer_Hardware", uv=uv_c, cap_ends=False)
        # Black Dupont/JST connector heads dangling at bottom
        p2.add_box((0.010, 0.008, 0.018), center=(cx_c - 0.006, -0.026, cz_hook - 0.178),
                   mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER)
        p2.add_box((0.010, 0.008, 0.018), center=(cx_c + 0.007, -0.028, cz_hook - 0.172),
                   mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER)

    _, t2 = p2.finish(flush_z_min=False)
    total_tris += t2

    # ==========================================================================
    # PROP 3: DeskProp_Custom75MechKeyboard
    # Resting flush y_min = 0.0 at (mon_cx, desk_top_y + 0.006, in_z0 + 0.43)
    # Front (spacebar, lower edge) = Blender -Y; Rear (F-row, knob, cable) = +Y!
    # ==========================================================================
    p3 = PropBuilder("DeskProp_Custom75MechKeyboard")
    kb_w, kb_d = 0.334, 0.138
    slope = math.radians(6.0)
    # 4 thin dark rubber bumpon feet at z_min = 0.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            p3.add_cyl(0.009, 0.009, 0.0025, segs=8, center=(sx * 0.145, sy * 0.052, 0.00125),
                       mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER)

    # Sculpted CNC-machined gunmetal aluminum wedge case (lower front, taller rear!)
    # Build custom wedge hull with clean chamfered perimeter bezel
    hw, hd = kb_w * 0.5, kb_d * 0.5
    z_bot = 0.0025
    z_front = 0.0185
    z_rear = 0.0325
    # Outer bottom & top perimeter vertices -> clean solid aluminum case
    v_b = [
        p3.bm.verts.new((-hw + 0.003, -hd + 0.003, z_bot)),
        p3.bm.verts.new((hw - 0.003, -hd + 0.003, z_bot)),
        p3.bm.verts.new((hw - 0.003, hd - 0.003, z_bot)),
        p3.bm.verts.new((-hw + 0.003, hd - 0.003, z_bot)),
    ]
    v_t = [
        p3.bm.verts.new((-hw, -hd, z_front)),
        p3.bm.verts.new((hw, -hd, z_front)),
        p3.bm.verts.new((hw, hd, z_rear)),
        p3.bm.verts.new((-hw, hd, z_rear)),
    ]
    # Recessed switch plate well inside bezel
    iw_kb, id_kb = hw - 0.011, hd - 0.010
    v_in = [
        p3.bm.verts.new((-iw_kb, -id_kb, z_front - 0.0055)),
        p3.bm.verts.new((iw_kb, -id_kb, z_front - 0.0055)),
        p3.bm.verts.new((iw_kb, id_kb, z_rear - 0.0055)),
        p3.bm.verts.new((-iw_kb, id_kb, z_rear - 0.0055)),
    ]
    case_faces = [
        p3.bm.faces.new((v_b[0], v_b[3], v_b[2], v_b[1])),  # bottom
        p3.bm.faces.new((v_b[0], v_b[1], v_t[1], v_t[0])),  # front face
        p3.bm.faces.new((v_b[1], v_b[2], v_t[2], v_t[1])),  # right side
        p3.bm.faces.new((v_b[2], v_b[3], v_t[3], v_t[2])),  # rear face
        p3.bm.faces.new((v_b[3], v_b[0], v_t[0], v_t[3])),  # left side
        # Top chamfered bezel ring around recessed switch plate
        p3.bm.faces.new((v_t[0], v_t[1], v_in[1], v_in[0])),
        p3.bm.faces.new((v_t[1], v_t[2], v_in[2], v_in[1])),
        p3.bm.faces.new((v_t[2], v_t[3], v_in[3], v_in[2])),
        p3.bm.faces.new((v_t[3], v_t[0], v_in[0], v_in[3])),
        # Switch plate floor
        p3.bm.faces.new((v_in[0], v_in[1], v_in[2], v_in[3])),
    ]
    p3._assign_faces(case_faces, "Mat_Ollie_Metal_Machined", UV_GUNMETAL, smooth=False)
    # Brushed brass accent side badges & rear weight bar (signature custom mechanical keyboard touch!)
    p3.add_box((0.004, 0.088, 0.007), center=(-hw - 0.0005, 0.0, 0.015), rot=(slope, 0, 0),
               mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)
    p3.add_box((0.004, 0.088, 0.007), center=(hw + 0.0005, 0.0, 0.015), rot=(slope, 0, 0),
               mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)
    p3.add_box((0.180, 0.004, 0.009), center=(0.0, hd + 0.0005, 0.016),
               mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)

    # --- 82 REAL STAGGERED MULTI-ROW SCULPTED KEYCAPS! ---
    u_pitch = (iw_kb * 2.0 - 0.004) / 16.0   # ~0.01925 m per 1u key
    r_pitch = (id_kb * 2.0 - 0.004) / 6.0    # ~0.01933 m per row
    kb_u0, kb_v0, kb_u1, kb_v1 = UV_KB_FULL

    # Row-profile heights (authentic Cherry/MT3 sculpted silhouette: R0 tall -> R3 scooped -> R5 convex)
    row_heights = [0.0112, 0.0102, 0.0092, 0.0086, 0.0094, 0.0098]
    kb_rows_geo = [
        [(0.0, 1.0, "amber"), (1.25, 1.0, "alpha"), (2.25, 1.0, "alpha"), (3.25, 1.0, "alpha"),
         (4.25, 1.0, "alpha"), (5.5, 1.0, "mod"), (6.5, 1.0, "mod"), (7.5, 1.0, "mod"),
         (8.5, 1.0, "mod"), (9.75, 1.0, "alpha"), (10.75, 1.0, "alpha"), (11.75, 1.0, "alpha"),
         (12.75, 1.0, "alpha"), (13.85, 1.0, "mod")],
        [(0.0, 1.0, "mod"), (1.0, 1.0, "alpha"), (2.0, 1.0, "alpha"), (3.0, 1.0, "alpha"),
         (4.0, 1.0, "alpha"), (5.0, 1.0, "alpha"), (6.0, 1.0, "alpha"), (7.0, 1.0, "alpha"),
         (8.0, 1.0, "alpha"), (9.0, 1.0, "alpha"), (10.0, 1.0, "alpha"), (11.0, 1.0, "alpha"),
         (12.0, 1.0, "alpha"), (13.0, 2.0, "mod"), (15.0, 1.0, "mod")],
        [(0.0, 1.5, "mod"), (1.5, 1.0, "alpha"), (2.5, 1.0, "alpha"), (3.5, 1.0, "alpha"),
         (4.5, 1.0, "alpha"), (5.5, 1.0, "alpha"), (6.5, 1.0, "alpha"), (7.5, 1.0, "alpha"),
         (8.5, 1.0, "alpha"), (9.5, 1.0, "alpha"), (10.5, 1.0, "alpha"), (11.5, 1.0, "alpha"),
         (12.5, 1.0, "alpha"), (13.5, 1.5, "mod"), (15.0, 1.0, "mod")],
        [(0.0, 1.75, "mod"), (1.75, 1.0, "alpha"), (2.75, 1.0, "alpha"), (3.75, 1.0, "alpha"),
         (4.75, 1.0, "alpha"), (5.75, 1.0, "alpha"), (6.75, 1.0, "alpha"), (7.75, 1.0, "alpha"),
         (8.75, 1.0, "alpha"), (9.75, 1.0, "alpha"), (10.75, 1.0, "alpha"), (11.75, 1.0, "alpha"),
         (12.75, 2.25, "amber"), (15.0, 1.0, "mod")],
        [(0.0, 2.25, "mod"), (2.25, 1.0, "alpha"), (3.25, 1.0, "alpha"), (4.25, 1.0, "alpha"),
         (5.25, 1.0, "alpha"), (6.25, 1.0, "alpha"), (7.25, 1.0, "alpha"), (8.25, 1.0, "alpha"),
         (9.25, 1.0, "alpha"), (10.25, 1.0, "alpha"), (11.25, 1.0, "alpha"), (12.25, 1.75, "mod"),
         (14.0, 1.0, "amber"), (15.0, 1.0, "mod")],
        [(0.0, 1.25, "mod"), (1.25, 1.25, "mod"), (2.5, 1.25, "mod"), (3.75, 6.25, "alpha"),
         (10.0, 1.0, "mod"), (11.0, 1.0, "mod"), (12.0, 1.0, "mod"),
         (13.0, 1.0, "amber"), (14.0, 1.0, "amber"), (15.0, 1.0, "amber")],
    ]
    for r_idx, row in enumerate(kb_rows_geo):
        # Row 0 is rear (+Y), Row 5 is front (-Y)
        ry_norm = 1.0 - (r_idx + 0.5) / 6.0  # 0 at front (-Y), 1 at rear (+Y)
        cy_k = -id_kb + 0.002 + ry_norm * (id_kb * 2.0 - 0.004)
        z_plate = (z_front - 0.0055) + ry_norm * (z_rear - z_front)
        kh_row = row_heights[r_idx]
        # UV V range for this row (row 0 = top of UV_KB_FULL = v1!)
        tv_top = kb_v1 - ((r_idx + 0.08) / 6.0) * (kb_v1 - kb_v0)
        tv_bot = kb_v1 - ((r_idx + 0.92) / 6.0) * (kb_v1 - kb_v0)
        for xu, wu, kind in row:
            cx_k = -iw_kb + 0.002 + (xu + wu * 0.5) * u_pitch
            kw_k = wu * u_pitch - 0.0018
            kd_k = r_pitch - 0.0020
            tu0 = kb_u0 + ((xu + 0.08) / 16.0) * (kb_u1 - kb_u0)
            tu1 = kb_u0 + ((xu + wu - 0.08) / 16.0) * (kb_u1 - kb_u0)
            side_uv = UV_PBT_AMB if kind == "amber" else (UV_PBT_DARK if kind == "mod" else UV_PBT_CHAR)
            p3.add_tapered_keycap(cx_k, cy_k, z_plate, kw_k, kd_k, kh_row, slope,
                                  "Mat_Ollie_Polymer_Hardware", (tu0, tv_bot, tu1, tv_top), side_uv)

    # --- KNURLED MACHINED-BRASS ROTARY VOLUME KNOB IN TOP-RIGHT (+X, +Y)! ---
    knob_x = -iw_kb + 0.002 + 15.48 * u_pitch
    knob_y = id_kb - 0.002 - 0.50 * r_pitch
    knob_z = z_rear - 0.003
    # Recessed dark bezel collar + tall fluted machined brass knob
    p3.add_cyl(0.0102, 0.0102, 0.004, segs=16, center=(knob_x, knob_y, knob_z), rot=(slope, 0, 0),
               mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL)
    p3.add_cyl(0.0086, 0.0082, 0.015, segs=18, center=(knob_x, knob_y, knob_z + 0.007), rot=(slope, 0, 0),
               mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)
    p3.add_cyl(0.0068, 0.0076, 0.003, segs=18, center=(knob_x, knob_y, knob_z + 0.0155), rot=(slope, 0, 0),
               mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)

    # --- BRAIDED COILED AVIATOR USB-C CABLE (exiting rear +Y port, coiled cleanly!) ---
    # USB-C plug housing on rear-left (+Y face)
    p3.add_box((0.012, 0.018, 0.008), center=(-0.105, hd + 0.008, 0.016),
               mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.001)
    # Short lead from USB-C plug bending smoothly rightward into coil
    lead_pts = [
        Vector((-0.105, hd + 0.016, 0.016)),
        Vector((-0.105, hd + 0.032, 0.012)),
        Vector((-0.092, hd + 0.044, 0.009)),
        Vector((-0.072, hd + 0.046, 0.009)),
    ]
    p3.add_tube(lead_pts, radius=0.0028, segs=6, mat="Mat_Ollie_Polymer_Hardware", uv=UV_BRAID)
    # Tight braided spring coil resting flush on desk mat (x from -0.072 to +0.048, y = hd + 0.052!)
    c_pts = []
    n_turns = 10
    n_steps = 60
    for i in range(n_steps + 1):
        t = i / n_steps
        ang = t * n_turns * 2.0 * math.pi
        cx_c = -0.070 + t * 0.118
        cy_c = hd + 0.052 + 0.0095 * math.cos(ang)
        cz_c = 0.0120 + 0.0092 * math.sin(ang)
        c_pts.append(Vector((cx_c, cy_c, cz_c)))
    p3.add_tube(c_pts, radius=0.0030, segs=4, mat="Mat_Ollie_Polymer_Hardware", uv=UV_BRAID)
    # Gleaming machined aluminum GX16 5-pin Aviator Quick-Disconnect Barrel Connector!
    av_y = hd + 0.052
    p3.add_cyl(0.0068, 0.0068, 0.044, segs=12, center=(0.068, av_y, 0.0085),
               rot=(0, math.pi * 0.5, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
    p3.add_cyl(0.0080, 0.0080, 0.012, segs=12, center=(0.068, av_y, 0.0085),
               rot=(0, math.pi * 0.5, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)  # Brass locking collar!
    # Host cable tail routing neatly rearward behind desk mat (clears monitor base!)
    host_pts = [
        Vector((0.090, av_y, 0.008)),
        Vector((0.108, av_y + 0.005, 0.0045)),
        Vector((0.116, av_y + 0.025, 0.0035)),
        Vector((0.105, av_y + 0.052, 0.0035)),
        Vector((0.075, av_y + 0.062, 0.0035)),
    ]
    p3.add_tube(host_pts, radius=0.0026, segs=6, mat="Mat_Ollie_Polymer_Hardware", uv=UV_BRAID)

    _, t3 = p3.finish(flush_z_min=True)
    total_tris += t3

    # ==========================================================================
    # PROP 4: DeskProp_8TBNVMeMediaServer
    # Resting flush y_min = 0.0 at (desk_cx + in_dir * 0.50, desk_top_y, in_z0 + 0.24)
    # Sleek 4-bay brushed-aluminum NVMe NAS (0.132 W x 0.146 H x 0.200 D)
    # ==========================================================================
    p4 = PropBuilder("DeskProp_8TBNVMeMediaServer")
    nw, nd, nh = 0.132, 0.200, 0.142
    # 4 rubber isolation feet (z = 0..0.007)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p4.add_cyl(0.011, 0.012, 0.007, segs=10, center=(sx * 0.048, sy * 0.076, 0.0035),
                       mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER)
    # Main brushed-aluminum extruded unibody enclosure with chamfered edges
    p4.add_box((nw, nd, nh), center=(0, 0, 0.007 + nh * 0.5),
               mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.005, bevel_segs=2)
    # Crisp 2K etched front faceplate inset ("ARCADIA-NAS // 8 TB · MOVIES & TUNES")
    p4.add_quad_front(nw - 0.012, nh - 0.014, center=(0, -nd * 0.5 - 0.0008, 0.007 + nh * 0.5),
                      mat="Mat_Ollie_Metal_Machined", uv=UV_NAS_FACE)

    # 4 vertical hot-swap NVMe sled bays with machined aluminum latch levers & glowing activity LEDs!
    bay_w = 0.024
    bay_h = 0.068
    bay_z = 0.007 + 0.046
    for bi in range(4):
        bx = -0.042 + bi * 0.028
        # Sled carrier faceplate proud by 4mm
        p4.add_box((bay_w, 0.007, bay_h), center=(bx, -nd * 0.5 - 0.003, bay_z),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.001)
        # Sculpted aluminum hot-swap release latch handle + amber tip tab
        p4.add_box((bay_w - 0.004, 0.006, 0.014), center=(bx, -nd * 0.5 - 0.008, bay_z - 0.020),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.001)
        p4.add_box((0.007, 0.004, 0.005), center=(bx, -nd * 0.5 - 0.011, bay_z - 0.020),
                   mat="Mat_Ollie_Polymer_Hardware", uv=UV_LATCH_AM)
        # Glowing green/amber drive activity micro-LEDs in recessed bezel (0 lights!)
        led_uv = UV_LED_AMB if bi == 2 else UV_LED_GRN
        p4.add_box((0.009, 0.003, 0.0048), center=(bx, -nd * 0.5 - 0.0075, bay_z + 0.024),
                   mat="Mat_Ollie_Emissive_Displays", uv=led_uv)
    # Recessed power LED + button on top-right bezel
    p4.add_cyl(0.0045, 0.0045, 0.004, segs=10, center=(0.048, -nd * 0.5 - 0.002, 0.007 + nh - 0.018),
               rot=(math.pi * 0.5, 0, 0), mat="Mat_Ollie_Emissive_Displays", uv=UV_LED_CYN)

    # Machined side cooling vent fin slots on both flanks (+X and -X)
    for sx in (-1, 1):
        for vi in range(7):
            vz = 0.032 + vi * 0.015
            p4.add_box((0.003, 0.130, 0.005), center=(sx * (nw * 0.5 + 0.0002), 0.0, vz),
                       mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL)

    # Rear (+Y) dual RJ45 10GbE Ethernet ports + twin braided Ethernet cable tails!
    for ei, (ex, e_uv, boot_uv) in enumerate([(-0.024, UV_BRAID, UV_ESD_BLU), (0.016, UV_ESD_BLU, UV_LATCH_AM)]):
        # RJ45 jack & strain-relief boot
        p4.add_box((0.014, 0.018, 0.013), center=(ex, nd * 0.5 + 0.008, 0.034),
                   mat="Mat_Ollie_Polymer_Hardware", uv=boot_uv, bevel=0.001)
        # Twin braided Cat6A Ethernet tails arcing smoothly rearward toward desk grommet!
        e_pts = [
            Vector((ex, nd * 0.5 + 0.016, 0.034)),
            Vector((ex + (0.008 if ei else -0.008), nd * 0.5 + 0.044, 0.026)),
            Vector((ex + (0.024 if ei else -0.014), nd * 0.5 + 0.072, 0.010)),
            Vector((ex + (0.048 if ei else -0.004), nd * 0.5 + 0.088, 0.004)),
            Vector((ex + (0.072 if ei else 0.026), nd * 0.5 + 0.092, 0.004)),
        ]
        p4.add_tube(e_pts, radius=0.0034, segs=6, mat="Mat_Ollie_Polymer_Hardware", uv=e_uv)

    _, t4 = p4.finish(flush_z_min=True)
    total_tris += t4

    # ==========================================================================
    # PROP 5: DeskProp_DoserBreadboard
    # Resting flush y_min = 0.0 at (desk_cx - in_dir * 0.48, desk_top_y, in_z0 + 0.40)
    # Compact ESD green mat + breadboard ("4-HEAD DOSER FW v2.1") + DIPs + OLED + wires + tweezers!
    # ==========================================================================
    p5 = PropBuilder("DeskProp_DoserBreadboard")
    # Thin ESD green anti-static silicone bench mat (0.250 x 0.180 x 0.0035 m)
    p5.add_box((0.250, 0.180, 0.0035), center=(0, 0, 0.00175),
               mat="Mat_Ollie_Atlas_Matte", uv=UV_MAT_EDGE,
               top_uv=UV_ESD_MAT, top_mat="Mat_Ollie_Atlas_Matte")

    # White dual-strip solderless breadboard resting near center-rear
    bb_x, bb_y, bb_z = -0.018, 0.016, 0.0035
    bb_w, bb_d, bb_h = 0.162, 0.064, 0.0095
    p5.add_box((bb_w, bb_d, bb_h), center=(bb_x, bb_y, bb_z + bb_h * 0.5),
               mat="Mat_Ollie_Atlas_Matte", uv=UV_BB_SIDE,
               top_uv=UV_BREADBD, top_mat="Mat_Ollie_Atlas_Matte", bevel=0.0008)
    bb_top = bb_z + bb_h

    # ESP32/STM32-style dark-emerald MCU dev module straddling left breadboard rows
    mcu_x = bb_x - 0.044
    p5.add_box((0.052, 0.028, 0.003), center=(mcu_x, bb_y, bb_top + 0.006),
               mat="Mat_Ollie_Atlas_Matte", uv=UV_PCB_GRN, top_uv=UV_PCB_GRN)
    # Brushed aluminum RF shield can on MCU + micro USB-C connector
    p5.add_box((0.019, 0.017, 0.0035), center=(mcu_x - 0.013, bb_y, bb_top + 0.0092),
               mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.0005)
    p5.add_box((0.009, 0.009, 0.0035), center=(mcu_x + 0.023, bb_y, bb_top + 0.0092),
               mat="Mat_Ollie_Metal_Machined", uv=UV_TI)
    # Tiny glowing cyan power LED on MCU
    p5.add_box((0.003, 0.003, 0.002), center=(mcu_x + 0.012, bb_y - 0.008, bb_top + 0.008),
               mat="Mat_Ollie_Emissive_Displays", uv=UV_LED_CYN)
    # Twin black header pin strips supporting MCU above breadboard
    for sy in (-0.011, 0.011):
        p5.add_box((0.048, 0.0025, 0.005), center=(mcu_x, bb_y + sy, bb_top + 0.0025),
                   mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER)

    # 2 Black 16-pin DIP Peristaltic Motor-Driver IC chips with metallic pins!
    for dip_x in (bb_x + 0.012, bb_x + 0.048):
        p5.add_box((0.023, 0.0095, 0.0042), center=(dip_x, bb_y, bb_top + 0.0032),
                   mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER, bevel=0.0005)
        for pi in range(6):
            px_pin = dip_x - 0.009 + pi * 0.0036
            for sy in (-0.0052, 0.0052):
                p5.add_box((0.0012, 0.0014, 0.0035), center=(px_pin, bb_y + sy, bb_top + 0.0018),
                           mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)

    # 4-channel blue screw terminal block for peristaltic pump leads + 2 electrolytic caps
    p5.add_box((0.024, 0.011, 0.011), center=(bb_x + 0.068, bb_y + 0.019, bb_top + 0.0055),
               mat="Mat_Ollie_Polymer_Hardware", uv=UV_ESD_BLU)
    for ci_c, (cx_c, cy_c) in enumerate([(bb_x + 0.028, bb_y + 0.020), (bb_x + 0.039, bb_y + 0.020)]):
        p5.add_cyl(0.004, 0.004, 0.011, segs=10, center=(cx_c, cy_c, bb_top + 0.0055),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_ANOD_BLU)
        p5.add_cyl(0.0036, 0.0036, 0.001, segs=10, center=(cx_c, cy_c, bb_top + 0.0112),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)

    # Angled 0.96" Mini OLED Readout Display mounted on right-front edge of breadboard!
    oled_pos = Vector((0.082, 0.016, bb_z + 0.021))
    oled_tilt = (-0.36, 0.0, -0.18)  # Angled cleanly toward standing viewer (-Y)!
    p5.add_box((0.044, 0.004, 0.032), center=oled_pos, rot=oled_tilt,
               mat="Mat_Ollie_Atlas_Matte", uv=UV_PCB_GRN, bevel=0.0005)
    # Glowing cyan-white OLED screen facing user (-Y)
    p5.add_quad_front(0.038, 0.024, center=oled_pos + Vector((0.0, -0.0024, 0.0012)), rot=oled_tilt,
                      mat="Mat_Ollie_Emissive_Displays", uv=UV_OLED)
    # Mini dark angled riser stand underneath OLED
    p5.add_box((0.028, 0.016, 0.014), center=(0.082, 0.022, bb_z + 0.007), rot=(0, 0, -0.18),
               mat="Mat_Ollie_Polymer_Hardware", uv=UV_PBT_DARK)

    # 7 Colorful 3D Jumper Wire Arcs arching cleanly across breadboard & to OLED!
    wires = [
        (Vector((mcu_x + 0.014, bb_y - 0.016, bb_top)), Vector((bb_x + 0.006, bb_y - 0.014, bb_top)), 0.022, UV_WIRE_RED),
        (Vector((mcu_x + 0.019, bb_y - 0.016, bb_top)), Vector((bb_x + 0.014, bb_y - 0.014, bb_top)), 0.026, UV_WIRE_YEL),
        (Vector((mcu_x + 0.006, bb_y + 0.016, bb_top)), Vector((bb_x + 0.044, bb_y + 0.014, bb_top)), 0.030, UV_WIRE_GRN),
        (Vector((mcu_x + 0.018, bb_y + 0.016, bb_top)), Vector((bb_x + 0.052, bb_y + 0.014, bb_top)), 0.025, UV_ESD_BLU),
        (Vector((bb_x + 0.020, bb_y - 0.016, bb_top)), Vector((bb_x + 0.046, bb_y - 0.016, bb_top)), 0.019, UV_LATCH_AM),
        (Vector((bb_x + 0.054, bb_y - 0.012, bb_top)), Vector((0.072, 0.018, bb_z + 0.014)), 0.024, UV_WIRE_WHT),
        (Vector((bb_x + 0.058, bb_y + 0.004, bb_top)), Vector((0.076, 0.022, bb_z + 0.014)), 0.027, UV_WIRE_RED),
    ]
    for pA, pB, arc_h, w_uv in wires:
        pts = []
        for si in range(9):
            t = si / 8.0
            pt = pA.lerp(pB, t)
            pt.z += math.sin(t * math.pi) * arc_h
            pts.append(pt)
        p5.add_tube(pts, radius=0.0012, segs=5, mat="Mat_Ollie_Polymer_Hardware", uv=w_uv)

    # Precision Brushed Stainless-Steel Fine-Tip ESD Tweezers resting diagonally in front!
    tw_center = Vector((0.032, -0.054, 0.006))
    tw_rot = (0.0, 0.0, 0.34)
    # Two converging tapered stainless-steel blades joined at the rear
    for side_tw in (-1, 1):
        pts_tw = [
            Vector((-0.062, 0.0, 0.0)),
            Vector((-0.020, side_tw * 0.0055, 0.001)),
            Vector((0.028, side_tw * 0.0048, 0.001)),
            Vector((0.064, side_tw * 0.0012, -0.001)),
        ]
        rot_m = Matrix.Translation(tw_center) @ Euler(tw_rot, "XYZ").to_matrix().to_4x4()
        p5.add_tube([rot_m @ p for p in pts_tw], radius=0.0018, segs=6,
                    mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)

    _, t5 = p5.finish(flush_z_min=True)
    total_tris += t5

    # ==========================================================================
    # PROP 6: Caddy_HoodieAndPartsCase
    # Resting flush y_min = 0.0 on South-wall low bench at (caddy_cx, caddy_top_y, in_z0 + 0.19)
    # Left: Neatly folded heather-gray pullover hoodie | Right: Clear-lid SMD organizer case!
    # ==========================================================================
    p6 = PropBuilder("Caddy_HoodieAndPartsCase")

    # --- LEFT (-X = -0.165): Sculpted Folded Heather-Gray Pullover Hoodie ---
    # Soft pillowed superellipsoid-like layered cloth mesh (organic folds, NOT a cube!)
    def add_soft_cloth_slab(cx, cy, z0, sx, sy, sz, nx=12, ny=10, nz=5, rot_z=0.0, crease_amp=0.004, tag_uv=False):
        ret = bmesh.ops.create_cube(p6.bm, size=1.0)
        bmesh.ops.subdivide_edges(p6.bm, edges=list({e for v in ret["verts"] for e in v.link_edges}), cuts=4, use_grid_fill=True)
        # Re-gather all vertices created in this sub-body by taking newest mesh island
        # Cleaner: build directly via parametric rounded superellipsoid grid!
        pass

    # Clean parametric soft folded garment mesh (zero messy bmesh islands!)
    def build_folded_pillow(cx, cy, z0, rx, ry, rz, seg_u=22, seg_v=12, rot_z=0.0, p_exp=0.45, wave_seed=0.0, v_min=0.02, v_max=0.98):
        rings = []
        rot_m = Matrix.Rotation(rot_z, 3, "Z")
        for iv in range(seg_v + 1):
            v = iv / seg_v
            phi = (v - 0.5) * math.pi  # -pi/2 (bottom) to +pi/2 (top)
            sp = math.sin(phi)
            cp = math.cos(phi)
            # Flat settled bottom, pillowy domed top!
            z_norm = (math.copysign(abs(sp) ** p_exp, sp) + 1.0) * 0.5
            if iv == 0:
                z_norm = 0.0
            r_xy = max(0.02, abs(cp) ** p_exp)
            ring = []
            for iu in range(seg_u):
                u = iu / seg_u
                theta = u * 2.0 * math.pi
                ct, st = math.cos(theta), math.sin(theta)
                # Rounded rectangle superellipse in XY
                lx = math.copysign(abs(ct) ** 0.42, ct) * rx * r_xy
                ly = math.copysign(abs(st) ** 0.42, st) * ry * r_xy
                lz = z_norm * rz
                # Gentle organic cloth fold ripples on upper surface
                if z_norm > 0.3:
                    lz += math.sin(lx * 34.0 + wave_seed) * 0.0028 * z_norm
                    lz += math.cos(ly * 26.0 - wave_seed) * 0.0022 * z_norm
                pt = rot_m @ Vector((lx, ly, lz)) + Vector((cx, cy, z0))
                uu = max(0.02, min(0.98, lx / (2 * rx) + 0.5))
                vv = v_min + max(0.0, min(1.0, ly / (2 * ry) + 0.5)) * (v_max - v_min)
                ring.append((p6.bm.verts.new(pt), uu, vv, z_norm))
            rings.append(ring)

        mi_h = MAT_IDX["Mat_Ollie_Textile_Hoodie"]
        for iv in range(seg_v):
            for iu in range(seg_u):
                inext = (iu + 1) % seg_u
                a, b, c, d = rings[iv][iu], rings[iv][inext], rings[iv + 1][inext], rings[iv + 1][iu]
                f = p6.bm.faces.new((a[0], b[0], c[0], d[0]))
                f.material_index = mi_h
                f.smooth = True
                for l, item in zip(f.loops, (a, b, c, d)):
                    l[p6.uv].uv = (item[1], item[2])

    hx_h = -0.168
    # Bottom folded torso body (0.30 x 0.25 x 0.056 m — carries ribbed hem + single woven Canadian flag tag!)
    build_folded_pillow(hx_h, 0.002, 0.0, 0.148, 0.122, 0.056, seg_u=18, seg_v=7, rot_z=-0.05, p_exp=0.42, wave_seed=0.4, v_min=0.02, v_max=0.98)
    # Upper folded sleeve/chest layer (pure heather-gray knit — zero duplicate hem/flag!)
    build_folded_pillow(hx_h + 0.004, -0.006, 0.044, 0.138, 0.106, 0.036, seg_u=16, seg_v=6, rot_z=-0.02, p_exp=0.48, wave_seed=2.1, v_min=0.30, v_max=0.96)
    # Rolled folded hood bolster tucked cleanly along back edge (+Y — pure heather knit!)
    build_folded_pillow(hx_h - 0.008, 0.068, 0.058, 0.112, 0.052, 0.036, seg_u=14, seg_v=5, rot_z=-0.06, p_exp=0.62, wave_seed=4.0, v_min=0.32, v_max=0.94)
    # Twin cream cotton hood drawstrings draping cleanly ON TOP of the front chest fold with metal aglets!
    for sd in (-1, 1):
        ds_pts = [
            Vector((hx_h + sd * 0.030, 0.028, 0.083)),
            Vector((hx_h + sd * 0.036 + 0.006, -0.014, 0.085)),
            Vector((hx_h + sd * 0.028 + 0.012, -0.064, 0.083)),
            Vector((hx_h + sd * 0.024 + 0.010, -0.098, 0.072)),
        ]
        p6.add_tube(ds_pts, radius=0.0026, segs=5, mat="Mat_Ollie_Polymer_Hardware", uv=UV_WIRE_WHT)
        p6.add_cyl(0.0030, 0.0026, 0.012, segs=6, center=ds_pts[-1] + Vector((0, -0.005, -0.004)),
                   rot=(0.85, 0, 0), mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)

    # --- RIGHT (+X = +0.165): Clear-Lid Partitioned SMD Component Organizer Case ---
    ox, oy = 0.165, -0.005
    orot = (0.0, 0.0, 0.09)
    omat = Matrix.Translation(Vector((ox, oy, 0.0))) @ Euler(orot, "XYZ").to_matrix().to_4x4()
    ow, od, oh_base = 0.254, 0.190, 0.038
    wall_t = 0.006

    def add_case_box(sz, c_loc, mat="Mat_Ollie_Polymer_Hardware", uv=UV_CASE_DK, bevel=0.0, top_uv=None, top_mat=None):
        p6.add_box(sz, center=omat @ Vector(c_loc), rot=orot, mat=mat, uv=uv, bevel=bevel, top_uv=top_uv, top_mat=top_mat)

    # Bottom tray floor with crisp 2K sorted SMD compartment bed printed inside!
    add_case_box((ow, od, 0.007), (0, 0, 0.0035), mat="Mat_Ollie_Polymer_Hardware", uv=UV_CASE_DK,
                 top_uv=UV_SMD_TRAY, top_mat="Mat_Ollie_Atlas_Matte")
    # 4 outer perimeter walls
    add_case_box((ow, wall_t, oh_base), (0, -od * 0.5 + wall_t * 0.5, oh_base * 0.5), bevel=0.001)
    add_case_box((ow, wall_t, oh_base), (0, od * 0.5 - wall_t * 0.5, oh_base * 0.5), bevel=0.001)
    add_case_box((wall_t, od - wall_t * 2, oh_base), (-ow * 0.5 + wall_t * 0.5, 0, oh_base * 0.5), bevel=0.001)
    add_case_box((wall_t, od - wall_t * 2, oh_base), (ow * 0.5 - wall_t * 0.5, 0, oh_base * 0.5), bevel=0.001)

    # Real 3D interior 4x3 partition divider walls!
    for ix in (-0.060, 0.0, 0.060):
        add_case_box((0.003, od - 0.014, oh_base - 0.008), (ix, 0, 0.007 + (oh_base - 0.008) * 0.5), uv=UV_PBT_DARK)
    for iy in (-0.030, 0.030):
        add_case_box((ow - 0.014, 0.003, oh_base - 0.008), (0, iy, 0.007 + (oh_base - 0.008) * 0.5), uv=UV_PBT_DARK)

    # Real 3D miniature hardware/SMD clusters sitting visibly inside compartments under clear lid!
    comp_parts = [
        (-0.090,  0.060, UV_BRASS,    "Mat_Ollie_Metal_Machined"),
        (-0.030,  0.060, UV_TI,       "Mat_Ollie_Metal_Machined"),
        ( 0.030,  0.060, UV_ALU,      "Mat_Ollie_Metal_Machined"),
        ( 0.090,  0.060, UV_BRASS,    "Mat_Ollie_Metal_Machined"),
        (-0.090,  0.000, UV_WIRE_WHT, "Mat_Ollie_Polymer_Hardware"),
        (-0.030,  0.000, UV_WIRE_GRN, "Mat_Ollie_Polymer_Hardware"),
        ( 0.030,  0.000, UV_LATCH_AM, "Mat_Ollie_Polymer_Hardware"),
        ( 0.090,  0.000, UV_WIRE_RED, "Mat_Ollie_Polymer_Hardware"),
        (-0.090, -0.060, UV_WIRE_YEL, "Mat_Ollie_Polymer_Hardware"),
        (-0.030, -0.060, UV_RUBBER,   "Mat_Ollie_Polymer_Hardware"),
        ( 0.030, -0.060, UV_ESD_BLU,  "Mat_Ollie_Polymer_Hardware"),
        ( 0.090, -0.060, UV_PBT_DARK, "Mat_Ollie_Polymer_Hardware"),
    ]
    for cx_p, cy_p, p_uv, p_mat in comp_parts:
        for dx_o, dy_o, sz_o in [(-0.013, -0.007, 0.016), (0.009, 0.007, 0.015), (0.001, -0.011, 0.013)]:
            add_case_box((0.016, 0.011, sz_o), (cx_p + dx_o, cy_p + dy_o, 0.007 + sz_o * 0.5), mat=p_mat, uv=p_uv)

    # Twin bright amber-orange snap latches + molded front carry grip on front (-Y)!
    for sx in (-0.072, 0.072):
        add_case_box((0.030, 0.012, 0.028), (sx, -od * 0.5 - 0.004, oh_base - 0.006),
                     mat="Mat_Ollie_Polymer_Hardware", uv=UV_LATCH_AM, bevel=0.0015)
    add_case_box((0.068, 0.014, 0.012), (0.0, -od * 0.5 - 0.009, 0.016),
                 mat="Mat_Ollie_Polymer_Hardware", uv=UV_CASE_DK, bevel=0.002)

    # Molded clear-lid outer rim collar (thin dark-gray gasket edge around lid)
    add_case_box((ow + 0.004, 0.005, 0.009), (0, -od * 0.5, oh_base + 0.003), uv=UV_CASE_DK)
    add_case_box((ow + 0.004, 0.005, 0.009), (0, od * 0.5, oh_base + 0.003), uv=UV_CASE_DK)
    add_case_box((0.005, od, 0.009), (-ow * 0.5, 0, oh_base + 0.003), uv=UV_CASE_DK)
    add_case_box((0.005, od, 0.009), (ow * 0.5, 0, oh_base + 0.003), uv=UV_CASE_DK)

    obj_p6, t6 = p6.finish(flush_z_min=True)
    total_tris += t6

    # Separate non-shadow-casting crystal-clear polycarbonate lid pane parented cleanly to Caddy_HoodieAndPartsCase!
    p6_lid = PropBuilder("SMD_ClearLid")
    p6_lid.add_box((ow - 0.004, od - 0.004, 0.0025), center=omat @ Vector((0, 0, oh_base + 0.0068)), rot=orot,
                   mat="Mat_Ollie_Clear_Polycarb", uv=(0.0, 0.0, 1.0, 1.0))
    obj_lid, t6_lid = p6_lid.finish(flush_z_min=False)
    obj_lid.parent = obj_p6
    total_tris += t6_lid

    # ==========================================================================
    # PROP 7: ShelfTop_xEMUWristRingAndRadio
    # Resting flush y_min = 0.0 on bookcase top at (shelf_cx, ftop + 1.90, in_z0 + 0.19)
    # Left: Machined titanium xEMU wrist-bearing ring trophy | Right: Retro cassette BT speaker!
    # ==========================================================================
    p7 = PropBuilder("ShelfTop_xEMUWristRingAndRadio")

    # --- LEFT (-X = -0.165): Spare Machined-Titanium xEMU Glove Disconnect Wrist-Bearing Ring ---
    wx, wy = -0.165, 0.006
    wrot = (0.0, 0.0, -0.24)  # Proud museum-trophy display angle facing room!
    wmat = Matrix.Translation(Vector((wx, wy, 0.0))) @ Euler(wrot, "XYZ").to_matrix().to_4x4()

    # Matte-black anodized aluminum display plinth + front brass trophy plaque ("xEMU-WR04 // FLIGHT SPARE")
    p7.add_box((0.140, 0.094, 0.018), center=wmat @ Vector((0, 0, 0.009)), rot=wrot,
               mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.0025)
    p7.add_quad_front(0.106, 0.012, center=wmat @ Vector((0, -0.0478, 0.009)), rot=wrot,
                      mat="Mat_Ollie_Metal_Machined", uv=UV_PLAQUE)
    # Twin sculpted display cradle uprights holding the wrist ring
    for sx in (-0.044, 0.044):
        p7.add_box((0.014, 0.036, 0.048), center=wmat @ Vector((sx, 0.0, 0.036)), rot=wrot,
                   mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.0015)

    # Precision Machined-Titanium xEMU Wrist-Bearing Ring (lathed profile around local ring axis!)
    ring_c = wmat @ Vector((0.0, 0.0, 0.106))
    ring_euler = Euler((math.pi * 0.5 - 0.04, 0.0, -0.24), "XYZ")  # Crisp upright display angle — zero specular bloom!
    ring_mat = Matrix.Translation(ring_c) @ ring_euler.to_matrix().to_4x4()

    # Lathe cross-section profile (radius, axial_y) forming authentic NASA Series-5000 double-flange raceway!
    profile = [
        (0.056, -0.022), (0.070, -0.022), (0.072, -0.012),
        (0.078, -0.010), (0.078, -0.002), (0.073,  0.000),
        (0.073,  0.006), (0.079,  0.008), (0.079,  0.016),
        (0.070,  0.022), (0.056,  0.022), (0.058,  0.000),
    ]
    n_seg = 24
    n_prof = len(profile)
    lathe_rings = []
    for si in range(n_seg):
        ang = (si / n_seg) * 2.0 * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        pr = []
        for rad, ax in profile:
            co = ring_mat @ Vector((rad * ca, rad * sa, ax))
            pr.append(p7.bm.verts.new(co))
        lathe_rings.append(pr)

    u0_ti, v0_ti, u1_ti, v1_ti = UV_TI
    u_ti_c, v_ti_c = (u0_ti + u1_ti) * 0.5, (v0_ti + v1_ti) * 0.5
    u0_gm, v0_gm, u1_gm, v1_gm = UV_GUNMETAL
    u_gm_c, v_gm_c = (u0_gm + u1_gm) * 0.5, (v0_gm + v1_gm) * 0.5
    for si in range(n_seg):
        snext = (si + 1) % n_seg
        for pi in range(n_prof):
            pnext = (pi + 1) % n_prof
            f = p7.bm.faces.new((
                lathe_rings[si][pi], lathe_rings[snext][pi],
                lathe_rings[snext][pnext], lathe_rings[si][pnext],
            ))
            f.material_index = MAT_IDX["Mat_Ollie_Metal_Machined"]
            # Sharp machined flange steps (flat shaded axial faces, smooth curved raceways!)
            f.smooth = (pi in (3, 5, 7, 10, 11))
            # Dark gunmetal recessed center groove & inner ball-bearing collar for unmistakable aerospace contrast!
            use_gm = (pi in (5, 10, 11))
            uv_pt = (u_gm_c, v_gm_c) if use_gm else (u_ti_c, v_ti_c)
            for l in f.loops:
                l[p7.uv].uv = uv_pt

    # Dark Viton pressure O-ring seated prominently on FRONT face seal channel (+Z in ring_mat -> -Y facing room!)
    or_pts = [ring_mat @ Vector((0.063 * math.cos(a), 0.063 * math.sin(a), 0.0228))
              for a in [(i / 24.0) * 2.0 * math.pi for i in range(25)]]
    p7.add_tube(or_pts, radius=0.0036, segs=6, mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER, cap_ends=False)
    # 8 recessed dark titanium socket-head bolts around the FRONT flange face!
    for bi in range(8):
        ang = (bi / 8.0) * 2.0 * math.pi + math.pi / 8.0
        p7.add_cyl(0.0032, 0.0032, 0.004, segs=6,
                   center=ring_mat @ Vector((0.0725 * math.cos(ang), 0.0725 * math.sin(ang), 0.0215)),
                   rot=(ring_euler.x, ring_euler.y, ring_euler.z),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL)

    # 8 Radial machined bayonet locking cam lugs around the flange
    for li in range(8):
        ang = (li / 8.0) * 2.0 * math.pi
        lug_local = Vector((0.078 * math.cos(ang), 0.078 * math.sin(ang), -0.006))
        p7.add_box((0.011, 0.011, 0.010), center=ring_mat @ lug_local,
                   rot=(ring_euler.x, ring_euler.y, ring_euler.z),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.001)

    # Iconic Red-Anodized Safety-Lock Release Latch Tab on upper-right rim!
    lat_ang = math.radians(48)
    lat_local = Vector((0.082 * math.cos(lat_ang), 0.082 * math.sin(lat_ang), 0.011))
    p7.add_box((0.022, 0.015, 0.015), center=ring_mat @ lat_local,
               rot=(ring_euler.x, ring_euler.y, ring_euler.z),
               mat="Mat_Ollie_Metal_Machined", uv=UV_ANOD_RED, bevel=0.002)

    # --- RIGHT (+X = +0.160): Retro Cassette-Style Portable Bluetooth Speaker ---
    rx, ry = 0.160, -0.004
    rrot = (0.0, 0.0, 0.20)
    rmat = Matrix.Translation(Vector((rx, ry, 0.0))) @ Euler(rrot, "XYZ").to_matrix().to_4x4()
    rw, rd, rh = 0.236, 0.084, 0.132

    def add_rad_box(sz, c_loc, mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.0, front_uv=None, front_mat=None):
        p7.add_box(sz, center=rmat @ Vector(c_loc), rot=rrot, mat=mat, uv=uv, bevel=bevel,
                   front_uv=front_uv, front_mat=front_mat)

    # 4 low rubber feet (z = 0..0.005)
    for sx in (-0.095, 0.095):
        for sy in (-0.028, 0.028):
            p7.add_cyl(0.008, 0.009, 0.005, segs=8, center=rmat @ Vector((sx, sy, 0.0025)),
                       mat="Mat_Ollie_Polymer_Hardware", uv=UV_RUBBER)

    # Main brushed-aluminum / gunmetal boombox chassis + warm walnut side end-cheeks!
    add_rad_box((rw - 0.020, rd, rh), (0, 0, 0.005 + rh * 0.5),
                mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.003)
    # Brushed silver front aluminum fascia panel
    add_rad_box((rw - 0.022, 0.008, rh - 0.008), (0, -rd * 0.5 - 0.002, 0.005 + rh * 0.5),
                mat="Mat_Ollie_Metal_Machined", uv=UV_ALU, bevel=0.0015)
    # Warm walnut side cheeks (classic vintage hi-fi charm!)
    for sx in (-1, 1):
        add_rad_box((0.013, rd + 0.004, rh + 0.002), (sx * (rw * 0.5 - 0.0065), 0, 0.005 + rh * 0.5),
                    mat="Mat_Ollie_Polymer_Hardware", uv=UV_WALNUT, bevel=0.002)

    # Upper Warm-Amber Backlit Tuning / BT Dial Strip (emissive!)
    p7.add_quad_front(0.184, 0.028, center=rmat @ Vector((0, -rd * 0.5 - 0.0066, 0.005 + rh - 0.022)),
                      rot=rrot, mat="Mat_Ollie_Emissive_Displays", uv=UV_RAD_DIAL)
    # Chrome bezel trim around dial
    add_rad_box((0.190, 0.004, 0.003), (0, -rd * 0.5 - 0.006, 0.005 + rh - 0.007), uv=UV_TI)
    add_rad_box((0.190, 0.004, 0.003), (0, -rd * 0.5 - 0.006, 0.005 + rh - 0.037), uv=UV_TI)

    # Twin Circular Perforated Speaker Grilles (Left & Right) with Brushed Chrome Trim Rings!
    for sx in (-0.068, 0.068):
        gc = rmat @ Vector((sx, -rd * 0.5 - 0.006, 0.050))
        # Chrome trim bezel cylinder
        p7.add_cyl(0.037, 0.037, 0.006, segs=20, center=gc, rot=(math.pi * 0.5, 0, rrot[2]),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_TI)
        # Perforated dark speaker grille disc
        p7.add_quad_front(0.062, 0.062, center=rmat @ Vector((sx, -rd * 0.5 - 0.0094, 0.050)),
                          rot=rrot, mat="Mat_Ollie_Metal_Machined", uv=UV_SPK_GRIL)
        # Subtle center dust-cap dome glint
        p7.add_cyl(0.011, 0.007, 0.003, segs=12, center=rmat @ Vector((sx, -rd * 0.5 - 0.010, 0.050)),
                   rot=(math.pi * 0.5, 0, rrot[2]), mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL)

    # Center Cassette Tape Deck Bay ("OLLIE'S ARCADIA MIX // 90") + Clear Window!
    add_rad_box((0.064, 0.008, 0.044), (0, -rd * 0.5 - 0.004, 0.050),
                mat="Mat_Ollie_Metal_Machined", uv=UV_GUNMETAL, bevel=0.001)
    # Cassette tape label face inside deck
    p7.add_quad_front(0.054, 0.034, center=rmat @ Vector((0, -rd * 0.5 - 0.0084, 0.050)),
                      rot=rrot, mat="Mat_Ollie_Atlas_Matte", uv=UV_CASS_LBL)
    # Twin visible cassette tape reels behind clear window
    for sx_r in (-0.013, 0.013):
        p7.add_cyl(0.0065, 0.0065, 0.003, segs=10, center=rmat @ Vector((sx_r, -rd * 0.5 - 0.0092, 0.048)),
                   rot=(math.pi * 0.5, 0, rrot[2]), mat="Mat_Ollie_Polymer_Hardware", uv=UV_WIRE_WHT)
    # Clear polycarbonate cassette deck door window
    add_rad_box((0.060, 0.003, 0.040), (0, -rd * 0.5 - 0.011, 0.050),
                mat="Mat_Ollie_Clear_Polycarb", uv=(0.0, 0.0, 1.0, 1.0))

    # Top tactile transport keys (Play/Pause/FF/REW/Eject) + brass tuning knob on right!
    for ki in range(5):
        kx = -0.054 + ki * 0.018
        add_rad_box((0.013, 0.014, 0.008), (kx, -0.010, 0.005 + rh + 0.004),
                    mat="Mat_Ollie_Metal_Machined", uv=UV_ALU if ki != 0 else UV_ANOD_RED, bevel=0.001)
    # Knurled volume & tone knobs on top-right
    for kx_k in (0.052, 0.078):
        p7.add_cyl(0.009, 0.0085, 0.012, segs=12, center=rmat @ Vector((kx_k, -0.010, 0.005 + rh + 0.006)),
                   mat="Mat_Ollie_Metal_Machined", uv=UV_BRASS)

    # Brushed chrome top carry handle arching cleanly across top
    h_pts = [
        rmat @ Vector((-0.088, 0.008, 0.005 + rh)),
        rmat @ Vector((-0.088, 0.014, 0.005 + rh + 0.036)),
        rmat @ Vector((0.088, 0.014, 0.005 + rh + 0.036)),
        rmat @ Vector((0.088, 0.008, 0.005 + rh)),
    ]
    p7.add_tube(h_pts, radius=0.0042, segs=7, mat="Mat_Ollie_Metal_Machined", uv=UV_TI)

    # Slim chrome telescoping antenna angled jauntily at back-left
    ant_a = rmat @ Vector((-0.088, 0.032, 0.005 + rh))
    ant_b = rmat @ Vector((-0.145, 0.044, 0.005 + rh + 0.135))
    p7.add_tube([ant_a, ant_b], radius=0.0020, segs=6, mat="Mat_Ollie_Metal_Machined", uv=UV_ALU)
    p7.add_cyl(0.0035, 0.0035, 0.006, segs=8, center=ant_b, mat="Mat_Ollie_Metal_Machined", uv=UV_TI)

    _, t7 = p7.finish(flush_z_min=True)
    total_tris += t7

    # ==========================================================================
    # BUDGET ASSERTION & GLB EXPORT
    # ==========================================================================
    mat_count = len(bpy.data.materials)
    light_count = len([o for o in bpy.data.objects if o.type == "LIGHT"])
    print("=" * 72)
    print(f"H3 B4 OLLIE BUDGET REPORT: tris={total_tris} / {MAX_TRIS} | mats={mat_count} / {MAX_MATS} | lights={light_count}")
    print("=" * 72)
    assert total_tris <= MAX_TRIS, f"BUDGET EXCEEDED: {total_tris} > {MAX_TRIS} tris!"
    assert mat_count <= MAX_MATS, f"MATERIAL BUDGET EXCEEDED: {mat_count} > {MAX_MATS} materials!"
    assert light_count == 0, f"ZERO LIGHTS RULE VIOLATED: {light_count} lights!"

    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_lights=False,
        export_cameras=False,
    )
    size_kb = OUT_GLB.stat().st_size / 1024.0
    print(f"[SUCCESS] Exported {OUT_GLB} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    if "--gen-textures" in sys.argv:
        idx = sys.argv.index("--gen-textures")
        _generate_all_textures(Path(sys.argv[idx + 1]))
    else:
        _build_in_blender()
