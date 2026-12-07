#!/usr/bin/env python3
"""Bake a seamless, pole-pinch-free 6-face Galactic Cubemap from ESO's 4K Milky Way panorama.

Mathematical Pipeline (all resampling performed in exact IEC 61966-2-1 linear light):
  1. Linearize sRGB input `game/assets/sky/eso_milky_way_4k.jpg` (4096x2048 equirectangular).
  2. Heal ESO's faint original mosaic background step across the u=0/1 (l=180 deg) wrap seam
     using a C^2 cosine-squared low-frequency background offset (zero alteration to stars).
  3. Project onto a 6-face OpenGL/Vulkan/Godot 4 Cubemap (+X, -X, +Y, -Y, +Z, -Z) in right-handed
     Galactic shader coordinates (gdir.x = +X_gal [l=0,b=0], gdir.y = +Z_gal [b=+90], gdir.z = -Y_gal [l=-90,b=0])
     so that viewing from inside the cubemap with Galactic Center ahead (+X) and NGP up (+Y) places
     Cygnus (l=+90, -Z) to the LEFT and Vela/LMC (l=-90, +Z) to the RIGHT — 100% unmirrored!
     Uses exact 3D Great-Circle Tangential EWA equalization on S^2:
       - Equirectangular pixels have angular footprint (d_theta, d_theta * cos(b)).
       - At high |b|, vertical (radial) sampling quantizes star PSF to ~sigma_0 * d_theta while
         horizontal (tangential) oversampling preserves sharper width ~sigma_0 * d_theta * cos(b),
         turning stars near |b| -> 90 deg into radial needles ("sky butthole").
       - Integrating along the straight great circle perpendicular to each meridian with angular
         Gaussian sigma_extra = sigma_0 * d_theta * sin(|b|) restores exact isotropic variance
         (sigma_rad / sigma_tan = 1.00) using 100% real ESO stars with ZERO curved-parallel arcs.
       - Within 0.25 deg of the exact poles (|b| > 89.75 deg), smoothly blends to an SO(3)-isotropic
         2D geodesic Gaussian disk to remove the r_xz = 0 coordinate singularity.
  4. Encode back to sRGB and save 6 seamless faces (`px, nx, py, ny, pz, nz`) in
     `game/assets/sky/cubemap/` using 4:4:4 JPEG (zero chroma subsampling on pinpoint stars).

Usage:
    py tools/bake_sky_cubemap.py [--face-size 1536] [--sigma 0.46] [--quality 93]
"""

import argparse
import math
import os
import time
import numpy as np
from PIL import Image


def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)


def heal_wrap_seam_background(img_lin: np.ndarray, band_px: int = 48, heal_width: int = 256) -> np.ndarray:
    """Remove ESO's subtle background-level step across the u=0/1 (col 4095 | col 0) mosaic wrap
    without touching star shapes, colors, or positions."""
    H, W, C = img_lin.shape
    out = img_lin.copy()

    # Robust per-row background floor (25th percentile) on left vs right of seam
    bg_left = np.percentile(img_lin[:, W - band_px:, :], 25, axis=1)   # (H, 3)
    bg_right = np.percentile(img_lin[:, :band_px, :], 25, axis=1)      # (H, 3)
    delta = bg_right - bg_left                                         # (H, 3)

    # Smooth delta vertically (sigma = 24 rows) so no row-to-row streaks are introduced
    k_half = 72
    ky = np.arange(-k_half, k_half + 1, dtype=np.float64)
    kw = np.exp(-0.5 * (ky / 24.0) ** 2)
    kw /= kw.sum()
    delta_smooth = np.empty_like(delta)
    for c in range(C):
        padded = np.pad(delta[:, c], k_half, mode="edge")
        delta_smooth[:, c] = np.convolve(padded, kw, mode="valid")

    # C^2-smooth cosine-squared taper over `heal_width` columns on each side of seam
    x = np.arange(heal_width, dtype=np.float64)
    w_right = 0.5 * np.cos(0.5 * math.pi * x / heal_width) ** 2          # 0.5 at col 0 -> 0 at col heal_width
    w_left = 0.5 * np.cos(0.5 * math.pi * (heal_width - 1 - x) / heal_width) ** 2  # 0 -> 0.5 at col W-1

    out[:, :heal_width, :] -= delta_smooth[:, None, :] * w_right[None, :, None]
    out[:, W - heal_width:, :] += delta_smooth[:, None, :] * w_left[None, :, None]
    return np.maximum(out, 0.0)


def sample_equirect_catmull_y_linear_x(img_lin: np.ndarray, dirs: np.ndarray) -> np.ndarray:
    """Sample equirectangular panorama in linear light matching right-handed Galactic gdir
    (gdir.x = +cos b cos l, gdir.y = +sin b, gdir.z = -cos b sin l):
       u = fract(0.5 + atan2(gdir.z, gdir.x) / TAU)  [= 0.5 - l / TAU]
       v = 0.5 - asin(gdir.y) / PI                   [= 0.5 - b / PI]
    Uses Catmull-Rom cubic interpolation vertically to keep radial star PSF sharp, and
    periodic linear interpolation horizontally.
    """
    H, W, C = img_lin.shape
    u = (0.5 + np.arctan2(dirs[..., 2], dirs[..., 0]) / (2.0 * np.pi)) % 1.0
    v = 0.5 - np.arcsin(np.clip(dirs[..., 1], -1.0, 1.0)) / np.pi

    x = u * W - 0.5
    y = v * H - 0.5
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = (x - x0)[..., None]
    fy = (y - y0)[..., None]

    x0w = x0 % W
    x1w = (x0 + 1) % W

    t = fy
    t2 = t * t
    t3 = t2 * t
    w_m1 = -0.5 * t3 + t2 - 0.5 * t
    w_0 = 1.5 * t3 - 2.5 * t2 + 1.0
    w_p1 = -1.5 * t3 + 2.0 * t2 + 0.5 * t
    w_p2 = 0.5 * t3 - 0.5 * t2

    out = np.zeros(dirs.shape[:-1] + (C,), dtype=np.float64)
    for dy, wy in [(-1, w_m1), (0, w_0), (1, w_p1), (2, w_p2)]:
        yc = np.clip(y0 + dy, 0, H - 1)
        row_val = img_lin[yc, x0w] * (1.0 - fx) + img_lin[yc, x1w] * fx
        out += wy * row_val
    return np.maximum(out, 0.0)


def sample_spherical_ewa(
    img_lin: np.ndarray,
    dirs: np.ndarray,
    sigma_target_px: float = 0.46,
    n_tan: int = 15,
) -> np.ndarray:
    """Exact 3D Great-Circle Tangential EWA equalization on S^2 with SO(3)-isotropic pole core."""
    H, W, C = img_lin.shape
    dtheta = math.pi / H
    sigma_target = sigma_target_px * dtheta

    sin_b = np.abs(dirs[..., 1])
    r_xz = np.hypot(dirs[..., 0], dirs[..., 2])
    safe_r = np.maximum(r_xz, 1e-8)

    # Straight great-circle tangent unit vector perpendicular to the meridian
    e_tan = np.stack([-dirs[..., 2] / safe_r, np.zeros_like(safe_r), dirs[..., 0] / safe_r], axis=-1)
    # Meridional tangent unit vector
    e_rad = np.stack([
        -dirs[..., 0] * dirs[..., 1] / safe_r,
        r_xz,
        -dirs[..., 2] * dirs[..., 1] / safe_r,
    ], axis=-1)

    pole_mask = r_xz < 1e-6
    if np.any(pole_mask):
        e_tan[pole_mask] = np.array([1.0, 0.0, 0.0])
        e_rad[pole_mask] = np.array([0.0, 0.0, 1.0])

    # Exact extra tangential angular sigma to equalize equirectangular (d_theta, d_theta*cos b)
    sigma_extra = sigma_target * sin_b

    ts = np.linspace(-2.6, 2.6, n_tan)
    ws = np.exp(-0.5 * ts * ts)
    ws /= ws.sum()

    out = np.zeros(dirs.shape[:-1] + (C,), dtype=np.float64)
    for t, w in zip(ts, ws):
        step = (t * sigma_extra)[..., None]
        d_tap = dirs + step * e_tan
        d_tap /= np.linalg.norm(d_tap, axis=-1, keepdims=True)
        out += w * sample_equirect_catmull_y_linear_x(img_lin, d_tap)

    # Within colatitude < 3*sigma_target (~0.2 deg) of exact NGP/SGP, smoothly blend with a
    # 2D isotropic tangent-disk average so the r_xz -> 0 point has zero directional artifact.
    colat = np.arcsin(np.clip(r_xz, 0.0, 1.0))
    pole_core_mask = colat < (3.0 * sigma_target)
    if np.any(pole_core_mask):
        d_core = dirs[pole_core_mask]
        et_core = e_tan[pole_core_mask]
        er_core = e_rad[pole_core_mask]
        c_core = colat[pole_core_mask]
        # Smoothstep weight: 1 at colat=0 -> 0 at colat=3*sigma_target
        u_w = np.clip(1.0 - c_core / (3.0 * sigma_target), 0.0, 1.0)
        blend = u_w * u_w * (3.0 - 2.0 * u_w)

        # 5x5 isotropic Gaussian quadrature on tangent plane
        g1 = np.linspace(-2.0, 2.0, 5)
        gx, gy = np.meshgrid(g1, g1)
        gx = gx.ravel()
        gy = gy.ravel()
        gw = np.exp(-0.5 * (gx * gx + gy * gy))
        gw /= gw.sum()

        iso_acc = np.zeros((d_core.shape[0], C), dtype=np.float64)
        for sx, sy, w2 in zip(gx, gy, gw):
            dtap = d_core + (sx * sigma_target) * et_core + (sy * sigma_target) * er_core
            dtap /= np.linalg.norm(dtap, axis=-1, keepdims=True)
            iso_acc += w2 * sample_equirect_catmull_y_linear_x(img_lin, dtap)

        out[pole_core_mask] = (
            out[pole_core_mask] * (1.0 - blend[:, None]) + iso_acc * blend[:, None]
        )

    return out


# Standard OpenGL / Vulkan / Godot 4 Cubemap face mapping:
# Layer order: [0: +X, 1: -X, 2: +Y, 3: -Y, 4: +Z, 5: -Z]
# Image coordinates: s = 2*(ix + 0.5)/N - 1 (left->right), t = 2*(iy + 0.5)/N - 1 (top->bottom)
CUBEMAP_FACES = [
    ("px", lambda s, t: np.stack([np.ones_like(s), -t, -s], axis=-1)),
    ("nx", lambda s, t: np.stack([-np.ones_like(s), -t, s], axis=-1)),
    ("py", lambda s, t: np.stack([s, np.ones_like(s), t], axis=-1)),
    ("ny", lambda s, t: np.stack([s, -np.ones_like(s), -t], axis=-1)),
    ("pz", lambda s, t: np.stack([s, -t, np.ones_like(s)], axis=-1)),
    ("nz", lambda s, t: np.stack([-s, -t, -np.ones_like(s)], axis=-1)),
]


def bake_cubemap(
    src_path: str,
    out_dir: str,
    face_size: int = 1536,
    sigma_target_px: float = 0.46,
    jpeg_quality: int = 93,
) -> None:
    t_start = time.time()
    print(f"Loading source equirectangular sky: {src_path}")
    im = Image.open(src_path).convert("RGB")
    arr_srgb = np.asarray(im, dtype=np.float64) / 255.0
    arr_lin = srgb_to_linear(arr_srgb)
    print(f"  Source dimensions: {im.size[0]}x{im.size[1]}")

    print("Healing u=0/1 anticenter mosaic background step in linear light...")
    arr_lin = heal_wrap_seam_background(arr_lin, band_px=48, heal_width=256)

    os.makedirs(out_dir, exist_ok=True)
    coords = (np.arange(face_size, dtype=np.float64) + 0.5) / face_size * 2.0 - 1.0
    ss, tt = np.meshgrid(coords, coords)

    total_bytes = 0
    # Process faces in horizontal row chunks to keep peak RAM low and fast
    chunk_rows = 256
    for name, dir_fn in CUBEMAP_FACES:
        t0 = time.time()
        face_lin = np.empty((face_size, face_size, 3), dtype=np.float64)
        for y0 in range(0, face_size, chunk_rows):
            y1 = min(face_size, y0 + chunk_rows)
            dirs = dir_fn(ss[y0:y1], tt[y0:y1])
            dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
            face_lin[y0:y1] = sample_spherical_ewa(arr_lin, dirs, sigma_target_px=sigma_target_px, n_tan=15)

        face_srgb = linear_to_srgb(face_lin)
        face_u8 = (np.clip(face_srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
        out_path = os.path.join(out_dir, f"{name}.jpg")
        # subsampling=0 (4:4:4) preserves pinpoint star colors with zero chroma smear
        Image.fromarray(face_u8).save(out_path, format="JPEG", quality=jpeg_quality, subsampling=0, optimize=True)
        fsize = os.path.getsize(out_path)
        total_bytes += fsize
        print(f"  Baked {name}.jpg ({face_size}x{face_size}) in {time.time() - t0:.2f}s -> {fsize / 1024.0:.1f} KB")

    print(f"Done! 6 cubemap faces baked to {out_dir} ({total_bytes / (1024.0 * 1024.0):.2f} MB total) in {time.time() - t_start:.1f}s.")


def main() -> None:
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Bake pole-free Galactic 6-face Cubemap from ESO 4K panorama.")
    parser.add_argument("--src", default=os.path.join(repo_root, "game", "assets", "sky", "eso_milky_way_4k.jpg"))
    parser.add_argument("--out", default=os.path.join(repo_root, "game", "assets", "sky", "cubemap"))
    parser.add_argument("--face-size", type=int, default=1536, help="Face width/height in pixels (1536 or 2048)")
    parser.add_argument("--sigma", type=float, default=0.46, help="Target isotropic angular PSF sigma in eq pixels")
    parser.add_argument("--quality", type=int, default=93, help="JPEG quality (4:4:4 subsampling=0)")
    args = parser.parse_args()
    bake_cubemap(args.src, args.out, args.face_size, args.sigma, args.quality)


if __name__ == "__main__":
    main()
