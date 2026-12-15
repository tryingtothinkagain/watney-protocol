"""
Dr. Keiko Takahashi — H2 B2 (Hab 2, Berth 2, West Berth, in_dir = +1.0)
Bioregenerative Ecology & Microbial Bio-ECLSS, Pioneer Mars Bio.

Reproducible Pure-Gemini-Neon Blender 5.3.1 + 2K PIL/NumPy PBR Hero Prop Pack Builder:
  - ZERO AI image generation, ZERO external downloads, ZERO extra shadow-casting lights
  - Performance Budget: <= 12,000 tris total, <= 6 PBR materials packed in the .glb

Hero Props (exact named roots for game/scripts/site/berths/berth_h2_b2_keiko.gd):
  1. WallArt_South_ShodoScroll        (0.46 x 0.80 m, local +Z faces room, back at z=-0.018)
  2. WallArt_North_BotanicalSketches  (0.68 x 0.42 m, local +Z faces room, back at z=-0.020)
  3. DeskProp_BryumMossTerrarium      (y_min = 0.000, sealed borosilicate flask + living Bryum moss + 1W micro-LED)
  4. DeskProp_CalligraphyAndTea       (y_min = 0.000, slate suzuri, bamboo brush + rest, yunomi teacup + walnut saucer, open sketchbook)
  5. Caddy_IndoorSlippersAndBasket    (y_min = 0.000, indigo sashiko linen slippers + woven bamboo tray & sealed seed packets)
  6. ShelfTop_SoilCoreVials           (y_min = 0.000, walnut rack + 3 graduated glass cylinders: regolith -> compost -> living soil)

Usage:
  1) Generate 2K textures standalone (system Python with PIL + NumPy):
       py tools/blender/berths/build_berth_h2_b2_keiko.py --generate-textures <tex_dir>
  2) Build & export packed .glb (Blender 5.3.1 — auto-invokes step 1 if needed):
       blender --background --python tools/blender/berths/build_berth_h2_b2_keiko.py
"""

from __future__ import annotations

import math
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_GLB = os.path.join(
    REPO_ROOT, "game", "assets", "props", "berths", "berth_h2_b2_keiko_props.glb"
)
SCRATCH_QA_DIR = (
    r"C:\Users\Samuel\.gemini\antigravity\brain"
    r"\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\berths_qa\h2_b2_keiko"
)
DEFAULT_TEX_DIR = os.path.join(SCRATCH_QA_DIR, "textures")


# ===========================================================================
# PART 1: 2K PURE-PROCEDURAL ARTWORK & PBR TEXTURE SUITE (PIL + NUMPY)
# ===========================================================================

def generate_all_textures(tex_dir: str) -> None:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    os.makedirs(tex_dir, exist_ok=True)
    print(f"[Keiko 2K Tex] Generating museum-grade PBR texture suite in: {tex_dir}")

    # -----------------------------------------------------------------------
    # Fast vectorized procedural helpers
    # -----------------------------------------------------------------------
    def tile_noise(h: int, w: int, fy: int, fx: int, seed: int) -> np.ndarray:
        rng = np.random.default_rng(seed)
        g = rng.random((fy, fx), dtype=np.float32)
        ys = np.linspace(0.0, fy, h, endpoint=False)
        xs = np.linspace(0.0, fx, w, endpoint=False)
        y0 = np.floor(ys).astype(np.int32) % fy
        x0 = np.floor(xs).astype(np.int32) % fx
        y1 = (y0 + 1) % fy
        x1 = (x0 + 1) % fx
        dy = (ys - np.floor(ys))[:, None].astype(np.float32)
        dx = (xs - np.floor(xs))[None, :].astype(np.float32)
        uy = dy * dy * (3.0 - 2.0 * dy)
        ux = dx * dx * (3.0 - 2.0 * dx)
        v00 = g[y0][:, x0]
        v10 = g[y0][:, x1]
        v01 = g[y1][:, x0]
        v11 = g[y1][:, x1]
        return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy

    def fbm(h: int, w: int, f0y: int, f0x: int, octaves: int, seed: int) -> np.ndarray:
        acc = np.zeros((h, w), dtype=np.float32)
        amp = 0.54
        norm = 0.0
        fy, fx = f0y, f0x
        for o in range(octaves):
            acc += amp * tile_noise(h, w, fy, fx, seed + o * 29)
            norm += amp
            fy = min(h, fy * 2)
            fx = min(w, fx * 2)
            amp *= 0.48
        return acc / max(norm, 1e-6)

    def height_to_normal_gl(hmap: np.ndarray, strength: float = 2.4) -> np.ndarray:
        # OpenGL tangent-space normal map (+Y up -> in PIL image coordinates row decreases upward,
        # so dy_up = h[y-1] - h[y+1]!)
        gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
        gy_up = (np.roll(hmap, 1, axis=0) - np.roll(hmap, -1, axis=0)) * 0.5
        nx = -gx * strength
        ny = -gy_up * strength
        nz = np.ones_like(hmap, dtype=np.float32)
        inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
        return np.stack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5), axis=-1)

    def save_rgb(arr: np.ndarray, filename: str) -> None:
        u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(u8, mode="RGB").save(os.path.join(tex_dir, filename), optimize=True)

    def save_rgba(arr: np.ndarray, filename: str) -> None:
        u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(u8, mode="RGBA").save(os.path.join(tex_dir, filename), optimize=True)

    def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
        fonts_dir = r"C:\Windows\Fonts"
        for name in candidates:
            p = os.path.join(fonts_dir, name)
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size=size)
                except Exception:
                    pass
        return ImageFont.load_default()

    # Helper mapping Blender UV rect (u0, v0, u1, v1) -> PIL pixel box (x0, y0, x1, y1)
    def uv_box(u0: float, v0: float, u1: float, v1: float, W: int, H: int) -> tuple[int, int, int, int]:
        return (
            int(round(u0 * W)),
            int(round((1.0 - v1) * H)),
            int(round(u1 * W)),
            int(round((1.0 - v0) * H)),
        )

    # -----------------------------------------------------------------------
    # MULTI-BRISTLE SHODO DRY-BRUSH ENGINE (Real Kasure + Nijimi + Tome/Harai)
    # -----------------------------------------------------------------------
    def eval_bezier(pts: list[tuple[float, float]], t: float) -> tuple[float, float]:
        # Supports linear (2), quadratic (3), cubic (4)
        n = len(pts) - 1
        if n == 1:
            return (
                pts[0][0] * (1 - t) + pts[1][0] * t,
                pts[0][1] * (1 - t) + pts[1][1] * t,
            )
        if n == 2:
            mt = 1.0 - t
            return (
                mt * mt * pts[0][0] + 2 * mt * t * pts[1][0] + t * t * pts[2][0],
                mt * mt * pts[0][1] + 2 * mt * t * pts[1][1] + t * t * pts[2][1],
            )
        mt = 1.0 - t
        return (
            mt**3 * pts[0][0] + 3 * mt**2 * t * pts[1][0] + 3 * mt * t**2 * pts[2][0] + t**3 * pts[3][0],
            mt**3 * pts[0][1] + 3 * mt**2 * t * pts[1][1] + 3 * mt * t**2 * pts[2][1] + t**3 * pts[3][1],
        )

    def paint_shodo_stroke(
        ink_canvas: np.ndarray,
        paper_tooth: np.ndarray,
        ctrl_pts: list[tuple[float, float]],
        width_start: float,
        width_mid: float,
        width_end: float,
        dryness: float = 0.28,
        entry_press: bool = True,
        end_style: str = "tome",  # "tome", "harai", "hane"
        seed: int = 101,
        aspect_x: float = 1.0,
    ) -> None:
        """Paints a rich, master-grade multi-bristle sumi brushstroke (solid velvety ink core + authentic kasure dry-brush tails)."""
        H, W = ink_canvas.shape
        rng = np.random.default_rng(seed)

        samples = [eval_bezier(ctrl_pts, i / 40.0) for i in range(41)]
        arc = sum(math.hypot(samples[i + 1][0] - samples[i][0], samples[i + 1][1] - samples[i][1]) for i in range(40))
        steps = max(120, int(arc * 1.85))

        ts = np.linspace(0.0, 1.0, steps)
        xs = np.empty(steps, dtype=np.float32)
        ys = np.empty(steps, dtype=np.float32)
        for i, t in enumerate(ts):
            x, y = eval_bezier(ctrl_pts, float(t))
            xs[i] = x
            ys[i] = y

        dxs = np.gradient(xs)
        dys = np.gradient(ys)
        mag = np.sqrt(dxs * dxs + dys * dys) + 1e-6
        tx = dxs / mag
        ty = dys / mag
        nx = -ty
        ny = tx

        # 36 closely packed horsehair bristle channels (smoothly overlapping in core, splitting into kasure near dry tails!)
        n_bristles = 36
        b_pos = np.linspace(-1.0, 1.0, n_bristles)
        # Inner bristles stay heavily loaded with rich wet sumi ink; outer bristles & selected dry-split grooves show kasure!
        groove_mask = rng.choice([0.0, 1.0], size=n_bristles, p=[0.74, 0.26])
        b_load = np.clip(1.42 - 0.32 * (b_pos ** 2) - groove_mask * 0.28 + rng.normal(0.0, 0.08, n_bristles), 0.55, 1.55)
        b_deplete = (0.28 + 0.55 * (np.abs(b_pos) ** 1.3) + groove_mask * 0.65) * dryness
        b_phase = rng.uniform(0.0, 6.28, n_bristles)

        # Pass 1: Continuous oblique flat-chisel calligraphic ink core (eliminates disconnected start/end dots!)
        # Angle of traditional calligraphy brush tip held at ~42 degrees
        ca_b, sa_b = math.cos(math.radians(42.0)), math.sin(math.radians(42.0))

        for i in range(steps):
            t = float(ts[i])
            # Smooth calligraphic pressure envelope:
            # Slight swell at entry press (nyuhitsu), elegant lift in mid-body, press-stop (tome) or flowing sweep (harai)!
            if t < 0.12 and entry_press:
                k = t / 0.12
                w_cur = width_start * (0.72 + 0.36 * math.sin(k * math.pi * 0.65))
            elif t < 0.5:
                u = (t - 0.12) / 0.38 if entry_press else t * 2.0
                u = max(0.0, min(1.0, u))
                w_cur = width_start * (1.0 - u) + width_mid * u
            else:
                u = (t - 0.5) * 2.0
                w_cur = width_mid * (1.0 - u) + width_end * u

            if end_style == "harai" and t > 0.55:
                k = (t - 0.55) / 0.45
                w_cur *= max(0.05, (1.0 - k) ** 1.55)
            elif end_style == "tome" and t > 0.80:
                k = (t - 0.80) / 0.20
                w_cur *= (1.0 + 0.18 * math.sin(k * math.pi)) * (1.0 - 0.16 * (k ** 2))

            cx = float(xs[i])
            cy = float(ys[i])
            half_w = w_cur * 0.5

            # Core brush direction blends stroke normal with 42-deg calligraphic brush chisel
            bnx = nx[i] * 0.78 + ca_b * 0.22
            bny = ny[i] * 0.78 + sa_b * 0.22
            blen = math.hypot(bnx, bny) + 1e-6
            bnx /= blen
            bny /= blen

            # Render densely packed bristle filaments across width so core is rich velvety sumi-black
            # and outer/tail dry bristles naturally break up over paper tooth (authentic kasure!)
            tail_dry = (max(0.0, t - 0.30) / 0.70) ** 1.4 * dryness * 1.15
            bristle_r = max(1.6, (w_cur / n_bristles) * 1.55)
            ir = int(math.ceil(bristle_r + 1.0))

            for bi in range(n_bristles):
                ink_amt = b_load[bi] - b_deplete[bi] * (t ** 1.15) - tail_dry * (0.25 + 0.95 * (abs(b_pos[bi]) ** 1.4))
                if ink_amt <= 0.12:
                    continue
                splay = b_pos[bi] * (1.0 + 0.08 * t * dryness * math.sin(b_phase[bi] + t * 4.0))
                px = cx + bnx * (splay * half_w * aspect_x)
                py = cy + bny * (splay * half_w)

                ix0 = max(0, int(px) - ir)
                ix1 = min(W, int(px) + ir + 1)
                iy0 = max(0, int(py) - ir)
                iy1 = min(H, int(py) + ir + 1)
                if ix1 <= ix0 or iy1 <= iy0:
                    continue
                yy, xx = np.mgrid[iy0:iy1, ix0:ix1]
                d2 = ((xx - px) / max(aspect_x, 0.3)) ** 2 + (yy - py) ** 2
                fall = np.clip(1.0 - d2 / (bristle_r * bristle_r), 0.0, 1.0)
                # Wet bristles (ink_amt >= 0.85) saturate paper completely velvety black;
                # drying bristles (ink_amt < 0.85) skip over valleys in paper tooth -> crisp white kasure streaks!
                if ink_amt >= 0.92:
                    deposit = np.clip(fall * 1.35, 0.0, 0.98)
                else:
                    tooth = paper_tooth[iy0:iy1, ix0:ix1]
                    thresh = np.clip((0.92 - ink_amt) * 0.95, 0.0, 0.82)
                    deposit = np.clip(fall * 1.25, 0.0, 1.0) * np.clip((tooth - thresh) / max(0.16, 1.0 - thresh), 0.0, 1.0) * min(0.98, ink_amt * 1.12)
                ink_canvas[iy0:iy1, ix0:ix1] = np.maximum(ink_canvas[iy0:iy1, ix0:ix1], deposit)

    # =======================================================================
    # TEXTURE 1: Mat_Keiko_Artwork_2K (2048 x 2048 — Scroll + Botanical + Notebook + Seeds)
    # =======================================================================
    print("  [1/5] Synthesizing Mat_Keiko_Artwork_2K (Shodo '共生' Scroll + Botanical Plates + Sketchbook + Seeds)...")
    W, H = 2048, 2048
    art_alb = np.full((H, W, 3), 0.85, dtype=np.float32)
    art_hgt = np.full((H, W), 0.50, dtype=np.float32)
    art_rgh = np.full((H, W), 0.82, dtype=np.float32)
    art_met = np.full((H, W), 0.00, dtype=np.float32)
    art_ao = np.full((H, W), 0.96, dtype=np.float32)

    # --- 1A. LEFT HALF (u: 0.00..0.50, v: 0.00..1.00 -> 1024 x 2048): KAKEJIKU SHODO SCROLL ---
    sw, sh = 1024, 2048
    # Physical scroll mounting body is 0.44 m wide x 0.70 m tall -> physical aspect W/H = 0.6286
    # Pixel aspect sw/sh = 0.50 -> aspect_x = 0.50 / 0.6286 = 0.795 (strokes slightly narrower in px so 1:1 circular in meters!)
    scroll_aspect_x = (sw / sh) / (0.44 / 0.70)

    # Indigo silk brocade mounting background with fine horizontal silk slub + subtle asanoha geometric damask!
    silk_slub = fbm(sh, sw, 180, 12, 3, seed=1001)
    silk_fine = tile_noise(sh, sw, 512, 128, seed=1002)
    yy_s, xx_s = np.mgrid[0:sh, 0:sw].astype(np.float32)
    # Subtle geometric woven brocade lattice (traditional Japanese diamond-asanoha motif)
    p1 = np.abs(np.sin((xx_s * 0.068 + yy_s * 0.044) * math.pi / 4.0))
    p2 = np.abs(np.sin((xx_s * 0.068 - yy_s * 0.044) * math.pi / 4.0))
    p3 = np.abs(np.sin((yy_s * 0.088) * math.pi / 4.0))
    damask = np.clip((np.minimum(np.minimum(p1, p2), p3) < 0.14).astype(np.float32), 0.0, 1.0)
    # Soften damask into subtle brocade weave sheen
    brocade_col = np.array([0.105, 0.155, 0.255], dtype=np.float32)[None, None, :]
    brocade_hi = np.array([0.165, 0.228, 0.345], dtype=np.float32)[None, None, :]
    scroll_rgb = brocade_col * (1.0 - damask[:, :, None] * 0.55) + brocade_hi * (damask[:, :, None] * 0.55)
    scroll_rgb += (silk_slub[:, :, None] - 0.5) * 0.045 + (silk_fine[:, :, None] - 0.5) * 0.025
    # Subtle vertical ambient aging at edges
    edge_vig = 1.0 - 0.12 * ((xx_s / sw - 0.5) * 2.0) ** 4
    scroll_rgb *= edge_vig[:, :, None]

    scroll_hgt = 0.50 + (silk_slub - 0.5) * 0.14 + damask * 0.06 + (silk_fine - 0.5) * 0.06
    scroll_rgh = 0.64 - damask * 0.14 + (silk_slub - 0.5) * 0.08
    scroll_met = damask * 0.08
    scroll_ao = np.full((sh, sw), 0.94, dtype=np.float32)

    # Inner chūmawashi cream-sage silk sub-mat + antique gold ichimonji strips!
    # Washi paper window: x in [128, 896], y in [340, 1720] (768 x 1380 px!)
    wx0, wx1 = 128, 896
    wy0, wy1 = 340, 1720
    # Outer indigo border -> subtle muted slate-blue inner mat ([96..928], [240..1810])
    mx0, mx1, my0, my1 = 92, 932, 236, 1814
    sub_mat_col = np.array([0.175, 0.235, 0.320], dtype=np.float32)[None, None, :]
    scroll_rgb[my0:my1, mx0:mx1] = (
        sub_mat_col * (1.0 - damask[my0:my1, mx0:mx1, None] * 0.45)
        + np.array([0.23, 0.29, 0.38], dtype=np.float32)[None, None, :] * (damask[my0:my1, mx0:mx1, None] * 0.45)
        + (silk_slub[my0:my1, mx0:mx1, None] - 0.5) * 0.035
    )

    # Antique woven gold-ochre ichimonji bands above and below the paper!
    gold_col = np.array([0.66, 0.54, 0.31], dtype=np.float32)[None, None, :]
    gold_hi = np.array([0.80, 0.68, 0.41], dtype=np.float32)[None, None, :]
    for gy0, gy1 in [(wy0 - 44, wy0 - 6), (wy1 + 6, wy1 + 44)]:
        dm = damask[gy0:gy1, wx0 - 6:wx1 + 6]
        scroll_rgb[gy0:gy1, wx0 - 6:wx1 + 6] = gold_col * (1.0 - dm[:, :, None] * 0.6) + gold_hi * (dm[:, :, None] * 0.6)
        scroll_rgh[gy0:gy1, wx0 - 6:wx1 + 6] = 0.42 - dm * 0.12
        scroll_met[gy0:gy1, wx0 - 6:wx1 + 6] = 0.32 + dm * 0.22
        scroll_hgt[gy0:gy1, wx0 - 6:wx1 + 6] += 0.08

    # Hairline antique gold silk bevel border framing the washi paper
    bw = 8
    scroll_rgb[wy0 - bw:wy1 + bw, wx0 - bw:wx0] = gold_col
    scroll_rgb[wy0 - bw:wy1 + bw, wx1:wx1 + bw] = gold_col
    scroll_rgb[wy0 - bw:wy0, wx0 - bw:wx1 + bw] = gold_col
    scroll_rgb[wy1:wy1 + bw, wx0 - bw:wx1 + bw] = gold_col
    scroll_met[wy0 - bw:wy1 + bw, wx0 - bw:wx0] = 0.28
    scroll_met[wy0 - bw:wy1 + bw, wx1:wx1 + bw] = 0.28
    scroll_ao[wy0 - 3:wy1 + 3, wx0 - 3:wx0 + 3] = 0.80
    scroll_ao[wy0 - 3:wy1 + 3, wx1 - 3:wx1 + 3] = 0.80
    scroll_ao[wy0 - 3:wy0 + 3, wx0 - 3:wx1 + 3] = 0.80
    scroll_ao[wy1 - 3:wy1 + 3, wx0 - 3:wx1 + 3] = 0.80

    # Handmade fibrous Kōzo Washi paper inside [wy0:wy1, wx0:wx1]
    ph, pw = wy1 - wy0, wx1 - wx0
    washi_macro = fbm(ph, pw, 6, 4, 4, seed=1010)
    washi_grain = fbm(ph, pw, 64, 48, 3, seed=1011)
    # Long fine mulberry bast fibers scattered across washi paper!
    fiber_img = Image.new("L", (pw, ph), 0)
    fdraw = ImageDraw.Draw(fiber_img)
    frng = np.random.default_rng(1012)
    for _ in range(950):
        fx0 = float(frng.uniform(0, pw))
        fy0 = float(frng.uniform(0, ph))
        ang = float(frng.uniform(0, math.pi * 2))
        flen = float(frng.uniform(14, 64))
        curv = float(frng.uniform(-0.4, 0.4))
        fx1 = fx0 + math.cos(ang) * flen * 0.5 - math.sin(ang) * flen * 0.2 * curv
        fy1 = fy0 + math.sin(ang) * flen * 0.5 + math.cos(ang) * flen * 0.2 * curv
        fx2 = fx0 + math.cos(ang) * flen
        fy2 = fy0 + math.sin(ang) * flen
        val = int(frng.integers(90, 220))
        fdraw.line([(fx0, fy0), (fx1, fy1), (fx2, fy2)], fill=val, width=1)
    fiber_arr = np.asarray(fiber_img.filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float32) / 255.0

    # Warm cream kōzo washi paper color + subtle edge tea patina
    py_n = np.linspace(-1.0, 1.0, ph, dtype=np.float32)[:, None]
    px_n = np.linspace(-1.0, 1.0, pw, dtype=np.float32)[None, :]
    patina = np.clip((px_n**2 * 0.5 + py_n**2 * 0.45), 0.0, 1.0)
    washi_base = np.array([0.925, 0.888, 0.805], dtype=np.float32)[None, None, :]
    washi_edge = np.array([0.855, 0.802, 0.695], dtype=np.float32)[None, None, :]
    washi_rgb = washi_base * (1.0 - patina[:, :, None] * 0.42) + washi_edge * (patina[:, :, None] * 0.42)
    washi_rgb += (washi_macro[:, :, None] - 0.5) * 0.040 + (washi_grain[:, :, None] - 0.5) * 0.032
    # Mulberry fibers appear slightly paler/warmer with tactile relief
    washi_rgb += fiber_arr[:, :, None] * np.array([0.042, 0.036, 0.022], dtype=np.float32)[None, None, :]

    # Paper tooth field for genuine kasure dry-brush ink transfer!
    paper_tooth = np.clip(0.32 + washi_grain * 0.58 + fiber_arr * 0.22, 0.0, 1.0)
    ink_canvas = np.zeros((ph, pw), dtype=np.float32)

    # Paint expressive calligraphic Kanji "共生" (Symbiosis — Kyōsei)!
    # Washi interior is 768 wide x 1380 tall.
    # --- UPPER KANJI: "共" (Centered around x = 400, y in [145..580]) ---
    # Stroke 1: Upper horizontal bar (bold calligraphic sweep rising slightly left -> right)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(182, 274), (402, 256), (602, 232)],
        width_start=44, width_mid=34, width_end=48, dryness=0.22,
        entry_press=True, end_style="tome", seed=201, aspect_x=scroll_aspect_x,
    )
    # Stroke 2: Left vertical pillar (graceful slight inward curve, starts above Stroke 1)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(294, 152), (308, 280), (318, 412)],
        width_start=50, width_mid=36, width_end=38, dryness=0.20,
        entry_press=True, end_style="tome", seed=202, aspect_x=scroll_aspect_x,
    )
    # Stroke 3: Right vertical pillar (proud taller entry, sweeps downward cleanly into crossbar)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(502, 132), (492, 274), (478, 404)],
        width_start=52, width_mid=38, width_end=40, dryness=0.24,
        entry_press=True, end_style="tome", seed=203, aspect_x=scroll_aspect_x,
    )
    # Stroke 4: Wide lower crossbar (commanding energetic arch with dry-brush kasure at far right!)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(128, 434), (398, 402), (668, 384)],
        width_start=48, width_mid=38, width_end=54, dryness=0.38,
        entry_press=True, end_style="tome", seed=204, aspect_x=scroll_aspect_x,
    )
    # Stroke 5: Lower-left sweeping leg (ノ — flowing tapered harai sweep with feathered bristles!)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(324, 466), (268, 536), (168, 604)],
        width_start=46, width_mid=34, width_end=10, dryness=0.42,
        entry_press=True, end_style="harai", seed=205, aspect_x=scroll_aspect_x,
    )
    # Stroke 6: Lower-right angled teardrop leg (丶 — swells into bold weighted tome!)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(468, 468), (546, 518), (636, 590)],
        width_start=26, width_mid=42, width_end=56, dryness=0.26,
        entry_press=False, end_style="tome", seed=206, aspect_x=scroll_aspect_x,
    )

    # --- LOWER KANJI: "生" (Centered around x = 408, y in [675..1130]) ---
    # Stroke 1: Upper-left sweeping diagonal (ノ — vigorous brush drop into delicate feathered tail)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(266, 720), (232, 820), (174, 922)],
        width_start=48, width_mid=34, width_end=10, dryness=0.40,
        entry_press=True, end_style="harai", seed=301, aspect_x=scroll_aspect_x,
    )
    # Stroke 2: Upper horizontal bar (rises rhythmically across center spine)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(230, 836), (416, 814), (602, 790)],
        width_start=38, width_mid=34, width_end=46, dryness=0.26,
        entry_press=False, end_style="tome", seed=302, aspect_x=scroll_aspect_x,
    )
    # Stroke 3: Middle horizontal bar (compact confident stroke)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(246, 972), (414, 954), (580, 936)],
        width_start=42, width_mid=34, width_end=44, dryness=0.28,
        entry_press=True, end_style="tome", seed=303, aspect_x=scroll_aspect_x,
    )
    # Stroke 4: Commanding central vertical spine (丨 — bold anchor descending cleanly to Stroke 5)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(410, 672), (408, 894), (406, 1110)],
        width_start=54, width_mid=40, width_end=42, dryness=0.22,
        entry_press=True, end_style="tome", seed=304, aspect_x=scroll_aspect_x,
    )
    # Stroke 5: Broad grounding base horizontal (widest sweeping stroke with classic kasure dry-brush finish!)
    paint_shodo_stroke(
        ink_canvas, paper_tooth,
        [(154, 1138), (414, 1112), (674, 1096)],
        width_start=48, width_mid=42, width_end=56, dryness=0.45,
        entry_press=True, end_style="tome", seed=305, aspect_x=scroll_aspect_x,
    )

    # Subtle capillary ink bleed (nijimi) halo into mulberry paper fibers
    bleed_img = Image.fromarray(np.clip(ink_canvas * 255, 0, 255).astype(np.uint8), mode="L")
    bleed_soft = np.asarray(bleed_img.filter(ImageFilter.GaussianBlur(2.0)), dtype=np.float32) / 255.0
    ink_final = np.clip(ink_canvas * 0.96 + bleed_soft * 0.24, 0.0, 1.0)
    # Deep carbon sumi-ink color (rich pine-soot black!)
    sumi_col = np.array([0.045, 0.046, 0.052], dtype=np.float32)[None, None, :]
    washi_rgb = washi_rgb * (1.0 - ink_final[:, :, None]) + sumi_col * ink_final[:, :, None]

    # Delicate cursive artist signature (rakkan) in clean lower-left margin + carved vermilion hanko seal!
    washi_pil = Image.fromarray(np.clip(washi_rgb * 255, 0, 255).astype(np.uint8), mode="RGB")
    wdraw = ImageDraw.Draw(washi_pil)
    f_rakkan = load_font(["simsun.ttc", "YuGothM.ttc", "msmincho.ttc"], 28)
    # Vertical poetic dedication strictly clear of bottom stroke of 生: "火星 恵子" (Mars · Keiko)
    for idx_c, ch in enumerate(["火", "星", "恵", "子"]):
        y_off = 992 + idx_c * 36 + (16 if idx_c >= 2 else 0)
        wdraw.text((54, y_off), ch, fill=(38, 38, 42), font=f_rakkan)

    # Traditional hand-carved vermilion cinnabar artist hanko seal stamp (高橋 = Takahashi!)
    hx0, hy0, hsz_x, hsz_y = 44, 1188, 56, int(round(56 / scroll_aspect_x))
    seal_col = (182, 34, 28)
    paper_tint = (232, 222, 198)
    # Outer vermilion stamp border (slightly rounded hand-carved corners)
    wdraw.rounded_rectangle([hx0, hy0, hx0 + hsz_x, hy0 + hsz_y], radius=4, fill=seal_col)
    wdraw.rectangle([hx0 + 5, hy0 + 5, hx0 + hsz_x - 5, hy0 + hsz_y - 5], outline=paper_tint, width=2)
    f_seal = load_font(["simsun.ttc", "YuGothB.ttc"], 24)
    wdraw.text((hx0 + 16, hy0 + 9), "高", fill=paper_tint, font=f_seal)
    wdraw.text((hx0 + 16, hy0 + 37), "橋", fill=paper_tint, font=f_seal)

    # Blend paper tooth subtly through the vermilion seal so it looks authentically hand-stamped onto washi!
    washi_stamped = np.asarray(washi_pil, dtype=np.float32) / 255.0
    seal_mask = np.zeros((ph, pw), dtype=np.float32)
    seal_mask[hy0:hy0 + hsz_y + 1, hx0:hx0 + hsz_x + 1] = 1.0
    stamp_skip = np.clip((0.38 - paper_tooth) * 1.4, 0.0, 0.45) * seal_mask
    washi_rgb = washi_stamped * (1.0 - stamp_skip[:, :, None]) + washi_rgb * stamp_skip[:, :, None]

    # Write washi window back into scroll region
    scroll_rgb[wy0:wy1, wx0:wx1] = washi_rgb
    scroll_hgt[wy0:wy1, wx0:wx1] = 0.48 + (washi_grain - 0.5) * 0.14 + fiber_arr * 0.12 - ink_final * 0.04
    scroll_rgh[wy0:wy1, wx0:wx1] = np.clip(0.86 - ink_final * 0.34, 0.45, 0.92)
    scroll_met[wy0:wy1, wx0:wx1] = 0.0

    # Place scroll into left half of Mat_Keiko_Artwork_2K
    art_alb[0:2048, 0:1024] = scroll_rgb
    art_hgt[0:2048, 0:1024] = scroll_hgt
    art_rgh[0:2048, 0:1024] = scroll_rgh
    art_met[0:2048, 0:1024] = scroll_met
    art_ao[0:2048, 0:1024] = scroll_ao

    # --- 1B. TOP-RIGHT (u: 0.50..1.00, v: 0.62..1.00 -> 1024 x 778): TWIN BOTANICAL SUMI PLATES ---
    bx0, by0, bx1, by1 = uv_box(0.50, 0.62, 1.00, 1.00, W, H)
    bw_tot, bh_tot = bx1 - bx0, by1 - by0
    bot_img = Image.new("RGB", (bw_tot, bh_tot), (235, 226, 206))
    bdraw = ImageDraw.Draw(bot_img)

    # Subtle warm archival rag paper background + grain
    rag_n = fbm(bh_tot, bw_tot, 18, 24, 3, seed=2001)
    rag_rgb = np.array([0.925, 0.892, 0.818], dtype=np.float32)[None, None, :] + (rag_n[:, :, None] - 0.5) * 0.055
    bot_img = Image.fromarray(np.clip(rag_rgb * 255, 0, 255).astype(np.uint8), mode="RGB")
    bdraw = ImageDraw.Draw(bot_img)

    f_lat_it = load_font(["georgiai.ttf", "timesi.ttf"], 21)
    f_lat_sm = load_font(["georgia.ttf", "times.ttf"], 15)
    f_jp_sm = load_font(["simsun.ttc", "YuGothR.ttc"], 18)
    f_jp_xs = load_font(["simsun.ttc", "YuGothR.ttc"], 14)

    ink_dk = (32, 30, 28)
    ink_md = (68, 62, 54)
    ink_lt = (118, 108, 92)
    wash_sage = (132, 158, 118)
    wash_moss = (94, 134, 82)
    wash_nodule = (176, 128, 108)
    wash_root = (146, 124, 98)

    # Draw double archival ink borders for Left Plate [0..512] and Right Plate [512..1024]
    pw_p = bw_tot // 2
    for p_idx in range(2):
        ox = p_idx * pw_p
        bdraw.rectangle([ox + 18, 18, ox + pw_p - 18, bh_tot - 18], outline=ink_md, width=2)
        bdraw.rectangle([ox + 25, 25, ox + pw_p - 25, bh_tot - 25], outline=ink_lt, width=1)

    # --- LEFT BOTANICAL PLATE: Legume Trifoliate Shoot + Rhizobium Root Nodules + Mycorrhizal Inset ---
    lx = 0
    # Plate Header
    bdraw.text((lx + 38, 38), "PLATE I · BIO-ECLSS ARCHIVE", fill=ink_lt, font=f_lat_sm)
    bdraw.text((lx + 38, 60), "Glycine max × Rhizobium", fill=ink_dk, font=f_lat_it)
    bdraw.text((lx + 356, 61), "共生根粒", fill=ink_md, font=f_jp_sm)
    bdraw.line([(lx + 38, 90), (lx + pw_p - 38, 90)], fill=ink_lt, width=1)

    # Soil horizon dotted reference line at y = 390
    hy_soil = 390
    for dx_dot in range(lx + 46, lx + pw_p - 46, 12):
        bdraw.line([(dx_dot, hy_soil), (dx_dot + 5, hy_soil)], fill=ink_lt, width=1)
    bdraw.text((lx + 44, hy_soil - 20), "REGOLITH-HUMUS INTERFACE", fill=ink_lt, font=f_lat_sm)

    # Graceful curved legume stem rising from soil crown (215, 390) up to (230, 128)
    stem_pts = [(lx + 218, hy_soil), (lx + 212, 330), (lx + 220, 260), (lx + 234, 195), (lx + 228, 134)]
    for i in range(len(stem_pts) - 1):
        bdraw.line([stem_pts[i], stem_pts[i + 1]], fill=ink_dk, width=5 - i // 2)

    # Helper to draw a detailed botanical leaflet with soft sage wash + midrib + lateral veins
    def draw_leaflet(draw: ImageDraw.ImageDraw, cx: float, cy: float, angle: float, length: float, width: float, fill_c: tuple[int, int, int]) -> None:
        ca, sa = math.cos(angle), math.sin(angle)
        poly = []
        for s in range(25):
            t = s / 24.0
            # Ovate-lanceolate leaf profile
            u = t * length
            v = math.sin(t * math.pi) ** 0.78 * (width * 0.5) * (1.0 - 0.18 * t)
            poly.append((cx + ca * u - sa * v, cy + sa * u + ca * v))
        for s in range(24, -1, -1):
            t = s / 24.0
            u = t * length
            v = -math.sin(t * math.pi) ** 0.78 * (width * 0.5) * (1.0 - 0.18 * t)
            poly.append((cx + ca * u - sa * v, cy + sa * u + ca * v))
        draw.polygon(poly, fill=fill_c, outline=ink_dk)
        # Re-stroke crisp sumi contour + midrib + pinnate lateral veins
        draw.line(poly + [poly[0]], fill=ink_dk, width=2)
        tip = (cx + ca * length * 0.94, cy + sa * length * 0.94)
        draw.line([(cx, cy), tip], fill=ink_dk, width=2)
        for vi in range(1, 6):
            vt = vi / 6.2
            vx0, vy0 = cx + ca * (vt * length), cy + sa * (vt * length)
            vw = math.sin(vt * math.pi) * width * 0.36
            for sgn in (-1.0, 1.0):
                vx1 = vx0 + ca * (length * 0.12) - sa * (sgn * vw)
                vy1 = vy0 + sa * (length * 0.12) + ca * (sgn * vw)
                draw.line([(vx0, vy0), (vx1, vy1)], fill=ink_md, width=1)

    # Trifoliate branches (left, right, upper crown)
    # Branch 1 (left)
    bdraw.line([(lx + 216, 304), (lx + 152, 266)], fill=ink_dk, width=3)
    draw_leaflet(bdraw, lx + 152, 266, math.radians(-155), 88, 42, wash_sage)
    draw_leaflet(bdraw, lx + 166, 274, math.radians(-105), 72, 36, (146, 168, 130))
    draw_leaflet(bdraw, lx + 164, 276, math.radians(150), 66, 32, (138, 162, 124))
    # Branch 2 (right)
    bdraw.line([(lx + 224, 246), (lx + 298, 212)], fill=ink_dk, width=3)
    draw_leaflet(bdraw, lx + 298, 212, math.radians(-22), 92, 44, wash_sage)
    draw_leaflet(bdraw, lx + 286, 218, math.radians(-78), 72, 36, (148, 170, 132))
    draw_leaflet(bdraw, lx + 290, 222, math.radians(32), 68, 34, (132, 155, 118))
    # Crown shoot
    draw_leaflet(bdraw, lx + 228, 136, math.radians(-130), 64, 30, (145, 170, 126))
    draw_leaflet(bdraw, lx + 230, 138, math.radians(-50), 66, 30, wash_sage)
    # Small developing legume pod hanging gracefully
    pod_poly = [(lx + 219, 258), (lx + 206, 286), (lx + 196, 326), (lx + 208, 344), (lx + 222, 320), (lx + 226, 280)]
    bdraw.polygon(pod_poly, fill=(166, 178, 132), outline=ink_dk)
    bdraw.line(pod_poly + [pod_poly[0]], fill=ink_dk, width=2)

    # Branching taproot & lateral fibrous roots below soil line + Rhizobium nodules!
    rrng = np.random.default_rng(2020)
    nodule_spots: list[tuple[float, float, float]] = []

    def draw_root_branch(x0: float, y0: float, ang: float, length: float, w: float, depth: int) -> None:
        pts = [(x0, y0)]
        cx, cy, ca = x0, y0, ang
        segs = 6 if depth == 0 else 4
        seg_l = length / segs
        for s in range(segs):
            ca += float(rrng.uniform(-0.24, 0.24))
            cx += math.cos(ca) * seg_l
            cy += math.sin(ca) * seg_l
            pts.append((cx, cy))
            if depth <= 1 and s >= 1 and rrng.random() < 0.62:
                nodule_spots.append((cx + float(rrng.uniform(-5, 5)), cy + float(rrng.uniform(-3, 4)), float(rrng.uniform(5.2, 9.2))))
            if depth < 2 and rrng.random() < 0.72:
                side = -1.0 if (s % 2 == 0) else 1.0
                draw_root_branch(cx, cy, ca + side * float(rrng.uniform(0.42, 0.88)), length * float(rrng.uniform(0.45, 0.65)), max(1.0, w * 0.58), depth + 1)
        for i in range(len(pts) - 1):
            bdraw.line([pts[i], pts[i + 1]], fill=ink_dk if depth == 0 else ink_md, width=max(1, int(round(w * (1.0 - 0.35 * i / len(pts))))))

    # Main taproot + primary lateral roots (neatly contained cleanly above Plate I caption & scale bar!)
    draw_root_branch(lx + 218, hy_soil, math.radians(92), 192, 5.0, 0)
    draw_root_branch(lx + 216, hy_soil + 16, math.radians(138), 124, 3.0, 1)
    draw_root_branch(lx + 220, hy_soil + 22, math.radians(46), 128, 3.0, 1)
    draw_root_branch(lx + 214, hy_soil + 64, math.radians(150), 96, 2.3, 1)
    draw_root_branch(lx + 222, hy_soil + 78, math.radians(36), 92, 2.3, 1)

    # Paint shaded Rhizobium root nodules (warm leghemoglobin rose-ochre wash + stipple outline!)
    for nx_n, ny_n, nr in nodule_spots[:22]:
        bdraw.ellipse([nx_n - nr, ny_n - nr * 0.85, nx_n + nr, ny_n + nr * 0.85], fill=wash_nodule, outline=ink_dk, width=2)
        bdraw.ellipse([nx_n - nr * 0.42, ny_n - nr * 0.38, nx_n + nr * 0.15, ny_n + nr * 0.12], fill=(214, 178, 152))

    # Magnified circular Mycorrhizal Hyphae microscope inset (bottom-right of Left Plate!)
    icx, icy, irad = lx + 392, 578, 72
    bdraw.ellipse([icx - irad, icy - irad, icx + irad, icy + irad], fill=(244, 238, 222), outline=ink_dk, width=3)
    bdraw.ellipse([icx - irad + 5, icy - irad + 5, icx + irad - 5, icy + irad - 5], outline=ink_lt, width=1)
    # Cortical honeycomb cells + branching mycorrhizal fungal hyphae filaments inside inset
    for row in range(-2, 3):
        for col in range(-2, 3):
            hx = icx + col * 28 + (row % 2) * 14
            hy = icy + row * 24
            if math.hypot(hx - icx, hy - icy) < irad - 18:
                c_pts = [(hx + 14 * math.cos(k * math.pi / 3), hy + 12 * math.sin(k * math.pi / 3)) for k in range(6)]
                bdraw.polygon(c_pts, fill=(224, 222, 200), outline=ink_lt)
    # Branching dark indigo-sepia fungal hyphae threads weaving between cells
    for h_i in range(6):
        ang = h_i * math.pi / 3.0 + 0.25
        px, py = icx + math.cos(ang) * (irad - 12), icy + math.sin(ang) * (irad - 12)
        qx, qy = icx - math.cos(ang + 0.4) * 18, icy - math.sin(ang + 0.4) * 18
        mx, my = (px + qx) * 0.5 + math.sin(ang) * 16, (py + qy) * 0.5 - math.cos(ang) * 16
        bdraw.line([(px, py), (mx, my), (qx, qy)], fill=(48, 64, 92), width=2)
        bdraw.ellipse([qx - 4, qy - 4, qx + 4, qy + 4], fill=(76, 102, 134), outline=ink_dk)
    # Leader line from nodule zone to magnified inset
    bdraw.line([(lx + 268, 520), (icx - irad + 10, icy - 24)], fill=ink_md, width=1)
    bdraw.text((icx - 56, icy + irad + 8), "AMF Hyphae ×400", fill=ink_md, font=f_lat_sm)
    bdraw.text((lx + 42, bh_tot - 78), "N2-Fixation · Rhizobium", fill=ink_dk, font=f_lat_sm)
    bdraw.text((lx + 42, bh_tot - 56), "Arcadia Bio-Soil Study · 5 mm", fill=ink_lt, font=f_lat_sm)
    # Scale bar
    bdraw.line([(lx + 44, bh_tot - 92), (lx + 118, bh_tot - 92)], fill=ink_dk, width=2)
    bdraw.line([(lx + 44, bh_tot - 97), (lx + 44, bh_tot - 87)], fill=ink_dk, width=2)
    bdraw.line([(lx + 118, bh_tot - 97), (lx + 118, bh_tot - 87)], fill=ink_dk, width=2)

    # --- RIGHT BOTANICAL PLATE: Bryum Moss Gametophytes + Sporophyte Capsules + Cell Lamina Inset ---
    rx = pw_p
    bdraw.text((rx + 38, 38), "PLATE II · PIONEER BRYOPHYTE", fill=ink_lt, font=f_lat_sm)
    bdraw.text((rx + 38, 60), "Bryum argenteum", fill=ink_dk, font=f_lat_it)
    bdraw.text((rx + 344, 61), "蘚類配偶体", fill=ink_md, font=f_jp_sm)
    bdraw.line([(rx + 38, 90), (rx + pw_p - 38, 90)], fill=ink_lt, width=1)

    # Cushion base line & fine filamentous rhizoids below y = 550
    base_y = 552
    bdraw.arc([rx + 96, base_y - 34, rx + 412, base_y + 38], 180, 360, fill=ink_md, width=2)
    for ri in range(32):
        rx0 = rx + 124 + ri * 8.6 + float(rrng.uniform(-4, 4))
        ry0 = base_y + float(rrng.uniform(-8, 4))
        rx1 = rx0 + float(rrng.uniform(-16, 16))
        ry1 = ry0 + float(rrng.uniform(35, 84))
        rx2 = rx1 + float(rrng.uniform(-18, 18))
        ry2 = ry1 + float(rrng.uniform(22, 48))
        bdraw.line([(rx0, ry0), (rx1, ry1), (rx2, ry2)], fill=wash_root, width=1)

    # Draw 7 upright leafy moss gametophyte shoots + 4 arching sporophyte setae with nodding capsules!
    shoot_specs = [
        (rx + 156, base_y - 4, -0.22, 128, False),
        (rx + 194, base_y - 12, -0.10, 152, True),
        (rx + 234, base_y - 16, -0.02, 168, True),
        (rx + 272, base_y - 14, 0.06, 160, True),
        (rx + 312, base_y - 10, 0.14, 145, True),
        (rx + 350, base_y - 4, 0.25, 124, False),
        (rx + 252, base_y - 8, 0.02, 134, False),
    ]
    for sx0, sy0, lean, sh_h, has_sporo in shoot_specs:
        sx_top = sx0 + math.sin(lean) * sh_h
        sy_top = sy0 - math.cos(lean) * sh_h
        bdraw.line([(sx0, sy0), (sx_top, sy_top)], fill=ink_dk, width=3)
        # Spirally arranged delicate overlapping moss phyllids (leaves)
        n_leaves = 13
        for li in range(n_leaves):
            lt = 0.12 + 0.85 * (li / (n_leaves - 1))
            lx_p = sx0 + (sx_top - sx0) * lt
            ly_p = sy0 + (sy_top - sy0) * lt
            side = -1.0 if li % 2 == 0 else 1.0
            l_ang = -math.pi * 0.5 + lean + side * (0.48 + 0.22 * (1.0 - lt))
            l_len = 28.0 + 18.0 * math.sin(lt * math.pi)
            draw_leaflet(bdraw, lx_p, ly_p, l_ang, l_len, 14.0, wash_moss if lt < 0.72 else (142, 178, 108))

        if has_sporo:
            # Graceful curved sporophyte stalk (seta) rising high above gametophyte!
            s_dir = -1.0 if lean < 0 else 1.0
            s_pts = []
            sp_h = float(rrng.uniform(145, 205))
            for k in range(21):
                t = k / 20.0
                # Slender upright curve arching smoothly into a hook at the apex
                arch = math.sin(t * math.pi) * s_dir * 26.0 + (t**3) * s_dir * 38.0
                px = sx_top + arch
                py = sy_top - sp_h * math.sin(t * math.pi * 0.56) + (t**4) * 34.0
                s_pts.append((px, py))
            for k in range(len(s_pts) - 1):
                bdraw.line([s_pts[k], s_pts[k + 1]], fill=(108, 62, 42), width=2)
            # Nodding pear-shaped spore capsule (sporangium + operculum cap!)
            cx_c, cy_c = s_pts[-1]
            tang_ang = math.atan2(s_pts[-1][1] - s_pts[-3][1], s_pts[-1][0] - s_pts[-3][0])
            draw_leaflet(bdraw, cx_c, cy_c, tang_ang, 34.0, 17.5, (158, 118, 72))
            # Tiny pointed beak (operculum)
            tip_x = cx_c + math.cos(tang_ang) * 36.0
            tip_y = cy_c + math.sin(tang_ang) * 36.0
            bdraw.line([(tip_x - math.cos(tang_ang) * 6, tip_y - math.sin(tang_ang) * 6), (tip_x + math.cos(tang_ang) * 7, tip_y + math.sin(tang_ang) * 7)], fill=ink_dk, width=2)

    # Magnified circular Bryum Leaf Cellular Lamina inset (top-left of Right Plate!)
    jcx, jcy, jrad = rx + 116, 204, 68
    bdraw.ellipse([jcx - jrad, jcy - jrad, jcx + jrad, jcy + jrad], fill=(244, 240, 224), outline=ink_dk, width=3)
    bdraw.ellipse([jcx - jrad + 5, jcy - jrad + 5, jcx + jrad - 5, jcy + jrad - 5], outline=ink_lt, width=1)
    # Rhomboidal chlorophyll-rich moss leaf cells inside circular inset
    for ry_c in range(-3, 4):
        for rx_c in range(-3, 4):
            cx_cell = jcx + rx_c * 20 + (ry_c % 2) * 10
            cy_cell = jcy + ry_c * 16
            if math.hypot(cx_cell - jcx, cy_cell - jcy) < jrad - 15:
                poly_c = [(cx_cell, cy_cell - 9), (cx_cell + 10, cy_cell), (cx_cell, cy_cell + 9), (cx_cell - 10, cy_cell)]
                bdraw.polygon(poly_c, fill=(176, 202, 148), outline=ink_md)
                # Tiny chloroplasts dots inside cell
                bdraw.ellipse([cx_cell - 3, cy_cell - 2, cx_cell, cy_cell + 1], fill=(78, 122, 66))
                bdraw.ellipse([cx_cell + 1, cy_cell, cx_cell + 4, cy_cell + 3], fill=(78, 122, 66))
    # Central leaf costa vein
    bdraw.line([(jcx, jcy - jrad + 8), (jcx, jcy + jrad - 8)], fill=ink_dk, width=3)
    bdraw.text((jcx - 54, jcy + jrad + 8), "Leaf Lamina ×200", fill=ink_md, font=f_lat_sm)
    bdraw.text((rx + 42, bh_tot - 78), "0.38g O2 Micro-Canopy", fill=ink_dk, font=f_lat_sm)
    bdraw.text((rx + 42, bh_tot - 56), "Sealed Borosilicate Trial · 2 mm", fill=ink_lt, font=f_lat_sm)
    bdraw.line([(rx + 44, bh_tot - 92), (rx + 108, bh_tot - 92)], fill=ink_dk, width=2)
    bdraw.line([(rx + 44, bh_tot - 97), (rx + 44, bh_tot - 87)], fill=ink_dk, width=2)
    bdraw.line([(rx + 108, bh_tot - 97), (rx + 108, bh_tot - 87)], fill=ink_dk, width=2)

    bot_arr = np.asarray(bot_img, dtype=np.float32) / 255.0
    art_alb[by0:by1, bx0:bx1] = bot_arr
    art_hgt[by0:by1, bx0:bx1] = 0.50 + (rag_n - 0.5) * 0.14
    art_rgh[by0:by1, bx0:bx1] = 0.85

    # --- 1C. MID-RIGHT (u: 0.50..1.00, v: 0.28..0.62 -> 1024 x 696): OPEN RICE-PAPER SKETCH NOTEBOOK ---
    nx0, ny0, nx1, ny1 = uv_box(0.50, 0.28, 1.00, 0.62, W, H)
    nw_nb, nh_nb = nx1 - nx0, ny1 - ny0
    nb_n = fbm(nh_nb, nw_nb, 14, 20, 3, seed=3001)
    nb_rgb = np.array([0.942, 0.916, 0.855], dtype=np.float32)[None, None, :] + (nb_n[:, :, None] - 0.5) * 0.045
    # Central stitched notebook gutter shading
    gx_nb = np.abs(np.linspace(-1.0, 1.0, nw_nb, dtype=np.float32))[None, :]
    gutter = np.exp(-((gx_nb / 0.075) ** 2))
    nb_rgb *= (1.0 - gutter[:, :, None] * 0.30)
    nb_img = Image.fromarray(np.clip(nb_rgb * 255, 0, 255).astype(np.uint8), mode="RGB")
    ndraw = ImageDraw.Draw(nb_img)

    # Faint notebook ruling on left page + field bio-ECLSS notes + pH/compost mini-chart
    for ly_r in range(84, nh_nb - 48, 34):
        ndraw.line([(46, ly_r), (nw_nb // 2 - 42, ly_r)], fill=(208, 200, 184), width=1)
    ndraw.text((52, 46), "SOL 42 · BRYUM LOG", fill=(42, 46, 56), font=f_lat_it)
    ndraw.text((346, 48), "共生土記録", fill=(58, 52, 46), font=f_jp_sm)
    notes = [
        "Core C3 pH: 6.38 (stable)",
        "Mycorrhizal hypha bridge OK",
        "RH 84% · 1W 3200K LED",
        "Regolith FeOx buffered w/",
        "composted azolla + basalt.",
        "Nodule leghemoglobin active!",
    ]
    for idx_n, line in enumerate(notes):
        ndraw.text((54, 92 + idx_n * 34), line, fill=(46, 44, 42), font=f_lat_sm)
    # Mini pH progression curve box on lower-left page
    ndraw.rectangle([58, 338, 430, 588], outline=(110, 102, 92), width=2)
    ndraw.text((70, 348), "Humus Carbon Index (Sol 1 -> 42)", fill=(68, 62, 54), font=f_lat_sm)
    curve_pts = [(84 + i * 32, 554 - int(155 * (1.0 - math.exp(-i * 0.34)))) for i in range(11)]
    ndraw.line(curve_pts, fill=(48, 96, 62), width=3)
    for pt in curve_pts[::2]:
        ndraw.ellipse([pt[0] - 4, pt[1] - 4, pt[0] + 4, pt[1] + 4], fill=(168, 52, 42))

    # Right page: quick expressive sumi-ink field sketch of a moss sprig + tiny vermilion check stamp!
    rcx_nb = nw_nb // 2 + 250
    ndraw.text((nw_nb // 2 + 48, 46), "Bryum Dome #2 · Sketch", fill=(48, 46, 42), font=f_lat_it)
    # Loose delicate ink moss shoot sketch
    ndraw.line([(rcx_nb - 14, 548), (rcx_nb - 8, 224)], fill=(38, 36, 36), width=4)
    for k in range(11):
        ky = 500 - k * 27
        side = -1.0 if k % 2 == 0 else 1.0
        draw_leaflet(ndraw, rcx_nb - 10, ky, -math.pi * 0.5 + side * 0.72, 74 - k * 2.5, 26, (152, 178, 128))
    # Arching spore stalk sketch
    ndraw.line([(rcx_nb - 8, 224), (rcx_nb + 24, 148), (rcx_nb + 62, 134), (rcx_nb + 88, 158)], fill=(86, 56, 42), width=3)
    draw_leaflet(ndraw, rcx_nb + 88, 158, 0.75, 42, 20, (164, 128, 86))
    # Tiny red stamp mark in bottom corner of right page
    ndraw.rectangle([nw_nb - 96, nh_nb - 92, nw_nb - 54, nh_nb - 50], fill=(176, 42, 36))
    ndraw.text((nw_nb - 87, nh_nb - 84), "済", fill=(242, 234, 218), font=f_jp_sm)

    art_alb[ny0:ny1, nx0:nx1] = np.asarray(nb_img, dtype=np.float32) / 255.0
    art_hgt[ny0:ny1, nx0:nx1] = 0.50 + (nb_n - 0.5) * 0.12 - gutter * 0.18
    art_ao[ny0:ny1, nx0:nx1] = np.clip(0.96 - gutter * 0.28, 0.62, 1.0)
    art_rgh[ny0:ny1, nx0:nx1] = 0.86

    # --- 1D. BOTTOM-RIGHT (u: 0.50..1.00, v: 0.00..0.28 -> 1024 x 573): 4 KRAFT SEED PACKETS ---
    sx0, sy0, sx1, sy1 = uv_box(0.50, 0.00, 1.00, 0.28, W, H)
    sw_sd, sh_sd = sx1 - sx0, sy1 - sy0
    kr_n = fbm(sh_sd, sw_sd, 16, 28, 3, seed=4001)
    kr_rgb = np.array([0.765, 0.648, 0.478], dtype=np.float32)[None, None, :] + (kr_n[:, :, None] - 0.5) * 0.085
    sd_img = Image.fromarray(np.clip(kr_rgb * 255, 0, 255).astype(np.uint8), mode="RGB")
    sdraw = ImageDraw.Draw(sd_img)

    packets = [
        ("BRYUM", "Spore Mix", "蘚類胞子", (52, 98, 62)),
        ("TRIFOLIUM", "White Clover", "白詰草", (42, 74, 112)),
        ("SOY-04", "Nod. Legume", "共生大豆", (134, 68, 44)),
        ("AZOLLA", "N-Fix Fern", "満江紅", (62, 108, 92)),
    ]
    cw_p = sw_sd // 4
    f_pk_t = load_font(["georgiab.ttf", "timesbd.ttf"], 28)
    f_pk_s = load_font(["georgiai.ttf", "timesi.ttf"], 20)
    for pi, (title, sub, jp_lbl, col_band) in enumerate(packets):
        ox = pi * cw_p
        # Cream printed label pasted neatly onto unbleached kraft envelope
        sdraw.rectangle([ox + 16, 48, ox + cw_p - 16, sh_sd - 28], fill=(238, 229, 208), outline=(72, 58, 44), width=2)
        sdraw.rectangle([ox + 16, 48, ox + cw_p - 16, 118], fill=col_band)
        sdraw.text((ox + 28, 68), title, fill=(244, 240, 232), font=f_pk_t)
        sdraw.text((ox + 28, 134), sub, fill=(46, 42, 38), font=f_pk_s)
        sdraw.text((ox + 28, 166), jp_lbl, fill=col_band, font=f_jp_sm)
        # Botanical stamp medallion inside label
        mcx, mcy = ox + cw_p // 2, 340
        sdraw.ellipse([mcx - 66, mcy - 66, mcx + 66, mcy + 66], outline=col_band, width=3)
        draw_leaflet(sdraw, mcx, mcy + 36, -math.pi * 0.5, 76, 30, col_band)
        draw_leaflet(sdraw, mcx, mcy + 16, -math.pi * 0.5 - 0.65, 52, 22, col_band)
        draw_leaflet(sdraw, mcx, mcy + 16, -math.pi * 0.5 + 0.65, 52, 22, col_band)
        sdraw.text((ox + 34, sh_sd - 76), "ARCADIA BIO-VAULT", fill=(96, 86, 72), font=f_lat_sm)
        # Top envelope fold crease line
        sdraw.line([(ox + 4, 30), (ox + cw_p - 4, 30)], fill=(122, 96, 68), width=2)

    art_alb[sy0:sy1, sx0:sx1] = np.asarray(sd_img, dtype=np.float32) / 255.0
    art_hgt[sy0:sy1, sx0:sx1] = 0.50 + (kr_n - 0.5) * 0.16
    art_rgh[sy0:sy1, sx0:sx1] = 0.88

    art_nrm = height_to_normal_gl(art_hgt, strength=2.6)
    art_orm = np.stack((art_ao, art_rgh, art_met), axis=-1)
    save_rgb(art_alb, "keiko_artwork_alb.png")
    save_rgb(art_orm, "keiko_artwork_orm.png")
    save_rgb(art_nrm, "keiko_artwork_nrm.png")

    # =======================================================================
    # TEXTURE 2: Mat_Keiko_WoodAndCraft_2K (2048 x 2048 — Walnut, Bamboo, Cork, Stoneware, Slate, Tea, Sashiko Indigo)
    # =======================================================================
    print("  [2/5] Synthesizing Mat_Keiko_WoodAndCraft_2K (Walnut, Woven Bamboo, Stoneware, Slate, Sashiko Indigo)...")
    wc_alb = np.full((2048, 2048, 3), 0.4, dtype=np.float32)
    wc_hgt = np.full((2048, 2048), 0.5, dtype=np.float32)
    wc_rgh = np.full((2048, 2048), 0.5, dtype=np.float32)
    wc_met = np.full((2048, 2048), 0.0, dtype=np.float32)
    wc_ao = np.full((2048, 2048), 0.95, dtype=np.float32)

    # --- Q1 Top-Left (u: 0.0..0.5, v: 0.5..1.0 -> [0:1024, 0:1024]): DARK LACQUERED WALNUT / URUSHI WOOD ---
    q = 1024
    wn_x = fbm(q, q, 6, 48, 4, seed=5001)
    wn_p = tile_noise(q, q, 24, 256, seed=5002)
    yy_w, xx_w = np.mgrid[0:q, 0:q].astype(np.float32)
    rings = np.sin((xx_w / q * 18.0 + wn_x * 4.2) * math.pi * 2.0) * 0.5 + 0.5
    walnut_base = np.array([0.165, 0.102, 0.072], dtype=np.float32)[None, None, :]
    walnut_hi = np.array([0.295, 0.188, 0.128], dtype=np.float32)[None, None, :]
    walnut_rgb = walnut_base * (1.0 - rings[:, :, None] * 0.65) + walnut_hi * (rings[:, :, None] * 0.65)
    walnut_rgb -= (1.0 - wn_p[:, :, None]) * 0.032
    wc_alb[0:1024, 0:1024] = walnut_rgb
    wc_hgt[0:1024, 0:1024] = 0.50 + (rings - 0.5) * 0.14 - (1.0 - wn_p) * 0.12
    wc_rgh[0:1024, 0:1024] = np.clip(0.30 + (1.0 - rings) * 0.10 + (1.0 - wn_p) * 0.08, 0.22, 0.48)

    # --- Q2 Top-Right (u: 0.5..1.0, v: 0.5..1.0 -> [0:1024, 1024:2048]) ---
    # Top half [0:512, 1024:2048] (v: 0.75..1.0): WOVEN BAMBOO BASKETRY!
    bh_b, bw_b = 512, 1024
    yy_b, xx_b = np.mgrid[0:bh_b, 0:bw_b].astype(np.float32)
    cell = 32.0
    ix_b = np.floor(xx_b / cell).astype(np.int32)
    iy_b = np.floor(yy_b / cell).astype(np.int32)
    fx_b = (xx_b % cell) / cell
    fy_b = (yy_b % cell) / cell
    over_h = ((ix_b + iy_b) % 2) == 0  # plain basket weave over-under!
    # Arch profile along the splint & tight rounded gap between splints
    arch_h = np.sin(fx_b * math.pi) * np.clip(1.0 - ((fy_b - 0.5) * 2.15) ** 6, 0.0, 1.0)
    arch_v = np.sin(fy_b * math.pi) * np.clip(1.0 - ((fx_b - 0.5) * 2.15) ** 6, 0.0, 1.0)
    weave_h = np.where(over_h, 0.35 + 0.65 * arch_h, 0.35 + 0.65 * arch_v)
    gap_mask = np.where(over_h, np.clip(1.0 - ((fy_b - 0.5) * 2.15) ** 6, 0.0, 1.0), np.clip(1.0 - ((fx_b - 0.5) * 2.15) ** 6, 0.0, 1.0))
    b_fib_h = tile_noise(bh_b, bw_b, 128, 16, seed=5101)
    b_fib_v = tile_noise(bh_b, bw_b, 16, 128, seed=5102)
    b_fib = np.where(over_h, b_fib_h, b_fib_v)
    b_var = tile_noise(bh_b, bw_b, 16, 32, seed=5103)
    bamb_lt = np.array([0.74, 0.59, 0.36], dtype=np.float32)[None, None, :]
    bamb_dk = np.array([0.46, 0.34, 0.19], dtype=np.float32)[None, None, :]
    weave_rgb = bamb_dk * (1.0 - weave_h[:, :, None]) + bamb_lt * weave_h[:, :, None]
    weave_rgb += (b_fib[:, :, None] - 0.5) * 0.07 + (b_var[:, :, None] - 0.5) * 0.08
    weave_rgb *= (0.42 + 0.58 * gap_mask[:, :, None])
    wc_alb[0:512, 1024:2048] = weave_rgb
    wc_hgt[0:512, 1024:2048] = weave_h * gap_mask
    wc_ao[0:512, 1024:2048] = np.clip(0.45 + 0.55 * weave_h * gap_mask, 0.38, 1.0)
    wc_rgh[0:512, 1024:2048] = np.clip(0.56 - weave_h * 0.12 + (1.0 - gap_mask) * 0.25, 0.40, 0.90)

    # Bottom-left of Q2 [512:1024, 1024:1536] (u: 0.50..0.75, v: 0.50..0.75): NATURAL CULM BAMBOO
    culm_n = tile_noise(512, 512, 8, 192, seed=5201)
    culm_m = fbm(512, 512, 6, 12, 3, seed=5202)
    culm_rgb = np.array([0.76, 0.63, 0.39], dtype=np.float32)[None, None, :] + (culm_n[:, :, None] - 0.5) * 0.09 + (culm_m[:, :, None] - 0.5) * 0.08
    # Subtle bamboo node ring across middle
    ny_c = np.abs(np.linspace(-1.0, 1.0, 512, dtype=np.float32))[:, None]
    node_band = np.exp(-((ny_c / 0.045) ** 2))
    culm_rgb *= (1.0 - node_band[:, :, None] * 0.22)
    wc_alb[512:1024, 1024:1536] = culm_rgb
    wc_hgt[512:1024, 1024:1536] = 0.50 + (culm_n - 0.5) * 0.14 + node_band * 0.22
    wc_rgh[512:1024, 1024:1536] = 0.36

    # Bottom-right of Q2 [512:1024, 1536:2048] (u: 0.75..1.00, v: 0.50..0.75): NATURAL CELLULAR CORK
    ck_a = fbm(512, 512, 24, 24, 4, seed=5301)
    ck_p = tile_noise(512, 512, 96, 96, seed=5302)
    pores = (ck_p < 0.22).astype(np.float32)
    cork_rgb = np.array([0.65, 0.49, 0.32], dtype=np.float32)[None, None, :] + (ck_a[:, :, None] - 0.5) * 0.14 - pores[:, :, None] * 0.22
    wc_alb[512:1024, 1536:2048] = cork_rgb
    wc_hgt[512:1024, 1536:2048] = 0.56 + (ck_a - 0.5) * 0.20 - pores * 0.36
    wc_rgh[512:1024, 1536:2048] = 0.86
    wc_ao[512:1024, 1536:2048] = 0.94 - pores * 0.28

    # --- Q3 Bottom-Left (u: 0.0..0.5, v: 0.0..0.5 -> [1024:2048, 0:1024]) ---
    # Top-left [1024:1536, 0:512] (u: 0.00..0.25, v: 0.25..0.50): HAND-THROWN STONEWARE YUNOMI GLAZE
    st_m = fbm(512, 512, 10, 10, 4, seed=5401)
    st_sp = tile_noise(512, 512, 128, 128, seed=5402)
    yy_st = np.linspace(0.0, 1.0, 512, dtype=np.float32)[:, None]
    throw_ribs = np.sin(yy_st * 22.0 * math.pi * 2.0) * 0.5 + 0.5
    # Warm celadon-ash upper glaze dripping subtly toward unglazed iron-speckled clay foot at bottom!
    glaze_top = np.array([0.46, 0.51, 0.46], dtype=np.float32)[None, None, :]
    clay_bot = np.array([0.36, 0.30, 0.25], dtype=np.float32)[None, None, :]
    drip_t = np.clip((yy_st - 0.72 + (st_m - 0.5) * 0.14) / 0.14, 0.0, 1.0)
    st_rgb = glaze_top * (1.0 - drip_t[:, :, None]) + clay_bot * drip_t[:, :, None]
    st_rgb += (st_m[:, :, None] - 0.5) * 0.09
    specks = (st_sp > 0.91).astype(np.float32)
    st_rgb = st_rgb * (1.0 - specks[:, :, None] * 0.55) + np.array([0.16, 0.12, 0.10], dtype=np.float32)[None, None, :] * (specks[:, :, None] * 0.55)
    wc_alb[1024:1536, 0:512] = st_rgb
    wc_hgt[1024:1536, 0:512] = 0.50 + (throw_ribs - 0.5) * 0.22 + (st_m - 0.5) * 0.10
    wc_rgh[1024:1536, 0:512] = np.clip(0.28 + drip_t * 0.46 + (st_m - 0.5) * 0.08, 0.20, 0.85)

    # Top-right [1024:1536, 512:1024] (u: 0.25..0.50, v: 0.25..0.50): OGATSU SLATE INKSTONE + WET SUMI POOL
    sl_n = fbm(512, 512, 16, 16, 4, seed=5501)
    sl_rgb = np.array([0.115, 0.125, 0.142], dtype=np.float32)[None, None, :] + (sl_n[:, :, None] - 0.5) * 0.045
    # Right strip (x >= 352 -> u in [0.422..0.50]): Glossy wet liquid sumi ink reservoir!
    wet_mask = np.zeros((512, 512), dtype=np.float32)
    wet_mask[:, 340:] = 1.0
    sl_rgb = sl_rgb * (1.0 - wet_mask[:, :, None]) + np.array([0.022, 0.024, 0.030], dtype=np.float32)[None, None, :] * wet_mask[:, :, None]
    wc_alb[1024:1536, 512:1024] = sl_rgb
    wc_hgt[1024:1536, 512:1024] = 0.50 + (sl_n - 0.5) * 0.18 * (1.0 - wet_mask)
    wc_rgh[1024:1536, 512:1024] = 0.46 * (1.0 - wet_mask) + 0.08 * wet_mask

    # Bottom-left [1536:2048, 0:512] (u: 0.00..0.25, v: 0.00..0.25): WARM SENCHA GREEN TEA LIQUID
    tea_n = fbm(512, 512, 14, 14, 3, seed=5601)
    tea_rgb = np.array([0.24, 0.36, 0.14], dtype=np.float32)[None, None, :] + (tea_n[:, :, None] - 0.5) * 0.07
    wc_alb[1536:2048, 0:512] = tea_rgb
    wc_hgt[1536:2048, 0:512] = 0.50 + (tea_n - 0.5) * 0.04
    wc_rgh[1536:2048, 0:512] = 0.10

    # Bottom-right [1536:2048, 512:1024] (u: 0.25..0.50, v: 0.00..0.25): OATMEAL LINEN / FOOTBED (left) + BRUSH HAIR TIP (right)
    ln_h = tile_noise(512, 256, 128, 32, seed=5701)
    ln_v = tile_noise(512, 256, 32, 128, seed=5702)
    linen_rgb = np.array([0.78, 0.73, 0.63], dtype=np.float32)[None, None, :] + ((ln_h + ln_v) * 0.5 - 0.5)[:, :, None] * 0.08
    wc_alb[1536:2048, 512:768] = linen_rgb
    wc_hgt[1536:2048, 512:768] = 0.50 + ((ln_h + ln_v) * 0.5 - 0.5) * 0.24
    wc_rgh[1536:2048, 512:768] = 0.86
    # Right half [1536:2048, 768:1024]: Calligraphy brush bristle tuft (white cream base -> dark ink-dipped tip at top v!)
    br_fib = tile_noise(512, 256, 8, 180, seed=5703)
    vy_br = np.linspace(0.0, 1.0, 512, dtype=np.float32)[:, None]  # 0=top (tip, v=0.25), 1=bottom (ferrule, v=0.0)
    dip = np.clip((0.52 - vy_br) / 0.24, 0.0, 1.0)
    hair_w = np.array([0.88, 0.85, 0.78], dtype=np.float32)[None, None, :]
    hair_ink = np.array([0.05, 0.05, 0.06], dtype=np.float32)[None, None, :]
    br_rgb = hair_w * (1.0 - dip[:, :, None]) + hair_ink * dip[:, :, None] + (br_fib[:, :, None] - 0.5) * 0.06
    wc_alb[1536:2048, 768:1024] = br_rgb
    wc_hgt[1536:2048, 768:1024] = 0.50 + (br_fib - 0.5) * 0.26
    wc_rgh[1536:2048, 768:1024] = 0.74 * (1.0 - dip) + 0.18 * dip

    # --- Q4 Bottom-Right (u: 0.5..1.0, v: 0.0..0.5 -> [1024:2048, 1024:2048]): INDIGO SASHIKO STITCHED LINEN ---
    sl_h = tile_noise(1024, 1024, 256, 48, seed=5801)
    sl_v = tile_noise(1024, 1024, 48, 256, seed=5802)
    sl_m = fbm(1024, 1024, 10, 10, 3, seed=5803)
    # Deep traditional Aizome Japanese indigo dyed linen
    ind_base = np.array([0.115, 0.172, 0.295], dtype=np.float32)[None, None, :]
    ind_rgb = ind_base + ((sl_h + sl_v) * 0.5 - 0.5)[:, :, None] * 0.055 + (sl_m[:, :, None] - 0.5) * 0.045
    ind_hgt = 0.50 + ((sl_h + sl_v) * 0.5 - 0.5) * 0.22

    # Crisp cream-white Japanese Sashiko geometric running-stitch crosses (Jūji-tsunagi / Plus-grid!)
    sash_img = Image.new("L", (1024, 1024), 0)
    ssdraw = ImageDraw.Draw(sash_img)
    step_s = 64
    for gy in range(0, 1024, step_s):
        for gx in range(0, 1024, step_s):
            # Horizontal dash centered on intersection + vertical dash centered on intersection -> classic Sashiko cross!
            ssdraw.line([(gx - 15, gy), (gx + 15, gy)], fill=255, width=4)
            ssdraw.line([(gx, gy - 15), (gx, gy + 15)], fill=255, width=4)
            # Offset secondary stitch at mid-cell for lush traditional Sashiko density
            mx, my = gx + step_s // 2, gy + step_s // 2
            ssdraw.line([(mx - 12, my), (mx + 12, my)], fill=235, width=3)
            ssdraw.line([(mx, my - 12), (mx, my + 12)], fill=235, width=3)
    sash_mask = np.asarray(sash_img.filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32) / 255.0
    thread_col = np.array([0.92, 0.90, 0.84], dtype=np.float32)[None, None, :]
    ind_rgb = ind_rgb * (1.0 - sash_mask[:, :, None]) + thread_col * sash_mask[:, :, None]
    ind_hgt = np.clip(ind_hgt + sash_mask * 0.36, 0.0, 1.0)

    wc_alb[1024:2048, 1024:2048] = ind_rgb
    wc_hgt[1024:2048, 1024:2048] = ind_hgt
    wc_rgh[1024:2048, 1024:2048] = 0.85
    wc_ao[1024:2048, 1024:2048] = np.clip(0.95 - np.abs(sash_mask - 0.35) * 0.08, 0.84, 1.0)

    wc_nrm = height_to_normal_gl(wc_hgt, strength=3.0)
    wc_orm = np.stack((wc_ao, wc_rgh, wc_met), axis=-1)
    save_rgb(wc_alb, "keiko_woodcraft_alb.png")
    save_rgb(wc_orm, "keiko_woodcraft_orm.png")
    save_rgb(wc_nrm, "keiko_woodcraft_nrm.png")

    # =======================================================================
    # TEXTURE 3: Mat_Keiko_LivingBio_2K (1024 x 1024 — Bryum Moss, Basalt Pebbles, 3 Soil Horizons, Substrate)
    # =======================================================================
    print("  [3/5] Synthesizing Mat_Keiko_LivingBio_2K (Bryum Emerald Moss, Wet Basalt, 3-Stage Martian Soil Cores)...")
    bio_alb = np.full((1024, 1024, 3), 0.3, dtype=np.float32)
    bio_hgt = np.full((1024, 1024), 0.5, dtype=np.float32)
    bio_rgh = np.full((1024, 1024), 0.78, dtype=np.float32)
    bio_met = np.full((1024, 1024), 0.0, dtype=np.float32)
    bio_ao = np.full((1024, 1024), 0.94, dtype=np.float32)

    # Top-Left [0:512, 0:512] (u: 0.0..0.5, v: 0.5..1.0): LIVING BRYUM EMERALD MOSS
    ms_macro = fbm(512, 512, 10, 10, 4, seed=6001)
    ms_tuft = fbm(512, 512, 48, 48, 3, seed=6002)
    ms_tip = tile_noise(512, 512, 160, 160, seed=6003)
    moss_dk = np.array([0.085, 0.255, 0.088], dtype=np.float32)[None, None, :]
    moss_md = np.array([0.190, 0.485, 0.145], dtype=np.float32)[None, None, :]
    moss_hi = np.array([0.410, 0.720, 0.230], dtype=np.float32)[None, None, :]
    m_mix = np.clip(ms_macro * 0.55 + ms_tuft * 0.45, 0.0, 1.0)
    tip_hi = np.clip((ms_tip * ms_tuft - 0.26) * 2.6, 0.0, 1.0)
    moss_rgb = moss_dk * (1.0 - m_mix[:, :, None]) + moss_md * m_mix[:, :, None]
    moss_rgb = moss_rgb * (1.0 - tip_hi[:, :, None]) + moss_hi * tip_hi[:, :, None]
    bio_alb[0:512, 0:512] = moss_rgb
    bio_hgt[0:512, 0:512] = np.clip(ms_tuft * 0.65 + ms_tip * 0.35, 0.0, 1.0)
    bio_rgh[0:512, 0:512] = np.clip(0.84 - tip_hi * 0.22, 0.58, 0.88)
    bio_ao[0:512, 0:512] = np.clip(0.62 + m_mix * 0.38, 0.55, 1.0)

    # Top-Right [0:512, 512:1024] (u: 0.5..1.0, v: 0.5..1.0): DARK WET BASALT DRAINAGE PEBBLES
    bs_n = fbm(512, 512, 18, 18, 4, seed=6101)
    bs_f = tile_noise(512, 512, 96, 96, seed=6102)
    bs_rgb = np.array([0.115, 0.112, 0.118], dtype=np.float32)[None, None, :] + (bs_n[:, :, None] - 0.5) * 0.08 + (bs_f[:, :, None] - 0.5) * 0.04
    # Tiny warm rusty regolith flecks on basalt cobbles
    rust_fl = (bs_f > 0.88).astype(np.float32)
    bs_rgb = bs_rgb * (1.0 - rust_fl[:, :, None] * 0.35) + np.array([0.36, 0.20, 0.13], dtype=np.float32)[None, None, :] * (rust_fl[:, :, None] * 0.35)
    bio_alb[0:512, 512:1024] = bs_rgb
    bio_hgt[0:512, 512:1024] = np.clip(0.5 + (bs_n - 0.5) * 0.45 + (bs_f - 0.5) * 0.22, 0.0, 1.0)
    bio_rgh[0:512, 512:1024] = np.clip(0.32 + bs_n * 0.16, 0.24, 0.55)

    # Bottom-Left [512:1024, 0:512] (u: 0.0..0.5, v: 0.0..0.5): 3 PROGRESSIVE MARTIAN SOIL HORIZON CORES!
    # In PIL rows 512..1024: row 512 is TOP of vial (v = 0.50), row 1024 is BOTTOM of vial (v = 0.00)!
    # Column 1 [0:170]: Raw Arcadia Regolith | Column 2 [170:341]: Transitional Bio-Compost | Column 3 [341:512]: Mature Living Soil
    sh_s, sw_s = 512, 512
    v_top_to_bot = np.linspace(1.0, 0.0, sh_s, dtype=np.float32)[:, None]  # 1.0 at top of cylinder, 0.0 at bottom!
    sn_grain = tile_noise(sh_s, sw_s, 160, 160, seed=6201)
    sn_strata = fbm(sh_s, sw_s, 28, 6, 3, seed=6202)
    sn_clump = fbm(sh_s, sw_s, 24, 24, 4, seed=6203)

    # Core 1: Raw rusty ochre-terracotta Martian Arcadia regolith + sedimentary silt bands + dark basalt grit
    c1_w = 171
    reg_a = np.array([0.54, 0.285, 0.175], dtype=np.float32)[None, None, :]
    reg_b = np.array([0.41, 0.205, 0.130], dtype=np.float32)[None, None, :]
    band1 = np.sin(v_top_to_bot * 24.0 + sn_strata[:, :c1_w] * 3.0) * 0.5 + 0.5
    c1_rgb = reg_b * (1.0 - band1[:, :, None]) + reg_a * band1[:, :, None] + (sn_grain[:, :c1_w, None] - 0.5) * 0.10
    grit1 = (sn_grain[:, :c1_w] < 0.12).astype(np.float32)
    c1_rgb *= (1.0 - grit1[:, :, None] * 0.45)

    # Core 2: Transitional Bio-Compost Horizon (bottom 35% Mars regolith -> mid marbled mycelium -> top crumbly brown compost!)
    c2_w = 171
    s2 = sn_clump[:, c1_w:c1_w + c2_w]
    g2 = sn_grain[:, c1_w:c1_w + c2_w]
    t_comp = np.clip((v_top_to_bot - 0.30 + (s2 - 0.5) * 0.18) / 0.34, 0.0, 1.0)
    comp_col = np.array([0.275, 0.182, 0.118], dtype=np.float32)[None, None, :]
    reg2_col = np.array([0.49, 0.255, 0.155], dtype=np.float32)[None, None, :]
    c2_rgb = reg2_col * (1.0 - t_comp[:, :, None]) + comp_col * t_comp[:, :, None] + (g2[:, :, None] - 0.5) * 0.09
    # Pale fungal mycelium wisps across mid transition zone
    myc = ((np.abs(v_top_to_bot - 0.52) < 0.22) & (s2 > 0.64) & (g2 > 0.58)).astype(np.float32)
    c2_rgb = c2_rgb * (1.0 - myc[:, :, None] * 0.55) + np.array([0.78, 0.74, 0.64], dtype=np.float32)[None, None, :] * (myc[:, :, None] * 0.55)

    # Core 3: Mature Dark Living Soil (bottom dark basaltic base -> rich deep espresso-black microbial humus + fine pale rootlets!)
    c3_w = sw_s - c1_w - c2_w
    s3 = sn_clump[:, c1_w + c2_w:]
    g3 = sn_grain[:, c1_w + c2_w:]
    t_humus = np.clip((v_top_to_bot - 0.22 + (s3 - 0.5) * 0.15) / 0.26, 0.0, 1.0)
    sub3_col = np.array([0.28, 0.19, 0.135], dtype=np.float32)[None, None, :]
    humus_col = np.array([0.115, 0.088, 0.068], dtype=np.float32)[None, None, :]
    c3_rgb = sub3_col * (1.0 - t_humus[:, :, None]) + humus_col * t_humus[:, :, None] + (g3[:, :, None] - 0.5) * 0.065
    # Fine pale vertical branching living rootlets descending from top humus horizon + emerald crown biofilm!
    top_bio = np.clip((v_top_to_bot - 0.91) / 0.09, 0.0, 1.0)
    c3_rgb = c3_rgb * (1.0 - top_bio[:, :, None] * 0.65) + np.array([0.16, 0.36, 0.14], dtype=np.float32)[None, None, :] * (top_bio[:, :, None] * 0.65)
    root_img = Image.new("L", (c3_w, sh_s), 0)
    r3draw = ImageDraw.Draw(root_img)
    r3rng = np.random.default_rng(6299)
    for _ in range(28):
        rx0 = float(r3rng.uniform(8, c3_w - 8))
        ry0 = float(r3rng.uniform(24, 96))
        pts_r = [(rx0, ry0)]
        cx_r, cy_r = rx0, ry0
        for _seg in range(int(r3rng.integers(5, 11))):
            cx_r += float(r3rng.uniform(-9, 9))
            cy_r += float(r3rng.uniform(16, 34))
            pts_r.append((cx_r, cy_r))
            if r3rng.random() < 0.45:
                r3draw.line([(cx_r, cy_r), (cx_r + float(r3rng.uniform(-14, 14)), cy_r + float(r3rng.uniform(10, 22)))], fill=175, width=1)
        r3draw.line(pts_r, fill=215, width=1)
    rootlet = np.asarray(root_img.filter(ImageFilter.GaussianBlur(0.5)), dtype=np.float32) / 255.0
    c3_rgb = c3_rgb * (1.0 - rootlet[:, :, None] * 0.58) + np.array([0.74, 0.67, 0.50], dtype=np.float32)[None, None, :] * (rootlet[:, :, None] * 0.58)

    cores_rgb = np.concatenate([c1_rgb, c2_rgb, c3_rgb], axis=1)
    bio_alb[512:1024, 0:512] = cores_rgb
    bio_hgt[512:1024, 0:512] = np.clip(0.5 + (sn_clump - 0.5) * 0.45 + (sn_grain - 0.5) * 0.25, 0.0, 1.0)
    bio_rgh[512:1024, 0:171] = 0.90
    bio_rgh[512:1024, 171:342] = 0.80
    bio_rgh[512:1024, 342:512] = 0.66

    # Bottom-Right [512:1024, 512:1024] (u: 0.5..1.0, v: 0.0..0.5): DAMP TERRARIUM REGOLITH-COMPOST SUBSTRATE
    sub_n = fbm(512, 512, 22, 22, 4, seed=6301)
    sub_g = tile_noise(512, 512, 128, 128, seed=6302)
    sub_rgb = np.array([0.145, 0.105, 0.082], dtype=np.float32)[None, None, :] + (sub_n[:, :, None] - 0.5) * 0.08 + (sub_g[:, :, None] - 0.5) * 0.05
    # Tiny Martian red mineral flecks + pale rootlet bits
    mars_fl = (sub_g > 0.88).astype(np.float32)
    sub_rgb = sub_rgb * (1.0 - mars_fl[:, :, None] * 0.5) + np.array([0.48, 0.24, 0.14], dtype=np.float32)[None, None, :] * (mars_fl[:, :, None] * 0.5)
    bio_alb[512:1024, 512:1024] = sub_rgb
    bio_hgt[512:1024, 512:1024] = np.clip(0.5 + (sub_n - 0.5) * 0.48 + (sub_g - 0.5) * 0.26, 0.0, 1.0)
    bio_rgh[512:1024, 512:1024] = 0.72

    bio_nrm = height_to_normal_gl(bio_hgt, strength=3.4)
    bio_orm = np.stack((bio_ao, bio_rgh, bio_met), axis=-1)
    save_rgb(bio_alb, "keiko_livingbio_alb.png")
    save_rgb(bio_orm, "keiko_livingbio_orm.png")
    save_rgb(bio_nrm, "keiko_livingbio_nrm.png")

    # =======================================================================
    # TEXTURE 4: Mat_Keiko_BorosilicateGlass (512 x 512 RGBA — Clear Dome + Etched mL Graduations!)
    # =======================================================================
    print("  [4/5] Synthesizing Mat_Keiko_BorosilicateGlass (Clear Borosilicate + Etched mL Lab Graduations)...")
    gw, gh = 512, 512
    gl_rgba = np.zeros((gh, gw, 4), dtype=np.float32)
    # Cool Schott/Pyrex borosilicate glass tint
    gl_rgba[:, :, 0] = 0.88
    gl_rgba[:, :, 1] = 0.96
    gl_rgba[:, :, 2] = 0.95
    gl_rgba[:, :, 3] = 0.16

    # Left half (u: 0.0..0.5 -> Terrarium dome): crystal-clear borosilicate with subtle thickened rim & fine micro-dew
    vy_g = np.linspace(1.0, 0.0, gh, dtype=np.float32)[:, None]  # 1 at top, 0 at bottom
    dew_n = tile_noise(gh, 256, 96, 96, seed=7001)
    base_thick = np.exp(-((vy_g / 0.07) ** 2)) * 0.15
    top_lip = np.exp(-(((1.0 - vy_g) / 0.05) ** 2)) * 0.13
    mist = np.clip((0.28 - vy_g) / 0.28, 0.0, 1.0) * (dew_n > 0.80).astype(np.float32) * 0.05
    gl_rgba[:, :256, 3] = np.clip(0.11 + base_thick + top_lip + mist, 0.10, 0.28)

    # Right half (u: 0.5..1.0 -> Graduated Soil-Core Cylinders): crisp white enamel volumetric mL graduations!
    gl_rgba[:, 256:, 3] = np.clip(0.11 + base_thick * 0.85 + top_lip * 0.75, 0.10, 0.26)
    grad_img = Image.new("RGBA", (256, gh), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad_img)
    f_ml = load_font(["georgia.ttf", "YuGothM.ttc"], 16)
    # Center front of cylinder maps around u = 0.75 -> local x = 128
    # Draw crisp laboratory mL tick marks from 5 mL to 50 mL!
    for idx_t in range(1, 21):
        ty = int(gh - 72 - idx_t * 17.5)
        is_major = (idx_t % 4 == 0)
        tlen = 26 if is_major else 13
        gdraw.line([(114, ty), (114 + tlen, ty)], fill=(248, 250, 252, 225), width=2 if is_major else 1)
        if is_major:
            ml_val = (idx_t // 4) * 10
            gdraw.text((144, ty - 9), f"{ml_val}", fill=(248, 250, 252, 225), font=f_ml)
    gdraw.text((116, 48), "50 mL", fill=(245, 250, 252, 215), font=f_ml)
    gdraw.text((116, 68), "BORO 3.3", fill=(235, 245, 248, 175), font=load_font(["georgia.ttf"], 11))

    grad_arr = np.asarray(grad_img, dtype=np.float32) / 255.0
    ga = grad_arr[:, :, 3:4]
    gl_rgba[:, 256:, :3] = gl_rgba[:, 256:, :3] * (1.0 - ga) + grad_arr[:, :, :3] * ga
    gl_rgba[:, 256:, 3:4] = np.maximum(gl_rgba[:, 256:, 3:4], ga)
    save_rgba(gl_rgba, "keiko_glass_rgba.png")

    # =======================================================================
    # TEXTURE 5: Mat_Keiko_MachinedMetal (512 x 512 — Brushed Aluminum & Antique Brass)
    # =======================================================================
    print("  [5/5] Synthesizing Mat_Keiko_MachinedMetal (CNC Brushed Aluminum + Antique Brass)...")
    mw, mh = 512, 512
    br_lathe = tile_noise(mh, mw, 220, 12, seed=8001)
    br_macro = fbm(mh, mw, 8, 8, 3, seed=8002)
    m_alb = np.zeros((mh, mw, 3), dtype=np.float32)
    # Left half: Brushed 6061 Aluminum
    m_alb[:, :256] = np.array([0.74, 0.765, 0.795], dtype=np.float32)[None, None, :] + (br_lathe[:, :256, None] - 0.5) * 0.08 + (br_macro[:, :256, None] - 0.5) * 0.04
    # Right half: Satin Antique Brass
    m_alb[:, 256:] = np.array([0.81, 0.65, 0.34], dtype=np.float32)[None, None, :] + (br_lathe[:, 256:, None] - 0.5) * 0.09 + (br_macro[:, 256:, None] - 0.5) * 0.05
    m_hgt = 0.50 + (br_lathe - 0.5) * 0.24
    m_rgh = np.clip(0.36 + (br_lathe - 0.5) * 0.08 + (br_macro - 0.5) * 0.06, 0.28, 0.48)
    m_met = np.full((mh, mw), 0.86, dtype=np.float32)
    m_ao = np.full((mh, mw), 0.96, dtype=np.float32)
    m_nrm = height_to_normal_gl(m_hgt, strength=1.8)
    m_orm = np.stack((m_ao, m_rgh, m_met), axis=-1)
    save_rgb(m_alb, "keiko_metal_alb.png")
    save_rgb(m_orm, "keiko_metal_orm.png")
    save_rgb(m_nrm, "keiko_metal_nrm.png")

    print("[Keiko 2K Tex] Complete! All 5 texture suites written.")


# ===========================================================================
# PART 2: BLENDER 5.3.1 MUSEUM-GRADE 3D MODELER & GLB EXPORTER
# ===========================================================================

def build_blender_pack(tex_dir: str, out_glb: str) -> None:
    import bmesh
    import bpy
    import numpy as np
    from mathutils import Euler, Matrix, Vector

    # Auto-generate 2K textures via system Python (with PIL + NumPy) if any PNG is missing or --refresh-tex passed
    req_pngs = [
        "keiko_artwork_alb.png", "keiko_artwork_orm.png", "keiko_artwork_nrm.png",
        "keiko_woodcraft_alb.png", "keiko_woodcraft_orm.png", "keiko_woodcraft_nrm.png",
        "keiko_livingbio_alb.png", "keiko_livingbio_orm.png", "keiko_livingbio_nrm.png",
        "keiko_glass_rgba.png",
        "keiko_metal_alb.png", "keiko_metal_orm.png", "keiko_metal_nrm.png",
    ]
    if "--refresh-tex" in sys.argv or not all(os.path.exists(os.path.join(tex_dir, f)) for f in req_pngs):
        print("[Blender] Invoking system Python 2K PIL/NumPy texture synthesizer...")
        subprocess.run(
            ["py", os.path.abspath(__file__), "--generate-textures", tex_dir],
            check=True,
        )

    # Reset scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = scene.collection

    # -----------------------------------------------------------------------
    # GODOT <-> BLENDER COORDINATE MAPPING
    #   Godot (gx, gy, gz): +X Right, +Y Up, +Z Front/Toward viewer
    #   Blender (bx, by, bz) = (gx, -gz, gy)
    #   On glTF export (export_yup=True): Blender (bx, by, bz) -> Godot (bx, bz, -by) = (gx, gy, gz)!
    # -----------------------------------------------------------------------
    def gvec(gx: float, gy: float, gz: float) -> Vector:
        return Vector((float(gx), float(-gz), float(gy)))

    # -----------------------------------------------------------------------
    # BUILD ALL 6 PBR MATERIALS (<= 6 BUDGET!)
    # -----------------------------------------------------------------------
    def _load_packed_img(filename: str, colorspace: str = "sRGB") -> bpy.types.Image:
        path = os.path.join(tex_dir, filename)
        img = bpy.data.images.load(path, check_existing=False)
        img.colorspace_settings.name = colorspace
        img.pack()
        return img

    def _make_pbr_mat(name: str, alb_f: str, orm_f: str, nrm_f: str, nrm_str: float = 0.85) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        # Albedo
        t_alb = nt.nodes.new("ShaderNodeTexImage")
        t_alb.image = _load_packed_img(alb_f, "sRGB")
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

        # ORM (R=AO, G=Roughness, B=Metallic) — standard glTF ORM packing!
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = _load_packed_img(orm_f, "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        # glTF Occlusion hook via glTF Material Output node group
        ao_grp = bpy.data.node_groups.get("glTF Settings")
        if ao_grp is None:
            ao_grp = bpy.data.node_groups.new("glTF Settings", "ShaderNodeTree")
            ao_grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        ao_node = nt.nodes.new("ShaderNodeGroup")
        ao_node.node_tree = ao_grp
        nt.links.new(sep.outputs["Red"], ao_node.inputs["Occlusion"])

        # Tangent-space OpenGL Normal map
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.image = _load_packed_img(nrm_f, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = nrm_str
        nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    mat_art = _make_pbr_mat("Mat_Keiko_Artwork_2K", "keiko_artwork_alb.png", "keiko_artwork_orm.png", "keiko_artwork_nrm.png", 0.55)
    mat_wc = _make_pbr_mat("Mat_Keiko_WoodAndCraft_2K", "keiko_woodcraft_alb.png", "keiko_woodcraft_orm.png", "keiko_woodcraft_nrm.png", 0.90)
    mat_bio = _make_pbr_mat("Mat_Keiko_LivingBio_2K", "keiko_livingbio_alb.png", "keiko_livingbio_orm.png", "keiko_livingbio_nrm.png", 1.15)
    mat_metal = _make_pbr_mat("Mat_Keiko_MachinedMetal", "keiko_metal_alb.png", "keiko_metal_orm.png", "keiko_metal_nrm.png", 0.65)

    # Material 5: Borosilicate Lab Glass (BLEND alpha + crisp IOR 1.47 specular + etched mL markings!)
    mat_glass = bpy.data.materials.new(name="Mat_Keiko_BorosilicateGlass")
    mat_glass.blend_method = "BLEND"
    mat_glass.use_backface_culling = False
    gnt = mat_glass.node_tree
    gnt.nodes.clear()
    g_out = gnt.nodes.new("ShaderNodeOutputMaterial")
    g_bsdf = gnt.nodes.new("ShaderNodeBsdfPrincipled")
    g_bsdf.inputs["Roughness"].default_value = 0.055
    g_bsdf.inputs["Metallic"].default_value = 0.0
    g_bsdf.inputs["IOR"].default_value = 1.47
    if "Specular IOR Level" in g_bsdf.inputs:
        g_bsdf.inputs["Specular IOR Level"].default_value = 0.72
    t_gl = gnt.nodes.new("ShaderNodeTexImage")
    t_gl.image = _load_packed_img("keiko_glass_rgba.png", "sRGB")
    gnt.links.new(t_gl.outputs["Color"], g_bsdf.inputs["Base Color"])
    gnt.links.new(t_gl.outputs["Alpha"], g_bsdf.inputs["Alpha"])
    gnt.links.new(g_bsdf.outputs["BSDF"], g_out.inputs["Surface"])

    # Material 6: Soft Warm-White 1W Micro-LED Ring (Emissive, ZERO extra shadow lights!)
    mat_led = bpy.data.materials.new(name="Mat_Keiko_TerrariumLED")
    lnt = mat_led.node_tree
    lnt.nodes.clear()
    l_out = lnt.nodes.new("ShaderNodeOutputMaterial")
    l_bsdf = lnt.nodes.new("ShaderNodeBsdfPrincipled")
    l_bsdf.inputs["Base Color"].default_value = (0.98, 0.99, 0.93, 1.0)
    l_bsdf.inputs["Roughness"].default_value = 0.20
    l_bsdf.inputs["Emission Color"].default_value = (1.0, 0.96, 0.84, 1.0)
    l_bsdf.inputs["Emission Strength"].default_value = 4.2
    lnt.links.new(l_bsdf.outputs["BSDF"], l_out.inputs["Surface"])

    # -----------------------------------------------------------------------
    # BMESH CONSTRUCTION & CLEAN UV HELPERS
    # -----------------------------------------------------------------------
    def _ensure_uv(bm: bmesh.types.BMesh):
        return bm.loops.layers.uv.verify()

    def _map_box_uv(faces, uv_layer, u0: float, v0: float, u1: float, v1: float, scale: float = 3.0) -> None:
        du, dv = u1 - u0, v1 - v0
        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            pts = []
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    px, py = co.x, co.y
                elif ax >= ay:
                    px, py = co.y, co.z
                else:
                    px, py = co.x, co.z
                pts.append((px, py))
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            mnx, mxx = min(xs), max(xs)
            mny, mxy = min(ys), max(ys)
            rx = max(mxx - mnx, 1e-5)
            ry = max(mxy - mny, 1e-5)
            for loop, (px, py) in zip(f.loops, pts):
                lu = (px - mnx) / rx
                lv = (py - mny) / ry
                # Slight inset padding to avoid atlas seam bleed
                loop[uv_layer].uv = (u0 + (0.04 + 0.92 * lu) * du, v0 + (0.04 + 0.92 * lv) * dv)

    def _add_box(
        bm: bmesh.types.BMesh,
        center_g: Vector,
        size_g: tuple[float, float, float],
        uv_rect: tuple[float, float, float, float],
        mat_idx: int,
        bevel: float = 0.0,
        rot_g: Euler | None = None,
    ) -> list[bmesh.types.BMFace]:
        uv = _ensure_uv(bm)
        # Box in Blender space: size (sx, sz, sy)
        sx, sy, sz = size_g
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        mat_s = Matrix.Diagonal((sx, sz, sy, 1.0))
        bmesh.ops.transform(bm, matrix=mat_s, verts=verts)
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
            verts = list({v for e in edges for v in e.verts})
        # Collect all faces belonging to this box
        # Robust way: snapshot faces created by tracking face set before/after
        return []

    def add_prim_box(
        bm: bmesh.types.BMesh,
        center_g: tuple[float, float, float],
        size_g: tuple[float, float, float],
        uv_rect: tuple[float, float, float, float],
        mat_idx: int,
        bevel: float = 0.0,
        yaw_deg: float = 0.0,
        pitch_deg: float = 0.0,
        roll_deg: float = 0.0,
        smooth: bool = False,
    ) -> list[bmesh.types.BMFace]:
        uv = _ensure_uv(bm)
        before = set(bm.faces)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        sx, sy, sz = size_g
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sz, sy, 1.0)), verts=verts)
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        new_faces = [f for f in bm.faces if f not in before]
        new_verts = list({v for f in new_faces for v in f.verts})
        # Map UVs in local unrotated space first!
        bmesh.ops.recalc_face_normals(bm, faces=new_faces)
        for f in new_faces:
            f.material_index = mat_idx
            f.smooth = smooth
        _map_box_uv(new_faces, uv, *uv_rect)
        # Apply Godot rotation (pitch X, yaw Y -> Blender Z, roll Z -> Blender -Y) + translation
        rot_m = Euler((math.radians(pitch_deg), math.radians(-roll_deg), math.radians(yaw_deg)), "YXZ").to_matrix().to_4x4()
        xf = Matrix.Translation(gvec(*center_g)) @ rot_m
        bmesh.ops.transform(bm, matrix=xf, verts=new_verts)
        return new_faces

    def add_lathe(
        bm: bmesh.types.BMesh,
        profile_ry: list[tuple[float, float]],
        center_g: tuple[float, float, float],
        uv_rect: tuple[float, float, float, float],
        mat_idx: int,
        segs: int = 24,
        axis: str = "Y",  # "Y" (vertical in Godot) or "X" (horizontal along X, e.g., scroll rollers!)
        cap_bottom: bool = False,
        cap_top: bool = False,
        smooth: bool = True,
        yaw_deg: float = 0.0,
        tilt_x_deg: float = 0.0,
        tilt_z_deg: float = 0.0,
    ) -> list[bmesh.types.BMFace]:
        """Revolves (radius, height_along_axis) profile with clean cylindrical UVs (v=0 at profile[0], v=1 at profile[-1])."""
        uv = _ensure_uv(bm)
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        before = set(bm.faces)

        # Compute cumulative arc length for distortion-free V mapping
        arc = [0.0]
        for i in range(1, len(profile_ry)):
            dr = profile_ry[i][0] - profile_ry[i - 1][0]
            dy = profile_ry[i][1] - profile_ry[i - 1][1]
            arc.append(arc[-1] + math.hypot(dr, dy))
        tot_arc = max(arc[-1], 1e-6)

        rings = []
        for r, h in profile_ry:
            ring = []
            for s in range(segs):
                # Sweep cleanly LEFT (-X) -> FRONT (+Z) -> RIGHT (+X) so u=0.5 faces +Z front un-mirrored!
                ang = 1.5 * math.pi - (s / segs) * math.pi * 2.0
                ca, sa = math.cos(ang), math.sin(ang)
                if axis == "Y":
                    # Godot (r*cos, h, r*sin) -> Blender (r*cos, -r*sin, h)
                    co = Vector((r * ca, -r * sa, h))
                else:
                    # Axis along X (for scroll rollers): Godot (h, r*sin, r*cos) -> Blender (h, -r*cos, r*sin)
                    co = Vector((h, -r * ca, r * sa))
                ring.append(bm.verts.new(co))
            rings.append(ring)

        for ri in range(len(rings) - 1):
            va = v0 + (0.02 + 0.96 * (arc[ri] / tot_arc)) * dv
            vb = v0 + (0.02 + 0.96 * (arc[ri + 1] / tot_arc)) * dv
            for s in range(segs):
                sn = (s + 1) % segs
                ua = u0 + (0.01 + 0.98 * (s / segs)) * du
                ub = u0 + (0.01 + 0.98 * ((s + 1) / segs)) * du
                v_bl = rings[ri][s]
                v_br = rings[ri][sn]
                v_tr = rings[ri + 1][sn]
                v_tl = rings[ri + 1][s]
                try:
                    f = bm.faces.new((v_bl, v_br, v_tr, v_tl))
                    f.material_index = mat_idx
                    f.smooth = smooth
                    f.loops[0][uv].uv = (ua, va)
                    f.loops[1][uv].uv = (ub, va)
                    f.loops[2][uv].uv = (ub, vb)
                    f.loops[3][uv].uv = (ua, vb)
                except ValueError:
                    pass

        if cap_bottom and profile_ry[0][0] > 1e-5:
            try:
                f = bm.faces.new(list(reversed(rings[0])))
                f.material_index = mat_idx
                f.smooth = False
                for loop in f.loops:
                    loop[uv].uv = (u0 + 0.5 * du, v0 + 0.05 * dv)
            except ValueError:
                pass
        if cap_top and profile_ry[-1][0] > 1e-5:
            try:
                f = bm.faces.new(rings[-1])
                f.material_index = mat_idx
                f.smooth = False
                for loop in f.loops:
                    loop[uv].uv = (u0 + 0.5 * du, v0 + 0.95 * dv)
            except ValueError:
                pass

        new_faces = [f for f in bm.faces if f not in before]
        new_verts = list({v for f in new_faces for v in f.verts})
        bmesh.ops.recalc_face_normals(bm, faces=new_faces)

        rot_m = Euler((math.radians(tilt_x_deg), math.radians(-tilt_z_deg), math.radians(yaw_deg)), "YXZ").to_matrix().to_4x4()
        xf = Matrix.Translation(gvec(*center_g)) @ rot_m
        bmesh.ops.transform(bm, matrix=xf, verts=new_verts)
        return new_faces

    def add_tube_along_points(
        bm: bmesh.types.BMesh,
        pts_g: list[tuple[float, float, float]],
        radii: list[float],
        uv_rect: tuple[float, float, float, float],
        mat_idx: int,
        segs: int = 8,
        cap_ends: bool = True,
    ) -> list[bmesh.types.BMFace]:
        """Sweeps a smooth cylindrical tube along 3D Godot points (for silk cords, moss sporophyte stalks, etc.)."""
        uv = _ensure_uv(bm)
        u0, v0, u1, v1 = uv_rect
        du, dv = u1 - u0, v1 - v0
        before = set(bm.faces)
        pts_b = [gvec(*p) for p in pts_g]
        rings = []
        prev_n = Vector((0.0, 0.0, 1.0))
        for i, p in enumerate(pts_b):
            if i == 0:
                tang = (pts_b[1] - pts_b[0]).normalized()
            elif i == len(pts_b) - 1:
                tang = (pts_b[-1] - pts_b[-2]).normalized()
            else:
                tang = (pts_b[i + 1] - pts_b[i - 1]).normalized()
            if abs(tang.dot(prev_n)) > 0.94:
                ref = Vector((1.0, 0.0, 0.0)) if abs(tang.x) < 0.8 else Vector((0.0, 1.0, 0.0))
                n1 = tang.cross(ref).normalized()
            else:
                n1 = (prev_n - tang * prev_n.dot(tang)).normalized()
            n2 = tang.cross(n1).normalized()
            prev_n = n1
            r = radii[i]
            ring = []
            for s in range(segs):
                ang = (s / segs) * math.pi * 2.0
                v = bm.verts.new(p + (n1 * math.cos(ang) + n2 * math.sin(ang)) * r)
                ring.append(v)
            rings.append(ring)

        for i in range(len(rings) - 1):
            va = v0 + (0.04 + 0.92 * (i / max(1, len(rings) - 1))) * dv
            vb = v0 + (0.04 + 0.92 * ((i + 1) / max(1, len(rings) - 1))) * dv
            for s in range(segs):
                sn = (s + 1) % segs
                ua = u0 + (0.04 + 0.92 * (s / segs)) * du
                ub = u0 + (0.04 + 0.92 * ((s + 1) / segs)) * du
                try:
                    f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
                    f.material_index = mat_idx
                    f.smooth = True
                    f.loops[0][uv].uv = (ua, va)
                    f.loops[1][uv].uv = (ub, va)
                    f.loops[2][uv].uv = (ub, vb)
                    f.loops[3][uv].uv = (ua, vb)
                except ValueError:
                    pass
        if cap_ends and len(rings) >= 2:
            for cap_ring, rev in [(rings[0], True), (rings[-1], False)]:
                try:
                    f = bm.faces.new(list(reversed(cap_ring)) if rev else cap_ring)
                    f.material_index = mat_idx
                    for loop in f.loops:
                        loop[uv].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)
                except ValueError:
                    pass
        new_faces = [f for f in bm.faces if f not in before]
        bmesh.ops.recalc_face_normals(bm, faces=new_faces)
        return new_faces

    def finalize_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material], parent: bpy.types.Object | None = None) -> bpy.types.Object:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        return obj

    def make_empty(name: str) -> bpy.types.Object:
        e = bpy.data.objects.new(name, None)
        col.objects.link(e)
        return e

    # UV atlas shorthand rects (u0, v0, u1, v1)
    UV_SCROLL = (0.00, 0.00, 0.50, 1.00)
    UV_FUTAI = (0.02, 0.80, 0.11, 0.98)
    UV_BOT_L = (0.502, 0.622, 0.748, 0.998)
    UV_BOT_R = (0.752, 0.622, 0.998, 0.998)
    UV_NOTEBOOK = (0.502, 0.282, 0.998, 0.618)
    UV_SEEDS = [
        (0.502, 0.004, 0.623, 0.276),
        (0.627, 0.004, 0.748, 0.276),
        (0.752, 0.004, 0.873, 0.276),
        (0.877, 0.004, 0.998, 0.276),
    ]

    UV_WALNUT = (0.01, 0.51, 0.49, 0.99)
    UV_BAMBOO_WEAVE = (0.51, 0.76, 0.99, 0.99)
    UV_BAMBOO_CULM = (0.51, 0.51, 0.74, 0.74)
    UV_CORK = (0.76, 0.51, 0.99, 0.74)
    UV_STONEWARE = (0.01, 0.26, 0.24, 0.49)
    UV_SLATE = (0.26, 0.26, 0.41, 0.49)
    UV_WET_INK = (0.43, 0.26, 0.49, 0.49)
    UV_TEA = (0.01, 0.01, 0.24, 0.24)
    UV_LINEN_CREAM = (0.26, 0.01, 0.37, 0.24)
    UV_BRUSH_HAIR = (0.38, 0.01, 0.49, 0.24)
    UV_SASHIKO = (0.51, 0.01, 0.99, 0.49)

    UV_MOSS = (0.01, 0.51, 0.49, 0.99)
    UV_BASALT = (0.51, 0.51, 0.99, 0.99)
    UV_CORE_1 = (0.01, 0.01, 0.16, 0.49)
    UV_CORE_2 = (0.175, 0.01, 0.325, 0.49)
    UV_CORE_3 = (0.34, 0.01, 0.49, 0.49)
    UV_SUBSTRATE = (0.51, 0.01, 0.99, 0.49)

    UV_GLASS_DOME = (0.01, 0.01, 0.49, 0.99)
    UV_GLASS_VIAL = (0.505, 0.01, 0.995, 0.99)

    UV_ALUM = (0.02, 0.02, 0.48, 0.98)
    UV_BRASS = (0.52, 0.02, 0.98, 0.98)

    # =======================================================================
    # PROP 1: WallArt_South_ShodoScroll (0.46 x 0.80 m, local +Z faces room)
    #   Back touches z_godot = -0.018 (lavacrete wall is at -0.022 from wall_s_z)
    # =======================================================================
    print("[Blender] Sculpting 1/6: WallArt_South_ShodoScroll...")
    bm1 = bmesh.new()
    uv1 = _ensure_uv(bm1)
    mats1 = [mat_art, mat_wc, mat_metal]  # 0=art, 1=woodcraft, 2=metal

    # Sculpted gentle-drape kakejiku silk & washi body: W = 0.44 m, y in [-0.375, +0.295] (H = 0.67 m)
    # Above top bar (+0.295): braided silk V-cord rises to antique brass tack at y = +0.398!
    # Below bottom bar (-0.375): weighted lacquered roller cylinder radius 0.014 -> bottom at y = -0.398!
    # Exact total height: [-0.398, +0.402] = 0.800 m! Width of scroll body = 0.44 m, rollers = 0.49 m!
    sc_w = 0.44
    sc_y0, sc_y1 = -0.378, 0.295
    nx_g, ny_g = 4, 10
    front_grid = []
    back_grid = []
    for iy in range(ny_g + 1):
        ty = iy / ny_g
        gy = sc_y0 + ty * (sc_y1 - sc_y0)
        # Gentle organic gravity hang bow (flat at top/bottom bars, soft 3.5 mm swell in mid-hang!)
        bow = 0.0038 * math.sin(ty * math.pi)
        # Slight curl around bottom roller
        curl = 0.0032 * math.exp(-((ty / 0.14) ** 2))
        gz_f = -0.005 + bow + curl
        gz_b = gz_f - 0.0028
        frow, brow = [], []
        for ix in range(nx_g + 1):
            tx = ix / nx_g
            gx = (tx - 0.5) * sc_w
            # Tiny 1 mm vertical ripple along scroll width for tactile textile realism
            edge_cup = 0.0012 * ((tx - 0.5) * 2.0) ** 2
            frow.append(bm1.verts.new(gvec(gx, gy, gz_f - edge_cup)))
            brow.append(bm1.verts.new(gvec(gx, gy, gz_b - edge_cup)))
        front_grid.append(frow)
        back_grid.append(brow)

    u0s, v0s, u1s, v1s = UV_SCROLL
    for iy in range(ny_g):
        va = v0s + (iy / ny_g) * (v1s - v0s)
        vb = v0s + ((iy + 1) / ny_g) * (v1s - v0s)
        for ix in range(nx_g):
            ua = u0s + (ix / nx_g) * (u1s - u0s)
            ub = u0s + ((ix + 1) / nx_g) * (u1s - u0s)
            # Front face facing +Z (Godot) -> -Y (Blender): CCW when viewed from +Z is BL, BR, TR, TL!
            ff = bm1.faces.new((front_grid[iy][ix], front_grid[iy][ix + 1], front_grid[iy + 1][ix + 1], front_grid[iy + 1][ix]))
            ff.material_index = 0
            ff.smooth = True
            ff.loops[0][uv1].uv = (ua, va)
            ff.loops[1][uv1].uv = (ub, va)
            ff.loops[2][uv1].uv = (ub, vb)
            ff.loops[3][uv1].uv = (ua, vb)
            # Back face (dark indigo backing)
            bf = bm1.faces.new((back_grid[iy][ix + 1], back_grid[iy][ix], back_grid[iy + 1][ix], back_grid[iy + 1][ix + 1]))
            bf.material_index = 0
            bf.smooth = True
            for lp in bf.loops:
                lp[uv1].uv = (0.04, 0.94)
    # Close left & right thin cloth edges so scroll has real physical silk thickness
    for iy in range(ny_g):
        for col_i, flip in [(0, True), (nx_g, False)]:
            v0f, v1f = front_grid[iy][col_i], front_grid[iy + 1][col_i]
            v0b, v1b = back_grid[iy][col_i], back_grid[iy + 1][col_i]
            ef = bm1.faces.new((v0b, v0f, v1f, v1b) if flip else (v0f, v0b, v1b, v1f))
            ef.material_index = 0
            for lp in ef.loops:
                lp[uv1].uv = (0.04, 0.94)

    # Two authentic Japanese *fūtai* decorative silk wind-strips hanging gracefully in front of top brocade!
    for fx_s in (-0.095, 0.095):
        add_prim_box(bm1, (fx_s, sc_y1 - 0.072, 0.001), (0.024, 0.138, 0.0022), UV_FUTAI, 0, bevel=0.0, pitch_deg=-1.8)
        # Tiny silk tassel weight bar at tip of each fūtai
        add_prim_box(bm1, (fx_s, sc_y1 - 0.143, 0.002), (0.025, 0.006, 0.0035), UV_WALNUT, 1, bevel=0.0008)

    # Top lacquered wooden mounting bar (hassō) — half-round dowel at y = sc_y1 + 0.005
    top_bar_prof = [
        (0.0001, -0.228), (0.0085, -0.227), (0.0092, -0.222),
        (0.0092, 0.222), (0.0085, 0.227), (0.0001, 0.228),
    ]
    add_lathe(bm1, top_bar_prof, (0.0, sc_y1 + 0.006, -0.007), UV_WALNUT, 1, segs=16, axis="X")

    # Heavy turned bottom roller (jiku) with sculpted dark urushi-lacquered end knobs (jikusaki)!
    bot_prof = [
        (0.0001, -0.252), (0.0115, -0.250), (0.0148, -0.242), (0.0155, -0.228),
        (0.0128, -0.222), (0.0128, 0.222),
        (0.0155, 0.228), (0.0148, 0.242), (0.0115, 0.250), (0.0001, 0.252),
    ]
    add_lathe(bm1, bot_prof, (0.0, sc_y0 - 0.006, -0.004), UV_WALNUT, 1, segs=20, axis="X")
    # Antique brass ferrules separating scroll roller from turned jikusaki end knobs
    for sx_f in (-0.224, 0.224):
        f_prof = [(0.0125, -0.004), (0.0142, -0.003), (0.0142, 0.003), (0.0125, 0.004)]
        add_lathe(bm1, f_prof, (sx_f, sc_y0 - 0.006, -0.004), UV_BRASS, 2, segs=16, axis="X")
    # Tiny antique brass hanging eyelets (kan) on top mounting bar
    for sx_k in (-0.155, 0.155):
        add_prim_box(bm1, (sx_k, sc_y1 + 0.018, -0.007), (0.007, 0.010, 0.007), UV_BRASS, 2, bevel=0.0015)

    # Braided silk hanging cord (kakeo) draped in a crisp catenary V-triangle to antique brass wall tack!
    cord_pts = [
        (-0.155, sc_y1 + 0.018, -0.008),
        (-0.102, sc_y1 + 0.048, -0.010),
        (-0.048, sc_y1 + 0.077, -0.011),
        (0.000, 0.394, -0.012),
        (0.048, sc_y1 + 0.077, -0.011),
        (0.102, sc_y1 + 0.048, -0.010),
        (0.155, sc_y1 + 0.018, -0.008),
    ]
    add_tube_along_points(bm1, cord_pts, [0.0024] * len(cord_pts), UV_LINEN_CREAM, 1, segs=6, cap_ends=False)

    # Sculpted turned antique brass mounting tack/hook at apex (y = +0.395, back touches z = -0.019)
    tack_prof = [
        (0.0022, -0.019), (0.0022, -0.006), (0.0085, -0.006),
        (0.0092, -0.003), (0.0062, -0.001), (0.0001, 0.000),
    ]
    # Axis along Z -> build along Y then pitch +90 deg so local +Y becomes +Z!
    add_lathe(bm1, tack_prof, (0.0, 0.394, 0.0), UV_BRASS, 2, segs=14, axis="Y", tilt_x_deg=90.0)

    bmesh.ops.recalc_face_normals(bm1, faces=bm1.faces[:])
    obj_scroll = finalize_mesh_obj("WallArt_South_ShodoScroll", bm1, mats1)

    # =======================================================================
    # PROP 2: WallArt_North_BotanicalSketches (0.68 x 0.42 m, slim dark-wood twin-panel frame)
    #   Local +Z faces room, back touches z_godot = -0.020
    # =======================================================================
    print("[Blender] Sculpting 2/6: WallArt_North_BotanicalSketches...")
    bm2 = bmesh.new()
    uv2 = _ensure_uv(bm2)
    mats2 = [mat_art, mat_wc, mat_metal]

    fw, fh, fd = 0.68, 0.42, 0.022
    fz_back = -0.020
    fz_mid = fz_back + fd * 0.5
    rail = 0.020  # slim architectural dark walnut border
    mull = 0.016  # crisp vertical center divider

    # Outer mitered slim dark-wood frame rails (top, bottom, left, right, center mullion) with crisp chamfers
    add_prim_box(bm2, (0.0, fh * 0.5 - rail * 0.5, fz_mid), (fw, rail, fd), UV_WALNUT, 1, bevel=0.0025)
    add_prim_box(bm2, (0.0, -fh * 0.5 + rail * 0.5, fz_mid), (fw, rail, fd), UV_WALNUT, 1, bevel=0.0025)
    add_prim_box(bm2, (-fw * 0.5 + rail * 0.5, 0.0, fz_mid), (rail, fh - rail * 2.0, fd), UV_WALNUT, 1, bevel=0.0025)
    add_prim_box(bm2, (fw * 0.5 - rail * 0.5, 0.0, fz_mid), (rail, fh - rail * 2.0, fd), UV_WALNUT, 1, bevel=0.0025)
    add_prim_box(bm2, (0.0, 0.0, fz_mid - 0.001), (mull, fh - rail * 2.0, fd - 0.002), UV_WALNUT, 1, bevel=0.0018)
    # Solid thin recessed wood backing board
    add_prim_box(bm2, (0.0, 0.0, fz_back + 0.003), (fw - 0.01, fh - 0.01, 0.006), UV_WALNUT, 1, bevel=0.0)

    # Subtle recessed ivory archival bevel inner fillet around each panel + twin botanical art plates!
    pan_w = (fw - rail * 2.0 - mull) * 0.5
    pan_h = fh - rail * 2.0
    for side_s, uv_r in [(-1.0, UV_BOT_L), (1.0, UV_BOT_R)]:
        pcx = side_s * (mull * 0.5 + pan_w * 0.5)
        # Beveled cream mat-board lip
        mat_z = fz_back + 0.010
        add_prim_box(bm2, (pcx, 0.0, mat_z), (pan_w + 0.002, pan_h + 0.002, 0.004), UV_LINEN_CREAM, 1, bevel=0.0)
        # Crisp flat botanical print plate inset 1.8 mm proud of mat backing (zero Z-fighting!)
        aw, ah = pan_w - 0.016, pan_h - 0.016
        az = mat_z + 0.0035
        v0 = bm2.verts.new(gvec(pcx - aw * 0.5, -ah * 0.5, az))
        v1 = bm2.verts.new(gvec(pcx + aw * 0.5, -ah * 0.5, az))
        v2 = bm2.verts.new(gvec(pcx + aw * 0.5, ah * 0.5, az))
        v3 = bm2.verts.new(gvec(pcx - aw * 0.5, ah * 0.5, az))
        pf = bm2.faces.new((v0, v1, v2, v3))
        pf.material_index = 0
        pf.smooth = False
        pf.loops[0][uv2].uv = (uv_r[0], uv_r[1])
        pf.loops[1][uv2].uv = (uv_r[2], uv_r[1])
        pf.loops[2][uv2].uv = (uv_r[2], uv_r[3])
        pf.loops[3][uv2].uv = (uv_r[0], uv_r[3])

    # Tiny antique brass corner spline keys (authentic Japanese joinery detail on frame corners!)
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            add_prim_box(
                bm2,
                (sx_c * (fw * 0.5 - 0.009), sy_c * (fh * 0.5 - 0.009), fz_mid + fd * 0.5 - 0.001),
                (0.011, 0.0035, 0.0035),
                UV_BRASS, 2, roll_deg=45.0 * sx_c * sy_c,
            )

    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
    obj_bot = finalize_mesh_obj("WallArt_North_BotanicalSketches", bm2, mats2)

    # =======================================================================
    # PROP 3: DeskProp_BryumMossTerrarium (y_min = 0.000, sealed borosilicate flask + living Bryum moss + 1W LED)
    #   Built as parent Empty "DeskProp_BryumMossTerrarium" with 2 cleanly separated child meshes:
    #     - BryumMossTerrarium_Solid (base, basalt pebbles, substrate, moss cushions, fern fronds, cork/alum cap, 1W LED)
    #     - BryumMossTerrarium_Glass (clear flared borosilicate dome — cast_shadow=OFF in Godot!)
    # =======================================================================
    print("[Blender] Sculpting 3/6: DeskProp_BryumMossTerrarium...")
    terr_root = make_empty("DeskProp_BryumMossTerrarium")
    bm3_s = bmesh.new()
    mats3_s = [mat_wc, mat_bio, mat_metal, mat_led]  # 0=woodcraft, 1=livingbio, 2=metal, 3=led

    # 3a. Stepped dark-walnut & antique brass base plinth (y in [0.000, 0.018], outer radius 0.084 m)
    base_prof = [
        (0.0001, 0.000), (0.080, 0.000), (0.084, 0.004), (0.084, 0.013),
        (0.079, 0.016), (0.075, 0.016), (0.075, 0.012), (0.0001, 0.012),
    ]
    add_lathe(bm3_s, base_prof, (0.0, 0.0, 0.0), UV_WALNUT, 0, segs=28)
    # Chamfered antique brass accent trim ring around plinth shoulder
    brass_ring_prof = [(0.0835, 0.006), (0.0852, 0.0075), (0.0852, 0.0105), (0.0835, 0.012)]
    add_lathe(bm3_s, brass_ring_prof, (0.0, 0.0, 0.0), UV_BRASS, 2, segs=28)

    # 3b. Dark wet basalt-pebble drainage layer (y in [0.013, 0.044], tucked cleanly inside glass radius ~0.076)
    drain_prof = [(0.0001, 0.013), (0.071, 0.014), (0.074, 0.028), (0.072, 0.041), (0.0001, 0.042)]
    add_lathe(bm3_s, drain_prof, (0.0, 0.0, 0.0), UV_BASALT, 1, segs=20)
    # 14 individual faceted volcanic basalt pebbles visible right against the glass perimeter!
    rng_t = np.random.default_rng(7701)
    for pi in range(14):
        ang = (pi / 14.0) * math.pi * 2.0 + float(rng_t.uniform(-0.12, 0.12))
        pr = float(rng_t.uniform(0.056, 0.067))
        py = float(rng_t.uniform(0.020, 0.036))
        sx = float(rng_t.uniform(0.011, 0.017))
        sy = float(rng_t.uniform(0.008, 0.013))
        sz = float(rng_t.uniform(0.010, 0.015))
        before = set(bm3_s.faces)
        ret = bmesh.ops.create_icosphere(bm3_s, subdivisions=1, radius=1.0)
        pverts = ret["verts"]
        for v in pverts:
            jit = 0.82 + 0.34 * float(rng_t.random())
            v.co.x *= sx * jit
            v.co.y *= sz * jit
            v.co.z *= sy * jit
        rot_p = Euler((rng_t.uniform(0, 6.28), rng_t.uniform(0, 6.28), rng_t.uniform(0, 6.28))).to_matrix().to_4x4()
        bmesh.ops.transform(bm3_s, matrix=Matrix.Translation(gvec(math.cos(ang) * pr, py, math.sin(ang) * pr)) @ rot_p, verts=pverts)
        pfaces = [f for f in bm3_s.faces if f not in before]
        for f in pfaces:
            f.material_index = 1
            f.smooth = False
        _map_box_uv(pfaces, _ensure_uv(bm3_s), *UV_BASALT)

    # 3c. Rich damp regolith-compost substrate mound (y in [0.038, 0.076], sculpted asymmetric topography)
    sub_prof = [
        (0.0001, 0.038), (0.071, 0.039), (0.073, 0.056),
        (0.066, 0.068), (0.044, 0.074), (0.0001, 0.076),
    ]
    sub_faces = add_lathe(bm3_s, sub_prof, (0.0, 0.0, 0.0), UV_SUBSTRATE, 1, segs=24)
    # Give top of substrate mound gentle rolling micro-slope (slightly higher toward back-left for diorama depth!)
    sub_verts = list({v for f in sub_faces for v in f.verts})
    for v in sub_verts:
        if v.co.z > 0.062:
            slope = (-v.co.x * 0.14 + v.co.y * 0.16)
            v.co.z += slope

    # 3d. Miniature sculpted emerald Bryum moss cushions + two dark basalt accent stones (ishigumi!)
    moss_mounds = [
        (0.000, 0.076, -0.008, 0.038, 0.024, 0.034),
        (-0.026, 0.078, -0.018, 0.032, 0.026, 0.028),
        (0.028, 0.072, -0.014, 0.030, 0.020, 0.028),
        (-0.024, 0.070, 0.022, 0.028, 0.018, 0.025),
        (0.022, 0.069, 0.024, 0.027, 0.019, 0.024),
        (0.002, 0.071, 0.032, 0.025, 0.016, 0.022),
        (-0.006, 0.084, -0.026, 0.024, 0.021, 0.022),
    ]
    for m_idx, (mx, my, mz, rx, ry, rz) in enumerate(moss_mounds):
        before = set(bm3_s.faces)
        ret = bmesh.ops.create_icosphere(bm3_s, subdivisions=2 if m_idx < 3 else 1, radius=1.0)
        mverts = ret["verts"]
        for v in mverts:
            # Velvety ruffled pillow-moss dome (flattened underneath, organic bumpy top!)
            bump = 1.0 + 0.16 * math.sin(v.co.x * 9.0 + mx * 40.0) * math.cos(v.co.y * 9.0 + mz * 40.0) + float(rng_t.uniform(-0.06, 0.08))
            v.co.x *= rx * bump
            v.co.y *= rz * bump
            if v.co.z < 0.0:
                v.co.z *= ry * 0.45
            else:
                v.co.z *= ry * bump
        bmesh.ops.transform(bm3_s, matrix=Matrix.Translation(gvec(mx, my, mz)), verts=mverts)
        mfaces = [f for f in bm3_s.faces if f not in before]
        for f in mfaces:
            f.material_index = 1
            f.smooth = True
        _map_box_uv(mfaces, _ensure_uv(bm3_s), *UV_MOSS)

    # Two miniature sculpted dark basalt landscape stones emerging through the moss
    for st_pos, st_rad in [((-0.014, 0.086, -0.016), (0.016, 0.024, 0.013)), ((0.022, 0.078, 0.008), (0.012, 0.015, 0.010))]:
        before = set(bm3_s.faces)
        ret = bmesh.ops.create_icosphere(bm3_s, subdivisions=1, radius=1.0)
        sverts = ret["verts"]
        for v in sverts:
            v.co.x *= st_rad[0] * (0.85 + 0.25 * float(rng_t.random()))
            v.co.y *= st_rad[2] * (0.85 + 0.25 * float(rng_t.random()))
            v.co.z *= st_rad[1] * (0.85 + 0.25 * float(rng_t.random()))
        bmesh.ops.transform(bm3_s, matrix=Matrix.Translation(gvec(*st_pos)), verts=sverts)
        sfaces = [f for f in bm3_s.faces if f not in before]
        for f in sfaces:
            f.material_index = 1
            f.smooth = False
        _map_box_uv(sfaces, _ensure_uv(bm3_s), *UV_BASALT)

    # 3e. 12 miniature sculpted fern/bryophyte fronds + 6 delicate sporophyte shoots with tiny spore capsules!
    def add_moss_frond(bm: bmesh.types.BMesh, base_g: tuple[float, float, float], yaw: float, height: float, arch: float, width: float) -> None:
        uv = _ensure_uv(bm)
        ca, sa = math.cos(yaw), math.sin(yaw)
        segs_f = 5
        rows = []
        for i in range(segs_f + 1):
            t = i / segs_f
            # Graceful arching frond spine
            rad_out = arch * (t ** 1.45)
            h_cur = height * math.sin(t * math.pi * 0.58)
            w_cur = width * math.sin(t * math.pi) * (1.0 - 0.25 * t) + 0.0008
            gx = base_g[0] + ca * rad_out
            gy = base_g[1] + h_cur
            gz = base_g[2] + sa * rad_out
            # Perpendicular across leaf blade
            px, pz = -sa * w_cur * 0.5, ca * w_cur * 0.5
            # Subtle V-fold along midrib for lush 3D volume!
            v_l = bm.verts.new(gvec(gx - px, gy + w_cur * 0.14, gz - pz))
            v_c = bm.verts.new(gvec(gx, gy, gz))
            v_r = bm.verts.new(gvec(gx + px, gy + w_cur * 0.14, gz + pz))
            rows.append((v_l, v_c, v_r))
        u0m, v0m, u1m, v1m = UV_MOSS
        for i in range(segs_f):
            va = v0m + (i / segs_f) * (v1m - v0m)
            vb = v0m + ((i + 1) / segs_f) * (v1m - v0m)
            for s_idx in (0, 1):
                # Double-sided thin frond ribbon so visible from every viewing angle!
                quad = (rows[i][s_idx], rows[i][s_idx + 1], rows[i + 1][s_idx + 1], rows[i + 1][s_idx])
                for qv in (quad, tuple(reversed(quad))):
                    try:
                        f = bm.faces.new(qv)
                        f.material_index = 1
                        f.smooth = True
                        f.loops[0][uv].uv = (u0m + 0.2 * (u1m - u0m), va)
                        f.loops[1][uv].uv = (u0m + 0.8 * (u1m - u0m), va)
                        f.loops[2][uv].uv = (u0m + 0.8 * (u1m - u0m), vb)
                        f.loops[3][uv].uv = (u0m + 0.2 * (u1m - u0m), vb)
                    except ValueError:
                        pass

    for fi in range(12):
        fang = (fi / 12.0) * math.pi * 2.0 + float(rng_t.uniform(-0.22, 0.22))
        fr = float(rng_t.uniform(0.008, 0.036))
        fh_f = float(rng_t.uniform(0.030, 0.056))
        add_moss_frond(
            bm3_s,
            (math.cos(fang) * fr, 0.084 + (0.010 if fr < 0.020 else 0.0), math.sin(fang) * fr),
            fang + float(rng_t.uniform(-0.3, 0.3)),
            fh_f,
            float(rng_t.uniform(0.016, 0.030)),
            float(rng_t.uniform(0.009, 0.015)),
        )

    # 6 slender sporophyte shoots rising slightly higher with tiny glowing chartreuse spore capsules!
    for si in range(6):
        sang = (si / 6.0) * math.pi * 2.0 + 0.35
        sr = float(rng_t.uniform(0.008, 0.028))
        bx0, by0, bz0 = math.cos(sang) * sr, 0.086, math.sin(sang) * sr
        sh_sp = float(rng_t.uniform(0.042, 0.062))
        pts_sp = [
            (bx0, by0, bz0),
            (bx0 + math.cos(sang) * 0.005, by0 + sh_sp * 0.55, bz0 + math.sin(sang) * 0.005),
            (bx0 + math.cos(sang) * 0.012, by0 + sh_sp * 0.96, bz0 + math.sin(sang) * 0.012),
            (bx0 + math.cos(sang) * 0.016, by0 + sh_sp * 0.90, bz0 + math.sin(sang) * 0.016),
        ]
        add_tube_along_points(bm3_s, pts_sp, [0.0012, 0.0010, 0.0009, 0.0024], UV_MOSS, 1, segs=5, cap_ends=True)

    # 3f. Machined brushed-aluminum & natural cork airtight cap (y in [0.190, 0.236])
    # Tapered natural cork inner airtight plug seated inside glass neck
    cork_prof = [
        (0.0001, 0.190), (0.034, 0.190), (0.037, 0.205), (0.040, 0.215), (0.0001, 0.215),
    ]
    add_lathe(bm3_s, cork_prof, (0.0, 0.0, 0.0), UV_CORK, 0, segs=18)
    # Machined CNC brushed-aluminum outer airtight cap with stepped bezel & knurled grip lip
    cap_prof = [
        (0.038, 0.210), (0.049, 0.210), (0.051, 0.213), (0.051, 0.228),
        (0.048, 0.232), (0.040, 0.234), (0.036, 0.236), (0.0001, 0.236),
    ]
    add_lathe(bm3_s, cap_prof, (0.0, 0.0, 0.0), UV_ALUM, 2, segs=24)
    # Fine antique brass gasket indicator ring & central micro-breather valve port on top
    add_lathe(bm3_s, [(0.0505, 0.215), (0.0522, 0.2165), (0.0522, 0.2185), (0.0505, 0.220)], (0.0, 0.0, 0.0), UV_BRASS, 2, segs=24)
    add_lathe(bm3_s, [(0.007, 0.235), (0.0085, 0.237), (0.0085, 0.240), (0.004, 0.241), (0.0001, 0.241)], (0.0, 0.0, 0.0), UV_BRASS, 2, segs=12)

    # 3g. Soft warm-white 1W emissive micro-LED diffuser ring recessed on underside of cap (y in [0.186, 0.191])!
    led_prof = [
        (0.015, 0.1905), (0.016, 0.1865), (0.031, 0.1865), (0.032, 0.1905),
    ]
    add_lathe(bm3_s, led_prof, (0.0, 0.0, 0.0), (0.1, 0.1, 0.9, 0.9), 3, segs=18)

    bmesh.ops.recalc_face_normals(bm3_s, faces=bm3_s.faces[:])
    finalize_mesh_obj("BryumMossTerrarium_Solid", bm3_s, mats3_s, parent=terr_root)

    # 3h. Flared clear borosilicate glass dome/flask (SEPARATE child mesh so Godot disables shadow casting on glass!)
    bm3_g = bmesh.new()
    # Graceful blown scientific Erlenmeyer-bell-jar silhouette with thickened base & rolled borosilicate lip!
    glass_prof = [
        (0.068, 0.014),
        (0.075, 0.018),
        (0.080, 0.036),
        (0.082, 0.064),
        (0.079, 0.096),
        (0.071, 0.128),
        (0.059, 0.158),
        (0.047, 0.184),
        (0.042, 0.198),
        (0.041, 0.209),
        (0.045, 0.213),  # rolled borosilicate glass lip
        (0.043, 0.215),
    ]
    add_lathe(bm3_g, glass_prof, (0.0, 0.0, 0.0), UV_GLASS_DOME, 0, segs=32, smooth=True)
    bmesh.ops.recalc_face_normals(bm3_g, faces=bm3_g.faces[:])
    finalize_mesh_obj("BryumMossTerrarium_Glass", bm3_g, [mat_glass], parent=terr_root)

    # =======================================================================
    # PROP 4: DeskProp_CalligraphyAndTea (y_min = 0.000)
    #   Footprint centered at (desk_cx - 0.44, desk_top_y, in_z0 + 0.42):
    #   x in [-0.18, +0.16], z in [-0.13, +0.14] — 100% clear of lamp, pen cup & desk mat!
    # =======================================================================
    print("[Blender] Sculpting 4/6: DeskProp_CalligraphyAndTea...")
    bm4 = bmesh.new()
    uv4 = _ensure_uv(bm4)
    mats4 = [mat_art, mat_wc]  # 0=art (notebook spread), 1=woodcraft (slate, bamboo, stoneware, walnut, tea)

    # 4a. Sculpted Dark Ogatsu Slate Inkstone (*suzuri*) at (-0.095, y=0, -0.058), angled +8 deg
    # Built as a stepped carved slab: base block + raised outer perimeter walls + recessed wet sumi ink well (*umi*)!
    sz_cx, sz_cz, sz_yaw = -0.095, -0.058, 8.0
    # Lower slate slab (y = 0.000..0.012)
    add_prim_box(bm4, (sz_cx, 0.006, sz_cz), (0.118, 0.012, 0.078), UV_SLATE, 1, bevel=0.0022, yaw_deg=sz_yaw)
    # Sloped grinding deck (*oka*) & raised side/back walls around recessed ink pool
    # Local coords rotated by sz_yaw
    def _rot_xz(lx: float, lz: float, yaw_d: float, ox: float, oz: float) -> tuple[float, float]:
        r = math.radians(yaw_d)
        # Godot +Y yaw: x' = x*cos + z*sin, z' = -x*sin + z*cos
        return (ox + lx * math.cos(r) + lz * math.sin(r), oz - lx * math.sin(r) + lz * math.cos(r))

    for lx, ly, lz, sx, sy, sz in [
        (0.0, 0.0155, -0.033, 0.114, 0.008, 0.010),   # back rim
        (0.0, 0.0155, 0.033, 0.114, 0.008, 0.010),    # front rim
        (-0.052, 0.0155, 0.0, 0.010, 0.008, 0.058),   # left rim
        (0.052, 0.0155, 0.0, 0.010, 0.008, 0.058),    # right rim
        (0.016, 0.0132, 0.0, 0.062, 0.0036, 0.056),   # flat honed grinding surface (oka)
    ]:
        px, pz = _rot_xz(lx, lz, sz_yaw, sz_cx, sz_cz)
        add_prim_box(bm4, (px, ly, pz), (sx, sy, sz), UV_SLATE, 1, bevel=0.0012, yaw_deg=sz_yaw)
    # Glossy dark liquid sumi-ink pool inside the deep left reservoir well (*umi*)!
    wx_i, wz_i = _rot_xz(-0.031, 0.0, sz_yaw, sz_cx, sz_cz)
    add_prim_box(bm4, (wx_i, 0.0130, wz_i), (0.032, 0.0024, 0.054), UV_WET_INK, 1, bevel=0.0, yaw_deg=sz_yaw)

    # 4b. Tiny Sculpted Ceramic Mountain-Ridge Brush Rest (*fudeoki*) at (-0.015, y=0, -0.088)
    # 2-peak glazed stoneware mountain saddle cradling the bamboo calligraphy brush!
    br_cx, br_cz, br_yaw = -0.015, -0.086, -14.0
    add_prim_box(bm4, (br_cx, 0.0045, br_cz), (0.052, 0.009, 0.015), UV_STONEWARE, 1, bevel=0.0025, yaw_deg=br_yaw, smooth=True)
    for lx_p, ph_p in [(-0.014, 0.016), (0.012, 0.021)]:
        px_p, pz_p = _rot_xz(lx_p, 0.0, br_yaw, br_cx, br_cz)
        add_prim_box(bm4, (px_p, ph_p * 0.5, pz_p), (0.018, ph_p, 0.013), UV_STONEWARE, 1, bevel=0.0045, yaw_deg=br_yaw, smooth=True)

    # 4c. Bamboo Calligraphy Brush (*fude*) resting cleanly across ceramic rest & table (y_min >= 0.004)!
    # Positioned diagonally along back of notebook / across brush rest
    # Built as a smooth multi-part lathe along X, tilted gently so handle butt rests on desk and tip hovers over inkstone!
    b_prof = [
        (0.0001, -0.102), (0.0042, -0.100), (0.0044, -0.055),
        (0.0052, -0.052), (0.0045, -0.049),  # subtle bamboo culm node ring!
        (0.0046, 0.010), (0.0054, 0.013), (0.0048, 0.016),    # 2nd bamboo node ring
        (0.0054, 0.058), (0.0056, 0.062),
    ]
    add_lathe(bm4, b_prof, (-0.028, 0.0145, -0.072), UV_BAMBOO_CULM, 1, segs=10, axis="X", yaw_deg=168.0, tilt_z_deg=5.0)
    # Dark horn ferrule + pointed ink-dipped brush bristle tuft!
    ferr_prof = [(0.0056, 0.061), (0.0059, 0.072), (0.0048, 0.074)]
    add_lathe(bm4, ferr_prof, (-0.028, 0.0145, -0.072), UV_WALNUT, 1, segs=10, axis="X", yaw_deg=168.0, tilt_z_deg=5.0)
    hair_prof = [
        (0.0047, 0.073), (0.0056, 0.082), (0.0046, 0.092), (0.0024, 0.102), (0.0004, 0.108),
    ]
    add_lathe(bm4, hair_prof, (-0.028, 0.0145, -0.072), UV_BRUSH_HAIR, 1, segs=10, axis="X", yaw_deg=168.0, tilt_z_deg=5.0)

    # 4d. Hand-Thrown Stoneware Handleless *Yunomi* Green-Tea Cup on Dark Walnut Saucer at (-0.118, y=0, +0.068)
    tc_x, tc_z = -0.118, 0.068
    # Turned dark walnut saucer/coaster (y = 0.000..0.011, radius 0.052 m)
    saucer_prof = [
        (0.0001, 0.000), (0.042, 0.000), (0.049, 0.003), (0.052, 0.009),
        (0.050, 0.011), (0.045, 0.010), (0.036, 0.006), (0.0001, 0.006),
    ]
    add_lathe(bm4, saucer_prof, (tc_x, 0.0, tc_z), UV_WALNUT, 1, segs=20)

    # Footed stoneware *yunomi* teacup seated snugly in saucer well (y = 0.006..0.082)
    # Subtle organic horizontal throwing ridges + pinched *kōdai* foot ring + rolled drinking lip!
    yunomi_prof = [
        (0.0001, 0.009), (0.021, 0.009), (0.023, 0.006), (0.026, 0.006), (0.026, 0.012),  # kōdai foot ring
        (0.031, 0.018), (0.0355, 0.032), (0.0348, 0.044), (0.0365, 0.058), (0.0372, 0.073),
        (0.0380, 0.080), (0.0365, 0.0825), (0.0342, 0.0815),  # rounded lip
        (0.0328, 0.068), (0.0305, 0.040), (0.022, 0.016), (0.0001, 0.015),  # glazed interior
    ]
    add_lathe(bm4, yunomi_prof, (tc_x, 0.0, tc_z), UV_STONEWARE, 1, segs=20)

    # Recessed warm glossy sencha green tea meniscus inside the yunomi cup (y = 0.064)
    tea_prof = [(0.0001, 0.0635), (0.026, 0.0635), (0.0325, 0.0648)]
    add_lathe(bm4, tea_prof, (tc_x, 0.0, tc_z), UV_TEA, 1, segs=16)

    # 4e. Open Rice-Paper Sketch Notebook at (+0.048, y=0, +0.038), gently angled -11 deg toward chair!
    nb_cx, nb_cz, nb_yaw = 0.048, 0.038, -11.0
    nb_w, nb_d = 0.214, 0.148
    # Indigo sashiko-linen wrapped hard cover boards resting flush at y = 0.000..0.004
    add_prim_box(bm4, (nb_cx, 0.002, nb_cz), (nb_w + 0.010, 0.004, nb_d + 0.008), UV_SASHIKO, 1, bevel=0.001, yaw_deg=nb_yaw)
    # Thick fanned page block beneath open spread (y = 0.004..0.011)
    add_prim_box(bm4, (nb_cx, 0.0075, nb_cz), (nb_w, 0.007, nb_d), UV_LINEN_CREAM, 1, bevel=0.0008, yaw_deg=nb_yaw)

    # Gracefully curved open double-page rice-paper spread arching into the central stitched spine gutter!
    cols_nb, rows_nb = 12, 4
    nb_grid = []
    u0n, v0n, u1n, v1n = UV_NOTEBOOK
    for iz in range(rows_nb + 1):
        tz = iz / rows_nb
        lz = (tz - 0.5) * nb_d
        row_v = []
        for ix in range(cols_nb + 1):
            tx = ix / cols_nb
            lx = (tx - 0.5) * nb_w
            # Authentic double-arch open-book page curve (dips into spine at tx=0.5, rises gently over each page!)
            half_u = abs(tx - 0.5) * 2.0  # 0 at spine, 1 at outer page edge
            arch_y = 0.0115 + 0.0085 * math.sin(half_u * math.pi) ** 0.85 - 0.0030 * math.exp(-((half_u / 0.14) ** 2))
            px, pz = _rot_xz(lx, lz, nb_yaw, nb_cx, nb_cz)
            row_v.append(bm4.verts.new(gvec(px, arch_y, pz)))
        nb_grid.append(row_v)

    for iz in range(rows_nb):
        # tz=0 is back (-Z, top of page -> v = v1n!), tz=1 is front (+Z, bottom of page -> v = v0n!)
        va = v1n - (iz / rows_nb) * (v1n - v0n)
        vb = v1n - ((iz + 1) / rows_nb) * (v1n - v0n)
        for ix in range(cols_nb):
            ua = u0n + (ix / cols_nb) * (u1n - u0n)
            ub = u0n + ((ix + 1) / cols_nb) * (u1n - u0n)
            # Top-facing normal (+Y in Godot -> +Z in Blender): CCW from above is (iz+1, ix), (iz+1, ix+1), (iz, ix+1), (iz, ix)
            f = bm4.faces.new((nb_grid[iz + 1][ix], nb_grid[iz + 1][ix + 1], nb_grid[iz][ix + 1], nb_grid[iz][ix]))
            f.material_index = 0
            f.smooth = True
            f.loops[0][uv4].uv = (ua, vb)
            f.loops[1][uv4].uv = (ub, vb)
            f.loops[2][uv4].uv = (ub, va)
            f.loops[3][uv4].uv = (ua, va)

    # Indigo silk ribbon bookmark draping out the front bottom spine onto desk surface
    rib_pts = []
    for k in range(5):
        t = k / 4.0
        lx = 0.004 * math.sin(t * 2.4)
        lz = nb_d * 0.5 - 0.010 + t * 0.036
        ly = 0.0085 * (1.0 - t) + 0.0024
        px, pz = _rot_xz(lx, lz, nb_yaw, nb_cx, nb_cz)
        rib_pts.append((px, ly, pz))
    add_tube_along_points(bm4, rib_pts, [0.0020] * 5, UV_SASHIKO, 1, segs=4, cap_ends=True)

    bmesh.ops.recalc_face_normals(bm4, faces=bm4.faces[:])
    obj_callig = finalize_mesh_obj("DeskProp_CalligraphyAndTea", bm4, mats4)

    # =======================================================================
    # PROP 5: Caddy_IndoorSlippersAndBasket (y_min = 0.000 on South-wall low bench)
    #   Bench top is 0.76 x 0.36 m at (caddy_cx, caddy_top_y, in_z0 + 0.19)
    #   Width = 0.62 m (x in [-0.31, +0.31]), Depth = 0.25 m (z in [-0.125, +0.125])
    # =======================================================================
    print("[Blender] Sculpting 5/6: Caddy_IndoorSlippersAndBasket...")
    bm5 = bmesh.new()
    uv5 = _ensure_uv(bm5)
    mats5 = [mat_art, mat_wc]  # 0=art (seed packets), 1=woodcraft (sashiko indigo, linen sole, bamboo basket)

    # 5a. Pair of Neat Indigo Sashiko-Stitched Japanese Linen House Slippers (*surippa*) on Left Side!
    def add_sashiko_slipper(cx: float, cz: float, yaw_d: float, is_right: bool) -> None:
        sgn = 1.0 if is_right else -1.0
        # Ergonomic contoured rounded sole outline (length 0.238 m along Z, width 0.094 m along X)
        # Toe points toward +Z (front of bench!), heel at -Z (toward wall)!
        n_ring = 22
        sole_h = 0.015
        bot_v, mid_v, top_v = [], [], []
        for i in range(n_ring):
            ang = (i / n_ring) * math.pi * 2.0
            ca, sa = math.cos(ang), math.sin(ang)
            # Slightly broader forefoot (sa > 0), gently tapered heel (sa < 0), subtle left/right arch contour
            lz = sa * 0.118
            w_fac = 0.046 * (1.0 + 0.14 * sa - 0.10 * (1.0 - abs(sa)))
            arch_shift = sgn * 0.004 * math.cos(sa * math.pi * 0.5)
            lx = ca * w_fac + arch_shift
            px, pz = _rot_xz(lx, lz, yaw_d, cx, cz)
            bot_v.append(bm5.verts.new(gvec(px, 0.000, pz)))
            # Slightly flared stitched cushion sidewall
            pxm, pzm = _rot_xz(lx * 1.03, lz * 1.01, yaw_d, cx, cz)
            mid_v.append(bm5.verts.new(gvec(pxm, sole_h * 0.55, pzm)))
            # Soft padded footbed crown (slight heel cushion rise)
            ly_top = sole_h + (0.004 if sa < 0 else 0.001)
            top_v.append(bm5.verts.new(gvec(px, ly_top, pz)))

        # Side walls of sole (cork/dark welt base + oatmeal linen upper insole)
        for i in range(n_ring):
            inext = (i + 1) % n_ring
            f1 = bm5.faces.new((bot_v[i], bot_v[inext], mid_v[inext], mid_v[i]))
            f1.material_index = 1
            f1.smooth = True
            _map_box_uv([f1], uv5, *UV_CORK)
            f2 = bm5.faces.new((mid_v[i], mid_v[inext], top_v[inext], top_v[i]))
            f2.material_index = 1
            f2.smooth = True
            _map_box_uv([f2], uv5, *UV_SASHIKO)
        # Bottom & padded linen footbed cap
        fb = bm5.faces.new(list(reversed(bot_v)))
        fb.material_index = 1
        _map_box_uv([fb], uv5, *UV_CORK)
        ft = bm5.faces.new(top_v)
        ft.material_index = 1
        _map_box_uv([ft], uv5, *UV_LINEN_CREAM)

        # Plush arched open-toe Indigo Sashiko-stitched Linen Vamp Strap (z in [-0.015, +0.088])!
        # Built as a smooth thick arched tunnel shell (outer + inner surface + front/back folded cuffs!)
        u_segs, v_segs = 10, 5
        outer_g, inner_g = [], []
        u0s, v0s, u1s, v1s = UV_SASHIKO
        for iv in range(v_segs + 1):
            tv = iv / v_segs  # 0 = rear cuff (z = -0.016), 1 = open-toe front rim (z = +0.088)
            lz = -0.016 + tv * 0.104
            # Strap narrows slightly toward toe and rises higher over instep (rear cuff) than toe!
            half_w = 0.048 - 0.008 * tv
            arch_h = 0.048 - 0.014 * tv
            orow, irow = [], []
            for iu in range(u_segs + 1):
                tu = iu / u_segs  # 0 = left welt, 0.5 = top crest, 1 = right welt
                ang_a = tu * math.pi
                lx_o = -math.cos(ang_a) * half_w + sgn * 0.003
                ly_o = sole_h + math.sin(ang_a) ** 0.82 * arch_h
                lx_i = -math.cos(ang_a) * (half_w - 0.0065) + sgn * 0.003
                ly_i = sole_h + max(0.001, math.sin(ang_a) ** 0.82 * (arch_h - 0.0075))
                pxo, pzo = _rot_xz(lx_o, lz, yaw_d, cx, cz)
                pxi, pzi = _rot_xz(lx_i, lz, yaw_d, cx, cz)
                orow.append(bm5.verts.new(gvec(pxo, ly_o, pzo)))
                irow.append(bm5.verts.new(gvec(pxi, ly_i, pzi)))
            outer_g.append(orow)
            inner_g.append(irow)

        for iv in range(v_segs):
            va = v0s + (iv / v_segs) * (v1s - v0s) * 0.55
            vb = v0s + ((iv + 1) / v_segs) * (v1s - v0s) * 0.55
            for iu in range(u_segs):
                ua = u0s + (iu / u_segs) * (u1s - u0s) * 0.65
                ub = u0s + ((iu + 1) / u_segs) * (u1s - u0s) * 0.65
                # Outer Sashiko stitched surface
                fo = bm5.faces.new((outer_g[iv + 1][iu], outer_g[iv + 1][iu + 1], outer_g[iv][iu + 1], outer_g[iv][iu]))
                fo.material_index = 1
                fo.smooth = True
                fo.loops[0][uv5].uv = (ua, vb)
                fo.loops[1][uv5].uv = (ub, vb)
                fo.loops[2][uv5].uv = (ub, va)
                fo.loops[3][uv5].uv = (ua, va)
                # Inner lining surface
                fi = bm5.faces.new((inner_g[iv][iu], inner_g[iv][iu + 1], inner_g[iv + 1][iu + 1], inner_g[iv + 1][iu]))
                fi.material_index = 1
                fi.smooth = True
                for lp in fi.loops:
                    lp[uv5].uv = (0.31, 0.12)  # cream linen inner lining!
        # Front & rear rolled hem cuffs closing outer to inner cleanly
        for iu in range(u_segs):
            for iv_e, flip in [(0, False), (v_segs, True)]:
                q = (outer_g[iv_e][iu], outer_g[iv_e][iu + 1], inner_g[iv_e][iu + 1], inner_g[iv_e][iu])
                fc = bm5.faces.new(tuple(reversed(q)) if flip else q)
                fc.material_index = 1
                fc.smooth = True
                _map_box_uv([fc], uv5, *UV_SASHIKO)

    # Place pair neatly side-by-side on left half of South-wall caddy bench
    add_sashiko_slipper(-0.215, 0.006, 5.0, False)
    add_sashiko_slipper(-0.095, -0.004, -4.0, True)

    # 5b. Woven Bamboo-Tone Shallow Tray Basket on Right Half of Bench (+0.155, y=0, 0.0)
    # Rounded-rectangular flared woven tray: base 0.21 x 0.16 m, flared rim 0.25 x 0.19 m, height 0.056 m!
    bk_cx, bk_cz = 0.155, 0.002
    n_bk = 28

    def _rrect_pt(t_frac: float, hw: float, hd: float, cr: float) -> tuple[float, float]:
        # Smooth superellipse rounded rectangle for authentic woven bamboo basket!
        ang = t_frac * math.pi * 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        sx = math.copysign(abs(ca) ** 0.42, ca) * hw
        sz = math.copysign(abs(sa) ** 0.42, sa) * hd
        return (sx, sz)

    # 5-ring cross-section: outer bottom -> flared outer rim -> rolled bamboo hoop top -> inner wall -> inner floor!
    bk_rings_spec = [
        (0.106, 0.078, 0.000),  # outer bottom
        (0.116, 0.086, 0.026),  # mid outer wall
        (0.126, 0.094, 0.052),  # upper flared wall
        (0.128, 0.096, 0.058),  # rolled bamboo rim hoop outer
        (0.119, 0.088, 0.059),  # rolled bamboo rim hoop top
        (0.116, 0.085, 0.051),  # inner wall top
        (0.102, 0.074, 0.008),  # inner wall floor
    ]
    bk_rings = []
    for hw, hd, hy in bk_rings_spec:
        ring = []
        for i in range(n_bk):
            lx, lz = _rrect_pt(i / n_bk, hw, hd, 0.03)
            ring.append(bm5.verts.new(gvec(bk_cx + lx, hy, bk_cz + lz)))
        bk_rings.append(ring)

    u0w, v0w, u1w, v1w = UV_BAMBOO_WEAVE
    for ri in range(len(bk_rings) - 1):
        is_rim = ri in (2, 3, 4)
        u_r = UV_BAMBOO_CULM if is_rim else UV_BAMBOO_WEAVE
        va = u_r[1] + (0.1 + 0.8 * (ri / len(bk_rings))) * (u_r[3] - u_r[1])
        vb = u_r[1] + (0.1 + 0.8 * ((ri + 1) / len(bk_rings))) * (u_r[3] - u_r[1])
        for i in range(n_bk):
            inext = (i + 1) % n_bk
            ua = u_r[0] + (i / n_bk) * (u_r[2] - u_r[0])
            ub = u_r[0] + ((i + 1) / n_bk) * (u_r[2] - u_r[0])
            f = bm5.faces.new((bk_rings[ri][i], bk_rings[ri][inext], bk_rings[ri + 1][inext], bk_rings[ri + 1][i]))
            f.material_index = 1
            f.smooth = is_rim
            f.loops[0][uv5].uv = (ua, va)
            f.loops[1][uv5].uv = (ub, va)
            f.loops[2][uv5].uv = (ub, vb)
            f.loops[3][uv5].uv = (ua, vb)
    # Close basket outer bottom & inner floor cleanly
    f_bbot = bm5.faces.new(list(reversed(bk_rings[0])))
    f_bbot.material_index = 1
    _map_box_uv([f_bbot], uv5, *UV_BAMBOO_WEAVE)
    f_btop = bm5.faces.new(bk_rings[-1])
    f_btop.material_index = 1
    _map_box_uv([f_btop], uv5, *UV_BAMBOO_WEAVE)

    # 5c. 5 Tiny Sealed Kraft Seed-Packet Envelopes leaning gracefully in a neat overlapping fan inside the tray!
    def add_seed_packet(cx: float, cy: float, cz: float, yaw_d: float, pitch_d: float, roll_d: float, uv_r: tuple[float, float, float, float]) -> None:
        # Envelope size: 0.066 m W x 0.092 m H x 0.007 m thick (lightly puffed center!)
        pw, ph, pt = 0.066, 0.092, 0.007
        before = set(bm5.faces)
        ret = bmesh.ops.create_cube(bm5, size=1.0)
        verts = ret["verts"]
        bmesh.ops.transform(bm5, matrix=Matrix.Diagonal((pw, pt, ph, 1.0)), verts=verts)
        # Bevel edges slightly for soft paper envelope silhouette
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm5, geom=edges, offset=0.0018, segments=1, affect="EDGES", clamp_overlap=True)
        new_f = [f for f in bm5.faces if f not in before]
        new_v = list({v for f in new_f for v in f.verts})
        bmesh.ops.recalc_face_normals(bm5, faces=new_f)
        u0p, v0p, u1p, v1p = uv_r
        for f in new_f:
            f.material_index = 0
            f.smooth = False
            # Front face (-Y in Blender = +Z in Godot) gets the crisp printed botanical seed label!
            if f.normal.y < -0.7:
                for lp in f.loops:
                    lu = (lp.vert.co.x / pw) + 0.5
                    lv = (lp.vert.co.z / ph) + 0.5
                    lp[uv5].uv = (u0p + np.clip(lu, 0.01, 0.99) * (u1p - u0p), v0p + np.clip(lv, 0.01, 0.99) * (v1p - v0p))
            else:
                # Kraft paper back & folded edges sample warm kraft margin of same packet
                for lp in f.loops:
                    lp[uv5].uv = (u0p + 0.05 * (u1p - u0p), v0p + 0.95 * (v1p - v0p))
        rot_m = Euler((math.radians(pitch_d), math.radians(-roll_d), math.radians(yaw_d)), "YXZ").to_matrix().to_4x4()
        bmesh.ops.transform(bm5, matrix=Matrix.Translation(gvec(cx, cy, cz)) @ rot_m, verts=new_v)

    # 4 upright-leaning packets fanned neatly against back rim + 1 flat packet nestled safely inside tray!
    seed_specs = [
        (bk_cx - 0.054, 0.054, bk_cz - 0.022, 12.0, -34.0, 6.0, UV_SEEDS[0]),
        (bk_cx - 0.014, 0.056, bk_cz - 0.010, 4.0, -32.0, 2.0, UV_SEEDS[1]),
        (bk_cx + 0.028, 0.055, bk_cz - 0.002, -6.0, -35.0, -3.0, UV_SEEDS[2]),
        (bk_cx + 0.062, 0.053, bk_cz + 0.004, -14.0, -36.0, -7.0, UV_SEEDS[3]),
        (bk_cx - 0.012, 0.016, bk_cz + 0.016, 18.0, -86.0, 3.0, UV_SEEDS[0]),  # resting cleanly inside basket floor!
    ]
    for sp in seed_specs:
        add_seed_packet(*sp)

    bmesh.ops.recalc_face_normals(bm5, faces=bm5.faces[:])
    obj_caddy = finalize_mesh_obj("Caddy_IndoorSlippersAndBasket", bm5, mats5)

    # =======================================================================
    # PROP 6: ShelfTop_SoilCoreVials (y_min = 0.000 on top of desk-left bookcase)
    #   Built as parent Empty "ShelfTop_SoilCoreVials" with 2 cleanly separated child meshes:
    #     - SoilCoreVials_Solid (walnut display stand, brass posts & nameplate, 3 progressive soil cores, cork/alum stoppers, micro moss sprout!)
    #     - SoilCoreVials_Glass (3 clear graduated borosilicate mL glass cylinders — cast_shadow=OFF in Godot!)
    # =======================================================================
    print("[Blender] Sculpting 6/6: ShelfTop_SoilCoreVials...")
    vials_root = make_empty("ShelfTop_SoilCoreVials")
    bm6_s = bmesh.new()
    mats6_s = [mat_wc, mat_bio, mat_metal]  # 0=woodcraft (walnut, cork), 1=livingbio (3 soil horizons + moss), 2=metal (alum, brass)

    # 6a. Sculpted Dark-Walnut Specimen Display Stand (W = 0.34 m, D = 0.11 m, H = 0.095 m, y_min = 0.000)
    # Stepped chamfered walnut base block (y = 0.000..0.024)
    add_prim_box(bm6_s, (0.0, 0.011, 0.0), (0.340, 0.022, 0.106), UV_WALNUT, 0, bevel=0.0032)
    add_prim_box(bm6_s, (0.0, 0.024, 0.0), (0.324, 0.006, 0.092), UV_WALNUT, 0, bevel=0.0016)
    # Two slim vertical turned antique brass support columns on left & right ends
    for px_c in (-0.146, 0.146):
        col_prof = [
            (0.0085, 0.026), (0.0085, 0.032), (0.0058, 0.034),
            (0.0058, 0.096), (0.0085, 0.098), (0.0085, 0.114), (0.0045, 0.119), (0.0001, 0.120),
        ]
        add_lathe(bm6_s, col_prof, (px_c, 0.0, 0.0), UV_BRASS, 2, segs=10)
    # Upper walnut retaining rail bridge bar (y = 0.096..0.110) with brass retaining collars around the 3 vials!
    add_prim_box(bm6_s, (0.0, 0.103, -0.028), (0.312, 0.013, 0.024), UV_WALNUT, 0, bevel=0.0020)
    # Tiny angled brushed-brass specimen nameplate on front bevel of walnut base!
    add_prim_box(bm6_s, (0.0, 0.012, 0.054), (0.120, 0.013, 0.003), UV_BRASS, 2, bevel=0.0, pitch_deg=-12.0)

    # 6b. 3 Progressive Martian Soil Horizon Cores (Left = Raw Regolith, Center = Bio-Compost, Right = Dark Living Soil!)
    vial_xs = [-0.094, 0.000, 0.094]
    core_uvs = [UV_CORE_1, UV_CORE_2, UV_CORE_3]
    core_heights = [0.156, 0.164, 0.170]

    for vi, (vx, cuv, ch) in enumerate(zip(vial_xs, core_uvs, core_heights)):
        # Machined brushed-aluminum recessed base cup seating each cylinder cleanly in walnut base!
        cup_prof = [(0.028, 0.025), (0.030, 0.027), (0.030, 0.040), (0.0275, 0.042), (0.0255, 0.040)]
        add_lathe(bm6_s, cup_prof, (vx, 0.0, 0.0), UV_ALUM, 2, segs=16)
        # Antique brass retaining clamp ring linking upper walnut bridge to cylinder!
        ring_prof = [(0.0272, 0.098), (0.0298, 0.099), (0.0298, 0.107), (0.0272, 0.108)]
        add_lathe(bm6_s, ring_prof, (vx, 0.0, 0.0), UV_BRASS, 2, segs=16)
        add_prim_box(bm6_s, (vx, 0.103, -0.025), (0.012, 0.009, 0.016), UV_BRASS, 2, bevel=0.0)

        # Cylindrical soil core column inside glass (r = 0.0235 m, y in [0.028, 0.028 + ch])
        core_prof = [
            (0.0001, 0.028),
            (0.0232, 0.028),
            (0.0234, 0.028 + ch * 0.50),
            (0.0226, 0.028 + ch - 0.003),
            (0.0150, 0.028 + ch + 0.002),
            (0.0001, 0.028 + ch + 0.004),
        ]
        add_lathe(bm6_s, core_prof, (vx, 0.0, 0.0), cuv, 1, segs=16, smooth=True)

        # On Vial 3 (Mature Dark Living Soil!), sculpt a tiny pioneer emerald moss sprout right at the core crown!
        if vi == 2:
            top_y = 0.028 + ch + 0.003
            before = set(bm6_s.faces)
            ret = bmesh.ops.create_icosphere(bm6_s, subdivisions=1, radius=0.014)
            mvs = ret["verts"]
            for v in mvs:
                v.co.z *= 0.55
            bmesh.ops.transform(bm6_s, matrix=Matrix.Translation(gvec(vx, top_y + 0.004, 0.0)), verts=mvs)
            mfs = [f for f in bm6_s.faces if f not in before]
            for f in mfs:
                f.material_index = 1
                f.smooth = True
            _map_box_uv(mfs, _ensure_uv(bm6_s), *UV_MOSS)
            # 3 tiny pioneer green fronds sprouting from the living soil horizon!
            for k in range(3):
                add_moss_frond(bm6_s, (vx, top_y + 0.006, 0.0), k * 2.1 + 0.4, 0.016, 0.009, 0.0055)

        # Tapered natural cork laboratory plug + brushed-aluminum sealed cap collar at top of cylinder (y = 0.205..0.236)!
        plug_prof = [
            (0.0001, 0.204), (0.0215, 0.204), (0.0242, 0.222),
            (0.0252, 0.231), (0.0220, 0.234), (0.0001, 0.234),
        ]
        add_lathe(bm6_s, plug_prof, (vx, 0.0, 0.0), UV_CORK, 0, segs=14)
        # Thin brushed-aluminum crimp seal collar around glass neck
        collar_prof = [(0.0255, 0.214), (0.0276, 0.215), (0.0276, 0.223), (0.0255, 0.224)]
        add_lathe(bm6_s, collar_prof, (vx, 0.0, 0.0), UV_ALUM, 2, segs=16)

    bmesh.ops.recalc_face_normals(bm6_s, faces=bm6_s.faces[:])
    finalize_mesh_obj("SoilCoreVials_Solid", bm6_s, mats6_s, parent=vials_root)

    # 6c. 3 Clear Graduated Borosilicate Glass Cylinders (SEPARATE child mesh -> cast_shadow=OFF in Godot!)
    bm6_g = bmesh.new()
    for vx in vial_xs:
        vial_glass_prof = [
            (0.0242, 0.027),
            (0.0262, 0.031),
            (0.0262, 0.214),
            (0.0282, 0.219),  # rolled laboratory glass lip
            (0.0266, 0.221),
        ]
        add_lathe(bm6_g, vial_glass_prof, (vx, 0.0, 0.0), UV_GLASS_VIAL, 0, segs=18, smooth=True)
    bmesh.ops.recalc_face_normals(bm6_g, faces=bm6_g.faces[:])
    finalize_mesh_obj("SoilCoreVials_Glass", bm6_g, [mat_glass], parent=vials_root)

    # -----------------------------------------------------------------------
    # STRICT BUDGET & GEOMETRIC AUDIT (TRIS <= 12,000, MATS <= 6, Y_MIN == 0.0!)
    # -----------------------------------------------------------------------
    total_tris = 0
    used_mats = set()
    print("\n================ KEIKO H2 B2 PROP AUDIT ================")
    roots = [obj_scroll, obj_bot, terr_root, obj_callig, obj_caddy, vials_root]
    grounded_roots = {"DeskProp_BryumMossTerrarium", "DeskProp_CalligraphyAndTea", "Caddy_IndoorSlippersAndBasket", "ShelfTop_SoilCoreVials"}

    for r in roots:
        objs = [r] + list(r.children_recursive)
        r_tris = 0
        min_x = min_y = min_z = 1e9
        max_x = max_y = max_z = -1e9
        for o in objs:
            if o.type == "MESH":
                r_tris += len(o.data.polygons)
                for m in o.data.materials:
                    if m is not None:
                        used_mats.add(m.name)
                for v in o.data.vertices:
                    # Convert Blender coords -> Godot coords (gx=bx, gy=bz, gz=-by)
                    gx, gy, gz = v.co.x, v.co.z, -v.co.y
                    min_x, max_x = min(min_x, gx), max(max_x, gx)
                    min_y, max_y = min(min_y, gy), max(max_y, gy)
                    min_z, max_z = min(min_z, gz), max(max_z, gz)
        total_tris += r_tris
        print(
            f"  {r.name:32s} | tris={r_tris:5d} | "
            f"Godot size=({max_x-min_x:.3f}, {max_y-min_y:.3f}, {max_z-min_z:.3f}) m | "
            f"y_min={min_y:+.4f}, z=[{min_z:+.3f}, {max_z:+.3f}]"
        )
        if r.name in grounded_roots:
            assert abs(min_y) < 0.002, f"GROUNDING ERROR on {r.name}: y_min={min_y}"

    print(f"--------------------------------------------------------")
    print(f"  TOTAL TRIS      : {total_tris} / 12000")
    print(f"  PACKED MATERIALS: {len(used_mats)} / 6 -> {sorted(used_mats)}")
    print("========================================================\n")
    assert total_tris <= 12000, f"OVER TRIANGLE BUDGET: {total_tris} > 12000!"
    assert len(used_mats) <= 6, f"OVER MATERIAL BUDGET: {len(used_mats)} > 6!"

    # Export packed .glb cleanly
    os.makedirs(os.path.dirname(out_glb), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    size_kb = os.path.getsize(out_glb) / 1024.0
    print(f"[Blender] Exported packed GLB: {out_glb} ({size_kb:.1f} KB)")


# ===========================================================================
# ENTRYPOINT (Works cleanly under both `py` and `blender --background --python`)
# ===========================================================================
if __name__ == "__main__":
    if "--generate-textures" in sys.argv:
        idx = sys.argv.index("--generate-textures")
        t_dir = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else DEFAULT_TEX_DIR
        generate_all_textures(t_dir)
    else:
        build_blender_pack(DEFAULT_TEX_DIR, OUT_GLB)
