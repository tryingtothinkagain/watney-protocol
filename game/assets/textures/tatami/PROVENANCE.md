# Watney-Protocol — Mars + ISRU Pack 01 Seed Provenance

**Pack Directory:** `D:\TatamiSeeds\mars_isru_pack_01\`
**Baked PBR Output Directory:** `D:\TatamiOutputs\mars_isru_pack_01\`
**Resolution / Tiling:** All 16 seed tiles are `1024×1024` 8-bit RGB PNG, top-down, evenly lit, and seamlessly tiled across X & Y.
**Commercial Licensing:** **100% Commercial-Safe** — Track A uses U.S. Government / NASA / JPL public-domain imagery (17 U.S.C. § 105, NASA Media Usage Guidelines); Track B uses 100% original procedural Cycles studio renders authored in Blender 5.3.1.

---

## Track A — 6 Public-Domain NASA Mars Rover / Lander Surface Close-Ups

All 6 source originals were fetched directly from the official NASA Images API (`https://images-api.nasa.gov/asset/<PIA>`), cropped strictly to flat interior ground/rock surfaces (zero spacecraft hardware, zero text bars, zero sky), illumination-leveled, and made seamlessly tileable using a periodic 2-band (low-freq + high-freq) radial offset blend (`build_nasa_seeds.py`).

| # | Seed Filename | NASA Photojournal ID | Official Title & Instrument | Exact Source URL | Crop Box `(x0, y0, size)` & Processing | License |
|---|---|---|---|---|---|---|
| 01 | `01_mars_arcadia_regolith_dust.png` | `PIA19677` | *Diverse Grains in Mars Sandstone Target Big Arm* (Curiosity MAHLI) | `http://images-assets.nasa.gov/image/PIA19677/PIA19677~orig.jpg` | `(200, 0, 1184)` → seamless `1024×1024` | Public Domain (NASA/JPL-Caltech/MSSS) |
| 02 | `02_mars_pebble_lag_gravel.png` | `PIA20171` | *Surface Close-up of a Martian Sand Dune* (Curiosity MAHLI) | `http://images-assets.nasa.gov/image/PIA20171/PIA20171~orig.jpg` | `(212, 0, 1198)`, local median removal of single bright outlier white pebble → seamless `1024×1024` | Public Domain (NASA/JPL-Caltech/MSSS) |
| 03 | `03_mars_layered_bedrock_sedimentary.png` | `PIA25659` | *Perseverance's WATSON Views Bettys Rock* (Perseverance SHERLOC/WATSON) | `http://images-assets.nasa.gov/image/PIA25659/PIA25659~orig.jpg` | `(122, 0, 720)` → seamless `1024×1024` | Public Domain (NASA/JPL-Caltech/MSSS) |
| 04 | `04_mars_vesicular_basalt_boulder.png` | `PIA24728` | *WATSON Views "Foux"* (Perseverance SHERLOC/WATSON, Jezero Crater) | `http://images-assets.nasa.gov/image/PIA24728/PIA24728~orig.jpg` | `(200, 0, 1184)` → seamless `1024×1024` | Public Domain (NASA/JPL-Caltech/MSSS) |
| 05 | `05_mars_frost_permafrost_regolith.png` | `PIA11132` | *Frost on Mars* (Viking Lander 2 / Mars water-frost dusted regolith) | `http://images-assets.nasa.gov/image/PIA11132/PIA11132~orig.jpg` | `(290, 580, 444)` foreground frost-dusted regolith & cobbles (zero sky/horizon) → seamless `1024×1024` | Public Domain (NASA/JPL) |
| 06 | `06_mars_compacted_rover_soil.png` | `PIA20170` | *Martian Sand Disturbed by Rover Wheel* (Curiosity MAHLI) | `http://images-assets.nasa.gov/image/PIA20170/PIA20170~orig.jpg` | `(0, 180, 780)` cohesive compacted wheel-compressed regolith → seamless `1024×1024` | Public Domain (NASA/JPL-Caltech/MSSS) |

---

## Track B — 10 Original Blender 5.3.1 Cycles Procedural Studio Material Renders

All 10 bespoke ISRU & aerospace material tiles were rendered orthographically top-down (`1024×1024`, Cycles 24 samples + OpenImageDenoise, AgX Medium High Contrast, 4-quadrant off-axis studio softbox lighting) over a `3×3` tiled plane using exact 4D periodic torus coordinates (`cos(2πu), sin(2πu), cos(2πv), sin(2πv)`) and integer-period procedural geometry for exact mathematical seamless tiling (`render_isru_seeds_blender.py`).

| # | Seed Filename | Material Description | Intended Watney-Protocol Use | License |
|---|---|---|---|---|
| 07 | `07_isru_lavacrete_layered_wall.png` | 16 horizontal 3D-printed Martian Lavacrete extruded bead courses w/ aggregate grit, air pores & nozzle striations | 3D-printed hab shells, ISRU domes, sinter-concrete walls | Original work (Watney-Protocol) |
| 08 | `08_isru_sintered_basalt_brick.png` | Interlocking dark microwave-sintered vesicular basalt masonry bricks in tight stretcher bond w/ ochre-dusted joints | Radiation berms, kiln pads, sintered pavers & retaining walls | Original work (Watney-Protocol) |
| 09 | `09_isru_fired_basalt_ceramic_glaze.png` | Kiln-fired dark obsidian/bronze/indigo annealed Martian basalt stoneware glaze w/ micro-craze & mineral flecks | Mei's H3 ceramics, kiln-glazed labware & thermal tiles | Original work (Watney-Protocol) |
| 10 | `10_isru_kapton_mli_gold_foil.png` | Crinkled aerospace gold Kapton MLI blanket w/ multi-scale metallic Voronoi facets & 4×4 diamond-quilted seams | Hab/lander thermal blankets, cryo piping & avionics bays | Original work (Watney-Protocol) |
| 11 | `11_isru_silver_mli_cryo_foil.png` | Crinkled aluminized Mylar / silver cryogenic MLI wrap w/ subtle ripstop scrim reinforcement grid | LOX/LCH4 propellant depots, cryo radiators & rover shrouds | Original work (Watney-Protocol) |
| 12 | `12_isru_copv_filament_weave.png` | Helical ±45° filament-wound carbon/ceramic COPV pressure-vessel tow weave w/ glossy epoxy matrix coat | High-pressure O2/N2/CH4 COPV tanks & structural composite tubes | Original work (Watney-Protocol) |
| 13 | `13_isru_monolithic_ti_al_billet.png` | Satin CNC-milled aerospace Al-Li 2195 / Ti-6Al-4V billet w/ overlapping circular fly-cut arcs & anisotropic brushing | Machined airlock frames, lander struts & ISRU reactor housings | Original work (Watney-Protocol) |
| 14 | `14_isru_basalt_fiber_wool_plug.png` | Dense multi-angle felted dark bronze-charcoal spun Martian basalt-fiber wool mat | Hydroponic root plugs & high-temp furnace/hab insulation | Original work (Watney-Protocol) |
| 15 | `15_isru_perforated_anti_slip_grate.png` | Gunmetal steel diamond-plate & perforated anti-slip airlock deck w/ Martian ochre regolith settled in recesses | Airlock floors, rover ramps, ISRU catwalks & gantry decks | Original work (Watney-Protocol) |
| 16 | `16_isru_solar_imm3j_rollout_cells.png` | Flexible space-grade IMM3J triple-junction PV blanket (4×4 chamfered GaAs cells, silver busbars/fingers, dark Kapton gaps) | Roll-out Martian solar arrays & rover deck PV wings | Original work (Watney-Protocol) |

---

## Pack 01 Targeted Re-Bakes Promoted (05b, 06b, 11b; 13b rejected)

# Watney-Protocol — Mars + ISRU Pack 01 Targeted Re-Bakes Provenance

**Seeds Directory:** `D:\TatamiSeeds\mars_isru_pack_01_rebakes\`
**Baked PBR Output Directory:** `D:\TatamiOutputs\mars_isru_pack_01_rebakes\`
**Resolution / Tiling:** All 4 seed tiles are `1024×1024` 8-bit RGB PNG, strictly top-down nadir, evenly lit, and seamlessly tiled across X & Y.
**Commercial Licensing:** **100% Commercial-Safe** — 1 U.S. Government / NASA / JPL public-domain MAHLI nadir close-up (`PIA16566`) + 3 original procedural Cycles studio renders authored in Blender 5.3.1.

---

## Seed Inventory & Provenance

| # | Seed Filename | Source / Generator | Exact Provenance & Fix vs Pack 01 | License |
|---|---|---|---|---|
| 05b | `05b_mars_frost_permafrost_nadir.png` | Hybrid NASA PD (`PIA24728` + `PIA16566`) + Blender 5.3.1 Cycles orthographic nadir studio render (`render_rebakes_blender.py`) | NASA Images API (`images-api.nasa.gov`) verified `0` straight-down nadir Mars water-frost regolith photographs (Viking 2 `PIA11132` is oblique; Phoenix RAC/SSI trench shots are angled/small). Composited real seamless nadir NASA WATSON vesicular Martian basalt (`PIA24728`) & MAHLI compacted regolith (`PIA16566`) in Blender 5.3.1 Cycles with periodic 4D permafrost undulations and localized crystalline white-blue water-frost rime patches in cold hollows. | Public Domain (NASA/JPL-Caltech/MSSS) + Original work (Watney-Protocol) |
| 06b | `06b_mars_compacted_rover_soil_seamless.png` | NASA Photojournal `PIA16566` (*Close-up of Brushed Area on Martian Rock Target Ekwir_1*, Curiosity MAHLI) | Direct NASA Images API original `http://images-assets.nasa.gov/image/PIA16566/PIA16566~orig.jpg` (`1605×1196`), interior nadir crop `(340, 20, 1460, 1140)` (zero scale bar), seamlessly tiled via Efros & Freeman dynamic-programming minimum-error seam carving (`build_06b_candidates.py`) — eliminates Pack 01 `06`'s vertical center height seam. | Public Domain (NASA/JPL-Caltech/MSSS) |
| 11b | `11b_isru_silver_mli_cryo_foil_shifted.png` | Original Blender 5.3.1 Cycles orthographic nadir studio render (`render_rebakes_blender.py`) | Broad, softer realistic `SMOOTH_F1` aluminized-Mylar foil crinkles (removing Pack 01 `11`'s noisy high-freq speckle) + subtle `8×8` ripstop Dacron scrim grid **phase-shifted by `+0.5` cell** so no grid line lies on pixel borders `0` or `1023`. | Original work (Watney-Protocol) |
| 13b | `13b_isru_monolithic_ti_al_billet_seamless.png` | Original Blender 5.3.1 Cycles orthographic nadir studio render (`render_rebakes_blender.py`) | Pure **zero-grid monolithic** CNC fly-cut `Al-Li 2195 / Ti-6Al-4V` aerospace billet — removes Pack 01 `13`'s `2×2` dark panel cross-seams while keeping continuous overlapping satin CNC circular fly-cut milling arcs & brushed grain. | Original work (Watney-Protocol) |
