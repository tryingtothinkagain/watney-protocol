#!/usr/bin/env python3
"""
Watney Protocol — Dr. Keiko Takahashi Wave 2 Master GLB Assembly (AAA Hero v3, CC0)

Merges BOTH 10/10 PM-approved Wave 1 specialist modules into the final production
`game/assets/npc/keiko_takahashi.glb` (100% pure Blender 5.3.1 / Cycles / NumPy, D-036 compliant):
  1. `tools/blender/crew_h2/keiko_face_module.py`
       - 41yo Japanese facial anatomy sculpt (`FACE_TARGETS` + post-MPFB head micro-sculpt above neck seam)
       - 4K->2K packed skin + 2K radial dark-espresso eyes + EyeWetness
       - Dedicated 4K Cycles real-strand hair atlas (reused read-only from `game/assets/npc/textures/keiko/`)
       - Silky chin-length Japanese bob w/ wispy bangs, left-temple framing strands, symmetric brows & 2-layer lashes
  2. `tools/blender/crew_h2/keiko_body_garments_module.py`
       - All 15 split tailored garments, footwear, modesty & toilet meshes
       - 2K woven/knitted procedural PBR + Cycles AO + 8-pose depsgraph BVH zero-clip solver (0 clips!)
       - 0 stray arm weights on all lower-body/shoe/modesty meshes; `Outfit_Toilet_PantsDown` 100% calf_l/calf_r
  3. 53-bone `rig.game_engine` skeleton + `eyes_closed`/`smile_warm` morphs + 5 Mixamo NLA clips!

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/build_keiko_takahashi.py
"""

from __future__ import annotations

import json
import math
import struct
import sys
import time
import zipfile
from itertools import product
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Module Imports
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
CREW_H2_DIR = SCRIPT_PATH.parent
TOOLS_BLENDER_DIR = CREW_H2_DIR.parent
REPO_ROOT = TOOLS_BLENDER_DIR.parent.parent
for _p in (str(CREW_H2_DIR), str(TOOLS_BLENDER_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import keiko_face_module as KFace
import keiko_body_garments_module as KBody

DATA = Path(P.MPFB_DATA)
KEIKO_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "keiko"
OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "keiko_takahashi.glb"
MERGED_QA_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_ultra_v3\keiko_merged"
)

TARGET_HEIGHT = KFace.TARGET_HEIGHT  # 1.620 m
BARE_FOOT_Y = KFace.BARE_FOOT_Y      # 0.0020 m
KEIKO_MACRO = KFace.KEIKO_MACRO
FACE_TARGETS = KFace.FACE_TARGETS
Y = np.array([0.0, 1.0, 0.0], dtype=np.float64)

CORE_MESHES = {
    "Body", "Eyes", "EyeWetness", "ScalpUnderCap",
    "HairCore", "HairFringe", "Eyebrows", "Eyelashes",
}
EXPECTED_CLIPS = ["explain_gesture", "idle_standing", "nod_approve", "walk", "walk_start"]
SHOE_MESHES = ("Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep")


# ---------------------------------------------------------------------------
# 1. MPFB2 Anatomy & 53-Bone rig.game_engine Fit (KEIKO_MACRO + FACE_TARGETS)
# ---------------------------------------------------------------------------
def cached_keiko_dm(base: np.ndarray) -> np.ndarray:
    config = json.loads((DATA / "targets/macrodetails/macro.json").read_text())["macrotargets"]

    def components(key: str):
        for part in config[key]["parts"]:
            lo, hi = part["lowest"], part["highest"]
            v = KEIKO_MACRO[key]
            if lo < v < hi:
                t = (v - lo) / (hi - lo)
                for end, weight in (("low", 1.0 - t), ("high", t)):
                    if part[end]:
                        yield part[end], round(weight, 4)

    out = base.copy()
    for race_name, rw in KEIKO_MACRO["race"].items():
        if rw <= 0.005:
            continue
        for terms in product(*(components(k) for k in ("gender", "age"))):
            w = rw * math.prod(t[1] for t in terms)
            if w > 0.01:
                name = f"{race_name}-" + "-".join(t[0] for t in terms)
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
    for name, w in FACE_TARGETS.items():
        tpath = DATA / "targets" / (name + ".target.gz")
        if tpath.exists():
            P.apply_target(out, P.load_target_gz(name + ".target.gz"), w)
    return out


def extract_keiko_dm(base: np.ndarray) -> np.ndarray:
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
            mask_helpers=True,
            detailed_helpers=True,
            extra_vertex_groups=True,
            feet_on_ground=True,
            scale=0.1,
            macro_detail_dict=KEIKO_MACRO,
        )
        missing = {}
        for name, w in FACE_TARGETS.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            if not path.exists():
                continue
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError):
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="KeikoV3Mix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        print("[MPFB2] Baked native Japanese female anatomy (KEIKO_MACRO + v3 FACE_TARGETS)")
        return dm
    except Exception as exc:
        print(f"[MPFB2] Native fallback ({exc!r}), rebuilding from cached targets")
        return cached_keiko_dm(base)
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


class KeikoFit:
    """53-bone rig.game_engine fit + MPFB2 expression morphs for Dr. Keiko Takahashi (1.620 m)."""

    def __init__(self, assets: zipfile.ZipFile):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = extract_keiko_dm(base)

        body_list = sorted(self.body)
        self.floor = float(self.dm[body_list, 1].min())
        skull_top = float(self.dm[body_list, 1].max())
        # Bare cranium reaches 1.605 m -> with ~15 mm silky Japanese bob crown loft, total height = 1.620 m!
        self.scale = (TARGET_HEIGHT - 0.015 - BARE_FOOT_Y) / (skull_top - self.floor)
        self.skin = self.metres(self.dm)
        self.skin_ref = self.skin.copy()
        self.skin_body = self.skin.copy()

        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        self.smile = self.expression({
            "mouth-corner-puller": 0.46,
            "mouth-upward-retraction": 0.18,
            "eye-left-slit": 0.22,
            "eye-right-slit": 0.22,
        })

        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        self.arm.name = "KeikoTakahashiModel"
        if len(self.order) != 53 or self.bones["hand_l"][0] >= 0:
            raise ValueError("Unexpected game_engine rig or handedness")

        # Smooth natural elbow bend gradient on anatomical Body skin
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.22) & (span > -0.12) & (span < 0.095)):
                t = float((span[i] + 0.12) / 0.215)
                self.weights[i] = [(f"upperarm_{side}", 1.0 - t), (f"lowerarm_{side}", t)]

        print(
            f"[KeikoFit] bare_y=[{self.skin[body_list, 1].min():.4f}, {self.skin[body_list, 1].max():.4f}], "
            f"eye_y={self.eye_y:.4f}, front={self.front:.4f}"
        )

    def indices(self, group: str):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe: dict):
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            p_asian = DATA / f"targets/expression/units/asian/{name}.target.gz"
            rel = f"expression/units/asian/{name}.target.gz" if p_asian.exists() else f"expression/units/caucasian/{name}.target.gz"
            P.apply_target(delta, P.load_target_gz(rel), weight)
        return delta

    def metres(self, dm: np.ndarray, delta: bool = False) -> np.ndarray:
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] += BARE_FOOT_Y - self.floor * self.scale
        return out

    def proxy(self, path: str, blink: bool = False):
        raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves


# ---------------------------------------------------------------------------
# 2. Mixamo 53-Bone Animation Retargeting (5 Embedded NLA Clips)
# ---------------------------------------------------------------------------
def author_keiko_animations(fit: KeikoFit, ref_shoes_obj: bpy.types.Object) -> None:
    files = S3.mixamo_files()
    motion = S3.sample_motion(files, fit)

    # Read actual exported vertex coordinates (Godot Y-up) & weights from Outfit_Shoes_Work
    mesh = ref_shoes_obj.data
    pts_b = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float64)
    pts_g = KBody.b_to_g(pts_b)
    vg_names = {vg.index: vg.name for vg in ref_shoes_obj.vertex_groups}
    shoe_weights = []
    for v in mesh.vertices:
        row = [(vg_names[g.group], float(g.weight)) for g in v.groups if g.group in vg_names and g.weight > 1e-5]
        s = sum(w for _, w in row)
        shoe_weights.append([(b, w / s) for b, w in row] if s > 1e-6 else [("foot_l", 1.0)])

    fk = P.SkeletonFK(fit.order, fit.parents, fit.bones, fit.skin_ref, pts_g, shoe_weights)
    fk.sole_samples = {}
    for side in ("l", "r"):
        f_pos = fit.bones[f"foot_{side}"]
        b_pos = fit.bones[f"ball_{side}"]
        heel_z = f_pos[2] + 0.044
        toe_z = b_pos[2] - 0.062
        mid_z = 0.5 * (heel_z + toe_z)
        hw = 0.040
        s_pts = np.array([
            [f_pos[0] - hw, 0.0, heel_z], [f_pos[0] + hw, 0.0, heel_z],
            [f_pos[0] - hw, 0.0, mid_z],  [f_pos[0] + hw, 0.0, mid_z],
            [b_pos[0] - hw, 0.0, toe_z],  [b_pos[0] + hw, 0.0, toe_z],
        ], dtype=np.float64)
        fk.sole_samples[f"foot_{side}"] = s_pts - f_pos

    arm = fit.arm
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = S3.FPS, 1.0
    anim = arm.animation_data_create()
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    for name, (fallback_dur, is_looping, _) in S3.CLIPS.items():
        action = bpy.data.actions.new(name)
        anim.action = action
        prev = {}
        if name in motion:
            m = motion[name]
            step = 2 if len(m["frames_rot"]) > 150 else 1
            idxs = list(range(0, len(m["frames_rot"]), step))
            if idxs[-1] != len(m["frames_rot"]) - 1:
                idxs.append(len(m["frames_rot"]) - 1)
            for src_i in idxs:
                rot = m["frames_rot"][src_i]
                delta = m["deltas"][src_i].copy()
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (fk.sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in fk.sole_samples
                )
                delta[1] -= min_sole
                pelvis = arm.pose.bones["pelvis"]
                pelvis.location = tuple(delta)
                pelvis.keyframe_insert("location", frame=src_i + 1)
                for bone in fit.order:
                    q = rot.get(bone, P.quat_identity())
                    if bone in prev and prev[bone] @ q < 0:
                        q = -q
                    prev[bone] = q
                    pb = arm.pose.bones[bone]
                    pb.rotation_quaternion = tuple(q[[3, 0, 1, 2]])
                    pb.keyframe_insert("rotation_quaternion", frame=src_i + 1)
        else:
            count = round(fallback_dur * S3.FPS)
            proc_name = "walk" if name == "walk_start" else name
            for i in range(count + 1):
                t = 0 if (i == count and is_looping) else i
                rot, delta = S3.pose(fk, proc_name, t / count, {})
                pelvis = arm.pose.bones["pelvis"]
                pelvis.location = tuple(delta)
                pelvis.keyframe_insert("location", frame=i + 1)
                for bone in fit.order:
                    q = rot.get(bone, P.quat_identity())
                    if bone in prev and prev[bone] @ q < 0:
                        q = -q
                    prev[bone] = q
                    pb = arm.pose.bones[bone]
                    pb.rotation_quaternion = tuple(q[[3, 0, 1, 2]])
                    pb.keyframe_insert("rotation_quaternion", frame=i + 1)
        anim.action = None
        track = anim.nla_tracks.new()
        track.name = name
        track.mute = name != "idle_standing"
        strip = track.strips.new(name, 1, action)
        strip.extrapolation = "NOTHING"
        print(f"  [NLA] {name:16s} embedded cleanly ({'Mixamo' if name in motion else 'Procedural'})")

    arm.data.pose_position = "REST"
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    scene.frame_set(1)


# ---------------------------------------------------------------------------
# 2B. Wave 2 Live-Mixamo Polish: Work Top Mockneck/Chest & Unified Shoe Flex
# ---------------------------------------------------------------------------
def _set_vert_weights(obj: bpy.types.Object, vi: int, wlist: list[tuple[str, float]]) -> None:
    for vg in obj.vertex_groups:
        vg.remove([vi])
    s = sum(w for _, w in wlist if w > 1e-5)
    if s <= 1e-6:
        return
    for bname, w in wlist:
        if w <= 1e-5:
            continue
        vg = obj.vertex_groups.get(bname)
        if vg is None:
            vg = obj.vertex_groups.new(name=bname)
        vg.add([vi], float(w / s), "REPLACE")


def _extract_body_ball_curves(body_obj: bpy.types.Object) -> dict:
    """Read Body's exact foot/ball weight transition vs Blender Y (=-Godot Z) per side."""
    vg_b = {vg.index: vg.name for vg in body_obj.vertex_groups}
    curves = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        b_name = f"ball_{side}"
        ys_grid = np.linspace(0.08, 0.22, 29)
        vals = np.zeros_like(ys_grid)
        b_pts = []
        for v in body_obj.data.vertices:
            if v.co.z < 0.075 and v.co.x * sign > 0.02:
                bw = sum(g.weight for g in v.groups if vg_b.get(g.group) == b_name)
                b_pts.append((float(v.co.y), float(bw)))
        arr = np.array(b_pts, dtype=np.float64)
        for k, yq in enumerate(ys_grid):
            near = arr[np.abs(arr[:, 0] - yq) < 0.008]
            if len(near):
                vals[k] = float(near[:, 1].mean())
            else:
                vals[k] = 0.0 if yq < 0.14 else 1.0
        # Enforce clean monotonic [0..1] transition with smooth shoulder so outsole/midsole/upper flex organically
        vals = np.maximum.accumulate(np.clip(vals, 0.0, 1.0))
        vals[ys_grid <= 0.125] = 0.0
        vals[ys_grid >= 0.178] = 1.0
        for _ in range(2):
            vals[1:-1] = 0.50 * vals[1:-1] + 0.25 * (vals[:-2] + vals[2:])
        vals = np.maximum.accumulate(np.clip(vals, 0.0, 1.0))
        curves[side] = (ys_grid, vals)
    return curves


def polish_work_top_and_footwear(fit: KeikoFit, body_obj: bpy.types.Object, garment_objs: dict, body_info: dict) -> None:
    """
    Surgical Wave 2 live-Mixamo polish (without altering Wave 1 modules):
      1. Outfit_Work_Top: Contour mockneck collar base along anatomical neck-trapezius line (eliminating
         lateral shoulder flare that poked through emerald lapels) & extend inner white chest panel cleanly
         past the coat opening with matched spine_03/neck_01 weights (eliminating upper-chest skin gap!).
      2. Outfit_Shoes_{Work,Gym,Casual,Sleep}: Bisect forefoot cleanly at anatomical ball flex hinges and
         unify foot_{l/r} + ball_{l/r} weights across outsole, midsole, AND upper matching Body's exact curve
         so shoes flex seamlessly at 44 deg Mixamo walk toe-off with ZERO upper/sole tear & ZERO toe poke!
    """
    an = body_info["analyzer"]
    garments_meta = body_info["garments_meta"]
    cov_masks = body_info["cov_masks"]
    KBody.reset_armature_rest(fit.arm)

    # --- 1. Outfit_Work_Top Mockneck & Inner Chest Panel Polish ---
    wt_obj = garment_objs["Outfit_Work_Top"]
    g_wt = garments_meta["Outfit_Work_Top"]
    wt_mesh = wt_obj.data
    assert g_wt.charts[0][0] == "white_mockneck_rib" and g_wt.charts[2][0] == "white_mockneck", "Unexpected Work_Top chart layout"

    # Build BVH of ONLY outer emerald coat + lapels + collar (excluding inner white vertices 0..351) in Godot Y-up!
    all_pts_g = KBody.b_to_g(np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64))
    coat_polys = [list(p.vertices) for p in wt_mesh.polygons if all(vi >= 352 for vi in p.vertices)]
    coat_bvh_g = BVHTree.FromPolygons([tuple(p) for p in all_pts_g], coat_polys)

    # 1A. Re-contour `nk_rows` (verts 0..139, 5 x 28) & `nk_in` rim (verts 140..195, 2 x 28)
    n_nk_rows, n_nk_ang = 5, 28
    th_nk = np.linspace(0.0, math.tau, n_nk_ang, endpoint=False)
    ys_nk_base = np.linspace(1.316, an.neck_y + 0.024, n_nk_rows)
    neck_c_top = all_pts_g[4 * n_nk_ang:5 * n_nk_ang].mean(axis=0)
    cz_nk_ref = float(neck_c_top[2])

    nk_rows_g = np.zeros((n_nk_rows, n_nk_ang, 3), dtype=np.float64)
    for j in range(n_nk_rows):
        fy = j / float(n_nk_rows - 1)
        for i, th in enumerate(th_nk):
            st, ct = math.sin(th), math.cos(th)
            # Gentle anatomical neck-base contour: hugs sternal notch in front & base of neck on sides
            # without flaring into shoulders/lapels OR lifting above the collarbone!
            y_lift = (1.0 - fy) * (0.015 * (st * st) + 0.008 * max(0.0, -ct))
            y_cur = float(ys_nk_base[j] + y_lift)
            cz_cur = cz_nk_ref * (0.55 + 0.45 * fy) + an.torso_cz(y_cur) * (0.45 * (1.0 - fy))
            d_out = np.array([st, 0.0, -ct], dtype=np.float64)
            _, _, r_sk = an.ray_domain("torso", np.array([0.0, y_cur, cz_cur]), d_out, max_r=0.22)
            # Cap lateral radius tightly to neck/inner-clavicle so collar NEVER pokes through emerald lapel!
            r_cap = 0.066 + 0.012 * abs(ct) - 0.008 * fy
            # Smoothly match base clearance (+5.4 mm at j=0 -> +5.8 mm at j=4) over ch_rows for a sleek rib transition!
            r = min(r_sk + 0.0054 + 0.0004 * fy, r_cap)
            p = np.array([r * st, y_cur, cz_cur - r * ct], dtype=np.float64)
            p = an.clear_body_pt(p, min_clear=0.0050, domain="torso")
            if j <= 2 and abs(p[0]) > 0.048:
                p[0] = math.copysign(min(abs(p[0]), 0.064), p[0])
                p = an.clear_body_pt(p, min_clear=0.0048, domain="torso")
            nk_rows_g[j, i] = p

    for _ in range(2):
        nk_rows_g = 0.56 * nk_rows_g + 0.22 * (np.roll(nk_rows_g, 1, axis=1) + np.roll(nk_rows_g, -1, axis=1))
    for j in range(n_nk_rows):
        for i in range(n_nk_ang):
            nk_rows_g[j, i] = an.clear_body_pt(nk_rows_g[j, i], min_clear=0.0048, domain="torso")

    # Apply updated `nk_rows` (0..139) + graded spine_03/neck_01 weights (seamless weld with chest!)
    nk_neck_fracs = (0.10, 0.20, 0.32, 0.44, 0.52)
    for j in range(n_nk_rows):
        wn = nk_neck_fracs[j]
        wlist = [("spine_03", 1.0 - wn), ("neck_01", wn)]
        for i in range(n_nk_ang):
            vi = j * n_nk_ang + i
            wt_mesh.vertices[vi].co = Vector(KBody.g_to_b(nk_rows_g[j, i]))
            _set_vert_weights(wt_obj, vi, wlist)

    # Update `nk_in` rolled top rim (140..195: row 0 = top rim outer, row 1 = tucked inner)
    top_ring = nk_rows_g[-1]
    top_c = top_ring.mean(axis=0)
    w_top_rim = [("spine_03", 0.48), ("neck_01", 0.52)]
    for i in range(n_nk_ang):
        p_out = top_ring[i]
        d_rad = KBody.unit(np.array([p_out[0] - top_c[0], 0.0, p_out[2] - top_c[2]]))
        p_in = p_out - d_rad * 0.0032 - np.array([0.0, 0.004, 0.0])
        wt_mesh.vertices[140 + i].co = Vector(KBody.g_to_b(p_out))
        wt_mesh.vertices[140 + n_nk_ang + i].co = Vector(KBody.g_to_b(p_in))
        _set_vert_weights(wt_obj, 140 + i, w_top_rim)
        _set_vert_weights(wt_obj, 140 + n_nk_ang + i, w_top_rim)

    # 1B. Re-sculpt `ch_rows` (verts 196..351, 12 x 13) seamlessly up to neck base across full collarbone width!
    n_ch_rows, n_ch_cols = 12, 13
    ys_ch = np.linspace(0.900, 1.348, n_ch_rows)
    ch_rows_g = np.zeros((n_ch_rows, n_ch_cols, 3), dtype=np.float64)
    for j, y in enumerate(ys_ch):
        # Match actual coat_gap(y) + generous 26 mm tuck margin under the emerald coat & lapels!
        gap_c = (0.008 + 0.058 * KBody.smoothstep_f(1.08, 1.31, y)) if y >= 1.08 else 0.012
        lim_x = gap_c + (0.026 if y >= 1.08 else 0.024)
        for i, u in enumerate(np.linspace(-1.0, 1.0, n_ch_cols)):
            x_tgt = float(u * lim_x)
            # Follow true clavicle/trapezius ceiling so inner chest spans 100% up into neck base (ZERO collarbone slivers!)
            # while outer wings (|x| > 0.062) stay cleanly beneath her shoulder-top contour!
            y_cur = float(y)
            if y_cur > 1.320 and abs(x_tgt) > 0.058:
                y_sh_cap = an.shoulder_top_y(x_tgt, -0.030) - 0.004
                w_out = KBody.smoothstep_f(0.058, 0.088, abs(x_tgt))
                y_cur = min(y_cur, y_cur * (1.0 - w_out) + y_sh_cap * w_out)
            cz_cur = an.torso_cz(y_cur)
            hit_f, nrm_f, _, _ = an.domain_bvhs["torso"].ray_cast(
                Vector((x_tgt, y_cur, -0.45)), Vector((0.0, 0.0, 1.0)), 0.70
            )
            if hit_f is not None:
                p_sk = np.array(hit_f, dtype=np.float64)
                n_sk = KBody.unit(np.array(nrm_f, dtype=np.float64))
                if n_sk[2] > 0.0:
                    n_sk = -n_sk
                # Tuck top overlap rows smoothly just under ribbed mockneck collar (+4.4 mm vs +5.4 mm -> zero step/Z-fight!)
                off_ch = 0.0044 if y_cur > 1.314 else 0.0050
                p = p_sk + n_sk * off_ch
            else:
                d_fb = KBody.unit(np.array([x_tgt, 0.0, -0.11]))
                _, _, r_sk = an.ray_domain("torso", np.array([0.0, y_cur, cz_cur]), d_fb, max_r=0.35)
                off_ch = 0.0044 if y_cur > 1.314 else 0.0050
                p = np.array([d_fb[0] * (r_sk + off_ch), y_cur, cz_cur + d_fb[2] * (r_sk + off_ch)], dtype=np.float64)
            p = an.clear_body_pt(p, min_clear=0.0040 if y_cur > 1.314 else 0.0044, domain="torso")

            # Guarantee outer tucked wings stay strictly >= 4.5 mm BEHIND FRONT emerald coat/lapel (NEVER clamp to back panel!)
            if abs(u) > 0.45:
                ch_hit, ch_nrm, _, _ = coat_bvh_g.ray_cast(Vector((p[0], p[1], -0.45)), Vector((0.0, 0.0, 1.0)), 0.70)
                if ch_hit is not None and float(ch_hit.z) < cz_cur - 0.015 and float(ch_nrm.z) < -0.20:
                    z_coat = float(ch_hit.z)
                    if p[2] < z_coat + 0.0045 and (z_coat - p[2]) < 0.025:
                        p[2] = z_coat + 0.0045
                        p = an.clear_body_pt(p, min_clear=0.0038, domain="torso")
            ch_rows_g[j, i] = p

    for _ in range(2):
        ch_rows_g[:, 1:-1, :] = 0.56 * ch_rows_g[:, 1:-1, :] + 0.22 * (ch_rows_g[:, :-2, :] + ch_rows_g[:, 2:, :])
    for j in range(n_ch_rows):
        for i in range(n_ch_cols):
            ch_rows_g[j, i] = an.clear_body_pt(ch_rows_g[j, i], min_clear=0.0044, domain="torso")

    # Transfer torso weights to ch_rows & match top-center row smoothly to nk_rows base (spine_03 + 10% neck_01!)
    ch_flat = ch_rows_g.reshape(-1, 3)
    ch_ws = an.transfer_weights_domain(ch_flat, domain="torso", allowed_bones=KBody.TORSO_ONLY_BONES)
    for j in range(n_ch_rows):
        for i in range(n_ch_cols):
            k = j * n_ch_cols + i
            vi = 196 + k
            wt_mesh.vertices[vi].co = Vector(KBody.g_to_b(ch_rows_g[j, i]))
            w_row = list(ch_ws[k])
            if j >= n_ch_rows - 2 and abs(ch_rows_g[j, i, 0]) < 0.055:
                wf_top = 0.08 if j == n_ch_rows - 1 else 0.04
                w_dict = dict(w_row)
                w_dict["neck_01"] = w_dict.get("neck_01", 0.0) + wf_top
                w_dict["spine_03"] = max(0.0, w_dict.get("spine_03", 0.0))
                w_row = sorted(w_dict.items(), key=lambda kv: -kv[1])[:4]
            _set_vert_weights(wt_obj, vi, w_row)
    wt_mesh.update()
    # Refresh Work_Top covered body mask after re-contouring mockneck & inner chest!
    cov_masks["Outfit_Work_Top"], _ = KBody._compute_covered_body_mask(
        an, wt_obj, g_wt.shell_poly_mask | g_wt.inner_poly_mask
    )

    # Micro-pushout ONLY on refined inner white mockneck/chest verts (0..351) across all 8 extreme poses (< 2s)
    # so any curved-surface chord graze over collarbone/neck/sternum is driven cleanly to 0 clips!
    pose_items = list(KBody.EXTREME_8_POSES.items())
    wt_body_cache = KBody._cache_posed_inner_mesh(fit.arm, body_obj, pose_items)
    body_regs = [KBody._bone_region_code(b) for b in an.primary_bone]
    wt_regs = KBody._mesh_primary_regions(wt_obj)
    wt_adj = KBody._build_vert_adj(wt_mesh)
    wt_comb = g_wt.shell_poly_mask | g_wt.inner_poly_mask
    vg_wt = {vg.index: vg.name for vg in wt_obj.vertex_groups}
    wt_pbones = []
    for v in wt_mesh.vertices:
        bb, bw = "spine_03", -1.0
        for grp in v.groups:
            if grp.weight > bw and grp.group in vg_wt:
                bb, bw = vg_wt[grp.group], grp.weight
        wt_pbones.append(bb)

    wt_dmap = KBody._build_detail_to_shell_map(g_wt)
    wt_orig_co = np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64)
    for _it in range(12):
        rest_co = np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64)
        rest_nrm = np.array([tuple(v.normal) for v in wt_mesh.vertices], dtype=np.float64)
        req_vec = np.zeros_like(rest_co)
        req_cnt = np.zeros(len(rest_co), dtype=np.float64)
        req_mag = np.zeros(len(rest_co), dtype=np.float64)
        tot_wt = 0
        for pname, pspec in pose_items:
            KBody.apply_pose_to_armature(fit.arm, pspec)
            bone_rots = wt_body_cache[pname][3]
            nc, _, recs = KBody.evaluate_garment_clip_in_pose(
                fit.arm, body_obj, wt_obj, cov_masks["Outfit_Work_Top"], wt_comb, clip_margin=0.0020,
                inner_regions=body_regs, garment_v_regions=wt_regs, cached_inner=wt_body_cache[pname],
            )
            tot_wt += nc
            for _, f_verts, _, pvec in recs:
                mag = float(np.linalg.norm(pvec))
                boost = min(0.0055, mag * 1.15 + 0.0010)
                pdir = Vector(pvec / max(mag, 1e-9))
                for gv in f_verts:
                    rmat = bone_rots.get(wt_pbones[gv])
                    d_rest = np.array(rmat.transposed() @ pdir, dtype=np.float64) if rmat is not None else rest_nrm[gv]
                    dn = float(np.linalg.norm(d_rest))
                    d_rest = d_rest / dn if dn > 1e-8 else rest_nrm[gv]
                    if boost > req_mag[gv]:
                        req_mag[gv] = boost
                    req_vec[gv] += d_rest * boost
                    req_cnt[gv] += 1.0
                    for nb in wt_adj[gv]:
                        b1 = boost * 0.55
                        if b1 > req_mag[nb]:
                            req_mag[nb] = b1
                        req_vec[nb] += d_rest * b1
                        req_cnt[nb] += 0.55
        if tot_wt == 0:
            break
        active = req_cnt > 1e-6
        if not np.any(active):
            break
        step = np.zeros_like(rest_co)
        avg = req_vec[active] / req_cnt[active, None]
        anrm = np.linalg.norm(avg, axis=1, keepdims=True)
        step[active] = np.where(anrm > 1e-8, avg / np.maximum(anrm, 1e-8), rest_nrm[active]) * req_mag[active, None]
        cand = rest_co + step
        tot_d = cand - wt_orig_co
        tot_l = np.linalg.norm(tot_d, axis=1)
        over = tot_l > 0.014
        if np.any(over):
            cand[over] = wt_orig_co[over] + tot_d[over] * (0.014 / np.maximum(tot_l[over], 1e-9))[:, None]
        for vi in np.flatnonzero(active):
            wt_mesh.vertices[int(vi)].co = Vector(cand[int(vi)])
        wt_mesh.update()
    KBody.reset_armature_rest(fit.arm)
    # Sync any 3D coat details (lapels/collar/pockets) that sit on pushed shell vertices + keep nk_in rim glued!
    if wt_dmap:
        cur_co = np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64)
        delta_wt = cur_co - wt_orig_co
        for dv, sv in wt_dmap.items():
            if dv >= 196 and float(np.linalg.norm(delta_wt[sv])) > 1e-6:
                wt_mesh.vertices[dv].co = Vector(wt_orig_co[dv] + delta_wt[sv])
    for i in range(n_nk_ang):
        wt_mesh.vertices[140 + i].co = wt_mesh.vertices[4 * n_nk_ang + i].co.copy()
    wt_mesh.update()
    cov_masks["Outfit_Work_Top"], _ = KBody._compute_covered_body_mask(
        an, wt_obj, g_wt.shell_poly_mask | g_wt.inner_poly_mask
    )

    nk_x_max = max(abs(wt_mesh.vertices[i].co.x) for i in range(140))
    ch_x_max = max(abs(wt_mesh.vertices[i].co.x) for i in range(196, 352))
    print(
        f"  [Polish WorkTop] nk_rows max|x|={nk_x_max:.4f} m | "
        f"ch_rows max|x|={ch_x_max:.4f} m (seamless mockneck + zero lapel poke + 0 clips!)"
    )

    # --- 2. Unified Footwear Ball-Flex Hinge Bisection + Exact Body foot/ball Skinning ---
    ball_curves = _extract_body_ball_curves(body_obj)
    flex_planes_y = (0.136, 0.154, 0.172)

    for sh_nm in SHOE_MESHES:
        sh_obj = garment_objs[sh_nm]
        sh_mesh = sh_obj.data
        g_sh = garments_meta[sh_nm]

        # 2A. Bisect sneaker/moccasin meshes at anatomical ball flex hinges while PRESERVING exact shell_poly_mask!
        if sh_nm in ("Outfit_Shoes_Work", "Outfit_Shoes_Gym", "Outfit_Shoes_Casual"):
            bm = bmesh.new()
            bm.from_mesh(sh_mesh)
            bm.faces.ensure_lookup_table()
            shell_layer = bm.faces.layers.int.new("is_shell")
            for fi, f in enumerate(bm.faces):
                # Preserve exact original outer shell mask across flex-hinge bisection (excludes open ankle-sock/laces!)
                is_orig_shell = bool(g_sh.shell_poly_mask[fi]) if fi < len(g_sh.shell_poly_mask) else False
                f[shell_layer] = 1 if is_orig_shell else 0
            for py in flex_planes_y:
                geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
                bmesh.ops.bisect_plane(
                    bm, geom=geom, dist=1e-4,
                    plane_co=Vector((0.0, py, 0.0)),
                    plane_no=Vector((0.0, 1.0, 0.0)),
                    use_snap_center=False, clear_inner=False, clear_outer=False,
                )
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
            bm.faces.ensure_lookup_table()
            new_shell_mask = np.array([bool(f[shell_layer]) for f in bm.faces], dtype=bool)
            bm.to_mesh(sh_mesh)
            bm.free()
            sh_mesh.polygons.foreach_set("use_smooth", [True] * len(sh_mesh.polygons))
            sh_mesh.update()
            g_sh.shell_poly_mask = new_shell_mask
            g_sh.inner_poly_mask = np.zeros(len(sh_mesh.polygons), dtype=bool)
            g_sh.detail_poly_mask = ~new_shell_mask

        # 2B. Unify foot_{side} + ball_{side} weights across EVERY forefoot vertex (outsole, midsole, upper, tongue, laces!)
        vg_names = {vg.index: vg.name for vg in sh_obj.vertex_groups}
        n_ball = 0
        for v in sh_mesh.vertices:
            side = "l" if v.co.x < 0.0 else "r"
            y_grid, b_vals = ball_curves[side]
            if v.co.z < 0.068:
                wb = float(np.interp(float(v.co.y), y_grid, b_vals))
                wf = 1.0 - wb
                if wb > 0.01:
                    n_ball += 1
                _set_vert_weights(sh_obj, v.index, [(f"foot_{side}", wf), (f"ball_{side}", wb)])
            else:
                # Ankle cuff/sock above 68 mm: strictly non-arm calf/foot weights from Body!
                allowed = KBody.LEG_BONES_L if side == "l" else KBody.LEG_BONES_R
                cur_w = [
                    (vg_names[g.group], float(g.weight))
                    for g in v.groups
                    if g.group in vg_names and vg_names[g.group] in allowed and vg_names[g.group] != f"ball_{side}" and g.weight > 1e-5
                ]
                if not cur_w:
                    p_g = KBody.b_to_g(np.array(tuple(v.co), dtype=np.float64))
                    cur_w = an.transfer_weights_domain([p_g], domain=f"leg_{side}", allowed_bones=allowed - {f"ball_{side}"})[0]
                _set_vert_weights(sh_obj, v.index, cur_w)

        # Keep shoe rest sole strictly flush at z = 0.0000 m!
        min_z = min(v.co.z for v in sh_mesh.vertices)
        if abs(min_z) > 1e-5:
            for v in sh_mesh.vertices:
                v.co.z -= min_z
            sh_mesh.update()

        cov_masks[sh_nm], _ = KBody._compute_covered_body_mask(an, sh_obj, g_sh.shell_poly_mask)
        print(f"  [Polish Shoe]    {sh_nm:22s}: verts={len(sh_mesh.vertices):4d} | unified ball_l/r verts={n_ball:4d}")


def verify_and_solve_mixamo_walk_footwear(fit: KeikoFit, body_obj: bpy.types.Object, garment_objs: dict, body_info: dict) -> None:
    """Verify & guarantee ZERO bare-foot clips across the ENTIRE real Mixamo `walk` cycle (up to 44 deg ball bend!)."""
    arm = fit.arm
    walk_act = bpy.data.actions.get("walk")
    assert walk_act is not None, "Missing embedded Mixamo walk action!"

    an = body_info["analyzer"]
    garments_meta = body_info["garments_meta"]
    cov_masks = body_info["cov_masks"]
    body_regions = [KBody._bone_region_code(b) for b in an.primary_bone]

    f_start = int(round(walk_act.frame_range[0]))
    f_end = int(round(walk_act.frame_range[1]))
    sample_frames = list(range(f_start, f_end + 1, 2))
    if sample_frames[-1] != f_end:
        sample_frames.append(f_end)

    arm.data.pose_position = "POSE"
    arm.animation_data.use_nla = False
    arm.animation_data.action = walk_act

    # Pre-cache posed Body meshes across all Mixamo walk frames once
    walk_body_cache = {}
    for fr in sample_frames:
        bpy.context.scene.frame_set(fr)
        deps = bpy.context.evaluated_depsgraph_get()
        ev = body_obj.evaluated_get(deps)
        me = ev.to_mesh()
        try:
            mw = ev.matrix_world.copy()
            rot = mw.to_3x3()
            pts = [mw @ v.co for v in me.vertices]
            nrms = [(rot @ v.normal).normalized() for v in me.vertices]
            polys = [list(p.vertices) for p in me.polygons]
            bvh = BVHTree.FromPolygons([tuple(p) for p in pts], polys)
            bone_rots = {}
            arm_mw = arm.matrix_world
            arm_inv = arm_mw.inverted()
            for pb in arm.pose.bones:
                m_skin = arm_mw @ pb.matrix @ pb.bone.matrix_local.inverted() @ arm_inv
                bone_rots[pb.name] = m_skin.to_3x3()
            walk_body_cache[fr] = (pts, nrms, bvh, bone_rots)
        finally:
            ev.to_mesh_clear()

    # Check & push out any rare forefoot graze across all 4 shoes + verify Outfit_Work_Top across Mixamo walk!
    for sh_nm in SHOE_MESHES:
        sh_obj = garment_objs[sh_nm]
        sh_mesh = sh_obj.data
        g_sh = garments_meta[sh_nm]
        sh_regs = KBody._mesh_primary_regions(sh_obj)
        adj = KBody._build_vert_adj(sh_mesh)
        vg_names = {vg.index: vg.name for vg in sh_obj.vertex_groups}
        pbones = []
        for v in sh_mesh.vertices:
            best_b, best_w = "foot_l", -1.0
            for grp in v.groups:
                if grp.weight > best_w and grp.group in vg_names:
                    best_b, best_w = vg_names[grp.group], grp.weight
            pbones.append(best_b)

        orig_co = np.array([tuple(v.co) for v in sh_mesh.vertices], dtype=np.float64)
        for it in range(8):
            rest_co = np.array([tuple(v.co) for v in sh_mesh.vertices], dtype=np.float64)
            rest_nrm = np.array([tuple(v.normal) for v in sh_mesh.vertices], dtype=np.float64)
            req_vec = np.zeros_like(rest_co)
            req_cnt = np.zeros(len(rest_co), dtype=np.float64)
            req_mag = np.zeros(len(rest_co), dtype=np.float64)
            tot_c = 0
            for fr in sample_frames:
                bpy.context.scene.frame_set(fr)
                nc, _, recs = KBody.evaluate_garment_clip_in_pose(
                    arm, body_obj, sh_obj, cov_masks[sh_nm], g_sh.shell_poly_mask, clip_margin=0.0018,
                    inner_regions=body_regions, garment_v_regions=sh_regs, cached_inner=walk_body_cache[fr],
                )
                tot_c += nc
                bone_rots = walk_body_cache[fr][3]
                for _, f_verts, _, pvec in recs:
                    mag = float(np.linalg.norm(pvec))
                    boost = min(0.0045, mag * 1.15 + 0.0010)
                    pdir = Vector(pvec / max(mag, 1e-9))
                    for gv in f_verts:
                        rmat = bone_rots.get(pbones[gv])
                        d_rest = np.array(rmat.transposed() @ pdir, dtype=np.float64) if rmat is not None else rest_nrm[gv]
                        dn = float(np.linalg.norm(d_rest))
                        d_rest = d_rest / dn if dn > 1e-8 else rest_nrm[gv]
                        if boost > req_mag[gv]:
                            req_mag[gv] = boost
                        req_vec[gv] += d_rest * boost
                        req_cnt[gv] += 1.0
                        for nb in adj[gv]:
                            b1 = boost * 0.60
                            if b1 > req_mag[nb]:
                                req_mag[nb] = b1
                            req_vec[nb] += d_rest * b1
                            req_cnt[nb] += 0.60
            if tot_c == 0:
                break
            active = req_cnt > 1e-6
            step = np.zeros_like(rest_co)
            if np.any(active):
                avg = req_vec[active] / req_cnt[active, None]
                anrm = np.linalg.norm(avg, axis=1, keepdims=True)
                step[active] = np.where(anrm > 1e-8, avg / np.maximum(anrm, 1e-8), rest_nrm[active]) * req_mag[active, None]
            cand = rest_co + step
            tot_d = cand - orig_co
            tot_l = np.linalg.norm(tot_d, axis=1)
            over = tot_l > 0.012
            if np.any(over):
                cand[over] = orig_co[over] + tot_d[over] * (0.012 / np.maximum(tot_l[over], 1e-9))[:, None]
            cand[:, 2] = np.maximum(cand[:, 2], 0.0)
            for vi in range(len(cand)):
                sh_mesh.vertices[vi].co = Vector(cand[vi])
            sh_mesh.update()

        # Final zero-margin audit across ALL Mixamo walk frames!
        walk_clips = 0
        for fr in sample_frames:
            bpy.context.scene.frame_set(fr)
            nc, _, _ = KBody.evaluate_garment_clip_in_pose(
                arm, body_obj, sh_obj, cov_masks[sh_nm], g_sh.shell_poly_mask, clip_margin=0.0,
                inner_regions=body_regions, garment_v_regions=sh_regs, cached_inner=walk_body_cache[fr],
            )
            walk_clips += nc
        print(f"  [Mixamo Walk Audit] {sh_nm:22s}: {walk_clips} bare-foot clips across {len(sample_frames)} walk frames")
        assert walk_clips == 0, f"Mixamo walk foot clip remained on {sh_nm}: {walk_clips}"

    # Solve & verify Outfit_Work_Top across Mixamo walk frames as well (driving any single-vert graze to 0)!
    wt_obj = garment_objs["Outfit_Work_Top"]
    wt_mesh = wt_obj.data
    g_wt = garments_meta["Outfit_Work_Top"]
    wt_regs = KBody._mesh_primary_regions(wt_obj)
    wt_adj = KBody._build_vert_adj(wt_mesh)
    wt_comb = g_wt.shell_poly_mask | g_wt.inner_poly_mask
    wt_dmap = KBody._build_detail_to_shell_map(g_wt)
    vg_wt = {vg.index: vg.name for vg in wt_obj.vertex_groups}
    wt_pbones = []
    for v in wt_mesh.vertices:
        bb, bw = "spine_03", -1.0
        for grp in v.groups:
            if grp.weight > bw and grp.group in vg_wt:
                bb, bw = vg_wt[grp.group], grp.weight
        wt_pbones.append(bb)
    wt_orig_co = np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64)
    for _it in range(6):
        rest_co = np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64)
        rest_nrm = np.array([tuple(v.normal) for v in wt_mesh.vertices], dtype=np.float64)
        req_vec = np.zeros_like(rest_co)
        req_cnt = np.zeros(len(rest_co), dtype=np.float64)
        req_mag = np.zeros(len(rest_co), dtype=np.float64)
        tot_wt = 0
        for fr in sample_frames:
            bpy.context.scene.frame_set(fr)
            nc, _, recs = KBody.evaluate_garment_clip_in_pose(
                arm, body_obj, wt_obj, cov_masks["Outfit_Work_Top"], wt_comb, clip_margin=0.0012,
                inner_regions=body_regions, garment_v_regions=wt_regs, cached_inner=walk_body_cache[fr],
            )
            tot_wt += nc
            bone_rots = walk_body_cache[fr][3]
            for _, f_verts, _, pvec in recs:
                mag = float(np.linalg.norm(pvec))
                boost = min(0.0040, mag * 1.15 + 0.0008)
                pdir = Vector(pvec / max(mag, 1e-9))
                for gv in f_verts:
                    rmat = bone_rots.get(wt_pbones[gv])
                    d_rest = np.array(rmat.transposed() @ pdir, dtype=np.float64) if rmat is not None else rest_nrm[gv]
                    dn = float(np.linalg.norm(d_rest))
                    d_rest = d_rest / dn if dn > 1e-8 else rest_nrm[gv]
                    if boost > req_mag[gv]:
                        req_mag[gv] = boost
                    req_vec[gv] += d_rest * boost
                    req_cnt[gv] += 1.0
                    for nb in wt_adj[gv]:
                        b1 = boost * 0.55
                        if b1 > req_mag[nb]:
                            req_mag[nb] = b1
                        req_vec[nb] += d_rest * b1
                        req_cnt[nb] += 0.55
        if tot_wt == 0:
            break
        active = req_cnt > 1e-6
        if not np.any(active):
            break
        step = np.zeros_like(rest_co)
        avg = req_vec[active] / req_cnt[active, None]
        anrm = np.linalg.norm(avg, axis=1, keepdims=True)
        step[active] = np.where(anrm > 1e-8, avg / np.maximum(anrm, 1e-8), rest_nrm[active]) * req_mag[active, None]
        cand = rest_co + step
        tot_d = cand - wt_orig_co
        tot_l = np.linalg.norm(tot_d, axis=1)
        over = tot_l > 0.010
        if np.any(over):
            cand[over] = wt_orig_co[over] + tot_d[over] * (0.010 / np.maximum(tot_l[over], 1e-9))[:, None]
        for vi in np.flatnonzero(active):
            wt_mesh.vertices[int(vi)].co = Vector(cand[int(vi)])
        wt_mesh.update()
    if wt_dmap:
        cur_co = np.array([tuple(v.co) for v in wt_mesh.vertices], dtype=np.float64)
        delta_wt = cur_co - wt_orig_co
        for dv, sv in wt_dmap.items():
            if dv >= 196 and float(np.linalg.norm(delta_wt[sv])) > 1e-6:
                wt_mesh.vertices[dv].co = Vector(wt_orig_co[dv] + delta_wt[sv])
        wt_mesh.update()

    wt_walk_clips = 0
    for fr in sample_frames:
        bpy.context.scene.frame_set(fr)
        nc, _, _ = KBody.evaluate_garment_clip_in_pose(
            arm, body_obj, wt_obj, cov_masks["Outfit_Work_Top"], wt_comb,
            clip_margin=0.0, inner_regions=body_regions, garment_v_regions=wt_regs, cached_inner=walk_body_cache[fr],
        )
        wt_walk_clips += nc
    print(f"  [Mixamo Walk Audit] {'Outfit_Work_Top':22s}: {wt_walk_clips} clips across {len(sample_frames)} walk frames")
    assert wt_walk_clips == 0, f"Mixamo walk clip remained on Outfit_Work_Top: {wt_walk_clips}"

    # Cleanly restore armature to rest/NLA playback state!
    arm.animation_data.action = None
    arm.animation_data.use_nla = True
    KBody.reset_armature_rest(arm)
    bpy.context.scene.frame_set(1)


# ---------------------------------------------------------------------------
# 3. Hard-Contract Binary GLB Verification
# ---------------------------------------------------------------------------
def verify_keiko_glb(path: Path, fit: KeikoFit) -> dict:
    with path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON" and length == path.stat().st_size
        doc = json.loads(f.read(size))
        bsz, bkind = struct.unpack("<I4s", f.read(8))
        assert bkind == b"BIN\x00"
        blob = f.read(bsz)

    # 1. Zero lights, zero cameras, zero negative scales!
    ext_lights = doc.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", [])
    assert len(ext_lights) == 0, f"Unexpected lights in GLB: {len(ext_lights)}"
    assert len(doc.get("cameras", [])) == 0, f"Unexpected cameras in GLB: {len(doc.get('cameras', []))}"

    nodes = doc["nodes"]
    for nd in nodes:
        sc = nd.get("scale", [1.0, 1.0, 1.0])
        assert all(s > 0.0 for s in sc), f"Negative/zero scale on node {nd.get('name')}: {sc}"

    # 2. Exact 53-bone rig.game_engine skeleton (identity rest rotations!)
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    joint_names = [j["name"] for j in joints]
    assert len(joints) == 53, f"Expected 53 bones, got {len(joints)}"
    assert set(joint_names) == set(fit.order), "Joint name mismatch"
    for j in joints:
        if np.linalg.norm(j.get("rotation", [0, 0, 0, 1])[:3]) > 0.0001:
            raise ValueError(f"Non-identity rest rotation on {j['name']}")

    arm_joint_ids = {idx for idx, nm in enumerate(joint_names) if nm in KBody.ARM_BONES}
    calf_joint_ids = {idx for idx, nm in enumerate(joint_names) if nm in ("calf_l", "calf_r")}

    def read_acc(acc_idx: int) -> np.ndarray:
        acc = doc["accessors"][acc_idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        comp = {5121: np.uint8, 5123: np.uint16, 5126: np.float32}[acc["componentType"]]
        n_comp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
        return np.frombuffer(blob, dtype=comp, count=acc["count"] * n_comp, offset=off).reshape(acc["count"], n_comp)

    # 3. Exact 23 meshes!
    expected_meshes = CORE_MESHES | KBody.ALL_OUTFIT_MESHES
    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    assert set(meshes.keys()) == expected_meshes, (
        f"Mesh set mismatch! missing={expected_meshes - set(meshes.keys())}, extra={set(meshes.keys()) - expected_meshes}"
    )

    tri_by_mesh = {}
    min_y_all, max_y_all = 9e9, -9e9
    for nm, m in meshes.items():
        tri_by_mesh[nm] = sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"])
        acc_p = doc["accessors"][m["primitives"][0]["attributes"]["POSITION"]]
        min_y_all = min(min_y_all, float(acc_p["min"][1]))
        max_y_all = max(max_y_all, float(acc_p["max"][1]))

    # 4. Shoe soles strictly flush at y = 0.000 m!
    for sh_nm in SHOE_MESHES:
        acc_p = doc["accessors"][meshes[sh_nm]["primitives"][0]["attributes"]["POSITION"]]
        sh_min_y = float(acc_p["min"][1])
        assert abs(sh_min_y) <= 0.0006, f"Shoe {sh_nm} sole not flush at y=0.000 m: min_y={sh_min_y:.5f}"

    # 5. Binary GLB skin-weight audit: 0 stray arm weights on all 11 lower-body/shoe/modesty meshes!
    for nm in sorted(KBody.LOWER_BODY_NO_ARM_MESHES):
        pr = meshes[nm]["primitives"][0]
        j_arr = read_acc(pr["attributes"]["JOINTS_0"])
        w_arr = read_acc(pr["attributes"]["WEIGHTS_0"])
        stray = 0
        non_calf = 0
        for vi in range(len(j_arr)):
            for k in range(4):
                if w_arr[vi, k] > 1e-4:
                    jid = int(j_arr[vi, k])
                    if jid in arm_joint_ids:
                        stray += 1
                    if nm == "Outfit_Toilet_PantsDown" and jid not in calf_joint_ids:
                        non_calf += 1
        assert stray == 0, f"Stray arm weights found on {nm}: {stray} joint influences!"
        if nm == "Outfit_Toilet_PantsDown":
            assert non_calf == 0, f"Outfit_Toilet_PantsDown must skin strictly to calf_l/calf_r, found {non_calf}!"

    # 6. Hair vertex color COLOR_0 + TANGENT + zero COLOR_1!
    for req_hair in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        pr = meshes[req_hair]["primitives"][0]
        attrs = set(pr["attributes"].keys())
        assert "COLOR_0" in attrs, f"Missing COLOR_0 on {req_hair}"
        assert "COLOR_1" not in attrs, f"Duplicate COLOR_1 on {req_hair}"
        assert "TANGENT" in attrs, f"Missing TANGENT on {req_hair}"
        acc_c0 = doc["accessors"][pr["attributes"]["COLOR_0"]]
        assert acc_c0["type"] == "VEC4" and acc_c0["componentType"] in (5123, 5126)

    # 7. Morph targets on Body, EyeWetness, Eyelashes (and Eyebrows)!
    for m_nm in ("Body", "EyeWetness", "Eyelashes", "Eyebrows"):
        tn = meshes[m_nm].get("extras", {}).get("targetNames", [])
        assert "eyes_closed" in tn and "smile_warm" in tn, f"Missing morph targets on {m_nm}: {tn}"

    # 8. Exact 5 Mixamo NLA clips!
    clips = sorted(a["name"] for a in doc.get("animations", []))
    assert clips == EXPECTED_CLIPS, f"Animation clips mismatch: got {clips}, expected {EXPECTED_CLIPS}"

    # 9. Triangle & GLB size report!
    core_tris = sum(tri_by_mesh[m] for m in CORE_MESHES)
    print("\n=== Wave 2 Merged Keiko Takahashi GLB Verification ===")
    for nm in sorted(tri_by_mesh):
        print(f"  {nm:26s}: {tri_by_mesh[nm]:6d} tris")
    max_active = 0
    for okey, oset in KBody.OUTFIT_GROUPS.items():
        active_tris = core_tris + sum(tri_by_mesh[m] for m in oset)
        max_active = max(max_active, active_tris)
        print(f"  [Active Outfit '{okey:11s}'] {active_tris:6d} tris")

    mb = path.stat().st_size / (1024.0 * 1024.0)
    print(f"  [Weights OK] 0 stray arm weights across all 11 lower-body/shoe/modesty meshes; Toilet_PantsDown 100% calf_l/calf_r")
    print(f"  [Bounds OK]  Godot Y=[{min_y_all:.4f}, {max_y_all:.4f}] m | 0 lights | 0 cameras | 0 negative scales")
    print(f"[GLB OK] {path.name}: {mb:.2f} MB (<= 15.0 MB) | 23 meshes | 53 bones | max_active={max_active:,} tris | clips={clips}")
    assert mb <= 15.0, f"GLB exceeded 15.0 MB budget: {mb:.2f} MB"

    return {
        "mb": mb,
        "bytes": path.stat().st_size,
        "tris": tri_by_mesh,
        "core_tris": core_tris,
        "max_active": max_active,
        "clips": clips,
        "min_y": min_y_all,
        "max_y": max_y_all,
    }


# ---------------------------------------------------------------------------
# 4. Master Wave 2 Assembly Entrypoint
# ---------------------------------------------------------------------------
def build_keiko_takahashi() -> dict:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    MERGED_QA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_face_tex = MERGED_QA_DIR / "_tmp_face_tex"
    tmp_face_tex.mkdir(parents=True, exist_ok=True)

    # Confirm existing Wave 1 textures & ultra_config.json are present (READ-ONLY — never overwritten!)
    assert (KEIKO_TEX_DIR / "ultra_config.json").exists(), f"Missing {KEIKO_TEX_DIR / 'ultra_config.json'}"
    assert (KEIKO_TEX_DIR / "hair_atlas_alpha.png").exists(), f"Missing 4K hair atlas in {KEIKO_TEX_DIR}"

    print("=== Wave 2 Master Assembly: Dr. Keiko Takahashi (v3 Face/Hair + Zero-Clip 15 Garments) ===")

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        # 1. Anatomy & 53-bone rig.game_engine (KEIKO_MACRO + v3 FACE_TARGETS)
        fit = KeikoFit(assets)

        # 2. Full Anatomical Body Mesh (un-recessed natural anatomy + eyes_closed & smile_warm shape keys)
        body_obj, old_to_new = P.create_blender_mesh_obj(
            "Body", fit.skin, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)], ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        body_obj.active_shape_key_index = 0
        if body_obj.data.shape_keys:
            for kb in body_obj.data.shape_keys.key_blocks:
                kb.value = 0.0

        # 3. Wave 1 Face Module: Post-MPFB Head Micro-Sculpt (strictly above neck seam!)
        head_info = {
            "fit": fit,
            "body_old_to_new": old_to_new,
            "eye_y": fit.eye_y,
            "front": fit.front,
            "eyes": fit.eyes,
            "qa_dir": MERGED_QA_DIR,
            "force_bake_atlas": False,
        }
        KFace.refine_head_mesh_post_mpfb(body_obj, head_info)

        # 4. Wave 1 Face Module: Eyes, EyeWetness, ScalpUnderCap, HairCore, HairFringe, Eyebrows, Eyelashes
        #    (Reads existing 4K Cycles hair atlas from KEIKO_TEX_DIR read-only!)
        KFace.build_head_groom_and_eyes(fit.arm, body_obj, head_info, KEIKO_TEX_DIR)

        # 5. Wave 1 Face Module: 4K->2K Packed Skin + 2K Packed Eyes Textures
        #    (Writes temp sidecar PNG/JSON to MERGED_QA_DIR/_tmp_face_tex so game/assets/npc/textures/keiko/* stays untouched!)
        KFace.build_face_textures_and_config(tmp_face_tex, body_obj, head_info["eyes_obj"], head_info)

        # 6. Wave 1 Body Garments Module: All 15 Split Garments, Footwear & 8-Pose Zero-Clip Solver!
        body_info = {
            "occluders": [head_info["eyes_obj"], head_info["hair_objs"]["HairCore"]],
            "bake_cycles_ao": True,
            "ao_samples": 20,
            "pushout_iters": 22,
            "run_final_audit": True,
        }
        garment_objs = KBody.build_body_garments_and_shoes(fit.arm, body_obj, body_info)
        audit_res = body_info.get("audit_8pose", {})
        assert int(audit_res.get("total_clips", -1)) == 0, f"8-pose zero-clip audit failed: {audit_res}"

        # 6B. Surgical Wave 2 Live-Mixamo Polish (Mockneck/Chest + Unified Shoe Ball-Flex Skinning!)
        polish_work_top_and_footwear(fit, body_obj, garment_objs, body_info)

        # Re-run full 8-pose audit on updated Work_Top + bisected Footwear!
        post_audit = KBody.audit_all_outfits_8_poses(
            body_info["analyzer"], body_info["garments_meta"], body_info["cov_masks"]
        )
        print(
            f"[Wave 2 Post-Polish 8-Pose Audit] total_clips={post_audit['total_clips']} "
            f"(worst_pen={post_audit['worst_pen_mm']:.2f} mm)"
        )
        assert int(post_audit["total_clips"]) == 0, f"Post-polish 8-pose audit failed: {post_audit}"

        # Normalize all 4 shoe soles strictly flush to y = 0.0000 m (Blender Z = 0.0000 m)
        for sh_nm in SHOE_MESHES:
            sh_m = garment_objs[sh_nm].data
            min_z = min(v.co.z for v in sh_m.vertices)
            if abs(min_z) > 1e-5:
                for v in sh_m.vertices:
                    v.co.z -= min_z
                sh_m.update()

    # 7. Guarantee clean glTF-native direct COLOR_0 hair materials & zero lights/cameras before export
    KFace.swap_hair_materials_for_gltf_export(head_info["hair_objs"], KEIKO_TEX_DIR)
    for obj in list(bpy.data.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(obj, do_unlink=True)
    if bpy.context.scene.world is not None:
        bpy.context.scene.world = None

    # 8. Embed all 5 Mixamo 53-bone NLA clips & verify 0 bare-foot/torso clips across real Mixamo walk!
    author_keiko_animations(fit, garment_objs["Outfit_Shoes_Work"])
    verify_and_solve_mixamo_walk_footwear(fit, body_obj, garment_objs, body_info)
    # Re-verify shoe soles stay strictly flush at y = 0.0000 m after any Mixamo forefoot clearance!
    for sh_nm in SHOE_MESHES:
        sh_m = garment_objs[sh_nm].data
        min_z = min(v.co.z for v in sh_m.vertices)
        if abs(min_z) > 1e-5:
            for v in sh_m.vertices:
                v.co.z -= min_z
            sh_m.update()
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_render = False
            obj.hide_viewport = False
            if obj.data.shape_keys:
                obj.active_shape_key_index = 0
                for kb in obj.data.shape_keys.key_blocks:
                    kb.value = 0.0

    fit.arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    # 9. Export Final Production GLB!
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

    stats = verify_keiko_glb(OUT_GLB, fit)
    print(f"=== Wave 2 Dr. Keiko Takahashi Assembly Complete in {time.time() - t0:.1f}s ===")
    return stats


if __name__ == "__main__":
    build_keiko_takahashi()
