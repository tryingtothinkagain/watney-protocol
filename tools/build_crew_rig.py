#!/usr/bin/env python3
"""
Watney Protocol - Realistic Crew Character Rig & Animation Builder (CC0 Pipeline)

Builds a lean, realistic, Godot 4.7-ready rigged human character GLB from CC0 1.0
MakeHuman / MPFB2 assets (Dr. Tessa Lindholm: woman in her 30s, athletic astronaut
build, 1.68 m tall, eye height ~1.56 m, facing -Z, feet at y = 0.0).

Inputs (cached outside repo in %TEMP%/mh_cc0_work):
  - mpfb2/src/mpfb/data/ (CC0 base mesh hm08, macro/expression targets, game_engine rig/weights)
  - makehuman_system_assets_cc0.zip (CC0 skins, eyes, eyebrows, eyelashes, hair, clothes, shoes)

Outputs (in worktree game/assets/npc/):
  - tessa_rig.glb (self-contained glTF 2.0 binary with 53-bone skeleton, eyes_closed
    blendshape, 3 toggleable outfits, and 7 baked skeletal animations)
"""

import gzip
import io
import json
import math
import os
import struct
import zipfile
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(REPO_ROOT, "game", "assets", "npc")
OUT_GLB = os.path.join(OUT_DIR, "tessa_rig.glb")

TMP_CACHE = os.path.join(os.environ.get("TEMP", "/tmp"), "mh_cc0_work")
MPFB_DATA = os.path.join(TMP_CACHE, "mpfb2", "src", "mpfb", "data")
ASSETS_ZIP = os.path.join(TMP_CACHE, "makehuman_system_assets_cc0.zip")

TARGET_HEIGHT_M = 1.68


# ---------------------------------------------------------------------------
# Quaternion & Math Helpers (xyzw convention for glTF)
# ---------------------------------------------------------------------------
def quat_identity():
    return np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64)


def quat_from_euler_xyz(rx_deg, ry_deg, rz_deg):
    """Intrinsic/extrinsic XYZ Euler (degrees) -> unit quaternion [x, y, z, w]."""
    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    cx, sx = math.cos(rx * 0.5), math.sin(rx * 0.5)
    cy, sy = math.cos(ry * 0.5), math.sin(ry * 0.5)
    cz, sz = math.cos(rz * 0.5), math.sin(rz * 0.5)
    # q = qz * qy * qx (apply X, then Y, then Z in local frame)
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


def quat_slerp(q1, q2, t):
    q1 = q1 / max(np.linalg.norm(q1), 1e-12)
    q2 = q2 / max(np.linalg.norm(q2), 1e-12)
    dot = float(np.dot(q1, q2))
    if dot < 0.0:
        q2 = -q2
        dot = -dot
    if dot > 0.9995:
        res = q1 + t * (q2 - q1)
        return res / max(np.linalg.norm(res), 1e-12)
    theta = math.acos(min(1.0, max(-1.0, dot)))
    sin_t = math.sin(theta)
    a = math.sin((1.0 - t) * theta) / sin_t
    b = math.sin(t * theta) / sin_t
    return a * q1 + b * q2


def quat_conj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]], dtype=np.float64)


def quat_from_two_vectors(v_from, v_to):
    """Shortest-arc unit quaternion rotating unit vector v_from to v_to."""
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


def solve_arm_ik(fk, rots, pelvis_delta, side, target_world, pole_dir, hand_extra_euler=(0.0, 0.0, 0.0)):
    """
    Exact 2-bone analytical IK for left ('l') or right ('r') arm.
    Computes clean local quaternions for upperarm_<side> and lowerarm_<side> so
    hand_<side> hits target_world with natural anatomical elbow bend toward pole_dir.
    """
    clav = f"clavicle_{side}"
    ua = f"upperarm_{side}"
    la = f"lowerarm_{side}"
    hd = f"hand_{side}"

    g = fk.eval_global(rots, pelvis_delta)
    _, q_clav = g[clav]
    s_pos, _ = g[ua]

    v_ua_rest = fk.bone_local_t[la]  # shoulder -> elbow in rest
    v_la_rest = fk.bone_local_t[hd]  # elbow -> wrist in rest
    L1 = float(np.linalg.norm(v_ua_rest))
    L2 = float(np.linalg.norm(v_la_rest))

    to_t = target_world - s_pos
    dist = float(np.linalg.norm(to_t))
    d_min = abs(L1 - L2) + 0.02
    d_max = L1 + L2 - 0.008
    d = max(d_min, min(d_max, dist))
    dir_t = to_t / max(dist, 1e-8)

    a = (L1 * L1 + d * d - L2 * L2) / (2.0 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))

    p_vec = np.array(pole_dir, dtype=np.float64)
    bend = p_vec - float(np.dot(p_vec, dir_t)) * dir_t
    bn = float(np.linalg.norm(bend))
    if bn < 1e-6:
        bend = np.array([1.0 if side == "r" else -1.0, -0.5, 0.3])
        bend -= float(np.dot(bend, dir_t)) * dir_t
        bn = float(np.linalg.norm(bend))
    bend /= bn

    e_pos = s_pos + a * dir_t + h * bend

    # Shortest-arc upperarm global rotation
    q_ua_global = quat_from_two_vectors(v_ua_rest, e_pos - s_pos)
    # Apply subtle anatomical twist around upperarm axis to keep rest forearm natural
    la_after_ua = quat_rotate_vec(q_ua_global, v_la_rest)
    q_la_delta = quat_from_two_vectors(la_after_ua, target_world - e_pos)
    q_la_global = quat_mul(q_la_delta, q_ua_global)

    rots[ua] = quat_mul(quat_conj(q_clav), q_ua_global)
    rots[la] = quat_mul(quat_conj(q_ua_global), q_la_global)
    if any(abs(v) > 1e-4 for v in hand_extra_euler):
        rots[hd] = quat_from_euler_xyz(*hand_extra_euler)


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# OBJ & MakeHuman Loaders
# ---------------------------------------------------------------------------
def parse_obj(text):
    """Parse OBJ -> verts (N,3), uvs (M,2), faces list of [(vi, ti), ...]."""
    verts = []
    uvs = []
    faces = []
    for line in text.splitlines():
        if line.startswith("v "):
            p = line.split()
            verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("vt "):
            p = line.split()
            uvs.append((float(p[1]), 1.0 - float(p[2])))  # Flip V for glTF
        elif line.startswith("f "):
            toks = line.split()[1:]
            poly = []
            for tok in toks:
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
    """Parse MakeHuman .mhclo barycentric clothing/accessory binding file."""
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


def fit_mhclo_verts(mhclo, base_verts_dm, morph_delta_dm=None):
    """Compute fitted vertices (and optional morph delta) in MakeHuman dm space."""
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
    delta_out = np.zeros((n, 3), dtype=np.float64) if morph_delta_dm is not None else None

    for i, entry in enumerate(mhclo["verts"]):
        if entry[0] == "exact":
            v0 = entry[1]
            out[i] = base_verts_dm[v0]
            if delta_out is not None:
                delta_out[i] = morph_delta_dm[v0]
        else:
            _, v0, v1, v2, w0, w1, w2, dx, dy, dz = entry
            out[i] = (
                w0 * base_verts_dm[v0]
                + w1 * base_verts_dm[v1]
                + w2 * base_verts_dm[v2]
                + np.array([dx * sx, dy * sy, dz * sz])
            )
            if delta_out is not None:
                delta_out[i] = (
                    w0 * morph_delta_dm[v0]
                    + w1 * morph_delta_dm[v1]
                    + w2 * morph_delta_dm[v2]
                )
    return out, delta_out


def transfer_mhclo_weights(mhclo, base_weights, bone_to_idx):
    """Transfer base vertex skin weights to mhclo vertices -> (joints(N,4), weights(N,4))."""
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


# ---------------------------------------------------------------------------
# Mesh Processing (Triangulation, UV Splitting, Normals, Normal Push)
# ---------------------------------------------------------------------------
def compute_vertex_normals(verts, tris):
    """Smooth area-weighted vertex normals."""
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    normals = np.zeros_like(verts)
    np.add.at(normals, tris[:, 0], fn)
    np.add.at(normals, tris[:, 1], fn)
    np.add.at(normals, tris[:, 2], fn)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, np.maximum(lens, 1e-12))
    return normals


def build_indexed_mesh(verts, uvs, faces, joints, weights, morph_delta=None,
                       allowed_verts=None, normal_push_m=0.0):
    """
    Build clean glTF-ready indexed triangle mesh splitting UV seams cleanly.
    Returns dict with positions, normals, uvs, joints, weights, indices, and optional morph_delta.
    """
    # Triangulate quads/ngons and filter by allowed_verts
    raw_tris = []
    for poly in faces:
        if allowed_verts is not None:
            if not all(vi in allowed_verts for vi, _ in poly):
                continue
        for k in range(1, len(poly) - 1):
            raw_tris.append((poly[0], poly[k], poly[k + 1]))

    # Compute smooth normals on original shared vertex positions BEFORE UV splitting
    orig_tris = np.array([[a[0], b[0], c[0]] for a, b, c in raw_tris], dtype=np.int32)
    orig_normals = compute_vertex_normals(verts, orig_tris)

    pushed_verts = verts.copy()
    if abs(normal_push_m) > 1e-7:
        pushed_verts += orig_normals * normal_push_m

    pair_to_new = {}
    out_pos = []
    out_nrm = []
    out_uv = []
    out_jnt = []
    out_wgt = []
    out_morph = [] if morph_delta is not None else None
    out_idx = []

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
                if out_morph is not None:
                    out_morph.append(morph_delta[vi])
            out_idx.append(ni)

    result = {
        "positions": np.array(out_pos, dtype=np.float32),
        "normals": np.array(out_nrm, dtype=np.float32),
        "uvs": np.array(out_uv, dtype=np.float32),
        "joints": np.array(out_jnt, dtype=np.uint16),
        "weights": np.array(out_wgt, dtype=np.float32),
        "indices": np.array(out_idx, dtype=np.uint32),
    }
    if out_morph is not None:
        result["morph_delta"] = np.array(out_morph, dtype=np.float32)
    return result


# ---------------------------------------------------------------------------
# Custom Sculpted Shower Wrap (Fitted Charcoal Microfiber Bath Towel)
# ---------------------------------------------------------------------------
def build_shower_wrap_mesh(body_verts, body_joints, body_weights, bone_pos, allowed_bone_indices):
    """
    Build a clean, fitted, realistic Mars-hab charcoal waffle-weave bath towel wrap
    directly from Tessa's morphed torso/bust/pelvis/upper-thigh contour.
    Wraps snugly from upper chest (just below armpits, above bust) to mid-thigh,
    with a folded upper elastic band, natural subtle vertical drape folds, and zero clipping.
    Skinned strictly to torso/pelvis/thigh bones so raising arms never pulls the towel!
    """
    # Vertical bounds from skeleton joints
    pelvis_y = bone_pos["pelvis"][1]
    knee_y = bone_pos["calf_l"][1]
    shoulder_y = bone_pos["upperarm_l"][1]

    y_bot = pelvis_y - (pelvis_y - knee_y) * 0.54  # Mid-thigh
    y_top = shoulder_y - 0.058                      # Modest snug chest wrap right under armpits / well above bust

    # Filter body vertices in torso/thigh zone (exclude arms/hands!)
    n_rings = 34
    n_seg = 64

    # Measure smooth radial envelope of the body at each ring height
    body_only = body_verts[:13380]
    ring_ys = np.linspace(y_bot, y_top, n_rings)
    thetas = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)

    # Center axis (x=0, z=mean z of torso slice)
    ring_centers_z = np.zeros(n_rings)
    ring_radii = np.zeros((n_rings, n_seg))

    for ri, ry in enumerate(ring_ys):
        # Collect body verts in vertical band
        band = body_only[np.abs(body_only[:, 1] - ry) < 0.028]
        # Strictly exclude upper-arm/armpit skin in upper torso so towel hugs ribcage cleanly!
        frac = (ry - y_bot) / max(y_top - y_bot, 1e-5)
        max_x = 0.23 if frac < 0.52 else (0.195 - 0.045 * ((frac - 0.52) / 0.48))
        band = band[np.abs(band[:, 0]) < max_x]
        if len(band) < 12:
            band = body_only[np.abs(body_only[:, 1] - ry) < 0.055]
            band = band[np.abs(band[:, 0]) < 0.18]

        cz = float(np.median(band[:, 2]))
        ring_centers_z[ri] = cz

        dx = band[:, 0]
        dz = band[:, 2] - cz
        angs = np.arctan2(dz, dx) % (2.0 * math.pi)
        rads = np.sqrt(dx * dx + dz * dz)

        for si, th in enumerate(thetas):
            # Angular distance
            da = np.abs((angs - th + math.pi) % (2.0 * math.pi) - math.pi)
            near = rads[da < 0.22]
            if len(near) > 0:
                r = float(np.percentile(near, 96))
            else:
                r = 0.14
            ring_radii[ri, si] = r

    # Smooth center_z and radii vertically & angularly so towel drapes like real cloth (not skin-tight)
    for _ in range(3):
        ring_centers_z = np.convolve(np.pad(ring_centers_z, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        padded = np.pad(ring_radii, ((1, 1), (1, 1)), mode="wrap")
        padded[0] = padded[1]
        padded[-1] = padded[-2]
        ring_radii = (
            0.40 * padded[1:-1, 1:-1]
            + 0.15 * (padded[0:-2, 1:-1] + padded[2:, 1:-1])
            + 0.15 * (padded[1:-1, 0:-2] + padded[1:-1, 2:])
        )

    # Enforce natural towel drape: below hips, hang gently straight/slightly flared (bridging between thighs!)
    hip_idx = int(n_rings * 0.44)
    for ri in range(hip_idx - 1, -1, -1):
        # Gentle flare/drape from hip down to hem so it looks like a real wrapped towel, not leggings
        drape_floor = ring_radii[ri + 1] * 0.988
        ring_radii[ri] = np.maximum(ring_radii[ri], drape_floor)

    # Add clearance + subtle vertical towel folds + folded top hem band + front wrap overlap tuck
    verts = []
    uvs = []
    for ri, ry in enumerate(ring_ys):
        frac = ri / (n_rings - 1)
        cz = ring_centers_z[ri]
        # Base cloth thickness clearance: tighter at chest band (10 mm), softer drape at hem (18 mm)
        clearance = 0.011 + 0.010 * (1.0 - frac)
        # Folded upper band lip near top
        band_bump = 0.0055 * math.exp(-((frac - 0.96) / 0.045) ** 2)
        # Slight vertical drape pleat ripples (subtle, realistic)
        for si, th in enumerate(thetas):
            u = si / n_seg
            v = 1.0 - frac
            pleat = (
                0.0022 * math.sin(th * 7.0 + 0.4)
                + 0.0014 * math.cos(th * 11.0 - 0.9)
            ) * (1.0 - 0.55 * frac)
            # Subtle tucked overlap step on front-left (-Z is th = 1.5*pi)
            front_ang = (th - 1.42 * math.pi + math.pi) % (2.0 * math.pi) - math.pi
            overlap = 0.0045 * (1.0 / (1.0 + math.exp(-front_ang * 14.0))) * math.exp(-(front_ang * 2.5) ** 2)
            r = ring_radii[ri, si] + clearance + band_bump + pleat + overlap
            x = r * math.cos(th)
            z = cz + r * math.sin(th)
            verts.append((x, ry, z))
            uvs.append((u * 2.5, v * 1.4))

    # Add inner lip ring at top & bottom so towel has real fabric thickness (no razor-thin paper edge!)
    top_inner_start = len(verts)
    for si, th in enumerate(thetas):
        r_in = max(0.04, ring_radii[-1, si] + 0.002)
        verts.append((r_in * math.cos(th), y_top - 0.010, ring_centers_z[-1] + r_in * math.sin(th)))
        uvs.append((si / n_seg * 2.5, 0.0))

    bot_inner_start = len(verts)
    for si, th in enumerate(thetas):
        r_in = max(0.04, ring_radii[0, si] + 0.004)
        verts.append((r_in * math.cos(th), y_bot + 0.012, ring_centers_z[0] + r_in * math.sin(th)))
        uvs.append((si / n_seg * 2.5, 1.4))

    verts_arr = np.array(verts, dtype=np.float64)
    uvs_arr = np.array(uvs, dtype=np.float64)

    # Build quad faces (outward-facing CCW when viewed from outside)
    # Note: as th increases from 0 (+X) to pi/2 (+Z), moving clockwise around +Y -> so flip winding!
    faces = []
    for ri in range(n_rings - 1):
        for si in range(n_seg):
            s_next = (si + 1) % n_seg
            a = ri * n_seg + si
            b = ri * n_seg + s_next
            c = (ri + 1) * n_seg + s_next
            d = (ri + 1) * n_seg + si
            faces.append([(a, a), (d, d), (c, c), (b, b)])

    # Top folded lip cap
    top_outer = (n_rings - 1) * n_seg
    for si in range(n_seg):
        s_next = (si + 1) % n_seg
        a = top_outer + si
        b = top_outer + s_next
        c = top_inner_start + s_next
        d = top_inner_start + si
        faces.append([(a, a), (d, d), (c, c), (b, b)])

    # Bottom hem inward return
    for si in range(n_seg):
        s_next = (si + 1) % n_seg
        a = bot_inner_start + si
        b = bot_inner_start + s_next
        c = s_next
        d = si
        faces.append([(a, a), (d, d), (c, c), (b, b)])

    # Analytical torso-spine skinning by vertical height:
    # Top chest rings bind 100% to spine_03 so towel NEVER slips below chest when leaning forward!
    b_pelvis = allowed_bone_indices["pelvis"]
    b_s1 = allowed_bone_indices["spine_01"]
    b_s2 = allowed_bone_indices["spine_02"]
    b_s3 = allowed_bone_indices["spine_03"]
    b_tl = allowed_bone_indices["thigh_l"]
    b_tr = allowed_bone_indices["thigh_r"]

    n_v = len(verts_arr)
    w_joints = np.zeros((n_v, 4), dtype=np.uint16)
    w_weights = np.zeros((n_v, 4), dtype=np.float32)

    for i in range(n_v):
        vx, vy, _ = verts_arr[i]
        frac = float(np.clip((vy - y_bot) / max(y_top - y_bot, 1e-5), 0.0, 1.0))
        if frac >= 0.62:
            # Upper chest & bust: rigid spine_03 (zero sag, zero arm-pull)
            pairs = [(b_s3, 1.0)]
        elif frac >= 0.44:
            t = (frac - 0.44) / 0.18
            pairs = [(b_s3, t), (b_s2, 1.0 - t)]
        elif frac >= 0.28:
            t = (frac - 0.28) / 0.16
            pairs = [(b_s2, t), (b_s1, 0.5 * (1.0 - t)), (b_pelvis, 0.5 * (1.0 - t))]
        else:
            # Hip & lower skirt drape: pelvis with gentle thigh follow at hem
            t_hem = (0.28 - frac) / 0.28
            th_w = 0.28 * t_hem
            if vx < -0.02:
                pairs = [(b_pelvis, 1.0 - th_w), (b_tl, th_w)]
            elif vx > 0.02:
                pairs = [(b_pelvis, 1.0 - th_w), (b_tr, th_w)]
            else:
                pairs = [(b_pelvis, 1.0 - th_w), (b_tl, 0.5 * th_w), (b_tr, 0.5 * th_w)]
        s = sum(w for _, w in pairs)
        for k, (bj, bw) in enumerate(pairs[:4]):
            w_joints[i, k] = bj
            w_weights[i, k] = bw / s

    return build_indexed_mesh(verts_arr, uvs_arr, faces, w_joints, w_weights)


# ---------------------------------------------------------------------------
# Realistic PBR Texture Bakers (2048/1024 Albedo + Normal + ORM)
# ---------------------------------------------------------------------------
def img_to_png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def img_to_jpeg_bytes(img, quality=93):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, subsampling=0)
    return buf.getvalue()


def smooth_noise_2d(rng, size, grid):
    """Smooth bilinearly-upsampled zero-mean noise in [-1, 1]."""
    base = rng.uniform(-1.0, 1.0, (grid, grid)).astype(np.float32)
    im = Image.fromarray(((base * 0.5 + 0.5) * 255.0).astype(np.uint8), "L")
    up = im.resize((size, size), Image.Resampling.BICUBIC)
    return (np.asarray(up, dtype=np.float32) / 255.0) * 2.0 - 1.0


def height_to_normal_rgb(h, strength=1.0):
    """Convert 2D float heightfield to tangent-space RGB normal map in [0, 255]."""
    dh_dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * (0.5 * strength)
    dh_dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * (0.5 * strength)
    nx = -dh_dx
    ny = -dh_dy
    nz = np.ones_like(h, dtype=np.float32)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    return np.stack([
        (nx / nl * 0.5 + 0.5) * 255.0,
        (ny / nl * 0.5 + 0.5) * 255.0,
        (nz / nl * 0.5 + 0.5) * 255.0,
    ], axis=-1)


def blend_normals_udn(base_rgb, detail_rgb, detail_weight=0.55):
    """UDN tangent-space normal blend of two [0, 255] RGB normal maps."""
    b = (base_rgb.astype(np.float32) / 255.0) * 2.0 - 1.0
    d = (detail_rgb.astype(np.float32) / 255.0) * 2.0 - 1.0
    nx = b[:, :, 0] + d[:, :, 0] * detail_weight
    ny = b[:, :, 1] + d[:, :, 1] * detail_weight
    nz = np.maximum(b[:, :, 2], 0.15)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    return np.clip(np.stack([
        (nx / nl * 0.5 + 0.5) * 255.0,
        (ny / nl * 0.5 + 0.5) * 255.0,
        (nz / nl * 0.5 + 0.5) * 255.0,
    ], axis=-1), 0, 255)


def make_orm_png(ao, roughness, metallic=None):
    """Pack glTF ORM texture: R=AO, G=Roughness, B=Metallic (0..1 floats)."""
    r = np.clip(ao * 255.0, 0, 255).astype(np.uint8)
    g = np.clip(roughness * 255.0, 0, 255).astype(np.uint8)
    if metallic is None:
        b = np.zeros_like(r)
    else:
        b = np.clip(metallic * 255.0, 0, 255).astype(np.uint8)
    return img_to_png_bytes(Image.fromarray(np.stack([r, g, b], axis=-1), "RGB"))


def rasterize_body_3d_map(morphed_m, base_uvs, base_faces, body_vert_set, size=512, out_size=2048):
    """
    Rasterize normalized 3D coordinates (X, Y, Z) of the body mesh into UV space
    so anatomical skin tonal variation, pores, lips, freckles, and roughness masks
    align with millimeter precision across the 2048x2048 MakeHuman body UV layout.
    """
    x_min, x_max = -0.78, 0.78
    y_min, y_max = 0.0, 1.72
    z_min, z_max = -0.32, 0.22

    pos_img = Image.new("RGB", (size, size), (0, 0, 0))
    cov_img = Image.new("L", (size, size), 0)
    dp = ImageDraw.Draw(pos_img)
    dc = ImageDraw.Draw(cov_img)

    for poly in base_faces:
        if any(vi not in body_vert_set for vi, _ in poly):
            continue
        pts_uv = [(base_uvs[ti][0] * (size - 1), base_uvs[ti][1] * (size - 1)) for _, ti in poly]
        # Skip huge wrap-around seam triangles if any
        us = [p[0] for p in pts_uv]
        vs = [p[1] for p in pts_uv]
        if max(us) - min(us) > size * 0.35 or max(vs) - min(vs) > size * 0.35:
            continue
        c3 = np.mean([morphed_m[vi] for vi, _ in poly], axis=0)
        rx = int(np.clip((c3[0] - x_min) / (x_max - x_min) * 255.0, 0, 255))
        ry = int(np.clip((c3[1] - y_min) / (y_max - y_min) * 255.0, 0, 255))
        rz = int(np.clip((c3[2] - z_min) / (z_max - z_min) * 255.0, 0, 255))
        dp.polygon(pts_uv, fill=(rx, ry, rz))
        dc.polygon(pts_uv, fill=255)

    arr = np.array(pos_img, dtype=np.uint8, copy=True)
    cov = np.array(cov_img, dtype=np.uint8, copy=True) > 0
    for _ in range(12):
        uncov = ~cov
        if not np.any(uncov):
            break
        for shift_y, shift_x in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c_sh = np.roll(np.roll(cov, shift_y, axis=0), shift_x, axis=1)
            fill_mask = uncov & c_sh
            if np.any(fill_mask):
                a_sh = np.roll(np.roll(arr, shift_y, axis=0), shift_x, axis=1)
                arr[fill_mask] = a_sh[fill_mask]
                cov[fill_mask] = True
                uncov = ~cov

    smooth_img = Image.fromarray(arr, "RGB").filter(ImageFilter.GaussianBlur(1.8))
    up_img = smooth_img.resize((out_size, out_size), Image.Resampling.BILINEAR)
    u = np.asarray(up_img, dtype=np.float32) / 255.0
    wx = x_min + u[:, :, 0] * (x_max - x_min)
    wy = y_min + u[:, :, 1] * (y_max - y_min)
    wz = z_min + u[:, :, 2] * (z_max - z_min)
    return wx, wy, wz


def make_skin_textures(zf, morphed_m, base_uvs, base_faces, body_vert_set, landmarks):
    """
    2048x2048 Realistic Skin PBR (Albedo JPEG + Micro-Normal PNG + ORM PNG):
    - Blends native 2048^2 MakeHuman young_caucasian_female2 (78%) + middleage_caucasian_female (22%)
    - 3D-projected anatomical tonal warmth (cheeks, nose tip, ears, lips, eyelids, clavicles, knuckles, knees)
    - Subtle Scandinavian freckles across nose bridge & upper cheekbones
    - Multi-scale organic melanin/hemoglobin skin mottling (eliminates plastic/mannequin uniformity)
    - 2048^2 dermal pore + skin micro-grain + vertical lip-crease tangent-space normal map
    - Anatomically accurate roughness map (glossy lips 0.28, T-zone/nose 0.40, cheeks 0.50, body 0.60, nails 0.22)
    """
    size = 2048
    im1 = Image.open(io.BytesIO(zf.read("skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png"))).convert("RGB")
    im2 = Image.open(io.BytesIO(zf.read("skins/middleage_caucasian_female/middleage_lightskinned_female_diffuse.png"))).convert("RGB")
    if im1.size != (size, size):
        im1 = im1.resize((size, size), Image.Resampling.LANCZOS)
    if im2.size != (size, size):
        im2 = im2.resize((size, size), Image.Resampling.LANCZOS)

    a1 = np.asarray(im1, dtype=np.float32)
    a2 = np.asarray(im2, dtype=np.float32)
    alb = a1 * 0.78 + a2 * 0.22

    # Project 3D coordinates into 2048^2 UV space
    wx, wy, wz = rasterize_body_3d_map(morphed_m, base_uvs, base_faces, body_vert_set, size=512, out_size=size)
    ax = np.abs(wx)

    eye_y = landmarks["eye_y"]
    eye_z = landmarks["eye_z"]
    mouth_y = eye_y - 0.062
    nose_y = eye_y - 0.028
    forehead_y = eye_y + 0.048
    head_mask = np.clip((wy - (eye_y - 0.135)) / 0.03, 0.0, 1.0)
    front_face = head_mask * np.clip((-wz - (-eye_z - 0.035)) / 0.035, 0.0, 1.0)

    # Precise Gaussian anatomical region masks in 3D space
    def gauss3(x0, y0, z0, sx, sy, sz, sym_x=False):
        dx = (ax - x0) if sym_x else (wx - x0)
        return np.exp(-0.5 * ((dx / sx) ** 2 + ((wy - y0) / sy) ** 2 + ((wz - z0) / sz) ** 2))

    # Lips (subtle natural rosy-mauve + sheen)
    m_lips = gauss3(0.0, mouth_y, eye_z - 0.015, 0.026, 0.010, 0.022)
    # Nose bridge & tip warmth + T-zone oiliness
    m_nose = gauss3(0.0, nose_y, eye_z - 0.024, 0.017, 0.026, 0.026)
    m_tzone = np.clip(
        m_nose + 0.85 * gauss3(0.0, forehead_y, eye_z - 0.010, 0.048, 0.028, 0.030)
        + 0.65 * gauss3(0.0, mouth_y - 0.024, eye_z - 0.010, 0.024, 0.016, 0.024),
        0.0, 1.0,
    )
    # Cheekbones / malar flush (warm peach-rose)
    m_cheeks = gauss3(0.042, eye_y - 0.024, eye_z - 0.008, 0.028, 0.022, 0.030, sym_x=True)
    # Upper eyelid & under-eye subtle orbital depth (breaks doll-like flatness around eyes)
    m_orbit = gauss3(0.032, eye_y + 0.006, eye_z - 0.004, 0.022, 0.013, 0.022, sym_x=True)
    # Ears (delicate translucent warmth)
    m_ears = gauss3(0.078, eye_y - 0.012, eye_z + 0.075, 0.020, 0.036, 0.032, sym_x=True)
    # Collarbones, knees, elbows, hands/knuckles subtle vascular warmth
    m_clavicle = gauss3(0.055, landmarks["neck_y"] - 0.048, -0.045, 0.065, 0.022, 0.040, sym_x=True)
    m_knees = gauss3(0.088, landmarks["knee_y"], -0.020, 0.048, 0.045, 0.055, sym_x=True)
    m_elbows = gauss3(landmarks["elbow_x"], landmarks["elbow_y"], 0.025, 0.045, 0.042, 0.045, sym_x=True)
    m_hands = np.clip((ax - (landmarks["wrist_x"] - 0.02)) / 0.06, 0.0, 1.0) * np.exp(-0.5 * ((wy - landmarks["wrist_y"]) / 0.14) ** 2)

    # Multi-scale organic melanin/hemoglobin skin mottling (deterministic seed)
    rng = np.random.default_rng(134)
    n_macro = smooth_noise_2d(rng, size, 48)
    n_med = smooth_noise_2d(rng, size, 160)
    n_fine = smooth_noise_2d(rng, size, 512)
    mottle_r = 1.0 + 0.022 * n_macro + 0.014 * n_med + 0.008 * n_fine
    mottle_g = 1.0 + 0.014 * n_macro - 0.010 * n_med + 0.006 * n_fine
    mottle_b = 1.0 - 0.012 * n_macro - 0.014 * n_med + 0.005 * n_fine

    alb[:, :, 0] *= mottle_r * 0.945
    alb[:, :, 1] *= mottle_g * 0.928
    alb[:, :, 2] *= mottle_b * 0.912

    # Natural rosy warmth on cheeks, nose tip, ears, subtle joints (never sunburned!)
    warmth = np.clip(0.46 * m_cheeks + 0.30 * m_nose + 0.36 * m_ears + 0.11 * m_knees + 0.12 * m_elbows + 0.14 * m_hands, 0.0, 1.0)
    alb[:, :, 0] = alb[:, :, 0] * (1.0 + 0.052 * warmth)
    alb[:, :, 1] = alb[:, :, 1] * (1.0 - 0.026 * warmth)
    alb[:, :, 2] = alb[:, :, 2] * (1.0 - 0.038 * warmth)

    # Subtle orbital eyelid shading & collarbone shadow contour
    shade_orbit = 1.0 - 0.068 * m_orbit - 0.035 * m_clavicle
    alb[:, :, 0] *= (1.0 - 0.042 * m_orbit - 0.025 * m_clavicle)
    alb[:, :, 1] *= shade_orbit
    alb[:, :, 2] *= shade_orbit

    # Natural healthy lip color (muted warm rose, zero lipstick gloss/neon)
    lip_blend = np.clip(m_lips * 0.50, 0.0, 0.52)
    alb[:, :, 0] = alb[:, :, 0] * (1.0 - lip_blend) + 168.0 * lip_blend
    alb[:, :, 1] = alb[:, :, 1] * (1.0 - lip_blend) + 106.0 * lip_blend
    alb[:, :, 2] = alb[:, :, 2] * (1.0 - lip_blend) + 100.0 * lip_blend

    # Subtle Scandinavian freckles across nose bridge & upper cheekbones
    freckle_zone = np.clip(0.85 * m_nose + 0.72 * m_cheeks, 0.0, 1.0) * front_face
    f_noise = smooth_noise_2d(rng, size, 384)
    f_spots = np.clip((f_noise - 0.54) * 4.8, 0.0, 1.0) * freckle_zone
    alb[:, :, 0] *= (1.0 - 0.08 * f_spots)
    alb[:, :, 1] *= (1.0 - 0.15 * f_spots)
    alb[:, :, 2] *= (1.0 - 0.20 * f_spots)

    albedo_img = Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), "RGB")

    # 1024^2 Tangent-Space Skin Micro-Normal (crisp dermal pores + lip creases, compact PNG)
    lum = (0.299 * alb[:, :, 0] + 0.587 * alb[:, :, 1] + 0.114 * alb[:, :, 2]) / 255.0
    lum_blur = np.asarray(
        Image.fromarray(np.clip(lum * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4.0)),
        dtype=np.float32,
    ) / 255.0
    hp_scan = (lum - lum_blur) * 1.45

    pore_hi = rng.normal(0.0, 0.36, (size, size)).astype(np.float32)
    pore_hi_blur = np.asarray(
        Image.fromarray(np.clip((pore_hi * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),
        dtype=np.float32,
    ) / 255.0 - 0.5
    pore_med = smooth_noise_2d(rng, size, 512) * 0.22
    pore_amp = 0.26 + 0.44 * m_tzone + 0.32 * m_cheeks + 0.16 * front_face

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    lip_creases = np.sin(xx * 0.42 + n_med * 3.5) * 0.25 * m_lips

    h_skin = hp_scan + (pore_hi_blur * 1.15 + pore_med) * pore_amp + lip_creases
    nrm_rgb = height_to_normal_rgb(h_skin, strength=1.60)
    nrm_img = Image.fromarray(np.clip(nrm_rgb, 0, 255).astype(np.uint8), "RGB").resize((1024, 1024), Image.Resampling.LANCZOS)

    # 1024^2 Skin ORM (R=AO subtle crease depth, G=anatomical roughness, B=0)
    rough = np.full((size, size), 0.60, dtype=np.float32)
    rough -= 0.09 * front_face
    rough -= 0.10 * m_tzone
    rough -= 0.04 * m_cheeks
    rough = rough * (1.0 - m_lips) + 0.28 * m_lips
    rough += 0.028 * n_fine + 0.016 * n_med
    rough = np.clip(rough, 0.24, 0.72)

    ao = np.clip(0.96 + hp_scan * 0.35 - 0.10 * m_orbit - 0.05 * m_clavicle, 0.72, 1.0)
    ao_1k = np.asarray(Image.fromarray(np.clip(ao * 255.0, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    rough_1k = np.asarray(Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    return img_to_jpeg_bytes(albedo_img, quality=93), img_to_png_bytes(nrm_img), make_orm_png(ao_1k, rough_1k)


def make_eye_texture(zf):
    """
    1024x1024 Lifelike Scandinavian Blue-Grey Iris & Natural Sclera from CC0 grey_eye.png:
    - Exact measured twin iris centers at (723.3, 302.8) and (300.3, 718.3)
    - Crisp dark limbal ring, fine radial iris stroma fibers, subtle warm amber inner collarette
    - Lifted natural sclera (breaks dim flat look) + delicate upper-eyelid shadow & warm outer corners
    """
    im = Image.open(io.BytesIO(zf.read("eyes/materials/grey_eye.png"))).convert("RGB")
    if im.size != (1024, 1024):
        im = im.resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)

    # Gently lift slightly dim MakeHuman sclera to crisp realistic off-white
    out = arr.copy()
    out[:, :, 0] = np.clip(out[:, :, 0] * 1.18 + 6.0, 0, 255)
    out[:, :, 1] = np.clip(out[:, :, 1] * 1.17 + 5.0, 0, 255)
    out[:, :, 2] = np.clip(out[:, :, 2] * 1.16 + 4.0, 0, 255)

    # Enhance both iris regions with crisp optical detail
    for cx, cy in ((723.3, 302.8), (300.3, 718.3)):
        dx = xx - cx
        dy = yy - cy
        rr = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)

        # Radial stroma fibers (multi-frequency crisp iris spokes)
        fibers = (
            0.50 * np.sin(ang * 42.0 + np.sin(ang * 7.0) * 0.8)
            + 0.32 * np.sin(ang * 86.0 - rr * 0.08)
            + 0.18 * np.cos(ang * 134.0 + rr * 0.14)
        )
        m_pupil = np.clip((33.5 - rr) / 4.5, 0.0, 1.0)
        m_iris = np.clip((rr - 30.0) / 5.0, 0.0, 1.0) * np.clip((116.0 - rr) / 7.0, 0.0, 1.0)
        m_collarette = np.exp(-0.5 * ((rr - 46.0) / 11.0) ** 2) * m_iris
        m_limbal = np.exp(-0.5 * ((rr - 110.0) / 7.5) ** 2)
        m_sclera = np.clip((rr - 118.0) / 14.0, 0.0, 1.0) * np.clip((260.0 - rr) / 50.0, 0.0, 1.0)

        # Deep natural Nordic slate-grey-blue iris stroma (muted, lifelike, never bright neon cyan)
        iris_r = np.clip(58.0 + 28.0 * (fibers * 0.5 + 0.5) + 28.0 * m_collarette, 0, 255)
        iris_g = np.clip(72.0 + 34.0 * (fibers * 0.5 + 0.5) + 22.0 * m_collarette, 0, 255)
        iris_b = np.clip(84.0 + 38.0 * (fibers * 0.5 + 0.5) - 4.0 * m_collarette, 0, 255)

        blend = m_iris * 0.76
        out[:, :, 0] = out[:, :, 0] * (1.0 - blend) + iris_r * blend
        out[:, :, 1] = out[:, :, 1] * (1.0 - blend) + iris_g * blend
        out[:, :, 2] = out[:, :, 2] * (1.0 - blend) + iris_b * blend

        # Crisp dark slate-charcoal limbal ring separating iris from sclera
        limbal_darken = 1.0 - 0.56 * m_limbal
        out[:, :, 0] *= limbal_darken
        out[:, :, 1] *= (1.0 - 0.52 * m_limbal)
        out[:, :, 2] *= (1.0 - 0.46 * m_limbal)

        # Pure deep optical pupil
        out[:, :, 0] *= (1.0 - 0.94 * m_pupil)
        out[:, :, 1] *= (1.0 - 0.94 * m_pupil)
        out[:, :, 2] *= (1.0 - 0.94 * m_pupil)

        # Delicate ambient sclera outer corner warmth & soft eyelid shadow near upper rim
        outer_sclera = np.clip((rr - 140.0) / 68.0, 0.0, 1.0) * m_sclera
        upper_lid = np.clip(((dx - dy) * 0.707 - 35.0) / 95.0, 0.0, 1.0) * np.clip((210.0 - rr) / 60.0, 0.0, 1.0)
        out[:, :, 0] *= (1.0 - 0.03 * outer_sclera - 0.14 * upper_lid)
        out[:, :, 1] *= (1.0 - 0.07 * outer_sclera - 0.16 * upper_lid)
        out[:, :, 2] *= (1.0 - 0.09 * outer_sclera - 0.15 * upper_lid)

    return img_to_jpeg_bytes(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB"), quality=95)


def make_hair_textures(zf):
    """
    2048x2048 Natural Dark-Blonde / Honey-Ash-Brown Ponytail Hair (Albedo RGBA + 1024 Normal + 1024 ORM):
    - Multi-strand tonal variation (richer darker roots near top V, sunlit honey-ash highlights along shafts)
    - Softer feathered hairline alpha profile
    - Strand-aligned tangent-space normal map + anisotropic-like roughness variation (0.36..0.56)
    """
    size = 2048
    im = Image.open(io.BytesIO(zf.read("hair/ponytail01/ponytail01_diffuse.png"))).convert("RGBA")
    if im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)

    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    alpha = arr[:, :, 3]

    # Strand-coherent multi-tone variation (strands run vertically along Y in ponytail01 UV)
    rng = np.random.default_rng(34)
    col_var = rng.normal(0.0, 1.0, (1, 512)).astype(np.float32)
    col_var_2k = np.asarray(
        Image.fromarray(np.clip((col_var * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L").resize((size, 1), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0 * 2.0 - 1.0
    col_fine = rng.normal(0.0, 0.35, (1, size)).astype(np.float32)

    yy = np.linspace(0.0, 1.0, size, dtype=np.float32)[:, None]
    # Darker roots near scalp (top & very base), warmer golden-ash mid-shafts
    root_darken = 0.78 + 0.24 * np.clip((yy - 0.08) / 0.30, 0.0, 1.0)
    strand_tone = np.clip(lum * (1.0 + 0.14 * col_var_2k + 0.07 * col_fine) * root_darken, 0.0, 1.15)

    out = np.empty((size, size, 4), dtype=np.float32)
    # Natural Scandinavian dark-blonde / honey-ash-brown
    out[:, :, 0] = np.clip((strand_tone ** 0.86) * 184.0 + 16.0, 0, 255)
    out[:, :, 1] = np.clip((strand_tone ** 0.92) * 144.0 + 12.0, 0, 255)
    out[:, :, 2] = np.clip((strand_tone ** 0.99) * 98.0 + 9.0, 0, 255)
    # Clean crisp alpha with slightly softer hairline fringe for alpha-hash / alpha-scissor
    out[:, :, 3] = np.clip(alpha * 1.06, 0, 255)

    albedo_png = img_to_png_bytes(Image.fromarray(out.astype(np.uint8), "RGBA"))

    # 1024^2 Strand-aligned tangent-space normal map + ORM
    ns = 1024
    lum_1k = np.asarray(
        Image.fromarray(np.clip(strand_tone * 220.0, 0, 255).astype(np.uint8), "L").resize((ns, ns), Image.Resampling.LANCZOS),
        dtype=np.float32,
    ) / 255.0
    # Fine vertical strand grooves
    xx_1k = np.linspace(0.0, 1.0, ns, dtype=np.float32)[None, :]
    strand_grooves = 0.20 * np.sin(xx_1k * 2.0 * math.pi * 240.0) + 0.12 * np.sin(xx_1k * 2.0 * math.pi * 410.0)
    h_hair = lum_1k * 1.15 + strand_grooves
    nrm_rgb = height_to_normal_rgb(h_hair, strength=2.2)
    nrm_png = img_to_png_bytes(Image.fromarray(np.clip(nrm_rgb, 0, 255).astype(np.uint8), "RGB"))

    # ORM: silky natural hair roughness (0.36 on bright sunlit strand crests, 0.56 in deep recesses)
    rough_1k = np.clip(0.56 - 0.20 * lum_1k, 0.34, 0.60)
    ao_1k = np.clip(0.58 + 0.42 * lum_1k, 0.45, 1.0)
    return albedo_png, nrm_png, make_orm_png(ao_1k, rough_1k)


def make_eyebrow_texture(zf):
    """
    1024x1024 Finely Feathered Individual-Strand Eyebrows:
    - Uses CC0 eyebrow001.png silhouette mask, then synthesizes individual angled ash-brown hair fibers
      matching Tessa's dark-blonde hair tone with feathered inner brow & tapered outer tail (zero blocky slab!)
    """
    size = 1024
    im = Image.open(io.BytesIO(zf.read("eyebrows/eyebrow001/eyebrow001.png"))).convert("RGBA")
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    orig_alpha = arr[:, :, 3] / 255.0

    # Boost soft MakeHuman brow alpha into natural full-bodied density while keeping silky feathered edges
    boosted_sil = np.clip((orig_alpha ** 0.72) * 1.48, 0.0, 1.0)
    soft_sil = np.asarray(
        Image.fromarray(np.clip(boosted_sil * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(2.2)),
        dtype=np.float32,
    ) / 255.0

    # Synthesize natural flowing brow hair strokes following brow arch
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / size
    v = yy / size
    tilt = 0.50 + 0.60 * np.abs(u - 0.5)
    coord = (u * 165.0 - v * 105.0 * tilt)
    rng = np.random.default_rng(77)
    wobble = smooth_noise_2d(rng, size, 64) * 1.6
    hairs_a = 0.5 + 0.5 * np.sin((coord + wobble) * 1.75)
    hairs_b = 0.5 + 0.5 * np.sin((coord * 1.42 - v * 26.0 - wobble * 0.7) * 1.85)
    strand_mask = np.clip(np.maximum(hairs_a ** 1.25, hairs_b ** 1.55), 0.0, 1.0)

    # Rich soft center core + cleanly feathered individual hair edges (zero stipple under ALPHA blend!)
    feathered_alpha = np.clip(soft_sil * (0.62 + 0.48 * strand_mask), 0.0, 1.0)
    feathered_alpha = np.clip(feathered_alpha * 0.94, 0.0, 1.0)

    # Warm medium ash-brown brow tone matching her dark-blonde / honey-ash hair
    tone = 0.74 + 0.34 * strand_mask
    out = np.empty((size, size, 4), dtype=np.float32)
    out[:, :, 0] = np.clip(86.0 * tone, 0, 255)
    out[:, :, 1] = np.clip(66.0 * tone, 0, 255)
    out[:, :, 2] = np.clip(48.0 * tone, 0, 255)
    out[:, :, 3] = np.clip(feathered_alpha * 255.0, 0, 255)
    return img_to_png_bytes(Image.fromarray(out.astype(np.uint8), "RGBA"))


def make_eyelash_texture(zf):
    """1024x1024 Delicate Tapered Warm-Brown Eyelashes (no clumpy black mascara)."""
    size = 1024
    im = Image.open(io.BytesIO(zf.read("eyelashes/eyelashes01/eyelashes01.png"))).convert("RGBA")
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.45 + 62.0, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.45 + 48.0, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.45 + 36.0, 0, 255)
    # Clean feathered lash tips
    arr[:, :, 3] = np.clip((arr[:, :, 3] - 28.0) * 1.12, 0, 255)
    return img_to_png_bytes(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def rasterize_component_mask(uvs, faces, face_labels, size=1024):
    """Rasterize face label IDs (1..K) into a UV image mask with dilation to prevent seam bleed."""
    mask_img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask_img)
    for poly, lbl in zip(faces, face_labels):
        pts = [(uvs[ti][0] * (size - 1), uvs[ti][1] * (size - 1)) for _, ti in poly]
        draw.polygon(pts, fill=int(lbl))
    arr = np.asarray(mask_img, dtype=np.uint8)
    for _ in range(12):
        zero = arr == 0
        if not np.any(zero):
            break
        shifted = np.maximum.reduce([
            np.roll(arr, 1, axis=0),
            np.roll(arr, -1, axis=0),
            np.roll(arr, 1, axis=1),
            np.roll(arr, -1, axis=1),
        ])
        arr = np.where(zero, shifted, arr)
    return arr


def rasterize_scalar_field(uvs, faces, face_vals, vmin, vmax, size=512, out_size=2048):
    """Rasterize a continuous per-face scalar (e.g., 3D Y height) into UV space for trim/hem/collar details."""
    img = Image.new("L", (size, size), 0)
    cov = Image.new("L", (size, size), 0)
    di = ImageDraw.Draw(img)
    dc = ImageDraw.Draw(cov)
    inv = 1.0 / max(vmax - vmin, 1e-6)
    for poly, val in zip(faces, face_vals):
        pts = [(uvs[ti][0] * (size - 1), uvs[ti][1] * (size - 1)) for _, ti in poly]
        v8 = int(np.clip((val - vmin) * inv * 255.0, 0, 255))
        di.polygon(pts, fill=v8)
        dc.polygon(pts, fill=255)
    arr = np.array(img, dtype=np.uint8, copy=True)
    c = np.array(cov, dtype=np.uint8, copy=True) > 0
    for _ in range(10):
        u = ~c
        if not np.any(u):
            break
        for sy, sx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cs = np.roll(np.roll(c, sy, axis=0), sx, axis=1)
            fm = u & cs
            if np.any(fm):
                arr[fm] = np.roll(np.roll(arr, sy, axis=0), sx, axis=1)[fm]
                c[fm] = True
                u = ~c
    up = Image.fromarray(arr, "L").filter(ImageFilter.GaussianBlur(1.2)).resize((out_size, out_size), Image.Resampling.BILINEAR)
    return vmin + (np.asarray(up, dtype=np.float32) / 255.0) * (vmax - vmin)


def make_sleepwear_textures(zf, obj_verts, obj_uvs, obj_faces):
    """
    2048x2048 Real-World Mars Hab Sleepwear (female_casualsuit02):
    - Heather slate-grey cotton-jersey knit tee (multi-tone melange knit flecks, fine jersey rib
      striations, ribbed crew neckline, double-needle hem & sleeve-cuff stitch lines)
    - Dark navy woven athletic sleep shorts (stitched ribbed elastic waistband, twill weave, hem seams)
    - 1024^2 blended CC0 cloth-fold + cotton-knit/twill micro-normal map
    - 1024^2 ORM (AO + matte fabric roughness 0.84..0.94)
    """
    size = 2048
    adj = defaultdict(set)
    for poly in obj_faces:
        for i in range(len(poly)):
            a, b = poly[i][0], poly[(i + 1) % len(poly)][0]
            adj[a].add(b)
            adj[b].add(a)
    comp_id = np.full(len(obj_verts), -1, dtype=np.int32)
    comp_max_y = {}
    cid = 0
    for i in range(len(obj_verts)):
        if comp_id[i] != -1:
            continue
        stack = [i]
        ys = []
        while stack:
            u = stack.pop()
            if comp_id[u] != -1:
                continue
            comp_id[u] = cid
            ys.append(obj_verts[u, 1])
            for nb in adj[u]:
                if comp_id[nb] == -1:
                    stack.append(nb)
        comp_max_y[cid] = max(ys)
        cid += 1

    # Detect exact open neckline boundary edges on the tee so collar ribbing hugs ONLY the crew-neck trim
    edge_counts = defaultdict(int)
    for poly in obj_faces:
        if comp_max_y[comp_id[poly[0][0]]] <= 2.0:
            continue
        for i in range(len(poly)):
            a, b = poly[i][0], poly[(i + 1) % len(poly)][0]
            edge_counts[(min(a, b), max(a, b))] += 1
    neck_boundary_verts = set()
    for (a, b), cnt in edge_counts.items():
        if cnt == 1:
            if obj_verts[a, 1] > 4.45 and abs(obj_verts[a, 0]) < 1.15:
                neck_boundary_verts.add(a)
            if obj_verts[b, 1] > 4.45 and abs(obj_verts[b, 0]) < 1.15:
                neck_boundary_verts.add(b)

    face_labels = []
    face_ys = []
    for poly in obj_faces:
        v0 = poly[0][0]
        my = comp_max_y[comp_id[v0]]
        yc = sum(obj_verts[vi, 1] for vi, _ in poly) / len(poly)
        face_ys.append(yc)
        if my > 2.0:
            if any(vi in neck_boundary_verts for vi, _ in poly):
                face_labels.append(4)  # Narrow ribbed crew-neck collar ring
            else:
                face_labels.append(1)  # Cotton jersey tee
        elif my > 0.5:
            face_labels.append(2)  # Athletic sleep shorts
        else:
            face_labels.append(3)  # Ribbed elastic waistband

    mask = rasterize_component_mask(obj_uvs, obj_faces, face_labels, size)
    y_map = rasterize_scalar_field(obj_uvs, obj_faces, face_ys, -2.0, 5.8, size=512, out_size=size)

    ao = Image.open(io.BytesIO(zf.read("clothes/female_casualsuit02/female_casualsuit02_ao.png"))).convert("L")
    ao = ao.resize((size, size), Image.Resampling.LANCZOS)
    ao_raw = np.asarray(ao, dtype=np.float32) / 255.0
    ao_f = 0.34 + 0.66 * ao_raw

    # Heather melange cotton jersey knit + athletic french-terry twill
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # Multi-scale heather knit flecks (horizontal slubbed yarn + vertical knit wale ribs)
    slub = smooth_noise_2d(rng, size, 256)
    heather_hi = rng.normal(0.0, 0.048, (size, size)).astype(np.float32)
    heather_sm = np.asarray(
        Image.fromarray(np.clip((heather_hi * 4.0 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8)),
        dtype=np.float32,
    ) / 255.0 - 0.5
    jersey_wale = np.sin(xx * (2.0 * math.pi * 340.0 / size)) * 0.55 + np.sin(yy * (2.0 * math.pi * 420.0 / size)) * 0.35
    twill_weave = np.sin((xx + yy) * (2.0 * math.pi * 260.0 / size)) * 0.6 + np.cos((xx - yy) * (2.0 * math.pi * 260.0 / size)) * 0.25

    m_collar = mask == 4
    m_tee = (mask == 1) | (mask == 0) | m_collar
    m_shorts = mask == 2
    m_band = mask == 3

    collar_rib = np.sin(xx * (2.0 * math.pi * 190.0 / size))
    m_tee_hem = m_tee & (np.abs(y_map - 1.32) < 0.055)
    m_shorts_hem = m_shorts & (np.abs(y_map - (-1.28)) < 0.075)
    # Horizontal elastic channels on shorts waistband
    band_channels = np.sin(y_map * 24.0)

    # Double-needle stitch dashes along hem seams
    dash = (np.sin(xx * (2.0 * math.pi * 210.0 / size)) > 0.15).astype(np.float32)
    stitch_line = (
        (m_tee & ((np.abs(y_map - 1.37) < 0.016) | (np.abs(y_map - 1.30) < 0.016)))
        | (m_shorts & ((np.abs(y_map - (-1.22)) < 0.018) | (np.abs(y_map - (-1.30)) < 0.018)))
    ).astype(np.float32) * dash

    albedo = np.zeros((size, size, 3), dtype=np.float32)
    # Heather slate-grey cotton jersey tee (enhanced melange slub & distinct ribbed crew neck)
    tee_var = 1.0 + 0.135 * heather_sm + 0.068 * slub + 0.032 * jersey_wale
    tee_var = np.where(m_collar, tee_var * (0.89 + 0.070 * collar_rib), tee_var)
    tee_var = np.where(m_tee_hem, tee_var * 0.95, tee_var)
    albedo[:, :, 0] = np.where(m_tee, 114.0 * tee_var, albedo[:, :, 0])
    albedo[:, :, 1] = np.where(m_tee, 123.0 * tee_var, albedo[:, :, 1])
    albedo[:, :, 2] = np.where(m_tee, 134.0 * tee_var, albedo[:, :, 2])

    # Deep navy woven athletic sleep shorts
    sh_var = 1.0 + 0.055 * heather_sm + 0.030 * slub + 0.028 * twill_weave
    sh_var = np.where(m_shorts_hem, sh_var * 0.95, sh_var)
    albedo[:, :, 0] = np.where(m_shorts, 36.0 * sh_var, albedo[:, :, 0])
    albedo[:, :, 1] = np.where(m_shorts, 48.0 * sh_var, albedo[:, :, 1])
    albedo[:, :, 2] = np.where(m_shorts, 66.0 * sh_var, albedo[:, :, 2])

    # Ribbed stitched elastic waistband
    wb_var = 1.0 + 0.065 * band_channels + 0.035 * jersey_wale
    albedo[:, :, 0] = np.where(m_band, 46.0 * wb_var, albedo[:, :, 0])
    albedo[:, :, 1] = np.where(m_band, 58.0 * wb_var, albedo[:, :, 1])
    albedo[:, :, 2] = np.where(m_band, 76.0 * wb_var, albedo[:, :, 2])

    # Subtle lighter thread on double-needle hems
    albedo += stitch_line[:, :, None] * 14.0
    albedo *= ao_f[:, :, None]
    albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")

    # 1024^2 Blended CC0 Fold Normal + Micro-Weave/Stitch Normal
    ns = 1024
    nrm_base = np.asarray(
        Image.open(io.BytesIO(zf.read("clothes/female_casualsuit02/female_casualsuit02_normal.png"))).convert("RGB").resize((ns, ns), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    h_micro = np.where(m_tee, jersey_wale * 0.45 + heather_sm * 0.6, twill_weave * 0.55 + heather_sm * 0.4)
    h_micro = np.where(m_collar, collar_rib * 0.85, h_micro)
    h_micro = np.where(m_band, band_channels * 0.95, h_micro)
    h_micro -= stitch_line * 0.85
    h_1k = np.asarray(
        Image.fromarray(np.clip((h_micro * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L").resize((ns, ns), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    nrm_micro = height_to_normal_rgb(h_1k, strength=2.6)
    nrm_blend = blend_normals_udn(nrm_base, nrm_micro, detail_weight=0.58)
    nrm_img = Image.fromarray(nrm_blend.astype(np.uint8), "RGB")

    # 1024^2 ORM (R=AO, G=matte fabric roughness 0.84..0.95)
    ao_1k = np.asarray(ao.resize((ns, ns), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    rough_1k = np.clip(0.92 - 0.06 * ao_1k + (h_1k - 0.5) * 0.06, 0.82, 0.96)
    return img_to_jpeg_bytes(albedo_img, quality=93), img_to_png_bytes(nrm_img), make_orm_png(0.45 + 0.55 * ao_1k, rough_1k)


def make_duty_textures(zf, obj_verts, obj_uvs, obj_faces):
    """
    2048x2048 Mars Hab H2 Duty Utility Uniform (male_casualsuit01 fitted to Tessa):
    - Sage-slate micro-ripstop utility shirt (crosshatched ripstop grid in albedo + normal,
      subtle H2 / ECLSS shoulder patch on upper left sleeve)
    - Dark charcoal-slate diagonal workwear twill cargo trousers
    - Ribbed nylon webbed belt + matte gunmetal buckle (metallic=0.65 in ORM B channel)
    - 1024^2 blended CC0 fold + ripstop/twill micro-normal + ORM
    """
    size = 2048
    face_labels = []
    face_ys = []
    for poly in obj_faces:
        ys = [obj_verts[vi, 1] for vi, _ in poly]
        yc = sum(ys) / len(ys)
        face_ys.append(yc)
        if yc > 1.84:
            face_labels.append(1)  # Sage-slate micro-ripstop shirt
        elif yc > 1.38:
            face_labels.append(3)  # Ribbed nylon webbed belt
        else:
            face_labels.append(2)  # Charcoal diagonal twill utility trousers

    mask = rasterize_component_mask(obj_uvs, obj_faces, face_labels, size)
    y_map = rasterize_scalar_field(obj_uvs, obj_faces, face_ys, -8.5, 6.0, size=512, out_size=size)

    ao = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit01/male_casualsuit01_ao.png"))).convert("L")
    ao = ao.resize((size, size), Image.Resampling.LANCZOS)
    ao_raw = np.asarray(ao, dtype=np.float32) / 255.0
    ao_f = 0.34 + 0.66 * ao_raw

    orig = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit01/male_casualsuit01_diffuse.png"))).convert("RGB")
    orig = orig.resize((size, size), Image.Resampling.LANCZOS)
    o_arr = np.asarray(orig, dtype=np.float32)
    o_lum = (0.299 * o_arr[:, :, 0] + 0.587 * o_arr[:, :, 1] + 0.114 * o_arr[:, :, 2]) / 255.0
    o_blur = np.asarray(
        Image.fromarray(np.clip(o_lum * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(24)),
        dtype=np.float32,
    ) / 255.0
    detail = np.clip(1.0 + (o_lum - o_blur) * 1.20, 0.62, 1.38)

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    rng = np.random.default_rng(108)
    slub = smooth_noise_2d(rng, size, 256)

    # Crisp micro-ripstop grid on shirt (reinforced threads every 12 px)
    rip_x = (np.abs((xx % 14.0) - 7.0) < 1.15).astype(np.float32)
    rip_y = (np.abs((yy % 14.0) - 7.0) < 1.15).astype(np.float32)
    ripstop = np.maximum(rip_x, rip_y)
    fine_weave = np.sin(xx * 0.9) * np.cos(yy * 0.9) * 0.018

    # Heavy diagonal workwear twill on trousers
    twill = np.sin((xx + yy * 1.25) * (2.0 * math.pi * 240.0 / size))
    # Horizontal heavy nylon webbing ridges on belt
    webbing = np.sin(y_map * 38.0)

    m_shirt = (mask == 1) | (mask == 0)
    m_pants = mask == 2
    m_belt = mask == 3

    albedo = np.zeros((size, size, 3), dtype=np.float32)
    sh_mod = 1.0 + 0.042 * ripstop + fine_weave + 0.025 * slub
    albedo[:, :, 0] = np.where(m_shirt, 82.0 * sh_mod, albedo[:, :, 0])
    albedo[:, :, 1] = np.where(m_shirt, 100.0 * sh_mod, albedo[:, :, 1])
    albedo[:, :, 2] = np.where(m_shirt, 92.0 * sh_mod, albedo[:, :, 2])

    pt_mod = 1.0 + 0.038 * twill + 0.028 * slub
    albedo[:, :, 0] = np.where(m_pants, 50.0 * pt_mod, albedo[:, :, 0])
    albedo[:, :, 1] = np.where(m_pants, 57.0 * pt_mod, albedo[:, :, 1])
    albedo[:, :, 2] = np.where(m_pants, 65.0 * pt_mod, albedo[:, :, 2])

    bl_mod = 1.0 + 0.085 * webbing
    albedo[:, :, 0] = np.where(m_belt, 35.0 * bl_mod, albedo[:, :, 0])
    albedo[:, :, 1] = np.where(m_belt, 39.0 * bl_mod, albedo[:, :, 1])
    albedo[:, :, 2] = np.where(m_belt, 44.0 * bl_mod, albedo[:, :, 2])

    albedo *= (ao_f * detail)[:, :, None]

    # Subtle stitched Mars Hab H2 / ECLSS shoulder patch on upper left deltoid (verified UV ~ [0.837, 0.808])
    albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(albedo_img)
    pcx, pcy = int(0.837 * size), int(0.808 * size)
    pw, ph = 38, 25
    # Dark slate patch background + muted amber-rust Mars horizon bar + crisp border
    draw.rounded_rectangle([pcx - pw, pcy - ph, pcx + pw, pcy + ph], radius=7, fill=(38, 46, 52), outline=(146, 154, 148), width=3)
    draw.rectangle([pcx - pw + 9, pcy - 4, pcx + pw - 9, pcy + 4], fill=(176, 98, 64))
    draw.rectangle([pcx - pw + 13, pcy + 9, pcx + pw - 13, pcy + 14], fill=(158, 174, 166))

    # 1024^2 Blended Fold + Micro-Ripstop/Twill Normal
    ns = 1024
    nrm_base = np.asarray(
        Image.open(io.BytesIO(zf.read("clothes/male_casualsuit01/male_casualsuit01_normal.png"))).convert("RGB").resize((ns, ns), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    h_micro = np.where(m_shirt, ripstop * 0.72 + fine_weave * 6.0, twill * 0.55)
    h_micro = np.where(m_belt, webbing * 0.95, h_micro)
    h_1k = np.asarray(
        Image.fromarray(np.clip((h_micro * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L").resize((ns, ns), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    nrm_micro = height_to_normal_rgb(h_1k, strength=2.4)
    nrm_blend = blend_normals_udn(nrm_base, nrm_micro, detail_weight=0.55)
    nrm_img = Image.fromarray(nrm_blend.astype(np.uint8), "RGB")

    # 1024^2 ORM (shirt ripstop ~0.78, pants twill ~0.84, webbed belt ~0.70)
    ao_1k = np.asarray(ao.resize((ns, ns), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    m_belt_1k = np.asarray(Image.fromarray((m_belt.astype(np.uint8) * 255), "L").resize((ns, ns), Image.Resampling.NEAREST)) > 127
    m_shirt_1k = np.asarray(Image.fromarray((m_shirt.astype(np.uint8) * 255), "L").resize((ns, ns), Image.Resampling.NEAREST)) > 127
    rough_1k = np.where(m_belt_1k, 0.70, np.where(m_shirt_1k, 0.79, 0.85)).astype(np.float32)
    rough_1k = np.clip(rough_1k - 0.05 * ao_1k + (h_1k - 0.5) * 0.06, 0.62, 0.92)
    return img_to_jpeg_bytes(albedo_img, quality=93), img_to_png_bytes(nrm_img), make_orm_png(0.45 + 0.55 * ao_1k, rough_1k)


def make_shoes_textures(zf):
    """1024x1024 Matte Charcoal-Slate Knit/Rubber Hab Sneakers + Grey Ankle Socks (Albedo + Normal + ORM)."""
    size = 1024
    im = Image.open(io.BytesIO(zf.read("clothes/shoes06/shoes06_diffuse.png"))).convert("RGB")
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Add fine breathable knit mesh texture on mid-dark upper, keep crisp off-white rubber sole clean
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    knit = np.sin(xx * 0.55) * np.cos(yy * 0.55)
    is_sole = lum > 175.0
    out = np.stack([lum * 0.84, lum * 0.88, lum * 0.94], axis=-1)
    # Slightly warmer off-white matte EVA sole, crisp dark slate knit upper
    out[:, :, 0] = np.where(is_sole, np.clip(lum * 0.95, 0, 232), out[:, :, 0] * (1.0 + 0.04 * knit))
    out[:, :, 1] = np.where(is_sole, np.clip(lum * 0.94, 0, 230), out[:, :, 1] * (1.0 + 0.04 * knit))
    out[:, :, 2] = np.where(is_sole, np.clip(lum * 0.91, 0, 226), out[:, :, 2] * (1.0 + 0.04 * knit))

    albedo_img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")

    # 512^2 Normal + ORM
    ns = 512
    lum_512 = np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8), "L").resize((ns, ns), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    knit_512 = np.asarray(Image.fromarray(np.clip((knit * 0.35 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L").resize((ns, ns), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    nrm_rgb = height_to_normal_rgb(lum_512 * 0.9 + knit_512 * 0.35, strength=2.2)
    nrm_img = Image.fromarray(np.clip(nrm_rgb, 0, 255).astype(np.uint8), "RGB")

    is_sole_512 = lum_512 > 0.68
    rough_512 = np.where(is_sole_512, 0.56, 0.84).astype(np.float32)
    ao_512 = np.clip(0.65 + 0.35 * lum_512, 0.55, 1.0)
    return img_to_jpeg_bytes(albedo_img, quality=92), img_to_png_bytes(nrm_img), make_orm_png(ao_512, rough_512)


def make_shower_wrap_textures():
    """
    1024x1024 Crisp Charcoal Waffle-Weave Microfiber Terry Towel (Albedo + Normal + ORM):
    - Deep waffle-weave cellular pockets + soft terry-loop micro-fuzz
    - Flat-woven dobby border trim bands & twin stitched seams along top and bottom hems
    """
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    v_norm = yy / size

    # Top and bottom flat-woven dobby hem border bands
    in_dobby = ((v_norm > 0.03) & (v_norm < 0.095)) | ((v_norm > 0.905) & (v_norm < 0.97))
    in_edge = (v_norm <= 0.03) | (v_norm >= 0.97)
    stitch = (
        (np.abs(v_norm - 0.032) < 0.004)
        | (np.abs(v_norm - 0.095) < 0.004)
        | (np.abs(v_norm - 0.905) < 0.004)
        | (np.abs(v_norm - 0.968) < 0.004)
    ) & (np.sin(xx * (2.0 * math.pi * 180.0 / size)) > 0.1)

    # Waffle-weave cellular heightfield (fine plush microfiber waffle)
    u = xx * (2.0 * math.pi * 116.0 / size)
    v = yy * (2.0 * math.pi * 116.0 / size)
    waffle = 0.5 + 0.24 * np.cos(u) + 0.24 * np.cos(v) + 0.15 * np.cos(u) * np.cos(v)
    dobby_weave = 0.52 + 0.10 * np.sin(xx * (2.0 * math.pi * 240.0 / size)) + 0.16 * np.sin(yy * (2.0 * math.pi * 64.0 / size))

    rng = np.random.default_rng(7)
    terry_fuzz = rng.normal(0.0, 0.045, waffle.shape).astype(np.float32)
    h = np.where(in_dobby | in_edge, dobby_weave + terry_fuzz * 0.45, waffle + terry_fuzz)
    h = np.where(stitch, h - 0.28, h)

    shade = 0.74 + 0.32 * h
    shade = np.where(in_dobby, shade * 0.86, shade)
    shade = np.where(stitch, shade * 1.18, shade)
    albedo = np.stack([
        58.0 * shade,
        64.0 * shade,
        71.0 * shade,
    ], axis=-1)
    albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")

    nrm_rgb = height_to_normal_rgb(h, strength=3.1)
    nrm_img = Image.fromarray(np.clip(nrm_rgb, 0, 255).astype(np.uint8), "RGB").resize((512, 512), Image.Resampling.LANCZOS)

    ao = np.clip(0.64 + 0.36 * h, 0.50, 1.0)
    rough = np.clip(np.where(in_dobby, 0.85, 0.94) - 0.05 * h, 0.80, 0.98)
    ao_512 = np.asarray(Image.fromarray(np.clip(ao * 255.0, 0, 255).astype(np.uint8), "L").resize((512, 512), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    rough_512 = np.asarray(Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), "L").resize((512, 512), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    return img_to_jpeg_bytes(albedo_img, quality=92), img_to_png_bytes(nrm_img), make_orm_png(ao_512, rough_512)


# ---------------------------------------------------------------------------
# Forward Kinematics & Anatomical Pose / Animation Authoring
# ---------------------------------------------------------------------------
class SkeletonFK:
    """
    Exact FK evaluator for our identity-rest-rotation skeleton.
    Character axes: +X = character RIGHT, +Y = UP, -Z = FORWARD.
    Rotation conventions (right-hand rule):
      - X+ pitches hanging limbs (legs/arms) FORWARD (-Z); X- pitches upright spine/head FORWARD (-Z).
      - Y+ turns (yaws) character LEFT (-X); Y- turns RIGHT (+X).
      - Z+ rolls (tilts) upright torso LEFT (-X) / abducts right arm UP / adducts left arm DOWN.
      - Z- rolls upright torso RIGHT (+X) / lowers right arm DOWN toward body / raises left arm UP!
    """

    def __init__(self, bone_order, bone_parents, bone_pos):
        self.bone_order = bone_order
        self.bone_parents = bone_parents
        self.bone_pos = bone_pos
        self.bone_local_t = {}
        for b in bone_order:
            p = bone_parents[b]
            if p:
                self.bone_local_t[b] = bone_pos[b] - bone_pos[p]
            else:
                self.bone_local_t[b] = bone_pos[b].copy()

    def eval_global(self, rots, pelvis_delta=None):
        """Return dict bone -> (global_pos, global_quat)."""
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
                gp = pp + quat_rotate_vec(pq, lt)
                gq = quat_mul(pq, lq)
                out[b] = (gp, gq)
        return out

    def ground_pelvis_y(self, rots, foot_sole_offset_y, pelvis_xz=(0.0, 0.0)):
        """Compute pelvis Y delta so lowest foot sole touches y = 0.0 exactly."""
        g = self.eval_global(rots, np.array([pelvis_xz[0], 0.0, pelvis_xz[1]]))
        # Foot sole points: ankle - (0, sole_offset, 0) rotated, plus toe ball
        lowest = 1e9
        for side in ("l", "r"):
            fp, fq = g[f"foot_{side}"]
            bp, bq = g[f"ball_{side}"]
            heel = fp + quat_rotate_vec(fq, np.array([0.0, -foot_sole_offset_y, 0.04]))
            toe = bp + quat_rotate_vec(bq, np.array([0.0, -foot_sole_offset_y * 0.35, -0.04]))
            lowest = min(lowest, heel[1], toe[1])
        return np.array([pelvis_xz[0], -lowest, pelvis_xz[1]], dtype=np.float64)


def merge_euler_pose(base_dict, overrides):
    """Merge bone -> (rx, ry, rz) degree dicts (overrides add or replace cleanly)."""
    res = dict(base_dict)
    for k, v in overrides.items():
        res[k] = v
    return res


def euler_dict_to_quats(euler_map):
    return {b: quat_from_euler_xyz(*ang) for b, ang in euler_map.items()}


def natural_standing_base():
    """
    Relaxed anatomical standing neutral pose from MakeHuman's 45-deg A-pose.
    Notice:
      - In MakeHuman base A-pose, arms angle downward-outward ~46 deg from vertical.
        Bringing left arm (-X side) down to sides requires rotating around +Z (~ +37 deg)!
        Verify: left arm vector is (-0.7, -0.7, 0). R_z(+theta)*(-1,-1,0):
        x' = -cos - (-sin) = -cos + sin -> closer to 0! YES!
        Wait: check R_z(+theta) on (x, y):
        x' = x*cos - y*sin, y' = x*sin + y*cos.
        For left arm (-0.7, -0.7): x' = -0.7*cos + 0.7*sin (moves +X, i.e., INWARD toward body!),
        y' = -0.7*sin - 0.7*cos (more downward!).
        For right arm (+0.7, -0.7): R_z(-theta): x' = 0.7*cos - 0.7*sin (moves -X, INWARD!),
        y' = -0.7*sin - 0.7*cos!
      - Legs in MakeHuman A-pose are slightly splayed (~6 deg apart); bringing thigh_l inward
        is R_z(+3.5), thigh_r inward is R_z(-3.5).
    """
    return {
        "pelvis": (0.0, 0.0, 0.0),
        "spine_01": (0.0, 0.0, 0.0),
        "spine_02": (-1.5, 0.0, 0.0),
        "spine_03": (1.5, 0.0, 0.0),
        "neck_01": (0.0, 0.0, 0.0),
        "head": (0.0, 0.0, 0.0),
        # Shoulders & arms lowered cleanly from A-pose to relaxed anatomical sides (palms facing thighs!)
        "clavicle_l": (0.0, 0.0, 5.0),
        "clavicle_r": (0.0, 0.0, -5.0),
        "upperarm_l": (2.0, 24.0, 41.0),
        "upperarm_r": (2.0, -24.0, -41.0),
        "lowerarm_l": (7.0, 18.0, 4.0),
        "lowerarm_r": (7.0, -18.0, -4.0),
        "hand_l": (0.0, 8.0, -4.0),
        "hand_r": (0.0, -8.0, 4.0),
        # Soft relaxed natural finger curl (never stiff flat paddles!)
        "index_01_l": (0.0, 0.0, 14.0), "index_02_l": (0.0, 0.0, 16.0),
        "middle_01_l": (0.0, 0.0, 18.0), "middle_02_l": (0.0, 0.0, 20.0),
        "ring_01_l": (0.0, 0.0, 22.0), "ring_02_l": (0.0, 0.0, 22.0),
        "pinky_01_l": (0.0, 0.0, 24.0), "pinky_02_l": (0.0, 0.0, 22.0),
        "thumb_01_l": (12.0, -10.0, 6.0), "thumb_02_l": (8.0, 0.0, 8.0),
        "index_01_r": (0.0, 0.0, -14.0), "index_02_r": (0.0, 0.0, -16.0),
        "middle_01_r": (0.0, 0.0, -18.0), "middle_02_r": (0.0, 0.0, -20.0),
        "ring_01_r": (0.0, 0.0, -22.0), "ring_02_r": (0.0, 0.0, -22.0),
        "pinky_01_r": (0.0, 0.0, -24.0), "pinky_02_r": (0.0, 0.0, -22.0),
        "thumb_01_r": (12.0, 10.0, -6.0), "thumb_02_r": (8.0, 0.0, -8.0),
        # Legs straight, comfortable hip-width stance
        "thigh_l": (1.0, 2.0, 3.2),
        "thigh_r": (1.0, -2.0, -3.2),
        "calf_l": (-2.0, 0.0, -2.5),
        "calf_r": (-2.0, 0.0, 2.5),
        "foot_l": (1.0, 0.0, 0.0),
        "foot_r": (1.0, 0.0, 0.0),
        "ball_l": (0.0, 0.0, 0.0),
        "ball_r": (0.0, 0.0, 0.0),
    }


def build_all_animations(fk, foot_sole_offset_y, body_verts, bone_pos):
    """
    Author all 7 smooth, anatomically grounded skeletal animations:
      - idle (4.0 s loop)
      - walk (1.05 s loop, ref speed 1.25 m/s)
      - walk_groggy (1.45 s loop, ref speed 0.68 m/s)
      - sleep (4.8 s loop, supine on y=0 mattress plane, head toward -Z, facing +Y)
      - wake_groggy (4.5 s one-shot: supine -> sit up -> rub eye -> stand up)
      - shower (4.8 s loop: overhead rain wash hair/face/shoulders)
      - brush_teeth (3.6 s loop: mirror stance, right hand holds toothbrush at mouth)
    Returns list of animation dicts + measured bed_pose_offset_y.
    """
    base = natural_standing_base()
    animations = []

    def sample_clip(name, duration, fps, pose_fn, loop=True):
        """
        pose_fn(t, u) -> (pose_dict_euler_or_quat, pelvis_delta_vec3_or_None, eyes_closed_float)
        If pelvis_delta is None, automatically grounds feet to y = 0.0!
        """
        n_frames = max(2, int(round(duration * fps)))
        times = np.linspace(0.0, duration, n_frames + 1, dtype=np.float32)
        bone_tracks = {b: [] for b in fk.bone_order}
        pelvis_trans = []
        eyes_weights = []

        for ti, t in enumerate(times):
            u = t / duration if duration > 0 else 0.0
            if loop and ti == n_frames:
                u = 0.0  # Exact seamless loop closure!
            pose_map, p_delta, eye_c = pose_fn(t, u)
            first_v = next(iter(pose_map.values()))
            q_map = pose_map if len(first_v) == 4 else euler_dict_to_quats(pose_map)
            if p_delta is None:
                p_delta = fk.ground_pelvis_y(q_map, foot_sole_offset_y)
            for b in fk.bone_order:
                q = q_map.get(b, quat_identity())
                # Ensure quaternion continuity along track (avoid 360-deg flips)
                if bone_tracks[b] and np.dot(bone_tracks[b][-1], q) < 0.0:
                    q = -q
                bone_tracks[b].append(q)
            pelvis_trans.append(fk.bone_local_t["pelvis"] + p_delta)
            eyes_weights.append(float(max(0.0, min(1.0, eye_c))))

        # Prune constant identity bone tracks to keep GLB lean (always keep pelvis)
        active_rot = {}
        for b, qs in bone_tracks.items():
            arr = np.array(qs, dtype=np.float32)
            # Keep if bone ever deviates from identity
            max_dev = np.max(np.abs(arr - np.array([0, 0, 0, 1], dtype=np.float32)))
            if max_dev > 1e-4 or b == "pelvis":
                active_rot[b] = arr

        animations.append({
            "name": name,
            "times": times,
            "rotations": active_rot,
            "pelvis_translations": np.array(pelvis_trans, dtype=np.float32),
            "eyes_closed": np.array(eyes_weights, dtype=np.float32),
        })
        return times, bone_tracks, pelvis_trans

    # ------------------------------------------------------------------
    # 1. IDLE (4.0 s loop) - calm, poised, alert astronaut stance
    # ------------------------------------------------------------------
    def pose_idle(t, u):
        w = 2.0 * math.pi * u
        breath = math.sin(w)
        sway = math.sin(w * 0.5 + 0.3)
        head_yaw = 3.5 * math.sin(w + 0.8)
        head_pitch = -1.2 * math.sin(w * 0.5)
        p = merge_euler_pose(base, {
            "pelvis": (0.0, 1.2 * sway, 1.0 * sway),
            "spine_01": (0.5 * breath, -0.8 * sway, -0.8 * sway),
            "spine_02": (-1.5 + 1.4 * breath, -0.4 * sway, -0.4 * sway),
            "spine_03": (1.5 + 1.2 * breath, 0.0, 0.0),
            "neck_01": (-0.6 * breath, head_yaw * 0.35, 0.0),
            "head": (head_pitch, head_yaw * 0.65, 0.8 * sway),
            "clavicle_l": (0.0, 0.0, 5.0 - 1.2 * breath),
            "clavicle_r": (0.0, 0.0, -5.0 + 1.2 * breath),
            "upperarm_l": (2.0 - 0.8 * breath, 24.0, 41.5 + 0.6 * sway),
            "upperarm_r": (2.0 - 0.8 * breath, -24.0, -41.5 + 0.6 * sway),
            "lowerarm_l": (7.5 + 0.8 * breath, 18.0, 4.0),
            "lowerarm_r": (7.5 + 0.8 * breath, -18.0, -4.0),
            "thigh_l": (1.5, 2.5, 3.5 - 0.8 * sway),
            "thigh_r": (0.5, -2.5, -3.5 - 0.8 * sway),
            "calf_l": (-3.0, 0.0, -2.5),
            "calf_r": (-1.5, 0.0, 2.5),
            "foot_l": (1.5, 0.0, 0.0),
            "foot_r": (1.0, 0.0, 0.0),
        })
        return p, None, 0.0

    sample_clip("idle", 4.0, 24, pose_idle, loop=True)

    # ------------------------------------------------------------------
    # 2. WALK (1.05 s loop) - crisp athletic astronaut stride
    # ------------------------------------------------------------------
    def make_walk_fn(stride_deg, knee_swing, knee_stance, arm_swing, elbow_base,
                     slouch_deg, head_down_deg, eyes_closed_val, sway_x):
        def pose_walk(t, u):
            ph = 2.0 * math.pi * u  # 0 = left heel strike / right push-off
            s = math.sin(ph)
            c = math.cos(ph)

            # Thigh flexion (+X = forward, -X = backward)
            th_l = stride_deg * c
            th_r = -stride_deg * c

            # Knee flexion (-X bends knee backward cleanly!)
            # Swing phase for L is u in [0.5..1.0] (sin < 0 -> lift knee!)
            kn_l = -knee_stance * max(0.0, math.cos(ph - 0.35)) - knee_swing * max(0.0, -math.sin(ph + 0.25)) - 3.0
            kn_r = -knee_stance * max(0.0, -math.cos(ph - 0.35)) - knee_swing * max(0.0, math.sin(ph + 0.25)) - 3.0

            # Ankle pitch (+X dorsiflex/toe-up on heel strike, -X plantarflex/push-off)
            ft_l = 9.0 * max(0.0, c) - 16.0 * max(0.0, -c) * max(0.0, s + 0.3)
            ft_r = 9.0 * max(0.0, -c) - 16.0 * max(0.0, c) * max(0.0, -s + 0.3)

            # Pelvis counter-rotation & subtle vertical bob (2x frequency)
            pelvis_yaw = 6.5 * c
            pelvis_roll = 3.2 * s
            spine_yaw = -pelvis_yaw * 0.45

            # Opposing arm swing (+X = forward; when left leg is forward (c > 0), right arm is forward)
            ua_l = -arm_swing * c + 2.0
            ua_r = arm_swing * c + 2.0
            el_l = elbow_base + 11.0 * max(0.0, -c)
            el_r = elbow_base + 11.0 * max(0.0, c)

            p = merge_euler_pose(base, {
                "pelvis": (-slouch_deg * 0.2, pelvis_yaw, pelvis_roll),
                "spine_01": (-slouch_deg * 0.3, spine_yaw * 0.6, -pelvis_roll * 0.5),
                "spine_02": (-slouch_deg * 0.45, spine_yaw * 0.8, -pelvis_roll * 0.4),
                "spine_03": (-slouch_deg * 0.35, spine_yaw * 0.6, 0.0),
                "neck_01": (-head_down_deg * 0.4, -spine_yaw * 0.5, 0.0),
                "head": (-head_down_deg * 0.6, -spine_yaw * 0.5, -pelvis_roll * 0.2),
                "clavicle_l": (0.0, -1.5 * c, 4.5),
                "clavicle_r": (0.0, -1.5 * c, -4.5),
                "upperarm_l": (ua_l, 22.0, 40.5),
                "upperarm_r": (ua_r, -22.0, -40.5),
                "lowerarm_l": (el_l, 16.0, 4.0),
                "lowerarm_r": (el_r, -16.0, -4.0),
                "thigh_l": (th_l, 1.5, 3.8 - pelvis_roll * 0.4),
                "thigh_r": (th_r, -1.5, -3.8 - pelvis_roll * 0.4),
                "calf_l": (kn_l, 0.0, -2.5),
                "calf_r": (kn_r, 0.0, 2.5),
                "foot_l": (ft_l, 0.0, 0.0),
                "foot_r": (ft_r, 0.0, 0.0),
                "ball_l": (12.0 * max(0.0, -c), 0.0, 0.0),
                "ball_r": (12.0 * max(0.0, c), 0.0, 0.0),
            })
            q_map = euler_dict_to_quats(p)
            p_delta = fk.ground_pelvis_y(q_map, foot_sole_offset_y, (sway_x * s, 0.0))
            return p, p_delta, eyes_closed_val

        return pose_walk

    sample_clip(
        "walk", 1.05, 30,
        make_walk_fn(
            stride_deg=25.0, knee_swing=44.0, knee_stance=10.0,
            arm_swing=21.0, elbow_base=14.0, slouch_deg=2.5,
            head_down_deg=1.0, eyes_closed_val=0.0, sway_x=0.016,
        ),
        loop=True,
    )

    # ------------------------------------------------------------------
    # 3. WALK_GROGGY (1.45 s loop) - slower, slightly slouched morning shuffle
    # ------------------------------------------------------------------
    sample_clip(
        "walk_groggy", 1.45, 24,
        make_walk_fn(
            stride_deg=15.5, knee_swing=27.0, knee_stance=11.0,
            arm_swing=8.5, elbow_base=11.0, slouch_deg=10.0,
            head_down_deg=10.5, eyes_closed_val=0.34, sway_x=0.022,
        ),
        loop=True,
    )

    # ------------------------------------------------------------------
    # 4. SLEEP (4.8 s loop) - lying supine on mattress surface at y = 0
    #    Matched to routine-systems convention:
    #      +Z = North (head on pillow), -Z = South (foot of bed), +Y = Up (face up).
    #    Verify R_x(+90):
    #      head (0, +1, 0) -> (0, 0, +1) [+Z pillow end!]
    #      feet (0, -1, 0) -> (0, 0, -1) [-Z foot of bed!]
    #      face (0, 0, -1) -> (0, +1, 0) [+Y face up!]
    # ------------------------------------------------------------------
    sleep_pose_ref = merge_euler_pose(base, {
        "pelvis": (90.0, 0.0, 3.0),    # Head at +Z (pillow), feet at -Z, face UP (+Y), slight restful roll
        "spine_01": (1.5, 0.0, 0.0),
        "spine_02": (2.0, 0.0, 0.0),
        "spine_03": (2.0, 0.0, 0.0),
        "neck_01": (-5.0, -8.0, 4.0),  # Resting softly on pillow
        "head": (-6.0, -14.0, 6.0),
        "clavicle_l": (0.0, 0.0, 3.0),
        "clavicle_r": (0.0, 0.0, -3.0),
        # Legs resting comfortably flat on the mattress (zero floating feet!)
        "thigh_l": (2.5, 4.0, 4.0),
        "calf_l": (-5.0, 0.0, -2.0),
        "foot_l": (-20.0, 0.0, 0.0),
        "thigh_r": (5.5, -5.0, -4.5),
        "calf_r": (-9.0, 0.0, 2.0),
        "foot_r": (-18.0, 0.0, 0.0),
    })
    # Compute back-of-body lowest Y in supine sleep pose so back rests cleanly at y = 0.0
    g_sleep = fk.eval_global(euler_dict_to_quats(sleep_pose_ref), np.zeros(3))
    pelvis_sleep_y = 0.115 - g_sleep["pelvis"][0][1]
    mid_z = 0.5 * (g_sleep["head"][0][2] + g_sleep["foot_l"][0][2])
    sleep_pelvis_delta = np.array([0.0, pelvis_sleep_y, -mid_z], dtype=np.float64)

    def make_sleep_q(euler_p, breath_val):
        qm = euler_dict_to_quats(euler_p)
        g_cur = fk.eval_global(qm, sleep_pelvis_delta)
        pp = g_cur["pelvis"][0]
        # Left arm resting relaxed along her left side on the mattress (y ~ 0.07)
        tgt_l = np.array([pp[0] - 0.24, 0.065, pp[2] - 0.04])
        # Right hand resting peacefully on her lower abdomen/stomach (rises slightly with breath!)
        tgt_r = np.array([pp[0] + 0.02, 0.205 + 0.006 * breath_val, pp[2] + 0.08])
        solve_arm_ik(fk, qm, sleep_pelvis_delta, "l", tgt_l, pole_dir=(-0.95, -0.25, 0.15))
        solve_arm_ik(fk, qm, sleep_pelvis_delta, "r", tgt_r, pole_dir=(0.90, -0.35, 0.15))
        return qm

    sleep_q_ref = make_sleep_q(sleep_pose_ref, 0.0)

    def pose_sleep(t, u):
        breath = math.sin(2.0 * math.pi * u)
        p = merge_euler_pose(sleep_pose_ref, {
            "spine_02": (2.0 - 1.6 * breath, 0.0, 0.0),
            "spine_03": (2.0 - 1.8 * breath, 0.0, 0.0),
            "clavicle_l": (0.0, 0.0, 3.0 - 0.8 * breath),
            "clavicle_r": (0.0, 0.0, -3.0 + 0.8 * breath),
            "head": (-6.0 - 0.8 * breath, -14.0, 6.0),
        })
        return make_sleep_q(p, breath), sleep_pelvis_delta, 1.0

    sample_clip("sleep", 4.8, 16, pose_sleep, loop=True)

    # ------------------------------------------------------------------
    # 5. WAKE_GROGGY (4.5 s one-shot):
    #    Phase 0 (0.0..0.9 s): stir awake, eyes half-open
    #    Phase 1 (0.9..2.2 s): slowly sit up upright on bed edge
    #    Phase 2 (2.2..3.3 s): rub right eye / forehead with right hand, neck roll
    #    Phase 3 (3.3..4.5 s): stand up beside bed to groggy standing stance at y = 0
    # ------------------------------------------------------------------
    # Keyframe poses (euler dicts + pelvis deltas + eyes_closed)
    sit_pose = merge_euler_pose(base, {
        "pelvis": (-6.0, 0.0, 0.0),
        "spine_01": (-5.0, 0.0, 0.0),
        "spine_02": (-7.0, 0.0, 0.0),
        "spine_03": (-5.0, 0.0, 0.0),
        "neck_01": (-6.0, 0.0, 0.0),
        "head": (-8.0, 4.0, 2.0),
        "upperarm_l": (16.0, 0.0, 34.0),
        "lowerarm_l": (48.0, 0.0, 12.0),
        "upperarm_r": (16.0, 0.0, -34.0),
        "lowerarm_r": (48.0, 0.0, -12.0),
        "thigh_l": (82.0, 4.0, 4.0),
        "thigh_r": (82.0, -4.0, -4.0),
        "calf_l": (-84.0, 0.0, -2.0),
        "calf_r": (-84.0, 0.0, 2.0),
        "foot_l": (8.0, 0.0, 0.0),
        "foot_r": (8.0, 0.0, 0.0),
    })
    sit_pelvis_delta = fk.ground_pelvis_y(euler_dict_to_quats(sit_pose), foot_sole_offset_y)

    # Eye-rub pose (sitting, right hand solved via IK right to her right eye/brow!)
    rub_pose_a_e = merge_euler_pose(sit_pose, {
        "spine_02": (-8.0, -4.0, 2.0),
        "neck_01": (-5.0, -4.0, 4.0),
        "head": (-10.0, -6.0, 6.0),
        "clavicle_r": (4.0, 0.0, -2.0),
    })
    rub_pose_b_e = merge_euler_pose(rub_pose_a_e, {
        "head": (-8.0, -2.0, 2.0),
    })

    def make_rub_q(euler_p, eye_offset):
        qm = euler_dict_to_quats(euler_p)
        g_cur = fk.eval_global(qm, sit_pelvis_delta)
        hp, hq = g_cur["head"]
        # Right eye / cheek rub in head-local coords with clean forehead/scalp clearance & curled fingers
        eye_world = hp + quat_rotate_vec(hq, np.array([0.056, 0.008, -0.148]) + np.array(eye_offset))
        solve_arm_ik(fk, qm, sit_pelvis_delta, "r", eye_world, pole_dir=(0.75, -0.55, -0.45), hand_extra_euler=(-28.0, 14.0, 24.0))
        for finger in ("index", "middle", "ring", "pinky"):
            qm[f"{finger}_01_r"] = quat_from_euler_xyz(math.radians(48.0), 0.0, 0.0)
            qm[f"{finger}_02_r"] = quat_from_euler_xyz(math.radians(52.0), 0.0, 0.0)
            qm[f"{finger}_03_r"] = quat_from_euler_xyz(math.radians(35.0), 0.0, 0.0)
        return qm

    rub_q_a = make_rub_q(rub_pose_a_e, (0.0, 0.0, 0.0))
    rub_q_b = make_rub_q(rub_pose_b_e, (0.018, 0.008, -0.006))

    # Groggy standing end pose (seamless transition into walk_groggy)
    groggy_stand = merge_euler_pose(base, {
        "spine_01": (-3.0, 0.0, 0.0),
        "spine_02": (-5.0, 0.0, 0.0),
        "spine_03": (-3.0, 0.0, 0.0),
        "neck_01": (-4.0, 0.0, 0.0),
        "head": (-6.0, 0.0, 0.0),
        "upperarm_l": (6.0, 0.0, 36.0),
        "upperarm_r": (6.0, 0.0, -36.0),
        "lowerarm_l": (14.0, 0.0, 3.0),
        "lowerarm_r": (14.0, 0.0, -3.0),
        "thigh_l": (3.0, 2.0, 3.5),
        "thigh_r": (3.0, -2.0, -3.5),
        "calf_l": (-5.0, 0.0, -2.5),
        "calf_r": (-5.0, 0.0, 2.5),
    })
    stand_pelvis_delta = fk.ground_pelvis_y(euler_dict_to_quats(groggy_stand), foot_sole_offset_y)

    # Pre-convert wake keyframes for smooth quaternion SLERP (no 180-deg spin!)
    wake_stir = merge_euler_pose(sleep_pose_ref, {
        "pelvis": (72.0, 0.0, 10.0),
        "spine_01": (-8.0, 0.0, 0.0),
        "spine_02": (-10.0, 0.0, 0.0),
        "head": (-12.0, -6.0, 3.0),
        "thigh_l": (28.0, 4.0, 3.0),
        "calf_l": (-40.0, 0.0, -2.0),
        "thigh_r": (34.0, -6.0, -4.0),
        "calf_r": (-46.0, 0.0, 2.0),
    })
    wake_mid = merge_euler_pose(sit_pose, {
        "pelvis": (32.0, 0.0, 6.0),
        "spine_02": (-12.0, 0.0, 0.0),
        "upperarm_l": (32.0, 0.0, 26.0),
        "lowerarm_l": (32.0, 0.0, 8.0),
    })
    mid_pelvis_delta = np.array([0.0, sit_pelvis_delta[1] * 0.72, -0.05], dtype=np.float64)

    stand_push = merge_euler_pose(groggy_stand, {
        "pelvis": (-16.0, 0.0, 0.0),
        "spine_02": (-12.0, 0.0, 0.0),
        "thigh_l": (40.0, 2.0, 3.5),
        "thigh_r": (36.0, -2.0, -3.5),
        "calf_l": (-46.0, 0.0, -2.5),
        "calf_r": (-42.0, 0.0, 2.5),
        "foot_l": (10.0, 0.0, 0.0),
        "foot_r": (10.0, 0.0, 0.0),
        "upperarm_l": (20.0, 0.0, 34.0),
        "upperarm_r": (20.0, 0.0, -34.0),
    })
    push_pelvis_delta = fk.ground_pelvis_y(euler_dict_to_quats(stand_push), foot_sole_offset_y)

    wake_keys = [
        (0.00, sleep_q_ref, sleep_pelvis_delta, 1.00),
        (0.65, euler_dict_to_quats(wake_stir), sleep_pelvis_delta + np.array([0.0, 0.04, 0.04]), 0.75),
        (1.45, euler_dict_to_quats(wake_mid), mid_pelvis_delta, 0.60),
        (2.05, euler_dict_to_quats(sit_pose), sit_pelvis_delta, 0.45),
        (2.55, rub_q_a, sit_pelvis_delta, 0.78),
        (2.90, rub_q_b, sit_pelvis_delta, 0.70),
        (3.25, rub_q_a, sit_pelvis_delta, 0.55),
        (3.85, euler_dict_to_quats(stand_push), push_pelvis_delta, 0.42),
        (4.50, euler_dict_to_quats(groggy_stand), stand_pelvis_delta, 0.35),
    ]

    # Sample wake_groggy directly via SLERP between key poses
    n_wf = int(round(4.5 * 24))
    w_times = np.linspace(0.0, 4.5, n_wf + 1, dtype=np.float32)
    w_rot = {b: [] for b in fk.bone_order}
    w_ptrans = []
    w_eyes = []
    for t in w_times:
        k0, k1 = wake_keys[0], wake_keys[-1]
        for idx in range(len(wake_keys) - 1):
            if wake_keys[idx][0] <= t <= wake_keys[idx + 1][0] + 1e-6:
                k0, k1 = wake_keys[idx], wake_keys[idx + 1]
                break
        span = max(k1[0] - k0[0], 1e-6)
        alpha = smoothstep((t - k0[0]) / span)
        for b in fk.bone_order:
            q0 = k0[1].get(b, quat_identity())
            q1 = k1[1].get(b, quat_identity())
            q = quat_slerp(q0, q1, alpha)
            if w_rot[b] and np.dot(w_rot[b][-1], q) < 0.0:
                q = -q
            w_rot[b].append(q)
        pd = (1.0 - alpha) * k0[2] + alpha * k1[2]
        w_ptrans.append(fk.bone_local_t["pelvis"] + pd)
        w_eyes.append(float((1.0 - alpha) * k0[3] + alpha * k1[3]))

    active_w_rot = {}
    for b, qs in w_rot.items():
        arr = np.array(qs, dtype=np.float32)
        if np.max(np.abs(arr - np.array([0, 0, 0, 1], dtype=np.float32))) > 1e-4 or b == "pelvis":
            active_w_rot[b] = arr
    animations.append({
        "name": "wake_groggy",
        "times": w_times,
        "rotations": active_w_rot,
        "pelvis_translations": np.array(w_ptrans, dtype=np.float32),
        "eyes_closed": np.array(w_eyes, dtype=np.float32),
    })

    # ------------------------------------------------------------------
    # 6. SHOWER (4.8 s loop) - efficient Mars hab shower under rain head
    #    IK hands alternate smoothly between washing hair/temples and arms/shoulders!
    # ------------------------------------------------------------------
    def pose_shower(t, u):
        w = 2.0 * math.pi * u
        wash_cycle = 0.5 - 0.5 * math.cos(w)          # 0 = hair, 1 = shoulders/arms
        scrub_l = math.sin(w * 4.0)
        scrub_r = math.cos(w * 4.0)

        head_pitch = 10.0 * (1.0 - wash_cycle) - 4.0 * wash_cycle
        head_yaw = 6.0 * math.sin(w * 2.0)

        p = merge_euler_pose(base, {
            "pelvis": (0.0, 2.0 * math.sin(w), 1.5 * math.sin(w)),
            "spine_01": (1.0, 0.0, -1.0 * math.sin(w)),
            "spine_02": (3.0 * (1.0 - wash_cycle) - 2.0 * wash_cycle, 0.0, 0.0),
            "spine_03": (3.5 * (1.0 - wash_cycle), 0.0, 0.0),
            "neck_01": (head_pitch * 0.45, head_yaw * 0.4, 0.0),
            "head": (head_pitch * 0.55, head_yaw * 0.6, 2.5 * math.sin(w)),
            "clavicle_l": (2.0, 0.0, -4.0 * (1.0 - wash_cycle)),
            "clavicle_r": (2.0, 0.0, 4.0 * (1.0 - wash_cycle)),
            "thigh_l": (2.5, 3.0, 4.5),
            "thigh_r": (2.5, -3.0, -4.5),
            "calf_l": (-5.0, 0.0, -2.5),
            "calf_r": (-5.0, 0.0, 2.5),
        })
        qm = euler_dict_to_quats(p)
        p_delta = fk.ground_pelvis_y(qm, foot_sole_offset_y)
        g_cur = fk.eval_global(qm, p_delta)
        hp, hq = g_cur["head"]
        sp, _ = g_cur["spine_03"]

        # Left hand target: hair temple -> right-shoulder/chest wash
        hair_l = hp + quat_rotate_vec(hq, np.array([-0.125, 0.095 + 0.018 * scrub_l, -0.025 + 0.02 * scrub_r]))
        body_l = sp + np.array([0.04 + 0.025 * scrub_l, 0.05 + 0.02 * scrub_r, -0.17])
        tgt_l = (1.0 - wash_cycle) * hair_l + wash_cycle * body_l

        # Right hand target: hair temple -> left-upper-arm/shoulder wash
        hair_r = hp + quat_rotate_vec(hq, np.array([0.125, 0.095 + 0.018 * scrub_r, -0.025 + 0.02 * scrub_l]))
        body_r = sp + np.array([-0.06 + 0.025 * scrub_r, 0.01 + 0.02 * scrub_l, -0.18])
        tgt_r = (1.0 - wash_cycle) * hair_r + wash_cycle * body_r

        solve_arm_ik(fk, qm, p_delta, "l", tgt_l, pole_dir=(-0.85, -0.35, -0.45))
        solve_arm_ik(fk, qm, p_delta, "r", tgt_r, pole_dir=(0.85, -0.35, -0.45))
        return qm, p_delta, 0.82

    sample_clip("shower", 4.8, 24, pose_shower, loop=True)

    # ------------------------------------------------------------------
    # 7. BRUSH_TEETH (3.6 s loop) - vanity mirror stance + exact IK right hand at mouth
    # ------------------------------------------------------------------
    def pose_brush(t, u):
        w = 2.0 * math.pi * u
        stroke = math.sin(w * 12.0)       # Brisk ~3.3 Hz brushing wrist motion
        side_shift = math.sin(w)          # Smoothly shifts across left/right teeth
        head_yaw = 5.0 * side_shift
        head_pitch = -4.0 + 1.5 * math.sin(w * 2.0)

        p = merge_euler_pose(base, {
            "pelvis": (-2.0, 2.0 * side_shift, 1.2 * side_shift),
            "spine_01": (-3.0, -1.5 * side_shift, -0.8 * side_shift),
            "spine_02": (-4.5, -1.0 * side_shift, 0.0),
            "spine_03": (-2.0, 0.0, 0.0),
            "neck_01": (3.0, head_yaw * 0.35, 0.0),
            "head": (head_pitch, head_yaw * 0.65, -2.0 * side_shift),
            # Grip fingers neatly around toothbrush handle!
            "index_01_r": (0.0, 0.0, -55.0), "index_02_r": (0.0, 0.0, -60.0), "index_03_r": (0.0, 0.0, -35.0),
            "middle_01_r": (0.0, 0.0, -65.0), "middle_02_r": (0.0, 0.0, -70.0), "middle_03_r": (0.0, 0.0, -40.0),
            "ring_01_r": (0.0, 0.0, -70.0), "ring_02_r": (0.0, 0.0, -72.0), "ring_03_r": (0.0, 0.0, -40.0),
            "pinky_01_r": (0.0, 0.0, -72.0), "pinky_02_r": (0.0, 0.0, -72.0), "pinky_03_r": (0.0, 0.0, -40.0),
            "thumb_01_r": (24.0, 26.0, -20.0), "thumb_02_r": (18.0, 12.0, -18.0),
            # Stable comfortable vanity stance
            "thigh_l": (4.0, 2.5, 4.0),
            "thigh_r": (3.0, -2.5, -4.0),
            "calf_l": (-5.0, 0.0, -2.5),
            "calf_r": (-4.0, 0.0, 2.5),
        })
        qm = euler_dict_to_quats(p)
        p_delta = fk.ground_pelvis_y(qm, foot_sole_offset_y)
        g_cur = fk.eval_global(qm, p_delta)
        hp, hq = g_cur["head"]
        pp, _ = g_cur["pelvis"]

        # Left hand rests naturally forward at counter/waist height
        tgt_l = np.array([pp[0] - 0.19, 0.90, pp[2] - 0.20])
        solve_arm_ik(fk, qm, p_delta, "l", tgt_l, pole_dir=(-0.75, -0.5, 0.45))

        # Right hand held cleanly in front & slightly right of mouth (lips are ~ (0, -0.025, -0.105) from head joint)
        mouth_local = np.array([
            0.072 + 0.016 * side_shift + 0.014 * stroke,
            -0.055 + 0.005 * math.cos(w * 12.0),
            -0.165,
        ])
        tgt_r = hp + quat_rotate_vec(hq, mouth_local)
        solve_arm_ik(
            fk, qm, p_delta, "r", tgt_r,
            pole_dir=(0.75, -0.70, -0.20),
            hand_extra_euler=(4.0 * stroke, 8.0 * stroke, 0.0),
        )
        return qm, p_delta, 0.0

    sample_clip("brush_teeth", 3.6, 30, pose_brush, loop=True)

    # Diagnostic FK printout to verify hand-to-mouth, eye-rub, shower & sleep clearance mathematically!
    q_bt, pd_bt, _ = pose_brush(0.0, 0.0)
    g_bt = fk.eval_global(q_bt, pd_bt)
    hp_bt, hq_bt = g_bt["head"]
    hr_p, hr_q = g_bt["hand_r"]
    mid_p = g_bt["middle_01_r"][0]
    mouth_w = hp_bt + quat_rotate_vec(hq_bt, np.array([0.0, -0.025, -0.105]))
    palm_local = quat_rotate_vec(quat_conj(hr_q), mid_p - hr_p)
    mouth_dir_local = quat_rotate_vec(quat_conj(hr_q), mouth_w - mid_p)
    mouth_dir_local /= max(np.linalg.norm(mouth_dir_local), 1e-8)
    print(f"[FK Check] brush_teeth: head={np.round(hp_bt, 3)}, hand_r={np.round(hr_p, 3)}, palm_local={np.round(palm_local, 4)}, mouth_dir_in_hand_r={np.round(mouth_dir_local, 4)}")

    g_rub = fk.eval_global(rub_q_a, sit_pelvis_delta)
    print(f"[FK Check] wake_rub:    head={np.round(g_rub['head'][0], 3)}, hand_r={np.round(g_rub['hand_r'][0], 3)}, delta={np.round(g_rub['hand_r'][0] - g_rub['head'][0], 3)}")

    q_sh, pd_sh, _ = pose_shower(0.0, 0.0)
    g_sh = fk.eval_global(q_sh, pd_sh)
    print(f"[FK Check] shower_hair: head={np.round(g_sh['head'][0], 3)}, hand_l={np.round(g_sh['hand_l'][0], 3)}, hand_r={np.round(g_sh['hand_r'][0], 3)}")

    g_sl = fk.eval_global(euler_dict_to_quats(sleep_pose_ref), sleep_pelvis_delta)
    print(f"[FK Check] sleep:       pelvis={np.round(g_sl['pelvis'][0], 3)}, head={np.round(g_sl['head'][0], 3)}, foot_l={np.round(g_sl['foot_l'][0], 3)}")

    return animations


# ---------------------------------------------------------------------------
# glTF 2.0 Binary (.glb) Writer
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
        if "morph_delta" in mesh_data and mesh_data["morph_delta"] is not None:
            md_acc = self.add_accessor(mesh_data["morph_delta"], 5126, "VEC3", 34962, include_minmax=True)
            prim["targets"] = [{"POSITION": md_acc}]
            mesh_obj["weights"] = [0.0]
            if target_names:
                mesh_obj["extras"] = {"targetNames": list(target_names)}

        idx = len(self.meshes)
        self.meshes.append(mesh_obj)
        return idx

    def write(self, out_path):
        self._align4()
        gltf = {
            "asset": {
                "version": "2.0",
                "generator": "Watney Protocol CC0 Character Builder (MakeHuman/MPFB2 CC0)",
            },
            "scene": 0,
            "scenes": [{"name": "CrewCharacter", "nodes": [0]}],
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
# Main Build Entrypoint
# ---------------------------------------------------------------------------
def main():
    print("Loading CC0 MakeHuman base mesh & metadata...")
    with open(os.path.join(MPFB_DATA, "3dobjs", "base.obj"), encoding="utf-8") as f:
        base_verts_dm, base_uvs, base_faces = parse_obj(f.read())

    with open(os.path.join(MPFB_DATA, "mesh_metadata", "basemesh_vertex_groups.json"), encoding="utf-8") as f:
        vgroups = json.load(f)

    # Expand vertex group ranges -> sets/lists
    def expand_vg(name):
        out = []
        for lo, hi in vgroups[name]:
            out.extend(range(lo, hi + 1))
        return out

    body_vert_set = set(expand_vg("body"))

    # ------------------------------------------------------------------
    # 1. Morph Dr. Tessa Lindholm (woman in her 30s, athletic astronaut, 1.68 m)
    # ------------------------------------------------------------------
    morphed_dm = base_verts_dm.copy()
    morph_recipe = [
        # Macro gender/age/muscle/weight (partition of unity = 1.00)
        # 84% young + 16% old -> realistic mid-30s facial & body maturity
        # 54% maxmuscle + 46% averagemuscle, lean weight -> runner/swimmer astronaut build
        ("macrodetails/universal-female-young-averagemuscle-averageweight.target.gz", 0.30),
        ("macrodetails/universal-female-young-maxmuscle-averageweight.target.gz", 0.36),
        ("macrodetails/universal-female-young-maxmuscle-minweight.target.gz", 0.18),
        ("macrodetails/universal-female-old-averagemuscle-averageweight.target.gz", 0.16),
        # Scandinavian/European heritage matching Dr. Tessa Lindholm
        ("macrodetails/caucasian-female-young.target.gz", 0.84),
        ("macrodetails/caucasian-female-old.target.gz", 0.16),
        # Healthy natural proportions
        ("macrodetails/proportions/female-young-maxmuscle-averageweight-idealproportions.target.gz", 0.35),
        # Subtle 34yo Scandinavian facial structure (natural character & relaxed lids, zero doll/mannequin look)
        ("cheek/l-cheek-bones-incr.target.gz", 0.22),
        ("cheek/r-cheek-bones-incr.target.gz", 0.22),
        ("cheek/l-cheek-volume-decr.target.gz", 0.14),
        ("cheek/r-cheek-volume-decr.target.gz", 0.14),
        ("eyes/l-eye-height1-decr.target.gz", 0.13),
        ("eyes/r-eye-height1-decr.target.gz", 0.13),
        ("mouth/mouth-angles-up.target.gz", 0.08),
        ("nose/nose-flaring-decr.target.gz", 0.10),
        ("head/head-oval.target.gz", 0.14),
    ]
    for rel, w in morph_recipe:
        apply_target(morphed_dm, load_target_gz(rel), w)

    # Eyes-closed expression morph delta (left + right closure)
    eyes_closed_delta_dm = np.zeros_like(morphed_dm)
    apply_target(eyes_closed_delta_dm, load_target_gz("expression/units/caucasian/eye-left-closure.target.gz"), 1.0)
    apply_target(eyes_closed_delta_dm, load_target_gz("expression/units/caucasian/eye-right-closure.target.gz"), 1.0)

    # Coordinate conversion: MakeHuman dm (+Z forward, Y-up) -> Godot meters (-Z forward, Y-up, feet at y=0, height=1.68m)
    body_ys_dm = morphed_dm[:13380, 1]
    min_y_dm = float(np.min(body_ys_dm))
    max_y_dm = float(np.max(body_ys_dm))
    raw_h_m = (max_y_dm - min_y_dm) * 0.1
    scale_to_m = 0.1 * (TARGET_HEIGHT_M / raw_h_m)
    print(f"Morphed height before normalization: {raw_h_m:.4f} m -> scaling to exact {TARGET_HEIGHT_M:.3f} m (factor={scale_to_m/0.1:.4f})")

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
    eyes_closed_delta_m = dm_delta_to_godot(eyes_closed_delta_dm)

    # ------------------------------------------------------------------
    # 2. Compute 53-bone game_engine skeleton directly from morphed body
    # ------------------------------------------------------------------
    with open(os.path.join(MPFB_DATA, "rigs", "standard", "rig.game_engine.json"), encoding="utf-8") as f:
        rig_def = json.load(f)
    with open(os.path.join(MPFB_DATA, "rigs", "standard", "weights.game_engine.json"), encoding="utf-8") as f:
        weights_def = json.load(f)["weights"]

    # Topological parent-first bone ordering
    bone_parents = {b: info.get("parent", "") for b, info in rig_def.items()}
    bone_order = []
    remaining = set(rig_def.keys())
    while remaining:
        progressed = False
        for b in sorted(remaining):
            p = bone_parents[b]
            if not p or p in bone_order:
                bone_order.append(b)
                remaining.remove(b)
                progressed = True
        if not progressed:
            raise RuntimeError("Cycle in skeleton hierarchy")
    bone_to_idx = {b: i for i, b in enumerate(bone_order)}

    bone_pos = {}
    for b in bone_order:
        hd = rig_def[b]["head"]
        strat = hd.get("strategy", "CUBE")
        if b == "Root":
            bone_pos[b] = np.array([0.0, 0.0, 0.0], dtype=np.float64)
        elif strat == "CUBE" and hd.get("cube_name") in vgroups:
            idxs = expand_vg(hd["cube_name"])
            bone_pos[b] = np.mean(morphed_m[idxs], axis=0)
        elif strat == "MEAN" and "vertex_indices" in hd:
            idxs = hd["vertex_indices"]
            bone_pos[b] = np.mean(morphed_m[idxs], axis=0)
        else:
            # Fallback to default_position (Blender Z-up meters -> Godot Y-up -Z forward)
            dp = hd["default_position"]
            bone_pos[b] = np.array([-dp[0], dp[2] - min_y_dm * 0.1, dp[1]], dtype=np.float64)

    # Build per-base-vertex weight table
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

    # Measure key anatomical landmarks
    l_eye_center = np.mean(morphed_m[expand_vg("joint-l-eye")], axis=0)
    r_eye_center = np.mean(morphed_m[expand_vg("joint-r-eye")], axis=0)
    eye_height_m = float(0.5 * (l_eye_center[1] + r_eye_center[1]))
    eye_z_m = float(0.5 * (l_eye_center[2] + r_eye_center[2]))
    foot_sole_offset_y = float(bone_pos["foot_l"][1])
    skin_landmarks = {
        "eye_y": eye_height_m,
        "eye_z": eye_z_m,
        "neck_y": float(bone_pos["neck_01"][1]),
        "knee_y": float(bone_pos["calf_l"][1]),
        "elbow_x": float(abs(bone_pos["lowerarm_r"][0])),
        "elbow_y": float(bone_pos["lowerarm_r"][1]),
        "wrist_x": float(abs(bone_pos["hand_r"][0])),
        "wrist_y": float(bone_pos["hand_r"][1]),
    }
    print(f"Landmarks: height={np.max(morphed_m[:13380, 1]):.3f} m, eye_height={eye_height_m:.3f} m, ankle_y={foot_sole_offset_y:.3f} m")

    # ------------------------------------------------------------------
    # 3. Fit CC0 meshes (body, high-poly eyes, eyebrows, eyelashes, hair, 3 outfits)
    # ------------------------------------------------------------------
    zf = zipfile.ZipFile(ASSETS_ZIP)

    def load_mhclo_asset(obj_zip_path, mhclo_zip_path, bind_bone=None, normal_push_m=0.0,
                         with_eyes_morph=False, weight_cleaner=None, face_filter=None):
        raw_v, uvs, faces = parse_obj(zf.read(obj_zip_path).decode("utf-8", "ignore"))
        if face_filter is not None:
            faces = [poly for poly in faces if face_filter(poly, raw_v, uvs)]
        mhclo = parse_mhclo(zf.read(mhclo_zip_path).decode("utf-8", "ignore"))
        fitted_dm, morph_dm = fit_mhclo_verts(
            mhclo, morphed_dm, eyes_closed_delta_dm if with_eyes_morph else None
        )
        fitted_m = dm_to_godot(fitted_dm)
        morph_m = dm_delta_to_godot(morph_dm) if morph_dm is not None else None
        if bind_bone is not None:
            j = np.zeros((len(fitted_m), 4), dtype=np.uint16)
            w = np.zeros((len(fitted_m), 4), dtype=np.float32)
            j[:, 0] = bone_to_idx[bind_bone]
            w[:, 0] = 1.0
        else:
            j, w = transfer_mhclo_weights(mhclo, base_weight_lists, bone_to_idx)
            if weight_cleaner is not None:
                weight_cleaner(raw_v, faces, j, w)
        mesh = build_indexed_mesh(
            fitted_m, uvs, faces, j, w,
            morph_delta=morph_m, normal_push_m=normal_push_m,
        )
        return mesh, raw_v, uvs, faces

    def clean_sleepwear_tee_weights(raw_v, faces, joints, weights):
        """
        Remove thigh bone weights from the cotton tee connected component so the hem
        drapes naturally over the waist during seated poses (wake_groggy) without pinching.
        """
        adj = defaultdict(set)
        for poly in faces:
            for k in range(len(poly)):
                a, b = poly[k][0], poly[(k + 1) % len(poly)][0]
                adj[a].add(b)
                adj[b].add(a)
        cid = np.full(len(raw_v), -1, dtype=np.int32)
        cmax = {}
        c = 0
        for vi in range(len(raw_v)):
            if cid[vi] != -1:
                continue
            st, ys = [vi], []
            while st:
                u = st.pop()
                if cid[u] != -1:
                    continue
                cid[u] = c
                ys.append(raw_v[u, 1])
                for nb in adj[u]:
                    if cid[nb] == -1:
                        st.append(nb)
            cmax[c] = max(ys)
            c += 1
        thigh_ids = {bone_to_idx["thigh_l"], bone_to_idx["thigh_r"]}
        pelvis_id = bone_to_idx["pelvis"]
        for vi in range(len(raw_v)):
            if cmax[cid[vi]] <= 2.0:
                continue  # Shorts & waistband keep normal leg weights
            changed = False
            removed_w = 0.0
            for k in range(4):
                if joints[vi, k] in thigh_ids and weights[vi, k] > 0.0:
                    removed_w += float(weights[vi, k])
                    weights[vi, k] = 0.0
                    changed = True
            if changed:
                s = float(np.sum(weights[vi]))
                if s > 1e-6:
                    # Blend removed thigh weight back into pelvis/existing torso weights
                    placed = False
                    for k in range(4):
                        if joints[vi, k] == pelvis_id:
                            weights[vi, k] += removed_w
                            placed = True
                            break
                    if not placed:
                        for k in range(4):
                            if weights[vi, k] == 0.0:
                                joints[vi, k] = pelvis_id
                                weights[vi, k] = removed_w
                                placed = True
                                break
                    weights[vi] /= float(np.sum(weights[vi]))
                else:
                    joints[vi, 0] = pelvis_id
                    weights[vi, 0] = 1.0

    print("Building meshes & fitting CC0 garments...")
    body_mesh = build_indexed_mesh(
        morphed_m, base_uvs, base_faces, body_joints, body_weights,
        morph_delta=eyes_closed_delta_m, allowed_verts=body_vert_set,
    )
    # Keep ONLY the two smooth high-poly inner eyeballs (strip outer transparent cornea shell mapped to bottom-right UV corner)
    def keep_inner_eyeballs(poly, _rv, uvs):
        return not all(uvs[ti][0] > 0.85 and uvs[ti][1] > 0.85 for _, ti in poly)

    eyes_mesh, *_ = load_mhclo_asset(
        "eyes/high-poly/high-poly.obj",
        "eyes/high-poly/high-poly.mhclo",
        bind_bone="head",
        face_filter=keep_inner_eyeballs,
    )
    brows_mesh, *_ = load_mhclo_asset("eyebrows/eyebrow001/eyebrow001.obj", "eyebrows/eyebrow001/eyebrow001.mhclo", bind_bone="head", normal_push_m=0.0011)
    lashes_mesh, *_ = load_mhclo_asset("eyelashes/eyelashes01/eyelashes01.obj", "eyelashes/eyelashes01/eyelashes01.mhclo", bind_bone="head", normal_push_m=0.0005, with_eyes_morph=True)
    hair_mesh, *_ = load_mhclo_asset("hair/ponytail01/ponytail01.obj", "hair/ponytail01/ponytail01.mhclo", bind_bone="head", normal_push_m=0.0015)

    sleep_mesh, sleep_raw_v, sleep_uvs, sleep_faces = load_mhclo_asset(
        "clothes/female_casualsuit02/female_casualsuit02.obj",
        "clothes/female_casualsuit02/female_casualsuit02.mhclo",
        normal_push_m=0.0055,
        weight_cleaner=clean_sleepwear_tee_weights,
    )
    duty_mesh, duty_raw_v, duty_uvs, duty_faces = load_mhclo_asset(
        "clothes/male_casualsuit01/male_casualsuit01.obj",
        "clothes/male_casualsuit01/male_casualsuit01.mhclo",
        normal_push_m=0.0062,
    )
    shoes_mesh, *_ = load_mhclo_asset(
        "clothes/shoes06/shoes06.obj",
        "clothes/shoes06/shoes06.mhclo",
        normal_push_m=0.0018,
    )
    wrap_allowed_bones = {
        b: bone_to_idx[b] for b in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r")
    }
    wrap_mesh = build_shower_wrap_mesh(morphed_m, body_joints, body_weights, bone_pos, wrap_allowed_bones)

    for nm, m in [
        ("Body", body_mesh), ("Eyes", eyes_mesh), ("Eyebrows", brows_mesh),
        ("Eyelashes", lashes_mesh), ("Hair", hair_mesh),
        ("Outfit_Sleepwear", sleep_mesh), ("Outfit_DutyJumpsuit", duty_mesh),
        ("Outfit_DutyShoes", shoes_mesh), ("Outfit_ShowerWrap", wrap_mesh),
    ]:
        print(f"  Mesh {nm:20s}: {len(m['positions']):6d} verts, {len(m['indices'])//3:6d} tris")

    # ------------------------------------------------------------------
    # 4. Bake Realistic 2048/1024 PBR Textures (Albedo + Normal + ORM)
    # ------------------------------------------------------------------
    print("Baking realistic 2048/1024 PBR textures (skin, eyes, hair, fabrics)...")
    skin_alb_jpg, skin_nrm_png, skin_orm_png = make_skin_textures(
        zf, morphed_m, base_uvs, base_faces, body_vert_set, skin_landmarks
    )
    eye_jpg = make_eye_texture(zf)
    hair_alb_png, hair_nrm_png, hair_orm_png = make_hair_textures(zf)
    brow_png = make_eyebrow_texture(zf)
    lash_png = make_eyelash_texture(zf)
    sleep_alb_jpg, sleep_nrm_png, sleep_orm_png = make_sleepwear_textures(zf, sleep_raw_v, sleep_uvs, sleep_faces)
    duty_alb_jpg, duty_nrm_png, duty_orm_png = make_duty_textures(zf, duty_raw_v, duty_uvs, duty_faces)
    shoes_alb_jpg, shoes_nrm_png, shoes_orm_png = make_shoes_textures(zf)
    wrap_alb_jpg, wrap_nrm_png, wrap_orm_png = make_shower_wrap_textures()

    # ------------------------------------------------------------------
    # 5. Author All 7 Smooth Skeletal Animations
    # ------------------------------------------------------------------
    print("Authoring 7 skeletal animations...")
    fk = SkeletonFK(bone_order, bone_parents, bone_pos)
    animations = build_all_animations(fk, foot_sole_offset_y, morphed_m, bone_pos)

    # ------------------------------------------------------------------
    # 6. Assemble Self-Contained glTF 2.0 (.glb)
    # ------------------------------------------------------------------
    print("Packaging glTF 2.0 binary (.glb)...")
    glb = GLBBuilder()

    # Textures & Materials (PBR Albedo + Normal + ORM; zero blur/refraction/blend overdraw)
    t_skin_a = glb.add_texture_jpeg(skin_alb_jpg, "skin_albedo")
    t_skin_n = glb.add_texture_png(skin_nrm_png, "skin_normal")
    t_skin_o = glb.add_texture_png(skin_orm_png, "skin_orm")
    t_eye = glb.add_texture_jpeg(eye_jpg, "eye_albedo")
    t_hair_a = glb.add_texture_png(hair_alb_png, "hair_albedo")
    t_hair_n = glb.add_texture_png(hair_nrm_png, "hair_normal")
    t_hair_o = glb.add_texture_png(hair_orm_png, "hair_orm")
    t_brow = glb.add_texture_png(brow_png, "brow_albedo")
    t_lash = glb.add_texture_png(lash_png, "lash_albedo")
    t_sleep_a = glb.add_texture_jpeg(sleep_alb_jpg, "sleepwear_albedo")
    t_sleep_n = glb.add_texture_png(sleep_nrm_png, "sleepwear_normal")
    t_sleep_o = glb.add_texture_png(sleep_orm_png, "sleepwear_orm")
    t_duty_a = glb.add_texture_jpeg(duty_alb_jpg, "duty_albedo")
    t_duty_n = glb.add_texture_png(duty_nrm_png, "duty_normal")
    t_duty_o = glb.add_texture_png(duty_orm_png, "duty_orm")
    t_shoes_a = glb.add_texture_jpeg(shoes_alb_jpg, "shoes_albedo")
    t_shoes_n = glb.add_texture_png(shoes_nrm_png, "shoes_normal")
    t_shoes_o = glb.add_texture_png(shoes_orm_png, "shoes_orm")
    t_wrap_a = glb.add_texture_jpeg(wrap_alb_jpg, "shower_wrap_albedo")
    t_wrap_n = glb.add_texture_png(wrap_nrm_png, "shower_wrap_normal")
    t_wrap_o = glb.add_texture_png(wrap_orm_png, "shower_wrap_orm")

    mat_skin = glb.add_material("Mat_Skin", base_tex=t_skin_a, normal_tex=t_skin_n, orm_tex=t_skin_o, normal_scale=0.55, metallic=0.0)
    mat_eye = glb.add_material("Mat_Eyes", base_tex=t_eye, roughness=0.04, metallic=0.0)
    mat_hair = glb.add_material("Mat_Hair", base_tex=t_hair_a, normal_tex=t_hair_n, orm_tex=t_hair_o, normal_scale=0.65, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.32, double_sided=True)
    mat_brow = glb.add_material("Mat_Eyebrows", base_tex=t_brow, roughness=0.74, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.22, double_sided=True)
    mat_lash = glb.add_material("Mat_Eyelashes", base_tex=t_lash, roughness=0.64, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.24, double_sided=True)
    mat_sleep = glb.add_material("Mat_Sleepwear", base_tex=t_sleep_a, normal_tex=t_sleep_n, orm_tex=t_sleep_o, normal_scale=0.85, metallic=0.0, double_sided=True)
    mat_duty = glb.add_material("Mat_DutyJumpsuit", base_tex=t_duty_a, normal_tex=t_duty_n, orm_tex=t_duty_o, normal_scale=0.88, metallic=0.0, double_sided=True)
    mat_shoes = glb.add_material("Mat_DutyShoes", base_tex=t_shoes_a, normal_tex=t_shoes_n, orm_tex=t_shoes_o, normal_scale=0.72, metallic=0.0)
    mat_wrap = glb.add_material("Mat_ShowerWrap", base_tex=t_wrap_a, normal_tex=t_wrap_n, orm_tex=t_wrap_o, normal_scale=0.95, metallic=0.0, double_sided=True)

    # Meshes
    m_body = glb.add_skinned_mesh("Body", body_mesh, mat_skin, target_names=["eyes_closed"])
    m_eyes = glb.add_skinned_mesh("Eyes", eyes_mesh, mat_eye)
    m_brows = glb.add_skinned_mesh("Eyebrows", brows_mesh, mat_brow)
    m_lashes = glb.add_skinned_mesh("Eyelashes", lashes_mesh, mat_lash, target_names=["eyes_closed"])
    m_hair = glb.add_skinned_mesh("Hair", hair_mesh, mat_hair)
    m_sleep = glb.add_skinned_mesh("Outfit_Sleepwear", sleep_mesh, mat_sleep)
    m_duty = glb.add_skinned_mesh("Outfit_DutyJumpsuit", duty_mesh, mat_duty)
    m_shoes = glb.add_skinned_mesh("Outfit_DutyShoes", shoes_mesh, mat_shoes)
    m_wrap = glb.add_skinned_mesh("Outfit_ShowerWrap", wrap_mesh, mat_wrap)

    # Nodes:
    # 0: TessaRig (root)
    # 1..53: Skeleton joint nodes
    # 54..62: Skinned Mesh nodes
    glb.nodes.append({"name": "TessaRig", "children": []})  # node 0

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

    # Wire joint hierarchy
    for b in bone_order:
        ni = joint_node_indices[b]
        p = bone_parents[b]
        if not p:
            glb.nodes[0]["children"].append(ni)
        else:
            pni = joint_node_indices[p]
            glb.nodes[pni].setdefault("children", []).append(ni)

    # Inverse bind matrices (column-major 4x4: pure translation by -bone_pos[b]!)
    ibms = np.zeros((len(bone_order), 16), dtype=np.float32)
    for i, b in enumerate(bone_order):
        m = np.eye(4, dtype=np.float32)
        p = bone_pos[b]
        m[0, 3] = -float(p[0])
        m[1, 3] = -float(p[1])
        m[2, 3] = -float(p[2])
        ibms[i] = m.T.reshape(16)  # Column-major for glTF!
    ibm_acc = glb.add_accessor(ibms, 5126, "MAT4")

    glb.skins.append({
        "name": "CrewSkeleton",
        "inverseBindMatrices": ibm_acc,
        "joints": [joint_node_indices[b] for b in bone_order],
        "skeleton": joint_node_indices["Root"],
    })

    # Add skinned mesh nodes as children of root node 0
    mesh_nodes = {}
    for nm, midx in [
        ("Body", m_body), ("Eyes", m_eyes), ("Eyebrows", m_brows),
        ("Eyelashes", m_lashes), ("Hair", m_hair),
        ("Outfit_Sleepwear", m_sleep), ("Outfit_DutyJumpsuit", m_duty),
        ("Outfit_DutyShoes", m_shoes), ("Outfit_ShowerWrap", m_wrap),
    ]:
        ni = len(glb.nodes)
        mesh_nodes[nm] = ni
        glb.nodes.append({"name": nm, "mesh": midx, "skin": 0})
        glb.nodes[0]["children"].append(ni)

    # Export all 7 animations
    for anim in animations:
        time_acc = glb.add_accessor(anim["times"], 5126, "SCALAR", include_minmax=True)
        samplers = []
        channels = []

        # Pelvis translation
        pt_acc = glb.add_accessor(anim["pelvis_translations"], 5126, "VEC3")
        s_pt = len(samplers)
        samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": pt_acc})
        channels.append({
            "sampler": s_pt,
            "target": {"node": joint_node_indices["pelvis"], "path": "translation"},
        })

        # Bone rotations
        for b, q_arr in anim["rotations"].items():
            q_acc = glb.add_accessor(q_arr, 5126, "VEC4")
            si = len(samplers)
            samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": q_acc})
            channels.append({
                "sampler": si,
                "target": {"node": joint_node_indices[b], "path": "rotation"},
            })

        # Facial eyes_closed morph target on both Body and Eyelashes!
        ec_acc = glb.add_accessor(anim["eyes_closed"], 5126, "SCALAR")
        s_ec = len(samplers)
        samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": ec_acc})
        for mn in ("Body", "Eyelashes"):
            channels.append({
                "sampler": s_ec,
                "target": {"node": mesh_nodes[mn], "path": "weights"},
            })

        glb.animations.append({
            "name": anim["name"],
            "channels": channels,
            "samplers": samplers,
        })

    glb.write(OUT_GLB)
    size_mb = os.path.getsize(OUT_GLB) / (1024 * 1024)
    print(f"SUCCESS: Wrote {OUT_GLB} ({size_mb:.2f} MB, {len(bone_order)} bones, {len(animations)} animations)")


if __name__ == "__main__":
    main()
