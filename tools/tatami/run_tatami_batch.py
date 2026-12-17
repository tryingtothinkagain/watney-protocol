#!/usr/bin/env python3
"""
Production headless batch runner for Comfy-Org/Comfy-Tatami PBR extraction.

Drives a local ComfyUI server (e.g. D:\\ComfyUI via native Windows AMD ROCm)
using the exact official 1-step image_tatami_i2mat graph:
  - qwen_image_edit_2509_int8_convrot.safetensors
  - ModelSamplingAuraFlow(shift=1.73, sampling="img_to_img_velocity")
  - SeamlessTiling + SeamlessTilingVAE
  - DisableNoise + KSamplerSelect("euler") + ManualSigmas("0.5, 0")
  - 5 LoRAs -> basecolor (8-bit sRGB), normal (8-bit OpenGL +Y),
               height (16-bit grayscale), roughness (8-bit grayscale),
               ao (8-bit grayscale)

Optionally packs Godot-ready <name>_rough_ao_height.png (R=Roughness, G=AO,
B=Height8, matching mars_regolith.gdshader / mars_berm.gdshader / GlbAssetCache)
and renders a 2x3 visual QA contact sheet per material.
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import io
import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import aiohttp
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DEFAULT_TEMPLATE = Path(__file__).with_name("tatami_i2mat_api_template.json")

SAVE_NODE_MAP = {
    "69": "basecolor",
    "91": "normal",
    "82": "height",
    "66": "roughness",
    "79": "ao",
}

NODE_LABELS = {
    "52": "UNETLoader (qwen_image_edit_2509_int8_convrot)",
    "54": "SeamlessTiling",
    "53": "ModelSamplingAuraFlow",
    "50": "ConditioningLoader (albedo)",
    "51": "VAELoader (albedo)",
    "100": "SeamlessTilingVAE (albedo)",
    "101": "VAEEncode (albedo)",
    "49": "LoraLoader (basecolor)",
    "63": "SamplerCustomAdvanced (basecolor)",
    "102": "VAEDecode (basecolor)",
    "67": "MarigoldV2PostProcess (albedo)",
    "69": "SaveImageAdvanced (basecolor)",
    "55": "LoraLoader (roughness)",
    "62": "SamplerCustomAdvanced (roughness)",
    "103": "VAEDecode (roughness)",
    "66": "SaveImageAdvanced (roughness)",
    "71": "ConditioningLoader (depth)",
    "72": "VAELoader (depth_log_stage2)",
    "104": "SeamlessTilingVAE (depth)",
    "105": "VAEEncode (depth)",
    "70": "LoraLoader (height)",
    "78": "SamplerCustomAdvanced (height)",
    "106": "VAEDecode (height)",
    "81": "MarigoldV2PostProcess (depth)",
    "82": "SaveImageAdvanced (height 16-bit)",
    "68": "LoraLoader (ao)",
    "74": "SamplerCustomAdvanced (ao)",
    "107": "VAEDecode (ao)",
    "79": "SaveImageAdvanced (ao)",
    "84": "ConditioningLoader (normals)",
    "85": "VAELoader (normals)",
    "108": "SeamlessTilingVAE (normals)",
    "109": "VAEEncode (normals)",
    "83": "LoraLoader (normal)",
    "88": "SamplerCustomAdvanced (normal)",
    "110": "VAEDecode (normal)",
    "90": "MarigoldV2PostProcess (normals)",
    "91": "SaveImageAdvanced (normal)",
}

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"}

# Avoid re-processing generated outputs if someone points --input at a mixed folder
GENERATED_SUFFIXES = (
    "_basecolor",
    "_normal",
    "_height",
    "_roughness",
    "_ao",
    "_rough_ao_height",
    "_contact_sheet",
    "_input",
)


def discover_inputs(input_path: Path, recursive: bool) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    if not input_path.is_dir():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")
    it = input_path.rglob("*") if recursive else input_path.iterdir()
    found: list[Path] = []
    for p in sorted(it):
        if not p.is_file() or p.suffix.lower() not in SUPPORTED_EXTS:
            continue
        stem_lower = p.stem.lower()
        if any(stem_lower.endswith(sfx) for sfx in GENERATED_SUFFIXES):
            continue
        found.append(p)
    return found


def derive_material_name(src_path: Path, input_root: Path, override_name: str | None) -> str:
    if override_name:
        return override_name
    stem = src_path.stem
    if stem.lower().endswith("_albedo"):
        stem = stem[:-7]
    if input_root.is_dir():
        rel = src_path.relative_to(input_root)
        if len(rel.parts) > 1:
            prefix = "_".join(rel.parts[:-1])
            return f"{prefix}_{stem}"
    return stem


def expected_outputs(out_dir: Path, mat_name: str, pack_godot_orm: bool) -> list[Path]:
    paths = [out_dir / f"{mat_name}_{m}.png" for m in ("basecolor", "normal", "height", "roughness", "ao")]
    if pack_godot_orm:
        paths.append(out_dir / f"{mat_name}_rough_ao_height.png")
    return paths


def is_material_complete(out_dir: Path, mat_name: str, pack_godot_orm: bool) -> bool:
    return all(p.is_file() and p.stat().st_size > 0 for p in expected_outputs(out_dir, mat_name, pack_godot_orm))


def prepare_input_image(src_path: Path, target_size: int | None) -> tuple[bytes, tuple[int, int]]:
    """Load input texture, optionally resize to target_size x target_size, and encode as lossless PNG."""
    with Image.open(src_path) as im:
        im = im.convert("RGB")
        if target_size is not None and im.size != (target_size, target_size):
            im = im.resize((target_size, target_size), Image.Resampling.LANCZOS)
        size = im.size
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue(), size


def build_prompt(
    template: dict[str, Any],
    uploaded_name: str,
    material_name: str,
    seamless: bool,
) -> dict[str, Any]:
    prompt = copy.deepcopy(template)
    prompt["99"]["inputs"]["image"] = uploaded_name
    for nid in ("54", "100", "104", "108"):
        prompt[nid]["inputs"]["tile_x"] = seamless
        prompt[nid]["inputs"]["tile_y"] = seamless
    for nid, map_name in SAVE_NODE_MAP.items():
        prompt[nid]["inputs"]["filename_prefix"] = f"tatami_batch/{material_name}_{map_name}"
    return prompt


def format_duration(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m:02d}m {sec:02d}s"
    if m > 0:
        return f"{m}m {sec:02d}s"
    return f"{sec}s"


async def wait_for_server(session: aiohttp.ClientSession, base_url: str, timeout: float = 180.0) -> dict[str, Any]:
    t0 = time.perf_counter()
    last_err = None
    while time.perf_counter() - t0 < timeout:
        try:
            async with session.get(f"{base_url}/system_stats", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as e:
            last_err = e
        await asyncio.sleep(0.5)
    raise RuntimeError(f"ComfyUI at {base_url} did not become ready within {timeout}s (last error: {last_err})")


async def upload_image(session: aiohttp.ClientSession, base_url: str, filename: str, png_bytes: bytes) -> str:
    form = aiohttp.FormData()
    form.add_field("image", png_bytes, filename=filename, content_type="image/png")
    form.add_field("overwrite", "true")
    async with session.post(f"{base_url}/upload/image", data=form) as resp:
        resp.raise_for_status()
        data = await resp.json()
        sub = data.get("subfolder", "")
        return f"{sub}/{data['name']}" if sub else data["name"]


def flip_normal_green_channel(normal_path: Path) -> None:
    """Invert tangent-space normal G channel (OpenGL +Y <-> DirectX -Y) in place."""
    with Image.open(normal_path) as im:
        arr = np.array(im.convert("RGB"), dtype=np.uint8)
    arr[:, :, 1] = (255 - arr[:, :, 1]).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(normal_path, format="PNG")


def pack_godot_rough_ao_height(
    roughness_path: Path,
    ao_path: Path,
    height_path: Path,
    out_path: Path,
) -> dict[str, Any]:
    """Pack 8-bit RGB Godot terrain/prop texture: R=Roughness, G=AO, B=Height8.

    Matches Watney-Protocol shaders (mars_regolith.gdshader, mars_berm.gdshader,
    GlbAssetCache). Preserves full-precision 16-bit height PNG separately.
    """
    with Image.open(roughness_path) as im_r:
        r = np.array(im_r.convert("L"), dtype=np.uint8)
    with Image.open(ao_path) as im_g:
        g = np.array(im_g.convert("L"), dtype=np.uint8)
    with Image.open(height_path) as im_h:
        h_arr = np.array(im_h)
    if h_arr.dtype == np.uint16:
        b = np.clip(np.round(h_arr.astype(np.float32) / 257.0), 0, 255).astype(np.uint8)
    elif h_arr.ndim == 3:
        b = h_arr[:, :, 0].astype(np.uint8)
    else:
        b = h_arr.astype(np.uint8)

    if not (r.shape == g.shape == b.shape):
        raise RuntimeError(f"Channel shape mismatch for ORM pack: R={r.shape}, G={g.shape}, B={b.shape}")

    packed = np.stack([r, g, b], axis=-1)
    Image.fromarray(packed, mode="RGB").save(out_path, format="PNG")
    return {
        "mode": "RGB",
        "dtype": "uint8",
        "shape": list(packed.shape),
        "bytes": out_path.stat().st_size,
        "channels": "R=Roughness, G=AO, B=Height8",
    }


def inspect_output_map(path: Path, map_name: str, expected_size: tuple[int, int]) -> dict[str, Any]:
    with Image.open(path) as im:
        mode = im.mode
        size = im.size
        arr = np.array(im)
    if size != expected_size:
        raise RuntimeError(f"{map_name} size {size} != expected {expected_size}")
    if not np.isfinite(arr).all():
        raise RuntimeError(f"{map_name} contains non-finite values!")
    if arr.min() == arr.max():
        raise RuntimeError(f"{map_name} is constant ({arr.min()}) — likely collapsed/blank!")
    f = arr.astype(np.float64)
    scale = 255.0 / 65535.0 if arr.dtype == np.uint16 else 1.0
    seam_lr = float(np.abs(f[:, 0] - f[:, -1]).mean() * scale)
    seam_tb = float(np.abs(f[0, :] - f[-1, :]).mean() * scale)
    return {
        "mode": mode,
        "dtype": str(arr.dtype),
        "shape": list(arr.shape),
        "bytes": path.stat().st_size,
        "min": int(arr.min()),
        "max": int(arr.max()),
        "mean": round(float(f.mean()), 4),
        "std": round(float(f.std()), 4),
        "seam_lr": round(seam_lr, 3),
        "seam_tb": round(seam_tb, 3),
    }


def _to_rgb_tile(path: Path, tile_px: int, is_16bit: bool = False) -> Image.Image:
    with Image.open(path) as im:
        arr = np.array(im)
    if is_16bit and arr.dtype == np.uint16:
        u8 = np.clip(np.round(arr.astype(np.float32) / 257.0), 0, 255).astype(np.uint8)
        im_rgb = Image.fromarray(u8, mode="L").convert("RGB")
    else:
        im_rgb = Image.fromarray(arr).convert("RGB")
    if im_rgb.size != (tile_px, tile_px):
        im_rgb = im_rgb.resize((tile_px, tile_px), Image.Resampling.LANCZOS)
    return im_rgb


def render_contact_sheet(
    input_bytes: bytes,
    saved_paths: dict[str, str],
    out_path: Path,
    title: str,
    map_stats: dict[str, dict[str, Any]],
    invert_normal_y: bool,
    tile_px: int = 512,
) -> None:
    pad = 16
    header_h = 48
    label_h = 34
    cols, rows = 3, 2
    w = pad + cols * (tile_px + pad)
    h = header_h + pad + rows * (tile_px + label_h + pad)

    canvas = Image.new("RGB", (w, h), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)

    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
        font_label = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
    except Exception:
        font_title = ImageFont.load_default()
        font_label = ImageFont.load_default()

    draw.text((pad, 12), title, fill=(240, 242, 246), font=font_title)

    with Image.open(io.BytesIO(input_bytes)) as im_in:
        in_tile = im_in.convert("RGB")
        if in_tile.size != (tile_px, tile_px):
            in_tile = in_tile.resize((tile_px, tile_px), Image.Resampling.LANCZOS)

    h_st = map_stats["height"]
    norm_conv = "DirectX -Y" if invert_normal_y else "OpenGL +Y"
    tiles = [
        ("1. Input Albedo", in_tile),
        ("2. Basecolor (Delit 8-bit)", _to_rgb_tile(Path(saved_paths["basecolor"]), tile_px, False)),
        (f"3. Normal ({norm_conv} 8-bit)", _to_rgb_tile(Path(saved_paths["normal"]), tile_px, False)),
        (f"4. Height (16-bit [{h_st['min']}..{h_st['max']}])", _to_rgb_tile(Path(saved_paths["height"]), tile_px, True)),
        (f"5. Roughness (mean={map_stats['roughness']['mean']:.0f})", _to_rgb_tile(Path(saved_paths["roughness"]), tile_px, False)),
        (f"6. Ambient Occlusion (mean={map_stats['ao']['mean']:.0f})", _to_rgb_tile(Path(saved_paths["ao"]), tile_px, False)),
    ]

    for idx, (label, tile) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_px + pad)
        y = header_h + pad + r * (tile_px + label_h + pad)
        draw.rectangle([x - 1, y - 1, x + tile_px, y + label_h + tile_px], outline=(65, 72, 84), width=1)
        draw.rectangle([x, y, x + tile_px - 1, y + label_h - 1], fill=(30, 34, 42))
        draw.text((x + 10, y + 6), label, fill=(230, 234, 240), font=font_label)
        canvas.paste(tile, (x, y + label_h))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")


async def run_single_material(
    session: aiohttp.ClientSession,
    base_url: str,
    template: dict[str, Any],
    src_path: Path,
    out_dir: Path,
    mat_name: str,
    target_size: int | None,
    seamless: bool,
    pack_godot_orm: bool,
    invert_normal_y: bool,
    contact_sheet_path: Path | None,
    verbose_nodes: bool,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)

    png_bytes, size = prepare_input_image(src_path, target_size)
    upload_name = f"tatami_in_{mat_name}_{size[0]}x{size[1]}.png"
    server_img_name = await upload_image(session, base_url, upload_name, png_bytes)

    prompt = build_prompt(template, server_img_name, mat_name, seamless)
    client_id = str(uuid.uuid4())
    ws_url = base_url.replace("http://", "ws://").replace("https://", "wss://") + f"/ws?clientId={client_id}"

    node_timings: list[dict[str, Any]] = []
    cached_nodes: list[str] = []
    current_node: str | None = None
    current_node_t0: float | None = None

    t_submit = time.perf_counter()
    async with session.ws_connect(ws_url, max_msg_size=64 * 1024 * 1024) as ws:
        async with session.post(
            f"{base_url}/prompt",
            json={"prompt": prompt, "client_id": client_id},
        ) as resp:
            body_text = await resp.text()
            if resp.status != 200:
                raise RuntimeError(f"ComfyUI /prompt rejected ({resp.status}): {body_text}")
            prompt_id = json.loads(body_text)["prompt_id"]
        print(f"  Submitted prompt_id={prompt_id} ({size[0]}x{size[1]}, seamless={seamless})", flush=True)

        async for msg in ws:
            if msg.type != aiohttp.WSMsgType.TEXT:
                continue
            payload = json.loads(msg.data)
            mtype = payload.get("type")
            mdata = payload.get("data", {})
            if mdata.get("prompt_id") not in (None, prompt_id):
                continue

            now = time.perf_counter()
            if mtype == "execution_cached":
                cached_nodes.extend(mdata.get("nodes", []))
            elif mtype == "executing":
                if current_node is not None and current_node_t0 is not None:
                    dt = now - current_node_t0
                    label = NODE_LABELS.get(current_node, prompt.get(current_node, {}).get("class_type", current_node))
                    node_timings.append({"node_id": current_node, "label": label, "seconds": round(dt, 4)})
                    if verbose_nodes or dt >= 1.0:
                        print(f"    node {current_node:>3s} [{label}]: {dt:.2f}s", flush=True)
                next_node = mdata.get("node")
                if next_node is None:
                    break
                current_node = str(next_node)
                current_node_t0 = now
            elif mtype == "execution_error":
                raise RuntimeError(
                    f"ComfyUI execution_error on node {mdata.get('node_id')} ({mdata.get('node_type')}): "
                    f"{mdata.get('exception_message')}\n{''.join(mdata.get('traceback', []))}"
                )
            elif mtype == "execution_interrupted":
                raise RuntimeError(f"ComfyUI execution_interrupted: {mdata}")

    t_total = time.perf_counter() - t_submit

    async with session.get(f"{base_url}/history/{prompt_id}") as resp:
        resp.raise_for_status()
        history = (await resp.json())[prompt_id]

    outputs_meta = history.get("outputs", {})
    saved_paths: dict[str, str] = {}
    map_stats: dict[str, dict[str, Any]] = {}

    for nid, map_name in SAVE_NODE_MAP.items():
        imgs = outputs_meta.get(nid, {}).get("images", [])
        if not imgs:
            raise RuntimeError(f"Missing output for node {nid} ({map_name}) in history!")
        info = imgs[0]
        params = {
            "filename": info["filename"],
            "subfolder": info.get("subfolder", ""),
            "type": info.get("type", "output"),
        }
        async with session.get(f"{base_url}/view", params=params) as resp:
            resp.raise_for_status()
            img_bytes = await resp.read()
        dst = out_dir / f"{mat_name}_{map_name}.png"
        dst.write_bytes(img_bytes)
        if map_name == "normal" and invert_normal_y:
            flip_normal_green_channel(dst)
        saved_paths[map_name] = str(dst)
        map_stats[map_name] = inspect_output_map(dst, map_name, size)
        st = map_stats[map_name]
        print(
            f"    SAVED {map_name:9s} -> {dst.name} | {st['mode']} {st['dtype']} "
            f"[{st['min']}..{st['max']}] mean={st['mean']:.1f} seam=({st['seam_lr']:.2f}, {st['seam_tb']:.2f})",
            flush=True,
        )

    orm_info: dict[str, Any] | None = None
    if pack_godot_orm:
        orm_path = out_dir / f"{mat_name}_rough_ao_height.png"
        orm_info = pack_godot_rough_ao_height(
            roughness_path=Path(saved_paths["roughness"]),
            ao_path=Path(saved_paths["ao"]),
            height_path=Path(saved_paths["height"]),
            out_path=orm_path,
        )
        saved_paths["rough_ao_height"] = str(orm_path)
        print(f"    PACKED godot ORM -> {orm_path.name} ({orm_info['channels']})", flush=True)

    if contact_sheet_path is not None:
        render_contact_sheet(
            input_bytes=png_bytes,
            saved_paths=saved_paths,
            out_path=contact_sheet_path,
            title=f"Comfy-Tatami — {mat_name} ({size[0]}x{size[1]}, seamless={seamless}, {t_total:.1f}s)",
            map_stats=map_stats,
            invert_normal_y=invert_normal_y,
        )
        print(f"    CONTACT SHEET    -> {contact_sheet_path.name}", flush=True)

    return {
        "material": mat_name,
        "source": str(src_path),
        "size": list(size),
        "seamless": seamless,
        "normal_convention": "DirectX -Y" if invert_normal_y else "OpenGL +Y (Godot native)",
        "prompt_id": prompt_id,
        "total_seconds": round(t_total, 4),
        "cached_nodes": cached_nodes,
        "node_timings": node_timings,
        "outputs": saved_paths,
        "stats": map_stats,
        "godot_orm": orm_info,
        "contact_sheet": str(contact_sheet_path) if contact_sheet_path else None,
        "status": "ok",
    }


async def main_async(args: argparse.Namespace) -> int:
    template_path = Path(args.template)
    template = json.loads(template_path.read_text(encoding="utf-8"))

    input_root = Path(args.input)
    inputs = discover_inputs(input_root, recursive=args.recursive)
    if not inputs:
        raise RuntimeError(f"No supported seed images found in {input_root}")

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    timing_path = Path(args.timing_json) if args.timing_json else (out_dir / "tatami_batch_timing.json")

    jobs: list[tuple[Path, str]] = []
    seen_names: set[str] = set()
    for src in inputs:
        mat_name = derive_material_name(src, input_root, args.name if len(inputs) == 1 else None)
        if mat_name in seen_names:
            raise ValueError(f"Duplicate derived material name '{mat_name}' (from {src}); rename inputs to be unique.")
        seen_names.add(mat_name)
        jobs.append((src, mat_name))

    total_jobs = len(jobs)
    to_run = [
        (src, name) for src, name in jobs
        if not (args.skip_existing and is_material_complete(out_dir, name, args.pack_godot_orm))
    ]
    skipped_count = total_jobs - len(to_run)

    print(
        f"Comfy-Tatami Batch: {total_jobs} input(s) | {len(to_run)} to process | {skipped_count} skipped (--skip-existing={args.skip_existing})",
        flush=True,
    )
    print(
        f"Settings: size={args.size or 'native'} | seamless={args.seamless} | "
        f"pack_godot_orm={args.pack_godot_orm} | invert_normal_y={args.invert_normal_y} | "
        f"contact_sheet={args.contact_sheet}",
        flush=True,
    )

    if not to_run:
        print("All materials already exist and are non-empty. Nothing to do.", flush=True)
        return 0

    connector = aiohttp.TCPConnector(limit=8)
    async with aiohttp.ClientSession(connector=connector) as session:
        sys_stats = await wait_for_server(session, args.comfy_url.rstrip("/"), timeout=args.wait_timeout)
        dev_name = (sys_stats.get("devices") or [{}])[0].get("name", "unknown")
        torch_ver = sys_stats.get("system", {}).get("pytorch_version", "unknown")
        print(f"Connected to ComfyUI at {args.comfy_url} | device={dev_name} | torch={torch_ver}", flush=True)

        results: list[dict[str, Any]] = []
        completed_durations: list[float] = []
        failed_count = 0
        t_batch = time.perf_counter()

        for idx, (src, mat_name) in enumerate(to_run, 1):
            print(f"\n[{idx}/{len(to_run)}] Processing '{mat_name}' <- {src.name}", flush=True)
            cs_path: Path | None = None
            if args.contact_sheet:
                if args.contact_sheet_path and len(to_run) == 1:
                    cs_path = Path(args.contact_sheet_path)
                else:
                    cs_path = out_dir / f"{mat_name}_contact_sheet.png"

            t_item = time.perf_counter()
            try:
                res = await run_single_material(
                    session=session,
                    base_url=args.comfy_url.rstrip("/"),
                    template=template,
                    src_path=src,
                    out_dir=out_dir,
                    mat_name=mat_name,
                    target_size=args.size,
                    seamless=args.seamless,
                    pack_godot_orm=args.pack_godot_orm,
                    invert_normal_y=args.invert_normal_y,
                    contact_sheet_path=cs_path,
                    verbose_nodes=args.verbose_nodes,
                )
                dt_item = time.perf_counter() - t_item
                completed_durations.append(dt_item)
                results.append(res)

                avg_s = sum(completed_durations) / len(completed_durations)
                rem = len(to_run) - idx
                eta_str = format_duration(avg_s * rem)
                rate_hr = 3600.0 / avg_s if avg_s > 0 else 0.0
                print(
                    f"[{idx}/{len(to_run)}] DONE '{mat_name}' in {dt_item:.1f}s | "
                    f"avg={avg_s:.1f}s/mat ({rate_hr:.1f} mat/hr) | remaining={rem} | ETA={eta_str}",
                    flush=True,
                )
            except Exception as e:
                failed_count += 1
                print(f"[{idx}/{len(to_run)}] FAILED '{mat_name}': {e}", file=sys.stderr, flush=True)
                results.append({
                    "material": mat_name,
                    "source": str(src),
                    "status": "error",
                    "error": str(e),
                })
                if args.fail_fast:
                    raise

            # Persist timing report incrementally after every material for crash resilience
            summary = {
                "comfy_url": args.comfy_url,
                "system_stats": sys_stats,
                "settings": {
                    "size": args.size,
                    "seamless": args.seamless,
                    "pack_godot_orm": args.pack_godot_orm,
                    "invert_normal_y": args.invert_normal_y,
                    "contact_sheet": args.contact_sheet,
                },
                "counts": {
                    "total_discovered": total_jobs,
                    "skipped_existing": skipped_count,
                    "attempted": len(results),
                    "succeeded": len(completed_durations),
                    "failed": failed_count,
                },
                "batch_elapsed_seconds": round(time.perf_counter() - t_batch, 4),
                "materials": results,
            }
            timing_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

        batch_s = time.perf_counter() - t_batch
        print(
            f"\nBatch finished in {format_duration(batch_s)} | "
            f"succeeded={len(completed_durations)} | skipped={skipped_count} | failed={failed_count}",
            flush=True,
        )
        print(f"Timing report: {timing_path}", flush=True)
        return 1 if failed_count > 0 else 0


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Headless Comfy-Org/Comfy-Tatami PBR extraction batch runner for Watney-Protocol.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--input", required=True, help="Seed texture file or directory of seed textures.")
    p.add_argument("--output", "--output-dir", dest="output", required=True, help="Output directory for PBR PNGs.")
    p.add_argument("--name", default=None, help="Override material prefix (single-file mode only).")
    p.add_argument("--recursive", action="store_true", help="Recurse into subdirectories when --input is a directory.")
    p.add_argument("--size", type=int, default=1024, help="Target square resolution in px (e.g. 1024, 2048; 0 = native).")
    p.add_argument(
        "--seamless",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable SeamlessTiling + SeamlessTilingVAE wrap-around.",
    )
    p.add_argument(
        "--skip-existing",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Skip materials whose output maps already exist (safe overnight resume).",
    )
    p.add_argument(
        "--pack-godot-orm",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Also pack 8-bit <name>_rough_ao_height.png (R=Roughness, G=AO, B=Height8).",
    )
    p.add_argument(
        "--contact-sheet",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Render a 2x3 visual QA contact sheet (<name>_contact_sheet.png) per material.",
    )
    p.add_argument(
        "--contact-sheet-path",
        default=None,
        help="Optional explicit path for the contact sheet when running a single material.",
    )
    p.add_argument(
        "--invert-normal-y",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Flip normal map G channel (DirectX -Y). Leave OFF for Godot 4.x OpenGL +Y native.",
    )
    p.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop immediately on first material error instead of continuing the overnight batch.",
    )
    p.add_argument("--verbose-nodes", action="store_true", help="Print timing for every fast (<1s) node too.")
    p.add_argument("--comfy-url", default="http://127.0.0.1:8188", help="Base URL of running ComfyUI server.")
    p.add_argument("--template", default=str(DEFAULT_TEMPLATE), help="Path to tatami_i2mat_api_template.json.")
    p.add_argument("--timing-json", default=None, help="Path for timing report JSON (defaults inside --output).")
    p.add_argument("--wait-timeout", type=float, default=180.0, help="Seconds to wait for ComfyUI /system_stats.")
    args = p.parse_args()
    if args.size == 0:
        args.size = None
    return args


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main_async(parse_args())))
