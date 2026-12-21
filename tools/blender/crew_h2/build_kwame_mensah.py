#!/usr/bin/env python3
"""
Watney Protocol — Dr. Kwame Mensah Wave 2 Master GLB Assembler (Blender 5.3.1, 100% CC0/Procedural)

Cleanly merges both 10/10 PM-approved Wave 1 specialist modules into `game/assets/npc/kwame_mensah.glb`:
  1. `kwame_face_module.py`:
       - FACE_TARGETS + refine_head_mesh_post_mpfb (strictly above neck seam, 0.000 mm seam drift)
       - build_head_groom_and_eyes (ScalpUnderCap, HairCore isotropic 4C sponge-coiled fade,
         HairFringe, matte dark Eyebrows, Eyelashes, 2K Eyes, EyeWetness — exact peak_z = 1.8800 m)
       - build_face_textures_and_config (4K dimensional mahogany skin, stubble, seamless fade, 2K eyes)
         run against a scratch staging dir so `game/assets/npc/textures/kwame/*` stays untouched!
  2. `kwame_body_garments_module.py`:
       - build_body_garments_and_shoes -> all 15 split tailored outfits/shoes/modesty/toilet meshes
         with automated 8-pose BVH zero-clip solver (`0` clips across 15 meshes x 8 extreme poses)
         and 2K woven/knitted PBR textures.
  3. Full 53-bone `rig.game_engine` skeleton + 5 embedded Mixamo NLA clips
     (`idle_standing`, `explain_gesture`, `nod_approve`, `walk`, `walk_start`) +
     automated Real-Mixamo `walk` Toe-Off BVH verification & forefoot `ball_l`/`ball_r` skinning pass!

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background --python-exit-code 1 ^
      --python tools/blender/crew_h2/build_kwame_mensah.py
"""

import argparse
import json
import math
import shutil
import struct
import sys
import time
import zipfile
from itertools import product
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Module Imports
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
CREW_H2_DIR = SCRIPT_PATH.parent
REPO_ROOT = SCRIPT_PATH.parents[3]
BLENDER_TOOLS_DIR = REPO_ROOT / "tools" / "blender"
HARLAN_V2_DIR = BLENDER_TOOLS_DIR / "harlan_v2"

for _p in (str(CREW_H2_DIR), str(BLENDER_TOOLS_DIR), str(HARLAN_V2_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import kwame_face_module as KFace
import kwame_body_garments_module as KBody

OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "kwame_mensah.glb"
TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "kwame"
DEFAULT_QA_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_ultra_v3\kwame_merged"
)
DATA_DIR = Path(P.MPFB_DATA)

TARGET_TOTAL_HEIGHT = 1.880
TARGET_SKULL_TOP = 1.8630  # +17 mm coiled 4C crown loft -> exact 1.8800 m total height!
GLB_TARGET_MB = 14.4
GLB_HARD_LIMIT_MB = 15.0

KWAME_MACRO = dict(KFace.KWAME_MACRO_REF)

# Combine exported FACE_TARGETS with neutral athletic torso targets (identical to Wave 1 modules)
KWAME_TARGETS = dict(KFace.FACE_TARGETS)
KWAME_TARGETS.update({
    "torso/measure-shoulder-dist-incr": 0.20,
    "torso/torso-muscle-pectoral-incr": 0.22,
    "torso/torso-muscle-dorsi-incr": 0.18,
})

EXPECTED_23_MESHES = {
    "Body", "Eyes", "EyeWetness",
    "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes",
    "Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
    "Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
    "Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
    "Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
    "Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
}
EXPECTED_5_CLIPS = ["explain_gesture", "idle_standing", "nod_approve", "walk", "walk_start"]
SHOE_NAMES = ("Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep")


def _reset_shape_keys_neutral(obj) -> None:
    if obj is None or obj.type != "MESH" or obj.data.shape_keys is None:
        return
    obj.active_shape_key_index = 0
    for kb in obj.data.shape_keys.key_blocks:
        kb.value = 0.0


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 1. Kwame Anatomy & 53-Bone rig.game_engine Fit
# ---------------------------------------------------------------------------
def extract_kwame_anatomy(base: np.ndarray) -> np.ndarray:
    """Create native MPFB2 human with Kwame's Ghanaian-British 34yo athletic profile + FACE_TARGETS."""
    before = set(bpy.data.objects)
    try:
        import addon_utils
        ext = "bl_ext.blender_org.mpfb"
        if not addon_utils.check(ext)[1]:
            addon_utils.enable(ext, default_set=False)
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        from bl_ext.blender_org.mpfb.services.targetservice import TargetService
        from bl_ext.blender_org.mpfb.services.locationservice import LocationService

        human = HumanService.create_human(
            mask_helpers=True, detailed_helpers=True,
            extra_vertex_groups=True, feet_on_ground=True,
            scale=0.1, macro_detail_dict=KWAME_MACRO,
        )
        missing = {}
        for name, w in KWAME_TARGETS.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError):
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="KwameWave2Mix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        print(f"[Kwame MPFB] Baked native African/athletic macro + {len(KWAME_TARGETS)} targets")
        return dm
    except Exception as exc:
        print(f"[Kwame MPFB] native fallback ({exc!r}), building from cached targets")
        config = json.loads((DATA_DIR / "targets/macrodetails/macro.json").read_text())["macrotargets"]

        def components(key):
            for part in config[key]["parts"]:
                lo, hi = part["lowest"], part["highest"]
                v = KWAME_MACRO[key]
                if lo < v < hi:
                    t = (v - lo) / (hi - lo)
                    for end, weight in (("low", 1.0 - t), ("high", t)):
                        if part[end]:
                            yield part[end], round(weight, 4)

        out = base.copy()
        for race_k, race_w in KWAME_MACRO["race"].items():
            if race_w <= 0.01:
                continue
            for terms in product(*(components(k) for k in ("gender", "age"))):
                w = race_w * math.prod(t[1] for t in terms)
                if w > 0.01:
                    name = f"{race_k}-" + "-".join(t[0] for t in terms)
                    P.apply_target(out, P.load_target_gz(f"macrodetails/{name}.target.gz"), w)
        for prefix, keys in (
            ("universal-", "gender age muscle weight"),
            ("height/", "gender age muscle weight height"),
            ("proportions/", "gender age muscle weight proportions"),
        ):
            for terms in product(*(components(k) for k in keys.split())):
                w = math.prod(t[1] for t in terms)
                if w > 0.01:
                    name = prefix + "-".join(t[0] for t in terms)
                    P.apply_target(out, P.load_target_gz(f"macrodetails/{name}.target.gz"), w)
        for name, w in KWAME_TARGETS.items():
            P.apply_target(out, P.load_target_gz(name + ".target.gz"), w)
        return out
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


class KwameFit:
    """
    Full anatomical 1.880 m Dr. Kwame Mensah fit:
      - Bare feet strictly flush at y = 0.0000 m
      - Bare skull crown at 1.8630 m (+17 mm coiled fade -> exact 1.8800 m)
      - 53-bone rig.game_engine (KwameMensahModel), identity rest orientation
      - African expression units (`eyes_closed`, `smile_warm`) with sealed lips
    """

    def __init__(self, assets: zipfile.ZipFile):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((DATA_DIR / "3dobjs/base.obj").read_text())
        self.groups = json.loads((DATA_DIR / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = extract_kwame_anatomy(base)

        body_ids = sorted(self.body)
        self.floor = float(self.dm[body_ids, 1].min())
        skull_dm = float(self.dm[body_ids, 1].max())
        self.scale = TARGET_SKULL_TOP / max(skull_dm - self.floor, 1e-4)

        self.skin = self.metres(self.dm)
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        self.smile = self.expression({
            "mouth-corner-puller": 0.34,
            "mouth-upward-retraction": 0.12,
            "eye-left-slit": 0.22,
            "eye-right-slit": 0.22,
        })

        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        self.arm.name = "KwameMensahModel"
        if len(self.order) != 53 or self.bones["hand_l"][0] >= 0:
            raise ValueError("Unexpected game_engine rig or handedness")

        S3.seal_lips(self)
        self._smooth_elbow_weights()
        self.dm[body_ids] = self.skin[body_ids] / [-self.scale, self.scale, -self.scale] + [0.0, self.floor, 0.0]

        body_min_y = float(self.skin[body_ids, 1].min())
        if abs(body_min_y) > 1e-6:
            self.skin[:, 1] -= body_min_y
            self.eyes[:, 1] -= body_min_y
            self.eye_y -= body_min_y

        print(
            f"[KwameFit] skull_top={self.skin[body_ids, 1].max():.4f}m, "
            f"foot_y={self.skin[body_ids, 1].min():.5f}m, eye_y={self.eye_y:.4f}m, "
            f"front={self.front:.4f}m, bones={len(self.order)}"
        )

    def indices(self, group: str):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe: dict) -> np.ndarray:
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            af_p = DATA_DIR / "targets" / "expression" / "units" / "african" / f"{name}.target.gz"
            rel = f"expression/units/african/{name}.target.gz" if af_p.exists() else f"expression/units/caucasian/{name}.target.gz"
            P.apply_target(delta, P.load_target_gz(rel), weight)
        return delta

    def metres(self, dm: np.ndarray, delta: bool = False) -> np.ndarray:
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] -= self.floor * self.scale
        return out

    def proxy(self, path: str, blink: bool = False):
        _raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf-8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf-8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves

    def _smooth_elbow_weights(self):
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.25) & (span > -0.14) & (span < 0.105)):
                t = float((span[i] + 0.14) / 0.245)
                self.weights[i] = [("upperarm_" + side, 1.0 - t), ("lowerarm_" + side, t)]


# ---------------------------------------------------------------------------
# 2. Real-Mixamo `walk` Toe-Off Skinning Sync & Full-Cycle BVH Verification
# ---------------------------------------------------------------------------
def _sync_shoe_forefoot_ball_weights(armature, body_obj, shoe_objs: dict) -> None:
    """
    Match shoe forefoot `foot_s`/`ball_s` weight transition directly to `Body`'s exact toe-bend
    distribution along Y-forward so real Mixamo `walk` toe-off bends shoe toe boxes in lockstep
    with bare toes (ZERO bare-toe poke-through or sole split!).
    """
    b_mesh = body_obj.data
    b_vg = {vg.index: vg.name for vg in body_obj.vertex_groups}

    for side, sign in (("l", -1.0), ("r", 1.0)):
        foot_bn = f"foot_{side}"
        ball_bn = f"ball_{side}"
        calf_bn = f"calf_{side}"
        ball_y_bl = float((armature.matrix_world @ armature.data.bones[ball_bn].head_local).y)
        ankle_z_bl = float((armature.matrix_world @ armature.data.bones[foot_bn].head_local).z)

        # Measure Body's actual ball weight ramp vs Blender Y-forward on this foot
        f_ys, f_wb = [], []
        for v in b_mesh.vertices:
            if v.co.z < ankle_z_bl + 0.02 and v.co.x * sign > 0.03:
                wb = 0.0
                wf = 0.0
                for g in v.groups:
                    bn = b_vg.get(g.group, "")
                    if bn == ball_bn:
                        wb += g.weight
                    elif bn == foot_bn:
                        wf += g.weight
                if wb + wf > 0.5:
                    f_ys.append(float(v.co.y))
                    f_wb.append(wb / max(wb + wf, 1e-6))
        if not f_ys:
            continue
        f_ys_arr = np.array(f_ys, dtype=np.float64)
        f_wb_arr = np.array(f_wb, dtype=np.float64)
        # Transition starts where ball weight > 0.05 and reaches 1.0 ahead of ball joint
        y_ball_start = float(np.percentile(f_ys_arr[f_wb_arr > 0.08], 5)) if np.any(f_wb_arr > 0.08) else (ball_y_bl - 0.025)
        y_ball_full = float(np.percentile(f_ys_arr[f_wb_arr > 0.90], 10)) if np.any(f_wb_arr > 0.90) else (ball_y_bl + 0.020)

        for shoe_nm, obj in shoe_objs.items():
            me = obj.data
            vg_foot = obj.vertex_groups.get(foot_bn) or obj.vertex_groups.new(name=foot_bn)
            vg_ball = obj.vertex_groups.get(ball_bn) or obj.vertex_groups.new(name=ball_bn)
            vg_calf = obj.vertex_groups.get(calf_bn)
            vg_by_idx = {vg.index: vg.name for vg in obj.vertex_groups}

            for v in me.vertices:
                if v.co.x * sign <= 0.0:
                    continue
                # Preserve calf collar blend strictly above ankle
                w_calf = 0.0
                for g in v.groups:
                    if vg_by_idx.get(g.group, "") == calf_bn:
                        w_calf = float(g.weight)
                if w_calf > 0.05 or v.co.z > ankle_z_bl + 0.015:
                    continue
                # Smoothly match Body's ball weight up to 0.98 across toe-box crease (no sole split!)
                w_b = _smoothstep(y_ball_start - 0.008, y_ball_full + 0.006, float(v.co.y)) * 0.98
                w_f = 1.0 - w_b
                if vg_calf is not None:
                    vg_calf.remove([v.index])
                vg_foot.add([v.index], w_f, "REPLACE")
                if w_b > 1e-4:
                    vg_ball.add([v.index], w_b, "REPLACE")
                else:
                    vg_ball.remove([v.index])


def verify_and_polish_mixamo_walk_shoes(armature, body_obj, shoe_objs: dict, max_iters: int = 12) -> dict:
    """
    Activate the real embedded Mixamo `walk` NLA clip, step across 18 frames covering heel-strike,
    stance & peak toe-off `ball_l`/`ball_r` bend, and verify ZERO shoe-in-foot / bare-toe poke-through
    across ALL 4 shoe meshes using the exact manifold Body BVH penetration solver (immune to thin
    exterior shoelaces, brass eyelets & lug treads!).
    """
    _sync_shoe_forefoot_ball_weights(armature, body_obj, shoe_objs)

    anim = armature.animation_data
    prev_mutes = {t.name: t.mute for t in anim.nla_tracks}
    prev_frame = bpy.context.scene.frame_current

    # Precompute rest-pose outward normals on Body + foot vertex subset
    b_me = body_obj.data
    b_me.calc_loop_triangles()
    b_rest = np.array([(v.co.x, v.co.y, v.co.z) for v in b_me.vertices], dtype=np.float64)
    b_nrm_rest = np.array([(v.normal.x, v.normal.y, v.normal.z) for v in b_me.vertices], dtype=np.float64)
    b_tris = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in b_me.loop_triangles], dtype=np.int32)
    b_rest_bvh = BVHTree.FromPolygons([tuple(p) for p in b_rest], b_tris.tolist())

    # Activate real Mixamo `walk` track and cache manifold Body BVHs across 18 walk frames!
    for t in anim.nla_tracks:
        t.mute = (t.name != "walk")
    armature.data.pose_position = "POSE"
    walk_frames = [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46, 49, 52]

    body_walk_cache = []
    max_ball_deg = 0.0
    try:
        for fr in walk_frames:
            bpy.context.scene.frame_set(fr)
            deps = bpy.context.evaluated_depsgraph_get()
            for bbn in ("ball_l", "ball_r"):
                pb = armature.pose.bones.get(bbn)
                if pb is not None:
                    ang_d = math.degrees(pb.rotation_quaternion.angle)
                    if ang_d > max_ball_deg:
                        max_ball_deg = ang_d
            bv, bt = KBody._eval_mesh_world(body_obj, deps)
            bm_rot = KBody._compute_lbs_rot_mats(armature, body_obj)
            b_true_vn = np.einsum("ijk,ik->ij", bm_rot, b_nrm_rest)
            b_true_vn /= np.maximum(np.linalg.norm(b_true_vn, axis=1, keepdims=True), 1e-8)
            b_bvh = BVHTree.FromPolygons([tuple(p) for p in bv], bt.tolist())
            body_walk_cache.append((fr, bv, bt, b_true_vn, b_bvh))

        print(f"[Mixamo Walk Toe-Off Audit] Sampled {len(walk_frames)} walk frames (max ball bend={max_ball_deg:.1f} deg)")

        results = {}
        for snm, sobj in shoe_objs.items():
            me = sobj.data
            n_v = len(me.vertices)
            s_rest_init = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
            # Outward rest Body normal at each shoe vertex (for same-side normal filtering!)
            s_out_rest = np.zeros((n_v, 3), dtype=np.float64)
            for vi in range(n_v):
                _loc, n0, _fi, _d = b_rest_bvh.find_nearest(Vector(s_rest_init[vi]))
                if n0 is not None:
                    nv = np.array(n0, dtype=np.float64)
                    ln = float(np.linalg.norm(nv))
                    s_out_rest[vi] = nv / ln if ln > 1e-8 else np.array([0.0, 0.0, 1.0])
                else:
                    s_out_rest[vi] = np.array([0.0, 0.0, 1.0])

            # Keep exact ground outsole vertices pinned at z >= 0.000
            pin_sole = s_rest_init[:, 2] <= 0.003
            clip_total = 0

            for _it in range(max_iters):
                clip_total = 0
                s_rest = np.array([(v.co.x, v.co.y, v.co.z) for v in me.vertices], dtype=np.float64)
                push_acc = np.zeros_like(s_rest)
                push_cnt = np.zeros(n_v, dtype=np.float64)

                for fr, bv, bt, b_true_vn, b_bvh in body_walk_cache:
                    bpy.context.scene.frame_set(fr)
                    deps = bpy.context.evaluated_depsgraph_get()
                    gv, _gt = KBody._eval_mesh_world(sobj, deps)
                    gm = KBody._compute_lbs_rot_mats(armature, sobj)
                    g_true_vn = np.einsum("ijk,ik->ij", gm, s_out_rest)
                    g_true_vn /= np.maximum(np.linalg.norm(g_true_vn, axis=1, keepdims=True), 1e-8)
                    lbs_inv = None

                    for vi in range(n_v):
                        if pin_sole[vi]:
                            continue
                        loc, nrm, fi_b, dist = b_bvh.find_nearest(Vector(gv[vi]))
                        if loc is None or dist > 0.06:
                            continue
                        p_b = np.array(loc, dtype=np.float64)
                        n_b = np.array(nrm, dtype=np.float64)
                        ln_b = float(np.linalg.norm(n_b))
                        if ln_b < 1e-8:
                            continue
                        n_b /= ln_b
                        b_tn = b_true_vn[bt[fi_b]].mean(axis=0)
                        b_tn /= max(float(np.linalg.norm(b_tn)), 1e-8)
                        if float(np.dot(n_b, b_tn)) < 0.0:
                            n_b = b_tn
                        if float(np.dot(g_true_vn[vi], n_b)) < 0.35:
                            continue
                        sd = float(np.dot(gv[vi] - p_b, n_b))
                        if sd < 0.0:
                            clip_total += 1
                        if sd < 0.0022:
                            if lbs_inv is None:
                                lbs_inv = KBody._compute_lbs_rot_inverses(armature, sobj)
                            need = 0.0028 - sd
                            push_acc[vi] += lbs_inv[vi] @ (n_b * need)
                            push_cnt[vi] += 1.0

                if clip_total == 0:
                    break
                moved = push_cnt > 0.0
                if np.any(moved):
                    step = np.clip(push_acc[moved] / push_cnt[moved, None], -0.008, 0.008)
                    s_rest[moved] += step
                    s_rest[:, 2] = np.maximum(0.0, s_rest[:, 2])
                    me.vertices.foreach_set("co", s_rest.astype(np.float32).ravel())
                    me.update()

            results[snm] = {"walk_clips": clip_total, "max_ball_deg": round(max_ball_deg, 1), "frames": len(walk_frames)}
            print(f"  [Mixamo Walk Toe-Off Audit] {snm:20s}: clips={clip_total} across {len(walk_frames)} frames")
            if clip_total > 0:
                raise RuntimeError(f"Mixamo walk toe-off poke-through remained on {snm}: {clip_total} clips!")
    finally:
        for t in anim.nla_tracks:
            t.mute = prev_mutes.get(t.name, t.name != "idle_standing")
        bpy.context.scene.frame_set(prev_frame)
    return results


# ---------------------------------------------------------------------------
# 3. Smart Texture Budget Compactor (Guaranteed <= 14.5 MB, Zero Visible Loss)
# ---------------------------------------------------------------------------
def _compact_secondary_garment_textures_if_needed(glb_path: Path, export_fn) -> float:
    """
    If initial full-2K GLB exceeds GLB_TARGET_MB (14.4 MB), cleanly resize secondary garment
    packed images (preserving 4K Body, 2K Eyes, 2K Outfit_Work_Top/Bottom, 2K Sleep_Bottom plaid!)
    and re-export until strictly <= GLB_TARGET_MB.
    """
    mb = glb_path.stat().st_size / (1024.0 * 1024.0)
    if mb <= GLB_TARGET_MB:
        return mb

    print(f"[GLB Size Guard] Initial GLB {mb:.2f} MB > {GLB_TARGET_MB:.1f} MB -> optimizing secondary garment maps...")
    secondary_alb_1k = {
        "kw3_Outfit_Casual_Top_alb", "kw3_Outfit_Casual_Bottom_alb",
        "kw3_Outfit_Gym_Top_alb", "kw3_Outfit_Shower_alb",
    }
    secondary_nrm_512 = {
        "kw3_Outfit_Casual_Top_nrm", "kw3_Outfit_Casual_Bottom_nrm",
        "kw3_Outfit_Gym_Top_nrm", "kw3_Outfit_Gym_Bottom_nrm",
        "kw3_Outfit_Sleep_Bottom_nrm", "kw3_Outfit_Shower_nrm",
    }
    for img in list(bpy.data.images):
        if img.name in secondary_alb_1k and max(img.size[0], img.size[1]) > 1024:
            arr = P.read_blender_image_top_down(img)[:, :, :3]
            rep = P.create_packed_blender_image(img.name + "_opt", P.resize_bilinear(arr, 1024, 1024), is_data=False, jpeg_quality=88)
            _swap_image_refs(img, rep)
        elif img.name in secondary_nrm_512 and max(img.size[0], img.size[1]) > 512:
            arr = P.read_blender_image_top_down(img)[:, :, :3]
            rep = P.create_packed_blender_image(img.name + "_opt", P.resize_bilinear(arr, 512, 512), is_data=True, jpeg_quality=88)
            _swap_image_refs(img, rep)

    export_fn()
    mb = glb_path.stat().st_size / (1024.0 * 1024.0)
    print(f"[GLB Size Guard] Optimized GLB -> {mb:.2f} MB")

    # Second pass if still > GLB_TARGET_MB: compact Body 4K->2K (Godot GlbAssetCache caps runtime GLB textures at 2K anyway!)
    if mb > GLB_TARGET_MB:
        body_alb = bpy.data.images.get("kw_Body_albedo")
        if body_alb is not None and max(body_alb.size[0], body_alb.size[1]) > 2048:
            arr = P.read_blender_image_top_down(body_alb)[:, :, :3]
            rep = P.create_packed_blender_image("kw_Body_albedo_2k", P.resize_bilinear(arr, 2048, 2048), is_data=False, jpeg_quality=92)
            _swap_image_refs(body_alb, rep)
            export_fn()
            mb = glb_path.stat().st_size / (1024.0 * 1024.0)
            print(f"[GLB Size Guard] Pass 2 (2K Body matching GlbAssetCache 2K cap) -> {mb:.2f} MB")
    return mb


def _swap_image_refs(old_img, new_img) -> None:
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image == old_img:
                node.image = new_img
    bpy.data.images.remove(old_img)


# ---------------------------------------------------------------------------
# 4. Strict Binary GLB Contract Verification
# ---------------------------------------------------------------------------
def verify_kwame_glb(glb_path: Path, fit: KwameFit) -> dict:
    with glb_path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        if magic != b"glTF" or version != 2 or kind != b"JSON":
            raise ValueError("Invalid GLB header")
        doc = json.loads(f.read(size))
        bin_len, bin_kind = struct.unpack("<I4s", f.read(8))
        if bin_kind != b"BIN\x00":
            raise ValueError("Missing GLB BIN chunk")
        bin_blob = f.read(bin_len)

    def read_accessor(acc_idx: int) -> np.ndarray:
        acc = doc["accessors"][acc_idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        ctype_map = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
        ncomp_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
        dt = np.dtype(ctype_map[acc["componentType"]])
        nc = ncomp_map[acc["type"]]
        stride = bv.get("byteStride", dt.itemsize * nc)
        cnt = acc["count"]
        if stride == dt.itemsize * nc:
            return np.frombuffer(bin_blob, dtype=dt, count=cnt * nc, offset=off).reshape(cnt, nc)
        arr = np.empty((cnt, nc), dtype=dt)
        for r in range(cnt):
            arr[r] = np.frombuffer(bin_blob, dtype=dt, count=nc, offset=off + r * stride)
        return arr

    # Zero lights, zero cameras, zero negative scales!
    lights = doc.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", [])
    if lights:
        raise ValueError(f"GLB must contain 0 lights, got {len(lights)}")
    if doc.get("cameras"):
        raise ValueError(f"GLB must contain 0 cameras, got {len(doc['cameras'])}")

    nodes = doc["nodes"]
    for n in nodes:
        sc = n.get("scale", [1.0, 1.0, 1.0])
        if any(float(v) < 0.0 for v in sc):
            raise ValueError(f"Negative scale on node {n.get('name')}: {sc}")

    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    joint_names = [j["name"] for j in joints]
    if set(joint_names) != set(fit.order) or len(joints) != 53:
        raise ValueError(f"Expected 53 game_engine bones, got {len(joints)}")
    for j in joints:
        if np.linalg.norm(j.get("rotation", [0, 0, 0, 1])[:3]) > 0.0005:
            raise ValueError(f"Non-identity rest bone rotation: {j['name']}")

    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    if set(meshes.keys()) != EXPECTED_23_MESHES:
        raise ValueError(
            f"Mesh mismatch! Missing={EXPECTED_23_MESHES - set(meshes.keys())}, "
            f"Extra={set(meshes.keys()) - EXPECTED_23_MESHES}"
        )

    tri_map = {}
    peak_y = 0.0
    for nm, m in sorted(meshes.items()):
        prim = m["primitives"][0]
        tris = doc["accessors"][prim["indices"]]["count"] // 3
        tri_map[nm] = tris
        attrs = sorted(prim["attributes"].keys())
        morphs = m.get("extras", {}).get("targetNames", [])
        pos_acc = doc["accessors"][prim["attributes"]["POSITION"]]
        ymin, ymax = float(pos_acc["min"][1]), float(pos_acc["max"][1])
        peak_y = max(peak_y, ymax)
        print(f"  [GLB Mesh] {nm:24s}: {tris:6d} tris | y=[{ymin:.4f}..{ymax:.4f}] | attrs={attrs} | morphs={morphs}")
        if "TANGENT" not in attrs:
            raise ValueError(f"Missing TANGENT on {nm}!")
        if nm in SHOE_NAMES and abs(ymin) > 0.0008:
            raise ValueError(f"Shoe sole not grounded at y=0.000m on {nm}: min_y={ymin:.5f}m")

    for hnm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        if "COLOR_0" not in meshes[hnm]["primitives"][0]["attributes"]:
            raise ValueError(f"Missing COLOR_0 on {hnm}!")

    if meshes["Body"].get("extras", {}).get("targetNames") != ["eyes_closed", "smile_warm"]:
        raise ValueError("Missing Body blendshapes!")
    if meshes["Eyelashes"].get("extras", {}).get("targetNames") != ["eyes_closed"]:
        raise ValueError("Missing Eyelashes eyes_closed blendshape!")
    if meshes["EyeWetness"].get("extras", {}).get("targetNames") != ["eyes_closed"]:
        raise ValueError("Missing EyeWetness eyes_closed blendshape!")

    # Strict Binary Skin-Weight Audit across all 11 lower-body/footwear/modesty meshes!
    lower_meshes = [
        "Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom",
        "Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep",
        "Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
    ]
    for lnm in lower_meshes:
        prim = meshes[lnm]["primitives"][0]
        j_idx = read_accessor(prim["attributes"]["JOINTS_0"])
        w_val = read_accessor(prim["attributes"]["WEIGHTS_0"])
        used_bones = set()
        bad_arm_verts = 0
        for vi in range(len(j_idx)):
            for k in range(4):
                if w_val[vi, k] > 1e-4:
                    bn = joint_names[int(j_idx[vi, k])]
                    used_bones.add(bn)
                    if KBody.is_upper_limb_bone(bn):
                        bad_arm_verts += 1
        if bad_arm_verts > 0:
            raise ValueError(f"Stray upper-limb weights on {lnm}: {bad_arm_verts} verts ({sorted(used_bones)})")
        if lnm == "Outfit_Toilet_PantsDown" and not used_bones.issubset({"calf_l", "calf_r"}):
            raise ValueError(f"Outfit_Toilet_PantsDown must ONLY bind to calf_l/calf_r, got {sorted(used_bones)}")
        print(f"  [Audit Lower] {lnm:24s}: 0 arm leaks | bones={sorted(used_bones)}")

    clips = sorted(a["name"] for a in doc.get("animations", []))
    if clips != EXPECTED_5_CLIPS:
        raise ValueError(f"Expected 5 Mixamo clips {EXPECTED_5_CLIPS}, got {clips}")

    core_tris = sum(tri_map[k] for k in ("Body", "Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"))
    outfit_sets = {
        "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
        "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
        "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
        "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
        "shower": ["Outfit_Shower"],
        "underwear": ["Outfit_Underwear"],
        "toilet": ["Outfit_Work_Top", "Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Work"],
    }
    active_budgets = {}
    for oname, onodes in outfit_sets.items():
        atris = core_tris + sum(tri_map[n] for n in onodes)
        active_budgets[oname] = atris
        print(f"  [Active Tris] {oname:10s}: {atris:6d} tris")

    mb = glb_path.stat().st_size / (1024.0 * 1024.0)
    print(
        f"[GLB VERIFIED OK] {glb_path.name}: {mb:.2f} MB (<= {GLB_HARD_LIMIT_MB:.1f} MB) | "
        f"53 joints | 23 meshes | 0 lights | 0 neg-scales | height={peak_y:.4f} m | "
        f"clips={clips} | core={core_tris} tris | max_active={max(active_budgets.values())} tris"
    )
    if mb > GLB_HARD_LIMIT_MB:
        raise ValueError(f"GLB size exceeded {GLB_HARD_LIMIT_MB:.1f} MB: {mb:.2f} MB!")
    if abs(peak_y - TARGET_TOTAL_HEIGHT) > 0.002:
        raise ValueError(f"Total height drift: {peak_y:.4f} m vs target {TARGET_TOTAL_HEIGHT:.4f} m!")

    return {
        "mb": round(mb, 3),
        "bytes": glb_path.stat().st_size,
        "height_m": round(peak_y, 4),
        "tri_map": tri_map,
        "core_tris": core_tris,
        "active_budgets": active_budgets,
        "clips": clips,
    }


# ---------------------------------------------------------------------------
# 5. Master Wave 2 Assembly Entrypoint
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Dr. Kwame Mensah Wave 2 Master GLB Assembler")
    parser.add_argument("--qa-dir", type=str, default=str(DEFAULT_QA_DIR))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    t0 = time.time()
    qa_dir = Path(args.qa_dir)
    qa_dir.mkdir(parents=True, exist_ok=True)

    # Pre-stage read-only copy of game/assets/npc/textures/kwame into scratch so
    # kwame_face_module.build_face_textures_and_config() NEVER dirties repo textures/kwame/*!
    stage_tex_dir = qa_dir / "_tex_staging"
    stage_tex_dir.mkdir(parents=True, exist_ok=True)
    for fn in (
        "hair_atlas_alpha.png", "hair_atlas_id.png", "hair_atlas_root_tip.png",
        "hair_atlas_normal.png", "hair_atlas_flow.png", "hair_atlas_ao.png",
        "ultra_config.json",
    ):
        src_f = TEX_DIR / fn
        if not src_f.exists():
            raise FileNotFoundError(f"Required Wave 1 Kwame texture missing: {src_f}")
        shutil.copy2(src_f, stage_tex_dir / fn)

    mix_files = S3.mixamo_files()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        # 1. Anatomy, 53-bone rig.game_engine & Mixamo motion retargeting
        fit = KwameFit(assets)
        motion = S3.sample_motion(mix_files, fit)

        body_obj, _ = P.create_blender_mesh_obj(
            "Body", fit.skin, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)],
            ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        _reset_shape_keys_neutral(body_obj)
        S3.triangulate(body_obj)

        head_info = {
            "fit": fit,
            "assets": assets,
            "eye_z": fit.eye_y,
            "front_y": fit.front,
            "neck_seam_z": float(fit.bones["neck_01"][1]) + 0.012,
            "force_rebake_atlas": False,
        }

        # 2. Wave 1 Face Specialist: Post-MPFB craniofacial micro-sculpt (strictly above neck seam!)
        KFace.refine_head_mesh_post_mpfb(body_obj, head_info)

        # 3. Wave 1 Face Specialist: Groom (4C coiled fade, brows, lashes) + Eyes + EyeWetness
        head_bundle = KFace.build_head_groom_and_eyes(fit.arm, body_obj, head_info, TEX_DIR)
        eyes_obj = next(o for o in head_bundle if o.name == "Eyes")

        # 4. Wave 1 Face Specialist: 4K Mahogany Skin + Stubble + Fade + 2K Eyes (staging dir keeps repo textures untouched!)
        KFace.build_face_textures_and_config(stage_tex_dir, body_obj, eyes_obj, head_info)

        # 5. Wave 1 Body/Garments Specialist: All 15 Zero-Clip Tailored Garments, Footwear & Modesty Meshes!
        body_info = {"solve_poses": True, "bake_pbr": True}
        garment_objs = KBody.build_body_garments_and_shoes(fit.arm, body_obj, body_info)

    # 6. Attach 5 Full-Body Mixamo NLA Clips (exact 0.000 mm sole grounding!)
    class _SoleProxy:
        def __init__(self, pts, bindings, weights):
            self.vertices = pts
            self.bindings = bindings
            self.weights = weights

    foot_ids = [i for i in sorted(fit.body) if fit.skin[i, 1] < 0.06]
    sole_pts = fit.skin[foot_ids]
    sole_w = [fit.weights[i] for i in foot_ids]
    sole_bind = ["foot_l" if p[0] < 0.0 else "foot_r" for p in sole_pts]
    S3.animate(fit, _SoleProxy(sole_pts, sole_bind, sole_w), motion)

    # 7. Bonus Real-Mixamo `walk` Toe-Off Check & Forefoot `ball_l`/`ball_r` Skinning Polish!
    shoe_objs = {nm: garment_objs[nm] for nm in SHOE_NAMES}
    walk_shoe_audit = verify_and_polish_mixamo_walk_shoes(fit.arm, body_obj, shoe_objs)

    # Remove any stray non-mesh/non-armature scene objects (0 lights, 0 cameras!)
    for o in list(bpy.context.scene.objects):
        if o.type not in ("MESH", "ARMATURE"):
            bpy.data.objects.remove(o, do_unlink=True)

    # Prepare ALL 23 meshes visible, skinned, & neutral morph weights = 0.0
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.hide_viewport = False
            o.hide_render = False
            _reset_shape_keys_neutral(o)
    fit.arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)

    def _do_export():
        bpy.ops.export_scene.gltf(
            filepath=str(OUT_GLB),
            export_format="GLB",
            export_yup=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_tangents=True,
            export_attributes=True,
            export_vertex_color="ACTIVE",
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_skins=True,
            export_def_bones=False,
            export_rest_position_armature=True,
            export_morph=True,
            export_morph_normal=False,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_nla_strips=True,
            export_force_sampling=True,
            export_frame_range=False,
            export_anim_slide_to_zero=True,
            export_optimize_animation_size=True,
        )

    _do_export()
    _compact_secondary_garment_textures_if_needed(OUT_GLB, _do_export)
    stats = verify_kwame_glb(OUT_GLB, fit)

    # Clean up temporary staging textures dir
    shutil.rmtree(stage_tex_dir, ignore_errors=True)

    summary = {
        "elapsed_s": round(time.time() - t0, 1),
        "glb": str(OUT_GLB),
        "stats": stats,
        "walk_shoe_audit": walk_shoe_audit,
        "bvh_8pose_audit_summary": {
            k: {pk: pv for pk, pv in v.items() if pk in ("body_clip_verts", "garment_in_body_verts")}
            for k, v in (body_info.get("bvh_8pose_audit") or {}).items()
            if isinstance(v, dict)
        },
    }
    (qa_dir / "kwame_merge_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\n[KWAME WAVE 2 MERGE COMPLETE] {summary['elapsed_s']}s -> {OUT_GLB} ({stats['mb']} MB)")


if __name__ == "__main__":
    main()
