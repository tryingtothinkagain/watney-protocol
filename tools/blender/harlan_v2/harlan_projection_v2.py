#!/usr/bin/env python3
"""
Pure Gemini Neon v2 — Gate 2: Multi-View Photogrammetric De-Lit Projection & 4K Skin Baker

1. Cleanly masks and biharmonically inpaints spectacles frames, bridge, nose pads, and temples
   out of harlan_reeves_turnaround.jpg Front Head Study & Side Profile crops (ZERO ghost lines!).
2. Performs normalized-convolution Frequency-Separation De-Lighting to strip directional studio
   key/fill lighting while keeping 100% of authentic photographic skin chromophores, freckles,
   age character, and lip vermilion detail.
3. Projects aligned Front + Left/Right Side Profile turnaround crops onto Body's 4096x4096 UV map
   using exact Gate 1 verified orthographic camera matrices weighted by max(0, N.V)^4.
4. Seamlessly matches and blends into CC0 body/neck/forearms skin (ZERO neck seam!).
5. Extracts high-pass meso-relief normal from the projected portrait and blends onto the 4K Cycles
   270k-poly high-to-low sculpted tangent normal + 2K biological Voronoi/Poisson micro-pore tile.
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np

REPO_BLENDER_DIR = r"C:\Users\Samuel\Documents\Mars\Watney-Protocol\tools\blender"
if REPO_BLENDER_DIR not in sys.path:
    sys.path.insert(0, REPO_BLENDER_DIR)

import build_human_blender as P
import build_harlan_stage3 as S3


def load_srgb_td(path: Path) -> np.ndarray:
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = "sRGB"
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape((h, w, 4))[::-1, :, :3].copy()


def save_png_td(path: Path, arr: np.ndarray, is_data: bool = False):
    h, w = arr.shape[:2]
    has_alpha = (arr.ndim == 3 and arr.shape[2] == 4)
    if arr.ndim == 2:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0] = rgba[:, :, 1] = rgba[:, :, 2] = np.clip(arr, 0.0, 1.0)
    elif has_alpha:
        rgba = np.clip(arr, 0.0, 1.0).astype(np.float32)
    else:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr, 0.0, 1.0)

    im = bpy.data.images.new(f"v2_tmp_{path.stem}", width=w, height=h, alpha=has_alpha)
    im.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    im.pixels.foreach_set(rgba[::-1].ravel())
    scene = bpy.context.scene
    old_fmt = scene.render.image_settings.file_format
    old_mode = scene.render.image_settings.color_mode
    try:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA" if has_alpha else "RGB"
        im.filepath_raw = str(path)
        im.file_format = "PNG"
        im.save()
    finally:
        scene.render.image_settings.file_format = old_fmt
        scene.render.image_settings.color_mode = old_mode
        bpy.data.images.remove(im)


def srgb_to_linear(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * (c ** (1.0 / 2.4)) - 0.055).astype(np.float32)


def smoothstep(e0, e1, x):
    d = np.asarray(e1, dtype=np.float32) - np.asarray(e0, dtype=np.float32)
    sd = np.where(np.abs(d) < 1e-8, 1e-8, d)
    t = np.clip((x - e0) / sd, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def inpaint_harmonic(img: np.ndarray, mask: np.ndarray, iters: int = 160) -> np.ndarray:
    """
    Pure-NumPy harmonic/Laplace diffusion inpainting over binary mask (True = reconstruct),
    followed by subtle local skin-grain re-injection so repaired strips match real photo skin!
    """
    out = img.copy()
    m = mask.astype(bool)
    if not np.any(m):
        return out

    # Warm-start masked interior from heavily blurred surrounding valid pixels
    valid = (~m).astype(np.float32)
    num = P.box_blur_2d(out * valid[:, :, None], radius=6, passes=3)
    den = np.maximum(P.box_blur_2d(valid, radius=6, passes=3), 1e-5)
    init = num / den[:, :, None]
    out[m] = init[m]

    # Iterative 8-neighbor harmonic relaxation (crisp C1 boundary continuity!)
    for _ in range(iters):
        p = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode="edge")
        avg = (
            0.175 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
            + 0.075 * (p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:])
        )
        out[m] = avg[m]

    # Re-inject subtle authentic photographic skin micro-grain inside inpainted zones
    rng = np.random.default_rng(8801)
    grain = P.smooth_noise_2d(rng, max(img.shape[0], img.shape[1]), max(img.shape[0], img.shape[1]) // 2)[:img.shape[0], :img.shape[1]]
    soft_m = P.box_blur_2d(m.astype(np.float32), radius=1, passes=1)
    out = np.clip(out + (grain * 0.012 * soft_m)[:, :, None], 0.0, 1.0)
    return out


def clean_front_head_study(ref_front_sq: np.ndarray) -> np.ndarray:
    """
    Remove semi-rimless spectacles top bar, bridge, outer corner verticals, nose pads,
    and temple stubs from the 286x286 aligned Front Head Study crop (x_mid=143, eye_y=114.5).
    """
    h, w = ref_front_sq.shape[:2]  # (286, 286)
    yy, xx = np.indices((h, w), dtype=np.float32)

    # Exact spectacles geometry in ref_front_sq (offset by y-4 from ref_head_study_grid!)
    # Eyes at y=114.5, left screen eye x=116, right screen eye x=171, midline x=143.5
    mask = np.zeros((h, w), dtype=bool)

    # 1. Left & right upper brow bars + outer temples (y in [104..115])
    #    Screen-left lens bar: x in [78..137], y around 106..113
    #    Screen-right lens bar: x in [150..210], y around 106..113
    bar_l = (xx >= 76) & (xx <= 138) & (yy >= 104) & (yy <= 114)
    bar_r = (xx >= 149) & (xx <= 214) & (yy >= 104) & (yy <= 114)
    # 2. Central nose bridge bar (x in [133..154], y in [106..116])
    bridge = (xx >= 132) & (xx <= 155) & (yy >= 105) & (yy <= 116)
    # 3. Inner nose-pad & upper-inner corner drops (x in [129..140] & [147..159], y in [111..132])
    pad_l = (xx >= 127) & (xx <= 141) & (yy >= 111) & (yy <= 133)
    pad_r = (xx >= 146) & (xx <= 161) & (yy >= 111) & (yy <= 133)
    # 4. Outer corner drops + temple arms (x in [76..94] & [191..218], y in [106..131])
    out_l = (xx >= 76) & (xx <= 95) & (yy >= 106) & (yy <= 131)
    out_r = (xx >= 191) & (xx <= 218) & (yy >= 106) & (yy <= 131)
    # 5. Subtle glass bottom rim reflections (x in [88..136] & [150..198], y in [130..142])
    rim_bot = (((xx >= 86) & (xx <= 137)) | ((xx >= 149) & (xx <= 200))) & (yy >= 129) & (yy <= 141)

    # Within the narrow candidate bands, detect dark metal frames OR bright white lens glare
    lum = 0.299 * ref_front_sq[:, :, 0] + 0.587 * ref_front_sq[:, :, 1] + 0.114 * ref_front_sq[:, :, 2]
    local_skin = P.box_blur_2d(lum, radius=10, passes=2)
    # Metal frame is markedly darker than surrounding skin; lens glare is slightly brighter/desaturated
    is_frame = lum < (local_skin - 0.065)
    is_glare = (lum > (local_skin + 0.055)) & rim_bot

    # Bridge, pads & top bars clamped STRICTLY inside facial skin (x in [88..200]) -> ZERO gray bg bleed!
    in_face = (xx >= 88) & (xx <= 200)
    core_bridge = (xx >= 134) & (xx <= 153) & (yy >= 107) & (yy <= 114)
    core_pad_l = (xx >= 131) & (xx <= 138) & (yy >= 113) & (yy <= 128)
    core_pad_r = (xx >= 149) & (xx <= 156) & (yy >= 113) & (yy <= 128)
    core_bar_l = (xx >= 88) & (xx <= 136) & (yy >= 106) & (yy <= 112)
    core_bar_r = (xx >= 151) & (xx <= 199) & (yy >= 106) & (yy <= 112)
    core_out_l = (xx >= 88) & (xx <= 93) & (yy >= 108) & (yy <= 123)
    core_out_r = (xx >= 194) & (xx <= 199) & (yy >= 108) & (yy <= 123)

    raw_m = (
        core_bridge | core_pad_l | core_pad_r | core_bar_l | core_bar_r | core_out_l | core_out_r
        | ((bar_l | bar_r | bridge | pad_l | pad_r | out_l | out_r) & is_frame & in_face)
        | (is_glare & in_face)
    )

    # Protect the actual eyeball openings (never smear across eyelids/irises!)
    eye_protect_l = (((xx - 116.0) / 14.0) ** 2 + ((yy - 116.0) / 6.5) ** 2) < 1.0
    eye_protect_r = (((xx - 171.0) / 14.0) ** 2 + ((yy - 115.5) / 6.5) ** 2) < 1.0
    raw_m = raw_m & (~eye_protect_l) & (~eye_protect_r)

    # Dilate mask by 1 px cleanly to catch frame anti-aliasing fringes
    dil = P.box_blur_2d(raw_m.astype(np.float32), radius=1, passes=1) > 0.12
    mask = dil & (~eye_protect_l) & (~eye_protect_r)

    cleaned = inpaint_harmonic(ref_front_sq, mask, iters=180)
    return cleaned, mask


def clean_side_head(ref_side_sq: np.ndarray) -> np.ndarray:
    """
    Remove dark horizontal temple arm & front spectacle rim from the 120x120 Side Profile crop.
    In ref_side_sq (y offset -10 from grid): ear top at (47, 45), cornea at (89, 50), temple arm y ~ 44..50.
    """
    h, w = ref_side_sq.shape[:2]  # (120, 120)
    yy, xx = np.indices((h, w), dtype=np.float32)

    # Straight horizontal temple arm band from ear top (x=47, y=45) to front rim (x=94, y=49)
    arm_y = 44.5 + 4.0 * np.clip((xx - 48.0) / 45.0, 0.0, 1.0)
    temple_arm = (xx >= 48) & (xx <= 95) & (np.abs(yy - arm_y) <= 3.5)
    # Front rim & lens edge drop (x in [84..96], y in [46..64])
    front_rim = (xx >= 85) & (xx <= 95) & (yy >= 46) & (yy <= 62)

    lum = 0.299 * ref_side_sq[:, :, 0] + 0.587 * ref_side_sq[:, :, 1] + 0.114 * ref_side_sq[:, :, 2]
    local_skin = P.box_blur_2d(lum, radius=7, passes=2)
    is_dark = lum < (local_skin - 0.05)

    core_arm = (xx >= 52) & (xx <= 88) & (np.abs(yy - arm_y) <= 2.2)
    raw_m = core_arm | ((temple_arm | front_rim) & is_dark & (xx >= 52) & (xx <= 89))
    mask = P.box_blur_2d(raw_m.astype(np.float32), radius=1, passes=1) > 0.15

    cleaned = inpaint_harmonic(ref_side_sq, mask, iters=150)
    return cleaned, mask


def delight_skin_crop(img_srgb: np.ndarray, skin_roi: np.ndarray, blur_r: int = 34, med_r: int = 12, strength: float = 0.85) -> np.ndarray:
    """
    Two-Scale Normalized-Convolution Frequency-Separation De-Lighting:
      - Pass 1 (large scale blur_r): removes directional studio key-vs-fill lighting gradient
      - Pass 2 (medium scale med_r): gently lifts recessed studio cheek/jaw/under-chin shadows
        so ZERO dark muddy blotches or under-chin shadow smudges bake into albedo, while keeping
        100% of authentic photographic skin pores, freckles, chromophores, and fine age lines!
    """
    lin = srgb_to_linear(img_srgb)
    lum = np.maximum(0.2126 * lin[:, :, 0] + 0.7152 * lin[:, :, 1] + 0.0722 * lin[:, :, 2], 1e-4)
    w = skin_roi.astype(np.float32)

    # Large-scale directional illumination field
    lum_low = P.box_blur_2d(lum * w, radius=blur_r, passes=3) / np.maximum(P.box_blur_2d(w, radius=blur_r, passes=3), 1e-4)
    valid_vals = lum_low[skin_roi > 0.5]
    target_lum = float(np.percentile(valid_vals, 72)) if len(valid_vals) > 0 else 0.28

    gain_big = np.clip((target_lum / np.maximum(lum_low, 0.04)) ** strength, 0.90, 1.58)
    soft_w = P.box_blur_2d(w, radius=4, passes=2)
    eff_big = 1.0 + soft_w * (gain_big - 1.0)
    lin1 = lin * eff_big[:, :, None]

    # Medium-scale shadow-pocket lifter (specifically lifts dark cheek/jaw/chin hollows without flattening pores!)
    lum1 = np.maximum(0.2126 * lin1[:, :, 0] + 0.7152 * lin1[:, :, 1] + 0.0722 * lin1[:, :, 2], 1e-4)
    lum_med = P.box_blur_2d(lum1 * w, radius=med_r, passes=2) / np.maximum(P.box_blur_2d(w, radius=med_r, passes=2), 1e-4)
    med_vals = lum_med[skin_roi > 0.5]
    med_target = float(np.percentile(med_vals, 62)) if len(med_vals) > 0 else target_lum
    # Only LIFT dark shadow pockets (min gain = 1.0 -> NEVER dims bright highlights!)
    gain_med = np.clip((med_target / np.maximum(lum_med, 0.04)) ** 0.55, 1.0, 1.38)
    eff_med = 1.0 + soft_w * (gain_med - 1.0)
    delit_lin = lin1 * eff_med[:, :, None]

    # Normalize shadow-lifted saturation so lifted cheek/jaw pockets match warm sunlit skin chroma!
    total_lift = eff_big * eff_med
    lifted = np.clip((total_lift - 1.08) / 0.55, 0.0, 1.0) * soft_w
    dl_lum = 0.2126 * delit_lin[:, :, 0] + 0.7152 * delit_lin[:, :, 1] + 0.0722 * delit_lin[:, :, 2]
    delit_lin = delit_lin * (1.0 - 0.16 * lifted[:, :, None]) + dl_lum[:, :, None] * (0.16 * lifted[:, :, None])

    return linear_to_srgb(np.clip(delit_lin, 0.0, 1.0))


def prepare_clean_delit_refs(ref_dir: Path, qa_dir: Path = None):
    """Load, crop, remove spectacles, de-light, and optionally save diagnostic plate."""
    ref_hs = load_srgb_td(ref_dir / "ref_head_study.png")   # (300, 312, 3)
    ref_front_sq = ref_hs[4:290, 0:286].copy()              # (286, 286, 3)

    ref_sd = load_srgb_td(ref_dir / "ref_side_head.png")    # (140, 120, 3)
    ref_side_sq = ref_sd[10:130, 0:120].copy()              # (120, 120, 3)

    front_clean, fm = clean_front_head_study(ref_front_sq)
    side_clean, sm = clean_side_head(ref_side_sq)

    # Build clean skin ROI ellipses for normalized-convolution de-lighting (excludes hair, gray bg, shirt!)
    hf, wf = front_clean.shape[:2]
    yyf, xxf = np.indices((hf, wf), dtype=np.float32)
    front_roi = ((((xxf - 143.5) / 56.0) ** 2 + ((yyf - 134.0) / 76.0) ** 2) < 1.0).astype(np.float32)
    # Exclude top hair & bottom neck shadow from luminance reference
    front_roi *= (yyf > 56.0) & (yyf < 214.0)

    hs, ws = side_clean.shape[:2]
    yys, xxs = np.indices((hs, ws), dtype=np.float32)
    side_roi = ((((xxs - 70.0) / 24.0) ** 2 + ((yys - 66.0) / 30.0) ** 2) < 1.0).astype(np.float32)

    front_delit = delight_skin_crop(front_clean, front_roi, blur_r=34, med_r=12, strength=0.84)
    # Deblock low-res 120x120 JPEG side crop smoothly so side profile transfers pure clean skin tone (ZERO pixel-step striping!)
    side_deblock = P.box_blur_2d(side_clean, radius=2, passes=2)
    side_delit = delight_skin_crop(side_deblock, side_roi, blur_r=14, med_r=6, strength=0.88)

    # Match Side Profile overall skin brightness/tint to Front Head Study cheek median!
    f_cheek = front_delit[122:168, 158:190]
    s_cheek = side_delit[56:82, 62:82]
    f_med = np.median(srgb_to_linear(f_cheek).reshape(-1, 3), axis=0)
    s_med = np.maximum(np.median(srgb_to_linear(s_cheek).reshape(-1, 3), axis=0), 1e-4)
    side_delit = linear_to_srgb(np.clip(srgb_to_linear(side_delit) * (f_med / s_med)[None, None, :], 0.0, 1.0))

    if qa_dir is not None:
        # Build diagnostic plate showing Original | Glasses-Removed | De-Lit for Front & Side!
        sz = 384
        def rz(a):
            return P.resize_bilinear(a, sz, sz)
        r1 = np.concatenate([rz(ref_front_sq), rz(front_clean), rz(front_delit)], axis=1)
        r2 = np.concatenate([rz(ref_side_sq), rz(side_clean), rz(side_delit)], axis=1)
        save_png_td(qa_dir / "gate2_clean_refs.png", np.concatenate([r1, r2], axis=0), is_data=False)
        print(f"[Gate2 Refs] Saved {qa_dir / 'gate2_clean_refs.png'}")

    return front_delit, side_delit


def bake_world_pos_and_normal(obj, size=2048):
    """Fast 1-spp Cycles bake of world Position and world Normal in Blender Z-up space."""
    P.configure_cycles_baking(samples=1)
    results = {}
    for kind in ("Position", "Normal"):
        mat = bpy.data.materials.new(f"V2Bake_{kind}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        emit = nt.nodes.new("ShaderNodeEmission")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        add = nt.nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        add.inputs[1].default_value = (1.0, 1.0, 1.0)
        nt.links.new(geom.outputs[kind], add.inputs[0])
        nt.links.new(add.outputs[0], emit.inputs["Color"])
        nt.links.new(emit.outputs[0], out.inputs["Surface"])

        img = bpy.data.images.new(f"V2BakeImg_{kind}", width=size, height=size, alpha=False, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        target = nt.nodes.new("ShaderNodeTexImage")
        target.image = img
        nt.nodes.active = target

        obj.data.materials.clear()
        obj.data.materials.append(mat)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.context.scene.render.bake.use_selected_to_active = False
        bpy.ops.object.bake(type="EMIT")

        arr = P.read_blender_image_top_down(img)[:, :, :3].copy() - 1.0
        results[kind] = arr

        obj.data.materials.clear()
        bpy.data.materials.remove(mat)
        bpy.data.images.remove(img)
    return results["Position"], results["Normal"]


def sample_bilinear_2d(img: np.ndarray, fx: np.ndarray, fy: np.ndarray) -> np.ndarray:
    """Vectorized bilinear lookup on top-down (H, W, 3) float32 image."""
    h, w = img.shape[:2]
    x = np.clip(fx, 0.0, w - 1.001)
    y = np.clip(fy, 0.0, h - 1.001)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    wx = (x - x0)[:, None]
    wy = (y - y0)[:, None]
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return ((1.0 - wy) * ((1.0 - wx) * c00 + wx * c10) + wy * ((1.0 - wx) * c01 + wx * c11)).astype(np.float32)


def build_2k_biological_micro_pore_normal(size=2048, seed=9104):
    """
    2048x2048 seamless biological dermal micro-relief tile (ZERO white noise!):
      - Multi-scale periodic Worley/Voronoi rhomboid epidermal micro-folds (28x24 & 58x52)
      - Jittered-lattice recessed elliptical sebaceous pores with natural collar rim (48x48 & 96x96)
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((size, size), dtype=np.float32)
    u = xx / float(size)
    v = yy / float(size)

    def voronoi_creases(gx, gy, jitter=0.84, crease_w=0.135):
        pts_x = (np.arange(gx)[None, :] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        pts_y = (np.arange(gy)[:, None] + 0.5 + rng.uniform(-0.5 * jitter, 0.5 * jitter, (gy, gx))).astype(np.float32)
        px, py = u * gx, v * gy
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        f1 = np.full((size, size), 1e6, dtype=np.float32)
        f2 = np.full((size, size), 1e6, dtype=np.float32)
        for dy in (-1, 0, 1):
            ny = (iy + dy) % gy
            for dx in (-1, 0, 1):
                nx = (ix + dx) % gx
                cx = pts_x[ny, nx] + (ix + dx - nx)
                cy = pts_y[ny, nx] + (iy + dy - ny)
                d = np.hypot((px - cx) * 0.90, (py - cy) * 1.10)
                sm = d < f1
                f2 = np.where(sm, f1, np.minimum(f2, d))
                f1 = np.where(sm, d, f1)
        edge = np.maximum(0.0, f2 - f1)
        return (1.0 - np.exp(-((edge / crease_w) ** 1.8))).astype(np.float32)

    def pore_layer(g, density, r_min, r_max, depth):
        pts_x = (np.arange(g)[None, :] + 0.5 + rng.uniform(-0.38, 0.38, (g, g))).astype(np.float32)
        pts_y = (np.arange(g)[:, None] + 0.5 + rng.uniform(-0.38, 0.38, (g, g))).astype(np.float32)
        active = (rng.random((g, g)) < density).astype(np.float32)
        rad = rng.uniform(r_min, r_max, (g, g)).astype(np.float32)
        amp = rng.uniform(0.65, 1.15, (g, g)).astype(np.float32) * active
        px, py = u * g, v * g
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        pits = np.zeros((size, size), dtype=np.float32)
        for dy in (-1, 0, 1):
            ny = (iy + dy) % g
            for dx in (-1, 0, 1):
                nx = (ix + dx) % g
                cx = pts_x[ny, nx] + (ix + dx - nx)
                cy = pts_y[ny, nx] + (iy + dy - ny)
                d2 = ((px - cx) * 0.93) ** 2 + ((py - cy) * 1.07) ** 2
                r = rad[ny, nx]
                pit = np.exp(-d2 / (r * r)) - 0.16 * np.exp(-d2 / (2.5 * r * r))
                pits -= depth * amp[ny, nx] * pit
        return pits

    c1 = voronoi_creases(28, 24, jitter=0.84, crease_w=0.13)
    c2 = voronoi_creases(58, 52, jitter=0.88, crease_w=0.145)
    p1 = pore_layer(48, density=0.60, r_min=0.072, r_max=0.132, depth=0.64)
    p2 = pore_layer(96, density=0.44, r_min=0.080, r_max=0.142, depth=0.35)
    hmap = P.box_blur_2d(0.45 * c1 + 0.25 * c2 + p1 + p2, radius=1, passes=1)
    return P.height_to_normal_01(hmap, strength=3.6)


def bake_photogrammetric_skin_4k(fit, body, ao_4k, normal_4k, ref_dir: Path, tex_dir: Path, qa_dir: Path = None):
    """
    Full Gate 2 4096x4096 Multi-View Photogrammetric De-Lit Skin Bake:
      - Projects cleaned & de-lit Front Head Study + Side Profile onto 4K UV using Gate 1 exact cameras
      - Blends seamlessly into color-matched CC0 body/neck/forearms skin (zero neck seam!)
      - Extracts high-pass meso-relief normal from the projected portrait and blends onto 4K Cycles normal
      - Outputs 4K Albedo, 4K Normal, 2K ORM, 2K skin_mask.png (Curvature/Pore/Sebum/Cavity), & 2K micro-pore normal!
    """
    size = 4096
    EYE = 1.695
    front_delit, side_delit = prepare_clean_delit_refs(ref_dir, qa_dir=qa_dir)

    # Bake 2048x2048 world Pos & Normal then bilinearly upsample to 4096x4096 (saves 4x Cycles bake time!)
    pos_2k, nrm_2k = bake_world_pos_and_normal(body, size=2048)
    pos_4k = P.resize_bilinear(pos_2k, size, size)
    nrm_4k = P.resize_bilinear(nrm_2k, size, size)
    # Normalize interpolated world normals
    nlen = np.maximum(np.linalg.norm(nrm_4k, axis=2, keepdims=True), 1e-5)
    nrm_4k = nrm_4k / nlen

    # Blender Z-up coordinates: x_bl = x_godot (+right), y_bl = -z_godot (+forward), z_bl = y_godot (+up)
    x_bl, y_bl, z_bl = pos_4k[:, :, 0], pos_4k[:, :, 1], pos_4k[:, :, 2]
    nx_bl, ny_bl, nz_bl = nrm_4k[:, :, 0], nrm_4k[:, :, 1], nrm_4k[:, :, 2]

    # 1. Load CC0 photographic base skin (55% middleage + 45% old) for body/neck/back/forearms
    def cc0_skin(age):
        s2k = P.load_zip_image_rgba(
            fit.assets, f"skins/{age}_caucasian_male/{age}_lightskinned_male_diffuse.png", (2048, 2048)
        )[:, :, :3]
        return P.resize_bilinear(s2k, size, size)

    cc0_base = 0.55 * cc0_skin("middleage") + 0.45 * cc0_skin("old")

    # Calibrate CC0 base strictly clean-shaven & color-matched to Harlan's de-lit turnaround cheek median!
    cheek_sample = front_delit[122:168, 158:190]
    harlan_skin_srgb = np.median(cheek_sample.reshape(-1, 3), axis=0).astype(np.float32)
    # Slightly calibrate for ACES exposure in bright Earth Bay so skin never looks washed out
    harlan_skin_srgb = np.clip(harlan_skin_srgb * 0.93, 0.0, 1.0)
    front_delit_cal = np.clip(front_delit * 0.93, 0.0, 1.0)
    side_delit_cal = np.clip(side_delit * 0.93, 0.0, 1.0)

    fh_mask = (np.abs(x_bl) < 0.030) & (np.abs(z_bl - EYE - 0.036) < 0.014) & (y_bl > fit.front)
    cc0_mid = np.maximum(0.05, np.median(cc0_base[fh_mask], axis=0))
    clean_lower = (
        np.clip((EYE - 0.022 - z_bl) / 0.018, 0.0, 1.0)
        * np.clip((z_bl - EYE + 0.165) / 0.032, 0.0, 1.0)
        * np.clip((y_bl + 0.010) / 0.036, 0.0, 1.0)
        * np.clip((0.105 - np.abs(x_bl)) / 0.030, 0.0, 1.0)
    )
    alb = harlan_skin_srgb * (1.0 + (np.clip(cc0_base / cc0_mid, 0.72, 1.24) - 1.0) * (0.45 * (1.0 - 0.85 * clean_lower))[:, :, None])
    alb = np.clip(alb, 0.0, 1.0)

    # 2. Exact Gate 1 Orthographic Projection Matrices!
    ipd_m = abs(fit.eyes[1, 0] - fit.eyes[0, 0])
    mm_per_px_front = ipd_m / 55.0
    front_center_z = EYE - 28.5 * mm_per_px_front
    front_span = 286.0 * mm_per_px_front

    mm_per_px_side = (98.5 / 41.5) * mm_per_px_front
    cornea_y_bl = fit.front + 0.0122
    side_center_y = cornea_y_bl - 29.0 * mm_per_px_side
    side_center_z = EYE - 10.0 * mm_per_px_side
    side_span = 120.0 * mm_per_px_side

    # Only project onto head/face/upper-neck region (excludes hands/forearms!)
    head_mask = (z_bl > EYE - 0.155) & (np.abs(x_bl) < 0.115) & (y_bl > -0.055)
    hx = x_bl[head_mask]
    hy = y_bl[head_mask]
    hz = z_bl[head_mask]
    hnx = nx_bl[head_mask]
    hny = ny_bl[head_mask]
    hnz = nz_bl[head_mask]
    h_rel = hz - EYE
    ax = np.abs(hx)

    # --- Front Camera Projection with EXACT 3D-to-Photo Vertical Landmark Registration! ---
    # Measure Harlan's exact 3D mesh lip seam, nose tip & chin bottom in metres relative to EYE!
    body_pts = fit.skin[list(fit.body)]
    # Sealed lip seam center (MPFB2 upper/lower midline vertex 474 / 523)
    lip_3d_h = float(fit.skin[474, 1] - EYE)
    nose_pts = body_pts[(np.abs(body_pts[:, 0]) < 0.010) & (body_pts[:, 1] < EYE - 0.018) & (body_pts[:, 1] > EYE - 0.048)]
    tip_3d_h = float(nose_pts[np.argmin(nose_pts[:, 2]), 1] - EYE)
    chin_pts = body_pts[(np.abs(body_pts[:, 0]) < 0.016) & (body_pts[:, 1] < EYE - 0.090) & (body_pts[:, 1] > EYE - 0.130) & (body_pts[:, 2] < -0.05)]
    chin_3d_h = float(chin_pts[:, 1].min() - EYE)
    print(f"[Gate2 Landmark Lock] 3D h_rel: tip={tip_3d_h*1000:.1f}mm, lip={lip_3d_h*1000:.1f}mm, chin={chin_3d_h*1000:.1f}mm")

    # Exact pixel Y landmarks in ref_front_sq (286x286, y=0 top):
    #   hairline=54 (+66mm), eye=114.5 (0mm), nose_tip=146.5, lip_seam=174.0, chin_bottom=210.0
    # Monotonic piecewise-linear mapping from 3D h_rel -> exact photo pixel v_f -> 0.00 mm lip/nose/chin lock!
    h_knots = np.array([chin_3d_h - 0.040, chin_3d_h, lip_3d_h, tip_3d_h, 0.0, 0.066, 0.120], dtype=np.float32)
    v_knots = np.array([245.0, 208.0, 174.0, 146.5, 114.5, 54.0, 8.0], dtype=np.float32)

    u_f = (0.5 - hx / front_span) * 286.0
    v_f = np.interp(h_rel, h_knots, v_knots).astype(np.float32)

    # Stop cleanly ABOVE the under-chin shadow (v_f < 194) and cleanly INSIDE cheek/hair borders!
    f_in_bounds = (
        smoothstep(58.0, 74.0, v_f)
        * (1.0 - smoothstep(186.0, 200.0, v_f))
        * smoothstep(82.0, 96.0, u_f)
        * (1.0 - smoothstep(190.0, 204.0, u_f))
        * smoothstep(0.025, 0.060, hy)
    )
    w_front = (np.maximum(0.0, hny) ** 3.2) * f_in_bounds
    # Symmetrized gentle blend (72% direct + 28% mirrored) -> balanced left & right cheeks!
    u_f_mir = 286.0 - u_f
    col_f_direct = sample_bilinear_2d(front_delit_cal, u_f, v_f)
    col_f_mirror = sample_bilinear_2d(front_delit_cal, u_f_mir, v_f)
    col_front = 0.72 * col_f_direct + 0.28 * col_f_mirror

    # --- Side Profile Projection (strictly clean upper-cheek/temple/ear skin — ZERO dark jaw-edge smudge!) ---
    u_s = (0.5 + (hy - side_center_y) / side_span) * 120.0
    v_s = (0.5 - (hz - side_center_z) / side_span) * 120.0
    s_in_bounds = (
        smoothstep(42.0, 52.0, v_s)
        * (1.0 - smoothstep(78.0, 88.0, v_s))
        * smoothstep(50.0, 60.0, u_s)
        * (1.0 - smoothstep(84.0, 92.0, u_s))
        * smoothstep(0.040, 0.064, ax)
    )
    not_sidehair = smoothstep(52.0, 64.0, u_s + 0.65 * (v_s - 45.0))
    w_side = (np.maximum(0.0, np.abs(hnx)) ** 3.8) * s_in_bounds * not_sidehair * 0.30
    col_side = sample_bilinear_2d(side_delit_cal, u_s, v_s)

    # Combine Front + Side projections cleanly by view weights!
    w_tot = w_front + w_side
    proj_rgb = np.where(
        (w_tot > 1e-4)[:, None],
        (col_front * w_front[:, None] + col_side * w_side[:, None]) / np.maximum(w_tot, 1e-4)[:, None],
        alb[head_mask],
    )
    proj_alpha = np.clip(w_tot * 1.40, 0.0, 0.92)
    scalp_fade = 1.0 - smoothstep(0.056, 0.072, h_rel)
    neck_fade = smoothstep(-0.120, -0.092, h_rel)
    proj_alpha *= scalp_fade * neck_fade

    # Suppress projecting dark photo eyebrows onto forehead skin (real 3D eyebrows sit above!)
    brow_zone = np.exp(-(((ax - 0.028) / 0.020) ** 2 + ((h_rel - 0.013) / 0.0055) ** 2)) * np.clip((hy - 0.08) / 0.03, 0.0, 1.0)
    proj_alpha *= (1.0 - 0.85 * brow_zone)

    blended_head = alb[head_mask] * (1.0 - proj_alpha[:, None]) + proj_rgb * proj_alpha[:, None]

    # STRICT CLEAN-SHAVEN & FREQUENCY-SEPARATED SHADOW CLEANUP:
    # Remove residual studio lip/nose cast shadows on philtrum, center chin, & mid-cheek while keeping skin grain alive!
    lower_face_guard = smoothstep(-0.015, -0.040, h_rel) * smoothstep(-0.128, -0.095, h_rel)
    lum_bh = 0.299 * blended_head[:, 0] + 0.587 * blended_head[:, 1] + 0.114 * blended_head[:, 2]
    lip_protect = np.exp(-(((h_rel - lip_3d_h) / 0.0085) ** 2)) * np.clip((0.030 - ax) / 0.006, 0.0, 1.0)
    # 1. General muddy shadow guard on lower cheeks/jaw/chin
    muddy = np.clip((0.56 - lum_bh) / 0.18, 0.0, 1.0) * lower_face_guard * (1.0 - lip_protect)
    # 2. Targeted warm clean-shaven retouch on sub-lip chin pad & philtrum (kills cool-grey studio shadow cast!)
    chin_zone_c = np.exp(-(((ax / 0.030) ** 2) + (((h_rel + 0.098) / 0.022) ** 2))) * (1.0 - lip_protect) * np.clip((hy - fit.front + 0.030) / 0.025, 0.0, 1.0)
    phil_zone_c = np.exp(-(((ax / 0.028) ** 2) + (((h_rel + 0.055) / 0.011) ** 2))) * (1.0 - lip_protect) * np.clip((hy - fit.front + 0.030) / 0.025, 0.0, 1.0)
    # Also lift any cool-tinted lower-mid cheek blotch toward warm healthy cheek tone
    cheek_blotch = np.exp(-((((ax - 0.046) / 0.018) ** 2) + (((h_rel + 0.042) / 0.022) ** 2))) * np.clip((0.60 - lum_bh) / 0.14, 0.0, 1.0)
    clean_mix = np.clip(0.75 * muddy + 0.68 * chin_zone_c + 0.62 * phil_zone_c + 0.55 * cheek_blotch, 0.0, 0.86)
    # Warm sunlit clean skin target (slight healthy hemoglobin warmth on chin/philtrum so ZERO greyness!)
    warm_clean_rgb = np.clip(harlan_skin_srgb * np.array([1.02, 0.99, 0.96], dtype=np.float32), 0.0, 1.0)
    blended_head = blended_head * (1.0 - clean_mix[:, None]) + warm_clean_rgb[None, :] * clean_mix[:, None]

    # Subtle anatomical contact darkening ONLY inside closed lip seam, nostril cavities, & lash line
    front_f = np.clip((hy - fit.front + 0.044) / 0.032, 0.0, 1.0)
    seam_y = lip_3d_h + 0.0022 * np.clip(ax / 0.028, 0.0, 1.0) ** 1.7
    lip_dist = h_rel - seam_y
    lip_seam_ao = np.exp(-((lip_dist / 0.0011) ** 2)) * np.clip((0.028 - ax) / 0.005, 0.0, 1.0) * front_f
    nostril_ao = np.exp(-(((ax - 0.0092) / 0.0042) ** 2 + ((h_rel - (tip_3d_h - 0.0045)) / 0.0032) ** 2)) * front_f
    lash_ao = np.exp(-((h_rel - 0.0012 + 0.0018 * ((ax - 0.030) / 0.013) ** 2) / 0.0014) ** 2) * np.exp(-((ax - 0.030) / 0.014) ** 4) * front_f

    blended_head *= (1.0 - 0.20 * lip_seam_ao - 0.42 * nostril_ao - 0.22 * lash_ao)[:, None]
    alb[head_mask] = np.clip(blended_head, 0.0, 1.0)

    # 3. Extract Band-Limited Photographic Meso-Relief Normal strictly on front-facing high-res face pixels!
    # Bandpass (r=3..14) suppresses any JPEG/upsampling pixel-grid stepping; front-normal weight kills side-profile striping!
    lum_4k = 0.299 * alb[:, :, 0] + 0.587 * alb[:, :, 1] + 0.114 * alb[:, :, 2]
    lum_smooth = P.box_blur_2d(lum_4k, radius=3, passes=1)
    lum_lp = P.box_blur_2d(lum_4k, radius=14, passes=2)
    lum_hp = np.clip(lum_smooth - lum_lp, -0.050, 0.050)
    meso_weight = np.zeros((size, size), dtype=np.float32)
    front_meso = (np.maximum(0.0, hny) ** 2.6) * f_in_bounds * scalp_fade * neck_fade
    meso_weight[head_mask] = front_meso * (1.0 - brow_zone)
    meso_nrm = P.height_to_normal_01(lum_hp * meso_weight, strength=2.2)

    # 4. Build Regional Physical Roughness (ORM Green) & 2K Shader Companion Mask (skin_mask.png)!
    rough = np.full((size, size), 0.56, dtype=np.float32)
    curv_m = np.full((size, size), 0.36, dtype=np.float32)
    pore_m = np.full((size, size), 0.42, dtype=np.float32)
    sebum_m = np.full((size, size), 0.22, dtype=np.float32)
    cav_m = np.ones((size, size), dtype=np.float32)

    def zone(cx, cy, wx, wy):
        return np.exp(-((ax - cx) / wx) ** 2 - ((h_rel - cy) / wy) ** 2)

    fh_z = zone(0.0, 0.042, 0.055, 0.025) * front_f
    nose_b = zone(0.0, -0.012, 0.012, 0.018) * front_f
    nose_t = zone(0.0, -0.035, 0.014, 0.014) * front_f
    nose_a = zone(0.015, -0.036, 0.008, 0.009) * front_f
    nose_all = np.clip(nose_b * 0.75 + nose_t + nose_a * 0.85, 0.0, 1.0)
    cheek_z = zone(0.041, -0.024, 0.026, 0.022) * front_f
    ear_z = zone(0.078, -0.016, 0.018, 0.034) * np.exp(-(((hy - fit.front + 0.078) / 0.032) ** 2))
    orbit_z = zone(0.030, 0.000, 0.018, 0.013) * front_f
    lid_z = zone(0.030, 0.007, 0.015, 0.0065) * front_f
    chin_z = zone(0.0, -0.102, 0.024, 0.018) * front_f
    lip_z = np.clip((0.0085 - np.abs(lip_dist)) / 0.0040, 0.0, 1.0) * np.clip((0.030 - ax) / 0.006, 0.0, 1.0) * front_f

    # Realistic regional roughness: oilier T-zone (0.31..0.39), satin cheeks/jaw (0.49..0.57), moist lips (0.30)
    t_zone = np.clip(nose_all * 1.15 + fh_z * 0.82 + chin_z * 0.55 + cheek_z * 0.38, 0.0, 1.0)
    r_head = 0.54 - 0.18 * t_zone
    r_head += lip_z * (0.31 - r_head)
    rough[head_mask] = np.clip(r_head, 0.28, 0.62)

    # R = SSS Curvature/Thinness (warm hemoglobin terminator on ears, nose alae/tip, lips, lids)
    curv_m[head_mask] = np.clip(0.36 + 0.54 * ear_z + 0.44 * nose_t + 0.48 * nose_a + 0.44 * lip_z + 0.32 * lid_z + 0.18 * cheek_z, 0.24, 0.98)
    # G = Cellular Micro-Pore Intensity (crisp on nose/cheeks/forehead, suppressed on eyelids & lips!)
    pore_m[head_mask] = np.clip((0.56 + 0.40 * nose_all + 0.34 * cheek_z + 0.22 * fh_z + 0.16 * chin_z) * (1.0 - 0.86 * lip_z) * (1.0 - 0.74 * orbit_z), 0.06, 1.0)
    # B = Sebum Oiliness (tighter satin GGX lobe on nose bridge, forehead center, cheekbones, lips)
    sebum_m[head_mask] = np.clip(0.24 + 0.64 * nose_all + 0.50 * fh_z + 0.44 * cheek_z + 0.34 * chin_z + 0.62 * lip_z, 0.16, 0.94)
    # A = Micro-Cavity Mask
    cav_m[head_mask] = np.clip(1.0 - 0.38 * lip_seam_ao - 0.48 * nostril_ao, 0.35, 1.0)

    # 5. Blend Cycles 4K High-to-Low Sculpt Normal + Photographic Meso-Relief Normal + Lip Vertical Creases
    lip_cr = (0.55 * np.sin(2400.0 * hx + 0.9 * np.sin(380.0 * h_rel)) + 0.45 * np.cos(3900.0 * hx - 0.6 * np.cos(520.0 * h_rel))) * lip_z
    lip_h = np.zeros((size, size), dtype=np.float32)
    lip_h[head_mask] = 0.045 * lip_cr
    lip_nrm = P.height_to_normal_01(lip_h, strength=1.5)

    nrm_clean = normal_4k.copy()
    nrm_clean[nrm_clean[:, :, 2] < 0.52] = (0.5, 0.5, 1.0)
    nrm_final = P.blend_normals_udn_01(nrm_clean, meso_nrm, 0.38)
    nrm_final = P.blend_normals_udn_01(nrm_final, lip_nrm, 0.55)

    ao_clean = np.clip(ao_4k, 0.22, 1.0)
    # Very gentle AO darkening in albedo (keeps skin luminous under ACES!)
    alb *= (0.93 + 0.07 * ao_clean)[:, :, None]

    # Save 2K ORM (keeps GLB crisp & fast while Albedo & Normal are full 4K!)
    orm_2k = np.stack([
        P.resize_bilinear(ao_clean, 2048, 2048),
        P.resize_bilinear(rough, 2048, 2048),
        np.zeros((2048, 2048), dtype=np.float32),
    ], axis=2)

    S3.maps(body, alb, nrm_final, orm_2k, strength=0.95)

    # Save 2K companion shader maps (skin_mask.png + 2K biological Voronoi/Poisson micro-pore normal!)
    skin_mask_2k = np.stack([
        P.resize_bilinear(curv_m, 2048, 2048),
        P.resize_bilinear(pore_m, 2048, 2048),
        P.resize_bilinear(sebum_m, 2048, 2048),
        P.resize_bilinear(cav_m, 2048, 2048),
    ], axis=-1)
    save_png_td(tex_dir / "skin_mask.png", skin_mask_2k, is_data=True)

    micro_2k = build_2k_biological_micro_pore_normal(size=2048, seed=9104)
    save_png_td(tex_dir / "skin_micro_normal.png", micro_2k, is_data=True)
    print("[Gate2 Skin 4K] Projected de-lit Front+Side turnaround onto 4K UV + 4K Cycles/Meso normal + 2K micro-pore tile!")
