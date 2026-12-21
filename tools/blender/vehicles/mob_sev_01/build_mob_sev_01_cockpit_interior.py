"""
MOB-SEV-01 — Pressurized Mars Rover Cockpit Interior ("MERIDIAN // SEV-1")
Pure Blender 5.3.1 Procedural BMesh Modeler + 2K Procedural PBR/MFD Atlas Exporter.

Produces:
  - game/assets/vehicles/mob_sev_01_cockpit_interior.glb
      * <= 22,000 tris, <= 6 packed PBR materials, ZERO lights in GLB
      * Millimeter-matched to mob_sev_01.glb (+X Port/Left, +Y Up, +Z Forward)
      * Designed for seated starboard passenger eye @ (-0.46, 2.02, 1.05), near=0.05, fov=72 deg
      * Open crystal-clear multi-pane NASA MMSEV wrap-around panoramic windshields +
        downward chin footwell viewports (clear view of spinning front Ti wheels & Mars regolith!) +
        cut-out side bubble viewports + rear twin NASA Z-2/xEMU suitport hatches!

Usage:
  blender --background --python tools/blender/vehicles/mob_sev_01/build_mob_sev_01_cockpit_interior.py
  (Automatically invokes `py -3 <this_script> --render-mfd-atlas <tex_dir>` for PIL 2K MFD art.)
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[4]
OUT_GLB = REPO_ROOT / "game" / "assets" / "vehicles" / "mob_sev_01_cockpit_interior.glb"
SCRATCH_TEX_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\118606a2-7d4e-4796-97c5-8e7147bc6765\scratch\sev1_cockpit_tex"
)


# ===========================================================================
# PART A: PURE-PYTHON PIL 2K PROCEDURAL MFD / ANNUNCIATOR / CHECKLIST ATLAS
# ===========================================================================
def render_mfd_atlas_pngs(tex_dir: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    tex_dir.mkdir(parents=True, exist_ok=True)
    W, H = 2048, 2048

    alb = Image.new("RGBA", (W, H), (14, 18, 24, 255))
    emi = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    da = ImageDraw.Draw(alb)
    de = ImageDraw.Draw(emi)

    def load_font(name: str, size: int):
        p = Path(r"C:\Windows\Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
        return ImageFont.load_default()

    f_title = load_font("bahnschrift.ttf", 40)
    f_h2 = load_font("bahnschrift.ttf", 30)
    f_h3 = load_font("consolab.ttf", 26)
    f_mono_b = load_font("consolab.ttf", 24)
    f_mono = load_font("consola.ttf", 21)
    f_small = load_font("consolab.ttf", 18)
    f_tiny = load_font("consola.ttf", 16)
    f_big = load_font("bahnschrift.ttf", 46)

    # Palette (crisp high-contrast NASA glass cockpit — tuned for ACES Filmic!)
    C_BG = (9, 15, 22, 255)
    C_PANEL = (16, 26, 38, 255)
    C_BORDER = (52, 138, 172, 255)
    C_CYAN = (102, 224, 248, 255)
    C_TEAL = (64, 212, 178, 255)
    C_GREEN = (96, 238, 146, 255)
    C_AMBER = (248, 184, 78, 255)
    C_ORANGE = (240, 128, 52, 255)
    C_WHITE = (236, 244, 250, 255)
    C_DIM = (132, 162, 184, 255)
    C_GRID = (24, 48, 66, 255)

    def both_rect(box, fill=None, outline=None, width=1, emi_scale=1.0):
        da.rectangle(box, fill=fill, outline=outline, width=width)
        if emi_scale > 0.0:
            ef = tuple(int(c * emi_scale) for c in fill[:3]) + (255,) if fill else None
            eo = tuple(int(c * emi_scale) for c in outline[:3]) + (255,) if outline else None
            de.rectangle(box, fill=ef, outline=eo, width=width)

    def both_rrect(box, radius=8, fill=None, outline=None, width=1, emi_scale=1.0):
        da.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
        if emi_scale > 0.0:
            ef = tuple(int(c * emi_scale) for c in fill[:3]) + (255,) if fill else None
            eo = tuple(int(c * emi_scale) for c in outline[:3]) + (255,) if outline else None
            de.rounded_rectangle(box, radius=radius, fill=ef, outline=eo, width=width)

    def both_text(xy, txt, font, fill, emi_scale=1.0):
        da.text(xy, txt, font=font, fill=fill)
        if emi_scale > 0.0:
            ef = tuple(int(c * emi_scale) for c in fill[:3]) + (255,)
            de.text(xy, txt, font=font, fill=ef)

    def both_line(pts, fill, width=2, emi_scale=1.0):
        da.line(pts, fill=fill, width=width)
        if emi_scale > 0.0:
            ef = tuple(int(c * emi_scale) for c in fill[:3]) + (255,)
            de.line(pts, fill=ef, width=width)

    def both_ellipse(box, fill=None, outline=None, width=2, emi_scale=1.0):
        da.ellipse(box, fill=fill, outline=outline, width=width)
        if emi_scale > 0.0:
            ef = tuple(int(c * emi_scale) for c in fill[:3]) + (255,) if fill else None
            eo = tuple(int(c * emi_scale) for c in outline[:3]) + (255,) if outline else None
            de.ellipse(box, fill=ef, outline=eo, width=width)

    # =========================================================================
    # REGION 1 (TOP-LEFT: x=0..1024, y=0..640)
    # MFD 1: PRIMARY FLIGHT & VEHICLE TELEMETRY — "MERIDIAN // MOB-SEV-01"
    # =========================================================================
    both_rect([8, 8, 1016, 632], fill=C_BG, outline=C_BORDER, width=4, emi_scale=0.55)
    both_rect([12, 12, 1012, 86], fill=(18, 42, 60, 255), outline=C_CYAN, width=2, emi_scale=0.72)
    both_text((28, 26), "MERIDIAN // MOB-SEV-01", f_title, C_WHITE, 1.0)
    both_rrect([625, 22, 835, 74], radius=6, fill=(16, 68, 44, 255), outline=C_GREEN, width=2, emi_scale=0.90)
    both_text((642, 35), "CABIN NOMINAL", f_mono_b, C_GREEN, 1.0)
    both_text((852, 34), "SOL 001", f_h3, C_AMBER, 1.0)

    # Left Card: ECLSS Cabin Atmosphere
    both_rrect([22, 102, 355, 420], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.55)
    both_text((38, 114), "PRESSURIZED CABIN", f_h3, C_CYAN, 1.0)
    both_line([(36, 148), (340, 148)], C_BORDER, 2, 0.7)
    both_text((38, 162), "CABIN 101.3 kPa", f_h2, C_GREEN, 1.0)
    both_text((38, 206), "O2 21%  ·  CO2 0.04%", f_mono_b, C_WHITE, 1.0)
    both_text((38, 244), "TEMP 21.4 C · RH 42%", f_mono, C_DIM, 0.9)
    both_text((38, 276), "SUITPORT 1/2: SEALED", f_mono, C_TEAL, 0.95)
    # Bar gauges
    for gy, lbl, pct, col in (
        (316, "P_CAB", 0.92, C_GREEN),
        (352, "O2_PP", 0.88, C_CYAN),
        (386, "SCRUB", 0.96, C_TEAL),
    ):
        both_text((38, gy), lbl, f_small, C_DIM, 0.85)
        both_rect([116, gy + 3, 334, gy + 21], fill=(10, 18, 26, 255), outline=C_GRID, width=1, emi_scale=0.5)
        both_rect([118, gy + 5, int(118 + 214 * pct), gy + 19], fill=col, emi_scale=0.95)

    # Center Card: 6WD Chassis Schematic & Heading
    both_rrect([370, 102, 668, 420], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.55)
    both_text((386, 114), "6WD EV DRIVE", f_h3, C_CYAN, 1.0)
    both_line([(384, 148), (654, 148)], C_BORDER, 2, 0.7)
    # Top-down SEV-1 chassis outline
    both_rrect([464, 178, 574, 344], radius=18, fill=(14, 30, 44, 255), outline=C_CYAN, width=3, emi_scale=0.85)
    both_line([(480, 210), (558, 210)], C_TEAL, 2, 0.9)
    both_text((488, 245), "SEV-1", f_h3, C_WHITE, 1.0)
    # 6 wheels
    for wy in (192, 252, 312):
        for wx in (424, 588):
            both_rrect([wx, wy, wx + 26, wy + 36], radius=4, fill=(22, 74, 48, 255), outline=C_GREEN, width=2, emi_scale=0.95)
            both_line([(wx + 26 if wx < 500 else wx, wy + 18), (464 if wx < 500 else 574, wy + 18)], C_CYAN, 2, 0.8)
    both_text((388, 366), "HDG 232 SW · ACTIVE 6WD", f_small, C_GREEN, 1.0)
    both_text((388, 392), "SUSPENSION: LEVEL NOM", f_small, C_DIM, 0.85)

    # Right Card: 120 kWh LFP Battery Pack
    both_rrect([684, 102, 1002, 420], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.55)
    both_text((700, 114), "EV POWER PACK", f_h3, C_CYAN, 1.0)
    both_line([(698, 148), (988, 148)], C_BORDER, 2, 0.7)
    both_text((700, 162), "120 kWh LFP", f_h2, C_WHITE, 1.0)
    both_text((700, 206), "SOC: 94%", f_big, C_GREEN, 1.0)
    # 10-segment battery bar
    for bi in range(10):
        bx0 = 702 + bi * 28
        bcol = C_GREEN if bi < 9 else (34, 54, 46, 255)
        both_rect([bx0, 266, bx0 + 22, 304], fill=bcol, outline=C_BORDER, width=1, emi_scale=0.92 if bi < 9 else 0.4)
    both_text((700, 322), "BUS: 504 V  ·  +18.4 kW", f_mono, C_WHITE, 0.95)
    both_text((700, 354), "PACK TEMP: +16.2 C", f_mono, C_TEAL, 0.95)
    both_text((700, 386), "EST RANGE: 118 km", f_mono, C_AMBER, 0.95)

    # Bottom Telemetry Banner on MFD 1
    both_rrect([22, 438, 1002, 616], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.55)
    both_text((40, 452), "CABIN 101.3 kPa · O2 21% · CO2 0.04%  |  6WD EV DRIVE · 120 kWh LFP 94%", f_mono_b, C_CYAN, 1.0)
    both_line([(36, 488), (988, 488)], C_GRID, 2, 0.7)
    for idx, (lbl, val, col) in enumerate([
        ("TORQUE", "1.8 kNm", C_WHITE),
        ("CRUISE", "AUTOPILOT", C_GREEN),
        ("RADIATOR", "Z-93 OK", C_TEAL),
        ("HAZCAM", "4/4 CLEAR", C_GREEN),
        ("COMMS", "UHF LINK", C_AMBER),
    ]):
        cx = 40 + idx * 190
        both_text((cx, 506), lbl, f_small, C_DIM, 0.85)
        both_text((cx, 534), val, f_h3, col, 1.0)
        both_rrect([cx, 574, cx + 150, 594], radius=4, fill=(14, 46, 36, 255), outline=col, width=1, emi_scale=0.8)

    # =========================================================================
    # REGION 2 (TOP-RIGHT: x=1024..2048, y=0..640)
    # MFD 2: ARCADIA PLANITIA TACTICAL NAVIGATION MAP
    # =========================================================================
    ox = 1024
    both_rect([ox + 8, 8, ox + 1016, 632], fill=(7, 13, 20, 255), outline=C_BORDER, width=4, emi_scale=0.55)
    both_rect([ox + 12, 12, ox + 1012, 82], fill=(16, 38, 56, 255), outline=C_CYAN, width=2, emi_scale=0.72)
    both_text((ox + 26, 28), "PAD 2 SHIP-05  ->  HAB 2 ARCADIA OUTPOST", f_h2, C_WHITE, 1.0)
    both_text((ox + 805, 32), "ARCADIA NAV", f_h3, C_CYAN, 1.0)

    # Tactical coordinate grid
    map_box = [ox + 24, 96, ox + 1000, 548]
    both_rect(map_box, fill=(8, 17, 26, 255), outline=C_BORDER, width=2, emi_scale=0.45)
    for gx in range(ox + 104, ox + 990, 96):
        both_line([(gx, 98), (gx, 546)], C_GRID, 1, 0.55)
    for gy in range(156, 540, 88):
        both_line([(ox + 26, gy), (ox + 998, gy)], C_GRID, 1, 0.55)

    # Subtle Arcadia topographic contour arcs
    for r_c in (140, 260, 390):
        da.arc([ox + 60 - r_c, 340 - r_c, ox + 60 + r_c, 340 + r_c], -65, 55, fill=(22, 46, 62, 255), width=2)
        de.arc([ox + 60 - r_c, 340 - r_c, ox + 60 + r_c, 340 + r_c], -65, 55, fill=(14, 30, 42, 255), width=2)

    # Landmarks scaled cleanly across map (East +X right -> Pad 2 right, Hab 2 left-bottom!)
    # Solar Carpet (4.60 ha) north-center (clean margin clear of PAD 1 label!)
    both_rrect([ox + 286, 122, ox + 544, 206], radius=6, fill=(18, 54, 78, 255), outline=C_CYAN, width=2, emi_scale=0.80)
    for sx_g in range(ox + 306, ox + 540, 28):
        both_line([(sx_g, 124), (sx_g, 204)], (34, 96, 132, 255), 1, 0.70)
    both_text((ox + 302, 154), "SOLAR CARPET 4.6 ha", f_small, C_CYAN, 1.0)

    # Sabatier ISRU Yard & Wellfield
    both_rrect([ox + 188, 238, ox + 362, 304], radius=6, fill=(38, 44, 24, 255), outline=C_AMBER, width=2, emi_scale=0.82)
    both_text((ox + 202, 260), "SABATIER DEPOT", f_small, C_AMBER, 1.0)

    # Pad 1 SHIP-04
    p1 = (ox + 662, 294)
    both_ellipse([p1[0] - 42, p1[1] - 42, p1[0] + 42, p1[1] + 42], fill=(28, 38, 48, 255), outline=C_DIM, width=2, emi_scale=0.65)
    both_ellipse([p1[0] - 12, p1[1] - 12, p1[0] + 12, p1[1] + 12], fill=C_AMBER, emi_scale=0.95)
    both_text((p1[0] - 64, p1[1] - 72), "PAD 1 SHIP-04", f_small, C_WHITE, 0.95)

    # Pad 2 SHIP-05 (Origin)
    p2 = (ox + 885, 290)
    both_ellipse([p2[0] - 46, p2[1] - 46, p2[0] + 46, p2[1] + 46], fill=(42, 34, 20, 255), outline=C_ORANGE, width=3, emi_scale=0.88)
    both_ellipse([p2[0] - 14, p2[1] - 14, p2[0] + 14, p2[1] + 14], fill=C_ORANGE, emi_scale=1.0)
    both_text((p2[0] - 82, p2[1] - 76), "PAD 2 SHIP-05", f_small, C_AMBER, 1.0)

    # Block 1 & Block 2 Outpost (H1/H2/H3 + H4/H5/H6)
    for hx, hy, lbl, is_h2 in [
        (ox + 90, 466, "H1", False),
        (ox + 162, 466, "H2", True),
        (ox + 234, 466, "H3", False),
        (ox + 90, 386, "H4", False),
        (ox + 162, 386, "H5", False),
        (ox + 234, 386, "H6", False),
    ]:
        fc = (22, 92, 58, 255) if is_h2 else (24, 46, 62, 255)
        oc = C_GREEN if is_h2 else C_CYAN
        both_rrect([hx - 28, hy - 18, hx + 28, hy + 18], radius=4, fill=fc, outline=oc, width=2, emi_scale=0.95 if is_h2 else 0.72)
        both_text((hx - 14, hy - 10), lbl, f_small, C_WHITE, 1.0)
    both_text((ox + 58, 496), "BLOCK 1 / BLOCK 2 · HAB 2", f_small, C_GREEN, 1.0)

    # Glowing Route Spline: Pad 2 pickup -> south of Pad 1 -> south of Sabatier -> North Ave -> Hab 2!
    route_pts = [
        (ox + 920, 348),
        (ox + 845, 388),
        (ox + 675, 404),
        (ox + 495, 388),
        (ox + 325, 398),
        (ox + 210, 424),
        (ox + 162, 444),
    ]
    both_line(route_pts, C_CYAN, width=6, emi_scale=1.0)
    for rp in route_pts[1:-1]:
        both_ellipse([rp[0] - 6, rp[1] - 6, rp[0] + 6, rp[1] + 6], fill=C_WHITE, outline=C_CYAN, width=2, emi_scale=1.0)

    # Live Rover Marker mid-route
    rv = (ox + 545, 392)
    both_ellipse([rv[0] - 18, rv[1] - 18, rv[0] + 18, rv[1] + 18], fill=(16, 86, 98, 255), outline=C_WHITE, width=3, emi_scale=1.0)
    both_text((rv[0] - 28, rv[1] + 24), "SEV-1", f_small, C_WHITE, 1.0)

    # North compass arrow
    both_text((ox + 946, 112), "N", f_h3, C_CYAN, 1.0)
    both_line([(ox + 955, 146), (ox + 955, 190)], C_CYAN, 3, 1.0)

    # Footer bar on Nav MFD
    both_rrect([ox + 24, 560, ox + 1000, 618], radius=6, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.6)
    both_text((ox + 42, 576), "SPLINE LOCK: OBSTACLE-FREE  ·  DIST 515 m  ·  DEST: HAB 2 AIRLOCK", f_mono_b, C_TEAL, 1.0)

    # =========================================================================
    # REGION 3 (MID-LEFT: x=0..1024, y=640..1280)
    # MFD 3: STARBOARD PASSENGER DISPLAY — "ARRIVAL SHUTTLE // AUTOPILOT ENGAGED"
    # =========================================================================
    oy = 640
    both_rect([8, oy + 8, 1016, oy + 632], fill=C_BG, outline=C_BORDER, width=4, emi_scale=0.55)
    both_rect([12, oy + 12, 1012, oy + 92], fill=(14, 56, 54, 255), outline=C_TEAL, width=2, emi_scale=0.84)
    both_text((28, oy + 32), "ARRIVAL SHUTTLE // AUTOPILOT ENGAGED", f_title, C_WHITE, 1.0)

    # Environment Telemetry Box
    both_rrect([24, oy + 112, 504, oy + 356], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.58)
    both_text((42, oy + 126), "ARCADIA EXTERIOR TELEMETRY", f_h3, C_AMBER, 1.0)
    both_line([(40, oy + 160), (488, oy + 160)], C_BORDER, 2, 0.7)
    both_text((42, oy + 178), "EXT: -61 C · 0.62 kPa", f_h2, C_WHITE, 1.0)
    both_text((42, oy + 228), "ATMOS: 95.3% CO2 (UNBREATHABLE)", f_mono, C_ORANGE, 0.95)
    both_text((42, oy + 264), "WIND : 4.2 m/s NW · DUST CLEAR", f_mono, C_CYAN, 0.95)
    both_text((42, oy + 300), "SOLAR: 542 W/m2 · VIS > 12 km", f_mono, C_DIM, 0.90)

    # Transfer Mission Brief Box
    both_rrect([522, oy + 112, 1000, oy + 356], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.58)
    both_text((540, oy + 126), "PASSENGER TRANSFER BRIEF", f_h3, C_CYAN, 1.0)
    both_line([(538, oy + 160), (984, oy + 160)], C_BORDER, 2, 0.7)
    both_text((540, oy + 178), "ORIGIN : PAD 2 (SHIP-05)", f_mono_b, C_WHITE, 1.0)
    both_text((540, oy + 216), "DEST   : HAB 2 AIRLOCK", f_mono_b, C_GREEN, 1.0)
    both_text((540, oy + 254), "CABIN  : 101.3 kPa SHIRT-SLEEVE", f_mono, C_TEAL, 0.95)
    both_text((540, oy + 292), "GUIDE  : DR. TESSA [UHF CH-1]", f_mono, C_AMBER, 0.95)
    both_text((540, oy + 324), "PLSS   : STANDBY · 100% O2", f_small, C_GREEN, 0.95)

    # Bottom Side-Profile Vehicle Status Banner
    both_rrect([24, oy + 374, 1000, oy + 614], radius=8, fill=C_PANEL, outline=C_BORDER, width=2, emi_scale=0.58)
    both_text((42, oy + 390), "MERIDIAN MOB-SEV-01 · PRESSURIZED SURFACE SHUTTLE", f_h3, C_CYAN, 1.0)
    # Stylized crisp vector side profile of SEV-1
    hull_poly = [
        (110, oy + 530), (110, oy + 448), (165, oy + 436),
        (430, oy + 436), (510, oy + 478), (535, oy + 518), (505, oy + 544), (110, oy + 544),
    ]
    da.polygon(hull_poly, fill=(18, 40, 56, 255), outline=C_CYAN)
    de.polygon(hull_poly, fill=(12, 28, 40, 255), outline=C_CYAN)
    for wx in (170, 315, 455):
        both_ellipse([wx - 30, oy + 528, wx + 30, oy + 588], fill=(16, 62, 40, 255), outline=C_GREEN, width=3, emi_scale=0.95)
        both_ellipse([wx - 10, oy + 548, wx + 10, oy + 568], fill=C_CYAN, emi_scale=1.0)
    # Status chips beside silhouette
    for idx, (chip, col) in enumerate([
        ("AUTOPILOT: LOCKED", C_GREEN),
        ("CABIN SEAL: 101.3 kPa", C_TEAL),
        ("EXT: -61 C / 0.62 kPa", C_AMBER),
        ("6WD EV: 94% LFP", C_CYAN),
    ]):
        cy = oy + 434 + idx * 42
        both_rrect([575, cy, 976, cy + 34], radius=5, fill=(12, 34, 48, 255), outline=col, width=2, emi_scale=0.88)
        both_text((594, cy + 6), chip, f_mono_b, col, 1.0)

    # =========================================================================
    # REGION 4 (MID-RIGHT: x=1024..2048, y=640..1280)
    # OVERHEAD ANNUNCIATOR TILES + CONSOLE STATUS LEDS
    # =========================================================================
    both_rect([ox + 8, oy + 8, ox + 1016, oy + 632], fill=(16, 20, 26, 255), outline=(42, 50, 60, 255), width=3, emi_scale=0.0)
    tiles = [
        ("CABIN 101.3 kPa", C_GREEN, (14, 62, 38, 255)),
        ("AUTOPILOT ON", C_CYAN, (12, 54, 72, 255)),
        ("6WD EV ARMED", C_TEAL, (14, 58, 52, 255)),
        ("SUITPORT LOCK", C_GREEN, (14, 62, 38, 255)),
        ("O2 21% NOM", C_GREEN, (14, 62, 38, 255)),
        ("CO2 SCRUB OK", C_CYAN, (12, 54, 72, 255)),
        ("EXT HEADLAMP", C_AMBER, (68, 48, 14, 255)),
        ("UHF COMMS TX", C_AMBER, (68, 48, 14, 255)),
    ]
    for i, (lbl, col, bg) in enumerate(tiles):
        r = i // 4
        c = i % 4
        tx0 = ox + 28 + c * 244
        ty0 = oy + 28 + r * 136
        both_rrect([tx0, ty0, tx0 + 224, ty0 + 112], radius=8, fill=bg, outline=col, width=3, emi_scale=0.95)
        both_text((tx0 + 16, ty0 + 42), lbl, f_mono_b, col, 1.0)

    # Lower half of Region 4 (y = 950..1260): Switch bank legend plate + glowing status LEDs
    both_rect([ox + 28, oy + 318, ox + 996, oy + 610], fill=(22, 26, 32, 255), outline=(64, 74, 86, 255), width=2, emi_scale=0.0)
    leds = [
        ("MAIN BUS", C_GREEN),
        ("EV INV", C_GREEN),
        ("CABIN SEAL", C_CYAN),
        ("ECLSS FAN", C_GREEN),
        ("AUTOPILOT", C_CYAN),
        ("LIDAR", C_GREEN),
        ("HEATER", C_AMBER),
        ("UHF LINK", C_AMBER),
    ]
    for i, (lbl, col) in enumerate(leds):
        lx = ox + 52 + i * 116
        ly = oy + 372
        both_ellipse([lx + 18, ly, lx + 64, ly + 46], fill=col, outline=C_WHITE, width=2, emi_scale=1.0)
        both_text((lx, ly + 62), lbl, f_tiny, C_WHITE, 0.72)
    both_text((ox + 54, oy + 520), "MERIDIAN AEROSPACE · SEV-1 AVIONICS CONTROL BUS · 500V DC", f_mono_b, C_DIM, 0.55)

    # =========================================================================
    # REGION 5 (BOTTOM-LEFT: x=0..1024, y=1280..2048)
    # VELCRO CO-PILOT ARRIVAL CHECKLIST CARD (PHYSICAL LAMINATED CARD — 0 EMISSION!)
    # =========================================================================
    cy0 = 1280
    da.rectangle([16, cy0 + 16, 1008, 2032], fill=(230, 224, 210, 255), outline=(56, 52, 46, 255), width=6)
    da.rectangle([22, cy0 + 22, 1002, cy0 + 128], fill=(189, 125, 38, 255))
    da.text((48, cy0 + 50), "MERIDIAN // MOB-SEV-01 ARRIVAL CARD", font=f_title, fill=(24, 20, 16, 255))
    da.text((48, cy0 + 150), "SOL 1 TRANSFER: PAD 2 SHIP-05  ->  HAB 2 AIRLOCK", font=f_h3, fill=(32, 36, 42, 255))
    da.line([(44, cy0 + 190), (978, cy0 + 190)], fill=(120, 114, 104, 255), width=3)

    checks = [
        ("[OK]  1. VERIFY SUITPORT 1/2 CAM LOCKS ENGAGED", (28, 108, 58, 255)),
        ("[OK]  2. CONFIRM CABIN PRESSURIZED 101.3 kPa", (28, 108, 58, 255)),
        ("[OK]  3. ENGAGE 6WD EV AUTOPILOT ROUTE LOCK", (28, 108, 58, 255)),
        ("[  ]  4. DISEMBARK AT HAB 2 NORTH AIRLOCK RAMP", (34, 38, 46, 255)),
        ("[  ]  5. CYCLE EXTERIOR KEYPAD [F] / CLICK", (34, 38, 46, 255)),
        ("[  ]  6. STASH xEMU AT PLSS DOCK [G] INSIDE H2", (34, 38, 46, 255)),
    ]
    for i, (line, col) in enumerate(checks):
        da.text((52, cy0 + 220 + i * 74), line, font=f_h3, fill=col)

    da.line([(44, cy0 + 668), (978, cy0 + 668)], fill=(160, 152, 138, 255), width=2)
    da.text((52, cy0 + 686), "REV 4.2 · ARCADIA PLANITIA OPS · NASA-STD-3001", font=f_mono, fill=(92, 86, 78, 255))
    # Corner black Velcro pads
    for vx, vy in ((36, cy0 + 694), (910, cy0 + 694)):
        da.rectangle([vx, vy + 24, vx + 74, vy + 46], fill=(32, 34, 38, 255))

    # =========================================================================
    # REGION 6 (BOTTOM-RIGHT: x=1024..2048, y=1280..2048)
    # AFT SUITPORT INTERIOR STATUS PLAQUE (DARK ANODIZED METAL + GREEN SEAL LED)
    # =========================================================================
    da.rectangle([ox + 16, cy0 + 16, ox + 1008, 2032], fill=(38, 43, 50, 255), outline=(145, 152, 160, 255), width=6)
    da.rectangle([ox + 34, cy0 + 34, ox + 990, cy0 + 148], fill=(189, 125, 38, 255))
    da.text((ox + 64, cy0 + 64), "NASA Z-2 / xEMU REAR SUITPORT", font=f_title, fill=(22, 20, 18, 255))
    da.text((ox + 64, cy0 + 188), "PRESSURIZED HATCH SEAL VERIFIED", font=f_h2, fill=(224, 230, 236, 255))
    da.text((ox + 64, cy0 + 252), "CABIN: 101.3 kPa  ·  EXT: 0.62 kPa CO2", font=f_h3, fill=(184, 198, 212, 255))
    da.text((ox + 64, cy0 + 318), "CAUTION: DO NOT RELEASE CAM-LOCK LEVER", font=f_mono_b, fill=(242, 188, 92, 255))
    da.text((ox + 64, cy0 + 362), "WITHOUT SUIT DOCKING INTERLOCK GREEN.", font=f_mono_b, fill=(242, 188, 92, 255))
    both_rrect([ox + 64, cy0 + 448, ox + 956, cy0 + 572], radius=10, fill=(14, 72, 42, 255), outline=C_GREEN, width=4, emi_scale=0.95)
    both_text((ox + 188, cy0 + 486), "INTERLOCK: SEALED 101.3 kPa", f_title, C_GREEN, 1.0)
    da.text((ox + 64, cy0 + 640), "MERIDIAN ARCADIA FLEET · MOB-SEV-01 · PORT / STBD", font=f_mono, fill=(154, 164, 174, 255))

    alb_path = tex_dir / "mfd_atlas_alb.png"
    emi_path = tex_dir / "mfd_atlas_emi.png"
    alb.save(str(alb_path))
    emi.save(str(emi_path))
    print(f"[MFD-PIL] Saved 2K Albedo -> {alb_path}")
    print(f"[MFD-PIL] Saved 2K Emissive -> {emi_path}")


if "--render-mfd-atlas" in sys.argv:
    idx = sys.argv.index("--render-mfd-atlas")
    out_dir = Path(sys.argv[idx + 1]) if idx + 1 < len(sys.argv) else SCRATCH_TEX_DIR
    render_mfd_atlas_pngs(out_dir)
    sys.exit(0)


# ===========================================================================
# PART B: BLENDER 5.3.1 PROCEDURAL BMESH MODELER & PBR GLB EXPORTER
# ===========================================================================
import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE HELPERS (Identical to build_mob_sev_01.py!)
#   Godot (gx, gy, gz) [+X Port/Left, +Y Up, +Z Forward]
#   Blender (bx, by, bz) = (gx, -gz, gy)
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


# ---------------------------------------------------------------------------
# PROCEDURAL NUMPY PBR TEXTURE SYNTHESIZER
# ---------------------------------------------------------------------------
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
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 31)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1).astype(np.float32)


def _save_rgba_png(arr: np.ndarray, path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    h, w = arr.shape[0], arr.shape[1]
    out = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if out.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = out
    else:
        rgba = out
    name = path.name
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=(arr.shape[2] == 4))
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def _load_packed_png(path: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def _get_or_create_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def build_materials(tex_dir: Path) -> dict[str, bpy.types.Material]:
    tex_dir.mkdir(parents=True, exist_ok=True)
    # 1. Invoke system Python + PIL to render ultra-crisp 2K MFD / Checklist / Suitport atlas
    subprocess.run(["py", "-3", str(SCRIPT_PATH), "--render-mfd-atlas", str(tex_dir)], check=True)

    ao_grp_tree = _get_or_create_gltf_ao_group()

    def make_pbr_mat(
        name: str,
        img_alb: bpy.types.Image,
        img_orm: bpy.types.Image,
        img_nrm: bpy.types.Image | None = None,
        img_emi: bpy.types.Image | None = None,
        emi_strength: float = 0.0,
        normal_str: float = 1.0,
        double_sided: bool = False,
    ) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (640, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (280, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        n_alb = nt.nodes.new("ShaderNodeTexImage")
        n_alb.image = img_alb
        n_alb.location = (-360, 280)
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
        gltf_ao.location = (280, -280)
        nt.links.new(sep.outputs["Red"], gltf_ao.inputs["Occlusion"])

        if img_nrm is not None:
            n_nrm = nt.nodes.new("ShaderNodeTexImage")
            n_nrm.image = img_nrm
            n_nrm.location = (-360, -280)
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_str
            nmap.location = (-40, -280)
            nt.links.new(n_nrm.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if img_emi is not None and emi_strength > 0.0:
            n_emi = nt.nodes.new("ShaderNodeTexImage")
            n_emi.image = img_emi
            n_emi.location = (-360, 540)
            nt.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emi_strength

        return mat

    # -----------------------------------------------------------------------
    # Material 1: Mat_Cockpit_Gunmetal_1K (1024x1024 procedural PBR -> crisp & lean GLB!)
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Cockpit_Gunmetal_1K...")
    sz = 1024
    n_m = _fbm_2d(256, 256, 10, 4, seed=901)
    n_m = np.repeat(np.repeat(n_m, 4, axis=0), 4, axis=1)
    br = _tile_noise_2d(256, 64, 140, 10, seed=902)
    br = np.repeat(np.repeat(br, 4, axis=0), 16, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    grain = (n_m * 0.55 + br * 0.45 - 0.5) * 0.07
    alb_m = np.zeros((sz, sz, 3), dtype=np.float32)
    rgh_m = np.full((sz, sz), 0.46, dtype=np.float32)
    met_m = np.full((sz, sz), 0.52, dtype=np.float32)
    h_m = np.full((sz, sz), 0.50, dtype=np.float32) + grain * 0.4

    # TL (row 512..1024, col 0..512): NASA Nextel Matte Anti-Glare Cockpit Charcoal-Slate (zero blinding dash glare!)
    alb_m[512:1024, 0:512] = np.array([0.20, 0.225, 0.26], dtype=np.float32) + grain[512:1024, 0:512, None]
    rgh_m[512:1024, 0:512] = 0.64 + grain[512:1024, 0:512] * 1.2
    met_m[512:1024, 0:512] = 0.26

    # TR (row 512..1024, col 512..1024): Brushed Titanium / Aluminum
    alb_m[512:1024, 512:1024] = np.array([0.66, 0.69, 0.72], dtype=np.float32) + grain[512:1024, 512:1024, None] * 1.5
    rgh_m[512:1024, 512:1024] = 0.30 + grain[512:1024, 512:1024] * 1.1
    met_m[512:1024, 512:1024] = 0.86

    # BL-Top (row 256..512, col 0..512): Anodized Safety-Orange Grab Handles (#E06A1B)
    alb_m[256:512, 0:512] = np.array([0.86, 0.40, 0.10], dtype=np.float32) + grain[256:512, 0:512, None] * 0.9
    rgh_m[256:512, 0:512] = 0.36
    met_m[256:512, 0:512] = 0.62

    # BL-Bot (row 0..256, col 0..512): Crimson Anodized Guarded Switch Cover (#B8201E)
    alb_m[0:256, 0:512] = np.array([0.74, 0.14, 0.12], dtype=np.float32) + grain[0:256, 0:512, None] * 0.7
    rgh_m[0:256, 0:512] = 0.34
    met_m[0:256, 0:512] = 0.45

    # BR-Top (row 256..512, col 512..1024): Matte EPDM Rubber Window Gasket & Dust Boot
    alb_m[256:512, 512:1024] = np.array([0.11, 0.12, 0.135], dtype=np.float32) + (n_m[256:512, 512:1024, None] - 0.5) * 0.04
    rgh_m[256:512, 512:1024] = 0.78
    met_m[256:512, 512:1024] = 0.05

    # BR-Bot (row 0..256, col 512..1024): Anti-Slip Diamond-Plate Cabin Deck Floor
    diag_t = np.abs(np.sin((xx[0:256, 512:1024] * 90.0 + yy[0:256, 512:1024] * 90.0) * math.pi))
    diag_u = np.abs(np.sin((xx[0:256, 512:1024] * 90.0 - yy[0:256, 512:1024] * 90.0) * math.pi))
    tread = np.clip(np.maximum(np.power(diag_t, 5.0), np.power(diag_u, 5.0)), 0.0, 1.0)
    alb_m[0:256, 512:1024] = np.array([0.28, 0.30, 0.33], dtype=np.float32) + tread[:, :, None] * 0.14
    rgh_m[0:256, 512:1024] = 0.58 - tread * 0.16
    met_m[0:256, 512:1024] = 0.60
    h_m[0:256, 512:1024] += tread * 0.25

    ao_m = np.clip(0.92 + (h_m - 0.5) * 0.30, 0.60, 1.0)
    orm_m = np.stack((ao_m, np.clip(rgh_m, 0.18, 0.95), np.clip(met_m, 0.02, 0.92)), axis=-1)
    nrm_m = _height_to_normal_gl(h_m, strength=2.6)
    mat_gunmetal = make_pbr_mat(
        "Mat_Cockpit_Gunmetal_1K",
        _save_rgba_png(alb_m, tex_dir / "pbr_cockpit_gun_alb.png", "sRGB"),
        _save_rgba_png(orm_m, tex_dir / "pbr_cockpit_gun_orm.png", "Non-Color"),
        _save_rgba_png(nrm_m, tex_dir / "pbr_cockpit_gun_nrm.png", "Non-Color"),
        normal_str=1.0,
    )
    del alb_m, orm_m, nrm_m, n_m, br

    # -----------------------------------------------------------------------
    # Material 2: Mat_Cockpit_BetaLiner_1K (1024x1024)
    #   Quilted Off-White / Cool-Gray NASA Beta-Cloth Acoustic Cabin Wall Liner!
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Cockpit_BetaLiner_1K...")
    sz = 1024
    n_b = _fbm_2d(256, 256, 8, 4, seed=911)
    n_b = np.repeat(np.repeat(n_b, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    # Diamond-quilted acoustic thermal blanket stitching + fine fiberglass weave
    q1 = np.abs(np.sin((xx * 6.0 + yy * 6.0) * math.pi))
    q2 = np.abs(np.sin((xx * 6.0 - yy * 6.0) * math.pi))
    quilt_seam = np.minimum(q1, q2)
    puff = np.power(np.clip(quilt_seam, 0.0, 1.0), 0.35)
    weave = 0.5 + 0.25 * np.sin(xx * 260.0 * math.pi) * np.sin(yy * 260.0 * math.pi)

    # Left half: Bright clean quilted Beta-cloth (#CCCAC4); Right half: Cool light-slate bulkhead panel (#969BA3)
    alb_b = np.zeros((sz, sz, 3), dtype=np.float32)
    alb_b[:, :512] = np.array([0.74, 0.73, 0.70], dtype=np.float32) + (puff[:, :512, None] - 0.65) * 0.09 + (n_b[:, :512, None] - 0.5) * 0.05
    alb_b[:, 512:] = np.array([0.52, 0.55, 0.59], dtype=np.float32) + (n_b[:, 512:, None] - 0.5) * 0.06
    h_b = np.zeros((sz, sz), dtype=np.float32)
    h_b[:, :512] = puff[:, :512] * 0.72 + weave[:, :512] * 0.14 + n_b[:, :512] * 0.14
    h_b[:, 512:] = 0.5 + (n_b[:, 512:] - 0.5) * 0.15 + (weave[:, 512:] - 0.5) * 0.08

    ao_b = np.clip(0.76 + h_b * 0.24, 0.55, 1.0)
    rgh_b = np.clip(0.78 - (h_b - 0.5) * 0.10, 0.55, 0.94)
    met_b = np.full((sz, sz), 0.04, dtype=np.float32)
    met_b[:, 512:] = 0.18
    orm_b = np.stack((ao_b, rgh_b, met_b), axis=-1)
    nrm_b = _height_to_normal_gl(h_b, strength=3.0)
    mat_beta = make_pbr_mat(
        "Mat_Cockpit_BetaLiner_1K",
        _save_rgba_png(alb_b, tex_dir / "pbr_cockpit_beta_alb.png", "sRGB"),
        _save_rgba_png(orm_b, tex_dir / "pbr_cockpit_beta_orm.png", "Non-Color"),
        _save_rgba_png(nrm_b, tex_dir / "pbr_cockpit_beta_nrm.png", "Non-Color"),
        normal_str=1.05,
    )
    del alb_b, orm_b, nrm_b, n_b

    # -----------------------------------------------------------------------
    # Material 3: Mat_Cockpit_Upholstery_1K (1024x1024)
    #   Left: Contoured Aerospace Nomex Seat Fabric (Warm Taupe-Slate Ribbing)
    #   Right: Heavy Dark Charcoal Harness & Cargo Restraint Webbing
    # -----------------------------------------------------------------------
    print("[PBR] Synthesizing Mat_Cockpit_Upholstery_1K...")
    sz = 1024
    n_u = _fbm_2d(256, 256, 10, 3, seed=921)
    n_u = np.repeat(np.repeat(n_u, 4, axis=0), 4, axis=1)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)

    rib = np.power(np.abs(np.sin(yy * 14.0 * math.pi)), 0.38)
    web = 0.5 + 0.3 * np.sin(xx * 180.0 * math.pi) * np.sin(yy * 60.0 * math.pi)
    alb_u = np.zeros((sz, sz, 3), dtype=np.float32)
    alb_u[:, :512] = np.array([0.42, 0.39, 0.35], dtype=np.float32) + (rib[:, :512, None] - 0.65) * 0.08 + (n_u[:, :512, None] - 0.5) * 0.05
    alb_u[:, 512:] = np.array([0.20, 0.22, 0.25], dtype=np.float32) + (web[:, 512:, None] - 0.5) * 0.06
    h_u = np.zeros((sz, sz), dtype=np.float32)
    h_u[:, :512] = rib[:, :512] * 0.72 + n_u[:, :512] * 0.28
    h_u[:, 512:] = web[:, 512:] * 0.60 + n_u[:, 512:] * 0.40
    ao_u = np.clip(0.72 + h_u * 0.28, 0.50, 1.0)
    rgh_u = np.full((sz, sz), 0.85, dtype=np.float32) + (n_u - 0.5) * 0.08
    met_u = np.full((sz, sz), 0.03, dtype=np.float32)
    orm_u = np.stack((ao_u, np.clip(rgh_u, 0.65, 0.96), met_u), axis=-1)
    nrm_u = _height_to_normal_gl(h_u, strength=2.6)
    mat_upholstery = make_pbr_mat(
        "Mat_Cockpit_Upholstery_1K",
        _save_rgba_png(alb_u, tex_dir / "pbr_cockpit_seat_alb.png", "sRGB"),
        _save_rgba_png(orm_u, tex_dir / "pbr_cockpit_seat_orm.png", "Non-Color"),
        _save_rgba_png(nrm_u, tex_dir / "pbr_cockpit_seat_nrm.png", "Non-Color"),
        normal_str=1.0,
    )
    del alb_u, orm_u, nrm_u, n_u

    # -----------------------------------------------------------------------
    # Material 4: Mat_Cockpit_MFD_Atlas_2K (2048x2048 Emissive Avionics + Checklist!)
    # -----------------------------------------------------------------------
    print("[PBR] Packing Mat_Cockpit_MFD_Atlas_2K...")
    img_mfd_alb = _load_packed_png(tex_dir / "mfd_atlas_alb.png", "sRGB")
    img_mfd_emi = _load_packed_png(tex_dir / "mfd_atlas_emi.png", "sRGB")
    # Glassy anti-glare MFD screen ORM (top/mid rows low roughness 0.16; bottom-left laminated card 0.62)
    orm_mfd = np.zeros((512, 512, 3), dtype=np.float32)
    orm_mfd[:, :, 0] = 1.0   # AO
    orm_mfd[:, :, 1] = 0.18  # Anti-glare cockpit glass roughness
    orm_mfd[:, :, 2] = 0.06  # Low metallic
    orm_mfd[0:192, 0:256, 1] = 0.66   # Bottom-left Velcro checklist card (matte laminated cardstock)
    orm_mfd[0:192, 256:512, 1] = 0.42 # Bottom-right anodized metal suitport plaque
    orm_mfd[0:192, 256:512, 2] = 0.48
    img_mfd_orm = _save_rgba_png(orm_mfd, tex_dir / "pbr_cockpit_mfd_orm.png", "Non-Color")
    mat_mfd = make_pbr_mat(
        "Mat_Cockpit_MFD_Atlas_2K",
        img_mfd_alb,
        img_mfd_orm,
        img_nrm=None,
        img_emi=img_mfd_emi,
        emi_strength=1.55,
    )

    # -----------------------------------------------------------------------
    # Material 5: Mat_Cockpit_CabinLED (Warm-White 3400K Soft Cove Strip — Emission Only!)
    # -----------------------------------------------------------------------
    mat_led = bpy.data.materials.new(name="Mat_Cockpit_CabinLED")
    mat_led.use_nodes = True
    bsdf_l = mat_led.node_tree.nodes.get("Principled BSDF")
    bsdf_l.inputs["Base Color"].default_value = (1.0, 0.94, 0.84, 1.0)
    bsdf_l.inputs["Roughness"].default_value = 0.25
    bsdf_l.inputs["Metallic"].default_value = 0.0
    bsdf_l.inputs["Emission Color"].default_value = (1.0, 0.91, 0.76, 1.0)
    bsdf_l.inputs["Emission Strength"].default_value = 1.85

    # -----------------------------------------------------------------------
    # Material 6: Mat_Cockpit_EdgeGlass (Ultra-Clean Perimeter Edge Catchlight ONLY!)
    #   ONLY applied to narrow 3 cm perimeter bevel strips along window frames ->
    #   94% of window aperture is 100% open air so Mars remains razor-sharp & vibrant!
    # -----------------------------------------------------------------------
    mat_edge = bpy.data.materials.new(name="Mat_Cockpit_EdgeGlass")
    mat_edge.use_nodes = True
    mat_edge.use_backface_culling = False
    if hasattr(mat_edge, "blend_method"):
        mat_edge.blend_method = "BLEND"
    bsdf_e = mat_edge.node_tree.nodes.get("Principled BSDF")
    bsdf_e.inputs["Base Color"].default_value = (0.36, 0.48, 0.56, 1.0)
    bsdf_e.inputs["Metallic"].default_value = 0.18
    bsdf_e.inputs["Roughness"].default_value = 0.06
    bsdf_e.inputs["Alpha"].default_value = 0.14
    if "IOR" in bsdf_e.inputs:
        bsdf_e.inputs["IOR"].default_value = 1.50

    return {
        "gunmetal": mat_gunmetal,
        "beta": mat_beta,
        "upholstery": mat_upholstery,
        "mfd": mat_mfd,
        "led": mat_led,
        "edge_glass": mat_edge,
    }


# ---------------------------------------------------------------------------
# BMESH HARD-SURFACE PRIMITIVES (ALL IN GODOT COORDS!)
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
    uv_rect: tuple[float, float, float, float],
    bevel: float = 0.0,
    rot_euler_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> list:
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=gsize(sx, sy, sz), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b = min(bevel, min(sx, sy, sz) * 0.36)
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
    uv_rect: tuple[float, float, float, float],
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
            vt = float(np.clip((loc.z / length) + 0.5, 0.0, 1.0))
            lp[uv_layer].uv = (u0 + ang * du, v0_uv + vt * dv)
    return faces


def add_beam_between(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    width: float,
    depth: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    bevel: float = 0.008,
) -> list:
    """Adds a chamfered structural aerospace mullion beam connecting p0_g -> p1_g."""
    v0 = gvec(*p0_g)
    v1 = gvec(*p1_g)
    diff = v1 - v0
    length = diff.length
    if length < 1e-4:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(z_axis)
    xform = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()

    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=Vector((width, depth, length + width * 0.35)), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b = min(bevel, min(width, depth) * 0.30)
        res = bmesh.ops.bevel(bm, geom=edges, offset=b, segments=1, affect="EDGES", clamp_overlap=True)
        verts = list({v for v in verts if v.is_valid} | {v for v in res.get("verts", []) if v.is_valid})
    bmesh.ops.transform(bm, matrix=xform, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_torus_ring(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    r_major: float,
    r_minor: float,
    segs_major: int,
    segs_minor: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    smooth: bool = True,
) -> None:
    c_b = gvec(*center_g)
    n_b = gvec(*normal_g).normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(n_b.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_ref.cross(n_b).normalized()
    ty = n_b.cross(tx).normalized()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    uv_layer = bm.loops.layers.uv.verify()

    rings = []
    for i in range(segs_major):
        a = i * 2.0 * math.pi / segs_major
        rad_dir = tx * math.cos(a) + ty * math.sin(a)
        rc = c_b + rad_dir * r_major
        sub = []
        for j in range(segs_minor):
            b = j * 2.0 * math.pi / segs_minor
            p = rc + (rad_dir * math.cos(b) + n_b * math.sin(b)) * r_minor
            sub.append(bm.verts.new(p))
        rings.append(sub)

    for i in range(segs_major):
        ni = (i + 1) % segs_major
        for j in range(segs_minor):
            nj = (j + 1) % segs_minor
            f = bm.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]])
            f.material_index = mat_idx
            f.smooth = smooth
            uvs = [
                (u0 + (i / segs_major) * du, v0 + (j / segs_minor) * dv),
                (u0 + ((i + 1) / segs_major) * du, v0 + (j / segs_minor) * dv),
                (u0 + ((i + 1) / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
                (u0 + (i / segs_major) * du, v0 + ((j + 1) / segs_minor) * dv),
            ]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv


def add_disc_cap(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    normal_g: tuple[float, float, float],
    radius: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    c_b = gvec(*center_g)
    n_b = gvec(*normal_g).normalized()
    up_ref = Vector((0.0, 0.0, 1.0)) if abs(n_b.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    tx = up_ref.cross(n_b).normalized()
    ty = n_b.cross(tx).normalized()
    u0, v0, u1, v1 = uv_rect
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = 0.5 * (u1 - u0), 0.5 * (v1 - v0)
    ring_v = []
    ring_uv = []
    for i in range(segs):
        a = i * 2.0 * math.pi / segs
        ca, sa = math.cos(a), math.sin(a)
        p = c_b + (tx * ca + ty * sa) * radius
        ring_v.append(bm.verts.new(p))
        ring_uv.append((uc + ca * ru, vc + sa * rv))
    f = bm.faces.new(ring_v)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, ring_uv):
        lp[uv_layer].uv = uv


def add_quad_facing(
    bm: bmesh.types.BMesh,
    p_bl_g: tuple[float, float, float],
    p_br_g: tuple[float, float, float],
    p_tr_g: tuple[float, float, float],
    p_tl_g: tuple[float, float, float],
    normal_hint_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    """Crisp oriented quad mapped strictly (BL->(u0,v0), BR->(u1,v0), TR->(u1,v1), TL->(u0,v1))."""
    pts = [gvec(*p) for p in (p_bl_g, p_br_g, p_tr_g, p_tl_g)]
    n_test = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if n_test.dot(gvec(*normal_hint_g)) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv


def add_tri_facing(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    p2_g: tuple[float, float, float],
    normal_hint_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    """Watertight oriented triangle mapped cleanly into uv_rect (eliminates degenerate quad gaps!)."""
    pts = [gvec(*p) for p in (p0_g, p1_g, p2_g)]
    n_test = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (0.5 * (u0 + u1), v1)]
    if n_test.dot(gvec(*normal_hint_g)) < 0.0:
        pts = [pts[0], pts[2], pts[1]]
        uvs = [uvs[0], uvs[2], uvs[1]]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = False
    uv_layer = bm.loops.layers.uv.verify()
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv


def add_window_edge_frame(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    inward_hint_g: tuple[float, float, float],
    gasket_inset: float,
    tint_inset: float,
    mat_gasket: int,
    uv_gasket: tuple[float, float, float, float],
    mat_edge_glass: int,
) -> None:
    """
    Adds ONLY a narrow inner EPDM window gasket border + ultra-subtle optical perimeter glass tint lip
    around an OPEN viewport polygon — leaving the entire central viewport 100% open air so Mars is
    razor-sharp with zero cloudiness or depth-sorting haze!
    """
    pts = [gvec(*p) for p in pts_g]
    n_poly = Vector((0.0, 0.0, 0.0))
    for i in range(len(pts)):
        n_poly += pts[i].cross(pts[(i + 1) % len(pts)])
    if n_poly.length < 1e-6:
        return
    n_poly.normalize()
    if n_poly.dot(gvec(*inward_hint_g)) < 0.0:
        pts = list(reversed(pts))
        n_poly = -n_poly

    center = sum(pts, Vector((0.0, 0.0, 0.0))) / float(len(pts))
    n = len(pts)

    gask_pts = []
    tint_pts = []
    for p in pts:
        v_in = center - p
        d = max(v_in.length, 1e-4)
        fg = min(0.22, gasket_inset / d)
        ft = min(0.32, (gasket_inset + tint_inset) / d)
        gask_pts.append(p + v_in * fg)
        tint_pts.append(p + v_in * ft)

    v_out = [bm.verts.new(p) for p in pts]
    v_gsk = [bm.verts.new(p) for p in gask_pts]
    v_tnt = [bm.verts.new(p) for p in tint_pts]

    g_faces = []
    uv_layer = bm.loops.layers.uv.verify()
    for i in range(n):
        j = (i + 1) % n
        fg = bm.faces.new([v_out[i], v_out[j], v_gsk[j], v_gsk[i]])
        fg.material_index = mat_gasket
        fg.smooth = False
        g_faces.append(fg)

        ft = bm.faces.new([v_gsk[i], v_gsk[j], v_tnt[j], v_tnt[i]])
        ft.material_index = mat_edge_glass
        ft.smooth = False
        for k, lp in enumerate(ft.loops):
            lp[uv_layer].uv = (float(k in (1, 2)), float(k >= 2))

    _uv_box_project(bm, g_faces, uv_gasket)


def add_wall_with_circular_hole(
    bm: bmesh.types.BMesh,
    x_wall: float,
    side_sign: float,
    z0: float,
    z1: float,
    y0: float,
    y1: float,
    hole_z: float,
    hole_y: float,
    hole_r: float,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    segs: int = 16,
) -> None:
    """
    Builds a crisp inward-facing flat cabin side-wall segment with a REAL open circular viewport hole!
    side_sign = +1.0 for Port (+X) wall (inward normal -X); -1.0 for Starboard (-X) wall (inward normal +X).
    """
    inward_dir = (-side_sign, 0.0, 0.0)
    # 16 perimeter vertices mapped cleanly around the rectangle so fan quads never overlap
    outer_pts = []
    inner_pts = []
    cz, cy = hole_z, hole_y
    dz_half = 0.5 * (z1 - z0)
    dy_half = 0.5 * (y1 - y0)
    rz_mid = 0.5 * (z0 + z1)
    ry_mid = 0.5 * (y0 + y1)

    # Snap diagonal indices (45, 135, 225, 315 deg) directly to exact rectangle corners for 0.000 mm watertight seal!
    corner_map = {
        segs // 8: (z1, y1),
        (3 * segs) // 8: (z0, y1),
        (5 * segs) // 8: (z0, y0),
        (7 * segs) // 8: (z1, y0),
    }
    for i in range(segs):
        a = i * 2.0 * math.pi / segs
        ca, sa = math.cos(a), math.sin(a)
        # Inner circle vertex
        iz = cz + ca * hole_r
        iy = cy + sa * hole_r
        inner_pts.append((x_wall, iy, iz))
        if i in corner_map:
            oz, oy = corner_map[i]
        else:
            tx = (dz_half / abs(ca)) if abs(ca) > 1e-5 else 1e9
            ty = (dy_half / abs(sa)) if abs(sa) > 1e-5 else 1e9
            t_hit = min(tx, ty)
            oz = max(z0, min(z1, rz_mid + ca * t_hit))
            oy = max(y0, min(y1, ry_mid + sa * t_hit))
        outer_pts.append((x_wall, oy, oz))

    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        pts = [gvec(*outer_pts[i]), gvec(*outer_pts[j]), gvec(*inner_pts[j]), gvec(*inner_pts[i])]
        n_test = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n_test.dot(gvec(*inward_dir)) < 0.0:
            pts = list(reversed(pts))
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    _uv_box_project(bm, faces, uv_rect)


def add_angled_mfd_unit(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    width: float,
    height: float,
    depth: float,
    pitch_deg: float,
    yaw_deg: float,
    m_idx: dict[str, int],
    uv_screen: tuple[float, float, float, float],
    uv_gun: tuple[float, float, float, float],
    uv_al: tuple[float, float, float, float],
) -> None:
    """
    Sculpted NASA Glass-Cockpit MFD Bezel with recessed anti-glare hood, metallic trim corner bolts,
    physical bezel softkeys along bottom edge, and exact non-mirrored backlit screen quad!
    Local frame: +X left, +Y up, -Z faces viewer (tilted back by pitch_deg around X, turned by yaw_deg around Y).
    """
    rot_m = geuler_yxz(pitch_x_deg=pitch_deg, yaw_y_deg=yaw_deg, roll_z_deg=0.0).to_matrix().to_4x4()
    c_b = gvec(*center_g)
    xform = Matrix.Translation(c_b) @ rot_m

    def loc_to_g(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        wb = xform @ gvec(lx, ly, lz)
        return (float(wb.x), float(wb.z), float(-wb.y))

    # Main beveled chassis housing
    add_box(bm, center_g, (width + 0.044, height + 0.042, depth), m_idx["gunmetal"], uv_gun, bevel=0.008, rot_euler_g=(pitch_deg, yaw_deg, 0.0))
    # Compact anti-glare upper bezel trim lip (never clips top MFD title line!)
    brow_c = loc_to_g(0.0, height * 0.5 + 0.017, -depth * 0.5 - 0.008)
    add_box(bm, brow_c, (width + 0.046, 0.012, 0.024), m_idx["gunmetal"], uv_gun, bevel=0.003, rot_euler_g=(pitch_deg, yaw_deg, 0.0))
    # Subtle brushed-titanium outer bezel highlight strips (left & right rails)
    for sx in (-1.0, 1.0):
        rail_c = loc_to_g(sx * (width * 0.5 + 0.016), 0.0, -depth * 0.5 - 0.003)
        add_box(bm, rail_c, (0.010, height + 0.026, 0.010), m_idx["gunmetal"], uv_al, bevel=0.002, rot_euler_g=(pitch_deg, yaw_deg, 0.0))
    # 5 tactile physical MFD softkeys along lower bezel edge
    for k in range(5):
        kx = -width * 0.34 + k * (width * 0.68 / 4.0)
        kc = loc_to_g(kx, -height * 0.5 - 0.012, -depth * 0.5 - 0.005)
        add_box(bm, kc, (0.026, 0.010, 0.008), m_idx["gunmetal"], uv_al, bevel=0.002, rot_euler_g=(pitch_deg, yaw_deg, 0.0))

    # Crisp Emissive MFD Screen Quad (+3 mm proud of housing front face at lz = -depth*0.5 - 0.003)
    # Viewing from -Z toward +Z: +X is LEFT (u0), -X is RIGHT (u1), -Y is BOTTOM (v0), +Y is TOP (v1)!
    z_scr = -depth * 0.5 - 0.003
    hw, hh = width * 0.5, height * 0.5
    p_bl = loc_to_g(+hw, -hh, z_scr)
    p_br = loc_to_g(-hw, -hh, z_scr)
    p_tr = loc_to_g(-hw, +hh, z_scr)
    p_tl = loc_to_g(+hw, +hh, z_scr)
    n_b = rot_m.to_3x3() @ gvec(0.0, 0.0, -1.0)
    n_g = (float(n_b.x), float(n_b.z), float(-n_b.y))
    add_quad_facing(bm, p_bl, p_br, p_tr, p_tl, n_g, m_idx["mfd"], uv_screen)


def add_crew_seat(
    bm: bmesh.types.BMesh,
    cx: float,
    z_back: float,
    is_passenger_starboard: bool,
    m_idx: dict[str, int],
    uv_gun: tuple[float, float, float, float],
    uv_al: tuple[float, float, float, float],
    uv_orange: tuple[float, float, float, float],
    uv_seat: tuple[float, float, float, float],
    uv_web: tuple[float, float, float, float],
) -> None:
    """
    Builds a sculpted NASA MMSEV pressurized crew seat with tubular titanium frame,
    ribbed Nomex lumbar backrest, side bolsters, 4-point harness, armrests, and headrest.
    For the starboard passenger seat (where camera sits at (-0.46, 2.02, 1.05)), the headrest
    is tucked cleanly behind z <= 0.76 (distance >= 0.28 m from eye -> ZERO near-plane clipping!).
    """
    # Floor mounting tracks & shock-absorbing titanium seat pedestal (y = 0.96..1.24)
    for dx in (-0.18, +0.18):
        add_box(bm, (cx + dx, 0.978, z_back + 0.16), (0.045, 0.028, 0.52), m_idx["gunmetal"], uv_al, bevel=0.004)
        add_cyl_between(bm, (cx + dx, 0.99, z_back + 0.02), (cx + dx, 1.24, z_back + 0.10), 0.020, 0.020, 8, m_idx["gunmetal"], uv_gun)
        add_cyl_between(bm, (cx + dx, 0.99, z_back + 0.34), (cx + dx, 1.24, z_back + 0.32), 0.020, 0.020, 8, m_idx["gunmetal"], uv_gun)
    add_box(bm, (cx, 1.225, z_back + 0.20), (0.44, 0.045, 0.42), m_idx["gunmetal"], uv_gun, bevel=0.008)

    # Contoured lower seat pan & thigh bolster cushions (y = 1.26..1.35)
    add_box(bm, (cx, 1.295, z_back + 0.23), (0.44, 0.095, 0.44), m_idx["upholstery"], uv_seat, bevel=0.024)
    for sx in (-1.0, 1.0):
        add_box(bm, (cx + sx * 0.235, 1.335, z_back + 0.23), (0.075, 0.115, 0.42), m_idx["upholstery"], uv_web, bevel=0.020, rot_euler_g=(0.0, 0.0, -sx * 14.0))

    # Contoured angled lumbar backrest shell + Nomex cushion + side bolsters
    z_bk = z_back - (0.04 if is_passenger_starboard else 0.0)
    add_box(bm, (cx, 1.62, z_bk - 0.045), (0.44, 0.62, 0.045), m_idx["gunmetal"], uv_gun, bevel=0.010, rot_euler_g=(-12.0, 0.0, 0.0))
    add_box(bm, (cx, 1.63, z_bk + 0.005), (0.39, 0.58, 0.085), m_idx["upholstery"], uv_seat, bevel=0.022, rot_euler_g=(-12.0, 0.0, 0.0))
    for sx in (-1.0, 1.0):
        add_box(bm, (cx + sx * 0.220, 1.63, z_bk + 0.030), (0.078, 0.54, 0.105), m_idx["upholstery"], uv_web, bevel=0.022, rot_euler_g=(-12.0, sx * 16.0, 0.0))
        # 4-point aerospace shoulder harness straps + brushed titanium adjusters
        add_box(bm, (cx + sx * 0.115, 1.66, z_bk + 0.056), (0.052, 0.50, 0.014), m_idx["upholstery"], uv_web, bevel=0.002, rot_euler_g=(-12.0, 0.0, 0.0))
        add_box(bm, (cx + sx * 0.115, 1.56, z_bk + 0.080), (0.060, 0.042, 0.018), m_idx["gunmetal"], uv_al, bevel=0.003, rot_euler_g=(-12.0, 0.0, 0.0))
        # Safety-orange harness release tabs
        add_box(bm, (cx + sx * 0.115, 1.52, z_bk + 0.090), (0.042, 0.024, 0.012), m_idx["gunmetal"], uv_orange, bevel=0.002, rot_euler_g=(-12.0, 0.0, 0.0))

    # Contoured headrest (on starboard passenger seat: tucked cleanly back @ z_bk - 0.10 <= 0.72 -> >= 0.28 m behind eye!)
    hr_z = z_bk - (0.115 if is_passenger_starboard else 0.085)
    hr_y = 1.965 if is_passenger_starboard else 2.020
    for dx in (-0.07, +0.07):
        add_cyl_between(bm, (cx + dx, 1.88, z_bk - 0.07), (cx + dx, hr_y - 0.04, hr_z), 0.011, 0.011, 6, m_idx["gunmetal"], uv_al)
    add_box(bm, (cx, hr_y, hr_z), (0.28, 0.19, 0.085), m_idx["upholstery"], uv_seat, bevel=0.024, rot_euler_g=(-8.0, 0.0, 0.0))

    # Padded tubular crew armrests
    for sx in (-1.0, 1.0):
        ax = cx + sx * 0.265
        add_box(bm, (ax, 1.475, z_back + 0.18), (0.062, 0.048, 0.36), m_idx["upholstery"], uv_web, bevel=0.012)
        add_cyl_between(bm, (ax, 1.25, z_back + 0.08), (ax, 1.46, z_back + 0.08), 0.014, 0.014, 6, m_idx["gunmetal"], uv_al)


def finalize_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat_list: list,
    parent: bpy.types.Object | None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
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
    return obj


# ---------------------------------------------------------------------------
# MAIN BUILDER: MOB-SEV-01 PRESSURIZED COCKPIT INTERIOR
# ---------------------------------------------------------------------------
def build_mob_sev_01_cockpit_interior() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = build_materials(SCRATCH_TEX_DIR)
    mat_keys = ["gunmetal", "beta", "upholstery", "mfd", "led", "edge_glass"]
    mat_list = [mats[k] for k in mat_keys]
    m_idx = {k: i for i, k in enumerate(mat_keys)}

    # UV Rects (u0, v0, u1, v1) — Note Blender V=0 is bottom of PNG, V=1 is top!
    UV_GUN    = (0.03, 0.53, 0.47, 0.97)   # Charcoal-slate gunmetal
    UV_AL     = (0.53, 0.53, 0.97, 0.97)   # Brushed titanium/aluminum
    UV_ORANGE = (0.03, 0.28, 0.47, 0.47)   # Anodized safety-orange grab handles
    UV_RED    = (0.03, 0.03, 0.47, 0.22)   # Crimson guarded switch cover
    UV_RUBBER = (0.53, 0.28, 0.97, 0.47)   # Dark EPDM gasket / joystick boot
    UV_FLOOR  = (0.53, 0.03, 0.97, 0.22)   # Anti-slip ribbed aluminum floor

    UV_BETA_QUILT = (0.02, 0.02, 0.48, 0.98)  # Quilted off-white acoustic Beta-cloth
    UV_BETA_SLATE = (0.52, 0.02, 0.98, 0.98)  # Cool light-slate pressurized bulkhead

    UV_SEAT_PAD   = (0.03, 0.03, 0.47, 0.97)  # Ribbed taupe Nomex cushion
    UV_SEAT_WEB   = (0.53, 0.03, 0.97, 0.97)  # Dark charcoal bolsters & harness webbing

    # MFD 2K Atlas exact UV rects (PIL y=0..640 -> Blender v=0.6875..1.0000, etc.)
    UV_MFD_PRIMARY   = (0.004, 0.6914, 0.496, 0.9961)
    UV_MFD_NAV       = (0.504, 0.6914, 0.996, 0.9961)
    UV_MFD_PASSENGER = (0.004, 0.3789, 0.496, 0.6836)
    UV_ANNUN_OVERHD  = (0.508, 0.5360, 0.992, 0.6830)
    UV_LED_BAR       = (0.514, 0.3820, 0.986, 0.5280)
    UV_CHECKLIST     = (0.008, 0.0080, 0.492, 0.3670)
    UV_SUITPORT_PLQ  = (0.508, 0.0080, 0.992, 0.3670)

    root_obj = bpy.data.objects.new("MOB_SEV_01_CockpitInterior_Root", None)
    bpy.context.collection.objects.link(root_obj)

    # =========================================================================
    # 1. CANOPY STRUCTURAL FRAME, OPEN PANORAMIC VIEWPORTS & AFT CABIN LINER
    # =========================================================================
    print("[GEO] Building Pressurized Cabin Shell & Geodesic Panoramic Canopy Frame...")
    bm_shell = bmesh.new()

    # Exact canopy vertex rings matched to mob_sev_01.glb (offset ~3-5 cm inward for watertightness)
    A_roof_L, A_roof_R = (+0.620, 2.780, +1.280), (-0.620, 2.780, +1.280)
    A_shld_L, A_shld_R = (+0.930, 2.580, +1.280), (-0.930, 2.580, +1.280)
    A_upw_L,  A_upw_R  = (+1.140, 2.300, +1.280), (-1.140, 2.300, +1.280)
    A_mid_L,  A_mid_R  = (+1.140, 1.710, +1.280), (-1.140, 1.710, +1.280)
    A_hip_L,  A_hip_R  = (+1.140, 1.460, +1.280), (-1.140, 1.460, +1.280)
    A_low_L,  A_low_R  = (+0.840, 1.300, +1.280), (-0.840, 1.300, +1.280)
    A_bot_L,  A_bot_R  = (+0.760, 0.960, +1.280), (-0.760, 0.960, +1.280)

    B_top_L,  B_top_R  = (+0.520, 2.480, +2.040), (-0.520, 2.480, +2.040)
    B_mid              = ( 0.000, 2.480, +2.040)
    B_cor_L,  B_cor_R  = (+0.900, 2.320, +1.840), (-0.900, 2.320, +1.840)

    C_ctr_L,  C_ctr_R  = (+0.680, 1.700, +2.540), (-0.680, 1.700, +2.540)
    C_mid              = ( 0.000, 1.700, +2.540)
    C_cor_L,  C_cor_R  = (+1.040, 1.700, +2.140), (-1.040, 1.700, +2.140)

    D_ctr_L,  D_ctr_R  = (+0.540, 0.970, +2.140), (-0.540, 0.970, +2.140)
    D_mid              = ( 0.000, 0.970, +2.140)
    D_cor_L,  D_cor_R  = (+0.760, 0.970, +1.920), (-0.760, 0.970, +1.920)

    # --- 1A. Structural Geodesic Canopy Mullion Beams (Dark Gunmetal Aerospace Box-Beams!) ---
    mullion_edges = [
        # Ring A forward cabin hoop frame
        (A_roof_L, A_roof_R, 0.062, 0.060),
        (A_roof_L, A_shld_L, 0.060, 0.058),
        (A_roof_R, A_shld_R, 0.060, 0.058),
        (A_shld_L, A_upw_L,  0.060, 0.058),
        (A_shld_R, A_upw_R,  0.060, 0.058),
        (A_upw_L,  A_mid_L,  0.058, 0.058),
        (A_upw_R,  A_mid_R,  0.058, 0.058),
        # Ring B upper brow header (overhead canopy arch)
        (B_top_L,  B_top_R,  0.058, 0.062),
        (B_top_L,  B_cor_L,  0.056, 0.056),
        (B_top_R,  B_cor_R,  0.056, 0.056),
        # Ring C forward nose prow sill
        (C_ctr_L,  C_ctr_R,  0.056, 0.062),
        (C_ctr_L,  C_cor_L,  0.054, 0.056),
        (C_ctr_R,  C_cor_R,  0.054, 0.056),
        # Ring D lower chin footwell sill
        (D_ctr_L,  D_ctr_R,  0.052, 0.054),
        (D_ctr_L,  D_cor_L,  0.050, 0.052),
        (D_ctr_R,  D_cor_R,  0.050, 0.052),
        # Longitudinal & A-pillar geodesic ribs
        (A_roof_L, B_top_L,  0.058, 0.058),
        (A_roof_R, B_top_R,  0.058, 0.058),
        (A_upw_L,  B_cor_L,  0.054, 0.054),
        (A_upw_R,  B_cor_R,  0.054, 0.054),
        # Sleek narrow central windshield spine + chin spine (5.0 cm -> authentic split MMSEV canopy!)
        (B_mid,    C_mid,    0.048, 0.052),
        (C_mid,    D_mid,    0.048, 0.050),
        # Angled Port & Starboard A-pillars (B -> C -> D)
        (B_top_L,  C_ctr_L,  0.054, 0.056),
        (B_top_R,  C_ctr_R,  0.054, 0.056),
        (B_cor_L,  C_cor_L,  0.052, 0.054),
        (B_cor_R,  C_cor_R,  0.052, 0.054),
        (C_ctr_L,  D_ctr_L,  0.048, 0.050),
        (C_ctr_R,  D_ctr_R,  0.048, 0.050),
        (C_cor_L,  D_cor_L,  0.048, 0.050),
        (C_cor_R,  D_cor_R,  0.048, 0.050),
        (A_mid_L,  C_cor_L,  0.054, 0.054),
        (A_mid_R,  C_cor_R,  0.054, 0.054),
    ]
    for p0, p1, bw, bd in mullion_edges:
        add_beam_between(bm_shell, p0, p1, bw, bd, m_idx["gunmetal"], UV_GUN, bevel=0.008)

    # Machined titanium fastener bolt-head trim rings along key A-pillars & brow joints!
    for j_pt in (B_top_L, B_top_R, B_mid, B_cor_L, B_cor_R, C_ctr_L, C_ctr_R, C_mid, C_cor_L, C_cor_R):
        add_box(bm_shell, j_pt, (0.068, 0.068, 0.068), m_idx["gunmetal"], UV_AL, bevel=0.010)

    # Solid upper corner roof fairings & lower front cheek panels (sealing outside of open windows cleanly!)
    for sx, A_rf, A_sh, A_uw, A_md, A_hp, A_lw, A_bt, B_tp, B_cr, C_cr, D_cr in (
        (+1.0, A_roof_L, A_shld_L, A_upw_L, A_mid_L, A_hip_L, A_low_L, A_bot_L, B_top_L, B_cor_L, C_cor_L, D_cor_L),
        (-1.0, A_roof_R, A_shld_R, A_upw_R, A_mid_R, A_hip_R, A_low_R, A_bot_R, B_top_R, B_cor_R, C_cor_R, D_cor_R),
    ):
        # Upper corner eyebrow solid interior acoustic liner panels (100% watertight!)
        add_quad_facing(bm_shell, A_rf, A_sh, B_cr, B_tp, (-sx * 0.5, -0.7, -0.4), m_idx["beta"], UV_BETA_QUILT)
        add_tri_facing(bm_shell, A_sh, A_uw, B_cr, (-sx * 0.8, -0.4, -0.3), m_idx["beta"], UV_BETA_QUILT)
        # Solid lower front cheek wall below side window (behind lower chin window)
        add_quad_facing(bm_shell, A_md, C_cr, D_cr, A_hp, (-sx * 0.9, 0.1, -0.4), m_idx["beta"], UV_BETA_SLATE)
        add_quad_facing(bm_shell, A_hp, D_cr, A_bt, A_lw, (-sx * 0.8, 0.5, -0.3), m_idx["beta"], UV_BETA_SLATE)

    # Narrow EPDM window gaskets + ultra-subtle optical perimeter edge catchlight ONLY (94% open crystal clear!)
    open_windows = [
        # Overhead eyebrow skylight
        ([A_roof_L, A_roof_R, B_top_R, B_top_L], (0.0, -0.85, -0.50)),
        # Port & Starboard main panoramic windshields
        ([B_top_L, B_mid, C_mid, C_ctr_L], (0.0, -0.45, -0.90)),
        ([B_mid, B_top_R, C_ctr_R, C_mid], (0.0, -0.45, -0.90)),
        # Port & Starboard front-corner wrap-around windows
        ([B_top_L, B_cor_L, C_cor_L, C_ctr_L], (-0.60, -0.32, -0.74)),
        ([B_top_R, B_cor_R, C_cor_R, C_ctr_R], (+0.60, -0.32, -0.74)),
        # Port & Starboard side-quarter panoramic windows
        ([B_cor_L, A_upw_L, A_mid_L, C_cor_L], (-0.90, -0.14, -0.40)),
        ([B_cor_R, A_upw_R, A_mid_R, C_cor_R], (+0.90, -0.14, -0.40)),
        # Lower chin footwell windows (center split + port/stbd cheek windows -> see spinning Ti wheels!)
        ([C_ctr_L, C_mid, D_mid, D_ctr_L], (0.0, +0.50, -0.86)),
        ([C_mid, C_ctr_R, D_ctr_R, D_mid], (0.0, +0.50, -0.86)),
        ([C_ctr_L, C_cor_L, D_cor_L, D_ctr_L], (-0.58, +0.45, -0.68)),
        ([C_ctr_R, C_cor_R, D_cor_R, D_ctr_R], (+0.58, +0.45, -0.68)),
    ]
    for w_pts, in_hint in open_windows:
        add_window_edge_frame(bm_shell, w_pts, in_hint, 0.024, 0.028, m_idx["gunmetal"], UV_RUBBER, m_idx["edge_glass"])

    # --- 1B. Pressurized Main Cabin Floor, Quilted Beta-Cloth Walls, Ceiling & Cut-Out Side Viewports ---
    # Anti-slip ribbed aluminum cabin floor (y = 0.96 m, z in [-1.96, +2.12])
    add_box(bm_shell, (0.0, 0.945, -0.34), (1.56, 0.032, 3.28), m_idx["gunmetal"], UV_FLOOR, bevel=0.004)
    add_box(bm_shell, (0.0, 0.950, +1.70), (1.42, 0.028, 0.86), m_idx["gunmetal"], UV_FLOOR, bevel=0.004)

    # Main pressurized octagonal cabin liner from z = -1.96 to z = +1.28
    # Upper & lower angled chamfers + flat ceiling (inward facing!)
    z_spans = [(-1.96, -0.62), (-0.62, +0.48), (+0.48, +1.28)]
    porthole_z = [-1.25, -0.10, +0.86]
    for (z0, z1), pz in zip(z_spans, porthole_z):
        # Flat quilted Beta-cloth ceiling
        add_quad_facing(bm_shell, (+0.62, 2.78, z0), (-0.62, 2.78, z0), (-0.62, 2.78, z1), (+0.62, 2.78, z1), (0, -1, 0), m_idx["beta"], UV_BETA_QUILT)
        for sx in (+1.0, -1.0):
            # Upper shoulder chamfer
            add_quad_facing(bm_shell, (sx * 0.62, 2.78, z0), (sx * 0.93, 2.58, z0), (sx * 0.93, 2.58, z1), (sx * 0.62, 2.78, z1), (-sx, -1, 0), m_idx["beta"], UV_BETA_QUILT)
            add_quad_facing(bm_shell, (sx * 0.93, 2.58, z0), (sx * 1.14, 2.30, z0), (sx * 1.14, 2.30, z1), (sx * 0.93, 2.58, z1), (-sx, -0.6, 0), m_idx["beta"], UV_BETA_QUILT)
            # Mid vertical cabin wall with REAL OPEN circular side bubble viewport cutout!
            add_wall_with_circular_hole(
                bm_shell, sx * 1.14, sx, z0, z1, 1.46, 2.30, pz, 2.02, 0.185,
                m_idx["beta"], UV_BETA_QUILT, segs=16,
            )
            # Sculpted brushed-titanium interior porthole flange ring + inner EPDM gasket seal
            add_torus_ring(bm_shell, (sx * 1.125, 2.02, pz), (-sx, 0.0, 0.0), 0.195, 0.024, 18, 6, m_idx["gunmetal"], UV_AL)
            add_torus_ring(bm_shell, (sx * 1.138, 2.02, pz), (-sx, 0.0, 0.0), 0.178, 0.014, 16, 6, m_idx["gunmetal"], UV_RUBBER)
            # Lower cabin kick-wall & floor bevel
            add_quad_facing(bm_shell, (sx * 1.14, 1.46, z0), (sx * 0.84, 1.30, z0), (sx * 0.84, 1.30, z1), (sx * 1.14, 1.46, z1), (-sx, 0.6, 0), m_idx["beta"], UV_BETA_SLATE)
            add_quad_facing(bm_shell, (sx * 0.84, 1.30, z0), (sx * 0.76, 0.96, z0), (sx * 0.76, 0.96, z1), (sx * 0.84, 1.30, z1), (-sx, 0.2, 0), m_idx["beta"], UV_BETA_SLATE)

    # Structural dark-gunmetal aerospace interior hoop ribs along cabin length
    for z_rib in (-1.94, -0.62, +0.48):
        add_box(bm_shell, (0.0, 2.755, z_rib), (1.24, 0.052, 0.052), m_idx["gunmetal"], UV_GUN, bevel=0.008)
        for sx in (+1.0, -1.0):
            add_beam_between(bm_shell, (sx * 0.62, 2.76, z_rib), (sx * 0.92, 2.57, z_rib), 0.048, 0.048, m_idx["gunmetal"], UV_GUN)
            add_beam_between(bm_shell, (sx * 0.92, 2.57, z_rib), (sx * 1.12, 2.30, z_rib), 0.048, 0.048, m_idx["gunmetal"], UV_GUN)
            add_beam_between(bm_shell, (sx * 1.12, 2.30, z_rib), (sx * 1.12, 1.46, z_rib), 0.048, 0.048, m_idx["gunmetal"], UV_GUN)

    # Twin Longitudinal Warm-White Soft Cabin Ceiling LED Strip Coves (Emission Only, ZERO Light3D!)
    for sx in (+1.0, -1.0):
        add_box(bm_shell, (sx * 0.48, 2.752, -0.36), (0.056, 0.026, 3.00), m_idx["gunmetal"], UV_AL, bevel=0.004)
        add_box(bm_shell, (sx * 0.48, 2.738, -0.36), (0.036, 0.010, 2.94), m_idx["led"], (0.1, 0.1, 0.9, 0.9))

    # --- 1C. Aft Pressurized Bulkhead & Twin Sealed NASA Z-2 / xEMU Rear Suitport Hatches ---
    add_quad_facing(bm_shell, (-0.76, 0.96, -1.96), (+0.76, 0.96, -1.96), (+1.14, 1.46, -1.96), (-1.14, 1.46, -1.96), (0, 0, 1), m_idx["beta"], UV_BETA_SLATE)
    add_quad_facing(bm_shell, (-1.14, 1.46, -1.96), (+1.14, 1.46, -1.96), (+1.14, 2.30, -1.96), (-1.14, 2.30, -1.96), (0, 0, 1), m_idx["beta"], UV_BETA_SLATE)
    add_quad_facing(bm_shell, (-1.14, 2.30, -1.96), (+1.14, 2.30, -1.96), (+0.62, 2.78, -1.96), (-0.62, 2.78, -1.96), (0, 0, 1), m_idx["beta"], UV_BETA_QUILT)

    for sx in (+1.0, -1.0):
        spx = sx * 0.54
        spy = 1.84
        # Brushed titanium interior suitport hatch clamping ring + dark gunmetal pressure hatch door
        add_torus_ring(bm_shell, (spx, spy, -1.92), (0.0, 0.0, 1.0), 0.320, 0.038, 22, 6, m_idx["gunmetal"], UV_AL)
        add_torus_ring(bm_shell, (spx, spy, -1.90), (0.0, 0.0, 1.0), 0.276, 0.020, 20, 6, m_idx["gunmetal"], UV_RUBBER)
        add_disc_cap(bm_shell, (spx, spy, -1.915), (0.0, 0.0, 1.0), 0.270, 20, m_idx["gunmetal"], UV_GUN)
        add_torus_ring(bm_shell, (spx, spy, -1.895), (0.0, 0.0, 1.0), 0.190, 0.016, 18, 6, m_idx["gunmetal"], UV_AL)
        # Mechanical safety-orange cam-lock latch lever across each rear suitport
        add_box(bm_shell, (spx, spy, -1.882), (0.34, 0.042, 0.028), m_idx["gunmetal"], UV_AL, bevel=0.005)
        add_box(bm_shell, (spx + sx * 0.14, spy, -1.862), (0.11, 0.048, 0.022), m_idx["gunmetal"], UV_ORANGE, bevel=0.004)
        # Overhead rear suitport grab bar
        add_cyl_between(bm_shell, (spx - 0.18, 2.34, -1.88), (spx + 0.18, 2.34, -1.88), 0.014, 0.014, 8, m_idx["gunmetal"], UV_ORANGE)
        for dx_g in (-0.18, +0.18):
            add_cyl_between(bm_shell, (spx + dx_g, 2.34, -1.96), (spx + dx_g, 2.34, -1.88), 0.012, 0.012, 6, m_idx["gunmetal"], UV_AL)

    # Rear Suitport Status Placard centered above hatches (facing +Z: -X is Left, +X is Right!)
    add_box(bm_shell, (0.0, 2.46, -1.94), (0.58, 0.24, 0.020), m_idx["gunmetal"], UV_GUN, bevel=0.004)
    add_quad_facing(bm_shell, (-0.27, 2.35, -1.926), (+0.27, 2.35, -1.926), (+0.27, 2.57, -1.926), (-0.27, 2.57, -1.926), (0, 0, 1), m_idx["mfd"], UV_SUITPORT_PLQ)

    # Side Cabin Cargo Restraint Lockers & Straps (between seats and rear suitports: z = -1.65..-0.25)
    for sx in (+1.0, -1.0):
        add_box(bm_shell, (sx * 0.96, 1.38, -0.96), (0.28, 0.38, 1.24), m_idx["gunmetal"], UV_GUN, bevel=0.012)
        add_box(bm_shell, (sx * 0.815, 1.38, -0.96), (0.016, 0.32, 1.16), m_idx["beta"], UV_BETA_SLATE, bevel=0.004)
        # Woven charcoal cargo restraint webbing straps with brushed aluminum buckles
        for sz_st in (-1.36, -0.96, -0.56):
            add_box(bm_shell, (sx * 0.805, 1.38, sz_st), (0.012, 0.34, 0.044), m_idx["upholstery"], UV_SEAT_WEB)
            add_box(bm_shell, (sx * 0.798, 1.38, sz_st), (0.016, 0.052, 0.056), m_idx["gunmetal"], UV_AL, bevel=0.003)

    finalize_mesh_obj("Cockpit_Cabin_Shell", bm_shell, mat_list, root_obj)

    # =========================================================================
    # 2. WRAP-AROUND AVIONICS DASHBOARD, 3x BACKLIT MFDS, SWITCHES & PROPS
    #    All 3 MFDs tilted UPWARD (+24 deg X) facing crew eyes cleanly in front of
    #    recessed forward-tucked avionics housings (ZERO occlusion, ZERO glare!)
    # =========================================================================
    print("[GEO] Building Wrap-Around Avionics Dashboard, 3x 2K MFDs, Joystick, Switches & Props...")
    bm_dash = bmesh.new()

    # --- 2A. Sleek Forward-Tucked Avionics Instrument Binnacle & Matte Anti-Glare Coaming ---
    # Housings sit FORWARD of the MFD plane (z = +2.02..+2.36), leaving z = +1.82..+1.96 100% clear for the 3 glowing MFDs!
    # Center avionics bay backing + curved matte glareshield brow (clean +22 mm clearance above MFD titles!)
    add_box(bm_dash, (0.00, 1.560, +2.16), (0.58, 0.22, 0.30), m_idx["gunmetal"], UV_GUN, bevel=0.014)
    add_box(bm_dash, (0.00, 1.740, +2.14), (0.62, 0.024, 0.38), m_idx["gunmetal"], UV_GUN, bevel=0.008, rot_euler_g=(+2.0, 0.0, 0.0))
    add_box(bm_dash, (0.00, 1.734, +1.952), (0.60, 0.010, 0.012), m_idx["gunmetal"], UV_AL, bevel=0.002)

    # Port (+X) Driver Avionics Wing (angled +16 deg inward toward crew center)
    add_box(bm_dash, (+0.51, 1.555, +2.10), (0.52, 0.22, 0.26), m_idx["gunmetal"], UV_GUN, bevel=0.014, rot_euler_g=(0.0, +16.0, 0.0))
    add_box(bm_dash, (+0.50, 1.736, +2.06), (0.56, 0.024, 0.34), m_idx["gunmetal"], UV_GUN, bevel=0.008, rot_euler_g=(+2.0, +16.0, 0.0))
    # Port outer shoulder vent fairing
    add_box(bm_dash, (+0.86, 1.565, +1.88), (0.28, 0.19, 0.26), m_idx["gunmetal"], UV_GUN, bevel=0.014, rot_euler_g=(0.0, +34.0, 0.0))

    # Starboard (-X) Passenger Avionics Wing (square toward passenger eye @ x=-0.46!)
    add_box(bm_dash, (-0.50, 1.555, +2.09), (0.52, 0.22, 0.26), m_idx["gunmetal"], UV_GUN, bevel=0.014, rot_euler_g=(0.0, -8.0, 0.0))
    add_box(bm_dash, (-0.49, 1.736, +2.05), (0.56, 0.024, 0.34), m_idx["gunmetal"], UV_GUN, bevel=0.008, rot_euler_g=(+2.0, -8.0, 0.0))
    # Starboard outer co-pilot checklist shelf (cleanly angled flat top @ y=1.635 for Velcro checklist card!)
    add_box(bm_dash, (-0.86, 1.555, +1.82), (0.28, 0.14, 0.30), m_idx["gunmetal"], UV_GUN, bevel=0.014, rot_euler_g=(0.0, -28.0, 0.0))

    # Slim Structural Center Pedestal Spine (x in [-0.14, +0.14] -> keeps BOTH side footwell chin windows wide open!)
    add_box(bm_dash, (0.0, 1.20, +1.68), (0.28, 0.48, 0.66), m_idx["gunmetal"], UV_GUN, bevel=0.014)
    # Angled upper control deck lid (y_top ~ 1.43..1.47 sloping cleanly up toward center MFD!)
    add_box(bm_dash, (0.0, 1.440, +1.64), (0.30, 0.036, 0.56), m_idx["gunmetal"], UV_GUN, bevel=0.008, rot_euler_g=(+8.0, 0.0, 0.0))
    # Brushed titanium side accent rails on center pedestal
    for sx in (+1.0, -1.0):
        add_box(bm_dash, (sx * 0.148, 1.446, +1.64), (0.012, 0.022, 0.54), m_idx["gunmetal"], UV_AL, bevel=0.002, rot_euler_g=(+8.0, 0.0, 0.0))
        # Structural knee-braces supporting cantilevered dash pods cleanly to floor sill
        add_cyl_between(bm_dash, (sx * 0.14, 0.99, +2.02), (sx * 0.44, 1.45, +2.04), 0.020, 0.018, 8, m_idx["gunmetal"], UV_AL)
        add_cyl_between(bm_dash, (sx * 0.92, 1.49, +1.70), (sx * 0.78, 1.00, +1.88), 0.020, 0.018, 8, m_idx["gunmetal"], UV_AL)

    # --- 2B. THREE CRISP ILLUMINATED 2K BACKLIT MFDS (POSITIVE PITCH = TILTED UP TOWARD EYES!) ---
    # 1. Port Driver Primary Flight & Vehicle Display ("MERIDIAN // MOB-SEV-01")
    add_angled_mfd_unit(
        bm_dash, (+0.48, 1.568, +1.91), 0.40, 0.245, 0.042,
        pitch_deg=+22.0, yaw_deg=+16.0,
        m_idx=m_idx, uv_screen=UV_MFD_PRIMARY, uv_gun=UV_GUN, uv_al=UV_AL,
    )
    # 2. Center Arcadia Planitia Navigation MFD ("PAD 2 SHIP-05 -> HAB 2 ARCADIA OUTPOST")
    add_angled_mfd_unit(
        bm_dash, (0.00, 1.572, +1.96), 0.42, 0.250, 0.042,
        pitch_deg=+22.0, yaw_deg=+6.0,
        m_idx=m_idx, uv_screen=UV_MFD_NAV, uv_gun=UV_GUN, uv_al=UV_AL,
    )
    # 3. Starboard Passenger Status Display ("ARRIVAL SHUTTLE // AUTOPILOT ENGAGED") — directly ahead of passenger!
    add_angled_mfd_unit(
        bm_dash, (-0.48, 1.568, +1.88), 0.40, 0.245, 0.042,
        pitch_deg=+24.0, yaw_deg=-4.0,
        m_idx=m_idx, uv_screen=UV_MFD_PASSENGER, uv_gun=UV_GUN, uv_al=UV_AL,
    )

    # --- 2C. Glowing Status LED Strip, Physical Toggle Switch Banks & Crimson Guarded Master Switch ---
    # Backlit Status LED & Legend Plate proudly mounted on sloped center console deck (+14 mm clear above lid!)
    # Note: console lid slopes up toward +Z at +8 deg: at z=1.74, top_y = 1.440 + 0.018 + (1.74-1.64)*tan(8 deg) = 1.472!
    add_quad_facing(
        bm_dash,
        (+0.132, 1.472, +1.700), (-0.132, 1.472, +1.700),
        (-0.132, 1.494, +1.850), (+0.132, 1.494, +1.850),
        (0.0, 0.99, -0.14), m_idx["mfd"], UV_LED_BAR,
    )
    # Row of 7 physical brushed-titanium toggle bat-switches mounted cleanly proud on center deck @ z = 1.62!
    for k in range(7):
        sx_sw = -0.105 + k * 0.035
        y_base = 1.456
        add_cyl_between(bm_dash, (sx_sw, y_base, +1.615), (sx_sw, y_base + 0.014, +1.615), 0.007, 0.006, 8, m_idx["gunmetal"], UV_AL)
        tilt = 0.010 if (k % 2 == 0) else -0.008
        add_cyl_between(bm_dash, (sx_sw, y_base + 0.012, +1.615), (sx_sw, y_base + 0.044, +1.615 + tilt), 0.0035, 0.0045, 6, m_idx["gunmetal"], UV_AL)
    # Crimson Anodized Guarded Master Power Flip-Cover Switch proud on center console @ z = 1.51!
    add_box(bm_dash, (+0.095, 1.456, +1.510), (0.046, 0.014, 0.068), m_idx["gunmetal"], UV_AL, bevel=0.002, rot_euler_g=(+8.0, 0.0, 0.0))
    add_box(bm_dash, (+0.095, 1.474, +1.510), (0.038, 0.024, 0.058), m_idx["gunmetal"], UV_RED, bevel=0.004, rot_euler_g=(+8.0, 0.0, 0.0))

    # --- 2D. Port Driver 3-Axis Drive-by-Wire Aerospace Joystick / Yoke (Clearly visible when glancing left!) ---
    jx, jy, jz = +0.22, 1.445, +1.42
    # Pedestal & pleated rubber dust boot
    add_cyl_between(bm_dash, (jx, jy - 0.02, jz), (jx, jy + 0.025, jz), 0.052, 0.042, 12, m_idx["gunmetal"], UV_AL)
    for bi in range(3):
        y0 = jy + 0.022 + bi * 0.018
        add_cyl_between(bm_dash, (jx, y0, jz), (jx, y0 + 0.009, jz), 0.036, 0.044, 10, m_idx["gunmetal"], UV_RUBBER)
        add_cyl_between(bm_dash, (jx, y0 + 0.009, jz), (jx, y0 + 0.018, jz), 0.044, 0.034, 10, m_idx["gunmetal"], UV_RUBBER)
    # Sculpted canted flight-stick shaft, ergonomic handgrip, thumb hat & orange trigger
    add_cyl_between(bm_dash, (jx, jy + 0.072, jz), (jx, jy + 0.215, jz + 0.032), 0.021, 0.025, 12, m_idx["gunmetal"], UV_GUN)
    add_box(bm_dash, (jx, jy + 0.228, jz + 0.038), (0.058, 0.046, 0.052), m_idx["gunmetal"], UV_GUN, bevel=0.010, rot_euler_g=(14.0, 0.0, 0.0))
    add_cyl_between(bm_dash, (jx, jy + 0.242, jz + 0.020), (jx, jy + 0.256, jz + 0.006), 0.012, 0.015, 8, m_idx["gunmetal"], UV_AL)
    add_box(bm_dash, (jx, jy + 0.175, jz + 0.052), (0.014, 0.034, 0.018), m_idx["gunmetal"], UV_ORANGE, bevel=0.003)

    # Port Driver Footwell Drive Pedals (visible down-left!)
    for px_p in (+0.34, +0.54):
        add_box(bm_dash, (px_p, 1.045, +1.84), (0.095, 0.12, 0.018), m_idx["gunmetal"], UV_AL, bevel=0.004, rot_euler_g=(+42.0, 0.0, 0.0))
        add_cyl_between(bm_dash, (px_p, 0.96, +1.88), (px_p, 1.04, +1.85), 0.010, 0.010, 6, m_idx["gunmetal"], UV_GUN)

    # --- 2E. Gimbaled Zero-G/0.38g Aerospace Mug Holder + Brushed-Steel Thermal Tumbler! ---
    mx, my, mz = -0.075, 1.446, +1.46
    add_torus_ring(bm_dash, (mx, my + 0.048, mz), (0.0, 1.0, 0.0), 0.046, 0.006, 16, 6, m_idx["gunmetal"], UV_AL)
    add_torus_ring(bm_dash, (mx, my + 0.048, mz), (0.0, 1.0, 0.0), 0.054, 0.005, 16, 6, m_idx["gunmetal"], UV_GUN)
    for sx_g in (-1.0, 1.0):
        add_cyl_between(bm_dash, (mx + sx_g * 0.056, my - 0.005, mz), (mx + sx_g * 0.056, my + 0.054, mz), 0.005, 0.005, 6, m_idx["gunmetal"], UV_AL)
    # Brushed-steel Meridian thermal tumbler seated cleanly inside gimbal ring
    add_cyl_between(bm_dash, (mx, my - 0.002, mz), (mx, my + 0.125, mz), 0.034, 0.040, 14, m_idx["gunmetal"], UV_AL)
    add_cyl_between(bm_dash, (mx, my + 0.124, mz), (mx, my + 0.140, mz), 0.041, 0.039, 14, m_idx["gunmetal"], UV_RUBBER)
    add_box(bm_dash, (mx, my + 0.143, mz - 0.016), (0.022, 0.008, 0.018), m_idx["gunmetal"], UV_ORANGE, bevel=0.002)

    # --- 2F. Starboard Co-Pilot Velcro Arrival Checklist Card + Anodized Orange Passenger Grab Bar ---
    # Velcro checklist card cleanly mounted PROUD on TOP of starboard shelf @ (-0.84, 1.655, +1.79), tilted +56 deg UP toward passenger eye!
    cl_rot = geuler_yxz(pitch_x_deg=+56.0, yaw_y_deg=-26.0, roll_z_deg=0.0).to_matrix().to_4x4()
    cl_c = gvec(-0.84, 1.655, +1.79)
    cl_xf = Matrix.Translation(cl_c) @ cl_rot

    def cl_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        wb = cl_xf @ gvec(lx, ly, lz)
        return (float(wb.x), float(wb.z), float(-wb.y))

    add_box(bm_dash, (-0.84, 1.652, +1.79), (0.21, 0.155, 0.008), m_idx["gunmetal"], UV_GUN, bevel=0.002, rot_euler_g=(+56.0, -26.0, 0.0))
    cl_n = cl_rot.to_3x3() @ gvec(0.0, 0.0, -1.0)
    add_quad_facing(
        bm_dash,
        cl_pt(+0.100, -0.072, -0.005), cl_pt(-0.100, -0.072, -0.005),
        cl_pt(-0.100, +0.072, -0.005), cl_pt(+0.100, +0.072, -0.005),
        (float(cl_n.x), float(cl_n.z), float(-cl_n.y)),
        m_idx["mfd"], UV_CHECKLIST,
    )

    # Starboard Passenger Anodized Safety-Orange Dash Grab Bar (right below passenger MFD!)
    add_cyl_between(bm_dash, (-0.28, 1.425, +1.76), (-0.70, 1.425, +1.68), 0.015, 0.015, 10, m_idx["gunmetal"], UV_ORANGE)
    add_cyl_between(bm_dash, (-0.28, 1.425, +1.76), (-0.28, 1.445, +1.86), 0.013, 0.013, 8, m_idx["gunmetal"], UV_AL)
    add_cyl_between(bm_dash, (-0.70, 1.425, +1.68), (-0.70, 1.445, +1.78), 0.013, 0.013, 8, m_idx["gunmetal"], UV_AL)

    # --- 2G. Overhead Canopy Brow Switch Panel, Illuminated Annunciators & Orange 0.38g Grab Handles ---
    # Sleek cantilevered overhead console tucked cleanly under B_top brow (y = 2.50..2.60, z = +1.84..+2.04)
    # Tilted DOWNWARD (-28 deg X) so all 8 glowing NASA annunciator tiles & toggle switches face crew eyes crisply!
    add_box(bm_dash, (0.0, 2.548, +1.94), (0.88, 0.072, 0.21), m_idx["gunmetal"], UV_GUN, bevel=0.010, rot_euler_g=(-28.0, 0.0, 0.0))
    ov_rot = geuler_yxz(pitch_x_deg=-28.0, yaw_y_deg=0.0, roll_z_deg=0.0).to_matrix().to_4x4()
    ov_c = gvec(0.0, 2.532, +1.832)
    ov_xf = Matrix.Translation(ov_c) @ ov_rot

    def ov_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        wb = ov_xf @ gvec(lx, ly, lz)
        return (float(wb.x), float(wb.z), float(-wb.y))

    ov_n = ov_rot.to_3x3() @ gvec(0.0, 0.0, -1.0)
    add_quad_facing(
        bm_dash,
        ov_pt(+0.38, -0.036, -0.004), ov_pt(-0.38, -0.036, -0.004),
        ov_pt(-0.38, +0.036, -0.004), ov_pt(+0.38, +0.036, -0.004),
        (float(ov_n.x), float(ov_n.z), float(-ov_n.y)),
        m_idx["mfd"], UV_ANNUN_OVERHD,
    )
    # 6 physical overhead toggle switches below annunciators (proud on underside facing down-back!)
    for k in range(6):
        ox_sw = -0.25 + k * 0.10
        add_cyl_between(bm_dash, (ox_sw, 2.505, +1.93), (ox_sw, 2.478, +1.91), 0.005, 0.004, 6, m_idx["gunmetal"], UV_AL)

    # Iconic Anodized Safety-Orange Overhead & A-Pillar 0.38g Grab Handles!
    for sx in (+1.0, -1.0):
        # Overhead brow grab bar
        add_cyl_between(bm_dash, (sx * 0.42, 2.465, +1.62), (sx * 0.68, 2.420, +1.50), 0.015, 0.015, 10, m_idx["gunmetal"], UV_ORANGE)
        add_cyl_between(bm_dash, (sx * 0.42, 2.465, +1.62), (sx * 0.42, 2.560, +1.64), 0.012, 0.012, 6, m_idx["gunmetal"], UV_AL)
        add_cyl_between(bm_dash, (sx * 0.68, 2.420, +1.50), (sx * 0.72, 2.515, +1.52), 0.012, 0.012, 6, m_idx["gunmetal"], UV_AL)
        # Side A-pillar entry grab handle (beside side panoramic window!)
        add_cyl_between(bm_dash, (sx * 1.04, 1.84, +1.34), (sx * 1.04, 2.18, +1.34), 0.014, 0.014, 8, m_idx["gunmetal"], UV_ORANGE)
        for gy_h in (1.84, 2.18):
            add_cyl_between(bm_dash, (sx * 1.13, gy_h, +1.30), (sx * 1.04, gy_h, +1.34), 0.011, 0.011, 6, m_idx["gunmetal"], UV_AL)

    finalize_mesh_obj("Cockpit_Avionics_Dashboard", bm_dash, mat_list, root_obj)

    # =========================================================================
    # 3. TWIN CONTOURED NASA AEROSPACE CREW SEATS (PORT DRIVER + STBD PASSENGER)
    # =========================================================================
    print("[GEO] Building Twin Contoured Aerospace Crew Seats (Driver + Passenger)...")
    bm_seats = bmesh.new()
    # Port (+X = +0.46) Driver Seat — fully visible when passenger glances left!
    add_crew_seat(bm_seats, +0.46, +0.86, False, m_idx, UV_GUN, UV_AL, UV_ORANGE, UV_SEAT_PAD, UV_SEAT_WEB)
    # Starboard (-X = -0.46) Passenger Seat — cleanly behind/below Eye (-0.46, 2.02, 1.05)!
    add_crew_seat(bm_seats, -0.46, +0.84, True, m_idx, UV_GUN, UV_AL, UV_ORANGE, UV_SEAT_PAD, UV_SEAT_WEB)
    finalize_mesh_obj("Cockpit_Crew_Seats", bm_seats, mat_list, root_obj)

    # =========================================================================
    # VERIFY METRICS, CAMERA CLEARANCE, ZERO LIGHTS & EXPORT GLB!
    # =========================================================================
    bpy.context.view_layer.update()
    total_tris = 0
    used_mats = set()
    lights_count = 0
    g_min = [1e9, 1e9, 1e9]
    g_max = [-1e9, -1e9, -1e9]
    eye_g = Vector((-0.46, 2.02, 1.05))
    min_eye_dist = 1e9
    closest_obj = ""

    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            lights_count += 1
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
            d_eye = (Vector((gx, gy, gz)) - eye_g).length
            if d_eye < min_eye_dist:
                min_eye_dist = d_eye
                closest_obj = obj.name

    print("=" * 78)
    print(f"[SEV-1 COCKPIT] TOTAL TRIS      : {total_tris:,} (budget <= 22,000)")
    print(f"[SEV-1 COCKPIT] MATERIALS       : {len(used_mats)} (budget <= 6): {sorted(used_mats)}")
    print(f"[SEV-1 COCKPIT] LIGHTS IN GLB   : {lights_count} (required: 0)")
    print(f"[SEV-1 COCKPIT] GODOT BOUNDS    : min={[round(x, 3) for x in g_min]} max={[round(x, 3) for x in g_max]}")
    print(f"[SEV-1 COCKPIT] EYE CLEARANCE   : {min_eye_dist:.3f} m from (-0.46, 2.02, 1.05) (closest: {closest_obj}; near=0.05 m)")
    print("=" * 78)

    assert total_tris <= 22000, f"Exceeded 22,000 tri budget ({total_tris})"
    assert len(used_mats) <= 6, f"Exceeded 6 material budget ({len(used_mats)})"
    assert lights_count == 0, f"Lights forbidden in GLB ({lights_count})"
    assert min_eye_dist >= 0.20, f"Geometry too close to camera eye ({min_eye_dist:.3f} m on {closest_obj})"

    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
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
    glb_mb = OUT_GLB.stat().st_size / (1024.0 * 1024.0)
    print(f"[SEV-1 COCKPIT] Exported GLB -> {OUT_GLB} ({glb_mb:.2f} MB)")


if __name__ == "__main__":
    build_mob_sev_01_cockpit_interior()
