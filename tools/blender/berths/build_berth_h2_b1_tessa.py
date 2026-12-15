#!/usr/bin/env python3
"""
Blender 5.3.1 AAA Bedroom Hero Prop Pack Builder — H2 B1: Dr. Tessa Lindholm
(34, F, Swedish — Analytical Geochemist, Nordic Geochem, Hab 2)

100% Pure Gemini Neon (Blender 5.3.1 bmesh + 2K procedural PIL/NumPy art — ZERO AI image gen).
Budget Guarantees:
  - Total triangles <= 12,000
  - Packed PBR materials <= 6 (exact: 6)
  - ZERO lights in GLB
  - Every resting prop strictly flush at y_min == 0.0000 m in Godot coordinates
  - Every wall art strictly flush at z_min == -0.0200 m (facing +Z, ready for wall_s_z / wall_n_z)

Exports:
  C:/Users/Samuel/Documents/Mars/Watney-Protocol/game/assets/props/berths/berth_h2_b1_tessa_props.glb

Exact Named Root Nodes (6):
  1. WallArt_South_SwedishBirch        (0.78 x 0.48 m)
  2. WallArt_North_EvaporiteChart      (0.68 x 0.40 m composite: framed chart + pinned T2 pace card)
  3. DeskProp_PourOverCoffeeSet        (brushed-copper gooseneck kettle + ceramic V60 + glass carafe + digital scale)
  4. DeskProp_SourdoughJarAndNotebooks (glass bail jar w/ "SOL 1 MOTHER" + 2 linen notebooks + 2 micron pens)
  5. Caddy_NordicSlippersAndTote       (sage/oatmeal felt slippers + folded canvas sample-vial pouch)
  6. ShelfTop_VialRackAndTimer         (birch 5-vial reference rack + countdown timer + ceramic bud vase w/ dried flax)
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

REPO_ROOT = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol"
OUT_GLB = os.path.join(REPO_ROOT, "game", "assets", "props", "berths", "berth_h2_b1_tessa_props.glb")
SCRATCH_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\berths_qa\h2_b1_tessa"
TEX_DIR = os.path.join(SCRATCH_DIR, "textures")
TEX_GEN_SCRIPT = os.path.join(SCRATCH_DIR, "generate_tessa_textures.py")
STATS_JSON = os.path.join(SCRATCH_DIR, "prop_pack_stats.json")

os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE CONVERSION
#   Godot (gx, gy, gz) [+X Right, +Y Up, +Z Forward/Into Room]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)!
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gsize(sx: float, sy: float, sz: float) -> Vector:
    return Vector((float(sx), float(sz), float(sy)))


def geuler_yxz(pitch_x_deg: float = 0.0, yaw_y_deg: float = 0.0, roll_z_deg: float = 0.0) -> Euler:
    rx = math.radians(pitch_x_deg)
    ry = math.radians(-roll_z_deg)
    rz = math.radians(yaw_y_deg)
    return Euler((rx, ry, rz), "YXZ")


def ensure_textures() -> None:
    req = [
        "tessa_art_birch_2k.png",
        "tessa_art_evaporite_2k.png",
        "tessa_hero_atlas_alb.png",
        "tessa_hero_atlas_orm.png",
        "tessa_hero_atlas_nrm.png",
        "tessa_hero_atlas_emi.png",
        "tessa_copper_alb.png",
        "tessa_copper_orm.png",
        "tessa_copper_nrm.png",
        "tessa_steel_alb.png",
        "tessa_steel_orm.png",
        "tessa_steel_nrm.png",
    ]
    if all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        return
    if os.path.exists(TEX_GEN_SCRIPT):
        subprocess.run(["py", TEX_GEN_SCRIPT, TEX_DIR], check=True)
    else:
        raise FileNotFoundError(f"Missing texture generator at {TEX_GEN_SCRIPT}")


# ---------------------------------------------------------------------------
# EXACT UV RECTS FOR 2K NORDIC HERO ATLAS (u: 0..1 L->R, v: 0..1 B->T)
# ---------------------------------------------------------------------------
UV_BIRCH          = (0.015, 0.515, 0.485, 0.985)
UV_CERAMIC_V60    = (0.515, 0.765, 0.735, 0.985)
UV_STONEWARE_VASE = (0.765, 0.765, 0.985, 0.985)
UV_SOURDOUGH      = (0.515, 0.515, 0.735, 0.735)
UV_COFFEE_LIQ     = (0.765, 0.640, 0.860, 0.735)
UV_COFFEE_GROUNDS = (0.890, 0.640, 0.985, 0.735)
UV_PAPER_FILTER   = (0.765, 0.515, 0.860, 0.610)
UV_FLAX           = (0.890, 0.515, 0.985, 0.610)

UV_FELT_SAGE      = (0.015, 0.265, 0.235, 0.485)
UV_FELT_OATMEAL   = (0.265, 0.265, 0.485, 0.485)
UV_CANVAS         = (0.015, 0.015, 0.235, 0.235)
UV_LINEN_SLATE    = (0.265, 0.015, 0.360, 0.235)
UV_SOLE_SUEDE     = (0.390, 0.140, 0.485, 0.235)
UV_PAGES          = (0.390, 0.015, 0.485, 0.110)

UV_MATTE_BLACK    = (0.515, 0.265, 0.735, 0.485)
UV_LABEL_SOL1     = (0.752, 0.377, 0.998, 0.498)
UV_SCALE_LED      = (0.752, 0.252, 0.998, 0.373)
UV_NB_LABEL_1     = (0.502, 0.189, 0.748, 0.248)
UV_NB_LABEL_2     = (0.502, 0.127, 0.748, 0.186)
UV_POUCH_PATCH    = (0.502, 0.002, 0.623, 0.123)
UV_TIMER_FACE     = (0.627, 0.002, 0.748, 0.123)


def uv_vial_label(idx: int) -> tuple[float, float, float, float]:
    vy0 = 1536 + idx * 102 + 2
    vy1 = min(2048, 1536 + (idx + 1) * 102) - 2
    return (0.751, 1.0 - vy1 / 2048.0, 0.943, 1.0 - vy0 / 2048.0)


def uv_vial_liquid(idx: int) -> tuple[float, float, float, float]:
    vy0 = 1536 + idx * 102 + 6
    vy1 = min(2048, 1536 + (idx + 1) * 102) - 6
    return (0.952, 1.0 - vy1 / 2048.0, 0.994, 1.0 - vy0 / 2048.0)


# ---------------------------------------------------------------------------
# BLENDER 5.3.1 PBR MATERIALS (STRICTLY 6 MATERIALS <= 6 BUDGET!)
# ---------------------------------------------------------------------------
def _load_packed_img(filename: str, colorspace: str = "sRGB") -> bpy.types.Image:
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def _get_gltf_ao_group() -> bpy.types.NodeTree:
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def create_materials() -> tuple[list[bpy.types.Material], dict[str, int]]:
    ao_tree = _get_gltf_ao_group()

    def make_art_mat(name: str, filename: str, roughness: float = 0.78) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _load_packed_img(filename, "sRGB")
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = 0.0
        return mat

    def make_pbr_mat(name: str, prefix: str, normal_str: float = 1.0, has_emi: bool = False) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        t_alb = nt.nodes.new("ShaderNodeTexImage")
        t_alb.image = _load_packed_img(f"{prefix}_alb.png", "sRGB")
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = _load_packed_img(f"{prefix}_orm.png", "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        ao_grp = nt.nodes.new("ShaderNodeGroup")
        ao_grp.node_tree = ao_tree
        nt.links.new(sep.outputs["Red"], ao_grp.inputs["Occlusion"])

        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.image = _load_packed_img(f"{prefix}_nrm.png", "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        if has_emi:
            t_emi = nt.nodes.new("ShaderNodeTexImage")
            t_emi.image = _load_packed_img(f"{prefix}_emi.png", "sRGB")
            nt.links.new(t_emi.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1.05
        return mat

    # 6. Optical Borosilicate Lab Glass (dark optical albedo so zero milky haze, crisp white specular rim!)
    mat_glass = bpy.data.materials.new(name="Mat_Borosilicate_Glass")
    mat_glass.use_nodes = True
    mat_glass.use_backface_culling = True
    if hasattr(mat_glass, "blend_method"):
        mat_glass.blend_method = "BLEND"
    bsdf_g = mat_glass.node_tree.nodes.get("Principled BSDF")
    bsdf_g.inputs["Base Color"].default_value = (0.14, 0.22, 0.24, 1.0)
    bsdf_g.inputs["Roughness"].default_value = 0.04
    bsdf_g.inputs["Metallic"].default_value = 0.14
    bsdf_g.inputs["Alpha"].default_value = 0.22
    if "IOR" in bsdf_g.inputs:
        bsdf_g.inputs["IOR"].default_value = 1.47

    mats = [
        make_art_mat("Mat_Art_BirchWood_2K", "tessa_art_birch_2k.png", roughness=0.78),
        make_art_mat("Mat_Art_EvaporiteChart_2K", "tessa_art_evaporite_2k.png", roughness=0.82),
        make_pbr_mat("Mat_Nordic_Hero_Atlas_2K", "tessa_hero_atlas", normal_str=0.95, has_emi=True),
        make_pbr_mat("Mat_Brushed_Copper", "tessa_copper", normal_str=0.35),
        make_pbr_mat("Mat_Brushed_Steel_Chrome", "tessa_steel", normal_str=0.45),
        mat_glass,
    ]
    idx = {
        "art_birch": 0,
        "art_evap": 1,
        "atlas": 2,
        "copper": 3,
        "steel": 4,
        "glass": 5,
    }
    return mats, idx


# ---------------------------------------------------------------------------
# BMESH SCULPTING & UV PRIMITIVES (ALL IN GODOT COORDINATES!)
# ---------------------------------------------------------------------------
def _uv_box_project(bm: bmesh.types.BMesh, faces: list, uv_rect: tuple[float, float, float, float]) -> None:
    if not faces:
        return
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    pts = [v.co for f in faces for v in f.verts]
    minx, maxx = min(p.x for p in pts), max(p.x for p in pts)
    miny, maxy = min(p.y for p in pts), max(p.y for p in pts)
    minz, maxz = min(p.z for p in pts), max(p.z for p in pts)
    rx = max(maxx - minx, 1e-5)
    ry = max(maxy - miny, 1e-5)
    rz = max(maxz - minz, 1e-5)
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if ax >= ay and ax >= az:
                pu = (c.y - miny) / ry
                pv = (c.z - minz) / rz
            elif ay >= ax and ay >= az:
                pu = (c.x - minx) / rx
                pv = (c.z - minz) / rz
            else:
                pu = (c.x - minx) / rx
                pv = (c.y - miny) / ry
            lp[uv_layer].uv = (u0 + pu * du, v0 + pv * dv)


def add_quad_g(
    bm: bmesh.types.BMesh,
    p_bl: tuple[float, float, float],
    p_br: tuple[float, float, float],
    p_tr: tuple[float, float, float],
    p_tl: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> None:
    """Adds a single exact UV-mapped quad in Godot coords (CCW from front -> normal toward viewer)."""
    uv_layer = bm.loops.layers.uv.verify()
    v0 = bm.verts.new(gvec(*p_bl))
    v1 = bm.verts.new(gvec(*p_br))
    v2 = bm.verts.new(gvec(*p_tr))
    v3 = bm.verts.new(gvec(*p_tl))
    f = bm.faces.new((v0, v1, v2, v3))
    f.material_index = mat_idx
    f.smooth = False
    u0, v0_, u1, v1_ = uv_rect
    uvs = [(u0, v0_), (u1, v0_), (u1, v1_), (u0, v1_)]
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv


def add_box(
    bm: bmesh.types.BMesh,
    center_g: tuple[float, float, float],
    size_g: tuple[float, float, float],
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    bevel: float = 0.0,
    bevel_segs: int = 1,
    rot_euler_g: tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = False,
) -> list:
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=gsize(sx, sy, sz), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        b = min(bevel, min(sx, sy, sz) * 0.42)
        res = bmesh.ops.bevel(bm, geom=edges, offset=b, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
        verts = list({v for v in verts if v.is_valid} | {v for v in res.get("verts", []) if v.is_valid})
    if any(abs(a) > 1e-5 for a in rot_euler_g):
        rot_m = geuler_yxz(*rot_euler_g).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot_m, verts=verts)
    bmesh.ops.translate(bm, vec=gvec(*center_g), verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _uv_box_project(bm, faces, uv_rect)
    return faces


def add_lathe(
    bm: bmesh.types.BMesh,
    center_xz: tuple[float, float],
    profile: list[tuple[float, float]],
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_bottom: bool = True,
    cap_top: bool = True,
    smooth: bool = True,
    spiral_flutes: int = 0,
    flute_amp: float = 0.0,
    flute_twist_rad: float = 0.0,
    spout_lip_yaw_rad: float | None = None,
    spout_lip_amp: float = 0.0,
) -> list:
    """Revolves (radius, y_godot) profile around vertical axis at (cx, cz). Supports spiral flutes & pouring lips!"""
    uv_layer = bm.loops.layers.uv.verify()
    cx, cz = center_xz
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n_rings = len(profile)
    rings: list[list[bmesh.types.BMVert]] = []

    y_min = min(p[1] for p in profile)
    y_max = max(p[1] for p in profile)
    yr = max(y_max - y_min, 1e-5)

    for ri, (rad, yg) in enumerate(profile):
        t_h = (yg - y_min) / yr
        ring = []
        for si in range(segs):
            ang = (si / float(segs)) * math.tau
            r_eff = rad
            if spiral_flutes > 0 and flute_amp > 0.0:
                # Taper flutes softly near very bottom/top rims
                env = math.sin(min(1.0, max(0.0, t_h)) * math.pi) ** 0.45
                r_eff += math.sin(ang * spiral_flutes + t_h * flute_twist_rad) * flute_amp * env
            if spout_lip_yaw_rad is not None and spout_lip_amp > 0.0 and ri >= n_rings - 2:
                # Subtle pouring lip pinch near top rim
                da = math.atan2(math.sin(ang - spout_lip_yaw_rad), math.cos(ang - spout_lip_yaw_rad))
                if abs(da) < 0.55:
                    bump = (math.cos(da / 0.55 * math.pi * 0.5) ** 2) * spout_lip_amp * (1.0 if ri == n_rings - 1 else 0.45)
                    r_eff += bump
            gx = cx + math.cos(ang) * r_eff
            gz = cz + math.sin(ang) * r_eff
            ring.append(bm.verts.new(gvec(gx, yg, gz)))
        rings.append(ring)

    created_faces = []
    for ri in range(n_rings - 1):
        tv0 = ri / float(n_rings - 1)
        tv1 = (ri + 1) / float(n_rings - 1)
        for si in range(segs):
            sn = (si + 1) % segs
            v_a = rings[ri][si]
            v_b = rings[ri][sn]
            v_c = rings[ri + 1][sn]
            v_d = rings[ri + 1][si]
            # Check outward winding in Blender coords:
            # ang increases CCW in (gx, gz), which is CW in (bx, by)=(gx, -gz)!
            # So (v_a, v_d, v_c, v_b) has outward normal!
            f = bm.faces.new((v_a, v_d, v_c, v_b))
            f.material_index = mat_idx
            f.smooth = smooth
            tu0 = si / float(segs)
            tu1 = (si + 1) / float(segs)
            f.loops[0][uv_layer].uv = (u0 + tu0 * du, v0 + tv0 * dv)
            f.loops[1][uv_layer].uv = (u0 + tu0 * du, v0 + tv1 * dv)
            f.loops[2][uv_layer].uv = (u0 + tu1 * du, v0 + tv1 * dv)
            f.loops[3][uv_layer].uv = (u0 + tu1 * du, v0 + tv0 * dv)
            created_faces.append(f)

    if cap_bottom and profile[0][0] > 1e-5:
        vc = bm.verts.new(gvec(cx, profile[0][1], cz))
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((vc, rings[0][si], rings[0][sn]))
            f.material_index = mat_idx
            f.smooth = False
            for lp in f.loops:
                lp[uv_layer].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)
            created_faces.append(f)

    if cap_top and profile[-1][0] > 1e-5:
        vc = bm.verts.new(gvec(cx, profile[-1][1], cz))
        for si in range(segs):
            sn = (si + 1) % segs
            f = bm.faces.new((vc, rings[-1][sn], rings[-1][si]))
            f.material_index = mat_idx
            f.smooth = False
            for lp in f.loops:
                lp[uv_layer].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)
            created_faces.append(f)

    bmesh.ops.recalc_face_normals(bm, faces=created_faces)
    return created_faces


def add_swept_tube(
    bm: bmesh.types.BMesh,
    pts_g: list[tuple[float, float, float]],
    radii: list[float],
    radial_segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_start: bool = True,
    cap_end: bool = True,
    end_bevel_dir_g: tuple[float, float, float] | None = None,
    elliptical_scale: tuple[float, float] = (1.0, 1.0),
) -> list:
    """Sweeps a smooth parallel-transport circular/elliptical tube along a 3D Godot path."""
    uv_layer = bm.loops.layers.uv.verify()
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    pts = [gvec(*p) for p in pts_g]
    n = len(pts)
    assert n >= 2

    # Compute smooth tangents & parallel-transport frames (zero twist!)
    tangents = []
    for i in range(n):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        tangents.append(t)

    up_ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.92 else Vector((1.0, 0.0, 0.0))
    n_vec = tangents[0].cross(up_ref).normalized()
    b_vec = tangents[0].cross(n_vec).normalized()
    frames = [(n_vec, b_vec)]
    for i in range(1, n):
        t_prev = tangents[i - 1]
        t_cur = tangents[i]
        axis = t_prev.cross(t_cur)
        if axis.length > 1e-6:
            ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_cur))))
            rot = Matrix.Rotation(ang, 3, axis.normalized())
            n_vec = (rot @ n_vec).normalized()
            b_vec = t_cur.cross(n_vec).normalized()
        frames.append((n_vec, b_vec))

    sx_e, sy_e = elliptical_scale
    rings = []
    for i in range(n):
        p = pts[i]
        r = radii[i]
        nv, bv = frames[i]
        ring = []
        for s in range(radial_segs):
            ang = (s / float(radial_segs)) * math.tau
            off = nv * (math.cos(ang) * r * sx_e) + bv * (math.sin(ang) * r * sy_e)
            if i == n - 1 and end_bevel_dir_g is not None:
                # Bevel pour tip subtly along bevel direction
                bd = gvec(*end_bevel_dir_g).normalized()
                off += tangents[-1] * (off.dot(bd) * 0.55)
            ring.append(bm.verts.new(p + off))
        rings.append(ring)

    faces = []
    for i in range(n - 1):
        tv0 = i / float(n - 1)
        tv1 = (i + 1) / float(n - 1)
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.material_index = mat_idx
            f.smooth = True
            tu0 = s / float(radial_segs)
            tu1 = (s + 1) / float(radial_segs)
            f.loops[0][uv_layer].uv = (u0 + tu0 * du, v0 + tv0 * dv)
            f.loops[1][uv_layer].uv = (u0 + tu1 * du, v0 + tv0 * dv)
            f.loops[2][uv_layer].uv = (u0 + tu1 * du, v0 + tv1 * dv)
            f.loops[3][uv_layer].uv = (u0 + tu0 * du, v0 + tv1 * dv)
            faces.append(f)

    if cap_start:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        f.smooth = False
        for lp in f.loops:
            lp[uv_layer].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)
        faces.append(f)
    if cap_end:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx
        f.smooth = False
        for lp in f.loops:
            lp[uv_layer].uv = (u0 + 0.5 * du, v0 + 0.5 * dv)
        faces.append(f)

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_curved_label_arc(
    bm: bmesh.types.BMesh,
    center_xz: tuple[float, float],
    radius: float,
    y_bot: float,
    y_top: float,
    yaw_center_rad: float,
    arc_span_rad: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
) -> list:
    """Adds a sleek outward-facing curved label strip wrapping a cylindrical jar/vial!
    yaw_center_rad = 0 -> +Z face (front toward viewer!), +X is to the right of viewer looking at +Z face!
    Wait: facing +Z means viewer is at +Z looking toward -Z -> viewer's RIGHT is +X, viewer's LEFT is -X!
    So u=0 should be at -X side (yaw = yaw_center - half), u=1 at +X side (yaw = yaw_center + half)!
    """
    uv_layer = bm.loops.layers.uv.verify()
    cx, cz = center_xz
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    bot_v = []
    top_v = []
    for i in range(segs + 1):
        t = i / float(segs)
        ang = yaw_center_rad + (t - 0.5) * arc_span_rad
        # ang = 0 -> (sin=0, cos=1) -> +Z! ang < 0 -> -X (left); ang > 0 -> +X (right)!
        gx = cx + math.sin(ang) * radius
        gz = cz + math.cos(ang) * radius
        bot_v.append(bm.verts.new(gvec(gx, y_bot, gz)))
        top_v.append(bm.verts.new(gvec(gx, y_top, gz)))

    faces = []
    for i in range(segs):
        # Outward normal points radially outward (+Z at ang=0):
        # In Godot: (bot[i], bot[i+1], top[i+1], top[i]) has right=(+X), up=(+Y) -> right x up = +Z (OUTWARD!)
        f = bm.faces.new((bot_v[i], bot_v[i + 1], top_v[i + 1], top_v[i]))
        f.material_index = mat_idx
        f.smooth = True
        tu0 = i / float(segs)
        tu1 = (i + 1) / float(segs)
        f.loops[0][uv_layer].uv = (u0 + tu0 * du, v0)
        f.loops[1][uv_layer].uv = (u0 + tu1 * du, v0)
        f.loops[2][uv_layer].uv = (u0 + tu1 * du, v1)
        f.loops[3][uv_layer].uv = (u0 + tu0 * du, v1)
        faces.append(f)
    return faces


def add_cylinder_g(
    bm: bmesh.types.BMesh,
    p0_g: tuple[float, float, float],
    p1_g: tuple[float, float, float],
    r0: float,
    r1: float,
    segs: int,
    mat_idx: int,
    uv_rect: tuple[float, float, float, float],
    cap_ends: bool = True,
) -> list:
    return add_swept_tube(bm, [p0_g, p1_g], [r0, r1], segs, mat_idx, uv_rect, cap_start=cap_ends, cap_end=cap_ends)


def eval_cubic_bezier(p0, p1, p2, p3, t: float) -> tuple[float, float, float]:
    u = 1.0 - t
    return (
        u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
        u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
        u**3 * p0[2] + 3 * u**2 * t * p1[2] + 3 * u * t**2 * p2[2] + t**3 * p3[2],
    )


def finish_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    # Attach only materials actually referenced by faces (still keeping global unique count <= 6!)
    used_indices = sorted({p.material_index for p in mesh.polygons})
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for old_i in used_indices:
        mesh.materials.append(mats[old_i])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# PROP 1: WallArt_South_SwedishBirch (0.78 x 0.48 m, flush at z_min = -0.020)
# ---------------------------------------------------------------------------
def build_wallart_birch(mats: list, m: dict) -> bpy.types.Object:
    bm = bmesh.new()
    W, H = 0.780, 0.480
    fw = 0.022  # sleek Scandinavian pale-birch face width
    fd = 0.026  # depth z in [-0.020, +0.006]
    zc = -0.020 + fd * 0.5  # -0.007

    # 4 pale birch mitred-style frame rails (beveled crisp Scandinavian moulding!)
    add_box(bm, (0.0, H * 0.5 - fw * 0.5, zc), (W, fw, fd), m["atlas"], UV_BIRCH, bevel=0.0025)
    add_box(bm, (0.0, -H * 0.5 + fw * 0.5, zc), (W, fw, fd), m["atlas"], UV_BIRCH, bevel=0.0025)
    add_box(bm, (-W * 0.5 + fw * 0.5, 0.0, zc), (fw, H - fw * 2.0, fd), m["atlas"], UV_BIRCH, bevel=0.0025)
    add_box(bm, (W * 0.5 - fw * 0.5, 0.0, zc), (fw, H - fw * 2.0, fd), m["atlas"], UV_BIRCH, bevel=0.0025)

    # Solid recessed backing board (z in [-0.020, -0.011])
    iw, ih = W - fw * 2.0 + 0.004, H - fw * 2.0 + 0.004
    add_box(bm, (0.0, 0.0, -0.0155), (iw, ih, 0.009), m["atlas"], UV_BIRCH, bevel=0.0)

    # Recessed museum-grade Swedish Birch 2K Print (z = -0.009, 15mm rabbet shadow recess!)
    aw, ah = (W - fw * 2.0) * 0.5, (H - fw * 2.0) * 0.5
    add_quad_g(
        bm,
        (-aw, -ah, -0.009),
        (+aw, -ah, -0.009),
        (+aw, +ah, -0.009),
        (-aw, +ah, -0.009),
        m["art_birch"],
        (0.002, 0.002, 0.998, 0.998),
    )
    return finish_mesh_obj("WallArt_South_SwedishBirch", bm, mats)


# ---------------------------------------------------------------------------
# PROP 2: WallArt_North_EvaporiteChart (0.68 x 0.40 m composite, flush z_min = -0.020)
#   Left: Framed Martian Evaporite Ion Chemistry Print (0.47 x 0.40 m)
#   Right: Separate 3D Pinned T2 Treadmill Running-Pace Card + Brushed-Steel Thumbtack
# ---------------------------------------------------------------------------
def build_wallart_evaporite(mats: list, m: dict) -> bpy.types.Object:
    bm = bmesh.new()
    # Left framed chart: x in [-0.340, +0.130] -> cx = -0.105, W = 0.470, H = 0.400
    cx_f = -0.105
    W, H = 0.470, 0.400
    fw = 0.018
    fd = 0.024
    zc = -0.020 + fd * 0.5  # -0.008

    add_box(bm, (cx_f, H * 0.5 - fw * 0.5, zc), (W, fw, fd), m["atlas"], UV_BIRCH, bevel=0.0022)
    add_box(bm, (cx_f, -H * 0.5 + fw * 0.5, zc), (W, fw, fd), m["atlas"], UV_BIRCH, bevel=0.0022)
    add_box(bm, (cx_f - W * 0.5 + fw * 0.5, 0.0, zc), (fw, H - fw * 2.0, fd), m["atlas"], UV_BIRCH, bevel=0.0022)
    add_box(bm, (cx_f + W * 0.5 - fw * 0.5, 0.0, zc), (fw, H - fw * 2.0, fd), m["atlas"], UV_BIRCH, bevel=0.0022)
    add_box(bm, (cx_f, 0.0, -0.0155), (W - fw * 1.8, H - fw * 1.8, 0.009), m["atlas"], UV_BIRCH)

    aw, ah = (W - fw * 2.0) * 0.5, (H - fw * 2.0) * 0.5
    add_quad_g(
        bm,
        (cx_f - aw, -ah, -0.009),
        (cx_f + aw, -ah, -0.009),
        (cx_f + aw, +ah, -0.009),
        (cx_f - aw, +ah, -0.009),
        m["art_evap"],
        (0.002, 0.002, 1396.0 / 2048.0, 0.998),
    )

    # Right 3D Pinned T2 Treadmill Running-Pace Card (0.180 x 0.258 m, centered x = +0.250, y = +0.014)
    # Slight authentic 1.8 deg hand-pinned tilt + subtle cardstock thickness!
    cx_c, cy_c = 0.250, 0.014
    cw, ch = 0.180, 0.258
    tilt = math.radians(-1.8)
    ct, st = math.cos(tilt), math.sin(tilt)

    def rot_card(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (cx_c + lx * ct - ly * st, cy_c + lx * st + ly * ct, lz)

    # Thick archival cardstock backing plate (flush near wall z = -0.019..-0.0165)
    add_box(bm, (cx_c, cy_c, -0.018), (cw, ch, 0.0026), m["atlas"], UV_PAGES, rot_euler_g=(0.0, 0.0, -1.8))
    # Printed front face (z = -0.0162, slightly forward so zero z-fighting with backing!)
    add_quad_g(
        bm,
        rot_card(-cw * 0.5, -ch * 0.5, -0.0160),
        rot_card(+cw * 0.5, -ch * 0.5, -0.0160),
        rot_card(+cw * 0.5, +ch * 0.5, -0.0160),
        rot_card(-cw * 0.5, +ch * 0.5, -0.0160),
        m["art_evap"],
        (1448.0 / 2048.0, 1.0 - 932.0 / 1204.0, 2032.0 / 2048.0, 1.0 - 88.0 / 1204.0),
    )
    # Sculpted 3D brushed-steel thumbtack pinning top center of pace card
    px, py, _ = rot_card(0.0, ch * 0.5 - 0.015, 0.0)
    add_cylinder_g(bm, (px, py, -0.0165), (px, py, -0.009), 0.0014, 0.0014, 8, m["steel"], (0.1, 0.1, 0.9, 0.9))
    add_cylinder_g(bm, (px, py, -0.010), (px, py, -0.0075), 0.0062, 0.0052, 14, m["steel"], (0.1, 0.1, 0.9, 0.9))
    return finish_mesh_obj("WallArt_North_EvaporiteChart", bm, mats)


# ---------------------------------------------------------------------------
# PROP 3: DeskProp_PourOverCoffeeSet (y_min == 0.0000 exact!)
#   Placed at (desk_cx + 0.48, desk_top_y, in_z0 + 0.28):
#     - Brushed-copper gooseneck kettle @ local (+0.085, 0, -0.155) -> clear of monitor, wall, mug!
#     - Digital gram scale + glass carafe + fluted ceramic V60 @ local (+0.165, 0, +0.115) -> clear of mat, mug, desk edge!
# ---------------------------------------------------------------------------
def build_pourover_coffee_set(mats: list, m: dict) -> bpy.types.Object:
    bm = bmesh.new()
    bm_g = bmesh.new()

    # =========================================================================
    # 3A. SCULPTED BRUSHED-COPPER GOOSENECK POUR-OVER KETTLE @ (+0.085, 0, -0.155)
    # =========================================================================
    kx, kz = 0.085, -0.155
    # Electric temperature-controlled Nordic base plinth (matte black, y = 0.000..0.015)
    add_lathe(
        bm, (kx, kz),
        [(0.056, 0.000), (0.058, 0.003), (0.058, 0.013), (0.055, 0.015), (0.048, 0.015)],
        24, m["atlas"], UV_MATTE_BLACK, cap_bottom=True, cap_top=True,
    )
    # Brushed-copper rotary temp dial protruding front-right of kettle base
    add_cylinder_g(bm, (kx + 0.024, 0.0075, kz + 0.053), (kx + 0.028, 0.0075, kz + 0.062), 0.0065, 0.0060, 12, m["copper"], (0.1, 0.1, 0.9, 0.9))

    # Tapered sculptural brushed-copper kettle body (y = 0.015..0.140)
    kettle_prof = [
        (0.050, 0.015),
        (0.0545, 0.021),
        (0.0555, 0.036),
        (0.0535, 0.065),
        (0.0495, 0.100),
        (0.0455, 0.128),
        (0.0442, 0.138),
        (0.0458, 0.141),  # rolled copper rim lip
        (0.0432, 0.141),
        (0.0422, 0.136),  # inner lid seat
    ]
    add_lathe(bm, (kx, kz), kettle_prof, 28, m["copper"], (0.02, 0.02, 0.98, 0.98), cap_bottom=True, cap_top=False)

    # Recessed brushed-copper lid (y = 0.136..0.144) + matte-black tactile knob + 3 steam vents
    lid_prof = [
        (0.0418, 0.137),
        (0.0418, 0.1415),
        (0.0385, 0.1435),
        (0.016, 0.1445),
        (0.001, 0.1445),
    ]
    add_lathe(bm, (kx, kz), lid_prof, 22, m["copper"], (0.05, 0.05, 0.95, 0.95), cap_bottom=False, cap_top=True)
    # Brushed-steel thin accent collar + matte-black cylindrical knob
    add_lathe(bm, (kx, kz), [(0.0125, 0.144), (0.013, 0.147)], 14, m["steel"], (0.1, 0.1, 0.9, 0.9), cap_bottom=False, cap_top=True)
    add_lathe(
        bm, (kx, kz),
        [(0.0115, 0.147), (0.0145, 0.151), (0.0150, 0.161), (0.0135, 0.164), (0.002, 0.1645)],
        16, m["atlas"], UV_MATTE_BLACK, cap_bottom=False, cap_top=True,
    )
    # 3 subtle steam vent holes recessed on lid
    for vi in range(3):
        va = math.radians(25 + vi * 28)
        vx = kx + math.cos(va) * 0.027
        vz = kz + math.sin(va) * 0.027
        add_cylinder_g(bm, (vx, 0.1432, vz), (vx, 0.1450, vz), 0.0022, 0.0022, 8, m["atlas"], UV_MATTE_BLACK)

    # GRACEFUL S-CURVED SWAN-NECK GOOSENECK SPOUT!
    # Directed along horizontal angle phi_spout (pointing forward-left toward -X/+Z, clearing monitor & mug!)
    phi_sp = math.radians(150.0)  # cos=-0.866 (-X), sin=+0.500 (+Z)
    dx_s, dz_s = math.cos(phi_sp), math.sin(phi_sp)

    def sp_pt(rad_out: float, y_val: float) -> tuple[float, float, float]:
        return (kx + dx_s * rad_out, y_val, kz + dz_s * rad_out)

    # Multi-segment C1-continuous swan-neck curve (2 segments of cubic Bezier -> unmistakable artisan S-curve!)
    c1 = [sp_pt(0.049, 0.036), sp_pt(0.088, 0.028), sp_pt(0.094, 0.082), sp_pt(0.090, 0.118)]
    c2 = [sp_pt(0.090, 0.118), sp_pt(0.086, 0.148), sp_pt(0.104, 0.154), sp_pt(0.118, 0.146)]
    spout_pts = []
    spout_rads = []
    n_s1, n_s2 = 12, 10
    for i in range(n_s1):
        t = i / float(n_s1)
        spout_pts.append(eval_cubic_bezier(*c1, t))
        spout_rads.append(0.0092 * (1.0 - t) + 0.0066 * t)
    for i in range(n_s2 + 1):
        t = i / float(n_s2)
        spout_pts.append(eval_cubic_bezier(*c2, t))
        spout_rads.append(0.0066 * (1.0 - t) + 0.0046 * t)
    add_swept_tube(
        bm, spout_pts, spout_rads, 12, m["copper"], (0.05, 0.05, 0.95, 0.95),
        cap_start=False, cap_end=False, end_bevel_dir_g=(0.0, 1.0, 0.0),
    )
    # Dark interior bore at spout tip + flared copper weld collar at kettle belly!
    add_cylinder_g(bm, spout_pts[-2], spout_pts[-1], 0.0034, 0.0036, 10, m["atlas"], UV_MATTE_BLACK)
    add_cylinder_g(bm, sp_pt(0.048, 0.036), sp_pt(0.059, 0.035), 0.0135, 0.0098, 12, m["copper"], (0.1, 0.1, 0.9, 0.9))

    # COUNTERWEIGHTED ERGONOMIC ANGLED MATTE-BLACK HANDLE (opposite spout: phi_h = -30 deg -> +X/-Z!)
    phi_h = phi_sp - math.pi
    dx_h, dz_h = math.cos(phi_h), math.sin(phi_h)

    def hd_pt(rad_out: float, y_val: float) -> tuple[float, float, float]:
        return (kx + dx_h * rad_out, y_val, kz + dz_h * rad_out)

    # Copper mounting boss at shoulder
    add_cylinder_g(bm, hd_pt(0.043, 0.121), hd_pt(0.055, 0.123), 0.010, 0.0085, 12, m["copper"], (0.1, 0.1, 0.9, 0.9))
    # Swept sculptural matte-black counterweight handle (oval ergonomic cross-section!)
    h_curve = [hd_pt(0.050, 0.122), hd_pt(0.088, 0.128), hd_pt(0.098, 0.094), hd_pt(0.089, 0.040)]
    h_pts = [eval_cubic_bezier(*h_curve, i / 12.0) for i in range(13)]
    h_rads = [0.0072 + 0.0028 * math.sin((i / 12.0) * math.pi) + 0.0025 * (i / 12.0) for i in range(13)]
    add_swept_tube(bm, h_pts, h_rads, 10, m["atlas"], UV_MATTE_BLACK, cap_start=True, cap_end=True, elliptical_scale=(0.68, 1.15))

    # =========================================================================
    # 3B. MINIMALIST DIGITAL COFFEE GRAM SCALE @ local (+0.165, 0.000, +0.115)
    #     100% clear right of leather desk mat (+0.100), clear of mug, clear of desk edge (+0.240)!
    # =========================================================================
    sx, sz = 0.165, 0.115
    # 4 tiny rubber feet (y = 0.000..0.002)
    for fx in (-0.044, 0.044):
        for fz in (-0.048, 0.048):
            add_cylinder_g(bm, (sx + fx, 0.000, sz + fz), (sx + fx, 0.0025, sz + fz), 0.006, 0.006, 8, m["atlas"], UV_MATTE_BLACK)
    # Main chamfered matte-black digital scale chassis (y = 0.002..0.019)
    add_box(bm, (sx, 0.0105, sz), (0.110, 0.017, 0.120), m["atlas"], UV_MATTE_BLACK, bevel=0.0028)
    # Recessed dark silicone heat pad on weighing platform (y = 0.019..0.022)
    add_box(bm, (sx, 0.0205, sz - 0.008), (0.098, 0.003, 0.094), m["atlas"], UV_MATTE_BLACK, bevel=0.001)
    # Crisp glowing digital LED readout strip ("02:14  18.0g") on front top deck edge!
    add_quad_g(
        bm,
        (sx - 0.046, 0.0194, sz + 0.056),
        (sx + 0.046, 0.0194, sz + 0.056),
        (sx + 0.046, 0.0194, sz + 0.036),
        (sx - 0.046, 0.0194, sz + 0.036),
        m["atlas"],
        UV_SCALE_LED,
    )

    # =========================================================================
    # 3C. BOROSILICATE GLASS RANGE CARAFE seated flush on scale pad (y = 0.022..0.120)
    # =========================================================================
    cx_v, cz_v = sx, sz - 0.008
    # Glass server outer vessel (into bm_g so crystal clear without opaque black shadow!)
    carafe_prof = [
        (0.042, 0.022),
        (0.048, 0.029),
        (0.049, 0.048),
        (0.045, 0.072),
        (0.038, 0.094),
        (0.0355, 0.108),
        (0.0385, 0.119),
        (0.0360, 0.119),
    ]
    add_lathe(
        bm_g, (cx_v, cz_v), carafe_prof, 22, m["glass"], (0.0, 0.0, 1.0, 1.0),
        cap_bottom=True, cap_top=False, spout_lip_yaw_rad=math.radians(150.0), spout_lip_amp=0.006,
    )
    # Dark brewed coffee liquid resting inside carafe (opaque glossy dark espresso!)
    coffee_prof = [
        (0.040, 0.026),
        (0.0455, 0.032),
        (0.046, 0.048),
        (0.0435, 0.068),
        (0.039, 0.067),
        (0.001, 0.0665),
    ]
    add_lathe(bm, (cx_v, cz_v), coffee_prof, 16, m["atlas"], UV_COFFEE_LIQ, cap_bottom=True, cap_top=True)

    # Matte-black carafe neck band seated cleanly PROUD (+2.2 mm) outside glass taper (ZERO sawtooth z-fighting!)
    add_lathe(
        bm, (cx_v, cz_v),
        [(0.0412, 0.092), (0.0416, 0.095), (0.0392, 0.108), (0.0398, 0.112), (0.0378, 0.112)],
        22, m["atlas"], UV_MATTE_BLACK, cap_bottom=False, cap_top=False,
    )
    ch_ang = math.radians(-28.0)
    dx_c, dz_c = math.cos(ch_ang), math.sin(ch_ang)
    ch_pts = [
        eval_cubic_bezier(
            (cx_v + dx_c * 0.036, 0.104, cz_v + dz_c * 0.036),
            (cx_v + dx_c * 0.070, 0.102, cz_v + dz_c * 0.070),
            (cx_v + dx_c * 0.072, 0.056, cz_v + dz_c * 0.072),
            (cx_v + dx_c * 0.047, 0.044, cz_v + dz_c * 0.047),
            i / 9.0,
        )
        for i in range(10)
    ]
    add_swept_tube(bm, ch_pts, [0.0048] * 10, 8, m["atlas"], UV_MATTE_BLACK, elliptical_scale=(0.65, 1.3))

    # =========================================================================
    # 3D. FLUTED OFF-WHITE CERAMIC V60 POUR-OVER DRIPPER (y = 0.119..0.212)
    # =========================================================================
    # Circular glazed ceramic base flange resting flush on carafe rim
    add_lathe(
        bm, (cx_v, cz_v),
        [(0.032, 0.118), (0.048, 0.119), (0.049, 0.123), (0.047, 0.125), (0.022, 0.125)],
        24, m["atlas"], UV_CERAMIC_V60, cap_bottom=True, cap_top=True,
    )
    # TRUE 3D SPIRAL-FLUTED 60-DEG CERAMIC V60 CONE (16 helical spiral ribs!)
    v60_outer = [
        (0.021, 0.124),
        (0.030, 0.145),
        (0.039, 0.167),
        (0.048, 0.189),
        (0.0565, 0.209),
        (0.0550, 0.212),
        (0.0515, 0.210),
        (0.038, 0.174),
        (0.018, 0.128),
    ]
    add_lathe(
        bm, (cx_v, cz_v), v60_outer, 32, m["atlas"], UV_CERAMIC_V60,
        cap_bottom=False, cap_top=False,
        spiral_flutes=16, flute_amp=0.0024, flute_twist_rad=math.radians(72.0),
    )
    # Sculpted ceramic D-loop side handle on V60 (+X/-Z aligned with carafe handle)
    vh_pts = [
        eval_cubic_bezier(
            (cx_v + dx_c * 0.050, 0.200, cz_v + dz_c * 0.050),
            (cx_v + dx_c * 0.082, 0.198, cz_v + dz_c * 0.082),
            (cx_v + dx_c * 0.078, 0.142, cz_v + dz_c * 0.078),
            (cx_v + dx_c * 0.036, 0.138, cz_v + dz_c * 0.036),
            i / 9.0,
        )
        for i in range(10)
    ]
    add_swept_tube(bm, vh_pts, [0.0046] * 10, 8, m["atlas"], UV_CERAMIC_V60, elliptical_scale=(0.65, 1.35))

    # Folded unbleached paper coffee filter peeking 9 mm above ceramic V60 rim!
    filt_prof = [
        (0.017, 0.132),
        (0.034, 0.168),
        (0.051, 0.206),
        (0.056, 0.220),
        (0.0545, 0.220),
        (0.038, 0.180),
    ]
    add_lathe(bm, (cx_v, cz_v), filt_prof, 18, m["atlas"], UV_PAPER_FILTER, cap_bottom=False, cap_top=False)
    # Moist bloomed dark coffee grounds bed resting inside paper filter cone
    add_lathe(
        bm, (cx_v, cz_v),
        [(0.039, 0.182), (0.036, 0.185), (0.022, 0.180), (0.001, 0.178)],
        16, m["atlas"], UV_COFFEE_GROUNDS, cap_bottom=False, cap_top=True,
    )

    root_obj = finish_mesh_obj("DeskProp_PourOverCoffeeSet", bm, mats)
    finish_mesh_obj("PourOver_CarafeGlass", bm_g, mats, parent=root_obj)
    return root_obj


# ---------------------------------------------------------------------------
# PROP 4: DeskProp_SourdoughJarAndNotebooks (y_min == 0.0000 exact!)
#   Placed at (desk_cx - 0.46, desk_top_y, in_z0 + 0.42) — wide open walnut desk!
#     - Transparent glass bail-lid mason jar w/ starter & "SOL 1 MOTHER" tape label
#     - 2 linen-bound analytical notebooks (slate + sage) w/ cover labels & bookmark
#     - 2 slim black micron fineliner pens (1 capped on notebook, 1 uncapped w/ detached cap!)
# ---------------------------------------------------------------------------
def build_sourdough_and_notebooks(mats: list, m: dict) -> bpy.types.Object:
    bm = bmesh.new()
    bm_g = bmesh.new()

    # =========================================================================
    # 4A. SCULPTED GLASS BAIL-LID MASON JAR ("SOL 1 MOTHER") @ local (-0.092, 0, -0.038)
    # =========================================================================
    jx, jz = -0.092, -0.038
    jar_prof = [
        (0.038, 0.000),
        (0.043, 0.006),
        (0.044, 0.018),
        (0.044, 0.090),
        (0.041, 0.101),
        (0.0355, 0.107),
        (0.0355, 0.114),
        (0.0375, 0.116),
        (0.0345, 0.116),
        (0.0335, 0.104),
    ]
    add_lathe(bm_g, (jx, jz), jar_prof, 22, m["glass"], (0.0, 0.0, 1.0, 1.0), cap_bottom=True, cap_top=False)
    # Hinged domed glass lid sitting atop white silicone gasket
    lid_g_prof = [
        (0.0375, 0.119),
        (0.0380, 0.123),
        (0.0345, 0.128),
        (0.0250, 0.132),
        (0.001, 0.133),
    ]
    add_lathe(bm_g, (jx, jz), lid_g_prof, 18, m["glass"], (0.0, 0.0, 1.0, 1.0), cap_bottom=True, cap_top=True)

    # White silicone bail-jar rubber sealing gasket ring + pull tab
    add_lathe(
        bm, (jx, jz),
        [(0.035, 0.1145), (0.0388, 0.1155), (0.0388, 0.1190), (0.035, 0.1195)],
        18, m["atlas"], UV_CERAMIC_V60, cap_bottom=False, cap_top=False,
    )
    add_box(bm, (jx - 0.042, 0.1172, jz), (0.012, 0.003, 0.010), m["atlas"], UV_CERAMIC_V60, bevel=0.001)

    # Creamy bubbly sourdough starter culture inside jar (y = 0.008..0.074, organic dome!)
    starter_prof = [
        (0.037, 0.008),
        (0.0398, 0.014),
        (0.0398, 0.068),
        (0.0350, 0.0725),
        (0.0200, 0.0750),
        (0.001, 0.0758),
    ]
    add_lathe(bm, (jx, jz), starter_prof, 18, m["atlas"], UV_SOURDOUGH, cap_bottom=True, cap_top=True)

    # CRISP CURVED WHITE MASKING-TAPE LABEL READING "SOL 1 MOTHER" facing +Z (+12 deg yaw!)
    add_curved_label_arc(
        bm, (jx, jz), radius=0.0450, y_bot=0.048, y_top=0.086,
        yaw_center_rad=math.radians(10.0), arc_span_rad=math.radians(114.0),
        segs=14, mat_idx=m["atlas"], uv_rect=UV_LABEL_SOL1,
    )

    # Real 3D brushed stainless-steel Kilner wire bail clamp!
    # 1. Neck wire collar loop around y = 0.105
    neck_ring = [
        (jx + math.cos(a) * 0.0382, 0.105, jz + math.sin(a) * 0.0382)
        for a in [(i / 20.0) * math.tau for i in range(21)]
    ]
    add_swept_tube(bm, neck_ring, [0.0015] * 21, 6, m["steel"], (0.1, 0.1, 0.9, 0.9), cap_start=False, cap_end=False)
    # 2. Top arched over-the-lid clamping wire bail (spans from -Z hinge to +Z latch across lid crown!)
    bail_top = [
        (jx, 0.106, jz - 0.039),
        (jx, 0.123, jz - 0.040),
        (jx, 0.1355, jz - 0.020),
        (jx, 0.1365, jz),
        (jx, 0.1355, jz + 0.020),
        (jx, 0.123, jz + 0.040),
        (jx, 0.112, jz + 0.042),
    ]
    add_swept_tube(bm, bail_top, [0.0015] * len(bail_top), 6, m["steel"], (0.1, 0.1, 0.9, 0.9))
    # 3. Front clamping lever bail on +X/+Z side (angled down neatly against shoulder!)
    lever_pts = [
        (jx - 0.011, 0.112, jz + 0.042),
        (jx - 0.012, 0.095, jz + 0.048),
        (jx, 0.092, jz + 0.049),
        (jx + 0.012, 0.095, jz + 0.048),
        (jx + 0.011, 0.112, jz + 0.042),
    ]
    add_swept_tube(bm, lever_pts, [0.0014] * len(lever_pts), 6, m["steel"], (0.1, 0.1, 0.9, 0.9))

    # =========================================================================
    # 4B. TWO CRISP LINEN-BOUND ANALYTICAL NOTEBOOKS @ local (+0.056, 0, +0.024)
    # =========================================================================
    def add_notebook(cx: float, y_base: float, cz: float, w: float, h: float, d: float,
                     yaw_deg: float, cover_uv: tuple, label_uv: tuple, has_band: bool, has_ribbon: bool) -> None:
        yr = math.radians(yaw_deg)
        cy_, sy_ = math.cos(yr), math.sin(yr)

        def nb_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            # Godot Y rotation: x' = x*cos + z*sin, z' = -x*sin + z*cos
            return (cx + lx * cy_ + lz * sy_, y_base + ly, cz - lx * sy_ + lz * cy_)

        bt = 0.0024  # hardcover board thickness
        sr = h * 0.5
        # Bottom hardcover board, top hardcover board, recessed striated cream page block
        add_box(bm, nb_pt(sr * 0.25, bt * 0.5, 0.0), (w - sr * 0.5, bt, d), m["atlas"], cover_uv, bevel=0.0006, rot_euler_g=(0.0, yaw_deg, 0.0))
        add_box(bm, nb_pt(sr * 0.25, h - bt * 0.5, 0.0), (w - sr * 0.5, bt, d), m["atlas"], cover_uv, bevel=0.0006, rot_euler_g=(0.0, yaw_deg, 0.0))
        add_box(bm, nb_pt(0.003, h * 0.5, 0.0), (w - 0.010, h - bt * 2.0 + 0.0004, d - 0.008), m["atlas"], UV_PAGES, rot_euler_g=(0.0, yaw_deg, 0.0))
        # Rounded cylindrical linen spine along left (-X) edge
        add_cylinder_g(
            bm,
            nb_pt(-w * 0.5 + sr * 0.65, h * 0.5, -d * 0.5),
            nb_pt(-w * 0.5 + sr * 0.65, h * 0.5, +d * 0.5),
            sr, sr, 12, m["atlas"], cover_uv,
        )
        # Crisp printed archival label plate on top cover (facing +Y!)
        lw, ld = w * 0.68, d * 0.21
        add_quad_g(
            bm,
            nb_pt(-lw * 0.5 + 0.004, h + 0.0006, -d * 0.14 + ld * 0.5),
            nb_pt(+lw * 0.5 + 0.004, h + 0.0006, -d * 0.14 + ld * 0.5),
            nb_pt(+lw * 0.5 + 0.004, h + 0.0006, -d * 0.14 - ld * 0.5),
            nb_pt(-lw * 0.5 + 0.004, h + 0.0006, -d * 0.14 - ld * 0.5),
            m["atlas"],
            label_uv,
        )
        if has_band:
            # Matte-black elastic Moleskine-style closure strap around right edge
            add_box(bm, nb_pt(w * 0.36, h * 0.5, 0.0), (0.009, h + 0.0018, d + 0.002), m["atlas"], UV_MATTE_BLACK, rot_euler_g=(0.0, yaw_deg, 0.0))
        if has_ribbon:
            # Eucalyptus-sage silk ribbon bookmark tail emerging out front (+Z) edge
            add_box(bm, nb_pt(0.015, h * 0.45, d * 0.5 + 0.014), (0.007, 0.0012, 0.030), m["atlas"], UV_FELT_SAGE, rot_euler_g=(0.0, yaw_deg + 14.0, 0.0))

    # Bottom notebook: Slate Nordic linen (y = 0.000..0.018)
    add_notebook(0.056, 0.000, 0.024, 0.146, 0.018, 0.202, -4.0, UV_LINEN_SLATE, UV_NB_LABEL_2, has_band=False, has_ribbon=True)
    # Top notebook: Eucalyptus-sage linen (y = 0.018..0.034)
    add_notebook(0.058, 0.018, 0.020, 0.136, 0.016, 0.190, +7.0, UV_FELT_SAGE, UV_NB_LABEL_1, has_band=True, has_ribbon=False)

    # =========================================================================
    # 4C. TWO BLACK MICRON FINELINER PENS (1 capped on top notebook, 1 uncapped on desk!)
    # =========================================================================
    def add_micron_pen(cx: float, y_base: float, cz: float, yaw_deg: float, uncapped: bool = False) -> None:
        yr = math.radians(yaw_deg)
        dx, dz = math.sin(yr), math.cos(yr)
        r = 0.0044
        yc = y_base + r
        if not uncapped:
            # Full capped pen (L = 0.136 m)
            p0 = (cx - dx * 0.068, yc, cz - dz * 0.068)
            p_cap = (cx + dx * 0.024, yc, cz + dz * 0.024)
            p1 = (cx + dx * 0.068, yc, cz + dz * 0.068)
            add_cylinder_g(bm, p0, p_cap, r * 0.88, r, 10, m["atlas"], UV_MATTE_BLACK)
            add_cylinder_g(bm, p_cap, (cx + dx * 0.027, yc, cz + dz * 0.027), r * 1.06, r * 1.06, 10, m["steel"], (0.1, 0.1, 0.9, 0.9))
            add_cylinder_g(bm, (cx + dx * 0.027, yc, cz + dz * 0.027), p1, r * 1.04, r * 0.96, 10, m["atlas"], UV_MATTE_BLACK)
            # Slender stainless pocket clip along top of cap
            add_box(bm, (cx + dx * 0.044, yc + r + 0.0014, cz + dz * 0.044), (0.0024, 0.0016, 0.036), m["steel"], (0.1, 0.1, 0.9, 0.9), rot_euler_g=(0.0, yaw_deg, 0.0))
        else:
            # Uncapped fineliner pen showing stepped brushed-steel grip collar & precision needle nib!
            p0 = (cx - dx * 0.060, yc, cz - dz * 0.060)
            p_grip = (cx + dx * 0.032, yc, cz + dz * 0.032)
            p_cone = (cx + dx * 0.050, yc, cz + dz * 0.050)
            p_nib = (cx + dx * 0.058, yc, cz + dz * 0.058)
            add_cylinder_g(bm, p0, p_grip, r * 0.88, r, 10, m["atlas"], UV_MATTE_BLACK)
            add_cylinder_g(bm, p_grip, p_cone, r * 0.92, r * 0.36, 10, m["atlas"], UV_MATTE_BLACK)
            add_cylinder_g(bm, p_cone, p_nib, 0.0014, 0.0007, 8, m["steel"], (0.1, 0.1, 0.9, 0.9))

    # Pen 1 resting neatly along right margin of sage notebook (100% clear of "ION CHROMATOGRAPHY" title!)
    add_micron_pen(0.104, 0.034, 0.056, yaw_deg=11.0, uncapped=False)
    # Pen 2 uncapped on walnut desk beside notebooks (y = 0.000) + detached cap resting cleanly 3 cm clear beside it!
    add_micron_pen(-0.038, 0.000, 0.072, yaw_deg=-26.0, uncapped=True)
    # Detached pen cap resting cleanly clear of pen tip at y = 0.000
    add_cylinder_g(bm, (-0.115, 0.0046, 0.106), (-0.076, 0.0046, 0.122), 0.0046, 0.0043, 10, m["atlas"], UV_MATTE_BLACK)
    add_box(bm, (-0.095, 0.0094, 0.114), (0.032, 0.0016, 0.0024), m["steel"], (0.1, 0.1, 0.9, 0.9), rot_euler_g=(0.0, -22.0, 0.0))

    root_obj = finish_mesh_obj("DeskProp_SourdoughJarAndNotebooks", bm, mats)
    finish_mesh_obj("Sourdough_JarGlass", bm_g, mats, parent=root_obj)
    return root_obj


# ---------------------------------------------------------------------------
# PROP 5: Caddy_NordicSlippersAndTote (y_min == 0.0000 exact!)
#   Resting flush on South-wall low bench @ (caddy_cx, caddy_top_y, in_z0 + 0.19)
#   Bench span: 0.76 m (X) x 0.36 m (Z). Zero items under door-wall coat rack!
# ---------------------------------------------------------------------------
def build_nordic_slippers_and_tote(mats: list, m: dict) -> bpy.types.Object:
    bm = bmesh.new()

    # =========================================================================
    # 5A. PAIR OF PALE EUCALYPTUS-SAGE & OATMEAL FELT SCANDINAVIAN SLIPPERS
    # =========================================================================
    def add_nordic_slipper(cx: float, cz: float, yaw_deg: float, mirror_x: float) -> None:
        """Sculpts an authentic Glerups-style felted wool Scandinavian clog slipper (sole + dome upper + rolled oatmeal cuff)."""
        uv_layer = bm.loops.layers.uv.verify()
        yr = math.radians(yaw_deg)
        cy_, sy_ = math.cos(yr), math.sin(yr)

        def to_w(lx: float, ly: float, lz: float) -> Vector:
            lx_m = lx * mirror_x
            wx = cx + lx_m * cy_ + lz * sy_
            wz = cz - lx_m * sy_ + lz * cy_
            return gvec(wx, ly, wz)

        # Anatomical foot perimeter outline (22 points around sole: +Z = rounded toe, -Z = cupped heel)
        n_perim = 24
        foot_pts = []
        for i in range(n_perim):
            ang = (i / float(n_perim)) * math.tau
            # cos(ang) = lateral X, sin(ang) = longitudinal Z (+1 toe, -1 heel)
            s = math.sin(ang)
            c = math.cos(ang)
            lz = s * 0.122  # total length 0.244 m
            # Forefoot wider than heel, slight anatomical arch curve on medial (+X) side
            if s >= 0.0:
                hw = 0.047 * (1.0 - 0.14 * (s ** 3))
            else:
                # Taper through arch (s ~ -0.35) then slight heel bulb (s ~ -0.75)
                hw = 0.036 + 0.011 * math.exp(-((s + 0.0) / 0.35) ** 2) - 0.005 * math.exp(-((s + 0.38) / 0.24) ** 2)
            # Subtle big-toe medial asymmetry
            bias_x = 0.004 * max(0.0, s)
            lx = c * hw + bias_x
            foot_pts.append((lx, lz, s))

        # 1. Tan crepe/suede sole (y = 0.000..0.012)
        r_bot = [bm.verts.new(to_w(lx * 0.96, 0.000, lz * 0.98)) for lx, lz, _ in foot_pts]
        r_top = [bm.verts.new(to_w(lx, 0.012, lz)) for lx, lz, _ in foot_pts]
        sole_faces = []
        for i in range(n_perim):
            inext = (i + 1) % n_perim
            f = bm.faces.new((r_bot[i], r_bot[inext], r_top[inext], r_top[i]))
            f.material_index = m["atlas"]
            f.smooth = True
            sole_faces.append(f)
        # Bottom sole cap + oatmeal wool inner footbed cap
        vc_b = bm.verts.new(to_w(0.0, 0.000, 0.0))
        vc_f = bm.verts.new(to_w(0.0, 0.015, -0.015))
        fb_faces = []
        for i in range(n_perim):
            inext = (i + 1) % n_perim
            fb = bm.faces.new((vc_b, r_bot[inext], r_bot[i]))
            fb.material_index = m["atlas"]
            sole_faces.append(fb)
            ft = bm.faces.new((vc_f, r_top[i], r_top[inext]))
            ft.material_index = m["atlas"]
            ft.smooth = True
            fb_faces.append(ft)
        bmesh.ops.recalc_face_normals(bm, faces=sole_faces)
        _uv_box_project(bm, sole_faces, UV_SOLE_SUEDE)
        bmesh.ops.recalc_face_normals(bm, faces=fb_faces)
        _uv_box_project(bm, fb_faces, UV_FELT_OATMEAL)

        # 2. Sculpted smooth organic eucalyptus-sage merino felt upper (closed cozy rounded toebox + smooth oval U-collar!)
        #    C2-continuous loft from anatomical sole perimeter -> cozy oval foot opening (centered at lz = -0.040, rx=0.031, rz=0.066)!
        #    ZERO V-notch! True Scandinavian Glerups felted-wool clog silhouette!
        upper_rings = []
        n_ur = 6
        for ri in range(n_ur):
            t = ri / float(n_ur - 1)  # 0 at sole rim -> 1 at smooth oval collar rim
            ring = []
            for i, (lx, lz, s) in enumerate(foot_pts):
                ang = (i / float(n_perim)) * math.tau
                # Target smooth oval foot opening centered in rear/midfoot (lz in [-0.102, +0.024], half-width 0.030)
                col_x = math.cos(ang) * 0.030
                col_z = -0.039 + math.sin(ang) * 0.063
                # Smoothly higher at front instep vamp (sin=+1 -> 0.066 m), lower at cozy heel lip (sin=-1 -> 0.036 m)
                vamp_blend = 0.5 + 0.5 * math.sin(ang)
                col_y = 0.036 + 0.032 * (vamp_blend ** 1.35)
                # Cubic dome puff over the forefoot toebox so toes have generous rounded volume!
                puff_xy = math.sin(t * math.pi) * 0.006 * max(0.0, math.sin(ang))
                puff_y = math.sin(t * math.pi) * (0.016 * (vamp_blend ** 1.2) + 0.005)
                px = lx * (1.0 - t * t) + col_x * (t * t) + (math.cos(ang) * puff_xy)
                pz = lz * (1.0 - t * t) + col_z * (t * t) + (0.014 * math.sin(t * math.pi) * max(0.0, math.sin(ang)))
                py = 0.011 + (col_y - 0.011) * (t ** 0.85) + puff_y
                ring.append(bm.verts.new(to_w(px, py, pz)))
            upper_rings.append(ring)

        up_faces = []
        for ri in range(n_ur - 1):
            for i in range(n_perim):
                inext = (i + 1) % n_perim
                f = bm.faces.new((upper_rings[ri][i], upper_rings[ri][inext], upper_rings[ri + 1][inext], upper_rings[ri + 1][i]))
                f.material_index = m["atlas"]
                f.smooth = True
                up_faces.append(f)
        bmesh.ops.recalc_face_normals(bm, faces=up_faces)
        _uv_box_project(bm, up_faces, UV_FELT_SAGE)

        # 3. Cozy rolled oatmeal-felt collar rim piping around the smooth oval slipper opening
        collar_pts = [(v.co.x, v.co.z, -v.co.y) for v in upper_rings[-1]]
        collar_pts.append(collar_pts[0])
        add_swept_tube(bm, collar_pts, [0.0052] * len(collar_pts), 8, m["atlas"], UV_FELT_OATMEAL, cap_start=False, cap_end=False)

    # Left slipper & Right slipper placed neatly side-by-side on left half of bench
    add_nordic_slipper(-0.185, 0.008, yaw_deg=-7.0, mirror_x=+1.0)
    add_nordic_slipper(-0.048, 0.002, yaw_deg=+6.0, mirror_x=-1.0)

    # =========================================================================
    # 5B. NEAT FOLDED CANVAS SAMPLE-VIAL POUCH / FIELD TOTE @ local (+0.158, 0.000, -0.006)
    # =========================================================================
    px, pz, pyaw = 0.158, -0.006, -5.0
    # 3 softly pillow-beveled folded canvas fabric layers (reads clearly as folded heavy duck canvas!)
    add_box(bm, (px, 0.011, pz), (0.216, 0.022, 0.168), m["atlas"], UV_CANVAS, bevel=0.006, bevel_segs=2, rot_euler_g=(0.0, pyaw, 0.0), smooth=True)
    add_box(bm, (px - 0.002, 0.032, pz + 0.001), (0.212, 0.022, 0.164), m["atlas"], UV_CANVAS, bevel=0.006, bevel_segs=2, rot_euler_g=(0.0, pyaw, 0.0), smooth=True)
    # Top folded flap layer slightly stepped back along front edge for authentic textile fold read!
    add_box(bm, (px + 0.001, 0.052, pz - 0.003), (0.208, 0.020, 0.154), m["atlas"], UV_CANVAS, bevel=0.006, bevel_segs=2, rot_euler_g=(0.0, pyaw, 0.0), smooth=True)

    # Wrapping eucalyptus-sage webbing cinch strap + brushed steel G-hook buckle (y_min = 0.000 exact!)
    add_box(bm, (px, 0.0328, pz), (0.030, 0.0656, 0.172), m["atlas"], UV_FELT_SAGE, bevel=0.002, rot_euler_g=(0.0, pyaw, 0.0))
    add_box(bm, (px + 0.001, 0.0662, pz + 0.012), (0.034, 0.004, 0.024), m["steel"], (0.1, 0.1, 0.9, 0.9), bevel=0.001, rot_euler_g=(0.0, pyaw, 0.0))

    # Neatly tucked sage webbing carry handle loop along back (-Z) edge
    add_box(bm, (px + 0.006, 0.044, pz - 0.088), (0.095, 0.012, 0.016), m["atlas"], UV_FELT_SAGE, bevel=0.003, rot_euler_g=(0.0, pyaw, 0.0))

    # Crisp woven canvas sample-vial patch ("H2-GEO SAMPLE VIALS") on right top face!
    yr = math.radians(pyaw)
    cy_, sy_ = math.cos(yr), math.sin(yr)

    def p_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (px + lx * cy_ + lz * sy_, ly, pz - lx * sy_ + lz * cy_)

    add_quad_g(
        bm,
        p_pt(0.030, 0.0628, 0.042),
        p_pt(0.088, 0.0628, 0.042),
        p_pt(0.088, 0.0628, -0.016),
        p_pt(0.030, 0.0628, -0.016),
        m["atlas"],
        UV_POUCH_PATCH,
    )
    return finish_mesh_obj("Caddy_NordicSlippersAndTote", bm, mats)


# ---------------------------------------------------------------------------
# PROP 6: ShelfTop_VialRackAndTimer (y_min == 0.0000 exact!)
#   Resting flush on top of desk-left bookcase @ (shelf_cx, ftop + 1.90, in_z0 + 0.19)
#   Contains:
#     - Pale birch desktop reference vial rack holding 5 sealed borosilicate glass vials
#     - Minimalist birch & matte-black Scandinavian countdown timer ("03:00 BLOOM")
#     - Matte speckled oatmeal stoneware ceramic bud vase w/ single dried golden flax stem
# ---------------------------------------------------------------------------
def build_shelftop_vialrack_and_timer(mats: list, m: dict) -> bpy.types.Object:
    bm = bmesh.new()
    bm_g = bmesh.new()

    # =========================================================================
    # 6A. BIRCH-WOOD DESKTOP DISPLAY RACK + 5 BOROSILICATE REFERENCE VIALS @ (-0.115, 0, +0.012)
    # =========================================================================
    rx, rz, ryaw = -0.115, 0.012, 4.0
    yr = math.radians(ryaw)
    cy_, sy_ = math.cos(yr), math.sin(yr)

    def r_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (rx + lx * cy_ + lz * sy_, ly, rz - lx * sy_ + lz * cy_)

    # Stepped pale-birch base block (0.244 x 0.016 x 0.072 m, flush y = 0.000..0.016)
    add_box(bm, r_pt(0.0, 0.008, 0.0), (0.244, 0.016, 0.072), m["atlas"], UV_BIRCH, bevel=0.002, rot_euler_g=(0.0, ryaw, 0.0))
    # Twin side birch cheek posts + back rail + upper front/back slotted retention bars (y = 0.066..0.078)
    for sx_p in (-0.114, 0.114):
        add_box(bm, r_pt(sx_p, 0.044, 0.0), (0.014, 0.058, 0.064), m["atlas"], UV_BIRCH, bevel=0.0018, rot_euler_g=(0.0, ryaw, 0.0))
    # Twin slender upper retention bars flanking the 5 vials (clean open view of vial labels!)
    add_box(bm, r_pt(0.0, 0.072, -0.022), (0.242, 0.012, 0.016), m["atlas"], UV_BIRCH, bevel=0.0016, rot_euler_g=(0.0, ryaw, 0.0))
    add_box(bm, r_pt(0.0, 0.072, +0.022), (0.242, 0.012, 0.016), m["atlas"], UV_BIRCH, bevel=0.0016, rot_euler_g=(0.0, ryaw, 0.0))
    # Thin birch dividers between the 5 vial bays at y = 0.072
    for div_x in (-0.0645, -0.0215, 0.0215, 0.0645):
        add_box(bm, r_pt(div_x, 0.072, 0.0), (0.008, 0.011, 0.032), m["atlas"], UV_BIRCH, rot_euler_g=(0.0, ryaw, 0.0))

    # 5 Sealed Borosilicate Glass Standard Reference Vials (spaced 43 mm apart!)
    fill_heights = [0.082, 0.076, 0.085, 0.079, 0.088]
    for vi in range(5):
        lx_v = -0.086 + vi * 0.043
        vx, _, vz = r_pt(lx_v, 0.0, 0.0)
        # Clear borosilicate glass vial (y = 0.016..0.116)
        v_prof = [
            (0.0115, 0.016),
            (0.0138, 0.019),
            (0.0138, 0.098),
            (0.0102, 0.106),
            (0.0088, 0.113),
            (0.0102, 0.116),
        ]
        add_lathe(bm_g, (vx, vz), v_prof, 12, m["glass"], (0.0, 0.0, 1.0, 1.0), cap_bottom=True, cap_top=False)
        # Colored analytical reagent liquid column inside vial
        liq_prof = [(0.0114, 0.019), (0.0116, fill_heights[vi]), (0.001, fill_heights[vi] - 0.001)]
        add_lathe(bm, (vx, vz), liq_prof, 10, m["atlas"], uv_vial_liquid(vi), cap_bottom=True, cap_top=True)
        # Brushed aluminum crimp seal collar + dark PTFE septum cap
        add_lathe(
            bm, (vx, vz),
            [(0.0102, 0.112), (0.0112, 0.114), (0.0112, 0.123), (0.0095, 0.124)],
            12, m["steel"], (0.1, 0.1, 0.9, 0.9), cap_bottom=False, cap_top=True,
        )
        add_cylinder_g(bm, (vx, 0.1235, vz), (vx, 0.1255, vz), 0.0062, 0.0062, 8, m["atlas"], UV_MATTE_BLACK)
        # Crisp curved wrap-around white chemistry label facing +Z (tighter 102 deg arc so entire formula reads front-on!)
        add_curved_label_arc(
            bm, (vx, vz), radius=0.0143, y_bot=0.030, y_top=0.062,
            yaw_center_rad=yr, arc_span_rad=math.radians(102.0),
            segs=6, mat_idx=m["atlas"], uv_rect=uv_vial_label(vi),
        )

    # =========================================================================
    # 6B. MINIMALIST SCANDINAVIAN BIRCH & MATTE-BLACK COUNTDOWN TIMER @ (+0.052, 0, +0.036)
    # =========================================================================
    tx, tz, tyaw = 0.052, 0.036, -10.0
    # Sleek birch cube housing tilted gently back 14 deg (lifted so y_min >= 0.002 -> base foot is y_min == 0.000!)
    add_box(bm, (tx, 0.037, tz), (0.068, 0.066, 0.028), m["atlas"], UV_BIRCH, bevel=0.0035, rot_euler_g=(-14.0, tyaw, 0.0))
    # Flat birch base foot resting flush y = 0.000..0.008
    add_box(bm, (tx, 0.004, tz + 0.003), (0.066, 0.008, 0.034), m["atlas"], UV_BIRCH, bevel=0.0015, rot_euler_g=(0.0, tyaw, 0.0))
    # Matte-black bezel face + circular glowing "03:00 BLOOM" timer display
    tyr = math.radians(tyaw)
    t_rot = geuler_yxz(-14.0, tyaw, 0.0).to_matrix()

    def t_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        # Transform local Godot offset via Blender rotation then back to Godot
        bv = t_rot @ gvec(lx, ly, lz)
        return (tx + bv.x, 0.037 + bv.z, tz - bv.y)

    add_quad_g(
        bm,
        t_pt(-0.028, -0.028, 0.0146),
        t_pt(+0.028, -0.028, 0.0146),
        t_pt(+0.028, +0.028, 0.0146),
        t_pt(-0.028, +0.028, 0.0146),
        m["atlas"],
        UV_TIMER_FACE,
    )
    # Small brushed-steel start/pause button on top crown
    add_cylinder_g(bm, t_pt(0.0, 0.032, 0.0), t_pt(0.0, 0.039, 0.0), 0.0075, 0.0072, 10, m["steel"], (0.1, 0.1, 0.9, 0.9))

    # =========================================================================
    # 6C. MINIMALIST MATTE CERAMIC BUD VASE + SINGLE DRIED GOLDEN FLAX STEM @ (+0.156, 0, -0.010)
    # =========================================================================
    vx_b, vz_b = 0.156, -0.010
    vase_prof = [
        (0.034, 0.000),
        (0.043, 0.016),
        (0.052, 0.045),
        (0.053, 0.072),
        (0.045, 0.102),
        (0.028, 0.128),
        (0.018, 0.146),
        (0.021, 0.165),
        (0.0225, 0.169),
        (0.0175, 0.169),
        (0.0145, 0.145),
    ]
    add_lathe(bm, (vx_b, vz_b), vase_prof, 22, m["atlas"], UV_STONEWARE_VASE, cap_bottom=True, cap_top=False)
    # Dark interior recess disc inside vase throat
    add_lathe(bm, (vx_b, vz_b), [(0.014, 0.144), (0.001, 0.144)], 14, m["atlas"], UV_MATTE_BLACK, cap_bottom=False, cap_top=True)

    # Single graceful dried golden flax stem (Linum usitatissimum) + 4 airy branches + 5 ovoid seed bolls!
    stem_c = [
        (vx_b, 0.130, vz_b),
        (vx_b + 0.004, 0.195, vz_b + 0.006),
        (vx_b - 0.014, 0.270, vz_b + 0.012),
        (vx_b - 0.024, 0.335, vz_b + 0.020),
    ]
    stem_pts = [eval_cubic_bezier(*stem_c, i / 10.0) for i in range(11)]
    stem_rads = [0.0022 * (1.0 - 0.45 * (i / 10.0)) for i in range(11)]
    add_swept_tube(bm, stem_pts, stem_rads, 6, m["atlas"], UV_FLAX)

    def add_flax_boll(tip_g: tuple[float, float, float]) -> None:
        bx, by, bz = tip_g
        boll_prof = [
            (0.0014, by - 0.004),
            (0.0056, by + 0.001),
            (0.0064, by + 0.005),
            (0.0042, by + 0.010),
            (0.0008, by + 0.0135),
        ]
        add_lathe(bm, (bx, bz), boll_prof, 10, m["atlas"], UV_FLAX, cap_bottom=True, cap_top=True)

    # Crown seed boll at main stem tip
    add_flax_boll(stem_pts[-1])

    # 4 graceful slender side branchlets tipped with golden flax seed bolls
    branches = [
        (stem_pts[5], (vx_b + 0.024, 0.258, vz_b + 0.022), (vx_b + 0.040, 0.296, vz_b + 0.028)),
        (stem_pts[6], (vx_b - 0.032, 0.274, vz_b - 0.008), (vx_b - 0.052, 0.308, vz_b - 0.014)),
        (stem_pts[7], (vx_b + 0.010, 0.300, vz_b - 0.018), (vx_b + 0.026, 0.332, vz_b - 0.024)),
        (stem_pts[8], (vx_b - 0.008, 0.320, vz_b + 0.032), (vx_b + 0.006, 0.348, vz_b + 0.042)),
    ]
    for p0, p1, p2 in branches:
        bpts = [eval_cubic_bezier(p0, p1, p1, p2, i / 5.0) for i in range(6)]
        add_swept_tube(bm, bpts, [0.0013, 0.0012, 0.0011, 0.0010, 0.0009, 0.0008], 5, m["atlas"], UV_FLAX)
        add_flax_boll(p2)

    root_obj = finish_mesh_obj("ShelfTop_VialRackAndTimer", bm, mats)
    finish_mesh_obj("VialRack_VialsGlass", bm_g, mats, parent=root_obj)
    return root_obj


# ---------------------------------------------------------------------------
# MAIN BUILD, VERIFICATION & GLB EXPORT
# ---------------------------------------------------------------------------
def build_all() -> None:
    ensure_textures()

    # Clean empty Blender scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, m = create_materials()

    roots = [
        build_wallart_birch(mats, m),
        build_wallart_evaporite(mats, m),
        build_pourover_coffee_set(mats, m),
        build_sourdough_and_notebooks(mats, m),
        build_nordic_slippers_and_tote(mats, m),
        build_shelftop_vialrack_and_timer(mats, m),
    ]

    # Measure exact triangle counts, material count & per-prop Godot AABBs!
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    used_mats: set[str] = set()
    prop_stats = {}

    for root in roots:
        objs = [root] + list(root.children_recursive)
        tris = 0
        g_min = [1e9, 1e9, 1e9]
        g_max = [-1e9, -1e9, -1e9]
        for ob in objs:
            if ob.type != "MESH":
                continue
            eval_ob = ob.evaluated_get(depsgraph)
            me = eval_ob.to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            for mat in me.materials:
                if mat is not None:
                    used_mats.add(mat.name)
            for v in me.vertices:
                w = ob.matrix_world @ v.co
                # Blender (bx, by, bz) -> Godot (bx, bz, -by)
                gx, gy, gz = w.x, w.z, -w.y
                g_min[0] = min(g_min[0], gx)
                g_min[1] = min(g_min[1], gy)
                g_min[2] = min(g_min[2], gz)
                g_max[0] = max(g_max[0], gx)
                g_max[1] = max(g_max[1], gy)
                g_max[2] = max(g_max[2], gz)
            eval_ob.to_mesh_clear()
        total_tris += tris
        prop_stats[root.name] = {
            "tris": tris,
            "godot_min": [round(v, 4) for v in g_min],
            "godot_max": [round(v, 4) for v in g_max],
            "godot_size": [round(g_max[i] - g_min[i], 4) for i in range(3)],
        }

    stats = {
        "asset": "berth_h2_b1_tessa_props.glb",
        "character": "Dr. Tessa Lindholm (H2 B1 — Analytical Geochemist)",
        "total_tris": total_tris,
        "tris_budget": 12000,
        "material_count": len(used_mats),
        "material_budget": 6,
        "materials": sorted(used_mats),
        "props": prop_stats,
    }
    with open(STATS_JSON, "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)

    print("=" * 78)
    print(f"[H2_B1_TESSA] TOTAL TRIS : {total_tris:,} / 12,000 budget")
    print(f"[H2_B1_TESSA] MATERIALS  : {len(used_mats)} / 6 budget -> {sorted(used_mats)}")
    for pname, ps in prop_stats.items():
        print(f"  - {pname:36s}: {ps['tris']:5d} tris | min={ps['godot_min']} | max={ps['godot_max']} | size={ps['godot_size']}")
    print("=" * 78)

    assert total_tris <= 12000, f"OVER TRIANGLE BUDGET: {total_tris} > 12000!"
    assert len(used_mats) <= 6, f"OVER MATERIAL BUDGET: {len(used_mats)} > 6!"

    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_extras=True,
    )
    sz_mb = os.path.getsize(OUT_GLB) / (1024.0 * 1024.0)
    print(f"[H2_B1_TESSA] Exported GLB -> {OUT_GLB} ({sz_mb:.2f} MB)")


if __name__ == "__main__":
    build_all()
