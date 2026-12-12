#!/usr/bin/env python3
"""
Watney Protocol - Reusable Realistic Human Character Rig Builder (CC0 Pipeline)

Builds lean, realistic, Godot 4.7-ready rigged human character GLBs from CC0 1.0
MakeHuman / MPFB2 assets (cached outside git in %TEMP%/mh_cc0_work).

Coordinate convention (strictly Godot 4.7 standard):
  - Feet rest flush at local y = 0.000 m
  - Character faces local -Z (Up = +Y, Right = +X)
  - 53-bone MakeHuman game_engine humanoid skeleton

Usage:
  py -3 tools/build_human_rig.py --preset harlan_reeves
"""

import argparse
import gzip
import io
import json
import math
import os
import struct
import zipfile
from collections import defaultdict, deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(REPO_ROOT, "game", "assets", "npc")

TMP_CACHE = os.path.join(os.environ.get("TEMP", "/tmp"), "mh_cc0_work")
MPFB_DATA = os.path.join(TMP_CACHE, "mpfb2", "src", "mpfb", "data")
ASSETS_ZIP = os.path.join(TMP_CACHE, "makehuman_system_assets_cc0.zip")


# ---------------------------------------------------------------------------
# Quaternion & Math Helpers (xyzw convention for glTF)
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
    s = math.sin(angle_rad * 0.5)
    c = math.cos(angle_rad * 0.5)
    return np.array([ax[0] * s, ax[1] * s, ax[2] * s, c], dtype=np.float64)


def smoothstep(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def set_finger_curl(rots, side, curl=0.22, spread=0.0, thumb_oppose=0.35):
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


def solve_arm_ik(fk, rots, pelvis_delta, side, target_world, pole_dir, hand_extra_euler=(0.0, 0.0, 0.0)):
    """Exact 2-bone analytical arm IK (upperarm -> lowerarm -> hand) in world space."""
    g = fk.eval_global(rots, pelvis_delta)
    p_clav, q_clav = g[f"clavicle_{side}"]
    p_sh, _ = g[f"upperarm_{side}"]

    v_u_rest = fk.bone_local_t[f"lowerarm_{side}"]
    v_l_rest = fk.bone_local_t[f"hand_{side}"]
    lu = float(np.linalg.norm(v_u_rest))
    ll = float(np.linalg.norm(v_l_rest))

    d_vec = target_world - p_sh
    dist = float(np.linalg.norm(d_vec))
    max_r = (lu + ll) * 0.992
    min_r = abs(lu - ll) + 0.04
    dist = max(min_r, min(max_r, dist))
    d_hat = d_vec / max(float(np.linalg.norm(d_vec)), 1e-8)

    cos_a = max(-1.0, min(1.0, (lu * lu + dist * dist - ll * ll) / (2.0 * lu * dist)))
    ang_a = math.acos(cos_a)

    pole = pole_dir - np.dot(pole_dir, d_hat) * d_hat
    pn = float(np.linalg.norm(pole))
    if pn < 1e-6:
        pole = np.array([0.0, -1.0, 0.5], dtype=np.float64)
        pole -= np.dot(pole, d_hat) * d_hat
        pn = float(np.linalg.norm(pole))
    pole /= max(pn, 1e-8)

    p_el = p_sh + (d_hat * math.cos(ang_a) + pole * math.sin(ang_a)) * lu
    p_wr = p_sh + d_hat * dist

    u_dir_w = (p_el - p_sh) / max(float(np.linalg.norm(p_el - p_sh)), 1e-8)
    l_dir_w = (p_wr - p_el) / max(float(np.linalg.norm(p_wr - p_el)), 1e-8)

    u_rest_w = quat_rotate_vec(q_clav, v_u_rest / lu)
    q_u_delta = quat_from_two_vectors(u_rest_w, u_dir_w)
    q_u_glob = quat_mul(q_u_delta, q_clav)

    # Align upperarm twist so elbow bends cleanly toward pole
    rest_twist_ref = quat_rotate_vec(q_u_glob, np.array([0.0, 0.0, 1.0]))
    rest_twist_ref -= np.dot(rest_twist_ref, u_dir_w) * u_dir_w
    rn = float(np.linalg.norm(rest_twist_ref))
    pole_perp = pole - np.dot(pole, u_dir_w) * u_dir_w
    ppn = float(np.linalg.norm(pole_perp))
    if rn > 1e-5 and ppn > 1e-5:
        rest_twist_ref /= rn
        pole_perp /= ppn
        c_tw = float(np.clip(np.dot(rest_twist_ref, pole_perp), -1.0, 1.0))
        s_tw = float(np.dot(np.cross(rest_twist_ref, pole_perp), u_dir_w))
        tw_ang = math.atan2(s_tw, c_tw) * 0.55
        q_u_glob = quat_mul(quat_from_axis_angle(u_dir_w, tw_ang), q_u_glob)

    q_u_loc = quat_mul(quat_conj(q_clav), q_u_glob)
    rots[f"upperarm_{side}"] = q_u_loc

    l_rest_w = quat_rotate_vec(q_u_glob, v_l_rest / ll)
    q_l_delta = quat_from_two_vectors(l_rest_w, l_dir_w)
    q_l_glob = quat_mul(q_l_delta, q_u_glob)
    q_l_loc = quat_mul(quat_conj(q_u_glob), q_l_glob)
    rots[f"lowerarm_{side}"] = q_l_loc

    if any(abs(a) > 1e-4 for a in hand_extra_euler):
        rots[f"hand_{side}"] = quat_from_euler_xyz(*hand_extra_euler)
    else:
        rots[f"hand_{side}"] = quat_identity()


def solve_arm_ik_safe(fk, rots, pelvis_delta, side, target_world, pole_dir,
                      hand_extra_euler=(0.0, 0.0, 0.0), head_margin_m=0.022, torso_margin_m=0.018):
    tgt = np.array(target_world, dtype=np.float64)
    for _ in range(4):
        solve_arm_ik(fk, rots, pelvis_delta, side, tgt, pole_dir, hand_extra_euler)
        push = fk.compute_hand_pushout(rots, pelvis_delta, side, head_margin_m, torso_margin_m)
        if float(np.linalg.norm(push)) < 1e-4:
            break
        tgt = tgt + push * 1.12


# ---------------------------------------------------------------------------
# OBJ, Target & MakeHuman Loaders
# ---------------------------------------------------------------------------
def parse_obj(text):
    verts, uvs, faces = [], [], []
    for line in text.splitlines():
        if line.startswith("v "):
            p = line.split()
            verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("vt "):
            p = line.split()
            uvs.append((float(p[1]), 1.0 - float(p[2])))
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

    sx = calc_scale(mhclo["x_scale"], 0)
    sy = calc_scale(mhclo["y_scale"], 1)
    sz = calc_scale(mhclo["z_scale"], 2)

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
            out[i] = (
                w0 * base_verts_dm[v0]
                + w1 * base_verts_dm[v1]
                + w2 * base_verts_dm[v2]
                + np.array([dx * sx, dy * sy, dz * sz])
            )
            if deltas_out is not None:
                for mi, md in enumerate(morph_deltas_dm):
                    deltas_out[mi][i] = w0 * md[v0] + w1 * md[v1] + w2 * md[v2]
    return out, deltas_out


def transfer_mhclo_weights(mhclo, base_weights, bone_to_idx):
    n = len(mhclo["verts"])
    joints = np.zeros((n, 4), dtype=np.uint16)
    weights = np.zeros((n, 4), dtype=np.float32)
    for i, entry in enumerate(mhclo["verts"]):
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
            for k, (b, w) in enumerate(top):
                joints[i, k] = bone_to_idx[b]
                weights[i, k] = w / s
        else:
            joints[i, 0] = bone_to_idx["spine_02"]
            weights[i, 0] = 1.0
    return joints, weights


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
# Mesh Processing
# ---------------------------------------------------------------------------
def compute_vertex_normals(verts, tris):
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    normals = np.zeros_like(verts)
    np.add.at(normals, tris[:, 0], fn)
    np.add.at(normals, tris[:, 1], fn)
    np.add.at(normals, tris[:, 2], fn)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    return np.divide(normals, np.maximum(lens, 1e-12))


def build_indexed_mesh(verts, uvs, faces, joints, weights, morph_deltas=None,
                       allowed_verts=None, face_keep_fn=None, normal_push_m=0.0):
    raw_tris = []
    for poly in faces:
        if allowed_verts is not None:
            if not all(vi in allowed_verts for vi, _ in poly):
                continue
        if face_keep_fn is not None and not face_keep_fn(poly):
            continue
        for k in range(1, len(poly) - 1):
            raw_tris.append((poly[0], poly[k], poly[k + 1]))

    orig_tris = np.array([[a[0], b[0], c[0]] for a, b, c in raw_tris], dtype=np.int32)
    orig_normals = compute_vertex_normals(verts, orig_tris)

    pushed_verts = verts.copy()
    if abs(normal_push_m) > 1e-7:
        pushed_verts += orig_normals * normal_push_m

    pair_to_new = {}
    out_pos, out_nrm, out_uv, out_jnt, out_wgt, out_idx = [], [], [], [], [], []
    out_morphs = [[] for _ in morph_deltas] if morph_deltas else None

    for tri in raw_tris:
        for vi, ti in tri:
            key = (vi, ti)
            ni = pair_to_new.get(key)
            if ni is None:
                ni = len(out_pos)
                pair_to_new[key] = ni
                out_pos.append(pushed_verts[vi])
                out_nrm.append(orig_normals[vi])
                out_uv.append(uvs[ti] if ti < len(uvs) else (0.0, 0.0))
                out_jnt.append(joints[vi])
                out_wgt.append(weights[vi])
                if out_morphs is not None:
                    for mi, md in enumerate(morph_deltas):
                        out_morphs[mi].append(md[vi])
            out_idx.append(ni)

    result = {
        "positions": np.array(out_pos, dtype=np.float32),
        "normals": np.array(out_nrm, dtype=np.float32),
        "uvs": np.array(out_uv, dtype=np.float32),
        "joints": np.array(out_jnt, dtype=np.uint16),
        "weights": np.array(out_wgt, dtype=np.float32),
        "indices": np.array(out_idx, dtype=np.uint32),
    }
    if out_morphs is not None:
        result["morph_deltas"] = [np.array(m, dtype=np.float32) for m in out_morphs]
    return result


# ---------------------------------------------------------------------------
# Procedural Accessories (Spectacles + Pocket pH Buffer Card)
# ---------------------------------------------------------------------------
def _make_tube_mesh(pts, radius, n_seg=8, closed=False):
    """Sweep a circular cross-section along a 3D polyline -> (verts, tris)."""
    pts = np.asarray(pts, dtype=np.float64)
    n_pts = len(pts)
    rings = []
    prev_n = None
    for i in range(n_pts):
        if closed:
            t = pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n_pts - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tn = float(np.linalg.norm(t))
        t = t / max(tn, 1e-9)
        if prev_n is None:
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.85 else np.array([0.0, 1.0, 0.0])
            n_vec = np.cross(t, ref)
            n_vec /= max(float(np.linalg.norm(n_vec)), 1e-9)
        else:
            n_vec = prev_n - np.dot(prev_n, t) * t
            nn = float(np.linalg.norm(n_vec))
            if nn < 1e-6:
                ref = np.array([0.0, 1.0, 0.0]) if abs(t[1]) < 0.85 else np.array([1.0, 0.0, 0.0])
                n_vec = np.cross(t, ref)
                nn = float(np.linalg.norm(n_vec))
            n_vec /= nn
        b_vec = np.cross(t, n_vec)
        prev_n = n_vec
        ring = []
        for si in range(n_seg):
            ang = 2.0 * math.pi * si / n_seg
            ring.append(pts[i] + radius * (math.cos(ang) * n_vec + math.sin(ang) * b_vec))
        rings.append(ring)

    verts = [v for r in rings for v in r]
    tris = []
    n_spans = n_pts if closed else (n_pts - 1)
    for i in range(n_spans):
        i_next = (i + 1) % n_pts
        for si in range(n_seg):
            s_next = (si + 1) % n_seg
            a = i * n_seg + si
            b = i * n_seg + s_next
            c = i_next * n_seg + s_next
            d = i_next * n_seg + si
            tris.append((a, b, c))
            tris.append((a, c, d))
    return np.array(verts, dtype=np.float64), np.array(tris, dtype=np.int32)


def build_spectacles_mesh(l_eye_m, r_eye_m, head_pos_m, head_bone_idx):
    """
    Build sleek, thin gunmetal professor spectacles precisely fitted to measured eye centers
    (zero clipping with brow/nose/cheeks, clean temples wrapping over ears).
    """
    cx = 0.5 * (l_eye_m[0] + r_eye_m[0])
    ey = 0.5 * (l_eye_m[1] + r_eye_m[1]) - 0.0055
    # Position lenses ~26 mm in front of eyeball centers (-Z is forward) so upper rim clears brow cleanly
    ez = 0.5 * (l_eye_m[2] + r_eye_m[2]) - 0.0260
    half_ipd = 0.5 * abs(r_eye_m[0] - l_eye_m[0])
    lens_rx = 0.0220
    lens_ry = 0.0142
    rim_r = 0.00140

    all_v = []
    all_t = []
    offset = 0

    def append_part(v, t):
        nonlocal offset
        all_v.append(v)
        all_t.append(t + offset)
        offset += len(v)

    # Rounded rectangular professor lens rims (left & right)
    n_rim = 24
    for sgn in (-1.0, 1.0):
        lx_c = cx + sgn * (half_ipd + 0.002)
        rim_pts = []
        for k in range(n_rim):
            th = 2.0 * math.pi * k / n_rim
            ct, st = math.cos(th), math.sin(th)
            # Superellipse (n=2.8) for crisp classic academic frame
            sx = math.copysign(abs(ct) ** 0.72, ct)
            sy = math.copysign(abs(st) ** 0.72, st)
            # Subtle wrap curve along Z
            x = lx_c + sx * lens_rx
            y = ey + sy * lens_ry
            z = ez + 0.004 * ((x - cx) / 0.06) ** 2
            rim_pts.append((x, y, z))
        v, t = _make_tube_mesh(rim_pts, rim_r, n_seg=6, closed=True)
        append_part(v, t)

        # Temple arms extending cleanly back over the ears
        hinge_x = lx_c + sgn * (lens_rx + 0.002)
        hinge_z = ez + 0.004 * ((hinge_x - cx) / 0.06) ** 2
        ear_x = cx + sgn * 0.077
        temple_pts = [
            (hinge_x, ey + 0.004, hinge_z),
            (hinge_x + sgn * 0.006, ey + 0.004, hinge_z + 0.006),
            (ear_x, ey + 0.005, hinge_z + 0.055),
            (ear_x, ey + 0.006, hinge_z + 0.100),
            (ear_x - sgn * 0.003, ey - 0.004, hinge_z + 0.118),
            (ear_x - sgn * 0.005, ey - 0.022, hinge_z + 0.125),
        ]
        v, t = _make_tube_mesh(temple_pts, rim_r * 0.92, n_seg=6, closed=False)
        append_part(v, t)

    # Nose bridge arch connecting inner rims cleanly in front of nose bridge
    in_x = half_ipd + 0.002 - lens_rx
    bridge_pts = [
        (cx - in_x, ey + 0.004, ez + 0.001),
        (cx - in_x * 0.45, ey + 0.007, ez - 0.002),
        (cx, ey + 0.008, ez - 0.003),
        (cx + in_x * 0.45, ey + 0.007, ez - 0.002),
        (cx + in_x, ey + 0.004, ez + 0.001),
    ]
    v, t = _make_tube_mesh(bridge_pts, rim_r * 1.05, n_seg=6, closed=False)
    append_part(v, t)

    verts = np.vstack(all_v).astype(np.float64)
    tris = np.vstack(all_t).astype(np.int32)
    normals = compute_vertex_normals(verts, tris)
    n = len(verts)
    joints = np.zeros((n, 4), dtype=np.uint16)
    weights = np.zeros((n, 4), dtype=np.float32)
    joints[:, 0] = head_bone_idx
    weights[:, 0] = 1.0
    uvs = np.zeros((n, 2), dtype=np.float32)
    return {
        "positions": verts.astype(np.float32),
        "normals": normals.astype(np.float32),
        "uvs": uvs,
        "joints": joints,
        "weights": weights,
        "indices": tris.reshape(-1).astype(np.uint32),
    }


# ---------------------------------------------------------------------------
# PBR Texture Bakers
# ---------------------------------------------------------------------------
def img_to_png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def img_to_jpeg_bytes(img, quality=92):
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, subsampling=0)
    return buf.getvalue()


def smooth_noise_2d(rng, size, grid):
    base = rng.normal(0.0, 1.0, (grid, grid)).astype(np.float32)
    im = Image.fromarray(np.clip((base * 0.22 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L")
    im = im.resize((size, size), Image.Resampling.BICUBIC)
    return (np.asarray(im, dtype=np.float32) / 255.0 - 0.5) * 2.0


def height_to_normal_rgb(h, strength=1.0):
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nz = np.ones_like(h)
    nx = -gx
    ny = -gy
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    rgb = np.stack([
        (nx * inv * 0.5 + 0.5) * 255.0,
        (ny * inv * 0.5 + 0.5) * 255.0,
        (nz * inv * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    return np.clip(rgb, 0, 255).astype(np.float32)


def blend_normals_udn(base_rgb, detail_rgb, detail_weight=0.55):
    b = base_rgb.astype(np.float32) / 255.0 * 2.0 - 1.0
    d = detail_rgb.astype(np.float32) / 255.0 * 2.0 - 1.0
    nx = b[:, :, 0] + d[:, :, 0] * detail_weight
    ny = b[:, :, 1] + d[:, :, 1] * detail_weight
    nz = np.maximum(0.05, b[:, :, 2])
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    out = np.stack([(nx * inv * 0.5 + 0.5) * 255.0, (ny * inv * 0.5 + 0.5) * 255.0, (nz * inv * 0.5 + 0.5) * 255.0], axis=-1)
    return np.clip(out, 0, 255).astype(np.uint8)


def make_orm_png(ao, roughness, metallic=None):
    h, w = roughness.shape
    met = np.zeros((h, w), dtype=np.float32) if metallic is None else metallic
    arr = np.stack([
        np.clip(ao * 255.0, 0, 255),
        np.clip(roughness * 255.0, 0, 255),
        np.clip(met * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    return img_to_png_bytes(Image.fromarray(arr, "RGB"))


def rasterize_body_3d_map(morphed_m, base_uvs, base_faces, body_vert_set, size=512, out_size=2048):
    mins = np.min(morphed_m[:13380], axis=0) - 0.02
    maxs = np.max(morphed_m[:13380], axis=0) + 0.02
    span = np.maximum(maxs - mins, 1e-4)

    img = Image.new("RGB", (size, size), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    for poly in base_faces:
        if not all(vi in body_vert_set for vi, _ in poly):
            continue
        pts = [(float(base_uvs[ti][0]) * (size - 1), float(base_uvs[ti][1]) * (size - 1)) for _, ti in poly]
        c3 = np.mean([morphed_m[vi] for vi, _ in poly], axis=0)
        cn = np.clip((c3 - mins) / span * 255.0, 0, 255).astype(np.uint8)
        draw.polygon(pts, fill=(int(cn[0]), int(cn[1]), int(cn[2])))
    # Dilate slightly to eliminate UV seam borders
    img = img.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    img = img.resize((out_size, out_size), Image.Resampling.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    wx = arr[:, :, 0] * span[0] + mins[0]
    wy = arr[:, :, 1] * span[1] + mins[1]
    wz = arr[:, :, 2] * span[2] + mins[2]
    return wx, wy, wz


def rasterize_uv_mask(uvs, faces, vert_set, size=1024, out_size=2048):
    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    for poly in faces:
        if poly[0][0] in vert_set:
            pts = [(float(uvs[ti][0]) * (size - 1), float(uvs[ti][1]) * (size - 1)) for _, ti in poly]
            draw.polygon(pts, fill=255)
    img = img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    if out_size != size:
        img = img.resize((out_size, out_size), Image.Resampling.BILINEAR)
    return np.asarray(img, dtype=np.float32) / 255.0


def make_harlan_skin_textures(zf, morphed_m, base_uvs, base_faces, body_vert_set, landmarks):
    """
    2048^2 Mature 61yo West Texas Professor Skin PBR:
    - Blends middleage_caucasian_male (55%) + old_caucasian_male (45%)
    - Warm outdoor/greenhouse weathered tone, natural cheek/nose/ear warmth
    - Photorealistic tidy salt-and-pepper close-trimmed beard & mustache projected in 3D jaw/chin/lip space
    - Subtle dermal pore micro-normal + beard follicle texture + anatomical roughness ORM
    """
    size = 2048
    im_mid = Image.open(io.BytesIO(zf.read("skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png"))).convert("RGB")
    im_old = Image.open(io.BytesIO(zf.read("skins/old_caucasian_male/old_lightskinned_male_diffuse.png"))).convert("RGB")
    if im_mid.size != (size, size):
        im_mid = im_mid.resize((size, size), Image.Resampling.LANCZOS)
    if im_old.size != (size, size):
        im_old = im_old.resize((size, size), Image.Resampling.LANCZOS)

    alb = np.asarray(im_mid, dtype=np.float32) * 0.56 + np.asarray(im_old, dtype=np.float32) * 0.44

    wx, wy, wz = rasterize_body_3d_map(morphed_m, base_uvs, base_faces, body_vert_set, size=512, out_size=size)
    ax = np.abs(wx)

    eye_y = landmarks["eye_y"]
    eye_z = landmarks["eye_z"]
    mouth_y = eye_y - 0.068
    nose_y = eye_y - 0.030
    chin_y = eye_y - 0.112
    forehead_y = eye_y + 0.048

    head_mask = np.clip((wy - (eye_y - 0.155)) / 0.025, 0.0, 1.0)
    front_face = head_mask * np.clip((-wz - (-eye_z - 0.045)) / 0.040, 0.0, 1.0)

    def gauss3(x0, y0, z0, sx, sy, sz, sym_x=False):
        dx = (ax - x0) if sym_x else (wx - x0)
        return np.exp(-0.5 * ((dx / sx) ** 2 + ((wy - y0) / sy) ** 2 + ((wz - z0) / sz) ** 2))

    m_lips = gauss3(0.0, mouth_y, eye_z - 0.016, 0.028, 0.010, 0.022)
    m_nose = gauss3(0.0, nose_y, eye_z - 0.026, 0.019, 0.028, 0.028)
    m_cheeks = gauss3(0.045, eye_y - 0.024, eye_z - 0.008, 0.030, 0.022, 0.032, sym_x=True)
    m_orbit = gauss3(0.034, eye_y + 0.005, eye_z - 0.004, 0.024, 0.014, 0.024, sym_x=True)
    m_ears = gauss3(0.084, eye_y - 0.014, eye_z + 0.080, 0.022, 0.038, 0.034, sym_x=True)
    m_tzone = np.clip(
        m_nose + 0.80 * gauss3(0.0, forehead_y, eye_z - 0.010, 0.052, 0.028, 0.032),
        0.0, 1.0,
    )

    # Organic weathered skin mottling (warm sun-kissed West Texas complexion, grounded under bright lab lights)
    rng = np.random.default_rng(6101)
    n_macro = smooth_noise_2d(rng, size, 32)
    n_med = smooth_noise_2d(rng, size, 96)
    n_fine = smooth_noise_2d(rng, size, 384)

    alb[:, :, 0] *= (1.0 + 0.014 * n_macro + 0.006 * n_med) * 0.89
    alb[:, :, 1] *= (1.0 + 0.009 * n_macro - 0.004 * n_med) * 0.84
    alb[:, :, 2] *= (1.0 - 0.007 * n_macro - 0.005 * n_med) * 0.78

    warmth = np.clip(0.36 * m_cheeks + 0.26 * m_nose + 0.28 * m_ears, 0.0, 1.0)
    alb[:, :, 0] *= (1.0 + 0.045 * warmth)
    alb[:, :, 1] *= (1.0 - 0.022 * warmth)
    alb[:, :, 2] *= (1.0 - 0.035 * warmth)

    # Natural subtle orbital depth
    alb[:, :, 0] *= (1.0 - 0.042 * m_orbit)
    alb[:, :, 1] *= (1.0 - 0.068 * m_orbit)
    alb[:, :, 2] *= (1.0 - 0.068 * m_orbit)

    # Natural masculine lips (muted warm rose-terracotta, never lipstick)
    lip_blend = np.clip(m_lips * 0.34, 0.0, 0.36)
    alb[:, :, 0] = alb[:, :, 0] * (1.0 - lip_blend) + 148.0 * lip_blend
    alb[:, :, 1] = alb[:, :, 1] * (1.0 - lip_blend) + 96.0 * lip_blend
    alb[:, :, 2] = alb[:, :, 2] * (1.0 - lip_blend) + 88.0 * lip_blend

    # Tidy salt-and-pepper close-trimmed beard & mustache in 3D anatomical face coordinates
    jaw_zone = (
        np.clip((wy - (chin_y - 0.024)) / 0.016, 0.0, 1.0)
        * np.clip(((mouth_y + 0.010 - ax * 0.14) - wy) / 0.020, 0.0, 1.0)
        * np.clip((-wz - (-eye_z - 0.068)) / 0.032, 0.0, 1.0)
        * np.clip((0.088 - ax) / 0.012, 0.0, 1.0)
    )
    mustache_zone = (
        np.exp(-0.5 * ((wy - (mouth_y + 0.015)) / 0.0080) ** 2)
        * np.exp(-0.5 * ((ax / 0.032) ** 2))
        * np.clip((-wz - (-eye_z - 0.012)) / 0.016, 0.0, 1.0)
    )
    mouth_cutout = np.clip(
        np.exp(-0.5 * (((wy - mouth_y) / 0.010) ** 2 + ((ax / 0.031) ** 2))) * 1.45,
        0.0, 1.0,
    )
    beard_mask_raw = np.clip((jaw_zone * 0.94 + mustache_zone * 0.90) * (1.0 - mouth_cutout), 0.0, 1.0) * head_mask
    # Smooth Gaussian feathering in 2048^2 UV space eliminates all 8-bit 3D-map quantization stair-steps!
    beard_mask = np.asarray(
        Image.fromarray(np.clip(beard_mask_raw * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(14.0)),
        dtype=np.float32,
    ) / 255.0
    # Re-apply crisp feathered lip cutout so lips stay clean skin
    mouth_cut_sm = np.asarray(
        Image.fromarray(np.clip(mouth_cutout * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(6.0)),
        dtype=np.float32,
    ) / 255.0
    beard_mask = np.clip(beard_mask * (1.0 - mouth_cut_sm), 0.0, 1.0)

    # Fine salt-and-pepper short-beard follicle grain (rich warm charcoal-brown base + subtle silver flecks, NEVER chalky!)
    follicle = rng.normal(0.0, 1.0, (size, size)).astype(np.float32)
    salt_fleck = np.clip((follicle - 0.55) * 1.2 + smooth_noise_2d(rng, size, 128) * 0.22 + 0.18, 0.0, 0.65)
    chin_silver = np.clip(np.exp(-0.5 * ((wy - chin_y) / 0.032) ** 2) * 0.24, 0.0, 0.28)
    salt_mix = np.clip(salt_fleck + chin_silver, 0.0, 0.72)
    beard_r = 56.0 * (1.0 - salt_mix) + 136.0 * salt_mix
    beard_g = 50.0 * (1.0 - salt_mix) + 131.0 * salt_mix
    beard_b = 45.0 * (1.0 - salt_mix) + 125.0 * salt_mix

    # Crisp trimmed short beard density (darker than skin so it reads unmistakably as facial hair!)
    hair_density = np.clip(beard_mask * (0.62 + 0.26 * np.clip(follicle * 0.5 + 0.5, 0.0, 1.0)), 0.0, 0.84)
    alb[:, :, 0] = alb[:, :, 0] * (1.0 - hair_density) + beard_r * hair_density
    alb[:, :, 1] = alb[:, :, 1] * (1.0 - hair_density) + beard_g * hair_density
    alb[:, :, 2] = alb[:, :, 2] * (1.0 - hair_density) + beard_b * hair_density

    albedo_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")

    # 1024^2 Skin & Beard Micro-Normal (subtle dermal pores + lip creases + crisp beard stubble bump)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    pores = rng.normal(0.0, 0.22, (size, size)).astype(np.float32)
    pores_sm = np.asarray(
        Image.fromarray(np.clip((pores * 0.24 + 0.5) * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.75)),
        dtype=np.float32,
    ) / 255.0 - 0.5
    lip_creases = np.sin(xx * 0.44 + n_med * 2.0) * 0.14 * m_lips
    beard_bump = follicle * 0.48 * beard_mask
    h_skin = pores_sm * 0.42 + lip_creases + beard_bump
    nrm_rgb = height_to_normal_rgb(h_skin, strength=0.62)
    nrm_img = Image.fromarray(np.clip(nrm_rgb, 0, 255).astype(np.uint8), "RGB").resize((1024, 1024), Image.Resampling.LANCZOS)

    # 1024^2 Skin ORM (matte mature skin 0.50..0.60, slightly softer T-zone 0.44, dry matte beard 0.82)
    rough = np.full((size, size), 0.58, dtype=np.float32)
    rough -= 0.06 * front_face
    rough -= 0.07 * m_tzone
    rough = rough * (1.0 - m_lips) + 0.34 * m_lips
    rough = rough * (1.0 - beard_mask) + 0.84 * beard_mask
    rough += 0.016 * n_fine
    rough = np.clip(rough, 0.30, 0.88)

    ao = np.clip(0.96 - 0.08 * m_orbit - 0.10 * beard_mask, 0.76, 1.0)
    ao_1k = np.asarray(Image.fromarray(np.clip(ao * 255.0, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    rough_1k = np.asarray(Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    return img_to_jpeg_bytes(albedo_img, quality=92), img_to_png_bytes(nrm_img), make_orm_png(ao_1k, rough_1k)


def make_harlan_eye_texture(zf):
    """1024^2 Warm Hazel-Brown Intelligent Eyes (crisp limbal ring, radial stroma, natural off-white sclera)."""
    im = Image.open(io.BytesIO(zf.read("eyes/materials/brownlight_eye.png"))).convert("RGB")
    if im.size != (1024, 1024):
        im = im.resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    out = arr.copy()
    out[:, :, 0] = np.clip(out[:, :, 0] * 1.15 + 6.0, 0, 255)
    out[:, :, 1] = np.clip(out[:, :, 1] * 1.14 + 5.0, 0, 255)
    out[:, :, 2] = np.clip(out[:, :, 2] * 1.12 + 4.0, 0, 255)

    for cx, cy in ((723.3, 302.8), (300.3, 718.3)):
        dx, dy = xx - cx, yy - cy
        rr = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)
        fibers = (
            0.50 * np.sin(ang * 44.0 + np.sin(ang * 6.0) * 0.8)
            + 0.32 * np.sin(ang * 88.0 - rr * 0.08)
            + 0.18 * np.cos(ang * 130.0 + rr * 0.14)
        )
        m_pupil = np.clip((33.0 - rr) / 4.5, 0.0, 1.0)
        m_iris = np.clip((rr - 30.0) / 5.0, 0.0, 1.0) * np.clip((116.0 - rr) / 7.0, 0.0, 1.0)
        m_collarette = np.exp(-0.5 * ((rr - 46.0) / 11.0) ** 2) * m_iris
        m_limbal = np.exp(-0.5 * ((rr - 110.0) / 7.5) ** 2)
        m_sclera = np.clip((rr - 118.0) / 14.0, 0.0, 1.0) * np.clip((260.0 - rr) / 50.0, 0.0, 1.0)

        # Warm hazel-amber-olive iris (grounded, intelligent, lifelike)
        iris_r = np.clip(84.0 + 36.0 * (fibers * 0.5 + 0.5) + 32.0 * m_collarette, 0, 255)
        iris_g = np.clip(70.0 + 30.0 * (fibers * 0.5 + 0.5) + 20.0 * m_collarette, 0, 255)
        iris_b = np.clip(48.0 + 20.0 * (fibers * 0.5 + 0.5) + 4.0 * m_collarette, 0, 255)

        blend = m_iris * 0.78
        out[:, :, 0] = out[:, :, 0] * (1.0 - blend) + iris_r * blend
        out[:, :, 1] = out[:, :, 1] * (1.0 - blend) + iris_g * blend
        out[:, :, 2] = out[:, :, 2] * (1.0 - blend) + iris_b * blend

        out[:, :, 0] *= (1.0 - 0.56 * m_limbal)
        out[:, :, 1] *= (1.0 - 0.54 * m_limbal)
        out[:, :, 2] *= (1.0 - 0.50 * m_limbal)

        out[:, :, 0] *= (1.0 - 0.94 * m_pupil)
        out[:, :, 1] *= (1.0 - 0.94 * m_pupil)
        out[:, :, 2] *= (1.0 - 0.94 * m_pupil)

        outer_sclera = np.clip((rr - 140.0) / 68.0, 0.0, 1.0) * m_sclera
        upper_lid = np.clip(((dx - dy) * 0.707 - 35.0) / 95.0, 0.0, 1.0) * np.clip((210.0 - rr) / 60.0, 0.0, 1.0)
        out[:, :, 0] *= (1.0 - 0.04 * outer_sclera - 0.14 * upper_lid)
        out[:, :, 1] *= (1.0 - 0.08 * outer_sclera - 0.16 * upper_lid)
        out[:, :, 2] *= (1.0 - 0.10 * outer_sclera - 0.15 * upper_lid)

    return img_to_jpeg_bytes(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB"), quality=94)


def make_harlan_hair_textures(zf):
    """1024^2 Natural Salt-and-Pepper Short Cropped Hair (short01) with fine strand variation (no zebra stripes)."""
    size = 1024
    im = Image.open(io.BytesIO(zf.read("hair/short01/short01_diffuse.png"))).convert("RGBA")
    if im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    alpha = arr[:, :, 3]
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0

    rng = np.random.default_rng(6102)
    # Fine high-frequency strand salt-and-pepper (natural subtle pepper-charcoal + warm silver, zero thick stripes!)
    fine_strand = rng.normal(0.0, 1.0, (size // 4, size)).astype(np.float32)
    fine_strand_1k = np.asarray(
        Image.fromarray(np.clip((fine_strand * 0.22 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L").resize((size, size), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    macro = smooth_noise_2d(rng, size, 24) * 0.18 + 0.50
    silver_mix = np.clip(0.32 + 0.34 * (fine_strand_1k - 0.5) + 0.22 * (macro - 0.5), 0.10, 0.68)
    tone = np.clip(lum * 0.65 + 0.35, 0.15, 1.0)

    base_r = (58.0 * (1.0 - silver_mix) + 156.0 * silver_mix) * (0.62 + 0.52 * tone)
    base_g = (55.0 * (1.0 - silver_mix) + 152.0 * silver_mix) * (0.62 + 0.52 * tone)
    base_b = (52.0 * (1.0 - silver_mix) + 148.0 * silver_mix) * (0.62 + 0.52 * tone)

    out = np.zeros((size, size, 4), dtype=np.float32)
    out[:, :, 0] = np.clip(base_r, 0, 255)
    out[:, :, 1] = np.clip(base_g, 0, 255)
    out[:, :, 2] = np.clip(base_b, 0, 255)
    out[:, :, 3] = np.clip(alpha * 1.12, 0, 255)

    xx = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]
    grooves = 0.14 * np.sin(xx * 2.0 * math.pi * 240.0) + 0.08 * np.sin(xx * 2.0 * math.pi * 420.0)
    nrm_final = height_to_normal_rgb(lum * 1.0 + grooves, strength=1.4).astype(np.uint8)

    rough = np.clip(0.58 - 0.08 * tone + 0.04 * silver_mix, 0.44, 0.72)
    ao = np.clip(0.76 + 0.24 * tone, 0.68, 1.0)
    return (
        img_to_png_bytes(Image.fromarray(out.astype(np.uint8), "RGBA")),
        img_to_png_bytes(Image.fromarray(nrm_final, "RGB")),
        make_orm_png(ao, rough),
    )


def make_harlan_brow_texture(zf):
    im = Image.open(io.BytesIO(zf.read("eyebrows/eyebrow008/eyebrow008.png"))).convert("RGBA")
    if im.size != (512, 512):
        im = im.resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    rng = np.random.default_rng(6103)
    salt = np.clip(smooth_noise_2d(rng, 512, 64) * 0.4 + 0.45, 0.0, 1.0)
    out = arr.copy()
    # Salt-and-pepper natural professor brows
    out[:, :, 0] = np.clip(58.0 * (1.0 - salt) + 148.0 * salt, 0, 255)
    out[:, :, 1] = np.clip(55.0 * (1.0 - salt) + 144.0 * salt, 0, 255)
    out[:, :, 2] = np.clip(52.0 * (1.0 - salt) + 140.0 * salt, 0, 255)
    out[:, :, 3] = np.clip(arr[:, :, 3] * 0.92, 0, 255)
    return img_to_png_bytes(Image.fromarray(out.astype(np.uint8), "RGBA"))


def make_eyelash_texture(zf):
    im = Image.open(io.BytesIO(zf.read("eyelashes/eyelashes01/eyelashes01.png"))).convert("RGBA")
    if im.size != (512, 512):
        im = im.resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    arr[:, :, 0] = 52.0
    arr[:, :, 1] = 48.0
    arr[:, :, 2] = 44.0
    arr[:, :, 3] = np.clip(arr[:, :, 3] * 0.72, 0, 255)
    return img_to_png_bytes(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def make_harlan_labcoat_outfit_textures(zf, uvs, faces, comps):
    """
    2048^2 Crisp Earth Lab Attire PBR from male_casualsuit05:
      - comp 0 + comp 3 (Open Coat + Collar): Crisp matte off-white/warm-ivory TIST cotton-poly Lab Coat
      - comp 2 (Inner Shirt): Faded chambray-blue woven button-down work shirt
      - comp 1 (Trousers): Dark slate-charcoal work chinos
    """
    size = 2048
    ao_im = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit05/male_casualsuit05_ao.png"))).convert("L")
    nrm_im = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit05/male_casualsuit05_normal.png"))).convert("RGB")
    if ao_im.size != (size, size):
        ao_im = ao_im.resize((size, size), Image.Resampling.LANCZOS)
    if nrm_im.size != (1024, 1024):
        nrm_im = nrm_im.resize((1024, 1024), Image.Resampling.LANCZOS)

    ao_src = np.asarray(ao_im, dtype=np.float32) / 255.0
    ao_clean = np.clip(0.45 + 0.55 * ao_src, 0.38, 1.0)

    coat_verts = comps[0] | comps[3]
    pants_verts = comps[1]
    shirt_verts = comps[2]

    m_coat = rasterize_uv_mask(uvs, faces, coat_verts, size=1024, out_size=size)
    m_pants = rasterize_uv_mask(uvs, faces, pants_verts, size=1024, out_size=size)
    m_shirt = rasterize_uv_mask(uvs, faces, shirt_verts, size=1024, out_size=size)

    # Normalize partition with coat as default background
    total_m = m_coat + m_pants + m_shirt
    m_coat = np.where(total_m < 0.05, 1.0, m_coat / np.maximum(total_m, 1e-4))
    m_pants = np.where(total_m < 0.05, 0.0, m_pants / np.maximum(total_m, 1e-4))
    m_shirt = np.where(total_m < 0.05, 0.0, m_shirt / np.maximum(total_m, 1e-4))

    rng = np.random.default_rng(6105)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    weave_twill = 0.5 * np.sin((xx + yy) * 0.95) + 0.5 * np.sin((xx - yy) * 0.35)
    weave_oxford = 0.5 * np.sin(xx * 1.15) + 0.5 * np.sin(yy * 1.15)
    macro_var = smooth_noise_2d(rng, size, 32)

    # 1. Physically grounded off-white / warm-ivory cotton-poly TIST Lab Coat (#C8C5BC under bright lab lighting!)
    # Rich fold AO preserves crisp lapels, pockets, and seams without blowing out under ACES high-bay lights!
    coat_ao = np.clip(0.54 + 0.46 * ao_src, 0.42, 1.0)
    coat_r = (202.0 + 4.0 * macro_var + 2.4 * weave_twill) * coat_ao
    coat_g = (199.0 + 4.0 * macro_var + 2.4 * weave_twill) * coat_ao
    coat_b = (191.0 + 3.5 * macro_var + 2.2 * weave_twill) * coat_ao

    # 2. Deep faded chambray-blue collared button-down work shirt (#3F5D7A)
    shirt_r = (63.0 + 4.5 * macro_var + 3.4 * weave_oxford) * (0.72 + 0.28 * ao_clean)
    shirt_g = (93.0 + 4.5 * macro_var + 3.6 * weave_oxford) * (0.72 + 0.28 * ao_clean)
    shirt_b = (122.0 + 5.0 * macro_var + 4.0 * weave_oxford) * (0.72 + 0.28 * ao_clean)

    # 3. Dark charcoal-slate work chinos (#2C3138)
    pants_r = (44.0 + 3.5 * macro_var + 2.2 * weave_twill) * (0.70 + 0.30 * ao_clean)
    pants_g = (49.0 + 3.5 * macro_var + 2.2 * weave_twill) * (0.70 + 0.30 * ao_clean)
    pants_b = (56.0 + 4.0 * macro_var + 2.5 * weave_twill) * (0.70 + 0.30 * ao_clean)

    alb_r = coat_r * m_coat + shirt_r * m_shirt + pants_r * m_pants
    alb_g = coat_g * m_coat + shirt_g * m_shirt + pants_g * m_pants
    alb_b = coat_b * m_coat + shirt_b * m_shirt + pants_b * m_pants
    alb = np.stack([alb_r, alb_g, alb_b], axis=-1)
    albedo_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")

    # 1024^2 Normal map (upstream cloth folds + micro fabric weave)
    yy1, xx1 = np.mgrid[0:1024, 0:1024].astype(np.float32)
    h_weave = 0.22 * np.sin((xx1 + yy1) * 1.1) + 0.18 * np.sin(xx1 * 1.4) * np.sin(yy1 * 1.4)
    nrm_det = height_to_normal_rgb(h_weave, strength=0.65)
    nrm_final = blend_normals_udn(np.asarray(nrm_im), nrm_det, detail_weight=0.35)

    # 1024^2 Matte Fabric ORM (roughness 0.84..0.93 — zero plastic shine!)
    rough = 0.85 * m_coat + 0.84 * m_shirt + 0.90 * m_pants + 0.02 * macro_var
    rough = np.clip(rough, 0.78, 0.95)
    ao_1k = np.asarray(Image.fromarray(np.clip(ao_clean * 255.0, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    rough_1k = np.asarray(Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    return (
        img_to_jpeg_bytes(albedo_img, quality=92),
        img_to_png_bytes(Image.fromarray(nrm_final, "RGB")),
        make_orm_png(ao_1k, rough_1k),
    )


def make_harlan_shoes_textures(zf, uvs, faces, shoe_comps):
    """1024^2 Weathered Chestnut-Brown Leather Work Shoes + Dark Charcoal Socks (shoes01)."""
    size = 1024
    diff_im = Image.open(io.BytesIO(zf.read("clothes/shoes01/shoes01_diffuse.png"))).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    nrm_im = Image.open(io.BytesIO(zf.read("clothes/shoes01/shoes01_normal.png"))).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)

    arr = np.asarray(diff_im, dtype=np.float32)
    # Darken socks (comps 2 & 3) to neat charcoal-navy dress socks
    sock_verts = shoe_comps[2] | shoe_comps[3] if len(shoe_comps) >= 4 else set()
    m_sock = rasterize_uv_mask(uvs, faces, sock_verts, size=512, out_size=size)

    # Rich warm dark-chestnut leather
    leather = arr.copy()
    leather[:, :, 0] = np.clip(leather[:, :, 0] * 0.78, 0, 255)
    leather[:, :, 1] = np.clip(leather[:, :, 1] * 0.72, 0, 255)
    leather[:, :, 2] = np.clip(leather[:, :, 2] * 0.66, 0, 255)

    out = leather * (1.0 - m_sock[:, :, None]) + np.array([42.0, 46.0, 54.0])[None, None, :] * m_sock[:, :, None]
    rough = np.full((size, size), 0.62, dtype=np.float32) * (1.0 - m_sock) + 0.90 * m_sock
    ao = np.full((size, size), 0.94, dtype=np.float32)
    return (
        img_to_jpeg_bytes(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB"), quality=92),
        img_to_png_bytes(nrm_im),
        make_orm_png(ao, rough),
    )


# ---------------------------------------------------------------------------
# Skeleton Forward Kinematics & Grounding / Collision Audit
# ---------------------------------------------------------------------------
class SkeletonFK:
    def __init__(self, bone_order, bone_parents, bone_pos, body_verts, body_joints, body_weights, shoe_verts=None, shoe_joints=None, shoe_weights=None):
        self.bone_order = bone_order
        self.bone_parents = bone_parents
        self.bone_pos = bone_pos
        self.bone_local_t = {}
        for b in bone_order:
            p = bone_parents[b]
            self.bone_local_t[b] = (bone_pos[b] - bone_pos[p]) if p else bone_pos[b].copy()

        self.sole_samples = {"foot_l": [], "ball_l": [], "foot_r": [], "ball_r": []}
        self.head_center_local = np.array([0.0, 0.068, -0.015], dtype=np.float64)
        self.head_radii = np.array([0.092, 0.126, 0.120], dtype=np.float64)
        self.chest_center_local = np.array([0.0, 0.02, -0.01], dtype=np.float64)
        self.chest_radii = np.array([0.165, 0.155, 0.130], dtype=np.float64)

        sole_v = shoe_verts if shoe_verts is not None else body_verts[:13380]
        sole_j = shoe_joints if shoe_joints is not None else body_joints[:13380]
        sole_w = shoe_weights if shoe_weights is not None else body_weights[:13380]
        self._init_anatomy(body_verts[:13380], sole_v, sole_j, sole_w)

    def _init_anatomy(self, body_verts, sole_verts, sole_joints, sole_weights):
        b2i = {b: i for i, b in enumerate(self.bone_order)}
        foot_names = ("foot_l", "ball_l", "foot_r", "ball_r")
        foot_ids = {b2i[n]: n for n in foot_names if n in b2i}
        y_thresh = float(np.min(sole_verts[:, 1])) + 0.022
        for vi in range(len(sole_verts)):
            v = sole_verts[vi]
            if v[1] > y_thresh:
                continue
            dom_b = int(sole_joints[vi, int(np.argmax(sole_weights[vi]))])
            if dom_b in foot_ids:
                bn = foot_ids[dom_b]
                self.sole_samples[bn].append(v - self.bone_pos[bn])

        for bn in foot_names:
            pts = np.array(self.sole_samples[bn], dtype=np.float64) if self.sole_samples[bn] else np.zeros((0, 3))
            if len(pts) > 24:
                z_edges = np.linspace(pts[:, 2].min(), pts[:, 2].max() + 1e-6, 10)
                kept = []
                for zi in range(len(z_edges) - 1):
                    sub = pts[(pts[:, 2] >= z_edges[zi]) & (pts[:, 2] <= z_edges[zi + 1])]
                    if len(sub) > 0:
                        kept.append(sub[np.argmin(sub[:, 1])])
                pts = np.array(kept, dtype=np.float64)
            self.sole_samples[bn] = pts

        head_pts = body_verts[body_verts[:, 1] > self.bone_pos["head"][1] - 0.045]
        if len(head_pts) > 50:
            loc = head_pts - self.bone_pos["head"]
            c_min, c_max = np.percentile(loc, 1, axis=0), np.percentile(loc, 99, axis=0)
            self.head_center_local = 0.5 * (c_min + c_max)
            self.head_radii = 0.5 * (c_max - c_min) + np.array([0.010, 0.010, 0.012])

        s3_y = self.bone_pos["spine_03"][1]
        chest_pts = body_verts[(body_verts[:, 1] > s3_y - 0.14) & (body_verts[:, 1] < s3_y + 0.12) & (np.abs(body_verts[:, 0]) < 0.21)]
        if len(chest_pts) > 50:
            loc = chest_pts - self.bone_pos["spine_03"]
            c_min, c_max = np.percentile(loc, 2, axis=0), np.percentile(loc, 98, axis=0)
            self.chest_center_local = 0.5 * (c_min + c_max)
            self.chest_radii = 0.5 * (c_max - c_min) + np.array([0.016, 0.010, 0.018])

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
                        wy = bp[1] + quat_rotate_vec(bq, p_loc)[1]
                        if wy < lowest:
                            lowest = wy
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
        q_target = quat_mul(
            quat_from_euler_xyz(0.0, math.degrees(yaw_rad), 0.0),
            quat_from_euler_xyz(extra_pitch_deg, 0.0, 0.0),
        )
        rots[f"foot_{side}"] = quat_mul(quat_conj(q_calf), q_target)

    def hand_test_points(self, g, side):
        pts = [g[f"hand_{side}"][0], 0.5 * (g[f"hand_{side}"][0] + g[f"lowerarm_{side}"][0])]
        for fn in ("index", "middle", "ring", "pinky"):
            p2, p3 = g[f"{fn}_02_{side}"][0], g[f"{fn}_03_{side}"][0]
            pts.extend([p2, p3])
            d = p3 - p2
            dn = float(np.linalg.norm(d))
            if dn > 1e-5:
                pts.append(p3 + (d / dn) * 0.024)
        return pts

    def _ellipsoid_clearance_and_push(self, pt_w, bone_p, bone_q, center_loc, radii, margin):
        loc = quat_rotate_vec(quat_conj(bone_q), pt_w - bone_p) - center_loc
        eff_r = radii + margin
        norm_v = loc / eff_r
        s = float(np.linalg.norm(norm_v))
        if s >= 1.0:
            surf = (norm_v / max(s, 1e-8)) * radii
            return float(np.linalg.norm(loc - surf)), np.zeros(3)
        n_loc = norm_v / max(s, 1e-6)
        push_w = quat_rotate_vec(bone_q, n_loc * eff_r - loc)
        s_skin = float(np.linalg.norm(loc / radii))
        return (s_skin - 1.0) * float(np.mean(radii)), push_w

    def compute_hand_pushout(self, rots, pelvis_delta, side, head_margin_m=0.020, torso_margin_m=0.016):
        g = self.eval_global(rots, pelvis_delta)
        hp, hq = g["head"]
        sp, sq = g["spine_03"]
        best_push = np.zeros(3, dtype=np.float64)
        best_mag = 0.0
        for pt in self.hand_test_points(g, side):
            _, p_h = self._ellipsoid_clearance_and_push(pt, hp, hq, self.head_center_local, self.head_radii, head_margin_m)
            if float(np.linalg.norm(p_h)) > best_mag:
                best_mag = float(np.linalg.norm(p_h))
                best_push = p_h
            if torso_margin_m > 0.0:
                _, p_c = self._ellipsoid_clearance_and_push(pt, sp, sq, self.chest_center_local, self.chest_radii, torso_margin_m)
                if float(np.linalg.norm(p_c)) > best_mag:
                    best_mag = float(np.linalg.norm(p_c))
                    best_push = p_c
        return best_push

    def min_head_clearance_m(self, rots, pelvis_delta):
        g = self.eval_global(rots, pelvis_delta)
        hp, hq = g["head"]
        min_d = 1e9
        for side in ("l", "r"):
            for pt in self.hand_test_points(g, side):
                d, _ = self._ellipsoid_clearance_and_push(pt, hp, hq, self.head_center_local, self.head_radii, 0.0)
                if d < min_d:
                    min_d = d
        return float(min_d)


def merge_euler_pose(base_dict, overrides):
    res = dict(base_dict)
    res.update(overrides)
    return res


def euler_dict_to_quats(euler_map):
    return {b: quat_from_euler_xyz(*ang) for b, ang in euler_map.items()}


def natural_male_standing_base():
    """Relaxed, slightly asymmetric, grounded academic standing base (zero T/A-pose stiffness)."""
    return {
        "pelvis": (0.0, -3.5, 1.2),
        "spine_01": (0.8, 1.5, -0.8),
        "spine_02": (-1.4, 1.2, -0.4),
        "spine_03": (1.2, 0.8, 0.0),
        "neck_01": (0.0, 0.0, 0.0),
        "head": (-1.0, 0.0, 0.6),
        "clavicle_l": (0.0, 0.0, 5.5),
        "clavicle_r": (0.0, 0.0, -5.0),
        # Relaxed lowered arms from MakeHuman A-pose (palms gently facing body)
        "upperarm_l": (4.0, 22.0, 39.5),
        "upperarm_r": (3.0, -24.0, -40.5),
        "lowerarm_l": (12.0, 18.0, 4.0),
        "lowerarm_r": (11.0, -18.0, -4.0),
        "hand_l": (0.0, 6.0, -4.0),
        "hand_r": (0.0, -6.0, 4.0),
        # Natural asymmetric comfortable stance (left foot slightly forward/relaxed)
        "thigh_l": (4.5, 4.0, 3.6),
        "thigh_r": (-1.5, -5.0, -3.0),
        "calf_l": (-5.5, 0.0, -2.5),
        "calf_r": (-1.8, 0.0, 2.2),
        "foot_l": (0.0, 0.0, 0.0),
        "foot_r": (0.0, 0.0, 0.0),
        "ball_l": (0.0, 0.0, 0.0),
        "ball_r": (0.0, 0.0, 0.0),
    }


def build_harlan_animations(fk, bone_pos):
    """
    Author 4 lifelike, zero-collision, floor-grounded skeletal animations for Dr. Harlan Reeves:
      1. idle_standing   (4.8 s loop): relaxed asymmetric stance, subtle breathing, holding TIST mug in left hand
      2. explain_gesture (3.8 s loop): warm professorial right-hand explaining gesture while holding mug in left hand
      3. nod_approve     (1.6 s one-shot): encouraging double-nod + slight posture lift + warm smile
      4. walk            (1.16 s loop): smooth, grounded natural human walk cycle
    """
    base = natural_male_standing_base()
    animations = []

    def finalize_feet(qm, pelvis_xz=(0.0, 0.0), sides=("l", "r")):
        for s in sides:
            fk.level_foot_to_floor(qm, s, extra_pitch_deg=0.0)
        return fk.ground_pelvis_y(qm, pelvis_xz=pelvis_xz, sides=sides)

    def sample_clip(name, duration, fps, pose_fn, loop=True):
        n_frames = max(2, int(round(duration * fps)))
        times = np.linspace(0.0, duration, n_frames + 1, dtype=np.float32)
        bone_tracks = {b: [] for b in fk.bone_order}
        pelvis_trans = []
        morph_weights = []  # [eyes_closed, smile_warm]

        min_sole, max_sole, min_hc = 1e9, -1e9, 1e9
        for ti, t in enumerate(times):
            u = 0.0 if (loop and ti == n_frames) else (t / duration if duration > 0 else 0.0)
            qm, p_delta, eye_c, smile_w = pose_fn(t, u)
            if p_delta is None:
                p_delta = finalize_feet(qm)
            sy = fk.min_sole_y(qm, p_delta)
            min_sole = min(min_sole, sy)
            max_sole = max(max_sole, sy)
            min_hc = min(min_hc, fk.min_head_clearance_m(qm, p_delta))

            for b in fk.bone_order:
                q = qm.get(b, quat_identity())
                if bone_tracks[b] and np.dot(bone_tracks[b][-1], q) < 0.0:
                    q = -q
                bone_tracks[b].append(q)
            pelvis_trans.append(fk.bone_local_t["pelvis"] + p_delta)
            morph_weights.append([float(max(0.0, min(1.0, eye_c))), float(max(0.0, min(1.0, smile_w)))])

        active_rot = {}
        for b, qs in bone_tracks.items():
            arr = np.array(qs, dtype=np.float32)
            if np.max(np.abs(arr - np.array([0, 0, 0, 1], dtype=np.float32))) > 1e-4 or b == "pelvis":
                active_rot[b] = arr

        animations.append({
            "name": name,
            "times": times,
            "rotations": active_rot,
            "pelvis_translations": np.array(pelvis_trans, dtype=np.float32),
            "morph_weights": np.array(morph_weights, dtype=np.float32),
        })
        print(f"  [Anim Audit] {name:16s} ({duration:.2f}s, {n_frames+1:2d}f): sole_y=[{min_sole*1000:+.1f},{max_sole*1000:+.1f}]mm | head_clr={min_hc*1000:+.1f}mm")
        if abs(min_sole) > 0.004 or abs(max_sole) > 0.004:
            raise RuntimeError(f"Ground contact violation in '{name}': [{min_sole:.4f}, {max_sole:.4f}]")
        if min_hc < -0.001:
            raise RuntimeError(f"Head collision in '{name}': {min_hc*1000:.1f} mm")

    # Helper: Left hand naturally holds the chipped TIST coffee mug at comfortable lower-chest/waist height
    def pose_mug_left_arm(fk_obj, qm, p_delta, breath, sway):
        g = fk_obj.eval_global(qm, p_delta)
        sp = g["spine_02"][0]
        # Left side is -X, forward is -Z; hold mug comfortably ~24 cm forward, ~18 cm left of centerline
        mug_tgt = sp + np.array([-0.195 + 0.005 * sway, -0.045 + 0.007 * breath, -0.255], dtype=np.float64)
        pole_l = np.array([-0.72, -0.55, 0.42], dtype=np.float64)
        solve_arm_ik_safe(fk_obj, qm, p_delta, "l", mug_tgt, pole_l, hand_extra_euler=(8.0, 26.0, -12.0))
        set_finger_curl(qm, "l", curl=0.72, spread=0.0, thumb_oppose=0.58)

    # 1. IDLE_STANDING (4.8 s loop)
    def pose_idle_standing(t, u):
        w = 2.0 * math.pi * u
        breath = math.sin(w)
        sway = math.sin(w * 0.5 + 0.4)
        micro = math.sin(w * 2.0 - 0.5)
        p = merge_euler_pose(base, {
            "pelvis": (0.0, -3.5 + 1.1 * sway, 1.3 + 0.8 * sway),
            "spine_01": (0.8 + 0.4 * breath, 1.5 - 0.7 * sway, -0.8 - 0.6 * sway),
            "spine_02": (-1.4 + 1.3 * breath, 1.2 - 0.3 * sway, -0.4),
            "spine_03": (1.2 + 1.1 * breath, 0.8, 0.0),
            "neck_01": (-0.5 * breath, 1.4 * sway, 0.0),
            "head": (-1.0 + 0.6 * micro, 2.2 * sway, 0.6 + 0.8 * sway),
            "clavicle_l": (0.0, 0.0, 5.5 - 1.0 * breath),
            "clavicle_r": (0.0, 0.0, -5.0 + 1.1 * breath),
            "upperarm_r": (6.0 - 0.7 * breath, -20.0, -42.5 + 0.6 * sway),
            "lowerarm_r": (16.5 + 1.0 * breath, -16.0, -4.0),
            "hand_r": (0.0, -6.0, 4.0),
            "thigh_l": (4.5, 4.0, 3.6 - 0.6 * sway),
            "thigh_r": (-1.5, -5.0, -3.0 - 0.5 * sway),
            "calf_l": (-5.5, 0.0, -2.5),
            "calf_r": (-1.8, 0.0, 2.2),
        })
        qm = euler_dict_to_quats(p)
        set_finger_curl(qm, "r", curl=0.38, spread=0.0, thumb_oppose=0.34)
        p_delta = finalize_feet(qm)
        pose_mug_left_arm(fk, qm, p_delta, breath, sway)
        return qm, p_delta, 0.0, 0.12

    sample_clip("idle_standing", 4.8, 24, pose_idle_standing, loop=True)

    # 2. EXPLAIN_GESTURE (3.8 s loop — warm open-palm professorial explanation!)
    def pose_explain_gesture(t, u):
        w = 2.0 * math.pi * u
        breath = math.sin(w)
        beat1 = math.sin(w)
        beat2 = math.sin(w * 2.0 - 0.4)
        p = merge_euler_pose(base, {
            "pelvis": (0.0, -2.5 + 1.5 * beat1, 1.0 + 0.6 * beat1),
            "spine_01": (1.2 + 0.4 * breath, 1.8 - 1.0 * beat1, -0.6),
            "spine_02": (-2.4 + 1.2 * breath, 2.0 + 1.2 * beat1, -0.4),
            "spine_03": (1.8 + 1.0 * breath, 1.5 + 1.4 * beat1, 0.5 * beat1),
            "neck_01": (-0.8 + 1.2 * beat2, -1.5 * beat1, 0.0),
            "head": (-1.5 + 2.2 * beat2, -2.0 * beat1, 1.6 * beat1),
            "clavicle_l": (0.0, 0.0, 5.0 - 0.8 * breath),
            "clavicle_r": (1.5, -3.0, -7.0 + 2.2 * beat1),
            "thigh_l": (4.5, 4.0, 3.6 - 0.5 * beat1),
            "thigh_r": (-1.5, -5.0, -3.0 - 0.5 * beat1),
            "calf_l": (-5.5, 0.0, -2.5),
            "calf_r": (-1.8, 0.0, 2.2),
        })
        qm = euler_dict_to_quats(p)
        p_delta = finalize_feet(qm)
        pose_mug_left_arm(fk, qm, p_delta, breath, beat1)

        # Right hand lifts into a warm, open-palm teaching gesture in front of torso (+X right, -Z forward)
        g = fk.eval_global(qm, p_delta)
        sp3 = g["spine_03"][0]
        r_tgt = sp3 + np.array([
            0.25 + 0.065 * beat1,
            -0.06 + 0.055 * (0.5 + 0.5 * beat2),
            -0.34 - 0.045 * (0.5 + 0.5 * beat1),
        ], dtype=np.float64)
        pole_r = np.array([0.75, -0.58, 0.35], dtype=np.float64)
        solve_arm_ik_safe(
            fk, qm, p_delta, "r", r_tgt, pole_r,
            hand_extra_euler=(-18.0 + 8.0 * beat2, -32.0 + 10.0 * beat1, 34.0),
        )
        set_finger_curl(qm, "r", curl=0.22 + 0.08 * (0.5 - 0.5 * beat2), spread=0.14, thumb_oppose=0.26)
        return qm, p_delta, 0.0, 0.34

    sample_clip("explain_gesture", 3.8, 24, pose_explain_gesture, loop=True)

    # 3. NOD_APPROVE (1.6 s one-shot — warm encouraging double-nod + slight posture lift!)
    def pose_nod_approve(t, u):
        # Smooth envelope 0 -> 1 -> 0 so start & end match idle_standing cleanly
        env = max(0.0, math.sin(math.pi * u)) ** 0.85
        # Two crisp friendly nods: down-up-down-up (X- pitches head forward/down!)
        nod1 = math.exp(-((u - 0.28) / 0.11) ** 2)
        nod2 = math.exp(-((u - 0.64) / 0.12) ** 2) * 0.72
        nod_pitch = -14.5 * (nod1 + nod2)
        lift = env * 2.2
        p = merge_euler_pose(base, {
            "pelvis": (0.0, -3.2, 1.0),
            "spine_01": (0.8 + 0.5 * env, 1.4, -0.6),
            "spine_02": (-1.4 + lift, 1.0, -0.3),
            "spine_03": (1.2 + lift * 0.8, 0.8, 0.0),
            "neck_01": (nod_pitch * 0.38, 0.0, 0.0),
            "head": (-0.5 + nod_pitch * 0.62, 1.5 * env, 1.5 * env),
            "clavicle_l": (0.0, 0.0, 5.2 - 1.2 * env),
            "clavicle_r": (0.0, 0.0, -5.2 + 1.5 * env),
            "thigh_l": (4.5, 4.0, 3.6),
            "thigh_r": (-1.5, -5.0, -3.0),
            "calf_l": (-5.5, 0.0, -2.5),
            "calf_r": (-1.8, 0.0, 2.2),
        })
        qm = euler_dict_to_quats(p)
        p_delta = finalize_feet(qm)
        pose_mug_left_arm(fk, qm, p_delta, env, 0.0)

        # Subtle approving right-hand lift (relaxed waist-to-rib open gesture)
        g = fk.eval_global(qm, p_delta)
        sp2 = g["spine_02"][0]
        r_rest = sp2 + np.array([0.27, -0.22, -0.10], dtype=np.float64)
        r_peak = sp2 + np.array([0.26, -0.02, -0.28], dtype=np.float64)
        r_tgt = r_rest * (1.0 - env) + r_peak * env
        pole_r = np.array([0.78, -0.52, 0.35], dtype=np.float64)
        solve_arm_ik_safe(fk, qm, p_delta, "r", r_tgt, pole_r, hand_extra_euler=(-6.0 * env, -18.0 * env, 8.0 * env))
        set_finger_curl(qm, "r", curl=0.26 - 0.08 * env, spread=0.14 * env, thumb_oppose=0.28)
        return qm, p_delta, 0.0, 0.14 + 0.44 * env

    sample_clip("nod_approve", 1.6, 24, pose_nod_approve, loop=False)

    # 4. WALK (1.16 s seamless loop — fluid grounded human gait!)
    def pose_walk(t, u):
        w = 2.0 * math.pi * u
        sl = math.sin(w)
        cl = math.cos(w)
        sr = math.sin(w + math.pi)
        cr = math.cos(w + math.pi)

        # Hip flexion/extension + swing-phase knee bend (remember: X+ pitches leg FORWARD -Z, calf X- bends knee back)
        th_l = 21.0 * sl + 2.0
        th_r = 21.0 * sr + 2.0
        kn_l = -4.0 - 38.0 * max(0.0, cl) ** 1.3 - 8.0 * max(0.0, sl)
        kn_r = -4.0 - 38.0 * max(0.0, cr) ** 1.3 - 8.0 * max(0.0, sr)
        ft_l = -10.0 * max(0.0, sl) + 12.0 * max(0.0, -sl)
        ft_r = -10.0 * max(0.0, sr) + 12.0 * max(0.0, -sr)

        pelvis_yaw = 5.5 * sl
        pelvis_roll = 2.8 * cl
        arm_l = 16.0 * sr + 2.0
        arm_r = 16.0 * sl + 2.0
        el_l = 10.0 + 14.0 * max(0.0, sr)
        el_r = 10.0 + 14.0 * max(0.0, sl)

        p = merge_euler_pose(base, {
            "pelvis": (-2.0, pelvis_yaw, pelvis_roll),
            "spine_01": (1.0, -pelvis_yaw * 0.45, -pelvis_roll * 0.45),
            "spine_02": (-1.5, -pelvis_yaw * 0.45, -pelvis_roll * 0.35),
            "spine_03": (1.5, -pelvis_yaw * 0.35, -pelvis_roll * 0.25),
            "neck_01": (0.0, -pelvis_yaw * 0.15, 0.0),
            "head": (-1.0, 0.0, -pelvis_roll * 0.15),
            "clavicle_l": (0.0, 0.0, 4.5),
            "clavicle_r": (0.0, 0.0, -4.5),
            "upperarm_l": (arm_l, 22.0, 40.5),
            "upperarm_r": (arm_r, -22.0, -40.5),
            "lowerarm_l": (el_l, 16.0, 4.0),
            "lowerarm_r": (el_r, -16.0, -4.0),
            "hand_l": (0.0, 6.0, -4.0),
            "hand_r": (0.0, -6.0, 4.0),
            "thigh_l": (th_l, 1.0, 3.0),
            "thigh_r": (th_r, -1.0, -3.0),
            "calf_l": (kn_l, 0.0, -2.0),
            "calf_r": (kn_r, 0.0, 2.0),
        })
        qm = euler_dict_to_quats(p)
        set_finger_curl(qm, "l", curl=0.30, spread=0.0, thumb_oppose=0.28)
        set_finger_curl(qm, "r", curl=0.30, spread=0.0, thumb_oppose=0.28)
        fk.level_foot_to_floor(qm, "l", extra_pitch_deg=ft_l)
        fk.level_foot_to_floor(qm, "r", extra_pitch_deg=ft_r)
        p_delta = fk.ground_pelvis_y(qm, pelvis_xz=(0.016 * cl, 0.0), sides=("l", "r"))
        return qm, p_delta, 0.0, 0.08

    sample_clip("walk", 1.16, 24, pose_walk, loop=True)
    return animations


# ---------------------------------------------------------------------------
# glTF 2.0 (.glb) Writer
# ---------------------------------------------------------------------------
class GLBBuilder:
    def __init__(self):
        self.buf = bytearray()
        self.buffer_views = []
        self.accessors = []
        self.images = []
        self.textures = []
        self.materials = []
        self.meshes = []
        self.nodes = []
        self.skins = []
        self.animations = []

    def _align4(self):
        rem = len(self.buf) % 4
        if rem:
            self.buf.extend(b"\x00" * (4 - rem))

    def add_buffer_view(self, raw_bytes, target=None):
        self._align4()
        offset = len(self.buf)
        self.buf.extend(raw_bytes)
        bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw_bytes)}
        if target is not None:
            bv["target"] = target
        idx = len(self.buffer_views)
        self.buffer_views.append(bv)
        return idx

    def add_accessor(self, arr, comp_type, acc_type, target=None, include_minmax=False):
        raw = np.ascontiguousarray(arr).tobytes()
        bv = self.add_buffer_view(raw, target=target)
        acc = {
            "bufferView": bv,
            "componentType": comp_type,
            "count": int(arr.shape[0]),
            "type": acc_type,
        }
        if include_minmax and len(arr) > 0:
            if arr.ndim == 1:
                acc["min"] = [float(np.min(arr))]
                acc["max"] = [float(np.max(arr))]
            else:
                acc["min"] = [float(x) for x in np.min(arr, axis=0)]
                acc["max"] = [float(x) for x in np.max(arr, axis=0)]
        idx = len(self.accessors)
        self.accessors.append(acc)
        return idx

    def add_texture_png(self, png_bytes, name):
        bv = self.add_buffer_view(png_bytes)
        img_idx = len(self.images)
        self.images.append({"name": name, "bufferView": bv, "mimeType": "image/png"})
        tex_idx = len(self.textures)
        self.textures.append({"source": img_idx, "sampler": 0})
        return tex_idx

    def add_texture_jpeg(self, jpg_bytes, name):
        bv = self.add_buffer_view(jpg_bytes)
        img_idx = len(self.images)
        self.images.append({"name": name, "bufferView": bv, "mimeType": "image/jpeg"})
        tex_idx = len(self.textures)
        self.textures.append({"source": img_idx, "sampler": 0})
        return tex_idx

    def add_material(self, name, base_tex=None, normal_tex=None, orm_tex=None,
                     base_color=(1, 1, 1, 1), roughness=0.75, metallic=0.0,
                     normal_scale=0.80, alpha_mode="OPAQUE", alpha_cutoff=0.5,
                     double_sided=False):
        pbr = {
            "baseColorFactor": list(base_color),
            "roughnessFactor": float(1.0 if orm_tex is not None else roughness),
            "metallicFactor": float(1.0 if (orm_tex is not None and metallic > 0.0) else metallic),
        }
        if base_tex is not None:
            pbr["baseColorTexture"] = {"index": base_tex}
        if orm_tex is not None:
            pbr["metallicRoughnessTexture"] = {"index": orm_tex}
        mat = {
            "name": name,
            "pbrMetallicRoughness": pbr,
            "alphaMode": alpha_mode,
            "doubleSided": bool(double_sided),
        }
        if alpha_mode == "MASK":
            mat["alphaCutoff"] = float(alpha_cutoff)
        if normal_tex is not None:
            mat["normalTexture"] = {"index": normal_tex, "scale": float(normal_scale)}
        if orm_tex is not None:
            mat["occlusionTexture"] = {"index": orm_tex, "strength": 0.65}
        idx = len(self.materials)
        self.materials.append(mat)
        return idx

    def add_skinned_mesh(self, name, mesh_data, mat_idx, target_names=None):
        pos_acc = self.add_accessor(mesh_data["positions"], 5126, "VEC3", 34962, include_minmax=True)
        nrm_acc = self.add_accessor(mesh_data["normals"], 5126, "VEC3", 34962)
        uv_acc = self.add_accessor(mesh_data["uvs"], 5126, "VEC2", 34962)
        jnt_acc = self.add_accessor(mesh_data["joints"], 5123, "VEC4", 34962)
        wgt_acc = self.add_accessor(mesh_data["weights"], 5126, "VEC4", 34962)
        idx_acc = self.add_accessor(mesh_data["indices"], 5125, "SCALAR", 34963)

        prim = {
            "attributes": {
                "POSITION": pos_acc,
                "NORMAL": nrm_acc,
                "TEXCOORD_0": uv_acc,
                "JOINTS_0": jnt_acc,
                "WEIGHTS_0": wgt_acc,
            },
            "indices": idx_acc,
            "material": mat_idx,
        }
        mesh_obj = {"name": name, "primitives": [prim]}
        if "morph_deltas" in mesh_data and mesh_data["morph_deltas"]:
            prim["targets"] = []
            for md in mesh_data["morph_deltas"]:
                md_acc = self.add_accessor(md, 5126, "VEC3", 34962, include_minmax=True)
                prim["targets"].append({"POSITION": md_acc})
            mesh_obj["weights"] = [0.0] * len(mesh_data["morph_deltas"])
            if target_names:
                mesh_obj["extras"] = {"targetNames": list(target_names)}

        idx = len(self.meshes)
        self.meshes.append(mesh_obj)
        return idx

    def write(self, out_path, scene_name="HumanCharacter"):
        self._align4()
        gltf = {
            "asset": {
                "version": "2.0",
                "generator": "Watney Protocol CC0 Human Rig Builder (MakeHuman/MPFB2 CC0)",
            },
            "scene": 0,
            "scenes": [{"name": scene_name, "nodes": [0]}],
            "nodes": self.nodes,
            "meshes": self.meshes,
            "skins": self.skins,
            "animations": self.animations,
            "materials": self.materials,
            "textures": self.textures,
            "images": self.images,
            "samplers": [{
                "magFilter": 9729,
                "minFilter": 9987,
                "wrapS": 10497,
                "wrapT": 10497,
            }],
            "accessors": self.accessors,
            "bufferViews": self.buffer_views,
            "buffers": [{"byteLength": len(self.buf)}],
        }
        json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(json_bytes) % 4:
            json_bytes += b" "
        total_len = 12 + 8 + len(json_bytes) + 8 + len(self.buf)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total_len))
            f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
            f.write(json_bytes)
            f.write(struct.pack("<II", len(self.buf), 0x004E4942))
            f.write(self.buf)


# ---------------------------------------------------------------------------
# Character Preset Builder: Dr. Harlan Reeves
# ---------------------------------------------------------------------------
def build_harlan_reeves():
    if not os.path.isdir(MPFB_DATA) or not os.path.isfile(ASSETS_ZIP):
        raise FileNotFoundError(
            f"Missing CC0 MakeHuman/MPFB2 cache under {TMP_CACHE}. "
            "Expected mpfb2/src/mpfb/data and makehuman_system_assets_cc0.zip."
        )

    target_height_m = 1.79
    out_glb = os.path.join(OUT_DIR, "harlan_reeves.glb")

    print("Loading CC0 MakeHuman base mesh & metadata...")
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

    # 1. Morph Dr. Harlan Reeves (61yo male CEA professor, 1.79 m, warm academic/field-engineer build)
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

    # Expression morphs: eyes_closed + smile_warm (warm friendly Duchenne smile!)
    eyes_closed_dm = np.zeros_like(morphed_dm)
    apply_target(eyes_closed_dm, load_target_gz("expression/units/caucasian/eye-left-closure.target.gz"), 1.0)
    apply_target(eyes_closed_dm, load_target_gz("expression/units/caucasian/eye-right-closure.target.gz"), 1.0)

    smile_warm_dm = np.zeros_like(morphed_dm)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/mouth-corner-puller.target.gz"), 0.52)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/mouth-upward-retraction.target.gz"), 0.22)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/eye-left-slit.target.gz"), 0.24)
    apply_target(smile_warm_dm, load_target_gz("expression/units/caucasian/eye-right-slit.target.gz"), 0.24)

    # Normalize MakeHuman dm -> Godot meters (height = 1.79 m, bare feet min_y = 0, then adjust for shoe sole!)
    zf = zipfile.ZipFile(ASSETS_ZIP)
    shoe_raw_v, shoe_uvs, shoe_faces = parse_obj(zf.read("clothes/shoes01/shoes01.obj").decode("utf-8", "ignore"))
    shoe_mhclo = parse_mhclo(zf.read("clothes/shoes01/shoes01.mhclo").decode("utf-8", "ignore"))
    shoe_fitted_dm, _ = fit_mhclo_verts(shoe_mhclo, morphed_dm)

    min_y_dm = float(np.min(shoe_fitted_dm[:, 1]))
    max_y_dm = float(np.max(morphed_dm[:13380, 1]))
    raw_h_m = (max_y_dm - min_y_dm) * 0.1
    scale_to_m = 0.1 * (target_height_m / raw_h_m)
    print(f"Morphed height (with shoe soles): {raw_h_m:.4f} m -> scaling to exact {target_height_m:.3f} m")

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

    morphed_m = dm_to_godot(morphed_dm)
    eyes_closed_m = dm_delta_to_godot(eyes_closed_dm)
    smile_warm_m = dm_delta_to_godot(smile_warm_dm)

    # 2. Build 53-bone game_engine skeleton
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
    bone_to_idx = {b: i for i, b in enumerate(bone_order)}

    bone_pos = {}
    for b in bone_order:
        hd = rig_def[b]["head"]
        strat = hd.get("strategy", "CUBE")
        if b == "Root":
            bone_pos[b] = np.array([0.0, 0.0, 0.0], dtype=np.float64)
        elif strat == "CUBE" and hd.get("cube_name") in vgroups:
            bone_pos[b] = np.mean(morphed_m[expand_vg(hd["cube_name"])], axis=0)
        elif strat == "MEAN" and "vertex_indices" in hd:
            bone_pos[b] = np.mean(morphed_m[hd["vertex_indices"]], axis=0)
        else:
            dp = hd["default_position"]
            bone_pos[b] = np.array([-dp[0], dp[2] - min_y_dm * 0.1, dp[1]], dtype=np.float64)

    base_weight_lists = [[] for _ in range(len(morphed_m))]
    for b, entries in weights_def.items():
        if b not in bone_to_idx:
            continue
        for vi, w in entries:
            if 0 <= vi < len(base_weight_lists) and w > 1e-6:
                base_weight_lists[vi].append((b, float(w)))

    body_joints = np.zeros((len(morphed_m), 4), dtype=np.uint16)
    body_weights = np.zeros((len(morphed_m), 4), dtype=np.float32)
    for vi, lst in enumerate(base_weight_lists):
        top = sorted(lst, key=lambda kv: -kv[1])[:4]
        s = sum(w for _, w in top)
        if s > 1e-8:
            for k, (b, w) in enumerate(top):
                body_joints[vi, k] = bone_to_idx[b]
                body_weights[vi, k] = w / s
        else:
            body_joints[vi, 0] = bone_to_idx["pelvis"]
            body_weights[vi, 0] = 1.0

    l_eye_m = np.mean(morphed_m[expand_vg("joint-l-eye")], axis=0)
    r_eye_m = np.mean(morphed_m[expand_vg("joint-r-eye")], axis=0)
    eye_height_m = float(0.5 * (l_eye_m[1] + r_eye_m[1]))
    eye_z_m = float(0.5 * (l_eye_m[2] + r_eye_m[2]))
    landmarks = {
        "eye_y": eye_height_m,
        "eye_z": eye_z_m,
        "neck_y": float(bone_pos["neck_01"][1]),
    }
    print(f"Landmarks: height={np.max(morphed_m[:13380, 1]):.3f} m, eye_y={eye_height_m:.3f} m, head_y={bone_pos['head'][1]:.3f} m")

    # 3. Fit CC0 meshes + cull invisible covered torso/arm/leg body triangles for crisp 144 Hz poly budget!
    # Keep head, neck, upper collar opening (|x| < 0.145), and hands/wrists well inside lab coat cuffs!
    neck_keep_y = float(bone_pos["neck_01"][1]) - 0.095
    wrist_x_thresh = abs(float(bone_pos["hand_r"][0])) - 0.055
    wrist_y_max = float(bone_pos["hand_r"][1]) + 0.11

    def keep_visible_body_face(poly):
        for vi, _ in poly:
            v = morphed_m[vi]
            if v[1] >= neck_keep_y and abs(v[0]) < 0.155:
                return True
            if abs(v[0]) >= wrist_x_thresh and v[1] <= wrist_y_max:
                return True
        return False

    body_mesh = build_indexed_mesh(
        morphed_m, base_uvs, base_faces, body_joints, body_weights,
        morph_deltas=[eyes_closed_m, smile_warm_m],
        allowed_verts=body_vert_set,
        face_keep_fn=keep_visible_body_face,
    )

    def load_mhclo_asset(obj_zip_path, mhclo_zip_path, bind_bone=None, normal_push_m=0.0,
                         with_eyes_morph=False, face_filter=None, post_fit_fn=None):
        raw_v, uvs, faces = parse_obj(zf.read(obj_zip_path).decode("utf-8", "ignore"))
        if face_filter is not None:
            faces = [poly for poly in faces if face_filter(poly, raw_v, uvs)]
        mhclo = parse_mhclo(zf.read(mhclo_zip_path).decode("utf-8", "ignore"))
        fitted_dm, morphs_dm = fit_mhclo_verts(
            mhclo, morphed_dm, [eyes_closed_dm] if with_eyes_morph else None
        )
        fitted_m = dm_to_godot(fitted_dm)
        morphs_m = [dm_delta_to_godot(m) for m in morphs_dm] if morphs_dm else None
        if bind_bone is not None:
            j = np.zeros((len(fitted_m), 4), dtype=np.uint16)
            w = np.zeros((len(fitted_m), 4), dtype=np.float32)
            j[:, 0] = bone_to_idx[bind_bone]
            w[:, 0] = 1.0
        else:
            j, w = transfer_mhclo_weights(mhclo, base_weight_lists, bone_to_idx)
        if post_fit_fn is not None:
            fitted_m, j, w = post_fit_fn(raw_v, fitted_m, faces, j, w)
        mesh = build_indexed_mesh(
            fitted_m, uvs, faces, j, w,
            morph_deltas=morphs_m, normal_push_m=normal_push_m,
        )
        return mesh, fitted_m, uvs, faces, j, w

    # Keep inner smooth eyeballs only (strip outer cornea shell in bottom-right UV corner)
    def keep_inner_eyeballs(poly, _rv, uvs):
        return not all(uvs[ti][0] > 0.85 and uvs[ti][1] > 0.85 for _, ti in poly)

    eyes_mesh, *_ = load_mhclo_asset("eyes/high-poly/high-poly.obj", "eyes/high-poly/high-poly.mhclo", bind_bone="head", face_filter=keep_inner_eyeballs)
    brows_mesh, *_ = load_mhclo_asset("eyebrows/eyebrow008/eyebrow008.obj", "eyebrows/eyebrow008/eyebrow008.mhclo", bind_bone="head", normal_push_m=0.0012)
    lashes_mesh, *_ = load_mhclo_asset("eyelashes/eyelashes01/eyelashes01.obj", "eyelashes/eyelashes01/eyelashes01.mhclo", bind_bone="head", normal_push_m=0.0006, with_eyes_morph=True)
    hair_mesh, *_ = load_mhclo_asset("hair/short01/short01.obj", "hair/short01/short01.mhclo", bind_bone="head", normal_push_m=0.0014)

    # Transform male_casualsuit05 jacket (comp 0) into a crisp mid-thigh open TIST lab coat!
    outfit_comps_holder = []

    def lengthen_lab_coat(raw_v, fitted_m, faces, j, w):
        comps = find_connected_components(len(raw_v), faces)
        outfit_comps_holder.extend(comps)
        coat_body = comps[0]
        pelvis_y = float(bone_pos["pelvis"][1])
        waist_y = float(bone_pos["spine_01"][1]) + 0.04
        coat_pts = fitted_m[list(coat_body)]
        coat_min_y = float(np.min(coat_pts[:, 1]))
        cx_coat = 0.0
        cz_coat = float(np.median(coat_pts[:, 2]))

        out_m = fitted_m.copy()
        for vi in coat_body:
            vy = out_m[vi, 1]
            # Smoothly lengthen lower coat tail below waist down ~16.5 cm toward mid-thigh + slight 1.6 cm drape flare
            if vy < waist_y:
                frac = max(0.0, min(1.0, (waist_y - vy) / max(waist_y - coat_min_y, 1e-4)))
                s = frac ** 1.35
                out_m[vi, 1] -= 0.165 * s
                dx = out_m[vi, 0] - cx_coat
                dz = out_m[vi, 2] - cz_coat
                rad = math.sqrt(dx * dx + dz * dz)
                if rad > 0.02:
                    flare = 0.017 * s
                    out_m[vi, 0] += (dx / rad) * flare
                    out_m[vi, 2] += (dz / rad) * flare

                # Smoothly transfer lower skirt weights to blend pelvis + ipsilateral thigh so walking never pokes through!
                if out_m[vi, 1] < pelvis_y + 0.04:
                    t_hem = max(0.0, min(1.0, (pelvis_y + 0.04 - out_m[vi, 1]) / 0.24))
                    th_w = 0.65 * (t_hem ** 0.85)
                    # +X = right, -X = left
                    lr = max(0.0, min(1.0, (out_m[vi, 0] + 0.035) / 0.070))
                    j[vi] = [bone_to_idx["pelvis"], bone_to_idx["thigh_l"], bone_to_idx["thigh_r"], 0]
                    w[vi] = [1.0 - th_w, th_w * (1.0 - lr), th_w * lr, 0.0]
        return out_m, j, w

    outfit_mesh, _, outfit_uvs, outfit_faces, _, _ = load_mhclo_asset(
        "clothes/male_casualsuit05/male_casualsuit05.obj",
        "clothes/male_casualsuit05/male_casualsuit05.mhclo",
        normal_push_m=0.0050,
        post_fit_fn=lengthen_lab_coat,
    )

    shoe_comps_holder = []

    def capture_shoe_comps(raw_v, fitted_m, faces, j, w):
        shoe_comps_holder.extend(find_connected_components(len(raw_v), faces))
        return fitted_m, j, w

    shoes_mesh, shoes_fitted_m, _, _, shoes_j, shoes_w = load_mhclo_asset(
        "clothes/shoes01/shoes01.obj",
        "clothes/shoes01/shoes01.mhclo",
        normal_push_m=0.0014,
        post_fit_fn=capture_shoe_comps,
    )

    spectacles_mesh = build_spectacles_mesh(l_eye_m, r_eye_m, bone_pos["head"], bone_to_idx["head"])

    total_tris = 0
    for nm, m in [
        ("Body", body_mesh),
        ("Eyes", eyes_mesh),
        ("Eyebrows", brows_mesh),
        ("Eyelashes", lashes_mesh),
        ("Hair", hair_mesh),
        ("Outfit_LabCoat", outfit_mesh),
        ("Outfit_Shoes", shoes_mesh),
        ("Spectacles", spectacles_mesh),
    ]:
        t_cnt = len(m["indices"]) // 3
        total_tris += t_cnt
        print(f"  Mesh {nm:16s}: {len(m['positions']):5d} verts, {t_cnt:5d} tris")
    print(f"  TOTAL ACTIVE TRIS: {total_tris} (8 meshes)")

    # 4. Bake Crisp PBR Textures
    print("Baking realistic PBR textures (skin+stubble, eyes, salt&pepper hair, TIST lab coat, leather shoes)...")
    skin_alb_jpg, skin_nrm_png, skin_orm_png = make_harlan_skin_textures(zf, morphed_m, base_uvs, base_faces, body_vert_set, landmarks)
    eye_jpg = make_harlan_eye_texture(zf)
    hair_alb_png, hair_nrm_png, hair_orm_png = make_harlan_hair_textures(zf)
    brow_png = make_harlan_brow_texture(zf)
    lash_png = make_eyelash_texture(zf)
    coat_alb_jpg, coat_nrm_png, coat_orm_png = make_harlan_labcoat_outfit_textures(zf, outfit_uvs, outfit_faces, outfit_comps_holder)
    shoes_alb_jpg, shoes_nrm_png, shoes_orm_png = make_harlan_shoes_textures(zf, shoe_uvs, shoe_faces, shoe_comps_holder)

    # 5. Author Grounded Skeletal Animations
    print("Authoring 4 lifelike skeletal animations with sole-grounding & collision audit...")
    fk = SkeletonFK(bone_order, bone_parents, bone_pos, morphed_m, body_joints, body_weights, shoes_fitted_m, shoes_j, shoes_w)
    animations = build_harlan_animations(fk, bone_pos)

    # 6. Package Self-Contained GLB
    print("Packaging glTF 2.0 binary (.glb)...")
    glb = GLBBuilder()
    t_skin_a = glb.add_texture_jpeg(skin_alb_jpg, "harlan_skin_albedo")
    t_skin_n = glb.add_texture_png(skin_nrm_png, "harlan_skin_normal")
    t_skin_o = glb.add_texture_png(skin_orm_png, "harlan_skin_orm")
    t_eye = glb.add_texture_jpeg(eye_jpg, "harlan_eye_albedo")
    t_hair_a = glb.add_texture_png(hair_alb_png, "harlan_hair_albedo")
    t_hair_n = glb.add_texture_png(hair_nrm_png, "harlan_hair_normal")
    t_hair_o = glb.add_texture_png(hair_orm_png, "harlan_hair_orm")
    t_brow = glb.add_texture_png(brow_png, "harlan_brow_albedo")
    t_lash = glb.add_texture_png(lash_png, "harlan_lash_albedo")
    t_coat_a = glb.add_texture_jpeg(coat_alb_jpg, "harlan_labcoat_albedo")
    t_coat_n = glb.add_texture_png(coat_nrm_png, "harlan_labcoat_normal")
    t_coat_o = glb.add_texture_png(coat_orm_png, "harlan_labcoat_orm")
    t_shoes_a = glb.add_texture_jpeg(shoes_alb_jpg, "harlan_shoes_albedo")
    t_shoes_n = glb.add_texture_png(shoes_nrm_png, "harlan_shoes_normal")
    t_shoes_o = glb.add_texture_png(shoes_orm_png, "harlan_shoes_orm")

    mat_skin = glb.add_material("Mat_Skin", base_tex=t_skin_a, normal_tex=t_skin_n, orm_tex=t_skin_o, normal_scale=0.22, metallic=0.0)
    mat_eye = glb.add_material("Mat_Eyes", base_tex=t_eye, roughness=0.035, metallic=0.0)
    mat_hair = glb.add_material("Mat_Hair", base_tex=t_hair_a, normal_tex=t_hair_n, orm_tex=t_hair_o, normal_scale=0.68, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.38, double_sided=True)
    mat_brow = glb.add_material("Mat_Eyebrows", base_tex=t_brow, roughness=0.76, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.22, double_sided=True)
    mat_lash = glb.add_material("Mat_Eyelashes", base_tex=t_lash, roughness=0.64, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.22, double_sided=True)
    mat_coat = glb.add_material("Mat_LabCoat", base_tex=t_coat_a, normal_tex=t_coat_n, orm_tex=t_coat_o, normal_scale=0.82, metallic=0.0, double_sided=True)
    mat_shoes = glb.add_material("Mat_Shoes", base_tex=t_shoes_a, normal_tex=t_shoes_n, orm_tex=t_shoes_o, normal_scale=0.70, metallic=0.0)
    mat_spec = glb.add_material("Mat_Spectacles", base_color=(0.14, 0.13, 0.12, 1.0), roughness=0.28, metallic=0.65)

    m_body = glb.add_skinned_mesh("Body", body_mesh, mat_skin, target_names=["eyes_closed", "smile_warm"])
    m_eyes = glb.add_skinned_mesh("Eyes", eyes_mesh, mat_eye)
    m_brows = glb.add_skinned_mesh("Eyebrows", brows_mesh, mat_brow)
    m_lashes = glb.add_skinned_mesh("Eyelashes", lashes_mesh, mat_lash, target_names=["eyes_closed"])
    m_hair = glb.add_skinned_mesh("Hair", hair_mesh, mat_hair)
    m_coat = glb.add_skinned_mesh("Outfit_LabCoat", outfit_mesh, mat_coat)
    m_shoes = glb.add_skinned_mesh("Outfit_Shoes", shoes_mesh, mat_shoes)
    m_spec = glb.add_skinned_mesh("Spectacles", spectacles_mesh, mat_spec)

    glb.nodes.append({"name": "HarlanReevesModel", "children": []})
    joint_node_indices = {}
    for b in bone_order:
        ni = len(glb.nodes)
        joint_node_indices[b] = ni
        lt = fk.bone_local_t[b]
        glb.nodes.append({
            "name": b,
            "translation": [float(lt[0]), float(lt[1]), float(lt[2])],
            "rotation": [0.0, 0.0, 0.0, 1.0],
        })
    for b in bone_order:
        ni = joint_node_indices[b]
        p = bone_parents[b]
        if not p:
            glb.nodes[0]["children"].append(ni)
        else:
            glb.nodes[joint_node_indices[p]].setdefault("children", []).append(ni)

    ibms = np.zeros((len(bone_order), 16), dtype=np.float32)
    for i, b in enumerate(bone_order):
        m = np.eye(4, dtype=np.float32)
        p = bone_pos[b]
        m[0, 3], m[1, 3], m[2, 3] = -float(p[0]), -float(p[1]), -float(p[2])
        ibms[i] = m.T.reshape(16)
    ibm_acc = glb.add_accessor(ibms, 5126, "MAT4")
    glb.skins.append({
        "name": "HumanSkeleton",
        "inverseBindMatrices": ibm_acc,
        "joints": [joint_node_indices[b] for b in bone_order],
        "skeleton": joint_node_indices["Root"],
    })

    mesh_nodes = {}
    for nm, midx in [
        ("Body", m_body), ("Eyes", m_eyes), ("Eyebrows", m_brows),
        ("Eyelashes", m_lashes), ("Hair", m_hair),
        ("Outfit_LabCoat", m_coat), ("Outfit_Shoes", m_shoes), ("Spectacles", m_spec),
    ]:
        ni = len(glb.nodes)
        mesh_nodes[nm] = ni
        glb.nodes.append({"name": nm, "mesh": midx, "skin": 0})
        glb.nodes[0]["children"].append(ni)

    for anim in animations:
        time_acc = glb.add_accessor(anim["times"], 5126, "SCALAR", include_minmax=True)
        samplers, channels = [], []

        pt_acc = glb.add_accessor(anim["pelvis_translations"], 5126, "VEC3")
        samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": pt_acc})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": joint_node_indices["pelvis"], "path": "translation"}})

        for b, q_arr in anim["rotations"].items():
            q_acc = glb.add_accessor(q_arr, 5126, "VEC4")
            samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": q_acc})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": joint_node_indices[b], "path": "rotation"}})

        # Body has 2 morph targets [eyes_closed, smile_warm]; Eyelashes has 1 [eyes_closed]
        body_mw = anim["morph_weights"].reshape(-1).astype(np.float32)
        bw_acc = glb.add_accessor(body_mw, 5126, "SCALAR")
        samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": bw_acc})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": mesh_nodes["Body"], "path": "weights"}})

        lash_mw = anim["morph_weights"][:, 0].astype(np.float32)
        lw_acc = glb.add_accessor(lash_mw, 5126, "SCALAR")
        samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": lw_acc})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": mesh_nodes["Eyelashes"], "path": "weights"}})

        glb.animations.append({"name": anim["name"], "channels": channels, "samplers": samplers})

    glb.write(out_glb, scene_name="HarlanReeves")
    size_mb = os.path.getsize(out_glb) / (1024 * 1024)
    print(f"SUCCESS: Wrote {out_glb} ({size_mb:.2f} MB, {total_tris} tris, {len(bone_order)} bones, {len(animations)} animations)")


PRESETS = {
    "harlan_reeves": build_harlan_reeves,
}


def main():
    parser = argparse.ArgumentParser(description="Watney Protocol CC0 Human Character Rig Builder")
    parser.add_argument("--preset", default="harlan_reeves", choices=sorted(PRESETS.keys()))
    args = parser.parse_args()
    PRESETS[args.preset]()


if __name__ == "__main__":
    main()
