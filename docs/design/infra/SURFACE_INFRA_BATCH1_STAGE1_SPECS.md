# Stage 1 Mechanical Engineering & Visual Reference Specs — Surface Infrastructure Batch 1: Hero Mars Landmarks

> **Pipeline Stage:** **Stage 1 — Engineering & Visual Spec** *(3-Stage Asset Creation Pipeline: Stage 1 Engineering Spec → Stage 2 Orthographic Turnaround Sheet for Director Approval → Stage 3 Pure-Gemini-Neon Blender 5.3.1 GLB + PBR Look-Dev)*  
> **Owner:** Mars Surface Infrastructure & Heavy Aerospace Asset Modeler  
> **Site Anchor:** Arcadia Planitia Outpost (`43.82184° N, 206.18077° E`, `-3,927.365 m` MOLA, `0.379 g₀` / `3.721 m/s²`, `8.75 mbar` CO₂, `-63 °C` mean / `-105 °C` winter night, Paschen `≤ 500 V DC`)  
> **Performance Target:** **144 Hz @ 1440p (Godot 4.8 Forward+)** — strict `GLTFDocument` zero-`.import`-bloat loading, packed `4K/2K` ORM + OpenGL normal textures, tight triangle & material-slot budgets, and zero shadow-casting on sub-`10 cm` details or emissive LEDs.  
> **Real-World Flight & NASA Architecture Lineage:** **SpaceX Starship V3** Mars cargo/crew lander & **ICON Project Olympus** sintered landing pad, **NASA 2024 Fission Surface Power (FSP) `40 kWe`** / Kilopower KRUSTY heritage, **Kleinhenz (2017) / NASA BVAD Rev2 Table 4-85** Sabatier + SOEC propellant depot & **SP-6107** Zero-Boil-Off (ZBO) cryo tankage, and **USAP South Pole Rodriguez Well (Rodwell) / Honeybee-NASA** shallow Arcadia glacial ice extraction (`Piqueux et al. 2019`).  
> **Sources Audited (Read-Only — Zero `.gd` or `MANIFEST.csv` Edits):** `docs/MANIFEST.csv`, `game/scripts/site/mars_surface_infra_builder.gd`, `game/scripts/site/mars_berm_builder.gd`, `docs/science/UTILITY_LAYOUT_SANITY_PASS_PROPOSAL.md`, `docs/science/SITE_POWER_AND_EPHEMERIS.md`, `docs/design/vehicles/CONSTRUCTION_FLEET_STAGE1_SPECS.md`, `docs/design/vehicles/SURFACE_FLEET_BATCH2_STAGE1_SPECS.md`.

---

## 0. Surface Infrastructure Batch 1 Overview, Coordinate Standards & Unified Visual Anchors

### 0.1 Master Hero Landmark Registry (100% Synced to Live Code & `MANIFEST.csv`)

| Spec Asset ID | `MANIFEST.csv` SKU(s) | Ship # & Arrival | Earth Launch Mass | Live World Coordinates `(X, Z)` | Stage 3 GLB Target(s) | Tri Budget | Material Slots |
|---|---|---|---:|---|---|---:|---:|
| **`LAND-STARSHIP-01`** | `VEH-SS-04` *(Row 87)*<br>*(on `ISRU-PAD-01` Row 19)* | Ship 4 (`2037-12-17`) | `0 kg` payload cap *(dry V3 spacecraft `~100–120 t`)* | **`(+180.0, +300.0)`** (`pad_y + 0.14 m`, `yaw = -149.04°`) | `land_starship_01.glb` | `≤ 48,000` | `≤ 8` |
| **`PWR-FSP-01`** | `PWR-FSP-01` *(Row 2)* + `PWR-PMAD-01` *(Row 3)* + `PWR-FSP-02` *(Row 23)*<br>*(future `FUT-FSP-02` Row 147)* | Ship 1 (`2031-10-22`, FSP-1/2)<br>Ship 2 (`2033-10-24`, FSP-3) | **`7,200 kg`** reactor + **`550 kg`** PMAD = **`7,750 kg/unit`** (`23,250 kg` ×3) | **`(-147.0, -30.0 / -10.0 / +10.0)`**<br>PMAD: `(-140.2, -28.4 / -8.4 / +11.6)` | `pwr_fsp_01_reactor.glb`<br>`pwr_pmad_01.glb` *(3× instanced)* | `≤ 28,000` reactor<br>`≤ 7,500` PMAD | `≤ 7` shared |
| **`ISRU-SAB-01` + `ISRU-LOX-01`** | `ISRU-SAB-01` *(Row 24)* + `ISRU-LOX-01` *(Row 25)* + `ISRU-CH4-01` *(Row 26)* + `ISRU-DEP-01` *(Row 29)* | Ship 2 (`2033-10-24`) | **`2,200 kg`** plant + **`2×1,700 kg`** LOX + **`2,800 kg`** LCH₄ + **`380 kg`** `26 m²` rad = **`8,780 kg`** *(depot core)* | **`(+100.0, +310.0)`** *(root behind `3.0 m` East blast berm; 4 terrain-snapped sub-skids)* | `isru_sab_01.glb`<br>`isru_lox_01.glb` *(×2)*<br>`isru_ch4_01.glb`<br>`isru_rad_26m2.glb` | `≤ 28,000` skid<br>`≤ 14,000` ×2 LOX<br>`≤ 12,000` CH₄<br>`≤ 6,500` rad | `≤ 8` shared |
| **`WTR-ROD-01`** *(+ `WTR-MROD-01`)* | `WTR-ROD-01` *(Row 13)*<br>`WTR-MROD-01` *(Row 30)*<br>*(pipes: `WTR-PIPE-01` Row 14)* | Ship 1 (`2031-10-22`, Primary)<br>Ship 2 (`2033-10-24`, Pad Micro) | **`4,600 kg`** primary<br>**`1,200 kg`** pad micro-rig | Primary: **`(-72.0, +8.0)`**<br>Micro: **`(+90.0, +316.0)`** | `wtr_rod_01.glb`<br>`wtr_mrod_01.glb` | `≤ 32,000` primary<br>`≤ 14,000` micro | `≤ 8` shared |

> **Outpost Performance Envelope (`144 Hz @ 1440p` Forward+):** Combined total geometry across all 4 hero landmark clusters (including `3×` instanced FSP reactors + `2×` instanced LOX spheres + both Rodwells) is **`~275,000–295,000` triangles** distributed across **4 widely separated frustum zones** (`West -147 m`, `Mid-West -72 m`, `NE Depot +100/+310 m`, `Olympus Pad +180/+300 m`). Because each facility is frustum-culled independently and separated by `75–350 m`, at most `1–2` hero landmarks are ever inside high-pixel foreground view at once, guaranteeing rock-solid `144 Hz @ 1440p` headroom with `≤ 8` draw calls per GLB.

### 0.2 Unified Visual-Style Anchors (100% Cohesive With Batch 1 & 2 Meridian Fleet)

Every Stage 2 Turnaround Sheet and Stage 3 Blender 5.3.1 Python PBR generator **MUST** anchor to the exact material palette established across `CON-EXC-01`, `CON-HAUL-01`, `CON-ROOF-01`, `CON-PRT-01`, `MOB-SEV-01`, and `MOB-CRT-01`:

| Anchor Material Class | Target sRGB Hex | Metallic | Roughness | Surface Micro-Detail & Weathering Rule |
|---|---|---:|---:|---|
| **Matte Weathered Z-93 / Silver-Teflon White** | `#DFDDD7` / `#DCDAD4` | `0.00–0.06` | `0.65–0.78` | Micro-ribbed heat-pipe panel channels + cassette seams; ZERO glossy plastic white; subtle ferric wind-dusting along lower `0.5 m`. |
| **Quilted Gold Kapton MLI Cryogenic Foil** | `#C49434` / `#B88B36` | `0.85–0.88` | `0.28–0.36` | Faceted cellular crinkle + stitched geodesic/gore quilt seams (`normal_scale ≈ 0.85`) banded by brushed anodized aluminum straps. |
| **Quilted Silver Mylar MLI Foil** | `#CFD4DC` / `#B5B9BE` | `0.88–0.90` | `0.25–0.32` | Matching crinkle + stitched quilt seams — distinguishes `LCH₄` & SOEC vessels instantaneously from Gold-MLI `LOX` & meltwater buffers. |
| **Cold-Rolled 304L Brushed Stainless Steel** | `#CED3DA` / `#B8BDC4` | `0.88–0.90` | `0.23–0.30` | Horizontal ring-weld seams, subtle sheet-to-sheet tone shift, directional grain; subtle reentry straw/violet heat temper near TPS edge & Raptor skirt. |
| **Hexagonal Black Ceramic TPS Tiles** | `#181A1F` *(grout `#0A0B0E`)* | `0.08` | `0.52` | Interlocking periodic hex tile relief with crisp recessed grout, subtle tile-to-tile matte variance, and light plasma scorch / dust patina near aft skirt. |
| **Heat-Blued Regeneratively-Cooled Inconel** | `#3C3F4D` *(violet/straw temper)* | `0.88` | `0.30` | Fine longitudinal regenerative cooling channel fluting + dark soot-stained interior throat walls. |
| **Bead-Blasted Dark Titanium / Gunmetal** | `#32363C` / `#363B42` | `0.62–0.64` | `0.46–0.48` | Heavy aerospace frames, skid decks, biological shield flanges, cryo saddles, pipe stanchions, and NEMA pressure bezels. |
| **Anodized 7075-T6 Aluminum + Dark CFRP** | Al `#A0A6AC` / CFRP `#24272B` | `0.78` / `0.12` | `0.36` / `0.45` | Open triangular space-truss chords (`Al-7075`) paired with slender matte dark carbon-fiber diagonal/thermal-break struts (`CFRP`). |
| **Muted Meridian Safety-Ochre & Hazard Stencils** | `#BD7D26` / `#B87822` | `0.14` | `0.54` | Strictly functional accents: crush-core collars, elevator basket, leveling jacks, cryo valve handwheels, compressor frame, and crisp charcoal/ochre aerospace stencils. **NO garish toy yellow, NO sci-fi chrome, NO glowing nuclear/laser neon!** |
| **Arcadia Basalt Dust Grounding** | `#7D4B34` *(MGS-1 ferric silt)* | `0.00` | `0.94` | Soft vertical dust-splash gradient across all ground-contact sand-pads, skid plinths, berm collars, and lower `0.45 m` wind-scour edges so every landmark melts naturally into HiRISE regolith. |

### 0.3 Blender 5.3.1 → Godot 4.8 Coordinate & Export Contract

All Stage 3 Pure-Gemini-Neon Blender 5.3.1 scripts must enforce the exact conventions verified in `tools/blender/vehicles/*/build_*.py`:
- **Coordinate Transform (`export_yup=True`):** Godot `(gx, gy, gz)` [`+X` right/port per asset spec, `+Y` up, `+Z` forward/outpost-facing] maps from Blender `(bx, by, bz) = (gx, -gz, gy)`.
- **Strict Ground Flush:** Primary ground-contact pads/plinths rest cleanly at **`y = 0.000 m`**; terrain-embedded skirts/wellhead casings/leveling-jack strokes extend explicitly to documented negative `y` bounds (e.g., `-0.45 m` to `-0.70 m`) to guarantee **zero floating edges on real HiRISE slopes**.
- **Texture & Mesh Packaging:** Self-contained `.glb` (`res://assets/infra/<asset_id>.glb`) with packed `PNG` (`sRGB` albedo, `Non-Color` ORM `[AO=R, Rough=G, Metal=B]`, `Non-Color` OpenGL `+Y` normal), `pivot_manifest.json`, and `generate_stencils.ps1` vector stencil baking. Procedural terrain berms (`MarsBermBuilder`) and terrain-following pipelines (`Rodwell_Transfer_Pipe`, `Sabatier_Pad_Cryo_Manifold`, `HVDC_500V_Trunk`) remain procedural in Godot so they hug HiRISE elevation natively; GLB flange stubs terminate at the **exact millimeter coordinates** of those live procedural connections!

---

# ASSET 1: `LAND-STARSHIP-01` — SpaceX Mars Cargo/Crew Starship Lander (`VEH-SS-04`)

## 1.1 Manifest, Mass Budget & Flight-Heritage Engineering Rationale

- **Spec Asset ID:** `LAND-STARSHIP-01`
- **Live `MANIFEST.csv` Reference:** **`VEH-SS-04`** (`docs/MANIFEST.csv` Row 87 — Ship 4, `2037-06-25` launch → `2037-12-17` Sol 1 arrival, `0.00 kg` Earth *cargo* cap because it is the spacecraft dry structure itself: **`~105–120 t` dry vehicle** delivering **`90,039.9 kg` useful Wave 2 crew + Block 2 fitout surface payload**!). Companion sintered landing pad: **`ISRU-PAD-01`** (Row 19, `0 kg` Earth mass, `~950 t` local microwave-sintered Arcadia basalt built in `2032–2033` by `CON-PRT-01` + `CON-SINT-01`).
- **Flight Heritage & Mars EDL Realism:**
  - **SpaceX Starship V3 Mars Lander Architecture:** Full-scale **`50.00 m` tall × `9.00 m` OD** cold-rolled **304L stainless-steel** monocoque pressure vessel with tangent-ogive nosecone (`1,000+ m³` pressurized/unpressurized forward payload volume). Stainless 304L retains high yield strength both at cryogenic `90 K` LOX/LCH₄ tank temperatures and under `~1,100 K` Martian aero-entry leeward radiative heating without heavy carbon-epoxy liners.
  - **180° Windward Hexagonal Black Ceramic TPS:** Protects the belly (`-Z`) and forward/aft flap windward surfaces during `7.5 km/s` interplanetary Mars aerocapture & hypersonic descent in Arcadia's `−3.93 km` MOLA atmosphere (`43%` denser column than datum!). Facing **`-Z` away from the outpost** puts the clean leeward brushed-stainless payload bay, crew viewports, boarding tower, and aft cryo QD umbilical panel directly facing `H1–H3` (`+Z`).
  - **6 Heavy Telescoping Mars Landing Legs + Wide Crush-Core Sand-Pads:** Unlike orbital booster catch pins, a Mars surface lander carries **6 deployed telescoping oleo/crush-core legs** at `60°` azimuth intervals (`14.62 m` outer pad stance) with articulated wide circular sand-pads (`Ø 1.92 m`) that keep ground bearing pressure low even on marginal sintered-basalt edges and leave clear **`2.40 m`-high walkable archways** under the aft skirt for EVA inspection of all 6 Raptor bells!
  - **3 Sea-Level + 3 Vacuum Raptor Engine Cluster:** Three inner gimbaled sea-level Raptors (`Ø 1.30 m` bells) execute the final propulsive flip-and-burn hover-slam onto the `r = 15.6 m` sintered pad, flanked by three large fixed regeneratively-cooled **RVac** bells (`Ø 2.30 m`) for trans-Mars injection and Mars ascent back to orbit using methalox synthesized at our pad-side Sabatier depot (`+100, +310`)!
  - **Mid-Body Clamshell Payload Bay + Overhead Gantry Winch + External Crew Elevator Truss:** Because Ship 4's crew/cargo decks sit `20–33 m` above the Martian surface, cargo pallets (`CON-PACK-04`, `HAB-B2-DECK`) lower directly via the leeward recessed payload bay doors (`y = 22.0–27.6 m`) and cantilevered overhead gantry winch boom, while Wave 2's 8 pioneers descend via the deployed leeward external crew elevator truss (`y = 0.0–20.4 m`) connecting the mid-hull EVA airlock (`y = 20.68 m`) to the sintered pad!

### Structural Mass Breakdown (`~112,000 kg` Dry Mars-Configured Starship V3 Lander — Reference Basis)
| Subsystem | Est. Dry Mass (kg) | Flight-Heritage Rationale |
|---|---:|---|
| 304L Cold-Rolled Stainless Main Tankage, Aft Skirt, Thrust Dome & Tangent-Ogive Nosecone (`Ø 9.0 × 50.0 m`) | `54,000` | Autogenously pressurized LOX (lower) + LCH₄ (upper) cryogenic monocoque rings (`1.8 m` stacked weld bands) + forward header tanks. |
| Windward `180°` Hexagonal Black Ceramic TPS Heatshield + Pin-Mounted Tile Blanket (`~710 m²`) | `13,500` | Silica-ceramic hexagonal tiles (`~18–20 kg/m²` incl. gap filler & pins) spanning nosecap, windward belly, and 4 flap windward faces. |
| `6×` Raptor Engines (`3×` Gimbaled Sea-Level + `3×` Fixed RVac Bells), TVC Actuators & Feed Plumbing | `11,400` | Heat-blued regeneratively-cooled Inconel bells (`~1.6 t` SL / `~2.2 t` RVac installed w/ thrust mounts & cryo downcomers). |
| `4×` Articulated Aerodynamic Flaps (`2×` Aft + `2×` Forward Canards) + Electric Actuator Hinge Pods | `10,800` | Brushless electric ball-screw flap drives powered by internal high-C battery packs; thermal gap seals at hinge pods. |
| `6×` Heavy Telescoping Mars Landing Legs, Aerodynamic Skirt Fairings, A-Frame Drag Braces & Crush-Core Footpads | `9,600` | Self-leveling honeycomb crush-core struts rated for `~220 t` landed wet/cargo mass in `0.38 g` (`~820 kN` static / `2.5 g` touchdown). |
| Mid-Body Clamshell Payload Doors, Cantilevered Gantry Winch Arm, External Crew Elevator Truss & Airlock | `7,200` | Enables autonomous crane offload of `90 t` Wave 2 cargo and zero-ladder EVA crew ingress/egress (`y = 20.68 m` → `0.00 m`). |
| Crew Deck Glazing, Aft Cryo QD Umbilical Panel, Avionics, Batteries, RCS Cold-Gas Thrusters & Obstruction Beacons | `5,500` | External aft LOX/LCH₄ QD port mates directly to Olympus Pad cryo manifold hoses (`r = 13.8 m`). |
| **Total Dry Vehicle (`VEH-SS-04` / `LAND-STARSHIP-01`)** | **`~112,000`** | Dry spacecraft structure (`0 kg` payload-manifest deduction per `MANIFEST.csv` Row 87). |

## 1.2 Exact Live Coordinates, Dimensions & Pad-Side Cryo Manifold Alignment

Synced millimeter-for-millimeter to `mars_surface_infra_builder.gd` L69, L130–136, L2745–2771, L2999–3290:

| Parameter | Exact Live Value | Codebase Source (`mars_surface_infra_builder.gd`) |
|---|---|---|
| **World Origin `(X, Y, Z)`** | **`(+180.0, pad_y + 0.14, +300.0)`** | L69, L135, L2763 (`y = 0.000 m` local rests flush atop `+0.14 m` sintered pad deck!) |
| **World Yaw (`rotation.y`)** | **`-2.6012 rad` (`-149.04°`)** | L2754–2760 (`local +Z` leeward face aims straight toward Outpost `(0, 0)`!) |
| **Overall Height (`Y`)** | **`50.00 m`** (`50.44 m` incl. nose beacon) | L3074–3099, L3278–3279 (aft skirt lip `y = 2.40 m`, ogive start `y = 33.50 m`, nosecap `50.00 m`) |
| **Hull Cylinder Diameter** | **`9.00 m`** (`r = 4.50 m`) | L3075, L3078–3085 (weld bands at `y = 2.52, 11.4, 20.6, 28.4, 33.5 m`) |
| **Tangent-Ogive Nosecone** | `y ∈ [33.50, 49.15 m]`, `ρ = 33.80 m` + cap `49.15..50.00 m` | L3086–3099 (`r(y) = max(0.55, sqrt(33.8² - (y-33.5)²) - 29.3)`) |
| **Windward TPS Arc (`-Z`)** | `180°` wrap (`angle ∈ [178.3°..361.7°]`), `+0.048 m` proud | L3119–3146 (clean beveled closure edge seals TPS to 304L hull) |
| **6 Landing Legs Stance** | `60°` spacing (`30°, 90°, 150°, 210°, 270°, 330°`), foot centers **`r = 6.35 m`**, pad **`Ø 1.92 m`** → **`14.62 m` outer OD** | L3152–3179 (`p_top` `r=4.55, y=4.75`; `p_foot` `r=6.35, y=0.00..0.24`; clear walkable skirt bays at `0°` / `+Z`!) |
| **6 Raptor Engines** | `3×` SL (`r_ring = 1.08 m`, exit `Ø 1.30 m`, `y_lip = 2.15 m`, `h = 1.55 m`)<br>`3×` RVac (`r_ring = 2.74 m`, exit `Ø 2.30 m`, `y_lip = 1.65 m`, `h = 2.25 m`) | L3195–3208 (hollow double-walled Rao parabolic bells, open underneath for EVA inspection!) |
| **4 Aerodynamic Flaps** | Aft (`±X`): `y = 3.20..14.80 m`, span **`x = ±8.65 m`** (`17.30 m` total), `z_cant = +1.05 m`<br>Fwd (`±X`): `y = 37.40..44.60 m`, span **`x = ±6.55 m`** (`13.10 m` total), `z_cant = +0.78 m` | L3209–3224, L3493–3555 (leeward stainless `+Z`, windward + leading edge black hex TPS) |
| **Crew Viewports** | `3` recessed bays @ `y = 32.95 m` (`±0.34 rad, 0 rad`, `1.26 × 1.55 m` each) | L3226–3234 |
| **Payload Bay + Winch Arm** | Recessed bi-fold doors `y = 22.0..27.6 m`, `w = 3.20 m` (`z = +4.50 m`); overhead gantry winch boom `y = 27.95 m` extending to `z = +7.00 m`; parked spreader bar `y = 1.85 m` | L3236–3250 |
| **External Crew Elevator Truss** | Right-leeward flank `x = +1.48 m, z = +5.12 m`, `y = 0.00..20.40 m`; mid-hull crew airlock deck `y = 19.65 m`, hatch `y = 20.68 m`; boarding basket parked `y = 0.42..1.52 m` | L3251–3275 |
| **Aft Cryo QD Umbilical Panel** | **Exact Mate Point:** `x = +1.15 m` (`LOX @ +0.894 m`, `LCH₄ @ +1.406 m`), **`y = 4.45 m`**, **`z = +4.46 m`** | L3024–3032 (twin flexible cryo hoses from `OlympusPad` manifold skid `r = 13.8 m` terminate right here!) |

## 1.3 Target Stage 3 Blender 5.3.1 Budgets & Articulated Godot Node Hierarchy

- **Triangle Budget:** **`≤ 48,000 tris`** (`144 Hz @ 1440p` safe — single instance in world; allocate ~10k hull/ogive/weld-rings/TPS shell, ~9.5k 6× hollow Rao Raptor bells + thrust dome plumbing, ~9k 6× telescoping landing legs + A-frames + crush-core pads, ~5.5k 4× flaps + hinge pods, ~8.5k payload doors + winch davit + elevator lattice truss + boarding basket, ~5.5k viewports + aft QD panel + RCS pods + vents/antennas).
- **Material Budget:** **`≤ 8` PBR Materials** (`Mat_304L_Stainless_4K`, `Mat_HexTPS_Ceramic_4K`, `Mat_Raptor_Inconel_2K`, `Mat_Gunmetal_Hardware_2K`, `Mat_SafetyOchre_2K`, `Mat_Gold_Viewport_Glass`, `Mat_Cryo_MLI_2K`, `Mat_Aviation_Emissive`).
- **Shadow & GI Rules:** `cast_shadow = ON` on hull, TPS, legs, flaps, Raptors, and truss frame; `cast_shadow = OFF` on hoist cables, small handrails, viewports, and beacons (`GI_MODE_DISABLED` on emissive strobes). Preserve live Layer-1 collision contract (main hull cylinder collider starting above **`y = 2.65 m`** + individual leg/pad colliders so EVA players walk right under the aft skirt!).

```text
LAND_STARSHIP_01_Root                 (Origin 0, 0, 0 flush on Olympus Pad deck; +Z Leeward toward Habs, -Z Windward TPS)
├── Hull_304L_Static                  (50 m brushed 304L hull + ogive, circumferential weld seams, recessed viewports, inner skirt dome)
├── TPS_HeatShield_Static             (180° windward black hex ceramic TPS shell + beveled closure edges + reentry soot gradient)
├── Aft_Cryo_QD_Panel                 (Fixed @ +1.15, 4.45, +4.46 — twin LOX/LCH4 recessed QD ports, purge vents, blast cover door!)
├── Raptor_Engine_Cluster             (3x inner SL bells @ y_lip=2.15 + 3x outer RVac bells @ y_lip=1.65 + TVC gimbals & manifolds)
├── LandingLegs_Group                 (6x deployed telescoping oleo struts @ 30°..330°, A-frame braces, crush-core collars, Ø 1.92 m pads)
├── AeroFlap_Aft_Port / Stbd          (Pivot: ±4.48, 9.00, +0.05 — rotates Y/local hinge: 0° landed cant .. 65° atmospheric belly-flop!)
├── AeroFlap_Fwd_Port / Stbd          (Pivot: ±r_ogive, 41.00, +0.04 — mirror canard flaps w/ hinge fairings)
├── PayloadDoor_Port                  (Pivot: -1.60, 24.80, +4.48 — swings open Y: 0° closed .. -105° open for crane offload!)
├── PayloadDoor_Stbd                  (Pivot: +1.60, 24.80, +4.48 — swings open Y: 0° closed .. +105° open)
├── WinchDavit_Arm                    (Pivot: 0.00, 27.95, +4.48 — extends/retracts gantry boom; child HoistCable_Scalable + CargoSpreader)
├── CrewElevator_Tower                (Fixed @ +1.48, 0.00, +5.12 — 20.4 m open lattice boarding mast + mid-hull airlock deck @ y=19.65)
│   └── CrewElevator_Platform         (Translates Y: 0.42 m pad boarding <-> 19.65 m crew airlock deck! Safety-ochre basket w/ gates)
└── AviationBeacons_Group             (Toggleable red nose obstruction strobe @ y=50.32 + airlock EVA marker @ y=21.82)
```

## 1.4 Visual-Style Anchors & Weathering Spec
- **Leeward 304L Stainless Hull:** Cold-rolled `#CED3DA` steel (`metallic = 0.89, roughness = 0.24`) with subtle 1.8 m ring-weld discoloration bands, faint vertical brushed rolling texture, light straw/amber plasma scorch bleeding `0.4–0.9 m` around the windward TPS border and forward flap hinge seals, and **fine Arcadia basalt dust (`#7D4B34`)** settled over the lower `3.5 m` aft skirt and all 6 landing leg crush-core footpads.
- **Windward Hexagonal Ceramic TPS:** Matte dark charcoal `#181A1F` hex tiles with recessed `#0A0B0E` grout, subtle per-tile matte sheen variance, `2–3` visibly newer spare tiles on the mid-belly, and fine wind-scoured reddish dust packed into lower windward tile joints.
- **Raptor Bells & Skirt Cavity:** Heat-blued dark Inconel (`#3C3F4D`) with longitudinal regenerative cooling micro-channels, carbonized methalox soot inside lower exit lips, and bright stainless/titanium braided cryo flex lines around the thrust structure.
- **Stencils (Crisp Vector Baking):** Clean matte dark-charcoal markings on the leeward upper barrel (`y = 29.5 m`): **`SPACEX // SHIP 04`** · **`ARCADIA PLANITIA CARGO/CREW`**; muted safety-ochre `#BD7D26` hazard trim & markings **`CRYOGENIC QD — LOX / LCH4`** on the aft umbilical panel (`y = 4.45 m`) and **`CREW ELEVATOR · MAX 4 SUITED`** on the boarding basket.

## 1.5 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi SpaceX Starship V3 Mars cargo and crew lander aerospace engineering turnaround sheet ("LAND-STARSHIP-01 / SHIP 04"), four clean technical views arranged neatly on a flat neutral mid-grey studio background (#808080): (1) Far-Left: exact orthographic Leeward Front view (+Z side, 50 m tall x 9.0 m diameter cylinder with smooth tangent-ogive nosecone) in cold-rolled brushed 304L stainless steel showing subtle horizontal ring-weld bands, 3 recessed gold-UV panoramic crew deck viewports at 33 m height, recessed mid-body clamshell payload bay doors at 22-27.6 m with cantilevered overhead gantry winch boom and twin hoist cables down to a safety-ochre cargo spreader bar, deployed right-side 20.4 m external open-lattice crew elevator boarding tower with safety-ochre boarding basket parked at base, aft cryo quick-disconnect umbilical panel at 4.45 m, 6 deployed heavy telescoping Mars landing legs with A-frame braces and wide circular crush-core sand-pads, and 3 sea-level + 3 large Raptor Vacuum bells visible beneath the 2.4 m aft skirt; (2) Mid-Left: exact orthographic Left Side profile view showing the sharp 50/50 split between leeward brushed 304L stainless steel and windward black hexagonal ceramic TPS heatshield tiles, cantilevered aft and forward aerodynamic flaps with aero hinge pods, and leg stance; (3) Mid-Right: exact orthographic Windward Rear view (-Z side) wrapped completely in interlocking matte-black hexagonal ceramic TPS tiles with subtle tile-to-tile variation and plasma reentry scorch patina along flap leading edges; (4) Far-Right: 3/4 hero perspective view from low EVA eye-level showing towering 50 m spacecraft proportions, under-skirt Raptor Inconel nozzles, external boarding elevator, and Mars basalt dust weathering across footpads and lower skirt. STRICTLY authentic SpaceX aerospace flight hardware — NO sci-fi glowing thrusters, NO fantasy chrome, NO cartoon colors. Materials: brushed 304L stainless steel (#CED3DA), matte black hex ceramic TPS (#181A1F), heat-blued dark Inconel Raptor nozzles (#3C3F4D), gunmetal hardware (#32363C), muted safety-ochre (#BD7D26) elevator basket and crush-core leg collars, subtle Arcadia reddish-brown Mars dust on footpads. Crisp dark stenciling "SPACEX // SHIP 04". Clean studio aerospace technical illustration lighting, consistent accurate proportions across all four views.`

---

# ASSET 2: `PWR-FSP-01` — NASA 40 kWe Fission Surface Power Reactor Unit + `500 V DC` PMAD Skid

## 2.1 Manifest, Mass Budget & Flight-Heritage Engineering Rationale

- **Spec Asset ID:** `PWR-FSP-01` *(companion rectifier skid `PWR-PMAD-01`)*
- **Live `MANIFEST.csv` References:**
  - **`PWR-FSP-01`** (Row 2, Ship 1 `2031-10-22` arrival): `qty = 2` (`FSP-1` & `FSP-2`), **`7,200.0 kg/unit`** (`14,400.0 kg` total) — Reactor core, shadow shield, Stirling conversion mast, `7.5 m` Z-93 umbrella radiator (`180 kg/kWe` fitted inside NASA BVAD Table 3-16 `54–260 kg/kWe` pit/berm-shielded class).
  - **`PWR-PMAD-01`** (Row 3, Ship 1): `qty = 2`, **`550.0 kg/unit`** (`1,100.0 kg` total) — Paschen-safe `500 V DC` PMAD transformer/rectifier skid (`NASA-SP-6107` p. 200).
  - **`PWR-FSP-02`** (Row 23, Ship 2 `2033-10-24` arrival): `qty = 1` (`FSP-3`), **`7,750.0 kg`** combined (`7,200 kg` reactor + `550 kg` PMAD) completing the `120 kWe` N+1 Act I nuclear grid (`80 kWe` continuous N+1 firm).
  - **`FUT-FSP-02`** (Row 147, Ship 5 `2040-05-22`): `2 × 7,750 kg` (`FSP-4/5` at `(-147, +30 / -50)`) — **reuses the exact same Stage 3 GLB instances for Act II 200 kWe scaling!**
  - **Companion ISRU Berm (`ISRU-BERM-01`, Row 20):** `0 kg` Earth mass (`~180 t` compacted local basalt regolith per berm, `2.68 m` crest height). Rendered procedurally by `MarsBermBuilder.build_fsp_reactor_berms` using `mars_berm.gdshader` so it blends seamlessly into HiRISE terrain; the Stage 3 GLBs represent strictly the **Earth-launched reactor + PMAD hardware** seated inside/beside the berm!
- **Flight Heritage & Real Mars Physics Rationale (`NASA 2024 ACR24`, `DRA 5.0`, `BVAD Table 3-16`):**
  - **Why Bermed/Pit-Emplaced `40 kWe` Fission Wins at `43.82° N`:** Solar flux collapses `95–99%` during global dust storms (`τ = 4–6`), and `43.82° N` sits `14°` poleward of DRA 5.0's `30° N` solar boundary. Burying the low-temperature HALEU UO₂–NaK stainless-steel reactor vessel (`~900–1,050 K`, CO₂-compatible per `Drake 2010` p. 21) inside a `2.5 m` pit ringed by a `2.68 m` compacted basalt berm (`375 g/cm²` column mass) slashes 3-reactor radiation dose at `H1` (`106.2 m` away) to **`3.58 mSv/yr`** (`7.2%` of DRA 5.0's `50 mSv/yr` limit — **`14×` safety margin!**) while cutting `500 V DC` trunk cable mass by `85%` vs. a `1 km` unbermed cart!
  - **Redundant Free-Piston Stirling Power Convertors (FPSE):** Four balanced opposing linear-alternator Stirling convertors (`~10 kWe` each, `~25%` net efficiency → `~160 kWth` thermal power) reject zero unbalanced vibration into the mast and operate maintenance-free for `>10 years`.
  - **Real Multi-Panel Radial Heat-Pipe Z-93 Radiator Umbrella (`Ø 7.50 m`):** Rejects `~120 kWth` of waste heat at `T_rad ≈ 450–470 K` (`λ_peak ≈ 6.3 µm` mid-IR — **ZERO visible nuclear glow!**). Instead of a flimsy flat sheet disk, the umbrella consists of **`16` structural trapezoidal titanium–CFRP heat-pipe wing panels** with ribbed radiator channels, dark CFRP radial edge spars, underside scissor/diagonal deployment struts, and a central liquid-metal manifold hub!
  - **Lower Gold-Kapton MLI Dust & Thermal Baffle:** Wraps the lower reactor vessel head & biological shield transition (`y = 0.70..1.95 m`) with a conical quilted gold-Kapton skirt shielding instrumentation harnesses, control-drum actuators, and lower Stirling electronics from abrasive electrostatic Arcadia basalt dust and warm pit back-radiation.
  - **Paschen-Safe `1 bar N₂` Sealed `500 V DC` PMAD Skid:** Because Mars's `8.75 mbar` CO₂ sits right near the Paschen electrical arc-breakdown minimum (`~300–500 V`), the exterior rectifier & HVDC transformer skid uses a hermetically pressurized **`1 bar` dry N₂** NEMA-style aerospace cabinet with bolted pressure seals, external matte-white Z-93 passive convection/radiation cooling fins, and twin pressurized HVDC breaker canisters with dome sight-gauges!

### Mass Breakdown (`7,200 kg` `PWR-FSP-01` + `550 kg` `PWR-PMAD-01` = `7,750 kg` Exact `MANIFEST.csv` Match!)
| Subsystem | SKU | Mass (kg) | Engineering Rationale |
|---|---|---:|---|
| Stainless 316L HALEU UO₂–NaK Reactor Pressure Vessel, Control Drums & Pit Liner Interface Collar | `PWR-FSP-01` | `2,450` | Low-temp stainless vessel compatible with Martian CO₂; seats cleanly inside `r = 1.66 m` pit liner. |
| Upper Tungsten / Boron-Carbide (`W / B₄C`) Biological Shadow Shield Flange & Gold-Kapton MLI Thermal/Dust Baffle | `PWR-FSP-01` | `1,650` | Blocks upward gamma/neutron skyshine and protects instrumentation & Stirling cold-end seals from regolith dust. |
| `4.5 m` Titanium Power-Conversion Mast + `4×` Opposing Free-Piston Stirling Convertor Pods + Twin Coolant Risers + `4×` Berm Guy-Struts | `PWR-FSP-01` | `1,520` | Dual-redundant `4 × 10 kWe` balanced FPSE alternators; guy-struts transfer Martian wind loads into berm crest pads. |
| Deployable `Ø 7.50 m` `16`-Panel Radial Heat-Pipe Thermal Radiator Umbrella (Z-93 coated Ti/CFRP fins, manifold hub, deployment struts) | `PWR-FSP-01` | `1,580` | `~42 m²` planform / `~70 m²` 2-sided area rejecting `~120 kWth` at `460 K` (`~37 kg/m²` aerospace heat-pipe wing class). |
| **`PWR-FSP-01` Reactor Subtotal** | — | **`7,200`** | Exact `MANIFEST.csv` Row 2 match (`180 kg/kWe`)! |
| Hermetically Pressurized `1 bar N₂` `500 V DC` Transformer/Rectifier Cabinet, Z-93 Heat-Sink Fins, HVDC Bushings, Breakers & Ground Plinth | `PWR-PMAD-01` | `550` | Rectifies 4-channel AC Stirling output to Paschen-safe `500 V DC` trunk (`SP-6107` p. 200); exact `MANIFEST.csv` Row 3 match! |
| **Combined Single FSP Site Total** | `PWR-FSP-02` | **`7,750`** | Exact `MANIFEST.csv` Row 23 (`FSP-3`) & Row 147 (`FSP-4/5`) match! |

## 2.2 Exact Live Coordinates, Berm-Clearance Geometry & Terrain Split

Synced strictly to `mars_surface_infra_builder.gd` L39–47, L212–326 and `mars_berm_builder.gd` L149–188:

| Parameter | Exact Live Value | Codebase Reference & Zero-Clip Proof |
|---|---|---|
| **3 Live Reactor World Centers (`FSP-1/2/3`)** | `(-147.0, gy, -30.0)` · `(-147.0, gy, -10.0)` · `(-147.0, gy, +10.0)` | `mars_surface_infra_builder.gd` L39–47 (`FSP-4/5` Act II reserved at `(-147, +30 / -50)`) |
| **Berm Inner Pit Clearance** | Pit liner collar **`r_outer = 1.62 m`** (`Ø 3.24 m`, `y = -0.35..+0.26 m`) | `mars_berm_builder.gd` L150: inner berm toe starts at **`r = 1.66 m`** (`40 mm` guaranteed gap!) |
| **Reactor Vessel & Shield Collar** | Vessel `Ø 1.56 m` (`y = 0.05..1.40 m`); bolted W/B₄C shield collar `Ø 1.92 m` (`y = 1.48 m`); gold-Kapton MLI dust/thermal baffle skirt (`y = 0.70..1.95 m`, flaring `Ø 1.60 → 2.10 m`) | `mars_surface_infra_builder.gd` L221–231 (stays strictly inside `r < 1.60 m` inner pit!) |
| **Stirling Mast & 4 FPSE Pods** | Mast `y = 1.65..6.20 m` (`Ø 1.00 → 0.84 m`); `4×` opposing FPSE pods at **`y = 3.10 m`** (`45°, 135°, 225°, 315°`, extending to `r = 1.15 m`); twin coolant risers at `z = ±0.56 m` | L232–254 |
| **4 Berm Crest Guy-Struts** | Anchor on mast `r = 0.46 m, y = 5.25 m` → concrete/titanium pads at **`r = 3.35 m, y = 2.55 m`** (`45°/135°/225°/315°`) | `mars_berm_builder.gd` L151: broad flat berm crest `r = 2.94..3.70 m` at **`h = 2.64..2.68 m`** — pads embed cleanly into crest! |
| **`7.50 m` Radiator Umbrella** | Hub `y = 6.18 m` (`r_in = 0.68 m`) → `16` radial heat-pipe wing panels flaring at **`15°` upward cant** to **`r_out = 3.75 m`** (`Ø 7.50 m`, rim `y = 7.08 m`, apex beacon `y = 6.95 m`); `8` underside bracing struts from `y = 4.95 m` | L263–288 (`cone_rise = (3.75 - 0.68) * tan(15°) = 0.823 m`) |
| **PMAD Skid World Position (`PWR-PMAD-01`)** | Local offset `(+6.80, pmad_ly, +1.60)` → world **`(-140.2, gy, -28.4 / -8.4 / +11.6)`** *(manifest nominal `x = -141`; berm outer scree tucked to `r = 5.40 m` on East-SE side → `1.4 m` clear!)* | L292–311 (`2.40 × 1.65 m` plinth embedded `-0.55 m` deep; `2.20 × 1.32 × 1.42 m` cabinet; East HVDC bushings @ `local x = +1.18 m` facing `-139.0` collector bus!) |

> **Terrain-Ground Split Rule:** Export **`pwr_fsp_01_reactor.glb`** and **`pwr_pmad_01.glb`** as **two paired modular GLBs** sharing the exact same 7-material library so Godot snaps each PMAD skid to `height_fn(p.x + 6.8, p.y + 1.6)` independently across HiRISE terrain without tilting or floating the reactor mast!

## 2.3 Target Stage 3 Blender 5.3.1 Budgets & Articulated Godot Node Hierarchy

- **Triangle Budget:** **`≤ 28,000 tris`** (`pwr_fsp_01_reactor.glb`: ~3.5k pit collar + vessel + bolted shield + gold MLI baffle, ~7.5k titanium mast + 4 detailed FPSE Stirling convertor pods + coolant risers + bellows + 4 guy-struts/crest pads, ~17k 16-panel ribbed radial heat-pipe umbrella + CFRP spars + underside deployment struts + manifold hub) + **`≤ 7,500 tris`** (`pwr_pmad_01.glb`: plinth, pressurized NEMA cabinet w/ bolted hatch seam, 8× Z-93 cooling fins, 2× `1 bar N₂` Paschen breaker canisters w/ gauges, ceramic HVDC bushings, status LEDs) = **`≤ 35,500 tris` per site** (`~106.5k tris` across all 3 live FSP units!).
- **Material Budget:** **`≤ 7` Shared PBR Materials** (`Mat_Z93_Radiator_4K`, `Mat_Titanium_Mast_2K`, `Mat_Quilted_Gold_MLI_2K`, `Mat_Gunmetal_Shield_2K`, `Mat_CFRP_Spars_2K`, `Mat_SafetyOchre_Hazard_2K`, `Mat_Telemetry_LED`).
- **Shadow & GI Rules:** `cast_shadow = ON` on reactor vessel, mast, FPSE pods, radiator petals, and PMAD cabinet; `cast_shadow = OFF` on flange bolts, thin guy-strut turnbuckles, cooling fins, bushings, and status LEDs (`GI_MODE_DISABLED` on emissive lamps).

```text
PWR_FSP_01_Reactor_Root               (Origin 0, 0, 0 — pit floor center at gy; seated inside MarsBermBuilder berm!)
├── ReactorVessel_PitAssembly         (Pit liner collar r=1.62, 316L vessel head, bolted W/B4C shield flange, 12x bolt bosses)
├── GoldMLI_DustThermal_Baffle        (Quilted gold-Kapton conical thermal/dust baffle skirt @ y=0.70..1.95 shielding lower electronics)
├── Stirling_Conversion_Mast          (Tapered Ti mast y=1.65..6.20, 4x stiffener rings, twin coolant risers, 4x berm guy-struts + crest pads)
│   ├── FPSE_Convertor_01..04         (4x opposing horizontal Free-Piston Stirling alternator pods @ y=3.10 w/ heat-exchanger cuffs)
│   └── HazardPlacards_Mast           (Crisp trefoil ionizing-radiation & unit-ID stencils on lower collar)
├── RadiatorUmbrella_Hub              (Pivot: 0.00, 6.18, 0.00 — central Ti coolant manifold + Z-93 apex cap)
│   ├── RadiatorPetal_01..16          (16x articulated trapezoidal Z-93 heat-pipe wing panels w/ CFRP edge spars & underside deployment struts;
│   │                                  rotates local tangent axis: -75° stowed vertical for Starship delivery <-> 0° deployed +15° umbrella!)
│   └── StatusBeacon_Top              (Pivot: 0.00, 6.95, 0.00 — toggleable warm amber aviation/active status strobe; ZERO sci-fi core glow!)

PWR_PMAD_01_Skid_Root                 (Origin 0, 0, 0 — independently grounded @ local +6.80, pmad_ly, +1.60!)
├── GroundPlinth_Skirt                (Dark steel leveling plinth extending y = -0.55..+0.10 m for zero HiRISE float)
├── Pressurized_N2_Cabinet            (2.20x1.32x1.42 m 1-bar N2 sealed NEMA aerospace rectifier housing w/ bolted gasket hatch & Z-93 fins)
├── Paschen_BreakerCanisters_01..02   (Twin vertical stainless 1-bar N2 arc-sealed HVDC breaker pods w/ dome pressure sight-gauges)
├── HVDC_Bushings_East                (East-face +X 500V DC copper/ceramic output bushings & West berm conduit entry gland)
└── PMAD_StatusPanel                  (Toggleable green ONLINE / amber FAULT SCADA indicator LEDs)
```

## 2.4 Visual-Style Anchors & Weathering Spec
- **16-Panel Radial Heat-Pipe Umbrella:** Matte weathered **Z-93 white** (`#DFDDD7`, `roughness = 0.72`) with finely baked longitudinal heat-pipe micro-ribs, dark matte **CFRP** (`#24272B`) radial edge truss spars, and bead-blasted **anodized titanium** (`#A0A6AC`) underside deployment struts. Stays completely frost-free and shows ZERO fake visible nuclear glow!
- **Lower Reactor Baffle:** Rich **quilted gold Kapton MLI** (`#C49434`, `metallic = 0.86, roughness = 0.30`) cinched with dark titanium retention bands and dusted subtly along its bottom lip where wind funnels into the berm pit.
- **Mast, Vessel & PMAD Cabinet:** Bead-blasted dark titanium/gunmetal (`#32363C`) shield flanges and plinths contrasted against brushed anodized titanium/aluminum (`#A0A6AC`) mast barrel and NEMA cabinet panels, matte-white Z-93 heat-sink fins on PMAD sides, and subtle copper/ceramic insulators on the `500 V DC` bushings.
- **Hazard Placards & Stencils:** Crisp muted **safety-ochre `#BD7D26`** + charcoal trefoil radiation hazard placards (`CAUTION — RADIATION · 40 kWe FSP · STAY OUTSIDE BERM`) on the lower mast and PMAD door, plus **`500V DC PASCHEN-SAFE · 1 BAR N2 SEALED · FSP PMAD`** on the rectifier cabinet.

## 2.5 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA 2024 40 kWe Fission Surface Power (FSP) nuclear reactor unit and companion 500V DC PMAD rectifier skid aerospace engineering turnaround sheet ("PWR-FSP-01 + PWR-PMAD-01"), four clean views arranged neatly on a flat neutral mid-grey studio background (#808080): (1) Top-Left: exact orthographic Front view of the 7.1 m tall reactor unit showing the recessed lower stainless steel reactor pressure vessel and heavy bolted dark titanium tungsten/B4C biological shield flange, a prominent conical quilted gold-Kapton MLI thermal and dust baffle skirt wrapping the lower electronics transition, a 4.5 m tall vertical anodized titanium power-conversion mast with 4 opposing horizontal stainless Free-Piston Stirling Engine (FPSE) alternator pods at mid-mast, twin vertical coolant riser pipes, 4 diagonal guy-struts extending down to berm-crest anchor pads, and a commanding 7.5 m diameter upward-canting (15 deg) deployable thermal radiator umbrella built from 16 distinct ribbed trapezoidal matte-white Z-93 heat-pipe wing panels framed by dark carbon-fiber radial edge truss ribs and underside diagonal deployment braces (NOT a flat flimsy disk!); (2) Top-Right: exact orthographic Top-Down Plan view showing the 16-petal radial white Z-93 heat-pipe umbrella geometry, dark CFRP radial truss spars, central titanium manifold hub, and 4 diagonal guy-struts; (3) Bottom-Left: close-up orthographic Front and Side views of the companion 2.2 m wide Paschen-safe 500V DC PMAD transformer/rectifier skid — a hermetically sealed 1-bar N2 pressurized aerospace NEMA aluminum cabinet with bolted gasket hatch, vertical matte-white Z-93 cooling fins, two cylindrical stainless pressurized breaker canisters with pressure sight-gauges, copper/ceramic HVDC output bushings, and status LEDs; (4) Bottom-Right: 3/4 hero perspective view of the reactor unit (shown cleanly without terrain berm, revealing full lower vessel and guy-strut feet) next to its PMAD skid. STRICTLY authentic NASA Kilopower/FSP hardware — ZERO glowing green or blue sci-fi nuclear light, ZERO cooling towers, ZERO chrome. Materials: matte-white Z-93 ribbed radiator panels (#DFDDD7), quilted gold Kapton MLI baffle (#C49434), bead-blasted anodized titanium (#A0A6AC), dark gunmetal shield collars (#32363C), dark CFRP spars (#24272B), crisp safety-ochre (#BD7D26) radiation trefoil hazard placards and "500V DC PASCHEN-SAFE · 1 BAR N2" stencils, light reddish-brown Mars dust on lower baseplates. Crisp technical aerospace illustration lighting, consistent accurate proportions across all four views.`

---

# ASSET 3: `ISRU-SAB-01` + `ISRU-LOX-01` (+ `ISRU-CH4-01` & `26 m²` Process Radiator) — Pad-Side Sabatier Methalox Propellant Plant & Cryogenic Tank Farm

## 3.1 Manifest, Mass Budget & Flight-Heritage Engineering Rationale

- **Spec Asset ID:** `ISRU-SAB-01` + `ISRU-LOX-01` *(complete Pad-Side Methalox Propellant Depot core including companion `ISRU-CH4-01` & `ISRU-DEP-01` `26 m²` process radiator!)*
- **Live `MANIFEST.csv` References (All Ship 2 `2033-10-24` Arrival):**
  - **`ISRU-SAB-01`** (Row 24): **`2,200.0 kg`** — Kleinhenz (2017) / NASA BVAD Rev2 Table 4-85 (`p. 181`, `measured`) Sabatier Reactor, SOEC CO₂ Electrolyzer, H₂O Electrolyzer, CO₂ Cryo-Freezer & Buffer-Gas Processing Skid (`24.6 t/yr O₂`, `7.0 t/yr CH₄`, `3.1 t/yr H₂O`).
  - **`ISRU-LOX-01`** (Row 25): **`2 × 1,700.0 kg = 3,400.0 kg`** — Dual `2.60 m`-diameter spherical quilted gold-Kapton MLI cryogenic LOX tanks (`~10.5 t` LOX capacity each = `21 t` total LOX) on low-conductance quad-strut CFRP/titanium thermal-break legs (`fitted` from BVAD Table 4-4 cryo tankage ratio).
  - **`ISRU-CH4-01`** (Row 26): **`2,800.0 kg`** — `2.60 m` dia × `4.40 m` cylindrical silver-MLI cryogenic LCH₄ tank (`~7.0 t` LCH₄ capacity matching 3.5:1 methalox O/F ratio, `DRA 5.0` p. 17) on twin cryo saddles.
  - **`ISRU-DEP-01`** (Row 29): **`2,030.0 kg`** total — includes **`380 kg` `26 m²` (`8.5 × 3.0 m`) dual-sided vertical matte-white Z-93 Sabatier/SOEC exothermic process rejection radiator wing** (`+ 678 kg` `80 m` vacuum-jacketed cryo pad manifold & valve skid + `972 kg` `352 m` buried `70 mm²` `500 V DC` depot feeder).
  - *(Co-located depot yard neighbors documented for exact spatial clearance: `ISRU-ZBO-01` Row 28 `1,100 kg` `3.6 kWe` pulse-tube cryocooler skid & `4.2 × 2.0 m` wing; `ISRU-BUF-01` Row 27 `2×550 kg` N₂/Ar COPV cylinders; `ISRU-SWP-01` Row 85 `260 kg` mobile COPV swap cradle; `WTR-MROD-01` Row 30 `1,200 kg` Pad-Side Micro-Rodwell at `(+90, +316)`; and `ISRU-BERM-01` Row 20 `3.0 m` East compacted basalt blast berm built procedurally in Godot.)*
- **Flight Heritage & First-Principles Mars Chemical Engineering (`UTILITY_LAYOUT_SANITY_PASS_PROPOSAL.md` §2 Showstoppers #1 & #2):**
  - **Option A4 Explosive Blast Standoff (`(+100.0, +310.0)`):** Storing `28,000 kg` of liquid methalox (`20%` TNT equivalence = `5,600 kg` TNT per NASA-STD-8719.12) requires **`282 m` Inhabited Building Distance (IBD)**. Relocating the depot to `(+100, +310)` achieves **`280.8 m` standoff from `H6`** (`309.8 m` from `H3`, `335.4 m` from `H1`) while placing it just **`80.6 m` West of Olympus Pad** behind a `3.0 m` East basalt plume berm — linked directly via the `~80 m` vacuum-jacketed nested U-loop cryo manifold!
  - **Aerospace Open-Frame Titanium Process Skid — ZERO Earth Refinery Bloat!** Real NASA Mars ISRU plants (`Kleinhenz 2017`) fit inside a tight **`4.60 × 2.90 × 2.75 m` (`2,200 kg`)** mass-optimized open tubular titanium frame packed densely with flight-grade stainless pressure vessels, catalytic Sabatier reactor column (`CO₂ + 4 H₂ → CH₄ + 2 H₂O`, `ΔH = -165 kJ/mol`), insulated SOEC solid-oxide CO₂ electrolyzer (generating the extra `10.6 t/yr` O₂ needed to reach 3.5:1 methalox O/F), atmospheric CO₂ cryo-freezer with multi-stage dust-filter louver bank, scroll compressor, braided stainless flex hoses, and analog Bourdon gauges — **NO concrete foundations, NO catwalks, NO Earth oil-refinery distillation towers!**
  - **Cryogenic Zero-Boil-Off (ZBO) Tank Design:** Twin **`2.60 m` spherical gold-Kapton MLI LOX tanks** (`90 K`) and the companion **`2.60 × 4.40 m` cylindrical silver-MLI LCH₄ tank** (`111 K`) sit elevated on **low-conductance splayed CFRP/titanium thermal-break struts** (`G10/Ti` isolator collars cut conductive heat leak from the Martian soil by `>80%`!), wrapped in multi-layer stitched MLI blankets and matte-white Z-93 equatorial sun-shield collars!
  - **`26 m²` Dual-Sided Vertical Exothermic Process Radiator (`8.50 × 3.00 m`):** Rejects `~28 kWth` of high-temperature (`350 K`) Sabatier + SOEC condenser waste heat (`1,090.5 W/m²` two-sided flux per BVAD Table 3-19). Oriented strictly **North–South (edge-on to noon `-Z` sun!)** and elevated `0.85 m` off the basalt floor to minimize solar heating and blowing dust fouling!

### Mass Breakdown (`8,780 kg` Core Depot Hardware — Exact `MANIFEST.csv` Rows 24, 25, 26 & 29 Match!)
| Subsystem | SKU | Mass (kg) | Engineering Rationale |
|---|---|---:|---|
| Open-frame Ti-6Al-4V space skid, catalytic Sabatier reactor column, SOEC CO₂ + H₂O electrolyzer vessel, CO₂ cryo-freezer + dust-filter louver bank, scroll compressor, braided SS manifolds, SCADA box & `3.8 m` CO vent stack | `ISRU-SAB-01` | `2,200` | Exact Kleinhenz 2017 / BVAD Table 4-85 (`p. 181`) measured `2.2 t` propellant plant baseline! |
| `2 ×` `2.60 m` Spherical Al-Li/Composite Cryo LOX Vessels (`10.5 t` cap ea.), 40-layer quilted gold-Kapton MLI + Z-93 equatorial girth ring, `4×` CFRP/Ti thermal-break legs, polar fill/vent valve domes | `ISRU-LOX-01` | `3,400` (`2 × 1,700`) | Exact `MANIFEST.csv` Row 25 match (`21 t` total LOX reserve). |
| `1 ×` `2.60 × 4.40 m` Cylindrical Al-Li Cryo LCH₄ Vessel (`7.0 t` cap), quilted silver-Mylar MLI, twin Z-93 thermal saddle bands, dual low-conductance cryo cradles & overhead pressure-relief tree | `ISRU-CH4-01` | `2,800` | Exact `MANIFEST.csv` Row 26 match (`7 t` LCH₄ reserve at 3.5:1 O/F ratio). |
| `26 m²` (`8.50 × 3.00 m`) Dual-Sided Vertical Z-93 Exothermic Process Rejection Radiator Wing (`4` heat-pipe cassettes, Ti collector headers, `5×` grounded stanchions, twin stainless headers) | `ISRU-DEP-01` *(radiator share)* | `380` | Exact `UTILITY_LAYOUT_SANITY_PASS_PROPOSAL.md` §4 Phase A radiator mass (`+ 678 kg` cryo line + `972 kg` HVDC = `2,030 kg` Row 29). |
| **Core Modeled Depot Subtotal** | — | **`8,780`** | Exact sum of all 4 modeled Stage 3 depot GLB modules! |

## 3.2 Exact Live Coordinates, Sub-Assembly Offsets & Grounding Contract

Synced millimeter-for-millimeter to `mars_surface_infra_builder.gd` L70, L685–842 (Depot Root **`(+100.0, gy, +310.0)`**):

| Modular GLB Sub-Asset | Local Offset `(X, Z)` from `(+100, +310)` | World `(X, Z)` | Exact Envelope (`X × Y × Z`) | Live Connection / Clearance Notes |
|---|---|---|---|---|
| **Module A: `isru_sab_01.glb`** *(Process Skid)* | `(-4.20, -2.50)` | `(+95.80, +307.50)` | **`4.60 × 2.75 × 2.90 m`** (`4.20 m` at CO vent stack top) | Base plinth extends `-0.35 m` for HiRISE slope; receives `MicroRodwell_Transfer_Pipe` on West-North flank; sends twin process headers West (`x = -2.15 m`) to `26 m²` radiator & cryo lines East (`x = +1.40 m`) to LOX/LCH₄ tanks. |
| **Module B: `isru_lox_01.glb`** *(Spherical Gold-MLI LOX Tank, ×2 instances)* | `(+1.40, -3.40)`<br>`(+1.40, +0.60)` | `(+101.40, +306.60)`<br>`(+101.40, +310.60)` | **`Ø 2.60 m`** sphere (`y_center = 2.15 m`, **`3.78 m`** overall H; **`3.30 × 3.30 m`** leg pad stance) | Footing pads at `r = 1.52 m` (`45°/135°/225°/315°`) with `-0.35 m` terrain skirts; `1.40 m` clear aisle between spheres; East face clears `3.0 m` blast berm (`x = +4.6..+7.5 m`) by `> 1.5 m`! |
| **Module C: `isru_ch4_01.glb`** *(Cylindrical Silver-MLI LCH₄ Tank)* | `(-2.60, +3.60)` | `(+97.40, +313.60)` | **`4.40 (X) × 3.62 (Y) × 2.68 (Z) m`** (`Ø 2.60 m` barrel, `y_center = 2.02 m`) | Twin saddles at `x = ±0.95 m` embedded `-0.30 m` into terrain; overhead relief manifold tree at `y = 3.56 m` links to `ISRU-SAB-01` & pad cryo manifold. |
| **Module D: `isru_rad_26m2.glb`** *(`26 m²` Z-93 Process Radiator Wing)* | `(-10.20, -1.60)` | `(+89.80, +308.40)` | **`0.50 (X) × 3.92 (Y) × 8.64 (Z) m`** (`8.50 × 3.00 m` active wing @ `y = 0.85..3.85 m`) | Oriented strictly **N–S (`Z`-axis)** edge-on to noon `-Z` sun; `5×` stanchions (`z = -4, -2, 0, +2, +4 m`) embedded `-0.40 m`; clears `ISRU-ZBO-01` (`-7.4, -3.0`) by `2.8 m`! |

> **Why 4 Terrain-Grounded GLBs Instead of 1 Giant Rigid Mesh:** The depot spans **`18.5 m × 17.5 m`** across undulating Arcadia HiRISE terrain (`Δy` up to `0.45 m` across the yard!). Splitting into 4 modular GLBs lets Godot ground each skid/tank/wing at its exact `height_fn(wx, wz)` while sharing **one unified 8-material PBR library** and keeping per-module culling tight!

## 3.3 Target Stage 3 Blender 5.3.1 Budgets & Articulated Godot Node Hierarchy

- **Triangle Budgets:**
  - `isru_sab_01.glb`: **`≤ 28,000 tris`** (tubular Ti frame, flanged Sabatier column, quilted silver SOEC vessel, louvered CO₂ cryo-freezer intake bank, finned safety-ochre scroll compressor, braided SS flex hoses, Bourdon gauges, valves, `3.8 m` CO vent stack).
  - `isru_lox_01.glb` *(instanced ×2)*: **`≤ 14,000 tris`** per sphere (smooth stitched geodesic/gore gold-MLI sphere, Z-93 equatorial girth ring + bolted clevises, 4 splayed CFRP/Ti thermal-break struts + G10 isolator sleeves + tension cables, polar fill/drain/relief valve domes + manifold stubs).
  - `isru_ch4_01.glb`: **`≤ 12,000 tris`** (cylindrical barrel + ellipsoidal domes in quilted silver MLI, twin Z-93 thermal saddle bands, heavy gunmetal saddles, overhead pressure-relief manifold tree).
  - `isru_rad_26m2.glb`: **`≤ 6,500 tris`** (`4` modular Z-93 ribbed heat-pipe fin panels, top/bottom Ti headers, 5× grounded A-frame stanchions, header flange stubs).
  - **Combined Depot Total:** **`≤ 74,500 tris`** across all 5 active instances!
- **Shared Material Budget:** **`≤ 8` PBR Materials** across all 4 GLBs (`Mat_Quilted_Gold_MLI_4K`, `Mat_Quilted_Silver_MLI_2K`, `Mat_Z93_Radiator_4K`, `Mat_Stainless_Process_2K`, `Mat_Gunmetal_Frame_2K`, `Mat_CFRP_ThermalBreak_2K`, `Mat_SafetyOchre_Hazard_2K`, `Mat_SCADA_Emissive`).

```text
ISRU_SAB_01_Root                      (Origin 0, 0, 0 @ world +95.8, gy, +307.5)
├── SkidFrame_Titanium                (4.60x2.90x2.75 m open tubular Ti-6Al-4V space frame + embedded base plinth)
├── Sabatier_Reactor_Column           (Flanged brushed-SS catalytic reactor Ø 1.12x2.10 m + ceramic band heaters + braided flex hoses)
├── SOEC_Electrolyzer_Vessel          (Quilted silver-MLI insulated Ø 1.04x1.98 m vessel + H2/O2 separator domes)
├── CO2_Intake_CryoFreezer            (East dust-filter louver bank + cryo-freezer cabinet + 5x dust-shedding intake vanes)
│   └── IntakeLouvers_Anim            (Optional toggle/pitch for dust-storm intake closure mode: 0° open <-> 75° sealed!)
├── ScrollCompressor_Module           (Horizontal safety-ochre ribbed multi-stage compressor + gauge manifold + CO vent stack y=4.20)
└── SCADA_StatusPanel                 (Toggleable green PRODUCTION / amber ZBO-STANDBY / red VENT LEDs + pressure dials)

ISRU_LOX_01_Root                      (Origin 0, 0, 0 — instanced 2x @ +101.4, +306.6 & +101.4, +310.6)
├── QuadLegs_ThermalBreak             (4x splayed CFRP/Ti low-conductance struts + G10 cryo isolators + sand-pads + cross ties)
├── GoldMLI_CryoSphere                (Ø 2.60 m quilted gold-Kapton MLI sphere @ y=2.15 + white Z-93 equatorial sun-shield girth ring)
└── PolarManifold_TopBot              (Top/bottom stainless cryo fill/drain domes + relief valve stack + CryoVent_Socket for vapor FX)

ISRU_CH4_01_Root                      (Origin 0, 0, 0 @ world +97.4, gy, +313.6)
├── CryoSaddles_Dual                  (Twin grounded gunmetal cryo cradles @ x=±0.95 + white Z-93 thermal isolation bands)
├── SilverMLI_LCH4_Vessel             (Ø 2.60 x 4.40 m quilted silver-Mylar cylindrical tank @ y=2.02)
└── Overhead_ReliefTree               (Stainless overhead transfer manifold + spoked safety-ochre relief valve + CryoVent_Socket)

ISRU_RAD_26M2_Root                    (Origin 0, 0, 0 @ world +89.8, gy, +308.4 — aligned strictly N-S along Z!)
├── Stanchions_5x                     (5x grounded gunmetal A-frame pedestals @ z=-4..+4 m w/ -0.40 m terrain skirts)
└── Z93_ProcessWing_4Cassettes        (8.50 x 3.00 m dual-sided ribbed matte-white Z-93 wing @ y=0.85..3.85 + Ti headers & East pipe stubs)
```

## 3.4 Visual-Style Anchors & Weathering Spec
- **Quilted Cryo Spheres vs. Cylinder:** `ISRU-LOX-01` spheres gleam in warm **quilted gold Kapton MLI (`#C49434`)** with crisp stitched gore seams and matte-white **Z-93 (`#DFDDD7`)** equatorial sun-shield collars; `ISRU-CH4-01` wraps in contrasting **quilted silver Mylar MLI (`#CFD4DC`)** so astronauts instantly tell Oxidizer (Gold) from Fuel (Silver) even in dust haze!
- **Process Skid (`ISRU-SAB-01`):** Dense aerospace plumbing look — dark bead-blasted titanium frame (`#32363C`), raw brushed 316L stainless columns and braided flex hoses (`#CED3DA`), matte dark **CFRP** (`#24272B`) thermal-break leg struts on the spheres, muted **safety-ochre (`#BD7D26`)** compressor body & cryo valve handwheels, and crisp white dial faces on analog Bourdon pressure gauges.
- **Process Radiator (`26 m²`):** Matte-white **Z-93 (`#DFDDD7`)** vertical heat-pipe ribs framed in dark gunmetal headers — visually identical family to Block 1's South Habitat Radiator Arrays (`HAB-RAD-01`).
- **Stencils & Dust Grounding:** Crisp industrial stencils **`EXPLOSIVE CH4 / LOX — NO IGNITION`** · **`MERIDIAN // ISRU-SAB-01`** on the process skid; **`CRYOGENIC LOX · 90 K · 10.5 t`** on gold sphere collars; **`EXPLOSIVE LCH4 · 111 K · 7.0 t`** on the silver cylinder; fine Arcadia basalt dust (`#7D4B34`) pooled across all sand-pads, cryo saddles, and lower louver vanes.

## 3.5 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA BVAD / Kleinhenz Martian Sabatier methalox ISRU propellant plant and cryogenic tank farm aerospace engineering turnaround sheet ("ISRU-SAB-01 + ISRU-LOX-01 + ISRU-CH4-01 + 26 m2 Radiator"), four clean technical views arranged neatly on a flat neutral mid-grey studio background (#808080): (1) Top-Left: exact orthographic Front view of the compact 4.6 m x 2.75 m open-frame tubular titanium aerospace process skid ("ISRU-SAB-01") densely packed with a vertical brushed stainless catalytic Sabatier reactor column, quilted silver-MLI SOEC electrolyzer vessel, East atmospheric CO2 intake dust-filter louver bank, horizontal safety-ochre multi-stage scroll compressor, braided stainless flex hoses, analog Bourdon pressure gauges, and slim 3.8 m stainless CO exhaust vent stack — STRICTLY mass-optimized aerospace flight skid with ZERO Earth oil-refinery towers or catwalks; (2) Top-Right: exact orthographic Front and Side views of the 2.6 m-diameter spherical quilted gold-Kapton MLI cryogenic LOX storage tank ("ISRU-LOX-01") showing stitched geodesic gore quilt seams, a matte-white Z-93 equatorial sun-shield girth ring, polar stainless cryo fill/relief valve domes, and 4 splayed low-conductance dark carbon-fiber/titanium thermal-break struts with isolator collars resting on sand-pads; (3) Bottom-Left: exact orthographic Side views of the companion 2.6 m x 4.4 m horizontal cylindrical quilted silver-MLI LCH4 tank ("ISRU-CH4-01") on twin dark gunmetal cryo saddles with overhead stainless relief manifold tree, next to the tall 8.5 m x 3.0 m vertical dual-sided matte-white Z-93 ribbed exothermic process radiator wing on 5 grounded stanchions; (4) Bottom-Right: 3/4 hero perspective diorama view of the complete pad-side propellant plant cluster arranged cleanly together (process skid, twin gold-MLI LOX spheres, silver-MLI LCH4 cylinder, and vertical white Z-93 process radiator wing). NO chrome, NO glowing sci-fi pipes, NO Earth refinery bloat. Materials: quilted gold Kapton MLI (#C49434), quilted silver Mylar MLI (#CFD4DC), matte-white Z-93 ribbed ceramic coating (#DFDDD7), brushed 316L stainless steel (#CED3DA), dark bead-blasted titanium/gunmetal frames (#32363C), dark CFRP legs (#24272B), muted safety-ochre (#BD7D26) compressor and valve wheels, crisp stencils "EXPLOSIVE CH4 / LOX" and "MERIDIAN // ISRU-SAB-01", subtle reddish-brown Mars dust on footing pads. Crisp aerospace technical illustration lighting, consistent accurate proportions across all four views.`

---

# ASSET 4: `WTR-ROD-01` (+ `WTR-MROD-01`) — Subsurface Glacial Ice Rodwell Drill Rig

## 4.1 Manifest, Mass Budget & Flight-Heritage Engineering Rationale

- **Spec Asset ID:** `WTR-ROD-01` *(Primary Outpost Rig)* + `WTR-MROD-01` *(Pad-Side Micro-Rodwell Sister Variant)*
- **Live `MANIFEST.csv` References:**
  - **`WTR-ROD-01`** (Row 13, Ship 1 `2031-10-22` arrival): **`4,600.0 kg`** — Primary Subsurface Glacial Ice Rodwell Rig (`5.8 m` drill derrick, rotary/thermal lance, casing pipe, `1,500 L` MLI buffer tank, glycol heater; produces `200–300 L/sol`, giving `1.5–2.0×` margin over 12-crew + hydro + Block 2 demand of `120–156 L/sol`!).
  - **`WTR-PIPE-01`** (Row 14, Ship 1): **`600.0 kg`** — `31 m` heat-traced insulated `50 mm` stainless meltwater pipeline (`Rodwell (-72, +8)` → `H1 West bulkhead (-41.3, +4.0)` — stays procedural in Godot, mating straight to `WTR-ROD-01`'s East outlet flange!).
  - **`WTR-MROD-01`** (Row 30, Ship 2 `2033-10-24` arrival): **`1,200.0 kg`** — Dedicated Pad-Side Micro-Rodwell Ice Rig (`3.5 m` thermal drill mast, `500 L` Gold-MLI buffer tank, `12 m` heat-traced pipe feeding `44.2 L/sol` Sabatier H₂O stoichiometry — eliminates a freeze-prone `360 m` heated water line to the pad depot!).
- **Flight Heritage & Arcadia Shallow-Ice Physics (`Piqueux et al. 2019`, `USAP South Pole Rodwell`, `Honeybee Robotics WATSON/RedWater`):**
  - **Shallow Arcadia Debris-Covered Glacier (`< 1.0 m` Dry Overburden):** MRO MCS/SHARAD mapping (`Piqueux 2019`) confirms massive buried water-ice sheets (`~70–90 vol%` ice, `205 K` / `-68 °C`) sitting just `0.3–1.0 m` below Arcadia Planitia's dry sandy basaltic crust.
  - **Two-Stage Rotary Auger + Thermal Rodriguez Well (Rodwell):** A mechanical rotary carbide auger drills and sets an insulated stainless wellhead casing through the dry `~0.6–1.0 m` basalt overburden and top ice crust; then a closed-loop hot propylene-glycol thermal lance lowers downhole on a **coiled armored umbilical reel** to melt a clean subsurface water pool (`~5–15 m` deep) inside the glacier, pumping liquid meltwater up through the **frost-shrouded insulated wellhead** into the heated **`1,500 L` quilted gold-Kapton MLI buffer tank** (`~8–12 kWe` continuous melting power).
  - **Aerospace Collapsible Derrick + Outrigger Leveling:** Instead of an Earth oil-well truck rig, the **`5.80 m` triangulated open-lattice 7075-Al / CFRP derrick mast** hinges flat across the `4.30 × 3.20 m` skid deck for Starship payload bay stowage and stands upright on Mars over **4 telescoping electromechanical leveling jacks** (with wide articulated sand-pads and PTFE dust boots) to guarantee a dead-plumb vertical borehole even on sloped HiRISE regolith!

### Mass Breakdown (`4,600 kg` `WTR-ROD-01` & `1,200 kg` `WTR-MROD-01` — Exact `MANIFEST.csv` Rows 13 & 30 Match!)
| Subsystem | SKU | Mass (kg) | Engineering Rationale |
|---|---|---:|---|
| Heavy Modular Open-Beam Titanium/Steel Base Skid (`4.30 × 3.20 m`) + `4×` Telescoping Leveling Outrigger Jacks & Articulated Sand-Pads | `WTR-ROD-01` | `1,080` | Levels drill mast strictly vertical (`±0.2°`) across HiRISE terrain slopes; resists rotary drill auger torque in frozen basalt. |
| Collapsible `5.80 m` Triangulated 7075-Al / CFRP Drill Derrick Mast, Crown Sheave Block, Top-Drive Rotary/Thermal-Lance Carriage & Drill String (`~15 m` segmented casing/auger) | `WTR-ROD-01` | `1,340` | Open space-truss lattice handles `0.38 g` hoist loads + auger downforce at minimal Earth launch mass; folds flat for EDL. |
| Insulated Stainless Wellhead Casing, Frost-Shrouded Steam/Meltwater Return Head, Coiled Armored Downhole Umbilical Reel & Overhead Bridge Pipe | `WTR-ROD-01` | `720` | Seals borehole against `8.75 mbar` sublimation flash-boiling (`triple point = 6.1 mbar` — pressurizing the wellhead slightly stops violent water boil-off!). |
| `1,500 L` Vertical Cylindrical **Quilted Gold-Kapton MLI** Heated Meltwater Buffer Tank (`Ø 1.24 × 1.62 m` + dome) & Heat-Traced East Stainless Outlet Flange | `WTR-ROD-01` | `780` | Buffers `5–7 sols` of H1 surge demand and holds raw meltwater at `+4 °C` before pumping to H1 RO desalination (`WTR-PIPE-01`). |
| Closed-Loop `12 kWe` Electric Glycol Heater / Boiler Module, Redundant Mag-Drive Circulation Pumps, Thermal Manifolds & SCADA Telemetry Box | `WTR-ROD-01` | `680` | Feeds hot glycol down the thermal lance and trace-heats the wellhead & buffer tank through `-105 °C` winter nights. |
| **`WTR-ROD-01` Primary Rig Subtotal** | — | **`4,600`** | Exact `MANIFEST.csv` Row 13 match! |
| **Compact Sister Variant (`WTR-MROD-01`):** `2.60 × 2.20 m` leveling skid (`320 kg`), `3.50 m` thermal lance mast & head (`390 kg`), `500 L` Gold-MLI buffer tank (`260 kg`), mini glycol heater/pump module (`230 kg`) | `WTR-MROD-01` | **`1,200`** | Exact `MANIFEST.csv` Row 30 match (`45 L/sol` dedicated Sabatier water supply at `(+90, +316)`). |

## 4.2 Exact Live Coordinates, Dimensions & Transfer-Pipe Flange Alignment

Synced millimeter-for-millimeter to `mars_surface_infra_builder.gd` L62–64, L71–74, L580–678, L879–921:

| Parameter | Primary `WTR-ROD-01` | Pad-Side Micro `WTR-MROD-01` | Codebase Source (`mars_surface_infra_builder.gd`) |
|---|---|---|---|
| **World Coordinates `(X, Z)`** | **`(-72.0, +8.0)`** | **`(+90.0, +316.0)`** | L62, L71 (`30.7 m` W of H1; `12 m` NW of Sabatier) |
| **Skid Deck Envelope (`X × Z`)** | **`4.30 × 3.20 m`** (`y_deck = 0.20..0.48 m`) | **`2.60 × 2.20 m`** (`y_deck = 0.00..0.27 m`) | L596, L893 |
| **Leveling Outrigger Jacks** | `4×` at **`x = ±1.95 m, z = ±1.45 m`**, `0.48 × 0.48 m` sand-pads, stroke `y ∈ [-0.70, 0.00 m]` | `4×` compact corner jacks at `x = ±1.15 m, z = ±0.95 m`, `0.32 × 0.32 m` pads, stroke `y ∈ [-0.45, 0.00 m]` | L593–600, L893 |
| **Drill Derrick Mast** | Local **`x = -0.95 m, z = 0.00 m`** · Base `1.44 × 1.44 m` (`y = 0.48`) → Crown `0.68 × 0.68 m` (**`y = 5.80 m`**; beacon **`y = 6.36 m`**) · `5` triangulated bays | Local **`x = -0.55 m, z = 0.00 m`** · `0.62 × 0.62 m` lattice column (**`y = 3.75 m`**; top drive **`y = 3.55 m`**) · `4` bays | L602–637, L894–904 |
| **Wellhead & Borehole Casing** | Local `(-0.95, 0.00)`, sunk `-0.65 m` into regolith, top flange `+0.85 m`, frost-shrouded steam return head | Local `(-0.55, 0.00)`, sunk `-0.50 m` into regolith, top flange `+0.62 m` | L638–644, L902–903 |
| **Rotary Top-Drive Carriage** | Rides mast rails **`y ∈ [1.10, 5.20 m]`** (parked `y = 3.65 m`), side gearmotor `x = -0.53 m`, `4.95 m` SS drill stem | Compact top drive at `y = 3.55 m`, `3.25 m` SS thermal lance | L641–645, L903–904 |
| **Insulated Buffer Tank** | Local **`(+1.20, -0.45)`** · **`1,500 L`** (`Ø 1.24 m × 1.62 m` + `0.52 m` dome, `y_top = 2.54 m`) · **Upgraded to Quilted Gold-Kapton MLI** *(replaces temporary procedural silver drum in L650!)* | Local **`(+0.62, -0.15)`** · **`500 L`** (`Ø 0.92 m × 1.05 m` + dome, `y_top = 1.61 m`) · **Quilted Gold-Kapton MLI** | L647–654, L905–907 *(Hero visual upgrade from temp silver → quilted gold-Kapton MLI matching `WTR-MROD-01` & Director spec!)* |
| **Glycol Heater & Umbilical Reel** | Heater skid `(+1.15, +0.88)` (`1.35 × 1.08 × 1.05 m`) + coiled armored umbilical drum `(+0.15, +1.02)` (`Ø 0.72 × 0.44 m`) | Compact heater/pump cabinet `(+0.62, +0.65)` (`0.62 × 0.58 × 0.56 m`) | L656–662, L908–909 |
| **East Pipe Outlet Flange Mate** | **Exact Mate:** local **`(+1.85, +0.68, -0.45)`** → mates cleanly to `Rodwell_Transfer_Pipe` (`WTR-PIPE-01`)! | **Exact Mate:** local **`(+1.15, +0.62, -0.35)`** → mates cleanly to `MicroRodwell_Transfer_Pipe`! | L668–673, L916–920 |

## 4.3 Target Stage 3 Blender 5.3.1 Budgets & Articulated Godot Node Hierarchy

- **Triangle Budgets:**
  - `wtr_rod_01.glb` *(Primary `4,600 kg`)*: **`≤ 32,000 tris`** (~7.5k open-beam skid + 4 telescoping leveling jacks w/ PTFE boots & sand-pads, ~9.5k 5.8 m collapsible Al/CFRP triangulated derrick + crown sheave + guide rails, ~6.5k top-drive rotary/thermal-lance carriage + helical drill stem + frost-shrouded wellhead casing + coiled downhole umbilical reel, ~5k `1,500 L` quilted gold-MLI buffer tank + aluminum retention straps + East heat-traced outlet flange, ~3.5k closed-loop glycol heater/pump module + hoses + SCADA status lights).
  - `wtr_mrod_01.glb` *(Pad-Side Micro `1,200 kg`)*: **`≤ 14,000 tris`** (scaled sister module sharing exact same texture maps & materials!).
- **Shared Material Budget:** **`≤ 8` PBR Materials** (`Mat_Al7075_Derrick_2K`, `Mat_CFRP_Bracing_2K`, `Mat_Gunmetal_Skid_4K`, `Mat_Quilted_Gold_MLI_2K`, `Mat_Stainless_Wellhead_2K`, `Mat_SafetyOchre_2K`, `Mat_White_Z93_2K`, `Mat_Telemetry_LED`).
- **Shadow & GI Rules:** `cast_shadow = ON` on skid, jacks, derrick corner chords, top-drive carriage, buffer tank, umbilical drum, and heater cabinet; `cast_shadow = OFF` on fine cross-bracing rods, frost cuff collar, hoses, and status LEDs (`GI_MODE_DISABLED` on amber strobe & green SCADA LED).

```text
WTR_ROD_01_Root                       (Origin 0, 0, 0 @ world -72.0, gy, +8.0; East pipe flange @ +1.85, 0.68, -0.45)
├── SkidBase_Frame                    (4.30x3.20 m open gunmetal beam deck @ y=0.20..0.48 + borehole sleeve & deck grating)
│   ├── LevelingJack_FL / FR / RL / RR (4x telescoping safety-ochre jack legs @ x=±1.95, z=±1.45; child FootPad_* auto-snaps to terrain!)
│   ├── Wellhead_Casing_Frost         (Fixed @ -0.95, 0.00, 0.00 — insulated SS casing sunk to y=-0.65, bolted frost-rimed steam return head!)
│   ├── BufferTank_1500L_GoldMLI      (Fixed @ +1.20, 0.48, -0.45 — 1,500 L quilted gold-Kapton MLI tank + East heat-traced outlet flange!)
│   ├── GlycolHeater_PumpSkid         (Fixed @ +1.15, 0.48, +0.88 — electric boiler, dual pumps, blue/terracotta glycol hoses, SCADA LED)
│   └── UmbilicalReel_Drum            (Pivot: +0.15, 0.96, +1.02 — rotates Z as armored thermal-lance umbilical spools in/out!)
└── DerrickMast_FoldPivot             (Pivot: -0.95, 0.48, +0.72 — hinges 0° upright deployed <-> +90° folded horizontal for EDL stowage!)
    ├── DerrickTruss_AlCFRP           (5.80 m 5-bay triangulated 7075-Al/CFRP open lattice + crown block sheave + StatusBeacon_Top @ y=6.36)
    └── DrillHead_Carriage            (Translates Y: 1.10..5.20 m along mast rails! Safety-ochre gearbox + rotary union)
        └── RotaryDrill_Spindle       (Pivot: -0.95, local 0.0, 0.0 — continuous Y-axis spin driving Ø 0.15 m SS auger/thermal lance!)
```

*(Sister variant `WTR_MROD_01_Root` implements the exact same node names scaled to `2.60 × 2.20 m` skid, `3.50 m` mast, `500 L` gold-MLI buffer tank, and East flange at `(+1.15, +0.62, -0.35)` so one shared Godot animation/controller script drives both Rodwells seamlessly!)*

## 4.4 Visual-Style Anchors & Weathering Spec
- **Collapsible Derrick Mast:** Bead-blasted anodized **7075-T6 aluminum** (`#A0A6AC`) tapered corner chords & crown lugs joined by slender matte dark **CFRP** (`#24272B`) diagonal cross-braces — directly matching `CON-PRT-01` and `CON-ROOF-01` Meridian space-truss hardware!
- **Top-Drive Head, Crown Block & Leveling Jacks:** Weathered muted **Meridian safety-ochre (`#BD7D26`)** with dark grey pleated PTFE dust boots on jack pistons and dark gunmetal (`#32363C`) skid beams & articulated sand-pads heavily dusted in Arcadia red-ochre silt (`#7D4B34`).
- **`1,500 L` (and `500 L` Micro) Buffer Tank:** Warm **quilted gold Kapton MLI (`#C49434`)** cylindrical drum + ellipsoidal dome cap cinched by brushed aluminum retention bands and topped with stainless relief/level fittings and a heat-traced brushed-stainless East outlet flange.
- **Wellhead Frost Realism (Subtle & Authentic):** Pale ice-hoarfrost crystal riming (`#D6DCE3`, `roughness = 0.84`) strictly confined to the upper stainless steam-return wellhead collar and pressure relief bonnet where faint trace vapor freezes in `-63 °C` ambient air — paired with dark damp-sintered regolith dust right around the borehole sleeve!
- **Glycol Module & Stencils:** Anodized aluminum cabinet with matte-white **Z-93 (`#DFDDD7`)** top thermal cover, slate-blue (`#33739E`) glycol supply & terracotta (`#B35733`) return braided jumpers, braided copper-armored umbilical cable on the spool, and crisp stencils **`MERIDIAN // WTR-ROD-01 · RODWELL 250 L/SOL`** · **`HOT GLYCOL / PRESSURIZED WELLHEAD`** *(and **`MERIDIAN // WTR-MROD-01 · 500 L PAD WATER`** on the micro-rig)*.

## 4.5 Ready-to-Use Stage 2 `image-generator` Orthographic Turnaround Prompt

> **Aspect Ratio:** `16:9`  
> **Prompt:**  
> `Hard-sci-fi NASA / Honeybee Robotics Martian subsurface glacial ice Rodriguez Well ("Rodwell") drill rig aerospace engineering turnaround sheet ("WTR-ROD-01"), four clean technical views arranged neatly on a flat neutral mid-grey studio background (#808080): (1) Top-Left: exact orthographic Front view of the 4.3 m wide x 5.8 m tall rig showing the low open-beam dark gunmetal titanium base skid supported on 4 telescoping muted safety-ochre (#BD7D26) outrigger leveling jacks with dark pleated dust bellows and wide Martian sand-pads, a slender 5.8 m tall tapered collapsible triangulated open-lattice drill derrick mast on the left (anodized aluminum corner chords + dark carbon-fiber diagonal X-braces, safety-ochre crown sheave block and amber beacon on top), an articulated safety-ochre top-drive rotary/thermal-lance carriage riding the mast rails with a vertical stainless drill stem entering an insulated frost-rimed stainless wellhead casing sunk into the ground, a motorized coiled armored umbilical cable reel mid-deck, a prominent 1,500 L vertical cylindrical quilted gold-Kapton MLI meltwater buffer tank with aluminum strap bands and East heat-traced stainless outlet flange on the right, and a compact anodized-aluminum closed-loop glycol heater/pump module with matte-white Z-93 top lid; (2) Top-Right: exact orthographic Left Side profile view showing the open-lattice derrick taper, top-drive gearmotor, frost-shrouded steam return wellhead, umbilical reel, and glycol hoses; (3) Bottom-Left: side-by-side scale comparison orthographic view showing the compact 3.5 m-tall Pad-Side Micro-Rodwell sister rig ("WTR-MROD-01", 2.6 m skid, 500 L quilted gold-MLI buffer tank) next to the full 5.8 m primary rig; (4) Bottom-Right: 3/4 hero perspective view of the primary Rodwell rig deployed for ice extraction. STRICTLY mass-optimized aerospace planetary drilling hardware — NO Earth oil-rig truck, NO diesel generator, NO wooden planks, NO chrome, NO glowing sci-fi lasers. Materials: anodized 7075-Al (#A0A6AC) & dark CFRP (#24272B) derrick lattice, dark gunmetal skid (#32363C), quilted gold Kapton MLI buffer tank (#C49434), brushed stainless wellhead and drill stem (#CED3DA) with subtle pale hoarfrost riming on steam collar, muted safety-ochre (#BD7D26) jacks and top-drive head, fine reddish-brown Arcadia Mars dust across sand-pads and lower skid. Crisp dark stenciling "MERIDIAN // WTR-ROD-01 · RODWELL 250 L/SOL". Crisp technical aerospace illustration lighting, consistent accurate proportions across all four views.`

---

## 5. Surface Infrastructure Batch 1 — Stage 1 → Stage 2 Readiness Matrix

| Spec Asset ID | Live `MANIFEST.csv` SKU & Mass | Live World `(X, Z)` | Exact Key Dimensions | Target Stage 3 GLB Budgets (`144 Hz @ 1440p`) | Key Articulated / Toggleable Godot Nodes | Stage 2 Prompt |
|---|---|---|---|---|---|---|
| **`LAND-STARSHIP-01`** | `VEH-SS-04` (`0 kg` payload cap / `~112 t` dry V3 lander; on `ISRU-PAD-01`) | `(+180.0, +300.0)` (`pad_y + 0.14`, `yaw = -149.04°`) | **`50.0 m H × 9.0 m OD`** (`14.62 m` leg stance; `17.3 m` aft flap span; QD @ `+1.15, 4.45, +4.46`) | **`≤ 48,000 tris`** · **`≤ 8` mats** (`land_starship_01.glb`) | `CrewElevator_Platform`, `PayloadDoor_Port/Stbd`, `WinchDavit_Arm`, `AeroFlap_*`, `AviationBeacons_Group` | Ready (§1.5) |
| **`PWR-FSP-01`** | `PWR-FSP-01` (`7,200 kg`) + `PWR-PMAD-01` (`550 kg`) = **`7,750 kg/unit`** (`FSP-1/2/3`, future `FSP-4/5`) | `(-147.0, -30 / -10 / +10)`<br>PMAD: `(-140.2, -28.4 / -8.4 / +11.6)` | **`7.1 m H × Ø 7.50 m`** `16`-petal Z-93 umbrella; pit collar `r=1.62 m`; PMAD `2.4×1.65×1.54 m` | **`≤ 28,000` + `≤ 7,500` tris/site** · **`≤ 7` shared mats** (`pwr_fsp_01_reactor.glb`, `pwr_pmad_01.glb`) | `RadiatorPetal_01..16` (stow/deploy), `StatusBeacon_Top`, `PMAD_StatusPanel`, independent `PMAD_Skid_Root` | Ready (§2.5) |
| **`ISRU-SAB-01` + `ISRU-LOX-01`** | `ISRU-SAB-01` (`2,200 kg`) + `ISRU-LOX-01` (`2×1,700 kg`) + `ISRU-CH4-01` (`2,800 kg`) + `ISRU-DEP-01` rad (`380 kg`) = **`8,780 kg`** core | `(+100.0, +310.0)` *(behind `3 m` E blast berm; 4 terrain-snapped modules)* | Skid `4.6×2.75×2.9 m`; `2×` `Ø 2.6 m` Gold-MLI LOX spheres; `2.6×4.4 m` Silver-MLI LCH₄; **`8.5×3.0 m`** (`26 m²`) Z-93 wing | **`≤ 74,500 tris` total** (`28k + 2×14k + 12k + 6.5k`) · **`≤ 8` shared mats** (4 modular GLBs) | `IntakeLouvers_Anim`, `SCADA_StatusPanel`, `CryoVent_Socket` (LOX/LCH₄), terrain-snapped module roots | Ready (§3.5) |
| **`WTR-ROD-01`** *(+ `WTR-MROD-01`)* | `WTR-ROD-01` (`4,600 kg` primary)<br>`WTR-MROD-01` (`1,200 kg` pad micro) | Primary: `(-72.0, +8.0)`<br>Micro: `(+90.0, +316.0)` | Primary: **`4.3×3.2 m` skid, `5.8 m` derrick**, `1,500 L` Gold-MLI tank (`+1.85, 0.68, -0.45` flange)<br>Micro: `2.6×2.2 m`, `3.5 m` mast, `500 L` tank | **`≤ 32,000 tris`** primary + **`≤ 14,000 tris`** micro · **`≤ 8` shared mats** (`wtr_rod_01.glb`, `wtr_mrod_01.glb`) | `DerrickMast_FoldPivot`, `DrillHead_Carriage`, `RotaryDrill_Spindle`, `UmbilicalReel_Drum`, `LevelingJack_FL..RR`, `StatusBeacon_Top` | Ready (§4.5) |

*Zero `.gd` scripts and zero `MANIFEST.csv` rows were modified. Ready for Director Samuel review & Stage 2 Orthographic Turnaround Sheet generation via `image-generator`!*
