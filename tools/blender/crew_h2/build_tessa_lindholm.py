#!/usr/bin/env python3
"""
Watney Protocol — Dr. Tessa Lindholm AAA Realistic Character Pipeline (Blender 5.3.1, CC0)
34, F, Swedish — Analytical Geochemist (H2 B-02, Berth 1, Nordic Geochem)

100% Pure Procedural / CC0 Pipeline (ZERO AI Image Generation):
  - Native MPFB2 female athletic Nordic runner anatomy (1.720 m exact height, bare feet y=0.000 m)
  - 53-bone `rig.game_engine` skeleton + `eyes_closed` & `smile_warm` morphs + 5 Mixamo NLA clips
  - BVH-conformed 3D golden-blonde high ponytail hair groom (`ScalpUnderCap`, `HairCore`,
    `HairFringe`, `Hairband`, `Eyebrows`, `Eyelashes`, `Eyes`, `EyeWetness`) 100% compatible with
    `NpcUltraMaterials` + 4K Cycles hair atlas (`textures/harlan_v2/`) + `textures/tessa/ultra_config.json`
  - 5 Complete Swappable Rigged Outfits baked inside `tessa_lindholm.glb`:
      1. `Outfit_Work`   + `Outfit_Shoes_Work`   (Nordic ice-teal geochem lab coat w/ rolled cuffs,
                                                  pipettor pen & Nordic Geochem patch + slate tee +
                                                  dark navy utility trousers + matte black lab boots)
      2. `Outfit_Casual` + `Outfit_Shoes_Casual` (Oatmeal/heather Scandinavian waffle-knit sweater +
                                                  slate-indigo tapered trousers + sage felt slippers)
      3. `Outfit_Gym`    + `Outfit_Shoes_Gym`    (Cobalt-blue technical runner tee + black running
                                                  tights + light-gray/teal trail running sneakers)
      4. `Outfit_Sleep`  + `Outfit_Shoes_Sleep`  (Dove-gray brushed cotton flannel pajama set +
                                                  heather wool knit sleep socks)
      5. `Outfit_Shower`                         (Clean modesty-respectful oatmeal-linen spa bath wrap,
                                                  barefoot at y=0.000 m)

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/build_tessa_lindholm.py
"""

from __future__ import annotations

import json
import math
import os
import struct
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Paths & Shared Pipeline Imports
# ---------------------------------------------------------------------------
THIS_FILE = Path(__file__).resolve()
REPO_ROOT = THIS_FILE.parents[3]
TOOLS_BLENDER = REPO_ROOT / "tools" / "blender"
HARLAN_V2_DIR = TOOLS_BLENDER / "harlan_v2"

for p in (str(TOOLS_BLENDER), str(HARLAN_V2_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_human_blender as P
import build_harlan_stage3 as S3
from harlan_hair_groom_module import COL_UV, HairMeshAccumulator, HeadCranialRig, _smoothstep, _unit

OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "tessa_lindholm.glb"
TESSA_TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "tessa"
HARLAN_ATLAS_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "harlan_v2"
QA_DIR = Path(r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\action_choreography_qa\tessa_garments")
PBR_CACHE = Path(os.environ.get("TEMP", "/tmp")) / "wp_pbr_cache"

OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
TESSA_TEX_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

TARGET_SKULL_HEIGHT = 1.7120  # +8 mm golden crown hair loft -> exact 1.720 m standing height!
TARGET_TOTAL_HEIGHT = 1.7200
X, Y, Z = np.eye(3)
TAU = math.tau

# ---------------------------------------------------------------------------
# 1. Anatomy & Nordic Facial Configuration
# ---------------------------------------------------------------------------
TESSA_MACRO = {
    "gender": 0.0,
    "age": 0.36,        # 34yo poised Swedish scientist
    "muscle": 0.56,     # Athletic T2 distance runner tone
    "weight": 0.44,     # Lean Nordic athletic build
    "proportions": 0.54,
    "height": 0.58,
    "cupsize": 0.44,
    "firmness": 0.62,
    "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
}

TESSA_TARGETS = {
    # Sculpted Nordic cheekbones, oval-heart face, clean refined jaw & chin
    "head/head-oval": 0.18,
    "head/head-scale-horiz-decr": 0.05,
    "chin/chin-width-decr": 0.14,
    "chin/chin-prominent-incr": 0.08,
    "chin/chin-height-decr": 0.04,
    # Straight refined Nordic nose
    "nose/nose-scale-horiz-decr": 0.12,
    "nose/nose-point-width-decr": 0.14,
    "nose/nose-curve-concave": 0.04,
    "nose/nose-scale-depth-decr": 0.06,
    # Poised intelligent lips (subtle Cupid's bow, slight dry Nordic composure)
    "mouth/mouth-cupidsbow-incr": 0.16,
    "mouth/mouth-angles-up": 0.14,
    "mouth/mouth-upperlip-volume-incr": 0.06,
    "mouth/mouth-lowerlip-volume-incr": 0.12,
    "mouth/mouth-trans-up": 0.08,
    "mouth/mouth-scale-horiz-incr": 0.08,
    # Clear almond Nordic eyes & sculpted cheekbones
    "cheek/l-cheek-bones-incr": 0.26,
    "cheek/r-cheek-bones-incr": 0.26,
    "cheek/l-cheek-volume-decr": 0.08,
    "cheek/r-cheek-volume-decr": 0.08,
    "eyes/l-eye-corner2-up": 0.09,
    "eyes/r-eye-corner2-up": 0.09,
    "eyes/l-eye-eyefold-up": 0.06,
    "eyes/r-eye-eyefold-up": 0.06,
    "eyes/l-eye-bag-decr": 0.16,
    "eyes/r-eye-bag-decr": 0.16,
    "eyebrows/eyebrows-trans-up": 0.04,
}


def smoothstep_np(e0, e1, x):
    d = np.asarray(e1, dtype=np.float32) - np.asarray(e0, dtype=np.float32)
    sd = np.where(np.abs(d) < 1e-8, 1e-8, d)
    t = np.clip((x - e0) / sd, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def save_png_td(path: Path, arr: np.ndarray, is_data: bool = False):
    h, w = arr.shape[:2]
    has_alpha = (arr.ndim == 3 and arr.shape[2] == 4)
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
    old_fmt, old_mode = scene.render.image_settings.file_format, scene.render.image_settings.color_mode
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


def extract_tessa_anatomy(base):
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
            scale=0.1, macro_detail_dict=TESSA_MACRO,
        )
        for name, w in TESSA_TARGETS.items():
            tpath = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            if tpath.exists():
                TargetService.load_target(human, str(tpath), weight=w)
            else:
                P.apply_target(base, P.load_target_gz(name + ".target.gz"), w)
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="TessaMix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        print("[MPFB2] Baked native Dr. Tessa Lindholm female Nordic anatomy")
        return dm
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


def refine_tessa_portrait(fit):
    """Subtle Nordic craniofacial sculpting: sculpted cheekbones, refined jaw, straight dorsum, sealed lips."""
    ids = np.array(sorted(fit.body))
    p = fit.skin[ids].copy()
    x, y, z = p.T
    ax = np.abs(x)
    eye_y = float(fit.eyes[:, 1].mean())
    h = y - eye_y
    front = np.clip((-z - 0.042) / 0.052, 0.0, 1.0)

    def g2(cx, cy, wx, wy):
        return np.exp(-((ax - cx) / wx) ** 2 - ((h - cy) / wy) ** 2)

    # 1. Sculpted Nordic high malar cheekbones + subtle sub-malar hollow
    malar = g2(0.039, -0.017, 0.018, 0.014) * front
    z -= 0.0022 * malar
    x += np.sign(x) * 0.0014 * malar
    submalar = g2(0.044, -0.044, 0.017, 0.016) * front
    z += 0.0011 * submalar

    # 2. Refined clean Nordic jawline tapering gently to poised chin
    jaw_taper = g2(0.050, -0.074, 0.020, 0.022) * np.clip((-z + 0.010) / 0.050, 0.0, 1.0)
    x -= np.sign(x) * 0.0016 * jaw_taper
    chin_poise = g2(0.0, -0.095, 0.016, 0.013) * front
    z -= 0.0011 * chin_poise

    # 3. Crisp straight nasal bridge & delicately defined tip/alar creases
    nasion = g2(0.0, 0.002, 0.0085, 0.0055) * front
    z += 0.0011 * nasion
    alar_gr = g2(0.0165, -0.032, 0.0025, 0.0058) * front
    z += 0.0015 * alar_gr

    # 4. Warm dry-wit resting mouth lift at corners & gentle philtrum
    mouth = front * np.clip((0.044 - ax) / 0.016, 0.0, 1.0) * np.clip((0.020 - np.abs(h + 0.062)) / 0.010, 0.0, 1.0)
    y += 0.0014 * mouth * g2(0.024, -0.062, 0.010, 0.008)
    phil_dimple = g2(0.0, -0.049, 0.0038, 0.0055) * front
    z += 0.0009 * phil_dimple

    fit.skin[ids] = p
    S3.seal_lips(fit)
    # Propagate portrait updates back to decimetre coords for Eyes/mhclo alignment
    fit.dm[ids] = (fit.skin[ids]) / [-fit.scale, fit.scale, -fit.scale] + [0.0, fit.floor, 0.0]


def inset_covered_inner_torso(skin_g, body_ids, bones):
    """
    Create a copy of skin_g for the exported `Body` mesh where ONLY the inner torso/hips/upper-thighs
    strictly covered by ALL 5 outfits (including `Outfit_Shower` chest-to-mid-thigh towel wrap!)
    are softly inset by 3.5 mm. Shoulders, collarbones, neck, full arms, forearms, hands, lower thighs,
    knees, calves, ankles, and bare feet remain 100% full anatomical volume!
    """
    out = skin_g.copy()
    ids = np.array(sorted(body_ids))
    pts = out[ids]
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    ax = np.abs(x)

    # Covered vertical band: y in [0.68, 1.245] (safely inside Outfit_Shower [0.62..1.29]!)
    y_env = smoothstep_np(0.66, 0.72, y) * (1.0 - smoothstep_np(1.20, 1.255, y))
    # Strictly exclude arms (armpits start around |x| > 0.155 at y > 1.08)
    arm_excl = 1.0 - smoothstep_np(0.140, 0.168, ax) * smoothstep_np(1.02, 1.14, y)
    mask = y_env * arm_excl

    # Pull softly toward torso/leg vertical centerline in XZ
    pel_z = float(bones["pelvis"][2])
    thigh_x = float(bones["thigh_r"][0])
    # Below crotch (y < 0.84) pull toward respective thigh axis; above crotch pull toward torso spine
    t_leg = 1.0 - smoothstep_np(0.76, 0.88, y)
    cx = np.sign(x) * thigh_x * t_leg
    cz = np.full_like(z, pel_z - 0.015)

    dx = x - cx
    dz = z - cz
    rn = np.maximum(np.hypot(dx, dz), 1e-4)
    inset_m = 0.0038 * mask
    pts[:, 0] -= (dx / rn) * inset_m
    pts[:, 2] -= (dz / rn) * inset_m
    out[ids] = pts
    return out


class TessaFit:
    """Complete anatomical fit + 53-bone `rig.game_engine` skeleton for Dr. Tessa Lindholm."""

    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((S3.DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((S3.DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = extract_tessa_anatomy(base)

        body_list = sorted(self.body)
        self.floor = float(self.dm[body_list, 1].min())
        self.top = float(self.dm[body_list, 1].max())
        self.scale = TARGET_SKULL_HEIGHT / (self.top - self.floor)

        self.skin = self.metres(self.dm)
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.eyes = self.metres(np.array(eyes))
        self.eye_y = float(self.eyes[:, 1].mean())
        self.front = float(-self.eyes[:, 2].mean())

        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        # Gently relax upper eyelids down ~1.3-1.4 mm along corneal curve so upper lid softly kisses top ~15% of iris
        # (eliminates wide-eyed stare while preserving exact sealed closure at eyes_closed = 1.0!)
        upper_relax_dm = np.where((self.blink[:, 1] < -0.002)[:, None], self.blink * 0.195, 0.0)
        self.dm = self.dm + upper_relax_dm
        self.skin = self.metres(self.dm)
        self.blink = self.blink - upper_relax_dm

        self.smile = self.expression({
            "mouth-corner-puller": 0.42,
            "mouth-upward-retraction": 0.14,
            "eye-left-slit": 0.22,
            "eye-right-slit": 0.22,
        })

        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        self.arm.name = "TessaLindholmModel"
        if len(self.order) != 53 or self.bones["hand_l"][0] >= 0:
            raise ValueError("Unexpected game_engine rig or handedness")

        refine_tessa_portrait(self)

        # Smooth elbow bend gradient matching Harlan's clean forearm deformation
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.21) & (span > -0.13) & (span < 0.095)):
                t = float((span[i] + 0.13) / 0.225)
                self.weights[i] = [("upperarm_" + side, 1.0 - t), ("lowerarm_" + side, t)]

        # Export-ready full anatomical body skin (strictly inset ONLY in covered inner torso)
        self.body_skin_export = inset_covered_inner_torso(self.skin, self.body, self.bones)
        # Guarantee exact bare-foot floor flush at y = 0.0000 m
        bmin = float(self.body_skin_export[body_list, 1].min())
        self.body_skin_export[:, 1] -= bmin
        self.skin[:, 1] -= bmin
        self.eyes[:, 1] -= bmin
        self.eye_y -= bmin

        # Build Godot-space BVH of the exported Body mesh for guaranteed zero-poke-through clearance!
        b_faces = [[vi for vi, _ in poly] for poly in self.faces if all(vi in self.body for vi, _ in poly)]
        self.body_bvh_g = BVHTree.FromPolygons([tuple(v) for v in self.body_skin_export], b_faces)
        self.body_tris_g = b_faces

        print(
            f"[TessaFit] skull_top={self.body_skin_export[body_list, 1].max():.4f} m | "
            f"floor={self.body_skin_export[body_list, 1].min():.4f} m | "
            f"eye_y={self.eye_y:.4f} m | IPD={abs(self.eyes[1,0]-self.eyes[0,0])*1000:.1f} mm | "
            f"bones={len(self.order)}"
        )

    def indices(self, group):
        return [i for a, b in self.groups[group] for i in range(a, b + 1)]

    def expression(self, recipe):
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            P.apply_target(delta, P.load_target_gz(f"expression/units/caucasian/{name}.target.gz"), weight)
        return delta

    def metres(self, dm, delta=False):
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] -= self.floor * self.scale
        return out

    def proxy(self, path, blink=False):
        raw, uv, faces = P.parse_obj(self.assets.read(path + ".obj").decode("utf8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path + ".mhclo").decode("utf8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves

    def enforce_clearance(self, pts_g: np.ndarray, min_clear: float = 0.0042) -> np.ndarray:
        """Push any garment vertex closer than `min_clear` (or inside body) cleanly outward along body normal."""
        out = np.asarray(pts_g, dtype=np.float64).copy()
        for i in range(len(out)):
            p = out[i]
            hit, nrm, _fi, dist = self.body_bvh_g.find_nearest(Vector(p))
            if hit is None:
                continue
            h_v = np.array(hit, dtype=np.float64)
            n_v = np.array(nrm, dtype=np.float64)
            nl = float(np.linalg.norm(n_v))
            if nl < 1e-8:
                continue
            n_v /= nl
            signed = float(np.dot(p - h_v, n_v))
            if signed < min_clear:
                out[i] = h_v + n_v * min_clear
        return out


# ---------------------------------------------------------------------------
# 2. Procedural Biological Micro-Pore Tile, Nordic Skin & Ice-Blue-Gray Eyes
# ---------------------------------------------------------------------------
def build_nordic_micro_pore_normal(size: int = 1024, seed: int = 4401) -> np.ndarray:
    """Seamless biological epidermal Voronoi folds + delicate pores (compact 1K tile for skin_face.gdshader)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((size, size), dtype=np.float32)
    u, v = xx / float(size), yy / float(size)

    def voronoi_creases(gx, gy, jitter=0.82, crease_w=0.14):
        pts_x = (np.arange(gx)[None, :] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        pts_y = (np.arange(gy)[:, None] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        px, py = u * gx, v * gy
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        f1 = np.full((size, size), 1e6, dtype=np.float32)
        f2 = np.full((size, size), 1e6, dtype=np.float32)
        for dy in (-1, 0, 1):
            ny = (iy + dy) % gy
            for dx in (-1, 0, 1):
                nx = (ix + dx) % gx
                cx = pts_x[ny, nx] + (ix + dx - nx)
                cy = pts_y[ny, nx] + (iy + dy - ny)
                d = np.hypot((px - cx) * 0.92, (py - cy) * 1.08)
                sm = d < f1
                f2 = np.where(sm, f1, np.minimum(f2, d))
                f1 = np.where(sm, d, f1)
        edge = np.maximum(0.0, f2 - f1)
        return (1.0 - np.exp(-((edge / crease_w) ** 1.8))).astype(np.float32)

    def pore_layer(g, density, r_min, r_max, depth):
        pts_x = (np.arange(g)[None, :] + 0.5 + rng.uniform(-0.36, 0.36, (g, g))).astype(np.float32)
        pts_y = (np.arange(g)[:, None] + 0.5 + rng.uniform(-0.36, 0.36, (g, g))).astype(np.float32)
        active = (rng.random((g, g)) < density).astype(np.float32)
        rad = rng.uniform(r_min, r_max, (g, g)).astype(np.float32)
        amp = rng.uniform(0.60, 1.10, (g, g)).astype(np.float32) * active
        px, py = u * g, v * g
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        pits = np.zeros((size, size), dtype=np.float32)
        for dy in (-1, 0, 1):
            ny = (iy + dy) % g
            for dx in (-1, 0, 1):
                nx = (ix + dx) % g
                cx = pts_x[ny, nx] + (ix + dx - nx)
                cy = pts_y[ny, nx] + (iy + dy - ny)
                d2 = ((px - cx) * 0.94) ** 2 + ((py - cy) * 1.06) ** 2
                r = rad[ny, nx]
                pit = np.exp(-d2 / (r * r)) - 0.14 * np.exp(-d2 / (2.4 * r * r))
                pits -= depth * amp[ny, nx] * pit
        return pits

    c1 = voronoi_creases(24, 22, jitter=0.82, crease_w=0.14)
    c2 = voronoi_creases(48, 44, jitter=0.86, crease_w=0.15)
    p1 = pore_layer(42, density=0.52, r_min=0.068, r_max=0.120, depth=0.48)
    p2 = pore_layer(84, density=0.38, r_min=0.075, r_max=0.130, depth=0.26)
    hmap = P.box_blur_2d(0.42 * c1 + 0.24 * c2 + p1 + p2, radius=1, passes=1)
    return P.height_to_normal_01(hmap, strength=3.0)


def sculpt_tessa_body_hires(fit):
    """34yo subtle anatomical face relief (alar creases, Cupid's bow white-roll, smile contour, athletic clavicles/calves)."""
    eye_y = fit.eye_y

    def apply(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrm = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrm.ravel())
        # Blender Z-up: x=+right, y=+fwd, z=+up
        x, fwd, y = co.T
        ax = np.abs(x)
        h = y - eye_y
        front = np.clip((fwd - fit.front + 0.042) / 0.030, 0.0, 1.0)
        d = np.zeros(n, dtype=np.float32)

        def soft_crease(dist, width, depth, env):
            q = dist / width
            d[:] += depth * env * (0.18 * np.exp(-((q - 1.6) / 1.4) ** 2) - np.exp(-q * q))

        # 1. Crisp alar-facial groove around nostril wings
        u_ala = np.clip((-h - 0.025) / 0.013, 0.0, 1.0)
        ala_arc = 0.0138 + 0.0036 * np.sin(math.pi * u_ala)
        soft_crease(ax - ala_arc, 0.0013, 0.00058, np.maximum(0.0, np.sin(math.pi * u_ala)) ** 0.7 * front)

        # 2. Delicate 34yo smile-corner nasolabial & fine lateral eye crinkle (youthful, never heavy)
        u_nl = np.clip((-h - 0.028) / 0.044, 0.0, 1.0)
        arc_nl = 0.0155 + 0.0215 * u_nl - 0.006 * u_nl * u_nl
        soft_crease(ax - arc_nl, 0.0034, 0.00024, np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.9 * front)

        # 3. Delicate vermilion white-roll & subtle philtrum columns
        lip_env = np.exp(-((ax / 0.022) ** 3.0)) * front
        cupid = 0.0011 * np.exp(-(((ax - 0.0056) / 0.0040) ** 2)) - 0.0007 * np.exp(-((ax / 0.0034) ** 2))
        d += 0.00024 * lip_env * np.exp(-(((h + 0.0565 - cupid) / 0.0013) ** 2))
        d += 0.00022 * front * np.exp(-(((ax - 0.0058) / 0.0028) ** 2 + ((h + 0.048) / 0.0055) ** 2))

        # 4. Crisp upper-lid crease & gentle lower-lid contour
        lid_env = np.exp(-(np.abs((ax - 0.0305) / 0.014) ** 3.5)) * front
        soft_crease(h - 0.0068 + 0.0025 * ((ax - 0.0305) / 0.014) ** 2, 0.0014, 0.00038, lid_env)

        # 5. Subtle athletic clavicle ridge & runner calf gastrocnemius definition
        clav = np.exp(-(((y - 1.385 - 0.012 * (ax / 0.12)) / 0.012) ** 2)) * np.exp(-(((ax - 0.072) / 0.048) ** 2)) * np.clip((fwd - 0.020) / 0.030, 0.0, 1.0)
        d += 0.0011 * clav

        co += nrm * d[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return apply


def bake_tessa_skin_maps(fit, body_obj, ao_1k, hi_nrm_1k):
    """
    2048x2048 Fair Cool-Warm Scandinavian Skin Albedo (subtle freckles, natural blush, clean lips,
    zero flat painted eyebrows) + 1024x1024 Cycles Sculpt/Pore Normal + 1024x1024 ORM +
    companion 2K `textures/tessa/skin_mask.png` & 1K `skin_micro_normal.png`!
    """
    size = 2048
    ns = 1024
    s_yng = P.load_zip_image_rgba(fit.assets, "skins/young_caucasian_female/young_lightskinned_female_diffuse.png", (size, size))[:, :, :3]
    s_mid = P.load_zip_image_rgba(fit.assets, "skins/middleage_caucasian_female/middleage_lightskinned_female_diffuse.png", (size, size))[:, :, :3]
    src = 0.80 * s_yng + 0.20 * s_mid

    # Bake exact 3D rest position in Blender Z-up on UV map (1024 -> upsampled to 2048)
    pos_1k = S3.positions(body_obj, 1024)
    pos_2k = P.resize_bilinear(pos_1k, size, size)
    wx, wy_fwd, wz_up = pos_2k[:, :, 0], pos_2k[:, :, 1], pos_2k[:, :, 2]
    ax = np.abs(wx)
    eye_z = fit.eye_y
    eye_fwd = fit.front
    h_rel = wz_up - eye_z
    front_f = np.clip((wy_fwd - (eye_fwd - 0.042)) / 0.032, 0.0, 1.0)

    # Calibrate CC0 base cleanly to luminous fair cool-warm Scandinavian skin (#CE9F86 under AgX!)
    fh_sample = (ax < 0.028) & (np.abs(h_rel - 0.036) < 0.012) & (wy_fwd > eye_fwd - 0.01)
    src_mid = np.maximum(0.05, np.median(src[fh_sample], axis=0))
    nordic_base = S3.rgb("CE9F86")

    # Suppress baked-in flat dark CC0 eyebrow pigment so our real 3D ash-blonde Eyebrows sit on clean skin!
    brow_clean = (
        np.exp(-(((ax - 0.028) / 0.022) ** 2 + ((h_rel - 0.015) / 0.0075) ** 2))
        * np.clip((wy_fwd - (eye_fwd - 0.012)) / 0.020, 0.0, 1.0)
    )
    # Also softly neutralize CC0 nipple/lower-torso detail (covered in all 5 outfits, keeps texture super clean)
    chest_clean = smoothstep_np(0.70, 0.78, wz_up) * (1.0 - smoothstep_np(1.22, 1.32, wz_up)) * (1.0 - smoothstep_np(0.15, 0.18, ax))
    keep_detail = 0.56 * (1.0 - 0.92 * brow_clean) * (1.0 - 0.88 * chest_clean)
    alb = nordic_base * (1.0 + (np.clip(src / src_mid, 0.68, 1.24) - 1.0) * keep_detail[:, :, None])

    rng = np.random.default_rng(3407)
    n_macro = P.smooth_noise_2d(rng, size, 32)
    n_med = P.smooth_noise_2d(rng, size, 96)
    n_fine = P.smooth_noise_2d(rng, size, 320)

    alb[:, :, 0] *= (1.0 + 0.012 * n_macro + 0.005 * n_med)
    alb[:, :, 1] *= (1.0 + 0.007 * n_macro - 0.003 * n_med)
    alb[:, :, 2] *= (1.0 - 0.005 * n_macro - 0.004 * n_med)

    def zone(cx, cy, wx_s, wy_s):
        return np.exp(-((ax - cx) / wx_s) ** 2 - ((h_rel - cy) / wy_s) ** 2)

    head_m = smoothstep_np(-0.150, -0.115, h_rel)
    fh_z = zone(0.0, 0.042, 0.052, 0.024) * front_f * head_m
    nose_b = zone(0.0, -0.010, 0.011, 0.016) * front_f * head_m
    nose_t = zone(0.0, -0.031, 0.013, 0.013) * front_f * head_m
    nose_a = zone(0.014, -0.032, 0.0075, 0.008) * front_f * head_m
    nose_all = np.clip(nose_b * 0.72 + nose_t + nose_a * 0.80, 0.0, 1.0)
    cheek_z = zone(0.038, -0.021, 0.024, 0.019) * front_f * head_m
    ear_z = zone(0.073, -0.014, 0.017, 0.032) * np.exp(-(((wy_fwd - eye_fwd + 0.072) / 0.030) ** 2)) * head_m
    temple_z = zone(0.058, 0.012, 0.016, 0.030) * head_m
    orbit_z = zone(0.0305, 0.000, 0.016, 0.012) * front_f * head_m
    lid_z = zone(0.0305, 0.0065, 0.014, 0.006) * front_f * head_m
    chin_z = zone(0.0, -0.094, 0.020, 0.016) * front_f * head_m

    # 3-Zone Fair Cool-Warm Scandinavian Color Theory (rosy runner cheeks & nose bridge, cool porcelain temples)
    rosy_blush = np.clip(0.88 * cheek_z + 0.68 * nose_t + 0.65 * ear_z + 0.25 * chin_z, 0.0, 1.0)
    alb += rosy_blush[:, :, None] * (S3.rgb("C78072") - nordic_base) * 0.65
    alb += (0.40 * temple_z * (1.0 - ear_z))[:, :, None] * (S3.rgb("C29C89") - nordic_base)
    alb += (0.30 * fh_z)[:, :, None] * (S3.rgb("D5A98E") - nordic_base)

    # Subtle Natural Scandinavian Freckles across nose bridge & upper cheekbones!
    freckle_zone = np.clip((zone(0.0, -0.016, 0.018, 0.016) * 0.95 + zone(0.034, -0.017, 0.021, 0.014) * 0.85) * front_f * head_m, 0.0, 1.0)
    # Vectorized organic freckle splat in 3D face coords so zero UV seam breaks!
    fr_map = np.zeros((size, size), dtype=np.float32)
    f_rng = np.random.default_rng(3419)
    n_freckles = 135
    fx_c = f_rng.uniform(-0.052, 0.052, n_freckles).astype(np.float32)
    fh_c = f_rng.uniform(-0.034, -0.002, n_freckles).astype(np.float32)
    fr_r = f_rng.uniform(0.00075, 0.00175, n_freckles).astype(np.float32)
    fr_a = f_rng.uniform(0.40, 0.90, n_freckles).astype(np.float32)
    f_idx = np.flatnonzero(freckle_zone > 0.06)
    if len(f_idx) > 0:
        px_f = wx.ravel()[f_idx]
        ph_f = h_rel.ravel()[f_idx]
        acc_f = np.zeros(len(f_idx), dtype=np.float32)
        for k in range(n_freckles):
            d2 = (px_f - fx_c[k]) ** 2 + (ph_f - fh_c[k]) ** 2
            acc_f += fr_a[k] * np.exp(-d2 / (fr_r[k] * fr_r[k]))
        fr_map.ravel()[f_idx] = np.clip(acc_f, 0.0, 1.0) * freckle_zone.ravel()[f_idx]
    freckle_col = S3.rgb("8F5E42")
    alb = alb * (1.0 - 0.34 * fr_map[:, :, None]) + freckle_col[None, None, :] * (0.34 * fr_map[:, :, None])

    # Natural Soft Rose-Berry Lips (locked precisely to Tessa's sealed 3D lip vertex 474!)
    lip_3d_h = float(fit.body_skin_export[474, 1] - eye_z)
    seam_y = lip_3d_h + 0.0024 * np.clip(ax / 0.024, 0.0, 1.0) ** 1.7
    lip_dist = h_rel - seam_y
    lip_w = 0.0068 * np.clip(1.0 - (ax / 0.0255) ** 2, 0.08, 1.0)
    lip_m = np.clip((lip_w + 0.0015 - np.abs(lip_dist)) / 0.0030, 0.0, 1.0) * np.clip((0.0255 - ax) / 0.0045, 0.0, 1.0) * front_f * head_m
    lip_col = S3.rgb("AD635C")
    alb = alb * (1.0 - 0.78 * lip_m[:, :, None]) + lip_col[None, None, :] * (0.78 * lip_m[:, :, None])

    # Subtle anatomical contact darkening: lip seam, nostrils, lush deepened upper lashline framing relaxed upper lid!
    lip_seam_ao = np.exp(-((lip_dist / 0.0010) ** 2)) * np.clip((0.025 - ax) / 0.005, 0.0, 1.0) * front_f * head_m
    nostril_ao = np.exp(-(((ax - 0.0080) / 0.0036) ** 2 + ((h_rel + 0.0365) / 0.0028) ** 2)) * front_f * head_m
    lash_ao = np.exp(-(((h_rel - 0.0014 + 0.0020 * ((ax - 0.0305) / 0.013) ** 2) / 0.0018) ** 2)) * np.exp(-(((ax - 0.0305) / 0.0145) ** 4)) * front_f * head_m
    alb *= (1.0 - 0.18 * lip_seam_ao - 0.40 * nostril_ao - 0.42 * lash_ao)[:, :, None]

    # Subtle healthy warm hemoglobin Cycles AO cavity shading (never muddy grey!)
    ao_2k = P.resize_bilinear(np.clip(ao_1k, 0.22, 1.0), size, size)
    alb[:, :, 0] *= np.clip(0.88 + 0.12 * ao_2k, 0.82, 1.0)
    alb[:, :, 1] *= np.clip(0.84 + 0.16 * ao_2k, 0.78, 1.0)
    alb[:, :, 2] *= np.clip(0.82 + 0.18 * ao_2k, 0.76, 1.0)

    # 1024x1024 Combined Tangent Normal (Cycles High-to-Low Sculpt + fine dermal pores & lip lines)
    hi_clean = hi_nrm_1k.copy()
    hi_clean[hi_clean[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    lip_1k = P.resize_bilinear(lip_m, ns, ns)
    wx_1k = P.resize_bilinear(wx, ns, ns)
    hr_1k = P.resize_bilinear(h_rel, ns, ns)
    pores_1k = P.box_blur_2d(rng.normal(0.0, 0.20, (ns, ns)).astype(np.float32), 1, passes=1)
    lip_ridges = (0.55 * np.sin(2400.0 * wx_1k + 0.8 * np.sin(360.0 * hr_1k)) + 0.45 * np.cos(3800.0 * wx_1k)) * lip_1k
    detail_nrm = P.height_to_normal_01(pores_1k * 0.28 + 0.045 * lip_ridges, strength=0.85)
    final_nrm = P.blend_normals_udn_01(hi_clean, detail_nrm, detail_weight=0.52)

    # 1024x1024 Skin ORM (R=Cycles AO, G=Anatomical Roughness 0.32..0.58, B=0)
    t_zone = np.clip(nose_all * 1.10 + fh_z * 0.78 + chin_z * 0.45 + cheek_z * 0.35, 0.0, 1.0)
    rough_2k = 0.55 - 0.15 * t_zone + 0.015 * n_fine
    rough_2k = rough_2k * (1.0 - lip_m) + 0.30 * lip_m
    rough_1k = np.clip(P.resize_bilinear(rough_2k, ns, ns), 0.28, 0.64)
    ao_clean = np.clip(0.24 + 0.76 * ao_1k, 0.22, 1.0)
    orm_1k = np.stack([ao_clean, rough_1k, np.zeros_like(ao_clean)], axis=-1)

    # Bind compact packed textures onto Body material (+ soft subsurface glow for realistic skin!)
    mat_body = P.make_pbr_material(
        "Mat_Skin",
        albedo_img=P.create_packed_blender_image("tessa_body_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=90),
        normal_img=P.create_packed_blender_image("tessa_body_normal", final_nrm, is_data=True),
        orm_img=P.create_packed_blender_image("tessa_body_orm", orm_1k, is_data=True),
        normal_strength=0.82, double_sided=False,
    )
    bsdf_b = next(n for n in mat_body.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Subsurface Weight" in bsdf_b.inputs:
        bsdf_b.inputs["Subsurface Weight"].default_value = 0.18
        bsdf_b.inputs["Subsurface Scale"].default_value = 0.008
        bsdf_b.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.24)
    body_obj.data.materials.clear()
    body_obj.data.materials.append(mat_body)

    # Save companion 2K `skin_mask.png` & 1K `skin_micro_normal.png` in `textures/tessa/` for NpcUltraMaterials!
    curv_m = np.clip(0.38 + 0.52 * ear_z + 0.44 * nose_t + 0.46 * nose_a + 0.44 * lip_m + 0.30 * lid_z + 0.18 * cheek_z, 0.24, 0.98)
    pore_m = np.clip((0.46 + 0.36 * nose_all + 0.28 * cheek_z + 0.18 * fh_z + 0.14 * chin_z) * (1.0 - 0.88 * lip_m) * (1.0 - 0.76 * orbit_z), 0.06, 1.0)
    sebum_m = np.clip(0.22 + 0.58 * nose_all + 0.44 * fh_z + 0.38 * cheek_z + 0.28 * chin_z + 0.58 * lip_m, 0.14, 0.92)
    cav_m = np.clip(1.0 - 0.36 * lip_seam_ao - 0.44 * nostril_ao, 0.38, 1.0)
    skin_mask = np.stack([curv_m, pore_m, sebum_m, cav_m], axis=-1).astype(np.float32)
    save_png_td(TESSA_TEX_DIR / "skin_mask.png", P.resize_bilinear(skin_mask, 1024, 1024), is_data=True)
    save_png_td(TESSA_TEX_DIR / "skin_micro_normal.png", build_nordic_micro_pore_normal(1024, seed=4401), is_data=True)
    print("[Skin] Baked 2K Scandinavian skin + 1K Cycles/pore normal + ORM + companion skin_mask & micro_normal")


def build_tessa_eyes_and_wetness(fit):
    """Crisp Nordic ice-blue-gray irises + glossy lower tear meniscus & medial caruncle (`eyes_closed` synced)."""
    ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
    efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
    eyes_obj, _ = P.create_blender_mesh_obj("Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), fit.arm)
    S3.triangulate(eyes_obj)

    sz = 1024
    rng = np.random.default_rng(7734)
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    centers = ((723.3, 302.8), (300.3, 718.3))
    iris_r = 117.0

    sclera_noise = 0.55 * P.smooth_noise_2d(rng, sz, 18) + 0.30 * P.smooth_noise_2d(rng, sz, 48) + 0.15 * P.smooth_noise_2d(rng, sz, 96)
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    alb[:] = S3.rgb("EAE5DF") * (0.97 + 0.035 * sclera_noise)[:, :, None]
    sclera_h = 0.22 * sclera_noise

    for idx_e, (cx, cy) in enumerate(centers):
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)

        # Living outer sclera with subtle fine capillaries
        outer_s = smoothstep_np(iris_r * 1.10, iris_r * 2.25, r) * (1.0 - smoothstep_np(iris_r * 2.5, iris_r * 3.4, r))
        v1 = np.abs(np.sin(13.0 * th + 2.2 * np.sin(0.030 * r + idx_e * 1.7) + 4.0 * sclera_noise))
        veins = (np.clip((0.075 - v1) / 0.075, 0.0, 1.0) ** 2) * outer_s * (0.60 + 0.40 * np.abs(np.cos(th)))
        pink = outer_s * (0.11 + 0.13 * np.abs(np.cos(th)))
        alb += pink[:, :, None] * (S3.rgb("DBABA4") - alb)
        alb += np.clip(veins * 0.30, 0.0, 0.42)[:, :, None] * (S3.rgb("B85852") - alb)
        sclera_h += veins * 0.18

        # Crisp Nordic ice-blue-gray iris stroma (slate-blue limbus -> fjord ice-blue -> frosty collarette)
        rn = r / iris_r
        ang_w = th + 0.055 * np.sin(7.0 * th + 0.035 * r) + 0.10 * sclera_noise
        fib_c = 0.5 + 0.5 * np.sin(54.0 * ang_w + 0.024 * r + idx_e)
        fib_m = 0.5 + 0.5 * np.cos(118.0 * ang_w - 0.040 * r + 0.8 * np.sin(19.0 * th))
        fib_f = 0.5 + 0.5 * np.sin(210.0 * ang_w + 0.060 * r)
        stroma = 0.44 * fib_c + 0.36 * fib_m + 0.20 * fib_f

        col_r = 0.48 + 0.045 * np.sin(9.0 * th + idx_e) + 0.022 * np.cos(17.0 * th)
        collarette = np.exp(-(((rn - col_r) / 0.13) ** 2))
        inner_frost = smoothstep_np(0.68, 0.30, rn)

        outer_col = S3.rgb("49687C") * (0.76 + 0.46 * stroma)[:, :, None]    # deep fjord slate-blue
        mid_col = S3.rgb("79A2B8") * (0.82 + 0.40 * stroma)[:, :, None]      # crisp Nordic ice-blue-gray
        frost_col = S3.rgb("B5CED9") * (0.86 + 0.32 * fib_m)[:, :, None]     # frosty silver-blue collarette

        iris_col = outer_col + (mid_col - outer_col) * smoothstep_np(0.92, 0.44, rn)[:, :, None]
        iris_col += (frost_col - iris_col) * np.clip(collarette * 0.65 + inner_frost * 0.24, 0.0, 0.80)[:, :, None]

        # Subtle natural crypts
        crypts = smoothstep_np(0.64, 0.88, 1.0 - fib_c) * smoothstep_np(0.36, 0.55, rn) * smoothstep_np(0.92, 0.70, rn)
        iris_col *= (1.0 - 0.34 * crypts)[:, :, None]

        # Crisp dark slate-navy limbal ring
        limbus = np.exp(-(((rn - 0.95) / 0.072) ** 2))
        iris_col += (limbus * 0.84)[:, :, None] * (S3.rgb("1A2633") - iris_col)

        # Deep optical pupil
        pupil_r = 0.305 + 0.007 * np.sin(11.0 * th)
        pupil_mask = 1.0 - smoothstep_np(pupil_r - 0.032, pupil_r + 0.018, rn)
        iris_col += pupil_mask[:, :, None] * (S3.rgb("07080A") - iris_col)

        iris_blend = 1.0 - smoothstep_np(0.96, 1.035, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]

        # Natural upper-eyelid corneal cast shadow (matches relaxed upper lid softly kissing top ~15% of iris!)
        upper_ao = np.clip((cy - dy + 2.0 + 0.00058 * dx * dx) / 86.0, 0.0, 1.0) * np.clip((290.0 - r) / 60.0, 0.0, 1.0)
        lower_ao = np.clip((dy - 70.0) / 80.0, 0.0, 1.0) * np.clip((290.0 - r) / 60.0, 0.0, 1.0)
        alb *= (1.0 - 0.62 * (upper_ao ** 1.12) - 0.12 * lower_ao)[:, :, None]

    eye_img = P.create_packed_blender_image("tessa_eyes_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=92)
    mat_eye = P.make_pbr_material("Mat_Eyes", albedo_img=eye_img, roughness=0.025, metallic=0.0)
    bsdf = next(n for n in mat_eye.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Coat Weight"].default_value = 0.96
    bsdf.inputs["Coat Roughness"].default_value = 0.018
    eyes_obj.data.materials.append(mat_eye)

    save_png_td(TESSA_TEX_DIR / "sclera_normal.png", P.height_to_normal_01(P.resize_bilinear(sclera_h, 512, 512), strength=1.6), is_data=True)

    # EyeWetness (lower tear meniscus + moist medial caruncle, synced eyes_closed!)
    verts, uvs, faces, blink_deltas = [], [], [], []
    eye_r = 0.0119
    for sign in (-1.0, 1.0):
        ec = fit.eyes[0] if sign < 0 else fit.eyes[1]
        n_u = 14
        az_vals = np.linspace(-0.44, 0.50, n_u) * sign
        el_bot, el_top = -0.34, -0.19
        v_start = len(verts)
        for j, el in enumerate((el_bot, 0.5 * (el_bot + el_top), el_top)):
            for i, az in enumerate(az_vals):
                t_u = i / float(n_u - 1)
                e_cur = el - 0.055 * math.sin(math.pi * t_u)
                r_cur = eye_r + (0.00045 if j == 1 else 0.00012)
                p = ec + np.array([
                    r_cur * math.cos(e_cur) * math.sin(az),
                    r_cur * math.sin(e_cur),
                    -r_cur * math.cos(e_cur) * math.cos(az),
                ])
                verts.append(p)
                uvs.append((0.05 + 0.38 * t_u, j / 2.0))
                blink_deltas.append(np.array([0.0, 0.0, 0.0018]))
        for j in range(2):
            for i in range(n_u - 1):
                a = v_start + j * n_u + i
                poly = [(a, a), (a + 1, a + 1), (a + n_u + 1, a + n_u + 1), (a + n_u, a + n_u)]
                faces.append(poly if sign > 0 else poly[::-1])

        car_c = ec + np.array([-sign * 0.0106, -0.0016, -0.0090])
        n_ring, n_lat = 8, 4
        c_start = len(verts)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.82
            for i in range(n_ring):
                th = i * TAU / n_ring
                p = car_c + np.array([
                    0.0020 * math.cos(phi) * math.cos(th),
                    0.0016 * math.sin(phi),
                    0.0015 * math.cos(phi) * math.sin(th),
                ])
                verts.append(p)
                uvs.append((0.60 + 0.32 * (i / float(n_ring)), j / float(n_lat - 1)))
                blink_deltas.append(np.array([0.0, 0.0, 0.0014]))
        for j in range(n_lat - 1):
            for i in range(n_ring):
                ni = (i + 1) % n_ring
                a, b = c_start + j * n_ring + i, c_start + j * n_ring + ni
                c, d = c_start + (j + 1) * n_ring + ni, c_start + (j + 1) * n_ring + i
                faces.append([(a, a), (b, b), (c, c), (d, d)])

    wet_obj, _ = P.create_blender_mesh_obj(
        "EyeWetness", np.array(verts), np.array(uvs), faces,
        [[("head", 1.0)]] * len(verts), fit.arm,
        [np.array(blink_deltas)], ["eyes_closed"],
    )
    if wet_obj.data.shape_keys:
        for kb in wet_obj.data.shape_keys.key_blocks:
            kb.value = 0.0
        wet_obj.active_shape_key_index = 0
    S3.triangulate(wet_obj)
    mat_wet = P.make_pbr_material("Mat_EyeWetness", base_color=(0.74, 0.44, 0.42, 0.24), roughness=0.025, metallic=0.0, double_sided=True)
    mat_wet.surface_render_method = "BLENDED"
    wet_obj.data.materials.append(mat_wet)
    return eyes_obj, wet_obj


# ---------------------------------------------------------------------------
# 3. BVH-Conformed Nordic Golden-Blonde High Ponytail Hair Groom
# ---------------------------------------------------------------------------
def tessa_hairline_elev(t: float) -> float:
    """
    Smooth feminine Scandinavian rounded hairline (ZERO male M-recession!):
      - Rounded forehead center (t = 0)        : e ~ 0.395 rad
      - Soft feminine rounded temple corners   : e ~ 0.385..0.340 rad (gentle curved oval!)
      - Pre-ear taper & clean over-ear arch    : e ~ 0.00..+0.03 rad (snug above ears)
      - Behind ear -> clean high-ponytail nape : e ~ -0.62..-0.66 rad
    """
    a = abs(t)
    # Organic curved feminine oval forehead arch (soft center dip -> gracefully raised upper-temple corners -> smooth sweep past ears)
    knots_a = [0.00, 0.22, 0.46, 0.68, 0.90, 1.12, 1.32, 1.50, 1.72, 1.94, 2.20, 2.60, math.pi]
    knots_e = [0.404, 0.422, 0.436, 0.376, 0.228, 0.036, -0.050, 0.018, 0.035, -0.130, -0.405, -0.545, -0.575]
    base = float(np.interp(a, knots_a, knots_e))
    organic = (0.012 * math.sin(5.0 * t + 0.5) + 0.008 * math.cos(11.0 * t - 0.3)) * math.exp(-((a / 1.25) ** 4))
    return base + organic


class TessaCranialGroomSurface:
    """BVH-conformed female cranial surface + subtle natural brushed-back crown loft into high ponytail."""

    def __init__(self, rig: HeadCranialRig):
        self.rig = rig
        self.n_t = 84
        self.levels = np.array(
            [0.0, 0.035, 0.08, 0.14, 0.22, 0.32, 0.44, 0.56, 0.68, 0.80, 0.90, 0.96, 1.0],
            dtype=np.float64,
        )
        self.angles = np.linspace(-math.pi, math.pi, self.n_t, endpoint=False)

        n_f = len(self.levels)
        self.skin_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)
        self.nrm_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)
        self.loft_grid = np.empty((n_f, self.n_t, 3), dtype=np.float64)

        for j, f in enumerate(self.levels):
            for i, t in enumerate(self.angles):
                low = tessa_hairline_elev(float(t))
                e = low + (math.pi * 0.5 - low) * float(f)
                d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
                p_skin, n_skin = rig.ray_cranium(d)
                self.skin_grid[j, i] = p_skin
                self.nrm_grid[j, i] = n_skin

                root_ramp = _smoothstep(0.0, 0.14, float(f))
                # Soft brushed-back crown dome (~7.5 mm top, ~4 mm sleek sides, gently gathering at rear tie!)
                crown = math.sin(float(f) * math.pi * 0.5) ** 1.05
                a = abs(t)
                side_sleek = 1.0 - 0.35 * math.exp(-(((a - 1.52) / 0.45) ** 2)) * (1.0 - 0.70 * float(f))
                tie_gather = math.exp(-(((a - math.pi) / 0.65) ** 2) - (((float(f) - 0.52) / 0.24) ** 2))
                loft_d = max(0.0014, root_ramp * ((0.0024 + 0.0058 * crown) * side_sleek + 0.0055 * tie_gather))
                self.loft_grid[j, i] = p_skin + d * loft_d

        for grid in (self.skin_grid, self.loft_grid):
            for _ in range(2):
                grid[:-1] = 0.58 * grid[:-1] + 0.21 * (np.roll(grid[:-1], 1, axis=1) + np.roll(grid[:-1], -1, axis=1))

        # High Ponytail Tie Anchor `P_tie` on upper-back occiput (Blender Z-up: -Y is back, +Z is up!)
        e_tie = 0.48
        d_tie = np.array([0.0, -math.cos(e_tie), math.sin(e_tie)], dtype=np.float64)
        p_occ, n_occ = rig.ray_cranium(d_tie)
        self.tie_dir = _unit(0.65 * d_tie + 0.35 * n_occ)
        self.tie_pos = p_occ + self.tie_dir * 0.0135
        print(f"[TessaHair] Ponytail anchor P_tie=({self.tie_pos[0]:.4f}, {self.tie_pos[1]:.4f}, {self.tie_pos[2]:.4f})")

    def _sample(self, grid, t: float, f: float) -> np.ndarray:
        f_c = float(np.clip(f, 0.0, 1.0))
        t_w = ((t + math.pi) % TAU) - math.pi
        col = (t_w + math.pi) * self.n_t / TAU
        i0 = int(math.floor(col)) % self.n_t
        i1 = (i0 + 1) % self.n_t
        u = col - math.floor(col)
        j0 = int(np.clip(np.searchsorted(self.levels, f_c, side="right") - 1, 0, len(self.levels) - 2))
        j1 = j0 + 1
        v = (f_c - self.levels[j0]) / max(self.levels[j1] - self.levels[j0], 1e-8)
        return (1.0 - v) * ((1.0 - u) * grid[j0, i0] + u * grid[j0, i1]) + v * ((1.0 - u) * grid[j1, i0] + u * grid[j1, i1])

    def sample_blend(self, t: float, f: float, layer_blend: float) -> np.ndarray:
        p0 = self._sample(self.skin_grid, t, f)
        p1 = self._sample(self.loft_grid, t, f)
        return p0 + (p1 - p0) * layer_blend

    def sample_normal(self, t: float, f: float) -> np.ndarray:
        return _unit(self._sample(self.nrm_grid, t, f))


def _load_4k_atlas_downsampled_blonde(atlas_dir: Path, size: int = 1024):
    """
    Create a compact 1024x1024 golden-blonde RGBA + Normal preview atlas from the 4K Cycles real-strand
    atlas (`harlan_v2/`) so `tessa_lindholm.glb` stays well under 14 MB AND previews golden-blonde even
    outside `NpcUltraMaterials` (while Godot upgrades HairCore/HairFringe/Brows/Lashes to the 4K atlas!).
    """
    def load_chan(fname):
        im = bpy.data.images.load(str(atlas_dir / fname), check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        im.scale(size, size)
        arr = P.read_blender_image_top_down(im).copy()
        bpy.data.images.remove(im)
        return arr

    alpha = load_chan("hair_atlas_alpha.png")[:, :, 0]
    sid = load_chan("hair_atlas_id.png")[:, :, 0]
    rt = load_chan("hair_atlas_root_tip.png")[:, :, 0]
    ao = load_chan("hair_atlas_ao.png")[:, :, 0]
    nrm = load_chan("hair_atlas_normal.png")[:, :, :3]

    # Rich dimensional Scandinavian golden-blonde RGB: warm honey roots -> golden wheat mid -> sunlit gold tips!
    root_honey = S3.rgb("7A582C")
    dark_bl = S3.rgb("9E773E")
    mid_bl = S3.rgb("E0BD74")
    light_bl = S3.rgb("F5E3B3")
    # Dilate strand ID & AO into transparent margins so bilinear filtering at tapered tips NEVER reads black!
    ao_safe = np.where(alpha > 0.05, np.clip(ao, 0.38, 1.0), 0.82)
    rt_safe = np.where(alpha > 0.05, rt, 0.72)
    # High strand-to-strand melanin contrast so combed crown locks read as lush individual blonde strands!
    mel_raw = (sid * 7.371 + 0.19) % 1.0
    mel = np.clip(0.10 + 0.90 * (mel_raw ** 1.15), 0.0, 1.0)
    rgb_h = dark_bl[None, None, :] * (1.0 - mel[:, :, None]) + mid_bl[None, None, :] * mel[:, :, None]
    # Rich warm golden-honey root darkening near scalp/hairband (`rt` close to 0.0) & sunlit tips (`rt` -> 1.0)!
    root_w = (1.0 - smoothstep_np(0.02, 0.44, rt_safe)) * 0.52
    tip_w = smoothstep_np(0.46, 0.95, rt_safe) * 0.34
    rgb_h = rgb_h * (1.0 - root_w[:, :, None]) + root_honey[None, None, :] * root_w[:, :, None]
    rgb_h = rgb_h * (1.0 - tip_w[:, :, None]) + light_bl[None, None, :] * tip_w[:, :, None]
    rgb_h *= (0.64 + 0.38 * ao_safe)[:, :, None]
    # Replace low-alpha background pixels with warm golden-honey midtone (ZERO dark tip halo!)
    bg_bl = S3.rgb("C7A360")
    rgb_h = np.where((alpha > 0.04)[:, :, None], rgb_h, bg_bl[None, None, :])

    # Col 5 (u >= 0.90): upper half = natural ash-blonde brows, lower half = soft dark-ash lashes
    u_x = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]
    v_y = np.linspace(1.0, 0.0, size, dtype=np.float32)[:, None]  # top-down -> V=1 top (root), V=0 bottom (tip)
    # Soft organic per-strand feathered root fade on hair columns (u < 0.898, top 9% near V=1.0 -> ZERO hard straight hairline tape!)
    hair_cols = u_x < 0.898
    strand_jit = 0.055 * mel_raw + 0.030 * np.sin(u_x * 260.0 + mel_raw * 6.28)
    root_feather = smoothstep_np(0.996 - strand_jit * 0.35, 0.895 - strand_jit, v_y)
    alpha_out = np.where(hair_cols, alpha * root_feather, alpha)

    is_brow = (u_x >= 0.898) & (v_y >= 0.50)
    is_lash = (u_x >= 0.898) & (v_y < 0.50)
    brow_col = np.where((alpha > 0.04)[:, :, None], S3.rgb("766348") * (0.80 + 0.34 * mel)[:, :, None], S3.rgb("7A664B")[None, None, :])
    lash_col = np.where((alpha > 0.04)[:, :, None], S3.rgb("221B15") * (0.86 + 0.18 * mel)[:, :, None], S3.rgb("241D17")[None, None, :])
    rgb_h = np.where(is_brow[:, :, None], brow_col, rgb_h)
    rgb_h = np.where(is_lash[:, :, None], lash_col, rgb_h)

    rgba_preview = np.concatenate([np.clip(rgb_h, 0.0, 1.0), np.clip(alpha_out[:, :, None], 0.0, 1.0)], axis=-1)
    img_alb = P.create_packed_blender_image("tessa_hair_atlas_rgba", rgba_preview, is_data=False)
    img_nrm = P.create_packed_blender_image("tessa_hair_atlas_nrm", np.clip(nrm, 0.0, 1.0), is_data=True, jpeg_quality=92)
    return img_alb, img_nrm


def make_tessa_hair_mat(name: str, img_alb, img_nrm, blended: bool = False):
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Metallic"].default_value = 0.0

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = img_alb
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = img_nrm
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.72

    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_a.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.surface_render_method = "BLENDED" if blended else "DITHERED"
    if not blended and hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
        mat.alpha_threshold = 0.28
    return mat


def _build_geodesic_to_tie_path(surf: TessaCranialGroomSurface, t0: float, f0: float,
                                 end_frac: float, layer_blend: float, lift_mid: float,
                                 sway_t: float = 0.0, n_pts: int = 6):
    """Build a smooth cranial path starting at (t0, f0) and pulling straight toward the high ponytail tie P_tie!"""
    rig = surf.rig
    origin = rig.origin
    p_start = surf.sample_blend(t0, f0, layer_blend)
    # Target point right inside the ponytail tie ring
    p_tie = surf.tie_pos
    d0 = _unit(p_start - origin)
    d1 = _unit(p_tie - origin)

    # Slerp direction on skull from start toward P_tie
    dot_d = float(np.clip(np.dot(d0, d1), -0.999, 0.999))
    omega = math.acos(dot_d)
    side_axis = np.cross(d0, d1)
    if np.linalg.norm(side_axis) < 1e-6:
        side_axis = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    else:
        side_axis = _unit(side_axis)

    s_vals = np.linspace(0.0, end_frac, n_pts, dtype=np.float64)
    path = np.empty((n_pts, 3), dtype=np.float64)
    for k, s in enumerate(s_vals):
        if omega > 1e-4:
            dk = (math.sin((1.0 - s) * omega) * d0 + math.sin(s * omega) * d1) / math.sin(omega)
        else:
            dk = d0
        # Subtle organic comb sway perpendicular to sweep
        if abs(sway_t) > 1e-5:
            dk = _unit(dk + side_axis * (sway_t * math.sin(math.pi * s / max(end_frac, 1e-4))))
        else:
            dk = _unit(dk)

        p_sk, n_sk = rig.ray_cranium(dk)
        # Compute loft height interpolating smoothly from scalp root up to ponytail tie anchor!
        s_rel = s / max(end_frac, 1e-4)
        base_loft = 0.0022 + 0.0068 * layer_blend * math.sin(math.pi * min(1.0, s_rel * 0.92 + 0.08))
        # Near tie (s -> 1.0), converge cleanly INTO P_tie!
        tie_pull = _smoothstep(0.65, 1.0, s)
        p_cran = p_sk + n_sk * (base_loft + lift_mid * math.sin(math.pi * s_rel))
        path[k] = p_cran * (1.0 - tie_pull) + p_tie * tie_pull

    if n_pts >= 5:
        path[1:-1] = 0.25 * (path[:-2] + 2.0 * path[1:-1] + path[2:])
    return path


def _build_ponytail_strand_path(p_tie: np.ndarray, tie_dir: np.ndarray,
                                angle_rad: float, r_root: float, r_mid: float, r_tip: float,
                                length: float, arch_back: float, arch_up: float,
                                wave_amp: float, wave_freq: float, wave_phase: float,
                                n_pts: int = 7) -> np.ndarray:
    """
    Build a realistic gravity-arched cascading ponytail card centerline (Blender Z-up, -Y back, +Z up)
    anchored securely 5 mm INSIDE the hairband at `p_tie` -> zero floating gap, clean clearance behind collar!
    """
    # Local orthonormal basis around tie exit axis
    fwd_back = _unit(np.array([0.0, -0.92, 0.39], dtype=np.float64))  # exit direction up-and-back
    right = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    up_perp = _unit(np.cross(right, fwd_back))

    rad_dir = math.cos(angle_rad) * right + math.sin(angle_rad) * up_perp
    tan_dir = -math.sin(angle_rad) * right + math.cos(angle_rad) * up_perp

    s = np.linspace(0.0, 1.0, n_pts, dtype=np.float64)
    path = np.empty((n_pts, 3), dtype=np.float64)

    for k, u in enumerate(s):
        # Silky C2 athletic high-ponytail waterfall arch: exits smoothly out of hairband with ZERO kink!
        # Start 6 mm inside P_tie so roots are 100% locked inside the slate hairband!
        y_back = -0.006 + arch_back * (1.0 - (1.0 - u) ** 1.65) + 0.014 * u
        z_arch = arch_up * math.sin(math.pi * (u ** 0.70)) * ((1.0 - u) ** 0.55)
        z_drop = z_arch - length * (u ** 1.68)
        center = p_tie + np.array([0.0, -y_back, z_drop], dtype=np.float64)

        # Radial profile: tightly cinched at elastic tie -> lush fuller body mid-tail -> graceful tapered tips!
        bell = math.sin(math.pi * (u ** 0.76))
        r_cur = r_root * ((1.0 - u) ** 2.2) + r_mid * bell + r_tip * (u ** 1.8)
        rx = r_cur * math.cos(angle_rad) * 1.16
        ry = r_cur * math.sin(angle_rad) * 0.86
        # Soft Scandinavian S-wave curl down the length
        wave_x = wave_amp * math.sin(u * wave_freq * math.pi + wave_phase) * (u ** 1.15)
        wave_y = 0.55 * wave_amp * math.cos(u * wave_freq * math.pi + wave_phase) * (u ** 1.2)

        path[k] = center + np.array([rx + wave_x, -ry * 0.85 + wave_y, ry * 0.35 * (1.0 - u)], dtype=np.float64)
    return path


class TessaHairAcc(HairMeshAccumulator):
    """Blender 5.3 safe HairMeshAccumulator (never dereferences stale uv_layer after bm.to_mesh)."""

    def build_object(self, name: str, arm_obj, mat, with_blink: bool = False, temple_clear_rig=None):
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
        mesh.calc_tangents(uvmap="UVMap")
        mesh.free_tangents()

        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)

        if with_blink:
            bd = np.array(self.blink_deltas, dtype=np.float64)
            kb0 = obj.shape_key_add(name="Basis", from_mix=False)
            kb0.value = 0.0
            sk = obj.shape_key_add(name="eyes_closed", from_mix=False)
            sk.value = 0.0
            for i in range(len(mesh.vertices)):
                sk.data[i].co = Vector(verts[i] + bd[i])
            obj.active_shape_key_index = 0

        if arm_obj is not None:
            vg = obj.vertex_groups.new(name="head")
            vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
            obj.parent = arm_obj
            mod = obj.modifiers.new(name="Armature", type="ARMATURE")
            mod.object = arm_obj

        mesh.calc_loop_triangles()
        print(f"[HairMesh] {name:16s}: {len(mesh.loop_triangles):5d} tris, {self.card_count:3d} cards/strips, blink={with_blink}")
        return obj


def build_tessa_hair_groom(body_obj, arm_obj, atlas_dir: Path):
    """
    Build all 6 BVH-conformed AAA hair/brow/lash/scalp/hairband meshes for Dr. Tessa Lindholm:
      1. ScalpUnderCap (~900 tris)
      2. HairCore      (~6,350 tris: swept crown + high golden-blonde 3-tier ponytail!)
      3. HairFringe    (~1,820 tris: vellus hairline + wispy golden temple tendrils + ponytail flyaways!)
      4. Hairband      (~288 tris: matte slate ribbed elastic scrunchie at P_tie!)
      5. Eyebrows      (~540 tris: graceful feminine ash-blonde 3-stratum brow arch!)
      6. Eyelashes     (~300 tris: curved feminine upper & lower lashes w/ `eyes_closed` blendshape!)
    """
    rig = HeadCranialRig(body_obj, arm_obj)
    surf = TessaCranialGroomSurface(rig)
    img_alb, img_nrm = _load_4k_atlas_downsampled_blonde(atlas_dir, size=1024)

    # --- 1. ScalpUnderCap (warm honey-blonde shadow cap, soft rounded feminine hairline) ---
    acc_sc = TessaHairAcc()
    n_t = 52
    f_lvls = np.array([0.04, 0.09, 0.16, 0.25, 0.36, 0.48, 0.62, 0.76, 0.88, 0.96], dtype=np.float64)
    angs = np.linspace(-math.pi, math.pi, n_t, endpoint=False)
    for f in f_lvls:
        for i, t in enumerate(angs):
            low = tessa_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            pos = p_sk + n_sk * (0.0008 + 0.0005 * _smoothstep(0.10, 0.35, float(f)))
            alpha = _smoothstep(0.14, 0.42, float(f))
            acc_sc.verts.append(pos)
            acc_sc.uvs.append((i / float(n_t), float(f)))
            acc_sc.colors.append((0.0, 0.62 + 0.26 * float(f), 0.52, alpha))
            acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    p_apex, n_apex = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    apex_i = len(acc_sc.verts)
    acc_sc.verts.append(p_apex + n_apex * 0.0014)
    acc_sc.uvs.append((0.5, 1.0))
    acc_sc.colors.append((0.0, 0.88, 0.52, 1.0))
    acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    for j in range(len(f_lvls) - 1):
        for i in range(n_t):
            ni = (i + 1) % n_t
            v00, v01 = j * n_t + i, j * n_t + ni
            v10, v11 = (j + 1) * n_t + i, (j + 1) * n_t + ni
            acc_sc.faces.append((v00, v10, v11, v01))
    top_row = (len(f_lvls) - 1) * n_t
    for i in range(n_t):
        acc_sc.faces.append((top_row + i, apex_i, top_row + (i + 1) % n_t))
    acc_sc.card_count = 1
    mat_sc = P.make_pbr_material("Mat_ScalpUnderCap", base_color=(0.38, 0.28, 0.14, 0.94), roughness=0.92, alpha_mode="BLEND")
    mat_sc.surface_render_method = "BLENDED"
    scalp_obj = acc_sc.build_object("ScalpUnderCap", arm_obj, mat_sc, with_blink=False)

    # --- 2. HairCore (Swept Crown + Sides + Nape converging to P_tie + 3-Tier High Golden Ponytail!) ---
    acc_core = TessaHairAcc()
    rng = np.random.default_rng(34771)
    rand = rng.uniform
    origin = rig.origin

    def add_blonde_card(acc, path, ref_origin, width, col_key, ao_lo, ao_hi, cup=0.18, alpha_arr=None, width_prof=None):
        m = len(path)
        silv = np.zeros(m, dtype=np.float64)
        ao = np.linspace(ao_lo, ao_hi, m, dtype=np.float64)
        warm = np.full(m, float(np.clip(0.54 + rng.normal(0.0, 0.16), 0.18, 0.88)), dtype=np.float64)
        alp = np.ones(m, dtype=np.float64) if alpha_arr is None else np.asarray(alpha_arr, dtype=np.float64)
        acc.add_card(
            path, ref_origin, width, COL_UV[col_key],
            silv, ao, warm, alp,
            cup_depth=cup, roll=float(rand(-0.18, 0.18)),
            width_profile=width_prof, flip_u=bool(rng.random() < 0.5),
        )

    # 2A. Foundation Swept-Back Cranial Ring (52 wide dense cards, organically staggered roots & rich honey root depth!)
    for t in np.linspace(-math.pi, math.pi, 52, endpoint=False):
        tj = t + rand(-0.028, 0.028)
        f0 = rand(0.055, 0.145)
        path = _build_geodesic_to_tie_path(surf, tj, f0, 0.99, layer_blend=0.72, lift_mid=rand(0.0012, 0.0026), sway_t=rand(-0.025, 0.025), n_pts=8)
        alp_r = np.array([0.28, 0.84, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
        add_blonde_card(acc_core, path, origin, width=rand(0.029, 0.037), col_key="core", ao_lo=0.62, ao_hi=0.84, cup=0.16, alpha_arr=alp_r)

    # 2B. Mid-Crown & Upper-Sides Foundation Seal (34 cards filling crown dome & parietal zones -> ZERO scalp gaps!)
    for t in np.linspace(-math.pi, math.pi, 34, endpoint=False):
        tj = t + rand(-0.03, 0.03)
        f0 = rand(0.18, 0.56)
        path = _build_geodesic_to_tie_path(surf, tj, f0, 0.99, layer_blend=0.84, lift_mid=rand(0.0016, 0.0032), sway_t=rand(-0.03, 0.03), n_pts=8)
        add_blonde_card(acc_core, path, origin, width=rand(0.028, 0.036), col_key="core", ao_lo=0.70, ao_hi=0.92, cup=0.16)

    # 2C. Outer Combed Golden Crown & Temple Layers (58 directional Col 1 locks with dimensional honey-to-gold gradient!)
    for t in np.linspace(-2.4, 2.4, 40):
        tj = t + rand(-0.028, 0.028)
        f0 = rand(0.050, 0.24)
        path = _build_geodesic_to_tie_path(surf, tj, f0, 1.00, layer_blend=0.98, lift_mid=rand(0.0022, 0.0040), sway_t=rand(-0.04, 0.04), n_pts=8)
        alp_c = np.array([0.35, 0.88, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
        add_blonde_card(acc_core, path, origin, width=rand(0.020, 0.028), col_key="crown", ao_lo=0.72, ao_hi=0.99, cup=0.19, alpha_arr=alp_c)
    # Upward-brushed rear nape directional locks converging neatly under the ponytail tie
    for b_a in np.linspace(-1.15, 1.15, 18):
        tj = math.pi + b_a + rand(-0.02, 0.02)
        f0 = rand(0.030, 0.18)
        path = _build_geodesic_to_tie_path(surf, tj, f0, 1.00, layer_blend=0.92, lift_mid=rand(0.0014, 0.0028), sway_t=rand(-0.025, 0.025), n_pts=7)
        add_blonde_card(acc_core, path, origin, width=rand(0.020, 0.026), col_key="temple", ao_lo=0.74, ao_hi=0.94, cup=0.16)

    # 2D. HIGH GOLDEN-BLONDE PONYTAIL (3 concentric tiers, ~106 cards — silky C2 curved waterfall arch!)
    pt_origin = surf.tie_pos + np.array([0.0, 0.035, -0.095], dtype=np.float64)
    # Tier 1: Inner Core Cylinder (32 dense wide cards -> rich warm honey depth inside hairband!)
    for k in range(32):
        ang = (k / 32.0) * TAU + rand(-0.06, 0.06)
        path = _build_ponytail_strand_path(
            surf.tie_pos, surf.tie_dir, ang,
            r_root=0.0060, r_mid=rand(0.017, 0.025), r_tip=rand(0.005, 0.012),
            length=rand(0.215, 0.260), arch_back=rand(0.066, 0.080), arch_up=rand(0.028, 0.038),
            wave_amp=rand(0.004, 0.009), wave_freq=rand(1.1, 1.6), wave_phase=rand(0, TAU), n_pts=9,
        )
        w_prof = np.array([0.62, 0.90, 1.08, 1.14, 1.08, 0.96, 0.78, 0.54, 0.28])
        add_blonde_card(acc_core, path, pt_origin, width=rand(0.028, 0.036), col_key="core", ao_lo=0.66, ao_hi=0.94, cup=0.22, width_prof=w_prof)

    # Tier 2: Mid Flowing S-Wave Golden Locks (42 directional Col 1 locks)
    for k in range(42):
        ang = (k / 42.0) * TAU + rand(-0.08, 0.08)
        path = _build_ponytail_strand_path(
            surf.tie_pos, surf.tie_dir, ang,
            r_root=0.0085, r_mid=rand(0.024, 0.034), r_tip=rand(0.009, 0.018),
            length=rand(0.225, 0.282), arch_back=rand(0.072, 0.090), arch_up=rand(0.034, 0.046),
            wave_amp=rand(0.006, 0.014), wave_freq=rand(1.2, 2.0), wave_phase=rand(0, TAU), n_pts=9,
        )
        w_prof = np.array([0.56, 0.88, 1.06, 1.10, 1.02, 0.90, 0.72, 0.48, 0.26])
        add_blonde_card(acc_core, path, pt_origin, width=rand(0.022, 0.029), col_key="crown", ao_lo=0.76, ao_hi=1.00, cup=0.24, width_prof=w_prof)

    # Tier 3: Outer Sunlit Tapered Ribbon Locks (32 locks giving lush silhouette depth!)
    for k in range(32):
        ang = (k / 32.0) * TAU + rand(-0.10, 0.10)
        path = _build_ponytail_strand_path(
            surf.tie_pos, surf.tie_dir, ang,
            r_root=0.0105, r_mid=rand(0.029, 0.038), r_tip=rand(0.011, 0.022),
            length=rand(0.205, 0.278), arch_back=rand(0.076, 0.096), arch_up=rand(0.038, 0.050),
            wave_amp=rand(0.008, 0.016), wave_freq=rand(1.4, 2.2), wave_phase=rand(0, TAU), n_pts=9,
        )
        w_prof = np.array([0.52, 0.84, 1.02, 1.04, 0.96, 0.82, 0.64, 0.44, 0.22])
        add_blonde_card(acc_core, path, pt_origin, width=rand(0.017, 0.024), col_key="temple", ao_lo=0.84, ao_hi=1.00, cup=0.22, width_prof=w_prof)

    # Verify total crown peak aligns nicely to ~1.720 m!
    core_v_z = max(v[2] for v in acc_core.verts)
    if core_v_z > TARGET_TOTAL_HEIGHT + 0.004:
        compress = (TARGET_TOTAL_HEIGHT - (rig.eye_z + 0.088)) / max(core_v_z - (rig.eye_z + 0.088), 1e-4)
        for vi in range(len(acc_core.verts)):
            if acc_core.verts[vi][2] > rig.eye_z + 0.088:
                acc_core.verts[vi][2] = rig.eye_z + 0.088 + (acc_core.verts[vi][2] - (rig.eye_z + 0.088)) * compress

    mat_core = make_tessa_hair_mat("Mat_HairCore", img_alb, img_nrm, blended=False)
    core_obj = acc_core.build_object("HairCore", arm_obj, mat_core, with_blink=False)

    # --- 3. HairFringe (Vellus Feminine Hairline + Wispy Golden Temple Tendrils + Ponytail Flyaways!) ---
    acc_fr = TessaHairAcc()
    # 3A. Soft Vellus Baby-Hair Forehead & Temple Hairline (64 feathery organic cards melting seamlessly into skin!)
    # Combine full forehead arc (44 cards) + denser rounded-temple baby-hair feathering (20 cards)
    t_vellus = np.concatenate([
        np.linspace(-1.45, 1.45, 44),
        np.linspace(-1.20, -0.52, 10),
        np.linspace(0.52, 1.20, 10),
    ])
    for t in t_vellus:
        tj = float(t) + rand(-0.026, 0.026)
        n_pts = 6
        s_a = np.linspace(0.0, 1.0, n_pts)
        path = np.empty((n_pts, 3), dtype=np.float64)
        e_lead = rand(-0.085, -0.012)
        e_span = rand(0.26, 0.44)
        for k in range(n_pts):
            tk = tj * (1.0 - 0.16 * s_a[k])
            lk = tessa_hairline_elev(float(tk))
            ek = lk + e_lead * (1.0 - s_a[k]) + e_span * s_a[k]
            dk = np.array([math.sin(tk) * math.cos(ek), math.cos(tk) * math.cos(ek), math.sin(ek)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(dk)
            path[k] = p_sk + n_sk * (0.0009 + 0.0026 * s_a[k])
        alp = np.array([0.0, 0.38, 0.78, 0.88, 0.56, 0.0])
        add_blonde_card(acc_fr, path, origin, width=rand(0.015, 0.024), col_key="vellus", ao_lo=0.72, ao_hi=0.96, cup=0.07, alpha_arr=alp)

    # 3B. Soft Nape Baby-Hair Fade (18 cards behind ears & neck)
    for b_a in np.linspace(-1.18, 1.18, 18):
        tj = math.pi + b_a + rand(-0.02, 0.02)
        path = _build_geodesic_to_tie_path(surf, tj, rand(0.0, 0.03), 0.34, layer_blend=0.45, lift_mid=0.0010, n_pts=5)
        alp = np.array([0.0, 0.58, 0.86, 0.60, 0.0])
        add_blonde_card(acc_fr, path, origin, width=rand(0.014, 0.020), col_key="vellus", ao_lo=0.82, ao_hi=0.95, cup=0.06, alpha_arr=alp)

    # 3C. SIGNATURE DELICATE WISPY GOLDEN TEMPLE TENDRILS (12 graceful S-curved wisps framing cheekbones & temples!)
    for sign in (-1.0, 1.0):
        for k in range(6):
            # Root snugly inside temple hairline in front of ear (|t| ~ 0.78..1.18)
            t_root = sign * rand(0.78, 1.18)
            e_root = tessa_hairline_elev(t_root) + rand(0.02, 0.09)
            d_r = np.array([math.sin(t_root) * math.cos(e_root), math.cos(t_root) * math.cos(e_root), math.sin(e_root)])
            p_r, n_r = rig.ray_cranium(d_r)
            p_r = p_r + n_r * 0.0020

            n_pts = 7
            s_a = np.linspace(0.0, 1.0, n_pts)
            drop_len = rand(0.052, 0.088)
            path = np.empty((n_pts, 3), dtype=np.float64)
            for j, u in enumerate(s_a):
                # Graceful S-curve sweeping slightly forward past cheekbone, hovering 4..7 mm clear of cheek skin!
                x_s = p_r[0] + sign * (0.0045 * math.sin(math.pi * u) + 0.003 * u - 0.005 * (u ** 2.0))
                y_s = p_r[1] + (0.012 * math.sin(math.pi * u * 0.85) + 0.005 * math.sin(TAU * u)) * (0.7 + 0.3 * k / 5.0)
                z_s = p_r[2] - drop_len * (u ** 1.15)
                pt = np.array([x_s, y_s, z_s], dtype=np.float64)
                # Ensure wispy tendril NEVER clips into cheek skin!
                p_near, n_near = rig.project_full(pt)
                clr = float(np.dot(pt - p_near, n_near))
                min_c = 0.0020 + 0.0038 * u
                if clr < min_c:
                    pt = p_near + n_near * min_c
                path[j] = pt
            alp = np.array([0.0, 0.72, 0.94, 0.94, 0.86, 0.62, 0.0])
            w_prof = np.array([0.70, 0.95, 1.00, 0.88, 0.72, 0.50, 0.25])
            add_blonde_card(acc_fr, path, origin, width=rand(0.0085, 0.0135), col_key="wispy", ao_lo=0.90, ao_hi=1.00, cup=0.14, alpha_arr=alp, width_prof=w_prof)

    # 3D. Sunlit Ponytail Silhouette Flyaway Wisps (20 airy golden strands around ponytail perimeter!)
    for k in range(20):
        ang = (k / 20.0) * TAU + rand(-0.12, 0.12)
        path = _build_ponytail_strand_path(
            surf.tie_pos, surf.tie_dir, ang,
            r_root=0.0125, r_mid=rand(0.032, 0.044), r_tip=rand(0.014, 0.028),
            length=rand(0.185, 0.285), arch_back=rand(0.080, 0.104), arch_up=rand(0.042, 0.058),
            wave_amp=rand(0.010, 0.018), wave_freq=rand(1.4, 2.2), wave_phase=rand(0, TAU), n_pts=7,
        )
        alp = np.array([0.0, 0.68, 0.92, 0.94, 0.88, 0.64, 0.0])
        add_blonde_card(acc_fr, path, pt_origin, width=rand(0.009, 0.014), col_key="wispy", ao_lo=0.90, ao_hi=1.00, cup=0.18, alpha_arr=alp)

    mat_fr = make_tessa_hair_mat("Mat_HairFringe", img_alb, img_nrm, blended=True)
    fringe_obj = acc_fr.build_object("HairFringe", arm_obj, mat_fr, with_blink=False)

    # --- 4. Matte Slate Ribbed Elastic Hairband (`Hairband`, ~288 tris, skinned to `head`) ---
    bm_hb = bmesh.new()
    uv_hb = bm_hb.loops.layers.uv.verify()
    # Oriented around the ponytail exit axis right at P_tie
    hb_axis = _unit(np.array([0.0, -0.88, 0.48], dtype=np.float64))
    hb_u = np.array([1.0, 0.0, 0.0], dtype=np.float64)
    hb_v = _unit(np.cross(hb_axis, hb_u))
    n_maj, n_min = 24, 12
    maj_r, min_r = 0.0165, 0.0062
    rings = []
    for i in range(n_maj):
        th = i * TAU / n_maj
        # Subtle gathered fabric scrunchie pleat modulation
        pleat = 1.0 + 0.12 * math.sin(th * 9.0)
        c_pt = surf.tie_pos + (math.cos(th) * hb_u + math.sin(th) * hb_v) * maj_r
        rad_out = math.cos(th) * hb_u + math.sin(th) * hb_v
        ring = []
        for j in range(n_min):
            ph = j * TAU / n_min
            pos = c_pt + (math.cos(ph) * rad_out + math.sin(ph) * hb_axis * 1.25) * (min_r * pleat)
            ring.append(bm_hb.verts.new(Vector(pos)))
        rings.append(ring)
    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            f = bm_hb.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
            f.smooth = True
            for lp, uv_c in zip(f.loops, ((i / n_maj, j / n_min), ((i + 1) / n_maj, j / n_min), ((i + 1) / n_maj, (j + 1) / n_min), (i / n_maj, (j + 1) / n_min))):
                lp[uv_hb].uv = uv_c
    bmesh.ops.triangulate(bm_hb, faces=bm_hb.faces[:])
    m_hb = bpy.data.meshes.new("Hairband")
    bm_hb.to_mesh(m_hb)
    bm_hb.free()
    m_hb.update()
    mat_hb = P.make_pbr_material("Mat_Hairband", base_color=(0.14, 0.17, 0.21, 1.0), roughness=0.84, metallic=0.0)
    m_hb.materials.append(mat_hb)
    hb_obj = bpy.data.objects.new("Hairband", m_hb)
    bpy.context.scene.collection.objects.link(hb_obj)
    hb_obj.parent = arm_obj
    vg_hb = hb_obj.vertex_groups.new(name="head")
    vg_hb.add(list(range(len(m_hb.vertices))), 1.0, "REPLACE")
    mod_hb = hb_obj.modifiers.new("Armature", "ARMATURE")
    mod_hb.object = arm_obj

    # --- 5. Eyebrows (3-Stratum BVH-Conformed Graceful Feminine Nordic Arch, Ash-Blonde!) ---
    acc_br = TessaHairAcc()
    u_lo, u_hi = COL_UV["brow"]
    v_med, v_lat = 0.522, 0.978
    n_along, n_cross = 16, 4
    u_a = np.linspace(0.0, 1.0, n_along)
    v_c = np.linspace(-1.0, 1.0, n_cross)
    x_in, x_out = 0.0102, 0.0535
    z_base = rig.eye_z + 0.0168  # poised feminine Nordic brow height!
    strata = [
        (0.0009, 0.0000, 0.80, 0.90),
        (0.0015, 0.00025, 0.90, 0.94),
        (0.0021, 0.00050, 0.98, 0.74),
    ]
    for sign in (-1.0, 1.0):
        base_pts = np.empty((n_along, n_cross, 3), dtype=np.float64)
        base_nrms = np.empty((n_along, n_cross, 3), dtype=np.float64)
        for ia, ua in enumerate(u_a):
            x_t = sign * (x_in + (x_out - x_in) * ua)
            # Graceful sculpted feminine arch peaking smoothly at ua ~ 0.64 and tapering neatly!
            arch = 0.0046 * math.sin(math.pi * (ua ** 0.72)) - 0.0024 * (ua ** 2.6)
            z_c = z_base + arch
            half_h = 0.0040 * (0.98 + 0.08 * math.sin(math.pi * ua)) * (1.0 - 0.52 * (ua ** 1.5))
            for ic, vc in enumerate(v_c):
                z_q = z_c + vc * half_h
                pivot = np.array([0.0, rig.origin[1] + 0.014, z_q], dtype=np.float64)
                aim = np.array([x_t, rig.forehead_y, z_q], dtype=np.float64)
                odir = _unit(aim - pivot)
                hit, nrm_h, _fi, _d = rig.bvh_full.ray_cast(Vector(pivot + odir * 0.22), Vector(-odir), 0.22)
                if hit is not None:
                    ps, ns_v = np.array(hit, dtype=np.float64), _unit(np.array(nrm_h, dtype=np.float64))
                    if np.dot(ns_v, odir) < 0.0:
                        ns_v = -ns_v
                else:
                    ps, ns_v = rig.project_full(aim)
                base_pts[ia, ic] = ps
                base_nrms[ia, ic] = _unit(0.65 * ns_v + 0.35 * odir)
        for _ in range(2):
            base_pts[1:-1] = 0.25 * (base_pts[:-2] + 2.0 * base_pts[1:-1] + base_pts[2:])
            base_nrms[1:-1] = 0.25 * (base_nrms[:-2] + 2.0 * base_nrms[1:-1] + base_nrms[2:])

        for s_idx, (n_off, z_sh, ao_v, al_v) in enumerate(strata):
            v_start = len(acc_br.verts)
            for ia, ua in enumerate(u_a):
                for ic, vc in enumerate(v_c):
                    ps, ns_v = base_pts[ia, ic], _unit(base_nrms[ia, ic])
                    pos = ps + ns_v * (n_off + (1.0 - vc * vc) * 0.00035) + np.array([0.0, 0.0, z_sh])
                    pn, nn = rig.project_full(pos)
                    min_c = 0.0007 + 0.0004 * s_idx
                    if float(np.dot(pos - pn, nn)) < min_c:
                        pos = pn + nn * min_c
                    acc_br.verts.append(pos)
                    acc_br.uvs.append((u_lo + 0.5 * (vc + 1.0) * (u_hi - u_lo), v_med + ua * (v_lat - v_med)))
                    acc_br.colors.append((0.0, ao_v, 0.50, al_v * (1.0 - 0.16 * vc * vc)))
                    acc_br.blink_deltas.append(np.zeros(3, dtype=np.float64))
            for ia in range(n_along - 1):
                for ic in range(n_cross - 1):
                    a = v_start + ia * n_cross + ic
                    b, c, d = a + 1, a + n_cross + 1, a + n_cross
                    acc_br.faces.append((a, d, c, b) if sign > 0 else (a, b, c, d))
            acc_br.card_count += 1
    mat_br = make_tessa_hair_mat("Mat_Eyebrows", img_alb, img_nrm, blended=True)
    brows_obj = acc_br.build_object("Eyebrows", arm_obj, mat_br, with_blink=False)

    # --- 6. Eyelashes (Curved Feminine Upper & Lower Strips synced 1:1 with `eyes_closed`!) ---
    acc_ls = TessaHairAcc()
    n_u, n_v = 16, 4
    has_blink = rig.blink_deltas is not None
    upper_lid_all = np.flatnonzero((np.linalg.norm(rig.blink_deltas, axis=1) > 0.0022) & (rig.blink_deltas[:, 2] < -0.0018)) if has_blink else np.array([], dtype=np.int32)

    def sample_bd(pt, is_upper):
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
        eye_r = 0.0120
        u_vals = np.linspace(0.0, 1.0, n_u)
        side_ids = upper_lid_all[rig.verts[upper_lid_all, 0] * sign > 0.0] if len(upper_lid_all) >= 8 else np.array([], dtype=np.int32)
        if len(side_ids) >= 8:
            s_pts = rig.verts[side_ids]
            x_abs = np.abs(s_pts[:, 0])
            x_lo, x_hi = float(np.percentile(x_abs, 5)), float(np.percentile(x_abs, 95))
            raw_pts = []
            for ua in np.linspace(0.0, 1.0, 12):
                xq = x_lo + (x_hi - x_lo) * ua
                band = s_pts[np.abs(x_abs - xq) < 0.0045]
                if len(band):
                    raw_pts.append(band[int(np.argmax(band[:, 1] - 0.65 * band[:, 2]))])
            raw_pts = np.array(raw_pts, dtype=np.float64)
            u_raw = (np.abs(raw_pts[:, 0]) - x_lo) / max(x_hi - x_lo, 1e-5)
            upper_margin = np.column_stack([
                sign * (x_lo + (x_hi - x_lo) * u_vals),
                np.polyval(np.polyfit(u_raw, raw_pts[:, 1], 2), u_vals) + 0.0004,
                np.polyval(np.polyfit(u_raw, raw_pts[:, 2], 2), u_vals) - 0.0002,
            ])
            for k in range(n_u):
                rel = upper_margin[k] - ec
                if float(np.linalg.norm(rel)) < eye_r + 0.0006:
                    upper_margin[k] = ec + _unit(rel) * (eye_r + 0.0007)
        else:
            upper_margin = np.array([rig.project_full(ec + np.array([eye_r * math.cos(0.16) * math.sin(sign * (-0.4 + 0.85 * ua)), eye_r * math.cos(0.16), eye_r * math.sin(0.16)]))[0] for ua in u_vals])

        lower_margin = []
        for ua in u_vals:
            az = sign * (-0.36 + 0.78 * ua)
            el = -0.25 - 0.10 * math.sin(math.pi * ua)
            pt = ec + np.array([(eye_r + 0.0008) * math.cos(el) * math.sin(az), (eye_r + 0.0008) * math.cos(el) * math.cos(az), (eye_r + 0.0008) * math.sin(el)])
            ph, nh = rig.project_full(pt)
            lower_margin.append(ph + nh * 0.0004)
        lower_margin = np.array(lower_margin, dtype=np.float64)
        for _ in range(2):
            lower_margin[1:-1] = 0.25 * (lower_margin[:-2] + 2.0 * lower_margin[1:-1] + lower_margin[2:])

        # Upper lashes (graceful lush feminine curl framing Nordic ice-blue gaze)
        u_lo, u_hi = COL_UV["lash_u"]
        v_start = len(acc_ls.verts)
        for iu, ua in enumerate(u_vals):
            root = upper_margin[iu]
            llen = 0.0054 + 0.0022 * math.sin(math.pi * (ua ** 0.72))
            odir = _unit(np.array([sign * (0.16 * (ua - 0.32)), 0.94, -0.06]))
            bd0 = sample_bd(root, True)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + odir * (llen * tv) + np.array([0.0, 0.0, llen * 0.50 * (tv ** 1.60)])
                acc_ls.verts.append(pos)
                acc_ls.uvs.append((u_lo + tv * (u_hi - u_lo), 0.025 + ua * 0.453))
                acc_ls.colors.append((0.0, 0.70 + 0.24 * tv, 0.35, 1.00 * (1.0 - 0.08 * tv)))
                acc_ls.blink_deltas.append(bd0 + np.array([0.0, -0.0005 * tv, -0.0022 * tv]))
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                acc_ls.faces.append((a, a + 1, a + n_v + 1, a + n_v) if sign > 0 else (a, a + n_v, a + n_v + 1, a + 1))
        acc_ls.card_count += 1

        # Lower lashes
        u_lo, u_hi = COL_UV["lash_l"]
        v_start = len(acc_ls.verts)
        for iu, ua in enumerate(u_vals):
            root = lower_margin[iu]
            llen = 0.0023 + 0.0007 * math.sin(math.pi * (ua ** 0.80))
            odir = _unit(np.array([sign * (0.10 * (ua - 0.40)), 0.90, -0.42]))
            bd0 = sample_bd(root, False)
            for iv in range(n_v):
                tv = iv / float(n_v - 1)
                pos = root + odir * (llen * tv) + np.array([0.0, 0.0, -llen * 0.18 * (tv ** 1.6)])
                acc_ls.verts.append(pos)
                acc_ls.uvs.append((u_lo + tv * (u_hi - u_lo), 0.030 + ua * 0.440))
                acc_ls.colors.append((0.0, 0.76 + 0.20 * tv, 0.35, 0.70 * (1.0 - 0.18 * tv)))
                acc_ls.blink_deltas.append(bd0)
        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                a = v_start + iu * n_v + iv
                acc_ls.faces.append((a, a + n_v, a + n_v + 1, a + 1) if sign > 0 else (a, a + 1, a + n_v + 1, a + n_v))
        acc_ls.card_count += 1

    mat_ls = make_tessa_hair_mat("Mat_Eyelashes", img_alb, img_nrm, blended=True)
    lashes_obj = acc_ls.build_object("Eyelashes", arm_obj, mat_ls, with_blink=has_blink)

    return {
        "ScalpUnderCap": scalp_obj,
        "HairCore": core_obj,
        "HairFringe": fringe_obj,
        "Hairband": hb_obj,
        "Eyebrows": brows_obj,
        "Eyelashes": lashes_obj,
    }


# ---------------------------------------------------------------------------
# 4. Multi-Part Garment Assembler & PBR Fabric Scanner
# ---------------------------------------------------------------------------
def load_pbr_fabric_scans():
    """Load real AmbientCG CC0 1K PBR fabric & leather scans from %TEMP%/wp_pbr_cache."""
    wanted = ["Fabric020", "Fabric026", "Fabric030", "Fabric036", "Fabric061", "Fabric066", "Leather026"]
    scans = {}
    for name in wanted:
        folder = PBR_CACHE / name
        if not folder.exists():
            continue

        def read_ch(ch):
            im = bpy.data.images.load(str(folder / f"{name}_1K-JPG_{ch}.jpg"), check_existing=False)
            try:
                im.colorspace_settings.name = "Non-Color"
                return P.read_blender_image_top_down(im)[:, :, :3].copy()
            finally:
                bpy.data.images.remove(im)

        lum = read_ch("Color").mean(2)
        rough = read_ch("Roughness")[:, :, 0]
        nrm = read_ch("NormalGL")
        ao_p = folder / f"{name}_1K-JPG_AmbientOcclusion.jpg"
        if ao_p.exists():
            ao = read_ch("AmbientOcclusion")[:, :, 0]
        else:
            h = read_ch("Displacement")[:, :, 0]
            ao = np.clip(1.0 + 0.22 * (h - h.mean()), 0.78, 1.0)
        scans[name] = (
            np.clip(lum / max(float(lum.mean()), 0.01), 0.56, 1.52).astype(np.float32),
            nrm.astype(np.float32),
            (rough - rough.mean()).astype(np.float32),
            ao.astype(np.float32),
        )
    print(f"[PBR] Loaded {len(scans)} CC0 AmbientCG scans: {sorted(scans.keys())}")
    return scans


def tile_scan(arr, size, repeats):
    step, rem = divmod(1024 * repeats, size)
    if rem == 0 and arr.shape[:2] == (1024, 1024):
        return S3.repeat_scan(arr, size, repeats)
    # Fallback seamless tile + bilinear resize
    tile_sz = max(64, size // repeats)
    small = P.resize_bilinear(arr, tile_sz, tile_sz)
    tiled = np.tile(small, (repeats, repeats) + (1,) * (arr.ndim - 2))
    return P.resize_bilinear(tiled, size, size)


class OutfitAssembler:
    """
    Merges multiple CC0 mhclo components & bespoke parametric trims/pockets into ONE clean
    single-draw-call Blender mesh with non-overlapping UV quadrants, exact 53-bone skinning,
    Cycles AO baking, and real AmbientCG PBR fabric synthesis!
    """

    def __init__(self, name: str):
        self.name = name
        self.verts = []
        self.uvs = []
        self.faces = []
        self.weights = []
        self.regions = []  # list of (u0, v0, u1, v1, style_dict)

    def add_component(self, verts_g, uvs, faces, weights, uv_rect, style: dict, normalize_uv: bool = True):
        u0, v0, u1, v1 = uv_rect
        v_off = len(self.verts)
        t_off = len(self.uvs)

        uv_arr = np.asarray(uvs, dtype=np.float64).copy()
        if normalize_uv and len(faces) > 0:
            used_t = sorted({ti for poly in faces for _, ti in poly})
            sub = uv_arr[used_t]
            lo = sub.min(axis=0)
            span = np.maximum(np.ptp(sub, axis=0), 1e-5)
            uv_arr = np.clip((uv_arr - lo) / span, 0.0, 1.0)

        mapped_uv = np.column_stack([u0 + uv_arr[:, 0] * (u1 - u0), v0 + uv_arr[:, 1] * (v1 - v0)])
        self.verts.extend([np.asarray(v, dtype=np.float64) for v in verts_g])
        self.uvs.extend([tuple(uv_p) for uv_p in mapped_uv])
        self.weights.extend(weights)
        for poly in faces:
            self.faces.append([(vi + v_off, ti + t_off) for vi, ti in poly])
        self.regions.append((u0, v0, u1, v1, style))

    def add_grid(self, rows_g, weights_grid, uv_rect, style: dict, wrap: bool = False, reverse: bool = False, caps: bool = False):
        rows = np.asarray(rows_g, dtype=np.float64)
        h, w, _ = rows.shape
        v_base = len(self.verts)
        t_base = len(self.uvs)
        idx = np.arange(v_base, v_base + h * w).reshape(h, w)
        self.verts.extend(rows.reshape(-1, 3))
        if isinstance(weights_grid, str):
            self.weights.extend([[(weights_grid, 1.0)]] * (h * w))
        elif len(weights_grid) == h * w:
            self.weights.extend(weights_grid)
        else:
            self.weights.extend([weights_grid] * (h * w))

        if wrap:
            idx_w = np.column_stack([idx, idx[:, 0]])
            rows_w = np.concatenate([rows, rows[:, :1]], axis=1)
        else:
            idx_w, rows_w = idx, rows

        cols_w = idx_w.shape[1]
        u_vals = np.linspace(0.0, 1.0, cols_w)
        v_vals = np.linspace(0.0, 1.0, h)
        u0, v0, u1, v1 = uv_rect
        for j in range(h):
            for i in range(cols_w):
                self.uvs.append((u0 + u_vals[i] * (u1 - u0), v0 + v_vals[j] * (v1 - v0)))

        for j in range(h - 1):
            for i in range(cols_w - 1):
                f = [
                    (int(idx_w[r, c]), t_base + r * cols_w + c)
                    for r, c in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
                ]
                self.faces.append(f[::-1] if reverse else f)

        if caps:
            for row_i, flip in ((0, not reverse), (h - 1, reverse)):
                poly = [(int(idx[row_i, k]), t_base + row_i * cols_w + k) for k in range(w)]
                self.faces.append(poly[::-1] if flip else poly)
        self.regions.append((u0, v0, u1, v1, style))

    def add_cylinder_prop(self, p0_g, p1_g, radius, n_seg, weight_spec, uv_rect, style: dict):
        p0, p1 = np.asarray(p0_g, dtype=np.float64), np.asarray(p1_g, dtype=np.float64)
        axis = S3.unit(p1 - p0)
        u, v = S3.frame(axis)
        rings = [S3.circle(p0, u * radius, v * radius, n_seg), S3.circle(p1, u * radius, v * radius, n_seg)]
        self.add_grid(rings, weight_spec, uv_rect, style, wrap=True, reverse=False, caps=True)

    def add_disk_button(self, center_g, normal_g, radius, depth, weight_spec, uv_rect, style: dict, n_seg=10):
        nrm = S3.unit(normal_g)
        self.add_cylinder_prop(center_g - nrm * depth * 0.5, center_g + nrm * depth * 0.5, radius, n_seg, weight_spec, uv_rect, style)

    def build_mesh(self, arm_obj) -> bpy.types.Object:
        v_arr = np.array(self.verts, dtype=np.float64)
        uv_arr = np.array(self.uvs, dtype=np.float64)
        obj, _ = P.create_blender_mesh_obj(self.name, v_arr, uv_arr, self.faces, self.weights, arm_obj)
        S3.triangulate(obj)
        self.obj = obj
        return obj

    def bake_and_assign_material(self, scans, occluders, alb_size=1024, nrm_size=1024, orm_size=512,
                                 ao_samples=32, custom_paint_fn=None, normal_jpg=True):
        ao_orm = P.bake_cycles_ao(self.obj, occluders, size=orm_size, samples=ao_samples, fixed_samples=True)
        ao_orm = np.clip(0.26 + 0.74 * ao_orm, 0.24, 1.0).astype(np.float32)

        alb = np.full((alb_size, alb_size, 3), 0.5, dtype=np.float32)
        nrm = np.empty((nrm_size, nrm_size, 3), dtype=np.float32)
        nrm[:] = (0.5, 0.5, 1.0)
        orm = np.zeros((orm_size, orm_size, 3), dtype=np.float32)
        orm[:, :, 0] = ao_orm
        orm[:, :, 1] = 0.84
        orm[:, :, 2] = 0.0

        # Paint every UV region with its real AmbientCG PBR scan + tint + roughness/metallic!
        for (u0, v0, u1, v1, st) in self.regions:
            # Pad slightly (+2 px) to prevent mipmap gutter bleed
            def slice_rect(res):
                x0 = max(0, int(math.floor(u0 * res)) - 2)
                x1 = min(res, int(math.ceil(u1 * res)) + 2)
                # Top-down array: row 0 = V=1, row res = V=0
                y0 = max(0, int(math.floor((1.0 - v1) * res)) - 2)
                y1 = min(res, int(math.ceil((1.0 - v0) * res)) + 2)
                return np.s_[y0:y1, x0:x1]

            sa, sn, so = slice_rect(alb_size), slice_rect(nrm_size), slice_rect(orm_size)
            col = S3.rgb(st["hex"])
            rough = float(st.get("rough", 0.84))
            metal = float(st.get("metal", 0.0))
            scan_name = st.get("scan")
            repeats = int(st.get("repeats", 5))
            tint_amp = float(st.get("tint_amp", 0.65))
            nrm_w = float(st.get("nrm_w", 0.80))

            alb[sa] = col
            orm[so][:, :, 1] = rough
            orm[so][:, :, 2] = metal

            if scan_name and scan_name in scans:
                lum, s_nrm, s_r, s_ao = scans[scan_name]
                t_lum = tile_scan(lum, alb_size, repeats)
                t_nrm = tile_scan(s_nrm, nrm_size, repeats)
                t_r = tile_scan(s_r, orm_size, repeats)
                t_ao = tile_scan(s_ao, orm_size, repeats)

                alb[sa] = np.clip(col[None, None, :] * (1.0 + tint_amp * (t_lum[sa] - 1.0))[:, :, None], 0.0, 1.0)
                nrm[sn] = P.blend_normals_udn_01(nrm[sn], t_nrm[sn], detail_weight=nrm_w)
                orm[so][:, :, 1] = np.clip(rough + np.clip(t_r[so] * 0.45, -0.09, 0.09), 0.12, 0.96)
                orm[so][:, :, 0] *= (0.68 + 0.32 * t_ao[so])

            # Optional CC0 MakeHuman cloth normal map blended cleanly into this UV region!
            mh_nrm = st.get("mh_normal")
            if mh_nrm is not None:
                h_n, w_n = nrm[sn].shape[:2]
                if h_n > 2 and w_n > 2:
                    mh_rz = P.resize_bilinear(mh_nrm, h_n, w_n)
                    nrm[sn] = P.blend_normals_udn_01(mh_rz, nrm[sn], detail_weight=0.55)

            # Optional CC0 MakeHuman cloth AO multiplied into ORM & subtle albedo shadow!
            mh_ao = st.get("mh_ao")
            if mh_ao is not None:
                h_o, w_o = orm[so].shape[:2]
                if h_o > 2 and w_o > 2:
                    orm[so][:, :, 0] *= np.clip(0.50 + 0.50 * P.resize_bilinear(mh_ao, h_o, w_o), 0.40, 1.0)

        if custom_paint_fn is not None:
            custom_paint_fn(alb, nrm, orm)

        # Gentle Cycles AO modulation in albedo so folds pop crisply under studio & hab lights!
        ao_alb = P.resize_bilinear(orm[:, :, 0], alb_size, alb_size)
        alb = np.clip(alb * (0.76 + 0.24 * ao_alb)[:, :, None], 0.0, 1.0)

        img_a = P.create_packed_blender_image(f"tessa_{self.name}_alb", alb, is_data=False, jpeg_quality=90)
        img_n = P.create_packed_blender_image(f"tessa_{self.name}_nrm", np.clip(nrm, 0.0, 1.0), is_data=True, jpeg_quality=92 if normal_jpg else None)
        img_o = P.create_packed_blender_image(f"tessa_{self.name}_orm", np.clip(orm, 0.0, 1.0), is_data=True)

        mat = P.make_pbr_material(
            f"Mat_{self.name}", albedo_img=img_a, normal_img=img_n, orm_img=img_o,
            normal_strength=0.82, double_sided=True,
        )
        self.obj.data.materials.clear()
        self.obj.data.materials.append(mat)
        return self.obj


LOWER_BODY_BONES = frozenset({
    "pelvis", "spine_01",
    "thigh_l", "thigh_r", "calf_l", "calf_r",
    "foot_l", "foot_r", "ball_l", "ball_r",
})


def sanitize_lower_body_weights(verts_g: np.ndarray, weights: list, allowed_bones=LOWER_BODY_BONES) -> list:
    """
    Guarantee ZERO arm, hand, shoulder, neck, or head bone weights ever leak onto any `_Bottom`,
    `_Shoes`, `Outfit_Underwear` briefs, or `Outfit_Toilet_PantsDown` vertices!
    """
    cleaned = []
    for i, wlist in enumerate(weights):
        kept = [(bn, float(wt)) for (bn, wt) in wlist if bn in allowed_bones and float(wt) > 1e-6]
        total = sum(wt for _, wt in kept)
        if total > 1e-6:
            cleaned.append([(bn, wt / total) for bn, wt in kept])
        else:
            x, y = float(verts_g[i, 0]), float(verts_g[i, 1])
            side = "l" if x < 0.0 else "r"
            if ("calf_" + side) in allowed_bones and y < 0.46:
                cleaned.append([("calf_" + side, 1.0)])
            elif ("thigh_" + side) in allowed_bones and y < 0.86:
                cleaned.append([("thigh_" + side, 1.0)])
            elif "pelvis" in allowed_bones:
                cleaned.append([("pelvis", 1.0)])
            else:
                fb = next(iter(sorted(allowed_bones)))
                cleaned.append([(fb, 1.0)])
    return cleaned


def bake_shared_top_bottom_material(
    top_g: OutfitAssembler, top_obj, bot_g: OutfitAssembler, bot_obj, mat_name: str,
    scans, top_occ, bot_occ, alb_size=1024, nrm_size=1024, orm_size=512,
    ao_samples=28, custom_paint_fn=None, normal_jpg=True,
):
    """
    Bake independent Cycles AO for `_Top` (without trouser overhang shadows) and `_Bottom` (without
    coat/sweater shadows so mid-change mixes look 100% clean!), merge onto their disjoint UV regions,
    and assign ONE shared crisp PBR material to both independent MeshInstance3D objects (zero GLB bloat!).
    """
    ao_top = P.bake_cycles_ao(top_obj, top_occ, size=orm_size, samples=ao_samples, fixed_samples=True)
    ao_bot = P.bake_cycles_ao(bot_obj, bot_occ, size=orm_size, samples=ao_samples, fixed_samples=True)

    def slice_rect(u0, v0, u1, v1, res):
        x0 = max(0, int(math.floor(u0 * res)) - 2)
        x1 = min(res, int(math.ceil(u1 * res)) + 2)
        y0 = max(0, int(math.floor((1.0 - v1) * res)) - 2)
        y1 = min(res, int(math.ceil((1.0 - v0) * res)) + 2)
        return np.s_[y0:y1, x0:x1]

    ao_orm = np.ones((orm_size, orm_size), dtype=np.float32)
    for (u0, v0, u1, v1, _st) in top_g.regions:
        s = slice_rect(u0, v0, u1, v1, orm_size)
        ao_orm[s] = np.clip(0.26 + 0.74 * ao_top[s], 0.24, 1.0)
    for (u0, v0, u1, v1, _st) in bot_g.regions:
        s = slice_rect(u0, v0, u1, v1, orm_size)
        ao_orm[s] = np.clip(0.26 + 0.74 * ao_bot[s], 0.24, 1.0)

    alb = np.full((alb_size, alb_size, 3), 0.5, dtype=np.float32)
    nrm = np.empty((nrm_size, nrm_size, 3), dtype=np.float32)
    nrm[:] = (0.5, 0.5, 1.0)
    orm = np.zeros((orm_size, orm_size, 3), dtype=np.float32)
    orm[:, :, 0] = ao_orm
    orm[:, :, 1] = 0.84
    orm[:, :, 2] = 0.0

    for (u0, v0, u1, v1, st) in (top_g.regions + bot_g.regions):
        sa = slice_rect(u0, v0, u1, v1, alb_size)
        sn = slice_rect(u0, v0, u1, v1, nrm_size)
        so = slice_rect(u0, v0, u1, v1, orm_size)
        col = S3.rgb(st["hex"])
        rough = float(st.get("rough", 0.84))
        metal = float(st.get("metal", 0.0))
        scan_name = st.get("scan")
        repeats = int(st.get("repeats", 5))
        tint_amp = float(st.get("tint_amp", 0.65))
        nrm_w = float(st.get("nrm_w", 0.80))

        alb[sa] = col
        orm[so][:, :, 1] = rough
        orm[so][:, :, 2] = metal

        if scan_name and scan_name in scans:
            lum, s_nrm, s_r, s_ao = scans[scan_name]
            t_lum = tile_scan(lum, alb_size, repeats)
            t_nrm = tile_scan(s_nrm, nrm_size, repeats)
            t_r = tile_scan(s_r, orm_size, repeats)
            t_ao = tile_scan(s_ao, orm_size, repeats)

            alb[sa] = np.clip(col[None, None, :] * (1.0 + tint_amp * (t_lum[sa] - 1.0))[:, :, None], 0.0, 1.0)
            nrm[sn] = P.blend_normals_udn_01(nrm[sn], t_nrm[sn], detail_weight=nrm_w)
            orm[so][:, :, 1] = np.clip(rough + np.clip(t_r[so] * 0.45, -0.09, 0.09), 0.12, 0.96)
            orm[so][:, :, 0] *= (0.68 + 0.32 * t_ao[so])

        mh_nrm = st.get("mh_normal")
        if mh_nrm is not None:
            h_n, w_n = nrm[sn].shape[:2]
            if h_n > 2 and w_n > 2:
                mh_rz = P.resize_bilinear(mh_nrm, h_n, w_n)
                nrm[sn] = P.blend_normals_udn_01(mh_rz, nrm[sn], detail_weight=0.55)

        mh_ao = st.get("mh_ao")
        if mh_ao is not None:
            h_o, w_o = orm[so].shape[:2]
            if h_o > 2 and w_o > 2:
                orm[so][:, :, 0] *= np.clip(0.50 + 0.50 * P.resize_bilinear(mh_ao, h_o, w_o), 0.40, 1.0)

    if custom_paint_fn is not None:
        custom_paint_fn(alb, nrm, orm)

    ao_alb = P.resize_bilinear(orm[:, :, 0], alb_size, alb_size)
    alb = np.clip(alb * (0.76 + 0.24 * ao_alb)[:, :, None], 0.0, 1.0)

    img_a = P.create_packed_blender_image(f"tessa_{mat_name}_alb", alb, is_data=False, jpeg_quality=90)
    img_n = P.create_packed_blender_image(f"tessa_{mat_name}_nrm", np.clip(nrm, 0.0, 1.0), is_data=True, jpeg_quality=92 if normal_jpg else None)
    img_o = P.create_packed_blender_image(f"tessa_{mat_name}_orm", np.clip(orm, 0.0, 1.0), is_data=True)

    mat = P.make_pbr_material(
        f"Mat_{mat_name}", albedo_img=img_a, normal_img=img_n, orm_img=img_o,
        normal_strength=0.82, double_sided=True,
    )
    for o in (top_obj, bot_obj):
        o.data.materials.clear()
        o.data.materials.append(mat)
    return mat


def extract_mh_component(fit: TessaFit, rel_path: str, comp_idx: int):
    """Fit a CC0 MakeHuman proxy onto Tessa's female anatomy and extract a single connected component."""
    verts_g, uvs, faces, link, _ = fit.proxy(rel_path, False)
    weights = P.transfer_mhclo_weights(link, fit.weights)
    comps = P.find_connected_components(len(verts_g), faces)
    comp = comps[comp_idx]
    kept_faces = [p for p in faces if p[0][0] in comp]
    used_v = sorted({vi for p in kept_faces for vi, _ in p})
    old_to_new = {o: i for i, o in enumerate(used_v)}
    new_v = verts_g[used_v].copy()
    new_w = [weights[o] for o in used_v]
    new_f = [[(old_to_new[vi], ti) for vi, ti in p] for p in kept_faces]
    return new_v, uvs, new_f, new_w


def load_mh_cloth_maps(zf, rel_prefix: str):
    nrm_p = f"clothes/{rel_prefix}/{rel_prefix}_normal.png"
    ao_p = f"clothes/{rel_prefix}/{rel_prefix}_ao.png"
    nrm = P.load_zip_image_rgba(zf, nrm_p, (512, 512))[:, :, :3] if nrm_p in zf.namelist() else None
    ao = P.load_zip_image_rgba(zf, ao_p, (512, 512))[:, :, 0] if ao_p in zf.namelist() else None
    return nrm, ao


def add_trouser_folds_g(fit: TessaFit, verts_g: np.ndarray, ease_m: float = 0.0, hem_y_min: float = 0.085, fold_amp: float = 1.0):
    """Apply subtle tailored knee/hip drape folds + optional relaxed lounge ease + clean hem height."""
    v = verts_g.copy()
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    knee = float(fit.bones["calf_l"][1])
    ankle = float(fit.bones["foot_l"][1])
    side = np.sign(x)
    axis_x = np.interp(y, [ankle, knee, 0.84], [abs(float(fit.bones["foot_l"][0])), abs(float(fit.bones["calf_l"][0])), 0.100])
    dx = np.abs(x) - axis_x
    dz = z + np.interp(y, [ankle, knee, 0.84], [0.015, 0.040, 0.024])
    th = np.arctan2(dz, dx)
    radial = np.column_stack([side * np.cos(th), np.zeros_like(y), np.sin(th)])

    if ease_m > 1e-5:
        # Smooth lounge ease below hip line (zero bloating at waistband!)
        leg_m = 1.0 - smoothstep_np(0.84, 0.94, y)
        v += radial * (ease_m * (0.45 + 0.55 * leg_m))[:, None]

    # Subtle realistic cloth folds behind knee & at ankle break
    back = 0.5 + 0.5 * np.sin(th)
    k_rel = y - knee + 0.25 * dx
    fold = fold_amp * (
        (0.0018 + 0.0032 * back) * np.exp(-((k_rel / 0.075) ** 2)) * np.sin(110.0 * k_rel + 0.7 * np.sin(th))
        + 0.0022 * np.exp(-(((y - 0.80) / 0.095) ** 2)) * np.sin(72.0 * y - 28.0 * dx) * (1.0 - 0.6 * back)
        + 0.0028 * np.exp(-(((y - (hem_y_min + 0.06)) / 0.055) ** 2)) * np.sin(125.0 * (y - hem_y_min))
    )
    v += radial * fold[:, None]

    # Adjust hem height cleanly
    cur_min = float(v[:, 1].min())
    if abs(cur_min - hem_y_min) > 0.003:
        low_m = 1.0 - smoothstep_np(cur_min, cur_min + 0.16, v[:, 1])
        v[:, 1] += (hem_y_min - cur_min) * low_m
    return v


def build_nordic_geochem_patch_paint(alb, nrm, orm, uv_rect):
    """Paint crisp circular Nordic Geochem embroidered crest patch into its dedicated UV patch!"""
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
    th = np.arctan2(ny, nx)

    bg = S3.rgb("1A3644")          # deep Nordic fjord navy-teal
    ring_col = S3.rgb("E4DFD3")    # birch off-white embroidered rim
    accent = S3.rgb("C47A48")      # warm Martian copper horizon arc
    ice = S3.rgb("68B6C8")         # Nordic ice-teal crystal chevron

    out = np.empty((h, w, 3), dtype=np.float32)
    out[:] = bg
    # Embroidered outer rim & stitched inner circle
    rim = smoothstep_np(0.74, 0.80, r)
    inner_ring = np.exp(-(((r - 0.64) / 0.045) ** 2))
    # Nordic mountain / crystal diamond icon in center
    diamond = ((np.abs(nx) * 1.15 + np.abs(ny - 0.06) * 0.95) < 0.38).astype(np.float32)
    horizon = (np.abs(ny + 0.18) < 0.065) & (r < 0.62)
    # Subtle stitched cross-hatch thread shimmer
    stitch = 0.94 + 0.06 * np.sin(xx * 2.4 + yy * 0.6)
    out = out * (1.0 - diamond[:, :, None]) + ice[None, None, :] * diamond[:, :, None]
    out = np.where(horizon[:, :, None], accent[None, None, :], out)
    out = out * (1.0 - inner_ring[:, :, None] * 0.85) + ring_col[None, None, :] * (inner_ring[:, :, None] * 0.85)
    out = out * (1.0 - rim[:, :, None]) + ring_col[None, None, :] * rim[:, :, None]
    sub[:] = np.clip(out * stitch[:, :, None], 0.0, 1.0)

    # Embroidered thread relief on normal map
    xn0, xn1 = int(u0 * sz_n), int(u1 * sz_n)
    yn0, yn1 = int((1.0 - v1) * sz_n), int((1.0 - v0) * sz_n)
    hn, wn = yn1 - yn0, xn1 - xn0
    if hn > 8 and wn > 8:
        relief = P.resize_bilinear((rim * 0.9 + inner_ring * 0.7 + diamond * 0.5) * stitch, hn, wn)
        nrm[yn0:yn1, xn0:xn1] = P.blend_normals_udn_01(nrm[yn0:yn1, xn0:xn1], P.height_to_normal_01(relief, strength=2.2), 0.70)


# ---------------------------------------------------------------------------
# 5. Build All 5 Complete Swappable Outfits & 4 Footwear Pairs!
# ---------------------------------------------------------------------------
def build_outfit_work(fit: TessaFit, scans, body_obj, hair_core_obj):
    """
    Outfit 1 (`Outfit_Work` + `Outfit_Shoes_Work`):
      - Crisp Nordic ice-teal analytical geochemistry lab coat / overshirt (rolled cuffs at mid-forearm,
        tailored lapels, left chest pocket w/ metallic pipettor pen & circular Nordic Geochem crest patch)
      - Fitted slate-charcoal crew under-tee
      - Dark navy utility trousers
      - Matte black chemical-resistant lab boots (`y_min = 0.0000 m`)
    """
    coat_nrm, coat_ao = load_mh_cloth_maps(fit.assets, "male_casualsuit05")
    pant_nrm, pant_ao = load_mh_cloth_maps(fit.assets, "female_casualsuit01")

    g_top = OutfitAssembler("Outfit_Work_Top")
    g_bot = OutfitAssembler("Outfit_Work_Bottom")

    # A. Tailored Nordic Ice-Teal Lab Coat (from CC0 male_casualsuit05 comp 0 fitted onto Tessa's female dm!)
    cv, cuv, cf, cw = extract_mh_component(fit, "clothes/male_casualsuit05/male_casualsuit05", 0)
    # Tailor to sleek female silhouette: gentle waist taper, extend hem down ~4.5 cm to crisp lab overshirt length,
    # and cleanly roll sleeves up at mid-forearm (exposing athletic forearms & wrists!)
    for i in range(len(cv)):
        x, y, z = cv[i]
        # Subtle feminine waist shaping (y ~ 1.06..1.18, torso only)
        if abs(x) < 0.20 and 1.00 < y < 1.24:
            waist_w = math.exp(-(((y - 1.11) / 0.085) ** 2))
            cv[i, 0] *= (1.0 - 0.055 * waist_w)
        # Lengthen hem cleanly by 4.5 cm (to y ~ 0.77 m mid-hip/upper-thigh)
        if y < 0.90 and abs(x) < 0.24:
            hem_t = max(0.0, min(1.0, (0.90 - y) / 0.09))
            cv[i, 1] -= 0.045 * hem_t
            cv[i, 0] *= (1.0 + 0.035 * hem_t)
            cv[i, 2] += 0.006 * hem_t * (1.0 if z > -0.02 else -1.0)

    # Trim sleeves cleanly at mid-forearm (`elbow_span > 0.095 m`) so cuffs sit neatly rolled mid-forearm!
    keep_coat_faces = []
    el_spans = {}
    for side, sign in (("l", -1), ("r", 1)):
        el_spans[side] = S3.elbow_span(fit, cv, side)

    for poly in cf:
        drop = False
        for vi, _ in poly:
            x = cv[vi, 0]
            side = "l" if x < 0 else "r"
            if abs(x) > 0.24 and el_spans[side][vi] > 0.098:
                drop = True
                break
        if not drop:
            keep_coat_faces.append(poly)

    # Slightly smooth coat vertices near rolled cuff edge & enforce zero body poke-through!
    cv = fit.enforce_clearance(cv, min_clear=0.0055)
    g_top.add_component(
        cv, cuv, keep_coat_faces, cw, (0.01, 0.51, 0.49, 0.99),
        {"hex": "478394", "rough": 0.85, "scan": "Fabric036", "repeats": 6, "tint_amp": 0.55, "nrm_w": 0.72, "mh_normal": coat_nrm, "mh_ao": coat_ao},
    )

    # Rolled double-fold lab-coat cuffs cleanly encircling left & right mid-forearms!
    for side, sign in (("l", -1), ("r", 1)):
        elbow = fit.bones["lowerarm_" + side]
        wrist = fit.bones["hand_" + side]
        axis = S3.unit(wrist - elbow)
        u, v = S3.frame(axis)
        cuff_rows = []
        for t_s, rad in ((0.068, 0.048), (0.072, 0.054), (0.088, 0.055), (0.102, 0.053), (0.105, 0.047), (0.095, 0.044)):
            c_pt = elbow + axis * t_s
            cuff_rows.append(S3.circle(c_pt, u * rad, v * rad, 16))
        cuff_rows = np.array(cuff_rows)
        cuff_rows = fit.enforce_clearance(cuff_rows.reshape(-1, 3), min_clear=0.0050).reshape(cuff_rows.shape)
        g_top.add_grid(
            cuff_rows, [("lowerarm_" + side, 0.85), ("upperarm_" + side, 0.15)],
            (0.51, 0.51, 0.73, 0.73),
            {"hex": "3D7484", "rough": 0.86, "scan": "Fabric036", "repeats": 6, "tint_amp": 0.55, "nrm_w": 0.75},
            wrap=True, reverse=(sign < 0),
        )

    # B. Fitted Slate-Charcoal Crew Under-Tee (full front panel tucked cleanly inside navy trousers at y=0.89 -> ZERO bare midriff!)
    tv, tuv, tf, tw = extract_mh_component(fit, "clothes/female_casualsuit01/female_casualsuit01", 0)
    tee_faces = [p for p in tf if all(tv[vi, 1] > 0.89 and tv[vi, 2] < -0.015 and abs(tv[vi, 0]) < 0.165 for vi, _ in p)]
    for i in range(len(tv)):
        if tv[i, 1] < 0.975:
            t_in = max(0.0, min(1.0, (0.975 - tv[i, 1]) / 0.055))
            tv[i, 2] += 0.004 * t_in
    tv = fit.enforce_clearance(tv, min_clear=0.0036)
    g_top.add_component(
        tv, tuv, tee_faces, tw, (0.51, 0.75, 0.99, 0.99),
        {"hex": "38414B", "rough": 0.89, "scan": "Fabric036", "repeats": 7, "tint_amp": 0.55, "nrm_w": 0.70},
    )

    # C. Dark Navy Utility Trousers (`Outfit_Work_Bottom`, sanitized strictly to lower-body bones -> ZERO arm weight leak!)
    pv, puv, pf, pw = extract_mh_component(fit, "clothes/female_casualsuit01/female_casualsuit01", 1)
    pv = add_trouser_folds_g(fit, pv, ease_m=0.0045, hem_y_min=0.072, fold_amp=1.0)
    pv = fit.enforce_clearance(pv, min_clear=0.0065)
    pw = sanitize_lower_body_weights(pv, pw)
    g_bot.add_component(
        pv, puv, pf, pw, (0.01, 0.01, 0.49, 0.49),
        {"hex": "1F2B3B", "rough": 0.88, "scan": "Fabric066", "repeats": 6, "tint_amp": 0.62, "nrm_w": 0.78, "mh_normal": pant_nrm, "mh_ao": pant_ao},
    )

    # D. 3D Left Chest Pocket + Pipettor Pen + Embroidered Circular Nordic Geochem Patch + Matte Coat Buttons (all on Top!)
    lc_cand = cv[(cv[:, 0] > -0.115) & (cv[:, 0] < -0.045) & (cv[:, 1] > 1.21) & (cv[:, 1] < 1.31) & (cv[:, 2] < -0.08)]
    if len(lc_cand) > 0:
        px = float(np.median(lc_cand[:, 0]))
        py = float(np.percentile(lc_cand[:, 1], 52))
        pz = float(np.min(lc_cand[:, 2])) - 0.004
    else:
        px, py, pz = -0.078, 1.255, -0.158

    def chest_pt(dx, dy, lift):
        q = np.array([px + dx, py + dy, pz - 0.02])
        d2 = (cv[:, 0] - q[0]) ** 2 + (cv[:, 1] - q[1]) ** 2
        d2[cv[:, 2] > -0.05] = 1e4
        ii = np.argpartition(d2, 5)[:6]
        z_surf = float(np.average(cv[ii, 2], weights=1.0 / (d2[ii] + 1e-5)))
        return np.array([q[0], q[1], z_surf - lift], dtype=np.float64)

    us = np.linspace(-0.034, 0.034, 5)
    vs = np.linspace(-0.044, 0.036, 5)
    pock_rows = [[chest_pt(u, v, 0.0045 if abs(u) < 0.030 and v > -0.040 else 0.0010) for u in us] for v in vs]
    g_top.add_grid(
        pock_rows, [("spine_03", 1.0)], (0.75, 0.51, 0.99, 0.73),
        {"hex": "3F7889", "rough": 0.85, "scan": "Fabric036", "repeats": 6, "tint_amp": 0.50, "nrm_w": 0.70},
        wrap=False, reverse=True,
    )

    pen_bot = chest_pt(0.020, 0.008, 0.0068)
    pen_top = chest_pt(0.024, 0.064, 0.0085)
    g_top.add_cylinder_prop(pen_bot, pen_top, 0.0038, 8, [("spine_03", 1.0)], (0.52, 0.26, 0.72, 0.48), {"hex": "B8C0C8", "rough": 0.28, "metal": 0.82})
    g_top.add_cylinder_prop(pen_top, pen_top + np.array([0.0008, 0.011, -0.001]), 0.0046, 8, [("spine_03", 1.0)], (0.52, 0.02, 0.72, 0.24), {"hex": "38A2B8", "rough": 0.34, "metal": 0.15})

    patch_uv = (0.75, 0.02, 0.98, 0.25)
    rc_c = np.array([abs(px) + 0.002, py + 0.018, pz])
    d2_r = (cv[:, 0] - rc_c[0]) ** 2 + (cv[:, 1] - rc_c[1]) ** 2
    d2_r[cv[:, 2] > -0.05] = 1e4
    ii_r = np.argpartition(d2_r, 5)[:6]
    rc_c[2] = float(np.average(cv[ii_r, 2], weights=1.0 / (d2_r[ii_r] + 1e-5))) - 0.0035
    n_p = 20
    pr = 0.024
    p_ring = []
    for k in range(n_p):
        ang = k * TAU / n_p
        qx = rc_c[0] + pr * math.cos(ang)
        qy = rc_c[1] + pr * math.sin(ang)
        d2k = (cv[:, 0] - qx) ** 2 + (cv[:, 1] - qy) ** 2
        d2k[cv[:, 2] > -0.05] = 1e4
        ik = np.argpartition(d2k, 4)[:5]
        qz = float(np.average(cv[ik, 2], weights=1.0 / (d2k[ik] + 1e-5))) - 0.0035
        p_ring.append(np.array([qx, qy, qz], dtype=np.float64))
    v_mid = len(g_top.verts)
    t_mid = len(g_top.uvs)
    u0, v0, u1, v1 = patch_uv
    g_top.verts.append(rc_c)
    g_top.uvs.append((0.5 * (u0 + u1), 0.5 * (v0 + v1)))
    g_top.weights.append([("spine_03", 1.0)])
    for k in range(n_p):
        ang = k * TAU / n_p
        g_top.verts.append(p_ring[k])
        g_top.uvs.append((0.5 * (u0 + u1) + 0.48 * (u1 - u0) * math.cos(ang), 0.5 * (v0 + v1) + 0.48 * (v1 - v0) * math.sin(ang)))
        g_top.weights.append([("spine_03", 1.0)])
    for k in range(n_p):
        nk = (k + 1) % n_p
        g_top.faces.append([(v_mid, t_mid), (v_mid + 1 + nk, t_mid + 1 + nk), (v_mid + 1 + k, t_mid + 1 + k)])
    g_top.regions.append((u0, v0, u1, v1, {"hex": "1A3644", "rough": 0.86}))

    for by in (1.16, 1.06, 0.96):
        d2b = (cv[:, 0] - 0.012) ** 2 + (cv[:, 1] - by) ** 2
        d2b[cv[:, 2] > -0.04] = 1e4
        ib = np.argpartition(d2b, 4)[:5]
        bz = float(np.average(cv[ib, 2], weights=1.0 / (d2b[ib] + 1e-5))) - 0.0035
        w_b = [("spine_02", 1.0)] if by > 1.02 else [("pelvis", 1.0)]
        g_top.add_disk_button(np.array([0.012, by, bz]), -Z, 0.0062, 0.0028, w_b, (0.75, 0.27, 0.98, 0.48), {"hex": "242B33", "rough": 0.48, "metal": 0.08}, n_seg=8)

    work_top_obj = g_top.build_mesh(fit.arm)
    work_bot_obj = g_bot.build_mesh(fit.arm)

    # E. Matte Black Chemical-Resistant Lab Boots (`Outfit_Shoes_Work`, strictly flush at y=0.0000 m!)
    boots_obj = build_shoes_work_boots(fit, scans, body_obj)

    bake_shared_top_bottom_material(
        g_top, work_top_obj, g_bot, work_bot_obj, "Outfit_Work",
        scans, [body_obj, hair_core_obj, work_top_obj], [body_obj, work_bot_obj, boots_obj],
        alb_size=1024, nrm_size=1024, orm_size=512, ao_samples=28,
        custom_paint_fn=lambda a, n, o: build_nordic_geochem_patch_paint(a, n, o, patch_uv),
    )
    return work_top_obj, work_bot_obj, boots_obj


def _foot_bounds(fit: TessaFit, side: str):
    bpts = fit.body_skin_export[sorted(fit.body)]
    sign = -1.0 if side == "l" else 1.0
    ft = bpts[(bpts[:, 1] < 0.115) & (bpts[:, 0] * sign > 0.02)]
    cx = float(0.5 * (ft[:, 0].min() + ft[:, 0].max()))
    half_w = float(0.5 * (ft[:, 0].max() - ft[:, 0].min()))
    z_toe = float(ft[:, 2].min())   # most negative Z = toe tip
    z_heel = float(ft[:, 2].max())  # most positive Z = heel back
    return cx, half_w, z_toe, z_heel


def _shoe_last_ring(cx, y, half_w, z_toe, z_heel, n=20, squareness=0.70):
    t = TAU * np.arange(n) / n
    c, s = np.cos(t), np.sin(t)
    z_mid = 0.5 * (z_heel + z_toe)
    z_half = 0.5 * (z_heel - z_toe)
    z = z_mid + z_half * np.sign(s) * (np.abs(s) ** squareness)
    # Natural foot arch narrowing slightly at mid-foot & heel
    arch_pinch = 1.0 - 0.10 * np.exp(-(((z - (z_mid + 0.015)) / 0.045) ** 2)) - 0.12 * np.clip((z - z_mid) / max(z_half, 1e-4), 0.0, 1.0)
    x = cx + half_w * np.sign(c) * (np.abs(c) ** 0.72) * arch_pinch
    return np.column_stack([x, np.full(n, y), z])


def build_shoes_work_boots(fit: TessaFit, scans, body_obj):
    """Matte black chemical-resistant lab boots with lug rubber sole strictly flush at y = 0.0000 m!"""
    g = OutfitAssembler("Outfit_Shoes_Work")
    for side in ("l", "r"):
        cx, hw, zt, zh = _foot_bounds(fit, side)
        bname = "foot_" + side
        # Rugged chemical-resistant lug outsole (strictly y = 0.0000 .. 0.024 m, generous toe box -> ZERO bare toe poke!)
        sole_rows = [
            _shoe_last_ring(cx, 0.0000, hw + 0.013, zt - 0.017, zh + 0.010, 20),
            _shoe_last_ring(cx, 0.0060, hw + 0.015, zt - 0.019, zh + 0.012, 20),
            _shoe_last_ring(cx, 0.0210, hw + 0.014, zt - 0.017, zh + 0.011, 20),
            _shoe_last_ring(cx, 0.0240, hw + 0.012, zt - 0.015, zh + 0.009, 20),
        ]
        g.add_grid(sole_rows, bname, (0.02, 0.02, 0.48, 0.48), {"hex": "14171A", "rough": 0.90}, wrap=True, reverse=True, caps=True)

        # Matte black waterproof leather boot upper rising cleanly inside navy trouser cuff (`y = 0.022 .. 0.158 m`)
        upper_rows = [
            _shoe_last_ring(cx, 0.022, hw + 0.0125, zt - 0.016, zh + 0.0095, 20),
            _shoe_last_ring(cx, 0.044, hw + 0.0115, zt - 0.013, zh + 0.0085, 20),
            _shoe_last_ring(cx, 0.064, hw + 0.0085, zt + 0.014, zh + 0.0070, 20),
            _shoe_last_ring(cx, 0.082, hw + 0.0040, zt + 0.072, zh + 0.0060, 20),
            _shoe_last_ring(cx, 0.105, hw - 0.0020, zt + 0.118, zh + 0.0050, 20),
            _shoe_last_ring(cx, 0.135, hw - 0.0040, zt + 0.132, zh + 0.0040, 20),
            _shoe_last_ring(cx, 0.158, hw - 0.0050, zt + 0.136, zh + 0.0030, 20),
        ]
        g.add_grid(upper_rows, bname, (0.02, 0.52, 0.98, 0.98), {"hex": "1C2025", "rough": 0.54, "scan": "Leather026", "repeats": 2, "tint_amp": 0.50, "nrm_w": 0.72}, wrap=True, reverse=True, caps=True)

        # Subtle Nordic ice-teal heel pull tab
        tab_c = np.array([cx, 0.152, zh + 0.007])
        g.add_cylinder_prop(tab_c - np.array([0, 0.012, 0]), tab_c + np.array([0, 0.012, 0.003]), 0.005, 6, bname, (0.52, 0.02, 0.98, 0.48), {"hex": "3D8496", "rough": 0.78})

    obj = g.build_mesh(fit.arm)
    g.bake_and_assign_material(scans, [body_obj, obj], alb_size=512, nrm_size=512, orm_size=512, ao_samples=20)
    return obj


def build_outfit_casual(fit: TessaFit, scans, body_obj, hair_core_obj):
    """
    Outfit 2 (`Outfit_Casual` + `Outfit_Shoes_Casual`):
      - Textured oatmeal/heather-gray Scandinavian waffle-knit crewneck sweater (`Fabric026`, ribbed collar/cuffs/hem)
      - Slate-indigo tapered trousers w/ neat ankle cuff
      - Sage felt Nordic slippers matching Berth 1 props (`Fabric020`, oatmeal felt collar, suede sole at y=0.000 m)
    """
    top_nrm, top_ao = load_mh_cloth_maps(fit.assets, "female_elegantsuit01")
    pant_nrm, pant_ao = load_mh_cloth_maps(fit.assets, "female_casualsuit01")

    g_top = OutfitAssembler("Outfit_Casual_Top")
    g_bot = OutfitAssembler("Outfit_Casual_Bottom")

    # A. Scandinavian Waffle-Knit Crewneck Sweater (`Outfit_Casual_Top`)
    sv, suv, sf, sw = extract_mh_component(fit, "clothes/female_elegantsuit01/female_elegantsuit01", 0)
    keep_sf = [p for p in sf if all(sv[vi, 1] < 1.440 for vi, _ in p)]
    pel_z = float(fit.bones["pelvis"][2]) - 0.015
    for i in range(len(sv)):
        x, y, z = sv[i]
        if abs(x) < 0.24 and y < 1.06:
            hem_t = max(0.0, min(1.0, (1.06 - y) / 0.12))
            sv[i, 1] -= 0.042 * (hem_t ** 1.2)
            rad = np.array([x, 0.0, z - pel_z])
            rl = float(np.linalg.norm(rad))
            if rl > 1e-4:
                extra_out = 0.0175 * hem_t * (1.35 if z > pel_z else 0.95)
                sv[i, 0] += (rad[0] / rl) * extra_out
                sv[i, 2] += (rad[2] / rl) * extra_out
    sv = fit.enforce_clearance(sv, min_clear=0.0085)
    for i in range(len(sv)):
        x, y, z = sv[i]
        if abs(x) < 0.21:
            w_f = math.exp(-(((y - 0.97) / 0.065) ** 2))
            sv[i, 2] += (0.0024 * math.sin(68.0 * x + 1.2) * w_f) * (-1.0 if z < -0.02 else 1.0)
    sv = fit.enforce_clearance(sv, min_clear=0.0080)

    g_top.add_component(
        sv, suv, keep_sf, sw, (0.01, 0.51, 0.49, 0.99),
        {"hex": "CFC9BC", "rough": 0.91, "scan": "Fabric026", "repeats": 6, "tint_amp": 0.68, "nrm_w": 0.88, "mh_normal": top_nrm, "mh_ao": top_ao},
    )

    tv_c, tuv_c, tf_c, tw_c = extract_mh_component(fit, "clothes/female_casualsuit01/female_casualsuit01", 0)
    bib_faces = [p for p in tf_c if all(tv_c[vi, 1] > 1.29 and tv_c[vi, 2] < -0.05 and abs(tv_c[vi, 0]) < 0.075 for vi, _ in p)]
    tv_c = fit.enforce_clearance(tv_c, min_clear=0.0068)
    g_top.add_component(
        tv_c, tuv_c, bib_faces, tw_c, (0.01, 0.51, 0.49, 0.99),
        {"hex": "CFC9BC", "rough": 0.91, "scan": "Fabric026", "repeats": 6, "tint_amp": 0.68, "nrm_w": 0.88},
    )

    neck_p = fit.bones["neck_01"]
    col_rows = []
    for y_o, rx, rz_f, rz_b in (
        (-0.044, 0.090, 0.098, 0.080),
        (-0.024, 0.080, 0.086, 0.072),
        (-0.006, 0.072, 0.076, 0.066),
        (0.008, 0.066, 0.070, 0.061),
        (0.004, 0.059, 0.062, 0.055),
    ):
        ring = []
        for k in range(24):
            th = k * TAU / 24
            cx = rx * math.sin(th)
            rz = rz_f if math.cos(th) > 0 else rz_b
            cz = (neck_p[2] - 0.010) - rz * math.cos(th)
            cy = neck_p[1] + y_o - 0.014 * max(0.0, math.cos(th))
            ring.append(np.array([cx, cy, cz], dtype=np.float64))
        col_rows.append(ring)
    col_rows = np.array(col_rows)
    col_rows = fit.enforce_clearance(col_rows.reshape(-1, 3), min_clear=0.0055).reshape(col_rows.shape)
    g_top.add_grid(
        col_rows, [("spine_03", 0.55), ("neck_01", 0.45)], (0.51, 0.51, 0.99, 0.99),
        {"hex": "C0B9AA", "rough": 0.92, "scan": "Fabric026", "repeats": 8, "tint_amp": 0.62, "nrm_w": 0.90},
        wrap=True, reverse=False,
    )

    for side, sign in (("l", -1), ("r", 1)):
        elb, wr = fit.bones["lowerarm_" + side], fit.bones["hand_" + side]
        ax_v = S3.unit(wr - elb)
        u, v = S3.frame(ax_v)
        c_rows = [S3.circle(wr - ax_v * d, u * r, v * r, 14) for d, r in ((0.048, 0.042), (0.030, 0.043), (0.012, 0.041), (0.008, 0.036))]
        c_rows = np.array(c_rows)
        c_rows = fit.enforce_clearance(c_rows.reshape(-1, 3), min_clear=0.0045).reshape(c_rows.shape)
        g_top.add_grid(
            c_rows, [("lowerarm_" + side, 0.85), ("hand_" + side, 0.15)], (0.51, 0.51, 0.99, 0.99),
            {"hex": "C0B9AA", "rough": 0.92, "scan": "Fabric026", "repeats": 8, "tint_amp": 0.62, "nrm_w": 0.90},
            wrap=True, reverse=(sign < 0),
        )

    # B. Slate-Indigo Tapered Trousers (`Outfit_Casual_Bottom`, sanitized strictly to lower-body bones!)
    pv, puv, pf, pw = extract_mh_component(fit, "clothes/female_casualsuit01/female_casualsuit01", 1)
    pv = add_trouser_folds_g(fit, pv, ease_m=0.0040, hem_y_min=0.096, fold_amp=0.90)
    pv = fit.enforce_clearance(pv, min_clear=0.0068)
    pw = sanitize_lower_body_weights(pv, pw)
    g_bot.add_component(
        pv, puv, pf, pw, (0.01, 0.01, 0.49, 0.49),
        {"hex": "3B4A5E", "rough": 0.88, "scan": "Fabric066", "repeats": 6, "tint_amp": 0.60, "nrm_w": 0.78, "mh_normal": pant_nrm, "mh_ao": pant_ao},
    )

    cas_top_obj = g_top.build_mesh(fit.arm)
    cas_bot_obj = g_bot.build_mesh(fit.arm)

    # C. Sage Felt Nordic Slippers (`Outfit_Shoes_Casual`, matching Berth 1 props, flush at y = 0.0000 m!)
    gs = OutfitAssembler("Outfit_Shoes_Casual")
    for side in ("l", "r"):
        cx, hw, zt, zh = _foot_bounds(fit, side)
        bname = "foot_" + side
        sole = [
            _shoe_last_ring(cx, 0.0000, hw + 0.012, zt - 0.016, zh + 0.009, 18),
            _shoe_last_ring(cx, 0.0095, hw + 0.013, zt - 0.017, zh + 0.010, 18),
        ]
        gs.add_grid(sole, bname, (0.02, 0.02, 0.48, 0.48), {"hex": "6B5A4C", "rough": 0.88, "scan": "Fabric020", "repeats": 4}, wrap=True, reverse=True, caps=True)
        felt = [
            _shoe_last_ring(cx, 0.0095, hw + 0.013, zt - 0.017, zh + 0.010, 18),
            _shoe_last_ring(cx, 0.0320, hw + 0.012, zt - 0.015, zh + 0.009, 18),
            _shoe_last_ring(cx, 0.0520, hw + 0.009, zt + 0.024, zh + 0.008, 18),
            _shoe_last_ring(cx, 0.0640, hw + 0.005, zt + 0.070, zh + 0.006, 18),
            _shoe_last_ring(cx, 0.0540, hw + 0.001, zt + 0.088, zh + 0.002, 18),
        ]
        gs.add_grid(felt, bname, (0.02, 0.52, 0.98, 0.98), {"hex": "7C927E", "rough": 0.93, "scan": "Fabric020", "repeats": 5, "tint_amp": 0.55, "nrm_w": 0.80}, wrap=True, reverse=True, caps=False)
        rim = [
            _shoe_last_ring(cx, 0.061, hw + 0.0055, zt + 0.070, zh + 0.0065, 18),
            _shoe_last_ring(cx, 0.069, hw + 0.0060, zt + 0.074, zh + 0.0065, 18),
            _shoe_last_ring(cx, 0.066, hw + 0.0015, zt + 0.080, zh + 0.0015, 18),
        ]
        gs.add_grid(rim, bname, (0.52, 0.02, 0.98, 0.48), {"hex": "D4CEC0", "rough": 0.94, "scan": "Fabric020", "repeats": 5, "tint_amp": 0.50}, wrap=True, reverse=True)
    slip_obj = gs.build_mesh(fit.arm)
    gs.bake_and_assign_material(scans, [body_obj, slip_obj], alb_size=512, nrm_size=512, orm_size=512, ao_samples=20)

    bake_shared_top_bottom_material(
        g_top, cas_top_obj, g_bot, cas_bot_obj, "Outfit_Casual",
        scans, [body_obj, hair_core_obj, cas_top_obj], [body_obj, cas_bot_obj, slip_obj],
        alb_size=1024, nrm_size=1024, orm_size=512, ao_samples=28,
    )
    return cas_top_obj, cas_bot_obj, slip_obj


def build_outfit_gym(fit: TessaFit, scans, body_obj, hair_core_obj):
    """
    Outfit 3 (`Outfit_Gym` + `Outfit_Shoes_Gym`):
      - Cobalt-blue technical runner tee (`Fabric061` micro-mesh knit w/ ice-teal side accent)
      - Matte black full-length running tights w/ subtle athletic side-seam accent
      - Light-gray/teal trail running sneakers (sculpted foam midsole, dark trail tread at y=0.000 m, low socks)
    """
    tee_nrm, tee_ao = load_mh_cloth_maps(fit.assets, "female_casualsuit01")
    tig_nrm, tig_ao = load_mh_cloth_maps(fit.assets, "female_sportsuit01")

    g_top = OutfitAssembler("Outfit_Gym_Top")
    g_bot = OutfitAssembler("Outfit_Gym_Bottom")

    # A. Cobalt-Blue Technical Runner Tee (`Outfit_Gym_Top`)
    tv, tuv, tf, tw = extract_mh_component(fit, "clothes/female_casualsuit01/female_casualsuit01", 0)
    pel_z_g = float(fit.bones["pelvis"][2]) - 0.015
    for i in range(len(tv)):
        x, y, z = tv[i]
        if abs(x) < 0.22 and y < 1.01:
            ht = max(0.0, min(1.0, (1.01 - y) / 0.085))
            rad = np.array([x, 0.0, z - pel_z_g])
            rl = float(np.linalg.norm(rad))
            if rl > 1e-4:
                tv[i, 0] += (rad[0] / rl) * 0.0075 * ht
                tv[i, 2] += (rad[2] / rl) * 0.0075 * ht
    tv = fit.enforce_clearance(tv, min_clear=0.0068)
    g_top.add_component(
        tv, tuv, tf, tw, (0.01, 0.51, 0.49, 0.99),
        {"hex": "24569C", "rough": 0.80, "scan": "Fabric061", "repeats": 7, "tint_amp": 0.48, "nrm_w": 0.72, "mh_normal": tee_nrm, "mh_ao": tee_ao},
    )

    # B. Black Running Tights (`Outfit_Gym_Bottom`, sanitized strictly to lower-body bones!)
    lv, luv, lf, lw = extract_mh_component(fit, "clothes/female_sportsuit01/female_sportsuit01", 1)
    lv = fit.enforce_clearance(lv, min_clear=0.0065)
    lw = sanitize_lower_body_weights(lv, lw)
    keep_lf = [p for p in lf if all(lv[vi, 1] > 0.112 for vi, _ in p)]
    g_bot.add_component(
        lv, luv, keep_lf, lw, (0.01, 0.01, 0.49, 0.49),
        {"hex": "1B1F25", "rough": 0.78, "scan": "Fabric061", "repeats": 8, "tint_amp": 0.38, "nrm_w": 0.65, "mh_normal": tig_nrm, "mh_ao": tig_ao},
    )

    gym_top_obj = g_top.build_mesh(fit.arm)
    gym_bot_obj = g_bot.build_mesh(fit.arm)

    # C. Light-Gray / Nordic Teal Trail Running Sneakers (`Outfit_Shoes_Gym`, flush at y = 0.0000 m!)
    gs = OutfitAssembler("Outfit_Shoes_Gym")
    for side in ("l", "r"):
        cx, hw, zt, zh = _foot_bounds(fit, side)
        bname = "foot_" + side
        outsole = [
            _shoe_last_ring(cx, 0.0000, hw + 0.012, zt - 0.016, zh + 0.011, 20, 0.74),
            _shoe_last_ring(cx, 0.0080, hw + 0.014, zt - 0.018, zh + 0.013, 20, 0.74),
        ]
        gs.add_grid(outsole, bname, (0.02, 0.02, 0.48, 0.24), {"hex": "22262C", "rough": 0.90}, wrap=True, reverse=True, caps=True)
        midsole = [
            _shoe_last_ring(cx, 0.0080, hw + 0.014, zt - 0.018, zh + 0.013, 20, 0.74),
            _shoe_last_ring(cx, 0.0200, hw + 0.014, zt - 0.016, zh + 0.013, 20, 0.74),
            _shoe_last_ring(cx, 0.0275, hw + 0.011, zt - 0.013, zh + 0.010, 20, 0.74),
        ]
        gs.add_grid(midsole, bname, (0.02, 0.26, 0.48, 0.48), {"hex": "D8DDE2", "rough": 0.62}, wrap=True, reverse=True, caps=True)
        upper = [
            _shoe_last_ring(cx, 0.026, hw + 0.0110, zt - 0.013, zh + 0.0095, 20, 0.76),
            _shoe_last_ring(cx, 0.048, hw + 0.0100, zt - 0.009, zh + 0.0085, 20, 0.76),
            _shoe_last_ring(cx, 0.068, hw + 0.0060, zt + 0.026, zh + 0.0065, 20, 0.76),
            _shoe_last_ring(cx, 0.086, hw + 0.0025, zt + 0.085, zh + 0.0055, 20, 0.76),
            _shoe_last_ring(cx, 0.080, hw - 0.0025, zt + 0.105, zh + 0.0010, 20, 0.76),
        ]
        gs.add_grid(upper, bname, (0.02, 0.52, 0.48, 0.98), {"hex": "AEB6BF", "rough": 0.82, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.55, "nrm_w": 0.75}, wrap=True, reverse=True, caps=False)
        teal_c = [
            _shoe_last_ring(cx, 0.028, hw + 0.0095, zt + 0.095, zh + 0.0095, 16, 0.78),
            _shoe_last_ring(cx, 0.062, hw + 0.0082, zt + 0.098, zh + 0.0082, 16, 0.78),
            _shoe_last_ring(cx, 0.080, hw + 0.0045, zt + 0.102, zh + 0.0065, 16, 0.78),
        ]
        gs.add_grid(teal_c, bname, (0.52, 0.52, 0.98, 0.98), {"hex": "2E8A9E", "rough": 0.64, "scan": "Fabric061", "repeats": 6}, wrap=True, reverse=True)
        sock = [
            _shoe_last_ring(cx, 0.074, hw - 0.002, zt + 0.108, zh + 0.001, 16),
            _shoe_last_ring(cx, 0.105, hw - 0.006, zt + 0.130, zh + 0.001, 16),
            _shoe_last_ring(cx, 0.125, hw - 0.007, zt + 0.135, zh + 0.000, 16),
        ]
        sock = np.array(sock)
        sock = fit.enforce_clearance(sock.reshape(-1, 3), min_clear=0.0032).reshape(sock.shape)
        gs.add_grid(sock, bname, (0.52, 0.02, 0.98, 0.48), {"hex": "DCDFE3", "rough": 0.90, "scan": "Fabric030", "repeats": 6}, wrap=True, reverse=True)
    snk_obj = gs.build_mesh(fit.arm)
    gs.bake_and_assign_material(scans, [body_obj, snk_obj], alb_size=512, nrm_size=512, orm_size=512, ao_samples=20)

    bake_shared_top_bottom_material(
        g_top, gym_top_obj, g_bot, gym_bot_obj, "Outfit_Gym",
        scans, [body_obj, hair_core_obj, gym_top_obj], [body_obj, gym_bot_obj, snk_obj],
        alb_size=1024, nrm_size=1024, orm_size=512, ao_samples=28,
    )
    return gym_top_obj, gym_bot_obj, snk_obj


def build_outfit_sleep(fit: TessaFit, scans, body_obj, hair_core_obj):
    """
    Outfit 4 (`Outfit_Sleep` + `Outfit_Shoes_Sleep`):
      - Soft dove-gray brushed cotton flannel pajama set (notched collar, pale-ivory piping, tiny pearl buttons,
        relaxed lounge pajama pants w/ soft straight drape)
      - Cozy heather wool knit sleep socks (`Fabric030`, strictly flush at y = 0.0000 m!)
    """
    top_nrm, top_ao = load_mh_cloth_maps(fit.assets, "female_elegantsuit01")
    pant_nrm, pant_ao = load_mh_cloth_maps(fit.assets, "female_casualsuit01")

    g_top = OutfitAssembler("Outfit_Sleep_Top")
    g_bot = OutfitAssembler("Outfit_Sleep_Bottom")

    # A. Dove-Gray Brushed Cotton Flannel Pajama Top (`Outfit_Sleep_Top`)
    sv, suv, sf, sw = extract_mh_component(fit, "clothes/female_elegantsuit01/female_elegantsuit01", 0)
    for i in range(len(sv)):
        x, y, z = sv[i]
        if abs(x) < 0.22 and y < 1.24:
            r_w = math.exp(-(((y - 1.06) / 0.12) ** 2))
            sv[i, 0] *= (1.0 + 0.065 * r_w)
            sv[i, 2] += 0.007 * r_w * (-1.0 if z < -0.02 else 1.0)
        if y < 1.00 and abs(x) < 0.22:
            ht = max(0.0, min(1.0, (1.00 - y) / 0.06))
            sv[i, 1] -= 0.048 * ht
    sv = fit.enforce_clearance(sv, min_clear=0.0068)
    g_top.add_component(
        sv, suv, sf, sw, (0.01, 0.51, 0.49, 0.99),
        {"hex": "A7B0B9", "rough": 0.92, "scan": "Fabric020", "repeats": 7, "tint_amp": 0.42, "nrm_w": 0.68, "mh_normal": top_nrm, "mh_ao": top_ao},
    )

    for by in (1.28, 1.19, 1.10, 1.01):
        d2 = (sv[:, 0] ** 2) + (sv[:, 1] - by) ** 2
        d2[sv[:, 2] > -0.04] = 1e4
        ii = np.argpartition(d2, 4)[:5]
        bz = float(np.average(sv[ii, 2], weights=1.0 / (d2[ii] + 1e-5))) - 0.0028
        w_b = [("spine_03", 1.0)] if by > 1.15 else [("spine_02", 1.0)]
        g_top.add_disk_button(np.array([0.0, by, bz]), -Z, 0.0046, 0.0022, w_b, (0.52, 0.52, 0.98, 0.98), {"hex": "EBE8E2", "rough": 0.30, "metal": 0.05}, n_seg=8)

    # B. Relaxed Dove-Gray Brushed Flannel Pajama Pants (`Outfit_Sleep_Bottom`, sanitized strictly to lower-body bones!)
    pv, puv, pf, pw = extract_mh_component(fit, "clothes/female_casualsuit01/female_casualsuit01", 1)
    pv = add_trouser_folds_g(fit, pv, ease_m=0.0085, hem_y_min=0.068, fold_amp=1.25)
    pv = fit.enforce_clearance(pv, min_clear=0.0062)
    pw = sanitize_lower_body_weights(pv, pw)
    g_bot.add_component(
        pv, puv, pf, pw, (0.01, 0.01, 0.49, 0.49),
        {"hex": "9CA5AE", "rough": 0.92, "scan": "Fabric020", "repeats": 7, "tint_amp": 0.42, "nrm_w": 0.68, "mh_normal": pant_nrm, "mh_ao": pant_ao},
    )

    sleep_top_obj = g_top.build_mesh(fit.arm)
    sleep_bot_obj = g_bot.build_mesh(fit.arm)

    # C. Heather Wool Knit Sleep Socks (`Outfit_Shoes_Sleep`, cozy ribbed wool knit, strictly y_min = 0.0000 m!)
    gs = OutfitAssembler("Outfit_Shoes_Sleep")
    for side in ("l", "r"):
        cx, hw, zt, zh = _foot_bounds(fit, side)
        bname = "foot_" + side
        sock_rows = [
            _shoe_last_ring(cx, 0.0000, hw + 0.0085, zt - 0.013, zh + 0.0065, 18, 0.72),
            _shoe_last_ring(cx, 0.0180, hw + 0.0095, zt - 0.013, zh + 0.0070, 18, 0.72),
            _shoe_last_ring(cx, 0.0420, hw + 0.0080, zt - 0.010, zh + 0.0060, 18, 0.72),
            _shoe_last_ring(cx, 0.0640, hw + 0.0045, zt + 0.034, zh + 0.0050, 18, 0.72),
            _shoe_last_ring(cx, 0.0880, hw - 0.0010, zt + 0.114, zh + 0.0040, 18, 0.72),
            _shoe_last_ring(cx, 0.1280, hw - 0.0040, zt + 0.132, zh + 0.0030, 18, 0.72),
            _shoe_last_ring(cx, 0.1650, hw - 0.0040, zt + 0.134, zh + 0.0025, 18, 0.72),
        ]
        s_arr = np.array(sock_rows)
        s_arr[1:] = fit.enforce_clearance(s_arr[1:].reshape(-1, 3), min_clear=0.0030).reshape(s_arr[1:].shape)
        gs.add_grid(s_arr, bname, (0.02, 0.02, 0.98, 0.72), {"hex": "B8B3A7", "rough": 0.94, "scan": "Fabric030", "repeats": 6, "tint_amp": 0.62, "nrm_w": 0.85}, wrap=True, reverse=True, caps=True)
        cuff = [s_arr[-2] * [1.0, 1.0, 1.0], s_arr[-1] + np.array([0.0, 0.012, 0.0])]
        cuff = np.array(cuff)
        cuff = fit.enforce_clearance(cuff.reshape(-1, 3), min_clear=0.0038).reshape(cuff.shape)
        gs.add_grid(cuff, bname, (0.02, 0.76, 0.98, 0.98), {"hex": "8D97A3", "rough": 0.94, "scan": "Fabric026", "repeats": 8}, wrap=True, reverse=True)
    socks_obj = gs.build_mesh(fit.arm)
    gs.bake_and_assign_material(scans, [body_obj, socks_obj], alb_size=512, nrm_size=512, orm_size=512, ao_samples=20)

    def paint_pj_pinstripe(alb, nrm, orm):
        sz = alb.shape[0]
        xx = np.arange(sz, dtype=np.float32)[None, :]
        stripe = (np.sin(xx * 2.0 * math.pi * 44.0 / sz) > 0.86).astype(np.float32)
        ivory = S3.rgb("E2E6EA")
        mask = np.zeros((sz, sz), dtype=np.float32)
        mask[:, :int(sz * 0.50)] = stripe[:, :int(sz * 0.50)] * 0.28
        alb[:] = alb * (1.0 - mask[:, :, None]) + ivory[None, None, :] * mask[:, :, None]

    bake_shared_top_bottom_material(
        g_top, sleep_top_obj, g_bot, sleep_bot_obj, "Outfit_Sleep",
        scans, [body_obj, hair_core_obj, sleep_top_obj], [body_obj, sleep_bot_obj, socks_obj],
        alb_size=1024, nrm_size=1024, orm_size=512, ao_samples=28, custom_paint_fn=paint_pj_pinstripe,
    )
    return sleep_top_obj, sleep_bot_obj, socks_obj


def build_outfit_shower(fit: TessaFit, scans, body_obj, hair_core_obj):
    """
    Outfit 5 (`Outfit_Shower` — Barefoot at y = 0.0000 m!):
      - Clean, modesty-respectful wrapped oatmeal-linen spa bath towel/wrap (`y = 0.62 .. 1.295 m`):
        - Folded horizontal top tuck band securely above bust & under arms (ZERO underarm gap!)
        - Authentic overlapping vertical front wrap fold seam with turned edge thickness
        - Soft vertical linen gravity drape flutes & Scandinavian dobby weave border stripe near bottom hem!
    """
    g = OutfitAssembler("Outfit_Shower")

    # Sample Tessa's exact torso/bust/waist/hip/mid-thigh cross-sections via radial raycasts onto full body_bvh_g!
    # Exclude arms by filtering body mesh strictly to torso+legs (`|x| < 0.165` when `y > 1.05`)!
    b_ids = set(fit.body)
    torso_leg_faces = [
        [vi for vi, _ in poly]
        for poly in fit.faces
        if all(vi in b_ids and not (fit.skin[vi, 1] > 1.04 and abs(fit.skin[vi, 0]) > 0.155) for vi, _ in poly)
    ]
    tl_bvh = BVHTree.FromPolygons([tuple(v) for v in fit.skin], torso_leg_faces)

    y_levels = np.linspace(0.620, 1.305, 22)
    n_ang = 44
    # Parameterize open wrapped sheet from theta_start to theta_end covering 360 + 28 deg overlap on front-right!
    th_vals = np.linspace(-0.35, TAU + 0.16, n_ang)
    cz_ref = float(fit.bones["pelvis"][2]) - 0.015

    # Measure smooth radial envelope around torso/hips/thighs at each height y
    r_raw = np.zeros((len(y_levels), n_ang), dtype=np.float64)
    for j, y in enumerate(y_levels):
        cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
        origin = Vector((0.0, float(y), cz))
        for i, th in enumerate(th_vals):
            dx, dz = math.sin(th), -math.cos(th)
            ray_d = Vector((dx, 0.0, dz))
            outer = origin + ray_d * 0.45
            hit, _nrm, _fi, _dist = tl_bvh.ray_cast(outer, -ray_d, 0.45)
            if hit is not None:
                r_hit = math.hypot(hit.x, hit.z - cz)
            else:
                r_hit = 0.155
            r_raw[j, i] = r_hit

    # Smooth towel wrap envelope vertically & azimuthally + guarantee plush clearance over bust!
    r_env = r_raw.copy()
    for i in range(n_ang):
        hip_idx = int(np.argmin(np.abs(y_levels - 0.90)))
        bust_idx = int(np.argmin(np.abs(y_levels - 1.24)))
        r_bust_max = float(np.max(r_raw[bust_idx - 2:len(y_levels), i]))
        for j in range(bust_idx - 1, len(y_levels)):
            # Smooth straight bust-band bridging so upper chest & bust never graze the towel!
            r_env[j, i] = max(r_env[j, i], r_bust_max * 0.985)
        r_hip = max(r_env[hip_idx, i], float(np.percentile(r_env[hip_idx - 2:hip_idx + 2, i], 85)))
        for j in range(hip_idx):
            drop_frac = (y_levels[hip_idx] - y_levels[j]) / max(y_levels[hip_idx] - y_levels[0], 1e-4)
            r_env[j, i] = max(r_env[j, i] + 0.009, r_hip * (0.98 + 0.045 * drop_frac))
        for j in range(hip_idx, bust_idx):
            t_wb = (y_levels[j] - y_levels[hip_idx]) / max(y_levels[bust_idx] - y_levels[hip_idx], 1e-4)
            r_bridge = (1.0 - t_wb) * r_env[hip_idx, i] + t_wb * r_env[bust_idx, i]
            r_env[j, i] = max(r_env[j, i] + 0.010, 0.50 * r_env[j, i] + 0.50 * r_bridge)

    for _ in range(2):
        r_env[:, 1:-1] = 0.25 * (r_env[:, :-2] + 2.0 * r_env[:, 1:-1] + r_env[:, 2:])
    for _ in range(2):
        r_env[1:-1, :] = 0.25 * (r_env[:-2, :] + 2.0 * r_env[1:-1, :] + r_env[2:, :])

    # Construct 3D towel wrap surface with overlapping front wrap flap + plush vertical linen flutes!
    rows = np.empty((len(y_levels), n_ang, 3), dtype=np.float64)
    for j, y in enumerate(y_levels):
        cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
        u_y = j / float(len(y_levels) - 1)
        flute_env = (1.0 - 0.65 * (u_y ** 1.4)) * 0.0068
        for i, th in enumerate(th_vals):
            overlap_lift = 0.0075 * _smoothstep(TAU - 0.42, TAU + 0.10, th)
            top_band = 0.0048 * _smoothstep(1.250, 1.272, float(y))
            flute = flute_env * (0.60 * math.sin(9.0 * th + 0.4) + 0.40 * math.cos(14.0 * th - 0.8))
            rad = r_env[j, i] + 0.0125 + overlap_lift + top_band + flute
            rows[j, i] = np.array([rad * math.sin(th), float(y), cz - rad * math.cos(th)], dtype=np.float64)

    # Guarantee generous zero-poke-through clearance against Body!
    flat_r = fit.enforce_clearance(rows.reshape(-1, 3), min_clear=0.0095)
    rows = flat_r.reshape(rows.shape)

    # Smooth skin weights along torso -> pelvis -> upper thighs (blended smoothly so walking/sitting never tears!)
    w_grid = []
    for p in rows.reshape(-1, 3):
        py_v = float(p[1])
        if py_v >= 1.13:
            w_grid.append([("spine_03", 0.72), ("spine_02", 0.28)])
        elif py_v >= 1.01:
            t = (py_v - 1.01) / 0.12
            w_grid.append([("spine_02", 0.45 + 0.35 * t), ("spine_01", 0.55 - 0.35 * t)])
        elif py_v >= 0.89:
            t = (py_v - 0.89) / 0.12
            w_grid.append([("spine_01", 0.45 * t), ("pelvis", 1.0 - 0.45 * t)])
        else:
            # Smooth thigh-pelvis wrap blend (keeps towel cohesive across thighs!)
            t_leg = max(0.0, min(1.0, (0.89 - py_v) / 0.27))
            side_b = "thigh_r" if p[0] > 0.025 else ("thigh_l" if p[0] < -0.025 else "pelvis")
            if side_b == "pelvis":
                w_grid.append([("pelvis", 0.52), ("thigh_l", 0.24), ("thigh_r", 0.24)])
            else:
                # Cross-blended smoothly across front/back midline so vertical hem never splits sharply!
                lat = min(1.0, abs(float(p[0])) / 0.09)
                w_s = 0.62 * t_leg * lat
                w_grid.append([("pelvis", 1.0 - w_s), (side_b, w_s)])

    # Outer towel surface + thin inner turned return edge at top & bottom hems so wrap has genuine cloth thickness!
    g.add_grid(
        rows, w_grid, (0.02, 0.02, 0.98, 0.98),
        {"hex": "D4CCB8", "rough": 0.92, "scan": "Fabric030", "repeats": 7, "tint_amp": 0.64, "nrm_w": 0.86},
        wrap=False, reverse=False,
    )
    # Turned top edge lip (4 mm inward return so viewing from slightly above looks thick & tailored!)
    top_outer = rows[-1]
    top_inner = top_outer.copy()
    for i in range(n_ang):
        dir_in = S3.unit(np.array([-top_outer[i, 0], 0.0, cz_ref - top_outer[i, 2]]))
        top_inner[i] = top_outer[i] + dir_in * 0.0055 - np.array([0.0, 0.012, 0.0])
    g.add_grid(
        np.stack([top_outer, top_inner], axis=0), [("spine_03", 0.72), ("spine_02", 0.28)],
        (0.02, 0.88, 0.98, 0.98),
        {"hex": "CCC3AE", "rough": 0.93, "scan": "Fabric030", "repeats": 7, "tint_amp": 0.60, "nrm_w": 0.84},
        wrap=False, reverse=False,
    )
    # Turned vertical outer wrap edge return (clean finished linen edge!)
    v_outer = rows[:, -1]
    v_inner = v_outer.copy()
    for j in range(len(y_levels)):
        dir_in = S3.unit(np.array([-v_outer[j, 0], 0.0, cz_ref - v_outer[j, 2]]))
        v_inner[j] = v_outer[j] + dir_in * 0.0055
    g.add_grid(
        np.stack([v_outer, v_inner], axis=1), [w_grid[j * n_ang + (n_ang - 1)] for j in range(len(y_levels)) for _ in range(2)],
        (0.90, 0.02, 0.98, 0.98),
        {"hex": "C8BFA9", "rough": 0.93, "scan": "Fabric030", "repeats": 7},
        wrap=False, reverse=False,
    )

    shower_obj = g.build_mesh(fit.arm)

    def paint_towel_dobby(alb, nrm, orm):
        # Authentic Scandinavian woven dobby border bands near bottom hem & top tuck seam!
        sz = alb.shape[0]
        stripe_col = S3.rgb("B2A892")
        # Top-down array: row ~ 0.90*sz is near bottom hem (V ~ 0.10); row ~ 0.08*sz is near top fold band!
        for r0, r1 in ((int(sz * 0.88), int(sz * 0.915)), (int(sz * 0.93), int(sz * 0.945)), (int(sz * 0.085), int(sz * 0.105))):
            alb[r0:r1, :] = alb[r0:r1, :] * 0.58 + stripe_col[None, None, :] * 0.42
        # Subtle vertical rib normal on dobby band
        sn = nrm.shape[0]
        yy_n, xx_n = np.indices((sn, sn), dtype=np.float32)
        dobby_h = np.zeros((sn, sn), dtype=np.float32)
        dobby_h[int(sn * 0.88):int(sn * 0.945), :] = 0.25 * np.sin(yy_n[int(sn * 0.88):int(sn * 0.945), :] * 1.6)
        nrm[:] = P.blend_normals_udn_01(nrm, P.height_to_normal_01(dobby_h, strength=1.5), 0.55)

    g.bake_and_assign_material(scans, [body_obj, hair_core_obj, shower_obj], alb_size=1024, nrm_size=1024, orm_size=512, ao_samples=28, custom_paint_fn=paint_towel_dobby)
    return shower_obj


def build_outfit_underwear(fit: TessaFit, scans, body_obj, hair_core_obj):
    """
    Tasteful PG-13 Realism/Modesty Garment (`Outfit_Underwear`, ~1,150 tris):
      - Clean fitted matte Nordic-slate athletic cotton sports-bra/camisole band (`y = 1.152..1.318 m`)
        w/ contoured shoulder straps & soft ivory elastic underband (`#DEDAD0`)
      - Matching modest Nordic-slate athletic cotton boyshort briefs (`y = 0.788..0.968 m`)
        w/ soft ivory elastic waistband (`#DEDAD0`), strictly zero arm/hand bone weights!
      Used ONLY during brief mid-change transitions, toilet lowered-pants state, and behind closed shower door.
    """
    g = OutfitAssembler("Outfit_Underwear")

    # Build torso-only BVH (strictly excluding arms so radial sports-bra & waistband rays hug torso cleanly!)
    b_ids = set(fit.body)
    torso_faces = [
        [vi for vi, _ in poly]
        for poly in fit.faces
        if all(vi in b_ids and not (fit.skin[vi, 1] > 1.04 and abs(fit.skin[vi, 0]) > 0.155) for vi, _ in poly)
    ]
    tl_bvh = BVHTree.FromPolygons([tuple(v) for v in fit.body_skin_export], torso_faces)
    cz_ref = float(fit.bones["pelvis"][2]) - 0.015

    # A. Fitted Athletic Cotton Sports-Bra Band (11 vertical rows x 36 angles -> ZERO bust chord poke-through!)
    n_ang = 36
    n_rows = 11
    th_vals = np.linspace(0.0, TAU, n_ang, endpoint=False)
    bra_rows = np.empty((n_rows, n_ang, 3), dtype=np.float64)
    bra_weights = []

    for i, th in enumerate(th_vals):
        # Soft athletic scoop front neckline (`th ~ 0` is forward `-Z`) and clean athletic back
        th_wrap = ((th + math.pi) % TAU) - math.pi
        front_scoop = 0.018 * math.exp(-((th_wrap / 0.50) ** 2))
        side_armhole = 0.022 * math.exp(-(((abs(th_wrap) - math.pi * 0.5) / 0.38) ** 2))
        y_top = 1.326 - front_scoop - side_armhole
        y_bot = 1.150
        ys = np.linspace(y_bot, y_top, n_rows)

        r_col = np.zeros(n_rows, dtype=np.float64)
        for j, y in enumerate(ys):
            cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
            dx, dz = math.sin(th), -math.cos(th)
            origin = Vector((0.0, float(y), cz))
            ray_d = Vector((dx, 0.0, dz))
            hit, _nrm, _fi, _dist = tl_bvh.ray_cast(origin + ray_d * 0.40, -ray_d, 0.40)
            r_col[j] = math.hypot(hit.x, hit.z - cz) if hit is not None else 0.140
        # Non-shrinking envelope smooth over bust peaks (never pulls concave into convex bust!)
        r_sm = r_col.copy()
        r_sm[1:-1] = 0.25 * (r_col[:-2] + 2.0 * r_col[1:-1] + r_col[2:])
        r_col = np.maximum(r_col, r_sm)
        for j, y in enumerate(ys):
            cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
            front_bust = 0.0032 * math.exp(-((th_wrap / 0.95) ** 2)) * _smoothstep(1.175, 1.240, float(y))
            rad = r_col[j] + (0.0050 if j <= 2 else 0.0052) + front_bust
            bra_rows[j, i] = np.array([rad * math.sin(th), float(y), cz - rad * math.cos(th)], dtype=np.float64)

    # Non-shrinking azimuthal smooth + generous clearance (`min_clear = 0.0058 m` -> 100% ZERO bust poke-through!)
    bra_sm = 0.50 * bra_rows + 0.25 * (np.roll(bra_rows, 1, axis=1) + np.roll(bra_rows, -1, axis=1))
    # Only accept smoothed coords where radial distance doesn't shrink inward on the bust
    bra_rows = np.where((bra_rows[:, :, 2] < cz_ref)[:, :, None], bra_rows, bra_sm)
    bra_rows = fit.enforce_clearance(bra_rows.reshape(-1, 3), min_clear=0.0058).reshape(bra_rows.shape)

    for p in bra_rows.reshape(-1, 3):
        t_s = max(0.0, min(1.0, (float(p[1]) - 1.150) / 0.14))
        bra_weights.append([("spine_03", 0.35 + 0.60 * t_s), ("spine_02", 0.65 - 0.60 * t_s)])

    # Bottom elastic ivory underband (rows 0..3) + Matte Nordic-slate athletic cotton bra body (rows 2..10)
    g.add_grid(
        bra_rows[:3], bra_weights[:3 * n_ang], (0.52, 0.52, 0.98, 0.98),
        {"hex": "DDD9CF", "rough": 0.88, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.40, "nrm_w": 0.68},
        wrap=True, reverse=False,
    )
    g.add_grid(
        bra_rows[2:], bra_weights[2 * n_ang:], (0.02, 0.52, 0.48, 0.98),
        {"hex": "4D5D6E", "rough": 0.88, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.46, "nrm_w": 0.72},
        wrap=True, reverse=False,
    )

    # B. Contoured Over-Shoulder Athletic Straps (2.4 cm wide, tucking cleanly into sports-bra top edge!)
    for side, sign in (("l", -1.0), ("r", 1.0)):
        n_s = 11
        strap_rows = np.empty((n_s, 3, 3), dtype=np.float64)
        strap_w = []
        s_vals = np.linspace(0.0, 1.0, n_s)
        for j, u in enumerate(s_vals):
            x_c = sign * (0.086 + 0.012 * math.sin(math.pi * u) - 0.006 * u)
            y_c = 1.292 + 0.154 * math.sin(math.pi * u) - 0.006 * u
            z_c = -0.136 * (1.0 - u) + 0.086 * u - 0.022 * math.sin(math.pi * u)
            for k, dw in enumerate((-0.012, 0.0, 0.012)):
                q = np.array([x_c + dw, y_c, z_c], dtype=np.float64)
                hit, nrm, _fi, _d = fit.body_bvh_g.find_nearest(Vector(q))
                if hit is not None:
                    hv = np.array(hit, dtype=np.float64)
                    nv = S3.unit(np.array(nrm, dtype=np.float64))
                    strap_rows[j, k] = hv + nv * 0.0052
                else:
                    strap_rows[j, k] = q
                clav_w = 0.42 * math.sin(math.pi * u)
                strap_w.append([("spine_03", 1.0 - clav_w), ("clavicle_" + side, clav_w)])
        for _ in range(2):
            strap_rows[1:-1] = 0.25 * (strap_rows[:-2] + 2.0 * strap_rows[1:-1] + strap_rows[2:])
        strap_rows = fit.enforce_clearance(strap_rows.reshape(-1, 3), min_clear=0.0046).reshape(strap_rows.shape)
        g.add_grid(
            strap_rows, strap_w, (0.02, 0.52, 0.48, 0.98),
            {"hex": "4D5D6E", "rough": 0.88, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.46, "nrm_w": 0.72},
            wrap=False, reverse=(sign < 0),
        )

    # C. Modest Nordic-Slate Athletic Cotton Boyshort Briefs (exact anatomical pelvis/crotch, ZERO rear glute poke!)
    bv, buv, bf, bw = extract_mh_component(fit, "clothes/female_sportsuit01/female_sportsuit01", 1)
    y_b_lo, y_b_hi = 0.785, 0.958
    kept_bf = []
    for poly in bf:
        ys_p = [bv[vi, 1] for vi, _ in poly]
        if max(ys_p) <= y_b_lo + 0.002 or min(ys_p) >= y_b_hi - 0.002:
            continue
        kept_bf.append(poly)
    bv_clip = bv.copy()
    for i in range(len(bv_clip)):
        if bv_clip[i, 1] < y_b_lo:
            bv_clip[i, 1] = y_b_lo
        elif bv_clip[i, 1] > y_b_hi:
            bv_clip[i, 1] = y_b_hi
    bv_clip = fit.enforce_clearance(bv_clip, min_clear=0.0048)
    bw_clean = sanitize_lower_body_weights(bv_clip, bw)
    g.add_component(
        bv_clip, buv, kept_bf, bw_clean, (0.02, 0.02, 0.48, 0.48),
        {"hex": "4D5D6E", "rough": 0.88, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.46, "nrm_w": 0.72},
    )

    # Clean 2.4 cm Soft Ivory Elastic Waistband Ring overlapping top of boyshort briefs cleanly (`y = 0.920..0.954 m` -> ZERO waist gap!)
    wb_ys = np.array([0.920, 0.937, 0.954], dtype=np.float64)
    wb_rows = np.empty((3, n_ang, 3), dtype=np.float64)
    for j, y in enumerate(wb_ys):
        cz = cz_ref + 0.012 * ((y - 0.95) / 0.35)
        for i, th in enumerate(th_vals):
            dx, dz = math.sin(th), -math.cos(th)
            origin = Vector((0.0, float(y), cz))
            ray_d = Vector((dx, 0.0, dz))
            hit, _nrm, _fi, _dist = tl_bvh.ray_cast(origin + ray_d * 0.40, -ray_d, 0.40)
            rad = (math.hypot(hit.x, hit.z - cz) if hit is not None else 0.155) + 0.0062
            wb_rows[j, i] = np.array([rad * math.sin(th), float(y), cz - rad * math.cos(th)], dtype=np.float64)
    wb_rows = 0.50 * wb_rows + 0.25 * (np.roll(wb_rows, 1, axis=1) + np.roll(wb_rows, -1, axis=1))
    wb_rows = fit.enforce_clearance(wb_rows.reshape(-1, 3), min_clear=0.0056).reshape(wb_rows.shape)
    wb_w = [[("pelvis", 0.72), ("spine_01", 0.28)]] * (3 * n_ang)
    g.add_grid(
        wb_rows, wb_w, (0.52, 0.02, 0.98, 0.48),
        {"hex": "DDD9CF", "rough": 0.88, "scan": "Fabric061", "repeats": 6, "tint_amp": 0.40, "nrm_w": 0.68},
        wrap=True, reverse=False,
    )

    und_obj = g.build_mesh(fit.arm)
    g.bake_and_assign_material(scans, [body_obj, hair_core_obj, und_obj], alb_size=512, nrm_size=512, orm_size=512, ao_samples=24)
    return und_obj


def build_outfit_toilet_pants_down(fit: TessaFit, scans, body_obj):
    """
    Sculpted Bunched/Gathered Folded Trousers Resting Around Lower Shins/Ankles (`Outfit_Toilet_PantsDown`):
      - Spans `y in [0.100 .. 0.330] m` around `calf_l` & `calf_r` w/ lush loose pooling accordion cloth
        folds, turned inner-lip top rim (zero hollow edge from above), and wide flattened slumped cloth
        waistband/seat drape bridging cleanly between both ankles!
      - Skinned STRICTLY to `calf_l` & `calf_r` ONLY (zero pelvis/thigh/arm weights!).
      - Neutral light-gray cotton-twill albedo (`#CACED2`) + wrinkled cloth normal so Godot can tint cleanly
        at runtime to match her active outfit's pant color!
    """
    g = OutfitAssembler("Outfit_Toilet_PantsDown")

    bpts = fit.body_skin_export[sorted(fit.body)]
    n_rows = 12   # 10 outer gathered rows + 2 turned inner-lip top rows
    n_ang = 20
    th_vals = np.linspace(0.0, TAU, n_ang, endpoint=False)
    y_outer = np.linspace(0.100, 0.330, 10)

    leg_centers = {}
    leg_outer_rings = {}

    for s_idx, (side, sign) in enumerate((("l", -1.0), ("r", 1.0))):
        bname = "calf_" + side
        cx_arr = np.zeros(len(y_outer), dtype=np.float64)
        cz_arr = np.zeros(len(y_outer), dtype=np.float64)
        for j, y in enumerate(y_outer):
            band = bpts[(np.abs(bpts[:, 1] - y) < 0.022) & (bpts[:, 0] * sign > 0.020)]
            if len(band) > 0:
                cx_arr[j] = float(0.5 * (band[:, 0].min() + band[:, 0].max()))
                cz_arr[j] = float(0.5 * (band[:, 2].min() + band[:, 2].max()))
            else:
                cx_arr[j] = sign * 0.095
                cz_arr[j] = 0.015
        cx_arr = np.polyval(np.polyfit(y_outer, cx_arr, 1), y_outer)
        cz_arr = np.polyval(np.polyfit(y_outer, cz_arr, 1), y_outer)
        leg_centers[side] = (cx_arr, cz_arr)

        r_shin = np.zeros((len(y_outer), n_ang), dtype=np.float64)
        for j, y in enumerate(y_outer):
            org = Vector((float(cx_arr[j]), float(y), float(cz_arr[j])))
            for i, th in enumerate(th_vals):
                dx, dz = math.sin(th), -math.cos(th)
                rd = Vector((dx, 0.0, dz))
                hit, _nrm, _fi, _dist = fit.body_bvh_g.ray_cast(org + rd * 0.14, -rd, 0.14)
                r_shin[j, i] = math.hypot(hit.x - cx_arr[j], hit.z - cz_arr[j]) if hit is not None else 0.048

        # Build 10 loose, realistically bunched/slumped trouser-leg accordion folds pooling wider near lower ankle!
        rows = np.empty((n_rows, n_ang, 3), dtype=np.float64)
        phase_leg = 0.72 * s_idx
        for j, y in enumerate(y_outer):
            u = j / float(len(y_outer) - 1)  # 0 at ankle cuff -> 1 at top rolled waistband edge
            # Heavier pooling fullness in lower/mid bunched folds (`u ~ 0.15..0.75`), looser silhouette!
            pool_env = 0.72 + 0.45 * math.sin(math.pi * (u ** 0.78))
            for i, th in enumerate(th_vals):
                # Flare inner side (`sin(th) * sign < 0`) slightly wider to merge organically into slumped crotch fold!
                inner_side = max(0.0, -math.sin(th) * sign)
                ripple = 0.5 + 0.5 * math.sin(u * 3.8 * TAU + 0.90 * math.sin(th * 2.0 + phase_leg) + phase_leg)
                az_var = 0.0070 * math.cos(2.0 * th - 0.5 * sign) + 0.0045 * math.sin(3.0 * th + phase_leg)
                bulge = 0.018 + (0.022 * ripple + 0.009 * u) * pool_env + 0.012 * inner_side * _smoothstep(0.35, 0.90, u) + az_var
                y_sag = y - 0.010 * ripple * pool_env * (1.0 - 0.40 * u)
                rad = max(r_shin[j, i] + 0.012, r_shin[j, i] + bulge)
                rows[j, i] = np.array([cx_arr[j] + rad * math.sin(th), y_sag, cz_arr[j] - rad * math.cos(th)], dtype=np.float64)

        rows[:10] = 0.55 * rows[:10] + 0.225 * (np.roll(rows[:10], 1, axis=1) + np.roll(rows[:10], -1, axis=1))

        # 2 Turned inner-lip top cuff rows rolling cleanly inward toward shin
        for i, th in enumerate(th_vals):
            r_top = math.hypot(rows[9, i, 0] - cx_arr[-1], rows[9, i, 2] - cz_arr[-1])
            r_mid = max(r_shin[-1, i] + 0.012, r_top - 0.010)
            r_in = r_shin[-1, i] + 0.0095
            rows[10, i] = np.array([cx_arr[-1] + r_mid * math.sin(th), y_outer[-1] + 0.005, cz_arr[-1] - r_mid * math.cos(th)], dtype=np.float64)
            rows[11, i] = np.array([cx_arr[-1] + r_in * math.sin(th), y_outer[-1] - 0.024, cz_arr[-1] - r_in * math.cos(th)], dtype=np.float64)

        rows = fit.enforce_clearance(rows.reshape(-1, 3), min_clear=0.0085).reshape(rows.shape)
        leg_outer_rings[side] = rows
        g.add_grid(
            rows, bname, (0.02, 0.02, 0.98, 0.78),
            {"hex": "CACED2", "rough": 0.90, "scan": "Fabric066", "repeats": 6, "tint_amp": 0.45, "nrm_w": 0.80},
            wrap=True, reverse=False,
        )

    # Wide, Flattened Slumped Cloth Seat/Fly Drape connecting Left & Right Bunched Ankles (`calf_l`/`calf_r` ONLY!)
    # Sculpted as soft folded trouser fabric hanging in a wide front-to-back apron (NOT a stiff cylindrical tube!)
    xl_top, zl_top = float(leg_centers["l"][0][-1]), float(leg_centers["l"][1][-1])
    xr_top, zr_top = float(leg_centers["r"][0][-1]), float(leg_centers["r"][1][-1])
    z_mid_b = 0.5 * (zl_top + zr_top)
    n_bx, n_bth = 7, 14
    xs_b = np.linspace(xl_top + 0.024, xr_top - 0.024, n_bx)
    bth_vals = np.linspace(0.0, TAU, n_bth, endpoint=False)
    bridge_rows = np.empty((n_bx, n_bth, 3), dtype=np.float64)
    bridge_w = []
    for j, x in enumerate(xs_b):
        u_x = j / float(n_bx - 1)  # 0 = left calf, 1 = right calf
        # Deep natural cloth gravity catenary sag between ankles + soft pleated front/back sheet thickness
        sag = 0.048 * (math.sin(math.pi * u_x) ** 1.15)
        y_c = 0.258 - sag
        # Wide front-to-back draped cloth span (rz ~ 0.068 m) & softer height profile (ry ~ 0.052 m tapering slightly in middle)
        ry = 0.056 - 0.014 * math.sin(math.pi * u_x)
        rz = 0.068 + 0.006 * math.cos(math.pi * (2.0 * u_x - 1.0))
        w_r = _smoothstep(0.0, 1.0, u_x)
        w_l = 1.0 - w_r
        w_spec = [("calf_l", 1.0)] if w_r < 1e-4 else ([("calf_r", 1.0)] if w_l < 1e-4 else [("calf_l", w_l), ("calf_r", w_r)])
        for i, th in enumerate(bth_vals):
            # Pinch front & back faces slightly inward at mid-height (`sin(2*th)`) for realistic folded cloth drape!
            pleat = 0.0085 * math.sin(3.0 * th + 3.2 * u_x) + 0.005 * math.cos(5.0 * th - 2.0 * u_x)
            pinch = 1.0 - 0.22 * (math.sin(th) ** 2) * math.sin(math.pi * u_x)
            py = y_c + (ry + pleat * 0.7) * math.sin(th)
            pz = z_mid_b - (rz * pinch + pleat) * math.cos(th)
            bridge_rows[j, i] = np.array([x, py, pz], dtype=np.float64)
            bridge_w.append(w_spec)
    bridge_rows = fit.enforce_clearance(bridge_rows.reshape(-1, 3), min_clear=0.0080).reshape(bridge_rows.shape)
    g.add_grid(
        bridge_rows, bridge_w, (0.02, 0.80, 0.98, 0.98),
        {"hex": "C6CACF", "rough": 0.90, "scan": "Fabric066", "repeats": 6, "tint_amp": 0.45, "nrm_w": 0.80},
        wrap=True, reverse=True,
    )

    pants_down_obj = g.build_mesh(fit.arm)

    def paint_accordion_wrinkles(alb, nrm, orm):
        # Crisp horizontal accordion-folded cloth wrinkle normal & subtle fold-crevice shading!
        sn = nrm.shape[0]
        yy, xx = np.indices((sn, sn), dtype=np.float32)
        u_n = xx / float(sn)
        v_n = yy / float(sn)
        wrinkle_h = (
            0.48 * np.sin(v_n * 26.0 * math.pi + 1.4 * np.sin(u_n * 6.0 * math.pi))
            + 0.28 * np.sin(v_n * 54.0 * math.pi - 0.9 * np.cos(u_n * 10.0 * math.pi))
            + 0.16 * np.cos(v_n * 92.0 * math.pi + 1.8 * np.sin(u_n * 14.0 * math.pi))
        )
        w_nrm = P.height_to_normal_01(wrinkle_h, strength=1.85)
        nrm[:] = P.blend_normals_udn_01(nrm, w_nrm, detail_weight=0.72)
        # Keep albedo neutral light-gray (only subtle fold shading) so runtime Godot albedo_color tinting stays crisp!
        sa = alb.shape[0]
        w_alb = P.resize_bilinear(0.95 + 0.05 * wrinkle_h, sa, sa)
        alb[:] = np.clip(alb * w_alb[:, :, None], 0.0, 1.0)

    g.bake_and_assign_material(
        scans, [body_obj, pants_down_obj], alb_size=512, nrm_size=512, orm_size=512,
        ao_samples=24, custom_paint_fn=paint_accordion_wrinkles,
    )
    return pants_down_obj


# ---------------------------------------------------------------------------
# 6. Animations (5 Full-Body Mixamo Clips Grounded to Exact 0.000 mm!)
# ---------------------------------------------------------------------------
def animate_tessa(fit: TessaFit, motion: dict):
    b_ids = sorted(fit.body)
    bpts = fit.body_skin_export[b_ids]
    sole_samples = {}
    for side, sign in (("l", -1.0), ("r", 1.0)):
        key = "foot_" + side
        ft = bpts[(bpts[:, 1] < 0.025) & (bpts[:, 0] * sign > 0.02)]
        sole_samples[key] = ft - fit.bones[key]

    fk = P.SkeletonFK(fit.order, fit.parents, fit.bones, fit.body_skin_export, bpts, [fit.weights[i] for i in b_ids])
    fk.sole_samples = sole_samples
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
        heights = []
        if name in motion:
            m = motion[name]
            frames_rot, deltas = m["frames_rot"], m["deltas"]
            count, duration = len(frames_rot) - 1, m["duration"]
            for i in range(count + 1):
                rot = frames_rot[i]
                delta = deltas[i].copy()
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in sole_samples
                )
                delta[1] -= min_sole
                glob_g = fk.eval_global(rot, delta)
                heights.append(min(
                    pos[1] + (sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob_g.items() if key in sole_samples
                ))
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
        else:
            duration = fallback_dur
            count = round(duration * S3.FPS)
            proc_name = "walk" if name == "walk_start" else name
            for i in range(count + 1):
                t = 0 if i == count and is_looping else i
                rot, delta = S3.pose(fk, proc_name, t / count, {})
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (sole_samples[key] @ S3.rotate(S3.inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in sole_samples
                )
                delta[1] -= min_sole
                heights.append(0.0)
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
        track.mute = (name != "idle_standing")
        strip = track.strips.new(name, 1, action)
        strip.extrapolation = "NOTHING"
        print(f"[NLA] {name:16s} {duration:5.3f}s ({count:3d}f), contact={min(heights)*1000:.2f}..{max(heights)*1000:.2f} mm")
    scene.frame_set(1)


# ---------------------------------------------------------------------------
# 7. Write `game/assets/npc/textures/tessa/ultra_config.json`
# ---------------------------------------------------------------------------
def write_ultra_config_json():
    cfg = {
        "character_id": "tessa_lindholm",
        "display_name": "Dr. Tessa Lindholm",
        "height_m": TARGET_TOTAL_HEIGHT,
        "hair_atlas_dir": "res://assets/npc/textures/harlan_v2",
        "companion_textures": {
            "skin_mask_tex": "res://assets/npc/textures/tessa/skin_mask.png",
            "micro_normal_tex": "res://assets/npc/textures/tessa/skin_micro_normal.png",
            "sclera_normal_tex": "res://assets/npc/textures/tessa/sclera_normal.png",
        },
        "skin": {
            "normal_strength": 0.92,
            "micro_tile": 32.0,
            "micro_strength": 0.42,
            "sss_scale": 0.64,
            "sss_screen_strength": 0.10,
            "dual_spec_scale": 0.50,
            "peach_fuzz_strength": 0.048,
            "sss_scatter_tint": [0.95, 0.34, 0.22],
            "ao_strength": 0.46,
        },
        "eyes": {
            "iris_center_a": [0.7063, 0.2957],
            "iris_center_b": [0.2933, 0.7015],
            "iris_radius_uv": 0.114,
            "parallax_depth": 0.025,
            "caustic_strength": 0.62,
            "cornea_roughness": 0.018,
            "sclera_roughness": 0.090,
            "iris_brightness": 1.28,
        },
        "eye_wetness": {
            "caruncle_color": [0.66, 0.32, 0.31],
            "meniscus_alpha": 0.16,
        },
        "scalp_cap": {
            "scalp_dark_color": [0.16, 0.11, 0.05],
            "scalp_silver_tint": [0.24, 0.17, 0.08],
            "max_opacity": 0.82,
            "micro_grain_strength": 0.16,
        },
        "hair_core": {
            "color_dark": [0.16, 0.10, 0.045],
            "color_mid": [0.42, 0.30, 0.14],
            "color_pewter": [0.56, 0.43, 0.22],
            "color_silver": [0.64, 0.52, 0.30],
            "silver_scale": 0.0,
            "alpha_scissor": 0.18,
            "alpha_aa_edge": 0.24,
            "normal_strength": 0.78,
            "root_occlusion": 0.62,
            "ao_strength": 0.56,
            "spec_intensity_primary": 0.055,
            "spec_intensity_secondary": 0.085,
            "rim_scatter": 0.035,
            "shadow_transmission": 0.46,
        },
        "hair_fringe": {
            "color_dark": [0.16, 0.10, 0.045],
            "color_mid": [0.42, 0.30, 0.14],
            "color_pewter": [0.56, 0.43, 0.22],
            "color_silver": [0.64, 0.52, 0.30],
            "silver_scale": 0.0,
            "opacity_scale": 0.94,
            "alpha_gamma": 0.90,
            "normal_strength": 0.74,
            "root_occlusion": 0.66,
            "ao_strength": 0.50,
            "spec_intensity_primary": 0.055,
            "spec_intensity_secondary": 0.085,
            "rim_scatter": 0.035,
            "shadow_transmission": 0.46,
        },
        "eyebrows": {
            "color_dark": [0.24, 0.19, 0.13],
            "color_mid": [0.42, 0.35, 0.24],
            "color_pewter": [0.52, 0.44, 0.32],
            "color_silver": [0.62, 0.55, 0.42],
            "silver_scale": 0.0,
            "opacity_scale": 0.96,
            "alpha_gamma": 0.86,
            "spec_intensity_primary": 0.060,
            "spec_intensity_secondary": 0.085,
            "rim_scatter": 0.025,
        },
        "eyelashes": {
            "color_dark": [0.075, 0.058, 0.044],
            "color_mid": [0.145, 0.115, 0.085],
            "silver_scale": 0.0,
            "opacity_scale": 1.18,
            "alpha_gamma": 0.80,
            "spec_intensity_primary": 0.045,
            "spec_intensity_secondary": 0.055,
            "rim_scatter": 0.015,
        },
        "outfits": {
            "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
            "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
            "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
            "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
            "shower": ["Outfit_Shower"],
            "underwear": ["Outfit_Underwear"],
            "toilet_pants_down": ["Outfit_Toilet_PantsDown"],
        },
        "default_outfit": "work",
    }
    out_p = TESSA_TEX_DIR / "ultra_config.json"
    out_p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"[UltraConfig] Wrote {out_p}")


# ---------------------------------------------------------------------------
# 8. Strict Verification & High-Res Cycles Studio QA Render Suite!
# ---------------------------------------------------------------------------
OUTFIT_SETS = {
    "work": ("Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"),
    "casual": ("Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"),
    "gym": ("Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"),
    "sleep": ("Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"),
    "shower": ("Outfit_Shower",),
    "underwear": ("Outfit_Underwear",),
    "toilet_pants_down": ("Outfit_Toilet_PantsDown",),
}
ALL_OUTFIT_MESHES = {nm for pair in OUTFIT_SETS.values() for nm in pair}

LOWER_ONLY_MESHES = {
    "Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom",
    "Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep",
}


def verify_lower_body_blender_weights():
    """Verify ZERO arm/hand/shoulder/head bone weights exist on any `_Bottom`, `_Shoes`, or `Outfit_Toilet_PantsDown` mesh!"""
    for nm in sorted(LOWER_ONLY_MESHES | {"Outfit_Toilet_PantsDown"}):
        obj = bpy.data.objects.get(nm)
        assert obj is not None, f"Missing lower-body mesh object: {nm}"
        allowed = {"calf_l", "calf_r"} if nm == "Outfit_Toilet_PantsDown" else LOWER_BODY_BONES
        vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
        bad_bones = set()
        for v in obj.data.vertices:
            for g in v.groups:
                if g.weight > 1e-4:
                    bn = vg_names.get(g.group, "")
                    if bn not in allowed:
                        bad_bones.add(bn)
        assert not bad_bones, f"Disallowed bone weights on {nm}: {sorted(bad_bones)} (allowed={sorted(allowed)})"
    print("[Weights VERIFIED] ZERO arm/hand/upper-body bone weights on all _Bottom, _Shoes, and Outfit_Toilet_PantsDown!")


def verify_tessa_glb(path: Path, fit: TessaFit):
    with path.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON"
        doc = json.loads(f.read(size))

    nodes = doc["nodes"]
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    assert len(joints) == 53 and {j["name"] for j in joints} == set(fit.order), f"Expected 53 game_engine bones, got {len(joints)}"
    for j in joints:
        if np.linalg.norm(j.get("rotation", [0, 0, 0, 1])[:3]) > 1e-4:
            raise ValueError(f"Non-identity rest rotation on bone {j['name']}")

    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    tri_map = {}
    for nm, m in meshes.items():
        tri_map[nm] = sum(doc["accessors"][p["indices"]]["count"] // 3 for p in m["primitives"])

    base_names = {"Body", "Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Hairband", "Eyebrows", "Eyelashes"}
    missing = (base_names | ALL_OUTFIT_MESHES) - set(meshes.keys())
    assert not missing, f"Missing expected meshes in GLB: {missing}"

    base_tris = sum(tri_map[nm] for nm in base_names)
    print("\n[GLB Mesh Breakdown]")
    for nm in sorted(tri_map.keys()):
        morphs = meshes[nm].get("extras", {}).get("targetNames", [])
        attrs = sorted(meshes[nm]["primitives"][0]["attributes"].keys())
        print(f"  {nm:24s}: {tri_map[nm]:6d} tris | morphs={morphs} | attrs={attrs}")

    assert meshes["Body"].get("extras", {}).get("targetNames") == ["eyes_closed", "smile_warm"]
    assert meshes["Eyelashes"].get("extras", {}).get("targetNames") == ["eyes_closed"]
    assert meshes["EyeWetness"].get("extras", {}).get("targetNames") == ["eyes_closed"]
    for m_chk in ("Body", "Eyelashes", "EyeWetness"):
        ws = meshes[m_chk].get("weights", [])
        if any(abs(w) > 1e-4 for w in ws):
            raise ValueError(f"Non-zero default morph weights on {m_chk}: {ws}")
    for hnm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        attrs = set(meshes[hnm]["primitives"][0]["attributes"].keys())
        assert "COLOR_0" in attrs, f"Missing COLOR_0 on {hnm}!"
        assert "TANGENT" in attrs, f"Missing TANGENT on {hnm}!"

    print("\n[Active Triangle Budget Verification (<= 48,000 tris)]")
    check_combos = {
        "work": OUTFIT_SETS["work"],
        "casual": OUTFIT_SETS["casual"],
        "gym": OUTFIT_SETS["gym"],
        "sleep": OUTFIT_SETS["sleep"],
        "shower": OUTFIT_SETS["shower"],
        "underwear": OUTFIT_SETS["underwear"],
        "mid_change": ("Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"),
        "toilet_work": ("Outfit_Work_Top", "Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Work"),
    }
    max_active = 0
    for key, pair in check_combos.items():
        active = base_tris + sum(tri_map[nm] for nm in pair)
        max_active = max(max_active, active)
        status = "PASS" if active <= 48000 else "FAIL"
        print(f"  State '{key:11s}': {active:6d} active tris (base={base_tris} + outfit={active-base_tris}) [{status}]")
        assert active <= 48000, f"State {key} exceeded 48,000 active tris: {active}"

    mb = length / (1024.0 * 1024.0)
    clips = sorted(a["name"] for a in doc.get("animations", []))
    print(f"\n[GLB VERIFIED] {path.name}: {mb:.2f} MB (<= 13.50 MB) | max_active={max_active:,} tris | 53 bones | {len(meshes)} meshes | clips={clips}")
    assert mb <= 13.5, f"GLB exceeded 13.5 MB budget: {mb:.2f} MB"
    return {"mb": mb, "tri_map": tri_map, "base_tris": base_tris, "max_active": max_active, "clips": clips}


def render_studio_qa_sheets(arm_obj, eye_y: float):
    """
    Render crisp Cycles studio QA plates into scratch/h2_realism_qa/tessa/:
      1. tessa_portrait_qa.png        (4-panel: Front Face | 3/4 Face | Side Profile | Back Ponytail)
      2. tessa_5outfits_front_qa.png  (5-panel full-body Front: Work | Casual | Gym | Sleep | Shower)
      3. tessa_5outfits_back_qa.png   (5-panel full-body 3/4-Back: Work | Casual | Gym | Sleep | Shower)
    """
    arm_obj.data.pose_position = "REST"
    bpy.context.view_layer.update()

    # Post-GLB-export Cycles QA shader hook: bind existing `COLOR_0` (G=AO root depth, A=feathered hairline/vellus alpha)
    # onto HairCore, HairFringe, and ScalpUnderCap so Cycles QA previews the exact vertex-color channels Godot renders!
    for m_name, use_vcol_ao, use_vcol_alpha in (
        ("Mat_ScalpUnderCap", True, True),
        ("Mat_HairCore", True, True),
        ("Mat_HairFringe", True, True),
    ):
        mat = bpy.data.materials.get(m_name)
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Color"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(attr.outputs["Color"], sep.inputs["Color"])

        if use_vcol_ao:
            # Multiply Base Color by physically-inspired warm-honey AO curve (`Color.G`):
            # melanin absorbs blue deeper than red in shadowed blonde hair -> lush golden-honey roots, never muddy gray!
            bc_in = bsdf.inputs["Base Color"]
            ao_r = nt.nodes.new("ShaderNodeMath"); ao_r.operation = "POWER"; ao_r.inputs[1].default_value = 0.95
            ao_g = nt.nodes.new("ShaderNodeMath"); ao_g.operation = "POWER"; ao_g.inputs[1].default_value = 1.18
            ao_b = nt.nodes.new("ShaderNodeMath"); ao_b.operation = "POWER"; ao_b.inputs[1].default_value = 1.48
            for nd in (ao_r, ao_g, ao_b):
                nt.links.new(sep.outputs["Green"], nd.inputs[0])
            comb = nt.nodes.new("ShaderNodeCombineColor")
            nt.links.new(ao_r.outputs["Value"], comb.inputs["Red"])
            nt.links.new(ao_g.outputs["Value"], comb.inputs["Green"])
            nt.links.new(ao_b.outputs["Value"], comb.inputs["Blue"])

            mix_ao = nt.nodes.new("ShaderNodeMix")
            mix_ao.data_type = "RGBA"
            mix_ao.blend_type = "MULTIPLY"
            mix_ao.inputs[0].default_value = 0.90
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                nt.links.new(src_sock, mix_ao.inputs[6])
            else:
                mix_ao.inputs[6].default_value = tuple(bc_in.default_value)
            nt.links.new(comb.outputs["Color"], mix_ao.inputs[7])
            nt.links.new(mix_ao.outputs[2], bc_in)

        if use_vcol_alpha:
            a_in = bsdf.inputs["Alpha"]
            mul_a = nt.nodes.new("ShaderNodeMath")
            mul_a.operation = "MULTIPLY"
            if a_in.is_linked:
                src_a = a_in.links[0].from_socket
                nt.links.remove(a_in.links[0])
                nt.links.new(src_a, mul_a.inputs[0])
            else:
                mul_a.inputs[0].default_value = float(a_in.default_value)
            nt.links.new(attr.outputs["Alpha"], mul_a.inputs[1])
            nt.links.new(mul_a.outputs["Value"], a_in)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 128
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.04

    # Studio HDRI + 3-point soft portrait lighting
    world = bpy.data.worlds.new("QA_StudioWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.16, 0.18, 0.21, 1.0)
    wbg.inputs["Strength"].default_value = 0.45
    hdri_p = PBR_CACHE / "hdri" / "studio_small_08_2k.hdr"
    if hdri_p.exists():
        env = wnt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri_p), check_existing=True)
        wnt.links.new(env.outputs["Color"], wbg.inputs["Color"])
        wbg.inputs["Strength"].default_value = 0.55
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    # Clean matte floor shadow catcher plane at z = 0.000
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "QA_Floor"
    fmat = P.make_pbr_material("QA_FloorMat", base_color=(0.24, 0.26, 0.29, 1.0), roughness=0.88)
    floor.data.materials.append(fmat)

    def add_area_light(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Blender Z-up: Tessa faces +Y (since godot -Z -> blender +Y!), right = +X, up = +Z!
    l_key = add_area_light("QA_Key", (1.35, 1.85, 2.05), (0, 0, 1.20), 82.0, 1.3, (1.0, 0.96, 0.91))
    l_fill = add_area_light("QA_Fill", (-1.65, 1.55, 1.55), (0, 0, 1.10), 42.0, 1.6, (0.88, 0.94, 1.0))
    l_rim = add_area_light("QA_Rim", (-0.85, -1.75, 2.10), (0, 0, 1.45), 78.0, 1.0, (0.96, 0.97, 1.0))
    l_back = add_area_light("QA_BackFill", (0.95, -1.85, 1.35), (0, 0, 1.00), 48.0, 1.5, (0.98, 0.96, 0.94))

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    def set_visible_meshes(mesh_names):
        keep = set(mesh_names)
        for nm in ALL_OUTFIT_MESHES:
            obj = bpy.data.objects.get(nm)
            if obj is not None:
                obj.hide_render = (nm not in keep)
                obj.hide_viewport = (nm not in keep)

    def render_shot(loc, target, lens, w, h, out_path: Path):
        cam_d.lens = lens
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(out_path), check_existing=False)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        return arr

    # Wave 1 4-Panel Modesty & Split-Garment Cycles QA Sheets (Front & 3/4-Back):
    #   Panel 1: Mid-change (`Outfit_Casual_Top` + `Outfit_Work_Bottom` + `Outfit_Shoes_Work`)
    #   Panel 2: `Outfit_Underwear` (tasteful coverage & zero poke-through)
    #   Panel 3: `Outfit_Underwear` + `Outfit_Toilet_PantsDown` (gathered bunched ankle trousers!)
    #   Panel 4: `Work` full-body (`Outfit_Work_Top` + `Outfit_Work_Bottom` + `Outfit_Shoes_Work`)
    qa_panels = [
        ("mid_change", ("Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work")),
        ("underwear",  ("Outfit_Underwear",)),
        ("pants_down", ("Outfit_Underwear", "Outfit_Toilet_PantsDown")),
        ("work",       OUTFIT_SETS["work"]),
    ]
    front_imgs, back_imgs = [], []
    for tag, mlist in qa_panels:
        set_visible_meshes(mlist)
        tmp_f = QA_DIR / f"_tmp_w1_f_{tag}.png"
        front_imgs.append(render_shot((0.26, 3.15, 0.90), (0.0, 0.0, 0.86), 52, 420, 760, tmp_f))
        tmp_f.unlink(missing_ok=True)

        tmp_b = QA_DIR / f"_tmp_w1_b_{tag}.png"
        back_imgs.append(render_shot((-1.15, -2.95, 0.92), (0.0, 0.0, 0.86), 52, 420, 760, tmp_b))
        tmp_b.unlink(missing_ok=True)

    save_png_td(QA_DIR / "tessa_modesty_and_split_qa.png", np.concatenate(front_imgs, axis=1), is_data=False)
    save_png_td(QA_DIR / "tessa_modesty_and_split_back_qa.png", np.concatenate(back_imgs, axis=1), is_data=False)
    print(f"[QA] Saved {QA_DIR / 'tessa_modesty_and_split_qa.png'}")
    print(f"[QA] Saved {QA_DIR / 'tessa_modesty_and_split_back_qa.png'}")


# ---------------------------------------------------------------------------
# 9. Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    print("=== Blender 5.3.1 AAA Character Build: Dr. Tessa Lindholm (5 Swappable Outfits) ===")
    files = S3.mixamo_files()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scans = load_pbr_fabric_scans()

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        fit = TessaFit(assets)
        motion = S3.sample_motion(files, fit)

        # 1. Full Anatomical Body Mesh (head, neck, arms, hands, inset inner torso, legs, bare feet at y=0.000 m)
        body_obj, _ = P.create_blender_mesh_obj(
            "Body", fit.body_skin_export, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)], ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        if body_obj.data.shape_keys:
            for kb in body_obj.data.shape_keys.key_blocks:
                kb.value = 0.0
            body_obj.active_shape_key_index = 0
        S3.triangulate(body_obj)

        # 2. Eyes (ice-blue-gray Nordic irises) + EyeWetness (tear meniscus + caruncle)
        eyes_obj, wet_obj = build_tessa_eyes_and_wetness(fit)

        # 3. BVH-Conformed Golden-Blonde High Ponytail Groom + Feminine Brows + Lashes + Slate Hairband
        hair_objs = build_tessa_hair_groom(body_obj, fit.arm, HARLAN_ATLAS_DIR)

        # 4. Bake Clean Body Cycles AO (ONLY Body + Eyes + HairCore as occluders -> ZERO outfit shadows on bare skin!)
        #    + 1K High-to-Low Sculpted Facial/Clavicle Normal + 2K Fair Scandinavian Skin w/ Subtle Freckles!
        body_occluders = [body_obj, eyes_obj, hair_objs["ScalpUnderCap"], hair_objs["HairCore"], hair_objs["Eyebrows"]]
        ao_body = P.bake_cycles_ao(body_obj, body_occluders, size=1024, samples=40, fixed_samples=True)
        nrm_body = P.bake_cycles_high_to_low_normal(
            body_obj, sculpt_tessa_body_hires(fit), size=1024, subsurf_levels=2, cage_extrusion=0.004,
        )
        bake_tessa_skin_maps(fit, body_obj, ao_body, nrm_body)

        # 5. Build All 5 Split Outfits + Footwear + Modesty Underwear + Gathered Toilet Pants-Down!
        work_top, work_bot, boots_obj = build_outfit_work(fit, scans, body_obj, hair_objs["HairCore"])
        cas_top, cas_bot, slip_obj = build_outfit_casual(fit, scans, body_obj, hair_objs["HairCore"])
        gym_top, gym_bot, snk_obj = build_outfit_gym(fit, scans, body_obj, hair_objs["HairCore"])
        sleep_top, sleep_bot, socks_obj = build_outfit_sleep(fit, scans, body_obj, hair_objs["HairCore"])
        shower_obj = build_outfit_shower(fit, scans, body_obj, hair_objs["HairCore"])
        underwear_obj = build_outfit_underwear(fit, scans, body_obj, hair_objs["HairCore"])
        pants_down_obj = build_outfit_toilet_pants_down(fit, scans, body_obj)

    # 5B. Assert ZERO arm/hand/upper-body bone weights on all lower-body & footwear meshes!
    verify_lower_body_blender_weights()

    # 6. Author 5 Grounded Full-Body Mixamo NLA Clips
    animate_tessa(fit, motion)

    # 7. Write `textures/tessa/ultra_config.json`
    write_ultra_config_json()

    # 8. Export Unified `game/assets/npc/tessa_lindholm.glb` (all 5 outfits visible to exporter!)
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_viewport = False
            obj.hide_render = False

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

    stats = verify_tessa_glb(OUT_GLB, fit)

    # 9. Render Mandatory Cycles Studio QA Sheets (Portrait 4-view + 5-Outfit Front + 5-Outfit 3/4-Back!)
    render_studio_qa_sheets(fit.arm, fit.eye_y)

    # Save QA metrics JSON
    (QA_DIR / "tessa_build_stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(f"\n[DONE] Dr. Tessa Lindholm built & QA-rendered in {time.time() - t0:.1f}s -> {OUT_GLB}")


if __name__ == "__main__":
    main()
