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
# Procedural + CC0 Texture Bakers (Lean 512/1024 Opaque PBR PNGs)
# ---------------------------------------------------------------------------
def img_to_png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_skin_texture(zf):
    """Blend 80% young_caucasian_female2 + 20% middleage_caucasian_female -> authentic 34yo natural skin."""
    im1 = Image.open(io.BytesIO(zf.read("skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png"))).convert("RGB")
    im2 = Image.open(io.BytesIO(zf.read("skins/middleage_caucasian_female/middleage_lightskinned_female_diffuse.png"))).convert("RGB")
    im1 = im1.resize((1024, 1024), Image.Resampling.LANCZOS)
    im2 = im2.resize((1024, 1024), Image.Resampling.LANCZOS)
    a1 = np.asarray(im1, dtype=np.float32)
    a2 = np.asarray(im2, dtype=np.float32)
    blended = a1 * 0.80 + a2 * 0.20
    # Subtle natural warmth & slight contrast refinement (no makeup, realistic hab lighting)
    blended[:, :, 0] *= 1.01
    blended[:, :, 1] *= 0.995
    blended[:, :, 2] *= 0.98
    blended = np.clip(blended, 0, 255).astype(np.uint8)
    return img_to_png_bytes(Image.fromarray(blended, "RGB"))


def make_eye_texture(zf):
    """Realistic Scandinavian blue-grey iris from CC0 grey_eye.png."""
    im = Image.open(io.BytesIO(zf.read("eyes/materials/grey_eye.png"))).convert("RGB")
    im = im.resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    # Slight cool slate-blue nudge to the iris while keeping natural sclera
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 1.05, 0, 255)
    return img_to_png_bytes(Image.fromarray(arr.astype(np.uint8), "RGB"))


def make_hair_texture(zf):
    """Warm dark-blonde / light ash-brown ponytail hair matching Dr. Tessa Lindholm."""
    im = Image.open(io.BytesIO(zf.read("hair/ponytail01/ponytail01_diffuse.png"))).convert("RGBA")
    im = im.resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    # Luminance of original strands -> recolor to natural dark blonde / light brown
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    # Rich dark-blonde / honey-ash-brown hair palette
    arr[:, :, 0] = np.clip((lum ** 0.88) * 188.0 + 18.0, 0, 255)
    arr[:, :, 1] = np.clip((lum ** 0.92) * 152.0 + 14.0, 0, 255)
    arr[:, :, 2] = np.clip((lum ** 0.98) * 106.0 + 10.0, 0, 255)
    return img_to_png_bytes(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def make_eyebrow_texture(zf):
    """Natural soft dark-blonde / warm ash-brown eyebrow texture (zero harsh black blockiness)."""
    im = Image.open(io.BytesIO(zf.read("eyebrows/eyebrow001/eyebrow001.png"))).convert("RGBA")
    im = im.resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    # Replace dark charcoal eyebrow RGB with soft warm medium ash-brown matching dark-blonde hair
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    arr[:, :, 0] = np.clip(92.0 + lum * 74.0, 0, 255)
    arr[:, :, 1] = np.clip(74.0 + lum * 58.0, 0, 255)
    arr[:, :, 2] = np.clip(54.0 + lum * 42.0, 0, 255)
    return img_to_png_bytes(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def make_eyelash_texture(zf):
    """Delicate natural dark-brown eyelashes (no heavy clumpy black mascara look)."""
    im = Image.open(io.BytesIO(zf.read("eyelashes/eyelashes01/eyelashes01.png"))).convert("RGBA")
    im = im.resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.5 + 48.0, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.5 + 36.0, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.5 + 26.0, 0, 255)
    # Trim wispy outer alpha fringe cleanly so lower lashes look delicate under alpha scissor
    arr[:, :, 3] = np.clip((arr[:, :, 3] - 42.0) * 1.18, 0, 255)
    return img_to_png_bytes(Image.fromarray(arr.astype(np.uint8), "RGBA"))


def rasterize_component_mask(uvs, faces, face_labels, size=1024):
    """Rasterize face label IDs (1..K) into a UV image mask with dilation to prevent seam bleed."""
    mask_img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask_img)
    for poly, lbl in zip(faces, face_labels):
        pts = [(uvs[ti][0] * (size - 1), uvs[ti][1] * (size - 1)) for _, ti in poly]
        draw.polygon(pts, fill=int(lbl))
    # Dilate mask labels cleanly into gutter pixels
    arr = np.asarray(mask_img, dtype=np.uint8)
    for _ in range(10):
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


def make_sleepwear_textures(zf, obj_verts, obj_uvs, obj_faces):
    """
    Logo-free Mars hab sleepwear (female_casualsuit02):
    - Connected component tee -> breathable muted slate-grey cotton (#636d78)
    - Connected component shorts -> dark navy athletic sleep shorts (#243143)
    - Waistband trim -> muted steel navy (#324256)
    Multiplied cleanly with the real CC0 AO map + subtle jersey weave grain!
    """
    size = 1024
    # Classify connected components by vertex Y bounds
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

    # Label faces: 1 = tee (max_y > 2.0), 2 = shorts (min_y < -0.5), 3 = waistband
    face_labels = []
    for poly in obj_faces:
        v0 = poly[0][0]
        my = comp_max_y[comp_id[v0]]
        if my > 2.0:
            face_labels.append(1)  # Cotton tee
        elif my > 0.5:
            face_labels.append(2)  # Shorts
        else:
            face_labels.append(3)  # Waistband / drawstring

    mask = rasterize_component_mask(obj_uvs, obj_faces, face_labels, size)

    ao = Image.open(io.BytesIO(zf.read("clothes/female_casualsuit02/female_casualsuit02_ao.png"))).convert("L")
    ao = ao.resize((size, size), Image.Resampling.LANCZOS)
    ao_f = np.asarray(ao, dtype=np.float32) / 255.0
    # Lift deep AO slightly so folds look natural, not muddy
    ao_f = 0.28 + 0.72 * ao_f

    # Subtle woven cotton jersey texture
    rng = np.random.default_rng(42)
    grain = rng.normal(1.0, 0.018, (size, size)).astype(np.float32)
    yy, xx = np.mgrid[0:size, 0:size]
    weave = 1.0 + 0.012 * np.sin(xx * 0.9) * np.cos(yy * 0.9)

    albedo = np.zeros((size, size, 3), dtype=np.float32)
    palette = {
        0: (98.0, 108.0, 118.0),
        1: (106.0, 116.0, 127.0),  # Muted slate-grey cotton tee
        2: (40.0, 52.0, 69.0),     # Dark navy athletic sleep shorts
        3: (54.0, 66.0, 84.0),     # Subtle elastic waistband
    }
    for k, rgb in palette.items():
        m = mask == k
        for c in range(3):
            albedo[:, :, c] = np.where(m, rgb[c], albedo[:, :, c])

    albedo *= (ao_f * grain * weave)[:, :, None]
    albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")

    nrm = Image.open(io.BytesIO(zf.read("clothes/female_casualsuit02/female_casualsuit02_normal.png"))).convert("RGB")
    nrm = nrm.resize((512, 512), Image.Resampling.LANCZOS)
    return img_to_png_bytes(albedo_img), img_to_png_bytes(nrm)


def make_duty_textures(zf, obj_verts, obj_uvs, obj_faces):
    """
    Mars Hab H2 Duty Jumpsuit / Two-Piece Utility Uniform (male_casualsuit01 fitted to Tessa):
    - Upper collared long-sleeve utility shirt -> muted sage-slate (#4f615a)
    - Utility cargo trousers -> dark charcoal-slate (#323a42)
    - Webbed belt -> matte tactical charcoal (#22262a)
    - Crisp H2/ECLSS subtle mission patch on upper sleeve
    """
    size = 1024
    # Classify faces by 3D vertex Y height in MakeHuman dm space:
    # shirt > 1.84, belt in [1.38, 1.84], utility trousers < 1.38
    face_labels = []
    for poly in obj_faces:
        ys = [obj_verts[vi, 1] for vi, _ in poly]
        yc = sum(ys) / len(ys)
        if yc > 1.84:
            face_labels.append(1)  # Sage-slate utility shirt
        elif yc > 1.38:
            face_labels.append(3)  # Matte dark webbed belt
        else:
            face_labels.append(2)  # Dark charcoal-slate utility trousers

    mask = rasterize_component_mask(obj_uvs, obj_faces, face_labels, size)

    ao = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit01/male_casualsuit01_ao.png"))).convert("L")
    ao = ao.resize((size, size), Image.Resampling.LANCZOS)
    ao_f = 0.30 + 0.70 * (np.asarray(ao, dtype=np.float32) / 255.0)

    # Also extract fine seam/pocket luminance detail from original diffuse!
    orig = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit01/male_casualsuit01_diffuse.png"))).convert("RGB")
    orig = orig.resize((size, size), Image.Resampling.LANCZOS)
    o_arr = np.asarray(orig, dtype=np.float32)
    o_lum = (0.299 * o_arr[:, :, 0] + 0.587 * o_arr[:, :, 1] + 0.114 * o_arr[:, :, 2]) / 255.0
    # High-pass subtle detail around mean so seams, collar, buttons & creases pop!
    o_blur = np.asarray(
        Image.fromarray(np.clip(o_lum * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)),
        dtype=np.float32,
    ) / 255.0
    detail = np.clip(1.0 + (o_lum - o_blur) * 1.15, 0.65, 1.35)

    yy, xx = np.mgrid[0:size, 0:size]
    twill = 1.0 + 0.018 * np.sin((xx + yy) * 0.85)

    albedo = np.zeros((size, size, 3), dtype=np.float32)
    palette = {
        0: (78.0, 96.0, 89.0),
        1: (82.0, 100.0, 93.0),   # Muted sage-slate Mars hab utility shirt
        2: (52.0, 59.0, 67.0),    # Dark charcoal-slate utility trousers
        3: (35.0, 39.0, 44.0),    # Matte webbed utility belt
    }
    for k, rgb in palette.items():
        m = mask == k
        for c in range(3):
            albedo[:, :, c] = np.where(m, rgb[c], albedo[:, :, c])

    albedo *= (ao_f * detail * twill)[:, :, None]
    albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")

    nrm = Image.open(io.BytesIO(zf.read("clothes/male_casualsuit01/male_casualsuit01_normal.png"))).convert("RGB")
    nrm = nrm.resize((512, 512), Image.Resampling.LANCZOS)
    return img_to_png_bytes(albedo_img), img_to_png_bytes(nrm)


def make_shoes_texture(zf):
    """Recolor shoes06 to sleek matte charcoal-slate lightweight hab sneakers + grey ankle socks."""
    im = Image.open(io.BytesIO(zf.read("clothes/shoes06/shoes06_diffuse.png"))).convert("RGB")
    im = im.resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    # Desaturate blue sneakers into muted dark charcoal-slate while preserving sole & stitching
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    out = np.stack([lum * 0.86, lum * 0.89, lum * 0.94], axis=-1)
    return img_to_png_bytes(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB"))


def make_shower_wrap_textures():
    """Crisp charcoal waffle-weave microfiber towel albedo + normal map (512x512)."""
    size = 512
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    # Waffle-weave cellular heightfield
    u = xx * (2.0 * math.pi * 64.0 / size)
    v = yy * (2.0 * math.pi * 64.0 / size)
    h = 0.5 + 0.25 * np.cos(u) + 0.25 * np.cos(v) + 0.14 * np.cos(u) * np.cos(v)
    rng = np.random.default_rng(7)
    h += rng.normal(0.0, 0.04, h.shape).astype(np.float32)

    # Charcoal microfiber albedo (#3a4047 with subtle waffle recess shading)
    shade = 0.78 + 0.26 * h
    albedo = np.stack([
        58.0 * shade,
        64.0 * shade,
        71.0 * shade,
    ], axis=-1)
    albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")

    # Derive tangent-space normal map from waffle heightfield
    dh_dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 1.8
    dh_dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 1.8
    nx = -dh_dx
    ny = -dh_dy
    nz = np.ones_like(h)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.stack([
        (nx / nl * 0.5 + 0.5) * 255.0,
        (ny / nl * 0.5 + 0.5) * 255.0,
        (nz / nl * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    nrm_img = Image.fromarray(np.clip(nrm, 0, 255).astype(np.uint8), "RGB")
    return img_to_png_bytes(albedo_img), img_to_png_bytes(nrm_img)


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
        # Right eye / brow in head-local coords: (+0.032, +0.068, -0.095)
        eye_world = hp + quat_rotate_vec(hq, np.array([0.042, 0.055, -0.115]) + np.array(eye_offset))
        solve_arm_ik(fk, qm, sit_pelvis_delta, "r", eye_world, pole_dir=(0.75, -0.55, -0.45), hand_extra_euler=(10.0, 15.0, 15.0))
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

    def add_material(self, name, base_tex=None, normal_tex=None, base_color=(1, 1, 1, 1),
                     roughness=0.75, metallic=0.0, alpha_mode="OPAQUE", alpha_cutoff=0.5,
                     double_sided=False):
        pbr = {
            "baseColorFactor": list(base_color),
            "roughnessFactor": float(roughness),
            "metallicFactor": float(metallic),
        }
        if base_tex is not None:
            pbr["baseColorTexture"] = {"index": base_tex}
        mat = {
            "name": name,
            "pbrMetallicRoughness": pbr,
            "alphaMode": alpha_mode,
            "doubleSided": bool(double_sided),
        }
        if alpha_mode == "MASK":
            mat["alphaCutoff"] = float(alpha_cutoff)
        if normal_tex is not None:
            mat["normalTexture"] = {"index": normal_tex, "scale": 0.75}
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
    foot_sole_offset_y = float(bone_pos["foot_l"][1])
    print(f"Landmarks: height={np.max(morphed_m[:13380, 1]):.3f} m, eye_height={eye_height_m:.3f} m, ankle_y={foot_sole_offset_y:.3f} m")

    # ------------------------------------------------------------------
    # 3. Fit CC0 meshes (body, eyes, eyebrows, eyelashes, hair, 3 outfits)
    # ------------------------------------------------------------------
    zf = zipfile.ZipFile(ASSETS_ZIP)

    def load_mhclo_asset(obj_zip_path, mhclo_zip_path, bind_bone=None, normal_push_m=0.0, with_eyes_morph=False):
        raw_v, uvs, faces = parse_obj(zf.read(obj_zip_path).decode("utf-8", "ignore"))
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
        mesh = build_indexed_mesh(
            fitted_m, uvs, faces, j, w,
            morph_delta=morph_m, normal_push_m=normal_push_m,
        )
        return mesh, raw_v, uvs, faces

    print("Building meshes & fitting CC0 garments...")
    body_mesh = build_indexed_mesh(
        morphed_m, base_uvs, base_faces, body_joints, body_weights,
        morph_delta=eyes_closed_delta_m, allowed_verts=body_vert_set,
    )
    eyes_mesh, *_ = load_mhclo_asset("eyes/low-poly/low-poly.obj", "eyes/low-poly/low-poly.mhclo", bind_bone="head")
    brows_mesh, *_ = load_mhclo_asset("eyebrows/eyebrow001/eyebrow001.obj", "eyebrows/eyebrow001/eyebrow001.mhclo", bind_bone="head", normal_push_m=0.0006)
    lashes_mesh, *_ = load_mhclo_asset("eyelashes/eyelashes01/eyelashes01.obj", "eyelashes/eyelashes01/eyelashes01.mhclo", bind_bone="head", normal_push_m=0.0004, with_eyes_morph=True)
    hair_mesh, *_ = load_mhclo_asset("hair/ponytail01/ponytail01.obj", "hair/ponytail01/ponytail01.mhclo", bind_bone="head", normal_push_m=0.0024)

    sleep_mesh, sleep_raw_v, sleep_uvs, sleep_faces = load_mhclo_asset(
        "clothes/female_casualsuit02/female_casualsuit02.obj",
        "clothes/female_casualsuit02/female_casualsuit02.mhclo",
        normal_push_m=0.0055,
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
    # 4. Bake Clean Lean PBR Textures
    # ------------------------------------------------------------------
    print("Baking clean PBR textures...")
    skin_png = make_skin_texture(zf)
    eye_png = make_eye_texture(zf)
    hair_png = make_hair_texture(zf)
    brow_png = make_eyebrow_texture(zf)
    lash_png = make_eyelash_texture(zf)
    sleep_alb_png, sleep_nrm_png = make_sleepwear_textures(zf, sleep_raw_v, sleep_uvs, sleep_faces)
    duty_alb_png, duty_nrm_png = make_duty_textures(zf, duty_raw_v, duty_uvs, duty_faces)
    shoes_png = make_shoes_texture(zf)
    wrap_alb_png, wrap_nrm_png = make_shower_wrap_textures()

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

    # Textures & Materials (100% opaque or alpha-scissor PBR; zero blur/refraction/blend overdraw)
    t_skin = glb.add_texture_png(skin_png, "skin_albedo")
    t_eye = glb.add_texture_png(eye_png, "eye_albedo")
    t_hair = glb.add_texture_png(hair_png, "hair_albedo")
    t_brow = glb.add_texture_png(brow_png, "brow_albedo")
    t_lash = glb.add_texture_png(lash_png, "lash_albedo")
    t_sleep_a = glb.add_texture_png(sleep_alb_png, "sleepwear_albedo")
    t_sleep_n = glb.add_texture_png(sleep_nrm_png, "sleepwear_normal")
    t_duty_a = glb.add_texture_png(duty_alb_png, "duty_albedo")
    t_duty_n = glb.add_texture_png(duty_nrm_png, "duty_normal")
    t_shoes = glb.add_texture_png(shoes_png, "shoes_albedo")
    t_wrap_a = glb.add_texture_png(wrap_alb_png, "shower_wrap_albedo")
    t_wrap_n = glb.add_texture_png(wrap_nrm_png, "shower_wrap_normal")

    mat_skin = glb.add_material("Mat_Skin", base_tex=t_skin, roughness=0.56, metallic=0.0)
    mat_eye = glb.add_material("Mat_Eyes", base_tex=t_eye, roughness=0.08, metallic=0.0)
    mat_hair = glb.add_material("Mat_Hair", base_tex=t_hair, roughness=0.58, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.34, double_sided=True)
    mat_brow = glb.add_material("Mat_Eyebrows", base_tex=t_brow, roughness=0.72, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.28, double_sided=True)
    mat_lash = glb.add_material("Mat_Eyelashes", base_tex=t_lash, roughness=0.65, metallic=0.0, alpha_mode="MASK", alpha_cutoff=0.28, double_sided=True)
    mat_sleep = glb.add_material("Mat_Sleepwear", base_tex=t_sleep_a, normal_tex=t_sleep_n, roughness=0.86, metallic=0.0, double_sided=True)
    mat_duty = glb.add_material("Mat_DutyJumpsuit", base_tex=t_duty_a, normal_tex=t_duty_n, roughness=0.82, metallic=0.0, double_sided=True)
    mat_shoes = glb.add_material("Mat_DutyShoes", base_tex=t_shoes, roughness=0.72, metallic=0.0)
    mat_wrap = glb.add_material("Mat_ShowerWrap", base_tex=t_wrap_a, normal_tex=t_wrap_n, roughness=0.92, metallic=0.0, double_sided=True)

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
