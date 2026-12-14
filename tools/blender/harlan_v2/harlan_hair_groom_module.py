#!/usr/bin/env python3
"""
Pure Gemini Neon — BVH-Conformed Parametric 3D Groom-to-Cards Module for Dr. Harlan Reeves (v3 AAA)
Blender 5.3.1 + Godot 4.8 Forward+

Public Contract:
    build_harlan_hair_groom(head_obj, arm_obj, atlas_dir) -> dict

Automatically conforms millimeter-tight to ANY landmark-fitted `head_obj` via
`mathutils.bvhtree.BVHTree` and generates 5 cleanly separated, `head`-bone skinned meshes
matching `harlan_reeves_turnaround.jpg` (Front, 3/4, Side, Back, Head Study):
  1. ScalpUnderCap : Soft vertex-alpha feathered scalp shadow cap (0.8 mm off cranium,
                     strictly inset from hairline perimeter -> zero bald peek-through!)
  2. HairCore      : Stratified 3-tier curved V-arched multi-segment 3D cards (~540 cards,
                     ~15.2k tris) — zero gaps across crown, left-side part, temples, over-ear,
                     and shingled barbershop-tapered nape!
  3. HairFringe    : ~196 smooth alpha-blended cards (Ultra-Soft Vellus / Baby-Hair
                     Hairline Strip Col 4 hugging mature M-receding forehead, left part,
                     temples & nape + Wispy Silhouette Flyaways Col 3).
  4. Eyebrows      : 3-stratum BVH-conformed 3D feathered masculine brow ribbons (Col 5 upper),
                     calm horizontal masculine arch cleanly above spectacles!
  5. Eyelashes     : Smooth spline-fitted curved upper & lower 3D lash strips (Col 5 lower)
                     with `eyes_closed` shape key automatically synced from `head_obj`!
"""

import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


TAU = math.tau

COL_UV = {
    "core": (0.004, 0.216),     # Col 0: Dense Core Volume Clump
    "crown": (0.224, 0.436),    # Col 1: Mid Directional Crown Clump
    "temple": (0.444, 0.636),   # Col 2: Tapered Temple / Sideburn Lock
    "wispy": (0.644, 0.776),    # Col 3: Wispy Silhouette Flyaways
    "vellus": (0.784, 0.896),   # Col 4: Ultra-Soft Vellus / Baby-Hair Hairline Strip
    "brow": (0.903, 0.997),     # Col 5 upper (v in [0.522, 0.978])
    "lash_u": (0.904, 0.953),   # Col 5 lower-left (v in [0.025, 0.478])
    "lash_l": (0.958, 0.996),   # Col 5 lower-right (v in [0.030, 0.470])
}


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.array([0.0, 0.0, 1.0], dtype=np.float64)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 1. Dynamic Head Landmark & Dual-BVH Cranial Analyzer
# ---------------------------------------------------------------------------
class HeadCranialRig:
    """Extracts exact world-space cranial landmarks and builds full + ear-free cranial BVHs."""

    def __init__(self, head_obj, arm_obj=None):
        self.head_obj = head_obj
        self.arm_obj = arm_obj

        mesh = head_obj.data
        mw = head_obj.matrix_world
        if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
            basis = mesh.shape_keys.key_blocks["Basis"].data
            self.verts = np.array([tuple(mw @ basis[i].co) for i in range(len(mesh.vertices))], dtype=np.float64)
        else:
            self.verts = np.array([tuple(mw @ v.co) for v in mesh.vertices], dtype=np.float64)

        tris_full = []
        for poly in mesh.polygons:
            vs = list(poly.vertices)
            for k in range(1, len(vs) - 1):
                tris_full.append((vs[0], vs[k], vs[k + 1]))
        self.tris_full = tris_full
        self.bvh_full = BVHTree.FromPolygons([tuple(v) for v in self.verts], tris_full)

        self.skull_top_z = float(self.verts[:, 2].max())
        head_v = self.verts[self.verts[:, 2] > self.skull_top_z - 0.24]
        self.nose_y = float(head_v[:, 1].max())
        self.back_y = float(head_v[:, 1].min())

        eyes_obj = bpy.data.objects.get("Eyes")
        if eyes_obj is not None and eyes_obj.type == "MESH" and len(eyes_obj.data.vertices) > 0:
            emw = eyes_obj.matrix_world
            ev = np.array([tuple(emw @ v.co) for v in eyes_obj.data.vertices], dtype=np.float64)
            el = ev[ev[:, 0] < 0.0].mean(axis=0)
            er = ev[ev[:, 0] > 0.0].mean(axis=0)
            self.eye_l = el
            self.eye_r = er
            self.eye_z = float(0.5 * (el[2] + er[2]))
            self.eye_y = float(0.5 * (el[1] + er[1]))
            self.eye_sep = float(0.5 * (er[0] - el[0]))
        else:
            self.eye_z = self.skull_top_z - 0.1015
            self.eye_y = self.nose_y - 0.0365
            self.eye_sep = 0.0298
            self.eye_l = np.array([-self.eye_sep, self.eye_y, self.eye_z], dtype=np.float64)
            self.eye_r = np.array([self.eye_sep, self.eye_y, self.eye_z], dtype=np.float64)

        fh_mask = (np.abs(head_v[:, 0]) < 0.015) & (head_v[:, 2] > self.eye_z + 0.032) & (head_v[:, 2] < self.eye_z + 0.060)
        self.forehead_y = float(np.percentile(head_v[fh_mask, 1], 92)) if np.any(fh_mask) else (self.eye_y + 0.017)

        ear_mask = (np.abs(head_v[:, 0]) > 0.073) & (head_v[:, 2] > self.eye_z - 0.048) & (head_v[:, 2] < self.eye_z + 0.032)
        if np.any(ear_mask):
            ear_pts = head_v[ear_mask]
            self.ear_top_z = float(np.percentile(ear_pts[:, 2], 99))
            self.ear_bot_z = float(np.percentile(ear_pts[:, 2], 4))
            self.ear_front_y = float(np.percentile(ear_pts[:, 1], 96))
            self.ear_back_y = float(np.percentile(ear_pts[:, 1], 4))
        else:
            self.ear_top_z = self.eye_z + 0.024
            self.ear_bot_z = self.eye_z - 0.042
            self.ear_front_y = 0.056
            self.ear_back_y = 0.028

        self.origin = np.array([
            0.0,
            0.5 * (self.forehead_y + self.back_y) + 0.003,
            self.eye_z + 0.010,
        ], dtype=np.float64)

        temple_v = head_v[(head_v[:, 2] > self.ear_top_z + 0.008) & (head_v[:, 2] < self.eye_z + 0.060)]
        self.skull_half_x = float(np.percentile(np.abs(temple_v[:, 0]), 98)) if len(temple_v) else 0.073

        ear_v_mask = (
            (np.abs(self.verts[:, 0]) > self.skull_half_x - 0.0012)
            & (self.verts[:, 1] > self.ear_back_y - 0.012)
            & (self.verts[:, 1] < self.ear_front_y + 0.006)
            & (self.verts[:, 2] > self.ear_bot_z - 0.012)
            & (self.verts[:, 2] < self.ear_top_z + 0.003)
        )
        tris_cran = [tri for tri in tris_full if not (ear_v_mask[tri[0]] or ear_v_mask[tri[1]] or ear_v_mask[tri[2]])]
        self.bvh_cranium = BVHTree.FromPolygons([tuple(v) for v in self.verts], tris_cran)

        self.blink_deltas = None
        if mesh.shape_keys and "eyes_closed" in mesh.shape_keys.key_blocks:
            kb0 = mesh.shape_keys.key_blocks["Basis"].data
            kb1 = mesh.shape_keys.key_blocks["eyes_closed"].data
            rot_m = mw.to_3x3()
            self.blink_deltas = np.array(
                [tuple(rot_m @ (kb1[i].co - kb0[i].co)) for i in range(len(mesh.vertices))],
                dtype=np.float64,
            )

        print(
            f"[HairBVH] Calibrated to '{head_obj.name}': skull_top={self.skull_top_z:.4f}, "
            f"eye_z={self.eye_z:.4f}, ear_top={self.ear_top_z:.4f}, "
            f"origin=({self.origin[0]:.4f}, {self.origin[1]:.4f}, {self.origin[2]:.4f}), "
            f"skull_hx={self.skull_half_x:.4f}"
        )

    def ray_cranium(self, direction: np.ndarray):
        d = _unit(direction)
        orig_v = Vector(self.origin)
        dir_v = Vector(d)
        outer = orig_v + dir_v * 0.28
        hit, nrm, _idx, _dist = self.bvh_cranium.ray_cast(outer, -dir_v, 0.28)
        if hit is None:
            hit, nrm, _idx, _dist = self.bvh_full.ray_cast(outer, -dir_v, 0.28)
        if hit is None:
            hit, nrm, _idx, _dist = self.bvh_full.find_nearest(orig_v + dir_v * 0.09)
        p = np.array(hit, dtype=np.float64)
        n = _unit(np.array(nrm, dtype=np.float64))
        if np.dot(n, d) < 0.0:
            n = -n
        return p, n

    def project_full(self, pt: np.ndarray):
        hit, nrm, _idx, _dist = self.bvh_full.find_nearest(Vector(pt))
        return np.array(hit, dtype=np.float64), _unit(np.array(nrm, dtype=np.float64))


# ---------------------------------------------------------------------------
# 2. Harlan Reeves Signature Hairline, Sculpted Loft & Salt-and-Pepper Fields
# ---------------------------------------------------------------------------
def harlan_hairline_elev(t: float) -> float:
    """
    Turnaround-calibrated mature M-shaped hairline matching Front, 3/4, Side, and Back:
      - Center forehead (t = 0)        : e ~ 0.430 rad (distinguished natural forehead height)
      - Mature M-recession (|t|~0.58)  : e ~ 0.498 rad (soft organic temple curve!)
      - Masculine temporal peak        : flows smoothly into sleek tapered sideburn (e ~ -0.25)
      - Over-ear arch (|t|~1.44..1.88) : e ~ -0.02..+0.015 rad (kisses ear crease snugly, ZERO gap!)
      - Behind ear -> Barbershop Nape  : descends cleanly to e ~ -0.68..-0.74 rad (~1.8 cm above collar!)
    """
    a = abs(t)
    knots_a = [
        0.00, 0.24, 0.44, 0.60, 0.78, 0.96, 1.12,
        1.24, 1.36, 1.48, 1.66, 1.86, 2.06, 2.34, 2.68, math.pi,
    ]
    # Phase 2 polish: softened mature M-recession corner by ~5 mm (0.460/0.468 vs 0.486/0.500)
    # -> effortless natural brushed-back forehead curve matching harlan_reeves_turnaround.jpg!
    knots_e = [
        0.432, 0.444, 0.462, 0.468, 0.405, 0.190, -0.042,
        -0.255, -0.215, -0.025, 0.012, -0.075, -0.355, -0.585, -0.695, -0.735,
    ]
    base = float(np.interp(a, knots_a, knots_e))

    # Ultra-soft natural part curve on anatomical left (t ~ -0.54, viewer right — ZERO sharp right-angle corner!)
    part_recess = 0.004 * math.exp(-(((t + 0.54) / 0.24) ** 2))
    organic = (0.007 * math.sin(5.0 * t + 0.5) + 0.0035 * math.cos(11.0 * t - 0.7)) * math.exp(-((a / 0.90) ** 4))
    return base + part_recess + organic


def harlan_silver_weight(t: float, f: float) -> float:
    """
    TRUE Interleaved Salt-and-Pepper Silver-Strand Fraction (NEVER solid flat grey patches!):
      - Keeps ~48-55% dark brown 'pepper' strands right alongside silver 'salt' strands even at temples!
      - Temples & sideburns (|t| ~ 1.05..1.85, low f) : 0.42..0.52 (distinguished interleaved salt-and-pepper!)
      - Behind ears & lower back sides                : 0.28..0.38 (matches Back turnaround!)
      - Swept front wave, part crest & mid crown      : 0.20..0.28 (natural fine silver threads through brown!)
      - Upper back crown & center nape                : 0.16..0.24
    """
    a = abs(t)
    temple = math.exp(-(((a - 1.38) / 0.52) ** 2) - ((f / 0.54) ** 2))
    front_temple = math.exp(-(((a - 0.88) / 0.46) ** 2) - (((f - 0.24) / 0.42) ** 2))
    lower_side = math.exp(-(((a - 2.24) / 0.68) ** 2) - ((f / 0.50) ** 2))
    front_wave = math.exp(-(((t - 0.08) / 0.90) ** 2) - (((f - 0.28) / 0.40) ** 2))

    w = 0.19 + 0.24 * temple + 0.10 * front_temple + 0.19 * lower_side + 0.07 * front_wave
    nape_dark = math.exp(-(((a - math.pi) / 0.50) ** 2) - ((f / 0.24) ** 2))
    w -= 0.04 * nape_dark
    return float(np.clip(w, 0.15, 0.52))


class SculptedGroomSurface:
    """
    Smooth BVH-conformed cranial surface + Harlan's relaxed, rounded, brushed-back wavy silhouette
    matching Front, 3/4, Side, and Back turnaround profiles!
    """

    def __init__(self, rig: HeadCranialRig):
        self.rig = rig
        self.n_t = 96
        self.levels = np.array(
            [0.0, 0.025, 0.055, 0.095, 0.145, 0.205, 0.275, 0.355, 0.445, 0.54, 0.64, 0.74, 0.84, 0.92, 0.975, 1.0],
            dtype=np.float64,
        )
        self.angles = np.linspace(-math.pi, math.pi, self.n_t, endpoint=False)

        n_f = len(self.levels)
        self.skin_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)
        self.nrm_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)
        self.loft_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)

        for j, f in enumerate(self.levels):
            for i, t in enumerate(self.angles):
                low = harlan_hairline_elev(float(t))
                e = low + (math.pi * 0.5 - low) * float(f)
                d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
                p_skin, n_skin = rig.ray_cranium(d)
                self.skin_grid[j, i] = p_skin
                self.nrm_grid[j, i] = n_skin

                a = abs(t)
                root_ramp = _smoothstep(0.0, 0.14, float(f))
                crown_dome = math.sin(float(f) * math.pi * 0.5) ** 1.15

                side_taper = 1.0 - 0.56 * math.exp(-(((a - 1.50) / 0.48) ** 2)) * (1.0 - 0.82 * float(f))
                nape_taper = 1.0 - 0.65 * math.exp(-(((a - math.pi) / 0.72) ** 2)) * (1.0 - _smoothstep(0.14, 0.52, float(f)))

                # Phase 2 polish: slightly fuller, softer wavy brushed-back turnaround crown sweep
                # across the upper-right of the left-side part (+X / viewer left-center)!
                front_sweep = math.exp(-(((t - 0.18 + 0.20 * float(f)) / 0.96) ** 2) - (((float(f) - 0.38) / 0.44) ** 2))
                right_wave = math.exp(-(((t - 0.64) / 0.42) ** 2) - (((float(f) - 0.34) / 0.34) ** 2))
                left_parietal = math.exp(-(((t + 0.86) / 0.42) ** 2) - (((float(f) - 0.35) / 0.34) ** 2))
                part_valley = math.exp(-(((t + 0.54 - 0.20 * float(f)) / 0.12) ** 2) - (((float(f) - 0.22) / 0.30) ** 2))
                occiput_full = math.exp(-(((a - 2.55) / 0.80) ** 2) - (((float(f) - 0.54) / 0.34) ** 2))

                base_loft = (0.0020 + 0.0118 * crown_dome) * side_taper * nape_taper
                extra_loft = (
                    0.0056 * front_sweep
                    + 0.0038 * right_wave
                    + 0.0038 * left_parietal
                    + 0.0052 * occiput_full
                    - 0.0012 * part_valley
                )
                loft_d = max(0.0014, root_ramp * (base_loft + extra_loft))

                p_loft = p_skin + d * loft_d
                p_loft += np.array([
                    0.0018 * front_sweep * root_ramp,
                    0.0010 * front_sweep * root_ramp * (1.0 - float(f)),
                    (0.0020 * front_sweep + 0.0014 * right_wave - 0.0005 * part_valley) * root_ramp,
                ], dtype=np.float64)
                self.loft_grid[j, i] = p_loft

        for grid in (self.skin_grid, self.loft_grid):
            for _ in range(2):
                grid[:-1] = 0.56 * grid[:-1] + 0.22 * (np.roll(grid[:-1], 1, axis=1) + np.roll(grid[:-1], -1, axis=1))

    def _sample_grid(self, grid: np.ndarray, t: float, f: float) -> np.ndarray:
        f_c = float(np.clip(f, 0.0, 1.0))
        t_wrap = ((t + math.pi) % TAU) - math.pi
        col = (t_wrap + math.pi) * self.n_t / TAU
        i0 = int(math.floor(col)) % self.n_t
        i1 = (i0 + 1) % self.n_t
        u = col - math.floor(col)

        j0 = int(np.clip(np.searchsorted(self.levels, f_c, side="right") - 1, 0, len(self.levels) - 2))
        j1 = j0 + 1
        v = (f_c - self.levels[j0]) / max(self.levels[j1] - self.levels[j0], 1e-8)

        a = (1.0 - u) * grid[j0, i0] + u * grid[j0, i1]
        b = (1.0 - u) * grid[j1, i0] + u * grid[j1, i1]
        return (1.0 - v) * a + v * b

    def sample_skin(self, t: float, f: float) -> np.ndarray:
        return self._sample_grid(self.skin_grid, t, f)

    def sample_loft(self, t: float, f: float) -> np.ndarray:
        return self._sample_grid(self.loft_grid, t, f)

    def sample_normal(self, t: float, f: float) -> np.ndarray:
        return _unit(self._sample_grid(self.nrm_grid, t, f))

    def sample_blend(self, t: float, f: float, layer_blend: float) -> np.ndarray:
        p0 = self.sample_skin(t, f)
        p1 = self.sample_loft(t, f)
        return p0 + (p1 - p0) * layer_blend


# ---------------------------------------------------------------------------
# 3. Mesh Builder Helper
# ---------------------------------------------------------------------------
class HairMeshAccumulator:
    def __init__(self):
        self.verts = []
        self.uvs = []
        self.colors = []
        self.faces = []
        self.blink_deltas = []
        self.card_count = 0

    def add_card(
        self,
        path: np.ndarray,
        origin: np.ndarray,
        width: float,
        u_bounds: tuple,
        silver_vals: np.ndarray,
        ao_vals: np.ndarray,
        warm_vals: np.ndarray,
        alpha_vals: np.ndarray,
        cup_depth: float = 0.16,
        roll: float = 0.0,
        v_top: float = 0.992,
        v_bot: float = 0.015,
        width_profile=None,
        flip_u: bool = False,
    ):
        m = len(path)
        u0, u1 = u_bounds
        if flip_u:
            u0, u1 = u1, u0
        u_mid = 0.5 * (u0 + u1)
        u_cols = (u0, u_mid, u1)

        s = np.linspace(0.0, 1.0, m, dtype=np.float64)
        v_base = len(self.verts)
        prev_side = None

        for j in range(m):
            p = path[j]
            tan = _unit(path[min(m - 1, j + 1)] - path[max(0, j - 1)])
            rad_out = _unit(p - origin)
            side = np.cross(rad_out, tan)
            if np.linalg.norm(side) < 1e-6:
                side = prev_side if prev_side is not None else np.array([1.0, 0.0, 0.0], dtype=np.float64)
            else:
                side = _unit(side)
                if prev_side is not None and np.dot(side, prev_side) < 0.0:
                    side = -side
            prev_side = side
            nrm = _unit(np.cross(tan, side))
            if np.dot(nrm, rad_out) < 0.0:
                nrm = -nrm

            if width_profile is None:
                w_fac = 0.88 + 0.22 * math.sin(math.pi * s[j]) - 0.28 * (s[j] ** 2.4)
            else:
                w_fac = float(width_profile[j])
            half_w = 0.5 * width * max(0.30, w_fac)

            v_coord = v_top + (v_bot - v_top) * s[j]
            sin_s = math.sin(math.pi * s[j])

            for k_idx, side_i in enumerate((-1.0, 0.0, 1.0)):
                arch = cup_depth * half_w * (1.0 - side_i * side_i)
                twist = side_i * roll * half_w * sin_s
                pos = p + (side_i * half_w) * side + (arch + twist) * nrm
                self.verts.append(pos)
                self.uvs.append((u_cols[k_idx], v_coord))
                edge_a = float(alpha_vals[j]) * (0.94 if side_i != 0.0 else 1.0)
                self.colors.append((
                    float(np.clip(silver_vals[j], 0.0, 1.0)),
                    float(np.clip(ao_vals[j], 0.0, 1.0)),
                    float(np.clip(warm_vals[j], 0.0, 1.0)),
                    float(np.clip(edge_a, 0.0, 1.0)),
                ))
                self.blink_deltas.append(np.zeros(3, dtype=np.float64))

            if j > 0:
                r0 = v_base + (j - 1) * 3
                r1 = v_base + j * 3
                self.faces.append((r0 + 0, r1 + 0, r1 + 1, r0 + 1))
                self.faces.append((r0 + 1, r1 + 1, r1 + 2, r0 + 2))

        self.card_count += 1

    def build_object(self, name: str, arm_obj, mat, with_blink: bool = False, temple_clear_rig=None):
        verts = np.array(self.verts, dtype=np.float64)
        # Phase 2 polish: tuck sideburns & temporal hair cleanly inside |x| <= 0.0695 m
        # along the glasses-temple corridor (x = +-0.071 m) so spectacle arms NEVER clip hair cards!
        if temple_clear_rig is not None:
            ez = temple_clear_rig.eye_z
            y_lo = temple_clear_rig.ear_back_y - 0.005
            y_hi = temple_clear_rig.eye_y + 0.015
            in_z = np.clip(1.0 - np.abs(verts[:, 2] - (ez + 0.002)) / 0.022, 0.0, 1.0)
            in_y = np.clip((verts[:, 1] - y_lo) / 0.018, 0.0, 1.0) * np.clip((y_hi - verts[:, 1]) / 0.018, 0.0, 1.0)
            mask_w = in_z * in_y
            ax = np.abs(verts[:, 0])
            over = np.maximum(0.0, ax - 0.0694) * mask_w
            verts[:, 0] -= np.sign(verts[:, 0]) * over

        uvs = np.array(self.uvs, dtype=np.float64)
        cols = np.array(self.colors, dtype=np.float32)

        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in verts], [], self.faces)

        uv_layer = mesh.uv_layers.new(name="UVMap")
        col_attr = mesh.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
        mesh.color_attributes.active_color = col_attr
        mesh.color_attributes.render_color_index = 0

        for poly in mesh.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                vi = mesh.loops[li].vertex_index
                uv_layer.data[li].uv = (float(uvs[vi, 0]), float(uvs[vi, 1]))
                col_attr.data[li].color = (
                    float(cols[vi, 0]),
                    float(cols[vi, 1]),
                    float(cols[vi, 2]),
                    float(cols[vi, 3]),
                )

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()

        mesh.update()
        mesh.calc_tangents(uvmap=uv_layer.name)
        mesh.free_tangents()

        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)

        if with_blink:
            bd = np.array(self.blink_deltas, dtype=np.float64)
            obj.shape_key_add(name="Basis", from_mix=False)
            sk = obj.shape_key_add(name="eyes_closed", from_mix=False)
            for i in range(len(mesh.vertices)):
                sk.data[i].co = Vector(verts[i] + bd[i])

        if arm_obj is not None:
            vg = obj.vertex_groups.new(name="head")
            vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
            obj.parent = arm_obj
            mod = obj.modifiers.new(name="Armature", type="ARMATURE")
            mod.object = arm_obj

        mesh.calc_loop_triangles()
        print(f"[HairMesh] {name:16s}: {len(mesh.loop_triangles):5d} tris, {self.card_count:3d} cards/strips, blink={with_blink}")
        return obj


# ---------------------------------------------------------------------------
# 4. Blender Preview/Export Materials
# ---------------------------------------------------------------------------
def _load_atlas_image(atlas_dir: Path, filename: str, colorspace="Non-Color"):
    path = atlas_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing required 4K Cycles hair atlas map: {path}")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_hair_export_material(name: str, atlas_dir: Path, blended: bool = False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Metallic"].default_value = 0.0

    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Color"

    img_alpha = _load_atlas_image(atlas_dir, "hair_atlas_alpha.png", "Non-Color")
    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = img_alpha

    img_nrm = _load_atlas_image(atlas_dir, "hair_atlas_normal.png", "Non-Color")
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = img_nrm
    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 0.75

    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Alpha"])
    nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.surface_render_method = "BLENDED" if blended else "DITHERED"
    return mat


def make_scalp_cap_material(name: str = "Mat_ScalpUnderCap"):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Metallic"].default_value = 0.0
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Color"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(vcol.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 5. Layer 1: ScalpUnderCap (0.8 mm BVH-Conformed, Tight Crown Shadow, Invisible Perimeter!)
# ---------------------------------------------------------------------------
def build_scalp_under_cap(surf: SculptedGroomSurface, arm_obj) -> bpy.types.Object:
    acc = HairMeshAccumulator()
    n_t = 72
    f_levels = np.array(
        [0.03, 0.065, 0.105, 0.15, 0.20, 0.26, 0.33, 0.41, 0.49, 0.57, 0.65, 0.73, 0.80, 0.86, 0.91, 0.95, 0.98],
        dtype=np.float64,
    )
    angles = np.linspace(-math.pi, math.pi, n_t, endpoint=False)

    for j, f in enumerate(f_levels):
        for i, t in enumerate(angles):
            low = harlan_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            # Direct unshrunk BVH hit + sleek 0.7..1.2 mm clearance (with outward normals!)
            p_skin, n_skin = surf.rig.ray_cranium(d)
            offset_m = 0.0007 + 0.0005 * _smoothstep(0.08, 0.28, float(f))
            pos = p_skin + n_skin * offset_m

            a_abs = abs(t)
            front_inset = 0.065 * math.exp(-((a_abs / 1.35) ** 2))
            nape_inset = 0.055 * math.exp(-(((a_abs - math.pi) / 0.85) ** 2))
            fade_f = _smoothstep(0.045 + front_inset + nape_inset, 0.165 + front_inset + nape_inset, float(f))
            sideburn_mask = 1.0 - 0.72 * math.exp(-(((a_abs - 1.28) / 0.16) ** 2)) * (1.0 - _smoothstep(0.10, 0.30, float(f)))
            alpha = fade_f * sideburn_mask

            silv = harlan_silver_weight(float(t), float(f))
            acc.verts.append(pos)
            acc.uvs.append((i / float(n_t), float(f)))
            acc.colors.append((silv, 0.74 + 0.18 * float(f), 0.50, alpha))
            acc.blink_deltas.append(np.zeros(3, dtype=np.float64))

    p_apex, n_apex = surf.rig.ray_cranium(np.array([0.0, 0.0, 1.0], dtype=np.float64))
    p_apex = p_apex + n_apex * 0.0012
    apex_idx = len(acc.verts)
    acc.verts.append(p_apex)
    acc.uvs.append((0.5, 1.0))
    acc.colors.append((harlan_silver_weight(0.0, 1.0), 0.90, 0.50, 1.0))
    acc.blink_deltas.append(np.zeros(3, dtype=np.float64))

    # Outward-facing winding: angles increase clockwise around +Z, f increases +Z -> (v00, v10, v11, v01) faces OUTWARD!
    for j in range(len(f_levels) - 1):
        for i in range(n_t):
            ni = (i + 1) % n_t
            v00 = j * n_t + i
            v01 = j * n_t + ni
            v11 = (j + 1) * n_t + ni
            v10 = (j + 1) * n_t + i
            acc.faces.append((v00, v10, v11, v01))

    top_row = (len(f_levels) - 1) * n_t
    for i in range(n_t):
        ni = (i + 1) % n_t
        acc.faces.append((top_row + i, apex_idx, top_row + ni))

    acc.card_count = 1
    return acc.build_object("ScalpUnderCap", arm_obj, make_scalp_cap_material(), with_blink=False)


# ---------------------------------------------------------------------------
# 6. Helper: Organic Sculpted Streamline Card Path on Cranial Surface
# ---------------------------------------------------------------------------
def build_streamline_path(
    surf: SculptedGroomSurface,
    t0: float,
    t1: float,
    f0: float,
    f1: float,
    layer_blend: float,
    lift_mid: float,
    root_sink: float = -0.0004,
    tip_flare: float = 0.0,
    s_wave_t: float = 0.0,
    s_wave_lift: float = 0.0,
    n_pts: int = 8,
):
    s = np.linspace(0.0, 1.0, n_pts, dtype=np.float64)
    bow = np.sin(math.pi * s)

    dt = ((t1 - t0 + math.pi) % TAU) - math.pi
    ts = t0 + dt * s + s_wave_t * np.sin(math.pi * s * 1.15) * bow

    low0 = harlan_hairline_elev(t0)
    low1 = harlan_hairline_elev(t0 + dt)
    e0 = low0 + (math.pi * 0.5 - low0) * f0
    e1 = low1 + (math.pi * 0.5 - low1) * f1
    es = e0 + (e1 - e0) * s

    fs = np.empty(n_pts, dtype=np.float64)
    path = np.empty((n_pts, 3), dtype=np.float64)
    for k in range(n_pts):
        lk = harlan_hairline_elev(float(ts[k]))
        fk = float(np.clip((es[k] - lk) / max(math.pi * 0.5 - lk, 0.08), 0.0, 0.994))
        fs[k] = fk
        p = surf.sample_blend(float(ts[k]), fk, layer_blend)
        n = surf.sample_normal(float(ts[k]), fk)
        rad_off = (
            root_sink * ((1.0 - s[k]) ** 2.0)
            + lift_mid * (bow[k] ** 0.90)
            + s_wave_lift * math.sin(TAU * s[k]) * bow[k]
            + tip_flare * (s[k] ** 2.2)
        )
        path[k] = p + n * rad_off

    if n_pts >= 5:
        path[1:-1] = 0.25 * (path[:-2] + 2.0 * path[1:-1] + path[2:])

    return path, ts, fs


# ---------------------------------------------------------------------------
# 7. Layer 2: HairCore (~560 Stratified Multi-Tier 3D Cards — ZERO Gaps!)
# ---------------------------------------------------------------------------
def build_hair_core(surf: SculptedGroomSurface, arm_obj, atlas_dir: Path) -> bpy.types.Object:
    """
    Stratified 3-Tier Volumetric Core Cards matching Harlan Reeves Turnaround:
      - Stratified azimuthal rings across crown, left part, temples, over-ear, & 3-row shingled
        occiput/nape (crossing +/- pi seamlessly!) -> ZERO vertical back split, ZERO crown holes!
    """
    acc = HairMeshAccumulator()
    rng = np.random.default_rng(74119)
    rand = rng.uniform
    origin = surf.rig.origin

    def emit_card(
        t0, t1, f0, f1, width, layer_blend, lift_mid, col_key,
        ao_base, root_sink=-0.0004, tip_flare=0.0, s_wave_t=0.0, s_wave_lift=0.0,
        cup=0.18, n_pts=8, silver_boost=0.0,
    ):
        path, ts, fs = build_streamline_path(
            surf, t0, t1, f0, f1, layer_blend, lift_mid,
            root_sink=root_sink, tip_flare=tip_flare,
            s_wave_t=s_wave_t, s_wave_lift=s_wave_lift, n_pts=n_pts,
        )
        card_silv_jit = float(rng.normal(0.0, 0.038))
        card_warm = float(np.clip(0.54 + rng.normal(0.0, 0.14), 0.22, 0.86))
        silv = np.array([np.clip(harlan_silver_weight(float(tk), float(fk)) + silver_boost + card_silv_jit, 0.08, 0.56) for tk, fk in zip(ts, fs)])
        s_arr = np.linspace(0.0, 1.0, n_pts)
        ao = np.clip(ao_base * (0.88 + 0.14 * s_arr), 0.52, 1.0)
        warm = np.full(n_pts, card_warm)
        alpha = np.ones(n_pts, dtype=np.float64)
        roll = float(rand(-0.20, 0.20))
        acc.add_card(
            path, origin, width, COL_UV[col_key],
            silv, ao, warm, alpha,
            cup_depth=cup, roll=roll, flip_u=bool(rng.random() < 0.5),
        )

    # =========================================================================
    # TIER 1: STRATIFIED FOUNDATION VOLUME (~248 Cards, Col 0 Dense Core Clump)
    # =========================================================================
    # 1A. Front & Mid Crown foundation sweeping from left-side part (t ~ -0.56) RIGHT (+X) & BACK!
    for t in np.linspace(-0.56, 1.05, 44):
        tj = t + rand(-0.02, 0.02)
        f0 = rand(0.020, 0.080)
        f1 = rand(0.54, 0.88)
        t1 = tj + rand(0.28, 0.58) * (1.0 - 0.30 * max(0.0, tj))
        emit_card(
            tj, t1, f0, f1, width=rand(0.024, 0.032), layer_blend=0.62,
            lift_mid=rand(0.0018, 0.0036), col_key="core", ao_base=0.74,
            s_wave_t=rand(-0.06, 0.08), cup=0.20,
        )

    # 1B. Upper Crown Continuous Dome & Whorl Seal (56 stratified cards -> ZERO sky peek-through!)
    for t in np.linspace(-math.pi, math.pi, 36, endpoint=False):
        tj = t + rand(-0.03, 0.03)
        f0 = rand(0.44, 0.74)
        if -0.58 < tj < 1.10:
            t1 = tj + rand(0.32, 0.82)
            f1 = float(np.clip(f0 + rand(0.16, 0.36), 0.62, 0.99))
        elif tj <= -0.58 and tj > -2.05:
            t1 = tj - rand(0.22, 0.54)
            f1 = max(0.14, f0 - rand(0.18, 0.40))
        else:
            t1 = tj + rand(-0.15, 0.15)
            f1 = max(0.16, f0 - rand(0.26, 0.44))
        emit_card(
            tj, t1, f0, f1, width=rand(0.026, 0.034), layer_blend=0.68,
            lift_mid=rand(0.0020, 0.0038), col_key="core", ao_base=0.76, cup=0.20,
        )
    # Top apex cap ring crossing right over the crown pole (f = 0.68 -> 0.99)!
    for t in np.linspace(-math.pi, math.pi, 20, endpoint=False):
        tj = t + rand(-0.04, 0.04)
        emit_card(
            tj, tj + rand(0.12, 0.38), rand(0.66, 0.82), rand(0.92, 0.992),
            width=rand(0.026, 0.034), layer_blend=0.70,
            lift_mid=rand(0.0018, 0.0032), col_key="core", ao_base=0.76, cup=0.18,
        )

    # 1B-Bridge: Parietal-Crown Seamless Bridge Band (32 wide cards, 16 per side!)
    # Seals the exact upper-left & upper-right parietal parting seam (|t| in [0.95, 2.30], f in [0.88 -> 0.34])
    # so ZERO scalp or sky slivers EVER peek through from 3/4 or Side profiles!
    for sign in (-1.0, 1.0):
        for t_abs in np.linspace(0.95, 2.30, 16):
            tj = sign * (t_abs + rand(-0.02, 0.02))
            t1 = tj + sign * rand(0.18, 0.42)
            emit_card(
                tj, t1, rand(0.74, 0.92), rand(0.32, 0.50),
                width=rand(0.028, 0.036), layer_blend=0.72,
                lift_mid=rand(0.0018, 0.0034), col_key="core", ao_base=0.76, cup=0.20,
            )

    # 1C. Left-Side Part Seal & Left Temple Foundation (40 stratified cards — ZERO part wedge!)
    for t in np.linspace(-1.25, -0.48, 18):
        tj = t + rand(-0.02, 0.02)
        f0 = rand(0.015, 0.12)
        t1 = tj - rand(0.28, 0.56)
        f1 = rand(0.24, 0.48)
        emit_card(
            tj, t1, f0, f1, width=rand(0.021, 0.028), layer_blend=0.62,
            lift_mid=rand(0.0014, 0.0030), col_key="core", ao_base=0.74, cup=0.18,
        )
    for t in np.linspace(-1.90, -0.52, 22):
        tj = t + rand(-0.025, 0.025)
        f0 = rand(0.24, 0.62)
        t1 = tj - rand(0.18, 0.40)
        f1 = rand(0.010, 0.10)
        emit_card(
            tj, t1, f0, f1, width=rand(0.021, 0.028), layer_blend=0.62,
            lift_mid=rand(0.0014, 0.0030), col_key="core", ao_base=0.74, cup=0.18,
        )

    # 1D. Right Side & Temple Foundation (30 stratified cards bridging front wave to ear!)
    for t in np.linspace(0.75, 1.96, 30):
        tj = t + rand(-0.025, 0.025)
        f0 = rand(0.24, 0.62)
        f1 = rand(0.008, 0.09)
        t1 = tj + rand(0.14, 0.34)
        emit_card(
            tj, t1, f0, f1, width=rand(0.021, 0.028), layer_blend=0.60,
            lift_mid=rand(0.0014, 0.0028), col_key="core", ao_base=0.74, cup=0.18,
        )

    # 1E. STRATIFIED 3-ROW SHINGLED BACK OCCIPUT & NAPE (78 cards crossing +/- pi seamlessly!)
    # Parameterize back azimuth continuously as `ang_back in [-1.32, +1.32]` -> `t = pi + ang_back`!
    # Row 1: Upper Occiput (f = 0.86 -> 0.40)
    for b_a in np.linspace(-1.32, 1.32, 24):
        tj = math.pi + b_a + rand(-0.025, 0.025)
        emit_card(
            tj, tj + rand(-0.10, 0.10), rand(0.72, 0.90), rand(0.36, 0.48),
            width=rand(0.026, 0.034), layer_blend=0.68,
            lift_mid=rand(0.0018, 0.0034), col_key="core", ao_base=0.74, cup=0.20,
        )
    # Row 2: Mid Occiput (f = 0.56 -> 0.14)
    for b_a in np.linspace(-1.30, 1.30, 26):
        tj = math.pi + b_a + rand(-0.022, 0.022)
        emit_card(
            tj, tj + rand(-0.09, 0.09), rand(0.46, 0.62), rand(0.12, 0.22),
            width=rand(0.025, 0.032), layer_blend=0.66,
            lift_mid=rand(0.0014, 0.0030), col_key="core", ao_base=0.74, cup=0.20,
        )
    # Row 3: Lower Nape Shingle (f = 0.28 -> 0.005) — 100% solid barbershop taper, ZERO vertical center split!
    for b_a in np.linspace(-1.26, 1.26, 28):
        tj = math.pi + b_a + rand(-0.020, 0.020)
        emit_card(
            tj, tj + rand(-0.07, 0.07), rand(0.22, 0.34), rand(0.004, 0.035),
            width=rand(0.023, 0.030), layer_blend=0.64,
            lift_mid=rand(0.0010, 0.0022), col_key="core", ao_base=0.74, cup=0.18,
        )

    # =========================================================================
    # TIER 2: DIRECTIONAL PART CREST, RELAXED WAVY CROWN & OCCIPUT (~164 Cards, Col 1)
    # =========================================================================
    # 2A. Relaxed Brushed-Back Wavy Front-Top & Crown Sweep (66 cards)
    for k in range(66):
        if k < 36:
            t0 = rand(-0.56, 0.58)
            f0 = rand(0.032, 0.22)
            t1 = t0 + rand(0.42, 0.96) * (1.0 - 0.25 * max(0.0, t0))
            f1 = min(0.94, f0 + rand(0.36, 0.62))
            lift = rand(0.0026, 0.0052)
            sw_t = rand(0.05, 0.15)
        else:
            t0 = rand(-0.56, 0.96)
            f0 = rand(0.28, 0.68)
            t1 = t0 + rand(0.48, 1.15)
            f1 = min(0.98, f0 + rand(0.18, 0.42))
            lift = rand(0.0026, 0.0050)
            sw_t = rand(-0.10, 0.14)
        emit_card(
            t0, t1, f0, f1, width=rand(0.019, 0.027), layer_blend=0.92,
            lift_mid=lift, col_key="crown", ao_base=0.88,
            s_wave_t=sw_t, s_wave_lift=rand(-0.0008, 0.0012),
            tip_flare=rand(0.0003, 0.0014), cup=0.22, n_pts=9,
        )

    # 2B. Left-Side Part Crest & Upper-Left Temple Sweep (34 cards)
    for k in range(34):
        if k < 16:
            t0 = rand(-0.92, -0.50)
            f0 = rand(0.025, 0.24)
            t1 = t0 - rand(0.38, 0.78)
            f1 = rand(0.18, 0.48)
        else:
            t0 = rand(-1.22, -0.54)
            f0 = rand(0.22, 0.58)
            t1 = t0 - rand(0.34, 0.74)
            f1 = max(0.04, f0 - rand(0.10, 0.30))
        emit_card(
            t0, t1, f0, f1, width=rand(0.017, 0.024), layer_blend=0.90,
            lift_mid=rand(0.0022, 0.0044), col_key="crown", ao_base=0.86,
            s_wave_t=-rand(0.04, 0.12), tip_flare=rand(0.0003, 0.0014), cup=0.20, n_pts=9,
        )

    # 2C. Right-Parietal Wavy Roll (22 cards)
    for k in range(22):
        t0 = rand(0.30, 0.96)
        f0 = rand(0.06, 0.36)
        t1 = t0 + rand(0.38, 0.80)
        f1 = min(0.86, f0 + rand(0.18, 0.44))
        emit_card(
            t0, t1, f0, f1, width=rand(0.016, 0.024), layer_blend=0.94,
            lift_mid=rand(0.0024, 0.0048), col_key="crown", ao_base=0.88,
            s_wave_t=rand(0.06, 0.16), tip_flare=rand(0.0003, 0.0014), cup=0.22, n_pts=9,
        )

    # 2D. Stratified Rear Crown & Occipital Sculpted Locks (42 cards crossing +/- pi cleanly!)
    for b_a in np.linspace(-1.42, 1.42, 22):
        t0 = math.pi + b_a + rand(-0.03, 0.03)
        emit_card(
            t0, t0 + rand(-0.14, 0.14), rand(0.56, 0.90), rand(0.18, 0.38),
            width=rand(0.020, 0.028), layer_blend=0.92,
            lift_mid=rand(0.0024, 0.0046), col_key="crown", ao_base=0.86,
            s_wave_t=rand(-0.07, 0.07), tip_flare=rand(0.0003, 0.0013), cup=0.20, n_pts=9,
        )
    for b_a in np.linspace(-1.36, 1.36, 20):
        t0 = math.pi + b_a + rand(-0.03, 0.03)
        emit_card(
            t0, t0 + rand(-0.10, 0.10), rand(0.30, 0.50), rand(0.04, 0.16),
            width=rand(0.018, 0.025), layer_blend=0.88,
            lift_mid=rand(0.0016, 0.0032), col_key="crown", ao_base=0.84,
            s_wave_t=rand(-0.05, 0.05), cup=0.18, n_pts=8,
        )

    # =========================================================================
    # TIER 3: STRATIFIED TEMPLES, SIDEBURNS, OVER-EAR & TAPERED NAPE (~148 Cards, Col 2)
    # =========================================================================
    for sign in (-1.0, 1.0):
        # 3A. Sleek Stratified Sideburns & Pre-Ear Bridge (18 cards per side -> ZERO pre-ear notch!)
        for t_abs in np.linspace(1.04, 1.46, 18):
            t0 = sign * (t_abs + rand(-0.015, 0.015))
            t1 = t0 + sign * rand(0.02, 0.12)
            f0 = rand(0.16, 0.42)
            f1 = rand(0.002, 0.038)
            emit_card(
                t0, t1, f0, f1, width=rand(0.013, 0.018), layer_blend=0.80,
                lift_mid=rand(0.0007, 0.0017), col_key="temple", ao_base=0.84,
                root_sink=-0.0002, cup=0.14, n_pts=7, silver_boost=0.01,
            )

        # 3B. Snug Stratified Over-Ear Arch & Mid-Temple Locks (28 cards per side)
        for t_abs in np.linspace(1.12, 2.02, 28):
            t0 = sign * (t_abs + rand(-0.018, 0.018))
            t1 = t0 + sign * rand(0.10, 0.28)
            f0 = rand(0.20, 0.54)
            f1 = rand(0.002, 0.075)
            emit_card(
                t0, t1, f0, f1, width=rand(0.015, 0.022), layer_blend=0.84,
                lift_mid=rand(0.0010, 0.0022), col_key="temple", ao_base=0.84,
                root_sink=-0.0002, cup=0.16, n_pts=7, silver_boost=0.01,
            )

    # 3C. Stratified Behind-Ear & Tapered Lower Nape Finishing Row (56 cards crossing +/- pi!)
    for b_a in np.linspace(-1.32, 1.32, 30):
        t0 = math.pi + b_a + rand(-0.018, 0.018)
        emit_card(
            t0, t0 + rand(-0.06, 0.06), rand(0.18, 0.34), rand(0.002, 0.030),
            width=rand(0.015, 0.022), layer_blend=0.82,
            lift_mid=rand(0.0008, 0.0018), col_key="temple", ao_base=0.82,
            root_sink=-0.0002, cup=0.15, n_pts=7,
        )
    for b_a in np.linspace(-1.26, 1.26, 26):
        t0 = math.pi + b_a + rand(-0.018, 0.018)
        emit_card(
            t0, t0 + rand(-0.05, 0.05), rand(0.10, 0.20), rand(0.000, 0.012),
            width=rand(0.013, 0.019), layer_blend=0.72,
            lift_mid=rand(0.0005, 0.0012), col_key="temple", ao_base=0.80,
            root_sink=-0.0002, cup=0.12, n_pts=6,
        )

    # Softly tucked part-bridging locks behind the vellus hairline (no poking corner!)
    for k in range(10):
        t0 = rand(-0.62, -0.44)
        f0 = rand(0.065, 0.22)
        t1 = t0 + rand(0.26, 0.52)
        f1 = rand(0.36, 0.68)
        emit_card(
            t0, t1, f0, f1, width=rand(0.015, 0.021), layer_blend=0.70,
            lift_mid=rand(0.0014, 0.0028), col_key="crown", ao_base=0.80,
            root_sink=-0.0009, s_wave_t=rand(0.04, 0.11), cup=0.18, n_pts=8,
        )

    mat = make_hair_export_material("Mat_HairCore", atlas_dir, blended=False)
    return acc.build_object("HairCore", arm_obj, mat, with_blink=False, temple_clear_rig=surf.rig)


# ---------------------------------------------------------------------------
# 8. Layer 3: HairFringe (~198 Alpha-Blended Soft Vellus Hairline + Flyaways!)
# ---------------------------------------------------------------------------
def build_hair_fringe(surf: SculptedGroomSurface, arm_obj, atlas_dir: Path) -> bpy.types.Object:
    acc = HairMeshAccumulator()
    rng = np.random.default_rng(88227)
    rand = rng.uniform
    origin = surf.rig.origin

    # 3A. Ultra-Soft Vellus / Baby-Hair Hairline Transition (64 forehead + 12 part + 24 temples + 28 nape = 128 cards!)
    for t in np.linspace(-1.14, 1.14, 64):
        tj = t + rand(-0.020, 0.020)
        if tj > -0.54:
            t1 = tj + rand(0.14, 0.34)
        else:
            t1 = tj - rand(0.14, 0.32)
        n_pts = 7
        s = np.linspace(0.0, 1.0, n_pts)
        dt = ((t1 - tj + math.pi) % TAU) - math.pi
        ts = tj + dt * s + (0.04 if tj > -0.54 else -0.04) * np.sin(math.pi * s)

        e_lead = rand(-0.052, -0.012)
        e_span = rand(0.20, 0.35)
        path = np.empty((n_pts, 3), dtype=np.float64)
        silv = np.empty(n_pts, dtype=np.float64)
        for k in range(n_pts):
            lk = harlan_hairline_elev(float(ts[k]))
            ek = lk + e_lead * (1.0 - s[k]) + e_span * s[k]
            fk_est = float(np.clip((ek - lk) / max(math.pi * 0.5 - lk, 0.1), 0.0, 0.45))
            d = np.array([math.sin(ts[k]) * math.cos(ek), math.cos(ts[k]) * math.cos(ek), math.sin(ek)], dtype=np.float64)
            p_sk, n_sk = surf.rig.ray_cranium(d)
            p_loft = surf.sample_loft(float(ts[k]), fk_est)
            lift = (0.0006 + 0.0014 * s[k]) * (1.0 - 0.5 * s[k])
            blend = (s[k] ** 1.45) * 0.65
            path[k] = p_sk * (1.0 - blend) + p_loft * blend + n_sk * lift
            silv[k] = float(np.clip(harlan_silver_weight(float(ts[k]), fk_est) + rng.normal(0.0, 0.03), 0.10, 0.54))

        ao = np.linspace(0.86, 0.98, n_pts)
        warm = np.full(n_pts, float(np.clip(0.52 + rng.normal(0.0, 0.12), 0.25, 0.80)))
        alpha = np.array([0.0, 0.56, 0.88, 0.92, 0.78, 0.40, 0.0], dtype=np.float64)
        acc.add_card(
            path, origin, width=rand(0.013, 0.020), u_bounds=COL_UV["vellus"],
            silver_vals=silv, ao_vals=ao, warm_vals=warm, alpha_vals=alpha,
            cup_depth=0.06, roll=float(rand(-0.08, 0.08)), flip_u=bool(rng.random() < 0.5),
        )

    # Extra soft baby-hair fan around the left-side part corner (t in [-0.76, -0.40])!
    for t in np.linspace(-0.76, -0.40, 12):
        tj = t + rand(-0.015, 0.015)
        t1 = tj + (rand(0.18, 0.36) if tj > -0.54 else -rand(0.18, 0.36))
        path, ts, fs = build_streamline_path(
            surf, tj, t1, rand(0.005, 0.06), rand(0.16, 0.30),
            layer_blend=0.60, lift_mid=0.0014, root_sink=-0.0002, n_pts=7,
        )
        silv = np.array([np.clip(harlan_silver_weight(float(tk), float(fk)), 0.12, 0.52) for tk, fk in zip(ts, fs)])
        ao = np.linspace(0.86, 0.98, 7)
        warm = np.full(7, 0.52)
        alpha = np.array([0.0, 0.52, 0.84, 0.88, 0.72, 0.34, 0.0], dtype=np.float64)
        acc.add_card(
            path, origin, width=rand(0.012, 0.018), u_bounds=COL_UV["vellus"],
            silver_vals=silv, ao_vals=ao, warm_vals=warm, alpha_vals=alpha,
            cup_depth=0.06, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    # Temples, sideburns & over-ear vellus transition (32 cards -> silky cheek sideburn fade!)
    for sign in (-1.0, 1.0):
        for t_abs in np.linspace(1.04, 1.96, 16):
            tj = sign * (t_abs + rand(-0.025, 0.025))
            t1 = tj + sign * rand(0.04, 0.16)
            path, ts, fs = build_streamline_path(
                surf, tj, t1, rand(0.14, 0.28), 0.001, layer_blend=0.45, lift_mid=rand(0.0007, 0.0016),
                root_sink=-0.0002, tip_flare=0.0003, n_pts=7,
            )
            silv = np.array([np.clip(harlan_silver_weight(float(tk), float(fk)), 0.12, 0.54) for tk, fk in zip(ts, fs)])
            ao = np.linspace(0.84, 0.98, 7)
            warm = np.full(7, 0.50)
            alpha = np.array([0.0, 0.54, 0.84, 0.88, 0.72, 0.36, 0.0], dtype=np.float64)
            acc.add_card(
                path, origin, width=rand(0.012, 0.018), u_bounds=COL_UV["vellus"],
                silver_vals=silv, ao_vals=ao, warm_vals=warm, alpha_vals=alpha,
                cup_depth=0.06, roll=0.0, flip_u=bool(rng.random() < 0.5),
            )

    # Stratified nape baby-hair neck-fade (28 cards crossing +/- pi seamlessly!)
    for b_a in np.linspace(-1.28, 1.28, 28):
        tj = math.pi + b_a + rand(-0.025, 0.025)
        t1 = tj + rand(-0.04, 0.04)
        path, ts, fs = build_streamline_path(
            surf, tj, t1, rand(0.10, 0.20), 0.000, layer_blend=0.40, lift_mid=0.0007,
            root_sink=-0.0002, n_pts=7,
        )
        silv = np.array([np.clip(harlan_silver_weight(float(tk), float(fk)), 0.12, 0.50) for tk, fk in zip(ts, fs)])
        ao = np.linspace(0.82, 0.96, 7)
        warm = np.full(7, 0.48)
        alpha = np.array([0.0, 0.54, 0.84, 0.84, 0.66, 0.30, 0.0], dtype=np.float64)
        acc.add_card(
            path, origin, width=rand(0.014, 0.020), u_bounds=COL_UV["vellus"],
            silver_vals=silv, ao_vals=ao, warm_vals=warm, alpha_vals=alpha,
            cup_depth=0.06, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    # 3B. Wispy Silhouette Flyaways & Breakup Strands (~72 Cards, Col 3)
    for k in range(40):
        t0 = rand(-0.62, 0.82)
        f0 = rand(0.06, 0.62)
        if t0 > -0.52:
            t1 = t0 + rand(0.45, 1.02)
            sw_t = rand(0.05, 0.16)
        else:
            t1 = t0 - rand(0.32, 0.72)
            sw_t = -rand(0.05, 0.14)
        f1 = min(0.95, f0 + rand(0.22, 0.48))
        path, ts, fs = build_streamline_path(
            surf, t0, t1, f0, f1, layer_blend=1.0, lift_mid=rand(0.0020, 0.0042),
            root_sink=-0.0005, tip_flare=rand(0.0004, 0.0012),
            s_wave_t=sw_t, s_wave_lift=rand(-0.0007, 0.0010), n_pts=9,
        )
        silv = np.array([np.clip(harlan_silver_weight(float(tk), float(fk)) + rng.normal(0.0, 0.04), 0.10, 0.54) for tk, fk in zip(ts, fs)])
        ao = np.linspace(0.90, 1.0, 9)
        warm = np.full(9, float(np.clip(0.54 + rng.normal(0.0, 0.14), 0.25, 0.85)))
        alpha = np.array([0.0, 0.65, 0.92, 0.95, 0.95, 0.92, 0.85, 0.62, 0.0], dtype=np.float64)
        acc.add_card(
            path, origin, width=rand(0.009, 0.015), u_bounds=COL_UV["wispy"],
            silver_vals=silv, ao_vals=ao, warm_vals=warm, alpha_vals=alpha,
            cup_depth=0.20, roll=float(rand(-0.26, 0.26)), flip_u=bool(rng.random() < 0.5),
        )

    for k in range(32):
        if k < 18:
            sign = -1.0 if (k % 2 == 0) else 1.0
            t0 = sign * rand(0.95, 1.94)
            t1 = t0 + sign * rand(0.20, 0.48)
            f0 = rand(0.22, 0.62)
            f1 = max(0.05, f0 - rand(0.14, 0.34))
            lift = rand(0.0020, 0.0042)
        else:
            b_a = rand(-1.25, 1.25)
            t0 = math.pi + b_a
            t1 = t0 + rand(-0.18, 0.18)
            f0 = rand(0.36, 0.84)
            f1 = max(0.08, f0 - rand(0.24, 0.46))
            lift = rand(0.0024, 0.0048)
        path, ts, fs = build_streamline_path(
            surf, t0, t1, f0, f1, layer_blend=1.0, lift_mid=lift,
            root_sink=-0.0004, tip_flare=rand(0.0008, 0.0022),
            s_wave_t=rand(-0.07, 0.07), n_pts=8,
        )
        silv = np.array([np.clip(harlan_silver_weight(float(tk), float(fk)) + rng.normal(0.0, 0.04), 0.12, 0.54) for tk, fk in zip(ts, fs)])
        ao = np.linspace(0.88, 1.0, 8)
        warm = np.full(8, 0.52)
        alpha = np.array([0.0, 0.65, 0.90, 0.94, 0.92, 0.84, 0.56, 0.0], dtype=np.float64)
        acc.add_card(
            path, origin, width=rand(0.009, 0.015), u_bounds=COL_UV["wispy"],
            silver_vals=silv, ao_vals=ao, warm_vals=warm, alpha_vals=alpha,
            cup_depth=0.18, roll=float(rand(-0.24, 0.24)), flip_u=bool(rng.random() < 0.5),
        )

    mat = make_hair_export_material("Mat_HairFringe", atlas_dir, blended=True)
    return acc.build_object("HairFringe", arm_obj, mat, with_blink=False, temple_clear_rig=surf.rig)


# ---------------------------------------------------------------------------
# 9. Layer 4: Sculpted 3D Multi-Stratum Feathered Eyebrows (Calm Masculine Horizontal Arch!)
# ---------------------------------------------------------------------------
def build_eyebrows(rig: HeadCranialRig, arm_obj, atlas_dir: Path) -> bpy.types.Object:
    """
    3 gently staggered BVH-conformed curved 3D brow layers matching Harlan's calm, warm,
    confident horizontal-masculine brows in `harlan_reeves_turnaround.jpg` Head Study!
    """
    acc = HairMeshAccumulator()
    u_lo, u_hi = COL_UV["brow"]
    v_med, v_lat = 0.522, 0.978

    n_along = 18
    n_cross = 5
    u_a = np.linspace(0.0, 1.0, n_along)
    v_c = np.linspace(-1.0, 1.0, n_cross)

    # Full confident masculine horizontal span sitting cleanly just above top rim of spectacles!
    x_in = 0.0086
    x_out = 0.0585
    z_base = rig.eye_z + 0.0156  # calm grounded height matching turnaround Head Study!

    strata = [
        (0.0010, 0.0000, 0.96, 0.78, 0.92, 0.13),
        (0.0017, 0.0003, 1.02, 0.88, 0.96, 0.17),
        (0.0024, 0.0006, 1.05, 0.98, 0.78, 0.21),
    ]

    for sign in (-1.0, 1.0):
        base_pts = np.empty((n_along, n_cross, 3), dtype=np.float64)
        base_nrms = np.empty((n_along, n_cross, 3), dtype=np.float64)
        for ia, ua in enumerate(u_a):
            x_target = sign * (x_in + (x_out - x_in) * ua)
            # Straighter calm masculine arch (NO surprised high curve!)
            arch = 0.0018 * math.sin(math.pi * (ua ** 0.85)) - 0.0017 * (ua ** 2.3)
            z_c = z_base + arch
            half_h = 0.0062 * (0.96 + 0.10 * math.sin(math.pi * ua)) * (1.0 - 0.28 * (ua ** 1.8))

            for ic, vc in enumerate(v_c):
                z_q = z_c + vc * half_h
                pivot = np.array([0.0, rig.origin[1] + 0.015, z_q], dtype=np.float64)
                aim_pt = np.array([x_target, rig.forehead_y, z_q], dtype=np.float64)
                out_dir = _unit(aim_pt - pivot)
                ray_orig = pivot + out_dir * 0.22
                hit, nrm, _fi, _d = rig.bvh_full.ray_cast(Vector(ray_orig), Vector(-out_dir), 0.22)
                if hit is not None:
                    p_s = np.array(hit, dtype=np.float64)
                    n_s = _unit(np.array(nrm, dtype=np.float64))
                    if np.dot(n_s, out_dir) < 0.0:
                        n_s = -n_s
                else:
                    p_s, n_s = rig.project_full(aim_pt)
                base_pts[ia, ic] = p_s
                base_nrms[ia, ic] = _unit(0.65 * n_s + 0.35 * out_dir)

        for _ in range(2):
            base_pts[1:-1] = 0.25 * (base_pts[:-2] + 2.0 * base_pts[1:-1] + base_pts[2:])
            base_nrms[1:-1] = 0.25 * (base_nrms[:-2] + 2.0 * base_nrms[1:-1] + base_nrms[2:])

        for s_idx, (n_off, z_sh, w_sc, ao_v, al_v, silv_v) in enumerate(strata):
            v_start = len(acc.verts)
            for ia, ua in enumerate(u_a):
                for ic, vc in enumerate(v_c):
                    p_s = base_pts[ia, ic]
                    n_s = _unit(base_nrms[ia, ic])
                    ridge_arch = (1.0 - vc * vc) * 0.00050 * (s_idx + 1) * 0.5
                    pos = p_s + n_s * (n_off + ridge_arch) + np.array([0.0, 0.0, z_sh], dtype=np.float64)
                    p_near, n_near = rig.project_full(pos)
                    clearance = float(np.dot(pos - p_near, n_near))
                    min_clear = 0.0008 + 0.00045 * s_idx
                    if clearance < min_clear:
                        pos = p_near + n_near * min_clear

                    acc.verts.append(pos)
                    uv_u = u_lo + (0.5 * (vc + 1.0)) * (u_hi - u_lo)
                    uv_v = v_med + ua * (v_lat - v_med)
                    acc.uvs.append((uv_u, uv_v))

                    silv_pt = silv_v * (0.72 + 0.42 * ua)
                    edge_f = 1.0 - 0.16 * (vc * vc)
                    acc.colors.append((silv_pt, ao_v, 0.48, al_v * edge_f))
                    acc.blink_deltas.append(np.zeros(3, dtype=np.float64))

            for ia in range(n_along - 1):
                for ic in range(n_cross - 1):
                    a = v_start + ia * n_cross + ic
                    b = a + 1
                    c = a + n_cross + 1
                    d = a + n_cross
                    if sign > 0:
                        acc.faces.append((a, d, c, b))
                    else:
                        acc.faces.append((a, b, c, d))
            acc.card_count += 1

    mat = make_hair_export_material("Mat_Eyebrows", atlas_dir, blended=True)
    return acc.build_object("Eyebrows", arm_obj, mat, with_blink=False)


# ---------------------------------------------------------------------------
# 10. Layer 5: Smooth Spline-Fitted Curved 3D Upper & Lower Eyelashes (Synced Blink!)
# ---------------------------------------------------------------------------
def build_eyelashes(rig: HeadCranialRig, arm_obj, atlas_dir: Path) -> bpy.types.Object:
    acc = HairMeshAccumulator()
    n_u = 18
    n_v = 4

    has_blink = rig.blink_deltas is not None
    if has_blink:
        b_mag = np.linalg.norm(rig.blink_deltas, axis=1)
        upper_lid_all = np.flatnonzero((b_mag > 0.0025) & (rig.blink_deltas[:, 2] < -0.0020))
    else:
        upper_lid_all = np.array([], dtype=np.int32)

    def sample_blink_delta(pt: np.ndarray, is_upper: bool, tip_frac: float) -> np.ndarray:
        if not has_blink:
            return np.zeros(3, dtype=np.float64)
        d2 = np.sum((rig.verts - pt[None, :]) ** 2, axis=1)
        idx = np.argpartition(d2, 8)[:8]
        w = 1.0 / np.maximum(np.sqrt(d2[idx]), 2e-4)
        w /= w.sum()
        delta = (w[:, None] * rig.blink_deltas[idx]).sum(axis=0)
        if is_upper:
            delta = delta + np.array([0.0, -0.0005 * tip_frac, -0.0020 * tip_frac], dtype=np.float64)
        else:
            delta = delta * 0.40
        return delta

    for sign in (-1.0, 1.0):
        ec = rig.eye_l if sign < 0 else rig.eye_r
        eye_r = 0.0124
        u_vals = np.linspace(0.0, 1.0, n_u)

        if len(upper_lid_all) >= 8:
            side_ids = upper_lid_all[rig.verts[upper_lid_all, 0] * sign > 0.0]
            s_pts = rig.verts[side_ids]
            x_abs = np.abs(s_pts[:, 0])
            x_lo = float(np.percentile(x_abs, 5))
            x_hi = float(np.percentile(x_abs, 95))

            raw_pts = []
            for ua in np.linspace(0.0, 1.0, 12):
                xq = x_lo + (x_hi - x_lo) * ua
                band = s_pts[np.abs(x_abs - xq) < 0.0045]
                if len(band):
                    score = band[:, 1] - 0.65 * band[:, 2]
                    raw_pts.append(band[int(np.argmax(score))])
            raw_pts = np.array(raw_pts, dtype=np.float64)
            u_raw = (np.abs(raw_pts[:, 0]) - x_lo) / max(x_hi - x_lo, 1e-5)
            py_c = np.polyfit(u_raw, raw_pts[:, 1], 2)
            pz_c = np.polyfit(u_raw, raw_pts[:, 2], 2)
            upper_margin = np.column_stack([
                sign * (x_lo + (x_hi - x_lo) * u_vals),
                np.polyval(py_c, u_vals) + 0.0005,
                np.polyval(pz_c, u_vals) - 0.0002,
            ])
            for k in range(n_u):
                rel = upper_margin[k] - ec
                rn = float(np.linalg.norm(rel))
                if rn < eye_r + 0.0007:
                    upper_margin[k] = ec + _unit(rel) * (eye_r + 0.0008)
        else:
            upper_margin = []
            for ua in u_vals:
                az = sign * (-0.42 + 0.90 * ua)
                el = 0.14 + 0.22 * math.sin(math.pi * ua)
                pt = ec + np.array([eye_r * math.cos(el) * math.sin(az), eye_r * math.cos(el) * math.cos(az), eye_r * math.sin(el)])
                p_h, n_h = rig.project_full(pt)
                upper_margin.append(p_h + n_h * 0.0005)
            upper_margin = np.array(upper_margin, dtype=np.float64)

        lower_margin = []
        for ua in u_vals:
            az = sign * (-0.36 + 0.80 * ua)
            el = -0.26 - 0.10 * math.sin(math.pi * ua)
            pt = ec + np.array([(eye_r + 0.0009) * math.cos(el) * math.sin(az), (eye_r + 0.0009) * math.cos(el) * math.cos(az), (eye_r + 0.0009) * math.sin(el)])
            p_h, n_h = rig.project_full(pt)
            lower_margin.append(p_h + n_h * 0.0004)
        lower_margin = np.array(lower_margin, dtype=np.float64)
        for _ in range(3):
            lower_margin[1:-1] = 0.25 * (lower_margin[:-2] + 2.0 * lower_margin[1:-1] + lower_margin[2:])

        # Upper Lash Strip
        u_lo, u_hi = COL_UV["lash_u"]
        v_lo, v_hi = 0.025, 0.478
        v_start = len(acc.verts)
        for iu, ua in enumerate(u_vals):
            root = upper_margin[iu]
            llen = 0.0040 + 0.0014 * math.sin(math.pi * (ua ** 0.78))
            out_dir = _unit(np.array([sign * (0.14 * (ua - 0.35)), 0.96, -0.06], dtype=np.float64))
            up_curl = np.array([0.0, 0.0, 1.0], dtype=np.float64)
            base_bd = sample_blink_delta(root, is_upper=True, tip_frac=0.0)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + up_curl * (llen * 0.44 * (tv ** 1.70))
                acc.verts.append(pos)
                acc.uvs.append((u_lo + tv * (u_hi - u_lo), v_lo + ua * (v_hi - v_lo)))
                acc.colors.append((0.0, 0.72 + 0.25 * tv, 0.35, 0.96 * (1.0 - 0.10 * tv)))
                acc.blink_deltas.append(base_bd + np.array([0.0, -0.0005 * tv, -0.0020 * tv], dtype=np.float64))

        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b = a + 1
                c = a + n_v + 1
                d = a + n_v
                acc.faces.append((a, b, c, d) if sign > 0 else (a, d, c, b))
        acc.card_count += 1

        # Lower Lash Strip
        u_lo, u_hi = COL_UV["lash_l"]
        v_lo, v_hi = 0.030, 0.470
        v_start = len(acc.verts)
        for iu, ua in enumerate(u_vals):
            root = lower_margin[iu]
            llen = 0.0022 + 0.0007 * math.sin(math.pi * (ua ** 0.80))
            out_dir = _unit(np.array([sign * (0.10 * (ua - 0.40)), 0.90, -0.42], dtype=np.float64))
            base_bd = sample_blink_delta(root, is_upper=False, tip_frac=0.0)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + np.array([0.0, 0.0, -llen * 0.18 * (tv ** 1.6)])
                acc.verts.append(pos)
                acc.uvs.append((u_lo + tv * (u_hi - u_lo), v_lo + ua * (v_hi - v_lo)))
                acc.colors.append((0.0, 0.76 + 0.20 * tv, 0.35, 0.72 * (1.0 - 0.18 * tv)))
                acc.blink_deltas.append(base_bd)

        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b = a + 1
                c = a + n_v + 1
                d = a + n_v
                acc.faces.append((a, d, c, b) if sign > 0 else (a, b, c, d))
        acc.card_count += 1

    mat = make_hair_export_material("Mat_Eyelashes", atlas_dir, blended=True)
    return acc.build_object("Eyelashes", arm_obj, mat, with_blink=has_blink)


# ---------------------------------------------------------------------------
# 11. Public Module Entrypoint
# ---------------------------------------------------------------------------
def build_harlan_hair_groom(head_obj, arm_obj, atlas_dir) -> dict:
    """
    Build all 5 BVH-conformed AAA hair/brow/lash/scalp-cap meshes skinned cleanly to `arm_obj`
    (`head` bone) using the 4K Cycles Real-Strand Atlas in `atlas_dir`.
    """
    atlas_path = Path(atlas_dir)
    if not atlas_path.exists():
        raise FileNotFoundError(f"Atlas directory not found: {atlas_path}")

    rig = HeadCranialRig(head_obj, arm_obj)
    surf = SculptedGroomSurface(rig)

    for nm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes", "Hair"):
        old = bpy.data.objects.get(nm)
        if old is not None:
            old_mesh = old.data if old.type == "MESH" else None
            bpy.data.objects.remove(old, do_unlink=True)
            if old_mesh is not None and old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)

    brows_obj = build_eyebrows(rig, arm_obj, atlas_path)
    lashes_obj = build_eyelashes(rig, arm_obj, atlas_path)
    scalp_obj = build_scalp_under_cap(surf, arm_obj)
    core_obj = build_hair_core(surf, arm_obj, atlas_path)
    fringe_obj = build_hair_fringe(surf, arm_obj, atlas_path)

    objs = {
        "ScalpUnderCap": scalp_obj,
        "HairCore": core_obj,
        "HairFringe": fringe_obj,
        "Eyebrows": brows_obj,
        "Eyelashes": lashes_obj,
    }

    tri_counts = {}
    total_tris = 0
    max_z = -1e9
    for k, o in objs.items():
        o.data.calc_loop_triangles()
        tc = len(o.data.loop_triangles)
        tri_counts[k] = tc
        total_tris += tc
        mz = max((o.matrix_world @ v.co).z for v in o.data.vertices)
        max_z = max(max_z, mz)

    stats = {
        "tri_counts": tri_counts,
        "total_hair_tris": total_tris,
        "draw_surfaces": len(objs),
        "max_z_m": round(max_z, 4),
    }
    print(f"[HarlanHairGroom OK] {total_tris:,} tris across {len(objs)} surfaces | peak_z={max_z:.4f} m | {tri_counts}")
    return {**objs, "stats": stats}
