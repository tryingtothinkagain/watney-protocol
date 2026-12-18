"""
build_h2_neighbor_labs.py — Pure-Gemini-Neon H2 Science Labs Hero Pass (Blender 5.3.1)

Sculpts 3 museum-grade H2 Basement Neighbor Lab Hero Station GLBs strictly inside:
  C:\\Users\\Samuel\\.gemini\\antigravity\\brain\\5cd257d6-8992-49f6-bd17-57ade1d62bb6\\scratch\\basement_hero_h2_labs\\

  1. lab_h2_keiko_synbio_bench.glb    (1.85 W x 0.82 D x 1.85 H, y_min=0.0000, <=10,000 tris, <=4 mats)
     - Glass subnode   : Keiko_LabGlass    (cast_shadow = OFF)
     - Emissive subnode: CultureEmissive   (cast_shadow = OFF)
  2. lab_h2_tessa_icp_assay_bench.glb (1.85 W x 0.82 D x 1.72 H, y_min=0.0000, <=10,000 tris, <=4 mats)
     - Glass subnode   : Tessa_LabGlass    (cast_shadow = OFF)
     - Emissive subnode: PlasmaEmissive    (cast_shadow = OFF)
  3. lab_h2_kwame_petrology_bench.glb (1.85 W x 0.82 D x 1.68 H, y_min=0.0000, <=10,000 tris, <=4 mats)
     - Glass subnode   : Kwame_LabGlass    (cast_shadow = OFF)
     - Emissive subnode: ScopeLightEmissive(cast_shadow = OFF)

ZERO repository files edited. ZERO AI image generation. MikkTSpace tangents exported.
Run with Blender 5.3.1:
  & "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python build_h2_neighbor_labs.py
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

import tex_synth_h2_labs as txs
from tex_synth_h2_labs import UV_KEIKO, UV_TESSA, UV_KWAME

OUT_DIR = SCRIPT_DIR
TEX_DIR = os.path.join(OUT_DIR, "textures")
MANIFEST_PATH = os.path.join(OUT_DIR, "manifest.json")

MAX_TRIS = 10000
MAX_MATS = 4

# Shared exact bench footprint (Godot meters: +X right, +Y up, +Z front)
BENCH_W = 1.850
BENCH_D = 0.820
HALF_W = BENCH_W * 0.5   # 0.925
HALF_D = BENCH_D * 0.5   # 0.410
Y_TOP = 0.900


# ===========================================================================
# GODOT <-> BLENDER COORDINATE SYSTEM
#   Godot (+X right, +Y up, +Z front)
#   Blender (+X right, +Y back/-Z_g, +Z up/+Y_g)
#   gvec(gx, gy, gz) = (gx, -gz, gy), det = +1 -> right-handed winding preserved!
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
# BLENDER 5.3.1 PBR MATERIAL BUILDERS (glTF 2.0 Packed 2K ORM + AO + Normal)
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


def make_glass_mat(name: str, rgba_path: str, roughness: float = 0.045, ior: float = 1.48) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.82
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.03

    t_gl = nt.nodes.new("ShaderNodeTexImage")
    t_gl.image = _load_packed(rgba_path, "sRGB")
    nt.links.new(t_gl.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_gl.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_tex_mat(name: str, emit_path: str, strength: float = 2.0, roughness: float = 0.42) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    bsdf.inputs["Emission Strength"].default_value = strength

    t_em = nt.nodes.new("ShaderNodeTexImage")
    t_em.image = _load_packed(emit_path, "sRGB")
    nt.links.new(t_em.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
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
    """p0=BL, p1=BR, p2=TR, p3=TL facing +Z (outward normal right-handed!)."""
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    vs = [bm.verts.new(xf @ gvec(*p)) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.material_index = mat_idx
    f.smooth = smooth
    for lp, t in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
        lp[uv].uv = t
    return f


def add_front_panel(bm: bmesh.types.BMesh, w: float, h: float, mat_idx: int,
                    uv_rect: tuple[float, float, float, float], xf: Matrix) -> bmesh.types.BMFace:
    """Centered upright graphic decal/screen/faceplate quad facing local +Z (right-side-up L->R!)."""
    hw, hh = w * 0.5, h * 0.5
    return add_quad_godot(bm, (-hw, -hh, 0.0), (hw, -hh, 0.0), (hw, hh, 0.0), (-hw, hh, 0.0),
                          mat_idx, uv_rect, xf, smooth=False)


def add_front_disc(bm: bmesh.types.BMesh, radius: float, segs: int, mat_idx: int,
                   uv_rect: tuple[float, float, float, float], xf: Matrix) -> bmesh.types.BMFace:
    """Circular upright disc facing +Z with clean radial UV mapping (ideal for pressure gauges!)."""
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    ur, vr = (u1 - u0) * 0.48, (v1 - v0) * 0.48
    verts = []
    uvs = []
    for k in range(segs):
        ang = (k / segs) * math.tau
        gx = radius * math.cos(ang)
        gy = radius * math.sin(ang)
        verts.append(bm.verts.new(xf @ gvec(gx, gy, 0.0)))
        uvs.append((uc + math.cos(ang) * ur, vc + math.sin(ang) * vr))
    f = bm.faces.new(verts)
    f.material_index = mat_idx
    f.smooth = False
    for lp, t in zip(f.loops, uvs):
        lp[uv].uv = t
    return f


def add_top_panel(bm: bmesh.types.BMesh, w: float, d: float, mat_idx: int,
                  uv_rect: tuple[float, float, float, float], xf: Matrix) -> bmesh.types.BMFace:
    """Centered horizontal decal/clipboard/keyboard/dial quad facing local +Y (readable from +Z!)."""
    hw, hd = w * 0.5, d * 0.5
    # Bottom edge is +Z (closest to viewer), top edge is -Z (farthest), L=-X, R=+X -> normal +Y!
    return add_quad_godot(bm, (-hw, 0.0, +hd), (+hw, 0.0, +hd), (+hw, 0.0, -hd), (-hw, 0.0, -hd),
                          mat_idx, uv_rect, xf, smooth=False)


def add_cyl_label_arc(bm: bmesh.types.BMesh, radius: float, y_bot: float, y_top: float,
                      arc_deg: float, segs: int, mat_idx: int,
                      uv_rect: tuple[float, float, float, float], xf: Matrix,
                      center_yaw_deg: float = 0.0) -> list[bmesh.types.BMFace]:
    """Curved wraparound cylindrical label centered at +Z (center_yaw_deg=0), L->R readable, right-side-up!"""
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du = u1 - u0
    arc_rad = math.radians(arc_deg)
    cyaw = math.radians(center_yaw_deg)
    bot_v, top_v = [], []
    for i in range(segs + 1):
        s = i / segs
        ang = cyaw + (s - 0.5) * arc_rad
        gx = radius * math.sin(ang)
        gz = radius * math.cos(ang)
        bot_v.append(bm.verts.new(xf @ gvec(gx, y_bot, gz)))
        top_v.append(bm.verts.new(xf @ gvec(gx, y_top, gz)))
    faces = []
    for i in range(segs):
        ua = u0 + (i / segs) * du
        ub = u0 + ((i + 1) / segs) * du
        f = bm.faces.new((bot_v[i], bot_v[i + 1], top_v[i + 1], top_v[i]))
        f.material_index = mat_idx
        f.smooth = True
        for lp, t in zip(f.loops, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)]):
            lp[uv].uv = t
        faces.append(f)
    return faces


def add_lathe_y(bm: bmesh.types.BMesh, profile_ry: list[tuple[float, float]], segs: int,
                mat_idx: int, uv_rect: tuple[float, float, float, float], xf: Matrix,
                smooth: bool = True) -> list[bmesh.types.BMFace]:
    """Lathe profile_ry = [(r, y_godot), ...] around Godot +Y axis (ascending outer wall -> outward normals!)."""
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    ys = [p[1] for p in profile_ry]
    ymin, ymax = min(ys), max(ys)
    yr = max(ymax - ymin, 1e-5)
    v_coords = [(p[1] - ymin) / yr for p in profile_ry]

    rings = []
    for r, y in profile_ry:
        if r <= 1e-5:
            rings.append([bm.verts.new(xf @ gvec(0.0, y, 0.0))])
        else:
            ring = []
            for j in range(segs):
                th = (j / segs) * math.tau
                ring.append(bm.verts.new(xf @ gvec(r * math.cos(th), y, r * math.sin(th))))
            rings.append(ring)

    faces = []
    for i in range(len(profile_ry) - 1):
        rA, rB = rings[i], rings[i + 1]
        vtA = v0 + (0.02 + 0.96 * v_coords[i]) * dv
        vtB = v0 + (0.02 + 0.96 * v_coords[i + 1]) * dv
        if len(rA) == 1 and len(rB) == 1:
            continue
        elif len(rA) == 1:
            vc = rA[0]
            for j in range(segs):
                jn = (j + 1) % segs
                ua = u0 + (0.02 + 0.96 * (j / segs)) * du
                ub = u0 + (0.02 + 0.96 * ((j + 1) / segs)) * du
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
                ua = u0 + (0.02 + 0.96 * (j / segs)) * du
                ub = u0 + (0.02 + 0.96 * ((j + 1) / segs)) * du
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
                ua = u0 + (0.02 + 0.96 * (j / segs)) * du
                ub = u0 + (0.02 + 0.96 * ((j + 1) / segs)) * du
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
                  cap_start: bool = True, cap_end: bool = True, smooth: bool = True) -> list[bmesh.types.BMFace]:
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    n = len(pts_g)
    r_list = [float(radii)] * n if isinstance(radii, (int, float)) else [float(r) for r in radii]
    bpts = [xf @ gvec(*p) if xf is not None else gvec(*p) for p in pts_g]

    tans = []
    for i in range(n):
        t = (bpts[1] - bpts[0]) if i == 0 else ((bpts[-1] - bpts[-2]) if i == n - 1 else (bpts[i + 1] - bpts[i - 1]))
        tans.append(t.normalized())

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
            ring.append(bm.verts.new(bpts[i] + n_vec * (math.cos(th) * r) + b_vec * (math.sin(th) * r)))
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


def eval_bezier(p0, p1, p2, p3, steps: int) -> list[tuple[float, float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        pts.append((
            mt**3 * p0[0] + 3*mt**2*t * p1[0] + 3*mt*t**2 * p2[0] + t**3 * p3[0],
            mt**3 * p0[1] + 3*mt**2*t * p1[1] + 3*mt*t**2 * p2[1] + t**3 * p3[1],
            mt**3 * p0[2] + 3*mt**2*t * p1[2] + 3*mt*t**2 * p2[2] + t**3 * p3[2],
        ))
    return pts


def add_sliced_core_x(bm: bmesh.types.BMesh, length: float, radius: float, segs: int,
                      mat_idx: int, uv_rect: tuple[float, float, float, float],
                      xf: Matrix, slice_tilt_deg: float = 38.0) -> list[bmesh.types.BMFace]:
    """
    Sculpts a sliced cylindrical Mars drill core (aligned along local X, length L, diameter 2*radius)
    with a curved drilled exterior arc (~220 deg) and a crisp flat saw-cut longitudinal face tilted
    toward +Y/+Z so geological mineral banding and vesicles shine toward the viewer!
    """
    uv = _uv_layer(bm)
    u0, v0, u1, v1 = uv_rect
    du, dv = u1 - u0, v1 - v0
    hl = length * 0.5
    tilt = math.radians(slice_tilt_deg)
    # Cross-section in (Y, Z): flat cut plane normal points toward (cos(tilt), sin(tilt)) in (+Y, +Z)!
    # Arc spans from a0 to a1 around the back/bottom so the flat chord faces (+Y, +Z)!
    cut_center = tilt  # angle from +Y toward +Z
    half_gap = math.radians(68.0)
    a_start = cut_center + half_gap
    a_end = cut_center + math.tau - half_gap

    ring_l, ring_r = [], []
    # Build points around perimeter in counter-clockwise order looking from +X
    for k in range(segs + 1):
        ang = a_start + (k / segs) * (a_end - a_start)
        gy = radius * math.cos(ang)
        gz = radius * math.sin(ang)
        ring_l.append(bm.verts.new(xf @ gvec(-hl, gy, gz)))
        ring_r.append(bm.verts.new(xf @ gvec(+hl, gy, gz)))

    n = len(ring_l)
    faces = []
    # Curved exterior wall + flat saw-cut face (last segment wraps ring[n-1] -> ring[0])
    for k in range(n):
        kn = (k + 1) % n
        is_flat = (k == n - 1)
        va = v0 + (0.04 + 0.92 * (k / n)) * dv
        vb = v0 + (0.04 + 0.92 * ((k + 1) / n)) * dv
        # Outward winding
        f = bm.faces.new((ring_l[k], ring_r[k], ring_r[kn], ring_l[kn]))
        f.material_index = mat_idx
        f.smooth = not is_flat
        if is_flat:
            # Give the flat saw-cut face a wide generous UV strip showing full mineral grain!
            for lp, t in zip(f.loops, [(u0 + 0.04*du, v0 + 0.15*dv), (u1 - 0.04*du, v0 + 0.15*dv),
                                       (u1 - 0.04*du, v1 - 0.15*dv), (u0 + 0.04*du, v1 - 0.15*dv)]):
                lp[uv].uv = t
        else:
            for lp, t in zip(f.loops, [(u0 + 0.04*du, va), (u1 - 0.04*du, va),
                                       (u1 - 0.04*du, vb), (u0 + 0.04*du, vb)]):
                lp[uv].uv = t
        faces.append(f)

    # Left & right end caps
    fl = bm.faces.new(list(reversed(ring_l)))
    fl.material_index = mat_idx
    fl.smooth = False
    for lp in fl.loops:
        lp[uv].uv = (u0 + 0.12*du, v0 + 0.5*dv)
    fr = bm.faces.new(ring_r)
    fr.material_index = mat_idx
    fr.smooth = False
    for lp in fr.loops:
        lp[uv].uv = (u1 - 0.12*du, v0 + 0.5*dv)
    faces.extend([fl, fr])
    return faces


def finalize_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material],
                      parent: bpy.types.Object | None = None,
                      recalc_normals: bool = False) -> bpy.types.Object:
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Triangulate all polygons for exact MikkTSpace tangents on glTF export!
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


def audit_and_export_glb(glb_path: str, root_name: str, expected_bounds: dict) -> dict:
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
        print(f"  {ns['name']:<32s} | {ns['tris']:5d} tris | mats={ns['materials']}")
    print(f"  TOTAL TRIS : {total_tris:,} / {MAX_TRIS:,}  |  TOTAL MATS: {len(used_mats)} / {MAX_MATS}")
    print(f"  GODOT AABB : min={aabb_min}  max={aabb_max}  size={size}")
    print("=" * 84)

    if total_tris > MAX_TRIS:
        raise RuntimeError(f"{glb_path}: tri count {total_tris} exceeds {MAX_TRIS}!")
    if len(used_mats) > MAX_MATS:
        raise RuntimeError(f"{glb_path}: material count {len(used_mats)} exceeds {MAX_MATS}!")
    if abs(aabb_min[1] - 0.0) > 0.0005:
        raise RuntimeError(f"{glb_path}: y_min={aabb_min[1]} is NOT floor-flush 0.0000!")
    if abs(size[0] - expected_bounds["w"]) > 0.004:
        raise RuntimeError(f"{glb_path}: width={size[0]} != {expected_bounds['w']}")
    if abs(size[2] - expected_bounds["d"]) > 0.004:
        raise RuntimeError(f"{glb_path}: depth={size[2]} != {expected_bounds['d']}")
    if abs(aabb_max[1] - expected_bounds["h"]) > 0.006:
        raise RuntimeError(f"{glb_path}: height={aabb_max[1]} != {expected_bounds['h']}")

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
# SHARED HEAVY WET-LAB / SCIENCE BENCH FRAME HELPER (y_min=0.0000, y_top=0.900)
# ===========================================================================
def add_lab_bench_shell(bm: bmesh.types.BMesh, m_bm: int,
                        uv_frame: tuple, uv_top: tuple, uv_dark: tuple, uv_ss: tuple,
                        backsplash_h: float = 0.095) -> None:
    """
    Constructs the exact 1.85 m x 0.82 m floor-flush lab bench skeleton:
    - 4 heavy powdercoat/extruded tubular C-legs + cross stretchers + rubber leveling pads (exact y=0.0000!)
    - Heavy 36mm beveled chemical-resistant epoxy/phenolic slab top (y=0.864..0.900, exact X±0.925, Z±0.410!)
    - Rear backsplash curb & power/utility raceway at Z=-0.410..-0.376!
    """
    # Exact floor-flush leveling pads (y = 0.0000 .. 0.022) + tubular legs (y = 0.022 .. 0.864)
    leg_xs = (-0.875, +0.875)
    leg_zs = (-0.355, +0.345)
    for lx in leg_xs:
        for lz in leg_zs:
            add_cyl_y(bm, 0.028, 0.024, 0.022, 10, m_bm, uv_dark, gmat_trs(lx, 0.0000, lz), smooth=True)
            add_box(bm, (0.044, 0.842, 0.044), m_bm, uv_frame, gmat_trs(lx, 0.022 + 0.421, lz), bevel=0.004)
        # Side lower & upper stretcher rails
        add_box(bm, (0.036, 0.040, 0.660), m_bm, uv_frame, gmat_trs(lx, 0.070, -0.005), bevel=0.003)
        add_box(bm, (0.038, 0.044, 0.660), m_bm, uv_frame, gmat_trs(lx, 0.838, -0.005), bevel=0.003)

    # Full-width top apron frame & rear lower stabilizer rail
    add_box(bm, (1.710, 0.046, 0.038), m_bm, uv_frame, gmat_trs(0.0, 0.838, +0.345), bevel=0.003)
    add_box(bm, (1.710, 0.046, 0.038), m_bm, uv_frame, gmat_trs(0.0, 0.838, -0.355), bevel=0.003)
    add_box(bm, (1.710, 0.042, 0.036), m_bm, uv_frame, gmat_trs(0.0, 0.085, -0.355), bevel=0.003)
    # Recessed dark service modesty backplate
    add_box(bm, (1.700, 0.720, 0.016), m_bm, uv_dark, gmat_trs(0.0, 0.460, -0.372))

    # Main heavy 36mm benchtop slab: EXACT X in [-0.925, +0.925], Y in [0.864, 0.900], Z in [-0.410, +0.410]
    add_box(bm, (BENCH_W, 0.036, BENCH_D), m_bm, uv_top, gmat_trs(0.0, Y_TOP - 0.018, 0.0), bevel=0.004)

    # Rear backsplash curb (flush at Z = -0.410) + recessed stainless utility outlet bar
    add_box(bm, (BENCH_W, backsplash_h, 0.032), m_bm, uv_top, gmat_trs(0.0, Y_TOP + backsplash_h * 0.5, -HALF_D + 0.016), bevel=0.003)
    add_box(bm, (1.680, 0.042, 0.012), m_bm, uv_ss, gmat_trs(0.0, Y_TOP + backsplash_h * 0.52, -HALF_D + 0.035), bevel=0.002)


def add_drawer_pedestal(bm: bmesh.types.BMesh, m_bm: int, x0: float, x1: float,
                        y_bot: float, y_top: float, z_back: float, z_front: float,
                        drawer_fracs: list[float], uv_body: tuple, uv_pull: tuple, uv_dark: tuple) -> None:
    """Builds a recessed steel laboratory drawer bank with separated chamfered drawer fronts & bar pulls."""
    w = x1 - x0
    cx = (x0 + x1) * 0.5
    h = y_top - y_bot
    cy = (y_bot + y_top) * 0.5
    d = z_front - z_back
    cz = (z_back + z_front) * 0.5
    # Main carcass box
    add_box(bm, (w, h, d - 0.022), m_bm, uv_body, gmat_trs(cx, cy, cz - 0.011), bevel=0.003)
    # Recessed toe kick plinth under cabinet (keeps visual weight grounded!)
    if y_bot <= 0.04:
        add_box(bm, (w - 0.02, y_bot, d - 0.06), m_bm, uv_dark, gmat_trs(cx, y_bot * 0.5, cz - 0.02))
    # Drawer faces from top to bottom
    gap = 0.008
    usable_h = h - gap * (len(drawer_fracs) + 1)
    y_cur = y_top - gap
    for frac in drawer_fracs:
        dh = usable_h * frac
        dy_c = y_cur - dh * 0.5
        add_box(bm, (w - 0.016, dh, 0.020), m_bm, uv_body, gmat_trs(cx, dy_c, z_front - 0.010), bevel=0.003)
        # Brushed stainless full-grip bar pull (protrudes +0.024 -> stays inside Z <= +0.39!)
        pw = min(w * 0.48, 0.22)
        py = dy_c + dh * 0.22 if dh > 0.16 else dy_c
        add_box(bm, (pw, 0.012, 0.010), m_bm, uv_pull, gmat_trs(cx, py, z_front + 0.019), bevel=0.002)
        add_box(bm, (0.012, 0.012, 0.018), m_bm, uv_dark, gmat_trs(cx - pw*0.42, py, z_front + 0.009))
        add_box(bm, (0.012, 0.012, 0.018), m_bm, uv_dark, gmat_trs(cx + pw*0.42, py, z_front + 0.009))
        y_cur -= (dh + gap)


# ===========================================================================
# HERO GLB 1: lab_h2_keiko_synbio_bench.glb (1.85 W x 0.82 D x 1.85 H)
# ===========================================================================
def build_keiko_synbio_bench(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_bm = make_pbr_mat("Mat_Keiko_BenchSteelEpoxy_2K", tex["keiko_bm_alb"], tex["keiko_bm_orm"], tex["keiko_bm_nrm"], nrm_str=0.85)
    mat_pr = make_pbr_mat("Mat_Keiko_LabPropsLabels_2K", tex["keiko_pr_alb"], tex["keiko_pr_orm"], tex["keiko_pr_nrm"], nrm_str=0.80)
    mat_gl = make_glass_mat("Mat_Keiko_LabGlass", tex["keiko_glass_rgba"], roughness=0.04, ior=1.47)
    mat_em = make_emissive_tex_mat("Mat_Keiko_CultureEmissive", tex["keiko_emit_rgb"], strength=1.42, roughness=0.35)
    mats = [mat_bm, mat_pr, mat_gl, mat_em]
    M_BM, M_PR, M_GL, M_EM = 0, 1, 2, 3

    root = bpy.data.objects.new("KeikoSynbioBench_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_body = bmesh.new()
    bm_glass = bmesh.new()
    bm_emit = bmesh.new()

    # 1. HEAVY WET-LAB BENCH SHELL (y_min=0.0000, y_top=0.900)
    add_lab_bench_shell(bm_body, M_BM, UV_KEIKO["STEEL"], UV_KEIKO["EPOXY"], UV_KEIKO["DARK_ANOD"], UV_KEIKO["BRUSH_SS"])

    # 2. UNDER-BENCH SAMPLE REFRIGERATOR (Left: X -0.84..-0.20, Y 0.025..0.815)
    fx0, fx1 = -0.84, -0.20
    fcx = (fx0 + fx1) * 0.5
    add_box(bm_body, (0.64, 0.785, 0.65), M_BM, UV_KEIKO["STEEL"], gmat_trs(fcx, 0.418, -0.01), bevel=0.006)
    # Recessed black magnetic door gasket seam + protruding insulated door
    add_box(bm_body, (0.61, 0.62, 0.018), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(fcx, 0.485, +0.320))
    add_box(bm_body, (0.625, 0.635, 0.042), M_BM, UV_KEIKO["STEEL"], gmat_trs(fcx, 0.485, +0.346), bevel=0.006)
    # Fridge digital temp readout & bio-culture placard on door front (+Z)
    add_front_panel(bm_body, 0.28, 0.24, M_PR, UV_KEIKO["FRIDGE_UI"], gmat_trs(fcx - 0.06, 0.61, +0.369))
    # Tiny glowing green fridge status LED strip
    add_box(bm_emit, (0.045, 0.008, 0.005), M_EM, UV_KEIKO["EMIT_STATUS"], gmat_trs(fcx + 0.14, 0.745, +0.369))
    # Vertical brushed stainless fridge handle (stays cleanly inside Z <= +0.398!)
    add_box(bm_body, (0.016, 0.34, 0.014), M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(fx1 - 0.055, 0.51, +0.390), bevel=0.003)
    add_box(bm_body, (0.016, 0.018, 0.024), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(fx1 - 0.055, 0.66, +0.376))
    add_box(bm_body, (0.016, 0.018, 0.024), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(fx1 - 0.055, 0.36, +0.376))
    # Bottom louvered compressor vent panel
    add_box(bm_body, (0.61, 0.125, 0.014), M_BM, UV_KEIKO["LOUVER"], gmat_trs(fcx, 0.095, +0.325))

    # 3. UNDER-BENCH 4-DRAWER REAGENT CABINET (Right: X +0.32..+0.84)
    add_drawer_pedestal(bm_body, M_BM, +0.32, +0.84, 0.025, 0.815, -0.33, +0.355,
                        [0.18, 0.22, 0.28, 0.32], UV_KEIKO["STEEL"], UV_KEIKO["BRUSH_SS"], UV_KEIKO["DARK_ANOD"])

    # 4. LEFT HALF: 3-COLUMN ILLUMINATED PHOTOBIOREACTOR & CULTURE RACK (X -0.88..-0.24, rises to EXACT y=1.850!)
    rx0, rx1 = -0.88, -0.24
    rcx = (rx0 + rx1) * 0.5
    rz_c = -0.11
    # Heavy anodized steel base plinth & rear frame stanchions rising to EXACT y = 1.850 m!
    add_box(bm_body, (0.62, 0.044, 0.34), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(rcx, Y_TOP + 0.022, rz_c), bevel=0.004)
    for sx in (rx0 + 0.022, rx1 - 0.022):
        add_box(bm_body, (0.032, 0.906, 0.032), M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(sx, Y_TOP + 0.044 + 0.453, rz_c - 0.12), bevel=0.003)
        # Forward cantilever top arms holding the upper retention bar (top edge EXACT y = 1.850!)
        add_box(bm_body, (0.032, 0.032, 0.24), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(sx, 1.850 - 0.016, rz_c - 0.02), bevel=0.003)
    # Top retention header bridge (exact top at y = 1.8500!)
    add_box(bm_body, (0.62, 0.036, 0.095), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(rcx, 1.850 - 0.018, rz_c), bevel=0.004)
    # Rear dark reflective backing behind the 3 columns + sleek vertical emerald-accent LED strips!
    add_box(bm_body, (0.56, 0.72, 0.026), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(rcx, Y_TOP + 0.44, rz_c - 0.138), bevel=0.003)
    for lx_off in (-0.19, 0.0, +0.19):
        add_box(bm_emit, (0.018, 0.64, 0.006), M_EM, UV_KEIKO["EMIT_HOOD_LED"], gmat_trs(rcx + lx_off, Y_TOP + 0.44, rz_c - 0.123))

    # 3 Tall Illuminated Borosilicate Photobioreactor Columns (Keiko_LabGlass + inner glowing emerald CultureEmissive!)
    col_xs = (rcx - 0.19, rcx, rcx + 0.19)
    col_y0 = Y_TOP + 0.044
    col_h = 0.770
    for idx, cx_col in enumerate(col_xs):
        # Bottom stainless clamp base + top machined sealing cap with brass sparge port
        add_cyl_y(bm_body, 0.072, 0.070, 0.034, 18, M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(cx_col, col_y0, rz_c))
        add_cyl_y(bm_body, 0.072, 0.068, 0.036, 18, M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(cx_col, col_y0 + col_h - 0.036, rz_c))
        add_cyl_y(bm_body, 0.014, 0.012, 0.048, 10, M_BM, UV_KEIKO["BRASS"], gmat_trs(cx_col, col_y0 + col_h, rz_c))
        # Outer borosilicate glass cylinder (Keiko_LabGlass!)
        add_cyl_y(bm_glass, 0.064, 0.064, col_h - 0.068, 22, M_GL, UV_KEIKO["GLASS_CLEAR"],
                  gmat_trs(cx_col, col_y0 + 0.034, rz_c), cap_bot=False, cap_top=False, smooth=True)
        # Inner glowing emerald-green microalgae / Bryum nutrient column (CultureEmissive!)
        fill_h = 0.58 + 0.04 * ((idx + 1) % 3 - 1)
        add_cyl_y(bm_emit, 0.056, 0.056, fill_h, 18, M_EM, UV_KEIKO["EMIT_CULTURE"],
                  gmat_trs(cx_col, col_y0 + 0.036, rz_c), cap_bot=True, cap_top=True, smooth=True)
        # Internal thin stainless sparge dip-tube visible along column edge
        add_cyl_y(bm_body, 0.004, 0.004, col_h - 0.06, 6, M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(cx_col + 0.022, col_y0 + 0.04, rz_c + 0.012))

    # Brass Air-Sparge Manifold + Peristaltic Pump Head + 3 Needle Valves + Pressure Gauge + Sweeping Silicone Tubes!
    mz = rz_c + 0.255
    # Peristaltic pump compact housing front-left of reactor
    add_box(bm_body, (0.14, 0.12, 0.13), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(rx0 + 0.09, Y_TOP + 0.06, mz + 0.02), bevel=0.005)
    add_cyl_y(bm_body, 0.042, 0.042, 0.034, 14, M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(rx0 + 0.09, Y_TOP + 0.065, mz + 0.086, rx_deg=90.0))
    # Horizontal machined Brass Manifold bar with 3 vertical needle valves & circular gauge
    add_box(bm_body, (0.42, 0.030, 0.032), M_BM, UV_KEIKO["BRASS"], gmat_trs(rcx + 0.08, Y_TOP + 0.032, mz), bevel=0.004)
    for vx in col_xs:
        vx_m = max(rx0 + 0.20, vx)
        add_cyl_y(bm_body, 0.010, 0.008, 0.046, 10, M_BM, UV_KEIKO["BRASS"], gmat_trs(vx_m, Y_TOP + 0.046, mz))
        add_cyl_y(bm_body, 0.016, 0.016, 0.012, 10, M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(vx_m, Y_TOP + 0.086, mz))
        # Sweeping silicone peristaltic air-sparge tube from brass manifold up to bioreactor top barb!
        tpts = eval_bezier(
            (vx_m, Y_TOP + 0.055, mz - 0.012),
            (vx_m - 0.03, Y_TOP + 0.56, mz - 0.06),
            (vx + 0.02, col_y0 + col_h + 0.12, rz_c + 0.09),
            (vx, col_y0 + col_h + 0.042, rz_c),
            steps=9,
        )
        add_tube_path(bm_body, tpts, 0.0052, 7, M_BM, UV_KEIKO["SILICONE"])
    # Circular brass pressure gauge mounted on manifold right end (true circular disc dial!)
    add_cyl_y(bm_body, 0.033, 0.033, 0.022, 16, M_BM, UV_KEIKO["BRASS"], gmat_trs(rcx + 0.25, Y_TOP + 0.074, mz, rx_deg=90.0))
    add_front_disc(bm_body, 0.029, 16, M_PR, UV_KEIKO["GAUGE"], gmat_trs(rcx + 0.25, Y_TOP + 0.074, mz + 0.0235))

    # 5. CENTER: SLEEK COMPACT LAMINAR-FLOW STERILE CULTURE HOOD (X -0.20..+0.39, Y 0.900..1.66)
    hx0, hx1 = -0.20, +0.39
    hcx = (hx0 + hx1) * 0.5
    hw = hx1 - hx0  # 0.59 m
    hz_back, hz_front = -0.35, +0.27
    hcz = (hz_back + hz_front) * 0.5
    hd = hz_front - hz_back  # 0.62 m
    # Stainless sterile workdeck tray (y = 0.900..0.924)
    add_box(bm_body, (hw, 0.024, hd), M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(hcx, Y_TOP + 0.012, hcz), bevel=0.003)
    # Rear HEPA plenum wall (brushed steel exterior + recessed dark perforated HEPA filter grille inside!)
    add_box(bm_body, (hw, 0.74, 0.085), M_BM, UV_KEIKO["STEEL"], gmat_trs(hcx, Y_TOP + 0.38, hz_back + 0.042), bevel=0.004)
    add_box(bm_body, (hw - 0.06, 0.52, 0.014), M_BM, UV_KEIKO["LOUVER"], gmat_trs(hcx, Y_TOP + 0.295, hz_back + 0.088))
    for sx in (hx0 + 0.014, hx1 - 0.014):
        add_box(bm_body, (0.026, 0.74, hd - 0.06), M_BM, UV_KEIKO["STEEL"], gmat_trs(sx, Y_TOP + 0.38, hcz - 0.02), bevel=0.003)
        # Inner brushed stainless reflection liner inside side cheeks (prevents white blowout!)
        in_x = sx + (0.014 if sx < hcx else -0.014)
        add_box(bm_body, (0.005, 0.52, hd - 0.14), M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(in_x, Y_TOP + 0.295, hcz - 0.02))
    # Upper HEPA filter hood canopy (y = 1.48..1.66)
    add_box(bm_body, (hw, 0.185, hd - 0.05), M_BM, UV_KEIKO["STEEL"], gmat_trs(hcx, Y_TOP + 0.665, hcz - 0.025), bevel=0.006)
    # Crisp Laminar-Flow Control Fascia Panel facing +Z on hood header!
    add_front_panel(bm_body, hw - 0.05, 0.145, M_PR, UV_KEIKO["HOOD_PANEL"], gmat_trs(hcx, Y_TOP + 0.665, hz_front - 0.048))
    # Overhead sterile LED diffuser bar inside hood (CultureEmissive!)
    add_box(bm_emit, (hw - 0.09, 0.012, 0.042), M_EM, UV_KEIKO["EMIT_HOOD_LED"], gmat_trs(hcx, Y_TOP + 0.568, hcz + 0.06))
    # Angled clear borosilicate glass sash window (Keiko_LabGlass!), raised 22cm for hands-in access!
    add_box(bm_glass, (hw - 0.04, 0.33, 0.007), M_GL, UV_KEIKO["GLASS_CLEAR"], gmat_trs(hcx, Y_TOP + 0.405, hz_front - 0.025, rx_deg=8.0))
    # Stainless bottom sash handle grip bar
    add_box(bm_body, (hw - 0.05, 0.016, 0.016), M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(hcx, Y_TOP + 0.242, hz_front + 0.002), bevel=0.002)

    # Inside Hood Contents (on stainless deck y = 0.924):
    deck_y = Y_TOP + 0.024
    # (a) 2 Neat Stacks of Agar Petri Dishes (4 dishes + 3 dishes) with Bryum colonies & glass lids!
    for sx_p, sz_p, count in ((hcx - 0.18, hcz + 0.08, 4), (hcx - 0.06, hcz + 0.12, 3)):
        for pi in range(count):
            py = deck_y + pi * 0.016
            add_cyl_y(bm_body, 0.042, 0.042, 0.007, 14, M_PR, UV_KEIKO["AGAR_MOSS"], gmat_trs(sx_p, py + 0.001, sz_p))
            add_cyl_y(bm_glass, 0.045, 0.046, 0.014, 14, M_GL, UV_KEIKO["GLASS_CLEAR"], gmat_trs(sx_p, py, sz_p))
    # (b) Micropipette Carousel Stand + 3 Precision Color-Coded Micropipettes!
    px_c, pz_c = hcx + 0.17, hcz - 0.05
    add_cyl_y(bm_body, 0.060, 0.054, 0.018, 14, M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(px_c, deck_y, pz_c))
    add_cyl_y(bm_body, 0.010, 0.010, 0.240, 10, M_BM, UV_KEIKO["BRUSH_SS"], gmat_trs(px_c, deck_y + 0.018, pz_c))
    add_cyl_y(bm_body, 0.052, 0.052, 0.014, 14, M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(px_c, deck_y + 0.248, pz_c))
    for k in range(3):
        ang = math.radians(k * 120.0 + 25.0)
        ppx = px_c + math.cos(ang) * 0.044
        ppz = pz_c + math.sin(ang) * 0.044
        add_cyl_y(bm_body, 0.003, 0.008, 0.11, 8, M_PR, UV_KEIKO["PIPETTE_POLY"], gmat_trs(ppx, deck_y + 0.08, ppz))
        add_cyl_y(bm_body, 0.010, 0.012, 0.095, 8, M_PR, UV_KEIKO["PIPETTE_POLY"], gmat_trs(ppx, deck_y + 0.19, ppz))
    # (c) 2 Glass Erlenmeyer Flasks (500 mL & 250 mL) with broth & foam stoppers!
    erlen_specs = [(hcx + 0.03, hcz - 0.10, 1.0, True), (hcx - 0.13, hcz - 0.11, 0.78, False)]
    for ex, ez, sc, is_green in erlen_specs:
        prof_f = [
            (0.0, 0.0), (0.048*sc, 0.0), (0.052*sc, 0.018*sc),
            (0.020*sc, 0.135*sc), (0.019*sc, 0.180*sc), (0.023*sc, 0.188*sc)
        ]
        add_lathe_y(bm_glass, prof_f, 16, M_GL, UV_KEIKO["GLASS_CLEAR"], gmat_trs(ex, deck_y, ez))
        if is_green:
            add_cyl_y(bm_emit, 0.045*sc, 0.032*sc, 0.062*sc, 14, M_EM, UV_KEIKO["EMIT_CULTURE"], gmat_trs(ex, deck_y + 0.004, ez))
        else:
            add_cyl_y(bm_body, 0.045*sc, 0.034*sc, 0.056*sc, 14, M_PR, UV_KEIKO["AMBER_TEA"], gmat_trs(ex, deck_y + 0.004, ez))
        add_cyl_y(bm_body, 0.016*sc, 0.019*sc, 0.036*sc, 10, M_PR, UV_KEIKO["PIPETTE_POLY"], gmat_trs(ex, deck_y + 0.172*sc, ez))

    # 6. RIGHT HALF: 5L COMPOST MINERAL-TEA EXTRACTION CARBOY (UNOBSTRUCTED!) + FILTRATION FUNNEL + STEREOMICROSCOPE
    # (a) 5L Amber-Tea Carboy (X +0.55, Z -0.02) -> 100% unobstructed view of "MINERAL TEA // N-P-K" from hero & closeup!
    cx_cb, cz_cb = +0.55, -0.02
    carboy_prof = [
        (0.0, 0.0), (0.105, 0.0), (0.116, 0.022), (0.116, 0.245),
        (0.095, 0.295), (0.044, 0.338), (0.044, 0.376), (0.050, 0.382)
    ]
    add_lathe_y(bm_glass, carboy_prof, 24, M_GL, UV_KEIKO["GLASS_AMBER"], gmat_trs(cx_cb, Y_TOP, cz_cb))
    add_cyl_y(bm_body, 0.108, 0.108, 0.232, 20, M_PR, UV_KEIKO["AMBER_TEA"], gmat_trs(cx_cb, Y_TOP + 0.006, cz_cb))
    # Crisp curved wraparound label "MINERAL TEA // N-P-K" facing +Z (r = 0.1185, angled slightly toward hero camera!)
    add_cyl_label_arc(bm_body, 0.1185, Y_TOP + 0.055, Y_TOP + 0.228, 122.0, 12, M_PR, UV_KEIKO["TEA_LABEL"],
                      gmat_trs(cx_cb, 0.0, cz_cb), center_yaw_deg=+12.0)
    # Bottom brass dispense spigot valve facing +Z
    add_cyl_y(bm_body, 0.011, 0.011, 0.052, 8, M_BM, UV_KEIKO["BRASS"], gmat_trs(cx_cb, Y_TOP + 0.036, cz_cb + 0.112, rx_deg=90.0))
    add_box(bm_body, (0.036, 0.008, 0.012), M_BM, UV_KEIKO["DARK_ANOD"], gmat_trs(cx_cb, Y_TOP + 0.052, cz_cb + 0.146))
    # Glass Filtration Funnel seated snugly into carboy neck + pure filter paper cone & dark compost bed!
    funnel_prof = [(0.018, 0.335), (0.020, 0.385), (0.094, 0.495), (0.098, 0.505)]
    add_lathe_y(bm_glass, funnel_prof, 20, M_GL, UV_KEIKO["GLASS_CLEAR"], gmat_trs(cx_cb, Y_TOP, cz_cb))
    add_cyl_y(bm_body, 0.019, 0.088, 0.098, 16, M_PR, (0.76, 0.22, 0.99, 0.49), gmat_trs(cx_cb, Y_TOP + 0.392, cz_cb))
    add_cyl_y(bm_body, 0.044, 0.078, 0.032, 14, M_PR, UV_KEIKO["AMBER_TEA"], gmat_trs(cx_cb, Y_TOP + 0.448, cz_cb))

    # (b) Binocular Stereomicroscope (Far-Right: X +0.80, Z +0.16, turned -18° toward operator -> ZERO carboy overlap!)
    xf_ms = gmat_trs(+0.80, Y_TOP, +0.16, ry_deg=-18.0)
    add_box(bm_body, (0.19, 0.036, 0.23), M_BM, UV_KEIKO["DARK_ANOD"], xf_ms @ Matrix.Translation(gvec(0.0, 0.018, 0.0)), bevel=0.008)
    # Petri dish with lush 3D sculpted Bryum moss specimen on stage!
    add_cyl_y(bm_glass, 0.048, 0.048, 0.012, 16, M_GL, UV_KEIKO["GLASS_CLEAR"], xf_ms @ Matrix.Translation(gvec(0.0, 0.036, +0.035)))
    add_lathe_y(bm_body, [(0.0, 0.002), (0.040, 0.002), (0.036, 0.014), (0.022, 0.022), (0.0, 0.024)],
                14, M_PR, UV_KEIKO["AGAR_MOSS"], xf_ms @ Matrix.Translation(gvec(0.0, 0.036, +0.035)))
    # Vertical focus pillar, rack arm, focus knobs, optical body & twin angled binocular eyepieces
    add_cyl_y(bm_body, 0.017, 0.017, 0.290, 12, M_BM, UV_KEIKO["BRUSH_SS"], xf_ms @ Matrix.Translation(gvec(0.0, 0.036, -0.076)))
    add_box(bm_body, (0.064, 0.052, 0.125), M_BM, UV_KEIKO["DARK_ANOD"], xf_ms @ Matrix.Translation(gvec(0.0, 0.210, -0.022)), bevel=0.006)
    add_cyl_y(bm_body, 0.022, 0.022, 0.108, 12, M_BM, UV_KEIKO["BRASS"], xf_ms @ Matrix.Translation(gvec(-0.054, 0.210, -0.050)) @ gmat_rot_z(-90.0))
    add_cyl_y(bm_body, 0.032, 0.040, 0.120, 14, M_BM, UV_KEIKO["STEEL"], xf_ms @ Matrix.Translation(gvec(0.0, 0.140, +0.032)))
    add_box(bm_body, (0.092, 0.060, 0.084), M_BM, UV_KEIKO["DARK_ANOD"], xf_ms @ Matrix.Translation(gvec(0.0, 0.285, +0.042)) @ gmat_rot_x(22.0), bevel=0.008)
    for ex_off in (-0.027, +0.027):
        add_cyl_y(bm_body, 0.014, 0.017, 0.082, 12, M_BM, UV_KEIKO["DARK_ANOD"], xf_ms @ Matrix.Translation(gvec(ex_off, 0.300, +0.066)) @ gmat_rot_x(48.0))
        add_cyl_y(bm_glass, 0.012, 0.012, 0.006, 10, M_GL, UV_KEIKO["GLASS_CLEAR"], xf_ms @ Matrix.Translation(gvec(ex_off, 0.356, +0.126)) @ gmat_rot_x(48.0))

    finalize_mesh_obj("Keiko_Synbio_Bench_Body", bm_body, mats, parent=root)
    finalize_mesh_obj("Keiko_LabGlass", bm_glass, mats, parent=root)
    finalize_mesh_obj("CultureEmissive", bm_emit, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h2_keiko_synbio_bench.glb")
    return audit_and_export_glb(out_glb, "KeikoSynbioBench_Root", {"w": 1.85, "d": 0.82, "h": 1.85})


# ===========================================================================
# HERO GLB 2: lab_h2_tessa_icp_assay_bench.glb (1.85 W x 0.82 D x 1.72 H)
# ===========================================================================
def build_tessa_icp_bench(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_bm = make_pbr_mat("Mat_Tessa_BenchCleanSteel_2K", tex["tessa_bm_alb"], tex["tessa_bm_orm"], tex["tessa_bm_nrm"], nrm_str=0.82)
    mat_pr = make_pbr_mat("Mat_Tessa_InstrumentsLabels_2K", tex["tessa_pr_alb"], tex["tessa_pr_orm"], tex["tessa_pr_nrm"], nrm_str=0.80)
    mat_gl = make_glass_mat("Mat_Tessa_LabGlass", tex["tessa_glass_rgba"], roughness=0.04, ior=1.48)
    mat_em = make_emissive_tex_mat("Mat_Tessa_PlasmaEmissive", tex["tessa_emit_rgb"], strength=1.42, roughness=0.52)
    mats = [mat_bm, mat_pr, mat_gl, mat_em]
    M_BM, M_PR, M_GL, M_EM = 0, 1, 2, 3

    root = bpy.data.objects.new("TessaIcpAssayBench_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_body = bmesh.new()
    bm_glass = bmesh.new()
    bm_emit = bmesh.new()

    # 1. CLEAN STEEL & CHEMICAL-RESISTANT LAB BENCH SHELL (y_min=0.0000, y_top=0.900)
    add_lab_bench_shell(bm_body, M_BM, UV_TESSA["LAB_WHITE"], UV_TESSA["CHEM_TOP"], UV_TESSA["GUNMETAL"], UV_TESSA["STAINLESS"])

    # 2. UNDER-BENCH ARGON CYLINDER CAGE + COMPRESSED ARGON TANK + WASTE CARBOY + RIGHT DRAWER CABINET
    # (a) Argon Cylinder Safety Cage (X -0.84..-0.44, Y 0.005..0.815)
    ax, az = -0.64, +0.02
    add_box(bm_body, (0.38, 0.022, 0.44), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(ax, 0.011, az), bevel=0.003)
    # 4 vertical cage posts + yellow/black hazard retaining straps
    for cx_o in (-0.175, +0.175):
        for cz_o in (-0.195, +0.195):
            add_box(bm_body, (0.022, 0.78, 0.022), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(ax + cx_o, 0.41, az + cz_o))
    add_box(bm_body, (0.37, 0.048, 0.016), M_BM, UV_TESSA["HAZARD_CAGE"], gmat_trs(ax, 0.50, az + 0.20))
    add_box(bm_body, (0.37, 0.048, 0.016), M_BM, UV_TESSA["HAZARD_CAGE"], gmat_trs(ax, 0.24, az + 0.20))
    # Tall High-Purity Compressed Argon Cylinder inside cage (y = 0.022..0.775)
    # Clean painted teal cylinder body (top half of ARGON_TEAL tile) + crisp non-mirrored wraparound stencil!
    argon_prof = [
        (0.0, 0.0), (0.112, 0.0), (0.115, 0.025), (0.115, 0.56),
        (0.095, 0.63), (0.042, 0.68), (0.032, 0.72), (0.0, 0.72)
    ]
    add_lathe_y(bm_body, argon_prof, 18, M_BM, (0.76, 0.39, 0.99, 0.495), gmat_trs(ax, 0.022, az))
    add_cyl_label_arc(bm_body, 0.1168, 0.275, 0.455, 118.0, 12, M_BM, (0.755, 0.255, 0.995, 0.372),
                      gmat_trs(ax, 0.0, az), center_yaw_deg=-10.0)
    # Brass regulator valve & twin gauges
    add_cyl_y(bm_body, 0.018, 0.018, 0.058, 10, M_BM, UV_TESSA["STAINLESS"], gmat_trs(ax, 0.735, az))
    add_cyl_y(bm_body, 0.024, 0.024, 0.018, 10, M_BM, UV_TESSA["STAINLESS"], gmat_trs(ax - 0.045, 0.775, az + 0.035, rx_deg=90.0))
    add_cyl_y(bm_body, 0.024, 0.024, 0.018, 10, M_BM, UV_TESSA["STAINLESS"], gmat_trs(ax + 0.045, 0.775, az + 0.035, rx_deg=90.0))

    # (b) Under-bench 10L HDPE Acid/Aqueous Waste Carboy (X -0.22, Z +0.04)
    wx, wz = -0.20, +0.06
    add_box(bm_body, (0.24, 0.34, 0.22), M_BM, UV_TESSA["HDPE_WASTE"], gmat_trs(wx, 0.172, wz), bevel=0.018)
    add_cyl_y(bm_body, 0.038, 0.038, 0.055, 12, M_BM, UV_TESSA["HDPE_WASTE"], gmat_trs(wx, 0.342, wz))
    # Waste drain tubing descending from benchtop underside into carboy cap
    wpts = eval_bezier((wx + 0.06, 0.855, wz - 0.08), (wx + 0.05, 0.64, wz - 0.04), (wx + 0.01, 0.46, wz), (wx, 0.39, wz), steps=7)
    add_tube_path(bm_body, wpts, 0.008, 7, M_BM, UV_TESSA["GUNMETAL"])

    # (c) Right Under-Bench 3-Drawer Accessories Cabinet (X +0.36..+0.84)
    add_drawer_pedestal(bm_body, M_BM, +0.36, +0.84, 0.025, 0.815, -0.33, +0.355,
                        [0.24, 0.32, 0.44], UV_TESSA["LAB_WHITE"], UV_TESSA["STAINLESS"], UV_TESSA["GUNMETAL"])

    # 3. CENTERPIECE: BENCHTOP ICP-OES 7-ION GEOCHEMICAL SPECTROMETER ("GEOCH-ICP-02 // 7-ION ASSAY")
    #    Footprint X -0.26..+0.34 (0.60 W), Z -0.35..+0.23 (0.58 D), Y 0.900..1.44 + Exhaust Chimney to EXACT 1.720!
    icx, icz = +0.04, -0.06
    # Base plinth feet & lower gunmetal instrument skirt
    add_box(bm_body, (0.58, 0.036, 0.54), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(icx, Y_TOP + 0.018, icz), bevel=0.005)
    # Main sculpted spectrometer chassis (off-white clean-room cowling)
    add_box(bm_body, (0.60, 0.495, 0.56), M_BM, UV_TESSA["LAB_WHITE"], gmat_trs(icx, Y_TOP + 0.282, icz), bevel=0.014)
    # Top ventilation deck plate
    add_box(bm_body, (0.52, 0.028, 0.46), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(icx, Y_TOP + 0.542, icz - 0.01), bevel=0.004)

    # Crisp 2K Spectrometer Faceplate ("GEOCH-ICP-02 // 7-ION ASSAY") on front (+Z = icz + 0.281)
    add_front_panel(bm_body, 0.56, 0.36, M_PR, UV_TESSA["ICP_FACE"], gmat_trs(icx, Y_TOP + 0.315, icz + 0.282))

    # Recessed Plasma-Torch Observation Window (3D dark cavity + horizontal quartz torch + RF load coil + glowing cyan-white argon plasma!)
    wx_p, wy_p, wz_p = icx, Y_TOP + 0.278, icz + 0.284
    # Deep chamfered dark bezel surround around viewport (leaves "COIL: 27.12 MHz" 100% crisp below!)
    add_box(bm_body, (0.194, 0.015, 0.030), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(wx_p, wy_p + 0.068, wz_p - 0.004), bevel=0.003)
    add_box(bm_body, (0.194, 0.015, 0.030), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(wx_p, wy_p - 0.068, wz_p - 0.004), bevel=0.003)
    add_box(bm_body, (0.015, 0.136, 0.030), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(wx_p - 0.092, wy_p, wz_p - 0.004), bevel=0.003)
    add_box(bm_body, (0.015, 0.136, 0.030), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(wx_p + 0.092, wy_p, wz_p - 0.004), bevel=0.003)
    # Dark anodized cavity backplate right behind the torch (eliminates flat cyan square washout!)
    add_box(bm_body, (0.174, 0.124, 0.008), M_BM, UV_TESSA["CHEM_TOP"], gmat_trs(wx_p, wy_p, wz_p - 0.016))
    # Horizontal translucent quartz plasma torch body (left -> center) + 4 metallic RF induction load-coil rings!
    add_cyl_y(bm_glass, 0.014, 0.014, 0.095, 14, M_GL, UV_TESSA["GLASS_VIAL"],
              gmat_trs(wx_p - 0.075, wy_p, wz_p - 0.003, rz_deg=-90.0))
    for ri in range(4):
        add_cyl_y(bm_body, 0.020, 0.020, 0.005, 14, M_BM, UV_TESSA["STAINLESS"],
                  gmat_trs(wx_p - 0.028 + ri * 0.011, wy_p, wz_p - 0.003, rz_deg=-90.0))
    # Sculpted glowing cyan-white argon plasma core & tapered tail flame (PlasmaEmissive!)
    add_lathe_y(bm_emit, [(0.0, 0.0), (0.012, 0.010), (0.021, 0.032), (0.017, 0.068), (0.007, 0.102), (0.0, 0.114)],
                16, M_EM, UV_TESSA["EMIT_PLASMA"], gmat_trs(wx_p - 0.026, wy_p, wz_p - 0.003, rz_deg=-90.0))
    # Protective UV-tinted quartz observation glass pane (Tessa_LabGlass!)
    add_box(bm_glass, (0.172, 0.122, 0.005), M_GL, UV_TESSA["GLASS_UV_PORT"], gmat_trs(wx_p, wy_p, wz_p + 0.010))

    # Brushed-Stainless Exhaust Chimney Stub with cooling collar rising cleanly to EXACT y = 1.720 m!
    add_cyl_y(bm_body, 0.088, 0.080, 0.032, 18, M_BM, UV_TESSA["GUNMETAL"], gmat_trs(icx, Y_TOP + 0.556, icz - 0.06))
    add_cyl_y(bm_body, 0.058, 0.058, 0.210, 18, M_BM, UV_TESSA["STAINLESS"], gmat_trs(icx, Y_TOP + 0.588, icz - 0.06))
    # Top heat-dissipation flanged lip at EXACT y = 1.7200!
    add_cyl_y(bm_body, 0.072, 0.072, 0.022, 18, M_BM, UV_TESSA["STAINLESS"], gmat_trs(icx, 1.720 - 0.022, icz - 0.06))
    # Peristaltic sample-intro pump module bolted to left side of ICP-OES
    add_box(bm_body, (0.042, 0.125, 0.110), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(icx - 0.318, Y_TOP + 0.21, icz + 0.12), bevel=0.005)
    add_cyl_y(bm_body, 0.036, 0.036, 0.028, 12, M_BM, UV_TESSA["STAINLESS"], gmat_trs(icx - 0.340, Y_TOP + 0.21, icz + 0.12, rz_deg=90.0))

    # 4. LEFT: ROTARY AUTOSAMPLER CAROUSEL (24 Glass Assay Vials!) + ROBOTIC SIPPING ARM + 3 CALIBRATION BOTTLES
    asx, asz = -0.60, +0.10
    # Stepper base deck + brushed circular aluminum carousel platter
    add_box(bm_body, (0.37, 0.068, 0.37), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(asx, Y_TOP + 0.034, asz), bevel=0.006)
    add_cyl_y(bm_body, 0.165, 0.165, 0.022, 24, M_BM, UV_TESSA["STAINLESS"], gmat_trs(asx, Y_TOP + 0.068, asz))
    add_cyl_y(bm_body, 0.032, 0.028, 0.032, 12, M_BM, UV_TESSA["GUNMETAL"], gmat_trs(asx, Y_TOP + 0.090, asz))

    # 24 Miniature Glass Assay Vials (16 outer ring + 8 inner ring = EXACT 24 vials!)
    vial_y0 = Y_TOP + 0.090
    vial_ring_specs = [(16, 0.132), (8, 0.074)]
    vial_idx = 0
    for n_vials, r_ring in vial_ring_specs:
        for k in range(n_vials):
            ang = (k / n_vials) * math.tau + (0.2 if n_vials == 8 else 0.0)
            vx = asx + math.cos(ang) * r_ring
            vz = asz + math.sin(ang) * r_ring
            # Glass vial cylinder (Tessa_LabGlass!) — 8 segs smooth keeps 24 vials crisp & tri-efficient!
            add_cyl_y(bm_glass, 0.0115, 0.0115, 0.056, 8, M_GL, UV_TESSA["GLASS_VIAL"], gmat_trs(vx, vial_y0, vz), cap_bot=False, cap_top=False)
            # Color-coded septa screw cap (alternating cobalt/teal/red/amber quadrant in VIAL_CAPS!)
            q = vial_idx % 4
            u0_c, v0_c, u1_c, v1_c = UV_TESSA["VIAL_CAPS"]
            um = (u0_c + u1_c) * 0.5
            vm = (v0_c + v1_c) * 0.5
            cap_uvs = [(u0_c, vm, um, v1_c), (um, vm, u1_c, v1_c), (u0_c, v0_c, um, vm), (um, v0_c, u1_c, vm)]
            add_cyl_y(bm_body, 0.0125, 0.0120, 0.014, 8, M_PR, cap_uvs[q], gmat_trs(vx, vial_y0 + 0.056, vz))
            vial_idx += 1

    # Robotic Sipping Arm (Z-column behind carousel + horizontal cantilever arm + fine capillary dipping into vial!)
    arm_x, arm_z = asx + 0.175, asz - 0.135
    add_cyl_y(bm_body, 0.022, 0.020, 0.255, 12, M_BM, UV_TESSA["STAINLESS"], gmat_trs(arm_x, Y_TOP + 0.068, arm_z))
    add_box(bm_body, (0.046, 0.044, 0.046), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(arm_x, Y_TOP + 0.295, arm_z), bevel=0.004)
    # Pivoted arm reaching from Z-column over outer-ring vial #1 at (asx + 0.132, asz)
    probe_x, probe_z = asx + 0.132, asz
    arm_pts = [(arm_x, Y_TOP + 0.295, arm_z), (probe_x, Y_TOP + 0.295, probe_z)]
    add_tube_path(bm_body, arm_pts, 0.011, 8, M_BM, UV_TESSA["LAB_WHITE"])
    # Vertical stainless probe needle dipping toward vial cap
    add_cyl_y(bm_body, 0.0032, 0.0022, 0.125, 6, M_BM, UV_TESSA["STAINLESS"], gmat_trs(probe_x, vial_y0 + 0.072, probe_z))
    # Flexible sample transfer capillary sweeping from sipping arm to ICP peristaltic pump!
    cap_pts = eval_bezier(
        (probe_x, Y_TOP + 0.305, probe_z),
        (probe_x + 0.08, Y_TOP + 0.38, probe_z - 0.02),
        (icx - 0.38, Y_TOP + 0.31, icz + 0.12),
        (icx - 0.34, Y_TOP + 0.21, icz + 0.12),
        steps=8,
    )
    add_tube_path(bm_body, cap_pts, 0.0035, 6, M_BM, UV_TESSA["GUNMETAL"])

    # 3 Calibration Buffer Standard Bottles on a stepped anodized reagent riser tray (ALL 3 LABELS CLEAR ABOVE VIALS!)
    riser_h = 0.088
    add_box(bm_body, (0.48, riser_h, 0.14), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(-0.64, Y_TOP + riser_h * 0.5, -0.27), bevel=0.005)
    buf_specs = [
        (-0.81, -0.27, UV_TESSA["BUF_PH4"], (0.72, 0.00, 0.86, 0.125)),  # red cap
        (-0.64, -0.27, UV_TESSA["BUF_PH7"], (0.86, 0.125, 1.00, 0.25)),  # teal cap
        (-0.47, -0.27, UV_TESSA["BUF_PPM"], (0.72, 0.125, 0.86, 0.25)),  # cobalt cap
    ]
    by0 = Y_TOP + riser_h
    for bx, bz, uv_lbl, uv_cap in buf_specs:
        add_cyl_y(bm_body, 0.050, 0.050, 0.156, 16, M_BM, UV_TESSA["LAB_WHITE"], gmat_trs(bx, by0, bz))
        add_cyl_y(bm_glass, 0.050, 0.025, 0.036, 14, M_GL, UV_TESSA["GLASS_VIAL"], gmat_trs(bx, by0 + 0.156, bz))
        add_cyl_y(bm_body, 0.026, 0.026, 0.028, 12, M_PR, uv_cap, gmat_trs(bx, by0 + 0.190, bz))
        add_cyl_label_arc(bm_body, 0.0518, by0 + 0.022, by0 + 0.142, 136.0, 10, M_PR, uv_lbl,
                          gmat_trs(bx, 0.0, bz), center_yaw_deg=-6.0)

    # 5. RIGHT: DUAL-SCREEN SPECTRA ANALYSIS WORKSTATION MONITOR + KEYBOARD + PIPETTE STAND + ASSAY CLIPBOARD
    # Articulating twin-monitor aluminum stand (X +0.63, Z -0.24)
    st_x, st_z = +0.64, -0.22
    add_box(bm_body, (0.18, 0.016, 0.15), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(st_x, Y_TOP + 0.008, st_z), bevel=0.003)
    add_cyl_y(bm_body, 0.019, 0.019, 0.37, 12, M_BM, UV_TESSA["STAINLESS"], gmat_trs(st_x, Y_TOP + 0.016, st_z))
    add_box(bm_body, (0.48, 0.024, 0.024), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(st_x, Y_TOP + 0.345, st_z + 0.025), bevel=0.003)

    # Twin angled ultra-crisp Spectra Monitors (enlarged 275x218mm displays, cleanly inside X <= +0.922!)
    mon_specs = [
        (st_x - 0.138, Y_TOP + 0.370, st_z + 0.070, +10.0, UV_TESSA["EMIT_SPEC_L"]),
        (st_x + 0.138, Y_TOP + 0.370, st_z + 0.070, -10.0, UV_TESSA["EMIT_SPEC_R"]),
    ]
    for mx, my, mz, yaw, uv_scr in mon_specs:
        xf_m = gmat_trs(mx, my, mz, rx_deg=-4.0, ry_deg=yaw)
        add_box(bm_body, (0.274, 0.222, 0.022), M_BM, UV_TESSA["GUNMETAL"], xf_m, bevel=0.004)
        add_front_panel(bm_emit, 0.256, 0.200, M_EM, uv_scr, xf_m @ Matrix.Translation(gvec(0.0, 0.003, +0.0125)))

    # Compact mechanical lab keyboard & mouse
    add_box(bm_body, (0.28, 0.018, 0.115), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(+0.62, Y_TOP + 0.009, +0.09, rx_deg=5.0), bevel=0.003)
    add_top_panel(bm_body, 0.265, 0.102, M_PR, UV_TESSA["KEYBOARD"], gmat_trs(+0.62, Y_TOP + 0.019, +0.09, rx_deg=5.0))
    add_box(bm_body, (0.056, 0.024, 0.092), M_BM, UV_TESSA["GUNMETAL"], gmat_trs(+0.82, Y_TOP + 0.012, +0.10), bevel=0.008)

    # Pipette Stand holding 3 precision pipettes (X +0.85, Z -0.05)
    psx, psz = +0.85, -0.03
    add_box(bm_body, (0.085, 0.016, 0.105), M_BM, UV_TESSA["LAB_WHITE"], gmat_trs(psx, Y_TOP + 0.008, psz), bevel=0.003)
    add_box(bm_body, (0.018, 0.225, 0.018), M_BM, UV_TESSA["STAINLESS"], gmat_trs(psx, Y_TOP + 0.12, psz - 0.032))
    add_box(bm_body, (0.088, 0.016, 0.055), M_BM, UV_TESSA["LAB_WHITE"], gmat_trs(psx, Y_TOP + 0.228, psz - 0.008), bevel=0.003)
    for pi, pz_o in enumerate((-0.026, 0.0, +0.026)):
        add_cyl_y(bm_body, 0.003, 0.008, 0.145, 7, M_BM, UV_TESSA["LAB_WHITE"], gmat_trs(psx + pz_o, Y_TOP + 0.065, psz + 0.015))
        add_cyl_y(bm_body, 0.009, 0.009, 0.045, 7, M_PR, UV_TESSA["VIAL_CAPS"], gmat_trs(psx + pz_o, Y_TOP + 0.205, psz + 0.015))

    # Assay Clipboard + printed 7-ion data log + lab pen (Front-Right: X +0.52, Z +0.27)
    xf_cb = gmat_trs(+0.53, Y_TOP + 0.005, +0.275, ry_deg=-14.0)
    add_box(bm_body, (0.215, 0.008, 0.165), M_BM, UV_TESSA["GUNMETAL"], xf_cb, bevel=0.002)
    add_top_panel(bm_body, 0.195, 0.142, M_PR, UV_TESSA["CLIPBOARD"], xf_cb @ Matrix.Translation(gvec(0.0, +0.0055, +0.004)))
    add_box(bm_body, (0.072, 0.012, 0.018), M_BM, UV_TESSA["STAINLESS"], xf_cb @ Matrix.Translation(gvec(0.0, +0.008, -0.072)), bevel=0.002)
    add_cyl_y(bm_body, 0.005, 0.004, 0.135, 7, M_BM, UV_TESSA["ARGON_TEAL"],
              gmat_trs(+0.69, Y_TOP + 0.005, +0.28, rx_deg=90.0, ry_deg=28.0))

    finalize_mesh_obj("Tessa_ICP_Bench_Body", bm_body, mats, parent=root)
    finalize_mesh_obj("Tessa_LabGlass", bm_glass, mats, parent=root)
    finalize_mesh_obj("PlasmaEmissive", bm_emit, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h2_tessa_icp_assay_bench.glb")
    return audit_and_export_glb(out_glb, "TessaIcpAssayBench_Root", {"w": 1.85, "d": 0.82, "h": 1.72})


# ===========================================================================
# HERO GLB 3: lab_h2_kwame_petrology_bench.glb (1.85 W x 0.82 D x 1.68 H)
# ===========================================================================
def build_kwame_petrology_bench(tex: dict[str, str]) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_bm = make_pbr_mat("Mat_Kwame_BenchWorkshopMetal_2K", tex["kwame_bm_alb"], tex["kwame_bm_orm"], tex["kwame_bm_nrm"], nrm_str=0.88)
    mat_pr = make_pbr_mat("Mat_Kwame_CoresPetroLabels_2K", tex["kwame_pr_alb"], tex["kwame_pr_orm"], tex["kwame_pr_nrm"], nrm_str=1.05)
    mat_gl = make_glass_mat("Mat_Kwame_LabGlass", tex["kwame_glass_rgba"], roughness=0.045, ior=1.49)
    mat_em = make_emissive_tex_mat("Mat_Kwame_ScopeLightEmissive", tex["kwame_emit_rgb"], strength=2.05)
    mats = [mat_bm, mat_pr, mat_gl, mat_em]
    M_BM, M_PR, M_GL, M_EM = 0, 1, 2, 3

    root = bpy.data.objects.new("KwamePetrologyBench_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm_body = bmesh.new()
    bm_glass = bmesh.new()
    bm_emit = bmesh.new()

    # 1. RUGGED WORKSHOP-GRADE ALUMINUM & DARK-PHENOLIC GEOLOGY BENCH SHELL (y_min=0.0000, y_top=0.900)
    add_lab_bench_shell(bm_body, M_BM, UV_KWAME["ALU_EXTR"], UV_KWAME["PHENOLIC"], UV_KWAME["DRAWER_STEEL"], UV_KWAME["ALU_EXTR"], backsplash_h=0.088)

    # 2. HEAVY-DUTY UNDER-BENCH CORE-BOX DRAWER BANKS (Left 4 flat core drawers + Right 3 deep rock drawers)
    add_drawer_pedestal(bm_body, M_BM, -0.84, -0.14, 0.025, 0.815, -0.34, +0.355,
                        [0.24, 0.24, 0.24, 0.28], UV_KWAME["DRAWER_STEEL"], UV_KWAME["ALU_EXTR"], UV_KWAME["PHENOLIC"])
    add_drawer_pedestal(bm_body, M_BM, +0.26, +0.84, 0.025, 0.815, -0.34, +0.355,
                        [0.26, 0.34, 0.40], UV_KWAME["DRAWER_STEEL"], UV_KWAME["ALU_EXTR"], UV_KWAME["PHENOLIC"])
    # Center lower shelf holding a field core transit crate
    add_box(bm_body, (0.36, 0.022, 0.56), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(+0.06, 0.14, -0.02), bevel=0.003)
    add_box(bm_body, (0.30, 0.125, 0.44), M_BM, UV_KWAME["SAW_OCHRE"], gmat_trs(+0.06, 0.215, +0.02), bevel=0.005)
    add_box(bm_body, (0.10, 0.014, 0.014), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(+0.06, 0.22, +0.252))

    # 3. REAR OVERHEAD ALUMINUM CORE-LOGGING GANTRY & TASK LAMP RISER (exact height y = 1.680 m!)
    for gx in (-0.86, +0.86):
        add_box(bm_body, (0.040, 0.780, 0.040), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(gx, Y_TOP + 0.390, -0.355), bevel=0.004)
        # Forward light canopy cantilever arm
        add_box(bm_body, (0.036, 0.036, 0.34), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(gx, 1.680 - 0.018, -0.205), bevel=0.003)
    # Full-width brushed aluminum upper light bridge bar (top surface EXACT y = 1.6800!)
    add_box(bm_body, (1.760, 0.036, 0.088), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(0.0, 1.680 - 0.018, -0.06), bevel=0.004)
    # Daylight core-inspection LED diffuser bar underneath bridge (ScopeLightEmissive!)
    add_box(bm_emit, (1.560, 0.012, 0.044), M_EM, UV_KWAME["EMIT_TASK_LED"], gmat_trs(0.0, 1.680 - 0.041, -0.06))
    # Rear tool/reference shelf rail midway up gantry (y = 1.38) + rich Martian petrology field props!
    add_box(bm_body, (1.680, 0.022, 0.15), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(0.0, 1.38, -0.305), bevel=0.003)
    sh_y = 1.391
    # (i) Hard-shell Arcadia Core Reference Case on shelf-left (X -0.64)
    add_box(bm_body, (0.32, 0.115, 0.12), M_BM, UV_KWAME["SAW_OCHRE"], gmat_trs(-0.64, sh_y + 0.058, -0.305), bevel=0.006)
    add_front_panel(bm_body, 0.26, 0.044, M_PR, UV_KWAME["TAG_BASALT"], gmat_trs(-0.64, sh_y + 0.062, -0.243))
    # (ii) 2 Glass Mineral Specimen Jars with Mars scoria/evaporite chunks on shelf-center-left (X -0.34, -0.23)
    for jx, uv_m in ((-0.34, UV_KWAME["CORE_SCORIA"]), (-0.23, UV_KWAME["CORE_EVAP"])):
        add_cyl_y(bm_glass, 0.036, 0.036, 0.095, 14, M_GL, UV_KWAME["GLASS_SLIDE"], gmat_trs(jx, sh_y, -0.30))
        add_cyl_y(bm_body, 0.030, 0.026, 0.058, 10, M_PR, uv_m, gmat_trs(jx, sh_y + 0.004, -0.30))
        add_cyl_y(bm_body, 0.038, 0.038, 0.018, 14, M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(jx, sh_y + 0.095, -0.30))
    # (iii) 3 Upright Core-Logging Field Binders on shelf-right (X +0.58..+0.72)
    for bi, (bx_s, col_uv) in enumerate(((+0.58, UV_KWAME["DRAWER_STEEL"]), (+0.64, UV_KWAME["SAW_OCHRE"]), (+0.70, UV_KWAME["HAMMER_GRIP"]))):
        add_box(bm_body, (0.042, 0.195, 0.125), M_BM if bi < 2 else M_PR, col_uv, gmat_trs(bx_s, sh_y + 0.098, -0.305, rz_deg=-4.0 if bi == 2 else 0.0), bevel=0.003)

    # 4. LEFT-CENTER: SLOTTED BRUSHED-ALUMINUM MARS CORE-LOGGING CRADLE + 3 SLICED Ø60mm ARCADIA CORES!
    #    X -0.88..-0.14 (0.74 W), Z -0.26..+0.20
    crx, crz = -0.51, -0.04
    cr_w, cr_d = 0.72, 0.42
    # Sloped cradle base platform tilted gently 9° toward +Z so all 3 cores & depth tags display crisply!
    xf_cr = gmat_trs(crx, Y_TOP + 0.036, crz, rx_deg=9.0)
    add_box(bm_body, (cr_w, 0.020, cr_d), M_BM, UV_KWAME["ALU_EXTR"], xf_cr, bevel=0.003)
    # Rear & front cradle support risers resting flush on benchtop y=0.900
    add_box(bm_body, (cr_w - 0.04, 0.062, 0.028), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(crx, Y_TOP + 0.031, crz - 0.175))
    add_box(bm_body, (cr_w - 0.04, 0.012, 0.024), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(crx, Y_TOP + 0.006, crz + 0.185))
    # 4 Low-Profile Slotted Aluminum V-Trough Divider Rails separating the 3 Mars drill cores cleanly
    for dz_rail in (-0.192, -0.064, +0.064, +0.192):
        add_box(bm_body, (cr_w - 0.02, 0.024, 0.016), M_BM, UV_KWAME["ALU_EXTR"],
                xf_cr @ Matrix.Translation(gvec(0.0, +0.018, dz_rail)), bevel=0.002)
    # Crisp Slanted Centimeter Depth Ruler Strip along the front outer bevel lip of the cradle!
    xf_rul = xf_cr @ Matrix.Translation(gvec(0.0, +0.024, +0.205)) @ gmat_rot_x(-42.0)
    add_front_panel(bm_body, cr_w - 0.04, 0.036, M_BM, UV_KWAME["RULER_STRIP"], xf_rul)

    # 3 Sliced Cylindrical Arcadia Planitia Drill Cores (Ø 60 mm -> r = 0.030 m EXACT!)
    # Left slot of each channel holds a dedicated 100%-unobstructed angled Depth-Marker Plaque;
    # Right two-thirds holds 2 saw-cut geological core segments! ZERO clipping, 100% readable!
    core_specs = [
        (-0.128, UV_KWAME["CORE_BASALT"], UV_KWAME["TAG_BASALT"]),  # Back: Dark vesicular plagioclase basalt
        ( 0.000, UV_KWAME["CORE_SCORIA"], UV_KWAME["TAG_SCORIA"]),  # Mid : Rusty Mars volcanic scoria
        (+0.128, UV_KWAME["CORE_EVAP"],   UV_KWAME["TAG_EVAP"]),    # Front: Pale layered sulfate evaporite
    ]
    for z_ch, uv_core, uv_tag in core_specs:
        # Dedicated elevated angled depth-marker plaque in left bay of each channel (ZERO overlap from front cores!)
        xf_tag = xf_cr @ Matrix.Translation(gvec(-0.225, +0.042, z_ch)) @ gmat_rot_x(-62.0)
        add_box(bm_body, (0.232, 0.056, 0.008), M_BM, UV_KWAME["ALU_EXTR"], xf_tag, bevel=0.002)
        add_front_panel(bm_body, 0.224, 0.048, M_PR, uv_tag, xf_tag @ Matrix.Translation(gvec(0.0, 0.0, +0.0048)))
        # Two sliced Ø60mm core segments cleanly seated along the right two-thirds of the V-trough!
        add_sliced_core_x(bm_body, 0.215, 0.030, 14, M_PR, uv_core,
                          xf_cr @ Matrix.Translation(gvec(+0.015, +0.041, z_ch)))
        add_sliced_core_x(bm_body, 0.205, 0.030, 14, M_PR, uv_core,
                          xf_cr @ Matrix.Translation(gvec(+0.238, +0.041, z_ch)))

    # Foreground Geology Hand Tools (Z +0.23..+0.36): Rock Hammer, Hand Lens, Brass Vernier Calipers!
    # (a) Forged Steel Estwing-Style Geology Rock Hammer (X -0.70, Z +0.29)
    xf_hm = gmat_trs(-0.68, Y_TOP + 0.015, +0.29, ry_deg=14.0)
    add_box(bm_body, (0.145, 0.024, 0.028), M_PR, UV_KWAME["HAMMER_GRIP"], xf_hm @ Matrix.Translation(gvec(-0.06, 0.0, 0.0)), bevel=0.006)
    add_box(bm_body, (0.145, 0.014, 0.018), M_BM, UV_KWAME["ALU_EXTR"], xf_hm @ Matrix.Translation(gvec(+0.075, 0.0, 0.0)), bevel=0.002)
    # Hammer head: square striking face + tapered rock pick!
    add_box(bm_body, (0.034, 0.026, 0.072), M_BM, UV_KWAME["ALU_EXTR"], xf_hm @ Matrix.Translation(gvec(+0.145, 0.0, +0.020)), bevel=0.003)
    add_cyl_y(bm_body, 0.013, 0.003, 0.095, 8, M_BM, UV_KWAME["ALU_EXTR"],
              xf_hm @ Matrix.Translation(gvec(+0.145, 0.0, -0.012)) @ gmat_rot_x(-90.0))
    # (b) Brass Vernier Calipers resting parallel to cradle front (X -0.34, Z +0.27)
    xf_cal = gmat_trs(-0.33, Y_TOP + 0.004, +0.275, ry_deg=-6.0)
    add_box(bm_body, (0.21, 0.005, 0.016), M_BM, UV_KWAME["BRASS_CAL"], xf_cal)
    add_box(bm_body, (0.014, 0.005, 0.056), M_BM, UV_KWAME["BRASS_CAL"], xf_cal @ Matrix.Translation(gvec(-0.098, 0.0, +0.026)))
    add_box(bm_body, (0.014, 0.005, 0.056), M_BM, UV_KWAME["BRASS_CAL"], xf_cal @ Matrix.Translation(gvec(-0.024, 0.0, +0.026)))
    add_box(bm_body, (0.042, 0.008, 0.022), M_BM, UV_KWAME["BRASS_CAL"], xf_cal @ Matrix.Translation(gvec(-0.010, 0.002, 0.0)))
    # (c) Jeweler's 10x Hand Lens Loupe (X -0.46, Z +0.34)
    add_cyl_y(bm_body, 0.020, 0.020, 0.014, 14, M_BM, UV_KWAME["BRASS_CAL"], gmat_trs(-0.47, Y_TOP, +0.34))
    add_cyl_y(bm_glass, 0.016, 0.016, 0.006, 12, M_GL, UV_KWAME["GLASS_SLIDE"], gmat_trs(-0.47, Y_TOP + 0.005, +0.34))
    add_box(bm_body, (0.042, 0.012, 0.024), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(-0.44, Y_TOP + 0.006, +0.335, ry_deg=32.0), bevel=0.003)

    # 5. CENTER-RIGHT: BINOCULAR POLARIZING PETROGRAPHIC MICROSCOPE + SLIDE TRAY OF THIN-SECTIONS
    #    Microscope at X +0.10, Z -0.02
    pmx, pmz = +0.10, -0.02
    # Heavy cast-metal polarizing microscope base + curved C-arm
    add_box(bm_body, (0.195, 0.052, 0.255), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(pmx, Y_TOP + 0.026, pmz), bevel=0.008)
    # Transmitted-light illuminator housing & glowing polarizer condenser lens (ScopeLightEmissive!)
    add_cyl_y(bm_body, 0.036, 0.032, 0.044, 16, M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(pmx, Y_TOP + 0.052, pmz + 0.048))
    add_cyl_y(bm_emit, 0.025, 0.025, 0.008, 16, M_EM, UV_KWAME["EMIT_CONDENSER"], gmat_trs(pmx, Y_TOP + 0.095, pmz + 0.048))
    # Rear sweeping C-arm column
    arm_pts = eval_bezier((pmx, Y_TOP + 0.045, pmz - 0.092), (pmx, Y_TOP + 0.19, pmz - 0.135),
                          (pmx, Y_TOP + 0.34, pmz - 0.085), (pmx, Y_TOP + 0.355, pmz + 0.035), steps=9)
    add_tube_path(bm_body, arm_pts, [0.028, 0.026, 0.025, 0.024, 0.024, 0.024, 0.025, 0.026, 0.027, 0.028], 10, M_BM, UV_KWAME["DRAWER_STEEL"])
    # Brass coaxial fine/coarse focus drums on both sides of C-arm
    add_cyl_y(bm_body, 0.024, 0.024, 0.115, 14, M_BM, UV_KWAME["BRASS_CAL"], gmat_trs(pmx - 0.058, Y_TOP + 0.135, pmz - 0.092, rz_deg=-90.0))

    # Circular Graduated 360° Rotating Petrographic Stage (Ø 0.145 m) with glowing center aperture!
    stage_y = Y_TOP + 0.148
    add_cyl_y(bm_body, 0.074, 0.074, 0.014, 24, M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(pmx, stage_y, pmz + 0.048))
    add_top_panel(bm_body, 0.142, 0.142, M_PR, UV_KWAME["STAGE_DIAL"], gmat_trs(pmx, stage_y + 0.015, pmz + 0.048))
    # Glowing backlit condenser spot + thin-section slide clamped on stage!
    add_cyl_y(bm_emit, 0.018, 0.018, 0.004, 14, M_EM, UV_KWAME["EMIT_CONDENSER"], gmat_trs(pmx, stage_y + 0.0155, pmz + 0.048))
    add_box(bm_glass, (0.068, 0.003, 0.026), M_GL, UV_KWAME["GLASS_SLIDE"], gmat_trs(pmx, stage_y + 0.020, pmz + 0.048, ry_deg=12.0))
    add_top_panel(bm_body, 0.024, 0.022, M_PR, UV_KWAME["THIN_SECS"], gmat_trs(pmx, stage_y + 0.022, pmz + 0.048, ry_deg=12.0))

    # Revolving 4-Objective Nosepiece Turret + Polarizer Bertrand Tube + Binocular Eyepiece Head!
    add_cyl_y(bm_body, 0.036, 0.030, 0.024, 16, M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(pmx, Y_TOP + 0.255, pmz + 0.048))
    for oi in range(4):
        ang = math.radians(oi * 90.0 + 35.0)
        ox = pmx + math.cos(ang) * 0.020
        oz = pmz + 0.048 + math.sin(ang) * 0.020
        add_cyl_y(bm_body, 0.007, 0.009, 0.044, 8, M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(ox, Y_TOP + 0.214, oz))
    add_cyl_y(bm_body, 0.028, 0.032, 0.088, 14, M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(pmx, Y_TOP + 0.278, pmz + 0.048))
    # Angled binocular optical head facing operator at +Z
    add_box(bm_body, (0.098, 0.062, 0.092), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(pmx, Y_TOP + 0.375, pmz + 0.065, rx_deg=26.0), bevel=0.008)
    for ex_o in (-0.029, +0.029):
        add_cyl_y(bm_body, 0.015, 0.018, 0.086, 12, M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(pmx + ex_o, Y_TOP + 0.392, pmz + 0.092, rx_deg=48.0))
        add_cyl_y(bm_glass, 0.013, 0.013, 0.006, 10, M_GL, UV_KWAME["GLASS_SLIDE"], gmat_trs(pmx + ex_o, Y_TOP + 0.448, pmz + 0.156, rx_deg=48.0))

    # Slotted Glass Slide Tray of 6 Colorful Cross-Polarized Thin-Sections (Front Center-Right: X +0.12, Z +0.27)
    tx_s, tz_s = +0.12, +0.275
    add_box(bm_body, (0.285, 0.012, 0.125), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(tx_s, Y_TOP + 0.006, tz_s), bevel=0.003)
    for si in range(6):
        sx_sl = tx_s - 0.108 + si * 0.043
        # Glass microscope slide (Kwame_LabGlass!)
        add_box(bm_glass, (0.032, 0.004, 0.088), M_GL, UV_KWAME["GLASS_SLIDE"], gmat_trs(sx_sl, Y_TOP + 0.015, tz_s))
        # Colorful thin-section birefringence crystal mount in center of slide!
        u0_t, v0_t, u1_t, v1_t = UV_KWAME["THIN_SECS"]
        du_t = (u1_t - u0_t) * 0.42
        dv_t = (v1_t - v0_t) * 0.42
        su = u0_t + (si % 3) * (du_t * 0.65)
        sv = v0_t + (si // 3) * (dv_t * 0.95)
        add_top_panel(bm_body, 0.026, 0.036, M_PR, (su, sv, su + du_t, sv + dv_t), gmat_trs(sx_sl, Y_TOP + 0.0175, tz_s))

    # 6. FAR-RIGHT: ENCLOSED PRECISION DIAMOND TRIM ROCK-SAW ("CORE-SAW-01") + BRUSH + SAMPLE BAGS ("PLAGIOCLASE BASALT -> MEI KILN")
    swx, swz = +0.65, -0.08
    # Rugged safety-ochre & charcoal rock-saw base sump housing
    add_box(bm_body, (0.42, 0.135, 0.39), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(swx, Y_TOP + 0.068, swz), bevel=0.006)
    add_box(bm_body, (0.43, 0.032, 0.40), M_BM, UV_KWAME["SAW_OCHRE"], gmat_trs(swx, Y_TOP + 0.145, swz), bevel=0.005)
    # Rear motor housing block & side guard pillars
    add_box(bm_body, (0.40, 0.215, 0.135), M_BM, UV_KWAME["SAW_OCHRE"], gmat_trs(swx, Y_TOP + 0.258, swz - 0.125), bevel=0.008)
    # Crisp Front Nameplate "CORE-SAW-01" on base front (+Z) + glowing green power status LED (ScopeLightEmissive!)
    add_front_panel(bm_body, 0.38, 0.112, M_PR, UV_KWAME["SAW_PANEL"], gmat_trs(swx, Y_TOP + 0.068, swz + 0.197))
    add_box(bm_emit, (0.018, 0.012, 0.006), M_EM, UV_KWAME["EMIT_SAW_LED"], gmat_trs(swx + 0.155, Y_TOP + 0.145, swz + 0.201))

    # Sliding Aluminum Rock-Core Vise Carriage & Clamped Basalt Core Specimen on Saw Deck!
    add_box(bm_body, (0.36, 0.018, 0.22), M_BM, UV_KWAME["ALU_EXTR"], gmat_trs(swx, Y_TOP + 0.168, swz + 0.055), bevel=0.002)
    add_box(bm_body, (0.075, 0.048, 0.082), M_BM, UV_KWAME["DRAWER_STEEL"], gmat_trs(swx - 0.095, Y_TOP + 0.202, swz + 0.065), bevel=0.003)
    add_cyl_y(bm_body, 0.026, 0.026, 0.085, 12, M_PR, UV_KWAME["CORE_BASALT"], gmat_trs(swx - 0.052, Y_TOP + 0.202, swz + 0.065, rz_deg=-90.0))
    # Metallic Precision Diamond Trim Saw Blade Disc (Ø 0.18 m, standing vertically in cutting slot!)
    add_cyl_y(bm_body, 0.092, 0.092, 0.005, 24, M_BM, UV_KWAME["SAW_BLADE"], gmat_trs(swx + 0.032, Y_TOP + 0.232, swz + 0.052, rz_deg=90.0))
    add_cyl_y(bm_body, 0.022, 0.022, 0.018, 12, M_BM, UV_KWAME["BRASS_CAL"], gmat_trs(swx + 0.026, Y_TOP + 0.232, swz + 0.052, rz_deg=90.0))

    # Hinged Enclosed Translucent Polycarbonate Splash Hood (Kwame_LabGlass!) over the saw chamber!
    add_box(bm_glass, (0.39, 0.175, 0.007), M_GL, UV_KWAME["GLASS_SPLASH"], gmat_trs(swx, Y_TOP + 0.252, swz + 0.172, rx_deg=-18.0))
    add_box(bm_glass, (0.39, 0.007, 0.225), M_GL, UV_KWAME["GLASS_SPLASH"], gmat_trs(swx, Y_TOP + 0.342, swz + 0.042))
    for hx_o in (-0.195, +0.195):
        add_box(bm_glass, (0.007, 0.175, 0.225), M_GL, UV_KWAME["GLASS_SPLASH"], gmat_trs(swx + hx_o, Y_TOP + 0.255, swz + 0.048))
    # Yellow aluminum front lift handle on splash hood
    add_box(bm_body, (0.14, 0.014, 0.016), M_BM, UV_KWAME["SAW_OCHRE"], gmat_trs(swx, Y_TOP + 0.182, swz + 0.205), bevel=0.003)

    # Core-Sample Dust Brush (Front-Right: X +0.44, Z +0.29)
    xf_br = gmat_trs(+0.44, Y_TOP + 0.012, +0.29, ry_deg=24.0)
    add_box(bm_body, (0.12, 0.016, 0.026), M_PR, (0.76, 0.14, 0.98, 0.24), xf_br @ Matrix.Translation(gvec(-0.04, 0.0, 0.0)), bevel=0.004)
    add_box(bm_body, (0.068, 0.022, 0.042), M_PR, (0.76, 0.02, 0.98, 0.11), xf_br @ Matrix.Translation(gvec(+0.052, 0.0, 0.0)), bevel=0.003)

    # 2 Plump Woven Tyvek Rock Sample Bags Boldly Labeled "PLAGIOCLASE BASALT -> MEI KILN"
    # Placed cleanly in front-right (Z +0.28..+0.30, NEVER overlapping CORE-SAW-01 nameplate!), plain woven cream sides!
    bag_fabric_uv = (0.52, 0.255, 0.98, 0.292)
    bag_label_uv  = (0.505, 0.302, 0.995, 0.496)
    bag_specs = [
        (+0.65, Y_TOP + 0.022, +0.285, -8.0, 0.96),
        (+0.81, Y_TOP + 0.024, +0.260, +16.0, 0.84),
    ]
    for bx, by, bz, yaw, sc in bag_specs:
        xf_bg = gmat_trs(bx, by, bz, rx_deg=12.0, ry_deg=yaw)
        add_box(bm_body, (0.195*sc, 0.040*sc, 0.145*sc), M_PR, bag_fabric_uv, xf_bg, bevel=0.013*sc, bevel_segs=2, smooth=True)
        # Pinched heat-sealed top flap along rear edge of canvas bag
        add_box(bm_body, (0.190*sc, 0.008*sc, 0.026*sc), M_PR, bag_fabric_uv, xf_bg @ Matrix.Translation(gvec(0.0, 0.002, -0.075*sc)))
        # Crisp top printed sample-bag face ("PLAGIOCLASE BASALT -> MEI KILN")
        add_top_panel(bm_body, 0.168*sc, 0.116*sc, M_PR, bag_label_uv, xf_bg @ Matrix.Translation(gvec(0.0, +0.021*sc, +0.004)))
    # 3 Sculpted Angular Basalt Trim Offcuts resting beside brush & sample bags!
    for rx_c, rz_c, rsz, ryw in ((+0.53, +0.22, 0.032, 18.0), (+0.57, +0.34, 0.024, 62.0), (+0.50, +0.34, 0.020, -25.0)):
        add_box(bm_body, (rsz*1.3, rsz*0.85, rsz), M_PR, UV_KWAME["CORE_BASALT"], gmat_trs(rx_c, Y_TOP + rsz*0.40, rz_c, rx_deg=8.0, ry_deg=ryw), bevel=rsz*0.28)

    finalize_mesh_obj("Kwame_Petrology_Bench_Body", bm_body, mats, parent=root)
    finalize_mesh_obj("Kwame_LabGlass", bm_glass, mats, parent=root)
    finalize_mesh_obj("ScopeLightEmissive", bm_emit, mats, parent=root)

    out_glb = os.path.join(OUT_DIR, "lab_h2_kwame_petrology_bench.glb")
    return audit_and_export_glb(out_glb, "KwamePetrologyBench_Root", {"w": 1.85, "d": 0.82, "h": 1.68})


# ===========================================================================
# MAIN ENTRYPOINT
# ===========================================================================
def _expected_tex_paths(tex_dir: str) -> dict[str, dict[str, str]]:
    return {
        "keiko": {
            "keiko_bm_alb": os.path.join(tex_dir, "keiko_benchmetal_alb.png"),
            "keiko_bm_orm": os.path.join(tex_dir, "keiko_benchmetal_orm.png"),
            "keiko_bm_nrm": os.path.join(tex_dir, "keiko_benchmetal_nrm.png"),
            "keiko_pr_alb": os.path.join(tex_dir, "keiko_propslabels_alb.png"),
            "keiko_pr_orm": os.path.join(tex_dir, "keiko_propslabels_orm.png"),
            "keiko_pr_nrm": os.path.join(tex_dir, "keiko_propslabels_nrm.png"),
            "keiko_glass_rgba": os.path.join(tex_dir, "keiko_glass_rgba.png"),
            "keiko_emit_rgb": os.path.join(tex_dir, "keiko_emissive_2k.png"),
        },
        "tessa": {
            "tessa_bm_alb": os.path.join(tex_dir, "tessa_benchmetal_alb.png"),
            "tessa_bm_orm": os.path.join(tex_dir, "tessa_benchmetal_orm.png"),
            "tessa_bm_nrm": os.path.join(tex_dir, "tessa_benchmetal_nrm.png"),
            "tessa_pr_alb": os.path.join(tex_dir, "tessa_propslabels_alb.png"),
            "tessa_pr_orm": os.path.join(tex_dir, "tessa_propslabels_orm.png"),
            "tessa_pr_nrm": os.path.join(tex_dir, "tessa_propslabels_nrm.png"),
            "tessa_glass_rgba": os.path.join(tex_dir, "tessa_glass_rgba.png"),
            "tessa_emit_rgb": os.path.join(tex_dir, "tessa_emissive_2k.png"),
        },
        "kwame": {
            "kwame_bm_alb": os.path.join(tex_dir, "kwame_benchmetal_alb.png"),
            "kwame_bm_orm": os.path.join(tex_dir, "kwame_benchmetal_orm.png"),
            "kwame_bm_nrm": os.path.join(tex_dir, "kwame_benchmetal_nrm.png"),
            "kwame_pr_alb": os.path.join(tex_dir, "kwame_coreslabels_alb.png"),
            "kwame_pr_orm": os.path.join(tex_dir, "kwame_coreslabels_orm.png"),
            "kwame_pr_nrm": os.path.join(tex_dir, "kwame_coreslabels_nrm.png"),
            "kwame_glass_rgba": os.path.join(tex_dir, "kwame_glass_rgba.png"),
            "kwame_emit_rgb": os.path.join(tex_dir, "kwame_emissive_2k.png"),
        },
    }


def main() -> None:
    print("[H2-LABS] Pure-Gemini-Neon H2 Science Labs Hero Pass (Blender 5.3.1)")
    expected = _expected_tex_paths(TEX_DIR)
    all_exist = all(os.path.exists(p) for grp in expected.values() for p in grp.values())
    if "--refresh-tex" in sys.argv or not all_exist:
        tex_all = txs.generate_all(TEX_DIR)
    else:
        print(f"[H2-LABS] Reusing cached 2K PBR textures in {TEX_DIR} (pass --refresh-tex to regenerate)")
        tex_all = expected

    manifest = {
        "pass": "H2_neighbor_science_labs_hero_benches",
        "generator": "build_h2_neighbor_labs.py",
        "blender_version": bpy.app.version_string,
        "props": {},
    }
    manifest["props"]["lab_h2_keiko_synbio_bench"] = build_keiko_synbio_bench(tex_all["keiko"])
    manifest["props"]["lab_h2_tessa_icp_assay_bench"] = build_tessa_icp_bench(tex_all["tessa"])
    manifest["props"]["lab_h2_kwame_petrology_bench"] = build_kwame_petrology_bench(tex_all["kwame"])

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[H2-LABS] Wrote manifest -> {MANIFEST_PATH}")
    print("[H2-LABS] ALL 3 H2 NEIGHBOR LAB HERO BENCH GLBs BUILT & AUDITED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
