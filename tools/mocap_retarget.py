#!/usr/bin/env python3
"""
Optical Motion-Capture BVH Retargeting for Watney Protocol CrewVisualRig.

Retargets real 120 Hz Vicon optical motion capture from the Carnegie Mellon
University (CMU) Graphics Lab Motion Capture Database (MotionBuilder-friendly
BVH conversion by Bruce Hahne; free for commercial and non-commercial use;
funded by NSF EIA-0196217) onto Tessa's identity-rest-rotation 53-bone
MakeHuman game_engine skeleton.

Key guarantees:
  1. Canonical anatomical frame retargeting (cancels T-pose vs A-pose arm drop,
     MakeHuman's 41-deg rest elbow flexion, and 6-deg rest leg splay).
  2. Exact C1-smooth cyclic loop closure using real mocap overlap frames before
     and after the extracted stride cycle.
  3. Exact 0.0 mm floor contact audited against Tessa's real skinned sole
     vertices (foot_l/r + ball_l/r) with smooth heel-strike -> flat midstance
     -> forefoot/toe-off roll.
  4. Hip/towel lateral clearance guard so hands swing naturally outside the body.
  5. Exact stance-foot velocity measurement (m/s) for zero-skating speed calibration.
"""

import math
import os
import numpy as np


def _rot_mat_axis(axis, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    if axis == "X":
        return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)
    if axis == "Y":
        return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def mat_to_quat(R):
    """3x3 orthonormal rotation matrix -> unit quaternion [x, y, z, w]."""
    tr = R[0, 0] + R[1, 1] + R[2, 2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (R[2, 1] - R[1, 2]) / s
        y = (R[0, 2] - R[2, 0]) / s
        z = (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2.0
        w = (R[2, 1] - R[1, 2]) / s
        x = 0.25 * s
        y = (R[0, 1] + R[1, 0]) / s
        z = (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2.0
        w = (R[0, 2] - R[2, 0]) / s
        x = (R[0, 1] + R[1, 0]) / s
        y = 0.25 * s
        z = (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2.0
        w = (R[1, 0] - R[0, 1]) / s
        x = (R[0, 2] + R[2, 0]) / s
        y = (R[1, 2] + R[2, 1]) / s
        z = 0.25 * s
    q = np.array([x, y, z, w], dtype=np.float64)
    n = np.linalg.norm(q)
    return q / n if n > 1e-12 else np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64)


def quat_to_mat(q):
    x, y, z, w = q / max(np.linalg.norm(q), 1e-12)
    return np.array([
        [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
        [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
        [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)],
    ], dtype=np.float64)


def quat_mul(q1, q2):
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    return np.array([
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
    ], dtype=np.float64)


def quat_conj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]], dtype=np.float64)


def quat_slerp(q1, q2, t):
    q1 = q1 / max(np.linalg.norm(q1), 1e-12)
    q2 = q2 / max(np.linalg.norm(q2), 1e-12)
    dot = float(np.dot(q1, q2))
    if dot < 0.0:
        q2 = -q2
        dot = -dot
    if dot > 0.9995:
        r = q1 + t * (q2 - q1)
        return r / max(np.linalg.norm(r), 1e-12)
    th = math.acos(min(1.0, max(-1.0, dot)))
    st = math.sin(th)
    return (math.sin((1.0 - t) * th) * q1 + math.sin(t * th) * q2) / st


def euler_xyz_to_mat(rx_deg, ry_deg, rz_deg):
    """Rz(rz) @ Ry(ry) @ Rx(rx) matching build_crew_rig.quat_from_euler_xyz."""
    return _rot_mat_axis("Z", rz_deg) @ _rot_mat_axis("Y", ry_deg) @ _rot_mat_axis("X", rx_deg)


def mat_to_euler_xyz_deg(R):
    """Extract (rx, ry, rz) degrees for R = Rz(rz) @ Ry(ry) @ Rx(rx)."""
    sy = -R[2, 0]
    cy = math.sqrt(max(0.0, 1.0 - sy * sy))
    if cy > 1e-6:
        rx = math.degrees(math.atan2(R[2, 1], R[2, 2]))
        ry = math.degrees(math.asin(max(-1.0, min(1.0, sy))))
        rz = math.degrees(math.atan2(R[1, 0], R[0, 0]))
    else:
        rx = math.degrees(math.atan2(-R[1, 2], R[1, 1]))
        ry = math.degrees(math.asin(max(-1.0, min(1.0, sy))))
        rz = 0.0
    return rx, ry, rz


def _smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _make_frame(primary_vec, hint_vec, primary_axis="y", hint_axis="z"):
    p = primary_vec / max(np.linalg.norm(primary_vec), 1e-12)
    h = hint_vec - np.dot(hint_vec, p) * p
    hn = np.linalg.norm(h)
    if hn < 1e-6:
        alt = np.array([0.0, 0.0, -1.0]) if abs(p[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        h = alt - np.dot(alt, p) * p
        hn = np.linalg.norm(h)
    h = h / hn
    if primary_axis == "y" and hint_axis == "z":
        ey, ez = p, h
        ex = np.cross(ey, ez)
    elif primary_axis == "x" and hint_axis == "y":
        ex, ey = p, h
        ez = np.cross(ex, ey)
    else:
        raise ValueError("Unsupported axis pair")
    return np.column_stack([ex, ey, ez])


def parse_bvh(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    joints = []
    stack = []
    idx = 0
    while idx < len(lines):
        toks = lines[idx].strip().split()
        if not toks:
            idx += 1
            continue
        if toks[0] in ("ROOT", "JOINT"):
            parent = stack[-1] if stack else None
            joints.append({
                "name": toks[1],
                "parent": parent,
                "offset": np.zeros(3, dtype=np.float64),
                "channels": [],
                "is_end": False,
            })
            stack.append(len(joints) - 1)
        elif toks[0] == "End":
            parent = stack[-1]
            joints.append({
                "name": joints[parent]["name"] + "_End",
                "parent": parent,
                "offset": np.zeros(3, dtype=np.float64),
                "channels": [],
                "is_end": True,
            })
            stack.append(len(joints) - 1)
        elif toks[0] == "OFFSET":
            joints[stack[-1]]["offset"] = np.array(
                [float(toks[1]), float(toks[2]), float(toks[3])], dtype=np.float64
            )
        elif toks[0] == "CHANNELS":
            joints[stack[-1]]["channels"] = toks[2:]
        elif toks[0] == "}":
            stack.pop()
        elif toks[0] == "MOTION":
            idx += 1
            break
        idx += 1
    dt = float(lines[idx + 1].split(":")[1])
    frames = []
    for line in lines[idx + 2:]:
        line = line.strip()
        if line:
            frames.append([float(x) for x in line.split()])
    return joints, dt, np.array(frames, dtype=np.float64)


def eval_bvh_fk(joints, frame):
    gpos = [None] * len(joints)
    grot = [None] * len(joints)
    ch_i = 0
    for ji, j in enumerate(joints):
        pos = j["offset"].copy()
        R = np.eye(3, dtype=np.float64)
        for ch in j["channels"]:
            v = frame[ch_i]
            ch_i += 1
            if ch == "Xposition":
                pos[0] = v
            elif ch == "Yposition":
                pos[1] = v
            elif ch == "Zposition":
                pos[2] = v
            elif ch == "Xrotation":
                R = R @ _rot_mat_axis("X", v)
            elif ch == "Yrotation":
                R = R @ _rot_mat_axis("Y", v)
            elif ch == "Zrotation":
                R = R @ _rot_mat_axis("Z", v)
        p = j["parent"]
        if p is None:
            gpos[ji] = pos
            grot[ji] = R
        else:
            gpos[ji] = gpos[p] + grot[p] @ pos
            grot[ji] = grot[p] @ R
    return {j["name"]: (gpos[i], grot[i]) for i, j in enumerate(joints)}


def _cyclic_smooth_1d(vals, passes=2):
    arr = np.array(vals, dtype=np.float64)
    n = len(arr)
    for _ in range(passes):
        nxt = np.empty_like(arr)
        for i in range(n):
            nxt[i] = 0.25 * arr[(i - 1) % n] + 0.50 * arr[i] + 0.25 * arr[(i + 1) % n]
        arr = nxt
    return arr


def retarget_cmu_walk_clip(
    bvh_path,
    fa,
    fb,
    fk,
    foot_sole_offset_y,
    set_finger_curl_fn,
    n_out=36,
    overlap_frames=14,
    arm_abduct_deg=5.5,
    pelvis_roll_scale=0.62,
    posture_offsets=None,
    eyes_closed_val=0.0,
    min_hand_x_clearance=0.210,
):
    """
    Retarget a steady-state CMU BVH walk cycle [fa..fb] onto Tessa's SkeletonFK.

    Returns dict:
      duration: float (seconds)
      times: np.ndarray (n_out + 1,) float32
      q_frames: list[dict[bone -> quat_xyzw]] length n_out + 1
      pelvis_deltas: list[np.ndarray(3,)] length n_out + 1
      eyes_closed: list[float] length n_out + 1
      metrics: dict (stride_m, ref_speed_mps, sole_y_min_mm, sole_y_max_mm, pelvis_bob_mm, ...)
    """
    if posture_offsets is None:
        posture_offsets = {}

    joints, dt, frames = parse_bvh(bvh_path)
    g0 = eval_bvh_fk(joints, frames[0])
    bone_pos = fk.bone_pos
    bone_order = fk.bone_order
    bone_parents = fk.bone_parents

    # Leg-length scale factor from CMU actor to Tessa (~0.799 m)
    cmu_leg = (
        np.linalg.norm(g0["LeftLeg"][0] - g0["LeftUpLeg"][0])
        + np.linalg.norm(g0["LeftFoot"][0] - g0["LeftLeg"][0])
    )
    tessa_leg = (
        np.linalg.norm(bone_pos["calf_l"] - bone_pos["thigh_l"])
        + np.linalg.norm(bone_pos["foot_l"] - bone_pos["calf_l"])
    )
    scale = tessa_leg / cmu_leg

    # World alignment: rotate walking heading (fa -> fb) to Godot -Z (0, 0, -1)
    ga = eval_bvh_fk(joints, frames[fa])
    gb = eval_bvh_fk(joints, frames[fb])
    disp = gb["Hips"][0] - ga["Hips"][0]
    disp[1] = 0.0
    stride_scaled_m = float(np.linalg.norm(disp)) * scale
    fwd_walk = disp / np.linalg.norm(disp)
    right_walk = np.cross(fwd_walk, np.array([0.0, 1.0, 0.0]))
    right_walk /= np.linalg.norm(right_walk)
    R_align = np.vstack([right_walk, np.array([0.0, 1.0, 0.0]), -fwd_walk])
    R_180y = np.diag([-1.0, 1.0, -1.0])
    I3 = np.eye(3, dtype=np.float64)

    def cmu_dir0(a, b):
        return R_180y @ (g0[b][0] - g0[a][0])

    def tes_dir(a, b):
        return bone_pos[b] - bone_pos[a]

    # Exact canonical anatomical bind frames for CMU Frame 0 vs Tessa rest pose.
    # Note: CMU's synthetic T-pose clavicles angle +23 deg upward and carry no mocap
    # keyframes (see Bruce Hahne READMEFIRST.txt), so clavicles are set to Tessa's
    # relaxed anatomical slope with subtle arm-swing coupling instead of Frame-0 mapping.
    bone_map = {
        "pelvis":     ("Hips",          I3, I3),
        "spine_01":   ("LowerBack",     I3, I3),
        "spine_02":   ("Spine",         I3, I3),
        "spine_03":   ("Spine1",        I3, I3),
        "neck_01":    ("Neck",          I3, I3),
        "head":       ("Head",          I3, I3),
        "thigh_l":    ("LeftUpLeg",     _make_frame(-cmu_dir0("LeftUpLeg", "LeftLeg"),     np.array([0.0, 0.0, -1.0]), "y", "z"),
                                        _make_frame(-tes_dir("thigh_l", "calf_l"),         np.array([0.0, 0.0, -1.0]), "y", "z")),
        "calf_l":     ("LeftLeg",       _make_frame(-cmu_dir0("LeftLeg", "LeftFoot"),      np.array([0.0, 0.0, -1.0]), "y", "z"),
                                        _make_frame(-tes_dir("calf_l", "foot_l"),          np.array([0.0, 0.0, -1.0]), "y", "z")),
        "thigh_r":    ("RightUpLeg",    _make_frame(-cmu_dir0("RightUpLeg", "RightLeg"),   np.array([0.0, 0.0, -1.0]), "y", "z"),
                                        _make_frame(-tes_dir("thigh_r", "calf_r"),         np.array([0.0, 0.0, -1.0]), "y", "z")),
        "calf_r":     ("RightLeg",      _make_frame(-cmu_dir0("RightLeg", "RightFoot"),    np.array([0.0, 0.0, -1.0]), "y", "z"),
                                        _make_frame(-tes_dir("calf_r", "foot_r"),          np.array([0.0, 0.0, -1.0]), "y", "z")),
        "foot_l":     ("LeftFoot",      I3, I3),
        "foot_r":     ("RightFoot",     I3, I3),
        "ball_l":     ("LeftToeBase",   I3, I3),
        "ball_r":     ("RightToeBase",  I3, I3),
        "upperarm_l": ("LeftArm",       _make_frame(-cmu_dir0("LeftArm", "LeftForeArm"),   np.array([0.0, 1.0, 0.0]), "x", "y"),
                                        _make_frame(-tes_dir("upperarm_l", "lowerarm_l"),  np.array([0.0, 1.0, 0.0]), "x", "y")),
        "lowerarm_l": ("LeftForeArm",   _make_frame(-cmu_dir0("LeftForeArm", "LeftHand"),  np.array([0.0, 1.0, 0.0]), "x", "y"),
                                        _make_frame(-tes_dir("lowerarm_l", "hand_l"),      np.array([0.0, 1.0, 0.0]), "x", "y")),
        "hand_l":     ("LeftHand",      _make_frame(-cmu_dir0("LeftHand", "LeftHandIndex1"), np.array([0.0, 1.0, 0.0]), "x", "y"),
                                        _make_frame(-tes_dir("hand_l", "middle_01_l"),     np.array([0.0, 1.0, 0.0]), "x", "y")),
        "upperarm_r": ("RightArm",      _make_frame( cmu_dir0("RightArm", "RightForeArm"),  np.array([0.0, 1.0, 0.0]), "x", "y"),
                                        _make_frame( tes_dir("upperarm_r", "lowerarm_r"),   np.array([0.0, 1.0, 0.0]), "x", "y")),
        "lowerarm_r": ("RightForeArm",  _make_frame( cmu_dir0("RightForeArm", "RightHand"), np.array([0.0, 1.0, 0.0]), "x", "y"),
                                        _make_frame( tes_dir("lowerarm_r", "hand_r"),       np.array([0.0, 1.0, 0.0]), "x", "y")),
        "hand_r":     ("RightHand",     _make_frame( cmu_dir0("RightHand", "RightHandIndex1"), np.array([0.0, 1.0, 0.0]), "x", "y"),
                                        _make_frame( tes_dir("hand_r", "middle_01_r"),      np.array([0.0, 1.0, 0.0]), "x", "y")),
    }

    M_off = {}
    for tb, (cb, B_cmu, B_tes) in bone_map.items():
        M_off[tb] = g0[cb][1].T @ R_180y.T @ B_cmu @ B_tes.T

    # Step 1: Measure static yaw/roll bias on axial bones across [fa..fb] so she walks dead straight
    axial_bones = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head")
    axial_mean_eul = {}
    for tb in axial_bones:
        cb = bone_map[tb][0]
        euls = []
        for fi in range(fa, fb + 1, 2):
            g = eval_bvh_fk(joints, frames[fi])
            Rw = R_align @ g[cb][1] @ M_off[tb]
            euls.append(mat_to_euler_xyz_deg(Rw))
        axial_mean_eul[tb] = np.mean(euls, axis=0)

    # Compute constant linear travel velocity for pelvis XZ residual extraction
    hip_a = R_align @ ga["Hips"][0] * scale
    hip_b = R_align @ gb["Hips"][0] * scale
    cycle_len = fb - fa
    vel_per_frame = (hip_b - hip_a) / float(cycle_len)
    # Remove any lateral mean drift in pelvis X across cycle
    raw_px = []
    raw_pz = []
    for fi in range(fa, fb + 1):
        g = eval_bvh_fk(joints, frames[fi])
        hp = R_align @ g["Hips"][0] * scale
        lin = hip_a + vel_per_frame * float(fi - fa)
        raw_px.append(hp[0] - lin[0])
        raw_pz.append(hp[2] - lin[2])
    mean_px = float(np.mean(raw_px))
    mean_pz = float(np.mean(raw_pz))

    def eval_raw_retargeted_at_bvh_frame(fi):
        """Evaluate retargeted world-space rotations & pelvis XZ at integer BVH frame fi."""
        fi_clamped = max(1, min(len(frames) - 1, fi))
        g = eval_bvh_fk(joints, frames[fi_clamped])
        R_world = {"Root": I3}
        for tb in bone_order:
            if tb in bone_map:
                cb = bone_map[tb][0]
                Rw = R_align @ g[cb][1] @ M_off[tb]
                if tb in axial_bones:
                    rx, ry, rz = mat_to_euler_xyz_deg(Rw)
                    mrx, mry, mrz = axial_mean_eul[tb]
                    # Center static yaw & roll drift to 0 while keeping dynamic oscillation
                    ry_c = ry - mry
                    rz_c = rz - mrz
                    rx_c = rx
                    if tb == "pelvis":
                        rz_c *= pelvis_roll_scale
                        rx_c = (rx - mrx) * 0.75 + 1.2  # neutral balanced pelvic tilt
                    elif tb == "head":
                        # Stabilize head cleanly looking ahead (remove actor look-up/down bias)
                        rx_c = (rx - mrx) * 0.55
                        ry_c *= 0.45
                        rz_c *= 0.45
                    elif tb == "neck_01":
                        rx_c = (rx - mrx) * 0.65
                        ry_c *= 0.55
                        rz_c *= 0.55
                    # Apply optional posture overlay (e.g. slight groggy slump for walk_groggy)
                    if tb in posture_offsets:
                        ox, oy, oz = posture_offsets[tb]
                        rx_c += ox
                        ry_c += oy
                        rz_c += oz
                    Rw = euler_xyz_to_mat(rx_c, ry_c, rz_c)
                elif tb == "upperarm_l":
                    # Slight outward abduction (-Z) so arms clear female hips & towel wrap cleanly
                    Rw = _rot_mat_axis("Z", -arm_abduct_deg) @ Rw
                elif tb == "upperarm_r":
                    Rw = _rot_mat_axis("Z", +arm_abduct_deg) @ Rw
                elif tb == "lowerarm_l":
                    Rw = _rot_mat_axis("Z", -arm_abduct_deg * 0.85) @ Rw
                elif tb == "lowerarm_r":
                    Rw = _rot_mat_axis("Z", +arm_abduct_deg * 0.85) @ Rw
                elif tb == "hand_l":
                    Rw = _rot_mat_axis("Z", -arm_abduct_deg * 0.85) @ Rw
                elif tb == "hand_r":
                    Rw = _rot_mat_axis("Z", +arm_abduct_deg * 0.85) @ Rw
                R_world[tb] = Rw
            elif tb == "clavicle_l":
                # Relaxed anatomical shoulder slope matching natural_standing_base (no CMU shrug)
                R_world[tb] = R_world["spine_03"] @ euler_xyz_to_mat(0.0, 0.0, 4.5)
            elif tb == "clavicle_r":
                R_world[tb] = R_world["spine_03"] @ euler_xyz_to_mat(0.0, 0.0, -4.5)
            else:
                p = bone_parents[tb]
                R_world[tb] = R_world[p] if p else I3

        q_loc = {}
        for tb in bone_order:
            p = bone_parents[tb]
            Rl = R_world[p].T @ R_world[tb] if p else R_world[tb]
            q_loc[tb] = mat_to_quat(Rl)

        hp = R_align @ g["Hips"][0] * scale
        lin = hip_a + vel_per_frame * float(fi_clamped - fa)
        px = float((hp[0] - lin[0]) - mean_px)
        pz = float((hp[2] - lin[2]) - mean_pz)
        return q_loc, np.array([px, pz], dtype=np.float64)

    def eval_interpolated_bvh(fi_float):
        i0 = int(math.floor(fi_float))
        i1 = i0 + 1
        a = fi_float - i0
        q0, p0 = eval_raw_retargeted_at_bvh_frame(i0)
        if a < 1e-6:
            return q0, p0
        q1, p1 = eval_raw_retargeted_at_bvh_frame(i1)
        q_out = {b: quat_slerp(q0[b], q1[b], a) for b in bone_order}
        return q_out, p0 * (1.0 - a) + p1 * a

    # Step 2: Sample n_out cyclic frames (0..n_out-1) with C1 overlap crossfade at loop seam!
    # Overlap region uses real mocap frames [fa - K .. fa + K] blended with [fb - K .. fb + K].
    K = min(overlap_frames, fa - 1, len(frames) - 1 - fb, cycle_len // 4)
    q_cycle = []
    pxz_cycle = []
    for si in range(n_out):
        u = si / float(n_out)
        fi_f = fa + u * cycle_len
        q_main, p_main = eval_interpolated_bvh(fi_f)

        # Smooth symmetric overlap near u=0 (blending with tail after fb) and u=1 (blending with lead before fa)
        dist_from_start = fi_f - fa
        dist_from_end = fb - fi_f
        if K > 0 and dist_from_start < K:
            # At dist=0, weight of (fb + 0) is 0.5; at dist=K, weight is 0.0
            w_other = 0.5 * _smoothstep(1.0 - dist_from_start / float(K))
            q_alt, p_alt = eval_interpolated_bvh(fb + dist_from_start)
            q_main = {b: quat_slerp(q_main[b], q_alt[b], w_other) for b in bone_order}
            p_main = p_main * (1.0 - w_other) + p_alt * w_other
        elif K > 0 and dist_from_end < K:
            # At dist=0 (fi=fb), weight of (fa - 0) is 0.5; at dist=K, weight is 0.0
            w_other = 0.5 * _smoothstep(1.0 - dist_from_end / float(K))
            q_alt, p_alt = eval_interpolated_bvh(fa - dist_from_end)
            q_main = {b: quat_slerp(q_main[b], q_alt[b], w_other) for b in bone_order}
            p_main = p_main * (1.0 - w_other) + p_alt * w_other

        # Apply natural relaxed finger curl (CMU does not capture fingers)
        set_finger_curl_fn(q_main, "l", curl=0.22, thumb_oppose=0.35)
        set_finger_curl_fn(q_main, "r", curl=0.22, thumb_oppose=0.35)

        q_cycle.append(q_main)
        pxz_cycle.append(p_main)

    # Step 3: Refine foot flat-stance roll, toe-off ball counter-flex, arm hip clearance, and exact 0.0 mm grounding
    pelvis_deltas = []
    for si in range(n_out):
        qm = q_cycle[si]
        pxz = pxz_cycle[si]

        # Arm lateral clearance guard: ensure hands stay outside hip/towel radius
        for side, sign_x in (("l", -1.0), ("r", 1.0)):
            g_tmp = fk.eval_global(qm, np.array([pxz[0], 0.0, pxz[1]]))
            hx = g_tmp[f"hand_{side}"][0][0]
            sx = g_tmp[f"upperarm_{side}"][0][0]
            # Need sign_x * hx >= min_hand_x_clearance
            deficit = min_hand_x_clearance - (sign_x * hx)
            if deficit > 0.0:
                arm_len = max(0.35, abs(g_tmp[f"upperarm_{side}"][0][1] - g_tmp[f"hand_{side}"][0][1]))
                extra_deg = min(14.0, math.degrees(math.atan2(deficit, arm_len)) * 1.15)
                # Rotate upperarm outward around world Z (left: -Z, right: +Z)
                _, q_clav = g_tmp[f"clavicle_{side}"]
                _, q_ua = g_tmp[f"upperarm_{side}"]
                R_out = _rot_mat_axis("Z", sign_x * extra_deg)
                q_out = mat_to_quat(R_out)
                q_ua_new_w = quat_mul(q_out, q_ua)
                qm[f"upperarm_{side}"] = quat_mul(quat_conj(q_clav), q_ua_new_w)

        # Refine stance foot roll & push-off toe counter-bend so sole rolls smoothly on y=0.000
        g_cur = fk.eval_global(qm, np.array([pxz[0], 0.0, pxz[1]]))
        for side in ("l", "r"):
            # Measure current foot world orientation
            _, q_calf = g_cur[f"calf_{side}"]
            _, q_foot = g_cur[f"foot_{side}"]
            Rf = quat_to_mat(q_foot)
            rx, ry, rz = mat_to_euler_xyz_deg(Rf)
            # Determine if this foot is near ground (lowest sole relative to pelvis)
            sy_foot = fk.min_sole_y(qm, np.array([pxz[0], 0.0, pxz[1]]), sides=(side,))
            sy_other = fk.min_sole_y(qm, np.array([pxz[0], 0.0, pxz[1]]), sides=("r" if side == "l" else "l",))
            is_low = (sy_foot <= sy_other + 0.028)
            if is_low:
                # Dampen unwanted lateral ankle roll during ground contact so sole rests flat
                rz_clean = rz * 0.25
                # If near flat midstance (|rx| < 6 deg), settle pitch smoothly toward 0 deg.
                # Clamp peak heel-strike dorsiflexion cleanly to <= +18 deg (natural adult strike).
                if -5.0 < rx < 7.0:
                    w_flat = 1.0 - max(0.0, min(1.0, (abs(rx) - 2.0) / 5.0))
                    rx_clean = rx * (1.0 - 0.65 * w_flat)
                elif rx > 18.0:
                    rx_clean = 18.0 + (rx - 18.0) * 0.15
                else:
                    rx_clean = rx
                Rf_new = euler_xyz_to_mat(rx_clean, ry, rz_clean)
                q_foot_new = mat_to_quat(Rf_new)
                qm[f"foot_{side}"] = quat_mul(quat_conj(q_calf), q_foot_new)

                # During heel-rise / push-off (rx_clean < -3 deg while low), keep toes flat on floor
                if rx_clean < -3.0:
                    ball_counter = min(28.0, max(0.0, -rx_clean * 0.85))
                    qm[f"ball_{side}"] = mat_to_quat(_rot_mat_axis("X", ball_counter))
                else:
                    # Relax toes smoothly to flat
                    qm[f"ball_{side}"] = quat_slerp(qm[f"ball_{side}"], np.array([0.0, 0.0, 0.0, 1.0]), 0.65)
            else:
                # Swing foot: keep toes gently relaxed (never awkwardly bent backward)
                qm[f"ball_{side}"] = quat_slerp(qm[f"ball_{side}"], np.array([0.0, 0.0, 0.0, 1.0]), 0.70)

        # Ground pelvis Y exactly so lowest real skinned sole vertex sits at y = 0.000 m
        pd = fk.ground_pelvis_y(qm, foot_sole_offset_y, pelvis_xz=(pxz[0], pxz[1]), sides=("l", "r"))
        pelvis_deltas.append(pd)

    # Light cyclic temporal smoothing on pelvis X/Z only (keep exact 0.0 mm sole grounding on Y!)
    px_sm = _cyclic_smooth_1d([p[0] for p in pelvis_deltas], passes=2)
    pz_sm = _cyclic_smooth_1d([p[2] for p in pelvis_deltas], passes=2)
    for si in range(n_out):
        pelvis_deltas[si] = fk.ground_pelvis_y(
            q_cycle[si], foot_sole_offset_y, pelvis_xz=(float(px_sm[si]), float(pz_sm[si])), sides=("l", "r")
        )

    # Append exact duplicate of frame 0 at frame n_out for seamless LOOP_LINEAR wrap
    q_frames = list(q_cycle) + [dict(q_cycle[0])]
    pelvis_deltas = list(pelvis_deltas) + [pelvis_deltas[0].copy()]
    duration = cycle_len * dt
    times = np.linspace(0.0, duration, n_out + 1, dtype=np.float32)
    eyes_list = [float(eyes_closed_val)] * (n_out + 1)

    # Step 4: Measure EXACT zero-skating ground speed from planted sole Z progression!
    dt_out = duration / float(n_out)
    sole_y_all = []
    pelvis_y_all = []
    v_stance_samples = []
    kn_l_all, kn_r_all, el_l_all, el_r_all = [], [], [], []
    hand_lx_all, hand_rx_all = [], []
    prev_z = {"l": None, "r": None}
    prev_low = {"l": False, "r": False}

    def _sole_center_z_and_min_y(qm, pd, side):
        g = fk.eval_global(qm, pd)
        lowest = 1e9
        low_zs = []
        for bn in (f"foot_{side}", f"ball_{side}"):
            pts = fk.sole_samples.get(bn)
            bp, bq = g[bn]
            R = quat_to_mat(bq)
            if pts is not None and len(pts) > 0:
                wpts = bp[None, :] + (pts @ R.T)
                my = float(np.min(wpts[:, 1]))
                if my < lowest:
                    lowest = my
                near = wpts[wpts[:, 1] < 0.014]
                if len(near) > 0:
                    low_zs.extend(near[:, 2].tolist())
        z_rep = float(np.mean(low_zs)) if low_zs else float(g[f"foot_{side}"][0][2])
        return lowest, z_rep, g

    def _angle_deg(v1, v2):
        return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9))))))

    for si in range(n_out + 1):
        qm = q_frames[si]
        pd = pelvis_deltas[si]
        ly, lz, g = _sole_center_z_and_min_y(qm, pd, "l")
        ry, rz, _ = _sole_center_z_and_min_y(qm, pd, "r")
        sole_y_all.append(min(ly, ry))
        pelvis_y_all.append(float(g["pelvis"][0][1]))
        kn_l_all.append(_angle_deg(g["calf_l"][0] - g["thigh_l"][0], g["foot_l"][0] - g["calf_l"][0]))
        kn_r_all.append(_angle_deg(g["calf_r"][0] - g["thigh_r"][0], g["foot_r"][0] - g["calf_r"][0]))
        el_l_all.append(_angle_deg(g["lowerarm_l"][0] - g["upperarm_l"][0], g["hand_l"][0] - g["lowerarm_l"][0]))
        el_r_all.append(_angle_deg(g["lowerarm_r"][0] - g["upperarm_r"][0], g["hand_r"][0] - g["lowerarm_r"][0]))
        hand_lx_all.append(float(g["hand_l"][0][0]))
        hand_rx_all.append(float(g["hand_r"][0][0]))

        for side, sy, sz in (("l", ly, lz), ("r", ry, rz)):
            is_planted = (sy < 0.008)
            if si > 0 and is_planted and prev_low[side]:
                vz = (sz - prev_z[side]) / dt_out  # +Z backward in local frame == forward ground speed!
                if 0.25 < vz < 2.2:
                    v_stance_samples.append(vz)
            prev_z[side] = sz
            prev_low[side] = is_planted

    ref_speed_mps = float(np.median(v_stance_samples)) if v_stance_samples else (stride_scaled_m / duration)
    calibrated_stride_m = ref_speed_mps * duration

    metrics = {
        "duration_s": round(duration, 4),
        "stride_raw_m": round(stride_scaled_m, 4),
        "stride_calibrated_m": round(calibrated_stride_m, 4),
        "ref_speed_mps": round(ref_speed_mps, 3),
        "sole_y_min_mm": round(min(sole_y_all) * 1000.0, 2),
        "sole_y_max_mm": round(max(sole_y_all) * 1000.0, 2),
        "pelvis_bob_mm": round((max(pelvis_y_all) - min(pelvis_y_all)) * 1000.0, 1),
        "knee_l_deg": (round(min(kn_l_all), 1), round(max(kn_l_all), 1)),
        "knee_r_deg": (round(min(kn_r_all), 1), round(max(kn_r_all), 1)),
        "elbow_l_deg": (round(min(el_l_all), 1), round(max(el_l_all), 1)),
        "elbow_r_deg": (round(min(el_r_all), 1), round(max(el_r_all), 1)),
        "hand_l_x_m": (round(min(hand_lx_all), 3), round(max(hand_lx_all), 3)),
        "hand_r_x_m": (round(min(hand_rx_all), 3), round(max(hand_rx_all), 3)),
    }

    return {
        "duration": duration,
        "times": times,
        "q_frames": q_frames,
        "pelvis_deltas": pelvis_deltas,
        "eyes_closed": eyes_list,
        "metrics": metrics,
    }
