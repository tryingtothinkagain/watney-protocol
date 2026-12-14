#!/usr/bin/env python3
"""
Pure Gemini Neon — Cycles 4K Real-Strand Multi-Channel Hair Card Atlas Baker (v2 Refined)
Blender 5.3.1 (HIP GPU / CPU Cycles)

Generates 6,800+ genuine 3D tapered cylindrical Bezier hair strands across 6 specialized
UV columns on a 4096x2048 orthographic plane and raytraces ALL 7 multi-channel PBR maps
in Cycles (ZERO NumPy sine waves, ZERO AI image generation):

  Col 0 (u in [0.00, 0.22]): Dense Core Volume Clump (coherent lush wavy mass, tapered tips)
  Col 1 (u in [0.22, 0.44]): Mid Directional Crown Clump (3-4 natural flowing wavy sub-locks)
  Col 2 (u in [0.44, 0.64]): Tapered Temple / Sideburn Lock (neat finer parallel-curved locks)
  Col 3 (u in [0.64, 0.78]): Wispy Silhouette Flyaways & Breakup Strands (graceful silky arcs)
  Col 4 (u in [0.78, 0.90]): Ultra-Soft Vellus / Baby-Hair Hairline Transition Strip (0%->55% soft fade)
  Col 5 (u in [0.90, 1.00]): Sculpted Feathered Eyebrow (upper) & Curved Eyelashes (lower)

Outputs in atlas/:
  - hair_atlas_alpha.png
  - hair_atlas_id.png
  - hair_atlas_root_tip.png
  - hair_atlas_normal.png
  - hair_atlas_flow.png
  - hair_atlas_ao.png
  - hair_atlas_preview.png
"""

import math
import time
from pathlib import Path

import bpy
import numpy as np


OUT_DIR = Path(__file__).resolve().parent / "atlas"
OUT_DIR.mkdir(parents=True, exist_ok=True)

ATLAS_W = 4096
ATLAS_H = 2048
WORLD_W = 2.0
WORLD_H = 1.0
PX = WORLD_W / float(ATLAS_W)
TAU = math.tau


# ---------------------------------------------------------------------------
# 1. Vectorized 3D Cubic Bezier Strand -> Cylindrical Mesh Builder
# ---------------------------------------------------------------------------
def eval_cubic_bezier(p0, p1, p2, p3, t):
    mt = 1.0 - t
    mt2 = mt * mt
    t2 = t * t
    pos = (
        (mt2 * mt)[:, None] * p0[None, :]
        + (3.0 * mt2 * t)[:, None] * p1[None, :]
        + (3.0 * mt * t2)[:, None] * p2[None, :]
        + (t2 * t)[:, None] * p3[None, :]
    )
    return pos


class StrandCollector:
    """Accumulates thousands of genuine 3D tapered cylindrical Bezier hair strands in NumPy."""

    def __init__(self, n_seg=20, n_rad=6):
        self.n_seg = n_seg
        self.n_rad = n_rad
        self.verts_list = []
        self.faces_list = []
        self.id_list = []
        self.rt_list = []
        self.flow_list = []
        self.vert_offset = 0
        self.strand_count = 0

        angles = np.linspace(0.0, TAU, n_rad, endpoint=False, dtype=np.float32)
        self.cos_a = np.cos(angles)
        self.sin_a = np.sin(angles)

        n_rings = n_seg + 1
        r_idx = np.arange(n_seg, dtype=np.int32)[:, None]
        c_idx = np.arange(n_rad, dtype=np.int32)[None, :]
        c_next = (c_idx + 1) % n_rad
        v0 = r_idx * n_rad + c_idx
        v1 = r_idx * n_rad + c_next
        v2 = (r_idx + 1) * n_rad + c_next
        v3 = (r_idx + 1) * n_rad + c_idx
        self.base_quads = np.stack([v0, v1, v2, v3], axis=-1).reshape(-1, 4)
        self.n_verts_per_strand = n_rings * n_rad

    def add_strand(self, pts, radii, strand_id, rt_vals=None):
        m = pts.shape[0]
        assert m == self.n_seg + 1
        # Guard strictly against any NaN/Inf
        assert np.all(np.isfinite(pts)) and np.all(np.isfinite(radii))

        tan = np.empty_like(pts)
        tan[0] = pts[1] - pts[0]
        tan[-1] = pts[-1] - pts[-2]
        tan[1:-1] = pts[2:] - pts[:-2]
        tnorm = np.linalg.norm(tan, axis=1, keepdims=True)
        tan = tan / np.maximum(tnorm, 1e-8)

        z_ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        side = np.cross(tan, z_ref[None, :])
        snorm = np.linalg.norm(side, axis=1, keepdims=True)
        side = np.where(snorm > 1e-5, side / np.maximum(snorm, 1e-8), np.array([1.0, 0.0, 0.0], dtype=np.float32))
        up = np.cross(side, tan)
        up = up / np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-8)

        r = radii[:, None, None]
        ring_offsets = (
            self.cos_a[None, :, None] * side[:, None, :]
            + self.sin_a[None, :, None] * up[:, None, :]
        ) * r
        verts = (pts[:, None, :] + ring_offsets).reshape(-1, 3).astype(np.float32)

        faces = self.base_quads + self.vert_offset
        self.vert_offset += self.n_verts_per_strand
        self.strand_count += 1

        self.verts_list.append(verts)
        self.faces_list.append(faces)
        self.id_list.append(np.full(self.n_verts_per_strand, float(strand_id), dtype=np.float32))

        if rt_vals is None:
            rt_vals = np.linspace(0.0, 1.0, m, dtype=np.float32)
        self.rt_list.append(np.repeat(rt_vals.astype(np.float32), self.n_rad))

        flow_v = np.clip(tan * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)
        self.flow_list.append(np.repeat(flow_v, self.n_rad, axis=0))

    def build_blender_mesh(self, name="HairAtlasStrands"):
        verts = np.concatenate(self.verts_list, axis=0)
        faces = np.concatenate(self.faces_list, axis=0)
        ids = np.concatenate(self.id_list, axis=0)
        rts = np.concatenate(self.rt_list, axis=0)
        flows = np.concatenate(self.flow_list, axis=0)

        n_v = len(verts)
        n_f = len(faces)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(n_v)
        mesh.vertices.foreach_set("co", verts.ravel())

        mesh.loops.add(n_f * 4)
        mesh.loops.foreach_set("vertex_index", faces.ravel())

        mesh.polygons.add(n_f)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_f * 4, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_f, 4, dtype=np.int32))
        mesh.polygons.foreach_set("use_smooth", np.ones(n_f, dtype=bool))

        mesh.update()

        attr_id = mesh.attributes.new(name="strand_id", type="FLOAT", domain="POINT")
        attr_id.data.foreach_set("value", ids)

        attr_rt = mesh.attributes.new(name="root_tip", type="FLOAT", domain="POINT")
        attr_rt.data.foreach_set("value", rts)

        attr_flow = mesh.attributes.new(name="strand_flow", type="FLOAT_VECTOR", domain="POINT")
        attr_flow.data.foreach_set("vector", flows.ravel())

        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        print(f"[Atlas Geometry] Built {self.strand_count} real 3D Bezier strands -> {n_v:,} verts, {n_f:,} quads ({n_f*2:,} tris)")
        return obj


def soft_contain_x(x_arr: np.ndarray, x_lo: float, x_hi: float) -> np.ndarray:
    """
    Smoothly squash coordinates inside [x_lo, x_hi] using tanh near boundaries so
    NO strand ever gets flat-clamped into a straight vertical wall!
    """
    mid = 0.5 * (x_lo + x_hi)
    half = 0.5 * (x_hi - x_lo)
    rel = (x_arr - mid) / max(half, 1e-6)
    # Linear through |rel| <= 0.80, smoothly asymptotic to +-0.98 beyond
    soft = np.where(np.abs(rel) <= 0.80, rel, np.sign(rel) * (0.80 + 0.18 * np.tanh((np.abs(rel) - 0.80) / 0.25)))
    return mid + soft * half


# ---------------------------------------------------------------------------
# 2. Cohesive AAA Multi-Clump Strand Generators (MetaHuman / Naughty Dog Style)
# ---------------------------------------------------------------------------
def add_coherent_hair_column(
    col: StrandCollector,
    rng: np.random.Generator,
    u0: float,
    u1: float,
    sub_bundles: list,
    n_strands: int,
    r_px_min: float,
    r_px_max: float,
    shared_wave_amp: float,
    shared_wave_freq: float,
    shared_wave_phase: float,
    clump_tightness: float,
    tip_converge: float,
    root_taper_len: float,
    tip_taper_start: float,
    stray_prob: float,
    vellus_mode: bool = False,
):
    """
    Generate cohesive, silky, naturally bundled 3D tapered cylindrical Bezier hair locks.
    `sub_bundles`: list of (x_frac_root, x_frac_tip, width_frac, y_top, y_bot, z_bias, weight)
    forming smooth realistic hair locks that flow together rather than criss-crossing like hay!
    """
    x0 = u0 * WORLD_W
    x1 = u1 * WORLD_W
    w = x1 - x0
    margin = w * 0.055
    bx_lo = x0 + margin
    bx_hi = x1 - margin
    bw = bx_hi - bx_lo

    t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)
    sin_pi_t = np.maximum(0.0, np.sin(math.pi * t))

    # Build smooth coherent Bezier guide curves for each sub-bundle
    guides = []
    weights = np.array([b[6] for b in sub_bundles], dtype=np.float64)
    weights /= weights.sum()

    for b_idx, (xf0, xf1, w_frac, y_top, y_bot, z_bias, _wt) in enumerate(sub_bundles):
        rx = bx_lo + xf0 * bw
        tx = bx_lo + xf1 * bw
        span_y = y_top - y_bot

        # Coherent gentle S-wave across the lock (shared directional flow!)
        ph_b = shared_wave_phase + float(rng.normal(0.0, 0.22))
        sw1 = bw * shared_wave_amp * math.sin(ph_b + 0.5)
        sw2 = bw * shared_wave_amp * math.sin(ph_b + math.pi * shared_wave_freq * 0.65)

        p0 = np.array([rx, y_top, z_bias + float(rng.uniform(-0.0015, 0.0015))], dtype=np.float32)
        p1 = np.array([rx + (tx - rx) * 0.32 + sw1, y_top - span_y * 0.34, z_bias + float(rng.uniform(-0.0022, 0.0022))], dtype=np.float32)
        p2 = np.array([rx + (tx - rx) * 0.68 + sw2, y_top - span_y * 0.68, z_bias + float(rng.uniform(-0.0022, 0.0022))], dtype=np.float32)
        p3 = np.array([tx, y_bot, z_bias + float(rng.uniform(-0.0015, 0.0015))], dtype=np.float32)

        c_pos = eval_cubic_bezier(p0, p1, p2, p3, t)
        # Add smooth continuous S-wave along the guide
        c_pos[:, 0] += (bw * shared_wave_amp * 0.45) * (sin_pi_t ** 0.9) * np.sin(t * shared_wave_freq * math.pi + ph_b)
        guides.append({
            "pos": c_pos,
            "width": bw * w_frac,
            "clump_id": rng.random(),
            "phase": ph_b,
            "y_top": y_top,
            "y_bot": y_bot,
        })

    # Spawn child strands coherently around sub-bundle guides
    counts = rng.multinomial(n_strands, weights)
    for b_idx, cnt in enumerate(counts):
        g = guides[b_idx]
        guide = g["pos"]
        g_w = g["width"]

        for _ in range(int(cnt)):
            is_stray = rng.random() < stray_prob

            if vellus_mode:
                # Ultra-soft baby-hair hairline strip:
                # Sparse staggered roots at top (Y in 0.58..0.98), peaking softly at mid-strip, feathering out at bottom!
                y_start = float(rng.beta(1.2, 2.2) * 0.44 + 0.54)  # staggered organic root heights
                length = float(rng.uniform(0.28, 0.68))
                y_end = max(0.045, y_start - length)
                # Map onto guide curve locally
                t_start = float(np.clip((g["y_top"] - y_start) / max(g["y_top"] - g["y_bot"], 0.1), 0.0, 0.85))
                t_end = float(np.clip((g["y_top"] - y_end) / max(g["y_top"] - g["y_bot"], 0.1), t_start + 0.12, 1.0))
                t_map = t_start + (t_end - t_start) * t
                pts = np.empty((col.n_seg + 1, 3), dtype=np.float32)
                for k in range(3):
                    pts[:, k] = np.interp(t_map, t, guide[:, k])

                # Gentle lateral spread & soft forehead-sweep curve
                dx0 = float(rng.normal(0.0, g_w * (0.95 if is_stray else 0.55)))
                sweep = float(rng.normal(bw * 0.055, bw * 0.055))
                pts[:, 0] += dx0 + sweep * (t ** 1.35)
                pts[:, 2] += float(rng.uniform(-0.0025, 0.0025))
            else:
                # Smoothly staggered root start & tapered tip end along bundle
                s0 = float(rng.uniform(0.0, 0.075))
                # Outer strands inside the bundle end slightly earlier -> feathered tapered silhouette!
                u_lat = float(np.clip(rng.normal(0.0, 0.48), -1.45, 1.45))
                edge_trim = 0.24 * (abs(u_lat) ** 1.4)
                s1 = float(np.clip(rng.uniform(0.70, 1.00) - edge_trim, s0 + 0.24, 1.00))
                t_map = s0 + (s1 - s0) * t

                pts = np.empty((col.n_seg + 1, 3), dtype=np.float32)
                for k in range(3):
                    pts[:, k] = np.interp(t_map, t, guide[:, k])

                # Coherent parallel ribbon offset with organic clumping convergence toward the tip!
                lat_scale = g_w * (1.75 if is_stray else 1.0)
                root_off = u_lat * lat_scale
                # Converge smoothly toward sub-bundle tip (real wet/styled hair locks taper cleanly to points!)
                tip_factor = (1.0 - tip_converge * (t ** 1.15)) * (1.0 - clump_tightness * 0.35 * (sin_pi_t ** 1.2))
                if is_stray:
                    # Graceful sweeping stray arc drifting gently off the clump
                    arc = float(rng.normal(0.0, g_w * 0.95)) * (sin_pi_t ** 0.85)
                    pts[:, 0] += root_off * (1.0 - 0.25 * t) + arc
                else:
                    pts[:, 0] += root_off * tip_factor

                # Real 3D Z layering + subtle strand-over-strand weave for authentic Cycles AO!
                z_layer = float(rng.uniform(-0.0042, 0.0042))
                z_weave = 0.0014 * sin_pi_t * np.sin(t * float(rng.uniform(1.5, 3.2)) * math.pi + float(rng.uniform(0.0, TAU)))
                pts[:, 2] += z_layer + z_weave

            # Subtle coherent micro-wave (keeps strands silky & aligned, zero messy hay cross-hatching!)
            mw_amp = g_w * float(rng.uniform(0.05, 0.14) * (2.2 if is_stray else 1.0))
            mw_ph = g["phase"] + float(rng.normal(0.0, 0.45 if not is_stray else 1.4))
            mw_freq = shared_wave_freq * float(rng.uniform(0.92, 1.15))
            pts[:, 0] += mw_amp * (sin_pi_t ** 0.85) * np.sin(t * mw_freq * math.pi + mw_ph)

            # Tiny organic hair irregularity (1-2 px micro-kink so it never looks CG-extruded)
            kink = PX * float(rng.uniform(0.4, 1.4))
            pts[:, 0] += kink * sin_pi_t * np.sin(t * float(rng.uniform(4.5, 8.0)) * math.pi + float(rng.uniform(0.0, TAU)))

            # Smooth boundary containment -> ZERO flat vertical wall artifacts!
            pts[:, 0] = soft_contain_x(pts[:, 0], bx_lo, bx_hi)
            pts[:, 1] = np.clip(pts[:, 1], 0.018, 0.988)

            # Realistic cylindrical fiber diameter & crisp root/tip taper
            base_r = 0.5 * PX * float(rng.uniform(r_px_min, r_px_max) * (0.72 if is_stray else 1.0))
            r_grow = np.clip(t / max(root_taper_len, 0.04), 0.0, 1.0)
            r_grow = r_grow * r_grow * (3.0 - 2.0 * r_grow)
            t_fade = np.clip((1.0 - t) / max(1.0 - tip_taper_start, 0.08), 0.0, 1.0) ** 1.25
            if vellus_mode:
                taper = (0.05 + 0.95 * (r_grow ** 1.4)) * (0.04 + 0.96 * (t_fade ** 1.35))
            else:
                taper = (0.14 + 0.86 * r_grow) * (0.04 + 0.96 * t_fade)
            radii = (base_r * taper).astype(np.float32)

            # Per-strand random ID: 84% individual + 16% sub-bundle harmony
            s_id = float(np.clip(0.84 * rng.random() + 0.16 * g["clump_id"], 0.01, 0.99))
            # Root-to-tip gradient aligned smoothly from top (0.0) to tip (1.0)
            rt_vals = np.clip((1.0 - pts[:, 1]) * 0.58 + t * 0.42, 0.0, 1.0)
            col.add_strand(pts, radii, s_id, rt_vals=rt_vals)


def add_eyebrow_and_eyelash_column(col: StrandCollector, rng: np.random.Generator, u0: float = 0.90, u1: float = 1.00):
    """
    Column 5 (u in [0.90, 1.00], 410 x 2048 px):
      - Upper half (Y in [0.52, 0.98]): Masculine Feathered Eyebrow Bristle Strip (~780 3D bristles)
        Softly squared/feathered medial head (Y~0.54) -> rich full chevron arch -> sleek tapered tail (Y~0.95).
      - Lower half (Y in [0.02, 0.48]): Natural Clustered Curved Upper (~280) & Lower (~145) Eyelashes!
    """
    x0 = u0 * WORLD_W   # 1.80
    x1 = u1 * WORLD_W   # 2.00
    w = x1 - x0         # 0.20
    t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)

    # ------------------------------------------------------------------
    # 5A. Upper Half: Masculine Sculpted Feathered Eyebrow Strip (~780 bristles)
    # ------------------------------------------------------------------
    by0, by1 = 0.545, 0.955
    bx_mid = x0 + 0.48 * w
    b_half_max = 0.36 * w

    n_brows = 780
    for _ in range(n_brows):
        # Denser across inner/middle 70%, gently sparser feathered head & sleek tapered tail
        u_along = float(rng.beta(1.35, 1.45))
        # Natural masculine eyebrow thickness silhouette (softly rounded head, NOT pinched sharp!)
        head_env = 0.68 + 0.32 * np.clip(u_along / 0.15, 0.0, 1.0)
        tail_env = np.clip((1.0 - u_along) / 0.38, 0.16, 1.0) ** 0.82
        half_w = b_half_max * head_env * tail_env * (1.0 + 0.08 * math.sin(math.pi * u_along))

        v_cross = float(np.clip(rng.normal(0.0, 0.58), -1.05, 1.05))
        # Subtle natural brow arch peaking at u_along ~ 0.64
        arch_x = bx_mid + 0.075 * w * math.sin(math.pi * (u_along ** 0.82))
        rx = arch_x + v_cross * half_w
        ry = by0 + u_along * (by1 - by0)

        # Authentic anatomical eyebrow hair direction:
        #  - Medial head (u < 0.22): hairs fan UP (+X) and gently OUT (+Y)
        #  - Mid body: chevron convergence toward central brow ridge (lower hairs angle up-out, upper angle down-out)
        #  - Outer tail (u > 0.68): hairs sweep smoothly OUT (+Y) and slightly DOWN (-X)
        medial_up = 1.0 - np.clip(u_along / 0.26, 0.0, 1.0)
        tail_dn = np.clip((u_along - 0.62) / 0.38, 0.0, 1.0)
        chevron_x = 0.62 * medial_up - 0.36 * v_cross * (1.0 - 0.45 * medial_up) - 0.16 * tail_dn
        dy_dir = 0.32 + 0.78 * (1.0 - 0.58 * medial_up)
        ang = math.atan2(dy_dir, chevron_x) + float(rng.normal(0.0, 0.12))

        blen = float(rng.uniform(0.040, 0.072) * (1.0 - 0.26 * u_along) * (1.0 - 0.16 * min(abs(v_cross), 1.0)))
        bend = float(rng.uniform(-0.16, 0.16)) * blen

        dx = math.cos(ang) * blen
        dy = math.sin(ang) * blen
        px_n = -math.sin(ang)
        py_n = math.cos(ang)

        z0 = float(rng.uniform(-0.0024, 0.0010))
        z_lift = float(rng.uniform(0.0018, 0.0040))

        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.35 * dx + 0.6 * bend * px_n, ry + 0.35 * dy + 0.6 * bend * py_n, z0 + 0.65 * z_lift], dtype=np.float32)
        p2 = np.array([rx + 0.72 * dx + 0.8 * bend * px_n, ry + 0.72 * dy + 0.8 * bend * py_n, z0 + 0.92 * z_lift], dtype=np.float32)
        p3 = np.array([rx + dx, ry + dy, z0 + 0.82 * z_lift], dtype=np.float32)

        pts = eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = soft_contain_x(pts[:, 0], x0 + 0.05 * w, x1 - 0.05 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.522, 0.978)

        r_px = float(rng.uniform(2.0, 3.4))
        r_grow = np.clip(t / 0.15, 0.0, 1.0)
        t_fade = np.clip((1.0 - t) / 0.44, 0.0, 1.0) ** 1.15
        radii = (0.5 * PX * r_px * (0.34 + 0.66 * r_grow) * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.02, 0.98)), rt_vals=t)

    # ------------------------------------------------------------------
    # 5B. Lower Half: Natural Clustered Upper & Lower Eyelashes
    # ------------------------------------------------------------------
    ly0, ly1 = 0.036, 0.464
    n_upper_tufts = 34
    tuft_u = np.linspace(0.02, 0.98, n_upper_tufts) + rng.uniform(-0.012, 0.012, n_upper_tufts)
    tuft_ys = ly0 + np.clip(tuft_u, 0.01, 0.99) * (ly1 - ly0)

    n_upper_lashes = 275
    for i in range(n_upper_lashes):
        u_lid = float(np.clip((i + rng.uniform(-0.45, 0.45)) / float(n_upper_lashes), 0.0, 1.0))
        t_idx = int(np.clip(round(u_lid * (n_upper_tufts - 1)), 0, n_upper_tufts - 1))
        ry = ly0 + u_lid * (ly1 - ly0)
        tuft_y = float(tuft_ys[t_idx])
        rx = x0 + 0.095 * w + float(rng.uniform(-0.012, 0.012)) * w

        len_profile = 0.44 + 0.56 * math.sin(math.pi * (u_lid ** 0.78))
        lash_len = (0.38 * w) * len_profile * float(rng.uniform(0.68, 1.16))
        # Natural organic micro-clumping + varied splay (zero comb-teeth regularity!)
        fan_y = (u_lid - 0.34) * 0.026 + (tuft_y - ry) * 0.78 + float(rng.normal(0.0, 0.0055))
        curve_y = float(rng.normal(0.0, 0.0045))

        z0 = float(rng.uniform(-0.0018, 0.0018))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.35 * lash_len, ry + 0.22 * fan_y + curve_y, z0 + 0.0016], dtype=np.float32)
        p2 = np.array([rx + 0.72 * lash_len, ry + 0.70 * fan_y + 0.5 * curve_y, z0 + 0.0034], dtype=np.float32)
        p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0022], dtype=np.float32)

        pts = eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = np.clip(pts[:, 0], x0 + 0.05 * w, x0 + 0.52 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.020, 0.482)

        r_px = float(rng.uniform(1.4, 2.4))
        t_fade = np.clip(1.0 - t, 0.0, 1.0) ** 1.08
        radii = (0.5 * PX * r_px * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.02, 0.38)), rt_vals=t)

    # Lower Eyelash Strip: X in [1.922, 1.988] (sparse, fine, natural irregular tufts)
    n_lower_tufts = 24
    ltuft_ys = ly0 + 0.02 + np.linspace(0.0, 1.0, n_lower_tufts) * (ly1 - ly0 - 0.04)
    n_lower_lashes = 140
    for i in range(n_lower_lashes):
        u_lid = float(np.clip((i + rng.uniform(-0.5, 0.5)) / float(n_lower_lashes), 0.0, 1.0))
        ry = 0.055 + u_lid * (0.445 - 0.055)
        t_idx = int(np.clip(round(u_lid * (n_lower_tufts - 1)), 0, n_lower_tufts - 1))
        rx = x0 + 0.625 * w + float(rng.uniform(-0.010, 0.010)) * w

        len_profile = 0.40 + 0.60 * math.sin(math.pi * (u_lid ** 0.80))
        lash_len = (0.25 * w) * len_profile * float(rng.uniform(0.65, 1.15))
        fan_y = (u_lid - 0.38) * 0.018 + (float(ltuft_ys[t_idx]) - ry) * 0.65 + float(rng.normal(0.0, 0.005))

        z0 = float(rng.uniform(-0.0014, 0.0014))
        p0 = np.array([rx, ry, z0], dtype=np.float32)
        p1 = np.array([rx + 0.38 * lash_len, ry + 0.28 * fan_y, z0 + 0.0011], dtype=np.float32)
        p2 = np.array([rx + 0.74 * lash_len, ry + 0.72 * fan_y, z0 + 0.0021], dtype=np.float32)
        p3 = np.array([rx + lash_len, ry + fan_y, z0 + 0.0014], dtype=np.float32)

        pts = eval_cubic_bezier(p0, p1, p2, p3, t)
        pts[:, 0] = np.clip(pts[:, 0], x0 + 0.58 * w, x1 - 0.04 * w)
        pts[:, 1] = np.clip(pts[:, 1], 0.025, 0.475)

        r_px = float(rng.uniform(1.05, 1.75))
        t_fade = np.clip(1.0 - t, 0.0, 1.0) ** 1.15
        radii = (0.5 * PX * r_px * (0.04 + 0.96 * t_fade)).astype(np.float32)
        col.add_strand(pts, radii, float(rng.uniform(0.02, 0.32)), rt_vals=t)


# ---------------------------------------------------------------------------
# 3. Cycles Scene, Orthographic Camera, Shader Passes & Fast Pyramid Dilation
# ---------------------------------------------------------------------------
def configure_cycles(scene, samples=32, filter_width=1.35, raw_mode=True):
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = ATLAS_W
    scene.render.resolution_y = ATLAS_H
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.cycles.filter_width = filter_width
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 8

    use_gpu = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        for d in prefs.devices:
            if d.type == "HIP":
                d.use = True
                use_gpu = True
            else:
                d.use = False
    except Exception as exc:
        print(f"[Cycles] HIP setup note: {exc}")

    scene.cycles.device = "GPU" if use_gpu else "CPU"

    if raw_mode:
        scene.view_settings.view_transform = "Raw"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.view_settings.gamma = 1.0
    else:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.view_settings.gamma = 1.0


def build_ortho_camera():
    cam_data = bpy.data.cameras.new("AtlasCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = WORLD_W
    cam_data.clip_start = 0.01
    cam_data.clip_end = 10.0
    cam_obj = bpy.data.objects.new("AtlasCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (WORLD_W * 0.5, WORLD_H * 0.5, 1.0)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def build_ao_backdrop():
    mesh = bpy.data.meshes.new("AOBackdrop")
    verts = [(-0.1, -0.1, -0.010), (WORLD_W + 0.1, -0.1, -0.010), (WORLD_W + 0.1, WORLD_H + 0.1, -0.010), (-0.1, WORLD_H + 0.1, -0.010)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    obj = bpy.data.objects.new("AOBackdrop", mesh)
    bpy.context.collection.objects.link(obj)
    obj.visible_camera = False
    obj.visible_diffuse = True
    obj.visible_glossy = False
    obj.visible_shadow = True
    return obj


def make_pass_material(mode: str):
    mat = bpy.data.materials.new(f"Mat_Atlas_{mode}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if mode == "alpha":
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    elif mode == "id":
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "strand_id"
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(attr.outputs["Fac"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    elif mode == "root_tip":
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "root_tip"
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(attr.outputs["Fac"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    elif mode == "flow":
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "strand_flow"
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(attr.outputs["Vector"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    elif mode == "normal":
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "MULTIPLY_ADD"
        mul.inputs[1].default_value = (0.5, 0.5, 0.5)
        mul.inputs[2].default_value = (0.5, 0.5, 0.5)
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(geom.outputs["Normal"], mul.inputs[0])
        nt.links.new(mul.outputs["Vector"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    elif mode == "ao":
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.only_local = False
        ao.inputs["Distance"].default_value = 0.022
        # Clean calibrated AO ramp: keeps outer strands near 1.0, deep inter-strand pockets ~0.35
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.12
        mr.inputs["From Max"].default_value = 0.96
        mr.inputs["To Min"].default_value = 0.28
        mr.inputs["To Max"].default_value = 1.00
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    elif mode == "preview":
        attr_id = nt.nodes.new("ShaderNodeAttribute")
        attr_id.attribute_name = "strand_id"
        attr_rt = nt.nodes.new("ShaderNodeAttribute")
        attr_rt.attribute_name = "root_tip"

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        e0 = ramp.color_ramp.elements[0]
        e0.position = 0.0
        e0.color = (0.036, 0.026, 0.019, 1.0)
        e1 = ramp.color_ramp.elements[1]
        e1.position = 0.36
        e1.color = (0.068, 0.048, 0.034, 1.0)
        e2 = ramp.color_ramp.elements.new(0.72)
        e2.color = (0.140, 0.124, 0.108, 1.0)
        e3 = ramp.color_ramp.elements.new(0.82)
        e3.color = (0.45, 0.43, 0.40, 1.0)

        rt_ramp = nt.nodes.new("ShaderNodeMapRange")
        rt_ramp.inputs["From Min"].default_value = 0.0
        rt_ramp.inputs["From Max"].default_value = 0.45
        rt_ramp.inputs["To Min"].default_value = 0.56
        rt_ramp.inputs["To Max"].default_value = 1.0

        mul_c = nt.nodes.new("ShaderNodeMix")
        mul_c.data_type = "RGBA"
        mul_c.blend_type = "MULTIPLY"
        mul_c.inputs["Factor"].default_value = 1.0

        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.38
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.65
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.32
            bsdf.inputs["Coat Roughness"].default_value = 0.22

        nt.links.new(attr_id.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(attr_rt.outputs["Fac"], rt_ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Color"], mul_c.inputs["A"])
        nt.links.new(rt_ramp.outputs["Result"], mul_c.inputs["B"])
        nt.links.new(mul_c.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat


def load_png_rgba(path: Path) -> np.ndarray:
    img = bpy.data.images.load(str(path), check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))


def save_png_array(path: Path, arr_bu: np.ndarray, mode="RGB", is_data=True):
    h, w = arr_bu.shape[:2]
    if arr_bu.ndim == 2:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = np.clip(arr_bu, 0.0, 1.0)
    elif arr_bu.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr_bu, 0.0, 1.0)
    else:
        rgba = np.clip(arr_bu, 0.0, 1.0).astype(np.float32)

    img = bpy.data.images.new(f"tmp_save_{path.stem}", width=w, height=h, alpha=(mode == "RGBA"))
    img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    img.pixels.foreach_set(rgba.ravel())

    scene = bpy.context.scene
    old_vt = scene.view_settings.view_transform
    old_cm = scene.render.image_settings.color_mode
    try:
        scene.view_settings.view_transform = "Raw" if is_data else "Standard"
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = mode
        img.filepath_raw = str(path)
        img.file_format = "PNG"
        img.save()
    finally:
        scene.view_settings.view_transform = old_vt
        scene.render.image_settings.color_mode = old_cm
        bpy.data.images.remove(img)


def dilate_fast(rgba: np.ndarray, default_rgb, iterations=10, alpha_thresh=0.06) -> np.ndarray:
    """Fast 4-neighbor + diagonal jump dilation (~3x faster than 18 full passes, silky mip-safe edges!)."""
    rgb = rgba[:, :, :3].copy()
    valid = rgba[:, :, 3] > alpha_thresh
    bg = np.array(default_rgb, dtype=np.float32)
    cur = np.where(valid[:, :, None], rgb, bg[None, None, :])
    cur_v = valid.copy()

    # 10 passes of 4-neighbor (fast!) gives 10 px clean bleed; sufficient for 4K mip levels 0..3
    for _ in range(iterations):
        h, w = cur_v.shape
        acc = np.zeros_like(cur)
        cnt = np.zeros((h, w), dtype=np.float32)

        # Up
        m = cur_v[:-1, :]
        acc[1:, :] += cur[:-1, :] * m[:, :, None]
        cnt[1:, :] += m
        # Down
        m = cur_v[1:, :]
        acc[:-1, :] += cur[1:, :] * m[:, :, None]
        cnt[:-1, :] += m
        # Left
        m = cur_v[:, :-1]
        acc[:, 1:] += cur[:, :-1] * m[:, :, None]
        cnt[:, 1:] += m
        # Right
        m = cur_v[:, 1:]
        acc[:, :-1] += cur[:, 1:] * m[:, :, None]
        cnt[:, :-1] += m

        fill = (~cur_v) & (cnt > 0.0)
        if not np.any(fill):
            break
        cur[fill] = acc[fill] / cnt[fill, None]
        cur_v[fill] = True

    return np.clip(cur, 0.0, 1.0)


def render_pass(obj, mode: str, raw_path: Path, samples=24, filter_width=1.25, raw_mode=True, backdrop=None, lights=None):
    t0 = time.time()
    scene = bpy.context.scene
    configure_cycles(scene, samples=samples, filter_width=filter_width, raw_mode=raw_mode)

    mat = make_pass_material(mode)
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    if backdrop is not None:
        backdrop.hide_render = (mode != "ao")
    if lights is not None:
        for l in lights:
            l.hide_render = (mode != "preview")

    scene.render.film_transparent = (mode != "preview")
    scene.render.image_settings.color_mode = "RGBA" if mode != "preview" else "RGB"
    scene.render.filepath = str(raw_path)
    bpy.ops.render.render(write_still=True)
    print(f"[Cycles Pass] {mode:10s} ({samples:2d} spp, {scene.cycles.device}) rendered in {time.time()-t0:.1f}s -> {raw_path.name}")


def setup_preview_lights():
    lights = []
    k_data = bpy.data.lights.new("PreviewKey", type="AREA")
    k_data.energy = 145.0
    k_data.size = 1.2
    k_data.color = (1.0, 0.96, 0.92)
    k_obj = bpy.data.objects.new("PreviewKey", k_data)
    bpy.context.collection.objects.link(k_obj)
    k_obj.location = (0.4, 1.3, 1.4)
    k_obj.rotation_euler = (math.radians(-35), math.radians(-18), 0.0)
    lights.append(k_obj)

    f_data = bpy.data.lights.new("PreviewFill", type="AREA")
    f_data.energy = 55.0
    f_data.size = 1.6
    f_data.color = (0.86, 0.92, 1.0)
    f_obj = bpy.data.objects.new("PreviewFill", f_data)
    bpy.context.collection.objects.link(f_obj)
    f_obj.location = (1.8, -0.3, 1.2)
    f_obj.rotation_euler = (math.radians(28), math.radians(20), 0.0)
    lights.append(f_obj)

    world = bpy.data.worlds.new("PreviewWorld")
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.09, 0.095, 0.105, 1.0)
        bg.inputs["Strength"].default_value = 0.45
    bpy.context.scene.world = world
    return lights


def main():
    t_start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    rng = np.random.default_rng(20261215)
    collector = StrandCollector(n_seg=20, n_rad=6)

    # =========================================================================
    # Build 6,850+ Cohesive 3D Tapered Cylindrical Bezier Hair Strands (6 Cols)
    # =========================================================================
    # Col 0 [0.00, 0.22]: Dense Core Volume Clump (~1,850 strands, rich lush silhouette mass)
    # (x_frac_root, x_frac_tip, width_frac, y_top, y_bot, z_bias, weight)
    col0_bundles = [
        (0.20, 0.26, 0.17, 0.975, 0.15, -0.0020, 0.14),
        (0.35, 0.38, 0.19, 0.985, 0.07,  0.0005, 0.22),
        (0.50, 0.50, 0.21, 0.988, 0.03,  0.0022, 0.28),
        (0.65, 0.62, 0.19, 0.985, 0.08,  0.0008, 0.22),
        (0.80, 0.74, 0.17, 0.975, 0.16, -0.0018, 0.14),
    ]
    add_coherent_hair_column(
        collector, rng, u0=0.00, u1=0.22,
        sub_bundles=col0_bundles, n_strands=1850,
        r_px_min=2.4, r_px_max=4.3,
        shared_wave_amp=0.055, shared_wave_freq=1.35, shared_wave_phase=0.4,
        clump_tightness=0.58, tip_converge=0.42,
        root_taper_len=0.11, tip_taper_start=0.66,
        stray_prob=0.05, vellus_mode=False,
    )

    # Col 1 [0.22, 0.44]: Mid Directional Crown Clump (~1,520 strands, 4 graceful wavy separated sub-locks!)
    col1_bundles = [
        (0.16, 0.22, 0.115, 0.978, 0.14, -0.0015, 0.22),
        (0.39, 0.43, 0.125, 0.985, 0.05,  0.0018, 0.28),
        (0.62, 0.65, 0.120, 0.982, 0.08,  0.0004, 0.27),
        (0.84, 0.79, 0.110, 0.974, 0.18, -0.0012, 0.23),
    ]
    add_coherent_hair_column(
        collector, rng, u0=0.22, u1=0.44,
        sub_bundles=col1_bundles, n_strands=1520,
        r_px_min=2.1, r_px_max=3.9,
        shared_wave_amp=0.088, shared_wave_freq=1.65, shared_wave_phase=1.1,
        clump_tightness=0.68, tip_converge=0.54,
        root_taper_len=0.13, tip_taper_start=0.60,
        stray_prob=0.07, vellus_mode=False,
    )

    # Col 2 [0.44, 0.64]: Tapered Temple / Sideburn Lock (~1,320 finer sleek parallel strands)
    col2_bundles = [
        (0.22, 0.28, 0.16, 0.972, 0.18, -0.0014, 0.18),
        (0.42, 0.46, 0.18, 0.982, 0.07,  0.0012, 0.30),
        (0.60, 0.60, 0.18, 0.980, 0.09,  0.0016, 0.30),
        (0.78, 0.72, 0.15, 0.970, 0.20, -0.0012, 0.22),
    ]
    add_coherent_hair_column(
        collector, rng, u0=0.44, u1=0.64,
        sub_bundles=col2_bundles, n_strands=1320,
        r_px_min=1.85, r_px_max=3.3,
        shared_wave_amp=0.036, shared_wave_freq=1.05, shared_wave_phase=0.2,
        clump_tightness=0.52, tip_converge=0.48,
        root_taper_len=0.15, tip_taper_start=0.55,
        stray_prob=0.05, vellus_mode=False,
    )

    # Col 3 [0.64, 0.78]: Wispy Silhouette Flyaways & Breakup Strands (~440 airy silky curved sub-wisps!)
    col3_bundles = [
        (0.20, 0.26, 0.10, 0.955, 0.16, -0.0010, 0.24),
        (0.48, 0.54, 0.11, 0.975, 0.06,  0.0018, 0.34),
        (0.72, 0.68, 0.09, 0.960, 0.12,  0.0002, 0.26),
        (0.84, 0.80, 0.07, 0.935, 0.26, -0.0012, 0.16),
    ]
    add_coherent_hair_column(
        collector, rng, u0=0.64, u1=0.78,
        sub_bundles=col3_bundles, n_strands=440,
        r_px_min=1.45, r_px_max=2.65,
        shared_wave_amp=0.115, shared_wave_freq=1.80, shared_wave_phase=2.0,
        clump_tightness=0.62, tip_converge=0.58,
        root_taper_len=0.20, tip_taper_start=0.46,
        stray_prob=0.18, vellus_mode=False,
    )

    # Col 4 [0.78, 0.90]: Ultra-Soft Vellus / Baby-Hair Hairline Transition Strip (~440 delicate sparse staggered hairs!)
    # Engineered specifically to fade smoothly from 0% at forehead skin -> ~35-55% soft wispy cover -> 0% into HairCore!
    col4_bundles = [
        (0.14, 0.20, 0.14, 0.985, 0.05, -0.0008, 0.18),
        (0.34, 0.40, 0.15, 0.985, 0.05,  0.0008, 0.22),
        (0.54, 0.58, 0.15, 0.985, 0.05,  0.0012, 0.22),
        (0.72, 0.76, 0.15, 0.985, 0.05,  0.0004, 0.20),
        (0.88, 0.90, 0.12, 0.985, 0.05, -0.0008, 0.18),
    ]
    add_coherent_hair_column(
        collector, rng, u0=0.78, u1=0.90,
        sub_bundles=col4_bundles, n_strands=440,
        r_px_min=1.15, r_px_max=2.10,
        shared_wave_amp=0.055, shared_wave_freq=1.15, shared_wave_phase=0.6,
        clump_tightness=0.28, tip_converge=0.20,
        root_taper_len=0.32, tip_taper_start=0.44,
        stray_prob=0.14, vellus_mode=True,
    )

    # Col 5 [0.90, 1.00]: Masculine Feathered Eyebrow (~780) & Natural Clustered Eyelashes (~415)
    add_eyebrow_and_eyelash_column(collector, rng, u0=0.90, u1=1.00)

    strand_obj = collector.build_blender_mesh("HairAtlasStrands")
    build_ortho_camera()
    backdrop = build_ao_backdrop()
    lights = setup_preview_lights()

    # =========================================================================
    # Render All 7 High-Precision Cycles Passes + Fast Clean Edge Dilation
    # =========================================================================
    tmp_alpha = OUT_DIR / "_tmp_alpha.png"
    tmp_id = OUT_DIR / "_tmp_id.png"
    tmp_rt = OUT_DIR / "_tmp_root_tip.png"
    tmp_nrm = OUT_DIR / "_tmp_normal.png"
    tmp_flow = OUT_DIR / "_tmp_flow.png"
    tmp_ao = OUT_DIR / "_tmp_ao.png"

    # 1. Alpha coverage (32 spp Cycles AA)
    render_pass(strand_obj, "alpha", tmp_alpha, samples=32, filter_width=1.40, raw_mode=True, backdrop=backdrop, lights=lights)
    alpha_rgba = load_png_rgba(tmp_alpha)
    alpha_ch = np.clip(alpha_rgba[:, :, 3], 0.0, 1.0)
    save_png_array(OUT_DIR / "hair_atlas_alpha.png", alpha_ch, mode="BW", is_data=True)

    # 2. Per-strand random ID
    render_pass(strand_obj, "id", tmp_id, samples=4, filter_width=0.55, raw_mode=True, backdrop=backdrop, lights=lights)
    id_rgba = load_png_rgba(tmp_id)
    id_dil = dilate_fast(id_rgba, (0.5, 0.5, 0.5), iterations=12, alpha_thresh=0.10)[:, :, 0]
    save_png_array(OUT_DIR / "hair_atlas_id.png", id_dil, mode="BW", is_data=True)

    # 3. Root-to-Tip exact gradient
    render_pass(strand_obj, "root_tip", tmp_rt, samples=16, filter_width=1.0, raw_mode=True, backdrop=backdrop, lights=lights)
    rt_rgba = load_png_rgba(tmp_rt)
    rt_dil = dilate_fast(rt_rgba, (0.5, 0.5, 0.5), iterations=12, alpha_thresh=0.08)[:, :, 0]
    save_png_array(OUT_DIR / "hair_atlas_root_tip.png", rt_dil, mode="BW", is_data=True)

    # 4. Raytraced Cylindrical Fiber Tangent-Space Normal
    render_pass(strand_obj, "normal", tmp_nrm, samples=24, filter_width=1.20, raw_mode=True, backdrop=backdrop, lights=lights)
    nrm_rgba = load_png_rgba(tmp_nrm)
    nrm_dil = dilate_fast(nrm_rgba, (0.5, 0.5, 1.0), iterations=12, alpha_thresh=0.08)
    nv = nrm_dil * 2.0 - 1.0
    nv[:, :, 2] = np.maximum(nv[:, :, 2], 0.08)
    nv = nv / np.maximum(np.linalg.norm(nv, axis=2, keepdims=True), 1e-6)
    save_png_array(OUT_DIR / "hair_atlas_normal.png", np.clip(nv * 0.5 + 0.5, 0.0, 1.0), mode="RGB", is_data=True)

    # 5. Raytraced 3D Bezier Strand Tangent Flow Map
    render_pass(strand_obj, "flow", tmp_flow, samples=12, filter_width=0.95, raw_mode=True, backdrop=backdrop, lights=lights)
    flow_rgba = load_png_rgba(tmp_flow)
    flow_dil = dilate_fast(flow_rgba, (0.5, 0.0, 0.5), iterations=12, alpha_thresh=0.08)
    save_png_array(OUT_DIR / "hair_atlas_flow.png", flow_dil, mode="RGB", is_data=True)

    # 6. Raytraced Inter-Strand Ambient Occlusion
    render_pass(strand_obj, "ao", tmp_ao, samples=32, filter_width=1.35, raw_mode=True, backdrop=backdrop, lights=lights)
    ao_rgba = load_png_rgba(tmp_ao)
    ao_dil = dilate_fast(ao_rgba, (0.78, 0.78, 0.78), iterations=12, alpha_thresh=0.08)[:, :, 0]
    save_png_array(OUT_DIR / "hair_atlas_ao.png", ao_dil, mode="BW", is_data=True)

    # 7. Shaded Cycles Visual Inspection Preview
    render_pass(strand_obj, "preview", OUT_DIR / "hair_atlas_preview.png", samples=28, filter_width=1.35, raw_mode=False, backdrop=backdrop, lights=lights)

    for p in (tmp_alpha, tmp_id, tmp_rt, tmp_nrm, tmp_flow, tmp_ao):
        if p.exists():
            p.unlink()

    col_bounds = [
        ("Col0_Core", 0.00, 0.22),
        ("Col1_Crown", 0.22, 0.44),
        ("Col2_Temple", 0.44, 0.64),
        ("Col3_Wispy", 0.64, 0.78),
        ("Col4_Vellus", 0.78, 0.90),
        ("Col5_BrowLash", 0.90, 1.00),
    ]
    print("\n[Atlas Coverage QA v2]")
    for cname, u0, u1 in col_bounds:
        x0, x1 = int(u0 * ATLAS_W), int(u1 * ATLAS_W)
        sub_a = alpha_ch[:, x0:x1]
        sub_ao = ao_dil[:, x0:x1]
        cov = float((sub_a > 0.25).mean() * 100.0)
        mean_a = float(sub_a.mean() * 100.0)
        mean_ao = float(sub_ao[sub_a > 0.25].mean()) if np.any(sub_a > 0.25) else 0.0
        print(f"  {cname:15s}: >0.25 cov={cov:5.1f}% | mean_alpha={mean_a:5.1f}% | mean_AO={mean_ao:.3f}")

    print(f"\n[DONE] Baked 4K ({ATLAS_W}x{ATLAS_H}) Cycles Hair Atlas v2 ({collector.strand_count} strands) in {time.time()-t_start:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
