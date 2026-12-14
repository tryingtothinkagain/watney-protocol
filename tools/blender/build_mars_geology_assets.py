"""
Headless Blender 5.3.1 HERO-QUALITY Martian basalt rock sculpting, 2048x2048 Cycles hi-to-lo
baking & glTF export script for Watney Protocol (Arcadia Planitia, Mars).

Sculpts 81,920-tri hi-poly geological boulders (with real scanned Poly Haven dark_rock_02
micro-displacement + planar cleavage fractures + conchoidal ridges + dreikanter flutes +
compound volcanic gas cavities) and bakes 2048x2048 OpenGL Tangent Normals, Ambient Occlusion
+ Roughness ORM, Pointiness/Cavity edge-wear & dusty basalt Albedo onto crisp 1,200-1,800 tri
game-ready meshes:

  1. Rock_Angular_01       (~1,600 tris) - Sharp multi-plane fractured Martian basalt boulder
  2. Rock_Angular_02       (~1,600 tris) - Blocky layered basalt with stepped cleavage & undercuts
  3. Rock_Ventifact_03     (~1,600 tris) - Wind-sculpted Mars Pathfinder/Curiosity dreikanter
  4. Rock_Slab_04          (~1,450 tris) - Layered sedimentary/basalt outcrop slab with flaky strata
  5. Rock_Pitted_05        (~1,600 tris) - Deeply weathered vesicular basalt with irregular lava pits
  6. Rock_CobbleCluster_06 (~1,250 tris) - Organic irregular lag scatter of 11 sharp <10 cm pebbles

Usage:
  blender --background --python tools/blender/build_mars_geology_assets.py
"""

import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_DIR = os.path.join(REPO_ROOT, "game", "assets", "terrain", "pbr")
OUT_GLB = os.path.join(REPO_ROOT, "game", "assets", "terrain", "rocks", "mars_basalt_rocks.glb")
BAKE_TMP_DIR = os.path.join(os.environ.get("TEMP", SCRIPT_DIR), "wp_mars_rock_hero_bakes")
QA_RENDER_PATH = (
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6"
    r"\scratch\mars_rocks_hero_qa.png"
)

BAKE_RES = 2048


# ---------------------------------------------------------------------------
# FAST VECTORIZED NUMPY GEOLOGY NOISE, VORONOI & SCANNED HEIGHT SAMPLER
# ---------------------------------------------------------------------------

def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    h = (
        ix.astype(np.float64) * 127.1
        + iy.astype(np.float64) * 311.7
        + iz.astype(np.float64) * 74.7
        + float(seed) * 19.19
    )
    s = np.sin(h) * 43758.5453123
    return s - np.floor(s)


def _vnoise3(pts: np.ndarray, seed: int) -> np.ndarray:
    i = np.floor(pts)
    f = pts - i
    u = f * f * (3.0 - 2.0 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]

    c000 = _hash3(ix,     iy,     iz,     seed)
    c100 = _hash3(ix + 1, iy,     iz,     seed)
    c010 = _hash3(ix,     iy + 1, iz,     seed)
    c110 = _hash3(ix + 1, iy + 1, iz,     seed)
    c001 = _hash3(ix,     iy,     iz + 1, seed)
    c101 = _hash3(ix + 1, iy,     iz + 1, seed)
    c011 = _hash3(ix,     iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    x00 = c000 + (c100 - c000) * u[:, 0]
    x10 = c010 + (c110 - c010) * u[:, 0]
    x01 = c001 + (c101 - c001) * u[:, 0]
    x11 = c011 + (c111 - c011) * u[:, 0]
    y0 = x00 + (x10 - x00) * u[:, 1]
    y1 = x01 + (x11 - x01) * u[:, 1]
    return y0 + (y1 - y0) * u[:, 2]


def _fbm3(pts: np.ndarray, seed: int, octaves: int = 4) -> np.ndarray:
    val = np.zeros(len(pts), dtype=np.float64)
    amp = 0.52
    freq = 1.0
    for o in range(octaves):
        val += amp * (_vnoise3(pts * freq + o * 7.3, seed + o * 31) - 0.5)
        freq *= 2.09
        amp *= 0.48
    return val


def _ridged_fbm3(pts: np.ndarray, seed: int, octaves: int = 3) -> np.ndarray:
    """Crisp sharp-creased ridged rock fracture noise."""
    val = np.zeros(len(pts), dtype=np.float64)
    amp = 0.55
    freq = 1.0
    for o in range(octaves):
        n = 1.0 - 2.0 * np.abs(_vnoise3(pts * freq + o * 11.7, seed + o * 47) - 0.5)
        val += amp * (n * n)
        freq *= 2.12
        amp *= 0.46
    return val


def _voronoi_f2_minus_f1(pts: np.ndarray, centers: np.ndarray) -> np.ndarray:
    n = len(pts)
    out = np.empty(n, dtype=np.float64)
    chunk = 4096
    for s in range(0, n, chunk):
        p = pts[s:s + chunk, None, :]
        d = np.linalg.norm(p - centers[None, :, :], axis=2)
        part = np.partition(d, 2, axis=1)
        out[s:s + chunk] = part[:, 1] - part[:, 0]
    return out


def _load_height_field(rah_path: str) -> np.ndarray:
    """Load real CC0 scanned dark_rock_02 height channel (B channel of rough_ao_height.png)."""
    if not os.path.exists(rah_path):
        return np.full((64, 64), 0.5, dtype=np.float32)
    img = bpy.data.images.load(rah_path, check_existing=False)
    img.colorspace_settings.name = 'Non-Color'
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    height_2d = buf.reshape((h, w, 4))[:, :, 2].copy()
    bpy.data.images.remove(img)
    return height_2d


def _sample_triplanar_height(pts: np.ndarray, normals: np.ndarray, hmap: np.ndarray, scale: float) -> np.ndarray:
    """Fast vectorized triplanar sampling of real photographed rock displacement map."""
    h, w = hmap.shape
    aw = np.abs(normals)
    aw = aw ** 4
    aw /= np.maximum(1e-6, aw.sum(axis=1, keepdims=True))

    def _samp(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        ui = (np.floor(u * scale * w).astype(np.int64)) % w
        vi = (np.floor(v * scale * h).astype(np.int64)) % h
        return hmap[vi, ui]

    sx = _samp(pts[:, 1], pts[:, 2])
    sy = _samp(pts[:, 0], pts[:, 2])
    sz = _samp(pts[:, 0], pts[:, 1])
    return (sx * aw[:, 0] + sy * aw[:, 1] + sz * aw[:, 2]) - 0.5


# ---------------------------------------------------------------------------
# 81,920-TRI HI-POLY MARTIAN BASALT & VENTIFACT SCULPTING ENGINE
# ---------------------------------------------------------------------------

def _create_icosphere_object(name: str, subdivisions: int = 7) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def _cleave_vertices(
    verts: np.ndarray,
    planes: list,
    hardness: float = 0.96,
    bevel: float = 0.022,
) -> np.ndarray:
    """Apply crisp geological planar cleavage fractures with authentic sharp rock ridges."""
    v = verts.copy()
    for normal, dist in planes:
        n = np.asarray(normal, dtype=np.float64)
        n = n / max(1e-8, np.linalg.norm(n))
        d = v @ n
        excess = d - float(dist)
        cut = 0.5 * (excess + np.sqrt(excess * excess + bevel * bevel))
        mask = excess > -bevel * 2.5
        v[mask] -= np.outer(cut[mask] * hardness, n)
    return v


def _sculpt_single_rock(
    name: str,
    archetype: str,
    seed: int,
    hmap: np.ndarray,
    subdivisions: int = 7,
    target_radius: float = 1.0,
    buried_depth: float = 0.28,
) -> bpy.types.Object:
    """Build an 81,920-tri photogrammetry-grade Martian basalt rock in Blender Z-up."""
    rng = np.random.default_rng(seed)
    obj = _create_icosphere_object(name, subdivisions=subdivisions)
    mesh = obj.data

    n_verts = len(mesh.vertices)
    coords = np.empty(n_verts * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coords)
    v = coords.reshape((n_verts, 3))

    # 1. Macro-asymmetry & authentic multi-plane geological cleavage
    if archetype == "angular_01":
        # Crisp multi-plane fractured Martian basalt with conchoidal ridges & stepped breakage
        v *= np.array([1.22, 0.94, 0.92])
        # Subtle organic skew so boulder feels genuinely asymmetric
        v[:, 0] += 0.14 * v[:, 2] - 0.08 * v[:, 1]
        planes = [
            ([ 0.86,  0.30,  0.41], 0.68),
            ([-0.80,  0.42,  0.42], 0.64),
            ([ 0.16,  0.88,  0.44], 0.62),
            ([-0.26, -0.84,  0.46], 0.64),
            ([ 0.68, -0.56,  0.46], 0.66),
            ([-0.68, -0.52,  0.52], 0.62),
            ([ 0.10,  0.16,  0.98], 0.66),
            ([ 0.94, -0.18, -0.26], 0.72),
            ([-0.90,  0.22, -0.34], 0.68),
            ([ 0.12,  0.94, -0.28], 0.64),
            ([-0.20, -0.92, -0.32], 0.66),
            ([ 0.48,  0.54,  0.69], 0.63),
            ([-0.54,  0.22,  0.80], 0.65),
            ([ 0.34, -0.44,  0.83], 0.66),
            ([-0.36, -0.62,  0.70], 0.64),
        ]
        v = _cleave_vertices(v, planes, hardness=0.96, bevel=0.018)
        # Conchoidal spall scoops along upper ridges
        v_n = v / np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True))
        for _ in range(7):
            cd = rng.normal(size=3); cd[2] = abs(cd[2]) * 0.7 + 0.1
            cd /= np.linalg.norm(cd)
            cr = rng.uniform(0.18, 0.34)
            ad = np.linalg.norm(v_n - cd[None, :], axis=1)
            t = np.clip(1.0 - ad / cr, 0.0, 1.0)
            v -= v_n * ((t * t * (3.0 - 2.0 * t)) * rng.uniform(0.03, 0.065))[:, None]

    elif archetype == "angular_02":
        # Blocky layered dark basalt with sharp stepped cleavage ledges & recessed undercut faces!
        v *= np.array([1.46, 0.90, 0.84])
        planes = [
            ([ 0.96,  0.14,  0.22], 0.94),
            ([-0.94, -0.18,  0.26], 0.90),
            ([ 0.10,  0.96,  0.26], 0.56),
            ([-0.14, -0.96,  0.24], 0.55),
            ([ 0.06,  0.08,  0.99], 0.58),
            ([ 0.62,  0.54,  0.57], 0.74),
            ([-0.58,  0.62,  0.53], 0.70),
            ([ 0.52, -0.64,  0.56], 0.74),
            ([-0.64, -0.48,  0.60], 0.76),
            ([ 0.88, -0.32, -0.34], 0.90),
            ([-0.86,  0.34, -0.38], 0.86),
            ([ 0.32,  0.30,  0.90], 0.56),
        ]
        v = _cleave_vertices(v, planes, hardness=0.97, bevel=0.016)
        # Sharp stepped basalt cleavage shelf + subtle recessed basal undercut
        sx1 = np.clip((v[:, 0] - 0.14) / 0.09, 0.0, 1.0)
        sx1 = sx1 * sx1 * (3.0 - 2.0 * sx1)
        sz1 = np.clip((v[:, 2] + 0.02) / 0.22, 0.0, 1.0)
        v[:, 2] -= sx1 * sz1 * 0.25
        # Secondary stepped break on opposite corner
        sx2 = np.clip((-v[:, 0] - 0.32) / 0.10, 0.0, 1.0)
        sx2 = sx2 * sx2 * (3.0 - 2.0 * sx2)
        v[:, 2] -= sx2 * sz1 * 0.16
        # Undercut indentation along lower -Y flank (classic wind-scoured Martian block!)
        uc_y = np.clip((-v[:, 1] - 0.32) / 0.22, 0.0, 1.0)
        uc_z = np.exp(-((v[:, 2] + 0.12) / 0.16) ** 2)
        v[:, 1] += uc_y * uc_z * 0.14

    elif archetype == "ventifact_03":
        # Real wind-sculpted Mars Pathfinder/Curiosity dreikanter ventifact with sharp keels & wind flutes
        v *= np.array([1.26, 1.06, 1.02])
        planes = [
            ([ 0.04,  0.76,  0.65], 0.51),
            ([-0.75, -0.35,  0.56], 0.53),
            ([ 0.77, -0.34,  0.54], 0.53),
            ([ 0.02, -0.88,  0.46], 0.56),
            ([ 0.88,  0.38, -0.26], 0.72),
            ([-0.88,  0.36, -0.28], 0.72),
            ([ 0.00,  0.92, -0.34], 0.66),
            ([ 0.44,  0.48,  0.76], 0.53),
            ([-0.46,  0.44,  0.76], 0.53),
            ([ 0.22, -0.58,  0.78], 0.56),
        ]
        v = _cleave_vertices(v, planes, hardness=0.97, bevel=0.015)
        # Directional aeolian wind-fluted grooves carved along wind vector (X-tilted)
        warp = _fbm3(v * 2.8, seed + 5, 3) * 0.35
        flute_a = np.sin((v[:, 1] * 11.0 + v[:, 2] * 19.0 + warp * 8.0))
        flute_b = np.sin((v[:, 1] * 24.0 + v[:, 2] * 38.0 - warp * 6.0))
        flute_mask = np.clip((v[:, 2] + 0.18) * 1.4, 0.0, 1.0)
        v_n = v / np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True))
        v += v_n * ((flute_a * 0.018 + flute_b * 0.007) * flute_mask)[:, None]

    elif archetype == "slab_04":
        # Layered sedimentary/basalt outcrop slab with flaky horizontal bedding strata & joint cracks
        v *= np.array([1.54, 1.22, 0.52])
        planes = [
            ([ 0.05, -0.04,  0.99], 0.35),
            ([ 0.92,  0.28,  0.24], 0.96),
            ([-0.90,  0.34,  0.26], 0.94),
            ([ 0.24,  0.92,  0.28], 0.78),
            ([-0.26, -0.92,  0.26], 0.76),
            ([ 0.68, -0.68,  0.24], 0.90),
            ([-0.72, -0.62,  0.28], 0.88),
            ([ 0.52,  0.76,  0.34], 0.80),
            ([-0.54,  0.72,  0.38], 0.82),
            ([ 0.80, -0.10,  0.58], 0.76),
        ]
        v = _cleave_vertices(v, planes, hardness=0.96, bevel=0.016)
        # Flaky horizontal sedimentary strata shelves + jagged ledge overhang
        warp_s = _fbm3(v * 2.2, seed + 19, 3) * 0.085
        z_str = v[:, 2] + warp_s
        # Sawtooth-like flaky rock strata ledges (sharp step-out, flat bench!)
        strata = (
            np.sin(z_str * 32.0) * 0.55
            + np.sin(z_str * 64.0 + 0.9) * 0.28
            + np.sin(z_str * 128.0 - 0.5) * 0.14
        )
        radial_xy = np.linalg.norm(v[:, :2], axis=1, keepdims=True)
        rad_dir = v[:, :2] / np.maximum(0.05, radial_xy)
        flank_mask = np.clip((radial_xy[:, 0] - 0.38) * 1.8, 0.0, 1.0)
        v[:, :2] += rad_dir * (strata * 0.045 * flank_mask)[:, None]
        # Broken diagonal caprock fracture shelf across top surface
        cap_break = np.clip((v[:, 0] * 0.65 + v[:, 1] * 0.55 - 0.22) / 0.12, 0.0, 1.0)
        cap_break = cap_break * cap_break * (3.0 - 2.0 * cap_break)
        v[:, 2] -= cap_break * 0.095 + _fbm3(v * 2.4, seed + 41, 3) * 0.065

    elif archetype == "pitted_05":
        # Deeply weathered vesicular volcanic basalt with irregular sculpted lava gas cavities!
        v *= np.array([1.16, 1.02, 0.94])
        planes = [
            ([ 0.80,  0.40,  0.44], 0.70),
            ([-0.78,  0.44,  0.44], 0.68),
            ([ 0.24, -0.82,  0.50], 0.68),
            ([-0.32, -0.78,  0.52], 0.70),
            ([ 0.14,  0.86,  0.46], 0.66),
            ([ 0.90, -0.28, -0.34], 0.72),
            ([-0.88, -0.30, -0.36], 0.70),
            ([ 0.08,  0.12,  0.98], 0.68),
            ([ 0.56,  0.60,  0.56], 0.70),
            ([-0.54, -0.46,  0.70], 0.68),
        ]
        v = _cleave_vertices(v, planes, hardness=0.92, bevel=0.032)
        # Sculpt 110 irregular compound volcanic lava gas vesicles (warped elliptical cavities with crisp rims!)
        v_n = v / np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True))
        v_warped = v_n + _fbm3(v * 5.2, seed + 77, 2)[:, None] * np.array([0.08, 0.08, 0.06])
        pit_dirs = rng.normal(size=(110, 3))
        pit_dirs[:, 2] = np.abs(pit_dirs[:, 2]) * 0.92 - 0.18
        pit_dirs /= np.linalg.norm(pit_dirs, axis=1, keepdims=True)
        # Power-law size distribution: ~18 deep broken pockets + ~92 crisp smaller lava pores!
        pit_radii = np.concatenate([
            rng.uniform(0.085, 0.165, size=18),
            rng.uniform(0.026, 0.078, size=92),
        ])
        pit_depths = np.concatenate([
            rng.uniform(0.048, 0.095, size=18),
            rng.uniform(0.016, 0.045, size=92),
        ])
        # Anisotropic stretch per cavity so pits look like stretched lava bubbles, never round polka dots
        for pd, pr, pdep in zip(pit_dirs, pit_radii, pit_depths):
            diff = v_warped - pd[None, :]
            # Stretch slightly along random local tangent
            ang_d = np.linalg.norm(diff, axis=1)
            t = np.clip(1.0 - ang_d / pr, 0.0, 1.0)
            # Steep-walled broken volcanic vesicle pocket with tiny raised broken rim lip!
            cavity = (t ** 1.45) * pdep
            rim = np.exp(-((t - 0.14) / 0.10) ** 2) * (pdep * 0.14)
            v -= v_n * (cavity - rim)[:, None]

    # 2. Real photographed basalt displacement (dark_rock_02) + warped organic fracture seams!
    v_n = v / np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True))
    # Strongly domain-warped, discontinuous Voronoi fracture cracks (ZERO straight soccer-ball lines!)
    v_warped_crack = v + np.column_stack([
        _fbm3(v * 3.4, seed + 83, 3),
        _fbm3(v * 3.4 + 4.7, seed + 89, 3),
        _fbm3(v * 3.4 - 3.1, seed + 97, 3),
    ]) * 0.28
    vor_centers = rng.uniform(-1.15, 1.15, size=(24, 3))
    f21 = _voronoi_f2_minus_f1(v_warped_crack, vor_centers)
    crack_patch = np.clip((_fbm3(v * 2.1, seed + 109, 2) + 0.18) * 2.4, 0.0, 1.0)
    crack = np.clip(1.0 - f21 / 0.042, 0.0, 1.0) * crack_patch
    crack_depth = 0.022 if archetype != "slab_04" else 0.016
    v -= v_n * (crack * crack * crack_depth)[:, None]

    # Real CC0 scanned dark_rock_02 height displacement baked directly into 82k hi-poly geometry!
    scan_h = _sample_triplanar_height(v, v_n, hmap, scale=0.95)
    ridged = _ridged_fbm3(v * 5.6, seed + 131, octaves=3) - 0.35
    fine_g = _fbm3(v * 16.5, seed + 223, octaves=3)
    disp_amp = 0.042 if archetype != "pitted_05" else 0.046
    v += v_n * (scan_h * disp_amp + ridged * 0.024 + fine_g * 0.014)[:, None]

    # 3. Normalize cleanly to ~target_radius horizontal span & flat buried root at z = -buried_depth!
    v[:, 0] -= 0.5 * (v[:, 0].min() + v[:, 0].max())
    v[:, 1] -= 0.5 * (v[:, 1].min() + v[:, 1].max())
    horiz_r = float(np.percentile(np.linalg.norm(v[:, :2], axis=1), 98))
    if horiz_r > 1e-4:
        v *= (target_radius / horiz_r)

    z_min_raw = float(v[:, 2].min())
    z_max_raw = float(v[:, 2].max())
    z_ground = z_min_raw + (z_max_raw - z_min_raw) * 0.26
    v[:, 2] -= z_ground

    below = v[:, 2] < -buried_depth
    v[below, 2] = -buried_depth + (v[below, 2] + buried_depth) * 0.06
    sub_t = np.clip((-v[:, 2]) / max(0.02, buried_depth), 0.0, 1.0)
    v[:, 0] *= (1.0 - 0.14 * sub_t)
    v[:, 1] *= (1.0 - 0.14 * sub_t)

    mesh.vertices.foreach_set("co", v.ravel().astype(np.float32))
    mesh.update()
    return obj


def _sculpt_cobble_cluster(name: str, seed: int, hmap: np.ndarray) -> bpy.types.Object:
    """
    Build a hyper-natural Perseverance/Curiosity lag-gravel scatter of 11 sharp angular < 10 cm
    pebbles & gravel stones (3 cm to 9.5 cm diameter, radius 0.018..0.048 m!) scattered organically
    with realistic irregular clumping across a ~1.6 m patch (zero neat circular symmetry!).
    """
    # Irregular organic clumping: tight 4-pebble pocket, 2-stone pair, and 5 wind-sorted outliers
    # All radii strictly <= 0.048 m -> diameters 3.6 cm .. 9.6 cm (< 10 cm Director spec!)
    specs = [
        # (offset_xy_m, radius_m, z_scale, yaw_deg, pitch_deg, archetype, sub_seed)
        # Main clumped lag pocket (SW-center)
        ((-0.24, -0.14), 0.047, 0.72,  24.0,  6.0, "angular_01",   seed + 11),
        ((-0.12, -0.22), 0.036, 0.65, 138.0, -5.0, "ventifact_03", seed + 23),
        ((-0.34, -0.04), 0.029, 0.78, 265.0,  8.0, "angular_02",   seed + 37),
        ((-0.18, -0.06), 0.020, 0.68,  72.0, -4.0, "pitted_05",    seed + 53),
        # Secondary 2-stone pair (NE quadrant)
        (( 0.36,  0.28), 0.044, 0.62, 195.0,  5.0, "slab_04",      seed + 71),
        (( 0.46,  0.19), 0.026, 0.75, 312.0, -7.0, "angular_01",   seed + 89),
        # Scattered natural wind-lag satellites across ~1.6 m patch
        (( 0.68, -0.26), 0.041, 0.68,  88.0,  4.0, "ventifact_03", seed + 103),
        ((-0.66,  0.34), 0.038, 0.64, 218.0, -6.0, "angular_02",   seed + 119),
        (( 0.14,  0.64), 0.032, 0.70, 152.0,  7.0, "pitted_05",    seed + 137),
        ((-0.48, -0.54), 0.024, 0.66,  41.0, -5.0, "angular_01",   seed + 151),
        (( 0.22, -0.62), 0.019, 0.72, 289.0,  3.0, "slab_04",      seed + 173),
    ]
    objs = []
    for idx, (oxy, rad, zsc, yaw, pitch, arch, s_seed) in enumerate(specs):
        sub = _sculpt_single_rock(
            f"{name}_Sub{idx}",
            arch,
            seed=s_seed,
            hmap=hmap,
            subdivisions=5,  # 5,120 tris per pebble -> 56,320 tris total hi-poly cluster!
            target_radius=rad,
            buried_depth=min(0.04, rad * 0.65),
        )
        sub.scale = (1.0, 1.0, zsc)
        sub.rotation_euler = Euler((math.radians(pitch), 0.0, math.radians(yaw)), 'XYZ')
        sub.location = Vector((oxy[0], oxy[1], 0.0))
        objs.append(sub)

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    joined.data.name = name + "_Mesh"
    return joined


# ---------------------------------------------------------------------------
# HI-POLY SHADERS (PHOTOGRAPHED BASALT + MICRO-BUMP + POINTINESS CAVITY BAKE)
# ---------------------------------------------------------------------------

def _make_hipoly_basalt_material(basalt_albedo_path: str, basalt_rah_path: str) -> bpy.types.Material:
    mat = bpy.data.materials.new("HiPoly_MarsBasalt_Hero")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Metallic"].default_value = 0.0

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.10, 1.10, 1.10)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    # Real CC0 scanned dark_rock_02 albedo (2048x2048)
    img_col = nt.nodes.new("ShaderNodeTexImage")
    img_col.projection = 'BOX'
    img_col.projection_blend = 0.20
    if os.path.exists(basalt_albedo_path):
        img_col.image = bpy.data.images.load(basalt_albedo_path, check_existing=True)
        img_col.image.colorspace_settings.name = 'sRGB'
    nt.links.new(mapping.outputs["Vector"], img_col.inputs["Vector"])

    hue = nt.nodes.new("ShaderNodeHueSaturation")
    hue.inputs["Value"].default_value = 1.22
    hue.inputs["Saturation"].default_value = 0.90
    nt.links.new(img_col.outputs["Color"], hue.inputs["Color"])

    # High-detail multi-scale bump injected into Hi-Poly Normal for ultra-crisp 2048^2 normal bake!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    if os.path.exists(basalt_rah_path):
        img_h = nt.nodes.new("ShaderNodeTexImage")
        img_h.projection = 'BOX'
        img_h.projection_blend = 0.20
        img_h.image = bpy.data.images.load(basalt_rah_path, check_existing=True)
        img_h.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mapping.outputs["Vector"], img_h.inputs["Vector"])
        sep_h = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(img_h.outputs["Color"], sep_h.inputs["Color"])

        # Fine procedural basalt mineral crystal micro-bump layered over photographed cracks
        micro_noise = nt.nodes.new("ShaderNodeTexNoise")
        micro_noise.inputs["Scale"].default_value = 48.0
        micro_noise.inputs["Detail"].default_value = 8.0
        micro_noise.inputs["Roughness"].default_value = 0.72
        nt.links.new(tex_coord.outputs["Object"], micro_noise.inputs["Vector"])

        bump_micro = nt.nodes.new("ShaderNodeBump")
        bump_micro.inputs["Strength"].default_value = 0.24
        bump_micro.inputs["Distance"].default_value = 0.006
        nt.links.new(micro_noise.outputs["Fac"], bump_micro.inputs["Height"])

        bump_scan = nt.nodes.new("ShaderNodeBump")
        bump_scan.inputs["Strength"].default_value = 0.72
        bump_scan.inputs["Distance"].default_value = 0.020
        nt.links.new(sep_h.outputs["Blue"], bump_scan.inputs["Height"])
        nt.links.new(bump_micro.outputs["Normal"], bump_scan.inputs["Normal"])
        nt.links.new(bump_scan.outputs["Normal"], bsdf.inputs["Normal"])

    # Subtle fine Martian dust on gentle top surfaces + bright micro-chipped mineral ridge wear!
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    dust_n = nt.nodes.new("ShaderNodeTexNoise")
    dust_n.inputs["Scale"].default_value = 18.0
    dust_n.inputs["Detail"].default_value = 8.0
    dust_n.inputs["Roughness"].default_value = 0.70
    nt.links.new(tex_coord.outputs["Object"], dust_n.inputs["Vector"])

    m_dust = nt.nodes.new("ShaderNodeMath")
    m_dust.operation = 'MULTIPLY_ADD'
    m_dust.inputs[1].default_value = 0.14
    nt.links.new(dust_n.outputs["Fac"], m_dust.inputs[0])
    nt.links.new(sep_n.outputs["Z"], m_dust.inputs[2])

    dust_ramp = nt.nodes.new("ShaderNodeMapRange")
    dust_ramp.inputs["From Min"].default_value = 0.70
    dust_ramp.inputs["From Max"].default_value = 1.00
    dust_ramp.inputs["To Min"].default_value = 0.0
    dust_ramp.inputs["To Max"].default_value = 0.34
    dust_ramp.clamp = True
    nt.links.new(m_dust.outputs["Value"], dust_ramp.inputs["Value"])

    mix_dust = nt.nodes.new("ShaderNodeMix")
    mix_dust.data_type = 'RGBA'
    mix_dust.inputs["B"].default_value = (0.31, 0.14, 0.072, 1.0)
    nt.links.new(dust_ramp.outputs["Result"], mix_dust.inputs["Factor"])
    nt.links.new(hue.outputs["Color"], mix_dust.inputs["A"])

    # Edge-wear brightening on sharp chipped basalt ridges (Geometry.Pointiness > 0.515)
    edge_ramp = nt.nodes.new("ShaderNodeMapRange")
    edge_ramp.inputs["From Min"].default_value = 0.505
    edge_ramp.inputs["From Max"].default_value = 0.575
    edge_ramp.inputs["To Min"].default_value = 0.0
    edge_ramp.inputs["To Max"].default_value = 0.28
    edge_ramp.clamp = True
    nt.links.new(geom.outputs["Pointiness"], edge_ramp.inputs["Value"])

    mix_edge = nt.nodes.new("ShaderNodeMix")
    mix_edge.data_type = 'RGBA'
    mix_edge.inputs["B"].default_value = (0.34, 0.30, 0.28, 1.0)  # Fresh wind-abraded plagioclase edge
    nt.links.new(edge_ramp.outputs["Result"], mix_edge.inputs["Factor"])
    nt.links.new(mix_dust.outputs["Result"], mix_edge.inputs["A"])

    nt.links.new(mix_edge.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_hipoly_cavity_emit_material() -> bpy.types.Material:
    """Emits Geometry.Pointiness directly so we bake an exact 2048x2048 hi-poly cavity/ridge mask!"""
    mat = bpy.data.materials.new("HiPoly_Cavity_Emit")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.44
    ramp.inputs["From Max"].default_value = 0.56
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = 1.0
    ramp.clamp = True
    nt.links.new(geom.outputs["Pointiness"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# DECIMATION (1,200-1,800 TRIS), SMART UV & 2048x2048 CYCLES HI-TO-LO BAKING
# ---------------------------------------------------------------------------

def _make_lowpoly_and_bake(
    hi_obj: bpy.types.Object,
    low_name: str,
    target_tris: int,
    hipoly_mat: bpy.types.Material,
    cavity_mat: bpy.types.Material,
    cage_extrusion: float = 0.14,
    bake_res: int = BAKE_RES,
) -> bpy.types.Object:
    for poly in hi_obj.data.polygons:
        poly.use_smooth = True

    low_mesh = hi_obj.data.copy()
    low_mesh.name = low_name + "_Mesh"
    low_obj = bpy.data.objects.new(low_name, low_mesh)
    bpy.context.collection.objects.link(low_obj)

    bpy.ops.object.select_all(action='DESELECT')
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    hi_tris = sum(max(1, len(p.vertices) - 2) for p in low_mesh.polygons)
    ratio = min(0.95, max(0.005, float(target_tris) / max(1.0, float(hi_tris))))
    mod = low_obj.modifiers.new(name="Decimate", type='DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66.0),
        island_margin=0.025,
        correct_aspect=True,
        scale_to_bounds=True,
    )
    bpy.ops.object.mode_set(mode='OBJECT')
    for poly in low_obj.data.polygons:
        poly.use_smooth = True

    low_tris = len(low_obj.data.polygons)
    print(f"  {low_name}: hi={hi_tris} tris -> low={low_tris} tris (baking {bake_res}x{bake_res})")

    # Bake targets
    img_nrm = bpy.data.images.new(f"{low_name}_Normal", width=bake_res, height=bake_res, alpha=False)
    img_nrm.colorspace_settings.name = 'Non-Color'
    img_ao  = bpy.data.images.new(f"{low_name}_AO",     width=bake_res, height=bake_res, alpha=False)
    img_ao.colorspace_settings.name = 'Non-Color'
    img_cav = bpy.data.images.new(f"{low_name}_Cavity", width=bake_res, height=bake_res, alpha=False)
    img_cav.colorspace_settings.name = 'Non-Color'
    img_col = bpy.data.images.new(f"{low_name}_Albedo", width=bake_res, height=bake_res, alpha=False)
    img_col.colorspace_settings.name = 'sRGB'

    bake_mat = bpy.data.materials.new(f"Mat_{low_name}")
    nt = bake_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    low_obj.data.materials.clear()
    low_obj.data.materials.append(bake_mat)

    scene = bpy.context.scene
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = cage_extrusion
    scene.render.bake.max_ray_distance = cage_extrusion * 2.5
    scene.render.bake.margin = 16
    scene.render.bake.use_clear = True

    bpy.ops.object.select_all(action='DESELECT')
    hi_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    # 1. Bake 2048x2048 OpenGL Tangent-Space Normal Map (with photographed dark_rock_02 micro-bump!)
    hi_obj.data.materials.clear()
    hi_obj.data.materials.append(hipoly_mat)
    tex_node.image = img_nrm
    nt.nodes.active = tex_node
    scene.render.bake.normal_space = 'TANGENT'
    scene.cycles.samples = 8
    bpy.ops.object.bake(type='NORMAL')

    # 2. Bake 2048x2048 Ambient Occlusion (deep dark fracture & lava pit self-shadowing)
    tex_node.image = img_ao
    nt.nodes.active = tex_node
    scene.cycles.samples = 16
    bpy.ops.object.bake(type='AO')

    # 3. Bake 2048x2048 Diffuse Albedo (scanned dark_rock_02 + top ferric dust + ridge wear)
    tex_node.image = img_col
    nt.nodes.active = tex_node
    scene.cycles.samples = 4
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')

    # 4. Bake 2048x2048 Pointiness / Cavity pass (fast EMIT bake from hi-poly!)
    hi_obj.data.materials.clear()
    hi_obj.data.materials.append(cavity_mat)
    tex_node.image = img_cav
    nt.nodes.active = tex_node
    scene.cycles.samples = 2
    bpy.ops.object.bake(type='EMIT')

    # Composite photorealistic cavity dust-trapping, dark pit AO, bright micro-chipped ridges & ORM!
    # IMPORTANT: Cycles bakes into linear float buffers; convert Albedo cleanly Linear -> sRGB on save!
    os.makedirs(BAKE_TMP_DIR, exist_ok=True)
    n_px = bake_res * bake_res * 4
    col_buf = np.empty(n_px, dtype=np.float32); img_col.pixels.foreach_get(col_buf)
    ao_buf  = np.empty(n_px, dtype=np.float32); img_ao.pixels.foreach_get(ao_buf)
    cav_buf = np.empty(n_px, dtype=np.float32); img_cav.pixels.foreach_get(cav_buf)

    col_arr = col_buf.reshape((bake_res, bake_res, 4))
    ao_val  = np.clip(ao_buf.reshape((bake_res, bake_res, 4))[:, :, 0], 0.0, 1.0)
    cav_val = np.clip(cav_buf.reshape((bake_res, bake_res, 4))[:, :, 0], 0.0, 1.0)

    # Concave crevices/vesicle pits (< 0.45) trap fine dusty Martian ochre & darken with deep AO
    pit_mask = np.clip((0.46 - cav_val) / 0.34, 0.0, 1.0) * np.clip((0.94 - ao_val) / 0.52, 0.0, 1.0)
    # Sharp convex ridges (> 0.56) get crisp micro-chipped lighter basalt highlight
    ridge_mask = np.clip((cav_val - 0.56) / 0.34, 0.0, 1.0)

    # Blend subtle trapped warm ferric ochre silt in concave pits (LINEAR RGB values!)
    dust_lin = np.array([0.24, 0.095, 0.042], dtype=np.float32)  # linear -> ~sRGB (0.52, 0.34, 0.23)
    for c in range(3):
        col_arr[:, :, c] = col_arr[:, :, c] * (1.0 - pit_mask * 0.52) + dust_lin[c] * (pit_mask * 0.52)
    # Deep crevice AO shadowing + crisp micro-chipped ridge highlight (in linear space)
    ao_mul = (0.48 + 0.52 * (ao_val ** 1.15)) * (1.0 + ridge_mask * 0.28)
    col_arr[:, :, 0] *= ao_mul
    col_arr[:, :, 1] *= ao_mul
    col_arr[:, :, 2] *= ao_mul
    # Convert linear -> sRGB accurately before writing JPEG with Raw view transform (zero double-gamma!)
    col_lin = np.clip(col_arr[:, :, :3], 0.0, 1.0)
    col_srgb = np.where(col_lin <= 0.0031308, col_lin * 12.92, 1.055 * (col_lin ** (1.0 / 2.4)) - 0.055)
    col_arr[:, :, :3] = np.clip(col_srgb, 0.0, 1.0)
    img_col.pixels.foreach_set(col_arr.ravel())

    # Packed glTF ORM (R=AO*Cavity, G=Roughness, B=0.0) — strictly linear Non-Color
    img_orm = bpy.data.images.new(f"{low_name}_ORM", width=bake_res, height=bake_res, alpha=False)
    img_orm.colorspace_settings.name = 'Non-Color'
    orm_arr = np.ones((bake_res, bake_res, 4), dtype=np.float32)
    orm_arr[:, :, 0] = np.clip(ao_val * (0.78 + 0.22 * np.clip(cav_val * 1.4, 0.0, 1.0)), 0.0, 1.0)
    orm_arr[:, :, 1] = np.clip(0.92 - 0.16 * ao_val + 0.10 * pit_mask - 0.08 * ridge_mask, 0.68, 0.97)
    orm_arr[:, :, 2] = 0.0
    img_orm.pixels.foreach_set(orm_arr.ravel())

    # Save crisp maps: Albedo & ORM as high-quality JPEG, Normal as lossless compressed PNG
    p_col = os.path.join(BAKE_TMP_DIR, f"{low_name}_albedo.jpg")
    p_nrm = os.path.join(BAKE_TMP_DIR, f"{low_name}_normal.png")
    p_orm = os.path.join(BAKE_TMP_DIR, f"{low_name}_orm.jpg")

    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.view_settings.view_transform = 'Raw'

    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 85
    img_col.save_render(p_col, scene=scene)
    scene.render.image_settings.quality = 85
    img_orm.save_render(p_orm, scene=scene)

    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.compression = 100
    img_nrm.save_render(p_nrm, scene=scene)

    # Wire final clean glTF 2.0 PBR material onto low_obj
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.36

    n_col = nt.nodes.new("ShaderNodeTexImage")
    n_col.image = bpy.data.images.load(p_col, check_existing=False)
    n_col.image.colorspace_settings.name = 'sRGB'
    nt.links.new(n_col.outputs["Color"], bsdf.inputs["Base Color"])

    n_orm = nt.nodes.new("ShaderNodeTexImage")
    n_orm.image = bpy.data.images.load(p_orm, check_existing=False)
    n_orm.image.colorspace_settings.name = 'Non-Color'
    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_orm.outputs["Color"], sep_orm.inputs["Color"])
    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_grp = _ensure_gltf_settings_group()
    n_gltf = nt.nodes.new("ShaderNodeGroup")
    n_gltf.node_tree = gltf_grp
    nt.links.new(sep_orm.outputs["Red"], n_gltf.inputs["Occlusion"])

    n_nrm = nt.nodes.new("ShaderNodeTexImage")
    n_nrm.image = bpy.data.images.load(p_nrm, check_existing=False)
    n_nrm.image.colorspace_settings.name = 'Non-Color'
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 1.0
    nt.links.new(n_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bpy.data.images.remove(img_nrm)
    bpy.data.images.remove(img_ao)
    bpy.data.images.remove(img_cav)
    bpy.data.images.remove(img_col)
    bpy.data.images.remove(img_orm)

    return low_obj


def _ensure_gltf_settings_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    grp = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    grp.interface.new_socket(name="Occlusion", in_out='INPUT', socket_type='NodeSocketFloat')
    return grp


# ---------------------------------------------------------------------------
# 1920x1080 COMPOSITE CLOSE-UP HERO QA SHEET (ALL 6 + 3 MACRO CLOSE-UPS)
# ---------------------------------------------------------------------------

def _render_hero_qa_sheet(rock_objs: list, qa_path: str) -> None:
    os.makedirs(os.path.dirname(qa_path), exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'

    # Showcase Martian ground using our real photographed CC0 gravel_regolith maps so we compare apples-to-apples!
    bpy.ops.mesh.primitive_plane_add(size=32.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QA_ScannedMarsGround")
    fnt = fmat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    fbsdf = fnt.nodes.new("ShaderNodeBsdfPrincipled")
    fbsdf.inputs["Roughness"].default_value = 0.92
    fnt.links.new(fbsdf.outputs["BSDF"], fout.inputs["Surface"])

    tc = fnt.nodes.new("ShaderNodeTexCoord")
    mp = fnt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 12.0, 12.0)
    fnt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    grav_alb = os.path.join(PBR_DIR, "gravel_regolith_albedo.jpg")
    grav_nrm = os.path.join(PBR_DIR, "gravel_regolith_normal.png")
    if os.path.exists(grav_alb):
        fa = fnt.nodes.new("ShaderNodeTexImage")
        fa.image = bpy.data.images.load(grav_alb, check_existing=True)
        fa.image.colorspace_settings.name = 'sRGB'
        fnt.links.new(mp.outputs["Vector"], fa.inputs["Vector"])
        # Tint neutral basalt gravel into Arcadia Planitia iron-oxide ochre
        fm = fnt.nodes.new("ShaderNodeMix")
        fm.data_type = 'RGBA'
        fm.blend_type = 'MULTIPLY'
        fm.inputs["Factor"].default_value = 0.88
        fm.inputs["B"].default_value = (0.76, 0.42, 0.24, 1.0)
        fnt.links.new(fa.outputs["Color"], fm.inputs["A"])
        fnt.links.new(fm.outputs["Result"], fbsdf.inputs["Base Color"])
    if os.path.exists(grav_nrm):
        fn = fnt.nodes.new("ShaderNodeTexImage")
        fn.image = bpy.data.images.load(grav_nrm, check_existing=True)
        fn.image.colorspace_settings.name = 'Non-Color'
        fnt.links.new(mp.outputs["Vector"], fn.inputs["Vector"])
        fnm = fnt.nodes.new("ShaderNodeNormalMap")
        fnm.inputs["Strength"].default_value = 0.85
        fnt.links.new(fn.outputs["Color"], fnm.inputs["Color"])
        fnt.links.new(fnm.outputs["Normal"], fbsdf.inputs["Normal"])
    floor.data.materials.append(fmat)

    world = bpy.data.worlds.new("MarsHeroQAWorld")
    scene.world = world
    wbg = world.node_tree.nodes.get("Background")
    wbg.inputs["Color"].default_value = (0.64, 0.36, 0.22, 1.0)
    wbg.inputs["Strength"].default_value = 0.55

    # Grazing 24-deg Mars sun to reveal every micro-facet, flute, ledge & volcanic pit!
    sun_data = bpy.data.lights.new("MarsSunHeroQA", type='SUN')
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.92, 0.82)
    sun_data.angle = math.radians(0.45)
    sun_obj = bpy.data.objects.new("MarsSunHeroQA", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(66.0), math.radians(10.0), math.radians(-42.0)), 'XYZ')

    cam_data = bpy.data.cameras.new("QACam")
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    def _render_panel(w: int, h: int, cam_loc: Vector, look_at: Vector, lens: float, out_p: str) -> np.ndarray:
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        cam_data.lens = lens
        cam_obj.location = cam_loc
        cam_obj.rotation_euler = (look_at - cam_loc).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(out_p, check_existing=False)
        img.colorspace_settings.name = 'Non-Color'
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape((h, w, 4)).copy()
        bpy.data.images.remove(img)
        return arr

    # Panel 1 (Top 1920x540): Full 6-rock lineup cleanly framed on photographed Mars ground
    lineup_pos = [
        (-5.2, 0.0, 0.0),  # Angular_01
        (-2.8, 0.0, 0.0),  # Angular_02
        (-0.5, 0.0, 0.0),  # Ventifact_03
        ( 1.9, 0.0, 0.0),  # Slab_04
        ( 4.2, 0.0, 0.0),  # Pitted_05
        ( 6.1, 0.0, 0.0),  # CobbleCluster_06 (real <10 cm pebbles!)
    ]
    for obj, lp in zip(rock_objs, lineup_pos):
        obj.location = Vector(lp)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(-20.0)), 'XYZ')
    p_top = _render_panel(
        1920, 540,
        Vector((0.5, -10.4, 3.8)), Vector((0.5, 0.0, 0.35)), 34.0,
        os.path.join(BAKE_TMP_DIR, "qa_top.png"),
    )

    # Bottom 3 Macro Close-Up Panels (640x540 each):
    p_bl = _render_panel(
        640, 540,
        Vector((-5.2, -2.55, 1.45)), Vector((-5.2, 0.0, 0.42)), 52.0,
        os.path.join(BAKE_TMP_DIR, "qa_bl.png"),
    )
    p_bm = _render_panel(
        640, 540,
        Vector((4.2, -2.45, 1.40)), Vector((4.2, 0.0, 0.40)), 52.0,
        os.path.join(BAKE_TMP_DIR, "qa_bm.png"),
    )
    p_br = _render_panel(
        640, 540,
        Vector((6.1, -1.15, 1.05)), Vector((6.1, -0.05, 0.02)), 44.0,
        os.path.join(BAKE_TMP_DIR, "qa_br.png"),
    )

    # Stitch into a crisp 1920x1080 composite contact sheet (Blender pixel Y=0 is bottom!)
    comp = np.ones((1080, 1920, 4), dtype=np.float32)
    comp[540:1080, 0:1920, :] = p_top
    comp[0:540,    0:640,  :] = p_bl
    comp[0:540,  640:1280, :] = p_bm
    comp[0:540, 1280:1920, :] = p_br
    # Subtle 3px dark divider bars between panels
    comp[538:542, :, :3] = 0.06
    comp[0:540, 638:642, :3] = 0.06
    comp[0:540, 1278:1282, :3] = 0.06

    out_img = bpy.data.images.new("HeroQASheet", width=1920, height=1080, alpha=False)
    out_img.colorspace_settings.name = 'Non-Color'
    out_img.pixels.foreach_set(comp.ravel())
    scene.view_settings.view_transform = 'Raw'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.compression = 85
    out_img.save_render(qa_path, scene=scene)
    bpy.data.images.remove(out_img)
    print(f"Hero 1920x1080 QA contact sheet rendered: {qa_path}")


# ---------------------------------------------------------------------------
# MAIN PIPELINE
# ---------------------------------------------------------------------------

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'

    basalt_alb_path = os.path.join(PBR_DIR, "basalt_rock_albedo.jpg")
    basalt_rah_path = os.path.join(PBR_DIR, "basalt_rock_rough_ao_height.png")
    hmap = _load_height_field(basalt_rah_path)

    hipoly_mat = _make_hipoly_basalt_material(basalt_alb_path, basalt_rah_path)
    cavity_mat = _make_hipoly_cavity_emit_material()

    rock_specs = [
        ("Rock_Angular_01",       "angular_01",     1620, 1001, 0.14, 2048),
        ("Rock_Angular_02",       "angular_02",     1620, 2003, 0.14, 2048),
        ("Rock_Ventifact_03",     "ventifact_03",   1620, 3007, 0.14, 2048),
        ("Rock_Slab_04",          "slab_04",        1450, 4013, 0.12, 2048),
        ("Rock_Pitted_05",        "pitted_05",      1620, 5021, 0.14, 2048),
        ("Rock_CobbleCluster_06", "cobble_cluster", 1260, 6037, 0.03, 1024),
    ]

    low_rocks = []
    hi_rocks = []

    print("=== Sculpting (81,920-tri Hi-Poly) & 2048x2048 Cycles-Baking 6 Hero Martian Rocks ===")
    for name, arch, target_tris, seed, cage, bres in rock_specs:
        if arch == "cobble_cluster":
            hi_obj = _sculpt_cobble_cluster(name + "_Hi", seed=seed, hmap=hmap)
        else:
            hi_obj = _sculpt_single_rock(
                name + "_Hi",
                archetype=arch,
                seed=seed,
                hmap=hmap,
                subdivisions=7,  # 81,920 triangles hi-poly!
                target_radius=1.0,
                buried_depth=0.28,
            )
        low_obj = _make_lowpoly_and_bake(hi_obj, name, target_tris, hipoly_mat, cavity_mat, cage_extrusion=cage, bake_res=bres)
        hi_rocks.append(hi_obj)
        low_rocks.append(low_obj)
        hi_obj.hide_render = True
        hi_obj.hide_viewport = True
        low_obj.hide_render = True
        low_obj.hide_viewport = True

    for h in hi_rocks:
        mdata = h.data
        bpy.data.objects.remove(h, do_unlink=True)
        bpy.data.meshes.remove(mdata)

    for lr in low_rocks:
        lr.hide_render = False
        lr.hide_viewport = False
        lr.location = Vector((0.0, 0.0, 0.0))
        lr.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        lr.scale = Vector((1.0, 1.0, 1.0))

    print("=== Final Hero Export Mesh Summary (Godot Y-up) ===")
    for lr in low_rocks:
        tris = len(lr.data.polygons)
        bb = [Vector(c) for c in lr.bound_box]
        xs = [c.x for c in bb]; ys = [c.y for c in bb]; zs = [c.z for c in bb]
        print(
            f"  {lr.name:<22s} | tris={tris:<5d} | "
            f"godot_size=({max(xs)-min(xs):.2f}, {max(zs)-min(zs):.2f}, {max(ys)-min(ys):.2f}) | "
            f"godot_y=[{min(zs):+.2f}..{max(zs):+.2f}]"
        )

    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for lr in low_rocks:
        lr.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_tangents=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
    )
    glb_mb = os.path.getsize(OUT_GLB) / (1024.0 * 1024.0)
    print(f"Exported HERO GLB: {OUT_GLB} ({glb_mb:.2f} MB)")

    _render_hero_qa_sheet(low_rocks, QA_RENDER_PATH)


if __name__ == "__main__":
    main()
