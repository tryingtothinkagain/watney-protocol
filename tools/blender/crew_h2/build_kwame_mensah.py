#!/usr/bin/env python3
"""
Watney Protocol — Dr. Kwame Mensah AAA Character & 5-Outfit Pipeline (Blender 5.3.1, 100% CC0)

Builds:
  - game/assets/npc/kwame_mensah.glb
      * 1.880 m tall athletic Ghanaian-British planetary field geologist (age 34)
      * 53-bone rig.game_engine (identity rest, Godot +X right / +Y up / -Z fwd, feet y=0.000 m)
      * Full anatomical Body (eyes_closed + smile_warm), Eyes, EyeWetness (eyes_closed)
      * BVH-conformed 5-layer sharp tapered fade & tightly coiled crown groom:
          ScalpUnderCap, HairCore, HairFringe, Eyebrows, Eyelashes (eyes_closed)
      * 5 complete swappable rigged outfits (O(1) visibility switch at runtime):
          1. Outfit_Work + Outfit_Shoes_Work     (ochre field overshirt w/ rolled sleeves, pockets,
                                                  Tharsis patch, iron-oxide dust + cargo pants + boots)
          2. Outfit_Casual + Outfit_Shoes_Casual (burgundy-terracotta waffle henley + olive-charcoal
                                                  hab trousers + brown suede moccasin slippers)
          3. Outfit_Gym + Outfit_Shoes_Gym       (slate-charcoal moisture-wicking tee + black athletic
                                                  shorts + charcoal/amber cross-training sneakers)
          4. Outfit_Sleep + Outfit_Shoes_Sleep   (navy-heather sleep tee + charcoal-navy-ochre plaid
                                                  pajama pants + dark knit sleep socks)
          5. Outfit_Shower                       (modesty-respectful wrapped charcoal-slate waffle
                                                  cotton waist-to-knee bath towel, bare athletic torso & feet)
      * 5 full-body Mixamo NLA clips (idle_standing, explain_gesture, nod_approve, walk, walk_start)
  - game/assets/npc/textures/kwame/
      * ultra_config.json (calibrated melanin-rich SSS skin & jet-black Marschner hair params)
      * skin_mask.png, skin_micro_normal.png, sclera_normal.png
      * hair_atlas_{alpha,id,root_tip,normal,flow,ao}.png (Cycles 2048x1024 tight-coiled 3D atlas)
  - QA studio renders into scratch/h2_realism_qa/kwame/

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/crew_h2/build_kwame_mensah.py
"""

import argparse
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
REPO_ROOT = SCRIPT_PATH.parents[3]
BLENDER_TOOLS_DIR = REPO_ROOT / "tools" / "blender"
HARLAN_V2_DIR = BLENDER_TOOLS_DIR / "harlan_v2"

for _p in (str(BLENDER_TOOLS_DIR), str(HARLAN_V2_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_human_blender as P
import build_harlan_stage3 as S3
import harlan_projection_v2 as P2
import bake_hair_atlas_cycles as HA

OUT_GLB = REPO_ROOT / "game" / "assets" / "npc" / "kwame_mensah.glb"
TEX_DIR = REPO_ROOT / "game" / "assets" / "npc" / "textures" / "kwame"
DEFAULT_QA_DIR = Path(
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\action_choreography_qa\kwame_garments"
)
PBR_DIR = Path(P.TMP_CACHE).parent / "wp_pbr_cache"
DATA_DIR = Path(P.MPFB_DATA)

TARGET_TOTAL_HEIGHT = 1.880
TARGET_SKULL_TOP = 1.863  # +17 mm coiled crown loft -> exact 1.880 m total height!
X, Y, Z = np.eye(3)
TAU = math.tau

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

KWAME_MACRO = {
    "gender": 1.0,
    "age": 0.36,
    "muscle": 0.72,
    "weight": 0.56,
    "proportions": 0.55,
    "height": 0.86,
    "cupsize": 0.5,
    "firmness": 0.5,
    "race": {"african": 0.95, "caucasian": 0.05, "asian": 0.0},
}

KWAME_TARGETS = {
    "head/head-square": 0.14,
    "head/head-rectangular": 0.12,
    "chin/chin-width-incr": 0.24,
    "chin/chin-prominent-incr": 0.14,
    "chin/chin-height-incr": 0.06,
    "nose/nose-width1-incr": 0.24,
    "nose/nose-width2-incr": 0.22,
    "nose/nose-width3-incr": 0.18,
    "nose/nose-point-width-incr": 0.26,
    "nose/nose-nostrils-width-incr": 0.24,
    "nose/nose-flaring-incr": 0.10,
    "mouth/mouth-scale-horiz-incr": 0.18,
    "mouth/mouth-upperlip-volume-incr": 0.22,
    "mouth/mouth-lowerlip-volume-incr": 0.26,
    "mouth/mouth-angles-up": 0.14,
    "mouth/mouth-laugh-lines-in": 0.08,
    "eyebrows/eyebrows-trans-down": 0.05,
    "torso/measure-shoulder-dist-incr": 0.20,
    "torso/torso-muscle-pectoral-incr": 0.22,
    "torso/torso-muscle-dorsi-incr": 0.18,
}
for _s in "lr":
    KWAME_TARGETS.update({
        f"cheek/{_s}-cheek-bones-incr": 0.24,
        f"eyes/{_s}-eye-height1-decr": 0.06,
    })


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def rgb(hex_code: str) -> np.ndarray:
    return np.array(list(bytes.fromhex(hex_code)), dtype=np.float32) / 255.0


# ---------------------------------------------------------------------------
# 1. Cycles 2048x1024 Tight-Coiled 3D Hair & Brow/Lash Atlas Baker
# ---------------------------------------------------------------------------
def ensure_kwame_coiled_hair_atlas(tex_dir: Path, force_rebake: bool = False):
    """
    Bake a dedicated 2048x1024 Cycles real-3D tightly-coiled Black/African hair + masculine
    eyebrow/eyelash multi-channel atlas (6 channels matching hair_marschner_core/fringe.gdshader):
      - Col 0 [0.00..0.22]: Dense tightly coiled crown curl clusters
      - Col 1 [0.22..0.44]: Textured short sponge-coil / micro-twist crown locks
      - Col 2 [0.44..0.64]: Short barber-clipper taper fade coils
      - Col 3 [0.64..0.78]: Airy coiled silhouette breakup tufts
      - Col 4 [0.78..0.90]: Soft fade-edge micro-coils & crisp hairline breakup
      - Col 5 [0.90..1.00]: Sculpted masculine eyebrows (upper) & curved eyelashes (lower)
    """
    required = [
        "hair_atlas_alpha.png",
        "hair_atlas_id.png",
        "hair_atlas_root_tip.png",
        "hair_atlas_normal.png",
        "hair_atlas_flow.png",
        "hair_atlas_ao.png",
    ]
    tex_dir.mkdir(parents=True, exist_ok=True)
    if (not force_rebake) and all((tex_dir / fn).exists() for fn in required):
        print(f"[KwameAtlas] Reusing cached Cycles tight-coiled hair atlas in {tex_dir}")
        return

    print("[KwameAtlas] Baking 2048x1024 Cycles 3D Tight-Coiled Hair + Brow/Lash Atlas...")
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Override HA module resolution cleanly to 2048x1024 (fast ~15s bake, crisp on short fade!)
    old_w, old_h, old_px = HA.ATLAS_W, HA.ATLAS_H, HA.PX
    HA.ATLAS_W, HA.ATLAS_H = 2048, 1024
    HA.PX = HA.WORLD_W / float(HA.ATLAS_W)

    try:
        rng = np.random.default_rng(20261221)
        col = HA.StrandCollector(n_seg=22, n_rad=5)
        t = np.linspace(0.0, 1.0, col.n_seg + 1, dtype=np.float32)

        def add_coiled_column(u0, u1, n_strands, coil_turns_min, coil_turns_max,
                              coil_r_frac_min, coil_r_frac_max, r_px_min, r_px_max,
                              y_min_lo, y_max_hi, soft_fade=False, dense_pack=True):
            x0 = u0 * HA.WORLD_W
            x1 = u1 * HA.WORLD_W
            w = x1 - x0
            bx0 = x0 + 0.055 * w
            bx1 = x1 - 0.055 * w
            bw = bx1 - bx0

            # Organize into tight coiled curl clusters so strands interlock authentically!
            n_clumps = max(6, int(n_strands // 28))
            clump_x = np.linspace(0.10, 0.90, n_clumps) + rng.uniform(-0.04, 0.04, n_clumps)
            clump_id = rng.random(n_clumps)

            for i in range(n_strands):
                ci = i % n_clumps
                if dense_pack:
                    cx = bx0 + np.clip(clump_x[ci] + rng.normal(0.0, 0.085), 0.04, 0.96) * bw
                else:
                    cx = bx0 + rng.uniform(0.06, 0.94) * bw

                if soft_fade:
                    y_top = float(rng.uniform(0.42, 0.96))
                    span = float(rng.uniform(0.18, 0.48))
                    y_bot = max(0.04, y_top - span)
                else:
                    y_top = float(rng.uniform(y_max_hi - 0.14, y_max_hi))
                    y_bot = float(rng.uniform(y_min_lo, y_min_lo + 0.24))
                    if y_top - y_bot < 0.20:
                        y_bot = max(0.03, y_top - 0.28)

                turns = float(rng.uniform(coil_turns_min, coil_turns_max))
                phase = float(rng.uniform(0.0, TAU))
                cr_x = bw * float(rng.uniform(coil_r_frac_min, coil_r_frac_max))
                cr_y = (y_top - y_bot) * float(rng.uniform(0.025, 0.065))
                cr_z = float(rng.uniform(0.0022, 0.0052))

                env = np.maximum(0.0, np.sin(math.pi * t)) ** 0.55
                # True 3D helical spring coil path with organic curl wobble!
                ang = t * turns * TAU + phase
                drift_x = float(rng.normal(0.0, 0.04 * bw)) * t
                px = cx + drift_x + cr_x * np.cos(ang) * (0.45 + 0.55 * env)
                py = y_top - (y_top - y_bot) * t + cr_y * np.sin(ang) * env
                pz = float(rng.uniform(-0.0045, 0.0045)) + cr_z * np.sin(ang + 0.7) * env

                pts = np.stack([
                    HA.soft_contain_x(px, bx0, bx1),
                    np.clip(py, 0.020, 0.985),
                    pz,
                ], axis=1).astype(np.float32)

                r_base = 0.5 * HA.PX * float(rng.uniform(r_px_min, r_px_max))
                r_grow = np.clip(t / 0.12, 0.0, 1.0)
                t_fade = np.clip((1.0 - t) / 0.26, 0.0, 1.0) ** 1.15
                radii = (r_base * (0.28 + 0.72 * r_grow) * (0.08 + 0.92 * t_fade)).astype(np.float32)
                sid = float(np.clip(0.80 * rng.random() + 0.20 * clump_id[ci], 0.02, 0.98))
                rt_vals = np.clip((1.0 - pts[:, 1]) * 0.55 + t * 0.45, 0.0, 1.0)
                col.add_strand(pts, radii, sid, rt_vals=rt_vals)

        # Col 0: Dense tightly coiled crown core mass
        add_coiled_column(0.00, 0.22, n_strands=960, coil_turns_min=5.5, coil_turns_max=9.5,
                          coil_r_frac_min=0.055, coil_r_frac_max=0.115, r_px_min=1.6, r_px_max=2.9,
                          y_min_lo=0.03, y_max_hi=0.98, soft_fade=False, dense_pack=True)
        # Col 1: Sponge-coil / textured crown volume coils
        add_coiled_column(0.22, 0.44, n_strands=820, coil_turns_min=4.5, coil_turns_max=8.5,
                          coil_r_frac_min=0.060, coil_r_frac_max=0.130, r_px_min=1.5, r_px_max=2.7,
                          y_min_lo=0.04, y_max_hi=0.98, soft_fade=False, dense_pack=True)
        # Col 2: Tight barber-clipper upper fade micro-coils
        add_coiled_column(0.44, 0.64, n_strands=680, coil_turns_min=6.5, coil_turns_max=11.0,
                          coil_r_frac_min=0.040, coil_r_frac_max=0.085, r_px_min=1.3, r_px_max=2.3,
                          y_min_lo=0.06, y_max_hi=0.97, soft_fade=False, dense_pack=True)
        # Col 3: Coiled crown silhouette breakup tufts (airy edges!)
        add_coiled_column(0.64, 0.78, n_strands=340, coil_turns_min=4.0, coil_turns_max=7.5,
                          coil_r_frac_min=0.075, coil_r_frac_max=0.155, r_px_min=1.1, r_px_max=2.0,
                          y_min_lo=0.06, y_max_hi=0.96, soft_fade=False, dense_pack=False)
        # Col 4: Soft hairline & taper-fade transition micro-coils
        add_coiled_column(0.78, 0.90, n_strands=300, coil_turns_min=3.5, coil_turns_max=6.5,
                          coil_r_frac_min=0.045, coil_r_frac_max=0.105, r_px_min=0.95, r_px_max=1.7,
                          y_min_lo=0.05, y_max_hi=0.96, soft_fade=True, dense_pack=False)
        # Col 5: Sculpted masculine eyebrows & curved eyelashes (exact proven layout!)
        HA.add_eyebrow_and_eyelash_column(col, rng, u0=0.90, u1=1.00)

        strand_obj = col.build_blender_mesh("KwameHairAtlasStrands")
        HA.build_ortho_camera()
        backdrop = HA.build_ao_backdrop()

        def bake_ch(mode, filename, samples, fw, bw=True, default_rgb=(0.5, 0.5, 0.5)):
            tmp_p = tex_dir / f"_tmp_{mode}.png"
            HA.render_pass(strand_obj, mode, tmp_p, samples=samples, filter_width=fw,
                           raw_mode=True, backdrop=backdrop, lights=None)
            rgba = HA.load_png_rgba(tmp_p)
            if mode == "alpha":
                arr = np.clip(rgba[:, :, 3], 0.0, 1.0)
                HA.save_png_array(tex_dir / filename, arr, mode="BW", is_data=True)
            else:
                dil = HA.dilate_fast(rgba, default_rgb, iterations=10, alpha_thresh=0.08)
                if mode == "normal":
                    nv = dil * 2.0 - 1.0
                    nv[:, :, 2] = np.maximum(nv[:, :, 2], 0.08)
                    nv = nv / np.maximum(np.linalg.norm(nv, axis=2, keepdims=True), 1e-6)
                    dil = np.clip(nv * 0.5 + 0.5, 0.0, 1.0)
                out_arr = dil[:, :, 0] if bw else dil
                HA.save_png_array(tex_dir / filename, out_arr, mode="BW" if bw else "RGB", is_data=True)
            if tmp_p.exists():
                tmp_p.unlink()

        bake_ch("alpha", "hair_atlas_alpha.png", samples=24, fw=1.35, bw=True)
        bake_ch("id", "hair_atlas_id.png", samples=4, fw=0.55, bw=True, default_rgb=(0.5, 0.5, 0.5))
        bake_ch("root_tip", "hair_atlas_root_tip.png", samples=12, fw=1.0, bw=True, default_rgb=(0.5, 0.5, 0.5))
        bake_ch("normal", "hair_atlas_normal.png", samples=16, fw=1.20, bw=False, default_rgb=(0.5, 0.5, 1.0))
        bake_ch("flow", "hair_atlas_flow.png", samples=8, fw=0.95, bw=False, default_rgb=(0.5, 0.0, 0.5))
        bake_ch("ao", "hair_atlas_ao.png", samples=20, fw=1.30, bw=True, default_rgb=(0.76, 0.76, 0.76))
        print(f"[KwameAtlas] Baked 6 Cycles 2048x1024 tight-coiled atlas maps in {time.time() - t0:.1f}s -> {tex_dir}")
    finally:
        HA.ATLAS_W, HA.ATLAS_H, HA.PX = old_w, old_h, old_px


# ---------------------------------------------------------------------------
# 2. Kwame Anatomy, Landmarks, 53-Bone Rig & Craniofacial Refinement
# ---------------------------------------------------------------------------
def extract_kwame_anatomy(base: np.ndarray) -> np.ndarray:
    """Create native MPFB2 human with Kwame's Ghanaian-British 34yo athletic profile."""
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
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"[Kwame MPFB] {name}: {exc}, cached fallback")
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="KwameMix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        print("[Kwame MPFB] Baked native African/athletic macro + 24 fine targets")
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
      - Bare feet strictly flush at y = 0.000 m
      - Bare skull crown at 1.863 m (+17 mm coiled fade -> exact 1.880 m)
      - 53-bone rig.game_engine (KwameMensahModel), identity rest orientation
      - African expression units (eyes_closed, smile_warm) with sealed lip seam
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

        self._refine_craniofacial()
        self._smooth_elbow_weights()

        # Re-ground bare feet strictly to y = 0.0000 m
        body_min_y = float(self.skin[body_ids, 1].min())
        if abs(body_min_y) > 1e-6:
            self.skin[:, 1] -= body_min_y
            self.eyes[:, 1] -= body_min_y
            self.eye_y -= body_min_y

        # Build BVH on complete anatomical Body (Godot space) for garment & clearance checks
        body_faces = [[vi for vi, _ in poly] for poly in self.faces if all(vi in self.body for vi, _ in poly)]
        self.body_tris_g = []
        for poly in body_faces:
            for k in range(1, len(poly) - 1):
                self.body_tris_g.append((poly[0], poly[k], poly[k + 1]))
        self.bvh_body_g = BVHTree.FromPolygons([tuple(v) for v in self.skin], self.body_tris_g)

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

    def _refine_craniofacial(self):
        """Subtle West African craniofacial polish: strong jaw, structured broad nose, warm sealed lips."""
        ids = np.array(sorted(self.body))
        p = self.skin[ids].copy()
        x, y, z = p.T
        ax = np.abs(x)
        h = y - self.eye_y
        front = np.clip((-z - (self.front - 0.055)) / 0.055, 0.0, 1.0)

        def g2(cx, cy, wx, wy):
            return np.exp(-((ax - cx) / wx) ** 2 - ((h - cy) / wy) ** 2)

        # Strong athletic mandibular angle & grounded masculine chin
        jaw = g2(0.052, -0.084, 0.022, 0.025) * np.clip((-z + 0.010) / 0.055, 0.0, 1.0)
        x += np.sign(x) * 0.0028 * jaw
        chin = g2(0.0, -0.104, 0.024, 0.015) * front
        z -= 0.0014 * chin

        # Structured broad masculine nasal bridge & crisp alar-facial groove
        ala_groove = g2(0.0215, -0.036, 0.0032, 0.0070) * front
        z += 0.0018 * ala_groove
        brow_ridge = g2(0.024, 0.015, 0.026, 0.0085) * front
        z -= 0.0016 * brow_ridge

        # Sculpted zygomatic cheekbones & crisp athletic sternocleidomastoids
        malar = g2(0.044, -0.022, 0.022, 0.016) * front
        z -= 0.0018 * malar
        neck_y = float(self.bones["neck_01"][1])
        neck = np.clip((-z - 0.014) / 0.04, 0.0, 1.0) * np.exp(-((y - (neck_y - 0.03)) / 0.052) ** 4)
        tendon = ax - 0.018 - 0.36 * (y - (neck_y - 0.09))
        z -= neck * (0.0026 * np.exp(-(tendon / 0.010) ** 2))

        self.skin[ids] = p
        S3.seal_lips(self)
        self.dm[ids] = self.skin[ids] / [-self.scale, self.scale, -self.scale] + [0.0, self.floor, 0.0]

    def _smooth_elbow_weights(self):
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.25) & (span > -0.14) & (span < 0.105)):
                t = float((span[i] + 0.14) / 0.245)
                self.weights[i] = [("upperarm_" + side, 1.0 - t), ("lowerarm_" + side, t)]


# ---------------------------------------------------------------------------
# 3. Rich Melanin-Rich Skin + Eyes + EyeWetness + Companion 2K Shader Maps
# ---------------------------------------------------------------------------
def build_kwame_eyes(fit: KwameFit):
    """Build high-poly Eyes (warm deep espresso-brown irises) + EyeWetness (synced eyes_closed)."""
    ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
    efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
    eyes_obj, _ = P.create_blender_mesh_obj(
        "Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), fit.arm
    )
    S3.triangulate(eyes_obj)

    sz = 1024
    rng = np.random.default_rng(3401)
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    centers = ((723.3, 302.8), (300.3, 718.3))
    iris_r = 129.0

    sclera_noise = P.smooth_noise_2d(rng, sz, 32) * 0.55 + P.smooth_noise_2d(rng, sz, 96) * 0.45
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    # Living warm ivory sclera (very slightly warmer tone natural to melanin-rich eyes)
    alb[:] = rgb("E4DDD2") * (0.97 + 0.04 * sclera_noise)[:, :, None]
    sclera_h = 0.25 * sclera_noise

    for idx_e, (cx, cy) in enumerate(centers):
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)

        outer_s = P2.smoothstep(iris_r * 1.08, iris_r * 2.25, r) * (1.0 - P2.smoothstep(iris_r * 2.5, iris_r * 3.4, r))
        v1 = np.abs(np.sin(13.0 * th + 2.2 * np.sin(0.025 * r + idx_e * 1.7) + 4.0 * sclera_noise))
        veins = (np.clip((0.08 - v1) / 0.08, 0.0, 1.0) ** 2) * outer_s * (0.60 + 0.40 * np.abs(np.cos(th)))
        pink = outer_s * (0.12 + 0.14 * np.abs(np.cos(th)))
        alb += pink[:, :, None] * (rgb("D29E92") - alb)
        alb += np.clip(veins * 0.36, 0.0, 0.48)[:, :, None] * (rgb("B04A44") - alb)
        sclera_h += veins * 0.22

        rn = r / iris_r
        ang_w = th + 0.05 * np.sin(7.0 * th + 0.025 * r) + 0.10 * sclera_noise
        fib_c = 0.5 + 0.5 * np.sin(54.0 * ang_w + 0.020 * r + idx_e)
        fib_m = 0.5 + 0.5 * np.cos(118.0 * ang_w - 0.032 * r + 0.7 * np.sin(19.0 * th))
        stroma = 0.55 * fib_c + 0.45 * fib_m

        col_r = 0.48 + 0.04 * np.sin(9.0 * th + idx_e)
        collarette = np.exp(-(((rn - col_r) / 0.15) ** 2))
        inner_warm = P2.smoothstep(0.68, 0.28, rn)

        # Rich deep warm espresso-mahogany irises (luminous under caustic light, never dead flat black!)
        outer_col = rgb("28180F") * (0.76 + 0.48 * stroma)[:, :, None]
        mid_col = rgb("432816") * (0.82 + 0.44 * stroma)[:, :, None]
        amber_col = rgb("6B4121") * (0.86 + 0.36 * fib_m)[:, :, None]

        iris_col = outer_col + (mid_col - outer_col) * P2.smoothstep(0.92, 0.38, rn)[:, :, None]
        iris_col += (amber_col - iris_col) * np.clip(collarette * 0.65 + inner_warm * 0.28, 0.0, 0.80)[:, :, None]

        limbus = np.exp(-(((rn - 0.95) / 0.075) ** 2))
        iris_col += (limbus * 0.86)[:, :, None] * (rgb("110B08") - iris_col)

        pupil_r = 0.305 + 0.008 * np.sin(11.0 * th)
        pupil_mask = 1.0 - P2.smoothstep(pupil_r - 0.032, pupil_r + 0.018, rn)
        iris_col += pupil_mask[:, :, None] * (rgb("060505") - iris_col)

        iris_blend = 1.0 - P2.smoothstep(0.96, 1.035, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]

        upper_ao = np.clip((cy - dy - 18.0 + 0.00055 * dx * dx) / 76.0, 0.0, 1.0) * np.clip((290.0 - r) / 60.0, 0.0, 1.0)
        alb *= (1.0 - 0.48 * (upper_ao ** 1.20))[:, :, None]

    img_e = P.create_packed_blender_image("kw_Eyes_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=92)
    mat_e = P.make_pbr_material("Mat_Eyes", albedo_img=img_e, roughness=0.025, metallic=0.0)
    bsdf = next(n for n in mat_e.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Coat Weight"].default_value = 0.96
    bsdf.inputs["Coat Roughness"].default_value = 0.018
    eyes_obj.data.materials.append(mat_e)

    P2.save_png_td(
        TEX_DIR / "sclera_normal.png",
        P.height_to_normal_01(P.resize_bilinear(sclera_h, 512, 512), strength=1.8),
        is_data=True,
    )

    # EyeWetness (tear meniscus + moist medial caruncle, synced eyes_closed)
    verts, uvs, faces, blink_deltas = [], [], [], []
    eye_r = 0.0126
    for sign in (-1.0, 1.0):
        ec = fit.eyes[0] if sign < 0 else fit.eyes[1]
        n_u = 14
        az_vals = np.linspace(-0.44, 0.50, n_u) * sign
        el_bot, el_top = -0.34, -0.19
        v_start = len(verts)
        for j, el in enumerate((el_bot, 0.5 * (el_bot + el_top), el_top)):
            for i, az in enumerate(az_vals):
                t_u = i / float(n_u - 1)
                e_cur = el - 0.06 * math.sin(math.pi * t_u)
                r_cur = eye_r + (0.0005 if j == 1 else 0.00015)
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

        car_c = ec + np.array([-sign * 0.0112, -0.0018, -0.0095])
        n_ring, n_lat = 8, 4
        c_start = len(verts)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.85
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
                a = c_start + j * n_ring + i
                b = c_start + j * n_ring + ni
                c = c_start + (j + 1) * n_ring + ni
                d = c_start + (j + 1) * n_ring + i
                faces.append([(a, a), (b, b), (c, c), (d, d)])

    v_arr = np.array(verts, dtype=np.float64)
    uv_arr = np.array(uvs, dtype=np.float64)
    bd_arr = np.array(blink_deltas, dtype=np.float64)
    wet_obj, _ = P.create_blender_mesh_obj(
        "EyeWetness", v_arr, uv_arr, faces,
        [[("head", 1.0)]] * len(v_arr), fit.arm,
        [bd_arr], ["eyes_closed"],
    )
    wet_obj.active_shape_key_index = 0
    if wet_obj.data.shape_keys is not None:
        for kb in wet_obj.data.shape_keys.key_blocks:
            kb.value = 0.0
    S3.triangulate(wet_obj)
    mat_w = P.make_pbr_material("Mat_EyeWetness", base_color=(0.56, 0.28, 0.26, 0.22),
                                roughness=0.022, metallic=0.0, double_sided=True)
    mat_w.surface_render_method = "BLENDED"
    wet_obj.data.materials.append(mat_w)
    return eyes_obj, wet_obj


def kwame_hairline_elev(t: float) -> float:
    """
    Crisp masculine Ghanaian-British barbershop tapered fade hairline:
      - Front (|t| < 0.62): sharp clean rectangular-masculine line-up (e ~ 0.395..0.415)
      - Temples (|t| ~ 0.72..1.35): neat vertical corner drop into short tapered sideburns
      - Over-ear arch (|t| ~ 1.45..1.90): clean high-mid taper curve snugly clearing ear top
      - Nape (|t| > 2.1): crisp clean barbershop taper neckline
    """
    a = abs(t)
    knots_a = [
        0.00, 0.25, 0.48, 0.64, 0.78, 0.94, 1.12,
        1.26, 1.40, 1.56, 1.78, 2.02, 2.34, 2.68, math.pi,
    ]
    knots_e = [
        0.395, 0.402, 0.414, 0.422, 0.350, 0.160, -0.055,
        -0.215, -0.140, 0.035, 0.065, -0.060, -0.340, -0.520, -0.580,
    ]
    base = float(np.interp(a, knots_a, knots_e))
    # Subtle micro-organic variation so line-up is crisp yet alive
    micro = 0.004 * math.sin(9.0 * t + 0.3) * math.exp(-((a / 0.80) ** 4))
    return base + micro


def make_kwame_body_sculpt_fn(fit: KwameFit):
    """High-poly Cycles sculpt callback for 34yo Kwame (crisp nasal alae, warm laugh lines, athletic forearms/pecs)."""
    eye_z = fit.eye_y
    front_y = fit.front

    def sculpt(mesh):
        n = len(mesh.vertices)
        co = np.empty((n, 3), dtype=np.float32)
        nrms = np.empty((n, 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", nrms.ravel())
        x, y_fwd, z_up = co.T
        ax = np.abs(x)
        h = z_up - eye_z
        front = np.clip((y_fwd - (front_y - 0.048)) / 0.035, 0.0, 1.0)
        d = np.zeros(n, dtype=np.float32)

        # Crisp alar-facial groove around broad nose wings
        u_ala = np.clip((-h - 0.028) / 0.016, 0.0, 1.0)
        ala_arc = 0.0185 + 0.0045 * np.sin(math.pi * u_ala)
        ala_env = (np.maximum(0.0, np.sin(math.pi * u_ala)) ** 0.7) * front
        d -= 0.00062 * ala_env * np.exp(-(((ax - ala_arc) / 0.0018) ** 2))

        # Subtle natural 34yo nasolabial & smile-line contour (youthful, athletic!)
        u_nl = np.clip((-h - 0.032) / 0.048, 0.0, 1.0)
        arc_nl = 0.021 + 0.021 * u_nl - 0.006 * u_nl * u_nl
        nl_env = (np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.85) * front
        d -= 0.00032 * nl_env * np.exp(-(((ax - arc_nl) / 0.0038) ** 2))

        # Subtle warm forehead expression softness & orbicularis vermilion border
        lip_env = np.exp(-((ax / 0.028) ** 3.0)) * front
        d += 0.00024 * lip_env * np.exp(-(((h + 0.062) / 0.0018) ** 2))
        d -= 0.00034 * front * np.exp(-(((ax / 0.020) ** 2) + (((h + 0.084) / 0.0032) ** 2)))

        # Athletic pectoral & clavicle line + forearm tendon relief (visible in Shower & Gym!)
        chest_y = float(fit.bones["spine_03"][1])
        pec_env = np.clip((y_fwd - 0.04) / 0.06, 0.0, 1.0) * np.exp(-(((z_up - (chest_y - 0.04)) / 0.09) ** 2)) * np.exp(-(((ax - 0.095) / 0.075) ** 2))
        d += 0.00085 * pec_env
        sternum = np.clip((y_fwd - 0.04) / 0.06, 0.0, 1.0) * np.exp(-(((z_up - (chest_y - 0.03)) / 0.085) ** 2)) * np.exp(-((ax / 0.018) ** 2))
        d -= 0.00070 * sternum

        for side in "lr":
            wrist = fit.bones["hand_" + side]
            axis = _unit(fit.bones["lowerarm_" + side] - wrist)
            rel = co[:, [0, 2, 1]] * [1.0, 1.0, -1.0] - wrist
            t_arm = rel @ axis
            radial = rel - t_arm[:, None] * axis
            f0, f1 = S3.frame(axis)
            theta = np.arctan2(radial @ f0, radial @ f1)
            d += 0.00050 * np.exp(-(((t_arm - 0.095) / 0.085) ** 2)) * (np.linalg.norm(radial, axis=1) < 0.072) * np.cos(5.0 * theta + 4.0 * t_arm)

        co += nrms * d[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return sculpt


def bake_kwame_skin_maps(fit: KwameFit, body_obj, ao_2k: np.ndarray, nrm_2k: np.ndarray):
    """
    2048x2048 Rich Melanin-Rich West African (Ghanaian) Skin PBR Baker:
      - Blends CC0 young + middleage African male diffuses (preserves natural lighter palms & soles!)
      - Removes CC0 painted black scalp-hair helmet & replaces with natural scalp skin + authentic
        barbershop skin-fade gradient smoothly transitioning into Kwame's 3D fade!
      - Softens painted CC0 eyebrows & neutralizes groin dark triangle for clean Shower modesty
      - Adds natural 3-zone West African warm chromophores, deep-umber masculine lips, and subtle
        barber-lined short chin/jaw/mustache stubble (albedo + normal + roughness)
      - Saves 2K skin_mask.png and 2K biological Voronoi/Poisson skin_micro_normal.png into TEX_DIR!
    """
    size = 2048
    s_y = P.load_zip_image_rgba(
        fit.assets, "skins/young_african_male/young_darkskinned_male_diffuse.png", (size, size)
    )[:, :, :3]
    s_m = P.load_zip_image_rgba(
        fit.assets, "skins/middleage_african_male/middleage_darkskinned_male_diffuse.png", (size, size)
    )[:, :, :3]
    src = 0.64 * s_y + 0.36 * s_m

    # Bake 32-bit float world position (1024 -> upsampled smoothly to 2048)
    pos_1k, _nrm_w = P2.bake_world_pos_and_normal(body_obj, size=1024)
    pos_2k = P.resize_bilinear(pos_1k, size, size)
    wx = pos_2k[:, :, 0]        # +X right
    wy_fwd = pos_2k[:, :, 1]    # +Y forward (Blender)
    wz_up = pos_2k[:, :, 2]     # +Z up (Blender)
    ax = np.abs(wx)

    eye_z = fit.eye_y
    front_y = fit.front
    h_rel = wz_up - eye_z
    lip_3d_h = float(fit.skin[474, 1] - eye_z)
    body_pts = fit.skin[sorted(fit.body)]
    nose_pts = body_pts[(np.abs(body_pts[:, 0]) < 0.012) & (body_pts[:, 1] < eye_z - 0.016) & (body_pts[:, 1] > eye_z - 0.050)]
    tip_3d_h = float(nose_pts[np.argmin(nose_pts[:, 2]), 1] - eye_z)

    # Sample clean forehead skin reference color from CC0 diffuse
    fh_sample_m = (ax < 0.032) & (np.abs(h_rel - 0.034) < 0.014) & (wy_fwd > front_y - 0.01)
    fh_col = np.median(src[fh_sample_m], axis=0).astype(np.float32)
    # Calibrate rich, deep warm Ghanaian mahogany-umber skin (authentic under AgX & Godot ACES!)
    target_skin = rgb("492B1A")
    skin_gain = np.clip(target_skin / np.maximum(fh_col, 0.05), 0.65, 1.25)
    alb = np.clip(src * skin_gain[None, None, :], 0.0, 1.0)
    fh_cal = np.clip(fh_col * skin_gain, 0.0, 1.0)
    fh_lum = float(0.299 * fh_cal[0] + 0.587 * fh_cal[1] + 0.114 * fh_cal[2])

    rng = np.random.default_rng(3411)
    n_macro = P.smooth_noise_2d(rng, size, 36)
    n_med = P.smooth_noise_2d(rng, size, 128)
    n_fine = P.smooth_noise_2d(rng, size, 384)

    # Sample local nape/neck skin so cleaning painted hair on the back of the head blends 100% seamlessly!
    nape_sample_m = (ax < 0.045) & (wz_up < eye_z - 0.120) & (wz_up > eye_z - 0.175) & (wy_fwd < front_y - 0.10)
    nape_cal = np.median(alb[nape_sample_m], axis=0).astype(np.float32) if np.any(nape_sample_m) else (fh_cal * 0.86)
    back_blend = np.clip(((front_y - 0.04) - wy_fwd) / 0.12, 0.0, 1.0)[:, :, None]
    local_scalp_col = fh_cal[None, None, :] * (1.0 - back_blend) + nape_cal[None, None, :] * back_blend
    clean_scalp_rgb = np.clip(
        local_scalp_col * (1.0 + 0.030 * n_macro[:, :, None] + 0.015 * n_med[:, :, None]),
        0.0, 1.0,
    )

    # 1. CRITICAL: Strip CC0 painted pitch-black scalp hair helmet & sideburns cleanly!
    head_region = (wz_up > eye_z - 0.135) & (ax < 0.135)
    lum_alb = 0.299 * alb[:, :, 0] + 0.587 * alb[:, :, 1] + 0.114 * alb[:, :, 2]
    # Protect actual eyes, nostrils, mouth opening, and inner ear holes from scalp cleaning
    eye_prot = np.exp(-(((ax - 0.033) / 0.022) ** 2 + ((h_rel) / 0.013) ** 2)) * np.clip((wy_fwd - front_y + 0.035) / 0.025, 0.0, 1.0)
    nose_prot = np.exp(-(((ax - 0.011) / 0.012) ** 2 + ((h_rel - (tip_3d_h - 0.005)) / 0.010) ** 2)) * np.clip((wy_fwd - front_y + 0.02) / 0.02, 0.0, 1.0)
    mouth_prot = np.exp(-(((ax / 0.036) ** 2) + (((h_rel - lip_3d_h) / 0.018) ** 2))) * np.clip((wy_fwd - front_y + 0.03) / 0.02, 0.0, 1.0)
    ear_prot = np.exp(-(((ax - 0.086) / 0.018) ** 2 + ((h_rel + 0.014) / 0.034) ** 2 + ((wy_fwd - (front_y - 0.095)) / 0.026) ** 2))
    feat_protect = np.clip(eye_prot + nose_prot + mouth_prot + ear_prot, 0.0, 1.0)

    # Compute spherical scalp coordinates first so scalp cleaning & fade stay strictly aligned!
    head_c_y = front_y - 0.086
    head_c_z = eye_z + 0.010
    dy_h = wy_fwd - head_c_y
    dz_h = wz_up - head_c_z
    az_h = np.arctan2(wx, dy_h)
    horiz_h = np.hypot(wx, dy_h)
    el_h = np.arctan2(dz_h, np.maximum(horiz_h, 1e-4))
    knots_a = np.array([0.00, 0.25, 0.48, 0.64, 0.78, 0.94, 1.12, 1.26, 1.40, 1.56, 1.78, 2.02, 2.34, 2.68, math.pi], dtype=np.float32)
    knots_e = np.array([0.395, 0.402, 0.414, 0.422, 0.350, 0.160, -0.055, -0.215, -0.140, 0.035, 0.065, -0.060, -0.340, -0.520, -0.580], dtype=np.float32)
    hl_e = np.interp(np.abs(az_h), knots_a, knots_e).astype(np.float32)
    f_scalp = (el_h - hl_e) / np.maximum(math.pi * 0.5 - hl_e, 0.12)

    # Detect dark painted hair pixels strictly inside cranium & down past behind-ear hairline (matching nape_cal -> ZERO bright patch!)
    is_scalp_zone = head_region & ((h_rel > 0.024) | (wy_fwd < front_y - 0.042)) & (f_scalp > -0.34)
    local_lum = 0.299 * local_scalp_col[:, :, 0] + 0.587 * local_scalp_col[:, :, 1] + 0.114 * local_scalp_col[:, :, 2]
    dark_paint = np.clip((local_lum * 0.78 - lum_alb) / np.maximum(local_lum * 0.34, 0.04), 0.0, 1.0)
    scalp_clean_m = P.box_blur_2d((is_scalp_zone.astype(np.float32) * dark_paint) * (1.0 - feat_protect), 4, passes=2)
    scalp_clean_m = np.clip(scalp_clean_m * 1.45, 0.0, 1.0)
    alb = alb * (1.0 - scalp_clean_m[:, :, None]) + clean_scalp_rgb * scalp_clean_m[:, :, None]

    # 2. Paint photorealistic barbershop skin-fade shadow (#0 -> #0.5 -> #1 -> #2 taper!) directly onto scalp skin!
    # Crisp forehead line-up (sharp transition at f=0..0.06), smooth barber skin-fade on sides/nape (f=-0.05..0.34)!
    is_front_hl = np.exp(-((np.abs(az_h) / 0.72) ** 4))
    fade_w = is_front_hl * np.clip(f_scalp / 0.055, 0.0, 1.0) + (1.0 - is_front_hl) * np.clip((f_scalp + 0.05) / 0.34, 0.0, 1.0)
    fade_w = (fade_w ** 1.20) * head_region.astype(np.float32) * (1.0 - feat_protect)
    # High-frequency follicle stipple inside the taper fade (looks like real #0.5/#1 buzzed fade!)
    follicle_stipple = np.clip(0.55 + 0.45 * rng.normal(0.0, 0.55, (size, size)).astype(np.float32), 0.15, 1.0)
    fade_col = rgb("110D0B")
    fade_mix = np.clip(fade_w * (0.64 + 0.28 * follicle_stipple), 0.0, 0.90)
    alb = alb * (1.0 - fade_mix[:, :, None]) + fade_col[None, None, :] * fade_mix[:, :, None]

    # 3. Soften CC0 painted eyebrows so real 3D Eyebrows shine cleanly + clean groin modesty zone!
    front_f = np.clip((wy_fwd - (front_y - 0.045)) / 0.035, 0.0, 1.0) * head_region.astype(np.float32)
    brow_clean = np.exp(-(((ax - 0.032) / 0.024) ** 2 + ((h_rel - 0.0155) / 0.0075) ** 2)) * front_f
    alb = alb * (1.0 - 0.58 * brow_clean[:, :, None]) + clean_scalp_rgb * (0.58 * brow_clean[:, :, None])

    pelvis_z = float(fit.bones["pelvis"][1])
    groin_m = np.exp(-(((ax / 0.075) ** 2) + (((wz_up - (pelvis_z - 0.085)) / 0.095) ** 2))) * (wz_up < pelvis_z + 0.04).astype(np.float32)
    torso_sample_m = (ax < 0.08) & (np.abs(wz_up - (pelvis_z + 0.22)) < 0.06) & (wy_fwd > 0.04)
    torso_col = np.median(alb[torso_sample_m], axis=0) if np.any(torso_sample_m) else fh_cal
    alb = alb * (1.0 - 0.92 * groin_m[:, :, None]) + torso_col[None, None, :] * (0.92 * groin_m[:, :, None])

    # 4. Authentic Melanin-Rich Facial Chromophores & Subtle Clean Short-Trimmed Chin/Jaw Stubble!
    def zone(cx, cy, wx_r, wy_r):
        return np.exp(-((ax - cx) / wx_r) ** 2 - ((h_rel - cy) / wy_r) ** 2)

    fh_z = zone(0.0, 0.042, 0.056, 0.025) * front_f
    nose_b = zone(0.0, -0.012, 0.014, 0.018) * front_f
    nose_t = zone(0.0, -0.034, 0.017, 0.014) * front_f
    nose_a = zone(0.017, -0.035, 0.009, 0.009) * front_f
    nose_all = np.clip(nose_b * 0.75 + nose_t + nose_a * 0.85, 0.0, 1.0)
    cheek_z = zone(0.043, -0.024, 0.028, 0.022) * front_f
    ear_z = zone(0.082, -0.016, 0.020, 0.034) * np.exp(-(((wy_fwd - (front_y - 0.082)) / 0.032) ** 2))
    orbit_z = zone(0.032, 0.000, 0.019, 0.013) * front_f
    lid_z = zone(0.032, 0.007, 0.016, 0.0065) * front_f
    chin_z = zone(0.0, -0.102, 0.026, 0.018) * front_f

    seam_y = lip_3d_h + 0.0020 * np.clip(ax / 0.030, 0.0, 1.0) ** 1.7
    lip_dist = h_rel - seam_y
    lip_z = np.clip((0.0105 - np.abs(lip_dist)) / 0.0045, 0.0, 1.0) * np.clip((0.034 - ax) / 0.006, 0.0, 1.0) * front_f
    upper_lip = lip_z * np.clip((lip_dist + 0.001) / 0.003, 0.0, 1.0)
    lower_lip = lip_z * np.clip((-lip_dist + 0.001) / 0.003, 0.0, 1.0)

    # Subtle warm blood-under-melanin richness on cheeks/nose/ears
    warm_z = np.clip(0.45 * cheek_z + 0.35 * nose_t + 0.35 * ear_z, 0.0, 1.0)
    alb[:, :, 0] *= (1.0 + 0.055 * warm_z + 0.018 * n_macro)
    alb[:, :, 1] *= (1.0 + 0.015 * warm_z + 0.010 * n_macro)
    alb[:, :, 2] *= (1.0 - 0.022 * warm_z)

    # Natural two-tone deep-umber / warm-plum West African masculine lips
    alb = alb * (1.0 - 0.42 * upper_lip[:, :, None]) + rgb("3D211A")[None, None, :] * (0.42 * upper_lip[:, :, None])
    alb = alb * (1.0 - 0.46 * lower_lip[:, :, None]) + rgb("592E26")[None, None, :] * (0.46 * lower_lip[:, :, None])

    # Clean, neat barbershop-trimmed short chin/jaw/mustache stubble (~1.5 mm neat masculine trim!)
    jaw_stubble = (
        np.clip((h_rel - (-0.122)) / 0.016, 0.0, 1.0)
        * np.clip(((-0.056 - ax * 0.22) - h_rel) / 0.018, 0.0, 1.0)
        * np.clip((wy_fwd - (front_y - 0.072)) / 0.028, 0.0, 1.0)
        * np.clip((0.078 - ax) / 0.014, 0.0, 1.0)
    )
    must_stubble = (
        np.exp(-0.5 * ((h_rel - (lip_3d_h + 0.0135)) / 0.0060) ** 2)
        * np.exp(-0.5 * ((ax / 0.032) ** 2))
        * np.clip((wy_fwd - (front_y - 0.014)) / 0.016, 0.0, 1.0)
    )
    goatee_connect = (
        np.exp(-0.5 * (((ax - 0.028) / 0.0085) ** 2 + ((h_rel - (lip_3d_h - 0.004)) / 0.013) ** 2))
        * front_f
    )
    mouth_cut = np.clip(np.exp(-0.5 * (((h_rel - lip_3d_h) / 0.0115) ** 2 + ((ax / 0.034) ** 2))) * 1.6, 0.0, 1.0)
    stubble_m = P.box_blur_2d(
        np.clip((jaw_stubble * 0.82 + must_stubble * 0.80 + goatee_connect * 0.70) * (1.0 - mouth_cut), 0.0, 1.0) * head_region.astype(np.float32),
        5, passes=2,
    )
    stubble_m *= (1.0 - P.box_blur_2d(mouth_cut, 3, passes=1))
    stubble_dots = np.clip(0.50 + 0.50 * rng.normal(0.0, 0.65, (size, size)).astype(np.float32), 0.0, 1.0)
    st_mix = np.clip(stubble_m * (0.30 + 0.28 * stubble_dots), 0.0, 0.54)
    alb = alb * (1.0 - st_mix[:, :, None]) + rgb("140E0B")[None, None, :] * st_mix[:, :, None]

    # Subtle contact darkening inside lip seam, nostrils & upper lash margin
    lip_seam_ao = np.exp(-((lip_dist / 0.0012) ** 2)) * np.clip((0.032 - ax) / 0.005, 0.0, 1.0) * front_f
    nostril_ao = np.exp(-(((ax - 0.0115) / 0.0050) ** 2 + ((h_rel - (tip_3d_h - 0.005)) / 0.0036) ** 2)) * front_f
    lash_ao = np.exp(-((h_rel - 0.0012 + 0.0018 * ((ax - 0.032) / 0.014) ** 2) / 0.0014) ** 2) * np.exp(-((ax - 0.032) / 0.015) ** 4) * front_f
    alb *= (1.0 - 0.22 * lip_seam_ao - 0.48 * nostril_ao - 0.20 * lash_ao)[:, :, None]

    # Gentle Cycles ray-traced AO with warm melanin shadow tint (NEVER dead grey!)
    ao_clean = np.clip(ao_2k, 0.22, 1.0)
    alb[:, :, 0] *= np.clip(0.89 + 0.11 * ao_clean, 0.85, 1.0)
    alb[:, :, 1] *= np.clip(0.86 + 0.14 * ao_clean, 0.82, 1.0)
    alb[:, :, 2] *= np.clip(0.84 + 0.16 * ao_clean, 0.80, 1.0)

    # 5. Build Regional Physical Roughness (velvety natural satin-matte athletic skin, ZERO glossy plastic shine!)
    t_zone = np.clip(nose_all * 1.10 + fh_z * 0.78 + chin_z * 0.46 + cheek_z * 0.40, 0.0, 1.0)
    rough = np.full((size, size), 0.67, dtype=np.float32)
    rough -= 0.15 * t_zone
    rough = rough * (1.0 - lip_z) + 0.38 * lip_z
    rough = rough * (1.0 - stubble_m) + 0.80 * stubble_m
    rough = rough * (1.0 - fade_w * 0.65) + 0.86 * (fade_w * 0.65)
    rough = np.clip(rough + 0.018 * n_fine, 0.36, 0.88)

    # Fine pores + lip creases + crisp stubble micro-bump blended onto Cycles high-to-low normal
    pores_2k = P.box_blur_2d(rng.normal(0.0, 0.22, (size, size)).astype(np.float32), 1, passes=1)
    lip_cr = (0.55 * np.sin(2400.0 * wx + 0.8 * np.sin(380.0 * h_rel)) + 0.45 * np.cos(3800.0 * wx)) * lip_z
    h_detail = pores_2k * 0.30 + 0.055 * lip_cr + 0.38 * (stubble_dots - 0.5) * stubble_m + 0.26 * (follicle_stipple - 0.5) * fade_w
    detail_nrm = P.height_to_normal_01(h_detail, strength=0.85)
    nrm_clean = nrm_2k.copy()
    nrm_clean[nrm_clean[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    final_nrm = P.blend_normals_udn_01(nrm_clean, detail_nrm, detail_weight=0.52)

    # Save crisp 1024^2 Normal (super-fine dermal pores come from 2K skin_micro_normal.png in Godot!)
    # and 512^2 ORM + 2048^2 JPEG 90 Albedo -> compact GLB <= 14 MB with ultra-sharp skin!
    nrm_1k = P.resize_bilinear(final_nrm, 1024, 1024)
    orm_512 = np.stack([
        P.resize_bilinear(ao_clean, 512, 512),
        P.resize_bilinear(rough, 512, 512),
        np.zeros((512, 512), dtype=np.float32),
    ], axis=-1)

    img_alb = P.create_packed_blender_image("kw_Body_albedo", np.clip(alb, 0.0, 1.0), is_data=False, jpeg_quality=90)
    img_nrm = P.create_packed_blender_image("kw_Body_normal", np.clip(nrm_1k, 0.0, 1.0), is_data=True)
    img_orm = P.create_packed_blender_image("kw_Body_orm", np.clip(orm_512, 0.0, 1.0), is_data=True)
    mat_skin = P.make_pbr_material("Mat_Skin", albedo_img=img_alb, normal_img=img_nrm, orm_img=img_orm,
                                   normal_strength=0.90, double_sided=False)
    bsdf_sk = next((n for n in mat_skin.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_sk is not None and "Specular IOR Level" in bsdf_sk.inputs:
        bsdf_sk.inputs["Specular IOR Level"].default_value = 0.34
    body_obj.data.materials.clear()
    body_obj.data.materials.append(mat_skin)

    # 6. Companion 2K Shader Maps for Godot skin_face.gdshader!
    curv_m = np.clip(0.30 + 0.48 * ear_z + 0.38 * nose_t + 0.42 * nose_a + 0.40 * lip_z + 0.28 * lid_z + 0.14 * cheek_z, 0.20, 0.92)
    pore_m = np.clip((0.52 + 0.38 * nose_all + 0.32 * cheek_z + 0.20 * fh_z + 0.14 * chin_z) * (1.0 - 0.85 * lip_z) * (1.0 - 0.72 * orbit_z), 0.06, 1.0)
    sebum_m = np.clip(0.28 + 0.62 * nose_all + 0.48 * fh_z + 0.44 * cheek_z + 0.30 * chin_z + 0.58 * lip_z, 0.16, 0.94)
    cav_m = np.clip(1.0 - 0.38 * lip_seam_ao - 0.48 * nostril_ao, 0.35, 1.0)

    skin_mask_2k = np.stack([curv_m, pore_m, sebum_m, cav_m], axis=-1).astype(np.float32)
    P2.save_png_td(TEX_DIR / "skin_mask.png", skin_mask_2k, is_data=True)

    micro_path = TEX_DIR / "skin_micro_normal.png"
    if not micro_path.exists():
        micro_2k = P2.build_2k_biological_micro_pore_normal(size=2048, seed=3419)
        P2.save_png_td(micro_path, micro_2k, is_data=True)
    print("[KwameSkin] Baked 2K melanin-rich skin + skin-fade scalp + stubble + 2K skin_mask/micro_normal!")


# ---------------------------------------------------------------------------
# 4. BVH-Conformed Sharp Short Tapered Fade Groom (5 Meshes, <= 9.2k Tris!)
# ---------------------------------------------------------------------------
def build_kwame_hair_groom(head_obj, arm_obj, atlas_dir: Path) -> dict:
    """
    Generates Kwame's 5 cleanly separated, head-bone skinned meshes matching NpcUltraMaterials:
      1. ScalpUnderCap : Feathered skin-fade scalp under-cap (0.7..1.4 mm off cranium)
      2. HairCore      : Dense layered short tightly-coiled crown & upper-taper cards (~230 cards)
      3. HairFringe    : Soft hairline & crown silhouette coil breakup cards (~88 cards)
      4. Eyebrows      : 3-stratum BVH-conformed strong masculine eyebrows
      5. Eyelashes     : Smooth curved upper & lower lashes with synced eyes_closed shape key
    """
    import harlan_hair_groom_module as HGM

    rig = HGM.HeadCranialRig(head_obj, arm_obj)

    # Build Kwame's tight-coiled tapered-fade sculpted loft surface
    n_t = 72
    levels = np.array([0.0, 0.04, 0.10, 0.18, 0.28, 0.38, 0.48, 0.58, 0.68, 0.78, 0.88, 0.95, 1.0], dtype=np.float64)
    angles = np.linspace(-math.pi, math.pi, n_t, endpoint=False)
    n_f = len(levels)
    skin_grid = np.empty((n_f, n_t, 3), dtype=np.float64)
    nrm_grid = np.empty((n_f, n_t, 3), dtype=np.float64)
    loft_grid = np.empty((n_f, n_t, 3), dtype=np.float64)

    for j, f in enumerate(levels):
        for i, t in enumerate(angles):
            low = kwame_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            skin_grid[j, i] = p_sk
            nrm_grid[j, i] = n_sk

            a = abs(t)
            # Crisp short tapered fade silhouette:
            #  - Lower sides & nape (|t| > 0.78, f < 0.38): sleek 1.2..3.5 mm buzzed taper!
            #  - Upper crown (f >= 0.40 or front line-up): lush 13..16.5 mm tightly-coiled short crop!
            is_front = math.exp(-((a / 0.76) ** 4))
            taper_ramp = _smoothstep(0.02, 0.16, float(f)) if is_front > 0.4 else _smoothstep(0.24, 0.56, float(f))
            # Softly squared modern fade crown profile (clean slight flat-top fullness on upper parietal!)
            crown_vol = 0.0145 + 0.0022 * math.sin(math.pi * float(f)) - 0.0012 * is_front * (1.0 - float(f))
            side_buzz = 0.0014 + 0.0022 * _smoothstep(0.05, 0.34, float(f))
            loft_d = side_buzz * (1.0 - taper_ramp) + crown_vol * taper_ramp
            loft_grid[j, i] = p_sk + d * loft_d

    for grid in (skin_grid, loft_grid):
        for _ in range(2):
            grid[:-1] = 0.58 * grid[:-1] + 0.21 * (np.roll(grid[:-1], 1, axis=1) + np.roll(grid[:-1], -1, axis=1))

    def sample_grid(grid, t, f):
        fc = float(np.clip(f, 0.0, 1.0))
        tw = ((t + math.pi) % TAU) - math.pi
        col = (tw + math.pi) * n_t / TAU
        i0 = int(math.floor(col)) % n_t
        i1 = (i0 + 1) % n_t
        u = col - math.floor(col)
        j0 = int(np.clip(np.searchsorted(levels, fc, side="right") - 1, 0, len(levels) - 2))
        j1 = j0 + 1
        v = (fc - levels[j0]) / max(levels[j1] - levels[j0], 1e-8)
        a_v = (1.0 - u) * grid[j0, i0] + u * grid[j0, i1]
        b_v = (1.0 - u) * grid[j1, i0] + u * grid[j1, i1]
        return (1.0 - v) * a_v + v * b_v

    def sample_blend(t, f, lb):
        p0 = sample_grid(skin_grid, t, f)
        p1 = sample_grid(loft_grid, t, f)
        return p0 + (p1 - p0) * lb

    def sample_nrm(t, f):
        return _unit(sample_grid(nrm_grid, t, f))

    # --- 1. ScalpUnderCap (Feathered Barber Skin-Fade Under-Cap, ~1,080 tris) ---
    acc_sc = HGM.HairMeshAccumulator()
    sc_nt = 54
    sc_fs = np.array([0.02, 0.08, 0.16, 0.26, 0.36, 0.46, 0.58, 0.70, 0.82, 0.93], dtype=np.float64)
    sc_ang = np.linspace(-math.pi, math.pi, sc_nt, endpoint=False)
    for j, f in enumerate(sc_fs):
        for i, t in enumerate(sc_ang):
            low = kwame_hairline_elev(float(t))
            e = low + (math.pi * 0.5 - low) * float(f)
            d = np.array([math.sin(t) * math.cos(e), math.cos(t) * math.cos(e), math.sin(e)], dtype=np.float64)
            p_sk, n_sk = rig.ray_cranium(d)
            a_abs = abs(t)
            is_front = math.exp(-((a_abs / 0.74) ** 4))
            up_vol = _smoothstep(0.05, 0.20, float(f)) if is_front > 0.4 else _smoothstep(0.28, 0.55, float(f))
            off_m = 0.0020 + 0.0038 * up_vol
            pos = p_sk + n_sk * off_m
            alpha = _smoothstep(0.015, 0.075, float(f)) if is_front > 0.5 else _smoothstep(0.04, 0.25, float(f))
            acc_sc.verts.append(pos)
            acc_sc.uvs.append((i / float(sc_nt), float(f)))
            acc_sc.colors.append((0.0, 0.74 + 0.20 * float(f), 0.50, alpha))
            acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    p_apex, n_apex = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    apex_idx = len(acc_sc.verts)
    acc_sc.verts.append(p_apex + n_apex * 0.0045)
    acc_sc.uvs.append((0.5, 1.0))
    acc_sc.colors.append((0.0, 0.94, 0.50, 1.0))
    acc_sc.blink_deltas.append(np.zeros(3, dtype=np.float64))
    for j in range(len(sc_fs) - 1):
        for i in range(sc_nt):
            ni = (i + 1) % sc_nt
            acc_sc.faces.append((j * sc_nt + i, (j + 1) * sc_nt + i, (j + 1) * sc_nt + ni, j * sc_nt + ni))
    top_r = (len(sc_fs) - 1) * sc_nt
    for i in range(sc_nt):
        acc_sc.faces.append((top_r + i, apex_idx, top_r + (i + 1) % sc_nt))
    acc_sc.card_count = 1
    scalp_obj = acc_sc.build_object("ScalpUnderCap", arm_obj, HGM.make_scalp_cap_material("Mat_ScalpUnderCap"), with_blink=False)

    # --- 2. HairCore: High-Res Sculpted 3D 4C Sponge-Coil Tapered-Fade Crown Volume! ---
    # Authentic African short tapered fade: organic multi-scale 3D coiled sponge crown relief tapering seamlessly
    # into the barbershop side/nape skin fade (ZERO blocky rectangular tape/bang strips!).
    acc_core = HGM.HairMeshAccumulator()
    rng = np.random.default_rng(34055)
    rand = rng.uniform
    origin = rig.origin

    dn_t = 80
    dn_f = 20
    dome_ang = np.linspace(-math.pi, math.pi, dn_t, endpoint=False)
    dome_v_start = len(acc_core.verts)
    for j in range(dn_f):
        s_j = j / float(dn_f - 1)  # 0 = lower taper rim, 1 = near apex
        for i, t in enumerate(dome_ang):
            a_abs = abs(t)
            is_front = math.exp(-((a_abs / 0.68) ** 6))
            # Hair starts at f=0.04 in front (crisp square forehead line-up!) and f=0.22 on sides/nape (seamless taper!)
            f_lo = 0.04 * is_front + 0.22 * (1.0 - is_front)
            fk = f_lo + (0.985 - f_lo) * s_j
            p_sk = sample_grid(skin_grid, float(t), fk)
            p_lf = sample_grid(loft_grid, float(t), fk)
            n_sk = sample_nrm(float(t), fk)

            # Smooth taper from 0.8 mm at lower fade rim up to full 14..16 mm coiled sponge top!
            taper_h = _smoothstep(0.0, 0.20 if is_front > 0.4 else 0.40, s_j)
            # Authentic 5-octave 3D sponge-twist coil relief (natural bumpy 4C curl sponge nodules, never smooth!)
            coil_bump = (
                0.00145 * math.sin(23.0 * t + 14.0 * fk) * math.cos(19.0 * fk - 15.0 * t)
                + 0.00105 * math.sin(37.0 * t - 29.0 * fk + 0.9) * math.sin(31.0 * fk + 11.0 * t)
                + 0.00080 * math.cos(53.0 * t + 41.0 * fk - 0.6)
                + 0.00055 * math.sin(67.0 * t - 59.0 * fk + 1.7)
            ) * taper_h
            pos = p_sk + (p_lf - p_sk) * (0.04 + 0.85 * taper_h) + n_sk * (0.0006 + coil_bump)

            # Smooth seamless ping-pong UV strictly inside 100%-dense Col 0 center (ZERO pinholes or seam stretches!)
            tri_u = 1.0 - abs(((i / 10.0) % 2.0) - 1.0)
            tri_v = 1.0 - abs(((j / 5.0) % 2.0) - 1.0)
            u_tile = 0.068 + tri_u * (0.152 - 0.068)
            v_tile = 0.30 + tri_v * (0.72 - 0.30)
            ao_v = 0.64 + 0.28 * taper_h + 0.07 * (coil_bump / 0.0028)
            acc_core.verts.append(pos)
            acc_core.uvs.append((u_tile, v_tile))
            acc_core.colors.append((0.0, float(np.clip(ao_v, 0.46, 0.98)), 0.46, 1.0))
            acc_core.blink_deltas.append(np.zeros(3, dtype=np.float64))

    # Apex vertex closing top dome cleanly
    p_top_sk, n_top_sk = rig.ray_cranium(np.array([0.0, 0.0, 1.0]))
    p_top_lf = sample_grid(loft_grid, 0.0, 1.0)
    dome_apex = len(acc_core.verts)
    acc_core.verts.append(p_top_sk + (p_top_lf - p_top_sk) * 0.89 + n_top_sk * 0.0012)
    acc_core.uvs.append((0.110, 0.51))
    acc_core.colors.append((0.0, 0.92, 0.46, 1.0))
    acc_core.blink_deltas.append(np.zeros(3, dtype=np.float64))

    for j in range(dn_f - 1):
        for i in range(dn_t):
            ni = (i + 1) % dn_t
            v00 = dome_v_start + j * dn_t + i
            v01 = dome_v_start + j * dn_t + ni
            v11 = dome_v_start + (j + 1) * dn_t + ni
            v10 = dome_v_start + (j + 1) * dn_t + i
            acc_core.faces.append((v00, v10, v11, v01))
    top_dr = dome_v_start + (dn_f - 1) * dn_t
    for i in range(dn_t):
        acc_core.faces.append((top_dr + i, dome_apex, top_dr + (i + 1) % dn_t))
    acc_core.card_count += 1

    # Compact airy micro-coil card emitter (used strictly for delicate soft silhouette breakup in HairFringe!)
    def emit_coil_card(acc, t0, t1, f0, f1, width, lb, lift, col_key, ao_b, alpha_arr=None, n_pts=4, cup=0.22):
        s = np.linspace(0.0, 1.0, n_pts)
        bow = np.sin(math.pi * s)
        dt = ((t1 - t0 + math.pi) % TAU) - math.pi
        ts = t0 + dt * s
        low0 = kwame_hairline_elev(t0)
        low1 = kwame_hairline_elev(t0 + dt)
        e0 = low0 + (math.pi * 0.5 - low0) * f0
        e1 = low1 + (math.pi * 0.5 - low1) * f1
        es = e0 + (e1 - e0) * s
        path = np.empty((n_pts, 3), dtype=np.float64)
        for k in range(n_pts):
            lk = kwame_hairline_elev(float(ts[k]))
            fk = float(np.clip((es[k] - lk) / max(math.pi * 0.5 - lk, 0.08), 0.0, 0.992))
            p = sample_blend(float(ts[k]), fk, lb)
            n = sample_nrm(float(ts[k]), fk)
            path[k] = p + n * (-0.0005 * ((1.0 - s[k]) ** 2) + lift * bow[k])
        silv = np.zeros(n_pts, dtype=np.float64)
        ao = np.clip(ao_b * (0.86 + 0.16 * s), 0.50, 1.0)
        warm = np.full(n_pts, float(np.clip(0.45 + rng.normal(0.0, 0.12), 0.18, 0.78)))
        alpha = np.ones(n_pts, dtype=np.float64) if alpha_arr is None else alpha_arr
        acc.add_card(
            path, origin, width, COL_UV[col_key], silv, ao, warm, alpha,
            cup_depth=cup, roll=float(rand(-0.22, 0.22)), flip_u=bool(rng.random() < 0.5),
        )

    # Compact 512x256 embedded fallback hair atlas inside GLB (~0.3 MB vs 5.3 MB!);
    # Godot NpcUltraMaterials loads the full 2048x1024 6-channel Cycles atlas from res://assets/npc/textures/kwame/!
    def make_compact_hair_mat(mat_name: str, blended: bool):
        mat = bpy.data.materials.new(mat_name)
        mat.use_backface_culling = False
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Metallic"].default_value = 0.0
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"

        img_a_emb = bpy.data.images.get("kw_hair_emb_alpha")
        if img_a_emb is None:
            raw_a = bpy.data.images.load(str(atlas_dir / "hair_atlas_alpha.png"), check_existing=False)
            arr_a = P.read_blender_image_top_down(raw_a)[:, :, :3]
            bpy.data.images.remove(raw_a)
            img_a_emb = P.create_packed_blender_image("kw_hair_emb_alpha", P.resize_bilinear(arr_a, 256, 512), is_data=True)
        img_n_emb = bpy.data.images.get("kw_hair_emb_normal")
        if img_n_emb is None:
            raw_n = bpy.data.images.load(str(atlas_dir / "hair_atlas_normal.png"), check_existing=False)
            arr_n = P.read_blender_image_top_down(raw_n)[:, :, :3]
            bpy.data.images.remove(raw_n)
            img_n_emb = P.create_packed_blender_image("kw_hair_emb_normal", P.resize_bilinear(arr_n, 256, 512), is_data=True)

        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_a_emb
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n_emb
        nrm_node = nt.nodes.new("ShaderNodeNormalMap")
        nrm_node.inputs["Strength"].default_value = 0.75
        nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Alpha"])
        nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
        nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mat.surface_render_method = "BLENDED" if blended else "DITHERED"
        return mat

    mat_core = make_compact_hair_mat("Mat_HairCore", blended=False)
    core_obj = acc_core.build_object("HairCore", arm_obj, mat_core, with_blink=False)

    # --- 3. HairFringe (~118 ultra-delicate compact micro-coil silhouette breakup tufts — ZERO blocky bangs!) ---
    acc_fr = HGM.HairMeshAccumulator()
    a_soft = np.array([0.0, 0.58, 0.68, 0.0], dtype=np.float64)
    # 3A. Soft organic front barbershop hairline coil micro-breakup (26 tiny tufts)
    for t in np.linspace(-0.72, 0.72, 26):
        tj = t + rand(-0.016, 0.016)
        emit_coil_card(acc_fr, tj, tj + rand(-0.05, 0.05), rand(0.01, 0.04), rand(0.11, 0.19),
                       rand(0.006, 0.0085), 0.76, rand(0.0008, 0.0016), "vellus", 0.86, alpha_arr=a_soft, n_pts=4, cup=0.14)
    # 3B. Crown outer silhouette fluffy micro-coil halo breakup (68 tiny wispy curls hugging top dome!)
    for count, fa, fb in ((34, 0.50, 0.72), (24, 0.68, 0.88), (12, 0.82, 0.96)):
        for t in np.linspace(-math.pi, math.pi, count, endpoint=False):
            tj = t + rand(-0.04, 0.04)
            emit_coil_card(acc_fr, tj, tj + rand(-0.10, 0.10), fa + rand(-0.02, 0.02), fb + rand(-0.02, 0.02),
                           rand(0.006, 0.0088), 0.94, rand(0.0014, 0.0026), "wispy", 0.90, alpha_arr=a_soft, n_pts=4, cup=0.22)
    # 3C. Soft mid-taper fade transition wisps (22 tiny delicate vellus tufts)
    for t in np.linspace(-math.pi, math.pi, 26, endpoint=False):
        if abs(t) < 0.74:
            continue
        tj = t + rand(-0.024, 0.024)
        emit_coil_card(acc_fr, tj, tj + rand(-0.05, 0.05), rand(0.25, 0.34), rand(0.40, 0.52),
                       rand(0.006, 0.0085), 0.62, rand(0.0005, 0.0010), "vellus", 0.82, alpha_arr=a_soft, n_pts=4, cup=0.10)

    mat_fr = make_compact_hair_mat("Mat_HairFringe", blended=True)
    fringe_obj = acc_fr.build_object("HairFringe", arm_obj, mat_fr, with_blink=False)

    # Normalize combined crown top strictly to exact TARGET_TOTAL_HEIGHT = 1.8800 m!
    peak_z = max(
        max((o.matrix_world @ v.co).z for v in o.data.vertices)
        for o in (core_obj, fringe_obj)
    )
    z_start = rig.eye_z + 0.085
    if abs(peak_z - TARGET_TOTAL_HEIGHT) > 0.0005 and peak_z > z_start + 0.01:
        scale_top = (TARGET_TOTAL_HEIGHT - z_start) / (peak_z - z_start)
        for o in (core_obj, fringe_obj, scalp_obj):
            for v in o.data.vertices:
                if v.co.z > z_start:
                    v.co.z = z_start + (v.co.z - z_start) * scale_top
            o.data.update()

    # --- 4. Eyebrows & 5. Eyelashes (zero silver, synced eyes_closed!) ---
    brows_obj = HGM.build_eyebrows(rig, arm_obj, atlas_dir)
    brows_obj.data.materials.clear()
    brows_obj.data.materials.append(make_compact_hair_mat("Mat_Eyebrows", blended=True))
    # Zero out silver channel (R=0.0) on Kwame's 34yo eyebrows!
    ca_b = brows_obj.data.color_attributes.active_color
    if ca_b is not None:
        for d in ca_b.data:
            d.color = (0.0, d.color[1], d.color[2], d.color[3])
    lashes_obj = HGM.build_eyelashes(rig, arm_obj, atlas_dir)
    lashes_obj.data.materials.clear()
    lashes_obj.data.materials.append(make_compact_hair_mat("Mat_Eyelashes", blended=True))
    lashes_obj.active_shape_key_index = 0
    if lashes_obj.data.shape_keys is not None:
        for kb in lashes_obj.data.shape_keys.key_blocks:
            kb.value = 0.0

    objs = {
        "ScalpUnderCap": scalp_obj,
        "HairCore": core_obj,
        "HairFringe": fringe_obj,
        "Eyebrows": brows_obj,
        "Eyelashes": lashes_obj,
    }
    tot = 0
    for k, o in objs.items():
        o.data.calc_loop_triangles()
        tot += len(o.data.loop_triangles)
    peak_final = max(max(v.co.z for v in o.data.vertices) for o in objs.values())
    print(f"[KwameHair OK] {tot:,} tris across 5 meshes | final peak_z={peak_final:.4f} m (target={TARGET_TOTAL_HEIGHT:.4f} m)")
    return objs


# ---------------------------------------------------------------------------
# 5. Garment Geometry Helpers: BVH Clearance, Weight Transfer & 5 Swappable Outfits
# ---------------------------------------------------------------------------
def load_pbr_scans() -> dict:
    """Load AmbientCG 1K CC0 fabric & leather scans from %TEMP%/wp_pbr_cache."""
    scans = {}
    needed = ("Fabric026", "Fabric030", "Fabric036", "Fabric048", "Fabric051", "Fabric061", "Fabric066", "Leather026")
    for name in needed:
        d = PBR_DIR / name
        if not d.exists():
            continue

        def read_ch(ch):
            p = d / f"{name}_1K-JPG_{ch}.jpg"
            if not p.exists():
                return None
            im = bpy.data.images.load(str(p), check_existing=False)
            try:
                im.colorspace_settings.name = "Non-Color"
                return P.read_blender_image_top_down(im)[:, :, :3].copy()
            finally:
                bpy.data.images.remove(im)

        col = read_ch("Color")
        nrm = read_ch("NormalGL")
        rgh = read_ch("Roughness")
        occ = read_ch("AmbientOcclusion")
        if col is None or nrm is None or rgh is None:
            continue
        lum = col.mean(axis=2)
        lum_norm = np.clip(lum / max(float(lum.mean()), 0.02), 0.55, 1.50).astype(np.float32)
        r_ch = (rgh[:, :, 0] - float(rgh[:, :, 0].mean())).astype(np.float32)
        if occ is not None:
            ao_ch = occ[:, :, 0].astype(np.float32)
        else:
            disp = read_ch("Displacement")
            ao_ch = np.clip(1.0 + 0.22 * (disp[:, :, 0] - float(disp[:, :, 0].mean())), 0.78, 1.0).astype(np.float32) if disp is not None else np.ones_like(lum_norm)
        scans[name] = (lum_norm, nrm.astype(np.float32), r_ch, ao_ch, col.astype(np.float32))
    print(f"[PBR Scans] Loaded {len(scans)} CC0 AmbientCG scans: {sorted(scans.keys())}")
    return scans


def enforce_bvh_clearance(fit: KwameFit, verts_g: np.ndarray, min_clear_m: float = 0.0045,
                          skip_mask=None) -> np.ndarray:
    """Push any garment vertex closer than min_clear_m to Kwame's Body skin strictly outward!"""
    out = verts_g.copy()
    pushed = 0
    for i in range(len(out)):
        if skip_mask is not None and skip_mask[i]:
            continue
        loc, nrm, _fi, dist = fit.bvh_body_g.find_nearest(Vector(out[i]))
        if loc is None:
            continue
        p_sk = np.array(loc, dtype=np.float64)
        n_sk = _unit(np.array(nrm, dtype=np.float64))
        signed = float(np.dot(out[i] - p_sk, n_sk))
        if signed < min_clear_m:
            out[i] = p_sk + n_sk * min_clear_m
            pushed += 1
    return out, pushed


def ground_shoe_mesh(fit: KwameFit, verts_g: np.ndarray, min_upper_clear: float = 0.0065) -> np.ndarray:
    """
    Ensure footwear soles sit strictly flush at y = 0.0000 m while toe-box, sidewalls, heel,
    and instep clear Kwame's bare feet cleanly with ZERO skin/toe poke-through!
    """
    out = verts_g.copy()
    # First push the entire shoe shell (including front toe lip & sidewalls!) outward around bare feet
    out, _ = enforce_bvh_clearance(fit, out, min_clear_m=min_upper_clear)

    # Extra gentle toe-box forward/upward ease so bare toes NEVER peek near the front welt
    for sign in (-1.0, 1.0):
        side_m = (out[:, 0] * sign > 0.0)
        if not np.any(side_m):
            continue
        foot_c = fit.bones["foot_" + ("l" if sign < 0 else "r")]
        # Expand toe box slightly forward (-Z) and laterally around the ball/toes
        front_w = np.clip((foot_c[2] - out[side_m, 2] - 0.04) / 0.08, 0.0, 1.0)
        out[side_m, 2] -= 0.0075 * front_w
        out[side_m, 0] += np.sign(out[side_m, 0] - foot_c[0]) * 0.0035 * front_w

    # Seat outsole strictly flush at y = 0.0000 m (smooth sole compression below y = 0.025 m, never below 0!)
    min_y = float(out[:, 1].min())
    if min_y < 0.0:
        lift = -min_y
        w_lift = np.clip((0.06 - out[:, 1]) / 0.06, 0.0, 1.0)
        out[:, 1] += lift * w_lift
    elif min_y > 0.0005:
        out[:, 1] -= min_y

    # Final safety pass: push any vertex still within 5 mm of bare foot skin outward in XZ & +Y (never below y=0!)
    for i in range(len(out)):
        loc, nrm, _fi, _d = fit.bvh_body_g.find_nearest(Vector(out[i]))
        if loc is None:
            continue
        p_sk = np.array(loc, dtype=np.float64)
        n_sk = _unit(np.array(nrm, dtype=np.float64))
        signed = float(np.dot(out[i] - p_sk, n_sk))
        if signed < 0.0050 and out[i, 1] > 0.004:
            pushed = p_sk + n_sk * 0.0055
            pushed[1] = max(0.0, pushed[1])
            out[i] = pushed

    out[:, 1] = np.maximum(out[:, 1], 0.0)
    return out


class MultiPartGarment:
    """Accumulates multiple mesh parts (fitted CC0 proxies + procedural details) into 1 draw call."""

    def __init__(self, name: str):
        self.name = name
        self.parts = []  # list of dicts: {kind, verts_g, uvs, faces, weights, uv_scale}

    def add_part(self, kind: str, verts_g: np.ndarray, uvs: np.ndarray, faces: list, weights: list, uv_scale: float = 1.0):
        self.parts.append({
            "kind": kind,
            "verts_g": np.asarray(verts_g, dtype=np.float64),
            "uvs": np.asarray(uvs, dtype=np.float64),
            "faces": faces,
            "weights": weights,
            "uv_scale": uv_scale,
        })

    def add_box(self, kind: str, center_g, size_g, axes=(X, Y, Z), weights_fn=None):
        c = np.asarray(center_g, dtype=np.float64)
        a, b, d = (np.asarray(ax, dtype=np.float64) * l * 0.5 for ax, l in zip(axes, size_g))
        if np.dot(np.cross(a, b), d) < 0:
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
        w_list = weights_fn(verts) if weights_fn is not None else [[("spine_02", 1.0)]] * len(verts)
        self.add_part(kind, verts, uvs, faces, w_list, uv_scale=0.18)

    def add_disk(self, kind: str, center_g, normal_g, radius: float, depth: float, n: int = 10, weights_fn=None):
        c = np.asarray(center_g, dtype=np.float64)
        ax = _unit(np.asarray(normal_g, dtype=np.float64))
        u, v = S3.frame(ax)
        off = ax * (depth * 0.5)
        r0 = S3.circle(c - off, u * radius, v * radius, n)
        r1 = S3.circle(c + off, u * radius, v * radius, n)
        verts = np.vstack([r0, r1, [c - off], [c + off]])
        uvs = np.array([(0.5 + 0.45 * math.cos(TAU * k / n), 0.5 + 0.45 * math.sin(TAU * k / n)) for k in range(n)] + [(0.5, 0.5)], dtype=np.float64)
        faces = []
        for k in range(n):
            nk = (k + 1) % n
            faces.append([(k, k), (nk, nk), (n + nk, nk), (n + k, k)])
            faces.append([(2 * n, n), (nk, nk), (k, k)])
            faces.append([(2 * n + 1, n), (n + k, k), (n + nk, nk)])
        w_list = weights_fn(verts) if weights_fn is not None else [[("spine_02", 1.0)]] * len(verts)
        self.add_part(kind, verts, uvs, faces, w_list, uv_scale=0.12)

    def add_grid(self, kind: str, rows: np.ndarray, wrap: bool = False, reverse: bool = False,
                 weights_fn=None, uv_scale: float = 0.65):
        rows = np.asarray(rows, dtype=np.float64)
        h, w, _ = rows.shape
        verts = rows.reshape(-1, 3)
        idx = np.arange(h * w).reshape(h, w)
        if wrap:
            idx = np.column_stack((idx, idx[:, 0]))
            rows_u = np.concatenate((rows, rows[:, :1]), axis=1)
        else:
            rows_u = rows
        w2 = idx.shape[1]
        u_vals = np.linspace(0.0, 1.0, w2)
        v_vals = np.linspace(0.0, 1.0, h)
        uvs = np.stack(np.meshgrid(u_vals, v_vals), axis=-1).reshape(-1, 2)
        faces = []
        for j in range(h - 1):
            for i in range(w2 - 1):
                q = [(int(idx[r, c]), r * w2 + c) for r, c in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
                faces.append(q[::-1] if reverse else q)
        w_list = weights_fn(verts) if weights_fn is not None else [[("pelvis", 1.0)]] * len(verts)
        self.add_part(kind, verts, uvs, faces, w_list, uv_scale=uv_scale)

    def build_and_bake(self, fit: KwameFit, swatch_map: dict, scans: dict,
                       tex_size: int = 1024, extra_paint_fn=None,
                       normal_size: int = 512, orm_size: int = 256, jpeg_quality: int = 88):
        """
        Pack all parts cleanly into non-overlapping UV atlas rects, create 1 triangulated
        53-bone skinned Blender mesh, and store rect metadata for Cycles AO/Normal/PBR baking.
        """
        # Shelf-pack parts into [0, 1]^2 UV tiles with 1% gutter
        n_parts = len(self.parts)
        cols = max(1, math.ceil(math.sqrt(n_parts)))
        rows = max(1, math.ceil(n_parts / cols))

        # Give major parts (high uv_scale) larger tiles cleanly via simple weighted shelf packer
        order = sorted(range(n_parts), key=lambda k: -self.parts[k]["uv_scale"])
        rects = []  # (part_idx, kind, x0, y0, w, h) in [0..1]
        # Grid packing at 1024 resolution
        density = 960.0
        while density > 20.0:
            x = y = sh = 0
            cand = []
            ok = True
            for pi in order:
                sc = self.parts[pi]["uv_scale"]
                pw = max(24, int(round(sc * density))) + 12
                ph = max(24, int(round(sc * density))) + 12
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

        all_verts = []
        all_uvs = []
        all_faces = []
        all_weights = []
        self.rects = []  # (kind, px, py, pw, ph) in 1024 bottom-up coords

        for pi, kind, px, py, pw, ph in rects:
            part = self.parts[pi]
            v_off = len(all_verts)
            uv_off = len(all_uvs)
            all_verts.extend(part["verts_g"])
            all_weights.extend(part["weights"])
            uv_raw = part["uvs"]
            u_min, u_max = float(uv_raw[:, 0].min()), float(uv_raw[:, 0].max())
            v_min, v_max = float(uv_raw[:, 1].min()), float(uv_raw[:, 1].max())
            u_span = max(u_max - u_min, 1e-4)
            v_span = max(v_max - v_min, 1e-4)
            u_norm = (uv_raw[:, 0] - u_min) / u_span
            v_norm = (uv_raw[:, 1] - v_min) / v_span
            u_pack = (px + 4.0 + u_norm * (pw - 8.0)) / 1024.0
            v_pack = (py + 4.0 + v_norm * (ph - 8.0)) / 1024.0
            all_uvs.extend(np.column_stack([u_pack, v_pack]))
            for poly in part["faces"]:
                all_faces.append([(v_off + vi, uv_off + ti) for vi, ti in poly])
            self.rects.append((kind, px, py, pw, ph))

        verts_arr = np.array(all_verts, dtype=np.float64)
        uvs_arr = np.array(all_uvs, dtype=np.float64)
        obj, _ = P.create_blender_mesh_obj(self.name, verts_arr, uvs_arr, all_faces, all_weights, fit.arm)
        S3.triangulate(obj)
        self.obj = obj
        self.verts_arr = verts_arr
        self.weights_arr = all_weights
        self.swatch_map = swatch_map
        self.scans = scans
        self.tex_size = tex_size
        self.normal_size = normal_size
        self.orm_size = orm_size
        self.jpeg_quality = jpeg_quality
        self.extra_paint_fn = extra_paint_fn
        return obj

    def paint_pbr(self, ao_1k: np.ndarray, baked_nrm_1k: np.ndarray = None, pos_1k: np.ndarray = None):
        """Generate crisp PBR Albedo (JPEG), Normal (PNG), and ORM (PNG) with AmbientCG scans + Cycles AO."""
        ns = 1024
        alb = np.full((ns, ns, 3), 0.20, dtype=np.float32)
        orm = np.zeros((ns, ns, 3), dtype=np.float32)
        orm[:, :, 0] = np.clip(ao_1k, 0.22, 1.0)
        orm[:, :, 1] = 0.85
        nrm = np.empty((ns, ns, 3), dtype=np.float32)
        nrm[:] = (0.5, 0.5, 1.0)

        for kind, px, py, pw, ph in self.rects:
            spec = self.swatch_map[kind]
            col_hex, rough_base, metal_base = spec[0], spec[1], spec[2]
            scan_name = spec[3] if len(spec) > 3 else None
            tiles = spec[4] if len(spec) > 4 else 4

            q = np.s_[1024 - py - ph: 1024 - py, px: px + pw]

            base_rgb = rgb(col_hex)
            alb[q] = base_rgb
            orm[q][:, :, 1] = rough_base
            orm[q][:, :, 2] = metal_base

            if scan_name and scan_name in self.scans:
                lum_n, s_nrm, s_rgh, s_ao, s_col = self.scans[scan_name]
                t_lum = S3.repeat_scan(lum_n, ns, tiles)
                t_nrm = S3.repeat_scan(s_nrm, ns, tiles)
                t_rgh = S3.repeat_scan(s_rgh, ns, tiles)
                t_ao = S3.repeat_scan(s_ao, ns, tiles)
                if scan_name == "Fabric051":
                    t_col = S3.repeat_scan(s_col, ns, tiles)
                    plaid = np.clip(
                        base_rgb[None, None, :] * 0.55 + t_col[q] * np.array([0.42, 0.45, 0.52], dtype=np.float32)[None, None, :],
                        0.04, 0.88,
                    )
                    alb[q] = plaid
                else:
                    alb[q] = np.clip(base_rgb[None, None, :] * (1.0 + 0.68 * (t_lum[q] - 1.0))[:, :, None], 0.0, 1.0)
                nrm[q] = t_nrm[q]
                orm[q][:, :, 1] = np.clip(rough_base + t_rgh[q] * 0.45, 0.25, 0.96)
                orm[q][:, :, 0] *= (0.65 + 0.35 * t_ao[q])

            if kind == "tharsis_patch":
                _paint_tharsis_patch(alb[q], nrm[q])

        if self.extra_paint_fn is not None and pos_1k is not None:
            self.extra_paint_fn(alb, nrm, orm, pos_1k)

        # Multiply Cycles AO gently into albedo for crisp pocket/fold/seam grounding
        alb *= (0.82 + 0.18 * orm[:, :, 0])[:, :, None]

        if baked_nrm_1k is not None:
            bn = baked_nrm_1k.copy()
            bn[bn[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
            nrm = P.blend_normals_udn_01(bn, nrm, detail_weight=0.72)

        alb_out = alb if self.tex_size == ns else P.resize_bilinear(alb, self.tex_size, self.tex_size)
        nrm_out = nrm if self.normal_size == ns else P.resize_bilinear(nrm, self.normal_size, self.normal_size)
        orm_out = orm if self.orm_size == ns else P.resize_bilinear(orm, self.orm_size, self.orm_size)
        img_a = P.create_packed_blender_image(f"kw_{self.name}_alb", np.clip(alb_out, 0.0, 1.0), is_data=False, jpeg_quality=self.jpeg_quality)
        img_n = P.create_packed_blender_image(f"kw_{self.name}_nrm", np.clip(nrm_out, 0.0, 1.0), is_data=True)
        img_o = P.create_packed_blender_image(f"kw_{self.name}_orm", np.clip(orm_out, 0.0, 1.0), is_data=True)
        mat = P.make_pbr_material(
            f"Mat_{self.name}", albedo_img=img_a, normal_img=img_n, orm_img=img_o,
            normal_strength=0.82, double_sided=True,
        )
        self.obj.data.materials.clear()
        self.obj.data.materials.append(mat)


def _paint_tharsis_patch(alb_slice: np.ndarray, nrm_slice: np.ndarray):
    """Embroidered Tharsis Resources hexagonal/circular geology patch (ochre-rust & dark charcoal thread)."""
    h, w = alb_slice.shape[:2]
    yy, xx = np.indices((h, w), dtype=np.float32)
    nx = (xx + 0.5 - w * 0.5) / max(w * 0.45, 1.0)
    ny = (h * 0.5 - yy - 0.5) / max(h * 0.45, 1.0)
    r = np.hypot(nx, ny)
    ring = np.clip((0.08 - np.abs(r - 0.84)) * 24.0, 0.0, 1.0)
    # Stylized volcano / geological strata chevron inside patch
    strata1 = np.clip((0.06 - np.abs(ny + 0.22 - 0.30 * np.abs(nx))) * 28.0, 0.0, 1.0) * (r < 0.72)
    strata2 = np.clip((0.05 - np.abs(ny - 0.14 + 0.42 * np.abs(nx))) * 28.0, 0.0, 1.0) * (r < 0.72)
    peak = np.clip((0.07 - np.abs(ny - 0.34 + 0.85 * np.abs(nx))) * 28.0, 0.0, 1.0) * (r < 0.70) * (ny > -0.10)
    bg = rgb("23272C")
    border = rgb("C87B32")
    cream = rgb("E8DEC8")
    col = np.broadcast_to(bg, alb_slice.shape).copy()
    col = col * (1.0 - ring[:, :, None]) + border[None, None, :] * ring[:, :, None]
    col = col * (1.0 - strata1[:, :, None]) + border[None, None, :] * strata1[:, :, None]
    col = col * (1.0 - strata2[:, :, None]) + rgb("9E4B2B")[None, None, :] * strata2[:, :, None]
    col = col * (1.0 - peak[:, :, None]) + cream[None, None, :] * peak[:, :, None]
    stitch = 0.94 + 0.06 * np.sin(xx * 1.4 + yy * 0.6)
    alb_slice[:] = np.clip(col * stitch[:, :, None], 0.0, 1.0)
    relief = P.resize_bilinear(np.clip(ring + strata1 + peak, 0.0, 1.0), nrm_slice.shape[0], nrm_slice.shape[1])
    nrm_slice[:] = P.blend_normals_udn_01(nrm_slice, P.height_to_normal_01(relief, strength=1.4), 0.55)


def extract_mhclo_component(fit: KwameFit, path: str, comp_idx: int = 0,
                            face_filter_fn=None, normal_push: float = 0.004,
                            clear_m: float = 0.0045):
    """Fit a CC0 MakeHuman clothing component onto Kwame's morphed body with guaranteed BVH clearance."""
    pts, uvs, faces, link, _ = fit.proxy(path, blink=False)
    weights = P.transfer_mhclo_weights(link, fit.weights)
    comps = P.find_connected_components(len(pts), faces)
    keep_v = comps[comp_idx]
    kept_faces = []
    used = set()
    for poly in faces:
        if not all(vi in keep_v for vi, _ in poly):
            continue
        if face_filter_fn is not None and not face_filter_fn(poly, pts):
            continue
        kept_faces.append(poly)
        for vi, _ in poly:
            used.add(vi)

    old_list = sorted(used)
    o2n = {o: i for i, o in enumerate(old_list)}
    sub_pts = pts[old_list].copy()
    sub_w = [weights[o] for o in old_list]
    sub_faces = [[(o2n[vi], ti) for vi, ti in poly] for poly in kept_faces]

    # Compute vertex normals in Godot space for smooth outward ease
    v_nrm = np.zeros_like(sub_pts)
    for poly in sub_faces:
        p0, p1, p2 = sub_pts[poly[0][0]], sub_pts[poly[1][0]], sub_pts[poly[2][0]]
        fn = np.cross(p1 - p0, p2 - p0)
        for vi, _ in poly:
            v_nrm[vi] += fn
    ln = np.maximum(np.linalg.norm(v_nrm, axis=1, keepdims=True), 1e-8)
    v_nrm /= ln
    sub_pts += v_nrm * normal_push
    if clear_m > 0.0:
        sub_pts, _ = enforce_bvh_clearance(fit, sub_pts, min_clear_m=clear_m)
    return sub_pts, uvs, sub_faces, sub_w


UPPER_LIMB_BONES = {
    "clavicle_l", "clavicle_r",
    "upperarm_l", "upperarm_r",
    "lowerarm_l", "lowerarm_r",
    "hand_l", "hand_r",
    "neck_01", "head",
}
FINGER_PREFIXES = ("thumb_", "index_", "middle_", "ring_", "pinky_")


def is_upper_limb_bone(bname: str) -> bool:
    return (bname in UPPER_LIMB_BONES) or bname.startswith(FINGER_PREFIXES)


def sanitize_lower_weights(pts: np.ndarray, weights: list, fit: KwameFit) -> list:
    """Guarantee ZERO arm/hand/finger/clavicle bone weights leak onto lower-body garments or footwear!"""
    pel_y = float(fit.bones["pelvis"][1])
    knee_y = float(fit.bones["calf_l"][1])
    ankle_y = float(fit.bones["foot_l"][1])
    cleaned = []
    for i, wlist in enumerate(weights):
        y = float(pts[i, 1])
        x = float(pts[i, 0])
        side = "l" if x < 0.0 else "r"
        kept = []
        for bname, w in wlist:
            if w <= 1e-6 or is_upper_limb_bone(bname):
                continue
            if y < pel_y + 0.05 and bname in ("spine_02", "spine_03"):
                continue
            kept.append((bname, float(w)))
        tot = sum(w for _, w in kept)
        if tot > 1e-6:
            cleaned.append([(b, w / tot) for b, w in kept])
        else:
            if y >= pel_y - 0.05:
                cleaned.append([("pelvis", 1.0)])
            elif y >= knee_y:
                cleaned.append([("thigh_" + side, 1.0)])
            elif y >= ankle_y:
                cleaned.append([("calf_" + side, 1.0)])
            else:
                cleaned.append([("foot_" + side, 1.0)])
    return cleaned


def add_waist_belt(g: MultiPartGarment, fit: KwameFit, belt_kind: str, buckle_kind: str,
                   waist_y: float, ease_m: float = 0.0085):
    """Build a BVH-conformed 3D leather/webbing waist belt + metallic buckle directly around Kwame's waist."""
    n = 36
    angles = np.linspace(0.0, TAU, n, endpoint=False)
    pel_c = np.array([0.0, waist_y, float(fit.bones["pelvis"][2])], dtype=np.float64)

    def ring_at(y_lvl, r_off):
        pts = []
        for th in angles:
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            outer = Vector((pel_c[0] + d[0] * 0.35, y_lvl, pel_c[2] + d[2] * 0.35))
            hit, _nrm, _fi, _dist = fit.bvh_body_g.ray_cast(outer, Vector((-d[0], 0.0, -d[2])), 0.35)
            if hit is not None:
                p = np.array(hit, dtype=np.float64) + d * (ease_m + r_off)
            else:
                p = np.array([pel_c[0] + d[0] * (0.17 + r_off), y_lvl, pel_c[2] + d[2] * (0.13 + r_off)])
            pts.append(p)
        arr = np.array(pts, dtype=np.float64)
        for _ in range(2):
            arr = 0.56 * arr + 0.22 * (np.roll(arr, 1, axis=0) + np.roll(arr, -1, axis=0))
        return arr

    rows = [
        ring_at(waist_y - 0.018, -0.002),
        ring_at(waist_y - 0.018, 0.003),
        ring_at(waist_y + 0.018, 0.003),
        ring_at(waist_y + 0.018, -0.002),
    ]
    g.add_grid(belt_kind, rows, wrap=True, reverse=True,
               weights_fn=lambda pts: sanitize_lower_weights(pts, S3.transfer(fit, pts), fit), uv_scale=0.30)
    front_p = rows[1][0] * 0.5 + rows[2][0] * 0.5 - Z * 0.0035
    g.add_box(buckle_kind, front_p, (0.052, 0.042, 0.008),
              weights_fn=lambda pts: sanitize_lower_weights(pts, S3.transfer(fit, pts), fit))


def build_shoe_from_cc0(fit: KwameFit, name: str, cc0_path: str, swatch_map: dict, scans: dict,
                        keep_socks: bool = True, sock_max_y: float = 0.24, extra_paint_fn=None) -> MultiPartGarment:
    """Build a rigged footwear pair (boots / moccasins / sneakers) flush at y = 0.000 m."""
    pts, uvs, faces, link, _ = fit.proxy(cc0_path, blink=False)
    weights = P.transfer_mhclo_weights(link, fit.weights)
    comps = P.find_connected_components(len(pts), faces)

    g = MultiPartGarment(name)
    shoe_comps = comps[:2]
    sock_comps = comps[2:4] if (keep_socks and len(comps) >= 4) else []

    for ci, comp in enumerate(shoe_comps):
        old_list = sorted(comp)
        o2n = {o: i for i, o in enumerate(old_list)}
        sub_pts = ground_shoe_mesh(fit, pts[old_list], min_upper_clear=0.0048)
        sub_w = sanitize_lower_weights(sub_pts, [weights[o] for o in old_list], fit)
        sub_faces = [[(o2n[vi], ti) for vi, ti in poly] for poly in faces if all(vi in comp for vi, _ in poly)]
        g.add_part("shoe_main", sub_pts, uvs, sub_faces, sub_w, uv_scale=0.65)

    for comp in sock_comps:
        kept_f = [
            poly for poly in faces
            if all(vi in comp and pts[vi, 1] <= sock_max_y for vi, _ in poly)
        ]
        if not kept_f:
            continue
        used = sorted({vi for poly in kept_f for vi, _ in poly})
        o2n = {o: i for i, o in enumerate(used)}
        sub_pts = pts[used].copy()
        sub_pts, _ = enforce_bvh_clearance(fit, sub_pts, min_clear_m=0.0028)
        sub_pts[:, 1] = np.maximum(sub_pts[:, 1], 0.001)
        sub_w = sanitize_lower_weights(sub_pts, [weights[o] for o in used], fit)
        sub_faces = [[(o2n[vi], ti) for vi, ti in poly] for poly in kept_f]
        g.add_part("sock", sub_pts, uvs, sub_faces, sub_w, uv_scale=0.35)

    g.build_and_bake(fit, swatch_map, scans, tex_size=512, normal_size=512, orm_size=256, extra_paint_fn=extra_paint_fn)
    return g


def build_all_5_outfits(fit: KwameFit, scans: dict) -> dict:
    """
    Build all 5 swappable rigged outfits SPLIT into independent _Top / _Bottom / _Shoes meshes
    PLUS 2 PG-13 modesty/choreography meshes (Outfit_Underwear + Outfit_Toilet_PantsDown):
      1. Outfit_Work_Top, Outfit_Work_Bottom, Outfit_Shoes_Work
      2. Outfit_Casual_Top, Outfit_Casual_Bottom, Outfit_Shoes_Casual
      3. Outfit_Gym_Top, Outfit_Gym_Bottom, Outfit_Shoes_Gym
      4. Outfit_Sleep_Top, Outfit_Sleep_Bottom, Outfit_Shoes_Sleep
      5. Outfit_Shower (wrapped charcoal-slate bath towel)
      6. Outfit_Underwear (matte charcoal-navy athletic boxer-briefs + elastic waistband)
      7. Outfit_Toilet_PantsDown (bunched/gathered folded ankle trousers y in [0.11, 0.39], calf_l/r ONLY)
    """
    pel_y = float(fit.bones["pelvis"][1])
    s3_y = float(fit.bones["spine_03"][1])
    neck_y = float(fit.bones["neck_01"][1])
    knee_y = float(fit.bones["calf_l"][1])
    waist_y = pel_y + 0.095

    outfits = {}

    def chest_surface(x_q, y_q, lift=0.012):
        hit, nrm, _fi, _d = fit.bvh_body_g.ray_cast(Vector((x_q, y_q, -0.45)), Vector((0.0, 0.0, 1.0)), 0.50)
        if hit is not None:
            return np.array(hit, dtype=np.float64) + _unit(np.array(nrm)) * lift
        return np.array([x_q, y_q, -0.155 - lift])

    # =========================================================================
    # OUTFIT 1: WORK (Split into Outfit_Work_Top + Outfit_Work_Bottom + Outfit_Shoes_Work)
    # =========================================================================
    sw_work_top = {
        "overshirt": ("7C4F26", 0.87, 0.0, "Fabric036", 6),
        "tee_inner": ("22252B", 0.90, 0.0, "Fabric030", 5),
        "button": ("362A1E", 0.48, 0.0),
        "tharsis_patch": ("23272C", 0.86, 0.0, "Fabric036", 4),
    }
    g_work_top = MultiPartGarment("Outfit_Work_Top")

    def rolled_sleeve_filter(poly, pts_arr):
        for vi, _ in poly:
            x, y, _z = pts_arr[vi]
            if abs(x) > 0.24:
                side = "l" if x < 0 else "r"
                el_p = fit.bones["lowerarm_" + side]
                wr_p = fit.bones["hand_" + side]
                fa_axis = _unit(wr_p - el_p)
                fa_len = float(np.linalg.norm(wr_p - el_p))
                prog = float(np.dot(pts_arr[vi] - el_p, fa_axis))
                if prog > fa_len * 0.38:
                    return False
        return True

    sh_pts, sh_uv, sh_f, sh_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit03/male_casualsuit03", comp_idx=0,
        face_filter_fn=rolled_sleeve_filter, normal_push=0.0085, clear_m=0.0070,
    )
    hem_w = np.clip((waist_y + 0.06 - sh_pts[:, 1]) / 0.10, 0.0, 1.0)
    sh_pts[:, 0] *= (1.0 + 0.045 * hem_w)
    sh_pts[:, 2] += np.sign(sh_pts[:, 2] - float(fit.bones["pelvis"][2])) * 0.008 * hem_w
    g_work_top.add_part("overshirt", sh_pts, sh_uv, sh_f, sh_w, uv_scale=1.0)

    sh_tris = [(p[0][0], p[k][0], p[k + 1][0]) for p in sh_f for k in range(1, len(p) - 1)]
    bvh_overshirt = BVHTree.FromPolygons([tuple(v) for v in sh_pts], sh_tris)

    def overshirt_surface(x_q, y_q, lift=0.004):
        hit, nrm, _fi, _d = bvh_overshirt.ray_cast(Vector((x_q, y_q, -0.55)), Vector((0.0, 0.0, 1.0)), 0.60)
        if hit is not None:
            n = _unit(np.array(nrm, dtype=np.float64))
            if n[2] > 0.0:
                n = -n
            return np.array(hit, dtype=np.float64) + n * lift
        hit2, nrm2, _fi2, _d2 = fit.bvh_body_g.ray_cast(Vector((x_q, y_q, -0.55)), Vector((0.0, 0.0, 1.0)), 0.60)
        if hit2 is not None:
            return np.array(hit2, dtype=np.float64) + _unit(np.array(nrm2)) * (0.018 + lift)
        return np.array([x_q, y_q, -0.175 - lift])

    for side in ("l", "r"):
        el_p = fit.bones["lowerarm_" + side]
        wr_p = fit.bones["hand_" + side]
        axis = _unit(wr_p - el_p)
        fa_len = float(np.linalg.norm(wr_p - el_p))
        u_ax, v_ax = S3.frame(axis)
        cuff_rows = []
        for t_f, extra_r in ((0.22, 0.008), (0.25, 0.0165), (0.34, 0.0175), (0.39, 0.0145), (0.40, 0.0055)):
            c_pt = el_p + axis * (fa_len * t_f)
            ring = []
            for k in range(18):
                th = TAU * k / 18.0
                d = math.cos(th) * u_ax + math.sin(th) * v_ax
                hit, _n, _fi, _d = fit.bvh_body_g.ray_cast(Vector(c_pt + d * 0.14), Vector(-d), 0.14)
                p = np.array(hit, dtype=np.float64) + d * extra_r if hit is not None else (c_pt + d * (0.048 + extra_r))
                ring.append(p)
            cuff_rows.append(ring)
        g_work_top.add_grid("overshirt", cuff_rows, wrap=True, reverse=(side == "l"),
                            weights_fn=lambda pts: S3.transfer(fit, pts), uv_scale=0.26)

    chest_py = s3_y - 0.035
    for sign in (-1.0, 1.0):
        px_c = sign * 0.088
        p_rows = [
            [overshirt_surface(px_c + u * 0.052, chest_py + v * 0.058, lift=d) for u in np.linspace(-1.0, 1.0, 5)]
            for v, d in ((-1.0, 0.001), (-0.86, 0.0075), (0.86, 0.0075), (1.0, 0.001))
        ]
        g_work_top.add_grid("overshirt", p_rows, wrap=False, reverse=True,
                            weights_fn=lambda pts: S3.transfer(fit, pts), uv_scale=0.22)
        flap_rows = [
            [overshirt_surface(px_c + u * 0.054, chest_py + v * 0.058, lift=d) for u in np.linspace(-1.0, 1.0, 5)]
            for v, d in ((0.38, 0.0105), (0.82, 0.0115), (1.02, 0.0035))
        ]
        g_work_top.add_grid("overshirt", flap_rows, wrap=False, reverse=True,
                            weights_fn=lambda pts: S3.transfer(fit, pts), uv_scale=0.18)
        g_work_top.add_disk("button", overshirt_surface(px_c, chest_py + 0.032, lift=0.0135), -Z, 0.0055, 0.0030, 8,
                            weights_fn=lambda pts: S3.transfer(fit, pts))

    for bi in range(5):
        by = waist_y + 0.07 + bi * 0.075
        g_work_top.add_disk("button", overshirt_surface(0.0, by, lift=0.0055), -Z, 0.0055, 0.0030, 8,
                            weights_fn=lambda pts: S3.transfer(fit, pts))
    patch_c = overshirt_surface(-0.092, chest_py + 0.088, lift=0.0055)
    g_work_top.add_disk("tharsis_patch", patch_c, -Z, 0.025, 0.0030, 16,
                        weights_fn=lambda pts: S3.transfer(fit, pts))
    tee_rows = [
        [chest_surface(u * 0.056, neck_y - 0.145 + v * 0.078 + 0.012 * (u * u), lift=0.0055) for u in np.linspace(-1.0, 1.0, 7)]
        for v in np.linspace(0.0, 1.0, 4)
    ]
    g_work_top.add_grid("tee_inner", tee_rows, wrap=False, reverse=True,
                        weights_fn=lambda pts: S3.transfer(fit, pts), uv_scale=0.22)

    def paint_work_top_dust(alb, nrm, orm, pos_1k):
        """Bake Martian iron-oxide basalt dust weathering onto rolled forearm cuffs & lower overshirt hem."""
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wx, wy_fwd, wz_up = p[:, :, 0], p[:, :, 1], p[:, :, 2]
        rng_d = np.random.default_rng(3491)
        d_noise = np.clip(0.5 + 0.55 * P.smooth_noise_2d(rng_d, sz, 48) + 0.35 * P.smooth_noise_2d(rng_d, sz, 160), 0.0, 1.0)
        sleeve_dust = np.clip((np.abs(wx) - 0.32) / 0.12, 0.0, 1.0) * (wz_up > 0.95)
        hem_dust = np.exp(-(((wz_up - (waist_y + 0.04)) / 0.09) ** 2)) * np.clip((wy_fwd - 0.06) / 0.08, 0.0, 1.0)
        dust_m = np.clip((0.42 * sleeve_dust + 0.24 * hem_dust) * d_noise, 0.0, 0.44)
        alb[:] = alb * (1.0 - dust_m[:, :, None]) + rgb("8E4A2C")[None, None, :] * dust_m[:, :, None]
        orm[:, :, 1] = np.clip(orm[:, :, 1] + 0.08 * dust_m, 0.30, 0.96)

    g_work_top.build_and_bake(fit, sw_work_top, scans, tex_size=1024, normal_size=512, orm_size=512, extra_paint_fn=paint_work_top_dust)
    outfits["Outfit_Work_Top"] = g_work_top

    # 1B. Outfit_Work_Bottom: Rugged charcoal cargo work trousers + 3D side cargo pockets + belt (weight-sanitized!)
    sw_work_bot = {
        "cargo": ("2C3036", 0.89, 0.0, "Fabric066", 6),
        "belt": ("3D281A", 0.64, 0.0, "Leather026", 2),
        "steel": ("8A9096", 0.34, 0.78),
    }
    g_work_bot = MultiPartGarment("Outfit_Work_Bottom")
    wp_pts, wp_uv, wp_f, wp_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit04/male_casualsuit04", comp_idx=0,
        normal_push=0.0072, clear_m=0.0068,
    )
    hem_e = np.clip((0.26 - wp_pts[:, 1]) / 0.16, 0.0, 1.0)
    wp_pts[:, 0] += np.sign(wp_pts[:, 0]) * 0.008 * hem_e
    wp_pts[:, 2] -= 0.005 * hem_e
    wp_pts[:, 1] = np.maximum(wp_pts[:, 1], 0.092)
    wp_w = sanitize_lower_weights(wp_pts, wp_w, fit)
    g_work_bot.add_part("cargo", wp_pts, wp_uv, wp_f, wp_w, uv_scale=1.0)

    for sign in (-1.0, 1.0):
        th_y = (pel_y + knee_y) * 0.50 + 0.02
        c_rows = []
        for dv, lift in ((-0.085, 0.008), (-0.072, 0.016), (0.068, 0.016), (0.082, 0.008)):
            row = []
            for dz in np.linspace(-0.058, 0.058, 5):
                orig = Vector((sign * 0.42, th_y + dv, dz))
                hit, nrm, _fi, _d = fit.bvh_body_g.ray_cast(orig, Vector((-sign, 0.0, 0.0)), 0.40)
                p = np.array(hit, dtype=np.float64) + _unit(np.array(nrm)) * lift if hit is not None else np.array([sign * 0.195, th_y + dv, dz])
                row.append(p)
            c_rows.append(row)
        g_work_bot.add_grid("cargo", c_rows, wrap=False, reverse=(sign < 0),
                            weights_fn=lambda pts: sanitize_lower_weights(pts, S3.transfer(fit, pts), fit), uv_scale=0.22)

    add_waist_belt(g_work_bot, fit, "belt", "steel", waist_y, ease_m=0.009)

    def paint_work_bot_dust(alb, nrm, orm, pos_1k):
        """Bake Martian iron-oxide basalt dust weathering onto cargo trouser cuffs & knees."""
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wy_fwd, wz_up = p[:, :, 1], p[:, :, 2]
        rng_d = np.random.default_rng(3493)
        d_noise = np.clip(0.5 + 0.55 * P.smooth_noise_2d(rng_d, sz, 48) + 0.35 * P.smooth_noise_2d(rng_d, sz, 160), 0.0, 1.0)
        cuff_dust = np.clip((0.36 - wz_up) / 0.24, 0.0, 1.0) * (wz_up > 0.05)
        knee_dust = np.exp(-(((wz_up - knee_y) / 0.11) ** 2)) * np.clip((wy_fwd - 0.02) / 0.06, 0.0, 1.0)
        dust_m = np.clip((0.46 * cuff_dust + 0.34 * knee_dust) * d_noise, 0.0, 0.48)
        alb[:] = alb * (1.0 - dust_m[:, :, None]) + rgb("8E4A2C")[None, None, :] * dust_m[:, :, None]
        orm[:, :, 1] = np.clip(orm[:, :, 1] + 0.08 * dust_m, 0.30, 0.96)

    g_work_bot.build_and_bake(fit, sw_work_bot, scans, tex_size=1024, normal_size=512, orm_size=512, extra_paint_fn=paint_work_bot_dust)
    outfits["Outfit_Work_Bottom"] = g_work_bot

    # 1C. Outfit_Shoes_Work: Dusty Tan-Brown Steel-Toe Geology Boots
    sw_boots = {
        "shoe_main": ("7C5634", 0.66, 0.0, "Leather026", 3),
        "sock": ("26282C", 0.90, 0.0, "Fabric030", 3),
    }

    def paint_boot_weathering(alb, nrm, orm, pos_1k):
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wz_up, wy_fwd = p[:, :, 2], p[:, :, 1]
        rng_b = np.random.default_rng(3492)
        dn = np.clip(0.5 + 0.5 * P.smooth_noise_2d(rng_b, sz, 64), 0.0, 1.0)
        sole_m = np.clip((0.032 - wz_up) / 0.010, 0.0, 1.0)
        toe_m = np.clip((wy_fwd - 0.115) / 0.035, 0.0, 1.0) * np.clip((0.085 - wz_up) / 0.030, 0.0, 1.0)
        dust_m = np.clip((0.095 - wz_up) / 0.065, 0.0, 1.0) * (1.0 - sole_m) * (0.28 + 0.42 * dn)
        alb[:] = alb * (1.0 - sole_m[:, :, None]) + rgb("1D1B1A")[None, None, :] * sole_m[:, :, None]
        alb[:] = alb * (1.0 - 0.35 * toe_m[:, :, None]) + rgb("423022")[None, None, :] * (0.35 * toe_m[:, :, None])
        alb[:] = alb * (1.0 - 0.45 * dust_m[:, :, None]) + rgb("965232")[None, None, :] * (0.45 * dust_m[:, :, None])
        orm[:, :, 1] = np.clip(orm[:, :, 1] + 0.24 * sole_m + 0.14 * dust_m, 0.40, 0.96)

    outfits["Outfit_Shoes_Work"] = build_shoe_from_cc0(
        fit, "Outfit_Shoes_Work", "clothes/shoes03/shoes03", sw_boots, scans,
        keep_socks=False, extra_paint_fn=paint_boot_weathering,
    )

    # =========================================================================
    # OUTFIT 2: CASUAL (Split into Outfit_Casual_Top + Outfit_Casual_Bottom + Outfit_Shoes_Casual)
    # =========================================================================
    sw_casual_top = {
        "henley": ("5A201D", 0.89, 0.0, "Fabric026", 8),
        "button": ("D6CBB8", 0.44, 0.0),
    }
    g_casual_top = MultiPartGarment("Outfit_Casual_Top")
    hen_pts, hen_uv, hen_f, hen_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit02/male_casualsuit02", comp_idx=0,
        normal_push=0.0075, clear_m=0.0065,
    )
    hem_h = np.clip((waist_y + 0.06 - hen_pts[:, 1]) / 0.10, 0.0, 1.0)
    hen_pts[:, 0] *= (1.0 + 0.045 * hem_h)
    hen_pts[:, 2] += np.sign(hen_pts[:, 2] - float(fit.bones["pelvis"][2])) * 0.008 * hem_h
    g_casual_top.add_part("henley", hen_pts, hen_uv, hen_f, hen_w, uv_scale=1.0)

    hen_tris = [(p[0][0], p[k][0], p[k + 1][0]) for p in hen_f for k in range(1, len(p) - 1)]
    bvh_henley = BVHTree.FromPolygons([tuple(v) for v in hen_pts], hen_tris)

    def henley_surface(x_q, y_q, lift=0.004):
        hit, nrm, _fi, _d = bvh_henley.ray_cast(Vector((x_q, y_q, -0.55)), Vector((0.0, 0.0, 1.0)), 0.60)
        if hit is not None:
            n = _unit(np.array(nrm, dtype=np.float64))
            if n[2] > 0.0:
                n = -n
            return np.array(hit, dtype=np.float64) + n * lift
        return chest_surface(x_q, y_q, lift=0.015 + lift)

    pl_rows = [
        [henley_surface(u * 0.016, neck_y - 0.195 + v * 0.115, lift=0.0035) for u in (-1.0, 0.0, 1.0)]
        for v in np.linspace(0.0, 1.0, 5)
    ]
    g_casual_top.add_grid("henley", pl_rows, wrap=False, reverse=True,
                          weights_fn=lambda pts: S3.transfer(fit, pts), uv_scale=0.16)
    for bi in range(3):
        by = neck_y - 0.175 + bi * 0.036
        g_casual_top.add_disk("button", henley_surface(0.0, by, lift=0.0060), -Z, 0.0048, 0.0026, 8,
                              weights_fn=lambda pts: S3.transfer(fit, pts))
    g_casual_top.build_and_bake(fit, sw_casual_top, scans, tex_size=512, normal_size=512, orm_size=256)
    outfits["Outfit_Casual_Top"] = g_casual_top

    sw_casual_bot = {"trousers": ("343931", 0.88, 0.0, "Fabric066", 6)}
    g_casual_bot = MultiPartGarment("Outfit_Casual_Bottom")
    cp_pts, cp_uv, cp_f, cp_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit04/male_casualsuit04", comp_idx=0,
        normal_push=0.0068, clear_m=0.0065,
    )
    cp_pts[:, 1] = np.maximum(cp_pts[:, 1], 0.068)
    cp_w = sanitize_lower_weights(cp_pts, cp_w, fit)
    g_casual_bot.add_part("trousers", cp_pts, cp_uv, cp_f, cp_w, uv_scale=1.0)
    g_casual_bot.build_and_bake(fit, sw_casual_bot, scans, tex_size=512, normal_size=512, orm_size=256)
    outfits["Outfit_Casual_Bottom"] = g_casual_bot

    sw_moc = {
        "shoe_main": ("6C472D", 0.82, 0.0, "Leather026", 4),
        "sock": ("2E2A26", 0.90, 0.0, "Fabric030", 3),
    }

    def paint_moccasin(alb, nrm, orm, pos_1k):
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wz_up = p[:, :, 2]
        sole_m = np.clip((0.018 - wz_up) / 0.006, 0.0, 1.0)
        collar_m = np.clip((wz_up - 0.072) / 0.014, 0.0, 1.0)
        alb[:] = alb * (1.0 - sole_m[:, :, None]) + rgb("261D17")[None, None, :] * sole_m[:, :, None]
        alb[:] = alb * (1.0 - 0.55 * collar_m[:, :, None]) + rgb("9E8B74")[None, None, :] * (0.55 * collar_m[:, :, None])

    outfits["Outfit_Shoes_Casual"] = build_shoe_from_cc0(
        fit, "Outfit_Shoes_Casual", "clothes/shoes01/shoes01", sw_moc, scans,
        keep_socks=False, extra_paint_fn=paint_moccasin,
    )

    # =========================================================================
    # OUTFIT 3: GYM (Split into Outfit_Gym_Top + Outfit_Gym_Bottom + Outfit_Shoes_Gym)
    # =========================================================================
    sw_gym_top = {"gym_tee": ("363C44", 0.78, 0.0, "Fabric061", 10)}
    g_gym_top = MultiPartGarment("Outfit_Gym_Top")
    gt_pts, gt_uv, gt_f, gt_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit06/male_casualsuit06", comp_idx=0,
        normal_push=0.0080, clear_m=0.0070,
    )
    hem_g = np.clip((waist_y + 0.07 - gt_pts[:, 1]) / 0.12, 0.0, 1.0)
    gt_pts[:, 0] *= (1.0 + 0.055 * hem_g)
    gt_pts[:, 2] += np.sign(gt_pts[:, 2] - float(fit.bones["pelvis"][2])) * 0.012 * hem_g
    g_gym_top.add_part("gym_tee", gt_pts, gt_uv, gt_f, gt_w, uv_scale=1.0)

    def paint_gym_accents(alb, nrm, orm, pos_1k):
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wx, wz_up = p[:, :, 0], p[:, :, 2]
        side_stripe = np.exp(-(((np.abs(wx) - 0.185) / 0.012) ** 2)) * (wz_up > waist_y + 0.02) * (wz_up < s3_y + 0.04)
        alb[:] = alb * (1.0 - 0.85 * side_stripe[:, :, None]) + rgb("C9802E")[None, None, :] * (0.85 * side_stripe[:, :, None])

    g_gym_top.build_and_bake(fit, sw_gym_top, scans, tex_size=512, normal_size=512, orm_size=256, extra_paint_fn=paint_gym_accents)
    outfits["Outfit_Gym_Top"] = g_gym_top

    sw_gym_bot = {"gym_shorts": ("1C1E22", 0.82, 0.0, "Fabric061", 8)}
    g_gym_bot = MultiPartGarment("Outfit_Gym_Bottom")
    shorts_min_y = knee_y + 0.095
    gs_pts, gs_uv, gs_f, gs_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit04/male_casualsuit04", comp_idx=0,
        face_filter_fn=lambda poly, p: all(p[vi, 1] >= shorts_min_y for vi, _ in poly),
        normal_push=0.0068, clear_m=0.0064,
    )
    wt_g = np.clip((gs_pts[:, 1] - (waist_y - 0.06)) / 0.08, 0.0, 1.0)
    gs_pts[:, 2] -= np.sign(gs_pts[:, 2] - float(fit.bones["pelvis"][2])) * 0.003 * wt_g
    gs_w = sanitize_lower_weights(gs_pts, gs_w, fit)
    g_gym_bot.add_part("gym_shorts", gs_pts, gs_uv, gs_f, gs_w, uv_scale=0.95)
    g_gym_bot.build_and_bake(fit, sw_gym_bot, scans, tex_size=512, normal_size=512, orm_size=256)
    outfits["Outfit_Gym_Bottom"] = g_gym_bot

    sw_sneak = {
        "shoe_main": ("2D3138", 0.72, 0.0, "Fabric061", 8),
        "sock": ("22252A", 0.88, 0.0, "Fabric030", 4),
    }

    def paint_sneakers(alb, nrm, orm, pos_1k):
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wx, wy_fwd, wz_up = p[:, :, 0], p[:, :, 1], p[:, :, 2]
        midsole = np.clip((0.032 - wz_up) / 0.008, 0.0, 1.0) * np.clip((wz_up - 0.006) / 0.005, 0.0, 1.0)
        outsole = np.clip((0.010 - wz_up) / 0.004, 0.0, 1.0)
        amber_heel = np.clip((-wy_fwd - 0.020) / 0.025, 0.0, 1.0) * np.clip((wz_up - 0.028) / 0.012, 0.0, 1.0) * np.clip((0.085 - wz_up) / 0.015, 0.0, 1.0)
        alb[:] = alb * (1.0 - midsole[:, :, None]) + rgb("C4BEB4")[None, None, :] * midsole[:, :, None]
        alb[:] = alb * (1.0 - outsole[:, :, None]) + rgb("1A1B1D")[None, None, :] * outsole[:, :, None]
        alb[:] = alb * (1.0 - 0.85 * amber_heel[:, :, None]) + rgb("D07F2A")[None, None, :] * (0.85 * amber_heel[:, :, None])

    outfits["Outfit_Shoes_Gym"] = build_shoe_from_cc0(
        fit, "Outfit_Shoes_Gym", "clothes/shoes06/shoes06", sw_sneak, scans,
        keep_socks=True, sock_max_y=0.145, extra_paint_fn=paint_sneakers,
    )

    # =========================================================================
    # OUTFIT 4: SLEEP (Split into Outfit_Sleep_Top + Outfit_Sleep_Bottom + Outfit_Shoes_Sleep)
    # =========================================================================
    sw_sleep_top = {"sleep_tee": ("283A54", 0.90, 0.0, "Fabric030", 6)}
    g_sleep_top = MultiPartGarment("Outfit_Sleep_Top")
    st_pts, st_uv, st_f, st_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit06/male_casualsuit06", comp_idx=0,
        normal_push=0.0095, clear_m=0.0080,
    )
    hem_s = np.clip((waist_y + 0.08 - st_pts[:, 1]) / 0.13, 0.0, 1.0)
    st_pts[:, 0] *= (1.0 + 0.065 * hem_s)
    st_pts[:, 2] += np.sign(st_pts[:, 2] - float(fit.bones["pelvis"][2])) * 0.015 * hem_s
    g_sleep_top.add_part("sleep_tee", st_pts, st_uv, st_f, st_w, uv_scale=1.0)
    g_sleep_top.build_and_bake(fit, sw_sleep_top, scans, tex_size=512, normal_size=512, orm_size=256)
    outfits["Outfit_Sleep_Top"] = g_sleep_top

    sw_sleep_bot = {"pajama": ("263040", 0.91, 0.0, "Fabric030", 6)}
    g_sleep_bot = MultiPartGarment("Outfit_Sleep_Bottom")
    sp_pts, sp_uv, sp_f, sp_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit04/male_casualsuit04", comp_idx=0,
        normal_push=0.0076, clear_m=0.0068,
    )
    wt_s = np.clip((sp_pts[:, 1] - (waist_y - 0.05)) / 0.08, 0.0, 1.0)
    sp_pts[:, 2] -= np.sign(sp_pts[:, 2] - float(fit.bones["pelvis"][2])) * 0.004 * wt_s
    sp_pts[:, 1] = np.maximum(sp_pts[:, 1], 0.052)
    sp_w = sanitize_lower_weights(sp_pts, sp_w, fit)
    g_sleep_bot.add_part("pajama", sp_pts, sp_uv, sp_f, sp_w, uv_scale=1.0)

    def paint_pajama_plaid(alb, nrm, orm, pos_1k):
        """Synthesize crisp fine tailored charcoal-navy-ochre woven flannel pajama plaid in 3D world space!"""
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wx, wy_fwd, wz_up = p[:, :, 0], p[:, :, 1], p[:, :, 2]
        leg_cx = np.where(wx < 0.0, -0.10, 0.10)
        ang = np.arctan2(wy_fwd, wx - leg_cx)
        u_chk = ang * 0.075
        v_chk = wz_up
        period = 0.036
        fu = (u_chk / period) % 1.0
        fv = (v_chk / period) % 1.0
        band_u = (np.abs(fu - 0.5) < 0.18).astype(np.float32)
        band_v = (np.abs(fv - 0.5) < 0.18).astype(np.float32)
        thin_u = (np.abs(fu - 0.22) < 0.035).astype(np.float32)
        thin_v = (np.abs(fv - 0.22) < 0.035).astype(np.float32)
        base_c = rgb("222833")
        mid_c = rgb("334155")
        ochre_c = rgb("8B6334")
        plaid = np.broadcast_to(base_c, alb.shape).copy()
        plaid = plaid * (1.0 - 0.55 * band_u[:, :, None]) + mid_c[None, None, :] * (0.55 * band_u[:, :, None])
        plaid = plaid * (1.0 - 0.55 * band_v[:, :, None]) + mid_c[None, None, :] * (0.55 * band_v[:, :, None])
        accent = np.clip(thin_u + thin_v, 0.0, 1.0)
        plaid = plaid * (1.0 - 0.65 * accent[:, :, None]) + ochre_c[None, None, :] * (0.65 * accent[:, :, None])
        lum_w = np.clip(alb.mean(axis=2) / max(float(alb.mean()), 0.05), 0.72, 1.28)
        alb[:] = np.clip(plaid * lum_w[:, :, None], 0.0, 1.0)

    g_sleep_bot.build_and_bake(fit, sw_sleep_bot, scans, tex_size=1024, normal_size=512, orm_size=256, extra_paint_fn=paint_pajama_plaid)
    outfits["Outfit_Sleep_Bottom"] = g_sleep_bot

    # Outfit_Shoes_Sleep: Cozy mitten-toe knit sleep socks (cleanly decimated for lean active tri budget!)
    sw_socks = {"sleep_sock": ("1D2535", 0.92, 0.0, "Fabric030", 6)}
    g_socks = MultiPartGarment("Outfit_Shoes_Sleep")
    sock_top_y = float(fit.bones["foot_l"][1]) + 0.105
    sock_faces = [
        poly for poly in fit.faces
        if all(vi in fit.body and fit.skin[vi, 1] <= sock_top_y for vi, _ in poly)
    ]
    used_s = sorted({vi for poly in sock_faces for vi, _ in poly})
    o2n_s = {o: i for i, o in enumerate(used_s)}
    s_pts = fit.skin[used_s].copy()
    s_w = sanitize_lower_weights(s_pts, [fit.weights[o] for o in used_s], fit)
    s_f = [[(o2n_s[vi], ti) for vi, ti in poly] for poly in sock_faces]
    adj_s = defaultdict(set)
    for poly in s_f:
        vs = [vi for vi, _ in poly]
        for k in range(len(vs)):
            adj_s[vs[k]].add(vs[(k + 1) % len(vs)])
            adj_s[vs[(k + 1) % len(vs)]].add(vs[k])
    foot_z = float(fit.bones["foot_l"][2])
    toe_mask = (s_pts[:, 2] < foot_z - 0.08) & (s_pts[:, 1] < 0.05)
    for _ in range(4):
        nxt = s_pts.copy()
        for vi in np.flatnonzero(toe_mask):
            nbs = list(adj_s[vi])
            if nbs:
                nxt[vi] = 0.45 * s_pts[vi] + 0.55 * s_pts[nbs].mean(axis=0)
        s_pts = nxt
    sn = np.zeros_like(s_pts)
    for poly in s_f:
        p0, p1, p2 = s_pts[poly[0][0]], s_pts[poly[1][0]], s_pts[poly[2][0]]
        fn = np.cross(p1 - p0, p2 - p0)
        for vi, _ in poly:
            sn[vi] += fn
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-8)
    sole_w = np.clip((s_pts[:, 1] - 0.003) / 0.014, 0.0, 1.0)
    s_pts += sn * (0.0042 * sole_w[:, None])
    s_pts, _ = enforce_bvh_clearance(fit, s_pts, min_clear_m=0.0028, skip_mask=(s_pts[:, 1] <= 0.004))
    s_pts[:, 1] = np.maximum(s_pts[:, 1], 0.0)
    g_socks.add_part("sleep_sock", s_pts, fit.uv, s_f, s_w, uv_scale=0.90)
    g_socks.build_and_bake(fit, sw_socks, scans, tex_size=512, normal_size=256, orm_size=256)
    # Gentle collapse decimation on knit sleep socks (4,476 -> ~2,200 tris, preserves UVs & skin weights!)
    dec = g_socks.obj.modifiers.new("Decimate", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = 0.50
    dec.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = g_socks.obj
    bpy.ops.object.modifier_move_to_index(modifier=dec.name, index=0)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    outfits["Outfit_Shoes_Sleep"] = g_socks

    # =========================================================================
    # OUTFIT 5: SHOWER (Wrapped Charcoal-Slate Waffle Cotton Bath Towel)
    # =========================================================================
    sw_towel = {
        "towel": ("384049", 0.94, 0.0, "Fabric048", 10),
        "towel_trim": ("272D35", 0.95, 0.0, "Fabric048", 12),
    }
    g_shower = MultiPartGarment("Outfit_Shower")
    towel_top_y = waist_y + 0.025
    towel_bot_y = knee_y + 0.045
    n_v = 20
    n_u = 48
    thetas = np.linspace(-0.20, TAU + 0.24, n_u)
    ys = np.linspace(towel_bot_y, towel_top_y, n_v)
    pel_cz = float(fit.bones["pelvis"][2])

    towel_rows = np.empty((n_v, n_u, 3), dtype=np.float64)
    for j, y_lvl in enumerate(ys):
        for i, th in enumerate(thetas):
            u_frac = i / float(n_u - 1)
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            overlap_step = 0.0095 * _smoothstep(0.75, 0.98, u_frac)
            outer_p = Vector((d[0] * 0.45, y_lvl, pel_cz + d[2] * 0.45))
            hit, _nrm, _fi, _dist = fit.bvh_body_g.ray_cast(outer_p, Vector((-d[0], 0.0, -d[2])), 0.44)
            if hit is not None:
                p = np.array(hit, dtype=np.float64)
                r_hit = float(np.dot(p - np.array([0.0, y_lvl, pel_cz]), d))
            else:
                r_hit = 0.165
            towel_rows[j, i] = np.array([0.0, y_lvl, pel_cz]) + d * (r_hit + 0.012 + overlap_step)

    hip_j = int(round(0.68 * (n_v - 1)))
    hip_r = np.hypot(towel_rows[hip_j, :, 0], towel_rows[hip_j, :, 2] - pel_cz)
    for j in range(hip_j):
        v_t = j / float(max(hip_j, 1))
        cur_r = np.hypot(towel_rows[j, :, 0], towel_rows[j, :, 2] - pel_cz)
        fold = 0.0045 * (1.0 - v_t) * (0.6 * np.sin(thetas * 7.0 + 0.4) + 0.4 * np.cos(thetas * 11.0 - 0.8))
        target_r = np.maximum(cur_r, hip_r * (0.94 + 0.06 * v_t)) + fold
        scale_r = target_r / np.maximum(cur_r, 1e-4)
        towel_rows[j, :, 0] *= scale_r
        towel_rows[j, :, 2] = pel_cz + (towel_rows[j, :, 2] - pel_cz) * scale_r

    for _ in range(3):
        towel_rows[:, 1:-1] = 0.56 * towel_rows[:, 1:-1] + 0.22 * (towel_rows[:, :-2] + towel_rows[:, 2:])
    for j_off, r_bulge in ((-1, 0.002), (-2, 0.011), (-3, 0.009)):
        for i, th in enumerate(thetas):
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            towel_rows[j_off, i] += d * r_bulge

    flat_t = towel_rows.reshape(-1, 3)
    flat_t, _ = enforce_bvh_clearance(fit, flat_t, min_clear_m=0.0075)
    towel_rows = flat_t.reshape((n_v, n_u, 3))

    def towel_weights(pts):
        ws = []
        for p in pts:
            frac = float(np.clip((towel_top_y - p[1]) / max(towel_top_y - towel_bot_y, 0.1), 0.0, 1.0))
            w_pel = 1.0 - 0.62 * (frac ** 1.35)
            w_leg = 1.0 - w_pel
            side_b = float(np.clip(p[0] / 0.11, -1.0, 1.0))
            w_r = w_leg * (0.5 + 0.5 * side_b)
            w_l = w_leg * (0.5 - 0.5 * side_b)
            row = [("pelvis", w_pel)]
            if w_l > 0.01:
                row.append(("thigh_l", w_l))
            if w_r > 0.01:
                row.append(("thigh_r", w_r))
            tot = sum(x[1] for x in row)
            ws.append([(b, x / tot) for b, x in row])
        return ws

    g_shower.add_grid("towel", towel_rows, wrap=False, reverse=True, weights_fn=towel_weights, uv_scale=1.0)
    inner_top = towel_rows[-1].copy()
    inner_top[:, 0] *= 0.94
    inner_top[:, 2] = pel_cz + (inner_top[:, 2] - pel_cz) * 0.94
    inner_top[:, 1] -= 0.016
    g_shower.add_grid("towel", [towel_rows[-1], inner_top], wrap=False, reverse=True, weights_fn=towel_weights, uv_scale=0.25)

    def paint_towel_stripes(alb, nrm, orm, pos_1k):
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wz_up = p[:, :, 2]
        band = (
            np.exp(-(((wz_up - (towel_bot_y + 0.055)) / 0.012) ** 2))
            + 0.7 * np.exp(-(((wz_up - (towel_bot_y + 0.088)) / 0.005) ** 2))
        )
        band = np.clip(band, 0.0, 1.0)
        alb[:] = alb * (1.0 - 0.42 * band[:, :, None]) + rgb("1F252C")[None, None, :] * (0.42 * band[:, :, None])

    g_shower.build_and_bake(fit, sw_towel, scans, tex_size=512, normal_size=512, orm_size=256, extra_paint_fn=paint_towel_stripes)
    outfits["Outfit_Shower"] = g_shower

    # =========================================================================
    # MODESTY MESH 1: Outfit_Underwear (PG-13 Matte Charcoal-Navy Boxer-Briefs
    #                 + 360° Seamless Woven Elastic Waistband, ZERO poke-through!)
    # =========================================================================
    sw_und = {
        "underwear_body": ("19202A", 0.91, 0.0, "Fabric030", 8),
        "underwear_band": ("2B3442", 0.86, 0.0, "Fabric036", 8),
    }
    g_und = MultiPartGarment("Outfit_Underwear")
    und_bot_y = pel_y - 0.240   # ~0.788 m: clean horizontal mid-upper thigh cut (16 cm ABOVE gym shorts!)
    und_top_y = waist_y - 0.016 # ~1.107 m: sits cleanly beneath outer trouser waistbands!
    raw_u_pts, raw_u_uv, raw_u_f, _raw_u_w = extract_mhclo_component(
        fit, "clothes/male_casualsuit04/male_casualsuit04", comp_idx=0,
        face_filter_fn=lambda poly, p: all(und_bot_y - 0.18 <= p[vi, 1] <= und_top_y + 0.14 for vi, _ in poly),
        normal_push=0.0, clear_m=0.0,
    )
    # Build clean BMesh in Godot space -> bisect razor-clean horizontal waist & leg hems -> subdivide 1x to kill chord sag!
    bm_u = bmesh.new()
    bm_u_uv = bm_u.loops.layers.uv.new("UVMap")
    bm_verts = [bm_u.verts.new(tuple(v)) for v in raw_u_pts]
    bm_u.verts.ensure_lookup_table()
    for poly in raw_u_f:
        try:
            f = bm_u.faces.new([bm_verts[vi] for vi, _ in poly])
            for lp, (_, ti) in zip(f.loops, poly):
                lp[bm_u_uv].uv = (float(raw_u_uv[ti, 0]), float(raw_u_uv[ti, 1]))
        except ValueError:
            pass
    # Razor-clean horizontal bottom leg hems (y >= und_bot_y) & top waist rim (y <= und_top_y)
    geom_all = list(bm_u.verts) + list(bm_u.edges) + list(bm_u.faces)
    bmesh.ops.bisect_plane(bm_u, geom=geom_all, plane_co=(0.0, und_bot_y, 0.0), plane_no=(0.0, -1.0, 0.0), clear_outer=True)
    geom_all = list(bm_u.verts) + list(bm_u.edges) + list(bm_u.faces)
    bmesh.ops.bisect_plane(bm_u, geom=geom_all, plane_co=(0.0, und_top_y, 0.0), plane_no=(0.0, 1.0, 0.0), clear_outer=True)
    # 1-level grid subdivision eliminates low-poly chord-sag poke-through across curved thighs/glutes/abdomen!
    bmesh.ops.subdivide_edges(bm_u, edges=list(bm_u.edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm_u, faces=list(bm_u.faces))
    bm_u.verts.index_update()

    u_pts = np.array([tuple(v.co) for v in bm_u.verts], dtype=np.float64)
    u_uv_list = []
    u_f = []
    for f in bm_u.faces:
        poly = []
        for lp in f.loops:
            ti = len(u_uv_list)
            u_uv_list.append((float(lp[bm_u_uv].uv.x), float(lp[bm_u_uv].uv.y)))
            poly.append((lp.vert.index, ti))
        u_f.append(poly)
    u_uv = np.array(u_uv_list, dtype=np.float64)
    bm_u.free()

    # Hug Body smoothly at +3.6 mm (ZERO skin poke-through AND safely inside outer pants at >= 6.4 mm!)
    for i in range(len(u_pts)):
        loc, nrm, _fi, _d = fit.bvh_body_g.find_nearest(Vector(u_pts[i]))
        if loc is not None:
            p_b = np.array(loc, dtype=np.float64)
            n_b = _unit(np.array(nrm, dtype=np.float64))
            u_pts[i] = p_b + n_b * 0.0038
    adj_u = defaultdict(set)
    for poly in u_f:
        vs = [vi for vi, _ in poly]
        for k in range(len(vs)):
            adj_u[vs[k]].add(vs[(k + 1) % len(vs)])
            adj_u[vs[(k + 1) % len(vs)]].add(vs[k])
    crotch_smooth = (np.abs(u_pts[:, 0]) < 0.075) & (u_pts[:, 1] < pel_y - 0.01) & (u_pts[:, 1] > und_bot_y + 0.018)
    for _ in range(4):
        nxt = u_pts.copy()
        for vi in np.flatnonzero(crotch_smooth):
            nbs = list(adj_u[vi])
            if nbs:
                nxt[vi] = 0.55 * u_pts[vi] + 0.45 * u_pts[nbs].mean(axis=0)
        u_pts = nxt
    u_pts, _ = enforce_bvh_clearance(fit, u_pts, min_clear_m=0.0036)

    # Strictly pelvis / spine_01 / thigh_l / thigh_r weights ONLY on Outfit_Underwear!
    und_raw_w = S3.transfer(fit, u_pts)
    u_w = []
    for i, wlist in enumerate(und_raw_w):
        side = "l" if u_pts[i, 0] < 0.0 else "r"
        kept = [(b, w) for b, w in wlist if b in ("pelvis", "spine_01", "thigh_l", "thigh_r") and w > 1e-6]
        tot = sum(w for _, w in kept)
        if tot > 1e-6:
            u_w.append([(b, w / tot) for b, w in kept])
        else:
            u_w.append([("pelvis", 1.0)] if u_pts[i, 1] > pel_y - 0.05 else [("thigh_" + side, 1.0)])
    g_und.add_part("underwear_body", u_pts, u_uv, u_f, u_w, uv_scale=1.0)

    # Seamless 360° woven elastic waistband (+4.6 mm off Body, BVH-enforced -> ZERO sunken sides!)
    wb_n = 48
    wb_ang = np.linspace(0.0, TAU, wb_n, endpoint=False)
    wb_rows = []
    for y_wb, r_off in (
        (und_top_y - 0.030, 0.0044),
        (und_top_y - 0.015, 0.0050),
        (und_top_y, 0.0049),
        (und_top_y + 0.001, 0.0022),
    ):
        ring = []
        for th in wb_ang:
            d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
            outer = Vector((d[0] * 0.36, y_wb, pel_cz + d[2] * 0.36))
            hit, _n, _fi, _d = fit.bvh_body_g.ray_cast(outer, Vector((-d[0], 0.0, -d[2])), 0.35)
            p = np.array(hit, dtype=np.float64) + d * r_off if hit is not None else np.array([d[0] * 0.165, y_wb, pel_cz + d[2] * 0.13])
            ring.append(p)
        arr = np.array(ring, dtype=np.float64)
        arr, _ = enforce_bvh_clearance(fit, arr, min_clear_m=max(0.0020, r_off - 0.0004))
        wb_rows.append(arr)
    g_und.add_grid(
        "underwear_band", wb_rows, wrap=True, reverse=True,
        weights_fn=lambda pts: [[("pelvis", 1.0)]] * len(pts), uv_scale=0.32,
    )

    def paint_underwear_trim(alb, nrm, orm, pos_1k):
        """Add subtle woven dark-slate athletic stripe along elastic waistband rim."""
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wz_up = p[:, :, 2]
        stripe = np.exp(-(((wz_up - (und_top_y - 0.009)) / 0.0028) ** 2))
        alb[:] = alb * (1.0 - 0.50 * stripe[:, :, None]) + rgb("525E70")[None, None, :] * (0.50 * stripe[:, :, None])

    g_und.build_and_bake(fit, sw_und, scans, tex_size=512, normal_size=512, orm_size=256, extra_paint_fn=paint_underwear_trim)
    outfits["Outfit_Underwear"] = g_und

    # =========================================================================
    # MODESTY MESH 2: Outfit_Toilet_PantsDown (Natural Slumped/Folded Trousers
    #                 Gathered Around Lower Shins/Ankles y in [0.11, 0.39] m, calf_l/r ONLY!)
    # =========================================================================
    sw_pd = {"pants_down": ("96999E", 0.91, 0.0, "Fabric066", 7)}
    g_pd = MultiPartGarment("Outfit_Toilet_PantsDown")
    pd_bot_y = 0.115
    pd_top_y = 0.376
    body_pts_all = fit.skin[sorted(fit.body)]

    shin_centers = {}
    for side in ("l", "r"):
        sign = -1.0 if side == "l" else 1.0
        bone_nm = "calf_" + side
        leg_pts = body_pts_all[(body_pts_all[:, 0] * sign > 0.04) & (body_pts_all[:, 1] >= 0.09) & (body_pts_all[:, 1] <= 0.42)]
        y_knots = np.linspace(pd_bot_y, pd_top_y, 7)
        cx_knots, cz_knots = [], []
        for yk in y_knots:
            sl = leg_pts[np.abs(leg_pts[:, 1] - yk) < 0.032]
            cx_knots.append(float(sl[:, 0].mean()) if len(sl) else sign * 0.19)
            cz_knots.append(float(sl[:, 2].mean()) if len(sl) else -0.005)
        shin_centers[side] = (y_knots, np.array(cx_knots), np.array(cz_knots))

        n_vp = 22
        n_up = 24
        angs = np.linspace(0.0, TAU, n_up, endpoint=False)
        rows = np.empty((n_vp, n_up, 3), dtype=np.float64)
        phase_s = 0.0 if side == "l" else 1.45

        for j in range(n_vp):
            inward_rim = (j == n_vp - 1)
            rim_crest = (j == n_vp - 2)
            v_o = min(1.0, j / float(n_vp - 3))

            for i, th in enumerate(angs):
                d = np.array([math.sin(th), 0.0, -math.cos(th)], dtype=np.float64)
                # Natural organic slanted top edge (slightly higher on outer hip, dipping toward medial crotch)
                medial = max(0.0, -sign * d[0])
                top_wave = 0.009 * math.sin(th * 2.0 + phase_s) - 0.014 * medial
                y_top_loc = pd_top_y + top_wave
                if inward_rim:
                    y_cur = y_top_loc - 0.024
                elif rim_crest:
                    y_cur = y_top_loc - 0.004
                else:
                    y_cur = pd_bot_y + (y_top_loc - pd_bot_y) * v_o

                cx = float(np.interp(y_cur, y_knots, cx_knots))
                cz = float(np.interp(y_cur, y_knots, cz_knots))
                outer_p = Vector((cx + d[0] * 0.18, y_cur, cz + d[2] * 0.18))
                hit, _n, _fi, _dist = fit.bvh_body_g.ray_cast(outer_p, Vector((-d[0], 0.0, -d[2])), 0.175)
                if hit is not None:
                    r_shin = float(np.dot(np.array(hit, dtype=np.float64) - np.array([cx, y_cur, cz]), d))
                    r_shin = float(np.clip(r_shin, 0.030, 0.085))
                else:
                    r_shin = 0.048

                if inward_rim:
                    r_tot = r_shin + 0.009
                elif rim_crest:
                    r_tot = r_shin + 0.020 + 0.004 * math.sin(th * 3.0 + phase_s)
                else:
                    # Realistic slumped trouser cloth drape (3 soft asymmetric gravity folds, NOT Michelin rings!)
                    base_loft = 0.012 + 0.017 * (0.35 + 0.65 * math.sin(math.pi * (0.12 + 0.78 * v_o))) + 0.006 * v_o
                    soft_folds = (
                        0.0062 * math.sin(v_o * 3.2 * TAU + 0.95 * math.sin(th + phase_s) + 0.45 * math.cos(2.0 * th))
                        + 0.0038 * math.cos(v_o * 5.6 * TAU - th * 2.0 + phase_s)
                        + 0.0028 * math.sin(th * 4.0 + v_o * 4.0)
                    ) * (0.25 + 0.75 * math.sin(math.pi * v_o))
                    medial_gather = 0.010 * medial * _smoothstep(0.25, 0.90, v_o)
                    r_tot = r_shin + max(0.009, base_loft + soft_folds + medial_gather)

                rows[j, i] = np.array([cx + d[0] * r_tot, y_cur, cz + d[2] * r_tot], dtype=np.float64)

        # Smooth both azimuthally & lightly vertically for authentic relaxed cotton-twill drape!
        for _ in range(2):
            rows = 0.62 * rows + 0.19 * (np.roll(rows, 1, axis=1) + np.roll(rows, -1, axis=1))
        rows[1:-2] = 0.66 * rows[1:-2] + 0.17 * (rows[:-3] + rows[2:-1])
        flat_pd = rows.reshape(-1, 3)
        flat_pd, _ = enforce_bvh_clearance(fit, flat_pd, min_clear_m=0.0080)
        flat_pd[:, 1] = np.clip(flat_pd[:, 1], 0.112, 0.388)
        rows = flat_pd.reshape((n_vp, n_up, 3))
        g_pd.add_grid(
            "pants_down", rows, wrap=True, reverse=True,
            weights_fn=lambda pts, bn=bone_nm: [[(bn, 1.0)]] * len(pts),
            uv_scale=0.65,
        )

    # Soft flat-draped folded trouser crotch/waistband apron sagging naturally between the shins (NO round pipe!)
    n_bx = 11
    n_bv = 12
    bridge_rows = np.empty((n_bx, n_bv, 3), dtype=np.float64)
    yk_l, cx_l_arr, cz_l_arr = shin_centers["l"]
    yk_r, cx_r_arr, cz_r_arr = shin_centers["r"]
    x_l_edge = float(np.interp(0.30, yk_l, cx_l_arr)) + 0.042
    x_r_edge = float(np.interp(0.30, yk_r, cx_r_arr)) - 0.042
    cz_mid = 0.5 * (float(np.interp(0.30, yk_l, cz_l_arr)) + float(np.interp(0.30, yk_r, cz_r_arr)))
    for j in range(n_bx):
        u_x = j / float(n_bx - 1)
        s_mid = math.sin(math.pi * u_x)
        x_cur = x_l_edge + (x_r_edge - x_l_edge) * u_x
        # Soft catenary U-sagging draped cloth panel (tall vertically ~14 cm, thin front-to-back ~1.8 cm!)
        y_center = 0.270 - 0.048 * (s_mid ** 1.35) + 0.005 * math.sin(u_x * 3.0 * math.pi)
        for i in range(n_bv):
            phi = TAU * i / float(n_bv)
            r_y = 0.068 - 0.012 * s_mid + 0.005 * math.sin(phi * 2.0 + u_x * 5.0)
            # Thin flat-draped folded fabric panel (~1.8 cm half-depth, slight soft ripple!)
            r_z = 0.020 - 0.005 * s_mid + 0.004 * math.cos(phi * 3.0 - u_x * 6.0)
            y_cur = float(np.clip(y_center + r_y * math.sin(phi), 0.135, 0.365))
            z_cur = cz_mid + r_z * math.cos(phi) + 0.006 * math.sin(u_x * 2.0 * math.pi)
            bridge_rows[j, i] = np.array([x_cur, y_cur, z_cur], dtype=np.float64)

    def bridge_calf_weights(pts):
        ws = []
        for p in pts:
            w_r = _smoothstep(-0.075, 0.075, float(p[0]))
            w_l = 1.0 - w_r
            row = []
            if w_l > 0.005:
                row.append(("calf_l", w_l))
            if w_r > 0.005:
                row.append(("calf_r", w_r))
            tot = sum(w for _, w in row)
            ws.append([(b, w / tot) for b, w in row])
        return ws

    g_pd.add_grid("pants_down", bridge_rows, wrap=True, reverse=True, weights_fn=bridge_calf_weights, uv_scale=0.45)

    def paint_pants_down_folds(alb, nrm, orm, pos_1k):
        """Subtle crease darkening + stitched top waistband line for realistic tintable cotton twill."""
        sz = alb.shape[0]
        p = P.resize_bilinear(pos_1k, sz, sz)
        wx, wy_fwd, wz_up = p[:, :, 0], p[:, :, 1], p[:, :, 2]
        seam = np.exp(-(((wz_up - 0.348) / 0.0035) ** 2))
        crease = np.clip(0.5 - 0.5 * np.sin(wz_up * 72.0 + wx * 18.0 + wy_fwd * 24.0), 0.0, 1.0)
        alb[:] = np.clip(alb * (1.0 - 0.10 * seam[:, :, None] - 0.09 * crease[:, :, None]), 0.0, 1.0)

    g_pd.build_and_bake(fit, sw_pd, scans, tex_size=512, normal_size=512, orm_size=256, extra_paint_fn=paint_pants_down_folds)
    outfits["Outfit_Toilet_PantsDown"] = g_pd

    return outfits


def make_cloth_sculpt_fn(fit: KwameFit, name: str):
    """Subtle realistic cloth-fold High-to-Low sculpt pass per outfit."""
    knee_z = float(fit.bones["calf_l"][1])
    pel_z = float(fit.bones["pelvis"][1])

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
            d += 0.0014 * np.sin(ang * 13.0 + z_up * 12.0) * np.clip((pel_z + 0.04 - z_up) / 0.25, 0.0, 1.0)
        elif name == "Outfit_Toilet_PantsDown":
            # Deep tactile horizontal bunched-cloth creases & micro-wrinkles!
            d += 0.0018 * np.sin(z_up * 155.0 + y_fwd * 32.0 + ax * 28.0)
            d += 0.0009 * np.cos(z_up * 290.0 - x * 64.0)
        elif name == "Outfit_Underwear":
            # Subtle woven elastic rib texture on waistband + clean soft jersey tension folds
            band_m = np.clip((z_up - (pel_z + 0.045)) / 0.025, 0.0, 1.0)
            d += 0.00035 * band_m * np.sin(np.arctan2(y_fwd, x) * 84.0)
            d += 0.00045 * (1.0 - band_m) * np.sin(z_up * 88.0 + y_fwd * 24.0)
        elif "Shoes" in name:
            d += 0.00055 * np.sin(y_fwd * 180.0 + x * 40.0) * np.exp(-(((z_up - 0.065) / 0.025) ** 2))
        else:
            waist_env = np.exp(-(((z_up - (pel_z + 0.11)) / 0.075) ** 2))
            knee_env = np.exp(-(((z_up - knee_z) / 0.095) ** 2))
            d += 0.0011 * waist_env * np.sin(x * 95.0 + y_fwd * 42.0 + z_up * 28.0)
            d += 0.0013 * knee_env * np.sin(z_up * 72.0 + y_fwd * 24.0 + ax * 18.0)
        co += nrms * np.clip(d, -0.0020, 0.0020)[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return sculpt


# ---------------------------------------------------------------------------
# 6. Write Calibrated ultra_config.json for Godot NpcUltraMaterials
# ---------------------------------------------------------------------------
def write_ultra_config(tex_dir: Path):
    cfg = {
        "character_id": "kwame_mensah",
        "display_name": "Dr. Kwame Mensah",
        "height_m": TARGET_TOTAL_HEIGHT,
        "texture_dir": "res://assets/npc/textures/kwame",
        "fallback_texture_dir": "res://assets/npc/textures/harlan_v2",
        "outfits": {
            "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
            "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
            "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
            "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
            "shower": ["Outfit_Shower"],
            "underwear": ["Outfit_Underwear"],
            "toilet_pants_down": ["Outfit_Underwear", "Outfit_Toilet_PantsDown"],
        },
        "outfit_slots": {
            "work": {"top": "Outfit_Work_Top", "bottom": "Outfit_Work_Bottom", "shoes": "Outfit_Shoes_Work"},
            "casual": {"top": "Outfit_Casual_Top", "bottom": "Outfit_Casual_Bottom", "shoes": "Outfit_Shoes_Casual"},
            "gym": {"top": "Outfit_Gym_Top", "bottom": "Outfit_Gym_Bottom", "shoes": "Outfit_Shoes_Gym"},
            "sleep": {"top": "Outfit_Sleep_Top", "bottom": "Outfit_Sleep_Bottom", "shoes": "Outfit_Shoes_Sleep"},
            "shower": {"top": "", "bottom": "Outfit_Shower", "shoes": ""},
        },
        "modesty_meshes": {
            "underwear": "Outfit_Underwear",
            "toilet_pants_down": "Outfit_Toilet_PantsDown",
        },
        "default_outfit": "work",
        "shaders": {
            "Body": {
                "normal_strength": 0.95,
                "micro_tile": 30.0,
                "micro_strength": 0.50,
                "sss_scale": 0.36,
                "sss_screen_strength": 0.04,
                "dual_spec_scale": 0.48,
                "peach_fuzz_strength": 0.012,
                "sss_scatter_tint": [0.50, 0.15, 0.06],
                "ao_strength": 0.48,
            },
            "Eyes": {
                "iris_center_a": [0.7063, 0.2957],
                "iris_center_b": [0.2933, 0.7015],
                "iris_radius_uv": 0.126,
                "parallax_depth": 0.024,
                "caustic_strength": 0.66,
                "cornea_roughness": 0.018,
                "sclera_roughness": 0.090,
                "iris_brightness": 1.32,
            },
            "ScalpUnderCap": {
                "scalp_dark_color": [0.022, 0.018, 0.016],
                "scalp_silver_tint": [0.036, 0.030, 0.026],
                "max_opacity": 0.92,
                "micro_grain_strength": 0.24,
            },
            "HairCore": {
                "color_dark": [0.022, 0.018, 0.016],
                "color_mid": [0.048, 0.040, 0.035],
                "color_pewter": [0.058, 0.050, 0.044],
                "color_silver": [0.072, 0.064, 0.056],
                "silver_scale": 0.0,
                "alpha_scissor": 0.05,
                "alpha_aa_edge": 0.14,
                "normal_strength": 0.92,
                "root_occlusion": 0.62,
                "ao_strength": 0.55,
                "spec_intensity_primary": 0.075,
                "spec_intensity_secondary": 0.095,
                "rim_scatter": 0.030,
                "max_spec_clamp": 0.18,
                "shadow_transmission": 0.34,
            },
            "HairFringe": {
                "color_dark": [0.022, 0.018, 0.016],
                "color_mid": [0.048, 0.040, 0.035],
                "silver_scale": 0.0,
                "opacity_scale": 0.96,
                "alpha_gamma": 0.88,
                "spec_intensity_primary": 0.065,
                "spec_intensity_secondary": 0.085,
                "rim_scatter": 0.028,
            },
            "Eyebrows": {
                "color_dark": [0.020, 0.017, 0.015],
                "color_mid": [0.044, 0.036, 0.030],
                "silver_scale": 0.0,
                "opacity_scale": 1.14,
                "alpha_gamma": 0.82,
                "spec_intensity_primary": 0.048,
                "spec_intensity_secondary": 0.062,
                "rim_scatter": 0.015,
            },
            "Eyelashes": {
                "color_dark": [0.015, 0.013, 0.012],
                "color_mid": [0.030, 0.025, 0.022],
                "silver_scale": 0.0,
                "opacity_scale": 1.24,
                "alpha_gamma": 0.78,
                "spec_intensity_primary": 0.040,
                "spec_intensity_secondary": 0.048,
                "rim_scatter": 0.010,
            },
        },
    }
    out_p = tex_dir / "ultra_config.json"
    out_p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"[UltraConfig] Wrote {out_p}")


# ---------------------------------------------------------------------------
# 7. Strict GLB Verification + Cycles Studio QA Render Suite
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
            arr = np.frombuffer(bin_blob, dtype=dt, count=cnt * nc, offset=off).reshape(cnt, nc)
        else:
            arr = np.empty((cnt, nc), dtype=dt)
            for r in range(cnt):
                arr[r] = np.frombuffer(bin_blob, dtype=dt, count=nc, offset=off + r * stride)
        return arr

    nodes = doc["nodes"]
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    joint_names = [j["name"] for j in joints]
    if set(joint_names) != set(fit.order) or len(joints) != 53:
        raise ValueError(f"Expected 53 game_engine bones, got {len(joints)}")
    for j in joints:
        if np.linalg.norm(j.get("rotation", [0, 0, 0, 1])[:3]) > 0.0005:
            raise ValueError(f"Non-identity rest bone rotation: {j['name']}")

    meshes = {n["name"]: doc["meshes"][n["mesh"]] for n in nodes if "mesh" in n}
    expected_meshes = {
        "Body", "Eyes", "EyeWetness",
        "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes",
        "Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work",
        "Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual",
        "Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym",
        "Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep",
        "Outfit_Shower",
        "Outfit_Underwear", "Outfit_Toilet_PantsDown",
    }
    if set(meshes.keys()) != expected_meshes:
        raise ValueError(f"Mesh mismatch! Missing={expected_meshes - set(meshes.keys())}, Extra={set(meshes.keys()) - expected_meshes}")

    tri_map = {}
    for nm, m in sorted(meshes.items()):
        prim = m["primitives"][0]
        tris = doc["accessors"][prim["indices"]]["count"] // 3
        tri_map[nm] = tris
        attrs = sorted(prim["attributes"].keys())
        morphs = m.get("extras", {}).get("targetNames", [])
        print(f"  [GLB Mesh] {nm:24s}: {tris:6d} tris | attrs={attrs} | morphs={morphs}")

    for hnm in ("ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"):
        if "COLOR_0" not in meshes[hnm]["primitives"][0]["attributes"]:
            raise ValueError(f"Missing COLOR_0 on {hnm}!")

    if meshes["Body"].get("extras", {}).get("targetNames") != ["eyes_closed", "smile_warm"]:
        raise ValueError("Missing Body blendshapes!")
    if meshes["Eyelashes"].get("extras", {}).get("targetNames") != ["eyes_closed"]:
        raise ValueError("Missing Eyelashes eyes_closed blendshape!")
    if meshes["EyeWetness"].get("extras", {}).get("targetNames") != ["eyes_closed"]:
        raise ValueError("Missing EyeWetness eyes_closed blendshape!")

    # Strict Binary GLB Skin-Weight & Bounds Audit on lower-body garments + Toilet PantsDown!
    pel_y = float(fit.bones["pelvis"][1])
    lower_meshes = [
        "Outfit_Work_Bottom", "Outfit_Casual_Bottom", "Outfit_Gym_Bottom", "Outfit_Sleep_Bottom",
        "Outfit_Shoes_Work", "Outfit_Shoes_Casual", "Outfit_Shoes_Gym", "Outfit_Shoes_Sleep",
        "Outfit_Shower", "Outfit_Underwear", "Outfit_Toilet_PantsDown",
    ]
    for lnm in lower_meshes:
        prim = meshes[lnm]["primitives"][0]
        pos = read_accessor(prim["attributes"]["POSITION"])
        j_idx = read_accessor(prim["attributes"]["JOINTS_0"])
        w_val = read_accessor(prim["attributes"]["WEIGHTS_0"])
        used_bones = set()
        bad_arm_verts = 0
        for vi in range(len(pos)):
            for k in range(4):
                if w_val[vi, k] > 1e-4:
                    bn = joint_names[int(j_idx[vi, k])]
                    used_bones.add(bn)
                    if is_upper_limb_bone(bn):
                        bad_arm_verts += 1
        if bad_arm_verts > 0:
            raise ValueError(f"Skin-weight leak! {lnm} has {bad_arm_verts} arm/hand/clavicle weighted verts: {sorted(used_bones)}")
        if lnm == "Outfit_Toilet_PantsDown":
            if not used_bones.issubset({"calf_l", "calf_r"}):
                raise ValueError(f"Outfit_Toilet_PantsDown must ONLY bind to calf_l/calf_r, got {sorted(used_bones)}")
            ymin, ymax = float(pos[:, 1].min()), float(pos[:, 1].max())
            print(f"  [Audit PantsDown] y=[{ymin:.4f}..{ymax:.4f}] m | bones={sorted(used_bones)}")
            if ymin < 0.105 or ymax > 0.395:
                raise ValueError(f"Outfit_Toilet_PantsDown out of [0.11, 0.39] m range: [{ymin:.4f}, {ymax:.4f}]")
        else:
            print(f"  [Audit Lower] {lnm:24s}: 0 upper-limb leaks | bones={sorted(used_bones)}")

    core_tris = sum(tri_map[k] for k in ("Body", "Eyes", "EyeWetness", "ScalpUnderCap", "HairCore", "HairFringe", "Eyebrows", "Eyelashes"))
    outfit_sets = {
        "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
        "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
        "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
        "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
        "shower": ["Outfit_Shower"],
        "underwear": ["Outfit_Underwear"],
        "mid_change": ["Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work", "Outfit_Underwear"],
        "toilet": ["Outfit_Work_Top", "Outfit_Underwear", "Outfit_Toilet_PantsDown", "Outfit_Shoes_Work"],
        "sleep_w_und": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep", "Outfit_Underwear"],
    }
    active_budgets = {}
    for oname, onodes in outfit_sets.items():
        atris = core_tris + sum(tri_map[n] for n in onodes)
        active_budgets[oname] = atris
        print(f"  [Active Budget] {oname:12s}: {atris:6d} tris (<= 48,000)")
        if atris > 48000:
            raise ValueError(f"Active triangle budget exceeded for {oname}: {atris} > 48,000!")

    mb = glb_path.stat().st_size / (1024.0 * 1024.0)
    clips = sorted(a["name"] for a in doc.get("animations", []))
    print(f"[GLB VERIFIED OK] {glb_path.name}: {mb:.2f} MB (<= 13.5 MB) | 53 joints | 23 meshes | clips={clips} | core={core_tris} tris | max_active={max(active_budgets.values())} tris")
    if mb > 13.5:
        raise ValueError(f"GLB size exceeded 13.5 MB: {mb:.2f} MB!")
    return {"mb": round(mb, 2), "tri_map": tri_map, "core_tris": core_tris, "active_budgets": active_budgets, "clips": clips}


def _apply_cycles_qa_preview_shaders(tex_dir: Path):
    """
    Swap hair/scalp/body materials ONLY AFTER GLB EXPORT to accurate Cycles studio shaders
    matching Godot's skin_face.gdshader + hair_marschner_core/fringe.gdshader + scalp_cap.gdshader!
    """
    # 1. HairCore, HairFringe, Eyebrows, Eyelashes: true deep jet-black coiled hair with alpha + normal + AO!
    img_a = bpy.data.images.load(str(tex_dir / "hair_atlas_alpha.png"), check_existing=True)
    img_a.colorspace_settings.name = "Non-Color"
    img_n = bpy.data.images.load(str(tex_dir / "hair_atlas_normal.png"), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"
    img_ao = bpy.data.images.load(str(tex_dir / "hair_atlas_ao.png"), check_existing=True)
    img_ao.colorspace_settings.name = "Non-Color"

    for nm, col_rgb, rgh in (
        ("HairCore", (0.010, 0.009, 0.008, 1.0), 0.76),
        ("HairFringe", (0.011, 0.010, 0.009, 1.0), 0.78),
        ("Eyebrows", (0.010, 0.009, 0.008, 1.0), 0.74),
        ("Eyelashes", (0.008, 0.007, 0.007, 1.0), 0.66),
    ):
        obj = bpy.data.objects.get(nm)
        if obj is None:
            continue
        mat = bpy.data.materials.new(f"QA_{nm}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = rgh
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_a
        tex_ao = nt.nodes.new("ShaderNodeTexImage")
        tex_ao.image = img_ao
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"

        mul_a = nt.nodes.new("ShaderNodeMath")
        mul_a.operation = "MULTIPLY"
        nt.links.new(tex_a.outputs["Color"], mul_a.inputs[0])
        nt.links.new(vcol.outputs["Alpha"], mul_a.inputs[1])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 0.85
        mix_c.inputs["A"].default_value = col_rgb
        nt.links.new(tex_ao.outputs["Color"], mix_c.inputs["B"])

        nrm_n = nt.nodes.new("ShaderNodeNormalMap")
        nrm_n.inputs["Strength"].default_value = 0.85
        nt.links.new(tex_n.outputs["Color"], nrm_n.inputs["Color"])
        nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
        if nm != "HairCore":
            nt.links.new(mul_a.outputs["Value"], bsdf.inputs["Alpha"])
        nt.links.new(nrm_n.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)

    # 2. ScalpUnderCap: dark fade root shadow driven by vertex alpha!
    sc = bpy.data.objects.get("ScalpUnderCap")
    if sc is not None:
        mat = bpy.data.materials.new("QA_Scalp")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.018, 0.015, 0.013, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.92
        bsdf.inputs["Specular IOR Level"].default_value = 0.05
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Color"
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 0.92
        nt.links.new(vcol.outputs["Alpha"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Alpha"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        sc.data.materials.clear()
        sc.data.materials.append(mat)

    # 3. Body: add subtle physically calibrated warm mahogany SSS in Cycles preview!
    body = bpy.data.objects.get("Body")
    if body is not None and body.data.materials:
        bsdf = next((n for n in body.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.14
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = (0.65, 0.24, 0.10)
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.008


def render_qa_plates(fit: KwameFit, qa_dir: Path, tex_dir: Path):
    """Render high-res Portrait Plate (Front + 3/4 + Side Fade) & 5-Outfit Full-Body Contact Sheets!"""
    qa_dir.mkdir(parents=True, exist_ok=True)
    _apply_cycles_qa_preview_shaders(tex_dir)

    # Rest pose (clean A-pose or subtle idle standing frame 1) for visual inspection
    fit.arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 36
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Warm neutral studio lighting (calibrated for melanin-rich skin photography: warm key + soft rim!)
    world = bpy.data.worlds.new("QAStudioWorld")
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
        bg.inputs["Strength"].default_value = 0.65
    scene.world = world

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

    # Blender Z-up, character faces +Y!
    add_area_light("QA_Key", (1.35, 2.20, 2.30), (0.0, 0.0, 1.35), 260.0, 1.4, (1.0, 0.95, 0.89))
    add_area_light("QA_Fill", (-1.85, 1.85, 1.60), (0.0, 0.0, 1.25), 95.0, 2.0, (0.86, 0.93, 1.0))
    add_area_light("QA_Rim", (-0.85, -1.90, 2.25), (0.0, 0.0, 1.45), 145.0, 1.2, (1.0, 0.92, 0.84))
    add_area_light("QA_BackFill", (1.20, -2.10, 1.55), (0.0, 0.0, 1.10), 110.0, 1.8, (0.94, 0.96, 1.0))

    # Ground plane
    floor_m = bpy.data.meshes.new("QAFloor")
    floor_m.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    floor_o = bpy.data.objects.new("QAFloor", floor_m)
    scene.collection.objects.link(floor_o)
    fmat = P.make_pbr_material("Mat_QAFloor", base_color=(0.18, 0.19, 0.21, 1.0), roughness=0.82)
    floor_m.materials.append(fmat)

    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = 85.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    def aim_cam(loc, target, lens=85.0):
        cam_d.lens = lens
        cam_o.location = Vector(loc)
        cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    outfit_groups = {
        "mid_change": ["Outfit_Casual_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work", "Outfit_Underwear"],
        "underwear": ["Outfit_Underwear"],
        "toilet_pants_down": ["Outfit_Underwear", "Outfit_Toilet_PantsDown"],
        "work": ["Outfit_Work_Top", "Outfit_Work_Bottom", "Outfit_Shoes_Work"],
        "casual": ["Outfit_Casual_Top", "Outfit_Casual_Bottom", "Outfit_Shoes_Casual"],
        "gym": ["Outfit_Gym_Top", "Outfit_Gym_Bottom", "Outfit_Shoes_Gym"],
        "sleep": ["Outfit_Sleep_Top", "Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"],
        "shower": ["Outfit_Shower"],
    }
    all_outfit_names = sorted({n for ns in outfit_groups.values() for n in ns})

    def set_outfit(key):
        keep = set(outfit_groups[key])
        for nm in all_outfit_names:
            o = bpy.data.objects.get(nm)
            if o is not None:
                o.hide_render = (nm not in keep)

    def render_tile(path, w, h, loc, target, lens=85.0, samples=32):
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.cycles.samples = samples
        aim_cam(loc, target, lens)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(path), check_existing=False)
        arr = P.read_blender_image_top_down(im)[:, :, :3].copy()
        bpy.data.images.remove(im)
        return arr

    # 1. Mandatory 4-Panel Modesty & Split-Garment QA Contact Sheet (Front + Back)!
    #    (1) Mid-change (Casual_Top + Work_Bottom + Shoes_Work + Underwear)
    #    (2) Outfit_Underwear (bare athletic torso + boxer-briefs)
    #    (3) Outfit_Underwear + Outfit_Toilet_PantsDown (gathered ankle trousers!)
    #    (4) Work full-body (Work_Top + Work_Bottom + Shoes_Work)
    front_4 = []
    back_4 = []
    for key in ("mid_change", "underwear", "toilet_pants_down", "work"):
        set_outfit(key)
        ft = render_tile(qa_dir / f"_tmp_f_{key}.png", 480, 760, (0.45, 3.65, 1.05), (0.0, 0.0, 0.94), lens=55.0, samples=34)
        bt = render_tile(qa_dir / f"_tmp_b_{key}.png", 480, 760, (-0.55, -3.60, 1.05), (0.0, 0.0, 0.94), lens=55.0, samples=28)
        front_4.append(ft)
        back_4.append(bt)

    P2.save_png_td(qa_dir / "kwame_modesty_and_split_qa.png", np.concatenate(front_4, axis=1), is_data=False)
    P2.save_png_td(qa_dir / "kwame_modesty_and_split_back_qa.png", np.concatenate(back_4, axis=1), is_data=False)
    print(f"[QA Render] Saved {qa_dir / 'kwame_modesty_and_split_qa.png'} & back (1920x760)")

    # 2. Close-Up Verification Plate (Boxer-briefs Front/Back + Gathered Ankle Trousers Front/3-4)
    set_outfit("underwear")
    cu_uf = render_tile(qa_dir / "_tmp_cu_uf.png", 480, 560, (0.28, 1.55, 0.98), (0.0, 0.0, 0.94), lens=65.0, samples=36)
    cu_ub = render_tile(qa_dir / "_tmp_cu_ub.png", 480, 560, (-0.28, -1.55, 0.98), (0.0, 0.0, 0.94), lens=65.0, samples=32)
    set_outfit("toilet_pants_down")
    cu_pf = render_tile(qa_dir / "_tmp_cu_pf.png", 480, 560, (0.22, 1.45, 0.34), (0.0, 0.0, 0.24), lens=65.0, samples=36)
    cu_p34 = render_tile(qa_dir / "_tmp_cu_p34.png", 480, 560, (0.85, 1.15, 0.42), (0.0, 0.0, 0.24), lens=65.0, samples=36)
    P2.save_png_td(qa_dir / "kwame_modesty_closeup_qa.png", np.concatenate([cu_uf, cu_ub, cu_pf, cu_p34], axis=1), is_data=False)
    print(f"[QA Render] Saved {qa_dir / 'kwame_modesty_closeup_qa.png'} (1920x560)")

    for tmp in qa_dir.glob("_tmp_*.png"):
        tmp.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# 8. Master Entrypoint
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebake-atlas", action="store_true")
    parser.add_argument("--skip-qa", action="store_true")
    parser.add_argument("--qa-dir", type=str, default=str(DEFAULT_QA_DIR))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    t0 = time.time()
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    qa_dir = Path(args.qa_dir)
    qa_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Ensure Cycles 2048x1024 Tight-Coiled Hair Atlas
    ensure_kwame_coiled_hair_atlas(TEX_DIR, force_rebake=args.rebake_atlas)

    # Step 2: Clean Factory Scene + Mixamo Files + AmbientCG Scans
    mix_files = S3.mixamo_files()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scans = load_pbr_scans()

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        # Step 3: Anatomy, Rig & Mixamo Motion Retargeting
        fit = KwameFit(assets)
        motion = S3.sample_motion(mix_files, fit)

        # Full anatomical Body mesh (unculled torso/arms/legs/feet for all 5 outfits!)
        # CRITICAL: Blender 5.3 initializes new shape keys with value=1.0 -> MUST reset all to 0.0 before baking/export!
        body_obj, _ = P.create_blender_mesh_obj(
            "Body", fit.skin, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)],
            ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body,
        )
        body_obj.active_shape_key_index = 0
        for kb in body_obj.data.shape_keys.key_blocks:
            kb.value = 0.0
        S3.triangulate(body_obj)

        # Step 4: Eyes + EyeWetness
        eyes_obj, _wet_obj = build_kwame_eyes(fit)

        # Step 5: Body Cycles AO (ONLY [Body, Eyes] occluders -> ZERO ghost clothing shadows on bare Shower torso!)
        print("[Cycles Bake] Baking Body 2K AO & High-to-Low Sculpted Normal...")
        ao_body_1k = P.bake_cycles_ao(body_obj, [body_obj, eyes_obj], size=1024, samples=48, fixed_samples=True)
        ao_body_2k = P.resize_bilinear(ao_body_1k, 2048, 2048)
        nrm_body_2k = P.bake_cycles_high_to_low_normal(
            body_obj, make_kwame_body_sculpt_fn(fit), size=2048,
            subsurf_levels=2, cage_extrusion=0.004,
        )
        bake_kwame_skin_maps(fit, body_obj, ao_body_2k, nrm_body_2k)

        # Step 6: BVH-Conformed 5-Layer Sharp Short Tapered Fade Groom
        build_kwame_hair_groom(body_obj, fit.arm, TEX_DIR)

        # Step 7: Build ALL 5 Swappable Rigged Outfits + 4 Footwear Pairs
        outfits = build_all_5_outfits(fit, scans)

        # Step 8: Clean Per-Garment Cycles AO + High-to-Low Normal Baking (ZERO cross-garment shadow bleed!)
        # Tops bake against [Body, Top]; Bottoms bake against [Body, Bottom, Shoes] so mid-change mixes stay 100% clean!
        outfit_occluder_groups = [
            ("Outfit_Work_Top", ["Outfit_Work_Top"]),
            ("Outfit_Work_Bottom", ["Outfit_Work_Bottom", "Outfit_Shoes_Work"]),
            ("Outfit_Shoes_Work", ["Outfit_Work_Bottom", "Outfit_Shoes_Work"]),
            ("Outfit_Casual_Top", ["Outfit_Casual_Top"]),
            ("Outfit_Casual_Bottom", ["Outfit_Casual_Bottom", "Outfit_Shoes_Casual"]),
            ("Outfit_Shoes_Casual", ["Outfit_Casual_Bottom", "Outfit_Shoes_Casual"]),
            ("Outfit_Gym_Top", ["Outfit_Gym_Top"]),
            ("Outfit_Gym_Bottom", ["Outfit_Gym_Bottom", "Outfit_Shoes_Gym"]),
            ("Outfit_Shoes_Gym", ["Outfit_Gym_Bottom", "Outfit_Shoes_Gym"]),
            ("Outfit_Sleep_Top", ["Outfit_Sleep_Top"]),
            ("Outfit_Sleep_Bottom", ["Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"]),
            ("Outfit_Shoes_Sleep", ["Outfit_Sleep_Bottom", "Outfit_Shoes_Sleep"]),
            ("Outfit_Shower", ["Outfit_Shower"]),
            ("Outfit_Underwear", ["Outfit_Underwear"]),
            ("Outfit_Toilet_PantsDown", ["Outfit_Toilet_PantsDown"]),
        ]
        for oname, group_names in outfit_occluder_groups:
            g = outfits[oname]
            occs = [body_obj] + [outfits[gn].obj for gn in group_names]
            ao_c = P.bake_cycles_ao(g.obj, occs, size=1024, samples=32, fixed_samples=True)
            nrm_c = P.bake_cycles_high_to_low_normal(
                g.obj, make_cloth_sculpt_fn(fit, oname), size=1024,
                subsurf_levels=1, cage_extrusion=0.004,
            )
            pos_c = None
            if g.extra_paint_fn is not None:
                pos_c, _ = P2.bake_world_pos_and_normal(g.obj, size=1024)
            g.paint_pbr(ao_c, baked_nrm_1k=nrm_c, pos_1k=pos_c)

    # Step 9: Attach Full-Body Mixamo Animations (exact 0.000 mm sole grounding!)
    class _SoleProxy:
        def __init__(self, pts, bindings, weights):
            self.vertices = pts
            self.bindings = bindings
            self.weights = weights

    # Measure bare foot + boot sole combined lowest contact for exact 0.000 mm grounding!
    foot_ids = [i for i in sorted(fit.body) if fit.skin[i, 1] < 0.06]
    sole_pts = fit.skin[foot_ids]
    sole_w = [fit.weights[i] for i in foot_ids]
    sole_bind = ["foot_l" if p[0] < 0.0 else "foot_r" for p in sole_pts]
    S3.animate(fit, _SoleProxy(sole_pts, sole_bind, sole_w), motion)

    # Step 10: Export Unified kwame_mensah.glb (ALL 17 meshes visible, skinned, & neutral morph weights=0.0!)
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.hide_viewport = False
            o.hide_render = False
            if o.data.shape_keys is not None:
                o.active_shape_key_index = 0
                for kb in o.data.shape_keys.key_blocks:
                    kb.value = 0.0
    fit.arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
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
    stats = verify_kwame_glb(OUT_GLB, fit)
    write_ultra_config(TEX_DIR)

    # Step 11: Render Mandatory High-Res Visual QA Plates!
    if not args.skip_qa:
        render_qa_plates(fit, qa_dir, TEX_DIR)

    print(f"\n[KWAME BUILD COMPLETE] {time.time() - t0:.1f}s -> {OUT_GLB} ({stats['mb']} MB)")


if __name__ == "__main__":
    main()
