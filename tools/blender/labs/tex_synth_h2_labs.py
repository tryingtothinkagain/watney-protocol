"""
tex_synth_h2_labs.py — Pure-Procedural 2K PBR Texture Synthesizer (NumPy + Pillow)
for H2 Basement Neighbor Science Lab Hero Benches (Keiko B-01, Tessa B-02, Kwame N-01).

ZERO AI image generation. ZERO repository edits.
Generates 2048x2048 Albedo, ORM (R=AO, G=Roughness, B=Metallic), OpenGL (+Y) Normal,
RGBA Glass, and 2K Emissive maps strictly inside scratch/basement_hero_h2_labs/textures/.
"""

from __future__ import annotations

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEX_SIZE = 2048

# ===========================================================================
# SHARED UV ATLAS RECTANGLES (Blender UV space: u in [0,1] L->R, v in [0,1] B->T)
# Imported directly by build_h2_neighbor_labs.py so geometry & textures stay 100% locked!
# ===========================================================================
UV_KEIKO = {
    # Mat 1: BenchSteelEpoxy (2K)
    "STEEL":          (0.00, 0.50, 0.50, 1.00),
    "EPOXY":          (0.50, 0.50, 1.00, 1.00),
    "BRUSH_SS":       (0.00, 0.00, 0.50, 0.50),
    "BRASS":          (0.50, 0.25, 0.75, 0.50),
    "DARK_ANOD":      (0.75, 0.25, 1.00, 0.50),
    "SILICONE":       (0.50, 0.00, 0.75, 0.25),
    "LOUVER":         (0.75, 0.00, 1.00, 0.25),
    # Mat 2: LabPropsLabels (2K)
    "TEA_LABEL":      (0.00, 0.50, 0.50, 1.00),
    "HOOD_PANEL":     (0.50, 0.75, 1.00, 1.00),
    "FRIDGE_UI":      (0.50, 0.50, 0.75, 0.75),
    "GAUGE":          (0.75, 0.50, 1.00, 0.75),
    "AGAR_MOSS":      (0.00, 0.00, 0.50, 0.50),
    "AMBER_TEA":      (0.50, 0.00, 0.75, 0.50),
    "PIPETTE_POLY":   (0.75, 0.00, 1.00, 0.50),
    # Mat 3: Glass (2K RGBA)
    "GLASS_CLEAR":    (0.00, 0.00, 0.50, 1.00),
    "GLASS_AMBER":    (0.50, 0.00, 1.00, 1.00),
    # Mat 4: CultureEmissive (2K)
    "EMIT_CULTURE":   (0.00, 0.00, 0.50, 1.00),
    "EMIT_HOOD_LED":  (0.50, 0.50, 1.00, 1.00),
    "EMIT_STATUS":    (0.50, 0.00, 1.00, 0.50),
}

UV_TESSA = {
    # Mat 1: BenchCleanSteel (2K)
    "LAB_WHITE":      (0.00, 0.50, 0.50, 1.00),
    "CHEM_TOP":       (0.50, 0.50, 1.00, 1.00),
    "GUNMETAL":       (0.00, 0.00, 0.50, 0.50),
    "STAINLESS":      (0.50, 0.25, 0.75, 0.50),
    "ARGON_TEAL":     (0.75, 0.25, 1.00, 0.50),
    "HDPE_WASTE":     (0.50, 0.00, 0.75, 0.25),
    "HAZARD_CAGE":    (0.75, 0.00, 1.00, 0.25),
    # Mat 2: InstrumentsLabels (2K)
    "ICP_FACE":       (0.00, 0.50, 1.00, 1.00),
    "BUF_PH4":        (0.00, 0.25, 0.33, 0.50),
    "BUF_PH7":        (0.33, 0.25, 0.66, 0.50),
    "BUF_PPM":        (0.66, 0.25, 1.00, 0.50),
    "CLIPBOARD":      (0.00, 0.00, 0.38, 0.25),
    "KEYBOARD":       (0.38, 0.00, 0.72, 0.25),
    "VIAL_CAPS":      (0.72, 0.00, 1.00, 0.25),
    # Mat 3: Glass (2K RGBA)
    "GLASS_VIAL":     (0.00, 0.00, 0.50, 1.00),
    "GLASS_UV_PORT":  (0.50, 0.00, 1.00, 1.00),
    # Mat 4: PlasmaEmissive (2K)
    "EMIT_SPEC_L":    (0.00, 0.50, 0.50, 1.00),
    "EMIT_SPEC_R":    (0.50, 0.50, 1.00, 1.00),
    "EMIT_PLASMA":    (0.00, 0.00, 1.00, 0.50),
}

UV_KWAME = {
    # Mat 1: BenchWorkshopMetal (2K)
    "ALU_EXTR":       (0.00, 0.50, 0.50, 1.00),
    "PHENOLIC":       (0.50, 0.50, 1.00, 1.00),
    "DRAWER_STEEL":   (0.00, 0.00, 0.50, 0.50),
    "SAW_OCHRE":      (0.50, 0.25, 0.75, 0.50),
    "BRASS_CAL":      (0.75, 0.25, 1.00, 0.50),
    "SAW_BLADE":      (0.50, 0.00, 0.75, 0.25),
    "RULER_STRIP":    (0.75, 0.00, 1.00, 0.25),
    # Mat 2: CoresPetroLabels (2K)
    "CORE_BASALT":    (0.00, 0.75, 0.50, 1.00),
    "CORE_SCORIA":    (0.00, 0.50, 0.50, 0.75),
    "CORE_EVAP":      (0.50, 0.75, 1.00, 1.00),
    "TAG_BASALT":     (0.50, 0.667, 1.00, 0.750),
    "TAG_SCORIA":     (0.50, 0.583, 1.00, 0.667),
    "TAG_EVAP":       (0.50, 0.500, 1.00, 0.583),
    "SAW_PANEL":      (0.00, 0.25, 0.50, 0.50),
    "SAMPLE_BAG":     (0.50, 0.25, 1.00, 0.50),
    "THIN_SECS":      (0.00, 0.00, 0.25, 0.25),
    "STAGE_DIAL":     (0.25, 0.00, 0.50, 0.25),
    "HAMMER_GRIP":    (0.50, 0.00, 0.75, 0.25),
    "BRUSH_WOOD":     (0.75, 0.00, 1.00, 0.25),
    # Mat 3: Glass (2K RGBA)
    "GLASS_SLIDE":    (0.00, 0.00, 0.50, 1.00),
    "GLASS_SPLASH":   (0.50, 0.00, 1.00, 1.00),
    # Mat 4: ScopeLightEmissive (2K)
    "EMIT_CONDENSER": (0.00, 0.00, 0.50, 1.00),
    "EMIT_TASK_LED":  (0.50, 0.50, 1.00, 1.00),
    "EMIT_SAW_LED":   (0.50, 0.00, 1.00, 0.50),
}


# ===========================================================================
# CORE PROCEDURAL PRIMITIVES & ATLAS CANVAS HELPER
# ===========================================================================
def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    fonts_dir = r"C:\Windows\Fonts"
    if mono:
        cands = ["consolab.ttf", "consola.ttf", "lucon.ttf"] if bold else ["consola.ttf", "lucon.ttf", "bahnschrift.ttf"]
    elif bold:
        cands = ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"]
    else:
        cands = ["bahnschrift.ttf", "segoeui.ttf", "arial.ttf"]
    for name in cands:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def uv_to_px(uv_rect: tuple[float, float, float, float], size: int = TEX_SIZE) -> tuple[int, int, int, int]:
    """Convert Blender UV (u0, v0, u1, v1) -> PIL pixel box (x0, y0, x1, y1) with y=0 at top."""
    u0, v0, u1, v1 = uv_rect
    x0 = int(round(u0 * size))
    x1 = int(round(u1 * size))
    y0 = int(round((1.0 - v1) * size))
    y1 = int(round((1.0 - v0) * size))
    return x0, y0, x1, y1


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
        acc += amp * tile_noise(h, w, min(h, fy), min(w, fx), seed + i * 73)
        norm += amp
        fy *= 2
        fx *= 2
        amp *= persistence
    return acc / max(norm, 1e-6)


def voronoi(h: int, w: int, cy: int, cx: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Returns (d1, edge=d2-d1, cell_val) in [0, 1]."""
    rng = np.random.default_rng(seed)
    py_g = rng.random((cy, cx), dtype=np.float32)
    px_g = rng.random((cy, cx), dtype=np.float32)
    cv_g = rng.random((cy, cx), dtype=np.float32)

    gy = np.linspace(0.0, cy, h, endpoint=False, dtype=np.float32)[:, None]
    gx = np.linspace(0.0, cx, w, endpoint=False, dtype=np.float32)[None, :]
    iy = np.floor(gy).astype(np.int32)
    ix = np.floor(gx).astype(np.int32)
    fy = gy - iy
    fx = gx - ix

    d1 = np.full((h, w), 1e9, dtype=np.float32)
    d2 = np.full((h, w), 1e9, dtype=np.float32)
    best = np.zeros((h, w), dtype=np.float32)
    for dy in (-1, 0, 1):
        ny = (iy + dy) % cy
        for dx in (-1, 0, 1):
            nx = (ix + dx) % cx
            py = dy + py_g[ny, nx] - fy
            px = dx + px_g[ny, nx] - fx
            dist = np.sqrt(px * px + py * py + 1e-8)
            m1 = dist < d1
            m2 = (~m1) & (dist < d2)
            d2 = np.where(m1, d1, np.where(m2, dist, d2))
            d1 = np.where(m1, dist, d1)
            best = np.where(m1, cv_g[ny, nx], best)
    return np.clip(d1, 0.0, 1.0), np.clip(d2 - d1, 0.0, 1.0), best


def height_to_normal_gl(hmap: np.ndarray, strength: float = 2.2) -> np.ndarray:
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


class Atlas2K:
    """Helper holding Albedo (RGB), AO, Roughness, Metallic, Height float32 arrays at 2048x2048."""
    def __init__(self, size: int = TEX_SIZE):
        self.size = size
        self.alb = np.full((size, size, 3), 0.5, dtype=np.float32)
        self.ao  = np.ones((size, size), dtype=np.float32)
        self.rgh = np.full((size, size), 0.5, dtype=np.float32)
        self.met = np.zeros((size, size), dtype=np.float32)
        self.hgt = np.full((size, size), 0.5, dtype=np.float32)

    def put_tile(self, uv_rect: tuple[float, float, float, float],
                 alb: np.ndarray, rgh: np.ndarray | float,
                 met: np.ndarray | float = 0.0,
                 hgt: np.ndarray | float = 0.5,
                 ao: np.ndarray | float = 1.0) -> None:
        x0, y0, x1, y1 = uv_to_px(uv_rect, self.size)
        tw, th = x1 - x0, y1 - y0
        def _fit(arr):
            if isinstance(arr, np.ndarray) and arr.shape[:2] != (th, tw):
                if arr.ndim == 2:
                    im_r = Image.fromarray(arr.astype(np.float32), mode="F").resize((tw, th), Image.Resampling.BILINEAR)
                    return np.asarray(im_r, dtype=np.float32)
                else:
                    im_r = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB").resize((tw, th), Image.Resampling.LANCZOS)
                    return np.asarray(im_r, dtype=np.float32) / 255.0
            return arr
        self.alb[y0:y1, x0:x1] = _fit(alb)
        self.rgh[y0:y1, x0:x1] = _fit(rgh)
        self.met[y0:y1, x0:x1] = _fit(met)
        self.hgt[y0:y1, x0:x1] = _fit(hgt)
        self.ao[y0:y1, x0:x1]  = _fit(ao)

    def put_pil_tile(self, uv_rect: tuple[float, float, float, float],
                     pil_img: Image.Image, rgh: np.ndarray | float = 0.42,
                     met: np.ndarray | float = 0.0,
                     hgt: np.ndarray | float = 0.5,
                     ao: np.ndarray | float = 1.0) -> None:
        x0, y0, x1, y1 = uv_to_px(uv_rect, self.size)
        tw, th = x1 - x0, y1 - y0
        if pil_img.size != (tw, th):
            pil_img = pil_img.resize((tw, th), Image.Resampling.LANCZOS)
        arr = np.asarray(pil_img.convert("RGB"), dtype=np.float32) / 255.0
        self.put_tile(uv_rect, arr, rgh=rgh, met=met, hgt=hgt, ao=ao)

    def save_pbr(self, prefix: str, tex_dir: str, nrm_strength: float = 2.0) -> tuple[str, str, str]:
        p_alb = os.path.join(tex_dir, f"{prefix}_alb.png")
        p_orm = os.path.join(tex_dir, f"{prefix}_orm.png")
        p_nrm = os.path.join(tex_dir, f"{prefix}_nrm.png")
        orm = np.stack((np.clip(self.ao, 0.0, 1.0),
                        np.clip(self.rgh, 0.04, 0.98),
                        np.clip(self.met, 0.0, 1.0)), axis=-1)
        nrm = height_to_normal_gl(self.hgt, strength=nrm_strength)
        save_rgb(self.alb, p_alb)
        save_rgb(orm, p_orm)
        save_rgb(nrm, p_nrm)
        return p_alb, p_orm, p_nrm


# ===========================================================================
# PROCEDURAL SURFACE GENERATORS
# ===========================================================================
def gen_powdercoat(h: int, w: int, rgb_base: tuple[float, float, float],
                   rgh_mid: float, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    peel = tile_noise(h, w, 140, 140, seed)
    mac  = fbm(h, w, 6, 6, 3, seed + 13)
    rgb = np.array(rgb_base, dtype=np.float32)[None, None, :] + (mac[:, :, None] - 0.5) * 0.035 + (peel[:, :, None] - 0.5) * 0.015
    hgt = np.clip(0.50 + (peel - 0.5) * 0.14 + (mac - 0.5) * 0.08, 0.0, 1.0)
    rgh = np.clip(rgh_mid + (mac - 0.5) * 0.07 + (peel - 0.5) * 0.04, 0.22, 0.78)
    return np.clip(rgb, 0.03, 0.97), hgt, rgh


def gen_epoxy_top(h: int, w: int, rgb_base: tuple[float, float, float],
                  seed: int, dusty: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mac  = fbm(h, w, 8, 8, 4, seed)
    fine = tile_noise(h, w, 256, 256, seed + 29)
    scratches = tile_noise(h, w, 22, 260, seed + 53)
    sc_mask = (scratches > 0.89).astype(np.float32) * (0.04 + 0.08 * dusty)
    rgb = (np.array(rgb_base, dtype=np.float32)[None, None, :]
           + (mac[:, :, None] - 0.5) * (0.04 + 0.04 * dusty)
           + (fine[:, :, None] - 0.5) * 0.02
           + sc_mask[:, :, None] * np.array([0.45, 0.36, 0.30], dtype=np.float32)[None, None, :])
    hgt = np.clip(0.52 + (fine - 0.5) * 0.12 - sc_mask * 1.4, 0.0, 1.0)
    rgh = np.clip(0.46 + (mac - 0.5) * 0.14 + sc_mask * 1.6, 0.30, 0.84)
    return np.clip(rgb, 0.04, 0.90), hgt, rgh


def gen_brushed_metal(h: int, w: int, rgb_base: tuple[float, float, float],
                      rgh_mid: float, seed: int, horiz: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    br = tile_noise(h, w, 260, 12, seed) if horiz else tile_noise(h, w, 12, 260, seed)
    mac = fbm(h, w, 8, 8, 3, seed + 17)
    rgb = np.array(rgb_base, dtype=np.float32)[None, None, :] + (br[:, :, None] - 0.5) * 0.065 + (mac[:, :, None] - 0.5) * 0.03
    hgt = np.clip(0.50 + (br - 0.5) * 0.22, 0.0, 1.0)
    rgh = np.clip(rgh_mid + (br - 0.5) * 0.09 + (mac - 0.5) * 0.05, 0.14, 0.56)
    return np.clip(rgb, 0.04, 0.98), hgt, rgh


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
                       font: ImageFont.FreeTypeFont, fill) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5, cy - th * 0.5 - bbox[1] * 0.5), text, font=font, fill=fill)


# ===========================================================================
# LAB 1: KEIKO SYNBIO BENCH TEXTURES (4 Mats)
# ===========================================================================
def synth_keiko_lab_textures(tex_dir: str) -> dict[str, str]:
    os.makedirs(tex_dir, exist_ok=True)
    paths: dict[str, str] = {}

    # --- MAT 1: BenchSteelEpoxy_2K ---
    a1 = Atlas2K()
    # STEEL (1024x1024): architectural sage-grey powdercoat lab steel (rich PBR tone, no whitewash!)
    rgb, hgt, rgh = gen_powdercoat(1024, 1024, (0.62, 0.67, 0.64), 0.42, seed=101)
    a1.put_tile(UV_KEIKO["STEEL"], rgb, rgh=rgh, met=0.16, hgt=hgt)

    # EPOXY (1024x1024): dark lab epoxy benchtop
    rgb, hgt, rgh = gen_epoxy_top(1024, 1024, (0.14, 0.16, 0.18), seed=107, dusty=0.05)
    a1.put_tile(UV_KEIKO["EPOXY"], rgb, rgh=rgh, met=0.04, hgt=hgt)

    # BRUSH_SS (1024x1024): brushed stainless steel
    rgb, hgt, rgh = gen_brushed_metal(1024, 1024, (0.76, 0.79, 0.80), 0.26, seed=113, horiz=True)
    a1.put_tile(UV_KEIKO["BRUSH_SS"], rgb, rgh=rgh, met=0.92, hgt=hgt)

    # BRASS (512x512): machined brass manifold & valves
    rgb, hgt, rgh = gen_brushed_metal(512, 512, (0.80, 0.64, 0.30), 0.25, seed=121, horiz=True)
    a1.put_tile(UV_KEIKO["BRASS"], rgb, rgh=rgh, met=0.94, hgt=hgt)

    # DARK_ANOD (512x512): dark anodized charcoal aluminum
    rgb, hgt, rgh = gen_brushed_metal(512, 512, (0.13, 0.15, 0.16), 0.36, seed=129, horiz=True)
    a1.put_tile(UV_KEIKO["DARK_ANOD"], rgb, rgh=rgh, met=0.72, hgt=hgt)

    # SILICONE (512x512): translucent-look pale laboratory peristaltic tubing
    rgb, hgt, rgh = gen_powdercoat(512, 512, (0.78, 0.85, 0.82), 0.32, seed=137)
    a1.put_tile(UV_KEIKO["SILICONE"], rgb, rgh=rgh, met=0.02, hgt=hgt)

    # LOUVER (512x512): louvered compressor grille
    im = Image.new("RGB", (512, 512), (44, 50, 48))
    dr = ImageDraw.Draw(im)
    h_arr = np.full((512, 512), 0.55, dtype=np.float32)
    ao_arr = np.ones((512, 512), dtype=np.float32)
    for y in range(24, 488, 28):
        dr.rectangle([28, y, 484, y + 14], fill=(18, 22, 21))
        dr.rectangle([28, y + 14, 484, y + 19], fill=(82, 90, 86))
        h_arr[y:y+14, 28:484] = 0.12
        ao_arr[y:y+14, 28:484] = 0.28
    a1.put_pil_tile(UV_KEIKO["LOUVER"], im, rgh=0.45, met=0.45, hgt=h_arr, ao=ao_arr)

    paths["keiko_bm_alb"], paths["keiko_bm_orm"], paths["keiko_bm_nrm"] = a1.save_pbr("keiko_benchmetal", tex_dir, nrm_strength=2.2)

    # --- MAT 2: LabPropsLabels_2K ---
    a2 = Atlas2K()

    # TEA_LABEL (1024x1024): Wraparound 5L carboy label "MINERAL TEA // N-P-K"
    im = Image.new("RGB", (1024, 1024), (242, 236, 221))
    dr = ImageDraw.Draw(im)
    # Top & bottom botanical emerald accent bands
    dr.rectangle([0, 0, 1024, 155], fill=(24, 88, 56))
    dr.rectangle([0, 155, 1024, 175], fill=(192, 138, 42))
    dr.rectangle([0, 875, 1024, 895], fill=(192, 138, 42))
    dr.rectangle([0, 895, 1024, 1024], fill=(24, 88, 56))
    # Border box
    dr.rectangle([38, 205, 986, 845], outline=(36, 62, 46), width=8)
    draw_centered_text(dr, 512, 78, "H2-B01  SYNBIO COMPOST LAB  ·  DR. K. TAKAHASHI", load_font(34, bold=True), (235, 245, 236))
    draw_centered_text(dr, 512, 330, "MINERAL TEA", load_font(124, bold=True), (22, 42, 30))
    dr.rectangle([90, 430, 934, 545], fill=(32, 98, 62))
    draw_centered_text(dr, 512, 488, "//  N - P - K  EXTRACT  //", load_font(74, bold=True), (248, 244, 226))
    draw_centered_text(dr, 512, 628, "N: 140 ppm   ·   P: 35 ppm   ·   K: 185 ppm", load_font(44, bold=True, mono=True), (64, 48, 26))
    draw_centered_text(dr, 512, 718, "5.0 L AERATED BRYUM HUMUS FILTRATE  ·  pH 6.4", load_font(34, bold=False), (44, 56, 48))
    draw_centered_text(dr, 512, 790, "FILTERED 0.45 um  ·  ROUTE TO AGRONOMY B-03", load_font(30, bold=True, mono=True), (146, 78, 22))
    draw_centered_text(dr, 512, 960, "BIO-ORGANIC NUTRIENT SOLUTION  ·  BATCH #H2-019", load_font(34, bold=True), (235, 245, 236))
    a2.put_pil_tile(UV_KEIKO["TEA_LABEL"], im, rgh=0.48, met=0.0, hgt=0.52)

    # HOOD_PANEL (1024x512): Laminar-Flow Sterile Culture Hood fascia
    im = Image.new("RGB", (1024, 512), (34, 42, 46))
    dr = ImageDraw.Draw(im)
    dr.rectangle([16, 16, 1008, 496], outline=(86, 118, 108), width=5)
    dr.rectangle([28, 28, 996, 118], fill=(22, 76, 56))
    draw_centered_text(dr, 512, 73, "LAMINAR FLOW ISO-5  //  SYNBIO HOOD B-01", load_font(44, bold=True), (232, 248, 238))
    # Digital airflow LED box
    dr.rounded_rectangle([54, 152, 420, 332], radius=16, fill=(10, 18, 16), outline=(72, 168, 118), width=4)
    draw_centered_text(dr, 237, 204, "HEPA VELOCITY", load_font(26, bold=True, mono=True), (110, 210, 160))
    draw_centered_text(dr, 237, 274, "0.45 m/s  OK", load_font(52, bold=True, mono=True), (78, 248, 164))
    # Differential pressure Magnehelic dial
    cx, cy, rad = 580, 260, 112
    dr.ellipse([cx-rad, cy-rad, cx+rad, cy+rad], fill=(238, 242, 238), outline=(140, 152, 150), width=10)
    for k in range(11):
        ang = math.radians(-210 + k * 24)
        dr.line([cx + math.cos(ang)*82, cy + math.sin(ang)*82, cx + math.cos(ang)*98, cy + math.sin(ang)*98], fill=(32, 38, 42), width=4)
    dr.line([cx, cy, cx + 52, cy - 64], fill=(204, 42, 34), width=6)
    dr.ellipse([cx-10, cy-10, cx+10, cy+10], fill=(32, 38, 42))
    draw_centered_text(dr, cx, cy+54, "Pa", load_font(28, bold=True), (36, 44, 48))
    # Illuminated rocker buttons
    btns = [("FAN", (42, 178, 108)), ("LED", (226, 198, 72)), ("UV-C", (98, 86, 196))]
    for bi, (lbl, col) in enumerate(btns):
        bx = 735 + bi * 86
        dr.rounded_rectangle([bx, 185, bx+68, 305], radius=10, fill=col, outline=(220, 230, 226), width=3)
        draw_centered_text(dr, bx+34, 245, lbl, load_font(22, bold=True), (16, 22, 20))
    draw_centered_text(dr, 512, 438, "STERILE WORKSPACE  ·  DO NOT BLOCK FRONT INTAKE GRILLE", load_font(26, bold=True, mono=True), (185, 202, 196))
    a2.put_pil_tile(UV_KEIKO["HOOD_PANEL"], im, rgh=0.34, met=0.18, hgt=0.52)

    # FRIDGE_UI (512x512): Sample fridge control & badge
    im = Image.new("RGB", (512, 512), (226, 232, 228))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([24, 24, 488, 220], radius=18, fill=(24, 30, 32), outline=(120, 134, 130), width=5)
    draw_centered_text(dr, 256, 76, "SAMPLE COLD STORE", load_font(30, bold=True), (156, 214, 182))
    draw_centered_text(dr, 256, 152, "+4.0 C  [LOCKED]", load_font(50, bold=True, mono=True), (82, 248, 160))
    dr.rounded_rectangle([32, 258, 480, 476], radius=14, fill=(244, 242, 232), outline=(44, 104, 68), width=6)
    draw_centered_text(dr, 256, 320, "BIO-CULTURE ARCHIVE", load_font(34, bold=True), (24, 72, 46))
    draw_centered_text(dr, 256, 384, "BRYUM SPORES  ·  AGAR", load_font(30, bold=True, mono=True), (46, 56, 50))
    draw_centered_text(dr, 256, 438, "H2-B01  //  NO FOOD", load_font(28, bold=True), (176, 54, 42))
    a2.put_pil_tile(UV_KEIKO["FRIDGE_UI"], im, rgh=0.36, met=0.05, hgt=0.50)

    # GAUGE (512x512): Circular pressure gauge dial with dark anodized surround (maps cleanly onto round cap!)
    im = Image.new("RGB", (512, 512), (42, 46, 44))
    dr = ImageDraw.Draw(im)
    dr.ellipse([12, 12, 500, 500], fill=(246, 244, 236), outline=(188, 146, 56), width=22)
    for k in range(13):
        ang = math.radians(-225 + k * 22.5)
        r0 = 152 if k % 2 == 0 else 172
        dr.line([256 + math.cos(ang)*r0, 256 + math.sin(ang)*r0, 256 + math.cos(ang)*206, 256 + math.sin(ang)*206], fill=(28, 32, 34), width=7 if k % 2 == 0 else 3)
    dr.line([256, 256, 358, 162], fill=(208, 38, 32), width=11)
    dr.ellipse([234, 234, 278, 278], fill=(38, 40, 44))
    draw_centered_text(dr, 256, 346, "CO2 / AIR", load_font(38, bold=True), (24, 72, 46))
    draw_centered_text(dr, 256, 398, "12 PSI", load_font(34, bold=True, mono=True), (56, 60, 64))
    a2.put_pil_tile(UV_KEIKO["GAUGE"], im, rgh=0.22, met=0.12, hgt=0.52)

    # AGAR_MOSS (1024x1024): Rich deep Bryum moss colonies on golden-amber nutrient agar
    n1 = fbm(1024, 1024, 10, 10, 5, seed=151)
    d1, ed, cv = voronoi(1024, 1024, 16, 16, seed=157)
    moss_mask = np.clip((0.56 - d1) * 2.8 + (n1 - 0.5) * 0.5, 0.0, 1.0)
    agar_col = np.array([0.58, 0.44, 0.16], dtype=np.float32)
    moss_col = np.array([0.09, 0.44, 0.16], dtype=np.float32) * (0.72 + 0.52 * cv[:, :, None])
    rgb = agar_col[None, None, :] * (1.0 - moss_mask[:, :, None]) + moss_col * moss_mask[:, :, None]
    rgb = np.clip(rgb * (0.86 + 0.26 * n1[:, :, None]), 0.03, 0.88)
    hgt = np.clip(0.42 + moss_mask * 0.44 + (n1 - 0.5) * 0.14, 0.0, 1.0)
    rgh = np.clip(0.24 + moss_mask * 0.56, 0.18, 0.88)
    a2.put_tile(UV_KEIKO["AGAR_MOSS"], rgb, rgh=rgh, met=0.0, hgt=hgt)

    # AMBER_TEA (512x1024): Deep rich amber-mahogany mineral compost tea liquid
    n_tea = fbm(1024, 512, 6, 4, 4, seed=163)
    yy = np.linspace(0.0, 1.0, 1024, dtype=np.float32)[:, None]
    c_top = np.array([0.38, 0.19, 0.04], dtype=np.float32)
    c_bot = np.array([0.14, 0.06, 0.015], dtype=np.float32)
    rgb = c_top[None, None, :] * (1.0 - yy[:, :, None]) + c_bot[None, None, :] * yy[:, :, None]
    rgb = np.clip(rgb * (0.85 + 0.30 * n_tea[:, :, None]), 0.02, 0.84)
    a2.put_tile(UV_KEIKO["AMBER_TEA"], rgb, rgh=0.14, met=0.0, hgt=0.50 + (n_tea - 0.5) * 0.08)

    # PIPETTE_POLY (512x1024): Clean lab polymer & unbleached filter paper
    rgb, hgt, rgh = gen_powdercoat(1024, 512, (0.80, 0.82, 0.79), 0.48, seed=171)
    rgb[700:810, :] = np.array([0.10, 0.56, 0.46], dtype=np.float32)
    rgb[810:920, :] = np.array([0.82, 0.48, 0.10], dtype=np.float32)
    rgb[920:1024, :] = np.array([0.20, 0.34, 0.66], dtype=np.float32)
    a2.put_tile(UV_KEIKO["PIPETTE_POLY"], rgb, rgh=rgh, met=0.02, hgt=hgt)

    paths["keiko_pr_alb"], paths["keiko_pr_orm"], paths["keiko_pr_nrm"] = a2.save_pbr("keiko_propslabels", tex_dir, nrm_strength=1.8)

    # --- MAT 3: Keiko_LabGlass (2K RGBA) ---
    gl = np.zeros((TEX_SIZE, TEX_SIZE, 4), dtype=np.float32)
    yy = np.linspace(0.0, 1.0, TEX_SIZE, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, TEX_SIZE // 2, dtype=np.float32)[None, :]
    # Left half: crystal clear borosilicate with subtle emerald-tinted specular rim & graduation ticks
    edge_l = np.exp(-np.minimum(xx, 1.0 - xx) * 20.0) * 0.24
    gl[:, :1024, 0] = 0.62 + 0.18 * edge_l
    gl[:, :1024, 1] = 0.76 + 0.14 * edge_l
    gl[:, :1024, 2] = 0.74 + 0.14 * edge_l
    gl[:, :1024, 3] = np.clip(0.13 + edge_l + 0.03 * np.sin(yy * math.pi), 0.10, 0.46)
    for gy in range(280, 1780, 160):
        gl[gy:gy+4, 420:600, :3] = 0.90
        gl[gy:gy+4, 420:600, 3]  = 0.52
    # Right half: rich warm amber borosilicate 5L carboy glass
    gl[:, 1024:, 0] = 0.58 + 0.14 * edge_l
    gl[:, 1024:, 1] = 0.30 + 0.08 * edge_l
    gl[:, 1024:, 2] = 0.07 + 0.04 * edge_l
    gl[:, 1024:, 3] = np.clip(0.32 + edge_l * 1.1, 0.24, 0.64)
    for gy in range(360, 1720, 240):
        gl[gy:gy+5, 1420:1620, :3] = 0.94
        gl[gy:gy+5, 1420:1620, 3]  = 0.66
    paths["keiko_glass_rgba"] = save_rgba(gl, os.path.join(tex_dir, "keiko_glass_rgba.png"))

    # --- MAT 4: CultureEmissive (2K RGB) ---
    em = np.zeros((TEX_SIZE, TEX_SIZE, 3), dtype=np.float32)
    # Left half: DEEP, RICH, GLOWING EMERALD-GREEN microalgae / Bryum nutrient medium with subtle bubbles!
    nb = fbm(TEX_SIZE, 1024, 18, 10, 5, seed=181)
    bub = tile_noise(TEX_SIZE, 1024, 110, 56, seed=189)
    bub_spark = np.clip((bub - 0.80) * 5.0, 0.0, 1.0)
    y_grad = np.linspace(0.0, 1.0, TEX_SIZE, dtype=np.float32)[:, None]
    core = 0.55 + 0.45 * np.sin(y_grad * math.pi)
    em[:, :1024, 0] = np.clip(0.015 * core + 0.12 * bub_spark + 0.02 * nb, 0.0, 0.45)
    em[:, :1024, 1] = np.clip(0.58 * core + 0.28 * bub_spark + 0.14 * nb, 0.0, 0.94)
    em[:, :1024, 2] = np.clip(0.14 * core + 0.16 * bub_spark + 0.04 * nb, 0.0, 0.52)
    # Top-right: Soft neutral-cool sterile hood LED diffuser (not nuclear white!)
    em[:1024, 1024:, 0] = 0.72
    em[:1024, 1024:, 1] = 0.82
    em[:1024, 1024:, 2] = 0.80
    # Bottom-right: Emerald status LED indicator
    em[1024:, 1024:, 0] = 0.08
    em[1024:, 1024:, 1] = 0.88
    em[1024:, 1024:, 2] = 0.34
    paths["keiko_emit_rgb"] = save_rgb(em, os.path.join(tex_dir, "keiko_emissive_2k.png"))
    return paths


# ===========================================================================
# LAB 2: TESSA ICP-OES 7-ION ASSAY BENCH TEXTURES (4 Mats)
# ===========================================================================
def synth_tessa_lab_textures(tex_dir: str) -> dict[str, str]:
    os.makedirs(tex_dir, exist_ok=True)
    paths: dict[str, str] = {}

    # --- MAT 1: BenchCleanSteel_2K ---
    a1 = Atlas2K()
    rgb, hgt, rgh = gen_powdercoat(1024, 1024, (0.66, 0.70, 0.75), 0.38, seed=201)
    a1.put_tile(UV_TESSA["LAB_WHITE"], rgb, rgh=rgh, met=0.16, hgt=hgt)

    rgb, hgt, rgh = gen_epoxy_top(1024, 1024, (0.13, 0.15, 0.18), seed=209, dusty=0.02)
    a1.put_tile(UV_TESSA["CHEM_TOP"], rgb, rgh=rgh, met=0.05, hgt=hgt)

    rgb, hgt, rgh = gen_brushed_metal(1024, 1024, (0.17, 0.20, 0.24), 0.34, seed=217, horiz=True)
    a1.put_tile(UV_TESSA["GUNMETAL"], rgb, rgh=rgh, met=0.78, hgt=hgt)

    rgb, hgt, rgh = gen_brushed_metal(512, 512, (0.76, 0.80, 0.84), 0.24, seed=223, horiz=True)
    a1.put_tile(UV_TESSA["STAINLESS"], rgb, rgh=rgh, met=0.95, hgt=hgt)

    # ARGON_TEAL (512x512): Top half = clean teal cylinder enamel (+ brass shoulder band);
    # Bottom half = crisp left-to-right stencil decal mapped via add_cyl_label_arc (NEVER mirrored!)
    im = Image.new("RGB", (512, 512), (24, 82, 94))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 512, 68], fill=(188, 152, 54))   # brass shoulder tint on top edge
    # Bottom half (y 256..512 -> UV v 0.25..0.375): crisp Argon stencil band for add_cyl_label_arc!
    dr.rectangle([0, 256, 512, 512], fill=(20, 74, 86))
    dr.rectangle([16, 274, 496, 354], fill=(234, 240, 244))
    draw_centered_text(dr, 256, 314, "ARGON 5.0  //  UHP", load_font(46, bold=True), (16, 48, 58))
    draw_centered_text(dr, 256, 398, "ICP-OES PLASMA GAS", load_font(34, bold=True), (222, 238, 244))
    draw_centered_text(dr, 256, 456, "200 BAR  ·  H2-B02", load_font(32, bold=True, mono=True), (168, 212, 224))
    a1.put_pil_tile(UV_TESSA["ARGON_TEAL"], im, rgh=0.34, met=0.42, hgt=0.52)

    # HDPE_WASTE (512x512): Milky HDPE carboy with red chemical waste warning stripe
    im = Image.new("RGB", (512, 512), (196, 198, 194))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 512, 86], fill=(176, 34, 30))
    dr.rectangle([28, 150, 484, 348], fill=(228, 224, 212), outline=(176, 36, 32), width=8)
    draw_centered_text(dr, 256, 214, "ACID WASTE", load_font(54, bold=True), (168, 28, 24))
    draw_centered_text(dr, 256, 286, "2% HNO3 · ICP DRAIN", load_font(30, bold=True, mono=True), (36, 40, 44))
    a1.put_pil_tile(UV_TESSA["HDPE_WASTE"], im, rgh=0.48, met=0.0, hgt=0.50)

    # HAZARD_CAGE (512x512): Yellow/black safety restraint strap & perforated steel
    im = Image.new("RGB", (512, 512), (48, 54, 60))
    dr = ImageDraw.Draw(im)
    for k in range(-512, 1024, 64):
        dr.polygon([(k, 0), (k+32, 0), (k-128, 256), (k-160, 256)], fill=(224, 178, 32))
    dr.rectangle([0, 256, 512, 512], fill=(64, 72, 80))
    for yy in range(282, 494, 36):
        for xx in range(26, 490, 36):
            dr.ellipse([xx-9, yy-9, xx+9, yy+9], fill=(22, 26, 30))
    a1.put_pil_tile(UV_TESSA["HAZARD_CAGE"], im, rgh=0.44, met=0.55, hgt=0.50)

    paths["tessa_bm_alb"], paths["tessa_bm_orm"], paths["tessa_bm_nrm"] = a1.save_pbr("tessa_benchmetal", tex_dir, nrm_strength=2.2)

    # --- MAT 2: InstrumentsLabels_2K ---
    a2 = Atlas2K()

    # ICP_FACE (2048x1024): Hero Spectrometer Faceplate "GEOCH-ICP-02 // 7-ION ASSAY"
    im = Image.new("RGB", (2048, 1024), (224, 230, 236))
    dr = ImageDraw.Draw(im)
    # Upper brushed header band
    dr.rectangle([0, 0, 2048, 240], fill=(24, 34, 46))
    dr.rectangle([0, 240, 2048, 262], fill=(28, 168, 198))
    draw_centered_text(dr, 1024, 96, "GEOCH-ICP-02  //  7-ION ASSAY", load_font(96, bold=True), (242, 248, 252))
    draw_centered_text(dr, 1024, 190, "OPTICAL EMISSION SPECTROMETER  ·  H2-B02 ARCADIA GEOCHEM LAB", load_font(38, bold=True, mono=True), (112, 220, 242))

    # Left panel: Peristaltic pump & RF status readout
    dr.rounded_rectangle([54, 310, 620, 940], radius=24, fill=(32, 40, 50), outline=(92, 112, 130), width=6)
    draw_centered_text(dr, 337, 372, "RF PLASMA GENERATOR", load_font(34, bold=True), (170, 206, 224))
    dr.rounded_rectangle([92, 424, 582, 560], radius=14, fill=(10, 18, 26), outline=(44, 186, 214), width=4)
    draw_centered_text(dr, 337, 470, "RF PWR: 1350 W   [LOCK]", load_font(34, bold=True, mono=True), (88, 242, 255))
    draw_centered_text(dr, 337, 524, "Ar: 15.0 L/m  NEB: 0.70", load_font(30, bold=True, mono=True), (120, 234, 186))
    # Ion channel status pills
    ions = ["N", "P", "K", "Ca", "Mg", "S", "Fe"]
    for idx, ion in enumerate(ions):
        ix = 92 + idx * 71
        dr.rounded_rectangle([ix, 610, ix+60, 690], radius=10, fill=(24, 106, 126), outline=(124, 228, 246), width=3)
        draw_centered_text(dr, ix+30, 650, ion, load_font(30, bold=True), (245, 252, 255))
    # Caution hot torch warning strip
    dr.rounded_rectangle([92, 742, 582, 886], radius=12, fill=(224, 174, 34), outline=(30, 30, 30), width=5)
    draw_centered_text(dr, 337, 790, "CAUTION: 10,000 K ARGON PLASMA", load_font(28, bold=True), (20, 22, 24))
    draw_centered_text(dr, 337, 842, "UV SHIELDED QUARTZ VIEWPORT", load_font(26, bold=True, mono=True), (28, 30, 34))

    # Center: Torch observation recess frame graphic
    dr.rounded_rectangle([670, 310, 1378, 940], radius=24, fill=(20, 26, 34), outline=(74, 92, 108), width=8)
    draw_centered_text(dr, 1024, 366, "AXIAL PLASMA TORCH BAY", load_font(34, bold=True), (192, 214, 228))
    dr.rounded_rectangle([726, 420, 1322, 840], radius=18, fill=(8, 14, 22), outline=(44, 172, 206), width=6)
    draw_centered_text(dr, 1024, 892, "COIL: 27.12 MHz  ·  EXHAUST ACTIVE", load_font(28, bold=True, mono=True), (130, 212, 228))

    # Right panel: Membrane keypad & purge controls
    dr.rounded_rectangle([1428, 310, 1994, 940], radius=24, fill=(32, 40, 50), outline=(92, 112, 130), width=6)
    draw_centered_text(dr, 1711, 372, "OPTICS & AUTOSAMPLER", load_font(34, bold=True), (170, 206, 224))
    btns = [("IGNITE", (36, 172, 114)), ("PURGE Ar", (46, 138, 196)), ("CAL STD", (196, 142, 34)), ("STOP", (198, 46, 42))]
    for bi, (lbl, col) in enumerate(btns):
        bx = 1474 + (bi % 2) * 246
        by = 442 + (bi // 2) * 142
        dr.rounded_rectangle([bx, by, bx+224, by+112], radius=14, fill=col, outline=(228, 236, 242), width=4)
        draw_centered_text(dr, bx+112, by+56, lbl, load_font(34, bold=True), (250, 252, 255))
    draw_centered_text(dr, 1711, 782, "ECHELLE GRATING: 165-800 nm", load_font(26, bold=True, mono=True), (160, 202, 218))
    draw_centered_text(dr, 1711, 840, "DETECTOR TEMP: -40.0 C", load_font(26, bold=True, mono=True), (104, 232, 178))
    draw_centered_text(dr, 1711, 896, "DR. T. LINDHOLM  //  CAL OK", load_font(26, bold=True), (218, 226, 232))
    a2.put_pil_tile(UV_TESSA["ICP_FACE"], im, rgh=0.34, met=0.14, hgt=0.52)

    # 3 Calibration Buffer Standard Labels: pH 4.01, pH 7.00, 1000 ppm Ca/Mg/K
    def make_std_label(title: str, sub1: str, sub2: str, accent_rgb: tuple[int, int, int]) -> Image.Image:
        limg = Image.new("RGB", (680, 512), (246, 246, 242))
        ld = ImageDraw.Draw(limg)
        ld.rectangle([0, 0, 680, 118], fill=accent_rgb)
        ld.rectangle([0, 444, 680, 512], fill=accent_rgb)
        ld.rectangle([18, 134, 662, 428], outline=accent_rgb, width=6)
        draw_centered_text(ld, 340, 59, "NIST CALIBRATION STANDARD", load_font(34, bold=True), (252, 252, 252))
        draw_centered_text(ld, 340, 224, title, load_font(84 if len(title) < 10 else 56, bold=True), (20, 26, 32))
        draw_centered_text(ld, 340, 324, sub1, load_font(32, bold=True, mono=True), accent_rgb)
        draw_centered_text(ld, 340, 382, sub2, load_font(28, bold=False), (62, 68, 74))
        draw_centered_text(ld, 340, 478, "H2-B02 GEOCHEM  ·  250 mL", load_font(28, bold=True), (252, 252, 252))
        return limg

    a2.put_pil_tile(UV_TESSA["BUF_PH4"], make_std_label("pH 4.01", "PHTHALATE BUFFER ±0.01", "25°C  ·  LOT #B02-401", (188, 38, 42)), rgh=0.45)
    a2.put_pil_tile(UV_TESSA["BUF_PH7"], make_std_label("pH 7.00", "PHOSPHATE BUFFER ±0.01", "25°C  ·  LOT #B02-700", (32, 136, 76)), rgh=0.45)
    a2.put_pil_tile(UV_TESSA["BUF_PPM"], make_std_label("1000 ppm Ca/Mg/K", "ICP-OES MULTI-ELEMENT STD", "IN 2% HNO3 · TRACE GRADE", (32, 96, 178)), rgh=0.45)

    # CLIPBOARD (778x512): Matte cream assay clipboard logsheet (zero white glare!)
    im = Image.new("RGB", (778, 512), (208, 204, 194))
    dr = ImageDraw.Draw(im)
    dr.rectangle([18, 18, 760, 494], outline=(42, 56, 72), width=4)
    dr.rectangle([18, 18, 760, 88], fill=(28, 52, 78))
    draw_centered_text(dr, 389, 53, "H2-B02  7-ION ASSAY LOGSHEET", load_font(34, bold=True), (232, 238, 246))
    rows = [
        "SAMPLE     N    P    K   Ca   Mg    S   Fe",
        "B03-TRAY1 142   38  190  118   46   52   4.2",
        "B03-TRAY2 128   34  176  124   48   49   3.9",
        "TEA-B01   140   35  185   96   42   44   5.1",
        "ARC-C04    12   18   64  310  184  240  42.6",
        "CAL STD   100  100  100  100  100  100  10.0",
    ]
    f_mono = load_font(25, bold=True, mono=True)
    for ri, row in enumerate(rows):
        ry = 114 + ri * 58
        if ri == 0:
            dr.rectangle([28, ry-6, 750, ry+42], fill=(176, 188, 202))
        else:
            dr.line([28, ry+42, 750, ry+42], fill=(158, 164, 174), width=2)
        dr.text((38, ry+4), row, font=f_mono, fill=(18, 26, 38))
    a2.put_pil_tile(UV_TESSA["CLIPBOARD"], im, rgh=0.84, met=0.0, hgt=0.50)

    # KEYBOARD (696x512): Compact dark mechanical lab keyboard
    im = Image.new("RGB", (696, 512), (28, 32, 38))
    dr = ImageDraw.Draw(im)
    h_arr = np.full((512, 696), 0.40, dtype=np.float32)
    for row in range(5):
        for col in range(14):
            kx = 24 + col * 46
            ky = 36 + row * 86
            kw = 38 if not (row == 4 and 4 <= col <= 8) else 38
            kcol = (44, 134, 168) if (row == 0 and col == 0) or (row == 3 and col == 13) else (54, 60, 68)
            dr.rounded_rectangle([kx, ky, kx+kw, ky+68], radius=6, fill=kcol, outline=(88, 96, 108), width=2)
            h_arr[ky:ky+68, kx:kx+kw] = 0.72
    a2.put_pil_tile(UV_TESSA["KEYBOARD"], im, rgh=0.42, met=0.12, hgt=h_arr)

    # VIAL_CAPS (574x512): Color-coded autosampler vial septa caps & pipette trim
    im = Image.new("RGB", (574, 512), (38, 128, 184))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 287, 256], fill=(32, 126, 182))    # cobalt septa cap
    dr.rectangle([287, 0, 574, 256], fill=(28, 156, 124))  # teal cap
    dr.rectangle([0, 256, 287, 512], fill=(196, 56, 48))   # red cap
    dr.rectangle([287, 256, 574, 512], fill=(214, 158, 36))# amber brass / gold cap
    a2.put_pil_tile(UV_TESSA["VIAL_CAPS"], im, rgh=0.36, met=0.06, hgt=0.50)

    paths["tessa_pr_alb"], paths["tessa_pr_orm"], paths["tessa_pr_nrm"] = a2.save_pbr("tessa_propslabels", tex_dir, nrm_strength=1.8)

    # --- MAT 3: Tessa_LabGlass (2K RGBA) ---
    gl = np.zeros((TEX_SIZE, TEX_SIZE, 4), dtype=np.float32)
    xx = np.linspace(0.0, 1.0, 1024, dtype=np.float32)[None, :]
    edge = np.exp(-np.minimum(xx, 1.0 - xx) * 16.0) * 0.28
    # Left half: Clear autosampler assay vial glass
    gl[:, :1024, 0] = 0.88 + 0.10 * edge
    gl[:, :1024, 1] = 0.94 + 0.06 * edge
    gl[:, :1024, 2] = 0.98
    gl[:, :1024, 3] = np.clip(0.24 + edge, 0.18, 0.62)
    # Right half: UV-shielded cobalt-tinted quartz observation viewport (crisp clarity so 3D plasma torch & RF coil shine!)
    gl[:, 1024:, 0] = 0.16 + 0.18 * edge
    gl[:, 1024:, 1] = 0.44 + 0.24 * edge
    gl[:, 1024:, 2] = 0.72 + 0.16 * edge
    gl[:, 1024:, 3] = np.clip(0.18 + edge * 0.8, 0.14, 0.48)
    paths["tessa_glass_rgba"] = save_rgba(gl, os.path.join(tex_dir, "tessa_glass_rgba.png"))

    # --- MAT 4: PlasmaEmissive (2K RGB) — Dual Spectra Monitors + Cyan-White Argon Plasma ---
    em_img = Image.new("RGB", (TEX_SIZE, TEX_SIZE), (6, 12, 22))
    dr = ImageDraw.Draw(em_img)

    # Top-Left (PIL x: 0..1024, y: 0..1024 -> UV (0..0.5, 0.5..1.0)): LIVE EMISSION SPECTRUM PLOT
    dr.rectangle([0, 0, 1024, 1024], fill=(7, 13, 24))
    dr.rectangle([20, 20, 1004, 118], fill=(14, 34, 58), outline=(44, 186, 222), width=3)
    draw_centered_text(dr, 512, 69, "GEOCH-ICP-02 // LIVE 7-ION EMISSION SPECTRUM", load_font(34, bold=True), (156, 240, 255))
    # Plot axes & grid
    px0, py0, px1, py1 = 96, 170, 972, 845
    dr.rectangle([px0, py0, px1, py1], fill=(5, 10, 19), outline=(66, 112, 148), width=3)
    for gx in range(px0 + 80, px1, 110):
        dr.line([gx, py0, gx, py1], fill=(18, 36, 56), width=2)
    for gy in range(py0 + 95, py1, 110):
        dr.line([px0, gy, px1, gy], fill=(18, 36, 56), width=2)
    # 7 crisp multi-peak spectral emission lines: N / P / K / Ca / Mg / S / Fe
    peaks = [
        ("N",  174, 0.10, 0.68, (96, 188, 255)),
        ("P",  213, 0.21, 0.56, (255, 198, 72)),
        ("Fe", 259, 0.34, 0.78, (255, 104, 86)),
        ("Mg", 280, 0.46, 0.72, (112, 246, 168)),
        ("Ca", 393, 0.62, 0.90, (86, 236, 255)),
        ("S",  545, 0.76, 0.62, (238, 232, 92)),
        ("K",  766, 0.90, 0.85, (216, 128, 255)),
    ]
    # Continuous baseline spectrum curve with sharp Lorentzian peaks
    pts = []
    for sx in range(px0 + 4, px1 - 4, 3):
        t = (sx - px0) / (px1 - px0)
        val = 0.04 + 0.015 * math.sin(t * 48.0) + 0.01 * math.cos(t * 113.0)
        for _, _, pt, ph, _ in peaks:
            d = (t - pt) / 0.012
            val += ph / (1.0 + d * d)
        sy = py1 - min(0.95, val) * (py1 - py0 - 30)
        pts.append((sx, sy))
    dr.line(pts, fill=(84, 230, 255), width=5)
    # Vertical colored peak markers & big readable ion badges
    f_ion = load_font(36, bold=True)
    f_nm  = load_font(22, bold=True, mono=True)
    for name, nm, pt, ph, col in peaks:
        cx = int(px0 + pt * (px1 - px0))
        top_y = int(py1 - (0.04 + ph) * (py1 - py0 - 30))
        dr.line([cx, top_y, cx, py1], fill=col, width=4)
        dr.ellipse([cx-7, top_y-7, cx+7, top_y+7], fill=(255, 255, 255), outline=col, width=3)
        draw_centered_text(dr, cx, top_y - 34, name, f_ion, col)
        draw_centered_text(dr, cx, py1 + 30, f"{nm}", f_nm, (166, 198, 220))
    draw_centered_text(dr, 534, 940, "WAVELENGTH (nm)   ·   N / P / K / Ca / Mg / S / Fe", load_font(32, bold=True), (192, 228, 246))

    # Top-Right (PIL x: 1024..2048, y: 0..1024 -> UV (0.5..1.0, 0.5..1.0)): QUANTITATIVE ASSAY TABLE
    dr.rectangle([1024, 0, 2048, 1024], fill=(8, 14, 25))
    dr.rectangle([1044, 20, 2028, 118], fill=(16, 42, 62), outline=(74, 224, 182), width=3)
    draw_centered_text(dr, 1536, 69, "7-ION ASSAY SUMMARY  ·  SAMPLE H2-B02-04", load_font(34, bold=True), (154, 250, 212))
    bar_data = [
        ("N   (174 nm)", "142.4 ppm", 0.72, (96, 188, 255)),
        ("P   (213 nm)", " 38.1 ppm", 0.42, (255, 198, 72)),
        ("K   (766 nm)", "189.6 ppm", 0.86, (216, 128, 255)),
        ("Ca  (393 nm)", "118.2 ppm", 0.64, (86, 236, 255)),
        ("Mg  (280 nm)", " 46.8 ppm", 0.52, (112, 246, 168)),
        ("S   (545 nm)", " 51.9 ppm", 0.55, (238, 232, 92)),
        ("Fe  (259 nm)", "  4.2 ppm", 0.34, (255, 104, 86)),
    ]
    f_row = load_font(30, bold=True, mono=True)
    for bi, (lbl, val_s, frac, col) in enumerate(bar_data):
        by = 152 + bi * 92
        dr.text((1068, by + 10), lbl, font=f_row, fill=(216, 234, 248))
        dr.rounded_rectangle([1366, by + 8, 1770, by + 54], radius=8, fill=(16, 28, 44), outline=(44, 70, 96), width=2)
        bw = int(396 * frac)
        dr.rounded_rectangle([1370, by + 12, 1370 + bw, by + 50], radius=6, fill=col)
        dr.text((1792, by + 10), val_s, font=f_row, fill=col)
    # Bottom status banner on right monitor
    dr.rounded_rectangle([1064, 818, 2008, 976], radius=14, fill=(12, 34, 42), outline=(66, 216, 174), width=3)
    draw_centered_text(dr, 1536, 868, "CAL CURVE R^2 = 0.9998   ·   RSD < 0.8%", load_font(32, bold=True, mono=True), (118, 248, 198))
    draw_centered_text(dr, 1536, 928, "PLASMA TORCH: 9,800 K   ·   AUTOSAMPLER VIAL #01/24", load_font(28, bold=True, mono=True), (132, 224, 248))

    # Bottom half (PIL y: 1024..2048 -> UV v: 0.0..0.5): Subtle Cyan-White Argon Plasma Torch Core!
    em_arr = np.asarray(em_img, dtype=np.float32) / 255.0
    yy = np.linspace(-1.0, 1.0, 1024, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, TEX_SIZE, dtype=np.float32)[None, :]
    r_core = np.sqrt((xx * 0.85) ** 2 + (yy * 1.15) ** 2)
    glow = np.exp(-r_core * 2.2)
    hot  = np.exp(-r_core * 5.2)
    em_arr[1024:, :, 0] = np.clip(0.18 * glow + 0.82 * hot, 0.0, 1.0)
    em_arr[1024:, :, 1] = np.clip(0.76 * glow + 0.24 * hot, 0.0, 1.0)
    em_arr[1024:, :, 2] = np.clip(0.96 * glow + 0.04 * hot + 0.14, 0.0, 1.0)
    paths["tessa_emit_rgb"] = save_rgb(em_arr, os.path.join(tex_dir, "tessa_emissive_2k.png"))
    return paths


# ===========================================================================
# LAB 3: KWAME PETROLOGY & CORE-LOGGING BENCH TEXTURES (4 Mats)
# ===========================================================================
def synth_kwame_lab_textures(tex_dir: str) -> dict[str, str]:
    os.makedirs(tex_dir, exist_ok=True)
    paths: dict[str, str] = {}

    # --- MAT 1: BenchWorkshopMetal_2K ---
    a1 = Atlas2K()
    # ALU_EXTR (1024x1024): Rugged brushed extruded aluminum
    rgb, hgt, rgh = gen_brushed_metal(1024, 1024, (0.72, 0.74, 0.76), 0.30, seed=301, horiz=True)
    a1.put_tile(UV_KWAME["ALU_EXTR"], rgb, rgh=rgh, met=0.88, hgt=hgt)

    # PHENOLIC (1024x1024): Heavy dark workshop phenolic worktop with faint Mars regolith dust
    rgb, hgt, rgh = gen_epoxy_top(1024, 1024, (0.14, 0.13, 0.125), seed=307, dusty=0.35)
    a1.put_tile(UV_KWAME["PHENOLIC"], rgb, rgh=rgh, met=0.04, hgt=hgt)

    # DRAWER_STEEL (1024x1024): Rugged dark slate-charcoal workshop drawer steel
    rgb, hgt, rgh = gen_powdercoat(1024, 1024, (0.20, 0.22, 0.24), 0.44, seed=313)
    a1.put_tile(UV_KWAME["DRAWER_STEEL"], rgb, rgh=rgh, met=0.32, hgt=hgt)

    # SAW_OCHRE (512x512): Industrial workshop safety-ochre steel
    rgb, hgt, rgh = gen_powdercoat(512, 512, (0.78, 0.52, 0.14), 0.40, seed=319)
    a1.put_tile(UV_KWAME["SAW_OCHRE"], rgb, rgh=rgh, met=0.22, hgt=hgt)

    # BRASS_CAL (512x512): Satin brass calipers with graduated millimeter lines
    rgb, hgt, rgh = gen_brushed_metal(512, 512, (0.80, 0.65, 0.30), 0.26, seed=325, horiz=True)
    for x in range(16, 496, 16):
        tl = 70 if x % 80 == 0 else 42
        rgb[:tl, x:x+3] *= 0.28
        hgt[:tl, x:x+3] = 0.22
    a1.put_tile(UV_KWAME["BRASS_CAL"], rgb, rgh=rgh, met=0.92, hgt=hgt)

    # SAW_BLADE (512x512): Concentric dark steel body + bright sintered-diamond notched rim + brass arbor
    yy, xx = np.mgrid[-1.0:1.0:512j, -1.0:1.0:512j]
    rr = np.sqrt(xx*xx + yy*yy)
    ang = np.arctan2(yy, xx)
    rings = 0.5 + 0.5 * np.sin(rr * 90.0)
    rim = (rr > 0.78).astype(np.float32)
    notches = ((np.sin(ang * 24.0) > 0.70) & (rr > 0.76)).astype(np.float32)
    base = 0.36 + 0.08 * rings + 0.44 * rim - 0.52 * notches
    rgb = np.stack((base, base * 0.99, base * 0.96), axis=-1)
    rgb[rr < 0.20] = np.array([0.82, 0.64, 0.26], dtype=np.float32)
    hgt = np.clip(0.52 + 0.10 * rings + 0.14 * rim - 0.30 * notches, 0.0, 1.0)
    a1.put_tile(UV_KWAME["SAW_BLADE"], np.clip(rgb, 0.05, 0.96), rgh=0.22, met=0.95, hgt=hgt)

    # RULER_STRIP (512x512): Core-cradle graduated brushed aluminum centimeter scale
    im = Image.new("RGB", (512, 512), (192, 198, 204))
    dr = ImageDraw.Draw(im)
    for idx in range(51):
        x = int(12 + idx * (488 / 50.0))
        th = 160 if idx % 10 == 0 else (105 if idx % 5 == 0 else 65)
        dr.line([x, 0, x, th], fill=(24, 28, 32), width=4 if idx % 5 == 0 else 2)
        if idx % 10 == 0:
            draw_centered_text(dr, x, 215, f"{idx}", load_font(34, bold=True, mono=True), (24, 28, 32))
    draw_centered_text(dr, 256, 360, "ARCADIA CORE LOG SCALE (cm)", load_font(28, bold=True), (36, 44, 52))
    a1.put_pil_tile(UV_KWAME["RULER_STRIP"], im, rgh=0.32, met=0.80, hgt=0.52)

    paths["kwame_bm_alb"], paths["kwame_bm_orm"], paths["kwame_bm_nrm"] = a1.save_pbr("kwame_benchmetal", tex_dir, nrm_strength=2.2)

    # --- MAT 2: CoresPetroLabels_2K ---
    a2 = Atlas2K()

    # CORE_BASALT (1024x512): Dark vesicular Arcadia plagioclase basalt with pale lath phenocrysts!
    n_b = fbm(512, 1024, 12, 24, 5, seed=341)
    d1, ed, cv = voronoi(512, 1024, 18, 36, seed=349)
    ves = (d1 < 0.16).astype(np.float32) * (cv > 0.55).astype(np.float32)
    laths = ((tile_noise(512, 1024, 96, 220, seed=355) > 0.84)).astype(np.float32)
    band = 0.5 + 0.5 * np.sin(np.linspace(0, 14, 1024, dtype=np.float32)[None, :] + n_b * 3.5)
    rgb = (np.array([0.15, 0.155, 0.17], dtype=np.float32)[None, None, :] * (0.72 + 0.55 * n_b[:, :, None])
           + band[:, :, None] * np.array([0.05, 0.045, 0.04], dtype=np.float32)[None, None, :]
           + laths[:, :, None] * np.array([0.36, 0.35, 0.32], dtype=np.float32)[None, None, :]
           - ves[:, :, None] * 0.12)
    hgt = np.clip(0.55 + (n_b - 0.5) * 0.25 + laths * 0.08 - ves * 0.45, 0.0, 1.0)
    rgh = np.clip(0.68 + (n_b - 0.5) * 0.16 + ves * 0.22 - laths * 0.15, 0.38, 0.95)
    a2.put_tile(UV_KWAME["CORE_BASALT"], np.clip(rgb, 0.03, 0.88), rgh=rgh, met=0.05, hgt=hgt, ao=1.0 - 0.55 * ves)

    # CORE_SCORIA (1024x512): Rusty hematite Mars volcanic scoria breccia with porous vesicles!
    n_s = fbm(512, 1024, 10, 20, 5, seed=361)
    d1s, _, cvs = voronoi(512, 1024, 24, 48, seed=367)
    pores = (d1s < 0.24).astype(np.float32) * (cvs > 0.38).astype(np.float32)
    c1 = np.array([0.46, 0.19, 0.11], dtype=np.float32)
    c2 = np.array([0.24, 0.11, 0.08], dtype=np.float32)
    rgb = c2[None, None, :] * (1.0 - n_s[:, :, None]) + c1[None, None, :] * n_s[:, :, None]
    rgb = rgb * (1.0 - 0.62 * pores[:, :, None]) + np.array([0.12, 0.06, 0.04])[None, None, :] * (cvs < 0.14)[:, :, None]
    hgt = np.clip(0.58 + (n_s - 0.5) * 0.24 - pores * 0.52, 0.0, 1.0)
    rgh = np.clip(0.76 + pores * 0.18, 0.55, 0.96)
    a2.put_tile(UV_KWAME["CORE_SCORIA"], np.clip(rgb, 0.03, 0.85), rgh=rgh, met=0.02, hgt=hgt, ao=1.0 - 0.60 * pores)

    # CORE_EVAP (1024x512): Pale layered sulfate/gypsum evaporite with realistic mineral banding!
    n_e = fbm(512, 1024, 8, 14, 5, seed=373)
    x_pos = np.linspace(0.0, 1.0, 1024, dtype=np.float32)[None, :]
    strata = np.sin((x_pos * 22.0 + n_e * 2.1) * math.pi) * 0.5 + 0.5
    veins = (np.abs(np.sin((x_pos * 9.0 + n_e * 1.4) * math.pi)) > 0.95).astype(np.float32)
    c_pale = np.array([0.82, 0.76, 0.64], dtype=np.float32)
    c_ochr = np.array([0.66, 0.50, 0.34], dtype=np.float32)
    c_rose = np.array([0.74, 0.58, 0.48], dtype=np.float32)
    rgb = (c_ochr[None, None, :] * (1.0 - strata[:, :, None])
           + c_pale[None, None, :] * strata[:, :, None]
           + (c_rose - c_ochr)[None, None, :] * np.clip(n_e - 0.45, 0.0, 0.5)[:, :, None]
           + veins[:, :, None] * np.array([0.16, 0.16, 0.18], dtype=np.float32)[None, None, :])
    hgt = np.clip(0.50 + (strata - 0.5) * 0.22 + (n_e - 0.5) * 0.18 + veins * 0.10, 0.0, 1.0)
    rgh = np.clip(0.62 - veins * 0.26 + (1.0 - strata) * 0.16, 0.28, 0.90)
    a2.put_tile(UV_KWAME["CORE_EVAP"], np.clip(rgb, 0.06, 0.94), rgh=rgh, met=0.02, hgt=hgt)

    # 3 Crisp Depth-Marker Tags: ARCADIA-C04 · -2.4m, -1.8m, -0.9m
    def make_depth_tag(text: str, accent: tuple[int, int, int]) -> Image.Image:
        timg = Image.new("RGB", (1024, 170), (242, 238, 224))
        td = ImageDraw.Draw(timg)
        td.rectangle([0, 0, 56, 170], fill=accent)
        td.rectangle([968, 0, 1024, 170], fill=accent)
        td.rectangle([8, 8, 1016, 162], outline=(36, 38, 42), width=5)
        draw_centered_text(td, 512, 85, text, load_font(56, bold=True, mono=True), (22, 26, 30))
        return timg

    a2.put_pil_tile(UV_KWAME["TAG_BASALT"], make_depth_tag("ARCADIA-C04 · -2.4m  [BASALT]", (44, 52, 66)), rgh=0.48)
    a2.put_pil_tile(UV_KWAME["TAG_SCORIA"], make_depth_tag("ARCADIA-C04 · -1.8m  [SCORIA]", (166, 62, 36)), rgh=0.48)
    a2.put_pil_tile(UV_KWAME["TAG_EVAP"],   make_depth_tag("ARCADIA-C04 · -0.9m  [EVAPORITE]", (184, 136, 52)), rgh=0.48)

    # SAW_PANEL (1024x512): Precision Diamond Trim Rock-Saw nameplate "CORE-SAW-01"
    im = Image.new("RGB", (1024, 512), (42, 48, 54))
    dr = ImageDraw.Draw(im)
    # Caution diagonal stripe bar at top
    for k in range(-200, 1224, 72):
        dr.polygon([(k, 0), (k+36, 0), (k-36, 78), (k-72, 78)], fill=(224, 168, 28))
    dr.rectangle([0, 78, 1024, 90], fill=(18, 20, 22))
    draw_centered_text(dr, 512, 184, "CORE-SAW-01", load_font(112, bold=True), (242, 192, 46))
    draw_centered_text(dr, 512, 284, "PRECISION DIAMOND TRIM SAW  ·  H2-N01", load_font(36, bold=True, mono=True), (220, 228, 234))
    dr.rounded_rectangle([68, 344, 464, 462], radius=14, fill=(18, 24, 28), outline=(146, 158, 166), width=4)
    draw_centered_text(dr, 266, 403, "BLADE: 2800 RPM  ·  H2O", load_font(30, bold=True, mono=True), (112, 232, 186))
    dr.rounded_rectangle([540, 344, 740, 462], radius=14, fill=(36, 152, 86), outline=(228, 236, 230), width=4)
    draw_centered_text(dr, 640, 403, "START", load_font(36, bold=True), (248, 252, 248))
    dr.rounded_rectangle([776, 344, 956, 462], radius=14, fill=(192, 44, 38), outline=(228, 236, 230), width=4)
    draw_centered_text(dr, 866, 403, "STOP", load_font(36, bold=True), (248, 252, 248))
    a2.put_pil_tile(UV_KWAME["SAW_PANEL"], im, rgh=0.40, met=0.22, hgt=0.52)

    # SAMPLE_BAG (1024x512): Top 80% = printed Tyvek label "PLAGIOCLASE BASALT -> MEI KILN",
    # Bottom 20% = clean woven cream Tyvek fabric for the bag sides/gussets (zero stripe tiling!)
    im = Image.new("RGB", (1024, 512), (218, 211, 196))
    dr = ImageDraw.Draw(im)
    for y in range(0, 512, 10):
        dr.line([0, y, 1024, y], fill=(208, 201, 186), width=1)
    dr.rectangle([0, 0, 1024, 54], fill=(176, 108, 34))
    draw_centered_text(dr, 512, 27, "H2-N01 PETROLOGY  //  ROCK SAMPLE BAG", load_font(28, bold=True), (248, 244, 234))
    dr.rectangle([34, 72, 990, 396], outline=(42, 38, 32), width=6)
    draw_centered_text(dr, 512, 152, "PLAGIOCLASE BASALT", load_font(82, bold=True), (20, 22, 26))
    dr.rectangle([86, 214, 938, 304], fill=(28, 32, 38))
    draw_centered_text(dr, 512, 259, "->  MEI KILN  (CERAMICS)", load_font(60, bold=True, mono=True), (244, 186, 52))
    draw_centered_text(dr, 512, 352, "CORE ARCADIA-C04 (-2.4m)  ·  DR. K. MENSAH", load_font(28, bold=True), (64, 54, 44))
    # Bottom 104px (y 408..512 -> UV v 0.25..0.30) is pure woven cream canvas for bag body!
    a2.put_pil_tile(UV_KWAME["SAMPLE_BAG"], im, rgh=0.82, met=0.0, hgt=0.50)

    # THIN_SECS (512x512): Vivid cross-polarized petrographic birefringence crystal mosaic!
    d1t, edt, cvt = voronoi(512, 512, 18, 18, seed=389)
    # Map cell values into polarized optical interference colors (turquoise, magenta, gold, indigo)
    ang_c = cvt * math.tau
    cr = 0.52 + 0.45 * np.sin(ang_c)
    cg = 0.50 + 0.45 * np.sin(ang_c + 2.1)
    cb = 0.56 + 0.42 * np.sin(ang_c + 4.2)
    twin = 0.80 + 0.20 * np.sin((np.linspace(0, 42, 512)[None, :] + cvt * 16.0) * math.pi)
    rgb = np.stack((cr * twin, cg * twin, cb * twin), axis=-1) * np.clip(edt * 6.0 + 0.25, 0.2, 1.0)[:, :, None]
    a2.put_tile(UV_KWAME["THIN_SECS"], np.clip(rgb, 0.04, 0.98), rgh=0.14, met=0.0, hgt=0.52)

    # STAGE_DIAL (512x512): 360° circular graduated rotating microscope stage
    im = Image.new("RGB", (512, 512), (26, 28, 32))
    dr = ImageDraw.Draw(im)
    dr.ellipse([16, 16, 496, 496], fill=(32, 35, 40), outline=(188, 194, 200), width=6)
    for deg in range(0, 360, 5):
        a = math.radians(deg)
        r_in = 192 if deg % 30 == 0 else (210 if deg % 10 == 0 else 222)
        dr.line([256 + math.cos(a)*r_in, 256 + math.sin(a)*r_in, 256 + math.cos(a)*236, 256 + math.sin(a)*236],
                fill=(228, 232, 236), width=4 if deg % 30 == 0 else 2)
    dr.ellipse([196, 196, 316, 316], fill=(14, 16, 20), outline=(146, 154, 162), width=4)
    a2.put_pil_tile(UV_KWAME["STAGE_DIAL"], im, rgh=0.34, met=0.72, hgt=0.52)

    # HAMMER_GRIP (512x512): Forged Estwing-style cobalt-blue rubber grip & steel
    rgb, hgt, rgh = gen_powdercoat(512, 512, (0.12, 0.34, 0.62), 0.72, seed=395)
    # Ribbed grip grooves
    yy = np.linspace(0, 28, 512, dtype=np.float32)[:, None]
    ribs = 0.5 + 0.5 * np.sin(yy * math.pi)
    rgb *= (0.82 + 0.24 * ribs[:, :, None])
    hgt = np.clip(0.35 + 0.35 * ribs, 0.0, 1.0)
    a2.put_tile(UV_KWAME["HAMMER_GRIP"], np.clip(rgb, 0.04, 0.90), rgh=rgh, met=0.04, hgt=hgt)

    # BRUSH_WOOD (512x512): Warm hardwood brush handle (top half) + natural bristles (bottom half)
    rgb = np.zeros((512, 512, 3), dtype=np.float32)
    nw = fbm(256, 512, 18, 4, 4, seed=401)
    rgb[:256] = np.array([0.52, 0.34, 0.18], dtype=np.float32)[None, None, :] * (0.78 + 0.42 * nw[:, :, None])
    nb = tile_noise(256, 512, 16, 220, seed=409)
    rgb[256:] = np.array([0.74, 0.66, 0.50], dtype=np.float32)[None, None, :] * (0.76 + 0.38 * nb[:, :, None])
    a2.put_tile(UV_KWAME["BRUSH_WOOD"], np.clip(rgb, 0.05, 0.94), rgh=0.68, met=0.0, hgt=0.50)

    paths["kwame_pr_alb"], paths["kwame_pr_orm"], paths["kwame_pr_nrm"] = a2.save_pbr("kwame_coreslabels", tex_dir, nrm_strength=2.2)

    # --- MAT 3: Kwame_LabGlass (2K RGBA) ---
    gl = np.zeros((TEX_SIZE, TEX_SIZE, 4), dtype=np.float32)
    xx = np.linspace(0.0, 1.0, 1024, dtype=np.float32)[None, :]
    edge = np.exp(-np.minimum(xx, 1.0 - xx) * 20.0) * 0.24
    # Left half: Microscope slides & optical glass
    gl[:, :1024, 0] = 0.72 + 0.14 * edge
    gl[:, :1024, 1] = 0.80 + 0.12 * edge
    gl[:, :1024, 2] = 0.82 + 0.10 * edge
    gl[:, :1024, 3] = np.clip(0.18 + edge, 0.14, 0.50)
    # Right half: Crystal-clear slightly smoked polycarbonate splash hood (lets diamond blade shine through!)
    mist = fbm(TEX_SIZE, 1024, 16, 16, 4, seed=419)
    yy = np.linspace(0.0, 1.0, TEX_SIZE, dtype=np.float32)[:, None]
    spray = np.clip((yy - 0.68) * 1.4, 0.0, 1.0) * (mist > 0.60).astype(np.float32) * 0.12
    gl[:, 1024:, 0] = 0.42 + 0.22 * edge
    gl[:, 1024:, 1] = 0.50 + 0.22 * edge
    gl[:, 1024:, 2] = 0.56 + 0.20 * edge
    gl[:, 1024:, 3] = np.clip(0.13 + edge * 0.9 + spray, 0.11, 0.42)
    paths["kwame_glass_rgba"] = save_rgba(gl, os.path.join(tex_dir, "kwame_glass_rgba.png"))

    # --- MAT 4: ScopeLightEmissive (2K RGB) ---
    em = np.zeros((TEX_SIZE, TEX_SIZE, 3), dtype=np.float32)
    # Left half: Glowing transmitted-light polarizing condenser aperture
    yy, xx = np.mgrid[-1.0:1.0:2048j, -1.0:1.0:1024j]
    rr = np.sqrt(xx*xx + yy*yy)
    core = np.exp(-rr * 2.4)
    em[:, :1024, 0] = np.clip(0.98 * core + 0.22, 0.0, 1.0)
    em[:, :1024, 1] = np.clip(0.93 * core + 0.18, 0.0, 1.0)
    em[:, :1024, 2] = np.clip(0.78 * core + 0.12, 0.0, 1.0)
    # Top-right: 5000K Core-inspection overhead daylight LED bar
    em[:1024, 1024:, 0] = 0.98
    em[:1024, 1024:, 1] = 0.96
    em[:1024, 1024:, 2] = 0.92
    # Bottom-right: Safety-green CORE-SAW-01 power status LED
    em[1024:, 1024:, 0] = 0.20
    em[1024:, 1024:, 1] = 0.98
    em[1024:, 1024:, 2] = 0.44
    paths["kwame_emit_rgb"] = save_rgb(em, os.path.join(tex_dir, "kwame_emissive_2k.png"))
    return paths


def generate_all(tex_dir: str) -> dict[str, dict[str, str]]:
    print(f"[H2-LABS] Synthesizing procedural 2K PBR atlases into {tex_dir} ...")
    res = {
        "keiko": synth_keiko_lab_textures(tex_dir),
        "tessa": synth_tessa_lab_textures(tex_dir),
        "kwame": synth_kwame_lab_textures(tex_dir),
    }
    print("[H2-LABS] All 3 labs' 2K PBR, Glass RGBA & Emissive textures synthesized!")
    return res


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    generate_all(os.path.join(here, "textures"))
