"""
build_basement_hero_halls.py — Pure-Gemini-Neon Basement Hall Hero Pass (Blender 5.3.1)

Builds 4 AAA hard-sci-fi centerpiece GLBs strictly inside:
  C:\\Users\\Samuel\\.gemini\\antigravity\\brain\\5cd257d6-8992-49f6-bd17-57ade1d62bb6\\scratch\\basement_hero_halls\\

  1. lab_h1_nadya_cnc_5axis.glb       (<= 14,000 tris, <= 4 mats, 2.35 W x 1.80 D x 2.20 H, y_min=0.0000)
     - Separate glass subnode:    CNC_SafetyGlass  (cast_shadow = OFF)
     - Separate emissive subnode: CNC_HMI_Emissive (cast_shadow = OFF)
  2. lab_h1_shop_grinder_drill.glb    (<=  7,500 tris, <= 4 mats, 1.55 W x 0.70 D x 1.75 H, y_min=0.0000)
     - Separate glass subnode:    Grinder_Glass    (cast_shadow = OFF)
  3. lab_h3_mei_basalt_kiln.glb       (<= 14,000 tris, <= 4 mats, 2.20 W x 1.55 D x 2.05 H, y_min=0.0000)
     - Separate emissive subnode: KilnGlowEmissive (cast_shadow = OFF)
     - Separate glass subnode:    Kiln_ViewportGlass (cast_shadow = OFF)
  4. lab_h3_mei_pottery_station.glb   (<=  7,500 tris, <= 4 mats, 1.95 W x 0.90 D x 1.65 H, y_min=0.0000)

ZERO repository files edited. ZERO AI image generation.
Run with Blender 5.3.1:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python build_basement_hero_halls.py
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
from mathutils import Matrix, Vector

import tex_synth_basement

OUT_DIR = SCRIPT_DIR
TEX_DIR = os.path.join(OUT_DIR, "textures")
MANIFEST_PATH = os.path.join(OUT_DIR, "manifest.json")
MAX_MATS = 4


# ===========================================================================
# GODOT <-> BLENDER COORDINATE SYSTEM (+X right, +Y up, +Z front)
#   gvec(gx, gy, gz) = (gx, -gz, gy) -> det = +1 (right-handed!)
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


def px_to_uv(x0: float, y0: float, x1: float, y1: float, size: float = 2048.0, pad: float = 0.0) -> tuple[float, float, float, float]:
    """Converts PIL/GDI+ top-left pixel rect (x0, y0, x1, y1) into Blender/glTF UV rect (u0, v0, u1, v1)."""
    return (
        (x0 + pad) / size,
        1.0 - (y1 - pad) / size,
        (x1 - pad) / size,
        1.0 - (y0 + pad) / size,
    )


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
                 coat_weight: float = 0.0, coat_roughness: float = 0.12) -> bpy.types.Material:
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
                   ior: float = 1.49, nrm_str: float = 0.35) -> bpy.types.Material:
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.72
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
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


def make_emissive_tex_mat(name: str, emit_path: str, strength: float = 2.4,
                          roughness: float = 0.16) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    t_em = nt.nodes.new("ShaderNodeTexImage")
    t_em.image = _load_packed(emit_path, "sRGB")
    nt.links.new(t_em.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_solid_mat(name: str, base_rgb: tuple[float, float, float],
                            emit_rgb: tuple[float, float, float], strength: float = 3.5) -> bpy.types.Material:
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
# BMESH HARD-SURFACE & CERAMIC SCULPTING PRIMITIVES (Godot Y-up Parameters)
# ===========================================================================
def _uv_layer(bm: bmesh.types.BMesh):
    return bm.loops.layers.uv.verify()


def map_box_uv(faces, uv_layer, uv_rect: tuple[float, float, float, float], pad: float = 0.02) -> None:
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
    """Adds a quad with exact UV alignment: p0=BL, p1=BR, p2=TR, p3=TL."""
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


def add_decal_plate_z(bm: bmesh.types.BMesh, w: float, h: float, thick: float,
                      back_mat: int, back_uv: tuple[float, float, float, float],
                      face_mat: int, face_uv: tuple[float, float, float, float],
                      xf: Matrix, bevel: float = 0.003) -> None:
    """Adds a beveled physical metal placard/screen housing facing local +Z with exact upright decal quad."""
    if thick > 0.0:
        add_box(bm, (w, h, thick), back_mat, back_uv, xf, bevel=bevel)
    zf = thick * 0.5 + 0.0012
    hw, hh = w * 0.485, h * 0.485
    add_quad_godot(
        bm,
        (-hw, -hh, zf), (+hw, -hh, zf), (+hw, +hh, zf), (-hw, +hh, zf),
        face_mat, face_uv, xf, smooth=False,
    )


def add_lathe_y(bm: bmesh.types.BMesh, profile_ry: list[tuple[float, float]], segs: int,
                mat_idx: int, uv_rect: tuple[float, float, float, float], xf: Matrix,
                smooth: bool = True, v_coords: list[float] | None = None,
                arc_deg: float = 360.0, start_deg: float = 0.0) -> list[bmesh.types.BMFace]:
    """Lathe profile_ry = [(radius, y_godot), ...] around Godot +Y axis (supports partial arc_deg too!)."""
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n_p = len(profile_ry)
    closed = abs(arc_deg - 360.0) < 1e-3

    if v_coords is None:
        ys = [p[1] for p in profile_ry]
        ymin, ymax = min(ys), max(ys)
        yr = max(ymax - ymin, 1e-5)
        v_coords = [(p[1] - ymin) / yr for p in profile_ry]

    n_ring = segs if closed else segs + 1
    rings = []
    for (r, y) in profile_ry:
        if r <= 1e-5:
            rings.append([bm.verts.new(xf @ gvec(0.0, y, 0.0))])
        else:
            ring = []
            for j in range(n_ring):
                th = math.radians(start_deg + (j / segs) * arc_deg)
                gx = r * math.cos(th)
                gz = r * math.sin(th)
                ring.append(bm.verts.new(xf @ gvec(gx, y, gz)))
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
                jn = (j + 1) % segs if closed else (j + 1)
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
                jn = (j + 1) % segs if closed else (j + 1)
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
                jn = (j + 1) % segs if closed else (j + 1)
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
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n = len(pts_g)
    r_list = [float(radii)] * n if isinstance(radii, (int, float)) else [float(r) for r in radii]
    bpts = [xf @ gvec(*p) if xf is not None else gvec(*p) for p in pts_g]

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


def add_frustum_box(bm: bmesh.types.BMesh,
                    w_bot: float, d_bot: float, w_top: float, d_top: float,
                    height: float, mat_idx: int, uv_rect: tuple[float, float, float, float],
                    xf: Matrix, cap_bot: bool = True, cap_top: bool = True) -> list[bmesh.types.BMFace]:
    """Tapered rectangular hood/hopper/canopy from y=0 to y=height in local Godot space."""
    uv = _uv_layer(bm)
    hb_w, hb_d = w_bot * 0.5, d_bot * 0.5
    ht_w, ht_d = w_top * 0.5, d_top * 0.5
    b_pts = [(-hb_w, 0.0, +hb_d), (+hb_w, 0.0, +hb_d), (+hb_w, 0.0, -hb_d), (-hb_w, 0.0, -hb_d)]
    t_pts = [(-ht_w, height, +ht_d), (+ht_w, height, +ht_d), (+ht_w, height, -ht_d), (-ht_w, height, -ht_d)]
    bv = [bm.verts.new(xf @ gvec(*p)) for p in b_pts]
    tv = [bm.verts.new(xf @ gvec(*p)) for p in t_pts]
    faces = []
    for i in range(4):
        inext = (i + 1) % 4
        f = bm.faces.new((bv[i], bv[inext], tv[inext], tv[i]))
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    if cap_bot:
        f = bm.faces.new((bv[3], bv[2], bv[1], bv[0]))
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    if cap_top:
        f = bm.faces.new((tv[0], tv[1], tv[2], tv[3]))
        f.material_index = mat_idx
        f.smooth = False
        faces.append(f)
    map_box_uv(faces, uv, uv_rect)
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


def finalize_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material],
                      parent: bpy.types.Object | None = None,
                      recalc_normals: bool = False) -> bpy.types.Object:
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.material_slot_remove_unused()
    return obj


def audit_and_export_glb(glb_path: str, root_name: str, max_tris: int,
                         target_dims: tuple[float, float, float]) -> dict:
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

    print("=" * 84)
    print(f"AUDIT: {os.path.basename(glb_path)} ({root_name})")
    for ns in node_stats:
        print(f"  {ns['name']:<34s} | {ns['tris']:5d} tris | mats={ns['materials']}")
    print(f"  TOTAL TRIS : {total_tris:,} / {max_tris:,}  |  TOTAL MATS: {len(used_mats)} / {MAX_MATS}")
    print(f"  GODOT AABB : min={aabb_min}  max={aabb_max}  size={size}  (target={list(target_dims)})")
    print("=" * 84)

    if total_tris > max_tris:
        raise RuntimeError(f"{glb_path}: tri count {total_tris} exceeds budget {max_tris}!")
    if len(used_mats) > MAX_MATS:
        raise RuntimeError(f"{glb_path}: material count {len(used_mats)} exceeds {MAX_MATS}!")
    if abs(aabb_min[1]) > 0.0015:
        raise RuntimeError(f"{glb_path}: y_min={aabb_min[1]} is NOT floor-flush 0.0000!")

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
        "tri_budget": max_tris,
        "material_count": len(used_mats),
        "materials": sorted(used_mats),
        "named_glass_subnodes": glass_nodes,
        "named_emissive_subnodes": emissive_nodes,
        "aabb_min_godot": aabb_min,
        "aabb_max_godot": aabb_max,
        "size_godot": size,
        "target_size_w_h_d": [target_dims[0], target_dims[2], target_dims[1]],
        "nodes": node_stats,
    }


# ===========================================================================
# 1. H1 NADYA 5-AXIS AEROSPACE CNC MACHINING CENTER (lab_h1_nadya_cnc_5axis.glb)
#    2.35 m W x 1.80 m D x 2.20 m H, y_min=0.0000, facing +Z front!
# ===========================================================================
def build_nadya_cnc_5axis(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_enc = make_pbr_mat("Mat_CNC_Enclosure_2K", tex["enc_alb"], tex["enc_orm"], tex["enc_nrm"], nrm_str=0.80, coat_weight=0.18)
    mat_met = make_pbr_mat("Mat_CNC_MachineryMetal_2K", tex["met_alb"], tex["met_orm"], tex["met_nrm"], nrm_str=0.92)
    mat_gl  = make_glass_mat("Mat_CNC_SafetyGlass", tex["gl_rgba"], tex["gl_orm"], tex["gl_nrm"], roughness=0.045, ior=1.49)
    mat_hmi = make_emissive_tex_mat("Mat_CNC_HMI_Emissive_2K", tex["hmi_emit"], strength=2.2, roughness=0.14)
    mats = [mat_enc, mat_met, mat_gl, mat_hmi]
    M_ENC, M_MET, M_GL, M_HMI = 0, 1, 2, 3

    # UV Rects
    UV_WHITE     = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_SLATE     = px_to_uv(1024, 0, 1536, 1024, pad=16)
    UV_YELLOW    = px_to_uv(1536, 0, 2048, 512, pad=16)
    UV_HAZARD    = px_to_uv(1536, 512, 2048, 1024, pad=10)
    UV_HEADER    = px_to_uv(12, 1036, 1012, 1268, pad=0)
    UV_CYRILLIC  = px_to_uv(16, 1292, 1008, 1524, pad=0)
    UV_SPECS     = px_to_uv(24, 1560, 1000, 2024, pad=0)
    UV_KEYPAD    = px_to_uv(1028, 1028, 2044, 2044, pad=0)

    UV_STAINLESS = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_GUNMETAL  = px_to_uv(1024, 0, 2048, 1024, pad=20)
    UV_TITANIUM  = px_to_uv(0, 1024, 1024, 2048, pad=20)
    UV_CHROME    = px_to_uv(1024, 1024, 1536, 1536, pad=16)
    UV_RED_ESTOP = px_to_uv(1536, 1024, 2048, 1536, pad=16)
    UV_RUBBER    = px_to_uv(1024, 1536, 1536, 2048, pad=16)
    UV_TIN_GOLD  = px_to_uv(1536, 1536, 2048, 2048, pad=16)

    UV_GLASS     = (0.0, 0.0, 1.0, 1.0)
    UV_GLASS_IN  = (0.08, 0.08, 0.92, 0.92)

    UV_HMI_SCR   = px_to_uv(12, 12, 1524, 1524, pad=0)
    UV_LED_WHT   = px_to_uv(1560, 24, 2024, 488, pad=0)
    UV_BCN_GRN   = px_to_uv(1560, 536, 2024, 1000, pad=0)
    UV_BCN_AMB   = px_to_uv(1560, 1048, 2024, 1512, pad=0)
    UV_BCN_RED   = px_to_uv(1560, 1560, 2024, 2024, pad=0)

    root = bpy.data.objects.new("NadyaCNC5Axis_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_main = bmesh.new()
    bm_glass = bmesh.new()
    bm_emit = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. HEAVY BASE PLINTH, LEVELING PADS, SAFETY-YELLOW BUMPER & CHIP AUGER TRAY
    #    X: [-1.175 .. +1.175] (2.35 m W), Z: [-0.90 .. +0.90] (1.80 m D), Y: [0.0000 .. 2.200]
    # -----------------------------------------------------------------------
    # 6 heavy vibration-damping bolted leveling pads (exact y_min = 0.0000!)
    for px in (-1.04, -0.06, +0.78):
        for pz in (-0.80, +0.74):
            add_cyl_y(bm_main, 0.062, 0.056, 0.022, 12, M_MET, UV_RUBBER, gmat_trs(px, 0.000, pz))
            add_cyl_y(bm_main, 0.044, 0.044, 0.024, 12, M_MET, UV_CHROME, gmat_trs(px, 0.022, pz))

    # Main heavy cast-steel base chassis bed (y = 0.042 .. 0.24)
    add_box(bm_main, (1.98, 0.20, 1.66), M_ENC, UV_SLATE, gmat_trs(-0.12, 0.142, -0.04), bevel=0.008)

    # Bold wrap-around Safety-Yellow base bumper (front & sides, y = 0.045 .. 0.185, z up to +0.86)
    add_box(bm_main, (1.96, 0.135, 0.085), M_ENC, UV_YELLOW, gmat_trs(-0.12, 0.112, +0.815), bevel=0.012)
    # Corner hazard chevron bumper caps
    for sx in (-1.08, +0.84):
        add_box(bm_main, (0.11, 0.138, 0.12), M_ENC, UV_HAZARD, gmat_trs(sx, 0.112, +0.805), bevel=0.008)
    # Side safety-yellow bumpers
    add_box(bm_main, (0.065, 0.135, 1.54), M_ENC, UV_YELLOW, gmat_trs(-1.12, 0.112, -0.03), bevel=0.010)
    add_box(bm_main, (0.065, 0.135, 1.54), M_ENC, UV_YELLOW, gmat_trs(+0.88, 0.112, -0.03), bevel=0.010)

    # Coolant Chip-Auger Tray & Slide-Out Stainless Swarf Trough (Lower front center-left, OPEN TOP showing helical auger!)
    # Recessed dark back wall BEHIND the auger trough (z = +0.55) so the 11-flight stainless auger screw & titanium chips are 100% visible!
    add_box(bm_main, (1.16, 0.28, 0.04), M_MET, UV_GUNMETAL, gmat_trs(-0.08, 0.34, +0.55), bevel=0.004)
    # Brushed stainless U-channel chip trough projecting forward to z = +0.885
    add_box(bm_main, (1.10, 0.024, 0.34), M_MET, UV_STAINLESS, gmat_trs(-0.08, 0.23, +0.715), bevel=0.003)
    add_box(bm_main, (1.10, 0.105, 0.022), M_MET, UV_STAINLESS, gmat_trs(-0.08, 0.278, +0.874), bevel=0.004)
    for sx in (-0.62, +0.46):
        add_box(bm_main, (0.022, 0.125, 0.34), M_MET, UV_STAINLESS, gmat_trs(sx, 0.285, +0.715), bevel=0.003)
    # Horizontal stainless steel helical chip-auger shaft + 11 angled screw flight blades (clearly visible above front lip!)
    add_cyl_y(bm_main, 0.024, 0.024, 1.04, 12, M_MET, UV_CHROME, gmat_trs(-0.60, 0.325, +0.73, 0.0, 0.0, -90.0))
    for i in range(11):
        ax = -0.54 + i * 0.092
        add_cyl_y(bm_main, 0.062, 0.062, 0.012, 14, M_MET, UV_CHROME, gmat_trs(ax, 0.325, +0.73, 0.0, 22.0, -90.0))
    # Glinting titanium swarf curls/chips piled along trough floor in front of auger
    for i in range(9):
        cx = -0.50 + i * 0.105
        cz = +0.80 + (0.025 if i % 2 == 0 else -0.020)
        add_box(bm_main, (0.064, 0.028, 0.044), M_MET, UV_TITANIUM, gmat_trs(cx, 0.262, cz, 12.0, i * 31.0, 9.0))
    # Front trough pull handle + yellow coolant shutoff valve on right of trough
    add_tube_path(bm_main, [(-0.24, 0.285, +0.878), (-0.24, 0.285, +0.892), (+0.08, 0.285, +0.892), (+0.08, 0.285, +0.878)],
                  0.008, 8, M_MET, UV_CHROME)
    add_cyl_y(bm_main, 0.022, 0.022, 0.08, 10, M_MET, UV_TIN_GOLD, gmat_trs(+0.54, 0.32, +0.78, 90.0, 0.0, 0.0))
    add_box(bm_main, (0.07, 0.014, 0.014), M_MET, UV_RED_ESTOP, gmat_trs(+0.57, 0.32, +0.865), bevel=0.002)

    # -----------------------------------------------------------------------
    # 2. MAIN ENCLOSED AEROSPACE SHEET-METAL CABINET (OPEN INTERIOR MACHINING BAY!)
    #    Cabinet spans X: [-1.14 .. +0.86], Z: [-0.90 .. +0.78], Y: [0.24 .. 2.08]
    # -----------------------------------------------------------------------
    # Rear heavy electrical & hydraulics cabinet monolith (z = -0.895 .. -0.44, y = 0.24 .. 2.08)
    add_box(bm_main, (1.96, 1.84, 0.45), M_ENC, UV_SLATE, gmat_trs(-0.12, 1.16, -0.668), bevel=0.012)
    # Rear cooling louver bank & vertical structural spine ribs on rear cabinet
    for ly in (0.62, 0.72, 0.82, 0.92, 1.48, 1.58, 1.68):
        add_box(bm_main, (0.64, 0.032, 0.020), M_MET, UV_GUNMETAL, gmat_trs(+0.38, ly, -0.888))

    # Lower front slate skirt under viewing window (y = 0.24 .. 0.82)
    # Left skirt panel (carries Cyrillic shop decal!)
    add_box(bm_main, (0.52, 0.58, 1.18), M_ENC, UV_SLATE, gmat_trs(-0.86, 0.53, +0.16), bevel=0.008)
    # Right skirt panel (x = +0.50 .. +0.86)
    add_box(bm_main, (0.38, 0.58, 1.18), M_ENC, UV_SLATE, gmat_trs(+0.67, 0.53, +0.16), bevel=0.008)
    # Center front sill bulkhead bridging over the chip auger trough (y = 0.44 .. 0.82, z = +0.62..+0.78)
    add_box(bm_main, (1.12, 0.38, 0.16), M_ENC, UV_SLATE, gmat_trs(-0.08, 0.63, +0.69), bevel=0.008)
    # Brushed stainless sloped splash floor inside lower bay (y = 0.46 .. 0.66)
    add_box(bm_main, (1.18, 0.04, 1.08), M_MET, UV_STAINLESS, gmat_trs(-0.06, 0.52, +0.08, 4.0, 0.0, 0.0))

    # Right full-height aerospace-white enclosure pillar & wall (x = +0.54 .. +0.86, y = 0.82 .. 2.08)
    add_box(bm_main, (0.32, 1.26, 1.24), M_ENC, UV_WHITE, gmat_trs(+0.70, 1.45, +0.16), bevel=0.012)
    # Subtle dark slate chamfer accent stripe along right pillar
    add_box(bm_main, (0.045, 1.16, 0.035), M_ENC, UV_SLATE, gmat_trs(+0.56, 1.44, +0.775))

    # Left ATC Turret Housing (x = -1.175 .. -0.62, y = 0.82 .. 2.08) — sculpted angled bay exposing 16-pocket carousel!
    # Rear half of left housing (solid slate/white shell)
    add_box(bm_main, (0.54, 1.26, 0.72), M_ENC, UV_WHITE, gmat_trs(-0.90, 1.45, -0.10), bevel=0.012)
    # Top & bottom cheeks of left ATC viewing alcove (z = +0.26 .. +0.76)
    add_box(bm_main, (0.54, 0.14, 0.52), M_ENC, UV_WHITE, gmat_trs(-0.90, 2.01, +0.50), bevel=0.010)
    add_box(bm_main, (0.54, 0.12, 0.52), M_ENC, UV_SLATE, gmat_trs(-0.90, 0.86, +0.50), bevel=0.008)
    # Far-left vertical frame post of ATC alcove (x = -1.16)
    add_box(bm_main, (0.055, 1.08, 0.08), M_ENC, UV_SLATE, gmat_trs(-1.145, 1.44, +0.72), bevel=0.006)
    # Dark anodized divider mullion between ATC carousel and main 5-axis bay (x = -0.62)
    add_box(bm_main, (0.065, 1.06, 0.10), M_ENC, UV_SLATE, gmat_trs(-0.62, 1.44, +0.71), bevel=0.006)

    # Top Aerospace-White Roof Shroud & Header Fascia (y = 1.80 .. 2.08, x = -1.16 .. +0.86)
    add_box(bm_main, (2.02, 0.28, 1.66), M_ENC, UV_WHITE, gmat_trs(-0.15, 1.94, -0.05), bevel=0.014)
    # Recessed dark-slate header bezel framing the MERIDIAN FAB-01 banner (z = +0.785)
    add_decal_plate_z(
        bm_main, 1.38, 0.25, 0.028,
        M_ENC, UV_SLATE, M_ENC, UV_HEADER,
        gmat_trs(-0.08, 1.94, +0.785), bevel=0.005
    )

    # Crisp Cyrillic Shop Decal ("НАДЯ · ЦЕХ-1 // ОСТОРОЖНО") mounted cleanly on lower front-left apron!
    add_decal_plate_z(
        bm_main, 0.72, 0.175, 0.016,
        M_ENC, UV_SLATE, M_ENC, UV_CYRILLIC,
        gmat_trs(-0.74, 0.63, +0.778), bevel=0.003
    )

    # Safety & ATC Specs Placard on right lower skirt apron (x = +0.69, y = 0.56, z = +0.758)
    add_decal_plate_z(
        bm_main, 0.30, 0.155, 0.012,
        M_ENC, UV_SLATE, M_ENC, UV_SPECS,
        gmat_trs(+0.69, 0.57, +0.758), bevel=0.002
    )

    # Top Utility Crown: Mist-Collector Exhaust Hood + Cable Conduit + 3-Tier Signal Stack Tower (max y = 2.200!)
    add_box(bm_main, (0.64, 0.10, 0.52), M_ENC, UV_SLATE, gmat_trs(-0.52, 2.13, -0.24), bevel=0.008)
    add_cyl_y(bm_main, 0.10, 0.10, 0.11, 14, M_MET, UV_STAINLESS, gmat_trs(-0.52, 2.08, -0.24))
    add_box(bm_main, (0.58, 0.08, 0.44), M_MET, UV_GUNMETAL, gmat_trs(+0.32, 2.12, -0.30), bevel=0.006)
    # Signal Stack Tower on front-right roof corner (x = +0.74, z = +0.58, y = 2.08 .. 2.200!)
    add_cyl_y(bm_main, 0.036, 0.032, 0.030, 12, M_MET, UV_GUNMETAL, gmat_trs(+0.74, 2.080, +0.58))
    add_cyl_y(bm_emit, 0.028, 0.028, 0.028, 12, M_HMI, UV_BCN_GRN,   gmat_trs(+0.74, 2.110, +0.58))
    add_cyl_y(bm_emit, 0.028, 0.028, 0.028, 12, M_HMI, UV_BCN_AMB,   gmat_trs(+0.74, 2.138, +0.58))
    add_cyl_y(bm_emit, 0.028, 0.028, 0.024, 12, M_HMI, UV_BCN_RED,   gmat_trs(+0.74, 2.166, +0.58))
    add_cyl_y(bm_main, 0.030, 0.026, 0.010, 12, M_MET, UV_GUNMETAL,  gmat_trs(+0.74, 2.190, +0.58))

    # -----------------------------------------------------------------------
    # 3. INTERIOR STAINLESS MACHINING BAY, 5-AXIS TRUNNION, TITANIUM BRACKET & SPINDLE
    #    Fully visible through large front CNC_SafetyGlass sliding door!
    # -----------------------------------------------------------------------
    # Brushed stainless interior bay liner walls (back, left, right, angled chip-chute flanks)
    add_box(bm_main, (1.16, 1.32, 0.03), M_MET, UV_STAINLESS, gmat_trs(-0.04, 1.18, -0.43))
    add_box(bm_main, (0.03, 1.28, 1.12), M_MET, UV_STAINLESS, gmat_trs(-0.58, 1.18, +0.12))
    add_box(bm_main, (0.03, 1.28, 1.12), M_MET, UV_STAINLESS, gmat_trs(+0.53, 1.18, +0.12))
    add_box(bm_main, (1.14, 0.03, 1.10), M_MET, UV_STAINLESS, gmat_trs(-0.04, 1.79, +0.12))
    # Dual overhead crisp 5000K interior bay LED light bars (illuminating trunnion & workpiece!)
    for lz in (-0.12, +0.44):
        add_box(bm_main, (0.86, 0.024, 0.056), M_MET, UV_GUNMETAL, gmat_trs(-0.04, 1.768, lz), bevel=0.003)
        add_box(bm_emit, (0.80, 0.012, 0.036), M_HMI, UV_LED_WHT,  gmat_trs(-0.04, 1.752, lz))

    # Twin Vertical Precision Linear Guideways & Black Corrugated Way Covers on back wall
    for rx in (-0.28, +0.20):
        add_box(bm_main, (0.032, 1.14, 0.032), M_MET, UV_CHROME, gmat_trs(rx, 1.22, -0.39))
    for wy in range(7):
        add_box(bm_main, (0.42, 0.045, 0.035), M_MET, UV_RUBBER, gmat_trs(-0.04, 0.72 + wy * 0.068, -0.405))

    # --- 5-AXIS TILTING TRUNNION ROTARY TABLE (A-Axis Cradle + C-Axis Rotary Platter) ---
    # Heavy cast-iron pedestal bed & twin trunnion pillow-block towers (x = -0.42 and x = +0.34)
    add_box(bm_main, (0.88, 0.14, 0.56), M_MET, UV_GUNMETAL, gmat_trs(-0.04, 0.62, +0.06), bevel=0.008)
    for tx in (-0.42, +0.34):
        add_box(bm_main, (0.12, 0.34, 0.24), M_MET, UV_GUNMETAL, gmat_trs(tx, 0.84, +0.06), bevel=0.008)
        # Rotary A-axis servo housing flange & trunnion shaft
        add_cyl_y(bm_main, 0.088, 0.088, 0.06, 16, M_MET, UV_GUNMETAL, gmat_trs(tx - (0.06 if tx < 0 else 0.0), 0.94, +0.06, 0.0, 0.0, -90.0))
        add_cyl_y(bm_main, 0.052, 0.052, 0.08, 14, M_MET, UV_CHROME,   gmat_trs(tx - 0.04, 0.94, +0.06, 0.0, 0.0, -90.0))

    # A-Axis Tilting U-Cradle pitched +24° toward viewer (+Z) so workpiece & milled pockets shine clearly!
    xf_trun = gmat_trs(-0.04, 0.94, +0.06, +24.0, 0.0, 0.0)
    # Cradle side arms + horizontal bridge slab
    for cx in (-0.31, +0.31):
        add_box(bm_main, (0.065, 0.18, 0.20), M_MET, UV_GUNMETAL, xf_trun @ gmat_trs(cx, -0.05, 0.0), bevel=0.006)
    add_box(bm_main, (0.68, 0.075, 0.44), M_MET, UV_GUNMETAL, xf_trun @ gmat_trs(0.0, -0.11, 0.0), bevel=0.008)

    # C-Axis Precision Circular Rotary T-Slot Platter (r = 0.21 m)
    add_cyl_y(bm_main, 0.215, 0.215, 0.048, 24, M_MET, UV_GUNMETAL, xf_trun @ gmat_trs(0.0, -0.072, 0.0))
    add_cyl_y(bm_main, 0.202, 0.202, 0.018, 24, M_MET, UV_CHROME,   xf_trun @ gmat_trs(0.0, -0.024, 0.0))
    # Radial machined T-slot grooves across platter top
    for ang in (0.0, 45.0, 90.0, 135.0):
        add_box(bm_main, (0.37, 0.006, 0.012), M_MET, UV_GUNMETAL, xf_trun @ gmat_trs(0.0, -0.005, 0.0, 0.0, ang, 0.0))

    # Zero-Point Riser Fixture + 4 Heavy Anodized Toe Clamps
    add_box(bm_main, (0.28, 0.036, 0.16), M_MET, UV_GUNMETAL, xf_trun @ gmat_trs(0.0, +0.012, 0.0), bevel=0.004)
    for sx in (-0.15, +0.15):
        for sz in (-0.075, +0.075):
            add_box(bm_main, (0.048, 0.022, 0.028), M_MET, UV_TIN_GOLD, xf_trun @ gmat_trs(sx, +0.042, sz), bevel=0.002)
            add_cyl_y(bm_main, 0.007, 0.007, 0.040, 8, M_MET, UV_CHROME, xf_trun @ gmat_trs(sx * 1.06, +0.015, sz))

    # HALF-MACHINED TITANIUM LED RACK BRACKET (Aerospace Ti-6Al-4V sculpted billet with milled ribs & lightning pockets!)
    xf_part = xf_trun @ gmat_trs(0.0, +0.032, 0.0, 0.0, 12.0, 0.0)
    # Base aerospace flange web
    add_box(bm_main, (0.31, 0.020, 0.155), M_MET, UV_TITANIUM, xf_part @ gmat_trs(0.0, 0.010, 0.0), bevel=0.003)
    # Outer perimeter milled walls (creating 3 dramatic deep isogrid lightning pockets!)
    add_box(bm_main, (0.31, 0.056, 0.018), M_MET, UV_TITANIUM, xf_part @ gmat_trs(0.0, 0.044, +0.068), bevel=0.002)
    add_box(bm_main, (0.31, 0.056, 0.018), M_MET, UV_TITANIUM, xf_part @ gmat_trs(0.0, 0.044, -0.068), bevel=0.002)
    for rx in (-0.146, -0.046, +0.046, +0.146):
        add_box(bm_main, (0.018, 0.056, 0.145), M_MET, UV_TITANIUM, xf_part @ gmat_trs(rx, 0.044, 0.0), bevel=0.002)
    # Half-machined stepped roughing block remaining in the right pocket (shows live in-progress milling!)
    add_box(bm_main, (0.072, 0.036, 0.108), M_MET, UV_TITANIUM, xf_part @ gmat_trs(+0.096, 0.038, 0.0), bevel=0.002)
    # Machined aerospace mounting clevis bosses at ends
    for bx in (-0.125, +0.125):
        add_cyl_y(bm_main, 0.022, 0.022, 0.022, 12, M_MET, UV_TITANIUM, xf_part @ gmat_trs(bx, 0.070, +0.058))

    # --- OVERHEAD 24,000 RPM DIRECT-DRIVE 5-AXIS SPINDLE HEAD ---
    # Z-axis ram saddle extending forward from back linear guideways
    add_box(bm_main, (0.34, 0.36, 0.44), M_MET, UV_GUNMETAL, gmat_trs(-0.04, 1.56, -0.14), bevel=0.010)
    # Heavy stepped cylindrical spindle cartridge descending straight toward the titanium bracket!
    add_cyl_y(bm_main, 0.102, 0.108, 0.24, 18, M_MET, UV_GUNMETAL,  gmat_trs(-0.04, 1.32, +0.06))
    add_cyl_y(bm_main, 0.088, 0.094, 0.08, 18, M_MET, UV_STAINLESS, gmat_trs(-0.04, 1.24, +0.06))
    # Coolant manifold ring + 4 angled bronze/chrome spray nozzles aimed at cutting zone
    add_cyl_y(bm_main, 0.094, 0.094, 0.022, 18, M_MET, UV_GUNMETAL, gmat_trs(-0.04, 1.23, +0.06))
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        nx0, nz0 = -0.04 + 0.085 * math.cos(ang), +0.06 + 0.085 * math.sin(ang)
        nx1, nz1 = -0.04 + 0.026 * math.cos(ang), +0.06 + 0.026 * math.sin(ang)
        add_tube_path(bm_main, [(nx0, 1.23, nz0), (nx0 * 0.65 + nx1 * 0.35, 1.17, nz0 * 0.65 + nz1 * 0.35), (nx1, 1.12, nz1)],
                      0.0065, 6, M_MET, UV_TIN_GOLD)
    # HSK-63A tapered tool holder + TiN-gold carbide endmill poised right above the titanium pocket!
    add_cyl_y(bm_main, 0.030, 0.042, 0.068, 14, M_MET, UV_CHROME,   gmat_trs(-0.04, 1.172, +0.06))
    add_cyl_y(bm_main, 0.015, 0.022, 0.032, 12, M_MET, UV_GUNMETAL, gmat_trs(-0.04, 1.140, +0.06))
    add_cyl_y(bm_main, 0.009, 0.009, 0.072, 10, M_MET, UV_TIN_GOLD, gmat_trs(-0.04, 1.068, +0.06))

    # -----------------------------------------------------------------------
    # 4. VISIBLE 16-POCKET SIDE TOOL-CHANGER CAROUSEL (Left Bay x = -0.88, y = 1.42, z = +0.48)
    #    Angled toward front +Z so ALL 16 HSK tool pockets & gold TiN cutters shine through ATC glass!
    # -----------------------------------------------------------------------
    xf_atc = gmat_trs(-0.88, 1.42, +0.46, 0.0, -10.0, 0.0)
    # Rear drive hub + spoked circular carousel wheel (radius 0.22 m, facing +Z in xf_atc!)
    add_cyl_y(bm_main, 0.085, 0.085, 0.14, 14, M_MET, UV_GUNMETAL, xf_atc @ gmat_trs(0.0, 0.0, -0.08, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.215, 0.215, 0.032, 16, M_MET, UV_GUNMETAL, xf_atc @ gmat_trs(0.0, 0.0, -0.02, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.115, 0.115, 0.044, 16, M_ENC, UV_YELLOW,   xf_atc @ gmat_trs(0.0, 0.0, -0.01, 90.0, 0.0, 0.0))
    # 16 Distinct HSK Tool Pockets + Varied Cutters (Endmills, Face Mills, Drills, Boring Bars)!
    for p_i in range(16):
        ang = (p_i / 16.0) * math.tau
        px = 0.195 * math.cos(ang)
        py = 0.195 * math.sin(ang)
        # Pocket gripping fork
        add_cyl_y(bm_main, 0.019, 0.019, 0.048, 8, M_MET, UV_GUNMETAL, xf_atc @ gmat_trs(px, py, +0.005, 90.0, 0.0, 0.0))
        # Chrome HSK-63A tool holder flange
        add_cyl_y(bm_main, 0.016, 0.018, 0.036, 8, M_MET, UV_CHROME,   xf_atc @ gmat_trs(px, py, +0.050, 90.0, 0.0, 0.0))
        # Varied cutter tip (alternating face-mill disk, long drill, gold TiN endmill!)
        if p_i % 4 == 0:
            add_cyl_y(bm_main, 0.022, 0.022, 0.022, 8, M_MET, UV_TIN_GOLD, xf_atc @ gmat_trs(px, py, +0.086, 90.0, 0.0, 0.0))
        elif p_i % 2 == 0:
            add_cyl_y(bm_main, 0.006, 0.006, 0.055, 6, M_MET, UV_TIN_GOLD, xf_atc @ gmat_trs(px, py, +0.086, 90.0, 0.0, 0.0))
        else:
            add_cyl_y(bm_main, 0.004, 0.004, 0.068, 6, M_MET, UV_CHROME,   xf_atc @ gmat_trs(px, py, +0.086, 90.0, 0.0, 0.0))

    # Clear polycarbonate ATC inspection window on front of left turret (separate subnode CNC_SafetyGlass!)
    add_quad_godot(
        bm_glass,
        (-1.115, 0.92, +0.72), (-0.655, 0.92, +0.72), (-0.655, 1.94, +0.72), (-1.115, 1.94, +0.72),
        M_GL, UV_GLASS_IN, Matrix.Identity(4),
    )

    # -----------------------------------------------------------------------
    # 5. LARGE SLIDING FRONT SAFETY-GLASS VIEWING DOOR (Subnode: CNC_SafetyGlass!)
    # -----------------------------------------------------------------------
    # Brushed stainless overhead & lower sliding door glide tracks
    add_box(bm_main, (1.28, 0.026, 0.032), M_MET, UV_CHROME, gmat_trs(-0.04, 1.795, +0.745))
    add_box(bm_main, (1.28, 0.024, 0.032), M_MET, UV_CHROME, gmat_trs(-0.04, 0.818, +0.745))
    # Heavy perimeter sliding door frame (x = -0.60 .. +0.52, y = 0.83 .. 1.78, z = +0.75)
    add_box(bm_main, (1.14, 0.055, 0.048), M_ENC, UV_SLATE, gmat_trs(-0.04, 1.76, +0.75), bevel=0.005)
    add_box(bm_main, (1.14, 0.055, 0.048), M_ENC, UV_SLATE, gmat_trs(-0.04, 0.85, +0.75), bevel=0.005)
    add_box(bm_main, (0.062, 0.96, 0.048), M_ENC, UV_SLATE, gmat_trs(-0.58, 1.305, +0.75), bevel=0.005)
    add_box(bm_main, (0.072, 0.96, 0.048), M_ENC, UV_SLATE, gmat_trs(+0.50, 1.305, +0.75), bevel=0.005)
    # Yellow safety grip accent strip + tubular vertical aluminum door handle on right stile
    add_box(bm_main, (0.016, 0.72, 0.052), M_ENC, UV_YELLOW, gmat_trs(+0.522, 1.305, +0.752))
    add_tube_path(bm_main, [(+0.495, 1.08, +0.774), (+0.495, 1.08, +0.835), (+0.495, 1.50, +0.835), (+0.495, 1.50, +0.774)],
                  0.012, 8, M_MET, UV_CHROME)

    # Large crystal-clear sliding front safety-glass viewing pane (CNC_SafetyGlass, cast_shadow=OFF!)
    add_quad_godot(
        bm_glass,
        (-0.552, 0.875, +0.752), (+0.466, 0.875, +0.752), (+0.466, 1.735, +0.752), (-0.552, 1.735, +0.752),
        M_GL, UV_GLASS, Matrix.Identity(4),
    )

    # -----------------------------------------------------------------------
    # 6. ARTICULATED RIGHT-SIDE CNC CONTROL PENDANT ARM (+X side: x = +0.86 .. +1.175)
    #    With Backlit G-Code Screen, Keypad, Red E-Stop Mushroom, & Chrome Rotary MPG Handwheel!
    # -----------------------------------------------------------------------
    # Heavy bolted pivot turret on right front pillar (x = +0.86, y = 1.62, z = +0.58)
    add_box(bm_main, (0.06, 0.14, 0.14), M_MET, UV_GUNMETAL, gmat_trs(+0.86, 1.62, +0.58), bevel=0.005)
    add_cyl_y(bm_main, 0.036, 0.036, 0.12, 12, M_MET, UV_CHROME, gmat_trs(+0.92, 1.56, +0.58))
    # Articulated tubular swing arm sweeping out to the pendant console
    arm_pts = [
        (+0.88, 1.62, +0.58),
        (+0.96, 1.62, +0.62),
        (+1.01, 1.60, +0.66),
        (+1.01, 1.48, +0.66),
    ]
    add_tube_path(bm_main, arm_pts, 0.026, 10, M_MET, UV_GUNMETAL)
    # Knuckle pivot hinge joint at console top
    add_cyl_y(bm_main, 0.034, 0.034, 0.07, 12, M_MET, UV_GUNMETAL, gmat_trs(+1.01, 1.46, +0.66))

    # Contoured CNC Control Pendant Console (angled -20° toward operator standing in front!)
    # Check X extent: center at x=+0.978, width 0.36 -> max x = +1.170 <= +1.175 (2.35 m exact!)
    xf_pend = gmat_trs(+0.978, 1.26, +0.735, 0.0, -18.0, 0.0)
    # Main console chassis shell (0.36 W x 0.56 H x 0.10 D)
    add_box(bm_main, (0.36, 0.56, 0.095), M_ENC, UV_SLATE, xf_pend, bevel=0.010)
    # High-vis yellow protective side bumper rails on pendant
    for sx in (-0.184, +0.184):
        add_box(bm_main, (0.018, 0.50, 0.078), M_ENC, UV_YELLOW, xf_pend @ gmat_trs(sx, 0.0, 0.005), bevel=0.004)

    # Upper Backlit 15" G-Code Toolpath & 5-Axis DRO Screen (on bm_emit -> CNC_HMI_Emissive!)
    add_box(bm_main, (0.325, 0.285, 0.016), M_MET, UV_GUNMETAL, xf_pend @ gmat_trs(0.0, +0.125, +0.048), bevel=0.003)
    add_quad_godot(
        bm_emit,
        (-0.152, -0.008, +0.058), (+0.152, -0.008, +0.058),
        (+0.152, +0.258, +0.058), (-0.152, +0.258, +0.058),
        M_HMI, UV_HMI_SCR, xf_pend,
    )

    # Middle CNC Operator Keypad & Override Dial Panel
    add_quad_godot(
        bm_main,
        (-0.155, -0.258, +0.050), (+0.155, -0.258, +0.050),
        (+0.155, -0.028, +0.050), (-0.155, -0.028, +0.050),
        M_ENC, UV_KEYPAD, xf_pend,
    )
    # Physical 3D Feed/Rapid/Spindle Rotary Override Knobs protruding from bottom keypad row!
    for kx in (-0.092, 0.0, +0.092):
        add_cyl_y(bm_main, 0.015, 0.013, 0.020, 10, M_MET, UV_GUNMETAL, xf_pend @ gmat_trs(kx, -0.228, +0.050, 90.0, 0.0, 0.0))
        add_cyl_y(bm_main, 0.008, 0.008, 0.004, 8,  M_ENC, UV_YELLOW,   xf_pend @ gmat_trs(kx, -0.228, +0.070, 90.0, 0.0, 0.0))

    # Lower Ergonomic Tilted Apron carrying Emergency-Stop Red Mushroom Button + Chrome Rotary Jog MPG Handwheel!
    xf_apron = xf_pend @ gmat_trs(0.0, -0.325, +0.045, -34.0, 0.0, 0.0)
    add_box(bm_main, (0.355, 0.135, 0.065), M_ENC, UV_SLATE, xf_apron, bevel=0.008)

    # RED EMERGENCY-STOP MUSHROOM BUTTON on yellow safety shroud collar (left of apron)
    add_cyl_y(bm_main, 0.032, 0.030, 0.014, 14, M_ENC, UV_YELLOW,    xf_apron @ gmat_trs(-0.095, 0.0, +0.032, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.012, 0.012, 0.018, 10, M_MET, UV_CHROME,    xf_apron @ gmat_trs(-0.095, 0.0, +0.044, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.026, 0.024, 0.018, 16, M_MET, UV_RED_ESTOP, xf_apron @ gmat_trs(-0.095, 0.0, +0.058, 90.0, 0.0, 0.0))

    # CHROME ROTARY JOG MPG HANDWHEEL with offset finger crank knob (right of apron!)
    add_cyl_y(bm_main, 0.046, 0.046, 0.012, 18, M_MET, UV_GUNMETAL,  xf_apron @ gmat_trs(+0.075, 0.0, +0.032, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.040, 0.042, 0.016, 18, M_MET, UV_CHROME,    xf_apron @ gmat_trs(+0.075, 0.0, +0.044, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.014, 0.014, 0.008, 12, M_MET, UV_GUNMETAL,  xf_apron @ gmat_trs(+0.075, 0.0, +0.060, 90.0, 0.0, 0.0))
    # Offset finger crank handle on MPG wheel rim
    add_cyl_y(bm_main, 0.007, 0.009, 0.026, 10, M_MET, UV_GUNMETAL,  xf_apron @ gmat_trs(+0.102, +0.012, +0.058, 90.0, 0.0, 0.0))

    # Stainless tubular grab bar underneath pendant console
    add_tube_path(bm_main, [(-0.15, -0.37, +0.02), (-0.15, -0.41, +0.06), (+0.15, -0.41, +0.06), (+0.15, -0.37, +0.02)],
                  0.009, 8, M_MET, UV_CHROME, xf=xf_pend)

    finalize_mesh_obj("CNC_Enclosure_And_Machinery", bm_main, mats, parent=root)
    finalize_mesh_obj("CNC_SafetyGlass", bm_glass, mats, parent=root)
    finalize_mesh_obj("CNC_HMI_Emissive", bm_emit, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h1_nadya_cnc_5axis.glb")
    return audit_and_export_glb(out_glb, "NadyaCNC5Axis_Root", max_tris=14000, target_dims=(2.35, 1.80, 2.20))


# ===========================================================================
# 2. H1 SHOP DRILL PRESS & DUAL-WHEEL PEDESTAL GRINDER (lab_h1_shop_grinder_drill.glb)
#    1.55 m W x 0.70 m D x 1.75 m H, y_min=0.0000, facing +Z front!
# ===========================================================================
def build_shop_grinder_drill(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_pnt = make_pbr_mat("Mat_Shop_CastIronPaint_2K", tex["paint_alb"], tex["paint_orm"], tex["paint_nrm"], nrm_str=0.88, coat_weight=0.14)
    mat_met = make_pbr_mat("Mat_Shop_SteelAndStone_2K", tex["met_alb"], tex["met_orm"], tex["met_nrm"], nrm_str=0.95)
    mat_gl  = make_glass_mat("Mat_Grinder_SparkGlass", tex["gl_rgba"], tex["gl_orm"], tex["gl_nrm"], roughness=0.05, ior=1.49)
    mats = [mat_pnt, mat_met, mat_gl]
    M_PNT, M_MET, M_GL = 0, 1, 2

    UV_ENAMEL      = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_MAT         = px_to_uv(1024, 0, 2048, 1024, pad=6)
    UV_DRILL_PLATE = px_to_uv(24, 1044, 1000, 1516, pad=0)
    UV_GRIND_PLATE = px_to_uv(1048, 1044, 2024, 1516, pad=0)
    UV_RED         = px_to_uv(0, 1536, 1024, 2048, pad=20)
    UV_GREEN       = px_to_uv(1024, 1536, 1536, 2048, pad=16)
    UV_DARK_IRON   = px_to_uv(1536, 1536, 2048, 2048, pad=16)

    UV_CHROME      = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_MACH_IRON   = px_to_uv(1024, 0, 2048, 1024, pad=20)
    UV_COARSE_WHL  = px_to_uv(0, 1024, 1024, 2048, pad=20)
    UV_FINE_WHL    = px_to_uv(1024, 1024, 1536, 2048, pad=16)
    UV_WATER       = px_to_uv(1536, 1024, 2048, 2048, pad=16)
    UV_GLASS       = (0.0, 0.0, 1.0, 1.0)

    root = bpy.data.objects.new("ShopGrinderDrill_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_main = bmesh.new()
    bm_glass = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. SHARED BOLTED ANTI-VIBRATION FLOOR MAT (1.55 W x 0.70 D, exact y_min = 0.0000!)
    # -----------------------------------------------------------------------
    add_box(bm_main, (1.550, 0.020, 0.700), M_PNT, UV_MAT, gmat_trs(0.0, 0.010, 0.0), bevel=0.005)
    # 6 bolted stainless anchor hold-down washer plates along perimeter
    for bx in (-0.72, 0.0, +0.72):
        for bz in (-0.30, +0.30):
            add_cyl_y(bm_main, 0.018, 0.016, 0.008, 8, M_MET, UV_CHROME, gmat_trs(bx, 0.019, bz))

    # -----------------------------------------------------------------------
    # 2. LEFT: FLOOR-STANDING RADIAL / COLUMN DRILL PRESS (x = -0.38, y = 0.02 .. 1.745 m!)
    # -----------------------------------------------------------------------
    dx = -0.38
    # Heavy flared cast-iron T-slot floor base (y = 0.020 .. 0.088)
    add_box(bm_main, (0.38, 0.058, 0.56), M_PNT, UV_ENAMEL, gmat_trs(dx, 0.049, +0.02), bevel=0.008)
    # Machined base T-slot deck + 2 T-slot grooves + 4 anchor hex bolts
    add_box(bm_main, (0.28, 0.012, 0.30), M_MET, UV_MACH_IRON, gmat_trs(dx, 0.082, +0.11), bevel=0.002)
    for tx in (-0.075, +0.075):
        add_box(bm_main, (0.014, 0.006, 0.28), M_PNT, UV_DARK_IRON, gmat_trs(dx + tx, 0.087, +0.11))
    for bx in (-0.15, +0.15):
        for bz in (-0.21, +0.25):
            add_cyl_y(bm_main, 0.014, 0.014, 0.018, 6, M_MET, UV_CHROME, gmat_trs(dx + bx, 0.076, bz))

    # Cast flanged column mounting collar + solid 88mm turned steel column (y = 0.08 .. 1.56)
    col_z = -0.14
    add_cyl_y(bm_main, 0.092, 0.068, 0.068, 16, M_PNT, UV_ENAMEL, gmat_trs(dx, 0.078, col_z))
    add_cyl_y(bm_main, 0.044, 0.044, 1.44, 18, M_MET, UV_CHROME, gmat_trs(dx, 0.140, col_z))
    # Rear vertical toothed steel elevation rack running along column
    add_box(bm_main, (0.018, 1.05, 0.022), M_MET, UV_MACH_IRON, gmat_trs(dx, 0.72, col_z - 0.046))

    # --- TILTING T-SLOT WORKTABLE + ELEVATION CRANK + MACHINIST DRILL VISE (y = 0.92) ---
    # Cast-iron column collar sleeve + locking lever + elevation crank handle on left
    add_cyl_y(bm_main, 0.064, 0.062, 0.13, 14, M_PNT, UV_ENAMEL, gmat_trs(dx, 0.84, col_z))
    add_box(bm_main, (0.085, 0.072, 0.24), M_PNT, UV_ENAMEL, gmat_trs(dx, 0.90, col_z + 0.11), bevel=0.006)
    # Elevation crank gear box & foldable crank handle on left side
    add_box(bm_main, (0.045, 0.065, 0.055), M_PNT, UV_ENAMEL, gmat_trs(dx - 0.075, 0.89, col_z - 0.01), bevel=0.004)
    add_tube_path(bm_main, [(dx - 0.095, 0.89, col_z - 0.01), (dx - 0.145, 0.89, col_z - 0.01),
                            (dx - 0.145, 0.80, col_z + 0.03), (dx - 0.185, 0.80, col_z + 0.03)],
                  0.0085, 8, M_MET, UV_CHROME)
    # Tilting trunnion knuckle + heavy cast worktable (0.34 x 0.34 m at y = 0.955, center z = +0.06)
    tbl_z = +0.06
    add_cyl_y(bm_main, 0.046, 0.046, 0.09, 12, M_PNT, UV_ENAMEL, gmat_trs(dx, 0.91, tbl_z - 0.06, 0.0, 0.0, -90.0))
    add_box(bm_main, (0.34, 0.034, 0.34), M_PNT, UV_ENAMEL, gmat_trs(dx, 0.946, tbl_z), bevel=0.006)
    add_box(bm_main, (0.31, 0.012, 0.31), M_MET, UV_MACH_IRON, gmat_trs(dx, 0.966, tbl_z), bevel=0.002)
    # Diagonal milled T-slots across worktable surface
    for ang in (-45.0, +45.0):
        add_box(bm_main, (0.36, 0.005, 0.012), M_PNT, UV_DARK_IRON, gmat_trs(dx, 0.971, tbl_z, 0.0, ang, 0.0))

    # Heavy Machinist Drill Press Vise clamped on worktable + aluminum test workpiece!
    add_box(bm_main, (0.145, 0.022, 0.185), M_PNT, UV_ENAMEL, gmat_trs(dx, 0.984, tbl_z + 0.01), bevel=0.004)
    # Fixed rear jaw & sliding front jaw
    add_box(bm_main, (0.130, 0.042, 0.028), M_MET, UV_MACH_IRON, gmat_trs(dx, 1.012, tbl_z - 0.048), bevel=0.002)
    add_box(bm_main, (0.130, 0.042, 0.026), M_MET, UV_MACH_IRON, gmat_trs(dx, 1.012, tbl_z + 0.026), bevel=0.002)
    # Clamped aluminum billet bar inside vise jaws
    add_box(bm_main, (0.155, 0.026, 0.046), M_MET, UV_CHROME, gmat_trs(dx, 1.016, tbl_z - 0.011), bevel=0.002)
    # Vise leadscrew + sliding T-bar handle projecting toward +Z
    add_cyl_y(bm_main, 0.009, 0.009, 0.10, 8, M_MET, UV_CHROME, gmat_trs(dx, 1.006, tbl_z + 0.036, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.014, 0.014, 0.022, 10, M_MET, UV_MACH_IRON, gmat_trs(dx, 1.006, tbl_z + 0.130, 90.0, 0.0, 0.0))
    add_cyl_y(bm_main, 0.005, 0.005, 0.12, 8, M_MET, UV_CHROME, gmat_trs(dx - 0.06, 1.006, tbl_z + 0.140, 0.0, 0.0, -90.0))

    # --- UPPER CAST-IRON DRILL HEAD, V-BELT PULLEY HOUSING & MOTOR (y = 1.38 .. 1.748 m!) ---
    # Main head casting linking column to front spindle nose
    add_box(bm_main, (0.185, 0.19, 0.42), M_PNT, UV_ENAMEL, gmat_trs(dx, 1.49, -0.02), bevel=0.012)
    # Upper contoured sheet-metal V-belt pulley shroud (classic twin-dome top!)
    add_box(bm_main, (0.205, 0.145, 0.48), M_PNT, UV_ENAMEL, gmat_trs(dx, 1.665, -0.06), bevel=0.016)
    add_cyl_y(bm_main, 0.108, 0.102, 0.152, 16, M_PNT, UV_ENAMEL, gmat_trs(dx, 1.592, +0.08))
    add_cyl_y(bm_main, 0.104, 0.098, 0.152, 16, M_PNT, UV_ENAMEL, gmat_trs(dx, 1.592, -0.22))
    # Front GDI+ Nameplate & 16-Speed Pulley Chart ("MERIDIAN DRILL-02") on front of belt housing!
    add_decal_plate_z(
        bm_main, 0.195, 0.105, 0.010,
        M_PNT, UV_DARK_IRON, M_PNT, UV_DRILL_PLATE,
        gmat_trs(dx, 1.665, +0.188), bevel=0.002
    )
    # Rear vertical finned AC drive motor hanging behind column (z = -0.24)
    add_cyl_y(bm_main, 0.086, 0.086, 0.25, 16, M_PNT, UV_ENAMEL, gmat_trs(dx, 1.34, -0.24))
    add_cyl_y(bm_main, 0.092, 0.082, 0.055, 16, M_PNT, UV_DARK_IRON, gmat_trs(dx, 1.31, -0.24))
    add_box(bm_main, (0.06, 0.09, 0.045), M_PNT, UV_DARK_IRON, gmat_trs(dx - 0.09, 1.46, -0.24), bevel=0.004)

    # Front Magnetic Starter Red/Green Switch Box on drill head face
    add_box(bm_main, (0.072, 0.105, 0.042), M_PNT, UV_DARK_IRON, gmat_trs(dx, 1.485, +0.195), bevel=0.004)
    add_box(bm_main, (0.042, 0.028, 0.018), M_PNT, UV_GREEN,     gmat_trs(dx, 1.510, +0.220), bevel=0.002)
    add_box(bm_main, (0.048, 0.044, 0.022), M_PNT, UV_RED,       gmat_trs(dx, 1.464, +0.222), bevel=0.003)

    # 3-SPOKE CHROME QUILL FEED HANDLES with black phenolic spherical knobs (right side of drill head!)
    hub_x, hub_y, hub_z = dx + 0.11, 1.48, +0.06
    add_cyl_y(bm_main, 0.036, 0.032, 0.045, 12, M_MET, UV_CHROME, gmat_trs(hub_x - 0.02, hub_y, hub_z, 0.0, 0.0, -90.0))
    for k in range(3):
        ang = math.radians(25.0 + k * 120.0)
        dy_s = 0.20 * math.sin(ang)
        dz_s = 0.20 * math.cos(ang)
        add_tube_path(bm_main, [(hub_x + 0.015, hub_y, hub_z), (hub_x + 0.035, hub_y + dy_s, hub_z + dz_s)],
                      0.007, 8, M_MET, UV_CHROME)
        # Black phenolic ball grip at spoke tip
        add_cyl_y(bm_main, 0.016, 0.016, 0.032, 10, M_PNT, UV_DARK_IRON,
                  gmat_trs(hub_x + 0.035, hub_y + dy_s - 0.016, hub_z + dz_s))

    # Quill Spindle, Depth-Stop Rod, Stepped Jacobs 3-Jaw Chuck & Helical Twist Drill Bit!
    sp_z = +0.06
    add_cyl_y(bm_main, 0.028, 0.028, 0.09, 14, M_MET, UV_CHROME,    gmat_trs(dx, 1.32, sp_z))
    add_cyl_y(bm_main, 0.026, 0.030, 0.055, 14, M_PNT, UV_DARK_IRON, gmat_trs(dx, 1.265, sp_z))
    add_cyl_y(bm_main, 0.018, 0.026, 0.038, 12, M_MET, UV_CHROME,   gmat_trs(dx, 1.227, sp_z))
    # Twist drill bit pointing straight into the aluminum bar in the vise!
    add_cyl_y(bm_main, 0.0055, 0.0065, 0.135, 10, M_MET, UV_CHROME, gmat_trs(dx, 1.092, sp_z))
    # Depth-stop threaded steel gauge rod beside quill
    add_cyl_y(bm_main, 0.005, 0.005, 0.22, 8, M_MET, UV_CHROME, gmat_trs(dx - 0.072, 1.28, sp_z + 0.02))
    # Flip-up Clear Polycarbonate Safety Chip Guard around chuck (on Grinder_Glass subnode!)
    add_tube_path(bm_main, [(dx - 0.06, 1.39, sp_z + 0.02), (dx - 0.06, 1.31, sp_z + 0.08), (dx + 0.05, 1.31, sp_z + 0.08)],
                  0.004, 6, M_MET, UV_CHROME)
    add_lathe_y(bm_glass, [(0.072, 1.15), (0.072, 1.31)], 10, M_GL, UV_GLASS,
                gmat_trs(dx, 0.0, sp_z), smooth=True, arc_deg=140.0, start_deg=20.0)

    # -----------------------------------------------------------------------
    # 3. RIGHT: HEAVY PEDESTAL DUAL-WHEEL BENCH GRINDER (x = +0.42, y = 0.02 .. 1.19 m!)
    # -----------------------------------------------------------------------
    gx = +0.42
    gz = +0.02
    # Heavy cast-iron pedestal floor flange + 4 anchor bolts (y = 0.020 .. 0.062)
    add_box(bm_main, (0.34, 0.038, 0.36), M_PNT, UV_ENAMEL, gmat_trs(gx, 0.039, gz), bevel=0.008)
    for bx in (-0.13, +0.13):
        for bz in (-0.14, +0.14):
            add_cyl_y(bm_main, 0.012, 0.012, 0.016, 6, M_MET, UV_CHROME, gmat_trs(gx + bx, 0.056, gz + bz))
    # Tapered cast-iron pedestal column (y = 0.058 .. 0.885)
    add_cyl_y(bm_main, 0.088, 0.054, 0.825, 16, M_PNT, UV_ENAMEL, gmat_trs(gx, 0.058, gz))
    # Top grinder mounting deck plate (y = 0.882 .. 0.912)
    add_box(bm_main, (0.30, 0.028, 0.24), M_PNT, UV_ENAMEL, gmat_trs(gx, 0.896, gz), bevel=0.006)

    # Bolted Mid-Column Quench Water Cup (y = 0.72, z = gz + 0.115) filled with dark water!
    add_box(bm_main, (0.06, 0.04, 0.08), M_PNT, UV_ENAMEL, gmat_trs(gx, 0.72, gz + 0.065), bevel=0.004)
    add_box(bm_main, (0.14, 0.072, 0.095), M_PNT, UV_ENAMEL, gmat_trs(gx, 0.725, gz + 0.135), bevel=0.006)
    add_box(bm_main, (0.122, 0.010, 0.078), M_MET, UV_WATER, gmat_trs(gx, 0.758, gz + 0.135))

    # Heavy Finned Horizontal AC Grinder Motor Housing (center y = 1.045, x = +0.28 .. +0.56)
    gy = 1.045
    # Grinder cast base feet bolted to pedestal deck
    add_box(bm_main, (0.24, 0.078, 0.18), M_PNT, UV_ENAMEL, gmat_trs(gx, 0.945, gz), bevel=0.008)
    # Cylindrical finned motor barrel (horizontal along X!)
    add_cyl_y(bm_main, 0.084, 0.084, 0.26, 18, M_PNT, UV_ENAMEL, gmat_trs(gx - 0.13, gy, gz, 0.0, 0.0, -90.0))
    # Cooling rib rings around motor barrel
    for rx in (-0.09, -0.045, 0.0, +0.045, +0.09):
        add_cyl_y(bm_main, 0.090, 0.090, 0.012, 18, M_PNT, UV_ENAMEL, gmat_trs(gx + rx - 0.006, gy, gz, 0.0, 0.0, -90.0))
    # Front grinder switch boss with Red/Green Paddle Switch + GDI+ Warning Placard!
    add_box(bm_main, (0.12, 0.072, 0.042), M_PNT, UV_DARK_IRON, gmat_trs(gx, 0.955, gz + 0.10), bevel=0.004)
    add_box(bm_main, (0.036, 0.026, 0.018), M_PNT, UV_GREEN, gmat_trs(gx - 0.026, 0.958, gz + 0.125), bevel=0.002)
    add_box(bm_main, (0.042, 0.040, 0.022), M_PNT, UV_RED,   gmat_trs(gx + 0.026, 0.954, gz + 0.128), bevel=0.003)
    # Warning placard mounted cleanly on pedestal front below quench cup
    add_decal_plate_z(
        bm_main, 0.165, 0.082, 0.008,
        M_PNT, UV_DARK_IRON, M_PNT, UV_GRIND_PLATE,
        gmat_trs(gx, 0.56, gz + 0.085), bevel=0.002
    )

    # Spindle arbors extending left & right to the Dual Abrasive Wheels!
    add_cyl_y(bm_main, 0.016, 0.016, 0.48, 12, M_MET, UV_CHROME, gmat_trs(gx - 0.24, gy, gz, 0.0, 0.0, -90.0))

    # DUAL ABRASIVE WHEELS + CAST WHEEL GUARDS + TOOL RESTS + TRANSPARENT SPARK SHIELDS!
    # Left wheel (x = +0.21): Coarse 36-grit dark silicon-carbide; Right wheel (x = +0.63): Fine 80-grit white Al2O3!
    for side, wx, w_uv in ((-1.0, gx - 0.20, UV_COARSE_WHL), (+1.0, gx + 0.20, UV_FINE_WHL)):
        # Abrasive stone wheel (r = 0.112 m, thickness = 0.032 m) + chrome clamping flange nut
        add_cyl_y(bm_main, 0.112, 0.112, 0.032, 22, M_MET, w_uv, gmat_trs(wx - 0.016, gy, gz, 0.0, 0.0, -90.0))
        add_cyl_y(bm_main, 0.034, 0.034, 0.046, 12, M_MET, UV_CHROME, gmat_trs(wx - 0.023, gy, gz, 0.0, 0.0, -90.0))

        # Heavy Wrap-Around Cast Wheel Guard covering 240° (top, back, bottom, open in front for grinding!)
        # Built as segmented curved outer shroud + inner/outer cheek plates
        r_g = 0.128
        n_arc = 10
        a0, a1 = math.radians(52.0), math.radians(308.0)  # open front sector [-52°..+52°] facing +Z!
        for k in range(n_arc):
            ta = a0 + (k / n_arc) * (a1 - a0)
            tb = a0 + ((k + 1) / n_arc) * (a1 - a0)
            tm = 0.5 * (ta + tb)
            seg_len = r_g * (tb - ta) * 1.06
            cy_s = gy + r_g * math.sin(tm)
            cz_s = gz + r_g * math.cos(tm)
            rot_x = -math.degrees(tm)
            add_box(bm_main, (0.056, seg_len, 0.014), M_PNT, UV_ENAMEL, gmat_trs(wx, cy_s, cz_s, rot_x, 0.0, 0.0))
        # Inner & outer cast guard cheek shields (covering rear/top semicircle, leaving front wheel stone exposed!)
        add_box(bm_main, (0.010, 0.245, 0.175), M_PNT, UV_ENAMEL, gmat_trs(wx - side * 0.028, gy, gz - 0.038), bevel=0.003)
        add_box(bm_main, (0.010, 0.245, 0.175), M_PNT, UV_ENAMEL, gmat_trs(wx + side * 0.028, gy, gz - 0.038), bevel=0.003)
        # Rear dust exhaust port stub
        add_cyl_y(bm_main, 0.022, 0.022, 0.055, 10, M_PNT, UV_DARK_IRON, gmat_trs(wx, gy - 0.04, gz - 0.17, 90.0, 0.0, 0.0))

        # Adjustable Machined Steel Tool Rest in front of each grinding wheel!
        add_box(bm_main, (0.058, 0.012, 0.055), M_MET, UV_MACH_IRON, gmat_trs(wx, gy - 0.038, gz + 0.145), bevel=0.002)
        add_box(bm_main, (0.024, 0.056, 0.018), M_PNT, UV_DARK_IRON, gmat_trs(wx, gy - 0.068, gz + 0.125), bevel=0.002)

        # Adjustable Spark-Arrestor Arm + Transparent Angled Polycarbonate Spark Shield (Subnode: Grinder_Glass!)
        add_tube_path(bm_main, [(wx, gy + 0.125, gz + 0.03), (wx, gy + 0.165, gz + 0.07), (wx, gy + 0.155, gz + 0.13)],
                      0.0055, 6, M_MET, UV_CHROME)
        xf_sh = gmat_trs(wx, gy + 0.135, gz + 0.145, -36.0, 0.0, 0.0)
        # Rim bracket clip
        add_box(bm_main, (0.088, 0.014, 0.012), M_PNT, UV_DARK_IRON, xf_sh @ gmat_trs(0.0, +0.052, 0.0))
        # Clear polycarbonate spark shield pane on Grinder_Glass (cast_shadow = OFF!)
        add_quad_godot(
            bm_glass,
            (-0.048, -0.048, +0.002), (+0.048, -0.048, +0.002),
            (+0.048, +0.048, +0.002), (-0.048, +0.048, +0.002),
            M_GL, UV_GLASS, xf_sh,
        )

    # Bonus shop realism: Flexible gooseneck worklamp arching over the bench grinder!
    lamp_pts = eval_cubic_bezier(
        (gx, gy + 0.08, gz - 0.04),
        (gx, gy + 0.24, gz - 0.08),
        (gx, gy + 0.27, gz + 0.08),
        (gx, gy + 0.23, gz + 0.16),
        steps=10,
    )
    add_tube_path(bm_main, lamp_pts, 0.0065, 8, M_PNT, UV_DARK_IRON)
    add_cyl_y(bm_main, 0.034, 0.016, 0.048, 12, M_PNT, UV_DARK_IRON, gmat_trs(gx, gy + 0.20, gz + 0.165, -28.0, 0.0, 0.0))

    finalize_mesh_obj("Shop_DrillPress_And_Grinder", bm_main, mats, parent=root)
    finalize_mesh_obj("Grinder_Glass", bm_glass, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h1_shop_grinder_drill.glb")
    return audit_and_export_glb(out_glb, "ShopGrinderDrill_Root", max_tris=7500, target_dims=(1.55, 0.70, 1.75))


# ===========================================================================
# 3. H3 MEI 1,350°C BASALT MELTING KILN & FIBER SPINNERET (lab_h3_mei_basalt_kiln.glb)
#    2.20 m W x 1.55 m D x 2.05 m H, y_min=0.0000, facing +Z front!
# ===========================================================================
def build_mei_basalt_kiln(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_ch   = make_pbr_mat("Mat_Kiln_ChassisAndStencils_2K", tex["ch_alb"], tex["ch_orm"], tex["ch_nrm"], nrm_str=0.84)
    mat_ref  = make_pbr_mat("Mat_Kiln_RefractoryAndBasalt_2K", tex["ref_alb"], tex["ref_orm"], tex["ref_nrm"], nrm_str=1.05)
    mat_emit = make_emissive_tex_mat("Mat_Kiln_GlowAndPID_Emissive_2K", tex["glow_emit"], strength=3.2, roughness=0.14)
    mat_gl   = make_glass_mat("Mat_Kiln_QuartzGlass", tex["gl_rgba"], tex["gl_orm"], tex["gl_nrm"], roughness=0.04, ior=1.46)
    mats = [mat_ch, mat_ref, mat_emit, mat_gl]
    M_CH, M_REF, M_EMIT, M_GL = 0, 1, 2, 3

    UV_STAINLESS    = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_CHARCOAL     = px_to_uv(1024, 0, 1536, 1024, pad=16)
    UV_HEAT_BLUE    = px_to_uv(1536, 0, 2048, 1024, pad=16)
    UV_KILN_BANNER  = px_to_uv(12, 1034, 2036, 1270, pad=0)
    UV_DANGER_1350  = px_to_uv(24, 1300, 1000, 1772, pad=0)
    UV_HV_BUS       = px_to_uv(1048, 1300, 2024, 1772, pad=0)
    UV_SPIN_PLATE   = px_to_uv(24, 1808, 2024, 2032, pad=0)

    UV_BRICK        = px_to_uv(0, 0, 1024, 1024, pad=16)
    UV_BASALT_WOOL  = px_to_uv(1024, 0, 2048, 1024, pad=16)
    UV_BASALT_ROCK  = px_to_uv(0, 1024, 1024, 2048, pad=16)
    UV_RED_HANDLE   = px_to_uv(1024, 1024, 2048, 1536, pad=16)
    UV_COPPER       = px_to_uv(1024, 1536, 2048, 2048, pad=16)

    UV_PID_SCREEN   = px_to_uv(12, 12, 1012, 1012, pad=0)
    UV_KILN_GLOW    = px_to_uv(1036, 20, 2028, 1004, pad=0)
    UV_MOLTEN_FLOW  = px_to_uv(40, 1044, 984, 2024, pad=0)
    UV_LAMP_AMB     = px_to_uv(1060, 1060, 1500, 1500, pad=0)
    UV_LAMP_RED     = px_to_uv(1560, 1060, 2000, 1500, pad=0)
    UV_LAMP_GRN     = px_to_uv(1060, 1560, 1500, 2000, pad=0)
    UV_QUARTZ       = (0.0, 0.0, 1.0, 1.0)

    root = bpy.data.objects.new("MeiBasaltKiln_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_main = bmesh.new()
    bm_emit = bmesh.new()
    bm_glass = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. HEAVY WELDED STRUCTURAL SKID BASE & BOLTED FEET (2.20 W x 1.55 D, exact y_min = 0.0000!)
    # -----------------------------------------------------------------------
    for sx in (-1.02, 0.0, +1.02):
        for sz in (-0.68, +0.68):
            add_box(bm_main, (0.14, 0.036, 0.14), M_CH, UV_CHARCOAL, gmat_trs(sx, 0.018, sz), bevel=0.004)
    # Heavy perimeter structural steel skid rails (y = 0.036 .. 0.18)
    add_box(bm_main, (2.18, 0.135, 1.48), M_CH, UV_CHARCOAL, gmat_trs(0.0, 0.104, 0.0), bevel=0.008)
    # Recessed brushed stainless toe kick trim strip along front skid
    add_box(bm_main, (2.12, 0.065, 0.025), M_CH, UV_STAINLESS, gmat_trs(0.0, 0.105, +0.742), bevel=0.003)

    # -----------------------------------------------------------------------
    # 2. LEFT-CENTER: DOUBLE-WALLED 1,350°C ELECTRIC BASALT KILN CHAMBER
    #    X: [-1.06 .. +0.16] (1.22 m W), Z: [-0.66 .. +0.58], Y: [0.17 .. 1.62]
    # -----------------------------------------------------------------------
    kx = -0.45
    # Inner heavy dark-charcoal insulated steel body
    add_box(bm_main, (1.16, 1.42, 1.18), M_CH, UV_CHARCOAL, gmat_trs(kx, 0.88, -0.06), bevel=0.012)
    # Double-walled brushed 316L stainless ventilated outer heat-shield jacket (proud on standoffs!)
    add_box(bm_main, (1.22, 1.32, 0.04), M_CH, UV_STAINLESS, gmat_trs(kx, 0.90, -0.68), bevel=0.006)
    add_box(bm_main, (0.045, 1.32, 1.14), M_CH, UV_STAINLESS, gmat_trs(-1.055, 0.90, -0.06), bevel=0.006)
    # Stainless upper crown shroud + horizontal air-gap cooling vents on left cheek
    add_box(bm_main, (1.22, 0.065, 1.24), M_CH, UV_STAINLESS, gmat_trs(kx, 1.60, -0.06), bevel=0.008)
    for vy in (0.48, 0.62, 0.76, 1.12, 1.26, 1.40):
        add_box(bm_main, (0.018, 0.036, 0.78), M_CH, UV_CHARCOAL, gmat_trs(-1.08, vy, -0.06))
    # Top refractory exhaust stack stub rising into overhead fume canopy
    add_cyl_y(bm_main, 0.095, 0.088, 0.18, 16, M_CH, UV_HEAT_BLUE, gmat_trs(kx, 1.62, -0.18))

    # --- STEPPED REFRACTORY BRICK DOOR EDGE + HEAVY CAM-LATCH INSULATED DOOR ---
    # Exposed WHITE CERAMIC-FIBER REFRACTORY BRICK throat collar standing proud of kiln front face!
    # Framed around the door opening so the crisp white insulating firebrick edge is UNMISTAKABLY visible!
    add_box(bm_main, (1.02, 1.14, 0.115), M_REF, UV_BRICK, gmat_trs(kx, 0.91, +0.555), bevel=0.006)
    # Recessed stainless/charcoal compression bezel framing the refractory brick edge
    add_box(bm_main, (1.08, 0.055, 0.065), M_CH, UV_STAINLESS, gmat_trs(kx, 1.49, +0.555), bevel=0.004)
    add_box(bm_main, (1.08, 0.055, 0.065), M_CH, UV_STAINLESS, gmat_trs(kx, 0.33, +0.555), bevel=0.004)
    add_box(bm_main, (0.052, 1.14, 0.065), M_CH, UV_STAINLESS, gmat_trs(kx - 0.515, 0.91, +0.555), bevel=0.004)
    add_box(bm_main, (0.052, 1.14, 0.065), M_CH, UV_STAINLESS, gmat_trs(kx + 0.515, 0.91, +0.555), bevel=0.004)

    # Heavy Outer Stepped Insulated Door Panel (slightly narrower than white brick collar so white refractory brick perimeter shows all around!)
    add_box(bm_main, (0.90, 1.02, 0.095), M_CH, UV_CHARCOAL, gmat_trs(kx, 0.91, +0.648), bevel=0.010)
    # Brushed stainless outer heat-shield plate bolted to front of door
    add_box(bm_main, (0.82, 0.94, 0.022), M_CH, UV_STAINLESS, gmat_trs(kx, 0.91, +0.702), bevel=0.005)
    # Twin forged heavy door strap hinges on left edge (x = -0.96)
    for hy in (0.56, 1.24):
        add_box(bm_main, (0.14, 0.065, 0.036), M_CH, UV_CHARCOAL, gmat_trs(-0.92, hy, +0.675), bevel=0.004)
        add_cyl_y(bm_main, 0.024, 0.024, 0.13, 12, M_CH, UV_HEAT_BLUE, gmat_trs(-0.985, hy - 0.065, +0.675))

    # HEAVY FORGED CAM-LATCH HANDLE ASSEMBLY on right edge of kiln door (x = +0.02, y = 0.88)!
    add_box(bm_main, (0.09, 0.22, 0.048), M_CH, UV_CHARCOAL, gmat_trs(+0.02, 0.88, +0.695), bevel=0.005)
    add_cyl_y(bm_main, 0.020, 0.020, 0.044, 10, M_CH, UV_STAINLESS, gmat_trs(+0.02, 0.88, +0.712, 90.0, 0.0, 0.0))
    # Forged angled cam-latch crank lever + high-temp red insulated grip cylinder (stays strictly inside Z <= +0.775!)
    add_tube_path(bm_main, [(+0.02, 0.88, +0.732), (+0.02, 0.72, +0.748), (+0.02, 0.64, +0.748)],
                  0.013, 10, M_CH, UV_STAINLESS)
    add_cyl_y(bm_main, 0.020, 0.020, 0.135, 12, M_REF, UV_RED_HANDLE, gmat_trs(+0.02, 0.565, +0.748))

    # --- GLOWING 1,350°C ORANGE-AMBER HIGH-TEMP VIEWPORT SLIT (KilnGlowEmissive + Kiln_ViewportGlass!) ---
    # Heavy heat-blued beveled viewport frame mounted in upper half of kiln door (y = 1.14, z = +0.718)
    vy_slit = 1.14
    add_box(bm_main, (0.58, 0.185, 0.044), M_CH, UV_HEAT_BLUE, gmat_trs(kx, vy_slit, +0.718), bevel=0.006)
    # Recessed glowing white-orange-amber hearth viewport slit (KilnGlowEmissive, cast_shadow=OFF!)
    add_quad_godot(
        bm_emit,
        (kx - 0.245, vy_slit - 0.056, +0.742), (kx + 0.245, vy_slit - 0.056, +0.742),
        (kx + 0.245, vy_slit + 0.056, +0.742), (kx - 0.245, vy_slit + 0.056, +0.742),
        M_EMIT, UV_KILN_GLOW, Matrix.Identity(4),
    )
    # Heat-tinted quartz sight-glass pane in front of the fiery slit (Kiln_ViewportGlass, cast_shadow=OFF!)
    add_quad_godot(
        bm_glass,
        (kx - 0.255, vy_slit - 0.064, +0.748), (kx + 0.255, vy_slit - 0.064, +0.748),
        (kx + 0.255, vy_slit + 0.064, +0.748), (kx - 0.255, vy_slit + 0.064, +0.748),
        M_GL, UV_QUARTZ, Matrix.Identity(4),
    )
    # 6 hex bolt heads fastening the heat-blued viewport frame
    for bx in (-0.25, 0.0, +0.25):
        for by in (-0.075, +0.075):
            add_cyl_y(bm_main, 0.009, 0.009, 0.012, 6, M_CH, UV_STAINLESS, gmat_trs(kx + bx, vy_slit + by, +0.738, 90.0, 0.0, 0.0))

    # Crisp GDI+ Thermal Hazard Plate: "DANGER HIGH TEMP — 1350°C" right below the glowing viewport!
    add_decal_plate_z(
        bm_main, 0.56, 0.27, 0.014,
        M_CH, UV_CHARCOAL, M_CH, UV_DANGER_1350,
        gmat_trs(kx, 0.78, +0.718), bevel=0.003
    )

    # -----------------------------------------------------------------------
    # 3. CENTER-RIGHT: DIGITAL PID RAMP-SOAK CONTROLLER & 480V / 500V DC BUS COLUMN
    #    X: [+0.16 .. +0.48], Z: [-0.40 .. +0.62], Y: [0.17 .. 1.60]
    # -----------------------------------------------------------------------
    px_col = +0.32
    add_box(bm_main, (0.32, 1.42, 0.94), M_CH, UV_CHARCOAL, gmat_trs(px_col, 0.88, +0.08), bevel=0.010)
    # Insulated molten-basalt transfer launder bridge (high-temp white brick + heat-blued stainless wrap!)
    # Connects kiln melt crucible into the Pt-Rh spinneret chamber at y = 1.32!
    add_box(bm_main, (0.48, 0.19, 0.24), M_REF, UV_BRICK,    gmat_trs(+0.36, 1.35, -0.18), bevel=0.006)
    add_box(bm_main, (0.44, 0.22, 0.20), M_CH, UV_HEAT_BLUE, gmat_trs(+0.36, 1.35, -0.18), bevel=0.006)

    # Backlit Digital PID Ramp-Soak Controller Screen ("PV: 1348°C / SV: 1350°C · BASALT MELT")
    # Mounted cleanly facing +Z on upper front of control column (y = 1.24, z = +0.56)
    add_box(bm_main, (0.295, 0.31, 0.032), M_CH, UV_CHARCOAL, gmat_trs(px_col, 1.25, +0.56), bevel=0.004)
    add_quad_godot(
        bm_emit,
        (px_col - 0.135, 1.115, +0.578), (px_col + 0.135, 1.115, +0.578),
        (px_col + 0.135, 1.385, +0.578), (px_col - 0.135, 1.385, +0.578),
        M_EMIT, UV_PID_SCREEN, Matrix.Identity(4),
    )
    # 3 Glowing Pilot Lamps (Amber ELEMENTS, Red >1000C, Green EXHAUST) + Rotary DC Bus Disconnect Handle!
    for lx, l_uv in ((-0.085, UV_LAMP_AMB), (0.0, UV_LAMP_RED), (+0.085, UV_LAMP_GRN)):
        add_cyl_y(bm_main, 0.017, 0.017, 0.016, 10, M_CH, UV_STAINLESS, gmat_trs(px_col + lx, 1.035, +0.555, 90.0, 0.0, 0.0))
        add_cyl_y(bm_emit, 0.012, 0.012, 0.010, 10, M_EMIT, l_uv,       gmat_trs(px_col + lx, 1.035, +0.570, 90.0, 0.0, 0.0))
    # Heavy Rotary 500V DC Main Breaker Switch
    add_box(bm_main, (0.085, 0.085, 0.024), M_REF, UV_RED_HANDLE, gmat_trs(px_col - 0.065, 0.91, +0.562), bevel=0.003)
    add_box(bm_main, (0.070, 0.020, 0.032), M_CH, UV_CHARCOAL,    gmat_trs(px_col - 0.065, 0.91, +0.584, 0.0, 0.0, 35.0), bevel=0.003)
    # Heavy Copper HV Busbar Feed Conduits entering lower cabinet
    for cx in (+0.24, +0.32, +0.40):
        add_cyl_y(bm_main, 0.013, 0.013, 0.24, 8, M_REF, UV_COPPER, gmat_trs(cx, 0.22, +0.568))

    # Crisp GDI+ High-Voltage Placard: "480V / 500V DC BUS" prominently below the PID!
    add_decal_plate_z(
        bm_main, 0.29, 0.165, 0.014,
        M_CH, UV_CHARCOAL, M_CH, UV_HV_BUS,
        gmat_trs(px_col, 0.68, +0.562), bevel=0.003
    )

    # -----------------------------------------------------------------------
    # 4. RIGHT SIDE: PLATINUM-RHODIUM BASALT-WOOL SPINNERET CENTRIFUGE & WOOL PLUG CATCH TRAY!
    #    X: [+0.48 .. +1.08], Z: [-0.56 .. +0.72], Y: [0.17 .. 1.64]
    # -----------------------------------------------------------------------
    sx = +0.78
    sz = +0.08
    # Top Crushed Basalt Regolith Feedstock Hopper (y = 1.40 .. 1.62) filled with dark Martian basalt rock!
    add_frustum_box(bm_main, 0.18, 0.18, 0.36, 0.36, 0.20, M_CH, UV_STAINLESS, gmat_trs(sx, 1.40, sz - 0.14))
    # Mounded crushed dark Martian basalt rock pebbles inside hopper mouth
    add_frustum_box(bm_main, 0.33, 0.33, 0.18, 0.18, 0.055, M_REF, UV_BASALT_ROCK, gmat_trs(sx, 1.56, sz - 0.14))

    # Cylindrical Brushed-Stainless & Heat-Blued Pt-Rh Spinneret Centrifuge Chamber (r = 0.255 m, y = 0.88 .. 1.38)
    add_cyl_y(bm_main, 0.255, 0.255, 0.48, 22, M_CH, UV_STAINLESS, gmat_trs(sx, 0.88, sz))
    # Heavy bolted top & bottom containment flange rings + heat-blued thermal dissipation fins!
    add_cyl_y(bm_main, 0.280, 0.280, 0.036, 22, M_CH, UV_CHARCOAL,  gmat_trs(sx, 1.35, sz))
    add_cyl_y(bm_main, 0.280, 0.280, 0.036, 22, M_CH, UV_CHARCOAL,  gmat_trs(sx, 0.86, sz))
    for fy in (0.98, 1.08, 1.18, 1.28):
        add_cyl_y(bm_main, 0.268, 0.268, 0.014, 22, M_CH, UV_HEAT_BLUE, gmat_trs(sx, fy, sz))
    # Top high-RPM centrifuge drive motor housing (y = 1.38 .. 1.58)
    add_cyl_y(bm_main, 0.095, 0.088, 0.20, 14, M_CH, UV_CHARCOAL, gmat_trs(sx, 1.38, sz + 0.06))
    # Glowing Molten Basalt Melt-Throat Inspection Port on front of spinneret chamber!
    add_box(bm_main, (0.12, 0.095, 0.035), M_CH, UV_HEAT_BLUE, gmat_trs(sx, 1.13, sz + 0.255), bevel=0.004)
    add_quad_godot(
        bm_emit,
        (sx - 0.044, 1.098, sz + 0.275), (sx + 0.044, 1.098, sz + 0.275),
        (sx + 0.044, 1.162, sz + 0.275), (sx - 0.044, 1.162, sz + 0.275),
        M_EMIT, UV_MOLTEN_FLOW, Matrix.Identity(4),
    )

    # Flared Stainless Bottom Discharge Cone / Fiber-Collection Hood (y = 0.58 .. 0.86)
    add_cyl_y(bm_main, 0.29, 0.22, 0.28, 20, M_CH, UV_STAINLESS, gmat_trs(sx, 0.58, sz), cap_bot=False)
    # Spinneret identification plate mounted along bottom discharge collar front
    add_decal_plate_z(
        bm_main, 0.52, 0.072, 0.010,
        M_CH, UV_CHARCOAL, M_CH, UV_SPIN_PLATE,
        gmat_trs(sx, 0.65, sz + 0.288), bevel=0.002
    )

    # Support table & DARK FELTED BASALT-FIBER WOOL CATCH TRAY holding fresh Martian Basalt Wool Plugs!
    # Steel catch table platform (y = 0.17 .. 0.44)
    for lx in (sx - 0.25, sx + 0.25):
        for lz in (sz - 0.36, sz + 0.48):
            add_box(bm_main, (0.045, 0.27, 0.045), M_CH, UV_CHARCOAL, gmat_trs(lx, 0.305, lz))
    add_box(bm_main, (0.58, 0.030, 0.94), M_CH, UV_STAINLESS, gmat_trs(sx, 0.44, sz + 0.06), bevel=0.004)

    # Slide-out Stainless Catch Tray (x = +0.50 .. +1.06, z = -0.24 .. +0.72, y = 0.455 .. 0.55)
    add_box(bm_main, (0.54, 0.020, 0.92), M_CH, UV_STAINLESS, gmat_trs(sx, 0.465, sz + 0.14))
    add_box(bm_main, (0.54, 0.085, 0.018), M_CH, UV_STAINLESS, gmat_trs(sx, 0.50, +0.695), bevel=0.003)
    for tx in (sx - 0.262, sx + 0.262):
        add_box(bm_main, (0.018, 0.085, 0.92), M_CH, UV_STAINLESS, gmat_trs(tx, 0.50, sz + 0.14), bevel=0.003)
    # Tray pull handle on front
    add_tube_path(bm_main, [(sx - 0.11, 0.50, +0.704), (sx - 0.11, 0.50, +0.752), (sx + 0.11, 0.50, +0.752), (sx + 0.11, 0.50, +0.704)],
                  0.0085, 8, M_CH, UV_STAINLESS)

    # Plush Bed of Freshly Spun Dark Felted Martian Basalt-Fiber Wool inside catch tray!
    add_box(bm_main, (0.49, 0.072, 0.56), M_REF, UV_BASALT_WOOL, gmat_trs(sx, 0.512, sz + 0.02), bevel=0.018, bevel_segs=2, smooth=True)
    # Secondary fluffy spun mineral wool fleece mound right under the spinneret discharge cone!
    add_cyl_y(bm_main, 0.20, 0.12, 0.085, 16, M_REF, UV_BASALT_WOOL, gmat_trs(sx, 0.535, sz), smooth=True)

    # 10 FRESH DARK MARTIAN BASALT WOOL HYDROPONIC PLUGS arranged on a stainless specimen rack in front of tray!
    # ($227.70 -> $6.46/plug Martian Basalt Wool R&D!)
    add_box(bm_main, (0.46, 0.016, 0.24), M_CH, UV_STAINLESS, gmat_trs(sx, 0.486, +0.52), bevel=0.002)
    for row in range(2):
        for col in range(5):
            px_p = sx - 0.17 + col * 0.085
            pz_p = +0.465 + row * 0.105
            # Tapered dark fibrous basalt-wool hydroponic starter plug with central seed dimple!
            add_cyl_y(bm_main, 0.026, 0.032, 0.068, 12, M_REF, UV_BASALT_WOOL, gmat_trs(px_p, 0.494, pz_p), smooth=True)
            add_cyl_y(bm_main, 0.008, 0.010, 0.005, 8,  M_CH,  UV_CHARCOAL,    gmat_trs(px_p, 0.560, pz_p))

    # -----------------------------------------------------------------------
    # 5. OVERHEAD STAINLESS FUME-EXTRACTION CANOPY HOOD (X: [-1.10..+1.10], Y: [1.66..2.050], Z: [-0.775..+0.775])
    # -----------------------------------------------------------------------
    # 4 heavy structural stanchion corner columns supporting the overhead hood
    for cx in (-1.06, +1.06):
        for cz in (-0.68, +0.68):
            add_box(bm_main, (0.058, 1.54, 0.058), M_CH, UV_CHARCOAL, gmat_trs(cx, 0.94, cz), bevel=0.004)
    # Brushed Stainless Canopy Lower Vertical Apron Skirt (y = 1.64 .. 1.78, 2.20 m W x 1.55 m D!)
    add_box(bm_main, (2.200, 0.145, 1.550), M_CH, UV_STAINLESS, gmat_trs(0.0, 1.712, 0.0), bevel=0.008)
    # Sloped Trapezoidal Stainless Extraction Hood Pyramid (y = 1.78 .. 1.945)
    add_frustum_box(bm_main, 2.200, 1.550, 1.560, 0.960, 0.165, M_CH, UV_STAINLESS, gmat_trs(0.0, 1.785, 0.0))
    # Twin Circular Exhaust Duct Collars & Bolted Flanges rising to exact y = 2.050 m!
    for ex in (-0.42, +0.48):
        add_cyl_y(bm_main, 0.145, 0.145, 0.095, 18, M_CH, UV_STAINLESS, gmat_trs(ex, 1.950, -0.06))
        add_cyl_y(bm_main, 0.172, 0.172, 0.016, 18, M_CH, UV_HEAT_BLUE, gmat_trs(ex, 2.034, -0.06))

    # Crisp Full-Width 2K GDI+ Stenciled Canopy Banner: "ARCADIA KILN-01 // 1350°C BASALT CERAMICS & WOOL"
    add_decal_plate_z(
        bm_main, 1.98, 0.138, 0.016,
        M_CH, UV_CHARCOAL, M_CH, UV_KILN_BANNER,
        gmat_trs(0.0, 1.714, +0.768), bevel=0.003
    )

    finalize_mesh_obj("Kiln_Body_And_Spinneret", bm_main, mats, parent=root)
    finalize_mesh_obj("KilnGlowEmissive", bm_emit, mats, parent=root)
    finalize_mesh_obj("Kiln_ViewportGlass", bm_glass, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h3_mei_basalt_kiln.glb")
    return audit_and_export_glb(out_glb, "MeiBasaltKiln_Root", max_tris=14000, target_dims=(2.20, 1.55, 2.05))


# ===========================================================================
# 4. H3 MEI POTTERY WHEEL, STOOL & 3-TIER GREENWARE RACK (lab_h3_mei_pottery_station.glb)
#    1.95 m W x 0.90 m D x 1.65 m H, y_min=0.0000, facing +Z front!
# ===========================================================================
def build_mei_pottery_station(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_hw   = make_pbr_mat("Mat_Pottery_HardwareWood_2K", tex["hw_alb"], tex["hw_orm"], tex["hw_nrm"], nrm_str=0.82)
    mat_clay = make_pbr_mat("Mat_Pottery_RawBasaltClay_2K", tex["clay_alb"], tex["clay_orm"], tex["clay_nrm"], nrm_str=0.96)
    mat_led  = make_emissive_solid_mat("Mat_Pottery_PowerLED", (0.2, 0.95, 0.45), (0.15, 1.0, 0.45), strength=3.6)
    mats = [mat_hw, mat_clay, mat_led]
    M_HW, M_CLAY, M_LED = 0, 1, 2

    UV_RACK_STEEL  = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_WHEEL_BODY  = px_to_uv(1024, 0, 2048, 512, pad=16)
    UV_ALUMINUM    = px_to_uv(1024, 512, 2048, 1024, pad=16)
    UV_WOOD        = px_to_uv(0, 1024, 1024, 1536, pad=16)
    UV_SPLASH_PAN  = px_to_uv(1024, 1024, 2048, 1536, pad=16)
    UV_RACK_LABEL  = px_to_uv(20, 1554, 1004, 1774, pad=0)
    UV_WHEEL_LABEL = px_to_uv(1044, 1554, 2028, 1774, pad=0)
    UV_GLAZE_LOG   = px_to_uv(24, 1808, 2024, 2028, pad=0)

    UV_RAW_GRAY    = px_to_uv(0, 0, 1024, 1024, pad=20)
    UV_WET_CLAY    = px_to_uv(1024, 0, 2048, 1024, pad=20)
    UV_GLAZE_COLS  = [
        px_to_uv(16, 1040, 240, 2032, pad=4),
        px_to_uv(272, 1040, 496, 2032, pad=4),
        px_to_uv(528, 1040, 752, 2032, pad=4),
        px_to_uv(784, 1040, 1008, 2032, pad=4),
    ]
    UV_SLIP        = px_to_uv(1040, 1040, 2032, 1520, pad=12)
    UV_SPONGE      = px_to_uv(1040, 1552, 2032, 2032, pad=12)

    root = bpy.data.objects.new("MeiPotteryStation_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_main = bmesh.new()

    # -----------------------------------------------------------------------
    # 1. LEFT ZONE: AEROSPACE ELECTRIC POTTER'S WHEEL + SPLASH PAN + WET BOWL + PEDAL + SLIP BUCKET + STOOL
    #    X: [-0.975 .. -0.02], Z: [-0.45 .. +0.45], exact y_min = 0.0000!
    # -----------------------------------------------------------------------
    wx, wz = -0.50, -0.10
    # 3 Splayed Tubular Aerospace Steel Legs with floor-flush rubber feet (y_min = 0.0000!)
    leg_anchors = [
        (wx - 0.24, 0.000, wz + 0.16),
        (wx + 0.24, 0.000, wz + 0.16),
        (wx,        0.000, wz - 0.28),
    ]
    leg_tops = [
        (wx - 0.18, 0.44, wz + 0.12),
        (wx + 0.18, 0.44, wz + 0.12),
        (wx,        0.44, wz - 0.20),
    ]
    for (fx, _, fz), (tx, ty, tz) in zip(leg_anchors, leg_tops):
        add_cyl_y(bm_main, 0.024, 0.020, 0.018, 10, M_HW, UV_RACK_STEEL, gmat_trs(fx, 0.000, fz))
        add_tube_path(bm_main, [(fx, 0.014, fz), (tx, ty, tz)], 0.017, 10, M_HW, UV_RACK_STEEL)

    # Aerospace Off-White Molded Electric Motor Deck & Side Tool Shelf (y = 0.40 .. 0.51)
    add_box(bm_main, (0.56, 0.105, 0.62), M_HW, UV_WHEEL_BODY, gmat_trs(wx, 0.455, wz - 0.04), bevel=0.016)
    # Dark motor housing drum tucked under deck
    add_cyl_y(bm_main, 0.115, 0.115, 0.13, 14, M_HW, UV_RACK_STEEL, gmat_trs(wx, 0.295, wz))
    # Front plate "ARCADIA CERAMICS // WHEEL-01" + power switch + tiny green power LED
    add_decal_plate_z(
        bm_main, 0.28, 0.064, 0.008,
        M_HW, UV_RACK_STEEL, M_HW, UV_WHEEL_LABEL,
        gmat_trs(wx - 0.04, 0.455, wz + 0.272), bevel=0.002
    )
    add_box(bm_main, (0.042, 0.036, 0.014), M_HW, UV_RACK_STEEL, gmat_trs(wx + 0.17, 0.455, wz + 0.274), bevel=0.002)
    add_cyl_y(bm_main, 0.006, 0.006, 0.006, 8, M_LED, (0.1, 0.1, 0.9, 0.9), gmat_trs(wx + 0.17, 0.464, wz + 0.281, 90.0, 0.0, 0.0))

    # Molded Circular Splash Pan (open-topped basin around wheelhead, y = 0.49 .. 0.595)
    splash_prof = [
        (0.000, 0.495), (0.215, 0.495), (0.242, 0.525), (0.248, 0.592),
        (0.240, 0.598), (0.232, 0.590), (0.226, 0.520), (0.195, 0.506), (0.000, 0.506),
    ]
    add_lathe_y(bm_main, splash_prof, 28, M_HW, UV_SPLASH_PAN, gmat_trs(wx, 0.0, wz + 0.02), smooth=True)

    # Precision Machined Spinning Aluminum Wheelhead (r = 0.165 m, y = 0.525 .. 0.556)
    add_cyl_y(bm_main, 0.026, 0.026, 0.045, 12, M_HW, UV_ALUMINUM, gmat_trs(wx, 0.495, wz + 0.02))
    add_cyl_y(bm_main, 0.165, 0.165, 0.024, 28, M_HW, UV_ALUMINUM, gmat_trs(wx, 0.534, wz + 0.02))
    # Raised concentric centering rings & 2 bat pins on wheelhead
    for r_ring in (0.115, 0.145):
        add_cyl_y(bm_main, r_ring, r_ring, 0.003, 24, M_HW, UV_RACK_STEEL, gmat_trs(wx, 0.558, wz + 0.02), cap_bot=False, cap_top=False)

    # HALF-THROWN WET DARK MARTIAN BASALT-CLAY BOWL centered on the wheelhead (y = 0.558 .. 0.672)!
    wet_bowl_prof = [
        (0.000, 0.558), (0.072, 0.558), (0.088, 0.566), (0.098, 0.588),
        (0.106, 0.622), (0.102, 0.654), (0.108, 0.672), (0.101, 0.676),
        (0.092, 0.668), (0.088, 0.624), (0.074, 0.584), (0.045, 0.572), (0.000, 0.570),
    ]
    add_lathe_y(bm_main, wet_bowl_prof, 26, M_CLAY, UV_WET_CLAY, gmat_trs(wx, 0.0, wz + 0.02), smooth=True)
    # Damp ochre throwing sponge + wooden pottery shaping rib resting on the rear wheel deck!
    add_box(bm_main, (0.072, 0.038, 0.056), M_CLAY, UV_SPONGE, gmat_trs(wx - 0.19, 0.526, wz - 0.24, 0.0, 18.0, 0.0), bevel=0.012, smooth=True)
    add_box(bm_main, (0.095, 0.008, 0.052), M_HW,   UV_WOOD,   gmat_trs(wx + 0.15, 0.512, wz - 0.25, 0.0, -22.0, 0.0), bevel=0.002)

    # Variable-Speed Cast-Aluminum Foot Pedal + Power Cable (x = -0.15, z = +0.10, y_min = 0.0000!)
    px_ped, pz_ped = -0.14, +0.10
    add_box(bm_main, (0.115, 0.036, 0.22), M_HW, UV_RACK_STEEL, gmat_trs(px_ped, 0.018, pz_ped, 0.0, -14.0, 0.0), bevel=0.005)
    add_box(bm_main, (0.096, 0.020, 0.20), M_HW, UV_ALUMINUM,   gmat_trs(px_ped, 0.068, pz_ped + 0.01, -18.0, -14.0, 0.0), bevel=0.004)
    # Curved power/speed cable connecting pedal to potter's wheel deck
    add_tube_path(bm_main, [(px_ped, 0.025, pz_ped - 0.10), (-0.22, 0.020, -0.14), (-0.34, 0.18, -0.18), (wx + 0.10, 0.36, wz)],
                  0.0065, 6, M_HW, UV_RACK_STEEL)

    # Bucket of Liquid Martian Clay Slip (x = -0.84, z = +0.18, y_min = 0.0000!)
    bx_s, bz_s = -0.84, +0.18
    bucket_prof = [
        (0.000, 0.000), (0.095, 0.000), (0.118, 0.245), (0.124, 0.254),
        (0.114, 0.256), (0.109, 0.244), (0.090, 0.014), (0.000, 0.014),
    ]
    add_lathe_y(bm_main, bucket_prof, 20, M_HW, UV_ALUMINUM, gmat_trs(bx_s, 0.0, bz_s), smooth=True)
    # Creamy basalt-clay slip filling 78% of bucket + wooden stirring paddle leaning out!
    add_cyl_y(bm_main, 0.106, 0.110, 0.010, 18, M_CLAY, UV_SLIP, gmat_trs(bx_s, 0.188, bz_s))
    add_box(bm_main, (0.032, 0.32, 0.009), M_HW, UV_WOOD, gmat_trs(bx_s + 0.03, 0.22, bz_s - 0.02, 12.0, 24.0, -24.0), bevel=0.002)

    # Artisan Wooden Potter's Stool positioned neatly in front of wheel (x = -0.50, z = +0.28, y_min = 0.0000!)
    sx_st, sz_st = -0.50, +0.28
    # Contoured circular hardwood seat (r = 0.158 m, y = 0.425 .. 0.460)
    seat_prof = [
        (0.000, 0.426), (0.148, 0.426), (0.158, 0.436), (0.158, 0.452),
        (0.148, 0.460), (0.090, 0.458), (0.000, 0.456),
    ]
    add_lathe_y(bm_main, seat_prof, 22, M_HW, UV_WOOD, gmat_trs(sx_st, 0.0, sz_st), smooth=True)
    # 3 Splayed Turned Hardwood Legs + Floor Ferrules (y_min = 0.0000) + Circular Stretcher Rungs
    rung_pts = []
    for k in range(3):
        ang = math.radians(30.0 + k * 120.0)
        fx = sx_st + 0.155 * math.cos(ang)
        fz = sz_st + 0.155 * math.sin(ang)
        tx = sx_st + 0.095 * math.cos(ang)
        tz = sz_st + 0.095 * math.sin(ang)
        add_cyl_y(bm_main, 0.015, 0.014, 0.016, 8, M_HW, UV_RACK_STEEL, gmat_trs(fx, 0.000, fz))
        add_tube_path(bm_main, [(fx, 0.012, fz), (tx, 0.430, tz)], [0.013, 0.018], 8, M_HW, UV_WOOD)
        rung_pts.append((sx_st + 0.132 * math.cos(ang), 0.165, sz_st + 0.132 * math.sin(ang)))
    for k in range(3):
        add_tube_path(bm_main, [rung_pts[k], rung_pts[(k + 1) % 3]], 0.009, 6, M_HW, UV_WOOD)

    # -----------------------------------------------------------------------
    # 2. RIGHT ZONE: 3-TIER INDUSTRIAL STEEL GREENWARE DRYING RACK (X: [+0.06..+0.975], Z: [-0.36..+0.26], Y: [0.000..1.650])
    #    Loaded with RAW UNFIRED MATTE GRAY basalt-clay bowls, espresso cups, saucers, pitcher & TEST GLAZE TILES!
    # -----------------------------------------------------------------------
    rx_c, rz_c = +0.52, -0.05
    rw, rd = 0.91, 0.60
    # 4 vertical slotted-angle steel uprights with rubber floor-flush feet (exact y_min = 0.0000, y_max = 1.650!)
    for ux in (rx_c - rw * 0.5 + 0.018, rx_c + rw * 0.5 - 0.018):
        for uz in (rz_c - rd * 0.5 + 0.018, rz_c + rd * 0.5 - 0.018):
            add_box(bm_main, (0.044, 0.018, 0.044), M_HW, UV_RACK_STEEL, gmat_trs(ux, 0.009, uz), bevel=0.002)
            add_box(bm_main, (0.034, 1.632, 0.034), M_HW, UV_RACK_STEEL, gmat_trs(ux, 0.834, uz), bevel=0.003)
    # Rear diagonal steel X-brace tension rods
    add_tube_path(bm_main, [(rx_c - 0.43, 0.24, rz_c - 0.28), (rx_c + 0.43, 1.56, rz_c - 0.28)], 0.006, 6, M_HW, UV_RACK_STEEL)
    add_tube_path(bm_main, [(rx_c + 0.43, 0.24, rz_c - 0.28), (rx_c - 0.43, 1.56, rz_c - 0.28)], 0.006, 6, M_HW, UV_RACK_STEEL)

    # Top Header Beam + Crisp GDI+ Label: "GREENWARE DRYING — DO NOT TOUCH" (top at y = 1.650!)
    add_box(bm_main, (rw, 0.064, 0.036), M_HW, UV_RACK_STEEL, gmat_trs(rx_c, 1.618, rz_c + rd * 0.5 - 0.018), bevel=0.003)
    add_box(bm_main, (rw, 0.036, 0.036), M_HW, UV_RACK_STEEL, gmat_trs(rx_c, 1.632, rz_c - rd * 0.5 + 0.018), bevel=0.003)
    add_decal_plate_z(
        bm_main, 0.68, 0.068, 0.008,
        M_HW, UV_RACK_STEEL, M_HW, UV_RACK_LABEL,
        gmat_trs(rx_c, 1.615, rz_c + rd * 0.5 + 0.002), bevel=0.002
    )

    # 3 Industrial Steel Shelves + Oiled Wooden Pottery Ware-Boards at y = 0.34, 0.86, 1.32!
    shelf_ys = (0.34, 0.86, 1.32)
    for sy in shelf_ys:
        add_box(bm_main, (rw - 0.01, 0.030, rd - 0.01), M_HW, UV_RACK_STEEL, gmat_trs(rx_c, sy - 0.015, rz_c), bevel=0.003)
        # Removable wooden ware-board plank resting on each shelf (classic pottery studio touch!)
        add_box(bm_main, (rw - 0.09, 0.016, rd - 0.08), M_HW, UV_WOOD, gmat_trs(rx_c, sy + 0.008, rz_c + 0.01), bevel=0.002)

    # --- HELPER SHAPES FOR RAW UNFIRED MATTE GRAY BASALT-CLAY GREENWARE ---
    def add_raw_bowl(cx: float, y_base: float, cz: float, r_top: float, h: float, inverted: bool = False):
        if not inverted:
            prof = [
                (0.000, 0.000), (r_top * 0.48, 0.000), (r_top * 0.56, h * 0.14),
                (r_top * 0.88, h * 0.55), (r_top, h * 0.96), (r_top * 0.94, h),
                (r_top * 0.86, h * 0.94), (r_top * 0.72, h * 0.45), (r_top * 0.42, h * 0.15), (0.000, h * 0.13),
            ]
        else:
            # Inverted leather-hard drying bowl sitting rim-down so trimmed foot ring dries!
            prof = [
                (r_top * 0.94, 0.000), (r_top, 0.004), (r_top * 0.88, h * 0.45),
                (r_top * 0.56, h * 0.86), (r_top * 0.48, h), (r_top * 0.42, h),
                (r_top * 0.42, h * 0.90), (0.000, h * 0.88),
            ]
        add_lathe_y(bm_main, prof, 14, M_CLAY, UV_RAW_GRAY, gmat_trs(cx, y_base, cz), smooth=True)

    def add_raw_espresso_cup(cx: float, y_base: float, cz: float, yaw_deg: float):
        xf = gmat_trs(cx, y_base, cz, 0.0, yaw_deg, 0.0)
        prof = [
            (0.000, 0.000), (0.024, 0.000), (0.034, 0.025), (0.038, 0.062),
            (0.035, 0.066), (0.031, 0.062), (0.028, 0.020), (0.000, 0.012),
        ]
        add_lathe_y(bm_main, prof, 12, M_CLAY, UV_RAW_GRAY, xf, smooth=True)
        # Fresh unfired clay ear handle
        eh = eval_cubic_bezier((+0.035, 0.054, 0.0), (+0.060, 0.056, 0.0), (+0.058, 0.018, 0.0), (+0.031, 0.018, 0.0), 5)
        add_tube_path(bm_main, eh, 0.0045, 5, M_CLAY, UV_RAW_GRAY, xf=xf)

    def add_raw_saucer(cx: float, y_base: float, cz: float):
        prof = [(0.000, 0.000), (0.044, 0.000), (0.066, 0.016), (0.061, 0.018), (0.038, 0.008), (0.000, 0.007)]
        add_lathe_y(bm_main, prof, 12, M_CLAY, UV_RAW_GRAY, gmat_trs(cx, y_base, cz), smooth=True)

    # TIER 1 (Bottom Shelf, y_top = 0.356): Wedged raw clay blocks + 3 large raw basalt bowls + unfired pitcher!
    y1 = 0.356
    # 2 wedged raw dark damp clay blocks wrapped/ready for throwing
    add_box(bm_main, (0.14, 0.11, 0.14), M_CLAY, UV_WET_CLAY, gmat_trs(+0.22, y1 + 0.055, -0.14, 0.0, 12.0, 0.0), bevel=0.014, smooth=True)
    add_box(bm_main, (0.12, 0.10, 0.13), M_CLAY, UV_WET_CLAY, gmat_trs(+0.24, y1 + 0.050, +0.06, 0.0, -8.0, 0.0), bevel=0.014, smooth=True)
    # 3 unfired raw matte-gray ramen/serving bowls (one drying inverted!)
    add_raw_bowl(+0.48, y1, +0.08, 0.098, 0.082, inverted=False)
    add_raw_bowl(+0.68, y1, +0.06, 0.092, 0.076, inverted=True)
    add_raw_bowl(+0.52, y1, -0.16, 0.104, 0.088, inverted=False)
    # Unfired raw gray stoneware pitcher blank (matching Mei's upstairs silhouette before firing!)
    pitch_prof = [
        (0.000, 0.000), (0.048, 0.000), (0.068, 0.065), (0.070, 0.125),
        (0.044, 0.195), (0.052, 0.235), (0.046, 0.238), (0.038, 0.192), (0.058, 0.085), (0.000, 0.018),
    ]
    add_lathe_y(bm_main, pitch_prof, 18, M_CLAY, UV_RAW_GRAY, gmat_trs(+0.82, y1, -0.10), smooth=True)
    ph = eval_cubic_bezier((+0.048, 0.215, 0.0), (+0.118, 0.215, 0.0), (+0.122, 0.085, 0.0), (+0.065, 0.070, 0.0), 8)
    add_tube_path(bm_main, ph, 0.0075, 6, M_CLAY, UV_RAW_GRAY, xf=gmat_trs(+0.82, y1, -0.10, 0.0, -30.0, 0.0))

    # TIER 2 (Middle Shelf, y_top = 0.876): 6 Unfired Raw Gray Espresso Cups + 4 Saucers + 2 Bowls!
    y2 = 0.876
    cup_coords = [
        (+0.20, +0.10, 22.0), (+0.32, +0.12, -18.0), (+0.44, +0.10, 34.0),
        (+0.22, -0.10, -28.0), (+0.34, -0.12, 16.0), (+0.46, -0.10, -12.0),
    ]
    for cx, cz, yaw in cup_coords:
        add_raw_espresso_cup(cx, y2, cz, yaw)
    # 2 stacks of 2 unfired raw saucers
    add_raw_saucer(+0.60, y2, +0.10)
    add_raw_saucer(+0.60, y2 + 0.011, +0.10)
    add_raw_saucer(+0.60, y2, -0.09)
    add_raw_saucer(+0.60, y2 + 0.011, -0.09)
    # 2 medium unfired gray basalt-clay bowls cleanly separated on right of Tier 2
    add_raw_bowl(+0.76, y2, +0.12, 0.080, 0.066, inverted=False)
    add_raw_bowl(+0.82, y2, -0.14, 0.078, 0.064, inverted=True)

    # TIER 3 (Top Shelf, y_top = 1.336): GLAZE R&D TEST TILE MATRIX (10 L-Shaped Glaze Test Tiles) + 2 Raw Vases + Glaze Log Card!
    y3 = 1.336
    # 10 Upright L-Shaped Ceramic Glaze Test Tiles in 2 tidy rows (showing iron-amber, obsidian, celadon-teal, ochre-rust dips!)
    for row_i, rz_t in enumerate((+0.10, -0.08)):
        for col_i in range(5):
            tx_t = +0.20 + col_i * 0.095
            gl_uv = UV_GLAZE_COLS[(col_i + row_i) % 4]
            # Vertical test tile wall (dipped in glaze top 68%, raw clay foot!) + horizontal L-foot base
            add_box(bm_main, (0.048, 0.010, 0.044), M_CLAY, UV_RAW_GRAY, gmat_trs(tx_t, y3 + 0.005, rz_t))
            add_box(bm_main, (0.048, 0.082, 0.011), M_CLAY, UV_RAW_GRAY, gmat_trs(tx_t, y3 + 0.046, rz_t - 0.016))
            # Exact upright front face mapped to 4-column glaze dip texture (so glaze drip sits on upper 68%!)
            add_quad_godot(
                bm_main,
                (tx_t - 0.023, y3 + 0.008, rz_t - 0.009), (tx_t + 0.023, y3 + 0.008, rz_t - 0.009),
                (tx_t + 0.023, y3 + 0.086, rz_t - 0.009), (tx_t - 0.023, y3 + 0.086, rz_t - 0.009),
                M_CLAY, gl_uv, Matrix.Identity(4),
            )
    # 2 Unfired Raw Gray Bud Vase Forms on right end of Tier 3
    for vx, vz, vh in ((+0.74, +0.08, 0.195), (+0.85, -0.06, 0.155)):
        vp = [(0.000, 0.000), (0.028, 0.000), (0.042, vh * 0.35), (0.020, vh * 0.85), (0.023, vh), (0.017, vh), (0.014, vh * 0.82), (0.000, 0.02)]
        add_lathe_y(bm_main, vp, 14, M_CLAY, UV_RAW_GRAY, gmat_trs(vx, y3, vz), smooth=True)
    # Glaze Test Log Card lying cleanly at front edge of Tier 3 shelf!
    add_decal_plate_z(
        bm_main, 0.56, 0.056, 0.006,
        M_HW, UV_RACK_STEEL, M_HW, UV_GLAZE_LOG,
        gmat_trs(+0.46, y3 - 0.022, rz_c + rd * 0.5 - 0.002), bevel=0.001
    )

    finalize_mesh_obj("Pottery_Station_And_Greenware", bm_main, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h3_mei_pottery_station.glb")
    return audit_and_export_glb(out_glb, "MeiPotteryStation_Root", max_tris=7500, target_dims=(1.95, 0.90, 1.65))


# ===========================================================================
# MAIN ENTRYPOINT
# ===========================================================================
def _expected_tex_paths(tex_dir: str) -> dict[str, dict[str, str]]:
    return {
        "cnc": {
            "enc_alb": os.path.join(tex_dir, "cnc_enclosure_alb.png"),
            "enc_orm": os.path.join(tex_dir, "cnc_enclosure_orm.png"),
            "enc_nrm": os.path.join(tex_dir, "cnc_enclosure_nrm.png"),
            "met_alb": os.path.join(tex_dir, "cnc_machinery_alb.png"),
            "met_orm": os.path.join(tex_dir, "cnc_machinery_orm.png"),
            "met_nrm": os.path.join(tex_dir, "cnc_machinery_nrm.png"),
            "gl_rgba": os.path.join(tex_dir, "cnc_safety_glass_rgba.png"),
            "gl_orm":  os.path.join(tex_dir, "cnc_safety_glass_orm.png"),
            "gl_nrm":  os.path.join(tex_dir, "cnc_safety_glass_nrm.png"),
            "hmi_emit": os.path.join(tex_dir, "_gdi_cnc_hmi_emissive.png"),
        },
        "shop": {
            "paint_alb": os.path.join(tex_dir, "shop_paint_alb.png"),
            "paint_orm": os.path.join(tex_dir, "shop_paint_orm.png"),
            "paint_nrm": os.path.join(tex_dir, "shop_paint_nrm.png"),
            "met_alb":   os.path.join(tex_dir, "shop_steelstone_alb.png"),
            "met_orm":   os.path.join(tex_dir, "shop_steelstone_orm.png"),
            "met_nrm":   os.path.join(tex_dir, "shop_steelstone_nrm.png"),
            "gl_rgba":   os.path.join(tex_dir, "grinder_glass_rgba.png"),
            "gl_orm":    os.path.join(tex_dir, "grinder_glass_orm.png"),
            "gl_nrm":    os.path.join(tex_dir, "grinder_glass_nrm.png"),
        },
        "kiln": {
            "ch_alb":    os.path.join(tex_dir, "kiln_chassis_alb.png"),
            "ch_orm":    os.path.join(tex_dir, "kiln_chassis_orm.png"),
            "ch_nrm":    os.path.join(tex_dir, "kiln_chassis_nrm.png"),
            "ref_alb":   os.path.join(tex_dir, "kiln_refractory_alb.png"),
            "ref_orm":   os.path.join(tex_dir, "kiln_refractory_orm.png"),
            "ref_nrm":   os.path.join(tex_dir, "kiln_refractory_nrm.png"),
            "gl_rgba":   os.path.join(tex_dir, "kiln_quartz_glass_rgba.png"),
            "gl_orm":    os.path.join(tex_dir, "kiln_quartz_glass_orm.png"),
            "gl_nrm":    os.path.join(tex_dir, "kiln_quartz_glass_nrm.png"),
            "glow_emit": os.path.join(tex_dir, "_gdi_kiln_glow_pid.png"),
        },
        "pottery": {
            "hw_alb":   os.path.join(tex_dir, "pottery_hw_alb.png"),
            "hw_orm":   os.path.join(tex_dir, "pottery_hw_orm.png"),
            "hw_nrm":   os.path.join(tex_dir, "pottery_hw_nrm.png"),
            "clay_alb": os.path.join(tex_dir, "pottery_clay_alb.png"),
            "clay_orm": os.path.join(tex_dir, "pottery_clay_orm.png"),
            "clay_nrm": os.path.join(tex_dir, "pottery_clay_nrm.png"),
        },
    }


def main() -> None:
    print("[BASEMENT HERO] Pure-Gemini-Neon H1 Nadya CNC & H3 Mei 1350C Kiln Hall Pass (Blender 5.3.1)")
    expected = _expected_tex_paths(TEX_DIR)
    all_exist = all(os.path.exists(p) for grp in expected.values() for p in grp.values())
    if "--refresh-tex" in sys.argv or not all_exist:
        tex_all = tex_synth_basement.generate_all(TEX_DIR)
    else:
        print(f"[BASEMENT HERO] Reusing cached 2K PBR textures in {TEX_DIR} (pass --refresh-tex to regenerate)")
        tex_all = expected

    manifest = {
        "pass": "basement_hero_halls",
        "generator": "build_basement_hero_halls.py",
        "blender_version": bpy.app.version_string,
        "props": {},
    }
    manifest["props"]["lab_h1_nadya_cnc_5axis"]     = build_nadya_cnc_5axis(tex_all["cnc"])
    manifest["props"]["lab_h1_shop_grinder_drill"]  = build_shop_grinder_drill(tex_all["shop"])
    manifest["props"]["lab_h3_mei_basalt_kiln"]     = build_mei_basalt_kiln(tex_all["kiln"])
    manifest["props"]["lab_h3_mei_pottery_station"] = build_mei_pottery_station(tex_all["pottery"])

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[BASEMENT HERO] Wrote manifest -> {MANIFEST_PATH}")
    print("[BASEMENT HERO] ALL 4 BASEMENT HALL CENTERPIECE GLBs BUILT & AUDITED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
