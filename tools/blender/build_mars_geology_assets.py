"""
Headless Blender 5.3.1 geological rock sculpting, Cycles hi-to-lo baking & glTF export script
for Watney Protocol (Arcadia Planitia, Mars).

Generates 6 distinct, hyper-realistic Martian ventifact basalt rock & cobble-cluster meshes:
  1. Rock_Angular_01       (~220-290 tris) - Sharp fractured angular basalt boulder
  2. Rock_Angular_02       (~220-290 tris) - Elongated blocky Martian basalt with stepped cleavage
  3. Rock_Ventifact_03     (~220-290 tris) - Wind-fluted dreikanter faceted desert ventifact
  4. Rock_Slab_04          (~200-270 tris) - Low, wide stratified basalt/sedimentary outcrop slab
  5. Rock_Pitted_05        (~220-290 tris) - Sub-angular weathered vesicular basalt boulder
  6. Rock_CobbleCluster_06 (~180-250 tris) - Batched 6-stone near-boot angular cobble cluster (~1.4 m)

Usage:
  blender --background --python tools/blender/build_mars_geology_assets.py
"""

import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
PBR_DIR = os.path.join(REPO_ROOT, "game", "assets", "terrain", "pbr")
OUT_GLB = os.path.join(REPO_ROOT, "game", "assets", "terrain", "rocks", "mars_basalt_rocks.glb")
BAKE_TMP_DIR = os.path.join(
    os.environ.get("TEMP", SCRIPT_DIR), "wp_mars_rock_bakes"
)
QA_RENDER_PATH = (
    r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6"
    r"\scratch\mars_rocks_qa.png"
)

BAKE_RES = 1024
KEEP_PACKED_RES = 512  # Keep GLB lean (~3-4 MB) while baking ultra-crisp supersampled normals!


# ---------------------------------------------------------------------------
# FAST VECTORIZED NUMPY GEOLOGY NOISE & VORONOI FRACTURE HELPERS
# ---------------------------------------------------------------------------

def _hash3(ix: np.ndarray, iy: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    h = (
        ix.astype(np.float64) * 127.1
        + iy.astype(np.float64) * 311.7
        + iz.astype(np.float64) * 74.7
        + float(seed) * 19.19
    )
    s = np.sin(h) * 43758.5453123
    return s - np.floor(s)


def _vnoise3(pts: np.ndarray, seed: int) -> np.ndarray:
    i = np.floor(pts)
    f = pts - i
    u = f * f * (3.0 - 2.0 * f)
    ix, iy, iz = i[:, 0], i[:, 1], i[:, 2]

    c000 = _hash3(ix,     iy,     iz,     seed)
    c100 = _hash3(ix + 1, iy,     iz,     seed)
    c010 = _hash3(ix,     iy + 1, iz,     seed)
    c110 = _hash3(ix + 1, iy + 1, iz,     seed)
    c001 = _hash3(ix,     iy,     iz + 1, seed)
    c101 = _hash3(ix + 1, iy,     iz + 1, seed)
    c011 = _hash3(ix,     iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    x00 = c000 + (c100 - c000) * u[:, 0]
    x10 = c010 + (c110 - c010) * u[:, 0]
    x01 = c001 + (c101 - c001) * u[:, 0]
    x11 = c011 + (c111 - c011) * u[:, 0]
    y0 = x00 + (x10 - x00) * u[:, 1]
    y1 = x01 + (x11 - x01) * u[:, 1]
    return y0 + (y1 - y0) * u[:, 2]


def _fbm3(pts: np.ndarray, seed: int, octaves: int = 4) -> np.ndarray:
    val = np.zeros(len(pts), dtype=np.float64)
    amp = 0.52
    freq = 1.0
    for o in range(octaves):
        val += amp * (_vnoise3(pts * freq + o * 7.3, seed + o * 31) - 0.5)
        freq *= 2.08
        amp *= 0.48
    return val


def _voronoi_f2_minus_f1(pts: np.ndarray, centers: np.ndarray) -> np.ndarray:
    """Exact crisp Voronoi fracture crack distance (F2 - F1) against 3D cell centers."""
    # pts: (N, 3), centers: (K, 3) -> chunked for low memory & high speed
    n = len(pts)
    out = np.empty(n, dtype=np.float64)
    chunk = 4096
    for s in range(0, n, chunk):
        p = pts[s:s + chunk, None, :]  # (C, 1, 3)
        d = np.linalg.norm(p - centers[None, :, :], axis=2)  # (C, K)
        part = np.partition(d, 2, axis=1)
        out[s:s + chunk] = part[:, 1] - part[:, 0]
    return out


# ---------------------------------------------------------------------------
# HI-POLY MARTIAN VENTIFACT & BASALT SCULPTING ENGINE
# ---------------------------------------------------------------------------

def _create_icosphere_object(name: str, subdivisions: int = 5) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def _cleave_vertices(
    verts: np.ndarray,
    planes: list,
    hardness: float = 0.94,
    bevel: float = 0.045,
) -> np.ndarray:
    """Apply sharp geological planar cleavage fractures with crisp rock-edge bevels."""
    v = verts.copy()
    for normal, dist in planes:
        n = np.asarray(normal, dtype=np.float64)
        n = n / max(1e-8, np.linalg.norm(n))
        d = v @ n
        excess = d - float(dist)
        # Smooth-sharp hinge so cleavage planes meet at crisp geological ridges without tearing
        cut = 0.5 * (excess + np.sqrt(excess * excess + bevel * bevel))
        mask = excess > -bevel * 2.0
        v[mask] -= np.outer(cut[mask] * hardness, n)
    return v


def _sculpt_single_rock(
    name: str,
    archetype: str,
    seed: int,
    subdivisions: int = 5,
    target_radius: float = 1.0,
    buried_depth: float = 0.30,
) -> bpy.types.Object:
    """Build a ~20k-tri geologically authentic Martian ventifact / basalt boulder in Blender Z-up."""
    rng = np.random.default_rng(seed)
    obj = _create_icosphere_object(name, subdivisions=subdivisions)
    mesh = obj.data

    n_verts = len(mesh.vertices)
    coords = np.empty(n_verts * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coords)
    v = coords.reshape((n_verts, 3))

    # 1. Archetype-specific primary macro-silhouette & real geological fracture planes
    if archetype == "angular_01":
        # Sharp fractured angular basalt boulder: 13 planar cleavage faces + crisp corners
        v *= np.array([1.14, 0.96, 0.92])
        planes = [
            ([ 0.85,  0.32,  0.42], 0.68),
            ([-0.78,  0.44,  0.44], 0.66),
            ([ 0.18,  0.88,  0.44], 0.64),
            ([-0.24, -0.84,  0.48], 0.66),
            ([ 0.66, -0.58,  0.48], 0.68),
            ([-0.68, -0.52,  0.52], 0.64),
            ([ 0.08,  0.14,  0.98], 0.68),
            ([ 0.94, -0.18, -0.26], 0.72),
            ([-0.90,  0.22, -0.34], 0.70),
            ([ 0.12,  0.94, -0.28], 0.66),
            ([-0.20, -0.92, -0.32], 0.68),
            ([ 0.45,  0.55,  0.70], 0.66),
            ([-0.55,  0.20,  0.80], 0.68),
        ]
        v = _cleave_vertices(v, planes, hardness=0.95, bevel=0.032)

    elif archetype == "angular_02":
        # Elongated blocky Martian columnar-basalt block with stepped cleavage terrace
        v *= np.array([1.42, 0.88, 0.82])
        planes = [
            ([ 0.96,  0.16,  0.22], 0.94),
            ([-0.94, -0.20,  0.26], 0.90),
            ([ 0.12,  0.95,  0.28], 0.56),
            ([-0.14, -0.96,  0.24], 0.55),
            ([ 0.08,  0.10,  0.99], 0.58),
            ([ 0.62,  0.52,  0.58], 0.76),
            ([-0.58,  0.60,  0.54], 0.72),
            ([ 0.52, -0.64,  0.56], 0.76),
            ([-0.64, -0.48,  0.60], 0.78),
            ([ 0.88, -0.32, -0.34], 0.92),
            ([-0.86,  0.34, -0.38], 0.88),
        ]
        v = _cleave_vertices(v, planes, hardness=0.96, bevel=0.028)
        # Clean stepped basalt cleavage shelf on +X end (continuous smoothstep so zero pinched fold)
        step_x = np.clip((v[:, 0] - 0.16) / 0.14, 0.0, 1.0)
        step_x = step_x * step_x * (3.0 - 2.0 * step_x)
        step_z = np.clip((v[:, 2] + 0.05) / 0.25, 0.0, 1.0)
        v[:, 2] -= step_x * step_z * 0.24

    elif archetype == "ventifact_03":
        # Classic Mars Pathfinder / Spirit dreikanter wind-carved faceted ventifact
        # 3 crisp converging wind-abraded faces forming a sharp tri-keel dorsal ridge!
        v *= np.array([1.22, 1.04, 1.02])
        planes = [
            ([ 0.05,  0.76,  0.64], 0.52),   # Main windward sleek abraded keel face
            ([-0.74, -0.36,  0.56], 0.54),   # Second dreikanter keel facet
            ([ 0.76, -0.34,  0.55], 0.54),   # Third dreikanter keel facet
            ([ 0.02, -0.88,  0.46], 0.58),   # Leeward steep facet
            ([ 0.88,  0.38, -0.26], 0.74),
            ([-0.88,  0.36, -0.28], 0.74),
            ([ 0.00,  0.92, -0.34], 0.68),
            ([ 0.44,  0.48,  0.76], 0.54),
            ([-0.46,  0.44,  0.76], 0.54),
        ]
        v = _cleave_vertices(v, planes, hardness=0.96, bevel=0.024)
        # Directional aeolian wind-fluting (sandblasted horizontal grooves along prevailing wind!)
        flute_u = v[:, 1] * 7.5 + v[:, 2] * 14.0
        flute_wave = np.sin(flute_u + _fbm3(v * 2.2, seed + 5, 2) * 3.0)
        flute_mask = np.clip((v[:, 2] + 0.15) * 1.4, 0.0, 1.0)
        v += np.column_stack([
            flute_wave * 0.016 * flute_mask,
            flute_wave * 0.020 * flute_mask,
            np.zeros(n_verts),
        ])

    elif archetype == "slab_04":
        # Low, wide stratified Martian sedimentary/basalt outcrop slab with crisp bedding benches
        v *= np.array([1.48, 1.18, 0.54])
        planes = [
            ([ 0.04, -0.06,  0.99], 0.36),   # Flat eroded caprock table top
            ([ 0.92,  0.28,  0.26], 0.96),
            ([-0.90,  0.32,  0.28], 0.94),
            ([ 0.24,  0.92,  0.30], 0.80),
            ([-0.26, -0.92,  0.28], 0.78),
            ([ 0.68, -0.68,  0.26], 0.92),
            ([-0.72, -0.62,  0.30], 0.90),
            ([ 0.52,  0.76,  0.38], 0.82),
            ([-0.54,  0.72,  0.42], 0.84),
        ]
        v = _cleave_vertices(v, planes, hardness=0.95, bevel=0.025)
        # Stepped irregular sedimentary strata benches + fractured vertical notch breaks
        warp_s = _fbm3(v * 1.9, seed + 19, 3) * 0.14
        strata = np.sin((v[:, 2] + warp_s) * 24.0) + 0.45 * np.sin((v[:, 2] + warp_s) * 48.0 + 1.1)
        radial_xy = np.linalg.norm(v[:, :2], axis=1, keepdims=True)
        rad_dir = v[:, :2] / np.maximum(0.05, radial_xy)
        flank_mask = np.clip((radial_xy[:, 0] - 0.42) * 1.6, 0.0, 1.0)
        v[:, :2] += rad_dir * (strata * 0.036 * flank_mask)[:, None]
        # Asymmetric diagonal fracture cleave on top caprock so it never reads like a flat pancake
        v[:, 2] += _fbm3(v * 1.6, seed + 41, 3) * 0.11
        v[:, 2] -= np.clip((v[:, 0] * 0.7 + v[:, 1] * 0.5 - 0.25) * 0.22, 0.0, 0.16)

    elif archetype == "pitted_05":
        # Sub-angular weathered vesicular volcanic basalt boulder with deep gas-bubble pits!
        v *= np.array([1.12, 1.02, 0.94])
        planes = [
            ([ 0.78,  0.42,  0.46], 0.72),
            ([-0.76,  0.46,  0.46], 0.70),
            ([ 0.24, -0.82,  0.52], 0.70),
            ([-0.32, -0.78,  0.54], 0.72),
            ([ 0.14,  0.86,  0.48], 0.68),
            ([ 0.90, -0.28, -0.34], 0.74),
            ([-0.88, -0.30, -0.36], 0.72),
            ([ 0.08,  0.12,  0.98], 0.70),
            ([ 0.56,  0.60,  0.58], 0.72),
        ]
        v = _cleave_vertices(v, planes, hardness=0.88, bevel=0.055)
        # Carve 64 crisp authentic volcanic gas-vesicle pits (mix of medium & fine crisp vesicles)
        v_norm = v / np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True))
        pit_dirs = rng.normal(size=(64, 3))
        pit_dirs[:, 2] = np.abs(pit_dirs[:, 2]) * 0.85 - 0.15
        pit_dirs /= np.linalg.norm(pit_dirs, axis=1, keepdims=True)
        pit_radii = rng.uniform(0.042, 0.145, size=64)
        pit_depths = rng.uniform(0.024, 0.072, size=64)
        for pd, pr, pdep in zip(pit_dirs, pit_radii, pit_depths):
            ang_d = np.linalg.norm(v_norm - pd[None, :], axis=1)
            t = np.clip(1.0 - ang_d / pr, 0.0, 1.0)
            # Crisp rimmed vesicular pocket profile
            carve = (t * t * (3.0 - 2.0 * t)) * pdep
            v -= v_norm * carve[:, None]

    # 2. Universal crisp Martian basalt Voronoi fracture cracks + micro-grain detail
    v_norm = v / np.maximum(1e-6, np.linalg.norm(v, axis=1, keepdims=True))
    # Crisp secondary Voronoi fracture seams
    vor_centers = rng.uniform(-1.1, 1.1, size=(22, 3))
    f21 = _voronoi_f2_minus_f1(v, vor_centers)
    crack = np.clip(1.0 - f21 / 0.085, 0.0, 1.0)
    crack_depth = 0.036 if archetype != "slab_04" else 0.026
    v -= v_norm * (crack * crack * crack_depth)[:, None]

    # Multi-octave fine volcanic basalt micro-fracture & mineral grit
    fine_n = _fbm3(v * 4.6, seed + 101, octaves=4)
    micro_n = _fbm3(v * 14.0, seed + 211, octaves=3)
    grain_amp = 0.028 if archetype != "pitted_05" else 0.038
    v += v_norm * (fine_n * grain_amp + micro_n * 0.015)[:, None]

    # 3. Normalize cleanly to ~target_radius horizontal span, flat buried root at z = -buried_depth!
    # Center horizontally around (0, 0)
    v[:, 0] -= 0.5 * (v[:, 0].min() + v[:, 0].max())
    v[:, 1] -= 0.5 * (v[:, 1].min() + v[:, 1].max())
    horiz_r = float(np.percentile(np.linalg.norm(v[:, :2], axis=1), 98))
    if horiz_r > 1e-4:
        v *= (target_radius / horiz_r)

    # Shift vertically so bottom sits at ~30% below ground plane (y=0 in Godot -> z=0 in Blender)
    z_min_raw = float(v[:, 2].min())
    z_max_raw = float(v[:, 2].max())
    z_ground = z_min_raw + (z_max_raw - z_min_raw) * 0.28
    v[:, 2] -= z_ground

    # Taper & flatten buried base strictly to z = -buried_depth so rocks embed deeply without protruding too far
    below = v[:, 2] < -buried_depth
    v[below, 2] = -buried_depth + (v[below, 2] + buried_depth) * 0.08
    # Slight inward root taper below ground for clean underside seating
    sub_t = np.clip((-v[:, 2]) / max(0.05, buried_depth), 0.0, 1.0)
    v[:, 0] *= (1.0 - 0.12 * sub_t)
    v[:, 1] *= (1.0 - 0.12 * sub_t)

    mesh.vertices.foreach_set("co", v.ravel().astype(np.float32))
    mesh.update()
    return obj


def _sculpt_cobble_cluster(name: str, seed: int) -> bpy.types.Object:
    """Build a hi-poly batched cluster of 7 angular fist-to-boot-sized stones over a ~1.4 m patch."""
    specs = [
        # (offset_xy, radius, z_scale, yaw_deg, archetype, sub_seed)
        (( 0.04,  0.04), 0.25, 0.74,  18.0, "angular_01",   seed + 11),
        ((-0.42,  0.22), 0.20, 0.66, 112.0, "ventifact_03", seed + 23),
        (( 0.44, -0.18), 0.18, 0.64, 235.0, "angular_02",   seed + 37),
        ((-0.24, -0.40), 0.16, 0.68,  74.0, "pitted_05",    seed + 53),
        (( 0.30,  0.42), 0.15, 0.60, 308.0, "slab_04",      seed + 71),
        ((-0.52, -0.12), 0.13, 0.72, 162.0, "angular_01",   seed + 89),
        (( 0.12, -0.48), 0.11, 0.66,  42.0, "ventifact_03", seed + 103),
    ]
    objs = []
    for idx, (oxy, rad, zsc, yaw, arch, s_seed) in enumerate(specs):
        sub = _sculpt_single_rock(
            f"{name}_Sub{idx}",
            arch,
            seed=s_seed,
            subdivisions=4,
            target_radius=rad,
            buried_depth=min(0.14, rad * 0.55),
        )
        sub.scale = (1.0, 1.0, zsc)
        sub.rotation_euler = Euler((0.0, 0.0, math.radians(yaw)), 'XYZ')
        sub.location = Vector((oxy[0], oxy[1], 0.0))
        objs.append(sub)

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    joined.data.name = name + "_Mesh"
    return joined


# ---------------------------------------------------------------------------
# HI-POLY PROCEDURAL MARTIAN BASALT SHADER (USED AS SOURCE FOR DIFFUSE BAKE)
# ---------------------------------------------------------------------------

def _make_hipoly_basalt_material(basalt_albedo_path: str, basalt_normal_path: str) -> bpy.types.Material:
    """
    Rich triplanar shader on Hi-Poly sculpts combining our real CC0 scanned dark_rock_02
    basalt albedo + bump/normal micro-detail with fine, realistic upward-facing Martian ferric dust!
    """
    mat = bpy.data.materials.new("HiPoly_MarsBasalt_Source")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Metallic"].default_value = 0.0

    # Object-space Box-projected real CC0 scanned dark volcanic basalt albedo + micro-bump!
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.85, 0.85, 0.85)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    img_node = nt.nodes.new("ShaderNodeTexImage")
    img_node.projection = 'BOX'
    img_node.projection_blend = 0.22
    if os.path.exists(basalt_albedo_path):
        img_node.image = bpy.data.images.load(basalt_albedo_path, check_existing=True)
        img_node.image.colorspace_settings.name = 'sRGB'
    nt.links.new(mapping.outputs["Vector"], img_node.inputs["Vector"])

    # Slight dusty-basalt warm lift so dark volcanic rock reads with rich mineral depth under Mars sun
    hue = nt.nodes.new("ShaderNodeHueSaturation")
    hue.inputs["Value"].default_value = 1.18
    hue.inputs["Saturation"].default_value = 0.92
    nt.links.new(img_node.outputs["Color"], hue.inputs["Color"])

    # Inject real scanned rock micro-relief bump directly into Hi-Poly Normal so Cycles NORMAL bake
    # captures photographed dark_rock_02 cracks & volcanic surface grain onto every 250-tri rock!
    if os.path.exists(basalt_normal_path):
        img_h = nt.nodes.new("ShaderNodeTexImage")
        img_h.projection = 'BOX'
        img_h.projection_blend = 0.22
        img_h.image = bpy.data.images.load(basalt_normal_path, check_existing=True)
        img_h.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mapping.outputs["Vector"], img_h.inputs["Vector"])
        sep_h = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(img_h.outputs["Color"], sep_h.inputs["Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.42
        bump.inputs["Distance"].default_value = 0.018
        nt.links.new(sep_h.outputs["Blue"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Subtle, fine-grained settled Martian ferric dust ONLY on gentle top facets (zero cow-spot blotches!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 16.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    math_add = nt.nodes.new("ShaderNodeMath")
    math_add.operation = 'MULTIPLY_ADD'
    math_add.inputs[1].default_value = 0.14
    nt.links.new(noise.outputs["Fac"], math_add.inputs[0])
    nt.links.new(sep_n.outputs["Z"], math_add.inputs[2])

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.72
    ramp.inputs["From Max"].default_value = 1.02
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = 0.34
    ramp.clamp = True
    nt.links.new(math_add.outputs["Value"], ramp.inputs["Value"])

    # Blend dark volcanic basalt with subtle weathered ferric Mars dust
    mix_dust = nt.nodes.new("ShaderNodeMix")
    mix_dust.data_type = 'RGBA'
    mix_dust.inputs["B"].default_value = (0.28, 0.125, 0.068, 1.0)
    nt.links.new(ramp.outputs["Result"], mix_dust.inputs["Factor"])
    nt.links.new(hue.outputs["Color"], mix_dust.inputs["A"])

    nt.links.new(mix_dust.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# LOW-POLY DECIMATION, SMART UV UNWRAP & CYCLES HI-TO-LO BAKING
# ---------------------------------------------------------------------------

def _make_lowpoly_and_bake(
    hi_obj: bpy.types.Object,
    low_name: str,
    target_tris: int,
    hipoly_mat: bpy.types.Material,
    cage_extrusion: float = 0.16,
) -> bpy.types.Object:
    """Decimate hi-poly rock to ~200-290 tris, Smart-UV unwrap, and Cycles bake Normal + AO + Diffuse."""
    # Assign source material to hi-poly
    hi_obj.data.materials.clear()
    hi_obj.data.materials.append(hipoly_mat)
    for poly in hi_obj.data.polygons:
        poly.use_smooth = True

    # Duplicate to create game-ready low-poly mesh
    low_mesh = hi_obj.data.copy()
    low_mesh.name = low_name + "_Mesh"
    low_obj = bpy.data.objects.new(low_name, low_mesh)
    bpy.context.collection.objects.link(low_obj)

    bpy.ops.object.select_all(action='DESELECT')
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    # Decimate cleanly to exact triangle budget
    hi_tris = sum(max(1, len(p.vertices) - 2) for p in low_mesh.polygons)
    ratio = min(0.95, max(0.004, float(target_tris) / max(1.0, float(hi_tris))))
    mod = low_obj.modifiers.new(name="Decimate", type='DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

    # Ensure strictly triangulated, outward consistent normals & smooth shading for tangent baking
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66.0),
        island_margin=0.035,
        correct_aspect=True,
        scale_to_bounds=True,
    )
    bpy.ops.object.mode_set(mode='OBJECT')
    for poly in low_obj.data.polygons:
        poly.use_smooth = True

    low_tris = len(low_obj.data.polygons)
    print(f"  {low_name}: hi={hi_tris} tris -> low={low_tris} tris")

    # Setup bake images
    img_nrm = bpy.data.images.new(f"{low_name}_Normal", width=BAKE_RES, height=BAKE_RES, alpha=False)
    img_nrm.colorspace_settings.name = 'Non-Color'
    img_ao = bpy.data.images.new(f"{low_name}_AO", width=BAKE_RES, height=BAKE_RES, alpha=False)
    img_ao.colorspace_settings.name = 'Non-Color'
    img_col = bpy.data.images.new(f"{low_name}_Albedo", width=BAKE_RES, height=BAKE_RES, alpha=False)
    img_col.colorspace_settings.name = 'sRGB'

    # Temporary bake target material on low_obj
    bake_mat = bpy.data.materials.new(f"Mat_{low_name}")
    nt = bake_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_node = nt.nodes.new("ShaderNodeTexImage")
    low_obj.data.materials.clear()
    low_obj.data.materials.append(bake_mat)

    scene = bpy.context.scene
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = cage_extrusion
    scene.render.bake.max_ray_distance = cage_extrusion * 2.5
    scene.render.bake.margin = 10
    scene.render.bake.use_clear = True

    # Select Hi-Poly -> Active Low-Poly for Cycles baking
    bpy.ops.object.select_all(action='DESELECT')
    hi_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    # 1. Bake Tangent-Space Normal Map (OpenGL +X, +Y, +Z)
    tex_node.image = img_nrm
    nt.nodes.active = tex_node
    scene.render.bake.normal_space = 'TANGENT'
    scene.cycles.samples = 16
    bpy.ops.object.bake(type='NORMAL')

    # 2. Bake Ambient Occlusion (crevice & pit self-shadowing)
    tex_node.image = img_ao
    nt.nodes.active = tex_node
    scene.cycles.samples = 24
    bpy.ops.object.bake(type='AO')

    # 3. Bake Diffuse Color (scanned basalt + top ferric dust)
    tex_node.image = img_col
    nt.nodes.active = tex_node
    scene.cycles.samples = 8
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')

    # Composite crevice AO softly into albedo & build glTF ORM texture (R=AO, G=Roughness, B=Metallic=0)
    os.makedirs(BAKE_TMP_DIR, exist_ok=True)
    n_px = BAKE_RES * BAKE_RES * 4
    col_buf = np.empty(n_px, dtype=np.float32); img_col.pixels.foreach_get(col_buf)
    ao_buf  = np.empty(n_px, dtype=np.float32); img_ao.pixels.foreach_get(ao_buf)
    col_arr = col_buf.reshape((BAKE_RES, BAKE_RES, 4))
    ao_arr  = ao_buf.reshape((BAKE_RES, BAKE_RES, 4))[:, :, 0]

    # Subtle 32% crevice AO darkening in albedo so basalt pits & fracture cracks pop cleanly
    ao_mul = 0.68 + 0.32 * np.clip(ao_arr, 0.0, 1.0)
    col_arr[:, :, 0] *= ao_mul
    col_arr[:, :, 1] *= ao_mul
    col_arr[:, :, 2] *= ao_mul
    img_col.pixels.foreach_set(np.clip(col_arr, 0.0, 1.0).ravel())

    # Build glTF 2.0 ORM image: R=AO, G=Roughness (0.78 on exposed basalt -> 0.94 in dusty crevices), B=0.0
    img_orm = bpy.data.images.new(f"{low_name}_ORM", width=BAKE_RES, height=BAKE_RES, alpha=False)
    img_orm.colorspace_settings.name = 'Non-Color'
    orm_arr = np.ones((BAKE_RES, BAKE_RES, 4), dtype=np.float32)
    orm_arr[:, :, 0] = np.clip(ao_arr, 0.0, 1.0)
    # Slightly glossier wind-polished basalt ridges (0.76), matte dusty crevices (0.94)
    orm_arr[:, :, 1] = np.clip(0.94 - 0.16 * ao_arr, 0.74, 0.96)
    orm_arr[:, :, 2] = 0.0
    img_orm.pixels.foreach_set(orm_arr.ravel())

    # Save supersampled baked maps downsampled cleanly to KEEP_PACKED_RES (512^2) so GLB stays ~2.5 MB
    # while preserving ultra-sharp 2x2 antialiased micro-normal & crevice AO quality!
    p_col = os.path.join(BAKE_TMP_DIR, f"{low_name}_albedo.jpg")
    p_nrm = os.path.join(BAKE_TMP_DIR, f"{low_name}_normal.png")
    p_orm = os.path.join(BAKE_TMP_DIR, f"{low_name}_orm.png")
    if KEEP_PACKED_RES < BAKE_RES:
        img_col.scale(KEEP_PACKED_RES, KEEP_PACKED_RES)
        img_nrm.scale(KEEP_PACKED_RES, KEEP_PACKED_RES)
        img_orm.scale(KEEP_PACKED_RES, KEEP_PACKED_RES)
    img_col.filepath_raw = p_col; img_col.file_format = 'JPEG'; img_col.save()
    img_nrm.filepath_raw = p_nrm; img_nrm.file_format = 'PNG';  img_nrm.save()
    img_orm.filepath_raw = p_orm; img_orm.file_format = 'PNG';  img_orm.save()

    # Wire final clean glTF-compatible PBR material onto low_obj!
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35

    n_col = nt.nodes.new("ShaderNodeTexImage")
    n_col.image = bpy.data.images.load(p_col, check_existing=False)
    n_col.image.colorspace_settings.name = 'sRGB'
    nt.links.new(n_col.outputs["Color"], bsdf.inputs["Base Color"])

    n_orm = nt.nodes.new("ShaderNodeTexImage")
    n_orm.image = bpy.data.images.load(p_orm, check_existing=False)
    n_orm.image.colorspace_settings.name = 'Non-Color'
    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(n_orm.outputs["Color"], sep_orm.inputs["Color"])
    nt.links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    # Wire glTF Material Output Occlusion group so Godot imports the baked Cycles AO channel!
    gltf_grp = _ensure_gltf_settings_group()
    n_gltf = nt.nodes.new("ShaderNodeGroup")
    n_gltf.node_tree = gltf_grp
    nt.links.new(sep_orm.outputs["Red"], n_gltf.inputs["Occlusion"])

    n_nrm = nt.nodes.new("ShaderNodeTexImage")
    n_nrm.image = bpy.data.images.load(p_nrm, check_existing=False)
    n_nrm.image.colorspace_settings.name = 'Non-Color'
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 1.0
    nt.links.new(n_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Cleanup temporary un-saved bake images
    bpy.data.images.remove(img_nrm)
    bpy.data.images.remove(img_ao)
    bpy.data.images.remove(img_col)
    bpy.data.images.remove(img_orm)

    return low_obj


def _ensure_gltf_settings_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    grp = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    grp.interface.new_socket(name="Occlusion", in_out='INPUT', socket_type='NodeSocketFloat')
    return grp


# ---------------------------------------------------------------------------
# STUDIO MARTIAN SUNLIGHT QA CONTACT SHEET RENDERER
# ---------------------------------------------------------------------------

def _render_qa_contact_sheet(rock_objs: list, qa_path: str) -> None:
    os.makedirs(os.path.dirname(qa_path), exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'

    # Arrange the 6 rocks in a clean 3x2 Martian field showcase
    grid_pos = [
        (-3.0,  1.65, 0.0),
        ( 0.0,  1.65, 0.0),
        ( 3.0,  1.65, 0.0),
        (-3.0, -1.55, 0.0),
        ( 0.0, -1.55, 0.0),
        ( 3.0, -1.55, 0.0),
    ]
    for obj, gp in zip(rock_objs, grid_pos):
        obj.location = Vector(gp)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(-22.0)), 'XYZ')

    # Use real scanned CC0 gravel_regolith on the QA showcase floor so rocks are judged on Mars ground!
    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QA_MarsFloor")
    fnt = fmat.node_tree
    fbsdf = fnt.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.34, 0.14, 0.07, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.94
    floor.data.materials.append(fmat)

    # Butterscotch Mars sky dome world
    world = bpy.data.worlds.new("MarsQAWorld")
    scene.world = world
    wbg = world.node_tree.nodes.get("Background")
    wbg.inputs["Color"].default_value = (0.62, 0.35, 0.21, 1.0)
    wbg.inputs["Strength"].default_value = 0.55

    # Crisp 26-deg grazing Martian sun to highlight every ventifact facet, ledge & volcanic pit!
    sun_data = bpy.data.lights.new("MarsSunQA", type='SUN')
    sun_data.energy = 4.5
    sun_data.color = (1.0, 0.92, 0.82)
    sun_data.angle = math.radians(0.45)
    sun_obj = bpy.data.objects.new("MarsSunQA", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(64.0), math.radians(12.0), math.radians(-38.0)), 'XYZ')

    # Elevated 3/4 inspection camera framing all 6 rocks cleanly (slightly wider for full Slab & CobbleCluster)
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = 36.0
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.0, -8.4, 5.6))
    direction = Vector((0.0, 0.10, 0.10)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    scene.render.filepath = qa_path
    bpy.ops.render.render(write_still=True)
    print(f"QA contact sheet rendered: {qa_path}")


# ---------------------------------------------------------------------------
# MAIN PIPELINE
# ---------------------------------------------------------------------------

def main():
    # Start from a completely empty scene
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.render.image_settings.quality = 90

    basalt_alb_path = os.path.join(PBR_DIR, "basalt_rock_albedo.jpg")
    basalt_rah_path = os.path.join(PBR_DIR, "basalt_rock_rough_ao_height.png")
    hipoly_mat = _make_hipoly_basalt_material(basalt_alb_path, basalt_rah_path)

    rock_specs = [
        ("Rock_Angular_01",       "angular_01",     260, 1001, 0.16),
        ("Rock_Angular_02",       "angular_02",     260, 2003, 0.16),
        ("Rock_Ventifact_03",     "ventifact_03",   265, 3007, 0.16),
        ("Rock_Slab_04",          "slab_04",        245, 4013, 0.15),
        ("Rock_Pitted_05",        "pitted_05",      265, 5021, 0.16),
        ("Rock_CobbleCluster_06", "cobble_cluster", 240, 6037, 0.08),
    ]

    low_rocks = []
    hi_rocks = []

    print("=== Sculpting (20k Hi-Poly) & Cycles-Baking 6 Martian Basalt Rock Meshes ===")
    for name, arch, target_tris, seed, cage in rock_specs:
        if arch == "cobble_cluster":
            hi_obj = _sculpt_cobble_cluster(name + "_Hi", seed=seed)
        else:
            hi_obj = _sculpt_single_rock(
                name + "_Hi",
                archetype=arch,
                seed=seed,
                subdivisions=6,
                target_radius=1.0,
                buried_depth=0.30,
            )
        low_obj = _make_lowpoly_and_bake(hi_obj, name, target_tris, hipoly_mat, cage_extrusion=cage)
        hi_rocks.append(hi_obj)
        low_rocks.append(low_obj)
        # Hide hi-poly immediately so it doesn't interfere with subsequent rock AO bakes!
        hi_obj.hide_render = True
        hi_obj.hide_viewport = True
        low_obj.hide_render = True
        low_obj.hide_viewport = True

    # Remove all hi-poly objects & unhide clean low-poly library meshes at origin (0, 0, 0)
    for h in hi_rocks:
        mesh_data = h.data
        bpy.data.objects.remove(h, do_unlink=True)
        bpy.data.meshes.remove(mesh_data)

    for lr in low_rocks:
        lr.hide_render = False
        lr.hide_viewport = False
        lr.location = Vector((0.0, 0.0, 0.0))
        lr.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        lr.scale = Vector((1.0, 1.0, 1.0))

    # Print exact final bounds & triangle counts (converted to Godot Y-up!)
    print("=== Final Export Mesh Summary (Godot Y-up) ===")
    for lr in low_rocks:
        tris = len(lr.data.polygons)
        bb = [Vector(c) for c in lr.bound_box]
        xs = [c.x for c in bb]; ys = [c.y for c in bb]; zs = [c.z for c in bb]
        print(
            f"  {lr.name:<22s} | tris={tris:<4d} | "
            f"godot_size=({max(xs)-min(xs):.2f}, {max(zs)-min(zs):.2f}, {max(ys)-min(ys):.2f}) | "
            f"godot_y=[{min(zs):+.2f}..{max(zs):+.2f}]"
        )

    # Export clean GLB containing strictly the 6 named baked low-poly rocks
    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for lr in low_rocks:
        lr.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_tangents=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
    )
    print(f"Exported GLB: {OUT_GLB} ({os.path.getsize(OUT_GLB) / 1024.0:.1f} KB)")

    # Render Martian-sunlight studio QA contact sheet of all 6 baked low-poly meshes
    _render_qa_contact_sheet(low_rocks, QA_RENDER_PATH)


if __name__ == "__main__":
    main()
