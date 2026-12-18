"""
tex_synth.py — Pure-Procedural 2K PBR Texture Synthesizer (NumPy + Pillow)
for D-034 Hab 2 & Hab 3 Living-Room Hero Centerpieces.

ZERO AI image generation. ZERO external asset dependencies.
Generates 2048x2048 Albedo, ORM (R=AO, G=Roughness, B=Metallic), and OpenGL (+Y) Normal maps
strictly inside scratch/living_hero_props/textures/.
"""

from __future__ import annotations

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


# ---------------------------------------------------------------------------
# Fast Vectorized Procedural Primitives
# ---------------------------------------------------------------------------
def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    fonts_dir = r"C:\Windows\Fonts"
    candidates = (
        ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf", "georgia.ttf"]
        if bold
        else ["bahnschrift.ttf", "segoeui.ttf", "consola.ttf", "arial.ttf"]
    )
    for name in candidates:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def tile_noise(h: int, w: int, fy: int, fx: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((fy, fx), dtype=np.float32)
    ys = np.linspace(0.0, fy, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0.0, fx, w, endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32) % fy
    x0 = np.floor(xs).astype(np.int32) % fx
    y1 = (y0 + 1) % fy
    x1 = (x0 + 1) % fx
    dy = (ys - np.floor(ys))[:, None]
    dx = (xs - np.floor(xs))[None, :]
    uy = dy * dy * (3.0 - 2.0 * dy)
    ux = dx * dx * (3.0 - 2.0 * dx)
    v00 = grid[y0[:, None], x0[None, :]]
    v10 = grid[y0[:, None], x1[None, :]]
    v01 = grid[y1[:, None], x0[None, :]]
    v11 = grid[y1[:, None], x1[None, :]]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def fbm(h: int, w: int, fy0: int, fx0: int, octaves: int, seed: int, persistence: float = 0.5) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    fy, fx = fy0, fx0
    for i in range(octaves):
        acc += amp * tile_noise(h, w, min(h, fy), min(w, fx), seed + i * 71)
        norm += amp
        fy *= 2
        fx *= 2
        amp *= persistence
    return acc / max(norm, 1e-6)


def voronoi_crackle(h: int, w: int, cells_y: int, cells_x: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """
    Fast vectorized tileable Voronoi returning (edge_dist, cell_id_val) in [0, 1].
    edge_dist = d2 - d1 is ~0 along craze/crackle fracture seams (authentic kiln-fired glaze!).
    """
    rng = np.random.default_rng(seed)
    pts_y = rng.random((cells_y, cells_x), dtype=np.float32)
    pts_x = rng.random((cells_y, cells_x), dtype=np.float32)
    cell_val = rng.random((cells_y, cells_x), dtype=np.float32)

    gy = np.linspace(0.0, cells_y, h, endpoint=False, dtype=np.float32)[:, None]
    gx = np.linspace(0.0, cells_x, w, endpoint=False, dtype=np.float32)[None, :]
    iy = np.floor(gy).astype(np.int32)
    ix = np.floor(gx).astype(np.int32)
    fy = gy - iy
    fx = gx - ix

    d1 = np.full((h, w), 1e9, dtype=np.float32)
    d2 = np.full((h, w), 1e9, dtype=np.float32)
    best_val = np.zeros((h, w), dtype=np.float32)

    for dy in (-1, 0, 1):
        ny = (iy + dy) % cells_y
        for dx in (-1, 0, 1):
            nx = (ix + dx) % cells_x
            py = dy + pts_y[ny, nx] - fy
            px = dx + pts_x[ny, nx] - fx
            dist = np.sqrt(px * px + py * py + 1e-8)
            m1 = dist < d1
            m2 = (~m1) & (dist < d2)
            d2 = np.where(m1, d1, np.where(m2, dist, d2))
            d1 = np.where(m1, dist, d1)
            best_val = np.where(m1, cell_val[ny, nx], best_val)

    edge = np.clip(d2 - d1, 0.0, 1.0)
    return edge, best_val


def height_to_normal_gl(hmap: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """OpenGL (+Y up) tangent-space normal map from float32 heightmap in [0, 1]."""
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy_up = (np.roll(hmap, 1, axis=0) - np.roll(hmap, -1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy_up * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1)


def save_rgb(arr: np.ndarray, path: str) -> str:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(path, "PNG", optimize=True)
    return path


def save_rgba(arr: np.ndarray, path: str) -> str:
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(u8, mode="RGBA").save(path, "PNG", optimize=True)
    return path


def make_walnut_wood(h: int, w: int, seed: int = 101, horizontal: bool = True,
                     darkness: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Silky straight-grain oiled architectural American walnut: returns (rgb, height, roughness)."""
    if horizontal:
        n_warp = fbm(h, w, 4, 2, 4, seed)
        n_plank = fbm(h, w, 14, 2, 4, seed + 7)
        n_fine = tile_noise(h, w, 260, 14, seed + 17)
        n_pore = tile_noise(h, w, 420, 36, seed + 33)
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        rings = np.sin((yy * 13.0 + n_warp * 1.9 + np.sin(xx * math.tau * 0.75) * 0.22) * math.pi)
    else:
        n_warp = fbm(h, w, 2, 4, 4, seed)
        n_plank = fbm(h, w, 2, 14, 4, seed + 7)
        n_fine = tile_noise(h, w, 14, 260, seed + 17)
        n_pore = tile_noise(h, w, 36, 420, seed + 33)
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        rings = np.sin((xx * 13.0 + n_warp * 1.9 + np.sin(yy * math.tau * 0.75) * 0.22) * math.pi)

    band = 0.5 + 0.5 * rings
    band = 0.35 * band + 0.65 * n_plank
    pores = (n_pore < 0.12).astype(np.float32) * 0.22

    c_dark = np.array([0.19, 0.115, 0.068], dtype=np.float32) * (1.0 - darkness)
    c_mid  = np.array([0.32, 0.20, 0.118], dtype=np.float32) * (1.0 - darkness)
    c_warm = np.array([0.42, 0.275, 0.165], dtype=np.float32) * (1.0 - darkness)

    rgb = (
        c_dark[None, None, :] * (1.0 - band[:, :, None])
        + c_mid[None, None, :] * band[:, :, None]
        + (c_warm - c_mid)[None, None, :] * np.clip((n_warp - 0.42) * 1.15, 0.0, 1.0)[:, :, None]
    )
    rgb *= (0.91 + 0.15 * n_fine[:, :, None] - pores[:, :, None] * 0.30)
    rgb = np.clip(rgb, 0.02, 0.95)

    hgt = np.clip(0.55 + 0.16 * band + 0.14 * n_fine - 0.28 * pores, 0.0, 1.0)
    rgh = np.clip(0.40 + 0.08 * (1.0 - band) + 0.14 * pores + (n_warp - 0.5) * 0.05, 0.30, 0.64)
    return rgb, hgt, rgh


def make_anodized_metal(h: int, w: int, base_rgb: tuple[float, float, float],
                        rgh_center: float, seed: int = 201, brush_horiz: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if brush_horiz:
        br = tile_noise(h, w, 240, 14, seed)
    else:
        br = tile_noise(h, w, 14, 240, seed)
    mac = fbm(h, w, 8, 8, 3, seed + 19)
    bead = tile_noise(h, w, 256, 256, seed + 41)
    rgb = (
        np.array(base_rgb, dtype=np.float32)[None, None, :]
        + (br[:, :, None] - 0.5) * 0.045
        + (mac[:, :, None] - 0.5) * 0.025
        + (bead[:, :, None] - 0.5) * 0.015
    )
    hgt = np.clip(0.50 + (br - 0.5) * 0.20 + (bead - 0.5) * 0.14, 0.0, 1.0)
    rgh = np.clip(rgh_center + (br - 0.5) * 0.07 + (mac - 0.5) * 0.06, 0.16, 0.60)
    return np.clip(rgb, 0.02, 0.98), hgt, rgh


# ===========================================================================
# PROP 1 TEXTURES: KEIKO MOSS CREDENZA (4 Materials, 2K PBR)
# ===========================================================================
def synth_keiko_textures(tex_dir: str) -> dict[str, str]:
    os.makedirs(tex_dir, exist_ok=True)
    paths: dict[str, str] = {}
    S = 2048
    H = S // 2  # 1024

    # -----------------------------------------------------------------------
    # 1) Mat_Keiko_CredenzaWoodMetal_2K (2048 x 2048)
    #    TL (u:0..0.5, v:0.5..1.0) -> PIL [0:1024, 0:1024]     : Oiled Walnut Woodgrain
    #    TR (u:0.5..1, v:0.5..1.0) -> PIL [0:1024, 1024:2048]  : Matte Dark Anodized Aluminum
    #    BL (u:0..0.25, v:0..0.5)  -> PIL [1024:2048, 0:512]   : Satin Brushed Warm Brass
    #    BL2(u:0.25..0.5, v:0..0.5)-> PIL [1024:2048, 512:1024]: Engraved Botanical Brass Placard
    #    BR1(u:0.5..0.75, v:0..0.5)-> PIL [1024:2048,1024:1536]: Rolled Field Notes Cream Paper
    #    BR2(u:0.75..1.0, v:0..0.5)-> PIL [1024:2048,1536:2048]: Natural Cork & Kraft Specimen Tag
    # -----------------------------------------------------------------------
    alb = np.zeros((S, S, 3), dtype=np.float32)
    hgt = np.full((S, S), 0.5, dtype=np.float32)
    rgh = np.full((S, S), 0.5, dtype=np.float32)
    met = np.zeros((S, S), dtype=np.float32)
    ao = np.full((S, S), 0.96, dtype=np.float32)

    # TL: Oiled Walnut
    w_rgb, w_h, w_r = make_walnut_wood(H, H, seed=1101, horizontal=True)
    alb[:H, :H] = w_rgb
    hgt[:H, :H] = w_h
    rgh[:H, :H] = w_r
    met[:H, :H] = 0.0

    # TR: Matte Dark Anodized 6061 Aluminum
    a_rgb, a_h, a_r = make_anodized_metal(H, H, (0.125, 0.138, 0.155), 0.36, seed=1202)
    alb[:H, H:] = a_rgb
    hgt[:H, H:] = a_h
    rgh[:H, H:] = a_r
    met[:H, H:] = 0.86

    # BL1: Brushed Warm Brass
    b_rgb, b_h, b_r = make_anodized_metal(H, H // 2, (0.78, 0.61, 0.31), 0.28, seed=1303)
    alb[H:, :H // 2] = b_rgb
    hgt[H:, :H // 2] = b_h
    rgh[H:, :H // 2] = b_r
    met[H:, :H // 2] = 0.90

    # BL2: Engraved Brass Botanical Nameplate Placard
    pl_rgb, pl_h, pl_r = make_anodized_metal(H, H // 2, (0.74, 0.58, 0.29), 0.30, seed=1319)
    pl_img = Image.fromarray(np.clip(pl_rgb * 255.0, 0, 255).astype(np.uint8), "RGB")
    pdraw = ImageDraw.Draw(pl_img)
    pdraw.rectangle([18, 220, 494, 804], outline=(42, 32, 18), width=5)
    pdraw.rectangle([28, 230, 484, 794], outline=(62, 46, 22), width=2)
    f_big = load_font(44, bold=True)
    f_med = load_font(28, bold=False)
    f_sm = load_font(22, bold=False)
    pdraw.text((54, 340), "BRYUM ARGENTEUM", fill=(32, 24, 14), font=f_big)
    pdraw.line([(54, 405), (458, 405)], fill=(45, 34, 18), width=3)
    pdraw.text((54, 430), "HAB-2 BIO-ECLSS VIVARIUM", fill=(42, 31, 17), font=f_med)
    pdraw.text((54, 480), "REGOLITH-COMPOST SERIES IV", fill=(52, 39, 22), font=f_sm)
    pdraw.text((54, 525), "DR. K. TAKAHASHI  //  3000K LED", fill=(52, 39, 22), font=f_sm)
    pdraw.text((54, 620), "RH 78%   |   0.38g   |   SOL 142", fill=(40, 30, 16), font=f_med)
    alb[H:, H // 2:H] = np.asarray(pl_img, dtype=np.float32) / 255.0
    hgt[H:, H // 2:H] = pl_h
    rgh[H:, H // 2:H] = pl_r
    met[H:, H // 2:H] = 0.85

    # BR1: Archival Cream Field Notes Paper with subtle botanical ink notes
    pn = fbm(H, H // 2, 16, 16, 4, seed=1404)
    p_base = np.array([0.89, 0.85, 0.76], dtype=np.float32)[None, None, :] + (pn[:, :, None] - 0.5) * 0.06
    p_img = Image.fromarray(np.clip(p_base * 255.0, 0, 255).astype(np.uint8), "RGB")
    fdraw = ImageDraw.Draw(p_img)
    for y_ln in range(48, H - 32, 38):
        fdraw.line([(28, y_ln), (H // 2 - 28, y_ln)], fill=(190, 182, 166), width=1)
    f_nt = load_font(22, bold=False)
    for row_i, txt in enumerate([
        "FIELD LOG // BRYOPHYTE TRIAL 04",
        "Bryum argenteum protonema mat:",
        "  pH 6.8  |  Moist regolith mix",
        "Ocimum basilicum (dwarf sweet)",
        "  leaf turgor nominal @ 14h/d",
        "Lactuca sativa (butterhead):",
        "  rosette spacing +12% vs Sol 90",
        "Notes: zero perchlorate trace.",
    ]):
        fdraw.text((36, 62 + row_i * 76), txt, fill=(68, 62, 54), font=f_nt)
    # Small ink botanical leaf sketch on paper
    fdraw.ellipse([290, 680, 440, 860], outline=(62, 82, 54), width=3)
    fdraw.line([(365, 685), (365, 895)], fill=(62, 82, 54), width=3)
    alb[H:, H:H + H // 2] = np.asarray(p_img, dtype=np.float32) / 255.0
    hgt[H:, H:H + H // 2] = 0.5 + (pn - 0.5) * 0.14
    rgh[H:, H:H + H // 2] = 0.86
    met[H:, H:H + H // 2] = 0.0

    # BR2: Cork / Kraft Specimen Tag & Hemp Cord
    cn = fbm(H, H // 2, 24, 24, 5, seed=1505)
    c_pit = (tile_noise(H, H // 2, 96, 96, seed=1506) < 0.22).astype(np.float32)
    c_rgb = np.array([0.56, 0.40, 0.25], dtype=np.float32)[None, None, :] + (cn[:, :, None] - 0.5) * 0.14 - c_pit[:, :, None] * 0.16
    alb[H:, H + H // 2:] = np.clip(c_rgb, 0.08, 0.90)
    hgt[H:, H + H // 2:] = np.clip(0.55 + (cn - 0.5) * 0.22 - c_pit * 0.28, 0.0, 1.0)
    rgh[H:, H + H // 2:] = 0.88
    met[H:, H + H // 2:] = 0.0

    nrm = height_to_normal_gl(hgt, strength=2.2)
    orm = np.stack((ao, rgh, met), axis=-1)
    paths["keiko_wm_alb"] = save_rgb(alb, os.path.join(tex_dir, "keiko_woodmetal_alb.png"))
    paths["keiko_wm_orm"] = save_rgb(orm, os.path.join(tex_dir, "keiko_woodmetal_orm.png"))
    paths["keiko_wm_nrm"] = save_rgb(nrm, os.path.join(tex_dir, "keiko_woodmetal_nrm.png"))

    # -----------------------------------------------------------------------
    # 2) Mat_Keiko_BotanicalAndBasalt_2K (2048 x 2048)
    #    TL (u:0..0.5, v:0.5..1.0) -> PIL [0:1024, 0:1024]     : Lush Velvety Bryum Moss
    #    TR1(u:0.5..0.75,v:0.5..1) -> PIL [0:1024, 1024:1536]  : Sweet Dwarf Basil Leaf (veined)
    #    TR2(u:0.75..1.0,v:0.5..1) -> PIL [0:1024, 1536:2048]  : Butterhead Lettuce Leaf (ruffled)
    #    BL (u:0..0.5, v:0..0.5)   -> PIL [1024:2048, 0:1024]  : Layered Gravel / Charcoal / Compost
    #    BR1(u:0.5..0.75, v:0..0.5)-> PIL [1024:2048,1024:1536]: Smooth Martian Basalt Stones
    #    BR2(u:0.75..1.0, v:0..0.5)-> PIL [1024:2048,1536:2048]: Sculpted Dark Basalt-Ceramic Pots
    # -----------------------------------------------------------------------
    balb = np.zeros((S, S, 3), dtype=np.float32)
    bhgt = np.full((S, S), 0.5, dtype=np.float32)
    brgh = np.full((S, S), 0.72, dtype=np.float32)
    bmet = np.zeros((S, S), dtype=np.float32)
    bao = np.full((S, S), 0.94, dtype=np.float32)

    # TL: Lush Velvety Bryum Moss (deep saturated forest-emerald cushions + chartreuse gametophyte tips!)
    m_mac = fbm(H, H, 10, 10, 4, seed=2101)
    m_tuft, m_cid = voronoi_crackle(H, H, 64, 64, seed=2102)
    m_fuzz = tile_noise(H, H, 320, 320, seed=2103)
    tuft_h = np.clip(m_tuft * 2.2, 0.0, 1.0)
    c_deep = np.array([0.042, 0.135, 0.036], dtype=np.float32)
    c_midg = np.array([0.105, 0.275, 0.068], dtype=np.float32)
    c_tip  = np.array([0.290, 0.485, 0.120], dtype=np.float32)
    m_rgb = (
        c_deep[None, None, :] * (1.0 - tuft_h[:, :, None])
        + c_midg[None, None, :] * tuft_h[:, :, None]
        + (c_tip - c_midg)[None, None, :] * np.clip((m_mac * 0.65 + m_fuzz * 0.55 - 0.46) * 1.75, 0.0, 1.0)[:, :, None]
    )
    m_rgb *= (0.86 + 0.26 * m_cid[:, :, None])
    balb[:H, :H] = np.clip(m_rgb, 0.02, 0.85)
    bhgt[:H, :H] = np.clip(0.25 + 0.45 * tuft_h + 0.18 * m_mac + 0.14 * m_fuzz, 0.0, 1.0)
    brgh[:H, :H] = np.clip(0.86 + (0.5 - tuft_h) * 0.10, 0.75, 0.96)
    bao[:H, :H] = np.clip(0.68 + 0.32 * tuft_h, 0.58, 1.0)

    # TR1: Sweet Dwarf Basil Leaf (rich glossy emerald green with distinct pinnate leaf venation!)
    lw, lh = H // 2, H
    uu = np.linspace(-1.0, 1.0, lw, dtype=np.float32)[None, :]
    vv = np.linspace(1.0, 0.0, lh, dtype=np.float32)[:, None]  # 0=base, 1=tip
    midrib = np.exp(-((uu / 0.042) ** 2)) * (1.0 - 0.5 * vv)
    # Curved pinnate lateral veins radiating upward from midrib
    v_phase = (vv * 9.5 - np.abs(uu) * 2.2) * math.tau
    lat_vein = np.power(np.clip(np.cos(v_phase), 0.0, 1.0), 10.0) * np.exp(-((np.abs(uu) - 0.42) ** 2) * 2.2)
    vein_mask = np.clip(midrib + 0.65 * lat_vein, 0.0, 1.0)
    ln = fbm(lh, lw, 10, 10, 4, seed=2201)
    c_basil_dark = np.array([0.095, 0.295, 0.095], dtype=np.float32)
    c_basil_lit = np.array([0.19, 0.46, 0.14], dtype=np.float32)
    c_vein = np.array([0.36, 0.58, 0.20], dtype=np.float32)
    b_leaf = (
        c_basil_dark[None, None, :] * (1.0 - ln[:, :, None] * 0.7)
        + c_basil_lit[None, None, :] * (ln[:, :, None] * 0.7 + 0.25 * vv[:, :, None])
    )
    b_leaf = b_leaf * (1.0 - vein_mask[:, :, None] * 0.55) + c_vein[None, None, :] * (vein_mask[:, :, None] * 0.55)
    balb[:H, H:H + lw] = np.clip(b_leaf, 0.04, 0.85)
    bhgt[:H, H:H + lw] = np.clip(0.55 + 0.22 * np.sin(v_phase) * 0.35 - 0.28 * vein_mask + (ln - 0.5) * 0.12, 0.0, 1.0)
    brgh[:H, H:H + lw] = np.clip(0.32 + 0.14 * vein_mask + (ln - 0.5) * 0.08, 0.24, 0.52)

    # TR2: Butterhead Lettuce Leaf (tender lime-butter heart fading to crisp meadow green edges!)
    ln2 = fbm(lh, lw, 8, 8, 4, seed=2215)
    midrib2 = np.exp(-((uu / 0.065) ** 2)) * (1.0 - 0.65 * vv)
    v_phase2 = (vv * 7.5 - np.abs(uu) * 1.9 + (ln2 - 0.5) * 0.5) * math.tau
    lat2 = np.power(np.clip(np.cos(v_phase2), 0.0, 1.0), 8.0)
    vein2 = np.clip(midrib2 * 1.1 + 0.45 * lat2, 0.0, 1.0)
    c_heart = np.array([0.58, 0.76, 0.28], dtype=np.float32)
    c_outer = np.array([0.23, 0.50, 0.16], dtype=np.float32)
    grad = np.clip(vv * 0.72 + np.abs(uu) * 0.42 + (ln2 - 0.5) * 0.20, 0.0, 1.0)
    let_rgb = c_heart[None, None, :] * (1.0 - grad[:, :, None]) + c_outer[None, None, :] * grad[:, :, None]
    let_rgb = let_rgb * (1.0 - 0.35 * vein2[:, :, None]) + np.array([0.74, 0.84, 0.46], dtype=np.float32)[None, None, :] * (0.35 * vein2[:, :, None])
    balb[:H, H + lw:] = np.clip(let_rgb, 0.06, 0.92)
    bhgt[:H, H + lw:] = np.clip(0.50 + 0.24 * vein2 + (ln2 - 0.5) * 0.22, 0.0, 1.0)
    brgh[:H, H + lw:] = np.clip(0.40 + 0.10 * (1.0 - grad) + (ln2 - 0.5) * 0.08, 0.30, 0.56)

    # BL: Layered Terrarium Substrate (PIL y=1024..2048 -> UV v=0.50..0.00!)
    #   UV v in [0.00..0.16] -> PIL rows [1720..2048] : Crushed Drainage Gravel Pebbles
    #   UV v in [0.16..0.24] -> PIL rows [1556..1720] : Activated Charcoal Filtration Band
    #   UV v in [0.24..0.50] -> PIL rows [1024..1556] : Rich Dark Martian Regolith-Compost Humus
    vy_sub = np.linspace(0.50, 0.00, H, dtype=np.float32)[:, None]  # UV v coordinate
    sub_wave = (fbm(H, H, 4, 8, 3, seed=2301) - 0.5) * 0.025
    peb_e, peb_id = voronoi_crackle(H, H, 42, 42, seed=2302)
    soil_n = fbm(H, H, 28, 28, 5, seed=2303)
    soil_gr = tile_noise(H, H, 220, 220, seed=2304)

    # Gravel color
    g_col = np.array([0.46, 0.43, 0.40], dtype=np.float32)[None, None, :] * (0.72 + 0.55 * peb_id[:, :, None])
    g_col[:, :, 0] += 0.03 * (peb_id > 0.65)
    g_col *= np.clip(peb_e * 5.0 + 0.35, 0.35, 1.05)[:, :, None]
    # Charcoal color
    ch_col = np.array([0.08, 0.082, 0.088], dtype=np.float32)[None, None, :] * (0.75 + 0.45 * soil_gr[:, :, None])
    # Dark Martian Regolith-Compost Humus
    co_col = np.array([0.165, 0.112, 0.082], dtype=np.float32)[None, None, :] * (0.70 + 0.55 * soil_n[:, :, None]) + (soil_gr[:, :, None] - 0.5) * 0.04

    v_eff = vy_sub + sub_wave
    m_gravel = np.clip((0.165 - v_eff) / 0.018, 0.0, 1.0)
    m_compost = np.clip((v_eff - 0.235) / 0.018, 0.0, 1.0)
    m_char = np.clip(1.0 - m_gravel - m_compost, 0.0, 1.0)
    sub_rgb = g_col * m_gravel[:, :, None] + ch_col * m_char[:, :, None] + co_col * m_compost[:, :, None]
    sub_h = (np.clip(peb_e * 2.8, 0.0, 1.0) * m_gravel + soil_gr * 0.4 * m_char + (soil_n * 0.6 + soil_gr * 0.4) * m_compost)
    balb[H:, :H] = np.clip(sub_rgb, 0.02, 0.90)
    bhgt[H:, :H] = np.clip(sub_h, 0.0, 1.0)
    brgh[H:, :H] = np.clip(0.82 * m_gravel + 0.92 * m_char + 0.86 * m_compost, 0.70, 0.96)
    bao[H:, :H] = np.clip(0.78 + 0.22 * sub_h, 0.65, 1.0)

    # BR1: Smooth Water-Worn Martian Basalt Stones
    st_n = fbm(H, H // 2, 10, 10, 5, seed=2401)
    st_v = np.power(np.clip(1.0 - np.abs(fbm(H, H // 2, 6, 6, 4, seed=2402) - 0.5) * 8.0, 0.0, 1.0), 3.0)
    st_rgb = np.array([0.16, 0.155, 0.165], dtype=np.float32)[None, None, :] + (st_n[:, :, None] - 0.5) * 0.09
    st_rgb += np.array([0.24, 0.14, 0.09], dtype=np.float32)[None, None, :] * st_v[:, :, None] * 0.55
    balb[H:, H:H + H // 2] = np.clip(st_rgb, 0.04, 0.85)
    bhgt[H:, H:H + H // 2] = np.clip(0.5 + (st_n - 0.5) * 0.35 - st_v * 0.18, 0.0, 1.0)
    brgh[H:, H:H + H // 2] = np.clip(0.56 + (st_n - 0.5) * 0.14, 0.40, 0.76)

    # BR2: Sculpted Dark Basalt-Ceramic Herb Pots (wheel-thrown ribs + mineral iron fleck)
    pt_y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    ribs = np.sin(pt_y * math.tau * 34.0) * 0.5 + 0.5
    pt_n = fbm(H, H // 2, 12, 12, 4, seed=2501)
    speck = (tile_noise(H, H // 2, 220, 140, seed=2502) > 0.90).astype(np.float32)
    pt_rgb = (
        np.array([0.155, 0.145, 0.148], dtype=np.float32)[None, None, :]
        + (pt_n[:, :, None] - 0.5) * 0.055
        + ribs[:, :, None] * 0.018
        + np.array([0.22, 0.13, 0.07], dtype=np.float32)[None, None, :] * speck[:, :, None] * 0.35
    )
    # Subtle warm bronze-iron rim glaze break near top (PIL y near H, i.e., pt_y < 0.12)
    rim_band = np.exp(-((pt_y / 0.09) ** 2))
    pt_rgb = pt_rgb * (1.0 - rim_band[:, :, None] * 0.45) + np.array([0.34, 0.21, 0.13], dtype=np.float32)[None, None, :] * (rim_band[:, :, None] * 0.45)
    balb[H:, H + H // 2:] = np.clip(pt_rgb, 0.04, 0.85)
    bhgt[H:, H + H // 2:] = np.clip(0.45 + 0.26 * ribs + (pt_n - 0.5) * 0.18, 0.0, 1.0)
    brgh[H:, H + H // 2:] = np.clip(0.76 - 0.24 * rim_band + (pt_n - 0.5) * 0.08, 0.42, 0.88)

    bnrm = height_to_normal_gl(bhgt, strength=3.0)
    borm = np.stack((bao, brgh, bmet), axis=-1)
    paths["keiko_bio_alb"] = save_rgb(balb, os.path.join(tex_dir, "keiko_botanical_alb.png"))
    paths["keiko_bio_orm"] = save_rgb(borm, os.path.join(tex_dir, "keiko_botanical_orm.png"))
    paths["keiko_bio_nrm"] = save_rgb(bnrm, os.path.join(tex_dir, "keiko_botanical_nrm.png"))

    # -----------------------------------------------------------------------
    # 3) Mat_Keiko_TerrariumGlass (512 x 512 RGBA — Ultra-clear optical Schott borosilicate glass!)
    #    Low center opacity (0.065) prevents milky veil over moss while crisp edge tint catches light!
    # -----------------------------------------------------------------------
    G = 512
    gl = np.zeros((G, G, 4), dtype=np.float32)
    gl[:, :, 0] = 0.66
    gl[:, :, 1] = 0.84
    gl[:, :, 2] = 0.82
    gy = np.linspace(1.0, 0.0, G, dtype=np.float32)[:, None]  # 1=top, 0=bottom
    gx = np.linspace(0.0, 1.0, G, dtype=np.float32)[None, :]
    edge_frame = np.exp(-((np.minimum(gx, 1.0 - gx) / 0.028) ** 2)) + np.exp(-((np.minimum(gy, 1.0 - gy) / 0.028) ** 2))
    dew = (tile_noise(G, G, 96, 96, seed=2901) > 0.86).astype(np.float32) * np.clip((0.20 - gy) / 0.20, 0.0, 1.0)
    gl[:, :, 3] = np.clip(0.062 + 0.105 * edge_frame + 0.035 * dew, 0.055, 0.22)
    paths["keiko_glass_rgba"] = save_rgba(gl, os.path.join(tex_dir, "keiko_terrarium_glass.png"))
    return paths


# ===========================================================================
# PROP 2 TEXTURES: ELENA GAME TABLE (3 Materials, 2K PBR)
# ===========================================================================
def synth_elena_textures(tex_dir: str) -> dict[str, str]:
    os.makedirs(tex_dir, exist_ok=True)
    paths: dict[str, str] = {}
    S = 2048
    H = S // 2  # 1024

    # -----------------------------------------------------------------------
    # 1) Mat_Elena_WalnutAndMetal_2K (2048 x 2048)
    #    Top Half (u:0..1, v:0.5..1.0) -> PIL [0:1024, 0:2048]: Honeycomb-Walnut Tabletop Marquetry!
    #    BL       (u:0..0.5, v:0..0.5) -> PIL [1024:2048, 0:1024]: Matte-Black Anodized Aluminum
    #    BR       (u:0.5..1, v:0..0.5) -> PIL [1024:2048, 1024:2048]: Dark Walnut Frame + Brass Ferrules
    # -----------------------------------------------------------------------
    alb = np.zeros((S, S, 3), dtype=np.float32)
    hgt = np.full((S, S), 0.5, dtype=np.float32)
    rgh = np.full((S, S), 0.45, dtype=np.float32)
    met = np.zeros((S, S), dtype=np.float32)
    ao = np.full((S, S), 0.96, dtype=np.float32)

    # Top half: Bespoke Honeycomb-Walnut Marquetry Tabletop (2048 x 1024)
    w_a, ha, ra = make_walnut_wood(H, S, seed=3101, horizontal=True, darkness=0.0)
    w_b, hb, rb = make_walnut_wood(H, S, seed=3102, horizontal=False, darkness=0.14)
    w_c, hc, rc = make_walnut_wood(H, S, seed=3103, horizontal=True, darkness=-0.08)

    # Analytical regular hex honeycomb grid over tabletop!
    yy = np.linspace(-0.39, 0.39, H, dtype=np.float32)[:, None]
    xx = np.linspace(-0.48, 0.48, S, dtype=np.float32)[None, :]
    hex_r = 0.056  # honeycomb cell radius on tabletop marquetry
    # Axial cube coordinates for pointy-top hex tiling
    qf = (math.sqrt(3.0) / 3.0 * xx - 1.0 / 3.0 * yy) / hex_r
    rf = (2.0 / 3.0 * yy) / hex_r
    sf = -qf - rf
    rq = np.round(qf)
    rr = np.round(rf)
    rs = np.round(sf)
    dq = np.abs(rq - qf)
    dr = np.abs(rr - rf)
    ds = np.abs(rs - sf)
    m_q = (dq > dr) & (dq > ds)
    m_r = (~m_q) & (dr > ds)
    rq = np.where(m_q, -rr - rs, rq)
    rr = np.where(m_r, -rq - rs, rr)
    # Center of each hex in tabletop coords
    cx = hex_r * math.sqrt(3.0) * (rq + rr * 0.5)
    cy = hex_r * 1.5 * rr
    lx = np.abs(xx - cx)
    ly = np.abs(yy - cy)
    # Hex edge distance (flat-to-flat apothem = hex_r * sqrt(3)/2)
    ap = hex_r * math.sqrt(3.0) * 0.5
    hex_d = np.maximum(lx, lx * 0.5 + ly * math.sqrt(3.0) * 0.5)
    seam = np.exp(-(((ap - hex_d) / 0.0018) ** 2))
    # Border band around tabletop edge (solid walnut picture-frame edge!)
    border_mask = (np.abs(xx) > 0.435) | (np.abs(yy) > 0.345)
    border_line = np.exp(-((np.minimum(np.abs(np.abs(xx) - 0.435), np.abs(np.abs(yy) - 0.345)) / 0.0022) ** 2))
    cell_t = (rq.astype(np.int32) * 3 + rr.astype(np.int32) * 5) % 3
    top_rgb = np.where((cell_t == 0)[:, :, None], w_a, np.where((cell_t == 1)[:, :, None], w_b, w_c))
    top_h = np.where(cell_t == 0, ha, np.where(cell_t == 1, hb, hc))
    top_r = np.where(cell_t == 0, ra, np.where(cell_t == 1, rb, rc))
    # Apply dark-walnut inlay seam inside honeycomb field, solid border outside
    top_rgb = np.where(border_mask[:, :, None], w_a * 0.88, top_rgb * (1.0 - seam[:, :, None] * 0.42))
    top_rgb = top_rgb * (1.0 - border_line[:, :, None] * 0.45) + np.array([0.11, 0.065, 0.04], dtype=np.float32)[None, None, :] * (border_line[:, :, None] * 0.45)
    top_h = np.where(border_mask, ha, top_h - seam * 0.14) - border_line * 0.16

    alb[:H, :] = np.clip(top_rgb, 0.02, 0.95)
    hgt[:H, :] = np.clip(top_h, 0.0, 1.0)
    rgh[:H, :] = np.clip(top_r, 0.30, 0.60)
    met[:H, :] = 0.0

    # BL: Matte-Black Anodized Aluminum
    ma_rgb, ma_h, ma_r = make_anodized_metal(H, H, (0.11, 0.12, 0.135), 0.35, seed=3201)
    alb[H:, :H] = ma_rgb
    hgt[H:, :H] = ma_h
    rgh[H:, :H] = ma_r
    met[H:, :H] = 0.86

    # BR: Dark Oiled Walnut (board game hex border ring & underside trim)
    dw_rgb, dw_h, dw_r = make_walnut_wood(H, H, seed=3301, horizontal=True, darkness=0.25)
    alb[H:, H:] = dw_rgb
    hgt[H:, H:] = dw_h
    rgh[H:, H:] = dw_r
    met[H:, H:] = 0.0
    # Subtle brass ferrule patch in far bottom-right corner (u:0.85..1.0, v:0.0..0.15 -> PIL y:1740..2048, x:1740..2048)
    br_rgb, br_h, br_r = make_anodized_metal(308, 308, (0.76, 0.60, 0.31), 0.28, seed=3310)
    alb[1740:, 1740:] = br_rgb
    hgt[1740:, 1740:] = br_h
    rgh[1740:, 1740:] = br_r
    met[1740:, 1740:] = 0.90

    nrm = height_to_normal_gl(hgt, strength=2.0)
    orm = np.stack((ao, rgh, met), axis=-1)
    paths["elena_wm_alb"] = save_rgb(alb, os.path.join(tex_dir, "elena_walnutmetal_alb.png"))
    paths["elena_wm_orm"] = save_rgb(orm, os.path.join(tex_dir, "elena_walnutmetal_orm.png"))
    paths["elena_wm_nrm"] = save_rgb(nrm, os.path.join(tex_dir, "elena_walnutmetal_nrm.png"))

    # -----------------------------------------------------------------------
    # 2) Mat_Elena_CharcoalFelt_2K (2048 x 2048 — Warm-Charcoal Architectural Wool Felt)
    # -----------------------------------------------------------------------
    fn_mac = fbm(S, S, 12, 12, 4, seed=3401)
    fn_med = tile_noise(S, S, 180, 180, seed=3402)
    fn_fib1 = tile_noise(S, S, 512, 64, seed=3403)
    fn_fib2 = tile_noise(S, S, 64, 512, seed=3404)
    weave = 0.5 * fn_fib1 + 0.5 * fn_fib2
    heather = (tile_noise(S, S, 360, 360, seed=3405) > 0.82).astype(np.float32)

    f_alb = (
        np.array([0.215, 0.202, 0.195], dtype=np.float32)[None, None, :]
        + (fn_mac[:, :, None] - 0.5) * 0.045
        + (weave[:, :, None] - 0.5) * 0.040
        + np.array([0.075, 0.068, 0.060], dtype=np.float32)[None, None, :] * heather[:, :, None]
    )
    f_hgt = np.clip(0.50 + (weave - 0.5) * 0.42 + (fn_med - 0.5) * 0.22, 0.0, 1.0)
    f_rgh = np.clip(0.88 + (fn_mac - 0.5) * 0.08, 0.78, 0.96)
    f_met = np.zeros((S, S), dtype=np.float32)
    f_ao = np.clip(0.86 + 0.14 * f_hgt, 0.76, 1.0)

    f_nrm = height_to_normal_gl(f_hgt, strength=2.6)
    f_orm = np.stack((f_ao, f_rgh, f_met), axis=-1)
    paths["elena_felt_alb"] = save_rgb(np.clip(f_alb, 0.04, 0.85), os.path.join(tex_dir, "elena_felt_alb.png"))
    paths["elena_felt_orm"] = save_rgb(f_orm, os.path.join(tex_dir, "elena_felt_orm.png"))
    paths["elena_felt_nrm"] = save_rgb(f_nrm, os.path.join(tex_dir, "elena_felt_nrm.png"))

    # -----------------------------------------------------------------------
    # 3) Mat_Elena_BoardGameAtlas_2K (2048 x 2048)
    #    Row 1 (v:0.66..1.00 -> PIL y:0..696):   5 Painted Wooden Hex Terrain Tiles (each ~409 x 696)
    #    Row 2 (v:0.33..0.66 -> PIL y:696..1372):
    #        Left  (u:0.00..0.50 -> x:0..1024):   4 Player Tray Cards (2x2 grid)
    #        Mid   (u:0.50..0.75 -> x:1024..1536): Resource Card Back Art
    #        Right (u:0.75..1.00 -> x:1536..2048): Card Stack Sides (top) + 6 Ivory Dice Faces (bottom)
    #    Row 3 (v:0.00..0.33 -> PIL y:1372..2048): 4-Player Lacquered Wood Pieces
    #        Crimson (0..512), Cobalt (512..1024), Ochre (1024..1536), Cream (1536..2048)
    # -----------------------------------------------------------------------
    galb = np.full((S, S, 3), 0.18, dtype=np.float32)
    ghgt = np.full((S, S), 0.50, dtype=np.float32)
    grgh = np.full((S, S), 0.52, dtype=np.float32)
    gmet = np.zeros((S, S), dtype=np.float32)
    gao = np.full((S, S), 0.96, dtype=np.float32)

    r1_h = 696
    r2_y0, r2_y1 = 696, 1372
    r2_h = r2_y1 - r2_y0
    r3_y0 = 1372
    r3_h = S - r3_y0

    # --- ROW 1: 5 Painted Wooden Hex Terrain Tiles ---
    tile_specs = [
        # (name, base_c, hi_c, dark_c, pattern)
        ("PLAINS",  (0.71, 0.34, 0.21), (0.85, 0.50, 0.31), (0.48, 0.20, 0.12), "dunes"),
        ("GLACIER", (0.31, 0.48, 0.58), (0.64, 0.78, 0.85), (0.17, 0.29, 0.39), "ice"),
        ("QUARRY",  (0.24, 0.245, 0.265),(0.41, 0.41, 0.44), (0.12, 0.12, 0.14), "basalt"),
        ("HYDRO",   (0.25, 0.51, 0.25), (0.46, 0.72, 0.33), (0.14, 0.32, 0.16), "hydro"),
        ("CANYON",  (0.76, 0.53, 0.22), (0.89, 0.70, 0.36), (0.49, 0.30, 0.11), "canyon"),
    ]
    tw_list = [0, 410, 820, 1230, 1640, 2048]
    for idx, (tname, c0, c1, cd, pat) in enumerate(tile_specs):
        x0, x1 = tw_list[idx], tw_list[idx + 1]
        tw = x1 - x0
        # Subtle birch wood grain beneath painted wooden hex!
        w_gr = tile_noise(r1_h, tw, 120, 16, 4001 + idx * 17)
        t_fbm = fbm(r1_h, tw, 6, 6, 4, 4100 + idx * 23)
        yy_t = np.linspace(-1.0, 1.0, r1_h, dtype=np.float32)[:, None]
        xx_t = np.linspace(-1.0, 1.0, tw, dtype=np.float32)[None, :]
        rad_t = np.sqrt(xx_t * xx_t + yy_t * yy_t)

        if pat == "dunes":
            topo = 0.5 + 0.5 * np.sin((yy_t * 6.0 + xx_t * 2.5 + t_fbm * 2.4) * math.pi)
        elif pat == "ice":
            ve, _ = voronoi_crackle(r1_h, tw, 9, 9, 4201)
            topo = np.clip(1.0 - np.exp(-((ve / 0.08) ** 2)) * 0.85, 0.0, 1.0)
            topo = 0.5 * topo + 0.5 * t_fbm
        elif pat == "basalt":
            ve, vc = voronoi_crackle(r1_h, tw, 12, 12, 4202)
            topo = np.clip(ve * 1.8 * 0.5 + vc * 0.5, 0.0, 1.0)
        elif pat == "hydro":
            # Terraced crop rows + circular geodesic dome plot outline!
            rows = 0.5 + 0.5 * np.sin((yy_t * 14.0 + xx_t * 5.0) * math.pi)
            ring = np.exp(-(((rad_t - 0.42) / 0.035) ** 2))
            topo = np.clip(rows * 0.55 + t_fbm * 0.45 + ring * 0.4, 0.0, 1.0)
        else:  # canyon
            steps = np.floor((t_fbm * 5.5 + np.sin(xx_t * 3.0) * 0.4)) / 5.5
            topo = np.clip(steps * 0.75 + t_fbm * 0.25, 0.0, 1.0)

        base_c = np.array(c0, dtype=np.float32)
        hi_c = np.array(c1, dtype=np.float32)
        dk_c = np.array(cd, dtype=np.float32)
        col = np.where(
            (topo > 0.5)[:, :, None],
            base_c[None, None, :] * (2.0 - 2.0 * topo[:, :, None]) + hi_c[None, None, :] * (2.0 * topo[:, :, None] - 1.0),
            dk_c[None, None, :] * (1.0 - 2.0 * topo[:, :, None]) + base_c[None, None, :] * (2.0 * topo[:, :, None]),
        )
        # Blend subtle wood grain + warm edge vignette for beveled wooden hex look
        col *= (0.90 + 0.16 * w_gr[:, :, None])
        # Subtle laser-etched border ring & perfectly circular center hex emblem via PIL!
        img_t = Image.fromarray(np.clip(col * 255.0, 0, 255).astype(np.uint8), "RGB")
        tdraw = ImageDraw.Draw(img_t)
        cx_i, cy_i = tw // 2, r1_h // 2
        # Square pixel radius inside cell (1:1 aspect ratio matching UV hex mapping!)
        rr_px = int(tw * 0.44)
        pts_hex = []
        for k in range(6):
            ang = math.radians(60 * k + 30)
            pts_hex.append((cx_i + int(rr_px * math.cos(ang)), cy_i + int(rr_px * math.sin(ang))))
        tdraw.polygon(pts_hex, outline=(240, 228, 200), width=4)
        # Perfectly circular cream-birch number token in center
        tdraw.ellipse([cx_i - 40, cy_i - 40, cx_i + 40, cy_i + 40], fill=(236, 226, 202), outline=(58, 42, 30), width=3)
        f_num = load_font(38, bold=True)
        nums = ["6", "8", "5", "9", "4"]
        tdraw.text((cx_i - 11, cy_i - 23), nums[idx], fill=(38, 26, 18), font=f_num)

        galb[:r1_h, x0:x1] = np.asarray(img_t, dtype=np.float32) / 255.0
        ghgt[:r1_h, x0:x1] = np.clip(0.42 + 0.34 * topo + 0.10 * w_gr, 0.0, 1.0)
        grgh[:r1_h, x0:x1] = 0.46 if pat == "ice" else 0.56

    # --- ROW 2 LEFT (0..1024, 696..1372): 4 Player Tray Cards (2x2 grid) ---
    p_colors = [
        ("CRIMSON", (184, 52, 46), (235, 225, 206)),
        ("COBALT",  (45, 96, 168), (235, 225, 206)),
        ("OCHRE",   (208, 146, 38), (235, 225, 206)),
        ("CREAM",   (112, 102, 86), (242, 236, 222)),
    ]
    pw, ph = 512, r2_h // 2
    f_pt = load_font(26, bold=True)
    f_ps = load_font(18, bold=False)
    for pi, (pname, pcol, bg) in enumerate(p_colors):
        px = (pi % 2) * pw
        py = r2_y0 + (pi // 2) * ph
        card = Image.new("RGB", (pw, ph), bg)
        cdraw = ImageDraw.Draw(card)
        cdraw.rectangle([10, 10, pw - 10, ph - 10], outline=pcol, width=7)
        cdraw.rectangle([10, 10, pw - 10, 62], fill=pcol)
        cdraw.text((28, 22), f"HAB-3 COLONIST  ·  {pname}", fill=(248, 245, 236), font=f_pt)
        # Resource track boxes
        labels = ["ORE", "ICE", "BIO", "PWR"]
        box_cols = [(184, 92, 58), (82, 134, 162), (76, 142, 74), (206, 152, 52)]
        for bi in range(4):
            bx = 28 + bi * 116
            cdraw.rectangle([bx, 82, bx + 102, 188], fill=(224, 214, 194), outline=(145, 132, 114), width=2)
            cdraw.rectangle([bx + 8, 90, bx + 94, 116], fill=box_cols[bi])
            cdraw.text((bx + 28, 92), labels[bi], fill=(248, 246, 240), font=f_ps)
            cdraw.text((bx + 18, 132), "+1 / SOL", fill=(70, 58, 48), font=f_ps)
        # Bottom VP pips
        cdraw.text((28, 212), "BUILD COSTS:  DOME [2]   ROVER [1]   OUTPOST [3]", fill=(62, 52, 42), font=f_ps)
        for vi in range(10):
            vx = 32 + vi * 45
            cdraw.ellipse([vx, 250, vx + 30, 280], fill=pcol if vi < 4 else (216, 206, 186), outline=(80, 68, 56), width=2)
            cdraw.text((vx + 9, 255), str(vi + 1), fill=(250, 248, 242) if vi < 4 else (75, 65, 55), font=f_ps)
        galb[py:py + ph, px:px + pw] = np.asarray(card, dtype=np.float32) / 255.0
        grgh[py:py + ph, px:px + pw] = 0.68

    # --- ROW 2 MID (1024..1536, 696..1372): Resource Card Back Artwork ---
    cw, ch = 512, r2_h
    cback = Image.new("RGB", (cw, ch), (236, 228, 210))
    bdraw = ImageDraw.Draw(cback)
    bdraw.rectangle([22, 22, cw - 22, ch - 22], fill=(32, 46, 66), outline=(196, 142, 62), width=6)
    bdraw.rectangle([38, 38, cw - 38, ch - 38], outline=(218, 178, 108), width=2)
    # Orbital Mars emblem in center
    cx_b, cy_b = cw // 2, ch // 2
    bdraw.ellipse([cx_b - 135, cy_b - 135, cx_b + 135, cy_b + 135], outline=(206, 152, 74), width=3)
    bdraw.ellipse([cx_b - 95, cy_b - 95, cx_b + 95, cy_b + 95], outline=(168, 92, 54), width=4)
    bdraw.ellipse([cx_b - 62, cy_b - 62, cx_b + 62, cy_b + 62], fill=(176, 78, 46), outline=(232, 198, 134), width=3)
    # Crisp hex lattice lines
    for k in range(6):
        a = math.radians(60 * k)
        bdraw.line([(cx_b, cy_b), (cx_b + int(135 * math.cos(a)), cy_b + int(135 * math.sin(a)))], fill=(218, 178, 108), width=2)
    f_cb = load_font(30, bold=True)
    bdraw.text((112, 76), "ARCADIA HEX", fill=(235, 212, 168), font=f_cb)
    bdraw.text((118, ch - 118), "RESOURCE DECK", fill=(235, 212, 168), font=load_font(26, bold=True))
    galb[r2_y0:r2_y1, 1024:1536] = np.asarray(cback, dtype=np.float32) / 255.0
    grgh[r2_y0:r2_y1, 1024:1536] = 0.56

    # --- ROW 2 RIGHT (1536..2048, 696..1372): Card Stack Edge Striations (top) + Dice Faces (bottom) ---
    # Top half (y:696..960): Stacked cream linen card edges
    sh_c = 264
    stri = 0.5 + 0.5 * np.sin(np.linspace(0.0, 26.0 * math.tau, sh_c, dtype=np.float32))[:, None]
    edge_rgb = np.array([0.86, 0.82, 0.74], dtype=np.float32)[None, None, :] * (0.86 + 0.14 * stri[:, :, None])
    galb[r2_y0:r2_y0 + sh_c, 1536:2048] = np.broadcast_to(edge_rgb, (sh_c, 512, 3))
    ghgt[r2_y0:r2_y0 + sh_c, 1536:2048] = 0.4 + 0.35 * stri
    grgh[r2_y0:r2_y0 + sh_c, 1536:2048] = 0.78

    # Bottom half (y:960..1372, h=412, w=512): 3x2 Ivory Wooden Dice Pip Faces (1..6)!
    dh_all = r2_y1 - (r2_y0 + sh_c)  # 412
    dice_img = Image.new("RGB", (512, dh_all), (238, 229, 206))
    ddraw = ImageDraw.Draw(dice_img)
    cell_w = 512 // 3
    cell_h = dh_all // 2
    pip_layouts = {
        1: [(0.5, 0.5)],
        2: [(0.28, 0.28), (0.72, 0.72)],
        3: [(0.26, 0.26), (0.5, 0.5), (0.74, 0.74)],
        4: [(0.28, 0.28), (0.72, 0.28), (0.28, 0.72), (0.72, 0.72)],
        5: [(0.26, 0.26), (0.74, 0.26), (0.5, 0.5), (0.26, 0.74), (0.74, 0.74)],
        6: [(0.28, 0.24), (0.72, 0.24), (0.28, 0.50), (0.72, 0.50), (0.28, 0.76), (0.72, 0.76)],
    }
    for face_i in range(6):
        gx_d = (face_i % 3) * cell_w
        gy_d = (face_i // 3) * cell_h
        ddraw.rectangle([gx_d + 4, gy_d + 4, gx_d + cell_w - 4, gy_d + cell_h - 4],
                        fill=(242, 234, 212), outline=(206, 194, 168), width=3)
        pr = 16
        for (pxf, pyf) in pip_layouts[face_i + 1]:
            pcx = gx_d + int(pxf * cell_w)
            pcy = gy_d + int(pyf * cell_h)
            ddraw.ellipse([pcx - pr, pcy - pr, pcx + pr, pcy + pr], fill=(38, 28, 22))
    galb[r2_y0 + sh_c:r2_y1, 1536:2048] = np.asarray(dice_img, dtype=np.float32) / 255.0
    grgh[r2_y0 + sh_c:r2_y1, 1536:2048] = 0.44

    # --- ROW 3 (y:1372..2048): 4-Player Lacquered Wood Piece Swatches ---
    swatches = [
        (0.72, 0.17, 0.14),  # Crimson
        (0.16, 0.36, 0.66),  # Cobalt
        (0.84, 0.59, 0.16),  # Ochre
        (0.91, 0.87, 0.77),  # Cream
    ]
    for si, sc in enumerate(swatches):
        sx0, sx1 = si * 512, (si + 1) * 512
        wn = tile_noise(r3_h, 512, 96, 18, 4500 + si * 31)
        wm = fbm(r3_h, 512, 8, 8, 3, 4550 + si * 31)
        s_rgb = np.array(sc, dtype=np.float32)[None, None, :] * (0.88 + 0.16 * wn[:, :, None] + (wm[:, :, None] - 0.5) * 0.08)
        galb[r3_y0:, sx0:sx1] = np.clip(s_rgb, 0.04, 0.96)
        ghgt[r3_y0:, sx0:sx1] = 0.5 + (wn - 0.5) * 0.16
        grgh[r3_y0:, sx0:sx1] = 0.34  # satin lacquered hobby wood

    gnrm = height_to_normal_gl(ghgt, strength=1.8)
    gorm = np.stack((gao, grgh, gmet), axis=-1)
    paths["elena_game_alb"] = save_rgb(galb, os.path.join(tex_dir, "elena_boardgame_alb.png"))
    paths["elena_game_orm"] = save_rgb(gorm, os.path.join(tex_dir, "elena_boardgame_orm.png"))
    paths["elena_game_nrm"] = save_rgb(gnrm, os.path.join(tex_dir, "elena_boardgame_nrm.png"))
    return paths


# ===========================================================================
# PROP 3 TEXTURES: MEI BASALT CERAMICS (4 Materials, 2K PBR)
# ===========================================================================
def synth_mei_textures(tex_dir: str) -> dict[str, str]:
    os.makedirs(tex_dir, exist_ok=True)
    paths: dict[str, str] = {}
    S = 2048
    H = S // 2  # 1024

    # -----------------------------------------------------------------------
    # 1) Mat_Mei_ShelfHardware_2K (2048 x 2048)
    #    Left Half  (u:0.0..0.5): Matte-Black Anodized 6061 Aluminum
    #    Right Half (u:0.5..1.0): Satin Brushed Warm Architectural Brass
    # -----------------------------------------------------------------------
    halb = np.zeros((S, S, 3), dtype=np.float32)
    hhgt = np.full((S, S), 0.5, dtype=np.float32)
    hrgh = np.full((S, S), 0.35, dtype=np.float32)
    hmet = np.full((S, S), 0.88, dtype=np.float32)
    hao = np.full((S, S), 0.96, dtype=np.float32)

    al_rgb, al_h, al_r = make_anodized_metal(S, H, (0.105, 0.115, 0.130), 0.36, seed=5101)
    br_rgb, br_h, br_r = make_anodized_metal(S, H, (0.81, 0.64, 0.33), 0.25, seed=5102)
    halb[:, :H] = al_rgb
    hhgt[:, :H] = al_h
    hrgh[:, :H] = al_r
    hmet[:, :H] = 0.86

    halb[:, H:] = br_rgb
    hhgt[:, H:] = br_h
    hrgh[:, H:] = br_r
    hmet[:, H:] = 0.92

    hnrm = height_to_normal_gl(hhgt, strength=1.8)
    horm = np.stack((hao, hrgh, hmet), axis=-1)
    paths["mei_hw_alb"] = save_rgb(halb, os.path.join(tex_dir, "mei_hardware_alb.png"))
    paths["mei_hw_orm"] = save_rgb(horm, os.path.join(tex_dir, "mei_hardware_orm.png"))
    paths["mei_hw_nrm"] = save_rgb(hnrm, os.path.join(tex_dir, "mei_hardware_nrm.png"))

    # -----------------------------------------------------------------------
    # 2) Mat_Mei_BasaltCeramics_2K (2048 x 2048)
    #    Left Half (u:0.0..0.5, v:0.0..1.0): Obsidian-Bronze Kiln-Fired Crackle Glaze
    #        Inspired by verified 09_isru_fired_basalt_ceramic_glaze!
    #        v in [0.00..0.14]: Raw unglazed matte sintered basalt foot ring
    #        v in [0.14..0.82]: Crackle obsidian-bronze tenmoku volcanic glaze + wheel ribs
    #        v in [0.82..1.00]: Oxidized copper-bronze rim flash!
    #    TR (u:0.5..1.0, v:0.45..1.00 -> PIL y:0..1126): Martian Stoneware (Espresso Cups & Carafe)
    #        v in [0.45..0.54]: Raw basalt foot ring
    #        v in [0.54..0.88]: Silky charcoal-basalt stoneware w/ warm kiln bronze shoulder drip
    #        v in [0.88..1.00]: Warm oxidized iron-copper lip break
    #    BR (u:0.5..1.0, v:0.00..0.45 -> PIL y:1126..2048): Dried Pressed Basil/Rosemary Sprig
    # -----------------------------------------------------------------------
    calb = np.zeros((S, S, 3), dtype=np.float32)
    chgt = np.full((S, S), 0.5, dtype=np.float32)
    crgh = np.full((S, S), 0.30, dtype=np.float32)
    cmet = np.zeros((S, S), dtype=np.float32)
    cao = np.full((S, S), 0.96, dtype=np.float32)

    # LEFT HALF: Kiln-Fired Obsidian-Bronze Glaze (2048 x 1024)
    vy_l = np.linspace(1.0, 0.0, S, dtype=np.float32)[:, None]  # UV v (1 at top, 0 at bottom)
    cr_edge, cr_cid = voronoi_crackle(S, H, 34, 18, seed=5201)
    cr_fine, _ = voronoi_crackle(S, H, 88, 46, seed=5202)
    gl_flow = fbm(S, H, 10, 6, 5, seed=5203)
    throw_ribs = 0.5 + 0.5 * np.sin(vy_l * math.tau * 46.0 + (gl_flow - 0.5) * 1.2)
    grit = tile_noise(S, H, 300, 160, seed=5204)

    # Fine dark craze cracks (authentic crazed volcanic basalt glaze!)
    crack_main = np.exp(-((cr_edge / 0.032) ** 2))
    crack_sub = np.exp(-((cr_fine / 0.042) ** 2)) * 0.45
    cracks = np.clip(crack_main + crack_sub, 0.0, 1.0)

    # Obsidian-bronze color palette matching 09_isru_fired_basalt_ceramic_glaze
    c_obs = np.array([0.075, 0.068, 0.072], dtype=np.float32)    # deep volcanic obsidian pool
    c_brz = np.array([0.38, 0.21, 0.095], dtype=np.float32)      # rich kiln-fired bronze glaze
    c_cop = np.array([0.62, 0.35, 0.145], dtype=np.float32)      # warm copper-bronze rim flash
    c_raw = np.array([0.195, 0.178, 0.172], dtype=np.float32)    # raw matte unglazed basalt clay

    bronze_pool = np.clip((gl_flow * 0.72 + cr_cid * 0.38 - 0.24) * 1.45, 0.0, 1.0)
    glaze_rgb = c_obs[None, None, :] * (1.0 - bronze_pool[:, :, None]) + c_brz[None, None, :] * bronze_pool[:, :, None]
    # Rim copper-bronze flash near v > 0.80 (organic wavy boundary!)
    rim_flash = np.clip((vy_l + (gl_flow - 0.5) * 0.14 - 0.76) / 0.16, 0.0, 1.0)
    glaze_rgb = glaze_rgb * (1.0 - rim_flash[:, :, None] * 0.78) + c_cop[None, None, :] * (rim_flash[:, :, None] * 0.78)
    # Darken glaze craze fracture crevices
    glaze_rgb *= (1.0 - cracks[:, :, None] * 0.62)

    # Raw unglazed basalt foot ring at bottom (v < 0.14 + organic glaze drip!)
    drip_wave = 0.145 + (gl_flow - 0.5) * 0.055
    m_raw = np.clip((drip_wave - vy_l) / 0.016, 0.0, 1.0)
    raw_rgb = c_raw[None, None, :] * (0.82 + 0.34 * grit[:, :, None])
    l_rgb = glaze_rgb * (1.0 - m_raw[:, :, None]) + raw_rgb * m_raw[:, :, None]

    l_hgt = (0.58 + 0.14 * throw_ribs - 0.34 * cracks + (gl_flow - 0.5) * 0.12) * (1.0 - m_raw) + (0.38 + 0.25 * grit) * m_raw
    l_rgh = (0.18 + 0.10 * (1.0 - bronze_pool) + 0.28 * cracks + 0.05 * rim_flash) * (1.0 - m_raw) + 0.86 * m_raw
    l_met = (0.12 + 0.22 * rim_flash + 0.08 * bronze_pool) * (1.0 - m_raw) * (1.0 - cracks)
    l_ao = np.clip(1.0 - 0.30 * cracks * (1.0 - m_raw), 0.65, 1.0)

    calb[:, :H] = np.clip(l_rgb, 0.02, 0.92)
    chgt[:, :H] = np.clip(l_hgt, 0.0, 1.0)
    crgh[:, :H] = np.clip(l_rgh, 0.14, 0.92)
    cmet[:, :H] = np.clip(l_met, 0.0, 0.42)
    cao[:, :H] = l_ao

    # TOP-RIGHT (PIL y:0..1126, x:1024..2048 -> UV v:0.45..1.00): Martian Stoneware Cups & Carafe
    tr_h = 1126
    vy_tr = np.linspace(1.0, 0.0, tr_h, dtype=np.float32)[:, None]  # local 0=foot, 1=rim
    sw_flow = fbm(tr_h, H, 12, 10, 4, seed=5301)
    sw_ribs = 0.5 + 0.5 * np.sin(vy_tr * math.tau * 42.0)
    sw_grit = tile_noise(tr_h, H, 260, 260, seed=5302)
    sw_speck = (tile_noise(tr_h, H, 180, 180, seed=5303) > 0.88).astype(np.float32)

    c_sw_dark = np.array([0.14, 0.135, 0.142], dtype=np.float32)   # silky charcoal stoneware
    c_sw_warm = np.array([0.28, 0.22, 0.185], dtype=np.float32)    # warm iron-ash blush
    c_sw_lip  = np.array([0.55, 0.32, 0.16], dtype=np.float32)     # toasted bronze pouring lip
    # Shoulder bronze-ochre kiln drip around vy_tr in [0.55..0.95]
    drip_m = np.clip((vy_tr + (sw_flow - 0.5) * 0.26 - 0.58) / 0.24, 0.0, 1.0)
    lip_m = np.clip((vy_tr - 0.86) / 0.12, 0.0, 1.0)
    sw_rgb = (
        c_sw_dark[None, None, :] * (1.0 - drip_m[:, :, None] * 0.65)
        + c_sw_warm[None, None, :] * (drip_m[:, :, None] * 0.65)
    )
    sw_rgb = sw_rgb * (1.0 - lip_m[:, :, None] * 0.65) + c_sw_lip[None, None, :] * (lip_m[:, :, None] * 0.65)
    sw_rgb += np.array([0.22, 0.12, 0.06], dtype=np.float32)[None, None, :] * sw_speck[:, :, None] * 0.40
    # Raw foot ring at local vy_tr < 0.14
    m_sw_raw = np.clip((0.14 + (sw_flow - 0.5) * 0.03 - vy_tr) / 0.018, 0.0, 1.0)
    sw_raw_rgb = c_raw[None, None, :] * (0.84 + 0.30 * sw_grit[:, :, None])
    sw_rgb = sw_rgb * (1.0 - m_sw_raw[:, :, None]) + sw_raw_rgb * m_sw_raw[:, :, None]

    calb[:tr_h, H:] = np.clip(sw_rgb, 0.03, 0.90)
    chgt[:tr_h, H:] = np.clip((0.52 + 0.20 * sw_ribs + (sw_flow - 0.5) * 0.12) * (1.0 - m_sw_raw) + (0.40 + 0.22 * sw_grit) * m_sw_raw, 0.0, 1.0)
    crgh[:tr_h, H:] = np.clip((0.34 - 0.08 * lip_m + (sw_flow - 0.5) * 0.08) * (1.0 - m_sw_raw) + 0.86 * m_sw_raw, 0.22, 0.90)
    cmet[:tr_h, H:] = np.clip((0.06 + 0.14 * lip_m) * (1.0 - m_sw_raw), 0.0, 0.24)

    # BOTTOM-RIGHT (PIL y:1126..2048, x:1024..2048): Dried Pressed Basil/Rosemary Sprig
    br_h = S - tr_h
    dn = fbm(br_h, H, 14, 14, 4, seed=5401)
    # Left strip (x:1024..1400): woody dried herb stem; Right strip (x:1400..2048): dried sage-olive leaves
    calb[tr_h:, H:1400] = np.clip(np.array([0.33, 0.26, 0.17], dtype=np.float32)[None, None, :] + (dn[:, :376, None] - 0.5) * 0.10, 0.06, 0.8)
    calb[tr_h:, 1400:] = np.clip(np.array([0.30, 0.37, 0.23], dtype=np.float32)[None, None, :] + (dn[:, 376:, None] - 0.5) * 0.14, 0.08, 0.8)
    chgt[tr_h:, H:] = 0.5 + (dn - 0.5) * 0.30
    crgh[tr_h:, H:] = 0.80
    cmet[tr_h:, H:] = 0.0

    cnrm = height_to_normal_gl(chgt, strength=2.6)
    corm = np.stack((cao, crgh, cmet), axis=-1)
    paths["mei_cer_alb"] = save_rgb(calb, os.path.join(tex_dir, "mei_ceramics_alb.png"))
    paths["mei_cer_orm"] = save_rgb(corm, os.path.join(tex_dir, "mei_ceramics_orm.png"))
    paths["mei_cer_nrm"] = save_rgb(cnrm, os.path.join(tex_dir, "mei_ceramics_nrm.png"))

    # -----------------------------------------------------------------------
    # 3) Mat_Mei_BasaltGlass (1024 x 1024 RGBA + ORM + Normal)
    #    Deep smoky volcanic amber-to-teal annealed iridescent basalt-glass!
    #    Translucent enough to reveal the dried botanical sprig stem inside Vase 1!
    # -----------------------------------------------------------------------
    G = 1024
    vy_g = np.linspace(1.0, 0.0, G, dtype=np.float32)[:, None]  # UV v: 0=base, 1=rim
    vx_g = np.linspace(0.0, 1.0, G, dtype=np.float32)[None, :]
    swirl = fbm(G, G, 6, 8, 4, seed=5501)
    anneal = 0.5 + 0.5 * np.sin((vy_g * 5.0 + swirl * 1.4 + np.sin(vx_g * math.tau) * 0.25) * math.pi)

    c_amb_dk = np.array([0.16, 0.085, 0.036], dtype=np.float32) # deep smoked volcanic obsidian-amber base
    c_amber  = np.array([0.42, 0.22, 0.075], dtype=np.float32)  # rich annealed smoked bronze-amber
    c_teal   = np.array([0.055, 0.30, 0.33], dtype=np.float32)  # deep jewel volcanic basalt-teal!

    # Smooth iridescent band across belly (v ~ 0.32..0.76)
    teal_band = np.exp(-(((vy_g - 0.53 + (swirl - 0.5) * 0.14) / 0.24) ** 2))
    base_dark = np.exp(-((vy_g / 0.16) ** 2))
    g_rgb = c_amber[None, None, :] * (1.0 - teal_band[:, :, None] * 0.80) + c_teal[None, None, :] * (teal_band[:, :, None] * 0.80)
    g_rgb = g_rgb * (1.0 - base_dark[:, :, None] * 0.65) + c_amb_dk[None, None, :] * (base_dark[:, :, None] * 0.65)
    g_rgb *= (0.86 + 0.26 * anneal[:, :, None])

    # Alpha: thick smoked glass foot (0.84), luminous smoky translucent wall (0.56..0.68), crisp rim (0.78)
    rim_a = np.exp(-(((1.0 - vy_g) / 0.042) ** 2)) * 0.20
    g_alpha = np.clip(0.56 + 0.30 * base_dark + rim_a + 0.07 * anneal, 0.50, 0.88)

    g_rgba = np.concatenate((np.clip(g_rgb, 0.03, 0.95), g_alpha[:, :, None]), axis=-1)
    g_rgh = np.clip(0.055 + 0.035 * (1.0 - anneal), 0.04, 0.11)
    # Subtle iridescent dichroic metallic glint along the annealed teal band!
    g_met = np.clip(0.14 + 0.18 * teal_band * anneal, 0.10, 0.34)
    g_ao = np.full((G, G), 0.98, dtype=np.float32)
    g_hgt = 0.5 + (swirl - 0.5) * 0.08 + np.sin(vy_g * math.tau * 18.0) * 0.03
    g_nrm = height_to_normal_gl(g_hgt, strength=0.65)
    g_orm = np.stack((g_ao, g_rgh, g_met), axis=-1)

    paths["mei_glass_rgba"] = save_rgba(g_rgba, os.path.join(tex_dir, "mei_basalt_glass_rgba.png"))
    paths["mei_glass_orm"] = save_rgb(g_orm, os.path.join(tex_dir, "mei_basalt_glass_orm.png"))
    paths["mei_glass_nrm"] = save_rgb(g_nrm, os.path.join(tex_dir, "mei_basalt_glass_nrm.png"))
    return paths


def generate_all(tex_dir: str) -> dict[str, dict[str, str]]:
    print(f"[tex_synth] Synthesizing 2K procedural PBR texture suites in: {tex_dir}")
    out = {
        "keiko": synth_keiko_textures(tex_dir),
        "elena": synth_elena_textures(tex_dir),
        "mei": synth_mei_textures(tex_dir),
    }
    print("[tex_synth] All 3 2K PBR suites complete!")
    return out
