"""
build_living_hero_props.py — Pure-Gemini-Neon D-034 Hero Centerpieces (Blender 5.3.1)

Builds 3 museum-grade living-room centerpiece GLBs strictly inside:
  C:\\Users\\Samuel\\.gemini\\antigravity\\brain\\5cd257d6-8992-49f6-bd17-57ade1d62bb6\\scratch\\living_hero_props\\

  1. living_h2_keiko_moss_credenza.glb   (<= 4 mats, <= 12,000 tris, y_min=0.0000, 1.60 x 1.38 x 0.48 m)
     - Separate glass subnode: TerrariumGlass (for Godot cast_shadow = OFF)
     - Separate emissive subnode: GrowBarEmissive (3000K LED diffuser strip)
  2. living_h3_elena_game_table.glb      (<= 4 mats, <= 12,000 tris, y_min=0.0000, X in [-0.95,+0.95], Z in [-0.74,+0.74])
  3. living_h3_mei_basalt_ceramics.glb   (<= 4 mats, <= 12,000 tris, wall-mounted z_back=0.0000, y_shelf_top=0.0000, 1.15 x 0.24 m)
     - Separate glass subnode: BasaltGlassVases (annealed amber-teal basalt glass vases)
     - Separate emissive subnode: ShelfAccentEmissive (under-shelf warm LED cove strip)

ZERO repository files edited. ZERO AI image generation.
Run with Blender 5.3.1:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python build_living_hero_props.py
"""

from __future__ import annotations

import json
import math
import os
import site
import sys

_user_site = site.getusersitepackages()
if _user_site and os.path.isdir(_user_site) and _user_site not in sys.path:
    sys.path.append(_user_site)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import tex_synth

OUT_DIR = SCRIPT_DIR
TEX_DIR = os.path.join(OUT_DIR, "textures")
MANIFEST_PATH = os.path.join(OUT_DIR, "manifest.json")

MAX_TRIS = 12000
MAX_MATS = 4


# ===========================================================================
# GODOT <-> BLENDER COORDINATE SYSTEM
#   Godot (+X right, +Y up, +Z front/North into room)
#   Blender (+X right, +Y back/-Z_g, +Z up/+Y_g)
#   gvec(gx, gy, gz) = (gx, -gz, gy) -> det = +1 (preserves right-handed winding!)
#   Under glTF export_yup=True: Blender(bx, by, bz) -> Godot(bx, bz, -by) == (gx, gy, gz).
# ===========================================================================
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def gmat_rot_y(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def gmat_rot_x(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "X")


def gmat_rot_z(deg: float) -> Matrix:
    return Matrix.Rotation(math.radians(-deg), 4, "Y")


def gmat_trs(tx: float, ty: float, tz: float,
             rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0) -> Matrix:
    t = Matrix.Translation(gvec(tx, ty, tz))
    r = gmat_rot_y(ry_deg) @ gmat_rot_x(rx_deg) @ gmat_rot_z(rz_deg)
    return t @ r


# ===========================================================================
# BLENDER 5.3.1 PBR MATERIAL BUILDERS (glTF 2.0 ORM + AO + Glass + Emissive)
# ===========================================================================
def _load_packed(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_pbr_mat(name: str, alb_path: str, orm_path: str, nrm_path: str,
                 nrm_str: float = 0.85, double_sided: bool = False,
                 coat_weight: float = 0.0, coat_roughness: float = 0.08) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_packed(alb_path, "sRGB")
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = _load_packed(orm_path, "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    ao_grp = bpy.data.node_groups.get("glTF Settings")
    if ao_grp is None:
        ao_grp = bpy.data.node_groups.new("glTF Settings", "ShaderNodeTree")
        ao_grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    ao_node = nt.nodes.new("ShaderNodeGroup")
    ao_node.node_tree = ao_grp
    nt.links.new(sep.outputs["Red"], ao_node.inputs["Occlusion"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = _load_packed(nrm_path, "Non-Color")
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = nrm_str
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if coat_weight > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    return mat


def make_glass_mat(name: str, rgba_path: str, orm_path: str | None = None,
                   nrm_path: str | None = None, roughness: float = 0.045,
                   ior: float = 1.47, nrm_str: float = 0.45) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.78
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    t_gl = nt.nodes.new("ShaderNodeTexImage")
    t_gl.image = _load_packed(rgba_path, "sRGB")
    nt.links.new(t_gl.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_gl.outputs["Alpha"], bsdf.inputs["Alpha"])

    if orm_path is not None:
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = _load_packed(orm_path, "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = 0.0

    if nrm_path is not None:
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.image = _load_packed(nrm_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = nrm_str
        nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name: str, base_rgb: tuple[float, float, float],
                      emit_rgb: tuple[float, float, float], strength: float = 4.2) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ===========================================================================
# HIGH-CRAFT BMESH SCULPTING PRIMITIVES (Godot-Space Parameters)
# ===========================================================================
def _uv_layer(bm: bmesh.types.BMesh):
    return bm.loops.layers.uv.verify()


def map_box_uv(faces, uv_layer, uv_rect: tuple[float, float, float, float], pad: float = 0.025) -> None:
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        pts = []
        for loop in f.loops:
            c = loop.vert.co
            if az >= ax and az >= ay:
                pts.append((c.x, c.y))
            elif ax >= ay:
                pts.append((c.y, c.z))
            else:
                pts.append((c.x, c.z))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        mnx, mxx = min(xs), max(xs)
        mny, mxy = min(ys), max(ys)
        rx = max(mxx - mnx, 1e-5)
        ry = max(mxy - mny, 1e-5)
        for loop, (px, py) in zip(f.loops, pts):
            lu = pad + (1.0 - 2.0 * pad) * ((px - mnx) / rx)
            lv = pad + (1.0 - 2.0 * pad) * ((py - mny) / ry)
            loop[uv_layer].uv = (u0 + lu * du, v0 + lv * dv)


def add_box(bm: bmesh.types.BMesh, size_g: tuple[float, float, float], mat_idx: int,
            uv_rect: tuple[float, float, float, float], xf: Matrix,
            bevel: float = 0.0, bevel_segs: int = 1, smooth: bool = False) -> list[bmesh.types.BMFace]:
    uv = _uv_layer(bm)
    sx, sy, sz = size_g
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sz, sy, 1.0)), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(
            bm, geom=edges, offset=bevel, offset_type="OFFSET",
            segments=bevel_segs, profile=0.5, affect="EDGES", clamp_overlap=True
        )
        all_v = [v for v in (set(verts) | set(bev.get("verts", []))) if v.is_valid]
    else:
        all_v = verts
    faces = list({f for v in all_v for f in v.link_faces if f.is_valid})
    # Map UVs in local box space BEFORE rotation/translation so grain stays cleanly aligned!
    map_box_uv(faces, uv, uv_rect)
    bmesh.ops.transform(bm, matrix=xf, verts=all_v)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    return faces


def add_quad_godot(bm: bmesh.types.BMesh,
                   p0: tuple[float, float, float], p1: tuple[float, float, float],
                   p2: tuple[float, float, float], p3: tuple[float, float, float],
                   mat_idx: int, uv_rect: tuple[float, float, float, float],
                   xf: Matrix, smooth: bool = False) -> bmesh.types.BMFace:
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    vs = [bm.verts.new(xf @ gvec(*p)) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = smooth
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for lp, t in zip(f.loops, uvs):
        lp[uv].uv = t
    return f


def add_lathe_y(bm: bmesh.types.BMesh, profile_ry: list[tuple[float, float]], segs: int,
                mat_idx: int, uv_rect: tuple[float, float, float, float], xf: Matrix,
                smooth: bool = True, v_coords: list[float] | None = None,
                spout_fn=None) -> list[bmesh.types.BMFace]:
    """
    Lathe profile_ry = [(radius, y_godot), ...] around Godot +Y axis.
    Profile order: (0, y_bot) -> outer wall ascending -> over rim -> inner wall descending -> (0, y_inner).
    Produces mathematically exact outward-facing normals on bottom, exterior, rim, interior & inner floor!
    """
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n_p = len(profile_ry)

    if v_coords is None:
        ys = [p[1] for p in profile_ry]
        ymin, ymax = min(ys), max(ys)
        yr = max(ymax - ymin, 1e-5)
        v_coords = [(p[1] - ymin) / yr for p in profile_ry]

    rings = []
    for idx, (r, y) in enumerate(profile_ry):
        if r <= 1e-5:
            rings.append([bm.verts.new(xf @ gvec(0.0, y, 0.0))])
        else:
            ring = []
            for j in range(segs):
                th = (j / segs) * math.tau
                rr = r
                yy = y
                if spout_fn is not None:
                    rr, yy = spout_fn(idx, r, y, th)
                gx = rr * math.cos(th)
                gz = rr * math.sin(th)
                ring.append(bm.verts.new(xf @ gvec(gx, yy, gz)))
            rings.append(ring)

    faces = []
    for i in range(n_p - 1):
        rA, rB = rings[i], rings[i + 1]
        vtA = v0 + (0.015 + 0.97 * v_coords[i]) * dv
        vtB = v0 + (0.015 + 0.97 * v_coords[i + 1]) * dv
        if len(rA) == 1 and len(rB) == 1:
            continue
        elif len(rA) == 1:
            vc = rA[0]
            for j in range(segs):
                jn = (j + 1) % segs
                ua = u0 + (0.015 + 0.97 * (j / segs)) * du
                ub = u0 + (0.015 + 0.97 * ((j + 1) / segs)) * du
                try:
                    f = bm.faces.new((vc, rB[j], rB[jn]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = smooth
                for lp, t in zip(f.loops, [((ua + ub) * 0.5, vtA), (ua, vtB), (ub, vtB)]):
                    lp[uv].uv = t
                faces.append(f)
        elif len(rB) == 1:
            vc = rB[0]
            for j in range(segs):
                jn = (j + 1) % segs
                ua = u0 + (0.015 + 0.97 * (j / segs)) * du
                ub = u0 + (0.015 + 0.97 * ((j + 1) / segs)) * du
                try:
                    f = bm.faces.new((rA[j], vc, rA[jn]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = smooth
                for lp, t in zip(f.loops, [(ua, vtA), ((ua + ub) * 0.5, vtB), (ub, vtA)]):
                    lp[uv].uv = t
                faces.append(f)
        else:
            for j in range(segs):
                jn = (j + 1) % segs
                ua = u0 + (0.015 + 0.97 * (j / segs)) * du
                ub = u0 + (0.015 + 0.97 * ((j + 1) / segs)) * du
                try:
                    f = bm.faces.new((rA[j], rB[j], rB[jn], rA[jn]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = smooth
                for lp, t in zip(f.loops, [(ua, vtA), (ua, vtB), (ub, vtB), (ub, vtA)]):
                    lp[uv].uv = t
                faces.append(f)
    return faces


def add_cyl_y(bm: bmesh.types.BMesh, r_bot: float, r_top: float, height: float, segs: int,
              mat_idx: int, uv_rect: tuple[float, float, float, float], xf: Matrix,
              cap_bot: bool = True, cap_top: bool = True, smooth: bool = True) -> list[bmesh.types.BMFace]:
    prof = []
    if cap_bot:
        prof.append((0.0, 0.0))
    prof.append((r_bot, 0.0))
    prof.append((r_top, height))
    if cap_top:
        prof.append((0.0, height))
    return add_lathe_y(bm, prof, segs, mat_idx, uv_rect, xf, smooth=smooth)


def add_tube_path(bm: bmesh.types.BMesh, pts_g: list[tuple[float, float, float]],
                  radii: list[float] | float, segs: int, mat_idx: int,
                  uv_rect: tuple[float, float, float, float], xf: Matrix | None = None,
                  cap_start: bool = True, cap_end: bool = True, smooth: bool = True,
                  aspect_n: float = 1.0) -> list[bmesh.types.BMFace]:
    """Sweeps a smooth parallel-transport circular/elliptical tube along Godot-space polyline."""
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n = len(pts_g)
    if isinstance(radii, (int, float)):
        r_list = [float(radii)] * n
    else:
        r_list = [float(r) for r in radii]

    bpts = [xf @ gvec(*p) if xf is not None else gvec(*p) for p in pts_g]

    # Compute tangents & Bishop frames
    tans = []
    for i in range(n):
        if i == 0:
            t = (bpts[1] - bpts[0]).normalized()
        elif i == n - 1:
            t = (bpts[-1] - bpts[-2]).normalized()
        else:
            t = (bpts[i + 1] - bpts[i - 1]).normalized()
        tans.append(t)

    up_ref = Vector((0.0, 0.0, 1.0))
    if abs(tans[0].dot(up_ref)) > 0.92:
        up_ref = Vector((1.0, 0.0, 0.0))
    n_vec = (up_ref - tans[0] * up_ref.dot(tans[0])).normalized()
    b_vec = tans[0].cross(n_vec).normalized()

    rings = []
    for i in range(n):
        if i > 0:
            t_prev, t_cur = tans[i - 1], tans[i]
            axis = t_prev.cross(t_cur)
            if axis.length > 1e-6:
                ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_cur))))
                q = Matrix.Rotation(ang, 3, axis.normalized())
                n_vec = (q @ n_vec).normalized()
                b_vec = tans[i].cross(n_vec).normalized()
        ring = []
        r = r_list[i]
        for j in range(segs):
            th = (j / segs) * math.tau
            offset = n_vec * (math.cos(th) * r * aspect_n) + b_vec * (math.sin(th) * r)
            ring.append(bm.verts.new(bpts[i] + offset))
        rings.append(ring)

    faces = []
    for i in range(n - 1):
        va = v0 + (0.02 + 0.96 * (i / max(1, n - 1))) * dv
        vb = v0 + (0.02 + 0.96 * ((i + 1) / max(1, n - 1))) * dv
        for j in range(segs):
            jn = (j + 1) % segs
            ua = u0 + (0.02 + 0.96 * (j / segs)) * du
            ub = u0 + (0.02 + 0.96 * ((j + 1) / segs)) * du
            f = bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
            f.material_index = mat_idx
            f.smooth = smooth
            for lp, t in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]):
                lp[uv].uv = t
            faces.append(f)

    if cap_start:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        f.smooth = False
        for lp in f.loops:
            lp[uv].uv = (u0 + 0.5 * du, v0 + 0.05 * dv)
        faces.append(f)
    if cap_end:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx
        f.smooth = False
        for lp in f.loops:
            lp[uv].uv = (u0 + 0.5 * du, v0 + 0.95 * dv)
        faces.append(f)
    return faces


def eval_cubic_bezier(p0, p1, p2, p3, steps: int) -> list[tuple[float, float, float]]:
    out = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        z = mt**3 * p0[2] + 3 * mt**2 * t * p1[2] + 3 * mt * t**2 * p2[2] + t**3 * p3[2]
        out.append((x, y, z))
    return out


def add_sculpted_leaf(bm: bmesh.types.BMesh, length: float, max_width: float,
                      arch_y: float, cup_depth: float, ruffle_amp: float,
                      segs_l: int, mat_idx: int, uv_rect: tuple[float, float, float, float],
                      xf: Matrix, width_exp: float = 0.72, seed_phase: float = 0.0) -> list[bmesh.types.BMFace]:
    """
    Sculpts a real multi-segment curved, cupped botanical leaf blade (petiole -> lamina -> apex)
    in local Godot space (+Z = forward along leaf length, +Y = upward arch, ±X = blade width).
    Works seamlessly with double-sided botanical material!
    """
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0

    # 3-wide cross section: left margin, central midrib, right margin (plus pointed apex & petiole)
    rows = []
    for i in range(segs_l + 1):
        t = i / segs_l
        # Botanical width profile (plump ovate/spoon silhouette, broadest near t ~ 0.48, gently rounded tip!)
        w = max_width * math.pow(max(0.0, math.sin(t * math.pi)), width_exp) * (0.45 + 0.55 * math.sin(t * math.pi * 0.88 + 0.12))
        if i == 0:
            w = max_width * 0.12
        elif i == segs_l:
            w = 0.0

        # Longitudinal arch & tip droop
        z_pos = t * length
        y_mid = math.sin(t * math.pi * 0.82) * arch_y - (t * t * t) * (arch_y * 0.45)

        if w <= 1e-5:
            v_tip = bm.verts.new(xf @ gvec(0.0, y_mid, z_pos))
            rows.append([v_tip])
        else:
            # Cupping (midrib dips slightly, edges lift slightly for basil/lettuce spoon cup!)
            ruffle_l = math.sin(t * math.tau * 2.5 + seed_phase) * ruffle_amp * math.sin(t * math.pi)
            ruffle_r = math.sin(t * math.tau * 2.5 + seed_phase + 1.4) * ruffle_amp * math.sin(t * math.pi)
            cup = cup_depth * math.sin(t * math.pi)
            vl = bm.verts.new(xf @ gvec(-w * 0.5, y_mid + cup + ruffle_l, z_pos))
            vm = bm.verts.new(xf @ gvec(0.0, y_mid - cup * 0.35, z_pos))
            vr = bm.verts.new(xf @ gvec(+w * 0.5, y_mid + cup + ruffle_r, z_pos))
            rows.append([vl, vm, vr])

    faces = []
    for i in range(segs_l):
        va = v0 + (0.03 + 0.94 * (i / segs_l)) * dv
        vb = v0 + (0.03 + 0.94 * ((i + 1) / segs_l)) * dv
        rA, rB = rows[i], rows[i + 1]
        if len(rA) == 3 and len(rB) == 3:
            # Left quad & right quad (winding so +Y top face normal points upward!)
            f1 = bm.faces.new((rA[0], rA[1], rB[1], rB[0]))
            f2 = bm.faces.new((rA[1], rA[2], rB[2], rB[1]))
            for f, u_pair in ((f1, (u0 + 0.04 * du, u0 + 0.50 * du)), (f2, (u0 + 0.50 * du, u0 + 0.96 * du))):
                f.material_index = mat_idx
                f.smooth = True
                for lp, t in zip(f.loops, [(u_pair[0], va), (u_pair[1], va), (u_pair[1], vb), (u_pair[0], vb)]):
                    lp[uv].uv = t
                faces.append(f)
        elif len(rA) == 3 and len(rB) == 1:
            f1 = bm.faces.new((rA[0], rA[1], rB[0]))
            f2 = bm.faces.new((rA[1], rA[2], rB[0]))
            for f, u_pair in ((f1, (u0 + 0.04 * du, u0 + 0.50 * du)), (f2, (u0 + 0.50 * du, u0 + 0.96 * du))):
                f.material_index = mat_idx
                f.smooth = True
                for lp, t in zip(f.loops, [(u_pair[0], va), (u_pair[1], va), (u0 + 0.50 * du, vb)]):
                    lp[uv].uv = t
                faces.append(f)
    return faces


def finalize_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material],
                      parent: bpy.types.Object | None = None,
                      recalc_normals: bool = False) -> bpy.types.Object:
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Triangulate n-gons (hex tiles, tube end-caps) so glTF exports exact MikkTSpace tangents for normal maps!
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent

    # Remove unused material slots cleanly
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.material_slot_remove_unused()
    return obj


def audit_and_export_glb(glb_path: str, root_name: str, expected_bounds: dict | None = None) -> dict:
    bpy.context.view_layer.update()
    total_tris = 0
    used_mats = set()
    node_stats = []
    xs, ys, zs = [], [], []

    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        n_tris = len(mesh.loop_triangles)
        total_tris += n_tris
        m_names = [m.name for m in mesh.materials if m is not None]
        used_mats.update(m_names)

        mw = obj.matrix_world
        ox, oy, oz = [], [], []
        for v in mesh.vertices:
            w = mw @ v.co
            # Blender (bx, by, bz) -> Godot (bx, bz, -by)
            gx, gy, gz = float(w.x), float(w.z), float(-w.y)
            ox.append(gx); oy.append(gy); oz.append(gz)
            xs.append(gx); ys.append(gy); zs.append(gz)
        node_stats.append({
            "name": obj.name,
            "tris": n_tris,
            "materials": m_names,
            "aabb_min": [round(min(ox), 4), round(min(oy), 4), round(min(oz), 4)],
            "aabb_max": [round(max(ox), 4), round(max(oy), 4), round(max(oz), 4)],
        })

    aabb_min = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
    aabb_max = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]
    size = [round(aabb_max[i] - aabb_min[i], 4) for i in range(3)]

    print("=" * 80)
    print(f"AUDIT: {os.path.basename(glb_path)} ({root_name})")
    for ns in node_stats:
        print(f"  {ns['name']:<32s} | {ns['tris']:5d} tris | mats={ns['materials']}")
    print(f"  TOTAL TRIS : {total_tris:,} / {MAX_TRIS:,}  |  TOTAL MATS: {len(used_mats)} / {MAX_MATS}")
    print(f"  GODOT AABB : min={aabb_min}  max={aabb_max}  size={size}")
    print("=" * 80)

    if total_tris > MAX_TRIS:
        raise RuntimeError(f"{glb_path}: tri count {total_tris} exceeds {MAX_TRIS}!")
    if len(used_mats) > MAX_MATS:
        raise RuntimeError(f"{glb_path}: material count {len(used_mats)} exceeds {MAX_MATS}!")
    if expected_bounds is not None:
        if "y_min" in expected_bounds and abs(aabb_min[1] - expected_bounds["y_min"]) > 0.0015:
            raise RuntimeError(f"{glb_path}: y_min={aabb_min[1]} != {expected_bounds['y_min']}")
        if "x_abs_max" in expected_bounds and (abs(aabb_min[0]) > expected_bounds["x_abs_max"] or abs(aabb_max[0]) > expected_bounds["x_abs_max"]):
            raise RuntimeError(f"{glb_path}: X bounds [{aabb_min[0]}, {aabb_max[0]}] exceed ±{expected_bounds['x_abs_max']}")
        if "z_abs_max" in expected_bounds and (abs(aabb_min[2]) > expected_bounds["z_abs_max"] or abs(aabb_max[2]) > expected_bounds["z_abs_max"]):
            raise RuntimeError(f"{glb_path}: Z bounds [{aabb_min[2]}, {aabb_max[2]}] exceed ±{expected_bounds['z_abs_max']}")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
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
    size_mb = round(os.path.getsize(glb_path) / (1024.0 * 1024.0), 3)
    glass_nodes = [ns["name"] for ns in node_stats if "Glass" in ns["name"]]
    emissive_nodes = [ns["name"] for ns in node_stats if "Emissive" in ns["name"]]
    return {
        "file": os.path.basename(glb_path),
        "path": glb_path,
        "size_mb": size_mb,
        "total_tris": total_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "named_glass_subnodes": glass_nodes,
        "named_emissive_subnodes": emissive_nodes,
        "aabb_min_godot": aabb_min,
        "aabb_max_godot": aabb_max,
        "size_godot": size,
        "nodes": node_stats,
    }


# ===========================================================================
# HERO GLB 1: living_h2_keiko_moss_credenza.glb
#   Footprint: X in [-0.80, +0.80] (1.60 m), Z in [-0.24, +0.24] (0.48 m), Y in [0.0000, 1.380]
#   Faces North (+Z) into Hab 2 Living Room!
# ===========================================================================
def build_keiko_moss_credenza(tex_paths: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 4 Materials (exact <= 4 budget!)
    mat_wm = make_pbr_mat("Mat_Keiko_CredenzaWoodMetal_2K",
                          tex_paths["keiko_wm_alb"], tex_paths["keiko_wm_orm"], tex_paths["keiko_wm_nrm"],
                          nrm_str=0.82)
    mat_bio = make_pbr_mat("Mat_Keiko_BotanicalAndBasalt_2K",
                           tex_paths["keiko_bio_alb"], tex_paths["keiko_bio_orm"], tex_paths["keiko_bio_nrm"],
                           nrm_str=1.05, double_sided=True)
    mat_glass = make_glass_mat("Mat_Keiko_TerrariumGlass",
                               tex_paths["keiko_glass_rgba"], roughness=0.04, ior=1.47)
    mat_led = make_emissive_mat("Mat_Keiko_GrowBarEmissive",
                                (1.0, 0.96, 0.86), (1.0, 0.89, 0.70), strength=4.6)
    mats = [mat_wm, mat_bio, mat_glass, mat_led]
    M_WM, M_BIO, M_GL, M_LED = 0, 1, 2, 3

    # UV Rects
    UV_WALNUT  = (0.01, 0.51, 0.49, 0.99)
    UV_ANOD    = (0.51, 0.51, 0.99, 0.99)
    UV_BRASS   = (0.01, 0.01, 0.24, 0.49)
    UV_PLACARD = (0.26, 0.11, 0.49, 0.39)
    UV_NOTES   = (0.51, 0.01, 0.74, 0.49)
    UV_CORK    = (0.76, 0.01, 0.99, 0.49)

    UV_MOSS    = (0.01, 0.51, 0.49, 0.99)
    UV_BASIL   = (0.51, 0.51, 0.74, 0.99)
    UV_LETTUCE = (0.76, 0.51, 0.99, 0.99)
    UV_SUBSTR  = (0.01, 0.01, 0.49, 0.49)   # full stratified cross-section (gravel -> charcoal -> compost)
    UV_COMPOST = (0.04, 0.28, 0.46, 0.48)   # rich dark compost top
    UV_STONE   = (0.51, 0.01, 0.74, 0.49)
    UV_POT     = (0.76, 0.01, 0.99, 0.49)
    UV_GLASS   = (0.02, 0.02, 0.98, 0.98)

    root = bpy.data.objects.new("KeikoMossCredenza_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_main = bmesh.new()
    bm_glass = bmesh.new()
    bm_led = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. SLEEK LOW-PROFILE CREDENZA (y = 0.0000 .. 0.680 m, X in [-0.80, +0.80], Z in [-0.24, +0.24])
    # -----------------------------------------------------------------------
    # 4 Slim Tapered Leveling Feet (floor-flush y_min = 0.0000!) + recessed dark plinth frame
    for sx in (-0.70, +0.70):
        for sz in (-0.17, +0.17):
            # Machined brass leveling pad flush at y = 0.0000..0.012
            add_cyl_y(bm_main, 0.019, 0.016, 0.012, 12, M_WM, UV_BRASS, gmat_trs(sx, 0.000, sz))
            # Slim tapered anodized leg y = 0.012..0.112
            add_cyl_y(bm_main, 0.012, 0.017, 0.100, 12, M_WM, UV_ANOD, gmat_trs(sx, 0.012, sz))
    # Recessed anodized aerospace plinth stretcher rails (y = 0.095..0.125)
    add_box(bm_main, (1.44, 0.026, 0.024), M_WM, UV_ANOD, gmat_trs(0.0, 0.108, +0.17), bevel=0.002)
    add_box(bm_main, (1.44, 0.026, 0.024), M_WM, UV_ANOD, gmat_trs(0.0, 0.108, -0.17), bevel=0.002)
    for sx in (-0.70, 0.0, +0.70):
        add_box(bm_main, (0.024, 0.026, 0.34), M_WM, UV_ANOD, gmat_trs(sx, 0.108, 0.0), bevel=0.002)

    # Outer Walnut Credenza Carcass (y = 0.122 .. 0.680 m, X in [-0.80, +0.80], Z in [-0.24, +0.24])
    # Bottom slab (y = 0.122..0.150), Top slab (y = 0.652..0.680), Side cheeks, Back panel
    add_box(bm_main, (1.600, 0.028, 0.480), M_WM, UV_WALNUT, gmat_trs(0.0, 0.666, 0.0), bevel=0.003)
    add_box(bm_main, (1.600, 0.028, 0.480), M_WM, UV_WALNUT, gmat_trs(0.0, 0.136, 0.0), bevel=0.003)
    for sx in (-0.786, +0.786):
        add_box(bm_main, (0.028, 0.504, 0.478), M_WM, UV_WALNUT, gmat_trs(sx, 0.401, 0.0), bevel=0.002)
    # Recessed matte anodized aerospace reveal trim framing the front face!
    add_box(bm_main, (1.552, 0.014, 0.016), M_WM, UV_ANOD, gmat_trs(0.0, 0.645, +0.228))
    add_box(bm_main, (1.552, 0.014, 0.016), M_WM, UV_ANOD, gmat_trs(0.0, 0.157, +0.228))
    # Back panel (z = -0.226)
    add_box(bm_main, (1.550, 0.506, 0.020), M_WM, UV_ANOD, gmat_trs(0.0, 0.401, -0.226))
    # Vertical interior cabinet dividers separating sliding doors from center 4-slot cubby (x = ±0.265, 0.0)
    for dx in (-0.265, +0.265):
        add_box(bm_main, (0.020, 0.504, 0.440), M_WM, UV_WALNUT, gmat_trs(dx, 0.401, -0.005), bevel=0.0015)
    # Center cubby vertical & horizontal dividers -> 4 crisp open cubby slots!
    add_box(bm_main, (0.016, 0.492, 0.428), M_WM, UV_WALNUT, gmat_trs(0.0, 0.401, -0.005), bevel=0.0015)
    add_box(bm_main, (0.512, 0.018, 0.428), M_WM, UV_WALNUT, gmat_trs(0.0, 0.401, -0.005), bevel=0.0015)

    # Left & Right Sliding Walnut Doors with Recessed Anodized Finger-Pull Pockets (facing +Z!)
    for side in (-1.0, +1.0):
        # Slightly staggered depth on aluminum glide tracks
        door_z = +0.214 if side < 0 else +0.204
        door_cx = side * 0.524
        # Main sliding door walnut panel (width 0.494, height 0.474)
        add_box(bm_main, (0.494, 0.474, 0.018), M_WM, UV_WALNUT, gmat_trs(door_cx, 0.401, door_z), bevel=0.002)
        # Subtle vertical slatted shadow trim rails on door face
        for fx in (-0.18, -0.09, 0.0, +0.09, +0.18):
            add_box(bm_main, (0.004, 0.448, 0.003), M_WM, UV_ANOD, gmat_trs(door_cx + fx, 0.401, door_z + 0.010))
        # Milled recessed anodized finger-pull handle pocket near inner stile
        pull_x = door_cx - side * 0.195
        add_box(bm_main, (0.026, 0.118, 0.008), M_WM, UV_ANOD, gmat_trs(pull_x, 0.415, door_z + 0.008), bevel=0.002)
        add_box(bm_main, (0.006, 0.092, 0.005), M_WM, UV_BRASS, gmat_trs(pull_x + side * 0.007, 0.415, door_z + 0.012), bevel=0.001)

    # -----------------------------------------------------------------------
    # 2. 4 OPEN CUBBY SLOT CONTENTS (Sample Jars & Rolled Botanical Field Notes!)
    #    Cubby floors: lower y = 0.150, upper y = 0.410; X bays: [-0.255..-0.008] & [+0.008..+0.255]
    # -----------------------------------------------------------------------
    def add_sample_jar(cx: float, y_base: float, cz: float, r: float, h: float, fill_uv):
        # Inner botanical specimen fill (moss / regolith / seeds)
        add_cyl_y(bm_main, r * 0.86, r * 0.86, h * 0.68, 12, M_BIO, fill_uv, gmat_trs(cx, y_base + 0.004, cz))
        # Clear borosilicate sample jar cylinder (on bm_glass!)
        add_cyl_y(bm_glass, r, r, h * 0.88, 14, M_GL, UV_GLASS, gmat_trs(cx, y_base, cz), cap_bot=True, cap_top=False)
        # Machined anodized/brass screw lid + cork seal ring
        add_cyl_y(bm_main, r * 1.03, r * 1.03, h * 0.15, 14, M_WM, UV_BRASS, gmat_trs(cx, y_base + h * 0.86, cz))
        # Paper specimen wrap label around jar front
        add_cyl_y(bm_main, r * 1.015, r * 1.015, h * 0.30, 12, M_WM, UV_NOTES,
                  gmat_trs(cx, y_base + h * 0.28, cz), cap_bot=False, cap_top=False)

    # Upper-Left Cubby (y=0.410): 3 botanical sample jars
    add_sample_jar(-0.195, 0.410, +0.06, 0.032, 0.125, UV_MOSS)
    add_sample_jar(-0.115, 0.410, +0.10, 0.028, 0.102, UV_COMPOST)
    add_sample_jar(-0.052, 0.410, +0.04, 0.026, 0.115, UV_SUBSTR)

    # Lower-Right Cubby (y=0.150): 2 larger sample jars + small cork-stoppered seed vial
    add_sample_jar(+0.072, 0.150, +0.08, 0.036, 0.140, UV_SUBSTR)
    add_sample_jar(+0.165, 0.150, +0.11, 0.030, 0.115, UV_MOSS)
    add_cyl_y(bm_main, 0.018, 0.018, 0.065, 10, M_WM, UV_CORK, gmat_trs(+0.220, 0.150, +0.09))

    # Upper-Right Cubby (y=0.410): Rolled archival field notes + slim field notebook
    def add_field_scroll(cx: float, cy: float, cz: float, length: float, rad: float, yaw_deg: float):
        xf_s = gmat_trs(cx, cy, cz, 0.0, yaw_deg, 90.0)  # cylinder axis along X/Z horizontal
        # Scroll roll along local +Y -> rotated 90 deg around Z -> horizontal!
        xf_s = gmat_trs(cx, cy, cz, 90.0, yaw_deg, 0.0)
        add_cyl_y(bm_main, rad, rad, length, 12, M_WM, UV_NOTES, xf_s @ gmat_trs(0.0, -length * 0.5, 0.0))
        # Hemp/cork tie band at scroll center
        add_cyl_y(bm_main, rad * 1.07, rad * 1.07, 0.014, 12, M_WM, UV_CORK, xf_s @ gmat_trs(0.0, -0.007, 0.0))

    # Stacked pyramid of 4 rolled botanical field note scrolls in Upper-Right cubby
    add_field_scroll(+0.085, 0.428, +0.03, 0.24, 0.018, +4.0)
    add_field_scroll(+0.132, 0.428, +0.02, 0.25, 0.018, -3.0)
    add_field_scroll(+0.180, 0.428, +0.04, 0.23, 0.017, +6.0)
    add_field_scroll(+0.112, 0.460, +0.03, 0.24, 0.017, -2.0)
    add_field_scroll(+0.160, 0.459, +0.03, 0.23, 0.016, +3.0)

    # Lower-Left Cubby (y=0.150): Flat field-notes binder stack + 2 rolled maps
    add_box(bm_main, (0.175, 0.022, 0.240), M_WM, UV_CORK, gmat_trs(-0.145, 0.161, +0.04, 0.0, +4.0, 0.0), bevel=0.002)
    add_box(bm_main, (0.165, 0.016, 0.228), M_WM, UV_NOTES, gmat_trs(-0.142, 0.180, +0.05, 0.0, -3.0, 0.0), bevel=0.0015)
    add_field_scroll(-0.068, 0.168, +0.05, 0.25, 0.017, +5.0)
    add_field_scroll(-0.115, 0.204, +0.04, 0.23, 0.016, -6.0)

    # -----------------------------------------------------------------------
    # 3. CENTERPIECE SEALED GLASS BRYUM MOSS TERRARIUM
    #    0.78 x 0.38 x 0.44 m (y = 0.680 .. 1.120 m, X in [-0.39, +0.39], Z in [-0.19, +0.19])
    # -----------------------------------------------------------------------
    ty0, ty1 = 0.680, 1.120
    tw_h, td_h = 0.390, 0.190
    # Chamfered anodized perimeter base tray (y = 0.680..0.722)
    add_box(bm_main, (0.780, 0.042, 0.380), M_WM, UV_ANOD, gmat_trs(0.0, ty0 + 0.021, 0.0), bevel=0.003)
    # Engraved brass botanical placard mounted neatly on front of terrarium base tray!
    add_box(bm_main, (0.156, 0.028, 0.005), M_WM, UV_BRASS, gmat_trs(0.0, ty0 + 0.021, +td_h + 0.002), bevel=0.001)
    add_quad_godot(
        bm_main,
        (-0.074, ty0 + 0.009, +td_h + 0.0052), (+0.074, ty0 + 0.009, +td_h + 0.0052),
        (+0.074, ty0 + 0.033, +td_h + 0.0052), (-0.074, ty0 + 0.033, +td_h + 0.0052),
        M_WM, UV_PLACARD, Matrix.Identity(4)
    )
    # 4 Slim Brushed Anodized Corner Mullions (15 mm square)
    mull_h = (ty1 - 0.018) - (ty0 + 0.042)
    mull_cy = (ty0 + 0.042) + mull_h * 0.5
    for sx in (-tw_h + 0.008, +tw_h - 0.008):
        for sz in (-td_h + 0.008, +td_h - 0.008):
            add_box(bm_main, (0.015, mull_h, 0.015), M_WM, UV_ANOD, gmat_trs(sx, mull_cy, sz), bevel=0.0015)
    # Precision top sealed lid frame (hollow perimeter rim so light & view pass straight through glass top!)
    frame_y = ty1 - 0.009
    add_box(bm_main, (0.780, 0.018, 0.018), M_WM, UV_ANOD, gmat_trs(0.0, frame_y, +td_h - 0.009), bevel=0.0015)
    add_box(bm_main, (0.780, 0.018, 0.018), M_WM, UV_ANOD, gmat_trs(0.0, frame_y, -td_h + 0.009), bevel=0.0015)
    add_box(bm_main, (0.018, 0.018, 0.348), M_WM, UV_ANOD, gmat_trs(-tw_h + 0.009, frame_y, 0.0), bevel=0.0015)
    add_box(bm_main, (0.018, 0.018, 0.348), M_WM, UV_ANOD, gmat_trs(+tw_h - 0.009, frame_y, 0.0), bevel=0.0015)
    # Brass corner micro-clamps + miniature brass hygrometer breather cap on top corner!
    for sx in (-0.31, +0.31):
        add_box(bm_main, (0.022, 0.012, 0.010), M_WM, UV_BRASS, gmat_trs(sx, frame_y, +td_h + 0.001), bevel=0.001)
    add_cyl_y(bm_main, 0.016, 0.014, 0.014, 12, M_WM, UV_BRASS, gmat_trs(+0.33, ty1, -0.14))

    # --- SEPARATE TerrariumGlass SUBNODE (Front, Back, Left, Right, Top Borosilicate Panes) ---
    gy0, gy1 = ty0 + 0.042, ty1 - 0.016
    gx_in, gz_in = tw_h - 0.011, td_h - 0.011
    # Front (+Z) & Back (-Z) panes
    add_quad_godot(bm_glass, (-gx_in, gy0, +gz_in), (+gx_in, gy0, +gz_in), (+gx_in, gy1, +gz_in), (-gx_in, gy1, +gz_in), M_GL, UV_GLASS, Matrix.Identity(4))
    add_quad_godot(bm_glass, (+gx_in, gy0, -gz_in), (-gx_in, gy0, -gz_in), (-gx_in, gy1, -gz_in), (+gx_in, gy1, -gz_in), M_GL, UV_GLASS, Matrix.Identity(4))
    # Left (-X) & Right (+X) panes
    add_quad_godot(bm_glass, (-gx_in, gy0, -gz_in), (-gx_in, gy0, +gz_in), (-gx_in, gy1, +gz_in), (-gx_in, gy1, -gz_in), M_GL, UV_GLASS, Matrix.Identity(4))
    add_quad_godot(bm_glass, (+gx_in, gy0, +gz_in), (+gx_in, gy0, -gz_in), (+gx_in, gy1, -gz_in), (+gx_in, gy1, +gz_in), M_GL, UV_GLASS, Matrix.Identity(4))
    # Top (+Y) sealed glass lid pane
    add_quad_godot(bm_glass, (-gx_in, gy1 + 0.006, +gz_in), (+gx_in, gy1 + 0.006, +gz_in), (+gx_in, gy1 + 0.006, -gz_in), (-gx_in, gy1 + 0.006, -gz_in), M_GL, UV_GLASS, Matrix.Identity(4))

    # --- LAYERED DRAINAGE GRAVEL + CHARCOAL + DARK REGOLITH-COMPOST SUBSTRATE ---
    # Build a sculpted terrain block (nx=14 x nz=8) whose vertical walls show crisp stratified
    # gravel -> charcoal -> dark compost directly behind the clear glass!
    sx_in, sz_in = tw_h - 0.016, td_h - 0.016
    sub_y0 = ty0 + 0.042
    nx_s, nz_s = 14, 8

    def substrate_h(x: float, z: float) -> float:
        # Organic rolling micro-topography (higher toward back-left & right-center)
        h = 0.095 + 0.026 * math.sin(x * 5.2 + 0.5) * math.cos(z * 6.5)
        h += 0.024 * math.exp(-(((x + 0.14) / 0.18) ** 2 + ((z + 0.03) / 0.11) ** 2))
        h += 0.020 * math.exp(-(((x - 0.17) / 0.16) ** 2 + ((z - 0.02) / 0.11) ** 2))
        return sub_y0 + h

    uv_m = _uv_layer(bm_main)
    top_grid = []
    for iz in range(nz_s + 1):
        row = []
        tz = -sz_in + (2.0 * sz_in) * (iz / nz_s)
        for ix in range(nx_s + 1):
            tx = -sx_in + (2.0 * sx_in) * (ix / nx_s)
            row.append(bm_main.verts.new(gvec(tx, substrate_h(tx, tz), tz)))
        top_grid.append(row)

    # Top compost terrain surface
    for iz in range(nz_s):
        for ix in range(nx_s):
            f = bm_main.faces.new((top_grid[iz][ix], top_grid[iz][ix + 1], top_grid[iz + 1][ix + 1], top_grid[iz + 1][ix]))
            f.material_index = M_BIO
            f.smooth = True
            u_a = UV_COMPOST[0] + (UV_COMPOST[2] - UV_COMPOST[0]) * (ix / nx_s)
            u_b = UV_COMPOST[0] + (UV_COMPOST[2] - UV_COMPOST[0]) * ((ix + 1) / nx_s)
            v_a = UV_COMPOST[1] + (UV_COMPOST[3] - UV_COMPOST[1]) * (iz / nz_s)
            v_b = UV_COMPOST[1] + (UV_COMPOST[3] - UV_COMPOST[1]) * ((iz + 1) / nz_s)
            for lp, t in zip(f.loops, [(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)]):
                lp[uv_m].uv = t

    # Stratified side skirts (showing drainage gravel at bottom -> charcoal -> compost!)
    def add_sub_skirt(top_verts: list, is_reverse: bool):
        m = len(top_verts)
        bot_verts = [bm_main.verts.new(Vector((v.co.x, v.co.y, sub_y0))) for v in top_verts]
        for i in range(m - 1):
            ua = UV_SUBSTR[0] + (UV_SUBSTR[2] - UV_SUBSTR[0]) * (i / (m - 1))
            ub = UV_SUBSTR[0] + (UV_SUBSTR[2] - UV_SUBSTR[0]) * ((i + 1) / (m - 1))
            if not is_reverse:
                f = bm_main.faces.new((bot_verts[i], bot_verts[i + 1], top_verts[i + 1], top_verts[i]))
                uvs = [(ua, UV_SUBSTR[1]), (ub, UV_SUBSTR[1]), (ub, UV_SUBSTR[3]), (ua, UV_SUBSTR[3])]
            else:
                f = bm_main.faces.new((bot_verts[i + 1], bot_verts[i], top_verts[i], top_verts[i + 1]))
                uvs = [(ub, UV_SUBSTR[1]), (ua, UV_SUBSTR[1]), (ua, UV_SUBSTR[3]), (ub, UV_SUBSTR[3])]
            f.material_index = M_BIO
            f.smooth = False
            for lp, t in zip(f.loops, uvs):
                lp[uv_m].uv = t

    add_sub_skirt(top_grid[nz_s], False)                             # Front (+Z)
    add_sub_skirt(top_grid[0], True)                                 # Back (-Z)
    add_sub_skirt([top_grid[iz][0] for iz in range(nz_s + 1)], False)  # Left (-X)
    add_sub_skirt([top_grid[iz][nx_s] for iz in range(nz_s + 1)], True)# Right (+X)

    # --- LUSH VELVETY GREEN SCULPTURAL BRYUM MOSS MOUNDS ---
    def add_moss_mound(cx: float, cz: float, rx: float, rz: float, mh: float, seed: int):
        rng = np.random.default_rng(seed)
        yb = substrate_h(cx, cz) - 0.010
        segs_u, segs_v = 14, 6
        rings = []
        for iv in range(segs_v):
            phi = (iv / segs_v) * (math.pi * 0.52)  # base up to near apex
            rr = math.cos(phi)
            yy = math.sin(phi) * mh
            ring = []
            for iu in range(segs_u):
                th = (iu / segs_u) * math.tau
                # Organic pillowy multi-lobed Bryum cushion silhouette!
                lobe = 1.0 + 0.14 * math.sin(th * 3.0 + seed) + 0.08 * math.cos(th * 5.0 - seed * 0.7)
                px = cx + math.cos(th) * rx * rr * lobe
                pz = cz + math.sin(th) * rz * rr * lobe
                py = yb + yy * (0.90 + 0.18 * math.sin(th * 2.0 + phi * 3.0 + seed)) + float(rng.uniform(-0.003, 0.004))
                # Clamp neatly inside terrarium glass
                px = max(-sx_in + 0.006, min(sx_in - 0.006, px))
                pz = max(-sz_in + 0.006, min(sz_in - 0.006, pz))
                ring.append(bm_main.verts.new(gvec(px, py, pz)))
            rings.append(ring)
        v_top = bm_main.verts.new(gvec(cx, yb + mh * 1.04, cz))

        for iv in range(segs_v - 1):
            # Spherical/radial UV mapping -> zero vertical stretching down steep moss flanks!
            r_a = 0.45 * (1.0 - iv / segs_v)
            r_b = 0.45 * (1.0 - (iv + 1) / segs_v)
            for iu in range(segs_u):
                iun = (iu + 1) % segs_u
                th_a = (iu / segs_u) * math.tau
                th_b = (iun / segs_u) * math.tau
                f = bm_main.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iun], rings[iv][iun]))
                f.material_index = M_BIO
                f.smooth = True
                uc_m = 0.5 * (UV_MOSS[0] + UV_MOSS[2])
                vc_m = 0.5 * (UV_MOSS[1] + UV_MOSS[3])
                du_m = UV_MOSS[2] - UV_MOSS[0]
                dv_m = UV_MOSS[3] - UV_MOSS[1]
                uvs_m = [
                    (uc_m + r_a * math.cos(th_a) * du_m, vc_m + r_a * math.sin(th_a) * dv_m),
                    (uc_m + r_b * math.cos(th_a) * du_m, vc_m + r_b * math.sin(th_a) * dv_m),
                    (uc_m + r_b * math.cos(th_b) * du_m, vc_m + r_b * math.sin(th_b) * dv_m),
                    (uc_m + r_a * math.cos(th_b) * du_m, vc_m + r_a * math.sin(th_b) * dv_m),
                ]
                for lp, t in zip(f.loops, uvs_m):
                    lp[uv_m].uv = t
        for iu in range(segs_u):
            iun = (iu + 1) % segs_u
            th_a = (iu / segs_u) * math.tau
            th_b = (iun / segs_u) * math.tau
            f = bm_main.faces.new((rings[-1][iu], v_top, rings[-1][iun]))
            f.material_index = M_BIO
            f.smooth = True
            uc_m = 0.5 * (UV_MOSS[0] + UV_MOSS[2])
            vc_m = 0.5 * (UV_MOSS[1] + UV_MOSS[3])
            du_m = UV_MOSS[2] - UV_MOSS[0]
            dv_m = UV_MOSS[3] - UV_MOSS[1]
            r_top = 0.45 / segs_v
            for lp, t in zip(f.loops, [
                (uc_m + r_top * math.cos(th_a) * du_m, vc_m + r_top * math.sin(th_a) * dv_m),
                (uc_m, vc_m),
                (uc_m + r_top * math.cos(th_b) * du_m, vc_m + r_top * math.sin(th_b) * dv_m),
            ]):
                lp[uv_m].uv = t

    # Cluster of sculpted velvety Bryum moss cushions across the vivarium floor!
    moss_mounds = [
        (-0.22, -0.02, 0.135, 0.115, 0.078, 101),
        (-0.07, +0.05, 0.125, 0.095, 0.068, 102),
        (+0.11, -0.05, 0.140, 0.105, 0.082, 103),
        (+0.25, +0.03, 0.115, 0.100, 0.064, 104),
        (-0.18, +0.08, 0.095, 0.070, 0.048, 105),
        (+0.02, -0.07, 0.105, 0.080, 0.058, 106),
        (+0.22, -0.08, 0.090, 0.070, 0.052, 107),
    ]
    for m_spec in moss_mounds:
        add_moss_mound(*m_spec)

    # --- TWO SMOOTH MARTIAN BASALT STONES (Iwagumi Zen Balance!) ---
    def add_basalt_stone(cx: float, cz: float, rx: float, ry: float, rz: float,
                         pitch_d: float, yaw_d: float, seed: int):
        rng = np.random.default_rng(seed)
        yb = substrate_h(cx, cz) + ry * 0.35
        ret = bmesh.ops.create_icosphere(bm_main, subdivisions=2, radius=1.0)
        verts = ret["verts"]
        for v in verts:
            p = v.co
            # Smooth water-worn faceted volcanic stone displacement
            disp = 1.0 + 0.14 * math.sin(p.x * 2.8 + seed) * math.cos(p.z * 2.4) + 0.08 * math.sin(p.y * 3.5 - seed)
            # Flatten underside gently so stone sits organically nestled in moss
            yy = p.y * ry * disp
            if yy < -ry * 0.45:
                yy = -ry * 0.45 + (yy + ry * 0.45) * 0.35
            v.co = gvec(p.x * rx * disp, yy, p.z * rz * disp)
        faces = list({f for v in verts for f in v.link_faces})
        map_box_uv(faces, uv_m, UV_STONE)
        xf_st = gmat_trs(cx, yb, cz, pitch_d, yaw_d, 0.0)
        bmesh.ops.transform(bm_main, matrix=xf_st, verts=verts)
        for f in faces:
            f.material_index = M_BIO
            f.smooth = True

    add_basalt_stone(-0.02, -0.01, 0.072, 0.058, 0.054, -12.0, +24.0, 301)  # Hero primary basalt boulder
    add_basalt_stone(+0.13, +0.06, 0.044, 0.036, 0.038, +8.0, -35.0, 302)   # Companion basalt stone

    # --- TINY FERN / BRYOPHYTE TUFTS (Real Arched Botanical Fronds Inside Terrarium!) ---
    fern_clumps = [
        (-0.24, -0.05, 6, 0.095),
        (-0.08, -0.08, 7, 0.110),
        (+0.16, -0.07, 6, 0.100),
        (+0.27, +0.01, 5, 0.082),
        (-0.14, +0.07, 5, 0.075),
    ]
    for ci, (fx, fz, n_fronds, flen) in enumerate(fern_clumps):
        fy = substrate_h(fx, fz) + 0.032
        for k in range(n_fronds):
            yaw = (k / n_fronds) * 360.0 + ci * 37.0
            pitch = -52.0 + (k % 3) * 11.0  # negative rot_x tilts +Z blade upward toward +Y!
            l_len = flen * (0.78 + 0.28 * ((k * 3) % 4) / 3.0)
            xf_f = gmat_trs(fx, fy, fz, pitch, yaw, 0.0)
            add_sculpted_leaf(
                bm_main, l_len, l_len * 0.24, l_len * 0.26, 0.004, 0.002,
                segs_l=4, mat_idx=M_BIO, uv_rect=UV_BASIL if k % 2 == 0 else UV_LETTUCE,
                xf=xf_f, width_exp=0.58, seed_phase=ci + k * 0.7
            )

    # -----------------------------------------------------------------------
    # 4. TWO FLANKING SHOWCASE HERB POTS (x = ±0.56 m, resting on y = 0.680 m)
    #    Sculpted dark basalt-ceramic pots + real multi-blade basil & lettuce rosettes!
    # -----------------------------------------------------------------------
    def add_herb_pot(cx: float, cz: float):
        y0 = 0.680
        # Shallow basalt-ceramic drip saucer (y = 0.680..0.698)
        saucer_prof = [
            (0.000, 0.000), (0.096, 0.000), (0.114, 0.014), (0.112, 0.019),
            (0.105, 0.019), (0.094, 0.008), (0.000, 0.008)
        ]
        add_lathe_y(bm_main, saucer_prof, 22, M_BIO, UV_POT, gmat_trs(cx, y0, cz), smooth=True)

        # Sculpted tapered dark basalt-ceramic herb pot (y = 0.688..0.842)
        pot_prof = [
            (0.000, 0.000), (0.082, 0.000), (0.088, 0.012), (0.106, 0.068),
            (0.114, 0.118), (0.116, 0.144), (0.112, 0.154), (0.102, 0.154),
            (0.098, 0.132), (0.094, 0.125), (0.000, 0.125),
        ]
        pot_v = [0.02, 0.05, 0.14, 0.45, 0.75, 0.92, 0.98, 0.96, 0.85, 0.80, 0.78]
        add_lathe_y(bm_main, pot_prof, 24, M_BIO, UV_POT, gmat_trs(cx, y0 + 0.008, cz), smooth=True, v_coords=pot_v)

        # Mounded dark organic potting soil disc inside pot at y = 0.816..0.832
        soil_prof = [(0.099, 0.000), (0.072, 0.011), (0.036, 0.016), (0.000, 0.017)]
        add_lathe_y(bm_main, soil_prof, 16, M_BIO, UV_COMPOST, gmat_trs(cx, y0 + 0.135, cz), smooth=True)

    # LEFT POT (x = -0.56 m): LUSH BUSHY DWARF SWEET BASIL (7 compact branching stems + ~54 plump cupped leaves!)
    add_herb_pot(-0.56, 0.00)
    basil_y0 = 0.822
    stems_basil = [
        # (dx, dz, h, lean_x, lean_z, n_nodes)
        (0.000, 0.000, 0.195, 0.004, 0.006, 4),
        (-0.040, +0.026, 0.145, -0.036, +0.024, 3),
        (+0.042, +0.020, 0.152, +0.038, +0.020, 3),
        (-0.028, -0.038, 0.138, -0.030, -0.034, 3),
        (+0.030, -0.034, 0.144, +0.032, -0.028, 3),
        (-0.048, -0.006, 0.115, -0.045, -0.004, 2),
        (+0.048, +0.005, 0.118, +0.044, +0.006, 2),
    ]
    for si, (sdx, sdz, sh, lx, lz, n_nodes) in enumerate(stems_basil):
        p0 = (-0.56 + sdx, basil_y0, sdz)
        p1 = (-0.56 + sdx + lx * 0.45, basil_y0 + sh * 0.48, sdz + lz * 0.45)
        p2 = (-0.56 + sdx + lx, basil_y0 + sh, sdz + lz)
        add_tube_path(bm_main, [p0, p1, p2], [0.0042, 0.0034, 0.0020], 5, M_BIO, UV_BASIL, cap_start=False)

        # Dense opposite decussate pairs of plump spoon-cupped sweet basil leaves!
        for ni in range(n_nodes):
            t = (ni + 0.55) / (n_nodes + 0.25)
            bx = -0.56 + sdx + lx * t
            by = basil_y0 + sh * t
            bz = sdz + lz * t
            base_yaw = si * 51.0 + ni * 90.0
            for pair_i in (0, 1):
                yaw = base_yaw + pair_i * 180.0 + (ni * 11.0)
                pitch = -12.0 - t * 32.0
                l_len = 0.082 * (1.16 - 0.36 * t)
                l_wid = l_len * 0.78
                xf_l = gmat_trs(bx, by, bz, pitch, yaw, (pair_i * 2 - 1) * 9.0)
                add_sculpted_leaf(
                    bm_main, l_len, l_wid, l_len * 0.26, l_len * 0.16, 0.0020,
                    segs_l=4, mat_idx=M_BIO, uv_rect=UV_BASIL, xf=xf_l, width_exp=0.52, seed_phase=si + ni
                )
        for pair_i in (0, 1):
            xf_tip = gmat_trs(p2[0], p2[1], p2[2], -54.0, si * 40.0 + pair_i * 180.0, 0.0)
            add_sculpted_leaf(bm_main, 0.044, 0.034, 0.011, 0.007, 0.001, 3, M_BIO, UV_BASIL, xf_tip, width_exp=0.52)

    # RIGHT POT (x = +0.56 m): PLUMP BUTTERHEAD LETTUCE ROSETTE (32 broad ruffled spiral leaves!)
    add_herb_pot(+0.56, 0.00)
    let_y0 = 0.822
    golden_deg = 137.508
    n_let = 32
    for li in range(n_let):
        frac = li / (n_let - 1)
        yaw = li * golden_deg + 15.0
        rad_off = 0.005 + frac * 0.038
        lx = +0.56 + math.sin(math.radians(yaw)) * rad_off
        lz = math.cos(math.radians(yaw)) * rad_off
        ly = let_y0 + (1.0 - frac) * 0.038
        # Tight upright inner butterhead heart (-80 deg) opening gracefully to broad outer leaves (-14 deg)!
        pitch = -80.0 + frac * 66.0
        l_len = 0.072 + frac * 0.084
        l_wid = l_len * (0.82 + frac * 0.28)
        cup = l_len * (0.22 - frac * 0.08)
        ruffle = 0.0045 + frac * 0.0065
        xf_let = gmat_trs(lx, ly, lz, pitch, yaw, 0.0)
        add_sculpted_leaf(
            bm_main, l_len, l_wid, l_len * 0.34, cup, ruffle,
            segs_l=4, mat_idx=M_BIO, uv_rect=UV_LETTUCE, xf=xf_let, width_exp=0.46, seed_phase=li * 1.3
        )

    # -----------------------------------------------------------------------
    # 5. CANTILEVERED SLIM 3000K ANODIZED LED GROW-BAR ARCH
    #    Crown height y_max = 1.380 m, LED strip at y = 1.320 m!
    # -----------------------------------------------------------------------
    for sx in (-0.64, +0.64):
        # Rear deck mounting flange bolted neatly to credenza top at z = -0.200
        add_box(bm_main, (0.046, 0.014, 0.052), M_WM, UV_ANOD, gmat_trs(sx, 0.687, -0.200), bevel=0.002)
        add_cyl_y(bm_main, 0.005, 0.005, 0.004, 8, M_WM, UV_BRASS, gmat_trs(sx - 0.014, 0.694, -0.200))
        add_cyl_y(bm_main, 0.005, 0.005, 0.004, 8, M_WM, UV_BRASS, gmat_trs(sx + 0.014, 0.694, -0.200))

        # Graceful cantilevered tubular arch rising at back & curving smoothly forward over plants!
        arch_pts = eval_cubic_bezier(
            (sx, 0.690, -0.200),
            (sx, 1.320, -0.205),
            (sx, 1.372, -0.150),
            (sx, 1.356, +0.010),
            steps=14,
        )
        add_tube_path(bm_main, arch_pts, 0.012, 10, M_WM, UV_ANOD, cap_start=False, cap_end=True)

    # Extruded anodized LED grow-bar heatsink housing (1.36 m wide, centered at z = +0.015, y = 1.346..1.376)
    add_box(bm_main, (1.360, 0.030, 0.058), M_WM, UV_ANOD, gmat_trs(0.0, 1.350, +0.015), bevel=0.004, bevel_segs=2)
    # Slim anodized heatsink cooling fins along top of bar (reaching exact y_max = 1.380 m!)
    for fz in (-0.016, 0.0, +0.016):
        add_box(bm_main, (1.320, 0.014, 0.005), M_WM, UV_ANOD, gmat_trs(0.0, 1.373, +0.015 + fz), bevel=0.001)
    # Brushed brass accent end-cap collars on the grow bar
    for sx in (-0.684, +0.684):
        add_box(bm_main, (0.010, 0.026, 0.052), M_WM, UV_BRASS, gmat_trs(sx, 1.350, +0.015), bevel=0.002)

    # --- SEPARATE GrowBarEmissive SUBNODE (3000K Warm-White LED Diffuser Strip at y = 1.320..1.335 m!) ---
    add_box(bm_led, (1.310, 0.014, 0.034), M_LED, (0.1, 0.1, 0.9, 0.9), gmat_trs(0.0, 1.328, +0.015), bevel=0.002)

    finalize_mesh_obj("Credenza_Body_And_Botanicals", bm_main, mats, parent=root)
    finalize_mesh_obj("TerrariumGlass", bm_glass, mats, parent=root)
    finalize_mesh_obj("GrowBarEmissive", bm_led, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "living_h2_keiko_moss_credenza.glb")
    return audit_and_export_glb(
        out_glb,
        "KeikoMossCredenza_Root",
        expected_bounds={"y_min": 0.0000, "x_abs_max": 0.805, "z_abs_max": 0.245},
    )


# ===========================================================================
# HERO GLB 2: living_h3_elena_game_table.glb
#   STRICT PM FIT-CHECK BOUNDS: X in [-0.95, +0.95], Z in [-0.74, +0.74], y_min = 0.0000
#   Honeycomb-walnut tabletop (0.96 x 0.78 m, y_top = 0.740 m) + 4 ergonomic felt/aluminum chairs
#   + In-progress 19-hex Euro board game + 4-player wooden pieces + player trays + decks + 2 dice!
# ===========================================================================
def build_elena_game_table(tex_paths: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # EXACTLY 3 PBR Materials (<= 4 budget!)
    mat_wm = make_pbr_mat("Mat_Elena_WalnutAndMetal_2K",
                          tex_paths["elena_wm_alb"], tex_paths["elena_wm_orm"], tex_paths["elena_wm_nrm"],
                          nrm_str=0.80)
    mat_felt = make_pbr_mat("Mat_Elena_CharcoalFelt_2K",
                            tex_paths["elena_felt_alb"], tex_paths["elena_felt_orm"], tex_paths["elena_felt_nrm"],
                            nrm_str=1.05)
    mat_game = make_pbr_mat("Mat_Elena_BoardGameAtlas_2K",
                            tex_paths["elena_game_alb"], tex_paths["elena_game_orm"], tex_paths["elena_game_nrm"],
                            nrm_str=0.75)
    mats = [mat_wm, mat_felt, mat_game]
    M_WM, M_FELT, M_GAME = 0, 1, 2

    # UV Rects
    UV_TABLETOP = (0.005, 0.505, 0.995, 0.995)
    UV_ANOD     = (0.02, 0.02, 0.48, 0.48)
    UV_DWALNUT  = (0.52, 0.18, 0.84, 0.48)
    UV_BRASS    = (0.87, 0.02, 0.98, 0.13)
    UV_FELT     = (0.04, 0.04, 0.96, 0.96)

    # Board Game UV Rects (matching tex_synth.py exact row splits!)
    UV_HEX = [
        (0.005, 0.665, 0.195, 0.995),  # 0: Terracotta Mars Plains
        (0.205, 0.665, 0.395, 0.995),  # 1: Blue-Slate Glacier Ice
        (0.405, 0.665, 0.595, 0.995),  # 2: Dark Basalt Quarry
        (0.605, 0.665, 0.795, 0.995),  # 3: Lush Hydroponic Green Dome
        (0.805, 0.665, 0.995, 0.995),  # 4: Ochre Canyon
    ]
    UV_TRAY = [
        (0.005, 0.498, 0.245, 0.656),  # Crimson tray
        (0.255, 0.498, 0.495, 0.656),  # Cobalt tray
        (0.005, 0.334, 0.245, 0.492),  # Ochre tray
        (0.255, 0.334, 0.495, 0.492),  # Cream tray
    ]
    UV_CARDBACK = (0.506, 0.336, 0.744, 0.654)
    UV_CARDSIDE = (0.755, 0.538, 0.995, 0.654)
    UV_PIECES = [
        (0.015, 0.015, 0.235, 0.315),  # Crimson
        (0.265, 0.015, 0.485, 0.315),  # Cobalt
        (0.515, 0.015, 0.735, 0.315),  # Ochre
        (0.765, 0.015, 0.985, 0.315),  # Cream
    ]
    # 6 Dice face UVs (3 cols x 2 rows in u:0.75..1.00, v:0.330..0.531)
    UV_DICE = []
    for fi in range(6):
        c_i, r_i = fi % 3, fi // 3
        du0 = 0.75 + c_i * (0.25 / 3.0) + 0.004
        du1 = 0.75 + (c_i + 1) * (0.25 / 3.0) - 0.004
        # Top row in PIL (r_i == 0) is higher v!
        dv1 = 0.531 - r_i * 0.100 - 0.004
        dv0 = 0.531 - (r_i + 1) * 0.100 + 0.004
        UV_DICE.append((du0, dv0, du1, dv1))

    root = bpy.data.objects.new("ElenaGameTable_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm = bmesh.new()
    uv_l = _uv_layer(bm)

    # -----------------------------------------------------------------------
    # 1. COMPACT BEVELED HONEYCOMB-WALNUT TABLETOP (0.96 x 0.78 m, y_top = 0.740 m)
    #    + Sleek Angled Matte-Black Anodized Aluminum Hairpin/Trestle Legs!
    # -----------------------------------------------------------------------
    tw, td, th = 0.960, 0.780, 0.032
    y_top = 0.740
    # Beveled chamfered tabletop slab (y = 0.708..0.740), custom planar top UV onto Honeycomb-Walnut Marquetry!
    ret = bmesh.ops.create_cube(bm, size=1.0)
    t_verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((tw, td, th, 1.0)), verts=t_verts)
    t_edges = list({e for v in t_verts for e in v.link_edges})
    bev = bmesh.ops.bevel(bm, geom=t_edges, offset=0.006, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    all_tv = [v for v in (set(t_verts) | set(bev.get("verts", []))) if v.is_valid]
    t_faces = list({f for v in all_tv for f in v.link_faces if f.is_valid})
    # Map tabletop UVs: top face -> full honeycomb marquetry, beveled edge & underside -> walnut border!
    for f in t_faces:
        f.material_index = M_WM
        f.smooth = False
        if f.normal.z > 0.65:
            for lp in f.loops:
                lu = (lp.vert.co.x + tw * 0.5) / tw
                lv = (lp.vert.co.y + td * 0.5) / td
                lp[uv_l].uv = (
                    UV_TABLETOP[0] + max(0.0, min(1.0, lu)) * (UV_TABLETOP[2] - UV_TABLETOP[0]),
                    UV_TABLETOP[1] + max(0.0, min(1.0, lv)) * (UV_TABLETOP[3] - UV_TABLETOP[1]),
                )
        else:
            map_box_uv([f], uv_l, UV_DWALNUT)
    bmesh.ops.transform(bm, matrix=gmat_trs(0.0, y_top - th * 0.5, 0.0), verts=all_tv)

    # Recessed matte-black anodized aluminum sub-apron frame (y = 0.678..0.708)
    add_box(bm, (0.72, 0.028, 0.52), M_WM, UV_ANOD, gmat_trs(0.0, 0.693, 0.0), bevel=0.003)

    # Sleek Angled Matte-Black Anodized Aluminum Trestle / Twin-Strut Hairpin Legs (y = 0.0000..0.690)
    # Inset cleanly so all 4 chairs tuck freely underneath with zero collision!
    for sx in (-1.0, +1.0):
        for sz in (-1.0, +1.0):
            top_x, top_z = sx * 0.31, sz * 0.21
            bot_x, bot_z = sx * 0.40, sz * 0.28
            # Twin slender angled hairpin struts converging neatly into a machined brass leveling foot!
            add_tube_path(
                bm,
                [(top_x - sx * 0.032, 0.692, top_z), (bot_x, 0.014, bot_z)],
                0.011, 8, M_WM, UV_ANOD, cap_start=True, cap_end=False
            )
            add_tube_path(
                bm,
                [(top_x, 0.692, top_z - sz * 0.034), (bot_x, 0.014, bot_z)],
                0.011, 8, M_WM, UV_ANOD, cap_start=True, cap_end=False
            )
            # Brass floor ferrule glide flush at y_min = 0.0000!
            add_cyl_y(bm, 0.018, 0.014, 0.015, 10, M_WM, UV_BRASS, gmat_trs(bot_x, 0.000, bot_z))

    # Central horizontal anodized H-stretcher bracing the trestle legs at y = 0.22 m
    for sx in (-1.0, +1.0):
        add_tube_path(bm, [(sx * 0.371, 0.220, -0.258), (sx * 0.371, 0.220, +0.258)], 0.009, 8, M_WM, UV_ANOD)
    add_tube_path(bm, [(-0.371, 0.220, 0.0), (+0.371, 0.220, 0.0)], 0.010, 8, M_WM, UV_ANOD)

    # -----------------------------------------------------------------------
    # 2. 4 SCULPTED BENT-ALUMINUM & WARM-CHARCOAL-FELT ERGONOMIC CHAIRS
    #    N/S tucked at z = ±0.56 m, E/W tucked at x = ±0.66 m, organically angled ±5-11°!
    #    Carefully engineered so EVERY rotated vertex clears X in [-0.95,+0.95], Z in [-0.74,+0.74]!
    # -----------------------------------------------------------------------
    def add_ergonomic_chair(cx: float, cz: float, yaw_deg: float):
        """
        Local chair coords:
          - Front of seat faces local -Z (toward table center when rotated properly!)
          - Backrest sits at local +Z (max +Z = +0.138 m so at z=±0.56 m, max |Z| <= 0.728 m < 0.740 m!)
          - Seat width = 0.38 m (local X in [-0.19, +0.19]), backrest width = 0.35 m
          - Seat height y = 0.445 m, backrest crown y = 0.775 m
        """
        xf = gmat_trs(cx, 0.0, cz, 0.0, yaw_deg, 0.0)

        # A) Sculpted Ergonomic Curved Molded Charcoal-Felt Shell (Continuous Seat -> Lumbar -> Backrest!)
        # Smooth rounded designer Muuto/Eames shell silhouette with verified OUTWARD normals!
        # Spine profile stations: (z_local, y_local, half_w, side_lift, thick)
        stations = [
            (-0.178, 0.426, 0.148, 0.006, 0.020),  # softly rounded waterfall thigh lip
            (-0.140, 0.445, 0.178, 0.014, 0.026),  # front seat cushion
            (-0.045, 0.442, 0.186, 0.020, 0.027),  # mid seat bowl
            (+0.052, 0.450, 0.178, 0.024, 0.026),  # rear seat sweep
            (+0.102, 0.500, 0.168, 0.026, 0.024),  # lumbar transition
            (+0.122, 0.592, 0.168, 0.024, 0.023),  # mid-back cradle
            (+0.130, 0.688, 0.162, 0.018, 0.021),  # upper-back embrace
            (+0.128, 0.742, 0.144, 0.011, 0.019),  # rounded shoulder taper
            (+0.125, 0.766, 0.112, 0.005, 0.017),  # sleek arched backrest crest (zero bat-ears!)
        ]
        n_w = 8  # smooth cross-section across shell width
        top_grid_c = []
        bot_grid_c = []
        for si, (sz, sy, hw, slift, thk) in enumerate(stations):
            if si == 0:
                dz, dy = stations[1][0] - sz, stations[1][1] - sy
            elif si == len(stations) - 1:
                dz, dy = sz - stations[-2][0], sy - stations[-2][1]
            else:
                dz, dy = stations[si + 1][0] - stations[si - 1][0], stations[si + 1][1] - stations[si - 1][1]
            dlen = math.hypot(dz, dy)
            nz_in, ny_in = -dy / dlen, dz / dlen

            row_t, row_b = [], []
            for wi in range(n_w + 1):
                u = -1.0 + 2.0 * (wi / n_w)  # -1..+1
                xx = u * hw
                # Smoothly arched backrest top contour near crown stations
                crest_drop = 0.0
                if si >= len(stations) - 2:
                    crest_drop = -0.012 * (u * u)
                cup_f = (u * u) * slift
                e_thk = thk * (1.0 - 0.30 * (u * u))
                pz_t = sz + nz_in * (cup_f + e_thk * 0.5)
                py_t = sy + crest_drop + ny_in * (cup_f + e_thk * 0.5)
                pz_b = sz + nz_in * (cup_f - e_thk * 0.5)
                py_b = sy + crest_drop + ny_in * (cup_f - e_thk * 0.5)
                row_t.append(bm.verts.new(xf @ gvec(xx, py_t, pz_t)))
                row_b.append(bm.verts.new(xf @ gvec(xx, py_b, pz_b)))
            top_grid_c.append(row_t)
            bot_grid_c.append(row_b)

        shell_faces = []
        def emit_shell_quad(va, vb, vc, vd, uvs_4):
            f = bm.faces.new((va, vb, vc, vd))
            f.material_index = M_FELT
            f.smooth = True
            for lp, t in zip(f.loops, uvs_4):
                lp[uv_l].uv = t
            shell_faces.append(f)

        n_st = len(stations)
        for si in range(n_st - 1):
            va = UV_FELT[1] + (UV_FELT[3] - UV_FELT[1]) * (si / (n_st - 1))
            vb = UV_FELT[1] + (UV_FELT[3] - UV_FELT[1]) * ((si + 1) / (n_st - 1))
            for wi in range(n_w):
                ua = UV_FELT[0] + (UV_FELT[2] - UV_FELT[0]) * (wi / n_w)
                ub = UV_FELT[0] + (UV_FELT[2] - UV_FELT[0]) * ((wi + 1) / n_w)
                # Outward winding: (+Z x +X = +Y on seat top; +X x +Z -> outer shell!)
                emit_shell_quad(top_grid_c[si][wi], top_grid_c[si + 1][wi], top_grid_c[si + 1][wi + 1], top_grid_c[si][wi + 1],
                                [(ua, va), (ua, vb), (ub, vb), (ub, va)])
                emit_shell_quad(bot_grid_c[si][wi], bot_grid_c[si][wi + 1], bot_grid_c[si + 1][wi + 1], bot_grid_c[si + 1][wi],
                                [(ua, va), (ub, va), (ub, vb), (ua, vb)])
            # Left & Right upholstered perimeter seam walls
            emit_shell_quad(top_grid_c[si][0], bot_grid_c[si][0], bot_grid_c[si + 1][0], top_grid_c[si + 1][0],
                            [(0.05, va), (0.10, va), (0.10, vb), (0.05, vb)])
            emit_shell_quad(bot_grid_c[si][n_w], top_grid_c[si][n_w], top_grid_c[si + 1][n_w], bot_grid_c[si + 1][n_w],
                            [(0.90, va), (0.95, va), (0.95, vb), (0.90, vb)])
        # Front lip & top crest closures
        for wi in range(n_w):
            ua = UV_FELT[0] + (UV_FELT[2] - UV_FELT[0]) * (wi / n_w)
            ub = UV_FELT[0] + (UV_FELT[2] - UV_FELT[0]) * ((wi + 1) / n_w)
            emit_shell_quad(top_grid_c[0][wi], top_grid_c[0][wi + 1], bot_grid_c[0][wi + 1], bot_grid_c[0][wi],
                            [(ua, 0.05), (ub, 0.05), (ub, 0.10), (ua, 0.10)])
            emit_shell_quad(bot_grid_c[-1][wi], bot_grid_c[-1][wi + 1], top_grid_c[-1][wi + 1], top_grid_c[-1][wi],
                            [(ua, 0.90), (ub, 0.90), (ub, 0.95), (ua, 0.95)])
        # Mathematically guarantee 100% outward-facing normals on the closed manifold chair shell!
        bmesh.ops.recalc_face_normals(bm, faces=shell_faces)

        # B) Sculpted Bent-Aluminum Tubular Frame (sleek continuous splayed legs + flush welded H-brace!)
        add_box(bm, (0.21, 0.014, 0.19), M_WM, UV_ANOD, xf @ gmat_trs(0.0, 0.422, -0.025), bevel=0.002)
        for sx in (-1.0, +1.0):
            # Sleek smooth bent-aluminum front & rear legs rising cleanly from brass glides into seat cradle
            f_leg = [(sx * 0.168, 0.011, -0.152), (sx * 0.132, 0.240, -0.118), (sx * 0.098, 0.422, -0.092)]
            r_leg = [(sx * 0.162, 0.011, +0.118), (sx * 0.132, 0.240, +0.088), (sx * 0.098, 0.422, +0.052)]
            add_tube_path(bm, f_leg, 0.0092, 8, M_WM, UV_ANOD, xf=xf, cap_start=False, cap_end=True)
            add_tube_path(bm, r_leg, 0.0092, 8, M_WM, UV_ANOD, xf=xf, cap_start=False, cap_end=True)
            # Side welded stretcher connecting front & rear leg cleanly at y = 0.240!
            add_tube_path(bm, [(sx * 0.132, 0.240, -0.118), (sx * 0.132, 0.240, +0.088)], 0.0070, 6, M_WM, UV_ANOD, xf=xf)
            # Sleek bent-aluminum rear lumbar support spine hugging exterior shell!
            spine_pts = [
                (sx * 0.082, 0.424, +0.052),
                (sx * 0.082, 0.480, +0.112),
                (sx * 0.082, 0.595, +0.136),
                (sx * 0.082, 0.675, +0.140),
            ]
            add_tube_path(bm, spine_pts, 0.0072, 8, M_WM, UV_ANOD, xf=xf)
            # Floor-flush machined brass glides (y_min = 0.0000!)
            add_cyl_y(bm, 0.011, 0.0095, 0.012, 8, M_WM, UV_BRASS, xf @ gmat_trs(sx * 0.168, 0.000, -0.152))
            add_cyl_y(bm, 0.011, 0.0095, 0.012, 8, M_WM, UV_BRASS, xf @ gmat_trs(sx * 0.162, 0.000, +0.118))
        # Central welded H-crossbar terminating flush inside the side stretchers at x = ±0.132!
        add_tube_path(bm, [(-0.132, 0.240, -0.015), (+0.132, 0.240, -0.015)], 0.0070, 6, M_WM, UV_ANOD, xf=xf)

    # Place 4 chairs cleanly tucked around the table with organic lived-in ±5-11° angles!
    # North chair at z = +0.555 m (faces -Z -> yaw = 0° + 7° = +7°!)
    add_ergonomic_chair(0.00, +0.555, +7.0)
    # South chair at z = -0.555 m (faces +Z -> yaw = 180° - 9° = 171°!)
    add_ergonomic_chair(0.00, -0.555, 171.0)
    # East chair at x = +0.660 m (faces -X -> local -Z rotated by +90° around +Y points to -X! Wait: check!)
    # Check Godot rot_y(+90 deg): (0, 0, -1) -> (-sin(90), 0, -cos(90)) = (-1, 0, 0) = -X! EXACT!
    add_ergonomic_chair(+0.660, 0.00, +90.0 - 6.0)
    # West chair at x = -0.660 m (faces +X -> rot_y(-90 deg): (0, 0, -1) -> (+1, 0, 0) = +X!)
    add_ergonomic_chair(-0.660, 0.00, -90.0 + 10.0)

    # -----------------------------------------------------------------------
    # 3. IN-PROGRESS WOODEN HEX-TILE EURO BOARD GAME ON TABLETOP (y = 0.740 m)
    #    19 beveled wooden hex terrain tiles + thin dark-walnut border ring
    #    + 4-player wooden pieces (domes, rovers/roads, resource cubes)
    #    + 4 player tray cards + 2 face-down resource decks + 2 tiny ivory dice!
    # -----------------------------------------------------------------------
    gy = y_top  # 0.740 m

    # 19-hex Catan/Mars cluster in axial coords (q, r) with |q|<=2, |r|<=2, |q+r|<=2
    # Pointy-top hexes: spacing d = 0.078 m -> circumradius R_grid = d / sqrt(3) = 0.04503 m
    hex_d = 0.078
    hex_r_grid = hex_d / math.sqrt(3.0)
    hex_r_tile = hex_r_grid - 0.0014  # crisp 2.8 mm seam reveal between wooden tiles!
    hex_th = 0.0085

    def hex_center(q: int, r: int) -> tuple[float, float]:
        x = hex_r_grid * math.sqrt(3.0) * (q + r * 0.5)
        z = hex_r_grid * 1.5 * r
        return (x, z)

    def add_beveled_hex_tile(cx: float, cz: float, tile_type: int):
        # Bottom ring (y=0), mid shoulder (y=hex_th-0.002), beveled top ring (y=hex_th)
        r_out = hex_r_tile
        r_top = hex_r_tile - 0.0022
        y_b, y_m, y_t = gy, gy + hex_th - 0.0022, gy + hex_th
        v_bot, v_mid, v_top = [], [], []
        for k in range(6):
            ang = math.radians(60 * k + 30)  # pointy-top hex vertices!
            ca, sa = math.cos(ang), math.sin(ang)
            v_bot.append(bm.verts.new(gvec(cx + r_out * ca, y_b, cz + r_out * sa)))
            v_mid.append(bm.verts.new(gvec(cx + r_out * ca, y_m, cz + r_out * sa)))
            v_top.append(bm.verts.new(gvec(cx + r_top * ca, y_t, cz + r_top * sa)))

        tu0, tv0, tu1, tv1 = UV_HEX[tile_type]
        uc, vc = 0.5 * (tu0 + tu1), 0.5 * (tv0 + tv1)
        # 1:1 pixel-square circular UV radius inside square 2048x2048 atlas -> perfectly round center token!
        ur = 0.46 * (tu1 - tu0)
        vr = ur

        # Top face (+Y normal -> CCW in XZ when viewed from +Y means reversed angle order!)
        # Check: in Godot (+X right, +Z down-screen), increasing angle from +X toward +Z goes CW from +Y!
        # So reversed(v_top) goes CCW from +Y -> normal is +Y!
        f_top = bm.faces.new(list(reversed(v_top)))
        f_top.material_index = M_GAME
        f_top.smooth = False
        for lp, k_rev in zip(f_top.loops, range(5, -1, -1)):
            ang = math.radians(60 * k_rev + 30)
            lp[uv_l].uv = (uc + ur * math.cos(ang), vc + vr * math.sin(ang))

        # Side walls & chamfered bevel
        for k in range(6):
            kn = (k + 1) % 6
            # Vertical wood edge (outward normal)
            fs = bm.faces.new((v_bot[k], v_mid[k], v_mid[kn], v_bot[kn]))
            fs.material_index = M_WM
            fs.smooth = False
            map_box_uv([fs], uv_l, UV_DWALNUT)
            # Top bevel chamfer
            fb = bm.faces.new((v_mid[k], v_top[k], v_top[kn], v_mid[kn]))
            fb.material_index = M_WM
            fb.smooth = False
            map_box_uv([fb], uv_l, UV_DWALNUT)

    # Balanced aesthetic terrain layout across all 19 hexes!
    # 0=Terracotta Mars Plains, 1=Glacier Ice, 2=Basalt Quarry, 3=Hydroponic Green Dome, 4=Ochre Canyon
    terrain_map = [
        (0, 0, 3),                                          # Center Hero: Lush Hydroponic Dome!
        (1, 0, 0), (-1, 0, 4), (0, 1, 1), (0, -1, 2), (1, -1, 0), (-1, 1, 3),
        (2, 0, 2), (-2, 0, 1), (0, 2, 4), (0, -2, 0),
        (2, -1, 4), (2, -2, 1), (1, -2, 3), (-1, -1, 0),
        (-2, 1, 0), (-2, 2, 2), (-1, 2, 1), (1, 1, 4),
    ]
    for q, r, ttype in terrain_map:
        hx, hz = hex_center(q, r)
        add_beveled_hex_tile(hx, hz, ttype)

    # Thin Dark-Walnut Hexagonal Border Frame Ring aligned 100% parallel to the 6 outer faces of the 19-tile cluster!
    # Outer flat-to-flat apothem = 2.5 * hex_d = 0.195 m -> macro-hex corners at 60*k + 30 deg with R = 0.195/cos(30) = 0.2252 m!
    r_frame_in = 0.2265
    r_frame_out = 0.2445
    y_f0, y_f1 = gy, gy + 0.0115
    for k in range(6):
        a0 = math.radians(60 * k + 30)
        a1 = math.radians(60 * (k + 1) + 30)
        # Build mitered walnut frame bar between corner a0 and a1
        p0_i = (r_frame_in * math.cos(a0), r_frame_in * math.sin(a0))
        p1_i = (r_frame_in * math.cos(a1), r_frame_in * math.sin(a1))
        p0_o = (r_frame_out * math.cos(a0), r_frame_out * math.sin(a0))
        p1_o = (r_frame_out * math.cos(a1), r_frame_out * math.sin(a1))
        vb = [bm.verts.new(gvec(p[0], y_f0, p[1])) for p in (p0_i, p1_i, p1_o, p0_o)]
        vt = [bm.verts.new(gvec(p[0], y_f1, p[1])) for p in (p0_i, p1_i, p1_o, p0_o)]
        # Proper outward winding: top (+Y), outer (+radial), inner (-radial), bottom (-Y)
        bar_faces = [
            bm.faces.new((vt[0], vt[1], vt[2], vt[3])),  # top (+Y)
            bm.faces.new((vb[3], vt[3], vt[2], vb[2])),  # outer edge
            bm.faces.new((vb[1], vt[1], vt[0], vb[0])),  # inner edge
            bm.faces.new((vb[0], vb[3], vb[2], vb[1])),  # bottom (-Y)
        ]
        for f in bar_faces:
            f.material_index = M_WM
            f.smooth = False
        bmesh.ops.recalc_face_normals(bm, faces=bar_faces)
        map_box_uv(bar_faces, uv_l, UV_DWALNUT)

    # --- 4-PLAYER WOODEN MINIATURE PIECES (Domes, Rovers/Roads, Resource Cubes) ---
    def add_mini_dome(px: float, py: float, pz: float, player_i: int):
        # Sculpted miniature geodesic hab dome (base skirt + faceted hemisphere + tiny cupola)
        dome_prof = [
            (0.000, 0.000), (0.0075, 0.000), (0.0075, 0.0055),
            (0.0068, 0.0092), (0.0046, 0.0124), (0.0018, 0.0138), (0.000, 0.0142)
        ]
        add_lathe_y(bm, dome_prof, 8, M_GAME, UV_PIECES[player_i], gmat_trs(px, py, pz), smooth=False)

    def add_mini_rover_road(pA: tuple[float, float], pB: tuple[float, float], py: float, player_i: int):
        mx, mz = 0.5 * (pA[0] + pB[0]), 0.5 * (pA[1] + pB[1])
        dx, dz = pB[0] - pA[0], pB[1] - pA[1]
        length = math.hypot(dx, dz) * 0.72
        # Local +X aligned with (dx, dz): in Godot rot_y(yaw), local +X -> (cos(y), 0, -sin(y))
        yaw = math.degrees(math.atan2(-dz, dx))
        add_box(bm, (length, 0.0055, 0.0068), M_GAME, UV_PIECES[player_i],
                gmat_trs(mx, py + 0.00275, mz, 0.0, yaw, 0.0), bevel=0.0012)

    def add_res_cube(px: float, py: float, pz: float, player_i: int, yaw_deg: float = 0.0):
        add_box(bm, (0.0095, 0.0095, 0.0095), M_GAME, UV_PIECES[player_i],
                gmat_trs(px, py + 0.00475, pz, 0.0, yaw_deg, 0.0), bevel=0.0014)

    def hex_vert(q: int, r: int, corner_k: int) -> tuple[float, float]:
        hx, hz = hex_center(q, r)
        ang = math.radians(60 * corner_k + 30)
        return (hx + hex_r_grid * math.cos(ang), hz + hex_r_grid * math.sin(ang))

    y_board = gy + hex_th
    # Active mid-game settlements & connecting rover-roads for all 4 players!
    # Player 0 (Crimson - North), Player 1 (Cobalt - East), Player 2 (Ochre - South), Player 3 (Cream - West)
    player_domes = [
        (0, (0, 0, 1)), (0, (0, 1, 2)), (0, (1, 0, 1)),
        (1, (1, 0, 5)), (1, (1, -1, 0)), (1, (2, -1, 5)),
        (2, (0, -1, 4)), (2, (-1, -1, 5)), (2, (0, -1, 3)),
        (3, (-1, 0, 3)), (3, (-1, 1, 2)), (3, (-2, 1, 4)),
    ]
    for pi, (q, r, ck) in player_domes:
        vx, vz = hex_vert(q, r, ck)
        add_mini_dome(vx, y_board, vz, pi)

    player_roads = [
        (0, hex_vert(0, 0, 1), hex_vert(0, 0, 2)),
        (0, hex_vert(0, 1, 2), hex_vert(0, 1, 3)),
        (0, hex_vert(1, 0, 1), hex_vert(1, 0, 0)),
        (0, hex_vert(0, 0, 0), hex_vert(0, 0, 1)),
        (1, hex_vert(1, 0, 5), hex_vert(1, 0, 0)),
        (1, hex_vert(1, -1, 0), hex_vert(1, -1, 5)),
        (1, hex_vert(2, -1, 5), hex_vert(2, -1, 4)),
        (1, hex_vert(1, -1, 0), hex_vert(1, -1, 1)),
        (2, hex_vert(0, -1, 4), hex_vert(0, -1, 5)),
        (2, hex_vert(0, -1, 3), hex_vert(0, -1, 4)),
        (2, hex_vert(-1, -1, 5), hex_vert(-1, -1, 4)),
        (2, hex_vert(0, -2, 1), hex_vert(0, -2, 2)),
        (3, hex_vert(-1, 0, 3), hex_vert(-1, 0, 2)),
        (3, hex_vert(-1, 1, 2), hex_vert(-1, 1, 3)),
        (3, hex_vert(-2, 1, 4), hex_vert(-2, 1, 3)),
        (3, hex_vert(-1, 0, 3), hex_vert(-1, 0, 4)),
    ]
    for pi, pA, pB in player_roads:
        add_mini_rover_road(pA, pB, y_board, pi)

    # --- 4 NEAT PLAYER TRAY CARDS (with reserve cubes & spare dome resting on each!) ---
    tray_specs = [
        # (player_i, tx, tz, yaw_deg)
        (0, -0.02, +0.305, +4.0),    # North player (Crimson)
        (1, +0.355, +0.02, +86.0),   # East player (Cobalt)
        (2, +0.02, -0.305, 176.0),   # South player (Ochre)
        (3, -0.355, -0.02, -94.0),   # West player (Cream)
    ]
    for pi, tx, tz, yaw in tray_specs:
        t_xf = gmat_trs(tx, gy, tz, 0.0, yaw, 0.0)
        # Beveled card-board tray base (0.148 x 0.0038 x 0.092 m)
        add_box(bm, (0.148, 0.0038, 0.092), M_WM, UV_DWALNUT, t_xf @ gmat_trs(0.0, 0.0019, 0.0), bevel=0.0008)
        # Printed player tray card face on top (+Y)
        add_quad_godot(
            bm,
            (-0.071, 0.0040, +0.043), (+0.071, 0.0040, +0.043),
            (+0.071, 0.0040, -0.043), (-0.071, 0.0040, -0.043),
            M_GAME, UV_TRAY[pi], t_xf
        )
        # Neat reserve resource cubes + 1 spare dome per player sitting on/beside tray!
        for ci_c, (rx, rz, cyaw) in enumerate([(-0.042, +0.012, 14.0), (-0.026, +0.014, -18.0), (+0.015, +0.008, 7.0), (+0.036, +0.012, 32.0)]):
            w_p = t_xf @ gvec(rx, 0.0040, rz)
            # Convert back to Godot coords for helper: Blender(bx, by, bz) -> Godot(bx, bz, -by)
            add_res_cube(w_p.x, w_p.z, -w_p.y, (pi + ci_c) % 4 if ci_c >= 2 else pi, yaw + cyaw)
        w_d = t_xf @ gvec(+0.056, 0.0040, -0.012)
        add_mini_dome(w_d.x, w_d.z, -w_d.y, pi)

    # --- 2 TIDY FACE-DOWN RESOURCE CARD DECKS ---
    def add_card_deck(dx: float, dz: float, yaw_deg: float):
        d_xf = gmat_trs(dx, gy, dz, 0.0, yaw_deg, 0.0)
        cw, ch_d, cl = 0.060, 0.022, 0.086
        add_box(bm, (cw, ch_d, cl), M_GAME, UV_CARDSIDE, d_xf @ gmat_trs(0.0, ch_d * 0.5, 0.0), bevel=0.0012)
        # Crisp printed card-back artwork on top of deck
        add_quad_godot(
            bm,
            (-cw * 0.48, ch_d + 0.0004, +cl * 0.48), (+cw * 0.48, ch_d + 0.0004, +cl * 0.48),
            (+cw * 0.48, ch_d + 0.0004, -cl * 0.48), (-cw * 0.48, ch_d + 0.0004, -cl * 0.48),
            M_GAME, UV_CARDBACK, d_xf
        )
        # Slight organically shifted top card (+3.5 deg) for natural human touch!
        top_xf = d_xf @ gmat_trs(0.002, ch_d + 0.0005, -0.001, 0.0, 3.5, 0.0)
        add_box(bm, (cw, 0.0012, cl), M_GAME, UV_CARDSIDE, top_xf @ gmat_trs(0.0, 0.0006, 0.0))
        add_quad_godot(
            bm,
            (-cw * 0.48, 0.0014, +cl * 0.48), (+cw * 0.48, 0.0014, +cl * 0.48),
            (+cw * 0.48, 0.0014, -cl * 0.48), (-cw * 0.48, 0.0014, -cl * 0.48),
            M_GAME, UV_CARDBACK, top_xf
        )

    add_card_deck(+0.330, +0.255, -14.0)  # NE resource deck
    add_card_deck(-0.330, -0.255, +162.0) # SW tech/event deck

    # --- 2 TINY IVORY WOODEN DICE (with crisp pip faces 1..6!) ---
    def add_ivory_die(dx: float, dz: float, yaw_deg: float, top_face_idx: int):
        ds = 0.0155
        d_xf = gmat_trs(dx, gy + ds * 0.5, dz, 0.0, yaw_deg, 0.0)
        # Chamfered ivory birch cube body
        add_box(bm, (ds, ds, ds), M_GAME, UV_PIECES[3], d_xf, bevel=0.0022, bevel_segs=1)
        # Crisp pip quads slightly proud on top & 4 vertical sides
        h = ds * 0.5 + 0.00025
        q = ds * 0.36
        # Top (+Y)
        add_quad_godot(bm, (-q, h, +q), (+q, h, +q), (+q, h, -q), (-q, h, -q), M_GAME, UV_DICE[top_face_idx % 6], d_xf)
        # +Z, -Z, +X, -X sides
        add_quad_godot(bm, (-q, -q, h), (+q, -q, h), (+q, +q, h), (-q, +q, h), M_GAME, UV_DICE[(top_face_idx + 1) % 6], d_xf)
        add_quad_godot(bm, (+q, -q, -h), (-q, -q, -h), (-q, +q, -h), (+q, +q, -h), M_GAME, UV_DICE[(top_face_idx + 2) % 6], d_xf)
        add_quad_godot(bm, (h, -q, +q), (h, -q, -q), (h, +q, -q), (h, +q, +q), M_GAME, UV_DICE[(top_face_idx + 3) % 6], d_xf)
        add_quad_godot(bm, (-h, -q, -q), (-h, -q, +q), (-h, +q, +q), (-h, +q, -q), M_GAME, UV_DICE[(top_face_idx + 4) % 6], d_xf)

    add_ivory_die(+0.225, +0.205, +28.0, 4)  # Shows 5 on top
    add_ivory_die(+0.252, +0.182, -19.0, 2)  # Shows 3 on top (rolled an 8!)

    finalize_mesh_obj("Elena_GameTable_And_BoardGame", bm, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "living_h3_elena_game_table.glb")
    return audit_and_export_glb(
        out_glb,
        "ElenaGameTable_Root",
        expected_bounds={"y_min": 0.0000, "x_abs_max": 0.950, "z_abs_max": 0.740},
    )


# ===========================================================================
# HERO GLB 3: living_h3_mei_basalt_ceramics.glb
#   Wall-Mounted Display Rail:
#     z = 0.0000 m is rear wall-mount flange flush against wall (Z in [0.0000, +0.240])
#     y = 0.0000 m is top surface of floating shelf (X in [-0.575, +0.575], 1.15 m wide)
#   Separate subnodes: BasaltGlassVases (glass), ShelfAccentEmissive (under-shelf warm LED)
# ===========================================================================
def build_mei_basalt_ceramics(tex_paths: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # EXACTLY 4 Materials (<= 4 budget!)
    mat_hw = make_pbr_mat("Mat_Mei_ShelfHardware_2K",
                          tex_paths["mei_hw_alb"], tex_paths["mei_hw_orm"], tex_paths["mei_hw_nrm"],
                          nrm_str=0.75)
    mat_cer = make_pbr_mat("Mat_Mei_BasaltCeramics_2K",
                           tex_paths["mei_cer_alb"], tex_paths["mei_cer_orm"], tex_paths["mei_cer_nrm"],
                           nrm_str=0.95, double_sided=True, coat_weight=0.35, coat_roughness=0.14)
    mat_glass = make_glass_mat("Mat_Mei_BasaltGlass",
                               tex_paths["mei_glass_rgba"],
                               orm_path=tex_paths["mei_glass_orm"],
                               nrm_path=tex_paths["mei_glass_nrm"],
                               ior=1.54, nrm_str=0.45)
    mat_led = make_emissive_mat("Mat_Mei_ShelfAccentEmissive",
                                (1.0, 0.92, 0.76), (1.0, 0.83, 0.54), strength=4.2)
    mats = [mat_hw, mat_cer, mat_glass, mat_led]
    M_HW, M_CER, M_GL, M_LED = 0, 1, 2, 3

    # UV Rects
    UV_ANOD    = (0.02, 0.02, 0.48, 0.98)
    UV_BRASS   = (0.52, 0.02, 0.98, 0.98)
    UV_OBSGLZ  = (0.01, 0.01, 0.49, 0.99)   # Obsidian-bronze crackle glaze (v=0 raw foot -> v=1 copper rim)
    UV_STONEW  = (0.51, 0.46, 0.99, 0.99)   # Satin Martian stoneware (v_local 0 raw foot -> 1 warm lip)
    UV_STEM    = (0.51, 0.02, 0.67, 0.43)
    UV_DRYLEAF = (0.69, 0.02, 0.98, 0.43)
    UV_BGLASS  = (0.01, 0.01, 0.99, 0.99)

    root = bpy.data.objects.new("MeiBasaltCeramics_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_main = bmesh.new()
    bm_glass = bmesh.new()
    bm_led = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. SLEEK FLOATING MATTE-BLACK ANODIZED SHELF RAIL
    #    1.15 m wide (X in [-0.575, +0.575]) x 0.032 m thick (Y in [-0.032, 0.000]) x 0.24 m deep (Z in [0.000, +0.240])
    #    Rear keyhole wall-mount flange flush at z = 0.0000!
    #    Thin brushed brass front 0.38g safety lip rail + under-shelf warm LED strip!
    # -----------------------------------------------------------------------
    # Main floating anodized shelf body (z = +0.008 .. +0.240, y = -0.032 .. 0.000)
    add_box(bm_main, (1.150, 0.032, 0.232), M_HW, UV_ANOD, gmat_trs(0.0, -0.016, +0.124), bevel=0.0025)
    # Recessed rear wall-mount keyhole flange bar FLUSH at z = 0.0000 (z = 0.000..0.008, y = -0.044..+0.012)
    add_box(bm_main, (1.110, 0.056, 0.008), M_HW, UV_ANOD, gmat_trs(0.0, -0.016, +0.004), bevel=0.0012)
    # Recessed machined brass keyhole fastener bosses along rear flange (+Z exposed top strip)
    for kx in (-0.46, 0.0, +0.46):
        add_cyl_y(bm_main, 0.005, 0.005, 0.004, 10, M_HW, UV_BRASS, gmat_trs(kx, +0.003, +0.008, 90.0, 0.0, 0.0))

    # Thin Brushed Brass Front 0.38g Safety Lip Rail (keeps ceramics secure in Martian 0.38g!)
    rail_z = +0.228
    rail_y = +0.022
    add_tube_path(bm_main, [(-0.555, rail_y, rail_z), (+0.555, rail_y, rail_z)], 0.0035, 10, M_HW, UV_BRASS)
    # End returns tucking neatly back into shelf sides at x = ±0.555
    for sx in (-0.555, +0.555):
        add_tube_path(bm_main, [(sx, rail_y, rail_z), (sx, rail_y, +0.185), (sx, 0.000, +0.185)], 0.0035, 8, M_HW, UV_BRASS, cap_end=False)
    # 4 Slim Turned Brass Stanchion Posts anchoring rail cleanly to shelf top (y = 0.000..0.022)
    for px in (-0.555, -0.185, +0.185, +0.555):
        add_cyl_y(bm_main, 0.0065, 0.0050, 0.005, 10, M_HW, UV_BRASS, gmat_trs(px, 0.000, rail_z))
        add_cyl_y(bm_main, 0.0036, 0.0036, 0.022, 10, M_HW, UV_BRASS, gmat_trs(px, 0.000, rail_z))

    # Under-shelf recessed anodized LED diffuser channel + ShelfAccentEmissive strip (y = -0.036..-0.032)
    add_box(bm_main, (1.060, 0.006, 0.024), M_HW, UV_ANOD, gmat_trs(0.0, -0.033, +0.055), bevel=0.001)
    add_box(bm_led, (1.030, 0.005, 0.014), M_LED, (0.1, 0.1, 0.9, 0.9), gmat_trs(0.0, -0.0355, +0.055), bevel=0.001)

    # -----------------------------------------------------------------------
    # 2. 2 NESTED HAND-THROWN OBSIDIAN-BRONZE GLAZED RAMEN/SALAD BOWLS (x = -0.375 m)
    #    Real lathe-turned pottery profiles w/ raw basalt foot ring, smooth rolled rim & hollow interior!
    # -----------------------------------------------------------------------
    def add_ramen_bowl(xf: Matrix, scale_r: float = 1.0, scale_h: float = 1.0):
        # Explicit v_coords: 0.00..0.12 raw foot ring -> 0.14..0.78 obsidian-bronze crackle -> 0.85..0.98 copper rim -> 0.72..0.30 glossy interior!
        raw_prof = [
            (0.000, 0.000, 0.02),
            (0.046, 0.000, 0.04),  # trimmed unglazed raw basalt foot ring
            (0.048, 0.010, 0.11),  # foot undercut bevel
            (0.068, 0.024, 0.24),  # lower bowl swell
            (0.088, 0.048, 0.48),  # sweeping thrown wall
            (0.100, 0.072, 0.70),  # upper flare
            (0.105, 0.089, 0.88),  # copper-bronze rim flash
            (0.103, 0.094, 0.96),  # smooth rolled rim crest
            (0.097, 0.092, 0.92),  # inner rim fillet
            (0.092, 0.070, 0.72),  # glossy glazed interior wall
            (0.076, 0.042, 0.52),  # interior bowl curve
            (0.048, 0.019, 0.34),  # inner well
            (0.000, 0.014, 0.26),  # interior floor center (glazed, NOT raw!)
        ]
        prof = [(r * scale_r, y * scale_h) for (r, y, _) in raw_prof]
        vcs = [v for (_, _, v) in raw_prof]
        add_lathe_y(bm_main, prof, 30, M_CER, UV_OBSGLZ, xf, smooth=True, v_coords=vcs)

    # Outer large ramen/salad bowl resting flush on shelf y = 0.0000
    add_ramen_bowl(gmat_trs(-0.375, 0.000, +0.118), scale_r=1.00, scale_h=1.00)
    # Inner nested slightly smaller bowl resting cleanly inside outer bowl (tilted 7° for artisan gallery reveal!)
    add_ramen_bowl(gmat_trs(-0.365, 0.028, +0.122, 4.0, 25.0, -6.5), scale_r=0.81, scale_h=0.84)

    # -----------------------------------------------------------------------
    # 3. 1 SCULPTURAL POUR-OVER STONEWARE CARAFE / TEA PITCHER (x = -0.085 m)
    #    Curved pouring spout integrated seamlessly into rim + sweeping pulled-clay ear handle!
    # -----------------------------------------------------------------------
    carafe_raw = [
        (0.000, 0.000, 0.02),
        (0.046, 0.000, 0.05),   # trimmed unglazed raw basalt foot
        (0.050, 0.012, 0.13),   # foot chamfer
        (0.062, 0.036, 0.24),   # lower curve
        (0.069, 0.066, 0.39),   # generous rounded belly
        (0.068, 0.094, 0.52),   # upper belly swell
        (0.057, 0.124, 0.67),   # graceful hourglass shoulder taper
        (0.043, 0.148, 0.76),   # neck transition
        (0.036, 0.168, 0.83),   # slender pouring neck
        (0.038, 0.192, 0.91),   # upper neck flare
        (0.044, 0.212, 0.97),   # toasted bronze pouring collar
        (0.041, 0.216, 0.99),   # smooth rim crest
        (0.036, 0.211, 0.94),   # inner lip
        (0.030, 0.165, 0.72),   # hollow dark glazed throat
        (0.042, 0.115, 0.52),   # deep interior chamber
        (0.000, 0.105, 0.45),   # interior shadow plug
    ]
    carafe_prof = [(r, y) for (r, y, _) in carafe_raw]
    carafe_v = [v for (_, _, v) in carafe_raw]

    def carafe_spout_fn(idx: int, r: float, y: float, th: float) -> tuple[float, float]:
        # Pull a crisp, sculptural pouring spout seamlessly out of the collar rim around theta = pi (-X/+Z side)!
        if idx in (9, 10, 11, 12):
            d_th = math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))
            w_sp = math.exp(-((d_th / 0.38) ** 2))
            if idx == 10:
                return r + 0.020 * w_sp, y + 0.008 * w_sp
            elif idx == 11:
                return r + 0.022 * w_sp, y + 0.007 * w_sp
            elif idx == 12:
                return r + 0.018 * w_sp, y + 0.005 * w_sp
            else:
                return r + 0.008 * w_sp, y + 0.002 * w_sp
        return r, y

    carafe_xf = gmat_trs(-0.085, 0.000, +0.122, 0.0, -18.0, 0.0)
    add_lathe_y(bm_main, carafe_prof, 30, M_CER, UV_STONEW, carafe_xf, smooth=True,
                v_coords=carafe_v, spout_fn=carafe_spout_fn)

    # Sweeping curved pulled-clay stoneware handle opposite the spout (+X side in carafe local space!)
    handle_pts = eval_cubic_bezier(
        (+0.036, 0.184, 0.0),
        (+0.112, 0.195, 0.0),
        (+0.116, 0.082, 0.0),
        (+0.064, 0.062, 0.0),
        steps=14,
    )
    add_tube_path(bm_main, handle_pts, [0.0075] * 15, 10, M_CER,
                  (0.56, 0.60, 0.94, 0.86), xf=carafe_xf, aspect_n=0.58)

    # -----------------------------------------------------------------------
    # 4. 3 STACKED/PAIRED MARTIAN STONEWARE ESPRESSO CUPS & SAUCERS (x = +0.12 .. +0.27 m)
    # -----------------------------------------------------------------------
    def add_saucer(xf: Matrix):
        s_raw = [
            (0.000, 0.000, 0.02),
            (0.034, 0.000, 0.06),  # raw basalt foot ring
            (0.038, 0.005, 0.15),
            (0.058, 0.011, 0.65),
            (0.063, 0.017, 0.94),  # upturned artisan saucer rim
            (0.060, 0.018, 0.98),
            (0.055, 0.014, 0.86),
            (0.036, 0.008, 0.56),  # central cup well lip
            (0.032, 0.006, 0.48),
            (0.000, 0.006, 0.45),
        ]
        add_lathe_y(bm_main, [(r, y) for r, y, _ in s_raw], 24, M_CER, UV_STONEW, xf, smooth=True,
                    v_coords=[v for _, _, v in s_raw])

    def add_espresso_cup(xf: Matrix, use_obsidian: bool = False):
        c_raw = [
            (0.000, 0.000, 0.02),
            (0.022, 0.000, 0.06),  # trimmed unglazed foot ring
            (0.025, 0.007, 0.14),
            (0.033, 0.024, 0.42),  # tactile belly
            (0.035, 0.048, 0.76),  # wall
            (0.036, 0.062, 0.95),  # drinking lip
            (0.0335, 0.064, 0.99),
            (0.031, 0.061, 0.92),  # inner lip
            (0.029, 0.024, 0.52),  # hollow interior
            (0.020, 0.010, 0.36),
            (0.000, 0.009, 0.32),
        ]
        uv_c = UV_OBSGLZ if use_obsidian else UV_STONEW
        add_lathe_y(bm_main, [(r, y) for r, y, _ in c_raw], 22, M_CER, uv_c, xf, smooth=True,
                    v_coords=[v for _, _, v in c_raw])
        # Cute curved espresso ear handle
        eh_pts = eval_cubic_bezier(
            (+0.033, 0.052, 0.0),
            (+0.058, 0.055, 0.0),
            (+0.056, 0.018, 0.0),
            (+0.029, 0.018, 0.0),
            steps=10,
        )
        h_uv = (0.08, 0.30, 0.42, 0.72) if use_obsidian else (0.56, 0.60, 0.94, 0.84)
        add_tube_path(bm_main, eh_pts, 0.0042, 8, M_CER, h_uv, xf=xf, aspect_n=0.68)

    # Pair 1: Standalone espresso cup + saucer at x = +0.118, z = +0.135
    add_saucer(gmat_trs(+0.118, 0.000, +0.135))
    add_espresso_cup(gmat_trs(+0.118, 0.006, +0.135, 0.0, +28.0, 0.0), use_obsidian=False)

    # Stacked Pair 2 & 3: 2 nested saucers + stacked espresso cups at x = +0.258, z = +0.115
    add_saucer(gmat_trs(+0.258, 0.000, +0.115))
    add_saucer(gmat_trs(+0.258, 0.0085, +0.115))
    add_espresso_cup(gmat_trs(+0.258, 0.0145, +0.115, 0.0, -24.0, 0.0), use_obsidian=True)
    # Cup 3 seated neatly atop Cup 2's rim (foot r=0.022 rests cleanly inside Cup 2 rim r_inner=0.031 -> y=0.068!)
    add_espresso_cup(gmat_trs(+0.258, 0.069, +0.115, 0.0, +36.0, 0.0), use_obsidian=False)

    # -----------------------------------------------------------------------
    # 5. 2 TALL SLENDER ANNEALED IRIDESCENT BASALT-GLASS VASES (Separate Subnode: BasaltGlassVases!)
    #    + Tiny Dried Pressed Sprig of Basil/Rosemary Standing Inside Vase 1!
    # -----------------------------------------------------------------------
    def add_basalt_glass_vase(xf: Matrix, profile_ry: list[tuple[float, float]]):
        add_lathe_y(bm_glass, profile_ry, 36, M_GL, UV_BGLASS, xf, smooth=True)

    # Vase 1 (Silky hand-blown sculptural slender amphora bud vase, h = 0.285 m, x = +0.415, z = +0.112)
    vase1_prof = [
        (0.000, 0.000), (0.027, 0.000), (0.033, 0.012), (0.040, 0.036),
        (0.045, 0.068), (0.046, 0.098), (0.042, 0.128), (0.034, 0.158),
        (0.025, 0.188), (0.019, 0.218), (0.017, 0.248), (0.0195, 0.276),
        (0.0205, 0.284), (0.019, 0.285), (0.0165, 0.280), (0.014, 0.246),
        (0.016, 0.206), (0.029, 0.148), (0.038, 0.096), (0.031, 0.040),
        (0.022, 0.018), (0.000, 0.016),
    ]
    add_basalt_glass_vase(gmat_trs(+0.415, 0.000, +0.112), vase1_prof)

    # Vase 2 (Silky companion slender volcanic teardrop vase, h = 0.212 m, x = +0.502, z = +0.146)
    vase2_prof = [
        (0.000, 0.000), (0.024, 0.000), (0.030, 0.012), (0.036, 0.034),
        (0.039, 0.062), (0.038, 0.090), (0.033, 0.118), (0.024, 0.146),
        (0.017, 0.174), (0.0165, 0.194), (0.0185, 0.209), (0.017, 0.212),
        (0.0145, 0.207), (0.013, 0.174), (0.022, 0.130), (0.032, 0.082),
        (0.025, 0.032), (0.019, 0.016), (0.000, 0.014),
    ]
    add_basalt_glass_vase(gmat_trs(+0.502, 0.000, +0.146), vase2_prof)

    # Tiny Dried Pressed Sprig of Basil/Rosemary inside Vase 1 (visible through smoked amber-teal glass!)
    sprig_pts = eval_cubic_bezier(
        (+0.412, 0.022, +0.110),
        (+0.417, 0.155, +0.113),
        (+0.414, 0.275, +0.112),
        (+0.436, 0.352, +0.122),
        steps=10,
    )
    add_tube_path(bm_main, sprig_pts, [0.0020, 0.0019, 0.0018, 0.0017, 0.0016, 0.0015, 0.0014, 0.0013, 0.0012, 0.0011, 0.0009],
                  6, M_CER, UV_STEM)
    # Delicate secondary side twig branching cleanly above the vase mouth
    twig_pts = eval_cubic_bezier(
        (+0.416, 0.288, +0.113),
        (+0.402, 0.312, +0.118),
        (+0.392, 0.330, +0.124),
        (+0.386, 0.342, +0.128),
        steps=6,
    )
    add_tube_path(bm_main, twig_pts, 0.0011, 5, M_CER, UV_STEM)
    # Opposite pairs of delicate dried rosemary/basil leaf blades along upper sprig & side twig!
    leaf_nodes = [
        (sprig_pts[8], 0.028, 0.011, 20.0),
        (sprig_pts[8], 0.026, 0.010, 200.0),
        (sprig_pts[9], 0.026, 0.010, 105.0),
        (sprig_pts[9], 0.024, 0.009, 285.0),
        (sprig_pts[10], 0.022, 0.009, 45.0),
        (sprig_pts[10], 0.020, 0.008, 225.0),
        (twig_pts[3], 0.024, 0.009, 130.0),
        (twig_pts[3], 0.022, 0.009, 310.0),
        (twig_pts[5], 0.021, 0.008, 70.0),
        (twig_pts[5], 0.019, 0.008, 250.0),
    ]
    for (lx, ly, lz), ll, lw, lyaw in leaf_nodes:
        add_sculpted_leaf(
            bm_main, ll, lw, ll * 0.20, 0.0015, 0.0005, 3, M_CER, UV_DRYLEAF,
            gmat_trs(lx, ly, lz, -38.0, lyaw, 0.0), width_exp=0.70
        )

    finalize_mesh_obj("Mei_Shelf_And_Stoneware", bm_main, mats, parent=root)
    finalize_mesh_obj("BasaltGlassVases", bm_glass, mats, parent=root)
    finalize_mesh_obj("ShelfAccentEmissive", bm_led, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "living_h3_mei_basalt_ceramics.glb")
    return audit_and_export_glb(
        out_glb,
        "MeiBasaltCeramics_Root",
        expected_bounds={"x_abs_max": 0.578},
    )


# ===========================================================================
# MAIN ENTRYPOINT
# ===========================================================================
def _expected_tex_paths(tex_dir: str) -> dict[str, dict[str, str]]:
    return {
        "keiko": {
            "keiko_wm_alb": os.path.join(tex_dir, "keiko_woodmetal_alb.png"),
            "keiko_wm_orm": os.path.join(tex_dir, "keiko_woodmetal_orm.png"),
            "keiko_wm_nrm": os.path.join(tex_dir, "keiko_woodmetal_nrm.png"),
            "keiko_bio_alb": os.path.join(tex_dir, "keiko_botanical_alb.png"),
            "keiko_bio_orm": os.path.join(tex_dir, "keiko_botanical_orm.png"),
            "keiko_bio_nrm": os.path.join(tex_dir, "keiko_botanical_nrm.png"),
            "keiko_glass_rgba": os.path.join(tex_dir, "keiko_terrarium_glass.png"),
        },
        "elena": {
            "elena_wm_alb": os.path.join(tex_dir, "elena_walnutmetal_alb.png"),
            "elena_wm_orm": os.path.join(tex_dir, "elena_walnutmetal_orm.png"),
            "elena_wm_nrm": os.path.join(tex_dir, "elena_walnutmetal_nrm.png"),
            "elena_felt_alb": os.path.join(tex_dir, "elena_felt_alb.png"),
            "elena_felt_orm": os.path.join(tex_dir, "elena_felt_orm.png"),
            "elena_felt_nrm": os.path.join(tex_dir, "elena_felt_nrm.png"),
            "elena_game_alb": os.path.join(tex_dir, "elena_boardgame_alb.png"),
            "elena_game_orm": os.path.join(tex_dir, "elena_boardgame_orm.png"),
            "elena_game_nrm": os.path.join(tex_dir, "elena_boardgame_nrm.png"),
        },
        "mei": {
            "mei_hw_alb": os.path.join(tex_dir, "mei_hardware_alb.png"),
            "mei_hw_orm": os.path.join(tex_dir, "mei_hardware_orm.png"),
            "mei_hw_nrm": os.path.join(tex_dir, "mei_hardware_nrm.png"),
            "mei_cer_alb": os.path.join(tex_dir, "mei_ceramics_alb.png"),
            "mei_cer_orm": os.path.join(tex_dir, "mei_ceramics_orm.png"),
            "mei_cer_nrm": os.path.join(tex_dir, "mei_ceramics_nrm.png"),
            "mei_glass_rgba": os.path.join(tex_dir, "mei_basalt_glass_rgba.png"),
            "mei_glass_orm": os.path.join(tex_dir, "mei_basalt_glass_orm.png"),
            "mei_glass_nrm": os.path.join(tex_dir, "mei_basalt_glass_nrm.png"),
        },
    }


def main() -> None:
    print("[D-034] Pure-Gemini-Neon Living-Room Hero Props Pass (Blender 5.3.1)")
    expected = _expected_tex_paths(TEX_DIR)
    all_exist = all(os.path.exists(p) for grp in expected.values() for p in grp.values())
    if "--refresh-tex" in sys.argv or not all_exist:
        tex_all = tex_synth.generate_all(TEX_DIR)
    else:
        print(f"[D-034] Reusing cached 2K PBR textures in {TEX_DIR} (pass --refresh-tex to regenerate)")
        tex_all = expected

    manifest = {
        "pass": "D-034_living_hero_props",
        "generator": "build_living_hero_props.py",
        "blender_version": bpy.app.version_string,
        "props": {},
    }
    manifest["props"]["living_h2_keiko_moss_credenza"] = build_keiko_moss_credenza(tex_all["keiko"])
    manifest["props"]["living_h3_elena_game_table"] = build_elena_game_table(tex_all["elena"])
    manifest["props"]["living_h3_mei_basalt_ceramics"] = build_mei_basalt_ceramics(tex_all["mei"])

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[D-034] Wrote manifest -> {MANIFEST_PATH}")
    print("[D-034] ALL 3 LIVING-ROOM HERO CENTERPIECE GLBs BUILT & AUDITED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
