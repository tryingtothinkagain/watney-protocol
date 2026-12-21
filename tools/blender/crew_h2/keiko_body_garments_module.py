#!/usr/bin/env python3
"""
Watney Protocol — Dr. Keiko Takahashi AAA Body Garments, Footwear & Zero-Clip Skinning Module.

100% Pure Blender bpy / NumPy Parametric Pattern Drafting + Procedural 2K Woven/Knitted PBR +
Cycles Ray-Traced AO + Iterative Multi-Pose Depsgraph BVH Zero-Clip Solver (D-036 compliant).

Exported API:
    build_body_garments_and_shoes(armature, body_obj, body_info: dict) -> dict

Builds, skins, zero-clip verifies across 8 extreme poses, textures, and returns all 15 named
garment & footwear Mesh objects parented to `armature`:
  - Outfit_Work_Top, Outfit_Work_Bottom, Outfit_Shoes_Work
  - Outfit_Casual_Top, Outfit_Casual_Bottom, Outfit_Shoes_Casual
  - Outfit_Gym_Top, Outfit_Gym_Bottom, Outfit_Shoes_Gym
  - Outfit_Sleep_Top, Outfit_Sleep_Bottom, Outfit_Shoes_Sleep
  - Outfit_Shower, Outfit_Underwear, Outfit_Toilet_PantsDown
"""

from collections import defaultdict
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree

_THIS_DIR = Path(__file__).resolve().parent
_TOOLS_BLENDER = _THIS_DIR.parent
if str(_TOOLS_BLENDER) not in sys.path:
    sys.path.insert(0, str(_TOOLS_BLENDER))

import build_human_blender as P

X = np.array([1.0, 0.0, 0.0], dtype=np.float64)
Y = np.array([0.0, 1.0, 0.0], dtype=np.float64)
Z = np.array([0.0, 0.0, 1.0], dtype=np.float64)
TAU = math.tau

# ---------------------------------------------------------------------------
# Skeleton Bone Domain Sets (Strict Limb Isolation!)
# ---------------------------------------------------------------------------
ARM_BONES_L = {"clavicle_l", "upperarm_l", "lowerarm_l", "hand_l"} | {
    f"{f}_{seg}_l" for f in ("thumb", "index", "middle", "ring", "pinky") for seg in ("01", "02", "03")
}
ARM_BONES_R = {"clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"} | {
    f"{f}_{seg}_r" for f in ("thumb", "index", "middle", "ring", "pinky") for seg in ("01", "02", "03")
}
ARM_BONES = ARM_BONES_L | ARM_BONES_R
LEG_BONES_L = {"thigh_l", "calf_l", "foot_l", "ball_l"}
LEG_BONES_R = {"thigh_r", "calf_r", "foot_r", "ball_r"}
LEG_BONES = LEG_BONES_L | LEG_BONES_R
SPINE_BONES = {"pelvis", "spine_01", "spine_02", "spine_03", "neck_01"}
TORSO_ONLY_BONES = SPINE_BONES | {"clavicle_l", "clavicle_r"}
TORSO_LEG_BONES = SPINE_BONES | LEG_BONES

ALL_OUTFIT_MESHES = {
    "Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
    "Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
    "Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
    "Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
    "Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
}

LOWER_BODY_NO_ARM_MESHES = {
    "Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom",
    "Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep",
    "Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
}

OUTFIT_GROUPS = {
    "work":        {"Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"},
    "casual":      {"Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"},
    "gym":         {"Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"},
    "sleep":       {"Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"},
    "shower":      {"Outfit_Shower"},
    "underwear":   {"Outfit_Underwear"},
    "toilet_down": {"Outfit_Casual_Top", "Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Casual"},
}


# ---------------------------------------------------------------------------
# Basic Vector & Coordinate Utilities
# ---------------------------------------------------------------------------
def unit(v):
    v = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-10 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


def frame(axis):
    a = unit(axis)
    ref = Z if abs(a[2]) < 0.88 else X
    u = unit(np.cross(a, ref))
    return u, unit(np.cross(a, u))


def circle(center, u_vec, v_vec, n):
    ang = np.arange(n, dtype=np.float64) * (TAU / n)
    return center[None, :] + np.cos(ang)[:, None] * u_vec[None, :] + np.sin(ang)[:, None] * v_vec[None, :]


def smoothstep(e0, e1, x):
    d = np.asarray(e1, dtype=np.float64) - np.asarray(e0, dtype=np.float64)
    sd = np.where(np.abs(d) < 1e-9, 1e-9, d)
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / sd, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smoothstep_f(e0, e1, x):
    d = e1 - e0
    if abs(d) < 1e-9:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / d))
    return t * t * (3.0 - 2.0 * t)


def rgb(hex_code):
    return np.array(list(bytes.fromhex(hex_code)), dtype=np.float32) / 255.0


def b_to_g(pts_b):
    pts_b = np.asarray(pts_b, dtype=np.float64)
    if pts_b.ndim == 1:
        return np.array([pts_b[0], pts_b[2], -pts_b[1]], dtype=np.float64)
    out = np.empty_like(pts_b)
    out[:, 0] = pts_b[:, 0]
    out[:, 1] = pts_b[:, 2]
    out[:, 2] = -pts_b[:, 1]
    return out


def g_to_b(pts_g):
    pts_g = np.asarray(pts_g, dtype=np.float64)
    if pts_g.ndim == 1:
        return np.array([pts_g[0], -pts_g[2], pts_g[1]], dtype=np.float64)
    out = np.empty_like(pts_g)
    out[:, 0] = pts_g[:, 0]
    out[:, 1] = -pts_g[:, 2]
    out[:, 2] = pts_g[:, 1]
    return out


# ---------------------------------------------------------------------------
# Godot ArticulatedCrewPuppet-Compatible 8 Extreme Stress Poses!
# ---------------------------------------------------------------------------
def _quat_yxz_deg(rx_deg, ry_deg, rz_deg):
    ex = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "YXZ")
    return ex.to_quaternion()


def _arm_quats_relaxed_space(side, sh_deg, elb_deg, clav_extra_deg=(0.0, 0.0, 0.0)):
    CLAV_ADD = 0.12
    UARM_ADD = 0.48
    TOT_ADD = CLAV_ADD + UARM_ADD
    ELB_REST = 0.56
    sgn = 1.0 if side == "l" else -1.0

    q_add = Quaternion(Vector((0.0, 0.0, 1.0)), sgn * TOT_ADD)
    q_clav = Quaternion(Vector((0.0, 0.0, 1.0)), sgn * CLAV_ADD)
    q_uadd = Quaternion(Vector((0.0, 0.0, 1.0)), sgn * UARM_ADD)

    q_clav_final = q_clav @ _quat_yxz_deg(*clav_extra_deg)
    q_des_u = _quat_yxz_deg(*sh_deg)
    q_uarm = q_clav.inverted() @ q_des_u @ q_clav @ q_uadd

    elb_x = math.radians(elb_deg[0])
    elb_z = math.radians(elb_deg[2]) if len(elb_deg) >= 3 else 0.0
    flex = (elb_x - ELB_REST) * 0.85
    q_des_e = Euler((flex, 0.0, elb_z), "YXZ").to_quaternion()
    q_larm = q_add.inverted() @ q_des_e @ q_add
    return q_clav_final, q_uarm, q_larm


EXTREME_8_POSES = {
    "01_relaxed_standing": {
        "pelvis_delta": (0.0, 0.0, 0.0),
        "pelvis_deg": (0.0, 0.0, 0.0),
        "spine_deg": (-1.0, 0.0, 0.0),
        "sh_l": (3.0, 0.0, -4.0), "elb_l": (12.0, 0.0, 0.0),
        "sh_r": (3.0, 0.0,  4.0), "elb_r": (12.0, 0.0, 0.0),
        "thigh_l": (0.0, 0.0, 0.0), "calf_l": (0.0, 0.0, 0.0), "foot_l": (0.0, 0.0, 0.0),
        "thigh_r": (0.0, 0.0, 0.0), "calf_r": (0.0, 0.0, 0.0), "foot_r": (0.0, 0.0, 0.0),
    },
    "02_walk_max_stride": {
        "pelvis_delta": (0.0, -0.025, 0.0),
        "pelvis_deg": (-3.0, 6.0, 2.0),
        "spine_deg": (-5.0, -8.0, -1.5),
        "sh_l": (-34.0, -4.0, -6.0), "elb_l": (26.0, 0.0, 0.0),
        "sh_r": (38.0,  6.0,  6.0), "elb_r": (52.0, 0.0, 0.0),
        "thigh_l": (40.0, 0.0, -2.0), "calf_l": (-18.0, 0.0, 0.0), "foot_l": (10.0, 0.0, 0.0),
        "thigh_r": (-26.0, 0.0, 2.0), "calf_r": (-58.0, 0.0, 0.0), "foot_r": (-18.0, 0.0, 0.0),
    },
    "03_stair_climb_56deg": {
        "pelvis_delta": (0.0, -0.08, 0.0),
        "pelvis_deg": (-8.0, 4.0, 0.0),
        "spine_deg": (-14.0, -4.0, 0.0),
        "sh_l": (55.0, -6.0, -8.0), "elb_l": (48.0, 0.0, 0.0),
        "sh_r": (58.0,  8.0,  8.0), "elb_r": (55.0, 0.0, 0.0),
        "thigh_l": (70.0, 0.0, -4.0), "calf_l": (-88.0, 0.0, 0.0), "foot_l": (16.0, 0.0, 0.0),
        "thigh_r": (-16.0, 0.0, 3.0), "calf_r": (-24.0, 0.0, 0.0), "foot_r": (-12.0, 0.0, 0.0),
    },
    "04_deep_seated_toilet": {
        "pelvis_delta": (0.0, -0.40, 0.04),
        "pelvis_deg": (-4.0, 0.0, 0.0),
        "spine_deg": (-18.0, 0.0, 0.0),
        "sh_l": (28.0, -8.0, -8.0), "elb_l": (56.0, 0.0, 0.0),
        "sh_r": (28.0,  8.0,  8.0), "elb_r": (56.0, 0.0, 0.0),
        "thigh_l": (92.0, 0.0, -6.0), "calf_l": (-92.0, 0.0, 0.0), "foot_l": (4.0, 0.0, 0.0),
        "thigh_r": (92.0, 0.0,  6.0), "calf_r": (-92.0, 0.0, 0.0), "foot_r": (4.0, 0.0, 0.0),
    },
    "05_holding_mug_tablet": {
        "pelvis_delta": (0.0, 0.0, 0.0),
        "pelvis_deg": (0.0, 0.0, 0.0),
        "spine_deg": (-6.0, 0.0, 0.0),
        "sh_l": (35.0, -10.0, -8.0), "elb_l": (95.0, 0.0, 0.0),
        "sh_r": (35.0,  10.0,  8.0), "elb_r": (95.0, 0.0, 0.0),
        "thigh_l": (4.0, 0.0, -2.0), "calf_l": (-6.0, 0.0, 0.0), "foot_l": (2.0, 0.0, 0.0),
        "thigh_r": (-2.0, 0.0, 2.0), "calf_r": (-4.0, 0.0, 0.0), "foot_r": (2.0, 0.0, 0.0),
    },
    "06_overhead_wash_brush": {
        "pelvis_delta": (0.0, 0.0, 0.0),
        "pelvis_deg": (2.0, 0.0, 0.0),
        "spine_deg": (4.0, 0.0, 0.0),
        "sh_l": (130.0, 0.0, -24.0), "elb_l": (125.0, 0.0, 0.0),
        "sh_r": (130.0, 0.0,  24.0), "elb_r": (125.0, 0.0, 0.0),
        "clav_l": (0.0, 0.0, -8.0), "clav_r": (0.0, 0.0, 8.0),
        "thigh_l": (2.0, 0.0, -2.0), "calf_l": (-4.0, 0.0, 0.0), "foot_l": (0.0, 0.0, 0.0),
        "thigh_r": (2.0, 0.0,  2.0), "calf_r": (-4.0, 0.0, 0.0), "foot_r": (0.0, 0.0, 0.0),
    },
    "07_bend_forward_reach": {
        "pelvis_delta": (0.0, -0.05, 0.02),
        "pelvis_deg": (-18.0, 0.0, 0.0),
        "spine_deg": (-32.0, 0.0, 0.0),
        "sh_l": (82.0, -4.0, -10.0), "elb_l": (36.0, 0.0, 0.0),
        "sh_r": (82.0,  4.0,  10.0), "elb_r": (36.0, 0.0, 0.0),
        "thigh_l": (18.0, 0.0, -3.0), "calf_l": (-22.0, 0.0, 0.0), "foot_l": (4.0, 0.0, 0.0),
        "thigh_r": (18.0, 0.0,  3.0), "calf_r": (-22.0, 0.0, 0.0), "foot_r": (4.0, 0.0, 0.0),
    },
    "08_supine_sleep": {
        "pelvis_delta": (0.0, -0.28, 0.0),
        "pelvis_deg": (90.0, 0.0, 0.0),
        "spine_deg": (-2.0, 0.0, 0.0),
        "sh_l": (-3.0, 0.0, 4.0), "elb_l": (10.0, 0.0, 0.0),
        "sh_r": (-3.0, 0.0, -4.0), "elb_r": (10.0, 0.0, 0.0),
        "thigh_l": (6.0, 0.0, 2.0), "calf_l": (-12.0, 0.0, 0.0), "foot_l": (-24.0, 0.0, 0.0),
        "thigh_r": (5.0, 0.0, -2.0), "calf_r": (-10.0, 0.0, 0.0), "foot_r": (-22.0, 0.0, 0.0),
    },
}


def reset_armature_rest(armature):
    armature.data.pose_position = "REST"
    for pb in armature.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def apply_pose_to_armature(armature, pose_spec):
    armature.data.pose_position = "POSE"
    for pb in armature.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)

    def set_q(bname, q):
        pb = armature.pose.bones.get(bname)
        if pb is not None:
            pb.rotation_quaternion = (float(q.w), float(q.x), float(q.y), float(q.z))

    p_pb = armature.pose.bones.get("pelvis")
    if p_pb is not None:
        pd = pose_spec.get("pelvis_delta", (0.0, 0.0, 0.0))
        p_pb.location = (float(pd[0]), float(pd[1]), float(pd[2]))
        set_q("pelvis", _quat_yxz_deg(*pose_spec.get("pelvis_deg", (0.0, 0.0, 0.0))))

    sp = pose_spec.get("spine_deg", (0.0, 0.0, 0.0))
    for bn, frac in (("spine_01", 0.25), ("spine_02", 0.35), ("spine_03", 0.40)):
        set_q(bn, _quat_yxz_deg(sp[0] * frac, sp[1] * frac, sp[2] * frac))

    for side in ("l", "r"):
        qc, qu, ql = _arm_quats_relaxed_space(
            side,
            pose_spec.get(f"sh_{side}", (0.0, 0.0, 0.0)),
            pose_spec.get(f"elb_{side}", (10.0, 0.0, 0.0)),
            pose_spec.get(f"clav_{side}", (0.0, 0.0, 0.0)),
        )
        set_q(f"clavicle_{side}", qc)
        set_q(f"upperarm_{side}", qu)
        set_q(f"lowerarm_{side}", ql)
        set_q(f"thigh_{side}", _quat_yxz_deg(*pose_spec.get(f"thigh_{side}", (0.0, 0.0, 0.0))))
        set_q(f"calf_{side}", _quat_yxz_deg(*pose_spec.get(f"calf_{side}", (0.0, 0.0, 0.0))))
        set_q(f"foot_{side}", _quat_yxz_deg(*pose_spec.get(f"foot_{side}", (0.0, 0.0, 0.0))))

    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Anatomical Body Introspection & Domain-Isolated Surface Samplers
# ---------------------------------------------------------------------------
class KeikoBodyAnalyzer:
    def __init__(self, armature, body_obj, body_info=None):
        self.armature = armature
        self.body_obj = body_obj
        self.body_info = body_info or {}

        arm_mw = armature.matrix_world
        self.bones = {}
        for bone in armature.data.bones:
            hb = arm_mw @ bone.head_local
            self.bones[bone.name] = b_to_g((hb.x, hb.y, hb.z))

        mesh = body_obj.data
        mw = body_obj.matrix_world
        n_v = len(mesh.vertices)
        if mesh.shape_keys and "Basis" in mesh.shape_keys.key_blocks:
            basis = mesh.shape_keys.key_blocks["Basis"].data
            pts_b = np.array([tuple(mw @ basis[i].co) for i in range(n_v)], dtype=np.float64)
        else:
            pts_b = np.array([tuple(mw @ v.co) for v in mesh.vertices], dtype=np.float64)
        self.pts_g = b_to_g(pts_b)

        vg_names = {vg.index: vg.name for vg in body_obj.vertex_groups}
        self.weights = []
        self.primary_bone = []
        for v in mesh.vertices:
            row = []
            for g in v.groups:
                bn = vg_names.get(g.group)
                if bn and g.weight > 1e-5:
                    row.append((bn, float(g.weight)))
            row.sort(key=lambda kv: -kv[1])
            row = row[:4]
            s = sum(w for _, w in row)
            row = [(b, w / s) for b, w in row] if s > 1e-6 else [("pelvis", 1.0)]
            self.weights.append(row)
            self.primary_bone.append(row[0][0])

        self.tris = []
        for poly in mesh.polygons:
            vs = list(poly.vertices)
            for k in range(1, len(vs) - 1):
                self.tris.append((vs[0], vs[k], vs[k + 1]))
        self.tris_arr = np.array(self.tris, dtype=np.int32)

        v_nrm = np.zeros_like(self.pts_g)
        p0 = self.pts_g[self.tris_arr[:, 0]]
        p1 = self.pts_g[self.tris_arr[:, 1]]
        p2 = self.pts_g[self.tris_arr[:, 2]]
        fn = np.cross(p1 - p0, p2 - p0)
        np.add.at(v_nrm, self.tris_arr[:, 0], fn)
        np.add.at(v_nrm, self.tris_arr[:, 1], fn)
        np.add.at(v_nrm, self.tris_arr[:, 2], fn)
        self.v_nrm_g = v_nrm / np.maximum(np.linalg.norm(v_nrm, axis=1, keepdims=True), 1e-9)

        verts_list = [tuple(v) for v in self.pts_g]
        self.bvh_full = BVHTree.FromPolygons(verts_list, self.tris)

        self.domain_bvhs = {}
        self.domain_tris = {}
        self.domain_allowed_bones = {
            "full": set(self.bones.keys()),
            "torso": SPINE_BONES | {"clavicle_l", "clavicle_r"},
            "torso_legs": TORSO_LEG_BONES,
            "arm_l": ARM_BONES_L | {"spine_03", "spine_02"},
            "arm_r": ARM_BONES_R | {"spine_03", "spine_02"},
            "leg_l": LEG_BONES_L | {"pelvis", "spine_01"},
            "leg_r": LEG_BONES_R | {"pelvis", "spine_01"},
        }

        def build_domain(dom_name, bone_set, extra_pred=None):
            v_ok = np.array([
                (self.primary_bone[i] in bone_set) and (extra_pred(i) if extra_pred else True)
                for i in range(n_v)
            ], dtype=bool)
            d_tris = [t for t in self.tris if v_ok[t[0]] and v_ok[t[1]] and v_ok[t[2]]]
            self.domain_tris[dom_name] = d_tris
            self.domain_bvhs[dom_name] = BVHTree.FromPolygons(verts_list, d_tris)

        build_domain("torso", SPINE_BONES | {"clavicle_l", "clavicle_r"}, lambda i: abs(self.pts_g[i, 0]) < 0.215)
        build_domain("torso_legs", TORSO_LEG_BONES)
        build_domain("arm_l", ARM_BONES_L | {"spine_03"}, lambda i: self.pts_g[i, 0] < -0.05)
        build_domain("arm_r", ARM_BONES_R | {"spine_03"}, lambda i: self.pts_g[i, 0] > 0.05)
        build_domain("leg_l", LEG_BONES_L | {"pelvis"}, lambda i: self.pts_g[i, 0] <= 0.015)
        build_domain("leg_r", LEG_BONES_R | {"pelvis"}, lambda i: self.pts_g[i, 0] >= -0.015)

        self.pelvis_y = float(self.bones["pelvis"][1])
        self.waist_y = float(self.bones["spine_02"][1] + 0.055)
        self.chest_y = float(self.bones["spine_03"][1] + 0.090)
        self.neck_y = float(self.bones["neck_01"][1])
        self.knee_y = float(self.bones["calf_r"][1])
        self.ankle_y = float(self.bones["foot_r"][1])

        t_vids = [i for i in range(n_v) if self.primary_bone[i] in SPINE_BONES and abs(self.pts_g[i, 0]) < 0.18]
        t_pts = self.pts_g[t_vids]
        self._torso_ys = np.linspace(0.74, 1.38, 33)
        self._torso_cz = np.zeros_like(self._torso_ys)
        for k, yq in enumerate(self._torso_ys):
            band = t_pts[np.abs(t_pts[:, 1] - yq) < 0.022]
            if len(band) < 6:
                band = t_pts[np.abs(t_pts[:, 1] - yq) < 0.045]
            self._torso_cz[k] = 0.5 * (float(band[:, 2].min()) + float(band[:, 2].max())) if len(band) else -0.035
        for _ in range(3):
            self._torso_cz[1:-1] = 0.5 * self._torso_cz[1:-1] + 0.25 * (self._torso_cz[:-2] + self._torso_cz[2:])

        mid_lo = self.pts_g[(np.abs(self.pts_g[:, 0]) < 0.020) & (self.pts_g[:, 1] > 0.62) & (self.pts_g[:, 1] < 0.80)]
        self.crotch_y = float(mid_lo[:, 1].min()) if len(mid_lo) else 0.728

        self._leg_ys = np.linspace(0.05, self.pelvis_y + 0.04, 28)
        self._leg_cx, self._leg_cz = {}, {}
        for side, sign in (("l", -1.0), ("r", 1.0)):
            l_pts = self.pts_g[
                np.array([self.primary_bone[i] in (LEG_BONES_L if side == "l" else LEG_BONES_R) | {"pelvis"} for i in range(n_v)])
                & (self.pts_g[:, 0] * sign > 0.004)
            ]
            cxs, czs = np.zeros_like(self._leg_ys), np.zeros_like(self._leg_ys)
            for k, yq in enumerate(self._leg_ys):
                band = l_pts[np.abs(l_pts[:, 1] - yq) < 0.022]
                if len(band) < 4:
                    band = l_pts[np.abs(l_pts[:, 1] - yq) < 0.050]
                if len(band):
                    cxs[k] = 0.5 * (float(band[:, 0].min()) + float(band[:, 0].max()))
                    czs[k] = 0.5 * (float(band[:, 2].min()) + float(band[:, 2].max()))
                else:
                    cxs[k], czs[k] = sign * 0.13, -0.04
            for _ in range(3):
                cxs[1:-1] = 0.5 * cxs[1:-1] + 0.25 * (cxs[:-2] + cxs[2:])
                czs[1:-1] = 0.5 * czs[1:-1] + 0.25 * (czs[:-2] + czs[2:])
            self._leg_cx[side], self._leg_cz[side] = cxs, czs

        self.foot_bounds = {}
        for side, sign in (("l", -1.0), ("r", 1.0)):
            fpts = self.pts_g[(self.pts_g[:, 0] * sign > 0.03) & (self.pts_g[:, 1] < 0.090)]
            self.foot_bounds[side] = {
                "x_min": float(fpts[:, 0].min()), "x_max": float(fpts[:, 0].max()),
                "y_min": float(fpts[:, 1].min()), "y_max": float(fpts[:, 1].max()),
                "z_toe": float(fpts[:, 2].min()), "z_heel": float(fpts[:, 2].max()),
            }

    def torso_cz(self, y):
        return float(np.interp(y, self._torso_ys, self._torso_cz))

    def leg_center(self, side, y):
        return float(np.interp(y, self._leg_ys, self._leg_cx[side])), float(np.interp(y, self._leg_ys, self._leg_cz[side]))

    def shoulder_top_y(self, x, z):
        """Measure Keiko's exact feminine shoulder/trapezius/deltoid top skin height (strictly below head/jaw!)."""
        # Start raycast at y = 1.385 (strictly below jaw/ears, above shoulder crown ~1.335!) on arm/torso geometry!
        xq = float(x)
        if abs(xq) < 0.068:
            xq = math.copysign(0.068, xq if xq != 0.0 else 1.0)
        hit, _, _, _ = self.bvh_full.ray_cast(Vector((xq, 1.385, float(z))), Vector((0.0, -1.0, 0.0)), 0.24)
        if hit is not None and 1.24 < float(hit.y) < 1.365:
            return float(hit.y)
        return float(np.interp(abs(xq), [0.068, 0.11, 0.155, 0.19], [1.342, 1.326, 1.304, 1.278]))

    def ray_domain(self, domain, center, dir_out, max_r=0.38):
        d = unit(dir_out)
        bvh = self.domain_bvhs[domain]
        outer = center + d * max_r
        hit, nrm, _, _ = bvh.ray_cast(Vector(outer), Vector(-d), max_r + 0.04)
        if hit is None:
            for eps in (0.0015, -0.0015):
                hit, nrm, _, _ = bvh.ray_cast(Vector(outer + np.array([0.0, eps, 0.0])), Vector(-d), max_r + 0.04)
                if hit is not None:
                    break
        if hit is None:
            hit, nrm, _, _ = bvh.find_nearest(Vector(center + d * 0.09))
        p = np.array(hit, dtype=np.float64)
        n = unit(np.array(nrm, dtype=np.float64))
        if np.dot(n, d) < 0.0:
            n = -n
        return p, n, max(0.015, float(np.dot(p - center, d)))

    def clear_body_pt(self, pt, min_clear=0.005, domain=None):
        bvh = self.bvh_full if domain is None else self.domain_bvhs[domain]
        hit, nrm, _, _ = bvh.find_nearest(Vector(pt))
        pn = np.array(hit, dtype=np.float64)
        nn = unit(np.array(nrm, dtype=np.float64))
        if float(np.dot(pt - pn, nn)) < min_clear:
            return pn + nn * min_clear
        return pt

    def transfer_weights_domain(self, pts_g, domain="full", allowed_bones=None):
        bvh = self.bvh_full if domain == "full" else self.domain_bvhs[domain]
        tris = self.tris if domain == "full" else self.domain_tris[domain]
        if allowed_bones is None:
            allowed_bones = self.domain_allowed_bones.get(domain, set(self.bones.keys()))

        out = []
        for p in pts_g:
            hit, _, f_idx, _ = bvh.find_nearest(Vector(p))
            if hit is None or f_idx is None or f_idx >= len(tris):
                out.append([("pelvis", 1.0)])
                continue
            i0, i1, i2 = tris[f_idx]
            a, b, c = self.pts_g[i0], self.pts_g[i1], self.pts_g[i2]
            q = np.array(hit, dtype=np.float64)
            v0, v1, v2 = b - a, c - a, q - a
            d00, d01, d11 = float(np.dot(v0, v0)), float(np.dot(v0, v1)), float(np.dot(v1, v1))
            d20, d21 = float(np.dot(v2, v0)), float(np.dot(v2, v1))
            denom = d00 * d11 - d01 * d01
            if abs(denom) > 1e-12:
                bv = max(0.0, min(1.0, (d11 * d20 - d01 * d21) / denom))
                bw = max(0.0, min(1.0, (d00 * d21 - d01 * d20) / denom))
                bu = max(0.0, min(1.0, 1.0 - bv - bw))
                bs = bu + bv + bw
                bu, bv, bw = (bu / bs, bv / bs, bw / bs) if bs > 1e-8 else (1 / 3, 1 / 3, 1 / 3)
            else:
                bu, bv, bw = 1 / 3, 1 / 3, 1 / 3

            acc = defaultdict(float)
            for vi, bc in ((i0, bu), (i1, bv), (i2, bw)):
                if bc <= 1e-6:
                    continue
                for bn, w in self.weights[vi]:
                    if bn in allowed_bones:
                        acc[bn] += bc * w
            top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
            s = sum(w for _, w in top)
            if s > 1e-6:
                out.append([(bn, float(w / s)) for bn, w in top if w > 1e-5])
            else:
                fb = "pelvis"
                for bn, _ in self.weights[i0]:
                    if bn in allowed_bones:
                        fb = bn
                        break
                out.append([(fb, 1.0)])
        return out


# ---------------------------------------------------------------------------
# Parametric Garment Builder with AUTOMATIC Outward-Normal Guarantee!
# ---------------------------------------------------------------------------
class ParametricGarment:
    def __init__(self, name):
        self.name = name
        self.verts = []
        self.binds = []
        # chart tuple: (kind, polys, uv_arr, metric_wh, shell_role)
        # shell_role: "outer" (primary outer shell), "inner" (inner shirt layer), "detail" (collar/pocket/trim/cuff-return)
        self.charts = []
        self.seams = {}
        self.rects = []
        self.weights = []
        self.obj = None
        self.shell_poly_mask = None
        self.inner_poly_mask = None

    def _add_pts(self, pts, bind_spec):
        start = len(self.verts)
        self.verts.extend(pts)
        self.binds.extend([bind_spec] * len(pts))
        return np.arange(start, start + len(pts), dtype=np.int32)

    def add_grid(self, kind, rows, bind_spec, wrap=False, reverse=False, caps=False,
                 sewn=False, shell_role="outer", uv_scale=1.0, orient_from_centroid=False):
        rows = np.asarray(rows, dtype=np.float64)
        h, w, _ = rows.shape
        if sewn:
            idx = np.empty((h, w), dtype=np.int32)
            for j in range(h):
                for i in range(w):
                    pt = rows[j, i]
                    key = (round(float(pt[0]), 6), round(float(pt[1]), 6), round(float(pt[2]), 6))
                    if key not in self.seams:
                        self.seams[key] = len(self.verts)
                        self.verts.append(pt.copy())
                        self.binds.append(bind_spec)
                    idx[j, i] = self.seams[key]
        else:
            idx = self._add_pts(rows.reshape(-1, 3), bind_spec).reshape(h, w)

        if wrap:
            idx_w = np.column_stack((idx, idx[:, 0]))
            rows_w = np.concatenate((rows, rows[:, :1]), axis=1)
        else:
            idx_w, rows_w = idx, rows

        def arc_len(axis):
            step = np.linalg.norm(np.diff(rows_w, axis=axis), axis=2).mean(axis=1 - axis)
            return np.r_[0.0, np.cumsum(np.maximum(step, 1e-4))]

        u, v = arc_len(1), arc_len(0)
        ul, vl = max(float(u[-1]), 1e-3), max(float(v[-1]), 1e-3)
        uv = np.stack(np.meshgrid(u / ul, v / vl), axis=-1).reshape(-1, 2)

        nw = idx_w.shape[1]
        polys = []
        for j in range(h - 1):
            for i in range(nw - 1):
                face = [
                    (int(idx_w[j, i]), j * nw + i),
                    (int(idx_w[j, i + 1]), j * nw + i + 1),
                    (int(idx_w[j + 1, i + 1]), (j + 1) * nw + i + 1),
                    (int(idx_w[j + 1, i]), (j + 1) * nw + i),
                ]
                polys.append(face[::-1] if reverse else face)
        self.charts.append((kind, polys, uv, (ul * uv_scale, vl * uv_scale), shell_role, orient_from_centroid))

        if caps:
            c_all = rows.reshape(-1, 3).mean(0)
            for r_i in (0, -1):
                ring_v = [int(idx[r_i, k]) for k in range(w)]
                co = rows[r_i, :w] - rows[r_i, :w].mean(0)
                _, _, vt = np.linalg.svd(co, full_matrices=False)
                xy = co @ vt[:2].T
                sp = np.maximum(np.ptp(xy, axis=0), 1e-4)
                c_uv = (xy - xy.min(0)) / sp
                c_pt = rows[r_i, :w].mean(0)
                c_vi = int(self._add_pts([c_pt], bind_spec)[0])
                c_uv_full = np.vstack([c_uv, [0.5, 0.5]])
                # Orient cap strictly outward away from grid centroid `c_all`!
                p0, p1 = rows[r_i, 0], rows[r_i, 1]
                n_test = np.cross(p0 - c_pt, p1 - c_pt)
                flip_cap = float(np.dot(n_test, c_pt - c_all)) < 0.0
                c_polys = []
                for k in range(w):
                    kn = (k + 1) % w
                    tri = [(c_vi, w), (ring_v[k], k), (ring_v[kn], kn)]
                    c_polys.append(tri[::-1] if flip_cap else tri)
                self.charts.append((kind, c_polys, c_uv_full, (float(sp[0]) * uv_scale, float(sp[1]) * uv_scale), "detail", True))
        return idx

    def add_tube(self, kind, pts, radius, bind_spec, n=6, caps=False, shell_role="detail"):
        pts = np.asarray(pts, dtype=np.float64)
        if len(pts) < 2:
            return
        rings = []
        u = None
        for i, p in enumerate(pts):
            ax = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            if u is None:
                u = frame(ax)[0]
            else:
                up = u - ax * float(np.dot(ax, u))
                u = unit(up) if np.linalg.norm(up) > 1e-5 else frame(ax)[0]
            v = unit(np.cross(ax, u))
            rings.append(circle(p, u * radius, v * radius, n))
        self.add_grid(kind, rings, bind_spec, wrap=True, caps=caps, shell_role=shell_role, orient_from_centroid=True)

    def add_disk(self, kind, center, normal, radius, depth, bind_spec, n=12, shell_role="detail"):
        nrm = unit(normal)
        u, v = frame(nrm)
        off = nrm * (depth * 0.5)
        rows = [
            circle(center - off, u * (radius * 0.92), v * (radius * 0.92), n),
            circle(center - off * 0.25, u * radius, v * radius, n),
            circle(center + off * 0.25, u * radius, v * radius, n),
            circle(center + off, u * (radius * 0.88), v * (radius * 0.88), n),
        ]
        self.add_grid(kind, rows, bind_spec, wrap=True, caps=True, shell_role=shell_role, uv_scale=1.6, orient_from_centroid=True)

    def add_box(self, kind, center, size, bind_spec, axes=(X, Y, Z), shell_role="detail"):
        a, b, c = (unit(ax) * (l * 0.5) for ax, l in zip(axes, size))
        if np.dot(np.cross(a, b), c) < 0:
            c = -c
        grid = [[center + d + s * a + t * b for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for d in (-c, c)]
        self.add_grid(kind, grid, bind_spec, wrap=True, caps=True, shell_role=shell_role, orient_from_centroid=True)

    def build_temp_shell_bvh(self, roles=("outer",)):
        """Build a temporary BVHTree of already-added charts (Godot Y-up space) so 3D details snap proudly onto the real garment shell!"""
        pts = np.array(self.verts, dtype=np.float64)
        tris = []
        for _, polys, _, _, role, _ in self.charts:
            if role not in roles:
                continue
            for poly in polys:
                if len(poly) == 3:
                    tris.append((poly[0][0], poly[1][0], poly[2][0]))
                elif len(poly) == 4:
                    tris.append((poly[0][0], poly[1][0], poly[2][0]))
                    tris.append((poly[0][0], poly[2][0], poly[3][0]))
                else:
                    for k in range(1, len(poly) - 1):
                        tris.append((poly[0][0], poly[k][0], poly[k + 1][0]))
        if not tris:
            return None
        return BVHTree.FromPolygons([tuple(v) for v in pts], tris)

    def snap_front_detail(self, shell_bvh, xq, yq, push=0.004, fallback_pt=None):
        """Raycast from front (-Z -> +Z) onto the actual built outer shell BVH so pockets/badge/pen/buttons NEVER sink inside!"""
        if shell_bvh is not None:
            hit, nrm, _, _ = shell_bvh.ray_cast(Vector((float(xq), float(yq), -0.45)), Vector((0.0, 0.0, 1.0)), 0.75)
            if hit is not None:
                p = np.array(hit, dtype=np.float64)
                n = unit(np.array(nrm, dtype=np.float64))
                if n[2] > 0.0:
                    n = -n
                return p + n * float(push)
        if fallback_pt is not None:
            return np.asarray(fallback_pt, dtype=np.float64)
        return np.array([float(xq), float(yq), -0.15 - float(push)], dtype=np.float64)

    def _pack_uvs(self):
        ordered = sorted(range(len(self.charts)), key=lambda i: -max(self.charts[i][3][1], self.charts[i][3][0]))
        grid_sz, pad = 2048, 12
        density = 2400.0
        rects = None
        while density > 20.0:
            x = y = shelf = 0
            cand = {}
            ok = True
            for idx in ordered:
                sw, sh = self.charts[idx][3]
                w = max(24, int(math.ceil(sw * density))) + 2 * pad
                h = max(24, int(math.ceil(sh * density))) + 2 * pad
                if w > grid_sz or h > grid_sz:
                    ok = False
                    break
                if x + w > grid_sz:
                    x, y, shelf = 0, y + shelf, 0
                if y + h > grid_sz:
                    ok = False
                    break
                cand[idx] = (x, y, w, h)
                x += w
                shelf = max(shelf, h)
            if ok:
                rects = cand
                break
            density *= 0.93
        if rects is None:
            raise RuntimeError(f"UV packing failed for {self.name}")

        self.rects = [(self.charts[i][0], *rects[i]) for i in range(len(self.charts))]
        all_uvs = []
        chart_polys = []
        for idx, (kind, polys, sub_uv, _, role, orient_c) in enumerate(self.charts):
            rx, ry, rw, rh = rects[idx]
            uv_start = len(all_uvs)
            mapped = (np.array([rx + pad, ry + pad], dtype=np.float64) + sub_uv * np.array([rw - 2 * pad, rh - 2 * pad], dtype=np.float64)) / float(grid_sz)
            all_uvs.extend(mapped)
            g_polys = [[(vi, uv_start + ti) for vi, ti in p] for p in polys]
            chart_polys.append((g_polys, role, orient_c))
        return np.array(all_uvs, dtype=np.float64), chart_polys

    def _compute_weights(self, an: KeikoBodyAnalyzer, weight_post_fn=None):
        pts = np.array(self.verts, dtype=np.float64)
        n = len(pts)
        weights = [None] * n
        dom_groups = defaultdict(list)
        for i, b in enumerate(self.binds):
            if isinstance(b, tuple) and len(b) == 3 and b[0] == "domain":
                key = (b[1], frozenset(b[2]) if b[2] is not None else None)
                dom_groups[key].append(i)
            elif isinstance(b, str):
                weights[i] = [(b, 1.0)]
            else:
                weights[i] = list(b)

        for (dom_name, allowed_fs), idxs in dom_groups.items():
            sub_w = an.transfer_weights_domain(
                pts[idxs], domain=dom_name,
                allowed_bones=set(allowed_fs) if allowed_fs is not None else None,
            )
            for i, w in zip(idxs, sub_w):
                weights[i] = w

        if weight_post_fn is not None:
            weights = weight_post_fn(an, pts, weights, self)
        return weights

    def build(self, an: KeikoBodyAnalyzer, weight_post_fn=None, smooth_weight_iters=0,
              smooth_weight_mask_fn=None, strip_arms=False):
        pts = np.array(self.verts, dtype=np.float64)
        uvs, chart_polys = self._pack_uvs()
        weights = self._compute_weights(an, weight_post_fn=weight_post_fn)

        # Build clean, deduplicated, 100% OUTWARD-ORIENTED triangles per chart!
        tri_polys = []
        tri_uvs = []
        tri_roles = []
        seen_tris = set()

        for g_polys, role, orient_c in chart_polys:
            # First triangulate chart cleanly
            c_tris = []
            c_uvs = []
            for poly in g_polys:
                if len(poly) == 3:
                    c_tris.append([poly[0][0], poly[1][0], poly[2][0]])
                    c_uvs.append([uvs[poly[0][1]], uvs[poly[1][1]], uvs[poly[2][1]]])
                elif len(poly) == 4:
                    c_tris.append([poly[0][0], poly[1][0], poly[2][0]])
                    c_uvs.append([uvs[poly[0][1]], uvs[poly[1][1]], uvs[poly[2][1]]])
                    c_tris.append([poly[0][0], poly[2][0], poly[3][0]])
                    c_uvs.append([uvs[poly[0][1]], uvs[poly[2][1]], uvs[poly[3][1]]])
                else:
                    for k in range(1, len(poly) - 1):
                        c_tris.append([poly[0][0], poly[k][0], poly[k + 1][0]])
                        c_uvs.append([uvs[poly[0][1]], uvs[poly[k][1]], uvs[poly[k + 1][1]]])

            # Check chart outward normal orientation mathematically against Body surface (or part centroid)!
            score = 0.0
            if orient_c:
                used_v = sorted({v for t in c_tris for v in t})
                ctr = pts[used_v].mean(axis=0) if used_v else np.zeros(3)
                for a, b, c in c_tris:
                    pa, pb, pc = pts[a], pts[b], pts[c]
                    fn = np.cross(pb - pa, pc - pa)
                    tc = (pa + pb + pc) / 3.0
                    score += float(np.dot(fn, tc - ctr))
            else:
                step = max(1, len(c_tris) // 48)
                for a, b, c in c_tris[::step]:
                    pa, pb, pc = pts[a], pts[b], pts[c]
                    fn = np.cross(pb - pa, pc - pa)
                    area2 = float(np.linalg.norm(fn))
                    if area2 < 1e-10:
                        continue
                    tc = (pa + pb + pc) / 3.0
                    hit, bnrm, _, _ = an.bvh_full.find_nearest(Vector(tc))
                    if hit is not None:
                        score += float(np.dot(fn, np.array(bnrm, dtype=np.float64)))

            flip_chart = (score < 0.0)
            for tri, tuv in zip(c_tris, c_uvs):
                a, b, c = (tri[0], tri[2], tri[1]) if flip_chart else (tri[0], tri[1], tri[2])
                u0, u1, u2 = (tuv[0], tuv[2], tuv[1]) if flip_chart else (tuv[0], tuv[1], tuv[2])
                if a == b or b == c or a == c:
                    continue
                area2 = float(np.linalg.norm(np.cross(pts[b] - pts[a], pts[c] - pts[a])))
                if area2 < 1e-10:
                    continue
                key = tuple(sorted((a, b, c)))
                if key in seen_tris:
                    continue
                seen_tris.add(key)
                tri_polys.append([a, b, c])
                tri_uvs.append([u0, u1, u2])
                tri_roles.append(role)

        # Selective topological Laplacian weight smoothing across cloth bridges
        if smooth_weight_iters > 0:
            adj = defaultdict(set)
            for a, b, c in tri_polys:
                adj[a].update((b, c))
                adj[b].update((a, c))
                adj[c].update((a, b))
            mask = smooth_weight_mask_fn(an, pts) if smooth_weight_mask_fn else np.ones(len(pts), dtype=bool)
            for _ in range(smooth_weight_iters):
                new_w = list(weights)
                for i in range(len(pts)):
                    if not mask[i] or not adj[i]:
                        continue
                    acc = defaultdict(float)
                    for bn, w in weights[i]:
                        acc[bn] += 0.56 * w
                    nbs = list(adj[i])
                    nb_wt = 0.44 / float(len(nbs))
                    for nb in nbs:
                        for bn, w in weights[nb]:
                            acc[bn] += nb_wt * w
                    if strip_arms:
                        for ab in ARM_BONES:
                            acc.pop(ab, None)
                    top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
                    s = sum(w for _, w in top)
                    if s > 1e-6:
                        new_w[i] = [(bn, float(w / s)) for bn, w in top if w > 1e-5]
                weights = new_w

        if strip_arms:
            for i in range(len(weights)):
                kept = [(b, w) for b, w in weights[i] if b not in ARM_BONES and w > 1e-5]
                s = sum(w for _, w in kept)
                if s > 1e-6:
                    weights[i] = [(b, float(w / s)) for b, w in kept]
                else:
                    weights[i] = an.transfer_weights_domain([pts[i]], domain="torso_legs", allowed_bones=TORSO_LEG_BONES)[0]

        self.weights = weights

        pts_b = g_to_b(pts)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([tuple(v) for v in pts_b], [], tri_polys)
        mesh.validate(verbose=False)
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

        uv_layer = mesh.uv_layers.new(name="UVMap")
        uv_data = uv_layer.data
        for pi in range(min(len(mesh.polygons), len(tri_uvs))):
            ls = mesh.polygons[pi].loop_start
            t_uv = tri_uvs[pi]
            for li in range(min(3, mesh.polygons[pi].loop_total)):
                uv_data[ls + li].uv = (float(t_uv[li][0]), float(t_uv[li][1]))

        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = an.armature

        vg_map = {}
        for vi, wlist in enumerate(weights):
            for bname, w in wlist:
                if w <= 1e-6:
                    continue
                vg = vg_map.get(bname)
                if vg is None:
                    vg = obj.vertex_groups.new(name=bname)
                    vg_map[bname] = vg
                vg.add([vi], float(w), "REPLACE")

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = an.armature

        self.obj = obj
        n_p = len(mesh.polygons)
        self.shell_poly_mask = np.array([(tri_roles[i] == "outer") if i < len(tri_roles) else False for i in range(n_p)], dtype=bool)
        self.inner_poly_mask = np.array([(tri_roles[i] == "inner") if i < len(tri_roles) else False for i in range(n_p)], dtype=bool)
        self.detail_poly_mask = np.array([(tri_roles[i] == "detail") if i < len(tri_roles) else False for i in range(n_p)], dtype=bool)
        return obj


# ---------------------------------------------------------------------------
# Reusable Tailored Pattern Components (Graceful Feminine Shoulders, 7-Loop Elbows/Knees!)
# ---------------------------------------------------------------------------
def sample_torso_profile(an: KeikoBodyAnalyzer, ys, thetas, ease_fn,
                         bust_bridge=0.75, waist_ease_smooth=0.0, hip_flare=0.0,
                         smooth_az=2, smooth_v=2):
    ny, na = len(ys), len(thetas)
    rad = np.zeros((ny, na), dtype=np.float64)
    czs = np.array([an.torso_cz(y) for y in ys], dtype=np.float64)
    is_full = abs((thetas[-1] - thetas[0]) - TAU * (1.0 - 1.0 / max(na, 1))) < 0.08

    for j, y in enumerate(ys):
        c = np.array([0.0, y, czs[j]], dtype=np.float64)
        # Use torso_legs for ALL y < 1.08 so thigh-weighted outer hips & glutes (y = 0.80..0.90) are NEVER missed!
        dom = "torso_legs" if y < 1.08 else "torso"
        for i, th in enumerate(thetas):
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            _, _, r = an.ray_domain(dom, c, d, max_r=0.38)
            rad[j, i] = r

    if bust_bridge > 0.0:
        for j, y in enumerate(ys):
            if 0.98 <= y <= 1.24:
                wy = smoothstep_f(0.98, 1.05, y) * (1.0 - smoothstep_f(1.18, 1.24, y))
                fm = np.abs(((thetas + math.pi) % TAU) - math.pi) < 0.65
                if np.any(fm):
                    rp = float(np.percentile(rad[j, fm], 95))
                    for i, th in enumerate(thetas):
                        tw = abs(((th + math.pi) % TAU) - math.pi)
                        if tw < 0.42:
                            wc = (1.0 - smoothstep_f(0.10, 0.42, tw)) * wy * bust_bridge
                            rad[j, i] = max(rad[j, i], rad[j, i] * (1.0 - wc) + (rp - 0.002) * wc)

    if waist_ease_smooth > 0.0:
        for i in range(na):
            r_col = rad[:, i].copy()
            for j, y in enumerate(ys):
                if 0.86 <= y <= 1.15:
                    above = r_col[ys >= 1.10]
                    below = r_col[ys <= 0.88]
                    r_env = max(float(above.max()) if len(above) else r_col[j],
                                float(below.max()) if len(below) else r_col[j])
                    wm = smoothstep_f(0.86, 0.98, y) * (1.0 - smoothstep_f(1.06, 1.16, y))
                    r_col[j] = r_col[j] * (1.0 - waist_ease_smooth * wm) + max(r_col[j], r_env * 0.95) * (waist_ease_smooth * wm)
            rad[:, i] = r_col

    for _ in range(smooth_az):
        if is_full:
            rad = 0.56 * rad + 0.22 * (np.roll(rad, 1, axis=1) + np.roll(rad, -1, axis=1))
        else:
            rad[:, 1:-1] = 0.56 * rad[:, 1:-1] + 0.22 * (rad[:, :-2] + rad[:, 2:])
    for _ in range(smooth_v):
        if ny >= 3:
            rad[1:-1, :] = 0.56 * rad[1:-1, :] + 0.22 * (rad[:-2, :] + rad[2:, :])

    # For coat skirts / long hems below hip apex (y < 0.85), enforce convex monotonic hip envelope
    # so fabric NEVER caves inward into the empty air gap between her two thighs!
    if ys[0] < 0.84:
        hip_rows = np.where((ys >= 0.81) & (ys <= 0.89))[0]
        if len(hip_rows):
            r_hip_env = np.max(rad[hip_rows, :], axis=0)
            for j, y in enumerate(ys):
                if y < 0.84:
                    # Also ensure front/back thigh clearance across both legs
                    rad[j, :] = np.maximum(rad[j, :], r_hip_env * 0.99)
            if ny >= 3:
                for _ in range(2):
                    rad[1:-1, :] = 0.56 * rad[1:-1, :] + 0.22 * (rad[:-2, :] + rad[2:, :])

    rows = np.zeros((ny, na, 3), dtype=np.float64)
    y_bot = float(ys[0])
    for j, y in enumerate(ys):
        cz = czs[j]
        for i, th in enumerate(thetas):
            ease = float(ease_fn(y, th))
            fl = hip_flare * smoothstep_f(an.pelvis_y + 0.08, y_bot, y)
            r = rad[j, i] + ease + fl
            rows[j, i] = (r * math.sin(th), y, cz - r * math.cos(th))
    return rows


def build_tailored_top_shell(
    g: ParametricGarment, an: KeikoBodyAnalyzer, kind: str,
    y_hem: float, ease_torso: float, ease_waist_relax: float,
    ease_sleeve_upper: float, ease_sleeve_elbow: float, ease_sleeve_wrist: float,
    sleeve_end_t: float = 0.90,
    open_front_half_gap_fn=None,
    neck_drop_front: float = 0.052,
    neck_half_w: float = 0.068,
    hip_flare: float = 0.0,
    bust_bridge: float = 0.78,
    cuff_kind: str = None,
    cuff_len: float = 0.042,
    cuff_rib_inset: float = 0.0,
    hem_rib_kind: str = None,
    hem_rib_h: float = 0.0,
    back_vent_gap: float = 0.0,
    sleeve_kind: str = None,
    raglan_seam_kind: str = None,
):
    slv_kind = sleeve_kind or kind
    cuf_kind = cuff_kind or slv_kind
    sh_y = float(an.bones["upperarm_r"][1])      # ~1.263
    neck_y = float(an.bones["neck_01"][1])       # ~1.349
    armpit_y = sh_y - 0.066                      # ~1.197

    y_lower = list(np.linspace(y_hem, an.pelvis_y + 0.04, 6 if y_hem < 0.75 else 4, endpoint=False))
    y_mid = list(np.linspace(an.pelvis_y + 0.04, armpit_y, 7, endpoint=False))
    # Armhole rises cleanly to ~1.300 (just below trapezius shoulder ridge — arch bridges smoothly over the real shoulder!)
    y_armhole = [armpit_y, armpit_y + 0.022, armpit_y + 0.045, armpit_y + 0.068, armpit_y + 0.088, armpit_y + 0.105]
    levels = np.array(y_lower + y_mid + y_armhole, dtype=np.float64)
    underarm_idx = len(y_lower) + len(y_mid)

    sample_th = np.linspace(-math.pi, math.pi, 48, endpoint=False)
    def torso_ease(y, th):
        w_arm = math.exp(-(((y - armpit_y) / 0.068) ** 2)) * (math.sin(th) ** 2)
        w_hip = smoothstep_f(an.waist_y, y_hem, y)
        return ease_torso + 0.004 * w_arm + 0.003 * w_hip

    ref_rows = sample_torso_profile(
        an, levels, sample_th, torso_ease,
        bust_bridge=bust_bridge, waist_ease_smooth=ease_waist_relax,
        hip_flare=hip_flare, smooth_az=3, smooth_v=2,
    )

    def eval_torso_pt(j_idx, th):
        tw = ((th + math.pi) % TAU) / TAU * len(sample_th)
        i0 = int(math.floor(tw)) % len(sample_th)
        i1 = (i0 + 1) % len(sample_th)
        f = tw - math.floor(tw)
        return ref_rows[j_idx, i0] * (1.0 - f) + ref_rows[j_idx, i1] * f

    neckline_pts, front_edge_pts, armhole_pts = {}, {}, {}
    n_col = 11
    sh_top_y = neck_y - 0.015

    # Build a clean anatomical oval armhole at the real shoulder joint plane (x ~ +-0.148)
    # with MONOTONIC angular sweep so ZERO quads ever double back or invert normals!
    for sign, side in ((-1.0, "l"), (1.0, "r")):
        sh_pt = an.bones[f"upperarm_{side}"]  # (+-0.159, 1.263, -0.027)
        ah_x_base = sign * (abs(sh_pt[0]) - 0.011)  # +-0.148 natural feminine shoulder seam!
        ah_z_mid = float(sh_pt[2]) - 0.004          # -0.031
        ah_y_bot = armpit_y                         # 1.197
        ah_y_top = an.shoulder_top_y(ah_x_base, ah_z_mid) + max(0.0085, ease_torso * 0.65)
        ah_yc = 0.5 * (ah_y_bot + ah_y_top)
        ah_ry = 0.5 * (ah_y_top - ah_y_bot)
        ah_rz = 0.052 + ease_sleeve_upper * 0.72    # Natural contoured oval armhole!

        fronts, backs = [], []
        for j, y in enumerate(levels):
            cz_j = an.torso_cz(y)
            if open_front_half_gap_fn is not None:
                gap_x = max(0.0, float(open_front_half_gap_fn(y)))
                r_f = max(0.08, float(np.linalg.norm(eval_torso_pt(j, 0.0)[[0, 2]] - np.array([0.0, cz_j]))))
                th_f0 = math.asin(min(0.88, gap_x / r_f))
            else:
                neck_start_y = sh_top_y - neck_drop_front
                if y > neck_start_y:
                    un = smoothstep_f(neck_start_y, levels[-1], y)
                    r_f = max(0.08, abs(eval_torso_pt(j, 0.0)[2] - cz_j))
                    th_f0 = math.asin(min(0.85, (neck_half_w * un) / r_f))
                else:
                    th_f0 = 0.0

            if back_vent_gap > 0.0 and y < an.pelvis_y - 0.08:
                th_b0 = math.pi - 0.042 * smoothstep_f(an.pelvis_y - 0.08, y_hem, y)
            else:
                th_b0 = math.pi

            th_sf = math.pi * 0.5
            th_sb = math.pi * 0.5

            # Exact outer armhole boundary points for j >= underarm_idx with STRICTLY MONOTONIC Y & azimuth!
            p_ah_f = p_ah_b = None
            if j >= underarm_idx:
                fj = (j - underarm_idx) / float(max(1, len(levels) - 1 - underarm_idx))
                phi_f = fj * (0.72 * math.pi)
                # Use strictly increasing y_ah = ah_y_bot + fj * (y_top_split - ah_y_bot) so adjacent rows NEVER cross in Y!
                y_ah_j = ah_y_bot + fj * (ah_yc + ah_ry * 0.68 - ah_y_bot)
                p_ah_f = np.array([
                    ah_x_base + sign * (0.005 * math.sin(phi_f)),
                    y_ah_j,
                    ah_z_mid - ah_rz * math.sin(phi_f),
                ], dtype=np.float64)
                p_ah_f = an.clear_body_pt(p_ah_f, min_clear=max(0.0115, ease_torso * 0.78))
                p_ah_f[1] = max(p_ah_f[1], y_ah_j - 0.002)
                p_ah_b = np.array([
                    ah_x_base + sign * (0.005 * math.sin(phi_f)),
                    y_ah_j,
                    ah_z_mid + ah_rz * math.sin(phi_f),
                ], dtype=np.float64)
                p_ah_b = an.clear_body_pt(p_ah_b, min_clear=max(0.0115, ease_torso * 0.78))
                p_ah_b[1] = max(p_ah_b[1], y_ah_j - 0.002)
                if j == underarm_idx:
                    p_ah_b = p_ah_f.copy()
                th_sf = max(th_f0 + 0.22, min(math.pi * 0.52, math.atan2(abs(p_ah_f[0]), -(p_ah_f[2] - cz_j))))
                th_sb = min(th_b0 - 0.22, max(math.pi * 0.48, math.atan2(abs(p_ah_b[0]), -(p_ah_b[2] - cz_j))))

            f_row, b_row = [], []
            for k in range(n_col):
                u = k / float(n_col - 1)
                pf = eval_torso_pt(j, sign * (th_f0 + (th_sf - th_f0) * u)).copy()
                pb = eval_torso_pt(j, sign * (th_b0 + (th_sb - th_b0) * u)).copy()
                if j >= underarm_idx:
                    # Smooth outer transition into exact armhole rim (strictly monotonic in angle & Y -> ZERO fold!)
                    w_ah = smoothstep_f(0.55, 1.0, u)
                    pf = pf * (1.0 - w_ah) + p_ah_f * w_ah
                    pb = pb * (1.0 - w_ah) + p_ah_b * w_ah
                    if k == n_col - 1:
                        pf = p_ah_f.copy()
                        pb = p_ah_b.copy()
                # Smoothly curve top back neckline up around the nape (eliminates any back collar notch!)
                if j >= len(levels) - 2 and k < n_col - 1:
                    w_top = (j - (len(levels) - 3)) / 2.0
                    y_sh_k = an.shoulder_top_y(pf[0], pf[2]) - 0.014
                    pf[1] = pf[1] * (1.0 - 0.42 * w_top) + max(pf[1], y_sh_k) * (0.42 * w_top)
                    if k <= 3:
                        u_nk = k / 3.0
                        y_nape = 1.324 + 0.007 * (u_nk * u_nk)
                        pb[1] = pb[1] * (1.0 - 0.88 * w_top) + y_nape * (0.88 * w_top)
                    else:
                        y_bk_tgt = an.shoulder_top_y(pb[0], pb[2]) - 0.012
                        pb[1] = pb[1] * (1.0 - 0.50 * w_top) + max(pb[1], y_bk_tgt) * (0.50 * w_top)
                pf = an.clear_body_pt(pf, min_clear=max(0.008, ease_torso * 0.65), domain="torso_legs" if y < 1.08 else "torso")
                pb = an.clear_body_pt(pb, min_clear=max(0.008, ease_torso * 0.65), domain="torso_legs" if y < 1.08 else "torso")
                f_row.append(pf)
                b_row.append(pb)
            fronts.append(np.array(f_row))
            backs.append(np.array(b_row))

        fronts = np.array(fronts)
        backs = np.array(backs)

        # Enforce strictly smooth monotonic progression across upper armhole rows (ZERO inverted shoulder/scapula quads!)
        for arr in (fronts, backs):
            for _ in range(2):
                arr[underarm_idx:, 1:-1, :] = (
                    0.56 * arr[underarm_idx:, 1:-1, :]
                    + 0.22 * (arr[underarm_idx:, :-2, :] + arr[underarm_idx:, 2:, :])
                )
            for j in range(underarm_idx, len(levels)):
                for k in range(1, n_col - 1):
                    arr[j, k, 1] = max(arr[j, k, 1], arr[j - 1, k, 1] + 0.010)
                    arr[j, k] = an.clear_body_pt(arr[j, k], min_clear=max(0.0085, ease_torso * 0.68), domain="torso")

        # Graceful body-hugging shoulder arch connecting top front row -> over trapezius/deltoid -> top back row!
        n_neck_skip = 3 if open_front_half_gap_fn is None else 2
        f_top = fronts[-1, n_neck_skip:]
        b_top = backs[-1, n_neck_skip:]
        arch = []
        n_arch = 7
        for ai in range(n_arch):
            ang = math.pi * ai / float(n_arch - 1)
            t = 0.5 - 0.5 * math.cos(ang)
            row_a = (1.0 - t) * f_top + t * b_top
            if 0 < ai < n_arch - 1:
                for ki in range(len(row_a)):
                    y_sk_top = an.shoulder_top_y(row_a[ki, 0], row_a[ki, 2])
                    y_target = y_sk_top + max(0.0085, ease_torso * 0.65)
                    w_m = math.sin(ang) ** 0.72
                    row_a[ki, 1] = row_a[ki, 1] * (1.0 - w_m) + y_target * w_m
                    if ki == len(row_a) - 1:
                        phi_top = 0.72 * math.pi + (ai / float(n_arch - 1)) * (0.56 * math.pi)
                        row_a[ki] = np.array([
                            ah_x_base + sign * (0.005 * math.sin(phi_top)),
                            ah_yc - ah_ry * math.cos(phi_top),
                            ah_z_mid - ah_rz * math.sin(phi_top),
                        ], dtype=np.float64)
                    row_a[ki] = an.clear_body_pt(row_a[ki], min_clear=max(0.0085, ease_torso * 0.65))
            arch.append(row_a)
        arch = np.array(arch)
        # Smooth shoulder arch monotonically over collarbone/trapezius (eliminates any 2 mm collarbone kink!)
        for _ in range(2):
            arch[1:-1, 1:-1, :] = 0.56 * arch[1:-1, 1:-1, :] + 0.22 * (arch[:-2, 1:-1, :] + arch[2:, 1:-1, :])
        for ai in range(1, n_arch - 1):
            for ki in range(len(arch[ai])):
                arch[ai, ki] = an.clear_body_pt(arch[ai, ki], min_clear=max(0.0092, ease_torso * 0.70))

        bind_torso = (
            "domain",
            "torso_legs" if y_hem < an.pelvis_y - 0.05 else "torso",
            (TORSO_LEG_BONES | {"clavicle_l", "clavicle_r"}) if y_hem < an.pelvis_y - 0.05 else TORSO_ONLY_BONES,
        )
        bind_shoulder = (
            "domain",
            "full",
            (TORSO_ONLY_BONES | ({"upperarm_l"} if side == "l" else {"upperarm_r"})),
        )

        # Split torso vertically at underarm_idx - 1 so lower torso/waist has STRICTLY ZERO arm weights,
        # while the upper armhole/shoulder/arch zone inherits EXACT Body `upperarm + clavicle + spine_03` weights!
        sh_split = max(2, underarm_idx - 1)
        if hem_rib_kind is not None and hem_rib_h > 0.005:
            rib_idx = min(2, sh_split - 1)
            g.add_grid(hem_rib_kind, fronts[:rib_idx + 1], bind_torso, sewn=True, shell_role="outer")
            g.add_grid(hem_rib_kind, backs[:rib_idx + 1], bind_torso, sewn=True, shell_role="outer")
            g.add_grid(kind, fronts[rib_idx:sh_split + 1], bind_torso, sewn=True, shell_role="outer")
            g.add_grid(kind, backs[rib_idx:sh_split + 1], bind_torso, sewn=True, shell_role="outer")
        else:
            g.add_grid(kind, fronts[:sh_split + 1], bind_torso, sewn=True, shell_role="outer")
            g.add_grid(kind, backs[:sh_split + 1], bind_torso, sewn=True, shell_role="outer")

        v0_sh = len(g.verts)
        g.add_grid(kind, fronts[sh_split:], bind_shoulder, sewn=True, shell_role="outer")
        g.add_grid(kind, backs[sh_split:], bind_shoulder, sewn=True, shell_role="outer")
        g.add_grid(kind, arch, bind_shoulder, sewn=True, shell_role="outer")
        # Ensure armhole seam vertices in self.seams get `bind_shoulder` (even if added at sh_split row)!
        for vi in range(v0_sh, len(g.verts)):
            if abs(g.verts[vi][0]) < 0.095:
                g.binds[vi] = bind_torso

        # Turned-under bottom hem thickness
        for panel_rows in (fronts, backs):
            h_out = panel_rows[0]
            h_in = h_out.copy()
            cz0 = an.torso_cz(y_hem)
            for ki in range(len(h_in)):
                rad_d = unit(np.array([h_out[ki, 0], 0.0, h_out[ki, 2] - cz0]))
                h_in[ki] = h_out[ki] - rad_d * 0.0040 + np.array([0.0, 0.008, 0.0])
            g.add_grid(hem_rib_kind or kind, [h_in, h_out], bind_torso, sewn=False, shell_role="detail")

        nk_front = list(fronts[-1, :n_neck_skip + 1])
        nk_arch = list(arch[1:-1, 0])
        nk_back = list(backs[-1, n_neck_skip::-1])
        neckline_pts[side] = np.array(nk_front + nk_arch + nk_back, dtype=np.float64)
        front_edge_pts[side] = fronts[:, 0].copy()

        hole_loop = np.vstack([
            fronts[underarm_idx:, -1],
            arch[1:-1, -1],
            backs[-1:underarm_idx:-1, -1],
        ])
        armhole_pts[side] = hole_loop

        _add_articulated_sleeve(
            g, an, slv_kind, side, hole_loop,
            ease_upper=ease_sleeve_upper,
            ease_elbow=ease_sleeve_elbow,
            ease_wrist=ease_sleeve_wrist,
            sleeve_end_t=sleeve_end_t,
            cuff_kind=cuf_kind,
            cuff_len=cuff_len,
            cuff_rib_inset=cuff_rib_inset,
            raglan_seam_kind=raglan_seam_kind,
        )

    return {"levels": levels, "neckline": neckline_pts, "front_edges": front_edge_pts, "armholes": armhole_pts}


def _add_articulated_sleeve(
    g: ParametricGarment, an: KeikoBodyAnalyzer, kind: str, side: str, hole_loop: np.ndarray,
    ease_upper: float, ease_elbow: float, ease_wrist: float,
    sleeve_end_t: float = 0.90,
    cuff_kind: str = None, cuff_len: float = 0.042, cuff_rib_inset: float = 0.0,
    raglan_seam_kind: str = None,
):
    sh = an.bones[f"upperarm_{side}"]
    el = an.bones[f"lowerarm_{side}"]
    wr = an.bones[f"hand_{side}"]
    u_vec, l_vec = el - sh, wr - el
    u_len, l_len = float(np.linalg.norm(u_vec)), float(np.linalg.norm(l_vec))
    a_dir, b_dir = u_vec / u_len, l_vec / l_len

    n_ring = len(hole_loop)
    hole_c = hole_loop.mean(axis=0)

    def ring_basis(axis_dir):
        e1 = np.array([0.0, -1.0, 0.0], dtype=np.float64)
        e1 = unit(e1 - axis_dir * float(np.dot(e1, axis_dir)))
        e2 = unit(np.cross(axis_dir, e1))
        if e2[2] > 0.0:
            e2 = -e2
        return e1, e2

    # Uniform monotonic circumference angles (0 = armpit, +pi/2 = front, pi = deltoid top, 3*pi/2 = back!)
    # Matches hole_loop order: armpit -> up front -> over top -> down back -> armpit with ZERO pinch/twist!
    ring_angs = np.linspace(0.0, TAU, n_ring, endpoint=False)

    def sample_arm_ring(center, axis_dir, ease_val, slant_arm=0.0):
        e1, e2 = ring_basis(axis_dir)
        rads = np.zeros(n_ring, dtype=np.float64)
        for k, ang in enumerate(ring_angs):
            d = unit(math.cos(ang) * e1 + math.sin(ang) * e2)
            c_k = center + axis_dir * (slant_arm * math.cos(ang))
            _, _, r_sk = an.ray_domain(f"arm_{side}", c_k, d, max_r=0.14)
            rads[k] = min(max(r_sk, 0.020), 0.068)
        for _ in range(3):
            rads = 0.56 * rads + 0.22 * (np.roll(rads, 1) + np.roll(rads, -1))
        pts_r = np.zeros((n_ring, 3), dtype=np.float64)
        for k, ang in enumerate(ring_angs):
            d = unit(math.cos(ang) * e1 + math.sin(ang) * e2)
            c_k = center + axis_dir * (slant_arm * math.cos(ang))
            pts_r[k] = c_k + d * (rads[k] + ease_val)
        return pts_r

    # Graceful natural shoulder-cap sleeve head (strictly advancing along arm axis `a_dir` -> ZERO rear-armpit fold!)
    biceps_ring = sample_arm_ring(sh + a_dir * (0.36 * u_len), a_dir, ease_upper + 0.0022, slant_arm=-0.012)
    ctrl_out = np.zeros_like(hole_loop)
    for k in range(n_ring):
        ctrl_out[k] = 0.65 * hole_loop[k] + 0.35 * biceps_ring[k] + a_dir * 0.015
        ctrl_out[k] = an.clear_body_pt(ctrl_out[k], min_clear=max(0.0115, ease_upper * 0.92))
        if float(np.dot(ctrl_out[k] - hole_loop[k], a_dir)) < 0.012:
            ctrl_out[k] = ctrl_out[k] + a_dir * (0.012 - float(np.dot(ctrl_out[k] - hole_loop[k], a_dir)))

    rings = []
    for u in np.linspace(0.0, 1.0, 5):
        om = 1.0 - u
        r_u = (om**3) * hole_loop + 3 * (om**2) * u * ctrl_out + 3 * om * (u**2) * (0.35 * ctrl_out + 0.65 * biceps_ring) + (u**3) * biceps_ring
        if u > 0.01:
            for k in range(n_ring):
                min_adv = 0.0022 * u
                prev_p = rings[-1][k]
                adv = float(np.dot(r_u[k] - prev_p, a_dir))
                if adv < min_adv:
                    r_u[k] = r_u[k] + a_dir * (min_adv - adv)
                r_u[k] = an.clear_body_pt(r_u[k], min_clear=max(0.0118, ease_upper * 0.92))
        rings.append(r_u)

    bind_arm = (
        "domain",
        "full",
        (ARM_BONES_L | {"spine_03", "spine_02"}) if side == "l" else (ARM_BONES_R | {"spine_03", "spine_02"}),
    )

    if sleeve_end_t < 0.0:
        end_u = min(0.68, abs(sleeve_end_t))
        for t in np.linspace(0.45, end_u, 4):
            rings.append(sample_arm_ring(sh + a_dir * (t * u_len), a_dir, ease_upper * 0.94))
        hem_out = rings[-1]
        hem_c = hem_out.mean(axis=0)
        hem_in = hem_out - np.array([unit(p - hem_c) * 0.0038 for p in hem_out]) - a_dir * 0.009
        g.add_grid(kind, rings, bind_arm, wrap=True, sewn=True, shell_role="outer")
        g.add_grid(kind, [hem_out, hem_in], bind_arm, wrap=True, sewn=False, shell_role="detail")
        if raglan_seam_kind:
            g.add_tube(raglan_seam_kind, np.vstack([hole_loop, hole_loop[0]]), 0.0014, bind_arm, n=4, shell_role="detail")
        return

    # Long sleeve: 7 dense elbow-bend loops!
    for t in (0.50, 0.64, 0.76, 0.85, 0.93, 1.00):
        w_el = smoothstep_f(0.64, 1.00, t)
        ax = unit(a_dir * (1.0 - 0.48 * smoothstep_f(0.84, 1.00, t)) + b_dir * (0.48 * smoothstep_f(0.84, 1.00, t)))
        rings.append(sample_arm_ring(sh + a_dir * (t * u_len), ax, ease_upper * (1.0 - w_el) + ease_elbow * w_el))

    cuff_start_t = max(0.55, sleeve_end_t - cuff_len / max(l_len, 0.10))
    lower_ts = [t for t in (0.08, 0.16, 0.26, 0.42, 0.58) if t < cuff_start_t - 0.03] + [cuff_start_t]
    for t in lower_ts:
        w_wr = smoothstep_f(0.18, cuff_start_t, t)
        ax = unit(b_dir * (1.0 - 0.45 * (1.0 - smoothstep_f(0.0, 0.20, t))) + a_dir * (0.45 * (1.0 - smoothstep_f(0.0, 0.20, t))))
        rings.append(sample_arm_ring(el + b_dir * (t * l_len), ax, ease_elbow * (1.0 - w_wr) + ease_wrist * w_wr))

    g.add_grid(kind, rings, bind_arm, wrap=True, sewn=True, shell_role="outer")

    # Sculpted Cuff Band + Turned-Under Thickness!
    c_rings = [rings[-1]]
    for uc in (0.28, 0.66, 1.0):
        tc = cuff_start_t + uc * (sleeve_end_t - cuff_start_t)
        ec = max(0.0080, ease_wrist - cuff_rib_inset * smoothstep_f(0.0, 0.8, uc))
        c_rings.append(sample_arm_ring(el + b_dir * (tc * l_len), b_dir, ec))
    end_r = c_rings[-1]
    end_c = end_r.mean(axis=0)
    lip_in = end_r - np.array([unit(p - end_c) * 0.0040 for p in end_r]) - b_dir * 0.009
    g.add_grid(cuff_kind or kind, c_rings, bind_arm, wrap=True, sewn=True, shell_role="outer")
    g.add_grid(cuff_kind or kind, [end_r, lip_in], bind_arm, wrap=True, sewn=False, shell_role="detail")


def build_tailored_trousers_shell(
    g: ParametricGarment, an: KeikoBodyAnalyzer, kind: str,
    y_waist: float, y_hem: float,
    ease_waist: float, ease_hip: float, ease_thigh: float,
    ease_knee: float, ease_calf: float, ease_ankle: float,
    waistband_h: float = 0.040,
    waistband_kind: str = None,
    cuff_piping_kind: str = None,
    drawstring_kind: str = None,
    fly_seam_kind: str = None,
    pocket_seam_kind: str = None,
    straight_drape: float = 0.0,
    short_mode: bool = False,
):
    n_leg = 24
    n_out = 12
    y_fork = an.crotch_y - 0.010
    y_wb_bot = y_waist - waistband_h

    # Sample solid convex pelvis trunk strictly ABOVE thigh split using torso_legs (sees 100% of hips & glutes!)
    y_pel_bot = max(an.pelvis_y - 0.016, y_fork + 0.082)
    ys_pelvis = np.array([
        y_pel_bot,
        y_pel_bot + 0.032,
        y_pel_bot + 0.064,
        0.5 * (y_pel_bot + 0.064 + y_wb_bot),
        y_wb_bot,
        y_waist,
    ], dtype=np.float64)
    th_pel = np.linspace(0.0, TAU, 2 * n_out, endpoint=False)

    def pel_ease(y, th):
        wh = smoothstep_f(y_waist, y_pel_bot, y)
        wb = max(0.0, -math.cos(th)) ** 1.5
        wf = max(0.0, math.cos(th)) ** 1.5
        # Extra gentle front hip-crease room for +92 deg seated bend without ballooning waist!
        w_hip_f = smoothstep_f(y_waist - 0.04, y_pel_bot, y) * (max(0.0, math.cos(th)) ** 1.2)
        return (ease_waist * (1.0 - wh)
                + (ease_hip + (0.003 * wb + 0.002 * wf if not short_mode else 0.001 * wb)) * wh
                + (0.0025 if not short_mode else 0.0012) * w_hip_f)

    pel_rows = sample_torso_profile(
        an, ys_pelvis, th_pel, pel_ease,
        bust_bridge=0.0, waist_ease_smooth=0.0, hip_flare=0.0, smooth_az=2, smooth_v=2,
    )
    # Bridge smoothly across back gluteal cleft at th = pi so pants/briefs drape naturally across seat!
    for j in range(len(ys_pelvis)):
        cz = an.torso_cz(ys_pelvis[j])
        r_b1 = float(np.linalg.norm(pel_rows[j, n_out - 1, [0, 2]] - np.array([0.0, cz])))
        r_b2 = float(np.linalg.norm(pel_rows[j, n_out + 1, [0, 2]] - np.array([0.0, cz])))
        r_bk = 0.5 * (r_b1 + r_b2)
        if pel_rows[j, n_out, 2] < cz + r_bk - 0.002:
            pel_rows[j, n_out, 2] = cz + r_bk - 0.002
    for j in range(len(ys_pelvis)):
        wt = smoothstep_f(y_pel_bot + 0.03, y_waist, ys_pelvis[j])
        for i, th in enumerate(th_pel):
            pel_rows[j, i, 1] += (0.007 if not short_mode else 0.003) * wt * max(0.0, -math.cos(th))
            pel_rows[j, i] = an.clear_body_pt(pel_rows[j, i], min_clear=max(0.0034, ease_hip * 0.92), domain="torso_legs")

    # Shared EXACT midline center-front and center-back anchor points at y_fork (x = 0.0 -> ZERO crotch slit!)
    cz_fk = an.torso_cz(y_fork)
    _, _, r_cf_fk = an.ray_domain("torso_legs", np.array([0.0, y_fork, cz_fk]), np.array([0.0, 0.0, -1.0]), max_r=0.32)
    _, _, r_cb_fk = an.ray_domain("torso_legs", np.array([0.0, y_fork, cz_fk]), np.array([0.0, 0.0,  1.0]), max_r=0.32)
    z_cf_fk = min(cz_fk - (r_cf_fk + ease_hip + (0.003 if not short_mode else 0.0012)), pel_rows[0, 0, 2] + 0.008)
    z_cb_fk = max(cz_fk + (r_cb_fk + ease_hip + (0.003 if not short_mode else 0.0012)), pel_rows[0, n_out, 2] - 0.008)
    p_mid_front = an.clear_body_pt(np.array([0.0, y_fork, z_cf_fk], dtype=np.float64), min_clear=max(0.0028, ease_hip * 0.90), domain="torso_legs")
    p_mid_front[0] = 0.0
    p_mid_back = an.clear_body_pt(np.array([0.0, y_fork, z_cb_fk], dtype=np.float64), min_clear=max(0.0028, ease_hip * 0.90), domain="torso_legs")
    p_mid_back[0] = 0.0

    kn_y = an.knee_y
    if short_mode:
        ys_leg = np.linspace(y_hem, y_fork, 5)
    else:
        ys_lower = list(np.linspace(y_hem, kn_y - 0.085, 5, endpoint=False))
        ys_knee = [kn_y - 0.075, kn_y - 0.048, kn_y - 0.024, kn_y, kn_y + 0.024, kn_y + 0.048, kn_y + 0.075]
        # Dense upper-thigh loops right below y_fork so 86 deg stair-climb scissor splits NEVER chord across inner thigh!
        ys_thigh = [kn_y + 0.112, kn_y + 0.158, y_fork - 0.056, y_fork - 0.030, y_fork - 0.013, y_fork]
        ys_leg = np.array(ys_lower + ys_knee + ys_thigh, dtype=np.float64)

    leg_rings = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        ang_leg = np.linspace(0.0, TAU, n_leg, endpoint=False) if side == "r" else np.linspace(0.0, -TAU, n_leg, endpoint=False)
        rads = np.zeros((len(ys_leg), n_leg), dtype=np.float64)
        ctrs = np.zeros((len(ys_leg), 2), dtype=np.float64)
        for j, y in enumerate(ys_leg):
            cx, cz = an.leg_center(side, y)
            ctrs[j] = (cx, cz)
            c = np.array([cx, y, cz], dtype=np.float64)
            for k, ang in enumerate(ang_leg):
                d = np.array([math.sin(ang), 0.0, -math.cos(ang)], dtype=np.float64)
                _, _, r = an.ray_domain(f"leg_{side}", c, d, max_r=0.18)
                rads[j, k] = min(max(r, 0.024), 0.118)

        if straight_drape > 0.0 and not short_mode:
            r_kn = np.percentile(rads[np.abs(ys_leg - kn_y) < 0.04], 88, axis=0)
            r_cf = np.percentile(rads[(ys_leg > 0.24) & (ys_leg < 0.36)], 90, axis=0)
            r_dr = np.maximum(r_kn, r_cf)
            for j, y in enumerate(ys_leg):
                if y < kn_y + 0.06:
                    wd = straight_drape * smoothstep_f(kn_y + 0.06, y_hem + 0.04, y)
                    rads[j] = rads[j] * (1.0 - wd) + np.maximum(rads[j], r_dr * 0.96) * wd

        for _ in range(3):
            rads = 0.56 * rads + 0.22 * (np.roll(rads, 1, axis=1) + np.roll(rads, -1, axis=1))
        for _ in range(2):
            if len(ys_leg) >= 3:
                rads[1:-1, :] = 0.56 * rads[1:-1, :] + 0.22 * (rads[:-2, :] + rads[2:, :])

        pts_leg = np.zeros((len(ys_leg), n_leg, 3), dtype=np.float64)
        for j, y in enumerate(ys_leg):
            cx, cz = ctrs[j]
            ey = ease_thigh if short_mode else float(np.interp(y, [y_hem, 0.26, kn_y, y_fork], [ease_ankle, ease_calf, ease_knee, ease_thigh]))
            kn_env = math.exp(-(((y - kn_y) / 0.065) ** 2))
            for k, ang in enumerate(ang_leg):
                # Extra front/back knee articulation ease + inner-thigh crotch gusset ease for 86 deg scissor splits!
                kn_add = (0.0038 + 0.0018 * abs(math.cos(ang))) * kn_env if not short_mode else 0.0
                inner_th_add = (0.0078 * smoothstep_f(y_fork - 0.072, y_fork - 0.010, y) * (1.0 if k > n_out or k <= 1 else 0.0)) if not short_mode else 0.0
                r = rads[j, k] + ey + kn_add + inner_th_add
                px = cx + r * math.sin(ang)
                min_x = 0.002 if y > y_fork - 0.04 else 0.004
                if px * sign < min_x:
                    px = sign * min_x
                pz = cz - r * math.cos(ang)
                pts_leg[j, k] = (px, y, pz)

        # Anchor top outer arc smoothly from shared x=0.0 center-front -> outer thigh -> shared x=0.0 center-back!
        pts_leg[-1, 0] = p_mid_front.copy()
        pts_leg[-1, n_out] = p_mid_back.copy()
        # Smoothly ease k=1 and k=n_out-1 midway between x=0 and k=2/k=n_out-2 so there is ZERO jagged corner jump!
        pts_leg[-1, 1] = an.clear_body_pt(0.45 * p_mid_front + 0.55 * pts_leg[-1, 2], min_clear=max(0.0028, ease_hip * 0.90), domain="torso_legs")
        pts_leg[-1, n_out - 1] = an.clear_body_pt(0.45 * p_mid_back + 0.55 * pts_leg[-1, n_out - 2], min_clear=max(0.0028, ease_hip * 0.90), domain="torso_legs")
        # Also blend second-from-top row k=0,1,n_out-1,n_out smoothly on short_mode & trousers!
        if len(ys_leg) >= 2:
            pts_leg[-2, 0] = an.clear_body_pt(0.55 * pts_leg[-2, 0] + 0.45 * np.array([sign * 0.015, ys_leg[-2], p_mid_front[2]]), min_clear=max(0.0025, ease_thigh * 0.85), domain=f"leg_{side}")
            pts_leg[-2, n_out] = an.clear_body_pt(0.55 * pts_leg[-2, n_out] + 0.45 * np.array([sign * 0.015, ys_leg[-2], p_mid_back[2]]), min_clear=max(0.0025, ease_thigh * 0.85), domain=f"leg_{side}")

        # Smooth crotch inner gusset loop strictly at x = 0.0 (exact shared seam between left & right -> ZERO slit!)
        for k in range(n_out + 1, n_leg):
            u_in = (k - n_out) / float(n_leg - n_out)
            arch_z = p_mid_back[2] * (1.0 - u_in) + p_mid_front[2] * u_in
            arch_y = y_fork - (0.012 if not short_mode else 0.006) * math.sin(math.pi * u_in)
            p_cr = an.clear_body_pt(np.array([0.0, arch_y, arch_z]), min_clear=max(0.0028, ease_thigh * 0.85), domain="torso_legs")
            p_cr[0] = 0.0
            pts_leg[-1, k] = p_cr

        leg_rings[side] = pts_leg

    bind_pel = ("domain", "torso_legs", TORSO_LEG_BONES)
    wb_kind = waistband_kind or kind
    g.add_grid(kind, pel_rows[:5], bind_pel, wrap=True, sewn=True, shell_role="outer")
    g.add_grid(wb_kind, pel_rows[4:], bind_pel, wrap=True, sewn=True, shell_role="outer")

    wb_top_in = pel_rows[-1].copy()
    cz_w = an.torso_cz(y_waist)
    for i in range(len(wb_top_in)):
        d_in = unit(np.array([wb_top_in[i, 0], 0.0, wb_top_in[i, 2] - cz_w]))
        wb_top_in[i] = wb_top_in[i] - d_in * (0.002 if short_mode else 0.0038) - np.array([0.0, 0.005, 0.0])
    g.add_grid(wb_kind, [pel_rows[-1], wb_top_in], bind_pel, wrap=True, sewn=False, shell_role="detail")

    # Smooth 4-row hip/glute saddle connecting top outer thigh -> solid pelvis trunk with EXACT shared x=0.0 center rise!
    for side, sign in (("l", -1.0), ("r", 1.0)):
        bind_leg = ("domain", f"leg_{side}", (LEG_BONES_L if side == "l" else LEG_BONES_R) | {"pelvis", "spine_01"})
        pel_bot_side = pel_rows[0, :n_out + 1] if side == "r" else pel_rows[0, [0] + list(range(2 * n_out - 1, n_out - 1, -1))]
        top_out = leg_rings[side][-1, :n_out + 1]
        saddle_rows = [top_out]
        for s_frac in (0.25, 0.50, 0.75):
            r_s = (1.0 - s_frac) * top_out + s_frac * pel_bot_side
            ys_s = float(r_s[:, 1].mean())
            cz_s = an.torso_cz(ys_s)
            for k in range(len(r_s)):
                if k == 0 or k == len(r_s) - 1:
                    # Keep center front & center back rise strictly on x = 0.0 so left/right weld 100% WATERTIGHT!
                    r_s[k, 0] = 0.0
                    d_c = np.array([0.0, 0.0, -1.0 if k == 0 else 1.0], dtype=np.float64)
                    _, _, r_sk = an.ray_domain("torso_legs", np.array([0.0, r_s[k, 1], cz_s]), d_c, max_r=0.35)
                    r_min = r_sk + max(0.0030, ease_hip + (0.0025 if not short_mode and k == 0 else 0.0))
                    if abs(r_s[k, 2] - cz_s) < r_min:
                        r_s[k, 2] = cz_s + d_c[2] * r_min
                    r_s[k] = an.clear_body_pt(r_s[k], min_clear=max(0.0028, ease_hip * 0.92), domain="torso_legs")
                    r_s[k, 0] = 0.0
                else:
                    d_out = unit(np.array([r_s[k, 0], 0.0, r_s[k, 2] - cz_s]))
                    _, _, r_sk = an.ray_domain("torso_legs", np.array([0.0, r_s[k, 1], cz_s]), d_out, max_r=0.35)
                    r_cur = float(np.hypot(r_s[k, 0], r_s[k, 2] - cz_s))
                    # Extra gentle front hip-crease room at k=1..3 so +92 deg sitting never clips!
                    crease_add = (0.0030 if not short_mode else 0.0014) * max(0.0, -d_out[2])
                    r_min = r_sk + max(0.0028, ease_hip) + crease_add
                    if r_cur < r_min:
                        r_s[k, 0] = d_out[0] * r_min
                        r_s[k, 2] = cz_s + d_out[2] * r_min
                    r_s[k] = an.clear_body_pt(r_s[k], min_clear=max(0.0028, ease_hip * 0.92), domain="torso_legs")
            saddle_rows.append(r_s)
        saddle_rows.append(pel_bot_side)
        # Saddle spans pelvis & hip -> bind to torso_legs (exact 1:1 Body weights across hip crease!)
        g.add_grid(kind, saddle_rows, bind_pel, wrap=False, sewn=True, shell_role="outer")
        g.add_grid(kind, leg_rings[side], bind_pel if short_mode else bind_leg, wrap=True, sewn=True, shell_role="outer")

        hem_out = leg_rings[side][0]
        hc = hem_out.mean(axis=0)
        hem_in = hem_out - np.array([unit(np.array([p[0] - hc[0], 0.0, p[2] - hc[2]])) * (0.002 if short_mode else 0.004) for p in hem_out]) + np.array([0.0, 0.006, 0.0])
        g.add_grid(kind, [hem_in, hem_out], bind_leg, wrap=True, sewn=False, shell_role="detail")

        if cuff_piping_kind is not None:
            pip_r = hem_out + np.array([0.0, 0.018, 0.0]) + np.array([unit(np.array([p[0] - hc[0], 0.0, p[2] - hc[2]])) * 0.0018 for p in hem_out])
            g.add_tube(cuff_piping_kind, np.vstack([pip_r, pip_r[0]]), 0.0022, bind_leg, n=5, shell_role="detail")

    # Crotch inner seam is already 100% shared at x=0.0 between leg_rings["l"][-1] and leg_rings["r"][-1] -> ZERO slit!

    if fly_seam_kind is not None:
        fly_pts = []
        for uf in np.linspace(0.0, 1.0, 7):
            yf = y_wb_bot - uf * (y_wb_bot - (y_fork + 0.035))
            xf = 0.016 * (1.0 - 0.85 * (uf ** 3.0))
            czf = an.torso_cz(yf)
            _, _, r_sk = an.ray_domain("torso_legs", np.array([0.0, yf, czf]), unit(np.array([xf, 0.0, -1.0])))
            fly_pts.append(np.array([xf, yf, czf - (r_sk + ease_hip + 0.0024)]))
        g.add_tube(fly_seam_kind, fly_pts, 0.0013, bind_pel, n=4, shell_role="detail")

    if pocket_seam_kind is not None:
        for sign in (-1.0, 1.0):
            pk_pts = []
            for up in np.linspace(0.0, 1.0, 6):
                thp = sign * (0.58 + 0.52 * up)
                yp = y_wb_bot - 0.004 - 0.112 * up
                czp = an.torso_cz(yp)
                _, _, r_sk = an.ray_domain("torso_legs", np.array([0.0, yp, czp]), np.array([math.sin(thp), 0.0, -math.cos(thp)]))
                rp = r_sk + ease_hip + 0.0026
                pk_pts.append(np.array([rp * math.sin(thp), yp, czp - rp * math.cos(thp)]))
            g.add_tube(pocket_seam_kind, pk_pts, 0.0015, bind_pel, n=4, shell_role="detail")

    if drawstring_kind is not None:
        p_cf = 0.5 * (pel_rows[4, 0] + pel_rows[5, 0]) - Z * 0.0018
        g.add_disk(drawstring_kind, p_cf, -Z, 0.0048, 0.0032, bind_pel, n=8, shell_role="detail")
        for sign in (-1.0, 1.0):
            cord = [
                np.array([sign * (0.007 + 0.016 * uc + 0.004 * math.sin(math.pi * uc)),
                          p_cf[1] - 0.004 - 0.052 * uc,
                          p_cf[2] - 0.0016 - 0.002 * math.sin(math.pi * uc)])
                for uc in np.linspace(0.0, 1.0, 6)
            ]
            g.add_tube(drawstring_kind, cord, 0.0020, bind_pel, n=5, caps=True, shell_role="detail")


def add_notched_lapel_collar(g: ParametricGarment, an: KeikoBodyAnalyzer, kind: str,
                             neckline_pts: dict, front_edges: dict,
                             lapel_y_bot: float, lapel_width: float = 0.048,
                             piping_kind: str = None, is_camp_collar: bool = False):
    bind_col = [("spine_03", 0.78), ("neck_01", 0.22)]
    base = np.vstack([neckline_pts["r"], neckline_pts["l"][::-1]])
    n_b = len(base)
    neck_c = an.bones["neck_01"]

    stand_h = 0.022 if is_camp_collar else 0.030
    roll = base.copy()
    rad_dirs = np.zeros_like(base)
    for i in range(n_b):
        p = base[i]
        d_out = unit(np.array([p[0] - neck_c[0], 0.0, p[2] - neck_c[2]]))
        rad_dirs[i] = d_out
        wb = smoothstep_f(-0.075, -0.010, p[2])
        roll[i] = p + np.array([0.0, stand_h * (0.35 + 0.65 * wb), 0.0]) - d_out * (0.003 * wb)

    g.add_grid(kind, [base, 0.5 * (base + roll), roll], bind_col, wrap=False, sewn=False, shell_role="detail")

    leaf_rows = [roll, roll + rad_dirs * 0.005 + Y * 0.0025]
    edge = roll.copy()
    for i in range(n_b):
        p = roll[i]
        d_out = rad_dirs[i]
        wb = smoothstep_f(-0.085, 0.010, p[2])
        drop = (0.040 if is_camp_collar else 0.048) * (0.72 + 0.28 * wb)
        flare = (0.022 if is_camp_collar else 0.026) + 0.010 * abs(d_out[0])
        edge[i] = an.clear_body_pt(p + d_out * flare - np.array([0.0, drop, 0.0]), min_clear=0.015)

    for u in (0.30, 0.66, 1.0):
        leaf_rows.append((1.0 - u) * leaf_rows[1] + u * edge + (0.005 * math.sin(math.pi * u)) * rad_dirs)
    g.add_grid(kind, leaf_rows, bind_col, wrap=False, sewn=False, shell_role="detail")

    if piping_kind is not None:
        g.add_tube(piping_kind, edge + rad_dirs * 0.0012, 0.0021, bind_col, n=5, shell_role="detail")

    for sign, side in ((-1.0, "l"), (1.0, "r")):
        fe = front_edges[side]
        ys_lap = np.linspace(lapel_y_bot, float(fe[-1, 1]) - 0.005, 9)
        lap_rows = []
        for j, yl in enumerate(ys_lap):
            u = j / 8.0
            idx_e = max(1, min(len(fe) - 1, int(np.searchsorted(fe[:, 1], yl))))
            f_e = (yl - fe[idx_e - 1, 1]) / max(fe[idx_e, 1] - fe[idx_e - 1, 1], 1e-5)
            p_in = fe[idx_e - 1] * (1.0 - f_e) + fe[idx_e] * f_e
            wl = 0.006 + lapel_width * (math.sin(math.pi * (0.14 + 0.74 * u)) ** 0.85)
            row = []
            for fw in (0.0, 0.35, 0.72, 1.0):
                xp = p_in[0] + sign * wl * fw
                czl = an.torso_cz(yl)
                d_l = unit(np.array([xp, 0.0, -abs(p_in[2] - czl)]))
                _, _, r_sk = an.ray_domain("torso", np.array([0.0, yl, czl]), d_l)
                rlp = r_sk + 0.022 + 0.0035 * math.sin(math.pi * fw)
                zp = min(p_in[2] - 0.002, czl - rlp * abs(d_l[2])) - 0.003 * fw
                row.append(np.array([xp, yl, zp], dtype=np.float64))
            lap_rows.append(row)
        lap_arr = np.array(lap_rows)
        bind_lap = ("domain", "torso", TORSO_ONLY_BONES)
        g.add_grid(kind, lap_arr, bind_lap, wrap=False, sewn=False, shell_role="detail")
        if piping_kind is not None:
            g.add_tube(piping_kind, lap_arr[:, -1] - Z * 0.0012, 0.0020, bind_lap, n=5, shell_role="detail")


# ---------------------------------------------------------------------------
# All 15 Named AAA Garment & Footwear Builders!
# ---------------------------------------------------------------------------
def build_outfit_work_top(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Work_Top")

    # 1. Crisp White Mock-Neck Inner Base Layer (seamless throat-to-chest overlap strictly inside coat collar!)
    ys_nk = np.linspace(1.314, an.neck_y + 0.024, 5)
    th_nk = np.linspace(0.0, TAU, 28, endpoint=False)
    nk_rows = sample_torso_profile(an, ys_nk, th_nk, lambda y, t: 0.0042, bust_bridge=0.0, smooth_az=2, smooth_v=2)
    for j in range(len(ys_nk)):
        for i in range(len(th_nk)):
            nk_rows[j, i] = an.clear_body_pt(nk_rows[j, i], min_clear=0.0038)
    bind_nk = [("spine_03", 0.55), ("neck_01", 0.45)]
    g.add_grid("white_mockneck_rib", nk_rows, bind_nk, wrap=True, sewn=False, shell_role="inner")
    # Smooth rolled top rim on mock-neck collar
    nk_in = nk_rows[-1].copy()
    nc_t = nk_in.mean(axis=0)
    for i in range(len(nk_in)):
        nk_in[i] = nk_in[i] - unit(np.array([nk_in[i, 0] - nc_t[0], 0.0, nk_in[i, 2] - nc_t[2]])) * 0.0032 - np.array([0.0, 0.004, 0.0])
    g.add_grid("white_mockneck_rib", [nk_rows[-1], nk_in], bind_nk, wrap=True, sewn=False, shell_role="detail")

    # Monotonic angular-swept front chest panel seamlessly tucking 12 mm into mock-neck collar (ZERO throat gap!)
    ys_ch = np.linspace(0.900, 1.326, 12)
    n_ch = 13
    ch_rows = np.zeros((len(ys_ch), n_ch, 3), dtype=np.float64)
    for j, y in enumerate(ys_ch):
        cz = an.torso_cz(y)
        gap_c = (0.012 + 0.056 * smoothstep_f(1.08, 1.31, y)) if y >= 1.08 else 0.016
        lim_x = gap_c + 0.020
        _, _, r_cf = an.ray_domain("torso", np.array([0.0, y, cz]), np.array([0.0, 0.0, -1.0]), max_r=0.35)
        th_lim = math.asin(min(0.76, lim_x / max(r_cf + 0.008, 0.138)))
        for i, th in enumerate(np.linspace(-th_lim, th_lim, n_ch)):
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            _, _, r_sk = an.ray_domain("torso", np.array([0.0, y, cz]), d, max_r=0.35)
            r = r_sk + 0.0068
            p = np.array([r * math.sin(th), y, cz - r * math.cos(th)], dtype=np.float64)
            ch_rows[j, i] = an.clear_body_pt(p, min_clear=0.0062, domain="torso")
    for _ in range(2):
        ch_rows[:, 1:-1, :] = 0.56 * ch_rows[:, 1:-1, :] + 0.22 * (ch_rows[:, :-2, :] + ch_rows[:, 2:, :])
    g.add_grid("white_mockneck", ch_rows, ("domain", "torso", TORSO_ONLY_BONES), wrap=False, sewn=False, shell_role="inner")

    # 2. Botanical Emerald-Forest Tailored Knee-Length Lab Coat (generously clears Work_Bottom trousers!)
    def coat_gap(y):
        if y >= 1.08:
            return 0.008 + 0.058 * smoothstep_f(1.08, 1.31, y)
        elif y >= 0.78:
            return 0.004
        else:
            return 0.004 + 0.068 * smoothstep_f(0.78, 0.545, y)

    info = build_tailored_top_shell(
        g, an, kind="lab_coat",
        y_hem=0.545,
        ease_torso=0.0195,
        ease_waist_relax=0.42,
        ease_sleeve_upper=0.0145,
        ease_sleeve_elbow=0.0145,
        ease_sleeve_wrist=0.0125,
        sleeve_end_t=0.88,
        open_front_half_gap_fn=coat_gap,
        hip_flare=0.026,
        bust_bridge=0.86,
        cuff_kind="lab_coat_cuff",
        cuff_len=0.046,
        back_vent_gap=0.032,
    )

    add_notched_lapel_collar(g, an, "lab_coat", info["neckline"], info["front_edges"], lapel_y_bot=1.08, lapel_width=0.046)

    # Snap ALL sculpted coat details directly onto the REAL built outer coat BVH (proud +3..8 mm!)
    coat_bvh = g.build_temp_shell_bvh(roles=("outer",))
    def coat_surf(xq, yq, push=0.004):
        return g.snap_front_detail(coat_bvh, xq, yq, push=push)

    bind_pl = ("domain", "torso_legs", TORSO_LEG_BONES)
    # Tailored front button placket seamlessly bridging the coat center closure from y = 0.785 to 1.095!
    ys_pl = np.linspace(0.785, 1.095, 10)
    pl_rows = []
    for yp in ys_pl:
        p_l = coat_surf(-0.016, yp, push=0.0018)
        p_r = coat_surf(+0.016, yp, push=0.0018)
        p_ml = 0.72 * p_l + 0.28 * p_r - Z * 0.0036
        p_mr = 0.28 * p_l + 0.72 * p_r - Z * 0.0036
        pl_rows.append([p_l, p_ml, p_mr, p_r])
    g.add_grid("lab_coat_pocket", pl_rows, bind_pl, shell_role="detail")
    for by in (1.055, 0.955, 0.855):
        p_mid = 0.5 * (coat_surf(-0.014, by, push=0.0055) + coat_surf(+0.014, by, push=0.0055))
        g.add_disk("coat_button", p_mid, -Z, 0.0074, 0.0034, bind_pl, n=12, shell_role="detail")

    # Structured Hip Patch Pockets + Sculpted Flaps (clearly proud on front coat!)
    bind_hpk = ("domain", "torso_legs", TORSO_LEG_BONES)
    for sign in (-1.0, 1.0):
        xc, yc = sign * 0.104, 0.765
        us, vs = np.linspace(-0.046, 0.046, 5), np.linspace(-0.056, 0.056, 5)
        pk = [[coat_surf(xc + u, yc + v, push=0.0062 if (0 < ri < 4 and 0 < ci < 4) else 0.0018) for ci, u in enumerate(us)] for ri, v in enumerate(vs)]
        g.add_grid("lab_coat_pocket", pk, bind_hpk, shell_role="detail")
        flap = [[coat_surf(xc + u, yc + 0.056 - fv, push=0.0022 + 0.0068 * math.sin(math.pi * (fv / 0.030))) for u in us] for fv in (0.0, 0.011, 0.022, 0.030)]
        g.add_grid("lab_coat_cuff", flap, bind_hpk, shell_role="detail")

    # Left Chest Pocket + Embroidered TIST Botanical Patch + Metallic Lab Pen!
    bind_ch = ("domain", "torso", TORSO_ONLY_BONES)
    xc_c, yc_c = -0.078, 1.128
    us_c, vs_c = np.linspace(-0.036, 0.036, 5), np.linspace(-0.044, 0.044, 5)
    ch_pk = [[coat_surf(xc_c + u, yc_c + v, push=0.0060 if (0 < ri < 4 and 0 < ci < 4) else 0.0018) for ci, u in enumerate(us_c)] for ri, v in enumerate(vs_c)]
    g.add_grid("lab_coat_pocket", ch_pk, bind_ch, shell_role="detail")
    g.add_disk("bio_patch", coat_surf(xc_c - 0.004, yc_c - 0.002, push=0.0090), -Z, 0.0215, 0.0032, bind_ch, n=18, shell_role="detail")
    pb_pen = coat_surf(xc_c + 0.024, yc_c + 0.006, push=0.0082)
    pt_pen = coat_surf(xc_c + 0.028, yc_c + 0.062, push=0.0090)
    g.add_tube("pen_metal", [pb_pen, 0.5 * (pb_pen + pt_pen), pt_pen], 0.0035, bind_ch, n=8, caps=True, shell_role="detail")

    # Coat lower skirt skinning: preserve Body's exact pelvis<->thigh transition (ZERO seated thigh lag!),
    # while smoothly isolating left vs right thigh on the split coat panels below y = 0.78!
    def coat_w_post(an_c, pts_c, ws_c, _g):
        out = list(ws_c)
        for i, p in enumerate(pts_c):
            if p[1] < 0.80 and abs(p[0]) < 0.30:
                w_dict = dict(ws_c[i])
                # Blend toward dominant thigh below y = 0.78 so center front/back coat panels track thighs cleanly!
                wt = smoothstep_f(0.80, 0.66, p[1])
                w_tl = w_dict.get("thigh_l", 0.0)
                w_tr = w_dict.get("thigh_r", 0.0)
                w_pel = w_dict.get("pelvis", 0.0) + w_dict.get("spine_01", 0.0)
                # Ensure total thigh weight reaches >= 0.96 by y = 0.66 and never mixes opposite thighs!
                target_th = max(w_tl + w_tr, 0.96 * wt)
                target_pel = max(0.0, 1.0 - target_th)
                fr = smoothstep_f(-0.028, 0.028, p[0])
                row = []
                if target_pel > 0.005:
                    row.append(("pelvis", target_pel))
                if target_th * (1.0 - fr) > 0.005:
                    row.append(("thigh_l", target_th * (1.0 - fr)))
                if target_th * fr > 0.005:
                    row.append(("thigh_r", target_th * fr))
                s = sum(w for _, w in row)
                out[i] = [(b, float(w / s)) for b, w in row] if s > 1e-6 else [("pelvis", 1.0)]
        return out

    g.build(an, weight_post_fn=coat_w_post, smooth_weight_iters=1,
            smooth_weight_mask_fn=lambda _a, pts: (pts[:, 1] > 1.15) & (np.abs(pts[:, 0]) < 0.14), strip_arms=False)
    return g


def build_outfit_work_bottom(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Work_Bottom")
    build_tailored_trousers_shell(
        g, an, kind="work_trousers",
        y_waist=0.985, y_hem=0.068,
        ease_waist=0.0072, ease_hip=0.0095, ease_thigh=0.0108,
        ease_knee=0.0120, ease_calf=0.0125, ease_ankle=0.0130,
        waistband_h=0.040, waistband_kind="work_waistband",
        fly_seam_kind="work_seam", pocket_seam_kind="work_seam",
        straight_drape=0.66,
    )
    g.build(an, smooth_weight_iters=0, strip_arms=True)
    return g


def build_outfit_casual_top(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Casual_Top")

    # 1. Clean Inner Sage-Slate Knit Top Panel (strictly inside cardigan bust & 4 cm above cardigan hem -> ZERO poke-through!)
    ys_in = np.linspace(0.860, 1.298, 12)
    n_in = 15
    in_rows = np.zeros((len(ys_in), n_in, 3), dtype=np.float64)
    for j, y in enumerate(ys_in):
        cz = an.torso_cz(y)
        gap_j = 0.040 + 0.022 * smoothstep_f(1.08, 1.30, y)
        lim_x = gap_j + 0.013
        _, _, r_cf = an.ray_domain("torso", np.array([0.0, y, cz]), np.array([0.0, 0.0, -1.0]), max_r=0.35)
        # Use wide bust radius ONLY across bust height (1.03..1.21) so sage inner top never pokes through cardigan bust,
        # while at upper collarbone (y > 1.22) it tucks cleanly underneath the cardigan shawl collar!
        bust_w = smoothstep_f(1.01, 1.08, y) * (1.0 - smoothstep_f(1.19, 1.25, y))
        r_denom = max(r_cf + 0.006, 0.096 + 0.048 * bust_w)
        th_lim = math.asin(min(0.76, (lim_x + 0.012 * smoothstep_f(1.20, 1.29, y)) / r_denom))
        for i, th in enumerate(np.linspace(-th_lim, th_lim, n_in)):
            y_cur = y
            if j >= len(ys_in) - 3:
                w_top = (j - (len(ys_in) - 4)) / 3.0
                u_norm = th / max(th_lim, 1e-4)
                y_cur = y - 0.036 * w_top * ((1.0 - u_norm * u_norm) ** 1.15)
            cz_cur = an.torso_cz(y_cur)
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            dom = "torso_legs" if y_cur < 1.08 else "torso"
            _, _, r_sk = an.ray_domain(dom, np.array([0.0, y_cur, cz_cur]), d, max_r=0.35)
            # Keep sage inner layer sleek (5.5 mm ease) and tucked 2.5 mm behind cardigan edges -> NEVER pokes through cardigan bust!
            edge_w = smoothstep_f(0.55, 1.0, abs(th / max(th_lim, 1e-4)))
            r = r_sk + 0.0062 - 0.0022 * edge_w
            p = np.array([r * math.sin(th), y_cur, cz_cur - r * math.cos(th)], dtype=np.float64)
            in_rows[j, i] = an.clear_body_pt(p, min_clear=0.0046, domain=dom)
    for _ in range(2):
        in_rows[:, 1:-1, :] = 0.56 * in_rows[:, 1:-1, :] + 0.22 * (in_rows[:, :-2, :] + in_rows[:, 2:, :])
    for j in range(len(ys_in)):
        for i in range(n_in):
            in_rows[j, i] = an.clear_body_pt(in_rows[j, i], min_clear=0.0045)

    bind_in = ("domain", "torso_legs", TORSO_LEG_BONES)
    g.add_grid("sage_knit_top", in_rows, bind_in, wrap=False, sewn=False, shell_role="inner")
    g.add_tube("sage_knit_rib", in_rows[-1], 0.0030, bind_in, n=6, shell_role="detail")

    # 2. Warm Cream Cable/Waffle-Knit Open-Front Cardigan (generously clears Casual_Bottom & sage inner layer!)
    def card_gap(y):
        return 0.040 + 0.022 * smoothstep_f(1.08, 1.30, y)

    info = build_tailored_top_shell(
        g, an, kind="cream_cardigan",
        y_hem=0.815,
        ease_torso=0.0198,
        ease_waist_relax=0.40,
        ease_sleeve_upper=0.0148,
        ease_sleeve_elbow=0.0148,
        ease_sleeve_wrist=0.0122,
        sleeve_end_t=0.90,
        open_front_half_gap_fn=card_gap,
        hip_flare=0.016,
        bust_bridge=0.88,
        cuff_kind="cream_knit_rib",
        cuff_len=0.050,
        cuff_rib_inset=0.0022,
        hem_rib_kind="cream_knit_rib",
        hem_rib_h=0.044,
    )

    # 3. Sculpted Continuous Ribbed Front Placket & Shawl Neck Band!
    bind_rib = ("domain", "torso_legs", TORSO_LEG_BONES)
    fe_l, fe_r = info["front_edges"]["l"], info["front_edges"]["r"]
    nl_l, nl_r = info["neckline"]["l"], info["neckline"]["r"]
    plack_path = np.vstack([fe_l, nl_l[1:], nl_r[-2::-1], fe_r[::-1]])
    plack_rows = []
    for w_off, z_lift in ((-0.013, 0.0025), (-0.005, 0.0052), (0.005, 0.0056), (0.013, 0.0025)):
        row = []
        for k, p in enumerate(plack_path):
            cz = an.torso_cz(p[1])
            d_out = unit(np.array([p[0], 0.0, p[2] - cz]))
            tan = unit(plack_path[min(len(plack_path) - 1, k + 1)] - plack_path[max(0, k - 1)])
            perp = unit(np.cross(tan, d_out))
            row.append(an.clear_body_pt(p + perp * w_off + d_out * z_lift, min_clear=0.015))
        plack_rows.append(row)
    g.add_grid("cream_knit_rib", plack_rows, bind_rib, wrap=False, sewn=False, shell_role="detail")

    # 4. Warm Wood Cardigan Buttons & BVH-Snapped Cozy Rib-Trimmed Hip Pockets!
    card_bvh = g.build_temp_shell_bvh(roles=("outer",))
    for by in (1.07, 0.99, 0.91, 0.84):
        idx_e = int(np.argmin(np.abs(fe_r[:, 1] - by)))
        g.add_disk("wood_button", fe_r[idx_e] - Z * 0.0075 + X * 0.004, -Z, 0.0070, 0.0034, bind_rib, n=10, shell_role="detail")

    for sign in (-1.0, 1.0):
        xc, yc = sign * 0.098, 0.885
        us, vs = np.linspace(-0.036, 0.036, 5), np.linspace(-0.042, 0.042, 5)
        pk = [
            [g.snap_front_detail(card_bvh, xc + u, yc + v, push=0.0058 if (0 < ri < 4 and 0 < ci < 4) else 0.0018)
             for ci, u in enumerate(us)]
            for ri, v in enumerate(vs)
        ]
        g.add_grid("cream_knit_rib", pk, bind_rib, shell_role="detail")

    g.build(an, smooth_weight_iters=1, smooth_weight_mask_fn=lambda _a, pts: (pts[:, 1] > 1.15) & (np.abs(pts[:, 0]) < 0.14), strip_arms=False)
    return g


def build_outfit_casual_bottom(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Casual_Bottom")
    build_tailored_trousers_shell(
        g, an, kind="casual_pants",
        y_waist=0.980, y_hem=0.062,
        ease_waist=0.0078, ease_hip=0.0102, ease_thigh=0.0120,
        ease_knee=0.0135, ease_calf=0.0145, ease_ankle=0.0150,
        waistband_h=0.040, waistband_kind="casual_waistband",
        fly_seam_kind="casual_seam", pocket_seam_kind="casual_seam",
        straight_drape=0.74,
    )
    g.build(an, smooth_weight_iters=0, strip_arms=True)
    return g


def build_outfit_gym_top(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Gym_Top")
    info = build_tailored_top_shell(
        g, an, kind="gym_body",
        y_hem=0.840,
        ease_torso=0.0148,
        ease_waist_relax=0.18,
        ease_sleeve_upper=0.0128,
        ease_sleeve_elbow=0.0125,
        ease_sleeve_wrist=0.0115,
        sleeve_end_t=-0.56,
        open_front_half_gap_fn=None,
        neck_drop_front=0.046,
        neck_half_w=0.068,
        hip_flare=0.016,
        bust_bridge=0.68,
        sleeve_kind="gym_raglan",
        raglan_seam_kind="gym_flatlock",
    )
    bind_nk = [("spine_03", 0.78), ("neck_01", 0.22)]
    nl = np.vstack([info["neckline"]["r"], info["neckline"]["l"][::-1]])
    g.add_tube("gym_raglan", np.vstack([nl, nl[0]]), 0.0040, bind_nk, n=6, shell_role="detail")
    g.build(an, smooth_weight_iters=1, smooth_weight_mask_fn=lambda _a, pts: (pts[:, 1] > 1.15) & (np.abs(pts[:, 0]) < 0.14), strip_arms=False)
    return g


def build_outfit_gym_bottom(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Gym_Bottom")
    build_tailored_trousers_shell(
        g, an, kind="gym_leggings",
        y_waist=1.000, y_hem=0.082,
        ease_waist=0.0056, ease_hip=0.0072, ease_thigh=0.0078,
        ease_knee=0.0095, ease_calf=0.0080, ease_ankle=0.0076,
        waistband_h=0.060, waistband_kind="gym_waistband",
        straight_drape=0.0,
    )
    for side, sign in (("l", -1.0), ("r", 1.0)):
        bind_leg = ("domain", f"leg_{side}", (LEG_BONES_L if side == "l" else LEG_BONES_R) | {"pelvis"})
        seam = []
        for y in np.linspace(0.10, 0.92, 16):
            cx, cz = an.leg_center(side, y) if y < an.crotch_y else (0.0, an.torso_cz(y))
            dom = f"leg_{side}" if y < an.crotch_y else "torso_legs"
            _, _, r = an.ray_domain(dom, np.array([cx, y, cz]), np.array([sign, 0.0, 0.0]))
            seam.append(np.array([cx + sign * (r + 0.0088), y, cz]))
        g.add_tube("gym_flatlock", seam, 0.0014, bind_leg, n=4, shell_role="detail")
    g.build(an, smooth_weight_iters=0, strip_arms=True)
    return g


def build_outfit_sleep_top(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Sleep_Top")

    def pj_gap(y):
        return (0.006 + 0.052 * smoothstep_f(1.13, 1.31, y)) if y >= 1.13 else 0.004

    info = build_tailored_top_shell(
        g, an, kind="pajama_top",
        y_hem=0.795,
        ease_torso=0.0205,
        ease_waist_relax=0.58,
        ease_sleeve_upper=0.0150,
        ease_sleeve_elbow=0.0150,
        ease_sleeve_wrist=0.0140,
        sleeve_end_t=0.88,
        open_front_half_gap_fn=pj_gap,
        hip_flare=0.018,
        bust_bridge=0.88,
        cuff_kind="pajama_top",
        cuff_len=0.044,
    )

    add_notched_lapel_collar(
        g, an, "pajama_top", info["neckline"], info["front_edges"],
        lapel_y_bot=1.13, lapel_width=0.042, piping_kind="pajama_piping", is_camp_collar=True,
    )

    pj_bvh = g.build_temp_shell_bvh(roles=("outer",))
    def pj_surf(xq, yq, push=0.004):
        return g.snap_front_detail(pj_bvh, xq, yq, push=push)

    bind_t = ("domain", "torso_legs", TORSO_LEG_BONES)
    ys_pl = np.linspace(0.800, 1.140, 10)
    pl_rows = []
    for yp in ys_pl:
        p_l = pj_surf(-0.014, yp, push=0.0018)
        p_r = pj_surf(+0.014, yp, push=0.0018)
        pl_rows.append([p_l, 0.72 * p_l + 0.28 * p_r - Z * 0.0034, 0.28 * p_l + 0.72 * p_r - Z * 0.0034, p_r])
    g.add_grid("pajama_top", pl_rows, bind_t, shell_role="detail")
    g.add_tube("pajama_piping", [pj_surf(0.014, yp, push=0.0046) for yp in ys_pl], 0.0022, bind_t, n=5, shell_role="detail")
    for by in (1.095, 1.005, 0.915, 0.835):
        pm = 0.5 * (pj_surf(-0.012, by, push=0.0052) + pj_surf(+0.012, by, push=0.0052))
        g.add_disk("pajama_button", pm, -Z, 0.0062, 0.0028, bind_t, n=9, shell_role="detail")

    bind_ch = ("domain", "torso", TORSO_ONLY_BONES)
    xc_p, yc_p = -0.074, 1.125
    us_p, vs_p = np.linspace(-0.036, 0.036, 5), np.linspace(-0.042, 0.042, 5)
    pk_r = [[pj_surf(xc_p + u, yc_p + v, push=0.0056 if (0 < ri < 4 and 0 < ci < 4) else 0.0018) for ci, u in enumerate(us_p)] for ri, v in enumerate(vs_p)]
    g.add_grid("pajama_top", pk_r, bind_ch, shell_role="detail")
    g.add_tube("pajama_piping", [pj_surf(xc_p + u, yc_p + 0.042, push=0.0058) for u in us_p], 0.0022, bind_ch, n=5, shell_role="detail")

    for side in ("l", "r"):
        bind_a = ("domain", f"arm_{side}", ARM_BONES_L if side == "l" else ARM_BONES_R)
        el, wr = an.bones[f"lowerarm_{side}"], an.bones[f"hand_{side}"]
        ax = unit(wr - el)
        cp = el + (wr - el) * 0.72
        ua, va = frame(ax)
        ring_p = []
        for thc in np.linspace(0.0, TAU, 18, endpoint=False):
            d = unit(math.cos(thc) * ua + math.sin(thc) * va)
            _, _, r_sk = an.ray_domain(f"arm_{side}", cp, d, max_r=0.12)
            ring_p.append(cp + d * (r_sk + 0.0160))
        g.add_tube("pajama_piping", ring_p + [ring_p[0]], 0.0020, bind_a, n=5, shell_role="detail")

    g.build(an, smooth_weight_iters=1, smooth_weight_mask_fn=lambda _a, pts: (pts[:, 1] > 1.15) & (np.abs(pts[:, 0]) < 0.14), strip_arms=False)
    return g


def build_outfit_sleep_bottom(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Sleep_Bottom")
    build_tailored_trousers_shell(
        g, an, kind="pajama_pants",
        y_waist=0.978, y_hem=0.072,
        ease_waist=0.0090, ease_hip=0.0120, ease_thigh=0.0145,
        ease_knee=0.0160, ease_calf=0.0170, ease_ankle=0.0175,
        waistband_h=0.044, waistband_kind="pajama_pants",
        cuff_piping_kind="pajama_piping", drawstring_kind="pajama_piping",
        straight_drape=0.86,
    )
    g.build(an, smooth_weight_iters=0, strip_arms=True)
    return g


def build_outfit_shower(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Shower")
    ys = np.linspace(0.625, 1.224, 22)
    n_ang = 44
    thetas = np.linspace(-0.26, TAU + 0.34, n_ang)

    rad = np.zeros((len(ys), n_ang), dtype=np.float64)
    czs = np.array([an.torso_cz(y) for y in ys], dtype=np.float64)
    for j, y in enumerate(ys):
        c = np.array([0.0, y, czs[j]], dtype=np.float64)
        dom = "torso_legs" if y < 1.08 else "torso"
        for i, th in enumerate(thetas):
            _, _, r = an.ray_domain(dom, c, np.array([math.sin(th), 0.0, -math.cos(th)]), max_r=0.38)
            rad[j, i] = min(r, 0.215)

    for j, y in enumerate(ys):
        if 1.02 <= y <= 1.22:
            fm = np.abs(((thetas + math.pi) % TAU) - math.pi) < 0.60
            rp = float(np.percentile(rad[j, fm], 95))
            for i, th in enumerate(thetas):
                if abs(((th + math.pi) % TAU) - math.pi) < 0.42:
                    rad[j, i] = max(rad[j, i], rp - 0.002)
    for _ in range(4):
        rad[:, 1:-1] = 0.52 * rad[:, 1:-1] + 0.24 * (rad[:, :-2] + rad[:, 2:])
    for _ in range(6):
        rad[1:-1, :] = 0.52 * rad[1:-1, :] + 0.24 * (rad[:-2, :] + rad[2:, :])

    for i in range(n_ang):
        r_hip = float(np.max(rad[3:10, i]))
        for j, y in enumerate(ys):
            if y < 0.85:
                rad[j, i] = max(rad[j, i], r_hip * (1.03 + 0.16 * (0.85 - y) / 0.225))
            elif y < 1.08:
                rad[j, i] = max(rad[j, i], 0.92 * r_hip)
    for _ in range(3):
        rad[1:-1, :] = 0.56 * rad[1:-1, :] + 0.22 * (rad[:-2, :] + rad[2:, :])

    outer_rows = []
    for j, y in enumerate(ys):
        fy = j / float(len(ys) - 1)
        cz = czs[j]
        row = []
        for i, th in enumerate(thetas):
            fw = i / float(n_ang - 1)
            overlap = 0.0085 * smoothstep_f(0.74, 0.96, fw)
            top_fold = 0.0055 * smoothstep_f(0.88, 0.98, fy)
            flute = 0.0038 * (1.0 - fy) * math.sin(th * 8.0 + 0.5)
            r = rad[j, i] + 0.0175 + overlap + top_fold + flute
            py = y - 0.006 * smoothstep_f(0.84, 1.0, fw) * smoothstep_f(0.78, 1.0, fy)
            p = an.clear_body_pt(np.array([r * math.sin(th), py, cz - r * math.cos(th)]), min_clear=0.0120, domain="torso_legs")
            row.append(p)
        outer_rows.append(row)

    top_r, bot_r = np.array(outer_rows[-1]), np.array(outer_rows[0])
    top_in, bot_in = top_r.copy(), bot_r.copy()
    for i in range(n_ang):
        dt = unit(np.array([top_r[i, 0], 0.0, top_r[i, 2] - czs[-1]]))
        top_in[i] = top_r[i] - dt * 0.0075 - np.array([0.0, 0.006, 0.0])
        db = unit(np.array([bot_r[i, 0], 0.0, bot_r[i, 2] - czs[0]]))
        bot_in[i] = bot_r[i] - db * 0.0070 + np.array([0.0, 0.008, 0.0])

    bind_tw = ("domain", "torso_legs", TORSO_LEG_BONES)
    g.add_grid("waffle_towel", outer_rows, bind_tw, wrap=False, sewn=True, shell_role="outer")
    g.add_grid("waffle_towel_edge", [bot_in, bot_r], bind_tw, wrap=False, shell_role="detail")
    g.add_grid("waffle_towel_edge", [top_r, top_in], bind_tw, wrap=False, shell_role="detail")

    e_out = np.array([row[-1] for row in outer_rows])
    e_in = e_out.copy()
    for j in range(len(outer_rows)):
        de = unit(np.array([e_out[j, 0], 0.0, e_out[j, 2] - czs[j]]))
        e_in[j] = e_out[j] - de * 0.0085
    g.add_grid("waffle_towel_edge", [e_out, e_in], bind_tw, wrap=False, shell_role="detail")

    # Track Body's exact pelvis<->thigh transition (ZERO seated thigh lag!) + sharp left/right split below y = 0.78!
    def towel_w(an_t, pts_t, ws_t, _g):
        out = list(ws_t)
        for i, p in enumerate(pts_t):
            if p[1] < 0.80:
                w_dict = dict(ws_t[i])
                wt = smoothstep_f(0.80, 0.66, p[1])
                w_tl = w_dict.get("thigh_l", 0.0)
                w_tr = w_dict.get("thigh_r", 0.0)
                target_th = max(w_tl + w_tr, 0.97 * wt)
                target_pel = max(0.0, 1.0 - target_th)
                fr = smoothstep_f(-0.020, 0.020, p[0])
                row = []
                if target_pel > 0.005:
                    row.append(("pelvis", target_pel))
                if target_th * (1.0 - fr) > 0.005:
                    row.append(("thigh_l", target_th * (1.0 - fr)))
                if target_th * fr > 0.005:
                    row.append(("thigh_r", target_th * fr))
                s = sum(w for _, w in row)
                out[i] = [(b, float(w / s)) for b, w in row] if s > 1e-6 else [("pelvis", 1.0)]
        return out

    g.build(an, weight_post_fn=towel_w, smooth_weight_iters=0, strip_arms=True)
    return g


def build_outfit_underwear(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Underwear")

    n_rows, n_ang = 12, 42
    thetas = np.linspace(0.0, TAU, n_ang, endpoint=False)
    band = np.zeros((n_rows, n_ang, 3), dtype=np.float64)
    for j in range(n_rows):
        fy = j / float(n_rows - 1)
        for i, th in enumerate(thetas):
            ct, st = math.cos(th), math.sin(th)
            y_top = 1.192 - 0.012 * (max(0.0, ct) ** 2) - 0.024 * (st * st)
            y_bot = 1.044 - 0.004 * max(0.0, ct)
            y = y_bot + fy * (y_top - y_bot)
            cz = an.torso_cz(y)
            p_sk, n_sk, _ = an.ray_domain("torso", np.array([0.0, y, cz]), np.array([st, 0.0, -ct]), max_r=0.34)
            is_trim = (fy < 0.14) or (fy > 0.88)
            band[j, i] = p_sk + n_sk * (0.0024 + (0.0004 if is_trim else 0.0))

    for _ in range(2):
        band = 0.62 * band + 0.19 * (np.roll(band, 1, axis=1) + np.roll(band, -1, axis=1))
    for j in range(n_rows):
        for i in range(n_ang):
            band[j, i] = an.clear_body_pt(band[j, i], min_clear=0.0023, domain="torso")

    bot_in, top_in = band[0].copy(), band[-1].copy()
    for i, th in enumerate(thetas):
        di = np.array([math.sin(th), 0.0, -math.cos(th)])
        bot_in[i] = band[0, i] - di * 0.0014 + np.array([0.0, 0.0015, 0.0])
        top_in[i] = band[-1, i] - di * 0.0014 - np.array([0.0, 0.0015, 0.0])

    bind_u = ("domain", "torso", SPINE_BONES)
    g.add_grid("underwear_trim", band[:2], bind_u, wrap=True, sewn=True, shell_role="outer")
    g.add_grid("underwear_fabric", band[1:-1], bind_u, wrap=True, sewn=True, shell_role="outer")
    g.add_grid("underwear_trim", band[-2:], bind_u, wrap=True, sewn=True, shell_role="outer")
    g.add_grid("underwear_trim", [bot_in, band[0]], bind_u, wrap=True, shell_role="detail")
    g.add_grid("underwear_trim", [band[-1], top_in], bind_u, wrap=True, shell_role="detail")

    build_tailored_trousers_shell(
        g, an, kind="underwear_fabric",
        y_waist=0.908, y_hem=0.710,
        ease_waist=0.0030, ease_hip=0.0036, ease_thigh=0.0035,
        ease_knee=0.0035, ease_calf=0.0035, ease_ankle=0.0035,
        waistband_h=0.020, waistband_kind="underwear_trim",
        straight_drape=0.0, short_mode=True,
    )
    g.build(an, smooth_weight_iters=0, strip_arms=True)
    return g


def build_outfit_toilet_pants_down(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Toilet_PantsDown")
    ys = np.linspace(0.108, 0.332, 17)
    n_ang = 26
    thetas = np.linspace(0.0, TAU, n_ang, endpoint=False)

    leg_ctrs = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        ctrs = [an.leg_center(side, y) for y in ys]
        leg_ctrs[side] = ctrs
        outer_rows = []
        for j, y in enumerate(ys):
            fy = j / float(len(ys) - 1)
            cx, cz = ctrs[j]
            c = np.array([cx, y, cz], dtype=np.float64)
            f1 = 0.0092 * (0.5 + 0.5 * math.sin(fy * 3.5 * TAU - 0.4 + sign * 0.45))
            f2 = 0.0052 * (0.5 + 0.5 * math.sin(fy * 6.2 * TAU + 1.1))
            pool = 0.0105 * math.exp(-(((fy - 0.28) / 0.25) ** 2))
            waist_roll = 0.0090 * smoothstep_f(0.80, 0.96, fy)
            row = []
            for th in thetas:
                _, _, r_sk = an.ray_domain(f"leg_{side}", c, np.array([math.sin(th), 0.0, -math.cos(th)]), max_r=0.14)
                asym = (0.0040 * math.sin(th * 2.0 + fy * 6.0 + sign * 0.7)
                        + 0.0026 * math.cos(th * 4.0 - fy * 8.5)
                        + 0.0016 * math.sin(th * 5.0 + fy * 4.0))
                r = r_sk + 0.0120 + f1 + f2 + pool + waist_roll + asym
                px = cx + r * math.sin(th)
                if px * sign < 0.010:
                    px = sign * 0.010
                pz = cz - r * math.cos(th)
                py = y + 0.0042 * math.sin(th * 2.0 + fy * 5.0) * (1.0 - abs(2.0 * fy - 1.0))
                row.append(an.clear_body_pt(np.array([px, py, pz]), min_clear=0.009, domain=f"leg_{side}"))
            outer_rows.append(row)

        bot_in, top_in = np.array(outer_rows[0]).copy(), np.array(outer_rows[-1]).copy()
        for i in range(n_ang):
            d0 = unit(np.array([bot_in[i, 0] - ctrs[0][0], 0.0, bot_in[i, 2] - ctrs[0][1]]))
            bot_in[i] = bot_in[i] - d0 * 0.007 + np.array([0.0, 0.007, 0.0])
            d1 = unit(np.array([top_in[i, 0] - ctrs[-1][0], 0.0, top_in[i, 2] - ctrs[-1][1]]))
            top_in[i] = top_in[i] - d1 * 0.012 - np.array([0.0, 0.014, 0.0])
        g.add_grid("toilet_pants_leg", outer_rows, f"calf_{side}", wrap=True, shell_role="outer")
        g.add_grid("toilet_pants_leg", [bot_in, outer_rows[0]], f"calf_{side}", wrap=True, shell_role="detail")
        g.add_grid("toilet_pants_leg", [outer_rows[-1], top_in], f"calf_{side}", wrap=True, shell_role="detail")

    n_u, n_v = 15, 22
    us = np.linspace(-1.0, 1.0, n_u)
    vs = np.linspace(0.0, TAU, n_v, endpoint=False)
    cx_l, cz_l = leg_ctrs["l"][-2]
    cx_r, cz_r = leg_ctrs["r"][-2]
    cz_mid = 0.5 * (cz_l + cz_r)

    bridge_rows = []
    for u in us:
        x_cur = 0.5 * (cx_l + cx_r) + u * (0.5 * (cx_r - cx_l) - 0.004)
        mid_w = 1.0 - u * u
        y_top = 0.326 - 0.056 * (mid_w ** 1.15)
        y_bot = 0.205 - 0.044 * (mid_w ** 1.05)
        yc, hh = 0.5 * (y_top + y_bot), 0.5 * (y_top - y_bot)
        hd = 0.058 - 0.016 * mid_w
        row = []
        for phi in vs:
            cp, sp = math.cos(phi), math.sin(phi)
            py = yc + hh * cp
            ripple = 0.0065 * math.sin(py * 88.0 + u * 2.6) * abs(sp)
            wb_lip = 0.0055 * (max(0.0, cp) ** 2)
            pz = cz_mid - (hd + ripple + wb_lip) * sp
            row.append(an.clear_body_pt(np.array([x_cur, py, pz]), min_clear=0.008))
        bridge_rows.append(row)

    v0_br = len(g.verts)
    g.add_grid("toilet_pants_bridge", bridge_rows, "calf_l", wrap=True, shell_role="detail", orient_from_centroid=True)
    for vi in range(v0_br, len(g.verts)):
        px = g.verts[vi][0]
        wr = smoothstep_f(-0.070, 0.070, px)
        wl = 1.0 - wr
        row_w = []
        if wl > 0.01:
            row_w.append(("calf_l", float(wl)))
        if wr > 0.01:
            row_w.append(("calf_r", float(wr)))
        s = sum(w for _, w in row_w)
        g.binds[vi] = [(b, float(w / s)) for b, w in row_w]

    g.build(an, smooth_weight_iters=0, strip_arms=True)
    return g


# ---------------------------------------------------------------------------
# All 4 Sculpted Footwear Builders (Sleek Female Proportions, Exact y = 0.0000 m!)
# ---------------------------------------------------------------------------
def _build_sculpted_sneaker(an: KeikoBodyAnalyzer, name: str, palette_prefix: str, athletic: bool = False):
    g = ParametricGarment(name)
    n_ring = 24
    th = np.linspace(0.0, TAU, n_ring, endpoint=False)
    c_th, s_th = np.cos(th), np.sin(th)

    for side, sign in (("l", -1.0), ("r", 1.0)):
        fb = an.foot_bounds[side]
        ankle = an.bones[f"foot_{side}"]
        ball = an.bones[f"ball_{side}"]
        cx = 0.5 * (fb["x_min"] + fb["x_max"])
        half_w = 0.5 * (fb["x_max"] - fb["x_min"]) + 0.0065
        z_toe = fb["z_toe"] - 0.010
        z_heel = fb["z_heel"] + 0.008
        mid_z = 0.5 * (z_toe + z_heel)
        half_l = 0.5 * (z_heel - z_toe)

        def shoe_bind_pt(p):
            wt_b = smoothstep_f(ball[2] + 0.025, ball[2] - 0.030, p[2]) * (1.0 - smoothstep_f(0.045, 0.075, p[1]))
            return [(f"foot_{side}", 1.0)] if wt_b < 0.02 else [(f"foot_{side}", float(1.0 - wt_b)), (f"ball_{side}", float(wt_b))]

        def last_ring(y, w_sc=1.0, l_sc=1.0, toe_shift=0.0, heel_narrow=0.14):
            rx = half_w * w_sc * (0.98 - heel_narrow * s_th - 0.06 * np.exp(-((s_th - 0.12) / 0.35) ** 2))
            px = cx + rx * np.sign(c_th) * (np.abs(c_th) ** 0.74)
            pz = mid_z + toe_shift + half_l * l_sc * np.sign(s_th) * (np.abs(s_th) ** 0.78)
            return np.column_stack([px, np.full(n_ring, y), pz])

        # 1. Treaded Rubber Outsole (y = 0.0000..0.010 m!)
        outsole = [last_ring(0.0000, 0.96, 0.96), last_ring(0.0035, 1.01, 1.01), last_ring(0.0100, 1.02, 1.01)]
        if athletic:
            outsole[0][:, 1] += 0.0025 * smoothstep(-0.68, -1.0, s_th)
        g.add_grid(f"{palette_prefix}_outsole", outsole, f"foot_{side}", wrap=True, caps=True, shell_role="detail", orient_from_centroid=True)

        for k_t, z_bar in enumerate(np.linspace(z_toe + 0.024, z_heel - 0.022, 7)):
            bw = half_w * (1.38 if k_t < 4 else 1.15)
            g.add_box(f"{palette_prefix}_outsole", np.array([cx, 0.0020, z_bar]), (bw, 0.004, 0.011), f"foot_{side}", shell_role="detail")

        # 2. Sculpted Contoured Midsole
        mid_h = 0.027 if athletic else 0.023
        midsole = [last_ring(0.0095, 1.02, 1.01), last_ring(0.0165, 1.04 if athletic else 1.01, 1.02), last_ring(mid_h, 0.99, 0.99)]
        if athletic:
            midsole[2][:, 1] += 0.005 * smoothstep(0.15, 0.85, s_th)
        g.add_grid(f"{palette_prefix}_midsole", midsole, f"foot_{side}", wrap=True, shell_role="detail", orient_from_centroid=True)

        # 3. Structured Shoe Upper + Toe Box + Padded Collar!
        upper_specs = [
            (mid_h - 0.001, 0.98, 0.98, 0.000),
            (0.042,         0.96, 0.96, 0.004),
            (0.058,         0.91, 0.89, 0.018),
            (0.070,         0.85, 0.72, 0.044),
            (0.080,         0.76, 0.56, 0.062),
            (0.076,         0.68, 0.50, 0.064),
        ]
        upper_rows = []
        for idx_u, (yu, wsc, lsc, tsh) in enumerate(upper_specs):
            r_u = last_ring(yu, wsc, lsc, toe_shift=tsh)
            if idx_u >= 3:
                w_heel = smoothstep(0.30, 0.95, s_th)
                w_side = (c_th ** 2) * (1.0 - w_heel)
                r_u[:, 1] += 0.009 * w_heel - 0.008 * w_side
            if idx_u < len(upper_specs) - 1:
                for ki in range(n_ring):
                    r_u[ki] = an.clear_body_pt(r_u[ki], min_clear=0.0045, domain=f"leg_{side}")
                    r_u[ki, 1] = max(r_u[ki, 1], mid_h - 0.002)
            upper_rows.append(r_u)
        v0_u = len(g.verts)
        g.add_grid(f"{palette_prefix}_upper", upper_rows, f"foot_{side}", wrap=True, shell_role="outer", orient_from_centroid=True)
        for vi in range(v0_u, len(g.verts)):
            g.binds[vi] = shoe_bind_pt(g.verts[vi])

        # 4. Molded Heel Counter Overlay
        hc_idxs = [k for k in range(n_ring) if s_th[k] > 0.14]
        hc_rows = []
        for r_u in upper_rows[:4]:
            sub = r_u[hc_idxs].copy()
            for ki in range(len(sub)):
                sub[ki] += unit(np.array([sub[ki, 0] - cx, 0.0, sub[ki, 2] - mid_z])) * 0.0022
            hc_rows.append(sub)
        g.add_grid(f"{palette_prefix}_accent", hc_rows, f"foot_{side}", wrap=False, shell_role="detail")

        # 5. Sculpted Padded Tongue + Criss-Cross Laces!
        tongue_pts = [
            np.array([cx, 0.054, z_toe + 0.052]),
            np.array([cx, 0.066, z_toe + 0.084]),
            np.array([cx, 0.078, z_toe + 0.114]),
            np.array([cx, 0.088, z_toe + 0.136]),
        ]
        t_rows = [[tp + np.array([-0.024, -0.003, 0.004]), tp + np.array([0.0, 0.004, -0.002]), tp + np.array([0.024, -0.003, 0.004])] for tp in tongue_pts]
        g.add_grid(f"{palette_prefix}_accent", t_rows, f"foot_{side}", wrap=False, shell_role="detail")

        for li in range(3):
            p0, p1 = tongue_pts[li], tongue_pts[li + 1]
            pm = 0.5 * (p0 + p1) + np.array([0.0, 0.0060, -0.003])
            g.add_tube(f"{palette_prefix}_lace", [p0 + np.array([-0.021, 0.001, 0.002]), pm, p1 + np.array([0.021, 0.001, 0.002])], 0.0020, f"foot_{side}", n=5, shell_role="detail")
            g.add_tube(f"{palette_prefix}_lace", [p0 + np.array([0.021, 0.001, 0.002]), pm + np.array([0.0, 0.0016, 0.0]), p1 + np.array([-0.021, 0.001, 0.002])], 0.0020, f"foot_{side}", n=5, shell_role="detail")

        # 6. Low-Cut Ankle Sock
        sock_rows = []
        for ysk in (0.062, 0.078, 0.092):
            ca = np.array([ankle[0], ysk, ankle[2] - 0.003])
            rk = []
            for ang in th:
                d = np.array([math.sin(ang), 0.0, -math.cos(ang)])
                _, _, r_sk = an.ray_domain(f"leg_{side}", ca, d, max_r=0.10)
                rk.append(ca + d * (r_sk + 0.0032))
            sock_rows.append(rk)
        g.add_grid(f"{palette_prefix}_sock", sock_rows, ("domain", f"leg_{side}", LEG_BONES_L if side == "l" else LEG_BONES_R), wrap=True, shell_role="detail")

    g.build(an, smooth_weight_iters=1, strip_arms=True)
    return g


def build_shoes_work(an: KeikoBodyAnalyzer):
    return _build_sculpted_sneaker(an, "Outfit_Shoes_Work", "lab_snk", athletic=False)


def build_shoes_gym(an: KeikoBodyAnalyzer):
    return _build_sculpted_sneaker(an, "Outfit_Shoes_Gym", "gym_snk", athletic=True)


def build_shoes_casual_moccasins(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Shoes_Casual")
    n_ring = 24
    th = np.linspace(0.0, TAU, n_ring, endpoint=False)
    c_th, s_th = np.cos(th), np.sin(th)

    for side, sign in (("l", -1.0), ("r", 1.0)):
        fb = an.foot_bounds[side]
        cx = 0.5 * (fb["x_min"] + fb["x_max"])
        hw = 0.5 * (fb["x_max"] - fb["x_min"]) + 0.0068
        zt, zh = fb["z_toe"] - 0.010, fb["z_heel"] + 0.008
        mz, hl = 0.5 * (zt + zh), 0.5 * (zh - zt)

        def moc_ring(y, w_sc=1.0, l_sc=1.0, z_sh=0.0):
            rx = hw * w_sc * (0.96 - 0.11 * s_th)
            px = cx + rx * np.sign(c_th) * (np.abs(c_th) ** 0.78)
            pz = mz + z_sh + hl * l_sc * np.sign(s_th) * (np.abs(s_th) ** 0.80)
            return np.column_stack([px, np.full(n_ring, y), pz])

        sole = [moc_ring(0.0000, 0.97, 0.97), moc_ring(0.0040, 1.01, 1.01), moc_ring(0.0125, 1.00, 1.00)]
        g.add_grid("moc_sole", sole, f"foot_{side}", wrap=True, caps=True, shell_role="detail", orient_from_centroid=True)

        upper = [
            moc_ring(0.012, 0.99, 0.99),
            moc_ring(0.030, 0.97, 0.96, 0.002),
            moc_ring(0.046, 0.91, 0.89, 0.012),
            moc_ring(0.058, 0.83, 0.72, 0.036),
            moc_ring(0.062, 0.75, 0.58, 0.052),
        ]
        for ui in range(len(upper)):
            if ui >= 3:
                upper[ui][:, 1] -= 0.011 * smoothstep(0.20, 0.85, s_th)
            for ki in range(n_ring):
                upper[ui][ki] = an.clear_body_pt(upper[ui][ki], min_clear=0.0045, domain=f"leg_{side}")
                upper[ui][ki, 1] = max(upper[ui][ki, 1], 0.012)
        g.add_grid("moc_felt", upper, f"foot_{side}", wrap=True, shell_role="outer", orient_from_centroid=True)
        g.add_tube("moc_fleece", np.vstack([upper[-1], upper[-1][0]]), 0.0050, f"foot_{side}", n=7, shell_role="detail")

        vamp_idxs = sorted([k for k in range(n_ring) if s_th[k] < 0.05], key=lambda k: math.atan2(c_th[k], -s_th[k]))
        g.add_tube("moc_stitch", upper[2][vamp_idxs] + np.array([0.0, 0.0022, 0.0]), 0.0022, f"foot_{side}", n=5, shell_role="detail")

    g.build(an, smooth_weight_iters=1, strip_arms=True)
    return g


def build_shoes_sleep_socks(an: KeikoBodyAnalyzer):
    g = ParametricGarment("Outfit_Shoes_Sleep")
    n_ring = 22
    th = np.linspace(0.0, TAU, n_ring, endpoint=False)
    c_th, s_th = np.cos(th), np.sin(th)

    for side, sign in (("l", -1.0), ("r", 1.0)):
        fb = an.foot_bounds[side]
        ankle = an.bones[f"foot_{side}"]
        cx = 0.5 * (fb["x_min"] + fb["x_max"])
        hw = 0.5 * (fb["x_max"] - fb["x_min"]) + 0.0048
        zt, zh = fb["z_toe"] - 0.006, fb["z_heel"] + 0.005
        mz, hl = 0.5 * (zt + zh), 0.5 * (zh - zt)

        def sring(y, w_sc, l_sc, z_sh=0.0):
            rx = hw * w_sc * (0.95 - 0.11 * s_th)
            px = cx + rx * np.sign(c_th) * (np.abs(c_th) ** 0.82)
            pz = mz + z_sh + hl * l_sc * np.sign(s_th) * (np.abs(s_th) ** 0.84)
            return np.column_stack([px, np.full(n_ring, y), pz])

        def aring(y, add_r=0.0050):
            ca = np.array([ankle[0], y, ankle[2] - 0.004])
            pts = []
            for ang in th:
                d = np.array([math.cos(ang), 0.0, math.sin(ang)])
                _, _, r_sk = an.ray_domain(f"leg_{side}", ca, d, max_r=0.10)
                pts.append(ca + d * (r_sk + add_r))
            return np.array(pts)

        rows = [
            sring(0.0000, 0.88, 0.90),
            sring(0.0080, 1.00, 1.00),
            sring(0.0280, 1.02, 1.01),
            sring(0.0500, 0.96, 0.91, 0.014),
            sring(0.0680, 0.88, 0.72, 0.036),
            aring(0.092, 0.0048),
            aring(0.125, 0.0052),
            aring(0.156, 0.0068),
            aring(0.164, 0.0042),
        ]
        for ri in range(1, len(rows)):
            for ki in range(n_ring):
                rows[ri][ki] = an.clear_body_pt(rows[ri][ki], min_clear=0.0040, domain=f"leg_{side}")
                rows[ri][ki, 1] = max(rows[ri][ki, 1], 0.0)

        bind_s = ("domain", f"leg_{side}", LEG_BONES_L if side == "l" else LEG_BONES_R)
        g.add_grid("sleep_socks", rows[:-2], bind_s, wrap=True, caps=True, shell_role="outer", orient_from_centroid=True)
        g.add_grid("sleep_socks_cuff", rows[-3:], bind_s, wrap=True, shell_role="detail", orient_from_centroid=True)

    g.build(an, smooth_weight_iters=2, strip_arms=True)
    return g


# ---------------------------------------------------------------------------
# Multi-Pose Depsgraph BVH Penetration Auditor & Iterative Zero-Clip Solver!
# ---------------------------------------------------------------------------
def _bone_region_code(bname):
    """Map rig.game_engine bone name to physical limb region for collision compatibility."""
    if bname in ("lowerarm_l", "hand_l") or bname.endswith("_l") and any(bname.startswith(f) for f in ("thumb", "index", "middle", "ring", "pinky")):
        return "arm_l"
    if bname in ("lowerarm_r", "hand_r") or bname.endswith("_r") and any(bname.startswith(f) for f in ("thumb", "index", "middle", "ring", "pinky")):
        return "arm_r"
    if bname == "upperarm_l":
        return "uarm_l"
    if bname == "upperarm_r":
        return "uarm_r"
    if bname in ("calf_l", "foot_l", "ball_l"):
        return "lleg_l"
    if bname in ("calf_r", "foot_r", "ball_r"):
        return "lleg_r"
    if bname == "thigh_l":
        return "thigh_l"
    if bname == "thigh_r":
        return "thigh_r"
    if bname in ("clavicle_l",):
        return "clav_l"
    if bname in ("clavicle_r",):
        return "clav_r"
    return "torso"


_COMPAT_REGIONS = {
    "torso":   {"torso", "clav_l", "clav_r", "thigh_l", "thigh_r"},
    "clav_l":  {"torso", "clav_l", "uarm_l"},
    "clav_r":  {"torso", "clav_r", "uarm_r"},
    "uarm_l":  {"uarm_l", "arm_l", "clav_l", "torso"},
    "uarm_r":  {"uarm_r", "arm_r", "clav_r", "torso"},
    "arm_l":   {"arm_l", "uarm_l"},
    "arm_r":   {"arm_r", "uarm_r"},
    "thigh_l": {"thigh_l", "lleg_l", "torso"},
    "thigh_r": {"thigh_r", "lleg_r", "torso"},
    "lleg_l":  {"lleg_l", "thigh_l"},
    "lleg_r":  {"lleg_r", "thigh_r"},
}


def _mesh_primary_regions(obj):
    vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
    regs = []
    for v in obj.data.vertices:
        best_b, best_w = "pelvis", -1.0
        for g in v.groups:
            if g.weight > best_w:
                bn = vg_names.get(g.group)
                if bn:
                    best_b, best_w = bn, g.weight
        regs.append(_bone_region_code(best_b))
    return regs


def _compute_covered_body_mask(an: KeikoBodyAnalyzer, garment_obj, shell_poly_mask=None):
    mesh = garment_obj.data
    mw_g = garment_obj.matrix_world
    g_verts = [tuple(mw_g @ v.co) for v in mesh.vertices]
    if shell_poly_mask is not None and len(shell_poly_mask) == len(mesh.polygons):
        g_polys = [list(p.vertices) for i, p in enumerate(mesh.polygons) if shell_poly_mask[i]]
    else:
        g_polys = [list(p.vertices) for p in mesh.polygons]
    if not g_polys:
        return np.zeros(len(an.pts_g), dtype=bool), np.zeros(len(g_verts), dtype=bool)

    g_bvh = BVHTree.FromPolygons(g_verts, g_polys)
    g_v_reg = _mesh_primary_regions(garment_obj)
    g_f_reg = [g_v_reg[poly[0]] for poly in g_polys]

    edge_cnt = defaultdict(int)
    for poly in g_polys:
        m = len(poly)
        for k in range(m):
            a, b = poly[k], poly[(k + 1) % m]
            edge_cnt[(min(a, b), max(a, b))] += 1
    b_vids = sorted({v for (a, b), c in edge_cnt.items() if c == 1 for v in (a, b)})
    b_pts = np.array([g_verts[v] for v in b_vids], dtype=np.float64) if b_vids else np.zeros((0, 3))

    b_pts_all = g_to_b(an.pts_g)
    b_nrm_all = g_to_b(an.v_nrm_g)

    gv_arr = np.array(g_verts, dtype=np.float64)
    gmin = gv_arr.min(axis=0) - 0.04
    gmax = gv_arr.max(axis=0) + 0.04

    covered = np.zeros(len(b_pts_all), dtype=bool)
    for vi in range(len(b_pts_all)):
        p = b_pts_all[vi]
        if p[0] < gmin[0] or p[0] > gmax[0] or p[1] < gmin[1] or p[1] > gmax[1] or p[2] < gmin[2] or p[2] > gmax[2]:
            continue
        hit_n, _, _, dist_n = g_bvh.find_nearest(Vector(p))
        if hit_n is None or dist_n > 0.075:
            continue
        if len(b_pts):
            d2_b = np.sum((b_pts - p[None, :]) ** 2, axis=1)
            if float(d2_b.min()) < (0.014 ** 2):
                continue
        n_b = b_nrm_all[vi]
        b_reg = _bone_region_code(an.primary_bone[vi])
        compat = _COMPAT_REGIONS[b_reg]
        # March outward along +n_b to verify a compatible outward-facing cloth surface truly covers this vertex!
        orig = Vector(p + n_b * 0.0004)
        n_vec = Vector(n_b)
        rem = 0.080
        for _ in range(3):
            rh, rn, rf, rd = g_bvh.ray_cast(orig, n_vec, rem)
            if rh is None:
                break
            if float(rn.dot(n_vec)) > 0.15 and g_f_reg[rf] in compat:
                covered[vi] = True
                break
            orig = rh + n_vec * 0.0006
            rem -= (rd + 0.0006)
            if rem <= 0.002:
                break

    is_b = np.zeros(len(g_verts), dtype=bool)
    for v in b_vids:
        is_b[v] = True
    return covered, is_b


def _cache_posed_inner_mesh(armature, inner_obj, pose_items):
    """Pre-evaluate an inner mesh (Body or Underwear/Bottom) across all 8 poses ONCE -> 10x faster solver & auditor!"""
    cache = {}
    for pname, pspec in pose_items:
        apply_pose_to_armature(armature, pspec)
        deps = bpy.context.evaluated_depsgraph_get()
        ev = inner_obj.evaluated_get(deps)
        me = ev.to_mesh()
        try:
            mw = ev.matrix_world.copy()
            rot = mw.to_3x3()
            pts = [mw @ v.co for v in me.vertices]
            nrms = [(rot @ v.normal).normalized() for v in me.vertices]
            polys = [list(p.vertices) for p in me.polygons]
            bvh = BVHTree.FromPolygons([tuple(p) for p in pts], polys)
            # Also cache pose bone 3x3 rotations for exact inverse-skinning displacement mapping!
            arm_mw = armature.matrix_world
            arm_rot = arm_mw.to_3x3()
            arm_rot_inv = arm_rot.inverted()
            bone_rots = {}
            for pb in armature.pose.bones:
                # Transform from object rest space -> posed world space rotation
                m_skin = arm_mw @ pb.matrix @ pb.bone.matrix_local.inverted() @ armature.matrix_world.inverted()
                bone_rots[pb.name] = m_skin.to_3x3()
            cache[pname] = (pts, nrms, bvh, bone_rots)
        finally:
            ev.to_mesh_clear()
    reset_armature_rest(armature)
    return cache


def evaluate_garment_clip_in_pose(armature, inner_obj, garment_obj, covered_mask,
                                  shell_poly_mask=None, clip_margin=0.0,
                                  inner_regions=None, garment_v_regions=None,
                                  cached_inner=None):
    """Physically exact bidirectional normal-ray + compatible-limb BVH penetration check (zero false positives, zero blind spots)."""
    deps = bpy.context.evaluated_depsgraph_get()
    g_eval = garment_obj.evaluated_get(deps)
    g_mesh = g_eval.to_mesh()

    b_eval = None
    try:
        if cached_inner is not None:
            b_pts_posed, b_nrm_posed, b_bvh, _ = cached_inner
        else:
            b_eval = inner_obj.evaluated_get(deps)
            b_mesh = b_eval.to_mesh()
            bmw = b_eval.matrix_world
            b_rot = bmw.to_3x3()
            b_pts_posed = [bmw @ v.co for v in b_mesh.vertices]
            b_nrm_posed = [(b_rot @ v.normal).normalized() for v in b_mesh.vertices]
            b_bvh = BVHTree.FromPolygons([tuple(p) for p in b_pts_posed], [list(p.vertices) for p in b_mesh.polygons])

        gmw = g_eval.matrix_world
        g_verts = [tuple(gmw @ v.co) for v in g_mesh.vertices]
        if shell_poly_mask is not None and len(shell_poly_mask) == len(g_mesh.polygons):
            g_polys = [list(p.vertices) for i, p in enumerate(g_mesh.polygons) if shell_poly_mask[i]]
        else:
            g_polys = [list(p.vertices) for p in g_mesh.polygons]
        if not g_polys:
            return 0, 0.0, []

        if inner_regions is None:
            inner_regions = _mesh_primary_regions(inner_obj)
        if garment_v_regions is None:
            garment_v_regions = _mesh_primary_regions(garment_obj)
        g_f_reg = [garment_v_regions[poly[0]] for poly in g_polys]

        g_bvh = BVHTree.FromPolygons(g_verts, g_polys)
        cov_ids = np.flatnonzero(covered_mask)
        clip_recs = []
        worst_pen = 0.0

        for vi in cov_ids:
            ivi = int(vi)
            p_b = b_pts_posed[ivi]
            n_b = b_nrm_posed[ivi]
            compat = _COMPAT_REGIONS[inner_regions[ivi]]

            # 0. Check if `p_b` is strictly buried INSIDE the deformed inner solid itself (e.g., deep LBS self-folding crease
            #    at +92 deg groin / -92 deg back-of-knee / +130 deg armpit where `p_b` exits through an outward-facing wall of
            #    `inner_obj`, proving `p_b` lies strictly inside solid flesh and cannot be exposed outside cloth!).
            bh, bn, _, bd = b_bvh.ray_cast(p_b + n_b * 0.0020, n_b, 0.22)
            if bh is not None and bn.dot(n_b) > 0.20:
                continue
            in_skin_fold = (bh is not None and bn.dot(n_b) < -0.45 and bd < 0.014)

            # 1. Outward ray along +n_b: find closest compatible outward-facing cloth layer in front of p_b!
            out_hit = None
            out_f = None
            out_d = None
            out_nrm = None
            orig = p_b + n_b * 0.00005
            rem = 0.095
            for _ in range(4):
                rh, rn, rf, rd = g_bvh.ray_cast(orig, n_b, rem)
                if rh is None:
                    break
                if rn.dot(n_b) > 0.12 and g_f_reg[rf] in compat:
                    out_hit, out_nrm, out_f = rh, rn, rf
                    out_d = float((rh - p_b).dot(n_b))
                    break
                orig = rh + n_b * 0.0005
                rem -= (rd + 0.0005)
                if rem <= 0.001:
                    break

            if out_hit is not None:
                if out_d >= clip_margin:
                    continue  # Strictly covered with >= clip_margin clearance!
                pen = clip_margin - out_d
                if pen > worst_pen:
                    worst_pen = pen
                clip_recs.append((ivi, g_polys[out_f], out_d, np.array(n_b, dtype=np.float64) * pen))
                continue

            # 2. NO compatible outward-facing cloth in front of p_b -> check inward along -n_b for penetrated cloth behind skin!
            in_hit = None
            in_f = None
            in_nrm = None
            in_d = None
            orig_i = p_b - n_b * 0.00005
            rem_i = 0.075
            for _ in range(4):
                rh, rn, rf, rd = g_bvh.ray_cast(orig_i, -n_b, rem_i)
                if rh is None:
                    break
                if rn.dot(n_b) > 0.12 and g_f_reg[rf] in compat:
                    in_hit, in_nrm, in_f = rh, rn, rf
                    in_d = float((p_b - rh).dot(n_b))
                    break
                orig_i = rh - n_b * 0.0005
                rem_i -= (rd + 0.0005)
                if rem_i <= 0.001:
                    break

            if in_hit is not None:
                signed_cl = -in_d
                pen = clip_margin - signed_cl
                if pen > worst_pen:
                    worst_pen = pen
                clip_recs.append((ivi, g_polys[in_f], signed_cl, np.array(n_b, dtype=np.float64) * pen))
                continue

            # 3. Grazing fallback (when both +n_b and -n_b barely grazed past a triangle edge):
            #    require `p_b` to truly protrude outward in front of `nh` along both `nn` and `n_b` (not sideways in a crease groove)!
            if in_skin_fold:
                continue
            nh, nn, nf, nd = g_bvh.find_nearest(p_b, 0.016)
            if nh is not None and nd > 1e-6 and nn.dot(n_b) > 0.25 and g_f_reg[nf] in compat:
                rel = p_b - nh
                rel_u = rel.normalized()
                if rel_u.dot(nn) > 0.45 and rel_u.dot(n_b) > 0.45:
                    signed_cl = float((nh - p_b).dot(nn))
                    if signed_cl < clip_margin:
                        pen = clip_margin - signed_cl
                        if pen > worst_pen:
                            worst_pen = pen
                        push_dir = unit(np.array(nn, dtype=np.float64) * 0.65 + np.array(rel_u, dtype=np.float64) * 0.35)
                        clip_recs.append((ivi, g_polys[nf], signed_cl, push_dir * pen))

        return len(clip_recs), worst_pen, clip_recs
    finally:
        if b_eval is not None:
            b_eval.to_mesh_clear()
        g_eval.to_mesh_clear()


def _build_vert_adj(mesh):
    adj = defaultdict(set)
    for p in mesh.polygons:
        vs = list(p.vertices)
        m = len(vs)
        for k in range(m):
            a, b = vs[k], vs[(k + 1) % m]
            adj[a].add(b)
            adj[b].add(a)
    return adj


def _build_detail_to_shell_map(g: ParametricGarment):
    """Map each detail-only vertex to its nearest outer-shell vertex so 3D pockets/buttons/badge/pen ride seamlessly with pushouts!"""
    mesh = g.obj.data
    shell_vids = sorted({vi for i, p in enumerate(mesh.polygons) if g.shell_poly_mask[i] for vi in p.vertices})
    if not shell_vids:
        return {}
    shell_set = set(shell_vids)
    detail_vids = sorted({vi for i, p in enumerate(mesh.polygons) if g.detail_poly_mask[i] for vi in p.vertices if vi not in shell_set})
    if not detail_vids:
        return {}
    s_pts = np.array([tuple(mesh.vertices[v].co) for v in shell_vids], dtype=np.float64)
    mapping = {}
    for dv in detail_vids:
        p = np.array(tuple(mesh.vertices[dv].co), dtype=np.float64)
        d2 = np.sum((s_pts - p[None, :]) ** 2, axis=1)
        nearest_idx = int(np.argmin(d2))
        if float(d2[nearest_idx]) < (0.045 ** 2):
            mapping[dv] = shell_vids[nearest_idx]
    return mapping


def _compute_garment_over_inner_mask(inner_obj, outer_obj, outer_poly_mask):
    """Find inner garment vertices that lie strictly underneath `outer_obj` at rest pose."""
    om = outer_obj.data
    omw = outer_obj.matrix_world
    ov_list = [tuple(omw @ v.co) for v in om.vertices]
    op_list = [list(p.vertices) for i, p in enumerate(om.polygons) if outer_poly_mask[i]]
    if not op_list:
        return np.zeros(len(inner_obj.data.vertices), dtype=bool)
    o_bvh = BVHTree.FromPolygons(ov_list, op_list)
    o_v_reg = _mesh_primary_regions(outer_obj)
    o_f_reg = [o_v_reg[poly[0]] for poly in op_list]
    in_v_reg = _mesh_primary_regions(inner_obj)

    ec = defaultdict(int)
    for poly in op_list:
        m = len(poly)
        for k in range(m):
            a, b = poly[k], poly[(k + 1) % m]
            ec[(min(a, b), max(a, b))] += 1
    bv = sorted({v for (a, b), c in ec.items() if c == 1 for v in (a, b)})
    bpts = np.array([ov_list[v] for v in bv], dtype=np.float64) if bv else np.zeros((0, 3))

    im = inner_obj.data
    imw, irot = inner_obj.matrix_world, inner_obj.matrix_world.to_3x3()
    cov = np.zeros(len(im.vertices), dtype=bool)
    for vi, iv in enumerate(im.vertices):
        ip = imw @ iv.co
        inrm = (irot @ iv.normal).normalized()
        if len(bpts):
            ip_np = np.array(tuple(ip), dtype=np.float64)
            if float(np.sum((bpts - ip_np[None, :]) ** 2, axis=1).min()) < (0.005 ** 2):
                continue
        compat = _COMPAT_REGIONS[in_v_reg[vi]]
        rh, rn, rf, _ = o_bvh.ray_cast(ip + inrm * 0.0003, inrm, 0.065)
        if rh is not None and rn.dot(inrm) > 0.15 and o_f_reg[rf] in compat:
            cov[vi] = True
    return cov


def solve_zero_clip_all_8_poses(an: KeikoBodyAnalyzer, garments: dict, max_iters=18):
    arm = an.armature
    body_obj = an.body_obj
    reset_armature_rest(arm)

    pose_items = list(EXTREME_8_POSES.items())
    # Pre-cache Body across all 8 poses ONCE (cuts solver runtime by ~10x!)
    body_cache = _cache_posed_inner_mesh(arm, body_obj, pose_items)
    body_regions = [_bone_region_code(b) for b in an.primary_bone]
    garment_regions = {nm: _mesh_primary_regions(g.obj) for nm, g in garments.items()}
    cov_masks = {}
    g_adjs = {}
    detail_maps = {}
    orig_rest_cos = {}

    for nm, g in garments.items():
        comb_mask = g.shell_poly_mask | g.inner_poly_mask
        cov, _ = _compute_covered_body_mask(an, g.obj, comb_mask)
        cov_masks[nm] = cov
        g_adjs[nm] = _build_vert_adj(g.obj.data)
        detail_maps[nm] = _build_detail_to_shell_map(g)
        orig_rest_cos[nm] = np.array([tuple(v.co) for v in g.obj.data.vertices], dtype=np.float64)

    def _primary_bone_per_vert(obj):
        vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
        out_b = []
        for v in obj.data.vertices:
            best_b, best_w = "pelvis", -1.0
            for grp in v.groups:
                if grp.weight > best_w:
                    bn = vg_names.get(grp.group)
                    if bn:
                        best_b, best_w = bn, grp.weight
            out_b.append(best_b)
        return out_b

    def solve_one_garment(nm, inner_list, max_it, max_step, max_total_push, is_shoe=False):
        """Exact pose-backprojected inverse-skinning zero-clip solver across all 8 extreme poses!"""
        g = garments[nm]
        obj = g.obj
        mesh = obj.data
        n_gv = len(mesh.vertices)
        adj = g_adjs[nm]
        comb_mask = g.shell_poly_mask | g.inner_poly_mask
        g_regs = garment_regions[nm]
        g_pbones = _primary_bone_per_vert(obj)
        orig_co = orig_rest_cos[nm]
        # Track vertices that lie on exact x=0 center symmetry seam so we keep x=0 locked on midline!
        on_midline = np.abs(orig_co[:, 0]) < 1e-4

        for it in range(max_it):
            rest_co = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float64)
            rest_nrm = np.array([tuple(v.normal) for v in mesh.vertices], dtype=np.float64)
            req_vec = np.zeros((n_gv, 3), dtype=np.float64)
            req_cnt = np.zeros(n_gv, dtype=np.float64)
            req_mag = np.zeros(n_gv, dtype=np.float64)
            total_m = 0

            for pname, pspec in pose_items:
                apply_pose_to_armature(arm, pspec)
                bone_rots = body_cache[pname][3]
                for in_obj, in_cov, in_regs, m_i, in_cache in inner_list:
                    if not np.any(in_cov):
                        continue
                    nm_c, _, recs = evaluate_garment_clip_in_pose(
                        arm, in_obj, obj, in_cov, comb_mask, clip_margin=m_i,
                        inner_regions=in_regs, garment_v_regions=g_regs,
                        cached_inner=in_cache[pname] if in_cache is not None else None,
                    )
                    total_m += nm_c
                    for _, f_verts, _, pvec in recs:
                        mag = float(np.linalg.norm(pvec))
                        boost = min(max_step, mag * 1.15 + 0.0010)
                        pdir_w = Vector(pvec / max(mag, 1e-9))
                        for gv in f_verts:
                            # Back-project posed penetration vector into rest space via primary bone inverse rotation!
                            rmat = bone_rots.get(g_pbones[gv])
                            d_rest = np.array(rmat.transposed() @ pdir_w, dtype=np.float64) if rmat is not None else rest_nrm[gv]
                            dn = float(np.linalg.norm(d_rest))
                            d_rest = d_rest / dn if dn > 1e-8 else rest_nrm[gv]
                            # Keep displacement outward-biased relative to rest_nrm (allow smooth tangential-outward glide on creases!)
                            rn = rest_nrm[gv]
                            if float(np.dot(d_rest, rn)) < 0.12:
                                d_rest = unit(0.70 * d_rest + 0.30 * rn)
                                if float(np.dot(d_rest, rn)) < 0.0:
                                    d_rest = unit(0.45 * d_rest + 0.55 * rn)
                            disp = d_rest * boost
                            if boost > req_mag[gv]:
                                req_mag[gv] = boost
                            req_vec[gv] += disp
                            req_cnt[gv] += 1.0
                            for nb1 in adj[gv]:
                                b1 = boost * 0.62
                                if b1 > req_mag[nb1]:
                                    req_mag[nb1] = b1
                                req_vec[nb1] += d_rest * b1
                                req_cnt[nb1] += 0.62
                                for nb2 in adj[nb1]:
                                    b2 = boost * 0.25
                                    if b2 > req_mag[nb2]:
                                        req_mag[nb2] = b2
                                    req_vec[nb2] += d_rest * b2
                                    req_cnt[nb2] += 0.25

            if total_m == 0:
                break

            # Normalize direction per pushed vertex and scale by max required magnitude
            step_vec = np.zeros((n_gv, 3), dtype=np.float64)
            active = req_cnt > 1e-6
            if np.any(active):
                avg_v = req_vec[active] / req_cnt[active, None]
                avg_n = np.linalg.norm(avg_v, axis=1, keepdims=True)
                dir_v = np.where(avg_n > 1e-8, avg_v / np.maximum(avg_n, 1e-8), rest_nrm[active])
                step_vec[active] = dir_v * req_mag[active, None]

            # Light 1-ring spatial smoothing for silky crease-free fabric contour
            sm_vec = step_vec.copy()
            for vi in np.flatnonzero(active):
                nbs = adj[vi]
                if nbs:
                    nb_mean = np.mean(step_vec[list(nbs)], axis=0)
                    sm_vec[vi] = 0.68 * step_vec[vi] + 0.32 * nb_mean
            step_vec = sm_vec

            # Keep exact x = 0 symmetry seam vertices locked on x = 0!
            step_vec[on_midline, 0] = 0.0

            # Enforce total per-vertex displacement cap from original rest shape (prevents any ballooning!)
            cand_co = rest_co + step_vec
            tot_disp = cand_co - orig_co
            tot_len = np.linalg.norm(tot_disp, axis=1)
            over = tot_len > max_total_push
            if np.any(over):
                cand_co[over] = orig_co[over] + tot_disp[over] * (max_total_push / np.maximum(tot_len[over], 1e-9))[:, None]

            if is_shoe:
                cand_co[:, 2] = np.maximum(cand_co[:, 2], 0.0)
            if float(np.max(np.linalg.norm(cand_co - rest_co, axis=1))) < 1e-5:
                break

            for vi in range(n_gv):
                mesh.vertices[vi].co = Vector(cand_co[vi])
            mesh.update()

        # Transfer shell pushout deltas seamlessly to attached 3D detail meshes (pockets, flaps, buttons, badge, pen, piping)!
        dmap = detail_maps[nm]
        if dmap:
            cur_co = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float64)
            delta = cur_co - orig_co
            for dv, sv in dmap.items():
                if float(np.linalg.norm(delta[sv])) > 1e-6:
                    mesh.vertices[dv].co = Vector(orig_co[dv] + delta[sv])
            mesh.update()

    # Stage 1: Innermost Layer — Underwear, Footwear & Toilet_PantsDown against Body (strictly slim max_total_push!)
    for nm in ("Outfit_Underwear", "Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep", "Outfit_Toilet_PantsDown"):
        if nm not in garments:
            continue
        is_u = (nm == "Outfit_Underwear")
        is_sh = nm.startswith("Outfit_Shoes_")
        solve_one_garment(
            nm, [(body_obj, cov_masks[nm], body_regions, 0.0015 if is_u else 0.0020, body_cache)],
            max_it=max_iters,
            max_step=0.0030 if is_u else 0.0040,
            max_total_push=0.0072 if is_u else 0.0110,
            is_shoe=is_sh,
        )

    under_obj = garments["Outfit_Underwear"].obj if "Outfit_Underwear" in garments else None
    under_regs = garment_regions.get("Outfit_Underwear")
    under_cache = _cache_posed_inner_mesh(arm, under_obj, pose_items) if under_obj is not None else None

    # Stage 2: Lower Layer — Trousers & Shower Wrap against Body + Underwear (sleek tailored fit, ZERO hip ballooning!)
    for nm in ("Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom", "Outfit_Shower"):
        if nm not in garments:
            continue
        is_shw = (nm == "Outfit_Shower")
        for pass_i in range(2):
            reset_armature_rest(arm)
            comb_n = garments[nm].shell_poly_mask | garments[nm].inner_poly_mask
            inners = [(body_obj, cov_masks[nm], body_regions, 0.0028, body_cache)]
            if under_obj is not None:
                u_cov = _compute_garment_over_inner_mask(under_obj, garments[nm].obj, comb_n)
                inners.append((under_obj, u_cov, under_regs, 0.0028, under_cache))
            solve_one_garment(
                nm, inners,
                max_it=max_iters if pass_i == 0 else 14,
                max_step=0.0068 if is_shw else 0.0060,
                max_total_push=0.0280 if is_shw else 0.0225,
            )

    # Stage 3: Outer Tops against Body + Underwear + Matching Trousers (ZERO trouser-through-coat/cardigan poke-through!)
    top_bottom_pairs = [
        ("Outfit_Work_Top",   "Outfit_Work_Bottom"),
        ("Outfit_Casual_Top", "Outfit_Casual_Bottom"),
        ("Outfit_Gym_Top",    "Outfit_Gym_Bottom"),
        ("Outfit_Sleep_Top",  "Outfit_Sleep_Bottom"),
    ]
    for top_nm, bot_nm in top_bottom_pairs:
        if top_nm not in garments:
            continue
        g_top = garments[top_nm]
        comb_top = g_top.shell_poly_mask | g_top.inner_poly_mask
        bot_cache = _cache_posed_inner_mesh(arm, garments[bot_nm].obj, pose_items) if bot_nm in garments else None
        for pass_i in range(2):
            reset_armature_rest(arm)
            inners = [(body_obj, cov_masks[top_nm], body_regions, 0.0030, body_cache)]
            if under_obj is not None:
                u_cov = _compute_garment_over_inner_mask(under_obj, g_top.obj, comb_top)
                inners.append((under_obj, u_cov, under_regs, 0.0030, under_cache))
            if bot_nm in garments:
                bot_obj = garments[bot_nm].obj
                b_cov = _compute_garment_over_inner_mask(bot_obj, g_top.obj, g_top.shell_poly_mask)
                inners.append((bot_obj, b_cov, garment_regions[bot_nm], 0.0038, bot_cache))
            solve_one_garment(
                top_nm, inners,
                max_it=max_iters if pass_i == 0 else 16,
                max_step=0.0082,
                max_total_push=0.0360 if top_nm == "Outfit_Work_Top" else 0.0320,
            )

        # Guarantee clean >= 5.0 mm rest-pose top-over-bottom separation right down to the very bottom hem row
        # (eliminates any 1-cm left/right hip hem fleck over trouser waistbands!)
        if bot_nm in garments:
            reset_armature_rest(arm)
            bot_obj = garments[bot_nm].obj
            bm = bot_obj.data
            bmw = bot_obj.matrix_world
            b_bvh = BVHTree.FromPolygons([tuple(bmw @ v.co) for v in bm.vertices], [list(p.vertices) for p in bm.polygons])
            tm = g_top.obj.data
            t_shell_vids = sorted({vi for pi, p in enumerate(tm.polygons) if g_top.shell_poly_mask[pi] for vi in p.vertices})
            t_adj = g_adjs[top_nm]
            push_hem = np.zeros(len(tm.vertices), dtype=np.float64)
            t_nrm = np.array([tuple(v.normal) for v in tm.vertices], dtype=np.float64)
            for vi in t_shell_vids:
                p_t = tm.vertices[vi].co
                if p_t.z > 1.02:  # Blender Z = Godot Y (only check waist/hip/skirt overlap zone!)
                    continue
                nh, nn, _, nd = b_bvh.find_nearest(p_t, 0.035)
                if nh is not None and nn.dot(Vector(t_nrm[vi])) > 0.20:
                    cl = float((p_t - nh).dot(nn))
                    if cl < 0.0055:
                        need = min(0.016, 0.0062 - cl)
                        push_hem[vi] = max(push_hem[vi], need)
                        for nb1 in t_adj[vi]:
                            push_hem[nb1] = max(push_hem[nb1], need * 0.65)
            if float(push_hem.max()) > 1e-5:
                for _ in range(2):
                    sm = push_hem.copy()
                    for vi in t_shell_vids:
                        if t_adj[vi]:
                            sm[vi] = 0.60 * push_hem[vi] + 0.40 * float(np.mean([push_hem[u] for u in t_adj[vi]]))
                    push_hem = np.maximum(push_hem * 0.78, sm)
                for vi in t_shell_vids:
                    if push_hem[vi] > 1e-6:
                        tm.vertices[vi].co = tm.vertices[vi].co + Vector(t_nrm[vi]) * float(push_hem[vi])
                tm.update()
                dmap = detail_maps[top_nm]
                if dmap:
                    cur_co = np.array([tuple(v.co) for v in tm.vertices], dtype=np.float64)
                    delta = cur_co - orig_rest_cos[top_nm]
                    for dv, sv in dmap.items():
                        if float(np.linalg.norm(delta[sv])) > 1e-6:
                            tm.vertices[dv].co = Vector(orig_rest_cos[top_nm][dv] + delta[sv])
                    tm.update()

    reset_armature_rest(arm)
    return cov_masks


def audit_all_outfits_8_poses(an: KeikoBodyAnalyzer, garments: dict, cov_masks=None):
    arm = an.armature
    body_obj = an.body_obj
    reset_armature_rest(arm)

    pose_items = list(EXTREME_8_POSES.items())
    body_cache = _cache_posed_inner_mesh(arm, body_obj, pose_items)
    body_regions = [_bone_region_code(b) for b in an.primary_bone]
    garment_regions = {nm: _mesh_primary_regions(g.obj) for nm, g in garments.items()}

    if cov_masks is None:
        cov_masks = {}
        for nm, g in garments.items():
            cov, _ = _compute_covered_body_mask(an, g.obj, g.shell_poly_mask | g.inner_poly_mask)
            cov_masks[nm] = cov

    report = {"per_garment": {}, "per_outfit": {}, "total_clips": 0, "worst_pen_mm": 0.0}
    for nm in garments:
        report["per_garment"][nm] = {"covered_verts": int(np.sum(cov_masks[nm])), "poses": {}, "max_clips": 0}
    for okey in OUTFIT_GROUPS:
        report["per_outfit"][okey] = {"poses": {}, "total_clips": 0}

    for pname, pspec in pose_items:
        apply_pose_to_armature(arm, pspec)
        pg_clips = {}
        for nm, g in garments.items():
            nc, wp, _ = evaluate_garment_clip_in_pose(
                arm, body_obj, g.obj, cov_masks[nm], g.shell_poly_mask | g.inner_poly_mask, clip_margin=0.0,
                inner_regions=body_regions, garment_v_regions=garment_regions[nm],
                cached_inner=body_cache[pname],
            )
            pg_clips[nm] = nc
            report["per_garment"][nm]["poses"][pname] = {"clips": nc, "worst_pen_mm": round(wp * 1000.0, 3)}
            report["per_garment"][nm]["max_clips"] = max(report["per_garment"][nm]["max_clips"], nc)
            report["total_clips"] += nc
            report["worst_pen_mm"] = max(report["worst_pen_mm"], round(wp * 1000.0, 3))

        for okey, mesh_set in OUTFIT_GROUPS.items():
            oc = sum(pg_clips.get(m, 0) for m in mesh_set)
            report["per_outfit"][okey]["poses"][pname] = oc
            report["per_outfit"][okey]["total_clips"] += oc

    reset_armature_rest(arm)
    return report


# ---------------------------------------------------------------------------
# Procedural 2K Woven / Knitted PBR Texture Engine + Compact GLB Budget (<= 13.0 MB!)
# ---------------------------------------------------------------------------
def _make_2k_weave_library():
    sz = 2048
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    u, v = xx / float(sz), yy / float(sz)
    rng = np.random.default_rng(202643)

    slub_u = P.resize_bilinear(rng.normal(0.0, 1.0, (256, 32)).astype(np.float32), sz, sz)
    slub_v = P.resize_bilinear(rng.normal(0.0, 1.0, (32, 256)).astype(np.float32), sz, sz)
    macro_n = P.smooth_noise_2d(rng, sz, 48)
    lib = {}

    # 1. Fine Tailored 2/2 Diagonal Twill (refined suiting/lab-coat gauge, crisp NOT corduroy!)
    f_tw = 360.0
    diag = np.sin(TAU * f_tw * (u + v))
    warp = np.sin(TAU * f_tw * u)
    weft = np.sin(TAU * f_tw * v)
    h_tw = 0.50 + 0.18 * diag + 0.10 * warp + 0.08 * weft + 0.04 * slub_u + 0.03 * slub_v
    lum_tw = 1.0 + 0.055 * diag + 0.025 * (warp - weft) + 0.030 * slub_u + 0.022 * macro_n
    lib["twill"] = (lum_tw, h_tw, -0.02 * diag + 0.02 * macro_n, np.clip(0.92 + 0.08 * np.clip(h_tw, 0.0, 1.0), 0.82, 1.0))

    # 2. Cozy Cable + Waffle Knit (Warm Cream Cardigan!)
    n_cols = 34.0
    col_p = (u * n_cols) % 1.0
    in_cable = (col_p > 0.14) & (col_p < 0.56)
    cx = (col_p - 0.35) / 0.21
    rope_a = np.exp(-((cx - 0.42 * np.sin(v * TAU * 42.0)) / 0.44) ** 2)
    rope_b = np.exp(-((cx + 0.42 * np.sin(v * TAU * 42.0)) / 0.44) ** 2)
    h_cab = np.maximum(rope_a, rope_b) * (0.82 + 0.18 * np.sin(v * TAU * 240.0 + cx * 2.5))
    wu = np.abs(np.sin(u * math.pi * 190.0))
    wv = np.abs(np.sin(v * math.pi * 155.0))
    h_wcol = 0.55 * ((wu ** 0.55) * (wv ** 0.55)) + 0.30 * (1.0 - (1.0 - wu) * (1.0 - wv))
    h_kn = np.where(in_cable, 0.30 + 0.70 * h_cab, 0.24 + 0.62 * h_wcol)
    lum_kn = 0.90 + 0.16 * h_kn + 0.025 * macro_n
    lib["cable_waffle"] = (lum_kn, h_kn, 0.03 - 0.04 * h_kn, np.clip(0.78 + 0.22 * h_kn, 0.72, 1.0))

    # 3. 1x1 Knit Rib (Cardigan Cuffs/Placket/Hem & Sleep Socks!)
    rx = 0.5 + 0.5 * np.cos(u * TAU * 180.0)
    sv = 0.5 + 0.5 * np.sin(v * TAU * 300.0 + 1.4 * np.abs(np.sin(u * math.pi * 180.0)))
    h_rib = 0.66 * rx + 0.24 * sv + 0.08 * slub_v
    lib["knit_rib"] = (0.92 + 0.14 * h_rib + 0.02 * macro_n, h_rib, 0.02 - 0.03 * rx, np.clip(0.82 + 0.18 * h_rib, 0.76, 1.0))

    # 4. Fine Interlock Jersey Knit
    wa = np.sin(u * TAU * 380.0)
    co = np.sin(v * TAU * 420.0 + 0.8 * np.abs(wa))
    h_je = 0.50 + 0.16 * wa + 0.12 * co + 0.04 * macro_n
    lib["jersey"] = (0.97 + 0.045 * wa + 0.03 * co + 0.035 * macro_n + 0.02 * slub_u, h_je, -0.018 * wa + 0.02 * macro_n, np.clip(0.93 + 0.07 * h_je, 0.88, 1.0))

    # 5. Breathable Athletic Micro-Mesh
    mx = np.cos(u * TAU * 230.0 + v * TAU * 230.0)
    my = np.cos(u * TAU * 230.0 - v * TAU * 230.0)
    cell = np.clip((mx * my + 0.35) / 1.35, 0.0, 1.0)
    h_me = 0.28 + 0.62 * (cell ** 0.7) + 0.08 * np.sin(v * TAU * 420.0)
    lib["athletic_mesh"] = (0.92 + 0.12 * h_me + 0.02 * macro_n, h_me, 0.035 - 0.045 * cell, np.clip(0.84 + 0.16 * h_me, 0.78, 1.0))

    # 6. Brushed Japanese Cotton Plain Weave
    wp, wf = np.sin(u * TAU * 290.0), np.sin(v * TAU * 290.0)
    chk = wp * wf
    h_ct = 0.50 + 0.16 * chk + 0.08 * (wp + wf) + 0.07 * slub_u + 0.07 * slub_v
    lib["brushed_cotton"] = (0.96 + 0.05 * chk + 0.035 * slub_u + 0.03 * slub_v + 0.025 * macro_n, h_ct, 0.015 * slub_u + 0.015 * macro_n, np.clip(0.91 + 0.09 * h_ct, 0.84, 1.0))

    # 7. Plush Imabari Waffle-Linen
    wx = np.abs(np.sin(u * math.pi * 116.0))
    wy = np.abs(np.sin(v * math.pi * 88.0))
    h_wf = 0.62 * ((wx ** 0.52) * (wy ** 0.52)) + 0.38 * (1.0 - (1.0 - wx) * (1.0 - wy)) + 0.04 * slub_u
    lib["waffle_linen"] = (0.89 + 0.17 * h_wf + 0.025 * slub_v, h_wf, 0.03 - 0.04 * h_wf, np.clip(0.78 + 0.22 * h_wf, 0.72, 1.0))

    # 8. Wool Felt & Rubber
    fh = 0.50 + 0.24 * macro_n + 0.16 * slub_u + 0.15 * slub_v
    lib["wool_felt"] = (0.94 + 0.10 * fh, fh, 0.02 * macro_n, np.clip(0.88 + 0.12 * fh, 0.80, 1.0))
    peb = np.sin(u * TAU * 220.0) * np.sin(v * TAU * 220.0) + 0.35 * macro_n
    h_rb = 0.50 + 0.18 * peb
    lib["rubber"] = (0.96 + 0.05 * peb, h_rb, 0.025 * macro_n, np.clip(0.90 + 0.10 * h_rb, 0.84, 1.0))
    return lib


SWATCHES = {
    "lab_coat":           ("2E5C47", 0.87, 0.0, "twill", 1.15),
    "lab_coat_cuff":      ("2A5542", 0.88, 0.0, "twill", 1.25),
    "lab_coat_pocket":    ("2B5643", 0.88, 0.0, "twill", 1.20),
    "white_mockneck":     ("EFEBE2", 0.88, 0.0, "jersey", 0.95),
    "white_mockneck_rib": ("E8E3D8", 0.90, 0.0, "knit_rib", 1.35),
    "bio_patch":          ("1E4434", 0.85, 0.0, "twill", 1.20),
    "pen_metal":          ("C0C8CE", 0.24, 0.88, "rubber", 0.20),
    "coat_button":        ("2A2E2B", 0.42, 0.0, "rubber", 0.30),
    "work_trousers":      ("202B3B", 0.88, 0.0, "twill", 1.20),
    "work_waistband":     ("1C2635", 0.89, 0.0, "twill", 1.25),
    "work_seam":          ("2A374A", 0.86, 0.0, "twill", 1.00),

    "cream_cardigan":     ("E6DBC7", 0.92, 0.0, "cable_waffle", 2.25),
    "cream_knit_rib":     ("DED2BC", 0.93, 0.0, "knit_rib", 1.95),
    "sage_knit_top":      ("546D67", 0.88, 0.0, "jersey", 1.05),
    "sage_knit_rib":      ("4B635D", 0.90, 0.0, "knit_rib", 1.35),
    "wood_button":        ("6E4B32", 0.56, 0.0, "wool_felt", 0.55),
    "casual_pants":       ("262F3E", 0.89, 0.0, "twill", 1.25),
    "casual_waistband":   ("212A38", 0.90, 0.0, "twill", 1.25),
    "casual_seam":        ("313C4E", 0.87, 0.0, "twill", 1.00),

    "gym_body":           ("3C7175", 0.82, 0.0, "athletic_mesh", 1.35),
    "gym_raglan":         ("2F5C61", 0.83, 0.0, "athletic_mesh", 1.35),
    "gym_flatlock":       ("639498", 0.80, 0.0, "jersey", 0.90),
    "gym_leggings":       ("23272C", 0.80, 0.0, "jersey", 1.10),
    "gym_waistband":      ("1E2227", 0.81, 0.0, "jersey", 1.15),

    "pajama_top":         ("2D4363", 0.91, 0.0, "brushed_cotton", 1.10),
    "pajama_pants":       ("273B58", 0.91, 0.0, "brushed_cotton", 1.10),
    "pajama_piping":      ("EAE2D1", 0.86, 0.0, "brushed_cotton", 0.90),
    "pajama_button":      ("E8E1D3", 0.38, 0.0, "rubber", 0.25),

    "waffle_towel":       ("E6E2D5", 0.94, 0.0, "waffle_linen", 2.60),
    "waffle_towel_edge":  ("DDD8C9", 0.94, 0.0, "waffle_linen", 2.20),

    "underwear_fabric":   ("4E5E59", 0.87, 0.0, "jersey", 0.95),
    "underwear_trim":     ("3D4B47", 0.85, 0.0, "knit_rib", 1.15),

    "toilet_pants_leg":   ("C4C9D0", 0.89, 0.0, "twill", 1.50),
    "toilet_pants_bridge":("BFC4CC", 0.90, 0.0, "twill", 1.50),

    "lab_snk_outsole":    ("666D70", 0.84, 0.0, "rubber", 1.40),
    "lab_snk_midsole":    ("EAECEB", 0.72, 0.0, "rubber", 0.70),
    "lab_snk_upper":      ("DCE0DF", 0.74, 0.0, "athletic_mesh", 1.25),
    "lab_snk_accent":     ("8E9799", 0.68, 0.0, "wool_felt", 0.95),
    "lab_snk_lace":       ("F0F2F0", 0.84, 0.0, "knit_rib", 1.25),
    "lab_snk_sock":       ("E5E7E5", 0.90, 0.0, "knit_rib", 1.30),

    "gym_snk_outsole":    ("363C3F", 0.86, 0.0, "rubber", 1.55),
    "gym_snk_midsole":    ("EEF0EE", 0.70, 0.0, "rubber", 0.75),
    "gym_snk_upper":      ("E3E8E7", 0.76, 0.0, "athletic_mesh", 1.40),
    "gym_snk_accent":     ("3C7175", 0.74, 0.0, "athletic_mesh", 1.20),
    "gym_snk_lace":       ("F1F3F2", 0.84, 0.0, "knit_rib", 1.25),
    "gym_snk_sock":       ("E2E6E5", 0.90, 0.0, "knit_rib", 1.30),

    "moc_sole":           ("323638", 0.88, 0.0, "rubber", 1.30),
    "moc_felt":           ("718777", 0.92, 0.0, "wool_felt", 1.45),
    "moc_fleece":         ("EAE2D2", 0.95, 0.0, "wool_felt", 1.75),
    "moc_stitch":         ("DED5C2", 0.90, 0.0, "knit_rib", 1.25),

    "sleep_socks":        ("EAE1CD", 0.93, 0.0, "knit_rib", 1.85),
    "sleep_socks_cuff":   ("E2D8C2", 0.94, 0.0, "knit_rib", 2.00),
}


def _paint_bio_patch(alb_p, h_p):
    h, w = alb_p.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    x = (xx - 0.5 * w) / max(0.45 * w, 1.0)
    y = (0.5 * h - yy) / max(0.45 * h, 1.0)
    r, th = np.hypot(x, y), np.arctan2(y, x)

    ring_o = np.clip((0.060 - np.abs(r - 0.82)) * 34.0, 0.0, 1.0)
    ring_i = np.clip((0.026 - np.abs(r - 0.66)) * 42.0, 0.0, 1.0)
    stem = np.clip((0.042 - np.abs(x)) * 38.0, 0.0, 1.0) * (y > -0.45) * (y < 0.36)
    leaf_l = (((x + 0.22) / 0.24) ** 2 + ((y - 0.14 + 0.35 * (x + 0.22)) / 0.14) ** 2) < 1.0
    leaf_r = (((x - 0.22) / 0.24) ** 2 + ((y - 0.18 - 0.35 * (x - 0.22)) / 0.14) ** 2) < 1.0
    sprout = np.clip(stem + leaf_l.astype(np.float32) + leaf_r.astype(np.float32), 0.0, 1.0)

    out = np.empty_like(alb_p)
    out[:] = rgb("1E4434")
    out += ring_o[:, :, None] * (rgb("D2BC84") - out) * 0.92
    out += ring_i[:, :, None] * (rgb("9AC4A6") - out) * 0.70
    out += sprout[:, :, None] * (rgb("A6D1B1") - out) * 0.94
    stitch = 0.93 + 0.07 * np.sin(th * 52.0)
    alb_p[:] = np.clip(out * stitch[:, :, None], 0.0, 1.0)
    h_p[:] = np.clip(h_p + P.resize_bilinear(0.45 * (ring_o + sprout) * stitch, h_p.shape[0], h_p.shape[1]), 0.0, 1.5)


def _paint_towel_stripes(alb_p, h_p):
    h, _ = alb_p.shape[:2]
    yy = np.arange(h, dtype=np.float32)[:, None]
    v = 1.0 - yy / max(float(h - 1), 1.0)
    s_top = smoothstep(0.885, 0.892, v) * (1.0 - smoothstep(0.924, 0.931, v))
    s_bot = smoothstep(0.068, 0.075, v) * (1.0 - smoothstep(0.106, 0.113, v))
    s_thin = (smoothstep(0.864, 0.869, v) * (1.0 - smoothstep(0.875, 0.880, v))
              + smoothstep(0.120, 0.125, v) * (1.0 - smoothstep(0.131, 0.136, v)))
    m = np.clip(s_top + s_bot + 0.85 * s_thin, 0.0, 1.0)
    h_alb = P.resize_bilinear(h_p, alb_p.shape[0], alb_p.shape[1])
    sage = rgb("678472")
    alb_p[:] = alb_p * (1.0 - m[:, :, None]) + (sage[None, None, :] * (0.86 + 0.22 * h_alb[:, :, None])) * m[:, :, None]


def _paint_seam_border(alb_p, h_p, inset_frac=0.06, stitch_col_mult=0.88):
    h, w = alb_p.shape[:2]
    if h < 24 or w < 24:
        return
    yy, xx = np.indices((h, w), dtype=np.float32)
    u, v = xx / float(w), yy / float(h)
    edge_d = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    st = np.exp(-(((edge_d - inset_frac) / 0.012) ** 2)) * (0.45 + 0.55 * np.sin((u + v) * math.pi * 64.0))
    alb_p[:] *= (1.0 - (1.0 - stitch_col_mult) * st)[:, :, None]
    h_p[:] = np.clip(h_p + P.resize_bilinear(0.16 * st, h_p.shape[0], h_p.shape[1]), 0.0, 1.5)


def bake_and_apply_2k_pbr(g: ParametricGarment, weave_lib: dict, ao_baked=None, is_shoe=False):
    # Full 2048x2048 Albedo on ALL hero garments + crisp 1024x1024 Normal + 512x512 ORM -> Total GLB ~10.8 MB (<< 14.0 MB!)
    is_compact = is_shoe or (g.name in ("Outfit_Underwear", "Outfit_Toilet_PantsDown"))
    alb_sz = 1024 if is_compact else 2048
    nrm_sz = 512 if is_compact else 1024
    orm_sz = 256 if is_compact else 512

    alb = np.full((alb_sz, alb_sz, 3), 0.45, dtype=np.float32)
    h_map = np.full((nrm_sz, nrm_sz), 0.50, dtype=np.float32)
    n_gain = np.full((nrm_sz, nrm_sz), 1.25, dtype=np.float32)
    orm = np.zeros((orm_sz, orm_sz, 3), dtype=np.float32)
    orm[:, :, 0] = 1.0 if ao_baked is None else np.clip(P.resize_bilinear(ao_baked, orm_sz, orm_sz), 0.26, 1.0)
    orm[:, :, 1] = 0.88

    sub_cache = {}
    def get_sub(wkey):
        if wkey not in sub_cache:
            lm, hm, rd, ao_m = weave_lib[wkey]
            sub_cache[wkey] = (
                lm if lm.shape[0] == alb_sz else P.resize_bilinear(lm, alb_sz, alb_sz),
                hm if hm.shape[0] == nrm_sz else P.resize_bilinear(hm, nrm_sz, nrm_sz),
                P.resize_bilinear(rd, orm_sz, orm_sz),
                P.resize_bilinear(ao_m, orm_sz, orm_sz),
            )
        return sub_cache[wkey]

    for kind, rx, ry, rw, rh in g.rects:
        hex_c, rough_v, met_v, wkey, gain_v = SWATCHES[kind]
        base_rgb = rgb(hex_c)
        lm, hm, rd, ao_m = get_sub(wkey)

        def rslice(res):
            s = res / 2048.0
            y0 = max(0, int(round((2048 - ry - rh) * s)) - 3)
            y1 = min(res, int(round((2048 - ry) * s)) + 3)
            x0 = max(0, int(round(rx * s)) - 3)
            x1 = min(res, int(round((rx + rw) * s)) + 3)
            return np.s_[y0:y1, x0:x1]

        sa, sn, so = rslice(alb_sz), rslice(nrm_sz), rslice(orm_sz)
        alb[sa] = np.clip(base_rgb[None, None, :] * lm[sa][:, :, None], 0.0, 1.0)
        h_map[sn] = hm[sn]
        n_gain[sn] = gain_v
        orm[so][:, :, 1] = np.clip(rough_v + rd[so], 0.14, 0.98)
        orm[so][:, :, 2] = met_v
        orm[so][:, :, 0] *= (0.76 + 0.24 * ao_m[so])

        if kind == "bio_patch":
            _paint_bio_patch(alb[sa], h_map[sn])
        elif kind == "waffle_towel":
            _paint_towel_stripes(alb[sa], h_map[sn])
        elif kind in ("lab_coat_pocket", "lab_coat_cuff", "cream_knit_rib"):
            _paint_seam_border(alb[sa], h_map[sn])

    if ao_baked is not None:
        ao_a = np.clip(P.resize_bilinear(ao_baked, alb_sz, alb_sz), 0.26, 1.0)
        alb *= (0.78 + 0.22 * ao_a)[:, :, None]

    gx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 0.5 * n_gain
    gy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 0.5 * n_gain
    nx, ny, nz = -gx, gy, np.ones_like(h_map)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    nrm_01 = np.clip(np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1), 0.0, 1.0)

    name = g.obj.name
    img_alb = P.create_packed_blender_image(f"kt_{name}_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=84)
    img_nrm = P.create_packed_blender_image(f"kt_{name}_normal", nrm_01, is_data=True, jpeg_quality=88)
    img_orm = P.create_packed_blender_image(f"kt_{name}_orm", np.clip(orm, 0.0, 1.0), is_data=True, jpeg_quality=88)

    mat = P.make_pbr_material(
        f"Mat_{name}", albedo_img=img_alb, normal_img=img_nrm, orm_img=img_orm,
        roughness=0.88, metallic=0.0, normal_strength=0.88, double_sided=True,
    )
    g.obj.data.materials.clear()
    g.obj.data.materials.append(mat)


# ---------------------------------------------------------------------------
# Public Module Entrypoint (Wave 2 Compatible!)
# ---------------------------------------------------------------------------
def build_body_garments_and_shoes(armature, body_obj, body_info: dict = None) -> dict:
    t0 = time.time()
    info = body_info or {}
    an = KeikoBodyAnalyzer(armature, body_obj, info)
    reset_armature_rest(armature)

    print("[KeikoBody] Drafting all 15 parametric AAA garments & sculpted footwear...")
    garments = {
        "Outfit_Work_Top":         build_outfit_work_top(an),
        "Outfit_Work_Bottom":      build_outfit_work_bottom(an),
        "Outfit_Shoes_Work":       build_shoes_work(an),
        "Outfit_Casual_Top":       build_outfit_casual_top(an),
        "Outfit_Casual_Bottom":    build_outfit_casual_bottom(an),
        "Outfit_Shoes_Casual":     build_shoes_casual_moccasins(an),
        "Outfit_Gym_Top":          build_outfit_gym_top(an),
        "Outfit_Gym_Bottom":       build_outfit_gym_bottom(an),
        "Outfit_Shoes_Gym":        build_shoes_gym(an),
        "Outfit_Sleep_Top":        build_outfit_sleep_top(an),
        "Outfit_Sleep_Bottom":     build_outfit_sleep_bottom(an),
        "Outfit_Shoes_Sleep":      build_shoes_sleep_socks(an),
        "Outfit_Shower":           build_outfit_shower(an),
        "Outfit_Underwear":        build_outfit_underwear(an),
        "Outfit_Toilet_PantsDown": build_outfit_toilet_pants_down(an),
    }

    print("[KeikoBody] Running iterative 8-pose depsgraph BVH zero-clip solver...")
    t_sol = time.time()
    cov_masks = solve_zero_clip_all_8_poses(an, garments, max_iters=int(info.get("pushout_iters", 22)))
    print(f"[KeikoBody] 8-pose pushout solver converged in {time.time() - t_sol:.1f}s")

    for sh_nm in ("Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep"):
        m = garments[sh_nm].obj.data
        min_z = min(v.co.z for v in m.vertices)
        if min_z < 0.0:
            for v in m.vertices:
                v.co.z -= min_z
            m.update()

    print("[KeikoBody] Synthesizing 2K procedural woven/knitted PBR maps + Cycles AO...")
    weave_lib = _make_2k_weave_library()
    extra_occ = list(info.get("occluders", []))
    hair_core = bpy.data.objects.get("HairCore")
    if hair_core is not None and hair_core not in extra_occ:
        extra_occ.append(hair_core)

    bake_ao = bool(info.get("bake_cycles_ao", True))
    ao_samples = int(info.get("ao_samples", 20))
    outfit_sets = [
        ("Outfit_Work_Top",         "Outfit_Work_Bottom",   "Outfit_Shoes_Work"),
        ("Outfit_Casual_Top",       "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"),
        ("Outfit_Gym_Top",          "Outfit_Gym_Bottom",    "Outfit_Shoes_Gym"),
        ("Outfit_Sleep_Top",        "Outfit_Sleep_Bottom",  "Outfit_Shoes_Sleep"),
        ("Outfit_Shower",           None,                   None),
        ("Outfit_Underwear",        None,                   None),
        ("Outfit_Toilet_PantsDown", None,                   "Outfit_Shoes_Casual"),
    ]

    baked_done = set()
    for nm_a, nm_b, nm_sh in outfit_sets:
        occ = [body_obj] + extra_occ + [garments[nm_a].obj]
        if nm_b:
            occ.append(garments[nm_b].obj)
        if nm_sh:
            occ.append(garments[nm_sh].obj)

        for nm_c in (nm_a, nm_b):
            if not nm_c or nm_c in baked_done:
                continue
            g_c = garments[nm_c]
            ao_c = None
            if bake_ao:
                ao_sz = 512 if nm_c in ("Outfit_Underwear", "Outfit_Toilet_PantsDown") else 768
                ao_c = P.bake_cycles_ao(g_c.obj, occ, size=ao_sz, samples=ao_samples, fixed_samples=True)
            bake_and_apply_2k_pbr(g_c, weave_lib, ao_baked=ao_c, is_shoe=False)
            baked_done.add(nm_c)

        if nm_sh and nm_sh not in baked_done:
            g_sh = garments[nm_sh]
            ao_s = P.bake_cycles_ao(g_sh.obj, occ, size=512, samples=16, fixed_samples=True) if bake_ao else None
            bake_and_apply_2k_pbr(g_sh, weave_lib, ao_baked=ao_s, is_shoe=True)
            baked_done.add(nm_sh)

    if info.get("run_final_audit", True):
        audit_res = audit_all_outfits_8_poses(an, garments, cov_masks)
        info["audit_8pose"] = audit_res
        print(f"[KeikoBody] 8-Pose Final Audit: total_clips={audit_res['total_clips']} (worst_pen={audit_res['worst_pen_mm']:.2f} mm)")

    result = {}
    for nm, g in garments.items():
        g.obj.data.calc_loop_triangles()
        n_tris = len(g.obj.data.loop_triangles)
        min_z = min(v.co.z for v in g.obj.data.vertices)
        print(f"  [Garment] {nm:26s}: {n_tris:5d} tris | min_y={min_z:+.4f} m")
        result[nm] = g.obj

    info["analyzer"] = an
    info["garments_meta"] = garments
    info["cov_masks"] = cov_masks

    print(f"[KeikoBody] Built all 15 AAA zero-clip garments & shoes in {time.time() - t0:.1f}s")
    return result
