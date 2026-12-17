# Comfy-Tatami Offline PBR Extraction Toolchain

Offline image-to-PBR material pipeline for **Watney-Protocol**, powered by `Comfy-Org/Comfy-Tatami` (1-step `Qwen-Image-Edit-2509` INT8 ConvRot + 5 specialized PBR LoRAs) running locally on native Windows AMD ROCm (`RX 6750 XT`).

> Model weights (`27.74 GiB`) and ComfyUI live **outside this repo** at `D:\ComfyUI` — never commit `.safetensors` weights or raw batch scratch outputs into git.

---

## Quick Start

### One-Click Overnight Batch (Recommended)
Automatically launches `D:\ComfyUI\start_comfy_rocm.ps1` if port `8188` is idle, processes all seed textures with safe crash-resumption (`--skip-existing`), writes Godot-packed ORM maps + contact sheets, and cleanly shuts down the GPU server on exit:

```powershell
# Entire directory of tileable 1024x1024 terrain/surface seeds (seamless + Godot ORM ON by default)
.\tools\tatami\run_overnight_batch.ps1 `
    -InputPath "D:\tatami_seeds\mars_surfaces" `
    -OutputDir "D:\tatami_out\mars_surfaces"

# Single texture test
.\tools\tatami\run_overnight_batch.ps1 `
    -InputPath "game\assets\terrain\pbr\basalt_rock_albedo.jpg" `
    -OutputDir "D:\tatami_out\smoke" `
    -Name "basalt_rock_test"

# Non-tiling prop/decal/panel texture at native resolution
.\tools\tatami\run_overnight_batch.ps1 `
    -InputPath "D:\tatami_seeds\isru_panels" `
    -OutputDir "D:\tatami_out\isru_panels" `
    -Size 0 `
    -NoSeamless
```

### Direct Python Runner (Against an Already-Running ComfyUI Server)
```powershell
D:\ComfyUI\venv\Scripts\python.exe tools\tatami\run_tatami_batch.py `
    --input "D:\tatami_seeds" `
    --output "D:\tatami_out" `
    --size 1024 `
    --seamless `
    --skip-existing `
    --pack-godot-orm `
    --contact-sheet
```

---

## Output Maps per Material

For each input texture `<name>`, the runner writes:

| File | Format | Notes |
|---|---|---|
| `<name>_basecolor.png` | 8-bit RGB sRGB | Delit diffuse albedo (shadows/highlights removed via `MarigoldV2PostProcess("albedo")`) |
| `<name>_normal.png` | 8-bit RGB | Tangent-space normal map — **OpenGL `+Y` up (Godot 4.x native!)** |
| `<name>_height.png` | **16-bit grayscale** (`I;16`) | Full-precision normalized height (`MarigoldV2PostProcess("depth")`, near/high = bright) |
| `<name>_roughness.png` | 8-bit grayscale (`L`) | Physically based roughness |
| `<name>_ao.png` | 8-bit grayscale (`L`) | Crevice ambient occlusion |
| `<name>_rough_ao_height.png` | 8-bit RGB | **Godot-ready packed ORM** (`R=Roughness`, `G=AO`, `B=Height8`), matching `mars_regolith.gdshader`, `mars_berm.gdshader`, and `GlbAssetCache` |
| `<name>_contact_sheet.png` | 8-bit RGB (2×3) | Side-by-side visual QA grid (Input, Basecolor, Normal, Height, Roughness, AO) |

### Normal Convention Verification (OpenGL `+Y` = Godot Native)
Verified mathematically on `mars_basalt_rock_1024_normal.png` against `mars_basalt_rock_1024_height.png` and against Watney-Protocol's existing `game/assets/terrain/pbr/basalt_rock_normal.png`:
- `corr(nx, -dh/dx) = +0.7428` (top 5% slopes; `+0.6749` all pixels) → `+X` right
- `corr(ny, +dh/drow) = +0.8377` (top 5% slopes; `+0.7650` all pixels) → **`+Y` up (OpenGL)**
- Direct pixel correlation vs existing `basalt_rock_normal.png`: `nx = +0.5157`, `ny = +0.5757`
- **Conclusion:** Leave `--invert-normal-y` **OFF** (default) for Godot 4.x. Use `--invert-normal-y` only if exporting to a DirectX `-Y` consumer.

---

## Verified Local ROCm Setup & Maintenance Notes (`D:\ComfyUI`)

- **Hardware:** AMD Radeon RX 6750 XT (`12 GB` VRAM, RDNA2 `gfx1031`), Ryzen 7 5800X, `64 GB` RAM, Windows 11
- **Stack:** Python `3.13.7` (`D:\ComfyUI\venv`), ComfyUI `0.49.0` (`master`), `torch==2.11.0+rocm7.14.0a20260612` (`HIP 7.14.60850`, index `https://rocm.nightlies.amd.com/v2-staging/gfx103X-all/`), `comfy-aimdo==0.6.2` (DynamicVRAM), `comfy-kitchen==0.2.44` (`hip` backend)
- **Weights (`27.74 GiB`, 12 files in `D:\ComfyUI\models\`):**
  - `diffusion_models/qwen_image_edit_2509_int8_convrot.safetensors` (`19.09 GiB`)
  - `loras/comfy_tatami_{ao,basecolor,height,normal,roughness}.safetensors` (`5 × 1.59 GiB`)
  - `embeddings/marigold_v2_{albedo,depth,normals}_conditioning.safetensors` (`3 × ~2.4 MiB`)
  - `vae/marigold_v2_{albedo,depth_log_stage2,normals}_vae.safetensors` (`3 × 242 MiB`)

### 1. Required MIOpen Environment Variables (`D:\ComfyUI\start_comfy_rocm.ps1`)
On RDNA2 (`gfx1031`) Windows, default MIOpen `EvaluateInvokers` triggers a WDDM TDR / `unspecified launch failure` on `WanVAE` 1024×1024 convolutions and takes ~2 min per encode. Setting these 5 env vars routes convolutions cleanly to native `rocBLAS` GEMM kernels (`~1.1s` standalone encode, `~2.3s` decode, zero crashes):

```powershell
$env:MIOPEN_FIND_MODE = "2"
$env:MIOPEN_DEBUG_CONV_WINOGRAD = "0"
$env:MIOPEN_DEBUG_CONV_IMPLICIT_GEMM = "0"
$env:MIOPEN_DEBUG_CONV_FFT = "0"
$env:MIOPEN_DEBUG_CONV_DIRECT = "0"
```

Launch flags used by `start_comfy_rocm.ps1`:
`main.py --listen 127.0.0.1 --port 8188 --disable-pinned-memory --disable-auto-launch`

### 2. Maintenance Note If Updating ComfyUI (`supports_int8_compute()`)
`hipBLASLt` does not ship `gfx1031` INT8 GEMM kernels (`torch._int_mm` throws `HIPBLAS_STATUS_INVALID_VALUE`). A 17-line cached runtime probe was added to `supports_int8_compute()` in `D:\ComfyUI\comfy\model_management.py` for `is_amd()` so ComfyUI automatically falls back to `comfy_kitchen`'s native GPU HIP kernel `dequantize_int8_convrot_weight_dtype` + `rocBLAS` FP16 GEMM (while keeping weights compact INT8 in RAM/VRAM).

If you ever run `git pull` inside `D:\ComfyUI`, verify `git -C D:\ComfyUI diff comfy/model_management.py` (or check whether upstream ComfyUI has added an AMD RDNA2 `_int_mm` probe) before running Tatami.

---

## Verified Throughput (RX 6750 XT, Native ROCm 7.14)

- **1024×1024 (measured):**
  - Cold first-material total: **`186.0 s`** (`~3m 06s`, including `~5.6 s` cold weight staging)
  - Warm steady-state: **`~175–180 s`** per 5-map material (`~18.5 s` per Qwen 20B 1-step map + `~15 s` per DynamicVRAM-paged VAE decode)
  - **Overnight throughput:** **`~20 materials/hour`** (**`~160 materials`** per 8-hour night)
- **2048×2048 (unmeasured extrapolation):**
  - Tatami was trained on 1024 px crops of 2048 px renders, so 1024 px is its native sweet spot. 2048 px requires ~4× pixels and quadratic DiT attention (~12–18 min/material, **~3–5 materials/hour**); test 1 tile first before queuing a large 2048 px batch.

---

## Starter Candidate List — Bespoke Mars & ISRU Overnight Texture Packs

Feed flat, top-down, evenly lit square seeds (`1024×1024` or `2048×2048`) to build bespoke Watney-Protocol PBR sets:

1. **Arcadia Planitia Terrain & Micro-Geomorphology (`--seamless`)**
   - Hematite-dusted vesicular basalt slabs & fractured lava crust
   - Aeolian megaripple sand (fine reddish iron-oxide + coarse dark basaltic crest lag)
   - Evaporite / sulfate salt-crust duricrust polygons & mudcracks
   - Impact-breccia scree & angular cobble talus
   - Subsurface water-ice / dirty regolith permafrost exposed in trench walls
   - Compacted rover wheel-track & graded landing-pad sintered regolith
2. **ISRU Industrial & Habitat Surfaces (`--seamless` for tiling panels, `--no-seamless` for hero decals)**
   - Microwave-sintered regolith interlocking masonry bricks (berm & radiation-shield walls)
   - Brushed / dust-weathered 6061-T6 aluminum & titanium pressure-vessel hull plating
   - Multi-layer insulation (MLI) crinkled gold Kapton & aluminized Mylar blankets
   - High-wear silicone/EPDM airlock seals, Kevlar-weave inflatable hab fabric (TransHab style)
   - Martian-dust-coated monocrystalline solar cell arrays & radiator louvers
   - Anti-slip perforated steel catwalk grating & cryogenic LOX/CH4 tank insulation foam
