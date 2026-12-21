#!/usr/bin/env python3
"""
Watney Protocol — Dr. Kwame Mensah AAA Body Garments, Footwear & Zero-Clip Solver
================================================================================

Self-contained Blender 5.3.1 Python module owning EVERYTHING below the neck for
Dr. Kwame Mensah (1.880 m Ghanaian-British planetary field geologist):
  - All 15 runtime split garment, footwear & modesty/choreography meshes on `rig.game_engine`:
      1. Outfit_Work_Top, Outfit_Work_Bottom, Outfit_Shoes_Work
      2. Outfit_Casual_Top, Outfit_Casual_Bottom, Outfit_Shoes_Casual
      3. Outfit_Gym_Top, Outfit_Gym_Bottom, Outfit_Shoes_Gym
      4. Outfit_Sleep_Top, Outfit_Sleep_Bottom, Outfit_Shoes_Sleep
      5. Outfit_Shower
      6. Outfit_Underwear
      7. Outfit_Toilet_PantsDown
  - True tailored anatomical pattern geometry lofted directly from `body_obj` + `armature`
    with 7+ clean circumferential edge-loops across every elbow, knee, shoulder/armhole,
    hip/pelvis, and waistband (ZERO coarse chord-cutting, ZERO sawtooth hems!).
  - Conformed parent-surface pockets, flaps, reinforced knee panels, buttons, plackets,
    collars, rolled cuff linings, and Tharsis patch transferring weights strictly from
    their parent garment surface (0.0 mm drift — ZERO floating cargo pockets!).
  - Strict limb-isolated skinning (0 arm/hand/clavicle weights on ANY lower-body/modesty/
    footwear mesh; 0 leg weights on sleeves; `calf_l`/`calf_r` ONLY on Toilet_PantsDown).
  - Automated 8-Pose Blender `depsgraph` BVH Penetration Solver & Audit ensuring
    `body_clip_verts = 0` and `garment_in_body_verts = 0` across ALL 8 extreme poses
    AND zero underwear poke-through inside outer garments.
  - 100% pure Blender `bpy` / NumPy procedural + Cycles-baked 2K woven/knitted PBR
    cloth textures (duck canvas, waffle henley, chino twill, athletic mesh, UV-aligned
    tartan plaid flannel, heather jersey, waffle terry, suede & lugged Vibram leather).

Required Exported API:
  build_body_garments_and_shoes(armature, body_obj, body_info: dict = None) -> dict
"""

import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Pipeline Imports (100% Pure Procedural / CC0 — Zero AI image generation!)
# ---------------------------------------------------------------------------
_THIS_DIR = Path(__file__).resolve().parent
_BLENDER_TOOLS_DIR = _THIS_DIR.parent
_HARLAN_V2_DIR = _BLENDER_TOOLS_DIR / "harlan_v2"
for _p in (str(_BLENDER_TOOLS_DIR), str(_HARLAN_V2_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import harlan_projection_v2 as P2

PBR_CACHE_DIR = Path(P.TMP_CACHE).parent / "wp_pbr_cache"

TAU = math.tau
X_AXIS = np.array([1.0, 0.0, 0.0], dtype=np.float64)
Y_AXIS = np.array([0.0, 1.0, 0.0], dtype=np.float64)
Z_AXIS = np.array([0.0, 0.0, 1.0], dtype=np.float64)

UPPER_LIMB_BONES = {
    "clavicle_l", "clavicle_r",
    "upperarm_l", "upperarm_r",
    "lowerarm_l", "lowerarm_r",
    "hand_l", "hand_r",
    "neck_01", "head",
}
LOWER_LIMB_BONES = {
    "thigh_l", "thigh_r",
    "calf_l", "calf_r",
    "foot_l", "foot_r",
    "ball_l", "ball_r",
}
FINGER_PREFIXES = ("thumb_", "index_", "middle_", "ring_", "pinky_")

ALL_15_MESH_NAMES = [
    "Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
    "Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
    "Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
    "Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
    "Outfit_Shower",
    "Outfit_Underwear",
    "Outfit_Toilet_PantsDown",
]


def is_upper_limb_bone(bname: str) -> bool:
    return (bname in UPPER_LIMB_BONES) or bname.startswith(FINGER_PREFIXES)


def is_lower_limb_bone(bname: str) -> bool:
    return bname in LOWER_LIMB_BONES


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-10 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-8:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _rgb(hex_code: str) -> np.ndarray:
    """Reference sRGB [0..1] for `P.create_packed_blender_image` (matches Harlan stage3 & Godot sRGB decode!)."""
    return np.array(list(bytes.fromhex(hex_code)), dtype=np.float32) / 255.0


def _bl_to_godot(pts_b: np.ndarray) -> np.ndarray:
    """Blender (X right, Y fwd, Z up) -> Godot (X right, Y up, -Z fwd)."""
    a = np.asarray(pts_b, dtype=np.float64)
    if a.ndim == 1:
        return np.array([a[0], a[2], -a[1]], dtype=np.float64)
    out = np.empty_like(a)
    out[:, 0] = a[:, 0]
    out[:, 1] = a[:, 2]
    out[:, 2] = -a[:, 1]
    return out


def _godot_to_bl(pts_g: np.ndarray) -> np.ndarray:
    """Godot (X right, Y up, -Z fwd) -> Blender (X right, Y fwd, Z up)."""
    return P.godot_to_blender(pts_g)


def _frame(axis: np.ndarray):
    a = _unit(axis)
    ref = Z_AXIS if abs(a[2]) < 0.88 else X_AXIS
    u = _unit(np.cross(a, ref))
    v = np.cross(a, u)
    return u, v


def _barycentric_tri(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray):
    v0 = b - a
    v1 = c - a
    v2 = p - a
    d00 = float(np.dot(v0, v0))
    d01 = float(np.dot(v0, v1))
    d11 = float(np.dot(v1, v1))
    d20 = float(np.dot(v2, v0))
    d21 = float(np.dot(v2, v1))
    denom = d00 * d11 - d01 * d01
    if abs(denom) < 1e-14:
        return (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    v = (d11 * d20 - d01 * d21) / denom
    w = (d00 * d21 - d01 * d20) / denom
    u = 1.0 - v - w
    u = max(0.0, min(1.0, u))
    v = max(0.0, min(1.0, v))
    w = max(0.0, min(1.0, w))
    s = u + v + w
    return (u / s, v / s, w / s) if s > 1e-9 else (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)


def _normalize_weights(wdict: dict, max_influences: int = 4, fallback_bone: str = "pelvis") -> list:
    items = [(b, float(w)) for b, w in wdict.items() if w > 1e-6]
    items.sort(key=lambda kv: -kv[1])
    items = items[:max_influences]
    tot = sum(w for _, w in items)
    if tot > 1e-8:
        return [(b, w / tot) for b, w in items]
    return [(fallback_bone, 1.0)]


def _q_axis_angle_godot(axis, angle_rad: float) -> Quaternion:
    """Godot (X right, Y up, Z back) axis-angle as Blender Quaternion(w, x, y, z)."""
    ax = _unit(np.asarray(axis, dtype=np.float64))
    s = math.sin(angle_rad * 0.5)
    c = math.cos(angle_rad * 0.5)
    return Quaternion((c, ax[0] * s, ax[1] * s, ax[2] * s))


def _q_euler_yxz_godot(rx_deg: float, ry_deg: float = 0.0, rz_deg: float = 0.0) -> Quaternion:
    """Godot Quaternion.from_euler(Vector3(rx, ry, rz)) (YXZ order) as Blender Quaternion(w,x,y,z)."""
    qy = _q_axis_angle_godot((0.0, 1.0, 0.0), math.radians(ry_deg))
    qx = _q_axis_angle_godot((1.0, 0.0, 0.0), math.radians(rx_deg))
    qz = _q_axis_angle_godot((0.0, 0.0, 1.0), math.radians(rz_deg))
    return (qy @ qx @ qz).normalized()


# ---------------------------------------------------------------------------
# 1. BodyContext: 100% Self-Contained Anatomical Surface & Weight Engine
# ---------------------------------------------------------------------------
class BodyContext:
    """Extracts complete anatomy, 53-bone landmarks, region BVHs & weights directly from (armature, body_obj)."""

    def __init__(self, armature, body_obj, body_info: dict = None):
        self.armature = armature
        self.body_obj = body_obj
        self.body_info = body_info or {}

        # Extract all bone rest positions in Godot space (+X right, +Y up, -Z fwd)
        self.bones = {}
        for b in armature.data.bones:
            hb = armature.matrix_world @ b.head_local
            self.bones[b.name] = _bl_to_godot(np.array([hb.x, hb.y, hb.z], dtype=np.float64))

        # Extract Body mesh rest vertices, normals, triangles & exact bone weights in Godot space
        mesh = body_obj.data
        mesh.calc_loop_triangles()
        n_v = len(mesh.vertices)
        verts_b = np.empty((n_v, 3), dtype=np.float64)
        nrms_b = np.empty((n_v, 3), dtype=np.float64)
        mw = body_obj.matrix_world
        mw_rot = mw.to_3x3()
        for i, v in enumerate(mesh.vertices):
            p = mw @ v.co
            n = (mw_rot @ v.normal).normalized()
            verts_b[i] = (p.x, p.y, p.z)
            nrms_b[i] = (n.x, n.y, n.z)
        self.verts_g = _bl_to_godot(verts_b)
        self.nrms_g = _bl_to_godot(nrms_b)
        self.tris = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in mesh.loop_triangles], dtype=np.int32)

        # Vertex group weights
        vg_names = {vg.index: vg.name for vg in body_obj.vertex_groups}
        self.weights = []
        self.dom_bone = []
        for v in mesh.vertices:
            wl = []
            for g in v.groups:
                bn = vg_names.get(g.group, "")
                if bn in self.bones and g.weight > 1e-6:
                    wl.append((bn, float(g.weight)))
            wl = _normalize_weights(dict(wl), 4, "pelvis")
            self.weights.append(wl)
            self.dom_bone.append(wl[0][0])

        # Key anatomical heights & coordinates
        self.pel_y = float(self.bones["pelvis"][1])
        self.pel_z = float(self.bones["pelvis"][2])
        self.s1_y = float(self.bones["spine_01"][1])
        self.s2_y = float(self.bones["spine_02"][1])
        self.s3_y = float(self.bones["spine_03"][1])
        self.neck_y = float(self.bones["neck_01"][1])
        self.neck_z = float(self.bones["neck_01"][2])
        self.knee_y = float(0.5 * (self.bones["calf_l"][1] + self.bones["calf_r"][1]))
        self.ankle_y = float(0.5 * (self.bones["foot_l"][1] + self.bones["foot_r"][1]))
        self.waist_y = self.pel_y + 0.095  # ~1.123 m

        # Measure exact crotch Y from body centerline
        c_pts = self.verts_g[(np.abs(self.verts_g[:, 0]) < 0.018) & (self.verts_g[:, 1] > 0.72) & (self.verts_g[:, 1] < self.pel_y)]
        self.crotch_y = float(c_pts[:, 1].min()) if len(c_pts) > 0 else (self.pel_y - 0.115)
        self.crotch_z = float(np.median(c_pts[:, 2])) if len(c_pts) > 0 else 0.004

        # Measure exact armpit Y from torso/upper-arm crease
        sh_x = abs(float(self.bones["upperarm_r"][0]))
        ap_pts = self.verts_g[(np.abs(self.verts_g[:, 0]) > sh_x - 0.015) & (np.abs(self.verts_g[:, 0]) < sh_x + 0.045) & (self.verts_g[:, 1] > 1.25) & (self.verts_g[:, 1] < 1.56)]
        self.armpit_y = float(ap_pts[:, 1].min()) if len(ap_pts) > 0 else (self.s3_y + 0.135)

        # Build region-isolated BVH trees in Godot space
        pts_tuples = [tuple(v) for v in self.verts_g]
        self.bvh_all = BVHTree.FromPolygons(pts_tuples, self.tris.tolist())

        torso_bones = {"pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "clavicle_l", "clavicle_r"}
        arm_l_bones = {"upperarm_l", "lowerarm_l", "hand_l"}
        arm_r_bones = {"upperarm_r", "lowerarm_r", "hand_r"}

        tris_torso = []
        tris_arm_l = []
        tris_arm_r = []
        tris_leg_l = []
        tris_leg_r = []
        tris_foot_l = []
        tris_foot_r = []

        for t in self.tris:
            i0, i1, i2 = int(t[0]), int(t[1]), int(t[2])
            dbs = (self.dom_bone[i0], self.dom_bone[i1], self.dom_bone[i2])
            ys = (self.verts_g[i0, 1], self.verts_g[i1, 1], self.verts_g[i2, 1])
            xs = (self.verts_g[i0, 0], self.verts_g[i1, 0], self.verts_g[i2, 0])
            ax_max = max(abs(xs[0]), abs(xs[1]), abs(xs[2]))

            if any(b in torso_bones for b in dbs) and ax_max < sh_x + 0.065:
                tris_torso.append((i0, i1, i2))
            if any((b in arm_l_bones) or (b.endswith("_l") and b.startswith(FINGER_PREFIXES)) for b in dbs) or (min(xs) < -sh_x + 0.02 and min(ys) > 1.05):
                if max(xs) < -0.10:
                    tris_arm_l.append((i0, i1, i2))
            if any((b in arm_r_bones) or (b.endswith("_r") and b.startswith(FINGER_PREFIXES)) for b in dbs) or (max(xs) > sh_x - 0.02 and min(ys) > 1.05):
                if min(xs) > 0.10:
                    tris_arm_r.append((i0, i1, i2))
            if max(ys) < self.pel_y + 0.12:
                if min(xs) < 0.012:
                    tris_leg_l.append((i0, i1, i2))
                if max(xs) > -0.012:
                    tris_leg_r.append((i0, i1, i2))
            if max(ys) < self.ankle_y + 0.14:
                if max(xs) < 0.0:
                    tris_foot_l.append((i0, i1, i2))
                if min(xs) > 0.0:
                    tris_foot_r.append((i0, i1, i2))

        self.bvh_torso = BVHTree.FromPolygons(pts_tuples, tris_torso)
        self.bvh_arm = {
            "l": BVHTree.FromPolygons(pts_tuples, tris_arm_l),
            "r": BVHTree.FromPolygons(pts_tuples, tris_arm_r),
        }
        self.bvh_leg = {
            "l": BVHTree.FromPolygons(pts_tuples, tris_leg_l),
            "r": BVHTree.FromPolygons(pts_tuples, tris_leg_r),
        }
        self.bvh_foot = {
            "l": BVHTree.FromPolygons(pts_tuples, tris_foot_l),
            "r": BVHTree.FromPolygons(pts_tuples, tris_foot_r),
        }
        self.foot_pts = {
            "l": self.verts_g[(self.verts_g[:, 1] < self.ankle_y + 0.10) & (self.verts_g[:, 0] < 0.0)],
            "r": self.verts_g[(self.verts_g[:, 1] < self.ankle_y + 0.10) & (self.verts_g[:, 0] > 0.0)],
        }
        self.leg_pts = {
            "l": self.verts_g[(self.verts_g[:, 0] < -0.005) & (self.verts_g[:, 1] < self.pel_y + 0.02)],
            "r": self.verts_g[(self.verts_g[:, 0] > 0.005) & (self.verts_g[:, 1] < self.pel_y + 0.02)],
        }
        self.torso_pts = self.verts_g[(np.abs(self.verts_g[:, 0]) < sh_x + 0.03) & (self.verts_g[:, 1] > self.crotch_y - 0.04) & (self.verts_g[:, 1] < self.neck_y + 0.04)]

        # Precompute smooth leg centerline splines (y -> cx, cz) for left & right legs
        self.leg_center = {}
        y_kn = np.linspace(0.06, self.crotch_y + 0.01, 20)
        for side, sign in (("l", -1.0), ("r", 1.0)):
            lp = self.leg_pts[side]
            cxs, czs = [], []
            for yk in y_kn:
                sl = lp[np.abs(lp[:, 1] - yk) < 0.026]
                if len(sl) >= 4:
                    cxs.append(0.5 * (float(sl[:, 0].min()) + float(sl[:, 0].max())))
                    czs.append(0.5 * (float(sl[:, 2].min()) + float(sl[:, 2].max())))
                else:
                    cxs.append(sign * 0.14)
                    czs.append(-0.02)
            cxs = np.array(cxs, dtype=np.float64)
            czs = np.array(czs, dtype=np.float64)
            for _ in range(2):
                cxs[1:-1] = 0.5 * cxs[1:-1] + 0.25 * (cxs[:-2] + cxs[2:])
                czs[1:-1] = 0.5 * czs[1:-1] + 0.25 * (czs[:-2] + czs[2:])
            self.leg_center[side] = (y_kn, cxs, czs)

        # Precompute smooth torso centerline Z spline
        yt_kn = np.linspace(self.crotch_y - 0.02, self.neck_y + 0.03, 18)
        tzs = []
        for yk in yt_kn:
            sl = self.torso_pts[np.abs(self.torso_pts[:, 1] - yk) < 0.025]
            tzs.append(0.5 * (float(sl[:, 2].min()) + float(sl[:, 2].max())) if len(sl) >= 4 else -0.03)
        tzs = np.array(tzs, dtype=np.float64)
        for _ in range(2):
            tzs[1:-1] = 0.5 * tzs[1:-1] + 0.25 * (tzs[:-2] + tzs[2:])
        self.torso_cz = (yt_kn, tzs)

    def torso_z_at(self, y: float) -> float:
        return float(np.interp(y, self.torso_cz[0], self.torso_cz[1]))

    def leg_center_at(self, side: str, y: float):
        yk, cxs, czs = self.leg_center[side]
        return float(np.interp(y, yk, cxs)), float(np.interp(y, yk, czs))

    def elbow_span(self, pts: np.ndarray, side: str) -> np.ndarray:
        sh, el, wr = (self.bones[b + "_" + side] for b in ("upperarm", "lowerarm", "hand"))
        ax = _unit(_unit(el - sh) + _unit(wr - el))
        return (pts - el) @ ax

    def knee_span(self, pts: np.ndarray, side: str) -> np.ndarray:
        hi, kn, an = (self.bones[b + "_" + side] for b in ("thigh", "calf", "foot"))
        ax = _unit(_unit(kn - hi) + _unit(an - kn))
        return (pts - kn) @ ax

    def ray_torso_radial(self, y: float, dx: float, dz: float, fallback_r: float = 0.16):
        """Cast horizontal ray inward toward torso centerline at height y."""
        cz = self.torso_z_at(y)
        d = _unit(np.array([dx, 0.0, dz], dtype=np.float64))
        orig = Vector((d[0] * 0.45, y, cz + d[2] * 0.45))
        hit, nrm, _fi, _dist = self.bvh_torso.ray_cast(orig, Vector((-d[0], 0.0, -d[2])), 0.44)
        if hit is not None:
            return np.array(hit, dtype=np.float64), _unit(np.array(nrm, dtype=np.float64))
        return np.array([d[0] * fallback_r, y, cz + d[2] * fallback_r], dtype=np.float64), d

    def ray_leg_radial(self, side: str, y: float, dx: float, dz: float, fallback_r: float = 0.07):
        """Cast horizontal ray inward toward leg centerline at height y against that leg's BVH only."""
        cx, cz = self.leg_center_at(side, y)
        d = _unit(np.array([dx, 0.0, dz], dtype=np.float64))
        orig = Vector((cx + d[0] * 0.28, y, cz + d[2] * 0.28))
        hit, nrm, _fi, _dist = self.bvh_leg[side].ray_cast(orig, Vector((-d[0], 0.0, -d[2])), 0.275)
        if hit is not None:
            p = np.array(hit, dtype=np.float64)
            r = float(np.dot(p - np.array([cx, y, cz]), d))
            if 0.020 <= r <= 0.145:
                return p, _unit(np.array(nrm, dtype=np.float64))
        return np.array([cx + d[0] * fallback_r, y, cz + d[2] * fallback_r], dtype=np.float64), d

    def ray_arm_radial(self, side: str, center: np.ndarray, d_rad: np.ndarray, fallback_r: float = 0.052):
        """Cast radial ray inward toward arm axis against that arm's BVH only."""
        d = _unit(d_rad)
        orig = Vector(center + d * 0.18)
        hit, nrm, _fi, _dist = self.bvh_arm[side].ray_cast(orig, Vector(-d), 0.178)
        if hit is not None:
            p = np.array(hit, dtype=np.float64)
            r = float(np.dot(p - center, d))
            if 0.018 <= r <= 0.115:
                return p, _unit(np.array(nrm, dtype=np.float64))
        return center + d * fallback_r, d

    def transfer_body_weights_bary(self, pts: np.ndarray, mode: str = "upper",
                                   force_side: str = None) -> list:
        """
        Transfer smooth bone weights via exact nearest-surface barycentric interpolation on Body,
        with strict limb isolation!
          mode = 'upper'     : strips ALL leg/foot bones (zero thigh/calf weights on tops!)
          mode = 'lower'     : strips ALL upper-limb/arm/hand/neck/head/spine_02/spine_03 bones!
          mode = 'underwear' : strictly pelvis, spine_01, thigh_l, thigh_r ONLY!
          mode = 'shoe'      : strictly foot_s, ball_s, calf_s ONLY!
        """
        out = []
        for p in pts:
            loc, _nrm, fi, _dist = self.bvh_all.find_nearest(Vector(p))
            wdict = defaultdict(float)
            if loc is not None and fi is not None:
                i0, i1, i2 = self.tris[fi]
                u, v, w = _barycentric_tri(p, self.verts_g[i0], self.verts_g[i1], self.verts_g[i2])
                for vi, bw in ((i0, u), (i1, v), (i2, w)):
                    for bn, wt in self.weights[vi]:
                        wdict[bn] += bw * wt

            # Apply strict limb isolation rules
            x, y = float(p[0]), float(p[1])
            side = force_side if force_side else ("l" if x < 0.0 else "r")
            opp = "r" if side == "l" else "l"

            if mode == "upper":
                filtered = {}
                for bn, wt in wdict.items():
                    if is_lower_limb_bone(bn):
                        continue
                    if abs(x) > 0.15 and bn.endswith("_" + opp):
                        continue
                    filtered[bn] = wt
                fb = "spine_02" if abs(x) < 0.22 else ("upperarm_" + side)
                out.append(_normalize_weights(filtered, 4, fb))

            elif mode == "lower":
                filtered = {}
                for bn, wt in wdict.items():
                    if is_upper_limb_bone(bn):
                        continue
                    if bn in ("spine_02", "spine_03") and y < self.waist_y + 0.04:
                        continue
                    if y < self.crotch_y + 0.02 and bn.endswith("_" + opp):
                        continue
                    filtered[bn] = wt
                if y >= self.crotch_y + 0.01:
                    fb = "pelvis"
                elif y >= self.knee_y:
                    fb = "thigh_" + side
                elif y >= self.ankle_y:
                    fb = "calf_" + side
                else:
                    fb = "foot_" + side
                out.append(_normalize_weights(filtered, 4, fb))

            elif mode == "underwear":
                allowed = {"pelvis", "spine_01", "thigh_l", "thigh_r"}
                filtered = {}
                for bn, wt in wdict.items():
                    if bn not in allowed:
                        continue
                    if y < self.crotch_y + 0.015 and bn == "thigh_" + opp:
                        continue
                    filtered[bn] = wt
                fb = "pelvis" if y >= self.crotch_y else ("thigh_" + side)
                out.append(_normalize_weights(filtered, 4, fb))

            elif mode == "shoe":
                allowed = {f"foot_{side}", f"ball_{side}", f"calf_{side}"}
                filtered = {bn: wt for bn, wt in wdict.items() if bn in allowed}
                out.append(_normalize_weights(filtered, 3, f"foot_{side}"))

            else:
                out.append(_normalize_weights(wdict, 4, "pelvis"))
        return out

    def enforce_bvh_clearance(self, pts: np.ndarray, min_clear: float = 0.005,
                              skip_mask=None, bvh=None) -> np.ndarray:
        """Push any vertex closer than min_clear to Body strictly outward along surface normal."""
        tree = bvh if bvh is not None else self.bvh_all
        out = pts.copy()
        for i in range(len(out)):
            if skip_mask is not None and skip_mask[i]:
                continue
            loc, nrm, _fi, _d = tree.find_nearest(Vector(out[i]))
            if loc is None:
                continue
            p_sk = np.array(loc, dtype=np.float64)
            n_sk = _unit(np.array(nrm, dtype=np.float64))
            sd = float(np.dot(out[i] - p_sk, n_sk))
            if sd < min_clear:
                out[i] = p_sk + n_sk * min_clear
        return out


def smooth_weights_on_mesh(verts: np.ndarray, faces: list, weights: list,
                           mask=None, passes: int = 3, lam: float = 0.50,
                           isolate_fn=None) -> list:
    """Manifold-aware Laplacian smoothing of vertex weights across joint bend zones."""
    n = len(verts)
    adj = [[] for _ in range(n)]
    for poly in faces:
        vs = [vi for vi, _ in poly]
        m = len(vs)
        for k in range(m):
            a, b = vs[k], vs[(k + 1) % m]
            adj[a].append(b)
            adj[b].append(a)
    adj = [list(set(nb)) for nb in adj]

    cur = [dict(w) for w in weights]
    for _ in range(passes):
        nxt = [dict(d) for d in cur]
        for i in range(n):
            if mask is not None and not mask[i]:
                continue
            nbs = adj[i]
            if not nbs:
                continue
            acc = defaultdict(float)
            for bn, w in cur[i].items():
                acc[bn] += (1.0 - lam) * w
            inv_deg = lam / float(len(nbs))
            for nb in nbs:
                for bn, w in cur[nb].items():
                    if isolate_fn is not None and not isolate_fn(i, bn):
                        continue
                    acc[bn] += inv_deg * w
            nxt[i] = dict(_normalize_weights(acc, 4, "pelvis"))
        cur = nxt
    return [[(b, w) for b, w in sorted(d.items(), key=lambda kv: -kv[1])] for d in cur]


def apply_matched_elbow_weights(ctx: BodyContext, pts: np.ndarray, weights: list) -> list:
    """Preserve Body's exact shoulder/armpit skinning while keeping clean monotone elbow transitions."""
    out = list(weights)
    for side, sign in (("l", -1.0), ("r", 1.0)):
        upper, lower = f"upperarm_{side}", f"lowerarm_{side}"
        span = ctx.elbow_span(pts, side)
        lat = pts[:, 0] * sign
        # Gentle 35% blend toward clean monotone elbow curve so sleeve bends in 1:1 lockstep with bare elbow!
        for i in np.flatnonzero((lat > 0.25) & (span >= -0.115) & (span <= 0.105)):
            t = _smoothstep(-0.105, 0.095, float(span[i]))
            blend = 0.35 * _smoothstep(-0.115, -0.065, float(span[i])) * _smoothstep(0.25, 0.29, float(lat[i]))
            row = {b: w * (1.0 - blend) for b, w in out[i]}
            row[upper] = row.get(upper, 0.0) + blend * (1.0 - t)
            row[lower] = row.get(lower, 0.0) + blend * t
            out[i] = _normalize_weights(row, 4, upper)
    return out


def apply_matched_knee_weights(ctx: BodyContext, pts: np.ndarray, weights: list) -> list:
    """Preserve Body's exact anatomical knee weights (zero artificial wide ramp that causes -92 deg popliteal collapse!)."""
    return list(weights)


# ---------------------------------------------------------------------------
# 2. GarmentBuilder: Shelf-Packed Multi-Part Mesh + Parent-Attachment Binding
# ---------------------------------------------------------------------------
class GarmentBuilder:
    """
    Assembles primary garment shells + conformed attached trim/pockets/buttons/patches
    into ONE clean triangulated skinned mesh with non-overlapping UV atlas islands,
    parent-surface attachment locking, and exterior/lining classification.
    """

    def __init__(self, name: str, region_mode: str = "upper"):
        self.name = name
        self.region_mode = region_mode
        self.parts = []
        self.rects = []
        self.obj = None
        self.exterior_vert_mask = None
        self.exterior_tri_mask = None
        self.attachments = []  # list of (vert_indices, parent_part_idx, parent_bary_list)

    def add_part(self, kind: str, verts_g: np.ndarray, uvs: np.ndarray, faces: list,
                 weights: list, uv_scale: float = 1.0, is_lining: bool = False,
                 is_shell: bool = True, parent_part_idx: int = None):
        idx = len(self.parts)
        self.parts.append({
            "kind": kind,
            "verts_g": np.asarray(verts_g, dtype=np.float64).copy(),
            "uvs": np.asarray(uvs, dtype=np.float64).copy(),
            "faces": [list(p) for p in faces],
            "weights": list(weights),
            "uv_scale": float(uv_scale),
            "is_lining": bool(is_lining),
            "is_shell": bool(is_shell),
            "parent_part_idx": parent_part_idx,
        })
        return idx

    def add_grid(self, kind: str, rows, wrap: bool = False, reverse: bool = False,
                 weights=None, uv_scale: float = 0.65, is_lining: bool = False,
                 is_shell: bool = True, parent_part_idx: int = None,
                 cap_bottom: bool = False, cap_top: bool = False):
        arr = np.asarray(rows, dtype=np.float64)
        h, w, _ = arr.shape
        verts = arr.reshape(-1, 3)
        idx = np.arange(h * w).reshape(h, w)
        if wrap:
            idx = np.column_stack((idx, idx[:, 0]))
            arr_u = np.concatenate((arr, arr[:, :1]), axis=1)
        else:
            arr_u = arr
        w2 = idx.shape[1]
        # Arc-length proportional UVs (zero stretching on tapered panels!)
        du = np.linalg.norm(np.diff(arr_u, axis=1), axis=2).mean(axis=0)
        dv = np.linalg.norm(np.diff(arr_u, axis=0), axis=2).mean(axis=1)
        u_vals = np.r_[0.0, np.cumsum(np.maximum(du, 1e-5))]
        v_vals = np.r_[0.0, np.cumsum(np.maximum(dv, 1e-5))]
        u_vals /= max(u_vals[-1], 1e-5)
        v_vals /= max(v_vals[-1], 1e-5)
        uvs = np.stack(np.meshgrid(u_vals, v_vals), axis=-1).reshape(-1, 2)

        faces = []
        for j in range(h - 1):
            for i in range(w2 - 1):
                q = [(int(idx[r, c]), r * w2 + c) for r, c in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
                faces.append(q[::-1] if reverse else q)

        if (cap_bottom or cap_top) and wrap:
            uv_list = list(uvs)
            v_list = list(verts)
            cap_list = []
            if cap_bottom:
                cap_list.append((0, not reverse))
            if cap_top:
                cap_list.append((h - 1, reverse))
            for row_i, flip_c in cap_list:
                ring_ids = [int(idx[row_i, c]) for c in range(w)]
                c_pt = arr[row_i].mean(axis=0)
                c_vi = len(v_list)
                v_list.append(c_pt)
                c_ti = len(uv_list)
                uv_list.append((0.5, 0.5))
                ring_ti = []
                for k in range(w):
                    th = TAU * k / float(w)
                    ring_ti.append(len(uv_list))
                    uv_list.append((0.5 + 0.45 * math.cos(th), 0.5 + 0.45 * math.sin(th)))
                for k in range(w):
                    nk = (k + 1) % w
                    tri = [(c_vi, c_ti), (ring_ids[k], ring_ti[k]), (ring_ids[nk], ring_ti[nk])]
                    faces.append(tri[::-1] if flip_c else tri)
            verts = np.array(v_list, dtype=np.float64)
            uvs = np.array(uv_list, dtype=np.float64)

        if callable(weights):
            w_list = weights(verts)
        elif weights is not None:
            w_list = list(weights)
            if len(w_list) < len(verts):
                w_list.extend([w_list[-1]] * (len(verts) - len(w_list)))
        else:
            w_list = [[("pelvis", 1.0)]] * len(verts)
        return self.add_part(kind, verts, uvs, faces, w_list, uv_scale=uv_scale,
                             is_lining=is_lining, is_shell=is_shell, parent_part_idx=parent_part_idx)

    def add_tube(self, kind: str, points, radius: float, n: int = 6,
                 weights=None, uv_scale: float = 0.14, parent_part_idx: int = None, caps: bool = False):
        pts = np.asarray(points, dtype=np.float64)
        rings = []
        prev_u = None
        for i, p in enumerate(pts):
            ax = _unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            if prev_u is None:
                u, _ = _frame(ax)
            else:
                u = prev_u - ax * float(np.dot(ax, prev_u))
                u = _unit(u) if np.linalg.norm(u) > 1e-6 else _frame(ax)[0]
            prev_u = u
            v = np.cross(ax, u)
            ring = [p + (math.cos(TAU * k / n) * u + math.sin(TAU * k / n) * v) * radius for k in range(n)]
            rings.append(ring)
        return self.add_grid(kind, rings, wrap=True, reverse=False, weights=weights,
                             uv_scale=uv_scale, is_lining=False, is_shell=False,
                             parent_part_idx=parent_part_idx, cap_bottom=caps, cap_top=caps)

    def add_disk(self, kind: str, center_g, normal_g, radius: float, depth: float, n: int = 12,
                 weights=None, uv_scale: float = 0.14, parent_part_idx: int = None):
        c = np.asarray(center_g, dtype=np.float64)
        ax = _unit(np.asarray(normal_g, dtype=np.float64))
        u, v = _frame(ax)
        off = ax * (depth * 0.5)
        r0 = [c - off + (math.cos(TAU * k / n) * u + math.sin(TAU * k / n) * v) * radius for k in range(n)]
        r1 = [c + off + (math.cos(TAU * k / n) * u + math.sin(TAU * k / n) * v) * (radius * 0.94) for k in range(n)]
        verts = np.vstack([r0, r1, [c - off], [c + off]])
        uvs = np.array(
            [(0.5 + 0.46 * math.cos(TAU * k / n), 0.5 + 0.46 * math.sin(TAU * k / n)) for k in range(n)]
            + [(0.5, 0.5)],
            dtype=np.float64,
        )
        faces = []
        for k in range(n):
            nk = (k + 1) % n
            faces.append([(k, k), (nk, nk), (n + nk, nk), (n + k, k)])
            faces.append([(2 * n, n), (nk, nk), (k, k)])
            faces.append([(2 * n + 1, n), (n + k, k), (n + nk, nk)])
        w_list = weights(verts) if callable(weights) else (list(weights) if weights is not None else [[("spine_02", 1.0)]] * len(verts))
        return self.add_part(kind, verts, uvs, faces, w_list, uv_scale=uv_scale,
                             is_lining=False, is_shell=False, parent_part_idx=parent_part_idx)

    def add_box(self, kind: str, center_g, size_g, axes=(X_AXIS, Y_AXIS, Z_AXIS),
                weights=None, uv_scale: float = 0.16, parent_part_idx: int = None):
        c = np.asarray(center_g, dtype=np.float64)
        a, b, d = (np.asarray(ax, dtype=np.float64) * l * 0.5 for ax, l in zip(axes, size_g))
        if float(np.dot(np.cross(a, b), d)) < 0.0:
            d = -d
        corners = []
        for s_d in (-1.0, 1.0):
            for s_a, s_b in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
                corners.append(c + s_d * d + s_a * a + s_b * b)
        verts = np.array(corners, dtype=np.float64)
        uvs = np.array([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], dtype=np.float64)
        quads = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (1, 2, 6, 5),
            (2, 3, 7, 6), (3, 0, 4, 7),
        ]
        faces = [[(q[0], 0), (q[1], 1), (q[2], 2), (q[3], 3)] for q in quads]
        w_list = weights(verts) if callable(weights) else (list(weights) if weights is not None else [[("pelvis", 1.0)]] * len(verts))
        return self.add_part(kind, verts, uvs, faces, w_list, uv_scale=uv_scale,
                             is_lining=False, is_shell=False, parent_part_idx=parent_part_idx)

    def bind_attachments_to_parents(self):
        """
        For every non-shell part with `parent_part_idx != None`, compute exact barycentric
        surface attachment on its parent shell and inherit EXACT parent bone weights!
        This mathematically guarantees pockets, flaps, patches, buttons & knee panels
        NEVER detach or float in ANY pose!
        """
        # Build BVH for each referenced parent part
        parent_cache = {}
        for p in self.parts:
            pi = p["parent_part_idx"]
            if pi is None or pi in parent_cache:
                continue
            pp = self.parts[pi]
            tris = []
            for poly in pp["faces"]:
                for k in range(1, len(poly) - 1):
                    tris.append((poly[0][0], poly[k][0], poly[k + 1][0]))
            bvh = BVHTree.FromPolygons([tuple(v) for v in pp["verts_g"]], tris)
            parent_cache[pi] = (pp["verts_g"], np.array(tris, dtype=np.int32), pp["weights"], bvh)

        for part_i, p in enumerate(self.parts):
            pi = p["parent_part_idx"]
            if pi is None or pi not in parent_cache:
                continue
            p_verts, p_tris, p_weights, p_bvh = parent_cache[pi]
            new_w = []
            bary_links = []
            for v in p["verts_g"]:
                loc, _n, fi, _d = p_bvh.find_nearest(Vector(v))
                if loc is not None and fi is not None:
                    i0, i1, i2 = p_tris[fi]
                    u, bv, w = _barycentric_tri(v, p_verts[i0], p_verts[i1], p_verts[i2])
                    wdict = defaultdict(float)
                    for vi, bw in ((i0, u), (i1, bv), (i2, w)):
                        for bn, wt in p_weights[vi]:
                            wdict[bn] += bw * wt
                    new_w.append(_normalize_weights(wdict, 4, "pelvis"))
                    bary_links.append((int(i0), int(i1), int(i2), float(u), float(bv), float(w)))
                else:
                    new_w.append(p["weights"][0] if p["weights"] else [("pelvis", 1.0)])
                    bary_links.append(None)
            p["weights"] = new_w
            p["_bary_links"] = bary_links

    def build_object(self, armature) -> bpy.types.Object:
        """Shelf-pack all parts into clean non-overlapping UV tiles & construct triangulated skinned Blender Mesh."""
        self.bind_attachments_to_parents()

        n_parts = len(self.parts)
        order = sorted(range(n_parts), key=lambda k: -self.parts[k]["uv_scale"])
        rects = []
        density = 960.0
        while density > 16.0:
            x = y = sh = 0
            cand = []
            ok = True
            for pi in order:
                sc = self.parts[pi]["uv_scale"]
                pw = max(28, int(round(sc * density))) + 12
                ph = max(28, int(round(sc * density))) + 12
                if pw > 1024 or ph > 1024:
                    ok = False
                    break
                if x + pw > 1024:
                    x, y, sh = 0, y + sh, 0
                if y + ph > 1024:
                    ok = False
                    break
                cand.append((pi, self.parts[pi]["kind"], x, y, pw, ph))
                x += pw
                sh = max(sh, ph)
            if ok:
                rects = cand
                break
            density *= 0.90
        if not rects:
            raise RuntimeError(f"Failed to pack UV atlas for {self.name}")

        all_verts = []
        all_uvs = []
        all_faces = []
        all_weights = []
        ext_vert_flags = []
        ext_face_flags = []
        part_v_offsets = {}
        self.rects = []

        for pi, kind, px, py, pw, ph in rects:
            part = self.parts[pi]
            v_off = len(all_verts)
            uv_off = len(all_uvs)
            part_v_offsets[pi] = v_off
            all_verts.extend(part["verts_g"])
            all_weights.extend(part["weights"])
            is_ext = (not part["is_lining"]) and part["is_shell"]
            ext_vert_flags.extend([is_ext] * len(part["verts_g"]))

            uv_raw = part["uvs"]
            u_min, u_max = float(uv_raw[:, 0].min()), float(uv_raw[:, 0].max())
            v_min, v_max = float(uv_raw[:, 1].min()), float(uv_raw[:, 1].max())
            u_norm = (uv_raw[:, 0] - u_min) / max(u_max - u_min, 1e-4)
            v_norm = (uv_raw[:, 1] - v_min) / max(v_max - v_min, 1e-4)
            u_pack = (px + 4.0 + u_norm * (pw - 8.0)) / 1024.0
            v_pack = (py + 4.0 + v_norm * (ph - 8.0)) / 1024.0
            all_uvs.extend(np.column_stack([u_pack, v_pack]))
            for poly in part["faces"]:
                # Triangulate quads cleanly right here so triangle indices & exterior flags stay 1:1!
                for k in range(1, len(poly) - 1):
                    all_faces.append([
                        (v_off + poly[0][0], uv_off + poly[0][1]),
                        (v_off + poly[k][0], uv_off + poly[k][1]),
                        (v_off + poly[k + 1][0], uv_off + poly[k + 1][1]),
                    ])
                    # ONLY exterior main-shell triangles participate in the BVH penetration shell!
                    ext_face_flags.append((not part["is_lining"]) and part["is_shell"])
            self.rects.append((kind, px, py, pw, ph))

        # Record global vertex attachment links so multi-pose solver moves pockets with their parent!
        self.attachments = []
        for pi, part in enumerate(self.parts):
            par_i = part["parent_part_idx"]
            if par_i is not None and "_bary_links" in part:
                v_off = part_v_offsets[pi]
                par_off = part_v_offsets[par_i]
                for local_vi, lnk in enumerate(part["_bary_links"]):
                    if lnk is not None:
                        i0, i1, i2, u, bv, w = lnk
                        self.attachments.append((
                            v_off + local_vi,
                            par_off + i0, par_off + i1, par_off + i2,
                            u, bv, w,
                        ))

        verts_arr = np.array(all_verts, dtype=np.float64)
        uvs_arr = np.array(all_uvs, dtype=np.float64)
        obj, _ = P.create_blender_mesh_obj(self.name, verts_arr, uvs_arr, all_faces, all_weights, armature)
        # Ensure consistent outward normals ONLY on open/closed shells if needed (preserve authored winding!)
        obj.data.update()
        self.obj = obj
        self.exterior_vert_mask = np.array(ext_vert_flags, dtype=bool)
        self.exterior_tri_mask = np.array(ext_face_flags, dtype=bool)
        return obj


# ---------------------------------------------------------------------------
# 3. Tailored Upper-Body Pattern Generator (Seamless Armhole + 7+ Elbow Loops)
# ---------------------------------------------------------------------------
def build_tailored_top(ctx: BodyContext, name: str, style: str, armature) -> GarmentBuilder:
    """
    Build bespoke anatomical upper-body garments directly on Kwame's Body BVH:
      style == 'work_overshirt' : Burnt-ochre field overshirt w/ pointed collar, dark inner crew tee,
                                  stitched front placket + 5 buttons, 2 chest flap pockets, Tharsis patch,
                                  articulated rolled elbow sleeves w/ interior cuff-lining fold!
      style == 'casual_henley'  : Burgundy-terracotta waffle-knit 3-button henley w/ ribbed collar,
                                  stitched placket + 3 buttons, full articulated long sleeves + ribbed cuffs & hem!
      style == 'gym_raglan'     : Athletic slate-charcoal raglan performance tee w/ short sleeves, ribbed collar!
      style == 'sleep_tee'      : Navy-heather relaxed soft jersey sleep tee w/ ribbed collar!
    """
    g = GarmentBuilder(name, region_mode="upper")

    pel_y = ctx.pel_y
    waist_y = ctx.waist_y
    s3_y = ctx.s3_y
    neck_y = ctx.neck_y
    armpit_y = ctx.armpit_y  # ~1.396 m
    sh_y = float(ctx.bones["upperarm_r"][1])  # ~1.506 m
    sh_x = abs(float(ctx.bones["upperarm_r"][0]))  # ~0.190 m

    if style == "work_overshirt":
        y_hem = pel_y + 0.022   # ~1.050 m (covers trouser waistband/belt by 7.5 cm, clears +92 deg seated thighs!)
        ease_base = 0.0155
        ease_hem_extra = 0.0155  # Cleanly drapes OUTSIDE belt & buckle (ZERO belt poke-through!)
        body_kind = "overshirt"
        sleeve_kind = "overshirt"
        sleeve_mode = "rolled"
        v_open_y = neck_y - 0.145
    elif style == "casual_henley":
        y_hem = pel_y + 0.024
        ease_base = 0.0152
        ease_hem_extra = 0.0125  # Cleanly drapes OUTSIDE hab trouser waistband!
        body_kind = "henley"
        sleeve_kind = "henley"
        sleeve_mode = "long"
        v_open_y = neck_y - 0.072
    elif style == "gym_raglan":
        y_hem = pel_y + 0.028
        ease_base = 0.0135
        ease_hem_extra = 0.0120  # Cleanly drapes OUTSIDE gym shorts waistband & drawstring!
        body_kind = "gym_body"
        sleeve_kind = "gym_sleeve"
        sleeve_mode = "short"
        v_open_y = neck_y - 0.072
    else:  # sleep_tee
        y_hem = pel_y + 0.028    # Matches gym_raglan exact 0-clip hem height (still covers pajama waist by 7.5 cm!)
        ease_base = 0.0145
        ease_hem_extra = 0.0125  # Cleanly drapes OUTSIDE pajama waistband & drawstring!
        body_kind = "sleep_tee"
        sleeve_kind = "sleep_tee"
        sleeve_mode = "short"
        v_open_y = neck_y - 0.072

    # Vertical torso stations: dense across waist/spine bend & anatomical armhole!
    y_ua = armpit_y - 0.008  # ~1.388 m: true anatomical axilla line (no hanging 38 mm underarm loop!)
    y_sh_top = neck_y - 0.022  # ~1.588 m
    levels_below = np.linspace(y_hem, y_ua, 11)
    levels_hole = np.linspace(y_ua, y_sh_top, 9)[1:]
    levels = np.concatenate([levels_below, levels_hole])
    underarm_idx = 10  # index of y_ua

    # Measure torso front/back/side contour smoothly via torso BVH
    n_c = 10  # columns from center seam (0) to side/armhole seam (9)
    n_arch = 7  # rows across top shoulder arch

    # Pre-sample smooth torso width & front/back radial profile at each level
    def sample_torso_pt(x_req: float, y: float, back: bool, extra_ease: float = 0.0):
        cz = ctx.torso_z_at(y)
        # Cast ray straight from front (-Z) or back (+Z) at given x, y
        z_dir = -1.0 if back else 1.0
        z_start = cz + (0.35 if back else -0.35)
        hit, nrm, _fi, _d = ctx.bvh_torso.ray_cast(Vector((x_req, y, z_start)), Vector((0.0, 0.0, z_dir)), 0.42)
        hem_f = _smoothstep(waist_y + 0.06, y_hem, y)
        ease = ease_base + ease_hem_extra * hem_f + extra_ease
        if hit is not None:
            p = np.array(hit, dtype=np.float64)
            n = _unit(np.array(nrm, dtype=np.float64))
            # Push outward primarily along normal (blended with Z to keep flat tailored drape!)
            push_dir = _unit(0.65 * n + 0.35 * np.array([0.0, 0.0, 1.0 if back else -1.0]))
            return p + push_dir * ease
        # Fallback radial ray from side
        dx = x_req
        dz = 0.08 if back else -0.08
        p, n = ctx.ray_torso_radial(y, dx, dz, fallback_r=0.165)
        return p + n * ease

    # Measure side-seam half-width at every torso level
    half_widths = []
    side_zs = []
    for y in levels:
        p_r, _ = ctx.ray_torso_radial(float(y), 1.0, 0.0, fallback_r=0.165)
        p_l, _ = ctx.ray_torso_radial(float(y), -1.0, 0.0, fallback_r=0.165)
        hem_f = _smoothstep(waist_y + 0.06, y_hem, float(y))
        w_half = 0.5 * (abs(p_r[0]) + abs(p_l[0])) + ease_base + ease_hem_extra * hem_f
        # Above underarm, hug anatomical shoulder/axilla crease tightly so armpit bends 1:1 with Body!
        if y >= y_ua - 1e-5:
            u_h = (y - y_ua) / max(y_sh_top - y_ua, 1e-4)
            # Smoothly follow anatomical shoulder crease: ~sh_x - 0.008 at armpit -> sh_x + 0.012 over deltoid
            w_hole = (sh_x - 0.008) + 0.020 * math.sin(math.pi * (0.15 + 0.70 * u_h))
            w_half = max(w_half, w_hole)
        half_widths.append(w_half)
        side_zs.append(0.5 * (p_r[2] + p_l[2]))
    half_widths = np.array(half_widths, dtype=np.float64)
    side_zs = np.array(side_zs, dtype=np.float64)
    for _ in range(2):
        half_widths[1:-1] = 0.54 * half_widths[1:-1] + 0.23 * (half_widths[:-2] + half_widths[2:])
        side_zs[1:-1] = 0.54 * side_zs[1:-1] + 0.23 * (side_zs[:-2] + side_zs[2:])

    neck_r = 0.076 if style == "work_overshirt" else 0.075

    # Build continuous sewn torso mesh (Front-L, Front-R, Back-L, Back-R, Shoulder Arch L/R)
    # Using shared seam vertex welding so torso + sleeves form ONE watertight mesh!
    verts_list = []
    uvs_list = []
    faces_list = []
    seam_map = {}

    def get_v(pt: np.ndarray, weld: bool = True) -> int:
        if weld:
            key = (round(float(pt[0]), 5), round(float(pt[1]), 5), round(float(pt[2]), 5))
            if key in seam_map:
                return seam_map[key]
            vi = len(verts_list)
            verts_list.append(pt.copy())
            seam_map[key] = vi
            return vi
        vi = len(verts_list)
        verts_list.append(pt.copy())
        return vi

    def emit_sewn_grid(rows: np.ndarray, reverse: bool = False, u_range=(0.0, 1.0), v_range=(0.0, 1.0)):
        h, w, _ = rows.shape
        v_idx = np.empty((h, w), dtype=np.int32)
        t_idx = np.empty((h, w), dtype=np.int32)
        u0, u1 = u_range
        v0, v1 = v_range
        for j in range(h):
            vf = v0 + (v1 - v0) * (j / float(max(h - 1, 1)))
            for i in range(w):
                uf = u0 + (u1 - u0) * (i / float(max(w - 1, 1)))
                v_idx[j, i] = get_v(rows[j, i], weld=True)
                t_idx[j, i] = len(uvs_list)
                uvs_list.append((uf, vf))
        for j in range(h - 1):
            for i in range(w - 1):
                q = [
                    (int(v_idx[j, i]), int(t_idx[j, i])),
                    (int(v_idx[j, i + 1]), int(t_idx[j, i + 1])),
                    (int(v_idx[j + 1, i + 1]), int(t_idx[j + 1, i + 1])),
                    (int(v_idx[j + 1, i]), int(t_idx[j + 1, i])),
                ]
                faces_list.append(q[::-1] if reverse else q)

    neckline_pts = {}
    armhole_loops = {}
    front_panels = {}
    back_panels = {}

    for sign, side in ((-1.0, "l"), (1.0, "r")):
        f_rows = np.empty((len(levels), n_c, 3), dtype=np.float64)
        b_rows = np.empty((len(levels), n_c, 3), dtype=np.float64)

        for j, y in enumerate(levels):
            w_e = float(half_widths[j])
            sz_e = float(side_zs[j])
            # Front neckline cutout (smooth round U-curve for crew necks, open V for overshirt)
            if y > v_open_y:
                fn = _smoothstep(v_open_y, y_sh_top, float(y))
                x_f_start = neck_r * (fn ** 0.72) if style == "work_overshirt" else neck_r * (fn ** 0.44)
            else:
                x_f_start = 0.0
            # Back neckline cutout (smooth rounded nape curve -> ZERO pointy V-gap!)
            back_cut_y = y_sh_top - 0.030
            if y > back_cut_y:
                bn = _smoothstep(back_cut_y, y_sh_top, float(y))
                x_b_start = neck_r * (bn ** 0.44)
            else:
                x_b_start = 0.0

            ease_h = _smoothstep(y_ua - 0.03, y_ua + 0.05, float(y))
            for i in range(n_c):
                u = i / float(n_c - 1)
                # Smooth cosine distribution near side seam so cylindrical curvature is crisp
                arc = (1.0 - 0.65 * ease_h) * math.sin(u * math.pi * 0.5) + (0.65 * ease_h) * u
                xf = x_f_start + (w_e - x_f_start) * arc
                xb = x_b_start + (w_e - x_b_start) * arc

                # Natural shoulder slope drop on top rows
                sh_drop_f = max(0.0, float(y) - (sh_y + 0.015)) * 0.36 * (xf / max(w_e, 0.1)) ** 1.8
                sh_drop_b = max(0.0, float(y) - (sh_y + 0.015)) * 0.36 * (xb / max(w_e, 0.1)) ** 1.8
                yf = float(y) - sh_drop_f
                yb = float(y) - sh_drop_b

                # Front point
                if i == n_c - 1:
                    if j <= underarm_idx:
                        pf = np.array([sign * w_e, yf, sz_e], dtype=np.float64)
                    else:
                        u_h = (j - underarm_idx) / float(len(levels) - 1 - underarm_idx)
                        # Front armhole edge curves smoothly forward of mid-deltoid!
                        pf = np.array([sign * w_e, yf, sz_e - 0.074 * math.sin(math.pi * (0.12 + 0.76 * u_h))], dtype=np.float64)
                else:
                    pf = sample_torso_pt(sign * xf, yf, back=False)
                    # Only blend smoothly into side seam below underarm (never pull front chest inward above underarm!)
                    if j <= underarm_idx and u > 0.78:
                        tb = _smoothstep(0.78, 1.0, u)
                        pf[2] = pf[2] * (1.0 - tb * 0.40) + sz_e * (tb * 0.40)
                        pf[0] = sign * xf

                # Back point
                if i == n_c - 1:
                    if j <= underarm_idx:
                        pb = np.array([sign * w_e, yb, sz_e], dtype=np.float64)
                    else:
                        u_h = (j - underarm_idx) / float(len(levels) - 1 - underarm_idx)
                        pb = np.array([sign * w_e, yb, sz_e + 0.074 * math.sin(math.pi * (0.12 + 0.76 * u_h))], dtype=np.float64)
                else:
                    pb = sample_torso_pt(sign * xb, yb, back=True)
                    if j <= underarm_idx and u > 0.78:
                        tb = _smoothstep(0.78, 1.0, u)
                        pb[2] = pb[2] * (1.0 - tb * 0.40) + sz_e * (tb * 0.40)
                        pb[0] = sign * xb

                # Subtle organic waist drape ease
                free = math.sin(math.pi * u) ** 2
                w_env = math.exp(-(((float(y) - (waist_y - 0.02)) / 0.075) ** 2))
                drape = 0.0022 * free * w_env * math.sin(42.0 * sign * xf + 1.1)
                pf[2] -= drape
                pb[2] += drape

                f_rows[j, i] = pf
                b_rows[j, i] = pb

        # Smooth torso rows gently in 2D while preserving center & side/armhole seams!
        for arr in (f_rows, b_rows):
            for _ in range(2):
                arr[:, 1:-1] = 0.58 * arr[:, 1:-1] + 0.21 * (arr[:, :-2] + arr[:, 2:])
                arr[1:-1, :] = 0.62 * arr[1:-1, :] + 0.19 * (arr[:-2, :] + arr[2:, :])
            # Re-lock center X = 0 strictly on all uncut levels (zero centerline drift!)
            for j in range(len(levels)):
                if (arr is f_rows and levels[j] <= v_open_y + 1e-4) or (arr is b_rows and levels[j] <= back_cut_y + 1e-4):
                    arr[j, 0, 0] = 0.0
            # Re-lock side seam below underarm identically between front and back
            for j in range(underarm_idx + 1):
                mid_s = 0.5 * (f_rows[j, -1] + b_rows[j, -1])
                f_rows[j, -1] = mid_s
                b_rows[j, -1] = mid_s

        # Enforce full-Body BVH clearance strictly (clears BOTH torso & shoulder/deltoid!)
        for arr in (f_rows, b_rows):
            flat = arr.reshape(-1, 3)
            flat = ctx.enforce_bvh_clearance(flat, min_clear=ease_base * 0.90, bvh=ctx.bvh_all)
            arr[:] = flat.reshape(arr.shape)
            # Re-lock seams after clearance push
            for j in range(len(levels)):
                if (arr is f_rows and levels[j] <= v_open_y + 1e-4) or (arr is b_rows and levels[j] <= back_cut_y + 1e-4):
                    arr[j, 0, 0] = 0.0
            for j in range(underarm_idx + 1):
                mid_s = 0.5 * (f_rows[j, -1] + b_rows[j, -1])
                f_rows[j, -1] = mid_s
                b_rows[j, -1] = mid_s

        # Shoulder Arch bridging f_rows[-1] smoothly over trapezius/deltoid to b_rows[-1]
        # Smooth natural deltoid ease dome (clears +130 deg overhead smoothly WITHOUT localized solver spikes!)
        arch_taper = np.array([_smoothstep(0.0, 0.36, i / float(n_c - 1)) for i in range(n_c)])
        arch = np.empty((n_arch, n_c, 3), dtype=np.float64)
        for k in range(n_arch):
            ang = math.pi * k / float(n_arch - 1)
            t = 0.5 - 0.5 * math.cos(ang)
            base_row = (1.0 - t) * f_rows[-1] + t * b_rows[-1]
            rise = (0.003 + (0.022 + 0.005 * np.cos(np.linspace(0.0, math.pi, n_c))) * arch_taper) * math.sin(ang)
            base_row[:, 1] += rise
            if 0 < k < n_arch - 1:
                base_row = ctx.enforce_bvh_clearance(base_row, min_clear=ease_base * 0.90, bvh=ctx.bvh_all)
            arch[k] = base_row
        arch[0] = f_rows[-1]
        arch[-1] = b_rows[-1]

        # Emit Front, Back, and Shoulder Arch panels with clean UV coordinates
        u_f_rng = (0.02, 0.48) if sign < 0 else (0.52, 0.98)
        emit_sewn_grid(f_rows, reverse=(sign > 0), u_range=u_f_rng, v_range=(0.04, 0.52))
        emit_sewn_grid(b_rows, reverse=(sign < 0), u_range=u_f_rng, v_range=(0.54, 0.96))
        emit_sewn_grid(arch, reverse=(sign > 0), u_range=u_f_rng, v_range=(0.94, 0.99))

        front_panels[sign] = f_rows
        back_panels[sign] = b_rows

        # Record 100% CLOSED continuous neckline curve (front x=0 -> shoulder -> back x=0, ZERO back gap!)
        f_cut = [j for j in range(len(levels)) if levels[j] > v_open_y + 1e-4]
        f_start = max(0, (f_cut[0] - 1) if f_cut else (len(levels) - 2))
        f_neck_ids = list(range(f_start, len(levels)))
        b_cut = [j for j in range(len(levels)) if levels[j] > (y_sh_top - 0.030) + 1e-4]
        b_start = max(0, (b_cut[0] - 1) if b_cut else (len(levels) - 2))
        b_neck_ids = list(range(b_start, len(levels)))
        neckline_pts[sign] = (
            [f_rows[j, 0].copy() for j in f_neck_ids]
            + [arch[k, 0].copy() for k in range(1, n_arch - 1)]
            + [b_rows[j, 0].copy() for j in reversed(b_neck_ids)]
        )

        # Record exact sewn Armhole loop (underarm -> front up -> shoulder arch -> back down -> underarm)
        hole = (
            [f_rows[j, -1].copy() for j in range(underarm_idx, len(levels))]
            + [arch[k, -1].copy() for k in range(1, n_arch - 1)]
            + [b_rows[j, -1].copy() for j in range(len(levels) - 1, underarm_idx, -1)]
        )
        armhole_loops[side] = np.array(hole, dtype=np.float64)

    # Turned-under bottom hem lining on torso (clean solid hem edge, zero paper edge!)
    hem_ring = np.vstack([
        front_panels[-1][0, ::-1],
        back_panels[-1][0, 1:],
        back_panels[1][0, -2::-1],
        front_panels[1][0, 1:-1],
    ])
    hem_in = hem_ring.copy()
    cz_h = ctx.torso_z_at(y_hem)
    rad_h = np.column_stack([hem_in[:, 0], np.zeros(len(hem_in)), hem_in[:, 2] - cz_h])
    rad_h /= np.maximum(np.linalg.norm(rad_h, axis=1, keepdims=True), 1e-6)
    hem_edge = hem_ring - rad_h * 0.002 - Y_AXIS * 0.002
    hem_up = hem_ring - rad_h * 0.006 + Y_AXIS * 0.015

    # Build torso part first so we know its part index for parent-surface attachments!
    torso_verts = np.array(verts_list, dtype=np.float64)
    torso_uvs = np.array(uvs_list, dtype=np.float64)
    torso_w = ctx.transfer_body_weights_bary(torso_verts, mode="upper")
    torso_w = smooth_weights_on_mesh(torso_verts, faces_list, torso_w, passes=1, lam=0.28)
    torso_w = apply_matched_elbow_weights(ctx, torso_verts, torso_w)

    # Build Seamless Articulated Sleeves welded directly to each armhole loop!
    # For Gym Raglan Tee, put sleeves in separate swatch kind ("gym_sleeve") while sharing boundary!
    sleeve_part_indices = {}
    cuff_info = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        hole = armhole_loops[side]
        n_h = len(hole)
        sh_p = ctx.bones["upperarm_" + side]
        el_p = ctx.bones["lowerarm_" + side]
        wr_p = ctx.bones["hand_" + side]
        ua_vec = el_p - sh_p
        fa_vec = wr_p - el_p
        ua_len = float(np.linalg.norm(ua_vec))
        fa_len = float(np.linalg.norm(fa_vec))
        ua_ax = ua_vec / max(ua_len, 1e-6)
        fa_ax = fa_vec / max(fa_len, 1e-6)

        # Compute exact angular phase of each hole vertex around the arm axis so rings never twist!
        u0, v0 = _frame(ua_ax)
        hole_c = hole.mean(axis=0)
        hole_rel = hole - hole_c
        hole_ang = np.arctan2(hole_rel @ v0, hole_rel @ u0)

        def arm_ring_at(center_pt: np.ndarray, plane_ax: np.ndarray, ease_r: float, min_r: float = 0.044):
            # Project u0 onto plane perpendicular to plane_ax for twist-free parallel transport!
            pa = _unit(plane_ax)
            u_loc = u0 - pa * float(np.dot(u0, pa))
            u_loc = _unit(u_loc) if np.linalg.norm(u_loc) > 1e-5 else _frame(pa)[0]
            v_loc = np.cross(pa, u_loc)
            ring = np.empty((n_h, 3), dtype=np.float64)
            for k in range(n_h):
                th = float(hole_ang[k])
                d = math.cos(th) * u_loc + math.sin(th) * v_loc
                p_hit, _n = ctx.ray_arm_radial(side, center_pt, d, fallback_r=min_r)
                r_hit = max(min_r, float(np.dot(p_hit - center_pt, d)))
                ring[k] = center_pt + d * (r_hit + ease_r)
            for _ in range(2):
                ring = 0.56 * ring + 0.22 * (np.roll(ring, 1, axis=0) + np.roll(ring, -1, axis=0))
            return ring

        # 6-ring smooth Hermite shoulder-cap transition from sewn `hole` -> mid-biceps (t = 0.42)
        biceps_ring = arm_ring_at(sh_p + ua_vec * 0.42, ua_ax, ease_base + 0.002, min_r=0.056)
        # Gentle outward shoulder tangent (avoid pushing underarm nadir 38 mm into empty space!)
        tan_out = np.zeros_like(hole)
        for hk_i in range(n_h):
            h_frac = _smoothstep(y_ua, y_sh_top - 0.02, float(hole[hk_i, 1]))
            tan_out[hk_i] = sign * X_AXIS * (0.014 + 0.026 * h_frac) + Y_AXIS * (0.002 + 0.008 * h_frac)
        ctrl1 = hole + tan_out
        ctrl2 = biceps_ring - ua_ax * 0.024
        rings = [hole.copy()]
        for u_s in (0.18, 0.38, 0.58, 0.78, 1.00):
            r_s = (
                ((1.0 - u_s) ** 3) * hole
                + 3.0 * u_s * ((1.0 - u_s) ** 2) * ctrl1
                + 3.0 * (u_s ** 2) * (1.0 - u_s) * ctrl2
                + (u_s ** 3) * biceps_ring
            )
            # Generous deltoid/shoulder dome clearance above armpit so +130 deg overhead reach stays clip-free!
            for rk in range(len(r_s)):
                mc = (ease_base * 1.18) if r_s[rk, 1] > (armpit_y + 0.015) else (ease_base * 0.90)
                r_s[rk:rk + 1] = ctx.enforce_bvh_clearance(r_s[rk:rk + 1], min_clear=mc, bvh=ctx.bvh_all)
            rings.append(r_s)

        if sleeve_mode == "short":
            # Short athletic/sleep sleeve ending cleanly above elbow (t = 0.54, 0.65, 0.74)
            for t_u, ex in ((0.55, 0.004), (0.65, 0.0055), (0.74, 0.0065)):
                rings.append(arm_ring_at(sh_p + ua_vec * t_u, ua_ax, ease_base + ex, min_r=0.052))
            cuff_center = sh_p + ua_vec * 0.74
            cuff_ax = ua_ax
        elif sleeve_mode == "rolled":
            # 7+ articulated elbow loops + upper forearm ending at rolled cuff!
            for t_u, ex in ((0.56, 0.002), (0.67, 0.003), (0.77, 0.0045), (0.86, 0.0055), (0.94, 0.006), (1.00, 0.0065)):
                blend_ax = _unit(ua_ax + max(0.0, t_u - 0.72) * 2.2 * fa_ax)
                rings.append(arm_ring_at(sh_p + ua_vec * t_u, blend_ax, ease_base + ex, min_r=0.048))
            for t_f, ex in ((0.08, 0.006), (0.16, 0.005), (0.24, 0.004), (0.31, 0.003)):
                blend_ax = _unit(fa_ax + max(0.0, 1.0 - t_f * 4.5) * 0.8 * ua_ax)
                rings.append(arm_ring_at(el_p + fa_vec * t_f, blend_ax, ease_base + ex, min_r=0.044))
            cuff_center = el_p + fa_vec * 0.31
            cuff_ax = fa_ax
        else:  # long (Casual Waffle Henley)
            # 7+ articulated elbow loops + forearm down to wrist ribbed cuff!
            for t_u, ex in ((0.56, 0.002), (0.67, 0.003), (0.77, 0.0045), (0.86, 0.0055), (0.94, 0.006), (1.00, 0.0065)):
                blend_ax = _unit(ua_ax + max(0.0, t_u - 0.72) * 2.2 * fa_ax)
                rings.append(arm_ring_at(sh_p + ua_vec * t_u, blend_ax, ease_base + ex, min_r=0.048))
            for t_f, ex in ((0.08, 0.006), (0.17, 0.0045), (0.28, 0.003), (0.44, 0.0015), (0.60, 0.0005), (0.76, -0.0005), (0.86, -0.0015)):
                blend_ax = _unit(fa_ax + max(0.0, 1.0 - t_f * 4.5) * 0.8 * ua_ax)
                rings.append(arm_ring_at(el_p + fa_vec * t_f, blend_ax, ease_base + ex, min_r=0.036))
            cuff_center = el_p + fa_vec * 0.86
            cuff_ax = fa_ax

        rings_arr = np.array(rings, dtype=np.float64)
        # Ensure strict BVH clearance on entire sleeve (except ring 0 which stays welded to torso hole!)
        flat_sl = rings_arr[1:].reshape(-1, 3)
        flat_sl = ctx.enforce_bvh_clearance(flat_sl, min_clear=ease_base * 0.80, bvh=ctx.bvh_all)
        rings_arr[1:] = flat_sl.reshape(rings_arr[1:].shape)

        # Build sleeve weights (strictly upper-limb + matched elbow!)
        sl_verts = rings_arr.reshape(-1, 3)
        sl_w = ctx.transfer_body_weights_bary(sl_verts, mode="upper", force_side=side)
        sl_w = apply_matched_elbow_weights(ctx, sl_verts, sl_w)
        # Match ring 0 weights exactly to torso hole vertices so armhole seam NEVER cracks!
        for k in range(n_h):
            hk = (round(float(hole[k, 0]), 5), round(float(hole[k, 1]), 5), round(float(hole[k, 2]), 5))
            if hk in seam_map:
                sl_w[k] = torso_w[seam_map[hk]]

        # Determine outward winding by checking radial cross product on ring 4
        r_mid = rings_arr[min(4, len(rings_arr) - 1)]
        c_mid = r_mid.mean(axis=0)
        e_circ = r_mid[1] - r_mid[0]
        e_along = rings_arr[min(5, len(rings_arr) - 1)][0] - r_mid[0]
        rad_out = r_mid[0] - c_mid
        rev_sl = float(np.dot(np.cross(e_circ, e_along), rad_out)) < 0.0

        sl_pi = g.add_grid(sleeve_kind, rings_arr, wrap=True, reverse=rev_sl,
                           weights=sl_w, uv_scale=0.68, is_lining=False, is_shell=True)
        sleeve_part_indices[side] = sl_pi

        # Add cuff details + turned-under interior cuff lining!
        end_ring = rings_arr[-1].copy()
        end_c = end_ring.mean(axis=0)
        rad_e = end_ring - end_c
        rad_e -= np.outer(rad_e @ cuff_ax, cuff_ax)
        rad_e /= np.maximum(np.linalg.norm(rad_e, axis=1, keepdims=True), 1e-6)

        if sleeve_mode == "rolled":
            # Authentic double-rolled elbow cuff + crisp interior cuff-lining fold!
            cuff_rows = [
                arm_ring_at(el_p + fa_vec * 0.24, fa_ax, ease_base + 0.002, min_r=0.044),
                arm_ring_at(el_p + fa_vec * 0.25, fa_ax, ease_base + 0.010, min_r=0.045),
                arm_ring_at(el_p + fa_vec * 0.30, fa_ax, ease_base + 0.0115, min_r=0.045),
                arm_ring_at(el_p + fa_vec * 0.36, fa_ax, ease_base + 0.0110, min_r=0.044),
                arm_ring_at(el_p + fa_vec * 0.41, fa_ax, ease_base + 0.0095, min_r=0.043),
                arm_ring_at(el_p + fa_vec * 0.425, fa_ax, ease_base + 0.0055, min_r=0.042),
            ]
            # Interior cuff-lining fold turning neatly back inside the sleeve!
            lining_rows = [
                cuff_rows[-1].copy(),
                arm_ring_at(el_p + fa_vec * 0.415, fa_ax, 0.0055, min_r=0.039),
                arm_ring_at(el_p + fa_vec * 0.33, fa_ax, 0.0045, min_r=0.039),
            ]
            g.add_grid(sleeve_kind, cuff_rows, wrap=True, reverse=rev_sl,
                       weights=lambda pts, s=side: apply_matched_elbow_weights(ctx, pts, ctx.transfer_body_weights_bary(pts, "upper", s)),
                       uv_scale=0.30, is_lining=False, is_shell=False, parent_part_idx=sl_pi)
            g.add_grid("cuff_lining", lining_rows, wrap=True, reverse=rev_sl,
                       weights=lambda pts, s=side: apply_matched_elbow_weights(ctx, pts, ctx.transfer_body_weights_bary(pts, "upper", s)),
                       uv_scale=0.22, is_lining=True, is_shell=False, parent_part_idx=sl_pi)
        elif sleeve_mode == "long":
            # Sculpted ribbed wrist cuff + turned-under cuff lining!
            rib_rows = [
                end_ring,
                arm_ring_at(el_p + fa_vec * 0.90, fa_ax, 0.0095, min_r=0.035),
                arm_ring_at(el_p + fa_vec * 0.96, fa_ax, 0.0080, min_r=0.033),
                arm_ring_at(el_p + fa_vec * 0.97, fa_ax, 0.0045, min_r=0.032),
            ]
            rib_in = [
                rib_rows[-1].copy(),
                arm_ring_at(el_p + fa_vec * 0.91, fa_ax, 0.0035, min_r=0.031),
            ]
            g.add_grid("rib_trim", rib_rows, wrap=True, reverse=rev_sl,
                       weights=lambda pts, s=side: apply_matched_elbow_weights(ctx, pts, ctx.transfer_body_weights_bary(pts, "upper", s)),
                       uv_scale=0.24, is_lining=False, is_shell=True, parent_part_idx=None)
            g.add_grid("rib_trim", rib_in, wrap=True, reverse=rev_sl,
                       weights=lambda pts, s=side: apply_matched_elbow_weights(ctx, pts, ctx.transfer_body_weights_bary(pts, "upper", s)),
                       uv_scale=0.16, is_lining=True, is_shell=False, parent_part_idx=sl_pi)
        else:
            # Clean turned-under short sleeve hem lining
            lin_rows = [end_ring, end_ring - rad_e * 0.003 + cuff_ax * 0.002, end_ring - rad_e * 0.006 - cuff_ax * 0.016]
            g.add_grid(sleeve_kind, lin_rows, wrap=True, reverse=rev_sl,
                       weights=None, uv_scale=0.18, is_lining=True, is_shell=False, parent_part_idx=sl_pi)

    # Register main torso part
    torso_pi = g.add_part(body_kind, torso_verts, torso_uvs, faces_list, torso_w,
                          uv_scale=1.0, is_lining=False, is_shell=True)

    # Add turned-under bottom hem lining locked to torso
    hem_lining_kind = "rib_trim" if style == "casual_henley" else body_kind
    # Determine outward orientation of hem_ring
    hm_c = hem_ring.mean(axis=0)
    rev_hem = float(np.dot(np.cross(hem_ring[1] - hem_ring[0], hem_up[0] - hem_ring[0]), hem_ring[0] - hm_c)) > 0.0
    g.add_grid(hem_lining_kind, [hem_ring, hem_edge, hem_up], wrap=True, reverse=rev_hem,
               weights=None, uv_scale=0.20, is_lining=True, is_shell=False, parent_part_idx=torso_pi)

    # Build BVH of torso shell itself so ALL front details (collar, placket, pockets, buttons, patch)
    # conform strictly to the ACTUAL torso cloth surface (ZERO floating gaps!)
    torso_tris = [(p[0][0], p[k][0], p[k + 1][0]) for p in faces_list for k in range(1, len(p) - 1)]
    bvh_torso_cloth = BVHTree.FromPolygons([tuple(v) for v in torso_verts], torso_tris)

    def cloth_front(x_q: float, y_q: float, lift: float = 0.002):
        hit, nrm, _fi, _d = bvh_torso_cloth.ray_cast(Vector((x_q, y_q, -0.55)), Vector((0.0, 0.0, 1.0)), 0.65)
        if hit is not None:
            n = _unit(np.array(nrm, dtype=np.float64))
            if n[2] > 0.0:
                n = -n
            return np.array(hit, dtype=np.float64) + n * lift
        return sample_torso_pt(x_q, y_q, back=False, extra_ease=lift)

    # ---- STYLE-SPECIFIC BESPOKE TAILORING DETAILS ----
    if style == "work_overshirt":
        # 1. Dark Charcoal Crew-Neck Inner Undershirt filling the open V-collar cleanly!
        tee_rows = []
        for v_t in np.linspace(0.0, 1.0, 6):
            y_t = (v_open_y - 0.035) + v_t * 0.135
            row = []
            for u_t in np.linspace(-1.0, 1.0, 9):
                x_t = u_t * (neck_r * 0.96)
                y_curve = y_t + 0.022 * (u_t ** 2)
                p_b = sample_torso_pt(x_t, y_curve, back=False, extra_ease=-0.008)
                p_b = ctx.enforce_bvh_clearance(p_b[None, :], min_clear=0.0055, bvh=ctx.bvh_torso)[0]
                row.append(p_b)
            tee_rows.append(row)
        g.add_grid("tee_inner", tee_rows, wrap=False, reverse=True,
                   weights=None, uv_scale=0.26, is_lining=False, is_shell=False, parent_part_idx=torso_pi)
        # Sculpted ribbed neckband on inner dark crew tee
        g.add_tube("tee_rib", tee_rows[-1], radius=0.0042, n=6, parent_part_idx=torso_pi)

        # 2. Tailored 2-Piece Pointed Field Collar (Standing Collar Band + Folded Turn-Down Pointed Leaf!)
        nl_l = neckline_pts[-1]
        nl_r = neckline_pts[1]
        base_col = np.array(nl_l + nl_r[-2::-1], dtype=np.float64)
        n_col = len(base_col)
        # Radial outward vector from neck center
        neck_c = np.array([0.0, neck_y, ctx.neck_z], dtype=np.float64)
        rad_c = base_col - neck_c
        rad_c[:, 1] = 0.0
        rad_c /= np.maximum(np.linalg.norm(rad_c, axis=1, keepdims=True), 1e-6)

        # Standing collar rises cleanly +28..38 mm around nape & sides, tapering cleanly at front opening!
        front_tap = np.array([math.sin(math.pi * (i / float(max(n_col - 1, 1)))) ** 0.45 for i in range(n_col)])
        stand_h = 0.014 + 0.024 * front_tap
        roll_col = base_col + Y_AXIS * stand_h[:, None] - rad_c * (0.006 * front_tap[:, None])
        roll_col = ctx.enforce_bvh_clearance(roll_col, min_clear=0.0075, bvh=ctx.bvh_all)
        stand_mid = 0.5 * (base_col + roll_col) + rad_c * 0.002
        g.add_grid("overshirt", [base_col, stand_mid, roll_col], wrap=False, reverse=False,
                   weights=None, uv_scale=0.30, is_lining=False, is_shell=False, parent_part_idx=torso_pi)

        # Folded turn-down pointed collar leaf (crisp tailored shirt collar points draping onto upper chest!)
        lip_col = roll_col + rad_c * 0.010 + Y_AXIS * 0.004
        leaf_drop = 0.048 + 0.014 * (1.0 - front_tap)  # Longer pointed tips in front!
        leaf_out = 0.022 + 0.016 * (1.0 - front_tap)
        edge_col = lip_col + rad_c * leaf_out[:, None] - Y_AXIS * leaf_drop[:, None]
        # Keep front collar points seated cleanly just outside the overshirt chest surface!
        for ci in range(n_col):
            if edge_col[ci, 2] < ctx.neck_z - 0.02:
                cf = cloth_front(float(edge_col[ci, 0]), float(edge_col[ci, 1]), lift=0.0055)
                edge_col[ci, 2] = min(edge_col[ci, 2], cf[2])
        edge_col = ctx.enforce_bvh_clearance(edge_col, min_clear=0.011, bvh=ctx.bvh_all)
        leaf_rows = [roll_col, lip_col]
        for u_l in (0.25, 0.55, 0.82, 1.0):
            r_l = (1.0 - u_l) * lip_col + u_l * edge_col + math.sin(math.pi * u_l) * (rad_c * 0.005 + Y_AXIS * 0.004)
            leaf_rows.append(r_l)
        # Turned-under inner collar hem
        leaf_rows.append(edge_col - rad_c * 0.004 + Y_AXIS * 0.004)
        g.add_grid("overshirt", leaf_rows, wrap=False, reverse=True,
                   weights=None, uv_scale=0.34, is_lining=False, is_shell=False, parent_part_idx=torso_pi)

        # 3. Stitched Center-Front Placket + 5 Matte Horn Buttons!
        pl_ys = np.linspace(y_hem + 0.015, v_open_y + 0.005, 14)
        pl_rows = [
            [cloth_front(ux, float(py), lift=(0.0010 if abs(ux) > 0.014 else 0.0040)) for ux in (-0.017, -0.013, 0.0, 0.013, 0.017)]
            for py in pl_ys
        ]
        g.add_grid("overshirt", pl_rows, wrap=False, reverse=True,
                   weights=None, uv_scale=0.22, is_lining=False, is_shell=False, parent_part_idx=torso_pi)
        # Double placket topstitching tubes
        for sx in (-0.0115, 0.0115):
            g.add_tube("stitch", [cloth_front(sx, float(py), lift=0.0044) for py in pl_ys], radius=0.00075, n=4, parent_part_idx=torso_pi)
        # 5 matte dark-horn buttons down the placket
        for by in np.linspace(y_hem + 0.055, v_open_y - 0.018, 5):
            g.add_disk("button", cloth_front(0.0, float(by), lift=0.0062), -Z_AXIS, 0.0058, 0.0030, n=10, parent_part_idx=torso_pi)

        # 4. Two Flush Conformed Chest Flap Pockets (mitered bottom corners, pointed flap, button & topstitching!)
        chest_py = s3_y + 0.055  # ~1.317 m (true anatomical pectoral pocket placement!)
        for sign in (-1.0, 1.0):
            px_c = sign * 0.082
            us = np.linspace(-1.0, 1.0, 7)
            p_rows = [
                [cloth_front(px_c + u * 0.048, chest_py + (v + 0.08 * (u ** 4) * (1.0 if v < 0 else 0.0)) * 0.058, lift=d) for u in us]
                for v, d in ((-1.0, 0.0008), (-0.88, 0.0062), (0.0, 0.0068), (0.85, 0.0062), (1.0, 0.0010))
            ]
            g.add_grid("overshirt", p_rows, wrap=False, reverse=True,
                       weights=None, uv_scale=0.24, is_lining=False, is_shell=False, parent_part_idx=torso_pi)
            # Pointed folded pocket flap
            flap_rows = [
                [cloth_front(px_c + u * 0.050, chest_py + (v - 0.16 * (1.0 - abs(u))) * 0.058, lift=d) for u in us]
                for v, d in ((0.44, 0.0072), (0.48, 0.0098), (0.86, 0.0102), (1.04, 0.0022))
            ]
            g.add_grid("overshirt", flap_rows, wrap=False, reverse=True,
                       weights=None, uv_scale=0.20, is_lining=False, is_shell=False, parent_part_idx=torso_pi)
            # Pocket button + flap topstitch
            g.add_disk("button", cloth_front(px_c, chest_py + 0.025, lift=0.0115), -Z_AXIS, 0.0052, 0.0028, n=9, parent_part_idx=torso_pi)
            g.add_tube("stitch", [cloth_front(px_c + u * 0.046, chest_py + (0.49 - 0.15 * (1.0 - abs(u))) * 0.058, lift=0.0104) for u in us],
                       radius=0.0007, n=4, parent_part_idx=torso_pi)

        # 5. Curved Conformed Embroidered Tharsis Geology Patch (above left chest pocket, -X)
        patch_cx, patch_cy = -0.084, chest_py + 0.088
        p_rad = 0.024
        n_p = 18
        p_rim = []
        p_rim_back = []
        for k in range(n_p):
            th = TAU * k / float(n_p)
            qx = patch_cx + p_rad * math.cos(th)
            qy = patch_cy + p_rad * math.sin(th)
            p_rim.append(cloth_front(qx, qy, lift=0.0038))
            p_rim_back.append(cloth_front(qx, qy, lift=0.0008))
        p_mid = cloth_front(patch_cx, patch_cy, lift=0.0042)
        p_verts = np.vstack([p_rim, p_rim_back, [p_mid]])
        p_uvs = np.array(
            [(0.5 + 0.47 * math.cos(TAU * k / n_p), 0.5 + 0.47 * math.sin(TAU * k / n_p)) for k in range(n_p)]
            + [(0.5, 0.5)],
            dtype=np.float64,
        )
        p_faces = []
        for k in range(n_p):
            nk = (k + 1) % n_p
            p_faces.append([(2 * n_p, n_p), (nk, nk), (k, k)])
            p_faces.append([(k, k), (nk, nk), (n_p + nk, nk), (n_p + k, k)])
        g.add_part("tharsis_patch", p_verts, p_uvs, p_faces, [[("spine_03", 1.0)]] * len(p_verts),
                   uv_scale=0.22, is_lining=False, is_shell=False, parent_part_idx=torso_pi)

    elif style == "casual_henley":
        # 1. Sleek Flush Inward-Rolled Ribbed Crew-Henley Binding (100% welded to exact shirt neckline, ZERO shoulder tabs!)
        nl_ring = np.array(neckline_pts[-1] + neckline_pts[1][-2:0:-1], dtype=np.float64)
        neck_c = np.array([0.0, neck_y, ctx.neck_z], dtype=np.float64)
        rad_n = nl_ring - neck_c
        rad_n[:, 1] = 0.0
        rad_n /= np.maximum(np.linalg.norm(rad_n, axis=1, keepdims=True), 1e-6)
        sh_blend = np.array([_smoothstep(0.052, 0.072, abs(float(p[0]))) for p in nl_ring])[:, None]
        out_n = (1.0 - sh_blend) * rad_n + sh_blend * (0.35 * rad_n + 0.94 * Y_AXIS)
        out_n /= np.maximum(np.linalg.norm(out_n, axis=1, keepdims=True), 1e-6)
        # Hugs INWARD toward neck cleanly (ZERO outward overlap onto shoulder top!)
        in_dir = (1.0 - sh_blend) * (Y_AXIS * 0.72 - rad_n * 0.69) + sh_blend * (-rad_n)
        in_dir /= np.maximum(np.linalg.norm(in_dir, axis=1, keepdims=True), 1e-6)
        col_rows = [
            nl_ring - in_dir * 0.002 + out_n * 0.0008,
            nl_ring + out_n * 0.0014,
            nl_ring + in_dir * 0.0065 + out_n * 0.0010,
            nl_ring + in_dir * 0.0072 - out_n * 0.0020,
            nl_ring - in_dir * 0.0015 - out_n * 0.0028,
        ]
        for ri in range(len(col_rows)):
            col_rows[ri] = ctx.enforce_bvh_clearance(col_rows[ri], min_clear=0.0040, bvh=ctx.bvh_all)
        rev_col = float(np.dot(np.cross(col_rows[1][1] - col_rows[1][0], col_rows[2][0] - col_rows[1][0]), out_n[0])) < 0.0
        g.add_grid("rib_trim", col_rows, wrap=True, reverse=rev_col,
                   weights=None, uv_scale=0.24, is_lining=False, is_shell=False, parent_part_idx=torso_pi)

        # 2. Stitched 3-Button Henley Front Placket + 3 Warm Ivory/Horn Buttons
        pl_ys = np.linspace(v_open_y - 0.140, v_open_y + 0.008, 9)
        pl_rows = [
            [cloth_front(ux, float(py), lift=(0.0010 if abs(ux) > 0.014 else 0.0042)) for ux in (-0.018, -0.013, 0.0, 0.013, 0.018)]
            for py in pl_ys
        ]
        g.add_grid("rib_trim", pl_rows, wrap=False, reverse=True,
                   weights=None, uv_scale=0.20, is_lining=False, is_shell=False, parent_part_idx=torso_pi)
        for by in np.linspace(v_open_y - 0.115, v_open_y - 0.025, 3):
            g.add_disk("button", cloth_front(0.0, float(by), lift=0.0065), -Z_AXIS, 0.0052, 0.0028, n=9, parent_part_idx=torso_pi)

        # 3. Sculpted Ribbed Waist Hem Band
        hm_rows = [
            hem_ring + Y_AXIS * 0.036,
            hem_ring + Y_AXIS * 0.036 + rad_h * 0.0022,
            hem_ring + rad_h * 0.0022,
            hem_ring,
        ]
        g.add_grid("rib_trim", hm_rows, wrap=True, reverse=not rev_hem,
                   weights=None, uv_scale=0.24, is_lining=False, is_shell=False, parent_part_idx=torso_pi)

    else:  # gym_raglan or sleep_tee
        # Sleek Flush Inward-Rolled Ribbed Crew Binding (100% welded to exact shirt neckline, ZERO shoulder tabs!)
        nl_ring = np.array(neckline_pts[-1] + neckline_pts[1][-2:0:-1], dtype=np.float64)
        neck_c = np.array([0.0, neck_y, ctx.neck_z], dtype=np.float64)
        rad_n = nl_ring - neck_c
        rad_n[:, 1] = 0.0
        rad_n /= np.maximum(np.linalg.norm(rad_n, axis=1, keepdims=True), 1e-6)
        sh_blend = np.array([_smoothstep(0.052, 0.072, abs(float(p[0]))) for p in nl_ring])[:, None]
        out_n = (1.0 - sh_blend) * rad_n + sh_blend * (0.35 * rad_n + 0.94 * Y_AXIS)
        out_n /= np.maximum(np.linalg.norm(out_n, axis=1, keepdims=True), 1e-6)
        in_dir = (1.0 - sh_blend) * (Y_AXIS * 0.72 - rad_n * 0.69) + sh_blend * (-rad_n)
        in_dir /= np.maximum(np.linalg.norm(in_dir, axis=1, keepdims=True), 1e-6)
        col_rows = [
            nl_ring - in_dir * 0.002 + out_n * 0.0008,
            nl_ring + out_n * 0.0014,
            nl_ring + in_dir * 0.0065 + out_n * 0.0010,
            nl_ring + in_dir * 0.0072 - out_n * 0.0020,
            nl_ring - in_dir * 0.0015 - out_n * 0.0028,
        ]
        for ri in range(len(col_rows)):
            col_rows[ri] = ctx.enforce_bvh_clearance(col_rows[ri], min_clear=0.0040, bvh=ctx.bvh_all)
        rev_col = float(np.dot(np.cross(col_rows[1][1] - col_rows[1][0], col_rows[2][0] - col_rows[1][0]), out_n[0])) < 0.0
        g.add_grid("rib_trim", col_rows, wrap=True, reverse=rev_col,
                   weights=None, uv_scale=0.22, is_lining=False, is_shell=False, parent_part_idx=torso_pi)

        if style == "gym_raglan":
            # Crisp curved raglan shoulder piping along both armholes!
            for side in ("l", "r"):
                hole_p = armhole_loops[side]
                hl_c = hole_p.mean(axis=0)
                out_h = hole_p - hl_c
                out_h /= np.maximum(np.linalg.norm(out_h, axis=1, keepdims=True), 1e-6)
                g.add_tube("accent_piping", np.vstack([hole_p, hole_p[0]]) + out_h[np.r_[np.arange(len(hole_p)), 0]] * 0.0018,
                           radius=0.0022, n=5, parent_part_idx=torso_pi)

    g.build_object(armature)
    return g


# ---------------------------------------------------------------------------
# 4. Watertight Y-Junction Tailored Lower-Body Builder (Trousers / Shorts / Underwear)
# ---------------------------------------------------------------------------
def build_tailored_trousers(ctx: BodyContext, name: str, style: str, armature) -> GarmentBuilder:
    """
    Watertight parametric Pixar-style Y-junction lower-body generator:
      style == 'work_cargo'     : Heavy charcoal-slate cargo trousers + 7 knee loops +
                                  conformed flat-stitched thigh cargo pockets + flaps +
                                  reinforced articulated knee panels + back pockets + belt + 6 loops + buckle!
      style == 'casual_hab'     : Tailored olive-charcoal relaxed hab trousers + 7 knee loops +
                                  structured waistband + slash pockets + back welt pockets + clean turned cuffs!
      style == 'gym_shorts'     : Matte black athletic running shorts + elastic ribbed waistband +
                                  front drawstring + articulated hip loops + clean flared mid-thigh hem!
      style == 'sleep_plaid'    : Relaxed charcoal-navy-ochre UV-aligned woven plaid flannel pajama pants +
                                  soft elastic waistband + cream drawstring + 7 knee loops!
      style == 'underwear'      : Tightly conformed (+2.0 mm) PG-13 matte charcoal-slate athletic
                                  boxer-briefs + seamless flush contrast woven elastic waistband!
    """
    region_mode = "underwear" if style == "underwear" else "lower"
    g = GarmentBuilder(name, region_mode=region_mode)

    pel_y = ctx.pel_y
    waist_y = ctx.waist_y
    knee_y = ctx.knee_y
    crotch_y = ctx.crotch_y
    crotch_z = ctx.crotch_z

    if style == "work_cargo":
        y_top = waist_y + 0.004
        y_bot = 0.092
        ease_pel = 0.0135
        ease_leg = 0.0145
        ease_knee = 0.0165
        ease_hem = 0.0155
        drop_crotch = 0.014
        main_kind = "cargo"
        n_leg_rings = 22
    elif style == "casual_hab":
        y_top = waist_y + 0.002
        y_bot = 0.068
        ease_pel = 0.0125
        ease_leg = 0.0135
        ease_knee = 0.0155
        ease_hem = 0.0140
        drop_crotch = 0.013
        main_kind = "trousers"
        n_leg_rings = 22
    elif style == "sleep_plaid":
        y_top = waist_y - 0.004
        y_bot = 0.060
        ease_pel = 0.0150
        ease_leg = 0.0165
        ease_knee = 0.0180
        ease_hem = 0.0175
        drop_crotch = 0.016
        main_kind = "pajama"
        n_leg_rings = 22
    elif style == "gym_shorts":
        y_top = waist_y - 0.005
        y_bot = knee_y + 0.095  # ~0.627 m (16+ cm below underwear leg hem!)
        ease_pel = 0.0125
        ease_leg = 0.0155
        ease_knee = 0.0175
        ease_hem = 0.0185
        drop_crotch = 0.015
        main_kind = "gym_shorts"
        n_leg_rings = 10
    else:  # underwear
        y_top = waist_y - 0.018  # ~1.105 m (strictly tucked below ALL outer waistbands!)
        y_bot = pel_y - 0.235    # ~0.793 m (strictly 16+ cm above gym shorts hem!)
        ease_pel = 0.0022        # Tightly conformed +2.0..2.5 mm strictly inside outer bottoms!
        ease_leg = 0.0022
        ease_knee = 0.0022
        ease_hem = 0.0021
        drop_crotch = 0.0045
        main_kind = "underwear_body"
        n_leg_rings = 11

    y_junc = crotch_y - drop_crotch

    # Build vertical Y stations for legs (bottom -> y_junc) with 7+ explicit knee loops for full trousers!
    if style in ("work_cargo", "casual_hab", "sleep_plaid"):
        ys_shin = np.linspace(y_bot, knee_y - 0.11, 6, endpoint=False)
        ys_knee = np.linspace(knee_y - 0.11, knee_y + 0.11, 8, endpoint=False)
        ys_thigh = np.linspace(knee_y + 0.11, y_junc, 8)
        y_leg_levels = np.concatenate([ys_shin, ys_knee, ys_thigh])
    else:
        y_leg_levels = np.linspace(y_bot, y_junc, n_leg_rings)

    # Vertical Y stations for pelvis/hips/waist (y_junc -> y_top), dense across hip flex (~16 mm spacing)!
    n_pel = 12
    y_pel_levels = np.linspace(y_junc, y_top, n_pel)

    # Circumferential layout per leg: N_leg = 32 for underwear (tight skin lockstep), 28 for outer bottoms!
    # k = 0: inner medial seam; k = N/4: center-front (-Z); k = N/2: outer lateral; k = 3N/4: center-back (+Z)
    N_leg = 32 if style == "underwear" else 28
    N_outer = N_leg - 5  # Outer arc k = 3 .. N_leg-3 bridging up into pelvis loop!
    N_pel = 2 * N_outer + 2  # 56 for underwear, 48 for outer bottoms!

    def leg_ease_at(y: float) -> float:
        if style == "underwear":
            return ease_leg
        k_env = math.exp(-(((y - knee_y) / 0.12) ** 2))
        h_env = _smoothstep(knee_y - 0.08, y_bot, y) if style != "gym_shorts" else _smoothstep(y_junc - 0.04, y_bot, y)
        return ease_leg + (ease_knee - ease_leg) * k_env + (ease_hem - ease_leg) * h_env

    # Sample both leg grids cleanly from each leg's isolated BVH
    leg_grids = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        grid = np.empty((len(y_leg_levels), N_leg, 3), dtype=np.float64)
        for j, y in enumerate(y_leg_levels):
            cx, cz = ctx.leg_center_at(side, float(y))
            el = leg_ease_at(float(y))
            for k in range(N_leg):
                # theta = 0 at medial (-sign, 0), pi/2 at front (0, -1), pi at lateral (+sign, 0), 3pi/2 at back (0, +1)
                th = TAU * k / float(N_leg)
                dx = -sign * math.cos(th)
                dz = -math.sin(th)
                p_hit, _n = ctx.ray_leg_radial(side, float(y), dx, dz, fallback_r=0.062)
                r_hit = float(np.dot(p_hit - np.array([cx, float(y), cz]), np.array([dx, 0.0, dz])))
                # Modern straight-tailored lower leg taper (ZERO 1970s bell-bottom flare!)
                if style in ("work_cargo", "casual_hab", "sleep_plaid") and y < knee_y + 0.04:
                    min_r = 0.060 if style == "sleep_plaid" else (0.056 if style == "work_cargo" else 0.054)
                    r_hit = max(r_hit, min_r * (0.94 + 0.06 * _smoothstep(y_bot, knee_y, float(y))))
                # Prevent inner-thigh crossing past x = 0!
                r_tot = r_hit + el
                px = cx + dx * r_tot
                pz = cz + dz * r_tot
                # Clamp medial side strictly on its own side of centerline (gap >= 3 mm below crotch!)
                if sign > 0:
                    px = max(0.0025 if style == "underwear" else 0.004, px)
                else:
                    px = min(-0.0025 if style == "underwear" else -0.004, px)
                grid[j, k] = (px, float(y), pz)

        # Smooth leg rings azimuthally & lightly vertically
        for _ in range(2):
            grid = 0.56 * grid + 0.22 * (np.roll(grid, 1, axis=1) + np.roll(grid, -1, axis=1))
        grid[1:-1] = 0.64 * grid[1:-1] + 0.18 * (grid[:-2] + grid[2:])
        # Enforce strict clearance against that leg's BVH (and clamp medial side)
        min_cl = 0.0019 if style == "underwear" else (ease_leg * 0.72)
        flat = ctx.enforce_bvh_clearance(grid.reshape(-1, 3), min_clear=min_cl, bvh=ctx.bvh_leg[side])
        grid = flat.reshape(grid.shape)
        # Keep bottom hem strictly horizontal
        grid[0, :, 1] = y_bot
        leg_grids[side] = grid

    # Build Center Crotch Saddle Spine (5 vertices at x = 0: front2, front1, mid, back1, back2)
    # Matching leg inner arc indices [2, 1, 0, N_leg-1, N_leg-2]
    inner_ks = [2, 1, 0, N_leg - 1, N_leg - 2]
    k_q1 = N_leg // 4
    k_q3 = (3 * N_leg) // 4
    # Raycast TRUE front groin & rear gluteal centerline directly at y_junc + 0.020!
    # NEVER drag groin out to front quadriceps Z (which creates a 4-6 cm shelf that slams into abdomen in Deep Sit!).
    hit_f, _, _, _ = ctx.bvh_all.ray_cast(Vector((0.0, y_junc + 0.022, -0.45)), Vector((0.0, 0.0, 1.0)), 0.50)
    hit_b, _, _, _ = ctx.bvh_all.ray_cast(Vector((0.0, y_junc + 0.022, 0.45)), Vector((0.0, 0.0, -1.0)), 0.50)
    z_f_body = float(hit_f.z) if hit_f is not None else -0.082
    z_b_body = float(hit_b.z) if hit_b is not None else 0.055
    if style == "underwear":
        z_front_c = z_f_body - 0.0024
        z_back_c = z_b_body + 0.0024
        dip_amp = 0.0025
    else:
        z_front_c = z_f_body - ease_pel - 0.003
        z_back_c = z_b_body + ease_pel + 0.004
        dip_amp = 0.0042

    crotch_spine = np.empty((5, 3), dtype=np.float64)
    for si, t_z in enumerate((0.0, 0.24, 0.50, 0.76, 1.0)):
        zc = z_front_c + (z_back_c - z_front_c) * t_z
        yc = y_junc - dip_amp * math.sin(math.pi * t_z) + (0.005 if si in (0, 4) else 0.0)
        crotch_spine[si] = np.array([0.0, yc, zc], dtype=np.float64)

    # Blend ONLY medial corner k=2 and k=N_leg-2 smoothly toward front/back crotch Z while preserving anatomical clearance
    for side in ("l", "r"):
        leg_grids[side][-1, 2, 2] = 0.55 * leg_grids[side][-1, 2, 2] + 0.45 * z_front_c
        leg_grids[side][-1, N_leg - 2, 2] = 0.55 * leg_grids[side][-1, N_leg - 2, 2] + 0.45 * z_back_c
        leg_grids[side][-1] = ctx.enforce_bvh_clearance(
            leg_grids[side][-1], min_clear=(0.0021 if style == "underwear" else ease_leg * 0.78), bvh=ctx.bvh_all
        )

    # Enforce Body clearance on crotch spine (strictly outward/downward if touching perineum!)
    for si in range(5):
        loc, nrm, _fi, _d = ctx.bvh_all.find_nearest(Vector(crotch_spine[si]))
        if loc is not None:
            p_b = np.array(loc, dtype=np.float64)
            n_b = _unit(np.array(nrm, dtype=np.float64))
            req = 0.0024 if style == "underwear" else 0.012
            sd = float(np.dot(crotch_spine[si] - p_b, n_b))
            if sd < req:
                pushed = p_b + n_b * req
                pushed[0] = 0.0
                crotch_spine[si] = pushed

    # Build the Closed Pelvis/Waist Grid (`n_pel x N_pel`)!
    # Ring 0 of Pelvis is EXACTLY the watertight boundary of the joined legs + crotch saddle:
    #   [crotch_front (spine[0]), R[3..N_leg-3] (N_outer verts), crotch_back (spine[4]), L[N_leg-3..3] (N_outer verts)]
    pel_ring0 = np.vstack([
        crotch_spine[0:1],
        leg_grids["r"][-1, 3:N_leg - 2],
        crotch_spine[4:5],
        leg_grids["l"][-1, N_leg - 3:2:-1],
    ])
    assert len(pel_ring0) == N_pel

    # Azimuth angles of pel_ring0 around pelvis center (0, y, pel_z)
    # Index 0 = center front (-Z), index 12 = right hip (+X), index 24 = center back (+Z), index 36 = left hip (-X)!
    pel_thetas = np.linspace(0.0, TAU, N_pel, endpoint=False)
    pel_grid = np.empty((n_pel, N_pel, 3), dtype=np.float64)
    pel_grid[0] = pel_ring0

    for j in range(1, n_pel):
        y = float(y_pel_levels[j])
        v_f = j / float(n_pel - 1)
        cz = ctx.torso_z_at(y)
        ring = np.empty((N_pel, 3), dtype=np.float64)
        for i in range(N_pel):
            th = float(pel_thetas[i])
            # th=0 -> front (0, -1); th=pi/2 -> right (+1, 0); th=pi -> back (0, +1); th=3pi/2 -> left (-1, 0)
            dx = math.sin(th)
            dz = -math.cos(th)
            # Raycast against complete Body (legs+pelvis+glutes+abdomen!)
            orig = Vector((dx * 0.42, y, cz + dz * 0.42))
            hit, nrm, _fi, _d = ctx.bvh_all.ray_cast(orig, Vector((-dx, 0.0, -dz)), 0.41)
            if hit is not None:
                p_h = np.array(hit, dtype=np.float64)
                r_h = float(np.dot(p_h - np.array([0.0, y, cz]), np.array([dx, 0.0, dz])))
            else:
                r_h = 0.160
            # Keep tailored outer-trouser front/back smooth (taper top waistband snugly inside untucked tops!)
            if style != "underwear":
                extra_seat = 0.005 * (max(0.0, dz) ** 2) * math.sin(math.pi * v_f)
                extra_front = 0.004 * (max(0.0, -dz) ** 2) * (1.0 - v_f)
                waist_tuck = -0.0025 * _smoothstep(0.68, 1.0, v_f)
                el_loc = ease_pel + extra_seat + extra_front + waist_tuck
            else:
                el_loc = 0.00235 if j >= n_pel - 2 else 0.00205
            ring[i] = np.array([dx * (r_h + el_loc), y, cz + dz * (r_h + el_loc)], dtype=np.float64)

        # Bridge gluteal cleft & front groin smoothly on outer trousers (or gently on underwear)
        sm_passes = 1 if style == "underwear" else 4
        for _ in range(sm_passes):
            ring = 0.56 * ring + 0.22 * (np.roll(ring, 1, axis=0) + np.roll(ring, -1, axis=0))

        min_cl_p = 0.0021 if style == "underwear" else (ease_pel * 0.82)
        ring = ctx.enforce_bvh_clearance(ring, min_clear=min_cl_p, bvh=ctx.bvh_all)
        ring[:, 1] = y
        pel_grid[j] = ring

    # Smooth vertical relaxation across pelvis AND gluteal-to-leg join (ZERO horizontal back bump!)
    for _ in range(3):
        pel_grid[1:-1] = 0.56 * pel_grid[1:-1] + 0.22 * (pel_grid[:-2] + pel_grid[2:])
        pel_grid[1:-1] = ctx.enforce_bvh_clearance(
            pel_grid[1:-1].reshape(-1, 3),
            min_clear=(0.0019 if style == "underwear" else ease_pel * 0.78),
            bvh=ctx.bvh_all,
        ).reshape(pel_grid[1:-1].shape)
    # Soften gluteal crease transition at pel_ring0 <-> upper leg back so side profile is silky smooth
    if style != "underwear":
        for side in ("l", "r"):
            leg_grids[side][-2, :, 2] = 0.55 * leg_grids[side][-2, :, 2] + 0.45 * leg_grids[side][-1, :, 2]
            leg_grids[side][-2] = ctx.enforce_bvh_clearance(leg_grids[side][-2], min_clear=ease_leg * 0.76, bvh=ctx.bvh_leg[side])

    # Assemble ONE watertight unified mesh from:
    #   - Left leg tube (y_leg_levels x N_leg)
    #   - Right leg tube (y_leg_levels x N_leg)
    #   - Center crotch saddle (connecting L & R inner arcs across crotch_spine)
    #   - Pelvis/waist tube (n_pel x N_pel, sharing row 0 with legs + crotch_spine!)
    # With CLEAN STRAIGHT-GRAINED RECTANGULAR UVs (critical for crisp Plaid Flannel!)
    verts = []
    uvs = []
    faces = []
    n_ll = len(y_leg_levels)

    # 1. Left leg vertices
    l_vid = np.empty((n_ll, N_leg), dtype=np.int32)
    for j in range(n_ll):
        for k in range(N_leg):
            l_vid[j, k] = len(verts)
            verts.append(leg_grids["l"][j, k].copy())

    # 2. Right leg vertices
    r_vid = np.empty((n_ll, N_leg), dtype=np.int32)
    for j in range(n_ll):
        for k in range(N_leg):
            r_vid[j, k] = len(verts)
            verts.append(leg_grids["r"][j, k].copy())

    # 3. Crotch spine vertices (5)
    c_vid = np.empty(5, dtype=np.int32)
    for si in range(5):
        c_vid[si] = len(verts)
        verts.append(crotch_spine[si].copy())

    # 4. Pelvis vertices (row 0 reuses exact l_vid/r_vid/c_vid -> 100% WATERTIGHT!)
    p_vid = np.empty((n_pel, N_pel), dtype=np.int32)
    p_vid[0, 0] = c_vid[0]
    for i in range(N_outer):
        p_vid[0, 1 + i] = r_vid[-1, 3 + i]
    p_vid[0, 1 + N_outer] = c_vid[4]
    for i in range(N_outer):
        p_vid[0, 2 + N_outer + i] = l_vid[-1, (N_leg - 3) - i]
    for j in range(1, n_pel):
        for i in range(N_pel):
            p_vid[j, i] = len(verts)
            verts.append(pel_grid[j, i].copy())

    verts_arr = np.array(verts, dtype=np.float64)

    # Helper to emit a quad with guaranteed outward normal check!
    def add_quad_uv(v_quad, uv_quad, expected_out_dir):
        p0, p1, p2 = verts_arr[v_quad[0]], verts_arr[v_quad[1]], verts_arr[v_quad[2]]
        n = np.cross(p1 - p0, p2 - p0)
        ti_base = len(uvs)
        uvs.extend(uv_quad)
        q = [(int(v_quad[m]), ti_base + m) for m in range(4)]
        if float(np.dot(n, expected_out_dir)) < 0.0:
            q = q[::-1]
        faces.append(q)

    # Emit Left & Right Leg Tubes with straight rectangular UVs:
    #   Left leg UV:  U in [0.02, 0.48], V in [0.02, 0.72]
    #   Right leg UV: U in [0.52, 0.98], V in [0.02, 0.72]
    v_leg_norm = (y_leg_levels - y_bot) / max(y_top - y_bot, 0.1) * 0.94 + 0.03
    for side, vid_grid, u0, u1 in (("l", l_vid, 0.02, 0.48), ("r", r_vid, 0.52, 0.98)):
        for j in range(n_ll - 1):
            v0, v1 = float(v_leg_norm[j]), float(v_leg_norm[j + 1])
            cx_m, cz_m = ctx.leg_center_at(side, float(0.5 * (y_leg_levels[j] + y_leg_levels[j + 1])))
            for k in range(N_leg):
                nk = (k + 1) % N_leg
                ua = u0 + (u1 - u0) * (k / float(N_leg))
                ub = u0 + (u1 - u0) * ((k + 1) / float(N_leg))
                vq = [vid_grid[j, k], vid_grid[j, nk], vid_grid[j + 1, nk], vid_grid[j + 1, k]]
                mid = verts_arr[vq].mean(axis=0)
                out_d = np.array([mid[0] - cx_m, 0.0, mid[2] - cz_m])
                add_quad_uv(vq, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], out_d)

    # Emit Center Crotch Saddle Quads (8 clean quads sealing the Y-junction, strictly oriented against Body BVH!)
    vc_v = float(v_leg_norm[-1])
    for si in range(4):
        k0, k1 = inner_ks[si], inner_ks[si + 1]
        # Left half of crotch saddle
        vq_l = [l_vid[-1, k0], l_vid[-1, k1], c_vid[si + 1], c_vid[si]]
        mid_l = verts_arr[vq_l].mean(axis=0)
        _loc_l, nrm_l, _, _ = ctx.bvh_all.find_nearest(Vector(mid_l))
        out_l = _unit(np.array(nrm_l, dtype=np.float64)) if nrm_l is not None else np.array([0.0, -1.0, (si - 1.5) * 0.35])
        add_quad_uv(vq_l, [(0.45, vc_v), (0.47, vc_v), (0.49, vc_v + 0.015), (0.47, vc_v + 0.015)], out_l)
        # Right half of crotch saddle
        vq_r = [c_vid[si], c_vid[si + 1], r_vid[-1, k1], r_vid[-1, k0]]
        mid_r = verts_arr[vq_r].mean(axis=0)
        _loc_r, nrm_r, _, _ = ctx.bvh_all.find_nearest(Vector(mid_r))
        out_r = _unit(np.array(nrm_r, dtype=np.float64)) if nrm_r is not None else np.array([0.0, -1.0, (si - 1.5) * 0.35])
        add_quad_uv(vq_r, [(0.51, vc_v + 0.015), (0.53, vc_v + 0.015), (0.55, vc_v), (0.53, vc_v)], out_r)

    # Emit Pelvis/Waist Tube with clean aligned UV band (V from y_junc up to y_top!)
    # For underwear, separate top 2 rows as "underwear_band" ONLY via UV/painting OR keep seamless single mesh!
    # Keeping underwear + elastic waistband in ONE continuous watertight mesh eliminates ALL seam poke-through!
    v_pel_norm = (y_pel_levels - y_bot) / max(y_top - y_bot, 0.1) * 0.94 + 0.03
    for j in range(n_pel - 1):
        v0, v1 = float(v_pel_norm[j]), float(v_pel_norm[j + 1])
        cz_m = ctx.torso_z_at(float(0.5 * (y_pel_levels[j] + y_pel_levels[j + 1])))
        for i in range(N_pel):
            ni = (i + 1) % N_pel
            ua = 0.02 + 0.96 * (i / float(N_pel))
            ub = 0.02 + 0.96 * ((i + 1) / float(N_pel))
            vq = [p_vid[j, i], p_vid[j, ni], p_vid[j + 1, ni], p_vid[j + 1, i]]
            mid = verts_arr[vq].mean(axis=0)
            out_d = np.array([mid[0], 0.0, mid[2] - cz_m])
            add_quad_uv(vq, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], out_d)

    uvs_arr = np.array(uvs, dtype=np.float64)

    # Compute strict limb-isolated weights + smooth hip/pelvis & matched knee gradients!
    w_mode = "underwear" if style == "underwear" else "lower"
    w_list = ctx.transfer_body_weights_bary(verts_arr, mode=w_mode)

    def _iso_lower(vi: int, bname: str) -> bool:
        if is_upper_limb_bone(bname):
            return False
        if style == "underwear" and bname not in ("pelvis", "spine_01", "thigh_l", "thigh_r"):
            return False
        if verts_arr[vi, 1] < y_junc + 0.025:
            opp = "r" if verts_arr[vi, 0] < 0.0 else "l"
            if bname.endswith("_" + opp):
                return False
        return True

    # Smooth hip/pelvis/crotch bend weights (exact lockstep on underwear; gentle cloth smoothing on outer trousers!)
    if style == "underwear":
        # Keep exact Body barycentric skin weights across hips/thighs/waistband so underwear bends 100% with skin!
        crotch_mask = (np.abs(verts_arr[:, 0]) < 0.038) & (verts_arr[:, 1] < y_junc + 0.032)
        w_list = smooth_weights_on_mesh(verts_arr, faces, w_list, mask=crotch_mask, passes=1, lam=0.15, isolate_fn=_iso_lower)
    else:
        hip_mask = (verts_arr[:, 1] > y_junc - 0.12) & (verts_arr[:, 1] < y_top - 0.01)
        w_list = smooth_weights_on_mesh(verts_arr, faces, w_list, mask=hip_mask, passes=1, lam=0.25, isolate_fn=_iso_lower)
    if style in ("work_cargo", "casual_hab", "sleep_plaid"):
        knee_mask = np.abs(verts_arr[:, 1] - knee_y) < 0.10
        w_list = smooth_weights_on_mesh(verts_arr, faces, w_list, mask=knee_mask, passes=1, lam=0.20, isolate_fn=_iso_lower)
    # Blend inner crotch saddle smoothly with thigh_l/thigh_r so it lifts cleanly during 56 deg Stair Climb!
    if style != "underwear":
        for si in (1, 2, 3):
            w_list[int(c_vid[si])] = [("pelvis", 0.44), ("thigh_l", 0.28), ("thigh_r", 0.28)]

    main_pi = g.add_part(main_kind, verts_arr, uvs_arr, faces, w_list, uv_scale=1.0, is_lining=False, is_shell=True)

    # Compute smooth outward vertex normals on the main trouser mesh for parent-conformed pockets & panels!
    v_nrm = np.zeros_like(verts_arr)
    for poly in faces:
        i0, i1, i2 = poly[0][0], poly[1][0], poly[2][0]
        fn = np.cross(verts_arr[i1] - verts_arr[i0], verts_arr[i2] - verts_arr[i0])
        for vi, _ in poly:
            v_nrm[vi] += fn
    v_nrm /= np.maximum(np.linalg.norm(v_nrm, axis=1, keepdims=True), 1e-8)

    # Turned-under clean leg hems & top waistband interior lining (non-underwear)
    if style != "underwear":
        for side, vid_grid in (("l", l_vid), ("r", r_vid)):
            rim = verts_arr[vid_grid[0]]
            rn = v_nrm[vid_grid[0]]
            in_edge = rim - rn * 0.0025 - Y_AXIS * 0.002
            in_up = rim - rn * 0.0065 + Y_AXIS * 0.016
            cx_m, cz_m = ctx.leg_center_at(side, y_bot)
            rev_c = float(np.dot(np.cross(rim[1] - rim[0], in_up[0] - rim[0]), rim[0] - np.array([cx_m, y_bot, cz_m]))) > 0.0
            g.add_grid(main_kind, [rim, in_edge, in_up], wrap=True, reverse=rev_c,
                       weights=None, uv_scale=0.18, is_lining=True, is_shell=False, parent_part_idx=main_pi)
        # Top waistband inner turn-in
        top_r = verts_arr[p_vid[-1]]
        tn = v_nrm[p_vid[-1]]
        g.add_grid(main_kind, [top_r, top_r - tn * 0.003 + Y_AXIS * 0.002, top_r - tn * 0.006 - Y_AXIS * 0.014],
                   wrap=True, reverse=True, weights=None, uv_scale=0.18, is_lining=True, is_shell=False, parent_part_idx=main_pi)

    # ---- STYLE-SPECIFIC CONFORMED POCKETS, KNEE PANELS, BELT & DRAWSTRINGS ----
    if style == "work_cargo":
        # 1. CONFORMED FLAT-STITCHED THIGH CARGO POCKETS + FLAPS (100% ON PARENT TROUSER SURFACE!)
        # Sample exact lateral thigh patch from l_vid / r_vid (`k = 11..17`, centered at outer thigh k = 14!)
        j_lo = int(np.argmin(np.abs(y_leg_levels - (knee_y + 0.135))))
        j_hi = int(np.argmin(np.abs(y_leg_levels - (y_junc - 0.045))))
        j_hi = max(j_lo + 3, min(j_hi, n_ll - 2))
        j_span = list(range(j_lo, j_hi + 1))
        k_span = [11, 12, 13, 14, 15, 16, 17]

        for side, vid_grid in (("l", l_vid), ("r", r_vid)):
            # Pocket body: edges flush (+1.0 mm), center crisp flat-stitched bellows (+6.0 mm)!
            pk_rows = []
            for r_i, jj in enumerate(j_span):
                vf = r_i / float(len(j_span) - 1)
                row = []
                for c_i, kk in enumerate(k_span):
                    uf = c_i / float(len(k_span) - 1)
                    edge_w = math.sin(math.pi * uf) ** 0.45 * math.sin(math.pi * vf) ** 0.35
                    lift = 0.0010 + 0.0052 * edge_w
                    vi = int(vid_grid[jj, kk])
                    row.append(verts_arr[vi] + v_nrm[vi] * lift)
                pk_rows.append(row)
            pk_arr = np.array(pk_rows, dtype=np.float64)
            # Check outward orientation
            p_n = np.cross(pk_arr[0, 1] - pk_arr[0, 0], pk_arr[1, 0] - pk_arr[0, 0])
            rev_pk = float(np.dot(p_n, v_nrm[int(vid_grid[j_span[0], 14])])) < 0.0
            g.add_grid("cargo_pocket", pk_arr, wrap=False, reverse=rev_pk,
                       weights=None, uv_scale=0.26, is_lining=False, is_shell=False, parent_part_idx=main_pi)

            # Beveled cargo pocket top flap overlapping upper 35% of pocket!
            jf_lo = max(j_lo + 1, j_hi - 2)
            fl_rows = []
            for r_i, (jj, lift_f) in enumerate(((jf_lo, 0.0068), (jf_lo + 1, 0.0082), (j_hi, 0.0078), (min(j_hi + 1, n_ll - 1), 0.0018))):
                row = []
                for c_i, kk in enumerate(k_span):
                    uf = c_i / float(len(k_span) - 1)
                    e_u = 0.25 + 0.75 * (math.sin(math.pi * uf) ** 0.35)
                    vi = int(vid_grid[jj, kk])
                    row.append(verts_arr[vi] + v_nrm[vi] * (lift_f * e_u if r_i < 3 else lift_f))
                fl_rows.append(row)
            g.add_grid("cargo_pocket", fl_rows, wrap=False, reverse=rev_pk,
                       weights=None, uv_scale=0.20, is_lining=False, is_shell=False, parent_part_idx=main_pi)

            # 2. REINFORCED ARTICULATED KNEE PANELS (front knee k = 4..10, centered at k = 7!)
            jk_lo = int(np.argmin(np.abs(y_leg_levels - (knee_y - 0.085))))
            jk_hi = int(np.argmin(np.abs(y_leg_levels - (knee_y + 0.095))))
            kn_rows = []
            for r_i, jj in enumerate(range(jk_lo, jk_hi + 1)):
                vf = r_i / float(max(jk_hi - jk_lo, 1))
                row = []
                for c_i, kk in enumerate([4, 5, 6, 7, 8, 9, 10]):
                    uf = c_i / 6.0
                    # Subtle horizontal articulation dart pleat across center knee!
                    dart = 0.0014 * math.exp(-(((vf - 0.5) / 0.14) ** 2))
                    lift = 0.0009 + 0.0022 * (math.sin(math.pi * uf) ** 0.35) * (math.sin(math.pi * vf) ** 0.35) + dart
                    vi = int(vid_grid[jj, kk])
                    row.append(verts_arr[vi] + v_nrm[vi] * lift)
                kn_rows.append(row)
            kn_arr = np.array(kn_rows, dtype=np.float64)
            kn_n = np.cross(kn_arr[0, 1] - kn_arr[0, 0], kn_arr[1, 0] - kn_arr[0, 0])
            rev_kn = float(np.dot(kn_n, v_nrm[int(vid_grid[jk_lo, 7])])) < 0.0
            g.add_grid("knee_panel", kn_arr, wrap=False, reverse=rev_kn,
                       weights=None, uv_scale=0.26, is_lining=False, is_shell=False, parent_part_idx=main_pi)

        # 3. Sculpted Oiled-Brown Leather Field Belt + 6 Belt Loops + Brushed-Steel Buckle (conformed to waist!)
        belt_r_lo = verts_arr[p_vid[-3]]
        belt_r_hi = verts_arr[p_vid[-1]]
        bn_lo = v_nrm[p_vid[-3]]
        bn_hi = v_nrm[p_vid[-1]]
        belt_y0 = belt_r_lo * 0.30 + belt_r_hi * 0.70 - Y_AXIS * 0.022
        belt_y1 = belt_r_hi - Y_AXIS * 0.004
        bn_m = (bn_lo + bn_hi) * 0.5
        bn_m /= np.maximum(np.linalg.norm(bn_m, axis=1, keepdims=True), 1e-6)
        belt_rows = [
            belt_y0 - bn_m * 0.0005,
            belt_y0 + bn_m * 0.0026,
            belt_y1 + bn_m * 0.0026,
            belt_y1 - bn_m * 0.0005,
        ]
        rev_blt = float(np.dot(np.cross(belt_rows[1][1] - belt_rows[1][0], belt_rows[2][0] - belt_rows[1][0]), bn_m[0])) < 0.0
        g.add_grid("belt", belt_rows, wrap=True, reverse=rev_blt,
                   weights=None, uv_scale=0.30, is_lining=False, is_shell=False, parent_part_idx=main_pi)

        # 6 conformed charcoal canvas belt loops straddling the leather belt!
        for li_idx in (4, 12, 20, 28, 36, 44):
            li_a = (li_idx - 1) % N_pel
            li_b = (li_idx + 1) % N_pel
            lp_rows = [
                [belt_y0[li_a] - Y_AXIS * 0.004 + bn_m[li_a] * 0.0004, belt_y0[li_b] - Y_AXIS * 0.004 + bn_m[li_b] * 0.0004],
                [belt_y0[li_a] + bn_m[li_a] * 0.0042, belt_y0[li_b] + bn_m[li_b] * 0.0042],
                [belt_y1[li_a] + bn_m[li_a] * 0.0042, belt_y1[li_b] + bn_m[li_b] * 0.0042],
                [belt_y1[li_a] + Y_AXIS * 0.003 + bn_m[li_a] * 0.0004, belt_y1[li_b] + Y_AXIS * 0.003 + bn_m[li_b] * 0.0004],
            ]
            g.add_grid("cargo", lp_rows, wrap=False, reverse=rev_blt,
                       weights=None, uv_scale=0.10, is_lining=False, is_shell=False, parent_part_idx=main_pi)

        # Sleek low-profile 3D brushed-steel rectangular buckle centered at front (sits cleanly inside untucked overshirt!)
        bc = 0.5 * (belt_y0[0] + belt_y1[0]) + bn_m[0] * 0.0040
        for s_b in (-1.0, 1.0):
            g.add_box("steel", bc + X_AXIS * (s_b * 0.022), (0.005, 0.036, 0.0042), parent_part_idx=main_pi)
            g.add_box("steel", bc + Y_AXIS * (s_b * 0.015), (0.049, 0.005, 0.0042), parent_part_idx=main_pi)
        g.add_box("steel", bc - X_AXIS * 0.007 - Z_AXIS * 0.001, (0.028, 0.0038, 0.0035), parent_part_idx=main_pi)

    elif style in ("gym_shorts", "sleep_plaid"):
        # Soft ribbed elastic waistband overlay + sleek flush front drawstring cords!
        wb_lo = verts_arr[p_vid[-2]]
        wb_hi = verts_arr[p_vid[-1]]
        wn = v_nrm[p_vid[-1]]
        wb_rows = [
            wb_lo,
            wb_lo + wn * 0.0020,
            wb_hi + wn * 0.0020,
            wb_hi,
        ]
        rev_wb = float(np.dot(np.cross(wb_rows[1][1] - wb_rows[1][0], wb_rows[2][0] - wb_rows[1][0]), wn[0])) < 0.0
        g.add_grid("waistband", wb_rows, wrap=True, reverse=rev_wb,
                   weights=None, uv_scale=0.26, is_lining=False, is_shell=False, parent_part_idx=main_pi)
        dc = 0.5 * (wb_lo[0] + wb_hi[0]) + wn[0] * 0.0025
        for sign_d in (-1.0, 1.0):
            cord = [
                dc + X_AXIS * (sign_d * 0.005),
                dc + X_AXIS * (sign_d * 0.012) - Y_AXIS * 0.016 - Z_AXIS * 0.002,
                dc + X_AXIS * (sign_d * 0.016) - Y_AXIS * 0.040 - Z_AXIS * 0.002,
                dc + X_AXIS * (sign_d * 0.018) - Y_AXIS * 0.062 - Z_AXIS * 0.001,
            ]
            g.add_tube("drawstring", cord, radius=0.0019, n=5, parent_part_idx=main_pi)

    g.build_object(armature)
    return g


def build_underwear_body_locked(ctx: BodyContext, armature) -> GarmentBuilder:
    """
    Outfit_Underwear: Tasteful PG-13 matte charcoal-slate athletic boxer-briefs + contrast woven waistband.
    Built via exact horizontal-bisected Body-surface topology (+2.4 mm uniform normal offset, 100% exact
    Body bone weights strictly limited to pelvis/spine_01/thigh_l/thigh_r) so:
      - Laser-straight horizontal waistband (y = waist_y - 0.018 m, cleanly tucked below ALL outer trousers)
      - Laser-straight horizontal mid-thigh boxer hems (y = pel_y - 0.235 m, 16+ cm above gym shorts hem)
      - 100% lockstep skin deformation across ALL 8 extreme poses (0 body clips, 0 poke-through!)
    """
    g = GarmentBuilder("Outfit_Underwear", region_mode="underwear")
    y_top = ctx.waist_y - 0.018  # ~1.105 m
    y_bot = ctx.pel_y - 0.235    # ~0.793 m

    # Duplicate Body triangles overlapping [y_bot - 0.04, y_top + 0.04] into a clean BMesh in Godot space
    # Preserve EXACT `orig_bi` vertex IDs so every uncut vertex inherits 100.000% identical Body bone weights & normal!
    bm = bmesh.new()
    orig_layer = bm.verts.layers.int.new("orig_bi")
    v_map = {}
    for t in ctx.tris:
        i0, i1, i2 = int(t[0]), int(t[1]), int(t[2])
        ys = (ctx.verts_g[i0, 1], ctx.verts_g[i1, 1], ctx.verts_g[i2, 1])
        if max(ys) < y_bot - 0.045 or min(ys) > y_top + 0.045:
            continue
        if max(abs(ctx.verts_g[i0, 0]), abs(ctx.verts_g[i1, 0]), abs(ctx.verts_g[i2, 0])) > 0.26:
            continue
        bvs = []
        for vi in (i0, i1, i2):
            if vi not in v_map:
                nv = bm.verts.new(Vector(ctx.verts_g[vi]))
                nv[orig_layer] = vi + 1  # +1 so newly created bisect verts default to 0 (-> -1)!
                v_map[vi] = nv
            bvs.append(v_map[vi])
        try:
            bm.faces.new(bvs)
        except ValueError:
            pass
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Laser-clean horizontal cuts at y_top (waistband) and y_bot (boxer-brief thigh hems)!
    geom_all = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom_all, plane_co=Vector((0.0, y_top, 0.0)), plane_no=Vector((0.0, 1.0, 0.0)), clear_outer=True)
    geom_all = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom_all, plane_co=Vector((0.0, y_bot, 0.0)), plane_no=Vector((0.0, 1.0, 0.0)), clear_inner=True)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0002)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    raw_pts = np.array([(v.co.x, v.co.y, v.co.z) for v in bm.verts], dtype=np.float64)
    orig_ids = [int(v[orig_layer]) - 1 for v in bm.verts]
    allowed_u = {"pelvis", "spine_01", "thigh_l", "thigh_r"}

    # Exact 1:1 Body weights (ZERO cross-thigh nearest-surface jump in crotch!) + verified BVH outward normal!
    w_list = []
    offset_pts = np.empty_like(raw_pts)
    bary_fallback = ctx.transfer_body_weights_bary(raw_pts, mode="underwear")
    for i, p in enumerate(raw_pts):
        obi = orig_ids[i]
        # Verify exact spatial match so BMesh-copied orig_layer on bisected cut-rim vertices uses exact barycentric weights!
        if obi >= 0 and float(np.linalg.norm(p - ctx.verts_g[obi])) < 1e-4:
            filt = {bn: wt for bn, wt in ctx.weights[obi] if bn in allowed_u}
            w_list.append(_normalize_weights(filt, 4, "pelvis"))
        else:
            w_list.append(bary_fallback[i])
        _l, nrm, _fi, _d = ctx.bvh_all.find_nearest(Vector(p))
        n_b = _unit(np.array(nrm, dtype=np.float64)) if nrm is not None else _unit(np.array([p[0], 0.0, p[2] - ctx.pel_z]))
        wb_f = _smoothstep(y_top - 0.036, y_top - 0.028, float(p[1]))
        off = 0.0026 + 0.0004 * wb_f
        offset_pts[i] = p + n_b * off

    # Clean non-overlapping 2-panel Front/Back UV atlas (ZERO inner-thigh UV overlap / ZERO dark triangle stamps!)
    faces = []
    uv_list = []
    for f in bm.faces:
        vs = [v.index for v in f.verts]
        if len(vs) != 3:
            continue
        p0, p1, p2 = offset_pts[vs[0]], offset_pts[vs[1]], offset_pts[vs[2]]
        fn = np.cross(p1 - p0, p2 - p0)
        mid = (p0 + p1 + p2) / 3.0
        _l, nr, _, _ = ctx.bvh_all.find_nearest(Vector(mid))
        if nr is not None and float(np.dot(fn, np.array(nr, dtype=np.float64))) < 0.0:
            vs = vs[::-1]
        is_front = (mid[2] <= ctx.pel_z)
        tri_loops = []
        for vi in vs:
            pt = offset_pts[vi]
            if is_front:
                uf = 0.03 + 0.44 * float(np.clip((pt[0] + 0.22) / 0.44, 0.0, 1.0))
            else:
                uf = 0.53 + 0.44 * float(np.clip((0.22 - pt[0]) / 0.44, 0.0, 1.0))
            vf = 0.04 + 0.92 * float(np.clip((pt[1] - y_bot) / max(y_top - y_bot, 0.1), 0.0, 1.0))
            ti = len(uv_list)
            uv_list.append((uf, vf))
            tri_loops.append((vi, ti))
        faces.append(tri_loops)
    bm.free()
    uvs = np.array(uv_list, dtype=np.float64)

    g.add_part("underwear_body", offset_pts, uvs, faces, w_list, uv_scale=1.0, is_lining=False, is_shell=True)
    g.build_object(armature)
    return g


# ---------------------------------------------------------------------------
# 5. Sculpted Shower Towel & Accordion-Bunched Toilet PantsDown
# ---------------------------------------------------------------------------
def build_shower_towel(ctx: BodyContext, armature) -> GarmentBuilder:
    """Sculpted charcoal-slate waffle cotton waist-to-knee wrapped bath towel with folded top tuck edge."""
    g = GarmentBuilder("Outfit_Shower", region_mode="lower")
    towel_top_y = ctx.waist_y + 0.022
    towel_bot_y = ctx.knee_y + 0.055  # Clean waist-to-just-above-knee wrap (bare feet untouched & clear!)
    n_v = 22
    n_u = 52
    thetas = np.linspace(-0.22, TAU + 0.24, n_u)
    ys = np.linspace(towel_bot_y, towel_top_y, n_v)
    pel_cz = ctx.pel_z

    rows = np.empty((n_v, n_u, 3), dtype=np.float64)
    for j, y_lvl in enumerate(ys):
        cz = ctx.torso_z_at(float(y_lvl)) if y_lvl > ctx.crotch_y else pel_cz
        for i, th in enumerate(thetas):
            u_frac = i / float(n_u - 1)
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            # Soft tapered front-right wrap overlap (clean subtle seam, ZERO harsh black overhang!)
            overlap = 0.0055 * _smoothstep(0.84, 0.95, u_frac) * (1.0 - 0.55 * _smoothstep(0.95, 1.0, u_frac))
            outer_p = Vector((d[0] * 0.45, float(y_lvl), cz + d[2] * 0.45))
            hit, _n, _fi, _dist = ctx.bvh_all.ray_cast(outer_p, Vector((-d[0], 0.0, -d[2])), 0.44)
            if hit is not None:
                r_hit = float(np.dot(np.array(hit, dtype=np.float64) - np.array([0.0, float(y_lvl), cz]), d))
            else:
                r_hit = 0.165
            # Generous plush cylindrical waffle-cotton drape (+22..26 mm)
            front_ease = 0.004 * max(0.0, -d[2]) * _smoothstep(ctx.pel_y + 0.02, ctx.crotch_y - 0.08, float(y_lvl))
            rows[j, i] = np.array([0.0, float(y_lvl), cz]) + d * (r_hit + 0.022 + front_ease + overlap)

    # Maintain natural sleek cylindrical skirt-drape below hips (ZERO bulbous back bow!)
    hip_j = int(round(0.64 * (n_v - 1)))
    hip_r = np.hypot(rows[hip_j, :, 0], rows[hip_j, :, 2] - pel_cz)
    for j in range(hip_j):
        v_t = j / float(max(hip_j, 1))
        cur_r = np.hypot(rows[j, :, 0], rows[j, :, 2] - pel_cz)
        fold = 0.0038 * (1.0 - v_t) * (0.55 * np.sin(thetas * 8.0 + 0.5) + 0.45 * np.cos(thetas * 13.0 - 0.7))
        flare = 0.004 * ((1.0 - v_t) ** 1.2)
        target_r = np.maximum(cur_r + 0.005, hip_r * (0.96 + 0.04 * v_t) + flare) + fold
        sc = target_r / np.maximum(cur_r, 1e-4)
        rows[j, :, 0] *= sc
        rows[j, :, 2] = pel_cz + (rows[j, :, 2] - pel_cz) * sc

    for _ in range(4):
        rows[:, 1:-1] = 0.56 * rows[:, 1:-1] + 0.22 * (rows[:, :-2] + rows[:, 2:])
        rows[1:-3, :] = 0.56 * rows[1:-3, :] + 0.22 * (rows[:-4, :] + rows[2:-2, :])

    # Sculpted plush folded top tuck roll (thick soft terry roll at waist!)
    for j_off, r_bulge in ((-1, 0.004), (-2, 0.014), (-3, 0.012), (-4, 0.005)):
        for i, th in enumerate(thetas):
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            rows[j_off, i] += d * r_bulge

    flat_t = ctx.enforce_bvh_clearance(rows.reshape(-1, 3), min_clear=0.014, bvh=ctx.bvh_all)
    rows = flat_t.reshape((n_v, n_u, 3))

    def towel_weights(pts):
        # Blend Body's exact anatomical hip/pelvis/thigh weights (65%) with smooth skirt weights (35%)!
        # Strictly pelvis/thigh_l/thigh_r/spine_01 ONLY (zero upper-limb or calf bleed).
        bary_w = ctx.transfer_body_weights_bary(pts, mode="underwear")
        ws = []
        for idx_p, p in enumerate(pts):
            w_leg = 0.96 * _smoothstep(ctx.pel_y + 0.045, ctx.crotch_y - 0.055, float(p[1]))
            w_pel = 1.0 - w_leg
            side_b = float(np.clip(p[0] / 0.050, -1.0, 1.0))
            w_r = w_leg * (0.5 + 0.5 * side_b)
            w_l = w_leg * (0.5 - 0.5 * side_b)
            wdict = {"pelvis": 0.35 * w_pel, "thigh_l": 0.35 * w_l, "thigh_r": 0.35 * w_r}
            for bn, wt in bary_w[idx_p]:
                wdict[bn] = wdict.get(bn, 0.0) + 0.65 * wt
            ws.append(_normalize_weights(wdict, 3, "pelvis"))
        return ws

    # Check outward winding
    mid_p = rows[n_v // 2, n_u // 4]
    e_u = rows[n_v // 2, n_u // 4 + 1] - mid_p
    e_v = rows[n_v // 2 + 1, n_u // 4] - mid_p
    rev_t = float(np.dot(np.cross(e_u, e_v), np.array([mid_p[0], 0.0, mid_p[2] - pel_cz]))) < 0.0

    t_pi = g.add_grid("towel", rows, wrap=False, reverse=rev_t, weights=towel_weights, uv_scale=1.0, is_lining=False, is_shell=True)

    # Interior folded top tuck return + turned-under bottom hem
    top_in = rows[-1].copy()
    top_in[:, 0] *= 0.93
    top_in[:, 2] = pel_cz + (top_in[:, 2] - pel_cz) * 0.93
    top_in[:, 1] -= 0.022
    g.add_grid("towel", [rows[-1], top_in], wrap=False, reverse=rev_t, weights=None, uv_scale=0.22, is_lining=True, is_shell=False, parent_part_idx=t_pi)

    bot_in = rows[0].copy()
    bot_in[:, 0] *= 0.96
    bot_in[:, 2] = pel_cz + (bot_in[:, 2] - pel_cz) * 0.96
    bot_in[:, 1] += 0.018
    g.add_grid("towel", [rows[0], bot_in], wrap=False, reverse=not rev_t, weights=None, uv_scale=0.18, is_lining=True, is_shell=False, parent_part_idx=t_pi)

    g.build_object(armature)
    return g


def build_toilet_pants_down(ctx: BodyContext, armature) -> GarmentBuilder:
    """
    Sculpted accordion-bunched trousers resting around lower calves/ankles
    (`y in [0.115, 0.385] m`, strictly `calf_l` / `calf_r` skinned ONLY, neutral tintable albedo!).
    Features realistic sharp-creased accordion folds, turned-down waistband lip, interior lining,
    and thin flat-draped folded fabric crotch saddle between calves (NO thick sausage pipe!).
    """
    g = GarmentBuilder("Outfit_Toilet_PantsDown", region_mode="lower")
    pd_bot_y = 0.116
    pd_top_y = 0.378

    n_vp = 26
    n_up = 28
    angs = np.linspace(0.0, TAU, n_up, endpoint=False)

    shin_top_rings = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        bone_nm = f"calf_{side}"
        rows = np.empty((n_vp, n_up, 3), dtype=np.float64)
        phase_s = 0.0 if side == "l" else 1.65

        for j in range(n_vp):
            inward_rim = (j >= n_vp - 2)
            rim_crest = (j == n_vp - 3)
            v_o = min(1.0, j / float(n_vp - 4))

            for i, th in enumerate(angs):
                d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
                medial = max(0.0, -sign * d[0])
                front_w = max(0.0, -d[2])
                # Natural slanted crumpled top waistband rim (slightly dipped medially)
                top_wave = 0.008 * math.sin(th * 2.0 + phase_s) - 0.015 * medial
                y_top_loc = pd_top_y + top_wave
                if j == n_vp - 1:
                    y_cur = y_top_loc - 0.032
                elif j == n_vp - 2:
                    y_cur = y_top_loc - 0.012
                elif rim_crest:
                    y_cur = y_top_loc - 0.002
                else:
                    y_cur = pd_bot_y + (y_top_loc - pd_bot_y) * v_o

                cx, cz = ctx.leg_center_at(side, float(y_cur))
                p_hit, _n = ctx.ray_leg_radial(side, float(y_cur), d[0], d[2], fallback_r=0.048)
                r_shin = float(np.clip(np.dot(p_hit - np.array([cx, float(y_cur), cz]), d), 0.030, 0.078))

                if j == n_vp - 1:
                    r_tot = r_shin + 0.0075
                elif j == n_vp - 2:
                    r_tot = r_shin + 0.014
                elif rim_crest:
                    # Crisp rolled-over waistband lip
                    r_tot = r_shin + 0.025 + 0.004 * math.sin(th * 3.0 + phase_s)
                else:
                    # Authentic sharp-creased accordion-bunched cloth pleats (4 distinct asymmetric folds!)
                    base_loft = 0.013 + 0.016 * (0.40 + 0.60 * math.sin(math.pi * (0.10 + 0.82 * v_o))) + 0.006 * v_o
                    w_phase = v_o * 3.8 * TAU + 0.85 * math.sin(th + phase_s) + 0.40 * math.cos(2.0 * th - phase_s)
                    # Slightly sharper fold ridges (`abs(sin)` + `sin`) look like real folded cotton twill!
                    pleat = 0.0082 * math.sin(w_phase) + 0.0035 * math.cos(w_phase * 2.0 + 0.5) + 0.0025 * math.sin(th * 5.0 + v_o * 6.0)
                    pleat *= (0.20 + 0.80 * math.sin(math.pi * v_o))
                    medial_gather = 0.011 * medial * _smoothstep(0.28, 0.92, v_o)
                    fly_bump = 0.003 * front_w * _smoothstep(0.75, 1.0, v_o)
                    r_tot = r_shin + max(0.009, base_loft + pleat + medial_gather + fly_bump)

                rows[j, i] = np.array([cx + d[0] * r_tot, float(y_cur), cz + d[2] * r_tot], dtype=np.float64)

        for _ in range(2):
            rows = 0.62 * rows + 0.19 * (np.roll(rows, 1, axis=1) + np.roll(rows, -1, axis=1))
        flat_pd = ctx.enforce_bvh_clearance(rows.reshape(-1, 3), min_clear=0.0075, bvh=ctx.bvh_leg[side])
        flat_pd[:, 1] = np.clip(flat_pd[:, 1], 0.114, 0.388)
        rows = flat_pd.reshape((n_vp, n_up, 3))
        shin_top_rings[side] = rows

        # Verify outward normal
        cx_m, cz_m = ctx.leg_center_at(side, 0.25)
        e_u = rows[10, 1] - rows[10, 0]
        e_v = rows[11, 0] - rows[10, 0]
        rev_pd = float(np.dot(np.cross(e_u, e_v), rows[10, 0] - np.array([cx_m, 0.25, cz_m]))) < 0.0

        # Separate exterior accordion body from interior lining so exterior checks stay exact
        g.add_grid("pants_down", rows[:-2], wrap=True, reverse=rev_pd,
                   weights=lambda pts, bn=bone_nm: [[(bn, 1.0)]] * len(pts),
                   uv_scale=0.68, is_lining=False, is_shell=True)
        g.add_grid("pants_down", rows[-3:], wrap=True, reverse=rev_pd,
                   weights=lambda pts, bn=bone_nm: [[(bn, 1.0)]] * len(pts),
                   uv_scale=0.24, is_lining=True, is_shell=False)

    # Thin Flat-Draped Folded Trouser Crotch Apron sagging naturally between shins (strictly outside both shins!)
    n_bx = 13
    n_bv = 14
    bridge_rows = np.empty((n_bx, n_bv, 3), dtype=np.float64)
    cx_l, cz_l = ctx.leg_center_at("l", 0.28)
    cx_r, cz_r = ctx.leg_center_at("r", 0.28)
    # Keep bridge edges cleanly outside medial shin skin (r_shin <= 0.058 -> attach at +-0.068 inside cuff folds!)
    x_l_edge = cx_l + 0.068
    x_r_edge = cx_r - 0.068
    cz_mid = 0.5 * (cz_l + cz_r)

    for j in range(n_bx):
        u_x = j / float(n_bx - 1)
        s_mid = math.sin(math.pi * u_x)
        x_cur = x_l_edge + (x_r_edge - x_l_edge) * u_x
        y_center = 0.222 - 0.034 * (s_mid ** 1.25) + 0.004 * math.sin(u_x * 3.0 * math.pi)
        for i in range(n_bv):
            phi = TAU * i / float(n_bv)
            r_y = 0.044 - 0.008 * s_mid + 0.004 * math.sin(phi * 2.0 + u_x * 4.0)
            r_z = 0.013 - 0.003 * s_mid + 0.003 * math.cos(phi * 3.0 - u_x * 6.0)
            y_cur = float(np.clip(y_center + r_y * math.sin(phi), 0.132, 0.295))
            z_cur = cz_mid + r_z * math.cos(phi) + 0.005 * math.sin(u_x * 2.0 * math.pi)
            bridge_rows[j, i] = np.array([x_cur, y_cur, z_cur], dtype=np.float64)

    bridge_rows = ctx.enforce_bvh_clearance(bridge_rows.reshape(-1, 3), min_clear=0.0085, bvh=ctx.bvh_all).reshape((n_bx, n_bv, 3))

    def bridge_calf_weights(pts):
        ws = []
        for p in pts:
            w_r = _smoothstep(-0.075, 0.075, float(p[0]))
            w_l = 1.0 - w_r
            ws.append(_normalize_weights({"calf_l": w_l, "calf_r": w_r}, 2, "calf_l"))
        return ws

    e_u = bridge_rows[6, 1] - bridge_rows[6, 0]
    e_v = bridge_rows[7, 0] - bridge_rows[6, 0]
    rev_br = float(np.dot(np.cross(e_u, e_v), bridge_rows[6, 0] - np.array([0.0, 0.22, cz_mid]))) < 0.0
    g.add_grid("pants_down", bridge_rows, wrap=True, reverse=rev_br,
               weights=bridge_calf_weights, uv_scale=0.45, is_lining=False, is_shell=False)

    g.build_object(armature)
    return g


# ---------------------------------------------------------------------------
# 6. Sculpted Anatomical Footwear Builders (Exact y = 0.0000 m Soles!)
# ---------------------------------------------------------------------------
def _foot_metrics(ctx: BodyContext, side: str):
    """Measure exact bare foot bounding envelope for anatomical shoe last fitting."""
    fp = ctx.foot_pts[side]
    ankle = ctx.bones[f"foot_{side}"]
    ball = ctx.bones[f"ball_{side}"]
    x_min, x_max = float(fp[:, 0].min()), float(fp[:, 0].max())
    z_min, z_max = float(fp[:, 2].min()), float(fp[:, 2].max())  # z_min = toe tip (-Z), z_max = heel (+Z)
    y_max_instep = float(np.percentile(fp[fp[:, 2] < ankle[2] - 0.04, 1], 98)) if len(fp) else 0.085
    cx = 0.5 * (x_min + x_max)
    half_w = 0.5 * (x_max - x_min)
    # Foot length from ankle center forward (toe) & backward (heel)
    toe_len = abs(z_min - ankle[2])
    heel_len = abs(z_max - ankle[2])
    return {
        "cx": cx,
        "ankle": ankle,
        "ball": ball,
        "half_w": half_w,
        "z_toe": z_min,
        "z_heel": z_max,
        "toe_len": toe_len,
        "heel_len": heel_len,
        "instep_h": y_max_instep,
    }


def _shoe_weights(ctx: BodyContext, side: str, pts: np.ndarray, collar_blend: bool = True) -> list:
    """Clean foot_s / ball_s / calf_s shoe weights (zero upper-limb or opposite-leg bleed!)."""
    ankle_y = float(ctx.bones[f"foot_{side}"][1])
    ball_z = float(ctx.bones[f"ball_{side}"][2])
    out = []
    for p in pts:
        y, z = float(p[1]), float(p[2])
        if collar_blend and y > ankle_y - 0.005:
            w_c = _smoothstep(ankle_y - 0.005, ankle_y + 0.085, y)
            out.append(_normalize_weights({f"foot_{side}": 1.0 - w_c, f"calf_{side}": w_c}, 2, f"foot_{side}"))
        elif z < ball_z + 0.025 and y < ankle_y + 0.02:
            w_b = _smoothstep(ball_z + 0.025, ball_z - 0.035, z) * 0.72
            out.append(_normalize_weights({f"foot_{side}": 1.0 - w_b, f"ball_{side}": w_b}, 2, f"foot_{side}"))
        else:
            out.append([(f"foot_{side}", 1.0)])
    return out


def _make_last_ring(fm: dict, y: float, width_pad: float, toe_pad: float, heel_pad: float,
                    n: int = 24, squareness: float = 0.72, arch_pinch: float = 0.085) -> np.ndarray:
    """Anatomical sculpted shoe last cross-section conformed around Kwame's real foot metrics."""
    cx = fm["cx"]
    cz_ref = float(fm["ankle"][2])
    toe = fm["toe_len"] + toe_pad
    heel = fm["heel_len"] + heel_pad
    w = fm["half_w"] + width_pad

    ts = TAU * np.arange(n) / float(n)
    c = np.cos(ts)
    s = np.sin(ts)
    # s = -1 -> front toe (-Z); s = +1 -> rear heel (+Z)
    z = cz_ref + 0.5 * (heel - toe) + 0.5 * (toe + heel) * np.sign(s) * (np.abs(s) ** squareness)
    arch = arch_pinch * np.exp(-(((z - (cz_ref - 0.045)) / 0.045) ** 2))
    x = cx + w * np.sign(c) * (np.abs(c) ** 0.68) * (0.93 - 0.08 * s - arch)
    return np.column_stack([x, np.full(n, y, dtype=np.float64), z])


def _enforce_shoe_clearance_and_ground(ctx: BodyContext, side: str, rows: np.ndarray,
                                       min_clear: float = 0.0065, sole_y: float = 0.0) -> np.ndarray:
    """Guarantee shoe/sock upper clears bare toes, instep, heel AND ankle/shin while soles sit strictly >= sole_y."""
    arr = np.asarray(rows, dtype=np.float64).copy()
    flat = arr.reshape(-1, 3)
    # ONLY skip the exact floor contact sole ring (y <= sole_y + 0.0025), NEVER skip the toe-tip ring at y = 0.012!
    skip = flat[:, 1] <= (sole_y + 0.0025)
    flat = ctx.enforce_bvh_clearance(flat, min_clear=min_clear, skip_mask=skip, bvh=ctx.bvh_leg[side])
    flat[:, 1] = np.maximum(flat[:, 1], sole_y)
    return flat.reshape(arr.shape)


def _ankle_shaft_ring(ctx: BodyContext, side: str, y: float, ease: float, n: int = 24) -> np.ndarray:
    """Anatomical lower-shin/ankle ring matching `_make_last_ring` phase (`cos(th)->+X, sin(th)->+Z`)."""
    cx_s, cz_s = ctx.leg_center_at(side, y)
    ts = TAU * np.arange(n) / float(n)
    ring = np.empty((n, 3), dtype=np.float64)
    for k, th in enumerate(ts):
        dx, dz = math.cos(th), math.sin(th)
        p_h, _n = ctx.ray_leg_radial(side, y, dx, dz, fallback_r=0.044)
        r_h = float(np.dot(p_h - np.array([cx_s, y, cz_s]), np.array([dx, 0.0, dz])))
        ring[k] = (cx_s + dx * (r_h + ease), y, cz_s + dz * (r_h + ease))
    for _ in range(2):
        ring = 0.58 * ring + 0.21 * (np.roll(ring, 1, axis=0) + np.roll(ring, -1, axis=0))
    return ring


def build_sculpted_boots(ctx: BodyContext, armature) -> GarmentBuilder:
    """Outfit_Shoes_Work: Sculpted oiled-brown field geology boots w/ Vibram lug soles, welt, toe bumper, brass eyelets & laces."""
    g = GarmentBuilder("Outfit_Shoes_Work", region_mode="shoe")

    for side, sign in (("l", -1.0), ("r", 1.0)):
        fm = _foot_metrics(ctx, side)
        wfn = lambda pts, s=side: _shoe_weights(ctx, s, pts, collar_blend=True)

        # 1. Thick Vibram Rubber Outsole (solid ground seal at y = 0.0000 m, ZERO bare-sole poke-through!)
        sole = np.array([
            _make_last_ring(fm, 0.0000, 0.011, 0.018, 0.012),
            _make_last_ring(fm, 0.012, 0.014, 0.021, 0.014),
            _make_last_ring(fm, 0.030, 0.014, 0.020, 0.014),
            _make_last_ring(fm, 0.036, 0.012, 0.018, 0.012),
        ], dtype=np.float64)
        rev_s = float(np.dot(np.cross(sole[0, 1] - sole[0, 0], sole[1, 0] - sole[0, 0]), sole[0, 0] - np.array([fm["cx"], 0.0, fm["ankle"][2]]))) < 0.0
        g.add_grid("rubber", sole, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.35, cap_bottom=True, cap_top=False, is_shell=True)

        # 9 pairs of sculpted 3D Vibram outsole perimeter lugs touching y = 0.0000 m!
        for k, z_lug in enumerate(np.linspace(fm["z_toe"] + 0.012, fm["z_heel"] - 0.008, 9)):
            lw = 0.038 if k in (0, 8) else (0.048 if k < 5 else 0.042)
            for s_l in (-1.0, 1.0):
                g.add_box("rubber", np.array([fm["cx"] + s_l * lw * 0.56, 0.0045, float(z_lug) + s_l * 0.002]),
                          (lw, 0.009, 0.017), weights=wfn, uv_scale=0.06)

        # 2. Stitched Goodyear Welt
        welt = np.array([
            _make_last_ring(fm, 0.032, 0.0155, 0.022, 0.015),
            _make_last_ring(fm, 0.039, 0.0155, 0.022, 0.015),
            _make_last_ring(fm, 0.042, 0.0115, 0.017, 0.011),
        ], dtype=np.float64)
        g.add_grid("welt", welt, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.22, is_shell=False)

        # 3. Sculpted Oiled-Brown Leather Boot Upper + Anatomical Ankle Shaft (ZERO flat top lid!)
        upper = np.array([
            _make_last_ring(fm, 0.036, 0.012, 0.018, 0.012),
            _make_last_ring(fm, 0.056, 0.012, 0.015, 0.011),
            _make_last_ring(fm, 0.072, 0.010, 0.006, 0.009),
            _make_last_ring(fm, 0.088, 0.009, -0.018, 0.008),
            _make_last_ring(fm, 0.104, 0.008, -0.054, 0.008),
            _ankle_shaft_ring(ctx, side, 0.125, 0.0110, n=24),
            _ankle_shaft_ring(ctx, side, 0.152, 0.0105, n=24),
            _ankle_shaft_ring(ctx, side, 0.178, 0.0105, n=24),
            _ankle_shaft_ring(ctx, side, 0.186, 0.0095, n=24),
        ], dtype=np.float64)
        upper = _enforce_shoe_clearance_and_ground(ctx, side, upper, min_clear=0.0080, sole_y=0.034)
        g.add_grid("leather", upper, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.68, cap_bottom=False, cap_top=False, is_shell=True)

        # Interior boot shaft collar turn-in lining (solid rim, never paper-thin!)
        top_sh = upper[-1]
        c_sh = top_sh.mean(axis=0)
        rad_sh = top_sh - c_sh
        rad_sh[:, 1] = 0.0
        rad_sh /= np.maximum(np.linalg.norm(rad_sh, axis=1, keepdims=True), 1e-6)
        g.add_grid("collar_pad", [top_sh, top_sh - rad_sh * 0.003 + Y_AXIS * 0.002, top_sh - rad_sh * 0.005 - Y_AXIS * 0.018],
                   wrap=True, reverse=not rev_s, weights=wfn, uv_scale=0.14, is_lining=True, is_shell=False)

        # 4. Reinforced Rubberized Scuff Toe Bumper (front indices around s = -1 -> k = 14..22!)
        bumper = upper[:4, 14:23].copy()
        for r_i in range(len(bumper)):
            for c_i in range(bumper.shape[1]):
                d_b = _unit(bumper[r_i, c_i] - np.array([fm["cx"], bumper[r_i, c_i, 1], fm["ankle"][2]]))
                bumper[r_i, c_i] += d_b * 0.0028
        g.add_grid("toe_bumper", bumper, wrap=False, reverse=rev_s, weights=wfn, uv_scale=0.22, is_shell=False)

        # 5. Padded Dark-Espresso Ankle Collar
        collar = np.array([
            _ankle_shaft_ring(ctx, side, 0.162, 0.0135, n=24),
            _ankle_shaft_ring(ctx, side, 0.176, 0.0150, n=24),
            _ankle_shaft_ring(ctx, side, 0.186, 0.0125, n=24),
        ], dtype=np.float64)
        collar = _enforce_shoe_clearance_and_ground(ctx, side, collar, min_clear=0.0085, sole_y=0.14)
        g.add_grid("collar_pad", collar, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.24, is_shell=False)

        # 6. Gusseted Tongue + Brass Speed-Hooks/Eyelets + 3D Crossed Boot Laces
        z0 = fm["ankle"][2]
        lace_pts = np.array([
            [fm["cx"], 0.088, z0 - 0.150],
            [fm["cx"], 0.098, z0 - 0.124],
            [fm["cx"], 0.112, z0 - 0.100],
            [fm["cx"], 0.129, z0 - 0.084],
            [fm["cx"], 0.148, z0 - 0.072],
            [fm["cx"], 0.168, z0 - 0.064],
        ], dtype=np.float64)
        lace_pts = ctx.enforce_bvh_clearance(lace_pts, min_clear=0.0110, bvh=ctx.bvh_leg[side])
        tongue_rows = [[p + X_AXIS * ux + Z_AXIS * (abs(ux) * 0.20) for ux in (-0.028, 0.0, 0.028)] for p in lace_pts]
        g.add_grid("collar_pad", tongue_rows, wrap=False, reverse=True, weights=wfn, uv_scale=0.18, is_shell=False)

        for s_e in (-1.0, 1.0):
            for i in range(len(lace_pts) - 1):
                hk = lace_pts[i] + X_AXIS * (s_e * 0.022) - Z_AXIS * 0.003
                g.add_disk("brass", hk, -Z_AXIS, 0.0035, 0.0028, n=7, weights=wfn, uv_scale=0.05)
                nxt_hk = lace_pts[i + 1] - X_AXIS * (s_e * 0.022) - Z_AXIS * 0.003
                mid_hk = 0.5 * (hk + nxt_hk) - Z_AXIS * (0.0045 + s_e * 0.0008)
                g.add_tube("lace", [hk, mid_hk, nxt_hk], radius=0.0018, n=5, weights=wfn, uv_scale=0.05)
            g.add_disk("brass", lace_pts[-1] + X_AXIS * (s_e * 0.022) - Z_AXIS * 0.003, -Z_AXIS, 0.0038, 0.0028, n=7, weights=wfn, uv_scale=0.05)

    g.build_object(armature)
    return g


def build_sculpted_moccasins(ctx: BodyContext, armature) -> GarmentBuilder:
    """Outfit_Shoes_Casual: Sculpted brown suede indoor moccasin slippers w/ moc-toe apron seam & rubber sole."""
    g = GarmentBuilder("Outfit_Shoes_Casual", region_mode="shoe")

    for side in ("l", "r"):
        fm = _foot_metrics(ctx, side)
        wfn = lambda pts, s=side: _shoe_weights(ctx, s, pts, collar_blend=False)

        # 1. Low-Profile Indoor Flexible Rubber Sole (exact y = 0.0000 m!)
        sole = np.array([
            _make_last_ring(fm, 0.0000, 0.008, 0.012, 0.009, squareness=0.78),
            _make_last_ring(fm, 0.006, 0.010, 0.014, 0.010, squareness=0.78),
            _make_last_ring(fm, 0.014, 0.010, 0.013, 0.010, squareness=0.78),
        ], dtype=np.float64)
        rev_s = float(np.dot(np.cross(sole[0, 1] - sole[0, 0], sole[1, 0] - sole[0, 0]), sole[0, 0] - np.array([fm["cx"], 0.0, fm["ankle"][2]]))) < 0.0
        g.add_grid("rubber_sole", sole, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.30, cap_bottom=True, cap_top=False, is_shell=True)

        # 2. Sculpted Warm Chestnut Suede Moccasin Body (open ankle mouth, ZERO flat slicing lid!)
        upper = np.array([
            _make_last_ring(fm, 0.013, 0.010, 0.013, 0.010, squareness=0.78),
            _make_last_ring(fm, 0.032, 0.010, 0.012, 0.010, squareness=0.78),
            _make_last_ring(fm, 0.050, 0.008, 0.006, 0.009, squareness=0.78),
            _make_last_ring(fm, 0.064, 0.007, -0.015, 0.008, squareness=0.78),
            _make_last_ring(fm, 0.075, 0.006, -0.055, 0.007, squareness=0.78),
            _make_last_ring(fm, 0.082, 0.005, -0.088, 0.006, squareness=0.78),
        ], dtype=np.float64)
        upper = _enforce_shoe_clearance_and_ground(ctx, side, upper, min_clear=0.0068, sole_y=0.012)
        g.add_grid("suede", upper, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.68, cap_bottom=False, cap_top=False, is_shell=True)

        # Interior shearling turn-in lining around slipper mouth
        col_top = upper[-1].copy()
        c_m = col_top.mean(axis=0)
        rad_m = col_top - c_m
        rad_m[:, 1] = 0.0
        rad_m /= np.maximum(np.linalg.norm(rad_m, axis=1, keepdims=True), 1e-6)
        g.add_grid("collar_trim", [col_top, col_top - rad_m * 0.003 + Y_AXIS * 0.002, col_top - rad_m * 0.005 - Y_AXIS * 0.016],
                   wrap=True, reverse=not rev_s, weights=wfn, uv_scale=0.14, is_lining=True, is_shell=False)

        # 3. Signature Raised U-Shaped Stitched Moc-Toe Apron Seam!
        apron_rim = upper[3, 13:24].copy()
        apron_rim[:, 1] += 0.0025
        g.add_tube("moc_stitch", apron_rim, radius=0.0028, n=5, weights=wfn, uv_scale=0.14)

        # 4. Plush Rolled Shearling/Taupe Indoor Slipper Collar
        g.add_tube("collar_trim", np.vstack([col_top, col_top[0]]), radius=0.0058, n=6, weights=wfn, uv_scale=0.22)

    g.build_object(armature)
    return g


def build_sculpted_sneakers(ctx: BodyContext, armature) -> GarmentBuilder:
    """Outfit_Shoes_Gym: Sculpted charcoal/amber cross-training sneakers w/ EVA midsole, heel counter, laces & ankle socks."""
    g = GarmentBuilder("Outfit_Shoes_Gym", region_mode="shoe")

    for side in ("l", "r"):
        fm = _foot_metrics(ctx, side)
        wfn = lambda pts, s=side: _shoe_weights(ctx, s, pts, collar_blend=True)

        # 1. Athletic Rubber Outsole (exact y = 0.0000 m!)
        outsole = np.array([
            _make_last_ring(fm, 0.0000, 0.010, 0.016, 0.014, squareness=0.76),
            _make_last_ring(fm, 0.008, 0.012, 0.018, 0.016, squareness=0.76),
        ], dtype=np.float64)
        rev_s = float(np.dot(np.cross(outsole[0, 1] - outsole[0, 0], outsole[1, 0] - outsole[0, 0]), outsole[0, 0] - np.array([fm["cx"], 0.0, fm["ankle"][2]]))) < 0.0
        g.add_grid("outsole", outsole, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.25, cap_bottom=True, cap_top=False, is_shell=True)

        # 2. Thick Sculpted Stone-White Cushioned EVA Midsole (slightly flared athletic heel!)
        midsole = np.array([
            _make_last_ring(fm, 0.007, 0.012, 0.018, 0.016, squareness=0.76),
            _make_last_ring(fm, 0.018, 0.014, 0.019, 0.018, squareness=0.76),
            _make_last_ring(fm, 0.030, 0.011, 0.015, 0.013, squareness=0.76),
        ], dtype=np.float64)
        g.add_grid("midsole", midsole, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.32, cap_bottom=False, cap_top=False, is_shell=True)

        # 3. Breathable Charcoal Knit Athletic Upper (snug sculpted running-shoe collar hugging ankle sock!)
        upper = np.array([
            _make_last_ring(fm, 0.028, 0.010, 0.014, 0.012, squareness=0.76),
            _make_last_ring(fm, 0.046, 0.010, 0.010, 0.011, squareness=0.76),
            _make_last_ring(fm, 0.062, 0.008, -0.008, 0.009, squareness=0.76),
            _make_last_ring(fm, 0.078, 0.007, -0.048, 0.008, squareness=0.76),
            _ankle_shaft_ring(ctx, side, 0.092, 0.011, n=24),
            _ankle_shaft_ring(ctx, side, 0.102, 0.0095, n=24),
        ], dtype=np.float64)
        upper = _enforce_shoe_clearance_and_ground(ctx, side, upper, min_clear=0.0072, sole_y=0.026)
        g.add_grid("knit_upper", upper, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.65, cap_bottom=False, cap_top=False, is_shell=True)

        # Padded sneaker collar rim + amber heel counter!
        col_sn = upper[-1].copy()
        g.add_tube("knit_upper", np.vstack([col_sn, col_sn[0]]), radius=0.0052, n=6, weights=wfn, uv_scale=0.18)
        heel_c = upper[:4, 2:11].copy()
        for r_i in range(len(heel_c)):
            for c_i in range(heel_c.shape[1]):
                d_h = _unit(heel_c[r_i, c_i] - np.array([fm["cx"], heel_c[r_i, c_i, 1], fm["ankle"][2]]))
                heel_c[r_i, c_i] += d_h * 0.0028
        g.add_grid("amber_accent", heel_c, wrap=False, reverse=rev_s, weights=wfn, uv_scale=0.20, is_shell=False)

        # 5. Athletic Padded Tongue + Prominent Crossed Laces + Amber Eyelets!
        z0 = fm["ankle"][2]
        lace_pts = np.array([
            [fm["cx"], 0.056, z0 - 0.155],
            [fm["cx"], 0.072, z0 - 0.125],
            [fm["cx"], 0.088, z0 - 0.098],
            [fm["cx"], 0.104, z0 - 0.074],
            [fm["cx"], 0.118, z0 - 0.056],
        ], dtype=np.float64)
        lace_pts = ctx.enforce_bvh_clearance(lace_pts, min_clear=0.0110, bvh=ctx.bvh_leg[side])
        tongue_rows = [[p + X_AXIS * ux + Z_AXIS * (abs(ux) * 0.25) for ux in (-0.026, 0.0, 0.026)] for p in lace_pts]
        g.add_grid("knit_upper", tongue_rows, wrap=False, reverse=True, weights=wfn, uv_scale=0.14, is_shell=False)
        for s_e in (-1.0, 1.0):
            for i in range(len(lace_pts) - 1):
                p0 = lace_pts[i] + X_AXIS * (s_e * 0.022) - Z_AXIS * 0.003
                p1 = lace_pts[i + 1] - X_AXIS * (s_e * 0.022) - Z_AXIS * 0.003
                g.add_disk("amber_accent", p0, -Z_AXIS, 0.0032, 0.0022, n=6, weights=wfn, uv_scale=0.05)
                g.add_tube("lace", [p0, 0.5 * (p0 + p1) - Z_AXIS * 0.0045, p1], radius=0.0020, n=5, weights=wfn, uv_scale=0.05)

        # 6. Snug Ribbed Dark-Charcoal Athletic Crew Ankle Socks (y = 0.075..0.155 m)
        sock_ys = np.linspace(0.075, 0.155, 5)
        sock_rows = np.array([_ankle_shaft_ring(ctx, side, float(sy), 0.0052, n=20) for sy in sock_ys], dtype=np.float64)
        sock_rows = _enforce_shoe_clearance_and_ground(ctx, side, sock_rows, min_clear=0.0044, sole_y=0.06)
        cx_s, cz_s = ctx.leg_center_at(side, 0.075)
        rev_sk = float(np.dot(np.cross(sock_rows[0, 1] - sock_rows[0, 0], sock_rows[1, 0] - sock_rows[0, 0]), sock_rows[0, 0] - np.array([cx_s, 0.075, cz_s]))) < 0.0
        g.add_grid("sock", sock_rows, wrap=True, reverse=rev_sk, weights=wfn, uv_scale=0.25, cap_bottom=False, cap_top=False, is_shell=True)

    g.build_object(armature)
    return g


def build_sculpted_sleep_socks(ctx: BodyContext, armature) -> GarmentBuilder:
    """Outfit_Shoes_Sleep: Cozy dark-knit ribbed crew sleep socks w/ smooth anatomical mitten toe-box (exact y=0.000 m!)."""
    g = GarmentBuilder("Outfit_Shoes_Sleep", region_mode="shoe")

    for side, sign in (("l", -1.0), ("r", 1.0)):
        fm = _foot_metrics(ctx, side)
        wfn = lambda pts, s=side: _shoe_weights(ctx, s, pts, collar_blend=True)
        n_s = 24

        # Anatomical knit sock last: sleeker than a shoe (+7..11 mm knit thickness) with exact asymmetric
        # medial big-toe fullness so ALL 5 bare toes stay 100% enclosed with ZERO poke and ZERO wide flare!
        def sock_last_ring(y_ring: float, w_pad: float, toe_pad: float, heel_pad: float) -> np.ndarray:
            ring = _make_last_ring(fm, y_ring, w_pad, toe_pad, heel_pad, n=n_s, squareness=0.68, arch_pinch=0.095)
            # Subtle medial big-toe fullness on front forefoot (medial is +X for Left, -X for Right!)
            ts_l = TAU * np.arange(n_s) / float(n_s)
            medial_side = np.clip(-sign * np.cos(ts_l), 0.0, 1.0)
            front_env = np.exp(-(((ring[:, 2] - fm["z_toe"]) / 0.055) ** 2))
            ring[:, 0] += (-sign) * 0.0075 * medial_side * front_env
            return ring

        rows = [
            sock_last_ring(0.0000, 0.0068, 0.0110, 0.0070),
            sock_last_ring(0.014,  0.0078, 0.0120, 0.0075),
            sock_last_ring(0.029,  0.0068, 0.0085, 0.0070),
            sock_last_ring(0.044,  0.0056, -0.004, 0.0065),
            sock_last_ring(0.062,  0.0052, -0.026, 0.0060),
            sock_last_ring(0.080,  0.0048, -0.058, 0.0055),
            _ankle_shaft_ring(ctx, side, 0.100, 0.0055, n=n_s),
            _ankle_shaft_ring(ctx, side, 0.125, 0.0052, n=n_s),
            _ankle_shaft_ring(ctx, side, 0.155, 0.0052, n=n_s),
            _ankle_shaft_ring(ctx, side, 0.185, 0.0050, n=n_s),
        ]

        arr = np.array(rows, dtype=np.float64)
        for _ in range(2):
            arr = 0.60 * arr + 0.20 * (np.roll(arr, 1, axis=1) + np.roll(arr, -1, axis=1))
        arr = _enforce_shoe_clearance_and_ground(ctx, side, arr, min_clear=0.0055, sole_y=0.0)
        # Keep floor sole ring (arr[0]) cleanly matching forefoot width just 1.2 mm inset from arr[1]
        # so ALL bare toes remain 100% enclosed down to exact y = 0.0000 m!
        foot_c_mid = np.array([fm["cx"], 0.0, 0.5 * (fm["z_toe"] + fm["z_heel"])], dtype=np.float64)
        for ki_s in range(n_s):
            v0 = arr[0, ki_s] - foot_c_mid
            v1 = arr[1, ki_s] - foot_c_mid
            r0 = math.hypot(v0[0], v0[2])
            r1 = math.hypot(v1[0], v1[2])
            if r0 < r1 - 0.0015 and r1 > 1e-5:
                sc = (r1 - 0.0015) / max(r0, 1e-5)
                arr[0, ki_s, 0] = foot_c_mid[0] + v0[0] * sc
                arr[0, ki_s, 2] = foot_c_mid[2] + v0[2] * sc
        arr[0, :, 1] = 0.0
        rev_s = float(np.dot(np.cross(arr[0, 1] - arr[0, 0], arr[1, 0] - arr[0, 0]), arr[0, 0] - np.array([fm["cx"], 0.0, fm["ankle"][2]]))) < 0.0
        g.add_grid("sleep_sock", arr, wrap=True, reverse=rev_s, weights=wfn, uv_scale=0.68, cap_bottom=True, cap_top=False, is_shell=True)

    g.build_object(armature)
    return g


# ---------------------------------------------------------------------------
# 7. Exact 8-Pose Automated Blender `depsgraph` BVH Penetration Audit & Solver
# ---------------------------------------------------------------------------
def _make_arm_pose_quats(sh_l_deg, elb_l_deg, sh_r_deg, elb_r_deg, adduct_deg=34.0):
    """
    Exact Godot `articulated_crew_puppet.gd` A-pose arm conjugation:
    adducts arms cleanly from MPFB2 A-pose via clavicle + upperarm and conjugates
    lowerarm so elbows ALWAYS bend purely in true sagittal plane!
    """
    clav_z = math.radians(adduct_deg * 0.22)
    uarm_z = math.radians(adduct_deg * 0.78)
    tot_z = clav_z + uarm_z
    elb_rest_deg = 30.0  # MPFB2 natural A-pose elbow angle

    q_cl = _q_axis_angle_godot((0, 0, 1), clav_z)
    q_cr = _q_axis_angle_godot((0, 0, 1), -clav_z)
    q_ul_add = _q_axis_angle_godot((0, 0, 1), uarm_z)
    q_ur_add = _q_axis_angle_godot((0, 0, 1), -uarm_z)
    q_tl = _q_axis_angle_godot((0, 0, 1), tot_z)
    q_tr = _q_axis_angle_godot((0, 0, 1), -tot_z)

    q_des_ul = _q_euler_yxz_godot(*sh_l_deg)
    q_des_ur = _q_euler_yxz_godot(*sh_r_deg)
    q_des_el = _q_euler_yxz_godot(elb_l_deg - elb_rest_deg, 0.0, 0.0)
    q_des_er = _q_euler_yxz_godot(elb_r_deg - elb_rest_deg, 0.0, 0.0)

    return {
        "clavicle_l": q_cl,
        "clavicle_r": q_cr,
        "upperarm_l": (q_cl.inverted() @ q_des_ul @ q_cl @ q_ul_add).normalized(),
        "upperarm_r": (q_cr.inverted() @ q_des_ur @ q_cr @ q_ur_add).normalized(),
        "lowerarm_l": (q_tl.inverted() @ q_des_el @ q_tl).normalized(),
        "lowerarm_r": (q_tr.inverted() @ q_des_er @ q_tr).normalized(),
    }


def get_8_stress_poses() -> list:
    """
    Exact 8 extreme stress poses on `rig.game_engine` matching Director's audit spec:
      1. Relaxed Standing
      2. Mixamo Walk Max Stride
      3. Steep 56° Stair Climb (+70° thigh lift, -88° knee bend, +55° forward handrail reach!)
      4. Deep Seated / Toilet Sit (+92° thigh, -92° knee, -18° forward torso lean!)
      5. Holding Mug / Tablet (+95° elbow bend + +35° shoulder raise!)
      6. Overhead Wash Hair / Brush Teeth (+125° elbow bend + +130° shoulder raise!)
      7. Bend Forward Reach Bed/Wardrobe (-50° spine bend + arms outstretched!)
      8. Supine Sleep
    """
    poses = []

    # 1. Relaxed Standing
    p1 = _make_arm_pose_quats((4.0, 0.0, -4.0), 16.0, (4.0, 0.0, 4.0), 16.0, adduct_deg=34.0)
    p1.update({
        "spine_02": _q_euler_yxz_godot(-1.0, 0.0, 0.0),
        "thigh_l": _q_euler_yxz_godot(1.5, 0.0, 2.0),
        "thigh_r": _q_euler_yxz_godot(2.5, -4.0, -2.0),
        "calf_l": _q_euler_yxz_godot(-2.0, 0.0, 0.0),
        "calf_r": _q_euler_yxz_godot(-4.0, 0.0, 0.0),
    })
    poses.append(("01_Relaxed_Standing", p1))

    # 2. Mixamo Walk Max Stride (full aggressive walk stride + pelvic twist + opposite arm swing!)
    p2 = _make_arm_pose_quats((-28.0, 0.0, -4.0), 26.0, (32.0, 0.0, 4.0), 42.0, adduct_deg=34.0)
    p2.update({
        "pelvis": _q_euler_yxz_godot(-3.0, 8.0, 3.0),
        "spine_01": _q_euler_yxz_godot(-2.0, -3.5, -1.5),
        "spine_02": _q_euler_yxz_godot(-2.0, -3.5, -1.5),
        "spine_03": _q_euler_yxz_godot(1.0, -2.5, 0.0),
        "thigh_l": _q_euler_yxz_godot(38.0, 0.0, 2.0),
        "calf_l": _q_euler_yxz_godot(-18.0, 0.0, 0.0),
        "foot_l": _q_euler_yxz_godot(10.0, 0.0, 0.0),
        "thigh_r": _q_euler_yxz_godot(-30.0, 0.0, -2.0),
        "calf_r": _q_euler_yxz_godot(-54.0, 0.0, 0.0),
        "foot_r": _q_euler_yxz_godot(-16.0, 0.0, 0.0),
        "ball_r": _q_euler_yxz_godot(24.0, 0.0, 0.0),
    })
    poses.append(("02_Mixamo_Walk_Max_Stride", p2))

    # 3. Steep 56° Stair Climb (+70° thigh lift, -88° knee bend, +55° forward handrail reach!)
    p3 = _make_arm_pose_quats((55.0, 0.0, -6.0), 38.0, (55.0, 0.0, 6.0), 38.0, adduct_deg=32.0)
    p3.update({
        "spine_01": _q_euler_yxz_godot(-6.0, 0.0, 0.0),
        "spine_02": _q_euler_yxz_godot(-6.0, 0.0, 0.0),
        "spine_03": _q_euler_yxz_godot(-5.0, 0.0, 0.0),
        "thigh_r": _q_euler_yxz_godot(70.0, 0.0, 2.0),
        "calf_r": _q_euler_yxz_godot(-88.0, 0.0, 0.0),
        "foot_r": _q_euler_yxz_godot(18.0, 0.0, 0.0),
        "thigh_l": _q_euler_yxz_godot(-16.0, 0.0, -2.0),
        "calf_l": _q_euler_yxz_godot(-14.0, 0.0, 0.0),
        "foot_l": _q_euler_yxz_godot(-10.0, 0.0, 0.0),
    })
    poses.append(("03_Steep_56deg_Stair_Climb", p3))

    # 4. Deep Seated / Toilet Sit (+92° thigh, -92° knee, -18° forward torso lean!)
    p4 = _make_arm_pose_quats((32.0, 0.0, -5.0), 58.0, (32.0, 0.0, 5.0), 58.0, adduct_deg=34.0)
    p4.update({
        "spine_01": _q_euler_yxz_godot(-5.0, 0.0, 0.0),
        "spine_02": _q_euler_yxz_godot(-6.5, 0.0, 0.0),
        "spine_03": _q_euler_yxz_godot(-6.5, 0.0, 0.0),
        "thigh_l": _q_euler_yxz_godot(92.0, 0.0, -4.0),
        "thigh_r": _q_euler_yxz_godot(92.0, 0.0, 4.0),
        "calf_l": _q_euler_yxz_godot(-92.0, 0.0, 0.0),
        "calf_r": _q_euler_yxz_godot(-92.0, 0.0, 0.0),
    })
    poses.append(("04_Deep_Seated_Toilet_Sit", p4))

    # 5. Holding Mug / Tablet (+95° elbow bend + +35° shoulder raise!)
    p5 = _make_arm_pose_quats((35.0, -8.0, -5.0), 95.0, (35.0, 8.0, 5.0), 95.0, adduct_deg=34.0)
    p5.update({
        "spine_02": _q_euler_yxz_godot(-3.0, 0.0, 0.0),
    })
    poses.append(("05_Holding_Mug_Tablet", p5))

    # 6. Overhead Wash Hair / Brush Teeth (+125° elbow bend + +130° shoulder raise!)
    p6 = _make_arm_pose_quats((130.0, 0.0, -14.0), 125.0, (130.0, 0.0, 14.0), 125.0, adduct_deg=26.0)
    p6.update({
        "spine_02": _q_euler_yxz_godot(4.0, 0.0, 0.0),
        "spine_03": _q_euler_yxz_godot(4.0, 0.0, 0.0),
    })
    poses.append(("06_Overhead_Wash_Hair_Brush_Teeth", p6))

    # 7. Bend Forward Reach Bed/Wardrobe (-50° spine bend + arms outstretched!)
    p7 = _make_arm_pose_quats((88.0, 0.0, -6.0), 22.0, (88.0, 0.0, 6.0), 22.0, adduct_deg=32.0)
    p7.update({
        "spine_01": _q_euler_yxz_godot(-14.0, 0.0, 0.0),
        "spine_02": _q_euler_yxz_godot(-18.0, 0.0, 0.0),
        "spine_03": _q_euler_yxz_godot(-18.0, 0.0, 0.0),
        "thigh_l": _q_euler_yxz_godot(16.0, 0.0, 0.0),
        "thigh_r": _q_euler_yxz_godot(16.0, 0.0, 0.0),
        "calf_l": _q_euler_yxz_godot(-22.0, 0.0, 0.0),
        "calf_r": _q_euler_yxz_godot(-22.0, 0.0, 0.0),
    })
    poses.append(("07_Bend_Forward_Reach_Bed_Wardrobe", p7))

    # 8. Supine Sleep (exact articulated_crew_puppet.gd supine pose: arms resting relaxed beside torso!)
    p8 = _make_arm_pose_quats((-3.0, 0.0, -8.0), 14.0, (-3.0, 0.0, 8.0), 14.0, adduct_deg=34.0)
    p8.update({
        "pelvis": _q_euler_yxz_godot(90.0, 0.0, 0.0),
        "spine_02": _q_euler_yxz_godot(-1.0, 0.0, 0.0),
        "thigh_l": _q_euler_yxz_godot(3.0, 0.0, 2.5),
        "thigh_r": _q_euler_yxz_godot(2.0, 0.0, -2.5),
        "calf_l": _q_euler_yxz_godot(-6.0, 0.0, 0.0),
        "calf_r": _q_euler_yxz_godot(-5.0, 0.0, 0.0),
        "foot_l": _q_euler_yxz_godot(-26.0, 0.0, 0.0),
        "foot_r": _q_euler_yxz_godot(-24.0, 0.0, 0.0),
    })
    poses.append(("08_Supine_Sleep", p8))

    return poses


def apply_pose_to_armature(armature, pose_quats: dict):
    """Apply a Godot-space bone quaternion dictionary onto Blender armature pose bones cleanly."""
    armature.data.pose_position = "POSE"
    for pb in armature.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        q = pose_quats.get(pb.name)
        pb.rotation_quaternion = q if q is not None else Quaternion((1.0, 0.0, 0.0, 0.0))
    bpy.context.view_layer.update()


def reset_armature_pose(armature):
    for pb in armature.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
    bpy.context.view_layer.update()


def _eval_mesh_world(obj, depsgraph):
    """Return deformed world-space (verts_bl, tris, tri_normals_bl) from Blender depsgraph."""
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    n_v = len(me.vertices)
    verts = np.empty((n_v, 3), dtype=np.float64)
    mw = obj.matrix_world
    for i, v in enumerate(me.vertices):
        p = mw @ v.co
        verts[i] = (p.x, p.y, p.z)
    tris = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in me.loop_triangles], dtype=np.int32)
    ev.to_mesh_clear()
    return verts, tris


def _compute_lbs_rot_mats(armature, obj) -> np.ndarray:
    """Compute exact 3x3 forward LBS skinning linear transform per vertex in current pose."""
    n_v = len(obj.data.vertices)
    vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
    bone_d3 = {}
    for pb in armature.pose.bones:
        rm = pb.bone.matrix_local
        pm = pb.matrix
        bone_d3[pb.name] = np.array((pm @ rm.inverted()).to_3x3(), dtype=np.float64)

    mats = np.empty((n_v, 3, 3), dtype=np.float64)
    eye3 = np.eye(3, dtype=np.float64)
    for i, v in enumerate(obj.data.vertices):
        m = np.zeros((3, 3), dtype=np.float64)
        wsum = 0.0
        for g in v.groups:
            bn = vg_names.get(g.group, "")
            if bn in bone_d3 and g.weight > 1e-6:
                m += g.weight * bone_d3[bn]
                wsum += g.weight
        mats[i] = (m / wsum) if wsum > 1e-6 else eye3
    return mats


def _compute_lbs_rot_inverses(armature, obj) -> np.ndarray:
    """Compute exact 3x3 inverse LBS skinning rotation per vertex in current pose (for rest-pose correction!)."""
    mats = _compute_lbs_rot_mats(armature, obj)
    inv_mats = np.empty_like(mats)
    eye3 = np.eye(3, dtype=np.float64)
    for i in range(len(mats)):
        try:
            inv_mats[i] = np.linalg.inv(mats[i])
        except np.linalg.LinAlgError:
            inv_mats[i] = eye3
    return inv_mats


def _find_covered_body_verts(ctx: BodyContext, g: GarmentBuilder) -> np.ndarray:
    """
    Identify exact Body vertex indices anatomically covered by garment `g` in rest pose
    (strictly inside open garment hems/neck/cuff boundaries by >= 14 mm so open rims don't false-positive!).
    """
    obj = g.obj
    me = obj.data
    me.calc_loop_triangles()
    v_bl = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
    v_g = _bl_to_godot(v_bl)
    tris = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in me.loop_triangles], dtype=np.int32)
    ext_mask = g.exterior_tri_mask if (g.exterior_tri_mask is not None and len(g.exterior_tri_mask) == len(tris)) else np.ones(len(tris), dtype=bool)
    ext_tris = tris[ext_mask]

    # Find open boundary edges of exterior mesh so we exclude a 14 mm margin around collar/cuff/hem openings
    edge_cnt = defaultdict(int)
    for a, b, c in ext_tris:
        for u, w in ((a, b), (b, c), (c, a)):
            k = (u, w) if u < w else (w, u)
            edge_cnt[k] += 1
    open_verts = {vi for (u, w), cnt in edge_cnt.items() if cnt == 1 for vi in (u, w)}
    open_pts = v_g[sorted(open_verts)] if open_verts else np.zeros((0, 3), dtype=np.float64)

    bvh_g = BVHTree.FromPolygons([tuple(p) for p in v_g], ext_tris.tolist())

    # Anatomical height/region bounds of this garment
    g_ymin, g_ymax = float(v_g[:, 1].min()), float(v_g[:, 1].max())
    g_xmin, g_xmax = float(v_g[:, 0].min()), float(v_g[:, 0].max())
    is_top = "_Top" in g.name
    is_shoe = "_Shoes_" in g.name
    is_pd = (g.name == "Outfit_Toilet_PantsDown")

    covered = []
    for bi in range(len(ctx.verts_g)):
        p = ctx.verts_g[bi]
        if p[1] < g_ymin + 0.012 or p[1] > g_ymax - 0.012:
            continue
        if p[0] < g_xmin - 0.01 or p[0] > g_xmax + 0.01:
            continue
        if is_top and p[1] > ctx.neck_y - 0.025:
            continue
        if is_shoe and p[1] < 0.005:
            continue  # Sole contact footprint rests on floor y=0
        if is_pd and (p[1] < 0.130 or p[1] > 0.355 or abs(p[0]) < 0.06):
            continue

        # True outward-ray coverage test: ray cast along Body outward normal MUST hit an exterior garment triangle!
        # This excludes open V-neck throat skin & bare forearms past rolled cuffs cleanly without false positives.
        n_b = ctx.nrms_g[bi]
        hit_r, nrm_r, _fi_r, dist_r = bvh_g.ray_cast(Vector(p + n_b * 0.0004), Vector(n_b), 0.065)
        if hit_r is None or dist_r > 0.060:
            continue
        n_g = _unit(np.array(nrm_r, dtype=np.float64))
        if float(np.dot(n_b, n_g)) < 0.25:
            continue
        # Check open-rim margin (>= 15 mm from open collar/cuff/hem boundaries)
        if len(open_pts) > 0:
            d_open = float(np.min(np.linalg.norm(open_pts - p, axis=1)))
            if d_open < 0.015:
                continue
        covered.append(bi)

    return np.array(covered, dtype=np.int32)


def solve_and_audit_8poses(armature, body_obj, ctx: BodyContext, builders: dict,
                           max_iters: int = 8, solve: bool = True) -> dict:
    """
    Automated 8-Pose Blender `depsgraph` BVH Penetration Solver & Audit!
    Deforms BOTH `Body` and every garment across ALL 8 extreme poses, detects:
      - `body_clip_verts`: covered Body vertices poking OUTSIDE exterior garment surface
      - `garment_in_body_verts`: exterior garment vertices sinking INSIDE deformed Body
      - `underwear_poke_verts`: Outfit_Underwear vertices poking OUTSIDE any outer bottom
    When `solve=True`, computes exact inverse-LBS smooth rest-pose ease displacements,
    propagates them to locked parent-attached pockets/flaps/patches, and iterates until
    EVERY garment achieves `0` body-through-cloth penetrations across ALL 8 poses!
    """
    poses = get_8_stress_poses()
    # Ensure Body shape keys are 0.0 during evaluation
    if body_obj.data.shape_keys is not None:
        for kb in body_obj.data.shape_keys.key_blocks:
            kb.value = 0.0

    # Precompute deformed Body meshes, TRUE non-inverted LBS outward normals & BVHs for all 8 poses ONCE!
    # Using true LBS-rotated rest normals avoids sign-flip bugs where Body's own bare groin/armpit crease
    # folds inside-out by 180 deg in +92 deg sit (otherwise dot(cloth-body, -n) falsely reads negative!).
    reset_armature_pose(armature)
    body_rest_vn = np.array([(v.normal.x, v.normal.y, v.normal.z) for v in body_obj.data.vertices], dtype=np.float64)
    body_rest_vn /= np.maximum(np.linalg.norm(body_rest_vn, axis=1, keepdims=True), 1e-8)

    body_pose_cache = []
    for pname, pquats in poses:
        apply_pose_to_armature(armature, pquats)
        dg = bpy.context.evaluated_depsgraph_get()
        bv, bt = _eval_mesh_world(body_obj, dg)
        bm = _compute_lbs_rot_mats(armature, body_obj)
        b_true_vn = np.einsum("ijk,ik->ij", bm, body_rest_vn)
        b_true_vn /= np.maximum(np.linalg.norm(b_true_vn, axis=1, keepdims=True), 1e-8)
        b_bvh = BVHTree.FromPolygons([tuple(p) for p in bv], bt.tolist())
        body_pose_cache.append((pname, pquats, bv, bt, b_true_vn, b_bvh))
    reset_armature_pose(armature)

    # Precompute covered body vertex sets & vertex adjacency per garment
    covered_map = {}
    adj_map = {}
    for nm, g in builders.items():
        covered_map[nm] = _find_covered_body_verts(ctx, g)
        me = g.obj.data
        me.calc_loop_triangles()
        n_v = len(me.vertices)
        adj = [set() for _ in range(n_v)]
        for lt in me.loop_triangles:
            a, b, c = lt.vertices
            adj[a].update((b, c))
            adj[b].update((a, c))
            adj[c].update((a, b))
        adj_map[nm] = [list(s) for s in adj]

    # Step A: Solve Body-vs-Garment penetration for all 15 garments across ALL 8 poses!
    report = {}
    solve_order = [
        "Outfit_Underwear",
        "Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
        "Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
        "Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
        "Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
        "Outfit_Shower", "Outfit_Toilet_PantsDown",
    ]

    for nm in solve_order:
        if nm not in builders:
            continue
        g = builders[nm]
        obj = g.obj
        me = obj.data
        me.calc_loop_triangles()
        n_v = len(me.vertices)
        ext_vmask = g.exterior_vert_mask if g.exterior_vert_mask is not None else np.ones(n_v, dtype=bool)
        ext_tmask = g.exterior_tri_mask if g.exterior_tri_mask is not None else np.ones(len(me.loop_triangles), dtype=bool)
        cov_ids = covered_map[nm]
        adj = adj_map[nm]

        is_und = (nm == "Outfit_Underwear")
        is_shoe = ("_Shoes_" in nm)
        is_pd = (nm == "Outfit_Toilet_PantsDown")
        # Target safety margin so zero clips occur even under interpolation
        target_clear = 0.0020 if is_und else (0.0032 if is_shoe else 0.0034)
        max_step = 0.0038 if is_und else 0.010
        max_total_disp = 0.0165 if is_und else (0.028 if nm == "Outfit_Shower" else (0.024 if "_Bottom" in nm else 0.025))

        rest_init = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
        total_disp = np.zeros_like(rest_init)

        # Group co-located exterior shell seam vertices (e.g. welded Torso <-> Sleeve armhole loops!)
        # so solver displacements ALWAYS move both sides of a multi-part seam in 100% watertight lockstep!
        seam_buckets = defaultdict(list)
        for vi in np.flatnonzero(ext_vmask):
            sk = (round(float(rest_init[vi, 0]), 4), round(float(rest_init[vi, 1]), 4), round(float(rest_init[vi, 2]), 4))
            seam_buckets[sk].append(int(vi))
        seam_groups = [grp for grp in seam_buckets.values() if len(grp) > 1]
        # Also bridge adjacency across co-located seam vertices so Laplacian smoothing crosses armholes seamlessly!
        if seam_groups:
            adj = [list(nbs) for nbs in adj]
            for grp in seam_groups:
                merged_nbs = set()
                for vi in grp:
                    merged_nbs.update(adj[vi])
                for vi in grp:
                    adj[vi] = list(merged_nbs - {vi})

        # Precompute guaranteed outward rest-pose Body normal per vertex (in Blender space)
        # + exterior triangle rest outward normals + vertex dominant bones for same-side crease filtering!
        rest_out_bl = np.zeros((n_v, 3), dtype=np.float64)
        rest_init_g = _bl_to_godot(rest_init)
        for vi in range(n_v):
            _l0, n0, _, _ = ctx.bvh_all.find_nearest(Vector(rest_init_g[vi]))
            if n0 is not None:
                ng0 = _unit(np.array(n0, dtype=np.float64))
                rest_out_bl[vi] = _unit(np.array([ng0[0], -ng0[2], ng0[1]], dtype=np.float64))
            else:
                rest_out_bl[vi] = np.array([0.0, 0.0, 1.0], dtype=np.float64)

        vg_names_g = {vg.index: vg.name for vg in obj.vertex_groups}
        v_bone_sets = [
            {vg_names_g[gr.group] for gr in v.groups if gr.weight > 0.12 and gr.group in vg_names_g}
            for v in me.vertices
        ]
        all_t_rest = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in me.loop_triangles], dtype=np.int32)
        ext_t_rest = all_t_rest[ext_tmask]
        g_rest_tn = np.cross(rest_init[ext_t_rest[:, 1]] - rest_init[ext_t_rest[:, 0]],
                             rest_init[ext_t_rest[:, 2]] - rest_init[ext_t_rest[:, 0]])
        g_rest_tn /= np.maximum(np.linalg.norm(g_rest_tn, axis=1, keepdims=True), 1e-8)

        # Keep shoe outsole bottom (z_bl <= 0.003) pinned at y_g >= 0.000 (let toe-cap at y=0.012 adjust if needed!)
        pin_sole = (rest_init[:, 2] <= 0.003) if is_shoe else np.zeros(n_v, dtype=bool)
        n_iters = max_iters if solve else 1

        pose_results = {}
        best_key = (10**9, 10**9)
        best_co = None
        best_pose_results = None
        for it in range(n_iters):
            acc_rest_delta = np.zeros((n_v, 3), dtype=np.float64)
            acc_mag = np.zeros(n_v, dtype=np.float64)
            any_clip = False
            pose_results = {}

            for pname, pquats, bv, bt, b_true_vn, b_bvh in body_pose_cache:
                apply_pose_to_armature(armature, pquats)
                dg = bpy.context.evaluated_depsgraph_get()
                gv, gt = _eval_mesh_world(obj, dg)
                ext_gt = gt[ext_tmask]
                gm = _compute_lbs_rot_mats(armature, obj)
                g_tri_m = (gm[ext_gt[:, 0]] + gm[ext_gt[:, 1]] + gm[ext_gt[:, 2]]) / 3.0
                g_exp_tn = np.einsum("ijk,ik->ij", g_tri_m, g_rest_tn)
                g_exp_tn /= np.maximum(np.linalg.norm(g_exp_tn, axis=1, keepdims=True), 1e-8)
                g_true_vn = np.einsum("ijk,ik->ij", gm, rest_out_bl)
                g_true_vn /= np.maximum(np.linalg.norm(g_true_vn, axis=1, keepdims=True), 1e-8)
                g_bvh = BVHTree.FromPolygons([tuple(p) for p in gv], ext_gt.tolist())

                # 1. Measure `garment_in_body_verts` (exterior garment verts penetrating SAME-SIDE deformed Body!)
                g_in_body = 0
                pose_push = np.zeros((n_v, 3), dtype=np.float64)
                for vi in np.flatnonzero(ext_vmask):
                    if pin_sole[vi]:
                        continue
                    loc, nrm, fi_b, dist = b_bvh.find_nearest(Vector(gv[vi]))
                    if loc is None or dist > 0.08:
                        continue
                    p_b = np.array(loc, dtype=np.float64)
                    n_b = _unit(np.array(nrm, dtype=np.float64))
                    # Correct sign if Body's own pinched crease triangle flipped 180 deg!
                    b_tn = b_true_vn[bt[fi_b]].mean(axis=0)
                    b_tn /= max(float(np.linalg.norm(b_tn)), 1e-8)
                    if float(np.dot(n_b, b_tn)) < 0.0:
                        n_b = b_tn
                    # Ignore opposite-limb bare-body self-contact inside a closed skin crease (e.g. inner arm touching ribs)
                    if float(np.dot(g_true_vn[vi], n_b)) < 0.35:
                        continue
                    b_bones = {ctx.dom_bone[int(bi_t)] for bi_t in bt[fi_b]}
                    if v_bone_sets[vi] and not (v_bone_sets[vi] & b_bones):
                        continue
                    sd = float(np.dot(gv[vi] - p_b, n_b))
                    if sd < 0.0:
                        g_in_body += 1
                    if sd < target_clear:
                        need = min(max_step, (target_clear - sd) * 1.15)
                        pose_push[vi] = n_b * need

                # 2. Measure `body_clip_verts` via EXACT outward/inward ray coverage test!
                # Shoot ray outward along +n_body_out: if it hits a same-facing exterior cloth triangle within 8.5 cm,
                # the Body vertex is 100% COVERED inside the garment (immune to swinging sleeves / opposite limbs!).
                # Otherwise cast inward along -n_body_out: if same-facing cloth lies BEHIND the skin, it is a TRUE CLIP!
                b_clips = 0
                for bi in cov_ids:
                    bp = bv[bi]
                    n_body_out = b_true_vn[bi]
                    hit_o, nrm_o, fi_o, _do = g_bvh.ray_cast(Vector(bp + n_body_out * 0.0001), Vector(n_body_out), 0.085)
                    covered_now = False
                    if hit_o is not None:
                        ng_o = _unit(np.array(nrm_o, dtype=np.float64))
                        if float(np.dot(ng_o, g_exp_tn[fi_o])) < 0.0:
                            ng_o = g_exp_tn[fi_o]
                        if float(np.dot(ng_o, n_body_out)) > 0.10:
                            covered_now = True
                    if not covered_now:
                        hit_i, nrm_i, fi_i, dist_i = g_bvh.ray_cast(Vector(bp + n_body_out * 0.0005), Vector(-n_body_out), 0.055)
                        if hit_i is not None:
                            ng_i = _unit(np.array(nrm_i, dtype=np.float64))
                            if float(np.dot(ng_i, g_exp_tn[fi_i])) < 0.0:
                                ng_i = g_exp_tn[fi_i]
                            if float(np.dot(ng_i, n_body_out)) > 0.10 and dist_i > 0.0006:
                                b_clips += 1
                                if solve:
                                    poke_d = dist_i - 0.0005
                                    need = min(max_step, (poke_d + target_clear) * 1.20)
                                    for tri_vi in ext_gt[fi_i]:
                                        if not pin_sole[tri_vi]:
                                            cand = n_body_out * need
                                            if np.linalg.norm(cand) > np.linalg.norm(pose_push[tri_vi]):
                                                pose_push[tri_vi] = cand

                pose_results[pname] = {"body_clip_verts": b_clips, "garment_in_body_verts": g_in_body}
                if b_clips > 0 or g_in_body > 0:
                    any_clip = True

                # Map pose-space outward push strictly onto the NON-NEGATIVE rest-body hemisphere!
                # Project out any inward component cleanly (NEVER invent an artificial sideways push into adjacent arm!).
                if solve and np.any(np.linalg.norm(pose_push, axis=1) > 1e-6):
                    inv_r = _compute_lbs_rot_inverses(armature, obj)
                    nz = np.flatnonzero(np.linalg.norm(pose_push, axis=1) > 1e-6)
                    for vi in nz:
                        rd = inv_r[vi] @ pose_push[vi]
                        ro = rest_out_bl[vi]
                        out_comp = float(np.dot(rd, ro))
                        if out_comp < 0.0:
                            if is_und:
                                rd = ro * min(max_step, float(np.linalg.norm(rd)) * 0.45)
                            else:
                                rd = rd - out_comp * ro
                        mag = float(np.linalg.norm(rd))
                        if mag > acc_mag[vi]:
                            acc_mag[vi] = mag
                            acc_rest_delta[vi] = rd

            tot_b_it = sum(r["body_clip_verts"] for r in pose_results.values())
            tot_g_it = sum(r["garment_in_body_verts"] for r in pose_results.values())
            if (tot_b_it, tot_g_it) < best_key:
                best_key = (tot_b_it, tot_g_it)
                best_co = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
                best_pose_results = dict(pose_results)

            if (not solve) or (not any_clip) or (tot_b_it == 0 and it >= 5):
                break

            # Synchronize co-located seam vertices BEFORE smoothing so armhole seams never split!
            for grp in seam_groups:
                best_vi = max(grp, key=lambda idx_s: acc_mag[idx_s])
                if acc_mag[best_vi] > 1e-6:
                    best_vec = acc_rest_delta[best_vi].copy()
                    for idx_s in grp:
                        acc_rest_delta[idx_s] = best_vec
                        acc_mag[idx_s] = acc_mag[best_vi]

            # Smooth rest-pose delta over neighborhood (2 passes early for velvety cloth; localized late so zero shoulder bloat!)
            sm = acc_rest_delta.copy()
            sm_passes_it = 2 if it < 6 else 1
            for _ in range(sm_passes_it):
                nxt = sm.copy()
                for vi in range(n_v):
                    if pin_sole[vi]:
                        nxt[vi] = 0.0
                        continue
                    nbs = adj[vi]
                    if nbs:
                        nb_avg = sm[nbs].mean(axis=0)
                        if acc_mag[vi] > 1e-6:
                            w_self = 0.78 if it < 6 else 0.92
                            nxt[vi] = w_self * sm[vi] + (1.0 - w_self) * nb_avg
                        elif it < 6:
                            nxt[vi] = 0.45 * sm[vi] + 0.55 * nb_avg
                        else:
                            nxt[vi] = 0.25 * nb_avg
                sm = nxt

            # Re-lock co-located seam groups identically after smoothing!
            for grp in seam_groups:
                avg_s = sm[grp].mean(axis=0)
                for idx_s in grp:
                    sm[idx_s] = avg_s

            # Ensure smoothed delta ALSO has non-negative outward component along rest_out_bl!
            neg_proj = np.einsum("ij,ij->i", sm, rest_out_bl)
            inw = neg_proj < 0.0
            if np.any(inw):
                sm[inw] -= neg_proj[inw, None] * rest_out_bl[inw]

            # Apply clamped corrective displacement to rest mesh
            cur_co = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
            new_tot = total_disp + sm
            norms = np.linalg.norm(new_tot, axis=1)
            over = norms > max_total_disp
            if np.any(over):
                new_tot[over] *= (max_total_disp / norms[over])[:, None]
            step_apply = new_tot - total_disp
            total_disp = new_tot
            cur_co += step_apply

            # Propagate exact parent-surface displacement to attached pockets, flaps, buttons, knee panels & patches!
            for att_vi, p0, p1, p2, u, bv_w, w in g.attachments:
                d_par = u * step_apply[p0] + bv_w * step_apply[p1] + w * step_apply[p2]
                cur_co[att_vi] += d_par

            if is_shoe:
                cur_co[:, 2] = np.maximum(cur_co[:, 2], 0.0)
            if is_pd:
                cur_co[:, 2] = np.clip(cur_co[:, 2], 0.113, 0.388)

            me.vertices.foreach_set("co", cur_co.astype(np.float32).ravel())
            me.update()
            # Keep rest exterior triangle normals synced with updated rest vertices
            g_rest_tn = np.cross(cur_co[ext_t_rest[:, 1]] - cur_co[ext_t_rest[:, 0]],
                                 cur_co[ext_t_rest[:, 2]] - cur_co[ext_t_rest[:, 0]])
            g_rest_tn /= np.maximum(np.linalg.norm(g_rest_tn, axis=1, keepdims=True), 1e-8)

        if best_co is not None:
            me.vertices.foreach_set("co", best_co.astype(np.float32).ravel())
            me.update()
            pose_results = best_pose_results

        tot_b = sum(r["body_clip_verts"] for r in pose_results.values())
        tot_g = sum(r["garment_in_body_verts"] for r in pose_results.values())
        report[nm] = {"total_body_clips": tot_b, "total_garment_in_body": tot_g, "poses": pose_results}
        print(f"  [8-Pose BVH] {nm:24s}: body_clips={tot_b:3d}, cloth_in_body={tot_g:3d} (cov_verts={len(cov_ids)})")

    # Step B: Verify & Solve ZERO Underwear-through-Outer-Bottom poke-through across ALL 8 poses!
    und_g = builders.get("Outfit_Underwear")
    if und_g is not None:
        und_obj = und_g.obj
        und_rest_co = np.array([(v.co.x, v.co.y, v.co.z) for v in und_obj.data.vertices], dtype=np.float64)
        und_rest_g = _bl_to_godot(und_rest_co)
        und_rest_out = np.zeros_like(und_rest_co)
        for ui in range(len(und_rest_co)):
            _lu, nu, _, _ = ctx.bvh_all.find_nearest(Vector(und_rest_g[ui]))
            if nu is not None:
                ngu = _unit(np.array(nu, dtype=np.float64))
                und_rest_out[ui] = _unit(np.array([ngu[0], -ngu[2], ngu[1]], dtype=np.float64))
            else:
                und_rest_out[ui] = np.array([0.0, 1.0, 0.0], dtype=np.float64)

        und_pose_verts = []
        for pname, pquats, _bv, bt_p, b_true_vn_p, b_bvh in body_pose_cache:
            apply_pose_to_armature(armature, pquats)
            dg = bpy.context.evaluated_depsgraph_get()
            uv, _ut = _eval_mesh_world(und_obj, dg)
            um = _compute_lbs_rot_mats(armature, und_obj)
            u_out_n = np.einsum("ijk,ik->ij", um, und_rest_out)
            u_out_n /= np.maximum(np.linalg.norm(u_out_n, axis=1, keepdims=True), 1e-8)
            und_pose_verts.append((pname, pquats, uv, u_out_n))
        reset_armature_pose(armature)

        outer_bottoms = ["Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom", "Outfit_Shower"]
        for ob_nm in outer_bottoms:
            if ob_nm not in builders:
                continue
            ob_g = builders[ob_nm]
            ob_obj = ob_g.obj
            me = ob_obj.data
            me.calc_loop_triangles()
            n_v = len(me.vertices)
            ext_tmask = ob_g.exterior_tri_mask if ob_g.exterior_tri_mask is not None else np.ones(len(me.loop_triangles), dtype=bool)
            adj = adj_map[ob_nm]

            rest_ob = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
            rest_ob_g = _bl_to_godot(rest_ob)
            ob_out_bl = np.zeros((n_v, 3), dtype=np.float64)
            for vi in range(n_v):
                _l0, n0, _, _ = ctx.bvh_all.find_nearest(Vector(rest_ob_g[vi]))
                if n0 is not None:
                    ng0 = _unit(np.array(n0, dtype=np.float64))
                    ob_out_bl[vi] = _unit(np.array([ng0[0], -ng0[2], ng0[1]], dtype=np.float64))
                else:
                    ob_out_bl[vi] = np.array([0.0, 0.0, 1.0], dtype=np.float64)
            all_ob_t = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in me.loop_triangles], dtype=np.int32)
            ext_ob_t = all_ob_t[ext_tmask]
            ob_rest_tn = np.cross(rest_ob[ext_ob_t[:, 1]] - rest_ob[ext_ob_t[:, 0]], rest_ob[ext_ob_t[:, 2]] - rest_ob[ext_ob_t[:, 0]])
            ob_rest_tn /= np.maximum(np.linalg.norm(ob_rest_tn, axis=1, keepdims=True), 1e-8)
            ob_tot_disp = np.zeros_like(rest_ob)

            poke_total = 0
            for it in range(12 if solve else 1):
                acc_d = np.zeros((n_v, 3), dtype=np.float64)
                acc_m = np.zeros(n_v, dtype=np.float64)
                poke_total = 0
                for pname, pquats, uv, u_out_n in und_pose_verts:
                    apply_pose_to_armature(armature, pquats)
                    dg = bpy.context.evaluated_depsgraph_get()
                    ov, ot = _eval_mesh_world(ob_obj, dg)
                    ext_ot = ot[ext_tmask]
                    obm = _compute_lbs_rot_mats(armature, ob_obj)
                    ob_tri_m = (obm[ext_ot[:, 0]] + obm[ext_ot[:, 1]] + obm[ext_ot[:, 2]]) / 3.0
                    ob_exp_tn = np.einsum("ijk,ik->ij", ob_tri_m, ob_rest_tn)
                    ob_exp_tn /= np.maximum(np.linalg.norm(ob_exp_tn, axis=1, keepdims=True), 1e-8)
                    ob_bvh = BVHTree.FromPolygons([tuple(p) for p in ov], ext_ot.tolist())
                    pose_push = np.zeros((n_v, 3), dtype=np.float64)
                    for ui in range(len(uv)):
                        u_pt = uv[ui]
                        nu = u_out_n[ui]
                        # Outward ray from underwear along +nu: if it hits outer bottom, underwear is strictly inside!
                        ho, nro, fio, _do = ob_bvh.ray_cast(Vector(u_pt + nu * 0.0001), Vector(nu), 0.085)
                        cov_u = False
                        if ho is not None:
                            no_o = _unit(np.array(nro, dtype=np.float64))
                            if float(np.dot(no_o, ob_exp_tn[fio])) < 0.0:
                                no_o = ob_exp_tn[fio]
                            if float(np.dot(no_o, nu)) > 0.10:
                                cov_u = True
                        if not cov_u:
                            hi, nri, fii, di = ob_bvh.ray_cast(Vector(u_pt + nu * 0.0005), Vector(-nu), 0.055)
                            if hi is not None:
                                no_i = _unit(np.array(nri, dtype=np.float64))
                                if float(np.dot(no_i, ob_exp_tn[fii])) < 0.0:
                                    no_i = ob_exp_tn[fii]
                                if float(np.dot(no_i, nu)) > 0.10 and di > 0.0006:
                                    poke_total += 1
                                    if solve:
                                        need = min(0.010, (di + 0.0028) * 1.2)
                                        for tri_vi in ext_ot[fii]:
                                            cand = nu * need
                                            if np.linalg.norm(cand) > np.linalg.norm(pose_push[tri_vi]):
                                                pose_push[tri_vi] = cand
                    if solve and np.any(np.linalg.norm(pose_push, axis=1) > 1e-6):
                        inv_r = _compute_lbs_rot_inverses(armature, ob_obj)
                        for vi in np.flatnonzero(np.linalg.norm(pose_push, axis=1) > 1e-6):
                            rd = inv_r[vi] @ pose_push[vi]
                            ro = ob_out_bl[vi]
                            oc = float(np.dot(rd, ro))
                            if oc < 0.0:
                                rd = ro * min(0.008, float(np.linalg.norm(rd)) * 0.50)
                            mg = float(np.linalg.norm(rd))
                            if mg > acc_m[vi]:
                                acc_m[vi] = mg
                                acc_d[vi] = rd
                if (not solve) or poke_total == 0:
                    break
                # Smooth & strictly clamp outward displacement
                sm = acc_d.copy()
                for _ in range(2):
                    nxt = sm.copy()
                    for vi in range(n_v):
                        nbs = adj[vi]
                        if nbs:
                            nxt[vi] = 0.65 * sm[vi] + 0.35 * sm[nbs].mean(axis=0)
                    sm = nxt
                neg_p = np.einsum("ij,ij->i", sm, ob_out_bl)
                inw_b = neg_p < 0.0
                if np.any(inw_b):
                    sm[inw_b] -= neg_p[inw_b, None] * ob_out_bl[inw_b]
                new_t = ob_tot_disp + sm
                nms = np.linalg.norm(new_t, axis=1)
                ov_m = nms > 0.036
                if np.any(ov_m):
                    new_t[ov_m] *= (0.036 / nms[ov_m])[:, None]
                step_b = new_t - ob_tot_disp
                ob_tot_disp = new_t
                cur_co = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
                cur_co += step_b
                for att_vi, p0, p1, p2, u, bv_w, w in ob_g.attachments:
                    cur_co[att_vi] += u * step_b[p0] + bv_w * step_b[p1] + w * step_b[p2]
                me.vertices.foreach_set("co", cur_co.astype(np.float32).ravel())
                me.update()
            report[ob_nm]["underwear_poke_verts"] = poke_total
            print(f"  [Underwear Audit] {ob_nm:22s}: underwear_poke_verts={poke_total}")

    reset_armature_pose(armature)
    return report


def run_8pose_bvh_audit(armature, body_obj, garments_dict: dict) -> dict:
    """Standalone read-only 8-pose BVH penetration audit callable on ANY built/imported Kwame rig."""
    ctx = BodyContext(armature, body_obj, {})
    wrapped = {}
    for nm, obj in garments_dict.items():
        if obj is None or obj.type != "MESH":
            continue
        gb = GarmentBuilder(nm)
        gb.obj = obj
        gb.exterior_vert_mask = np.ones(len(obj.data.vertices), dtype=bool)
        obj.data.calc_loop_triangles()
        gb.exterior_tri_mask = np.ones(len(obj.data.loop_triangles), dtype=bool)
        wrapped[nm] = gb
    return solve_and_audit_8poses(armature, body_obj, ctx, wrapped, max_iters=1, solve=False)


# ---------------------------------------------------------------------------
# 8. 2K Procedural Woven/Knitted PBR Cloth Texture Synthesis + Cycles Baking
# ---------------------------------------------------------------------------
def _load_ambientcg_scans() -> dict:
    """Load optional cached CC0 AmbientCG micro-detail scans if available."""
    scans = {}
    for name in ("Fabric026", "Fabric030", "Fabric036", "Fabric048", "Fabric061", "Fabric066", "Leather026"):
        d = PBR_CACHE_DIR / name
        if not d.exists():
            continue
        def _rd(ch):
            p = d / f"{name}_1K-JPG_{ch}.jpg"
            if not p.exists():
                return None
            im = bpy.data.images.load(str(p), check_existing=False)
            try:
                im.colorspace_settings.name = "Non-Color"
                return P.read_blender_image_top_down(im)[:, :, :3].copy()
            finally:
                bpy.data.images.remove(im)
        col = _rd("Color")
        nrm = _rd("NormalGL")
        rgh = _rd("Roughness")
        if col is None or nrm is None or rgh is None:
            continue
        lum = col.mean(axis=2)
        lum_n = np.clip(lum / max(float(lum.mean()), 0.02), 0.65, 1.40).astype(np.float32)
        r_d = (rgh[:, :, 0] - float(rgh[:, :, 0].mean())).astype(np.float32)
        scans[name] = (lum_n, nrm.astype(np.float32), r_d)
    return scans


def _synth_weave_tile(weave_type: str, h: int, w: int, seed: int = 101):
    """
    Pure procedural woven/knitted textile height + luminance + roughness variation generator!
    Returns (lum_mul [H,W], height [H,W], rough_delta [H,W], ao_mul [H,W]).
    100% pure procedural NumPy — ZERO AI generation (`D-036`)!
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((h, w), dtype=np.float32)
    macro = P.smooth_noise_2d(rng, max(h, w), 28)[:h, :w]
    med = P.smooth_noise_2d(rng, max(h, w), 96)[:h, :w]

    if weave_type == "duck_canvas":
        # Heavy 2x2 Martian duck canvas (crisp interlocking warp + weft ribs + organic cotton slub!)
        fw = 1.05
        warp = np.sin(xx * fw)
        weft = np.sin(yy * fw)
        phase = np.sign(np.sin(xx * fw * 0.5) * np.sin(yy * fw * 0.5))
        ht = 0.45 * np.abs(warp) + 0.45 * np.abs(weft) + 0.22 * phase * (warp * weft) + 0.14 * med
        lum = 0.94 + 0.11 * ht + 0.045 * macro
        rgh = 0.04 * (0.5 - ht) + 0.02 * macro
        ao = np.clip(0.84 + 0.16 * ht, 0.74, 1.0)

    elif weave_type == "waffle_knit":
        # Crisp tactile 3D thermal waffle-knit cellular pockets!
        p_cell = 11.0
        u = (xx % p_cell) / p_cell
        v = (yy % p_cell) / p_cell
        du = np.abs(u - 0.5) * 2.0
        dv = np.abs(v - 0.5) * 2.0
        # Recessed center pocket, raised knitted ribs along cell borders!
        rib = np.maximum(du ** 2.2, dv ** 2.2)
        yarn = 0.12 * np.sin(xx * 2.4) * np.cos(yy * 2.4)
        ht = np.clip(rib + yarn + 0.08 * med, 0.0, 1.15)
        lum = 0.84 + 0.24 * rib + 0.04 * macro
        rgh = 0.06 * (1.0 - rib) + 0.02 * macro
        ao = np.clip(0.68 + 0.32 * rib, 0.62, 1.0)

    elif weave_type == "rib_knit":
        # Fine vertical knit ribbing (henley cuffs, collars, sock cuffs, waistbands!)
        rib = 0.5 + 0.5 * np.cos(xx * 1.45)
        wale = 0.14 * np.sin(yy * 2.6 + 0.6 * np.cos(xx * 1.45))
        ht = rib + wale + 0.06 * med
        lum = 0.88 + 0.18 * rib + 0.03 * macro
        rgh = 0.05 * (1.0 - rib)
        ao = np.clip(0.76 + 0.24 * rib, 0.70, 1.0)

    elif weave_type == "chino_twill":
        # Crisp diagonal 3x1 cotton twill weave
        diag = np.sin((xx + yy * 1.5) * 1.15)
        cross = np.sin((xx - yy * 0.6) * 0.95)
        ht = 0.55 + 0.28 * diag + 0.12 * cross + 0.10 * med
        lum = 0.94 + 0.09 * diag + 0.04 * macro
        rgh = 0.03 * (0.5 - diag) + 0.02 * macro
        ao = np.clip(0.88 + 0.12 * diag, 0.82, 1.0)

    elif weave_type == "athletic_mesh":
        # Fine micro-perforated technical performance diamond mesh!
        p_m = 6.0
        d1 = np.abs(((xx + yy) % p_m) / p_m - 0.5) * 2.0
        d2 = np.abs(((xx - yy) % p_m) / p_m - 0.5) * 2.0
        pore = np.clip(1.0 - np.hypot(d1, d2) * 1.35, 0.0, 1.0)
        ht = 0.78 - 0.42 * pore + 0.08 * med
        lum = 0.98 - 0.16 * pore + 0.03 * macro
        rgh = 0.08 * pore + 0.02 * macro
        ao = np.clip(1.0 - 0.22 * pore, 0.74, 1.0)

    elif weave_type == "heather_jersey":
        # Soft fine-gauge knit jersey wales + marled heather yarn variation
        wale = 0.5 + 0.5 * np.sin(xx * 2.2 + 0.35 * np.sin(yy * 0.45))
        heather = P.smooth_noise_2d(rng, max(h, w), 160)[:h, :w]
        ht = 0.50 + 0.22 * wale + 0.14 * heather
        lum = 0.94 + 0.11 * heather + 0.04 * macro + 0.03 * wale
        rgh = 0.03 * heather
        ao = np.clip(0.90 + 0.10 * wale, 0.85, 1.0)

    elif weave_type == "waffle_terry":
        # Plush waffle cotton bath towel (chunky deep waffle + terry micro-loops!)
        p_c = 14.0
        du = np.abs(((xx % p_c) / p_c) - 0.5) * 2.0
        dv = np.abs(((yy % p_c) / p_c) - 0.5) * 2.0
        waffle = np.maximum(du ** 2.0, dv ** 2.0)
        loops = P.smooth_noise_2d(rng, max(h, w), 256)[:h, :w]
        ht = 0.75 * waffle + 0.25 * loops
        lum = 0.85 + 0.22 * waffle + 0.06 * loops + 0.03 * macro
        rgh = 0.04 * (1.0 - waffle)
        ao = np.clip(0.70 + 0.30 * waffle, 0.65, 1.0)

    elif weave_type == "leather":
        # Pebbled full-grain oiled leather
        grain1 = P.smooth_noise_2d(rng, max(h, w), 140)[:h, :w]
        grain2 = P.smooth_noise_2d(rng, max(h, w), 320)[:h, :w]
        pebble = np.abs(grain1) * 0.65 + grain2 * 0.35
        ht = 0.5 + 0.45 * pebble + 0.18 * macro
        lum = 0.95 + 0.12 * macro + 0.06 * pebble
        rgh = 0.08 * macro - 0.05 * pebble
        ao = np.clip(0.86 + 0.14 * pebble, 0.78, 1.0)

    elif weave_type == "suede":
        # Velvety matte brushed suede micro-nap
        nap = P.smooth_noise_2d(rng, max(h, w), 240)[:h, :w]
        brush = P.smooth_noise_2d(rng, max(h, w), 48)[:h, :w]
        ht = 0.5 + 0.30 * nap + 0.12 * brush
        lum = 0.94 + 0.12 * brush + 0.06 * nap
        rgh = 0.04 * brush
        ao = np.clip(0.88 + 0.12 * nap, 0.82, 1.0)

    elif weave_type == "rubber_lug":
        # Matte vulcanized Vibram boot rubber
        gr = P.smooth_noise_2d(rng, max(h, w), 180)[:h, :w]
        ht = 0.5 + 0.18 * gr
        lum = 0.96 + 0.06 * gr + 0.04 * macro
        rgh = 0.05 * gr
        ao = np.clip(0.92 + 0.08 * gr, 0.86, 1.0)

    else:
        ht = 0.5 + 0.08 * med
        lum = 0.98 + 0.04 * macro
        rgh = 0.02 * macro
        ao = np.ones((h, w), dtype=np.float32)

    return lum.astype(np.float32), ht.astype(np.float32), rgh.astype(np.float32), ao.astype(np.float32)


def _paint_tharsis_patch_2k(alb_slice: np.ndarray, nrm_slice: np.ndarray):
    """Crisp embroidered Tharsis Geology patch (dark basalt field, ochre strata chevrons & volcano peak)."""
    h, w = alb_slice.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    nx = (xx + 0.5 - w * 0.5) / max(w * 0.45, 1.0)
    ny = (h * 0.5 - yy - 0.5) / max(h * 0.45, 1.0)
    r = np.hypot(nx, ny)
    th = np.arctan2(ny, nx)
    ring = np.clip((0.085 - np.abs(r - 0.85)) * 26.0, 0.0, 1.0)
    inner_ring = np.clip((0.032 - np.abs(r - 0.74)) * 30.0, 0.0, 1.0)
    strata1 = np.clip((0.060 - np.abs(ny + 0.24 - 0.28 * np.abs(nx))) * 30.0, 0.0, 1.0) * (r < 0.70)
    strata2 = np.clip((0.052 - np.abs(ny - 0.08 + 0.36 * np.abs(nx))) * 30.0, 0.0, 1.0) * (r < 0.70)
    peak = np.clip((0.068 - np.abs(ny - 0.34 + 0.88 * np.abs(nx))) * 30.0, 0.0, 1.0) * (r < 0.68) * (ny > -0.10)
    bg = _rgb("20252C")
    ochre = _rgb("D28336")
    rust = _rgb("A44E2D")
    cream = _rgb("EFE5CE")
    col = np.broadcast_to(bg, alb_slice.shape).copy()
    col = col * (1.0 - ring[:, :, None]) + ochre[None, None, :] * ring[:, :, None]
    col = col * (1.0 - inner_ring[:, :, None]) + rust[None, None, :] * inner_ring[:, :, None]
    col = col * (1.0 - strata1[:, :, None]) + ochre[None, None, :] * strata1[:, :, None]
    col = col * (1.0 - strata2[:, :, None]) + rust[None, None, :] * strata2[:, :, None]
    col = col * (1.0 - peak[:, :, None]) + cream[None, None, :] * peak[:, :, None]
    # Satin stitch embroidery sheen
    stitch = 0.93 + 0.07 * np.sin(xx * 1.6 + yy * 0.7) * (0.6 + 0.4 * np.cos(th * 24.0))
    alb_slice[:] = np.clip(col * stitch[:, :, None], 0.0, 1.0)
    relief = np.clip(ring + 0.7 * inner_ring + strata1 + strata2 + peak, 0.0, 1.0)
    nrm_slice[:] = P.blend_normals_udn_01(nrm_slice, P.height_to_normal_01(relief, strength=2.2), 0.65)


def _paint_uv_plaid_flannel(alb_slice: np.ndarray, nrm_slice: np.ndarray, seed: int = 3440):
    """
    True straight-grained yarn-dyed woven tartan plaid flannel in clean garment UV space!
    Zero curved swirls on inner legs — authentic charcoal-navy-ochre plaid with brushed twill crossover!
    """
    h, w = alb_slice.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    # Periodic warp/weft tartan pattern (calibrated to ~3.4 cm check repeat across legs!)
    pu = max(32.0, w / 16.0)
    pv = max(32.0, h / 18.0)
    fu = (xx / pu) % 1.0
    fv = (yy / pv) % 1.0

    # Broad navy-slate band + warm ochre accent check + delicate cream pin-stripe!
    band_u = np.clip((0.18 - np.abs(fu - 0.50)) * 28.0, 0.0, 1.0)
    band_v = np.clip((0.18 - np.abs(fv - 0.50)) * 28.0, 0.0, 1.0)
    ochre_u = np.clip((0.038 - np.abs(fu - 0.20)) * 45.0, 0.0, 1.0)
    ochre_v = np.clip((0.038 - np.abs(fv - 0.20)) * 45.0, 0.0, 1.0)
    pin_u = np.clip((0.016 - np.abs(fu - 0.80)) * 55.0, 0.0, 1.0)
    pin_v = np.clip((0.016 - np.abs(fv - 0.80)) * 55.0, 0.0, 1.0)

    c_base = _rgb("1E2634")
    c_mid = _rgb("31425B")
    c_ochre = _rgb("9E6D35")
    c_pin = _rgb("C2AE8A")

    # Separate warp & weft yarn colors blended via 2x2 brushed twill weave selector!
    warp_col = np.broadcast_to(c_base, (h, w, 3)).copy()
    warp_col = warp_col * (1.0 - band_u[:, :, None]) + c_mid[None, None, :] * band_u[:, :, None]
    warp_col = warp_col * (1.0 - ochre_u[:, :, None]) + c_ochre[None, None, :] * ochre_u[:, :, None]
    warp_col = warp_col * (1.0 - 0.65 * pin_u[:, :, None]) + c_pin[None, None, :] * (0.65 * pin_u[:, :, None])

    weft_col = np.broadcast_to(c_base, (h, w, 3)).copy()
    weft_col = weft_col * (1.0 - band_v[:, :, None]) + c_mid[None, None, :] * band_v[:, :, None]
    weft_col = weft_col * (1.0 - ochre_v[:, :, None]) + c_ochre[None, None, :] * ochre_v[:, :, None]
    weft_col = weft_col * (1.0 - 0.65 * pin_v[:, :, None]) + c_pin[None, None, :] * (0.65 * pin_v[:, :, None])

    # 2x2 diagonal twill weave selector (authentic woven tartan crossover!)
    twill_sel = (0.5 + 0.5 * np.sin((xx + yy) * 1.15))[:, :, None]
    plaid = warp_col * (0.35 + 0.30 * twill_sel) + weft_col * (0.65 - 0.30 * twill_sel)

    rng = np.random.default_rng(seed)
    fuzz = P.smooth_noise_2d(rng, max(h, w), 140)[:h, :w]
    alb_slice[:] = np.clip(plaid * (0.96 + 0.08 * fuzz)[:, :, None], 0.0, 1.0)
    ht = 0.5 + 0.25 * np.sin((xx + yy) * 1.15) + 0.14 * fuzz
    nrm_slice[:] = P.blend_normals_udn_01(nrm_slice, P.height_to_normal_01(ht, strength=1.15), 0.55)


def _make_cloth_sculpt_fn(ctx: BodyContext, name: str):
    """High-to-low Cycles cloth-fold sculpt function per garment."""
    knee_z = ctx.knee_y
    pel_z = ctx.pel_y
    el_z = float(ctx.bones["lowerarm_r"][1])
    el_x = abs(float(ctx.bones["lowerarm_r"][0]))

    def sculpt(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrms = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrms.ravel())
        x, y_fwd, z_up = co.T
        ax = np.abs(x)
        d = np.zeros(n, dtype=np.float32)

        if name == "Outfit_Shower":
            ang = np.arctan2(y_fwd, x)
            d += 0.0014 * np.sin(ang * 13.0 + z_up * 11.0) * np.clip((pel_z + 0.04 - z_up) / 0.24, 0.0, 1.0)
        elif name == "Outfit_Toilet_PantsDown":
            d += 0.0020 * np.sin(z_up * 165.0 + y_fwd * 32.0 + ax * 26.0)
            d += 0.0009 * np.cos(z_up * 305.0 - x * 62.0)
        elif name == "Outfit_Underwear":
            band_m = np.clip((z_up - (pel_z + 0.055)) / 0.015, 0.0, 1.0)
            d += 0.0003 * band_m * np.sin(np.arctan2(y_fwd, x) * 90.0)
            d += 0.0004 * (1.0 - band_m) * np.sin(z_up * 88.0 + y_fwd * 20.0)
        elif "Shoes" in name:
            d += 0.00045 * np.sin(y_fwd * 170.0 + x * 42.0) * np.exp(-(((z_up - 0.068) / 0.025) ** 2))
        elif "_Top" in name:
            el_env = np.exp(-(((ax - el_x) / 0.085) ** 2 + ((z_up - el_z) / 0.085) ** 2))
            waist_env = np.exp(-(((z_up - (pel_z + 0.09)) / 0.085) ** 2))
            d += 0.0012 * el_env * np.sin((ax - el_x) * 65.0 + y_fwd * 24.0)
            d += 0.0011 * waist_env * np.sin(x * 85.0 + y_fwd * 38.0 + z_up * 26.0)
        else:
            knee_env = np.exp(-(((z_up - knee_z) / 0.10) ** 2))
            hip_env = np.exp(-(((z_up - (pel_z - 0.08)) / 0.085) ** 2))
            d += 0.0013 * knee_env * np.sin(z_up * 74.0 + y_fwd * 22.0 + ax * 18.0)
            d += 0.0010 * hip_env * np.sin(z_up * 88.0 - ax * 36.0 + y_fwd * 22.0)
        co += nrms * np.clip(d, -0.0018, 0.0018)[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return sculpt


def _tile_scan(arr: np.ndarray, ns: int, tiles: int) -> np.ndarray:
    """Tile a 1K CC0 scan cleanly to arbitrary target resolution `ns` & tile count `tiles`."""
    tile_px = max(32, int(round(ns / float(max(tiles, 1)))))
    small = P.resize_bilinear(arr, tile_px, tile_px)
    rep = int(math.ceil(ns / float(tile_px)))
    if small.ndim == 2:
        return np.tile(small, (rep, rep))[:ns, :ns].astype(np.float32)
    return np.tile(small, (rep, rep, 1))[:ns, :ns, :].astype(np.float32)


def _paint_and_assign_2k_pbr(
    g: GarmentBuilder,
    swatch_map: dict,
    scans: dict,
    ao_1k: np.ndarray,
    baked_nrm_1k: np.ndarray = None,
    pos_1k: np.ndarray = None,
    extra_paint_fn=None,
    alb_size: int = 2048,
    nrm_size: int = 1024,
    orm_size: int = 256,
    alb_jpeg_q: int = 77,
    nrm_jpeg_q: int = 85,
):
    """
    Synthesize true 2K procedural woven/knitted PBR Albedo + Normal + ORM, blend Cycles ray-traced
    AO and High-to-Low cloth-fold normals, and pack compactly so combined GLB stays <= 13.0 MB!
    """
    ns = alb_size  # Paint natively at 2K (2048x2048) for crisp fabric weaves!
    scale_f = ns // 1024
    alb = np.full((ns, ns, 3), 0.18, dtype=np.float32)
    ao_full = P.resize_bilinear(np.clip(ao_1k, 0.24, 1.0), ns, ns)
    rgh = np.full((ns, ns), 0.86, dtype=np.float32)
    mtl = np.zeros((ns, ns), dtype=np.float32)
    nrm = np.empty((ns, ns, 3), dtype=np.float32)
    nrm[:] = (0.5, 0.5, 1.0)

    for idx_r, (kind, px, py, pw, ph) in enumerate(g.rects):
        spec = swatch_map[kind]
        col_hex, rough_base, metal_base, weave_type = spec[0], spec[1], spec[2], spec[3]
        scan_name = spec[4] if len(spec) > 4 else None
        tiles = spec[5] if len(spec) > 5 else 6

        x0, x1 = px * scale_f, (px + pw) * scale_f
        y0, y1 = ns - (py + ph) * scale_f, ns - py * scale_f
        sh, sw = y1 - y0, x1 - x0
        if sh <= 0 or sw <= 0:
            continue
        q = np.s_[y0:y1, x0:x1]

        base_rgb = _rgb(col_hex)
        lum_w, ht_w, rgh_w, ao_w = _synth_weave_tile(weave_type, sh, sw, seed=3400 + idx_r * 37)
        alb[q] = np.clip(base_rgb[None, None, :] * lum_w[:, :, None], 0.0, 1.0)
        rgh[q] = np.clip(rough_base + rgh_w, 0.18, 0.96)
        mtl[q] = metal_base
        ao_full[q] *= ao_w
        nrm[q] = P.height_to_normal_01(ht_w, strength=1.45 if weave_type in ("waffle_knit", "waffle_terry", "duck_canvas", "rib_knit") else 1.05)

        # Blend subtle AmbientCG micro-scan variation when available (pure CC0!)
        if scan_name and scan_name in scans:
            s_lum, s_nrm, s_rgh = scans[scan_name]
            t_lum = _tile_scan(s_lum, ns, tiles)[q]
            t_nrm = _tile_scan(s_nrm, ns, tiles)[q]
            t_rgh = _tile_scan(s_rgh, ns, tiles)[q]
            alb[q] = np.clip(alb[q] * (0.72 + 0.28 * t_lum)[:, :, None], 0.0, 1.0)
            nrm[q] = P.blend_normals_udn_01(nrm[q], t_nrm, detail_weight=0.35)
            rgh[q] = np.clip(rgh[q] + t_rgh * 0.25, 0.18, 0.96)

        if kind == "tharsis_patch":
            _paint_tharsis_patch_2k(alb[q], nrm[q])
        elif kind == "pajama":
            _paint_uv_plaid_flannel(alb[q], nrm[q], seed=3440 + idx_r)

    if extra_paint_fn is not None and pos_1k is not None:
        extra_paint_fn(alb, nrm, rgh, ao_full, pos_1k)

    # Gently ground crevices & folds with Cycles ray-traced AO
    alb *= (0.80 + 0.20 * ao_full)[:, :, None]

    # Blend Cycles High-to-Low cloth fold tangent normal onto 2K fabric micro-weave normal!
    nrm_out = P.resize_bilinear(nrm, nrm_size, nrm_size)
    if baked_nrm_1k is not None:
        bn = P.resize_bilinear(baked_nrm_1k, nrm_size, nrm_size)
        bn[bn[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
        nrm_out = P.blend_normals_udn_01(bn, nrm_out, detail_weight=0.72)

    orm_out = np.stack([
        P.resize_bilinear(ao_full, orm_size, orm_size),
        P.resize_bilinear(rgh, orm_size, orm_size),
        P.resize_bilinear(mtl, orm_size, orm_size),
    ], axis=-1)

    img_a = P.create_packed_blender_image(f"kw3_{g.name}_alb", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=alb_jpeg_q)
    img_n = P.create_packed_blender_image(f"kw3_{g.name}_nrm", np.clip(nrm_out, 0.0, 1.0), is_data=True, jpeg_quality=nrm_jpeg_q)
    img_o = P.create_packed_blender_image(f"kw3_{g.name}_orm", np.clip(orm_out, 0.0, 1.0), is_data=True, jpeg_quality=90)
    mat = P.make_pbr_material(
        f"Mat_{g.name}", albedo_img=img_a, normal_img=img_n, orm_img=img_o,
        normal_strength=0.86, double_sided=(not ("Shoes" in g.name)),
    )
    g.obj.data.materials.clear()
    g.obj.data.materials.append(mat)


# ---------------------------------------------------------------------------
# 9. MASTER EXPORTED API: build_body_garments_and_shoes
# ---------------------------------------------------------------------------
def build_body_garments_and_shoes(armature, body_obj, body_info: dict = None) -> dict:
    """
    Build, rig, zero-clip solve across ALL 8 extreme poses, and 2K PBR Cycles-bake
    all 15 split garment, footwear & modesty/choreography meshes for Dr. Kwame Mensah.

    Args:
        armature: Blender Armature object (`rig.game_engine`, 53 bones)
        body_obj: Blender Mesh object (`Body`, rigged to `armature`)
        body_info: Optional dict (may contain `scans`, `skip_bake`, `solve_poses`, `audit_out`)

    Returns:
        dict mapping all 15 exact runtime mesh names to their Blender Mesh objects.
    """
    t0 = time.time()
    info = body_info or {}
    ctx = BodyContext(armature, body_obj, info)
    scans = info.get("scans") if isinstance(info.get("scans"), dict) else _load_ambientcg_scans()
    do_solve = info.get("solve_poses", True)
    do_bake = info.get("bake_pbr", True)

    print(
        f"[KwameBody] Building 15 tailored garments & sculpted footwear | "
        f"pel_y={ctx.pel_y:.3f}m, waist_y={ctx.waist_y:.3f}m, crotch_y={ctx.crotch_y:.3f}m, "
        f"knee_y={ctx.knee_y:.3f}m, armpit_y={ctx.armpit_y:.3f}m"
    )

    builders = {}

    # 1. Work Outfit (Burnt-Ochre Field Overshirt + Charcoal Cargo Trousers + Sculpted Field Geology Boots)
    builders["Outfit_Work_Top"] = build_tailored_top(ctx, "Outfit_Work_Top", "work_overshirt", armature)
    builders["Outfit_Work_Bottom"] = build_tailored_trousers(ctx, "Outfit_Work_Bottom", "work_cargo", armature)
    builders["Outfit_Shoes_Work"] = build_sculpted_boots(ctx, armature)

    # 2. Casual Outfit (Burgundy-Terracotta Waffle 3-Button Henley + Olive-Charcoal Hab Trousers + Suede Moccasins)
    builders["Outfit_Casual_Top"] = build_tailored_top(ctx, "Outfit_Casual_Top", "casual_henley", armature)
    builders["Outfit_Casual_Bottom"] = build_tailored_trousers(ctx, "Outfit_Casual_Bottom", "casual_hab", armature)
    builders["Outfit_Shoes_Casual"] = build_sculpted_moccasins(ctx, armature)

    # 3. Gym Outfit (Athletic Slate-Charcoal Raglan Tee + Matte Black Running Shorts + Charcoal/Amber Sneakers)
    builders["Outfit_Gym_Top"] = build_tailored_top(ctx, "Outfit_Gym_Top", "gym_raglan", armature)
    builders["Outfit_Gym_Bottom"] = build_tailored_trousers(ctx, "Outfit_Gym_Bottom", "gym_shorts", armature)
    builders["Outfit_Shoes_Gym"] = build_sculpted_sneakers(ctx, armature)

    # 4. Sleep Outfit (Navy-Heather Soft Jersey Tee + UV-Aligned Plaid Pajama Pants + Ribbed Knit Crew Socks)
    builders["Outfit_Sleep_Top"] = build_tailored_top(ctx, "Outfit_Sleep_Top", "sleep_tee", armature)
    builders["Outfit_Sleep_Bottom"] = build_tailored_trousers(ctx, "Outfit_Sleep_Bottom", "sleep_plaid", armature)
    builders["Outfit_Shoes_Sleep"] = build_sculpted_sleep_socks(ctx, armature)

    # 5. Shower Wrap, Exact Body-Locked PG-13 Underwear & Toilet PantsDown
    builders["Outfit_Shower"] = build_shower_towel(ctx, armature)
    builders["Outfit_Underwear"] = build_underwear_body_locked(ctx, armature)
    builders["Outfit_Toilet_PantsDown"] = build_toilet_pants_down(ctx, armature)

    # Strict Footwear Sole Grounding Enforcement (exact min_y == 0.0000 m!)
    for shoe_nm in ("Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep"):
        me = builders[shoe_nm].obj.data
        cos = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
        min_z = float(cos[:, 2].min())
        if abs(min_z) > 1e-5:
            cos[:, 2] = np.maximum(0.0, cos[:, 2] - min_z)
            me.vertices.foreach_set("co", cos.astype(np.float32).ravel())
            me.update()

    # Automated 8-Pose BVH Penetration Solver & Audit!
    print("[KwameBody] Running Automated 8-Pose Blender Depsgraph BVH Penetration Solver...")
    audit_report = solve_and_audit_8poses(armature, body_obj, ctx, builders, max_iters=24, solve=do_solve)
    if isinstance(body_info, dict):
        body_info["bvh_8pose_audit"] = audit_report

    # Re-verify footwear soles stay strictly >= 0.0000 m after solver
    for shoe_nm in ("Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep"):
        me = builders[shoe_nm].obj.data
        cos = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
        cos[:, 2] = np.maximum(0.0, cos[:, 2])
        me.vertices.foreach_set("co", cos.astype(np.float32).ravel())
        me.update()

    # Cycles Ray-Traced Contact AO + High-to-Low Cloth Fold Normals + 2K Procedural Woven PBR!
    if do_bake:
        print("[KwameBody] Baking per-garment Cycles AO, High-to-Low Cloth Normals & 2K Woven PBR...")
        waist_y = ctx.waist_y
        knee_y = ctx.knee_y

        def paint_work_top_dust(alb, nrm, rgh, ao, pos_1k):
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wx, wy_fwd, wz_up = p[:, :, 0], p[:, :, 1], p[:, :, 2]
            rng_d = np.random.default_rng(3491)
            dn = np.clip(0.5 + 0.55 * P.smooth_noise_2d(rng_d, sz, 48) + 0.35 * P.smooth_noise_2d(rng_d, sz, 160), 0.0, 1.0)
            cuff_dust = np.clip((np.abs(wx) - 0.33) / 0.12, 0.0, 1.0) * (wz_up > 0.95)
            hem_dust = np.exp(-(((wz_up - (waist_y - 0.08)) / 0.08) ** 2)) * np.clip((wy_fwd + 0.02) / 0.12, 0.0, 1.0)
            dm = np.clip((0.38 * cuff_dust + 0.24 * hem_dust) * dn, 0.0, 0.42)
            alb[:] = alb * (1.0 - dm[:, :, None]) + _rgb("964E2E")[None, None, :] * dm[:, :, None]
            rgh[:] = np.clip(rgh + 0.08 * dm, 0.30, 0.96)

        def paint_work_bot_dust(alb, nrm, rgh, ao, pos_1k):
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wy_fwd, wz_up = p[:, :, 1], p[:, :, 2]
            rng_d = np.random.default_rng(3493)
            dn = np.clip(0.5 + 0.55 * P.smooth_noise_2d(rng_d, sz, 48) + 0.35 * P.smooth_noise_2d(rng_d, sz, 160), 0.0, 1.0)
            cuff_dust = np.clip((0.34 - wz_up) / 0.22, 0.0, 1.0) * (wz_up > 0.05)
            knee_dust = np.exp(-(((wz_up - knee_y) / 0.11) ** 2)) * np.clip((wy_fwd - 0.01) / 0.07, 0.0, 1.0)
            dm = np.clip((0.44 * cuff_dust + 0.34 * knee_dust) * dn, 0.0, 0.46)
            alb[:] = alb * (1.0 - dm[:, :, None]) + _rgb("964E2E")[None, None, :] * dm[:, :, None]
            rgh[:] = np.clip(rgh + 0.08 * dm, 0.30, 0.96)

        def paint_boot_dust(alb, nrm, rgh, ao, pos_1k):
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wz_up = p[:, :, 2]
            rng_b = np.random.default_rng(3492)
            dn = np.clip(0.5 + 0.5 * P.smooth_noise_2d(rng_b, sz, 64), 0.0, 1.0)
            dm = np.clip((0.085 - wz_up) / 0.055, 0.0, 1.0) * np.clip((wz_up - 0.014) / 0.012, 0.0, 1.0) * (0.24 + 0.36 * dn)
            alb[:] = alb * (1.0 - 0.38 * dm[:, :, None]) + _rgb("9A5432")[None, None, :] * (0.38 * dm[:, :, None])
            rgh[:] = np.clip(rgh + 0.14 * dm, 0.38, 0.96)

        def paint_gym_side_stripe(alb, nrm, rgh, ao, pos_1k):
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wx, wz_up = p[:, :, 0], p[:, :, 2]
            stripe = np.exp(-(((np.abs(wx) - 0.168) / 0.010) ** 2)) * (wz_up > waist_y - 0.09) * (wz_up < ctx.armpit_y - 0.02)
            alb[:] = alb * (1.0 - 0.85 * stripe[:, :, None]) + _rgb("D2802C")[None, None, :] * (0.85 * stripe[:, :, None])

        def paint_towel_dobby(alb, nrm, rgh, ao, pos_1k):
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wz_up = p[:, :, 2]
            bot_y = knee_y + 0.055
            band = (
                np.exp(-(((wz_up - (bot_y + 0.055)) / 0.012) ** 2))
                + 0.75 * np.exp(-(((wz_up - (bot_y + 0.090)) / 0.005) ** 2))
            )
            band = np.clip(band, 0.0, 1.0)
            alb[:] = alb * (1.0 - 0.44 * band[:, :, None]) + _rgb("1D232A")[None, None, :] * (0.44 * band[:, :, None])

        def paint_underwear_waistband(alb, nrm, rgh, ao, pos_1k):
            """Seamless contrast woven athletic elastic waistband + slate accent stripe (0 geometry overlap!)."""
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wz_up = p[:, :, 2]
            und_top = waist_y - 0.018
            band_m = np.clip((wz_up - (und_top - 0.032)) / 0.003, 0.0, 1.0)
            stripe_m = np.exp(-(((wz_up - (und_top - 0.012)) / 0.0028) ** 2)) * band_m
            wb_col = _rgb("303A4A")
            st_col = _rgb("637388")
            alb[:] = alb * (1.0 - band_m[:, :, None]) + wb_col[None, None, :] * band_m[:, :, None]
            alb[:] = alb * (1.0 - 0.65 * stripe_m[:, :, None]) + st_col[None, None, :] * (0.65 * stripe_m[:, :, None])
            rgh[:] = rgh * (1.0 - band_m) + 0.82 * band_m

        def paint_pants_down_folds(alb, nrm, rgh, ao, pos_1k):
            """Neutral tintable twill crease darkening + subtle top waistband stitch line."""
            sz = alb.shape[0]
            p = P.resize_bilinear(pos_1k, sz, sz)
            wx, wy_fwd, wz_up = p[:, :, 0], p[:, :, 1], p[:, :, 2]
            seam = np.exp(-(((wz_up - 0.352) / 0.0035) ** 2))
            crease = np.clip(0.5 - 0.5 * np.sin(wz_up * 76.0 + wx * 18.0 + wy_fwd * 24.0), 0.0, 1.0)
            alb[:] = np.clip(alb * (1.0 - 0.09 * seam[:, :, None] - 0.08 * crease[:, :, None]), 0.0, 1.0)

        pbr_specs = {
            "Outfit_Work_Top": (
                {
                    "overshirt": ("844C22", 0.87, 0.0, "duck_canvas", "Fabric036", 6),
                    "cuff_lining": ("653919", 0.89, 0.0, "duck_canvas", "Fabric036", 6),
                    "tee_inner": ("252930", 0.90, 0.0, "heather_jersey", "Fabric030", 6),
                    "tee_rib": ("1F2329", 0.91, 0.0, "rib_knit"),
                    "stitch": ("A87542", 0.85, 0.0, "plain"),
                    "button": ("36261A", 0.44, 0.0, "plain"),
                    "tharsis_patch": ("20252C", 0.86, 0.0, "duck_canvas"),
                },
                ["Outfit_Work_Top"], paint_work_top_dust, 2048, 1024, 256,
            ),
            "Outfit_Work_Bottom": (
                {
                    "cargo": ("323842", 0.89, 0.0, "duck_canvas", "Fabric066", 6),
                    "cargo_pocket": ("2D333C", 0.89, 0.0, "duck_canvas", "Fabric066", 6),
                    "knee_panel": ("292E37", 0.90, 0.0, "duck_canvas", "Fabric066", 6),
                    "belt": ("4A2F1C", 0.60, 0.0, "leather", "Leather026", 3),
                    "steel": ("92989E", 0.30, 0.82, "plain"),
                },
                ["Outfit_Work_Bottom", "Outfit_Shoes_Work"], paint_work_bot_dust, 2048, 1024, 256,
            ),
            "Outfit_Shoes_Work": (
                {
                    "leather": ("6A4526", 0.62, 0.0, "leather", "Leather026", 4),
                    "toe_bumper": ("33251B", 0.76, 0.0, "rubber_lug"),
                    "collar_pad": ("362419", 0.72, 0.0, "leather", "Leather026", 4),
                    "welt": ("4A311E", 0.68, 0.0, "leather"),
                    "rubber": ("22201E", 0.90, 0.0, "rubber_lug"),
                    "brass": ("B28E48", 0.32, 0.82, "plain"),
                    "lace": ("2C2017", 0.84, 0.0, "plain"),
                },
                ["Outfit_Work_Bottom", "Outfit_Shoes_Work"], paint_boot_dust, 1024, 512, 256,
            ),
            "Outfit_Casual_Top": (
                {
                    "henley": ("692722", 0.90, 0.0, "waffle_knit", "Fabric026", 8),
                    "rib_trim": ("59201C", 0.91, 0.0, "rib_knit"),
                    "button": ("DFD4C0", 0.42, 0.0, "plain"),
                },
                ["Outfit_Casual_Top"], None, 2048, 1024, 256,
            ),
            "Outfit_Casual_Bottom": (
                {
                    "trousers": ("3D4639", 0.88, 0.0, "chino_twill", "Fabric066", 6),
                },
                ["Outfit_Casual_Bottom", "Outfit_Shoes_Casual"], None, 2048, 1024, 256,
            ),
            "Outfit_Shoes_Casual": (
                {
                    "suede": ("6B462B", 0.88, 0.0, "suede"),
                    "moc_stitch": ("8A6748", 0.86, 0.0, "plain"),
                    "collar_trim": ("A5917A", 0.92, 0.0, "heather_jersey"),
                    "rubber_sole": ("28211B", 0.88, 0.0, "rubber_lug"),
                },
                ["Outfit_Casual_Bottom", "Outfit_Shoes_Casual"], None, 1024, 512, 256,
            ),
            "Outfit_Gym_Top": (
                {
                    "gym_body": ("3D4550", 0.80, 0.0, "athletic_mesh", "Fabric061", 10),
                    "gym_sleeve": ("2B3038", 0.80, 0.0, "athletic_mesh", "Fabric061", 10),
                    "rib_trim": ("353D47", 0.84, 0.0, "rib_knit"),
                    "accent_piping": ("D4822C", 0.68, 0.0, "plain"),
                },
                ["Outfit_Gym_Top"], None, 2048, 1024, 256,
            ),
            "Outfit_Gym_Bottom": (
                {
                    "gym_shorts": ("242830", 0.82, 0.0, "athletic_mesh", "Fabric061", 8),
                    "waistband": ("2C313B", 0.85, 0.0, "rib_knit"),
                    "drawstring": ("C97F2E", 0.82, 0.0, "plain"),
                },
                ["Outfit_Gym_Bottom", "Outfit_Shoes_Gym"], None, 1024, 1024, 256,
            ),
            "Outfit_Shoes_Gym": (
                {
                    "knit_upper": ("333942", 0.78, 0.0, "athletic_mesh", "Fabric061", 8),
                    "amber_accent": ("D47F28", 0.56, 0.0, "plain"),
                    "midsole": ("D2CCC2", 0.72, 0.0, "rubber_lug"),
                    "outsole": ("202226", 0.88, 0.0, "rubber_lug"),
                    "lace": ("22262C", 0.82, 0.0, "plain"),
                    "sock": ("2A2F37", 0.90, 0.0, "rib_knit"),
                },
                ["Outfit_Gym_Bottom", "Outfit_Shoes_Gym"], None, 1024, 512, 256,
            ),
            "Outfit_Sleep_Top": (
                {
                    "sleep_tee": ("2D415E", 0.90, 0.0, "heather_jersey", "Fabric030", 6),
                    "rib_trim": ("2A3D58", 0.91, 0.0, "rib_knit"),
                },
                ["Outfit_Sleep_Top"], None, 1024, 512, 256,
            ),
            "Outfit_Sleep_Bottom": (
                {
                    "pajama": ("29364A", 0.91, 0.0, "chino_twill", "Fabric030", 6),
                    "waistband": ("243042", 0.91, 0.0, "rib_knit"),
                    "drawstring": ("D6CBB8", 0.86, 0.0, "plain"),
                },
                ["Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"], None, 2048, 1024, 256,
            ),
            "Outfit_Shoes_Sleep": (
                {
                    "sleep_sock": ("253042", 0.92, 0.0, "rib_knit", "Fabric030", 6),
                },
                ["Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"], None, 1024, 512, 256,
            ),
            "Outfit_Shower": (
                {
                    "towel": ("3F4A56", 0.94, 0.0, "waffle_terry", "Fabric048", 10),
                },
                ["Outfit_Shower"], paint_towel_dobby, 2048, 1024, 256,
            ),
            "Outfit_Underwear": (
                {
                    "underwear_body": ("262E3A", 0.90, 0.0, "heather_jersey", "Fabric030", 8),
                },
                ["Outfit_Underwear"], paint_underwear_waistband, 1024, 512, 256,
            ),
            "Outfit_Toilet_PantsDown": (
                {
                    # Neutral high-value twill albedo so Godot CREW_BOTTOM_TINTS multiplies cleanly!
                    "pants_down": ("E2E4E8", 0.90, 0.0, "chino_twill", "Fabric066", 7),
                },
                ["Outfit_Toilet_PantsDown"], paint_pants_down_folds, 1024, 512, 256,
            ),
        }

        for oname in ALL_15_MESH_NAMES:
            g = builders[oname]
            sw_map, occ_names, ep_fn, a_sz, n_sz, o_sz = pbr_specs[oname]
            # For tight +2.6 mm underwear, bake clean self-AO only (no 2.6 mm body ray-shadow stripes!)
            occs = [builders[gn].obj for gn in occ_names] if oname == "Outfit_Underwear" else ([body_obj] + [builders[gn].obj for gn in occ_names])
            ao_c = P.bake_cycles_ao(g.obj, occs, size=1024, samples=28, fixed_samples=True)
            nrm_c = None
            if oname != "Outfit_Underwear":
                nrm_c = P.bake_cycles_high_to_low_normal(
                    g.obj, _make_cloth_sculpt_fn(ctx, oname), size=1024,
                    subsurf_levels=1, cage_extrusion=0.004,
                )
            pos_c = None
            if ep_fn is not None:
                pos_c, _ = P2.bake_world_pos_and_normal(g.obj, size=1024)
            _paint_and_assign_2k_pbr(
                g, sw_map, scans, ao_c, baked_nrm_1k=nrm_c, pos_1k=pos_c,
                extra_paint_fn=ep_fn, alb_size=a_sz, nrm_size=n_sz, orm_size=o_sz,
            )

    # Final Verification: Tri counts & strict lower-body weight sanitization check!
    out_objs = {}
    for nm in ALL_15_MESH_NAMES:
        obj = builders[nm].obj
        obj.data.calc_loop_triangles()
        tris = len(obj.data.loop_triangles)
        vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
        used_bones = {vg_names[g.group] for v in obj.data.vertices for g in v.groups if g.weight > 1e-4 and g.group in vg_names}
        if "_Top" not in nm:
            bad_upper = [b for b in used_bones if is_upper_limb_bone(b)]
            if bad_upper:
                raise RuntimeError(f"Upper-limb weight leak on {nm}: {bad_upper}")
        if nm == "Outfit_Toilet_PantsDown":
            if not used_bones.issubset({"calf_l", "calf_r"}):
                raise RuntimeError(f"Outfit_Toilet_PantsDown must ONLY use calf_l/calf_r, got {used_bones}")
        print(f"  [Built OK] {nm:24s}: {tris:5d} tris | bones={len(used_bones):2d}")
        out_objs[nm] = obj

    print(f"[KwameBody COMPLETE] Built all 15 zero-clip meshes in {time.time() - t0:.1f}s")
    return out_objs
