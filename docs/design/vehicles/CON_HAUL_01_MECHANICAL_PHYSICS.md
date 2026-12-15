# `CON-HAUL-01` & `CON-EXC-01` (Rev 2.1) — Mars Mechanical Engineering & Statics Analysis

**Project:** Watney Protocol — Batch 1 Autonomous Construction Fleet (Rev 2.1 Physics Upgrade)  
**Environment:** Arcadia Planitia (`g_Mars = 3.721 m/s²` [`0.379 g₀`], `8.75 mbar` CO₂, `-63 °C` mean / `-105 °C` night, loose excavated basalt regolith `ρ = 1,500 kg/m³` [`fitted` from `MGS-1` `1.29–1.75 g/cm³`], angle of repose `~25°–30°`)  
**Baseline Referenced:** `docs/design/vehicles/CONSTRUCTION_FLEET_STAGE1_SPECS.md` (Rev 2.0), `docs/MANIFEST.csv`  
**Scope:** Strictly quantitative engineering analysis & Rev 2.1 dimensional recommendations — **zero code or `MANIFEST.csv` edits**.

---

## Executive Summary (Rev 2.1 Recommended Design Numbers)

| Parameter | Rev 2.0 (Old) | **Rev 2.1 (Recommended)** | Physics Gain / Rationale |
|---|---:|---:|---|
| **`CON-HAUL-01` Skip Envelope (`L × W × H_rim`)** | `~2.8 × 1.5 × 1.44 m` | **`3.24 m L × 2.34 m W × 1.34 m H_rim`** | Full-width faceted skip flares `50 mm` proud of `2.24 m` wheels above `y = 0.96 m` while sitting `10 cm` *lower* for ultra-low CG (`0.98 m`)! |
| **Cargo Volume (Struck / Heaped)** | `1.15 m³` | **`3.57 m³` struck / `4.07 m³` heaped** | **`3.5×` larger bay** (`25°` repose crown), zero wasted skateboard deck! |
| **Rated Basalt Payload (`ρ = 1,500 kg/m³`)** | `1,500 kg` (`1.2 t` old manifest) | **`6,000 kg` (`6.0 t`) heaped** (`5,355 kg` struck) | **`4.0×–5.0×` payload!** Full `7,905 kg` GVM weighs only **`29.4 kN` (`3.00 t-f`)** in `0.38 g` Mars gravity! |
| **Tire Ground Contact Pressure (4× Ti Mesh)** | `~28 kPa` | **`65.5 kPa`** (`9.5 psi`) | Comfortably below compacted Mars regolith rutting limit (`80–120 kPa`) — keeps North Street pristine! |
| **Static Rollover / `15°` Slope SF / `52°` Tip-Back** | — | **`44.0°` roll / `3.60×` SF @ `15°` / `+18.0 kN·m` (`+6.8` sticky)** | Moving rear hinge forward to `z = -1.26 m` (right over rear axle `-1.22 m`) makes wheelie/tip-back physically impossible! |
| **Block 2 (`1,400 t`) Haul Trips & Energy** | `933–1,167 trips` | **`233 trips`** (`57.2 Wh/100 m cycle`, `769` cycles/charge!) | Cuts haul traffic & tire wear by **`75%–80%`**! |
| **Close-to-Axis Actuator Sweet Spot (`d_act`)** | Far forward (`~0.8–0.9 m`, telescoping) | **`d_act = 0.45 m`** (`0.40–0.50 m` band) | **Single-stage non-telescoping** twin planetary roller screws (`L₀ = 0.64 m → L₅₂ = 0.98 m`, **stroke `ΔL = 0.34 m`**, `83.7 kN`/cyl, `Ø 115 mm` OD, **`7.7×` buckling SF**)! |
| **`CON-EXC-01` Arms & Sparse Drum Scoops** | Multi-jointed sketch, `27–40` cramped teeth | **1-piece rigid `1.15 m` box-truss arms** (1 shoulder pivot/end) + **`9` wide (`280 mm`) scoops/drum** (`3 rows × 3`) | Zero mid-arm flex joint; pours at **`+1.39 m`** (clears `1.34 m` hauler rim!); **`112.5%` overlap** (`+31 mm`/seam, zero ridges) with wide open barrel spacing! |
| **`CON-EXC-01` Clip-On LANCE Leveling Blade** | Concept note | **`2.40 m W × 0.55 m H`, `85 kg` Ti blade** | `5.83 kN` drawbar empty → **`6.91 kN` (`+18.4%`)** using `525 kg` rear-drum basalt as free ISRU ballast! |

---

## 1. `CON-HAUL-01` Full-Width Skip Sizing & `0.38 g` Vehicle Dynamics

### 1.1 Packaging Geometry Over the `3.40 m × 2.24 m` EV Skateboard
From `CONSTRUCTION_FLEET_STAGE1_SPECS.md` §2:
* **Mobility Base (`1,280 kg` dry, `h_CG = 0.49 m`):** `3.20 × 1.64 × 0.26 m` structural Li-ion battery slab (`y = 0.36..0.62 m`; `0.36 m` boulder clearance), `55 kWh` (`44 kWh` usable @ 80% DoD).
* **4× Steered Titanium Spring-Mesh Wheels:** `OD = 0.84 m`, `W = 0.34 m`, centered at `x = ±0.95 m` (`1.90 m` centerline track, `2.24 m` outer edge-to-edge) and `z = ±1.22 m` (`2.44 m` wheelbase). Total deflected contact patch at `~11%` radial deflection (`0.34 × 0.33 m` per tire) = **`0.449 m²`** across 4 wheels.
* **Wheel-Arch Flare Envelope:** Tire crowns sit at `y = 0.84 m`; allowing `120 mm` suspension jounce and full `±90°` zero-turn steer clearance puts the **skip flare knee at `y = 0.96 m`**.
  * **Lower Belly (`y = 0.68..0.96 m`):** Tapers from `1.38 m` floor width (clearing inner tires at `±0.78 m` by `90 mm`/side!) up to `2.26 m` at the flare knee — packing mass *low* between the wheels!
  * **Upper Full-Width Bin (`y = 0.96..H_rim`):** Flares slightly outward to **`W_top = 2.34 m`** (`50 mm` proud of the `2.24 m` outer tire faces per side).
  * **Longitudinal Profile:** `L_top = 3.24 m` (`z ∈ [-1.62, +1.62]`), with a `42°` sloped front nose and `30°` tapered rear scow discharge lip (`L_floor = 2.20 m`, true 3D effective prismatic length `L_eff = 2.58 m`).

### 1.2 Parametric Skip Height Trade (`Rim = 1.26 m .. 1.56 m`, `ρ = 1,500 kg/m³`)

| Rim Height `H_rim` | Struck / Heaped Vol. (`m³`) | **Basalt Mass (Heaped)** | Skip Mass / Total GVM (`kg`) | **Mars Weight (`0.38 g`)** | **Tire Ground Pressure (`kPa`)** | Loaded `h_CG` (`m`) | **Static Roll Angle** *(SF @ `15°`)* | **`52°` Dump Nose Moment** *(Full / Sticky Slug)* | Block 2 `1,400 t` Trips |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `1.26 m` | `3.09 / 3.53` | `5,292 kg` | `575 / 7,147` | `26.6 kN` | `59.3 kPa` | `0.94 m` | `45.3°` (`3.77×`) | `+17.1 / +7.1 kN·m` | `265` |
| **`1.34 m` (SWEET SPOT)** | **`3.57 / 4.07`** | **`6,104 kg`** *(6.0 t rated)* | **`625 / 8,009`** | **`29.8 kN`** | **`66.4 kPa`** *(65.5 @ 6.0 t)* | **`0.98 m`** | **`44.0°` (`3.60×`)** | **`+18.0 / +6.8 kN·m`** | **`229–233`** |
| `1.42 m` | `4.04 / 4.61` | `6,916 kg` | `675 / 8,871` | `33.0 kN` | `73.5 kPa` | `1.03 m` | `42.7°` (`3.45×`) | `+18.6 / +6.4 kN·m` | `202` |
| `1.48 m` | `4.40 / 5.02` | `7,525 kg` | `712 / 9,517` | `35.4 kN` | `78.9 kPa` | `1.06 m` | `41.8°` (`3.34×`) | `+19.0 / +6.0 kN·m` | `186` |
| `1.56 m` | `4.88 / 5.56` | `8,337 kg` | `762 / 10,378` | `38.6 kN` | `86.0 kPa` *(ruts loose soil)* | `1.10 m` | `40.7°` (`3.21×`) | `+19.3 / +5.4 kN·m` | `168` |

### 1.3 Why `H_rim = 1.34 m` (`3.57 m³` Struck / `4.07 m³` Heaped = `6.0 t` Rated) Wins Every Constraint
1. **0.38 g Mars Weight & Ground Pressure (`65.5 kPa`):** Loaded to `6,000 kg` basalt (`7,905 kg` GVM), the entire vehicle weighs only **`29.4 kN` (`3.00 t-f`)** on Mars — spreading **`65.5 kPa` (`9.5 psi`)** across 4 spring-mesh tires. That stays cleanly beneath the `80–120 kPa` rutting threshold for compacted Arcadia basalt haul roads (avoiding North Street sinkage while avoiding the `86+ kPa` rutting penalty of taller `1.56 m` bins).
2. **Rollover Stability (`44.0°` Static / `3.60×` Margin on `15°` Slope):** Combined loaded CG sits at only `h_CG = 0.98 m` over a `1.90 m` wheel-center track (`2.24 m` outer tire track → `48.8°` true edge tip). Even dynamic cornering at `0.15 g_Mars` on a `15°` side-slope leaves `> 2.5×` rollover margin.
3. **Zero Wheelie / Tip-Back at `52°` Full Dump (`z_hinge = -1.26 m`):** Shifting the rear dump hinge forward by `20 cm` from Rev 2.0's `z = -1.46 m` to **`z_h = -1.26 m` (`y_h = 0.72 m`) — just `40 mm` behind the rear axle (`z = -1.22 m`)** keeps the front-wheel hold-down moment strongly positive **`+18.0 kN·m`** at `52°`, and STILL **`+6.8 kN·m`** even if `50%` of the load sticks together and slides `0.75 m` back onto the rear scow lip before breaking loose! Meanwhile the rear chute lip (`z = -1.62 m`) stays `0.59 m` above ground at full `52°` tip — clearing the Gantry Silo hopper cleanly.
4. **Loading Compatibility with `CON-EXC-01`:** Lowering the rim from `1.44 m` to **`1.34 m`** lets `CON-EXC-01`'s simplified **single-piece rigid arm** pour straight into the skip without needing a complex elbow joint!
5. **Haulage & Battery Efficiency (`55 kWh` Pack):** On a `100 m` round-trip (`50 m` Borrow ↔ Gantry, Mars rolling resistance `c_rr = 0.08`), each `6.0 t` cycle consumes just **`57.2 Wh`** (`46.9 Wh` drive + `10.3 Wh` electric dump lift) → **`769` full cycles per 80% battery charge** (`> 3×` the entire `233`-trip Block 2 basalt requirement on a single charge, ignoring hotel/heater loads!). Round trips for Block 2's `1,400 t` of basalt plummet from **`1,167` (old `1.2 t`) / `933` (Rev 2.0 `1.5 t`)** down to just **`233` trips (`−75%` to `−80%`)**!
6. **Manifest Impact Note:** Upgrading the skip structure from `570 kg` to **`625 kg`** adds only **`+55 kg`** to `CON-HAUL-01` (`1,905 kg` total — trivial inside Ship 3's `20.9 t` margin; no CSV edit made here).

---

## 2. Close-to-Axis Dump Actuator Lever-Arm Physics (`0° → 52°`)

### 2.1 Kinematics of Placing Twin Planetary Roller Screws Close to the Rear Hinge
* **Architecture:** Twin sealed electric **planetary roller-screw actuators** (Exlar / Rollvis aerospace class, zero hydraulic fluid/hoses, PTFE accordion dust bellows), mounted symmetrically at `x = ±0.56 m` inside the skip under-frame belly.
* **Rear Hinge Axis:** `(z_h, y_h) = (-1.26, 0.72 m)`.
* **Upper Skip Clevis Pin:** Distance `d_act` forward of the hinge along the skip subframe (`u_z0 = +d_act`, `u_y0 = -0.02 m` relative to hinge → `y = 0.70 m`).
* **Lower Chassis Clevis Pin:** Recessed inside twin armored longitudinal pockets in the structural battery slab (`l_y = -0.32 m` → `y = 0.40 m`, `40 mm` above the slab belly `0.36 m`), placed forward of the upper pin so the stowed cylinder lies low and compact at **`α₀ = 28°` initial push inclination** (pushing **up-and-rearward** as the skip rotates backward `0° → 52°`!).
* **Rated Breakaway Torque (`6,000 kg` basalt + `625 kg` skip = `24.65 kN` Mars weight, `z_cg = 1.32 m` ahead of hinge):** **`M₀ = 32.40 kN·m`** (`16.20 kN·m` per actuator at `θ = 0°`).

### 2.2 Explicit Lever-Arm Trade Table (`d_act = 0.25 m .. 0.90 m`, Twin Actuators, `α₀ = 28°`)

*(Single-stage feasibility rule: a non-telescoping aerospace roller screw requires internal dead length `L_0 − ΔL ≥ 0.26 m` to house the planetary roller nut, thrust bearings, clevises, and parallel-mounted brushless motor! Euler buckling checked for `Ø 50 mm` hardened 4340 alloy-steel screw shaft [`E = 205 GPa`, `K = 1.0` pinned-pinned]; double-shear pin `Ø 42 mm` 17-4PH stainless [`τ_allow = 400 MPa`]; `2 × 28 mm` 7075-T6 clevis ears [`σ_brg,allow = 380 MPa`].)*

| Lever Arm `d_act` | Stowed `L₀` → Ext. `L₅₂` | **Stroke `ΔL`** *(Ratio `L₅₂/L₀`)* | Internal Dead Len (`L₀ − ΔL`) | **Single-Stage?** | Moment Arm `r_⊥0` | **Peak Force / Piston (`0°`)** | **Euler Buckling SF (`Ø50 mm`)** | Pin Shear / Clevis Brg (`MPa`) | Engineering Verdict |
|---:|---|---:|---:|---|---:|---:|---:|---:|---|
| `0.25 m` | `0.64 → 0.82 m` | **`0.18 m`** (`1.28×`) | `+0.46 m` | YES | `0.100 m` | **`162.5 kN`** (`16.6 t-f`) | `5.7×` | `58.6 / 69.1` | **Too close:** Massive `325 kN` combined force forces oversized `Ø 150 mm` barrels & heavy forged hinge bulkheads! |
| `0.40 m` | `0.64 → 0.94 m` | **`0.30 m`** (`1.47×`) | `+0.34 m` | **YES** | `0.170 m` | **`95.2 kN`** (`9.7 t-f`) | **`7.4×`** | `34.4 / 40.5` | **Excellent compact limit** (`Ø 120 mm` OD cylinder; very short `300 mm` stroke!) |
| **`0.45 m` (SWEET SPOT)** | **`0.64 → 0.98 m`** | **`0.34 m`** (`1.53×`) | **`+0.30 m`** | **YES!** | **`0.194 m`** | **`83.7 kN`** (`8.5 t-f`) | **`7.7×`** | **`30.2 / 35.6`** | **OPTIMAL:** Clean single-stage `Ø 115 mm` roller screw, tiny `340 mm` extension, `> 7.7×` buckling & `> 10×` pin/clevis margin! |
| `0.50 m` | `0.64 → 1.02 m` | `0.38 m` (`1.60×`) | `+0.26 m` | Marginal | `0.217 m` | `74.6 kN` (`7.6 t-f`) | `8.0×` | `26.9 / 31.7` | Upper single-stage limit before barrel dead-length gets tight |
| `0.55 m` | `0.64 → 1.06 m` | `0.42 m` (`1.66×`) | `+0.22 m` | **NO** *(telescoping)* | `0.241 m` | `67.3 kN` | `8.2×` | `24.3 / 28.6` | Requires multi-stage telescoping screw (dust/jam risk!) |
| `0.70 m` | `0.64 → 1.19 m` | `0.55 m` (`1.86×`) | `+0.09 m` | **NO** | `0.311 m` | `52.1 kN` | `8.5×` | `18.8 / 22.1` | Physically impossible as a compact single-stage cylinder |
| `0.90 m` | `0.64 → 1.35 m` | `0.72 m` (`2.12×`) | `-0.08 m` | **NO** | `0.405 m` | `40.0 kN` | `8.5×` | `14.4 / 17.0` | **Impossible without tall ugly multi-stage telescoping masts!** |

### 2.3 Engineering Verdict — Why Director Samuel's Intuition Was Dead-On
Putting the actuators **far from the hinge (`0.70–0.90 m`)** forces an unworkable `1.86×–2.12×` extension ratio that **cannot be built as a single-stage electric screw**. Pulling the upper pins tight to the rear hinge at **`d_act = 0.45 m`** (range `0.40–0.50 m`) unlocks a **super-compact, single-stage planetary roller screw**:
* **Upper Pin Position:** `z = -0.81 m` (`0.45 m` forward of rear hinge `-1.26 m`), `y = 0.70 m`, `x = ±0.56 m`.
* **Lower Pin Position:** `z = -0.25 m` (tucked cleanly inside the mid-rear battery slab pockets!), `y = 0.40 m`, `x = ±0.56 m`.
* **Stowed → Extended Length:** **`0.64 m → 0.98 m`** — total stroke is just **`0.34 m` (`340 mm`)**!
* **Cylinder Sizing & Visual Profile:** Compact **`Ø 115 mm` anodized aluminum barrel** (`Ø 50 mm` alloy-steel rod inside dark grey pleated PTFE dust bellows, parallel-folded `3.5 kW` brushless motor side-pack → dumps `6.0 t` in `~18 s` at `~20 mm/s`). Visually sits low, tight, and muscular right near the rear hinge axis — zero spindly long pistons!

---

## 3. `CON-EXC-01` (Rev 2.1) — Quick Mechanical Sanity Check

### 3.1 Single-Piece Rigid Box-Truss Arms (ZERO Mid-Arm Flex / Elbow Joint!)
* **Director Mandate Confirmed:** Eliminating any mid-arm elbow/flex joint cuts 4 sealed harmonic actuators, 4 PTFE dust bellows, and 4 high-wear failure points with **zero loss of capability**.
* **Exact Rigid Arm Geometry:** One rigid straight (or gentle `10°` single-piece bent) welded 7075-Al box-truss arm pair per end, pivoting on **ONE sealed harmonic shoulder drive per end** (`x = ±1.20 m, y = 0.62 m, z = ±0.86 m`).
* **Arm Length Check for `CON-HAUL-01` Rev 2.1 Clearance:**
  * Old `0.96 m` arm reached only `+1.21 m` pour height at `+68°` pitch (clipping `CON-HAUL-01`'s `1.34 m` rim!).
  * Stretching the rigid single-piece arm to **`L_arm = 1.15 m`** (overall vehicle length `4.88 m` neutral; `4.50 m` folded slightly up for travel) gives:
    * **Trench Dig Depth (`-32°` pitch):** **`-0.42 m`** cleanly below wheel grade!
    * **High Dump Pour-Slot Height (`+68°` pitch):** **`+1.39 m`** — pours regolith cleanly *over* `CON-HAUL-01`'s `1.34 m` full-width skip rim with `50 mm` clearance (zero mid-arm elbow needed)!

### 3.2 Sparse Overlapping Scoop Geometry — ONLY `9` Big Clean Scoops per `2.24 m` Drum!
Rev 2.0's `27` blades (`6` rows × `4–5` blades) rendered as `~40` cramped shingles in Stage 2. Mathematically, the **minimum sparse scoop layout** across the `2,240 mm` drum that STILL guarantees `> 110%` continuous lateral overlap (ZERO uncut basalt ridges!) is **`3` staggered helical rows (`120°` apart) × `3` wide curved hooded scoops per row = ONLY `9` LARGE SCOOPS PER DRUM**:

| Layout Option (`2,240 mm` Drum) | Total Scoops / Drum | Rows × Scoops/Row | Scoop Width `W` | Lane Pitch | **Lateral Seam Overlap** | **Total Coverage** | Visual & Soil Verdict |
|---|---:|---|---:|---:|---:|---:|---|
| **`9` Scoops (RECOMMENDED)** | **`9`** | **`3 rows (120°) × 3`** | **`280 mm`** *(265 end)* | `248.9 mm` | **`+31.1 mm` (`11.1%`)** | **`112.5%`** | **Cleanest & sparsest!** Huge `900 mm` smooth barrel gaps between rows; big open cobble-proof hoods; ZERO ridges! |
| `10` Scoops | `10` | `3 rows × 3–4` | `255 mm` | `224.0 mm` | `+31.0 mm` (`12.2%`) | `113.8%` | Slight asymmetry between rows |
| `12` Scoops | `12` | `4 rows (90°) × 3` | `215 mm` | `186.7 mm` | `+28.3 mm` (`13.2%`) | `115.2%` | Still clean, slightly denser |

* **Exact `9`-Scoop Lateral Centers (`x` in mm across `[-1,120 .. +1,120]`):**
  * **Row 0 (`0°`):** `x = -988, -249, +498 mm` (`3` scoops)
  * **Row 1 (`120°`):** `x = -747, 0, +747 mm` (`3` scoops)
  * **Row 2 (`240°`):** `x = -498, +249, +988 mm` (`3` scoops)
  * Every adjacent lane seam overlaps by **`31.1 mm`** (`11.1%`), with `35–40 mm` radial carbide-tipped intake lips opening directly into wide recessed drum slots!

### 3.3 Quick-Attach Front LANCE-Class Titanium Leveling / Grading Blade
* **Dimensions & Mass (`fitted`, NASA KSC LANCE heritage):** **`2.40 m W × 0.55 m H`** curved `4 mm` Ti-6Al-4V moldboard with replaceable tungsten-carbide cutting edge & twin quick-pin mounting brackets latching straight onto the front rigid arm clevises (`~85 kg`, `0 kg` extra Earth mass — already inside `CON-EXC-01`'s `2,850 kg` budget!).
* **0.38 g Mars Drawbar Traction Physics (`μ = 0.55` titanium spring-mesh grousers on sandy basalt):**
  * **Empty (`2,850 kg`):** `F_drawbar = 2,850 × 3.721 × 0.55 =` **`5.83 kN`** (`594 kgf`) — plenty for loose topsoil skim-grading (`5–8 cm` cut depth across `2.4 m`).
  * **Rear-Drum Ballasted (`+525 kg` local basalt retained in rear drum → `3,375 kg`):** **`F_drawbar = 6.91 kN` (`+18.4%` free ISRU traction!)** — effortlessly grades Block 2 pad subgrades, dresses FSP/Sabatier berms, and scrapes `0.8 m` dry overburden off the Arcadia ice borrow pit!
