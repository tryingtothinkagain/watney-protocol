"""
Pure-Gemini-Neon AAA Bedroom Hero Prop Pack for H3 B2 — Dr. Lukas Weber
(Planetary Geophysicist, Glaciologist & Space-Weather Forecaster, Arcadia Cryo / DLR).

Generates crisp 2K scientific graphics (PIL + NumPy + DIN/Bahnschrift typography,
ZERO AI image generation) and builds 6 museum-grade hero prop meshes in Blender 5.3.1,
packed with <= 6 PBR materials and <= 12,000 triangles total into:
  game/assets/props/berths/berth_h3_b2_lukas_props.glb

Hero Prop Nodes (exact Godot Y-up coordinates & flush resting bounds):
  1. WallArt_South_SHARADRadar       (1.00 x 0.48 m, back flush at z=-0.022, front +Z)
  2. WallArt_North_AlpsAndSPE        (0.68 x 0.42 m, back flush at z=-0.022, front +Z)
  3. DeskProp_CarabinerAndIceAxePin  (y_min = 0.000, sculpted D-carabiner + paracord + ice-axe pin + barometer)
  4. DeskProp_CoreTubeAndNotebook    (y_min = 0.000, cryo core canister on acrylic cradle + Messprotokoll + pen)
  5. Caddy_ThermalFleeceAndGaiters   (y_min = 0.000, folded ice-blue fleece + alpine gaiters + rugged GPR case)
  6. ShelfTop_DLRManualsAndThermos   (y_min = 0.000, 5 DLR binders + bookend + magnetograph + titanium thermos)

Usage:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background --python tools/blender/berths/build_berth_h3_b2_lukas.py
  py tools/blender/berths/build_berth_h3_b2_lukas.py --generate-textures <out_dir>
"""

import math
import os
import subprocess
import sys
import tempfile

# ---------------------------------------------------------------------------
# ATLAS TILE DEFINITIONS (2048 x 2048 pixels, zero overlap, top-down PIL px)
# ---------------------------------------------------------------------------
ATLAS_W = 2048
ATLAS_H = 2048

TILES = {
    "sharad":      (0,    0,    1400, 672),   # 1400x672 (exact 1.00:0.48 ratio!)
    "alps":        (1400, 0,    2048, 672),   # 648x672  (B&W Bavarian/Tyrolean dawn ridge)
    "notebook":    (0,    672,  900,  1152),  # 900x480  (open German graph-paper spread)
    "nb_cover":    (0,    1152, 900,  1472),  # 900x320  (Messprotokoll dark slate cover)
    "barometer":   (900,  672,  1400, 1172),  # 500x500  (circular barometer / tau dial)
    "core_label":  (900,  1172, 1400, 1472),  # 500x300  (ARCADIA CORE #07 — 1.4 m label)
    "spe_table":   (1400, 672,  2048, 1472),  # 648x800  (laminated SPE Storm-Haven table)
    "magneto":     (0,    1472, 760,  2048),  # 760x576  (DLR Magnetograph chart)
    "binder_0":    (760,  1472, 900,  2048),  # 140x576  (DLR-01 SHARAD RADAR)
    "binder_1":    (900,  1472, 1040, 2048),  # 140x576  (DLR-02 GLACIOLOGY)
    "binder_2":    (1040, 1472, 1180, 2048),  # 140x576  (DLR-03 SPE WEATHER)
    "binder_3":    (1180, 1472, 1320, 2048),  # 140x576  (DLR-04 MET-MAST TAU)
    "binder_4":    (1320, 1472, 1460, 2048),  # 140x576  (DLR-05 GPR FIELD)
    "gpr_badge":   (1460, 1472, 2048, 1760),  # 588x288  (DLR-GPR FIELD UNIT 02 stencil)
    "fleece_patch":(1460, 1760, 1754, 2048),  # 294x288  (ARCADIA CRYO / DLR woven patch)
    "case_tech":   (1754, 1760, 2048, 2048),  # 294x288  (Case warning / calibration plate)
}


def tile_uv(name, pad_px=2.0):
    x0, y0, x1, y1 = TILES[name]
    u0 = (x0 + pad_px) / ATLAS_W
    u1 = (x1 - pad_px) / ATLAS_W
    v_top = 1.0 - (y0 + pad_px) / ATLAS_H
    v_bot = 1.0 - (y1 - pad_px) / ATLAS_H
    return (u0, v_bot, u1, v_top)


# ---------------------------------------------------------------------------
# PART 1: PURE-CODE 2K SCIENTIFIC GRAPHICS GENERATOR (PIL + NumPy)
# ---------------------------------------------------------------------------
def _load_font(filename, size):
    from PIL import ImageFont
    fonts_dir = r"C:\Windows\Fonts"
    for cand in (filename, "bahnschrift.ttf", "segoeuib.ttf", "segoeui.ttf", "arial.ttf"):
        p = os.path.join(fonts_dir, cand)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fbm_1d(n, seed, freqs=(1, 2, 4, 8, 16), amps=(0.50, 0.28, 0.14, 0.06, 0.03)):
    import numpy as np
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 1.0, n, dtype=np.float64)
    y = np.zeros(n, dtype=np.float64)
    for f, a in zip(freqs, amps):
        ph = rng.uniform(0.0, 2.0 * math.pi)
        y += a * np.sin(2.0 * math.pi * f * x + ph)
    return y


def _render_sharad_tile():
    """Museum-grade 1400x672 MRO SHARAD subsurface glacial radargram of Arcadia Planitia."""
    import numpy as np
    from PIL import Image, ImageDraw

    W, H = 1400, 672
    rng = np.random.default_rng(203807)

    # Base deep slate panel + emissive buffer
    base = Image.new("RGB", (W, H), (10, 16, 26))
    emit = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(base)
    edraw = ImageDraw.Draw(emit)

    # Radargram plot window inside panel
    px0, py0, px1, py1 = 96, 84, 1272, 574
    pw, ph = px1 - px0, py1 - py0

    # --- Procedural authentic SHARAD radar physics field ---
    xs = np.linspace(0.0, 1.0, pw, dtype=np.float64)
    ys = np.linspace(0.0, 1.0, ph, dtype=np.float64)
    yy, xx = np.meshgrid(ys, xs, indexing="ij")

    # Martian surface reflection horizon (smooth Arcadia plain with gentle basin & small rim)
    surf_y = (
        0.205
        + 0.022 * np.sin(xs * 4.8 + 0.5)
        + 0.011 * np.sin(xs * 11.5 - 1.2)
        + 0.005 * np.sin(xs * 27.0 + 0.3)
        - 0.018 * np.exp(-((xs - 0.31) / 0.045) ** 2)  # shallow buried crater rim
        + 0.014 * np.exp(-((xs - 0.72) / 0.075) ** 2)  # gentle glaciated trough
    )

    # Top of buried pure water-ice sheet (~25 m depth below surface; 0..125 m spans ~0.78 of ph)
    # 125 m = 0.78 -> 1 m = 0.00624 normalized height; 25 m = 0.156 below surface
    ice_top_y = surf_y + 0.042 + 0.010 * np.sin(xs * 7.2 + 1.4)  # ~6-10 m dry regolith mantle
    ice_core_y = surf_y + 0.148 + 0.014 * np.sin(xs * 5.6 + 0.9) # ~25 m bright pure-ice horizon (Piqueux 2019)
    ice_bot_y = (
        surf_y
        + 0.445
        + 0.048 * np.sin(xs * 3.9 + 0.8)
        + 0.020 * np.sin(xs * 9.4 - 0.6)
        - 0.055 * np.exp(-((xs - 0.14) / 0.11) ** 2)
        + 0.038 * np.exp(-((xs - 0.56) / 0.14) ** 2)
    )

    # Fine receiver speckle & along-track vertical radar column variation
    col_gain = 0.88 + 0.12 * _fbm_1d(pw, 404, freqs=(6, 17, 41, 89), amps=(0.4, 0.3, 0.2, 0.1))
    speckle = rng.normal(0.0, 1.0, (ph, pw))
    speckle_hi = rng.normal(0.0, 1.0, (ph, pw))
    # Smooth horizontal coherence for realistic radar chirp stratification
    strata_tex = (
        0.50 * np.sin((yy - surf_y[None, :]) * 145.0 + 2.8 * np.sin(xx * 13.0))
        + 0.32 * np.sin((yy - surf_y[None, :]) * 290.0 - 1.9 * np.sin(xx * 23.0 + 1.1))
        + 0.18 * np.sin((yy - surf_y[None, :]) * 520.0 + 1.2 * np.cos(xx * 37.0))
    )

    # Distance from horizons
    d_surf = yy - surf_y[None, :]
    d_top = yy - ice_top_y[None, :]
    d_core = yy - ice_core_y[None, :]
    d_bot = yy - ice_bot_y[None, :]

    # Above surface: deep dark space noise floor
    rgb = np.zeros((ph, pw, 3), dtype=np.float64)
    em_rgb = np.zeros((ph, pw, 3), dtype=np.float64)

    # Deep navy radargram base + subtle speckle
    noise_bg = np.clip(0.5 + 0.5 * speckle * 0.35, 0.0, 1.0)
    rgb[:, :, 0] = 6.0 + 7.0 * noise_bg
    rgb[:, :, 1] = 12.0 + 14.0 * noise_bg
    rgb[:, :, 2] = 24.0 + 24.0 * noise_bg

    # Sub-surface dry dusty regolith lag between surface and ice top
    in_lag = (d_surf > 0.004) & (d_top <= 0.015)
    lag_fade = np.exp(-np.maximum(0.0, d_surf) / 0.045)
    rgb[:, :, 0] += in_lag * (48.0 * lag_fade + 16.0 * np.abs(speckle_hi))
    rgb[:, :, 1] += in_lag * (28.0 * lag_fade + 12.0 * np.abs(speckle_hi))
    rgb[:, :, 2] += in_lag * (22.0 * lag_fade + 14.0 * np.abs(speckle_hi))

    # Glowing glacier-blue buried pure-ice sheet!
    in_ice = (d_top > -0.008) & (d_bot < 0.016)
    ice_t = np.clip((yy - ice_top_y[None, :]) / np.maximum(0.05, (ice_bot_y - ice_top_y)[None, :]), 0.0, 1.0)
    # Soft top/bottom envelope
    env_top = 1.0 / (1.0 + np.exp(-d_top * 140.0))
    env_bot = 1.0 / (1.0 + np.exp(d_bot * 110.0))
    ice_mask = env_top * env_bot

    # Internal layered ice stratigraphy (bright cyan-blue ridges + translucent glacier glow)
    layer_boost = 0.62 + 0.38 * np.clip(0.5 + 0.5 * strata_tex, 0.0, 1.0)
    # Depth attenuation (brightest around 15-45 m pure ice core, deeper sapphire near base)
    depth_col_r = (36.0 * (1.0 - ice_t) + 14.0 * ice_t) * layer_boost
    depth_col_g = (178.0 * (1.0 - 0.55 * ice_t) + 76.0 * ice_t) * layer_boost
    depth_col_b = (242.0 * (1.0 - 0.25 * ice_t) + 178.0 * ice_t) * layer_boost

    # Add fine crystal radar glint inside ice sheet
    ice_glint = np.clip(speckle * 0.45 + 0.2, 0.0, 1.0) * 32.0
    ice_r = (depth_col_r + ice_glint * 0.45) * ice_mask * col_gain[None, :]
    ice_g = (depth_col_g + ice_glint * 0.90) * ice_mask * col_gain[None, :]
    ice_b = (depth_col_b + ice_glint * 1.00) * ice_mask * col_gain[None, :]

    rgb[:, :, 0] = rgb[:, :, 0] * (1.0 - 0.72 * ice_mask) + ice_r
    rgb[:, :, 1] = rgb[:, :, 1] * (1.0 - 0.72 * ice_mask) + ice_g
    rgb[:, :, 2] = rgb[:, :, 2] * (1.0 - 0.72 * ice_mask) + ice_b

    em_rgb[:, :, 0] += ice_r * 0.45
    em_rgb[:, :, 1] += ice_g * 0.65
    em_rgb[:, :, 2] += ice_b * 0.75

    # Prominent internal horizon at ~25 m (Piqueux 2019 pure ice transition)
    core_line = np.exp(-((d_core / 0.011) ** 2)) * (0.75 + 0.25 * np.sin(xx * 55.0))
    rgb[:, :, 0] += core_line * 110.0
    rgb[:, :, 1] += core_line * 215.0
    rgb[:, :, 2] += core_line * 255.0
    em_rgb[:, :, 0] += core_line * 95.0
    em_rgb[:, :, 1] += core_line * 195.0
    em_rgb[:, :, 2] += core_line * 245.0

    # Basal reflector (sharp ice-to-basalt dielectric interface!)
    basal_line = np.exp(-((d_bot / 0.013) ** 2)) * (0.72 + 0.28 * col_gain[None, :])
    rgb[:, :, 0] += basal_line * 85.0
    rgb[:, :, 1] += basal_line * 185.0
    rgb[:, :, 2] += basal_line * 235.0
    em_rgb[:, :, 0] += basal_line * 70.0
    em_rgb[:, :, 1] += basal_line * 165.0
    em_rgb[:, :, 2] += basal_line * 215.0

    # Deep fractured Arcadia basalt clutter below basal reflector
    in_bed = d_bot > 0.012
    bed_fade = np.exp(-np.maximum(0.0, d_bot) / 0.22)
    bed_clutter = np.clip(0.35 + 0.45 * np.abs(speckle_hi) * (0.6 + 0.4 * strata_tex), 0.0, 1.0)
    rgb[:, :, 0] += in_bed * (22.0 * bed_fade * bed_clutter)
    rgb[:, :, 1] += in_bed * (34.0 * bed_fade * bed_clutter)
    rgb[:, :, 2] += in_bed * (56.0 * bed_fade * bed_clutter)

    # Subtle subsurface hyperbolic diffraction arcs (classic real SHARAD clutter signature!)
    for hx, hy, hw, amp in [(0.24, 0.36, 0.045, 55.0), (0.63, 0.49, 0.055, 65.0), (0.81, 0.38, 0.040, 48.0)]:
        hyp_y = hy + 0.14 * np.sqrt(1.0 + ((xx - hx) / hw) ** 2) - 0.14
        hyp_g = np.exp(-((yy - hyp_y) / 0.008) ** 2) * np.exp(-((xx - hx) / (hw * 2.1)) ** 2)
        rgb[:, :, 0] += hyp_g * amp * 0.4
        rgb[:, :, 1] += hyp_g * amp * 0.85
        rgb[:, :, 2] += hyp_g * amp * 1.1

    # CRISP ORANGE SURFACE REFLECTION HORIZON (hero signature!)
    surf_halo = np.exp(-((d_surf / 0.016) ** 2))
    surf_core = np.exp(-((d_surf / 0.0055) ** 2))
    rgb[:, :, 0] = rgb[:, :, 0] * (1.0 - 0.85 * surf_core) + surf_halo * 225.0 + surf_core * 255.0
    rgb[:, :, 1] = rgb[:, :, 1] * (1.0 - 0.85 * surf_core) + surf_halo * 105.0 + surf_core * 172.0
    rgb[:, :, 2] = rgb[:, :, 2] * (1.0 - 0.85 * surf_core) + surf_halo * 28.0 + surf_core * 72.0

    em_rgb[:, :, 0] += surf_halo * 180.0 + surf_core * 255.0
    em_rgb[:, :, 1] += surf_halo * 84.0 + surf_core * 155.0
    em_rgb[:, :, 2] += surf_halo * 20.0 + surf_core * 52.0

    radar_img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    radar_emit = Image.fromarray(np.clip(em_rgb, 0, 255).astype(np.uint8), "RGB")
    base.paste(radar_img, (px0, py0))
    emit.paste(radar_emit, (px0, py0))

    # Fonts (German DIN / Bahnschrift + Consolas telemetry)
    f_title = _load_font("bahnschrift.ttf", 31)
    f_sub   = _load_font("consolab.ttf", 19)
    f_axis  = _load_font("consola.ttf", 17)
    f_annot = _load_font("bahnschrift.ttf", 19)
    f_small = _load_font("consola.ttf", 15)

    # Top header bar & DLR geometric mark
    draw.rectangle([0, 0, W, 68], fill=(11, 17, 27))
    draw.line([0, 68, W, 68], fill=(54, 178, 240), width=3)
    edraw.line([0, 68, W, 68], fill=(40, 145, 210), width=2)

    # Crisp stylized DLR twin-diamond emblem on top-left
    lx, ly = 26, 17
    pts1 = [(lx + 16, ly), (lx + 32, ly + 16), (lx + 16, ly + 32), (lx, ly + 16)]
    pts2 = [(lx + 30, ly + 4), (lx + 46, ly + 20), (lx + 30, ly + 36), (lx + 14, ly + 20)]
    draw.polygon(pts1, outline=(88, 206, 255), width=2)
    draw.polygon(pts2, outline=(232, 242, 250), width=2)
    edraw.polygon(pts1, outline=(55, 165, 225), width=2)

    header_txt = "DLR / MRO-SHARAD · ARCADIA ICE SHEET (43.82° N)"
    draw.text((88, 18), header_txt, font=f_title, fill=(236, 246, 255))
    edraw.text((88, 18), header_txt, font=f_title, fill=(140, 200, 235))

    meta_txt = "ORBIT 58412 · 20 MHz CHIRP · εr = 3.15"
    draw.text((970, 24), meta_txt, font=f_sub, fill=(125, 198, 238))
    edraw.text((970, 24), meta_txt, font=f_sub, fill=(75, 140, 185))

    # Plot border + fine coordinate gridlines
    draw.rectangle([px0, py0, px1, py1], outline=(76, 145, 192), width=2)
    edraw.rectangle([px0, py0, px1, py1], outline=(35, 85, 125), width=1)

    # Depth gridlines (surface at ~0.205 -> 0 m; each 25 m = 0.156 * ph)
    surf_ref_px = py0 + int(0.205 * ph)
    depth_step_px = int(0.156 * ph)
    for d_idx, dm in enumerate([0, 25, 50, 75, 100]):
        gy = surf_ref_px + d_idx * depth_step_px
        if py0 < gy < py1:
            for gx in range(px0 + 6, px1 - 4, 14):
                draw.line([gx, gy, min(gx + 6, px1 - 2), gy], fill=(75, 132, 170), width=1)
            draw.line([px0 - 8, gy, px0, gy], fill=(140, 200, 235), width=2)
            lbl = f"{dm:3d} m"
            draw.text((22, gy - 9), lbl, font=f_axis, fill=(176, 214, 238))
            edraw.text((22, gy - 9), lbl, font=f_axis, fill=(85, 125, 155))

    # Latitude gridlines along bottom
    lats = [
        (0.08, "43.40° N"),
        (0.28, "43.60° N"),
        (0.50, "43.82° N"),
        (0.72, "44.00° N"),
        (0.92, "44.20° N"),
    ]
    for fx, ltxt in lats:
        gx = px0 + int(fx * pw)
        for gy in range(py0 + 6, py1 - 4, 14):
            draw.line([gx, gy, gx, min(gy + 6, py1 - 2)], fill=(65, 118, 152), width=1)
        draw.line([gx, py1, gx, py1 + 8], fill=(140, 200, 235), width=2)
        col = (255, 175, 86) if "43.82" in ltxt else (176, 214, 238)
        draw.text((gx - 38, py1 + 12), ltxt, font=f_axis, fill=col)
        if "43.82" in ltxt:
            edraw.text((gx - 38, py1 + 12), ltxt, font=f_axis, fill=(175, 105, 45))

    # Outpost marker crosshair at 43.82 deg N (fx = 0.50)
    bx = px0 + int(0.50 * pw)
    bsurf = py0 + int(surf_y[int(0.50 * pw)] * ph)
    for gy in range(py0 + 4, py1 - 4, 10):
        draw.line([bx, gy, bx, min(gy + 5, py1 - 2)], fill=(255, 194, 112), width=2)
    edraw.line([bx, bsurf - 22, bx, bsurf + 22], fill=(210, 130, 55), width=2)
    # Diamond site marker
    r = 8
    dpts = [(bx, bsurf - r), (bx + r, bsurf), (bx, bsurf + r), (bx - r, bsurf)]
    draw.polygon(dpts, fill=(255, 165, 62), outline=(255, 245, 225), width=2)
    edraw.polygon(dpts, fill=(220, 125, 45), outline=(255, 220, 180), width=2)

    # Crisp scientific callouts with clean dark backing pills & leader lines
    def _callout(tx, ty, text, target_x, target_y, accent_col):
        bb = draw.textbbox((0, 0), text, font=f_annot)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pad = 8
        draw.line([tx, ty + th // 2, target_x, target_y], fill=accent_col, width=2)
        draw.ellipse([target_x - 4, target_y - 4, target_x + 4, target_y + 4], fill=accent_col)
        draw.rectangle([tx - pad, ty - 4, tx + tw + pad, ty + th + 6], fill=(9, 16, 26), outline=accent_col, width=2)
        draw.text((tx, ty), text, font=f_annot, fill=(235, 246, 255))
        edraw.text((tx, ty), text, font=f_annot, fill=(int(accent_col[0]*0.65), int(accent_col[1]*0.65), int(accent_col[2]*0.65)))

    _callout(bx + 26, py0 + 18, "SURFACE HORIZON · ARCADIA BASE", bx + 10, bsurf - 4, (255, 152, 68))
    _callout(px0 + 48, py0 + 205, "BURIED PURE ICE (~25 m · Piqueux 2019)", px0 + 365, py0 + int(ice_core_y[365] * ph), (72, 214, 255))
    _callout(px0 + 740, py0 + 392, "BASAL REFLECTOR (~74 m · εr = 3.15)", px0 + 690, py0 + int(ice_bot_y[690] * ph), (112, 212, 255))

    # Right-side radar power color bar (-40 to 0 dB)
    cbx0, cby0, cbx1, cby1 = 1300, 108, 1326, 540
    for j in range(cby1 - cby0):
        t = 1.0 - j / float(cby1 - cby0)  # 1=top (0 dB orange), 0=bottom (-40 dB navy)
        if t > 0.78:
            u = (t - 0.78) / 0.22
            c = (int(90 + 165 * u), int(195 - 50 * u), int(245 - 190 * u))
        elif t > 0.30:
            u = (t - 0.30) / 0.48
            c = (int(16 + 74 * u), int(78 + 117 * u), int(158 + 87 * u))
        else:
            u = t / 0.30
            c = (int(6 + 10 * u), int(12 + 66 * u), int(24 + 134 * u))
        draw.line([cbx0, cby0 + j, cbx1, cby0 + j], fill=c)
        edraw.line([cbx0, cby0 + j, cbx1, cby0 + j], fill=(int(c[0]*0.45), int(c[1]*0.45), int(c[2]*0.45)))
    draw.rectangle([cbx0, cby0, cbx1, cby1], outline=(110, 175, 212), width=1)
    draw.text((1290, 82), "dB", font=f_small, fill=(185, 220, 240))
    for frac, lbl in [(0.0, "0"), (0.5, "-20"), (1.0, "-40")]:
        ly = cby0 + int(frac * (cby1 - cby0)) - 7
        draw.text((1334, ly), lbl, font=f_small, fill=(176, 214, 238))

    # Footer bar & scale bar
    draw.line([24, 622, W - 24, 622], fill=(42, 76, 106), width=1)
    # 20 km scale bar
    draw.line([96, 646, 276, 646], fill=(220, 238, 250), width=3)
    draw.line([96, 638, 96, 654], fill=(220, 238, 250), width=2)
    draw.line([276, 638, 276, 654], fill=(220, 238, 250), width=2)
    draw.text((290, 636), "20 km ALONG-TRACK", font=f_small, fill=(185, 218, 238))
    draw.text((740, 636), "DLR INSTITUT FÜR PLANETENFORSCHUNG · ARCADIA CRYO", font=f_small, fill=(142, 186, 214))

    return base, emit


def _render_alps_tile():
    """High-contrast B&W Ansel-Adams-grade Bavarian/Tyrolean Alpine ridge at dawn (648x672).
    Uses a genuine ridged-multifractal Alpine heightfield with true perspective mountain
    ray-marching, directional dawn sun shading, snow-covered couloirs, and valley mist."""
    import numpy as np
    from PIL import Image, ImageDraw

    W, H = 648, 672
    mat_col = (238, 236, 230)
    img = Image.new("RGB", (W, H), mat_col)
    draw = ImageDraw.Draw(img)

    mx, my_top, my_bot = 42, 42, 78
    pw, ph = W - 2 * mx, H - my_top - my_bot

    rng = np.random.default_rng(198709)

    # Fast vectorized 2D value-noise & ridged Alpine multifractal terrain generator
    def _vnoise2(x, y, seed):
        ix = np.floor(x).astype(np.int64)
        iy = np.floor(y).astype(np.int64)
        fx = x - ix
        fy = y - iy
        ux = fx * fx * (3.0 - 2.0 * fx)
        uy = fy * fy * (3.0 - 2.0 * fy)

        def _h(a, b):
            v = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
            return v - np.floor(v)

        c00 = _h(ix, iy)
        c10 = _h(ix + 1, iy)
        c01 = _h(ix, iy + 1)
        c11 = _h(ix + 1, iy + 1)
        x0 = c00 + (c10 - c00) * ux
        x1 = c01 + (c11 - c01) * ux
        return x0 + (x1 - x0) * uy

    def _ridged_alpine(u, v, seed, octaves=5):
        val = np.zeros_like(u, dtype=np.float64)
        amp = 0.55
        freq = 1.0
        weight = np.ones_like(u, dtype=np.float64)
        for o in range(octaves):
            n = 1.0 - 2.0 * np.abs(_vnoise2(u * freq + o * 5.3, v * freq - o * 3.7, seed + o * 19) - 0.5)
            n = n * n * weight
            weight = np.clip(n * 1.8, 0.15, 1.0)
            val += amp * n
            freq *= 2.08
            amp *= 0.48
        return val

    # Build a crisp perspective-projected Alpine massif (Karwendel / Watzmann dawn vista)
    # 3 depth-ordered mountain ranges painted back-to-front with true 3D surface normals!
    xs = np.linspace(0.0, 1.0, pw, dtype=np.float64)
    ys = np.linspace(0.0, 1.0, ph, dtype=np.float64)
    yy, xx = np.meshgrid(ys, xs, indexing="ij")

    # Dramatic B&W dawn sky: deep obsidian-slate zenith -> luminous silver-white dawn horizon
    sky = 28.0 + 206.0 * np.power(np.clip((yy - 0.04) / 0.62, 0.0, 1.0), 1.65)
    # Soft backlit lenticular/cirrus clouds catching dawn sun behind peaks
    c_noise = _vnoise2(xx * 4.5, yy * 14.0, 71) * 0.6 + _vnoise2(xx * 9.5, yy * 26.0, 83) * 0.4
    cloud = np.exp(-((yy - 0.23) / 0.10) ** 2) * np.clip((c_noise - 0.42) * 2.2, 0.0, 1.0)
    sky = np.clip(sky + cloud * 58.0, 0.0, 252.0)
    # Bright dawn sun glow rising behind the East saddle (x = 0.74)
    dawn_glow = np.exp(-(((xx - 0.74) / 0.26) ** 2 + ((yy - 0.48) / 0.16) ** 2))
    sky = np.clip(sky + dawn_glow * 52.0, 0.0, 255.0)

    luma = sky.copy()

    # Directional low-angle dawn sunlight from upper-right (East)
    L = np.array([0.82, 0.36, 0.44], dtype=np.float64)
    L /= np.linalg.norm(L)

    def _render_range(peaks, seed, base_y, height_scale, rock_dark, rock_lit, snow_lvl, mist_y, mist_amt, z_stretch):
        nonlocal luma
        # Construct true 2D mountain surface relief h(x, depth) where each peak has sharp arête ridges
        # sweeping downward from the summit into glacial cirques & couloirs!
        # Compute crest profile y_crest(x)
        crest = np.full(pw, base_y, dtype=np.float64)
        for px, py, sl, sr in peaks:
            ridge = py + np.maximum(0.0, px - xs) * sl + np.maximum(0.0, xs - px) * sr
            crest = np.minimum(crest, ridge)
        # Jagged rocky arête noise along crest
        c_jag = _ridged_alpine(xs * 5.2, np.full_like(xs, seed * 0.13), seed, octaves=4)
        crest = np.clip(crest - (c_jag - 0.45) * height_scale * 0.32, 0.10, 0.94)

        mask = yy >= crest[None, :]
        depth = np.maximum(0.0, yy - crest[None, :])

        # Create real 2D terrain heightfield H(x, y) below the crest:
        # macro ridge spine + carved diagonal couloirs + limestone stratification
        u_grid = xx * 4.8
        v_grid = depth * z_stretch
        # Macro slope from crest gradient (gives true East-facing vs West-facing mountain flanks!)
        macro_slope = np.cumsum(np.gradient(crest))  # smooth peak elevation proxy
        macro_h = (base_y - crest[None, :]) * np.exp(-depth * 2.2)
        relief = _ridged_alpine(u_grid, v_grid, seed + 50, octaves=5)
        fine_rock = _vnoise2(xx * 28.0, depth * 36.0, seed + 99) - 0.5
        H_field = macro_h * 2.2 + relief * 0.34 + fine_rock * 0.03

        # True 3D surface normal from spatial derivatives of H_field!
        dHy, dHx = np.gradient(H_field)
        # Scale derivatives for realistic Alpine cliff steepness
        nx = -dHx * 145.0
        ny = -dHy * 95.0
        nz = np.ones_like(nx)
        nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx /= nlen; ny /= nlen; nz /= nlen

        # Crisp Ansel-Adams directional dawn lighting!
        ndotl = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0.0, 1.0)
        # Enhance dramatic rock contrast (S-curve)
        ndotl_hi = np.power(ndotl, 0.85)
        # Slope & elevation snow retention (snow clings to gentler ledges, couloirs, and sunlit upper faces)
        steepness = 1.0 - nz
        snow_factor = np.clip((0.72 - steepness) * 2.4 + (0.28 - depth) * 1.4 + (relief - 0.42) * 1.2, 0.0, 1.0)
        snow_mask = np.clip((snow_factor - snow_lvl) * 3.8, 0.0, 1.0)

        # Bare limestone tone vs bright dawn-lit snowfield tone
        rock = rock_dark + (rock_lit - rock_dark) * ndotl_hi
        snow = (rock_dark * 0.65 + 78.0) + (248.0 - (rock_dark * 0.65 + 78.0)) * np.power(ndotl, 0.72)
        tone = rock * (1.0 - snow_mask) + snow * snow_mask

        # Crisp dawn silver rim-light along the jagged skyline crest
        rim = np.exp(-depth / 0.011) * (42.0 + 48.0 * ndotl)
        tone = np.clip(tone + rim, 8.0, 252.0)

        # Luminous alpine valley dawn mist pooling cleanly in the glacial valleys
        mist = np.clip((yy - mist_y) / max(0.10, 1.0 - mist_y), 0.0, 1.0)
        mist = np.power(mist, 1.45) * mist_amt
        tone = tone * (1.0 - mist) + 214.0 * mist

        luma = np.where(mask, tone, luma)

    # Layer 1: Distant hazy Tyrolean horizon range
    _render_range(
        peaks=[(0.14, 0.44, 0.55, 0.52), (0.58, 0.40, 0.58, 0.46), (0.88, 0.43, 0.48, 0.58)],
        seed=101, base_y=0.74, height_scale=0.14,
        rock_dark=96.0, rock_lit=198.0, snow_lvl=0.42, mist_y=0.48, mist_amt=0.62, z_stretch=5.5,
    )
    # Layer 2: HERO Bavarian/Tyrolean Karwendel / Watzmann dawn massif!
    _render_range(
        peaks=[
            (0.06, 0.50, 0.80, 0.70),
            (0.35, 0.23, 0.94, 0.82),  # Iconic jagged main peak (Watzmann-Mittelspitze)
            (0.55, 0.34, 0.82, 0.92),  # Secondary horn spire
            (0.83, 0.38, 0.76, 0.84),  # East limestone bastion
        ],
        seed=217, base_y=0.86, height_scale=0.22,
        rock_dark=16.0, rock_lit=178.0, snow_lvl=0.48, mist_y=0.66, mist_amt=0.52, z_stretch=7.2,
    )
    # Layer 3: Foreground dark shadowed pine/scree valley ridge framing lower corners
    _render_range(
        peaks=[(0.0, 0.72, 0.35, 0.48), (1.0, 0.70, 0.52, 0.35)],
        seed=331, base_y=0.96, height_scale=0.10,
        rock_dark=10.0, rock_lit=74.0, snow_lvl=0.82, mist_y=0.92, mist_amt=0.12, z_stretch=9.0,
    )

    # Authentic silver-gelatin darkroom grain + delicate edge vignette
    grain = rng.normal(0.0, 3.2, (ph, pw))
    vig = 1.0 - 0.15 * (((xx - 0.5) * 1.75) ** 2 + ((yy - 0.5) * 1.75) ** 2)
    luma = np.clip((luma + grain) * vig, 6.0, 250.0).astype(np.uint8)

    photo_arr = np.stack([
        np.clip(luma.astype(np.float32) * 0.985, 0, 255).astype(np.uint8),
        luma,
        np.clip(luma.astype(np.float32) * 1.015, 0, 255).astype(np.uint8),
    ], axis=-1)
    photo = Image.fromarray(photo_arr, "RGB")

    # Recessed gallery mat bevel shadow + crisp photo mount
    draw.rectangle([mx - 3, my_top - 3, W - mx + 3, H - my_bot + 3], fill=(184, 182, 176))
    draw.rectangle([mx - 1, my_top - 1, W - mx + 1, H - my_bot + 1], fill=(55, 58, 62))
    img.paste(photo, (mx, my_top))

    f_cap = _load_font("bahnschrift.ttf", 18)
    cap = "KARWENDEL / TIROL  ·  05:42 MEZ"
    bb = draw.textbbox((0, 0), cap, font=f_cap)
    cw = bb[2] - bb[0]
    draw.text(((W - cw) // 2, H - my_bot + 26), cap, font=f_cap, fill=(76, 80, 86))
    return img


def _render_spe_table_tile():
    """Crisp laminated Solar Proton Event (SPE) Storm-Haven Threshold Table (648x800)."""
    from PIL import Image, ImageDraw

    W, H = 648, 800
    img = Image.new("RGB", (W, H), (242, 245, 248))
    draw = ImageDraw.Draw(img)

    f_h1   = _load_font("bahnschrift.ttf", 34)
    f_h2   = _load_font("bahnschrift.ttf", 22)
    f_sub  = _load_font("consolab.ttf", 17)
    f_th   = _load_font("bahnschrift.ttf", 19)
    f_cell = _load_font("consolab.ttf", 18)
    f_body = _load_font("bahnschrift.ttf", 19)
    f_sm   = _load_font("consola.ttf", 15)

    # Outer laminated margin border
    draw.rectangle([10, 10, W - 10, H - 10], outline=(38, 46, 56), width=3)

    # Header dark charcoal banner
    draw.rectangle([14, 14, W - 14, 134], fill=(22, 28, 36))
    draw.rectangle([14, 128, W - 14, 136], fill=(58, 168, 224))
    draw.text((34, 24), "SOLAR PROTON EVENT (SPE)", font=f_h1, fill=(244, 248, 252))
    draw.text((34, 68), "STORM-HAVEN THRESHOLD TABLE · H1–H3", font=f_h2, fill=(122, 206, 246))
    draw.text((34, 98), "DLR SPACE WEATHER · 48-HR FORECAST PROTOCOL", font=f_sub, fill=(182, 198, 212))

    # Table header
    tx0, ty0, tx1 = 26, 152, W - 26
    cols = [tx0, tx0 + 92, tx0 + 236, tx0 + 368, tx1]
    draw.rectangle([tx0, ty0, tx1, ty0 + 40], fill=(34, 44, 56))
    headers = ["SCALE", ">10 MeV", "HAB DOSE", "PROTOCOL"]
    for i, htxt in enumerate(headers):
        draw.text((cols[i] + 10, ty0 + 10), htxt, font=f_th, fill=(238, 244, 248))

    rows = [
        ("S1", (56, 142, 196), "10¹ pfu",  "0.04 mSv/h", "NOMINAL · LOG"),
        ("S2", (42, 158, 142), "10² pfu",  "0.18 mSv/h", "48-HR PREP"),
        ("S3", (212, 138, 28), "10³ pfu",  "0.85 mSv/h", "HALT EVA"),
        ("S4", (202, 74, 34),  "10⁴ pfu",  "3.40 mSv/h", "STORM HAVEN"),
        ("S5", (162, 28, 36),  "10⁵ pfu",  ">12 mSv/h",  "LOCK + AUTO"),
    ]
    ry = ty0 + 40
    row_h = 56
    for idx, (sc, badge_c, flux, dose, act) in enumerate(rows):
        bg = (250, 252, 254) if idx % 2 == 0 else (234, 240, 246)
        if sc in ("S4", "S5"):
            bg = (252, 238, 235) if sc == "S4" else (248, 226, 224)
        draw.rectangle([tx0, ry, tx1, ry + row_h], fill=bg, outline=(192, 202, 214), width=1)
        # Color badge pill
        draw.rectangle([cols[0] + 10, ry + 10, cols[1] - 12, ry + row_h - 10], fill=badge_c)
        draw.text((cols[0] + 28, ry + 17), sc, font=f_h2, fill=(255, 255, 255))
        draw.text((cols[1] + 10, ry + 18), flux, font=f_cell, fill=(24, 32, 42))
        draw.text((cols[2] + 10, ry + 18), dose, font=f_cell, fill=(24, 32, 42))
        act_c = (162, 28, 36) if sc in ("S4", "S5") else (24, 34, 44)
        draw.text((cols[3] + 10, ry + 18), act, font=f_th, fill=act_c)
        ry += row_h

    # Storm-Haven checklist callout box
    cy0 = ry + 18
    draw.rectangle([tx0, cy0, tx1, cy0 + 148], fill=(22, 30, 40), outline=(58, 168, 224), width=2)
    draw.rectangle([tx0, cy0, tx1, cy0 + 34], fill=(198, 68, 32))
    draw.text((tx0 + 14, cy0 + 7), "SHELTER TRIGGER:  >= 100 pfu (>10 MeV)  ·  48-HR WARNING", font=f_th, fill=(255, 250, 244))
    checks = [
        "[1]  Verify H2 Hydro A/B Doser & Probe Failsafes",
        "[2]  Top Off Water Cisterns & Seal Tunnel Hatches",
        "[3]  Retreat to Basement SHL S-01 (>= 35 g/cm²)",
    ]
    for ci, ch in enumerate(checks):
        draw.text((tx0 + 16, cy0 + 46 + ci * 32), ch, font=f_body, fill=(230, 240, 248))

    # Mini SPE flux decay plot
    gx0, gy0, gx1, gy1 = tx0, cy0 + 164, tx1, H - 56
    draw.rectangle([gx0, gy0, gx1, gy1], fill=(18, 24, 34), outline=(88, 114, 138), width=2)
    draw.text((gx0 + 12, gy0 + 8), "PROTON FLUX PROFILE (T-48h → T+72h)", font=f_sm, fill=(142, 208, 244))
    # Grid + threshold dashed red line
    thr_y = gy0 + 54
    for dx in range(gx0 + 12, gx1 - 12, 16):
        draw.line([dx, thr_y, min(dx + 8, gx1 - 12), thr_y], fill=(224, 72, 48), width=2)
    draw.text((gx1 - 155, thr_y - 18), "S2 SHELTER LINE", font=f_sm, fill=(240, 108, 86))
    # Smooth rise-and-decay SPE curve
    pts = []
    for i in range(60):
        t = i / 59.0
        val = math.exp(-((t - 0.34) / 0.10) ** 2) if t < 0.34 else math.exp(-(t - 0.34) / 0.28)
        px = gx0 + 18 + int(t * (gx1 - gx0 - 36))
        py = gy1 - 16 - int(val * (gy1 - gy0 - 48))
        pts.append((px, py))
    draw.line(pts, fill=(76, 208, 255), width=3)

    # Footer
    draw.text((28, H - 40), "DR. L. WEBER · H3 B-02 · ARCADIA MET-MAST / MAG-01 · REV 4.2", font=f_sm, fill=(56, 66, 78))
    return img


def _render_notebook_tiles():
    """Open German glaciology graph-paper spread (900x480) + slate Messprotokoll cover (900x320)."""
    from PIL import Image, ImageDraw

    # --- Open Spread (900x480) ---
    W, H = 900, 480
    spread = Image.new("RGB", (W, H), (222, 220, 212))
    draw = ImageDraw.Draw(spread)

    # Crisp 5mm cyan-gray millimeter graph paper grid
    step = 18
    for x in range(0, W, step):
        col = (146, 178, 198) if (x // step) % 5 == 0 else (188, 206, 218)
        draw.line([x, 0, x, H], fill=col, width=1)
    for y in range(0, H, step):
        col = (146, 178, 198) if (y // step) % 5 == 0 else (188, 206, 218)
        draw.line([0, y, W, y], fill=col, width=1)

    # Soft center binding crease
    for dx in range(-22, 23):
        a = int(44 * math.exp(-((dx / 9.0) ** 2)))
        c = (max(0, 222 - a), max(0, 220 - a), max(0, 212 - a))
        draw.line([W // 2 + dx, 0, W // 2 + dx, H], fill=c)
    draw.line([W // 2, 0, W // 2, H], fill=(112, 118, 126), width=2)

    f_hdr = _load_font("bahnschrift.ttf", 27)
    f_hw  = _load_font("segoesc.ttf", 22)
    f_num = _load_font("consolab.ttf", 21)
    f_sm  = _load_font("consolab.ttf", 16)

    # LEFT PAGE: MESSPROTOKOLL + hand-drawn GPR ice profile sketch
    draw.text((32, 22), "MESSPROTOKOLL · ARCADIA GPR", font=f_hdr, fill=(28, 38, 52))
    draw.line([32, 52, 412, 52], fill=(44, 114, 158), width=2)

    # Hand-sketched subsurface ice depth diagram
    gx0, gy0, gx1, gy1 = 44, 72, 404, 244
    draw.rectangle([gx0, gy0, gx1, gy1], outline=(52, 74, 96), width=2)
    draw.text((gx0 + 8, gy0 + 6), "PROFIL 43.82° N  (20 MHz)", font=f_sm, fill=(48, 72, 98))
    # Surface orange pen line + ice blue shaded cross-section
    s_pts = [(gx0 + 10 + i * 16, gy0 + 44 + int(5 * math.sin(i * 0.4))) for i in range(22)]
    b_pts = [(gx0 + 10 + i * 16, gy0 + 132 + int(12 * math.sin(i * 0.3 + 0.8))) for i in range(22)]
    poly_ice = s_pts + list(reversed(b_pts))
    draw.polygon(poly_ice, fill=(198, 228, 244))
    draw.line(s_pts, fill=(196, 88, 34), width=3)
    draw.line(b_pts, fill=(32, 108, 162), width=3)
    draw.text((gx0 + 96, gy0 + 78), "REIN-EIS  ~24.8 m", font=f_num, fill=(20, 68, 112))
    draw.text((gx0 + 14, gy0 + 148), "εr = 3.15   CORE #07", font=f_sm, fill=(56, 72, 88))

    notes_l = [
        "Bohrkern #07:  1.40 m Tiefe",
        "Eisgehalt:  94.2 % (klar)",
        "Temp:  -58.4 °C · ρ = 0.91",
        "Freigabe Rodwell:  JA (DLR)",
    ]
    for i, ln in enumerate(notes_l):
        draw.text((38, 266 + i * 44), ln, font=f_hw, fill=(28, 42, 66))

    # RIGHT PAGE: MET-MAST & SPE LOG
    draw.text((484, 22), "MET-MAST & SPE LOG · SOL 014", font=f_hdr, fill=(28, 38, 52))
    draw.line([484, 52, 864, 52], fill=(44, 114, 158), width=2)

    notes_r = [
        "Druck:  8.75 mbar (stabil)",
        "Opt. Tiefe:  τ = 0.42",
        "Protonen (>10 MeV):  0.8 pfu",
        "Warnstufe:  S0 (NOMINAL)",
    ]
    for i, ln in enumerate(notes_r):
        draw.text((488, 72 + i * 42), ln, font=f_hw, fill=(28, 42, 66))

    # Mini dust-opacity plot on bottom right page
    rx0, ry0, rx1, ry1 = 492, 256, 856, 424
    draw.rectangle([rx0, ry0, rx1, ry1], outline=(52, 74, 96), width=2)
    draw.text((rx0 + 10, ry0 + 8), "STAUB-OPTIK τ (SOL 001–014)", font=f_sm, fill=(48, 72, 98))
    t_pts = []
    for i in range(18):
        px = rx0 + 16 + i * 19
        py = ry1 - 22 - int((0.36 + 0.18 * math.sin(i * 0.45) + 0.08 * math.cos(i * 0.9)) * 120)
        t_pts.append((px, py))
    draw.line(t_pts, fill=(40, 120, 178), width=3)
    draw.text((rx0 + 14, ry1 - 24), "48h FORECAST: KLAR", font=f_num, fill=(26, 94, 142))

    # --- Hard Cover (900x320) ---
    cover = Image.new("RGB", (900, 320), (32, 37, 44))
    cd = ImageDraw.Draw(cover)
    cd.rectangle([28, 28, 872, 292], outline=(76, 158, 206), width=3)
    cd.rectangle([28, 28, 872, 54], fill=(46, 116, 162))
    f_ch = _load_font("bahnschrift.ttf", 52)
    f_cs = _load_font("bahnschrift.ttf", 28)
    cd.text((70, 96), "MESSPROTOKOLL", font=f_ch, fill=(238, 244, 248))
    cd.text((70, 168), "DLR · ARCADIA CRYO · GEOPHYSIK", font=f_cs, fill=(122, 198, 238))
    cd.text((70, 224), "DR. LUKAS WEBER  ·  H3 B-02", font=f_num, fill=(196, 208, 218))
    return spread, cover


def _render_barometer_tile():
    """Precision German barometer / solar-flux desktop dial gauge face (500x500)."""
    from PIL import Image, ImageDraw

    W, H = 500, 500
    cx, cy = W // 2, H // 2
    img = Image.new("RGB", (W, H), (22, 26, 32))
    draw = ImageDraw.Draw(img)

    # Brushed satin silver-slate precision instrument dial disc (zero ACES glare blowout!)
    R = 232
    draw.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(208, 214, 222), outline=(34, 40, 48), width=9)
    draw.ellipse([cx - R + 12, cy - R + 12, cx + R - 12, cy + R - 12], outline=(138, 148, 160), width=2)

    # Nominal Arcadia pressure ice-blue arc (8.0 to 9.5 mbar on 6..11 mbar scale spanning -210 deg to +30 deg)
    # In PIL angles: 0 deg = 3 o'clock, clockwise positive.
    # Let 6 mbar = 150 deg (bottom-left), 11 mbar = 390 deg (30 deg, bottom-right) -> 240 deg sweep!
    def mbar_angle_deg(mbar):
        return 150.0 + (mbar - 6.0) / 5.0 * 240.0

    draw.arc([cx - 196, cy - 196, cx + 196, cy + 196], start=mbar_angle_deg(8.0), end=mbar_angle_deg(9.5), fill=(62, 168, 226), width=14)
    draw.arc([cx - 196, cy - 196, cx + 196, cy + 196], start=mbar_angle_deg(6.0), end=mbar_angle_deg(7.2), fill=(212, 118, 52), width=8)

    f_num  = _load_font("bahnschrift.ttf", 28)
    f_read = _load_font("bahnschrift.ttf", 34)
    f_sub  = _load_font("consolab.ttf", 22)
    f_sm   = _load_font("consolab.ttf", 17)

    # Pressure ticks (6.0 to 11.0 mbar every 0.25)
    for step_i in range(21):
        val = 6.0 + step_i * 0.25
        ang = math.radians(mbar_angle_deg(val))
        is_maj = (step_i % 4 == 0)
        r_out = 204
        r_in = 176 if is_maj else 188
        w = 4 if is_maj else 2
        x0, y0 = cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
        x1, y1 = cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)
        draw.line([x0, y0, x1, y1], fill=(24, 30, 38), width=w)
        if is_maj:
            rt = 148
            tx, ty = cx + rt * math.cos(ang), cy + rt * math.sin(ang)
            s = f"{int(val)}"
            bb = draw.textbbox((0, 0), s, font=f_num)
            draw.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2 - 2), s, font=f_num, fill=(24, 30, 38))

    # Top DLR instrument brand
    s_top = "DLR · MET-01"
    bb = draw.textbbox((0, 0), s_top, font=f_sub)
    draw.text((cx - (bb[2] - bb[0]) / 2, cy - 92), s_top, font=f_sub, fill=(44, 116, 166))

    # Lower optical-depth tau sub-dial arc (0.0 to 2.0)
    sub_cy = cy + 96
    sub_r = 68
    draw.arc([cx - sub_r, sub_cy - sub_r, cx + sub_r, sub_cy + sub_r], start=200, end=340, fill=(56, 66, 78), width=4)
    draw.arc([cx - sub_r, sub_cy - sub_r, cx + sub_r, sub_cy + sub_r], start=275, end=340, fill=(214, 108, 38), width=6)
    # Tau needle at 0.42
    tau_ang = math.radians(200.0 + (0.42 / 2.0) * 140.0)
    draw.line([cx, sub_cy, cx + 52 * math.cos(tau_ang), sub_cy + 52 * math.sin(tau_ang)], fill=(38, 128, 192), width=4)
    draw.ellipse([cx - 6, sub_cy - 6, cx + 6, sub_cy + 6], fill=(32, 38, 46))

    # Crisp digital/engraved readout pill right on dial face: "8.75 mbar · τ = 0.42"
    f_pill = _load_font("consolab.ttf", 26)
    draw.rectangle([cx - 166, cy + 112, cx + 166, cy + 166], fill=(16, 24, 34), outline=(66, 158, 214), width=3)
    rd = "8.75 mbar · τ = 0.42"
    bb = draw.textbbox((0, 0), rd, font=f_pill)
    draw.text((cx - (bb[2] - bb[0]) / 2, cy + 125), rd, font=f_pill, fill=(148, 228, 255))

    # Main painted indicator needle pointing cleanly at 8.75 mbar
    p_ang = math.radians(mbar_angle_deg(8.75))
    nx, ny = cx + 178 * math.cos(p_ang), cy + 178 * math.sin(p_ang)
    bx, by = cx - 42 * math.cos(p_ang), cy - 42 * math.sin(p_ang)
    draw.line([bx, by, nx, ny], fill=(198, 42, 30), width=8)
    draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(32, 38, 46), outline=(176, 184, 194), width=3)

    return img


def _render_core_label_tile():
    """Cryo-rated sample canister foil label (500x300): ARCADIA CORE #07 — 1.4 m."""
    from PIL import Image, ImageDraw

    W, H = 500, 300
    img = Image.new("RGB", (W, H), (210, 218, 224))
    draw = ImageDraw.Draw(img)

    # Top and bottom glacier-blue & charcoal technical cryogenics stripes
    draw.rectangle([0, 0, W, 56], fill=(24, 34, 46))
    draw.rectangle([0, 56, W, 72], fill=(54, 158, 218))
    draw.rectangle([0, H - 46, W, H], fill=(24, 34, 46))

    f_h1 = _load_font("bahnschrift.ttf", 34)
    f_h2 = _load_font("bahnschrift.ttf", 24)
    f_m  = _load_font("consolab.ttf", 20)
    f_s  = _load_font("consola.ttf", 16)

    draw.text((22, 12), "DLR / ARCADIA CRYO · SAMPLE", font=f_h2, fill=(146, 216, 252))
    draw.text((22, 92), "ARCADIA CORE #07 — 1.4 m", font=f_h1, fill=(18, 24, 32))
    draw.text((22, 142), "CRYO-SEALED · -65 °C · PURE H2O ICE", font=f_m, fill=(32, 98, 146))
    draw.text((22, 178), "SITE: 43.82° N  189.2° E  ·  DR. L. WEBER", font=f_s, fill=(48, 56, 66))

    # Crisp barcode
    bx = 24
    for i in range(44):
        bw = 2 if (i * 7 + 3) % 5 < 3 else 5
        if i % 2 == 0:
            draw.rectangle([bx, 208, bx + bw, 244], fill=(22, 26, 32))
        bx += bw + 3
    draw.text((22, H - 34), "SN: AC-07-2038-LW   |   RATED 12 BAR", font=f_s, fill=(214, 226, 236))
    return img


def _render_magneto_tile():
    """Small framed magnetograph / Kp-index chart (760x576)."""
    from PIL import Image, ImageDraw

    W, H = 760, 576
    img = Image.new("RGB", (W, H), (14, 22, 34))
    draw = ImageDraw.Draw(img)

    f_h1 = _load_font("bahnschrift.ttf", 30)
    f_m  = _load_font("consolab.ttf", 20)
    f_s  = _load_font("consola.ttf", 17)

    draw.rectangle([0, 0, W, 68], fill=(10, 16, 24))
    draw.line([0, 68, W, 68], fill=(58, 176, 236), width=3)
    draw.text((24, 18), "DLR MAGNETOGRAPH · ARCADIA MET-01", font=f_h1, fill=(234, 244, 252))

    # Two stacked telemetry plot windows
    for idx, (y0, y1, title, col, phase) in enumerate([
        (92, 294, "IMF Bz [nT]  ·  SOLAR WIND COUPLING", (76, 208, 255), 0.4),
        (320, 514, ">10 MeV PROTON FLUX [pfu]  ·  SPE WATCH", (248, 166, 68), 1.7),
    ]):
        x0, x1 = 42, W - 32
        draw.rectangle([x0, y0, x1, y1], fill=(10, 17, 28), outline=(64, 108, 144), width=2)
        for gx in range(x0 + 60, x1, 80):
            draw.line([gx, y0, gx, y1], fill=(26, 46, 66), width=1)
        for gy in range(y0 + 36, y1, 36):
            draw.line([x0, gy, x1, gy], fill=(26, 46, 66), width=1)
        draw.text((x0 + 12, y0 + 8), title, font=f_m, fill=col)

        pts = []
        mid = (y0 + y1) * 0.5 + 10
        amp = (y1 - y0) * 0.26
        for i in range(90):
            t = i / 89.0
            px = x0 + 12 + int(t * (x1 - x0 - 24))
            if idx == 0:
                v = 0.55 * math.sin(t * 14.0 + phase) + 0.30 * math.sin(t * 33.0) - 0.55 * math.exp(-((t - 0.64) / 0.08) ** 2)
            else:
                v = -0.55 + 0.15 * math.sin(t * 19.0) + 1.05 * math.exp(-((t - 0.72) / 0.14) ** 2)
            py = int(max(y0 + 32, min(y1 - 12, mid - v * amp)))
            pts.append((px, py))
        draw.line(pts, fill=col, width=3)

        if idx == 1:
            # Dashed S2 shelter alert line
            wy = y0 + 66
            for dx in range(x0 + 8, x1 - 8, 16):
                draw.line([dx, wy, min(dx + 8, x1 - 8), wy], fill=(228, 76, 52), width=2)

    draw.text((42, H - 40), "24-HR ROLLING TELEMETRY  ·  SOL 014  ·  STATUS: NOMINAL", font=f_s, fill=(144, 194, 224))
    return img


def _render_binder_spine(code, line1, line2, accent_rgb):
    """Single crisp DLR geophysics binder spine (140x576)."""
    from PIL import Image, ImageDraw

    W, H = 140, 576
    img = Image.new("RGB", (W, H), (34, 40, 48))
    draw = ImageDraw.Draw(img)

    # Subtle vertical buckram spine edge shading
    draw.rectangle([0, 0, 12, H], fill=(24, 29, 36))
    draw.rectangle([W - 12, 0, W, H], fill=(24, 29, 36))

    # Top DLR color accent band
    draw.rectangle([14, 24, W - 14, 82], fill=accent_rgb)
    f_code = _load_font("bahnschrift.ttf", 28)
    f_sm   = _load_font("consolab.ttf", 20)
    bb = draw.textbbox((0, 0), code, font=f_code)
    draw.text(((W - (bb[2] - bb[0])) // 2, 38), code, font=f_code, fill=(246, 250, 255))

    # Vertical white/ice-blue spine label pocket (satin anti-glare under ACES 4600K lighting)
    draw.rectangle([18, 106, W - 18, 434], fill=(214, 220, 226), outline=(62, 104, 138), width=2)

    # Render vertical text cleanly by rotating a temporary strip 90 deg CCW
    strip = Image.new("RGBA", (312, 92), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip)
    f_v1 = _load_font("bahnschrift.ttf", 34)
    f_v2 = _load_font("consolab.ttf", 22)
    sd.text((12, 10), line1, font=f_v1, fill=(20, 28, 38, 255))
    sd.text((14, 52), line2, font=f_v2, fill=(40, 108, 156, 255))
    rot = strip.rotate(90, expand=True)
    img.paste(rot, (24, 114), rot)

    # Metallic finger-pull eyelet ring near bottom
    draw.ellipse([W // 2 - 22, 466, W // 2 + 22, 510], fill=(18, 22, 28), outline=(176, 186, 198), width=6)
    draw.text((38, 530), "DLR", font=f_sm, fill=(136, 178, 206))
    return img


def _render_gpr_and_patches():
    """GPR field-tablet case stencil (588x288), woven fleece patch (294x288), tech plate (294x288)."""
    from PIL import Image, ImageDraw

    # 1. GPR Case Stencil (588x288)
    gpr = Image.new("RGB", (588, 288), (30, 35, 42))
    gd = ImageDraw.Draw(gpr)
    gd.rectangle([14, 14, 574, 274], outline=(68, 166, 222), width=4)
    gd.rectangle([14, 14, 574, 62], fill=(46, 128, 182))
    f1 = _load_font("bahnschrift.ttf", 44)
    f2 = _load_font("bahnschrift.ttf", 28)
    f3 = _load_font("consolab.ttf", 22)
    gd.text((34, 22), "ARCADIA CRYO · FIELD GEOPHYSICS", font=f2, fill=(242, 248, 255))
    gd.text((34, 88), "DLR-GPR · UNIT 02", font=f1, fill=(238, 246, 252))
    gd.text((34, 154), "400 MHz GROUND-PENETRATING RADAR", font=f3, fill=(124, 204, 244))
    gd.text((34, 198), "IP67 DUST-SEALED · -75 °C RATED", font=f3, fill=(188, 202, 214))
    # Hazard diagonal bars on right bottom
    for k in range(5):
        x = 450 + k * 24
        gd.polygon([(x, 256), (x + 12, 256), (x + 22, 232), (x + 10, 232)], fill=(68, 166, 222))

    # 2. Woven Fleece Chest Patch (294x288)
    patch = Image.new("RGB", (294, 288), (36, 46, 58))
    pd = ImageDraw.Draw(patch)
    pd.ellipse([18, 15, 276, 273], fill=(22, 34, 50), outline=(126, 202, 242), width=10)
    pd.ellipse([32, 29, 262, 259], outline=(232, 242, 250), width=3)
    # Stylized Alpine/Glacier peak inside patch
    pd.polygon([(62, 188), (124, 92), (162, 148), (192, 110), (232, 188)], fill=(82, 182, 234))
    pd.polygon([(124, 92), (144, 128), (112, 128)], fill=(240, 248, 255))
    f_p = _load_font("bahnschrift.ttf", 22)
    f_p_top = _load_font("bahnschrift.ttf", 26)
    s_arc = "ARCADIA CRYO"
    bb1 = pd.textbbox((0, 0), s_arc, font=f_p)
    pd.text(((294 - (bb1[2] - bb1[0])) // 2, 198), s_arc, font=f_p, fill=(236, 246, 255))
    s_dlr = "DLR"
    bb2 = pd.textbbox((0, 0), s_dlr, font=f_p_top)
    pd.text(((294 - (bb2[2] - bb2[0])) // 2, 46), s_dlr, font=f_p_top, fill=(142, 214, 252))

    # 3. Calibration / Spec Plate (294x288)
    tech = Image.new("RGB", (294, 288), (28, 34, 42))
    td = ImageDraw.Draw(tech)
    td.rectangle([12, 12, 282, 276], outline=(136, 154, 172), width=3)
    td.text((28, 28), "CAL CHECK OK", font=f2, fill=(104, 212, 248))
    td.text((28, 76), "ANT: 400 MHz", font=f3, fill=(224, 232, 240))
    td.text((28, 114), "BAT: LiFePO4", font=f3, fill=(224, 232, 240))
    td.text((28, 152), "OWNER: WEBER", font=f3, fill=(224, 232, 240))
    td.text((28, 200), "H3 · BERTH 02", font=f2, fill=(134, 198, 236))
    return gpr, patch, tech


def _render_textile_textures():
    """512x512 seamless textile atlas: ice-blue fleece | charcoal ripstop | braided paracord | paper edges."""
    import numpy as np
    from PIL import Image

    S = 512
    rng = np.random.default_rng(7711)
    y, x = np.mgrid[0:S, 0:S].astype(np.float64)

    alb = np.zeros((S, S, 3), dtype=np.float64)
    hgt = np.zeros((S, S), dtype=np.float64)

    # Strip 0 [0..176]: Plush ice-blue Polartec technical fleece
    s0 = slice(0, 176)
    n0 = rng.normal(0.0, 1.0, (S, 176))
    knit = 0.5 * np.sin(x[:, s0] * 1.15) * np.sin(y[:, s0] * 1.15) + 0.5 * np.sin((x[:, s0] + y[:, s0]) * 0.65)
    pile = 0.55 * n0 + 0.45 * knit
    alb[:, s0, 0] = 66.0 + 16.0 * pile
    alb[:, s0, 1] = 126.0 + 20.0 * pile
    alb[:, s0, 2] = 166.0 + 22.0 * pile
    hgt[:, s0] = 0.5 + 0.28 * pile

    # Strip 1 [176..344]: Rugged charcoal Cordura ripstop (alpine gaiters)
    s1 = slice(176, 344)
    rip_x = ((x[:, s1] % 16) < 2).astype(np.float64)
    rip_y = ((y[:, s1] % 16) < 2).astype(np.float64)
    grid = np.maximum(rip_x, rip_y)
    fine = 0.35 * np.sin(x[:, s1] * 2.2) * np.sin(y[:, s1] * 2.2)
    alb[:, s1, 0] = 38.0 + 14.0 * grid + 4.0 * fine
    alb[:, s1, 1] = 43.0 + 15.0 * grid + 4.0 * fine
    alb[:, s1, 2] = 52.0 + 17.0 * grid + 5.0 * fine
    hgt[:, s1] = 0.4 + 0.35 * grid + 0.12 * fine

    # Strip 2 [344..456]: Braided glacier-blue & cream/orange tracer alpine paracord
    s2 = slice(344, 456)
    d1 = np.sin((x[:, s2] * 0.55 + y[:, s2] * 0.55))
    d2 = np.sin((x[:, s2] * 0.55 - y[:, s2] * 0.55))
    braid = 0.5 + 0.5 * d1 * d2
    tracer = ((np.sin(x[:, s2] * 0.18 + y[:, s2] * 0.18) > 0.88)).astype(np.float64)
    alb[:, s2, 0] = 36.0 + 38.0 * braid + 168.0 * tracer
    alb[:, s2, 1] = 104.0 + 54.0 * braid + 108.0 * tracer
    alb[:, s2, 2] = 158.0 + 62.0 * braid - 78.0 * tracer
    hgt[:, s2] = 0.5 + 0.42 * braid

    # Strip 3 [456..512]: Crisp layered cream paper page edges
    s3 = slice(456, 512)
    lines = 0.5 + 0.5 * np.sin(y[:, s3] * 1.4)
    alb[:, s3, 0] = 228.0 + 18.0 * lines
    alb[:, s3, 1] = 224.0 + 18.0 * lines
    alb[:, s3, 2] = 214.0 + 16.0 * lines
    hgt[:, s3] = 0.5 + 0.35 * lines

    alb_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")

    # Compute clean OpenGL tangent normal map from height field
    gy, gx = np.gradient(hgt)
    strength = 2.6
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.stack([
        ((nx * inv) * 0.5 + 0.5) * 255.0,
        ((ny * inv) * 0.5 + 0.5) * 255.0,
        ((nz * inv) * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    nrm_img = Image.fromarray(np.clip(nrm, 0, 255).astype(np.uint8), "RGB")
    return alb_img, nrm_img


def generate_all_textures(out_dir):
    from PIL import Image

    os.makedirs(out_dir, exist_ok=True)
    atlas = Image.new("RGB", (ATLAS_W, ATLAS_H), (20, 24, 30))
    emit  = Image.new("RGB", (ATLAS_W, ATLAS_H), (0, 0, 0))

    sh_img, sh_emit = _render_sharad_tile()
    atlas.paste(sh_img, TILES["sharad"][:2])
    emit.paste(sh_emit, TILES["sharad"][:2])

    atlas.paste(_render_alps_tile(), TILES["alps"][:2])
    atlas.paste(_render_spe_table_tile(), TILES["spe_table"][:2])

    nb_spread, nb_cover = _render_notebook_tiles()
    atlas.paste(nb_spread, TILES["notebook"][:2])
    atlas.paste(nb_cover, TILES["nb_cover"][:2])

    atlas.paste(_render_barometer_tile(), TILES["barometer"][:2])
    atlas.paste(_render_core_label_tile(), TILES["core_label"][:2])
    atlas.paste(_render_magneto_tile(), TILES["magneto"][:2])

    binders = [
        ("binder_0", "DLR-01", "SHARAD RADAR", "ARCADIA 43.8°N", (46, 134, 192)),
        ("binder_1", "DLR-02", "GLACIOLOGY",   "CORES 01–12",    (54, 152, 186)),
        ("binder_2", "DLR-03", "SPE WEATHER",  "STORM HAVEN",    (198, 102, 42)),
        ("binder_3", "DLR-04", "MET-MAST τ",   "LOG 2037–38",    (62, 128, 168)),
        ("binder_4", "DLR-05", "GPR FIELD",    "400 MHz CAL",    (76, 102, 124)),
    ]
    for key, code, l1, l2, acc in binders:
        atlas.paste(_render_binder_spine(code, l1, l2, acc), TILES[key][:2])

    gpr, patch, tech = _render_gpr_and_patches()
    atlas.paste(gpr, TILES["gpr_badge"][:2])
    atlas.paste(patch, TILES["fleece_patch"][:2])
    atlas.paste(tech, TILES["case_tech"][:2])

    tex_alb, tex_nrm = _render_textile_textures()

    p_atlas = os.path.join(out_dir, "lukas_hero_atlas.png")
    p_emit  = os.path.join(out_dir, "lukas_hero_emit.png")
    p_talb  = os.path.join(out_dir, "lukas_textile_alb.png")
    p_tnrm  = os.path.join(out_dir, "lukas_textile_nrm.png")

    atlas.save(p_atlas, "PNG")
    emit.save(p_emit, "PNG")
    tex_alb.save(p_talb, "PNG")
    tex_nrm.save(p_tnrm, "PNG")
    print(f"Generated 2K hero graphics & textile textures in: {out_dir}")


# ---------------------------------------------------------------------------
# PART 2: BLENDER 5.3.1 HERO PROP BUILDER (<= 12,000 tris, 6 PBR materials)
# ---------------------------------------------------------------------------
def build_blender_glb():
    import bpy
    import bmesh
    from mathutils import Matrix, Vector

    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "..", "..", ".."))
    out_glb = os.path.join(
        repo_root, "game", "assets", "props", "berths", "berth_h3_b2_lukas_props.glb"
    )
    os.makedirs(os.path.dirname(out_glb), exist_ok=True)

    # Generate fresh 2K textures using system Python + PIL (zero AI image gen!)
    tex_dir = os.path.join(tempfile.gettempdir(), "wp_h3_b2_lukas_tex")
    os.makedirs(tex_dir, exist_ok=True)
    res = subprocess.run(
        ["py", os.path.abspath(__file__), "--generate-textures", tex_dir],
        capture_output=True, text=True, check=True,
    )
    print(res.stdout.strip())

    # Reset Blender to a clean empty scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Coordinate conversion: Godot (gx, gy, gz) -> Blender (gx, -gz, gy)
    # Determinant = +1, exact inverse of export_scene.gltf(export_yup=True)!
    def g2b(x, y, z):
        return Vector((x, -z, y))

    def rot_g(rx=0.0, ry=0.0, rz=0.0):
        """Rotation matrix in Blender space corresponding to Godot XYZ Euler."""
        # Map basis vectors via g2b: M_g2b * R_godot * M_g2b^-1
        m_g2b = Matrix((
            (1.0,  0.0,  0.0, 0.0),
            (0.0,  0.0, -1.0, 0.0),
            (0.0,  1.0,  0.0, 0.0),
            (0.0,  0.0,  0.0, 1.0),
        ))
        r_g = Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(rz, 4, 'Z')
        return m_g2b @ r_g @ m_g2b.inverted()

    # --- Build 6 PBR Materials (strictly <= 6!) ---
    def load_packed_img(path, is_data=False):
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
        img.pack()
        return img

    img_atlas = load_packed_img(os.path.join(tex_dir, "lukas_hero_atlas.png"), False)
    img_emit  = load_packed_img(os.path.join(tex_dir, "lukas_hero_emit.png"), False)
    img_talb  = load_packed_img(os.path.join(tex_dir, "lukas_textile_alb.png"), False)
    img_tnrm  = load_packed_img(os.path.join(tex_dir, "lukas_textile_nrm.png"), True)

    def make_mat_hero_graphics():
        mat = bpy.data.materials.new("Mat_Lukas_HeroGraphics")
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Metallic"].default_value = 0.02
        bsdf.inputs["Roughness"].default_value = 0.58
        bsdf.inputs["Emission Strength"].default_value = 0.62

        t_alb = nt.nodes.new("ShaderNodeTexImage")
        t_alb.image = img_atlas
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

        t_em = nt.nodes.new("ShaderNodeTexImage")
        t_em.image = img_emit
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        return mat

    def make_mat_solid(name, rgba, metallic, roughness, alpha=1.0):
        mat = bpy.data.materials.new(name)
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Alpha"].default_value = alpha
        if alpha < 0.99 and hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        return mat

    def make_mat_textile():
        mat = bpy.data.materials.new("Mat_Lukas_TechTextile")
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.88

        t_alb = nt.nodes.new("ShaderNodeTexImage")
        t_alb.image = img_talb
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.image = img_tnrm
        nrm_node = nt.nodes.new("ShaderNodeNormalMap")
        nrm_node.inputs["Strength"].default_value = 0.55
        nt.links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
        nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    # Material slot indices (shared identically across all 6 hero props -> strictly 6 materials!)
    MAT_GFX     = 0
    MAT_CHAR    = 1
    MAT_METAL   = 2
    MAT_BLUE    = 3
    MAT_TEXTILE = 4
    MAT_ACRYLIC = 5

    MATERIALS = [
        make_mat_hero_graphics(),
        make_mat_solid("Mat_Lukas_AnodizedCharcoal", (0.048, 0.056, 0.068, 1.0), metallic=0.72, roughness=0.42),
        make_mat_solid("Mat_Lukas_BrushedMetal",     (0.46,  0.50,  0.55,  1.0), metallic=0.88, roughness=0.40),
        make_mat_solid("Mat_Lukas_GlacierBlue",      (0.065, 0.30,  0.58,  1.0), metallic=0.78, roughness=0.32),
        make_mat_textile(),
        make_mat_solid("Mat_Lukas_ClearAcrylic",     (0.76,  0.90,  0.96,  1.0), metallic=0.04, roughness=0.14, alpha=0.34),
    ]

    # Textile UV band helpers (matching _render_textile_textures strips)
    UV_FLEECE   = (0.02, 0.02, 0.32, 0.98)
    UV_CORDURA  = (0.36, 0.02, 0.65, 0.98)
    UV_PARACORD = (0.69, 0.02, 0.87, 0.98)
    UV_PAPER    = (0.90, 0.02, 0.98, 0.98)

    # --- Clean BMesh Geometry Helpers (all coordinates in Godot space!) ---
    def assign_box_uv(faces, uv_layer, uv_rect=(0.0, 0.0, 1.0, 1.0)):
        u0, v0, u1, v1 = uv_rect
        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            coords = []
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    coords.append((co.x, co.y))
                elif ay >= ax:
                    coords.append((co.x, co.z))
                else:
                    coords.append((co.y, co.z))
            xs = [c[0] for c in coords]
            ys = [c[1] for c in coords]
            dx = max(1e-6, max(xs) - min(xs))
            dy = max(1e-6, max(ys) - min(ys))
            mx, my = min(xs), min(ys)
            for loop, (cx, cy) in zip(f.loops, coords):
                u = u0 + ((cx - mx) / dx) * (u1 - u0)
                v = v0 + ((cy - my) / dy) * (v1 - v0)
                loop[uv_layer].uv = (u, v)

    def add_box(bm, uv_layer, center_g, size_g, mat_idx, rot_m=None, bevel_w=0.0, bevel_segs=1,
                uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=False):
        sx, sy, sz = size_g
        # In Blender space: X=sx, Y=sz, Z=sy
        geom = bmesh.ops.create_cube(bm, size=1.0)
        verts = geom["verts"]
        scale_m = Matrix.Diagonal((sx, sz, sy, 1.0))
        trans_m = Matrix.Translation(g2b(*center_g))
        m = trans_m @ (rot_m if rot_m is not None else Matrix.Identity(4)) @ scale_m
        bmesh.ops.transform(bm, matrix=m, verts=verts)

        faces = list({f for v in verts for f in v.link_faces})
        if bevel_w > 0.0:
            edges = list({e for f in faces for e in f.edges})
            res_b = bmesh.ops.bevel(
                bm, geom=edges, offset=bevel_w, segments=bevel_segs,
                affect='EDGES', clamp_overlap=True,
            )
            all_f = set(f for f in faces if f.is_valid)
            for f in res_b.get("faces", []):
                if f.is_valid:
                    all_f.add(f)
            for v in res_b.get("verts", []):
                if v.is_valid:
                    for f in v.link_faces:
                        if f.is_valid:
                            all_f.add(f)
            faces = list(all_f)
        for f in faces:
            f.material_index = mat_idx
            f.smooth = smooth
        assign_box_uv(faces, uv_layer, uv_rect)
        return faces

    def add_quad_front_z(bm, uv_layer, center_g, width, height, mat_idx, uv_rect, rot_m=None):
        """Front-facing quad (+Z Godot / -Y Blender) reading left-to-right."""
        hw, hh = width * 0.5, height * 0.5
        u0, v_bot, u1, v_top = uv_rect
        pts_g = [(-hw, -hh, 0.0), (hw, -hh, 0.0), (hw, hh, 0.0), (-hw, hh, 0.0)]
        uvs = [(u0, v_bot), (u1, v_bot), (u1, v_top), (u0, v_top)]
        m = Matrix.Translation(g2b(*center_g)) @ (rot_m if rot_m is not None else Matrix.Identity(4))
        verts = [bm.verts.new(m @ g2b(*p)) for p in pts_g]
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.smooth = False
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        return f

    def add_quad_top_y(bm, uv_layer, center_g, width, depth, mat_idx, uv_rect, rot_m=None):
        """Top-facing quad (+Y Godot / +Z Blender), readable from +Z looking -Z."""
        hw, hd = width * 0.5, depth * 0.5
        u0, v_bot, u1, v_top = uv_rect
        # Near-left (+Z), near-right (+Z), far-right (-Z), far-left (-Z)
        pts_g = [(-hw, 0.0, hd), (hw, 0.0, hd), (hw, 0.0, -hd), (-hw, 0.0, -hd)]
        uvs = [(u0, v_bot), (u1, v_bot), (u1, v_top), (u0, v_top)]
        m = Matrix.Translation(g2b(*center_g)) @ (rot_m if rot_m is not None else Matrix.Identity(4))
        verts = [bm.verts.new(m @ g2b(*p)) for p in pts_g]
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.smooth = False
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
        return f

    def add_cyl(bm, uv_layer, center_g, r_bot, r_top, height, segs, mat_idx,
                rot_m=None, uv_rect=(0.0, 0.0, 1.0, 1.0), smooth_side=True, cap=True):
        """Cylinder along Godot +Y axis (Blender +Z axis) centered at center_g."""
        geom = bmesh.ops.create_cone(
            bm, cap_ends=cap, cap_tris=False, segments=segs,
            radius1=r_bot, radius2=r_top, depth=height,
        )
        verts = geom["verts"]
        m = Matrix.Translation(g2b(*center_g)) @ (rot_m if rot_m is not None else Matrix.Identity(4))
        bmesh.ops.transform(bm, matrix=m, verts=verts)
        faces = list({f for v in verts for f in v.link_faces})
        u0, v0, u1, v1 = uv_rect
        for f in faces:
            f.material_index = mat_idx
            is_cap = len(f.verts) > 4
            f.smooth = smooth_side and not is_cap
        assign_box_uv(faces, uv_layer, uv_rect)
        return faces

    def add_cyl_wrapped(bm, uv_layer, center_g, radius, height, segs, mat_idx, uv_rect, rot_m=None,
                        u_flip=False):
        """Open cylindrical sleeve with exact cylindrical UV wrap (e.g. canister label!)."""
        u0, v_bot, u1, v_top = uv_rect
        m = Matrix.Translation(g2b(*center_g)) @ (rot_m if rot_m is not None else Matrix.Identity(4))
        ring_bot = []
        ring_top = []
        # Angle runs so front face (+Z Godot) holds center of label!
        for i in range(segs + 1):
            t = i / float(segs)
            # Start at -Z, sweep around -X -> +Z -> +X -> -Z so front reads left-to-right!
            ang = -math.pi + t * 2.0 * math.pi
            gx = radius * math.sin(ang)
            gz = -radius * math.cos(ang)
            ring_bot.append(bm.verts.new(m @ g2b(gx, -height * 0.5, gz)))
            ring_top.append(bm.verts.new(m @ g2b(gx, +height * 0.5, gz)))
        faces = []
        for i in range(segs):
            t0 = i / float(segs)
            t1 = (i + 1) / float(segs)
            if u_flip:
                uu0 = u1 - t0 * (u1 - u0)
                uu1 = u1 - t1 * (u1 - u0)
            else:
                uu0 = u0 + t0 * (u1 - u0)
                uu1 = u0 + t1 * (u1 - u0)
            f = bm.faces.new([ring_bot[i], ring_bot[i + 1], ring_top[i + 1], ring_top[i]])
            f.material_index = mat_idx
            f.smooth = True
            for loop, uv in zip(f.loops, [(uu0, v_bot), (uu1, v_bot), (uu1, v_top), (uu0, v_top)]):
                loop[uv_layer].uv = uv
            faces.append(f)
        return faces

    def add_tube_sweep(bm, uv_layer, path_pts_g, radii_xy, n_ring, mat_idx, closed=False,
                       uv_rect=(0.0, 0.0, 1.0, 1.0), smooth=True, twist_rate=0.0):
        """Sweep an elliptical/round cross-section along a 3D Godot-space curve."""
        pts_b = [g2b(*p) for p in path_pts_g]
        n_pts = len(pts_b)
        rx, ry = radii_xy
        rings = []
        prev_n = None
        for i in range(n_pts):
            if closed:
                p_prev = pts_b[(i - 1) % n_pts]
                p_next = pts_b[(i + 1) % n_pts]
            else:
                p_prev = pts_b[max(0, i - 1)]
                p_next = pts_b[min(n_pts - 1, i + 1)]
            tang = (p_next - p_prev).normalized()
            if prev_n is None:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                norm = (ref - tang * ref.dot(tang)).normalized()
            else:
                norm = (prev_n - tang * prev_n.dot(tang))
                if norm.length < 1e-5:
                    ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                    norm = (ref - tang * ref.dot(tang)).normalized()
                else:
                    norm.normalize()
            prev_n = norm
            binorm = tang.cross(norm).normalized()

            ring = []
            for j in range(n_ring):
                ang = (j / float(n_ring)) * 2.0 * math.pi + i * twist_rate
                off = norm * (rx * math.cos(ang)) + binorm * (ry * math.sin(ang))
                ring.append(bm.verts.new(pts_b[i] + off))
            rings.append(ring)

        u0, v0, u1, v1 = uv_rect
        seg_count = n_pts if closed else (n_pts - 1)
        faces = []
        for i in range(seg_count):
            r0 = rings[i]
            r1 = rings[(i + 1) % n_pts]
            va = v0 + (i / float(max(1, seg_count))) * (v1 - v0)
            vb = v0 + ((i + 1) / float(max(1, seg_count))) * (v1 - v0)
            for j in range(n_ring):
                jn = (j + 1) % n_ring
                ua = u0 + (j / float(n_ring)) * (u1 - u0)
                ub = u0 + ((j + 1) / float(n_ring)) * (u1 - u0)
                f = bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])
                f.material_index = mat_idx
                f.smooth = smooth
                for loop, uv in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                    loop[uv_layer].uv = uv
                faces.append(f)

        if not closed:
            # Cap start and end cleanly
            f0 = bm.faces.new(list(reversed(rings[0])))
            f1 = bm.faces.new(rings[-1])
            for f in (f0, f1):
                f.material_index = mat_idx
                f.smooth = False
            assign_box_uv([f0, f1], uv_layer, uv_rect)
        return faces

    def add_framed_bezel(bm, uv_layer, center_g, art_w, art_h, border_w, depth, back_z, mat_frame):
        """Mitered-look 4-bar anodized aluminum frame with recessed inner rabbet & back plate."""
        cx, cy, cz = center_g
        z_mid = cz + back_z + depth * 0.5
        # Solid back plate
        add_box(bm, uv_layer, (cx, cy, cz + back_z + 0.004), (art_w + border_w * 1.4, art_h + border_w * 1.4, 0.008),
                mat_frame, bevel_w=0.001)
        # Top & bottom frame rails
        full_w = art_w + border_w * 2.0
        for sy in (-1.0, 1.0):
            add_box(bm, uv_layer, (cx, cy + sy * (art_h * 0.5 + border_w * 0.5), z_mid),
                    (full_w, border_w, depth), mat_frame, bevel_w=0.0025, bevel_segs=1)
        # Left & right frame stiles
        for sx in (-1.0, 1.0):
            add_box(bm, uv_layer, (cx + sx * (art_w * 0.5 + border_w * 0.5), cy, z_mid),
                    (border_w, art_h, depth), mat_frame, bevel_w=0.0025, bevel_segs=1)

    def finalize_obj(name, bm, snap_y_min_zero=False):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
        if snap_y_min_zero:
            # In Blender space, Godot Y is Blender Z!
            min_z = min(v.co.z for v in bm.verts)
            if abs(min_z) > 1e-7:
                bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, -min_z)), verts=bm.verts)
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        for m in MATERIALS:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    # =======================================================================
    # 1. WallArt_South_SHARADRadar (1.00 x 0.48 m, back flush at z=-0.022)
    # =======================================================================
    def build_wallart_sharad():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        W, H = 1.00, 0.48
        border = 0.022
        art_w, art_h = W - border * 2.0, H - border * 2.0
        back_z = -0.022
        depth = 0.032  # spans z in [-0.022 .. +0.010]

        add_framed_bezel(bm, uv, (0.0, 0.0, 0.0), art_w, art_h, border, depth, back_z, MAT_CHAR)
        # Subtle glacier-blue inner anodized reveal strip along top & bottom inside rabbet
        for sy in (-1.0, 1.0):
            add_box(bm, uv, (0.0, sy * (art_h * 0.5 + 0.002), back_z + depth - 0.004),
                    (art_w + 0.004, 0.0035, 0.005), MAT_BLUE)
        # 4 precision brushed-steel corner mounting spline studs on frame face
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                add_cyl(bm, uv, (sx * (W * 0.5 - 0.011), sy * (H * 0.5 - 0.011), back_z + depth + 0.001),
                        0.0035, 0.0035, 0.003, 10, MAT_METAL, rot_m=rot_g(rx=math.pi * 0.5))
        # Crisp 2K SHARAD Radargram print recessed slightly inside bezel lip (+0.005)
        add_quad_front_z(bm, uv, (0.0, 0.0, back_z + depth - 0.004), art_w, art_h, MAT_GFX, tile_uv("sharad"))
        return finalize_obj("WallArt_South_SHARADRadar", bm, snap_y_min_zero=False)

    # =======================================================================
    # 2. WallArt_North_AlpsAndSPE (0.68 x 0.42 m, back flush at z=-0.022)
    # =======================================================================
    def build_wallart_north():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        back_z = -0.022

        # Left unit: B&W Bavarian/Tyrolean Alpine ridge framed photograph (0.37 x 0.42 m)
        # Centered at x = -0.155 -> spans [-0.340 .. +0.030]
        alps_cx = -0.155
        alps_w, alps_h = 0.37, 0.42
        bdr = 0.018
        add_framed_bezel(bm, uv, (alps_cx, 0.0, 0.0), alps_w - 2 * bdr, alps_h - 2 * bdr, bdr, 0.028, back_z, MAT_CHAR)
        add_quad_front_z(bm, uv, (alps_cx, 0.0, back_z + 0.024), alps_w - 2 * bdr, alps_h - 2 * bdr,
                         MAT_GFX, tile_uv("alps"))

        # Right unit: Neat laminated SPE Storm-Haven Threshold Table (0.275 x 0.355 m)
        # Centered at x = +0.202 -> spans [+0.065 .. +0.340] (3.5 cm clean gap from Alps frame!)
        spe_cx = 0.202
        spe_w, spe_h = 0.275, 0.355
        # Slim matte-black mounting backer board with top anodized magnetic clip rail
        add_box(bm, uv, (spe_cx, 0.0, back_z + 0.009), (spe_w + 0.008, spe_h + 0.008, 0.010), MAT_CHAR, bevel_w=0.0015)
        add_box(bm, uv, (spe_cx, spe_h * 0.5 + 0.006, back_z + 0.015), (spe_w + 0.014, 0.014, 0.014), MAT_METAL, bevel_w=0.002)
        # Laminated SPE chart face
        add_quad_front_z(bm, uv, (spe_cx, 0.0, back_z + 0.015), spe_w, spe_h, MAT_GFX, tile_uv("spe_table"))
        # 4 precision stainless wall standoff pins at corners of SPE table
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                add_cyl(bm, uv, (spe_cx + sx * (spe_w * 0.5 - 0.010), sy * (spe_h * 0.5 - 0.010), back_z + 0.014),
                        0.0045, 0.0045, 0.014, 10, MAT_METAL, rot_m=rot_g(rx=math.pi * 0.5))
        return finalize_obj("WallArt_North_AlpsAndSPE", bm, snap_y_min_zero=False)

    # =======================================================================
    # 3. DeskProp_CarabinerAndIceAxePin (y_min = 0.000)
    #    Anchor at (desk_cx + 0.48, desk_top_y, in_z0 + 0.40)
    #    - Carabiner + coiled paracord + miniature alpine ice-axe pin sit at
    #      local (+0.02, 0.006, +0.06) -> flush on 6 mm leather desk mat!
    #    - Machined stainless barometer / solar-flux dial gauge sits at
    #      local (+0.15, 0.000, -0.02) -> flush on walnut desk right of mat!
    # =======================================================================
    def build_desk_carabiner_barometer():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")

        # --- A. Sculpted Glacier-Blue Locking D-Carabiner (resting at y = 0.006 on leather mat) ---
        # Positioned cleanly clear of wireless mouse (mouse ends at local x = -0.053, z = +0.104)
        mat_y = 0.006
        cx0, cz0 = 0.040, 0.072
        car_rot = rot_g(ry=-0.52)  # relaxed natural angle on right corner of leather desk mat

        # True asymmetric climbing D-carabiner spine + top basket + bottom basket (open on gate side)
        # Local coordinates before car_rot: length along X (~0.106 m), width along Z (~0.064 m)
        def _pt_car(lx, ly, lz):
            v = car_rot @ g2b(lx, ly, lz)
            # convert back to Godot for path helper
            return (cx0 + v.x, mat_y + v.z, cz0 - v.y)

        # Build smooth C-shaped D-carabiner frame from bottom hinge -> bottom curve -> spine -> top basket -> nose
        spine_local = []
        # Bottom basket arc (10 pts, from gate hinge (+0.026, -0.016) around bottom (-0.048, 0.0) to spine)
        for i in range(9):
            t = i / 8.0
            a = -0.35 + t * 2.15  # sweeps around bottom-left
            lx = -0.032 - 0.018 * math.sin(a)
            lz = -0.004 - 0.024 * math.cos(a)
            spine_local.append((lx, 0.006, lz))
        # Straight ergonomic curved spine along -Z side to top basket
        for i in range(1, 8):
            t = i / 7.0
            lx = -0.044 + t * 0.082
            lz = -0.026 - 0.004 * math.sin(t * math.pi)
            spine_local.append((lx, 0.006, lz))
        # Wide top rope basket arc around +X to keylock nose
        for i in range(1, 11):
            t = i / 10.0
            a = -math.pi * 0.5 + t * (math.pi * 1.12)
            lx = 0.032 + 0.022 * math.cos(a)
            lz = 0.002 + 0.029 * math.sin(a)
            spine_local.append((lx, 0.006, lz))

        spine_g = [_pt_car(*p) for p in spine_local]
        add_tube_sweep(bm, uv, spine_g, (0.0056, 0.0044), 12, MAT_BLUE, closed=False, smooth=True)

        # Hinged stainless gate bar connecting bottom hinge to nose
        p_hinge = spine_local[0]
        p_nose = spine_local[-1]
        gate_pts = []
        for i in range(7):
            t = i / 6.0
            gx = p_hinge[0] + t * (p_nose[0] - p_hinge[0])
            gz = p_hinge[2] + t * (p_nose[2] - p_hinge[2])
            gate_pts.append(_pt_car(gx, 0.006, gz))
        add_tube_sweep(bm, uv, gate_pts, (0.0042, 0.0042), 10, MAT_METAL, closed=False, smooth=True)

        # Knurled glacier-blue locking screwgate sleeve midway on gate (with fluted grip ribs!)
        mid_g = _pt_car(
            (p_hinge[0] + p_nose[0]) * 0.52,
            0.006,
            (p_hinge[2] + p_nose[2]) * 0.52,
        )
        gate_dir = Vector((p_nose[0] - p_hinge[0], 0.0, p_nose[2] - p_hinge[2]))
        gate_yaw = math.atan2(gate_dir.x, gate_dir.z) - 0.38
        sleeve_rot = rot_g(ry=gate_yaw) @ rot_g(rx=math.pi * 0.5)
        # Fluted screwgate sleeve (alternate slightly wider/narrower stacked rings for crisp machined knurl!)
        for k in range(5):
            off_s = (k - 2) * 0.0046
            rad = 0.0074 if (k % 2 == 0) else 0.0064
            sx = mid_g[0] + math.sin(gate_yaw) * off_s
            sz = mid_g[2] + math.cos(gate_yaw) * off_s
            add_cyl(bm, uv, (sx, mid_g[1], sz), rad, rad, 0.0042, 14, MAT_BLUE, rot_m=sleeve_rot, smooth_side=True)

        # Spring hinge pin & keylock collar
        add_cyl(bm, uv, _pt_car(p_hinge[0], 0.006, p_hinge[2]), 0.0032, 0.0032, 0.011, 10, MAT_METAL)

        # --- B. Coiled Alpine Paracord Lanyard (looped cleanly forward-right of carabiner, well clear of mouse!) ---
        cord_pts = []
        n_cord = 56
        for i in range(n_cord):
            t = i / float(n_cord - 1)
            ang = t * 4.4 * math.pi + 0.4
            rad = 0.020 + 0.008 * t
            lx = -0.024 + rad * math.cos(ang)
            lz = 0.046 + rad * 0.80 * math.sin(ang)
            ly = 0.0032 + 0.0052 * (t > 0.45) * (0.65 + 0.35 * math.sin(ang * 2.0))
            cord_pts.append(_pt_car(lx, ly, lz))
        add_tube_sweep(bm, uv, cord_pts, (0.0029, 0.0029), 8, MAT_TEXTILE, closed=False,
                       uv_rect=UV_PARACORD, smooth=True, twist_rate=0.35)

        # --- C. Miniature Brushed-Metal & Glacier-Blue Alpine Ice-Axe Lapel Pin ---
        px_i, pz_i = cx0 + 0.014, cz0 - 0.072
        pin_rot = rot_g(ry=0.45)
        # Ice-axe slender glacier-blue shaft (5.2 cm long)
        add_box(bm, uv, (px_i, mat_y + 0.0030, pz_i), (0.0042, 0.0026, 0.052), MAT_BLUE, rot_m=pin_rot, bevel_w=0.0005)
        # Brushed-steel curved pick & adze head at top of shaft
        head_off = pin_rot @ g2b(0.0, 0.0036, -0.024)
        hx, hy, hz = px_i + head_off.x, mat_y + head_off.z, pz_i - head_off.y
        add_box(bm, uv, (hx, hy, hz), (0.026, 0.0026, 0.0045), MAT_METAL, rot_m=pin_rot, bevel_w=0.0006)
        # Tapered steel spike at bottom
        sp_off = pin_rot @ g2b(0.0, 0.0028, 0.028)
        add_cyl(bm, uv, (px_i + sp_off.x, mat_y + sp_off.z, pz_i - sp_off.y), 0.0008, 0.0024, 0.008, 8,
                MAT_METAL, rot_m=pin_rot @ rot_g(rx=math.pi * 0.5))

        # --- D. Precision Machined Stainless Barometer / Solar-Flux Desktop Dial Gauge ---
        # Sits cleanly at local (+0.150, 0.000, -0.015) -> world (desk_cx+0.63, desk_top_y, in_z0+0.385)
        # Flush on walnut desk right of the leather mat, angled slightly toward the desk chair!
        bx, bz = 0.150, -0.015
        byaw = rot_g(ry=-0.32)  # angled nicely toward user seated at desk
        # Heavy chamfered charcoal & stainless desktop cradle base (y = 0.0 .. 0.014)
        add_box(bm, uv, (bx, 0.007, bz), (0.072, 0.014, 0.056), MAT_CHAR, rot_m=byaw, bevel_w=0.0025)
        add_box(bm, uv, (bx, 0.015, bz), (0.064, 0.003, 0.048), MAT_METAL, rot_m=byaw, bevel_w=0.0008)
        # Tilted cradle yoke supporting the turned barometer drum
        add_box(bm, uv, (bx, 0.032, bz - 0.006), (0.046, 0.030, 0.014), MAT_CHAR, rot_m=byaw, bevel_w=0.002)

        # Machined cylindrical stainless barometer housing (tilted 24 deg upward for crisp readability!)
        drum_c = (bx, 0.054, bz)
        drum_rot = byaw @ rot_g(rx=-0.42)  # faces +Z & tilted slightly upward!
        # Drum axis is local Z -> rotate cylinder +90 deg around X
        cyl_rot = drum_rot @ rot_g(rx=math.pi * 0.5)
        # Rear anodized body + front brushed stainless stepped bezel ring
        add_cyl(bm, uv, drum_c, 0.043, 0.043, 0.026, 28, MAT_CHAR, rot_m=cyl_rot, smooth_side=True)
        # Front bezel collar protruding forward (+Z local of drum)
        fwd = drum_rot @ g2b(0.0, 0.0, 0.013)
        fc = (drum_c[0] + fwd.x, drum_c[1] + fwd.z, drum_c[2] - fwd.y)
        add_cyl(bm, uv, fc, 0.045, 0.043, 0.008, 28, MAT_METAL, rot_m=cyl_rot, smooth_side=True)
        # Top knurled atmospheric equalization valve knob
        top_k = drum_rot @ g2b(0.0, 0.048, 0.0)
        add_cyl(bm, uv, (drum_c[0] + top_k.x, drum_c[1] + top_k.z, drum_c[2] - top_k.y),
                0.007, 0.007, 0.012, 12, MAT_BLUE, rot_m=drum_rot, smooth_side=True)

        # Crisp circular barometer dial disc mapped to Tile E ("8.75 mbar · τ = 0.42")
        dial_off = drum_rot @ g2b(0.0, 0.0, 0.0175)
        dc = (drum_c[0] + dial_off.x, drum_c[1] + dial_off.z, drum_c[2] - dial_off.y)
        u0, v_bot, u1, v_top = tile_uv("barometer", pad_px=4.0)
        uc, vc = (u0 + u1) * 0.5, (v_bot + v_top) * 0.5
        ur, vr = (u1 - u0) * 0.465, (v_top - v_bot) * 0.465
        dial_m = Matrix.Translation(g2b(*dc)) @ drum_rot
        dial_verts = []
        n_dial = 24
        for i in range(n_dial):
            a = (i / float(n_dial)) * 2.0 * math.pi
            dial_verts.append(bm.verts.new(dial_m @ g2b(0.039 * math.cos(a), 0.039 * math.sin(a), 0.0)))
        f_dial = bm.faces.new(dial_verts)
        f_dial.material_index = MAT_GFX
        f_dial.smooth = False
        for i, loop in enumerate(f_dial.loops):
            a = (i / float(n_dial)) * 2.0 * math.pi
            loop[uv].uv = (uc + ur * math.cos(a), vc + vr * math.sin(a))

        # Subtle stainless center pin boss over dial
        pin_off = drum_rot @ g2b(0.0, 0.0, 0.019)
        add_cyl(bm, uv, (drum_c[0] + pin_off.x, drum_c[1] + pin_off.z, drum_c[2] - pin_off.y),
                0.0032, 0.0022, 0.003, 10, MAT_METAL, rot_m=cyl_rot)

        return finalize_obj("DeskProp_CarabinerAndIceAxePin", bm, snap_y_min_zero=True)

    # =======================================================================
    # 4. DeskProp_CoreTubeAndNotebook (y_min = 0.000)
    #    Anchor at (desk_cx - 0.46, desk_top_y, in_z0 + 0.36)
    #    - Sealed stainless cryo sample canister ("ARCADIA CORE #07 — 1.4 m")
    #      on low sculpted acrylic display cradle at local (-0.055, 0, -0.032)
    #    - Open German glaciology notebook ("MESSPROTOKOLL") + stainless pen
    #      at local (+0.045, 0, +0.105)
    # =======================================================================
    def build_desk_core_notebook():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")

        # --- A. Low Sculpted Acrylic Display Cradle + Sealed Cryo Core Canister ---
        ccx, ccz = -0.052, -0.028
        c_rot = rot_g(ry=0.06)
        cyl_x_rot = c_rot @ rot_g(rz=math.pi * 0.5)  # cylinder axis along local X

        # Low clear acrylic twin-saddle cradle (y = 0.0 .. 0.034)
        add_box(bm, uv, (ccx, 0.0045, ccz), (0.175, 0.009, 0.070), MAT_ACRYLIC, rot_m=c_rot, bevel_w=0.0018)
        for sx in (-0.062, 0.062):
            # Twin angled saddle wings flanking canister underside (clear V-cradle profile!)
            for sz in (-0.020, 0.020):
                off = c_rot @ g2b(sx, 0.017, sz)
                add_box(bm, uv, (ccx + off.x, off.z, ccz - off.y), (0.011, 0.024, 0.016),
                        MAT_ACRYLIC, rot_m=c_rot @ rot_g(rx=(0.35 if sz > 0 else -0.35)), bevel_w=0.0015)

        # Machined stainless cryo-rated sample canister (L = 0.22 m, Ø = 0.056 m, center y = 0.044)
        tube_y = 0.044
        add_cyl(bm, uv, (ccx, tube_y, ccz), 0.0265, 0.0265, 0.196, 24, MAT_METAL, rot_m=cyl_x_rot, smooth_side=True)
        # Bolted flanged cryo end-caps + twin glacier-blue cryo O-ring seal bands
        for sx in (-0.098, 0.098):
            off = c_rot @ g2b(sx, tube_y, 0.0)
            p_cap = (ccx + off.x, off.z, ccz - off.y)
            add_cyl(bm, uv, p_cap, 0.0305, 0.0305, 0.016, 24, MAT_METAL, rot_m=cyl_x_rot, smooth_side=True)
            # 6 hex socket flange bolts around each end-cap
            for bi in range(6):
                ba = bi * math.pi / 3.0
                boff = c_rot @ g2b(sx + (0.009 if sx > 0 else -0.009), tube_y + 0.023 * math.sin(ba), 0.023 * math.cos(ba))
                add_cyl(bm, uv, (ccx + boff.x, boff.z, ccz - boff.y), 0.0028, 0.0028, 0.004, 6,
                        MAT_CHAR, rot_m=cyl_x_rot, smooth_side=False)
            # Cryo-seal glacier-blue O-ring band inset from flange
            o_off = c_rot @ g2b(sx * 0.84, tube_y, 0.0)
            add_cyl(bm, uv, (ccx + o_off.x, o_off.z, ccz - o_off.y), 0.0282, 0.0282, 0.006, 24,
                    MAT_BLUE, rot_m=cyl_x_rot, smooth_side=True)

        # Cryo pressure-relief valve & tether loop on right end-cap
        v_off = c_rot @ g2b(0.114, tube_y, 0.0)
        add_cyl(bm, uv, (ccx + v_off.x, v_off.z, ccz - v_off.y), 0.0075, 0.0055, 0.016, 12, MAT_BLUE, rot_m=cyl_x_rot)

        # Crisp wrapped sample canister label ("ARCADIA CORE #07 — 1.4 m") facing viewer (+Z) & upward (+Y)
        # Rotate slightly so label is readable from both standing eye-level and front desk angle!
        lbl_rot = c_rot @ rot_g(rx=-0.45) @ rot_g(rz=math.pi * 0.5)
        # Map cleanly as a front-top curved sleeve patch spanning 140 degrees facing +Z/+Y!
        u0, v_bot, u1, v_top = tile_uv("core_label", pad_px=4.0)
        m_lbl = Matrix.Translation(g2b(ccx, tube_y, ccz)) @ c_rot
        n_arc = 12
        r_lbl = 0.0272
        hl = 0.068
        arc_left = []
        arc_right = []
        for i in range(n_arc + 1):
            # Sweep from top-back (+Y slightly) down across front (+Z) so text reads upright!
            t = i / float(n_arc)
            ang = math.radians(-15.0 + t * 115.0)  # 0 deg = +Z (bottom of label), 90 deg = +Y (top of label)
            gy = r_lbl * math.sin(ang)
            gz = r_lbl * math.cos(ang)
            arc_left.append(bm.verts.new(m_lbl @ g2b(-hl, gy, gz)))
            arc_right.append(bm.verts.new(m_lbl @ g2b(+hl, gy, gz)))
        for i in range(n_arc):
            vb = v_bot + (i / float(n_arc)) * (v_top - v_bot)
            vt = v_bot + ((i + 1) / float(n_arc)) * (v_top - v_bot)
            f = bm.faces.new([arc_left[i], arc_right[i], arc_right[i + 1], arc_left[i + 1]])
            f.material_index = MAT_GFX
            f.smooth = True
            for loop, uv_c in zip(f.loops, [(u0, vb), (u1, vb), (u1, vt), (u0, vt)]):
                loop[uv].uv = uv_c

        # --- B. Open German Glaciology Field Notebook ("MESSPROTOKOLL") + Closed Cover Edge ---
        nx, nz = 0.022, 0.112
        n_rot = rot_g(ry=-0.10)  # natural workspace angle!
        nb_w, nb_d, nb_h = 0.255, 0.158, 0.013
        # Dark slate hard-bound cover board beneath open spread
        add_box(bm, uv, (nx, 0.0022, nz), (nb_w + 0.008, 0.0044, nb_d + 0.006), MAT_CHAR, rot_m=n_rot, bevel_w=0.001)
        # Cream layered page blocks (left and right halves with slight center dip)
        add_box(bm, uv, (nx, 0.0076, nz), (nb_w - 0.004, 0.0072, nb_d - 0.004), MAT_TEXTILE, rot_m=n_rot,
                bevel_w=0.0008, uv_rect=UV_PAPER)
        # Crisp open millimeter-grid graph-paper artwork ("MESSPROTOKOLL · ARCADIA GPR")
        add_quad_top_y(bm, uv, (nx, 0.0116, nz), nb_w - 0.008, nb_d - 0.008, MAT_GFX, tile_uv("notebook"), rot_m=n_rot)
        # Glacier-blue woven ribbon bookmark peeking cleanly out of bottom center spine
        rib_off = n_rot @ g2b(0.006, 0.0015, nb_d * 0.5 + 0.014)
        add_box(bm, uv, (nx + rib_off.x, rib_off.z, nz - rib_off.y), (0.007, 0.0014, 0.032),
                MAT_BLUE, rot_m=n_rot @ rot_g(ry=0.18))

        # --- C. Machined Stainless Rotring-Style German Drafting Pen ---
        # Resting neatly diagonally beside/across the right margin of the notebook
        px, pz = nx + 0.106, nz + 0.012
        p_rot = rot_g(ry=0.28)
        pen_y = 0.0165  # resting cleanly atop the right page edge!
        pen_axis = p_rot @ rot_g(rx=math.pi * 0.5)  # pen length along local Z
        # Hexagonal brushed stainless barrel (6 segments -> true crisp Rotring hex!)
        add_cyl(bm, uv, (px, pen_y, pz), 0.0044, 0.0044, 0.102, 6, MAT_METAL, rot_m=pen_axis, smooth_side=False)
        # Knurled charcoal grip section + tapered technical drafting cone + fine nib
        g_off = p_rot @ g2b(0.0, pen_y, 0.062)
        add_cyl(bm, uv, (px + g_off.x, g_off.z, pz - g_off.y), 0.0047, 0.0047, 0.024, 12, MAT_CHAR, rot_m=pen_axis)
        t_off = p_rot @ g2b(0.0, pen_y, 0.081)
        add_cyl(bm, uv, (px + t_off.x, t_off.z, pz - t_off.y), 0.0011, 0.0044, 0.015, 10, MAT_METAL, rot_m=pen_axis)
        # Glacier-blue identification ring + push-button knock cap + stainless pocket clip
        r_off = p_rot @ g2b(0.0, pen_y, -0.054)
        add_cyl(bm, uv, (px + r_off.x, r_off.z, pz - r_off.y), 0.0046, 0.0046, 0.005, 10, MAT_BLUE, rot_m=pen_axis)
        k_off = p_rot @ g2b(0.0, pen_y, -0.063)
        add_cyl(bm, uv, (px + k_off.x, k_off.z, pz - k_off.y), 0.0036, 0.0036, 0.013, 10, MAT_METAL, rot_m=pen_axis)
        c_off = p_rot @ g2b(0.0056, pen_y + 0.001, -0.032)
        add_box(bm, uv, (px + c_off.x, c_off.z, pz - c_off.y), (0.0022, 0.0016, 0.042), MAT_METAL, rot_m=p_rot)

        return finalize_obj("DeskProp_CoreTubeAndNotebook", bm, snap_y_min_zero=True)

    # =======================================================================
    # 5. Caddy_ThermalFleeceAndGaiters (y_min = 0.000)
    #    South-wall low bench at (caddy_cx, caddy_top_y, in_z0 + 0.19)
    #    Bench footprint: 0.74 m W x 0.34 m D, headroom 0.47 m
    # =======================================================================
    def build_caddy_fleece_gpr():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")

        # --- A. Neatly Folded Dark Charcoal Alpine Gaiters (underneath/beside left stack) ---
        # Pair of folded Cordura gaiters stacked neatly on far-left bench edge
        gx, gz = -0.225, 0.010
        g_rot = rot_g(ry=0.05)
        for layer_i in range(2):
            ly = 0.016 + layer_i * 0.031
            add_box(bm, uv, (gx, ly, gz), (0.148, 0.030, 0.228), MAT_TEXTILE, rot_m=g_rot,
                    bevel_w=0.009, bevel_segs=2, uv_rect=UV_CORDURA, smooth=True)
            # Brushed-steel stirrup buckle on front edge
            b_off = g_rot @ g2b(0.0, ly, 0.116)
            add_box(bm, uv, (gx + b_off.x, b_off.z, gz - b_off.y), (0.028, 0.012, 0.006), MAT_METAL, rot_m=g_rot)

        # --- B. Sculpted Folded Ice-Blue Technical Thermal-Fleece Midlayer ---
        # Centered around x = -0.065 (or stacked gracefully atop/overlapping gaiters? Let's place cleanly side-by-side!)
        # Wait: let's position:
        #   - Folded ice-blue thermal fleece on LEFT: x = -0.175 (width 0.28 -> [-0.315 .. -0.035])
        #   - Folded charcoal gaiters tucked neatly on top-back OR right-beside?
        #     Wait: if fleece is at x = -0.175 (width 0.27), rugged GPR case at x = +0.165 (width 0.29 -> [+0.020 .. +0.310]),
        #     then gaiters neatly rolled/folded right on top of the fleece OR neatly tucked on the left edge!
        #     Let's put the plush folded ice-blue thermal fleece as the prominent left stack (x = -0.175, y = 0.0..0.095)
        #     with the compact rolled dark charcoal alpine gaiters tucked cleanly along its left/top edge!
        # Let's rebuild A & B cleanly with zero overlap:
        bm.clear()
        uv = bm.loops.layers.uv.new("UVMap")

        # Plush multi-fold ice-blue thermal fleece midlayer (x = -0.165, width 0.27, depth 0.25, height 0.092)
        fx, fz = -0.165, 0.008
        f_rot = rot_g(ry=0.04)
        # Bottom folded hem layer
        add_box(bm, uv, (fx, 0.021, fz), (0.268, 0.042, 0.246), MAT_TEXTILE, rot_m=f_rot,
                bevel_w=0.014, bevel_segs=2, uv_rect=UV_FLEECE, smooth=True)
        # Upper folded chest layer (slightly narrower, plush rounded fold edge!)
        add_box(bm, uv, (fx + 0.004, 0.060, fz - 0.004), (0.252, 0.040, 0.232), MAT_TEXTILE, rot_m=f_rot,
                bevel_w=0.015, bevel_segs=2, uv_rect=UV_FLEECE, smooth=True)
        # Sculpted quarter-zip stand collar folded cleanly at the back-top of the fleece
        c_off = f_rot @ g2b(0.0, 0.090, -0.082)
        add_box(bm, uv, (fx + c_off.x, c_off.z, fz - c_off.y), (0.132, 0.028, 0.056), MAT_TEXTILE, rot_m=f_rot,
                bevel_w=0.010, bevel_segs=2, uv_rect=UV_FLEECE, smooth=True)
        # Quarter-zip dark seam & metallic silver zipper pull right down center chest
        z_off = f_rot @ g2b(0.0, 0.081, -0.018)
        add_box(bm, uv, (fx + z_off.x, z_off.z, fz - z_off.y), (0.007, 0.003, 0.092), MAT_CHAR, rot_m=f_rot)
        zp_off = f_rot @ g2b(0.0, 0.084, -0.056)
        add_box(bm, uv, (fx + zp_off.x, zp_off.z, fz - zp_off.y), (0.009, 0.004, 0.016), MAT_METAL, rot_m=f_rot)
        # Crisp circular woven ARCADIA CRYO / DLR patch on left chest
        p_off = f_rot @ g2b(0.062, 0.0815, 0.012)
        add_quad_top_y(bm, uv, (fx + p_off.x, p_off.z, fz - p_off.y), 0.048, 0.048, MAT_GFX,
                       tile_uv("fleece_patch"), rot_m=f_rot)

        # Pair of compact rolled dark charcoal alpine gaiters resting neatly atop left edge of fleece
        for gi, gdx in enumerate((-0.072, -0.024)):
            goff = f_rot @ g2b(gdx, 0.104, 0.024)
            add_cyl(bm, uv, (fx + goff.x, goff.z, fz - goff.y), 0.022, 0.023, 0.165, 16,
                    MAT_TEXTILE, rot_m=f_rot @ rot_g(rx=math.pi * 0.5), uv_rect=UV_CORDURA, smooth_side=True)
            # Glacier-blue elastic cinch strap + brushed steel stirrup clip around each rolled gaiter
            add_cyl(bm, uv, (fx + goff.x, goff.z, fz - goff.y), 0.0238, 0.0238, 0.014, 16,
                    MAT_BLUE, rot_m=f_rot @ rot_g(rx=math.pi * 0.5), smooth_side=True)
            bk_off = f_rot @ g2b(gdx, 0.127, 0.024)
            add_box(bm, uv, (fx + bk_off.x, bk_off.z, fz - bk_off.y), (0.014, 0.005, 0.018), MAT_METAL, rot_m=f_rot)

        # --- C. Compact Hard-Shell Rugged GPR Field-Tablet Case (Pelican/DLR style) ---
        # Positioned on right half of bench: x = +0.168, width 0.30 -> [+0.018 .. +0.318], depth 0.24
        kx, kz = 0.168, 0.005
        k_rot = rot_g(ry=-0.06)
        cw, ch, cd = 0.296, 0.086, 0.232

        # Lower ribbed polymer shell + upper hinged lid
        add_box(bm, uv, (kx, 0.026, kz), (cw, 0.052, cd), MAT_CHAR, rot_m=k_rot, bevel_w=0.008, bevel_segs=2)
        add_box(bm, uv, (kx, 0.070, kz), (cw, 0.032, cd), MAT_CHAR, rot_m=k_rot, bevel_w=0.008, bevel_segs=2)
        # Signature recessed glacier-blue IP67 weatherproof perimeter gasket band
        add_box(bm, uv, (kx, 0.053, kz), (cw + 0.003, 0.006, cd + 0.003), MAT_BLUE, rot_m=k_rot, bevel_w=0.0015)

        # Molded Pelican-style structural reinforcement ribs across lid
        for rx_r in (-0.105, -0.065, 0.065, 0.105):
            r_off = k_rot @ g2b(rx_r, 0.088, 0.0)
            add_box(bm, uv, (kx + r_off.x, r_off.z, kz - r_off.y), (0.014, 0.007, cd - 0.032),
                    MAT_CHAR, rot_m=k_rot, bevel_w=0.002)

        # Twin articulated glacier-blue snap-latches on front face (+Z)
        for lx_l in (-0.088, 0.088):
            l_off = k_rot @ g2b(lx_l, 0.050, cd * 0.5 + 0.006)
            add_box(bm, uv, (kx + l_off.x, l_off.z, kz - l_off.y), (0.026, 0.044, 0.012),
                    MAT_BLUE, rot_m=k_rot, bevel_w=0.002)
            # Latch pivot pin
            p_off = k_rot @ g2b(lx_l, 0.068, cd * 0.5 + 0.008)
            add_cyl(bm, uv, (kx + p_off.x, p_off.z, kz - p_off.y), 0.0025, 0.0025, 0.030, 8,
                    MAT_METAL, rot_m=k_rot @ rot_g(rz=math.pi * 0.5))

        # Molded front carry handle (C-bracket + rubberized grip bar facing +Z)
        for hx_s in (-0.048, 0.048):
            h_off = k_rot @ g2b(hx_s, 0.044, cd * 0.5 + 0.014)
            add_box(bm, uv, (kx + h_off.x, h_off.z, kz - h_off.y), (0.012, 0.014, 0.028), MAT_CHAR, rot_m=k_rot, bevel_w=0.002)
        hb_off = k_rot @ g2b(0.0, 0.044, cd * 0.5 + 0.028)
        add_cyl(bm, uv, (kx + hb_off.x, hb_off.z, kz - hb_off.y), 0.0085, 0.0085, 0.104, 12,
                MAT_CHAR, rot_m=k_rot @ rot_g(rz=math.pi * 0.5), smooth_side=True)

        # Recessed lid nameplate ("DLR-GPR · UNIT 02")
        np_off = k_rot @ g2b(0.0, 0.0872, 0.0)
        add_quad_top_y(bm, uv, (kx + np_off.x, np_off.z, kz - np_off.y), 0.114, 0.058, MAT_GFX,
                       tile_uv("gpr_badge"), rot_m=k_rot)

        return finalize_obj("Caddy_ThermalFleeceAndGaiters", bm, snap_y_min_zero=True)

    # =======================================================================
    # 6. ShelfTop_DLRManualsAndThermos (y_min = 0.000)
    #    Top of desk-left bookcase at (shelf_cx, ftop + 1.90, in_z0 + 0.19)
    #    Top footprint: 0.78 m W x 0.34 m D
    # =======================================================================
    def build_shelftop_binders_thermos():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")

        # --- A. Neat Row of 5 Dark-Slate DLR Geophysics Binders + Brushed-Steel Bookend ---
        # Spans x in [-0.34 .. -0.06], standing upright with spine facing +Z (toward room!)
        binder_specs = [
            ("binder_0", 0.050, 0.305, 0.245,  0.000),
            ("binder_1", 0.048, 0.305, 0.242,  0.008),
            ("binder_2", 0.052, 0.305, 0.246, -0.005),
            ("binder_3", 0.046, 0.298, 0.240,  0.004),
            ("binder_4", 0.050, 0.305, 0.244, -0.018),  # slight natural lean against bookend
        ]
        cur_x = -0.335
        for bkey, bw, bh, bd, lean_z in binder_specs:
            bx = cur_x + bw * 0.5
            b_rot = rot_g(rz=lean_z)
            # Dark-slate buckram outer binder covers (left board, right board, spine)
            add_box(bm, uv, (bx, bh * 0.5, 0.0), (bw, bh, bd), MAT_CHAR, rot_m=b_rot, bevel_w=0.0025)
            # Slightly recessed cream paper block visible from top & back
            add_box(bm, uv, (bx, bh * 0.5, -0.008), (bw - 0.010, bh - 0.014, bd - 0.012),
                    MAT_TEXTILE, rot_m=b_rot, uv_rect=UV_PAPER)
            # Crisp DLR German spine label facing +Z (toward room!)
            sp_off = b_rot @ g2b(0.0, bh * 0.5, bd * 0.5 + 0.0008)
            add_quad_front_z(bm, uv, (bx + sp_off.x, sp_off.z, -sp_off.y), bw - 0.005, bh - 0.010,
                             MAT_GFX, tile_uv(bkey), rot_m=b_rot)
            cur_x += bw + 0.004

        # Folded brushed-aluminum L-bookend keeping the 5 DLR binders crisp & upright
        be_x = cur_x + 0.004
        add_box(bm, uv, (be_x, 0.088, 0.0), (0.0045, 0.176, 0.135), MAT_METAL, bevel_w=0.001)
        add_box(bm, uv, (be_x + 0.048, 0.0024, 0.0), (0.098, 0.0048, 0.135), MAT_METAL, bevel_w=0.001)

        # --- B. Small Framed Magnetograph Chart on Angled Tabletop Easel ---
        # Centered at x = +0.095, z = +0.012 (0.195 x 0.155 m, tilted back 14 deg!)
        mx, mz = 0.098, 0.014
        m_rot = rot_g(ry=-0.12) @ rot_g(rx=-0.22)
        mw, mh = 0.192, 0.148
        # Stand feet + rear easel strut resting cleanly on y = 0.0
        add_box(bm, uv, (mx, 0.005, mz - 0.016), (0.120, 0.010, 0.068), MAT_CHAR, rot_m=rot_g(ry=-0.12), bevel_w=0.002)
        add_box(bm, uv, (mx, 0.056, mz - 0.036), (0.018, 0.102, 0.008), MAT_CHAR,
                rot_m=rot_g(ry=-0.12) @ rot_g(rx=0.34), bevel_w=0.0015)
        # Chamfered anodized tabletop frame around magnetograph chart
        # Frame center y = 0.078 so bottom rail rests flush at y ~ 0.005!
        frame_c = (mx, 0.082, mz)
        add_box(bm, uv, frame_c, (mw + 0.018, mh + 0.018, 0.016), MAT_CHAR, rot_m=m_rot, bevel_w=0.0025)
        # Front glacier-blue micro-accent border + crisp magnetograph screen
        moff = m_rot @ g2b(0.0, 0.0, 0.0088)
        add_quad_front_z(bm, uv, (frame_c[0] + moff.x, frame_c[1] + moff.z, frame_c[2] - moff.y),
                         mw, mh, MAT_GFX, tile_uv("magneto"), rot_m=m_rot)

        # --- C. Brushed-Titanium Vacuum Thermos Flask (x = +0.285, H = 0.275 m) ---
        tx, tz = 0.282, 0.016
        # Non-slip charcoal rubber base bumper (y = 0.0..0.014)
        add_cyl(bm, uv, (tx, 0.007, tz), 0.041, 0.042, 0.014, 24, MAT_CHAR, smooth_side=True)
        # Lower brushed-titanium vacuum wall (y = 0.014..0.185)
        add_cyl(bm, uv, (tx, 0.100, tz), 0.042, 0.042, 0.172, 24, MAT_METAL, smooth_side=True)
        # Tactile matte-charcoal grip band + thin glacier-blue anodized accent ring
        add_cyl(bm, uv, (tx, 0.128, tz), 0.0432, 0.0432, 0.046, 24, MAT_CHAR, smooth_side=True)
        add_cyl(bm, uv, (tx, 0.154, tz), 0.0434, 0.0434, 0.0055, 24, MAT_BLUE, smooth_side=True)
        # Tapered titanium shoulder (y = 0.186..0.214)
        add_cyl(bm, uv, (tx, 0.200, tz), 0.042, 0.032, 0.028, 24, MAT_METAL, smooth_side=True)
        # Insulated screw-on drinking cup cap with charcoal sealing collar (y = 0.214..0.274)
        add_cyl(bm, uv, (tx, 0.220, tz), 0.0335, 0.0335, 0.012, 24, MAT_CHAR, smooth_side=True)
        add_cyl(bm, uv, (tx, 0.250, tz), 0.0345, 0.0330, 0.048, 24, MAT_METAL, smooth_side=True)
        # Small glacier-blue alpine carabiner carry bail looped atop lid
        bail_pts = []
        for i in range(11):
            a = (i / 10.0) * math.pi
            bail_pts.append((tx + 0.018 * math.cos(a), 0.273 + 0.018 * math.sin(a), tz))
        add_tube_sweep(bm, uv, bail_pts, (0.0026, 0.0026), 8, MAT_BLUE, closed=False, smooth=True)

        return finalize_obj("ShelfTop_DLRManualsAndThermos", bm, snap_y_min_zero=True)

    # --- Build all 6 Hero Props ---
    objs = [
        build_wallart_sharad(),
        build_wallart_north(),
        build_desk_carabiner_barometer(),
        build_desk_core_notebook(),
        build_caddy_fleece_gpr(),
        build_shelftop_binders_thermos(),
    ]

    # --- Strict Budget & Bounds Audit ---
    total_tris = 0
    print("\n=== H3 B2 Dr. Lukas Weber Hero Prop Pack Audit (Godot Y-Up) ===")
    for o in objs:
        # Count triangulated polygons accurately
        mesh = o.data
        mesh.calc_loop_triangles()
        ntris = len(mesh.loop_triangles)
        total_tris += ntris
        bb = [Vector(c) for c in o.bound_box]
        # Convert Blender bound box back to Godot space: (bx, bz, -by)
        gxs = [c.x for c in bb]
        gys = [c.z for c in bb]
        gzs = [-c.y for c in bb]
        print(
            f"  {o.name:<34s} | tris={ntris:<5d} | "
            f"size=({max(gxs)-min(gxs):.3f}, {max(gys)-min(gys):.3f}, {max(gzs)-min(gzs):.3f}) | "
            f"y=[{min(gys):+.4f}..{max(gys):+.4f}] z=[{min(gzs):+.4f}..{max(gzs):+.4f}]"
        )
    print(f"TOTAL TRIS: {total_tris} / 12000 | MATERIALS: {len(MATERIALS)} / 6")
    assert total_tris <= 12000, f"Exceeded 12,000 tri budget: {total_tris}"
    assert len(MATERIALS) <= 6, f"Exceeded 6 material budget: {len(MATERIALS)}"

    # --- Export Packed GLB ---
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    glb_kb = os.path.getsize(out_glb) / 1024.0
    print(f"Exported packed GLB: {out_glb} ({glb_kb:.1f} KB)")


# ---------------------------------------------------------------------------
# CLI ENTRYPOINT
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if "--generate-textures" in sys.argv:
        idx = sys.argv.index("--generate-textures")
        out_dir = sys.argv[idx + 1]
        generate_all_textures(out_dir)
    else:
        build_blender_glb()
