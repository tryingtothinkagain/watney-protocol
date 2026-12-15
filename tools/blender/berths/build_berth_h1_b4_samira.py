"""
H1 B4 — Dr. Samira Al-Mansoor (Flight Surgeon, ER Physician & Site Safety Compliance)
Bespoke Museum-Grade Blender 5.3.1 Procedural Hero Prop Pack (100% Pure Gemini Neon).

Produces:
  - game/assets/props/berths/berth_h1_b4_samira_props.glb
    (<= 12,000 tris total, 6 packed PBR materials, 2K GDI+ crisp clinical textures, 0 extra lights)

Six Bespoke Hero Props (exact local origins & Godot +Y-up / +Z-forward coordinates):
  1. WallArt_South_McMurdoAndSchedule  (0.88 x 0.48 m, flush South wall back at z=-0.024)
  2. WallArt_North_StethoscopeHook     (PEEK cleat flush North wall z=-0.049 + Littmann Cardiology IV)
  3. DeskProp_MintTeaAndOrganizer      (y_min=0.0: ceramic teacup & saucer, Moroccan Mint tin, PEEK organizer + penlight/pens/reflex hammer)
  4. DeskProp_TabletStandAndBinders    (y_min=0.0: 3 laser-aligned compliance binders + anodized stand w/ glowing MED-OS tablet)
  5. Caddy_MedBagAndRunningShoes       (y_min=0.0: hard-shell red First-Responder grab pouch + sculpted T2 running shoes)
  6. ShelfTop_MedManualsAndLamp        (y_min=0.0: 6 aerospace-med hardcovers w/ brushed-steel bookends + frosted glass vial case)

Run:
  "C:\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python tools/blender/berths/build_berth_h1_b4_samira.py
"""

from __future__ import annotations

import math
import os
import subprocess
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
OUT_GLB = os.path.join(
    REPO_ROOT, "game", "assets", "props", "berths", "berth_h1_b4_samira_props.glb"
)
QA_DIR = r"C:\Users\Samuel\.gemini\antigravity\brain\5cd257d6-8992-49f6-bd17-57ade1d62bb6\scratch\berths_qa\h1_b4_samira"
TEX_DIR = os.path.join(QA_DIR, "textures")
PS1_PATH = os.path.join(QA_DIR, "generate_textures.ps1")

os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

ATLAS_W = 2048.0
ATLAS_H = 2048.0


# ---------------------------------------------------------------------------
# GODOT <-> BLENDER COORDINATE & COLOR HELPERS
#   Godot (gx, gy, gz) [+X right, +Y up, +Z forward]
#   Blender (bx, by, bz) = (gx, -gz, gy)
#   Under glTF export_yup=True: Blender (bx, by, bz) -> glTF (bx, bz, -by) = (gx, gy, gz)
# ---------------------------------------------------------------------------
def gvec(gx: float, gy: float, gz: float) -> Vector:
    return Vector((float(gx), float(-gz), float(gy)))


def srgb_to_lin_ch(c: float) -> float:
    c = max(0.0, min(1.0, float(c)))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col_lin(r: float, g: float, b: float, a: float = 1.0) -> tuple[float, float, float, float]:
    return (srgb_to_lin_ch(r), srgb_to_lin_ch(g), srgb_to_lin_ch(b), float(a))


def px_uv(x0: float, y0: float, x1: float, y1: float, w: float = ATLAS_W, h: float = ATLAS_H) -> tuple[float, float, float, float]:
    """Converts top-down GDI+ pixel rect (x0,y0,x1,y1) -> Blender UV (u0,v0,u1,v1) where v0=bottom, v1=top."""
    return (x0 / w, 1.0 - y1 / h, x1 / w, 1.0 - y0 / h)


# ---------------------------------------------------------------------------
# PROCEDURAL NUMPY PBR TEXTURE SYNTHESIS (2K / 1K — 100% PURE GEMINI NEON)
# ---------------------------------------------------------------------------
def _tile_noise_2d(h: int, w: int, freq_y: int, freq_x: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((freq_y, freq_x), dtype=np.float32)
    ys = np.linspace(0, freq_y, h, endpoint=False)
    xs = np.linspace(0, freq_x, w, endpoint=False)
    y0 = np.floor(ys).astype(np.int32) % freq_y
    x0 = np.floor(xs).astype(np.int32) % freq_x
    y1 = (y0 + 1) % freq_y
    x1 = (x0 + 1) % freq_x
    fy = (ys - np.floor(ys))[:, None].astype(np.float32)
    fx = (xs - np.floor(xs))[None, :].astype(np.float32)
    uy = fy * fy * (3.0 - 2.0 * fy)
    ux = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0][:, x0]
    v10 = grid[y0][:, x1]
    v01 = grid[y1][:, x0]
    v11 = grid[y1][:, x1]
    return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy


def _fbm_2d(h: int, w: int, base_f: int, octaves: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.55
    norm = 0.0
    f = base_f
    for o in range(octaves):
        acc += amp * _tile_noise_2d(h, w, f, f, seed + o * 19)
        norm += amp
        f *= 2
        amp *= 0.48
    return acc / max(norm, 1e-6)


def _height_to_normal_gl(hmap: np.ndarray, strength: float = 2.0) -> np.ndarray:
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
    return np.clip(rgb, 0.0, 1.0).astype(np.float32)


def _load_img_rgba(path: str) -> np.ndarray:
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape((h, w, 4))


def _save_pack_png(arr: np.ndarray, path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    h, w = arr.shape[0], arr.shape[1]
    out = np.clip(arr, 0.0, 1.0).astype(np.float32)
    if out.ndim == 2:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0] = out
        rgba[:, :, 1] = out
        rgba[:, :, 2] = out
    elif out.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = out
    else:
        rgba = out
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=(rgba.shape[2] == 4))
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def _load_and_pack_existing(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(path)
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.load(path, check_existing=False)
    img.name = name
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def ensure_gdi_textures() -> tuple[str, str, str]:
    atlas_p = os.path.join(TEX_DIR, "samira_clinical_atlas_2k.png")
    height_p = os.path.join(TEX_DIR, "samira_clinical_height_2k.png")
    tablet_p = os.path.join(TEX_DIR, "samira_tablet_ui_1k.png")
    if not (os.path.exists(atlas_p) and os.path.exists(height_p) and os.path.exists(tablet_p)):
        if os.path.exists(PS1_PATH):
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1_PATH],
                check=True,
            )
        else:
            raise FileNotFoundError(f"Missing GDI+ texture generator at {PS1_PATH}")
    return atlas_p, height_p, tablet_p


# ---------------------------------------------------------------------------
# BUILD 6 PACKED PBR MATERIALS (STRICTLY <= 6 MATERIALS!)
#   0: Mat_ClinicalGraphics_2K  (2K GDI+ atlas + normal + roughness)
#   1: Mat_ClinicalTablet_UI    (1K emissive clinical MED-OS display)
#   2: Mat_BrushedMetal         (anisotropic brushed stainless/aluminum + COLOR_0)
#   3: Mat_CeramicPEEK          (satin ceramic / 3D-printed PEEK / bookcloth + COLOR_0)
#   4: Mat_SoftRubberFabric     (matte elastomer / cordura / athletic knit + COLOR_0)
#   5: Mat_FrostedGlass         (translucent frosted borosilicate glass + COLOR_0)
# ---------------------------------------------------------------------------
MAT_GRAPHICS = 0
MAT_TABLET = 1
MAT_METAL = 2
MAT_CERAMIC = 3
MAT_RUBBER = 4
MAT_GLASS = 5


def _make_pbr_mat(
    name: str,
    albedo_img: bpy.types.Image | None = None,
    rough_img: bpy.types.Image | None = None,
    norm_img: bpy.types.Image | None = None,
    emit_img: bpy.types.Image | None = None,
    use_vcol: bool = False,
    base_col: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.45,
    normal_strength: float = 0.65,
    emit_strength: float = 0.0,
    alpha: float = 1.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 0.99:
        mat.blend_method = "BLEND"

    # Base Color wiring
    if albedo_img is not None and use_vcol:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = albedo_img
        tex.location = (-360, 260)
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        vc.location = (-360, 40)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.location = (-40, 180)
        nt.links.new(tex.outputs["Color"], mix.inputs["A"])
        nt.links.new(vc.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    elif albedo_img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = albedo_img
        tex.location = (-160, 220)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    elif use_vcol:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        vc.location = (-120, 180)
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_col

    if rough_img is not None:
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = rough_img
        rtex.location = (-160, -80)
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])

    if norm_img is not None:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = norm_img
        ntex.location = (-340, -340)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nmap.location = (-40, -340)
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emit_img is not None and emit_strength > 0.0:
        etex = nt.nodes.new("ShaderNodeTexImage")
        etex.image = emit_img
        etex.location = (-160, -600)
        nt.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    return mat


def build_materials() -> list[bpy.types.Material]:
    atlas_p, height_p, tablet_p = ensure_gdi_textures()

    # 1. Mat_ClinicalGraphics_2K (2K GDI+ Albedo + Height->Normal + Subtle Surface Roughness)
    atlas_img = _load_and_pack_existing(atlas_p, "sRGB")
    h_arr = _load_img_rgba(height_p)[:, :, 0]
    fine_grain = _fbm_2d(2048, 2048, 64, 3, 401)
    h_combined = np.clip(h_arr + (fine_grain - 0.5) * 0.04, 0.0, 1.0)
    atlas_norm = _save_pack_png(
        _height_to_normal_gl(h_combined, 2.4),
        os.path.join(TEX_DIR, "samira_clinical_normal_2k.png"),
        "Non-Color",
    )
    # Roughness: left shadowbox matte felt (~0.84), right anti-glare matte clinical schedule (~0.72), bottom graphics (~0.62)
    rough_2k = np.full((2048, 2048), 0.62, dtype=np.float32)
    # Note: Blender images are bottom-up! Top rows (y_top 0..1072) are array rows [2048-1072 : 2048]
    rough_2k[2048 - 1072 : 2048, 0:692] = 0.84  # wool felt shadowbox
    rough_2k[2048 - 1072 : 2048, 708:2048] = 0.72  # anti-glare matte laminated clinical schedule (zero specular washout!)
    rough_2k[2048 - 1072 : 2048, 692:708] = 0.32  # divider strip
    rough_2k[2048 - 1620 : 2048 - 1096, 1380:2040] = 0.78  # cordura pouch patch
    rough_2k[0 : 2048 - 1640, :] = 0.68  # hardcover bookcloth
    rough_2k = np.clip(rough_2k + (fine_grain - 0.5) * 0.05, 0.20, 0.94)
    atlas_rough = _save_pack_png(
        rough_2k, os.path.join(TEX_DIR, "samira_clinical_rough_2k.png"), "Non-Color"
    )
    mat_graphics = _make_pbr_mat(
        "Mat_ClinicalGraphics_2K",
        albedo_img=atlas_img,
        rough_img=atlas_rough,
        norm_img=atlas_norm,
        use_vcol=False,
        metallic=0.02,
        normal_strength=0.50,
    )

    # 2. Mat_ClinicalTablet_UI (1K Emissive MED-OS Screen, anti-glare clinical glass)
    tablet_img = _load_and_pack_existing(tablet_p, "sRGB")
    mat_tablet = _make_pbr_mat(
        "Mat_ClinicalTablet_UI",
        albedo_img=tablet_img,
        emit_img=tablet_img,
        use_vcol=False,
        metallic=0.0,
        roughness=0.22,
        emit_strength=0.68,
    )

    # 3. Mat_BrushedMetal (512 procedural satin brushed stainless/anodized aluminum + COLOR_0)
    sz = 512
    # Horizontal brushed hairline streaks
    brush = _tile_noise_2d(sz, sz, 128, 8, 501) * 0.6 + _tile_noise_2d(sz, sz, 256, 16, 502) * 0.4
    micro = _fbm_2d(sz, sz, 16, 3, 503)
    m_alb = np.clip(0.90 + (brush - 0.5) * 0.10 + (micro - 0.5) * 0.04, 0.72, 1.0)
    m_rgh = np.clip(0.34 + (brush - 0.5) * 0.10 + (micro - 0.5) * 0.06, 0.24, 0.46)
    m_alb_img = _save_pack_png(m_alb, os.path.join(TEX_DIR, "samira_metal_alb.png"), "sRGB")
    m_rgh_img = _save_pack_png(m_rgh, os.path.join(TEX_DIR, "samira_metal_rgh.png"), "Non-Color")
    m_nrm_img = _save_pack_png(
        _height_to_normal_gl(brush * 0.7 + micro * 0.3, 1.1),
        os.path.join(TEX_DIR, "samira_metal_nrm.png"),
        "Non-Color",
    )
    mat_metal = _make_pbr_mat(
        "Mat_BrushedMetal",
        albedo_img=m_alb_img,
        rough_img=m_rgh_img,
        norm_img=m_nrm_img,
        use_vcol=True,
        metallic=0.92,
        normal_strength=0.35,
    )

    # 4. Mat_CeramicPEEK (512 fine porcelain / 3D-printed PEEK micro-layers + COLOR_0)
    peek_lines = np.sin(np.linspace(0, 2.0 * math.pi * 64.0, sz, dtype=np.float32))[:, None] * 0.5 + 0.5
    c_noise = _fbm_2d(sz, sz, 16, 4, 601)
    c_alb = np.clip(0.96 + (c_noise - 0.5) * 0.05, 0.85, 1.0)
    c_rgh = np.clip(0.32 + (c_noise - 0.5) * 0.12 + (peek_lines - 0.5) * 0.04, 0.18, 0.52)
    c_alb_img = _save_pack_png(c_alb, os.path.join(TEX_DIR, "samira_ceramic_alb.png"), "sRGB")
    c_rgh_img = _save_pack_png(c_rgh, os.path.join(TEX_DIR, "samira_ceramic_rgh.png"), "Non-Color")
    c_nrm_img = _save_pack_png(
        _height_to_normal_gl(c_noise * 0.65 + peek_lines * 0.35, 0.85),
        os.path.join(TEX_DIR, "samira_ceramic_nrm.png"),
        "Non-Color",
    )
    mat_ceramic = _make_pbr_mat(
        "Mat_CeramicPEEK",
        albedo_img=c_alb_img,
        rough_img=c_rgh_img,
        norm_img=c_nrm_img,
        use_vcol=True,
        metallic=0.0,
        normal_strength=0.28,
    )

    # 5. Mat_SoftRubberFabric (512 matte tactile elastomer / woven athletic knit / cordura + COLOR_0)
    wx = np.sin(np.linspace(0, 2.0 * math.pi * 64.0, sz, dtype=np.float32))[None, :]
    wy = np.sin(np.linspace(0, 2.0 * math.pi * 64.0, sz, dtype=np.float32))[:, None]
    weave = (wx * wy) * 0.5 + 0.5
    r_noise = _fbm_2d(sz, sz, 24, 4, 701)
    r_alb = np.clip(0.92 + (weave - 0.5) * 0.09 + (r_noise - 0.5) * 0.07, 0.72, 1.0)
    r_rgh = np.clip(0.76 + (r_noise - 0.5) * 0.14, 0.60, 0.92)
    r_alb_img = _save_pack_png(r_alb, os.path.join(TEX_DIR, "samira_rubber_alb.png"), "sRGB")
    r_rgh_img = _save_pack_png(r_rgh, os.path.join(TEX_DIR, "samira_rubber_rgh.png"), "Non-Color")
    r_nrm_img = _save_pack_png(
        _height_to_normal_gl(weave * 0.6 + r_noise * 0.4, 1.6),
        os.path.join(TEX_DIR, "samira_rubber_nrm.png"),
        "Non-Color",
    )
    mat_rubber = _make_pbr_mat(
        "Mat_SoftRubberFabric",
        albedo_img=r_alb_img,
        rough_img=r_rgh_img,
        norm_img=r_nrm_img,
        use_vcol=True,
        metallic=0.0,
        normal_strength=0.45,
    )

    # 6. Mat_FrostedGlass (translucent frosted borosilicate glass for specimen/vial case & vials)
    g_noise = _fbm_2d(256, 256, 24, 3, 801)
    g_nrm_img = _save_pack_png(
        _height_to_normal_gl(g_noise, 0.65),
        os.path.join(TEX_DIR, "samira_glass_nrm.png"),
        "Non-Color",
    )
    mat_glass = _make_pbr_mat(
        "Mat_FrostedGlass",
        norm_img=g_nrm_img,
        use_vcol=True,
        metallic=0.0,
        roughness=0.18,
        normal_strength=0.18,
        alpha=0.22,
    )

    return [mat_graphics, mat_tablet, mat_metal, mat_ceramic, mat_rubber, mat_glass]


# ---------------------------------------------------------------------------
# BMESH GEOMETRY PRIMITIVE HELPERS (ALL IN GODOT COORDS, AUTO-NORMALS + UV + COLOR_0)
# ---------------------------------------------------------------------------
class PropBuilder:
    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.col_layer = self.bm.loops.layers.color.new("Col")

    def _paint_faces(
        self,
        faces: list[bmesh.types.BMFace],
        mat_idx: int,
        color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
        smooth: bool = True,
        box_uv_scale: float = 4.0,
    ) -> None:
        c_lin = col_lin(*color_srgb)
        for f in faces:
            f.material_index = mat_idx
            f.smooth = smooth
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                loop[self.col_layer] = c_lin
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u, v = co.x * box_uv_scale, co.y * box_uv_scale
                elif ax >= ay:
                    u, v = co.y * box_uv_scale, co.z * box_uv_scale
                else:
                    u, v = co.x * box_uv_scale, co.z * box_uv_scale
                loop[self.uv_layer].uv = (u, v)

    def add_box(
        self,
        center_g: tuple[float, float, float],
        size_g: tuple[float, float, float],
        mat_idx: int,
        color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
        rot_yxz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bevel: float = 0.0,
        bevel_segs: int = 1,
        smooth: bool = False,
        uv_scale: float = 4.0,
    ) -> list[bmesh.types.BMFace]:
        sx, sy, sz = size_g
        mat_scale = Matrix.Diagonal((sx, sz, sy, 1.0))
        rx, ry, rz = rot_yxz_deg
        eul = Euler((math.radians(rx), math.radians(-rz), math.radians(ry)), "YXZ")
        mat_xf = Matrix.Translation(gvec(*center_g)) @ eul.to_matrix().to_4x4() @ mat_scale
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_xf)
        verts = ret["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        if bevel > 0.0:
            edges = list({e for f in faces for e in f.edges})
            res = bmesh.ops.bevel(
                self.bm,
                geom=edges,
                offset=bevel,
                offset_type="OFFSET",
                segments=bevel_segs,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
            # IMPORTANT (Blender 5.3): bevel replaces original cube faces with new center faces
            # reachable through res["verts"] link_faces! Collect ALL valid faces from res["verts"] + res["faces"].
            faces = list(
                {f for f in faces if f.is_valid}
                | set(res["faces"])
                | {f for v in res["verts"] if v.is_valid for f in v.link_faces}
            )
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        self._paint_faces(faces, mat_idx, color_srgb, smooth=smooth or (bevel > 0.0), box_uv_scale=uv_scale)
        return faces

    def add_textured_quad(
        self,
        p00_g: tuple[float, float, float],
        p10_g: tuple[float, float, float],
        p11_g: tuple[float, float, float],
        p01_g: tuple[float, float, float],
        uv_rect: tuple[float, float, float, float],
        mat_idx: int,
        expected_normal_g: tuple[float, float, float],
        color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
    ) -> bmesh.types.BMFace:
        """Creates a quad with exact UV mapping (p00=BL, p10=BR, p11=TR, p01=TL) and guaranteed outward normal."""
        u0, v0, u1, v1 = uv_rect
        pts = [gvec(*p00_g), gvec(*p10_g), gvec(*p11_g), gvec(*p01_g)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        # Check winding vs expected Blender normal
        n_exp = gvec(*expected_normal_g)
        n_cur = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n_cur.dot(n_exp) < 0.0:
            pts.reverse()
            uvs.reverse()
        verts = [self.bm.verts.new(p) for p in pts]
        face = self.bm.faces.new(verts)
        face.material_index = mat_idx
        face.smooth = False
        c_lin = col_lin(*color_srgb)
        for loop, uv in zip(face.loops, uvs):
            loop[self.uv_layer].uv = uv
            loop[self.col_layer] = c_lin
        return face

    def add_cylinder(
        self,
        center_g: tuple[float, float, float],
        r_bot: float,
        r_top: float,
        height: float,
        segs: int,
        mat_idx: int,
        color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
        rot_yxz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        cap_ends: bool = True,
        smooth: bool = True,
        uv_scale: float = 5.0,
    ) -> list[bmesh.types.BMFace]:
        rx, ry, rz = rot_yxz_deg
        eul = Euler((math.radians(rx), math.radians(-rz), math.radians(ry)), "YXZ")
        mat_xf = Matrix.Translation(gvec(*center_g)) @ eul.to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(
            self.bm,
            cap_ends=cap_ends,
            cap_tris=False,
            segments=segs,
            radius1=r_bot,
            radius2=r_top,
            depth=height,
            matrix=mat_xf,
        )
        verts = ret["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        self._paint_faces(faces, mat_idx, color_srgb, smooth=smooth, box_uv_scale=uv_scale)
        return faces

    def add_lathe(
        self,
        center_g: tuple[float, float, float],
        profile_ry: list[tuple[float, float]],
        segs: int,
        mat_idx: int,
        color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
        close_top: bool = False,
        close_bot: bool = False,
        wrap_uv: tuple[float, float, float, float] | None = None,
        yaw_deg: float = 0.0,
        per_ring_colors: dict[int, tuple[float, float, float]] | None = None,
    ) -> list[bmesh.types.BMFace]:
        """Revolves a (radius, local_y) profile around Godot +Y axis. Smooth normals, optional wrap UV."""
        cx, cy, cz = center_g
        rings: list[list[bmesh.types.BMVert]] = []
        yaw_rad = math.radians(yaw_deg)
        for r, ly in profile_ry:
            ring = []
            for s in range(segs):
                # s=0 at -Z (back), s=segs/2 at +Z (front center of wrap label!)
                theta = (s / float(segs)) * 2.0 * math.pi + yaw_rad
                gx = cx - math.sin(theta) * r
                gz = cz - math.cos(theta) * r
                ring.append(self.bm.verts.new(gvec(gx, cy + ly, gz)))
            rings.append(ring)

        faces: list[bmesh.types.BMFace] = []
        n_rings = len(rings)
        for ri in range(n_rings - 1):
            r0 = rings[ri]
            r1 = rings[ri + 1]
            ring_col = per_ring_colors.get(ri, color_srgb) if per_ring_colors else color_srgb
            c_lin = col_lin(*ring_col)
            for s in range(segs):
                sn = (s + 1) % segs
                v00, v10, v11, v01 = r0[s], r0[sn], r1[sn], r1[s]
                try:
                    f = self.bm.faces.new((v00, v10, v11, v01))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = True
                if wrap_uv is not None:
                    u0, v0, u1, v1 = wrap_uv
                    fa0 = s / float(segs)
                    fa1 = (s + 1) / float(segs)
                    fv0 = ri / max(1.0, float(n_rings - 1))
                    fv1 = (ri + 1) / max(1.0, float(n_rings - 1))
                    uvs = [
                        (u0 + (u1 - u0) * fa0, v0 + (v1 - v0) * fv0),
                        (u0 + (u1 - u0) * fa1, v0 + (v1 - v0) * fv0),
                        (u0 + (u1 - u0) * fa1, v0 + (v1 - v0) * fv1),
                        (u0 + (u1 - u0) * fa0, v0 + (v1 - v0) * fv1),
                    ]
                    for loop, uv in zip(f.loops, uvs):
                        loop[self.uv_layer].uv = uv
                        loop[self.col_layer] = c_lin
                else:
                    for loop in f.loops:
                        loop[self.col_layer] = c_lin
                        loop[self.uv_layer].uv = (loop.vert.co.x * 6.0, loop.vert.co.z * 6.0)
                faces.append(f)

        if close_bot and len(rings[0]) >= 3:
            try:
                fb = self.bm.faces.new(list(reversed(rings[0])))
                fb.material_index = mat_idx
                fb.smooth = False
                c_lin = col_lin(*color_srgb)
                for loop in fb.loops:
                    loop[self.col_layer] = c_lin
                    loop[self.uv_layer].uv = (loop.vert.co.x * 6.0, loop.vert.co.y * 6.0)
                faces.append(fb)
            except ValueError:
                pass
        if close_top and len(rings[-1]) >= 3:
            try:
                ft = self.bm.faces.new(rings[-1])
                ft.material_index = mat_idx
                ft.smooth = False
                c_lin = col_lin(*color_srgb)
                for loop in ft.loops:
                    loop[self.col_layer] = c_lin
                    loop[self.uv_layer].uv = (loop.vert.co.x * 6.0, loop.vert.co.y * 6.0)
                faces.append(ft)
            except ValueError:
                pass

        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def add_tube_along_path(
        self,
        pts_g: list[tuple[float, float, float]],
        radii: float | list[float],
        segs: int,
        mat_idx: int,
        color_srgb: tuple[float, float, float] = (1.0, 1.0, 1.0),
        cap_start: bool = True,
        cap_end: bool = True,
        closed_loop: bool = False,
    ) -> list[bmesh.types.BMFace]:
        """Sweeps a smooth parallel-transport circular tube along a 3D Godot-space polyline."""
        n = len(pts_g)
        if n < 2:
            return []
        bpts = [gvec(*p) for p in pts_g]
        rad_list = [radii] * n if isinstance(radii, (int, float)) else list(radii)

        # Compute tangents and parallel-transport frames (zero twist artifacts!)
        tangents: list[Vector] = []
        for i in range(n):
            if closed_loop:
                t = (bpts[(i + 1) % n] - bpts[(i - 1) % n]).normalized()
            elif i == 0:
                t = (bpts[1] - bpts[0]).normalized()
            elif i == n - 1:
                t = (bpts[-1] - bpts[-2]).normalized()
            else:
                t = (bpts[i + 1] - bpts[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0.0, 0.0, 1.0))
            tangents.append(t)

        # Initial normal perpendicular to tangents[0]
        ref = Vector((0.0, 1.0, 0.0)) if abs(tangents[0].y) < 0.85 else Vector((1.0, 0.0, 0.0))
        norm = tangents[0].cross(ref).normalized()
        binorm = tangents[0].cross(norm).normalized()

        rings: list[list[bmesh.types.BMVert]] = []
        for i in range(n):
            t = tangents[i]
            if i > 0:
                rot_axis = tangents[i - 1].cross(t)
                if rot_axis.length > 1e-6:
                    ang = tangents[i - 1].angle(t)
                    rmat = Matrix.Rotation(ang, 3, rot_axis.normalized())
                    norm = (rmat @ norm).normalized()
                # Re-orthogonalize
                norm = (norm - t * norm.dot(t)).normalized()
                binorm = t.cross(norm).normalized()

            r = rad_list[i]
            ring = []
            for s in range(segs):
                a = (s / float(segs)) * 2.0 * math.pi
                offset = norm * (math.cos(a) * r) + binorm * (math.sin(a) * r)
                ring.append(self.bm.verts.new(bpts[i] + offset))
            rings.append(ring)

        faces: list[bmesh.types.BMFace] = []
        c_lin = col_lin(*color_srgb)
        ring_pairs = [(i, i + 1) for i in range(n - 1)]
        if closed_loop:
            ring_pairs.append((n - 1, 0))

        for i0, i1 in ring_pairs:
            r0, r1 = rings[i0], rings[i1]
            for s in range(segs):
                sn = (s + 1) % segs
                try:
                    f = self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = True
                for loop in f.loops:
                    loop[self.col_layer] = c_lin
                    loop[self.uv_layer].uv = (s / float(segs) * 2.0, i0 * 0.25)
                faces.append(f)

        if not closed_loop and cap_start:
            try:
                f0 = self.bm.faces.new(list(reversed(rings[0])))
                f0.material_index = mat_idx
                f0.smooth = False
                for loop in f0.loops:
                    loop[self.col_layer] = c_lin
                    loop[self.uv_layer].uv = (0.5, 0.5)
                faces.append(f0)
            except ValueError:
                pass
        if not closed_loop and cap_end:
            try:
                f1 = self.bm.faces.new(rings[-1])
                f1.material_index = mat_idx
                f1.smooth = False
                for loop in f1.loops:
                    loop[self.col_layer] = c_lin
                    loop[self.uv_layer].uv = (0.5, 0.5)
                faces.append(f1)
            except ValueError:
                pass

        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def finalize(self, mats: list[bpy.types.Material]) -> bpy.types.Object:
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])
        mesh = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        obj.scale = (1.0, 1.0, 1.0)
        return obj


def sample_catmull_rom(ctrl: list[tuple[float, float, float]], samples_per_seg: int = 8) -> list[tuple[float, float, float]]:
    """Smooth Catmull-Rom interpolation across 3D Godot control points."""
    pts = [Vector(p) for p in ctrl]
    ext = [pts[0] * 2.0 - pts[1]] + pts + [pts[-1] * 2.0 - pts[-2]]
    out: list[tuple[float, float, float]] = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        steps = samples_per_seg if i < len(ext) - 3 else samples_per_seg + 1
        for k in range(steps):
            t = k / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            p = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((p.x, p.y, p.z))
    return out


# ---------------------------------------------------------------------------
# HERO PROP 1: WallArt_South_McMurdoAndSchedule (0.88 x 0.48 m, yaw=0 facing +Z)
#   Mounted at (desk_cx, ftop + 1.52, wall_s_z) where wall_s_z = in_z0 + 0.022
#   Back sits flush against South wall at gz = -0.024 -> ZERO gap!
# ---------------------------------------------------------------------------
def build_wallart_south(mats: list[bpy.types.Material]) -> bpy.types.Object:
    pb = PropBuilder("WallArt_South_McMurdoAndSchedule")
    col_alu = (0.84, 0.86, 0.89)
    col_alu_dk = (0.48, 0.52, 0.57)
    col_steel = (0.90, 0.92, 0.95)

    fw, fh = 0.880, 0.480
    bar = 0.020
    iw, ih = fw - 2.0 * bar, fh - 2.0 * bar  # 0.840 x 0.440 m (exact 1.9091 aspect = 2048 x 1072!)
    z_back = -0.024
    z_front = +0.010
    depth = z_front - z_back  # 0.034 m

    # Backing aluminum chassis plate (flush against wall)
    pb.add_box((0.0, 0.0, z_back + 0.010), (fw - 0.008, fh - 0.008, 0.020), MAT_METAL, col_alu_dk)

    # 4 Precision brushed-aluminum outer frame rails with crisp front chamfer
    pb.add_box((0.0, fh * 0.5 - bar * 0.5, (z_back + z_front) * 0.5), (fw, bar, depth), MAT_METAL, col_alu, bevel=0.003, bevel_segs=2)
    pb.add_box((0.0, -fh * 0.5 + bar * 0.5, (z_back + z_front) * 0.5), (fw, bar, depth), MAT_METAL, col_alu, bevel=0.003, bevel_segs=2)
    pb.add_box((-fw * 0.5 + bar * 0.5, 0.0, (z_back + z_front) * 0.5), (bar, ih, depth), MAT_METAL, col_alu, bevel=0.003, bevel_segs=2)
    pb.add_box((fw * 0.5 - bar * 0.5, 0.0, (z_back + z_front) * 0.5), (bar, ih, depth), MAT_METAL, col_alu, bevel=0.003, bevel_segs=2)

    # Recessed 2K Clinical Art & Felt Backing Quad (gz = +0.001)
    uv_art = px_uv(0.0, 0.0, 2048.0, 1072.0)
    pb.add_textured_quad(
        (-iw * 0.5, -ih * 0.5, +0.001),
        (+iw * 0.5, -ih * 0.5, +0.001),
        (+iw * 0.5, +ih * 0.5, +0.001),
        (-iw * 0.5, +ih * 0.5, +0.001),
        uv_art,
        MAT_GRAPHICS,
        (0.0, 0.0, 1.0),
    )

    # 3D Raised Embroidered McMurdo Patch Medallion (exact pixel-locked circle at px 346, 446, r=266!)
    pcx = -iw * 0.5 + iw * (346.0 / 2048.0)
    pcy = +ih * 0.5 - ih * (446.0 / 1072.0)
    pr = iw * (266.0 / 2048.0)  # ~0.1091 m radius
    u_c = 346.0 / 2048.0
    v_c = 1.0 - 446.0 / 2048.0
    ru = 266.0 / 2048.0
    rv = 266.0 / 2048.0

    # Build smooth 3D pillowed embroidered medallion (center + 2 concentric rings + outer stitch wall)
    segs = 32
    v_center = pb.bm.verts.new(gvec(pcx, pcy, +0.0085))
    ring_mid = []
    ring_edge = []
    ring_base = []
    for s in range(segs):
        a = (s / float(segs)) * 2.0 * math.pi
        ca, sa = math.cos(a), math.sin(a)
        ring_mid.append(pb.bm.verts.new(gvec(pcx + ca * pr * 0.88, pcy + sa * pr * 0.88, +0.0075)))
        ring_edge.append(pb.bm.verts.new(gvec(pcx + ca * pr * 0.99, pcy + sa * pr * 0.99, +0.0052)))
        ring_base.append(pb.bm.verts.new(gvec(pcx + ca * pr * 1.00, pcy + sa * pr * 1.00, +0.0010)))

    patch_faces = []
    c_white = col_lin(1.0, 1.0, 1.0)
    for s in range(segs):
        sn = (s + 1) % segs
        a0 = (s / float(segs)) * 2.0 * math.pi
        a1 = (sn / float(segs)) * 2.0 * math.pi
        # Front center fan (ensure +Z normal)
        f1 = pb.bm.faces.new((v_center, ring_mid[s], ring_mid[sn]))
        f2 = pb.bm.faces.new((ring_mid[s], ring_edge[s], ring_edge[sn], ring_mid[sn]))
        f3 = pb.bm.faces.new((ring_edge[s], ring_base[s], ring_base[sn], ring_edge[sn]))
        for f, uv_list in [
            (
                f1,
                [
                    (u_c, v_c),
                    (u_c + math.cos(a0) * ru * 0.88, v_c + math.sin(a0) * rv * 0.88),
                    (u_c + math.cos(a1) * ru * 0.88, v_c + math.sin(a1) * rv * 0.88),
                ],
            ),
            (
                f2,
                [
                    (u_c + math.cos(a0) * ru * 0.88, v_c + math.sin(a0) * rv * 0.88),
                    (u_c + math.cos(a0) * ru * 0.99, v_c + math.sin(a0) * rv * 0.99),
                    (u_c + math.cos(a1) * ru * 0.99, v_c + math.sin(a1) * rv * 0.99),
                    (u_c + math.cos(a1) * ru * 0.88, v_c + math.sin(a1) * rv * 0.88),
                ],
            ),
            (
                f3,
                [
                    (u_c + math.cos(a0) * ru * 0.99, v_c + math.sin(a0) * rv * 0.99),
                    (u_c + math.cos(a0) * ru * 1.00, v_c + math.sin(a0) * rv * 1.00),
                    (u_c + math.cos(a1) * ru * 1.00, v_c + math.sin(a1) * rv * 1.00),
                    (u_c + math.cos(a1) * ru * 0.99, v_c + math.sin(a1) * rv * 0.99),
                ],
            ),
        ]:
            f.material_index = MAT_GRAPHICS
            f.smooth = True
            for lp, uv in zip(f.loops, uv_list):
                lp[pb.uv_layer].uv = uv
                lp[pb.col_layer] = c_white
            patch_faces.append(f)
    # Verify medallion front normal faces +Z (Blender -Y)
    if patch_faces[0].normal.dot(gvec(0.0, 0.0, 1.0)) < 0.0:
        bmesh.ops.reverse_faces(pb.bm, faces=patch_faces)

    # 3D Brushed-Aluminum Vertical Divider Strip between Left Shadowbox & Right Clinical Chart
    div_x = -iw * 0.5 + iw * (700.0 / 2048.0)
    pb.add_box((div_x, 0.0, +0.0045), (0.008, ih, 0.009), MAT_METAL, col_alu, bevel=0.0012)

    # 3D Engraved Nameplate Bezel Rim under McMurdo Patch (px x=96..596, y=858..986)
    nx0 = -iw * 0.5 + iw * (96.0 / 2048.0)
    nx1 = -iw * 0.5 + iw * (596.0 / 2048.0)
    ny_top = +ih * 0.5 - ih * (858.0 / 1072.0)
    ny_bot = +ih * 0.5 - ih * (986.0 / 1072.0)
    pb.add_box(((nx0 + nx1) * 0.5, (ny_top + ny_bot) * 0.5, +0.0028), (nx1 - nx0 + 0.004, ny_top - ny_bot + 0.004, 0.0036), MAT_METAL, col_alu)
    pb.add_textured_quad(
        (nx0, ny_bot, +0.0052),
        (nx1, ny_bot, +0.0052),
        (nx1, ny_top, +0.0052),
        (nx0, ny_top, +0.0052),
        px_uv(96.0, 858.0, 596.0, 986.0),
        MAT_GRAPHICS,
        (0.0, 0.0, 1.0),
    )

    # 4 Brushed-Steel Magnetic Corner Pins holding the clinical schedule panel
    for mx in [div_x + 0.024, iw * 0.5 - 0.018]:
        for my in [ih * 0.5 - 0.018, -ih * 0.5 + 0.018]:
            pb.add_cylinder((mx, my, +0.0045), 0.0065, 0.0055, 0.007, 14, MAT_METAL, col_steel, rot_yxz_deg=(90.0, 0.0, 0.0))

    return pb.finalize(mats)


# ---------------------------------------------------------------------------
# HERO PROP 2: WallArt_North_StethoscopeHook
#   Mounted at (out_x + in_dir * 3.10, ftop + 1.48, wall_n_z - 0.025), yaw=PI
#   Local +Z points into room (-Z world); North wall inner face is at gz = -0.047!
# ---------------------------------------------------------------------------
def build_wallart_north_stethoscope(mats: list[bpy.types.Material]) -> bpy.types.Object:
    pb = PropBuilder("WallArt_North_StethoscopeHook")
    col_peek = (0.93, 0.94, 0.95)
    col_steel = (0.91, 0.93, 0.96)
    col_rubber = (0.09, 0.10, 0.115)
    col_diaph = (0.92, 0.93, 0.95)

    # 1. Matte-White 3D-Printed PEEK Wall Cleat (flush against North wall at gz = -0.049!)
    pb.add_box((0.0, +0.048, -0.041), (0.062, 0.106, 0.016), MAT_CERAMIC, col_peek, bevel=0.004, bevel_segs=1)
    # Countersunk brushed-steel mounting screws (top & bottom of cleat)
    for sy in [+0.086, +0.010]:
        pb.add_cylinder((0.0, sy, -0.032), 0.0045, 0.0045, 0.004, 10, MAT_METAL, col_steel, rot_yxz_deg=(90.0, 0.0, 0.0))
    # Sculpted curved PEEK cradle arm & retaining horn projecting into room (gz = -0.034 .. +0.024)
    pb.add_box((0.0, +0.044, -0.016), (0.034, 0.022, 0.040), MAT_CERAMIC, col_peek, bevel=0.003, bevel_segs=1)
    pb.add_box((0.0, +0.049, +0.008), (0.036, 0.018, 0.022), MAT_CERAMIC, col_peek, rot_yxz_deg=(-18.0, 0.0, 0.0), bevel=0.003, bevel_segs=1)
    pb.add_box((0.0, +0.061, +0.019), (0.036, 0.022, 0.010), MAT_CERAMIC, col_peek, rot_yxz_deg=(-10.0, 0.0, 0.0), bevel=0.002, bevel_segs=1)

    # 2. Littmann Cardiology IV Stainless Steel Binaural Ear Tubes (twin graceful arcs)
    for side in [-1.0, 1.0]:
        binaural_ctrl = [
            (side * 0.007, +0.046, -0.004),
            (side * 0.024, +0.064, -0.002),
            (side * 0.056, +0.104, +0.002),
            (side * 0.068, +0.146, +0.005),
            (side * 0.054, +0.178, +0.008),
            (side * 0.028, +0.184, +0.012),
        ]
        b_pts = sample_catmull_rom(binaural_ctrl, samples_per_seg=4)
        pb.add_tube_along_path(b_pts, 0.0030, 8, MAT_METAL, col_steel, cap_start=True, cap_end=True)

        # Soft-seal black silicone eartips seated at tips of binaural tubes
        tip_ctrl = [
            (side * 0.031, +0.184, +0.012),
            (side * 0.020, +0.182, +0.014),
            (side * 0.013, +0.179, +0.015),
        ]
        pb.add_tube_along_path(tip_ctrl, [0.0042, 0.0068, 0.0040], 8, MAT_RUBBER, col_rubber, cap_start=True, cap_end=True)

    # Flat curved binaural tension leaf-spring arch connecting lower stainless ear tubes
    spring_ctrl = [
        (-0.036, +0.080, -0.001),
        (-0.018, +0.070, +0.000),
        (0.000, +0.066, +0.001),
        (+0.018, +0.070, +0.000),
        (+0.036, +0.080, -0.001),
    ]
    pb.add_tube_along_path(sample_catmull_rom(spring_ctrl, 3), 0.0024, 6, MAT_METAL, col_steel)

    # Molded rubber Y-junction yoke resting snugly in PEEK saddle
    y_l = sample_catmull_rom([(-0.014, +0.055, -0.003), (-0.006, +0.044, -0.003), (0.0, +0.028, -0.002)], 3)
    y_r = sample_catmull_rom([(+0.014, +0.055, -0.003), (+0.006, +0.044, -0.003), (0.0, +0.028, -0.002)], 3)
    pb.add_tube_along_path(y_l, [0.0046] * len(y_l), 8, MAT_RUBBER, col_rubber)
    pb.add_tube_along_path(y_r, [0.0046] * len(y_r), 8, MAT_RUBBER, col_rubber)

    # 3. Sculpted Matte-Black Coiled Flexible Acoustic Tubing (natural teardrop coil under 0.38g!)
    # Sweeps smoothly down from Y-junction -> wide teardrop loop -> back up over front of saddle -> hangs down to dual-head chestpiece!
    tube_ctrl = [
        (0.000, +0.030, -0.002),
        (-0.026, -0.005, +0.000),
        (-0.072, -0.075, -0.004),
        (-0.082, -0.165, -0.008),
        (-0.044, -0.228, -0.006),
        (+0.026, -0.232, +0.002),
        (+0.078, -0.180, +0.009),
        (+0.082, -0.092, +0.012),
        (+0.048, -0.002, +0.010),
        (+0.012, +0.054, +0.008),   # Passes cleanly over front of PEEK saddle!
        (-0.024, +0.026, +0.014),
        (-0.036, -0.048, +0.016),
        (-0.016, -0.122, +0.015),
        (+0.012, -0.150, +0.014),   # Enters machined stainless chestpiece stem
    ]
    t_pts = sample_catmull_rom(tube_ctrl, samples_per_seg=4)
    pb.add_tube_along_path(t_pts, 0.0058, 10, MAT_RUBBER, col_rubber, cap_start=True, cap_end=True)

    # 4. Precision Machined Stainless Dual-Head Cardiology Chestpiece (at gx=+0.022, gy=-0.164, gz=+0.014)
    ch_x, ch_y, ch_z = +0.022, -0.164, +0.014
    # Angled stainless steel stem collar joining tubing to chestpiece
    stem_pts = [(+0.008, -0.146, +0.014), (ch_x, ch_y, ch_z)]
    pb.add_tube_along_path(stem_pts, [0.0046, 0.0052], 8, MAT_METAL, col_steel)
    # Main stainless drum body (faces +Z out into room)
    pb.add_cylinder((ch_x, ch_y, ch_z), 0.024, 0.024, 0.012, 20, MAT_METAL, col_steel, rot_yxz_deg=(90.0, 0.0, 0.0))
    # Rear pediatric bell cone (-Z side)
    pb.add_cylinder((ch_x, ch_y, ch_z - 0.010), 0.017, 0.011, 0.010, 16, MAT_METAL, col_steel, rot_yxz_deg=(90.0, 0.0, 0.0))
    # Black non-chill silicone diaphragm retaining rim (+Z face)
    pb.add_cylinder((ch_x, ch_y, ch_z + 0.0065), 0.0248, 0.0242, 0.0042, 20, MAT_RUBBER, col_rubber, rot_yxz_deg=(90.0, 0.0, 0.0))
    # Crisp pearlescent-white tunable diaphragm membrane (+Z face)
    pb.add_cylinder((ch_x, ch_y, ch_z + 0.0082), 0.0212, 0.0212, 0.0018, 20, MAT_CERAMIC, col_diaph, rot_yxz_deg=(90.0, 0.0, 0.0))
    # Tiny central stainless acoustic boss pin
    pb.add_cylinder((ch_x, ch_y, ch_z + 0.0094), 0.0038, 0.0032, 0.0014, 10, MAT_METAL, col_steel, rot_yxz_deg=(90.0, 0.0, 0.0))

    return pb.finalize(mats)


# ---------------------------------------------------------------------------
# HERO PROP 3: DeskProp_MintTeaAndOrganizer (y_min = 0.000 m)
#   Placed at (desk_cx - in_dir * 0.44, desk_top_y, in_z0 + 0.40) -> X=7.52, dz=0.40
#   Safe footprint: gx in [-0.15, +0.18], gz in [-0.11, +0.12]
# ---------------------------------------------------------------------------
def build_deskprop_tea_and_organizer(mats: list[bpy.types.Material]) -> bpy.types.Object:
    pb = PropBuilder("DeskProp_MintTeaAndOrganizer")
    col_white = (0.95, 0.96, 0.97)
    col_navy = (0.11, 0.20, 0.34)
    col_gold = (0.84, 0.68, 0.34)
    col_tea = (0.64, 0.46, 0.14)
    col_mint = (0.18, 0.46, 0.26)
    col_tin = (0.86, 0.88, 0.90)
    col_peek = (0.91, 0.92, 0.94)
    col_steel = (0.90, 0.92, 0.95)
    col_crimson = (0.72, 0.16, 0.18)
    col_rubber = (0.12, 0.14, 0.17)

    # --- A. IMMACULATE WHITE/NAVY CERAMIC TEACUP & SAUCER (gx=-0.086, gz=+0.034) ---
    cx, cz = -0.086, +0.034
    saucer_prof = [
        (0.032, 0.000),
        (0.038, 0.001),
        (0.060, 0.008),
        (0.068, 0.015),
        (0.066, 0.0165),
        (0.056, 0.011),
        (0.032, 0.0055),
        (0.002, 0.0055),
    ]
    pb.add_lathe(
        (cx, 0.0, cz),
        saucer_prof,
        20,
        MAT_CERAMIC,
        col_white,
        close_bot=True,
        close_top=True,
        per_ring_colors={2: col_navy, 3: col_navy},
    )

    cup_prof = [
        (0.025, 0.0055),
        (0.028, 0.007),
        (0.036, 0.028),
        (0.041, 0.056),
        (0.042, 0.068),
        (0.041, 0.072),
        (0.0385, 0.072),
        (0.0365, 0.058),
        (0.032, 0.026),
        (0.022, 0.012),
        (0.002, 0.012),
    ]
    pb.add_lathe(
        (cx, 0.0, cz),
        cup_prof,
        20,
        MAT_CERAMIC,
        col_white,
        close_bot=True,
        close_top=True,
        per_ring_colors={3: col_navy, 4: col_gold},
    )
    # Sculpted curved C-ear teacup handle (angled +25 deg toward +X/+Z)
    ang = math.radians(-22.0)
    ca, sa = math.cos(ang), math.sin(ang)
    h_local = [
        (0.039, 0.058, 0.0),
        (0.055, 0.058, 0.0),
        (0.060, 0.044, 0.0),
        (0.054, 0.028, 0.0),
        (0.034, 0.022, 0.0),
    ]
    h_pts = [(cx + p[0] * ca, p[1], cz + p[0] * sa) for p in h_local]
    pb.add_tube_along_path(sample_catmull_rom(h_pts, 4), 0.0038, 8, MAT_CERAMIC, col_white)

    # Warm golden-amber Moroccan mint tea liquid meniscus + 2 tiny floating mint leaves
    pb.add_cylinder((cx, 0.056, cz), 0.0368, 0.0368, 0.003, 18, MAT_CERAMIC, col_tea)
    pb.add_box((cx - 0.006, 0.0582, cz + 0.004), (0.014, 0.0018, 0.008), MAT_RUBBER, col_mint, rot_yxz_deg=(0.0, 28.0, 0.0))
    pb.add_box((cx + 0.008, 0.0582, cz - 0.005), (0.011, 0.0018, 0.006), MAT_RUBBER, col_mint, rot_yxz_deg=(0.0, -36.0, 0.0))

    # --- B. AIRTIGHT BRUSHED-TIN MOROCCAN MINT TEA CADDY (gx=-0.008, gz=-0.048) ---
    tx, tz = -0.008, -0.048
    tr = 0.039
    # Rolled brushed-tin base foot + rim
    pb.add_cylinder((tx, 0.005, tz), tr * 0.96, tr * 1.01, 0.010, 20, MAT_METAL, col_tin)
    # Main cylindrical wrapped 2K "MOROCCAN MINT" label sleeve (y = 0.010 .. 0.090)
    uv_mint = px_uv(0.0, 1096.0, 820.0, 1620.0)
    pb.add_lathe(
        (tx, 0.0, tz),
        [(tr, 0.010), (tr, 0.090)],
        24,
        MAT_GRAPHICS,
        (1.0, 1.0, 1.0),
        wrap_uv=uv_mint,
        yaw_deg=-6.0,  # Faces squarely +Z right toward player!
    )
    # Brushed-tin upper shoulder, dark silicone airtight gasket groove, and stepped friction lid
    pb.add_cylinder((tx, 0.093, tz), tr * 1.01, tr * 0.99, 0.006, 20, MAT_METAL, col_tin)
    pb.add_cylinder((tx, 0.097, tz), tr * 0.96, tr * 0.96, 0.003, 20, MAT_RUBBER, col_rubber)
    pb.add_cylinder((tx, 0.104, tz), tr * 1.02, tr * 1.00, 0.012, 20, MAT_METAL, col_tin)
    pb.add_cylinder((tx, 0.111, tz), tr * 0.88, tr * 0.82, 0.004, 20, MAT_METAL, col_tin)

    # --- C. PRECISION GEOMETRIC 3D-PRINTED PEEK DESK ORGANIZER + INSTRUMENTS (gx=+0.088, gz=-0.010) ---
    ox, oz = +0.088, -0.010
    # Stepped minimalist architectural PEEK organizer (rear tall instrument holder + front shallow tray)
    pb.add_box((ox, 0.004, oz), (0.118, 0.008, 0.096), MAT_CERAMIC, col_peek)
    # Rear 4 walls around tall pen/tool chamber (internal cavity clean!)
    pb.add_box((ox, 0.046, oz - 0.044), (0.118, 0.084, 0.008), MAT_CERAMIC, col_peek)
    pb.add_box((ox, 0.046, oz - 0.002), (0.118, 0.084, 0.007), MAT_CERAMIC, col_peek)
    pb.add_box((ox - 0.055, 0.046, oz - 0.023), (0.008, 0.084, 0.048), MAT_CERAMIC, col_peek)
    pb.add_box((ox + 0.055, 0.046, oz - 0.023), (0.008, 0.084, 0.048), MAT_CERAMIC, col_peek)
    # Center divider inside tall well
    pb.add_box((ox - 0.006, 0.042, oz - 0.023), (0.006, 0.076, 0.042), MAT_CERAMIC, col_peek)
    # Front stepped shallow tray (height 0.026 m)
    pb.add_box((ox, 0.014, oz + 0.044), (0.118, 0.024, 0.008), MAT_CERAMIC, col_peek)
    pb.add_box((ox - 0.055, 0.014, oz + 0.022), (0.008, 0.024, 0.048), MAT_CERAMIC, col_peek)
    pb.add_box((ox + 0.055, 0.014, oz + 0.022), (0.008, 0.024, 0.048), MAT_CERAMIC, col_peek)
    # Navy silicone liner mat inside front tray + compact silver dosimeter USB fob resting inside!
    pb.add_box((ox, 0.009, oz + 0.022), (0.100, 0.003, 0.036), MAT_RUBBER, col_navy)
    pb.add_box((ox - 0.016, 0.014, oz + 0.022), (0.044, 0.008, 0.016), MAT_METAL, col_steel, rot_yxz_deg=(0.0, 6.0, 0.0), bevel=0.0015)
    pb.add_box((ox + 0.028, 0.013, oz + 0.022), (0.022, 0.005, 0.014), MAT_CERAMIC, col_crimson, rot_yxz_deg=(0.0, -4.0, 0.0))

    # 1) Machined Brushed-Aluminum Surgical Penlight (left well, tilted gently)
    pb.add_cylinder((ox - 0.034, 0.078, oz - 0.022), 0.0062, 0.0062, 0.136, 14, MAT_METAL, col_steel, rot_yxz_deg=(4.0, 0.0, 6.0))
    pb.add_cylinder((ox - 0.041, 0.146, oz - 0.018), 0.0046, 0.0036, 0.008, 12, MAT_CERAMIC, (1.0, 0.98, 0.92), rot_yxz_deg=(4.0, 0.0, 6.0))
    # Pocket clip on penlight
    pb.add_box((ox - 0.034, 0.114, oz - 0.014), (0.0028, 0.042, 0.003), MAT_METAL, col_steel, rot_yxz_deg=(4.0, 0.0, 6.0))

    # 2) Two Fine Clinical Charting Pens (navy & crimson barrels with brushed-steel clips)
    pb.add_cylinder((ox - 0.018, 0.076, oz - 0.028), 0.0042, 0.0042, 0.138, 10, MAT_CERAMIC, col_navy, rot_yxz_deg=(-5.0, 0.0, -4.0))
    pb.add_cylinder((ox - 0.013, 0.146, oz - 0.034), 0.0042, 0.0020, 0.012, 10, MAT_METAL, col_steel, rot_yxz_deg=(-5.0, 0.0, -4.0))
    pb.add_cylinder((ox + 0.008, 0.074, oz - 0.018), 0.0042, 0.0042, 0.134, 10, MAT_CERAMIC, col_crimson, rot_yxz_deg=(6.0, 0.0, -7.0))
    pb.add_cylinder((ox + 0.016, 0.142, oz - 0.011), 0.0042, 0.0020, 0.012, 10, MAT_METAL, col_steel, rot_yxz_deg=(6.0, 0.0, -7.0))

    # 3) Iconic Taylor Neurological Reflex Hammer (right well — unmistakable crimson triangular rubber head!)
    rx_h, ry_h, rz_h = ox + 0.032, 0.088, oz - 0.024
    # Flat tapered chrome steel shaft
    pb.add_box((rx_h, ry_h, rz_h), (0.008, 0.156, 0.0035), MAT_METAL, col_steel, rot_yxz_deg=(-4.0, 12.0, -8.0), bevel=0.001)
    # Iconic triangular Taylor crimson rubber percussion head at top (gx=+0.044, gy=0.166)
    hx, hy, hz = rx_h + 0.011, 0.165, rz_h - 0.006
    # Build crisp beveled triangular prism in Godot space!
    tri_pts = [
        (hx - 0.026, hy + 0.016, hz),  # upper-left blunt strike corner
        (hx + 0.028, hy + 0.002, hz),  # right tapered strike apex
        (hx - 0.016, hy - 0.018, hz),  # lower-left heel corner
    ]
    half_t = 0.0075
    vf = [pb.bm.verts.new(gvec(p[0], p[1], p[2] + half_t)) for p in tri_pts]
    vb = [pb.bm.verts.new(gvec(p[0], p[1], p[2] - half_t)) for p in tri_pts]
    tfaces = [
        pb.bm.faces.new(vf),
        pb.bm.faces.new(list(reversed(vb))),
    ]
    for i in range(3):
        j = (i + 1) % 3
        tfaces.append(pb.bm.faces.new((vf[i], vb[i], vb[j], vf[j])))
    tedges = list({e for f in tfaces for e in f.edges})
    bres = bmesh.ops.bevel(pb.bm, geom=tedges, offset=0.0025, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    all_tf = list(
        {f for f in tfaces if f.is_valid}
        | set(bres["faces"])
        | {f for v in bres["verts"] if v.is_valid for f in v.link_faces}
    )
    bmesh.ops.recalc_face_normals(pb.bm, faces=all_tf)
    pb._paint_faces(all_tf, MAT_RUBBER, col_crimson, smooth=True)
    # Chrome bracket clamp wrapping center of hammer head
    pb.add_box((hx - 0.002, hy - 0.002, hz), (0.012, 0.018, 0.017), MAT_METAL, col_steel, rot_yxz_deg=(0.0, 0.0, -8.0))

    return pb.finalize(mats)


# ---------------------------------------------------------------------------
# HERO PROP 4: DeskProp_TabletStandAndBinders (y_min = 0.000 m)
#   Placed at (desk_cx + in_dir * 0.46, desk_top_y, in_z0 + 0.32) -> X=6.62, dz=0.32
#   Binders sit on bare wood (y=0.0, gx in [-0.245..-0.160], gz in [-0.260..-0.050])
#   Tablet Stand sits cleanly on 6mm leather desk mat (y=0.006, gx=-0.072, gz=+0.095)
#   ZERO overlap with generic mug (dx=-0.09, dz=-0.07) or mouse (dx=+0.065, dz=+0.13)!
# ---------------------------------------------------------------------------
def build_deskprop_tablet_and_binders(mats: list[bpy.types.Material]) -> bpy.types.Object:
    pb = PropBuilder("DeskProp_TabletStandAndBinders")
    col_alu = (0.82, 0.85, 0.88)
    col_gunmetal = (0.24, 0.27, 0.31)
    col_rubber = (0.10, 0.11, 0.13)
    col_paper = (0.94, 0.93, 0.90)

    # --- A. 3 LASER-ALIGNED COMPLIANCE BINDERS IN SLIM ALUMINUM TRAY (y_min = 0.000) ---
    bx0 = -0.244
    bz_c = -0.155
    b_w, b_h, b_d = 0.026, 0.252, 0.208
    gap = 0.002
    tray_w = 3 * b_w + 2 * gap + 0.008  # 0.090 m -> gx in [-0.248..-0.158]
    tray_cx = bx0 + 1.5 * b_w + gap - 0.004

    # Precision brushed-aluminum base tray & low side lips (y = 0.000 .. 0.005)
    pb.add_box((tray_cx, 0.0025, bz_c), (tray_w, 0.005, b_d + 0.006), MAT_METAL, col_alu, bevel=0.001)
    for sx in [-1.0, 1.0]:
        pb.add_box((tray_cx + sx * (tray_w * 0.5 - 0.002), 0.058, bz_c - 0.02), (0.0035, 0.110, 0.140), MAT_METAL, col_alu, bevel=0.001)

    binder_specs = [
        ((0.10, 0.18, 0.30), px_uv(844.0, 1100.0, 1006.0, 1614.0)),   # MED-01 Navy
        ((0.93, 0.94, 0.96), px_uv(1018.0, 1100.0, 1180.0, 1614.0)),  # MED-02 Clinical White
        ((0.66, 0.14, 0.17), px_uv(1192.0, 1100.0, 1354.0, 1614.0)),  # MED-03 Crimson
    ]
    for bi, (bcol, uv_spine) in enumerate(binder_specs):
        cx = bx0 + bi * (b_w + gap) + b_w * 0.5
        y_base = 0.005
        # Left & right rigid binder cover boards + back spine shell
        pb.add_box((cx - b_w * 0.5 + 0.0022, y_base + b_h * 0.5, bz_c), (0.0042, b_h, b_d), MAT_CERAMIC, bcol, bevel=0.0008)
        pb.add_box((cx + b_w * 0.5 - 0.0022, y_base + b_h * 0.5, bz_c), (0.0042, b_h, b_d), MAT_CERAMIC, bcol, bevel=0.0008)
        pb.add_box((cx, y_base + b_h * 0.5, bz_c + b_d * 0.5 - 0.003), (b_w, b_h, 0.006), MAT_CERAMIC, bcol, bevel=0.0012)
        # Crisp interior paper sheets block (visible from top & rear!)
        pb.add_box((cx, y_base + b_h * 0.5, bz_c - 0.003), (b_w - 0.009, b_h - 0.010, b_d - 0.010), MAT_CERAMIC, col_paper)
        # Crisp 2K Spine Typography Quad facing +Z
        z_sp = bz_c + b_d * 0.5 + 0.0006
        pb.add_textured_quad(
            (cx - b_w * 0.46, y_base + 0.004, z_sp),
            (cx + b_w * 0.46, y_base + 0.004, z_sp),
            (cx + b_w * 0.46, y_base + b_h - 0.004, z_sp),
            (cx - b_w * 0.46, y_base + b_h - 0.004, z_sp),
            uv_spine,
            MAT_GRAPHICS,
            (0.0, 0.0, 1.0),
        )

    # --- B. CNC ANODIZED ALUMINUM STAND + GLOWING MED-OS CLINICAL TABLET ---
    # Sits cleanly at gx=-0.072, gz=+0.095 on the 6mm leather desk mat (y=0.006), rotated yaw=+18 deg!
    tcx, tcy, tcz = -0.072, 0.006, +0.095
    yaw = math.radians(18.0)
    cyw, syw = math.cos(yaw), math.sin(yaw)

    def txf(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        # Rotate around local Godot Y by yaw (+18 deg turns +Z slightly toward +X / desk chair!)
        wx = tcx + lx * cyw + lz * syw
        wz = tcz - lx * syw + lz * cyw
        return (wx, tcy + ly, wz)

    # Flat machined aluminum baseplate (0.084 W x 0.096 D x 0.0045 H) + silicone underside pads
    pb.add_box(txf(0.0, 0.0032, 0.0), (0.084, 0.0045, 0.096), MAT_METAL, col_alu, rot_yxz_deg=(0.0, 18.0, 0.0), bevel=0.0012)
    pb.add_box(txf(0.0, 0.0008, 0.0), (0.078, 0.0016, 0.090), MAT_RUBBER, col_rubber, rot_yxz_deg=(0.0, 18.0, 0.0))

    # Swept angled cantilevered anodized aluminum rear strut (twin legs with center cable gap)
    for sx in [-0.024, +0.024]:
        pb.add_box(txf(sx, 0.068, -0.022), (0.018, 0.132, 0.0055), MAT_METAL, col_alu, rot_yxz_deg=(-22.0, 18.0, 0.0), bevel=0.0012)
    pb.add_box(txf(0.0, 0.118, -0.042), (0.072, 0.026, 0.0055), MAT_METAL, col_alu, rot_yxz_deg=(-22.0, 18.0, 0.0), bevel=0.0012)

    # Curved front cradle ledge & silicone cushion strip holding tablet bottom
    pb.add_box(txf(0.0, 0.044, +0.022), (0.084, 0.005, 0.024), MAT_METAL, col_alu, rot_yxz_deg=(68.0, 18.0, 0.0), bevel=0.001)
    pb.add_box(txf(0.0, 0.052, +0.032), (0.084, 0.015, 0.005), MAT_METAL, col_alu, rot_yxz_deg=(-22.0, 18.0, 0.0), bevel=0.001)

    # Sleek 11" Clinical Medical Tablet (0.152 W x 0.204 H x 0.008 D, tilted back 22 deg)
    tw, th, td = 0.152, 0.204, 0.0085
    # Tablet center in stand local space (sits snugly against strut & ledge)
    tlx, tly, tlz = 0.0, 0.140, -0.008
    pb.add_box(txf(tlx, tly, tlz), (tw, th, td), MAT_METAL, col_gunmetal, rot_yxz_deg=(-22.0, 18.0, 0.0), bevel=0.002, bevel_segs=2)

    # Glowing MED-OS 4.2 Clinical Screen Quad (flush on tablet +Z face, exact 3:4 portrait UV x=128..896!)
    # Compute exact 4 corners of screen in tablet local coordinates, then tilt (-22 deg X) & yaw (+18 deg Y)!
    sw, sh = tw - 0.014, th - 0.016
    tilt = math.radians(-22.0)
    ct, st = math.cos(tilt), math.sin(tilt)
    z_off = td * 0.5 + 0.0006

    def screen_pt(u_x: float, u_y: float) -> tuple[float, float, float]:
        # Local X-tilt around tablet center: y' = y*ct - z*st, z' = y*st + z*ct
        # Wait: negative X-tilt in Godot tilts top (+Y) BACKWARD (-Z) and front (+Z) UPWARD (+Y)!
        # Let's verify: right-hand rule around +X: +Y -> +Z for +angle, so for -22 deg:
        # y' = y*cos(-22) - z*sin(-22) = y*ct + z*|st|  (front +z shifts UP!)
        # z' = y*sin(-22) + z*cos(-22) = -y*|st| + z*ct (top +y shifts BACK -z!)
        ly = tly + u_y * ct - z_off * st
        lz = tlz + u_y * st + z_off * ct
        return txf(tlx + u_x, ly, lz)

    # Outward screen normal: (0, -sin(-22), cos(-22)) rotated by yaw +18 deg
    n_ly = -st
    n_lz = ct
    n_g = (n_lz * syw, n_ly, n_lz * cyw)
    uv_scr = px_uv(128.0, 0.0, 896.0, 1024.0, 1024.0, 1024.0)
    pb.add_textured_quad(
        screen_pt(-sw * 0.5, -sh * 0.5),
        screen_pt(+sw * 0.5, -sh * 0.5),
        screen_pt(+sw * 0.5, +sh * 0.5),
        screen_pt(-sw * 0.5, +sh * 0.5),
        uv_scr,
        MAT_TABLET,
        n_g,
    )

    return pb.finalize(mats)


# ---------------------------------------------------------------------------
# HERO PROP 5: Caddy_MedBagAndRunningShoes (y_min = 0.000 m)
#   Placed on South-wall entry caddy bench at (caddy_cx, caddy_top_y, in_z0 + 0.19)
#   Safe bench surface: gx in [-0.36, +0.36], gz in [-0.16, +0.16], height < 0.45 m
# ---------------------------------------------------------------------------
def _add_running_shoe(
    pb: PropBuilder,
    cx: float,
    cz: float,
    mirror_x: float,  # -1.0 = left shoe, +1.0 = right shoe
    yaw_deg: float = 0.0,
) -> None:
    """Sculpts a realistic clean athletic T2-treadmill running shoe (anatomical lofted last + rocker midsole!)."""
    col_sole_dk = (0.14, 0.16, 0.19)
    col_midsole = (0.95, 0.96, 0.97)
    col_navy_mesh = (0.20, 0.30, 0.46)
    col_slate_trim = (0.52, 0.60, 0.70)
    col_white = (0.96, 0.97, 0.98)
    col_crimson = (0.74, 0.18, 0.22)
    col_lining = (0.10, 0.13, 0.18)

    yaw = math.radians(yaw_deg)
    cy, sy = math.cos(yaw), math.sin(yaw)

    def spt(lx: float, ly: float, lz: float) -> Vector:
        # Mirror medial/lateral asymmetry cleanly via mirror_x
        mx = lx * mirror_x
        wx = cx + mx * cy + lz * sy
        wz = cz - mx * sy + lz * cy
        return gvec(wx, ly, wz)

    # 8 lengthwise stations from heel (z=-0.128) to toe tip (z=+0.134)
    # Each station: (z, x_in, x_out, y_bot, y_mid_top, y_upper_top)
    stations = [
        (-0.128, -0.026, +0.026, 0.005, 0.036, 0.088),  # heel back
        (-0.098, -0.036, +0.038, 0.000, 0.034, 0.096),  # heel counter crest
        (-0.056, -0.034, +0.037, 0.000, 0.032, 0.072),  # ankle dip
        (-0.012, -0.031, +0.038, 0.002, 0.028, 0.082),  # instep / lace throat
        (+0.034, -0.039, +0.044, 0.000, 0.025, 0.068),  # ball / forefoot widest
        (+0.078, -0.041, +0.044, 0.001, 0.022, 0.052),  # toe box mid
        (+0.112, -0.032, +0.034, 0.006, 0.021, 0.039),  # toe taper
        (+0.134, -0.015, +0.015, 0.014, 0.023, 0.029),  # sculpted toe spring nose
    ]

    # Helper to loft a closed cross-section band along stations
    def loft_band(
        cross_fn,
        mat_idx: int,
        col_srgb: tuple[float, float, float],
        cap_ends: bool = True,
    ):
        rings = []
        for st in stations:
            pts = cross_fn(*st)
            rings.append([pb.bm.verts.new(spt(*p)) for p in pts])
        faces = []
        c_lin = col_lin(*col_srgb)
        n_ring_pts = len(rings[0])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_ring_pts):
                jn = (j + 1) % n_ring_pts
                try:
                    f = pb.bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                except ValueError:
                    continue
                f.material_index = mat_idx
                f.smooth = True
                for lp in f.loops:
                    lp[pb.col_layer] = c_lin
                    lp[pb.uv_layer].uv = (lp.vert.co.x * 8.0, lp.vert.co.y * 8.0)
                faces.append(f)
        if cap_ends:
            for rcap, rev in [(rings[0], True), (rings[-1], False)]:
                try:
                    fc = pb.bm.faces.new(list(reversed(rcap)) if rev else rcap)
                    fc.material_index = mat_idx
                    fc.smooth = True
                    for lp in fc.loops:
                        lp[pb.col_layer] = c_lin
                        lp[pb.uv_layer].uv = (0.5, 0.5)
                    faces.append(fc)
                except ValueError:
                    pass
        bmesh.ops.recalc_face_normals(pb.bm, faces=faces)

    # 1. Dark carbon-rubber tread outsole (bottom 0..6 mm)
    def outsole_ring(z, xi, xo, yb, ym, yu):
        yt = yb + 0.0065
        return [
            (xi * 0.92, yb, z),
            (xo * 0.92, yb, z),
            (xo * 1.00, yt, z),
            (xi * 1.00, yt, z),
        ]

    loft_band(outsole_ring, MAT_RUBBER, col_sole_dk)

    # 2. Crisp-white contoured EVA cushioned rocker midsole
    def midsole_ring(z, xi, xo, yb, ym, yu):
        y0 = yb + 0.006
        ymid = (y0 + ym) * 0.5
        return [
            (xi * 1.01, y0, z),
            (xo * 1.01, y0, z),
            (xo * 1.06, ymid, z),
            (xo * 0.98, ym, z),
            (xi * 0.98, ym, z),
            (xi * 1.06, ymid, z),
        ]

    loft_band(midsole_ring, MAT_CERAMIC, col_midsole)

    # 3. Breathable deep-navy athletic knit upper (rounded domed arch cross-section!)
    def upper_ring(z, xi, xo, yb, ym, yu):
        y0 = ym - 0.002
        xc = (xi + xo) * 0.5
        hw = (xo - xi) * 0.5
        h = max(0.006, yu - y0)
        return [
            (xi * 0.96, y0, z),
            (xo * 0.96, y0, z),
            (xo * 0.92, y0 + h * 0.48, z),
            (xc + hw * 0.54, y0 + h * 0.88, z),
            (xc, yu, z),
            (xc - hw * 0.54, y0 + h * 0.88, z),
            (xi * 0.92, y0 + h * 0.48, z),
        ]

    loft_band(upper_ring, MAT_RUBBER, col_navy_mesh)

    # 4. Dark shadowed interior ankle opening + padded white-slate collar rim + tongue
    col_opening_pts = [
        (0.0, 0.085, -0.072),
    ]
    # Recessed dark sock liner opening on heel/midfoot top
    pb.add_cylinder(
        (cx - 0.002 * mirror_x * cy - 0.068 * sy, 0.078, cz + 0.002 * mirror_x * sy - 0.068 * cy),
        0.027,
        0.031,
        0.022,
        16,
        MAT_RUBBER,
        col_lining,
        rot_yxz_deg=(-12.0, yaw_deg, 0.0),
    )
    # Cushioned tongue rising above instep
    pb.add_box(
        (cx - 0.001 * mirror_x * cy - 0.012 * sy, 0.088, cz + 0.001 * mirror_x * sy - 0.012 * cy),
        (0.044, 0.032, 0.012),
        MAT_RUBBER,
        col_slate_trim,
        rot_yxz_deg=(-36.0, yaw_deg, 0.0),
        bevel=0.004,
        bevel_segs=2,
    )
    # Heel stabilizer clip (crimson accent tab at rear midsole!)
    pb.add_box(
        (cx - 0.122 * sy, 0.034, cz - 0.122 * cy),
        (0.056, 0.016, 0.018),
        MAT_CERAMIC,
        col_crimson,
        rot_yxz_deg=(0.0, yaw_deg, 0.0),
        bevel=0.003,
    )
    # Crisp white athletic side stripe tucked cleanly onto midfoot saddle + 4 neat criss-cross laces
    for side_s in [-1.0, 1.0]:
        lx_s = side_s * 0.0365
        wx = cx + (lx_s * mirror_x) * cy + 0.022 * sy
        wz = cz - (lx_s * mirror_x) * sy + 0.022 * cy
        pb.add_box((wx, 0.044, wz), (0.0035, 0.010, 0.052), MAT_CERAMIC, col_white, rot_yxz_deg=(-9.0, yaw_deg, 0.0), bevel=0.001)
    for li in range(4):
        lz_l = -0.016 + li * 0.018
        ly_l = 0.082 - li * 0.005
        wx = cx + lz_l * sy
        wz = cz + lz_l * cy
        pb.add_box((wx, ly_l, wz), (0.036, 0.0045, 0.006), MAT_CERAMIC, col_white, rot_yxz_deg=(16.0, yaw_deg, 0.0), bevel=0.0012)


def build_caddy_medbag_and_shoes(mats: list[bpy.types.Material]) -> bpy.types.Object:
    pb = PropBuilder("Caddy_MedBagAndRunningShoes")
    col_red = (0.72, 0.13, 0.16)
    col_red_dk = (0.48, 0.09, 0.12)
    col_charcoal = (0.14, 0.16, 0.19)
    col_steel = (0.86, 0.89, 0.92)

    # --- A. COMPACT HARD-SHELL RED-ACCENTED EMERGENCY FIRST-RESPONDER GRAB POUCH ---
    # Placed left side of caddy bench: gx=-0.180, gz=+0.004, y_min=0.000, size 0.270 W x 0.176 H x 0.184 D
    mx, mz = -0.180, +0.004
    mw, mh, md = 0.268, 0.172, 0.182
    bag_yaw = 4.0

    # Armored dark charcoal molded EVA base feet (y = 0.000 .. 0.014)
    pb.add_box((mx, 0.008, mz), (mw - 0.012, 0.016, md - 0.012), MAT_RUBBER, col_charcoal, rot_yxz_deg=(0.0, bag_yaw, 0.0), bevel=0.005, bevel_segs=2)

    # Main sculpted crimson thermoformed hard-shell clamshell body (front & rear halves separated by recessed charcoal zipper track!)
    pb.add_box((mx, 0.092, mz), (mw, mh - 0.012, md), MAT_RUBBER, col_red, rot_yxz_deg=(0.0, bag_yaw, 0.0), bevel=0.018, bevel_segs=3)
    # Recessed ballistic charcoal perimeter zipper gusset band
    pb.add_box((mx, 0.092, mz), (mw + 0.003, mh - 0.010, 0.024), MAT_RUBBER, col_charcoal, rot_yxz_deg=(0.0, bag_yaw, 0.0), bevel=0.004)
    # Structural molded EVA reinforcement ribs on front/top shoulders
    for rx_off in [-0.088, +0.088]:
        pb.add_box((mx + rx_off, 0.092, mz), (0.016, mh - 0.030, md + 0.005), MAT_CERAMIC, col_red_dk, rot_yxz_deg=(0.0, bag_yaw, 0.0), bevel=0.004)

    # Crisp 2K "FIRST RESPONDER · H1-MED TRAUMA" Front Emblem Panel (+Z face!)
    ang = math.radians(bag_yaw)
    ca, sa = math.cos(ang), math.sin(ang)

    def bag_pt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (mx + lx * ca + lz * sa, ly, mz - lx * sa + lz * ca)

    pw, ph = 0.176, 0.126
    z_f = md * 0.5 + 0.0025
    pb.add_box(bag_pt(0.0, 0.094, md * 0.5 - 0.001), (pw + 0.006, ph + 0.006, 0.006), MAT_RUBBER, col_charcoal, rot_yxz_deg=(0.0, bag_yaw, 0.0), bevel=0.0015)
    pb.add_textured_quad(
        bag_pt(-pw * 0.5, 0.094 - ph * 0.5, z_f),
        bag_pt(+pw * 0.5, 0.094 - ph * 0.5, z_f),
        bag_pt(+pw * 0.5, 0.094 + ph * 0.5, z_f),
        bag_pt(-pw * 0.5, 0.094 + ph * 0.5, z_f),
        px_uv(1380.0, 1096.0, 2040.0, 1620.0),
        MAT_GRAPHICS,
        (sa, 0.0, ca),
    )

    # Ergonomic Rubberized Top Carry Handle + Brushed-Steel Anchor D-Rings + Dual Zipper Pulls
    handle_ctrl = [
        bag_pt(-0.068, mh + 0.002, 0.0),
        bag_pt(-0.056, mh + 0.034, 0.0),
        bag_pt(0.0, mh + 0.040, 0.0),
        bag_pt(+0.056, mh + 0.034, 0.0),
        bag_pt(+0.068, mh + 0.002, 0.0),
    ]
    pb.add_tube_along_path(sample_catmull_rom(handle_ctrl, 5), 0.0075, 10, MAT_RUBBER, col_charcoal)
    for sx in [-0.070, +0.070]:
        pb.add_box(bag_pt(sx, mh + 0.002, 0.0), (0.018, 0.012, 0.022), MAT_METAL, col_steel, rot_yxz_deg=(0.0, bag_yaw, 0.0), bevel=0.002)
    # Twin brushed-steel zipper pulls at top-right shoulder
    for zx in [+0.022, +0.038]:
        pb.add_box(bag_pt(zx, mh + 0.006, +0.004), (0.009, 0.016, 0.004), MAT_METAL, col_steel, rot_yxz_deg=(24.0, bag_yaw, 0.0))

    # --- B. PAIR OF NEATLY ALIGNED CLEAN ATHLETIC T2 RUNNING SHOES (Right Side of Bench) ---
    _add_running_shoe(pb, cx=+0.105, cz=+0.004, mirror_x=-1.0, yaw_deg=0.0)
    _add_running_shoe(pb, cx=+0.228, cz=+0.004, mirror_x=+1.0, yaw_deg=0.0)

    return pb.finalize(mats)


# ---------------------------------------------------------------------------
# HERO PROP 6: ShelfTop_MedManualsAndLamp (y_min = 0.000 m)
#   Placed on top of desk-left bookcase at (shelf_cx, ftop + 1.90, in_z0 + 0.19)
#   Safe surface: gx in [-0.38, +0.38], gz in [-0.15, +0.16], height < 0.55 m
# ---------------------------------------------------------------------------
def build_shelftop_manuals_and_case(mats: list[bpy.types.Material]) -> bpy.types.Object:
    pb = PropBuilder("ShelfTop_MedManualsAndLamp")
    col_steel = (0.84, 0.87, 0.90)
    col_alu = (0.78, 0.81, 0.85)
    col_rubber = (0.12, 0.13, 0.15)
    col_paper = (0.93, 0.91, 0.86)
    col_peek = (0.92, 0.93, 0.95)
    col_glass = (0.82, 0.93, 0.96)

    # --- A. 6 HARDCOVER AEROSPACE-MEDICINE REFERENCE VOLUMES + TWIN BRUSHED-STEEL BOOKENDS ---
    book_specs = [
        # (thickness, height, depth, board_col_srgb, spine_idx)
        (0.044, 0.254, 0.190, (0.09, 0.17, 0.28), 0),  # AEROSPACE MEDICINE (Navy)
        (0.048, 0.248, 0.186, (0.46, 0.11, 0.14), 1),  # TINTINALLI ER MEDICINE (Crimson)
        (0.038, 0.236, 0.176, (0.13, 0.27, 0.32), 2),  # 0.38G BONE PHYSIOLOGY (Slate Teal)
        (0.036, 0.242, 0.182, (0.17, 0.20, 0.25), 3),  # RADIATION DOSIMETRY (Charcoal)
        (0.040, 0.228, 0.172, (0.88, 0.86, 0.82), 4),  # POLAR & ANTARCTIC MED (Ivory)
        (0.042, 0.246, 0.184, (0.12, 0.23, 0.20), 5),  # ARCADIA CLINICAL SOP (Forest Slate)
    ]

    cur_x = -0.272
    book_z_front = +0.096  # All spines laser-aligned to front plane!

    # Left L-profile heavy brushed-steel bookend (y_min = 0.000)
    pb.add_box((cur_x - 0.004, 0.092, book_z_front - 0.092), (0.0045, 0.180, 0.140), MAT_METAL, col_steel)
    pb.add_box((cur_x - 0.042, 0.0025, book_z_front - 0.092), (0.080, 0.0045, 0.140), MAT_METAL, col_steel)
    # Bracing rib on left bookend
    pb.add_box((cur_x - 0.022, 0.034, book_z_front - 0.092), (0.036, 0.060, 0.005), MAT_METAL, col_steel)

    for thick, bh, bd, bcol, si in book_specs:
        cx = cur_x + thick * 0.5
        cz = book_z_front - bd * 0.5
        # Left & right overhanging hardcover boards + rear recessed page block
        pb.add_box((cx - thick * 0.5 + 0.002, bh * 0.5, cz), (0.004, bh, bd), MAT_CERAMIC, bcol)
        pb.add_box((cx + thick * 0.5 - 0.002, bh * 0.5, cz), (0.004, bh, bd), MAT_CERAMIC, bcol)
        pb.add_box((cx, bh * 0.5, cz - 0.003), (thick - 0.008, bh - 0.010, bd - 0.008), MAT_CERAMIC, col_paper)
        # Front spine backing shell
        pb.add_box((cx, bh * 0.5, book_z_front - 0.0035), (thick, bh, 0.007), MAT_CERAMIC, bcol, bevel=0.0012, bevel_segs=1)
        # Crisp 2K Hardcover Spine Label Quad (+Z face)
        sx0 = 16.0 + si * 336.0
        uv_sp = px_uv(sx0, 1648.0, sx0 + 320.0, 2032.0)
        pb.add_textured_quad(
            (cx - thick * 0.46, 0.004, book_z_front + 0.0008),
            (cx + thick * 0.46, 0.004, book_z_front + 0.0008),
            (cx + thick * 0.46, bh - 0.004, book_z_front + 0.0008),
            (cx - thick * 0.46, bh - 0.004, book_z_front + 0.0008),
            uv_sp,
            MAT_GRAPHICS,
            (0.0, 0.0, 1.0),
        )
        cur_x += thick + 0.0018

    # Right L-profile heavy brushed-steel bookend bracing the volume row
    pb.add_box((cur_x + 0.003, 0.092, book_z_front - 0.092), (0.0045, 0.180, 0.140), MAT_METAL, col_steel)
    pb.add_box((cur_x + 0.041, 0.0025, book_z_front - 0.092), (0.080, 0.0045, 0.140), MAT_METAL, col_steel)
    pb.add_box((cur_x + 0.021, 0.034, book_z_front - 0.092), (0.036, 0.060, 0.005), MAT_METAL, col_steel)

    # --- B. FROSTED BOROSILICATE GLASS SPECIMEN / VIAL CASE (gx=+0.214, gz=+0.008) ---
    vx, vz = +0.214, +0.008
    vw, vd = 0.228, 0.152
    # Anodized brushed-aluminum base tray (y = 0.000 .. 0.024) + rubberized footpad
    pb.add_box((vx, 0.002, vz), (vw - 0.012, 0.004, vd - 0.012), MAT_RUBBER, col_rubber)
    pb.add_box((vx, 0.014, vz), (vw, 0.020, vd), MAT_METAL, col_alu, bevel=0.003, bevel_segs=1)
    # Brushed-steel front toggle latch & rear hinge pins
    pb.add_box((vx, 0.022, vz + vd * 0.5 + 0.003), (0.036, 0.014, 0.007), MAT_METAL, col_steel)
    for hx in [vx - 0.068, vx + 0.068]:
        pb.add_cylinder((hx, 0.025, vz - vd * 0.5 - 0.002), 0.004, 0.004, 0.024, 8, MAT_METAL, col_steel, rot_yxz_deg=(0.0, 0.0, 90.0))

    # Matte-white PEEK internal 6-well stepped vial rack
    pb.add_box((vx, 0.033, vz), (vw - 0.028, 0.018, vd - 0.028), MAT_CERAMIC, col_peek)

    # 6 Sealed Clinical Specimen / Dosimetry Micro-Vials inside the case (2 rows x 3 cols!)
    vial_specs = [
        # (dx, dz, liquid_col, cap_col, fill_h)
        (-0.062, -0.028, (0.14, 0.68, 0.66), (0.12, 0.22, 0.36), 0.052),
        (0.000,  -0.028, (0.42, 0.72, 0.88), (0.12, 0.22, 0.36), 0.056),
        (+0.062, -0.028, (0.86, 0.56, 0.16), (0.72, 0.16, 0.18), 0.046),
        (-0.062, +0.028, (0.20, 0.72, 0.54), (0.16, 0.50, 0.46), 0.054),
        (0.000,  +0.028, (0.38, 0.68, 0.86), (0.16, 0.50, 0.46), 0.050),
        (+0.062, +0.028, (0.82, 0.48, 0.14), (0.72, 0.16, 0.18), 0.055),
    ]
    for dx, dz, liq_col, cap_col, fill_h in vial_specs:
        px, pz = vx + dx, vz + dz
        # Colored clinical reagent/dosimetry core
        pb.add_cylinder((px, 0.042 + fill_h * 0.5, pz), 0.0085, 0.0085, fill_h, 10, MAT_CERAMIC, liq_col)
        # Clear borosilicate vial outer tube
        pb.add_cylinder((px, 0.078, pz), 0.0110, 0.0110, 0.072, 10, MAT_GLASS, col_glass)
        # Brushed-steel neck crimp collar + color-coded sterile stopper cap
        pb.add_cylinder((px, 0.116, pz), 0.0096, 0.0096, 0.007, 10, MAT_METAL, col_steel)
        pb.add_cylinder((px, 0.122, pz), 0.0102, 0.0094, 0.007, 10, MAT_CERAMIC, cap_col)

    # Frosted Borosilicate Glass Protective Display Cover (4 thin vertical walls + top lid + slim brushed-metal top edge trim!)
    gh = 0.114
    gy_c = 0.024 + gh * 0.5
    gt = 0.004
    gw, gd = vw - 0.010, vd - 0.010
    pb.add_box((vx, gy_c, vz + gd * 0.5 - gt * 0.5), (gw, gh, gt), MAT_GLASS, col_glass)
    pb.add_box((vx, gy_c, vz - gd * 0.5 + gt * 0.5), (gw, gh, gt), MAT_GLASS, col_glass)
    pb.add_box((vx - gw * 0.5 + gt * 0.5, gy_c, vz), (gt, gh, gd - 2 * gt), MAT_GLASS, col_glass)
    pb.add_box((vx + gw * 0.5 - gt * 0.5, gy_c, vz), (gt, gh, gd - 2 * gt), MAT_GLASS, col_glass)
    pb.add_box((vx, 0.024 + gh - gt * 0.5, vz), (gw, gt, gd), MAT_GLASS, col_glass)

    # Precision brushed-aluminum corner posts & slim top perimeter frame (gives crisp architectural silhouette!)
    for sx in [-1.0, 1.0]:
        for sz in [-1.0, 1.0]:
            pb.add_box((vx + sx * (gw * 0.5), gy_c, vz + sz * (gd * 0.5)), (0.006, gh, 0.006), MAT_METAL, col_alu)
    for sz in [-1.0, 1.0]:
        pb.add_box((vx, 0.024 + gh, vz + sz * (gd * 0.5)), (gw + 0.006, 0.006, 0.006), MAT_METAL, col_alu)
    for sx in [-1.0, 1.0]:
        pb.add_box((vx + sx * (gw * 0.5), 0.024 + gh, vz), (0.006, 0.006, gd + 0.006), MAT_METAL, col_alu)

    return pb.finalize(mats)


# ---------------------------------------------------------------------------
# MAIN BUILD, VERIFY & EXPORT PIPELINE
# ---------------------------------------------------------------------------
def build_all() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()

    objs = [
        build_wallart_south(mats),
        build_wallart_north_stethoscope(mats),
        build_deskprop_tea_and_organizer(mats),
        build_deskprop_tablet_and_binders(mats),
        build_caddy_medbag_and_shoes(mats),
        build_shelftop_manuals_and_case(mats),
    ]

    bpy.context.view_layer.update()

    total_tris = 0
    used_mats: set[str] = set()
    print("=" * 78)
    print("H1 B4 — DR. SAMIRA AL-MANSOOR HERO PROP PACK METRICS (GODOT +Y-UP SPACE)")
    print("=" * 78)
    for obj in objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        nt = len(mesh.loop_triangles)
        total_tris += nt
        used_idx = {p.material_index for p in mesh.polygons}
        for idx in used_idx:
            if idx < len(mesh.materials) and mesh.materials[idx]:
                used_mats.add(mesh.materials[idx].name)
        gmin = [1e9, 1e9, 1e9]
        gmax = [-1e9, -1e9, -1e9]
        for v in mesh.vertices:
            wp = obj.matrix_world @ v.co
            gx, gy, gz = wp.x, wp.z, -wp.y
            gmin[0], gmin[1], gmin[2] = min(gmin[0], gx), min(gmin[1], gy), min(gmin[2], gz)
            gmax[0], gmax[1], gmax[2] = max(gmax[0], gx), max(gmax[1], gy), max(gmax[2], gz)
        print(
            f"  {obj.name:34s} | {nt:5,d} tris | "
            f"X[{gmin[0]:+.3f},{gmax[0]:+.3f}] Y[{gmin[1]:+.3f},{gmax[1]:+.3f}] Z[{gmin[2]:+.3f},{gmax[2]:+.3f}]"
        )
    print("-" * 78)
    print(f"  TOTAL TRIS      : {total_tris:,} (budget <= 12,000)")
    print(f"  USED MATERIALS  : {len(used_mats)} (budget <= 6): {sorted(used_mats)}")
    print("=" * 78)

    if total_tris > 12000:
        raise RuntimeError(f"Triangle budget exceeded: {total_tris} > 12000!")
    if len(used_mats) > 6:
        raise RuntimeError(f"Material budget exceeded: {len(used_mats)} > 6!")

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
        export_attributes=True,
        export_extras=True,
    )
    mb = os.path.getsize(OUT_GLB) / (1024.0 * 1024.0)
    print(f"[H1_B4_SAMIRA] Exported GLB -> {OUT_GLB} ({mb:.2f} MB)")


if __name__ == "__main__":
    build_all()
