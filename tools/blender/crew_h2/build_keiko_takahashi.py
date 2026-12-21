#!/usr/bin/env python3
"""
Watney Protocol — Dr. Keiko Takahashi AAA Rigged Character & 5-Outfit Pipeline (CC0)
Blender 5.3.1 + MPFB2 + Cycles AO/Normal Baking + BVH-Conformed Marschner Hair Cards.

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/build_keiko_takahashi.py

Outputs:
  - game/assets/npc/keiko_takahashi.glb
  - game/assets/npc/textures/keiko/ultra_config.json
  - game/assets/npc/textures/keiko/skin_mask.png
  - game/assets/npc/textures/keiko/sclera_normal.png
  - QA renders in scratch/h2_realism_qa/keiko/ (portrait front, 3/4, side/back hair, 5-outfit contact sheet)
"""

import json
import math
import os
import struct
import sys
import time
import zipfile
from collections import defaultdict
from itertools import product
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Shared Pipeline Imports
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
TOOLS_BLENDER_DIR = SCRIPT_PATH.parent.parent
REPO_ROOT = TOOLS_BLENDER_DIR.parent.parent
if str(TOOLS_BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_BLENDER_DIR))

import build_human_blender as P
import build_harlan_stage3 as S3

DATA = Path(P.MPFB_DATA)
PBR = Path(P.TMP_CACHE).parent / "wp_pbr_cache"
HARLAN_V2_TEX = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "harlan_v2"
KEIKO_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "keiko"
OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "keiko_takahashi.glb"
QA_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\h2_realism_qa\keiko"
)
ACTION_QA_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\action_choreography_qa\keiko_garments"
)

ARM_BONES = {
    "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
    "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
} | {
    f"{f}_{seg}_{s}"
    for f in ("thumb", "index", "middle", "ring", "pinky")
    for seg in ("01", "02", "03")
    for s in ("l", "r")
}
TORSO_LEG_BONES = {"pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"}

TARGET_HEIGHT = 1.620
BARE_FOOT_Y = 0.0020  # Bare feet sit at +2 mm (flush in shower, zero poke-through under 0.000m shoe soles!)
X, Y, Z = np.eye(3)
TAU = math.tau

# 4K Cycles Hair Atlas UV Columns (exact layout of game/assets/npc/textures/harlan_v2/)
COL_UV = {
    "core": (0.004, 0.216),
    "crown": (0.224, 0.436),
    "temple": (0.444, 0.636),
    "wispy": (0.644, 0.776),
    "vellus": (0.784, 0.896),
    "brow": (0.903, 0.997),
    "lash_u": (0.904, 0.953),
    "lash_l": (0.958, 0.996),
}

KEIKO_MACRO = {
    "gender": 0.0,
    "age": 0.56,
    "muscle": 0.48,
    "weight": 0.40,
    "proportions": 0.52,
    "height": 0.36,
    "cupsize": 0.42,
    "firmness": 0.56,
    "race": {"asian": 0.95, "caucasian": 0.05, "african": 0.0},
}

KEIKO_DETAILS = {
    "head/head-oval": 0.26,
    "head/head-age-incr": 0.06,
    "chin/chin-width-decr": 0.18,
    "chin/chin-height-decr": 0.10,
    "nose/nose-point-width-decr": 0.12,
    "mouth/mouth-angles-up": 0.16,
    "mouth/mouth-laugh-lines-in": 0.12,
    "eyebrows/eyebrows-trans-up": 0.06,
}
for _s in "lr":
    KEIKO_DETAILS.update({
        f"cheek/{_s}-cheek-bones-incr": 0.26,
        f"eyes/{_s}-eye-epicanthus-in": 0.28,
        f"eyes/{_s}-eye-eyefold-down": 0.10,
        f"eyes/{_s}-eye-corner2-up": 0.14,
        f"eyes/{_s}-eye-scale-decr": 0.03,
        f"eyes/{_s}-eye-bag-incr": 0.04,
    })


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-10 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


def smoothstep(e0, e1, x):
    d = np.asarray(e1, dtype=np.float32) - np.asarray(e0, dtype=np.float32)
    sd = np.where(np.abs(d) < 1e-8, 1e-8, d)
    t = np.clip((x - e0) / sd, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smoothstep_f(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def rgb(hex_code):
    return np.array(list(bytes.fromhex(hex_code)), dtype=np.float32) / 255.0


def save_png_td(path: Path, arr: np.ndarray, is_data: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    h, w = arr.shape[:2]
    has_alpha = arr.ndim == 3 and arr.shape[2] == 4
    if arr.ndim == 2:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = np.clip(arr, 0.0, 1.0)
    elif has_alpha:
        rgba = np.clip(arr, 0.0, 1.0).astype(np.float32)
    else:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr, 0.0, 1.0)
    im = bpy.data.images.new(f"tmp_save_{path.stem}", width=w, height=h, alpha=has_alpha)
    im.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    im.pixels.foreach_set(rgba[::-1].ravel())
    scene = bpy.context.scene
    old_fmt = scene.render.image_settings.file_format
    old_mode = scene.render.image_settings.color_mode
    try:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA" if has_alpha else "RGB"
        im.filepath_raw = str(path)
        im.file_format = "PNG"
        im.save()
    finally:
        scene.render.image_settings.file_format = old_fmt
        scene.render.image_settings.color_mode = old_mode
        bpy.data.images.remove(im)


def fbm_2d(rng, size, octaves=(16, 48, 128), weights=(0.5, 0.3, 0.2)):
    acc = np.zeros((size, size), dtype=np.float32)
    ws = 0.0
    for g, w in zip(octaves, weights):
        acc += w * P.smooth_noise_2d(rng, size, g)
        ws += w
    return acc / max(ws, 1e-6)


# ---------------------------------------------------------------------------
# 1. Anatomy & 53-Bone rig.game_engine Fit (Dr. Keiko Takahashi, 1.620 m)
# ---------------------------------------------------------------------------
def cached_keiko_dm(base):
    config = json.loads((DATA / "targets/macrodetails/macro.json").read_text())["macrotargets"]

    def components(key):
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
    for name, w in KEIKO_DETAILS.items():
        tpath = DATA / "targets" / (name + ".target.gz")
        if tpath.exists():
            P.apply_target(out, P.load_target_gz(name + ".target.gz"), w)
    return out


def extract_keiko_dm(base):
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
        for name, w in KEIKO_DETAILS.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            if not path.exists():
                continue
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError):
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="KeikoMix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        print("[MPFB2] Baked native Japanese female anatomy for Dr. Keiko Takahashi")
        return dm
    except Exception as exc:
        print(f"[MPFB2] Native fallback ({exc!r}), rebuilding from cached targets")
        return cached_keiko_dm(base)
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


def seal_lips_keiko(fit):
    """Seal upper & lower vermilion borders cleanly in Basis and warm smile."""
    upper = [474, 473, 472, 471, 470, 5362, 469, 419, 416, 430, 3733]
    inner = [520, 521, 522, 514, 515, 5360, 516, 421, 418, 433, 3732]
    lower = [523, 517, 518, 475, 438, 443, 3706]
    knots = [0, 2, 4, 6, 8, 9, 10]
    ids = np.array(sorted(fit.body))

    def mirror(i):
        d = fit.skin[ids] - fit.skin[i] * [-1.0, 1.0, 1.0]
        return ids[int(np.argmin(np.sum(d * d, axis=1)))]

    loops = [(upper, lower, inner), tuple(list(map(mirror, row)) for row in (upper, lower, inner))]
    happy = fit.skin + fit.metres(fit.smile, delta=True)
    for pose in (fit.skin, happy):
        for top, bottom, inside in loops:
            contact = 0.48 * pose[np.array(top)[knots]] + 0.52 * pose[bottom]
            line = np.column_stack([np.interp(np.arange(len(top)), knots, q) for q in contact.T])
            pose[inside] += 0.78 * (line - pose[top])
            pose[bottom] = contact
            pose[top] = line
    fit.smile[:] = (happy - fit.skin) / np.array([-fit.scale, fit.scale, -fit.scale])


def refine_keiko_face(fit):
    """Subtle, authentic 43yo Japanese female portrait sculpt (graceful cheekbones, serene jaw, refined lids)."""
    ids = np.array(sorted(fit.body))
    p = fit.skin[ids].copy()
    x, y, z = p.T
    ax = np.abs(x)
    ey = fit.eye_y
    h = y - ey
    front = np.clip((-z - (fit.front - 0.056)) / 0.048, 0.0, 1.0)

    def spot(cx, cy, w, r):
        return np.exp(-(((ax - cx) / w) ** 2) - (((h - cy) / r) ** 2))

    # Graceful slightly high East Asian zygomatic (cheekbone) definition
    z -= front * (0.0014 * spot(0.036, -0.020, 0.017, 0.013))
    x += np.sign(x) * front * (0.0011 * spot(0.046, -0.020, 0.016, 0.016))
    # Soft tapered oval jawline & delicate chin
    x -= np.sign(x) * np.clip(ax / 0.022, 0.0, 1.0) * (0.0016 * spot(0.044, -0.078, 0.020, 0.024))
    # Subtle warm resting mouth corners (calm approachable scholar)
    mouth = front * np.clip((0.042 - ax) / 0.016, 0.0, 1.0) * np.clip((0.020 - np.abs(h + 0.062)) / 0.010, 0.0, 1.0)
    y += 0.0008 * mouth * spot(0.022, -0.061, 0.009, 0.008)
    # Soft epicanthic upper-inner eyelid fold smoothness
    z -= front * 0.00055 * spot(0.019, 0.0045, 0.008, 0.0045)

    fit.skin[ids] = p
    seal_lips_keiko(fit)
    fit.dm[ids] = (fit.skin[ids] - np.array([0.0, BARE_FOOT_Y, 0.0])) / np.array([-fit.scale, fit.scale, -fit.scale]) + np.array([0.0, fit.floor, 0.0])


class KeikoFit:
    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = extract_keiko_dm(base)

        body_list = sorted(self.body)
        self.floor = float(self.dm[body_list, 1].min())
        skull_top = float(self.dm[body_list, 1].max())
        # Bare cranium reaches 1.605m -> with ~15mm sleek Japanese bob crown loft, total height = 1.620m!
        self.scale = (TARGET_HEIGHT - 0.015 - BARE_FOOT_Y) / (skull_top - self.floor)
        self.skin = self.metres(self.dm)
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

        refine_keiko_face(self)

        # Smooth elbow bend gradient on skin & garments
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.22) & (span > -0.12) & (span < 0.095)):
                t = float((span[i] + 0.12) / 0.215)
                self.weights[i] = [(f"upperarm_{side}", 1.0 - t), (f"lowerarm_{side}", t)]

        # Build full anatomical body BVH (Godot space) for garment & hair clearance
        b_faces = [[vi for vi, _ in poly] for poly in self.faces if all(vi in self.body for vi, _ in poly)]
        self.body_bvh_g = BVHTree.FromPolygons([tuple(v) for v in self.skin], b_faces)

        # Keep an un-recessed reference copy for garments/hair, and create recessed skin for Body mesh!
        self.skin_ref = self.skin.copy()
        self.skin_body = self._build_recessed_body_skin()
        self.body_recessed_bvh_g = BVHTree.FromPolygons([tuple(v) for v in self.skin_body], b_faces)

        # Strictly arm-free torso/pelvis/thigh BVH & non-arm body vertex cache (for underwear & arm-weight stripping!)
        torso_primary = {"pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r"}
        torso_vset = {vi for vi in self.body if self.weights[vi] and self.weights[vi][0][0] in torso_primary}
        t_faces = [[vi for vi, _ in poly] for poly in self.faces if all(vi in torso_vset for vi, _ in poly)]
        self.torso_recessed_bvh_g = BVHTree.FromPolygons([tuple(v) for v in self.skin_body], t_faces)

        self.non_arm_vids = np.array(
            [vi for vi in sorted(self.body) if self.weights[vi] and self.weights[vi][0][0] in TORSO_LEG_BONES],
            dtype=np.int32,
        )
        self.non_arm_pts = self.skin_ref[self.non_arm_vids]
        print(
            f"[KeikoFit] bare_y=[{self.skin_ref[body_list,1].min():.4f}, {self.skin_ref[body_list,1].max():.4f}], "
            f"eye_y={self.eye_y:.4f}, front={self.front:.4f}"
        )

    def indices(self, group):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe):
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            p_asian = DATA / f"targets/expression/units/asian/{name}.target.gz"
            rel = f"expression/units/asian/{name}.target.gz" if p_asian.exists() else f"expression/units/caucasian/{name}.target.gz"
            P.apply_target(delta, P.load_target_gz(rel), weight)
        return delta

    def metres(self, dm, delta=False):
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] += BARE_FOOT_Y - self.floor * self.scale
        return out

    def proxy(self, path, blink=False):
        raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves

    def _build_recessed_body_skin(self):
        """
        Keep 100% FULL anatomical Body (head, neck, shoulders, collarbones, arms, hands, lower thighs,
        knees, calves, feet — ZERO limb gaps!), while gently recessing ONLY the always-covered inner
        mid-torso/pelvis/upper-thigh core (covered in ALL 5 outfits including Outfit_Shower!) by 4 mm
        so ZERO skin ever pokes through any garment during animation!
        """
        out = self.skin_ref.copy()
        # Compute smooth vertex normals on body
        v_nrm = np.zeros_like(out)
        for poly in self.faces:
            vs = [vi for vi, _ in poly]
            if not all(v in self.body for v in vs):
                continue
            p0, p1, p2 = out[vs[0]], out[vs[1]], out[vs[2]]
            fn = np.cross(p1 - p0, p2 - p0)
            for v in vs:
                v_nrm[v] += fn
        lens = np.linalg.norm(v_nrm, axis=1, keepdims=True)
        v_nrm = v_nrm / np.maximum(lens, 1e-8)

        # Bath towel covers y in [0.640 .. 1.225] on torso/hips (|x| < 0.165 near chest, < 0.21 at hips).
        # Recess strictly inside [0.680 .. 1.185] (smooth 3.5 cm fade margins -> invisible from EVERY angle!)
        for vi in self.body:
            px, py, pz = out[vi]
            if py < 0.655 or py > 1.210:
                continue
            # Strictly exclude arms/hands/forearms!
            if py > 0.85 and abs(px) > 0.165:
                continue
            wy = smoothstep_f(0.655, 0.705, py) * (1.0 - smoothstep_f(1.155, 1.205, py))
            wx = 1.0 - smoothstep_f(0.145, 0.185, abs(px)) if py > 0.86 else 1.0
            recess = 0.0042 * wy * wx
            if recess > 1e-5:
                out[vi] -= v_nrm[vi] * recess
        return out


# ---------------------------------------------------------------------------
# 2. Scan Loader & Material Packing Helpers
# ---------------------------------------------------------------------------
SCAN_REPEATS = {
    "Fabric020": 6,
    "Fabric022": 6,
    "Fabric030": 6,
    "Fabric036": 6,
    "Fabric061": 5,
    "Fabric066": 6,
    "Leather026": 2,
}


def load_pbr_scan(name):
    def read(channel):
        filename = PBR / name / f"{name}_1K-JPG_{channel}.jpg"
        image = bpy.data.images.load(str(filename), check_existing=False)
        try:
            image.colorspace_settings.name = "Non-Color"
            return P.read_blender_image_top_down(image)[:, :, :3].copy()
        finally:
            bpy.data.images.remove(image)

    lum = read("Color").mean(2)
    rough = read("Roughness")[:, :, 0]
    normal = read("NormalGL")
    ao_path = PBR / name / f"{name}_1K-JPG_AmbientOcclusion.jpg"
    if ao_path.exists():
        ao = read("AmbientOcclusion")[:, :, 0]
    else:
        height = read("Displacement")[:, :, 0]
        normal = P.blend_normals_udn_01(normal, P.height_to_normal_01(height, 1.8), 0.22)
        ao = np.clip(1.0 + 0.22 * (height - height.mean()), 0.76, 1.0)
    return np.clip(lum / max(float(lum.mean()), 0.01), 0.56, 1.52), normal, rough - rough.mean(), ao


def tile_scan(arr, resolution, tiles):
    step, rem = divmod(1024 * tiles, resolution)
    if rem or arr.shape[:2] != (1024, 1024):
        cell = max(16, int(math.ceil(resolution / float(tiles))))
        resized = P.resize_bilinear(arr, cell, cell)
        tiled = np.tile(resized, (tiles + 1, tiles + 1) + (1,) * (arr.ndim - 2))
        return tiled[:resolution, :resolution]
    if 1024 % step:
        indices = np.arange(resolution * step).reshape(resolution, step) % 1024
        rows = np.take(arr, indices, axis=0).mean(axis=1)
        return np.take(rows, indices, axis=1).mean(axis=2)
    edge = 1024 // step
    reduced = arr.reshape(edge, step, edge, step, *arr.shape[2:]).mean((1, 3))
    return np.tile(reduced, (tiles, tiles) + (1,) * (arr.ndim - 2))


def apply_pbr_maps(obj, albedo, normal=None, orm=None, rough=0.80, metallic=0.0,
                   normal_strength=0.82, double_sided=True, jpeg_quality=90):
    name = obj.name
    img_alb = P.create_packed_blender_image(f"kt_{name}_albedo", albedo, is_data=False, jpeg_quality=jpeg_quality)
    img_nrm = P.create_packed_blender_image(f"kt_{name}_normal", normal, is_data=True) if normal is not None else None
    img_orm = P.create_packed_blender_image(f"kt_{name}_orm", orm, is_data=True) if orm is not None else None
    mat = P.make_pbr_material(
        "Mat_" + ("Skin" if name == "Body" else name),
        albedo_img=img_alb,
        normal_img=img_nrm,
        orm_img=img_orm,
        roughness=rough,
        metallic=metallic,
        normal_strength=normal_strength,
        double_sided=double_sided,
    )
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


# ---------------------------------------------------------------------------
# 3. Photorealistic 43yo East Asian Skin + Dark-Brown Eyes + EyeWetness
# ---------------------------------------------------------------------------
def build_keiko_eyes(fit):
    ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
    # Strip outer sclera moisture sphere UV patch (standard MPFB2 high-poly eye cleanup)
    efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
    eyes_obj, _ = P.create_blender_mesh_obj("Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), fit.arm)
    S3.triangulate(eyes_obj)

    sz = 1024
    rng = np.random.default_rng(4309)
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    centers = ((723.3, 302.8), (300.3, 718.3))
    iris_r = 124.0

    sclera_noise = fbm_2d(rng, sz, octaves=(16, 42, 96), weights=(0.5, 0.3, 0.2))
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    alb[:] = rgb("F5F0EB") * (0.98 + 0.02 * sclera_noise)[:, :, None]
    sclera_h = 0.20 * sclera_noise
    eye_rough = np.full((sz, sz), 0.22, dtype=np.float32)

    for idx_e, (cx, cy) in enumerate(centers):
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)

        outer_s = smoothstep(iris_r * 1.15, iris_r * 2.25, r) * (1.0 - smoothstep(iris_r * 2.5, iris_r * 3.4, r))
        v1 = np.abs(np.sin(13.0 * th + 2.1 * np.sin(0.025 * r + idx_e * 1.6) + 3.8 * sclera_noise))
        veins = (np.clip((0.065 - v1) / 0.065, 0.0, 1.0) ** 2) * outer_s * (0.50 + 0.32 * np.abs(np.cos(th)))
        pink = outer_s * (0.09 + 0.11 * np.abs(np.cos(th)))
        alb += pink[:, :, None] * (rgb("E2B8B0") - alb)
        alb += np.clip(veins * 0.26, 0.0, 0.36)[:, :, None] * (rgb("BA5C55") - alb)
        sclera_h += veins * 0.16

        # Authentic rich dark espresso-brown Japanese iris with crisp dark limbal ring & subtle warm collarette!
        rn = r / iris_r
        ang_w = th + 0.05 * np.sin(7.0 * th + 0.03 * r) + 0.10 * sclera_noise
        fib_c = 0.5 + 0.5 * np.sin(56.0 * ang_w + 0.02 * r + idx_e)
        fib_m = 0.5 + 0.5 * np.cos(124.0 * ang_w - 0.03 * r)
        stroma = 0.55 * fib_c + 0.45 * fib_m

        outer_col = rgb("130A07") * (0.82 + 0.36 * stroma)[:, :, None]
        mid_col = rgb("2B170D") * (0.84 + 0.38 * stroma)[:, :, None]
        warm_inner = rgb("4A2916") * (0.86 + 0.34 * fib_m)[:, :, None]

        collarette = np.exp(-(((rn - 0.44) / 0.15) ** 2))
        iris_col = outer_col + (mid_col - outer_col) * smoothstep(0.90, 0.36, rn)[:, :, None]
        iris_col += (warm_inner - iris_col) * np.clip(collarette * 0.58 + smoothstep(0.62, 0.28, rn) * 0.26, 0.0, 0.72)[:, :, None]

        limbus = np.exp(-(((rn - 0.94) / 0.085) ** 2))
        iris_col += (limbus * 0.94)[:, :, None] * (rgb("090605") - iris_col)

        pupil_r = 0.30 + 0.008 * np.sin(11.0 * th)
        pupil_mask = 1.0 - smoothstep(pupil_r - 0.035, pupil_r + 0.018, rn)
        iris_col += pupil_mask[:, :, None] * (rgb("030202") - iris_col)

        iris_blend = 1.0 - smoothstep(0.96, 1.035, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]
        # Crisp glossy cornea over iris (rough=0.025) vs clean luminous white sclera (rough=0.22 -> zero 3/4 grey glare!)
        cornea_m = 1.0 - smoothstep(0.98, 1.08, rn)
        eye_rough = np.minimum(eye_rough, 0.22 * (1.0 - cornea_m) + 0.025 * cornea_m)

        upper_ao = np.clip((cy - dy - 26.0 + 0.00055 * dx * dx) / 76.0, 0.0, 1.0) * np.clip((290.0 - r) / 60.0, 0.0, 1.0)
        lower_ao = np.clip((dy - 74.0) / 84.0, 0.0, 1.0) * np.clip((290.0 - r) / 60.0, 0.0, 1.0)
        alb *= (1.0 - 0.18 * (upper_ao ** 1.30) - 0.05 * lower_ao)[:, :, None]

    eye_orm = np.stack([
        np.ones((512, 512), dtype=np.float32),
        P.resize_bilinear(eye_rough, 512, 512),
        np.zeros((512, 512), dtype=np.float32),
    ], axis=-1)
    bsdf = apply_pbr_maps(eyes_obj, np.clip(alb, 0.0, 1.0), orm=eye_orm, rough=0.16, double_sided=True, jpeg_quality=92)
    bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    save_png_td(KEIKO_TEX_DIR / "sclera_normal.png", P.height_to_normal_01(P.resize_bilinear(sclera_h, 512, 512), strength=1.6), is_data=True)
    return eyes_obj


def build_keiko_eye_wetness(fit):
    verts, uvs, faces, blink_deltas = [], [], [], []
    eye_r = 0.0118
    for sign in (-1.0, 1.0):
        ec = fit.eyes[0] if sign < 0 else fit.eyes[1]
        n_u = 14
        az_vals = np.linspace(-0.44, 0.50, n_u) * sign
        el_bot, el_top = -0.35, -0.23
        v_start = len(verts)
        for j, el in enumerate((el_bot, 0.5 * (el_bot + el_top), el_top)):
            for i, az in enumerate(az_vals):
                t_u = i / float(n_u - 1)
                e_cur = el - 0.05 * math.sin(math.pi * t_u)
                r_cur = eye_r + (0.00038 if j == 1 else 0.00010)
                p = ec + np.array([
                    r_cur * math.cos(e_cur) * math.sin(az),
                    r_cur * math.sin(e_cur),
                    -r_cur * math.cos(e_cur) * math.cos(az),
                ])
                verts.append(p)
                uvs.append((0.05 + 0.38 * t_u, j / 2.0))
                blink_deltas.append(np.array([0.0, 0.0, 0.0016]))
        for j in range(2):
            for i in range(n_u - 1):
                a = v_start + j * n_u + i
                poly = [(a, a), (a + 1, a + 1), (a + n_u + 1, a + n_u + 1), (a + n_u, a + n_u)]
                faces.append(poly if sign > 0 else poly[::-1])

        car_c = ec + np.array([-sign * 0.0102, -0.0016, -0.0090])
        n_ring, n_lat = 8, 4
        c_start = len(verts)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.85
            for i in range(n_ring):
                th = i * TAU / n_ring
                p = car_c + np.array([
                    0.0018 * math.cos(phi) * math.cos(th),
                    0.0014 * math.sin(phi),
                    0.0013 * math.cos(phi) * math.sin(th),
                ])
                verts.append(p)
                uvs.append((0.60 + 0.32 * (i / float(n_ring)), j / float(n_lat - 1)))
                blink_deltas.append(np.array([0.0, 0.0, 0.0012]))
        for j in range(n_lat - 1):
            for i in range(n_ring):
                ni = (i + 1) % n_ring
                a = c_start + j * n_ring + i
                b = c_start + j * n_ring + ni
                c = c_start + (j + 1) * n_ring + ni
                d = c_start + (j + 1) * n_ring + i
                faces.append([(a, a), (b, b), (c, c), (d, d)])

    v_arr = np.array(verts, dtype=np.float64)
    uv_arr = np.array(uvs, dtype=np.float64)
    bd_arr = np.array(blink_deltas, dtype=np.float64)
    obj, _ = P.create_blender_mesh_obj(
        "EyeWetness", v_arr, uv_arr, faces, [[("head", 1.0)]] * len(v_arr), fit.arm, [bd_arr], ["eyes_closed"]
    )
    obj.active_shape_key_index = 0
    if obj.data.shape_keys:
        for kb in obj.data.shape_keys.key_blocks:
            kb.value = 0.0
    mat = P.make_pbr_material("Mat_EyeWetness", base_color=(0.82, 0.56, 0.54, 1.0), roughness=0.05, metallic=0.0, double_sided=True)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Alpha"].default_value = 0.08
    mat.surface_render_method = "BLENDED"
    obj.data.materials.append(mat)
    return obj


def keiko_face_relief(x, h, front):
    """Subtle, serene 43yo female facial micro-relief (soft smile lines, gentle eyelid fold — zero deep furrows!)."""
    ax = np.abs(x)
    d = np.zeros_like(x)
    # Soft upper-eyelid crease
    lid = np.exp(-(((ax - 0.027) / 0.014) ** 4))
    d -= 0.00032 * lid * np.exp(-(((h - 0.0068) / 0.0018) ** 2))
    # Subtle warm laugh-line corner crinkles
    dx = ax - 0.041
    fan = np.clip(dx / 0.005, 0.0, 1.0) * np.exp(-((dx / 0.013) ** 2))
    for slope in (-0.30, 0.18):
        q = (h + 0.001 - slope * dx) / 0.0013
        d -= 0.00018 * fan * np.exp(-q * q)
    # Delicate nasolabial contour
    u = np.clip((-h - 0.028) / 0.046, 0.0, 1.0)
    arc = 0.013 + 0.022 * u - 0.007 * u * u
    q_nl = (ax - arc) / 0.0028
    d -= 0.00036 * (np.maximum(0.0, np.sin(math.pi * u)) ** 0.85) * np.exp(-q_nl * q_nl)
    return d * front


def sculpt_keiko_body_fn(fit):
    ey = fit.eye_y
    efwd = fit.front

    def apply(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrm = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrm.ravel())
        x, y_fwd, z_up = co.T
        front = np.clip((y_fwd - (efwd - 0.040)) / 0.028, 0.0, 1.0)
        delta = np.random.default_rng(4311).normal(0.0, 0.000020, n).astype(np.float32)
        delta += keiko_face_relief(x, z_up - ey, front)
        co += nrm * delta[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return apply


def bake_keiko_skin_maps(fit, body_obj, ao_2k, normal_2k):
    """
    2048x2048 Warm Light-Medium East Asian Skin Albedo + Cycles High-to-Low Sculpted Normal +
    Biological Pores + 1024 ORM + 2K Keiko-specific `skin_mask.png` (Curvature/Pore/Sebum/Cavity).
    """
    size = 2048
    ey = fit.eye_y
    efwd = fit.front

    s_young = P.load_zip_image_rgba(
        fit.assets, "skins/young_asian_female/young_lightskinned_female_diffuse3.png", (size, size)
    )[:, :, :3]
    s_mid = P.load_zip_image_rgba(
        fit.assets, "skins/middleage_asian_female/middleage_lightskinned_female_diffuse2.png", (size, size)
    )[:, :, :3]
    src = 0.66 * s_young + 0.34 * s_mid

    # 32-bit float world position in UV space
    pos_2k = S3.positions(body_obj, size)
    x, y_fwd, z_up = np.moveaxis(pos_2k, 2, 0)

    # Calibrate warm light-medium Japanese complexion (luminous golden-peach undertone under AgX + ACES!)
    fh_mask = (np.abs(x) < 0.028) & (np.abs(z_up - ey - 0.032) < 0.013) & (y_fwd > efwd - 0.010)
    mid_src = np.maximum(0.05, np.median(src[fh_mask], axis=0))
    base_tone = rgb("C09272")  # Warm light-medium East Asian sRGB skin calibrated for AgX & Godot ACES + SSS
    alb = base_tone * (1.0 + (np.clip(src / mid_src, 0.72, 1.24) - 1.0) * 0.56)

    # Scrub any baked-in MakeHuman eyebrow pigment on forehead skin (real 3D eyebrows sit above!)
    face = (z_up > ey - 0.135) & (np.abs(x) < 0.098) & (y_fwd > -0.025)
    sx = x[face]
    ax = np.abs(sx)
    h = z_up[face] - ey
    f = y_fwd[face] - efwd
    front = np.clip((f + 0.042) / 0.030, 0.0, 1.0)

    def zone(cx, cy, wx, wy):
        return np.exp(-(((ax - cx) / wx) ** 2) - (((h - cy) / wy) ** 2))

    # Suppress dark baked source eyebrows so 3D eyebrows never double-shadow
    brow_clean = zone(0.027, 0.0135, 0.022, 0.0058) * front
    fh_ref = base_tone * np.array([1.01, 1.00, 0.98], dtype=np.float32)
    col = alb[face].copy()
    col = col * (1.0 - 0.85 * brow_clean[:, None]) + fh_ref[None, :] * (0.85 * brow_clean[:, None])

    # Subtle 3-zone facial color theory for East Asian complexion
    nose_z = zone(0.0, -0.026, 0.014, 0.024) * front
    cheek_z = zone(0.038, -0.022, 0.024, 0.020) * front
    ear_z = zone(0.073, -0.013, 0.015, 0.028) * np.exp(-(((f + 0.074) / 0.028) ** 2))
    fh_z = zone(0.0, 0.038, 0.052, 0.022) * front
    chin_z = zone(0.0, -0.090, 0.022, 0.016) * front
    orbit_z = zone(0.027, 0.000, 0.016, 0.011) * front
    lid_z = zone(0.027, 0.006, 0.014, 0.0055) * front

    blush = np.clip(0.92 * cheek_z + 0.58 * nose_z + 0.72 * ear_z + 0.38 * chin_z, 0.0, 1.0)
    col += blush[:, None] * (rgb("CA856E") - base_tone)
    col += (0.35 * fh_z)[:, None] * (rgb("C49E7C") - base_tone)

    # Natural serene healthy rose-terracotta lips locked to actual 3D lip seam!
    lip_3d_h = float(fit.skin_ref[474, 1] - ey)
    seam = lip_3d_h + 0.0028 * (np.clip(ax / 0.022, 0.0, 1.0) ** 1.7)
    lip_w = 0.0060 * np.clip(1.0 - (ax / 0.0250) ** 2, 0.08, 1.0)
    lip_z = np.clip((lip_w + 0.0014 - np.abs(h - seam)) / 0.0028, 0.0, 1.0) * np.clip((0.0250 - ax) / 0.004, 0.0, 1.0) * np.clip((f - 0.004) / 0.010, 0.0, 1.0)
    col += lip_z[:, None] * (rgb("A85E57") - col)

    # Subtle contact darkening inside closed lip seam, nostrils & upper lash line
    lip_seam_ao = np.exp(-(((h - seam) / 0.0010) ** 2)) * np.clip((0.024 - ax) / 0.004, 0.0, 1.0) * front
    nostril_ao = np.exp(-(((ax - 0.0078) / 0.0036) ** 2 + ((h - (lip_3d_h + 0.020)) / 0.0028) ** 2)) * front
    lash_ao = np.exp(-(((h - 0.0012 + 0.0018 * ((ax - 0.027) / 0.012) ** 2) / 0.0015) ** 2)) * np.exp(-(((ax - 0.027) / 0.013) ** 4)) * front

    relief = keiko_face_relief(sx, h, front)
    cav = np.clip(-relief * 900.0, 0.0, 1.0)
    ridges = np.sin(3400.0 * sx + 0.6 * np.sin(450.0 * h)) * lip_z
    col *= (1.0 - 0.09 * cav - 0.18 * lip_seam_ao - 0.36 * nostril_ao - 0.24 * lash_ao + 0.015 * ridges)[:, None]
    alb[face] = np.clip(col, 0.0, 1.0)

    # Fine biological pores & gentle Cycles AO tint
    rng = np.random.default_rng(4321)
    pores = rng.normal(0.0, 0.048, (size, size)).astype(np.float32)
    pores[face] *= 1.0 + 0.32 * (cheek_z + nose_z) + 0.16 * fh_z - 0.65 * lip_z - 0.50 * orbit_z
    pores[face] += 220.0 * relief + 0.028 * ridges

    ao_clean = np.clip(ao_2k, 0.22, 1.0)
    # Warm hemoglobin AO shadow so skin shadows stay alive & peachy, never muddy grey!
    alb[:, :, 0] *= np.clip(0.92 + 0.08 * ao_clean, 0.88, 1.0)
    alb[:, :, 1] *= np.clip(0.89 + 0.11 * ao_clean, 0.84, 1.0)
    alb[:, :, 2] *= np.clip(0.86 + 0.14 * ao_clean, 0.80, 1.0)
    alb *= (1.0 + 0.018 * np.clip(pores, -0.22, 0.18))[:, :, None]

    # Regional physical roughness & 2K Keiko skin_mask.png for skin_face.gdshader
    rough = np.full((size, size), 0.56, dtype=np.float32)
    curv_m = np.full((size, size), 0.36, dtype=np.float32)
    pore_m = np.full((size, size), 0.34, dtype=np.float32)
    sebum_m = np.full((size, size), 0.22, dtype=np.float32)
    cav_m = np.ones((size, size), dtype=np.float32)

    t_zone = np.clip(nose_z * 1.1 + fh_z * 0.78 + chin_z * 0.45 + cheek_z * 0.35, 0.0, 1.0)
    r_head = 0.52 - 0.16 * t_zone
    r_head += lip_z * (0.30 - r_head)
    rough[face] = np.clip(r_head, 0.28, 0.60)
    curv_m[face] = np.clip(0.38 + 0.50 * ear_z + 0.42 * nose_z + 0.44 * lip_z + 0.30 * lid_z + 0.18 * cheek_z, 0.26, 0.96)
    pore_m[face] = np.clip((0.46 + 0.34 * nose_z + 0.28 * cheek_z + 0.18 * fh_z) * (1.0 - 0.88 * lip_z) * (1.0 - 0.72 * orbit_z), 0.06, 0.92)
    sebum_m[face] = np.clip(0.24 + 0.56 * nose_z + 0.42 * fh_z + 0.38 * cheek_z + 0.60 * lip_z, 0.16, 0.92)
    cav_m[face] = np.clip(1.0 - 0.34 * lip_seam_ao - 0.42 * nostril_ao, 0.40, 1.0)

    skin_mask_2k = np.stack([curv_m, pore_m, sebum_m, cav_m], axis=-1)
    save_png_td(KEIKO_TEX_DIR / "skin_mask.png", skin_mask_2k, is_data=True)

    # Keep smooth, clean 1024x1024 sculpted normal (Godot's skin_face.gdshader supplies 2K Voronoi micro-pores!)
    # Eliminates incompressible white noise from PNG -> drops Body_normal from 6.7 MB to ~0.75 MB!
    lip_h = np.zeros((size, size), dtype=np.float32)
    lip_h[face] = 0.032 * ridges + 180.0 * relief
    lip_h_1k = P.box_blur_2d(P.resize_bilinear(lip_h, 1024, 1024), radius=1, passes=1)
    normal_1k = P.resize_bilinear(normal_2k, 1024, 1024)
    normal_1k[normal_1k[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    nrm_final = P.blend_normals_udn_01(normal_1k, P.height_to_normal_01(lip_h_1k, 1.15), 0.55)

    orm_1k = np.stack([
        P.resize_bilinear(ao_clean, 1024, 1024),
        P.resize_bilinear(rough, 1024, 1024),
        np.zeros((1024, 1024), dtype=np.float32),
    ], axis=-1)
    bsdf_skin = apply_pbr_maps(body_obj, np.clip(alb, 0.0, 1.0), nrm_final, orm_1k, rough=0.56, normal_strength=0.80, double_sided=False, jpeg_quality=90)
    if "Subsurface Weight" in bsdf_skin.inputs:
        bsdf_skin.inputs["Subsurface Weight"].default_value = 0.16
        bsdf_skin.inputs["Subsurface Scale"].default_value = 0.007


# ---------------------------------------------------------------------------
# 4. BVH-Conformed Sleek Japanese Bob Hair Groom (5 Meshes, 4K Atlas UV Layout)
# ---------------------------------------------------------------------------
def _prepare_1k_hair_atlas_images():
    """
    Create compact 512x512 packed fallback hair atlas images (identical COL_UV layout to the
    4K Cycles atlas in `game/assets/npc/textures/harlan_v2/`) so GLB stays compact (<= 14 MB)
    while Wave 2 `NpcUltraMaterials` seamlessly binds the full 4K Cycles atlas at runtime!
    """
    cache_key_a = "kt_hair_atlas_alpha_512"
    cache_key_n = "kt_hair_atlas_normal_512"
    if cache_key_a in bpy.data.images and cache_key_n in bpy.data.images:
        return bpy.data.images[cache_key_a], bpy.data.images[cache_key_n]

    def downsample_pack(src_name, dst_name):
        src = HARLAN_V2_TEX / src_name
        im = bpy.data.images.load(str(src), check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        im.scale(512, 512)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        return P.create_packed_blender_image(dst_name, arr, is_data=True)

    return downsample_pack("hair_atlas_alpha.png", cache_key_a), downsample_pack("hair_atlas_normal.png", cache_key_n)


def make_keiko_hair_fallback_material(name, blended=False, dark_rgb=(0.014, 0.011, 0.010)):
    """
    Cycles QA preview material for sleek jet-black/deep-espresso Japanese hair (extracts AO from
    vertex Green channel only so hair renders authentic dark espresso without silvery glare!).
    Swapped cleanly to glTF-native direct COLOR_0 material right before GLB export!
    """
    img_a, img_n = _prepare_1k_hair_atlas_images()
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    mat.surface_render_method = "BLENDED" if blended else "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.04
        bsdf.inputs["Coat Roughness"].default_value = 0.34

    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vcol.outputs["Color"], sep.inputs["Color"])

    comb_ao = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(sep.outputs["Green"], comb_ao.inputs["Red"])
    nt.links.new(sep.outputs["Green"], comb_ao.inputs["Green"])
    nt.links.new(sep.outputs["Green"], comb_ao.inputs["Blue"])

    mix_preview = nt.nodes.new("ShaderNodeMix")
    mix_preview.data_type = "RGBA"
    mix_preview.blend_type = "MULTIPLY"
    mix_preview.inputs["Factor"].default_value = 0.50
    mix_preview.inputs["A"].default_value = (dark_rgb[0], dark_rgb[1], dark_rgb[2], 1.0)
    nt.links.new(comb_ao.outputs["Color"], mix_preview.inputs["B"])
    nt.links.new(mix_preview.outputs["Result"], bsdf.inputs["Base Color"])

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = img_a
    math_a = nt.nodes.new("ShaderNodeMath")
    math_a.operation = "MULTIPLY"
    nt.links.new(tex_a.outputs["Color"], math_a.inputs[0])
    nt.links.new(vcol.outputs["Alpha"], math_a.inputs[1])
    nt.links.new(math_a.outputs["Value"], bsdf.inputs["Alpha"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = img_n
    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 0.65
    nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_keiko_scalp_material():
    """Cycles QA preview material for ScalpUnderCap: extracts AO from Green channel ONLY (zero green tint!)."""
    mat = bpy.data.materials.new("Mat_ScalpUnderCap")
    mat.use_nodes = True
    mat.use_backface_culling = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vcol.outputs["Color"], sep.inputs["Color"])
    comb_ao = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(sep.outputs["Green"], comb_ao.inputs["Red"])
    nt.links.new(sep.outputs["Green"], comb_ao.inputs["Green"])
    nt.links.new(sep.outputs["Green"], comb_ao.inputs["Blue"])
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.inputs["Factor"].default_value = 0.60
    mix_c.inputs["A"].default_value = (0.015, 0.012, 0.011, 1.0)
    nt.links.new(comb_ao.outputs["Color"], mix_c.inputs["B"])
    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(vcol.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def swap_hair_materials_for_gltf_export(hair_objs):
    """
    Swap the 5 hair meshes from Cycles preview materials to clean glTF-native materials
    (exact match to harlan_hair_groom_module.py!) RIGHT BEFORE export_scene.gltf so Blender
    emits ONLY ONE exact VEC4 COLOR_0 = (silver, ao, warmth, alpha) with ZERO COLOR_1!
    """
    img_a, img_n = _prepare_1k_hair_atlas_images()
    specs = {
        "ScalpUnderCap": ("Mat_ScalpUnderCap", True, True),
        "HairCore":      ("Mat_HairCore",      False, False),
        "HairFringe":    ("Mat_HairFringe",    True,  False),
        "Eyebrows":      ("Mat_Eyebrows",      True,  False),
        "Eyelashes":     ("Mat_Eyelashes",     True,  False),
    }
    for obj_name, (mat_name, blended, is_scalp) in specs.items():
        obj = hair_objs[obj_name]
        mat = obj.data.materials[0]
        mat.name = mat_name
        mat.use_backface_culling = is_scalp
        mat.surface_render_method = "BLENDED" if blended else "DITHERED"
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.90 if is_scalp else 0.72
        bsdf.inputs["Metallic"].default_value = 0.0
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"
        nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        if is_scalp:
            nt.links.new(vcol.outputs["Alpha"], bsdf.inputs["Alpha"])
        else:
            tex_a = nt.nodes.new("ShaderNodeTexImage")
            tex_a.image = img_a
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = img_n
            nrm_node = nt.nodes.new("ShaderNodeNormalMap")
            nrm_node.inputs["Strength"].default_value = 0.72
            nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Alpha"])
            nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
            nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


class KeikoCranialRig:
    """World-space (Blender Z-up, +Y forward) cranial landmarks & BVH for Keiko's bob groom."""

    def __init__(self, body_obj, eyes_obj, arm_obj):
        self.body_obj = body_obj
        self.arm_obj = arm_obj
        mesh = body_obj.data
        mw = body_obj.matrix_world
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
        self.bvh_full = BVHTree.FromPolygons([tuple(v) for v in self.verts], tris_full)

        self.skull_top_z = float(self.verts[:, 2].max())
        head_v = self.verts[self.verts[:, 2] > self.skull_top_z - 0.25]
        self.nose_y = float(head_v[:, 1].max())
        self.back_y = float(head_v[:, 1].min())

        emw = eyes_obj.matrix_world
        ev = np.array([tuple(emw @ v.co) for v in eyes_obj.data.vertices], dtype=np.float64)
        self.eye_l = ev[ev[:, 0] < 0.0].mean(axis=0)
        self.eye_r = ev[ev[:, 0] > 0.0].mean(axis=0)
        self.eye_z = float(0.5 * (self.eye_l[2] + self.eye_r[2]))
        self.eye_y = float(0.5 * (self.eye_l[1] + self.eye_r[1]))

        fh_mask = (np.abs(head_v[:, 0]) < 0.015) & (head_v[:, 2] > self.eye_z + 0.028) & (head_v[:, 2] < self.eye_z + 0.056)
        self.forehead_y = float(np.percentile(head_v[fh_mask, 1], 92)) if np.any(fh_mask) else (self.eye_y + 0.015)

        ear_mask = (np.abs(head_v[:, 0]) > 0.068) & (head_v[:, 2] > self.eye_z - 0.044) & (head_v[:, 2] < self.eye_z + 0.028)
        ear_pts = head_v[ear_mask]
        self.ear_top_z = float(np.percentile(ear_pts[:, 2], 99)) if len(ear_pts) else self.eye_z + 0.020
        self.ear_bot_z = float(np.percentile(ear_pts[:, 2], 4)) if len(ear_pts) else self.eye_z - 0.036
        self.ear_front_y = float(np.percentile(ear_pts[:, 1], 96)) if len(ear_pts) else 0.050
        self.ear_back_y = float(np.percentile(ear_pts[:, 1], 4)) if len(ear_pts) else 0.024

        self.origin = np.array([0.0, 0.5 * (self.forehead_y + self.back_y) + 0.002, self.eye_z + 0.010], dtype=np.float64)

        temple_v = head_v[(head_v[:, 2] > self.ear_top_z + 0.006) & (head_v[:, 2] < self.eye_z + 0.055)]
        self.skull_half_x = float(np.percentile(np.abs(temple_v[:, 0]), 98)) if len(temple_v) else 0.069

        # Ear-free cranium BVH for smooth dome/crown raycasts
        ear_v_mask = (
            (np.abs(self.verts[:, 0]) > self.skull_half_x - 0.0012)
            & (self.verts[:, 1] > self.ear_back_y - 0.012)
            & (self.verts[:, 1] < self.ear_front_y + 0.006)
            & (self.verts[:, 2] > self.ear_bot_z - 0.012)
            & (self.verts[:, 2] < self.ear_top_z + 0.003)
        )
        tris_cran = [tri for tri in tris_full if not (ear_v_mask[tri[0]] or ear_v_mask[tri[1]] or ear_v_mask[tri[2]])]
        self.bvh_cranium = BVHTree.FromPolygons([tuple(v) for v in self.verts], tris_cran)

        # Chin landmark (bottom of chin in Blender Z-up)
        chin_v = head_v[(np.abs(head_v[:, 0]) < 0.022) & (head_v[:, 1] > self.eye_y - 0.04) & (head_v[:, 2] < self.eye_z - 0.07)]
        self.chin_z = float(np.percentile(chin_v[:, 2], 4)) if len(chin_v) else (self.eye_z - 0.105)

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
            f"[KeikoHairBVH] skull_top={self.skull_top_z:.4f}, eye_z={self.eye_z:.4f}, "
            f"chin_z={self.chin_z:.4f}, skull_hx={self.skull_half_x:.4f}"
        )

    def ray_cranium(self, direction):
        d = unit(direction)
        orig_v = Vector(self.origin)
        dir_v = Vector(d)
        outer = orig_v + dir_v * 0.28
        hit, nrm, _, _ = self.bvh_cranium.ray_cast(outer, -dir_v, 0.28)
        if hit is None:
            hit, nrm, _, _ = self.bvh_full.ray_cast(outer, -dir_v, 0.28)
        if hit is None:
            hit, nrm, _, _ = self.bvh_full.find_nearest(orig_v + dir_v * 0.085)
        p = np.array(hit, dtype=np.float64)
        n = unit(np.array(nrm, dtype=np.float64))
        if np.dot(n, d) < 0.0:
            n = -n
        return p, n

    def clear_body(self, pt, min_clear=0.0038):
        """Ensure any hanging hair point stays strictly outside face/ears/neck/shoulders."""
        hit, nrm, _, _ = self.bvh_full.find_nearest(Vector(pt))
        p_near = np.array(hit, dtype=np.float64)
        n_near = unit(np.array(nrm, dtype=np.float64))
        diff = pt - p_near
        signed = float(np.dot(diff, n_near))
        if signed < min_clear:
            return p_near + n_near * min_clear
        return pt


def keiko_hairline_elev(t):
    """Smooth feminine East Asian hairline (natural oval forehead, clean temples, soft nape)."""
    a = abs(t)
    knots_a = [0.00, 0.28, 0.56, 0.82, 1.08, 1.32, 1.56, 1.84, 2.15, 2.60, math.pi]
    knots_e = [0.405, 0.415, 0.425, 0.365, 0.160, -0.055, -0.020, -0.105, -0.360, -0.620, -0.710]
    return float(np.interp(a, knots_a, knots_e))


class HairCardBuilder:
    def __init__(self):
        self.verts, self.uvs, self.colors, self.faces, self.blink_deltas = [], [], [], [], []
        self.card_count = 0

    def add_card(self, path, origin, width, u_bounds, silver_vals, ao_vals, warm_vals, alpha_vals,
                 cup_depth=0.14, roll=0.0, v_top=0.992, v_bot=0.015, width_profile=None, flip_u=False):
        m = len(path)
        u0, u1 = (u_bounds[1], u_bounds[0]) if flip_u else u_bounds
        u_cols = (u0, 0.5 * (u0 + u1), u1)
        s = np.linspace(0.0, 1.0, m, dtype=np.float64)
        v_base = len(self.verts)
        prev_side = None

        for j in range(m):
            p = path[j]
            tan = unit(path[min(m - 1, j + 1)] - path[max(0, j - 1)])
            rad_out = unit(p - origin)
            side = np.cross(rad_out, tan)
            if np.linalg.norm(side) < 1e-6:
                side = prev_side if prev_side is not None else np.array([1.0, 0.0, 0.0])
            else:
                side = unit(side)
                if prev_side is not None and np.dot(side, prev_side) < 0.0:
                    side = -side
            prev_side = side
            nrm = unit(np.cross(tan, side))
            if np.dot(nrm, rad_out) < 0.0:
                nrm = -nrm

            w_fac = float(width_profile[j]) if width_profile is not None else (0.90 + 0.18 * math.sin(math.pi * s[j]) - 0.18 * (s[j] ** 2.2))
            half_w = 0.5 * width * max(0.32, w_fac)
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

    def build_object(self, name, arm_obj, mat, with_blink=False):
        verts = np.array(self.verts, dtype=np.float64)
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
                col_attr.data[li].color = (float(cols[vi, 0]), float(cols[vi, 1]), float(cols[vi, 2]), float(cols[vi, 3]))

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()

        mesh.update()
        mesh.calc_tangents(uvmap="UVMap")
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

        vg = obj.vertex_groups.new(name="head")
        vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        obj.parent = arm_obj
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj

        mesh.calc_loop_triangles()
        print(f"  [Hair] {name:16s}: {len(mesh.loop_triangles):5d} tris ({self.card_count:3d} cards)")
        return obj


def build_keiko_hair_groom(body_obj, eyes_obj, arm_obj):
    """
    Build all 5 BVH-conformed AAA hair meshes for Dr. Keiko Takahashi's sleek dark espresso/jet-black
    chin-to-collarbone Japanese bob with gentle side-swept bangs & soft wispy nape/temple fringe:
      - ScalpUnderCap, HairCore, HairFringe, Eyebrows, Eyelashes (all skinned to `head`)
    """
    rig = KeikoCranialRig(body_obj, eyes_obj, arm_obj)
    origin = rig.origin
    rng = np.random.default_rng(43043)
    rand = rng.uniform

    # 1. ScalpUnderCap (0.8 mm off cranium, softly feathered to alpha=0 inside hairline)
    acc_sc = HairCardBuilder()
    n_t = 48
    f_levels = np.linspace(0.04, 0.96, 11)
    angles = np.linspace(-math.pi, math.pi, n_t, endpoint=False)
    for f in f_levels:
        for i, t in enumerate(angles):
            low = keiko_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            pos = p_sk + n_sk * (0.0008 + 0.0006 * smoothstep_f(0.08, 0.30, float(f)))
            front_inset = 0.075 * math.exp(-((abs(t) / 1.25) ** 2))
            alpha = smoothstep_f(0.05 + front_inset, 0.19 + front_inset, float(f))
            acc_sc.verts.append(pos)
            acc_sc.uvs.append((i / float(n_t), float(f)))
            acc_sc.colors.append((0.04, 0.78 + 0.16 * float(f), 0.48, alpha))
            acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    p_apex, n_apex = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    apex_idx = len(acc_sc.verts)
    acc_sc.verts.append(p_apex + n_apex * 0.0014)
    acc_sc.uvs.append((0.5, 1.0))
    acc_sc.colors.append((0.04, 0.92, 0.48, 1.0))
    acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    for j in range(len(f_levels) - 1):
        for i in range(n_t):
            ni = (i + 1) % n_t
            v00, v01 = j * n_t + i, j * n_t + ni
            v10, v11 = (j + 1) * n_t + i, (j + 1) * n_t + ni
            acc_sc.faces.append((v00, v10, v11, v01))
    top_r = (len(f_levels) - 1) * n_t
    for i in range(n_t):
        acc_sc.faces.append((top_r + i, apex_idx, top_r + (i + 1) % n_t))
    acc_sc.card_count = 1
    scalp_obj = acc_sc.build_object("ScalpUnderCap", arm_obj, make_keiko_scalp_material())

    # Helper: generate a sleek Japanese bob hanging lock from crown azimuth `t_az` down to chin/neck `z_end`!
    # In Blender Z-up (+Y forward, +X right): t=0 is front (+Y), t=+-pi/2 are right/left sides, t=+-pi is back (-Y).
    def make_bob_curtain_path(t_start, t_end, e_start, z_end, crown_loft, side_flare, c_tuck, n_pts=7, min_clear=0.0042):
        s = np.linspace(0.0, 1.0, n_pts, dtype=np.float64)
        # First sample crown anchor & mid-parietal shoulder of the skull so hair hugs dome cleanly then drapes smoothly!
        dt = ((t_end - t_start + math.pi) % TAU) - math.pi
        path = np.empty((n_pts, 3), dtype=np.float64)

        # Anchor point on skull at (t_start, e_start)
        d0 = np.array([math.sin(t_start) * math.cos(e_start), math.cos(t_start) * math.cos(e_start), math.sin(e_start)])
        p_root, n_root = rig.ray_cranium(d0)
        p_root = p_root + n_root * (crown_loft * 0.55)

        # Equator tangent point strictly at side/back azimuth (never across the face!)
        t_eq = t_end - 0.14 * dt
        e_eq = 0.16
        d_eq = np.array([math.sin(t_eq) * math.cos(e_eq), math.cos(t_eq) * math.cos(e_eq), math.sin(e_eq)])
        p_sk_eq, n_sk_eq = rig.ray_cranium(d_eq)
        ear_cover = 0.0085 * math.exp(-(((abs(t_eq) - 1.56) / 0.52) ** 2))
        p_eq = p_sk_eq + np.array([math.sin(t_eq), math.cos(t_eq), 0.12]) * (crown_loft + side_flare + ear_cover)

        t_bot = t_end
        rad_horiz_eq = math.hypot(p_eq[0] - origin[0], p_eq[1] - origin[1])
        horiz_dir = np.array([math.sin(t_bot), math.cos(t_bot), 0.0])
        rad_bot = max(0.058, rad_horiz_eq + side_flare * 0.30 - c_tuck)
        p_bot = np.array([origin[0] + horiz_dir[0] * rad_bot, origin[1] + horiz_dir[1] * rad_bot, z_end])

        # Arch OVER upper crown parietal (stays high above face when sweeping out from part!) then drapes straight down!
        t_mid_top = t_start + dt * 0.68
        e_mid_top = max(0.68, e_start * 0.65)
        d_mt = np.array([math.sin(t_mid_top) * math.cos(e_mid_top), math.cos(t_mid_top) * math.cos(e_mid_top), math.sin(e_mid_top)])
        p_mt, n_mt = rig.ray_cranium(d_mt)
        c1 = p_mt + n_mt * (crown_loft * 1.15)
        c2 = p_eq + np.array([horiz_dir[0] * (side_flare * 0.65), horiz_dir[1] * (side_flare * 0.65), (z_end - p_eq[2]) * 0.42])

        for k, u in enumerate(s):
            om = 1.0 - u
            pt = (om**3) * p_root + 3 * (om**2) * u * c1 + 3 * om * (u**2) * c2 + (u**3) * p_bot
            pt = rig.clear_body(pt, min_clear=min_clear if k > 0 else 0.0018)
            path[k] = pt
        if n_pts >= 5:
            path[1:-1] = 0.25 * (path[:-2] + 2.0 * path[1:-1] + path[2:])
        return path

    # 2. HairCore (~212 sleek layered cards forming lush chin-to-collarbone Japanese bob + graceful side-swept bangs!)
    acc_core = HairCardBuilder()
    t_part = -0.30  # Natural off-center left hair part
    z_bob_front = rig.chin_z - 0.018
    z_bob_back = rig.chin_z - 0.010

    def bob_z_at(t_az):
        a = abs(t_az)
        w_back = smoothstep_f(1.2, math.pi, a)
        return z_bob_front * (1.0 - w_back) + z_bob_back * w_back

    def emit_core(path, width, col_key, ao_val, cup=0.14, width_profile=None, silver_base=0.04):
        m = len(path)
        s = np.linspace(0.0, 1.0, m)
        silv = np.full(m, np.clip(silver_base + rng.normal(0.0, 0.012), 0.02, 0.09))
        ao = np.clip(ao_val * (0.86 + 0.16 * s), 0.56, 1.0)
        warm = np.full(m, float(np.clip(0.48 + rng.normal(0.0, 0.09), 0.28, 0.72)))
        alpha = np.ones(m, dtype=np.float64)
        acc_core.add_card(
            path, origin, width, COL_UV[col_key], silv, ao, warm, alpha,
            cup_depth=cup, roll=float(rand(-0.07, 0.07)), width_profile=width_profile, flip_u=bool(rng.random() < 0.5),
        )

    bob_w_prof = np.array([0.86, 0.98, 1.06, 1.08, 1.04, 0.94, 0.80])

    # Tier 1A: Inner Foundation Bob Curtain (52 wide dense cards strictly outside face/cheekbones!)
    for side_s in (-1.0, 1.0):
        for t_abs in np.linspace(1.02, math.pi, 26):
            tj = side_s * (t_abs + rand(-0.020, 0.020))
            t_end = side_s * max(1.04, abs(tj) + rand(-0.02, 0.05))
            cheek_w = 1.0 - smoothstep_f(1.00, 1.40, abs(t_end))
            path = make_bob_curtain_path(
                tj, t_end, e_start=rand(0.96, 1.38),
                z_end=bob_z_at(t_end) + rand(-0.006, 0.006),
                crown_loft=rand(0.007, 0.0105), side_flare=rand(0.007, 0.011) + 0.004 * cheek_w,
                c_tuck=rand(0.015, 0.022) * (1.0 - 0.35 * cheek_w), n_pts=7,
                min_clear=0.0085 if cheek_w > 0.2 else 0.0048,
            )
            emit_core(path, width=rand(0.036, 0.044), col_key="core", ao_val=0.72, cup=0.12, width_profile=bob_w_prof)

    # Tier 1B: Mid-Layer Bob Volume & Crown Dome Seal (38 overlapping cards strictly outside cheekbones!)
    for t_az in np.linspace(-math.pi, math.pi, 44, endpoint=False):
        tj = t_az + rand(-0.020, 0.020)
        if abs(tj) < 1.00:
            continue
        e0 = rand(1.18, 1.46)
        t_end = math.copysign(max(1.04, abs(tj) + rand(-0.02, 0.05)), tj)
        cheek_w = 1.0 - smoothstep_f(1.00, 1.40, abs(t_end))
        path = make_bob_curtain_path(
            tj, t_end, e_start=e0,
            z_end=bob_z_at(t_end) + rand(-0.006, 0.008),
            crown_loft=rand(0.010, 0.0135), side_flare=rand(0.009, 0.014) + 0.004 * cheek_w,
            c_tuck=rand(0.016, 0.023) * (1.0 - 0.35 * cheek_w), n_pts=7,
            min_clear=0.0092 if cheek_w > 0.2 else 0.0056,
        )
        emit_core(path, width=rand(0.029, 0.036), col_key="crown", ao_val=0.86, cup=0.14, width_profile=bob_w_prof)

    # Tier 1C: Smooth Silky Crown Dome Seal (20 dome-hugging cards eliminating top silhouette steps & part gaps!)
    dome_w_prof = np.array([0.82, 1.00, 1.08, 1.04, 0.92, 0.74])
    for k in range(20):
        frac = k / 19.0
        go_right = k < 12
        # Fan cleanly out from natural left part across top dome (both front-parietal and mid-crown!)
        if go_right:
            f_r = k / 11.0
            t_start = t_part + 0.02 + f_r * 0.22
            t_end = 0.35 + f_r * 1.45
        else:
            f_l = (k - 12) / 7.0
            t_start = t_part - 0.02 - f_l * 0.18
            t_end = -0.68 - f_l * 1.15
        e_start = rand(1.18, 1.48)
        e_end = rand(0.46, 0.66)
        n_pts = 6
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t_start + (t_end - t_start) * (u ** 0.92)
            eu = e_start + (e_end - e_start) * (u ** 1.02)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0055 + 0.0045 * math.sin(math.pi * u) + 0.0018 * u
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0045)
        emit_core(path, width=rand(0.028, 0.036), col_key="crown", ao_val=0.88, cup=0.08, width_profile=dome_w_prof)

    # Tier 2: Sleek Outer Bob Layer & Cheek-Framing Locks (38 cards smoothly clearing cheekbones |t| >= 1.02!)
    for side_s in (-1.0, 1.0):
        for t_abs in np.linspace(1.02, math.pi - 0.05, 19):
            tj = side_s * (t_abs + rand(-0.02, 0.02))
            t_end = side_s * max(1.04, abs(tj) + rand(-0.02, 0.04))
            cheek_w = 1.0 - smoothstep_f(1.00, 1.40, abs(t_end))
            path = make_bob_curtain_path(
                tj, t_end, e_start=rand(0.84, 1.26),
                z_end=bob_z_at(t_end) + rand(-0.004, 0.008),
                crown_loft=rand(0.0115, 0.0145), side_flare=rand(0.011, 0.015) + 0.004 * cheek_w,
                c_tuck=rand(0.017, 0.024) * (1.0 - 0.35 * cheek_w), n_pts=7,
                min_clear=0.0095 if cheek_w > 0.2 else 0.0064,
            )
            emit_core(path, width=rand(0.024, 0.031), col_key="crown", ao_val=0.94, cup=0.14, width_profile=bob_w_prof)

    # Tier 3: Longer, Graceful Asymmetric Side-Swept Japanese Bangs (skims softly near eyebrows, ZERO part V-gap!)
    # Forehead geometry: hairline e ~ 0.405, mid-forehead e ~ 0.22, brow top ~ 0.085, eye center ~ -0.10.
    # Lengthened ~1.6-2.0 cm to e1 = 0.175 -> 0.105 diagonally across forehead -> soft feminine Japanese fringe!
    bang_w_prof = np.array([0.84, 0.98, 1.05, 0.98, 0.84, 0.54])
    for k in range(26):
        frac = k / 25.0
        # Begin slightly across t_part (-0.32) to bridge the part seamlessly with zero V-gap notch!
        t0 = t_part - 0.02 + frac * 0.46 + rand(-0.008, 0.008)
        e0 = rand(0.94, 1.32)
        t1 = (t_part - 0.04) + frac * 1.38 + rand(-0.012, 0.012)
        # Graceful asymmetric side-swept arch: softly opens near left part (0.175), sweeps diagonally down across
        # forehead (0.135 center -> 0.102 above right brow arch), then blends down into right temple bob (-0.28)!
        temple_drop = smoothstep_f(0.66, 1.06, t1)
        forehead_slope = smoothstep_f(-0.34, 0.58, t1)
        e1 = 0.178 - 0.076 * forehead_slope - 0.36 * temple_drop + rand(-0.009, 0.009)
        n_pts = 6
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.80)
            eu = e0 + (e1 - e0) * (u ** 1.08)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0056 + 0.0064 * math.sin(math.pi * u) + 0.0026 * (u * u)
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0052)
        emit_core(path, width=rand(0.018, 0.024), col_key="temple", ao_val=0.92, cup=0.10, width_profile=bang_w_prof)

    # Left-side graceful curtain sweep overlapping seamlessly at t_part (-0.30) & skimming left brow arch -> left temple!
    for k in range(16):
        frac = k / 15.0
        t0 = t_part + 0.01 - frac * 0.44 + rand(-0.008, 0.008)
        e0 = rand(0.92, 1.28)
        t1 = (t_part - 0.05) - frac * 0.76 + rand(-0.010, 0.010)
        temple_drop_l = smoothstep_f(0.60, 1.06, abs(t1))
        e1 = 0.175 - 0.060 * frac - 0.38 * temple_drop_l + rand(-0.009, 0.009)
        n_pts = 6
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.86)
            eu = e0 + (e1 - e0) * (u ** 1.08)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0056 + 0.0064 * math.sin(math.pi * u) + 0.0024 * (u * u)
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0052)
        emit_core(path, width=rand(0.018, 0.024), col_key="temple", ao_val=0.90, cup=0.10, width_profile=bang_w_prof)

    # Normalize overall crown apex strictly to TARGET_HEIGHT (1.620 m)!
    core_v = np.array(acc_core.verts, dtype=np.float64)
    peak_z = float(core_v[:, 2].max())
    z_start = rig.eye_z + 0.065
    if peak_z > z_start + 0.01:
        excess = TARGET_HEIGHT - peak_z
        w_h = np.clip((core_v[:, 2] - z_start) / (peak_z - z_start), 0.0, 1.0) ** 1.35
        core_v[:, 2] += excess * w_h
        acc_core.verts = list(core_v)

    core_obj = acc_core.build_object("HairCore", arm_obj, make_keiko_hair_fallback_material("Mat_HairCore", blended=False))

    # 3. HairFringe (~64 soft alpha-blended vellus hairline + wispy bang tips + cheek/nape wisps!)
    acc_fr = HairCardBuilder()
    # 3A. Forehead & part-line ultra-soft vellus baby hairs (24 cards)
    for t in np.linspace(-0.92, 0.92, 24):
        tj = t + rand(-0.02, 0.02)
        t1 = tj + (rand(0.10, 0.24) if tj > t_part else -rand(0.10, 0.22))
        n_pts = 6
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = tj + (t1 - tj) * u
            lk = keiko_hairline_elev(tu)
            eu = lk - 0.025 * (1.0 - u) + 0.24 * u
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            path[j] = p_sk + n_sk * (0.0010 + 0.0030 * u)
        acc_fr.add_card(
            path, origin, width=rand(0.013, 0.018), u_bounds=COL_UV["vellus"],
            silver_vals=np.full(n_pts, 0.03), ao_vals=np.linspace(0.86, 0.98, n_pts),
            warm_vals=np.full(n_pts, 0.50), alpha_vals=np.array([0.0, 0.52, 0.85, 0.86, 0.62, 0.0]),
            cup_depth=0.06, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    # 3B. Wispy silhouette cheek/nape fringe strands (strictly |t| >= 1.04 -> NEVER touches cheeks or eyes!)
    for k in range(26):
        side_s = -1.0 if (k % 2 == 0) else 1.0
        t_abs = rand(1.04, math.pi)
        tj = side_s * t_abs
        t_end = side_s * max(1.06, t_abs + rand(-0.02, 0.05))
        cheek_w = 1.0 - smoothstep_f(1.02, 1.40, abs(t_end))
        path = make_bob_curtain_path(
            tj, t_end, e_start=rand(0.60, 1.18),
            z_end=bob_z_at(t_end) + rand(-0.008, 0.008),
            crown_loft=rand(0.014, 0.0175), side_flare=rand(0.011, 0.016) + 0.004 * cheek_w,
            c_tuck=rand(0.013, 0.020) * (1.0 - 0.35 * cheek_w), n_pts=6,
            min_clear=0.0098 if cheek_w > 0.2 else 0.0068,
        )
        acc_fr.add_card(
            path, origin, width=rand(0.013, 0.019), u_bounds=COL_UV["wispy"],
            silver_vals=np.full(6, 0.04), ao_vals=np.linspace(0.90, 1.0, 6),
            warm_vals=np.full(6, 0.50), alpha_vals=np.array([0.0, 0.60, 0.92, 0.94, 0.78, 0.0]),
            cup_depth=0.14, roll=float(rand(-0.18, 0.18)), flip_u=bool(rng.random() < 0.5),
        )

    # 3C. Soft feathery side-swept bang wispy tips across forehead (12 translucent cards softening bang edge!)
    for k in range(12):
        frac = k / 11.0
        t0 = t_part - 0.08 + frac * 0.62 + rand(-0.01, 0.01)
        t1 = t_part - 0.08 + frac * 1.10 + rand(-0.015, 0.015)
        e0 = rand(0.68, 0.92)
        temple_drop_w = smoothstep_f(0.62, 1.02, abs(t1))
        e1 = 0.155 - 0.062 * smoothstep_f(-0.34, 0.56, t1) - 0.24 * temple_drop_w + rand(-0.01, 0.01)
        n_pts = 6
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            tu = t0 + (t1 - t0) * (u ** 0.84)
            eu = e0 + (e1 - e0) * (u ** 1.06)
            d = np.array([math.sin(tu) * math.cos(eu), math.cos(tu) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            lift = 0.0072 + 0.0065 * math.sin(math.pi * u) + 0.0028 * (u * u)
            path[j] = rig.clear_body(p_sk + n_sk * lift, min_clear=0.0066)
        acc_fr.add_card(
            path, origin, width=rand(0.015, 0.021), u_bounds=COL_UV["wispy"],
            silver_vals=np.full(n_pts, 0.03), ao_vals=np.linspace(0.90, 1.0, n_pts),
            warm_vals=np.full(n_pts, 0.48), alpha_vals=np.array([0.0, 0.58, 0.90, 0.92, 0.72, 0.0]),
            cup_depth=0.08, roll=float(rand(-0.08, 0.08)), flip_u=bool(rng.random() < 0.5),
        )

    # 3D. Delicate nape baby hairs (14 cards)
    for k in range(14):
        b_a = np.linspace(-1.15, 1.15, 14)[k]
        tj = math.pi + b_a + rand(-0.03, 0.03)
        n_pts = 6
        s = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        for j, u in enumerate(s):
            eu = -0.35 - 0.34 * u
            d = np.array([math.sin(tj) * math.cos(eu), math.cos(tj) * math.cos(eu), math.sin(eu)])
            p_sk, n_sk = rig.ray_cranium(d)
            path[j] = p_sk + n_sk * (0.0012 + 0.0018 * math.sin(math.pi * u))
        acc_fr.add_card(
            path, origin, width=rand(0.012, 0.017), u_bounds=COL_UV["vellus"],
            silver_vals=np.full(n_pts, 0.03), ao_vals=np.linspace(0.84, 0.96, n_pts),
            warm_vals=np.full(n_pts, 0.48), alpha_vals=np.array([0.0, 0.48, 0.80, 0.78, 0.50, 0.0]),
            cup_depth=0.05, roll=0.0, flip_u=bool(rng.random() < 0.5),
        )

    # Clamp HairFringe crown height cleanly <= TARGET_HEIGHT too
    fr_v = np.array(acc_fr.verts, dtype=np.float64)
    if len(fr_v) and fr_v[:, 2].max() > TARGET_HEIGHT:
        pk = float(fr_v[:, 2].max())
        w_h = np.clip((fr_v[:, 2] - z_start) / max(pk - z_start, 0.01), 0.0, 1.0) ** 1.35
        fr_v[:, 2] += (TARGET_HEIGHT - pk) * w_h
        acc_fr.verts = list(fr_v)

    fringe_obj = acc_fr.build_object("HairFringe", arm_obj, make_keiko_hair_fallback_material("Mat_HairFringe", blended=True))

    # 4. Eyebrows (3-stratum BVH-conformed natural graceful Japanese female arch!)
    acc_br = HairCardBuilder()
    u_lo, u_hi = COL_UV["brow"]
    v_med, v_lat = 0.522, 0.978
    n_along, n_cross = 14, 4
    u_a = np.linspace(0.0, 1.0, n_along)
    v_c = np.linspace(-1.0, 1.0, n_cross)
    x_in, x_out = 0.0085, 0.0532
    z_base = rig.eye_z + 0.0136
    strata = [
        (0.0009, 0.0000, 0.82, 0.96, 0.02),
        (0.0014, 0.0002, 0.90, 0.98, 0.02),
        (0.0019, 0.0004, 0.96, 0.82, 0.03),
    ]
    for sign in (-1.0, 1.0):
        base_pts = np.empty((n_along, n_cross, 3), dtype=np.float64)
        base_nrms = np.empty((n_along, n_cross, 3), dtype=np.float64)
        for ia, ua in enumerate(u_a):
            x_t = sign * (x_in + (x_out - x_in) * ua)
            # Soft, calm feminine Japanese brow arch (gently lifted mid-outer arch, tapered tail)
            arch = 0.0028 * math.sin(math.pi * (ua ** 0.78)) - 0.0015 * (ua ** 2.4)
            z_c = z_base + arch
            half_h = 0.0044 * (0.96 + 0.08 * math.sin(math.pi * ua)) * (1.0 - 0.44 * (ua ** 1.6))
            for ic, vc in enumerate(v_c):
                z_q = z_c + vc * half_h
                pivot = np.array([0.0, origin[1] + 0.015, z_q])
                aim = np.array([x_t, rig.forehead_y, z_q])
                out_dir = unit(aim - pivot)
                hit, nrm, _, _ = rig.bvh_full.ray_cast(Vector(pivot + out_dir * 0.22), Vector(-out_dir), 0.22)
                if hit is not None:
                    p_s = np.array(hit, dtype=np.float64)
                    n_s = unit(np.array(nrm, dtype=np.float64))
                    if np.dot(n_s, out_dir) < 0.0:
                        n_s = -n_s
                else:
                    h2, n2, _, _ = rig.bvh_full.find_nearest(Vector(aim))
                    p_s, n_s = np.array(h2, dtype=np.float64), unit(np.array(n2, dtype=np.float64))
                base_pts[ia, ic] = p_s
                base_nrms[ia, ic] = unit(0.65 * n_s + 0.35 * out_dir)

        for _ in range(2):
            base_pts[1:-1] = 0.25 * (base_pts[:-2] + 2.0 * base_pts[1:-1] + base_pts[2:])
            base_nrms[1:-1] = 0.25 * (base_nrms[:-2] + 2.0 * base_nrms[1:-1] + base_nrms[2:])

        for s_idx, (n_off, z_sh, ao_v, al_v, silv_v) in enumerate(strata):
            v_start = len(acc_br.verts)
            for ia, ua in enumerate(u_a):
                for ic, vc in enumerate(v_c):
                    p_s, n_s = base_pts[ia, ic], unit(base_nrms[ia, ic])
                    pos = p_s + n_s * (n_off + (1.0 - vc * vc) * 0.00035 * (s_idx + 1) * 0.5) + np.array([0.0, 0.0, z_sh])
                    pos = rig.clear_body(pos, min_clear=0.0007 + 0.0004 * s_idx)
                    acc_br.verts.append(pos)
                    acc_br.uvs.append((u_lo + 0.5 * (vc + 1.0) * (u_hi - u_lo), v_med + ua * (v_lat - v_med)))
                    acc_br.colors.append((silv_v, ao_v, 0.46, al_v * (1.0 - 0.18 * vc * vc)))
                    acc_br.blink_deltas.append(np.zeros(3, dtype=np.float64))
            for ia in range(n_along - 1):
                for ic in range(n_cross - 1):
                    a = v_start + ia * n_cross + ic
                    b, c, d = a + 1, a + n_cross + 1, a + n_cross
                    acc_br.faces.append((a, d, c, b) if sign > 0 else (a, b, c, d))
            acc_br.card_count += 1
    brows_obj = acc_br.build_object("Eyebrows", arm_obj, make_keiko_hair_fallback_material("Mat_Eyebrows", blended=True, dark_rgb=(0.024, 0.019, 0.017)))

    # 5. Eyelashes (curved 3D upper & lower lash strips synced to Keiko's East Asian eyelids + eyes_closed!)
    acc_la = HairCardBuilder()
    n_u, n_v = 14, 4
    has_blink = rig.blink_deltas is not None
    b_mag = np.linalg.norm(rig.blink_deltas, axis=1) if has_blink else np.zeros(0)
    upper_lid_all = np.flatnonzero((b_mag > 0.0022) & (rig.blink_deltas[:, 2] < -0.0018)) if has_blink else np.array([], dtype=np.int32)

    def sample_blink(pt, is_upper):
        if not has_blink:
            return np.zeros(3, dtype=np.float64)
        d2 = np.sum((rig.verts - pt[None, :]) ** 2, axis=1)
        idx = np.argpartition(d2, 8)[:8]
        w = 1.0 / np.maximum(np.sqrt(d2[idx]), 2e-4)
        w /= w.sum()
        delta = (w[:, None] * rig.blink_deltas[idx]).sum(axis=0)
        return delta if is_upper else delta * 0.40

    for sign in (-1.0, 1.0):
        ec = rig.eye_l if sign < 0 else rig.eye_r
        eye_r = 0.0118
        u_vals = np.linspace(0.0, 1.0, n_u)
        side_ids = upper_lid_all[rig.verts[upper_lid_all, 0] * sign > 0.0] if len(upper_lid_all) >= 8 else np.array([], dtype=np.int32)
        if len(side_ids) >= 8:
            s_pts = rig.verts[side_ids]
            x_abs = np.abs(s_pts[:, 0])
            x_lo, x_hi = float(np.percentile(x_abs, 6)), float(np.percentile(x_abs, 95))
            raw_pts = []
            for ua in np.linspace(0.0, 1.0, 10):
                xq = x_lo + (x_hi - x_lo) * ua
                band = s_pts[np.abs(x_abs - xq) < 0.0045]
                if len(band):
                    raw_pts.append(band[int(np.argmax(band[:, 1] - 0.65 * band[:, 2]))])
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
                if np.linalg.norm(rel) < eye_r + 0.0007:
                    upper_margin[k] = ec + unit(rel) * (eye_r + 0.0008)
        else:
            upper_margin = np.array([
                ec + np.array([
                    eye_r * math.cos(0.14 + 0.20 * math.sin(math.pi * ua)) * math.sin(sign * (-0.40 + 0.86 * ua)),
                    eye_r * math.cos(0.14 + 0.20 * math.sin(math.pi * ua)) * math.cos(sign * (-0.40 + 0.86 * ua)),
                    eye_r * math.sin(0.14 + 0.20 * math.sin(math.pi * ua)),
                ]) for ua in u_vals
            ])

        lower_margin = []
        for ua in u_vals:
            az = sign * (-0.34 + 0.76 * ua)
            el = -0.25 - 0.09 * math.sin(math.pi * ua)
            pt = ec + np.array([(eye_r + 0.0008) * math.cos(el) * math.sin(az), (eye_r + 0.0008) * math.cos(el) * math.cos(az), (eye_r + 0.0008) * math.sin(el)])
            h2, n2, _, _ = rig.bvh_full.find_nearest(Vector(pt))
            lower_margin.append(np.array(h2) + unit(np.array(n2)) * 0.0004)
        lower_margin = np.array(lower_margin, dtype=np.float64)
        for _ in range(3):
            lower_margin[1:-1] = 0.25 * (lower_margin[:-2] + 2.0 * lower_margin[1:-1] + lower_margin[2:])

        # Upper Lash Strip
        u_lo, u_hi = COL_UV["lash_u"]
        v_lo, v_hi = 0.025, 0.478
        v_start = len(acc_la.verts)
        for iu, ua in enumerate(u_vals):
            root = upper_margin[iu]
            llen = 0.0048 + 0.0018 * math.sin(math.pi * (ua ** 0.78))
            out_dir = unit(np.array([sign * (0.14 * (ua - 0.35)), 0.95, -0.04]))
            base_bd = sample_blink(root, True)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + np.array([0.0, 0.0, llen * 0.48 * (tv ** 1.65)])
                acc_la.verts.append(pos)
                acc_la.uvs.append((u_lo + tv * (u_hi - u_lo), v_lo + ua * (v_hi - v_lo)))
                acc_la.colors.append((0.0, 0.72 + 0.26 * tv, 0.35, 1.0 * (1.0 - 0.06 * tv)))
                acc_la.blink_deltas.append(base_bd + np.array([0.0, -0.0004 * tv, -0.0018 * tv]))
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b, c, d = a + 1, a + n_v + 1, a + n_v
                acc_la.faces.append((a, b, c, d) if sign > 0 else (a, d, c, b))
        acc_la.card_count += 1

        # Lower Lash Strip
        u_lo, u_hi = COL_UV["lash_l"]
        v_lo, v_hi = 0.030, 0.470
        v_start = len(acc_la.verts)
        for iu, ua in enumerate(u_vals):
            root = lower_margin[iu]
            llen = 0.0020 + 0.0006 * math.sin(math.pi * (ua ** 0.80))
            out_dir = unit(np.array([sign * (0.10 * (ua - 0.40)), 0.90, -0.40]))
            base_bd = sample_blink(root, False)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + out_dir * (llen * tv) + np.array([0.0, 0.0, -llen * 0.16 * (tv ** 1.6)])
                acc_la.verts.append(pos)
                acc_la.uvs.append((u_lo + tv * (u_hi - u_lo), v_lo + ua * (v_hi - v_lo)))
                acc_la.colors.append((0.0, 0.76 + 0.20 * tv, 0.35, 0.68 * (1.0 - 0.18 * tv)))
                acc_la.blink_deltas.append(base_bd)
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                b, c, d = a + 1, a + n_v + 1, a + n_v
                acc_la.faces.append((a, d, c, b) if sign > 0 else (a, b, c, d))
        acc_la.card_count += 1

    lashes_obj = acc_la.build_object(
        "Eyelashes", arm_obj, make_keiko_hair_fallback_material("Mat_Eyelashes", blended=True, dark_rgb=(0.012, 0.010, 0.009)),
        with_blink=has_blink,
    )
    return {
        "ScalpUnderCap": scalp_obj,
        "HairCore": core_obj,
        "HairFringe": fringe_obj,
        "Eyebrows": brows_obj,
        "Eyelashes": lashes_obj,
    }


# ---------------------------------------------------------------------------
# 5. Garment Geometry & Weight Helpers (Split Top/Bottom + Modesty/Toilet Outfits!)
# ---------------------------------------------------------------------------
def strip_arm_weights_from_lower_body(fit, pts_g, weights, force_all=False, y_cutoff=0.80, max_abs_x=0.28):
    """
    Remove stray arm/clavicle/hand/finger vertex weights from trousers, shoes, towel, underwear,
    toilet pants, and lower coat skirts so moving arms NEVER tugs lower-body cloth!
    """
    pts = np.asarray(pts_g, dtype=np.float64)
    out = [list(w) for w in weights]
    cleaned = 0
    for i, p in enumerate(pts):
        if not force_all and not (p[1] < y_cutoff and abs(p[0]) < max_abs_x):
            continue
        has_arm = any(b in ARM_BONES for b, _ in out[i])
        if not has_arm:
            continue
        cleaned += 1
        kept = [(b, w) for b, w in out[i] if b not in ARM_BONES and w > 1e-5]
        tot = sum(w for _, w in kept)
        if tot > 1e-4:
            out[i] = [(b, float(w / tot)) for b, w in kept]
        else:
            # Nearest-neighbor fallback strictly from non-arm body vertices!
            d2 = np.sum((fit.non_arm_pts - p[None, :]) ** 2, axis=1)
            k_ids = np.argpartition(d2, 4)[:4]
            inv_d = 1.0 / np.maximum(np.sqrt(d2[k_ids]), 1e-4)
            inv_d /= inv_d.sum()
            acc = defaultdict(float)
            for idx_n, wt_n in zip(k_ids, inv_d):
                for b, wb in fit.weights[int(fit.non_arm_vids[idx_n])]:
                    if b not in ARM_BONES:
                        acc[b] += float(wt_n * wb)
            top = sorted(acc.items(), key=lambda item: -item[1])[:4]
            s_top = sum(w for _, w in top)
            out[i] = [(b, float(w / s_top)) for b, w in top if w > 1e-4] if s_top > 1e-6 else [("pelvis", 1.0)]
    return out, cleaned


def smooth_garment_weights(fit, pts_g, base_weights, smooth_arms=True, smooth_skirt_y=None, strip_arms=False):
    """Smooth armpit/elbow weights, skirt transitions, AND strip stray arm weights on lower-body garments."""
    pts = np.asarray(pts_g, dtype=np.float64)
    weights = [list(w) for w in base_weights]
    if smooth_arms:
        for side, sign in (("l", -1), ("r", 1)):
            upper, lower = f"upperarm_{side}", f"lowerarm_{side}"
            span = S3.elbow_span(fit, pts, side)
            lateral = pts[:, 0] * sign
            ids = np.flatnonzero(((lateral > 0.095) | ((lateral > 0.0) & (pts[:, 1] > 1.24))) & (span < -0.070))
            if len(ids) > 4:
                groups = sorted({b for i in ids for b, _ in weights[i]})
                table = np.zeros((len(ids), len(groups)))
                for j, i in enumerate(ids):
                    for b, w in weights[i]:
                        table[j, groups.index(b)] = w
                for i in ids:
                    if lateral[i] < 0.115 and pts[i, 1] < 1.26:
                        continue
                    d = pts[ids] - pts[i]
                    mix = np.exp(-np.einsum("ij,ij->i", d, d) / (0.042 ** 2)) @ table
                    top = np.argsort(mix)[-4:][::-1]
                    s = mix[top].sum()
                    if s > 1e-8:
                        mix /= s
                        weights[i] = [(groups[k], float(mix[k])) for k in top if mix[k] > 1e-4]
            for i in np.flatnonzero((pts[:, 0] * sign > 0.21) & (span >= -0.13)):
                t = float(np.clip((span[i] + 0.12) / 0.215, 0.0, 1.0))
                blend = float(np.clip((span[i] + 0.13) / 0.055, 0.0, 1.0) * np.clip((abs(pts[i, 0]) - 0.21) / 0.032, 0.0, 1.0))
                row = {b: w * (1.0 - blend) for b, w in weights[i]}
                row[upper] = row.get(upper, 0.0) + blend * (1.0 - t)
                row[lower] = row.get(lower, 0.0) + blend * t
                top = sorted(row.items(), key=lambda item: -item[1])[:4]
                total = sum(w for _, w in top)
                weights[i] = [(b, float(w / total)) for b, w in top if w > 1e-4]

    if smooth_skirt_y is not None:
        # Smooth continuous pelvis/thigh_l/thigh_r blending on skirts & towel wraps so legs never split the center!
        y_lo, y_hi = smooth_skirt_y
        pel_y = float(fit.bones["pelvis"][1])
        for i, p in enumerate(pts):
            if y_lo <= p[1] <= y_hi and abs(p[0]) < 0.28:
                w_thigh = smoothstep_f(pel_y + 0.02, pel_y - 0.18, p[1])
                w_pel = 1.0 - 0.72 * w_thigh
                frac_r = smoothstep_f(-0.075, 0.075, p[0])
                w_r = 0.72 * w_thigh * frac_r
                w_l = 0.72 * w_thigh * (1.0 - frac_r)
                row = [("pelvis", w_pel)]
                if w_l > 0.01:
                    row.append(("thigh_l", w_l))
                if w_r > 0.01:
                    row.append(("thigh_r", w_r))
                tot = sum(w for _, w in row)
                weights[i] = [(b, w / tot) for b, w in row]

    # Always strip stray arm weights on full lower-body meshes (`strip_arms=True`) AND on lower skirt zones!
    weights, _ = strip_arm_weights_from_lower_body(
        fit, pts, weights, force_all=strip_arms, y_cutoff=0.80, max_abs_x=0.26
    )
    return weights


def push_clear_of_body(fit, pts_g, min_clear=0.0045, y_min=0.04):
    """Push any garment vertex cleanly outside un-recessed body skin by at least `min_clear`."""
    out = np.array(pts_g, dtype=np.float64)
    for i in range(len(out)):
        if out[i, 1] < y_min:
            continue
        hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(out[i]))
        p_near = np.array(hit, dtype=np.float64)
        n_near = unit(np.array(nrm, dtype=np.float64))
        signed = float(np.dot(out[i] - p_near, n_near))
        if signed < min_clear:
            out[i] = p_near + n_near * min_clear
    return out


class GarmentBuilder:
    """Packs multiple sub-parts (CC0 MHCLO pieces + Pattern-drafted pieces) cleanly into 1 mesh & 1 UV atlas!"""

    def __init__(self, name):
        self.name = name
        self.verts = []
        self.weights = []
        self.parts = []  # (kind, polys_with_local_uv, uv_arr, rel_area)

    def add_mhclo_part(self, kind, fit, path, comp_indices=None, face_filter=None,
                       post_vert_fn=None, normal_push=0.0, min_body_clear=0.0040, area_weight=1.0):
        raw_v, uvs, faces, link, _ = fit.proxy(path, False)
        base_w = P.transfer_mhclo_weights(link, fit.weights)
        if comp_indices is not None:
            comps = P.find_connected_components(len(raw_v), faces)
            allowed = set()
            for ci in comp_indices:
                if ci < len(comps):
                    allowed |= comps[ci]
        else:
            allowed = set(range(len(raw_v)))

        kept = []
        used_old = set()
        for poly in faces:
            if not all(vi in allowed for vi, _ in poly):
                continue
            if face_filter is not None and not face_filter(poly, raw_v, uvs):
                continue
            kept.append(poly)
            for vi, _ in poly:
                used_old.add(vi)

        old_list = sorted(used_old)
        old_to_local = {o: i for i, o in enumerate(old_list)}
        pts = raw_v[old_list].copy()
        ws = [base_w[o] for o in old_list]
        local_faces = [[(old_to_local[vi], ti) for vi, ti in poly] for poly in kept]

        if abs(normal_push) > 1e-6:
            vn = np.zeros_like(pts)
            for poly in local_faces:
                p0, p1, p2 = pts[poly[0][0]], pts[poly[1][0]], pts[poly[2][0]]
                fn = np.cross(p1 - p0, p2 - p0)
                for vi, _ in poly:
                    vn[vi] += fn
            vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-8)
            pts += vn * normal_push

        if post_vert_fn is not None:
            pts, ws, local_faces, uvs = post_vert_fn(pts, ws, local_faces, uvs)

        if min_body_clear > 0.0:
            pts = push_clear_of_body(fit, pts, min_clear=min_body_clear)

        # Normalize UV subset to [0, 1]^2
        used_tis = sorted({ti for poly in local_faces for _, ti in poly})
        ti_map = {old_ti: idx for idx, old_ti in enumerate(used_tis)}
        sub_uv = np.array([uvs[t] if t < len(uvs) else (0.0, 0.0) for t in used_tis], dtype=np.float64)
        uv_min = sub_uv.min(axis=0)
        uv_span = np.maximum(sub_uv.max(axis=0) - uv_min, 1e-5)
        sub_uv_norm = (sub_uv - uv_min) / uv_span

        v_off = len(self.verts)
        self.verts.extend(pts)
        self.weights.extend(ws)
        global_faces = [[(v_off + vi, ti_map[ti]) for vi, ti in poly] for poly in local_faces]
        self.parts.append((kind, global_faces, sub_uv_norm, area_weight))
        return v_off, len(pts)

    def add_grid(self, kind, rows, fit, bind=None, wrap=False, reverse=False, caps=False, area_weight=0.5):
        rows = np.asarray(rows, dtype=np.float64)
        h, w, _ = rows.shape
        v_off = len(self.verts)
        pts = rows.reshape(-1, 3)
        self.verts.extend(pts)
        if bind is None:
            self.weights.extend(S3.transfer(fit, pts))
        elif isinstance(bind, str):
            self.weights.extend([[(bind, 1.0)]] * len(pts))
        else:
            self.weights.extend([bind] * len(pts))

        idx = np.arange(v_off, v_off + h * w).reshape(h, w)
        if wrap:
            idx = np.column_stack((idx, idx[:, 0]))
            rows_w = np.concatenate((rows, rows[:, :1]), axis=1)
        else:
            rows_w = rows

        def lengths(axis):
            step = np.linalg.norm(np.diff(rows_w, axis=axis), axis=2).mean(axis=1 - axis)
            return np.r_[0.0, np.cumsum(np.maximum(step, 1e-4))]

        u, v = lengths(1), lengths(0)
        uv = np.stack(np.meshgrid(u / max(u[-1], 1e-5), v / max(v[-1], 1e-5)), -1).reshape(-1, 2)
        polys = []
        nw = idx.shape[1]
        for j, i in product(range(h - 1), range(nw - 1)):
            face = [(int(idx[r, c]), r * nw + c) for r, c in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
            polys.append(face[::-1] if reverse else face)
        self.parts.append((kind, polys, uv, area_weight))

        if caps:
            for r_i, flip in ((0, not reverse), (-1, reverse)):
                ring_v = [int(idx[r_i, k]) for k in range(w)]
                co = rows[r_i, :w] - rows[r_i, :w].mean(0)
                xy = co @ np.linalg.svd(co, full_matrices=False)[2][:2].T
                sp = np.maximum(np.ptp(xy, axis=0), 1e-4)
                c_uv = (xy - xy.min(0)) / sp
                poly = [(vi, k) for k, vi in enumerate(ring_v)]
                self.parts.append((kind, [poly[::-1] if flip else poly], c_uv, area_weight * 0.15))

    def add_box(self, kind, center, size, fit, bind, axes=(X, Y, Z), area_weight=0.08):
        a, b, c = (ax * l * 0.5 for ax, l in zip(axes, size))
        if np.dot(np.cross(a, b), c) < 0:
            c = -c
        grid = [[center + d + s * a + t * b for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for d in (-c, c)]
        self.add_grid(kind, grid, fit, bind=bind, wrap=True, caps=True, area_weight=area_weight)

    def add_disk(self, kind, center, normal, radius, depth, fit, bind, n=10, area_weight=0.05):
        nrm = unit(normal)
        u, v = S3.frame(nrm)
        off = nrm * (depth * 0.5)
        rows = [S3.circle(center - off, u * radius, v * radius, n), S3.circle(center + off, u * radius, v * radius, n)]
        self.add_grid(kind, rows, fit, bind=bind, wrap=True, caps=True, area_weight=area_weight)

    def pack_and_build(self, fit, smooth_arms=True, smooth_skirt_y=None, strip_arms=False):
        """Pack parts cleanly into non-overlapping [0, 1]^2 tile rectangles and create Blender mesh."""
        # Sort parts largest-first and pack into clean padded shelves on 1024 grid
        n_parts = len(self.parts)
        # Assign clean pixel sizes proportional to sqrt(area_weight)
        weights_sqrt = [math.sqrt(max(p[3], 0.02)) for p in self.parts]
        order = sorted(range(n_parts), key=lambda i: -weights_sqrt[i])

        scale = 940.0
        rects = None
        while scale > 10.0:
            x = y = shelf = 0
            cand = {}
            ok = True
            for idx in order:
                s_px = max(32, int(round(weights_sqrt[idx] * scale)))
                w = h = s_px + 12
                if x + w > 1024:
                    x, y, shelf = 0, y + shelf, 0
                if y + h > 1024 or w > 1024:
                    ok = False
                    break
                cand[idx] = (x, y, w, h)
                x += w
                shelf = max(shelf, h)
            if ok:
                rects = cand
                break
            scale *= 0.94

        if rects is None:
            raise RuntimeError(f"Failed to pack UV atlas for {self.name}")

        self.rects = [(self.parts[i][0], *rects[i]) for i in range(n_parts)]
        all_uvs, all_polys = [], []
        for idx, (kind, polys, sub_uv, _) in enumerate(self.parts):
            rx, ry, rw, rh = rects[idx]
            uv_start = len(all_uvs)
            mapped = (np.array([rx + 6, ry + 6]) + sub_uv * np.array([rw - 12, rh - 12])) / 1024.0
            all_uvs.extend(mapped)
            for poly in polys:
                all_polys.append([(vi, uv_start + ti) for vi, ti in poly])

        pts_arr = np.array(self.verts, dtype=np.float64)
        ws_final = smooth_garment_weights(
            fit, pts_arr, self.weights, smooth_arms=smooth_arms, smooth_skirt_y=smooth_skirt_y, strip_arms=strip_arms
        )
        self.weights = ws_final
        obj, _ = P.create_blender_mesh_obj(self.name, pts_arr, np.array(all_uvs), all_polys, ws_final, fit.arm)
        S3.triangulate(obj)
        self.obj = obj
        return obj


def _extend_lab_coat_skirt(fit):
    """
    Tailor `male_casualsuit05` jacket (c0 + collar c3) into Dr. Keiko's botanical-emerald/sage
    knee-length Bio-ECLSS lab coat:
      - Gently contour female waist & clear inner crewneck top/trousers
      - Smoothly extend the bottom open-front hem down to knee-length (y = 0.515 m) with subtle A-line drape
      - Add turned-under bottom hem thickness so it never looks paper-thin
    """
    def post(pts, ws, faces, uvs):
        pts = pts.copy()
        uvs_list = list(uvs)
        ws_list = list(ws)
        faces_list = [list(p) for p in faces]

        # Subtle female waist shaping & gentle ease over inner shirt/trousers
        for i in range(len(pts)):
            px, py, pz = pts[i]
            # Slight inward waist tailoring around y ~ 0.96..1.08
            waist = math.exp(-(((py - 1.02) / 0.085) ** 2))
            if abs(px) < 0.20:
                pts[i, 0] *= (1.0 - 0.045 * waist)
            # Ensure crisp clearance in front over inner tee
            if py > 0.76 and py < 1.32 and pz < -0.02 and abs(px) < 0.16:
                pts[i, 2] -= 0.005

        # Find bottom hem boundary edges (y < 0.785) of the coat
        edge_count = defaultdict(int)
        edge_uv = {}
        for poly in faces_list:
            m = len(poly)
            for k in range(m):
                a, ta = poly[k]
                b, tb = poly[(k + 1) % m]
                key = (min(a, b), max(a, b))
                edge_count[key] += 1
                edge_uv[(a, b)] = (ta, tb)

        # Ordered directed boundary edges along bottom hem (y < 0.785)
        hem_edges = {}
        for poly in faces_list:
            m = len(poly)
            for k in range(m):
                a, ta = poly[k]
                b, tb = poly[(k + 1) % m]
                if edge_count[(min(a, b), max(a, b))] == 1:
                    if pts[a, 1] < 0.785 and pts[b, 1] < 0.785:
                        hem_edges[a] = (b, ta, tb)

        # Trace chains along hem_edges
        visited = set()
        chains = []
        starts = [a for a in hem_edges if a not in {v[0] for v in hem_edges.values()}]
        for st in starts + list(hem_edges.keys()):
            if st in visited or st not in hem_edges:
                continue
            ch = [st]
            visited.add(st)
            cur = st
            while cur in hem_edges:
                nxt = hem_edges[cur][0]
                if nxt in visited:
                    break
                ch.append(nxt)
                visited.add(nxt)
                cur = nxt
            if len(ch) >= 8:
                chains.append(ch)

        pts_list = list(pts)
        # Extrude each bottom-hem chain smoothly down to knee-length (y = 0.525 m)!
        target_y = 0.525
        n_rings = 5
        for ch in chains:
            # Find UV for each vertex in chain
            ch_uvs = []
            for k, vi in enumerate(ch):
                if k < len(ch) - 1 and (vi, ch[k + 1]) in edge_uv:
                    ti = edge_uv[(vi, ch[k + 1])][0]
                elif k > 0 and (ch[k - 1], vi) in edge_uv:
                    ti = edge_uv[(ch[k - 1], vi)][1]
                else:
                    ti = 0
                ch_uvs.append(uvs_list[ti])

            prev_ring = [(vi, edge_uv[(vi, ch[min(k + 1, len(ch) - 1)])][0] if k < len(ch) - 1 else edge_uv[(ch[k - 1], vi)][1])
                         for k, vi in enumerate(ch)]

            # Also ensure ring points clear hips/thighs smoothly with slight A-line flare
            for r_step in range(1, n_rings + 1):
                frac = r_step / float(n_rings)
                new_ring = []
                for k, base_vi in enumerate(ch):
                    bp = pts[base_vi]
                    ny = bp[1] + (target_y - bp[1]) * frac
                    # Gentle A-line flare & natural vertical gravity flute wave around hem
                    ang = math.atan2(bp[0], max(abs(bp[2]), 0.02))
                    flare = 1.0 + 0.14 * (frac ** 1.15)
                    flute = 0.0045 * frac * math.sin(ang * 7.0 + 0.4)
                    cx_z = -0.028
                    nx = bp[0] * flare + math.sin(ang) * flute
                    nz = cx_z + (bp[2] - cx_z) * flare + math.cos(ang) * flute
                    # Open front widens slightly as coat hangs past hips
                    if bp[2] < -0.04 and abs(bp[0]) < 0.065:
                        nx += math.copysign(0.018 * frac, bp[0])
                    p_new = np.array([nx, ny, nz], dtype=np.float64)
                    # Clear body thighs by at least 1.6 cm so trousers inside NEVER clip through coat hem!
                    hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(p_new))
                    p_near, n_near = np.array(hit), unit(np.array(nrm))
                    if np.dot(p_new - p_near, n_near) < 0.018:
                        p_new = p_near + n_near * 0.018
                    vi_new = len(pts_list)
                    pts_list.append(p_new)
                    ws_list.append(ws_list[base_vi])
                    bu, bv = ch_uvs[k]
                    ti_new = len(uvs_list)
                    uvs_list.append((bu, max(0.01, bv - 0.18 * frac)))
                    new_ring.append((vi_new, ti_new))
                for k in range(len(ch) - 1):
                    a0, ta0 = prev_ring[k]
                    b0, tb0 = prev_ring[k + 1]
                    a1, ta1 = new_ring[k]
                    b1, tb1 = new_ring[k + 1]
                    # Preserve outward winding (hem edge a0->b0 has face on left, so extruded quad is (b0, a0, a1, b1))
                    faces_list.append([(b0, tb0), (a0, ta0), (a1, ta1), (b1, tb1)])
                prev_ring = new_ring

        pts_arr = np.array(pts_list, dtype=np.float64)
        # Gently relax any curled-in original back hem at y in [0.68..0.82] & smooth seamlessly down to knee!
        for vi in range(len(pts_arr)):
            py = pts_arr[vi, 1]
            if 0.66 <= py <= 0.84 and pts_arr[vi, 2] > 0.01 and abs(pts_arr[vi, 0]) < 0.26:
                w_b = smoothstep_f(0.66, 0.74, py) * (1.0 - smoothstep_f(0.76, 0.84, py))
                pts_arr[vi, 2] += 0.009 * w_b
        nbrs = defaultdict(set)
        for poly in faces_list:
            m = len(poly)
            for k in range(m):
                a, b = poly[k][0], poly[(k + 1) % m][0]
                nbrs[a].add(b)
                nbrs[b].add(a)
        for _ in range(8):
            pts_n = pts_arr.copy()
            for vi in range(len(pts_arr)):
                py = pts_arr[vi, 1]
                if 0.58 <= py <= 0.86 and abs(pts_arr[vi, 0]) < 0.28 and len(nbrs[vi]) >= 3:
                    w_sm = smoothstep_f(0.58, 0.68, py) * (1.0 - smoothstep_f(0.80, 0.86, py))
                    mean_p = pts_arr[list(nbrs[vi])].mean(axis=0)
                    pts_n[vi, 0] += (mean_p[0] - pts_arr[vi, 0]) * (0.58 * w_sm)
                    pts_n[vi, 2] += (mean_p[2] - pts_arr[vi, 2]) * (0.62 * w_sm)
            pts_arr = pts_n
        # Compute smooth outward vertex normals on the full lab coat for action-pose clearance nudges!
        vn = np.zeros_like(pts_arr)
        for poly in faces_list:
            p0, p1, p2 = pts_arr[poly[0][0]], pts_arr[poly[1][0]], pts_arr[poly[2][0]]
            fn = np.cross(p1 - p0, p2 - p0)
            for vi, _ in poly:
                vn[vi] += fn
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-8)

        # Action-pose clearance:
        #   1) +8 mm outward normal nudge on lower front coat skirt (y < 0.88 m) so forward-lean clears dark trousers!
        #   2) +4.5 mm outward normal nudge on upper-arm & elbow sleeves so bent elbows NEVER poke through!
        for vi in range(len(pts_arr)):
            px, py, pz = pts_arr[vi]
            ax = abs(px)
            # Lower front skirt (+8 mm smoothly faded across y in [0.84..0.92] and z in [-0.02..+0.04])
            if py < 0.92 and ax < 0.30:
                w_y = 1.0 - smoothstep_f(0.84, 0.92, py)
                w_front = 1.0 - smoothstep_f(-0.02, 0.04, pz)
                skirt_push = 0.0085 * w_y * (0.35 + 0.65 * w_front)
                if skirt_push > 1e-5:
                    pts_arr[vi] += vn[vi] * skirt_push
            # Upper-arm & elbow sleeve ease (+4.5 mm smoothly faded from shoulder seam outward!)
            if ax > 0.18 and py > 0.84:
                w_arm = smoothstep_f(0.18, 0.24, ax)
                elbow_boost = math.exp(-(((ax - 0.36) / 0.10) ** 2))
                pts_arr[vi] += vn[vi] * (0.0045 * w_arm + 0.0015 * elbow_boost)

        # Re-enforce strict thigh clearance AFTER smoothing & nudge -> ZERO trouser poke-through on forward lean!
        for vi in range(len(pts_arr)):
            py = pts_arr[vi, 1]
            if py < 0.88 and abs(pts_arr[vi, 0]) < 0.30:
                hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(pts_arr[vi]))
                p_near, n_near = np.array(hit), unit(np.array(nrm))
                min_c = 0.032 if pts_arr[vi, 2] < 0.01 else 0.026
                if np.dot(pts_arr[vi] - p_near, n_near) < min_c:
                    pts_arr[vi] = p_near + n_near * min_c
        return pts_arr, ws_list, faces_list, np.array(uvs_list, dtype=np.float64)

    return post


def build_outfit_work_top(fit):
    """Outfit 1 Top: Botanical-emerald/sage knee-length Bio-ECLSS Lab Coat + Cream Crewneck Under-Shirt."""
    g = GarmentBuilder("Outfit_Work_Top")

    # 1. Inner soft cream crewneck top (female_casualsuit01 c0, sleeves trimmed past shoulders so coat sleeves never fight!)
    def keep_inner_tee(poly, raw_v, _uvs):
        return all(abs(raw_v[vi, 0]) < 0.172 for vi, _ in poly)

    g.add_mhclo_part(
        "cream_top", fit, "clothes/female_casualsuit01/female_casualsuit01", comp_indices=[0],
        face_filter=keep_inner_tee, normal_push=0.0015, min_body_clear=0.0042, area_weight=0.7,
    )

    # 2. Botanical-emerald/sage Bio-ECLSS knee-length lab coat (male_casualsuit05 c0 + c3 extended to knee length!)
    v0_coat, n_coat = g.add_mhclo_part(
        "lab_coat", fit, "clothes/male_casualsuit05/male_casualsuit05", comp_indices=[0, 3],
        post_vert_fn=_extend_lab_coat_skirt(fit), normal_push=0.0038, min_body_clear=0.0115, area_weight=2.0,
    )

    # 3. 3D Tailored Coat Pockets, Brushed-Steel Pen, Buttons & TIST/Pioneer Mars Bio Chest Patch!
    coat_pts = np.array(g.verts[v0_coat:v0_coat + n_coat])

    def coat_surface(x_q, y_q, front_push=0.0045):
        cand = coat_pts[(coat_pts[:, 2] < -0.01) & (np.abs(coat_pts[:, 0] - x_q) < 0.032) & (np.abs(coat_pts[:, 1] - y_q) < 0.032)]
        if len(cand) >= 3:
            d2 = (cand[:, 0] - x_q) ** 2 + (cand[:, 1] - y_q) ** 2
            ii = np.argpartition(d2, min(3, len(cand) - 1))[:4]
            z_s = float(np.min(cand[ii, 2])) - front_push
        else:
            hit, _, _, _ = fit.body_bvh_g.find_nearest(Vector((x_q, y_q, -0.25)))
            z_s = float(hit.z) - 0.018 - front_push
        return np.array([x_q, y_q, z_s], dtype=np.float64)

    # Left breast pocket + subtle embroidered botanical chest patch + lab pen!
    us_p = np.linspace(-0.038, 0.038, 5)
    vs_p = np.linspace(-0.046, 0.046, 5)
    pocket_l = [[coat_surface(-0.080 + u, 1.132 + v, 0.0045 if (0 < r < 4 and 0 < c < 4) else 0.0010)
                 for c, u in enumerate(us_p)] for r, v in enumerate(vs_p)]
    g.add_grid("lab_coat_pocket", pocket_l, fit, bind="spine_03", reverse=True, area_weight=0.14)

    pc = coat_surface(-0.084, 1.132, 0.0068)
    pr = 0.020
    n_seg = 16
    rim_in = S3.circle(pc + Z * 0.0022, X * pr, Y * pr, n_seg)
    rim_out = S3.circle(pc, X * pr, Y * pr, n_seg)
    g.add_grid("bio_patch", [rim_in, rim_out], fit, bind="spine_03", wrap=True, caps=True, area_weight=0.22)

    pen_top = coat_surface(-0.052, 1.186, 0.0065)
    pen_bot = coat_surface(-0.056, 1.142, 0.0055)
    ax_p = unit(pen_top - pen_bot)
    u_p, v_p = S3.frame(ax_p)
    pen_rows = [S3.circle(pen_bot + (pen_top - pen_bot) * t, u_p * 0.0036, v_p * 0.0036, 8) for t in (0.0, 0.75, 1.0)]
    g.add_grid("pen_metal", pen_rows, fit, bind="spine_03", wrap=True, caps=True, area_weight=0.04)

    for sign in (-1.0, 1.0):
        us_h = np.linspace(-0.048, 0.048, 5)
        vs_h = np.linspace(-0.056, 0.056, 5)
        hp = [[coat_surface(sign * 0.106 + u, 0.820 + v, 0.0032 if (0 < r < 4 and 0 < c < 4) else 0.0006)
               for c, u in enumerate(us_h)] for r, v in enumerate(vs_h)]
        g.add_grid("lab_coat_pocket", hp, fit, bind="pelvis", reverse=True, area_weight=0.16)

    for by in (1.08, 0.99, 0.90):
        bp = coat_surface(0.044, by, 0.0052)
        g.add_disk("coat_button", bp, -Z, 0.0065, 0.0028, fit, bind="spine_02" if by > 0.95 else "pelvis", n=10, area_weight=0.03)

    g.pack_and_build(fit, smooth_arms=True, smooth_skirt_y=(0.48, 0.86), strip_arms=False)
    return g


def build_outfit_work_bottom(fit):
    """Outfit 1 Bottom: Tailored Charcoal Bio-ECLSS Lab Trousers (ZERO arm weights!)."""
    g = GarmentBuilder("Outfit_Work_Bottom")

    def tailor_pants(pts, ws, faces, uvs):
        pts = pts.copy()
        hem = np.clip((0.18 - pts[:, 1]) / 0.12, 0.0, 1.0)
        pts[:, 0] += 0.04 * hem * np.sign(pts[:, 0])
        pts[:, 1] = np.maximum(pts[:, 1], 0.072)
        return pts, ws, faces, uvs

    g.add_mhclo_part(
        "trousers", fit, "clothes/male_casualsuit04/male_casualsuit04", comp_indices=[0],
        post_vert_fn=tailor_pants, normal_push=0.0020, min_body_clear=0.0045, area_weight=1.1,
    )
    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_outfit_casual_top(fit):
    """Outfit 2 Top: Cozy Oatmeal-Cream Textured Knit Sweater + Ribbed Crewneck Collar."""
    g = GarmentBuilder("Outfit_Casual_Top")

    def soften_sweater(pts, ws, faces, uvs):
        pts = pts.copy()
        for i in range(len(pts)):
            px, py, pz = pts[i]
            if py < 0.94 and abs(px) < 0.22:
                t_hem = smoothstep_f(0.94, 0.86, py)
                pts[i, 1] -= 0.025 * t_hem
                pts[i, 0] *= (1.0 + 0.035 * t_hem)
                pts[i, 2] += (-0.006 if pz < -0.02 else 0.005) * t_hem
            if abs(px) > 0.20:
                pts[i, 1] -= 0.002
        return pts, ws, faces, uvs

    g.add_mhclo_part(
        "knit_sweater", fit, "clothes/female_elegantsuit01/female_elegantsuit01", comp_indices=[0],
        post_vert_fn=soften_sweater, normal_push=0.0055, min_body_clear=0.0085, area_weight=1.6,
    )

    neck_c = fit.bones["neck_01"] + np.array([0.0, -0.044, -0.014])
    n_c = 28
    th = np.linspace(0.0, TAU, n_c, endpoint=False)
    collar_rows = []
    for dy, dr_x, dr_z, dip in ((-0.055, 0.088, 0.082, 0.026), (-0.024, 0.081, 0.075, 0.018), (-0.004, 0.074, 0.068, 0.010), (0.014, 0.066, 0.062, 0.006), (0.018, 0.057, 0.055, 0.004)):
        ring = np.column_stack([
            neck_c[0] + dr_x * np.sin(th),
            np.full(n_c, neck_c[1] + dy) - dip * np.maximum(0.0, np.cos(th)),
            neck_c[2] - dr_z * np.cos(th),
        ])
        collar_rows.append(ring)
    g.add_grid("knit_rib", collar_rows, fit, bind=[("spine_03", 0.74), ("neck_01", 0.26)], wrap=True, reverse=True, area_weight=0.24)

    g.pack_and_build(fit, smooth_arms=True, strip_arms=False)
    return g


def build_outfit_casual_bottom(fit):
    """Outfit 2 Bottom: Dark Indigo-Slate Hab Trousers (ZERO arm weights!)."""
    g = GarmentBuilder("Outfit_Casual_Bottom")

    def tailor_hab_pants(pts, ws, faces, uvs):
        pts = pts.copy()
        pts[:, 1] = np.maximum(pts[:, 1], 0.065)
        return pts, ws, faces, uvs

    g.add_mhclo_part(
        "indigo_trousers", fit, "clothes/male_casualsuit04/male_casualsuit04", comp_indices=[0],
        post_vert_fn=tailor_hab_pants, normal_push=0.0022, min_body_clear=0.0045, area_weight=1.1,
    )
    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_outfit_gym_top(fit):
    """Outfit 3 Top: Sage-Green Breathable Short-Sleeve Athletic Tee."""
    g = GarmentBuilder("Outfit_Gym_Top")
    g.add_mhclo_part(
        "gym_tee", fit, "clothes/female_casualsuit01/female_casualsuit01", comp_indices=[0],
        normal_push=0.0038, min_body_clear=0.0072, area_weight=1.3,
    )
    g.pack_and_build(fit, smooth_arms=True, strip_arms=False)
    return g


def build_outfit_gym_bottom(fit):
    """Outfit 3 Bottom: Charcoal-Black High-Waisted Athletic Leggings (ZERO arm weights!)."""
    g = GarmentBuilder("Outfit_Gym_Bottom")
    g.add_mhclo_part(
        "gym_leggings", fit, "clothes/female_sportsuit01/female_sportsuit01", comp_indices=[1],
        normal_push=0.0036, min_body_clear=0.0058, area_weight=1.1,
    )
    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_outfit_sleep_top(fit):
    """Outfit 4 Top: Soft Indigo-Dyed Japanese Relaxed Pajama Top + Cream V-Collar Piping."""
    g = GarmentBuilder("Outfit_Sleep_Top")

    def relax_pajama_top(pts, ws, faces, uvs):
        pts = pts.copy()
        for i in range(len(pts)):
            px, py, pz = pts[i]
            if py < 0.98 and abs(px) < 0.22:
                t_hem = smoothstep_f(0.98, 0.86, py)
                pts[i, 1] -= 0.038 * t_hem
                pts[i, 0] *= (1.0 + 0.075 * t_hem)
                pts[i, 2] += (-0.009 if pz < -0.02 else 0.009) * t_hem
        return pts, ws, faces, uvs

    v0_ptop, n_ptop = g.add_mhclo_part(
        "pajama_top", fit, "clothes/female_elegantsuit01/female_elegantsuit01", comp_indices=[0],
        post_vert_fn=relax_pajama_top, normal_push=0.0058, min_body_clear=0.0090, area_weight=1.6,
    )

    ptop_pts = np.array(g.verts[v0_ptop:v0_ptop + n_ptop])
    def ptop_surf(x_q, y_q, push=0.0030):
        cand = ptop_pts[(ptop_pts[:, 2] < -0.01) & (np.abs(ptop_pts[:, 0] - x_q) < 0.032) & (np.abs(ptop_pts[:, 1] - y_q) < 0.032)]
        if len(cand) >= 2:
            z_s = float(np.min(cand[:, 2])) - push
        else:
            hit, _, _, _ = fit.body_bvh_g.find_nearest(Vector((x_q, y_q, -0.25)))
            z_s = float(hit.z) - 0.014 - push
        return np.array([x_q, y_q, z_s], dtype=np.float64)

    for side_s in (-1.0, 1.0):
        trim_rows = []
        for w_off in (-0.0065, 0.0065):
            row = []
            for t in np.linspace(0.0, 1.0, 9):
                xq = side_s * (0.062 * (1.0 - t) + 0.006) + side_s * w_off
                yq = 1.325 - 0.135 * t
                row.append(ptop_surf(xq, yq, push=0.0032))
            trim_rows.append(row)
        g.add_grid("pajama_piping", trim_rows, fit, bind="spine_03", reverse=(side_s < 0), area_weight=0.08)

    g.pack_and_build(fit, smooth_arms=True, strip_arms=False)
    return g


def build_outfit_sleep_bottom(fit):
    """Outfit 4 Bottom: Soft Indigo-Dyed Japanese Relaxed Pajama Pants (ZERO arm weights!)."""
    g = GarmentBuilder("Outfit_Sleep_Bottom")

    def relax_pajama_pants(pts, ws, faces, uvs):
        pts = pts.copy()
        for i in range(len(pts)):
            px, py, pz = pts[i]
            if py < 0.76:
                side = 1.0 if px >= 0 else -1.0
                leg_cx = side * float(np.interp(py, [0.06, 0.46, 0.76], [0.168, 0.136, 0.100]))
                leg_cz = float(np.interp(py, [0.06, 0.46, 0.76], [-0.032, -0.050, -0.022]))
                pts[i, 0] = leg_cx + (px - leg_cx) * 1.14
                pts[i, 2] = leg_cz + (pz - leg_cz) * 1.14
            pts[i, 1] = max(pts[i, 1], 0.072)
        return pts, ws, faces, uvs

    g.add_mhclo_part(
        "pajama_pants", fit, "clothes/male_casualsuit04/male_casualsuit04", comp_indices=[0],
        post_vert_fn=relax_pajama_pants, normal_push=0.0028, min_body_clear=0.0055, area_weight=1.1,
    )
    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_outfit_underwear(fit):
    """
    Modesty Garment (100% PG-13 / Tasteful): Fitted matte dove-gray/sage cotton athletic strapless
    sports bandeau + modest high-waisted cotton briefs, tightly conformed (+2.4 mm over rendered
    recessed `skin_body`, strictly tucked underneath ALL `_Top`/`_Bottom` garments with zero
    poke-through, bare shoulders/neck/collarbones visible above the opaque shower door!).
    """
    g = GarmentBuilder("Outfit_Underwear")

    # 1. Fitted Strapless Matte Dove-Sage Athletic Sports Bandeau (y ~ 1.032..1.215, bare shoulders & collarbones!)
    torso_ids = [vi for vi in sorted(fit.body) if fit.weights[vi] and fit.weights[vi][0][0] in {"spine_01", "spine_02", "spine_03", "pelvis"}]
    tpts = fit.skin_body[torso_ids]

    def chest_cz(y):
        band = tpts[np.abs(tpts[:, 1] - y) < 0.035]
        return float(0.5 * (band[:, 2].min() + band[:, 2].max())) if len(band) >= 6 else -0.040

    n_rows = 14
    n_ang = 44
    thetas = np.linspace(0.0, TAU, n_ang, endpoint=False)
    band_rows = []
    for j in range(n_rows):
        fy = j / float(n_rows - 1)
        row = []
        for th in thetas:
            c_th, s_th = math.cos(th), math.sin(th)
            # Subtle sweetheart dip center sternum, smooth dip under armpits -> bare collarbones/shoulders!
            y_top = 1.214 - 0.011 * (max(0.0, c_th) ** 2) - 0.016 * (s_th * s_th)
            y_bot = 1.032 - 0.004 * max(0.0, c_th)
            y = y_bot + fy * (y_top - y_bot)
            cz = chest_cz(y)
            center = np.array([0.0, y, cz], dtype=np.float64)
            dir_out = np.array([s_th, 0.0, -c_th], dtype=np.float64)
            outer = center + dir_out * 0.34
            hit, nrm, _, _ = fit.torso_recessed_bvh_g.ray_cast(Vector(outer), Vector(-dir_out), 0.34)
            if hit is None:
                hit, nrm, _, _ = fit.torso_recessed_bvh_g.find_nearest(Vector(center + dir_out * 0.14))
            p_sk = np.array(hit, dtype=np.float64)
            n_sk = unit(np.array(nrm, dtype=np.float64))
            if np.dot(n_sk, dir_out) < 0.0:
                n_sk = -n_sk
            # Clean +5.8 mm clearance over front bust apex (zero pinhole specks, still >= 2.6 mm INSIDE all outer tops!)
            front_w = max(0.0, c_th) ** 1.4
            is_trim = (fy < 0.14) or (fy > 0.88)
            off = 0.0038 + 0.0022 * front_w + (0.0005 if is_trim else 0.0)
            row.append(p_sk + n_sk * off)
        band_rows.append(row)

    band_arr = np.array(band_rows, dtype=np.float64)
    # Gentle smoothing BEFORE strict clearance enforcement -> ZERO bust apex pinhole specks!
    for _ in range(2):
        band_arr = 0.60 * band_arr + 0.20 * (np.roll(band_arr, 1, axis=1) + np.roll(band_arr, -1, axis=1))
    for j in range(n_rows):
        for i in range(n_ang):
            p = band_arr[j, i]
            hit, nrm, _, _ = fit.body_recessed_bvh_g.find_nearest(Vector(p))
            pn, nn = np.array(hit), unit(np.array(nrm))
            min_cl = 0.0056 if p[2] < -0.055 else 0.0040
            if np.dot(p - pn, nn) < min_cl:
                band_arr[j, i] = pn + nn * (min_cl + 0.0003)

    # Subtle tucked top & bottom lip rings (gives clean 2 mm cotton fabric edge!)
    bot_in = band_arr[0].copy()
    top_in = band_arr[-1].copy()
    for i, th in enumerate(thetas):
        d_in = np.array([math.sin(th), 0.0, -math.cos(th)])
        bot_in[i] = band_arr[0, i] - d_in * 0.0020 + np.array([0.0, 0.002, 0.0])
        top_in[i] = band_arr[-1, i] - d_in * 0.0020 - np.array([0.0, 0.002, 0.0])
    full_band = np.concatenate([bot_in[None, :, :], band_arr, top_in[None, :, :]], axis=0)
    g.add_grid("underwear_top", full_band, fit, bind=None, wrap=True, reverse=False, area_weight=1.0)

    # 2. Modest High-Waisted Matte Dove-Sage Cotton Athletic Boyshort Briefs (clean horizontal edge loop, ZERO jags!)
    def keep_brief_faces(poly, raw_v, _uvs):
        # Cut cleanly along natural horizontal ring of female_sportsuit01 around mid-upper thigh (y >= 0.700)!
        return all(raw_v[vi, 1] >= 0.692 for vi, _ in poly)

    def shape_briefs(pts, ws, faces, uvs):
        pts = pts.copy()
        ecount = defaultdict(int)
        nbrs = defaultdict(set)
        for poly in faces:
            m = len(poly)
            for k in range(m):
                a, b = poly[k][0], poly[(k + 1) % m][0]
                ecount[(min(a, b), max(a, b))] += 1
                nbrs[a].add(b)
                nbrs[b].add(a)
        bverts = {v for (a, b), c in ecount.items() if c == 1 for v in (a, b)}

        # Level both the high-waisted top waistband (y = 0.930) AND the bottom boyshort leg hems (y = 0.704)!
        for vi in range(len(pts)):
            py = pts[vi, 1]
            if py > 0.928:
                pts[vi, 1] = 0.928
            elif vi in bverts and py < 0.78:
                pts[vi, 1] = 0.704
        for _ in range(3):
            pts_n = pts.copy()
            for vi in bverts:
                if pts[vi, 1] < 0.78:
                    bn = [u for u in nbrs[vi] if u in bverts and pts[u, 1] < 0.78]
                    if len(bn) >= 2:
                        pts_n[vi, 1] = 0.5 * pts[vi, 1] + 0.25 * (pts[bn[0], 1] + pts[bn[1], 1])
            pts = pts_n

        # Conform cleanly to rendered recessed `skin_body` at +4.0 mm (ZERO skin grazing, still >= 4.5 mm inside trousers!)
        for vi in range(len(pts)):
            p = pts[vi]
            hit, nrm, _, _ = fit.body_recessed_bvh_g.find_nearest(Vector(p))
            pn, nn = np.array(hit, dtype=np.float64), unit(np.array(nrm, dtype=np.float64))
            signed = float(np.dot(p - pn, nn))
            in_gusset = (abs(p[0]) < 0.038) and (p[1] < 0.750)
            target_off = 0.0044 if p[1] > 0.900 else 0.0039
            if signed < target_off:
                pts[vi] = pn + nn * target_off
            elif not in_gusset and signed > target_off + 0.0014:
                pts[vi] = pn + nn * (target_off + 0.0005)
        return pts, ws, faces, uvs

    g.add_mhclo_part(
        "underwear_briefs", fit, "clothes/female_sportsuit01/female_sportsuit01", comp_indices=[1],
        face_filter=keep_brief_faces, post_vert_fn=shape_briefs,
        normal_push=0.0, min_body_clear=0.0, area_weight=1.1,
    )
    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_outfit_toilet_pants_down(fit):
    """
    Sculpted Bunched/Gathered Folded Trousers Resting Cleanly Around Lower Shins/Ankles
    (y in [0.105, 0.330] m), skinned STRICTLY to `calf_l` / `calf_r`, with neutral mid-gray
    tintable cotton-twill albedo + wrinkled fabric normal so Godot tints it cleanly at runtime!
    """
    g = GarmentBuilder("Outfit_Toilet_PantsDown")
    bpts = fit.skin_ref[sorted(fit.body)]

    ys = np.linspace(0.105, 0.328, 15)
    n_ang = 26
    thetas = np.linspace(0.0, TAU, n_ang, endpoint=False)

    leg_centers = {}
    leg_radii = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        shin_pts = bpts[(bpts[:, 0] * sign > 0.04) & (bpts[:, 1] >= 0.08) & (bpts[:, 1] <= 0.38)]
        ctrs = []
        rads = np.zeros((len(ys), n_ang), dtype=np.float64)
        for j, y in enumerate(ys):
            band = shin_pts[np.abs(shin_pts[:, 1] - y) < 0.025]
            if len(band) < 6:
                band = shin_pts[np.abs(shin_pts[:, 1] - y) < 0.050]
            cx = float(0.5 * (band[:, 0].min() + band[:, 0].max()))
            cz = float(0.5 * (band[:, 2].min() + band[:, 2].max()))
            ctrs.append((cx, cz))
            dx = band[:, 0] - cx
            dz = -(band[:, 2] - cz)
            ba = np.arctan2(dx, dz)
            br = np.hypot(dx, dz)
            for i, th in enumerate(thetas):
                th_w = ((th + math.pi) % TAU) - math.pi
                da = np.abs(((ba - th_w + math.pi) % TAU) - math.pi)
                near = br[da < 0.36]
                rads[j, i] = float(np.percentile(near, 96)) if len(near) >= 2 else 0.045
        leg_centers[side] = ctrs
        leg_radii[side] = rads

        # Build thick sculpted accordion-bunched pant leg around this shin!
        outer_rows = []
        for j, y in enumerate(ys):
            fy = j / float(len(ys) - 1)
            cx, cz = ctrs[j]
            row = []
            # 4 realistic slumped horizontal accordion folds + heavier pooled ankle drape + folded waistband cuff!
            fold_wave = 0.0110 * (0.5 + 0.5 * math.sin(fy * 4.0 * TAU - 0.6 + (0.35 if sign > 0 else 0.0)))
            pool_slump = 0.0110 * math.exp(-(((fy - 0.30) / 0.28) ** 2))
            top_roll = 0.0090 * smoothstep_f(0.76, 0.96, fy)
            for i, th in enumerate(thetas):
                wrinkle = (
                    0.0036 * math.sin(th * 3.0 + fy * 7.5 + sign * 0.5)
                    + 0.0022 * math.cos(th * 5.0 - fy * 6.0)
                )
                r = rads[j, i] + 0.0115 + fold_wave + pool_slump + top_roll + wrinkle
                px = cx + r * math.sin(th)
                if px * sign < 0.012:
                    px = sign * 0.012
                pz = cz - r * math.cos(th)
                py = y + 0.003 * math.sin(th * 2.0 + fy * 4.0) * (1.0 - abs(2.0 * fy - 1.0))
                p = np.array([px, py, pz], dtype=np.float64)
                hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(p))
                pn, nn = np.array(hit), unit(np.array(nrm))
                if np.dot(p - pn, nn) < 0.008:
                    p = pn + nn * 0.008
                row.append(p)
            outer_rows.append(row)

        bot_in = np.array(outer_rows[0]).copy()
        top_in = np.array(outer_rows[-1]).copy()
        for i in range(n_ang):
            cx0, cz0 = ctrs[0]
            d0 = unit(np.array([bot_in[i, 0] - cx0, 0.0, bot_in[i, 2] - cz0]))
            bot_in[i] = bot_in[i] - d0 * 0.006 + np.array([0.0, 0.006, 0.0])
            cx1, cz1 = ctrs[-1]
            d1 = unit(np.array([top_in[i, 0] - cx1, 0.0, top_in[i, 2] - cz1]))
            top_in[i] = top_in[i] - d1 * 0.011 - np.array([0.0, 0.012, 0.0])
        full_leg = [bot_in] + outer_rows + [top_in]
        g.add_grid("toilet_pants_leg", full_leg, fit, bind=f"calf_{side}", wrap=True, reverse=False, area_weight=1.1)

    # Slumped Folded Waistband & Crotch Panel Connecting TOP of Both Bunched Legs (y ~ 0.195..0.335 m)!
    # Deep natural U-drape with matching horizontal fabric folds so both legs read as ONE lowered garment!
    n_u = 15
    n_v = 20
    us = np.linspace(-1.0, 1.0, n_u)
    vs = np.linspace(0.0, TAU, n_v, endpoint=False)
    cx_l_top, cz_l_top = leg_centers["l"][-2]
    cx_r_top, cz_r_top = leg_centers["r"][-2]
    cz_mid = 0.5 * (cz_l_top + cz_r_top)

    bridge_rows = []
    for u in us:
        x_cur = 0.5 * (cx_l_top + cx_r_top) + u * (0.5 * (cx_r_top - cx_l_top) - 0.002)
        mid_w = 1.0 - u * u
        # Top waistband edge connects cleanly into the top of both leg stacks (0.330) and drapes softly down in center!
        y_top = 0.330 - 0.032 * (mid_w ** 1.2)
        y_bot = 0.205 - 0.036 * (mid_w ** 1.1)
        y_center = 0.5 * (y_top + y_bot)
        half_h = 0.5 * (y_top - y_bot)
        half_d = 0.068 - 0.014 * mid_w
        row = []
        for phi in vs:
            c_p, s_p = math.cos(phi), math.sin(phi)
            # Horizontal slumped trouser ripples across front & back matching the accordion legs!
            py = y_center + half_h * c_p
            ripple = 0.0075 * math.sin(py * 92.0 + u * 2.2) * abs(s_p)
            band_roll = 0.006 * max(0.0, c_p) ** 2  # Soft rolled upper waistband lip
            pz = cz_mid - (half_d + ripple + band_roll) * s_p
            pz += (0.009 * mid_w) * (1.0 if s_p > 0 else -1.0)
            p = np.array([x_cur, py, pz], dtype=np.float64)
            hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(p))
            pn, nn = np.array(hit), unit(np.array(nrm))
            if np.dot(p - pn, nn) < 0.007:
                p = pn + nn * 0.007
            row.append(p)
        bridge_rows.append(row)

    v0_br = len(g.verts)
    g.add_grid("toilet_pants_bridge", bridge_rows, fit, bind="calf_l", wrap=True, reverse=True, area_weight=0.9)
    # Assign clean smooth calf_l <-> calf_r blend strictly across X (ZERO other bones!)
    for vi in range(v0_br, len(g.verts)):
        px = g.verts[vi][0]
        wr = smoothstep_f(-0.075, 0.075, px)
        wl = 1.0 - wr
        row_w = []
        if wl > 0.01:
            row_w.append(("calf_l", float(wl)))
        if wr > 0.01:
            row_w.append(("calf_r", float(wr)))
        tot = sum(w for _, w in row_w)
        g.weights[vi] = [(b, w / tot) for b, w in row_w]

    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_outfit_shower(fit):
    """
    Outfit 5: Clean, modesty-respectful wrapped waffle-cotton ivory/sage spa bath towel/wrap
    (chest-to-mid-thigh secure wrap, overlapped front tuck fold, woven sage border stripes,
    bare shoulders/arms/lower-legs/feet — ZERO skin poke-through!).
    """
    g = GarmentBuilder("Outfit_Shower")
    # Sample exact horizontal radial profile of Keiko's un-recessed body from mid-thigh (0.615m) to upper chest (1.235m)!
    ys = np.linspace(0.615, 1.235, 22)
    n_ang = 44
    # Wrap starts slightly past front-left (theta = -0.35 rad) and wraps 360 + 38 deg overlap around torso!
    # Angle theta=0 is front (-Z), +pi/2 is right (+X), +-pi is back (+Z), -pi/2 is left (-X).
    thetas = np.linspace(-0.28, TAU + 0.36, n_ang)

    # First measure exact un-recessed radial distance at each (y, theta) using body BVH (excluding arms!)
    # Centerline axis of torso/pelvis at each height y
    def center_z_at(y):
        return float(np.interp(y, [0.60, 0.78, 0.96, 1.14, 1.24], [-0.045, -0.022, -0.028, -0.045, -0.032]))

    # STRICTLY filter to torso/pelvis/thigh vertices via bone weights -> ZERO arms/wrists ever pollute towel silhouette!
    torso_bones = {"pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r"}
    torso_ids = [vi for vi in sorted(fit.body) if fit.weights[vi][0][0] in torso_bones]
    bpts = fit.skin_ref[torso_ids]
    rad_grid = np.zeros((len(ys), n_ang), dtype=np.float64)
    for j, y in enumerate(ys):
        cz = center_z_at(y)
        band = bpts[np.abs(bpts[:, 1] - y) < 0.026]
        if len(band) < 10:
            band = bpts[np.abs(bpts[:, 1] - y) < 0.050]
        dx = band[:, 0]
        dz = -(band[:, 2] - cz)  # +dz = forward (-Z)
        b_ang = np.arctan2(dx, dz)
        b_rad = np.hypot(dx, dz)

        for i, th in enumerate(thetas):
            th_w = ((th + math.pi) % TAU) - math.pi
            da = np.abs(((b_ang - th_w + math.pi) % TAU) - math.pi)
            near = b_rad[da < 0.28]
            r_skin = float(np.percentile(near, 96)) if len(near) >= 3 else 0.135
            rad_grid[j, i] = min(r_skin, 0.195)

    # Smooth vertically & azimuthally so towel drapes cleanly like soft thick waffle cotton!
    for _ in range(4):
        rad_grid[:, 1:-1] = 0.5 * rad_grid[:, 1:-1] + 0.25 * (rad_grid[:, :-2] + rad_grid[:, 2:])
    for _ in range(7):
        rad_grid[1:-1, :] = 0.5 * rad_grid[1:-1, :] + 0.25 * (rad_grid[:-2, :] + rad_grid[2:, :])
    # Ensure monotonic plush wrap drape over waist/hips (soft hourglass towel contour, zero boxy ledges!)
    for i in range(n_ang):
        r_col = rad_grid[:, i]
        r_hip = float(np.max(r_col[3:10]))
        for j, y in enumerate(ys):
            if y < 0.82:
                r_col[j] = max(r_col[j], r_hip * (0.95 + 0.04 * (0.82 - y) / 0.205))
            elif y < 1.08:
                r_col[j] = max(r_col[j], 0.88 * r_hip)
        rad_grid[:, i] = r_col
    for _ in range(4):
        rad_grid[1:-1, :] = 0.5 * rad_grid[1:-1, :] + 0.25 * (rad_grid[:-2, :] + rad_grid[2:, :])

    # Build towel wrap rows with realistic spiral overlap thickness (+6 mm outer overlap flap!) + top/bottom turned hems!
    outer_rows = []
    for j, y in enumerate(ys):
        cz = center_z_at(y)
        row = []
        frac_y = j / float(len(ys) - 1)
        for i, th in enumerate(thetas):
            frac_wrap = i / float(n_ang - 1)
            # Outer overlapped flap spirals gently outward by +7 mm over the under-layer on front chest/thigh!
            overlap_step = 0.0085 * smoothstep_f(0.74, 0.96, frac_wrap)
            # Elastic top band hugs chest snugly; hem flares subtly with soft vertical towel flutes
            band_hug = -0.0035 * smoothstep_f(0.88, 1.0, frac_y)
            flute = 0.0038 * (1.0 - frac_y) * math.sin(th * 8.0 + 0.6)
            r = rad_grid[j, i] + 0.0115 + overlap_step + band_hug + flute
            px = r * math.sin(th)
            pz = cz - r * math.cos(th)
            # Subtle natural fold dip on top tuck corner
            py = y - 0.005 * smoothstep_f(0.85, 1.0, frac_wrap) * smoothstep_f(0.75, 1.0, frac_y)
            p = np.array([px, py, pz], dtype=np.float64)
            # Guarantee strict clearance outside un-recessed body!
            hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(p))
            p_near, n_near = np.array(hit), unit(np.array(nrm))
            if np.dot(p - p_near, n_near) < 0.0065:
                p = p_near + n_near * 0.0065
            row.append(p)
        outer_rows.append(row)

    # Add rolled top hem (2 rings tucked inward toward skin -> solid plush 6mm towel edge!) & bottom turned hem!
    top_row = np.array(outer_rows[-1])
    top_in = top_row.copy()
    for i in range(n_ang):
        d_in = unit(np.array([top_row[i, 0], 0.0, top_row[i, 2] - center_z_at(ys[-1])]))
        top_in[i] = top_row[i] - d_in * 0.0065 - np.array([0.0, 0.004, 0.0])

    bot_row = np.array(outer_rows[0])
    bot_in = bot_row.copy()
    for i in range(n_ang):
        d_in = unit(np.array([bot_row[i, 0], 0.0, bot_row[i, 2] - center_z_at(ys[0])]))
        bot_in[i] = bot_row[i] - d_in * 0.0065 + np.array([0.0, 0.006, 0.0])

    full_rows = [bot_in] + outer_rows + [top_in]
    g.add_grid("waffle_towel", full_rows, fit, bind=None, wrap=False, reverse=False, area_weight=2.4)

    # Close the front vertical overlap edge thickness cleanly so front tuck looks 6 mm thick plush terry!
    edge_out = np.array([row[-1] for row in outer_rows])
    edge_in = edge_out.copy()
    for j in range(len(outer_rows)):
        d_in = unit(np.array([edge_out[j, 0], 0.0, edge_out[j, 2] - center_z_at(ys[j])]))
        edge_in[j] = edge_out[j] - d_in * 0.0070
    g.add_grid("waffle_towel_edge", [edge_out, edge_in], fit, bind=None, wrap=False, reverse=False, area_weight=0.14)

    g.pack_and_build(fit, smooth_arms=False, smooth_skirt_y=(0.56, 0.90), strip_arms=True)
    return g


# ---------------------------------------------------------------------------
# 6. Four Footwear Meshes (Ground-Flushed at y = 0.000 m, Zero Toe Poke-Through!)
# ---------------------------------------------------------------------------
def _fit_shoes_grounded(fit, name, mh_path, kind_shoe, kind_sock, keep_socks=True,
                        sole_lift=0.0, instep_expand=0.0030):
    g = GarmentBuilder(name)

    def ground_shoe(pts, ws, faces, uvs):
        pts = pts.copy()
        # Shift so absolute sole bottom sits strictly flush at y = 0.0000 m!
        min_y = float(pts[:, 1].min())
        pts[:, 1] -= min_y
        # Gently expand upper/toebox outward around foot centerline so bare toes/heel NEVER clip!
        for side_s in (-1.0, 1.0):
            m = pts[:, 0] * side_s > 0.0
            if not np.any(m):
                continue
            sub = pts[m]
            cx = float(np.median(sub[:, 0]))
            cz = float(np.median(sub[:, 2]))
            upper = smoothstep(0.014, 0.045, sub[:, 1])
            dx = sub[:, 0] - cx
            dz = sub[:, 2] - cz
            rad = np.maximum(np.hypot(dx, dz), 1e-4)
            sub[:, 0] += (dx / rad) * instep_expand * upper
            sub[:, 2] += (dz / rad) * instep_expand * upper
            sub[:, 1] += sole_lift * upper
            pts[m] = sub
        # Keep sole strictly at y >= 0.000 m
        pts[:, 1] = np.maximum(pts[:, 1], 0.0)
        return pts, ws, faces, uvs

    g.add_mhclo_part(kind_shoe, fit, mh_path, comp_indices=[0, 1], post_vert_fn=ground_shoe, min_body_clear=0.0, area_weight=1.4)
    if keep_socks:
        # Trim socks cleanly to low-cut ankle socks (y <= 0.095 m) so they NEVER poke through leggings or trousers!
        def low_sock_post(pts, ws, faces, uvs):
            pts = pts.copy()
            pts[:, 1] = np.minimum(pts[:, 1], 0.096)
            return pts, ws, faces, uvs
        g.add_mhclo_part(kind_sock, fit, mh_path, comp_indices=[2, 3], post_vert_fn=low_sock_post, normal_push=0.0018, min_body_clear=0.0022, area_weight=0.4)
    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_shoes_casual_slippers(fit):
    """Outfit_Shoes_Casual: Soft Sage-Linen Japanese Indoor Slippers (surippa, closed-toe, cushioned felt sole at y=0.000)."""
    g = GarmentBuilder("Outfit_Shoes_Casual")
    bpts = fit.skin_ref[sorted(fit.body)]

    for side, sign in (("l", -1.0), ("r", 1.0)):
        foot_pts = bpts[(bpts[:, 0] * sign > 0.04) & (bpts[:, 1] < 0.085)]
        x_lo, x_hi = float(foot_pts[:, 0].min()), float(foot_pts[:, 0].max())
        z_toe, z_heel = float(foot_pts[:, 2].min()), float(foot_pts[:, 2].max())
        cx = 0.5 * (x_lo + x_hi)
        half_w = 0.5 * (x_hi - x_lo) + 0.0075
        toe_z = z_toe - 0.011
        heel_z = z_heel + 0.009
        mid_z = 0.5 * (toe_z + heel_z)
        half_l = 0.5 * (heel_z - toe_z)

        n_ring = 24
        th = np.linspace(0.0, TAU, n_ring, endpoint=False)

        def sole_ring(y, w_sc=1.0, l_sc=1.0):
            c, s = np.cos(th), np.sin(th)
            # Soft rounded Japanese house slipper outline (slightly broader toe, gently tapered heel)
            rx = half_w * w_sc * (0.94 - 0.10 * s)
            px = cx + rx * np.sign(c) * (np.abs(c) ** 0.78)
            pz = mid_z + half_l * l_sc * np.sign(s) * (np.abs(s) ** 0.80)
            return np.column_stack([px, np.full(n_ring, y), pz])

        bind_f = f"foot_{side}"
        # Cushioned dark-slate felt sole (strictly flush at y = 0.000 m!)
        sole = [sole_ring(0.000, 0.98, 0.98), sole_ring(0.004, 1.02, 1.02), sole_ring(0.013, 1.01, 1.01), sole_ring(0.015, 0.96, 0.96)]
        g.add_grid("slipper_sole", sole, fit, bind=bind_f, wrap=True, reverse=True, caps=True, area_weight=0.6)

        # Cozy closed-toe sage-linen upper cradling front 62% of foot + soft low heel lip!
        upper_rows = []
        for frac, y_h, w_sc, l_sc in (
            (0.0, 0.013, 1.00, 1.00),
            (0.28, 0.032, 0.98, 0.96),
            (0.58, 0.050, 0.90, 0.88),
            (0.86, 0.056, 0.72, 0.72),
            (1.00, 0.053, 0.52, 0.56),
        ):
            r_pts = sole_ring(y_h, w_sc, l_sc)
            # Dip back heel half cleanly down to a low step-in slipper collar (y ~ 0.022) while keeping front toe dome enclosed!
            s_back = smoothstep(-0.10, 0.35, np.sin(th))
            r_pts[:, 1] = r_pts[:, 1] * (1.0 - s_back) + (0.014 + 0.012 * (1.0 - frac * 0.4)) * s_back
            # Push instep gently above bare foot so toes never poke through
            for k in range(n_ring):
                if r_pts[k, 2] < mid_z + 0.01:
                    r_pts[k, 1] = max(r_pts[k, 1], 0.015 + 0.044 * frac * (1.0 - 0.3 * s_back[k]))
            upper_rows.append(r_pts)
        g.add_grid("slipper_linen", upper_rows, fit, bind=bind_f, wrap=True, reverse=True, caps=True, area_weight=1.0)

    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


def build_shoes_sleep_socks(fit):
    """Outfit_Shoes_Sleep: Warm Cream Knit Sleep Socks (smooth cozy rounded-toe sock silhouette, flush at y=0.000 m!)."""
    g = GarmentBuilder("Outfit_Shoes_Sleep")
    bpts = fit.skin_ref[sorted(fit.body)]

    for side, sign in (("l", -1.0), ("r", 1.0)):
        fpts = bpts[(bpts[:, 0] * sign > 0.04) & (bpts[:, 1] < 0.165)]
        foot_lo = fpts[fpts[:, 1] < 0.085]
        x_lo, x_hi = float(foot_lo[:, 0].min()), float(foot_lo[:, 0].max())
        z_toe, z_heel = float(foot_lo[:, 2].min()), float(foot_lo[:, 2].max())
        cx = 0.5 * (x_lo + x_hi)
        hw = 0.5 * (x_hi - x_lo) + 0.0045
        tz = z_toe - 0.006
        hz = z_heel + 0.005
        mz = 0.5 * (tz + hz)
        hl = 0.5 * (hz - tz)

        n_ring = 20
        th = np.linspace(0.0, TAU, n_ring, endpoint=False)
        c, s = np.cos(th), np.sin(th)

        def sock_foot_ring(y, w_sc, l_sc, z_shift=0.0):
            rx = hw * w_sc * (0.94 - 0.12 * s)
            px = cx + rx * np.sign(c) * (np.abs(c) ** 0.82)
            pz = mz + z_shift + hl * l_sc * np.sign(s) * (np.abs(s) ** 0.84)
            return np.column_stack([px, np.full(n_ring, y), pz])

        ankle = fit.bones[f"foot_{side}"]
        def ankle_ring(y, rad_x, rad_z):
            return np.column_stack([
                ankle[0] + rad_x * c,
                np.full(n_ring, y),
                ankle[2] - 0.004 + rad_z * s,
            ])

        rows = [
            sock_foot_ring(0.000, 0.88, 0.90),
            sock_foot_ring(0.008, 1.00, 1.00),
            sock_foot_ring(0.026, 1.02, 1.01),
            sock_foot_ring(0.048, 0.96, 0.92, 0.012),
            sock_foot_ring(0.068, 0.88, 0.72, 0.036),
            ankle_ring(0.092, 0.044, 0.050),
            ankle_ring(0.125, 0.043, 0.046),
            ankle_ring(0.158, 0.046, 0.048),
            ankle_ring(0.162, 0.040, 0.042),
        ]
        # Ensure every upper/ankle point cleanly clears bare foot skin by >= 3.5 mm!
        for ri in range(1, len(rows)):
            for ki in range(n_ring):
                p = rows[ri][ki]
                hit, nrm, _, _ = fit.body_bvh_g.find_nearest(Vector(p))
                p_n, n_n = np.array(hit), unit(np.array(nrm))
                if np.dot(p - p_n, n_n) < 0.0038:
                    rows[ri][ki] = p_n + n_n * 0.0038
                rows[ri][ki][1] = max(rows[ri][ki][1], 0.0)
        g.add_grid("sleep_socks", rows, fit, bind=None, wrap=True, reverse=True, caps=True, area_weight=1.2)

    g.pack_and_build(fit, smooth_arms=False, strip_arms=True)
    return g


# ---------------------------------------------------------------------------
# 7. Outfit PBR Surface Synthesis (AmbientCG CC0 Scans + Cycles AO + Sculpted Normals!)
# ---------------------------------------------------------------------------
OUTFIT_SWATCHES = {
    # Outfit_Work
    "lab_coat":        ("3E6B56", 0.86, 0.0, "Fabric036"),  # Botanical emerald-sage Bio-ECLSS twill
    "lab_coat_pocket": ("38634E", 0.87, 0.0, "Fabric036"),
    "bio_patch":       ("264B3A", 0.85, 0.0, "Fabric036"),  # Custom botanical emblem rendered on island!
    "pen_metal":       ("B4BCC2", 0.26, 0.86),
    "coat_button":     ("2E3330", 0.44, 0.0),
    "cream_top":       ("EAE3D5", 0.89, 0.0, "Fabric036"),  # Soft warm cream crewneck
    "trousers":        ("34383E", 0.88, 0.0, "Fabric066"),  # Tailored charcoal lab trousers
    # Outfit_Casual
    "knit_sweater":    ("DDD2BE", 0.91, 0.0, "Fabric061"),  # Cozy oatmeal-cream chunky knit!
    "knit_rib":        ("D3C7B2", 0.92, 0.0, "Fabric061"),
    "indigo_trousers": ("2D3849", 0.89, 0.0, "Fabric066"),  # Dark indigo-slate hab trousers
    # Outfit_Gym
    "gym_tee":         ("587E68", 0.82, 0.0, "Fabric020"),  # Breathable sage-green athletic tee
    "gym_leggings":    ("23262A", 0.80, 0.0, "Fabric020"),  # Matte charcoal-black athletic leggings
    # Outfit_Sleep
    "pajama_top":      ("314663", 0.90, 0.0, "Fabric066"),  # Soft indigo-dyed Japanese cotton
    "pajama_pants":    ("2B3E59", 0.90, 0.0, "Fabric066"),
    "pajama_piping":   ("DFD8C8", 0.86, 0.0, "Fabric036"),  # Subtle sashiko-cream piping
    # Outfit_Shower
    "waffle_towel":        ("EDE9DE", 0.93, 0.0, "Fabric030"),  # Warm ivory/sage waffle-cotton spa wrap
    "waffle_towel_edge":   ("E5E0D4", 0.93, 0.0, "Fabric030"),
    # Modesty & Toilet Garments
    "underwear_top":       ("8A9690", 0.86, 0.0, "Fabric020"),  # Clean matte dove-gray/sage athletic cotton bandeau
    "underwear_briefs":    ("85918B", 0.86, 0.0, "Fabric020"),  # Modest high-waisted matte dove-sage cotton briefs
    "toilet_pants_leg":    ("BCC1C8", 0.88, 0.0, "Fabric066"),  # Neutral mid-light gray tintable cotton-twill folds
    "toilet_pants_bridge": ("B7BCC3", 0.89, 0.0, "Fabric066"),
    # Footwear
    "lab_shoe":        ("CFD3D4", 0.68, 0.0, "Leather026"),  # Clean pale-gray slip-on lab shoes
    "lab_sock":        ("D9DDD9", 0.90, 0.0, "Fabric036"),
    "slipper_linen":   ("7C9382", 0.90, 0.0, "Fabric030"),   # Soft sage-linen indoor slippers
    "slipper_sole":    ("363A3C", 0.88, 0.0),
    "gym_shoe":        ("EAECEB", 0.64, 0.0, "Fabric020"),   # Crisp white/sage cross-training sneakers
    "gym_sock":        ("E6EAE7", 0.88, 0.0, "Fabric036"),
    "sleep_socks":     ("E6DEC8", 0.92, 0.0, "Fabric061"),   # Warm cream knit sleep socks!
}


def paint_bio_patch(albedo_patch, normal_patch):
    """Embroider a subtle TIST / Pioneer Mars Bio botanical sprout badge onto the chest patch island."""
    h, w = albedo_patch.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    x = (xx - 0.5 * w) / (0.46 * w)
    y = (0.5 * h - yy) / (0.46 * h)
    r = np.hypot(x, y)
    th = np.arctan2(y, x)

    ring_outer = np.clip((0.055 - np.abs(r - 0.84)) * 36.0, 0.0, 1.0)
    ring_inner = np.clip((0.025 - np.abs(r - 0.68)) * 45.0, 0.0, 1.0)
    # Stylized botanical leaf/sprout silhouette in center
    stem = np.clip((0.040 - np.abs(x)) * 40.0, 0.0, 1.0) * (y > -0.45) * (y < 0.35)
    leaf_l = (((x + 0.22) / 0.24) ** 2 + ((y - 0.14 + 0.35 * (x + 0.22)) / 0.14) ** 2) < 1.0
    leaf_r = (((x - 0.22) / 0.24) ** 2 + ((y - 0.18 - 0.35 * (x - 0.22)) / 0.14) ** 2) < 1.0
    sprout = np.clip(stem + leaf_l.astype(np.float32) + leaf_r.astype(np.float32), 0.0, 1.0)

    base = rgb("264B3A")
    gold = rgb("C8B27A")
    sage_hi = rgb("9CC2A4")
    out = np.empty_like(albedo_patch)
    out[:] = base
    out += ring_outer[:, :, None] * (gold - out) * 0.90
    out += ring_inner[:, :, None] * (sage_hi - out) * 0.65
    out += sprout[:, :, None] * (sage_hi - out) * 0.92
    stitch = 0.94 + 0.06 * np.sin(th * 48.0)
    albedo_patch[:] = np.clip(out * stitch[:, :, None], 0.0, 1.0)
    relief = (ring_outer * 0.8 + sprout * 0.9 + ring_inner * 0.4) * stitch
    nh, nw = normal_patch.shape[:2]
    relief_n = P.resize_bilinear(relief, nh, nw)
    normal_patch[:] = P.blend_normals_udn_01(normal_patch, P.height_to_normal_01(relief_n, 1.6), 0.55)


def paint_waffle_towel(albedo_patch, normal_patch):
    """Procedural plush Japanese Imabari waffle-cotton weave + subtle sage border stripes near top & bottom hems."""
    h, w = albedo_patch.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    u = xx / float(w)
    v = 1.0 - yy / float(h)  # 0 = bottom hem, 1 = top hem

    # Crisp waffle grid cells (rectangular recessed honeycomb pockets!)
    wx = np.abs(np.sin(u * math.pi * 88.0))
    wy = np.abs(np.sin(v * math.pi * 64.0))
    waffle = np.clip((wx ** 0.55) * (wy ** 0.55), 0.0, 1.0)
    ridge = 1.0 - (1.0 - wx) * (1.0 - wy)
    h_waffle = 0.65 * waffle + 0.35 * ridge

    # Subtle woven sage-green spa border bands near top (v in 0.89..0.93) and bottom (v in 0.07..0.11)!
    stripe_top = smoothstep(0.885, 0.893, v) * (1.0 - smoothstep(0.925, 0.933, v))
    stripe_bot = smoothstep(0.072, 0.080, v) * (1.0 - smoothstep(0.112, 0.120, v))
    stripe_thin = (
        smoothstep(0.865, 0.870, v) * (1.0 - smoothstep(0.876, 0.881, v))
        + smoothstep(0.126, 0.131, v) * (1.0 - smoothstep(0.137, 0.142, v))
    )
    sage_stripe = np.clip(stripe_top + stripe_bot + 0.85 * stripe_thin, 0.0, 1.0)

    albedo_patch[:] = albedo_patch * (0.90 + 0.12 * h_waffle)[:, :, None]
    albedo_patch[:] = albedo_patch * (1.0 - sage_stripe[:, :, None]) + (rgb("6D8C78") * (0.92 + 0.10 * h_waffle)[:, :, None]) * sage_stripe[:, :, None]
    nh, nw = normal_patch.shape[:2]
    h_waffle_n = P.resize_bilinear(h_waffle, nh, nw)
    normal_patch[:] = P.blend_normals_udn_01(normal_patch, P.height_to_normal_01(h_waffle_n, 2.8), 0.78)


def paint_shoe_details(kind, albedo_patch, normal_patch):
    """Add crisp outsole contrast + sage athletic stripe on gym sneakers / subtle dark non-slip sole on lab shoes."""
    h, w = albedo_patch.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    # In MakeHuman shoes04 / shoes05 UV, upper-left (yy < 0.34*h) maps to sole & welt!
    m_sole = (yy < h * 0.34).astype(np.float32)
    m_sole = P.box_blur_2d(m_sole, 2, passes=1)
    if kind == "lab_shoe":
        sole_col = rgb("6C7375")
        albedo_patch[:] = albedo_patch * (1.0 - m_sole[:, :, None]) + sole_col[None, None, :] * m_sole[:, :, None]
    elif kind == "gym_shoe":
        sole_col = rgb("D8DDD9")
        # Sage-green accent heel/midfoot stripe on cross-training sneakers!
        stripe = np.exp(-(((yy - h * 0.56) / (h * 0.055)) ** 2)) * (xx > w * 0.25) * (xx < w * 0.85)
        albedo_patch[:] = albedo_patch * (1.0 - m_sole[:, :, None]) + sole_col[None, None, :] * m_sole[:, :, None]
        albedo_patch[:] = albedo_patch * (1.0 - 0.82 * stripe[:, :, None]) + rgb("527D65")[None, None, :] * (0.82 * stripe[:, :, None])


def sculpt_garment_fn(fit, name):
    pel_z = float(fit.bones["pelvis"][1])
    kn_z = float(fit.bones["calf_l"][1])
    el_z = float(fit.bones["lowerarm_r"][1])
    el_x = abs(float(fit.bones["lowerarm_r"][0]))

    def apply(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrm = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrm.ravel())
        x, y_fwd, z_up = co.T
        ax = np.abs(x)
        disp = np.zeros(n, dtype=np.float32)

        # Sleeve elbow compression folds (for long-sleeve garments)
        if name in ("Outfit_Work_Top", "Outfit_Casual_Top", "Outfit_Sleep_Top"):
            el_env = np.exp(-0.5 * (((ax - el_x) / 0.085) ** 2 + ((z_up - el_z) / 0.075) ** 2))
            disp += 0.0014 * el_env * np.sin((ax - el_x) * 68.0 + y_fwd * 28.0)

        # Waist / torso gentle fabric tension & drape
        if name not in ("Outfit_Underwear", "Outfit_Toilet_PantsDown"):
            waist_env = np.exp(-0.5 * (((z_up - (pel_z + 0.14)) / 0.095) ** 2)) * (ax < 0.22)
            disp += 0.0011 * waist_env * np.sin(z_up * 72.0 + x * 24.0 + y_fwd * 18.0)

        # Lower coat/towel vertical gravity flutes
        if name in ("Outfit_Work_Top", "Outfit_Shower"):
            ang = np.arctan2(y_fwd, x)
            hem_env = np.clip((pel_z + 0.04 - z_up) / 0.14, 0.0, 1.0) * np.clip((z_up - (kn_z + 0.02)) / 0.08, 0.0, 1.0)
            disp += 0.0018 * hem_env * (0.6 * np.sin(ang * 9.0) + 0.4 * np.cos(ang * 14.0))

        # Knee & ankle trouser drape creases
        if name in ("Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom"):
            kn_env = np.exp(-0.5 * (((z_up - kn_z) / 0.085) ** 2)) * (ax < 0.22)
            disp += 0.0015 * kn_env * np.sin(z_up * 78.0 + y_fwd * 22.0)

        # Deep slumped accordion wrinkle creases on lowered toilet trousers!
        if name == "Outfit_Toilet_PantsDown":
            disp += 0.0020 * np.sin(z_up * 115.0 + x * 18.0 + y_fwd * 24.0)

        co += nrm * np.clip(disp, -0.0022, 0.0022)[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return apply


def bake_garment_textures(g, scans, ao_1k=None, nrm_baked=None, is_shoe=False):
    if is_shoe:
        alb_size, nrm_size, orm_size = 512, 256, 256
    elif g.name in ("Outfit_Work_Top", "Outfit_Casual_Top", "Outfit_Shower"):
        alb_size, nrm_size, orm_size = 1024, 512, 384
    elif g.name in ("Outfit_Gym_Top", "Outfit_Sleep_Top"):
        alb_size, nrm_size, orm_size = 768, 512, 256
    elif g.name in ("Outfit_Underwear", "Outfit_Toilet_PantsDown"):
        alb_size, nrm_size, orm_size = 512, 384, 256
    else:
        # Bottom trousers/leggings/pajama pants
        alb_size, nrm_size, orm_size = 768, 384, 256

    alb = np.full((alb_size, alb_size, 3), 0.5, dtype=np.float32)
    detail = np.empty((nrm_size, nrm_size, 3), dtype=np.float32)
    detail[:] = (0.5, 0.5, 1.0)
    orm = np.zeros((orm_size, orm_size, 3), dtype=np.float32)
    orm[:, :, 0] = 1.0 if ao_1k is None else np.clip(P.resize_bilinear(ao_1k, orm_size, orm_size), 0.22, 1.0)

    # Precompute scan tiles per unique substrate used in this garment
    used_kinds = sorted({r[0] for r in g.rects})
    for kind in used_kinds:
        hex_c, rough_v, met_v, *src = OUTFIT_SWATCHES[kind]
        base_rgb = rgb(hex_c)
        if src:
            lum, nrm_s, r_var, occ_s = scans[src[0]]
            reps = SCAN_REPEATS[src[0]]
            t_lum = tile_scan(lum, alb_size, reps)
            t_nrm = tile_scan(nrm_s, nrm_size, reps)
            t_rvar = tile_scan(r_var, orm_size, reps)
            t_occ = tile_scan(occ_s, orm_size, reps)

        for label, rx, ry, rw, rh in g.rects:
            if label != kind:
                continue
            # Convert 1024-grid bottom-left rect to top-down slices at each resolution
            def rect_slice(res):
                s = res / 1024.0
                y0 = max(0, int(round((1024 - ry - rh) * s)))
                y1 = min(res, int(round((1024 - ry) * s)))
                x0 = max(0, int(round(rx * s)))
                x1 = min(res, int(round((rx + rw) * s)))
                return np.s_[y0:y1, x0:x1]

            sa, sn, so = rect_slice(alb_size), rect_slice(nrm_size), rect_slice(orm_size)
            alb[sa] = base_rgb
            orm[so][:, :, 1] = rough_v
            orm[so][:, :, 2] = met_v
            if src:
                alb[sa] *= (1.0 + 0.65 * (t_lum[sa] - 1.0))[:, :, None]
                detail[sn] = t_nrm[sn]
                orm[so][:, :, 1] = np.clip(orm[so][:, :, 1] + np.clip(t_rvar[so] * 0.45, -0.06, 0.06), 0.15, 0.98)
                orm[so][:, :, 0] *= (0.65 + 0.35 * t_occ[so])
            if kind == "bio_patch":
                paint_bio_patch(alb[sa], detail[sn])
            elif kind == "waffle_towel":
                paint_waffle_towel(alb[sa], detail[sn])
            elif kind in ("lab_shoe", "gym_shoe"):
                paint_shoe_details(kind, alb[sa], detail[sn])

    if ao_1k is not None:
        ao_alb = np.clip(P.resize_bilinear(ao_1k, alb_size, alb_size), 0.24, 1.0)
        alb *= (0.78 + 0.22 * ao_alb)[:, :, None]

    if nrm_baked is not None:
        nb = P.resize_bilinear(nrm_baked, nrm_size, nrm_size)
        nb[nb[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
        detail = P.blend_normals_udn_01(nb, detail, 0.80)

    apply_pbr_maps(g.obj, np.clip(alb, 0.0, 1.0), detail, orm, rough=0.86, normal_strength=0.84, double_sided=True, jpeg_quality=90)


# ---------------------------------------------------------------------------
# 8. Animations (Retarget Mixamo 53-bone Clips or Clean Procedural Fallback!)
# ---------------------------------------------------------------------------
def author_keiko_animations(fit, ref_shoes):
    files = S3.mixamo_files()
    motion = S3.sample_motion(files, fit)
    # Build exact 6-point sole samples at y = 0.000 m for Keiko's foot bones
    pts = np.array(ref_shoes.verts, dtype=np.float64)
    fk = P.SkeletonFK(fit.order, fit.parents, fit.bones, fit.skin_ref, pts, ref_shoes.weights)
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

    # Keep only the 5 core clips (downsampled smoothly at 24/30fps -> compact GLB!)
    for name, (fallback_dur, is_looping, _) in S3.CLIPS.items():
        action = bpy.data.actions.new(name)
        anim.action = action
        prev = {}
        heights = []
        if name in motion:
            m = motion[name]
            # Subsample every 2nd frame on very long clips (> 150 frames) to keep GLB compact while silky smooth!
            step = 2 if len(m["frames_rot"]) > 150 else 1
            idxs = list(range(0, len(m["frames_rot"]), step))
            if idxs[-1] != len(m["frames_rot"]) - 1:
                idxs.append(len(m["frames_rot"]) - 1)
            for out_fi, src_i in enumerate(idxs):
                rot = m["frames_rot"][src_i]
                delta = m["deltas"][src_i].copy()
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (fk.sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in fk.sole_samples
                )
                delta[1] -= min_sole
                heights.append(0.0)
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
        print(f"  [NLA] {name:16s} embedded cleanly")

    # Reset armature cleanly to REST for QA & clean rest-pose export
    arm.data.pose_position = "REST"
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    scene.frame_set(1)


# ---------------------------------------------------------------------------
# 9. ultra_config.json Writer (Compatible with Wave 2 NpcUltraMaterials!)
# ---------------------------------------------------------------------------
def write_ultra_config():
    KEIKO_TEX_DIR.mkdir(parents=True, exist_ok=True)
    cfg = {
        "schema_version": 2,
        "character_id": "keiko_takahashi",
        "display_name": "Dr. Keiko Takahashi",
        "height_m": TARGET_HEIGHT,
        "texture_dir": "res://assets/npc/textures/keiko",
        "shared_hair_atlas_dir": "res://assets/npc/textures/harlan_v2",
        "shared_micro_normal": "res://assets/npc/textures/harlan_v2/skin_micro_normal.png",
        "skin_mask": "res://assets/npc/textures/keiko/skin_mask.png",
        "sclera_normal": "res://assets/npc/textures/keiko/sclera_normal.png",
        "skin": {
            "normal_strength": 0.86,
            "micro_tile": 32.0,
            "micro_strength": 0.42,
            "sss_scale": 0.58,
            "sss_screen_strength": 0.09,
            "dual_spec_scale": 0.50,
            "peach_fuzz_strength": 0.038,
            "sss_scatter_tint": [0.92, 0.34, 0.17],
            "ao_strength": 0.44,
        },
        "eyes": {
            "iris_center_a": [0.7063, 0.2957],
            "iris_center_b": [0.2933, 0.7015],
            "iris_radius_uv": 0.121,
            "parallax_depth": 0.022,
            "caustic_strength": 0.48,
            "cornea_roughness": 0.018,
            "sclera_roughness": 0.085,
            "iris_brightness": 1.04,
        },
        "eye_wetness": {
            "caruncle_color": [0.60, 0.27, 0.25],
            "meniscus_alpha": 0.15,
        },
        "scalp_cap": {
            "scalp_dark_color": [0.018, 0.015, 0.014],
            "scalp_silver_tint": [0.048, 0.044, 0.042],
            "max_opacity": 0.92,
            "micro_grain_strength": 0.10,
        },
        "hair_core": {
            "color_dark": [0.018, 0.015, 0.014],
            "color_mid": [0.044, 0.034, 0.028],
            "color_pewter": [0.135, 0.125, 0.118],
            "color_silver": [0.380, 0.365, 0.350],
            "silver_scale": 0.04,
            "alpha_scissor": 0.24,
            "alpha_aa_edge": 0.24,
            "normal_strength": 0.72,
            "root_occlusion": 0.72,
            "ao_strength": 0.46,
            "spec_power_primary": 108.0,
            "spec_power_secondary": 32.0,
            "spec_intensity_primary": 0.135,
            "spec_intensity_secondary": 0.145,
            "rim_scatter": 0.048,
            "max_spec_clamp": 0.26,
            "shadow_transmission": 0.38,
        },
        "hair_fringe": {
            "color_dark": [0.018, 0.015, 0.014],
            "color_mid": [0.044, 0.034, 0.028],
            "color_pewter": [0.135, 0.125, 0.118],
            "color_silver": [0.380, 0.365, 0.350],
            "silver_scale": 0.04,
            "opacity_scale": 0.96,
            "alpha_gamma": 0.88,
            "normal_strength": 0.68,
            "root_occlusion": 0.74,
            "ao_strength": 0.42,
            "spec_power_primary": 104.0,
            "spec_power_secondary": 30.0,
            "spec_intensity_primary": 0.120,
            "spec_intensity_secondary": 0.130,
            "rim_scatter": 0.052,
            "max_spec_clamp": 0.24,
            "shadow_transmission": 0.40,
        },
        "eyebrows": {
            "color_dark": [0.022, 0.018, 0.016],
            "color_mid": [0.052, 0.042, 0.035],
            "color_pewter": [0.120, 0.110, 0.102],
            "color_silver": [0.320, 0.305, 0.290],
            "silver_scale": 0.02,
            "opacity_scale": 1.04,
            "alpha_gamma": 0.84,
            "spec_intensity_primary": 0.055,
            "spec_intensity_secondary": 0.075,
            "rim_scatter": 0.020,
        },
        "eyelashes": {
            "color_dark": [0.015, 0.013, 0.012],
            "color_mid": [0.030, 0.025, 0.022],
            "silver_scale": 0.0,
            "opacity_scale": 1.22,
            "alpha_gamma": 0.78,
            "spec_intensity_primary": 0.040,
            "spec_intensity_secondary": 0.050,
            "rim_scatter": 0.012,
        },
        "outfits": {
            "work": {
                "top": "Outfit_Work_Top",
                "bottom": "Outfit_Work_Bottom",
                "shoes": "Outfit_Shoes_Work",
            },
            "casual": {
                "top": "Outfit_Casual_Top",
                "bottom": "Outfit_Casual_Bottom",
                "shoes": "Outfit_Shoes_Casual",
            },
            "gym": {
                "top": "Outfit_Gym_Top",
                "bottom": "Outfit_Gym_Bottom",
                "shoes": "Outfit_Shoes_Gym",
            },
            "sleep": {
                "top": "Outfit_Sleep_Top",
                "bottom": "Outfit_Sleep_Bottom",
                "shoes": "Outfit_Shoes_Sleep",
            },
            "shower": {
                "shower": "Outfit_Shower",
            },
            "underwear": "Outfit_Underwear",
            "toilet_pants_down": "Outfit_Toilet_PantsDown",
        },
        "garment_pant_tint": {
            "work":   [0.24, 0.26, 0.29],
            "casual": [0.21, 0.26, 0.34],
            "gym":    [0.16, 0.18, 0.20],
            "sleep":  [0.20, 0.29, 0.42],
        },
        "default_outfit": "work",
    }
    cfg_path = KEIKO_TEX_DIR / "ultra_config.json"
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"[Config] Wrote {cfg_path}")


# ---------------------------------------------------------------------------
# 10. Cycles Studio QA Renders (4-Panel Split/Modesty/Toilet Sheet + Legacy Outfits!)
# ---------------------------------------------------------------------------
OUTFIT_GROUPS = {
    "work":        {"Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"},
    "casual":      {"Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"},
    "gym":         {"Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"},
    "sleep":       {"Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"},
    "shower":      {"Outfit_Shower"},
    "underwear":   {"Outfit_Underwear"},
    "toilet_down": {"Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Casual"},
    "mid_change":  {"Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"},
}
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


def set_active_outfit(outfit_key):
    active = OUTFIT_GROUPS[outfit_key] if isinstance(outfit_key, str) else set(outfit_key)
    for nm in ALL_OUTFIT_MESHES:
        o = bpy.data.objects.get(nm)
        if o is not None:
            vis = nm in active
            o.hide_render = not vis
            o.hide_viewport = not vis


def render_qa_suite(fit):
    ACTION_QA_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 32
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.25

    world = bpy.data.worlds.new("QAStudioWorld")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree
    wn.nodes.clear()
    wout = wn.nodes.new("ShaderNodeOutputWorld")
    bg = wn.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.16, 0.17, 0.19, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    wn.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    created = []
    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        created.append(lo)

    add_area("QA_Key",  (1.15, 1.65, 2.05), (0.0, 0.0, 1.25), 115.0, 1.35, (1.0, 0.96, 0.92))
    add_area("QA_Fill", (-1.45, 1.35, 1.50), (0.0, 0.0, 1.15), 55.0, 1.80, (0.90, 0.94, 1.0))
    add_area("QA_Rim",  (-0.55, -1.65, 1.95), (0.0, 0.0, 1.35), 75.0, 1.20, (0.95, 0.97, 1.0))

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    created.append(cam_o)

    def aim_cam(loc, target, lens=85.0):
        cam_d.lens = lens
        cam_o.location = loc
        cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def render_to_arr(w, h, out_path=None):
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.resolution_percentage = 100
        tmp_p = str(out_path) if out_path else str(ACTION_QA_DIR / "_tmp_qa.png")
        scene.render.filepath = tmp_p
        scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp_p, check_existing=False)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        if out_path is None:
            try:
                os.remove(tmp_p)
            except OSError:
                pass
        return arr

    fit.arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Wave 1 Mandatory 4-Panel Modesty & Split Garment QA Contact Sheet (Row 1 = Front, Row 2 = 3/4 Back!)
    # (1) Mid-change (Outfit_Casual_Top + Outfit_Work_Bottom), (2) Outfit_Underwear,
    # (3) Outfit_Underwear + Outfit_Toilet_PantsDown, (4) Work full-body!
    panels = [
        {"Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"},
        {"Outfit_Underwear"},
        {"Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Casual"},
        {"Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"},
    ]
    front_tiles, back_tiles = [], []
    for pset in panels:
        set_active_outfit(pset)
        aim_cam((0.0, 2.75, 0.86), (0.0, 0.0, 0.82), lens=55.0)
        front_tiles.append(render_to_arr(480, 780))
        aim_cam((-1.45, -2.35, 0.92), (0.0, 0.0, 0.82), lens=55.0)
        back_tiles.append(render_to_arr(480, 780))

    qa_sheet = np.concatenate([
        np.concatenate(front_tiles, axis=1),
        np.concatenate(back_tiles, axis=1),
    ], axis=0)
    save_png_td(ACTION_QA_DIR / "keiko_modesty_and_split_qa.png", qa_sheet, is_data=False)

    for obj in created:
        bpy.data.objects.remove(obj, do_unlink=True)
    scene.world = None
    bpy.data.worlds.remove(world)
    for nm in ALL_OUTFIT_MESHES:
        o = bpy.data.objects.get(nm)
        if o is not None:
            o.hide_render = False
            o.hide_viewport = False
    print(f"[QA Renders] Saved 4-panel front+back sheet to {ACTION_QA_DIR / 'keiko_modesty_and_split_qa.png'}")


# ---------------------------------------------------------------------------
# 11. Verification & Master Build Entrypoint
# ---------------------------------------------------------------------------
def verify_keiko_glb(path: Path, fit):
    with path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON" and length == path.stat().st_size
        doc = json.loads(f.read(size))
        bsz, bkind = struct.unpack("<I4s", f.read(8))
        assert bkind == b"BIN\x00"
        blob = f.read(bsz)

    nodes = doc["nodes"]
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    joint_names = [j["name"] for j in joints]
    assert len(joints) == 53, f"Expected 53 bones, got {len(joints)}"
    assert set(joint_names) == set(fit.order), "Joint name mismatch"
    for j in joints:
        if np.linalg.norm(j.get("rotation", [0, 0, 0, 1])[:3]) > 0.0001:
            raise ValueError(f"Non-identity rest rotation on {j['name']}")

    arm_joint_ids = {idx for idx, nm in enumerate(joint_names) if nm in ARM_BONES}
    calf_joint_ids = {idx for idx, nm in enumerate(joint_names) if nm in ("calf_l", "calf_r")}

    def read_acc(acc_idx):
        acc = doc["accessors"][acc_idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        comp = {5121: np.uint8, 5123: np.uint16, 5126: np.float32}[acc["componentType"]]
        n_comp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
        return np.frombuffer(blob, dtype=comp, count=acc["count"] * n_comp, offset=off).reshape(acc["count"], n_comp)

    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    tri_by_mesh = {}
    for nm, m in meshes.items():
        tri_by_mesh[nm] = sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"])

    core_meshes = {"Body", "Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"}
    missing = (core_meshes | ALL_OUTFIT_MESHES) - set(meshes.keys())
    assert not missing, f"Missing meshes in GLB: {missing}"

    core_tris = sum(tri_by_mesh[m] for m in core_meshes)
    print("\n=== Keiko Takahashi GLB Verification ===")
    for nm in sorted(tri_by_mesh):
        print(f"  {nm:26s}: {tri_by_mesh[nm]:6d} tris")

    # Binary GLB skin-weight audit: ZERO stray arm weights on ANY lower-body/shoe/underwear/shower/toilet mesh!
    for nm in sorted(LOWER_BODY_NO_ARM_MESHES):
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
            assert non_calf == 0, f"Outfit_Toilet_PantsDown must skin strictly to calf_l/calf_r, found {non_calf} other influences!"
    print("  [Weights OK] 0 stray arm-bone weights across all 11 lower-body/shoe/modesty meshes; Toilet_PantsDown 100% calf_l/calf_r!")

    max_active = 0
    for okey, oset in OUTFIT_GROUPS.items():
        active_tris = core_tris + sum(tri_by_mesh[m] for m in oset)
        max_active = max(max_active, active_tris)
        print(f"  [Active State '{okey:11s}'] {active_tris:6d} tris (budget <= 48,000)")
        assert active_tris <= 48000, f"State '{okey}' exceeded 48,000 tris: {active_tris}"

    for req_hair in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        pr = meshes[req_hair]["primitives"][0]
        attrs = set(pr["attributes"].keys())
        assert "COLOR_0" in attrs, f"Missing COLOR_0 on {req_hair}"
        assert "COLOR_1" not in attrs, f"Unexpected duplicate COLOR_1 on {req_hair} (breaks Godot COLOR_0 shader!)"
        assert "TANGENT" in attrs, f"Missing TANGENT on {req_hair}"
        acc_c0 = doc["accessors"][pr["attributes"]["COLOR_0"]]
        assert acc_c0["type"] == "VEC4" and acc_c0["componentType"] in (5123, 5126), (
            f"Bad COLOR_0 accessor on {req_hair}: {acc_c0['type']} comp={acc_c0['componentType']}"
        )

    assert meshes["Body"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["Eyelashes"].get("extras", {}).get("targetNames") == ["eyes_closed"]
    assert meshes["EyeWetness"].get("extras", {}).get("targetNames") == ["eyes_closed"]

    mb = path.stat().st_size / (1024.0 * 1024.0)
    print(f"[GLB OK] {path.name}: {mb:.2f} MB (<= 13.5 MB) | 53 bones | max_active={max_active:,} tris | clips={sorted(a['name'] for a in doc.get('animations', []))}")
    assert mb <= 13.5, f"GLB exceeded 13.5 MB budget: {mb:.2f} MB"


def build_keiko_takahashi():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    KEIKO_TEX_DIR.mkdir(parents=True, exist_ok=True)
    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)

    print("=== Building Dr. Keiko Takahashi (1.620 m, 53-bone, Split Top/Bottom + Modesty/Toilet Garments) ===")
    scans = {k: load_pbr_scan(k) for k in SCAN_REPEATS}

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        fit = KeikoFit(assets)

        # 1. Full Anatomical Body (clean quads -> preserves exact Basis, eyes_closed, smile_warm blendshapes!)
        body_obj, _ = P.create_blender_mesh_obj(
            "Body", fit.skin_body, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)], ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        body_obj.active_shape_key_index = 0
        if body_obj.data.shape_keys:
            for kb in body_obj.data.shape_keys.key_blocks:
                kb.value = 0.0

        # 2. Eyes & EyeWetness
        eyes_obj = build_keiko_eyes(fit)
        build_keiko_eye_wetness(fit)

        # 3. 5-Layer BVH-Conformed Sleek Japanese Bob Hair Groom
        hair_objs = build_keiko_hair_groom(body_obj, eyes_obj, fit.arm)

        # 4. Bake Body Cycles AO (using Body + HairCore as occluders) + High-to-Low Normal!
        body_occluders = [body_obj, eyes_obj, hair_objs["HairCore"]]
        ao_body_1k = P.bake_cycles_ao(body_obj, body_occluders, size=1024, samples=36, fixed_samples=True)
        ao_body = P.resize_bilinear(ao_body_1k, 2048, 2048)
        nrm_body = P.bake_cycles_high_to_low_normal(
            body_obj, sculpt_keiko_body_fn(fit), size=2048, subsurf_levels=2, cage_extrusion=0.004
        )
        bake_keiko_skin_maps(fit, body_obj, ao_body, nrm_body)

        # 5. Build All Split Rigged Top/Bottom Outfits + Shower + Underwear + Toilet_PantsDown + 4 Footwear!
        g_work_top    = build_outfit_work_top(fit)
        g_work_bot    = build_outfit_work_bottom(fit)
        g_casual_top  = build_outfit_casual_top(fit)
        g_casual_bot  = build_outfit_casual_bottom(fit)
        g_gym_top     = build_outfit_gym_top(fit)
        g_gym_bot     = build_outfit_gym_bottom(fit)
        g_sleep_top   = build_outfit_sleep_top(fit)
        g_sleep_bot   = build_outfit_sleep_bottom(fit)
        g_shower      = build_outfit_shower(fit)
        g_underwear   = build_outfit_underwear(fit)
        g_toilet_down = build_outfit_toilet_pants_down(fit)

        g_sh_work   = _fit_shoes_grounded(fit, "Outfit_Shoes_Work", "clothes/shoes04/shoes04", "lab_shoe", "lab_sock", keep_socks=True)
        g_sh_casual = build_shoes_casual_slippers(fit)
        g_sh_gym    = _fit_shoes_grounded(fit, "Outfit_Shoes_Gym", "clothes/shoes05/shoes05", "gym_shoe", "gym_sock", keep_socks=True)
        g_sh_sleep  = build_shoes_sleep_socks(fit)

        # 6. Bake per-outfit Cycles AO (isolated cleanly per outfit set!) & Sculpted Normals!
        outfit_sets = [
            (g_work_top,    g_work_bot,    g_sh_work),
            (g_casual_top,  g_casual_bot,  g_sh_casual),
            (g_gym_top,     g_gym_bot,     g_sh_gym),
            (g_sleep_top,   g_sleep_bot,   g_sh_sleep),
            (g_shower,      None,          None),
            (g_underwear,   None,          None),
            (g_toilet_down, None,          g_sh_casual),
        ]
        for g_a, g_b, g_shoe in outfit_sets:
            occ = [body_obj, hair_objs["HairCore"], g_a.obj]
            if g_b is not None:
                occ.append(g_b.obj)
            if g_shoe is not None:
                occ.append(g_shoe.obj)

            for g_cloth in (g_a, g_b):
                if g_cloth is None:
                    continue
                ao_sz = 512 if g_cloth.name in ("Outfit_Underwear", "Outfit_Toilet_PantsDown") else 768
                ao_c = P.bake_cycles_ao(g_cloth.obj, occ, size=ao_sz, samples=24, fixed_samples=True)
                nrm_c = None
                if g_cloth.name != "Outfit_Underwear":
                    nrm_c = P.bake_cycles_high_to_low_normal(
                        g_cloth.obj, sculpt_garment_fn(fit, g_cloth.name), size=ao_sz, subsurf_levels=1, cage_extrusion=0.003
                    )
                bake_garment_textures(g_cloth, scans, ao_1k=ao_c, nrm_baked=nrm_c, is_shoe=False)

            if g_shoe is not None and g_a is not g_toilet_down:
                ao_s = P.bake_cycles_ao(g_shoe.obj, occ, size=512, samples=20, fixed_samples=True)
                bake_garment_textures(g_shoe, scans, ao_1k=ao_s, nrm_baked=None, is_shoe=True)

    # 7. Verify exact dimensions (feet flush at y = 0.000 m, crown at ~1.620 m)
    all_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    min_z = min(v.co.z for o in all_meshes for v in o.data.vertices)
    max_z = max(v.co.z for o in all_meshes for v in o.data.vertices)
    print(f"[Dimensions] height_z=[{min_z:.4f}, {max_z:.4f}] m (target 0.0000..{TARGET_HEIGHT:.4f})")

    # 8. Write ultra_config.json
    write_ultra_config()

    # 9. Render High-Res Cycles QA Portraits & Full-Body 5-Outfit Contact Sheet!
    render_qa_suite(fit)

    # 10. Swap Hair Materials to Clean glTF-Native Direct COLOR_0 Export, Embed Animations & Export Compact GLB!
    swap_hair_materials_for_gltf_export(hair_objs)
    author_keiko_animations(fit, g_sh_work)
    fit.arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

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
    verify_keiko_glb(OUT_GLB, fit)
    print(f"=== Dr. Keiko Takahashi Build Complete in {time.time() - t0:.1f}s ===")


if __name__ == "__main__":
    build_keiko_takahashi()
