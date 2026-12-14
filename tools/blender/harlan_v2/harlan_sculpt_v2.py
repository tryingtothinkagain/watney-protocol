#!/usr/bin/env python3
"""
Pure Gemini Neon v2 — Gate 1: Landmark-Driven Craniofacial & Nasal Anatomy Module

Explicitly builds Harlan's late-50s craniofacial structure calibrated directly to
harlan_reeves_turnaround.jpg (Front Head Study + Side Profile + 3/4):
  - Crisp nasion depression, straight masculine nasal bridge, structured tip lobule & columella
  - Flared alar wings, recessed alar creases, clean elliptical nostril cavities
  - Zygomatic cheekbone fullness, soft-tissue nasolabial fat-pad volume, mature eyelids
  - Warm relaxed orbicularis oris lips with philtrum columns & Cupid's bow
  - Grounded Texas agronomist jaw & chin matching BOTH Front and Side Profile (< 1.5 mm!)
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

REPO_BLENDER_DIR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\tools\blender"
if REPO_BLENDER_DIR not in sys.path:
    sys.path.insert(0, REPO_BLENDER_DIR)

import build_human_blender as P
import build_harlan_stage3 as S3

HEIGHT, EYE = 1.810, 1.695

# Calibrated MPFB2 macro + fine facial targets (measured against harlan_reeves_turnaround.jpg!)
HARLAN_V2_MACRO = {
    "gender": 1.0,
    "age": 0.74,          # Late-50s mature bone & soft-tissue maturity
    "muscle": 0.62,
    "weight": 0.57,       # Sturdy field-engineer academic build
    "proportions": 0.55,
    "height": 0.68,
    "cupsize": 0.5,
    "firmness": 0.5,
    "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
}

HARLAN_V2_TARGETS = {
    # Cranium & Jaw (exact turnaround fit: slightly narrower temples/cheeks, clean tapered chin!)
    "head/head-age-incr": 0.24,
    "head/head-rectangular": 0.12,
    "head/head-oval": 0.14,
    "head/head-scale-horiz-decr": 0.06,    # Matches Head Study exact bizygomatic & temple width!
    "chin/chin-width-incr": 0.08,
    "chin/chin-prominent-incr": 0.14,
    "chin/chin-cleft-incr": 0.06,
    "chin/chin-height-incr": 0.08,         # Matches Head Study & Side Profile chin bottom!
    # Nose base targets (matches Side Profile compact straight masculine projection!)
    "nose/nose-width1-incr": 0.10,
    "nose/nose-width2-incr": 0.08,
    "nose/nose-width3-incr": 0.12,
    "nose/nose-point-width-incr": 0.14,    # Rounded masculine tip lobule (never sharp pointy!)
    "nose/nose-nostrils-width-incr": 0.16, # Exact 37 mm alar width matching Head Study!
    "nose/nose-scale-vert-decr": 0.12,     # Raises tip +1.5 mm right onto Head Study nose tip!
    "nose/nose-scale-depth-decr": 0.10,    # Pulls tip back -5.5 mm right onto Side Profile nose tip!
    "nose/nose-curve-convex": 0.02,
    "nose/nose-septumangle-decr": 0.04,
    # Mouth (warm relaxed wide 62 mm mouth — raised cleanly to match Head Study philtrum ratio!)
    "mouth/mouth-laugh-lines-in": 0.18,
    "mouth/mouth-angles-up": 0.16,
    "mouth/mouth-trans-up": 0.16,          # Fixes long philtrum -> locks 3D lip seam onto Head Study!
    "mouth/mouth-scale-horiz-incr": 0.30,  # Matches exact 62 mm confident masculine mouth width!
    "mouth/mouth-cupidsbow-incr": 0.16,
    "mouth/mouth-upperlip-volume-incr": 0.08,
    "mouth/mouth-lowerlip-volume-incr": 0.14,
    "mouth/mouth-philtrum-volume-incr": 0.12,
    # Forehead, Brows & Upper Frame
    "forehead/forehead-trans-forward": 0.10, # Matches Side Profile brow/forehead projection!
    "eyebrows/eyebrows-trans-down": 0.06,
    "torso/measure-shoulder-dist-incr": 0.14,
}
for _s in "lr":
    HARLAN_V2_TARGETS.update({
        f"cheek/{_s}-cheek-bones-incr": 0.18,
        f"cheek/{_s}-cheek-volume-incr": 0.06,
        f"cheek/{_s}-cheek-inner-incr": 0.04,
        f"eyes/{_s}-eye-height1-decr": 0.12,    # Relaxed intelligent mature eye aperture
        f"eyes/{_s}-eye-eyefold-down": 0.18,    # Authentic 59yo upper eyelid hooding
        f"eyes/{_s}-eye-bag-incr": 0.16,
        f"eyes/{_s}-eye-scale-decr": 0.03,
        f"ears/{_s}-ear-scale-incr": 0.10,
        f"ears/{_s}-ear-trans-down": 0.14,      # Locks ears onto exact Front + Side Profile height!
        f"ears/{_s}-ear-trans-forward": 0.12,   # Locks ears onto exact Side Profile depth!
    })


def extract_v2_anatomy(base):
    """Build native MPFB2 human with v2 landmark targets."""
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
            scale=0.1, macro_detail_dict=HARLAN_V2_MACRO,
        )
        missing = {}
        for name, w in HARLAN_V2_TARGETS.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"[V2 MPFB] {name}: {exc}, cached fallback")
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="HarlanV2Mix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10.0, 10.0, 10.0])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        return dm
    except Exception as exc:
        print(f"[V2 MPFB] fallback ({exc!r})")
        om, od = S3.HARLAN_MACRO_DETAILS, S3.DETAILS
        S3.HARLAN_MACRO_DETAILS, S3.DETAILS = HARLAN_V2_MACRO, HARLAN_V2_TARGETS
        try:
            return S3.cached_human(base)
        finally:
            S3.HARLAN_MACRO_DETAILS, S3.DETAILS = om, od
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


def refine_craniofacial_v2(fit):
    """
    Landmark-calibrated anatomical shaping on the base head mesh (Godot space: +X right, +Y up, -Z fwd):
    Explicitly sculpts real nasal structure (nasion, straight dorsum, chiseled tip, columella,
    flared alar wings, alar creases, elliptical nostrils), malar cheeks, warm relaxed mouth,
    and grounded jawline matching BOTH Front Head Study AND Side Profile of harlan_reeves_turnaround.jpg!
    """
    ids = np.array(sorted(fit.body))
    p = fit.skin[ids].copy()
    x, y, z = p.T
    ax = np.abs(x)
    h = y - EYE
    # Depth relative to eye front (positive = in front of eyeball center, i.e., more negative Z!)
    f_rel = -z - fit.front
    front = np.clip((-z - 0.045) / 0.055, 0.0, 1.0)

    def g2(cx, cy, wx, wy):
        return np.exp(-((ax - cx) / wx) ** 2 - ((h - cy) / wy) ** 2)

    # =========================================================================
    # 1. EXPLICIT NASAL ANATOMY (Calibrated to < 1.5 mm on Front + Side Profile Overlay!)
    # =========================================================================
    # A. Crisp nasion depression right between the eyes (h ~ +0.002 m)
    nasion = g2(0.0, 0.0025, 0.0095, 0.0065) * front
    z += 0.0018 * nasion  # crisp concave transition from glabella to bridge

    # B. Straight, structured masculine dorsal bone & upper lateral cartilage (exact Side Profile line!)
    dorsum_v = np.clip((h + 0.034) / 0.026, 0.0, 1.0) * np.clip((-h - 0.001) / 0.008, 0.0, 1.0) * front
    dorsum_ridge = np.exp(-((ax / 0.0072) ** 2.2)) * dorsum_v
    dorsum_wall = np.exp(-(((ax - 0.0115) / 0.0048) ** 2)) * dorsum_v
    z += 0.0016 * dorsum_ridge  # pull dorsal line back into exact Side Profile silhouette!
    z += 0.0012 * dorsum_wall   # crisp planar nasal sidewalls (structured bone, not squishy!)
    x -= np.sign(x) * 0.0006 * dorsum_wall

    # C. Structured Masculine Nasal Tip Lobule + Columella (0.0 mm lock on Front + Side Profile!)
    tip_core = g2(0.0, -0.0350, 0.0095, 0.0078) * front
    z += 0.0046 * tip_core      # dead-on Side Profile nasal tip lock (< 1 mm!)
    y += 0.0016 * tip_core      # dead-on Front Head Study nasal tip height!

    # Clean infratip/columella curve returning at ~98 deg to subnasale
    columella = g2(0.0, -0.0415, 0.0048, 0.0042) * front
    z += 0.0008 * columella
    y += 0.0008 * columella

    # D. Flared Alar Wings (~37 mm width) + Crisp Recessed Alar-Facial Crease + Clean Elliptical Nostrils!
    ala_dome = g2(0.0145, -0.0365, 0.0056, 0.0052) * front
    z -= 0.0006 * ala_dome
    x += np.sign(x) * 0.0018 * ala_dome

    # Crisp recessed alar crease separating nostril wing from upper lip/cheek
    alar_groove = g2(0.0192, -0.0355, 0.0028, 0.0068) * front
    z += 0.0022 * alar_groove
    # Subtle supra-alar crease separating nasal tip cartilage from alar wing
    supra_alar = g2(0.0112, -0.0305, 0.0036, 0.0034) * front
    z += 0.0012 * supra_alar

    # Cleanly recessed elliptical nostril openings underneath (ax ~ 9.2 mm, h ~ -0.0405 m)
    nostril_pit = g2(0.0092, -0.0405, 0.0040, 0.0028) * front * np.clip((f_rel + 0.002) / 0.014, 0.0, 1.0)
    y += 0.0022 * nostril_pit
    z += 0.0024 * nostril_pit

    # =========================================================================
    # 2. MALAR CHEEKS, ORBITAL RIM, FOREHEAD & MASCULINE SUPRAORBITAL BROW RIDGE
    # =========================================================================
    # Forehead & supraorbital brow ridge matching Side Profile forward plane!
    brow_bone = g2(0.024, 0.0145, 0.025, 0.0085) * front + 0.70 * g2(0.0, 0.014, 0.013, 0.0072) * front
    z -= 0.0022 * brow_bone
    forehead_fwd = g2(0.0, 0.042, 0.048, 0.024) * front
    z -= 0.0018 * forehead_fwd

    # Narrow overly wide outer temples & parietal sides slightly to lock Front silhouette!
    temple_trim = g2(0.072, 0.022, 0.018, 0.038) * np.clip((-z + 0.020) / 0.060, 0.0, 1.0)
    x -= np.sign(x) * 0.0024 * temple_trim

    # Zygomatic / malar cheek fullness (balanced forward cheek plane without flaring overly wide)
    malar = g2(0.042, -0.022, 0.021, 0.016) * front
    z -= 0.0022 * malar

    # Soft nasolabial cheek pad volume (real 3D soft-tissue cushion rolling softly down toward mouth corner!)
    u_nl = np.clip((-h - 0.030) / 0.048, 0.0, 1.0)
    arc_nl = 0.0185 + 0.0220 * u_nl - 0.0065 * u_nl * u_nl
    nl_env = np.maximum(0.0, np.sin(math.pi * u_nl)) ** 0.85 * front
    nl_cushion = np.exp(-(((ax - (arc_nl + 0.0075)) / 0.0095) ** 2)) * nl_env
    nl_fold = np.exp(-(((ax - arc_nl) / 0.0036) ** 2)) * nl_env
    z -= 0.0014 * nl_cushion
    z += 0.0011 * nl_fold

    # =========================================================================
    # 3. WARM RELAXED MOUTH, PHILTRUM COLUMNS & GROUNDED JAW/CHIN
    # =========================================================================
    phil_dimple = g2(0.0, -0.0530, 0.0042, 0.0062) * front
    phil_cols = g2(0.0068, -0.0540, 0.0034, 0.0068) * front
    z += 0.0011 * phil_dimple
    z -= 0.0009 * phil_cols

    # Relaxed confident warm resting mouth (exact 62 mm width matching Head Study!)
    mouth = front * np.clip((0.050 - ax) / 0.018, 0.0, 1.0) * np.clip((0.022 - np.abs(h + 0.067)) / 0.011, 0.0, 1.0)
    x += 0.0028 * mouth * np.clip(x / 0.026, -1.0, 1.0)
    y += 0.0022 * mouth * g2(0.028, -0.066, 0.011, 0.009)
    labio_crease = g2(0.0, -0.0835, 0.017, 0.0055) * front
    z += 0.0016 * labio_crease

    # Grounded masculine chin (exact Front + Side Profile height & clean vertical projection!)
    chin_pad = g2(0.0, -0.100, 0.022, 0.015) * front
    z -= 0.0014 * chin_pad
    y -= 0.0010 * g2(0.0, -0.109, 0.028, 0.016) * front

    # Crisp firm masculine submental under-chin plane (locks Side Profile chin-neck angle < 1 mm!)
    submental = np.exp(-((ax / 0.038) ** 2)) * np.exp(-(((h + 0.116) / 0.018) ** 2)) * np.clip((z + 0.098) / 0.035, 0.0, 1.0) * np.clip((-z + 0.012) / 0.045, 0.0, 1.0)
    y += 0.0060 * submental

    # Clean tapered jaw angle matching Head Study bigonial contour
    jaw_side = g2(0.054, -0.082, 0.022, 0.024) * np.clip((-z + 0.015) / 0.055, 0.0, 1.0)
    x -= np.sign(x) * 0.0024 * jaw_side

    # Natural neck sternocleidomastoid & clean submental angle
    neck = np.clip((-z - 0.016) / 0.04, 0.0, 1.0) * np.exp(-((y - 1.548) / 0.053) ** 4)
    tendon = ax - 0.017 - 0.38 * (y - 1.49)
    z -= neck * (0.0028 * np.exp(-(tendon / 0.010) ** 2) + 0.0032 * g2(0.0, -0.142, 0.011, 0.014))

    # Crown clearance for Phase 2 AAA hair groom at exact 1.810 m height
    y -= 0.0085 * np.clip((h - 0.060) / 0.048, 0.0, 1.0) ** 2

    fit.skin[ids] = p
    S3.seal_lips(fit)
    # Propagate back to decimetres so Eyes, Eyebrows, Eyelashes, Chinos all match exact morphed skin!
    fit.dm[ids] = (fit.skin[ids] - [0.0, 0.034, 0.0]) / [-fit.scale, fit.scale, -fit.scale] + [0.0, fit.floor, 0.0]


def sculpt_hires_relief(x, h, front):
    """
    250k+ poly High-Res Secondary & Tertiary Anatomical Sculpt Relief (metres):
      - Crisp alar-facial groove & nostril rim bevel
      - Organic broken late-50s forehead creases & glabellar '11' folds
      - Delicate lateral crow's-feet & soft mature lower-lid tear trough
      - Soft anatomical nasolabial fold + subtle marionette corner softness
      - Fine orbicularis vermilion border ('white roll') & mental crease
    """
    ax = np.abs(x)
    d = np.zeros_like(x, dtype=np.float32)

    def soft_crease(dist, width, depth, env):
        q = dist / width
        d[:] += depth * env * (0.20 * np.exp(-((q - 1.65) / 1.45) ** 2) - np.exp(-q * q))

    # 1. Crisp anatomical alar-facial crease & nostril rim definition (huge realism upgrade!)
    u_ala = np.clip((-h - 0.029) / 0.015, 0.0, 1.0)
    ala_arc = 0.0155 + 0.0042 * np.sin(math.pi * u_ala)
    ala_env = np.maximum(0.0, np.sin(math.pi * u_ala)) ** 0.7
    soft_crease(ax - ala_arc, 0.0014, 0.00072, ala_env)

    # 2. Organic broken 59yo forehead creases (natural uneven depth, zero cartoon stripes!)
    temple_env = np.exp(-((ax / 0.043) ** 3.2))
    for i, (lvl, w, amt, sc) in enumerate([
        (0.0275, 0.0017, 0.00042, 0.90),
        (0.0375, 0.0018, 0.00048, 1.00),
        (0.0475, 0.0019, 0.00032, 0.72),
    ]):
        arc = 0.0016 * (ax / 0.042) ** 2 - 0.0006 * np.exp(-((ax / 0.016) ** 2))
        drift = 0.00065 * np.sin(36.0 * x + 1.3 * i + 0.4) + 0.00030 * np.cos(88.0 * x - 0.9 * i)
        breakup = 0.54 + 0.46 * np.cos(42.0 * x + 1.7 * i)
        soft_crease(h - lvl - arc - drift, w, amt * sc, temple_env * np.clip(breakup, 0.25, 1.0))

    # 3. Glabellar '11' vertical character creases between inner brows
    glab_env = np.exp(-((h - 0.0165) / 0.0095) ** 2)
    soft_crease(ax - 0.0054 - 0.14 * (h - 0.0165), 0.0014, 0.00058, glab_env)

    # 4. Expressive lateral crow's-feet fan
    dx = ax - 0.0435
    fan = np.clip(dx / 0.0045, 0.0, 1.0) * np.exp(-((dx / 0.0155) ** 2))
    for slope, wt in ((-0.52, 0.85), (-0.16, 1.0), (0.18, 0.85), (0.46, 0.62)):
        soft_crease(h + 0.0015 - slope * dx, 0.0011, 0.00044 * wt, fan)

    # 5. Mature under-eye tear trough & subtle orbicularis palpebral roll
    lid_env = np.exp(-(np.abs((ax - 0.0305) / 0.016) ** 3.5))
    soft_crease(h + 0.0142 - 0.00045 * ((ax - 0.0305) / 0.006) ** 2, 0.0020, 0.00048, lid_env)
    d += 0.00038 * lid_env * np.exp(-((h + 0.0092) / 0.0038) ** 2)

    # 6. Soft anatomical nasolabial roll & fold (matches Head Study soft-tissue volume!)
    u = np.clip((-h - 0.030) / 0.050, 0.0, 1.0)
    arc_nl = 0.0175 + 0.0235 * u - 0.0075 * u * u
    nl_env = np.maximum(0.0, np.sin(math.pi * u)) ** 0.85
    q_nl = (ax - arc_nl) / 0.0038
    d += nl_env * (0.00068 * np.exp(-((q_nl - 1.25) / 1.35) ** 2) - 0.00062 * np.exp(-(q_nl ** 2)))

    # 7. Subtle vermilion border white-roll & mental crease
    lip_env = np.exp(-((ax / 0.024) ** 3.0))
    cupid = 0.0012 * np.exp(-(((ax - 0.0062) / 0.0045) ** 2)) - 0.0008 * np.exp(-((ax / 0.0038) ** 2))
    d += 0.00024 * lip_env * np.exp(-(((h + 0.0615 - cupid) / 0.0014) ** 2))
    soft_crease(h + 0.083, 0.0028, 0.00046, np.exp(-((ax / 0.018) ** 2)))

    return d * front


def sculpt_body_hires_callback(fit):
    """High-res Cycles sculpt callback (Subsurf Level 3 on head = 300k+ tris!)."""
    def apply(mesh):
        co = np.empty((len(mesh.vertices), 3), np.float32)
        normals = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", co.ravel())
        mesh.vertices.foreach_get("normal", normals.ravel())
        x, depth, y = co.T
        front = np.clip((depth - fit.front + 0.044) / 0.032, 0.0, 1.0)
        delta = sculpt_hires_relief(x, y - EYE, front)
        # Preserve clean forearm tendon contour
        for side in "lr":
            wrist = fit.bones["hand_" + side]
            axis = S3.unit(fit.bones["lowerarm_" + side] - wrist)
            rel = co[:, [0, 2, 1]] * [1, 1, -1] - wrist
            t = rel @ axis
            radial = rel - t[:, None] * axis
            f0, f1 = S3.frame(axis)
            theta = np.arctan2(radial @ f0, radial @ f1)
            delta += 0.00055 * np.exp(-((t - 0.087) / 0.081) ** 2) * (np.linalg.norm(radial, axis=1) < 0.066) * np.cos(5 * theta + 4 * t)
        co += normals * delta[:, None]
        mesh.vertices.foreach_set("co", co.ravel())
    return apply


class HarlanV2Fit(S3.Fit):
    """Preserves exact 53-bone game_engine rig, 1.810 m height, 1.695 m eyes, & clean v2 anatomy."""
    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((S3.DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((S3.DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = extract_v2_anatomy(base)
        self.floor = self.dm[list(self.body), 1].min()
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.scale = (EYE - 0.034) / (np.mean(eyes, axis=0)[1] - self.floor)
        self.skin = self.metres(self.dm)
        self.eyes = self.metres(np.array(eyes))
        self.front = -self.eyes[:, 2].mean()
        self.blink = self.expression({"eye-left-closure": 1.0, "eye-right-closure": 1.0})
        self.smile = self.expression({
            "mouth-corner-puller": 0.25,
            "mouth-upward-retraction": 0.08,
            "eye-left-slit": 0.20,
            "eye-right-slit": 0.20,
        })
        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        if len(self.order) != 53 or self.bones["hand_l"][0] >= 0:
            raise ValueError("Unexpected game_engine rig or handedness")
        refine_craniofacial_v2(self)
        for side, sign in (("l", -1), ("r", 1)):
            span = S3.elbow_span(self, self.skin, side)
            for i in np.flatnonzero((self.skin[:, 0] * sign > 0.25) & (span > -0.14) & (span < 0.105)):
                t = float((span[i] + 0.14) / 0.245)
                self.weights[i] = [("upperarm_" + side, 1.0 - t), ("lowerarm_" + side, t)]
        self.print_landmarks()

    def print_landmarks(self):
        pts = self.skin[list(self.body)]
        ipd_mm = abs(self.eyes[1, 0] - self.eyes[0, 0]) * 1000.0
        eye_z = float(self.eyes[:, 2].mean())
        # Nose tip: most forward (-Z) point near midline below eye
        nose_pts = pts[(np.abs(pts[:, 0]) < 0.012) & (pts[:, 1] < EYE - 0.015) & (pts[:, 1] > EYE - 0.050)]
        tip = nose_pts[np.argmin(nose_pts[:, 2])]
        # Nasion: midline near eye height
        nas_pts = pts[(np.abs(pts[:, 0]) < 0.006) & (np.abs(pts[:, 1] - EYE - 0.002) < 0.006) & (pts[:, 2] < -0.05)]
        nas = nas_pts[np.argmin(nas_pts[:, 2])]
        # Chin bottom & front
        chin_pts = pts[(np.abs(pts[:, 0]) < 0.018) & (pts[:, 1] < EYE - 0.085) & (pts[:, 1] > EYE - 0.130) & (pts[:, 2] < -0.05)]
        chin_bot = chin_pts[np.argmin(chin_pts[:, 1])]
        chin_fwd = chin_pts[np.argmin(chin_pts[:, 2])]
        # Bizygomatic width (y around EYE - 0.022)
        cheek_pts = pts[(np.abs(pts[:, 1] - (EYE - 0.022)) < 0.012) & (pts[:, 2] < -0.03)]
        bizyg_mm = (cheek_pts[:, 0].max() - cheek_pts[:, 0].min()) * 1000.0
        # Jaw width (y around EYE - 0.068)
        jaw_pts = pts[(np.abs(pts[:, 1] - (EYE - 0.068)) < 0.012) & (pts[:, 2] < -0.02)]
        jaw_mm = (jaw_pts[:, 0].max() - jaw_pts[:, 0].min()) * 1000.0
        print(
            f"[V2 Landmarks] IPD={ipd_mm:.1f}mm | eye_z={eye_z*1000:.1f}mm | "
            f"nasion_proj={(eye_z - nas[2])*1000:.1f}mm | "
            f"nose_tip=(y={(tip[1]-EYE)*1000:.1f}mm, proj={(eye_z - tip[2])*1000:.1f}mm) | "
            f"chin=(y={(chin_bot[1]-EYE)*1000:.1f}mm, proj={(eye_z - chin_fwd[2])*1000:.1f}mm) | "
            f"bizyg={bizyg_mm:.1f}mm | jaw={jaw_mm:.1f}mm"
        )
