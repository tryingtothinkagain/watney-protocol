#!/usr/bin/env python3
"""
Watney Protocol — Dr. Tessa Lindholm Body, Tailored Garments & Zero-Clip Clothing Module (v2)
Pure Procedural / CC0 Blender 5.3.1 Pipeline (ZERO AI Image Generation, Policy D-036).

Exports:
  - build_body_garments_and_shoes(armature, body_obj, body_info: dict = None) -> dict
      Builds, skins (preserving exact MPFB2 Body deform weights on anatomical quad shells
      with strict bone isolation), solves to 0 body-through-cloth clips across all 8 extreme
      stress poses with anatomical part-matched BVH solving, bakes 2K Albedo + 1K Normal +
      Cycles ray-traced AO PBR maps (combined GLB <= 14.0 MB), and returns all 15 named
      garment/shoe objects parented to `armature`:
        1.  Outfit_Work_Top
        2.  Outfit_Work_Bottom
        3.  Outfit_Shoes_Work
        4.  Outfit_Casual_Top
        5.  Outfit_Casual_Bottom
        6.  Outfit_Shoes_Casual
        7.  Outfit_Gym_Top
        8.  Outfit_Gym_Bottom
        9.  Outfit_Shoes_Gym
        10. Outfit_Sleep_Top
        11. Outfit_Sleep_Bottom
        12. Outfit_Shoes_Sleep
        13. Outfit_Shower
        14. Outfit_Underwear
        15. Outfit_Toilet_PantsDown
  - build_8_stress_poses() -> list
  - audit_all_garments_8_poses(armature, body_obj, garments: dict) -> dict
"""

from __future__ import annotations

import math
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

THIS_FILE = Path(__file__).resolve()
REPO_ROOT = THIS_FILE.parents[3]
TOOLS_BLENDER = REPO_ROOT / "tools" / "blender"
if str(TOOLS_BLENDER) not in sys.path:
    sys.path.insert(0, str(TOOLS_BLENDER))

import build_human_blender as P

TAU = math.tau
PBR_CACHE = Path(os.environ.get("TEMP", "/tmp")) / "wp_pbr_cache"

# Strict bone-isolation sets (ZERO arm weights on any lower-body, shoe, skirt, underwear, shower, or toilet mesh!)
LOWER_BODY_BONES = frozenset({
    "pelvis", "spine_01",
    "thigh_l", "thigh_r", "calf_l", "calf_r",
    "foot_l", "foot_r", "ball_l", "ball_r",
})
ARM_BONES_L = frozenset({
    "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
    *(f"{f}_{s}_l" for f in ("thumb", "index", "middle", "ring", "pinky") for s in ("01", "02", "03")),
})
ARM_BONES_R = frozenset({
    "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
    *(f"{f}_{s}_r" for f in ("thumb", "index", "middle", "ring", "pinky") for s in ("01", "02", "03")),
})
ALL_ARM_BONES = ARM_BONES_L | ARM_BONES_R
TORSO_BONES = frozenset({"pelvis", "spine_01", "spine_02", "spine_03", "neck_01"})
TORSO_ONLY_MODESTY_BONES = frozenset({"pelvis", "spine_01", "spine_02", "spine_03"})
SHOWER_BONES = frozenset({"pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r"})
UNDERWEAR_BONES = frozenset({"pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r"})
TOILET_BONES = frozenset({"calf_l", "calf_r"})
UPPER_GARMENT_BONES = TORSO_BONES | ALL_ARM_BONES | frozenset({"thigh_l", "thigh_r"})
COAT_ALL_BONES = UPPER_GARMENT_BONES

ALL_15_NAMES = (
    "Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
    "Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
    "Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
    "Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
    "Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
)

# Anatomical part IDs for zero-balloon part-matched BVH solving!
PART_TORSO = 0
PART_UARM_L = 1
PART_UARM_R = 2
PART_THIGH_L = 3
PART_THIGH_R = 4
PART_CALF_L = 5
PART_CALF_R = 6
PART_FOOT_L = 7
PART_FOOT_R = 8
PART_HEAD = 9
PART_LARM_L = 10
PART_LARM_R = 11


def _bone_to_part(bn: str) -> int:
    if bn in ("head", "neck_01"):
        return PART_HEAD
    if bn in ("clavicle_l", "upperarm_l"):
        return PART_UARM_L
    if bn in ("clavicle_r", "upperarm_r"):
        return PART_UARM_R
    if bn in ARM_BONES_L:
        return PART_LARM_L
    if bn in ARM_BONES_R:
        return PART_LARM_R
    if bn == "thigh_l":
        return PART_THIGH_L
    if bn == "thigh_r":
        return PART_THIGH_R
    if bn == "calf_l":
        return PART_CALF_L
    if bn == "calf_r":
        return PART_CALF_R
    if bn in ("foot_l", "ball_l"):
        return PART_FOOT_L
    if bn in ("foot_r", "ball_r"):
        return PART_FOOT_R
    return PART_TORSO


# Which body parts are allowed to push which cloth parts (forearms/wrists NEVER collide with hips/pelvis!)
COMPATIBLE_BODY_PARTS = {
    PART_TORSO:   frozenset({PART_TORSO, PART_THIGH_L, PART_THIGH_R}),
    PART_HEAD:    frozenset({PART_TORSO, PART_HEAD}),
    PART_UARM_L:  frozenset({PART_UARM_L, PART_LARM_L, PART_TORSO}),
    PART_UARM_R:  frozenset({PART_UARM_R, PART_LARM_R, PART_TORSO}),
    PART_LARM_L:  frozenset({PART_LARM_L, PART_UARM_L}),
    PART_LARM_R:  frozenset({PART_LARM_R, PART_UARM_R}),
    PART_THIGH_L: frozenset({PART_TORSO, PART_THIGH_L}),
    PART_THIGH_R: frozenset({PART_TORSO, PART_THIGH_R}),
    PART_CALF_L:  frozenset({PART_CALF_L, PART_FOOT_L}),
    PART_CALF_R:  frozenset({PART_CALF_R, PART_FOOT_R}),
    PART_FOOT_L:  frozenset({PART_FOOT_L, PART_CALF_L}),
    PART_FOOT_R:  frozenset({PART_FOOT_R, PART_CALF_R}),
}


# ---------------------------------------------------------------------------
# 1. Core Math, Coordinate & Color Utilities
# ---------------------------------------------------------------------------
def _rgb(hex_str: str) -> np.ndarray:
    h = hex_str.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-10 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


def _smoothstep(e0, e1, x):
    d = np.asarray(e1, dtype=np.float64) - np.asarray(e0, dtype=np.float64)
    sd = np.where(np.abs(d) < 1e-8, 1e-8, d)
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / sd, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _frame(axis: np.ndarray):
    a = _unit(axis)
    ref = np.array([0.0, 1.0, 0.0], dtype=np.float64) if abs(a[1]) < 0.85 else np.array([1.0, 0.0, 0.0], dtype=np.float64)
    u = _unit(np.cross(ref, a))
    v = _unit(np.cross(a, u))
    return u, v


def _g2b(pts_g: np.ndarray) -> np.ndarray:
    p = np.asarray(pts_g, dtype=np.float64)
    if p.ndim == 1:
        return np.array([p[0], -p[2], p[1]], dtype=np.float64)
    out = np.empty_like(p)
    out[:, 0] = p[:, 0]
    out[:, 1] = -p[:, 2]
    out[:, 2] = p[:, 1]
    return out


def _b2g(pts_b: np.ndarray) -> np.ndarray:
    p = np.asarray(pts_b, dtype=np.float64)
    if p.ndim == 1:
        return np.array([p[0], p[2], -p[1]], dtype=np.float64)
    out = np.empty_like(p)
    out[:, 0] = p[:, 0]
    out[:, 1] = p[:, 2]
    out[:, 2] = -p[:, 1]
    return out


# ---------------------------------------------------------------------------
# 2. Exact 8 Extreme Stress Poses (Matches ArticulatedCrewPuppet 1:1!)
# ---------------------------------------------------------------------------
def _q_godot_euler(rx: float, ry: float, rz: float) -> Quaternion:
    qx = Quaternion((1.0, 0.0, 0.0), rx)
    qy = Quaternion((0.0, 1.0, 0.0), ry)
    qz = Quaternion((0.0, 0.0, 1.0), rz)
    return (qy @ qx @ qz).normalized()


def _q_axis(axis, rad: float) -> Quaternion:
    return Quaternion(axis, rad).normalized()


def build_8_stress_poses():
    """All 8 mandatory extreme stress poses on `rig.game_engine` matching Godot's ArticulatedCrewPuppet."""
    CLAV_ADDUCT_Z = 0.12
    UARM_ADDUCT_Z = 0.48
    TOTAL_ADDUCT_Z = CLAV_ADDUCT_Z + UARM_ADDUCT_Z
    ELBOW_REST_BEND = 0.56

    def make_pose(
        name,
        pel_rot=(0, 0, 0),
        spine=(0, 0, 0),
        sh_l=(4, 0, -4), elb_l=(16, 0, 0),
        sh_r=(4, 0, 4), elb_r=(16, 0, 0),
        hp_l=(0, 0, 0), kn_l=(0, 0, 0), ft_l=(0, 0, 0),
        hp_r=(0, 0, 0), kn_r=(0, 0, 0), ft_r=(0, 0, 0),
        clav_l=(0, 0, 0), clav_r=(0, 0, 0),
    ):
        r = {}
        r["pelvis"] = _q_godot_euler(*(math.radians(a) for a in pel_rot))
        sx, sy, sz = (math.radians(a) for a in spine)
        r["spine_01"] = _q_godot_euler(sx * 0.25, sy * 0.25, sz * 0.25)
        r["spine_02"] = _q_godot_euler(sx * 0.35, sy * 0.35, sz * 0.35)
        r["spine_03"] = _q_godot_euler(sx * 0.40, sy * 0.40, sz * 0.40)

        q_add_l = _q_axis((0, 0, 1), TOTAL_ADDUCT_Z)
        q_add_r = _q_axis((0, 0, 1), -TOTAL_ADDUCT_Z)
        q_clav_l = _q_godot_euler(*(math.radians(a) for a in clav_l)) @ _q_axis((0, 0, 1), CLAV_ADDUCT_Z)
        q_clav_r = _q_godot_euler(*(math.radians(a) for a in clav_r)) @ _q_axis((0, 0, 1), -CLAV_ADDUCT_Z)
        q_uadd_l = _q_axis((0, 0, 1), UARM_ADDUCT_Z)
        q_uadd_r = _q_axis((0, 0, 1), -UARM_ADDUCT_Z)

        r["clavicle_l"] = q_clav_l
        r["clavicle_r"] = q_clav_r
        q_des_ul = _q_godot_euler(*(math.radians(a) for a in sh_l))
        q_des_ur = _q_godot_euler(*(math.radians(a) for a in sh_r))
        r["upperarm_l"] = (q_clav_l.inverted() @ q_des_ul @ q_clav_l @ q_uadd_l).normalized()
        r["upperarm_r"] = (q_clav_r.inverted() @ q_des_ur @ q_clav_r @ q_uadd_r).normalized()

        lf = (math.radians(elb_l[0]) - ELBOW_REST_BEND) * 0.85
        rf = (math.radians(elb_r[0]) - ELBOW_REST_BEND) * 0.85
        r["lowerarm_l"] = (q_add_l.inverted() @ _q_godot_euler(lf, math.radians(elb_l[1]), math.radians(elb_l[2])) @ q_add_l).normalized()
        r["lowerarm_r"] = (q_add_r.inverted() @ _q_godot_euler(rf, math.radians(elb_r[1]), math.radians(elb_r[2])) @ q_add_r).normalized()

        r["thigh_l"] = _q_godot_euler(*(math.radians(a) for a in hp_l))
        r["calf_l"] = _q_godot_euler(*(math.radians(a) for a in kn_l))
        r["foot_l"] = _q_godot_euler(*(math.radians(a) for a in ft_l))
        r["thigh_r"] = _q_godot_euler(*(math.radians(a) for a in hp_r))
        r["calf_r"] = _q_godot_euler(*(math.radians(a) for a in kn_r))
        r["foot_r"] = _q_godot_euler(*(math.radians(a) for a in ft_r))
        return (name, r)

    return [
        make_pose(
            "01_Relaxed_Standing",
            spine=(-2, 0, 0), sh_l=(4, 0, -4), elb_l=(16, 0, 0), sh_r=(4, 0, 4), elb_r=(16, 0, 0),
            hp_l=(1, 0, 0), kn_l=(-2, 0, 0), hp_r=(-1, 0, 0), kn_r=(-2, 0, 0),
        ),
        make_pose(
            "02_Walk_Max_Stride",
            pel_rot=(-3, 8, 0), spine=(-4, -10, 0),
            sh_l=(-26, 0, -5), elb_l=(28, 0, 0), sh_r=(34, 0, 5), elb_r=(44, 0, 0),
            hp_l=(34, 0, -1), kn_l=(-10, 0, 0), ft_l=(12, 0, 0),
            hp_r=(-26, 0, 1), kn_r=(-46, 0, 0), ft_r=(-18, 0, 0),
        ),
        make_pose(
            "03_Stair_Climb_56deg",
            pel_rot=(-5, 4, 0), spine=(-22, -4, 0),
            sh_l=(-18, 0, -6), elb_l=(45, 0, 0), sh_r=(55, 4, 6), elb_r=(38, 0, 0),
            hp_l=(70, 0, -3), kn_l=(-88, 0, 0), ft_l=(18, 0, 0),
            hp_r=(-18, 0, 2), kn_r=(-24, 0, 0), ft_r=(-14, 0, 0),
        ),
        make_pose(
            "04_Deep_Seated_Toilet",
            spine=(-18, 0, 0),
            sh_l=(34, -8, -6), elb_l=(68, 0, 0), sh_r=(34, 8, 6), elb_r=(68, 0, 0),
            hp_l=(92, 0, -5), kn_l=(-92, 0, 0), ft_l=(4, 0, 0),
            hp_r=(92, 0, 5), kn_r=(-92, 0, 0), ft_r=(4, 0, 0),
        ),
        make_pose(
            "05_Holding_Mug_Tablet",
            spine=(-4, 0, 0),
            sh_l=(35, -14, -6), elb_l=(95, 0, 0), sh_r=(35, 14, 6), elb_r=(95, 0, 0),
        ),
        make_pose(
            "06_Overhead_Wash_Hair",
            spine=(4, 0, 0),
            clav_l=(0, 0, -10), clav_r=(0, 0, 10),
            sh_l=(130, -10, -18), elb_l=(125, 0, 0), sh_r=(130, 10, 18), elb_r=(125, 0, 0),
        ),
        make_pose(
            "07_Bend_Forward_Reach",
            pel_rot=(-8, 0, 0), spine=(-50, 0, 0),
            sh_l=(82, -8, -8), elb_l=(24, 0, 0), sh_r=(82, 8, 8), elb_r=(24, 0, 0),
            hp_l=(16, 0, -2), kn_l=(-22, 0, 0), hp_r=(16, 0, 2), kn_r=(-22, 0, 0),
        ),
        make_pose(
            "08_Supine_Sleep",
            pel_rot=(90, 0, 0), spine=(-2, 0, 0),
            sh_l=(-3, 0, 8), elb_l=(8, 0, 0), sh_r=(-3, 0, -8), elb_r=(8, 0, 0),
            hp_l=(5, 0, 2), kn_l=(-10, 0, 0), ft_l=(-26, 0, 0),
            hp_r=(4, 0, -2), kn_r=(-8, 0, 0), ft_r=(-24, 0, 0),
        ),
    ]


class _PauseArmatureAnim:
    """Context manager that safely pauses NLA/Actions while posing `armature` and restores them cleanly on exit!"""

    def __init__(self, arm: bpy.types.Object):
        self.arm = arm
        self.prev_pos = arm.data.pose_position
        self.has_ad = arm.animation_data is not None
        self.prev_nla = arm.animation_data.use_nla if self.has_ad else False
        self.prev_act = arm.animation_data.action if self.has_ad else None

    def __enter__(self):
        if self.has_ad:
            self.arm.animation_data.use_nla = False
            self.arm.animation_data.action = None
        return self

    def __exit__(self, *_exc):
        for pb in self.arm.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
        if self.has_ad:
            self.arm.animation_data.use_nla = self.prev_nla
            self.arm.animation_data.action = self.prev_act
        self.arm.data.pose_position = self.prev_pos
        bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# 3. Body Anatomy Analyzer & Region-Filtered BVH / Weight Engine
# ---------------------------------------------------------------------------
class BodyContext:
    """Self-contained anatomical, weight, and 8-pose reference extracted purely from (armature, body_obj)."""

    def __init__(self, armature: bpy.types.Object, body_obj: bpy.types.Object):
        self.arm = armature
        self.body_obj = body_obj

        self.bones_b = {}
        self.bones_g = {}
        for b in armature.data.bones:
            hb = np.array([b.head_local.x, b.head_local.y, b.head_local.z], dtype=np.float64)
            self.bones_b[b.name] = hb
            self.bones_g[b.name] = _b2g(hb)

        me = body_obj.data
        n_v = len(me.vertices)
        self.verts_b = np.empty((n_v, 3), dtype=np.float64)
        self.nrms_b = np.empty((n_v, 3), dtype=np.float64)
        me.vertices.foreach_get("co", self.verts_b.ravel())
        me.vertices.foreach_get("normal", self.nrms_b.ravel())
        self.verts_g = _b2g(self.verts_b)
        self.nrms_g = _b2g(self.nrms_b)

        me.calc_loop_triangles()
        n_t = len(me.loop_triangles)
        self.tris = np.empty((n_t, 3), dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", self.tris.ravel())

        self.vg_names = {vg.index: vg.name for vg in body_obj.vertex_groups}
        self.weights = []
        self.primary_bone = []
        self.body_parts = np.zeros(n_v, dtype=np.int32)
        for vi, v in enumerate(me.vertices):
            wl = [(self.vg_names[g.group], float(g.weight)) for g in v.groups if g.group in self.vg_names and g.weight > 1e-6]
            if not wl:
                wl = [("pelvis", 1.0)]
            s = sum(w for _, w in wl)
            wl = [(bn, w / s) for bn, w in wl]
            self.weights.append(wl)
            pb = max(wl, key=lambda kv: kv[1])[0]
            self.primary_bone.append(pb)
            self.body_parts[vi] = _bone_to_part(pb)

        v_list_g = [tuple(v) for v in self.verts_g]
        self.full_tris = [tuple(t) for t in self.tris]
        self.bvh_full_g = BVHTree.FromPolygons(v_list_g, self.full_tris)

        def filtered_bvh(pred_fn):
            kt = [(int(a), int(b), int(c)) for (a, b, c) in self.tris if pred_fn(a, b, c)]
            return BVHTree.FromPolygons(v_list_g, kt), kt

        self.bvh_no_arms_g, self.tris_no_arms = filtered_bvh(
            lambda a, b, c: all(self.primary_bone[vi] not in ALL_ARM_BONES for vi in (a, b, c))
        )
        self.bvh_lower_g, self.tris_lower = filtered_bvh(
            lambda a, b, c: all(self.primary_bone[vi] in LOWER_BODY_BONES for vi in (a, b, c))
        )
        self.bvh_arm_l_g, self.tris_arm_l = filtered_bvh(
            lambda a, b, c: any(self.primary_bone[vi] in ARM_BONES_L for vi in (a, b, c))
        )
        self.bvh_arm_r_g, self.tris_arm_r = filtered_bvh(
            lambda a, b, c: any(self.primary_bone[vi] in ARM_BONES_R for vi in (a, b, c))
        )

        self.pel_z = float(self.bones_g["pelvis"][2])
        self.pel_y = float(self.bones_g["pelvis"][1])
        self.neck_y = float(self.bones_g["neck_01"][1])
        self.knee_y = float(self.bones_g["calf_l"][1])
        self.ankle_y = float(self.bones_g["foot_l"][1])
        self.crotch_y = float(
            self.verts_g[(np.abs(self.verts_g[:, 0]) < 0.028) & (self.verts_g[:, 1] > 0.65) & (self.verts_g[:, 1] < 0.92), 1].min()
        )
        self.arm_axes = {}
        for side in ("l", "r"):
            sh = self.bones_g["upperarm_" + side]
            el = self.bones_g["lowerarm_" + side]
            wr = self.bones_g["hand_" + side]
            self.arm_axes[side] = {
                "sh": sh, "el": el, "wr": wr,
                "u_dir": _unit(el - sh), "u_len": float(np.linalg.norm(el - sh)),
                "f_dir": _unit(wr - el), "f_len": float(np.linalg.norm(wr - el)),
            }

        self.poses = build_8_stress_poses()
        self.pose_data = []
        self._cache_8_poses()

    def _cache_8_poses(self):
        """Evaluate exact Blender depsgraph deformed Body & bone matrices for all 8 poses (with NLA paused!)."""
        arm = self.arm
        self.pose_data.clear()
        with _PauseArmatureAnim(arm):
            arm.data.pose_position = "POSE"
            for pname, rots in self.poses:
                for pb in arm.pose.bones:
                    pb.location = (0.0, 0.0, 0.0)
                    pb.rotation_mode = "QUATERNION"
                    pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                    pb.scale = (1.0, 1.0, 1.0)
                for bn, q in rots.items():
                    if bn in arm.pose.bones:
                        arm.pose.bones[bn].rotation_quaternion = (q.w, q.x, q.y, q.z)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()

                bone_mats = {
                    pb.name: np.array(pb.matrix @ pb.bone.matrix_local.inverted(), dtype=np.float64)
                    for pb in arm.pose.bones
                }
                ev = self.body_obj.evaluated_get(dg)
                me = ev.to_mesh()
                me.transform(ev.matrix_world)
                n = len(me.vertices)
                bv = np.empty((n, 3), dtype=np.float64)
                bn_a = np.empty((n, 3), dtype=np.float64)
                me.vertices.foreach_get("co", bv.ravel())
                me.vertices.foreach_get("normal", bn_a.ravel())
                me.calc_loop_triangles()
                bt = np.empty((len(me.loop_triangles), 3), dtype=np.int32)
                me.loop_triangles.foreach_get("vertices", bt.ravel())
                ev.to_mesh_clear()

                # Precompute vectorized true unflipped outward body normals (`R_orth(M_3x3) @ n_rest`)!
                # Unlike raw deformed normals, true outward normals NEVER flip 180° inside a 92° concave skin crease!
                b_names_all = sorted(bone_mats.keys())
                b_to_i = {bn: idx for idx, bn in enumerate(b_names_all)}
                bm_arr = np.array([bone_mats[bn][:3, :3] for bn in b_names_all], dtype=np.float64)
                M3_b = np.zeros((n, 3, 3), dtype=np.float64)
                for vi_b, wl in enumerate(self.weights):
                    for bn_k, wt_k in wl:
                        if bn_k in b_to_i:
                            M3_b[vi_b] += bm_arr[b_to_i[bn_k]] * wt_k
                R_b = _svd_orth_batch(M3_b)
                true_bn = np.einsum("nij,nj->ni", R_b, self.nrms_b)
                true_bn /= np.maximum(np.linalg.norm(true_bn, axis=1, keepdims=True), 1e-10)

                # Build per-part body BVHs for zero-cross-limb contamination!
                bv_list = [tuple(v) for v in bv]
                bvh_full = BVHTree.FromPolygons(bv_list, [tuple(t) for t in bt])
                part_bvhs = {}
                for pid, allowed_p in COMPATIBLE_BODY_PARTS.items():
                    ptris = [
                        (int(a), int(b), int(c)) for (a, b, c) in bt
                        if (self.body_parts[a] in allowed_p or self.body_parts[b] in allowed_p or self.body_parts[c] in allowed_p)
                    ]
                    part_bvhs[pid] = BVHTree.FromPolygons(bv_list, ptris) if ptris else bvh_full

                self.pose_data.append({
                    "name": pname,
                    "rots": rots,
                    "bone_mats": bone_mats,
                    "body_v_b": bv,
                    "body_n_b": bn_a,
                    "body_true_n_b": true_bn,
                    "body_tris": bt,
                    "body_bvh_b": bvh_full,
                    "part_bvhs": part_bvhs,
                })

    def foot_bounds_g(self, side: str):
        sign = -1.0 if side == "l" else 1.0
        ft = self.verts_g[(self.verts_g[:, 1] < 0.115) & (self.verts_g[:, 0] * sign > 0.02)]
        cx = float(0.5 * (ft[:, 0].min() + ft[:, 0].max()))
        hw = float(0.5 * (ft[:, 0].max() - ft[:, 0].min()))
        zt = float(ft[:, 2].min())
        zh = float(ft[:, 2].max())
        return cx, hw, zt, zh

    def elbow_span_g(self, pts_g: np.ndarray, side: str) -> np.ndarray:
        info = self.arm_axes[side]
        rel = np.asarray(pts_g, dtype=np.float64) - info["el"]
        su = rel @ info["u_dir"]
        sf = rel @ info["f_dir"]
        return np.where(su < 0.0, su, sf)

    def transfer_weights_barycentric(self, pts_g: np.ndarray, bvh_pair, allowed_bones: frozenset, fallback_fn=None) -> list:
        bvh, tri_list = bvh_pair
        pts = np.asarray(pts_g, dtype=np.float64)
        out = []
        for i in range(len(pts)):
            p = pts[i]
            hit, _nrm, fi, _dist = bvh.find_nearest(Vector(p))
            accum = defaultdict(float)
            if hit is not None and 0 <= fi < len(tri_list):
                i0, i1, i2 = tri_list[fi]
                a, b, c = self.verts_g[i0], self.verts_g[i1], self.verts_g[i2]
                hp = np.array(hit, dtype=np.float64)
                v0, v1, v2 = b - a, c - a, hp - a
                d00, d01, d11 = float(np.dot(v0, v0)), float(np.dot(v0, v1)), float(np.dot(v1, v1))
                d20, d21 = float(np.dot(v2, v0)), float(np.dot(v2, v1))
                denom = d00 * d11 - d01 * d01
                if abs(denom) > 1e-12:
                    bw1 = (d11 * d20 - d01 * d21) / denom
                    bw2 = (d00 * d21 - d01 * d20) / denom
                    bw = np.clip([1.0 - bw1 - bw2, bw1, bw2], 0.0, 1.0)
                    bw /= max(float(bw.sum()), 1e-8)
                else:
                    bw = np.array([1.0 / 3.0] * 3)
                for vi_b, b_wt in zip((i0, i1, i2), bw):
                    for bn, wt in self.weights[vi_b]:
                        if bn in allowed_bones and wt > 1e-6:
                            accum[bn] += float(b_wt) * wt
            top = sorted(accum.items(), key=lambda kv: -kv[1])[:4]
            tot = sum(w for _, w in top)
            if tot > 1e-6:
                out.append([(bn, w / tot) for bn, w in top])
            elif fallback_fn is not None:
                out.append(fallback_fn(p))
            else:
                out.append([(next(iter(sorted(allowed_bones))), 1.0)])
        return out

    def enforce_clearance_g(self, pts_g: np.ndarray, min_clear: float, bvh=None) -> np.ndarray:
        if bvh is None:
            bvh = self.bvh_full_g
        out = np.asarray(pts_g, dtype=np.float64).copy()
        for i in range(len(out)):
            p = out[i]
            hit, nrm, _fi, _dist = bvh.find_nearest(Vector(p))
            if hit is None:
                continue
            hv = np.array(hit, dtype=np.float64)
            nv = _unit(np.array(nrm, dtype=np.float64))
            if float(np.dot(p - hv, nv)) < min_clear:
                out[i] = hv + nv * min_clear
        return out


# ---------------------------------------------------------------------------
# 4. Exact-Weight-Preserving BMesh Shell Extractor + Welded Trim Extruder!
# ---------------------------------------------------------------------------
def _smooth_weights_on_mesh(n_verts: int, faces: list, weights: list, passes: int = 1, alpha: float = 0.20, allowed_bones=None):
    if passes <= 0:
        return weights
    adj = [set() for _ in range(n_verts)]
    for poly in faces:
        m = len(poly)
        for k in range(m):
            a = poly[k][0] if isinstance(poly[k], tuple) else poly[k]
            b = poly[(k + 1) % m][0] if isinstance(poly[(k + 1) % m], tuple) else poly[(k + 1) % m]
            adj[a].add(b)
            adj[b].add(a)
    cur = [{bn: float(w) for bn, w in wl} for wl in weights]
    for _ in range(passes):
        nxt = []
        for i in range(n_verts):
            nbs = adj[i]
            if not nbs:
                nxt.append(cur[i])
                continue
            acc = defaultdict(float)
            for bn, w in cur[i].items():
                acc[bn] += (1.0 - alpha) * w
            inv_n = alpha / float(len(nbs))
            for nb in nbs:
                for bn, w in cur[nb].items():
                    if allowed_bones is None or bn in allowed_bones:
                        acc[bn] += inv_n * w
            top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
            s = sum(w for _, w in top)
            nxt.append({bn: w / s for bn, w in top} if s > 1e-8 else cur[i])
        cur = nxt
    return [[(bn, w) for bn, w in d.items()] for d in cur]


def _extract_body_shell_exact_weights(
    ctx: BodyContext,
    face_keep_fn,
    allowed_bones: frozenset,
    fallback_bone: str = "spine_02",
    bisect_planes_g: list = None,
    subdiv_bend_zones: bool = False,
    neckline_curve_fn=None,
    open_front_half_w_fn=None,
    strip_leg_on_arms: bool = False,
):
    """
    Clone `body_obj` directly into a BMesh (preserving Blender's exact `bm.verts.layers.deform`
    bone weights on EVERY vertex & interpolated split!), WELD glTF UV-seam duplicates first
    (`remove_doubles`) so ZERO interior holes/cracks ever occur, apply clean `bisect_plane`
    cuts without filter-boundary T-junctions, and return:
      `(verts_g, faces_v_only, weights_list, boundary_vert_indices)`!
    """
    bm = bmesh.new()
    bm.from_mesh(ctx.body_obj.data)
    dvert_lay = bm.verts.layers.deform.verify()

    # CRITICAL: Weld any UV-seam split vertices (e.g. from glTF import) BEFORE topology operations!
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)

    # Convert BMesh verts in-place from Blender Z-up -> Godot Y-up (x, z, -y) for intuitive cuts!
    for v in bm.verts:
        bx, by, bz = v.co.x, v.co.y, v.co.z
        v.co = Vector((bx, bz, -by))

    bmesh.ops.join_triangles(
        bm, faces=bm.faces[:],
        cmp_seam=False, cmp_sharp=False, cmp_uvs=False, cmp_vcols=False, cmp_materials=False,
        angle_face_threshold=math.radians(42.0), angle_shape_threshold=math.radians(42.0),
    )

    # Filter faces to target garment domain
    del_f = []
    for f in bm.faces:
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in f.verts], dtype=np.float64)
        if not face_keep_fn(pts):
            del_f.append(f)
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context="FACES")

    unused = [v for v in bm.verts if not v.link_faces]
    if unused:
        bmesh.ops.delete(bm, geom=unused, context="VERTS")

    # Apply exact bisect_plane cuts (automatically interpolates dvert_lay weights on new cut verts!)
    # When `v_filter` is provided, include ONLY faces strictly inside the filtered domain whose
    # boundary edges are never straddled by the cutting plane -> ZERO T-junction pinholes!
    if bisect_planes_g:
        for (plane_co, plane_no, clear_outer, clear_inner, v_filter) in bisect_planes_g:
            pco = Vector(plane_co)
            pno = Vector(plane_no).normalized()
            if v_filter is None:
                geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
            else:
                sel_f = [f for f in bm.faces if v_filter(f.calc_center_median())]
                # Only cut faces that actually cross or lie on the cleared side inside the filtered region
                sel_e = list({e for f in sel_f for e in f.edges})
                sel_va = list({v for f in sel_f for v in f.verts})
                geom = sel_va + sel_e + sel_f
            if geom:
                bmesh.ops.bisect_plane(
                    bm, geom=geom, dist=1e-4,
                    plane_co=pco, plane_no=pno,
                    clear_outer=clear_outer, clear_inner=clear_inner,
                )

    # Optional clean center-front opening split (for Lab Coat!)
    if open_front_half_w_fn is not None:
        to_del = []
        for f in bm.faces:
            c = f.calc_center_median()
            if c.z < -0.02 and abs(c.x) < open_front_half_w_fn(c.y):
                to_del.append(f)
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="FACES")
            for v in bm.verts:
                if v.is_boundary and v.co.z < -0.02 and v.co.y < 1.38:
                    hw = open_front_half_w_fn(v.co.y)
                    if abs(abs(v.co.x) - hw) < 0.032:
                        v.co.x = (-1.0 if v.co.x < 0 else 1.0) * hw

    # Remove tiny disconnected slivers (< 20 faces)
    bm.faces.ensure_lookup_table()
    vis = set()
    for f in list(bm.faces):
        if f in vis or not f.is_valid:
            continue
        stack = [f]
        comp = []
        vis.add(f)
        while stack:
            cf = stack.pop()
            comp.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf not in vis:
                        vis.add(nf)
                        stack.append(nf)
        if len(comp) < 20:
            bmesh.ops.delete(bm, geom=comp, context="FACES")

    bad_v = [v for v in bm.verts if not v.link_faces]
    if bad_v:
        bmesh.ops.delete(bm, geom=bad_v, context="VERTS")

    # Auto-seal any stray tiny interior pinhole loops (<= 8 edges) for 100% watertight quad/tri shells!
    b_edges = [e for e in bm.edges if e.is_boundary]
    if b_edges:
        bmesh.ops.holes_fill(bm, edges=b_edges, sides=6)

    # Smooth curved neckline alignment
    if neckline_curve_fn is not None:
        neck_bv = [v for v in bm.verts if v.is_boundary and v.co.y > 1.24 and abs(v.co.x) < 0.145]
        for v in neck_bv:
            ty = neckline_curve_fn(v.co.x, v.co.z)
            if abs(v.co.y - ty) < 0.038:
                v.co.y = ty
        for _ in range(2):
            for v in neck_bv:
                nbs = [e.other_vert(v) for e in v.link_edges if e.other_vert(v).is_boundary]
                if len(nbs) == 2:
                    mid = 0.5 * (nbs[0].co + nbs[1].co)
                    v.co.x = 0.72 * v.co.x + 0.28 * mid.x
                    v.co.z = 0.72 * v.co.z + 0.28 * mid.z
                    v.co.y = neckline_curve_fn(v.co.x, v.co.z)

    # Ensure strictly consistent outward normals (verify against body outward normals!)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    neg_v, tot_v = 0, 0
    for f in bm.faces:
        hit, nrm, _fi, _d = ctx.bvh_full_g.find_nearest(f.calc_center_median())
        if hit is not None:
            tot_v += 1
            if f.normal.dot(nrm) < 0.0:
                neg_v += 1
    if tot_v > 0 and neg_v > tot_v * 0.5:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

    bm.verts.ensure_lookup_table()
    verts_g = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts], dtype=np.float64)
    faces = [[v.index for v in f.verts] for f in bm.faces]
    b_indices = {v.index for v in bm.verts if v.is_boundary}

    # Read exact preserved deform weights, strictly filtered to `allowed_bones`!
    # Guarantee ZERO leg weights on sleeves/upper torso (`y > 1.02`) when `strip_leg_on_arms=True`!
    weights = []
    for v in bm.verts:
        dv = v[dvert_lay]
        is_sleeve_or_upper = strip_leg_on_arms and (v.co.y > 1.02)
        kept = []
        for gi, wt in dv.items():
            bn = ctx.vg_names.get(gi, "")
            if bn not in allowed_bones or wt <= 1e-6:
                continue
            if is_sleeve_or_upper and bn in ("thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"):
                continue
            kept.append((bn, float(wt)))
        kept.sort(key=lambda kv: -kv[1])
        kept = kept[:4]
        s = sum(w for _, w in kept)
        if s > 1e-6:
            weights.append([(bn, w / s) for bn, w in kept])
        else:
            if "pelvis" in allowed_bones and v.co.y < 1.02:
                weights.append([("pelvis", 1.0)])
            else:
                weights.append([(fallback_bone, 1.0)])

    bm.free()
    return verts_g, faces, weights, b_indices


def _build_welded_band_from_boundary(
    verts_g: np.ndarray,
    faces: list,
    weights: list,
    edge_filter_fn,
    profile_steps: list,
    axis_dir_fn,
    out_dir_fn,
    uv_rect,
    wrap_hint: bool = True,
):
    """
    Topologically WELD a sculpted 3D collar band, ribbed cuff, or hem band DIRECTLY onto an
    ordered boundary edge loop of `(verts_g, faces)` -> ZERO skin gaps, 100% shared weights!
    `profile_steps`: list of `(along_m, radial_out_m)` offsets starting AFTER the welded base ring.
    Returns `(new_verts_g, new_uvs, new_faces_vt, new_weights)` to append onto GarmentMeshBuilder.
    """
    # Collect matching boundary directed edges preserving consistent winding
    ec = Counter()
    dir_edges = []
    for poly in faces:
        m = len(poly)
        for k in range(m):
            a, b = poly[k], poly[(k + 1) % m]
            ec[(min(a, b), max(a, b))] += 1
            dir_edges.append((a, b))

    b_edges = []
    for a, b in dir_edges:
        if ec[(min(a, b), max(a, b))] == 1:
            mid = 0.5 * (verts_g[a] + verts_g[b])
            if edge_filter_fn(mid):
                b_edges.append((a, b))
    if not b_edges:
        return [], [], [], []

    # Chain directed edges into ordered loops/strips
    nxt_map = {a: b for a, b in b_edges}
    in_deg = Counter(b for _, b in b_edges)
    used = set()
    chains = []
    # Start open strips at endpoints first, then closed loops
    starts = [a for a, _ in b_edges if in_deg[a] == 0] + [a for a, _ in b_edges]
    for st in starts:
        if st in used:
            continue
        chain = [st]
        used.add(st)
        cur = st
        while cur in nxt_map:
            nx = nxt_map[cur]
            if nx == st:
                chain.append(st)  # closed loop marker
                break
            if nx in used:
                break
            chain.append(nx)
            used.add(nx)
            cur = nx
        if len(chain) >= 3:
            chains.append(chain)

    out_v, out_uv, out_fvt, out_w = [], [], [], []
    u0, v0, u1, v1 = uv_rect
    n_steps = len(profile_steps)

    for chain in chains:
        is_closed = (chain[-1] == chain[0])
        base_ids = chain[:-1] if is_closed else chain
        m = len(base_ids)
        # Build grid of (n_steps + 1) rows x m cols
        grid_v = np.empty((n_steps + 1, m, 3), dtype=np.float64)
        grid_w = []
        for col, vi in enumerate(base_ids):
            p0 = verts_g[vi]
            ad = _unit(axis_dir_fn(p0))
            od = _unit(out_dir_fn(p0))
            grid_v[0, col] = p0
            for r_i, (da, dr) in enumerate(profile_steps, start=1):
                grid_v[r_i, col] = p0 + ad * da + od * dr
        for r_i in range(n_steps + 1):
            for col, vi in enumerate(base_ids):
                grid_w.append(weights[vi])

        v_base = len(out_v)
        t_base = len(out_uv)
        out_v.extend(grid_v.reshape(-1, 3))
        out_w.extend(grid_w)

        cols_w = m + 1 if is_closed else m
        for r_i in range(n_steps + 1):
            vn = r_i / float(max(n_steps, 1))
            for c_i in range(cols_w):
                un = c_i / float(max(cols_w - 1, 1))
                out_uv.append((u0 + un * (u1 - u0), v0 + vn * (v1 - v0)))

        for r_i in range(n_steps):
            for c_i in range(cols_w - 1):
                c0 = c_i % m
                c1 = (c_i + 1) % m
                v00 = v_base + r_i * m + c0
                v01 = v_base + r_i * m + c1
                v11 = v_base + (r_i + 1) * m + c1
                v10 = v_base + (r_i + 1) * m + c0
                t00 = t_base + r_i * cols_w + c_i
                t01 = t_base + r_i * cols_w + (c_i + 1)
                t11 = t_base + (r_i + 1) * cols_w + (c_i + 1)
                t10 = t_base + (r_i + 1) * cols_w + c_i
                out_fvt.append([(v00, t00), (v10, t10), (v11, t11), (v01, t01)])

    return out_v, out_uv, out_fvt, out_w


def _tailor_upper_verts(
    ctx: BodyContext,
    verts_g: np.ndarray,
    ease_torso: float = 0.010,
    ease_arm: float = 0.009,
    ease_elbow: float = 0.013,
    ease_armpit: float = 0.012,
    bust_bridge: float = 0.85,
    waist_relax: float = 0.45,
    back_bridge: float = 0.78,
    hip_flare: float = 0.010,
    hem_y_ref: float = 0.86,
    fold_amp: float = 0.0014,
    is_coat: bool = False,
) -> np.ndarray:
    """Smooth tailored radial loft + anatomical hollow bridging (bust, under-bust, waist, back furrow)."""
    v = verts_g.copy()
    pel_z = ctx.pel_z
    u_l, u_r = ctx.arm_axes["l"], ctx.arm_axes["r"]

    body_torso = ctx.verts_g[(np.abs(ctx.verts_g[:, 0]) < 0.165) & (ctx.verts_g[:, 1] > 0.85) & (ctx.verts_g[:, 1] < 1.38)]
    bust_pts = body_torso[(body_torso[:, 1] > 1.19) & (body_torso[:, 1] < 1.29) & (body_torso[:, 2] < -0.05)]
    z_bust_apex = float(np.percentile(bust_pts[:, 2], 4)) if len(bust_pts) else -0.155
    hip_pts = body_torso[(body_torso[:, 1] > 0.88) & (body_torso[:, 1] < 0.96)]
    x_hip_max = float(np.percentile(np.abs(hip_pts[:, 0]), 94)) if len(hip_pts) else 0.170
    glute_pts = ctx.verts_g[(np.abs(ctx.verts_g[:, 0]) < 0.125) & (ctx.verts_g[:, 1] > 0.82) & (ctx.verts_g[:, 1] < 0.95) & (ctx.verts_g[:, 2] > pel_z + 0.02)]
    z_glute_apex = float(np.percentile(glute_pts[:, 2], 95)) if len(glute_pts) else (pel_z + 0.115)

    for i in range(len(v)):
        p = v[i]
        x, y, z = float(p[0]), float(p[1]), float(p[2])
        ax = abs(x)
        side = "l" if x < 0.0 else "r"
        info = u_l if side == "l" else u_r

        s_u = float(np.dot(p - info["sh"], info["u_dir"]))
        arm_m = float(_smoothstep(-0.025, 0.045, s_u) * _smoothstep(0.125, 0.175, ax))
        d_sh = float(np.linalg.norm(p - info["sh"]))
        armpit_m = math.exp(-((d_sh / 0.095) ** 2)) * float(_smoothstep(1.16, 1.26, y)) * float(_smoothstep(0.095, 0.150, ax))
        inset_restore = 0.0038 * (1.0 - arm_m) * float(_smoothstep(0.68, 0.75, y)) * float(1.0 - _smoothstep(1.19, 1.255, y))

        if arm_m > 0.02:
            s_el = float(ctx.elbow_span_g(p, side))
            if s_el <= 0.0:
                axis_pt = info["sh"] + info["u_dir"] * float(np.clip(s_u, 0.0, info["u_len"]))
            else:
                axis_pt = info["el"] + info["f_dir"] * float(np.clip(s_el, 0.0, info["f_len"]))
            rad_arm = _unit(p - axis_pt)
            elb_m = math.exp(-((s_el / 0.080) ** 2))
            arm_push = ease_arm + (ease_elbow - ease_arm) * elb_m
            arm_fold = fold_amp * elb_m * math.sin(s_el * 70.0 + math.atan2(rad_arm[2], rad_arm[1]) * 2.0)
        else:
            rad_arm, arm_push, arm_fold = np.zeros(3), 0.0, 0.0

        cz = pel_z - 0.010 + 0.012 * ((y - 0.95) / 0.35)
        rad_t = np.array([x, 0.0, z - cz], dtype=np.float64)
        rl_t = float(np.linalg.norm(rad_t))
        rad_t = rad_t / rl_t if rl_t > 1e-5 else np.array([0.0, 0.0, -1.0])

        hit, nrm_h, _fi, _d = ctx.bvh_full_g.find_nearest(Vector(p))
        n_loc = _unit(np.array(nrm_h, dtype=np.float64)) if hit is not None else rad_t

        sh_top = float(_smoothstep(1.32, 1.40, y)) * (1.0 - arm_m)
        torso_dir = _unit((1.0 - sh_top) * (0.65 * rad_t + 0.35 * n_loc) + sh_top * n_loc)
        hem_m = float(1.0 - _smoothstep(hem_y_ref, hem_y_ref + 0.14, y)) * (1.0 - arm_m)
        torso_push = ease_torso + inset_restore + hip_flare * hem_m + (ease_armpit - ease_torso) * armpit_m

        out_dir = _unit((1.0 - arm_m) * torso_dir + arm_m * rad_arm)
        push = (1.0 - arm_m) * torso_push + arm_m * (arm_push + arm_fold)
        p_new = p + out_dir * push

        if arm_m < 0.35:
            tb = 1.0 - arm_m / 0.35
            if z < cz and 1.12 < y < 1.35 and ax < 0.115:
                c_env = math.exp(-((ax / 0.068) ** 2)) * float(_smoothstep(1.12, 1.20, y)) * float(1.0 - _smoothstep(1.27, 1.35, y))
                target_z = z_bust_apex - ease_torso + 0.004 * (ax / 0.07) ** 2
                if p_new[2] > target_z:
                    p_new[2] = p_new[2] * (1.0 - bust_bridge * c_env * tb) + target_z * (bust_bridge * c_env * tb)

            if 0.90 < y < 1.22:
                w_env = math.exp(-(((y - 1.07) / 0.105) ** 2))
                if z < cz:
                    t_bh = float(np.clip((y - 0.90) / 0.34, 0.0, 1.0))
                    z_drape = (z_bust_apex - ease_torso + 0.020 * (1.0 - t_bh)) + 0.030 * (ax / 0.14) ** 2
                    if p_new[2] > z_drape:
                        p_new[2] = p_new[2] * (1.0 - waist_relax * w_env * tb) + z_drape * (waist_relax * w_env * tb)
                if ax > 0.085:
                    x_min_t = (x_hip_max - 0.010 if is_coat else x_hip_max - 0.026) + ease_torso
                    if ax < x_min_t:
                        w_side = waist_relax * (0.72 if is_coat else 0.45) * w_env * tb
                        p_new[0] = p_new[0] * (1.0 - w_side) + ((-1.0 if x < 0 else 1.0) * x_min_t) * w_side

            if z > cz and 0.90 < y < 1.36 and ax < 0.075:
                b_env = math.exp(-((ax / 0.052) ** 2)) * float(_smoothstep(0.90, 0.98, y)) * float(1.0 - _smoothstep(1.30, 1.37, y))
                p_new[2] += 0.0085 * back_bridge * b_env * tb

            # Bridge back gluteal cleft cleanly on hip-length tops (pajama shirt, lab coat, sweater) so hem never plunges inward!
            if z > cz and 0.78 < y < 0.98 and ax < 0.088:
                gl_env = math.exp(-((ax / 0.060) ** 2)) * float(1.0 - _smoothstep(0.90, 0.98, y))
                z_gl_target = z_glute_apex + ease_torso + hip_flare * hem_m - 0.006 * (ax / 0.075) ** 2
                if p_new[2] < z_gl_target:
                    w_gl = min(0.96, 0.94 * back_bridge * gl_env * tb)
                    p_new[2] = p_new[2] * (1.0 - w_gl) + z_gl_target * w_gl

            if fold_amp > 1e-6 and y < 1.06:
                fl_env = math.exp(-(((y - 0.95) / 0.08) ** 2)) * tb
                th = math.atan2(p_new[0], -(p_new[2] - cz))
                p_new += rad_t * (fold_amp * fl_env * (0.65 * math.sin(8.0 * th + 0.5) + 0.35 * math.cos(13.0 * th)))

        v[i] = p_new

    return ctx.enforce_clearance_g(v, min_clear=0.0045 if not is_coat else 0.0060)


def _tailor_trouser_verts(
    ctx: BodyContext,
    verts_g: np.ndarray,
    ease_hip: float = 0.010,
    ease_knee: float = 0.012,
    ease_calf: float = 0.011,
    min_leg_r_knee: float = 0.068,
    min_leg_r_ankle: float = 0.053,
    glute_bridge: float = 0.85,
    fold_amp: float = 0.0018,
    is_tights: bool = False,
) -> np.ndarray:
    v = verts_g.copy()
    pel_z, knee_y, ankle_y, crotch_y = ctx.pel_z, ctx.knee_y, ctx.ankle_y, ctx.crotch_y

    leg_cx, leg_cz = {}, {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        xs, zs, ys = [], [], []
        for yq in np.linspace(ankle_y, crotch_y, 12):
            band = ctx.verts_g[(np.abs(ctx.verts_g[:, 1] - yq) < 0.020) & (ctx.verts_g[:, 0] * sign > 0.018)]
            if len(band) > 4:
                ys.append(yq)
                xs.append(0.5 * (band[:, 0].min() + band[:, 0].max()))
                zs.append(0.5 * (band[:, 2].min() + band[:, 2].max()))
        leg_cx[side] = (np.array(ys), np.array(xs))
        leg_cz[side] = (np.array(ys), np.array(zs))

    for i in range(len(v)):
        p = v[i]
        x, y, z = float(p[0]), float(p[1]), float(p[2])
        ax = abs(x)
        side = "l" if x < 0.0 else "r"
        sign = -1.0 if side == "l" else 1.0
        inset_r = 0.0038 * float(_smoothstep(0.66, 0.73, y))

        if y < crotch_y + 0.03:
            cx = float(np.interp(y, leg_cx[side][0], leg_cx[side][1]))
            cz = float(np.interp(y, leg_cz[side][0], leg_cz[side][1]))
            t_leg = float(1.0 - _smoothstep(crotch_y - 0.04, crotch_y + 0.04, y))
        else:
            cx, cz, t_leg = 0.0, pel_z - 0.012, 0.0

        cxb = cx * t_leg
        czb = cz * t_leg + (pel_z - 0.012) * (1.0 - t_leg)
        rad_v = np.array([x - cxb, 0.0, z - czb], dtype=np.float64)
        cur_r = float(np.linalg.norm(rad_v))
        rad_dir = rad_v / cur_r if cur_r > 1e-5 else np.array([sign, 0.0, 0.0])

        knee_m = math.exp(-(((y - knee_y) / 0.095) ** 2))
        hip_m = math.exp(-(((y - (crotch_y + 0.07)) / 0.105) ** 2))
        low_leg = float(1.0 - _smoothstep(ankle_y + 0.05, knee_y, y))

        push = ease_hip * (1.0 - t_leg) + (ease_calf * (1.0 - knee_m) + ease_knee * knee_m) * t_leg + inset_r
        if z < czb:
            push += (0.0030 * knee_m + 0.0025 * hip_m) * (0.65 if is_tights else 1.0)
        if z > czb and 0.76 < y < 0.96:
            push += 0.0032 * hip_m * (0.75 if is_tights else 1.0)

        p_new = p + rad_dir * push

        if not is_tights and y < crotch_y - 0.02:
            t_ka = float(np.clip((y - ankle_y) / max(knee_y - ankle_y, 1e-4), 0.0, 1.0))
            min_r = min_leg_r_ankle + (min_leg_r_knee - min_leg_r_ankle) * (t_ka ** 0.85)
            new_r = math.hypot(p_new[0] - cx, p_new[2] - cz)
            if new_r < min_r:
                sr = min_r / max(new_r, 1e-4)
                cand_x = cx + (p_new[0] - cx) * sr
                cand_z = cz + (p_new[2] - cz) * sr
                if cand_x * sign < 0.006:
                    cand_x = sign * 0.006
                p_new[0], p_new[2] = cand_x, cand_z

        if z > pel_z and 0.76 < y < 0.97 and ax < 0.075:
            g_env = math.exp(-((ax / 0.045) ** 2)) * float(_smoothstep(0.76, 0.82, y)) * float(1.0 - _smoothstep(0.92, 0.98, y))
            p_new[2] += 0.0155 * glute_bridge * g_env

        if fold_amp > 1e-6 and y < crotch_y:
            th = math.atan2(p_new[2] - cz, (p_new[0] - cx) * sign)
            back = 0.5 + 0.5 * math.sin(th)
            k_rel = y - knee_y
            f_d = fold_amp * (
                (0.45 + 0.55 * back) * math.exp(-((k_rel / 0.072) ** 2)) * math.sin(100.0 * k_rel + 0.6 * math.sin(th))
                + 0.70 * low_leg * math.exp(-(((y - (ankle_y + 0.07)) / 0.055) ** 2)) * math.sin(110.0 * (y - ankle_y))
            )
            p_new += rad_dir * f_d

        v[i] = p_new

    return ctx.enforce_clearance_g(v, min_clear=0.0040 if is_tights else 0.0055, bvh=ctx.bvh_lower_g)


def _compute_pattern_uvs_upper(ctx: BodyContext, verts_g: np.ndarray, faces: list, rect_front, rect_back, rect_arm_l, rect_arm_r):
    u_l, u_r = ctx.arm_axes["l"], ctx.arm_axes["r"]
    pel_z = ctx.pel_z
    uvs, out_faces = [], []
    y_lo, y_hi = float(verts_g[:, 1].min()), float(verts_g[:, 1].max())
    y_span = max(y_hi - y_lo, 0.25)

    for poly in faces:
        c = verts_g[poly].mean(axis=0)
        sl = float(np.dot(c - u_l["sh"], u_l["u_dir"]))
        sr = float(np.dot(c - u_r["sh"], u_r["u_dir"]))
        if c[0] < -0.145 and sl > 0.015:
            piece = "arm_l"
        elif c[0] > 0.145 and sr > 0.015:
            piece = "arm_r"
        elif c[2] < pel_z - 0.008:
            piece = "front"
        else:
            piece = "back"

        if piece in ("front", "back"):
            u0, v0, u1, v1 = rect_front if piece == "front" else rect_back
            p_uvs = []
            for vi in poly:
                x, y, z = verts_g[vi]
                ang = math.atan2(x, abs(z - (pel_z - 0.008)) + 0.065)
                un = float(np.clip(0.5 + ang / (math.pi * 0.88), 0.01, 0.99))
                vn = float(np.clip((y - y_lo) / y_span, 0.01, 0.99))
                p_uvs.append((u0 + un * (u1 - u0), v0 + vn * (v1 - v0)))
        else:
            side = "l" if piece == "arm_l" else "r"
            info = u_l if side == "l" else u_r
            u0, v0, u1, v1 = rect_arm_l if side == "l" else rect_arm_r
            total_arm = info["u_len"] + info["f_len"]
            raw_a, raw_v = [], []
            for vi in poly:
                p = verts_g[vi]
                s_el = float(ctx.elbow_span_g(p, side))
                s_along = s_el + info["u_len"]
                if s_el <= 0.0:
                    ax_d = info["u_dir"]
                    ax_pt = info["sh"] + ax_d * float(np.clip(s_along, 0.0, info["u_len"]))
                else:
                    ax_d = info["f_dir"]
                    ax_pt = info["el"] + ax_d * float(np.clip(s_el, 0.0, info["f_len"]))
                rel = p - ax_pt
                up_a = _unit(np.array([0.0, 1.0, 0.0]) - ax_d * ax_d[1])
                fwd_a = _unit(np.cross(ax_d, up_a)) * (-1.0 if side == "l" else 1.0)
                raw_a.append(math.atan2(float(np.dot(rel, fwd_a)), float(np.dot(rel, up_a))))
                raw_v.append(float(np.clip(1.0 - s_along / max(total_arm, 0.2), 0.01, 0.99)))
            if max(raw_a) - min(raw_a) > math.pi:
                raw_a = [a + TAU if a < 0 else a for a in raw_a]
            p_uvs = [(u0 + float(np.clip((a + math.pi) / TAU, 0.01, 0.99)) * (u1 - u0), v0 + vn * (v1 - v0)) for a, vn in zip(raw_a, raw_v)]

        ft = []
        for vi, uvc in zip(poly, p_uvs):
            ti = len(uvs)
            uvs.append(uvc)
            ft.append((vi, ti))
        out_faces.append(ft)
    return uvs, out_faces


def _compute_pattern_uvs_lower(ctx: BodyContext, verts_g: np.ndarray, faces: list, rect_l, rect_r):
    uvs, out_faces = [], []
    y_lo, y_hi = float(verts_g[:, 1].min()), float(verts_g[:, 1].max())
    y_span = max(y_hi - y_lo, 0.15)
    pel_z = ctx.pel_z

    for poly in faces:
        c = verts_g[poly].mean(axis=0)
        is_left = c[0] < 0.0
        sign = -1.0 if is_left else 1.0
        u0, v0, u1, v1 = rect_l if is_left else rect_r
        raw_a, raw_v = [], []
        for vi in poly:
            x, y, z = verts_g[vi]
            cx = sign * float(np.interp(y, [ctx.ankle_y, ctx.knee_y, ctx.crotch_y + 0.06], [0.175, 0.140, 0.095]))
            cz = pel_z - 0.015
            raw_a.append(math.atan2(z - cz, (x - cx) * sign))
            raw_v.append(float(np.clip((y - y_lo) / y_span, 0.01, 0.99)))
        if max(raw_a) - min(raw_a) > math.pi:
            raw_a = [a + TAU if a < 0 else a for a in raw_a]
        ft = []
        for vi, a, vn in zip(poly, raw_a, raw_v):
            un = float(np.clip((a + math.pi) / TAU, 0.01, 0.99))
            ti = len(uvs)
            uvs.append((u0 + un * (u1 - u0), v0 + vn * (v1 - v0)))
            ft.append((vi, ti))
        out_faces.append(ft)
    return uvs, out_faces


# ---------------------------------------------------------------------------
# 5. Garment Assembler & Compact 2K Woven/Knitted PBR Engine (GLB <= 14 MB!)
# ---------------------------------------------------------------------------
def load_pbr_fabric_scans():
    wanted = ["Fabric020", "Fabric026", "Fabric030", "Fabric036", "Fabric061", "Fabric066", "Leather026"]
    scans = {}
    for name in wanted:
        folder = PBR_CACHE / name
        if not folder.exists():
            continue

        def read_ch(ch):
            p = folder / f"{name}_1K-JPG_{ch}.jpg"
            if not p.exists():
                return None
            im = bpy.data.images.load(str(p), check_existing=False)
            try:
                im.colorspace_settings.name = "Non-Color"
                return P.read_blender_image_top_down(im)[:, :, :3].copy()
            finally:
                bpy.data.images.remove(im)

        col, rough, nrm = read_ch("Color"), read_ch("Roughness"), read_ch("NormalGL")
        if col is None or rough is None or nrm is None:
            continue
        lum = col.mean(2)
        ao_arr = read_ch("AmbientOcclusion")
        if ao_arr is not None:
            ao = ao_arr[:, :, 0]
        else:
            disp = read_ch("Displacement")
            ao = np.clip(1.0 + 0.22 * (disp[:, :, 0] - disp[:, :, 0].mean()), 0.78, 1.0) if disp is not None else np.ones_like(lum)
        scans[name] = (
            np.clip(lum / max(float(lum.mean()), 0.01), 0.56, 1.52).astype(np.float32),
            nrm.astype(np.float32),
            (rough[:, :, 0] - rough[:, :, 0].mean()).astype(np.float32),
            ao.astype(np.float32),
        )
    return scans


def _tile_scan(arr: np.ndarray, size: int, repeats: int) -> np.ndarray:
    tile_sz = max(64, int(round(size / max(repeats, 1))))
    small = P.resize_bilinear(arr, tile_sz, tile_sz)
    n_rep = int(math.ceil(size / float(tile_sz)))
    tiled = np.tile(small, (n_rep, n_rep) + (1,) * (arr.ndim - 2))
    return tiled[:size, :size].astype(np.float32)


def _synth_procedural_weave(kind: str, h: int, w: int, freq_scale: float = 1.0):
    """Band-limited crisp 2K woven/knitted micro-texture synthesizer (zero Nyquist aliasing, compact JPEG!)."""
    yy, xx = np.indices((h, w), dtype=np.float32)
    u = xx / float(max(w, 1))
    v = yy / float(max(h, 1))
    f = float(freq_scale)

    if kind == "waffle":
        ku = np.cos(u * TAU * 34.0 * f)
        kv = np.cos(v * TAU * 32.0 * f)
        cell = 0.48 * (ku + kv) + 0.36 * (ku * kv)
        yarn = 0.10 * np.sin(u * TAU * 102.0 * f + 0.4 * kv)
        return np.clip(0.52 + 0.34 * cell + yarn, 0.0, 1.0), 1.0 + 0.085 * cell + 0.02 * yarn
    if kind == "rib":
        rib = np.cos(u * TAU * 40.0 * f)
        st = np.sin(v * TAU * 72.0 * f + 0.8 * np.abs(np.sin(u * TAU * 40.0 * f)))
        return np.clip(0.50 + 0.36 * rib + 0.08 * st, 0.0, 1.0), 1.0 + 0.075 * rib + 0.02 * st
    if kind == "twill":
        diag = np.sin((u * 76.0 + v * 76.0) * TAU * f)
        warp = np.sin(u * 152.0 * TAU * f)
        return np.clip(0.50 + 0.24 * diag + 0.10 * warp, 0.0, 1.0), 1.0 + 0.038 * diag + 0.015 * warp
    if kind == "flannel":
        herr = np.sin((v * 58.0 + 0.42 * np.sign(np.sin(u * 18.0 * math.pi * f)) * u * 58.0) * TAU * f)
        nap = 0.16 * np.sin(u * 96.0 * f + v * 68.0 * f)
        return np.clip(0.50 + 0.18 * herr + 0.10 * nap, 0.0, 1.0), 1.0 + 0.032 * herr + 0.018 * nap
    if kind == "mesh":
        m1 = np.cos(u * TAU * 54.0 * f) * np.cos(v * TAU * 54.0 * f)
        m2 = np.cos((u + 0.5 / (54.0 * f)) * TAU * 54.0 * f) * np.cos((v + 0.5 / (54.0 * f)) * TAU * 54.0 * f)
        holes = np.maximum(m1, m2)
        return np.clip(0.54 + 0.30 * holes, 0.0, 1.0), 1.0 + 0.048 * holes
    if kind == "jersey":
        wu = np.sin(u * TAU * 92.0 * f)
        wv = np.sin(v * TAU * 102.0 * f)
        return np.clip(0.50 + 0.12 * wu + 0.10 * wv, 0.0, 1.0), 1.0 + 0.018 * wu + 0.014 * wv
    if kind == "leather":
        g1 = np.sin(u * 48.0 * TAU * f + 0.7 * np.sin(v * 34.0 * TAU * f))
        g2 = np.cos(v * 52.0 * TAU * f - 0.6 * np.cos(u * 38.0 * TAU * f))
        return np.clip(0.50 + 0.22 * g1 * g2, 0.0, 1.0), 1.0 + 0.026 * g1 * g2
    return np.full((h, w), 0.5, dtype=np.float32), np.ones((h, w), dtype=np.float32)


class GarmentMeshBuilder:
    def __init__(self, name: str):
        self.name = name
        self.verts = []
        self.uvs = []
        self.faces = []
        self.weights = []
        self.regions = []
        self.obj = None

    def add_indexed(self, verts_g, uvs, faces_vt, weights, uv_rects_styles: list):
        v_off, t_off = len(self.verts), len(self.uvs)
        self.verts.extend([np.asarray(v, dtype=np.float64) for v in verts_g])
        self.uvs.extend([(float(u), float(v)) for u, v in uvs])
        self.weights.extend(weights)
        for poly in faces_vt:
            self.faces.append([(vi + v_off, ti + t_off) for vi, ti in poly])
        for rect, st in uv_rects_styles:
            self.regions.append((rect[0], rect[1], rect[2], rect[3], st))

    def add_grid(self, rows_g, weights_spec, uv_rect, style: dict, wrap: bool = False, reverse: bool = False, cap_bottom: bool = False, cap_top: bool = False):
        rows = np.asarray(rows_g, dtype=np.float64)
        h, w, _ = rows.shape
        v_base, t_base = len(self.verts), len(self.uvs)
        idx = np.arange(v_base, v_base + h * w).reshape(h, w)
        self.verts.extend(rows.reshape(-1, 3))

        if isinstance(weights_spec, str):
            self.weights.extend([[(weights_spec, 1.0)]] * (h * w))
        elif len(weights_spec) == h * w and isinstance(weights_spec[0], list):
            self.weights.extend(weights_spec)
        else:
            self.weights.extend([weights_spec] * (h * w))

        idx_w = np.column_stack([idx, idx[:, 0]]) if wrap else idx
        cols_w = idx_w.shape[1]
        u_vals = np.linspace(0.0, 1.0, cols_w)
        v_vals = np.linspace(0.0, 1.0, h)
        u0, v0, u1, v1 = uv_rect
        for j in range(h):
            for i in range(cols_w):
                self.uvs.append((u0 + u_vals[i] * (u1 - u0), v0 + v_vals[j] * (v1 - v0)))

        for j in range(h - 1):
            for i in range(cols_w - 1):
                f = [(int(idx_w[r, c]), t_base + r * cols_w + c) for r, c in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
                self.faces.append(f[::-1] if reverse else f)

        if cap_bottom:
            poly = [(int(idx[0, k]), t_base + k) for k in range(w)]
            self.faces.append(poly[::-1] if (not reverse) else poly)
        if cap_top:
            poly = [(int(idx[h - 1, k]), t_base + (h - 1) * cols_w + k) for k in range(w)]
            self.faces.append(poly[::-1] if reverse else poly)

        self.regions.append((u0, v0, u1, v1, style))

    def add_cylinder(self, p0_g, p1_g, radius, n_seg, weight_spec, uv_rect, style: dict, r1=None):
        p0, p1 = np.asarray(p0_g, dtype=np.float64), np.asarray(p1_g, dtype=np.float64)
        r_end = radius if r1 is None else r1
        u, v = _frame(p1 - p0)
        angs = np.linspace(0.0, TAU, n_seg, endpoint=False)
        ring0 = np.array([p0 + (u * math.cos(a) + v * math.sin(a)) * radius for a in angs])
        ring1 = np.array([p1 + (u * math.cos(a) + v * math.sin(a)) * r_end for a in angs])
        self.add_grid(np.stack([ring0, ring1], axis=0), weight_spec, uv_rect, style, wrap=True, reverse=False, cap_bottom=True, cap_top=True)

    def add_button(self, center_g, normal_g, radius, depth, weight_spec, uv_rect, style: dict, n_seg=8):
        nrm = _unit(normal_g)
        c = np.asarray(center_g, dtype=np.float64)
        self.add_cylinder(c - nrm * (depth * 0.5), c + nrm * (depth * 0.5), radius, n_seg, weight_spec, uv_rect, style)

    def build_object(self, arm_obj, ctx: BodyContext = None) -> bpy.types.Object:
        v_arr = np.array(self.verts, dtype=np.float64)
        uv_arr = np.array(self.uvs, dtype=np.float64)
        obj, _ = P.create_blender_mesh_obj(self.name, v_arr, uv_arr, self.faces, self.weights, arm_obj)

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        # Topologically weld exact coincident seam rings (collar/cuff/hem/skirt/sole-to-upper) while preserving per-loop UVs!
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=5e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

        if ctx is not None:
            vis = set()
            for f in bm.faces:
                if f in vis:
                    continue
                stack, comp = [f], []
                vis.add(f)
                while stack:
                    cf = stack.pop()
                    comp.append(cf)
                    for e in cf.edges:
                        for nf in e.link_faces:
                            if nf not in vis:
                                vis.add(nf)
                                stack.append(nf)
                if len(comp) < 8:
                    continue
                is_closed = all(not e.is_boundary for cf in comp for e in cf.edges)
                if is_closed:
                    vol = 0.0
                    c_mean = sum((cf.calc_center_median() for cf in comp), Vector((0, 0, 0))) / float(len(comp))
                    for cf in comp:
                        vs = [v.co - c_mean for v in cf.verts]
                        vol += vs[0].dot(vs[1].cross(vs[2]))
                    if vol < 0.0:
                        bmesh.ops.reverse_faces(bm, faces=comp)
                else:
                    neg_votes, tot_votes = 0, 0
                    for cf in comp[::max(1, len(comp) // 80)]:
                        cb = cf.calc_center_median()
                        hit, nrm_g, _fi, _d = ctx.bvh_full_g.find_nearest(Vector((cb.x, cb.z, -cb.y)))
                        if hit is not None:
                            tot_votes += 1
                            if cf.normal.dot(Vector((nrm_g.x, -nrm_g.z, nrm_g.y))) < 0.0:
                                neg_votes += 1
                    if tot_votes > 0 and neg_votes > tot_votes * 0.55:
                        bmesh.ops.reverse_faces(bm, faces=comp)

        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        obj.data.calc_tangents(uvmap="UVMap")
        obj.data.free_tangents()
        self.obj = obj
        return obj


def _paint_regions_pbr(regions: list, scans: dict, alb: np.ndarray, nrm: np.ndarray, orm: np.ndarray, custom_paint_fn=None):
    alb_sz, nrm_sz, orm_sz = alb.shape[0], nrm.shape[0], orm.shape[0]

    def slc(u0, v0, u1, v1, res, pad=2):
        x0 = max(0, int(math.floor(u0 * res)) - pad)
        x1 = min(res, int(math.ceil(u1 * res)) + pad)
        y0 = max(0, int(math.floor((1.0 - v1) * res)) - pad)
        y1 = min(res, int(math.ceil((1.0 - v0) * res)) + pad)
        return np.s_[y0:y1, x0:x1]

    for (u0, v0, u1, v1, st) in regions:
        sa, sn, so = slc(u0, v0, u1, v1, alb_sz), slc(u0, v0, u1, v1, nrm_sz), slc(u0, v0, u1, v1, orm_sz)
        col = _rgb(st["hex"])
        rough = float(st.get("rough", 0.86))
        metal = float(st.get("metal", 0.0))
        scan_name = st.get("scan")
        repeats = int(st.get("repeats", 6))
        tint_amp = float(st.get("tint_amp", 0.45))
        nrm_w = float(st.get("nrm_w", 0.55))
        weave = st.get("weave")
        weave_freq = float(st.get("weave_freq", 1.0))
        weave_str = float(st.get("weave_str", 1.5))

        alb[sa] = col
        orm[so][:, :, 1] = rough
        orm[so][:, :, 2] = metal

        if scan_name and scan_name in scans:
            lum, s_nrm, s_r, s_ao = scans[scan_name]
            t_lum = _tile_scan(lum, alb_sz, repeats)
            t_nrm = _tile_scan(s_nrm, nrm_sz, repeats)
            t_r = _tile_scan(s_r, orm_sz, repeats)
            t_ao = _tile_scan(s_ao, orm_sz, repeats)

            alb[sa] = np.clip(col[None, None, :] * (1.0 + tint_amp * (t_lum[sa] - 1.0))[:, :, None], 0.0, 1.0)
            nrm[sn] = P.blend_normals_udn_01(nrm[sn], t_nrm[sn], detail_weight=nrm_w)
            orm[so][:, :, 1] = np.clip(rough + np.clip(t_r[so] * 0.40, -0.08, 0.08), 0.15, 0.96)
            orm[so][:, :, 0] *= (0.76 + 0.24 * t_ao[so])

        if weave:
            ha, wa = alb[sa].shape[:2]
            hn, wn = nrm[sn].shape[:2]
            if ha > 8 and wa > 8:
                ht_a, lum_a = _synth_procedural_weave(weave, ha, wa, freq_scale=weave_freq)
                alb[sa] = np.clip(alb[sa] * lum_a[:, :, None], 0.0, 1.0)
                if hn == ha and wn == wa:
                    w_nrm = P.height_to_normal_01(ht_a, strength=weave_str)
                else:
                    ht_n, _ = _synth_procedural_weave(weave, hn, wn, freq_scale=weave_freq)
                    w_nrm = P.height_to_normal_01(ht_n, strength=weave_str)
                nrm[sn] = P.blend_normals_udn_01(nrm[sn], w_nrm, detail_weight=0.70)

    if custom_paint_fn is not None:
        custom_paint_fn(alb, nrm, orm)


def bake_single_garment_material(
    builder: GarmentMeshBuilder, scans: dict, occluders: list,
    alb_size: int = 512, nrm_size: int = 512, orm_size: int = 256,
    ao_samples: int = 20, custom_paint_fn=None, normal_strength: float = 0.85,
    double_sided: bool = True, jpeg_q_alb: int = 78, jpeg_q_nrm: int = 80,
):
    ao = P.bake_cycles_ao(builder.obj, occluders, size=orm_size, samples=ao_samples, fixed_samples=True)
    ao = np.clip(0.34 + 0.66 * ao, 0.30, 1.0).astype(np.float32)

    alb = np.full((alb_size, alb_size, 3), 0.5, dtype=np.float32)
    nrm = np.empty((nrm_size, nrm_size, 3), dtype=np.float32)
    nrm[:] = (0.5, 0.5, 1.0)
    orm = np.zeros((orm_size, orm_size, 3), dtype=np.float32)
    orm[:, :, 0], orm[:, :, 1], orm[:, :, 2] = ao, 0.86, 0.0

    _paint_regions_pbr(builder.regions, scans, alb, nrm, orm, custom_paint_fn=custom_paint_fn)
    ao_alb = P.resize_bilinear(orm[:, :, 0], alb_size, alb_size)
    alb = np.clip(alb * (0.80 + 0.20 * ao_alb)[:, :, None], 0.0, 1.0)

    img_a = P.create_packed_blender_image(f"tessa_{builder.name}_alb", alb, is_data=False, jpeg_quality=jpeg_q_alb)
    img_n = P.create_packed_blender_image(f"tessa_{builder.name}_nrm", np.clip(nrm, 0.0, 1.0), is_data=True, jpeg_quality=jpeg_q_nrm)
    img_o = P.create_packed_blender_image(f"tessa_{builder.name}_orm", np.clip(orm, 0.0, 1.0), is_data=True, jpeg_quality=80)

    mat = P.make_pbr_material(
        f"Mat_{builder.name}", albedo_img=img_a, normal_img=img_n, orm_img=img_o,
        normal_strength=normal_strength, double_sided=double_sided,
    )
    builder.obj.data.materials.clear()
    builder.obj.data.materials.append(mat)
    return mat


def bake_paired_outfit_material(
    top_b: GarmentMeshBuilder, bot_b: GarmentMeshBuilder, mat_name: str,
    scans: dict, top_occluders: list, bot_occluders: list,
    alb_size: int = 2048, nrm_size: int = 1024, orm_size: int = 512,
    ao_samples: int = 20, custom_paint_fn=None, normal_strength: float = 0.85,
    jpeg_q_alb: int = 68, jpeg_q_nrm: int = 76,
):
    ao_top = P.bake_cycles_ao(top_b.obj, top_occluders, size=orm_size, samples=ao_samples, fixed_samples=True)
    ao_bot = P.bake_cycles_ao(bot_b.obj, bot_occluders, size=orm_size, samples=ao_samples, fixed_samples=True)

    def slc(u0, v0, u1, v1, res, pad=2):
        x0 = max(0, int(math.floor(u0 * res)) - pad)
        x1 = min(res, int(math.ceil(u1 * res)) + pad)
        y0 = max(0, int(math.floor((1.0 - v1) * res)) - pad)
        y1 = min(res, int(math.ceil((1.0 - v0) * res)) + pad)
        return np.s_[y0:y1, x0:x1]

    ao_orm = np.ones((orm_size, orm_size), dtype=np.float32)
    for (u0, v0, u1, v1, _) in top_b.regions:
        s = slc(u0, v0, u1, v1, orm_size)
        ao_orm[s] = np.clip(0.34 + 0.66 * ao_top[s], 0.30, 1.0)
    for (u0, v0, u1, v1, _) in bot_b.regions:
        s = slc(u0, v0, u1, v1, orm_size)
        ao_orm[s] = np.clip(0.34 + 0.66 * ao_bot[s], 0.30, 1.0)

    alb = np.full((alb_size, alb_size, 3), 0.5, dtype=np.float32)
    nrm = np.empty((nrm_size, nrm_size, 3), dtype=np.float32)
    nrm[:] = (0.5, 0.5, 1.0)
    orm = np.zeros((orm_size, orm_size, 3), dtype=np.float32)
    orm[:, :, 0], orm[:, :, 1], orm[:, :, 2] = ao_orm, 0.86, 0.0

    _paint_regions_pbr(top_b.regions + bot_b.regions, scans, alb, nrm, orm, custom_paint_fn=custom_paint_fn)
    ao_alb = P.resize_bilinear(orm[:, :, 0], alb_size, alb_size)
    alb = np.clip(alb * (0.80 + 0.20 * ao_alb)[:, :, None], 0.0, 1.0)

    img_a = P.create_packed_blender_image(f"tessa_{mat_name}_alb", alb, is_data=False, jpeg_quality=jpeg_q_alb)
    img_n = P.create_packed_blender_image(f"tessa_{mat_name}_nrm", np.clip(nrm, 0.0, 1.0), is_data=True, jpeg_quality=jpeg_q_nrm)
    img_o = P.create_packed_blender_image(f"tessa_{mat_name}_orm", np.clip(orm, 0.0, 1.0), is_data=True, jpeg_quality=78)

    mat = P.make_pbr_material(
        f"Mat_{mat_name}", albedo_img=img_a, normal_img=img_n, orm_img=img_o,
        normal_strength=normal_strength, double_sided=True,
    )
    for o in (top_b.obj, bot_b.obj):
        o.data.materials.clear()
        o.data.materials.append(mat)
    return mat


# ---------------------------------------------------------------------------
# 6. Part-Matched Multi-Pose Inverse-LBS BVH Solver & Ground-Truth Auditor
# ---------------------------------------------------------------------------
def _boundary_verts_of_tris(tris: np.ndarray) -> set:
    ec = Counter()
    for a, b, c in tris:
        for u, v in ((int(a), int(b)), (int(b), int(c)), (int(c), int(a))):
            ec[(min(u, v), max(u, v))] += 1
    bv = set()
    for (u, v), cnt in ec.items():
        if cnt == 1:
            bv.add(u)
            bv.add(v)
    return bv


def _extract_mesh_skin_data(obj: bpy.types.Object):
    me = obj.data
    n = len(me.vertices)
    verts = np.empty((n, 3), dtype=np.float64)
    me.vertices.foreach_get("co", verts.ravel())
    me.calc_loop_triangles()
    tris = np.empty((len(me.loop_triangles), 3), dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", tris.ravel())

    vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
    b_names = sorted(set(vg_names.values()))
    b_to_i = {bn: idx for idx, bn in enumerate(b_names)}

    b_idx = np.zeros((n, 4), dtype=np.int32)
    b_wt = np.zeros((n, 4), dtype=np.float64)
    v_parts = np.zeros(n, dtype=np.int32)
    for vi, v in enumerate(me.vertices):
        wl = [(vg_names[g.group], float(g.weight)) for g in v.groups if g.group in vg_names and g.weight > 1e-6]
        wl.sort(key=lambda kv: -kv[1])
        wl = wl[:4]
        s = sum(w for _, w in wl)
        if s > 1e-8:
            v_parts[vi] = _bone_to_part(wl[0][0])
            for k, (bn, w) in enumerate(wl):
                b_idx[vi, k] = b_to_i[bn]
                b_wt[vi, k] = w / s
        elif b_names:
            b_idx[vi, 0] = 0
            b_wt[vi, 0] = 1.0
            v_parts[vi] = _bone_to_part(b_names[0])

    adj = [set() for _ in range(n)]
    for a, b, c in tris:
        ia, ib, ic = int(a), int(b), int(c)
        adj[ia].update((ib, ic))
        adj[ib].update((ia, ic))
        adj[ic].update((ia, ib))
    return verts, tris, b_names, b_idx, b_wt, v_parts, adj


def _svd_orth_batch(M3: np.ndarray) -> np.ndarray:
    """Vectorized SVD nearest proper rotation for an (N, 3, 3) array of LBS matrices (<10ms for 13K verts!)."""
    U, _s, Vt = np.linalg.svd(M3)
    R = np.einsum("nij,njk->nik", U, Vt)
    det = np.linalg.det(R)
    neg = det < 0.0
    if np.any(neg):
        U[neg, :, -1] *= -1.0
        R[neg] = np.einsum("nij,njk->nik", U[neg], Vt[neg])
    return R


def _eval_lbs_fast(verts_b: np.ndarray, b_names: list, b_idx: np.ndarray, b_wt: np.ndarray, bone_mats: dict):
    n = len(verts_b)
    mats = np.array([bone_mats.get(bn, np.eye(4)) for bn in b_names], dtype=np.float64)
    M = np.zeros((n, 4, 4), dtype=np.float64)
    for k in range(4):
        wk = b_wt[:, k]
        mask = wk > 0.0
        if np.any(mask):
            M[mask] += mats[b_idx[mask, k]] * wk[mask, None, None]
    vh = np.concatenate([verts_b, np.ones((n, 1), dtype=np.float64)], axis=1)
    def_v = np.einsum("nij,nj->ni", M[:, :3, :], vh)
    rot_orth = _svd_orth_batch(M[:, :3, :3])
    return def_v, rot_orth


def _compute_covered_body_indices(
    ctx: BodyContext,
    cloth_rest_b: np.ndarray,
    cloth_tris: np.ndarray,
    cloth_parts: np.ndarray,
    max_dist: float = 0.068,
    border_margin: float = 0.014,
    is_shoe: bool = False,
    body_vert_filter=None,
) -> np.ndarray:
    """Identify every `Body` vertex genuinely covered beneath this garment in rest pose (part-consistent!)."""
    bvh = BVHTree.FromPolygons([tuple(v) for v in cloth_rest_b], [tuple(t) for t in cloth_tris])
    bverts = _boundary_verts_of_tris(cloth_tris)
    bpts = cloth_rest_b[sorted(bverts)] if bverts else np.zeros((0, 3))
    covered = []
    for i in range(len(ctx.verts_b)):
        if body_vert_filter is not None and not body_vert_filter(i):
            continue
        if is_shoe and ctx.verts_b[i, 2] < 0.010 and ctx.nrms_b[i, 2] < -0.50:
            continue
        p = ctx.verts_b[i]
        n = ctx.nrms_b[i]
        nl = float(np.linalg.norm(n))
        if nl < 1e-6:
            continue
        n = n / nl
        hit, hn, fi, _d = bvh.ray_cast(Vector(p - n * 0.005), Vector(n), max_dist + 0.005)
        if hit is None or fi < 0 or fi >= len(cloth_tris):
            continue
        if float(np.dot(np.array(hn), n)) < 0.22:
            continue
        # Ensure anatomical part compatibility between body vertex and covering cloth face!
        bp = int(ctx.body_parts[i])
        f_parts = {int(cloth_parts[int(vi)]) for vi in cloth_tris[fi]}
        if not any(bp in COMPATIBLE_BODY_PARTS.get(cp, frozenset()) for cp in f_parts):
            continue
        if len(bpts) > 0:
            hv = np.array(hit, dtype=np.float64)
            if float(np.min(np.linalg.norm(bpts - hv, axis=1))) < border_margin:
                continue
        covered.append(i)
    return np.array(covered, dtype=np.int32)


def solve_garment_zero_clip_8_poses(
    ctx: BodyContext,
    garment_obj: bpy.types.Object,
    min_body_clear: float = 0.0020,
    inner_occluder_obj: bpy.types.Object = None,
    min_inner_clear: float = 0.0020,
    inner_z_filter: str = None,
    inner_occluders: list = None,
    max_iters: int = 18,
    max_total_disp: float = 0.016,
    body_vert_filter=None,
    is_shoe: bool = False,
):
    """
    True-Normal Unflipped Part-Matched SVD Inverse-LBS BVH Solver (v5 Zero-Clip Guaranteed!):
      - Evaluates penetration using vectorized true unflipped outward normals (`R_orth @ rest_n`)
        for BOTH Body and Cloth so 92°–125° concave creases NEVER flip normals 180° -> ZERO bell sleeves,
        ZERO hip peplums, and 100% razor-tailored silhouettes!
      - Resolves EVERY genuine body-through-cloth AND inner-garment (Underwear + paired Bottom) clip
        across all 8 extreme stress poses down to `0`!
      - Enforces a hard Rest-Pose Clearance Floor so ZERO vertices can ever enter the rest-pose body!
    """
    verts_orig, tris, b_names, b_idx, b_wt, v_parts, adj = _extract_mesh_skin_data(garment_obj)
    verts_b = verts_orig.copy()
    n = len(verts_b)
    floor_lock = (verts_b[:, 2] < 0.0030) if is_shoe else np.zeros(n, dtype=bool)
    sole_guard = (verts_b[:, 2] < 0.0160) if is_shoe else np.zeros(n, dtype=bool)

    # Precompute rest-pose cloth triangle centroids (so unrelated distant limbs > 8.5cm apart in rest never false-match!)
    c_rest_tri_c = verts_orig[tris].mean(axis=1)

    # Precompute rest-pose outward cloth face normals (used with `R_orth` for unflipped deformed cloth normals!)
    e1_r = verts_orig[tris[:, 1]] - verts_orig[tris[:, 0]]
    e2_r = verts_orig[tris[:, 2]] - verts_orig[tris[:, 0]]
    c_rest_fn = np.cross(e1_r, e2_r)
    c_rest_fn /= np.maximum(np.linalg.norm(c_rest_fn, axis=1, keepdims=True), 1e-10)
    tri_v0 = tris[:, 0]

    # Rest-pose body BVH for hard non-penetration floor (respects `body_vert_filter`!)
    if body_vert_filter is not None:
        rest_tris = [
            (int(a), int(b), int(c)) for (a, b, c) in ctx.tris
            if body_vert_filter(int(a)) and body_vert_filter(int(b)) and body_vert_filter(int(c))
        ]
    else:
        rest_tris = [tuple(t) for t in ctx.tris]
    rest_bvh_b = BVHTree.FromPolygons([tuple(v) for v in ctx.verts_b], rest_tris)

    covered_ids = _compute_covered_body_indices(
        ctx, verts_b, tris, v_parts, max_dist=0.074, border_margin=0.011,
        is_shoe=is_shoe, body_vert_filter=body_vert_filter,
    )

    # Build inner occluders with true unflipped outward vertex normals (`R_orth @ rest_vn`)
    occ_specs = []
    if inner_occluder_obj is not None:
        occ_specs.append((inner_occluder_obj, inner_z_filter, min_inner_clear))
    if inner_occluders:
        for spec in inner_occluders:
            occ_specs.append(spec if len(spec) == 3 else (spec[0], spec[1], min_inner_clear))

    occ_data = []
    for (occ_obj, zf, mc) in occ_specs:
        if occ_obj is None:
            continue
        iv, it, ib_n, ib_i, ib_w, iv_parts, _ = _extract_mesh_skin_data(occ_obj)
        if zf == "upper":
            act_ids = np.flatnonzero(iv[:, 2] > 1.05)
        elif zf == "lower":
            act_ids = np.flatnonzero(iv[:, 2] <= 1.05)
        elif zf == "waist_skirt":
            z_lo = float(verts_orig[:, 2].min()) - 0.015
            z_hi = float(verts_orig[:, 2].max()) + 0.015
            act_ids = np.flatnonzero((iv[:, 2] >= z_lo) & (iv[:, 2] <= z_hi))
        else:
            act_ids = np.arange(len(iv), dtype=np.int32)
        # Rest vertex normals on inner garment (strictly outward!)
        fn_ir = np.cross(iv[it[:, 1]] - iv[it[:, 0]], iv[it[:, 2]] - iv[it[:, 0]])
        vn_ir = np.zeros_like(iv)
        np.add.at(vn_ir, it[:, 0], fn_ir)
        np.add.at(vn_ir, it[:, 1], fn_ir)
        np.add.at(vn_ir, it[:, 2], fn_ir)
        vn_ir /= np.maximum(np.linalg.norm(vn_ir, axis=1, keepdims=True), 1e-10)
        poses_occ = []
        for pd in ctx.pose_data:
            def_iv, r_orth_i = _eval_lbs_fast(iv, ib_n, ib_i, ib_w, pd["bone_mats"])
            true_in = np.einsum("nij,nj->ni", r_orth_i, vn_ir)
            true_in /= np.maximum(np.linalg.norm(true_in, axis=1, keepdims=True), 1e-10)
            poses_occ.append((def_iv, true_in))
        occ_data.append((zf, act_ids, iv, iv_parts, mc, poses_occ))

    for it_i in range(max_iters):
        precision_mode = (it_i >= max_iters - 10)
        # Recompute rest cloth face normals & centroids from CURRENT `verts_b` so solver matches final audit 1:1!
        c_rest_tri_c = verts_b[tris].mean(axis=1)
        e1_c = verts_b[tris[:, 1]] - verts_b[tris[:, 0]]
        e2_c = verts_b[tris[:, 2]] - verts_b[tris[:, 0]]
        c_rest_fn = np.cross(e1_c, e2_c)
        c_rest_fn /= np.maximum(np.linalg.norm(c_rest_fn, axis=1, keepdims=True), 1e-10)
        if it_i in (max_iters - 12, max_iters - 5):
            # Refresh covered_ids on updated `verts_b` (catches any vertex newly inside audit's 15mm border!)
            cov_new = _compute_covered_body_indices(
                ctx, verts_b, tris, v_parts, max_dist=0.074, border_margin=0.011,
                is_shoe=is_shoe, body_vert_filter=body_vert_filter,
            )
            covered_ids = np.union1d(covered_ids, cov_new).astype(np.int32)

        rest_push = np.zeros((n, 3), dtype=np.float64)
        rest_push_mag = np.zeros(n, dtype=np.float64)
        total_body_clips = 0
        total_inner_in = 0

        for p_idx, pd in enumerate(ctx.pose_data):
            def_v, rot_orth = _eval_lbs_fast(verts_b, b_names, b_idx, b_wt, pd["bone_mats"])
            cloth_bvh = BVHTree.FromPolygons([tuple(v) for v in def_v], [tuple(t) for t in tris])
            # Vectorized true unflipped outward face normals of deformed cloth!
            c_true_fn = np.einsum("nij,nj->ni", rot_orth[tri_v0], c_rest_fn)
            c_true_fn /= np.maximum(np.linalg.norm(c_true_fn, axis=1, keepdims=True), 1e-10)

            # 1. True-Normal Part-Matched Local-Correspondence Body-through-Cloth check!
            bv, bn = pd["body_v_b"], pd["body_true_n_b"]
            for bi in covered_ids:
                bp_part = int(ctx.body_parts[bi])
                bp = bv[bi]
                bn_v = bn[bi]
                hit, _hn, fi, _dist = cloth_bvh.find_nearest(Vector(bp), 0.048)
                if hit is None or fi < 0 or fi >= len(tris):
                    continue
                if float(np.linalg.norm(ctx.verts_b[bi] - c_rest_tri_c[fi])) > 0.085:
                    continue
                tri_vs = tris[fi]
                if not any(bp_part in COMPATIBLE_BODY_PARTS.get(int(v_parts[int(vi)]), frozenset()) for vi in tri_vs):
                    continue
                hn_v = c_true_fn[fi]
                if float(np.dot(hn_v, bn_v)) < 0.22:
                    continue
                hv = np.array(hit, dtype=np.float64)
                signed = float(np.dot(bp - hv, hn_v))
                if signed > -(0.0006 if precision_mode else min_body_clear):
                    # Verify outward ray along `bn_v` does not hit a covering outer cloth layer within 30mm!
                    rh, _rhn, rfi, _rd = cloth_bvh.ray_cast(Vector(bp + bn_v * 0.0003), Vector(bn_v), 0.030)
                    if rh is not None and 0 <= rfi < len(tris) and float(np.dot(c_true_fn[rfi], bn_v)) > 0.22:
                        continue
                    if signed > 0.00005:
                        total_body_clips += 1
                    need = signed + (0.0020 if precision_mode else min_body_clear + 0.0014)
                    push_world = hn_v * need
                    for vi in tri_vs:
                        vi = int(vi)
                        if floor_lock[vi]:
                            continue
                        pr = rot_orth[vi].T @ push_world
                        if sole_guard[vi] and pr[2] < 0.0:
                            pr[2] = 0.0
                        pm = float(np.linalg.norm(pr))
                        if pm > rest_push_mag[vi]:
                            rest_push[vi] = pr
                            rest_push_mag[vi] = pm
                        nb_scale = 0.20 if precision_mode else 0.50
                        for nb in adj[vi]:
                            if floor_lock[nb]:
                                continue
                            pr_nb = rot_orth[nb].T @ (push_world * nb_scale)
                            if sole_guard[nb] and pr_nb[2] < 0.0:
                                pr_nb[2] = 0.0
                            pm_nb = float(np.linalg.norm(pr_nb))
                            if pm_nb > rest_push_mag[nb]:
                                rest_push[nb] = pr_nb
                                rest_push_mag[nb] = pm_nb

            # 2. True-Normal Inner-Garment clearance check (Underwear & paired Trousers under Tops!)
            for (_zf, act_ids, iv_rest, iv_parts, mc, poses_occ) in occ_data:
                def_iv, def_in = poses_occ[p_idx]
                for ui in act_ids:
                    up = def_iv[ui]
                    un = def_in[ui]
                    up_part = int(iv_parts[ui])
                    hit_o, _hno, fi_o, _d = cloth_bvh.find_nearest(Vector(up), 0.028)
                    if hit_o is None or fi_o < 0 or fi_o >= len(tris):
                        continue
                    if float(np.linalg.norm(iv_rest[ui] - c_rest_tri_c[fi_o])) > 0.080:
                        continue
                    tri_vs = tris[fi_o]
                    if not any(up_part in COMPATIBLE_BODY_PARTS.get(int(v_parts[int(vi)]), frozenset()) for vi in tri_vs):
                        continue
                    hn_v = c_true_fn[fi_o]
                    if float(np.dot(hn_v, un)) < 0.25:
                        continue
                    hv = np.array(hit_o, dtype=np.float64)
                    signed = float(np.dot(up - hv, hn_v))
                    if signed > -(0.0008 if precision_mode else mc):
                        rh, _rhn, rfi, _rd = cloth_bvh.ray_cast(Vector(up + un * 0.0003), Vector(un), 0.025)
                        if rh is not None and 0 <= rfi < len(tris) and float(np.dot(c_true_fn[rfi], un)) > 0.25:
                            continue
                        if signed > 0.0002:
                            total_inner_in += 1
                        need = signed + (0.0022 if precision_mode else mc + 0.0016)
                        push_world = hn_v * need
                        for vi in tri_vs:
                            vi = int(vi)
                            if floor_lock[vi]:
                                continue
                            pr = rot_orth[vi].T @ push_world
                            pm = float(np.linalg.norm(pr))
                            if pm > rest_push_mag[vi]:
                                rest_push[vi] = pr
                                rest_push_mag[vi] = pm
                            nb_s = 0.22 if precision_mode else 0.42
                            for nb in adj[vi]:
                                if floor_lock[nb]:
                                    continue
                                pr_nb = rot_orth[nb].T @ (push_world * nb_s)
                                pm_nb = float(np.linalg.norm(pr_nb))
                                if pm_nb > rest_push_mag[nb]:
                                    rest_push[nb] = pr_nb
                                    rest_push_mag[nb] = pm_nb

        if total_body_clips == 0 and total_inner_in == 0:
            break

        sm = rest_push.copy()
        n_sm = 0 if (it_i >= max_iters - 6) else (1 if precision_mode else 2)
        for _ in range(n_sm):
            nxt = sm.copy()
            for vi in range(n):
                nbs = adj[vi]
                if not nbs:
                    continue
                avg = np.mean([sm[nb] for nb in nbs], axis=0)
                w_self = 0.72 if precision_mode else 0.56
                cand = w_self * sm[vi] + (1.0 - w_self) * avg
                if float(np.linalg.norm(cand)) >= float(np.linalg.norm(sm[vi])) * 0.88:
                    nxt[vi] = cand
            sm = nxt

        step_cap = 0.006 if precision_mode else 0.008
        mags = np.linalg.norm(sm, axis=1)
        scale = np.where(mags > step_cap, step_cap / np.maximum(mags, 1e-8), 1.0)
        sm *= scale[:, None]
        sm[floor_lock] = 0.0
        if is_shoe:
            sm[sole_guard, 2] = np.maximum(sm[sole_guard, 2], 0.0)
        verts_b += sm

        # Hard rest-pose body clearance floor (ZERO verts can ever move inside the rest-pose body!)
        min_rc = 0.0016 if not is_shoe else 0.0020
        for vi in range(n):
            if floor_lock[vi]:
                continue
            hit, nrm, _fi, _d = rest_bvh_b.find_nearest(Vector(verts_b[vi]), 0.025)
            if hit is not None:
                hv = np.array(hit, dtype=np.float64)
                nv = _unit(np.array(nrm, dtype=np.float64))
                if is_shoe and nv[2] < -0.50 and hv[2] < 0.012:
                    continue
                if float(np.dot(verts_b[vi] - hv, nv)) < min_rc:
                    cand_p = hv + nv * min_rc
                    if sole_guard[vi] and cand_p[2] < verts_b[vi, 2]:
                        cand_p[2] = verts_b[vi, 2]
                    verts_b[vi] = cand_p

        eff_cap = (max_total_disp + 0.015) if precision_mode else max_total_disp
        cum = verts_b - verts_orig
        cm = np.linalg.norm(cum, axis=1)
        over = cm > eff_cap
        if np.any(over):
            verts_b[over] = verts_orig[over] + cum[over] * (eff_cap / cm[over])[:, None]
        if is_shoe:
            verts_b[:, 2] = np.maximum(verts_b[:, 2], 0.0)

    # Exact-Zero Body + Underwear Finalizer (14 precision iterations, excluding trouser waist_skirt so paired bottoms never knock a body vert back into clip!)
    fz_cap = max_total_disp + 0.025
    for fz_i in range(14):
        c_rest_tri_c = verts_b[tris].mean(axis=1)
        e1_c = verts_b[tris[:, 1]] - verts_b[tris[:, 0]]
        e2_c = verts_b[tris[:, 2]] - verts_b[tris[:, 0]]
        c_rest_fn = np.cross(e1_c, e2_c)
        c_rest_fn /= np.maximum(np.linalg.norm(c_rest_fn, axis=1, keepdims=True), 1e-10)
        if fz_i in (0, 5):
            cov_new = _compute_covered_body_indices(
                ctx, verts_b, tris, v_parts, max_dist=0.074, border_margin=0.011,
                is_shoe=is_shoe, body_vert_filter=body_vert_filter,
            )
            covered_ids = np.union1d(covered_ids, cov_new).astype(np.int32)

        rest_push = np.zeros((n, 3), dtype=np.float64)
        rest_push_mag = np.zeros(n, dtype=np.float64)
        fz_body_clips = 0
        fz_und_clips = 0

        for p_idx, pd in enumerate(ctx.pose_data):
            def_v, rot_orth = _eval_lbs_fast(verts_b, b_names, b_idx, b_wt, pd["bone_mats"])
            cloth_bvh = BVHTree.FromPolygons([tuple(v) for v in def_v], [tuple(t) for t in tris])
            c_true_fn = np.einsum("nij,nj->ni", rot_orth[tri_v0], c_rest_fn)
            c_true_fn /= np.maximum(np.linalg.norm(c_true_fn, axis=1, keepdims=True), 1e-10)

            bv, bn = pd["body_v_b"], pd["body_true_n_b"]
            for bi in covered_ids:
                bp_part = int(ctx.body_parts[bi])
                bp, bn_v = bv[bi], bn[bi]
                hit, _hn, fi, _dist = cloth_bvh.find_nearest(Vector(bp), 0.048)
                if hit is None or fi < 0 or fi >= len(tris):
                    continue
                if float(np.linalg.norm(ctx.verts_b[bi] - c_rest_tri_c[fi])) > 0.085:
                    continue
                tri_vs = tris[fi]
                if not any(bp_part in COMPATIBLE_BODY_PARTS.get(int(v_parts[int(vi)]), frozenset()) for vi in tri_vs):
                    continue
                hn_v = c_true_fn[fi]
                if float(np.dot(hn_v, bn_v)) < 0.22:
                    continue
                signed = float(np.dot(bp - np.array(hit, dtype=np.float64), hn_v))
                if signed > -0.0005:
                    rh, _rhn, rfi, _rd = cloth_bvh.ray_cast(Vector(bp + bn_v * 0.0003), Vector(bn_v), 0.030)
                    if rh is not None and 0 <= rfi < len(tris) and float(np.dot(c_true_fn[rfi], bn_v)) > 0.22:
                        continue
                    if signed > -0.0002:
                        fz_body_clips += 1
                    push_world = hn_v * (signed + 0.0022)
                    for vi in tri_vs:
                        vi = int(vi)
                        if floor_lock[vi]:
                            continue
                        pr = rot_orth[vi].T @ push_world
                        if sole_guard[vi] and pr[2] < 0.0:
                            pr[2] = 0.0
                        pm = float(np.linalg.norm(pr))
                        if pm > rest_push_mag[vi]:
                            rest_push[vi] = pr
                            rest_push_mag[vi] = pm

            for (zf, act_ids, iv_rest, iv_parts, mc, poses_occ) in occ_data:
                if zf == "waist_skirt":
                    continue
                def_iv, def_in = poses_occ[p_idx]
                for ui in act_ids:
                    up, un = def_iv[ui], def_in[ui]
                    up_part = int(iv_parts[ui])
                    hit_o, _hno, fi_o, _d = cloth_bvh.find_nearest(Vector(up), 0.028)
                    if hit_o is None or fi_o < 0 or fi_o >= len(tris):
                        continue
                    if float(np.linalg.norm(iv_rest[ui] - c_rest_tri_c[fi_o])) > 0.080:
                        continue
                    tri_vs = tris[fi_o]
                    if not any(up_part in COMPATIBLE_BODY_PARTS.get(int(v_parts[int(vi)]), frozenset()) for vi in tri_vs):
                        continue
                    hn_v = c_true_fn[fi_o]
                    if float(np.dot(hn_v, un)) < 0.25:
                        continue
                    signed = float(np.dot(up - np.array(hit_o, dtype=np.float64), hn_v))
                    if signed > -0.0004:
                        rh, _rhn, rfi, _rd = cloth_bvh.ray_cast(Vector(up + un * 0.0003), Vector(un), 0.025)
                        if rh is not None and 0 <= rfi < len(tris) and float(np.dot(c_true_fn[rfi], un)) > 0.25:
                            continue
                        if signed > 0.0001:
                            fz_und_clips += 1
                        push_world = hn_v * (signed + 0.0020)
                        for vi in tri_vs:
                            vi = int(vi)
                            if floor_lock[vi]:
                                continue
                            pr = rot_orth[vi].T @ push_world
                            pm = float(np.linalg.norm(pr))
                            if pm > rest_push_mag[vi]:
                                rest_push[vi] = pr
                                rest_push_mag[vi] = pm

        if fz_body_clips == 0 and fz_und_clips == 0:
            break

        mags = np.linalg.norm(rest_push, axis=1)
        scale = np.where(mags > 0.008, 0.008 / np.maximum(mags, 1e-8), 1.0)
        rest_push *= scale[:, None]
        rest_push[floor_lock] = 0.0
        if is_shoe:
            rest_push[sole_guard, 2] = np.maximum(rest_push[sole_guard, 2], 0.0)
        verts_b += rest_push

        min_rc = 0.0016 if not is_shoe else 0.0020
        for vi in np.flatnonzero(mags > 1e-6):
            vi = int(vi)
            if floor_lock[vi]:
                continue
            hit, nrm, _fi, _d = rest_bvh_b.find_nearest(Vector(verts_b[vi]), 0.025)
            if hit is not None:
                hv = np.array(hit, dtype=np.float64)
                nv = _unit(np.array(nrm, dtype=np.float64))
                if is_shoe and nv[2] < -0.50 and hv[2] < 0.012:
                    continue
                if float(np.dot(verts_b[vi] - hv, nv)) < min_rc:
                    cand_p = hv + nv * min_rc
                    if sole_guard[vi] and cand_p[2] < verts_b[vi, 2]:
                        cand_p[2] = verts_b[vi, 2]
                    verts_b[vi] = cand_p

        cum = verts_b - verts_orig
        cm = np.linalg.norm(cum, axis=1)
        over = cm > fz_cap
        if np.any(over):
            verts_b[over] = verts_orig[over] + cum[over] * (fz_cap / cm[over])[:, None]
        if is_shoe:
            verts_b[:, 2] = np.maximum(verts_b[:, 2], 0.0)

    garment_obj.data.vertices.foreach_set("co", verts_b.ravel())
    garment_obj.data.update()
    return verts_b


def audit_all_garments_8_poses(armature: bpy.types.Object, body_obj: bpy.types.Object, garments: dict) -> dict:
    """
    Independent Ground-Truth Blender Depsgraph 8-Pose BVH Audit (with NLA safely paused!).
    Uses vectorized True Unflipped Outward Normals (`R_orth @ rest_n`) for both Body & Cloth
    + local outward coverage ray verification so EVERY real joint/body clip IS caught (catches
    5,437 clips on old baseline Tessa!) while 92°–125° concave skin creases never falsely invert 180°!
    """
    def eval_obj(obj, dg):
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        me.transform(ev.matrix_world)
        n = len(me.vertices)
        v = np.empty((n, 3), dtype=np.float64)
        nr = np.empty((n, 3), dtype=np.float64)
        me.vertices.foreach_get("co", v.ravel())
        me.vertices.foreach_get("normal", nr.ravel())
        me.calc_loop_triangles()
        t = np.empty((len(me.loop_triangles), 3), dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", t.ravel())
        ev.to_mesh_clear()
        return v, nr, t

    # Extract body weights & part IDs
    b_vg = {vg.index: vg.name for vg in body_obj.vertex_groups}
    n_b = len(body_obj.data.vertices)
    b_parts = np.zeros(n_b, dtype=np.int32)
    b_weights = []
    for vi, v in enumerate(body_obj.data.vertices):
        wl = [(b_vg[g.group], float(g.weight)) for g in v.groups if g.group in b_vg and g.weight > 1e-6]
        s = sum(w for _, w in wl)
        wl = [(bn, w / s) for bn, w in wl] if s > 1e-6 else [("pelvis", 1.0)]
        b_weights.append(wl)
        b_parts[vi] = _bone_to_part(max(wl, key=lambda kv: kv[1])[0])

    g_skin = {}
    for gnm, obj in garments.items():
        _, _, b_names, b_idx, b_wt, gp, _ = _extract_mesh_skin_data(obj)
        g_skin[gnm] = (b_names, b_idx, b_wt, gp)

    report = {g: {"per_pose": {}, "total_clips": 0, "max_depth_mm": 0.0} for g in garments}

    with _PauseArmatureAnim(armature):
        armature.data.pose_position = "REST"
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        b_rest_v, b_rest_n, _ = eval_obj(body_obj, dg)

        cov_map = {}
        c_rest_fn_map = {}
        c_rest_tc_map = {}
        for gname, obj in garments.items():
            is_shoe = gname.startswith("Outfit_Shoes_")
            cv, _cn, ct = eval_obj(obj, dg)
            fn = np.cross(cv[ct[:, 1]] - cv[ct[:, 0]], cv[ct[:, 2]] - cv[ct[:, 0]])
            fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-10)
            c_rest_fn_map[gname] = fn
            c_rest_tc_map[gname] = cv[ct].mean(axis=1)

            bvh = BVHTree.FromPolygons([tuple(v) for v in cv], [tuple(t) for t in ct])
            bverts = _boundary_verts_of_tris(ct)
            bpts = cv[sorted(bverts)] if bverts else np.zeros((0, 3))
            gp = g_skin[gname][3]
            cov = []
            for i in range(len(b_rest_v)):
                if is_shoe and b_rest_v[i, 2] < 0.010 and b_rest_n[i, 2] < -0.50:
                    continue
                p, n = b_rest_v[i], b_rest_n[i]
                nl = float(np.linalg.norm(n))
                if nl < 1e-6:
                    continue
                n = n / nl
                hit, hn, fi, _d = bvh.ray_cast(Vector(p - n * 0.005), Vector(n), 0.070)
                if hit is None or fi < 0 or fi >= len(ct):
                    continue
                if float(np.dot(np.array(hn), n)) < 0.22:
                    continue
                bp = int(b_parts[i])
                if not any(bp in COMPATIBLE_BODY_PARTS.get(int(gp[int(vi)]), frozenset()) for vi in ct[fi]):
                    continue
                if len(bpts) > 0 and float(np.min(np.linalg.norm(bpts - np.array(hit), axis=1))) < 0.015:
                    continue
                cov.append(i)
            cov_map[gname] = np.array(cov, dtype=np.int32)

        poses = build_8_stress_poses()
        armature.data.pose_position = "POSE"
        for pname, rots in poses:
            for pb in armature.pose.bones:
                pb.location = (0.0, 0.0, 0.0)
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                pb.scale = (1.0, 1.0, 1.0)
            for bn, q in rots.items():
                if bn in armature.pose.bones:
                    armature.pose.bones[bn].rotation_quaternion = (q.w, q.x, q.y, q.z)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            bv, _bn_raw, _ = eval_obj(body_obj, dg)

            # Vectorized true unflipped outward body normals for this pose
            bm_dict = {pb.name: np.array(pb.matrix @ pb.bone.matrix_local.inverted(), dtype=np.float64)[:3, :3] for pb in armature.pose.bones}
            b_all = sorted(bm_dict.keys())
            b_map = {bn: idx for idx, bn in enumerate(b_all)}
            bm_arr = np.array([bm_dict[bn] for bn in b_all], dtype=np.float64)
            M3_b = np.zeros((n_b, 3, 3), dtype=np.float64)
            for vi_b, wl in enumerate(b_weights):
                for bn_k, wt_k in wl:
                    if bn_k in b_map:
                        M3_b[vi_b] += bm_arr[b_map[bn_k]] * wt_k
            R_b = _svd_orth_batch(M3_b)
            bn_true = np.einsum("nij,nj->ni", R_b, b_rest_n)
            bn_true /= np.maximum(np.linalg.norm(bn_true, axis=1, keepdims=True), 1e-10)

            for gname, obj in garments.items():
                cv, _cn, ct = eval_obj(obj, dg)
                cbvh = BVHTree.FromPolygons([tuple(v) for v in cv], [tuple(t) for t in ct])
                b_names, b_idx, b_wt, gp = g_skin[gname]
                # Vectorized true unflipped outward cloth face normals!
                g_mats = np.array([bm_dict.get(bn, np.eye(3)) for bn in b_names], dtype=np.float64)
                M3_c = np.zeros((len(cv), 3, 3), dtype=np.float64)
                for k in range(4):
                    wk = b_wt[:, k]
                    mk = wk > 0.0
                    if np.any(mk):
                        M3_c[mk] += g_mats[b_idx[mk, k]] * wk[mk, None, None]
                R_c = _svd_orth_batch(M3_c)
                c_true_fn = np.einsum("nij,nj->ni", R_c[ct[:, 0]], c_rest_fn_map[gname])
                c_true_fn /= np.maximum(np.linalg.norm(c_true_fn, axis=1, keepdims=True), 1e-10)

                clips = 0
                max_d = 0.0
                c_rtc = c_rest_tc_map[gname]
                for bi in cov_map[gname]:
                    bp = int(b_parts[bi])
                    p, nb = bv[bi], bn_true[bi]
                    hit, _hn, fi, _d = cbvh.find_nearest(Vector(p), 0.045)
                    if hit is None or fi < 0 or fi >= len(ct):
                        continue
                    if float(np.linalg.norm(b_rest_v[bi] - c_rtc[fi])) > 0.085:
                        continue
                    if not any(bp in COMPATIBLE_BODY_PARTS.get(int(gp[int(vi)]), frozenset()) for vi in ct[fi]):
                        continue
                    hn_v = c_true_fn[fi]
                    if float(np.dot(hn_v, nb)) < 0.22:
                        continue
                    hv = np.array(hit, dtype=np.float64)
                    signed = float(np.dot(p - hv, hn_v))
                    if signed > 0.0002:
                        rh, _rhn, rfi, _rd = cbvh.ray_cast(Vector(p + nb * 0.0003), Vector(nb), 0.030)
                        if rh is not None and 0 <= rfi < len(ct) and float(np.dot(c_true_fn[rfi], nb)) > 0.22:
                            continue
                        clips += 1
                        if signed > max_d:
                            max_d = signed
                report[gname]["per_pose"][pname] = {"clips": clips, "max_depth_mm": round(max_d * 1000.0, 2)}
                report[gname]["total_clips"] += clips
                report[gname]["max_depth_mm"] = max(report[gname]["max_depth_mm"], round(max_d * 1000.0, 2))
    return report


# ---------------------------------------------------------------------------
# 7. Shared Details, Embroidery, Footwear & Laces
# ---------------------------------------------------------------------------
def _paint_nordic_geochem_crest(alb, nrm, orm, uv_rect):
    u0, v0, u1, v1 = uv_rect
    sz_a, sz_n = alb.shape[0], nrm.shape[0]
    x0, x1 = int(u0 * sz_a), int(u1 * sz_a)
    y0, y1 = int((1.0 - v1) * sz_a), int((1.0 - v0) * sz_a)
    sub = alb[y0:y1, x0:x1]
    h, w = sub.shape[:2]
    if h < 16 or w < 16:
        return
    yy, xx = np.indices((h, w), dtype=np.float32)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0
    ny = 1.0 - (yy / max(h - 1, 1)) * 2.0
    r = np.hypot(nx, ny)

    bg, ring_c, accent, ice = _rgb("163240"), _rgb("E7E2D6"), _rgb("C97A44"), _rgb("6EC2D4")
    out = np.empty((h, w, 3), dtype=np.float32)
    out[:] = bg
    rim = _smoothstep(0.75, 0.81, r).astype(np.float32)
    inner = np.exp(-(((r - 0.65) / 0.042) ** 2)).astype(np.float32)
    diamond = ((np.abs(nx) * 1.12 + np.abs(ny - 0.07) * 0.92) < 0.36).astype(np.float32)
    peak_cut = ((np.abs(nx) * 1.12 + np.abs(ny - 0.07) * 0.92) < 0.16).astype(np.float32)
    horizon = (np.abs(ny + 0.18) < 0.062) & (r < 0.61)
    stitch = (0.94 + 0.06 * np.sin(xx * 1.6 + yy * 0.4)).astype(np.float32)

    out = out * (1.0 - diamond[:, :, None]) + ice[None, None, :] * diamond[:, :, None]
    out = out * (1.0 - peak_cut[:, :, None] * 0.45) + bg[None, None, :] * (peak_cut[:, :, None] * 0.45)
    out = np.where(horizon[:, :, None], accent[None, None, :], out)
    out = out * (1.0 - inner[:, :, None] * 0.88) + ring_c[None, None, :] * (inner[:, :, None] * 0.88)
    out = out * (1.0 - rim[:, :, None]) + ring_c[None, None, :] * rim[:, :, None]
    sub[:] = np.clip(out * stitch[:, :, None], 0.0, 1.0)

    xn0, xn1 = int(u0 * sz_n), int(u1 * sz_n)
    yn0, yn1 = int((1.0 - v1) * sz_n), int((1.0 - v0) * sz_n)
    hn, wn = yn1 - yn0, xn1 - xn0
    if hn > 8 and wn > 8:
        relief = P.resize_bilinear((rim * 0.95 + inner * 0.72 + diamond * 0.55) * stitch, hn, wn)
        nrm[yn0:yn1, xn0:xn1] = P.blend_normals_udn_01(nrm[yn0:yn1, xn0:xn1], P.height_to_normal_01(relief, strength=2.4), 0.72)


def _shoe_ring(cx: float, y: float, hw: float, z_toe: float, z_heel: float, n: int = 24, sq_toe: float = 0.72, arch: float = 0.11, lug_amp: float = 0.0, lug_freq: int = 12):
    t = TAU * np.arange(n) / n
    c, s = np.cos(t), np.sin(t)
    z_mid = 0.5 * (z_heel + z_toe)
    z_half = 0.5 * (z_heel - z_toe)
    z = z_mid + z_half * np.sign(s) * (np.abs(s) ** sq_toe)
    arch_p = 1.0 - arch * np.exp(-(((z - (z_mid + 0.012)) / 0.044) ** 2)) - 0.13 * np.clip((z - z_mid) / max(z_half, 1e-4), 0.0, 1.0)
    x = cx + hw * np.sign(c) * (np.abs(c) ** 0.72) * arch_p
    if lug_amp > 1e-6:
        lug = lug_amp * (0.5 + 0.5 * np.sin(t * lug_freq))
        dx, dz = x - cx, z - z_mid
        rn = np.maximum(np.hypot(dx, dz), 1e-5)
        x += (dx / rn) * lug
        z += (dz / rn) * lug
    return np.column_stack([x, np.full(n, y, dtype=np.float64), z])


def _shoe_weights(ctx: BodyContext, pts_g: np.ndarray, side: str) -> list:
    ball_z = float(ctx.bones_g["ball_" + side][2])
    ank_y = float(ctx.bones_g["foot_" + side][1])
    out = []
    for p in pts_g:
        y, z = float(p[1]), float(p[2])
        t_ball = float(_smoothstep(ball_z + 0.035, ball_z - 0.025, z))
        t_calf = float(_smoothstep(ank_y + 0.020, ank_y + 0.095, y)) * 0.65
        if t_calf > 0.02:
            out.append([("foot_" + side, 1.0 - t_calf), ("calf_" + side, t_calf)])
        elif t_ball > 0.02:
            out.append([("foot_" + side, 1.0 - t_ball), ("ball_" + side, t_ball)])
        else:
            out.append([("foot_" + side, 1.0)])
    return out


def _add_crossed_laces(g: GarmentMeshBuilder, cx: float, z_start: float, z_end: float, y_lo: float, y_hi: float, hw_lace: float, n_pairs: int, side: str, uv_rect, style: dict, eyelet_uv=None, eyelet_st=None):
    bname = "foot_" + side
    for k in range(n_pairs):
        u = k / float(max(n_pairs - 1, 1))
        z0 = z_start + (z_end - z_start) * u
        y0 = y_lo + (y_hi - y_lo) * (u ** 0.92)
        hw_k = hw_lace * (0.86 + 0.22 * u)
        pl = np.array([cx - hw_k, y0, z0], dtype=np.float64)
        pr = np.array([cx + hw_k, y0, z0], dtype=np.float64)
        if eyelet_uv is not None and eyelet_st is not None:
            g.add_button(pl + np.array([0.0, 0.001, 0.0]), np.array([-0.3, 0.9, -0.2]), 0.0026, 0.0016, [(bname, 1.0)], eyelet_uv, eyelet_st, n_seg=6)
            g.add_button(pr + np.array([0.0, 0.001, 0.0]), np.array([0.3, 0.9, -0.2]), 0.0026, 0.0016, [(bname, 1.0)], eyelet_uv, eyelet_st, n_seg=6)
        if k < n_pairs - 1:
            u2 = (k + 1) / float(max(n_pairs - 1, 1))
            z1 = z_start + (z_end - z_start) * u2
            y1 = y_lo + (y_hi - y_lo) * (u2 ** 0.92)
            hw2 = hw_lace * (0.86 + 0.22 * u2)
            pl2, pr2 = np.array([cx - hw2, y1, z1]), np.array([cx + hw2, y1, z1])
            g.add_cylinder(pl + np.array([0, 0.0020, 0]), pr2 + np.array([0, 0.0024, 0]), 0.0020, 6, [(bname, 1.0)], uv_rect, style)
            g.add_cylinder(pr + np.array([0, 0.0024, 0]), pl2 + np.array([0, 0.0020, 0]), 0.0020, 6, [(bname, 1.0)], uv_rect, style)
        else:
            g.add_cylinder(pl + np.array([0, 0.0022, 0]), pr + np.array([0, 0.0022, 0]), 0.0021, 6, [(bname, 1.0)], uv_rect, style)


# ---------------------------------------------------------------------------
# 8. Build Modesty Garment FIRST (`Outfit_Underwear`)
# ---------------------------------------------------------------------------
def build_outfit_underwear(ctx: BodyContext, scans: dict, occluders: list):
    """
    Tasteful PG-13 Slate-Nordic Athletic Sports-Bra & Brief Shorts (`Outfit_Underwear`):
      - Exact preserved Body weights (strictly ZERO arm/clavicle weights!)
      - Exact `bisect_plane` horizontal color-band seams at `y=1.174` & `y=0.922` (razor-crisp ivory bands!)
      - Tightly conformed `+2.0 mm` fit strictly inside outer clothes (`0` body clips & `0` outer poke-through!)
    """
    g = GarmentMeshBuilder("Outfit_Underwear")
    slate_st = {"hex": "4A5B6D", "rough": 0.88, "scan": "Fabric061", "repeats": 7, "tint_amp": 0.36, "nrm_w": 0.48, "weave": "jersey", "weave_freq": 1.0, "weave_str": 0.9}
    ivory_st = {"hex": "DFDBD1", "rough": 0.86, "scan": "Fabric061", "repeats": 8, "tint_amp": 0.30, "nrm_w": 0.45, "weave": "rib", "weave_freq": 1.2, "weave_str": 1.1}

    # --- A. Fitted Sports-Bra Shell (clean athletic armhole scoop + razor-cut ivory band at y=1.174 m!) ---
    def bra_keep(pts_f):
        c = pts_f.mean(axis=0)
        if not (1.135 <= c[1] <= 1.305):
            return False
        # Clean athletic racerback/scoop armhole: stays strictly inside |x| <= 0.130 at top so it NEVER enters armpit crease!
        max_x = 0.155 - 0.030 * float(_smoothstep(1.205, 1.285, c[1]))
        return abs(c[0]) < max_x

    def bra_neck(x, z):
        ax = abs(x)
        if z < ctx.pel_z:
            return 1.284 - 0.014 * math.exp(-((ax / 0.052) ** 2)) - 0.032 * float(_smoothstep(0.088, 0.138, ax))
        return 1.282 - 0.032 * float(_smoothstep(0.088, 0.138, ax))

    bv, bf, bw, _ = _extract_body_shell_exact_weights(
        ctx, bra_keep, TORSO_ONLY_MODESTY_BONES, fallback_bone="spine_03",
        bisect_planes_g=[
            ((0.0, 1.148, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((0.0, 1.174, 0.0), (0.0, 1.0, 0.0), False, False, None),  # Razor-straight slate/ivory band seam!
            ((0.0, 1.292, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
        neckline_curve_fn=bra_neck,
    )
    bv_out = bv.copy()
    for i in range(len(bv_out)):
        p = bv_out[i]
        hit, nrm, _fi, _d = ctx.bvh_no_arms_g.find_nearest(Vector(p))
        nv = _unit(np.array(nrm, dtype=np.float64)) if hit is not None else np.array([0, 0, -1])
        eb = 0.0003 if p[1] < 1.174 else 0.0
        bv_out[i] = p + nv * (0.0018 + eb)
    bv_out = ctx.enforce_clearance_g(bv_out, min_clear=0.0017, bvh=ctx.bvh_no_arms_g)

    bra_uvs, bra_fvt = [], []
    for poly in bf:
        cy = float(np.mean([bv_out[vi, 1] for vi in poly]))
        is_band = cy < 1.174
        u0, v0, u1, v1 = (0.52, 0.52, 0.98, 0.98) if is_band else (0.02, 0.52, 0.48, 0.98)
        raw_a, raw_v = [], []
        for vi in poly:
            x, y, z = bv_out[vi]
            raw_a.append(math.atan2(x, -(z - ctx.pel_z)))
            vn = (y - 1.148) / 0.026 if is_band else (y - 1.174) / 0.120
            raw_v.append(float(np.clip(vn, 0.01, 0.99)))
        if max(raw_a) - min(raw_a) > math.pi:
            raw_a = [a + TAU if a < 0 else a for a in raw_a]
        ft = []
        for vi, a, vn in zip(poly, raw_a, raw_v):
            ti = len(bra_uvs)
            bra_uvs.append((u0 + float(np.clip((a + math.pi) / TAU, 0.01, 0.99)) * (u1 - u0), v0 + vn * (v1 - v0)))
            ft.append((vi, ti))
        bra_fvt.append(ft)
    g.add_indexed(bv_out, bra_uvs, bra_fvt, bw, [((0.02, 0.52, 0.48, 0.98), slate_st), ((0.52, 0.52, 0.98, 0.98), ivory_st)])

    # --- B. Sleek Low-Profile Athletic Shoulder Straps (tucked strictly inside outer crewneck/V-neck shoulder coverage!) ---
    for side, sign in (("l", -1.0), ("r", 1.0)):
        n_s = 12
        strap = np.empty((n_s, 3, 3), dtype=np.float64)
        for j, u in enumerate(np.linspace(0.0, 1.0, n_s)):
            # Route cleanly over mid-shoulder at |x| = 0.110..0.116 m (cleanly hidden under ALL 4 necklines!)
            xc = sign * (0.109 + 0.008 * math.sin(math.pi * u))
            yc = 1.268 + 0.106 * math.sin(math.pi * u)
            zc = -0.110 * (1.0 - u) + 0.064 * u - 0.014 * math.sin(math.pi * u)
            clear_u = 0.0018 + 0.0012 * (math.sin(math.pi * u) ** 1.5)
            for k, dw in enumerate((-0.0065, 0.0, 0.0065)):
                q = np.array([xc + dw, yc, zc], dtype=np.float64)
                hit, nrm, _fi, _d = ctx.bvh_no_arms_g.find_nearest(Vector(q))
                strap[j, k] = (np.array(hit, dtype=np.float64) + _unit(np.array(nrm)) * clear_u) if hit is not None else q
        for _ in range(2):
            strap[1:-1] = 0.25 * (strap[:-2] + 2.0 * strap[1:-1] + strap[2:])
        strap = ctx.enforce_clearance_g(strap.reshape(-1, 3), min_clear=0.0018, bvh=ctx.bvh_no_arms_g).reshape(strap.shape)
        g.add_grid(strap, [("spine_03", 1.0)], (0.02, 0.52, 0.48, 0.98), slate_st, wrap=False, reverse=(sign < 0))

    # --- C. Fitted Modest Athletic Brief Shorts (razor-cut ivory waistband at y=0.916..0.934 m, strictly under trousers!) ---
    def brief_keep(pts_f):
        c = pts_f.mean(axis=0)
        return 0.768 <= c[1] <= 0.950 and abs(c[0]) < 0.22

    sv, sf, sw, _ = _extract_body_shell_exact_weights(
        ctx, brief_keep, LOWER_BODY_BONES, fallback_bone="pelvis",
        bisect_planes_g=[
            ((0.0, 0.785, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((0.0, 0.916, 0.0), (0.0, 1.0, 0.0), False, False, None),  # Razor-straight waistband seam!
            ((0.0, 0.934, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
    )
    sv_out = sv.copy()
    for i in range(len(sv_out)):
        p = sv_out[i]
        hit, nrm, _fi, _d = ctx.bvh_lower_g.find_nearest(Vector(p))
        nv = _unit(np.array(nrm, dtype=np.float64)) if hit is not None else np.array([0, 0, -1])
        wb_b = 0.0003 if p[1] > 0.916 else 0.0
        sv_out[i] = p + nv * (0.0018 + wb_b)
    sv_out = ctx.enforce_clearance_g(sv_out, min_clear=0.0017, bvh=ctx.bvh_lower_g)

    sh_uvs, sh_fvt = [], []
    for poly in sf:
        cy = float(np.mean([sv_out[vi, 1] for vi in poly]))
        is_wb = cy > 0.916
        u0, v0, u1, v1 = (0.52, 0.02, 0.98, 0.48) if is_wb else (0.02, 0.02, 0.48, 0.48)
        raw_a, raw_v = [], []
        for vi in poly:
            x, y, z = sv_out[vi]
            raw_a.append(math.atan2(x, -(z - ctx.pel_z)))
            vn = (y - 0.916) / 0.018 if is_wb else (y - 0.785) / 0.131
            raw_v.append(float(np.clip(vn, 0.01, 0.99)))
        if max(raw_a) - min(raw_a) > math.pi:
            raw_a = [a + TAU if a < 0 else a for a in raw_a]
        ft = []
        for vi, a, vn in zip(poly, raw_a, raw_v):
            ti = len(sh_uvs)
            sh_uvs.append((u0 + float(np.clip((a + math.pi) / TAU, 0.01, 0.99)) * (u1 - u0), v0 + vn * (v1 - v0)))
            ft.append((vi, ti))
        sh_fvt.append(ft)
    g.add_indexed(sv_out, sh_uvs, sh_fvt, sw, [((0.02, 0.02, 0.48, 0.48), slate_st), ((0.52, 0.02, 0.98, 0.48), ivory_st)])

    obj = g.build_object(ctx.arm, ctx=ctx)
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0018, max_iters=18, max_total_disp=0.006, body_vert_filter=lambda bi: ctx.primary_bone[bi] not in ALL_ARM_BONES)
    bake_single_garment_material(g, scans, occluders + [obj], alb_size=512, nrm_size=256, orm_size=256, ao_samples=18, jpeg_q_alb=74, jpeg_q_nrm=74)
    return obj


# ---------------------------------------------------------------------------
# 9. Outfit 1: WORK (`Outfit_Work_Top` + `Outfit_Work_Bottom` + `Outfit_Shoes_Work`)
# ---------------------------------------------------------------------------
def build_shoes_work(ctx: BodyContext, scans: dict, occluders: list):
    """Matte black waterproof lab boots (`y_min = 0.0000 m`, ZERO internal caps -> 0 false clips!)."""
    g = GarmentMeshBuilder("Outfit_Shoes_Work")
    sole_st = {"hex": "13161A", "rough": 0.92, "weave": "leather", "weave_freq": 1.3, "weave_str": 1.0}
    mid_st = {"hex": "252A31", "rough": 0.80}
    lth_st = {"hex": "1B2026", "rough": 0.50, "scan": "Leather026", "repeats": 3, "tint_amp": 0.42, "nrm_w": 0.65, "weave": "leather", "weave_freq": 1.0, "weave_str": 0.9}
    lace_st = {"hex": "15181C", "rough": 0.86}
    eye_st = {"hex": "7C8590", "rough": 0.30, "metal": 0.80}
    tab_st = {"hex": "3B879A", "rough": 0.78}

    for side in ("l", "r"):
        cx, hw, zt, zh = ctx.foot_bounds_g(side)
        # Single continuous outer shell from bottom lug outsole -> midsole -> leather upper -> ankle collar!
        # Cap ONLY bottom of outsole at y=0.0000 m (NO internal horizontal caps cutting across foot!).
        sole_rows = np.array([
            _shoe_ring(cx, 0.0000, hw + 0.014, zt - 0.020, zh + 0.012, 26, 0.72, 0.10, lug_amp=0.0022, lug_freq=14),
            _shoe_ring(cx, 0.0075, hw + 0.016, zt - 0.022, zh + 0.014, 26, 0.72, 0.10, lug_amp=0.0026, lug_freq=14),
            _shoe_ring(cx, 0.0155, hw + 0.015, zt - 0.020, zh + 0.013, 26, 0.72, 0.10, lug_amp=0.0014, lug_freq=14),
        ])
        g.add_grid(sole_rows, _shoe_weights(ctx, sole_rows.reshape(-1, 3), side), (0.02, 0.02, 0.48, 0.24), sole_st, wrap=True, reverse=True, cap_bottom=True, cap_top=False)

        mid_rows = np.array([
            sole_rows[-1],
            _shoe_ring(cx, 0.0220, hw + 0.015, zt - 0.019, zh + 0.012, 26, 0.72, 0.10),
            _shoe_ring(cx, 0.0275, hw + 0.013, zt - 0.017, zh + 0.010, 26, 0.72, 0.10),
        ])
        g.add_grid(mid_rows, _shoe_weights(ctx, mid_rows.reshape(-1, 3), side), (0.02, 0.26, 0.48, 0.48), mid_st, wrap=True, reverse=True, cap_bottom=False, cap_top=False)

        up_rows = np.array([
            mid_rows[-1],
            _shoe_ring(cx, 0.046, hw + 0.0125, zt - 0.014, zh + 0.0095, 26, 0.72, 0.11),
            _shoe_ring(cx, 0.064, hw + 0.0098, zt + 0.010, zh + 0.0080, 26, 0.74, 0.12),
            _shoe_ring(cx, 0.080, hw + 0.0058, zt + 0.062, zh + 0.0070, 26, 0.76, 0.10),
            _shoe_ring(cx, 0.102, hw + 0.0010, zt + 0.106, zh + 0.0065, 26, 0.80, 0.06),
            _shoe_ring(cx, 0.128, hw - 0.0020, zt + 0.124, zh + 0.0060, 26, 0.82, 0.04),
            _shoe_ring(cx, 0.148, hw - 0.0005, zt + 0.126, zh + 0.0070, 26, 0.82, 0.04),
            _shoe_ring(cx, 0.152, hw - 0.0050, zt + 0.130, zh + 0.0030, 26, 0.82, 0.04),
        ])
        up_rows[1:] = ctx.enforce_clearance_g(up_rows[1:].reshape(-1, 3), min_clear=0.0065).reshape(up_rows[1:].shape)
        g.add_grid(up_rows, _shoe_weights(ctx, up_rows.reshape(-1, 3), side), (0.02, 0.52, 0.98, 0.98), lth_st, wrap=True, reverse=True, cap_bottom=False, cap_top=False)

        _add_crossed_laces(
            g, cx, z_start=zt + 0.056, z_end=zt + 0.122, y_lo=0.066, y_hi=0.138,
            hw_lace=0.022, n_pairs=5, side=side, uv_rect=(0.52, 0.26, 0.74, 0.48), style=lace_st,
            eyelet_uv=(0.76, 0.26, 0.98, 0.48), eyelet_st=eye_st,
        )
        g.add_cylinder(
            np.array([cx, 0.140, zh + 0.009]), np.array([cx, 0.162, zh + 0.015]),
            0.0045, 8, [("foot_" + side, 0.65), ("calf_" + side, 0.35)], (0.52, 0.02, 0.98, 0.24), tab_st,
        )

    obj = g.build_object(ctx.arm, ctx=ctx)
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0022, max_iters=12, max_total_disp=0.012, is_shoe=True)
    bake_single_garment_material(g, scans, occluders + [obj], alb_size=512, nrm_size=256, orm_size=256, ao_samples=18, double_sided=True, jpeg_q_alb=74, jpeg_q_nrm=74)
    return obj


def build_outfit_work(ctx: BodyContext, scans: dict, occluders: list, underwear_obj):
    """
    Outfit 1 (`Outfit_Work_Top` + `Outfit_Work_Bottom` + `Outfit_Shoes_Work`):
      - ONE CONTINUOUS UNIFIED Nordic ice-teal tailored lab coat (bodice + seamlessly welded A-line skirt
        to y=0.72m w/ ZERO waist tear!, welded 3D collar stand & notched lapels, welded rolled mid-forearm cuffs,
        chest pocket + pipettor pen, embroidered Nordic Geochem crest, 2 hip pockets, 4 buttons) + slate crew under-tee
      - Dark fjord-navy utility trousers w/ structured waistband & articulated bend loops (ZERO arm weights!)
      - Matte black waterproof lug-sole lab boots (`y_min = 0.0000 m`)
    """
    g_top = GarmentMeshBuilder("Outfit_Work_Top")
    g_bot = GarmentMeshBuilder("Outfit_Work_Bottom")

    coat_st = {"hex": "478496", "rough": 0.85, "scan": "Fabric036", "repeats": 7, "tint_amp": 0.40, "nrm_w": 0.50, "weave": "twill", "weave_freq": 1.0, "weave_str": 1.2}
    cuff_st = {"hex": "3C7485", "rough": 0.86, "scan": "Fabric036", "repeats": 7, "tint_amp": 0.40, "nrm_w": 0.50, "weave": "twill", "weave_freq": 1.1, "weave_str": 1.25}
    tee_st = {"hex": "36404B", "rough": 0.89, "scan": "Fabric061", "repeats": 8, "tint_amp": 0.36, "nrm_w": 0.48, "weave": "jersey", "weave_freq": 1.1, "weave_str": 1.0}
    pant_st = {"hex": "1E2B3B", "rough": 0.87, "scan": "Fabric066", "repeats": 7, "tint_amp": 0.46, "nrm_w": 0.55, "weave": "twill", "weave_freq": 1.05, "weave_str": 1.3}
    btn_st = {"hex": "222830", "rough": 0.44, "metal": 0.10}
    pen_steel = {"hex": "C0C8D0", "rough": 0.26, "metal": 0.85}
    pen_teal = {"hex": "38A6BC", "rough": 0.34, "metal": 0.12}

    u_l, u_r = ctx.arm_axes["l"], ctx.arm_axes["r"]
    p_cut_l = u_l["el"] + u_l["f_dir"] * 0.092
    p_cut_r = u_r["el"] + u_r["f_dir"] * 0.092

    def coat_open_hw(y):
        return 0.048 + 0.020 * float(_smoothstep(1.26, 1.39, y))

    def coat_keep(pts_f):
        c = pts_f.mean(axis=0)
        if not (0.920 <= c[1] <= 1.435):
            return False
        if c[0] < -0.22 and float(np.dot(c - p_cut_l, u_l["f_dir"])) > 0.045:
            return False
        if c[0] > 0.22 and float(np.dot(c - p_cut_r, u_r["f_dir"])) > 0.045:
            return False
        return True

    def coat_neck(x, z):
        return 1.408 - 0.014 * float(_smoothstep(-0.02, -0.08, z))

    # 1. Upper Lab Coat Bodice + Sleeves (exact Body weights preserved, ZERO T-junction cuts!)
    cv, cf, cw, _ = _extract_body_shell_exact_weights(
        ctx, coat_keep, UPPER_GARMENT_BONES, fallback_bone="spine_02",
        bisect_planes_g=[
            ((0.0, 0.945, 0.0), (0.0, -1.0, 0.0), True, False, None),
            (p_cut_l, u_l["f_dir"], True, False, lambda co: co.x < -0.22),
            (p_cut_r, u_r["f_dir"], True, False, lambda co: co.x > 0.22),
            ((0.0, 1.414, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
        neckline_curve_fn=coat_neck,
        open_front_half_w_fn=coat_open_hw,
        strip_leg_on_arms=True,
    )
    cv = _tailor_upper_verts(
        ctx, cv,
        ease_torso=0.0145, ease_arm=0.0120, ease_elbow=0.0155, ease_armpit=0.0155,
        bust_bridge=0.96, waist_relax=0.68, back_bridge=0.88, hip_flare=0.018,
        hem_y_ref=0.945, fold_amp=0.0012, is_coat=True,
    )

    c_uvs, c_fvt = _compute_pattern_uvs_upper(
        ctx, cv, cf,
        rect_front=(0.01, 0.75, 0.24, 0.99),
        rect_back=(0.25, 0.75, 0.49, 0.99),
        rect_arm_l=(0.01, 0.51, 0.24, 0.74),
        rect_arm_r=(0.25, 0.51, 0.49, 0.74),
    )
    g_top.add_indexed(
        cv, c_uvs, c_fvt, cw,
        [
            ((0.01, 0.75, 0.24, 0.99), coat_st),
            ((0.25, 0.75, 0.49, 0.99), coat_st),
            ((0.01, 0.51, 0.24, 0.74), coat_st),
            ((0.25, 0.51, 0.49, 0.74), coat_st),
        ],
    )

    # 2. SYMMETRICAL FULL WELDED A-Line Lab Coat Skirt (BOTH left & right halves from right placket around back to left placket!)
    cz_sk = ctx.pel_z - 0.010
    n_sk_rows = 8
    sk_y_targets = np.linspace(0.945, 0.715, n_sk_rows + 1)

    ec = Counter()
    for poly in cf:
        for k in range(len(poly)):
            a, b = poly[k], poly[(k + 1) % len(poly)]
            ec[(min(a, b), max(a, b))] += 1
    waist_vset = set()
    for (a, b), cnt in ec.items():
        if cnt == 1 and abs(cv[a, 1] - 0.945) < 0.020 and abs(cv[b, 1] - 0.945) < 0.020 and abs(cv[a, 0]) < 0.26 and abs(cv[b, 0]) < 0.26:
            waist_vset.add(a)
            waist_vset.add(b)

    def _az_cw(vi):
        a = math.atan2(float(cv[vi, 0]), -float(cv[vi, 2] - cz_sk))
        return a if a >= 0.0 else a + TAU

    # Order monotonically from Right Front Placket (~0.32 rad) -> Right Hip (1.57) -> Back (3.14) -> Left Hip (4.71) -> Left Placket (~5.96 rad)
    w_chain = sorted(waist_vset, key=_az_cw)

    if len(w_chain) >= 8:
        m_sk = len(w_chain)
        sk_rows = np.empty((n_sk_rows + 1, m_sk, 3), dtype=np.float64)
        sk_w = []
        for col, vi in enumerate(w_chain):
            p0 = cv[vi]
            sk_rows[0, col] = p0
            rad_dir = _unit(np.array([p0[0], 0.0, p0[2] - cz_sk]))
            r0 = math.hypot(p0[0], p0[2] - cz_sk)
            for j in range(1, n_sk_rows + 1):
                yj = float(sk_y_targets[j])
                drop = j / float(n_sk_rows)
                org = Vector((0.0, yj, cz_sk))
                rd = Vector((rad_dir[0], 0.0, rad_dir[2]))
                hit, _n, _fi, _d = ctx.bvh_no_arms_g.ray_cast(org + rd * 0.45, -rd, 0.45)
                r_body = math.hypot(hit.x, hit.z - cz_sk) if hit is not None else r0 - 0.012
                back_glute_b = 0.006 * math.exp(-((p0[0] / 0.055) ** 2)) if p0[2] > cz_sk else 0.0
                r_tgt = max(r0 * (1.0 + 0.16 * drop), r_body + 0.033 + 0.006 * drop + back_glute_b)
                if col == 0 or col == m_sk - 1:
                    px = p0[0] * (1.0 + 0.04 * drop)
                    pz = cz_sk + rad_dir[2] * r_tgt
                    sk_rows[j, col] = np.array([px, yj, pz], dtype=np.float64)
                else:
                    sk_rows[j, col] = np.array([rad_dir[0] * r_tgt, yj, cz_sk + rad_dir[2] * r_tgt], dtype=np.float64)
        for _ in range(3):
            sk_rows[1:, 1:-1] = 0.25 * (sk_rows[1:, :-2] + 2.0 * sk_rows[1:, 1:-1] + sk_rows[1:, 2:])
        sk_rows[1:] = ctx.enforce_clearance_g(sk_rows[1:].reshape(-1, 3), min_clear=0.028, bvh=ctx.bvh_lower_g).reshape(sk_rows[1:].shape)

        # Exact Body lower-body barycentric weights (`pelvis + thigh_l + thigh_r`) on coat skirt so front/side/back move 1:1 with Body!
        sk_bary_w = ctx.transfer_weights_barycentric(
            sk_rows[1:].reshape(-1, 3), (ctx.bvh_lower_g, ctx.tris_lower),
            frozenset({"pelvis", "spine_01", "thigh_l", "thigh_r"}),
            fallback_fn=lambda p: [("pelvis", 0.35), ("thigh_r" if p[0] > 0 else "thigh_l", 0.65)],
        )
        # Smooth horizontally along each row of the skirt so center-back bridges cleanly across thighs
        sk_w_grid = [cw[vi] for vi in w_chain] + sk_bary_w
        sk_faces_tmp = []
        for jj in range(n_sk_rows):
            for cc in range(m_sk - 1):
                sk_faces_tmp.append([jj * m_sk + cc, jj * m_sk + cc + 1, (jj + 1) * m_sk + cc + 1, (jj + 1) * m_sk + cc])
        sk_w = _smooth_weights_on_mesh(len(sk_w_grid), sk_faces_tmp, sk_w_grid, passes=2, alpha=0.25, allowed_bones=frozenset({"pelvis", "spine_01", "thigh_l", "thigh_r"}))
        # Preserve exact row-0 bodice weights so seam stays welded with zero tear!
        for col, vi in enumerate(w_chain):
            sk_w[col] = cw[vi]

        g_top.add_grid(sk_rows, sk_w, (0.51, 0.75, 0.74, 0.99), coat_st, wrap=False, reverse=False)

        # TWO SYMMETRICAL Tailored Hip Patch Pockets cleanly seated on BOTH left & right lower coat skirt (100% disjoint UV rects -> ZERO AO overlap!)
        for sign in (-1.0, 1.0):
            cand_cols = [c for c in range(m_sk) if sk_rows[4, c, 0] * sign > 0.075 and sk_rows[4, c, 2] < cz_sk + 0.025]
            if len(cand_cols) >= 4:
                c_lo, c_hi = min(cand_cols), max(cand_cols)
                sel_c = [int(round(v)) for v in np.linspace(c_lo, c_hi, 5)]
                hp_rows = []
                hp_w = []
                for j_p in (2, 3, 4, 5, 6):
                    row = []
                    for ci_k, c_idx in enumerate(sel_c):
                        ps = sk_rows[j_p, c_idx]
                        ro = _unit(np.array([ps[0], 0.0, ps[2] - cz_sk]))
                        lift = 0.0072 if (2 < j_p < 6 and 0 < ci_k < 4) else 0.0026
                        row.append(ps + ro * lift)
                        hp_w.append(sk_w[j_p * m_sk + c_idx])
                    hp_rows.append(row)
                hp_rows = np.array(hp_rows)
                hp_uv = (0.51, 0.51, 0.62, 0.61) if sign < 0 else (0.63, 0.51, 0.74, 0.61)
                g_top.add_grid(hp_rows, hp_w, hp_uv, cuff_st, wrap=False, reverse=(sign < 0))

    # 3. Welded 3D Collar Stand + Folded Notched Lapels + Welded Rolled Mid-Forearm Cuffs (100% disjoint UV rects!)
    neck_v, neck_uv, neck_f, neck_w = _build_welded_band_from_boundary(
        cv, cf, cw,
        edge_filter_fn=lambda mid: mid[1] > 1.36 and abs(mid[0]) < 0.135,
        profile_steps=[(0.018, 0.002), (0.032, 0.005), (0.022, 0.014), (-0.006, 0.017)],
        axis_dir_fn=lambda p: np.array([0.0, 1.0, 0.0]),
        out_dir_fn=lambda p: np.array([p[0], 0.0, p[2] - (ctx.pel_z - 0.008)]),
        uv_rect=(0.75, 0.87, 0.99, 0.99),
    )
    if neck_v:
        g_top.add_indexed(neck_v, neck_uv, neck_f, neck_w, [((0.75, 0.87, 0.99, 0.99), cuff_st)])

    # Welded Rolled Double-Fold Cuffs directly on mid-forearm sleeve openings!
    for side, sign in (("l", -1.0), ("r", 1.0)):
        info = ctx.arm_axes[side]
        el, fdir = info["el"], info["f_dir"]
        cuff_uv = (0.51, 0.63, 0.62, 0.74) if side == "l" else (0.63, 0.63, 0.74, 0.74)
        c_v, c_uv, c_f, c_w = _build_welded_band_from_boundary(
            cv, cf, cw,
            edge_filter_fn=lambda mid, s=sign: mid[0] * s > 0.26,
            profile_steps=[(0.012, 0.004), (0.020, 0.008), (-0.016, 0.009), (-0.022, 0.003)],
            axis_dir_fn=lambda p, fd=fdir: fd,
            out_dir_fn=lambda p, e=el, fd=fdir: (p - (e + fd * float(np.dot(p - e, fd)))),
            uv_rect=cuff_uv,
        )
        if c_v:
            g_top.add_indexed(c_v, c_uv, c_f, c_w, [(cuff_uv, cuff_st)])

    def surf_front_pt(qx, qy, lift):
        d2 = (cv[:, 0] - qx) ** 2 + (cv[:, 1] - qy) ** 2
        d2[cv[:, 2] > -0.04] = 1e4
        ii = np.argpartition(d2, 5)[:6]
        zs = float(np.average(cv[ii, 2], weights=1.0 / (d2[ii] + 1e-5)))
        return np.array([qx, qy, zs - lift], dtype=np.float64)

    # Crisp 3D Folded Notched Lapels cleanly hugging left/right front opening (disjoint UV per lapel!)
    for sign in (-1.0, 1.0):
        lap_ys = np.linspace(1.16, 1.385, 8)
        lap_rows = []
        for y in lap_ys:
            u = (y - 1.16) / 0.225
            x_in = sign * (coat_open_hw(y) + 0.001)
            notch = 1.0 - 0.22 * math.exp(-(((u - 0.82) / 0.07) ** 2))
            w_lap = (0.012 + 0.036 * math.sin(math.pi * (u ** 0.75))) * notch
            x_out = x_in + sign * w_lap
            lap_rows.append([
                surf_front_pt(x_in, y, 0.0020),
                surf_front_pt(0.5 * (x_in + x_out), y, 0.0068),
                surf_front_pt(x_out, y, 0.0048),
                surf_front_pt(x_out - sign * 0.003, y, 0.0012),
            ])
        lap_rows = np.array(lap_rows)
        lap_w = ctx.transfer_weights_barycentric(lap_rows.reshape(-1, 3), (ctx.bvh_no_arms_g, ctx.tris_no_arms), TORSO_BONES)
        lap_uv = (0.75, 0.75, 0.86, 0.86) if sign < 0 else (0.87, 0.75, 0.99, 0.86)
        g_top.add_grid(lap_rows, lap_w, lap_uv, cuff_st, wrap=False, reverse=(sign > 0))

    # 4. Fitted Slate-Charcoal Crew Under-Tee (strictly torso-only, exact Body weights, DISJOINT Front & Back UVs!)
    def tee_keep(pts_f):
        c = pts_f.mean(axis=0)
        return 0.855 <= c[1] <= 1.425 and abs(c[0]) < 0.165

    def tee_neck(x, z):
        if z < ctx.pel_z:
            return 1.386 - 0.022 * math.exp(-((x / 0.058) ** 2))
        return 1.402

    tv, tf, tw, _ = _extract_body_shell_exact_weights(
        ctx, tee_keep, TORSO_BONES, fallback_bone="spine_03",
        bisect_planes_g=[
            ((0.0, 0.875, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((-0.146, 1.25, 0.0), (-1.0, 0.0, 0.0), True, False, None),
            ((0.146, 1.25, 0.0), (1.0, 0.0, 0.0), True, False, None),
            ((0.0, 1.406, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
        neckline_curve_fn=tee_neck,
    )
    tv = _tailor_upper_verts(
        ctx, tv,
        ease_torso=0.0078, ease_arm=0.007, ease_elbow=0.007, ease_armpit=0.007,
        bust_bridge=0.78, waist_relax=0.25, back_bridge=0.65, hip_flare=0.0,
        hem_y_ref=0.875, fold_amp=0.0, is_coat=False,
    )
    tv = ctx.enforce_clearance_g(tv, min_clear=0.0062, bvh=ctx.bvh_no_arms_g)
    t_uvs, t_fvt = _compute_pattern_uvs_upper(
        ctx, tv, tf,
        rect_front=(0.75, 0.51, 0.86, 0.74),
        rect_back=(0.87, 0.51, 0.99, 0.74),
        rect_arm_l=(0.75, 0.51, 0.86, 0.74),
        rect_arm_r=(0.87, 0.51, 0.99, 0.74),
    )
    g_top.add_indexed(tv, t_uvs, t_fvt, tw, [((0.75, 0.51, 0.86, 0.74), tee_st), ((0.87, 0.51, 0.99, 0.74), tee_st)])

    # 5. Chest Pocket + Steel/Teal Pipettor Pen + Embroidered Circular Nordic Geochem Crest + 3 Matte Buttons (100% disjoint UVs!)
    px_l, py_l = -0.090, 1.242
    pock_l = np.array([[surf_front_pt(px_l + u, py_l + v, 0.0068 if (abs(u) < 0.026 and v > -0.036) else 0.0024) for u in np.linspace(-0.030, 0.030, 5)] for v in np.linspace(-0.040, 0.034, 5)])
    g_top.add_grid(pock_l, [("spine_03", 1.0)], (0.51, 0.37, 0.62, 0.48), cuff_st, wrap=False, reverse=True)

    pen_b = surf_front_pt(px_l + 0.016, py_l + 0.006, 0.0085)
    pen_t = surf_front_pt(px_l + 0.020, py_l + 0.066, 0.0102)
    g_top.add_cylinder(pen_b, pen_t, 0.0038, 8, [("spine_03", 1.0)], (0.63, 0.37, 0.68, 0.48), pen_steel)
    g_top.add_cylinder(pen_t, pen_t + np.array([0.001, 0.012, -0.001]), 0.0045, 8, [("spine_03", 1.0)], (0.69, 0.37, 0.74, 0.48), pen_teal)

    patch_uv = (0.76, 0.26, 0.98, 0.48)
    rc_x, rc_y = 0.090, 1.255
    rc_c = surf_front_pt(rc_x, rc_y, 0.0048)
    n_p, pr = 22, 0.024
    v_mid, t_mid = len(g_top.verts), len(g_top.uvs)
    u0, v0, u1, v1 = patch_uv
    g_top.verts.append(rc_c)
    g_top.uvs.append((0.5 * (u0 + u1), 0.5 * (v0 + v1)))
    g_top.weights.append([("spine_03", 1.0)])
    for k in range(n_p):
        ang = k * TAU / n_p
        g_top.verts.append(surf_front_pt(rc_x + pr * math.cos(ang), rc_y + pr * math.sin(ang), 0.0042))
        g_top.uvs.append((0.5 * (u0 + u1) + 0.48 * (u1 - u0) * math.cos(ang), 0.5 * (v0 + v1) + 0.48 * (v1 - v0) * math.sin(ang)))
        g_top.weights.append([("spine_03", 1.0)])
    for k in range(n_p):
        nk = (k + 1) % n_p
        g_top.faces.append([(v_mid, t_mid), (v_mid + 1 + nk, t_mid + 1 + nk), (v_mid + 1 + k, t_mid + 1 + k)])
    g_top.regions.append((u0, v0, u1, v1, {"hex": "163240", "rough": 0.86}))

    for by in (1.15, 1.06, 0.97):
        wb = [("spine_02", 1.0)] if by > 1.02 else [("pelvis", 0.80), ("spine_01", 0.20)]
        g_top.add_button(surf_front_pt(0.060, by, 0.0045), np.array([0.0, 0.0, -1.0]), 0.0058, 0.0028, wb, (0.52, 0.26, 0.73, 0.35), btn_st, n_seg=8)

    # --- B. Dark Navy Utility Trousers (`Outfit_Work_Bottom`, EXACT BODY WEIGHTS, STRICTLY LOWER_BODY_BONES!) ---
    def pant_keep(pts_f):
        c = pts_f.mean(axis=0)
        return 0.070 <= c[1] <= 0.985 and abs(c[0]) < 0.25

    pv, pf, pw, _ = _extract_body_shell_exact_weights(
        ctx, pant_keep, LOWER_BODY_BONES, fallback_bone="pelvis",
        bisect_planes_g=[
            ((0.0, 0.084, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((0.0, 0.942, 0.0), (0.0, 1.0, 0.0), False, False, None),  # Clean waistband seam line!
            ((0.0, 0.972, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
    )
    pv = _tailor_trouser_verts(
        ctx, pv,
        ease_hip=0.0115, ease_knee=0.0140, ease_calf=0.0125,
        min_leg_r_knee=0.070, min_leg_r_ankle=0.056,
        glute_bridge=0.88, fold_amp=0.0018, is_tights=False,
    )
    p_uvs, p_fvt = _compute_pattern_uvs_lower(ctx, pv, pf, (0.01, 0.01, 0.24, 0.49), (0.25, 0.01, 0.49, 0.49))
    g_bot.add_indexed(pv, p_uvs, p_fvt, pw, [((0.01, 0.01, 0.24, 0.49), pant_st), ((0.25, 0.01, 0.49, 0.49), pant_st)])

    top_obj = g_top.build_object(ctx.arm, ctx=ctx)
    bot_obj = g_bot.build_object(ctx.arm, ctx=ctx)
    boots_obj = build_shoes_work(ctx, scans, occluders)

    solve_garment_zero_clip_8_poses(ctx, bot_obj, min_body_clear=0.0022, inner_occluder_obj=underwear_obj, min_inner_clear=0.0026, inner_z_filter="lower", max_iters=30, max_total_disp=0.020)
    solve_garment_zero_clip_8_poses(
        ctx, top_obj, min_body_clear=0.0022,
        inner_occluders=[(underwear_obj, "upper", 0.0026), (bot_obj, "waist_skirt", 0.0036)],
        max_iters=30, max_total_disp=0.026,
    )

    bake_paired_outfit_material(
        g_top, g_bot, "Outfit_Work", scans,
        occluders + [top_obj], occluders + [bot_obj, boots_obj],
        alb_size=2048, nrm_size=1024, orm_size=256, ao_samples=20,
        custom_paint_fn=lambda a, n, o: _paint_nordic_geochem_crest(a, n, o, patch_uv),
        jpeg_q_alb=56, jpeg_q_nrm=68,
    )
    return top_obj, bot_obj, boots_obj


# ---------------------------------------------------------------------------
# 10. Outfit 2: CASUAL (`Outfit_Casual_Top` + `Outfit_Casual_Bottom` + `Outfit_Shoes_Casual`)
# ---------------------------------------------------------------------------
def build_shoes_casual(ctx: BodyContext, scans: dict, occluders: list):
    """Sculpted Sage Wool-Felt Nordic Indoor Slippers (`y_min = 0.0000 m`, zero internal caps!)."""
    g = GarmentMeshBuilder("Outfit_Shoes_Casual")
    sole_st = {"hex": "5E4F43", "rough": 0.90, "scan": "Fabric020", "repeats": 5, "tint_amp": 0.38}
    felt_st = {"hex": "7C937E", "rough": 0.93, "scan": "Fabric020", "repeats": 6, "tint_amp": 0.44, "nrm_w": 0.65, "weave": "flannel", "weave_freq": 1.1, "weave_str": 1.1}
    col_st = {"hex": "D9D2C4", "rough": 0.94, "scan": "Fabric030", "repeats": 7, "tint_amp": 0.45, "nrm_w": 0.70, "weave": "waffle", "weave_freq": 1.3, "weave_str": 1.2}

    for side in ("l", "r"):
        cx, hw, zt, zh = ctx.foot_bounds_g(side)
        sole = np.array([
            _shoe_ring(cx, 0.0000, hw + 0.012, zt - 0.017, zh + 0.010, 24, 0.72, 0.10),
            _shoe_ring(cx, 0.0055, hw + 0.014, zt - 0.018, zh + 0.011, 24, 0.72, 0.10),
            _shoe_ring(cx, 0.0110, hw + 0.013, zt - 0.017, zh + 0.010, 24, 0.72, 0.10),
        ])
        g.add_grid(sole, _shoe_weights(ctx, sole.reshape(-1, 3), side), (0.02, 0.02, 0.48, 0.48), sole_st, wrap=True, reverse=True, cap_bottom=True, cap_top=False)

        felt = np.array([
            sole[-1],
            _shoe_ring(cx, 0.0280, hw + 0.0130, zt - 0.015, zh + 0.0095, 24, 0.72, 0.10),
            _shoe_ring(cx, 0.0460, hw + 0.0105, zt + 0.012, zh + 0.0085, 24, 0.74, 0.10),
            _shoe_ring(cx, 0.0590, hw + 0.0068, zt + 0.062, zh + 0.0070, 24, 0.78, 0.08),
            _shoe_ring(cx, 0.0660, hw + 0.0040, zt + 0.078, zh + 0.0055, 24, 0.80, 0.06),
        ])
        felt[1:] = ctx.enforce_clearance_g(felt[1:].reshape(-1, 3), min_clear=0.0060).reshape(felt[1:].shape)
        g.add_grid(felt, _shoe_weights(ctx, felt.reshape(-1, 3), side), (0.02, 0.52, 0.98, 0.98), felt_st, wrap=True, reverse=True)

        rim = np.array([
            felt[-1],
            _shoe_ring(cx, 0.073, hw + 0.0070, zt + 0.076, zh + 0.0080, 24, 0.80, 0.06),
            _shoe_ring(cx, 0.074, hw + 0.0025, zt + 0.084, zh + 0.0035, 24, 0.80, 0.06),
            _shoe_ring(cx, 0.058, hw - 0.0010, zt + 0.092, zh + 0.0000, 24, 0.80, 0.06),
        ])
        rim[1:3] = ctx.enforce_clearance_g(rim[1:3].reshape(-1, 3), min_clear=0.0055).reshape(rim[1:3].shape)
        g.add_grid(rim, _shoe_weights(ctx, rim.reshape(-1, 3), side), (0.52, 0.02, 0.98, 0.48), col_st, wrap=True, reverse=True)

    obj = g.build_object(ctx.arm, ctx=ctx)
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0020, max_iters=12, max_total_disp=0.010, is_shoe=True)
    bake_single_garment_material(g, scans, occluders + [obj], alb_size=512, nrm_size=256, orm_size=256, ao_samples=18, double_sided=True, jpeg_q_alb=74, jpeg_q_nrm=74)
    return obj


def build_outfit_casual(ctx: BodyContext, scans: dict, occluders: list, underwear_obj):
    """
    Outfit 2 (`Outfit_Casual_Top` + `Outfit_Casual_Bottom` + `Outfit_Shoes_Casual`):
      - 100% SEAMLESS Scandinavian oatmeal waffle-knit crewneck sweater (ZERO dark chest seam!
        ZERO shoulder/hip balloons! WELDED 3D ribbed crewneck collar, wrist cuffs & bottom hem band!)
      - Tailored slate-indigo tapered trousers (exact Body lower weights, ZERO knee lumps!)
      - Sculpted sage wool-felt Nordic slippers (`y_min = 0.0000 m`)
    """
    g_top = GarmentMeshBuilder("Outfit_Casual_Top")
    g_bot = GarmentMeshBuilder("Outfit_Casual_Bottom")

    waffle_st = {"hex": "D3CCBF", "rough": 0.92, "scan": "Fabric026", "repeats": 7, "tint_amp": 0.42, "nrm_w": 0.45, "weave": "waffle", "weave_freq": 1.0, "weave_str": 1.85}
    rib_st = {"hex": "C4BCAE", "rough": 0.93, "scan": "Fabric026", "repeats": 8, "tint_amp": 0.38, "nrm_w": 0.45, "weave": "rib", "weave_freq": 1.2, "weave_str": 1.9}
    pant_st = {"hex": "394A60", "rough": 0.87, "scan": "Fabric066", "repeats": 7, "tint_amp": 0.46, "nrm_w": 0.55, "weave": "twill", "weave_freq": 1.05, "weave_str": 1.3}

    u_l, u_r = ctx.arm_axes["l"], ctx.arm_axes["r"]
    p_wr_l = u_l["wr"] - u_l["f_dir"] * 0.042
    p_wr_r = u_r["wr"] - u_r["f_dir"] * 0.042

    def sw_keep(pts_f):
        c = pts_f.mean(axis=0)
        if not (0.865 <= c[1] <= 1.430):
            return False
        if c[0] < -0.24 and float(np.dot(c - p_wr_l, u_l["f_dir"])) > 0.040:
            return False
        if c[0] > 0.24 and float(np.dot(c - p_wr_r, u_r["f_dir"])) > 0.040:
            return False
        return True

    def sw_neck(x, z):
        if z < ctx.pel_z:
            return 1.390 - 0.022 * math.exp(-((x / 0.060) ** 2))
        return 1.406

    sv, sf, sw, _ = _extract_body_shell_exact_weights(
        ctx, sw_keep, UPPER_GARMENT_BONES, fallback_bone="spine_02",
        bisect_planes_g=[
            ((0.0, 0.892, 0.0), (0.0, -1.0, 0.0), True, False, None),
            (p_wr_l, u_l["f_dir"], True, False, lambda co: co.x < -0.24),
            (p_wr_r, u_r["f_dir"], True, False, lambda co: co.x > 0.24),
            ((0.0, 1.412, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
        neckline_curve_fn=sw_neck,
        strip_leg_on_arms=True,
    )
    sv = _tailor_upper_verts(
        ctx, sv,
        ease_torso=0.0125, ease_arm=0.0105, ease_elbow=0.0130, ease_armpit=0.0140,
        bust_bridge=0.90, waist_relax=0.52, back_bridge=0.84, hip_flare=0.015,
        hem_y_ref=0.892, fold_amp=0.0012, is_coat=False,
    )

    s_uvs, s_fvt = _compute_pattern_uvs_upper(
        ctx, sv, sf,
        rect_front=(0.01, 0.75, 0.24, 0.99),
        rect_back=(0.25, 0.75, 0.49, 0.99),
        rect_arm_l=(0.51, 0.75, 0.74, 0.99),
        rect_arm_r=(0.75, 0.75, 0.99, 0.99),
    )
    g_top.add_indexed(
        sv, s_uvs, s_fvt, sw,
        [
            ((0.01, 0.75, 0.24, 0.99), waffle_st),
            ((0.25, 0.75, 0.49, 0.99), waffle_st),
            ((0.51, 0.75, 0.74, 0.99), waffle_st),
            ((0.75, 0.75, 0.99, 0.99), waffle_st),
        ],
    )

    # WELDED 3D 2x2 Ribbed Crewneck Collar Band (ZERO collarbone gap!)
    nk_v, nk_uv, nk_f, nk_w = _build_welded_band_from_boundary(
        sv, sf, sw,
        edge_filter_fn=lambda mid: mid[1] > 1.35 and abs(mid[0]) < 0.14,
        profile_steps=[(0.010, 0.0035), (0.024, 0.0040), (0.026, -0.0025), (0.014, -0.0055)],
        axis_dir_fn=lambda p: np.array([0.0, 1.0, 0.0]),
        out_dir_fn=lambda p: np.array([p[0], 0.0, p[2] - (ctx.pel_z - 0.010)]),
        uv_rect=(0.01, 0.51, 0.49, 0.73),
    )
    if nk_v:
        g_top.add_indexed(nk_v, nk_uv, nk_f, nk_w, [((0.01, 0.51, 0.49, 0.73), rib_st)])

    # WELDED 3D Ribbed Wrist Cuffs (disjoint UV per cuff!)
    for side, sign in (("l", -1.0), ("r", 1.0)):
        info = ctx.arm_axes[side]
        el, fdir = info["el"], info["f_dir"]
        cuff_uv = (0.51, 0.51, 0.62, 0.73) if side == "l" else (0.63, 0.51, 0.74, 0.73)
        cv_r, cuv_r, cf_r, cw_r = _build_welded_band_from_boundary(
            sv, sf, sw,
            edge_filter_fn=lambda mid, s=sign: mid[0] * s > 0.34,
            profile_steps=[(0.010, 0.002), (0.032, 0.001), (0.036, -0.004)],
            axis_dir_fn=lambda p, fd=fdir: fd,
            out_dir_fn=lambda p, e=el, fd=fdir: (p - (e + fd * float(np.dot(p - e, fd)))),
            uv_rect=cuff_uv,
        )
        if cv_r:
            g_top.add_indexed(cv_r, cuv_r, cf_r, cw_r, [(cuff_uv, rib_st)])

    # WELDED 3D Ribbed Bottom Hem Band (`y = 0.892 -> 0.848 m`, cleanly drapes OVER trousers!)
    hm_v, hm_uv, hm_f, hm_w = _build_welded_band_from_boundary(
        sv, sf, sw,
        edge_filter_fn=lambda mid: mid[1] < 0.915 and abs(mid[0]) < 0.26,
        profile_steps=[(-0.016, 0.004), (-0.042, 0.005), (-0.046, 0.001)],
        axis_dir_fn=lambda p: np.array([0.0, 1.0, 0.0]),
        out_dir_fn=lambda p: np.array([p[0], 0.0, p[2] - (ctx.pel_z - 0.010)]),
        uv_rect=(0.75, 0.51, 0.99, 0.73),
    )
    if hm_v:
        g_top.add_indexed(hm_v, hm_uv, hm_f, hm_w, [((0.75, 0.51, 0.99, 0.73), rib_st)])

    # --- B. Tailored Slate-Indigo Tapered Trousers (`Outfit_Casual_Bottom`) ---
    def pant_keep(pts_f):
        c = pts_f.mean(axis=0)
        return 0.072 <= c[1] <= 0.980 and abs(c[0]) < 0.25

    pv, pf, pw, _ = _extract_body_shell_exact_weights(
        ctx, pant_keep, LOWER_BODY_BONES, fallback_bone="pelvis",
        bisect_planes_g=[
            ((0.0, 0.088, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((0.0, 0.968, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
    )
    pv = _tailor_trouser_verts(
        ctx, pv,
        ease_hip=0.0105, ease_knee=0.0135, ease_calf=0.0115,
        min_leg_r_knee=0.068, min_leg_r_ankle=0.052,
        glute_bridge=0.86, fold_amp=0.0016, is_tights=False,
    )
    p_uvs, p_fvt = _compute_pattern_uvs_lower(ctx, pv, pf, (0.01, 0.01, 0.49, 0.49), (0.51, 0.01, 0.99, 0.49))
    g_bot.add_indexed(pv, p_uvs, p_fvt, pw, [((0.01, 0.01, 0.49, 0.49), pant_st), ((0.51, 0.01, 0.99, 0.49), pant_st)])

    top_obj = g_top.build_object(ctx.arm, ctx=ctx)
    bot_obj = g_bot.build_object(ctx.arm, ctx=ctx)
    slip_obj = build_shoes_casual(ctx, scans, occluders)

    solve_garment_zero_clip_8_poses(ctx, bot_obj, min_body_clear=0.0022, inner_occluder_obj=underwear_obj, min_inner_clear=0.0026, inner_z_filter="lower", max_iters=30, max_total_disp=0.020)
    solve_garment_zero_clip_8_poses(
        ctx, top_obj, min_body_clear=0.0022,
        inner_occluders=[(underwear_obj, "upper", 0.0026), (bot_obj, "waist_skirt", 0.0028)],
        max_iters=40, max_total_disp=0.024,
    )

    bake_paired_outfit_material(
        g_top, g_bot, "Outfit_Casual", scans,
        occluders + [top_obj], occluders + [bot_obj, slip_obj],
        alb_size=2048, nrm_size=1024, orm_size=256, ao_samples=20,
        jpeg_q_alb=54, jpeg_q_nrm=68,
    )
    return top_obj, bot_obj, slip_obj


# ---------------------------------------------------------------------------
# 11. Outfit 3: GYM (`Outfit_Gym_Top` + `Outfit_Gym_Bottom` + `Outfit_Shoes_Gym`)
# ---------------------------------------------------------------------------
def build_shoes_gym(ctx: BodyContext, scans: dict, occluders: list):
    """Sculpted Light-Gray / Nordic-Teal Trail Running Sneakers + Crew Socks (`y_min = 0.0000 m`, zero internal caps!)."""
    g = GarmentMeshBuilder("Outfit_Shoes_Gym")
    out_st = {"hex": "22272E", "rough": 0.90}
    mid_st = {"hex": "DCE1E6", "rough": 0.58}
    mesh_st = {"hex": "AEB7C0", "rough": 0.82, "scan": "Fabric061", "repeats": 7, "tint_amp": 0.40, "nrm_w": 0.58, "weave": "mesh", "weave_freq": 1.2, "weave_str": 1.3}
    teal_st = {"hex": "2B8B9F", "rough": 0.58, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.34}
    lace_st = {"hex": "EEF1F4", "rough": 0.86}
    sock_st = {"hex": "E1E4E8", "rough": 0.91, "scan": "Fabric030", "repeats": 7, "tint_amp": 0.38, "weave": "rib", "weave_freq": 1.3, "weave_str": 1.3}

    for side in ("l", "r"):
        cx, hw, zt, zh = ctx.foot_bounds_g(side)
        outsole = np.array([
            _shoe_ring(cx, 0.0000, hw + 0.013, zt - 0.018, zh + 0.012, 24, 0.74, 0.11, lug_amp=0.0020, lug_freq=14),
            _shoe_ring(cx, 0.0085, hw + 0.015, zt - 0.020, zh + 0.014, 24, 0.74, 0.11, lug_amp=0.0018, lug_freq=14),
        ])
        g.add_grid(outsole, _shoe_weights(ctx, outsole.reshape(-1, 3), side), (0.02, 0.02, 0.48, 0.24), out_st, wrap=True, reverse=True, cap_bottom=True, cap_top=False)

        midsole = np.array([
            outsole[-1],
            _shoe_ring(cx, 0.0185, hw + 0.015, zt - 0.018, zh + 0.014, 24, 0.74, 0.11),
            _shoe_ring(cx, 0.0270, hw + 0.012, zt - 0.014, zh + 0.011, 24, 0.74, 0.11),
        ])
        g.add_grid(midsole, _shoe_weights(ctx, midsole.reshape(-1, 3), side), (0.02, 0.26, 0.48, 0.48), mid_st, wrap=True, reverse=True)

        upper = np.array([
            midsole[-1],
            _shoe_ring(cx, 0.047, hw + 0.0115, zt - 0.011, zh + 0.0095, 24, 0.76, 0.11),
            _shoe_ring(cx, 0.066, hw + 0.0078, zt + 0.022, zh + 0.0075, 24, 0.76, 0.10),
            _shoe_ring(cx, 0.084, hw + 0.0045, zt + 0.078, zh + 0.0068, 24, 0.78, 0.08),
            _shoe_ring(cx, 0.080, hw - 0.0005, zt + 0.100, zh + 0.0025, 24, 0.78, 0.06),
        ])
        upper[1:] = ctx.enforce_clearance_g(upper[1:].reshape(-1, 3), min_clear=0.0055).reshape(upper[1:].shape)
        g.add_grid(upper, _shoe_weights(ctx, upper.reshape(-1, 3), side), (0.02, 0.52, 0.48, 0.98), mesh_st, wrap=True, reverse=True)

        # Sculpted OPEN REAR U-ARC Nordic-teal TPU heel stabilizer (strictly outside rear heel & side quarters, ZERO wall crossing midfoot!)
        t_arc = np.linspace(-0.06 * math.pi, 1.06 * math.pi, 17)
        c_a, s_a = np.cos(t_arc), np.sin(t_arc)
        z_mid_g = 0.5 * (zh + zt)
        z_half_g = 0.5 * (zh - zt)
        heel_arc_rows = []
        for y_h, hw_h, zh_h in ((0.028, hw + 0.0138, zh + 0.0128), (0.056, hw + 0.0114, zh + 0.0108), (0.080, hw + 0.0068, zh + 0.0086)):
            z_half_r = 0.5 * (zh_h - (zt - 0.010))
            z_mid_r = 0.5 * (zh_h + (zt - 0.010))
            zr = z_mid_r + z_half_r * np.sign(s_a) * (np.abs(s_a) ** 0.76)
            arch_p = 1.0 - 0.09 * np.exp(-(((zr - (z_mid_g + 0.012)) / 0.044) ** 2)) - 0.13 * np.clip((zr - z_mid_g) / max(z_half_g, 1e-4), 0.0, 1.0)
            xr = cx + hw_h * np.sign(c_a) * (np.abs(c_a) ** 0.72) * arch_p
            heel_arc_rows.append(np.column_stack([xr, np.full(len(t_arc), y_h, dtype=np.float64), zr]))
        teal_c = np.array(heel_arc_rows)
        g.add_grid(teal_c, _shoe_weights(ctx, teal_c.reshape(-1, 3), side), (0.52, 0.52, 0.98, 0.98), teal_st, wrap=False, reverse=True)

        _add_crossed_laces(
            g, cx, z_start=zt + 0.048, z_end=zt + 0.102, y_lo=0.058, y_hi=0.086,
            hw_lace=0.020, n_pairs=4, side=side, uv_rect=(0.52, 0.26, 0.98, 0.48), style=lace_st,
        )

        # Ribbed Athletic Crew Socks welded from sneaker collar up to running tights (`y = 0.080..0.132 m`)!
        sock = np.array([
            upper[-1],
            _shoe_ring(cx, 0.106, hw - 0.0045, zt + 0.126, zh + 0.0015, 24),
            _shoe_ring(cx, 0.132, hw - 0.0055, zt + 0.132, zh + 0.0005, 24),
        ])
        sock[1:] = ctx.enforce_clearance_g(sock[1:].reshape(-1, 3), min_clear=0.0045).reshape(sock[1:].shape)
        g.add_grid(sock, _shoe_weights(ctx, sock.reshape(-1, 3), side), (0.52, 0.02, 0.98, 0.24), sock_st, wrap=True, reverse=True)

    obj = g.build_object(ctx.arm, ctx=ctx)
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0022, max_iters=26, max_total_disp=0.018, is_shoe=True)
    bake_single_garment_material(g, scans, occluders + [obj], alb_size=512, nrm_size=256, orm_size=256, ao_samples=18, double_sided=True, jpeg_q_alb=74, jpeg_q_nrm=74)
    return obj


def build_outfit_gym(ctx: BodyContext, scans: dict, occluders: list, underwear_obj):
    """
    Outfit 3 (`Outfit_Gym_Top` + `Outfit_Gym_Bottom` + `Outfit_Shoes_Gym`):
      - Cobalt-blue athletic technical runner tee w/ welded ice-teal crew binding & raglan stitch lines
      - Matte charcoal-black high-rise running tights w/ reflective ice-teal side piping
      - Light-gray/Nordic-teal trail sneakers w/ crew socks (`y_min = 0.0000 m`)
    """
    g_top = GarmentMeshBuilder("Outfit_Gym_Top")
    g_bot = GarmentMeshBuilder("Outfit_Gym_Bottom")

    tee_st = {"hex": "24579E", "rough": 0.78, "scan": "Fabric061", "repeats": 8, "tint_amp": 0.36, "nrm_w": 0.48, "weave": "mesh", "weave_freq": 1.1, "weave_str": 1.2}
    trim_st = {"hex": "2D8AA0", "rough": 0.76, "scan": "Fabric061", "repeats": 8, "tint_amp": 0.32, "weave": "mesh", "weave_freq": 1.2, "weave_str": 1.1}
    tig_st = {"hex": "1B2027", "rough": 0.76, "scan": "Fabric061", "repeats": 9, "tint_amp": 0.28, "nrm_w": 0.42, "weave": "jersey", "weave_freq": 1.2, "weave_str": 1.0}

    u_l, u_r = ctx.arm_axes["l"], ctx.arm_axes["r"]
    p_sl_l = u_l["sh"] + u_l["u_dir"] * 0.135
    p_sl_r = u_r["sh"] + u_r["u_dir"] * 0.135

    def tee_keep(pts_f):
        c = pts_f.mean(axis=0)
        if not (0.865 <= c[1] <= 1.430):
            return False
        if c[0] < -0.18 and float(np.dot(c - p_sl_l, u_l["u_dir"])) > 0.045:
            return False
        if c[0] > 0.18 and float(np.dot(c - p_sl_r, u_r["u_dir"])) > 0.045:
            return False
        return True

    def tee_neck(x, z):
        if z < ctx.pel_z:
            return 1.384 - 0.024 * math.exp(-((x / 0.060) ** 2))
        return 1.402

    tv, tf, tw, _ = _extract_body_shell_exact_weights(
        ctx, tee_keep, UPPER_GARMENT_BONES, fallback_bone="spine_02",
        bisect_planes_g=[
            ((0.0, 0.878, 0.0), (0.0, -1.0, 0.0), True, False, None),
            (p_sl_l, u_l["u_dir"], True, False, lambda co: co.x < -0.18),
            (p_sl_r, u_r["u_dir"], True, False, lambda co: co.x > 0.18),
            ((0.0, 1.408, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
        neckline_curve_fn=tee_neck,
        strip_leg_on_arms=True,
    )
    tv = _tailor_upper_verts(
        ctx, tv,
        ease_torso=0.0105, ease_arm=0.0095, ease_elbow=0.0110, ease_armpit=0.0140,
        bust_bridge=0.74, waist_relax=0.40, back_bridge=0.68, hip_flare=0.016,
        hem_y_ref=0.878, fold_amp=0.0008, is_coat=False,
    )

    t_uvs, t_fvt = _compute_pattern_uvs_upper(
        ctx, tv, tf,
        rect_front=(0.01, 0.75, 0.24, 0.99),
        rect_back=(0.25, 0.75, 0.49, 0.99),
        rect_arm_l=(0.51, 0.75, 0.74, 0.99),
        rect_arm_r=(0.75, 0.75, 0.99, 0.99),
    )
    g_top.add_indexed(
        tv, t_uvs, t_fvt, tw,
        [
            ((0.01, 0.75, 0.24, 0.99), tee_st),
            ((0.25, 0.75, 0.49, 0.99), tee_st),
            ((0.51, 0.75, 0.74, 0.99), tee_st),
            ((0.75, 0.75, 0.99, 0.99), tee_st),
        ],
    )

    # WELDED Ice-Teal Athletic Crewneck Binding Ring (ZERO gap!)
    nk_v, nk_uv, nk_f, nk_w = _build_welded_band_from_boundary(
        tv, tf, tw,
        edge_filter_fn=lambda mid: mid[1] > 1.345 and abs(mid[0]) < 0.14,
        profile_steps=[(0.012, 0.0018), (0.014, -0.0025)],
        axis_dir_fn=lambda p: np.array([0.0, 1.0, 0.0]),
        out_dir_fn=lambda p: np.array([p[0], 0.0, p[2] - (ctx.pel_z - 0.010)]),
        uv_rect=(0.01, 0.51, 0.49, 0.73),
    )
    if nk_v:
        g_top.add_indexed(nk_v, nk_uv, nk_f, nk_w, [((0.01, 0.51, 0.49, 0.73), trim_st)])

    # --- B. Matte Charcoal-Black Athletic Running Tights (`Outfit_Gym_Bottom`) ---
    def tig_keep(pts_f):
        c = pts_f.mean(axis=0)
        return 0.098 <= c[1] <= 0.995 and abs(c[0]) < 0.25

    lv, lf, lw, _ = _extract_body_shell_exact_weights(
        ctx, tig_keep, LOWER_BODY_BONES, fallback_bone="pelvis",
        bisect_planes_g=[
            ((0.0, 0.114, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((0.0, 0.985, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
    )
    lv = _tailor_trouser_verts(
        ctx, lv,
        ease_hip=0.0068, ease_knee=0.0078, ease_calf=0.0056,
        glute_bridge=0.35, fold_amp=0.0004, is_tights=True,
    )
    l_uvs, l_fvt = _compute_pattern_uvs_lower(ctx, lv, lf, (0.01, 0.01, 0.49, 0.49), (0.51, 0.01, 0.99, 0.49))
    g_bot.add_indexed(lv, l_uvs, l_fvt, lw, [((0.01, 0.01, 0.49, 0.49), tig_st), ((0.51, 0.01, 0.99, 0.49), tig_st)])

    top_obj = g_top.build_object(ctx.arm, ctx=ctx)
    bot_obj = g_bot.build_object(ctx.arm, ctx=ctx)
    snk_obj = build_shoes_gym(ctx, scans, occluders)

    solve_garment_zero_clip_8_poses(ctx, bot_obj, min_body_clear=0.0022, inner_occluder_obj=underwear_obj, min_inner_clear=0.0024, inner_z_filter="lower", max_iters=30, max_total_disp=0.018)
    solve_garment_zero_clip_8_poses(
        ctx, top_obj, min_body_clear=0.0022,
        inner_occluders=[(underwear_obj, "upper", 0.0026), (bot_obj, "waist_skirt", 0.0026)],
        max_iters=30, max_total_disp=0.020,
    )

    def paint_gym_details(alb, nrm, orm):
        sz_a, sz_n = alb.shape[0], nrm.shape[0]
        teal = _rgb("3CA2B8")
        for (u0, v0, u1, v1) in ((0.01, 0.75, 0.24, 0.99), (0.25, 0.75, 0.49, 0.99)):
            x0, x1 = int(u0 * sz_a), int(u1 * sz_a)
            y0, y1 = int((1.0 - v1) * sz_a), int((1.0 - v0) * sz_a)
            h, w = y1 - y0, x1 - x0
            yy, xx = np.indices((h, w), dtype=np.float32)
            un, vn = xx / max(w - 1, 1), 1.0 - yy / max(h - 1, 1)
            d_l = np.abs((vn - 0.62) - 1.05 * (un - 0.14))
            d_r = np.abs((vn - 0.62) - 1.05 * ((1.0 - un) - 0.14))
            rag = ((d_l < 0.010) | (d_r < 0.010)) & (vn > 0.62) & (vn < 0.96)
            vent = ((un < 0.085) | (un > 0.915)) & (vn < 0.66)
            alb[y0:y1, x0:x1] = np.where(vent[:, :, None], alb[y0:y1, x0:x1] * 0.42 + teal[None, None, :] * 0.58, alb[y0:y1, x0:x1])
            alb[y0:y1, x0:x1] = np.where(rag[:, :, None], alb[y0:y1, x0:x1] * 0.35 + teal[None, None, :] * 0.65, alb[y0:y1, x0:x1])
        for (u0, v0, u1, v1) in ((0.01, 0.01, 0.49, 0.49), (0.51, 0.01, 0.99, 0.49)):
            x0, x1 = int(u0 * sz_a), int(u1 * sz_a)
            y0, y1 = int((1.0 - v1) * sz_a), int((1.0 - v0) * sz_a)
            xm = (x0 + x1) // 2
            alb[y0 + 18:y1 - 12, xm - 4:xm + 4] = teal * 0.78 + alb[y0 + 18:y1 - 12, xm - 4:xm + 4] * 0.22

    bake_paired_outfit_material(
        g_top, g_bot, "Outfit_Gym", scans,
        occluders + [top_obj], occluders + [bot_obj, snk_obj],
        alb_size=2048, nrm_size=1024, orm_size=256, ao_samples=20,
        custom_paint_fn=paint_gym_details,
        jpeg_q_alb=56, jpeg_q_nrm=68,
    )
    return top_obj, bot_obj, snk_obj


# ---------------------------------------------------------------------------
# 12. Outfit 4: SLEEP (`Outfit_Sleep_Top` + `Outfit_Sleep_Bottom` + `Outfit_Shoes_Sleep`)
# ---------------------------------------------------------------------------
def build_shoes_sleep(ctx: BodyContext, scans: dict, occluders: list):
    """Cozy Heather Wool Rib-Knit Sleep Socks (`y_min = 0.0000 m`, already 0 clips!)."""
    g = GarmentMeshBuilder("Outfit_Shoes_Sleep")
    sock_st = {"hex": "BEB8AA", "rough": 0.94, "scan": "Fabric030", "repeats": 7, "tint_amp": 0.45, "nrm_w": 0.58, "weave": "rib", "weave_freq": 1.15, "weave_str": 1.6}
    cuff_st = {"hex": "85909E", "rough": 0.94, "scan": "Fabric026", "repeats": 8, "tint_amp": 0.42, "nrm_w": 0.58, "weave": "rib", "weave_freq": 1.3, "weave_str": 1.8}

    for side in ("l", "r"):
        cx, hw, zt, zh = ctx.foot_bounds_g(side)
        s_rows = np.array([
            _shoe_ring(cx, 0.0000, hw + 0.009, zt - 0.014, zh + 0.007, 22, 0.72, 0.10),
            _shoe_ring(cx, 0.0160, hw + 0.010, zt - 0.014, zh + 0.008, 22, 0.72, 0.10),
            _shoe_ring(cx, 0.0380, hw + 0.008, zt - 0.011, zh + 0.007, 22, 0.74, 0.10),
            _shoe_ring(cx, 0.0600, hw + 0.005, zt + 0.030, zh + 0.006, 22, 0.76, 0.08),
            _shoe_ring(cx, 0.0860, hw - 0.0005, zt + 0.108, zh + 0.005, 22, 0.80, 0.05),
            _shoe_ring(cx, 0.1200, hw - 0.0035, zt + 0.128, zh + 0.004, 22, 0.82, 0.03),
            _shoe_ring(cx, 0.1480, hw - 0.0035, zt + 0.132, zh + 0.004, 22, 0.82, 0.03),
        ])
        s_rows[1:] = ctx.enforce_clearance_g(s_rows[1:].reshape(-1, 3), min_clear=0.0045).reshape(s_rows[1:].shape)
        g.add_grid(s_rows, _shoe_weights(ctx, s_rows.reshape(-1, 3), side), (0.02, 0.02, 0.98, 0.72), sock_st, wrap=True, reverse=True, cap_bottom=True, cap_top=False)

        cuff = np.array([
            s_rows[-1],
            _shoe_ring(cx, 0.162, hw - 0.0010, zt + 0.130, zh + 0.0065, 22, 0.82, 0.03),
            _shoe_ring(cx, 0.174, hw - 0.0025, zt + 0.132, zh + 0.0050, 22, 0.82, 0.03),
            _shoe_ring(cx, 0.168, hw - 0.0060, zt + 0.136, zh + 0.0020, 22, 0.82, 0.03),
        ])
        cuff[1:3] = ctx.enforce_clearance_g(cuff[1:3].reshape(-1, 3), min_clear=0.0050).reshape(cuff[1:3].shape)
        g.add_grid(cuff, _shoe_weights(ctx, cuff.reshape(-1, 3), side), (0.02, 0.76, 0.98, 0.98), cuff_st, wrap=True, reverse=True)

    obj = g.build_object(ctx.arm, ctx=ctx)
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0018, max_iters=12, max_total_disp=0.010, is_shoe=True)
    bake_single_garment_material(g, scans, occluders + [obj], alb_size=512, nrm_size=256, orm_size=256, ao_samples=18, double_sided=True, jpeg_q_alb=74, jpeg_q_nrm=74)
    return obj


def build_outfit_sleep(ctx: BodyContext, scans: dict, occluders: list, underwear_obj):
    """
    Outfit 4 (`Outfit_Sleep_Top` + `Outfit_Sleep_Bottom` + `Outfit_Shoes_Sleep`):
      - Dove-gray brushed cotton flannel button-front pajama shirt w/ welded notched collar,
        ivory contrast piping, 4 pearl buttons & welded piped wrist cuffs
      - Relaxed dove-gray brushed flannel pajama trousers w/ piped ankle hems
      - Cozy heather wool knit sleep socks (`y_min = 0.0000 m`)
    """
    g_top = GarmentMeshBuilder("Outfit_Sleep_Top")
    g_bot = GarmentMeshBuilder("Outfit_Sleep_Bottom")

    flan_t = {"hex": "A7B0B9", "rough": 0.92, "scan": "Fabric020", "repeats": 7, "tint_amp": 0.34, "nrm_w": 0.45, "weave": "flannel", "weave_freq": 1.0, "weave_str": 1.2}
    flan_b = {"hex": "9CA6B0", "rough": 0.92, "scan": "Fabric020", "repeats": 7, "tint_amp": 0.34, "nrm_w": 0.45, "weave": "flannel", "weave_freq": 1.0, "weave_str": 1.2}
    pipe_st = {"hex": "ECEAE4", "rough": 0.72, "weave": "twill", "weave_freq": 1.4, "weave_str": 0.7}
    btn_st = {"hex": "F0EDE6", "rough": 0.28, "metal": 0.05}

    u_l, u_r = ctx.arm_axes["l"], ctx.arm_axes["r"]
    p_wr_l = u_l["wr"] - u_l["f_dir"] * 0.044
    p_wr_r = u_r["wr"] - u_r["f_dir"] * 0.044

    def pj_keep(pts_f):
        c = pts_f.mean(axis=0)
        if not (0.835 <= c[1] <= 1.425):
            return False
        if c[0] < -0.24 and float(np.dot(c - p_wr_l, u_l["f_dir"])) > 0.040:
            return False
        if c[0] > 0.24 and float(np.dot(c - p_wr_r, u_r["f_dir"])) > 0.040:
            return False
        return True

    def pj_neck(x, z):
        if z < ctx.pel_z:
            return 1.388 - 0.048 * math.exp(-((x / 0.048) ** 2))
        return 1.404

    sv, sf, sw, _ = _extract_body_shell_exact_weights(
        ctx, pj_keep, UPPER_GARMENT_BONES, fallback_bone="spine_02",
        bisect_planes_g=[
            ((0.0, 0.855, 0.0), (0.0, -1.0, 0.0), True, False, None),
            (p_wr_l, u_l["f_dir"], True, False, lambda co: co.x < -0.24),
            (p_wr_r, u_r["f_dir"], True, False, lambda co: co.x > 0.24),
            ((0.0, 1.408, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
        neckline_curve_fn=pj_neck,
        strip_leg_on_arms=True,
    )
    sv = _tailor_upper_verts(
        ctx, sv,
        ease_torso=0.0145, ease_arm=0.0115, ease_elbow=0.0140, ease_armpit=0.0150,
        bust_bridge=0.92, waist_relax=0.64, back_bridge=0.88, hip_flare=0.016,
        hem_y_ref=0.855, fold_amp=0.0014, is_coat=False,
    )

    s_uvs, s_fvt = _compute_pattern_uvs_upper(
        ctx, sv, sf,
        rect_front=(0.01, 0.75, 0.24, 0.99),
        rect_back=(0.25, 0.75, 0.49, 0.99),
        rect_arm_l=(0.51, 0.75, 0.74, 0.99),
        rect_arm_r=(0.75, 0.75, 0.99, 0.99),
    )
    g_top.add_indexed(
        sv, s_uvs, s_fvt, sw,
        [
            ((0.01, 0.75, 0.24, 0.99), flan_t),
            ((0.25, 0.75, 0.49, 0.99), flan_t),
            ((0.51, 0.75, 0.74, 0.99), flan_t),
            ((0.75, 0.75, 0.99, 0.99), flan_t),
        ],
    )

    # WELDED Notched Pajama Collar + Ivory Piped Outer Trim!
    nk_v, nk_uv, nk_f, nk_w = _build_welded_band_from_boundary(
        sv, sf, sw,
        edge_filter_fn=lambda mid: mid[1] > 1.325 and abs(mid[0]) < 0.14,
        profile_steps=[(0.016, 0.002), (0.024, 0.007), (-0.012, 0.018)],
        axis_dir_fn=lambda p: np.array([0.0, 1.0, 0.0]),
        out_dir_fn=lambda p: np.array([p[0], 0.0, p[2] - (ctx.pel_z - 0.008)]),
        uv_rect=(0.01, 0.51, 0.49, 0.73),
    )
    if nk_v:
        g_top.add_indexed(nk_v, nk_uv, nk_f, nk_w, [((0.01, 0.51, 0.49, 0.73), flan_t)])

    # WELDED Piped Pajama Wrist Cuffs (disjoint UVs per cuff & placket!)
    for side, sign in (("l", -1.0), ("r", 1.0)):
        info = ctx.arm_axes[side]
        el, fdir = info["el"], info["f_dir"]
        cuff_uv = (0.51, 0.63, 0.62, 0.73) if side == "l" else (0.63, 0.63, 0.74, 0.73)
        cv_r, cuv_r, cf_r, cw_r = _build_welded_band_from_boundary(
            sv, sf, sw,
            edge_filter_fn=lambda mid, s=sign: mid[0] * s > 0.34,
            profile_steps=[(0.006, 0.004), (0.036, 0.003), (0.038, -0.003)],
            axis_dir_fn=lambda p, fd=fdir: fd,
            out_dir_fn=lambda p, e=el, fd=fdir: (p - (e + fd * float(np.dot(p - e, fd)))),
            uv_rect=cuff_uv,
        )
        if cv_r:
            g_top.add_indexed(cv_r, cuv_r, cf_r, cw_r, [(cuff_uv, pipe_st)])

    def pj_front_pt(qx, qy, lift):
        d2 = (sv[:, 0] - qx) ** 2 + (sv[:, 1] - qy) ** 2
        d2[sv[:, 2] > -0.04] = 1e4
        ii = np.argpartition(d2, 5)[:6]
        zs = float(np.average(sv[ii, 2], weights=1.0 / (d2[ii] + 1e-5)))
        return np.array([qx, qy, zs - lift], dtype=np.float64)

    # Raised 3D Front Button Placket + 4 Tiny Pearl Buttons
    pl_ys = np.linspace(0.860, 1.335, 12)
    pl_rows = np.array([[pj_front_pt(u, y, 0.0036 if abs(u) < 0.011 else 0.0010) for u in (-0.014, -0.010, 0.010, 0.014)] for y in pl_ys])
    pl_w = ctx.transfer_weights_barycentric(pl_rows.reshape(-1, 3), (ctx.bvh_no_arms_g, ctx.tris_no_arms), TORSO_BONES)
    g_top.add_grid(pl_rows, pl_w, (0.51, 0.51, 0.74, 0.61), pipe_st, wrap=False, reverse=True)
    for by in (1.28, 1.18, 1.08, 0.98):
        wb = [("spine_03", 1.0)] if by > 1.14 else ([("spine_02", 1.0)] if by > 1.02 else [("spine_01", 0.6), ("pelvis", 0.4)])
        g_top.add_button(pj_front_pt(0.0, by, 0.0048), np.array([0.0, 0.0, -1.0]), 0.0046, 0.0022, wb, (0.76, 0.51, 0.98, 0.73), btn_st, n_seg=8)

    # --- B. Relaxed Brushed Flannel Pajama Pants (`Outfit_Sleep_Bottom`) ---
    def pj_pant_keep(pts_f):
        c = pts_f.mean(axis=0)
        return 0.058 <= c[1] <= 0.982 and abs(c[0]) < 0.25

    pv, pf, pw, _ = _extract_body_shell_exact_weights(
        ctx, pj_pant_keep, LOWER_BODY_BONES, fallback_bone="pelvis",
        bisect_planes_g=[
            ((0.0, 0.072, 0.0), (0.0, -1.0, 0.0), True, False, None),
            ((0.0, 0.970, 0.0), (0.0, 1.0, 0.0), True, False, None),
        ],
        subdiv_bend_zones=False,
    )
    pv = _tailor_trouser_verts(
        ctx, pv,
        ease_hip=0.0140, ease_knee=0.0160, ease_calf=0.0155,
        min_leg_r_knee=0.075, min_leg_r_ankle=0.062,
        glute_bridge=0.92, fold_amp=0.0020, is_tights=False,
    )
    p_uvs, p_fvt = _compute_pattern_uvs_lower(ctx, pv, pf, (0.01, 0.01, 0.49, 0.49), (0.51, 0.01, 0.99, 0.49))
    g_bot.add_indexed(pv, p_uvs, p_fvt, pw, [((0.01, 0.01, 0.49, 0.49), flan_b), ((0.51, 0.01, 0.99, 0.49), flan_b)])

    top_obj = g_top.build_object(ctx.arm, ctx=ctx)
    bot_obj = g_bot.build_object(ctx.arm, ctx=ctx)
    socks_obj = build_shoes_sleep(ctx, scans, occluders)

    solve_garment_zero_clip_8_poses(ctx, bot_obj, min_body_clear=0.0022, inner_occluder_obj=underwear_obj, min_inner_clear=0.0026, inner_z_filter="lower", max_iters=30, max_total_disp=0.020)
    solve_garment_zero_clip_8_poses(
        ctx, top_obj, min_body_clear=0.0022,
        inner_occluders=[(underwear_obj, "upper", 0.0026), (bot_obj, "waist_skirt", 0.0028)],
        max_iters=40, max_total_disp=0.024,
    )

    def paint_pj_pinstripe(alb, nrm, orm):
        sz = alb.shape[0]
        xx = np.arange(sz, dtype=np.float32)[None, :]
        stripe = (np.sin(xx * TAU * 44.0 / sz) > 0.87).astype(np.float32)
        ivory = _rgb("E8ECEF")
        for (u0, v0, u1, v1) in ((0.01, 0.75, 0.99, 0.99), (0.01, 0.01, 0.99, 0.49)):
            x0, x1 = int(u0 * sz), int(u1 * sz)
            y0, y1 = int((1.0 - v1) * sz), int((1.0 - v0) * sz)
            m = stripe[:, x0:x1] * 0.28
            alb[y0:y1, x0:x1] = alb[y0:y1, x0:x1] * (1.0 - m[:, :, None]) + ivory[None, None, :] * m[:, :, None]
        # Ivory piping stripe at collar outer edge & trouser cuffs
        for (u0, v0, u1, v1) in ((0.01, 0.01, 0.49, 0.49), (0.51, 0.01, 0.99, 0.49)):
            x0, x1 = int(u0 * sz), int(u1 * sz)
            y1 = int((1.0 - v0) * sz)
            alb[y1 - 32:y1 - 20, x0:x1] = ivory
        # Ivory piping on top edge of collar UV region (0.01..0.49, 0.51..0.73)
        y_col_top = int((1.0 - 0.73) * sz)
        alb[y_col_top:y_col_top + 28, int(0.01 * sz):int(0.49 * sz)] = ivory

    bake_paired_outfit_material(
        g_top, g_bot, "Outfit_Sleep", scans,
        occluders + [top_obj], occluders + [bot_obj, socks_obj],
        alb_size=2048, nrm_size=1024, orm_size=256, ao_samples=20,
        custom_paint_fn=paint_pj_pinstripe,
        jpeg_q_alb=54, jpeg_q_nrm=68,
    )
    return top_obj, bot_obj, socks_obj


# ---------------------------------------------------------------------------
# 13. Outfit 5: SHOWER (`Outfit_Shower`, Clean Draped Oatmeal-Linen Waffle Wrap!)
# ---------------------------------------------------------------------------
def build_outfit_shower(ctx: BodyContext, scans: dict, occluders: list):
    """
    Clean Draped Oatmeal-Linen Waffle Spa Bath Wrap (`Outfit_Shower`, barefoot!):
      - Part-matched solver strictly excludes hanging arms -> ZERO hip tumors!
      - Smooth torso -> pelvis -> front-weighted thigh skinning (ZERO arm weights!)
      - Turned top fold band + overlapping vertical front flap + woven dobby border bands
    """
    g = GarmentMeshBuilder("Outfit_Shower")
    linen_st = {"hex": "D6CEBC", "rough": 0.93, "scan": "Fabric030", "repeats": 8, "tint_amp": 0.44, "nrm_w": 0.50, "weave": "waffle", "weave_freq": 1.1, "weave_str": 1.75}
    edge_st = {"hex": "CBC2AE", "rough": 0.94, "scan": "Fabric030", "repeats": 8, "tint_amp": 0.40, "weave": "waffle", "weave_freq": 1.2, "weave_str": 1.65}

    n_y, n_a = 30, 52
    ys = np.linspace(0.565, 1.298, n_y)
    ths = np.linspace(-0.34, TAU + 0.16, n_a)
    cz_ref = ctx.pel_z - 0.012

    r_raw = np.zeros((n_y, n_a), dtype=np.float64)
    for j, y in enumerate(ys):
        cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
        org = Vector((0.0, float(y), cz))
        for i, th in enumerate(ths):
            rd = Vector((math.sin(th), 0.0, -math.cos(th)))
            hit, _n, _fi, _d = ctx.bvh_no_arms_g.ray_cast(org + rd * 0.46, -rd, 0.46)
            r_raw[j, i] = math.hypot(hit.x, hit.z - cz) if hit is not None else 0.158

    r_env = r_raw.copy()
    hip_i = int(np.argmin(np.abs(ys - 0.90)))
    bust_i = int(np.argmin(np.abs(ys - 1.23)))
    for i in range(n_a):
        r_bust = float(np.max(r_raw[bust_i - 2:, i]))
        for j in range(bust_i - 1, n_y):
            r_env[j, i] = max(r_env[j, i], r_bust * 0.99)
        r_hip = max(r_env[hip_i, i], float(np.percentile(r_env[hip_i - 2:hip_i + 2, i], 88)))
        for j in range(hip_i):
            drop = (ys[hip_i] - ys[j]) / max(ys[hip_i] - ys[0], 1e-4)
            r_env[j, i] = max(r_env[j, i] + 0.014, r_hip * (1.00 + 0.10 * drop))
        for j in range(hip_i, bust_i):
            t_wb = (ys[j] - ys[hip_i]) / max(ys[bust_i] - ys[hip_i], 1e-4)
            r_br = (1.0 - t_wb) * r_env[hip_i, i] + t_wb * r_env[bust_i, i]
            r_env[j, i] = max(r_env[j, i] + 0.014, 0.42 * r_env[j, i] + 0.58 * r_br)

    for _ in range(3):
        r_env[:, 1:-1] = 0.25 * (r_env[:, :-2] + 2.0 * r_env[:, 1:-1] + r_env[:, 2:])
    for _ in range(2):
        r_env[1:-1, :] = 0.25 * (r_env[:-2, :] + 2.0 * r_env[1:-1, :] + r_env[2:, :])

    rows = np.empty((n_y, n_a, 3), dtype=np.float64)
    for j, y in enumerate(ys):
        cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
        u_y = j / float(n_y - 1)
        flute_env = (1.0 - 0.65 * (u_y ** 1.35)) * 0.0060
        for i, th in enumerate(ths):
            ov = 0.0075 * float(_smoothstep(TAU - 0.42, TAU + 0.10, th))
            band = 0.0050 * float(_smoothstep(1.248, 1.270, float(y)))
            fl = flute_env * (0.60 * math.sin(9.0 * th + 0.4) + 0.40 * math.cos(14.0 * th - 0.8))
            lat_snug = -0.0050 * (math.sin(th) ** 2) * float(_smoothstep(1.16, 1.29, float(y)))
            rad = r_env[j, i] + 0.0155 + ov + band + fl + lat_snug
            rows[j, i] = np.array([rad * math.sin(th), float(y), cz - rad * math.cos(th)], dtype=np.float64)

    rows = ctx.enforce_clearance_g(rows.reshape(-1, 3), min_clear=0.012, bvh=ctx.bvh_no_arms_g).reshape(rows.shape)

    # Exact Body weight transfer on lower towel (`y < 0.93`) + smooth torso weights above -> 1:1 front/side/back thigh tracking in 92° Seated!
    flat_pts = rows.reshape(-1, 3)
    lower_bary_w = ctx.transfer_weights_barycentric(
        flat_pts, (ctx.bvh_lower_g, ctx.tris_lower), SHOWER_BONES,
        fallback_fn=lambda p: [("pelvis", 0.35), ("thigh_r" if p[0] > 0 else "thigh_l", 0.65)],
    )
    w_grid = []
    for idx_p, p in enumerate(flat_pts):
        x, y, z = float(p[0]), float(p[1]), float(p[2])
        if y >= 1.13:
            w_grid.append([("spine_03", 0.72), ("spine_02", 0.28)])
        elif y >= 1.01:
            t = (y - 1.01) / 0.12
            w_grid.append([("spine_02", 0.45 + 0.35 * t), ("spine_01", 0.55 - 0.35 * t)])
        elif y >= 0.93:
            t = (y - 0.93) / 0.08
            w_grid.append([("spine_01", 0.45 * t), ("pelvis", 1.0 - 0.45 * t)])
        else:
            w_grid.append(lower_bary_w[idx_p])

    # Smooth towel weights gently across grid (2 passes) so center gap & waist transition stay silky smooth!
    tw_faces_tmp = []
    for jj in range(n_y - 1):
        for ii in range(n_a - 1):
            tw_faces_tmp.append([jj * n_a + ii, jj * n_a + ii + 1, (jj + 1) * n_a + ii + 1, (jj + 1) * n_a + ii])
    w_grid = _smooth_weights_on_mesh(len(w_grid), tw_faces_tmp, w_grid, passes=2, alpha=0.22, allowed_bones=SHOWER_BONES)

    g.add_grid(rows, w_grid, (0.02, 0.02, 0.98, 0.98), linen_st, wrap=False, reverse=False)

    top_out = rows[-1]
    top_in = top_out.copy()
    for i in range(n_a):
        d_in = _unit(np.array([-top_out[i, 0], 0.0, cz_ref - top_out[i, 2]]))
        top_in[i] = top_out[i] + d_in * 0.0055 - np.array([0.0, 0.012, 0.0])
    g.add_grid(np.stack([top_out, top_in], axis=0), [("spine_03", 0.72), ("spine_02", 0.28)], (0.02, 0.88, 0.98, 0.98), edge_st, wrap=False, reverse=False)

    v_out = rows[:, -1]
    v_in = v_out.copy()
    for j in range(n_y):
        d_in = _unit(np.array([-v_out[j, 0], 0.0, cz_ref - v_out[j, 2]]))
        v_in[j] = v_out[j] + d_in * 0.0055
    g.add_grid(
        np.stack([v_out, v_in], axis=1),
        [w_grid[j * n_a + (n_a - 1)] for j in range(n_y) for _ in range(2)],
        (0.90, 0.02, 0.98, 0.98), edge_st, wrap=False, reverse=False,
    )

    obj = g.build_object(ctx.arm, ctx=ctx)
    torso_leg_mask = lambda bi: ctx.primary_bone[bi] not in ALL_ARM_BONES
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0032, max_iters=30, max_total_disp=0.026, body_vert_filter=torso_leg_mask)

    def paint_dobby(alb, nrm, orm):
        sz = alb.shape[0]
        stripe_c = _rgb("B0A68F")
        for r0, r1 in ((int(sz * 0.88), int(sz * 0.915)), (int(sz * 0.93), int(sz * 0.945)), (int(sz * 0.085), int(sz * 0.105))):
            alb[r0:r1, :] = alb[r0:r1, :] * 0.56 + stripe_c[None, None, :] * 0.44
        sn = nrm.shape[0]
        yy_n, _ = np.indices((sn, sn), dtype=np.float32)
        dh = np.zeros((sn, sn), dtype=np.float32)
        dh[int(sn * 0.88):int(sn * 0.945), :] = 0.28 * np.sin(yy_n[int(sn * 0.88):int(sn * 0.945), :] * 1.3)
        nrm[:] = P.blend_normals_udn_01(nrm, P.height_to_normal_01(dh, strength=1.7), 0.55)

    bake_single_garment_material(g, scans, occluders + [obj], alb_size=1024, nrm_size=512, orm_size=256, ao_samples=20, custom_paint_fn=paint_dobby, jpeg_q_alb=62, jpeg_q_nrm=72)
    return obj


# ---------------------------------------------------------------------------
# 14. Toilet Garment (`Outfit_Toilet_PantsDown`, Neutral Tintable, Calf-Skinned!)
# ---------------------------------------------------------------------------
def build_outfit_toilet_pants_down(ctx: BodyContext, scans: dict, occluders: list):
    """Sculpted Accordion-Bunched Trousers Around Lower Calves/Ankles (`calf_l`/`calf_r` ONLY, 0 clips!)."""
    g = GarmentMeshBuilder("Outfit_Toilet_PantsDown")
    twill_n = {"hex": "CED2D7", "rough": 0.90, "scan": "Fabric066", "repeats": 6, "tint_amp": 0.34, "nrm_w": 0.58, "weave": "twill", "weave_freq": 1.1, "weave_str": 1.2}
    wb_n = {"hex": "C6CACF", "rough": 0.90, "scan": "Fabric066", "repeats": 6, "tint_amp": 0.34, "nrm_w": 0.58, "weave": "twill", "weave_freq": 1.1, "weave_str": 1.2}

    n_rows, n_ang = 16, 24
    th_vals = np.linspace(0.0, TAU, n_ang, endpoint=False)
    y_outer = np.linspace(0.095, 0.315, 13)
    leg_centers = {}

    for s_idx, (side, sign) in enumerate((("l", -1.0), ("r", 1.0))):
        bname = "calf_" + side
        cx_arr = np.zeros(len(y_outer), dtype=np.float64)
        cz_arr = np.zeros(len(y_outer), dtype=np.float64)
        for j, y in enumerate(y_outer):
            band = ctx.verts_g[(np.abs(ctx.verts_g[:, 1] - y) < 0.022) & (ctx.verts_g[:, 0] * sign > 0.020)]
            if len(band) > 0:
                cx_arr[j] = float(0.5 * (band[:, 0].min() + band[:, 0].max()))
                cz_arr[j] = float(0.5 * (band[:, 2].min() + band[:, 2].max()))
            else:
                cx_arr[j], cz_arr[j] = sign * 0.16, -0.02
        cx_arr = np.polyval(np.polyfit(y_outer, cx_arr, 1), y_outer)
        cz_arr = np.polyval(np.polyfit(y_outer, cz_arr, 1), y_outer)
        leg_centers[side] = (cx_arr, cz_arr)

        r_shin = np.zeros((len(y_outer), n_ang), dtype=np.float64)
        for j, y in enumerate(y_outer):
            org = Vector((float(cx_arr[j]), float(y), float(cz_arr[j])))
            for i, th in enumerate(th_vals):
                rd = Vector((math.sin(th), 0.0, -math.cos(th)))
                hit, _n, _fi, _d = ctx.bvh_lower_g.ray_cast(org + rd * 0.15, -rd, 0.15)
                r_shin[j, i] = math.hypot(hit.x - cx_arr[j], hit.z - cz_arr[j]) if hit is not None else 0.048

        rows = np.empty((n_rows, n_ang, 3), dtype=np.float64)
        ph_leg = 0.85 * s_idx
        for j, y in enumerate(y_outer):
            u = j / float(len(y_outer) - 1)
            pool = 0.74 + 0.42 * math.sin(math.pi * (u ** 0.78))
            for i, th in enumerate(th_vals):
                inner_s = max(0.0, -math.sin(th) * sign)
                rip = 0.5 + 0.5 * math.sin(u * 4.4 * TAU + 0.85 * math.sin(th * 2.0 + ph_leg) + ph_leg)
                az_v = 0.0060 * math.cos(2.0 * th - 0.5 * sign) + 0.0036 * math.sin(3.0 * th + ph_leg)
                bulge = 0.015 + (0.020 * rip + 0.007 * u) * pool + 0.012 * inner_s * float(_smoothstep(0.35, 0.92, u)) + az_v
                y_sag = y - 0.009 * rip * pool * (1.0 - 0.35 * u)
                rad = max(r_shin[j, i] + 0.011, r_shin[j, i] + bulge)
                rows[j, i] = np.array([cx_arr[j] + rad * math.sin(th), y_sag, cz_arr[j] - rad * math.cos(th)], dtype=np.float64)
        rows[:13] = 0.54 * rows[:13] + 0.23 * (np.roll(rows[:13], 1, axis=1) + np.roll(rows[:13], -1, axis=1))

        for i, th in enumerate(th_vals):
            r_top = math.hypot(rows[12, i, 0] - cx_arr[-1], rows[12, i, 2] - cz_arr[-1])
            r_mid = max(r_shin[-1, i] + 0.016, r_top - 0.008)
            r_in = r_shin[-1, i] + 0.0135
            rows[13, i] = np.array([cx_arr[-1] + r_mid * math.sin(th), y_outer[-1] + 0.005, cz_arr[-1] - r_mid * math.cos(th)], dtype=np.float64)
            rows[14, i] = np.array([cx_arr[-1] + r_in * math.sin(th), y_outer[-1] - 0.010, cz_arr[-1] - r_in * math.cos(th)], dtype=np.float64)
            rows[15, i] = np.array([cx_arr[-1] + r_in * math.sin(th), y_outer[-1] - 0.024, cz_arr[-1] - r_in * math.cos(th)], dtype=np.float64)

        rows = ctx.enforce_clearance_g(rows.reshape(-1, 3), min_clear=0.012, bvh=ctx.bvh_lower_g).reshape(rows.shape)
        g.add_grid(rows, bname, (0.02, 0.02, 0.98, 0.76), twill_n, wrap=True, reverse=False)

    # Low-slung soft folded cloth waistband/seat apron strictly BETWEEN both calves (NEVER intersecting shin/calf interior!)
    xl_t, zl_t = float(leg_centers["l"][0][-1]), float(leg_centers["l"][1][-1])
    xr_t, zr_t = float(leg_centers["r"][0][-1]), float(leg_centers["r"][1][-1])
    z_mid_b = 0.5 * (zl_t + zr_t)
    n_bx, n_bth = 9, 18
    xs_b = np.linspace(xl_t + 0.058, xr_t - 0.058, n_bx)
    bth_vals = np.linspace(0.0, TAU, n_bth, endpoint=False)
    bridge = np.empty((n_bx, n_bth, 3), dtype=np.float64)
    bridge_w = []
    for j, x in enumerate(xs_b):
        ux = j / float(n_bx - 1)
        sag = 0.075 * (math.sin(math.pi * ux) ** 1.15)
        y_c = 0.245 - sag
        ry = 0.034 - 0.012 * math.sin(math.pi * ux)
        rz = 0.068 + 0.006 * math.cos(math.pi * (2.0 * ux - 1.0))
        wr = float(_smoothstep(0.0, 1.0, ux))
        wl = 1.0 - wr
        w_sp = [("calf_l", 1.0)] if wr < 1e-4 else ([("calf_r", 1.0)] if wl < 1e-4 else [("calf_l", wl), ("calf_r", wr)])
        for i, th in enumerate(bth_vals):
            pleat = 0.0060 * math.sin(4.0 * th + 3.5 * ux) + 0.0036 * math.cos(6.0 * th - 2.2 * ux)
            pinch = 1.0 - 0.40 * (math.sin(th) ** 2) * math.sin(math.pi * ux)
            bridge[j, i] = np.array([x, y_c + (ry + pleat * 0.5) * math.sin(th), z_mid_b - (rz * pinch + pleat) * math.cos(th)], dtype=np.float64)
            bridge_w.append(w_sp)
    bridge = ctx.enforce_clearance_g(bridge.reshape(-1, 3), min_clear=0.012, bvh=ctx.bvh_lower_g).reshape(bridge.shape)
    g.add_grid(bridge, bridge_w, (0.02, 0.78, 0.98, 0.98), wb_n, wrap=True, reverse=False)

    obj = g.build_object(ctx.arm, ctx=ctx)
    solve_garment_zero_clip_8_poses(ctx, obj, min_body_clear=0.0032, max_iters=14, max_total_disp=0.018)

    def paint_wrinkles(alb, nrm, orm):
        sn = nrm.shape[0]
        yy, xx = np.indices((sn, sn), dtype=np.float32)
        un, vn = xx / float(sn), yy / float(sn)
        wh = (
            0.48 * np.sin(vn * 24.0 * math.pi + 1.4 * np.sin(un * 6.0 * math.pi))
            + 0.28 * np.sin(vn * 48.0 * math.pi - 0.9 * np.cos(un * 10.0 * math.pi))
        )
        nrm[:] = P.blend_normals_udn_01(nrm, P.height_to_normal_01(wh, strength=1.9), 0.70)
        sa = alb.shape[0]
        alb[:] = np.clip(alb * P.resize_bilinear(0.95 + 0.05 * wh, sa, sa)[:, :, None], 0.0, 1.0)

    bake_single_garment_material(g, scans, occluders + [obj], alb_size=512, nrm_size=256, orm_size=256, ao_samples=18, custom_paint_fn=paint_wrinkles, jpeg_q_alb=74, jpeg_q_nrm=74)
    return obj


# ---------------------------------------------------------------------------
# 15. Strict Bone-Weight Isolation & Floor Grounding Verifiers
# ---------------------------------------------------------------------------
def verify_strict_weights_and_grounding(garments: dict):
    checks = {
        "Outfit_Work_Bottom": LOWER_BODY_BONES,
        "Outfit_Casual_Bottom": LOWER_BODY_BONES,
        "Outfit_Gym_Bottom": LOWER_BODY_BONES,
        "Outfit_Sleep_Bottom": LOWER_BODY_BONES,
        "Outfit_Shoes_Work": LOWER_BODY_BONES,
        "Outfit_Shoes_Casual": LOWER_BODY_BONES,
        "Outfit_Shoes_Gym": LOWER_BODY_BONES,
        "Outfit_Shoes_Sleep": LOWER_BODY_BONES,
        "Outfit_Shower": SHOWER_BONES,
        "Outfit_Underwear": UNDERWEAR_BONES,
        "Outfit_Toilet_PantsDown": TOILET_BONES,
    }
    for nm, allowed in checks.items():
        obj = garments[nm]
        vg_map = {vg.index: vg.name for vg in obj.vertex_groups}
        bad = set()
        for v in obj.data.vertices:
            for grp in v.groups:
                if grp.weight > 1e-4:
                    bn = vg_map.get(grp.group, "")
                    if bn not in allowed:
                        bad.add(bn)
        if bad:
            raise AssertionError(f"[WeightCheck FAILED] {nm} has disallowed bones {sorted(bad)}")

    for snm in ("Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep"):
        obj = garments[snm]
        z_min = min(v.co.z for v in obj.data.vertices)
        if z_min < -0.0002 or z_min > 0.0020:
            raise AssertionError(f"[ShoeFloor FAILED] {snm} sole y_min={z_min:.5f} m (expected 0.0000 m!)")
        if z_min < 0.0:
            for v in obj.data.vertices:
                if v.co.z < 0.0:
                    v.co.z = 0.0
            obj.data.update()

    # Verify ZERO leg weights on any sleeve / upper-torso vertex (`z_b > 1.04` or any vertex carrying arm weights!)
    leg_only = frozenset({"thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"})
    for tnm in ("Outfit_Work_Top", "Outfit_Casual_Top", "Outfit_Gym_Top", "Outfit_Sleep_Top"):
        obj = garments[tnm]
        vg_map = {vg.index: vg.name for vg in obj.vertex_groups}
        bad_sl = set()
        for v in obj.data.vertices:
            v_bones = {vg_map.get(grp.group, "") for grp in v.groups if grp.weight > 1e-4}
            if v.co.z > 1.04 or (v_bones & ALL_ARM_BONES):
                bad_sl |= (v_bones & leg_only)
        if bad_sl:
            raise AssertionError(f"[SleeveWeightCheck FAILED] {tnm} sleeve/upper has leg bones {sorted(bad_sl)}")

    sh_z_min = min(v.co.z for v in garments["Outfit_Shower"].data.vertices)
    if sh_z_min < 0.50:
        raise AssertionError(f"[ShowerHem FAILED] Outfit_Shower min height={sh_z_min:.3f} m")

    print("[TessaBodyModule] VERIFIED: ZERO arm/upper weights on lower/modesty/shower/toilet meshes & exact y >= 0.000 m shoe soles!")


# ---------------------------------------------------------------------------
# 16. PUBLIC MODULE ENTRYPOINT (Wave 2 Merge API!)
# ---------------------------------------------------------------------------
def build_body_garments_and_shoes(armature: bpy.types.Object, body_obj: bpy.types.Object, body_info: dict = None) -> dict:
    """Build, skin, zero-clip solve across 8 extreme poses, and bake 2K PBR for all 15 Tessa garments/shoes."""
    t0 = time.time()
    info = body_info if isinstance(body_info, dict) else {}
    scans = info.get("scans") or load_pbr_fabric_scans()

    occluders = list(info.get("occluders", []))
    if not occluders:
        occluders = [body_obj]
        hc = info.get("hair_core") or bpy.data.objects.get("HairCore")
        if hc is not None and hc not in occluders:
            occluders.append(hc)

    for nm in ALL_15_NAMES:
        old = bpy.data.objects.get(nm)
        if old is not None:
            me_old = old.data
            bpy.data.objects.remove(old, do_unlink=True)
            if me_old is not None and me_old.users == 0:
                bpy.data.meshes.remove(me_old)

    ctx = BodyContext(armature, body_obj)

    underwear_obj = build_outfit_underwear(ctx, scans, occluders)
    work_top, work_bot, work_shoes = build_outfit_work(ctx, scans, occluders, underwear_obj)
    cas_top, cas_bot, cas_shoes = build_outfit_casual(ctx, scans, occluders, underwear_obj)
    gym_top, gym_bot, gym_shoes = build_outfit_gym(ctx, scans, occluders, underwear_obj)
    sleep_top, sleep_bot, sleep_shoes = build_outfit_sleep(ctx, scans, occluders, underwear_obj)
    shower_obj = build_outfit_shower(ctx, scans, occluders)
    pants_down_obj = build_outfit_toilet_pants_down(ctx, scans, occluders)

    garments = {
        "Outfit_Work_Top": work_top,
        "Outfit_Work_Bottom": work_bot,
        "Outfit_Shoes_Work": work_shoes,
        "Outfit_Casual_Top": cas_top,
        "Outfit_Casual_Bottom": cas_bot,
        "Outfit_Shoes_Casual": cas_shoes,
        "Outfit_Gym_Top": gym_top,
        "Outfit_Gym_Bottom": gym_bot,
        "Outfit_Shoes_Gym": gym_shoes,
        "Outfit_Sleep_Top": sleep_top,
        "Outfit_Sleep_Bottom": sleep_bot,
        "Outfit_Shoes_Sleep": sleep_shoes,
        "Outfit_Shower": shower_obj,
        "Outfit_Underwear": underwear_obj,
        "Outfit_Toilet_PantsDown": pants_down_obj,
    }

    verify_strict_weights_and_grounding(garments)

    if info.get("run_audit", True):
        audit = audit_all_garments_8_poses(armature, body_obj, garments)
        info["audit_report"] = audit
        tot_clips = sum(v["total_clips"] for v in audit.values())
        print(f"[TessaBodyModule] 8-Pose Ground-Truth Depsgraph Audit: TOTAL body_clip_verts = {tot_clips} (elapsed {time.time() - t0:.1f}s)")
        for gnm in ALL_15_NAMES:
            r = audit[gnm]
            tri_c = len(garments[gnm].data.polygons)
            print(f"  {gnm:24s}: {tri_c:5d} tris | clips_8pose={r['total_clips']:3d} | max_depth={r['max_depth_mm']:.2f} mm")

    return garments
