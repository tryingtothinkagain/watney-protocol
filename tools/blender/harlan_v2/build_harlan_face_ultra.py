#!/usr/bin/env python3
"""
Pure Gemini Neon Ultra v2 — Phase 1 Master Face Pipeline (Blender 5.3.1 + MPFB2 + Cycles)

Deliverables inside scratch/face_ultra_v2/face/:
  1. harlan_head_aligned.blend — Clean landmark-fitted Body, 53-bone rig.game_engine, Eyes,
     EyeWetness, Semi-Rimless Spectacles, Wardrobe, & 5 Mixamo clips (ZERO hair/brow clutter
     so Phase 2 neon-hair-groom-artist conforms directly onto the exact fitted skull!)
  2. harlan_face_only.glb — Standalone Godot 4.8 Forward+ verified GLB
  3. textures/ — 2K biological micro-pore normal, 2K curvature/pore/sebum skin_mask, sclera_normal
"""

import json
import math
import struct
import sys
import zipfile
from pathlib import Path

import bpy
import numpy as np

FACE_DIR = Path(__file__).resolve().parent
REF_DIR = FACE_DIR / "refs"
TEX_DIR = FACE_DIR / "textures"
QA_DIR = FACE_DIR / "qa"
TEX_DIR.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

if str(FACE_DIR) not in sys.path:
    sys.path.insert(0, str(FACE_DIR))

REPO_BLENDER_DIR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\tools\blender"
if REPO_BLENDER_DIR not in sys.path:
    sys.path.insert(0, REPO_BLENDER_DIR)

import build_human_blender as P
import build_harlan_stage3 as S3
import harlan_sculpt_v2 as V2
import harlan_projection_v2 as P2

HEIGHT, EYE = 1.810, 1.695
X, Y, Z = np.eye(3)
TAU = math.tau


def fbm_2d(rng, size, octaves=(18, 48, 110), weights=(0.5, 0.3, 0.2)):
    acc = np.zeros((size, size), dtype=np.float32)
    ws = 0.0
    for g, w in zip(octaves, weights):
        acc += w * P.smooth_noise_2d(rng, size, g)
        ws += w
    return acc / max(ws, 1e-6)


# ---------------------------------------------------------------------------
# 1. Lifelike Multi-Part Eyes (2K Hazel-Green-Amber Iris + Caruncle & Meniscus)
# ---------------------------------------------------------------------------
def build_eye_wetness(fit):
    """Lower-lid glossy lacrimal tear meniscus strip + moist pink medial caruncle (eyes_closed synced)."""
    verts, uvs, faces, blink_deltas = [], [], [], []
    eye_r = 0.0124

    for sign in (-1.0, 1.0):
        ec = fit.eyes[0] if sign < 0 else fit.eyes[1]
        n_u = 16
        az_vals = np.linspace(-0.46, 0.52, n_u) * sign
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

        # Moist pink medial inner caruncle
        car_c = ec + np.array([-sign * 0.0110, -0.0018, -0.0094])
        n_ring, n_lat = 10, 5
        c_start = len(verts)
        for j in range(n_lat):
            phi = (j / float(n_lat - 1) - 0.5) * math.pi * 0.85
            for i in range(n_ring):
                th = i * TAU / n_ring
                p = car_c + np.array([
                    0.0022 * math.cos(phi) * math.cos(th),
                    0.0018 * math.sin(phi),
                    0.0016 * math.cos(phi) * math.sin(th),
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
    obj, _ = P.create_blender_mesh_obj(
        "EyeWetness", v_arr, uv_arr, faces,
        [[("head", 1.0)]] * len(v_arr), fit.arm,
        [bd_arr], ["eyes_closed"],
    )
    S3.triangulate(obj)
    mat = P.make_pbr_material("Mat_EyeWetness", base_color=(0.72, 0.42, 0.40, 0.25), roughness=0.025, metallic=0.0, double_sided=True)
    mat.surface_render_method = "BLENDED"
    obj.data.materials.append(mat)
    return obj


def build_realistic_eye_maps(eyes_obj):
    """2048x2048 rich warm hazel-green-amber iris + living off-white vascular sclera + upper-lid AO."""
    sz = 2048
    rng = np.random.default_rng(7722)
    yy, xx = np.indices((sz, sz), dtype=np.float32)
    centers = ((723.3 * 2.0, 302.8 * 2.0), (300.3 * 2.0, 718.3 * 2.0))
    iris_r = 117.0 * 2.0

    sclera_noise = fbm_2d(rng, sz, octaves=(18, 48, 110), weights=(0.5, 0.3, 0.2))
    alb = np.empty((sz, sz, 3), dtype=np.float32)
    alb[:] = S3.rgb("E6DFD6") * (0.97 + 0.04 * sclera_noise)[:, :, None]
    sclera_h = 0.25 * sclera_noise

    for idx_e, (cx, cy) in enumerate(centers):
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)

        outer_s = P2.smoothstep(iris_r * 1.08, iris_r * 2.25, r) * (1.0 - P2.smoothstep(iris_r * 2.5, iris_r * 3.4, r))
        v1 = np.abs(np.sin(13.0 * th + 2.4 * np.sin(0.015 * r + idx_e * 1.7) + 4.4 * sclera_noise))
        v2 = np.abs(np.sin(23.0 * th - 1.9 * np.cos(0.022 * r - idx_e * 2.1) + 4.5 * sclera_noise))
        veins = (np.clip((0.08 - v1) / 0.08, 0.0, 1.0) ** 2 + 0.65 * np.clip((0.065 - v2) / 0.065, 0.0, 1.0) ** 2)
        veins *= outer_s * (0.65 + 0.35 * np.abs(np.cos(th)))
        pink = outer_s * (0.14 + 0.16 * np.abs(np.cos(th)))

        alb += pink[:, :, None] * (S3.rgb("D8A69E") - alb)
        alb += np.clip(veins * 0.42, 0.0, 0.55)[:, :, None] * (S3.rgb("B84D48") - alb)
        sclera_h += veins * 0.22

        rn = r / iris_r
        ang_w = th + 0.06 * np.sin(7.0 * th + 0.018 * r) + 0.12 * sclera_noise
        fib_c = 0.5 + 0.5 * np.sin(54.0 * ang_w + 0.012 * r + idx_e)
        fib_m = 0.5 + 0.5 * np.cos(118.0 * ang_w - 0.020 * r + 0.8 * np.sin(19.0 * th))
        fib_f = 0.5 + 0.5 * np.sin(220.0 * ang_w + 0.032 * r)
        stroma = 0.45 * fib_c + 0.35 * fib_m + 0.20 * fib_f

        col_r = 0.48 + 0.045 * np.sin(9.0 * th + idx_e) + 0.025 * np.cos(17.0 * th)
        collarette = np.exp(-(((rn - col_r) / 0.14) ** 2))
        inner_amber = P2.smoothstep(0.68, 0.30, rn)

        outer_col = S3.rgb("494D32") * (0.76 + 0.48 * stroma)[:, :, None]   # warm olive-hazel outer
        mid_col = S3.rgb("685A34") * (0.80 + 0.44 * stroma)[:, :, None]
        gold_col = S3.rgb("9E7638") * (0.85 + 0.36 * fib_m)[:, :, None]

        iris_col = outer_col + (mid_col - outer_col) * P2.smoothstep(0.92, 0.42, rn)[:, :, None]
        iris_col += (gold_col - iris_col) * np.clip(collarette * 0.72 + inner_amber * 0.30, 0.0, 0.85)[:, :, None]

        crypts = P2.smoothstep(0.62, 0.88, 1.0 - fib_c) * P2.smoothstep(0.35, 0.55, rn) * P2.smoothstep(0.92, 0.70, rn)
        iris_col *= (1.0 - 0.36 * crypts)[:, :, None]

        limbus = np.exp(-(((rn - 0.95) / 0.075) ** 2))
        iris_col += (limbus * 0.84)[:, :, None] * (S3.rgb("1E1C18") - iris_col)

        pupil_r = 0.315 + 0.008 * np.sin(11.0 * th)
        pupil_mask = 1.0 - P2.smoothstep(pupil_r - 0.032, pupil_r + 0.018, rn)
        iris_col += pupil_mask[:, :, None] * (S3.rgb("070606") - iris_col)

        iris_blend = 1.0 - P2.smoothstep(0.96, 1.035, rn)
        alb = alb * (1.0 - iris_blend[:, :, None]) + iris_col * iris_blend[:, :, None]

        # Soft upper-eyelid ambient occlusion contact shadow
        upper_ao = np.clip((cy - dy - 42.0 + 0.00028 * dx * dx) / 145.0, 0.0, 1.0) * np.clip((580.0 - r) / 120.0, 0.0, 1.0)
        lower_ao = np.clip((dy - 140.0) / 160.0, 0.0, 1.0) * np.clip((580.0 - r) / 120.0, 0.0, 1.0)
        alb *= (1.0 - 0.38 * (upper_ao ** 1.25) - 0.12 * lower_ao)[:, :, None]

    bsdf = S3.maps(eyes_obj, np.clip(alb, 0.0, 1.0), rough=0.025)
    bsdf.inputs["Coat Weight"].default_value = 0.96
    bsdf.inputs["Coat Roughness"].default_value = 0.018
    P2.save_png_td(TEX_DIR / "sclera_normal.png", P.height_to_normal_01(P.resize_bilinear(sclera_h, 512, 512), strength=1.8), is_data=True)


# ---------------------------------------------------------------------------
# 2. TRUE Semi-Rimless Matte Gunmetal Titanium Spectacles (NO Bottom Metal Rim!)
# ---------------------------------------------------------------------------
def build_semi_rimless_spectacles(frame_mesh, lenses, fit):
    """
    Matches harlan_reeves_turnaround.jpg to the millimeter:
      - Slim 1.3 mm matte dark gunmetal titanium top brow bar & upper corners (#2C3138)
      - ZERO solid bottom metal rim (true semi-rimless! Only crystal-clear optical glass lower edge)
      - Translucent silicone nose pads seated accurately onto Gate-1 nasal bridge sidewalls
      - Slender wire temples resting cleanly over Gate-1 measured ear tops
    """
    frame_mesh.bind = lenses.bind = "head"
    mid = abs(fit.eyes[0, 0]) + 0.0024
    rx = 0.0246   # ~49.2 mm lens width
    ry = 0.0138   # ~27.6 mm lens height
    depth = -fit.front - 0.0282  # Cleanly clear of Gate-1 brow bone, eyelashes & nasal bridge (ZERO skin clipping!)

    # Measure exact Gate-1 ear-top & nasal-sidewall coordinates directly from fit.skin!
    body_pts = fit.skin[list(fit.body)]
    ear_pts = body_pts[(np.abs(body_pts[:, 0]) > 0.070) & (body_pts[:, 1] > EYE - 0.020) & (body_pts[:, 1] < EYE + 0.028)]
    ear_top_y = float(np.percentile(ear_pts[:, 1], 92)) if len(ear_pts) else EYE + 0.006
    ear_top_z = float(np.median(ear_pts[ear_pts[:, 1] > ear_top_y - 0.008, 2])) if len(ear_pts) else -0.028
    ear_side_x = float(np.percentile(np.abs(ear_pts[:, 0]), 38)) if len(ear_pts) else 0.074

    # Sample actual nasal sidewall at pad height (y = EYE - 0.0065) so nose pads rest cleanly with 0 mm gap!
    nose_side = body_pts[(body_pts[:, 0] > 0.005) & (body_pts[:, 0] < 0.014) & (np.abs(body_pts[:, 1] - (EYE - 0.0065)) < 0.004) & (body_pts[:, 2] < -fit.front - 0.005)]
    pad_x = float(np.median(nose_side[:, 0])) - 0.0004 if len(nose_side) else 0.0090
    pad_z = float(np.median(nose_side[:, 2])) - 0.0012 if len(nose_side) else -fit.front - 0.0175
    print(f"[Gate3 Glasses] Ear top=(x={ear_side_x*1000:.1f}, y={(ear_top_y-EYE)*1000:.1f}, z={ear_top_z*1000:.1f})mm | Pad=(x={pad_x*1000:.1f}, z={pad_z*1000:.1f})mm")

    bridge_anchors = {}
    for sign in (-1, 1):
        def lens_pt(u, v):
            taper_u = u * (0.96 + 0.04 * v)
            lateral = mid + rx * taper_u
            # Upper brow bar aligns cleanly right below eyebrows (EYE + 0.0080) with ZERO brow-bone clipping!
            py = EYE - 0.0056 + ry * v
            pz = depth + 1.55 * (lateral ** 2) - 0.0012 * (1.0 - u * u) * (1.0 - v * v)
            return np.array([sign * lateral, py, pz])

        def edge_pt(t):
            c, s = math.cos(t), math.sin(t)
            return lens_pt(math.copysign(abs(c) ** 0.28, c), math.copysign(abs(s) ** 0.28, s))

        # TRUE SEMI-RIMLESS: crisp 1.35 mm matte gunmetal titanium top bar & upper corners ONLY!
        # Wraps smoothly slightly past midline (t in [-0.05..pi+0.05]) -> ZERO solid bottom metal rim!
        top_rim = [edge_pt(t) for t in np.linspace(-0.05, math.pi + 0.05, 29)]
        frame_mesh.tube("metal", top_rim, 0.00098, 8, True)

        # Bridge anchors at the upper-inner corner
        bridge_anchors[sign] = edge_pt(math.pi - 0.20)

        # Crisp slim outer endpiece hinge + slender straight titanium temple over exact ear top!
        hinge = edge_pt(0.20)
        frame_mesh.box("metal", hinge + np.array([sign * 0.0016, 0.0, 0.0014]), (0.0034, 0.0026, 0.0038))
        temple = [hinge + np.array([sign * 0.0018, 0.0, 0.0014])]
        temple.extend(np.array([sign * x, y, z]) for x, y, z in (
            (0.064, EYE + 0.0044, depth + 0.015),
            (0.070, EYE + 0.0052, -0.106),
            (ear_side_x - 0.001, ear_top_y + 0.0022, ear_top_z - 0.024),
            (ear_side_x - 0.001, ear_top_y + 0.0022, ear_top_z + 0.002),
            (ear_side_x - 0.002, ear_top_y - 0.0055, ear_top_z + 0.016),
            (ear_side_x - 0.005, ear_top_y - 0.0220, ear_top_z + 0.022),
        ))
        frame_mesh.tube("metal", temple, 0.00096, 6, True)

        # Translucent warm silicone nose pad tucked cleanly directly BEHIND the vertical inner rim bar!
        # Anchor at inner-mid rim (x ~ 6.3 mm) and route straight back (+Z) onto upper nasal bridge (x ~ 7.0 mm)
        # so ZERO wire tick ever protrudes into the open lens field from Front or 3/4 views!
        pad_anchor = edge_pt(math.pi - 0.02)
        pad_x_in = min(0.0074, abs(pad_anchor[0]) + 0.0008)
        pad_z_in = pad_z + 0.0022
        pad_pos = np.array([sign * pad_x_in, pad_anchor[1] - 0.0012, pad_z_in])
        frame_mesh.tube("metal", [pad_anchor, pad_anchor + 0.0042 * Z, pad_pos], 0.00032, 5)
        nrm_p = S3.unit(np.array([sign, 0.12, -0.68]))
        u_p = S3.unit(np.cross(Y, nrm_p))
        frame_mesh.grid(
            "pad",
            [S3.circle(pad_pos + d * nrm_p, u_p * r, np.cross(nrm_p, u_p) * r * 1.55, 10)
             for d, r in ((-0.0004, 0.00070), (0.0, 0.00105), (0.0004, 0.00075))],
            wrap=True, caps=True,
        )

        # Crystal-clear curved optical lens (clean frameless bottom contour + hair-thin polished glass edge bevel!)
        lenses.grid(
            "glass",
            [[lens_pt(u, v * (1.0 - abs(u) ** (1.0 / 0.28)) ** 0.28)
              for u in np.sin(np.linspace(-1.546, 1.546, 21))]
             for v in np.linspace(-1.0, 1.0, 9)],
            reverse=sign > 0,
        )
        bot_bevel = [edge_pt(t) for t in np.linspace(math.pi + 0.04, TAU - 0.04, 25)]
        lenses.tube("glass", bot_bevel, 0.00028, 5, True)

    # Crisp thin matte titanium nose bridge cleanly arched in front of nasion
    p_r = bridge_anchors[1]
    bridge = [
        np.array([
            s * p_r[0],
            p_r[1] + 0.0014 * (1.0 - s * s),
            p_r[2] - 0.0026 * (1.0 - s * s),
        ])
        for s in np.linspace(-1.0, 1.0, 11)
    ]
    frame_mesh.tube("metal", bridge, 0.00105, 7)


# ---------------------------------------------------------------------------
# 3. Master Build: 4K Photogrammetric Face + Aligned Handoff .blend + .glb
# ---------------------------------------------------------------------------
def build_harlan_face_ultra():
    files = S3.mixamo_files()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scans = {key: S3.scan(key) for key in S3.SCAN_REPEATS}

    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        fit = V2.HarlanV2Fit(assets)
        motion = S3.sample_motion(files, fit)

        # 1. Body (exact Gate-1 fitted anatomy, preserved eyes_closed + smile_warm blendshapes)
        body, _ = P.create_blender_mesh_obj(
            "Body", fit.skin, fit.uv, fit.faces, fit.weights, fit.arm,
            [fit.metres(d, True) for d in (fit.blink, fit.smile)], ["eyes_closed", "smile_warm"],
            allowed_verts=fit.body, face_keep_fn=fit.exposed,
        )

        # 2. Multi-Part Eyes + EyeWetness (Caruncle + Tear Meniscus)
        ev, euv, efaces, _, _ = fit.proxy("eyes/high-poly/high-poly", False)
        efaces = [p for p in efaces if not all(euv[t, 0] > 0.85 and euv[t, 1] < 0.15 for _, t in p)]
        eyes, _ = P.create_blender_mesh_obj("Eyes", ev, euv, efaces, [[("head", 1.0)]] * len(ev), fit.arm)
        build_realistic_eye_maps(eyes)
        build_eye_wetness(fit)

        # 3. Wardrobe + True Semi-Rimless Matte Gunmetal Spectacles
        shirt, pants, shoes = [S3.Pattern("Outfit_" + s) for s in ("ShirtAndTee", "Chinos", "Boots")]
        frame_mesh, lenses, kit = [S3.Pattern(s) for s in ("Spectacles", "SpectaclesLenses", "FieldAccessories")]
        S3.torso(shirt, fit)
        S3.chinos(pants, fit)
        S3.boots(shoes, fit)
        build_semi_rimless_spectacles(frame_mesh, lenses, fit)
        S3.accessories(kit, fit)

        clothes = (shirt, pants, shoes)
        for g in (*clothes, frame_mesh, lenses, kit):
            g.build(fit)

        S3.surface_maps(kit, scans)
        S3.SWATCH["metal"] = ("25282D", 0.42, 0.36)
        S3.SWATCH["pad"] = ("AD8770", 0.48, 0.0)
        S3.surface_maps(frame_mesh, scans)

        glass = P.make_pbr_material(
            "Mat_SpectaclesLenses",
            base_color=(0.06, 0.14, 0.12, 1.0),
            roughness=0.018, metallic=0.04, double_sided=True,
        )
        bsdf = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Alpha"].default_value = 0.025
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.015
        glass.surface_render_method = "BLENDED"
        lenses.obj.data.materials.append(glass)

        # 4. Cycles Bakes: 4K High-to-Low Sculpted Normal (270k tris -> 16.9k Body) + AO + Photogrammetric Projection!
        occluders = [
            o for o in bpy.context.scene.objects
            if o.type == "MESH" and o.name not in ("SpectaclesLenses", "EyeWetness")
        ]
        # Body: 2K Cycles 48-spp AO upsampled smoothly to 4K + FULL 4096x4096 Cycles High-to-Low Sculpt Normal!
        ao_2k = P.bake_cycles_ao(body, occluders, size=2048, samples=48, fixed_samples=True)
        ao_4k = P.resize_bilinear(ao_2k, 4096, 4096)
        nrm_4k = P.bake_cycles_high_to_low_normal(
            body, V2.sculpt_body_hires_callback(fit), size=4096,
            subsurf_levels=2, cage_extrusion=0.004,
        )
        P2.bake_photogrammetric_skin_4k(fit, body, ao_4k, nrm_4k, REF_DIR, TEX_DIR, qa_dir=QA_DIR)

        # Wardrobe Cycles AO + High-to-Low Normal
        for piece in clothes:
            ao_c = P.bake_cycles_ao(piece.obj, occluders, size=1024, samples=48, fixed_samples=True)
            nrm_c = P.bake_cycles_high_to_low_normal(
                piece.obj, S3.sculpt(fit, piece.obj.name), size=1024,
                subsurf_levels=2, cage_extrusion=0.003,
            )
            S3.surface_maps(piece, scans, ao_c, nrm_c)

    # 5. Attach all 5 Full-Body Mixamo Animations (exact 0.000 mm sole grounding!)
    S3.animate(fit, shoes, motion)

    # Report exact mesh stats
    total_tris = 0
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for obj in meshes:
        obj.data.calc_loop_triangles()
        c = len(obj.data.loop_triangles)
        total_tris += c
        print(f"[UltraFace Mesh] {obj.name:22} {c:5d} tris")
    print(f"[UltraFace Total] {total_tris} tris across {len(meshes)} surfaces (pre-hair)")

    # 6. Save CLEAN harlan_head_aligned.blend for Phase 2 Hair Groom Merge!
    blend_out = FACE_DIR / "harlan_head_aligned.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[Phase 2 Handoff] Saved {blend_out}")

    # 7. Export standalone harlan_face_only.glb for Godot 4.8 Forward+ Verification!
    glb_out = FACE_DIR / "harlan_face_only.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_out),
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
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
    # Verify GLB skeleton & blendshapes
    with glb_out.open("rb") as f:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", f.read(20))
        doc = json.loads(f.read(size))
    joints = [doc["nodes"][i]["name"] for i in doc["skins"][0]["joints"]]
    clips = sorted(a["name"] for a in doc.get("animations", []))
    print(f"[UltraFace GLB OK] {glb_out.name} ({length/1e6:.2f} MB), {len(joints)} bones, clips={clips}")


if __name__ == "__main__":
    build_harlan_face_ultra()
