#!/usr/bin/env python3
"""
Watney Protocol — Headless Blender 5.3.1 AAA Human Character Pipeline (CC0)

Builds realistic, Cycles-baked, 3D-hair-card rigged human characters for Godot 4.7+
from cached CC0 MakeHuman/MPFB2 assets (%TEMP%/mh_cc0_work).

Run headless:
  C:\\Steam\\steamapps\\common\\Blender\\blender.exe --background ^
      --python tools/blender/build_human_blender.py -- --preset harlan_reeves

Outputs:
  - tools/blender/out/<preset>.blend  (gitignored, openable in Blender 5.3.1 for inspection)
  - game/assets/npc/<preset>.glb      (Godot-ready Y-up, -Z forward, feet at y=0.000 m,
                                       53-bone rig.game_engine, shape keys, NLA animations)
"""

import argparse
import gzip
import json
import math
import os
import sys
import tempfile
import time
import zipfile
from collections import defaultdict, deque

import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion, Euler
import numpy as np

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_GLB_DIR = os.path.join(REPO_ROOT, "game", "assets", "npc")
OUT_BLEND_DIR = os.path.join(SCRIPT_DIR, "out")

TMP_CACHE = os.path.join(os.environ.get("TEMP", "/tmp"), "mh_cc0_work")
MPFB_DATA = os.path.join(TMP_CACHE, "mpfb2", "src", "mpfb", "data")
ASSETS_ZIP = os.path.join(TMP_CACHE, "makehuman_system_assets_cc0.zip")


# ---------------------------------------------------------------------------
# Fast Pure-NumPy Image Helpers (Zero external PIL dependency inside Blender!)
# ---------------------------------------------------------------------------
def load_zip_image_rgba(zf, zip_path, target_size=None):
    """Load PNG/JPG from zip into float32 (H, W, 4) array in [0, 1] via Blender native image loader."""
    raw = zf.read(zip_path)
    ext = os.path.splitext(zip_path)[1] or ".png"
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
        tf.write(raw)
        tmp_p = tf.name
    try:
        img = bpy.data.images.load(tmp_p, check_existing=False)
        img.colorspace_settings.name = "Non-Color"
        if target_size is not None and (img.size[0] != target_size[0] or img.size[1] != target_size[1]):
            img.scale(target_size[0], target_size[1])
        w, h = img.size[0], img.size[1]
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        bpy.data.images.remove(img)
        # Blender images are bottom-to-top (row 0 = bottom, V=0); flip to top-to-bottom for intuitive math
        arr = buf.reshape((h, w, 4))[::-1].copy()
        return arr
    finally:
        try:
            os.remove(tmp_p)
        except OSError:
            pass


def create_packed_blender_image(name, arr_top_down, is_data=False, jpeg_quality=None):
    """
    Create a Blender Image from float32 top-down (H, W, 3|4) array in [0, 1],
    save via temp PNG/JPG & pack so glTF exporter writes crisp compressed embedded textures.
    """
    h, w = arr_top_down.shape[:2]
    if arr_top_down.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr_top_down, 0.0, 1.0)
    else:
        rgba = np.clip(arr_top_down, 0.0, 1.0).astype(np.float32)

    img = bpy.data.images.new(name, width=w, height=h, alpha=(arr_top_down.shape[2] == 4))
    img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    # Flip back to Blender bottom-up pixel storage
    img.pixels.foreach_set(rgba[::-1].ravel())

    ext = ".jpg" if jpeg_quality is not None else ".png"
    tmp_p = os.path.join(tempfile.gettempdir(), f"wp_bl_{name}{ext}")
    scene = bpy.context.scene
    old_fmt = scene.render.image_settings.file_format
    old_mode = scene.render.image_settings.color_mode
    old_qual = scene.render.image_settings.quality
    try:
        if jpeg_quality is not None:
            scene.render.image_settings.file_format = "JPEG"
            scene.render.image_settings.color_mode = "RGB"
            scene.render.image_settings.quality = int(jpeg_quality)
        else:
            scene.render.image_settings.file_format = "PNG"
            scene.render.image_settings.color_mode = "RGBA" if arr_top_down.shape[2] == 4 else "RGB"
        img.save_render(tmp_p, scene=scene) if False else None
        img.filepath_raw = tmp_p
        img.file_format = "JPEG" if jpeg_quality is not None else "PNG"
        img.save()
        img.pack()
    finally:
        scene.render.image_settings.file_format = old_fmt
        scene.render.image_settings.color_mode = old_mode
        scene.render.image_settings.quality = old_qual
        try:
            os.remove(tmp_p)
        except OSError:
            pass
    return img


def read_blender_image_top_down(img):
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape((h, w, 4))[::-1].copy()


def resize_bilinear(arr, new_h, new_w):
    """Fast pure-NumPy bilinear resize for (H, W) or (H, W, C) float32 arrays."""
    h, w = arr.shape[:2]
    if h == new_h and w == new_w:
        return arr.copy()
    ys = np.linspace(0.0, h - 1.0, new_h, dtype=np.float32)
    xs = np.linspace(0.0, w - 1.0, new_w, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, h - 1)
    x1 = np.minimum(x0 + 1, w - 1)
    wy = (ys - y0)[:, None]
    wx = (xs - x0)[None, :]
    if arr.ndim == 3:
        wy = wy[:, :, None]
        wx = wx[:, :, None]
    top = arr[y0][:, x0] * (1.0 - wx) + arr[y0][:, x1] * wx
    bot = arr[y1][:, x0] * (1.0 - wx) + arr[y1][:, x1] * wx
    return (top * (1.0 - wy) + bot * wy).astype(np.float32)


def box_blur_2d(arr, radius, passes=3):
    """Fast separable O(1)-per-pixel Gaussian approximation via 3-pass box blur."""
    if radius <= 0:
        return arr.copy()
    out = arr.astype(np.float32).copy()
    k = 2 * radius + 1
    for _ in range(passes):
        # Horizontal
        pad = np.pad(out, ((0, 0), (radius, radius)) + (() if out.ndim == 2 else ((0, 0),)), mode="edge")
        cs = np.cumsum(pad, axis=1)
        cs = np.pad(cs, ((0, 0), (1, 0)) + (() if out.ndim == 2 else ((0, 0),)), mode="constant")
        out = (cs[:, k:] - cs[:, :-k]) / float(k)
        # Vertical
        pad = np.pad(out, ((radius, radius), (0, 0)) + (() if out.ndim == 2 else ((0, 0),)), mode="edge")
        cs = np.cumsum(pad, axis=0)
        cs = np.pad(cs, ((1, 0), (0, 0)) + (() if out.ndim == 2 else ((0, 0),)), mode="constant")
        out = (cs[k:, :] - cs[:-k, :]) / float(k)
    return out


def smooth_noise_2d(rng, size, grid):
    base = rng.normal(0.0, 1.0, (grid, grid)).astype(np.float32)
    return np.clip(resize_bilinear(base, size, size), -2.5, 2.5) * 0.4


def height_to_normal_01(h, strength=1.0):
    """Convert 2D float heightfield to tangent-space RGB normal in [0, 1] (OpenGL/glTF +Y up)."""
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # top-down array: +row goes down (-V), so +V gradient is -gy -> normal.y = +gy
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    return np.clip(np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1), 0.0, 1.0)


def blend_normals_udn_01(base_01, detail_01, detail_weight=0.55):
    b = base_01 * 2.0 - 1.0
    d = detail_01 * 2.0 - 1.0
    nx = b[:, :, 0] + d[:, :, 0] * detail_weight
    ny = b[:, :, 1] + d[:, :, 1] * detail_weight
    nz = np.maximum(0.08, b[:, :, 2])
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    return np.clip(np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1), 0.0, 1.0)


# ---------------------------------------------------------------------------
# Quaternion & Math Helpers (glTF/Godot Y-up -Z-forward space: xyzw)
# ---------------------------------------------------------------------------
def quat_identity():
    return np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64)


def quat_from_euler_xyz(rx_deg, ry_deg, rz_deg):
    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    cx, sx = math.cos(rx * 0.5), math.sin(rx * 0.5)
    cy, sy = math.cos(ry * 0.5), math.sin(ry * 0.5)
    cz, sz = math.cos(rz * 0.5), math.sin(rz * 0.5)
    w = cz * cy * cx + sz * sy * sx
    x = cz * cy * sx - sz * sy * cx
    y = cz * sy * cx + sz * cy * sx
    z = sz * cy * cx - cz * sy * sx
    q = np.array([x, y, z, w], dtype=np.float64)
    n = np.linalg.norm(q)
    return q / n if n > 1e-12 else quat_identity()


def quat_mul(q1, q2):
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    return np.array([
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
    ], dtype=np.float64)


def quat_rotate_vec(q, v):
    x, y, z, w = q
    qv = np.array([x, y, z], dtype=np.float64)
    t = 2.0 * np.cross(qv, v)
    return v + w * t + np.cross(qv, t)


def quat_conj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]], dtype=np.float64)


def quat_from_two_vectors(v_from, v_to):
    a = v_from / max(np.linalg.norm(v_from), 1e-12)
    b = v_to / max(np.linalg.norm(v_to), 1e-12)
    dot = float(np.clip(np.dot(a, b), -1.0, 1.0))
    if dot > 0.999999:
        return quat_identity()
    if dot < -0.999999:
        axis = np.cross(np.array([1.0, 0.0, 0.0]), a)
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(np.array([0.0, 1.0, 0.0]), a)
        axis /= np.linalg.norm(axis)
        return np.array([axis[0], axis[1], axis[2], 0.0], dtype=np.float64)
    c = np.cross(a, b)
    q = np.array([c[0], c[1], c[2], 1.0 + dot], dtype=np.float64)
    return q / np.linalg.norm(q)


def quat_from_axis_angle(axis, angle_rad):
    ax = axis / max(np.linalg.norm(axis), 1e-12)
    s, c = math.sin(angle_rad * 0.5), math.cos(angle_rad * 0.5)
    return np.array([ax[0] * s, ax[1] * s, ax[2] * s, c], dtype=np.float64)


def set_finger_curl(rots, side, curl=0.25, spread=0.0, thumb_oppose=0.35):
    c = max(0.0, min(1.0, float(curl)))
    if side == "r":
        curl_axis = np.array([-0.3831, 0.3909, -0.8369], dtype=np.float64)
        splay_axis = np.array([-0.886, -0.399, 0.219], dtype=np.float64)
        thumb_axis = np.array([-0.2127, -0.7920, 0.5722], dtype=np.float64)
    else:
        curl_axis = np.array([-0.3831, -0.3909, 0.8369], dtype=np.float64)
        splay_axis = np.array([0.886, -0.399, 0.219], dtype=np.float64)
        thumb_axis = np.array([-0.2127, 0.7920, -0.5722], dtype=np.float64)
    thumb_axis /= np.linalg.norm(thumb_axis)

    profiles = [
        ("index",  0.88, 0.94, 0.66,  1.2 * spread),
        ("middle", 1.00, 1.04, 0.74,  0.2 * spread),
        ("ring",   1.06, 1.08, 0.76, -0.6 * spread),
        ("pinky",  1.12, 1.12, 0.78, -1.4 * spread),
    ]
    for nm, k1, k2, k3, sp in profiles:
        q1 = quat_from_axis_angle(curl_axis, math.radians(66.0 * c * k1))
        if abs(sp) > 1e-4:
            q1 = quat_mul(quat_from_axis_angle(splay_axis, math.radians(sp)), q1)
        rots[f"{nm}_01_{side}"] = q1
        rots[f"{nm}_02_{side}"] = quat_from_axis_angle(curl_axis, math.radians(74.0 * c * k2))
        rots[f"{nm}_03_{side}"] = quat_from_axis_angle(curl_axis, math.radians(48.0 * c * k3))

    to = max(0.0, min(1.0, float(thumb_oppose)))
    rots[f"thumb_01_{side}"] = quat_from_axis_angle(thumb_axis, math.radians(32.0 * to + 18.0 * c))
    rots[f"thumb_02_{side}"] = quat_from_axis_angle(thumb_axis, math.radians(22.0 * c + 10.0 * to))
    rots[f"thumb_03_{side}"] = quat_from_axis_angle(thumb_axis, math.radians(16.0 * c))


# ---------------------------------------------------------------------------
# MakeHuman / MPFB2 Loaders
# ---------------------------------------------------------------------------
def parse_obj(text):
    verts, uvs, faces = [], [], []
    for line in text.splitlines():
        if line.startswith("v "):
            p = line.split()
            verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("vt "):
            p = line.split()
            # Keep standard OBJ V-up (0 = bottom, 1 = top) which matches Blender UV space directly!
            uvs.append((float(p[1]), float(p[2])))
        elif line.startswith("f "):
            poly = []
            for tok in line.split()[1:]:
                parts = tok.split("/")
                vi = int(parts[0]) - 1
                ti = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else 0
                poly.append((vi, ti))
            faces.append(poly)
    verts_arr = np.array(verts, dtype=np.float64)
    uvs_arr = np.array(uvs, dtype=np.float64) if uvs else np.zeros((1, 2), dtype=np.float64)
    return verts_arr, uvs_arr, faces


def load_target_gz(rel_path):
    path = os.path.join(MPFB_DATA, "targets", rel_path)
    deltas = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 4:
                deltas.append((int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3])))
    return deltas


def apply_target(verts, deltas, weight):
    for idx, dx, dy, dz in deltas:
        if 0 <= idx < len(verts):
            verts[idx, 0] += dx * weight
            verts[idx, 1] += dy * weight
            verts[idx, 2] += dz * weight


def parse_mhclo(text):
    x_scale = y_scale = z_scale = None
    in_verts = False
    vert_maps = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("x_scale "):
            p = s.split()
            x_scale = (int(p[1]), int(p[2]), float(p[3]))
        elif s.startswith("y_scale "):
            p = s.split()
            y_scale = (int(p[1]), int(p[2]), float(p[3]))
        elif s.startswith("z_scale "):
            p = s.split()
            z_scale = (int(p[1]), int(p[2]), float(p[3]))
        elif s.startswith("verts "):
            in_verts = True
        elif s.startswith("delete_verts"):
            in_verts = False
        elif in_verts:
            p = s.split()
            if len(p) == 1:
                vert_maps.append(("exact", int(p[0])))
            elif len(p) >= 9:
                vert_maps.append((
                    "bary",
                    int(p[0]), int(p[1]), int(p[2]),
                    float(p[3]), float(p[4]), float(p[5]),
                    float(p[6]), float(p[7]), float(p[8]),
                ))
    return {"x_scale": x_scale, "y_scale": y_scale, "z_scale": z_scale, "verts": vert_maps}


def fit_mhclo_verts(mhclo, base_verts_dm, morph_deltas_dm=None):
    def calc_scale(sc, axis):
        if sc is None:
            return 1.0
        a, b, ref = sc
        dist = abs(base_verts_dm[a, axis] - base_verts_dm[b, axis])
        return dist / ref if ref > 1e-8 else 1.0

    sx, sy, sz = calc_scale(mhclo["x_scale"], 0), calc_scale(mhclo["y_scale"], 1), calc_scale(mhclo["z_scale"], 2)
    n = len(mhclo["verts"])
    out = np.zeros((n, 3), dtype=np.float64)
    deltas_out = [np.zeros((n, 3), dtype=np.float64) for _ in morph_deltas_dm] if morph_deltas_dm else None
    for i, entry in enumerate(mhclo["verts"]):
        if entry[0] == "exact":
            v0 = entry[1]
            out[i] = base_verts_dm[v0]
            if deltas_out is not None:
                for mi, md in enumerate(morph_deltas_dm):
                    deltas_out[mi][i] = md[v0]
        else:
            _, v0, v1, v2, w0, w1, w2, dx, dy, dz = entry
            out[i] = w0 * base_verts_dm[v0] + w1 * base_verts_dm[v1] + w2 * base_verts_dm[v2] + np.array([dx * sx, dy * sy, dz * sz])
            if deltas_out is not None:
                for mi, md in enumerate(morph_deltas_dm):
                    deltas_out[mi][i] = w0 * md[v0] + w1 * md[v1] + w2 * md[v2]
    return out, deltas_out


def transfer_mhclo_weights(mhclo, base_weights):
    """Returns per-vertex list of (bone_name, weight) top-4 normalized."""
    out = []
    for entry in mhclo["verts"]:
        accum = defaultdict(float)
        if entry[0] == "exact":
            for b, w in base_weights[entry[1]]:
                accum[b] += w
        else:
            _, v0, v1, v2, w0, w1, w2, *_ = entry
            for v_idx, bw in ((v0, w0), (v1, w1), (v2, w2)):
                for b, w in base_weights[v_idx]:
                    accum[b] += bw * w
        top = sorted(accum.items(), key=lambda kv: -kv[1])[:4]
        s = sum(w for _, w in top)
        if s > 1e-8:
            out.append([(b, w / s) for b, w in top])
        else:
            out.append([("spine_02", 1.0)])
    return out


def find_connected_components(n_verts, faces):
    adj = defaultdict(set)
    for poly in faces:
        vs = [vi for vi, _ in poly]
        for k in range(len(vs)):
            a, b = vs[k], vs[(k + 1) % len(vs)]
            adj[a].add(b)
            adj[b].add(a)
    vis = set()
    comps = []
    for v in range(n_verts):
        if v in vis:
            continue
        q = deque([v])
        vis.add(v)
        comp = set()
        while q:
            u = q.popleft()
            comp.add(u)
            for nb in adj[u]:
                if nb not in vis:
                    vis.add(nb)
                    q.append(nb)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


# ---------------------------------------------------------------------------
# Coordinate Conversion: Godot (Y-up, -Z fwd, +X right) <-> Blender (Z-up, +Y fwd, +X right)
# Note: glTF export_yup=True maps Blender (x, y, z) -> glTF (x, z, -y)!
# ---------------------------------------------------------------------------
def godot_to_blender(pts_g):
    pts_g = np.asarray(pts_g, dtype=np.float64)
    if pts_g.ndim == 1:
        return np.array([pts_g[0], -pts_g[2], pts_g[1]], dtype=np.float64)
    out = np.empty_like(pts_g)
    out[:, 0] = pts_g[:, 0]
    out[:, 1] = -pts_g[:, 2]
    out[:, 2] = pts_g[:, 1]
    return out


# ---------------------------------------------------------------------------
# Blender Native Mesh / Armature / Material Constructors
# ---------------------------------------------------------------------------
def create_blender_mesh_obj(name, verts_g, uvs, faces, weight_lists, arm_obj,
                            morph_deltas_g=None, morph_names=None,
                            allowed_verts=None, face_keep_fn=None, normal_push_m=0.0):
    """Build clean smooth-shaded Blender Mesh object with UVMap, VertexGroups, ShapeKeys, and Armature."""
    kept_polys = []
    used_old = set()
    for poly in faces:
        if allowed_verts is not None and not all(vi in allowed_verts for vi, _ in poly):
            continue
        if face_keep_fn is not None and not face_keep_fn(poly):
            continue
        kept_polys.append(poly)
        for vi, _ in poly:
            used_old.add(vi)

    old_to_new = {old: i for i, old in enumerate(sorted(used_old))}
    new_verts_g = np.array([verts_g[o] for o in sorted(used_old)], dtype=np.float64)
    new_verts_b = godot_to_blender(new_verts_g)

    poly_indices = [[old_to_new[vi] for vi, _ in poly] for poly in kept_polys]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in new_verts_b], [], poly_indices)
    mesh.update()

    # Smooth shading
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    # Optional outward normal push
    if abs(normal_push_m) > 1e-7:
        for v in mesh.vertices:
            v.co += v.normal * normal_push_m
        mesh.update()

    # UVs (exact per-loop OBJ UVs, zero seam stretching)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uv_data = uv_layer.data
    for pi, poly in enumerate(kept_polys):
        bl_poly = mesh.polygons[pi]
        for li, (_, ti) in enumerate(poly):
            u, v_val = uvs[ti] if ti < len(uvs) else (0.0, 0.0)
            uv_data[bl_poly.loop_start + li].uv = (float(u), float(v_val))

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = arm_obj

    # Skin vertex groups
    vg_map = {}
    for old_vi, new_vi in old_to_new.items():
        for bname, w in weight_lists[old_vi]:
            if w <= 1e-6:
                continue
            vg = vg_map.get(bname)
            if vg is None:
                vg = obj.vertex_groups.new(name=bname)
                vg_map[bname] = vg
            vg.add([new_vi], float(w), "REPLACE")

    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj

    # Shape keys
    if morph_deltas_g and morph_names:
        obj.shape_key_add(name="Basis", from_mix=False)
        for mname, md_g in zip(morph_names, morph_deltas_g):
            sk = obj.shape_key_add(name=mname, from_mix=False)
            for old_vi, new_vi in old_to_new.items():
                d_b = godot_to_blender(md_g[old_vi])
                sk.data[new_vi].co = mesh.vertices[new_vi].co + Vector(d_b)

    return obj, old_to_new


def make_pbr_material(name, albedo_img=None, normal_img=None, orm_img=None,
                      base_color=(1, 1, 1, 1), roughness=0.75, metallic=0.0,
                      normal_strength=0.80, alpha_mode="OPAQUE", alpha_cutoff=0.4,
                      double_sided=False, alpha_from_albedo=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = tuple(base_color)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if albedo_img is not None:
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = albedo_img
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_from_albedo:
            nt.links.new(tex_a.outputs["Alpha"], bsdf.inputs["Alpha"])

    if normal_img is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = normal_img
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if orm_img is not None:
        tex_o = nt.nodes.new("ShaderNodeTexImage")
        tex_o.image = orm_img
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex_o.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        # Official glTF 2.0 Occlusion node group so Blender exports ORM R-channel as glTF occlusionTexture!
        gltf_grp = bpy.data.node_groups.get("glTF Material Output")
        if gltf_grp is None:
            gltf_grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
            gltf_grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        gnode = nt.nodes.new("ShaderNodeGroup")
        gnode.node_tree = gltf_grp
        nt.links.new(sep.outputs["Red"], gnode.inputs["Occlusion"])

    if alpha_mode == "BLEND":
        mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "OPAQUE"
    elif alpha_mode == "CLIP":
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = float(alpha_cutoff)
    return mat


# ---------------------------------------------------------------------------
# Procedural High-Res Multi-Strand Hair / Beard / Eyebrow Card Atlas (1024^2)
# ---------------------------------------------------------------------------
def bake_hair_card_atlas(seed=6102):
    """
    Generate a 1024x1024 RGBA multi-strand salt-and-pepper hair card atlas + normal + ORM:
      U in [0.00..0.25]: Dense volume hair clump (soft root taper + feathered tip strands)
      U in [0.25..0.50]: Medium natural professor strand lock (salt & pepper micro-strands)
      U in [0.50..0.75]: Airy wispy hairline / receding-temple breakup card (delicate individual hairs!)
      U in [0.75..1.00]: Crisp short trimmed beard / mustache / eyebrow bristle card
    V=0 (bottom) = root, V=1 (top) = tapered tip!
    """
    size = 1024
    rng = np.random.default_rng(seed)
    albedo = np.zeros((size, size, 4), dtype=np.float32)
    height = np.zeros((size, size), dtype=np.float32)
    rough = np.full((size, size), 0.54, dtype=np.float32)
    ao = np.full((size, size), 0.88, dtype=np.float32)

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # In top-down array: row 0 = V=1 (tip), row size-1 = V=0 (root)
    v_norm = 1.0 - (yy / (size - 1.0))  # 0 at root, 1 at tip

    col_specs = [
        # (u0, u1, n_strands, width_px, alpha_boost, wave_amp, silver_prob, root_fade, tip_start)
        (0.01, 0.24, 95,  3.2, 1.05, 4.5, 0.36, 0.14, 0.58),  # Col 0: Dense core volume clump
        (0.26, 0.49, 78,  2.8, 0.96, 5.5, 0.44, 0.18, 0.52),  # Col 1: Medium directional lock
        (0.51, 0.74, 42,  2.1, 0.85, 6.5, 0.48, 0.24, 0.42),  # Col 2: Airy wispy hairline breakup
        (0.76, 0.99, 72,  2.6, 0.95, 3.0, 0.34, 0.22, 0.46),  # Col 3: Beard & brow bristle clump
    ]

    for ci, (u0, u1, n_strands, base_w, a_boost, w_amp, silver_p, r_fade, tip_s) in enumerate(col_specs):
        x_min, x_max = u0 * size, u1 * size
        x_mid = 0.5 * (x_min + x_max)
        half_span = 0.5 * (x_max - x_min)

        for _ in range(n_strands):
            # Cluster strands gently toward card center with wispy outliers
            cx_root = x_mid + np.clip(rng.normal(0.0, 0.44), -0.92, 0.92) * half_span
            drift = rng.normal(0.0, 0.18) * half_span
            freq = rng.uniform(0.6, 1.8) * math.pi
            phase = rng.uniform(0.0, 2.0 * math.pi)
            sw = rng.uniform(base_w * 0.65, base_w * 1.45)
            strand_len = rng.uniform(tip_s, 0.99)
            root_start = rng.uniform(0.0, r_fade * 0.6)

            # Strand path x(v)
            cx_v = cx_root + drift * v_norm + w_amp * np.sin(v_norm * freq + phase) * v_norm
            # Taper width toward root and smoothly point toward tip
            root_env = np.clip((v_norm - root_start) / max(r_fade, 0.05), 0.0, 1.0)
            tip_env = np.clip((strand_len - v_norm) / max(strand_len * 0.34, 0.08), 0.0, 1.0)
            taper = (root_env ** 0.75) * (tip_env ** 0.85)
            eff_w = np.maximum(0.45, sw * (0.45 + 0.55 * taper))

            # Bounding x window for fast vectorized splat
            x_lo = max(int(x_min), int(np.min(cx_v) - sw * 3.0))
            x_hi = min(int(x_max), int(np.max(cx_v) + sw * 3.0) + 1)
            if x_hi <= x_lo:
                continue

            dx = xx[:, x_lo:x_hi] - cx_v[:, 0:1]
            prof = np.exp(-0.5 * (dx / eff_w[:, 0:1]) ** 2) * taper[:, 0:1]
            cov = np.clip(prof * a_boost, 0.0, 1.0)

            # Natural salt-and-pepper individual strand color (warm dark charcoal / slate / soft silver)
            is_silver = rng.random() < silver_p
            if is_silver:
                lum = rng.uniform(0.56, 0.78)
                sr, sg, sb = lum * 1.01, lum * 0.99, lum * 0.96
            else:
                lum = rng.uniform(0.14, 0.34)
                sr, sg, sb = lum * 1.06, lum * 0.98, lum * 0.91
            # Slightly darker at root, slightly lighter sunlit tips
            v_shade = 0.78 + 0.30 * v_norm[:, 0:1]
            sr_arr = np.clip(sr * v_shade, 0.0, 1.0)
            sg_arr = np.clip(sg * v_shade, 0.0, 1.0)
            sb_arr = np.clip(sb * v_shade, 0.0, 1.0)

            # Depth-ordered alpha-over blend
            old_a = albedo[:, x_lo:x_hi, 3]
            blend = cov * (1.0 - old_a * 0.35)
            albedo[:, x_lo:x_hi, 0] = albedo[:, x_lo:x_hi, 0] * (1.0 - blend) + sr_arr * blend
            albedo[:, x_lo:x_hi, 1] = albedo[:, x_lo:x_hi, 1] * (1.0 - blend) + sg_arr * blend
            albedo[:, x_lo:x_hi, 2] = albedo[:, x_lo:x_hi, 2] * (1.0 - blend) + sb_arr * blend
            albedo[:, x_lo:x_hi, 3] = np.clip(old_a + cov * (1.0 - old_a), 0.0, 1.0)

            height[:, x_lo:x_hi] = np.maximum(height[:, x_lo:x_hi], prof * (0.6 + 0.4 * rng.random()))
            rough[:, x_lo:x_hi] = rough[:, x_lo:x_hi] * (1.0 - blend) + (0.48 if is_silver else 0.56) * blend
            ao[:, x_lo:x_hi] = np.clip(ao[:, x_lo:x_hi] - 0.14 * (1.0 - v_norm[:, 0:1]) * cov, 0.55, 1.0)

    # Dilate RGB into transparent border pixels so bilinear filtering never creates dark halos!
    rgb_pre = albedo[:, :, :3].copy()
    mask = albedo[:, :, 3] > 0.04
    mean_col = np.array([0.36, 0.34, 0.32], dtype=np.float32)
    for c in range(3):
        rgb_pre[:, :, c] = np.where(mask, rgb_pre[:, :, c] / np.maximum(albedo[:, :, 3], 0.15), mean_col[c])
    rgb_blur = box_blur_2d(rgb_pre, 3, passes=2)
    albedo[:, :, :3] = np.clip(np.where(mask[:, :, None], albedo[:, :, :3] / np.maximum(albedo[:, :, 3:4], 0.25), rgb_blur), 0.0, 1.0)

    nrm_01 = height_to_normal_01(height, strength=3.2)
    orm_01 = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
    return albedo, nrm_01, orm_01


# ---------------------------------------------------------------------------
# 3D Multi-Layered Hair Cards, 3D Groomed Beard Cards & 3D Eyebrow Cards
# ---------------------------------------------------------------------------
def _append_curved_card(bm, uv_layer, root_p, flow_dir, surface_n, length, width,
                        lift_mid, lift_tip, n_segs, u_range, rng_jitter=0.0):
    """Build a gently curved, cambered 3D hair/beard strand card strip in BMesh."""
    flow = flow_dir - surface_n * flow_dir.dot(surface_n)
    if flow.length < 1e-5:
        flow = Vector((0.0, -1.0, 0.0))
    flow.normalize()
    side = flow.cross(surface_n)
    if side.length < 1e-5:
        side = Vector((1.0, 0.0, 0.0))
    side.normalize()

    u0, u1 = u_range
    rows = []
    for si in range(n_segs + 1):
        t = si / float(n_segs)
        # Smooth organic parabolic arch off skin + slight tip taper
        lift = lift_mid * math.sin(math.pi * t) + lift_tip * (t * t)
        # Slight natural curve follow down scalp/jaw curvature
        drop = -0.18 * length * (t * t)
        center = root_p + flow * (length * t) + surface_n * (lift + drop)
        w_t = width * (0.85 + 0.15 * math.sin(math.pi * t)) * (1.0 - 0.18 * (t * t))
        # Slight V-camber across width so cards have 3D volume from oblique angles!
        camber = surface_n * (width * 0.14)
        v_l = bm.verts.new(center - side * (w_t * 0.5))
        v_c = bm.verts.new(center + camber)
        v_r = bm.verts.new(center + side * (w_t * 0.5))
        rows.append((v_l, v_c, v_r, t))

    u_mid = 0.5 * (u0 + u1)
    for si in range(n_segs):
        l0, c0, r0, t0 = rows[si]
        l1, c1, r1, t1 = rows[si + 1]
        for quad, us in (([l0, c0, c1, l1], (u0, u_mid, u_mid, u0)),
                         ([c0, r0, r1, c1], (u_mid, u1, u1, u_mid))):
            try:
                f = bm.faces.new(quad)
                f.smooth = True
                vs = (t0, t0, t1, t1)
                for loop, u_val, v_val in zip(f.loops, us, vs):
                    loop[uv_layer].uv = (u_val, v_val)
            except ValueError:
                pass


def build_harlan_3d_hair_cards(zf, morphed_dm, morphed_g, dm_to_godot_fn, eye_y_g, eye_z_g, arm_obj, hair_card_mat):
    """
    AAA Hybrid 3D Hair:
      1. Conformed CC0 MakeHuman `short01` sculpted base hair volume (zero bald bands!)
         with custom 1024^2 salt-and-pepper strand texture + softly feathered receding-temple hairline alpha.
      2. Layered outer 3D swept professor hair cards flowing coherently UP-AND-BACK from a soft left side-part
         across the crown & receding temples for genuine organic edge breakup against bright skies/walls!
    """
    # --- Part A: Sculpted fitted base volume (`short01`) with feathered salt-and-pepper hairline ---
    raw_v, uvs, faces = parse_obj(zf.read("hair/short01/short01.obj").decode("utf-8", "ignore"))
    mhclo = parse_mhclo(zf.read("hair/short01/short01.mhclo").decode("utf-8", "ignore"))
    fitted_dm, _ = fit_mhclo_verts(mhclo, morphed_dm)
    fitted_g = dm_to_godot_fn(fitted_dm)

    # Bake clean 1024^2 salt-and-pepper strand albedo + softly feathered hairline alpha + strand normal/ORM
    src_rgba = load_zip_image_rgba(zf, "hair/short01/short01_diffuse.png", (1024, 1024))
    sz = 1024
    alpha = src_rgba[:, :, 3]
    lum = 0.299 * src_rgba[:, :, 0] + 0.587 * src_rgba[:, :, 1] + 0.114 * src_rgba[:, :, 2]
    rng = np.random.default_rng(6115)
    # Fine multi-strand salt-and-pepper (warm charcoal + weathered slate + subtle silver streaks)
    fine_s = resize_bilinear(rng.normal(0.0, 1.0, (sz // 6, sz)).astype(np.float32), sz, sz)
    macro_s = smooth_noise_2d(rng, sz, 28)
    silver = np.clip(0.34 + 0.26 * fine_s + 0.20 * macro_s, 0.08, 0.72)
    tone = np.clip(lum * 0.65 + 0.35, 0.18, 1.0)
    hr = np.clip((0.20 * (1.0 - silver) + 0.62 * silver) * (0.66 + 0.48 * tone), 0.0, 1.0)
    hg = np.clip((0.19 * (1.0 - silver) + 0.60 * silver) * (0.66 + 0.48 * tone), 0.0, 1.0)
    hb = np.clip((0.18 * (1.0 - silver) + 0.58 * silver) * (0.66 + 0.48 * tone), 0.0, 1.0)
    # Soft organic alpha feathering along hairline edges (eliminates razor-sharp cap edge!)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    strand_breakup = 0.5 + 0.5 * np.sin(xx * 0.55 + macro_s * 6.0) * np.sin(xx * 1.15 - macro_s * 4.0)
    feathered_a = np.clip(alpha * (0.86 + 0.28 * strand_breakup), 0.0, 1.0)
    hair_base_alb = np.stack([hr, hg, hb, feathered_a], axis=-1)
    grooves = 0.16 * np.sin(xx * 2.0 * math.pi * 240.0 / sz) + 0.10 * np.sin(xx * 2.0 * math.pi * 430.0 / sz)
    hair_base_nrm = height_to_normal_01(lum * 1.1 + grooves, strength=1.8)
    hair_base_orm = np.stack([np.clip(0.70 + 0.30 * tone, 0.60, 1.0), np.clip(0.56 - 0.10 * tone + 0.04 * silver, 0.40, 0.70), np.zeros_like(tone)], axis=-1)

    mat_hair_base = make_pbr_material(
        "Mat_HairBase",
        albedo_img=create_packed_blender_image("harlan_hairbase_albedo", hair_base_alb, is_data=False),
        normal_img=create_packed_blender_image("harlan_hairbase_normal", hair_base_nrm, is_data=True),
        orm_img=create_packed_blender_image("harlan_hairbase_orm", hair_base_orm, is_data=True),
        normal_strength=0.72, alpha_mode="CLIP", alpha_cutoff=0.34, double_sided=True, alpha_from_albedo=True,
    )

    hair_base_obj, _ = create_blender_mesh_obj(
        "Hair", fitted_g, uvs, faces, [[("head", 1.0)] for _ in range(len(fitted_g))], arm_obj,
        normal_push_m=0.0012,
    )
    hair_base_obj.data.materials.append(mat_hair_base)

    # --- Part B: Delicate outer swept 3D professor hair cards (ALL flowing coherently up-and-back!) ---
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    head_c_g = np.array([0.0, eye_y_g + 0.022, eye_z_g + 0.088], dtype=np.float64)
    # Sample neatly across upper crown & forehead hairline (|x| < 0.056 -> ZERO sticking-out side tufts!)
    crown_pts = fitted_g[(fitted_g[:, 1] > eye_y_g + 0.062) & (np.abs(fitted_g[:, 0]) < 0.056) & (fitted_g[:, 2] < eye_z_g + 0.145)]
    if len(crown_pts) > 0:
        idxs = rng.choice(len(crown_pts), size=min(85, len(crown_pts)), replace=(85 > len(crown_pts)))
        for idx in idxs:
            p_g = crown_pts[idx]
            n_g = p_g - head_c_g
            nl = float(np.linalg.norm(n_g))
            if nl < 1e-5:
                continue
            n_g /= nl
            # Sleek, neatly groomed swept-back professor hairstyle (gentle left side-part, zero Einstein tufts!)
            sweep_x = 0.24 if p_g[0] > -0.028 else -0.18
            flow_g = np.array([sweep_x + rng.normal(0, 0.05), 0.10, 0.94 + rng.normal(0, 0.04)], dtype=np.float64)
            p_b = Vector(godot_to_blender(p_g - n_g * 0.0012))
            n_b = Vector(godot_to_blender(n_g)).normalized()
            f_b = Vector(godot_to_blender(flow_g)).normalized()
            is_front = p_g[2] < eye_z_g + 0.045
            col_u = (0.51, 0.74) if is_front else (0.26, 0.49)
            _append_curved_card(
                bm, uv_layer, p_b, f_b, n_b,
                length=rng.uniform(0.024, 0.038) if is_front else rng.uniform(0.030, 0.046),
                width=rng.uniform(0.015, 0.022),
                lift_mid=rng.uniform(0.0020, 0.0046),
                lift_tip=rng.uniform(0.0004, 0.0022),
                n_segs=3, u_range=col_u,
            )

    m_cards = bpy.data.meshes.new("HairCards")
    bm.to_mesh(m_cards)
    bm.free()
    m_cards.update()
    m_cards.materials.append(hair_card_mat)
    cards_obj = bpy.data.objects.new("HairCards", m_cards)
    bpy.context.scene.collection.objects.link(cards_obj)
    cards_obj.parent = arm_obj
    vg = cards_obj.vertex_groups.new(name="head")
    vg.add(list(range(len(m_cards.vertices))), 1.0, "REPLACE")
    mod = cards_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return hair_base_obj, cards_obj


def build_harlan_3d_beard_and_brows(zf, morphed_dm, morphed_g, dm_to_godot_fn, base_uvs, base_faces, body_vert_set, eye_y_g, eye_z_g, arm_obj, hair_card_mat):
    """
    AAA Contoured 3D Short-Trimmed Beard Shell + Anatomically Fitted Multi-Strand Eyebrows (`eyebrow008`):
      - Beard: Smooth contoured 3D beard shell cloned directly from Harlan's morphed jaw/chin/cheeks/mustache
        topology (extruded smoothly 2.2..3.8 mm on chin/jaw, tapering cleanly to 0.3 mm at cheek & lip fades!)
        with a directional salt-and-pepper strand-alpha texture -> ZERO polka-dots, genuine 3D beard silhouette!
      - Eyebrows: Fitted MakeHuman `eyebrow008` brow-card geometry with high-res salt-and-pepper strand albedo + normal!
    """
    mouth_y = eye_y_g - 0.068
    chin_y = eye_y_g - 0.112
    face_c_g = np.array([0.0, eye_y_g - 0.045, eye_z_g + 0.068], dtype=np.float64)

    # --- 1. Contoured 3D Beard Shell from exact morphed jaw/chin/mustache faces ---
    def beard_strength_at(v):
        x, y, z = v[0], v[1], v[2]
        ax = abs(x)
        if z > eye_z_g + 0.078 or ax > 0.092 or y > mouth_y + 0.028 or y < chin_y - 0.035:
            return 0.0
        jaw = (
            max(0.0, min(1.0, (y - (chin_y - 0.022)) / 0.018))
            * max(0.0, min(1.0, ((mouth_y + 0.012 - ax * 0.14) - y) / 0.022))
            * max(0.0, min(1.0, ((eye_z_g + 0.068) - z) / 0.030))
            * max(0.0, min(1.0, (0.088 - ax) / 0.014))
        )
        must = (
            math.exp(-0.5 * ((y - (mouth_y + 0.0145)) / 0.0095) ** 2)
            * math.exp(-0.5 * ((ax / 0.035) ** 2))
            * max(0.0, min(1.0, ((eye_z_g + 0.018) - z) / 0.018))
        )
        # Connect mustache corners smoothly down into beard around mouth!
        corners = (
            math.exp(-0.5 * (((ax - 0.029) / 0.010) ** 2 + ((y - (mouth_y - 0.002)) / 0.014) ** 2))
            * max(0.0, min(1.0, ((eye_z_g + 0.022) - z) / 0.018))
        )
        mouth_cut = min(1.0, math.exp(-0.5 * (((y - mouth_y) / 0.0082) ** 2 + ((ax / 0.027) ** 2))) * 1.75)
        return max(0.0, min(1.0, max(jaw, must * 1.05, corners * 0.95) * (1.0 - mouth_cut)))

    b_strength = np.array([beard_strength_at(morphed_g[vi]) if vi in body_vert_set else 0.0 for vi in range(len(morphed_g))], dtype=np.float64)

    # Keep only faces touching the beard/mustache region
    beard_faces = [poly for poly in base_faces if all(vi in body_vert_set for vi, _ in poly) and any(b_strength[vi] > 0.08 for vi, _ in poly)]
    # Gently extrude beard vertices outward along face radial normal proportional to beard fullness (2.8 mm chin, 0.3 mm fade edge!)
    beard_verts_g = morphed_g.copy()
    for vi in range(len(morphed_g)):
        s = b_strength[vi]
        if s > 0.001:
            n_g = morphed_g[vi] - face_c_g
            nl = float(np.linalg.norm(n_g))
            if nl > 1e-5:
                n_g /= nl
                # Subtle downward gravity bias + natural 3.2 mm trimmed-beard thickness on chin/jaw
                extr = 0.0004 + 0.0028 * (s ** 0.75)
                beard_verts_g[vi] = morphed_g[vi] + n_g * extr + np.array([0.0, -0.0012 * s, 0.0])

    # Build planar-cylindrical face UVs on the beard shell so directional hair strands flow vertically downward!
    beard_used = sorted({vi for poly in beard_faces for vi, _ in poly})
    old_to_new = {o: i for i, o in enumerate(beard_used)}
    beard_verts_b = godot_to_blender(beard_verts_g[beard_used])
    beard_polys = [[old_to_new[vi] for vi, _ in poly] for poly in beard_faces]

    m_beard = bpy.data.meshes.new("Beard")
    m_beard.from_pydata([tuple(v) for v in beard_verts_b], [], beard_polys)
    m_beard.update()
    m_beard.polygons.foreach_set("use_smooth", [True] * len(m_beard.polygons))

    # Cylindrical U around face + vertical V + vertex-baked fade into a dedicated 1024^2 salt-and-pepper beard texture!
    uv_b = m_beard.uv_layers.new(name="UVMap").data
    # Store beard fullness in vertex color alpha/red so we can feather the texture alpha cleanly!
    vcol_b = m_beard.color_attributes.new(name="BeardFade", type="BYTE_COLOR", domain="CORNER")
    for pi, poly in enumerate(beard_faces):
        bl_p = m_beard.polygons[pi]
        for li, (vi, _) in enumerate(poly):
            vg = morphed_g[vi]
            ang = math.atan2(vg[0], max(0.01, (eye_z_g + 0.075) - vg[2]))
            u = 0.5 + ang / (math.pi * 0.92)
            v_val = (vg[1] - (chin_y - 0.03)) / 0.14
            uv_b[bl_p.loop_start + li].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v_val)))
            s = float(b_strength[vi])
            vcol_b.data[bl_p.loop_start + li].color = (s, s, s, 1.0)

    # Bake BeardFade to 1024^2 UV space via Cycles EMIT so edge feathering is 100% smooth & pixel-perfect!
    beard_obj = bpy.data.objects.new("Beard", m_beard)
    bpy.context.scene.collection.objects.link(beard_obj)
    beard_obj.parent = arm_obj
    vg_b = beard_obj.vertex_groups.new(name="head")
    vg_b.add(list(range(len(m_beard.vertices))), 1.0, "REPLACE")
    mod_b = beard_obj.modifiers.new("Armature", "ARMATURE")
    mod_b.object = arm_obj

    configure_cycles_baking(samples=1)
    all_objs = list(bpy.data.objects)
    vis_b = {o: o.hide_render for o in all_objs}
    for o in all_objs:
        if o.type == "MESH":
            o.hide_render = (o != beard_obj)
    bf_img = bpy.data.images.new("tmp_beard_fade", width=512, height=512, alpha=False)
    bf_img.colorspace_settings.name = "Non-Color"
    bf_mat = bpy.data.materials.new("tmp_beard_fade_mat")
    bf_mat.use_nodes = True
    nt = bf_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "BeardFade"
    nt.links.new(attr.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bf_img
    nt.nodes.active = tex
    beard_obj.data.materials.append(bf_mat)
    bpy.ops.object.select_all(action="DESELECT")
    beard_obj.select_set(True)
    bpy.context.view_layer.objects.active = beard_obj
    bpy.context.scene.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="EMIT")
    fade_1k = box_blur_2d(resize_bilinear(read_blender_image_top_down(bf_img)[:, :, 0], 1024, 1024), 4, passes=2)
    bpy.data.images.remove(bf_img)
    beard_obj.data.materials.clear()
    bpy.data.materials.remove(bf_mat)
    m_beard.color_attributes.remove(vcol_b)
    for o, hr in vis_b.items():
        o.hide_render = hr

    # Generate crisp 1024^2 directional salt-and-pepper trimmed-beard strand RGBA + Normal + ORM!
    sz = 1024
    rng = np.random.default_rng(6118)
    # Fine vertical hair-strand pattern (high X frequency, medium Y coherence -> crisp real trimmed bristles!)
    strands_raw = resize_bilinear(rng.normal(0.0, 1.0, (sz // 10, sz)).astype(np.float32), sz, sz)
    strands_fine = resize_bilinear(rng.normal(0.0, 1.0, (sz // 4, sz)).astype(np.float32), sz, sz)
    strand_h = np.clip(0.50 + 0.34 * strands_raw + 0.22 * strands_fine, 0.0, 1.0)
    silver_b = np.clip(0.28 + 0.32 * strands_raw + 0.16 * smooth_noise_2d(rng, sz, 24), 0.05, 0.68)
    br = np.clip((0.18 * (1.0 - silver_b) + 0.56 * silver_b) * (0.68 + 0.45 * strand_h), 0.0, 1.0)
    bg = np.clip((0.16 * (1.0 - silver_b) + 0.54 * silver_b) * (0.68 + 0.45 * strand_h), 0.0, 1.0)
    bb = np.clip((0.14 * (1.0 - silver_b) + 0.51 * silver_b) * (0.68 + 0.45 * strand_h), 0.0, 1.0)
    # Organic bristle-feathered alpha along cheeks, lip border & neck fade!
    ba = np.clip((fade_1k ** 0.72) * (0.55 + 0.65 * strand_h) - 0.14 * (1.0 - fade_1k), 0.0, 1.0)
    beard_alb = np.stack([br, bg, bb, ba], axis=-1)
    beard_nrm = height_to_normal_01(strand_h * fade_1k, strength=2.6)
    beard_orm = np.stack([np.clip(0.68 + 0.32 * strand_h, 0.55, 1.0), np.clip(0.76 - 0.08 * strand_h, 0.62, 0.86), np.zeros_like(strand_h)], axis=-1)

    mat_beard = make_pbr_material(
        "Mat_Beard",
        albedo_img=create_packed_blender_image("harlan_beard_albedo", beard_alb, is_data=False),
        normal_img=create_packed_blender_image("harlan_beard_normal", beard_nrm, is_data=True),
        orm_img=create_packed_blender_image("harlan_beard_orm", beard_orm, is_data=True),
        normal_strength=0.80, alpha_mode="CLIP", alpha_cutoff=0.26, double_sided=True, alpha_from_albedo=True,
    )
    m_beard.materials.append(mat_beard)

    # --- 2. Anatomically Fitted Multi-Strand Eyebrows (`eyebrow008`) ---
    br_v, br_uvs, br_faces = parse_obj(zf.read("eyebrows/eyebrow008/eyebrow008.obj").decode("utf-8", "ignore"))
    br_mhclo = parse_mhclo(zf.read("eyebrows/eyebrow008/eyebrow008.mhclo").decode("utf-8", "ignore"))
    br_fitted_dm, _ = fit_mhclo_verts(br_mhclo, morphed_dm)
    br_fitted_g = dm_to_godot_fn(br_fitted_dm)

    brow_src = load_zip_image_rgba(zf, "eyebrows/eyebrow008/eyebrow008.png", (512, 512))
    salt_br = np.clip(smooth_noise_2d(rng, 512, 64) * 0.35 + 0.38, 0.12, 0.72)
    brow_alb = brow_src.copy()
    brow_alb[:, :, 0] = np.clip(0.20 * (1.0 - salt_br) + 0.56 * salt_br, 0.0, 1.0)
    brow_alb[:, :, 1] = np.clip(0.19 * (1.0 - salt_br) + 0.54 * salt_br, 0.0, 1.0)
    brow_alb[:, :, 2] = np.clip(0.18 * (1.0 - salt_br) + 0.52 * salt_br, 0.0, 1.0)
    brow_alb[:, :, 3] = np.clip(brow_src[:, :, 3] * 0.96, 0.0, 1.0)

    mat_brow = make_pbr_material(
        "Mat_Eyebrows",
        albedo_img=create_packed_blender_image("harlan_brow_albedo", brow_alb, is_data=False),
        roughness=0.72, alpha_mode="BLEND", double_sided=True, alpha_from_albedo=True,
    )
    brow_obj, _ = create_blender_mesh_obj(
        "Eyebrows", br_fitted_g, br_uvs, br_faces, [[("head", 1.0)] for _ in range(len(br_fitted_g))], arm_obj,
        normal_push_m=0.0012,
    )
    brow_obj.data.materials.append(mat_brow)
    return beard_obj, brow_obj


# ---------------------------------------------------------------------------
# Refined Spectacles (Frame + Nose Pads + Curved Fresnel Glass Lenses)
# ---------------------------------------------------------------------------
def _add_tube_to_bm(bm, pts_b, radius, n_seg=6, closed=False):
    n_pts = len(pts_b)
    rings = []
    prev_n = None
    for i in range(n_pts):
        if closed:
            t = pts_b[(i + 1) % n_pts] - pts_b[(i - 1) % n_pts]
        elif i == 0:
            t = pts_b[1] - pts_b[0]
        elif i == n_pts - 1:
            t = pts_b[-1] - pts_b[-2]
        else:
            t = pts_b[i + 1] - pts_b[i - 1]
        t = t.normalized() if t.length > 1e-8 else Vector((1, 0, 0))
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((0, 1, 0))
            nv = t.cross(ref).normalized()
        else:
            nv = prev_n - t * prev_n.dot(t)
            if nv.length < 1e-6:
                ref = Vector((0, 1, 0)) if abs(t.y) < 0.85 else Vector((1, 0, 0))
                nv = t.cross(ref)
            nv.normalize()
        bv = t.cross(nv)
        prev_n = nv
        ring = []
        for si in range(n_seg):
            ang = 2.0 * math.pi * si / n_seg
            ring.append(bm.verts.new(pts_b[i] + (nv * math.cos(ang) + bv * math.sin(ang)) * radius))
        rings.append(ring)

    n_spans = n_pts if closed else (n_pts - 1)
    for i in range(n_spans):
        inext = (i + 1) % n_pts
        for si in range(n_seg):
            snext = (si + 1) % n_seg
            try:
                f = bm.faces.new((rings[i][si], rings[i][snext], rings[inext][snext], rings[inext][si]))
                f.smooth = True
            except ValueError:
                pass


def build_refined_spectacles(l_eye_g, r_eye_g, arm_obj):
    """Build thin dark tortoiseshell/gunmetal frames + nose pads (`Spectacles`) and curved lenses (`SpectaclesLenses`)."""
    cx = 0.5 * (l_eye_g[0] + r_eye_g[0])
    ey = 0.5 * (l_eye_g[1] + r_eye_g[1]) - 0.0052
    ez = 0.5 * (l_eye_g[2] + r_eye_g[2]) - 0.0258
    half_ipd = 0.5 * abs(r_eye_g[0] - l_eye_g[0])
    lens_rx, lens_ry = 0.0220, 0.0142
    rim_r = 0.00142

    bm_f = bmesh.new()
    bm_l = bmesh.new()
    n_rim = 24

    for sgn in (-1.0, 1.0):
        lx_c = cx + sgn * (half_ipd + 0.002)
        rim_pts_b = []
        lens_ring_verts = []
        for k in range(n_rim):
            th = 2.0 * math.pi * k / n_rim
            ct, st = math.cos(th), math.sin(th)
            sx = math.copysign(abs(ct) ** 0.72, ct)
            sy = math.copysign(abs(st) ** 0.72, st)
            x = lx_c + sx * lens_rx
            y = ey + sy * lens_ry
            z = ez + 0.004 * ((x - cx) / 0.06) ** 2
            p_b = Vector(godot_to_blender((x, y, z)))
            rim_pts_b.append(p_b)
            # Slightly inset lens ring
            lx_in = lx_c + sx * (lens_rx - 0.0005)
            ly_in = ey + sy * (lens_ry - 0.0005)
            lz_in = ez + 0.004 * ((lx_in - cx) / 0.06) ** 2
            lens_ring_verts.append(bm_l.verts.new(Vector(godot_to_blender((lx_in, ly_in, lz_in)))))
        _add_tube_to_bm(bm_f, rim_pts_b, rim_r, n_seg=6, closed=True)

        # Curved lens center vertex slightly bowed forward (-Z_g = +Y_b) for realistic specular reflection!
        c_lens = bm_l.verts.new(Vector(godot_to_blender((lx_c, ey, ez - 0.0022))))
        for k in range(n_rim):
            try:
                f = bm_l.faces.new((c_lens, lens_ring_verts[k], lens_ring_verts[(k + 1) % n_rim]))
                f.smooth = True
            except ValueError:
                pass

        # Temple arms + subtle ear-hook bend
        hinge_x = lx_c + sgn * (lens_rx + 0.002)
        hinge_z = ez + 0.004 * ((hinge_x - cx) / 0.06) ** 2
        ear_x = cx + sgn * 0.077
        temple_g = [
            (hinge_x, ey + 0.004, hinge_z),
            (hinge_x + sgn * 0.006, ey + 0.004, hinge_z + 0.006),
            (ear_x, ey + 0.005, hinge_z + 0.056),
            (ear_x, ey + 0.006, hinge_z + 0.102),
            (ear_x - sgn * 0.003, ey - 0.004, hinge_z + 0.119),
            (ear_x - sgn * 0.005, ey - 0.022, hinge_z + 0.126),
        ]
        _add_tube_to_bm(bm_f, [Vector(godot_to_blender(p)) for p in temple_g], rim_r * 0.90, n_seg=6, closed=False)

        # Delicate nose pad arm resting on bridge
        in_x = lx_c - sgn * (lens_rx - 0.002)
        pad_g = [
            (in_x, ey + 0.001, ez + 0.001),
            (in_x - sgn * 0.003, ey - 0.001, ez + 0.008),
            (in_x - sgn * 0.004, ey - 0.004, ez + 0.011),
        ]
        _add_tube_to_bm(bm_f, [Vector(godot_to_blender(p)) for p in pad_g], rim_r * 0.60, n_seg=5, closed=False)

    # Nose bridge arch
    in_x = half_ipd + 0.002 - lens_rx
    bridge_g = [
        (cx - in_x, ey + 0.004, ez + 0.001),
        (cx - in_x * 0.45, ey + 0.007, ez - 0.002),
        (cx, ey + 0.008, ez - 0.003),
        (cx + in_x * 0.45, ey + 0.007, ez - 0.002),
        (cx + in_x, ey + 0.004, ez + 0.001),
    ]
    _add_tube_to_bm(bm_f, [Vector(godot_to_blender(p)) for p in bridge_g], rim_r * 1.05, n_seg=6, closed=False)

    mat_frame = make_pbr_material("Mat_Spectacles", base_color=(0.13, 0.10, 0.08, 1.0), roughness=0.25, metallic=0.55)
    mat_lens = make_pbr_material("Mat_SpectaclesLenses", base_color=(0.86, 0.95, 0.94, 0.12), roughness=0.03, metallic=0.05, alpha_mode="BLEND", double_sided=True)

    objs = []
    for nm, bm_x, mat_x in (("Spectacles", bm_f, mat_frame), ("SpectaclesLenses", bm_l, mat_lens)):
        m = bpy.data.meshes.new(nm)
        bm_x.to_mesh(m)
        bm_x.free()
        m.update()
        m.materials.append(mat_x)
        o = bpy.data.objects.new(nm, m)
        bpy.context.scene.collection.objects.link(o)
        o.parent = arm_obj
        vg = o.vertex_groups.new(name="head")
        vg.add(list(range(len(m.vertices))), 1.0, "REPLACE")
        mod = o.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        objs.append(o)
    return objs[0], objs[1]


# ---------------------------------------------------------------------------
# Tailored Lab Coat Accessories (Buttons + Clipped TIST ID Badge + Pocket Pen + pH Card)
# ---------------------------------------------------------------------------
def build_lab_accessories(outfit_verts_g, coat_comp, shirt_comp, bone_pos_g, arm_obj):
    """
    Build a single ultra-lean merged mesh (`LabAccessories`, 1 draw call!) containing:
      - 3D matte dark-horn lab coat buttons + chambray shirt placket buttons
      - Clipped TIST ID Badge + silver clip + pocket pen + laminated pH buffer card on left chest pocket
    """
    coat_pts = outfit_verts_g[list(coat_comp)]
    shirt_pts = outfit_verts_g[list(shirt_comp)]
    s3_y = float(bone_pos_g["spine_03"][1])

    # Measure front-left chest pocket surface on coat (-X is character LEFT, -Z is forward!)
    pocket_cand = coat_pts[(coat_pts[:, 0] > -0.14) & (coat_pts[:, 0] < -0.05) & (coat_pts[:, 1] > s3_y - 0.14) & (coat_pts[:, 1] < s3_y - 0.01) & (coat_pts[:, 2] < -0.04)]
    if len(pocket_cand) > 0:
        px = float(np.median(pocket_cand[:, 0]))
        py = float(np.percentile(pocket_cand[:, 1], 55))
        pz = float(np.min(pocket_cand[:, 2])) - 0.004
    else:
        px, py, pz = -0.105, s3_y - 0.075, -0.132

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def add_box(center_g, size_g, uv_patch, tilt_x=0.0, tilt_y=0.0):
        cb = Vector(godot_to_blender(center_g))
        # size in Blender: (sx, sz, sy)
        mat = Matrix.Translation(cb) @ Euler((tilt_x, 0.0, tilt_y), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size_g[0], size_g[2], size_g[1], 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        u0, v0, u1, v1 = uv_patch
        for v in ret["verts"]:
            for f in v.link_faces:
                for li, loop in enumerate(f.loops):
                    loop[uv_layer].uv = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))[li % 4]

    def add_cyl(center_g, radius, height, axis_b, uv_patch, segs=10):
        cb = Vector(godot_to_blender(center_g))
        rot = Vector((0, 0, 1)).rotation_difference(Vector(axis_b).normalized()).to_matrix().to_4x4()
        mat = Matrix.Translation(cb) @ rot
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height, matrix=mat)
        u0, v0, u1, v1 = uv_patch
        for v in ret["verts"]:
            for f in v.link_faces:
                for loop in f.loops:
                    loop[uv_layer].uv = (0.5 * (u0 + u1), 0.5 * (v0 + v1))

    # 1. TIST ID Badge clipped cleanly to left breast pocket (sleek 4.4 x 6.2 cm, seated snug against chest!)
    add_box((px - 0.008, py - 0.012, pz - 0.001), (0.044, 0.062, 0.003), (0.04, 0.04, 0.46, 0.46), tilt_x=0.05, tilt_y=-0.16)
    # Metallic alligator badge clip at top of badge
    add_box((px - 0.008, py + 0.022, pz - 0.002), (0.012, 0.013, 0.006), (0.55, 0.05, 0.72, 0.22), tilt_x=0.05, tilt_y=-0.16)
    # 2. Laminated pH Buffer Card peeking subtly (1.6 cm top strip) inside breast pocket
    add_box((px + 0.020, py + 0.024, pz + 0.003), (0.036, 0.020, 0.0025), (0.04, 0.54, 0.46, 0.96), tilt_x=0.04, tilt_y=-0.12)
    # 3. Brushed-steel lab pen clipped neatly beside pocket
    add_cyl((px + 0.036, py + 0.012, pz + 0.000), 0.0036, 0.072, (0.05, 0.04, 1.0), (0.55, 0.05, 0.72, 0.22), segs=8)

    # 4. Chambray shirt placket buttons down center chest (strictly upper chest above waist!)
    for bi in range(4):
        by = s3_y - 0.01 - bi * 0.078
        near = shirt_pts[(np.abs(shirt_pts[:, 0]) < 0.025) & (np.abs(shirt_pts[:, 1] - by) < 0.025) & (shirt_pts[:, 2] < -0.02)]
        bz = float(np.min(near[:, 2])) - 0.0022 if len(near) > 0 else (pz + 0.012)
        add_cyl((0.0, by, bz), 0.0054, 0.0028, (0, 1, 0), (0.78, 0.55, 0.94, 0.72), segs=10)

    # Triangulate LabAccessories cleanly so glTF exporter computes tangents with zero warnings!
    bmesh.ops.triangulate(bm, faces=bm.faces[:])

    # Bake crisp 512^2 Accessories Atlas (ID Badge + pH Buffer Chart + Metal/Horn Swatches)
    sz = 512
    acc_alb = np.full((sz, sz, 3), 0.85, dtype=np.float32)
    # Bottom-left (V in [0..0.5], U in [0..0.5] -> top-down rows [256..512], cols [0..256]): TIST ID Badge!
    acc_alb[256:512, 0:256] = (0.93, 0.94, 0.95)
    acc_alb[256:308, 0:256] = (0.10, 0.34, 0.42)  # TIST deep teal header stripe
    acc_alb[324:424, 24:116] = (0.52, 0.58, 0.64)  # Mini photo frame
    acc_alb[340:358, 130:232] = (0.18, 0.22, 0.28) # Name bar
    acc_alb[372:384, 130:212] = (0.34, 0.40, 0.46) # Title bar
    acc_alb[450:490, 24:232] = (0.18, 0.20, 0.22)  # Barcode strip
    # Top-left (rows [0..256], cols [0..256]): Laminated pH Buffer Chart (colorful pH 4..9 reference bars!)
    acc_alb[0:256, 0:256] = (0.95, 0.95, 0.93)
    ph_cols = [(0.82, 0.26, 0.22), (0.88, 0.54, 0.18), (0.86, 0.78, 0.22), (0.28, 0.68, 0.38), (0.20, 0.56, 0.68), (0.34, 0.36, 0.72)]
    for ci, col in enumerate(ph_cols):
        y0 = 28 + ci * 34
        acc_alb[y0:y0 + 24, 26:230] = col
    # Right side swatches: silver metal, dark horn coat button, pearlescent shirt button
    acc_alb[256:512, 256:384] = (0.72, 0.74, 0.76)  # Brushed steel clip & pen
    acc_alb[256:512, 384:512] = (0.22, 0.20, 0.18)  # Matte dark horn lab coat buttons
    acc_alb[0:256, 384:512] = (0.78, 0.80, 0.84)    # Chambray shirt buttons

    img_acc = create_packed_blender_image("harlan_accessories_albedo", acc_alb, is_data=False, jpeg_quality=92)
    mat_acc = make_pbr_material("Mat_LabAccessories", albedo_img=img_acc, roughness=0.38, metallic=0.12)

    m = bpy.data.meshes.new("LabAccessories")
    bm.to_mesh(m)
    bm.free()
    m.update()
    m.materials.append(mat_acc)
    obj = bpy.data.objects.new("LabAccessories", m)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = arm_obj
    vg = obj.vertex_groups.new(name="spine_03")
    vg.add(list(range(len(m.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    return obj


# ---------------------------------------------------------------------------
# Cycles Ray-Traced AO + High-to-Low Sculpted Tangent Normal Baking!
# ---------------------------------------------------------------------------
def configure_cycles_baking(samples=48):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"  # Deterministic, zero HIP shader-compile lag, ~2-4s on Ryzen 7 5800X!
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 8
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = True


def bake_cycles_ao(target_obj, occluders, size=1024, samples=48, *, fixed_samples=False):
    """Bake true ray-traced Cycles Ambient Occlusion onto target_obj's UVMap with all occluders visible."""
    configure_cycles_baking(samples=samples)
    if fixed_samples:
        bpy.context.scene.cycles.use_adaptive_sampling = False
    # Temporarily disable Armature modifiers during rest-pose bake so rest pose matches UVs cleanly
    all_objs = list(bpy.data.objects)
    vis_backup = {o: o.hide_render for o in all_objs}
    keep_set = set(occluders) | {target_obj}
    for o in all_objs:
        if o.type == "MESH":
            o.hide_render = (o not in keep_set)

    # Save & swap material to clean bake target material
    orig_mats = list(target_obj.data.materials)
    img = bpy.data.images.new(f"tmp_ao_{target_obj.name}", width=size, height=size, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    mat = bpy.data.materials.new(f"tmp_bake_ao_{target_obj.name}")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    target_obj.data.materials.clear()
    target_obj.data.materials.append(mat)

    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj

    t0 = time.time()
    bpy.context.scene.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="AO")
    print(f"  [Cycles AO] {target_obj.name:16s} ({size}x{size}, {samples} spp): {time.time() - t0:.2f}s")

    ao_arr = read_blender_image_top_down(img)[:, :, 0].copy()
    bpy.data.images.remove(img)
    target_obj.data.materials.clear()
    for m in orig_mats:
        target_obj.data.materials.append(m)
    bpy.data.materials.remove(mat)
    for o, hr in vis_backup.items():
        o.hide_render = hr
    return np.clip(ao_arr, 0.0, 1.0)


def bake_cycles_high_to_low_normal(low_obj, sculpt_fn, size=1024, subsurf_levels=2, cage_extrusion=0.018):
    """
    Create a temporary Subsurf high-poly sculpt copy of low_obj, apply anatomical wrinkle/fold sculpting,
    and bake a Cycles High-to-Low Tangent-Space Normal Map onto low_obj!
    """
    configure_cycles_baking(samples=16)
    hi_mesh = low_obj.data.copy()
    hi_obj = bpy.data.objects.new(f"tmp_hi_{low_obj.name}", hi_mesh)
    bpy.context.scene.collection.objects.link(hi_obj)
    hi_obj.matrix_world = low_obj.matrix_world.copy()
    if hi_obj.data.shape_keys is not None:
        hi_obj.shape_key_clear()
    hi_obj.modifiers.new("Subsurf", "SUBSURF").levels = subsurf_levels
    hi_obj.modifiers["Subsurf"].render_levels = subsurf_levels

    # Apply Subsurf so we can displace real high-res vertices directly!
    bpy.ops.object.select_all(action="DESELECT")
    hi_obj.select_set(True)
    bpy.context.view_layer.objects.active = hi_obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    sculpt_fn(hi_obj.data)
    hi_obj.data.update()

    # Hide everything except hi_obj & low_obj
    all_objs = [o for o in bpy.data.objects if o != hi_obj]
    vis_backup = {o: o.hide_render for o in all_objs}
    for o in all_objs:
        if o.type == "MESH":
            o.hide_render = (o != low_obj)
    hi_obj.hide_render = False

    orig_mats = list(low_obj.data.materials)
    img = bpy.data.images.new(f"tmp_nrm_{low_obj.name}", width=size, height=size, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    mat = bpy.data.materials.new(f"tmp_bake_nrm_{low_obj.name}")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    low_obj.data.materials.clear()
    low_obj.data.materials.append(mat)

    bpy.ops.object.select_all(action="DESELECT")
    hi_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    t0 = time.time()
    bpy.context.scene.render.bake.use_selected_to_active = True
    bpy.context.scene.render.bake.cage_extrusion = cage_extrusion
    bpy.context.scene.render.bake.max_ray_distance = cage_extrusion * 2.0
    bpy.context.scene.render.bake.normal_space = "TANGENT"
    bpy.ops.object.bake(type="NORMAL")
    print(f"  [Cycles Normal] {low_obj.name:14s} (Hi={len(hi_obj.data.polygons)}p -> Low={len(low_obj.data.polygons)}p, {size}x{size}): {time.time() - t0:.2f}s")

    nrm_arr = read_blender_image_top_down(img)[:, :, :3].copy()
    bpy.data.images.remove(img)
    low_obj.data.materials.clear()
    for m in orig_mats:
        low_obj.data.materials.append(m)
    bpy.data.materials.remove(mat)
    bpy.data.objects.remove(hi_obj, do_unlink=True)
    bpy.data.meshes.remove(hi_mesh)
    for o, hr in vis_backup.items():
        o.hide_render = hr
    return np.clip(nrm_arr, 0.0, 1.0)


# ---------------------------------------------------------------------------
# High-Poly Sculpting Functions (61yo Facial Age Creases + Tailored Cloth Folds)
# ---------------------------------------------------------------------------
def make_harlan_face_sculpt_fn(eye_y_g, eye_z_g):
    """Sculpt subtle, anatomically placed 61yo forehead lines, crow's-feet, nasolabial folds & glabellar creases."""
    # Convert landmarks to Blender Z-up (+Y fwd)
    ey_b = eye_y_g
    efwd_b = -eye_z_g
    mouth_z = ey_b - 0.068

    def sculpt(mesh):
        n = len(mesh.vertices)
        cos = np.empty(n * 3, dtype=np.float32)
        nrms = np.empty(n * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", cos)
        mesh.vertices.foreach_get("normal", nrms)
        co = cos.reshape((n, 3))
        nr = nrms.reshape((n, 3))

        x, y, z = co[:, 0], co[:, 1], co[:, 2]  # Blender: X=right, Y=fwd, Z=up
        ax = np.abs(x)
        front = np.clip((y - (efwd_b - 0.035)) / 0.025, 0.0, 1.0)

        disp = np.zeros(n, dtype=np.float32)

        # 1. Three gentle horizontal forehead lines (tapering gracefully toward temples)
        fh_env = front * np.exp(-0.5 * ((ax / 0.044) ** 2)) * np.exp(-0.5 * (((z - (ey_b + 0.042)) / 0.018) ** 2))
        fh_wave = np.sin((z - (ey_b + 0.026)) * 2.0 * math.pi / 0.0115 - 0.35 * (ax / 0.05) ** 2)
        disp -= 0.00042 * fh_env * np.clip(fh_wave, 0.0, 1.0) ** 1.4

        # 2. Subtle vertical glabellar maturity lines between brows
        glab_env = front * np.exp(-0.5 * (((ax - 0.0065) / 0.0045) ** 2 + ((z - (ey_b + 0.017)) / 0.008) ** 2))
        disp -= 0.00045 * glab_env

        # 3. Warm crow's-feet smile lines radiating from outer eye corners
        cf_dx = ax - 0.050
        cf_dz = z - (ey_b - 0.002)
        cf_r = np.sqrt(cf_dx * cf_dx + cf_dz * cf_dz)
        cf_ang = np.arctan2(cf_dz, np.maximum(cf_dx, 1e-4))
        cf_env = front * np.clip((cf_dx + 0.002) / 0.006, 0.0, 1.0) * np.exp(-0.5 * ((cf_r / 0.014) ** 2))
        cf_rays = np.cos(cf_ang * 7.5)
        disp -= 0.00038 * cf_env * np.clip(cf_rays, 0.0, 1.0) ** 1.6

        # 4. Mature nasolabial smile folds (curving from side of nostrils down around mouth corners)
        nl_target_x = 0.018 + 0.42 * np.clip((ey_b - 0.032 - z) / 0.045, 0.0, 1.0) * 0.045
        nl_dist = np.abs(ax - nl_target_x)
        nl_z_env = np.clip((ey_b - 0.028 - z) / 0.008, 0.0, 1.0) * np.clip((z - (mouth_z - 0.018)) / 0.012, 0.0, 1.0)
        nl_groove = front * nl_z_env * np.exp(-0.5 * ((nl_dist / 0.0045) ** 2))
        disp -= 0.00065 * nl_groove

        # 5. Subtle tear-trough / lower-lid maturity contour
        tt_env = front * np.exp(-0.5 * (((ax - 0.030) / 0.018) ** 2 + ((z - (ey_b - 0.017)) / 0.0045) ** 2))
        disp -= 0.00035 * tt_env

        co += nr * disp[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return sculpt


def make_harlan_outfit_sculpt_fn(bone_pos_g):
    """Sculpt realistic tailored lab-coat gravity creases, elbow compression folds & chino knee drape."""
    el_z = float(bone_pos_g["lowerarm_r"][1])
    el_x = abs(float(bone_pos_g["lowerarm_r"][0]))
    kn_z = float(bone_pos_g["calf_l"][1])
    pel_z = float(bone_pos_g["pelvis"][1])
    s3_z = float(bone_pos_g["spine_03"][1])

    def sculpt(mesh):
        n = len(mesh.vertices)
        cos = np.empty(n * 3, dtype=np.float32)
        nrms = np.empty(n * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", cos)
        mesh.vertices.foreach_get("normal", nrms)
        co = cos.reshape((n, 3))
        nr = nrms.reshape((n, 3))
        x, y, z = co[:, 0], co[:, 1], co[:, 2]
        ax = np.abs(x)

        disp = np.zeros(n, dtype=np.float32)

        # 1. Sleeve elbow radial compression creases
        el_env = np.exp(-0.5 * (((ax - el_x) / 0.095) ** 2 + ((z - el_z) / 0.085) ** 2))
        disp += 0.0018 * el_env * np.sin((ax - el_x) * 65.0 + y * 28.0)

        # 2. Lower lab coat hem vertical gravity drape flutes
        hem_env = np.clip((pel_z + 0.08 - z) / 0.14, 0.0, 1.0) * np.clip((z - (kn_z + 0.12)) / 0.06, 0.0, 1.0) * np.clip((ax + np.abs(y) - 0.09) / 0.05, 0.0, 1.0)
        ang = np.arctan2(y, x)
        disp += 0.0022 * hem_env * (0.6 * np.sin(ang * 9.0 + 0.7) + 0.4 * np.cos(ang * 15.0 - 0.5))

        # 3. Shoulder & lapel subtle cloth tension ripples
        sh_env = np.exp(-0.5 * (((z - (s3_z + 0.05)) / 0.09) ** 2)) * np.clip((ax - 0.08) / 0.08, 0.0, 1.0)
        disp += 0.0012 * sh_env * np.sin(z * 58.0 + y * 24.0)

        # 4. Chino knee drape folds & ankle break creases
        kn_env = np.exp(-0.5 * (((z - kn_z) / 0.095) ** 2)) * np.clip((0.24 - ax) / 0.06, 0.0, 1.0)
        disp += 0.0020 * kn_env * np.sin(z * 72.0 + y * 18.0 + ax * 20.0)
        ank_env = np.exp(-0.5 * (((z - 0.14) / 0.055) ** 2))
        disp += 0.0016 * ank_env * np.sin(z * 85.0 - y * 22.0)

        co += nr * disp[:, None]
        mesh.vertices.foreach_set("co", co.ravel())

    return sculpt


# ---------------------------------------------------------------------------
# Cycles-Enhanced 2K Texture Bakers (Skin, Eyes, Lab Coat/Shirt/Chinos, Shoes)
# ---------------------------------------------------------------------------
def bake_harlan_skin_maps(zf, body_obj, ao_1k, hi_nrm_1k, eye_y_g, eye_z_g):
    """
    2048^2 61yo Weathered Skin Albedo + Cycles Baked AO/Normal + Fine Dermal Pores + Subtle Beard Undertone.
    Uses actual vertex-interpolated 3D coordinates rasterized via Cycles/UV (ZERO 8-bit stair-step!).
    """
    size = 2048
    a_mid = load_zip_image_rgba(zf, "skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png", (size, size))[:, :, :3]
    a_old = load_zip_image_rgba(zf, "skins/old_caucasian_male/old_lightskinned_male_diffuse.png", (size, size))[:, :, :3]
    alb = a_mid * 0.52 + a_old * 0.48

    # Bake smooth 32-bit float 3D rest position in UV space via Cycles EMIT bake (ZERO 8-bit quantization!)
    configure_cycles_baking(samples=1)
    all_objs = list(bpy.data.objects)
    vis_b = {o: o.hide_render for o in all_objs}
    for o in all_objs:
        if o.type == "MESH":
            o.hide_render = (o != body_obj)

    orig_mats = list(body_obj.data.materials)
    pos_img = bpy.data.images.new("tmp_pos_skin", width=512, height=512, alpha=False, float_buffer=True)
    pos_img.colorspace_settings.name = "Non-Color"
    pmat = bpy.data.materials.new("tmp_pos_mat")
    pmat.use_nodes = True
    nt = pmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geom.outputs["Position"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = pos_img
    nt.nodes.active = tex
    body_obj.data.materials.clear()
    body_obj.data.materials.append(pmat)

    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.context.scene.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="EMIT")
    pos_512 = read_blender_image_top_down(pos_img)[:, :, :3]  # Blender coords: X=right, Y=fwd, Z=up!
    bpy.data.images.remove(pos_img)
    body_obj.data.materials.clear()
    for m in orig_mats:
        body_obj.data.materials.append(m)
    bpy.data.materials.remove(pmat)
    for o, hr in vis_b.items():
        o.hide_render = hr

    pos_2k = resize_bilinear(pos_512, size, size)
    wx = pos_2k[:, :, 0]
    wy_fwd = pos_2k[:, :, 1]
    wz_up = pos_2k[:, :, 2]
    ax = np.abs(wx)

    eye_z = eye_y_g
    eye_fwd = -eye_z_g
    mouth_z = eye_z - 0.068
    nose_z = eye_z - 0.030
    chin_z = eye_z - 0.112
    forehead_z = eye_z + 0.048

    head_mask = np.clip((wz_up - (eye_z - 0.160)) / 0.025, 0.0, 1.0)
    front_face = head_mask * np.clip((wy_fwd - (eye_fwd - 0.045)) / 0.040, 0.0, 1.0)

    def gauss3(x0, fwd0, z0, sx, sf, sz, sym_x=False):
        dx = (ax - x0) if sym_x else (wx - x0)
        return np.exp(-0.5 * ((dx / sx) ** 2 + ((wy_fwd - fwd0) / sf) ** 2 + ((wz_up - z0) / sz) ** 2))

    # 3-Zone realistic human facial color theory!
    m_forehead = gauss3(0.0, eye_fwd + 0.010, forehead_z, 0.056, 0.035, 0.032)
    m_nose = gauss3(0.0, eye_fwd + 0.026, nose_z, 0.019, 0.028, 0.028)
    m_cheeks = gauss3(0.044, eye_fwd + 0.008, eye_z - 0.025, 0.032, 0.032, 0.024, sym_x=True)
    m_ears = gauss3(0.084, eye_fwd - 0.080, eye_z - 0.014, 0.022, 0.034, 0.038, sym_x=True)
    m_lips = gauss3(0.0, eye_fwd + 0.016, mouth_z, 0.028, 0.022, 0.010)
    m_jaw_cool = gauss3(0.0, eye_fwd + 0.005, chin_z + 0.015, 0.064, 0.048, 0.036)
    m_tzone = np.clip(m_nose + 0.80 * m_forehead, 0.0, 1.0)

    rng = np.random.default_rng(6120)
    n_macro = smooth_noise_2d(rng, size, 32)
    n_med = smooth_noise_2d(rng, size, 96)
    n_fine = smooth_noise_2d(rng, size, 384)

    # Warm sun-weathered West Texas baseline (rich natural tone under bright lab lights)
    alb[:, :, 0] *= (1.0 + 0.015 * n_macro + 0.006 * n_med) * 0.89
    alb[:, :, 1] *= (1.0 + 0.009 * n_macro - 0.004 * n_med) * 0.83
    alb[:, :, 2] *= (1.0 - 0.007 * n_macro - 0.006 * n_med) * 0.77

    # Zone 1: Golden-warm forehead; Zone 2: Rosy cheeks/nose/ears; Zone 3: Cooler olive-slate jaw
    alb[:, :, 0] *= (1.0 + 0.025 * m_forehead + 0.052 * (0.40 * m_cheeks + 0.30 * m_nose + 0.28 * m_ears) - 0.030 * m_jaw_cool)
    alb[:, :, 1] *= (1.0 + 0.010 * m_forehead - 0.024 * (0.40 * m_cheeks + 0.30 * m_nose + 0.28 * m_ears) - 0.012 * m_jaw_cool)
    alb[:, :, 2] *= (1.0 - 0.018 * m_forehead - 0.036 * (0.40 * m_cheeks + 0.30 * m_nose + 0.28 * m_ears) + 0.016 * m_jaw_cool)

    # Natural muted masculine lips
    lip_b = np.clip(m_lips * 0.36, 0.0, 0.38)
    alb[:, :, 0] = alb[:, :, 0] * (1.0 - lip_b) + 0.58 * lip_b
    alb[:, :, 1] = alb[:, :, 1] * (1.0 - lip_b) + 0.36 * lip_b
    alb[:, :, 2] = alb[:, :, 2] * (1.0 - lip_b) + 0.33 * lip_b

    # Subtle skin stubble/follicle undertone right underneath our 3D Beard cards (seamless zero-gap transition!)
    jaw_zone = (
        np.clip((wz_up - (chin_z - 0.024)) / 0.018, 0.0, 1.0)
        * np.clip(((mouth_z + 0.010 - ax * 0.14) - wz_up) / 0.022, 0.0, 1.0)
        * np.clip((wy_fwd - (eye_fwd - 0.068)) / 0.032, 0.0, 1.0)
        * np.clip((0.088 - ax) / 0.014, 0.0, 1.0)
    )
    must_zone = (
        np.exp(-0.5 * ((wz_up - (mouth_z + 0.015)) / 0.008) ** 2)
        * np.exp(-0.5 * ((ax / 0.032) ** 2))
        * np.clip((wy_fwd - (eye_fwd - 0.012)) / 0.016, 0.0, 1.0)
    )
    mouth_cut = np.clip(np.exp(-0.5 * (((wz_up - mouth_z) / 0.010) ** 2 + ((ax / 0.031) ** 2))) * 1.45, 0.0, 1.0)
    stubble_m = box_blur_2d(np.clip((jaw_zone * 0.90 + must_zone * 0.85) * (1.0 - mouth_cut), 0.0, 1.0) * head_mask, 8, passes=2)
    stubble_m *= (1.0 - box_blur_2d(mouth_cut, 4, passes=2))

    follicle = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    salt_f = np.clip((follicle - 0.6) * 1.1 + 0.20, 0.0, 0.55)
    st_r = 0.24 * (1.0 - salt_f) + 0.50 * salt_f
    st_g = 0.22 * (1.0 - salt_f) + 0.48 * salt_f
    st_b = 0.20 * (1.0 - salt_f) + 0.46 * salt_f
    st_d = np.clip(stubble_m * (0.48 + 0.20 * np.clip(follicle * 0.5 + 0.5, 0.0, 1.0)), 0.0, 0.68)
    alb[:, :, 0] = alb[:, :, 0] * (1.0 - st_d) + st_r * st_d
    alb[:, :, 1] = alb[:, :, 1] * (1.0 - st_d) + st_g * st_d
    alb[:, :, 2] = alb[:, :, 2] * (1.0 - st_d) + st_b * st_d

    # Multiply subtle Cycles ray-traced contact AO into skin albedo cavities (eye sockets, nostrils, ears, under-collar!)
    ao_2k = resize_bilinear(ao_1k, size, size)
    ao_cav = np.clip(0.70 + 0.30 * ao_2k, 0.64, 1.0)
    # Warm hemoglobin tint in skin shadows (avoids dead grey CG ambient shadows!)
    alb[:, :, 0] *= np.clip(0.76 + 0.24 * ao_2k, 0.70, 1.0)
    alb[:, :, 1] *= ao_cav
    alb[:, :, 2] *= np.clip(0.66 + 0.34 * ao_2k, 0.60, 1.0)

    # Combine Cycles High-to-Low Sculpted Age-Crease Normal (1024^2) + Fine Dermal Pores & Lip Creases!
    ns = 1024
    pores = box_blur_2d(rng.normal(0.0, 0.30, (ns, ns)).astype(np.float32), 1, passes=1)
    st_1k = resize_bilinear(stubble_m, ns, ns)
    lips_1k = resize_bilinear(m_lips, ns, ns)
    xx1 = np.mgrid[0:ns, 0:ns][1].astype(np.float32)
    h_micro = pores * 0.35 + np.sin(xx1 * 0.52) * 0.14 * lips_1k + rng.normal(0.0, 0.45, (ns, ns)).astype(np.float32) * st_1k
    micro_nrm = height_to_normal_01(h_micro, strength=0.65)
    final_nrm = blend_normals_udn_01(hi_nrm_1k, micro_nrm, detail_weight=0.55)

    # 1024^2 Skin ORM (R=Cycles Ray-Traced AO, G=Anatomical Pore Roughness 0.42..0.64 + Beard 0.80, B=0)
    rough_2k = np.full((size, size), 0.58, dtype=np.float32)
    rough_2k -= 0.06 * front_face
    rough_2k -= 0.09 * m_tzone
    rough_2k = rough_2k * (1.0 - m_lips) + 0.32 * m_lips
    rough_2k = rough_2k * (1.0 - stubble_m) + 0.78 * stubble_m
    rough_2k += 0.020 * n_fine
    rough_1k = np.clip(resize_bilinear(rough_2k, ns, ns), 0.28, 0.86)
    ao_clean = np.clip(0.25 + 0.75 * ao_1k, 0.22, 1.0)
    orm_1k = np.stack([ao_clean, rough_1k, np.zeros_like(ao_clean)], axis=-1)

    return np.clip(alb, 0.0, 1.0), final_nrm, orm_1k


def bake_harlan_eye_map(zf):
    """
    1024^2 Warm Hazel-Amber Intelligent Eyes with **Pronounced Upper-Eyelid Sclera Shadow**
    (eliminates wide-eyed doll stare!).
    """
    size = 1024
    arr = load_zip_image_rgba(zf, "eyes/materials/brownlight_eye.png", (size, size))[:, :, :3]
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    out = np.clip(arr * np.array([1.14, 1.13, 1.11])[None, None, :] + 0.02, 0.0, 1.0)

    for cx, cy in ((723.3, 302.8), (300.3, 718.3)):
        dx, dy = xx - cx, yy - cy
        rr = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)
        fibers = (
            0.50 * np.sin(ang * 46.0 + np.sin(ang * 6.0) * 0.8)
            + 0.32 * np.sin(ang * 92.0 - rr * 0.08)
            + 0.18 * np.cos(ang * 138.0 + rr * 0.14)
        )
        m_pupil = np.clip((32.0 - rr) / 4.5, 0.0, 1.0)
        m_iris = np.clip((rr - 29.0) / 5.0, 0.0, 1.0) * np.clip((116.0 - rr) / 7.0, 0.0, 1.0)
        m_collarette = np.exp(-0.5 * ((rr - 46.0) / 11.0) ** 2) * m_iris
        m_limbal = np.exp(-0.5 * ((rr - 110.0) / 7.5) ** 2)
        m_sclera = np.clip((rr - 118.0) / 14.0, 0.0, 1.0) * np.clip((260.0 - rr) / 50.0, 0.0, 1.0)

        iris_r = np.clip((82.0 + 38.0 * (fibers * 0.5 + 0.5) + 34.0 * m_collarette) / 255.0, 0.0, 1.0)
        iris_g = np.clip((68.0 + 32.0 * (fibers * 0.5 + 0.5) + 22.0 * m_collarette) / 255.0, 0.0, 1.0)
        iris_b = np.clip((45.0 + 20.0 * (fibers * 0.5 + 0.5) + 4.0 * m_collarette) / 255.0, 0.0, 1.0)

        blend = m_iris * 0.80
        out[:, :, 0] = out[:, :, 0] * (1.0 - blend) + iris_r * blend
        out[:, :, 1] = out[:, :, 1] * (1.0 - blend) + iris_g * blend
        out[:, :, 2] = out[:, :, 2] * (1.0 - blend) + iris_b * blend

        # Crisp dark limbal ring + optical pupil
        out[:, :, 0] *= (1.0 - 0.58 * m_limbal) * (1.0 - 0.95 * m_pupil)
        out[:, :, 1] *= (1.0 - 0.56 * m_limbal) * (1.0 - 0.95 * m_pupil)
        out[:, :, 2] *= (1.0 - 0.52 * m_limbal) * (1.0 - 0.95 * m_pupil)

        # Realistic warm outer sclera + PRONOUNCED upper-eyelid ambient shadow across top sclera & upper iris!
        outer_sclera = np.clip((rr - 136.0) / 68.0, 0.0, 1.0) * m_sclera
        # In high-poly eye UV, upper eyeball maps toward (-dy) / (+dx - dy) direction
        upper_lid = np.clip((-dy - 22.0) / 110.0, 0.0, 1.0) * np.clip((235.0 - rr) / 65.0, 0.0, 1.0)
        out[:, :, 0] *= (1.0 - 0.04 * outer_sclera - 0.24 * upper_lid)
        out[:, :, 1] *= (1.0 - 0.09 * outer_sclera - 0.28 * upper_lid)
        out[:, :, 2] *= (1.0 - 0.11 * outer_sclera - 0.26 * upper_lid)

    return np.clip(out, 0.0, 1.0)


def bake_harlan_outfit_maps(zf, outfit_obj, coat_comp, shirt_comp, pants_comp, old_to_new, cycles_ao_1k, cycles_nrm_1k):
    """
    2048^2 Tailored TIST Lab Coat + Chambray Button-Down Shirt + Dark Charcoal Chinos PBR,
    combining Cycles Ray-Traced AO + Cycles High-to-Low Sculpted Fold Normals + Micro Fabric Weave!
    """
    size = 2048
    ao_mh = load_zip_image_rgba(zf, "clothes/male_casualsuit05/male_casualsuit05_ao.png", (size, size))[:, :, 0]
    nrm_mh = load_zip_image_rgba(zf, "clothes/male_casualsuit05/male_casualsuit05_normal.png", (1024, 1024))[:, :, :3]

    # Bake exact 3-channel component mask via Cycles EMIT on vertex colors (zero raster bleed!)
    mesh = outfit_obj.data
    vcol = mesh.color_attributes.new(name="CompMask", type="BYTE_COLOR", domain="CORNER")
    coat_new = {old_to_new[v] for v in coat_comp if v in old_to_new}
    shirt_new = {old_to_new[v] for v in shirt_comp if v in old_to_new}
    pants_new = {old_to_new[v] for v in pants_comp if v in old_to_new}
    for poly in mesh.polygons:
        v0 = poly.vertices[0]
        if v0 in shirt_new:
            col = (0.0, 1.0, 0.0, 1.0)
        elif v0 in pants_new:
            col = (0.0, 0.0, 1.0, 1.0)
        else:
            col = (1.0, 0.0, 0.0, 1.0)
        for li in poly.loop_indices:
            vcol.data[li].color = col

    configure_cycles_baking(samples=1)
    all_objs = list(bpy.data.objects)
    vis_b = {o: o.hide_render for o in all_objs}
    for o in all_objs:
        if o.type == "MESH":
            o.hide_render = (o != outfit_obj)
    orig_mats = list(outfit_obj.data.materials)
    m_img = bpy.data.images.new("tmp_comp_mask", width=1024, height=1024, alpha=False)
    m_img.colorspace_settings.name = "Non-Color"
    m_mat = bpy.data.materials.new("tmp_comp_mat")
    m_mat.use_nodes = True
    nt = m_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "CompMask"
    nt.links.new(attr.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = m_img
    nt.nodes.active = tex
    outfit_obj.data.materials.clear()
    outfit_obj.data.materials.append(m_mat)
    bpy.ops.object.select_all(action="DESELECT")
    outfit_obj.select_set(True)
    bpy.context.view_layer.objects.active = outfit_obj
    bpy.context.scene.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="EMIT")
    mask_1k = read_blender_image_top_down(m_img)[:, :, :3]
    bpy.data.images.remove(m_img)
    outfit_obj.data.materials.clear()
    for m in orig_mats:
        outfit_obj.data.materials.append(m)
    bpy.data.materials.remove(m_mat)
    mesh.color_attributes.remove(vcol)
    for o, hr in vis_b.items():
        o.hide_render = hr

    mask_2k = resize_bilinear(mask_1k, size, size)
    msum = np.maximum(mask_2k[:, :, 0] + mask_2k[:, :, 1] + mask_2k[:, :, 2], 1e-4)
    m_coat = mask_2k[:, :, 0] / msum
    m_shirt = mask_2k[:, :, 1] / msum
    m_pants = mask_2k[:, :, 2] / msum

    # Combine upstream MakeHuman seam AO + TRUE Cycles Ray-Traced Contact AO!
    cy_ao_2k = resize_bilinear(cycles_ao_1k, size, size)
    comb_ao = np.clip(ao_mh * 0.45 + cy_ao_2k * 0.55, 0.18, 1.0)

    rng = np.random.default_rng(6130)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    weave_twill = 0.5 * np.sin((xx + yy) * 0.95) + 0.5 * np.sin((xx - yy) * 0.35)
    weave_oxford = 0.5 * np.sin(xx * 1.15) + 0.5 * np.sin(yy * 1.15)
    macro_var = smooth_noise_2d(rng, size, 32)

    # 1. Crisp tailored off-white cotton-twill TIST Lab Coat (rich fold/lapel shadow contrast under bright Earth bay!)
    coat_shade = np.clip(0.50 + 0.50 * comb_ao, 0.38, 1.0)
    coat_r = (0.79 + 0.016 * macro_var + 0.010 * weave_twill) * coat_shade
    coat_g = (0.78 + 0.016 * macro_var + 0.010 * weave_twill) * coat_shade
    coat_b = (0.75 + 0.014 * macro_var + 0.009 * weave_twill) * coat_shade

    # 2. Rich faded chambray-blue button-down work shirt (with deep lapel cast shadow from Cycles AO!)
    shirt_shade = np.clip(0.45 + 0.55 * comb_ao, 0.32, 1.0)
    shirt_r = (0.24 + 0.018 * macro_var + 0.014 * weave_oxford) * shirt_shade
    shirt_g = (0.37 + 0.018 * macro_var + 0.015 * weave_oxford) * shirt_shade
    shirt_b = (0.50 + 0.020 * macro_var + 0.017 * weave_oxford) * shirt_shade

    # 3. Dark charcoal-slate work chinos with knee/thigh fold depth
    pants_shade = np.clip(0.44 + 0.56 * comb_ao, 0.30, 1.0)
    pants_r = (0.17 + 0.014 * macro_var + 0.009 * weave_twill) * pants_shade
    pants_g = (0.19 + 0.014 * macro_var + 0.009 * weave_twill) * pants_shade
    pants_b = (0.22 + 0.016 * macro_var + 0.010 * weave_twill) * pants_shade

    alb = np.stack([
        coat_r * m_coat + shirt_r * m_shirt + pants_r * m_pants,
        coat_g * m_coat + shirt_g * m_shirt + pants_g * m_pants,
        coat_b * m_coat + shirt_b * m_shirt + pants_b * m_pants,
    ], axis=-1)

    # Combine upstream cloth detail normal + Cycles sculpted drape normal + micro fabric weave!
    ns = 1024
    yy1, xx1 = np.mgrid[0:ns, 0:ns].astype(np.float32)
    h_weave = 0.24 * np.sin((xx1 + yy1) * 1.15) + 0.18 * np.sin(xx1 * 1.4) * np.sin(yy1 * 1.4)
    weave_nrm = height_to_normal_01(h_weave, strength=0.72)
    nrm_comb = blend_normals_udn_01(nrm_mh, cycles_nrm_1k, detail_weight=0.75)
    nrm_final = blend_normals_udn_01(nrm_comb, weave_nrm, detail_weight=0.38)

    rough_2k = np.clip(0.86 * m_coat + 0.84 * m_shirt + 0.90 * m_pants + 0.02 * macro_var, 0.78, 0.95)
    rough_1k = resize_bilinear(rough_2k, ns, ns)
    ao_1k_final = np.clip(resize_bilinear(comb_ao, ns, ns), 0.25, 1.0)
    orm_1k = np.stack([ao_1k_final, rough_1k, np.zeros_like(ao_1k_final)], axis=-1)
    return np.clip(alb, 0.0, 1.0), nrm_final, orm_1k


def bake_harlan_shoes_maps(zf, shoes_obj, sock_comp, old_to_new, cycles_ao_1k):
    """1024^2 Detailed Weathered Chestnut Leather Shoes + Stitching + Dark Charcoal Socks."""
    size = 1024
    diff = load_zip_image_rgba(zf, "clothes/shoes01/shoes01_diffuse.png", (size, size))[:, :, :3]
    nrm = load_zip_image_rgba(zf, "clothes/shoes01/shoes01_normal.png", (size, size))[:, :, :3]

    # Classify sock UV pixels (top-right patch of shoes01 UV is sock!)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    m_sock = ((xx > size * 0.89) & (yy < size * 0.28)).astype(np.float32)
    m_sock = box_blur_2d(m_sock, 2, passes=1)
    # Rubber sole occupies upper-left UV region (yy < 0.34, xx < 0.88)
    m_sole = ((yy < size * 0.34) & (xx < size * 0.88)).astype(np.float32)

    ao_s = np.clip(0.55 + 0.45 * cycles_ao_1k, 0.42, 1.0)
    leather = np.clip(diff * np.array([0.74, 0.66, 0.58])[None, None, :] * ao_s[:, :, None], 0.0, 1.0)
    sole_col = np.clip(diff * np.array([0.36, 0.32, 0.28])[None, None, :] * ao_s[:, :, None], 0.0, 1.0)
    sock_col = np.array([0.15, 0.17, 0.20], dtype=np.float32)[None, None, :] * ao_s[:, :, None]

    alb = leather * (1.0 - m_sole[:, :, None]) + sole_col * m_sole[:, :, None]
    alb = alb * (1.0 - m_sock[:, :, None]) + sock_col * m_sock[:, :, None]

    # Fine leather grain micro-normal + distinct matte sole vs polished leather upper roughness!
    rng = np.random.default_rng(6140)
    grain = smooth_noise_2d(rng, size, 256)
    nrm_final = blend_normals_udn_01(nrm, height_to_normal_01(grain, strength=0.55), detail_weight=0.35)
    rough = np.clip(0.52 * (1.0 - m_sole) + 0.88 * m_sole + 0.04 * grain, 0.42, 0.94)
    rough = rough * (1.0 - m_sock) + 0.90 * m_sock
    orm = np.stack([np.clip(0.35 + 0.65 * cycles_ao_1k, 0.30, 1.0), rough, np.zeros_like(rough)], axis=-1)
    return np.clip(alb, 0.0, 1.0), nrm_final, orm


# ---------------------------------------------------------------------------
# Skeleton Forward Kinematics & Contrapposto Animation Authoring
# ---------------------------------------------------------------------------
class SkeletonFK:
    def __init__(self, bone_order, bone_parents, bone_pos, body_verts, shoe_verts, shoe_weights):
        self.bone_order = bone_order
        self.bone_parents = bone_parents
        self.bone_pos = bone_pos
        self.bone_local_t = {b: (bone_pos[b] - bone_pos[bone_parents[b]]) if bone_parents[b] else bone_pos[b].copy() for b in bone_order}
        self.sole_samples = {"foot_l": [], "ball_l": [], "foot_r": [], "ball_r": []}
        self.head_center_local = np.array([0.0, 0.068, -0.015], dtype=np.float64)
        self.head_radii = np.array([0.094, 0.128, 0.122], dtype=np.float64)
        self.chest_center_local = np.array([0.0, 0.02, -0.01], dtype=np.float64)
        self.chest_radii = np.array([0.168, 0.155, 0.135], dtype=np.float64)

        y_thresh = float(np.min(shoe_verts[:, 1])) + 0.022
        for vi in range(len(shoe_verts)):
            if shoe_verts[vi, 1] > y_thresh:
                continue
            dom_b = shoe_weights[vi][0][0]
            if dom_b in self.sole_samples:
                self.sole_samples[dom_b].append(shoe_verts[vi] - bone_pos[dom_b])
        for bn in list(self.sole_samples.keys()):
            pts = np.array(self.sole_samples[bn], dtype=np.float64) if self.sole_samples[bn] else np.zeros((0, 3))
            if len(pts) > 20:
                z_edges = np.linspace(pts[:, 2].min(), pts[:, 2].max() + 1e-6, 10)
                kept = [pts[(pts[:, 2] >= z_edges[zi]) & (pts[:, 2] <= z_edges[zi + 1])][np.argmin(pts[(pts[:, 2] >= z_edges[zi]) & (pts[:, 2] <= z_edges[zi + 1])][:, 1])]
                        for zi in range(len(z_edges) - 1) if np.any((pts[:, 2] >= z_edges[zi]) & (pts[:, 2] <= z_edges[zi + 1]))]
                pts = np.array(kept, dtype=np.float64)
            self.sole_samples[bn] = pts

    def eval_global(self, rots, pelvis_delta=None):
        out = {}
        for b in self.bone_order:
            p = self.bone_parents[b]
            lt = self.bone_local_t[b].copy()
            if b == "pelvis" and pelvis_delta is not None:
                lt = lt + pelvis_delta
            lq = rots.get(b, quat_identity())
            if not p:
                out[b] = (lt, lq)
            else:
                pp, pq = out[p]
                out[b] = (pp + quat_rotate_vec(pq, lt), quat_mul(pq, lq))
        return out

    def min_sole_y(self, rots, pelvis_delta, sides=("l", "r")):
        g = self.eval_global(rots, pelvis_delta)
        lowest = 1e9
        for side in sides:
            for bn in (f"foot_{side}", f"ball_{side}"):
                pts = self.sole_samples.get(bn)
                bp, bq = g[bn]
                if pts is not None and len(pts) > 0:
                    for p_loc in pts:
                        lowest = min(lowest, bp[1] + quat_rotate_vec(bq, p_loc)[1])
                else:
                    lowest = min(lowest, bp[1] - 0.075)
        return float(lowest)

    def ground_pelvis_y(self, rots, pelvis_xz=(0.0, 0.0), sides=("l", "r")):
        lowest = self.min_sole_y(rots, np.array([pelvis_xz[0], 0.0, pelvis_xz[1]], dtype=np.float64), sides=sides)
        return np.array([pelvis_xz[0], -lowest, pelvis_xz[1]], dtype=np.float64)

    def level_foot_to_floor(self, rots, side, extra_pitch_deg=0.0):
        g = self.eval_global(rots, np.zeros(3))
        _, q_calf = g[f"calf_{side}"]
        fwd = quat_rotate_vec(q_calf, np.array([0.0, 0.0, -1.0]))
        yaw_rad = math.atan2(-fwd[0], -fwd[2])
        q_target = quat_mul(quat_from_euler_xyz(0.0, math.degrees(yaw_rad), 0.0), quat_from_euler_xyz(extra_pitch_deg, 0.0, 0.0))
        rots[f"foot_{side}"] = quat_mul(quat_conj(q_calf), q_target)

    def solve_arm_ik(self, rots, pelvis_delta, side, target_world, pole_dir, hand_extra_euler=(0.0, 0.0, 0.0)):
        g = self.eval_global(rots, pelvis_delta)
        _, q_clav = g[f"clavicle_{side}"]
        p_sh, _ = g[f"upperarm_{side}"]
        v_u_rest, v_l_rest = self.bone_local_t[f"lowerarm_{side}"], self.bone_local_t[f"hand_{side}"]
        lu, ll = float(np.linalg.norm(v_u_rest)), float(np.linalg.norm(v_l_rest))
        d_vec = np.asarray(target_world, dtype=np.float64) - p_sh
        dist = max(abs(lu - ll) + 0.04, min((lu + ll) * 0.992, float(np.linalg.norm(d_vec))))
        d_hat = d_vec / max(float(np.linalg.norm(d_vec)), 1e-8)
        ang_a = math.acos(max(-1.0, min(1.0, (lu * lu + dist * dist - ll * ll) / (2.0 * lu * dist))))
        pole = np.asarray(pole_dir, dtype=np.float64)
        pole = pole - np.dot(pole, d_hat) * d_hat
        pole /= max(float(np.linalg.norm(pole)), 1e-8)
        p_el = p_sh + (d_hat * math.cos(ang_a) + pole * math.sin(ang_a)) * lu
        p_wr = p_sh + d_hat * dist
        u_dir = (p_el - p_sh) / max(float(np.linalg.norm(p_el - p_sh)), 1e-8)
        l_dir = (p_wr - p_el) / max(float(np.linalg.norm(p_wr - p_el)), 1e-8)

        q_u_glob = quat_mul(quat_from_two_vectors(quat_rotate_vec(q_clav, v_u_rest / lu), u_dir), q_clav)
        rest_tw = quat_rotate_vec(q_u_glob, np.array([0.0, 0.0, 1.0]))
        rest_tw -= np.dot(rest_tw, u_dir) * u_dir
        pole_p = pole - np.dot(pole, u_dir) * u_dir
        if np.linalg.norm(rest_tw) > 1e-5 and np.linalg.norm(pole_p) > 1e-5:
            rest_tw /= np.linalg.norm(rest_tw)
            pole_p /= np.linalg.norm(pole_p)
            tw = math.atan2(float(np.dot(np.cross(rest_tw, pole_p), u_dir)), float(np.clip(np.dot(rest_tw, pole_p), -1.0, 1.0))) * 0.55
            q_u_glob = quat_mul(quat_from_axis_angle(u_dir, tw), q_u_glob)
        rots[f"upperarm_{side}"] = quat_mul(quat_conj(q_clav), q_u_glob)
        q_l_glob = quat_mul(quat_from_two_vectors(quat_rotate_vec(q_u_glob, v_l_rest / ll), l_dir), q_u_glob)
        rots[f"lowerarm_{side}"] = quat_mul(quat_conj(q_u_glob), q_l_glob)
        rots[f"hand_{side}"] = quat_from_euler_xyz(*hand_extra_euler) if any(abs(a) > 1e-4 for a in hand_extra_euler) else quat_identity()


def author_contrapposto_animations(fk, arm_obj, body_obj, lashes_obj):
    """
    Author 4 lifelike Blender NLA Actions with real contrapposto asymmetry & exact 0.0 mm sole grounding:
      - idle_standing   (4.8 s loop): contrapposto weight shift, right foot turned out ~12 deg, relaxed right arm, left hand gripping TIST mug
      - explain_gesture (3.8 s loop): warm open-palm professorial explaining gesture
      - nod_approve     (1.6 s one-shot): encouraging double-nod + posture lift + warm smile
      - walk            (1.16 s loop): natural grounded human walk gait
    """
    fps = 24
    bpy.context.scene.render.fps = fps

    # Asymmetric contrapposto standing base (weight on left leg, right hip dropped slightly, right foot angled out ~12 deg!)
    base = {
        "pelvis": (0.0, -5.0, 3.2),
        "spine_01": (0.8, 2.2, -2.0),
        "spine_02": (-1.4, 1.6, -1.2),
        "spine_03": (1.2, 1.2, -0.4),
        "neck_01": (0.0, 0.0, 0.4),
        "head": (-1.2, 0.0, 1.2),
        "clavicle_l": (0.0, 0.0, 6.2),
        "clavicle_r": (0.0, 0.0, -4.2),
        "upperarm_l": (4.0, 22.0, 39.5),
        "upperarm_r": (6.5, -18.0, -43.0),
        "lowerarm_l": (12.0, 18.0, 4.0),
        "lowerarm_r": (17.0, -14.0, -4.0),
        "hand_l": (0.0, 6.0, -4.0),
        "hand_r": (0.0, -6.0, 4.0),
        # Contrapposto legs: left leg planted straighter carrying weight; right leg relaxed & angled outward ~12 deg!
        "thigh_l": (1.5, 3.0, 4.8),
        "thigh_r": (6.0, -12.5, -2.4),
        "calf_l": (-2.0, 0.0, -3.2),
        "calf_r": (-8.5, 0.0, 1.6),
        "foot_l": (0.0, 0.0, 0.0),
        "foot_r": (0.0, 0.0, 0.0),
        "ball_l": (0.0, 0.0, 0.0),
        "ball_r": (0.0, 0.0, 0.0),
    }

    def merge_q(overrides):
        p = dict(base)
        p.update(overrides)
        return {b: quat_from_euler_xyz(*ang) for b, ang in p.items()}

    def finalize_feet(qm, pelvis_xz=(-0.018, 0.0)):
        fk.level_foot_to_floor(qm, "l", 0.0)
        fk.level_foot_to_floor(qm, "r", 0.0)
        return fk.ground_pelvis_y(qm, pelvis_xz=pelvis_xz, sides=("l", "r"))

    def pose_mug_left_arm(qm, p_delta, breath, sway):
        g = fk.eval_global(qm, p_delta)
        sp = g["spine_02"][0]
        mug_tgt = sp + np.array([-0.192 + 0.005 * sway, -0.042 + 0.007 * breath, -0.252], dtype=np.float64)
        pole_l = np.array([-0.74, -0.54, 0.40], dtype=np.float64)
        fk.solve_arm_ik(qm, p_delta, "l", mug_tgt, pole_l, hand_extra_euler=(8.0, 26.0, -12.0))
        # Natural snug wrap around coffee mug handle/body with proper thumb opposition
        set_finger_curl(qm, "l", curl=0.76, spread=0.0, thumb_oppose=0.68)

    def pose_idle(t, u):
        w = 2.0 * math.pi * u
        breath = math.sin(w)
        sway = math.sin(w * 0.5 + 0.35)
        micro = math.sin(w * 2.0 - 0.5)
        qm = merge_q({
            "pelvis": (0.0, -5.0 + 1.2 * sway, 3.2 + 0.9 * sway),
            "spine_01": (0.8 + 0.4 * breath, 2.2 - 0.8 * sway, -2.0 - 0.6 * sway),
            "spine_02": (-1.4 + 1.4 * breath, 1.6 - 0.4 * sway, -1.2),
            "spine_03": (1.2 + 1.2 * breath, 1.2, -0.4),
            "neck_01": (-0.5 * breath, 1.5 * sway, 0.4),
            "head": (-1.2 + 0.6 * micro, 2.4 * sway, 1.2 + 0.8 * sway),
            "clavicle_l": (0.0, 0.0, 6.2 - 1.1 * breath),
            "clavicle_r": (0.0, 0.0, -4.2 + 1.2 * breath),
            "upperarm_r": (6.5 - 0.7 * breath, -18.0, -43.0 + 0.6 * sway),
            "lowerarm_r": (17.0 + 1.1 * breath, -14.0, -4.0),
            "thigh_l": (1.5, 3.0, 4.8 - 0.6 * sway),
            "thigh_r": (6.0, -12.5, -2.4 - 0.5 * sway),
        })
        set_finger_curl(qm, "r", curl=0.40, spread=0.0, thumb_oppose=0.36)
        p_delta = finalize_feet(qm, pelvis_xz=(-0.018 + 0.005 * sway, 0.0))
        pose_mug_left_arm(qm, p_delta, breath, sway)
        return qm, p_delta, 0.0, 0.14

    def pose_explain(t, u):
        w = 2.0 * math.pi * u
        breath = math.sin(w)
        b1 = math.sin(w)
        b2 = math.sin(w * 2.0 - 0.4)
        qm = merge_q({
            "pelvis": (0.0, -4.0 + 1.5 * b1, 2.8 + 0.7 * b1),
            "spine_01": (1.2 + 0.4 * breath, 2.0 - 0.9 * b1, -1.6),
            "spine_02": (-2.4 + 1.2 * breath, 2.2 + 1.2 * b1, -1.0),
            "spine_03": (1.8 + 1.0 * breath, 1.6 + 1.5 * b1, 0.4 * b1),
            "neck_01": (-0.8 + 1.2 * b2, -1.5 * b1, 0.2),
            "head": (-1.5 + 2.2 * b2, -2.0 * b1, 1.8 * b1),
            "clavicle_l": (0.0, 0.0, 5.8 - 0.8 * breath),
            "clavicle_r": (1.5, -3.0, -6.5 + 2.2 * b1),
        })
        p_delta = finalize_feet(qm, pelvis_xz=(-0.016, 0.0))
        pose_mug_left_arm(qm, p_delta, breath, b1)
        g = fk.eval_global(qm, p_delta)
        sp3 = g["spine_03"][0]
        r_tgt = sp3 + np.array([0.24 + 0.062 * b1, -0.055 + 0.052 * (0.5 + 0.5 * b2), -0.34 - 0.042 * (0.5 + 0.5 * b1)], dtype=np.float64)
        fk.solve_arm_ik(qm, p_delta, "r", r_tgt, np.array([0.74, -0.58, 0.35]), hand_extra_euler=(-18.0 + 8.0 * b2, -30.0 + 10.0 * b1, 34.0))
        set_finger_curl(qm, "r", curl=0.22 + 0.08 * (0.5 - 0.5 * b2), spread=0.14, thumb_oppose=0.28)
        return qm, p_delta, 0.0, 0.34

    def pose_nod(t, u):
        env = max(0.0, math.sin(math.pi * u)) ** 0.85
        nod = -14.5 * (math.exp(-((u - 0.28) / 0.11) ** 2) + 0.72 * math.exp(-((u - 0.64) / 0.12) ** 2))
        qm = merge_q({
            "pelvis": (0.0, -4.6, 3.0),
            "spine_01": (0.8 + 0.5 * env, 2.0, -1.8),
            "spine_02": (-1.4 + 2.2 * env, 1.4, -1.0),
            "spine_03": (1.2 + 1.8 * env, 1.0, -0.3),
            "neck_01": (nod * 0.38, 0.0, 0.3),
            "head": (-0.6 + nod * 0.62, 1.4 * env, 1.4 + 0.8 * env),
            "clavicle_l": (0.0, 0.0, 6.0 - 1.2 * env),
            "clavicle_r": (0.0, 0.0, -4.5 + 1.5 * env),
        })
        p_delta = finalize_feet(qm, pelvis_xz=(-0.017, 0.0))
        pose_mug_left_arm(qm, p_delta, env, 0.0)
        g = fk.eval_global(qm, p_delta)
        sp2 = g["spine_02"][0]
        r_tgt = (sp2 + np.array([0.26, -0.22, -0.10])) * (1.0 - env) + (sp2 + np.array([0.25, -0.02, -0.28])) * env
        fk.solve_arm_ik(qm, p_delta, "r", r_tgt, np.array([0.76, -0.52, 0.35]), hand_extra_euler=(-10.0 * env, -22.0 * env, 18.0 * env))
        set_finger_curl(qm, "r", curl=0.34 - 0.10 * env, spread=0.10 * env, thumb_oppose=0.30)
        return qm, p_delta, 0.0, 0.14 + 0.44 * env

    def pose_walk(t, u):
        w = 2.0 * math.pi * u
        sl, cl = math.sin(w), math.cos(w)
        sr, cr = math.sin(w + math.pi), math.cos(w + math.pi)
        th_l, th_r = 21.0 * sl + 2.0, 21.0 * sr + 2.0
        kn_l = -4.0 - 38.0 * max(0.0, cl) ** 1.3 - 8.0 * max(0.0, sl)
        kn_r = -4.0 - 38.0 * max(0.0, cr) ** 1.3 - 8.0 * max(0.0, sr)
        ft_l = -10.0 * max(0.0, sl) + 12.0 * max(0.0, -sl)
        ft_r = -10.0 * max(0.0, sr) + 12.0 * max(0.0, -sr)
        pyaw, proll = 5.5 * sl, 2.8 * cl
        qm = merge_q({
            "pelvis": (-2.0, pyaw, proll),
            "spine_01": (1.0, -pyaw * 0.45, -proll * 0.45),
            "spine_02": (-1.5, -pyaw * 0.45, -proll * 0.35),
            "spine_03": (1.5, -pyaw * 0.35, -proll * 0.25),
            "neck_01": (0.0, -pyaw * 0.15, 0.0),
            "head": (-1.0, 0.0, -proll * 0.15),
            "clavicle_l": (0.0, 0.0, 4.5),
            "clavicle_r": (0.0, 0.0, -4.5),
            "upperarm_l": (16.0 * sr + 2.0, 22.0, 40.5),
            "upperarm_r": (16.0 * sl + 2.0, -22.0, -40.5),
            "lowerarm_l": (10.0 + 14.0 * max(0.0, sr), 16.0, 4.0),
            "lowerarm_r": (10.0 + 14.0 * max(0.0, sl), -16.0, -4.0),
            "thigh_l": (th_l, 1.0, 3.0),
            "thigh_r": (th_r, -1.0, -3.0),
            "calf_l": (kn_l, 0.0, -2.0),
            "calf_r": (kn_r, 0.0, 2.0),
        })
        set_finger_curl(qm, "l", curl=0.32, spread=0.0, thumb_oppose=0.30)
        set_finger_curl(qm, "r", curl=0.32, spread=0.0, thumb_oppose=0.30)
        fk.level_foot_to_floor(qm, "l", ft_l)
        fk.level_foot_to_floor(qm, "r", ft_r)
        p_delta = fk.ground_pelvis_y(qm, pelvis_xz=(0.016 * cl, 0.0), sides=("l", "r"))
        return qm, p_delta, 0.0, 0.08

    arm_obj.animation_data_create()
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"

    clips = [
        ("idle_standing", 4.80, pose_idle, True),
        ("explain_gesture", 3.80, pose_explain, True),
        ("nod_approve", 1.60, pose_nod, False),
        ("walk", 1.16, pose_walk, True),
    ]

    for cname, dur, pfn, is_loop in clips:
        n_frames = max(2, int(round(dur * fps)))
        act = bpy.data.actions.new(cname)
        arm_obj.animation_data.action = act
        prev_q = {}
        min_sy, max_sy = 1e9, -1e9
        for fi in range(n_frames + 1):
            u = 0.0 if (is_loop and fi == n_frames) else (fi / float(n_frames))
            qm, p_delta, _eye_c, _smile_w = pfn(u * dur, u)
            sy = fk.min_sole_y(qm, p_delta)
            min_sy, max_sy = min(min_sy, sy), max(max_sy, sy)
            fr = fi + 1

            # Pelvis translation (bone local X=right, Y=up, Z=back == Godot delta directly!)
            pb_p = arm_obj.pose.bones["pelvis"]
            pb_p.location = (float(p_delta[0]), float(p_delta[1]), float(p_delta[2]))
            pb_p.keyframe_insert("location", frame=fr)

            for b in fk.bone_order:
                q = qm.get(b, quat_identity())
                if b in prev_q and float(np.dot(prev_q[b], q)) < 0.0:
                    q = -q
                prev_q[b] = q.copy()
                pb = arm_obj.pose.bones[b]
                # Blender quaternion is (w, x, y, z); bone local axes match glTF/Godot axes 1:1!
                pb.rotation_quaternion = (float(q[3]), float(q[0]), float(q[1]), float(q[2]))
                pb.keyframe_insert("rotation_quaternion", frame=fr)

        trk = arm_obj.animation_data.nla_tracks.new()
        trk.name = cname
        trk.strips.new(cname, 1, act)
        print(f"  [Anim Audit] {cname:16s} ({dur:.2f}s, {n_frames+1:3d}f): sole_y=[{min_sy*1000:+.1f},{max_sy*1000:+.1f}]mm")

    arm_obj.animation_data.action = None
    # Reset pose to rest for clean inspection
    for pb in arm_obj.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)


def build_game_engine_rig(morphed_g, vgroups, expand_vg, min_y_dm, attachment_offsets=None):
    """Return anatomical FK pivots. Compensate any attachment offsets when keying."""
    # 2. Build 53-bone game_engine Armature (identity rest orientation in glTF!)
    with open(os.path.join(MPFB_DATA, "rigs", "standard", "rig.game_engine.json"), encoding="utf-8") as f:
        rig_def = json.load(f)
    with open(os.path.join(MPFB_DATA, "rigs", "standard", "weights.game_engine.json"), encoding="utf-8") as f:
        weights_def = json.load(f)["weights"]

    bone_parents = {b: info.get("parent", "") for b, info in rig_def.items()}
    bone_order = []
    remaining = set(rig_def.keys())
    while remaining:
        for b in sorted(remaining):
            p = bone_parents[b]
            if not p or p in bone_order:
                bone_order.append(b)
                remaining.remove(b)

    bone_pos_g = {}
    for b in bone_order:
        hd = rig_def[b]["head"]
        strat = hd.get("strategy", "CUBE")
        if b == "Root":
            bone_pos_g[b] = np.array([0.0, 0.0, 0.0], dtype=np.float64)
        elif strat == "CUBE" and hd.get("cube_name") in vgroups:
            bone_pos_g[b] = np.mean(morphed_g[expand_vg(hd["cube_name"])], axis=0)
        elif strat == "MEAN" and "vertex_indices" in hd:
            bone_pos_g[b] = np.mean(morphed_g[hd["vertex_indices"]], axis=0)
        else:
            dp = hd["default_position"]
            bone_pos_g[b] = np.array([-dp[0], dp[2] - min_y_dm * 0.1, dp[1]], dtype=np.float64)

    base_weight_lists = [[] for _ in range(len(morphed_g))]
    for b, entries in weights_def.items():
        if b not in bone_pos_g:
            continue
        for vi, w in entries:
            if 0 <= vi < len(base_weight_lists) and w > 1e-6:
                base_weight_lists[vi].append((b, float(w)))
    for vi in range(len(base_weight_lists)):
        top = sorted(base_weight_lists[vi], key=lambda kv: -kv[1])[:4]
        s = sum(w for _, w in top)
        base_weight_lists[vi] = [(b, w / s) for b, w in top] if s > 1e-8 else [("pelvis", 1.0)]

    arm_data = bpy.data.armatures.new("HumanSkeleton")
    arm_obj = bpy.data.objects.new("HarlanReevesModel", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb_map = {}
    for b in bone_order:
        eb = arm_data.edit_bones.new(b)
        offset = (attachment_offsets or {}).get(b, 0.)
        hb = godot_to_blender(bone_pos_g[b] + offset)
        eb.head = tuple(hb)
        eb.tail = (float(hb[0]), float(hb[1]), float(hb[2]) + 0.05)
        eb.roll = 0.0
        eb_map[b] = eb
    for b in bone_order:
        p = bone_parents[b]
        if p:
            eb_map[b].parent = eb_map[p]
            eb_map[b].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")

    return arm_obj, bone_order, bone_parents, bone_pos_g, base_weight_lists


# ---------------------------------------------------------------------------
# Main Preset Builder: Dr. Harlan Reeves (Blender 5.3.1 AAA Upgrade)
# ---------------------------------------------------------------------------
def build_harlan_reeves_blender():
    t_start = time.time()
    if not os.path.isdir(MPFB_DATA) or not os.path.isfile(ASSETS_ZIP):
        raise FileNotFoundError(f"Missing CC0 MakeHuman/MPFB2 cache under {TMP_CACHE}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    target_height_m = 1.79

    print("=== Blender 5.3.1 AAA Character Build: Dr. Harlan Reeves ===")
    with open(os.path.join(MPFB_DATA, "3dobjs", "base.obj"), encoding="utf-8") as f:
        base_verts_dm, base_uvs, base_faces = parse_obj(f.read())
    with open(os.path.join(MPFB_DATA, "mesh_metadata", "basemesh_vertex_groups.json"), encoding="utf-8") as f:
        vgroups = json.load(f)

    def expand_vg(name):
        out = []
        for lo, hi in vgroups[name]:
            out.extend(range(lo, hi + 1))
        return out

    body_vert_set = set(expand_vg("body"))

    # 1. Morph Dr. Harlan Reeves (61yo male CEA professor, 1.79 m)
    morphed_dm = base_verts_dm.copy()
    morph_recipe = [
        ("macrodetails/universal-male-young-averagemuscle-averageweight.target.gz", 0.34),
        ("macrodetails/universal-male-young-maxmuscle-averageweight.target.gz", 0.18),
        ("macrodetails/universal-male-old-averagemuscle-averageweight.target.gz", 0.36),
        ("macrodetails/universal-male-old-averagemuscle-maxweight.target.gz", 0.12),
        ("macrodetails/caucasian-male-young.target.gz", 0.52),
        ("macrodetails/caucasian-male-old.target.gz", 0.48),
        ("head/head-age-incr.target.gz", 0.24),
        ("head/head-rectangular.target.gz", 0.16),
        ("cheek/l-cheek-bones-incr.target.gz", 0.20),
        ("cheek/r-cheek-bones-incr.target.gz", 0.20),
        ("chin/chin-width-incr.target.gz", 0.14),
        ("chin/chin-prominent-incr.target.gz", 0.10),
        ("mouth/mouth-laugh-lines-in.target.gz", 0.30),
        ("mouth/mouth-angles-up.target.gz", 0.12),
        ("eyes/l-eye-height1-decr.target.gz", 0.09),
        ("eyes/r-eye-height1-decr.target.gz", 0.09),
        ("eyes/l-eye-bag-incr.target.gz", 0.12),
        ("eyes/r-eye-bag-incr.target.gz", 0.12),
        ("nose/nose-point-width-incr.target.gz", 0.10),
        ("torso/measure-shoulder-dist-incr.target.gz", 0.12),
    ]
    for rel, w in morph_recipe:
        apply_target(morphed_dm, load_target_gz(rel), w)

    eyes_closed_dm = np.zeros_like(morphed_dm)
    apply_target(eyes_closed_dm, load_target_gz("expression/units/caucasian/eye-left-closure.target.gz"), 1.0)
    apply_target(eyes_closed_dm, load_target_gz("expression/units/caucasian/eye-right-closure.target.gz"), 1.0)

    smile_warm_dm = np.zeros_like(morphed_dm)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/mouth-corner-puller.target.gz"), 0.52)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/mouth-upward-retraction.target.gz"), 0.22)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/eye-left-slit.target.gz"), 0.24)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/eye-right-slit.target.gz"), 0.24)

    zf = zipfile.ZipFile(ASSETS_ZIP)
    shoe_raw_v, shoe_uvs, shoe_faces = parse_obj(zf.read("clothes/shoes01/shoes01.obj").decode("utf-8", "ignore"))
    shoe_mhclo = parse_mhclo(zf.read("clothes/shoes01/shoes01.mhclo").decode("utf-8", "ignore"))
    shoe_fitted_dm, _ = fit_mhclo_verts(shoe_mhclo, morphed_dm)

    min_y_dm = float(np.min(shoe_fitted_dm[:, 1]))
    max_y_dm = float(np.max(morphed_dm[:13380, 1]))
    scale_to_m = 0.1 * (target_height_m / ((max_y_dm - min_y_dm) * 0.1))

    def dm_to_godot(pts_dm):
        out = np.empty_like(pts_dm)
        out[:, 0] = -pts_dm[:, 0] * scale_to_m
        out[:, 1] = (pts_dm[:, 1] - min_y_dm) * scale_to_m
        out[:, 2] = -pts_dm[:, 2] * scale_to_m
        return out

    def dm_delta_to_godot(d_dm):
        out = np.empty_like(d_dm)
        out[:, 0] = -d_dm[:, 0] * scale_to_m
        out[:, 1] = d_dm[:, 1] * scale_to_m
        out[:, 2] = -d_dm[:, 2] * scale_to_m
        return out

    morphed_g = dm_to_godot(morphed_dm)
    eyes_closed_g = dm_delta_to_godot(eyes_closed_dm)
    smile_warm_g = dm_delta_to_godot(smile_warm_dm)

    arm_obj, bone_order, bone_parents, bone_pos_g, base_weight_lists = build_game_engine_rig(
        morphed_g, vgroups, expand_vg, min_y_dm)

    l_eye_g = np.mean(morphed_g[expand_vg("joint-l-eye")], axis=0)
    r_eye_g = np.mean(morphed_g[expand_vg("joint-r-eye")], axis=0)
    eye_y_g = float(0.5 * (l_eye_g[1] + r_eye_g[1]))
    eye_z_g = float(0.5 * (l_eye_g[2] + r_eye_g[2]))
    print(f"Landmarks: height={target_height_m:.3f}m, eye_y={eye_y_g:.3f}m, bones={len(bone_order)}")

    # 3. Build Core Anatomical & Garment Meshes in Blender
    neck_keep_y = float(bone_pos_g["neck_01"][1]) - 0.095
    wrist_x_thresh = abs(float(bone_pos_g["hand_r"][0])) - 0.055
    wrist_y_max = float(bone_pos_g["hand_r"][1]) + 0.11

    def keep_visible_body(poly):
        for vi, _ in poly:
            v = morphed_g[vi]
            if v[1] >= neck_keep_y and abs(v[0]) < 0.155:
                return True
            if abs(v[0]) >= wrist_x_thresh and v[1] <= wrist_y_max:
                return True
        return False

    body_obj, _ = create_blender_mesh_obj(
        "Body", morphed_g, base_uvs, base_faces, base_weight_lists, arm_obj,
        morph_deltas_g=[eyes_closed_g, smile_warm_g], morph_names=["eyes_closed", "smile_warm"],
        allowed_verts=body_vert_set, face_keep_fn=keep_visible_body,
    )

    def build_mhclo_mesh(name, obj_zp, mhclo_zp, bind_bone=None, normal_push_m=0.0,
                         with_eyes_morph=False, face_filter=None, post_fit_fn=None):
        raw_v, uvs, faces = parse_obj(zf.read(obj_zp).decode("utf-8", "ignore"))
        if face_filter is not None:
            faces = [p for p in faces if face_filter(p, raw_v, uvs)]
        mhclo = parse_mhclo(zf.read(mhclo_zp).decode("utf-8", "ignore"))
        fitted_dm, morphs_dm = fit_mhclo_verts(mhclo, morphed_dm, [eyes_closed_dm] if with_eyes_morph else None)
        fitted_g = dm_to_godot(fitted_dm)
        morphs_g = [dm_delta_to_godot(m) for m in morphs_dm] if morphs_dm else None
        w_lists = [[(bind_bone, 1.0)] for _ in range(len(fitted_g))] if bind_bone else transfer_mhclo_weights(mhclo, base_weight_lists)
        if post_fit_fn is not None:
            fitted_g, w_lists = post_fit_fn(raw_v, fitted_g, faces, w_lists)
        obj, o2n = create_blender_mesh_obj(
            name, fitted_g, uvs, faces, w_lists, arm_obj,
            morph_deltas_g=morphs_g, morph_names=["eyes_closed"] if morphs_g else None,
            normal_push_m=normal_push_m,
        )
        return obj, fitted_g, uvs, faces, w_lists, o2n

    # High-poly inner eyeballs (note: Blender UV V is bottom-up, so bottom-right corner is u > 0.85, v < 0.15!)
    def keep_inner_eyeballs(poly, _rv, uvs):
        return not all(uvs[ti][0] > 0.85 and uvs[ti][1] < 0.15 for _, ti in poly)

    eyes_obj, *_ = build_mhclo_mesh("Eyes", "eyes/high-poly/high-poly.obj", "eyes/high-poly/high-poly.mhclo", bind_bone="head", face_filter=keep_inner_eyeballs)
    lashes_obj, *_ = build_mhclo_mesh("Eyelashes", "eyelashes/eyelashes01/eyelashes01.obj", "eyelashes/eyelashes01/eyelashes01.mhclo", bind_bone="head", normal_push_m=0.0006, with_eyes_morph=True)

    # Tailored lengthened TIST lab coat + chambray shirt + chinos
    outfit_comps = []

    def tailor_lab_coat(raw_v, fitted_g, faces, w_lists):
        comps = find_connected_components(len(raw_v), faces)
        outfit_comps.extend(comps)
        coat_body = comps[0]
        pelvis_y = float(bone_pos_g["pelvis"][1])
        waist_y = float(bone_pos_g["spine_01"][1]) + 0.04
        coat_pts = fitted_g[list(coat_body)]
        coat_min_y = float(np.min(coat_pts[:, 1]))
        cz_coat = float(np.median(coat_pts[:, 2]))

        out_g = fitted_g.copy()
        for vi in coat_body:
            vy = out_g[vi, 1]
            # Tailored slightly slimmer waist & crisp mid-thigh open coat drape!
            if vy < waist_y:
                frac = max(0.0, min(1.0, (waist_y - vy) / max(waist_y - coat_min_y, 1e-4)))
                s = frac ** 1.32
                out_g[vi, 1] -= 0.172 * s
                dx, dz = out_g[vi, 0], out_g[vi, 2] - cz_coat
                rad = math.sqrt(dx * dx + dz * dz)
                if rad > 0.02:
                    flare = 0.018 * s
                    out_g[vi, 0] += (dx / rad) * flare
                    out_g[vi, 2] += (dz / rad) * flare
                if out_g[vi, 1] < pelvis_y + 0.04:
                    t_hem = max(0.0, min(1.0, (pelvis_y + 0.04 - out_g[vi, 1]) / 0.25))
                    th_w = 0.65 * (t_hem ** 0.85)
                    lr = max(0.0, min(1.0, (out_g[vi, 0] + 0.035) / 0.070))
                    w_lists[vi] = [("pelvis", 1.0 - th_w), ("thigh_l", th_w * (1.0 - lr)), ("thigh_r", th_w * lr)]
        return out_g, w_lists

    outfit_obj, outfit_fitted_g, _, _, _, outfit_o2n = build_mhclo_mesh(
        "Outfit_LabCoat", "clothes/male_casualsuit05/male_casualsuit05.obj", "clothes/male_casualsuit05/male_casualsuit05.mhclo",
        normal_push_m=0.0046, post_fit_fn=tailor_lab_coat,
    )

    shoe_comps = []

    def cap_shoe_comps(raw_v, fitted_g, faces, w_lists):
        shoe_comps.extend(find_connected_components(len(raw_v), faces))
        return fitted_g, w_lists

    shoes_obj, shoes_fitted_g, _, _, shoes_w_lists, shoes_o2n = build_mhclo_mesh(
        "Outfit_Shoes", "clothes/shoes01/shoes01.obj", "clothes/shoes01/shoes01.mhclo",
        normal_push_m=0.0014, post_fit_fn=cap_shoe_comps,
    )

    # 4. Bake Multi-Strand 3D Hair Card Atlas & Build 3D Hair, 3D Beard, 3D Eyebrows, Spectacles, and Lab Accessories!
    print("Generating multi-strand salt-and-pepper hair card atlas & 3D hair/beard/eyebrow geometry...")
    hair_alb, hair_nrm, hair_orm = bake_hair_card_atlas(seed=6102)
    img_hair_a = create_packed_blender_image("harlan_haircards_albedo", hair_alb, is_data=False)
    img_hair_n = create_packed_blender_image("harlan_haircards_normal", hair_nrm, is_data=True)
    img_hair_o = create_packed_blender_image("harlan_haircards_orm", hair_orm, is_data=True)
    mat_haircards = make_pbr_material(
        "Mat_HairCards", albedo_img=img_hair_a, normal_img=img_hair_n, orm_img=img_hair_o,
        normal_strength=0.72, alpha_mode="CLIP", alpha_cutoff=0.28, double_sided=True, alpha_from_albedo=True,
    )

    hair_obj, hair_cards_obj = build_harlan_3d_hair_cards(zf, morphed_dm, morphed_g, dm_to_godot, eye_y_g, eye_z_g, arm_obj, mat_haircards)
    beard_obj, brow_obj = build_harlan_3d_beard_and_brows(zf, morphed_dm, morphed_g, dm_to_godot, base_uvs, base_faces, body_vert_set, eye_y_g, eye_z_g, arm_obj, mat_haircards)
    spec_frame_obj, spec_lens_obj = build_refined_spectacles(l_eye_g, r_eye_g, arm_obj)
    acc_obj = build_lab_accessories(outfit_fitted_g, outfit_comps[0], outfit_comps[2], bone_pos_g, arm_obj)

    # 5. Cycles Ray-Traced AO + High-to-Low Tangent-Space Normal Baking!
    print("Running Blender 5.3.1 Cycles ray-traced AO & High-to-Low sculpted normal bakes...")
    ao_occluders = [body_obj, hair_obj, hair_cards_obj, beard_obj, brow_obj, outfit_obj, shoes_obj, spec_frame_obj, acc_obj]
    body_ao_1k = bake_cycles_ao(body_obj, ao_occluders, size=1024, samples=48)
    outfit_ao_1k = bake_cycles_ao(outfit_obj, [body_obj, outfit_obj, shoes_obj, acc_obj], size=1024, samples=48)
    shoes_ao_1k = bake_cycles_ao(shoes_obj, [outfit_obj, shoes_obj], size=1024, samples=32)

    body_hi_nrm_1k = bake_cycles_high_to_low_normal(body_obj, make_harlan_face_sculpt_fn(eye_y_g, eye_z_g), size=1024, subsurf_levels=2, cage_extrusion=0.015)
    outfit_hi_nrm_1k = bake_cycles_high_to_low_normal(outfit_obj, make_harlan_outfit_sculpt_fn(bone_pos_g), size=1024, subsurf_levels=2, cage_extrusion=0.022)

    # 6. Composite Final 2K PBR Textures & Assign Clean Principled Materials
    print("Compositing final Cycles-baked 2K PBR textures...")
    skin_alb, skin_nrm, skin_orm = bake_harlan_skin_maps(zf, body_obj, body_ao_1k, body_hi_nrm_1k, eye_y_g, eye_z_g)
    eye_alb = bake_harlan_eye_map(zf)
    coat_alb, coat_nrm, coat_orm = bake_harlan_outfit_maps(
        zf, outfit_obj, outfit_comps[0] | outfit_comps[3], outfit_comps[2], outfit_comps[1], outfit_o2n, outfit_ao_1k, outfit_hi_nrm_1k,
    )
    shoes_alb, shoes_nrm, shoes_orm = bake_harlan_shoes_maps(
        zf, shoes_obj, (shoe_comps[2] | shoe_comps[3]) if len(shoe_comps) >= 4 else set(), shoes_o2n, shoes_ao_1k,
    )
    lash_arr = load_zip_image_rgba(zf, "eyelashes/eyelashes01/eyelashes01.png", (512, 512))
    lash_arr[:, :, 0] = 0.20
    lash_arr[:, :, 1] = 0.18
    lash_arr[:, :, 2] = 0.17
    lash_arr[:, :, 3] = np.clip(lash_arr[:, :, 3] * 0.72, 0.0, 1.0)

    body_obj.data.materials.append(make_pbr_material(
        "Mat_Skin",
        albedo_img=create_packed_blender_image("harlan_skin_albedo", skin_alb, is_data=False, jpeg_quality=93),
        normal_img=create_packed_blender_image("harlan_skin_normal", skin_nrm, is_data=True),
        orm_img=create_packed_blender_image("harlan_skin_orm", skin_orm, is_data=True),
        normal_strength=0.42,
    ))
    eyes_obj.data.materials.append(make_pbr_material(
        "Mat_Eyes",
        albedo_img=create_packed_blender_image("harlan_eye_albedo", eye_alb, is_data=False, jpeg_quality=95),
        roughness=0.03, metallic=0.0,
    ))
    lashes_obj.data.materials.append(make_pbr_material(
        "Mat_Eyelashes",
        albedo_img=create_packed_blender_image("harlan_lash_albedo", lash_arr, is_data=False),
        roughness=0.64, alpha_mode="BLEND", double_sided=True, alpha_from_albedo=True,
    ))
    outfit_obj.data.materials.append(make_pbr_material(
        "Mat_LabCoat",
        albedo_img=create_packed_blender_image("harlan_labcoat_albedo", coat_alb, is_data=False, jpeg_quality=93),
        normal_img=create_packed_blender_image("harlan_labcoat_normal", coat_nrm, is_data=True),
        orm_img=create_packed_blender_image("harlan_labcoat_orm", coat_orm, is_data=True),
        normal_strength=0.88, double_sided=True,
    ))
    shoes_obj.data.materials.append(make_pbr_material(
        "Mat_Shoes",
        albedo_img=create_packed_blender_image("harlan_shoes_albedo", shoes_alb, is_data=False, jpeg_quality=92),
        normal_img=create_packed_blender_image("harlan_shoes_normal", shoes_nrm, is_data=True),
        orm_img=create_packed_blender_image("harlan_shoes_orm", shoes_orm, is_data=True),
        normal_strength=0.72,
    ))

    # 7. Author Contrapposto Standing, Explaining Gesture, Nod Approve & Walk NLA Actions
    print("Authoring contrapposto standing, explain_gesture, nod_approve & walk animations...")
    fk = SkeletonFK(bone_order, bone_parents, bone_pos_g, morphed_g, shoes_fitted_g, shoes_w_lists)
    author_contrapposto_animations(fk, arm_obj, body_obj, lashes_obj)

    # Print exact triangle budget across all exported meshes
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_tris = 0
    for o in sorted(mesh_objs, key=lambda x: x.name):
        t_cnt = sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
        total_tris += t_cnt
        print(f"  Mesh {o.name:18s}: {len(o.data.vertices):5d} verts, {t_cnt:5d} tris")
    print(f"  TOTAL EXPORTED TRIS: {total_tris} ({len(mesh_objs)} meshes)")

    # 8. Save inspectable .blend (gitignored) & export Godot-ready .glb!
    os.makedirs(OUT_BLEND_DIR, exist_ok=True)
    blend_path = os.path.join(OUT_BLEND_DIR, "harlan_reeves.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved inspectable Blender scene: {blend_path}")

    os.makedirs(OUT_GLB_DIR, exist_ok=True)
    glb_path = os.path.join(OUT_GLB_DIR, "harlan_reeves.glb")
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
        export_skins=True,
        export_def_bones=False,
        export_morph=True,
        export_morph_normal=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_optimize_animation_size=True,
    )
    size_mb = os.path.getsize(glb_path) / (1024 * 1024)
    print(f"SUCCESS: Exported {glb_path} ({size_mb:.2f} MB, {total_tris} tris, {len(bone_order)} bones, 4 NLA clips) in {time.time() - t_start:.1f}s")


def run_harlan_stage3():
    # Blender --python does not add the script directory to the import path.
    if SCRIPT_DIR not in sys.path:
        sys.path.insert(0, SCRIPT_DIR)
    from build_harlan_stage3 import build_harlan_reeves_stage3
    build_harlan_reeves_stage3()


PRESETS = {
    "harlan_reeves": run_harlan_stage3,
}


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Watney Protocol Blender 5.3.1 Human Character Pipeline")
    parser.add_argument("--preset", default="harlan_reeves", choices=sorted(PRESETS.keys()))
    args = parser.parse_args(argv)
    PRESETS[args.preset]()


if __name__ == "__main__":
    main()
